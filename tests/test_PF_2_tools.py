"""PF-2-1: типизированный блок инструментов П2 в `kit/tools.py` (P2-01 §10.1, инвариант I7).

Блок PF-2-1 — в конце `tools.py` после маркера P1-09: пять функций (`_diff_props`, `z_test_props`,
`ni_test`, `z_test_means`, `apply_decision_rule`) с аннотациями типов и `Literal`; тела — копии
легаси-блоков до маркера P1-05. Тесты: сегменты, эквивалентность легаси-формулам на 200 случайных
наборах счётчиков (`random.Random(0)`, n ∈ [50; 200000]) и канонические счётчики П2 (truth.json
сида 2038), типизация сегментов каркаса p2-checkout.
"""
import math
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from practice_kit import build as B      # noqa: E402
from practice_kit import schema as S     # noqa: E402
from practice_kit import tools as T      # noqa: E402

KIT = ROOT / "practice-kit"
TOOLS = KIT / "kit" / "tools.py"
TOL = 1e-12

# §4.0 P2-01: tools каркаса p2-checkout — семь сегментов (порядок файла)
P2_TOOLS = ("sample_size", "_diff_props", "z_test_props", "ni_test", "z_test_means",
            "apply_decision_rule", "format_number")
FIVE = ("_diff_props", "z_test_props", "ni_test", "z_test_means", "apply_decision_rule")


def _legacy_ns():
    """Легаси-функции из головы tools.py (до маркера P1-05)."""
    src = TOOLS.read_text(encoding="utf-8")
    ns = {}
    exec(src[:src.index(B.TOOLS_P1_05_MARKER)], ns)
    return ns


def _close(a, b, tol=TOL):
    if isinstance(a, bool) or isinstance(b, bool):
        return bool(a) == bool(b)
    if isinstance(a, (tuple, list)):
        return len(a) == len(b) and all(_close(x, y, tol) for x, y in zip(a, b))
    if a is None or b is None:
        return a is b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(float(a), float(b), rel_tol=0.0, abs_tol=tol)
    return a == b


def test_pf21_block_has_five_defs():
    """(а) Блок PF-2-1 после P1-09: ровно пять def, заголовок §10.1, маркер build.py — ниже."""
    src = TOOLS.read_text(encoding="utf-8")
    assert src.count("# ---- PF-2-1: типизированные копии инструментов каркаса p2-checkout") == 1
    i = src.index("# ---- PF-2-1")
    assert i > src.index("# ---- P1-09")
    j = src.find("\n# ---- PF-3-1", i + 1)       # PF-3-1: блок PF-2-1 кончается перед следующим блоком
    block = src[i:j] if j != -1 else src[i:]
    names = re.findall(r"(?m)^def ([A-Za-z_]\w*)\(", block)
    assert names == list(FIVE), names
    assert re.search(r"(?m)^class ", block) is None
    # маркер среза build.py: находится и стоит ниже P1-05/P1-09
    assert src.count(B.TOOLS_PF21_MARKER) == 1
    assert src.index(B.TOOLS_PF21_MARKER) > i > src.index(B.TOOLS_P1_05_MARKER)


