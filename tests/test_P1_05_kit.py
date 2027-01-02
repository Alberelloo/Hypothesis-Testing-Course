"""P1-05-2: кит для сценария «снижение порога предоплаты» (specs/P1-05.md §6, I8, I11).

Проверяет: новый генератор ecom-prepay/1 детерминирован (P10), проходит P1–P9 и requires;
`prepaid` согласован с порогом группы на всех строках; ключ фиксирует контракты трёх метрик
(ITT-доля, guardrail-регистрация, отношение «средний чек первого заказа» через дельта-метод);
tools.var_ratio_delta / effect_estimate считают по явной формуле; диспетчер выбрал модуль по
`case.dgp`, а кейс без `dgp` идёт прежним путём; sha practice.ipynb П2–П7 равны записям ревью
(инвариант побайтности I11).

Пробный `case.toml` лежит в `.course-tools/work/p105/prepay-probe/` (не в репо): настоящий
кейс P1-05 делает волна 2, здесь нужен только валидный по ключам DGP-вход.
"""
import csv
import hashlib
import io
import json
import math
import shutil
import sys
import tomllib
from datetime import date, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from practice_kit import build as B        # noqa: E402
from practice_kit import dgp as DGP        # noqa: E402
from practice_kit import dgp_prepay as DP  # noqa: E402
from practice_kit import tools as T        # noqa: E402

KIT = ROOT / "practice-kit"
DOMAIN_PATH = KIT / "domains" / "ecom-marketplace" / "domain.toml"
WORK = ROOT / ".course-tools" / "work" / "p105"
PROBE_DIR = WORK / "prepay-probe"
PROBE_PATH = PROBE_DIR / "case.toml"
REVIEWS = KIT / "reviews"
P27 = ["p2-checkout-ecom", "p3-offline-ecom", "p4-sequential-ecom",
       "p6-cluster-ecom", "p5-bayes-ecom", "p7-final-ecom"]   # PF-6-3: p5-cluster → p6-cluster

PROBE_TOML = """schema = "practice-case/2"
id = "prepay-probe"
version = 1
title = "Пробный кейс P1-05-2: генератор ecom-prepay/1"
domain = "ecom-marketplace"
skeleton = "p1-clt-delta"
seed = 5100
dgp = "ecom-prepay/1"
brief = "Пробный кейс для теста кита."
[context]
history = "история"
change = "изменение"
owner = "владелец"
risk = "риск"
units = "единица"
if_primary_significant = "значим"
if_primary_missed = "не значим"
next_step_hold = "hold"
next_step_rollout = "rollout"
[params]
p_base = 0.22
effect_mid = 0.048
p_reg_base = 0.55
effect_reg = 0.004
share_b = 0.5
alpha = 0.05
power = 0.8
mde_abs = 0.012
srm_threshold = 0.001
threshold_a = 3000
threshold_b = 1500
n_dup_rows = 180
n_both_groups = 35
mobile_share = 0.55
prepay_voluntary = 0.35
[data]
visitors_per_day = 2800
days = 14
start_date = "2026-09-07"
[expect]
primary_significant = true
guard_harm_detected = false
ni_proven = true
[plan]
show = ["alpha", "power", "share_b", "srm_threshold", "visitors_per_day", "days", "start_date", "threshold_a", "threshold_b"]
decision_rule = "выкатка, если основная метрика значима и неухудшение доказано; иначе hold"
srm_rule = "p-value хи-квадрат ниже srm_threshold — эффекты не считаются"
[[plan.metrics]]
role = "primary"
metric = "metric_first_order"
kind = "share"
unit = "доля назначенных новых посетителей, совершивших ≥ 1 заказ в окне теста"
[[plan.metrics]]
role = "guardrail"
metric = "metric_registration"
kind = "share"
unit = "доля назначенных новых посетителей, зарегистрировавшихся в окне теста"
[[plan.metrics]]
role = "secondary"
metric = "metric_aov_first"
kind = "ratio"
unit = "отношение суммы выручки первых заказов к числу первых заказов; дисперсия считается по посетителям"
[plan.fields]
horizon_days = 30
mde_abs_plan = 0.012
guard_margin_rel = 0.05
guard_margin_abs = 0.0275
"""

REQUIRES = [
    {"id": "srm_ok", "metric": "srm_pvalue", "lo": 0.001, "hi": 1.0},
    {"id": "base_rate", "metric": "p_base", "lo": 0.05, "hi": 0.5},
]


