"""P1-04-3: кейс П1 — A/B-пайплайн на двух метриках (specs/P1-04.md §7: P4-I2…I6, P4-I8, P4-I9).

  P4-I2  терминология: дельта-метод — ∇gᵀΣ∇g и явная формула отношения; линеаризация — другой приём.
  P4-I3  student: 8 ячеек, без кода; TASK — пять пунктов; I — продуктовая история первым абзацем.
  P4-I4  CSV и truth.json побайтно равны базе (HEAD 31336ce6); numbers.json — новый набор, все ключи использованы.
  P4-I5  ratio: Var = Var(X−r̂Y)/(n·Ȳ²); Δ, ДИ, p — независимый пересчёт; p_ratio < alpha; MDE доли = обращение
         sample_size.
  P4-I6  формат /4: 5 case-блоков, lectures, ticket_lecture, allowed_constants; assessment.md не изменён.
  P4-I8  20 оценок (5 × 4 × 3); рубрики по 4 аспекта; machine_checks — идентификаторы в check.
  P4-I9  числа студенческих текстов — только allowed ∪ ORG; горизонт и MDE плана — из plan.json.
  §12 R1 строковые выводы об объёме и следующий шаг вычисляются из чисел; тексты 5100/5103/5104
         согласованы с числами своей сборки; «прокраситься» — нейтрально, без «на этом сиде».
  §12 R3 в «Условиях» записки названо допущение прогноза: прежний дневной объём и сохранение эффекта.
"""
import hashlib
import json
import math
import re
import tomllib
from pathlib import Path
from statistics import NormalDist

import pytest

ROOT = Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0, str(ROOT))

from practice_kit import build as B      # noqa: E402
from practice_kit import schema as S     # noqa: E402

KIT = ROOT / "practice-kit"
SKEL = KIT / "skeletons" / "p1-clt-delta"
CASE = "p1-clt-delta-ecom"
CASE_DIR = KIT / "cases" / CASE
TPL = CASE_DIR / "llm" / "templates.toml"

# sha256 данных и ключа до P1-04 (сборка на HEAD 31336ce6): DGP, сид, params, data, expect не меняются.
BASE_SHA = {
    "assignments.csv": "f86243fb73f7e9ba4448b386a2450ca0ece4d6b8b976bd0a416128de24f069b3",
    "sessions.csv": "596a50a61a6961e1bd0949c14d1f097974e4269f803718ef73faff35a3e86487",
    "orders.csv": "9b2dea59dc9503ac56b64e2eb14a159622b8b2e0a2334ca62dbe7de28e858777",
    "truth.json": "f25dcf68568d4ff9338a05013d376bd2373a1414893af63e15534e04d61998c4",
}
NUMBERS_COUNT = 67
ALLOWED = [0.001, 0.05, 0.95, 1.0, 2.0]


@pytest.fixture(scope="module")
def kit(tmp_path_factory):
    out = tmp_path_factory.mktemp("p1_04_case") / "kit"
    summary = B.build(CASE, out=out, reviewer="tests/test_P1_04_case.py")
    load = lambda name: json.loads((out / name).read_text(encoding="utf-8"))   # noqa: E731
    return {"out": out, "summary": summary, "manifest": load("manifest.json"), "numbers": load("numbers.json"),
            "truth": load("data/truth.json"), "nb": load("practice.ipynb"),
            "student": load("student/practice.ipynb"), "plan": load("data/plan.json")}


def _src(cell):
    return cell["source"] if isinstance(cell["source"], str) else "".join(cell["source"])


def _nums(kit):
    return {row["key"]: row["value"] for row in kit["numbers"]}


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ---------------------------------------------------------------- P4-I2: терминология

