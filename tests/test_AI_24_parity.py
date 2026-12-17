"""Тесты AI-24a (specs/AI-24.md): сверка движка с П5 — эквивалентность по условиям сценария (DL-08).

Формулировка — «эквивалентность по условиям сценария», не «совпадение генераторов»: одна функция проверок пака
даёт те же вердикты и числа, что `check_scenario` П5, на одних таблицах; варианты движка выполняют C0–C5 П5;
доли выполнения условий и распределения статистик на N зёрнах явно не различаются. Совпадение DGP по закону
этим не доказывается («явного различия не найдено»).

INV-24-1 (критерии 1, 2), INV-24-2 (критерий 3, slow), INV-24-3 (критерии 4, 5).
Генератор П5 импортируется из файла через `spec_from_file_location`; файл не меняется.
"""
import csv
import hashlib
import importlib.util
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pytest
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ai-track"))
from engine.core import build_variant  # noqa: E402
from engine.packs.ecom import PACK, methods  # noqa: E402
from engine.params import resolve  # noqa: E402
from engine.seeds import offset_stream  # noqa: E402

import later_edits as le  # noqa: E402  (ENV-25b: записи поздних правок)

BASE = "d74dd70"
P5_DATA_REL = "1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/data"
P5_DATA = ROOT / P5_DATA_REL
GEN = P5_DATA / "generate_data.py"
ecom = PACK
SC = ecom.scenarios["p5_clusters"]
P = resolve(SC.params, {}, strict=True)
TH = SC.thresholds
REPS = 1000
RTOL = 1e-12
NUM_KEYS = ("naive_p", "cluster_p", "agg_p", "icc_hat", "de_emp",
            "placebo_naive_rate", "placebo_cluster_rate", "placebo_agg_rate")


def _p5():
    spec = importlib.util.spec_from_file_location("gen_p5_ai24", GEN)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


P5 = _p5()


def ENG(s):  # noqa: N802 — обозначение спеки: ENG = build_variant(ecom, "p5_clusters", s)
    return build_variant(ecom, "p5_clusters", s)


def _p5_verdict(a, o, seed):
    """Вердикт `check_scenario` П5: (None, truth+summary) — принят; (имя первой проваленной проверки, None)."""
    try:
        truth, summary = P5.check_scenario(a, o, reps=REPS, seed=seed)
    except AssertionError as e:
        msg = str(e)
        if msg.startswith("закрытая формула"):
            return "closed_form", None
        return msg.split(":")[0], None
    return None, {**truth, **summary}


def _pack_verdict(results):
    return next((c.name for c in results if not c.passed), None)


def _pack_numbers(a, o, seed):
    """Числа пака на таблицах (те же функции, что в `scenario_p5.checks`)."""
    r = methods.analyze(a, o, P["icc"], TH["c3_tol_se"])
    rates = methods.placebo(a, o, P["placebo_reps"], P["n_treat"], P["alpha"],
                            offset_stream(seed, P["placebo_seed_offset"]))
    return {"naive_p": r["naive_p"], "cluster_p": r["cluster_p"], "agg_p": r["agg_p"],
            "icc_hat": float(r["icc_hat"]), "de_emp": float((r["se_cluster"] / r["se_naive"]) ** 2),
            "placebo_naive_rate": rates["naive"], "placebo_cluster_rate": rates["cluster"],
            "placebo_agg_rate": rates["agg"]}


def _p5_numbers(ref):
    return {"naive_p": ref["naive_p"], "cluster_p": ref["cluster_p"], "agg_p": ref["agg_p"],
            "icc_hat": float(ref["icc_hat"]), "de_emp": float(ref["de_emp"]),
            "placebo_naive_rate": ref["placebo_naive_rate"], "placebo_cluster_rate": ref["placebo_cluster_rate"],
            "placebo_agg_rate": ref["placebo_agg_rate"]}


def _num_mismatches(ours, theirs):
    return [(k, ours[k], theirs[k]) for k in NUM_KEYS
            if not np.isclose(ours[k], theirs[k], rtol=RTOL, atol=0)]


