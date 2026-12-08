"""Доля выполнения условий сценария на многих зёрнах с интервалом (ENG-4, INV-3; specs/AI-22.md, AI-22c).

Зёрна дают независимые потоки ⇒ индикаторы «все проверки пройдены» — iid Бернулли(p), где p — свойство
сценария при данных параметрах. Это оценка доли для данного DGP, а не доказательство свойств метода.
Клоппер–Пирсон — точный (консервативный) интервал; Уилсон — приближённый, допустим как опция.
"""
from dataclasses import dataclass, field

import numpy as np
from scipy import stats

from .checks import first_failure
from .core import build_variant

METHODS = ("clopper-pearson", "wilson")


def proportion_ci(successes, n, conf, method):
    """Двусторонний интервал для доли `successes / n` с уровнем `conf`."""
    if not isinstance(n, int) or isinstance(n, bool) or n < 1:
        raise ValueError(f"n должно быть целым ≥ 1: {n!r}")
    if not isinstance(successes, int) or isinstance(successes, bool) or not 0 <= successes <= n:
        raise ValueError(f"successes вне [0, n]: {successes!r}")
    if not 0 < conf < 1:
        raise ValueError(f"conf вне (0, 1): {conf!r}")
    x, a = successes, (1 - conf) / 2
    if method == "clopper-pearson":
        lo = 0.0 if x == 0 else float(stats.beta.ppf(a, x, n - x + 1))
        hi = 1.0 if x == n else float(stats.beta.ppf(1 - a, x + 1, n - x))
        return lo, hi
    if method == "wilson":
        z = float(stats.norm.ppf(1 - a))
        p = x / n
        center = (p + z ** 2 / (2 * n)) / (1 + z ** 2 / n)
        half = z / (1 + z ** 2 / n) * np.sqrt(p * (1 - p) / n + z ** 2 / (4 * n ** 2))
        return max(0.0, float(center - half)), min(1.0, float(center + half))
    raise ValueError(f"method должен быть одним из {METHODS}: {method!r}")


@dataclass(frozen=True)
class RateReport:
    accepted: int
    n: int
    rate: float
    lo: float
    hi: float
    conf: float
    method: str
    fail_counts: dict = field(default_factory=dict)  # {имя первой проваленной проверки: число зёрен}

    def __str__(self):
        return (f"{self.accepted}/{self.n}, rate = {self.rate:.3f}, "
                f"[{self.lo:.3f}; {self.hi:.3f}] ({self.method}, conf = {self.conf})")


def acceptance_rate(pack, scenario, seeds, conf, method, overrides=None, breakages=(), strict=True) -> RateReport:
    """Доля принятых вариантов на `seeds`; `fail_counts` — по первой проваленной проверке."""
    seeds = list(seeds)
    accepted, fail_counts = 0, {}
    for seed in seeds:
        variant = build_variant(pack, scenario, seed, overrides=overrides, breakages=breakages, strict=strict)
        if variant.accepted:
            accepted += 1
        else:
            name = first_failure(variant)
            fail_counts[name] = fail_counts.get(name, 0) + 1
    n = len(seeds)
    lo, hi = proportion_ci(accepted, n, conf, method)
    return RateReport(accepted=accepted, n=n, rate=accepted / n, lo=lo, hi=hi, conf=conf, method=method,
                      fail_counts=fail_counts)
