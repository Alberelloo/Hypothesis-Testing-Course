"""Тесты Q15: «тихо зависшие» ячейки interact как известное поведение (specs/Q15.md, INV-1…INV-5).

Конвенции tests/README.md (регрессионные тесты задачи Qxx):
- объект проверок — состояние HEAD: README и ноутбуки читаются через `git show HEAD:…`, ноутбуки — через json;
- границы коммитов — коммиты с темой «Q15:» (`git log --grep='^Q15:'`, тема проверяется отдельно);
  дифф каждого коммита — против родителя (`git diff-tree`), белый список из спеки;
- сети нет, ноутбуки не исполняются (INV-4 — только статическая сверка индексов и id ячеек).
"""
import fnmatch
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = "tests/README.md"
HEADING = "### Известное поведение: ячейки с interact (Q15)"
HEADING_TITLE = "Известное поведение: ячейки с interact (Q15)"
TABLE_ANCHOR = "| 16 | `None`"
SECTION_ANCHOR = "## Сверка чисел"
C1 = "1. Дизайн и анализ экспериментов"
LESSON_DIR = {
    "02": "02. Введение в тестирование гипотез и дизайн AB",
    "05": "05. Методы ускорения AB тестов",
    "16": "16. Мета-анализ AB тестов",
}
# (занятие, индекс в nb.cells, id или None) — факты п. 5 спеки; INV-2 (таблица) и INV-4 (ноутбуки)
PAIRS = [
    ("02", 34, None),
    ("05", 7, "7306ba9b0e17"),
    ("05", 22, None),
    ("05", 46, None),
    ("16", 44, "gen046"),
    ("16", 12, "gen012"),
]
TABLE_PAIRS = {(lesson, idx) for lesson, idx, _ in PAIRS}
REQUIRED_SUBSTRINGS = [
    "cell_timeout", "total_timeout", "NotebookTimeout", "без исключения", "0027-q10-test-isolation",
    "7306ba9b0e17", "gen046", "gen012", "Agg",
]
REQUIRED_NUMBERS = ["02", "05", "16", "34", "7", "22", "46", "44", "12", "47"]
WHITELIST = [
    "tests/README.md", "specs/Q15.md", "reports/*Q15*", "docs/PROGRESS.md",
    "IMPROVEMENT-BACKLOG.md", "tests/test_Q15.py",
]
FORBIDDEN_NOTEBOOK_TIMEOUT = re.compile(r"NotebookTimeout[^.]*называет[^.]*(зависш|interact)", re.IGNORECASE)
FORBIDDEN_WORDS = ["pytest-timeout", "предупрежд", "детектир"]


def git(*args):
    r = subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
        stdin=subprocess.DEVNULL, check=True,
    )
    return r.stdout


def head_text(path):
    return git("show", f"HEAD:{path}")


def subsection(text):
    """Текст подраздела от заголовка до следующего `## ` или `### ` (None, если заголовка нет)."""
    lines = text.split("\n")
    if HEADING not in lines:
        return None
    i = lines.index(HEADING)
    j = i + 1
    while j < len(lines) and not (lines[j].startswith("## ") or lines[j].startswith("### ")):
        j += 1
    return "\n".join(lines[i:j])


def split_sentences(text):
    return [s for s in re.split(r"(?<=[.!?])\s+|\n", text) if s.strip()]


def table_pairs(sec):
    """Пары (занятие, индекс) из строк таблицы подраздела: первая колонка — два знака, вторая — индексы."""
    pairs = set()
    for line in sec.split("\n"):
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2 or not re.fullmatch(r"\d\d", cells[0]):
            continue
        for n in re.findall(r"\b\d+\b", cells[1]):
            pairs.add((cells[0], int(n)))
    return pairs


def execute_paragraph(text):
    """Абзац маркированного списка «**Исполнение ноутбуков.**» (до пустой строки или следующего пункта)."""
    lines = text.split("\n")
    starts = [i for i, l in enumerate(lines) if l.startswith("- **Исполнение ноутбуков.**")]
    assert len(starts) == 1, f"пункт «Исполнение ноутбуков» должен быть ровно один, найдено {len(starts)}"
    out = [lines[starts[0]]]
    for line in lines[starts[0] + 1:]:
        if line.strip() == "" or line.startswith("- ") or line.startswith("#"):
            break
        out.append(line)
    return "\n".join(out)


def q15_commits():
    """Коммиты с темой «Q15:» от старого к новому; проверяется, что тема начинается с `Q15:`."""
    hashes = [h for h in git("log", "--reverse", "--format=%H", "--grep=^Q15:").split() if h]
    for h in hashes:
        subject = git("log", "-1", "--format=%s", h).strip()
        assert subject.startswith("Q15:"), f"{h[:7]}: тема коммита не начинается с «Q15:»: {subject!r}"
    return hashes


def changed_files(h):
    out = git("diff-tree", "--no-commit-id", "--name-status", "-r", "--no-renames", "--root", h)
    rows = []
    for line in out.splitlines():
        if line.strip():
            status, path = line.split("\t", 1)
            rows.append((status, path))
    return rows


# ---------------------------------------------------------------- INV-1