# ---------------------------------------------------------------- INV-24-1, критерий 1
def test_inv_24_1_checks_equivalent_on_p5_tables_seeds_1_20():
    """Эквивалентность по условиям сценария: таблицы П5 generate(s) → проверки пака и check_scenario П5."""
    problems, accepted = [], []
    for s in range(1, 21):
        a, o = P5.generate(s)
        ours = _pack_verdict(SC.checks({"assignments": a, "orders": o}, {}, P, s))
        theirs, ref = _p5_verdict(a, o, s)
        if ours != theirs:
            problems.append(f"s={s}: пак {ours!r} ≠ П5 {theirs!r}")
            continue
        if ours is None:
            accepted.append(s)
            bad = _num_mismatches(_pack_numbers(a, o, s), _p5_numbers(ref))
            if bad:
                problems.append(f"s={s}: числа расходятся {bad}")
    print(f"эквивалентность по условиям сценария, таблицы П5, s = 1…20: принятые {accepted}")
    assert accepted, "ни одно зерно 1…20 не принято — числа не сверены"
    assert not problems, "\n".join(problems)


# ---------------------------------------------------------------- INV-24-1, критерий 2
def _s_eng(n=2, limit=1000):
    out = []
    for s in range(1, limit + 1):
        v = ENG(s)
        if v.accepted:
            out.append(v)
            if len(out) == n:
                return out
    raise AssertionError(f"меньше {n} принятых вариантов движка на зёрнах 1…{limit}")


def test_inv_24_1_engine_variants_pass_p5_check_scenario():
    """Ф2: вариант П5 из движка выполняет C0–C5 П5; второй вариант с другим зерном — тоже."""
    variants = _s_eng()
    print("S_eng (первые два принятых зерна движка):", [v.seed for v in variants])
    for v in variants:
        a, o = v.tables["assignments"], v.tables["orders"]
        truth, summary = P5.check_scenario(a, o, reps=REPS, seed=v.seed)  # без исключения = C0–C5 выполнены
        ref = {**truth, **summary}
        bad = _num_mismatches({k: v.truth[k] for k in NUM_KEYS}, _p5_numbers(ref))
        assert not bad, f"s={v.seed}: истина движка ≠ check_scenario П5 на таблицах движка: {bad}"
    assert variants[0].seed != variants[1].seed


# ---------------------------------------------------------------- INV-24-2, критерий 3 (slow)
def _cp(x, n):
    ci = stats.binomtest(x, n).proportion_ci(confidence_level=0.95, method="exact")
    return ci.low, ci.high


DIST_KEYS = ("m_mean_realized", "cv_realized", "icc_hat",
             "placebo_naive_rate", "placebo_cluster_rate", "placebo_agg_rate")


@pytest.mark.slow
def test_inv_24_2_acceptance_rate_and_distributions_n200():
    n = 200
    seeds = range(1, n + 1)
    eng_ok, p5_ok, fail_counts = 0, 0, {}
    eng_stats = {k: [] for k in DIST_KEYS}
    p5_stats = {k: [] for k in DIST_KEYS}
    for s in seeds:
        v = ENG(s)
        if v.accepted:
            eng_ok += 1
        else:
            name = next(c.name for c in v.checks if not c.passed)
            fail_counts[name] = fail_counts.get(name, 0) + 1
        for k in DIST_KEYS:
            eng_stats[k].append(v.truth[k])
        a, o = P5.generate(s)
        try:
            P5.check_scenario(a, o, reps=REPS, seed=s)
            p5_ok += 1
        except AssertionError:
            pass
        r = P5.analyze(a, o)
        rates = P5.placebo(a, o, reps=REPS, seed=s)
        p5_stats["m_mean_realized"].append(float(r["m_mean_realized"]))
        p5_stats["cv_realized"].append(float(r["cv_realized"]))
        p5_stats["icc_hat"].append(float(r["icc_hat"]))
        for m in ("naive", "cluster", "agg"):
            p5_stats[f"placebo_{m}_rate"].append(rates[m])

    lo_e, hi_e = _cp(eng_ok, n)
    lo_p, hi_p = _cp(p5_ok, n)
    print(f"движок: {eng_ok}/{n}, p̂ = {eng_ok / n:.3f}, CP 95% [{lo_e:.3f}; {hi_e:.3f}]")
    print(f"П5:     {p5_ok}/{n}, p̂ = {p5_ok / n:.3f}, CP 95% [{lo_p:.3f}; {hi_p:.3f}]")
    print("fail_counts движка (первая проваленная проверка):", dict(sorted(fail_counts.items())))
    fisher_p = stats.fisher_exact([[eng_ok, n - eng_ok], [p5_ok, n - p5_ok]], alternative="two-sided").pvalue
    print(f"Фишер двусторонний: p = {fisher_p:.4f}")

    z = float(stats.norm.ppf(1 - 0.001 / 2))
    not_covering = []
    for k in DIST_KEYS:
        e, q = np.asarray(eng_stats[k], float), np.asarray(p5_stats[k], float)
        d = e.mean() - q.mean()
        half = z * np.sqrt(e.var(ddof=1) / n + q.var(ddof=1) / n)
        print(f"{k}: движок {e.mean():.6g}, П5 {q.mean():.6g}, разность {d:.4g}, "
              f"интервал [{d - half:.4g}; {d + half:.4g}] (z = {z:.4f})")
        if not d - half <= 0 <= d + half:
            not_covering.append(k)

    assert lo_e > 0.05, f"нижняя граница CP доли движка {lo_e:.3f} ≤ 0.05"
    assert fisher_p >= 0.01, f"доли движка и П5 явно различаются: Фишер p = {fisher_p:.4g}"
    assert not not_covering, f"интервал разности средних не содержит 0: {not_covering}"