@pytest.fixture(scope="module")
def domain():
    return tomllib.loads(DOMAIN_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def probe(domain):
    """Пробный кейс (в .course-tools/work, не в репо) + один прогон поиска сида и генерации."""
    PROBE_DIR.mkdir(parents=True, exist_ok=True)
    PROBE_PATH.write_text(PROBE_TOML, encoding="utf-8", newline="\n")
    inp = B.load_inputs(PROBE_PATH)
    case = inp["case"]
    seed, tries, state = DP.search_seed(case, domain, REQUIRES)
    assert seed is not None
    gen = DP.generate(seed, case, domain, REQUIRES, state=state)
    return {"case": case, "seed": seed, "tries": tries, "gen": gen}


def _csv_table(gen, name):
    text = gen["tables"][name].decode("utf-8")
    reader = csv.reader(io.StringIO(text))
    header = next(reader)
    return header, [dict(zip(header, row)) for row in reader]


def _sha(data):
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------- схема и диспетчер
def test_dgp_id_and_closed_key_sets():
    assert DP.DGP_ID == "ecom-prepay/1" == "ecom-prepay/1"
    assert DP.DGP_ID not in (DGP.DGP_ID,)
    assert B.DGP_IDS == (DGP.DGP_ID, DP.DGP_ID)
    assert DP.EXPECT_KEYS == B.EXPECT_KEYS
    assert {"effect_mid", "p_reg_base", "effect_reg", "threshold_a", "threshold_b"} <= set(DP.PARAM_KEYS)
    assert {"p_base", "p_reg_base"} <= set(DP.PARAM_KEYS)
    assert "prepay_voluntary" in DP.PARAM_KEYS
    assert DP.DATA_KEYS == frozenset(("visitors_per_day", "days", "start_date"))
    # новые наборы закрытые и не смешаны со старыми
    assert "guard_base" not in DP.PARAM_KEYS and "effect_primary" not in DP.PARAM_KEYS
    assert "users_per_day" not in DP.DATA_KEYS
    assert B.CASE_OPTIONAL == frozenset(("plan", "dgp", "seed_select"))
    assert "dgp_prepay" in B.DOMAIN_OPTIONAL and "dgp_prepay" not in B.DOMAIN_KEYS


def test_domain_additions_are_additive(domain):
    entities = domain["entities"]
    assert entities["metric_first_order"] == "конверсия в первый заказ у новых пользователей"
    assert entities["metric_registration"] == "доля регистраций"
    assert entities["metric_aov_first"] == "средний чек первого заказа"
    for key in ("metric_first_order_unit", "metric_registration_unit", "metric_aov_first_unit"):
        assert entities[key].strip()
    assert entities["table_visitors"] == "visitors.csv"
    assert entities["table_users"] == "users.csv"
    # старое не тронуто
    assert entities["metric_primary"] == "конверсия в заказ"
    assert entities["table_assign"] == "assignments.csv"
    assert entities["table_orders"] == "orders.csv"
    assert domain["dgp"]["id"] == "ecom-checkout/1"
    assert len(domain["tables"]) == 3 and domain["tables"][0]["name"] == "assignments"
    assert len(domain["plausible"]) == 4
    assert domain["fmt"]["ni_margin"] == "pp3" and domain["fmt"]["srm_threshold"] == "p3"
    assert domain["fmt"]["guard_margin_rel"] == "pct1"
    assert domain["fmt"]["threshold_a"] == "rub0" and domain["fmt"]["threshold_b"] == "rub0"
    prepay = domain["dgp_prepay"]
    assert prepay["id"] == "ecom-prepay/1" and prepay["path"] == "kit/dgp_prepay.py"
    assert len(prepay["basket_values"]) == len(prepay["basket_weights"]) == len(prepay["basket_values"])
    assert sum(prepay["basket_weights"]) == 1000
    assert [t["name"] for t in prepay["tables"]] == ["visitors", "users", "orders"]
    assert [t["file"] for t in prepay["tables"]] == ["visitors.csv", "users.csv", "orders.csv"]
    assert list(prepay["tables"][0]["columns"]) == ["visitor_id", "group", "assign_date", "platform"]
    assert list(prepay["tables"][1]["columns"]) == ["user_id", "visitor_id", "reg_date", "platform"]
    assert list(prepay["tables"][2]["columns"]) == ["order_id", "user_id", "order_date", "revenue",
                                                    "prepaid", "items"]
    assert {c["metric"] for c in prepay["plausible"]} == {
        "zero_share", "cv_check", "skew_check", "tail_mass_1pct"}
    assert all(c["source"].strip() for c in prepay["plausible"])


def test_dispatch_by_case_dgp_and_legacy_default(probe, domain):
    case = probe["case"]
    assert B._case_dgp_id(case) == DP.DGP_ID
    assert B._dgp_module(case) is DP
    assert B._dgp_path(case, domain) == "kit/dgp_prepay.py"
    legacy = B.load_inputs(KIT / "cases" / "p2-checkout-ecom" / "case.toml")
    assert "dgp" not in legacy["case"]
    assert B._case_dgp_id(legacy["case"]) == DGP.DGP_ID
    assert B._dgp_module(legacy["case"]) is DGP
    assert B._dgp_path(legacy["case"], legacy["domain"]) == "kit/dgp.py"
    with pytest.raises(B.BuildError):
        B._dgp_module({"dgp": "no-such-generator/1"})
    # прежние закрытые наборы ключей остались на месте
    assert {"guard_base", "effect_guard", "ni_margin"} <= set(B.PARAM_KEYS)
    assert "users_per_day" in B.DATA_KEYS


def test_preamble_tools_only_for_prepay_keeps_i11(probe, domain):
    """Новый блок tools.py печатается в преамбуле только у кейсов ecom-prepay/1; старым — прежний текст.

    P1-09: преамбула П1 = шапка (до `def sample_size`) + типизированный блок P1-09 от маркера.
    P1-10: строки-комментарии из преамбулы удалены (переключателя `P1_TOOLS_MODE` больше нет).
    """
    legacy = B.load_inputs(KIT / "cases" / "p2-checkout-ecom" / "case.toml")
    old = B._preamble_tools({"domain": legacy["domain"], "case": legacy["case"]})
    full = (KIT / "kit" / "tools.py").read_text(encoding="utf-8")
    head = full.split(B.TOOLS_P1_05_MARKER)[0].strip("\n")
    assert old.strip("\n") == head
    assert "def var_ratio_delta" not in old and "def ratio_effect" not in old
    assert "_format_number_v1" not in old
    assert not hasattr(B, "P1_TOOLS_MODE")
    new = B._preamble_tools({"domain": domain, "case": probe["case"]})
    for needle in ("def var_ratio_delta", "def effect_estimate", "rub"):
        assert needle in new
    assert "def ratio_effect" not in new
    # прежние функции в общем блоке не переписаны: до маркера — исходный текст
    assert "def z_test_means(" in old and "def sample_size(" in old
    # преамбула П1: шапка + типизированный блок ниже маркера, без строк-комментариев (P1-10 §4.1)
    block = new
    for needle in ("def effect_estimate", "def sample_size", "def var_ratio_delta",
                   "class RatioStats", "def ratio_delta_stats", "def format_number"):
        assert needle in block, needle
    for legacy_def in ("def z_test_props", "def ni_test", "def z_test_means", "def apply_decision_rule",
                       "def _diff_props", "def _format_number_v1", "def ratio_effect"):
        assert legacy_def not in block, legacy_def
    assert "_NORM" in block.split("def sample_size")[0]
    for line in block.split("\n"):
        assert not line.lstrip().startswith("#"), line


# ---------------------------------------------------------------- DGP: P1–P10, детерминизм, P9
def test_probe_search_and_all_plausibility_green(probe):
    gen = probe["gen"]
    assert gen["dgp"] == DP.DGP_ID and gen["seed"] == probe["seed"]
    assert gen["failed"] == [] and all(r["ok"] for r in gen["plausibility"])
    ids = [r["id"] for r in gen["plausibility"]]
    assert {f"P{i}" for i in range(1, 9)} <= set(ids) and "P10" in ids and "P9" not in ids
    assert all(r["ok"] for r in gen["requires"])
    assert {r["metric"] for r in gen["requires"]} == {"srm_pvalue", "p_base"}
    # поиск сида начинается от case.seed и история попыток записана
    assert probe["tries"][0]["seed"] == probe["case"]["seed"]
    assert probe["seed"] == probe["tries"][-1]["seed"] and probe["tries"][-1]["ok"]


def test_p9_stability(probe, domain):
    stab = DP.stability(probe["case"], domain, REQUIRES, seed=probe["seed"])
    assert stab["total"] == int(domain["seed"]["runs"]) == 20
    assert stab["accepted"] / stab["total"] >= stab["min_accept"]


def test_two_generations_identical_bytes(probe, domain):
    a = DP.generate(probe["seed"], probe["case"], domain, REQUIRES)
    b = DP.generate(probe["seed"], probe["case"], domain, REQUIRES)
    assert a["tables"] == b["tables"]
    assert all(_sha(a["tables"][k]) == _sha(b["tables"][k]) for k in a["tables"])
    assert a["truth"] == b["truth"]
    assert sorted(a["tables"]) == ["orders.csv", "users.csv", "visitors.csv"]


def test_tables_schema_and_zero_truth_columns(probe):
    gen, case = probe["gen"], probe["case"]
    int_cols = {"visitor_id", "user_id", "order_id", "revenue", "prepaid", "items"}
    date_cols = {"assign_date", "reg_date", "order_date"}
    for name in ("visitors.csv", "users.csv", "orders.csv"):
        header, rows = _csv_table(gen, name)
        assert rows and header == [c for c in header]
        assert len({tuple(r.values()) for r in rows}) >= 1
        blob = gen["tables"][name]
        assert b"\r" not in blob and blob.endswith(b"\n")
        for forbidden in DGP.FORBIDDEN_COLUMN_PARTS:
            assert all(forbidden not in c.lower() for c in header)
        for row in rows[:200]:
            for col, value in row.items():
                if col in int_cols:
                    assert value.lstrip("-").isdigit(), (name, col, value)
                elif col in date_cols:
                    assert len(value) == 10 and value[4] == value[7] == "-", (name, col, value)
    _, orders = _csv_table(gen, "orders.csv")
    for row in orders:
        assert int(row["prepaid"]) in (0, 1)
        assert int(row["revenue"]) > 0 and int(row["items"]) >= 1


# ---------------------------------------------------------------- контракты трёх метрик и prepaid
def _clean_view(gen, case):
    """Независимый (от массивов генератора) пересчёт очищенного населения по CSV."""
    _, visitors = _csv_table(gen, "visitors.csv")
    _, users = _csv_table(gen, "users.csv")
    _, orders = _csv_table(gen, "orders.csv")
    days = int(case["data"]["days"])
    start = date.fromisoformat(case["data"]["start_date"])
    end = start + timedelta(days=days - 1)

    vgroups = {}
    for v in visitors:
        vgroups.setdefault(int(v["visitor_id"]), set()).add(v["group"])
    both = {vid for vid, gs in vgroups.items() if len(gs) > 1}
    clean_groups = {vid: next(iter(gs)) for vid, gs in vgroups.items() if len(gs) == 1}

    # точные дубли строк заказов: убираем повторы полной строки, оставляя первую
    seen, unique = set(), []
    for o in orders:
        key = tuple(o.items())
        if key not in seen:
            seen.add(key)
            unique.append(o)
    dup_found = len(orders) - len(unique)

    user_visitor = {int(u["user_id"]): int(u["visitor_id"]) for u in users}
    new_users = {int(u["user_id"]) for u in users if int(u["visitor_id"]) > 0
                 and start.isoformat() <= u["reg_date"] <= end.isoformat()}
    existing_users = {int(u["user_id"]) for u in users if int(u["visitor_id"]) == 0}

    first = {}      # visitor_id -> (дата, выручка) самого раннего заказа
    for o in unique:
        uid = int(o["user_id"])
        vid = user_visitor.get(uid, -1)
        if vid not in clean_groups:
            continue
        if uid not in new_users:
            continue
        d, rev = o["order_date"], int(o["revenue"])
        if vid not in first or d < first[vid][0]:
            first[vid] = (d, rev)

    return {"visitors": visitors, "users": users, "orders": orders, "unique": unique,
            "vgroups": vgroups, "both": both, "clean_groups": clean_groups,
            "user_visitor": user_visitor, "new_users": new_users,
            "existing_users": existing_users, "first": first, "dup_found": dup_found,
            "start": start, "end": end}


def test_metric_contracts_against_csv(probe, domain):
    """primary — ITT по всем очищенным назначенным; guardrail — регистрации среди них; ratio — Σ/Σ."""
    gen, case = probe["gen"], probe["case"]
    obs = gen["truth"]["observed"]
    v = _clean_view(gen, case)
    groups = v["clean_groups"]
    n_a = sum(1 for g in groups.values() if g == "A")
    n_b = sum(1 for g in groups.values() if g == "B")
    assert (n_a, n_b) == (obs["n_a"], obs["n_b"]) == (gen["truth"]["counts"]["n_a"],
                                                     gen["truth"]["counts"]["n_b"])
    x_a = sum(1 for vid, g in groups.items() if g == "A" and vid in v["first"])
    x_b = sum(1 for vid, g in groups.items() if g == "B" and vid in v["first"])
    assert (x_a, x_b) == (obs["x_a"], obs["x_b"])
    # знаменатель — все назначенные очищенные, а не только зарегистрировавшиеся
    assert n_a + n_b == len(groups) == gen["truth"]["counts"]["visitors_rows_clean"]
    assert gen["truth"]["counts"]["users_new_clean"] < n_a + n_b

    primary = T.z_test_props(x_a, n_a, x_b, n_b, float(case["params"]["alpha"]))
    assert obs["p_a"] == pytest.approx(primary["p_a"], rel=1e-8, abs=1e-10)
    assert obs["p_b"] == pytest.approx(primary["p_b"], rel=1e-8, abs=1e-10)
    assert obs["effect_primary"] == pytest.approx(primary["effect"], rel=1e-8, abs=1e-10)
    assert obs["relative_primary"] == pytest.approx(primary["relative"], rel=1e-8, abs=1e-10)
    assert obs["se_primary"] == pytest.approx(primary["se"], rel=1e-8, abs=1e-10)
    assert obs["z_primary"] == pytest.approx(primary["z"], rel=1e-8, abs=1e-10)
    assert obs["p_primary"] == pytest.approx(primary["p_value"], rel=1e-8, abs=1e-10)
    assert tuple(obs["ci_primary"]) == pytest.approx(primary["ci"], rel=1e-8, abs=1e-10)

    reg_ids = set()
    for u in v["users"]:
        uid = int(u["user_id"])
        vid = int(u["visitor_id"])
        if vid in groups and uid in v["new_users"]:
            reg_ids.add(vid)
    g_a = sum(1 for vid, g in groups.items() if g == "A" and vid in reg_ids)
    g_b = sum(1 for vid, g in groups.items() if g == "B" and vid in reg_ids)
    assert (g_a, g_b) == (obs["g_a"], obs["g_b"])
    assert obs["reg_a"] == pytest.approx(g_a / n_a, rel=1e-9)
    assert obs["reg_b"] == pytest.approx(g_b / n_b, rel=1e-9)
    margin = float(case["plan"]["fields"]["guard_margin_rel"]) * float(case["params"]["p_reg_base"])
    assert margin == pytest.approx(0.0275)
    assert obs["guard_margin_abs"] == pytest.approx(margin) == pytest.approx(obs["reg_margin_abs"])
    ni = T.ni_test(g_a, n_a, g_b, n_b, margin, float(case["params"]["alpha"]))
    assert obs["effect_guard"] == pytest.approx(ni["effect"], rel=1e-8, abs=1e-10)
    assert obs["se_guard"] == pytest.approx(ni["se"], rel=1e-8, abs=1e-10)
    assert obs["p_harm"] == pytest.approx(ni["p_harm"], rel=1e-8, abs=1e-10)
    # односторонний z-тест на «рост в B» — со стандартной ошибкой при H0 (объединённая доля)
    guard = T.z_test_props(g_a, n_a, g_b, n_b, float(case["params"]["alpha"]), alternative="greater")
    assert obs["p_guard_one_sided"] == pytest.approx(guard["p_value"], abs=5e-10)
    assert obs["ni_upper"] == pytest.approx(ni["upper"]) == pytest.approx(obs["reg_upper"])
    assert obs["ni_p"] == pytest.approx(ni["p_ni"], abs=5e-10)
    assert obs["p_ni"] == pytest.approx(obs["ni_p"], abs=1e-12)
    assert obs["ni_proven"] == ni["proven"] == gen["truth"]["verdict"]["ni_proven"]
    assert gen["truth"]["verdict"]["primary_significant"] == (
        primary["p_value"] < float(case["params"]["alpha"]) and primary["ci"][0] > 0)
    # вред по guardrail — выход за границу плана: неухудшение не доказано
    assert gen["truth"]["verdict"]["guard_harm_detected"] == (not ni["proven"])
    assert ni["proven"] and gen["truth"]["verdict"]["ni_proven"]
    assert gen["truth"]["verdict"]["guard_harm_detected"] is False
    assert gen["truth"]["verdict"]["decision"] == T.apply_decision_rule(primary, ni, float(case["params"]["alpha"]))

    # ratio: (X_i, Y_i) на уровне посетителя; X — выручка первого (самого раннего) заказа, иначе 0
    def pair(group):
        xs, ys = [], []
        for vid, g in groups.items():
            if g != group:
                continue
            if vid in v["first"]:
                xs.append(float(v["first"][vid][1]))
                ys.append(1.0)
            else:
                xs.append(0.0)
                ys.append(0.0)
        return xs, ys

    xa, ya = pair("A")
    xb, yb = pair("B")
    ra, va = T.var_ratio_delta(xa, ya)
    rb, vb = T.var_ratio_delta(xb, yb)
    assert obs["r_a"] == pytest.approx(ra, rel=1e-9, abs=1e-8)
    assert obs["r_b"] == pytest.approx(rb, rel=1e-9, abs=1e-8)
    assert obs["var_ratio_a"] == pytest.approx(va, rel=1e-8, abs=1e-10)
    assert obs["var_ratio_b"] == pytest.approx(vb, rel=1e-8, abs=1e-10)
    # оракул легаси-формулы ratio_effect (удалена из tools.py в P1-09-2): нормальная аппроксимация
    from statistics import NormalDist
    eff_alpha = float(case["params"]["alpha"])
    eff = rb - ra
    eff_se = math.sqrt(va + vb)
    eff_z = eff / eff_se
    eff_ci = (eff - NormalDist().inv_cdf(1 - eff_alpha / 2) * eff_se,
              eff + NormalDist().inv_cdf(1 - eff_alpha / 2) * eff_se)
    assert obs["effect_ratio"] == pytest.approx(eff, rel=1e-8, abs=1e-8)
    assert obs["relative_ratio"] == pytest.approx(eff / ra, rel=1e-8, abs=1e-10)
    assert obs["se_ratio"] == pytest.approx(eff_se, rel=1e-8, abs=1e-8)
    assert obs["p_ratio"] == pytest.approx(math.erfc(abs(eff_z) / math.sqrt(2.0)), rel=1e-8, abs=1e-10)
    assert tuple(obs["ci_ratio"]) == pytest.approx(eff_ci, rel=1e-8, abs=1e-8)
    # ratio — именно отношение сумм, а не среднее индивидуальных отношений
    assert ra == pytest.approx(sum(xa) / sum(ya), rel=1e-12)


def test_population_truth_matches_grid(probe, domain):
    """params-истина p_a, p_b, aov_first_a/b — популяционные отношения из решётки и вероятностей."""
    case = probe["case"]
    tp = probe["gen"]["truth"]["params"]
    params, gen = case["params"], domain["dgp_prepay"]
    import numpy as np
    values = np.asarray(gen["basket_values"], dtype=float)
    weights = np.asarray(gen["basket_weights"], dtype=float)
    q = weights / weights.sum()
    mid = (values >= float(params["threshold_b"])) & (values < float(params["threshold_a"]))
    r_a = float(params["p_reg_base"])
    r_b = r_a + float(params["effect_reg"])
    b0, e = float(params["p_base"]), float(params["effect_mid"])
    # p_base — ITT-вероятность; условная среди зарегистрировавшихся = (p_base + e·mid)/p_reg_base
    p_a = r_a * b0 / r_a
    p_b = r_b * (b0 + e * q[mid].sum()) / r_a
    aov_a = float((q * values).sum())
    aov_b = float((q * values * (b0 + e * mid)).sum() / (b0 + e * q[mid].sum()))
    assert tp["p_a"] == pytest.approx(p_a, abs=5e-10) == pytest.approx(b0, abs=5e-10)
    assert tp["p_b"] == pytest.approx(p_b, abs=5e-10)
    assert tp["effect_primary"] == pytest.approx(p_b - p_a, abs=5e-10)
    assert tp["aov_first_a"] == pytest.approx(aov_a, abs=5e-8)
    assert tp["aov_first_b"] == pytest.approx(aov_b, abs=5e-8)
    assert tp["effect_guard"] == pytest.approx(float(params["effect_reg"]), abs=5e-10)
    # стартовый ориентир калибровки: средний effect_primary ≈ 0.014, относительно ≈ +6 %
    assert tp["effect_primary"] == pytest.approx(0.014, abs=0.001)
    assert tp["relative_primary"] == pytest.approx(0.06, abs=0.01)
    # «средний чек первого заказа» — отношение, и в группе B он не падает по построению сетки
    assert aov_b - aov_a > 0
    # P7: truth-параметры и наблюдаемое — в допуске k стандартных ошибок
    obs = probe["gen"]["truth"]["observed"]
    k = float(domain["p7"]["k"])
    for name, true_key, se_key in (("effect_primary", "effect_primary", "se_primary"),
                                   ("effect_guard", "effect_guard", "se_guard"),
                                   ("effect_ratio", "effect_ratio", "se_ratio")):
        assert abs(obs[name] - tp[true_key]) <= k * obs[se_key]


def test_prepaid_matches_group_threshold_all_rows(probe):
    """P1-07 §5.2: от порога и выше prepaid = 1; ниже порога — выбор покупателя (оба значения).

    Одностороннее правило: нарушение — только постоплата там, где она обязательна. Доли постоплаты
    среди правомочных в обеих группах — в коридоре I4 (0.3; 0.9) и совпадают с ключом.
    """
    gen, case = probe["gen"], probe["case"]
    obs = gen["truth"]["observed"]
    v = _clean_view(gen, case)
    groups = v["clean_groups"]
    tp = gen["truth"]["params"]
    ta, tb = int(tp["threshold_a"]), int(tp["threshold_b"])
    assert (ta, tb) == (int(case["params"]["threshold_a"]), int(case["params"]["threshold_b"]))
    seen = set()
    for o in v["unique"]:
        uid = int(o["user_id"])
        vid = v["user_visitor"][uid]
        rev, pre = int(o["revenue"]), int(o["prepaid"])
        if vid == 0:
            if rev >= ta:
                assert pre == 1, uid
            else:
                assert pre in (0, 1), uid
        elif vid in groups:
            thr = tb if groups[vid] == "B" else ta
            if rev >= thr:
                assert pre == 1, (vid, rev, pre)
            else:
                assert pre in (0, 1), (vid, rev, pre)
            seen.add(vid)
        elif vid in v["both"]:
            # у посетителя из обеих групп граница неоднозначна: проверяем только безусловное — выше
            # обеих границ предоплата обязательна
            if rev >= max(ta, tb):
                assert pre == 1, vid
    assert seen, "в очищенном населении не оказалось ни одного заказа"
    # и счётчик нарушений в ключе — ноль
    p1 = {r["metric"]: r["value"] for r in gen["plausibility"] if r["id"] == "P1"}
    assert p1["prepaid_threshold_violations"] == 0
    # границы порогов в ключе — те, что в case
    assert (tp["threshold_a"], tp["threshold_b"]) == (3000, 1500)
    assert tp["prepay_voluntary"] == 0.35 == float(case["params"]["prepay_voluntary"])
    # доли постоплаты среди правомочных (заказы ниже порога своей группы) — по CSV и по ключу
    for group, thr in (("A", ta), ("B", tb)):
        eligible = [int(o["prepaid"]) for o in v["unique"]
                    if v["user_visitor"][int(o["user_id"])] in groups
                    and groups[v["user_visitor"][int(o["user_id"])]] == group
                    and int(o["revenue"]) < thr]
        assert eligible and 0.3 < 1.0 - sum(eligible) / len(eligible) < 0.9, group
        share = 1.0 - sum(eligible) / len(eligible)
        assert obs["postpay_eligible_a" if group == "A" else "postpay_eligible_b"] == pytest.approx(share)


def test_truth_counts_and_money(probe):
    gen = probe["gen"]
    tr = gen["truth"]
    cnt, obs, tp = tr["counts"], tr["observed"], tr["params"]
    assert cnt["dup_rows"] == 180 == cnt["orders_rows_raw"] - cnt["orders_after_dups"]
    assert cnt["both_group_visitors"] == 35 and cnt["both_rows"] == 70
    assert cnt["visitors_rows_raw"] == 39200 + 35
    assert cnt["visitors_rows_clean"] == 39165 == cnt["n_a"] + cnt["n_b"]
    assert cnt["existing_orders"] == 300 and cnt["users_existing"] == 300
    assert cnt["first_orders"] == obs["x_a"] + obs["x_b"] == cnt["first_orders_a"] + cnt["first_orders_b"]
    assert cnt["registered"] == obs["g_a"] + obs["g_b"]
    assert cnt["repeat_orders"] < cnt["first_orders"] and cnt["repeat_orders"] > 0
    # деньги — из контракта: выручка на посетителя = конверсия × средний чек первого заказа
    assert obs["rev_per_visitor_a"] == pytest.approx(obs["p_a"] * obs["r_a"], rel=1e-9)
    assert obs["rev_per_visitor_b"] == pytest.approx(obs["p_b"] * obs["r_b"], rel=1e-9)
    assert obs["delta_rev_per_visitor"] == pytest.approx(obs["rev_per_visitor_b"] - obs["rev_per_visitor_a"])
    vpd = float(probe["case"]["data"]["visitors_per_day"])
    assert obs["delta_first_orders_per_day"] == pytest.approx(obs["effect_primary"] * vpd)
    assert obs["delta_rev_per_day_full"] == pytest.approx(obs["delta_rev_per_visitor"] * vpd)
    assert obs["forecast_delta_30d"] == pytest.approx(obs["delta_rev_per_day_full"] * 30)
    assert obs["horizon_days"] == 30
    # SRM
    assert 0.0 <= obs["srm_pvalue"] <= 1.0 and obs["srm_pvalue"] == pytest.approx(obs["srm_p"])
    assert obs["share_b_hat"] == pytest.approx(obs["n_b"] / (obs["n_a"] + obs["n_b"]), rel=1e-8)
    assert obs["srm_chi2"] >= 0.0
    # MC (P8) записан в ключ
    assert tr["mc"]["repeats"] == 10000 and tr["mc"]["seed"] == 2026
    assert 0.0 <= tr["mc"]["fpr"] <= 1.0 and 0.0 <= tr["mc"]["power"] <= 1.0


# ---------------------------------------------------------------- tools: var_ratio_delta / effect_estimate
def test_var_ratio_delta_explicit_formula():
    x = [12.0, 0.0, 30.5, 0.0, 7.25, 0.0, 18.0, 41.0]
    y = [1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 1.0]
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    sxx = sum((v - mx) ** 2 for v in x) / (n - 1)
    syy = sum((v - my) ** 2 for v in y) / (n - 1)
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y)) / (n - 1)
    want_var = (sxx / my ** 2 - 2.0 * mx * sxy / my ** 3 + mx ** 2 * syy / my ** 4) / n
    r, var = T.var_ratio_delta(x, y)
    assert r == pytest.approx(sum(x) / sum(y), rel=1e-14)
    assert var == pytest.approx(want_var, rel=1e-13)
    # эквивалентная линеаризованная форма Var(X − rY)/(n·Ȳ²) считается по тем же s с ddof=1
    lin = sum(((a - r * b) - (mx - r * my)) ** 2 for a, b in zip(x, y)) / (n - 1) / (n * my ** 2)
    assert var == pytest.approx(lin, rel=1e-12)
    with pytest.raises(ValueError):
        T.var_ratio_delta([1.0, 2.0], [0.0, 0.0])
    with pytest.raises(ValueError):
        T.var_ratio_delta([1.0], [1.0])