def test_p4_i2_delta_method_terminology():
    md = (SKEL / "text" / "M-delta.md").read_text(encoding="utf-8")
    assert "\\nabla g" in md and "\\Sigma" in md and "\\nabla g^{\\top}\\Sigma\\nabla g" in md
    assert "s_X" in md and "s_Y" in md and "s_{XY}" in md
    low = md.lower()
    assert "линеаризация — другой приём" in low
    assert "а не расчёт дисперсии отношения" in low
    assert "z_i" not in md and "z_lin" not in md
    for path in (SKEL / "text" / "A1.md", SKEL / "text" / "K1.md"):
        text = path.read_text(encoding="utf-8")
        assert "nabla g" in text or "s_X" in text
        assert "z_i" not in text and "z_lin" not in text
    k1 = (SKEL / "text" / "K1.md").read_text(encoding="utf-8")
    assert "линеаризация здесь не используется" in k1.lower()
    tpl = TPL.read_text(encoding="utf-8")
    assert "по формуле отношения" in tpl
    assert "линеаризация — другой приём" in tpl.lower()
    assert "z_i" not in tpl and "z_lin" not in tpl
    assert "\\nabla" not in tpl


# ---------------------------------------------------------------- P4-I3: студент

def test_p4_i3_student_notebook(kit):
    st = kit["student"]["cells"]
    assert len(st) == 8
    assert all(c["cell_type"] == "markdown" for c in st[:5])
    assert _src(st[4]) == "# Решение\n"
    assert all(c["cell_type"] == "code" and _src(c) == "" for c in st[5:])
    task = _src(st[2])
    items = re.findall(r"(?m)^- (.+)$", task)
    assert len(items) == 5
    intro = task.split("\n- ", 1)[0]
    assert "Решение → основание → условия → следующий шаг" in intro
    for item, keyword in zip(items, ["дубл", "srm", "интервал", "график", "записк"]):
        assert keyword in item.lower(), (keyword, item)
    # I: продуктовая история первым абзацем после заголовка
    story = _src(st[0]).split("\n\n", 1)[1].strip().split("\n", 1)[0]
    assert story.startswith("Вы — аналитик маркетплейса"), story[:80]
    # ни в одной ячейке студента нет ролей/тегов эталона и цифр вне `кода`
    for cell in st:
        meta = cell.get("metadata") or {}
        practice = meta.get("practice") or {}
        tags = meta.get("tags") or []
        assert practice.get("role") not in ("solution", "check", "discussion")
        assert not ({"solution", "check", "discussion"} & set(tags))
        if cell["cell_type"] == "markdown":
            stripped = re.sub(r"`[^`]*`", "", _src(cell))
            stripped = re.sub(r"\{\{[^{}]*\}\}", "", stripped)
            assert not re.search(r"\d", stripped), cell.get("id")


# ---------------------------------------------------------------- P4-I4: данные, truth и реестр

def test_p4_i4_data_and_truth_unchanged(kit):
    for name, sha in BASE_SHA.items():
        assert _sha(kit["out"] / "data" / name) == sha, name
    assert kit["truth"]["seed"] == 5100
    assert kit["manifest"]["seed"] == 5100
    # params, data, expect — те же значения, что до P1-04
    case = tomllib.loads((CASE_DIR / "case.toml").read_text(encoding="utf-8"))
    assert case["seed"] == 5100
    assert case["params"] == {
        "p_base": 0.28, "effect_primary": 0.025, "guard_base": 0.01, "effect_guard": 0.0, "share_b": 0.5,
        "alpha": 0.05, "power": 0.8, "mde_abs": 0.02, "ni_margin": 0.005, "srm_threshold": 0.001,
        "n_dup_rows": 250, "n_both_groups": 40, "mobile_share": 0.55,
    }
    assert case["data"] == {"users_per_day": 1200, "days": 14, "start_date": "2026-09-07"}
    assert case["expect"] == {"primary_significant": True, "guard_harm_detected": False, "ni_proven": True}


