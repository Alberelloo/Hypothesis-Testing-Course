"""Тесты AI-29 (specs/AI-29.md): самопроверка генератора П4 — check_scenario, scenario_truth, реестр генераторов.

AI29-INV-1, INV-2, INV-4 — исполняемость; INV-3, INV-5 — структурные. INV-6 (INV-13, INV-6) — процедура формана:
tests/test_AI_core_untouched.py и `pytest -m "not slow"`.
"""
import ast
import runpy
import time
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
GLOB = "*/П4. */data/generate_data.py"
REGISTRY = ROOT / "ai-track" / "generators.toml"


def _gen_path() -> Path:
    paths = sorted(ROOT.glob(GLOB))
    assert len(paths) == 1, paths
    return paths[0]


@pytest.fixture(scope="module")
def mod():
    return runpy.run_path(str(_gen_path()))


@pytest.fixture(scope="module")
def df(mod):
    return mod["generate"]()


# ---------------------------------------------------------------- AI29-INV-1
def test_inv_1_check_passes_on_default(mod, df):
    t0 = time.perf_counter()
    res = mod["check_scenario"](df)
    print(f"check_scenario: {time.perf_counter() - t0:.2f} с, {res}")
    assert set(res) == {"n", "n_b", "srm_p", "cancel_p_d14", "conv_diff_d28", "check_mean_a", "check_mean_b"}
    assert round(res["cancel_p_d14"], 3) == 0.016
    assert res["srm_p"] > 0.001


# ---------------------------------------------------------------- AI29-INV-2
def _drop_cancelled(d, p):
    return d.drop(columns="cancelled"), p


def _dup_first(d, p):
    import pandas as pd
    return pd.concat([d.iloc[[0]], d], ignore_index=True), p


def _revenue_without_booking(d, p):
    d = d.copy()
    d.loc[d.index[d["converted"] == 0][0], "revenue_rub"] = 1
    return d, p


def _drop_5pct_a(d, p):
    a = d[d["group"] == "A"].sort_values("user_id")
    return d.drop(index=a.index[: int(0.05 * len(a))]), p


def _early_below_late(d, p):
    return d, {**p, "effect_early": 0.001}


def _cancel_b_lower(d, p):
    return d, {**p, "cancel_b": 0.10}


def _swap_groups(d, p):
    d = d.copy()
    d["group"] = d["group"].map({"A": "B", "B": "A"})
    return d, p


@pytest.mark.parametrize("breaker, prefix", [
    pytest.param(_drop_cancelled, "C0", id="a-no-cancelled"),
    pytest.param(_dup_first, "C0", id="b-dup-row"),
    pytest.param(_revenue_without_booking, "C0", id="c-revenue-no-booking"),
    pytest.param(_drop_5pct_a, "C1", id="d-srm"),
    pytest.param(_early_below_late, "C2", id="e-early-below-late"),
    pytest.param(_cancel_b_lower, "C2", id="f-cancel-b-lower"),
    pytest.param(_swap_groups, "C3", id="g-swap-groups"),
])
def test_inv_2_negative(mod, df, breaker, prefix):
    d, p = breaker(df.copy(), mod["TRUE_PARAMS"])
    with pytest.raises(AssertionError, match=f"^{prefix}: "):
        mod["check_scenario"](d, p)


# ---------------------------------------------------------------- AI29-INV-3
def _is_main(node):
    return (isinstance(node, ast.If) and isinstance(node.test, ast.Compare)
            and isinstance(node.test.left, ast.Name) and node.test.left.id == "__name__")


def _call_name(node):
    f = node.func
    return f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else None


def _kw(call):
    return {k.arg: k.value for k in call.keywords}


