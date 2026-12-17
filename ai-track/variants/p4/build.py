"""Реестр, ключи и данные вариантов кейса P1 на П4 (specs/AI-30.md; DL-17, DL-19, DL-21).

Запуск у преподавателя (выход — вне репозитория курса):

    python ai-track/variants/p4/build.py --out DIR --n-accepted N [--max-candidates M] [--entropy INT]
                                         [--allow-dirty]

Вариант = зерно генератора П4 при `TRUE_PARAMS` (DL-17). Ключ — методы ноутбука П4, исполненные его ячейками
(`cells.toml`, `common/nbexec.py`) на CSV варианта. Кандидат принимается по условиям M0–M8; зёрна и `variant_id` —
функциями AI-24b (`variants/p5/build.py`). `entropy` не печатается и не пишется.
"""
import argparse
import contextlib
import csv
import glob
import hashlib
import io
import math
import runpy
import secrets
import shutil
import statistics
import sys
import tempfile
import time
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
AI_TRACK = HERE.parents[1]
ROOT = AI_TRACK.parent
if str(AI_TRACK) not in sys.path:
    sys.path.insert(0, str(AI_TRACK))

from engine.io import canonical_json  # noqa: E402
from engine.rates import proportion_ci  # noqa: E402
from grader.compare import check_key  # noqa: E402
from variants.common.nbexec import CellError, load_notebook, run_cells  # noqa: E402
from variants.p4.make_key import (GENERATOR_NAME, TASK_ID, make_key, params_sha256, reference_values,  # noqa: E402
                             stop_day, task_fields)
from variants.p5.build import (EXIT_REFUSED, ID_BITS, REGISTRY_COLUMNS, BuildRefused, _check_out,  # noqa: E402
                               _git, _id_rng, candidate_seeds, git_head, registry_csv)

CELLS_PATH = HERE / "cells.toml"
CSV_NAME = "hotdeals_ab.csv"
BUDGET_PATH = HERE / "build.toml"
MC_SEEDS = tuple(range(1011, 1021))   # 10 независимых прогонов gst_boundaries с R ноутбука (решение формана 1)
EXIT_STOP = 3   # критерий STOP стоимости сборки (решение формана 3; дополнение формана к specs/AI-24c.md)
MIN_STOP_DAY, MAX_STOP_DAY = 2, 13    # M1: область, где определены ячейки ноутбука (cell-057; решение формана 2)
M2_MCSE_MULT = 4                      # M2: запас 4·MCSE (DL-19)
P_LEVEL = 0.05                        # M3: уровень разового одностороннего теста (cell-087)
CHECK_NAMES = ("M0", "M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8")
SPREAD_FIELDS = ("stop_day_gst", "harm_day", "conv_diff_d14", "cancel_diff_d28")
CI_CONF, CI_METHOD = 0.95, "clopper-pearson"


def load_budget(path=BUDGET_PATH) -> dict:
    """Бюджет сборки (решение формана 3): `max_minutes_per_variant`, `seconds_per_candidate_ref`."""
    with open(path, "rb") as fh:
        return tomllib.load(fh)


def default_max_candidates(n_accepted, budget) -> int:
    """Лимит кандидатов по умолчанию из бюджета: ceil(N · max_minutes_per_variant · 60 / seconds_per_candidate_ref)."""
    return math.ceil(n_accepted * budget["max_minutes_per_variant"] * 60 / budget["seconds_per_candidate_ref"])


def course_dir() -> Path:
    found = sorted(glob.glob(str(ROOT / "*" / "П4. *" / "")))
    if len(found) != 1:
        raise RuntimeError(f"ожидалась одна папка П4, найдено: {found}")
    return Path(found[0])


def load_cells(path=CELLS_PATH) -> dict:
    with open(path, "rb") as fh:
        return tomllib.load(fh)


# ---------------------------------------------------------------- отбор: условия M0–M8
def _obs(value):
    if value is None:
        return "None"
    if isinstance(value, (int, np.integer)) and not isinstance(value, bool):
        return str(int(value))
    return repr(float(value))


