"""AI-26: самопроверка генератора П3 (check_scenario) без сети.

После ENV-37d (коммит 2429754) генератор П3 — `data/generate_data.py` (схема practice-data/1, specs/ENV-37.md):
он порождает всю синтетическую панель (`sales.csv`, `stores.csv`) и ключ истины (`truth_pilot.csv`); внешней
панели, kagglehub и `generate_pilots.py` больше нет. Самопроверка C0–C3 идёт на панели самого генератора
(раньше — на синтетическом заменителе Rossmann, DL-05). Что ушло из AI-26 и где живёт теперь:
  AI26-INV-4  `scenario_truth()` → `truth_rows(data)`: истина — длинный ключ (глобальные TRUE_PARAMS + истина
              по каждому пригодному магазину), файл `truth_pilot.csv` (ENV-36/ENV-37d §D; DL-21 «истина не пишется
              файлом» для П3 снята спекой ENV-37);
  AI26-INV-5  реальная панель и побайтное `generate() = pilot_stores.csv` — внешней панели нет; воспроизводимость
              закоммиченных файлов держит `tests/test_ENV37d.py` (ENV-157, один и два прогона).
"""
import ast
import subprocess
import sys
import textwrap
import tomllib
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _ai_p3_panels import ROOT, network_blocked  # noqa: E402

REGISTRY = ROOT / "ai-track" / "generators.toml"
_BRANCH = (ast.If, ast.IfExp, ast.For, ast.While, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)


def registry():
    """Таблица [p3] реестра AI-трека — единственный источник пути к генератору."""
    return tomllib.loads(REGISTRY.read_text(encoding="utf-8"))["p3"]


def generator_path() -> Path:
    found = sorted(ROOT.glob(registry()["path_glob"]))
    assert len(found) == 1, found
    return found[0]


def load_generator() -> dict:
    """Генератор П3 через runpy.run_path (в сеть не ходит; env/schema.py — из репозитория)."""
    import runpy
    return runpy.run_path(str(generator_path()))


@pytest.fixture(scope="module")
def gen():
    with network_blocked():
        ns = load_generator()
        data = ns["generate"](ns["SEED"])
    return ns, data


def _args(ns, data, legend=None, good=None):
    """Аргументы check_scenario генератора practice-data/1: (legend, weekly, good, store_type)."""
    return (data["legend"] if legend is None else legend, data["weekly"],
            data["good"] if good is None else good, data["passport"]["store_type"])


def test_inv_1_offline_subprocess(tmp_path):
    """AI26-INV-1: python -I, сеть заблокирована, check_scenario(generate()) проходит: 855 / 60 / 26 по C0–C2."""
    reg = registry()
    script = textwrap.dedent(f'''
        import sys
        sys.dont_write_bytecode = True
        sys.path.insert(0, {str(Path(__file__).resolve().parent)!r})
        from _ai_p3_panels import network_blocked
        import runpy, socket, tomllib
        from pathlib import Path
        reg = tomllib.loads(Path({str(REGISTRY)!r}).read_text(encoding="utf-8"))["p3"]
        (gen,) = sorted(Path({str(ROOT)!r}).glob(reg["path_glob"]))
        with network_blocked():
            ns = runpy.run_path(str(gen))
            data = ns["generate"](reg["seed"])
            checks = ns["check_scenario"](data["legend"], data["weekly"], data["good"], data["passport"]["store_type"])
            print("CHECKS", checks)
            print("SEED", ns["SEED"], data["seed"], {reg["seed"]!r})
            try:
                socket.socket()
            except RuntimeError:
                print("SOCKET_BLOCKED")
    ''')
    p = subprocess.run([sys.executable, "-I", "-c", script], cwd=tmp_path, capture_output=True, timeout=300)
    out = p.stdout.decode("utf-8", "replace")
    assert p.returncode == 0, p.stderr.decode("utf-8", "replace")[-600:]
    assert "CHECKS {" in out and "'n_good': 855" in out and "'pool_a': 60" in out and "'n_stockout': 26" in out, out
    assert f"SEED {reg['seed']} {reg['seed']} {reg['seed']}" in out, out            # SEED генератора = реестру = data_seed
    assert "SOCKET_BLOCKED" in out, out
    print(out)


# --- детерминированные поломки: каждая даёт AssertionError с префиксом своего условия ---

def _store13_is_good(ns, data):
    good = data["good"].copy()
    good[ns["GAP_STORE"] - 1] = True                       # магазин 13 (полгода без данных) объявлен пригодным
    return _args(ns, data, good=good), ns["TRUE_PARAMS"]


def _one_good_store_lost(ns, data):
    good = data["good"].copy()
    good[data["legend"]["stores"][0]] = False              # пригодных 854, а не 855
    return _args(ns, data, good=good), ns["TRUE_PARAMS"]


def _pool_59_21(ns, data):
    legend = data["legend"]
    is_a = data["passport"]["store_type"][legend["stores"]] == "a"
    in_pool = legend["in_pool"].copy()
    out_a = np.flatnonzero((in_pool == 1) & is_a)[0]
    in_other = np.flatnonzero((in_pool == 0) & (legend["business_list"] == 0) & ~is_a)[0]
    in_pool[out_a], in_pool[in_other] = 0, 1
    return _args(ns, data, legend={**legend, "in_pool": in_pool}), ns["TRUE_PARAMS"]


def _pool_in_list(ns, data):
    legend = data["legend"]
    listed = legend["business_list"].copy()
    to_list = np.flatnonzero(legend["in_pool"] == 1)[0]
    off_list = np.flatnonzero(listed == 1)[0]
    listed[to_list], listed[off_list] = 1, 0
    return _args(ns, data, legend={**legend, "business_list": listed}), ns["TRUE_PARAMS"]


