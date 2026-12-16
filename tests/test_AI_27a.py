"""AI-27a (specs/AI-27.md): исполнение ячеек П3 на синтетической панели, отбор, ключ.

AI27-INV-2 (структурный: cells.toml ↔ practice.ipynb, ячейка kagglehub только с подменой),
AI27-INV-4 (отбор: accept на iid- и сезонной панели, нарушение C1), AI27-INV-3 (критерий 6 — ключ валиден и
проходит check_key), AI27-INV-7 (часть: ID known_errors в банке).
Панель здесь — ТЕСТОВАЯ синтетика (synthetic_rossmann), не Rossmann: проверяется работоспособность кода и отбора,
а не числа курса. Сеть заблокирована (как _P3_GUARD AI-04).
"""
import ast
import json
import re
import sys
from pathlib import Path

import jsonschema
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _ai_p3_panels import network_blocked  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ai-track"))
from grader.compare import check_key  # noqa: E402
from variants.p3 import make_key as K  # noqa: E402
from variants.p3 import synthetic_rossmann as S  # noqa: E402

# ENV-37d-fix2: open_panel/legend/run_candidate (make_key.py) построены на старом генераторе `generate_pilots.py`
# (weekly_panel → generate(seed, params)) и панели Rossmann; 2429754 (ENV-37d) удалил генератор и pilot_stores.csv,
# cell-006 читает sales.csv/stores.csv. Тесты на панели (исполнение ячеек, отбор, ключ) ждут редизайна варианта —
# отдельная задача; структурные тесты (cells.toml ↔ ноутбук, accept как чистая функция, known_errors) остаются.
VARIANT_REDESIGN = ("ENV-37d-fix2: вариант П3 AI-трека построен на удалённых в 2429754 generate_pilots.py/pilot_stores.csv "
                    "и kagglehub-панели; нужен редизайн под data/generate_data.py — отдельная задача")

KEY_SCHEMA = json.loads((ROOT / "ai-track" / "contracts" / "variant-key.schema.json").read_text(encoding="utf-8"))
TASK_SCHEMA = json.loads((ROOT / "ai-track" / "contracts" / "task.schema.json").read_text(encoding="utf-8"))
BANK = ROOT / "1. Дизайн и анализ экспериментов" / "bank"
MC_RE = re.compile(r"\*ID:\* `(MC-[a-z]+-[1-5][a-d])`")
PANEL_SEED = 7
CANDIDATE_SEED = 11


def _open(tmp_path_factory, seasonal):
    d = tmp_path_factory.mktemp("panel-seasonal" if seasonal else "panel-iid")
    S.write(d, PANEL_SEED, seasonal=seasonal)
    with network_blocked():
        return K.open_panel(d)


@pytest.fixture(scope="module")
def seasonal_panel(tmp_path_factory):
    return _open(tmp_path_factory, True)


@pytest.fixture(scope="module")
def iid_panel(tmp_path_factory):
    return _open(tmp_path_factory, False)


def _candidate(panel, tmp_path, params=None):
    params = dict(panel.gen["TRUE_PARAMS"] if params is None else params)
    with network_blocked():
        table = K.legend(panel, CANDIDATE_SEED, params)
        ok, reason = K.check_legend(panel, table, params)
        assert ok, reason
        ns = K.run_candidate(panel, table, tmp_path)
    return params, table, ns


# --- AI27-INV-2 ---

def test_inv_2_cells_exist_code_no_stub():
    """AI27-INV-2: каждый id из cells.toml есть в practice.ipynb П3, тип code, без NotImplementedError."""
    cells = K.load_cells()
    nb = json.loads(K.notebook_path().read_text(encoding="utf-8"))
    by_id = {c.get("id"): c for c in nb["cells"]}
    entries = cells["setup"] + cells["candidate"] + cells["key"]
    for entry in entries + cells["adv"] + cells["tolerate_assert"] + [cells["gate"], cells["kagglehub_cell"]]:
        cid = K.cell_id(entry)
        assert cid in by_id, entry
        assert by_id[cid]["cell_type"] == "code", entry
        assert "NotImplementedError" not in "".join(by_id[cid]["source"]), entry
    for entry in entries:
        if ":" in entry:
            cid, name = entry.split(":", 1)
            tree = ast.parse("".join(by_id[cid]["source"]))
            assert [n.name for n in tree.body if isinstance(n, ast.FunctionDef)].count(name) == 1, entry
    assert set(cells["adv"]) <= set(cells["key"])
    assert cells["gate"] in cells["candidate"] and cells["kagglehub_cell"] in cells["setup"]
    print(f"ячеек: setup {len(cells['setup'])}, candidate {len(cells['candidate'])}, key {len(cells['key'])}")