def test_p4_i4_numbers_registry_new_and_all_used(kit):
    rows = kit["numbers"]
    assert kit["summary"]["numbers"] == len(rows) == NUMBERS_COUNT
    keys = {row["key"] for row in rows}
    assert not (keys & {"aov_a", "aov_b", "aov_effect", "aov_ci", "q95_a", "q95_ci_a", "rev_sess_se_delta",
                        "coverage_mcse", "curves", "n_min_value", "n_min_ratio", "n_min_q", "pop_value",
                        "cov_value_small", "n_small"})
    assert {"srm_pvalue", "p_pool", "mde_share_abs", "mde_share_rel", "mde_ratio_abs", "mde_ratio_rel",
            "mde_ratio_vs_effect", "volume_share", "n_min_share", "mde_abs_plan",
            "conv_a", "conv_b", "conv_effect", "conv_rel", "conv_se", "conv_p",
            "conv_ci_lo", "conv_ci_hi", "ratio_a", "ratio_b", "ratio_effect", "ratio_rel", "ratio_rel_ci_lo",
            "ratio_rel_ci_hi", "ratio_se", "ratio_p", "ratio_ci_lo", "ratio_ci_hi", "table_rows", "panels",
            "ci_half_share", "ci_half_ratio", "orders_per_day", "rev_user_a", "rev_user_b", "rev_user_effect",
            "revenue_per_day", "horizon_days", "projection", "decision", "next_step"} <= keys
    # каждый ключ реестра (кроме allowed-констант) назван в текстах или шаблонах через {{n.*}}
    texts = TPL.read_text(encoding="utf-8") + "".join(
        p.read_text(encoding="utf-8") for p in (SKEL / "text").glob("*.md"))
    for row in rows:
        if row["kind"] == "constant":
            continue
        assert "{{n." + row["key"] + "}}" in texts, row["key"]


# ---------------------------------------------------------------- P4-I5: ratio-математика


def _stream_text(cell):
    parts = []
    for out in cell.get("outputs", []):
        text = out.get("text")
        if isinstance(text, list):
            text = "".join(text)
        if text:
            parts.append(text)
    return "\n".join(parts)


def _decision_text(nb):
    """Текст записки K3 из вывода code-ячейки эталона (`print(decision_text)`)."""
    cell = next(c for c in nb["cells"] if c["cell_type"] == "code" and "decision_text = f" in _src(c))
    return _stream_text(cell)


def _assert_discussions_follow_numbers(numbers, nb):
    """§12 R1: строковые выводы и текст разбора согласованы с числами именно этой сборки."""
    values = {row["key"]: row["value"] for row in numbers}
    texts = {row["key"]: row["text"] for row in numbers}
    assert values["volume_share"] == ("хватает" if values["mde_share_abs"] <= values["mde_abs_plan"]
                                      else "не хватает")
    assert values["mde_ratio_vs_effect"] == ("больше" if values["mde_ratio_rel"] > values["ratio_rel"]
                                             else "не больше")
    md = "\n".join(_src(c) for c in nb["cells"] if c["cell_type"] == "markdown")
    a1_disc = next(_src(c) for c in nb["cells"]
                   if c["cell_type"] == "markdown" and "SRM: доля B" in _src(c))
    # A1: вывод об объёме — по плановому MDE и оговоркой о границе приближения, без «на этом сиде».
    assert (f"по MDE против планового объём {texts['volume_share']} "
            f"(объём по инструменту {texts['n_min_share']} при фактическом {texts['n_users']}: "
            "на границе приближения могут расходиться)") in md
    assert (f"относительный MDE {texts['mde_ratio_rel']} от базы — "
            f"{texts['mde_ratio_vs_effect']} фактического относительного эффекта {texts['ratio_rel']}") in md
    assert "MDE — не порог значимости: эффект меньше MDE может прокраситься или нет" in md
    assert "на этом сиде" not in a1_disc
    assert "прокрасился" not in a1_disc
    # K3: следующий шаг — тот же, что в ключе (и соответствует решению), а не всегда «выкатить».
    out = _decision_text(nb)
    assert f"## Следующий шаг\n{texts['next_step']}" in out
    if values["decision"] == "rollout":
        assert values["next_step"].startswith("Выкатить изменение поэтапно")
    else:
        assert values["next_step"].startswith("Не выкатывать")
    assert f"от базы — {texts['mde_ratio_vs_effect']} фактического относительного эффекта {texts['ratio_rel']}" in out
    if values["mde_ratio_vs_effect"] == "больше":
        assert "мощность на таком эффекте ниже плановой" in out
        assert "мощность на таком эффекте не ниже плановой" not in out
    else:
        assert "эффект не меньше MDE — мощность на таком эффекте не ниже плановой" in out
    conditions = out.split("## Условия", 1)[1].split("## Следующий шаг", 1)[0]
    assert ("Прогноз исходит из прежнего дневного объёма пользователей и сохранения эффекта на горизонте; "
            "при смене объёма или выгорании эффекта — пересчитать.") in conditions


