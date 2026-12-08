"""AI-26: самопроверка генератора П3 (check_scenario, scenario_truth) без сети.

Офлайн проверки идут на синтетической панели (DL-05): это самопроверка на синтетике, а не воспроизводимость
на Rossmann. Реальная панель — внешняя проверка у преподавателя (AI26-INV-5, AI_P3_PANEL_DIR).
"""
import ast
import os
import subprocess
import sys
import textwrap
import tomllib
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _ai_p3_panels import ROOT, generator_path, iid_panel, load_generator, network_blocked  # noqa: E402

REGISTRY = ROOT / "ai-track" / "generators.toml"
_BRANCH = (ast.If, ast.IfExp, ast.For, ast.While, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)


@pytest.fixture(scope="module")
def gen():
    with network_blocked():
        ns = load_generator()
        table = ns["generate"]()
    return ns, table


def test_inv_1_offline_subprocess(tmp_path):
    """AI26-INV-1: python -I, сеть заблокирована, check_scenario(generate(), *iid_panel()) проходит."""
    script = textwrap.dedent(f'''
        import sys
        sys.dont_write_bytecode = True
        sys.path.insert(0, {str(Path(__file__).resolve().parent)!r})
        from _ai_p3_panels import iid_panel, load_generator, network_blocked
        import socket
        with network_blocked():
            ns = load_generator()
            checks = ns["check_scenario"](ns["generate"](), *iid_panel())
            print("CHECKS", checks)
            try:
                socket.socket()
            except RuntimeError:
                print("SOCKET_BLOCKED")
    ''')
    p = subprocess.run([sys.executable, "-I", "-c", script], cwd=tmp_path, capture_output=True, timeout=300)
    out = p.stdout.decode("utf-8", "replace")
    assert p.returncode == 0, p.stderr.decode("utf-8", "replace")[-600:]
    assert "CHECKS {" in out and "'pool_a': 60" in out and "'n_stockout': 26" in out, out
    assert "SOCKET_BLOCKED" in out, out
    print(out)


def _drop_col(ns, t, revenue, info):
    return t.drop(columns="check_uplift"), ns["TRUE_PARAMS"]


def _absent_store(ns, t, revenue, info):
    t = t.copy()
    t.loc[t.index[0], "store"] = int(revenue.columns.max()) + 1000
    return t, ns["TRUE_PARAMS"]


def _pool_59_21(ns, t, revenue, info):
    t = t.copy()
    is_a = info.loc[t["store"], "StoreType"].to_numpy() == "a"
    out_a = t.index[(t["in_pool"] == 1) & is_a][0]
    in_other = t.index[(t["in_pool"] == 0) & (t["business_list"] == 0) & ~is_a][0]
    t.loc[out_a, "in_pool"] = 0
    t.loc[in_other, "in_pool"] = 1
    return t, ns["TRUE_PARAMS"]


def _pool_in_list(ns, t, revenue, info):
    t = t.copy()
    to_list = t.index[t["in_pool"] == 1][0]
    off_list = t.index[t["business_list"] == 1][0]
    t.loc[to_list, "business_list"] = 1
    t.loc[off_list, "business_list"] = 0
    return t, ns["TRUE_PARAMS"]


def _swap_stockout(ns, t, revenue, info):
    t = t.copy()
    log_rev = np.log(revenue)
    start = pd.Timestamp(ns["WAVE1_START"])
    weeks = log_rev.index
    pre = log_rev[(weeks >= start - pd.Timedelta(weeks=ns["PRE_WEEKS"])) & (weeks < start)].mean()
    pool = t[t["in_pool"] == 1]
    sizes = pre[pool["store"]]
    big = pool.index[pool["store"] == sizes.idxmax()][0]
    small = pool.index[pool["store"] == sizes.idxmin()][0]
    assert t.loc[big, "stockout_if_treated"] == 1 and t.loc[small, "stockout_if_treated"] == 0
    t.loc[big, "stockout_if_treated"], t.loc[small, "stockout_if_treated"] = 0, 1
    return t, ns["TRUE_PARAMS"]


def _check_other_above_a(ns, t, revenue, info):
    return t, {**ns["TRUE_PARAMS"], "check_uplift_other": 0.06}