def test_inv_1_heading_is_single_and_between_table_and_section():
    lines = head_text(README).split("\n")
    heads = [i for i, l in enumerate(lines) if l == HEADING]
    assert len(heads) == 1, f"строка «{HEADING}» должна встречаться ровно один раз, найдено {len(heads)}"
    any_like = [i for i, l in enumerate(lines)
                if l.startswith("#") and "Известное поведение: ячейки с interact" in l]
    assert len(any_like) == 1, f"заголовков с похожим текстом: {len(any_like)} (ссылки в тексте не считаются)"
    table = [i for i, l in enumerate(lines) if l.startswith(TABLE_ANCHOR)]
    section = [i for i, l in enumerate(lines) if l.startswith(SECTION_ANCHOR)]
    assert len(table) == 1 and len(section) == 1, (table, section)
    assert table[0] < heads[0] < section[0], (table[0], heads[0], section[0])


# ---------------------------------------------------------------- INV-2

def test_inv_2_content_substrings_pairs_and_non_obvious_sentence():
    sec = subsection(head_text(README))
    assert sec is not None, "подраздел не найден"
    for s in REQUIRED_SUBSTRINGS:
        assert s in sec, f"в подразделе нет подстроки {s!r}"
    numbers = set(re.findall(r"\b\d+\b", sec))
    for n in REQUIRED_NUMBERS:
        assert n in numbers, f"в подразделе нет числа {n!r} (отдельным токеном)"
    pairs = table_pairs(sec)
    assert pairs == TABLE_PAIRS, f"пары «занятие — индекс» в таблице: {sorted(pairs)}, ожидались {sorted(TABLE_PAIRS)}"
    assert "nb.cells" in sec and "с нуля" in sec, "нет фразы про индекс как позицию в nb.cells с нуля"
    assert "не диагностировались" in sec, "нет фразы, что прочие ноутбуки не диагностировались"
    candidates = [
        s for s in split_sentences(sec)
        if re.search(r"не обязательно|не\s+.*зависш", s, re.IGNORECASE)
        and re.search(r"NotebookTimeout|назван", s, re.IGNORECASE)
    ]
    assert candidates, "нет предложения «названная ячейка не обязательно зависшая» рядом с NotebookTimeout/назван"


# ---------------------------------------------------------------- INV-3

def test_inv_3_forbidden_claims_absent_and_execution_paragraph_updated():
    text = head_text(README)
    sec = subsection(text)
    assert sec is not None, "подраздел не найден"
    for s in split_sentences(sec):
        if FORBIDDEN_NOTEBOOK_TIMEOUT.search(s):
            assert re.search(r"\bне\b", s, re.IGNORECASE), f"NotebookTimeout называет зависшую ячейку: {s!r}"
    for w in FORBIDDEN_WORDS:
        assert w.lower() not in sec.lower(), f"в подразделе запрещённое слово {w!r}"
    par = execute_paragraph(text)
    assert "следите по времени прогона" not in par, f"старая фраза осталась: {par!r}"
    assert HEADING_TITLE in par, f"абзац «Исполнение ноутбуков» не ссылается на подраздел: {par!r}"


# ---------------------------------------------------------------- INV-4

def test_inv_4_corpus_cells_are_interact_code_cells_at_head():
    for lesson, idx, cid in PAIRS:
        path = f"{C1}/{LESSON_DIR[lesson]}/lecture.ipynb"
        nb = json.loads(head_text(path))
        cells = nb["cells"]
        assert idx < len(cells), f"занятие {lesson}: индекс {idx} вне nb.cells (всего {len(cells)})"
        cell = cells[idx]
        assert cell["cell_type"] == "code", f"занятие {lesson}, ячейка {idx}: тип {cell['cell_type']}"
        src = cell["source"]
        src = "".join(src) if isinstance(src, list) else src
        assert "interact" in src, f"занятие {lesson}, ячейка {idx}: в source нет interact"
        if cid is not None:
            got = cell.get("id") or cell.get("metadata", {}).get("id")
            assert got == cid, f"занятие {lesson}, ячейка {idx}: id {got!r}, ожидался {cid!r}"


# ---------------------------------------------------------------- INV-5

def test_inv_5_q15_commits_touch_only_whitelist_and_code_untouched():
    hashes = q15_commits()
    assert hashes, "нет коммитов с темой «Q15:»"
    union = []
    for h in hashes:
        for status, path in changed_files(h):
            union.append((h[:7], status, path))
    outside = [u for u in union if not any(fnmatch.fnmatchcase(u[2], p) for p in WHITELIST)]
    assert not outside, f"пути вне белого списка: {outside}"
    for h, status, path in union:
        is_test_module = path.startswith("tests/") and path.endswith(".py") and "/" not in path[len("tests/"):]
        if is_test_module:
            assert (status, path) == ("A", "tests/test_Q15.py"), f"{h}: tests/*.py с недопустимым статусом: {status} {path}"
    oldest = hashes[0]
    diff = git("diff", f"{oldest}^", "HEAD", "--", "tests/exec_helpers.py", "tests/conftest.py")
    assert diff == "", f"exec_helpers.py/conftest.py менялись с {oldest[:7]}^:\n{diff}"