def test_ratio_effect_normal_approximation():
    """Оракул легаси-формулы ratio_effect: effect = r_B − r_A, SE = sqrt(var_a + var_b), нормальный ДИ."""
    ra, var_a, rb, var_b, alpha = 1700.0, 900.0, 1800.0, 1100.0, 0.05
    # пары (x, y) с y = [1, 1] и n = 2 дают r̂ = mean(x) и Var(r̂) = выборочной дисперсии x
    xa, ya = [ra - math.sqrt(var_a), ra + math.sqrt(var_a)], [1.0, 1.0]
    xb, yb = [rb - math.sqrt(var_b), rb + math.sqrt(var_b)], [1.0, 1.0]
    out = T.effect_estimate((xa, ya), (xb, yb), metric="ratio", alpha=alpha)
    eff = rb - ra
    se = math.sqrt(var_a + var_b)
    z = eff / se
    from statistics import NormalDist
    zc = NormalDist().inv_cdf(1 - alpha / 2)
    assert out["effect"] == pytest.approx(eff)
    assert out["relative"] == pytest.approx(eff / ra)
    assert out["se"] == pytest.approx(se)
    assert out["z"] == pytest.approx(z)
    assert tuple(out["ci"]) == pytest.approx((eff - zc * se, eff + zc * se))
    assert out["p_value"] == pytest.approx(math.erfc(abs(z) / math.sqrt(2.0)))
    assert out["estimate_a"] == pytest.approx(ra) and out["estimate_b"] == pytest.approx(rb)
    # alpha меняет только интервал, не p-value
    narrow = T.effect_estimate((xa, ya), (xb, yb), metric="ratio", alpha=0.01)
    assert tuple(narrow["ci"])[1] > out["ci"][1] and narrow["p_value"] == out["p_value"]


