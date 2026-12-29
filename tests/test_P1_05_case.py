"""P1-05-3: кейс П1 «Снижение порога предоплаты для новых пользователей» (specs/P1-05.md §4–§5).

Проверяет: case.toml (легенда, план из трёх метрик, параметры DGP), отсутствие подсказок в студенческих
текстах, студенческий /4-ноутбук (8 ячеек, данные = база), реестр чисел и его использование, ключ и
числа канонического сида, стабильность вердиктов, тексты разбора на соседних сидах (I10), отчёт K3
из пяти разделов и согласованность чисел с ключом.
"""
import hashlib
import json
import re
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from practice_kit import build as B      # noqa: E402
from practice_kit import schema as S     # noqa: E402
import p1_02_baseline as BASE            # noqa: E402

KIT = ROOT / "practice-kit"
SKEL = KIT / "skeletons" / "p1-clt-delta"
CASE = "p1-clt-delta-ecom"
CASE_DIR = KIT / "cases" / CASE
TPL = CASE_DIR / "llm" / "templates.toml"
REVIEW = KIT / "reviews" / f"{CASE}@1.json"
ALLOWED = [0.001, 0.05, 0.95, 1.0, 2.0]
NUMBERS_COUNT = 88
HINTS = ["дубл", "обеих группах", "пересечени", "дельта-метод", "z-тест", "srm", "mde",
         "хи-квадрат", "non-inferiority"]
LEGEND_START = "На маркетплейсе есть предоплата, обязательная от некоторого порога стоимости заказа в рублях."
LEGEND_GUARD = "Guardrail — доля новых регистраций не выросла больше чем на пять процентов"


@pytest.fixture(scope="module")
def kit(tmp_path_factory):
    out = tmp_path_factory.mktemp("p1_05_case") / "kit"
    summary = B.build(CASE, out=out, reviewer="tests/test_P1_05_case.py")
    load = lambda name: json.loads((out / name).read_text(encoding="utf-8"))   # noqa: E731
    return {"out": out, "summary": summary, "manifest": load("manifest.json"), "numbers": load("numbers.json"),
            "truth": load("data/truth.json"), "nb": load("practice.ipynb"),
            "student": load("student/practice.ipynb"), "plan": load("data/plan.json")}


def _src(cell):
    return cell["source"] if isinstance(cell["source"], str) else "".join(cell["source"])


def _nums(kit):
    return {row["key"]: row for row in kit["numbers"]}


def _case():
    return tomllib.loads((CASE_DIR / "case.toml").read_text(encoding="utf-8"))


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def test_case_toml_contract():
    case = _case()
    assert case["title"] == "Практика 1: снижение порога предоплаты для новых пользователей"
    assert case["id"] == CASE and case["skeleton"] == "p1-clt-delta" and case["domain"] == "ecom-marketplace"
    assert case["dgp"] == "ecom-prepay/1" and case["seed"] == 5100
    assert case["params"] == {
        "p_base": 0.22, "effect_mid": 0.048, "p_reg_base": 0.55, "effect_reg": 0.004, "share_b": 0.5,
        "alpha": 0.05, "power": 0.8, "mde_abs": 0.012, "srm_threshold": 0.001,
        "threshold_a": 3000, "threshold_b": 1500, "n_dup_rows": 180, "n_both_groups": 35, "mobile_share": 0.55,
    }
    assert case["data"] == {"visitors_per_day": 2800, "days": 14, "start_date": "2026-09-07"}
    assert case["expect"] == {"primary_significant": True, "guard_harm_detected": False, "ni_proven": True}
    plan = case["plan"]
    assert [m["role"] for m in plan["metrics"]] == ["primary", "guardrail", "secondary"]
    assert [m["metric"] for m in plan["metrics"]] == [
        "metric_first_order", "metric_registration", "metric_aov_first"]
    assert [m["kind"] for m in plan["metrics"]] == ["share", "share", "ratio"]
    assert plan["fields"] == {"horizon_days": 30, "mde_abs_plan": 0.012,
                              "guard_margin_rel": 0.05, "guard_margin_abs": 0.0275}
    assert "guard_margin_rel" not in case["params"] and "guard_margin_rel" not in case["data"]
    show = set(plan["show"])
    assert {"alpha", "power", "share_b", "srm_threshold", "visitors_per_day", "days", "start_date",
            "threshold_a", "threshold_b"} <= show
    assert "выкатка, если" in plan["decision_rule"] and "справочно" in plan["decision_rule"]
    assert "хи-квадрат" in plan["srm_rule"] and "srm_threshold" in plan["srm_rule"]
    # context: обязательные ключи на месте
    assert set(B.CONTEXT_KEYS) <= set(case["context"])


