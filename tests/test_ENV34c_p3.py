"""ENV-34c (П3): каркас p3-offline и кейс e-commerce к нему (спека ENV-34; переписан на /4 в PF-3-4, решение lead).

PF-3-4: П3 переведена на `practice-skeleton/4` (PF-3-2), поэтому старые проверки `/2` (минуты, self-фазы,
вставки work/answer) заменены проверками `/4`: schema, checks_mode=build, extra_rubrics, пять шагов
L1→D1→A1→K1→K2, compose/build, student 8 ячеек, числа только из реестра.

Инварианты: валидатор --strict; раскладка /4; детекторы (рубрика/число); детерминированная сборка;
P1–P10 зелёные; student без truth; ENV-135.
"""
import json
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from practice_kit import build as B      # noqa: E402
from practice_kit import schema as S     # noqa: E402

CASE = "p3-offline-ecom"
KIT = ROOT / "practice-kit"
SKEL = KIT / "skeletons" / "p3-offline"
P1_P10 = [f"P{i}" for i in range(1, 11)]
STEPS = ["L1", "D1", "A1", "K1", "K2"]
TYPES = ["data-prep", "design", "validate", "estimate", "present"]


def _run(*args, cwd=ROOT):
    return subprocess.run([sys.executable, "-X", "utf8", "-m", *args], cwd=cwd, capture_output=True, text=True,
                          encoding="utf-8")


def _tree(out):
    """{относительный путь: sha256} всех файлов комплекта."""
    import hashlib
    return {p.relative_to(out).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(out.rglob("*")) if p.is_file()}


def _src(cell):
    return cell["source"] if isinstance(cell["source"], str) else "".join(cell["source"])


def _steps(skel):
    return [(b["id"], b["step"]) for b in skel["block"] if "step" in b]


def _allowed(skel):
    return [float(x) for x in skel["allowed_constants"]]


def test_skeleton_valid_strict():
    """Каркас проходит валидатор в режиме --strict: rc 0, ошибок и предупреждений нет."""
    proc = _run("practice_kit", "validate", SKEL.relative_to(ROOT).as_posix(), "--strict")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "ошибок — 0, предупреждений — 0" in proc.stdout


def test_skeleton_layout_v4():
    """P3 — /4: schema/4, checks_mode=build, extra_rubrics, пять шагов L1→D1→A1→K1→K2 и их типы;
    у каждого шага рубрика 4×4, эталон с NUMBERS, проверки = machine_checks; tools — 10 имён каркаса."""
    doc = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    assert doc["schema"] == "practice-skeleton/4" and doc["id"] == "p3-offline" and doc["hours"] == 3.0
    assert doc["checks_mode"] == "build"
    assert doc["extra_rubrics"] == ["rubrics/decide.md"]
    assert doc["lectures"] == ["02", "05", "06"]
    steps = _steps(doc)
    assert [sid for sid, _st in steps] == STEPS
    assert [st["type"] for _sid, st in steps] == TYPES
    by_id = {b["id"]: b for b in doc["block"]}
    for sid, st in steps:
        for key in ("question", "compute", "visualize", "arrive"):
            assert st[key].strip(), (sid, key)
        assert len(st["student_decides"]) >= 3 and len(st["allowed_approaches"]) >= 2, sid
        assert len(st["machine_checks"]) >= 2 and len(st["forbidden"]) >= 3, sid
        for key in ("rubric", "solution", "check"):
            assert (SKEL / st[key]).is_file(), (sid, key, st[key])
        rubric = (SKEL / st["rubric"]).read_text(encoding="utf-8")
        assert rubric.count("\n| **") == 4, (sid, "в рубрике не четыре обязательных аспекта")
        sol = (SKEL / st["solution"]).read_text(encoding="utf-8")
        assert "NUMBERS = (" in sol and "NotImplementedError" not in sol, sid
        chk = (SKEL / st["check"]).read_text(encoding="utf-8")
        for name in st["machine_checks"]:
            assert name in chk.split(), (sid, name)
    assert by_id["K2"]["step"]["type"] == "present"
    assert len(doc["tools"]) == 10 and set(doc["tools"]) >= {"sample_size", "z_test_props", "z_test_means",
                                                               "power_at_volume", "apply_decision_rule_payback"}
    expected_ctx = {"I"} | {f"{sid}.discussion" for sid in STEPS} | {
        f"{sid}.n{i}" for sid, n in zip(STEPS, [6, 4, 4, 6, 4]) for i in range(1, n + 1)}
    assert set(doc["context_blocks"]) == expected_ctx