def m0(ns):
    """M0: `check_scenario` генератора (C0–C3) на сгенерированной таблице; причина — сообщение генератора."""
    try:
        ns["_gen"]["check_scenario"](ns["_raw"])
    except AssertionError as e:
        return False, str(e)
    return True, ""


def m1(ns):
    stop = stop_day(ns)
    return stop is not None and MIN_STOP_DAY <= stop <= MAX_STOP_DAY, stop


def m2(ns, mcse):
    """Для каждого дня d ≤ stop: | |z_d| − b_d | > 4·mcse_d (при mcse_d = 0 — строго > 0)."""
    stop = stop_day(ns)
    g = ns["gst_conv"].loc[:stop]
    margin = (g["z"].abs() - g["bound"]).abs() - M2_MCSE_MULT * pd.Series(mcse).reindex(g.index)
    worst = float(margin.min())
    return bool((margin > 0).all()), worst


def m3(ns):
    ref = reference_values(ns)
    p_stop, p14 = ref["cancel_p1_stop"][1], ref["cancel_p1_d14"][1]
    if not p_stop > P_LEVEL:
        return False, p_stop
    return p14 < P_LEVEL, p14


def m4(ns):
    harm, stop = ns["harm_day"], stop_day(ns)
    return harm is not None and harm > stop, harm


def m5(ns):
    upper = ns["upper_cancel"]
    return bool((upper >= ns["NI_MARGIN"]).all()), float(upper.min())


def m6(ns):
    rev = ns["full_rev"]
    for d in (stop_day(ns), 14, 28):
        diff, radius = float(rev.loc[d, "diff"]), float(rev.loc[d, "radius"])
        if not diff - radius <= 0 <= diff + radius:
            return False, diff / radius
    return True, None


def m7(ns):
    eff = ns["weekly"]["effect"]
    late = float((eff.loc[3] + eff.loc[4]) / 2)
    if not late < ns["MDE"] / 2:
        return False, late
    return float(eff.loc[1]) > late, float(eff.loc[1])


def m8(ns):
    try:
        key = make_key(ns, "v-000000000000", 0, "0" * 40)
    except ValueError:
        return False, None
    errors = check_key({"fields": task_fields()}, key)
    return not errors, len(errors)


def accept(ns, mcse):
    """Отбор кандидата по M0–M8 (чистая функция пространства имён ноутбука и MCSE границ) → (bool, причина).

    Причина — `"<Mn>: observed=<число>"` по первому нарушению; для M0 — сообщение `check_scenario` (`"Cn: …"`).
    `mcse` — MCSE границы GST по дням (индекс — дни `gst_conv`).
    """
    ok, reason = m0(ns)
    if not ok:
        return False, reason
    checks = (("M1", m1), ("M2", lambda n: m2(n, mcse)), ("M3", m3), ("M4", m4), ("M5", m5), ("M6", m6),
              ("M7", m7), ("M8", m8))
    for name, fn in checks:
        ok, observed = fn(ns)
        if not ok:
            return False, f"{name}: observed={_obs(observed)}"
    return True, ""


def check_name(reason: str) -> str:
    """Условие отбора по причине отказа: M0 для `"Cn: …"` генератора, иначе `"Mn"`."""
    head = reason.split(":", 1)[0]
    return "M0" if head.startswith("C") else head


# ---------------------------------------------------------------- исполнение метода ноутбука
def gst_mcse(ns) -> pd.Series:
    """MCSE границы GST по дням: std(ddof=1) по 10 прогонам `gst_boundaries` ноутбука с его R и зёрнами MC_SEEDS.

    Доли взглядов — те же `share`, что у `gst_conv`. На днях, где ноутбук считает границу формулой, разброс 0.
    """
    g = ns["gst_conv"]
    share = g["share"].to_numpy()
    runs = np.array([ns["gst_boundaries"](ns["obf_spending"], share, seed=s) for s in MC_SEEDS])
    return pd.Series(runs.std(axis=0, ddof=1), index=g.index)