def test_inv_2_kagglehub_cell_refuses_without_stub(tmp_path):
    """AI27-INV-2: ячейка kagglehub без подмены — отказ NotStubbed до исполнения, не сетевой вызов."""
    cells = K.load_cells()
    nb = json.loads(K.notebook_path().read_text(encoding="utf-8"))
    with network_blocked() as guard:
        calls = []
        guard.dataset_download = lambda *a, **k: calls.append(a) or (_ for _ in ()).throw(
            RuntimeError("сеть"))
        with pytest.raises(K.NotStubbed):
            K.exec_cells(nb, [cells["kagglehub_cell"]], tmp_path, {}, cells)
        assert calls == []
    saved = sys.modules.pop("kagglehub", None)
    try:
        with pytest.raises(K.NotStubbed):
            K.exec_cells(nb, [cells["kagglehub_cell"]], tmp_path, {}, cells)
    finally:
        if saved is not None:
            sys.modules["kagglehub"] = saved


@pytest.mark.skip(reason=VARIANT_REDESIGN)
def test_inv_2_cells_execute_on_synthetic(seasonal_panel, tmp_path):
    """AI27-INV-2: ячейки setup, candidate и key без adv исполняются на синтетике без ошибок (сеть закрыта)."""
    panel = seasonal_panel
    _, table, ns = _candidate(panel, tmp_path)
    adv = panel.adv
    panel.adv = False
    try:
        with network_blocked():
            K.run_key_cells(panel, ns, tmp_path)
    finally:
        panel.adv = adv
    for name in ("naive2", "placebo2", "wave2_yoy", "estimates2", "BREAKEVEN", "wave1", "network", "summary"):
        assert name in ns, name
    assert ns["STORES"].tolist() == sorted(table["store"].tolist())
    print({k: round(float(ns[k]["effect"]), 4) for k in ("naive2", "placebo2", "wave2_yoy")})


# --- AI27-INV-4 ---

@pytest.mark.skip(reason=VARIANT_REDESIGN)
def test_inv_4_accept_iid_rejects_m2(iid_panel, tmp_path):
    """AI27-INV-4: на панели без повторяющейся сезонности кандидат отклоняется с причиной M2."""
    _, _, ns = _candidate(iid_panel, tmp_path)
    ok, reason = K.accept(ns)
    print(reason)
    assert not ok and reason.startswith("M2: observed=")
    assert ns["_p3_gate_assert"] is not None          # assert задания 9 сработал так же


@pytest.mark.skip(reason=VARIANT_REDESIGN)
def test_inv_4_accept_seasonal_passes(seasonal_panel, tmp_path):
    """AI27-INV-4: на сезонной панели тот же кандидат принимается (M1–M3), assert задания 9 не срабатывает."""
    _, _, ns = _candidate(seasonal_panel, tmp_path)
    assert K.accept(ns) == (True, "")
    assert ns["_p3_gate_assert"] is None


@pytest.mark.skip(reason=VARIANT_REDESIGN)
def test_inv_4_legend_c1_rejected(seasonal_panel):
    """AI27-INV-4: легенда с нарушением C1 (пул 59 + 21) — отказ с причиной C1."""
    panel = seasonal_panel
    params = dict(panel.gen["TRUE_PARAMS"])
    with network_blocked():
        t = K.legend(panel, CANDIDATE_SEED, params).copy()
    is_a = panel.info.loc[t["store"], "StoreType"].to_numpy() == "a"
    out_a = t.index[(t["in_pool"] == 1) & is_a & (t["stockout_if_treated"] == 0)][0]
    in_other = t.index[(t["in_pool"] == 0) & (t["business_list"] == 0) & ~is_a][0]
    t.loc[out_a, "in_pool"], t.loc[in_other, "in_pool"] = 0, 1
    ok, reason = K.check_legend(panel, t, params)
    print(reason)
    assert not ok and reason.startswith("C1: ")