def test_tools_format_rub_and_pct1():
    assert T.format_number(3000, "rub0") == "3 000 ₽"
    assert T.format_number(1500, "rub0") == "1 500 ₽"
    assert T.format_number(0.05, "pct1") == "5.0 %"
    # прежние форматы не изменились
    assert T.format_number(0.012, "f4") == "0.0120"
    assert T.format_number(1234, "int") == "1234"


# ---------------------------------------------------------------- I11: П2–П7 побайтно прежние
@pytest.mark.parametrize("case_id", P27)
def test_i11_p2_p7_build_matches_review_sha(case_id, tmp_path):
    """sha256 practice.ipynb П2–П7 = записи practice-kit/reviews/<case>@1.json (сборка заново)."""
    out = tmp_path / case_id
    summary = B.build(case_id, out=out, reviewer="tests/test_P1_05_kit.py")
    review = json.loads((REVIEWS / f"{case_id}@1.json").read_text(encoding="utf-8"))
    sha = _sha((out / "practice.ipynb").read_bytes())
    assert sha == review["notebook_sha256"], f"{case_id}: практика изменилась после правок кита"
    assert summary["manifest"]["notebook_sha256"] == sha
    assert summary["manifest"]["dgp"]["id"] == DGP.DGP_ID
    assert summary["manifest"]["dgp"]["sha256"] == _sha((KIT / "kit" / "dgp.py").read_bytes())
    # P1-10 §4.3.4/I6: у П2–П7 extra_rubrics нет — rubrics.md байт-в-байт по прежней формуле
    skel_dir = B.load_inputs(KIT / "cases" / case_id / "case.toml")["skel_dir"]
    skel = tomllib.loads((skel_dir / "skeleton.toml").read_text(encoding="utf-8"))
    step_of = {b["id"]: b for b in skel["block"] if "kind" in b and "step" in b}
    parts = [
        f"## {b['title']}\n\n{(skel_dir / b['step']['rubric']).read_text(encoding='utf-8').strip()}"
        for b in step_of.values()]
    for ref in skel.get("extra_rubrics", []):      # PF-2-2: у П2 /4 extra_rubrics (как у П1)
        text = (skel_dir / ref).read_text(encoding="utf-8").strip()
        title = next(ln for ln in text.split("\n") if ln.startswith("# "))[2:].strip()
        parts.append(f"## {title}\n\n{text}")
    expect = "\n\n".join(parts) + "\n"
    assert (out / "rubrics.md").read_text(encoding="utf-8") == expect, case_id
