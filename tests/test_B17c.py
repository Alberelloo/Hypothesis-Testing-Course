"""Тесты B17c: перенос «Культуры» из занятия 05 в плейбук 17 (specs/B17c.md, INV-1…INV-7).

Конвенции tests/README.md (регрессионные тесты задачи Bxx):
- объекты задачи — коммиты с темой, начинающейся с «B17c:»; BASE = родитель первого из них;
- REV = последний коммит «B17c:», меняющий файлы курса (env B17C_REV переопределяет;
  B17C_REV=adf4b24^ — демонстрация падения на состоянии до задачи);
- файлы задачи = объединение файлов коммитов «B17c:» против их родителей;
- ноутбуки парсятся через json.loads(git show REV:path), без nbformat; сети нет.

Медленные тесты (`@pytest.mark.slow`): INV-6 — сборка REV в git worktree, mkdocs build из .venv-site,
обход HTML (`_crawl` как в test_B30) и полный not-slow набор во вложенном прогоне без этого файла.
Быстрые тесты INV-6 — сборка рабочего дерева build_site.py и синтетические нарушения R4.

Детекторы INV-4 — копии правил: test_B04 (R1/RA+RB по абзацам), test_B01 (INV-1b, старая нумерация),
test_B03 (ссылки вперёд без маркера «позже в курсе»), правило чисел B17a INV-4(г).
Исключения INV-4 — только те фразы, которые сама спека требует буквально (см. `_MANDATED_*`).
"""
import fnmatch
import functools
import importlib.util
import json
import os
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, unquote

import pytest

ROOT = Path(__file__).resolve().parents[1]
C1 = "1. Дизайн и анализ экспериментов"
C05 = f"{C1}/05. Методы ускорения AB тестов"
C17 = f"{C1}/17. AB тесты в компаниях"
NB05 = f"{C05}/lecture.ipynb"
README05 = f"{C05}/README.md"
NB17 = f"{C17}/lecture.ipynb"
README17 = f"{C17}/README.md"
PB = f"{C17}/playbook"
PBF = f"{PB}/process-infrastructure.md"
OLD_PB = [f"{PB}/lifecycle-and-roles.md", f"{PB}/design-doc-template.md",
          f"{PB}/srm-runbook.md", f"{PB}/gray-result-protocol.md"]
README_C1 = f"{C1}/README.md"
PLAN = "PLAN.md"
CANON = "tests/hours_canon.py"
BUILD = "site/build_site.py"
ADR = "docs/decisions/0015-b17-experiment-process.md"
PREFIX = "https://github.com/Alberelloo/Hypothesis-Testing-Course/tree/main/"  # ADR 0002 D3
D3_RE = re.compile(r"\]\((https://github\.com/Alberelloo/Hypothesis-Testing-Course/tree/main/[^)\s]+)\)")

REMOVED = ["6cd46864f555", "da843a2022c3", "5f10f37ab490", "aa071e8d1444",
           "27764d95e5bf", "5035112207b2", "77fc336e0b7b"]        # R1.1
INTRO = "d1270c895a6c"                                             # R1.2 Заключение
HEAD = "31764c596b11"                                              # R1.3 шапка
LINK = "b17c-link"                                                 # R1.4
INFRA = "b17c-infra"                                               # R3.1
PLAN_LINE = "4. Культура тестирования: почему процессы ускоряют эксперименты не меньше математики.\n"
N_OLD17 = 73                                                       # ячейки 0…72 — состояние до B17c

PB_HEADS = ["Календарь тестов", "Автоматические отчёты", "Требования к платформе",
            "Договорённости между командами", "Если тестов 5–10 в квартал", "Источники"]
PB_H1 = "# Инфраструктура процесса: календарь, отчёты, платформа"
CAL_HEADER = ["Поле", "Что записать", "Кто заполняет"]
TEAM_HEADER = ["Команда", "Договорённость", "Где в процессе"]
# R2.6 — заголовок «Если тестов 5–10 в квартал» предписан спекой; это единственное «5–10» в новых текстах
_MANDATED_HEAD = "## Если тестов 5–10 в квартал"
# R1.5 — фраза «в плейбуке занятия 17» в строке «Обзор» README 05 предписана спекой буквально
_MANDATED_README05 = "в плейбуке занятия 17"

# Таблица соответствия R2 (регэкспы — по тексту раздела, регистр игнорируется)
UTABLE = [
    ("U1", "Календарь тестов", [r"кампани", r"аудитори"]),
    ("U2", "Требования к платформе", [r"флаг", r"без релиза"]),
    ("U3", "Автоматические отчёты", [r"подглядыван", r"последовательн"]),
    ("U4", "Автоматические отчёты", [r"до начала теста", r"поправк"]),
    ("U5", "Автоматические отчёты", [r"практически значим", r"gray-result-protocol\.md"]),
    ("U6", "Автоматические отчёты", [r"уведомлени", r"не является сигналом к остановке"]),
    ("U7", "Календарь тестов", [r"слой", r"метрик", r"окончани"]),
    ("U8", "Требования к платформе", [r"без разработчиков", r"ревью"]),
    ("U9", "Договорённости между командами", [r"до начала разработки"]),
    ("U10", "Договорённости между командами", [r"маркетинг", r"календар"]),
    ("U11", "Договорённости между командами", [r"разработк", r"флаг"]),
    ("U12", "Договорённости между командами", [r"каталог", r"нормальн"]),
]