def test_inv_3_ast():
    """AI29-INV-3 на генераторе practice-data/1 (ENV-37c): самопроверка C0–C3 — до записи файлов; файлы пишет только
    `write_csv` (index=False, LF, utf-8 без перевода строк — побайтовая воспроизводимость); `main` печатает итог
    и возвращает его, `__main__` вызывает `main`."""
    tree = ast.parse(_gen_path().read_text(encoding="utf-8"))
    funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    assert {"check_scenario", "scenario_truth", "truth_table", "write_csv", "main"} <= set(funcs)
    asserts = [n for n in ast.walk(funcs["check_scenario"]) if isinstance(n, ast.Assert)]
    assert len(asserts) >= 4
    msgs = []
    for a in asserts:
        assert a.msg is not None
        first = a.msg.values[0] if isinstance(a.msg, ast.JoinedStr) else a.msg
        assert isinstance(first, ast.Constant) and isinstance(first.value, str)
        msgs.append(first.value)
    for pref in ("C0", "C1", "C2", "C3"):
        assert any(m.startswith(pref) for m in msgs), pref
    mains = [n for n in tree.body if _is_main(n)]
    assert len(mains) == 1
    tail = mains[0].body[-1]
    assert isinstance(tail, ast.Expr) and _call_name(tail.value) == "main", ast.unparse(tail)
    calls = [_call_name(c) for c in ast.walk(funcs["main"]) if isinstance(c, ast.Call)]
    assert calls.count("check_scenario") == 1 and calls.count("write_csv") == 2 and "save_manifest" in calls, calls
    first_write = min(i for i, c in enumerate(calls) if c == "write_csv")
    assert calls.index("check_scenario") < first_write < calls.index("save_manifest"), calls   # C0–C3 → данные → манифест
    body = funcs["main"].body
    assert isinstance(body[-1], ast.Return) and ast.unparse(body[-1].value) == "checks", ast.unparse(body[-1])
    # после записи манифеста main только печатает итог (вычислений, способных упасть после записи файлов, нет)
    manifest_line = min(n.lineno for n in ast.walk(funcs["main"])
                        if isinstance(n, ast.Call) and _call_name(n) == "save_manifest")
    tail = [s for s in body[:-1] if s.lineno > manifest_line]
    assert tail and all(isinstance(s, ast.Expr) and _call_name(s.value) == "print" for s in tail), \
        [ast.unparse(s) for s in tail]
    writers = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
               and (_call_name(n) in {"to_csv", "open", "write_text", "write_bytes"}
                    or ast.unparse(n.func) == "json.dump")]
    assert sorted(_call_name(w) for w in writers) == ["to_csv", "write_text"], [ast.unparse(w) for w in writers]
    assert all(any(w is c for c in ast.walk(funcs["write_csv"])) for w in writers), "запись файла вне write_csv"
    (to_csv,) = [w for w in writers if _call_name(w) == "to_csv"]
    (write_text,) = [w for w in writers if _call_name(w) == "write_text"]
    assert isinstance(to_csv.func.value, ast.Name) and to_csv.func.value.id == "frame"
    assert isinstance(_kw(to_csv)["index"], ast.Constant) and _kw(to_csv)["index"].value is False
    assert isinstance(_kw(to_csv)["lineterminator"], ast.Constant) and _kw(to_csv)["lineterminator"].value == "\n"
    assert _call_name(write_text.func.value) == "Path" and _call_name(write_text.args[0]) == "getvalue"
    assert _kw(write_text)["encoding"].value == "utf-8" and _kw(write_text)["newline"].value == ""


# ---------------------------------------------------------------- AI29-INV-4
def test_inv_4_truth(mod):
    t1, t2 = mod["scenario_truth"](), mod["scenario_truth"]()
    assert t1 == t2
    weeks = {f"effect_week{i}" for i in range(1, 5)}
    assert set(t1) == set(mod["TRUE_PARAMS"]) | weeks
    assert list(t1) == sorted(t1)
    assert all(type(v) is float for v in t1.values())
    assert t1["effect_week1"] > t1["effect_week4"] > 0


# ---------------------------------------------------------------- AI29-INV-5
def test_inv_5_registry(mod):
    with REGISTRY.open("rb") as f:
        p4 = tomllib.load(f)["p4"]
    assert p4 == {"lesson": "П4", "path_glob": GLOB, "seed": 2027, "check": "check_scenario",
                  "truth": "scenario_truth", "outputs": ["hotdeals_ab.csv"], "network": False}
    assert len(list(ROOT.glob(p4["path_glob"]))) == 1
    assert p4["seed"] == mod["SEED"]
