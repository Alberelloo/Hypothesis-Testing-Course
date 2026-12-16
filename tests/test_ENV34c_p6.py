"""ENV-34c (П6): каркас практики байесовских A/B-тестов на `skeleton.toml` и кейс e-commerce к нему
(спека ENV-34, разделы B, F).

Инварианты:
  каркас      — `validate --strict` без ошибок и предупреждений; шаги крупные: типы из раздела F
                (design, validate, estimate, present, decide), у каждого шага заполнены вопрос,
                вычисление, визуализация и итог, решения студента, подходы и машинные проверки;
  раскладка   — пара 90 минут: 55 минут самостоятельной подготовки (два шага) и 60 минут в аудитории;
  комплект    — студенческая версия без ключа и без решений точек: truth.json нет ни в данных, ни в ячейках,
                после открывателей K1–K3 идут только ячейки работы группы, разборов точек нет;
  ENV-136     — две сборки в одном окружении (in-process и CLI) совпадают побайтно;
  ENV-135     — числа markdown обоих ноутбуков только из реестра чисел и allowed_constants;
  ENV-146     — P1–P10 зелёные, кейс в коридорах requires каркаса, устойчивость к сидам не ниже нормы;
  детекторы   — сломанный каркас красный: удалённая рубрика и число в тексте каркаса — ошибки валидатора.
"""
import json
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))            # pytest не кладёт корень репозитория в sys.path

from practice_kit import build as B      # noqa: E402
from practice_kit import schema as S     # noqa: E402

CASE = "p6-bayes-ecom"
KIT = ROOT / "practice-kit"
SKEL = KIT / "skeletons" / "p6-bayes"
SEED = 1393
STEP_TYPES_F = ["data-prep", "design", "validate", "estimate", "present", "decide"]
P1_P10 = [f"P{i}" for i in range(1, 11)]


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
    return [(b["id"], b["kind"], b["step"]) for b in skel["block"] if "step" in b]


# ---------------------------------------------------------------- каркас: валиден и крупные шаги

def test_skeleton_valid_strict():
    """Каркас проходит валидатор в режиме --strict: rc 0, ошибок и предупреждений нет."""
    proc = _run("practice_kit", "validate", SKEL.relative_to(ROOT).as_posix(), "--strict")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "ошибок — 0, предупреждений — 0" in proc.stdout