# INV-4 детекторы — копии из tests/test_B04.py (R1, RA, RB) и tests/test_B01.py (INV-1b)
R1 = re.compile(r"(?i)значимо\s+не\s+(ухудш\w*|хуже|вырос\w*)")
RA = re.compile(r"(?i)(незначим\w*|не\s+значим\w*|значимо\s+не\s+измен\w*)")
RB = re.compile(r"(?i)(безопасн\w*|не\s+ухудшил\w*|вреда\s+нет|никакого\s+вреда|всё\s+выполнено)")
OLD = r"(?:1\.0[1-8]|2\.0[1-9]|2\.1[01]|3\.0[12])"
OLD_RE = re.compile(r"(?<![\d.,])" + OLD + r"(?![\d%])")
# INV-4 / test_B03 INV-3: порядок занятий (таблица «Порядок» M1…M7)
MARKER = "позже в курсе"
ORDER_FLAT = ["01", "02", "П1", "04", "08", "06", "07", "П2", "05", "03", "09", "10", "П4",
              "11", "12", "П3", "13", "14", "15", "16", "17", "П7"]
POS = {n: i for i, n in enumerate(ORDER_FLAT)}
LINK_A = re.compile(r"(?i)(лекци|заняти|практик|семинар)\w*\s+\[?(\d\d|П\d)(?!\d)")
BARE_SEM = re.compile(r"(?<![\w/.%-])(П\d)(?!\d)")
FOLDER_NUM_RE = re.compile(r"(\d\d|П\d)\. ")
SEP_RE = re.compile(r"\|[\s:\-|]+\|")


# ---------------------------------------------------------------- git
def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", check=True).stdout


def _exists(rev, rel):
    return subprocess.run(["git", "cat-file", "-e", f"{rev}:{rel}"], cwd=ROOT,
                          capture_output=True).returncode == 0


def _blob(rev, rel):
    return _git("show", f"{rev}:{rel}") if _exists(rev, rel) else None


def _need(rev, rel):
    text = _blob(rev, rel)
    assert text is not None, f"файла {rel} нет на ревизии {rev}"
    return text


def _files_of(commit):
    return set(f for f in _git("show", "--name-only", "--format=", commit).splitlines() if f)


def _task_commits():
    rows = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H\t%s").splitlines()]
    return [h for h, s in rows if s.startswith("B17c:")]


COMMITS = _task_commits()
assert COMMITS, "нет коммитов с темой «B17c:»"
C1_COMMITS = [h for h in COMMITS if any(f.startswith(C1 + "/") for f in _files_of(h))]
assert C1_COMMITS, "нет коммитов «B17c:», меняющих файлы курса"
BASE = f"{COMMITS[0]}^"
REV = os.environ.get("B17C_REV", C1_COMMITS[-1])
TASK_FILES = set().union(*(_files_of(h) for h in COMMITS))


