"""META-1…META-5: базовые структурные проверки корпуса Курса I.

Файл общий для всех задач (спека B01, раздел «META-1…META-5»). Здесь нет git,
allowlist и конкретных чисел занятий: только структура папок, паспортов и шапок.
"""
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
C1 = ROOT / "1. Дизайн и анализ экспериментов"

LESSON_RE = re.compile(r"^(\d{2}|П\d+)\. ")
# Зарезервированные номера семинаров (ADR 0004, «Планируемые места»; ADR 0008 — П7 создан;
# B13-P5: смена ожидаемого состояния — П5 создан, зарезервирован только П6;
# B13-P6: смена ожидаемого состояния — П6 создан, зарезервированных номеров нет).
RESERVED_SEMINARS = set()
# Справочные папки курса, которые не являются занятиями (ADR 0017: банк разминок `bank/`).
NON_LESSON_DIRS = {"bank"}


def _subdirs(path):
    return sorted(d for d in path.iterdir() if d.is_dir())


def _prefix(d):
    return LESSON_RE.match(d.name).group(1)


def _lesson_dirs():
    return [d for d in _subdirs(C1) if LESSON_RE.match(d.name)]


LESSONS = _lesson_dirs()
LESSON_IDS = [_prefix(d) for d in LESSONS]


def _cell_text(cell):
    src = cell["source"]
    return "".join(src) if isinstance(src, list) else src


def test_meta_1_structure_numbering():
    """META-1: подпапки C1 соответствуют LESSON_RE; номера лекций 01..T без пробелов и
    повторов; номера семинаров П1..ПP без повторов."""
    all_dirs = _subdirs(C1)
    bad = [d.name for d in all_dirs if not LESSON_RE.match(d.name) and d.name not in NON_LESSON_DIRS]
    assert not bad, f"подпапки не по формату NN./ПN.: {bad}"

    prefixes = [_prefix(d) for d in LESSONS]
    lectures = sorted(p for p in prefixes if p.isdigit())
    seminars = sorted(p for p in prefixes if p.startswith("П"))
    assert len(set(prefixes)) == len(prefixes), f"повторы номеров: {prefixes}"

    expected_lectures = [f"{i:02d}" for i in range(1, len(lectures) + 1)]
    assert lectures == expected_lectures, f"лекции не непрерывны: {lectures}"
    # Пропуск номеров допускается только для зарезервированных в ADR 0004 («Планируемые места»)
    # и ADR 0008; сейчас таких нет. П5 создан в B13-P5 (M5), П6 — в B13-P6 (M6), П7 — в B07a.
    # Любой другой пропуск — дефект.
    max_n = max(int(s[1:]) for s in seminars)
    expected_sem = [f"П{i}" for i in range(1, max_n + 1) if f"П{i}" not in RESERVED_SEMINARS]
    assert sorted(seminars, key=lambda s: int(s[1:])) == expected_sem, (
        f"семинары не непрерывны (кроме зарезервированных {sorted(RESERVED_SEMINARS)}): {seminars}"
    )


@pytest.mark.parametrize("lesson", LESSONS, ids=LESSON_IDS)
def test_meta_2_files_per_lesson(lesson):
    """META-2: лекция — lecture.ipynb без practice.ipynb; семинар — наоборот; README.md есть."""
    is_seminar = _prefix(lesson).startswith("П")
    has_lec = (lesson / "lecture.ipynb").is_file()
    has_pr = (lesson / "practice.ipynb").is_file()
    assert (lesson / "README.md").is_file(), "нет README.md"
    if is_seminar:
        assert has_pr and not has_lec, f"семинар: practice={has_pr}, lecture={has_lec}"
    else:
        assert has_lec and not has_pr, f"лекция: lecture={has_lec}, practice={has_pr}"


@pytest.mark.parametrize("lesson", LESSONS, ids=LESSON_IDS)
def test_meta_3_readme_header(lesson):
    """META-3: первая строка README — `# {prefix}. <название>`; паспорта в README нет (ENV-60: строка
    `> **Курс:** … **Время:** … **Статус:**` убрана, канон часов/статуса — PLAN.md; до ENV-60 строка была
    обязательной). Детектор: возвращённый паспорт — красный."""
    p = _prefix(lesson)
    text = (lesson / "README.md").read_text(encoding="utf-8")
    lines = text.splitlines()
    assert re.match(rf"^# {re.escape(p)}\. \S", lines[0]), f"первая строка: {lines[0]!r}"
    assert not [l for l in lines if l.startswith("> **Курс:**")], "в README вернулась строка паспорта '> **Курс:**'"
    for mark in ("**Курс:**", "**Время:**", "**Статус:**", "**Мини-блок:**"):
        assert mark not in text, f"в README занятия остался «{mark}»"


@pytest.mark.parametrize("lesson", LESSONS, ids=LESSON_IDS)
def test_meta_4_notebook_header(lesson):
    """META-4: ноутбук парсится json, nbformat == 4, cells не пуст, cells[0] — markdown,
    первая строка cells[0] — `# {prefix}. <название>`."""
    p = _prefix(lesson)
    nb_path = lesson / ("practice.ipynb" if p.startswith("П") else "lecture.ipynb")
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    assert nb.get("nbformat") == 4, f"nbformat={nb.get('nbformat')}"
    assert nb["cells"], "cells пуст"
    first = nb["cells"][0]
    assert first["cell_type"] == "markdown", f"cells[0]={first['cell_type']}"
    first_line = _cell_text(first).splitlines()[0] if _cell_text(first) else ""
    assert re.match(rf"^# {re.escape(p)}\. \S", first_line), (
        f"первая строка cells[0]: {first_line!r}"
    )


@pytest.mark.parametrize("lesson", LESSONS, ids=LESSON_IDS)
def test_meta_5_course_readme_table(lesson):
    """META-5 (README-PR): в C1/README.md есть строка таблицы для занятия — лекция `| NN |` в «Лекциях»,
    практика `| N |` в «Практиках»; ячейка названия — ссылка на папку занятия."""
    text = (C1 / "README.md").read_text(encoding="utf-8")
    p = _prefix(lesson)
    if p.startswith("П"):
        row = re.search(rf"^\| {p[1:]} \| \[[^\]]+\]\(<{re.escape(lesson.name)}/>\) \|", text, re.M)
    else:
        row = re.search(rf"^\| {p} \| \[[^\]]+\]\(<{re.escape(lesson.name)}/>\) \|", text, re.M)
    assert row, f"нет строки таблицы для {p} в C1/README.md"


def test_meta_5_table_rows_exist():
    """META-5 (обратная часть): каждая строка таблиц «Лекции»/«Практики» ссылается на существующую папку."""
    text = (C1 / "README.md").read_text(encoding="utf-8")
    names = {d.name for d in LESSONS}
    rows = re.findall(r"^\| (?:\d{2}|\d) \| \[[^\]]+\]\(<([^>]+)/>\) \|", text, re.M)
    assert rows, "в C1/README.md нет строк таблиц занятий"
    missing = [r for r in rows if r not in names]
    assert not missing, f"строки таблицы без папки: {missing}"
    assert len(rows) == len(LESSON_IDS), f"строк таблиц: {len(rows)}, занятий: {len(LESSON_IDS)}"