def _stockout_removed(ns, data):
    legend = data["legend"]
    stockout = legend["stockout_if_treated"].copy()
    stockout[np.flatnonzero(stockout == 1)[0]] = 0          # без товара 25 магазинов, а не int(80 · 1/3) = 26
    return _args(ns, data, legend={**legend, "stockout_if_treated": stockout}), ns["TRUE_PARAMS"]


def _check_other_above_a(ns, data):
    return _args(ns, data), {**ns["TRUE_PARAMS"], "check_uplift_other": 0.06}


@pytest.mark.parametrize("mutate, prefix", [
    pytest.param(_store13_is_good, "C0: ", id="a-store13-good"),
    pytest.param(_one_good_store_lost, "C0: ", id="b-one-good-lost"),
    pytest.param(_pool_59_21, "C1: ", id="c-pool-59-21"),
    pytest.param(_pool_in_list, "C1: ", id="d-pool-in-list"),
    pytest.param(_stockout_removed, "C2: ", id="e-stockout-25"),
    pytest.param(_check_other_above_a, "C3: ", id="f-check-other-0.06"),
])
def test_inv_2_negative(gen, mutate, prefix):
    """AI26-INV-2: каждая детерминированная поломка даёт AssertionError с префиксом своего условия."""
    ns, data = gen
    ns["check_scenario"](*_args(ns, data))                # исходная легенда проходит
    bad, params = mutate(ns, data)
    with pytest.raises(AssertionError) as exc:
        ns["check_scenario"](*bad, params=params)
    assert str(exc.value).startswith(prefix), str(exc.value)


def test_inv_3_ast_structure():
    """AI26-INV-3: функции на верхнем уровне, assert с префиксами C0–C3, в __main__ самопроверка до записи файлов,
    generate без ветвлений."""
    tree = ast.parse(generator_path().read_text(encoding="utf-8"))
    funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    assert {"check_scenario", "truth_rows"} <= funcs.keys()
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
    body = mains[0].body
    calls = [getattr(c.func, "id", None) for stmt in body for c in ast.walk(stmt) if isinstance(c, ast.Call)]
    assert "check_scenario" in calls and "write_csv" in calls, calls
    assert calls.index("check_scenario") < calls.index("write_csv")   # C0–C3 пройдены до того, как файлы записаны
    last = body[-1]
    assert isinstance(last, ast.Expr) and isinstance(last.value, ast.Call) and last.value.func.id == "print"
    bad = [type(s).__name__ for s in ast.walk(funcs["generate"]) if isinstance(s, _BRANCH)]
    assert bad == [], bad


def test_inv_4_truth_deterministic(gen):
    """AI26-INV-4: truth_rows детерминирована; глобальные значения — ровно TRUE_PARAMS и SEED генератора; истина по
    каждому пригодному магазину — три ключа, kind/unit — из закрытого словаря TRUTH_META."""
    ns, data = gen
    a, b = ns["truth_rows"](data), ns["truth_rows"](data)
    assert a == b
    assert all(len(row) == 5 for row in a)
    glob = {row[1]: row for row in a if row[0] == "global"}
    assert set(glob) == {"check_uplift_a", "check_uplift_other", "traffic_uplift_mean", "store_noise", "seed",
                         "start_date", "wave2_start"}
    assert glob["check_uplift_a"][2] == repr(ns["TRUE_PARAMS"]["check_uplift_a"])
    assert glob["check_uplift_other"][2] == repr(ns["TRUE_PARAMS"]["check_uplift_other"])
    assert glob["traffic_uplift_mean"][2] == repr(ns["TRUE_PARAMS"]["traffic_uplift"])
    assert glob["store_noise"][2] == repr(ns["TRUE_PARAMS"]["store_noise"])
    assert glob["seed"][2] == str(ns["SEED"]) == str(data["seed"])
    assert glob["start_date"][2] == ns["WAVE1_START"] and glob["wave2_start"][2] == ns["WAVE2_START"]
    per_store = [row for row in a if row[0] != "global"]
    assert {row[0] for row in per_store} == {str(int(s) + 1) for s in data["legend"]["stores"]}
    assert {row[1] for row in per_store} == {"traffic_uplift", "check_uplift", "stockout_if_treated"}
    assert len(per_store) == 3 * len(data["legend"]["stores"]) == 3 * int(data["good"].sum())
    for row in a:                                        # kind и unit каждого ключа — из закрытого списка генератора
        assert (row[3], row[4]) == ns["TRUTH_META"][row[1]], row


def test_inv_6_registry():
    """AI26-INV-6: таблица [p3] в ai-track/generators.toml — новый генератор practice-data/1, сид 2042, без сети."""
    reg = tomllib.loads(REGISTRY.read_text(encoding="utf-8"))
    assert reg["p3"] == {
        "lesson": "П3", "path_glob": "*/П3. */data/generate_data.py", "seed": 2042, "schema": "practice-data/1",
        "check": "check_scenario", "truth": "truth_rows", "truth_file": "truth_pilot.csv",
        "outputs": ["sales.csv", "stores.csv"], "network": False,
        "offline_check": "самопроверка C0–C3 на собственной синтетической панели генератора (ENV-37d)",
    }
    assert [str(p.relative_to(ROOT)) for p in ROOT.glob(reg["p3"]["path_glob"])] == \
        [str(generator_path().relative_to(ROOT))]
    data_dir = generator_path().parent
    assert all((data_dir / name).is_file() for name in reg["p3"]["outputs"] + [reg["p3"]["truth_file"]])
    import json
    manifest = json.loads((data_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["schema"] == reg["p3"]["schema"] and manifest["data_seed"] == reg["p3"]["seed"]
    assert [t["name"] for t in manifest["tables"]] == reg["p3"]["outputs"]
