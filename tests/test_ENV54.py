"""ENV-54-fix (ревью семи практик, дефекты D1 и D3 из `reports/review-practices.md`).

Инварианты:
  D1 (кит)  — `report.md` в разделе «Машинные проверки шагов» печатает имена `machine_checks` из skeleton.toml
              для каждого шага, а не id шага, разобранный на символы (дефект: `- **A**: `1` — ок`);
              детектор: отчёт, напечатанный старым способом, — красный тем же предикатом;
  D3 (П6)   — правило решения учитывает контрольную метрику из файла плана (второе условие, неухудшение с границей
              ni_margin): код решения собранного комплекта равен `verdict.decision` ключа — для кейса hold при
              выполненном правиле потерь; раздел «Решение» и следующий шаг это говорят, числа — из реестра;
              детектор: правило без контрольной метрики — сборка красная по машинной проверке шага.
"""
import ast
import json
import shutil
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))            # pytest не кладёт корень репозитория в sys.path

from practice_kit import build as B      # noqa: E402

CASE = "p6-bayes-ecom"
KIT = ROOT / "practice-kit"
SKEL = KIT / "skeletons" / "p6-bayes"
GUARD_KEYS = {"guard_users_a", "guard_users_b", "guard_rate_a", "guard_rate_b", "guard_p", "ni_upper", "ni_p",
              "ni_verdict", "decision_plan", "decision_code"}


def _src(cell):
    return cell["source"] if isinstance(cell["source"], str) else "".join(cell["source"])


def _step_checks(skel):
    return {b["id"]: list(b["step"]["machine_checks"]) for b in skel["block"] if "step" in b}


def _assert_step_checks(report, checks):
    """Предикат D1: каждый шаг — одна строка ровно с его проверками по именам; сырых id-символов нет.
    Порядок строк — порядок исполнения шагов сборкой, поэтому сравниваем по шагам, а не по позициям."""
    section = report.split("## Машинные проверки шагов\n", 1)[1].split("\n## ", 1)[0]
    lines = [line for line in section.strip().split("\n") if line.startswith("- **")]
    expected = {step: f"- **{step}**: " + ", ".join(f"`{name}` — ок" for name in names) for step, names in checks.items()}
    got = {line.split("**", 2)[1]: line for line in lines}
    assert got == expected, lines
    assert len(lines) == len(checks), lines                              # на шаг — ровно одна строка
    assert not any(": `1` — ок" in line for line in lines), lines
    return lines


def _mini_report(checks):
    """`report_markdown` на минимальном манифесте: изолирует правку D1 от сборки кейса."""
    mf = {"case": {"id": "demo", "version": 1}, "skeleton": {"id": "demo", "version": 1}, "domain": {"id": "demo"},
          "seed": 1, "seed_search": {"tries": [{"seed": 1, "ok": True, "failed": []}]},
          "text": {"provider": "template"}, "llm": None, "review": {"reviewer": "tests/test_ENV54.py"}}
    gen = {"plausibility": [{"id": "P1", "metric": "flag_values_outside_01", "value": 0.0, "lo": 0, "hi": 0, "ok": True}],
           "requires": [{"id": "srm_ok", "metric": "srm_pvalue", "value": 0.9, "lo": 0.001, "hi": 1.0, "ok": True}]}
    stab = {"total": 1, "accepted": 1, "min_accept": 0.8}
    return B.report_markdown(mf, gen, stab, {}, checks)


# ---------------------------------------------------------------- D1: имена проверок в отчёте кита

def test_d1_report_markdown_prints_check_names():
    """D1: в разделе проверок — имена machine_checks по шагам; id шага не разобран на символы."""
    checks = {"D1": ["eps_theta_matches_plan", "priors_declared", "decision_moment_fixed"],
              "A1": ["p_gt_a_exact_matches_key", "mc_within_mcse", "same_decision_matches_key"]}
    report = _mini_report(checks)
    lines = _assert_step_checks(report, checks)
    assert set(lines) == {"- **D1**: `eps_theta_matches_plan` — ок, `priors_declared` — ок, `decision_moment_fixed` — ок",
                          "- **A1**: `p_gt_a_exact_matches_key` — ок, `mc_within_mcse` — ок, `same_decision_matches_key` — ок"}
    assert "`1` — ок" not in report and "- **D**: " not in report and "- **A**: `1`" not in report