def test_brief_legend_and_no_hints():
    case = _case()
    brief, context = case["brief"], case["context"]
    assert LEGEND_START in brief and LEGEND_GUARD in brief
    assert "один заказ на аккаунт и бросили" in brief
    assert "трёх тысяч" in brief and "полутора тысяч" in brief
    assert "3000" not in brief and "1500" not in brief  # пороги словами; цифры — только в plan.json
    texts = {"brief": brief, **context, "I": (SKEL / "text" / "I.md").read_text(encoding="utf-8"),
             "DATA": (SKEL / "text" / "DATA.md").read_text(encoding="utf-8"),
             "TASK": (SKEL / "text" / "TASK.md").read_text(encoding="utf-8")}
    for name, text in texts.items():
        low = text.lower()
        for word in HINTS:
            # латинские аббревиатуры ищем целым словом: srm_threshold/mde_abs_plan — это ключи плана
            pattern = rf"(?<![a-z_]){re.escape(word)}(?![a-z_])" if word.isascii() else re.escape(word)
            assert not re.search(pattern, low), (name, word)
    assert "{{n." not in texts["I"] and "{{n." not in texts["DATA"] and "{{n." not in texts["TASK"]
    # нейтральные факты: рандомизация — новый посетитель, пороги и оплата при получении
    assert "новый посетитель" in brief and "при получении" in brief


def test_plan_json_three_metrics(kit):
    plan = kit["plan"]
    assert [m["role"] for m in plan["metrics"]] == ["primary", "guardrail", "secondary"]
    assert [m["kind"] for m in plan["metrics"]] == ["share", "share", "ratio"]
    assert [m["name"] for m in plan["metrics"]] == [
        "конверсия в первый заказ у новых пользователей", "доля регистраций", "средний чек первого заказа"]
    assert plan["metrics"][0]["unit"] == "доля назначенных новых посетителей, совершивших ≥ 1 заказ в окне теста"
    assert plan["metrics"][1]["unit"] == "доля назначенных новых посетителей, зарегистрировавшихся в окне теста"
    assert "первых заказов" in plan["metrics"][2]["unit"]
    assert plan["alpha"] == 0.05 and plan["power"] == 0.8 and plan["share_b"] == 0.5
    assert plan["srm_threshold"] == 0.001 and plan["visitors_per_day"] == 2800 and plan["days"] == 14
    assert plan["start_date"] == "2026-09-07"
    assert plan["threshold_a"] == 3000 and plan["threshold_b"] == 1500
    assert plan["horizon_days"] == 30 and plan["mde_abs_plan"] == 0.012
    assert plan["guard_margin_rel"] == 0.05 and plan["guard_margin_abs"] == 0.0275
    assert "справочно" in plan["decision_rule"] and "guardrail" in plan["decision_rule"]


def test_student_notebook_8_cells_and_data(kit):
    st = kit["student"]["cells"]
    assert len(st) == 8
    assert all(c["cell_type"] == "markdown" for c in st[:5])
    assert _src(st[4]) == "# Решение\n"
    assert all(c["cell_type"] == "code" and _src(c) == "" for c in st[5:])
    # первые четыре ячейки — те же, что у teacher
    for i in range(4):
        assert st[i]["source"] == kit["nb"]["cells"][i]["source"]
    names = sorted(p.name for p in (kit["out"] / "student" / "data").iterdir())
    assert names == ["orders.csv", "plan.json", "users.csv", "visitors.csv"]
    assert not (kit["out"] / "student" / "data" / "truth.json").exists()
    # в студентских markdown-ячейках — только числа allowed ∪ ORG и нет плейсхолдеров
    for cell in st:
        if cell["cell_type"] != "markdown":
            continue
        text = _src(cell)
        assert "{{" not in text and "}}" not in text
        for tok, value, _sig, _line in B._tokens(text):
            assert value in ALLOWED or tok in S.ORG_CONSTANTS, (cell.get("id"), tok)
    story = _src(st[0]).split("\n\n", 1)[1].strip().split("\n", 1)[0]
    assert story.startswith("Вы — аналитик маркетплейса")
    # студентские данные = побайтно teacher-базе (кроме truth.json)
    for name in ("visitors.csv", "users.csv", "orders.csv", "plan.json"):
        assert (kit["out"] / "student" / "data" / name).read_bytes() == (kit["out"] / "data" / name).read_bytes()


