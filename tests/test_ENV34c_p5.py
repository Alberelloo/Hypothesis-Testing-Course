"""ENV-34c (П5): каркас кластерного теста на сессиях-повторах и кейс e-commerce к нему (спека ENV-34, разделы B, F).

Инварианты:
  каркас      — `validate --strict` без ошибок и предупреждений; шаги крупные: типы из раздела F
                (data-prep, validate, estimate, design, decide), у каждого шага заполнены вопрос,
                вычисление, визуализация и итог, решения студента, подходы и машинные проверки; эталоны
                шагов объявляют непустой NUMBERS; имена machine_checks — идентификаторы в check/<шаг>.py;
  раскладка   — самостоятельная работа до пары (L1 — 25 минут, A1 — 30), в аудитории 60 минут:
                warmup 10, intro 5, три точки 15 + 12 + 15, wrapup 3; всего 90 минут;
  комплект    — студенческая версия без ключа и без решений точек: truth.json нет ни в данных, ни в ячейках,
                после открывателей K1–K3 идут только ячейки работы группы, разборов точек нет;
  ENV-136     — две сборки в одном окружении (in-process и CLI) совпадают побайтно;
  ENV-135     — числа markdown обоих ноутбуков только из реестра чисел и allowed_constants;
  ENV-146     — P1–P10 зелёные, кейс в коридорах requires каркаса, устойчивость к сидам не ниже нормы;
  содержание  — наивный тест по сессиям ложнозначим, основной и CR1 держат уровень, ICC и DE согласованы,
                наивный сессионный план занижает число пользователей, решение — hold;
  детекторы   — сломанный каркас красный: удалённая рубрика и число в тексте каркаса — ошибки валидатора.
"""
import json
import math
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
from practice_kit import tools as T      # noqa: E402

CASE = "p5-cluster-ecom"
KIT = ROOT / "practice-kit"
SKEL = KIT / "skeletons" / "p5-cluster"
STEP_TYPES_F = ["data-prep", "validate", "estimate", "design", "decide"]
P1_P10 = [f"P{i}" for i in range(1, 11)]
ALLOWED = [0.001, 0.05, 0.8, 0.95, 1.0, 2.0]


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


def _num(kit):
    return {row["key"]: row["value"] for row in kit["numbers"]}


# ---------------------------------------------------------------- каркас: валиден и крупные шаги

def test_skeleton_valid_strict():
    """Каркас проходит валидатор в режиме --strict: rc 0, ошибок и предупреждений нет."""
    proc = _run("practice_kit", "validate", SKEL.relative_to(ROOT).as_posix(), "--strict")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "ошибок — 0, предупреждений — 0" in proc.stdout