@pytest.mark.parametrize("mutation, needle", [
    ("rubric", "файла нет — rubrics/present.md"),
    ("number", "вне allowed_constants"),
])
def test_broken_skeleton_turns_red(tmp_path, mutation, needle):
    """Детектор: удалённая рубрика или число в тексте каркаса — валидатор красный (rc 1), контроль проходит."""
    copy = tmp_path / "p3-offline"
    shutil.copytree(SKEL, copy)
    assert _run("practice_kit", "validate", copy.as_posix(), "--strict").returncode == 0
    if mutation == "rubric":
        (copy / "rubrics" / "present.md").unlink()
    else:
        text = copy / "text" / "K2.md"
        text.write_text(text.read_text(encoding="utf-8") + "\nЭффект 2.20 п.п. набран руками.\n", encoding="utf-8")
    proc = _run("practice_kit", "validate", copy.as_posix(), "--strict")
    assert proc.returncode == 1 and needle in proc.stdout, proc.stdout


@pytest.fixture(scope="module")
def kit(tmp_path_factory):
    """Одна сборка кейса на модуль: каталог комплекта, манифест, реестр чисел, truth, план, оба ноутбука."""
    out = tmp_path_factory.mktemp("env34c_p3") / "kit"
    summary = B.build(CASE, out=out, reviewer="tests/test_ENV34c_p3.py")
    load = lambda name: json.loads((out / name).read_text(encoding="utf-8"))   # noqa: E731
    return {"out": out, "summary": summary, "manifest": load("manifest.json"), "numbers": load("numbers.json"),
            "truth": load("data/truth.json"), "plan": load("data/plan.json"),
            "nb": load("practice.ipynb"), "student": load("student/practice.ipynb")}


def test_env136_build_reproducible_and_cli(kit, tmp_path):
    """Вторая сборка через CLI: rc 0 и все байты комплекта совпадают с первой; сид 3412."""
    out = tmp_path / "again"
    proc = _run("practice_kit", "build", "--case", CASE, "--out", out.as_posix(), "--reviewer",
                "tests/test_ENV34c_p3.py")
    assert proc.returncode == 0, proc.stderr
    files = _tree(out)
    assert files and files == _tree(kit["out"])
    assert {"practice.ipynb", "manifest.json", "numbers.json", "data/truth.json", "data/plan.json",
            "student/practice.ipynb"} <= set(files)
    assert kit["summary"]["seed"] == kit["manifest"]["seed"] == 3412
    assert all(rec["ok"] for rec in kit["manifest"]["checks"].values())


def test_env146_plausibility_and_scenario_green(kit):
    """P1–P10 зелёные; кейс — в коридорах requires каркаса; устойчивость к сидам не ниже нормы."""
    rows = kit["manifest"]["plausibility"]
    assert sorted({r.get("id", r.get("check")) for r in rows}, key=lambda s: int(s[1:])) == P1_P10
    assert all(r["ok"] for r in rows), [r for r in rows if not r["ok"]]
    assert {r["id"] for r in kit["manifest"]["scenario"]} == {"srm_ok", "base_rate", "guard_rate", "primary_detected"}
    assert all(r["ok"] for r in kit["manifest"]["scenario"])
    stab = kit["manifest"]["seed_stability"]
    assert stab["accepted"] >= stab["min_accept"] * stab["total"] and stab["failed"]