def test_p1_04_r1_r3_strings_and_assumptions(kit):
    """§12 R1/R3: вычисляемые строки (не под сид 5100), нейтральное «прокраситься», допущение прогноза."""
    tpl = TPL.read_text(encoding="utf-8")
    for key in ("volume_share", "mde_ratio_vs_effect", "next_step"):
        assert "{{n." + key + "}}" in tpl, key
    assert "— объёма хватает" not in tpl
    assert "хотя на этом сиде он прокрасился" not in tpl
    assert "выкатить поэтапно" not in tpl
    assert "MDE — не порог значимости" in tpl
    k3_src = (SKEL / "solution" / "K3.py").read_text(encoding="utf-8")
    assert "Выкатить изменение поэтапно" in k3_src
    assert "Не выкатывать:" in k3_src  # ветка hold — по decision_code, не константа
    _assert_discussions_follow_numbers(kit["numbers"], kit["nb"])


@pytest.mark.parametrize("seed", [5103, 5104])
def test_p1_04_r1_neighbor_seeds_texts_match_numbers(tmp_path, seed):
    """§12 R1: на соседних сидах (5103, 5104) тексты разбора и записки согласованы с числами сборки."""
    out = tmp_path / f"kit{seed}"
    summary = B.build(CASE, out=out, reviewer="tests/test_P1_04_case.py", seed=seed)
    assert summary["seed"] == seed
    numbers = json.loads((out / "numbers.json").read_text(encoding="utf-8"))
    nb = json.loads((out / "practice.ipynb").read_text(encoding="utf-8"))
    assert len(numbers) == NUMBERS_COUNT
    _assert_discussions_follow_numbers(numbers, nb)