def test_task_five_questions_and_crit_four_aspects(kit):
    st = kit["student"]["cells"]
    task = _src(st[2])
    items = re.findall(r"(?m)^- (.+)$", task)
    assert len(items) == 5
    assert "Решение → основание → условия → следующий шаг" in task.split("\n- ", 1)[0]
    assert "Логи за окно теста" in items[0] and items[0].endswith("доверять?")
    assert "планом" in items[1] and "эффекта хватит" in items[1]
    assert items[2].startswith("Какой эффект по каждой метрике")
    assert "таблица и график" in items[3]
    assert "сколько денег" in items[4] and "риски" in items[4]
    crit = _src(st[3])
    for aspect in ("Выбор подхода и основание", "Условия применимости", "Артефакт", "Решение и следующий шаг"):
        assert aspect in crit
    for word in HINTS:
        assert word not in task.lower() and word not in crit.lower()


def test_numbers_registry_count_and_all_used(kit):
    rows = kit["numbers"]
    assert kit["summary"]["numbers"] == len(rows) == NUMBERS_COUNT
    keys = {row["key"] for row in rows}
    required = {
        "visitors_raw", "both_group_visitors", "visitors_clean", "n_a", "n_b", "users_new", "users_existing",
        "orders_raw", "dup_rows", "orders_after_dups", "orders_clean", "first_orders", "repeat_orders",
        "existing_orders", "prepaid_mismatches",
        "srm_chi2", "share_b_hat", "srm_p", "p_a_hat", "p_pool", "mde_share_abs", "mde_share_rel",
        "mde_abs_plan", "n_min_share", "volume_share", "r_a", "se_ratio_a", "r_b", "se_ratio_b",
        "mde_ratio_abs", "mde_ratio_rel", "mde_ratio_vs_effect", "reg_margin_abs",
        "conv_a", "conv_b", "conv_effect", "conv_rel", "conv_se", "conv_p", "conv_ci_lo", "conv_ci_hi",
        "reg_a", "reg_b", "reg_effect", "reg_se", "reg_p_harm", "reg_upper", "p_ni",
        "aov_a", "aov_b", "aov_effect", "aov_rel", "aov_se", "aov_p", "aov_ci_lo", "aov_ci_hi",
        "naive_se_a", "naive_se_b", "naive_vs_delta",
        "decision", "aov_vs_zero", "table_rows", "panels", "ci_half_share", "ci_half_reg", "ci_half_ratio",
        "horizon_days", "rev_per_visitor_a", "rev_per_visitor_b", "delta_rev_per_visitor",
        "delta_first_orders_per_day", "delta_rev_per_day_full", "forecast_delta_30d",
        "forecast_first_orders_30d", "decision_sections", "next_step",
    }
    assert required <= keys
    texts = TPL.read_text(encoding="utf-8") + "".join(
        p.read_text(encoding="utf-8") for p in (SKEL / "text").glob("*.md"))
    for row in rows:
        if row["kind"] == "constant":
            continue
        assert "{{n." + row["key"] + "}}" in texts, row["key"]
    # решений-заглушек нет: строки зависят от чисел
    values = {r["key"]: r["value"] for r in rows}
    assert values["volume_share"] == ("хватает" if values["mde_share_abs"] <= values["mde_abs_plan"] else "не хватает")