def test_d1_detector_legacy_ids_turn_red():
    """Детектор D1: отчёт, напечатанный старым способом (итерация по ключам словаря → id по символам), — красный."""
    checks = {"D1": ["eps_theta_matches_plan", "priors_declared"], "A1": ["p_gt_a_exact_matches_key"]}
    fixed = _mini_report(checks)
    _assert_step_checks(fixed, checks)                                   # контроль: исправленный проходит
    # старый дефект: `for step, names in checks` разбирает строку-ключ на символы
    legacy = "\n".join(f"- **{step}**: " + ", ".join(f"`{name}` — ок" for name in names) for step, names in checks)
    assert "- **D**: `1` — ок" in legacy and "eps_theta_matches_plan" not in legacy, legacy
    broken = fixed.split("## Машинные проверки шагов\n", 1)[0] + "## Машинные проверки шагов\n\n" + legacy + "\n\n## Стадия text\n"
    with pytest.raises(AssertionError):
        _assert_step_checks(broken, checks)


def test_d1_built_report_lists_every_check_by_name(kit):
    """D1 на собранном комплекте: для каждого шага skeleton.toml — ровно его machine_checks по именам; число строк —
    равно числу шагов с проверками."""
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    report = (kit["out"] / "report.md").read_text(encoding="utf-8")
    lines = _assert_step_checks(report, _step_checks(skel))
    assert len(lines) == len(_step_checks(skel)) >= 5
    names = [name for checks in _step_checks(skel).values() for name in checks]
    assert all(f"`{name}` — ок" in report for name in names) and len(set(names)) == len(names)


# ---------------------------------------------------------------- D3: контрольная метрика в правиле П6

def _decide_by_plan():
    """Функция правила из эталона D1 — вне сборки: у неё нет зависимостей, источник исполняется как есть."""
    tree = ast.parse((SKEL / "solution" / "D1.py").read_text(encoding="utf-8"))
    fn = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "decide_by_plan")
    ns = {}
    exec(compile(ast.Module(body=[fn], type_ignores=[]), "<decide_by_plan>", "exec"), ns)
    return ns["decide_by_plan"]


def test_d3_rule_truth_table():
    """D3: правило плана — два условия; без доказанного неухудшения по контрольной метрике — hold даже при потерях ниже порога."""
    decide = _decide_by_plan()
    assert decide(True, {"proven": True}) == "rollout"
    assert decide(True, {"proven": False}) == "hold" and decide(False, {"proven": True}) == "hold"
    assert decide(False, {"proven": False}) == "hold"


def test_d3_built_verdict_matches_key_and_accounts_for_guardrail(kit):
    """D3 на собранном комплекте: неухудшение по контрольной метрике посчитано инструментом из плана и совпало с ключом;
    код решения равен verdict.decision ключа (hold): правило потерь выполнено, второе условие — нет; отчёт и следующий
    шаг называют hold и невыполненное условие, числа — из реестра."""
    rows = {row["key"]: row for row in kit["numbers"]}
    text = {key: row["text"] for key, row in rows.items()}
    value = {key: row["value"] for key, row in rows.items()}
    truth, plan = kit["truth"], kit["plan"]
    key, verdict = truth["observed"], truth["verdict"]
    assert GUARD_KEYS <= set(rows)
    # счётчики и неухудшение — те же, что в ключе; граница и уровень — из файла плана
    assert (value["guard_users_a"], value["guard_users_b"]) == (key["g_a"], key["g_b"])
    assert abs(value["ni_upper"] - key["ni_upper"]) <= 1e-9 and abs(value["ni_p"] - key["ni_p"]) <= 1e-9
    assert (value["ni_upper"] <= plan["ni_margin"]) is verdict["ni_proven"] is False
    assert value["ni_verdict"] == "не доказано" and plan["metric_guard"] in value["decision_plan"]
    # вердикт = ключ: правило потерь выполнено при всех приорах, но итог — hold
    assert value["decision_final"].startswith("одно при всех приорах — запускать") and value["loss_ratio_final_strong"] < 1.0
    assert value["decision_code"] == verdict["decision"] == "hold"
    assert value["decision_plan"].startswith("не запускать (hold): ") and value["what_next"].startswith("B не запускать (hold): ")
    assert "не доказано" in value["decision_plan"] and "не доказано" in value["what_next"]
    assert text["ni_upper"] in value["decision_plan"] and "выкатка" not in value["what_next"]
    # в ноутбуке: раздел «Решение» отчёта и «Следующий шаг» говорят hold; правило плана называет контрольную метрику
    code = [c for c in kit["nb"]["cells"] if c["cell_type"] == "code"]
    flat_out = " ".join("\n".join("".join(o.get("text", "")) for c in code for o in c.get("outputs", [])).split())
    assert f"решение по плану: {value['decision_plan']}" in flat_out
    assert plan["metric_guard"] in flat_out and f"ni_margin = {text['ni_margin']}" in flat_out
    assert "запас до порога" in flat_out and "не запускать (hold)" in flat_out
    k3 = [c for c in kit["nb"]["cells"] if c["cell_type"] == "markdown" and "<summary>Разбор</summary>" in _src(c)][-1]
    assert f"Следующий шаг: {value['what_next']}" in " ".join(_src(k3).split())
    assert "итог — не запускать (hold)" in _src(k3)
    # студент получает то же задание (второе условие плана — в тексте шага) без ключа и без готового решения
    md = "\n".join(_src(c) for c in kit["nb"]["cells"] if c["cell_type"] == "markdown")
    student_md = "\n".join(_src(c) for c in kit["student"]["cells"] if c["cell_type"] == "markdown")
    assert "**Контрольная метрика.**" in student_md and "truth" not in student_md
    assert not any("decision_plan" in _src(c) for c in kit["student"]["cells"])
    assert md.count("<summary>Разбор</summary>") == 3