# ---------------------------------------------------------------- разбор
def _j(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _src(cell):
    return _j(cell.get("source", ""))


def _cid(cell):
    """id ячейки: metadata.id (nbformat 4.0, 05) или верхнеуровневый id (nbformat 4.5, 17)."""
    return cell.get("id") or cell.get("metadata", {}).get("id")


def _id_location(cell):
    return "top" if cell.get("id") else ("metadata" if cell.get("metadata", {}).get("id") else None)


def _nb(rev, rel):
    return json.loads(_need(rev, rel))


def _cells_by_id(cells):
    ids = [_cid(c) for c in cells]
    assert len(ids) == len(set(ids)), "метаданные id ячеек не уникальны"
    return {_cid(c): c for c in cells}


def _md_src(nb):
    return [_src(c) for c in nb["cells"] if c.get("cell_type") == "markdown"]


def _heads(text):
    return [m.group(1) for m in re.finditer(r"(?m)^## (.+?)\s*$", text)]


def _section(text, title):
    ms = list(re.finditer(r"(?m)^## (.+?)\s*$", text))
    idx = [i for i, m in enumerate(ms) if m.group(1) == title]
    assert len(idx) == 1, f"раздел «## {title}»: найдено {len(idx)}"
    i = idx[0]
    end = ms[i + 1].start() if i + 1 < len(ms) else len(text)
    return text[ms[i].end():end]


def _split_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _tables(text):
    """Таблицы текста: [(шапка, строки данных)]; таблица — непрерывный блок строк с «|»."""
    blocks, cur = [], []
    for line in text.splitlines():
        if line.startswith("|"):
            cur.append(line.strip())
        elif cur:
            blocks.append(cur)
            cur = []
    if cur:
        blocks.append(cur)
    return [(_split_row(b[0]), [_split_row(ln) for ln in b[1:] if not SEP_RE.fullmatch(ln)])
            for b in blocks]


def _d3_path(url):
    return unquote(url[len(PREFIX):])


def _folder_num(path):
    parts = path.split("/")
    m = FOLDER_NUM_RE.match(parts[1] + " ") if len(parts) > 1 else None
    return m.group(1) if m else None


def _lesson_refs(text):
    """(номер, конец совпадения): «занятие NN», markdown-ссылка на папку Курса I, голый «ПN»."""
    out = [(m.group(2), m.end()) for m in LINK_A.finditer(text)]
    out += [(_folder_num(_d3_path(m.group(1))), m.end()) for m in D3_RE.finditer(text)]
    out += [(m.group(1), m.end()) for m in BARE_SEM.finditer(text)]
    return [(n, e) for n, e in out if n]


@functools.lru_cache(maxsize=None)
def _b03():
    return _load("t_b03_probe", "tests/test_B03.py")


def _forward_from(base, text):
    """Ссылки вперёд относительно занятия base без маркера «позже в курсе» в 40 символах —
    детектор test_B03.find_forward_candidates (INV-3), порядок — его же POS."""
    b03 = _b03()
    bad = []
    for end, (y, _start) in sorted(b03.find_forward_candidates(text, base).items()):
        if y in b03.POS and base in b03.POS and b03.POS[y] > b03.POS[base] \
                and b03.MARKER not in text[end:end + 40]:
            bad.append(y)
    return bad


def _numeric_residue(text):
    """Цифры после вычета разрешённого: цели ссылок, [NN] — номера занятий в D3-ссылках, заголовок R2.6,
    «ПN», «A/B», «E1–6», маркеры нумерованного списка."""
    t = re.sub(r"\]\([^)]*\)", "]", text)
    t = re.sub(r"\[(\d\d|П\d)\]", " ", t)
    t = t.replace(_MANDATED_HEAD, " ")
    t = re.sub(r"П[1-7]\b", " ", t)
    t = re.sub(r"A/B|A/A", " ", t)
    t = re.sub(r"E[1-6]\b", " ", t)
    t = re.sub(r"(?m)^\s*\d+\.\s", " ", t)
    return re.findall(r"\d+", t)


def _paragraphs(text):
    return [p for p in re.split(r"\n\s*\n", text) if p.strip()]


def _hunks(diff):
    """Удалённые и добавленные строки -U0 диффа + заголовки ханков."""
    removed, added, heads = [], [], []
    for ln in diff.splitlines():
        m = re.match(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", ln)
        if m:
            heads.append(ln)
            continue
        if ln.startswith("+++") or ln.startswith("---"):
            continue
        if ln.startswith("-"):
            removed.append(ln[1:])
        elif ln.startswith("+"):
            added.append(ln[1:])
    return heads, removed, added


def _added_lines(rel):
    diff = _git("diff", "-U0", BASE, REV, "--", rel)
    return "\n".join(ln[1:] for ln in diff.splitlines() if ln.startswith("+") and not ln.startswith("+++"))


def _new_texts():
    """Новые тексты задачи (REV): плейбук, b17c-link, b17c-infra, добавленные строки README 05 и 17."""
    nb05 = _nb(REV, NB05)["cells"]
    nb17 = _nb(REV, NB17)["cells"]
    link = _src(_cells_by_id(nb05)[LINK])
    infra = _src(_cells_by_id(nb17)[INFRA])
    return {"playbook": _need(REV, PBF), LINK: link, INFRA: infra,
            "README05+": _added_lines(README05), "README17+": README17_INS}


# R3.2 — вставка в строку 6 README 17 (INV-5 проверяет, что других изменений нет)
README17_INS = ", календарь тестов, автоматические отчёты и требования к платформе"


# ---------------------------------------------------------------- INV-1 (структура 05)
def test_inv_1_ids_are_base_minus_removed_plus_link_in_order():
    """INV-1: id ячеек 05 на REV = id BASE − 7 удалённых (R1.1) + b17c-link в конце; порядок тот же."""
    base_ids = [_cid(c) for c in _nb(BASE, NB05)["cells"]]
    rev_ids = [_cid(c) for c in _nb(REV, NB05)["cells"]]
    assert len(base_ids) == 80, f"BASE: ячеек {len(base_ids)}, ожидалось 80"
    expected = [i for i in base_ids if i not in REMOVED] + [LINK]
    assert rev_ids == expected, f"id REV ≠ ожидаемым.\nлишние: {set(rev_ids) - set(expected)}\n" \
                                f"нехватает: {set(expected) - set(rev_ids)}\nlen={len(rev_ids)} ≠ {len(expected)}"
    assert len(rev_ids) == 74


def test_inv_1_last_cell_is_markdown_link_without_details_or_heading():
    """INV-1: последняя ячейка 05 — markdown b17c-link, без <details> и без строки-заголовка «#»."""
    last = _nb(REV, NB05)["cells"][-1]
    assert _cid(last) == LINK, f"последняя ячейка: {_cid(last)}"
    assert last["cell_type"] == "markdown"
    src = _src(last)
    assert "<details" not in src, "в b17c-link есть <details>"
    assert not any(ln.startswith("#") for ln in src.splitlines()), "в b17c-link есть строка-заголовок"


def test_inv_1_unchanged_cells_are_json_equal_to_base_and_same_order():
    """INV-1: все ячейки, кроме HEAD, INTRO и LINK, — json.dumps равен BASE (тип, source, outputs, metadata)."""
    base = _cells_by_id(_nb(BASE, NB05)["cells"])
    rev = _cells_by_id(_nb(REV, NB05)["cells"])
    skip = {HEAD, INTRO, LINK}
    diffs = [i for i in rev if i not in skip and json.dumps(rev[i], ensure_ascii=False)
             != json.dumps(base[i], ensure_ascii=False)]
    assert not diffs, f"ячейки, отличающиеся от BASE: {diffs}"


def test_inv_1_intro_cell_equals_first_paragraph_of_base_conclusion():
    """INV-1: d1270c895a6c == «## Заключение\\n\\n» + первый абзац BASE + «\\n» (R1.2)."""
    base_src = _src(_cells_by_id(_nb(BASE, NB05)["cells"])[INTRO])
    para1 = base_src.split("\n\n")[1]
    assert para1.startswith("Снизить дисперсию можно") and para1.endswith("воздействие уже повлияло.")
    expected = "## Заключение\n\n" + para1 + "\n"
    got = _src(_cells_by_id(_nb(REV, NB05)["cells"])[INTRO])
    assert got == expected, f"Заключение на REV:\n{got!r}\nожидалось:\n{expected!r}"


def test_inv_1_head_cell_differs_from_base_only_by_plan_item_4():
    """INV-1: 31764c596b11 == BASE без строки «4. Культура…» (R1.3), прочее побайтно."""
    base_src = _src(_cells_by_id(_nb(BASE, NB05)["cells"])[HEAD])
    assert base_src.count(PLAN_LINE) == 1, "строка плана п. 4 не найдена ровно один раз в BASE"
    expected = base_src.replace(PLAN_LINE, "", 1)
    got = _src(_cells_by_id(_nb(REV, NB05)["cells"])[HEAD])
    assert got == expected, f"шапка на REV:\n{got!r}\nожидалось:\n{expected!r}"


def test_inv_1_notebook_metadata_and_format_equal_base():
    """INV-1: metadata и nbformat ноутбука 05 равны BASE."""
    b, r = _nb(BASE, NB05), _nb(REV, NB05)
    assert b["metadata"] == r["metadata"], "metadata ноутбука изменилась"
    assert (b["nbformat"], b["nbformat_minor"]) == (r["nbformat"], r["nbformat_minor"])


# ---------------------------------------------------------------- INV-2 (контент 05 и README 05)
def test_inv_2_no_culture_word_in_markdown_cells_of_05():
    """INV-2: в md-ячейках 05 на REV нет «культур» (регистр игнорируется)."""
    bad = [(_cid(c), m.group(0)) for c in _nb(REV, NB05)["cells"] if c.get("cell_type") == "markdown"
           for m in [re.search(r"(?i)культур\w*", _src(c))] if m]
    assert not bad, f"«культур» в md-ячейках 05: {bad}"


def test_inv_2_link_cell_points_to_d3_folder_17_then_positive_marker_and_file():
    """INV-2: b17c-link содержит D3-URL папки 17; в 40 символах после «)» — «позже в курсе»;
    есть текст `playbook/process-infrastructure.md`; без ](playbook/."""
    src = _src(_cells_by_id(_nb(REV, NB05)["cells"])[LINK])
    urls = D3_RE.findall(src)
    assert urls, "в b17c-link нет D3-ссылки"
    u17 = [u for u in urls if _d3_path(u) == C17]
    assert u17, f"D3-ссылок на папку 17 нет; найдено: {[_d3_path(u) for u in urls]}"
    m = re.search(r"\]\(" + re.escape(u17[0]) + r"\)", src)
    assert m, "ссылка на 17 не в формате [текст](URL)"
    after = src[m.end():m.end() + 40]
    assert MARKER in after, f"после «)» нет «позже в курсе» в 40 символах: {after!r}"
    assert "`playbook/process-infrastructure.md`" in src, "нет указания файла плейбука"
    assert "](playbook/" not in src, "в b17c-link есть относительная ссылка на playbook/"


def test_inv_2_readme05_has_no_culture_four_goals_no_836056_line3_unchanged():
    """INV-2: README 05 — нет «культур»; в «Цели занятия» 4 пункта; нет 836056; строка 3 == BASE;
    нет ](playbook/."""
    rev = _need(REV, README05)
    base = _need(BASE, README05)
    assert not re.search(r"(?i)культур", rev), "в README 05 осталось «культур»"
    goals = _section(rev, "Цели занятия")
    n_goals = len([ln for ln in goals.splitlines() if ln.startswith("- ")])
    assert n_goals == 4, f"пунктов в «Цели занятия»: {n_goals}, ожидалось 4"
    assert "836056" not in rev, "в README 05 осталась ссылка 836056"
    assert rev.splitlines()[2] == base.splitlines()[2], "строка 3 README 05 изменилась"
    assert "](playbook/" not in rev, "в README 05 есть ](playbook/"


# ---------------------------------------------------------------- INV-3 (плейбук)
def test_inv_3_file_exists_h1_and_h2_list_equal_r2():
    """INV-3: файл существует; H1 и список «##» равны R2 в указанном порядке."""
    text = _need(REV, PBF)
    assert any(ln == PB_H1 for ln in text.splitlines()), "нет H1 «# Инфраструктура процесса: …»"
    assert _heads(text) == PB_HEADS, f"разделы ##: {_heads(text)}\nожидалось: {PB_HEADS}"
    assert "новых порогов и формул" in text.lower(), "нет фразы «новых порогов и формул не вводит»"


@pytest.mark.parametrize("uid,title,patterns", UTABLE, ids=[u[0] for u in UTABLE])
def test_inv_3_u_items_found_in_their_section(uid, title, patterns):
    """INV-3: регэкспы таблицы соответствия (U1…U12) найдены в тексте своего раздела."""
    sec = _section(_need(REV, PBF), title)
    missing = [p for p in patterns if not re.search("(?i)" + p, sec)]
    assert not missing, f"{uid} в разделе «{title}»: не найдено {missing}"


def test_inv_3_calendar_table_at_least_5_rows_and_header():
    """INV-3: таблица «Календарь тестов» — шапка R2.2, ≥ 5 строк данных."""
    tables = _tables(_section(_need(REV, PBF), "Календарь тестов"))
    assert tables, "в разделе «Календарь тестов» нет таблицы"
    header, rows = tables[0]
    assert header == CAL_HEADER, f"шапка: {header}"
    assert len(rows) >= 5, f"строк данных: {len(rows)}"


def test_inv_3_team_agreements_table_exactly_4_rows():
    """INV-3: таблица «Договорённости между командами» — шапка R2.5, 4 строки данных."""
    tables = _tables(_section(_need(REV, PBF), "Договорённости между командами"))
    assert tables, "нет таблицы договорённостей"
    header, rows = tables[0]
    assert header == TEAM_HEADER, f"шапка: {header}"
    assert len(rows) == 4, f"строк данных: {len(rows)}"


def test_inv_3_source_habr_836056_in_sources_section():
    """INV-3: «836056» есть в разделе «Источники»."""
    assert "836056" in _section(_need(REV, PBF), "Источники")


def test_inv_3_d3_links_point_to_existing_folders_and_cover_required_lessons():
    """INV-3: все D3-ссылки ведут на существующие папки; номера занятий ⊇ {02, 04, 05, 09, 16, 17}."""
    text = _need(REV, PBF)
    urls = D3_RE.findall(text)
    assert urls, "в плейбуке нет D3-ссылок"
    missing = [_d3_path(u) for u in urls if not (ROOT / _d3_path(u)).is_dir()]
    assert not missing, f"D3-ссылки на несуществующие папки: {missing}"
    nums = {_folder_num(_d3_path(u)) for u in urls}
    need = {"02", "04", "05", "09", "16", "17"}
    assert need <= nums, f"не хватает занятий: {need - nums}; есть: {sorted(n for n in nums if n)}"


def test_inv_3_relative_links_resolve_to_playbook_files():
    """INV-3: относительные ссылки плейбука ведут на существующие файлы playbook/."""
    text = _need(REV, PBF)
    rel = [t for t in re.findall(r"\]\(([^)\s]+)\)", text)
           if not re.match(r"^(https?:|#)", t)]
    assert rel, "относительных ссылок нет (ожидались lifecycle/design-doc/gray-result)"
    missing = [t for t in rel if not (ROOT / PB / t.split("#")[0]).is_file()]
    assert not missing, f"относительные ссылки на несуществующие файлы: {missing}"
    assert {"lifecycle-and-roles.md", "design-doc-template.md", "gray-result-protocol.md"} <= set(rel)


# ---------------------------------------------------------------- INV-4 (статистика и детекторы)
def test_inv_4_no_numbers_outside_d3_urls_and_mandated_heading():
    """INV-4: в новых текстах нет цифр, кроме D3-URL, номеров занятий в [NN]-ссылках и заголовка R2.6.
    README 05: фраза «в плейбуке занятия 17» предписана R1.5 буквально — исключена (см. отчёт)."""
    for key, text in _new_texts().items():
        t = text.replace(_MANDATED_README05, " ") if key == "README05+" else text
        res = _numeric_residue(t)
        assert not res, f"цифры в «{key}» вне разрешённого: {res}"


def test_inv_4_no_fivetoten_outside_mandated_heading():
    """INV-4: «5–10» не встречается в новых текстах, кроме заголовка R2.6 (предписан спекой)."""
    for key, text in _new_texts().items():
        cnt = text.count("5–10")
        if key == "playbook":
            cnt -= text.count(_MANDATED_HEAD)
        assert cnt == 0, f"«5–10» вне заголовка R2.6 в «{key}»: {cnt}"


def test_inv_4_no_code_in_backticks_except_r14_file_name():
    """INV-4: бэктиков нет, кроме `playbook/process-infrastructure.md` в b17c-link — это предписано R1.4
    буквально (спека R1.4 требует бэктики для имени файла; INV-4 «нет кода в бэктиках» — неоднозначность,
    зафиксирована в отчёте). Буквальное чтение INV-4 даёт 1 нарушение: см. тест с выводом фактов."""
    spans = {k: re.findall(r"`([^`]*)`", t) for k, t in _new_texts().items()}
    assert spans[LINK] == ["playbook/process-infrastructure.md"], f"b17c-link: {spans[LINK]}"
    for k in ("playbook", INFRA, "README05+", "README17+"):
        assert spans[k] == [], f"бэктики в «{k}»: {spans[k]}"


def test_inv_4_no_plain_lesson_number_references_or_pair_02_05():
    """INV-4: нет «занятие NN» и «занятий 02 и 05» без ссылки; «занятия 17» в README 05 — предписано R1.5."""
    for key, text in _new_texts().items():
        t = text.replace(_MANDATED_README05, " ") if key == "README05+" else text
        bad = re.findall(r"(?i)занят\w*\s+(\d{2}|П\d)(?![\d%])", t)
        assert not bad, f"«занятие NN» без ссылки в «{key}»: {bad}"
        assert not re.search(r"(?i)занятий\s+02\s+и\s+05", t), f"«занятий 02 и 05» в «{key}»"


def test_inv_4_detectors_b04_b01_b03_on_new_texts():
    """INV-4: детекторы test_B04 (R1, RA+RB в одном абзаце), test_B01 INV-1b и test_B03 (ссылки вперёд
    относительно 05 без маркера) — 0 срабатываний по новым текстам."""
    texts = _new_texts()
    problems = []
    for key, text in texts.items():
        for p in _paragraphs(text):
            if R1.search(p):
                problems.append((key, "R1", p[:100]))
            elif RA.search(p) and RB.search(p):
                problems.append((key, "R2", p[:100]))
        if OLD_RE.search(text):
            problems.append((key, "B01", OLD_RE.search(text).group(0)))
    assert not problems, f"срабатывания детекторов B04/B01: {problems}"
    fw = _forward_from("05", texts[LINK])
    assert not fw, f"ссылки вперёд из 05 без маркера в b17c-link: {fw}"
    assert not _forward_from("05", texts["README05+"]), "ссылки вперёд без маркера в README 05"
    assert not _forward_from("17", texts["playbook"]), "ссылки вперёд без маркера в плейбуке"


def test_inv_4_detectors_fire_on_synthetic_violations():
    """INV-4 (сила детекторов): на заведомо плохих синтетических фразах каждый детектор срабатывает."""
    assert _forward_from("05", "см. занятие [17](https://example.org/x) дальше.") == ["17"], "ссылка вперёд не найдена"
    assert _forward_from("05", "см. [17](" + PREFIX + "x) позже в курсе.") == [], "маркер не учтён"
    assert _numeric_residue("через 5 тестов"), "правило чисел не срабатывает"
    assert R1.search("значимо не ухудшил конверсию") and RA.search("незначимый эффект")
    assert RA.search("незначимый") and RB.search("безопасно"), "R2 не срабатывает"
    assert OLD_RE.search("см. 2.05 в тексте"), "INV-1b не срабатывает"
    assert re.search(r"(?i)занят\w*\s+(\d{2}|П\d)", "в занятие 09 назад"), "«занятие NN» не срабатывает"


def test_inv_4_no_banned_phrases_in_new_texts():
    """INV-4: нет «в разы», «<details», «процесс важнее»."""
    for key, text in _new_texts().items():
        low = text.lower()
        for phrase in ("в разы", "<details", "процесс важнее"):
            assert phrase not in low, f"фраза «{phrase}» в «{key}»"


def test_inv_4_fact_literal_readings_of_backticks_and_5_10_counted():
    """ФАКТ (без падения): сколько нарушений дают буквальные чтения INV-4 без исключений, предписанных
    спекой. Печатается в лог; тест не падает — это документирование неоднозначности."""
    texts = _new_texts()
    backticks = sum(len(re.findall(r"`[^`]*`", t)) for t in texts.values())
    fivetoten = sum(t.count("5–10") for t in texts.values())
    cyr_cells_lesson = sum(len(re.findall(r"(?i)занят\w*\s+\d{2}", t)) for t in texts.values())
    print(f"\nФАКТ INV-4 (литерально, без исключений): бэктиков={backticks} (предписан R1.4 — 1), "
          f"«5–10»={fivetoten} (предписан R2.6 заголовком — 1), «занятие NN» без ссылки={cyr_cells_lesson} "
          f"(предписано R1.5 — 1)")


# ---------------------------------------------------------------- INV-5 (лекция 17, README 17)
def test_inv_5_cells_0_to_72_json_equal_base():
    """INV-5: ячейки 0…72 ноутбука 17 на REV равны BASE (json.dumps)."""
    b = _nb(BASE, NB17)["cells"]
    r = _nb(REV, NB17)["cells"]
    assert len(b) == N_OLD17, f"BASE: ячеек {len(b)}, ожидалось {N_OLD17}"
    diff = [i for i in range(N_OLD17)
            if json.dumps(r[i], ensure_ascii=False) != json.dumps(b[i], ensure_ascii=False)]
    assert not diff, f"ячейки, отличающиеся от BASE: {diff}"


def test_inv_5_17_has_74_cells_last_is_b17c_infra_with_link_and_no_details():
    """INV-5: ячеек 17 ровно 74; последняя — markdown b17c-infra с ](playbook/process-infrastructure.md),
    без <details>."""
    cells = _nb(REV, NB17)["cells"]
    assert len(cells) == 74, f"ячеек: {len(cells)}"
    last = cells[-1]
    assert _cid(last) == INFRA and last["cell_type"] == "markdown", f"последняя: {_cid(last)}"
    src = _src(last)
    assert "](playbook/process-infrastructure.md)" in src, "нет ссылки на process-infrastructure.md"
    assert "<details" not in src, "в b17c-infra есть <details>"
    assert not any(ln.startswith("#") for ln in src.splitlines()), "в b17c-infra есть заголовок"
    print(f"\nФАКТ INV-5: id {INFRA} лежит в «{_id_location(last)}» ячейки; R3.1 пишет metadata.id; "
          f"у b17b-* в этом же ноутбуке id тоже верхнеуровневый (nbformat {_nb(REV, NB17)['nbformat_minor']})")


def test_inv_5_readme17_diff_only_line6_insertion_of_three_items():
    """INV-5: diff BASE..REV README 17 — ровно один ханк, строка 6; новая строка = старая с вставкой
    «, календарь тестов, автоматические отчёты и требования к платформе» после «шаблон дизайн-документа»."""
    heads, removed, added = _hunks(_git("diff", "-U0", BASE, REV, "--", README17))
    assert len(heads) == 1, f"ханков в диффе README 17: {len(heads)}: {heads}"
    assert re.match(r"@@ -6(,1)? \+6(,1)? @@", heads[0]), f"ханк не на строке 6: {heads[0]}"
    assert len(removed) == 1 and len(added) == 1, f"удалено {len(removed)}, добавлено {len(added)}"
    anchor, ins = "шаблон дизайн-документа", README17_INS
    old, new = removed[0], added[0]
    assert old.count(anchor) == 1 and new == old.replace(anchor, anchor + ins, 1), \
        f"строка 6 изменена не только вставкой:\nстар.: {old}\nнов.: {new}"
    assert "](playbook/" not in _need(REV, README17), "в README 17 есть ](playbook/"


# ---------------------------------------------------------------- INV-6 (быстрое: сборка рабочего дерева)
@pytest.fixture(scope="module")
def built_worktree_site():
    """build_site.py в рабочем дереве (код 0). Пишет site_build/ (игнорируется git); запускается один раз."""
    r = subprocess.run([sys.executable, "-I", str(ROOT / BUILD)], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", timeout=900)
    return {"code": r.returncode, "log": (r.stdout + r.stderr)[-2000:]}


def test_inv_6_build_site_exit_0(built_worktree_site):
    """INV-6: site/build_site.py отрабатывает с кодом 0."""
    assert built_worktree_site["code"] == 0, f"build_site: код {built_worktree_site['code']}\n" \
                                             f"{built_worktree_site['log']}"


def test_inv_6_playbook_page_and_nav_line_exist(built_worktree_site):
    """INV-6: site_build/docs/course-1/l17-playbook/process-infrastructure.md существует; есть строка nav."""
    assert built_worktree_site["code"] == 0
    site = ROOT / "site_build"
    page = site / "docs" / "course-1" / "l17-playbook" / "process-infrastructure.md"
    assert page.is_file(), f"нет страницы {page.relative_to(ROOT)}"
    lines = (site / "mkdocs.yml").read_text(encoding="utf-8").splitlines()
    nav = [ln for ln in lines if ln.rstrip().endswith("course-1/l17-playbook/process-infrastructure.md")]
    assert len(nav) == 1, f"строк nav для process-infrastructure: {len(nav)}"


# ---------------------------------------------------------------- INV-6 (быстрое: синтетические нарушения R4)
def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_inv_6_r4_b04_inv3_passes_on_repo_and_fails_on_template_without_non_inferiority(monkeypatch):
    """INV-6 (R4 test_B04::test_inv_3_05_no_pm3_and_template_non_inferiority): контроль — проходит;
    синтетика — шаблон design-doc-template.md без «non-inferiority» → AssertionError."""
    b04 = _load("t_b04_probe", "tests/test_B04.py")
    b04.test_inv_3_05_no_pm3_and_template_non_inferiority()  # контроль
    orig = Path.read_text
    tpl_name = "design-doc-template.md"

    def fake(self, *a, **k):
        text = orig(self, *a, **k)
        return text.replace("non-inferiority", "NI-REMOVED") if self.name == tpl_name else text

    monkeypatch.setattr(Path, "read_text", fake)
    with pytest.raises(AssertionError, match="non-inferiority"):
        b04.test_inv_3_05_no_pm3_and_template_non_inferiority()


def test_inv_6_r4_b17b_inv5_passes_on_site_and_fails_when_nav_one_less(built_worktree_site, tmp_path):
    """INV-6 (R4 test_B17b::test_inv_5_nav_playbook_lines): контроль на собранном mkdocs.yml — проходит;
    синтетика — строка nav «-playbook/» удалена (на 1 меньше) → AssertionError."""
    assert built_worktree_site["code"] == 0
    b17b = _load("t_b17b_probe", "tests/test_B17b.py")
    site = ROOT / "site_build"
    b17b.test_inv_5_nav_playbook_lines(site)  # контроль
    lines = (site / "mkdocs.yml").read_text(encoding="utf-8").splitlines(keepends=True)
    idx = [i for i, ln in enumerate(lines) if "-playbook/" in ln]
    assert idx, "в mkdocs.yml нет строк -playbook/"
    del lines[idx[0]]
    (tmp_path / "mkdocs.yml").write_text("".join(lines), encoding="utf-8")
    with pytest.raises(AssertionError, match="строк nav с -playbook/"):
        b17b.test_inv_5_nav_playbook_lines(tmp_path)


# ---------------------------------------------------------------- INV-6 (slow: REV в worktree, mkdocs, обход)
class _Html(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hrefs, self.ids = [], set()

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == "a" and d.get("href") is not None:
            self.hrefs.append(d["href"])
        for key in ("id", "name"):
            if d.get(key):
                self.ids.add(d[key])


SKIP_SCHEMES = ("http:", "https:", "mailto:", "data:", "javascript:")
SITE_PREFIX = "/Hypothesis-Testing-Course/"


def _crawl(site):
    """Обход *.html (кроме 404.html), как в tests/test_B30.py::_crawl. Возвращает ok и broken."""
    pages = {}
    for p in sorted(site.rglob("*.html")):
        rel = p.relative_to(site).as_posix()
        if rel != "404.html":
            h = _Html()
            h.feed(p.read_text(encoding="utf-8"))
            pages[rel] = h
    ok, broken = [], []
    for page in sorted(pages):
        for href in pages[page].hrefs:
            if href.startswith(SKIP_SCHEMES) or href.startswith("#"):
                continue
            path = unquote(href.partition("#")[0].split("?", 1)[0])
            if path.startswith("/"):
                if not path.startswith(SITE_PREFIX):
                    broken.append((page, href, "абсолютный путь без префикса"))
                    continue
                joined = posixpath.normpath(path[len(SITE_PREFIX):] or ".")
            else:
                joined = posixpath.normpath(posixpath.join(posixpath.dirname(page), path) if path
                                            else posixpath.dirname(page) or ".")
            if joined == ".." or joined.startswith("../"):
                broken.append((page, href, "выход за пределы сайта"))
                continue
            if (site / joined).is_file():
                tgt = joined
            elif (site / joined / "index.html").is_file():
                tgt = "index.html" if joined == "." else f"{joined}/index.html"
            else:
                broken.append((page, href, f"нет {joined} ни файлом, ни каталогом с index.html"))
                continue
            ok.append((page, href, joined))
    return {"pages": len(pages), "ok": ok, "broken": broken}


@pytest.fixture(scope="module")
def rev_site():
    """REV в git worktree во временной папке: build_site.py (код 0), mkdocs build из .venv-site, обход."""
    mk = ROOT / ".venv-site" / "bin" / "mkdocs"
    if not mk.is_file():
        pytest.fail(f"нет {mk}: mkdocs для проверки сайта не найден (создайте .venv-site по site/requirements.txt)")
    tmp = Path(tempfile.mkdtemp(prefix="b17c-"))
    wt = tmp / "rev"
    try:
        _git("worktree", "add", "--detach", str(wt), REV)
        r = subprocess.run([sys.executable, "-I", str(wt / BUILD)], cwd=wt, capture_output=True, text=True,
                           encoding="utf-8", timeout=900)
        assert r.returncode == 0, f"build_site REV: код {r.returncode}\n{(r.stdout + r.stderr)[-2000:]}"
        dest = tmp / "site_out"
        m = subprocess.run([str(mk), "build", "-f", str(wt / "site_build" / "mkdocs.yml"), "-d", str(dest)],
                           cwd=str(wt), capture_output=True, text=True, encoding="utf-8", timeout=900)
        log = (m.stdout or "") + (m.stderr or "")
        return {"code": m.returncode, "log": log, "crawl": _crawl(dest) if m.returncode == 0 else None,
                "dest": dest}
    finally:
        subprocess.run(["git", "worktree", "remove", "--force", str(wt)], cwd=ROOT, capture_output=True,
                       text=True, encoding="utf-8")
        shutil.rmtree(tmp, ignore_errors=True)


@pytest.mark.slow
def test_inv_6_slow_rev_mkdocs_build_exit_0(rev_site):
    """INV-6 (slow): mkdocs build на REV — код 0."""
    assert rev_site["code"] == 0, f"mkdocs build REV: код {rev_site['code']}\n{rev_site['log'][-3000:]}"


@pytest.mark.slow
def test_inv_6_slow_rev_zero_broken_internal_links(rev_site):
    """INV-6 (slow): обход HTML сайта REV — 0 битых внутренних href."""
    assert rev_site["crawl"] is not None
    broken = rev_site["crawl"]["broken"]
    assert not broken, f"битые ссылки ({len(broken)}):\n" + "\n".join(f"  {p} → {h} ({w})" for p, h, w in broken[:30])


@pytest.mark.slow
def test_inv_6_slow_l05_to_l17_and_l17_to_playbook_resolve(rev_site):
    """INV-6 (slow): со страницы course-1/l05/ href на папку 17 разрешается в course-1/l17;
    со страницы course-1/l17/ href на процесс разрешается в course-1/l17-playbook/process-infrastructure."""
    ok = rev_site["crawl"]["ok"]
    to17 = [(p, h, j) for p, h, j in ok if p == "course-1/l05/index.html" and j == "course-1/l17"]
    assert to17, "со страницы course-1/l05/index.html нет разрешённой ссылки на course-1/l17"
    to_pb = [(p, h, j) for p, h, j in ok if p == "course-1/l17/index.html"
             and j.startswith("course-1/l17-playbook/process-infrastructure")]
    assert to_pb, "со страницы course-1/l17/index.html нет разрешённой ссылки на process-infrastructure"


@pytest.mark.slow
def test_inv_6_slow_full_not_slow_suite_green_without_this_file():
    """INV-6 (slow): полный `pytest tests -m "not slow"` подпроцессом зелёный (без test_B17c.py — иначе рекурсия)."""
    r = subprocess.run([sys.executable, "-m", "pytest", "tests", "-q", "-m", "not slow",
                        "--ignore=tests/test_B17c.py", "-p", "no:cacheprovider"],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=1800)
    tail = (r.stdout + r.stderr)[-2000:]
    print(tail)
    assert r.returncode == 0, f"вложенный not-slow набор: код {r.returncode}\n{tail}"


# ---------------------------------------------------------------- INV-7 (границы)
ALLOWED = [NB05, README05, NB17, README17, PBF, "tests/test_B04.py", "tests/test_B17b.py",
           "tests/test_B17c.py", "tests/README.md", ADR, "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md",
           "specs/B17c.md", "reports/*B17c*.md"]


def test_inv_7_task_files_within_allowed_list():
    """INV-7: объединение файлов коммитов «B17c:» ⊆ разрешённый список спеки."""
    bad = [f for f in TASK_FILES if not any(fnmatch.fnmatchcase(f, pat) for pat in ALLOWED)]
    assert not bad, f"файлы задачи вне разрешённого списка: {sorted(bad)}"


def test_inv_7_forbidden_files_equal_base_and_not_in_task_files():
    """INV-7: PLAN.md, README курса, tests/hours_canon.py, build_site.py и четыре прежних файла плейбука —
    BASE == REV и не входят в файлы задачи."""
    for rel in [PLAN, README_C1, CANON, BUILD] + OLD_PB:
        assert rel not in TASK_FILES, f"{rel} изменён коммитами «B17c:»"
        assert _blob(BASE, rel) == _blob(REV, rel), f"{rel}: BASE ≠ REV"


def test_inv_7_adr_0015_addendum_describes_file_pointer_and_r4():
    """INV-7: ADR 0015 на REV содержит «Дополнение (B17c» с пунктами о новом файле, ячейке-указателе в 05
    и правках R4 (test_B04, test_B17b)."""
    adr = _need(REV, ADR)
    i = adr.find("Дополнение (B17c")
    assert i >= 0, "в ADR 0015 нет «Дополнение (B17c»"
    add = adr[i:]
    for s in ("process-infrastructure", "указател", "test_B04", "test_B17b"):
        assert s in add, f"в дополнении ADR нет «{s}»"