def test_skeleton_layout_and_steps_large():
    """Раскладка: самостоятельная работа до пары из двух шагов (25 + 30 минут), в аудитории 60 минут;
    типы шагов — из раздела F; каждый шаг крупный; эталоны объявляют непустой NUMBERS;
    имена machine_checks — идентификаторы в check/<шаг>.py."""
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    assert skel["schema"] == "practice-skeleton/2" and skel["id"] == "p5-cluster" and skel["hours"] == 1.5
    assert skel["lectures"] == ["12"]
    assert skel["allowed_constants"] == ["0.001", "0.05", "0.8", "0.95", "1", "2"]
    blocks = skel["block"]
    by_id = {b["id"]: b for b in blocks}
    minutes = {}
    for b in blocks:                                   # контент-блоки (role) времени не несут
        if "kind" in b:
            minutes[b["kind"]] = minutes.get(b["kind"], 0) + int(b.get("minutes", 0))
    self_minutes = [b["minutes"] for b in blocks if b.get("kind") == "self"]
    assert self_minutes == [25, 30] and minutes["self"] == 55
    assert minutes["warmup"] == 10 and minutes["intro"] == 5 and minutes["wrapup"] == 3
    checks = [b["minutes"] for b in blocks if b.get("kind") == "checkpoint"]
    assert len(checks) == 3 and all(10 <= m <= 15 for m in checks) and sum(checks) == 42
    in_class = minutes["warmup"] + minutes["intro"] + minutes["wrapup"] + sum(checks)
    assert in_class == 60 and in_class + len(checks) * S.SUB_MINUTES == S.TOTAL_MINUTES
    # у каждого self-блока ровно один шаг, у каждой точки — ровно один, у остальных — ни одного
    for b in blocks:
        has_step = "step" in b
        assert has_step == (b.get("kind") in ("self", "checkpoint")), b["id"]
    kinds = [(bid, kind) for bid, kind, _ in _steps(skel)]
    assert kinds == [("L1", "self"), ("A1", "self"), ("K1", "checkpoint"), ("K2", "checkpoint"),
                     ("K3", "checkpoint")]
    assert [st["type"] for _, _, st in _steps(skel)] == STEP_TYPES_F
    for bid, kind, st in _steps(skel):
        assert len(st["question"]) >= 40 and len(st["compute"]) >= 150, bid
        assert len(st["visualize"]) >= 90 and len(st["arrive"]) >= 200, bid
        assert len(st["student_decides"]) >= 3 and len(st["allowed_approaches"]) >= 2, bid
        assert len(st["machine_checks"]) >= 2 and len(st["forbidden"]) >= 3, bid
        assert st["inputs"] == [] or set(st["inputs"]) <= (set(by_id) | set(skel["needs"])), bid
        for key in ("rubric", "solution", "check"):
            assert (SKEL / st[key]).is_file(), (bid, key, st[key])
        rubric = (SKEL / st["rubric"]).read_text(encoding="utf-8")
        assert 4 <= rubric.count("\n| **") <= 6, (bid, "в рубрике не от четырёх до шести критериев")
        solution = (SKEL / st["solution"]).read_text(encoding="utf-8")
        check = (SKEL / st["check"]).read_text(encoding="utf-8")
        assert "NUMBERS = (" in solution, (bid, "решение без NUMBERS")
        for name in st["machine_checks"]:
            assert name in check.split(), (bid, name, "имя проверки — не идентификатор в check")
    tools = [b["tool"] for b in blocks if b.get("role") == "tool"]
    assert len(tools) == len(set(tools)) == 3 and set(tools) == {"z_test_props", "sample_size", "ni_test"}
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


@pytest.mark.parametrize("mutation, needle", [
    ("rubric", "файла нет — rubrics/estimate.md"),
    ("number", "вне allowed_constants"),
])
def test_broken_skeleton_turns_red(tmp_path, mutation, needle):
    """Детектор: удалённая рубрика или число в тексте каркаса — валидатор красный (rc 1), контроль проходит."""
    copy = tmp_path / "p5-cluster"
    shutil.copytree(SKEL, copy)
    assert _run("practice_kit", "validate", copy.as_posix(), "--strict").returncode == 0
    if mutation == "rubric":
        (copy / "rubrics" / "estimate.md").unlink()
    else:
        text = copy / "text" / "K2.md"
        text.write_text(text.read_text(encoding="utf-8") + "\nЭффект 2.20 п.п. набран руками.\n", encoding="utf-8")
    proc = _run("practice_kit", "validate", copy.as_posix(), "--strict")
    assert proc.returncode == 1 and needle in proc.stdout, proc.stdout


# ---------------------------------------------------------------- комплект: сборка, студент, числа

@pytest.fixture(scope="module")
def kit(tmp_path_factory):
    """Одна сборка кейса на модуль: каталог комплекта, манифест, реестр чисел, оба ноутбука."""
    out = tmp_path_factory.mktemp("env34c_p5") / "kit"
    summary = B.build(CASE, out=out, reviewer="tests/test_ENV34c_p5.py")
    load = lambda name: json.loads((out / name).read_text(encoding="utf-8"))   # noqa: E731
    return {"out": out, "summary": summary, "manifest": load("manifest.json"), "numbers": load("numbers.json"),
            "truth": load("data/truth.json"), "plan": load("data/plan.json"),
            "case": tomllib.loads((KIT / "cases" / CASE / "case.toml").read_text(encoding="utf-8")),
            "nb": load("practice.ipynb"), "student": load("student/practice.ipynb")}


