"""Тесты B17b: runbook SRM и протокол «серого» результата в плейбуке 17, пять-шесть ячеек в конце лекции 17,
README 17 (один пункт целей), дополнение ADR 0015, правка R5 в tests/test_B17site.py, границы коммитов и сборка
сайта. INV-1…INV-6 из specs/B17b.md. Только быстрые тесты (без пометки slow); подпроцессные регрессии — в
`-m "not slow"` и последовательно.

Конвенции tests/README.md (регрессионные тесты задачи Bxx):
- объекты задачи — коммиты с темой, начинающейся с «B17b:»; BASE = родитель первого из них;
- REV = последний коммит «B17b:», меняющий файлы под «1. Дизайн и анализ экспериментов/»
  (env B17B_REV переопределяет; B17B_REV=403bf57^ — демонстрация падения на состоянии до задачи);
- файлы задачи = объединение файлов коммитов «B17b:» против их родителей;
- ноутбук парсится через json.loads(git show REV:path), без nbformat; исполнения ноутбука нет
  (новые ячейки — markdown); сети нет.

Детекторы и правило чисел — копии из tests/test_B04.py (INV-1), tests/test_B01.py (INV-1b), tests/test_B03.py
(INV-3) и правила B17a INV-4(г); источник каждого указан у констант.
"""
import fnmatch
import json
import os
import posixpath
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

import pytest

ROOT = Path(__file__).resolve().parents[1]
C1 = "1. Дизайн и анализ экспериментов"
C17 = f"{C1}/17. AB тесты в компаниях"
PB = f"{C17}/playbook"
SRM = f"{PB}/srm-runbook.md"
GRAY = f"{PB}/gray-result-protocol.md"
LECT = f"{C17}/lecture.ipynb"
README17 = f"{C17}/README.md"
README_C1 = f"{C1}/README.md"
ADR = "docs/decisions/0015-b17-experiment-process.md"
CANON = "tests/hours_canon.py"
PLAN = "PLAN.md"
BUILD = "site/build_site.py"
PREFIX = "https://github.com/Alberelloo/Hypothesis-Testing-Course/tree/main/"  # ADR 0002 D3
N_OLD = 70  # ячейки 0…69 — состояние до B17b (лекция 17 после B17a и b17-*)

TITLE_SRM = "# Runbook: что делать, если сработал SRM"
TITLE_GRAY = "# Протокол «серого» результата"
SRM_HEADS = ["Когда проверять", "Проверка", "Шаги расследования", "Можно ли анализировать тест",
             "Если тестов 5–10 в квартал"]
GRAY_HEADS = ["Что считать «серым» результатом", "Три случая", "Чего не делать", "Если тестов 5–10 в квартал"]
STEP_KEYS = ["Сама проверка", "Назначение", "Выполнение", "Обработка логов", "Анализ", "В любой момент"]
DEC_HEADER = ["Ситуация", "Решение"]
DEC_FIRST = ["Причина не найдена", "Причина в назначении или выполнении",
             "Причина в обработке логов или анализе", "Причина локализована в сегменте, заданном до теста"]
CASE_HEADER = ["Случай", "Что показывает интервал", "Решение", "Как сформулировать"]
CASE_HEADER_CELL = ["Случай", "Решение"]
CASES = ["Целиком внутри (−MDE, MDE)", "Пересекает −MDE или MDE", "Защитная метрика"]
SRM_SMALL_KEYS = ["Проверка вручную в каждом тесте", "Журнал назначений отдельно от событий",
                  "Перезапуск вместо спасения"]
GRAY_SMALL_KEYS = ["Серый результат — частый исход", "Решение по умолчанию записано заранее",
                   "Серые результаты — в каталог"]
CELL_IDS = ["b17b-intro", "b17b-srm", "b17b-gray"]
CELL_FIRST = {"b17b-intro": "## Когда тест пошёл не так: SRM и «серый» результат",
              "b17b-srm": "### Если сработал SRM", "b17b-gray": "### Если результат «серый»"}
R4_GOAL = ("- Расследовать SRM по шагам и решать, можно ли анализировать тест; принимать решение по «серому» "
           "результату по заранее записанному правилу.")
R5_FUNCS = {"test_inv_1_text_equals_source_except_links", "test_inv_1_nav_block_directly_after_lesson",
            "test_inv_2_links_cover_referenced_playbook_pages", "test_inv_2_count_equals_source_notebook",
            "test_inv_3_ipynb_and_index_links_not_lost"}
R5_DOC = "источники корпуса — рабочее дерево (B17b)"
ALLOWED_FILES = [LECT, README17, SRM, GRAY, ADR, "tests/test_B17site.py", "tests/test_B17b.py",
                 "tests/README.md", "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md", "specs/B17b.md",
                 "reports/*-B17b*.md"]
