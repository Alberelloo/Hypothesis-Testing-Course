"""Тесты AI-23 (specs/AI-23.md): INV-23-1 (словарь и единицы), INV-23-2 (паритет параметров с П5),
INV-23-4 (только механизмы П5), критерий 6 (INV-22-2, INV-22-5 для packs/ecom/*.py), решение формана 1
(поломки — только `BreakageSpec` с явным `violates_unique`), план п. 2 (методы = функции П5 на данных П5)."""
import ast
import importlib.util
import re
import sys
import tomllib
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ai-track"))
from engine.core import build_variant  # noqa: E402
from engine.pack import BreakageSpec  # noqa: E402
from engine.packs.ecom import PACK, TOML_PATH  # noqa: E402
from engine.packs.ecom import methods  # noqa: E402
from engine.seeds import offset_stream  # noqa: E402

ECOM = ROOT / "ai-track" / "engine" / "packs" / "ecom"
GEN = ROOT / "1. Дизайн и анализ экспериментов" / "П5. Кластерные AB тесты на практике" / "data" / "generate_data.py"
CFG = tomllib.loads(TOML_PATH.read_text(encoding="utf-8"))
SC = CFG["scenarios"]["p5_clusters"]
ALLOWED_NUMBERS = {0, 1, 2, 4}
FORBIDDEN = ("1. Дизайн", "learning_mindset", "importlib")
STREAMS = {"sizes", "u", "assign", "tau", "orders", "pre"}
PACK_FILES = {"__init__.py", "pack.toml", "methods.py", "scenario_p5.py", "README.md"}


def _p5():
    spec = importlib.util.spec_from_file_location("gen_p5_ai23", GEN)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------- INV-23-1
def _md_tables(text):
    """Таблицы markdown под заголовками: {заголовок: [первая ячейка строки без обратных кавычек]}."""
    out, head = {}, None
    for line in text.splitlines():
        if line.startswith("#"):
            head = line.lstrip("#").strip()
        elif line.startswith("|") and head is not None:
            cell = line.strip("|").split("|")[0].strip()
            if cell and not set(cell) <= set("-: ") and cell.startswith("`"):
                out.setdefault(head, []).append(cell.strip("`"))
    return out


def test_inv_23_1_dictionary_and_units():
    assert set(CFG["tables"]) == {"assignments", "orders", "orders_pre"}
    for tname, t in CFG["tables"].items():
        assert t["key"], tname
        for f in t["fields"]:
            for attr in ("name", "dtype", "unit", "description"):
                assert isinstance(f[attr], str) and f[attr].strip(), (tname, f, attr)
    for mname, m in CFG["metrics"].items():
        for attr in ("unit", "definition"):
            assert isinstance(m[attr], str) and m[attr].strip(), (mname, attr)
    assert set(CFG["metrics"]) == {"delivery_min", "store_mean_delivery_min", "orders_per_store",
                                   "effect_b_minus_a", "icc", "design_effect", "p_value", "placebo_rate"}
    md = _md_tables((ECOM / "README.md").read_text(encoding="utf-8"))
    for tname, t in CFG["tables"].items():
        assert md.get(f"Таблица `{tname}`") == [f["name"] for f in t["fields"]], tname
    assert sorted(md["Метрики"]) == sorted(CFG["metrics"])
    # Пак собран из pack.toml без потерь
    for tname, t in CFG["tables"].items():
        assert PACK.tables[tname].column_names == [f["name"] for f in t["fields"]]
        assert PACK.tables[tname].key == t["key"]


# ---------------------------------------------------------------- INV-23-2
def _p5_numeric_literals(mod):
    tree = ast.parse(GEN.read_text(encoding="utf-8"))
    nums = set()
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in {"check_scenario", "analyze", "wilson"}:
            nums |= {n.value for n in ast.walk(node)
                     if isinstance(n, ast.Constant) and type(n.value) in (int, float)}
    return nums


def test_inv_23_2_params_match_p5():
    p5 = _p5()
    d = {name: s["default"] for name, s in SC["params"].items()}
    pairs = {"k": "K", "m_mean": "M_MEAN", "cv_sizes": "CV_SIZES", "m_min": "M_MIN", "mu": "MU",
             "sigma_e": "SIGMA_E", "icc": "ICC", "theta": "THETA", "alpha": "ALPHA",
             "placebo_reps": "PLACEBO_REPS", "placebo_seed_offset": "PLACEBO_SEED_SHIFT"}
    for ours, theirs in pairs.items():
        assert d[ours] == getattr(p5, theirs), (ours, d[ours], getattr(p5, theirs))
    assert d["n_treat"] == p5.K // 2
    assert d["tau"] == 0.0 and d["decimals"] == 1 and d["pre_period"] is False
    # DL-09 (а): коридор = точка у всех параметров
    for name, s in SC["params"].items():
        assert s["corridor"] == [s["default"], s["default"]], name
    lits = _p5_numeric_literals(p5)
    for name, value in SC["checks"].items():
        if name == "pre_corr_tol_se":
            continue
        for v in (value if isinstance(value, list) else [value]):
            assert v in lits, (name, v, sorted(lits))