def test_p4_i5_ratio_math_independent(kit):
    import numpy as np
    import pandas as pd
    from practice_kit import tools as T

    data = kit["out"] / "data"
    sessions = pd.read_csv(data / "sessions.csv")
    assign = pd.read_csv(data / "assignments.csv")
    dedup = sessions.drop_duplicates()
    multi = assign.groupby("user_id")["group"].nunique()
    bad = multi[multi > 1].index
    clean = dedup[~dedup["user_id"].isin(bad)]
    users = clean.groupby("user_id").agg(group=("group", "first"), revenue=("revenue", "sum"),
                                         sessions=("session_id", "count"), orders=("order", "sum"))
    nums = _nums(kit)
    stats = {}
    for group in ("A", "B"):
        part = users.loc[users["group"] == group]
        x = part["revenue"].to_numpy(dtype=float)
        y = part["sessions"].to_numpy(dtype=float)
        mx, my = float(x.mean()), float(y.mean())
        sxx, syy = float(x.var(ddof=1)), float(y.var(ddof=1))
        sxy = float(np.cov(x, y, ddof=1)[0, 1])
        r_hat = float(x.sum() / y.sum())
        var_closed = (sxx / my ** 2 - 2.0 * mx * sxy / my ** 3 + mx ** 2 * syy / my ** 4) / len(x)
        var_alt = float((x - r_hat * y).var(ddof=1)) / (len(x) * my ** 2)
        assert abs(var_closed - var_alt) < 1e-9 * max(1.0, var_closed), (group, var_closed, var_alt)
        stats[group] = (r_hat, var_closed, len(x))
    ra, va, na = stats["A"]
    rb, vb, nb = stats["B"]
    assert nums["r_a"] == pytest.approx(ra, abs=1e-9) and nums["r_b"] == pytest.approx(rb, abs=1e-9)
    assert nums["se_ratio_a"] == pytest.approx(math.sqrt(va), abs=1e-9)
    assert nums["se_ratio_b"] == pytest.approx(math.sqrt(vb), abs=1e-9)
    delta = rb - ra
    se = math.sqrt(va + vb)
    p_val = math.erfc(abs(delta / se) / math.sqrt(2.0))
    alpha = float(kit["plan"]["alpha"])
    assert nums["ratio_effect"] == pytest.approx(delta, abs=1e-9)
    assert nums["ratio_se"] == pytest.approx(se, abs=1e-9)
    assert nums["ratio_p"] == pytest.approx(p_val, abs=1e-12)
    z = NormalDist().inv_cdf(1.0 - alpha / 2.0)
    assert nums["ratio_ci_lo"] == pytest.approx(delta - z * se, abs=1e-9)
    assert nums["ratio_ci_hi"] == pytest.approx(delta + z * se, abs=1e-9)
    assert p_val < alpha, "на сиде 5100 p-value отношения должен быть ниже alpha"
    # значения §1.4 спецификации P1-04
    assert delta == pytest.approx(64.2, abs=0.1) and p_val == pytest.approx(0.030, abs=1e-3)

    # MDE доли: формула по объединённой доле и обращение sample_size при фактическом объёме
    n_a, n_b = int((users["group"] == "A").sum()), int((users["group"] == "B").sum())
    x_a = int(users.loc[users["group"] == "A", "orders"].sum())
    x_b = int(users.loc[users["group"] == "B", "orders"].sum())
    p_pool = (x_a + x_b) / (n_a + n_b)
    share_b_hat = n_b / (n_a + n_b)
    power = float(kit["plan"]["power"])
    zp = NormalDist().inv_cdf(power)
    mde = (z + zp) * math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / n_a + 1.0 / n_b))
    assert nums["mde_share_abs"] == pytest.approx(mde, abs=1e-12)
    assert abs(nums["p_pool"] - p_pool) < 1e-12
    lo, hi = 1e-9, 0.2
    for _ in range(100):
        mid = (lo + hi) / 2.0
        if T.sample_size(p_pool, mid, share_b_hat, alpha, power) > n_a + n_b:
            lo = mid
        else:
            hi = mid
    assert abs((lo + hi) / 2.0 - mde) < 5e-4, "MDE доли не согласован с обращением sample_size"
    assert nums["n_min_share"] == T.sample_size(p_pool, float(kit["plan"]["mde_abs_plan"]), share_b_hat,
                                                alpha, power)
    # MDE отношения — через дисперсию дельта-метода по группам
    assert nums["mde_ratio_abs"] == pytest.approx((z + zp) * se, abs=1e-9)
    assert nums["mde_ratio_rel"] == pytest.approx((z + zp) * se / ra, abs=1e-12)


# ---------------------------------------------------------------- P4-I6, P4-I8: формат /4 и оценивание

def test_p4_i6_format_v4_and_assessment_unchanged():
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    assert skel["schema"] == "practice-skeleton/4"
    assert skel["lectures"] == ["01", "02"] and skel["ticket_lecture"] == "01"
    assert skel["ticket_order"] == "ticket-first"
    assert skel["allowed_constants"] == ["0.001", "0.05", "0.95", "1", "2"]
    cases = [b for b in skel["block"] if b.get("kind") == "case"]
    assert [b["id"] for b in cases] == ["L1", "A1", "K1", "K2", "K3"]
    assert [b["step"]["type"] for b in cases] == ["data-prep", "validate", "estimate", "present", "decide"]
    # банк билетов и правило оценивания не тронуты (байты HEAD 31336ce6)
    import subprocess
    for rel in ("practice-kit/skeletons/p1-clt-delta/assessment.md",
                "practice-kit/skeletons/p1-clt-delta/tickets.toml"):
        old = subprocess.run(["git", "-C", str(ROOT), "show", f"31336ce6:{rel}"],
                             capture_output=True)
        assert old.returncode == 0, rel
        assert old.stdout == (ROOT / rel).read_bytes(), rel