def test_env136_build_reproducible_and_cli(kit, tmp_path):
    """Вторая сборка через CLI: rc 0 и все байты комплекта совпадают с первой."""
    out = tmp_path / "again"
    proc = _run("practice_kit", "build", "--case", CASE, "--out", out.as_posix(), "--reviewer",
                "tests/test_ENV34c_p5.py")
    assert proc.returncode == 0, proc.stderr
    files = _tree(out)
    assert files and files == _tree(kit["out"])
    assert {"practice.ipynb", "manifest.json", "numbers.json", "data/truth.json", "data/plan.json",
            "student/practice.ipynb"} <= set(files)
    assert kit["summary"]["seed"] == kit["manifest"]["seed"] == 8296


def test_env146_plausibility_and_scenario_green(kit):
    """P1–P10 зелёные; кейс — в коридорах requires каркаса; устойчивость к сидам не ниже нормы."""
    rows = kit["manifest"]["plausibility"]
    assert sorted({r.get("id", r.get("check")) for r in rows}, key=lambda s: int(s[1:])) == P1_P10
    assert all(r["ok"] for r in rows), [r for r in rows if not r["ok"]]
    assert {r["id"] for r in kit["manifest"]["scenario"]} == {"srm_ok", "base_rate", "guard_rate", "primary_missed"}
    assert all(r["ok"] for r in kit["manifest"]["scenario"])
    stab = kit["manifest"]["seed_stability"]
    assert stab["accepted"] >= stab["min_accept"] * stab["total"] and stab["failed"]    # проверки не «всегда ок»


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
    markers = ("estimates = pd.DataFrame", "plan_table = pd.DataFrame", "conditions, report")   # код решений K1–K3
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
    assert keys >= {"rows_raw", "rows_clean", "n_users", "m_bar", "cluster_cv", "effect_user", "p_user",
                    "p_naive", "p_cr1", "icc_hat", "de_unequal", "de_empirical", "placebo_repeats",
                    "fpr_naive_copy", "fpr_agg_user", "fpr_cr1", "n_plan_b", "mde_current", "mde_naive",
                    "decision", "next_step"}
    assert kit["summary"]["numbers"] == len(kit["numbers"])


def test_env135_replaced_number_turns_red(kit):
    """Подставленное в текст число (не из реестра) — BuildError; нетронутый ноутбук проходит ту же проверку."""
    cells = json.loads(json.dumps(kit["nb"]["cells"]))
    rows = {row["key"]: row for row in kit["numbers"]}
    allowed = [float(c) for c in tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))["allowed_constants"]]
    B.check_markdown(cells, rows, allowed)                         # контроль: исходный проходит
    target = [c for c in cells if c["cell_type"] == "markdown" and rows["placebo_repeats"]["text"] in _src(c)]
    assert target, "в ноутбуке нет текста с числом повторов"
    cell = target[0]
    raw = "0.123456"
    assert raw not in _src(cell) and not any(B._same(float(raw), k) for k in _registry_texts(kit))
    cell["source"] = _src(cell).replace(rows["placebo_repeats"]["text"], raw, 1)
    with pytest.raises(B.BuildError, match="ENV-135"):
        B.check_markdown(cells, rows, allowed)


# ---------------------------------------------------------------- содержание шагов