def test_typed_matches_legacy_random():
    """(б) Эквивалентность легаси-формулам: 200 наборов счётчиков, три alternative, ni.proven, means, решение."""
    ns = _legacy_ns()
    rng = random.Random(0)
    options = ("two-sided", "greater", "less")
    for _ in range(200):
        n_a = rng.randint(50, 200000)
        n_b = rng.randint(50, 200000)
        x_a = rng.randint(1, n_a - 1)      # 0 < x < n: без деления на ноль в relative/se
        x_b = rng.randint(1, n_b - 1)
        assert _close(T._diff_props(x_a, n_a, x_b, n_b), ns["_diff_props"](x_a, n_a, x_b, n_b))
        for alt in options:
            got = T.z_test_props(x_a, n_a, x_b, n_b, alternative=alt)
            leg = ns["z_test_props"](x_a, n_a, x_b, n_b, alternative=alt)
            assert set(got) == set(leg) == {"p_a", "p_b", "effect", "relative", "se", "z", "ci", "p_value"}
            for k in leg:
                assert _close(got[k], leg[k]), (k, got[k], leg[k])
        margin = rng.uniform(0.0001, 0.05)
        got = T.ni_test(x_a, n_a, x_b, n_b, margin)
        leg = ns["ni_test"](x_a, n_a, x_b, n_b, margin)
        assert set(got) == set(leg)
        for k in leg:
            assert _close(got[k], leg[k]), (k, got[k], leg[k])
        assert isinstance(got["proven"], bool) and _close(got["proven"], leg["proven"])

        ma, mb = rng.uniform(10.0, 5000.0), rng.uniform(10.0, 5000.0)
        va, vb = rng.uniform(1.0, 1e6), rng.uniform(1.0, 1e6)
        for alpha in (0.05, 0.01):
            got = T.z_test_means(ma, va, n_a, mb, vb, n_b, alpha)
            leg = ns["z_test_means"](ma, va, n_a, mb, vb, n_b, alpha)
            assert set(got) == set(leg)
            for k in leg:
                assert _close(got[k], leg[k]), (k, got[k], leg[k])

        got_rule = T.apply_decision_rule(T.z_test_props(x_a, n_a, x_b, n_b),
                                         T.ni_test(x_a, n_a, x_b, n_b, margin), 0.05)
        leg_rule = ns["apply_decision_rule"](ns["z_test_props"](x_a, n_a, x_b, n_b),
                                            ns["ni_test"](x_a, n_a, x_b, n_b, margin), 0.05)
        assert got_rule == leg_rule and got_rule in ("rollout", "hold")

    # ветви решения: rollout только при значимом положительном CI и proven
    for pv, ci_lo, proven, want in ((0.01, 0.1, True, "rollout"), (0.01, 0.1, False, "hold"),
                                    (0.01, -0.1, True, "hold"), (0.5, 0.1, True, "hold")):
        primary = {"p_value": pv, "ci": (ci_lo, ci_lo + 0.05)}
        ni = {"proven": proven}
        assert T.apply_decision_rule(primary, ni, 0.05) == want
        assert ns["apply_decision_rule"](primary, ni, 0.05) == want


def test_canonical_p2_counts_match_truth():
    """(в) Канонические счётчики П2 (seed 2038): значения = truth.json §2 P2-01, допуск 1e-6.

    truth.json появляется только в PF-2-2, поэтому эталонные значения зафиксированы здесь
    числами из §2 P2-01 (`observed`, 6 значащих цифр); допуск 1e-6 — как в §10.1.
    """
    obs = {"p_a": 0.3187799710047954, "p_b": 0.33947013920071845, "effect": 0.020690168195923064,
           "relative": 0.0649042288657835, "se": 0.0035341859823927136, "z": 5.910115559747237,
           "ci": (0.013763290955767038, 0.02761704543607909), "p_value": 3.418678158917619e-09}
    r = T.z_test_props(28585, 89670, 7560, 22270)
    for k, want in obs.items():
        assert _close(r[k], want, 1e-6), (k, r[k], want)
    assert r["p_value"] < 1e-6 and r["ci"][0] > 0

    guard = {"p_a": 0.009434593509534961, "p_b": 0.011629995509654243, "effect": 0.002195402000119282,
             "se": 0.0007876391678423858, "upper": 0.0034909531420738694,
             "p_ni": 0.597965943244892}
    n = T.ni_test(846, 89670, 259, 22270, 0.002)
    for k, want in guard.items():
        assert _close(n[k], want, 1e-6), (k, n[k], want)
    assert n["proven"] is False and n["upper"] <= 0.0035

    assert T.apply_decision_rule(r, n, 0.05) == "hold"        # verdict.decision = "hold"
    assert not (r["p_value"] < 0.05 and r["ci"][0] > 0 and n["proven"])


def test_p2_tools_typed_segments():
    """(г) Семь сегментов каркаса P2 — с аннотациями `-> `; `_diff_props` начинается с import Literal."""
    _, seg = S.tool_segments(TOOLS.read_text(encoding="utf-8"))
    for name in P2_TOOLS:
        lines = seg[name].split("\n")
        i = next(k for k, ln in enumerate(lines) if ln.startswith(f"def {name}("))
        sig = [lines[i]]
        while not sig[-1].rstrip().endswith(":"):
            i += 1
            sig.append(lines[i])
        assert "-> " in "\n".join(sig), (name, sig)
    assert seg["_diff_props"].startswith("from typing import Literal\n")
    assert "x_n: int" not in seg["_diff_props"] and "n_n: int" in seg["_diff_props"]
    # пять функций модуля — типизированные (последнее определение), а не легаси
    for name in FIVE:
        assert "-> " in __import__("inspect").getsource(getattr(T, name)), name
    # в сегменте PF-2-1 нет новых имён верхнего уровня, кроме пяти функций
    block = TOOLS.read_text(encoding="utf-8").split("# ---- PF-2-1", 1)[1]
    block = block.split("\n# ---- PF-3-1", 1)[0]     # до следующего блока (PF-3-1)
    top_defs = re.findall(r"(?m)^(?:def|class) ([A-Za-z_]\w*)", block)
    assert top_defs == list(FIVE), top_defs