def test_canonical_numbers_and_verdict(kit):
    nums = _nums(kit)
    values = {k: v["value"] for k, v in nums.items()}
    truth = kit["truth"]
    obs = truth["observed"]
    assert kit["manifest"]["seed"] == kit["summary"]["seed"] == BASE.CANONICAL_SEED == 5101
    assert truth["seed"] == 5101 and truth["dgp"] == "ecom-prepay/1"
    verdict = truth["verdict"]
    case = _case()
    assert verdict["primary_significant"] == case["expect"]["primary_significant"] is True
    assert verdict["guard_harm_detected"] == case["expect"]["guard_harm_detected"] is False
    assert verdict["ni_proven"] == case["expect"]["ni_proven"] is True
    assert verdict["decision"] == "rollout" and values["decision"] == "rollout"
    # числа реестра согласованы с ключом
    pairs = {"conv_a": obs["p_a"], "conv_b": obs["p_b"], "conv_effect": obs["effect_primary"],
             "conv_rel": obs["relative_primary"], "conv_se": obs["se_primary"], "conv_p": obs["p_primary"],
             "conv_ci_lo": obs["ci_primary"][0], "conv_ci_hi": obs["ci_primary"][1],
             "reg_a": obs["reg_a"], "reg_b": obs["reg_b"], "reg_effect": obs["effect_guard"],
             "reg_se": obs["se_guard"], "reg_upper": obs["ni_upper"], "p_ni": obs["p_ni"],
             "aov_a": obs["r_a"], "aov_b": obs["r_b"], "aov_effect": obs["effect_ratio"],
             "aov_rel": obs["relative_ratio"], "aov_se": obs["se_ratio"], "aov_p": obs["p_ratio"],
             "aov_ci_lo": obs["ci_ratio"][0], "aov_ci_hi": obs["ci_ratio"][1],
             "r_a": obs["r_a"], "r_b": obs["r_b"], "se_ratio_a": obs["se_ratio_a"],
             "se_ratio_b": obs["se_ratio_b"],
             "share_b_hat": obs["share_b_hat"], "srm_p": obs["srm_p"], "srm_chi2": obs["srm_chi2"],
             "reg_margin_abs": obs["guard_margin_abs"], "rev_per_visitor_a": obs["rev_per_visitor_a"],
             "rev_per_visitor_b": obs["rev_per_visitor_b"],
             "delta_rev_per_visitor": obs["delta_rev_per_visitor"],
             "delta_first_orders_per_day": obs["delta_first_orders_per_day"],
             "delta_rev_per_day_full": obs["delta_rev_per_day_full"],
             "forecast_delta_30d": obs["forecast_delta_30d"], "horizon_days": obs["horizon_days"]}
    for key, want in pairs.items():
        assert values[key] == pytest.approx(want, rel=1e-8, abs=1e-9), key
    assert values["mde_share_rel"] == pytest.approx(values["mde_share_abs"] / values["p_a_hat"], abs=1e-12)
    assert values["n_min_share"] == 39153
    assert values["volume_share"] == "хватает" and values["mde_ratio_vs_effect"] == "больше"
    assert values["aov_vs_zero"] == "интервал накрывает ноль"
    # R2: наивная SE по первым заказам и строка сравнения с дельта-методом
    assert values["naive_se_a"] == pytest.approx(27.3257, abs=1e-3)
    assert values["naive_se_b"] == pytest.approx(25.6571, abs=1e-3)
    assert values["naive_vs_delta"] == "совпадают до округления"
    assert abs(values["naive_se_a"] - values["se_ratio_a"]) < 0.01
    assert abs(values["naive_se_b"] - values["se_ratio_b"]) < 0.01
    assert values["decision_sections"] == 5
    assert values["next_step"].startswith("Выкатить снижение порога")
    # счётчики ключа
    cnt = truth["counts"]
    assert values["visitors_raw"] == cnt["visitors_rows_raw"] == 39235
    assert values["both_group_visitors"] == cnt["both_group_visitors"] == 35
    assert values["visitors_clean"] == cnt["visitors_rows_clean"] == 39165
    assert values["dup_rows"] == cnt["dup_rows"] == 180
    assert values["first_orders"] == cnt["first_orders"] == 8955
    assert values["repeat_orders"] == cnt["repeat_orders"] == 910
    assert values["existing_orders"] == cnt["existing_orders"] == 300
    assert values["prepaid_mismatches"] == 0
    # P1–P10 зелёные и устойчивость не ниже нормы
    assert all(r["ok"] for r in kit["manifest"]["plausibility"])
    stab = kit["manifest"]["seed_stability"]
    assert stab["accepted"] / stab["total"] >= stab["min_accept"] and stab["failed"]