def test_student_version_has_no_truth_or_solution(kit):
    """Student /4: 8 ячеек (4 открывателя brief/data/task/criteria + «Решение» и 3 пустые код-ячейки),
    truth нет ни в данных, ни в источниках; ролей решения/проверки/разбора нет."""
    assert not (kit["out"] / "student" / "data" / "truth.json").exists()
    assert sorted(p.name for p in (kit["out"] / "student" / "data").iterdir()) == [
        "assignments.csv", "orders.csv", "plan.json", "sessions.csv"]
    cells = kit["student"]["cells"]
    assert len(cells) == 8
    assert [c["metadata"]["practice"].get("kind") for c in cells[:4]] == ["brief", "data", "task", "criteria"]
    assert sum(1 for c in cells if c["metadata"].get("practice", {}).get("field") == "solution") == 4
    for cell in cells:
        assert "truth" not in _src(cell), cell.get("id")
    roles = [c.get("metadata", {}).get("practice", {}).get("role") for c in cells]
    assert "solution" not in roles and "check" not in roles and "discussion" not in roles


def _registry_texts(kit):
    doc = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    known = {v for row in kit["numbers"] for _t, v, _s, _l in B._tokens(str(row["text"]))}
    known |= {float(c) for c in doc["allowed_constants"]}
    return known


def test_env135_numbers_only_from_registry(kit):
    """В markdown обоих ноутбуков нет плейсхолдеров; каждое число (>= 2 значащих цифр) — из реестра или констант."""
    known = _registry_texts(kit)
    for name, nb in (("practice.ipynb", kit["nb"]), ("student/practice.ipynb", kit["student"])):
        for cell in nb["cells"]:
            src = _src(cell)
            assert not S.PLACEHOLDER_RX.search(src), (name, cell.get("id"))
            if cell["cell_type"] == "markdown" and "inserted" not in cell["metadata"].get("practice", {}):
                for tok, value, sig, _line in B._tokens(B.TABLE_LINK_RX.sub("] ", src)):
                    assert sig < 2 or any(B._same(value, k) for k in known), (name, cell.get("id"), tok)
    keys = {row["key"] for row in kit["numbers"]}
    assert keys >= {"rows_clean", "srm_pvalue", "effect_primary", "decision", "primary_ok", "payback_ok",
                    "n_payback", "n_users", "ni_upper", "ni_margin", "effect_primary_daily"}
    assert kit["summary"]["numbers"] == len(kit["numbers"]) == 133


def test_env135_replaced_number_turns_red(kit):
    """Подставленное в текст число (не из реестра) — BuildError; нетронутый ноутбук проходит ту же проверку."""
    cells = json.loads(json.dumps(kit["nb"]["cells"]))
    rows = {row["key"]: row for row in kit["numbers"]}
    allowed = _allowed(tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8")))
    B.check_markdown(cells, rows, allowed)
    target = [c for c in cells if c["cell_type"] == "markdown" and rows["srm_pvalue"]["text"] in _src(c)]
    assert target, "в ноутбуке нет текста с p-value SRM"
    cell = target[0]
    assert "0.987654" not in _src(cell)
    cell["source"] = _src(cell).replace(rows["srm_pvalue"]["text"], "0.987654 п.п.", 1)
    with pytest.raises(B.BuildError, match="ENV-135"):
        B.check_markdown(cells, rows, allowed)


def test_verdict_and_registry_core(kit):
    """Ключевые числа согласованы с truth: вердикт hold, primary/payback — как в truth."""
    num = {row["key"]: row["value"] for row in kit["numbers"]}
    truth = kit["truth"]
    assert num["decision"] == truth["verdict"]["decision"] == "hold"
    assert num["primary_ok"] == "да" and num["payback_ok"] == "нет"
    assert abs(num["effect_primary"] - truth["observed"]["effect_primary"]) < 1e-9