# ---------------------------------------------------------------- INV-24-3, критерий 4
def test_inv_24_3_eng6_one_variant_under_60s():
    t0 = time.perf_counter()
    v = ENG(1)
    elapsed = time.perf_counter() - t0
    print(f"ENG-6: построение варианта П5 с проверками (reps = {v.params['placebo_reps']}): {elapsed:.2f} с")
    assert v.params["placebo_reps"] == REPS
    assert elapsed < 60


ENG7_DIRS = (ROOT / "ai-track" / "engine", ROOT / "ai-track" / "variants" / "p5")
ENG7_FORBIDDEN = ("learning_mindset", "1. Дизайн", "Дизайн и анализ", "spec_from_file_location")


def test_inv_24_3_eng7_engine_and_p5_do_not_read_course_files():
    """ENG-7 (область сужена: только движок и П5; p3/p4/common под ENG-7 не подпадают)."""
    problems, scanned = [], 0
    for d in ENG7_DIRS:
        if not d.exists():
            continue
        for path in sorted(d.rglob("*")):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            scanned += 1
            text = path.read_text(encoding="utf-8")
            for s in ENG7_FORBIDDEN:
                if s in text:
                    problems.append(f"{path.relative_to(ROOT)}: {s!r}")
    assert scanned
    assert not problems, "\n".join(problems)


# ---------------------------------------------------------------- INV-24-3, критерий 5
def _git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], check=True, capture_output=True, text=True).stdout


# ENV-25b: после базы данные П5 меняла только ENV-08a-fix (f18ec5a) — truth.csv пересчитан в закреплённом окружении.
# Запись «файл -> задача» (tests/later_edits.py): truth.csv строго равен версии коммита задачи, остальные файлы data/ —
# базе; задачи вне записи данные после базы не трогали. Защита записи (в том числе «только cluster_p, в машинной
# точности») — test_inv_24_3_truth_edit_is_cluster_p_only_and_live.
# ENV-63c: позже базу data/ П5 меняла ENV-37b (3545771): truth.csv переписан длинным ключом practice-data/1,
# generate_data.py — единая схема, добавлен manifest.json (единственный новый файл). Что именно разрешено менять
# ENV-37b — держат test_ENV37b (ключ и значения прежние, конвертер старого формата даёт ровно закоммиченные файлы,
# генератор воспроизводит CSV); здесь — цепочка записей по тем же правилам.
TRUTH_REL = P5_DATA_REL + "/truth.csv"
GEN_REL = P5_DATA_REL + "/generate_data.py"
MANIFEST_REL = P5_DATA_REL + "/manifest.json"
DATA_EDITS = {TRUTH_REL: ("ENV-08a-fix", "ENV-37b"), GEN_REL: "ENV-37b", MANIFEST_REL: "ENV-37b"}
DATA_ADDED = {MANIFEST_REL}
LATER_FROM = os.environ.get("AI24P_LATER_FROM", "HEAD")