def test_teacher_notebook_32_cells(kit):
    cells = kit["nb"]["cells"]
    assert len(cells) == 32
    assert [cells[i]["metadata"]["practice"]["kind"] for i in range(4)] == ["brief", "data", "task", "criteria"]
    assert [cells[i]["metadata"]["practice"]["id"] for i in range(4)] == ["I", "DATA", "TASK", "CRIT"]
    assert cells[4]["cell_type"] == "code" and cells[4]["metadata"]["practice"]["role"] == "tool"
    refs = cells[5:7]
    assert [c["metadata"]["practice"]["id"] for c in refs] == ["T-props", "M-delta"]
    starts = [7, 12, 17, 22, 27]
    assert [cells[i]["metadata"]["practice"]["id"] for i in starts] == ["L1", "A1", "K1", "K2", "K3"]
    for i in starts:
        sol, chk, rub, disc = cells[i + 1:i + 5]
        assert sol["metadata"]["practice"]["role"] == "solution"
        assert chk["metadata"]["practice"]["role"] == "check"
        assert "Рубрика модуля" in _src(rub)
        assert "<details>" in _src(disc)
    sols = [c for c in cells if c.get("metadata", {}).get("practice", {}).get("role") == "solution"]
    assert len(sols) == 5
    assert kit["manifest"]["skeleton"]["schema"] == "practice-skeleton/4"


def test_k3_note_has_five_sections_and_numbers(kit):
    def stream(cell):
        return "\n".join("".join(o.get("text", "")) for o in cell.get("outputs", []) if o.get("output_type") == "stream")
    cell = next(c for c in kit["nb"]["cells"] if c["cell_type"] == "code" and "decision_text = f" in _src(c))
    out = stream(cell)
    for title in ("Решение", "Что это значит для продукта", "Деньги", "Риски и условия", "Следующий шаг"):
        assert f"## {title}" in out
    note = "## Решение" + out.split("## Решение", 1)[1]
    assert note.count("\n## ") == 4 and note.startswith("## Решение")
    assert "p-value" not in out and "p-value" not in out.lower()
    assert "по первым заказам, повторные не включены" in out  # N2
    nums = _nums(kit)
    for key in ("conv_effect", "rev_per_visitor_a", "forecast_delta_30d", "delta_first_orders_per_day"):
        assert nums[key]["text"] in out, key
    assert nums["next_step"]["text"] in out


def test_i10_neighbor_seed_starts_texts_follow_numbers(tmp_path):
    """Сборки со стартов 5100/5103/5104: строки зависят от чисел своей сборки, а не от сида 5100."""
    outs = {}
    for start in (5100, 5103, 5104):
        out = tmp_path / f"seed{start}"
        summary = B.build(CASE, out=out, reviewer="tests/test_P1_05_case.py", seed=start)
        assert summary["seed"] is not None
        outs[start] = (json.loads((out / "numbers.json").read_text(encoding="utf-8")),
                       json.loads((out / "practice.ipynb").read_text(encoding="utf-8")))
    for start, (numbers, nb) in outs.items():
        values = {r["key"]: r["value"] for r in numbers}
        texts = {r["key"]: r["text"] for r in numbers}
        md = "\n".join(_src(c) for c in nb["cells"] if c["cell_type"] == "markdown")
        assert values["volume_share"] == ("хватает" if values["mde_share_abs"] <= values["mde_abs_plan"]
                                          else "не хватает")
        assert f"объём {texts['volume_share']}" in md
        assert f"относительный MDE {texts['mde_ratio_rel']} от базы — {texts['mde_ratio_vs_effect']}" in md
        assert values["aov_vs_zero"] == (
            "нижняя граница выше нуля" if values["aov_ci_lo"] > 0
            else "интервал накрывает ноль" if values["aov_ci_hi"] > 0 else "верхняя граница ниже нуля")
        assert texts["aov_vs_zero"] in md
        assert f"решение по правилу плана — {texts['decision']}" in md
        assert "p-value отношения — на шаге оценки" in md
        assert texts["naive_vs_delta"] in md and "наивная SE" in md
        assert "на этом сиде" not in md
        dec = "rollout" if (values["conv_p"] < values["alpha"] and values["conv_ci_lo"] > 0
                             and values["reg_upper"] <= values["reg_margin_abs"]) else "hold"
        assert values["decision"] == dec
        assert texts["next_step"] in md
    # разные старты могут сойтись к одному сиду, но набор ключей реестра один и тот же
    keysets = [set(r["key"] for r in outs[s][0]) for s in outs]
    assert all(ks == keysets[0] for ks in keysets)


def test_review_record_matches_build(kit):
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    assert review["notebook_sha256"] == kit["manifest"]["notebook_sha256"] == _sha(kit["out"] / "practice.ipynb")
    assert review["notebook_sha256"] == BASE.CANONICAL_TEACHER_NB_SHA256
    assert review["case"] == CASE and review["version"] == 1