def test_d3_detector_rule_without_guardrail_turns_red(kit, tmp_path, monkeypatch):
    """Детектор D3: в копии каркаса правило решения перестало учитывать контрольную метрику (`decide_by_plan` всегда
    верит правилу потерь) — сборка красная по машинной проверке шага оценки; нетронутая копия собирается."""
    load, load_blocks = B.load_inputs, B.enrich.load_blocks
    root = KIT / "out" / f"env54-{tmp_path.name}" / "p6-bayes"      # под practice-kit/: манифест пишет пути от корня
    shutil.copytree(SKEL, root)
    d1 = root / "solution" / "D1.py"
    source = d1.read_text(encoding="utf-8")
    needle = 'return "rollout" if bool(loss_ok) and bool(ni["proven"]) else "hold"'
    assert source.count(needle) == 1, "эталон D1 изменился — детектор D3 нужно обновить"
    monkeypatch.setattr(B, "load_inputs", lambda case_path: {**load(case_path), "skel_dir": root})
    monkeypatch.setattr(B.enrich, "load_blocks",
                        lambda inp, n_keys, allowed: load_blocks({**inp, "skel_dir": SKEL}, n_keys, allowed))
    try:
        B.build(CASE, out=tmp_path / "control", reviewer="tests/test_ENV54.py")     # контроль: копия собирается
        d1.write_text(source.replace(needle, 'return "rollout" if bool(loss_ok) else "hold"'), encoding="utf-8")
        # красное даёт сам каркас: проверка плана D1 (истинностная таблица правила) или проверка решения K1
        with pytest.raises(B.BuildError, match="decision_moment_fixed: правило плана не учитывает"
                                               "|loss_matches_key: решение по плану не следует правилу"):
            B.build(CASE, out=tmp_path / "broken", reviewer="tests/test_ENV54.py")
    finally:
        shutil.rmtree(root.parent)
        monkeypatch.setattr(B, "load_inputs", load)
        monkeypatch.setattr(B.enrich, "load_blocks", load_blocks)


# ---------------------------------------------------------------- сборка кейса (одна на модуль)

@pytest.fixture(scope="module")
def kit(tmp_path_factory):
    out = tmp_path_factory.mktemp("env54") / "kit"
    summary = B.build(CASE, out=out, reviewer="tests/test_ENV54.py")
    load = lambda name: json.loads((out / name).read_text(encoding="utf-8"))   # noqa: E731
    return {"out": out, "summary": summary, "manifest": load("manifest.json"), "numbers": load("numbers.json"),
            "truth": load("data/truth.json"), "plan": load("data/plan.json"), "nb": load("practice.ipynb"),
            "student": load("student/practice.ipynb")}