@dataclass
class Candidate:
    seed: int
    accepted: bool
    reason: str
    ns: dict = field(repr=False, default=None)
    csv_bytes: bytes = field(repr=False, default=b"")
    seconds: float = 0.0


class Session:
    """Ноутбук, генератор и плановые ячейки П4 — один раз на сборку."""

    def __init__(self, workdir: Path):
        self.course = course_dir()
        self.nb = load_notebook(self.course / "practice.ipynb")
        self.cells = load_cells()
        self.gen = runpy.run_path(str(self.course / "data" / "generate_data.py"))
        self.workdir = Path(workdir)
        (self.workdir / "data").mkdir(parents=True, exist_ok=True)
        self._write_truth_key()
        with contextlib.redirect_stdout(io.StringIO()):
            self.plan_ns = run_cells(self.nb, self.cells["plan"], self.workdir)
        gate = self.cells["m1_gate"]
        data = self.cells["data"]
        self.data_before, self.data_after = data[:data.index(gate)], data[data.index(gate):]

    def _write_truth_key(self):
        """Ключ истины генератора — в `workdir/data/<truth.csv>` (practice-data/1, specs/ENV-37 §D).

        С ENV-37c ячейка cell-072 ноутбука П4 читает истину сценария из `data/truth.csv` относительно cwd; без файла
        она уходит в сеть за репозиторной версией (ENV-63c). Значения ключа — константы `TRUE_PARAMS`, от зерна не
        зависят, поэтому файл пишется один раз на сборку — функциями самого генератора (`truth_table`, `write_csv`),
        тем же форматом, что в папке занятия. Рабочий каталог — временный, вне репозитория; в выход сборки ключ
        варианта не попадает (`write_outputs`, DL-21)."""
        truth = [name for name, role in self.gen.get("GRAIN", {}).items() if role == "truth"]
        if truth:
            (self.gen["write_csv"](self.gen["truth_table"](), self.workdir / "data" / truth[0]))

    def run_data(self, ids, ns):
        with contextlib.redirect_stdout(io.StringIO()):
            run_cells(self.nb, ids, self.workdir, namespace=ns)

    def namespace(self, df: pd.DataFrame) -> tuple:
        """CSV варианта в `workdir/data/`, пространство имён после всех ячеек `data` (без отбора) → (ns, csv)."""
        path = self.workdir / "data" / CSV_NAME
        df.to_csv(path, index=False)
        ns = dict(self.plan_ns)
        ns["_gen"], ns["_raw"] = self.gen, df
        return ns, path.read_bytes()

    def evaluate(self, seed: int) -> Candidate:
        t0 = time.perf_counter()
        df = self.gen["generate"](seed)
        ns, csv_bytes = self.namespace(df)

        def done(ok, reason):
            return Candidate(seed, ok, reason, ns if ok else None, csv_bytes if ok else b"",
                             time.perf_counter() - t0)

        ok, reason = m0(ns)
        if not ok:
            return done(False, reason)
        self.run_data(self.data_before, ns)
        ok, observed = m1(ns)
        if not ok:
            return done(False, f"M1: observed={_obs(observed)}")
        self.run_data(self.data_after, ns)
        ok, reason = accept(ns, gst_mcse(ns))
        return done(ok, reason)


