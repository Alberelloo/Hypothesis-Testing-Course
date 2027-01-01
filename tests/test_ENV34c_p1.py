"""P1-05 / P1-07-3: практика П1 на контракте `practice-skeleton/4` — кейс «снижение порога предоплаты» (I5, I9).

Проверяет: каркас /4 (раскладка, шаги, проверки), teacher-ноутбук «аналитик в ноутбуке» (4 открывателя,
tools-doc сверху, преамбула, шаги L1→K3; число ячеек — не инвариант), student-ноутбук (8 ячеек,
данные = база, без truth), сборку через CLI (две сборки побайтно равны), ключ и реестр чисел (97 записей),
устойчивость сида и согласованность `numbers.json` с `truth.json`.

Макет teacher по шагам (роли, `<details>`, фигуры) и `manifest.checks` — tests/test_P1_07_teacher.py,
tests/test_P1_07_kit.py (дублей нет).
"""
import hashlib
import json
import re
import sys
import subprocess
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from practice_kit import build as B      # noqa: E402

CASE = "p1-clt-delta-ecom"
KIT = ROOT / "practice-kit"
SKEL = KIT / "skeletons" / "p1-clt-delta"
T_V4 = ("brief", "data", "task", "criteria")
P1_P10 = [f"P{i}" for i in range(1, 11)]


def _src(cell):
    return cell["source"] if isinstance(cell["source"], str) else "".join(cell["source"])


def _tree(out):
    return {p.relative_to(out).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(out.rglob("*")) if p.is_file()}