ALLOWED_LESSONS = {f"{i:02d}" for i in range(1, 18)} | {"П1", "П2", "П3", "П4"}

# Детекторы: R1 — tests/test_B04.py; RB — tests/test_B04.py (в тексте целиком, без пары с RA)
R1 = re.compile(r"(?i)значимо\s+не\s+(ухудш\w*|хуже|вырос\w*)")
RB = re.compile(r"(?i)(безопасн\w*|не\s+ухудшил\w*|вреда\s+нет|никакого\s+вреда|всё\s+выполнено)")
# старая нумерация — tests/test_B01.py INV-1b
OLD = r"(?:1\.0[1-8]|2\.0[1-9]|2\.1[01]|3\.0[12])"
OLD_RE = re.compile(r"(?<![\d.,])" + OLD + r"(?![\d%])")
# ссылки вперёд — tests/test_B03.py INV-3: порядок — таблица «Порядок» (M1…M7)
MARKER = "позже в курсе"
ORDER_FLAT = ["01", "02", "П1", "04", "08", "06", "07", "П2", "05", "03", "09", "10", "П4",
              "11", "12", "П3", "13", "14", "15", "16", "17", "П7"]
POS = {n: i for i, n in enumerate(ORDER_FLAT)}
LINK_A = re.compile(r"(?i)(лекци|заняти|практик|семинар)\w*\s+\[?(\d\d|П\d)(?!\d)")
BARE_SEM = re.compile(r"(?<![\w/.%-])(П\d)(?!\d)")

D3_RE = re.compile(r"\]\((https://github\.com/Alberelloo/Hypothesis-Testing-Course/tree/main/[^)\s]+)\)")
REL_RE = re.compile(r"\]\(((?!https?://)[^)\s]+)\)")
FOLDER_NUM_RE = re.compile(r"(\d\d|П\d)\. ")
SEP_RE = re.compile(r"\|[\s:\-|]+\|")
STEP_RE = re.compile(r"(?m)^\d+\. \*\*")


# ---------------------------------------------------------------- git
def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", check=True).stdout


def _exists(rev, rel):
    return subprocess.run(["git", "cat-file", "-e", f"{rev}:{rel}"], cwd=ROOT,
                          capture_output=True).returncode == 0


def _blob(rev, rel):
    """Текст файла на ревизии или None, если его там нет."""
    return _git("show", f"{rev}:{rel}") if _exists(rev, rel) else None


def _need(rev, rel):
    text = _blob(rev, rel)
    assert text is not None, f"файла {rel} нет на ревизии {rev}"
    return text


def _files_of(commit):
    return set(_git("show", "--name-only", "--format=", commit).splitlines())


def _task_commits():
    rows = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H\t%s").splitlines()]
    return [h for h, s in rows if s.startswith("B17b:")]


COMMITS = _task_commits()
assert COMMITS, "нет коммитов с темой «B17b:»"
C1_COMMITS = [h for h in COMMITS if any(f.startswith(C1 + "/") for f in _files_of(h))]
assert C1_COMMITS, "нет коммитов «B17b:», меняющих файлы курса"
BASE = f"{COMMITS[0]}^"
REV = os.environ.get("B17B_REV", C1_COMMITS[-1])
TASK_FILES = set().union(*(_files_of(h) for h in COMMITS))