def test_p5_analysis_is_self_consistent(kit):
    """П5: очистка и SRM; наивный тест по сессиям ложнозначим, основной и CR1 держат уровень; ICC и DE
    согласованы; наивный сессионный план занижает число пользователей; решение — hold."""
    num = _num(kit)
    truth = kit["truth"]["observed"]
    case = kit["case"]["params"]
    alpha = case["alpha"]
    # очистка и размеры кластеров
    assert num["rows_raw"] == num["dup_rows"] + num["rows_after_dups"]
    assert num["rows_after_dups"] == num["rows_clean"] + num["both_rows"]
    assert num["dup_rows"] > 0 and num["users_excluded"] > 0
    assert num["n_users"] == num["n_a"] + num["n_b"]
    assert num["n_a"] == truth["n_a"] and num["n_b"] == truth["n_b"]
    assert num["n_orders"] == num["x_a"] + num["x_b"] == truth["x_a"] + truth["x_b"]
    assert num["rows_clean"] == num["sessions_a"] + num["sessions_b"]
    assert math.isclose(num["m_bar"] * num["n_users"], num["rows_clean"], rel_tol=1e-9)
    assert num["cluster_min"] >= 1 and num["cluster_max"] > 1 and num["clusters_gt1"] > 0
    assert num["srm_pvalue"] >= case["srm_threshold"]
    # основной анализ, наивный и CR1
    assert abs(num["rate_a"] - truth["p_a"]) < 1e-9 and abs(num["rate_b"] - truth["p_b"]) < 1e-9
    assert abs(num["effect_user"] - truth["effect_primary"]) < 1e-9
    assert abs(num["p_user"] - truth["p_primary"]) < 1e-9
    assert num["p_naive"] < alpha and num["p_user"] >= alpha and num["p_cr1"] >= alpha
    assert num["ci_naive"][0] > 0.0 or num["ci_naive"][1] < 0.0
    assert num["ci_user"][0] <= 0.0 <= num["ci_user"][1]
    assert num["ci_cr1"][0] <= 0.0 <= num["ci_cr1"][1]
    assert num["se_cr1"] > num["se_naive"] and num["se_ratio"] > 1.0
    assert abs(num["icc_hat"] - 1.0) < 1e-12
    assert num["de_unequal"] > num["de_equal"] > 1.0
    assert abs(num["de_empirical"] / num["de_unequal"] - 1.0) <= 0.10
    # перестановки
    assert num["placebo_repeats"] == 1000 and num["placebo_seed"] == 2026
    assert num["placebo_mcse"] <= 0.15 * alpha
    assert num["fpr_naive_copy"] >= alpha + 2.0 * num["mcse_naive_copy"]
    assert abs(num["fpr_agg_user"] - alpha) <= 2.0 * num["mcse_agg_user"]
    assert abs(num["fpr_cr1"] - alpha) <= 2.0 * num["mcse_cr1"]
    assert num["fpr_naive_natural"] <= alpha + 2.0 * num["mcse_naive_natural"]
    assert num["fpr_naive_natural"] < num["fpr_naive_copy"]
    # план и MDE
    assert num["n_plan_total"] == T.sample_size(case["p_base"], case["mde_abs"], case["share_b"], alpha, case["power"])
    assert num["n_plan_b"] == math.ceil(num["n_plan_total"] * case["share_b"])
    assert num["n_plan_a"] == num["n_plan_total"] - num["n_plan_b"]
    assert num["naive_users_a"] < num["n_plan_a"] and num["naive_users_b"] < num["n_plan_b"]
    assert num["de_clusters_a"] > num["n_plan_a"] and num["de_clusters_b"] > num["n_plan_b"]
    assert num["mde_current"] <= num["mde_plan"] + 1e-9
    assert abs(num["mde_current"] / num["mde_plan"] - 1.0) <= 0.05
    assert num["mde_naive"] < num["mde_current"]
    assert num["report_sections"] == 4
    # решение
    assert num["decision"] == "hold" == kit["truth"]["verdict"]["decision"]
    assert num["primary_ok"] == "нет" and num["ni_ok"] == "нет"
    assert num["ni_upper"] > case["ni_margin"]


def test_discussion_follows_declared_expectation(kit):
    """Разбор ветвится только по объявленному [expect]: эффект не замечен, неухудшение не доказано — решение hold,
    в разборе точки решения — фразы if_primary_missed и if_ni_failed, а не if_primary_significant/if_ni_proven."""
    case = kit["case"]
    verdict = kit["truth"]["verdict"]
    assert (verdict["primary_significant"], verdict["guard_harm_detected"], verdict["ni_proven"]) == (
        case["expect"]["primary_significant"], case["expect"]["guard_harm_detected"], case["expect"]["ni_proven"])
    assert verdict["decision"] == "hold"
    md = "\n".join(_src(c) for c in kit["nb"]["cells"] if c["cell_type"] == "markdown")
    for phrase in ("if_primary_missed", "if_ni_failed", "if_harm_missed", "next_step_hold"):
        assert case["context"][phrase] in md, phrase
    for phrase in ("if_primary_significant", "if_ni_proven", "if_harm_detected", "next_step_rollout"):
        assert case["context"][phrase] not in md, phrase
    assert "не выкатывать (hold)" in md and "выкатывать (rollout)" not in md