# ---------------------------------------------------------------- реестр и выход
def make_variants(entropy, n_accepted, max_candidates, session):
    """Кандидаты по порядку до `n_accepted` принятых или `max_candidates` → (rows, accepted, candidates)."""
    commit = git_head()
    p_sha = params_sha256(session.gen["TRUE_PARAMS"])
    id_rng = _id_rng(entropy)
    used_ids = set()
    rows, accepted, candidates = [], [], []
    for seed in candidate_seeds(entropy, max_candidates):
        if len(accepted) >= n_accepted:
            break
        while True:
            variant_id = f"v-{int(id_rng.integers(0, 2 ** ID_BITS)):012x}"
            if variant_id not in used_ids:
                used_ids.add(variant_id)
                break
        try:
            c = session.evaluate(seed)
        except CellError as e:
            raise RuntimeError(f"кандидат {variant_id}: ячейка ноутбука упала после M1 — метод не исполним "
                               f"на этих данных ({e})") from e
        candidates.append(c)
        rows.append({"variant_id": variant_id, "task_id": TASK_ID, "generator": GENERATOR_NAME,
                     "generator_commit": commit, "seed": str(seed), "params_sha256": p_sha,
                     "status": "accepted" if c.accepted else "rejected", "reason": c.reason})
        if c.accepted:
            accepted.append((variant_id, c))
    return rows, accepted, candidates


def write_outputs(out: Path, rows, accepted, commit):
    out.mkdir(parents=True, exist_ok=True)
    (out / "registry.csv").write_text(registry_csv(rows), encoding="utf-8", newline="")
    keys_dir = out / "keys" / TASK_ID
    for variant_id, c in accepted:
        keys_dir.mkdir(parents=True, exist_ok=True)
        (keys_dir / f"{variant_id}.json").write_text(canonical_json(make_key(c.ns, variant_id, c.seed, commit)),
                                                    encoding="utf-8")
        data_dir = out / "data" / variant_id
        data_dir.mkdir(parents=True, exist_ok=True)
        (data_dir / CSV_NAME).write_bytes(c.csv_bytes)
        manifest = [{"path": f"data/{CSV_NAME}", "sha256": hashlib.sha256(c.csv_bytes).hexdigest(),
                     "rows": int(len(c.ns["_raw"]))}]
        (data_dir / "manifest.json").write_text(canonical_json(manifest), encoding="utf-8")


def cost(candidates, accepted, budget) -> dict:
    """Стоимость сборки (решение формана 3): t̄, p̂ и p_lo (95 % CP), ожидаемое t̄/p̂ и верхнее t̄/p_lo время
    на принятый вариант в секундах; `stop` — t̄/p_lo > max_minutes_per_variant (при p_lo = 0 — бесконечность)."""
    n, k = len(candidates), len(accepted)
    lo, hi = proportion_ci(k, n, CI_CONF, CI_METHOD)
    t_mean = statistics.mean(c.seconds for c in candidates)
    expected = t_mean / (k / n) if k else math.inf
    upper = t_mean / lo if lo > 0 else math.inf
    limit = budget["max_minutes_per_variant"] * 60
    return {"n": n, "k": k, "p_hat": k / n, "p_lo": lo, "p_hi": hi, "t_mean": t_mean,
            "expected_s": expected, "upper_s": upper, "limit_s": limit, "stop": not upper <= limit}


def _minutes(seconds):
    return "∞" if math.isinf(seconds) else f"{seconds / 60:.1f} мин"


