"""Тесты Q15: «тихо зависшие» ячейки interact как известное поведение (specs/Q15.md, INV-1…INV-5).

Конвенции tests/README.md (регрессионные тесты задачи Qxx):
- объект проверок — состояние HEAD: README и ноутбуки читаются через `git show HEAD:…`, ноутбуки — через json;
- границы коммитов — коммиты с темой «Q15:» (`git log --grep='^Q15:'`, тема проверяется отдельно);
  дифф каждого коммита — против родителя (`git diff-tree`), белый список из спеки;
- сети нет, ноутбуки не исполняются (INV-4 — статическая сверка ячеек: на HEAD они ищутся по id/якорю,
  индексы `nb.cells` — только на ревизии Q15 (`Q15_REV`), V15).
"""
import fnmatch
import copy
import json
import os
import re
import subprocess
from pathlib import Path

import pytest

import later_edits as le  # noqa: E402  (ENV-25b: записи поздних правок)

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
# (занятие, индекс в nb.cells на ревизии Q15, ключ) — факты п. 5 спеки Q15; INV-2 (таблица) и INV-4 (ноутбуки).
# Ключ: ("id", id ячейки) или ("anchor", подстрока, единственная среди code-ячеек с interact); V15.
PAIRS = [
    ("02", 34, ("anchor", "def explore_power(")),
    ("05", 7, ("id", "7306ba9b0e17")),
    ("05", 22, ("id", "894333b71090")),
    ("05", 46, ("id", "885ff11f31ac")),
    ("16", 44, ("id", "gen046")),
    ("16", 12, ("id", "gen012")),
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


def rev_text(rev, path):
    return git("show", f"{rev}:{path}")


def head_text(path):
    return rev_text("HEAD", path)


def _q15_rev():
    """Q15_REV: env `Q15_REV` или последний коммит с темой «Q15:» (тема — в Python, не --grep)."""
    env = os.environ.get("Q15_REV")
    if env:
        return env
    for line in git("log", "--format=%H%x09%s").splitlines():
        h, _, subj = line.partition("\t")
        if subj.startswith("Q15:"):
            return h
    pytest.fail("не найден коммит с темой «Q15:» (shallow-клон?)")


Q15_REV = _q15_rev()


def _src(cell):
    src = cell["source"]
    return "".join(src) if isinstance(src, list) else src


def _cell_id(cell):
    return cell.get("id") or cell.get("metadata", {}).get("id")


def lesson_cells(rev, lesson):
    path = f"{C1}/{LESSON_DIR[lesson]}/lecture.ipynb"
    return json.loads(rev_text(rev, path))["cells"]


def resolve(cells, key):
    """Индекс единственной ячейки по ключу: id — все ячейки с этим id; anchor — code-ячейки с interact и подстрокой."""
    kind, value = key
    if kind == "id":
        found = [i for i, c in enumerate(cells) if _cell_id(c) == value]
    else:
        found = [i for i, c in enumerate(cells)
                 if c["cell_type"] == "code" and "interact" in _src(c) and value in _src(c)]
    assert len(found) == 1, f"ключ {key!r}: кандидатов {len(found)}, индексы {found}"
    return found[0]


def check_interact_cells(lesson_cells_by_name, pairs):
    """Для каждой пары resolve даёт одну code-ячейку с interact (и с нужным id для ключа id)."""
    for lesson, _idx, key in pairs:
        cells = lesson_cells_by_name[lesson]
        i = resolve(cells, key)
        cell = cells[i]
        assert cell["cell_type"] == "code", f"занятие {lesson}, ячейка {i}: тип {cell['cell_type']}"
        assert "interact" in _src(cell), f"занятие {lesson}, ячейка {i}: в source нет interact"
        if key[0] == "id":
            assert _cell_id(cell) == key[1], f"занятие {lesson}, ячейка {i}: id {_cell_id(cell)!r}, ожидался {key[1]!r}"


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

def _head_cells():
    return {l: lesson_cells("HEAD", l) for l in LESSON_DIR}


def test_inv_4_corpus_cells_are_interact_code_cells_at_head():
    check_interact_cells(_head_cells(), PAIRS)


def test_inv_4_keys_match_q15_indices():
    for lesson, idx, key in PAIRS:
        got = resolve(lesson_cells(Q15_REV, lesson), key)
        assert got == idx, f"занятие {lesson}, ключ {key!r}: на {Q15_REV[:7]} индекс {got}, в таблице {idx}"


def test_inv_4_detector_interact_removed_is_red():
    cells = _head_cells()
    cells = copy.deepcopy(cells)
    i = resolve(cells["05"], ("id", "7306ba9b0e17"))
    cells["05"][i]["source"] = _src(cells["05"][i]).replace("interact", "xxx")
    with pytest.raises(AssertionError):
        check_interact_cells(cells, PAIRS)


def test_inv_4_detector_duplicated_anchor_cell_is_red():
    cells = copy.deepcopy(_head_cells())
    i = resolve(cells["02"], PAIRS[0][2])
    cells["02"].append(copy.deepcopy(cells["02"][i]))
    with pytest.raises(AssertionError):
        resolve(cells["02"], PAIRS[0][2])
    with pytest.raises(AssertionError):
        check_interact_cells(cells, PAIRS)


def test_inv_4_detector_cell_turned_markdown_is_red():
    cells = copy.deepcopy(_head_cells())
    i = resolve(cells["16"], ("id", "gen046"))
    cells["16"][i]["cell_type"] = "markdown"
    with pytest.raises(AssertionError):
        check_interact_cells(cells, PAIRS)


def test_inv_4_detector_shifted_index_is_red():
    bad = [(l, 8 if (l, i) == ("05", 7) else i, k) for l, i, k in PAIRS]
    with pytest.raises(AssertionError):
        for lesson, idx, key in bad:
            assert resolve(lesson_cells(Q15_REV, lesson), key) == idx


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
    errs = later_edit_errors(oldest)
    assert not errs, f"exec_helpers.py/conftest.py менялись с {oldest[:7]}^:\n" + "\n".join(errs)


# ENV-25b: поздняя правка tests/exec_helpers.py после Q15 — блок ENV-09b (80b3e3d: сборка фигур запускает ноутбуки тем же
# исполнителем). Запись «файл -> задача» (механизм LATER_EDITS, tests/later_edits.py): файл строго равен версии самого
# позднего коммита задачи, новее <первый коммит Q15>^; файлы без записи (conftest.py) остаются строго равны версии до Q15.
# Что вправе менять запись и её живость — test_inv_5_q15_later_edit_is_env09b_and_live.
CODE_FILES = ("tests/exec_helpers.py", "tests/conftest.py")
LATER_EDITS = {"tests/exec_helpers.py": "ENV-09b"}
LATER_FROM = os.environ.get("Q15_LATER_FROM", "HEAD")


def later_edit_errors(oldest, later_from=LATER_FROM, texts=None, edits=None):
    """INV-5, часть «код не тронут» (пустой список = норма): каждый файл CODE_FILES без записи строго равен версии
    `<oldest>^`; файл с записью — версии коммита записи (later_errors). texts — {путь: текст} подмены в памяти
    (детекторы); edits — подмена записи (детектор «запись вне exec_helpers.py»)."""
    return le.untouched_errors(f"{oldest}^", CODE_FILES, LATER_EDITS if edits is None else edits, later_from, texts)


def test_inv_5_q15_later_edit_is_env09b_and_live():
    """ENV-25b (защита записи LATER_EDITS): (1) запись называет ENV-09b, чей коммит меняет tests/exec_helpers.py и новее
    <первый коммит Q15>^, после базы файл трогали только задачи записи; (2) запись живая: без неё (Q15_LATER_FROM —
    родитель коммита слоя) INV-5 красная по exec_helpers.py; (3) детекторы: правка любого из двух файлов в памяти и
    запись, санкционирующая conftest.py, — красные и называют файл."""
    oldest = q15_commits()[0]
    assert later_edit_errors(oldest) == []                       # положительный контроль
    rel = "tests/exec_helpers.py"
    named = le.named_commits(rel, f"{oldest}^", LATER_EDITS[rel], LATER_FROM)
    assert named and le.is_task(named[0][1], "ENV-09b"), named
    print(f"\nENV-25b: {rel} после {oldest[:7]}^ меняли: {[(h[:7], s) for h, s in le._log(rel, LATER_FROM)[:4]]}")
    assert le.foreign_commits(rel, f"{oldest}^", LATER_EDITS[rel], LATER_FROM) == []
    parent = le.git("rev-parse", f"{named[0][0]}^").decode().strip()
    errs = later_edit_errors(oldest, later_from=parent)
    assert len(errs) == 1 and errs[0].startswith(rel) and "санкционированной записи нет" in errs[0], errs
    for path in CODE_FILES:
        errs = later_edit_errors(oldest, texts={path: le.tree_text(path) + "\n# мутация ENV-25b\n"})
        assert len(errs) == 1 and errs[0].startswith(f"{path}:"), (path, errs)
    # запись, уведёншая санкцию с exec_helpers.py (ложная запись для conftest.py), оставляет правку exec_helpers.py красной
    errs = later_edit_errors(oldest, edits={"tests/conftest.py": "ENV-09b"})
    assert errs == [f"tests/exec_helpers.py: изменён относительно базы {oldest}^"], errs
    errs = later_edit_errors(oldest, edits={rel: "ENV-09a"})
    assert len(errs) == 1 and errs[0].startswith(rel) and "санкционированной записи нет" in errs[0], errs