# ---------------------------------------------------------------- разбор текста
def _j(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _csrc(cell):
    return _j(cell.get("source", ""))


def _nb(rev):
    return json.loads(_need(rev, LECT))


def _dump(obj):
    return json.dumps(obj, ensure_ascii=False, indent=1)


def _heads(text):
    return [m.group(1) for m in re.finditer(r"(?m)^## (.+?)\s*$", text)]


def _section(text, title):
    """Тело раздела «## title» (до следующего «## »); ровно одно вхождение заголовка."""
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


def _steps(section):
    """Пункты нумерованного списка «N. **ключ**» раздела: [(ключ, полный текст пункта)]."""
    parts = re.split(r"(?m)^(?=\d+\. \*\*)", section)
    out = []
    for p in parts:
        m = re.match(r"\d+\. \*\*([^*]+)\*\*", p)
        if m:
            out.append((m.group(1), p))
    return out


def _d3_path(url):
    return unquote(url[len(PREFIX):])


def _folder_num(path):
    """Номер занятия по имени папки «1. Дизайн…/NN. Имя» или «1. Дизайн…/ПN. Имя»."""
    parts = path.split("/")
    m = FOLDER_NUM_RE.match(parts[1] + " ") if len(parts) > 1 else None
    return m.group(1) if m else None


def _d3_nums(text):
    return {_folder_num(_d3_path(u)) for u in D3_RE.findall(text)}


def _new_texts(rev=REV):
    """Новые тексты задачи: оба файла плейбука, markdown-ячейки ≥ 70 и добавленные строки README 17."""
    out = {SRM: _need(rev, SRM), GRAY: _need(rev, GRAY)}
    for i, c in enumerate(_nb(rev)["cells"]):
        if i >= N_OLD and c.get("cell_type") == "markdown":
            out[f"{LECT}#{i}"] = _csrc(c)
    diff = _git("diff", "-U0", BASE, rev, "--", README17)
    out[f"{README17}+"] = "\n".join(ln[1:] for ln in diff.splitlines()
                                   if ln.startswith("+") and not ln.startswith("+++"))
    return out


def _base_dir(key):
    return PB if key in (SRM, GRAY) else C17


def _lesson_refs(text):
    """(номер, конец совпадения): «занятие NN», markdown-ссылка на папку Курса I, голый «ПN»."""
    out = [(m.group(2), m.end()) for m in LINK_A.finditer(text)]
    out += [(_folder_num(_d3_path(m.group(1))), m.end()) for m in D3_RE.finditer(text)]
    out += [(m.group(1), m.end()) for m in BARE_SEM.finditer(text)]
    return [(n, e) for n, e in out if n]


def _forward_violations(text):
    """Ссылки вперёд (после «17») без маркера «позже в курсе» в 40 символах после ссылки (test_B03 INV-3)."""
    bad = []
    for n, end in _lesson_refs(text):
        if n in POS and POS[n] > POS["17"] and MARKER not in text[end:end + 40]:
            bad.append(n)
    return bad


def _numeric_residue(text):
    """Цифры, оставшиеся после правила чисел (B17a INV-4(г)); порядок удаления: «5–10» первой."""
    t = re.sub(r"\]\([^)]*\)", "]", text)          # цели ссылок
    t = t.replace("5–10", " ")                      # до номеров: иначе «10» уйдёт, «5» останется
    t = re.sub(r"≈\s*20 мин", " ", t)
    t = t.replace("1.5 ч", " ")
    t = re.sub(r"\b(0[1-9]|1[0-7])\b", " ", t)      # номера занятий
    t = re.sub(r"П[1-7]\b", " ", t)
    t = re.sub(r"A/B|A/A", " ", t)
    t = re.sub(r"E[1-6]\b", " ", t)
    t = re.sub(r"(?m)^\s*\d+\.\s", " ", t)          # маркеры нумерованного списка
    return re.findall(r"\d+", t)


def _paragraphs(text):
    return re.split(r"\n\s*\n", text)


def _hunks(diff):
    """Удалённые и добавленные строки -U0 диффа: [(номер строки в своей версии, текст)]."""
    old_no = new_no = 0
    removed, added = [], []
    for ln in diff.splitlines():
        m = re.match(r"@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@", ln)
        if m:
            old_no, new_no = int(m.group(1)), int(m.group(2))
            continue
        if ln.startswith("---") or ln.startswith("+++"):
            continue
        if ln.startswith("-"):
            removed.append((old_no, ln[1:]))
            old_no += 1
        elif ln.startswith("+"):
            added.append((new_no, ln[1:]))
            new_no += 1
    return removed, added


def _enclosing_def(text, lineno):
    """Имя функции верхнего уровня, в теле которой стоит строка lineno (1-based); None — вне функций."""
    name = None
    for i, ln in enumerate(text.splitlines(), 1):
        if i > lineno:
            break
        m = re.match(r"def (\w+)\(", ln)
        if m:
            name = m.group(1)
    return name


# ---------------------------------------------------------------- INV-1
def test_inv_1_srm_runbook_structure():
    """INV-1: srm-runbook.md — первая строка по R1; разделы `## ` ровно 5 по порядку R1."""
    text = _need(REV, SRM)
    assert text.splitlines()[0] == TITLE_SRM, f"первая строка: {text.splitlines()[0]!r}"
    assert _heads(text) == SRM_HEADS, f"разделы ## : {_heads(text)}"


def test_inv_1_srm_steps_six_keys_in_order_with_d3():
    """INV-1: в «Шаги расследования» ровно 6 строк `^\\d+\\. \\*\\*`; ключи — R1 п. 3 по порядку;
    в каждом пункте ≥ 1 D3-ссылка."""
    section = _section(_need(REV, SRM), "Шаги расследования")
    assert len(STEP_RE.findall(section)) == 6, f"строк вида «N. **»: {len(STEP_RE.findall(section))}"
    items = _steps(section)
    assert [k for k, _ in items] == STEP_KEYS, f"ключи: {[k for k, _ in items]}"
    no_link = [k for k, p in items if not D3_RE.search(p)]
    assert not no_link, f"пункты без D3-ссылки: {no_link}"


def test_inv_1_srm_decision_table():
    """INV-1: таблица после «Можно ли анализировать тест» — шапка «Ситуация | Решение» дословно,
    4 строки, первый столбец — R1 п. 4 по порядку."""
    tabs = _tables(_section(_need(REV, SRM), "Можно ли анализировать тест"))
    assert tabs, "в разделе «Можно ли анализировать тест» нет таблицы"
    hdr, rows = tabs[0]
    assert hdr == DEC_HEADER, f"шапка: {hdr}"
    assert len(rows) == 4, f"строк таблицы: {len(rows)}"
    assert [r[0] for r in rows] == DEC_FIRST, f"первый столбец: {[r[0] for r in rows]}"


def test_inv_1_srm_small_team_keys():
    """INV-1: в разделе 5–10 ≥ 3 пунктов «- » и все 3 ключа вида `- **ключ**` (R1 п. 5)."""
    body = _section(_need(REV, SRM), "Если тестов 5–10 в квартал")
    bullets = [ln for ln in body.splitlines() if ln.startswith("- ")]
    assert len(bullets) >= 3, f"пунктов «- » в 5–10: {len(bullets)}"
    for k in SRM_SMALL_KEYS:
        assert re.search(rf"(?m)^- \*\*{re.escape(k)}\*\*", body), f"нет пункта с ключом **{k}**"


def test_inv_1_gray_protocol_structure():
    """INV-1: gray-result-protocol.md — первая строка по R2; разделы ровно 4 по порядку; таблица
    «Три случаи» — шапка дословно, 3 строки, первый столбец по порядку."""
    text = _need(REV, GRAY)
    assert text.splitlines()[0] == TITLE_GRAY, f"первая строка: {text.splitlines()[0]!r}"
    assert _heads(text) == GRAY_HEADS, f"разделы ## : {_heads(text)}"
    tabs = _tables(_section(text, "Три случая"))
    assert tabs, "в разделе «Три случая» нет таблицы"
    hdr, rows = tabs[0]
    assert hdr == CASE_HEADER, f"шапка: {hdr}"
    assert len(rows) == 3, f"строк таблицы: {len(rows)}"
    assert [r[0] for r in rows] == CASES, f"первый столбец: {[r[0] for r in rows]}"


def test_inv_1_gray_not_do_list_with_d3():
    """INV-1: в «Чего не делать» ≥ 4 строк `^- `, в каждой D3-ссылка."""
    lines = [ln for ln in _section(_need(REV, GRAY), "Чего не делать").splitlines() if ln.startswith("- ")]
    assert len(lines) >= 4, f"пунктов «- »: {len(lines)}"
    no_link = [ln[:60] for ln in lines if not D3_RE.search(ln)]
    assert not no_link, f"пункты без D3-ссылки: {no_link}"


def test_inv_1_gray_small_team_keys():
    """INV-1: в разделе 5–10 протокола ≥ 3 пунктов «- » и все 3 ключа вида `- **ключ**` (R2 п. 4)."""
    body = _section(_need(REV, GRAY), "Если тестов 5–10 в квартал")
    bullets = [ln for ln in body.splitlines() if ln.startswith("- ")]
    assert len(bullets) >= 3, f"пунктов «- » в 5–10: {len(bullets)}"
    for k in GRAY_SMALL_KEYS:
        assert re.search(rf"(?m)^- \*\*{re.escape(k)}\*\*", body), f"нет пункта с ключом **{k}**"


# ---------------------------------------------------------------- INV-2
def test_inv_2_d3_links_exist_and_lesson_numbers_allowed():
    """INV-2: все D3-ссылки новых текстов после unquote — существующие папки REV, номера ⊆ {01…17, П1…П4}."""
    bad = []
    for key, text in _new_texts().items():
        for url in D3_RE.findall(text):
            p = _d3_path(url)
            num = _folder_num(p)
            if not p.startswith(C1 + "/") or not _exists(REV, p) or num not in ALLOWED_LESSONS:
                bad.append((key, p, num))
    assert not bad, f"ссылки D3 вне правил: {bad}"


def test_inv_2_relative_links_resolve_in_rev():
    """INV-2 (дополнительно): относительные ссылки новых текстов существуют относительно своей папки."""
    bad, seen = [], 0
    for key, text in _new_texts().items():
        if key.endswith("+"):
            continue
        for rel in REL_RE.findall(text):
            seen += 1
            p = posixpath.normpath(posixpath.join(_base_dir(key), rel))
            if not _exists(REV, p):
                bad.append((key, rel, p))
    assert seen > 0, "относительных ссылок в новых текстах нет"
    assert not bad, f"несуществующие относительные ссылки: {bad}"


def test_inv_2_srm_when_to_check_refs_and_microsoft():
    """INV-2: «Когда проверять» содержит D3-ссылки на 02, П2 и 17 и подстроку «Microsoft»."""
    body = _section(_need(REV, SRM), "Когда проверять")
    nums = _d3_nums(body)
    assert {"02", "П2", "17"} <= nums, f"D3-номера в «Когда проверять»: {sorted(nums)}"
    assert "Microsoft" in body, "в «Когда проверять» нет «Microsoft»"


def test_inv_2_srm_check_terms():
    """INV-2: «Проверка» содержит «χ²», «единиц», «рандомизац»."""
    body = _section(_need(REV, SRM), "Проверка")
    for term in ["χ²", "единиц", "рандомизац"]:
        assert term in body, f"в «Проверка» нет «{term}»"


def test_inv_2_srm_step_content():
    """INV-2: пункт «Назначение» содержит «сыр»; пункт «Обработка логов» содержит «до и после»."""
    items = dict(_steps(_section(_need(REV, SRM), "Шаги расследования")))
    assert "сыр" in items["Назначение"], "в пункте «Назначение» нет «сыр»"
    assert "до и после" in items["Обработка логов"], "в пункте «Обработка логов» нет «до и после»"


def test_inv_2_srm_table_not_found_row():
    """INV-2: строка «Причина не найдена» — решение содержит «не» и «счит» (casefold)."""
    hdr, rows = _tables(_section(_need(REV, SRM), "Можно ли анализировать тест"))[0]
    row = [r for r in rows if r[0] == "Причина не найдена"]
    assert len(row) == 1, f"строк «Причина не найдена»: {len(row)}"
    sol = row[0][1].casefold()
    assert "не" in sol and "счит" in sol, f"решение: {row[0][1]!r}"


def test_inv_2_gray_defence_and_mde_rows():
    """INV-2: строка «Защитная метрика» содержит «δ» и D3-ссылку на 04; строки 1–2 таблицы содержат «MDE»."""
    _, rows = _tables(_section(_need(REV, GRAY), "Три случая"))[0]
    by = {r[0]: " | ".join(r) for r in rows}
    assert "δ" in by["Защитная метрика"], "в строке «Защитная метрика» нет «δ»"
    assert "04" in _d3_nums(by["Защитная метрика"]), "в строке «Защитная метрика» нет D3-ссылки на 04"
    for c in CASES[:2]:
        assert "MDE" in by[c], f"в строке «{c}» нет «MDE»"


def test_inv_2_gray_links_to_srm_runbook():
    """INV-2: в «Что считать «серым» результатом» есть ссылка `](srm-runbook.md`."""
    assert "](srm-runbook.md" in _section(_need(REV, GRAY), "Что считать «серым» результатом"), \
        "нет ссылки ](srm-runbook.md"


# ---------------------------------------------------------------- INV-3
def test_inv_3_cells_0_69_and_metadata_equal_base():
    """INV-3: на REV ячейки 0…69 побайтно (json indent=1, ensure_ascii=False) и метаданные равны BASE."""
    base, rev = _nb(BASE), _nb(REV)
    assert len(base["cells"]) == N_OLD, f"на BASE ячеек {len(base['cells'])}, ожидалось {N_OLD}"
    assert _dump(rev["cells"][:N_OLD]) == _dump(base["cells"]), "ячейки 0…69 изменены относительно BASE"
    assert rev.get("metadata") == base.get("metadata"), "метаданные ноутбука изменены"


@pytest.mark.parametrize("commit", COMMITS, ids=[c[:7] for c in COMMITS])
def test_inv_3_cells_0_69_equal_parent_per_commit(commit):
    """INV-3: на каждом коммите «B17b:» ячейки 0…69 равны родителю."""
    parent, own = _need(f"{commit}^", LECT), _need(commit, LECT)
    assert _dump(json.loads(own)["cells"][:N_OLD]) == _dump(json.loads(parent)["cells"][:N_OLD]), \
        f"коммит {commit[:7]}: ячейки 0…69 отличаются от родителя"


def test_inv_3_new_cells_count_types_ids():
    """INV-3: ячеек ≥ 70 ровно 3, все markdown, id = [b17b-intro, b17b-srm, b17b-gray]; первые строки по R3."""
    cells = _nb(REV)["cells"][N_OLD:]
    assert len(cells) == 3, f"новых ячеек: {len(cells)}"
    assert all(c.get("cell_type") == "markdown" for c in cells), "среди новых ячеек есть не markdown"
    assert [c.get("id") for c in cells] == CELL_IDS, f"id: {[c.get('id') for c in cells]}"
    for c in cells:
        src = _csrc(c)
        first = CELL_FIRST[c["id"]]
        assert src.startswith(first), f"{c['id']}: начало {src[:60]!r}, ожидалось {first!r}"


def test_inv_3_srm_cell_steps_and_small_team():
    """INV-3: в b17b-srm 6 строк `^\\d+\\. \\*\\*` с ключами R1 п. 3 по порядку; одно предложение «нельзя анализировать»
    (причина не найдена / в назначении или выполнении); строка «5–10»."""
    src = _csrc(_nb(REV)["cells"][N_OLD + 1])
    assert len(STEP_RE.findall(src)) == 6, f"строк вида «N. **»: {len(STEP_RE.findall(src))}"
    assert [k for k, _ in _steps(src)] == STEP_KEYS, f"ключи: {[k for k, _ in _steps(src)]}"
    assert "не найдена" in src and "назначении или выполнении" in src, "нет предложения «когда нельзя анализировать»"
    assert "5–10" in src, "в b17b-srm нет строки 5–10"


def test_inv_3_gray_cell_table_and_small_team():
    """INV-3: в b17b-gray таблица «Случай | Решение», первый столбец — R2 п. 2 по порядку; строка «5–10»."""
    src = _csrc(_nb(REV)["cells"][N_OLD + 2])
    tabs = _tables(src)
    assert tabs, "в b17b-gray нет таблицы"
    hdr, rows = tabs[0]
    assert hdr == CASE_HEADER_CELL, f"шапка: {hdr}"
    assert [r[0] for r in rows] == CASES, f"первый столбец: {[r[0] for r in rows]}"
    assert "5–10" in src, "в b17b-gray нет строки 5–10"


def test_inv_3_new_cells_links_and_forbidden():
    """INV-3: b17b-intro — ссылки на оба файла плейбука; b17b-srm — на srm-runbook.md; b17b-gray — на
    gray-result-protocol.md; в новых ячейках нет «### Дизайн-документ», «<details», «в разы», «П5», «П6», «П7»."""
    cells = _nb(REV)["cells"][N_OLD:]
    by_id = {c["id"]: _csrc(c) for c in cells}
    assert "](playbook/srm-runbook.md)" in by_id["b17b-intro"], "в b17b-intro нет ссылки на srm-runbook"
    assert "](playbook/gray-result-protocol.md)" in by_id["b17b-intro"], "в b17b-intro нет ссылки на gray"
    assert "](playbook/srm-runbook.md)" in by_id["b17b-srm"], "в b17b-srm нет ссылки на srm-runbook"
    assert "](playbook/gray-result-protocol.md)" in by_id["b17b-gray"], "в b17b-gray нет ссылки на gray"
    joined = "\n".join(by_id.values())
    for bad in ["### Дизайн-документ", "<details", "в разы", "П5", "П6", "П7"]:
        assert bad not in joined, f"в новых ячейках запрещённая подстрока «{bad}»"


def test_inv_3_b07c_green_on_head():
    """INV-3: tests/test_B07c.py зелёный на HEAD (подпроцесс, тот же интерпретатор)."""
    r = subprocess.run([sys.executable, "-m", "pytest", "tests/test_B07c.py", "-q", "-p", "no:cacheprovider"],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    tail = (r.stdout + r.stderr)[-1500:]
    print(tail)
    assert r.returncode == 0, f"test_B07c.py: код {r.returncode}\n{tail}"


# ---------------------------------------------------------------- INV-4
def test_inv_4a_no_guardrail_detectors():
    """INV-4(а): R1 (test_B04) — 0 в новых текстах; RB (безопасн…, не ухудшил…, вреда нет, …) — 0 во всём тексте."""
    hits = []
    for key, text in _new_texts().items():
        for m in R1.finditer(text):
            hits.append((key, "R1", m.group(0)))
        for m in RB.finditer(text):
            hits.append((key, "RB", m.group(0)))
    assert not hits, f"срабатывания детекторов B04: {hits}"


def test_inv_4b_no_old_numbering():
    """INV-4(б): детектор старой нумерации test_B01 INV-1b — 0 в новых текстах."""
    hits = [(k, m.group(0)) for k, t in _new_texts().items() for m in OLD_RE.finditer(t)]
    assert not hits, f"старая нумерация: {hits}"


def test_inv_4c_no_forward_refs_without_marker():
    """INV-4(в): ссылки вперёд из новых текстов (после «17») — только с маркером «позже в курсе» (test_B03 INV-3)."""
    bad = {k: v for k, t in _new_texts().items() if (v := _forward_violations(t))}
    assert not bad, f"ссылки вперёд без маркера: {bad}"


def test_inv_4d_number_rule_leaves_no_digits():
    """INV-4(г): после правила чисел в новых текстах не остаётся цифр (χ² — не цифра для \\d)."""
    left = {k: _numeric_residue(t) for k, t in _new_texts().items() if _numeric_residue(t)}
    assert not left, f"цифры вне правила: {left}"


def test_inv_4e_forbidden_substrings():
    """INV-4(д): подстрок 0.001, 0.0005, «p <», «p<», «B22», «95%» нет в новых текстах."""
    subs = ["0.001", "0.0005", "p <", "p<", "B22", "95%"]
    hits = [(k, s) for k, t in _new_texts().items() for s in subs if s in t]
    assert not hits, f"запрещённые подстроки: {hits}"


def test_inv_4_detectors_self_check():
    """INV-4 самопроверка: (г) ловит «порог 0.001»; (а) ловит «вреда нет» (RB); (в) ловит «П7» без маркера
    и молчит с маркером; R1 ловит «значимо не ухудшилась»."""
    assert _numeric_residue("порог 0.001"), "правило чисел не ловит «порог 0.001»"
    assert RB.search("Вреда нет"), "RB не ловит «вреда нет»"
    assert R1.search("эффект значимо не ухудшился"), "R1 не ловит «значимо не ухудшился»"
    assert set(_forward_violations("см. занятие П7 ниже")) == {"П7"}, "не ловит ссылку вперёд без маркера"
    assert _forward_violations("см. занятие П7 (позже в курсе)") == [], "маркер не распознан"


# ---------------------------------------------------------------- INV-5
@pytest.fixture(scope="module")
def site_build():
    """python site/build_site.py в рабочем дереве — один раз на модуль (сборка sequential)."""
    r = subprocess.run([sys.executable, BUILD], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    tail = (r.stdout + r.stderr)[-1500:]
    assert r.returncode == 0, f"build_site.py: код {r.returncode}\n{tail}"
    return ROOT / "site_build"


def test_inv_5_build_exit_zero_and_pages_exist(site_build):
    """INV-5: build_site.py — код 0 (фикстура); страницы плейбука srm-runbook и gray-result-protocol на месте."""
    for name in ["srm-runbook.md", "gray-result-protocol.md"]:
        p = site_build / "docs" / "course-1" / "l17-playbook" / name
        assert p.is_file(), f"нет страницы {p.relative_to(ROOT)}"


def test_inv_5_nav_playbook_lines(site_build):
    """INV-5: строки nav с «-playbook/» в mkdocs.yml — по числу файлов */playbook/*.md обоих курсов (≥ 4; правка
    B17c: было ровно 4); строки srm-runbook и gray-result-protocol на месте."""
    lines = (site_build / "mkdocs.yml").read_text(encoding="utf-8").splitlines()
    pb = [ln for ln in lines if "-playbook/" in ln]
    n_files = len(list(ROOT.glob("[12].*/*/playbook/*.md")))
    assert n_files >= 4, f"файлов */playbook/*.md: {n_files}"
    assert len(pb) == n_files, f"строк nav с -playbook/: {len(pb)}, файлов playbook: {n_files}: {pb}"
    for name in ["srm-runbook.md", "gray-result-protocol.md"]:
        assert any(ln.rstrip().endswith(f"l17-playbook/{name}") for ln in pb), f"нет строки nav для {name}"


@pytest.mark.parametrize("suite,extra", [
    ("tests/test_B17site.py", ["-m", "not slow"]),
    ("tests/test_B30.py", ["-m", "not slow"]),
    ("tests/test_B17a.py", []),
    ("tests/test_B01.py", []),
    ("tests/test_B04.py", []),
    ("tests/test_B03.py", []),
], ids=["B17site", "B30", "B17a", "B01", "B04", "B03"])
def test_inv_5_regression_suites_green(suite, extra, site_build):
    """INV-5: test_B17site (not slow), test_B30 (not slow), test_B17a, test_B01, test_B04, test_B03 — зелёные
    подпроцессом, последовательно (фикстура сборки уже выполнена)."""
    r = subprocess.run([sys.executable, "-m", "pytest", suite, "-q", *extra, "-p", "no:cacheprovider"],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    tail = (r.stdout + r.stderr)[-1500:]
    print(tail)
    assert r.returncode == 0, f"{suite}: код {r.returncode}\n{tail}"


def test_inv_5_test_b17site_diff_only_read_swaps():
    """INV-5: diff BASE..REV tests/test_B17site.py — изменения только замены `_rev_text(…)` → `_read(ROOT / …)`
    в пяти функциях R5 и строка docstring; строк с assert в диффе нет."""
    diff = _git("diff", "-U0", BASE, REV, "--", "tests/test_B17site.py")
    removed, added = _hunks(diff)
    assert removed, "в диффе нет удалённых строк (правки R5 не найдены)"
    assert not [t for _, t in removed + added if "assert" in t], "в диффе есть строки с assert"
    base_src, rev_src = _need(BASE, "tests/test_B17site.py"), _need(REV, "tests/test_B17site.py")
    added_texts = [t for _, t in added]
    funcs = set()
    for n, t in removed:
        assert "_rev_text(" in t, f"удалена строка без _rev_text: {t!r}"
        exp = t.replace("_rev_text(", "_read(ROOT / ")
        assert exp in added_texts, f"нет замены для {t!r}: ожидалось {exp!r}"
        funcs.add(_enclosing_def(base_src, n))
    assert funcs == R5_FUNCS, f"функции с правками: {sorted(f or '—' for f in funcs)}"
    for n, t in added:
        if R5_DOC in t:
            continue
        fn = _enclosing_def(rev_src, n)
        assert fn in R5_FUNCS and "_read(ROOT / " in t, f"непредусмотренное добавление в строке {n}: {t!r}"


# ---------------------------------------------------------------- INV-6
def test_inv_6_task_files_within_allowed_list():
    """INV-6: файлы коммитов «B17b:» — только из списка «Можно менять» спеки."""
    bad = sorted(f for f in TASK_FILES if not any(fnmatch.fnmatch(f, p) for p in ALLOWED_FILES))
    print(f"[info] коммиты B17b: {[c[:7] for c in COMMITS]}; файлы: {sorted(TASK_FILES)}")
    assert not bad, f"файлы вне разрешённого набора: {bad}"


def test_inv_6_playbook_only_new_files():
    """INV-6: существующие файлы PB/*.md не изменены: в PB между BASE и REV только добавления
    srm-runbook.md и gray-result-protocol.md."""
    out = _git("diff", "--name-status", BASE, REV, "--", PB + "/")
    rows = [ln.split("\t") for ln in out.splitlines()]
    assert sorted(rows) == sorted([["A", SRM], ["A", GRAY]]), f"изменения в PB: {rows}"


@pytest.mark.parametrize("path", [CANON, PLAN, README_C1, BUILD],
                         ids=["hours_canon", "PLAN", "README_C1", "build_site"])
def test_inv_6_canon_course_docs_and_build_untouched(path):
    """INV-6: tests/hours_canon.py, PLAN.md, README курса и site/build_site.py не меняются между BASE и REV."""
    r = subprocess.run(["git", "diff", "--quiet", BASE, REV, "--", path], cwd=ROOT)
    assert r.returncode == 0, f"{path} изменён между BASE и REV"


def test_inv_6_readme17_one_goal_line_and_passport():
    """INV-6: README 17 — строка «> **Курс:**» равна BASE; в «Цели занятия» ровно +1 строка (текст R4);
    «](playbook/» — 0; других изменений в файле нет (numstat 1/0)."""
    def passport(rev):
        lines = [ln for ln in _need(rev, README17).splitlines() if ln.startswith("> **Курс:**")]
        assert len(lines) == 1, f"строк паспорта на {rev[:7]}: {len(lines)}"
        return lines[0]
    assert passport(REV) == passport(BASE), "строка паспорта изменена"
    numstat = _git("diff", "--numstat", BASE, REV, "--", README17).split()
    assert numstat[:2] == ["1", "0"], f"numstat README 17: {numstat[:2]}"
    base_goals = _section(_need(BASE, README17), "Цели занятия").splitlines()
    rev_goals = _section(_need(REV, README17), "Цели занятия").splitlines()
    assert len(rev_goals) == len(base_goals) + 1 and R4_GOAL in rev_goals, \
        "в «Цели занятия» не ровно +1 строка R4"
    i = rev_goals.index(R4_GOAL)
    assert rev_goals[:i] + rev_goals[i + 1:] == base_goals, "в «Цели занятия» изменены другие строки"
    assert "](playbook/" not in _need(REV, README17), "в README 17 есть ссылки ](playbook/"


def test_inv_6_adr_terms():
    """INV-6: ADR 0015 на REV содержит «B17b», «srm-runbook», «gray-result-protocol», «B22»."""
    text = _need(REV, ADR)
    missing = [t for t in ["B17b", "srm-runbook", "gray-result-protocol", "B22"] if t not in text]
    assert not missing, f"в ADR нет: {missing}"