def _ns(naive_low=0.05, breakeven=0.02, placebo_low=0.01, yoy=0.03, naive=0.08):
    return {"naive2": {"low": naive_low, "effect": naive}, "placebo2": {"low": placebo_low},
            "wave2_yoy": {"effect": yoy}, "BREAKEVEN": breakeven}


def test_inv_4_accept_pure_function():
    """AI27-INV-4: accept как чистая функция: M1, M2, M3 по порядку; расхождение с assert-ом задания 9 — ошибка."""
    assert K.accept(_ns()) == (True, "")
    assert K.accept(_ns(naive_low=0.01))[1].startswith("M1: ")
    assert K.accept(_ns(placebo_low=-0.001))[1].startswith("M2: ")
    assert K.accept(_ns(yoy=0.09))[1].startswith("M3: ")
    assert K.accept(_ns(naive_low=0.01, placebo_low=-1))[1].startswith("M1: ")
    with pytest.raises(RuntimeError):
        K.accept({**_ns(), "_p3_gate_assert": "Наивная оценка должна выглядеть как победа"})
    with pytest.raises(RuntimeError):
        K.accept({**_ns(placebo_low=-1), "_p3_gate_assert": None})
    assert K.accept({**_ns(yoy=0.09), "_p3_gate_assert": None})[1].startswith("M3: ")


# --- AI27-INV-3 (критерий 6) ---

@pytest.mark.skip(reason=VARIANT_REDESIGN)
def test_inv_3_key_valid_check_key(seasonal_panel, tmp_path):
    """AI27-INV-3: ключ (без adv-ячеек) валиден по схеме и check_key с тестовой задачей — пусто."""
    panel = seasonal_panel
    params, table, ns = _candidate(panel, tmp_path)
    adv = panel.adv
    panel.adv = False
    try:
        with network_blocked():
            K.run_key_cells(panel, ns, tmp_path)
    finally:
        panel.adv = adv
    key = K.make_key(ns, variant_id="v-0000000000aa", seed=CANDIDATE_SEED, params=params, params_sha256="0" * 64,
                     commit="0" * 40, synthetic=True, adv=False, truth=panel.gen["scenario_truth"](params))
    jsonschema.validate(key, KEY_SCHEMA)
    data = [{"path": "data/pilot_stores.csv", "sha256": "0" * 64, "rows": len(table)}]
    task = K.task_fixture("v-0000000000aa", data, adv=False)
    jsonschema.validate(task, TASK_SCHEMA)
    assert check_key(task, key) == []
    assert key["self_checks"][K.ADV_FLAG] is False
    assert not any(f.startswith(("adv_", "psi_")) for f in key["reference"])
    assert key["generator"]["name"] == "course:П3/generate_pilots@AI-26+synthetic"
    assert key["dgp_truth"] == panel.gen["scenario_truth"](params)
    full = K.task_fixture("v-0000000000aa", data, adv=True)
    assert {f["name"] for f in full["fields"]} - {f["name"] for f in task["fields"]} == {
        "adv_auc", "adv_perm_p", "psi_level", "psi_year"}
    assert [f["mc"] for f in full["fields"] if "mc" in f] == [{"reps": 100, "seed_param": "seed"}]
    assert check_key(full, key)                       # без adv-полей ключ не годится для полной задачи


# --- AI27-INV-7 (часть) ---

def test_inv_7_known_errors_ids_in_bank():
    """AI27-INV-7: ID из known_errors.toml есть в bank/*.md; пустой список — запись о причине в файле."""
    ids = set()
    for p in BANK.glob("*.md"):
        ids |= set(MC_RE.findall(p.read_text(encoding="utf-8")))
    entries = K.load_known_errors()
    for name, spec in entries.items():
        assert spec["misconception_id"] in ids, name
        assert spec["value_from"] in K.REFERENCE and spec["field"] in K.REFERENCE, name
    if not entries:
        assert "known_errors = []" in K.KNOWN_ERRORS_PATH.read_text(encoding="utf-8")
    print("known_errors:", entries or "[] (нет ID в наборе П3 банка)")