def test_inv_24_3_p5_data_untouched():
    files, base_files = le.tracked(P5_DATA_REL + "/"), le.tracked(P5_DATA_REL + "/", BASE)
    assert files and set(base_files) <= set(files) and set(files) - set(base_files) == DATA_ADDED, \
        "состав data/ П5 изменился"
    errs = le.untouched_errors(BASE, files, DATA_EDITS, LATER_FROM)
    assert not errs, "\n".join(errs)


def test_inv_24_3_truth_edit_is_cluster_p_only_and_live():
    """ENV-25b (защита записи DATA_EDITS): после базы truth.csv меняли ENV-08a-fix и ENV-37b (длинный ключ, значения
    прежние — test_ENV37b); коммит ENV-08a-fix относительно родителя меняет лишь значение cluster_p — в машинной
    точности (|Δ| ≤ 1e-12·|v|; кластерная SE statsmodels в закреплённом окружении, reports/coder-08a-fix.md). Запись
    живая: подмена значения в памяти — красная относительно коммита ENV-37b; без записи (родитель коммита
    ENV-08a-fix) INV-24-3 красная по truth.csv и generate_data.py, а для добавленного manifest.json проверка падает."""
    tasks = DATA_EDITS[TRUTH_REL]
    named = le.named_commits(TRUTH_REL, BASE, tasks, LATER_FROM)
    assert named and le.foreign_commits(TRUTH_REL, BASE, tasks, LATER_FROM) == [], named
    assert all(any(le.is_task(s, t) for _, s in named) for t in le._tasks(tasks)), named   # мёртвых записей нет
    sha = next(h for h, s in named if le.is_task(s, "ENV-08a-fix"))

    def kv(text):
        rows = list(csv.reader(text.splitlines()))
        assert rows and rows[0] == ["key", "value"], rows[:2]
        return {r[0]: r[1] for r in rows[1:]}

    vb, va = kv(le.rev_text(f"{sha}^", TRUTH_REL)), kv(le.rev_text(sha, TRUTH_REL))
    assert list(vb) == list(va), "состав или порядок ключей truth.csv изменён"
    changed = [k for k in vb if vb[k] != va[k]]
    assert changed == ["cluster_p"], changed
    x, y = float(vb["cluster_p"]), float(va["cluster_p"])
    print(f"\nENV-08a-fix {sha[:9]}: cluster_p {x!r} -> {y!r}, |Δ|/|v| = {abs(y - x) / abs(x):.2e}")
    assert 0 < abs(y - x) <= 1e-12 * abs(x)
    files = le.tracked(P5_DATA_REL + "/")
    assert le.untouched_errors(BASE, files, DATA_EDITS, LATER_FROM) == []
    text = le.tree_text(TRUTH_REL)
    assert text.count(va["cluster_p"]) == 1
    latest = le.named_commits(TRUTH_REL, BASE, tasks, LATER_FROM)[0][0]
    e1 = le.untouched_errors(BASE, files, DATA_EDITS, LATER_FROM, {TRUTH_REL: text.replace(va["cluster_p"], vb["cluster_p"])})
    assert e1 == [f"{TRUTH_REL}: ≠ версии коммита {latest[:7]} (ENV-37b)"], e1
    parent = le.git("rev-parse", f"{sha}^").decode().strip()
    old = [f for f in files if le.has_file(BASE, f)]
    assert set(files) - set(old) == DATA_ADDED
    e2 = le.untouched_errors(BASE, old, DATA_EDITS, parent)
    assert sorted(e2) == sorted(f"{rel}: изменён относительно базы {BASE}, санкционированной записи нет"
                                for rel in (TRUTH_REL, GEN_REL)), e2
    with pytest.raises(AssertionError):                 # файла не было на базе: без записи проверка падает (git show базы)
        le.untouched_errors(BASE, [MANIFEST_REL], {}, parent)


def test_inv_24_3_p5_generator_reproduces_csv(tmp_path):
    subprocess.run([sys.executable, str(GEN), "--out", str(tmp_path)], check=True, capture_output=True,
                   cwd=str(tmp_path))
    originals = sorted(P5_DATA.glob("*.csv"))
    assert [p.name for p in originals] == sorted(p.name for p in tmp_path.glob("*.csv"))
    for p in originals:
        got = hashlib.sha256((tmp_path / p.name).read_bytes()).hexdigest()
        assert got == hashlib.sha256(p.read_bytes()).hexdigest(), p.name