def _run(*args):
    return subprocess.run([sys.executable, "-X", "utf8", "-m", *args], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8")


# ---------------------------------------------------------------- каркас: валиден и /4

def test_skeleton_valid_strict():
    proc = _run("practice_kit", "validate", SKEL.relative_to(ROOT).as_posix(), "--strict")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "ошибок — 0, предупреждений — 0" in proc.stdout


def test_p1_v4_layout():
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    assert skel["schema"] == "practice-skeleton/4" and skel["id"] == "p1-clt-delta" and skel["hours"] == 1.5
    assert skel["title"] == "Практика 1: снижение порога предоплаты для новых пользователей"
    assert skel["lectures"] == ["01", "02"] and skel["ticket_lecture"] == "01"
    assert skel["ticket_order"] == "ticket-first"
    assert skel["tickets"] == "tickets.toml" and skel["assessment"] == "assessment.md"
    assert skel["allowed_constants"] == ["0.001", "0.05", "0.95", "1", "2"]
    assert set(skel["needs"]) == {"unit", "group", "order", "metric_first_order",
                                  "metric_first_order_unit", "metric_registration",
                                  "metric_registration_unit", "metric_aov_first", "metric_aov_first_unit",
                                  "table_visitors", "table_users", "table_orders"}
    blocks = skel["block"]
    by_id = {b["id"]: b for b in blocks}
    seq = [b.get("kind") or b.get("role") for b in blocks]
    assert seq == ["brief", "data", "task", "criteria",
                   "case", "case", "case", "case", "case"]
    for b in blocks:
        assert ("step" in b) == (b.get("kind") == "case"), b["id"]
    assert [b["id"] for b in blocks if b.get("kind") == "case"] == ["L1", "A1", "K1", "K2", "K3"]
    assert [b["id"] for b in blocks if b.get("kind") in T_V4] == ["I", "DATA", "TASK", "CRIT"]
    assert [b["id"] for b in blocks if b.get("role") == "method"] == []
    assert [b["id"] for b in blocks if b.get("role") == "tool"] == []
    steps = [(b["id"], b["kind"], b["step"]) for b in blocks if "step" in b]
    assert [(bid, st["type"]) for bid, _k, st in steps] == [
        ("L1", "data-prep"), ("A1", "validate"), ("K1", "estimate"), ("K2", "present"), ("K3", "decide")]
    for bid, kind, st in steps:
        assert len(st["question"]) >= 40 and len(st["compute"]) >= 150, bid
        assert len(st["visualize"]) >= 90 and len(st["arrive"]) >= 200, bid
        assert len(st["student_decides"]) >= 3 and len(st["allowed_approaches"]) >= 2, bid
        assert len(st["machine_checks"]) >= 2 and len(st["forbidden"]) >= 3, bid
        assert st["inputs"] == [] or set(st["inputs"]) <= (set(by_id) | set(skel["needs"])), bid
        for key in ("rubric", "solution", "check"):
            assert (SKEL / st[key]).is_file(), (bid, key, st[key])
        rubric = (SKEL / st["rubric"]).read_text(encoding="utf-8")
        assert rubric.count("\n| **") == 4, (bid, "в рубрике не четыре обязательных аспекта")
        solution = (SKEL / st["solution"]).read_text(encoding="utf-8")
        assert "NUMBERS = (" in solution and "NotImplementedError" not in solution, (bid, "решение без NUMBERS")
        check = (SKEL / st["check"]).read_text(encoding="utf-8")
        for name in st["machine_checks"]:
            assert name in check, (bid, name, "имя проверки — не идентификатор в check")
    # /4 (P1-07, P1-08 §4.1): после крит-блока — только discussion (`.task` убран) + абзацы n<k>
    # перед каждой частью эталона, разрезанного по `# %%`
    expected_blocks = {"I"} | {f"{bid}.{part}" for bid, _k, _s in steps
                               for part in ("discussion",)}
    for bid, _kind, st in steps:
        parts = len(re.findall(r"(?m)^# %%", (SKEL / st["solution"]).read_text(encoding="utf-8")))
        expected_blocks |= {f"{bid}.n{k}" for k in range(1, parts + 1)}
    assert set(skel["context_blocks"]) == expected_blocks
    assert {r["id"] for r in skel["requires"]} == {"srm_ok", "base_rate"}
    for name in ("text/I.md", "text/DATA.md", "text/TASK.md", "text/CRIT.md", "tickets.toml", "assessment.md"):
        assert (SKEL / name).is_file(), name
    tickets = tomllib.loads((SKEL / "tickets.toml").read_text(encoding="utf-8"))
    assert len(tickets["ticket"]) == 30


def test_p1_v4_checks_and_solutions_contract():
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    expect = {
        "L1": ["counts_consistent", "one_row_per_visitor", "orders_match_log", "prepaid_matches_threshold"],
        "A1": ["srm_ok", "three_metrics_fixed", "mde_share_consistent", "mde_ratio_consistent",
               "guard_margin_consistent"],
        "K1": ["counts_match_key", "primary_matches_key", "guardrail_matches_key", "ratio_matches_key",
               "decision_matches_key"],
        "K2": ["table_matches_key", "figure_metric_distributions", "effect_band_drawn"],
        "K3": ["report_consistent", "decision_consistent", "business_numbers_consistent",
               "dynamics_grid_drawn"],
    }
    steps = {b["id"]: b["step"] for b in skel["block"] if "step" in b}
    assert {k: steps[k]["machine_checks"] for k in expect} == expect
    for bid in expect:
        sol = (SKEL / "solution" / f"{bid}.py").read_text(encoding="utf-8")
        assert "NUMBERS = (" in sol
        assert "publish(" in sol
    # в check каждого шага есть машинные assert'ы
    for bid in expect:
        chk = (SKEL / "check" / f"{bid}.py").read_text(encoding="utf-8")
        assert "assert" in chk


# ---------------------------------------------------------------- комплект: сборка, студент, числа

@pytest.fixture(scope="module")
def kit(tmp_path_factory):
    out = tmp_path_factory.mktemp("env34c_p1") / "kit"
    summary = B.build(CASE, out=out, reviewer="tests/test_ENV34c_p1.py")
    load = lambda name: json.loads((out / name).read_text(encoding="utf-8"))   # noqa: E731
    return {"out": out, "summary": summary, "manifest": load("manifest.json"), "numbers": load("numbers.json"),
            "truth": load("data/truth.json"), "nb": load("practice.ipynb"),
            "student": load("student/practice.ipynb")}


def test_env136_build_reproducible_and_cli(kit, tmp_path):
    """I9: вторая сборка через CLI rc 0 и все байты комплекта совпадают с первой."""
    out = tmp_path / "again"
    proc = _run("practice_kit", "build", "--case", CASE, "--out", out.as_posix(), "--reviewer",
                "tests/test_ENV34c_p1.py")
    assert proc.returncode == 0, proc.stderr
    files = _tree(out)
    assert files and files == _tree(kit["out"])
    assert {"practice.ipynb", "manifest.json", "numbers.json", "data/truth.json", "data/plan.json",
            "student/practice.ipynb", "tickets.toml", "tickets.md", "assessment.md"} <= set(files)
    assert kit["summary"]["seed"] == kit["manifest"]["seed"] == 5101
    assert kit["summary"]["numbers"] == len(kit["numbers"]) == 97
    assert kit["manifest"]["dgp"]["id"] == "ecom-prepay/1"
    assert kit["manifest"]["dgp"]["sha256"] == hashlib.sha256((KIT / "kit" / "dgp_prepay.py").read_bytes()).hexdigest()


def test_env146_plausibility_and_scenario_green(kit):
    rows = kit["manifest"]["plausibility"]
    assert sorted({r.get("id", r.get("check")) for r in rows}, key=lambda s: int(s[1:])) == P1_P10
    assert all(r["ok"] for r in rows), [r for r in rows if not r["ok"]]
    assert {r["id"] for r in kit["manifest"]["scenario"]} == {"srm_ok", "base_rate"}
    assert all(r["ok"] for r in kit["manifest"]["scenario"])
    stab = kit["manifest"]["seed_stability"]
    assert stab["accepted"] >= stab["min_accept"] * stab["total"] and stab["failed"]


def test_teacher_notebook_layout_v4(kit):
    """Teacher /4 после P1-09: открыватели, tools-doc (F-1), преамбула, затем шаги L1→K3.

    Число ячеек — не инвариант (P1-07 §3); порядок ролей внутри шага проверяет test_P1_07_teacher.py.
    """
    cells = kit["nb"]["cells"]
    assert len(cells) > 8
    assert [cells[i]["metadata"]["practice"]["kind"] for i in range(4)] == list(T_V4)
    assert [cells[i]["metadata"]["practice"]["id"] for i in range(4)] == ["I", "DATA", "TASK", "CRIT"]
    assert cells[4]["cell_type"] == "markdown"
    assert cells[4]["metadata"]["practice"]["kind"] == "tools-doc"
    assert cells[4]["metadata"]["practice"]["role"] == "tool"
    assert cells[4]["metadata"]["practice"]["id"] == "T-code"
    assert cells[5]["cell_type"] == "code" and cells[5]["metadata"]["tags"] == ["tool"]
    assert cells[5]["metadata"]["practice"]["role"] == "tool"
    # шаги идут блоками в порядке L1 → A1 → K1 → K2 → K3, без kind=case и role=check (P1-07)
    order = []
    for cell in cells[6:]:
        practice = (cell.get("metadata") or {}).get("practice") or {}
        if practice.get("id") and practice["id"] not in order:
            order.append(practice["id"])
    assert order == ["L1", "A1", "K1", "K2", "K3"]
    assert not any((c.get("metadata", {}).get("practice") or {}).get("kind") == "case" for c in cells)
    sols = [c for c in cells if (c.get("metadata", {}).get("practice") or {}).get("role") == "solution"]
    assert sols and all("solution" in (c["metadata"].get("tags") or []) for c in sols)
    src = kit["manifest"]["sources"]
    assert any(k.endswith("p1-clt-delta/tickets.toml") for k in src)
    assert any(k.endswith("p1-clt-delta/assessment.md") for k in src)


def test_i2_teacher_links_resolve_in_teacher_export_layout(kit):
    """I2 (P1-07-4a): href teacher-тетради — относительный путь из `practices/p1/teacher/` экспорта
    Teacher-репозитория (`site/build_versions.py`): ../../../lectures/<папка 02>/lecture.ipynb#<заголовок>.
    Развёрнутый от `teacher/practices/p1/teacher/`, он указывает на существующий файл лекции; текст
    ссылки = текст заголовка из refs.toml; https-ссылок нет."""
    import posixpath
    from urllib.parse import unquote

    from practice_kit import refs as R

    md = "\n".join(_src(c) for c in kit["nb"]["cells"] if c["cell_type"] == "markdown")
    assert not re.search(r"https?://", md), "в teacher-тетради не должно быть https-ссылок"
    links = re.findall(r"(?<!!)\[([^\]]+)\]\(((?:[^()\s]|\([^()\s]*\))+)\)", md)
    expected = {(item["heading"], R.resolve(ref_id)) for ref_id, item in R.load_refs().items()}
    assert set(links) == expected, sorted(set(links) ^ expected)
    course = ROOT / "1. Дизайн и анализ экспериментов"
    for text, href in links:
        assert href.startswith("../../../lectures/"), href
        target_from_teacher = posixpath.normpath(
            posixpath.join("practices/p1/teacher", unquote(href.split("#", 1)[0])))
        assert target_from_teacher.startswith("lectures/"), target_from_teacher
        target = course / target_from_teacher[len("lectures/"):]
        assert target.is_file() and target.name == "lecture.ipynb", target
        fragment = href.split("#", 1)[1]
        assert fragment == text.replace(" ", "-"), (text, fragment)
        nb_target = json.loads(target.read_text(encoding="utf-8"))
        headings = []
        for cell in nb_target["cells"]:
            if cell.get("cell_type") != "markdown":
                continue
            src = cell.get("source", "")
            for line in ("".join(src) if isinstance(src, list) else str(src)).split("\n"):
                if re.match(r"^ {0,3}#{1,6}\s+", line):
                    headings.append(line.lstrip("#").strip())
        assert headings.count(text) == 1, (text, "заголовок не единствен в лекции 02")


def test_i7_student_notebook_structure(kit):
    st = kit["student"]["cells"]
    assert len(st) == 8
    for i in range(4):
        assert st[i]["cell_type"] == "markdown"
        assert st[i]["source"] == kit["nb"]["cells"][i]["source"]
    assert _src(st[4]) == "# Решение\n"
    for i in range(5, 8):
        assert st[i]["cell_type"] == "code" and _src(st[i]) == ""
        assert st[i]["metadata"]["practice"] == {"role": "task", "field": "solution"}
        assert st[i]["metadata"]["tags"] == ["placeholder"]
    data_names = sorted(p.name for p in (kit["out"] / "student" / "data").iterdir())
    assert data_names == ["orders.csv", "plan.json", "users.csv", "visitors.csv"]
    assert not (kit["out"] / "student" / "data" / "truth.json").exists()
    env = B.S.env_practice()
    analysis = env.analyze_practice(kit["nb"])
    assert analysis["schema"] == "practice-skeleton/4" and analysis["removed"] == list(
        range(4, len(kit["nb"]["cells"])))
    env.check_student(kit["nb"], analysis, key_dir=kit["out"] / "data")
    s_analysis = env.analyze_practice(kit["student"])
    assert s_analysis["schema"] == "practice-skeleton/4" and s_analysis["removed"] == []
    env.check_student(kit["student"], s_analysis, key_dir=kit["out"] / "data")


def test_i8_package_tickets_assessment(kit):
    out = kit["out"]
    assert (out / "tickets.toml").read_bytes() == (SKEL / "tickets.toml").read_bytes()
    assert (out / "assessment.md").read_bytes() == (SKEL / "assessment.md").read_bytes()
    md = (out / "tickets.md").read_text(encoding="utf-8")
    heads = [line for line in md.splitlines() if line.startswith("## p1-")]
    assert len(heads) == 30
    for name in ("rubrics.md", "report.md", "numbers.json", "data/truth.json"):
        assert (out / name).is_file(), name


def test_scenario_and_numbers_match_truth(kit):
    nums = {row["key"]: row for row in kit["numbers"]}
    values = {k: v["value"] for k, v in nums.items()}
    truth = kit["truth"]
    obs = truth["observed"]
    assert nums["conv_a"]["value"] == pytest.approx(obs["p_a"], abs=1e-10)
    assert nums["conv_b"]["value"] == pytest.approx(obs["p_b"], abs=1e-10)
    assert values["conv_effect"] == pytest.approx(obs["effect_primary"], abs=1e-10)
    assert values["conv_p"] == pytest.approx(obs["p_primary"], abs=1e-10)
    assert values["reg_upper"] == pytest.approx(obs["ni_upper"], abs=1e-10)
    assert values["p_ni"] == pytest.approx(obs["p_ni"], abs=1e-10)
    assert values["aov_effect"] == pytest.approx(obs["effect_ratio"], abs=1e-8)
    assert values["aov_se"] == pytest.approx(obs["se_ratio"], abs=1e-8)
    assert (values["conv_ci_lo"], values["conv_ci_hi"]) == pytest.approx(tuple(obs["ci_primary"]), abs=1e-10)
    assert (values["aov_ci_lo"], values["aov_ci_hi"]) == pytest.approx(tuple(obs["ci_ratio"]), abs=1e-8)
    assert values["decision"] == truth["verdict"]["decision"] == "rollout"
    assert values["aov_vs_zero"] == "интервал накрывает ноль"
    assert values["volume_share"] == "хватает"
    assert truth["verdict"]["primary_significant"] is True
    assert truth["verdict"]["ni_proven"] is True and truth["verdict"]["guard_harm_detected"] is False
    counts = truth["counts"]
    assert (values["n_a"], values["n_b"]) == (counts["n_a"], counts["n_b"])
    assert values["visitors_clean"] == counts["visitors_rows_clean"] == 39165
    assert values["first_orders"] == counts["first_orders"] == 8955
    assert values["dup_rows"] == counts["dup_rows"] == 180
    assert values["both_group_visitors"] == counts["both_group_visitors"] == 35
    # деньги согласованы с конверсией и средним чеком
    assert values["rev_per_visitor_a"] == pytest.approx(values["conv_a"] * values["aov_a"], abs=1e-9)
    assert values["rev_per_visitor_b"] == pytest.approx(values["conv_b"] * values["aov_b"], abs=1e-9)
    assert values["delta_first_orders_per_day"] == pytest.approx(values["conv_effect"] * 2800, abs=1e-9)
    assert values["forecast_delta_30d"] == pytest.approx(values["delta_rev_per_day_full"] * 30, abs=1e-6)
    # в markdown нет неразрешённых плейсхолдеров
    for name in (kit["nb"], kit["student"]):
        for cell in name["cells"]:
            text = _src(cell)
            assert not re.search(r"\{\{[^{}]*\}\}", text), cell.get("id")
