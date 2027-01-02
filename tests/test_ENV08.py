"""Тесты ENV-08a: разметка практик (`metadata.practice`) и генератор student-версии (handout).

Спека specs/ENV-08.md §A–C, инварианты ENV-27/28/65/66/67 (для 08a). Только stdlib + pytest +
фикстура built_site; env/build.py и env/practice.py загружаются importlib из ROOT/env/; ноутбук — json.loads.
Браузер и Node не запускаются.
"""
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from exec_helpers import ROOT, build_site


def _load(name, relpath):
    spec = importlib.util.spec_from_file_location(name, str(ROOT / relpath))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


env = _load("env_build", "env/build.py")
practice = _load("env_practice", "env/practice.py")


# ---------------------------------------------------------------- helpers

def _env_dir(site):
    return site.out / "env"


def _all_lessons(site):
    return json.loads((_env_dir(site) / "manifest.json").read_text(encoding="utf-8"))["lessons"]


def _nb(lesson):
    return json.loads((ROOT / lesson["folder"] / lesson["notebook"]["name"]).read_text(encoding="utf-8"))


def _sha256(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def _p6(site):
    return next(l for l in _all_lessons(site) if l["slug"] == "p6")


def _checkpoints(practice_manifest):
    return [p for p in practice_manifest["plan"] if p["kind"] == "checkpoint"]


def _is_inserted(cell):
    return "inserted" in ((cell.get("metadata") or {}).get("practice") or {})


def _canon(cell):
    return json.dumps(cell, ensure_ascii=False, sort_keys=True)


def _p6_folder():
    return ROOT / "1. Дизайн и анализ экспериментов" / "П6. Кластерные AB тесты на практике"


def _p6_teacher():
    folder = _p6_folder()
    return json.loads((folder / "practice.ipynb").read_text(encoding="utf-8")), folder


def _cell_lines(cell):
    """Строки `source` + текст `outputs` ячейки (для ENV-66 часть 1)."""
    lines = "".join(cell.get("source", [])).split("\n")
    if cell.get("cell_type") == "code":
        lines += practice._cell_output_text(cell).split("\n")
    return lines


def _stream(text):
    return [{"name": "stdout", "output_type": "stream", "text": [text]}]


def _mk_practice(k1_cells):
    """Минимальная валидная практика: warmup(10) → intro(5) → K1(k1_cells) → K2 → K3 → wrapup(9)."""
    return {"cells": [
        _md("# W", practice=_opener("W", "warmup", 10)),
        _md("# I", practice=_opener("I", "intro", 5)),
        _md("# K1", practice=_opener("K1", "checkpoint", 12)),
        *k1_cells,
        _md("# K2", practice=_opener("K2", "checkpoint", 12)),
        _code("# ВАШ КОД", practice={"role": "starter"}),
        _md("# K3", practice=_opener("K3", "checkpoint", 12)),
        _code("# ВАШ КОД", practice={"role": "starter"}),
        _md("# S", practice=_opener("S", "wrapup", 9)),
    ]}


def _strip_role(cell):
    """Снять разметку практики/тег solution с ячейки (роль → task по умолчанию)."""
    md = dict(cell.get("metadata") or {})
    md.pop("practice", None)
    tags = [t for t in (md.get("tags") or []) if t != "solution"]
    if tags:
        md["tags"] = tags
    else:
        md.pop("tags", None)
    cell["metadata"] = md
    return cell


def _output_has_key_number(cell, s1):
    for tok, x, unit, sig in practice._iter_numbers(practice._normalize(practice._cell_output_text(cell))):
        if not practice._informative(x, sig, is_code_source=False):
            continue
        for e in s1:
            if practice._approx(x, unit, e):
                return True
    return False


# ---------------------------------------------------------------- ENV-27

def test_ENV27_student_is_teacher_minus_solutions(built_site):
    env_dir = _env_dir(built_site)
    p6 = _p6(built_site)
    assert p6["practice"] is not None
    teacher = _nb(p6)
    student = json.loads((env_dir / p6["practice"]["student"]["path"]).read_text(encoding="utf-8"))

    info = practice.analyze_practice(teacher)
    removed = set(info["removed"])

    # (а) student без вставленных = teacher без вырезанных, поэлементно; metadata/nbformat равны.
    kept_student = [c for c in student["cells"] if not _is_inserted(c)]
    kept_teacher = [c for i, c in enumerate(teacher["cells"]) if i not in removed]
    assert len(kept_student) == len(kept_teacher)
    for a, b in zip(kept_student, kept_teacher):
        assert _canon(a) == _canon(b)
    assert student["metadata"] == teacher.get("metadata")
    assert student["nbformat"] == teacher.get("nbformat")
    assert student["nbformat_minor"] == teacher.get("nbformat_minor")

    # (б) вырезанные = checkpoint-ячейки с ролью solution/check/discussion; множество равно отчёту генератора.
    expected = set()
    for i, cell in enumerate(teacher["cells"]):
        if info["cell_prole"][i] in ("solution", "check", "discussion"):
            assert info["cell_phase"][i] in ("K1", "K2", "K3"), i
            expected.add(i)
    assert expected == removed

    _, report = practice.student_notebook(teacher)
    assert set(report["removed"]) == removed

    # (в) вставленных ровно 2 на точку с id work-<K>/answer-<K> и маркером.
    checkpoints = _checkpoints(p6["practice"])
    ids = [c["id"] for c in student["cells"]]
    assert len(ids) == len(set(ids))  # id уникальны
    inserted = [c for c in student["cells"] if _is_inserted(c)]
    assert len(inserted) == 2 * len(checkpoints)
    text = json.dumps(student, ensure_ascii=False)
    for p in checkpoints:
        assert f"work-{p['id']}" in ids
        assert f"answer-{p['id']}" in ids
        assert f"<!-- GROUP_ANSWER:{p['id']} -->" in text

    # (г) у code-ячеек есть outputs и execution_count.
    for c in student["cells"]:
        if c["cell_type"] == "code":
            assert "outputs" in c and "execution_count" in c, c["id"]


def test_ENV27_diff_is_only_removals_and_insertions(built_site):
    """Детектор: правка одной оставшейся ячейки в student → красный (ENV-27)."""
    p6 = _p6(built_site)
    teacher = _nb(p6)
    student, report = practice.student_notebook(teacher)
    removed = set(report["removed"])
    kept_teacher = [c for i, c in enumerate(teacher["cells"]) if i not in removed]
    kept_student = [c for c in student["cells"] if not _is_inserted(c)]
    assert [_canon(c) for c in kept_student] == [_canon(c) for c in kept_teacher]


# ---------------------------------------------------------------- ENV-28

def test_ENV28_three_checkpoints_minutes_12(built_site):
    env_dir = _env_dir(built_site)
    p6 = _p6(built_site)
    pr = p6["practice"]

    checkpoints = _checkpoints(pr)
    assert len(checkpoints) == 3
    for p in checkpoints:
        assert p["minutes"] == 12, p["id"]
    warmup = next(p for p in pr["plan"] if p["kind"] == "warmup")
    intro = next(p for p in pr["plan"] if p["kind"] == "intro")
    assert warmup["minutes"] == 10
    assert intro["minutes"] == 5

    sub = sum(s["minutes"] for s in pr["stages"] if s["id"] in ("post", "explain", "review"))
    assert sum(p["minutes"] for p in pr["plan"]) + len(checkpoints) * sub == pr["total"] == 90

    assert [s["id"] for s in pr["stages"]] == ["work", "post", "explain", "review"]
    assert next(s for s in pr["stages"] if s["id"] == "explain")["teams"] == 1

    # Метаданные совпадают с манифестом: phase/prole в data/<slug>.json = analyze_practice.
    teacher = _nb(p6)
    info = practice.analyze_practice(teacher)
    data = json.loads((env_dir / p6["data"]["path"]).read_text(encoding="utf-8"))
    for i, c in enumerate(data["cells"]):
        assert c["phase"] == info["cell_phase"][i], i
        assert c["prole"] == info["cell_prole"][i], i


_PLAN_ROW_RE = re.compile(r"^\| (.+?) \| (.+?) \| (.+?) \|$", re.M)
_MINUTES_RE = re.compile(r"\(\d+ мин\)")


def _plan_table(cell0_src):
    """Таблица плана семинара из `cell-000`: [(фаза, время-строка)] без строки-заголовка и разделителя."""
    rows = [(a.strip("*"), c.strip("*")) for a, b, c in _PLAN_ROW_RE.findall(cell0_src) if not set(b) <= {"-"}]
    assert rows[0][0] == "Фаза", rows[0]
    return rows[1:]


def _expected_plan_table(info):
    """Ожидание из `analyze_practice`: название и минуты фазы; точка — сумма подфаз `12 + 2 + 3 + 5`; затем «Итого»."""
    rows, n = [], 0
    for ph in info["plan"]:
        name, minutes = ph["title"], str(ph["minutes"])
        if ph["kind"] == "checkpoint":
            n += 1
            name = f"Контрольная точка {n}. {name}"
            stages = [ph["minutes"], *(s["minutes"] for s in info["stages"] if s["id"] in practice.SUB_MINUTES)]
            minutes = " + ".join(str(m) for m in stages)
        rows.append((name, minutes))
    return rows + [("Итого", str(info["total"]))]


def test_ENV28_time_plan_in_cell000_equals_manifest(built_site):
    """ENV-28 (ENV-08-fix3): минуты практики — в одном месте, в таблице фаз `cell-000`, и равны плану манифеста.

    Заголовки блоков попадают на карточку задания аудитории (`plan.tasks`) под таймером точки, поэтому минут
    в них нет. Числа таблицы — не ручные: построчно равны `metadata.practice` ячеек.
    """
    p6 = _p6(built_site)
    pr = p6["practice"]
    teacher = _nb(p6)
    src0 = "".join(teacher["cells"][0]["source"])
    rows = _plan_table(src0)
    info = practice.analyze_practice(teacher)
    assert rows == _expected_plan_table(info)
    assert [(p["id"], p["title"], p["kind"], p["minutes"]) for p in pr["plan"]] == [
        (p["id"], p["title"], p["kind"], p["minutes"]) for p in info["plan"]]

    # сумма строк = «Итого» = total манифеста = 90.
    total = sum(sum(int(x) for x in t.split(" + ")) for _, t in rows[:-1])
    assert total == int(rows[-1][1]) == pr["total"] == 90

    # легенда над таблицей: этапы точки = подфазы манифеста (work = минуты точки, post, explain, review).
    legend = src0.split("| Фаза")[0].rstrip().rsplit("\n\n", 1)[-1]
    assert legend.startswith("**План семинара**"), legend
    work = next(p["minutes"] for p in pr["plan"] if p["kind"] == "checkpoint")
    assert re.findall(r"(\d+)(?: минут)? — ", legend) == [
        str(m) for m in [work, *(s["minutes"] for s in pr["stages"] if s["id"] in ("post", "explain", "review"))]]

    # в заголовках карточки задания аудитории минут нет — при всех трёх точках.
    tasks = [t for p in pr["plan"] for t in p["tasks"]]
    assert len(tasks) >= 3
    assert not [t for t in tasks if _MINUTES_RE.search(t)], tasks



# ---------------------------------------------------------------- ENV-65

def test_ENV65_handout_no_key_no_generator(built_site):
    env_dir = _env_dir(built_site)
    p6 = _p6(built_site)
    pr = p6["practice"]

    # sha256 студенческого ноутбука и файлов handout совпадают с файлами бандла.
    assert _sha256(env_dir / pr["student"]["path"]) == pr["student"]["sha256"]
    for h in pr["handout"]:
        assert (env_dir / h["path"]).is_file(), h["path"]
        assert _sha256(env_dir / h["path"]) == h["sha256"]

    data_dir = env_dir / "handout" / "p6" / "data"
    assert data_dir.is_dir()
    for f in data_dir.rglob("*"):
        if not f.is_file():
            continue
        assert not f.name.startswith("truth"), f.name
        assert not (f.name.startswith("generate") and f.name.endswith(".py")), f.name
        # файлы данных побайтно равны источнику.
        rel = f.relative_to(data_dir)
        assert _sha256(f) == _sha256(ROOT / p6["folder"] / "data" / rel), rel


# ---------------------------------------------------------------- ENV-66

def test_ENV66_part1_removed_lines_not_in_student(built_site):
    env_dir = _env_dir(built_site)
    p6 = _p6(built_site)
    teacher = _nb(p6)
    student = json.loads((env_dir / p6["practice"]["student"]["path"]).read_text(encoding="utf-8"))
    info = practice.analyze_practice(teacher)
    removed = set(info["removed"])

    # Текст оставшихся ячеек (задания/заготовки могут цитировать фрагмент решения — например,
    # `rng = np.random.default_rng(seed)` в формулировке задания 4 П6). Строка вырезанной ячейки —
    # не утечка, если она целиком входит в текст оставшихся ячеек: смысл инварианта ENV-66(1) —
    # «текст вырезанных решений не утёк», а не «ни одна строка не совпала».
    kept_text = "\n".join(
        line for i, cell in enumerate(teacher["cells"]) if i not in removed
        for line in _cell_lines(cell)
    )

    student_text = json.dumps(student, ensure_ascii=False)
    for i in removed:
        for line in _cell_lines(teacher["cells"][i]):
            s = line.strip()
            if len(s) >= 20 and s not in kept_text:
                assert s not in student_text, (i, s)


def test_ENV66_part2_no_solution_tag_or_role(built_site):
    env_dir = _env_dir(built_site)
    p6 = _p6(built_site)
    student = json.loads((env_dir / p6["practice"]["student"]["path"]).read_text(encoding="utf-8"))
    for c in student["cells"]:
        md = c.get("metadata") or {}
        assert "solution" not in (md.get("tags") or []), c["id"]
        assert (md.get("practice") or {}).get("role") != "solution", c["id"]


def test_ENV66_part3_assert_subset_of_task_starter(built_site):
    env_dir = _env_dir(built_site)
    p6 = _p6(built_site)
    student = json.loads((env_dir / p6["practice"]["student"]["path"]).read_text(encoding="utf-8"))
    teacher = _nb(p6)
    info = practice.analyze_practice(teacher)

    allowed_asserts = set()
    for i, cell in enumerate(teacher["cells"]):
        if cell["cell_type"] == "code" and info["cell_prole"][i] in ("task", "starter"):
            for line in "".join(cell.get("source", [])).split("\n"):
                if "assert" in line:
                    allowed_asserts.add(line.strip())
    student_asserts = set()
    for c in student["cells"]:
        if c["cell_type"] == "code" and not _is_inserted(c):
            for line in "".join(c.get("source", [])).split("\n"):
                if "assert" in line:
                    student_asserts.add(line.strip())
    assert student_asserts <= allowed_asserts


# ---------------------------------------------------------------- ENV-68

def test_ENV68_unmarked_lessons_no_handout_and_build_ok(built_site):
    env_dir = _env_dir(built_site)
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    lessons = _all_lessons(built_site)
    assert len(lessons) == 24

    marked = [l["slug"] for l in lessons if l.get("practice") is not None]
    assert marked == ["p6"]

    for l in lessons:
        if l["kind"] == "practice" and l["slug"] != "p6":
            assert l.get("practice") is None, l["slug"]
            assert not (env_dir / "handout" / l["slug"]).exists()

    handout_dirs = [p.name for p in (env_dir / "handout").iterdir() if p.is_dir()]
    assert handout_dirs == ["p6"]


# ---------------------------------------------------------------- ENV-69 (ключ)

def test_ENV69_key_only_in_check_cell(built_site):
    teacher = _nb(_p6(built_site))
    by_id = {c["id"]: c for c in teacher["cells"]}
    assert not practice.KEY_RX.search("".join(by_id["cell-003"].get("source", [])))
    assert practice.KEY_RX.search("".join(by_id["cell-007"].get("source", [])))

    info = practice.analyze_practice(teacher)
    # ключ (чтение) — только в check/solution, вне task/starter.
    for i, cell in enumerate(teacher["cells"]):
        if cell["cell_type"] == "code" and practice.KEY_RX.search("".join(cell.get("source", []))):
            assert info["cell_prole"][i] in ("check", "solution"), i


# ---------------------------------------------------------------- синтетика (валидация)

def _md(src, **meta):
    return {"cell_type": "markdown", "source": src.splitlines(True) or [src], "metadata": meta, "id": "x"}


def _code(src, **meta):
    cell = {"cell_type": "code", "source": src.splitlines(True) or [src], "metadata": meta, "id": "c"}
    cell.setdefault("outputs", [])
    cell.setdefault("execution_count", None)
    return cell


def _opener(i, kind, minutes, title="Фаза", **extra):
    m = {"id": i, "title": title, "minutes": minutes, "kind": kind}
    m.update(extra)
    return m


def test_ENV65_synthetic_build_errors():
    # Разметка без открывателя (practice: null).
    assert practice.analyze_practice({"cells": [_md("# A")]}) is None

    # kind вне закрытого множества.
    with pytest.raises(practice.BuildError):
        practice.analyze_practice({"cells": [_md("# A", practice=_opener("W", "bogus", 10))]})

    # первая ячейка не открыватель.
    with pytest.raises(practice.BuildError):
        practice.analyze_practice({"cells": [_md("# A"), _md("# B", practice=_opener("W", "warmup", 10))]})

    # role вне закрытого множества.
    with pytest.raises(practice.BuildError):
        practice.analyze_practice({"cells": [
            _md("# A", practice=_opener("W", "warmup", 10)),
            _code("x = 1", practice={"role": "bogus"}),
        ]})

    # role solution вне checkpoint.
    with pytest.raises(practice.BuildError):
        practice.analyze_practice({"cells": [
            _md("# A", practice=_opener("W", "warmup", 10)),
            _code("x = 1", practice={"role": "solution"}),
        ]})

    # ключ в starter-ячейке.
    with pytest.raises(practice.BuildError):
        practice.analyze_practice({"cells": [
            _md("# A", practice=_opener("W", "warmup", 10)),
            _md("# B", practice=_opener("I", "intro", 5)),
            _md("# C", practice=_opener("K1", "checkpoint", 12)),
            _code("truth = pd.read_csv('truth.csv')", practice={"role": "starter"}),
        ]})

    # bank не у warmup.
    with pytest.raises(practice.BuildError):
        practice.analyze_practice({"cells": [
            _md("# A", practice=_opener("W", "warmup", 10)),
            _md("# B", practice=_opener("I", "intro", 5, bank="x.md")),
        ]})

    # минуты warmup != 10.
    with pytest.raises(practice.BuildError):
        practice.analyze_practice({"cells": [
            _md("# A", practice=_opener("W", "warmup", 12)),
        ]})

    # checkpoint.minutes вне [10, 15].
    with pytest.raises(practice.BuildError):
        practice.analyze_practice({"cells": [
            _md("# A", practice=_opener("W", "warmup", 10)),
            _md("# B", practice=_opener("I", "intro", 5)),
            _md("# C", practice=_opener("K1", "checkpoint", 16)),
        ]})


def test_ENV65_synthetic_valid_minimal():
    """Минимальная корректная разметка: warmup → intro → checkpoint ×3 → wrapup, сумма 90."""
    cells = [
        _md("# W", practice=_opener("W", "warmup", 10)),
        _md("# I", practice=_opener("I", "intro", 5)),
        _md("# K1", practice=_opener("K1", "checkpoint", 12)),
        _code("# ВАШ КОД", practice={"role": "starter"}),
        _code("# Проверка", practice={"role": "check"}),
        _md("# K2", practice=_opener("K2", "checkpoint", 12)),
        _code("# ВАШ КОД", practice={"role": "starter"}),
        _md("# K3", practice=_opener("K3", "checkpoint", 12)),
        _code("# ВАШ КОД", practice={"role": "starter"}),
        _md("# S", practice=_opener("S", "wrapup", 9)),
    ]
    info = practice.analyze_practice({"cells": cells})
    assert info["total"] == 90
    assert [p["kind"] for p in info["plan"]] == ["warmup", "intro", "checkpoint", "checkpoint", "checkpoint", "wrapup"]
    assert info["removed"] == [4]  # только check-ячейка K1 вырезается
    student, report = practice.student_notebook({"cells": cells})
    assert len(student["cells"]) == len(cells) - 1 + 6
    assert report["inserted"] == ["work-K1", "answer-K1", "work-K2", "answer-K2", "work-K3", "answer-K3"]


# ---------------------------------------------------------------- ENV-133 (ENV-34a-fix): минуты в аудитории и self-фазы

PILOT_SKELETON = ROOT / "practice-kit" / "skeletons" / "p4-sequential" / "skeleton.toml"
SUB_PER_CHECKPOINT = 2 + 3 + 5   # подфазы точки: post + explain + review (ENV-08 §G); в тексте каркаса их нет


def _skeleton_nb(path=PILOT_SKELETON):
    """`(phases, nb)`: раскладка каркаса `practice-skeleton/2` → `[(id, kind, minutes)]` и ноутбук из открывателей
    фаз (блок-содержимое `role` — task-markdown внутри текущей фазы, в точке — заготовка): разметку для ENV-133
    сборка 34b получает из каркаса именно так. Порядок и минуты — из `skeleton.toml`, не из `env/practice.py`."""
    import tomllib
    doc = tomllib.loads(path.read_text(encoding="utf-8"))
    phases, cells = [], []
    for b in doc["block"]:
        if "kind" in b:
            opener = {"id": b["id"], "title": b["title"], "minutes": b["minutes"], "kind": b["kind"]}
            if "bank" in b:
                opener["bank"] = b["bank"]
            phases.append((b["id"], b["kind"], b["minutes"]))
            cells.append(_md(f"# {b['title']}", practice=opener))
            if b["kind"] == "checkpoint":
                cells.append(_code("# ВАШ КОД", practice={"role": "starter"}))
        else:
            cells.append(_md(f"# {b['title']}", practice={"role": "task"}))
    return phases, {"cells": cells}


def test_ENV133_skeleton_minutes_in_class_plus_sub_is_90():
    """ENV-133 (ENV-34a-fix): раскладка каркаса `[self]… → warmup → intro → checkpoint × 3 → wrapup` проходит
    `analyze_practice`: 90 — пара (минуты фаз в аудитории + подфазы точек), self-фазы — вне суммы."""
    phases, nb = _skeleton_nb()
    assert [k for _, k, _ in phases] == [
        "self", "self", "self", "warmup", "intro", "checkpoint", "checkpoint", "checkpoint", "wrapup"]
    in_class = sum(m for _, k, m in phases if k != "self")
    self_minutes = sum(m for _, k, m in phases if k == "self")
    assert (in_class, self_minutes) == (60, 90)   # 10 + 5 + (15 + 12 + 15) + 3; L1 30 + D1 30 + A1 30 — первая пара 3-часовой практики

    info = practice.analyze_practice(nb)
    assert info["minutes_in_class"] == in_class
    assert info["minutes_self"] == self_minutes
    assert info["minutes_in_class"] + practice.CHECKPOINT_COUNT * SUB_PER_CHECKPOINT == info["total"] == 90

    # self-фазы не теряются: план несёт их на своих местах, student — как есть (ENV-08 §B), плюс 2 заготовки на точку.
    assert [(p["id"], p["kind"], p["minutes"]) for p in info["plan"]] == phases
    student, report = practice.student_notebook(nb)
    assert len(report["inserted"]) == 2 * practice.CHECKPOINT_COUNT and report["removed"] == []
    assert [_canon(c) for c in student["cells"] if not _is_inserted(c)] == [_canon(c) for c in nb["cells"]]


def test_ENV133_p6_layout_unchanged_total_90_self_0():
    """ENV-28 / ENV-133: действующая П6 (без self-фаз) — прежняя раскладка 10 + 5 + 3 × (12 + 2 + 3 + 5) + 9:
    `total` = 90, self = 0; пока self-фаз нет, Σ `plan.minutes` = минуты в аудитории (прежняя формула ENV-28)."""
    teacher, _folder = _p6_teacher()
    info = practice.analyze_practice(teacher)
    assert not [p for p in info["plan"] if p["kind"] == "self"]
    assert info["minutes_self"] == 0
    assert info["minutes_in_class"] == sum(p["minutes"] for p in info["plan"]) == 60
    assert info["minutes_in_class"] + practice.CHECKPOINT_COUNT * SUB_PER_CHECKPOINT == info["total"] == 90


def test_ENV133_self_phases_at_edges_stay_outside_90():
    """Self-фазы по краям проходят; пара при этом по-прежнему проверяется (wrapup 10 вместо 9 → BuildError)."""
    cells = _mk_practice([_code("# ВАШ КОД", practice={"role": "starter"})])["cells"]
    lead = _md("# Дома", practice=_opener("H1", "self", 90, "Первая пара"))
    trail = _md("# Дома", practice=_opener("H2", "self", 15, "После пары"))
    info = practice.analyze_practice({"cells": [lead, *cells, trail]})
    assert (info["minutes_in_class"], info["minutes_self"], info["total"]) == (60, 105, 90)

    # self остаётся в student как есть — по краям, заготовки вставляются только в точки.
    student, _report = practice.student_notebook({"cells": [lead, *cells, trail]})
    assert _canon(student["cells"][0]) == _canon(lead)
    assert _canon(student["cells"][-1]) == _canon(trail)

    with pytest.raises(practice.BuildError, match="сумма минут в аудитории 91 != 90"):
        practice.analyze_practice({"cells": [
            lead, *cells[:-1], _md("# S", practice=_opener("S", "wrapup", 10)), trail]})


def test_ENV133_detector_self_minutes_counted_in_class_is_red(monkeypatch):
    """Детектор: если self-минуты посчитать «в аудитории» (правило до ENV-34a-fix — сумма минут всех фаз + подфазы),
    раскладка каркаса краснеет; П6 старое правило не различает — поэтому дефект был виден только на каркасе."""
    _phases, nb = _skeleton_nb()
    teacher, _folder = _p6_teacher()

    def old_rule(phases):   # до ENV-34a-fix: в сумме 90 участвовали и self-фазы
        return sum(p["meta"]["minutes"] for p in phases), 0

    monkeypatch.setattr(practice, "_minutes_split", old_rule)
    with pytest.raises(practice.BuildError, match="сумма минут в аудитории 180 != 90"):   # 90 + 60 + 30
        practice.analyze_practice(nb)
    info = practice.analyze_practice(teacher)
    assert (info["total"], info["minutes_in_class"], info["minutes_self"]) == (90, 60, 0)  # П6 — как прежде


# ---------------------------------------------------------------- ENV-29

@pytest.mark.slow
def test_ENV29_part1_generator_reproducible(tmp_path):
    """Два прогона data/generate*.py → одинаковый sha256, равный закоммиченным файлам."""
    folder = _p6_folder()
    gen = folder / "data" / "generate_data.py"
    assert gen.is_file()
    outs = []
    for name in ("a", "b"):
        out = tmp_path / name
        out.mkdir()
        proc = subprocess.run([sys.executable, str(gen), "--out", str(out)], capture_output=True)
        assert proc.returncode == 0, proc.stderr.decode(errors="replace")[-2000:]
        outs.append(out)
    for fname in ("assignments.csv", "orders.csv", "truth.csv"):
        a = _sha256(outs[0] / fname)
        b = _sha256(outs[1] / fname)
        committed = _sha256(folder / "data" / fname)
        assert a == b == committed, fname


def test_ENV29_part2_handout_data_equals_source(built_site):
    env_dir = _env_dir(built_site)
    p6 = _p6(built_site)
    data_dir = env_dir / "handout" / "p6" / "data"
    assert data_dir.is_dir()
    for f in data_dir.rglob("*"):
        if not f.is_file():
            continue
        rel = f.relative_to(data_dir)
        assert _sha256(f) == _sha256(ROOT / p6["folder"] / "data" / rel), rel


# ---------------------------------------------------------------- ENV-71

def test_ENV71_leak_detector_empty_on_p6():
    teacher, folder = _p6_teacher()
    practice.student_notebook(teacher, key_dir=folder / "data")  # не кидает


def test_ENV71_mutation_remove_role_leaks():
    teacher, folder = _p6_teacher()
    s1 = practice.key_numbers(folder / "data")
    analysis = practice.analyze_practice(teacher)
    mutated = 0
    for i in analysis["removed"]:
        cell = teacher["cells"][i]
        if cell.get("cell_type") != "code":
            continue
        if not _output_has_key_number(cell, s1):
            continue
        nb = json.loads(json.dumps(teacher))
        _strip_role(nb["cells"][i])
        with pytest.raises(practice.BuildError):
            practice.student_notebook(nb, key_dir=folder / "data")
        mutated += 1
    assert mutated >= 5  # несколько check/solution печатают числа ключа


def test_ENV71_leak_detector_synthetic():
    # число из вырезанного вывода в выводе task-ячейки точки → BuildError.
    check = _code("# Проверка", practice={"role": "check"})
    check["outputs"] = _stream("69.0\n")
    task = _code("y = 2", practice={"role": "task"})
    task["outputs"] = _stream("69.0\n")
    nb = _mk_practice([_code("# ВАШ КОД", practice={"role": "starter"}), check, task])
    with pytest.raises(practice.BuildError):
        practice.student_notebook(nb)

    # <details><summary>Ответ в task-markdown → BuildError.
    nb = _mk_practice([
        _code("# ВАШ КОД", practice={"role": "starter"}),
        _code("# Проверка", practice={"role": "check"}),
        _md("### Задание\n<details>\n<summary>Ответ</summary>\n**B**\n</details>\n", practice={"role": "task"}),
    ])
    with pytest.raises(practice.BuildError):
        practice.student_notebook(nb)

    # «69.0» в тексте при «0.690» в вырезанном выводе → BuildError (масштаб 100).
    check = _code("# Проверка", practice={"role": "check"})
    check["outputs"] = _stream("0.690\n")
    nb = _mk_practice([
        _code("# ВАШ КОД", practice={"role": "starter"}),
        check,
        _md("доля 69.0 процентов\n", practice={"role": "task"}),
    ])
    with pytest.raises(practice.BuildError):
        practice.student_notebook(nb)

    # эталон в открывателе wrapup → BuildError.
    check = _code("# Проверка", practice={"role": "check"})
    check["outputs"] = _stream("0.5308206759\n")
    cells = [
        _md("# W", practice=_opener("W", "warmup", 10)),
        _md("# I", practice=_opener("I", "intro", 5)),
        _md("# K1", practice=_opener("K1", "checkpoint", 12)),
        _code("# ВАШ КОД", practice={"role": "starter"}),
        check,
        _md("# K2", practice=_opener("K2", "checkpoint", 12)),
        _code("# ВАШ КОД", practice={"role": "starter"}),
        _md("# K3", practice=_opener("K3", "checkpoint", 12)),
        _code("# ВАШ КОД", practice={"role": "starter"}),
        _md("# Итоги\nтест дал 0.5308206759\n", practice=_opener("S", "wrapup", 9)),
    ]
    with pytest.raises(practice.BuildError):
        practice.student_notebook({"cells": cells})

    # данное (ALPHA = 0.05, k = 40, число строк данных в выводе intro) — не ошибка.
    cells = [
        _md("# W", practice=_opener("W", "warmup", 10)),
        _md("# I", practice=_opener("I", "intro", 5)),
        _code("ALPHA = 0.05\nk = 40", practice={"role": "task"}),
        _md("# K1", practice=_opener("K1", "checkpoint", 12)),
        _code("# ВАШ КОД", practice={"role": "starter"}),
        _code("# Проверка\nprint('k = 40')", practice={"role": "check"}),
        _md("# K2", practice=_opener("K2", "checkpoint", 12)),
        _code("# ВАШ КОД", practice={"role": "starter"}),
        _md("# K3", practice=_opener("K3", "checkpoint", 12)),
        _code("# ВАШ КОД", practice={"role": "starter"}),
        _md("# S", practice=_opener("S", "wrapup", 9)),
    ]
    practice.student_notebook({"cells": cells})  # не кидает

    # допуск 1e-9 в коде заготовки — не ошибка (source кода не считает 0<|x|<0.01 эталоном).
    starter = _code("def placeholder():\n    # ВАШ КОД\n    return 1e-9\n", practice={"role": "starter"})
    nb = _mk_practice([starter, _code("# Проверка", practice={"role": "check"})])
    practice.student_notebook(nb)  # не кидает


def test_ENV71_leak_detector_sentence_end_punctuation():
    """ENV-71 (ENV-08-fix3): число перед знаком конца фразы (`.`, `;`, `,`, `)`, `]`, `?`, `!`) — токен C.1.

    До правки точка справа выключала токен: «p = 0.4836.» проходила сборку, «p = 0.4836,» — нет.
    """
    # эталон — число из вырезанного вывода; в task-тексте перед знаком конца фразы → BuildError.
    for punct in (".", ";", ",", ")", "]", "?", "!"):
        check = _code("# Проверка", practice={"role": "check"})
        check["outputs"] = _stream("p = 0.4836\nдоля = 69.0\n")
        for text in (f"p = 0.4836{punct}", f"доля ответивших (69.0{punct}", f"диапазон [0.4836{punct}"):
            nb = _mk_practice([
                _code("# ВАШ КОД", practice={"role": "starter"}),
                check,
                _md(text + "\n", practice={"role": "task"}),
            ])
            with pytest.raises(practice.BuildError, match="утечка эталона: x: число"):
                practice.student_notebook(nb)

    # «0.4836.» и «0.4836,» — одинаково красные.
    for punct in (".", ","):
        assert [t for t, *_ in practice._iter_numbers(f"p = 0.4836{punct}")] == ["0.4836"]

    # не числа: версии и идентификаторы с точками; число без ведущей цифры — вне правила (слева `.`).
    for text in ("версия 1.2.3.", "Python 3.12.3.", "cell-007.", "дата 12.10.2026.", "p = .4836."):
        assert practice._iter_numbers(text) == [], text

    # данные условия с теми же знаками — не ошибка: k = 40 дано в intro-ячейке, 19016 — вывод intro-ячейки.
    load = _code('k = 40\nprint("строк: 19016")', practice={"role": "task"})
    load["outputs"] = _stream("строк: 19016\n")
    check = _code("# Проверка", practice={"role": "check"})
    check["outputs"] = _stream("k = 40, N = 19016, p = 0.4836\n")
    practice.student_notebook({"cells": [
        _md("# W", practice=_opener("W", "warmup", 10)),
        _md("# I", practice=_opener("I", "intro", 5)),
        load,
        _md("# K1", practice=_opener("K1", "checkpoint", 12)),
        _code("# ВАШ КОД", practice={"role": "starter"}),
        check,
        _md("В тесте k = 40 дарксторов, всего 19016. заказов; α = 0.05.\n", practice={"role": "task"}),
        _md("# K2", practice=_opener("K2", "checkpoint", 12)),
        _code("# ВАШ КОД", practice={"role": "starter"}),
        _md("# K3", practice=_opener("K3", "checkpoint", 12)),
        _code("# ВАШ КОД", practice={"role": "starter"}),
        _md("# S", practice=_opener("S", "wrapup", 9)),
    ]})  # не кидает

    # П6 с настоящим ключом (S1): число, которое есть только в truth.csv, в конце фразы → BuildError.
    teacher, folder = _p6_teacher()
    nb = json.loads(json.dumps(teacher))
    by_id = {c["id"]: c for c in nb["cells"]}
    by_id["cell-044"]["source"][-1] += "\nСтандартная ошибка оценки ICC ≈ 0.011198.\n"
    with pytest.raises(practice.BuildError, match=r"cell-044: число 0\.011198 совпадает с эталоном 0\.0111983"):
        practice.student_notebook(nb, key_dir=folder / "data")

    # данные условия П6 с точкой — не ошибка (19016 — вывод intro-ячейки `cell-003`).
    nb = json.loads(json.dumps(teacher))
    nb["cells"][9]["source"][-1] += "\nВ тесте k = 40 дарксторов, всего 19016. заказов; α = 0.05.\n"
    practice.student_notebook(nb, key_dir=folder / "data")  # не кидает


# ---------------------------------------------------------------- ENV-72

def test_ENV72_static_names_synthetic():
    # task-ячейка читает имя из вырезанной check → BuildError.
    check = _code("naive = 1", practice={"role": "check"})
    task = _code("print(naive)", practice={"role": "task"})
    nb = _mk_practice([_code("# ВАШ КОД", practice={"role": "starter"}), check, task])
    with pytest.raises(practice.BuildError):
        practice.student_notebook(nb)

    # параметры/локальные имена/import/имя, определённое в функции до вызова, — не ошибка.
    starter = _code(
        "import math\n\n"
        "def f(x):\n"
        "    y = x + 1\n"
        "    return y\n\n"
        "def g():\n"
        "    z = math.sqrt(4)\n"
        "    return z\n",
        practice={"role": "starter"},
    )
    nb = _mk_practice([starter, _code("# Проверка", practice={"role": "check"})])
    practice.student_notebook(nb)  # не кидает

    # from ... import *, exec(, eval(, globals( → «непроверяемо».
    for bad in ("from os import *", "exec('1')", "eval('1')", "globals()", "locals()"):
        nb = _mk_practice([
            _code("# ВАШ КОД", practice={"role": "starter"}),
            _code("# Проверка", practice={"role": "check"}),
            _code(bad, practice={"role": "task"}),
        ])
        with pytest.raises(practice.BuildError):
            practice.student_notebook(nb)


# ---------------------------------------------------------------- ENV-73

@pytest.mark.slow
def test_ENV73_student_executes_to_first_checkpoint(tmp_path):
    teacher, folder = _p6_teacher()
    lesson = SimpleNamespace(slug="p6", notebook=folder / "practice.ipynb", folder=folder)
    practice.write_handout(teacher, lesson, tmp_path)
    handout_dir = tmp_path / "handout" / "p6"
    student = json.loads((handout_dir / "practice.ipynb").read_text(encoding="utf-8"))

    first_checkpoint = None
    for i, c in enumerate(student["cells"]):
        if ((c.get("metadata") or {}).get("practice") or {}).get("kind") == "checkpoint":
            first_checkpoint = i
            break
    assert first_checkpoint is not None

    sources = ["".join(c.get("source", [])) for c in student["cells"][:first_checkpoint]
               if c["cell_type"] == "code"]
    assert sources
    script = tmp_path / "run_student_head.py"
    script.write_text("\n\n".join(sources), encoding="utf-8")
    proc = subprocess.run([sys.executable, "-I", str(script)], cwd=handout_dir, capture_output=True)
    assert proc.returncode == 0, proc.stderr.decode(errors="replace")[-2000:]
    assert b"Traceback" not in proc.stderr


# ---------------------------------------------------------------- P1-03 (ADR 0058): синтетика /3 и /4

def _synthetic_v3_notebook():
    """Синтетический /3: brief, ticket, преамбула, case, solution, check, рубрика, разбор, submission."""
    return {"cells": [
        _md("# I", practice={"id": "I", "title": "Постановка", "kind": "brief"}),
        _md("# T", practice={"id": "T", "title": "Билет", "kind": "ticket"}),
        _code("x = 1", practice={"role": "task"}, tags=["tool"]),
        _md("# L1", practice={"id": "L1", "title": "Шаг", "kind": "case"}),
        _code("solution = 1", practice={"role": "solution"}),
        _code("check = 1", practice={"role": "check"}),
        _md("рубрика", practice={"role": "discussion"}),
        _md("разбор", practice={"role": "discussion"}),
        _md("# SUB", practice={"id": "SUB", "title": "Сдача", "kind": "submission"}),
    ]}


def _synthetic_v4_notebook():
    """Синтетический /4: 4 общих открывателя, преамбула, method, case + 4 teacher-only ячейки."""
    return {"cells": [
        _md("# I", practice={"id": "I", "title": "Постановка", "kind": "brief"}),
        _md("# DATA", practice={"id": "DATA", "title": "Данные", "kind": "data"}),
        _md("# TASK", practice={"id": "TASK", "title": "Задание", "kind": "task"}),
        _md("# CRIT", practice={"id": "CRIT", "title": "Критерии", "kind": "criteria"}),
        _code("print(1)", practice={"role": "tool"}, tags=["tool"]),
        _md("# M", practice={"id": "M", "role": "method", "title": "Справка"}, tags=["method"]),
        _md("# L1", practice={"id": "L1", "title": "Модуль", "kind": "case"}),
        _code("x = 1", practice={"role": "solution"}, tags=["solution"]),
        _code("y = 2", practice={"role": "check"}, tags=["check"]),
        _md("<details>рубрика</details>", practice={"role": "discussion"}),
        _md("<details>разбор</details>", practice={"role": "discussion"}),
    ]}


def test_P1_03_synthetic_v3_stays_alive():
    """P3-I13: /3 заморожен, но жив: analyze → /3, student = 5 teacher-ячеек + 2 заглушки на case."""
    nb = _synthetic_v3_notebook()
    info = practice.analyze_practice(nb)
    assert info["schema"] == "practice-skeleton/3"
    assert [p["kind"] for p in info["plan"]] == ["brief", "ticket", "case", "submission"]
    assert info["removed"] == [4, 5, 6, 7]
    student, report = practice.student_notebook(nb)
    placeholders = [c for c in student["cells"]
                    if "placeholder" in ((c.get("metadata") or {}).get("tags") or [])]
    assert len(placeholders) == 2 and len(student["cells"]) == 7
    kept = [c for c in student["cells"] if c not in placeholders]
    assert len(kept) == 5
    assert [c["metadata"]["practice"].get("kind") for c in kept] == [
        "brief", "ticket", None, "case", "submission"]
    assert report["schema"] == "practice-skeleton/3"
    assert [c["id"] for c in placeholders] == ["stub-L1-code", "stub-L1-answer"]


def test_P1_03_synthetic_v4_gives_eight_cells():
    """P3-I13: синтетический /4 → analyze /4, student = 8 ячеек: 4 открывателя + поле решения из 4 ячеек."""
    nb = _synthetic_v4_notebook()
    info = practice.analyze_practice(nb)
    assert info["schema"] == "practice-skeleton/4"
    assert info["removed"] == list(range(4, 11))
    assert [p["kind"] for p in info["plan"]] == ["brief", "data", "task", "criteria", "case"]
    student, report = practice.student_notebook(nb)
    assert len(student["cells"]) == 8
    assert report["schema"] == "practice-skeleton/4"
    assert report["inserted"] == ["stub-solution-title", "stub-solution-1",
                                  "stub-solution-2", "stub-solution-3"]
    assert [c["metadata"]["practice"].get("kind") for c in student["cells"][:4]] == [
        "brief", "data", "task", "criteria"]
    assert [c["id"] for c in student["cells"][4:]] == report["inserted"]
    assert all(c["metadata"]["practice"] == {"role": "task", "field": "solution"}
               for c in student["cells"][4:])
    # студент после проекции сам проходит analyze_practice (/4), его поле решения не вырезается
    s_info = practice.analyze_practice(student)
    assert s_info["schema"] == "practice-skeleton/4" and s_info["removed"] == []