# ---------------------------------------------------------------- INV-23-4
def _stream_names(path):
    names = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Call) and getattr(node.func, "id", getattr(node.func, "attr", None)) == "stream":
            assert len(node.args) == 2 and isinstance(node.args[1], ast.Constant), ast.dump(node)
            names.add(node.args[1].value)
    return names


def test_inv_23_4_only_p5_mechanisms():
    sc = PACK.scenarios["p5_clusters"]
    assert list(PACK.scenarios) == ["p5_clusters"]
    assert sc.allowed_breakages == []
    names = _stream_names(ECOM / "scenario_p5.py")
    assert names and names <= STREAMS, names
    files = {p.name for p in ECOM.iterdir() if p.name != "__pycache__"}
    assert files == PACK_FILES, files


def test_breakages_are_breakagespec_with_explicit_violates_unique():
    """Решение формана 1: строковая форма поломки в паке ecom не используется; violates_unique задан явно."""
    for sc in PACK.scenarios.values():
        for b in sc.allowed_breakages:
            assert isinstance(b, BreakageSpec), b
            assert isinstance(b.violates_unique, (tuple, list)), b


# ---------------------------------------------------------------- критерий 6
def test_criterion_6_inv_22_5_for_ecom():
    problems = []
    for path in sorted(ECOM.glob("*.py")):
        src = path.read_text(encoding="utf-8")
        for node in ast.walk(ast.parse(src)):
            if isinstance(node, ast.Assert):
                problems.append(f"{path.name}:{node.lineno}: assert")
            if (isinstance(node, ast.Constant) and type(node.value) in (int, float)
                    and node.value not in ALLOWED_NUMBERS):
                problems.append(f"{path.name}:{node.lineno}: литерал {node.value!r}")
        for s in FORBIDDEN:
            if s in src:
                problems.append(f"{path.name}: строка {s!r}")
    assert not problems, "\n".join(problems)


def test_criterion_6_inv_22_2_for_ecom():
    for overrides, strict in (({}, True), ({"pre_period": True}, False)):
        v = build_variant(PACK, "p5_clusters", 1, overrides, strict=strict)
        cols = {c for t in v.tables.values() for c in t.columns}
        assert cols & set(v.truth) == set()
        for tname, df in v.tables.items():
            assert not df.duplicated(subset=PACK.tables[tname].key).any(), tname
            assert list(df.columns) == PACK.tables[tname].column_names


# ---------------------------------------------------------------- план п. 2: методы = П5 на данных П5
@pytest.fixture(scope="module")
def p5_data():
    p5 = _p5()
    assignments, orders = p5.generate(p5.SEED)
    return p5, assignments, orders


def test_methods_match_p5(p5_data):
    p5, assignments, orders = p5_data
    ours = methods.analyze(assignments, orders, p5.ICC, SC["checks"]["c3_tol_se"])
    ref = p5.analyze(assignments, orders)
    keys = ["k", "m_mean_realized", "cv_realized", "de_equal", "de_unequal", "icc_se", "icc_tol", "icc_hat",
            "naive_p", "se_naive", "cluster_p", "se_cluster", "cluster_df", "agg_p"]
    for key in keys:
        np.testing.assert_allclose(ours[key], ref[key], rtol=1e-12, atol=0, err_msg=key)
    st = ref["st"]
    n, s, ss = st["n"].to_numpy(float), st["s"].to_numpy(float), st["ss"].to_numpy(float)
    rng = np.random.default_rng(0)
    treated = np.argsort(rng.random((50, len(n))), axis=1) < p5.K // 2
    for a, b in zip(methods.rates_closed_form(n, s, ss, treated), p5._rates_closed_form(n, s, ss, treated)):
        np.testing.assert_allclose(a, b, rtol=1e-12, atol=0)
    reps = SC["params"]["placebo_reps"]["default"]
    got = methods.placebo(assignments, orders, reps, p5.K // 2, p5.ALPHA,
                          offset_stream(p5.SEED, p5.PLACEBO_SEED_SHIFT))
    assert got == p5.placebo(assignments, orders, reps=reps, seed=p5.SEED)
    for p_hat in (0.0, 0.05, 0.5):
        np.testing.assert_allclose(methods.wilson(p_hat, reps, SC["checks"]["c5_naive_wilson_conf"]),
                                   p5.wilson(p_hat, reps), rtol=1e-12, atol=0)
    np.testing.assert_allclose(methods.anova_icc(orders, "store_id", "delivery_min"),
                               p5.anova_icc(orders, "store_id", "delivery_min"), rtol=1e-12, atol=0)


def test_store_ids_like_p5(p5_data):
    _, assignments, _ = p5_data
    v = build_variant(PACK, "p5_clusters", 1)
    assert list(v.tables["assignments"]["store_id"]) == list(assignments["store_id"])
    assert re.fullmatch(r"DS\d{2}", v.tables["assignments"]["store_id"].iloc[0])