def test_skeleton_layout_and_steps_large():
    """Раскладка ENV-34 §F для одной пары: 55 минут самостоятельной подготовки (два шага) и 60 минут в аудитории
    с тремя точками по 12–15 минут; типы шагов — из раздела F, каждый шаг крупный (вопрос, вычисление,
    визуализация, итог, что решает студент, не менее двух подходов, машинные проверки, рубрика, эталон, проверка).
    Константы метода — только в allowed_constants; контент-блоки — три методических и два инструмента кита."""
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    assert skel["schema"] == "practice-skeleton/2" and skel["id"] == "p6-bayes" and skel["hours"] == 1.5
    assert skel["lectures"] == ["13"] and skel["allowed_constants"] == ["0.95"]
    blocks = skel["block"]
    by_id = {b["id"]: b for b in blocks}
    minutes = {}
    for b in blocks:                                   # контент-блоки (role) времени не несут
        if "kind" in b:
            minutes[b["kind"]] = minutes.get(b["kind"], 0) + int(b.get("minutes", 0))
    self_minutes = [b["minutes"] for b in blocks if b.get("kind") == "self"]
    assert self_minutes == [25, 30] and minutes["self"] == 55           # подготовка к паре
    assert minutes["warmup"] == 10 and minutes["intro"] == 5 and minutes["wrapup"] == 3
    checks = [b["minutes"] for b in blocks if b.get("kind") == "checkpoint"]
    assert len(checks) == S.CHECKPOINT_COUNT and all(10 <= m <= 15 for m in checks) and sum(checks) == 42
    in_class = minutes["warmup"] + minutes["intro"] + minutes["wrapup"] + sum(checks)
    assert in_class == 60 and in_class + len(checks) * S.SUB_MINUTES == S.TOTAL_MINUTES   # пара — 90 минут
    # у каждого self-блока ровно один шаг, у каждой точки — ровно один, у остальных — ни одного
    for b in blocks:
        has_step = "step" in b
        assert has_step == (b.get("kind") in ("self", "checkpoint")), b["id"]
    kinds = [(bid, kind) for bid, kind, _ in _steps(skel)]
    assert kinds == [("D1", "self"), ("A1", "self"), ("K1", "checkpoint"), ("K2", "checkpoint"), ("K3", "checkpoint")]
    types = [st["type"] for _, _, st in _steps(skel)]
    assert types == ["design", "validate", "estimate", "present", "decide"] and set(types) <= set(STEP_TYPES_F)
    for bid, kind, st in _steps(skel):
        assert len(st["question"]) >= 40 and len(st["compute"]) >= 150, bid
        assert len(st["visualize"]) >= 90 and len(st["arrive"]) >= 200, bid
        assert len(st["student_decides"]) >= 3 and len(st["allowed_approaches"]) >= 2, bid
        assert len(st["machine_checks"]) >= 2 and len(st["forbidden"]) >= 3, bid
        assert st["inputs"] == [] or set(st["inputs"]) <= (set(by_id) | set(skel["needs"])), bid
        for key in ("rubric", "solution", "check"):
            assert (SKEL / st[key]).is_file(), (bid, key, st[key])
        rubric = (SKEL / st["rubric"]).read_text(encoding="utf-8")
        assert rubric.count("\n| **") == 4, (bid, "в рубрике не четыре обязательных аспекта")
    tools = [b["tool"] for b in blocks if b.get("role") == "tool"]
    assert len(tools) == len(set(tools)) == 2 and set(tools) == {"z_test_props", "z_test_means"}
    methods = [b["id"] for b in blocks if b.get("role") == "method"]
    assert methods == ["M-plan", "M-bayes", "M-mc", "M-pvalue"]   # план, апостериор, Монте-Карло, p-value
    # контент-блоки — после открывателя фазы, к которой они относятся; bank — из банка курса
    seen_phase = None
    for b in blocks:
        if "kind" in b:
            seen_phase = b["kind"]
        else:
            assert seen_phase is not None, b["id"]
    warm = by_id["W"]
    assert (ROOT / "1. Дизайн и анализ экспериментов" / "bank" / warm["bank"]).is_file()
    assert set(skel["context_blocks"]) == {"I"} | {f"{bid}.{part}" for bid, _k, _s in _steps(skel)
                                                      for part in ("task", "discussion")}
    assert {r["id"] for r in skel["requires"]} == {"srm_ok", "base_rate"}


@pytest.mark.parametrize("mutation, needle", [
    ("rubric", "файла нет — rubrics/present.md"),
    ("number", "вне allowed_constants"),
])
def test_broken_skeleton_turns_red(tmp_path, mutation, needle):
    """Детектор: удалённая рубрика или число в тексте каркаса — валидатор красный (rc 1), контроль проходит."""
    copy = tmp_path / "p6-bayes"
    shutil.copytree(SKEL, copy)
    assert _run("practice_kit", "validate", copy.as_posix(), "--strict").returncode == 0
    if mutation == "rubric":
        (copy / "rubrics" / "present.md").unlink()
    else:
        text = copy / "text" / "K2.md"
        text.write_text(text.read_text(encoding="utf-8") + "\nЭффект 2.20 п.п. набран руками.\n", encoding="utf-8")
    proc = _run("practice_kit", "validate", copy.as_posix(), "--strict")
    assert proc.returncode == 1 and needle in proc.stdout, proc.stdout


# ---------------------------------------------------------------- комплект: сборка, студент, числа

@pytest.fixture(scope="module")
def kit(tmp_path_factory):
    """Одна сборка кейса на модуль: каталог комплекта, манифест, реестр чисел, оба ноутбука."""
    out = tmp_path_factory.mktemp("env34c_p6") / "kit"
    summary = B.build(CASE, out=out, reviewer="tests/test_ENV34c_p6.py")
    load = lambda name: json.loads((out / name).read_text(encoding="utf-8"))   # noqa: E731
    return {"out": out, "summary": summary, "manifest": load("manifest.json"), "numbers": load("numbers.json"),
            "truth": load("data/truth.json"), "nb": load("practice.ipynb"), "student": load("student/practice.ipynb")}


def test_env136_build_reproducible_and_cli(kit, tmp_path):
    """Вторая сборка через CLI: rc 0 и все байты комплекта совпадают с первой; сид — тот, что объявлен в кейсе."""
    out = tmp_path / "again"
    proc = _run("practice_kit", "build", "--case", CASE, "--out", out.as_posix(), "--reviewer",
                "tests/test_ENV34c_p6.py")
    assert proc.returncode == 0, proc.stderr
    files = _tree(out)
    assert files and files == _tree(kit["out"])
    assert {"practice.ipynb", "manifest.json", "numbers.json", "data/truth.json", "data/plan.json",
            "student/practice.ipynb"} <= set(files)
    assert kit["summary"]["seed"] == kit["manifest"]["seed"] == SEED