@pytest.mark.parametrize("mutate, prefix", [
    pytest.param(_drop_col, "C0: ", id="a-drop-column"),
    pytest.param(_absent_store, "C0: ", id="b-absent-store"),
    pytest.param(_pool_59_21, "C1: ", id="c-pool-59-21"),
    pytest.param(_pool_in_list, "C1: ", id="d-pool-in-list"),
    pytest.param(_swap_stockout, "C2: ", id="e-swap-stockout"),
    pytest.param(_check_other_above_a, "C3: ", id="f-check-other-0.06"),
])
def test_inv_2_negative(gen, mutate, prefix):
    """AI26-INV-2: каждая детерминированная поломка даёт AssertionError с префиксом своего условия."""
    ns, table = gen
    revenue, info = iid_panel()
    ns["check_scenario"](table, revenue, info)          # исходная таблица проходит
    bad, params = mutate(ns, table, revenue, info)
    with pytest.raises(AssertionError) as exc:
        ns["check_scenario"](bad, revenue, info, params=params)
    assert str(exc.value).startswith(prefix), str(exc.value)


def test_inv_3_ast_structure():
    """AI26-INV-3: функции на верхнем уровне, assert с префиксами C0–C3, хвост __main__, generate без ветвлений."""
    tree = ast.parse(generator_path().read_text(encoding="utf-8"))
    funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    assert {"check_scenario", "scenario_truth"} <= funcs.keys()
    prefixes = set()
    for node in ast.walk(funcs["check_scenario"]):
        if isinstance(node, ast.Assert) and node.msg is not None:
            msg = node.msg
            first = msg.values[0] if isinstance(msg, ast.JoinedStr) else msg
            if isinstance(first, ast.Constant) and isinstance(first.value, str):
                prefixes.add(first.value[:4])
    assert {"C0: ", "C1: ", "C2: ", "C3: "} <= prefixes, prefixes
    mains = [n for n in tree.body if isinstance(n, ast.If) and "__main__" in ast.dump(n.test)]
    assert len(mains) == 1
    last, prev = mains[0].body[-1], mains[0].body[-2]
    assert isinstance(last, ast.Expr) and isinstance(last.value, ast.Call) and last.value.func.id == "print"
    assert any(isinstance(c, ast.Call) and getattr(c.func, "id", None) == "check_scenario" for c in ast.walk(prev))
    bad = [type(s).__name__ for s in ast.walk(funcs["generate"]) if isinstance(s, _BRANCH)]
    assert bad == [], bad


def test_inv_4_truth_deterministic(gen):
    """AI26-INV-4: scenario_truth детерминирована, revenue_uplift_* = check_* + traffic точно."""
    ns, _ = gen
    a, b = ns["scenario_truth"](), ns["scenario_truth"]()
    assert a == b and list(a) == sorted(a)
    p = ns["TRUE_PARAMS"]
    assert set(a) == set(p) | {"revenue_uplift_a", "revenue_uplift_other"}
    assert a["revenue_uplift_a"] == p["check_uplift_a"] + p["traffic_uplift"]
    assert a["revenue_uplift_other"] == p["check_uplift_other"] + p["traffic_uplift"]
    assert all(a[k] == v for k, v in p.items())


@pytest.mark.slow
@pytest.mark.skipif(not os.environ.get("AI_P3_PANEL_DIR"),
                    reason="реальная панель недоступна офлайн — внешняя проверка у преподавателя")
def test_inv_5_real_panel(tmp_path):
    """AI26-INV-5: на реальной панели (AI_P3_PANEL_DIR) C0–C3 проходят, generate() побайтно = pilot_stores.csv."""
    panel_dir = os.environ["AI_P3_PANEL_DIR"]
    with network_blocked(dataset_download=lambda *a, **k: panel_dir):
        ns = load_generator(panel=None)
        revenue, info = ns["weekly_panel"]()
        table = ns["generate"]()
    checks = ns["check_scenario"](table, revenue, info)
    print("C0–C3 на реальной панели:", checks)
    out = tmp_path / "pilot_stores.csv"
    table.to_csv(out, index=False)
    committed = generator_path().with_name("pilot_stores.csv").read_bytes()
    assert out.read_bytes() == committed, "generate() на реальной панели не воспроизводит pilot_stores.csv"


def test_inv_6_registry():
    """AI26-INV-6: таблица [p3] в ai-track/generators.toml."""
    reg = tomllib.loads(REGISTRY.read_text(encoding="utf-8"))
    assert reg["p3"] == {
        "lesson": "П3", "path_glob": "*/П3. */data/generate_pilots.py", "seed": 2027,
        "check": "check_scenario", "truth": "scenario_truth", "outputs": ["pilot_stores.csv"],
        "network": True, "offline_check": "синтетическая панель (DL-05)",
    }
    assert [str(p.relative_to(ROOT)) for p in ROOT.glob(reg["p3"]["path_glob"])] == \
        [str(generator_path().relative_to(ROOT))]