def summary_lines(candidates, accepted, n_requested=None, budget=None) -> list:
    """Доля принятых и отбракованных по каждому условию с 95 % CP-интервалом; разброс ключевых чисел (DL-17, DL-19);
    стоимость сборки на вариант и на запрошенные N с критерием STOP (решение формана 3)."""
    n = len(candidates)
    if not n:
        return ["кандидатов нет"]
    budget = load_budget() if budget is None else budget

    def rate(k):
        lo, hi = proportion_ci(k, n, CI_CONF, CI_METHOD)
        return f"{k}/{n} = {k / n:.3f} [{lo:.3f}; {hi:.3f}]"

    lines = [f"принято: {rate(len(accepted))} (95 % CP)"]
    counts = {name: 0 for name in CHECK_NAMES}
    for c in candidates:
        if not c.accepted:
            counts[check_name(c.reason)] += 1
    for name in CHECK_NAMES:
        lines.append(f"отбраковано по {name}: {rate(counts[name])}")
    secs = [c.seconds for c in candidates]
    lines.append(f"время на кандидата: среднее {statistics.mean(secs):.1f} с, максимум {max(secs):.1f} с")
    if accepted:
        refs = [reference_values(c.ns) for _, c in accepted]
        for f in SPREAD_FIELDS:
            vals = [r[f][1] for r in refs]
            lines.append(f"{f} по принятым: min {min(vals):.6g}, медиана {statistics.median(vals):.6g}, "
                         f"max {max(vals):.6g}")
    c = cost(candidates, accepted, budget)
    lines.append(f"стоимость на принятый вариант: ожидаемая t̄/p̂ = {_minutes(c['expected_s'])}, "
                 f"верхняя t̄/p_lo = {_minutes(c['upper_s'])} (бюджет {_minutes(c['limit_s'])})")
    if n_requested:
        lines.append(f"на N = {n_requested}: ожидаемо {_minutes(n_requested * c['expected_s'])}, "
                     f"верхняя оценка {_minutes(n_requested * c['upper_s'])}")
    if c["stop"]:
        lines.append(f"STOP: верхняя оценка времени на вариант {_minutes(c['upper_s'])} > бюджета "
                     f"{_minutes(c['limit_s'])} (max_minutes_per_variant в build.toml)")
    return lines


def _check_clean():
    dirty = _git("status", "--porcelain", "--", str(AI_TRACK / "variants"), str(course_dir()))
    if dirty:
        raise BuildRefused("незакоммиченные изменения в ai-track/variants или в папке П4 — generator.commit "
                           "не опишет код варианта; закоммитьте или запустите с --allow-dirty")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Реестр, ключи и данные вариантов П4 (AI-30)")
    ap.add_argument("--out", required=True, help="каталог выхода вне репозитория курса")
    ap.add_argument("--n-accepted", type=int, required=True, help="сколько принятых вариантов нужно")
    ap.add_argument("--max-candidates", type=int, default=None,
                    help="предел кандидатов (по умолчанию из бюджета build.toml)")
    ap.add_argument("--entropy", type=int, default=None, help="энтропия зёрен (по умолчанию secrets.randbits(128))")
    ap.add_argument("--allow-dirty", action="store_true", help="разрешить незакоммиченный код вариантов/П4")
    args = ap.parse_args(argv)
    if sys.flags.optimize > 0:
        print("отказ: самопроверка M0 (check_scenario генератора, assert) не работает под python -O; "
              "запустите без -O", file=sys.stderr)
        return EXIT_REFUSED
    out = Path(args.out)
    budget = load_budget()
    max_candidates = args.max_candidates if args.max_candidates is not None \
        else default_max_candidates(args.n_accepted, budget)
    entropy = args.entropy if args.entropy is not None else secrets.randbits(128)
    try:
        _check_out(out)
        if not args.allow_dirty:
            _check_clean()
    except BuildRefused as e:
        print(f"отказ: {e}", file=sys.stderr)
        return EXIT_REFUSED
    with tempfile.TemporaryDirectory(prefix="p4-variants-") as tmp:
        session = Session(Path(tmp))
        rows, accepted, candidates = make_variants(entropy, args.n_accepted, max_candidates, session)
        write_outputs(out, rows, accepted, git_head())
    print(f"кандидатов: {len(rows)}, принято: {len(accepted)}; выход: {out}")
    for line in summary_lines(candidates, accepted, args.n_accepted, budget):
        print(line)
    if len(accepted) < args.n_accepted:
        print(f"отказ: принято {len(accepted)} < {args.n_accepted} после {len(rows)} кандидатов "
              "(реестр записан)", file=sys.stderr)
        return EXIT_REFUSED
    if candidates and cost(candidates, accepted, budget)["stop"]:
        print("STOP: верхняя оценка времени на вариант больше бюджета build.toml (выход записан)", file=sys.stderr)
        return EXIT_STOP
    return 0


if __name__ == "__main__":
    sys.exit(main())