def test_env146_plausibility_and_scenario_green(kit):
    """P1–P10 зелёные; кейс — в коридорах requires каркаса; устойчивость к сидам не ниже нормы, и она не «всегда ок»."""
    rows = kit["manifest"]["plausibility"]
    assert sorted({r.get("id", r.get("check")) for r in rows}, key=lambda s: int(s[1:])) == P1_P10
    assert all(r["ok"] for r in rows), [r for r in rows if not r["ok"]]
    assert {r["id"] for r in kit["manifest"]["scenario"]} == {"srm_ok", "base_rate"}
    assert all(r["ok"] for r in kit["manifest"]["scenario"])
    stab = kit["manifest"]["seed_stability"]
    assert stab["accepted"] >= stab["min_accept"] * stab["total"] and stab["failed"]    # проверки не «всегда ок»


def test_scenario_matches_practice_story(kit):
    """Сценарий П6 (см. case.toml): на раннем срезе P(B > A) при плоском и слабом приорах выше порога коллеги,
    но потери выше порога плана; на моменте решения — запуск при всех приорах плана. Сид — из поиска по requires."""
    rows = {row["key"]: row["value"] for row in kit["numbers"]}
    assert kit["manifest"]["seed_search"]["tries"][0]["seed"] == SEED
    assert rows["p_early_flat"] > rows["colleague_threshold"] and rows["p_early_weak"] > rows["colleague_threshold"]
    assert rows["p_early_strong"] < rows["colleague_threshold"]
    assert rows["loss_ratio_early"] > 1.0 and rows["same_decision_early"] == "да"
    assert rows["decision_early"].startswith("одно при всех приорах — не запускать")
    assert rows["loss_ratio_final_strong"] < 1.0 and rows["same_decision_final"] == "да"
    assert rows["decision_final"].startswith("одно при всех приорах — запускать")
    plan = json.loads((kit["out"] / "data" / "plan.json").read_text(encoding="utf-8"))
    assert 0.0 < rows["eps_theta_pp"] / 100.0 < plan["mde_abs"]     # порог потерь тоньше MDE плана
    verdict = kit["truth"]["verdict"]
    assert verdict["primary_significant"] is True and verdict["guard_harm_detected"] is False


def test_student_version_has_no_truth_or_solution(kit):
    """Студенческая версия: ключа нет ни в данных, ни в ячейках; решения и проверки точек и разборы точек вырезаны —
    после открывателя каждой точки только вставленные ячейки работы группы; решения self-фаз остаются (работа с эталоном)."""
    assert not (kit["out"] / "student" / "data" / "truth.json").exists()
    assert sorted(p.name for p in (kit["out"] / "student" / "data").iterdir()) == [
        "assignments.csv", "orders.csv", "plan.json", "sessions.csv"]
    cells = kit["student"]["cells"]
    for cell in cells:
        assert "truth" not in _src(cell), cell.get("id")
    full_discussions = sum(1 for c in kit["nb"]["cells"] if "<summary>Разбор</summary>" in _src(c))
    assert full_discussions == 3
    assert not any("<summary>Разбор</summary>" in _src(c) for c in cells)
    phase = lambda c: c.get("metadata", {}).get("practice", {}).get("kind")   # noqa: E731
    openers = [i for i, c in enumerate(cells) if c["cell_type"] == "markdown" and phase(c) == "checkpoint"]
    assert [cells[i]["metadata"]["practice"]["id"] for i in openers] == ["K1", "K2", "K3"]
    bounds = openers + [next(i for i in range(openers[-1], len(cells)) if phase(cells[i]) == "wrapup")]
    for i, j, bid in zip(bounds, bounds[1:], ["K1", "K2", "K3"]):
        after = cells[i + 1:j]                      # до следующей фазы — только работа группы
        assert [c["cell_type"] for c in after] == ["code", "markdown"], bid
        assert all(c.get("metadata", {}).get("practice", {}).get("inserted") == bid for c in after), bid
        assert all("publish(" not in _src(c) and "assert " not in _src(c) for c in after), bid
    code = [c for c in cells if c["cell_type"] == "code"]
    self_solutions = [c for c in code if "NUMBERS = (" in _src(c)]
    assert len(self_solutions) == 2 and all("truth" not in _src(c) for c in self_solutions)
    markers = ("posterior_table", "loss_picture", "pvalue_table", "colleague_reply", "data/truth.json")   # код K1–K3
    assert not any(m in _src(c) for c in code for m in markers)