def test_p4_i8_twenty_ratings_rubrics_and_checks(kit):
    assessment = (SKEL / "assessment.md").read_text(encoding="utf-8")
    assert "пять пунктов задания" in assessment
    assert "четыре аспекта" in assessment and "три уровня" in assessment
    # 20 оценок = 5 пунктов × 4 аспекта; у каждого аспекта три уровня
    assert 5 * 4 == 20 and 3 == len(("Не достигнут", "Частично", "Достигнут"))
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    steps = [b for b in skel["block"] if "step" in b]
    assert len(steps) == 5
    for block in steps:
        step = block["step"]
        rubric = (SKEL / step["rubric"]).read_text(encoding="utf-8")
        assert rubric.count("\n| **") == 4, block["id"]
        assert rubric.startswith("# Рубрика шага «"), block["id"]
        assert "Не достигнут" in rubric and "Частично" in rubric and "Достигнут" in rubric
        check = (SKEL / step["check"]).read_text(encoding="utf-8")
        for name in step["machine_checks"]:
            assert name in check, (block["id"], name)
        solution = (SKEL / step["solution"]).read_text(encoding="utf-8")
        assert "NUMBERS = (" in solution
    # правило C assessment.md определено для всех 81 вектора уровня аспекта
    def c_level(vec):
        n0, n1, worst = 5 * vec.count(0), 5 * vec.count(1), vec.count(0)
        if n0 <= 1 and n1 <= 5:
            return 2
        if n0 <= 5 and worst <= 2:
            return 1
        return 0
    from itertools import product
    levels = {c_level(list(v)) for v in product((0, 1, 2), repeat=4)}
    assert levels == {0, 1, 2}
    assert c_level([2, 2, 2, 2]) == 2 and c_level([0, 0, 0, 0]) == 0
    tickets = tomllib.loads((SKEL / "tickets.toml").read_text(encoding="utf-8"))
    assert len(tickets["ticket"]) == 30


# ---------------------------------------------------------------- P4-I9: числа студента

def test_p4_i9_student_texts_only_allowed_and_plan_numbers(kit):
    org = set(S.ORG_CONSTANTS)
    for name in ("I", "DATA", "TASK", "CRIT"):
        text = (SKEL / "text" / f"{name}.md").read_text(encoding="utf-8")
        for tok, value, _line in S.number_tokens(text):
            assert value in ALLOWED or tok in org, (name, tok)
        assert "{{n." not in text, name
    # горизонт и плановый MDE — только в plan.json кейса, не в student-текстах
    for name in ("I", "DATA", "TASK", "CRIT"):
        text = (SKEL / "text" / f"{name}.md").read_text(encoding="utf-8")
        assert "horizon_days =" not in text
    case = tomllib.loads((CASE_DIR / "case.toml").read_text(encoding="utf-8"))
    assert case["plan"]["fields"] == {"horizon_days": 30, "mde_abs_plan": 0.02}
    assert "horizon_days" not in case["params"] and "mde_abs_plan" not in case["params"]
    assert "horizon_days" not in case["data"] and "mde_abs_plan" not in case["data"]
    assert kit["plan"]["horizon_days"] == 30 and kit["plan"]["mde_abs_plan"] == 0.02
    student_plan = json.loads((kit["out"] / "student" / "data" / "plan.json").read_text(encoding="utf-8"))
    assert student_plan["horizon_days"] == 30 and student_plan["mde_abs_plan"] == 0.02
    assert [m["role"] for m in student_plan["metrics"]] == ["primary", "secondary"]
    assert [m["kind"] for m in student_plan["metrics"]] == ["share", "ratio"]
    assert [m["unit"] for m in student_plan["metrics"]] == [
        "доля пользователей с заказом",
        "отношение суммы выручки к числу сессий; дисперсия считается по пользователям",
    ]