def _registry_texts(kit):
    allowed = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    known = {v for row in kit["numbers"] for _t, v, _s, _l in B._tokens(str(row["text"]))}
    known |= {float(c) for c in allowed["allowed_constants"]}
    return known


def test_env135_numbers_only_from_registry(kit):
    """В markdown обоих ноутбуков нет плейсхолдеров; каждое число (>= 2 значащих цифр) — из реестра или констант."""
    known = _registry_texts(kit)
    for name, nb in (("practice.ipynb", kit["nb"]), ("student/practice.ipynb", kit["student"])):
        for cell in nb["cells"]:
            src = _src(cell)
            assert "{{" not in src and "}}" not in src, (name, cell.get("id"))
            if cell["cell_type"] == "markdown" and "inserted" not in cell["metadata"].get("practice", {}):
                for tok, value, sig, _line in B._tokens(src):
                    assert sig < 2 or any(B._same(value, k) for k in known), (name, cell.get("id"), tok)
    keys = {row["key"] for row in kit["numbers"]}
    assert keys >= {"eps_theta_pp", "eps_rub", "prior_weight_early", "prior_weight_final", "decision_day",
                    "p_early_flat", "p_early_strong", "p_final_flat", "loss_rub_early", "loss_rub_final",
                    "loss_ratio_early", "loss_ratio_final", "same_decision_final", "mc_draws", "mcse_early_flat",
                    "aov_p", "value_same", "p_two_final", "gap_final", "colleague_verdict", "what_next"}
    assert kit["summary"]["numbers"] == len(kit["numbers"])


def test_env135_replaced_number_turns_red(kit):
    """Подставленное в текст число (не из реестра) — BuildError; нетронутый ноутбук проходит ту же проверку."""
    cells = json.loads(json.dumps(kit["nb"]["cells"]))
    rows = {row["key"]: row for row in kit["numbers"]}
    allowed = [0.95]
    B.check_markdown(cells, rows, allowed)                         # контроль: исходный проходит
    target = [c for c in cells if c["cell_type"] == "markdown" and "Разбор" in _src(c)
              and rows["loss_rub_final"]["text"] + " ₽" in _src(c)]
    assert target, "в ноутбуке нет разбора с потерями на моменте решения"
    cell = target[0]
    assert "17305" not in _src(cell)
    cell["source"] = _src(cell).replace(rows["loss_rub_final"]["text"] + " ₽", "17305 ₽", 1)
    assert "17305 ₽" in _src(cell)
    with pytest.raises(B.BuildError, match="ENV-135"):
        B.check_markdown(cells, rows, allowed)


def test_discussion_follows_declared_expectation(kit):
    """Разбор ветвится только по объявленному [expect]: в кейсе частотный тест замечает рост — в разборе решения
    фраза if_primary_significant, а не if_primary_missed. Неухудшение по контрольной метрике (второе условие плана,
    ENV-54-fix) приходит в разбор ключами реестра шага оценки — ni_verdict и decision_plan, — а не фразой кейса
    if_ni_failed / if_ni_proven: шаблон стадии text их не подставляет, поэтому обе фразы по-прежнему не должны
    попасть в ноутбук."""
    case = tomllib.loads((KIT / "cases" / CASE / "case.toml").read_text(encoding="utf-8"))
    verdict = kit["truth"]["verdict"]
    assert (verdict["primary_significant"], verdict["guard_harm_detected"], verdict["ni_proven"]) == (
        case["expect"]["primary_significant"], case["expect"]["guard_harm_detected"], case["expect"]["ni_proven"])
    md = "\n".join(_src(c) for c in kit["nb"]["cells"] if c["cell_type"] == "markdown")
    assert case["context"]["if_primary_significant"] in md and case["context"]["if_primary_missed"] not in md
    assert case["context"]["if_ni_failed"] not in md and case["context"]["if_ni_proven"] not in md
    # ...а само неухудшение и решение по плану — в ноутбуке строками реестра шага оценки
    rows = {row["key"]: row for row in kit["numbers"]}
    assert rows["ni_verdict"]["text"] in md and rows["decision_plan"]["text"] in md
