"""Тесты B17a: плейбук процесса эксперимента в папке 17 (жизненный цикл, роли, шаблон дизайн-документа,
вариант 5–10 тестов), раздел в конце лекции 17, README 17, границы коммита и сборка сайта.
INV-1…INV-6 из specs/B17a.md.

Конвенции tests/README.md (регрессионные тесты задачи Bxx):
- объекты задачи — коммиты с темой, начинающейся с «B17a:»; BASE = родитель первого из них;
- REV = последний коммит «B17a:», меняющий файлы под «1. Дизайн и анализ экспериментов/»
  (env B17A_REV переопределяет; B17A_REV=920b25d^ — демонстрация падения на состоянии до задачи);
- файлы задачи = объединение файлов коммитов «B17a:» против их родителей;
- ноутбук парсится через json.loads(git show REV:path), без nbformat; исполнения ноутбуков нет
  (новые ячейки — markdown); сети нет.

Отличия от спеки, зафиксированные кодером (reports/coder-B17a.md, ADR 0015 D1):
- ссылки на файлы плейбука из 17 и между файлами — относительные (`playbook/…`, имя файла); поэтому
  «ссылки на оба файла плейбука» ищутся по имени файла, а проверка существования — относительно папки;
- в правиле чисел (INV-4 г) строка «5–10» удаляется первой.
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
LIFE = f"{PB}/lifecycle-and-roles.md"
TPL = f"{PB}/design-doc-template.md"
LECT = f"{C17}/lecture.ipynb"
README17 = f"{C17}/README.md"
README_C1 = f"{C1}/README.md"
ADR = "docs/decisions/0015-b17-experiment-process.md"
CANON = "tests/hours_canon.py"
PLAN = "PLAN.md"
PREFIX = "https://github.com/Alberelloo/Hypothesis-Testing-Course/tree/main/"  # ADR 0002 D3
N_OLD = 66  # ячейки 0…65 — состояние до B17a (62 до B07c + 4 ячейки ревью)

STAGES = ["Гипотеза", "Приоритизация", "Дизайн", "Ревью дизайна",
          "Запуск и мониторинг", "Анализ", "Решение", "Каталог"]
STAGE_LESSONS = {  # таблица R1 спеки: множество номеров занятий в «Где в курсе»
    "Гипотеза": {"03"}, "Приоритизация": {"06", "07"}, "Дизайн": {"02", "05", "06"},
    "Ревью дизайна": {"17"}, "Запуск и мониторинг": {"02", "09", "10", "17"},
    "Анализ": {"П1", "04", "05"}, "Решение": {"04", "06"}, "Каталог": {"16"},
}
LIFE_HEADER = ["Этап", "Вход", "Артефакт", "Выход (критерий перехода)", "Типичная ошибка", "Где в курсе"]
LIFE_SECTIONS = ["Жизненный цикл гипотезы", "Роли", "Если тестов 5–10 в квартал"]
ROLES = ["Владелец решения", "Автор гипотезы", "Аналитик эксперимента", "Ревьюер дизайна",
         "Инженер платформы"]
ROLE_HEADER = ["Роль", "Отвечает за", "Решает", "Не делает"]
KEYS = ["Роли совмещаются", "Ревью всё равно нужно", "Каждый тест дорог", "Без платформы",
        "Каталог с первого теста"]
TPL_SECTIONS = ["Паспорт эксперимента", "Гипотеза", "Метрики", "Рандомизация",
                "Размер выборки и длительность", "Проверки качества данных", "Анализ", "Решение",
                "После теста", "Короткая версия (5–10 тестов в квартал)", "Чек-лист ревьюера"]
FIRST9 = TPL_SECTIONS[:9]
OUTCOMES = ["значимо в плюс", "значимо в минус", "интервал содержит ноль"]
REVIEW_LESSONS = {"П1", "04", "05", "07", "09", "17"}
PROCESS_HEAD = "## Процесс эксперимента: от гипотезы до решения"
NEW_CELL_HEADS = {"### Роли": 1, "### Если тестов 5–10 в квартал": 1, "### Задание после занятия": 1}
ALLOWED_FILES = [LECT, README17, LIFE, TPL, ADR, "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md",
                 "specs/B17a.md", "tests/test_B17a.py", "tests/README.md", "reports/*-B17a.md"]

# Детекторы (копии из tests/test_B04.py INV-1, tests/test_B01.py INV-1b, tests/test_B03.py INV-3)
R1 = re.compile(r"(?i)значимо\s+не\s+(ухудш\w*|хуже|вырос\w*)")
RA = re.compile(r"(?i)(незначим\w*|не\s+значим\w*|значимо\s+не\s+измен\w*)")
RB = re.compile(r"(?i)(безопасн\w*|не\s+ухудшил\w*|вреда\s+нет|никакого\s+вреда|всё\s+выполнено)")
OLD = r"(?:1\.0[1-8]|2\.0[1-9]|2\.1[01]|3\.0[12])"
OLD_RE = re.compile(r"(?<![\d.,])" + OLD + r"(?![\d%])")
LINK_A = re.compile(r"(?i)(лекци|заняти|практик|семинар)\w*\s+\[?(\d\d|П\d)(?!\d)")
BARE_SEM = re.compile(r"(?<![\w/.%-])(П\d)(?!\d)")
MARKER = "позже в курсе"
ORDER_FLAT = ["01", "02", "П1", "04", "08", "06", "07", "П2", "05", "03", "09", "10", "П4",
              "11", "12", "П3", "13", "14", "15", "16", "17", "П7"]  # таблица «Порядок» из B03
POS = {n: i for i, n in enumerate(ORDER_FLAT)}

D3_RE = re.compile(r"\]\((https://github\.com/Alberelloo/Hypothesis-Testing-Course/tree/main/[^)\s]+)\)")
REL_RE = re.compile(r"\]\(((?!https?://)[^)\s]+)\)")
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
    return [h for h, s in rows if s.startswith("B17a:")]


COMMITS = _task_commits()
assert COMMITS, "нет коммитов с темой «B17a:»"
C1_COMMITS = [h for h in COMMITS if any(f.startswith(C1 + "/") for f in _files_of(h))]
assert C1_COMMITS, "нет коммитов «B17a:», меняющих файлы курса"
BASE = f"{COMMITS[0]}^"
REV = os.environ.get("B17A_REV", C1_COMMITS[-1])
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
    """Новые тексты задачи: оба файла плейбука, markdown-ячейки ≥ 66 и добавленные строки README 17."""
    out = {LIFE: _need(rev, LIFE), TPL: _need(rev, TPL)}
    for i, c in enumerate(_nb(rev)["cells"]):
        if i >= N_OLD and c.get("cell_type") == "markdown":
            out[f"{LECT}#{i}"] = _csrc(c)
    diff = _git("diff", "-U0", BASE, rev, "--", README17)
    out[f"{README17}+"] = "\n".join(ln[1:] for ln in diff.splitlines()
                                   if ln.startswith("+") and not ln.startswith("+++"))
    return out


def _base_dir(key):
    return PB if key in (LIFE, TPL) else C17


def _lesson_refs(text):
    """(номер, конец совпадения): текст «занятие NN», markdown-ссылка на папку Курса I, голый «ПN»."""
    out = [(m.group(2), m.end()) for m in LINK_A.finditer(text)]
    out += [(_folder_num(_d3_path(m.group(1))), m.end()) for m in D3_RE.finditer(text)]
    out += [(m.group(1), m.end()) for m in BARE_SEM.finditer(text)]
    return [(n, e) for n, e in out if n]


def _forward_violations(text):
    """Ссылки вперёд (после «17») без маркера «позже в курсе» в 40 символах после ссылки."""
    bad = []
    for n, end in _lesson_refs(text):
        if n in POS and POS[n] > POS["17"] and MARKER not in text[end:end + 40]:
            bad.append(n)
    return bad


def _numeric_residue(text):
    """Цифры, оставшиеся после правила чисел INV-4 (г); порядок удаления: «5–10» первой."""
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


# ---------------------------------------------------------------- INV-1
def test_inv_1_lifecycle_file_structure():
    """INV-1: lifecycle-and-roles.md — три раздела по R1; таблица цикла (шапка, 8 этапов по порядку);
    таблица ролей (шапка, 5 ролей по порядку); в разделе 5–10 — ≥5 пунктов и все 5 ключей."""
    text = _need(REV, LIFE)
    assert text.startswith("# Процесс эксперимента: жизненный цикл и роли"), "заголовок H1"
    assert _heads(text) == LIFE_SECTIONS, f"разделы ## : {_heads(text)}"

    tabs = _tables(_section(text, "Жизненный цикл гипотезы"))
    assert tabs, "в разделе «Жизненный цикл гипотезы» нет таблицы"
    hdr, rows = tabs[0]
    assert hdr == LIFE_HEADER, f"шапка цикла: {hdr}"
    assert len(rows) == 8, f"строк цикла: {len(rows)}"
    assert [r[0] for r in rows] == STAGES, f"этапы: {[r[0] for r in rows]}"

    tabs = _tables(_section(text, "Роли"))
    assert tabs, "в разделе «Роли» нет таблицы"
    hdr, rows = tabs[0]
    assert hdr == ROLE_HEADER, f"шапка ролей: {hdr}"
    assert len(rows) == 5, f"строк ролей: {len(rows)}"
    assert [r[0] for r in rows] == ROLES, f"роли: {[r[0] for r in rows]}"

    body = _section(text, "Если тестов 5–10 в квартал")
    bullets = [ln for ln in body.splitlines() if ln.startswith("- ")]
    assert len(bullets) >= 5, f"пунктов «- » в 5–10: {len(bullets)}"


def test_inv_1_small_team_keys_exact():
    """INV-1: в разделе 5–10 пять пунктов начинаются с жирных ключей ровно вида **ключ** из R1
    (спека: «ключи ровно такие»; точка внутри жирного не допускается)."""
    body = _section(_need(REV, LIFE), "Если тестов 5–10 в квартал")
    for k in KEYS:
        assert re.search(rf"(?m)^- \*\*{re.escape(k)}\*\*", body), f"нет пункта с ключом **{k}**"


def test_inv_1_template_file_structure():
    """INV-1: design-doc-template.md — 11 разделов по R2 по порядку; в первых 9 — «Заполнить» и
    «Ловушка» со ссылкой; таблица «Исход | Что делаем» с тремя исходами; чек-лист ≥ 6 пунктов."""
    text = _need(REV, TPL)
    assert text.startswith("# Шаблон дизайн-документа A/B-теста"), "заголовок H1"
    assert _heads(text) == TPL_SECTIONS, f"разделы ## : {_heads(text)}"

    for s in FIRST9:
        body = _section(text, s)
        assert re.search(r"(?m)^\*\*Заполнить:\*\*", body), f"«{s}»: нет строки «Заполнить:»"
        assert re.search(r"(?m)^\*\*Ловушка:\*\*.*\]\(https://", body), f"«{s}»: «Ловушка» без ссылки"

    tabs = _tables(_section(text, "Решение"))
    dec = [(h, r) for h, r in tabs if h == ["Исход", "Что делаем"]]
    assert dec, f"таблица «Исход | Что делаем» не найдена; таблицы: {[h for h, _ in tabs]}"
    rows = dec[0][1]
    assert len(rows) == 3, f"строк исходов: {len(rows)}"
    for phrase in OUTCOMES:
        hits = [r for r in rows if phrase in r[0].casefold()]
        assert len(hits) == 1, f"исход «{phrase}»: строк {len(hits)}"

    items = re.findall(r"(?m)^\d+\. ", _section(text, "Чек-лист ревьюера"))
    assert len(items) >= 6, f"пунктов чек-листа: {len(items)}"


# ---------------------------------------------------------------- INV-2
def test_inv_2_d3_links_resolve_in_rev():
    """INV-2: все ссылки с префиксом ADR 0002 D3 в новых текстах указывают на существующие папки REV."""
    bad = []
    for key, text in _new_texts().items():
        for url in D3_RE.findall(text):
            p = _d3_path(url)
            if not p.startswith(C1 + "/") or not _exists(REV, p):
                bad.append((key, p))
    assert not bad, f"ссылки D3 на несуществующие пути: {bad}"


def test_inv_2_relative_playbook_links_resolve_in_rev():
    """INV-2 (отступление кодера): относительные ссылки плейбука существуют относительно своей папки."""
    bad, seen = [], 0
    for key, text in _new_texts().items():
        if key.endswith("+"):
            continue
        for rel in REL_RE.findall(text):
            seen += 1
            p = posixpath.normpath(posixpath.join(_base_dir(key), rel))
            if not _exists(REV, p):
                bad.append((key, rel, p))
    assert seen > 0, "относительных ссылок на плейбук нет"
    assert not bad, f"несуществующие относительные ссылки: {bad}"


def test_inv_2_lifecycle_lesson_sets_match_r1():
    """INV-2: множество номеров занятий в «Где в курсе» каждого этапа == таблице R1."""
    rows = _tables(_section(_need(REV, LIFE), "Жизненный цикл гипотезы"))[0][1]
    got = {r[0]: _d3_nums(r[5]) for r in rows}
    assert got == STAGE_LESSONS, f"фактически: {got}\nожидалось: {STAGE_LESSONS}"


def test_inv_2_topics_and_review_checklist():
    """INV-2: чек-лист ⊇ {П1, 04, 05, 07, 09, 17}; «Метрики» — ссылка на 04 и non-inferiority/«не хуже»;
    «Анализ» — П1, 05, 09; «Проверки качества данных» — SRM и 02; «Ловушка» каждого из 9 разделов — D3."""
    text = _need(REV, TPL)
    checklist = _d3_nums(_section(text, "Чек-лист ревьюера"))
    assert REVIEW_LESSONS <= checklist, f"чек-лист покрывает {sorted(checklist)}"

    metrics = _section(text, "Метрики")
    assert "04" in _d3_nums(metrics), "в «Метрики» нет ссылки на 04"
    assert re.search(r"(?i)non-inferiority|не хуже", metrics), "в «Метрики» нет non-inferiority/«не хуже»"

    analysis = _d3_nums(_section(text, "Анализ"))
    assert {"П1", "05", "09"} <= analysis, f"«Анализ» ссылается на {sorted(analysis)}"

    quality = _section(text, "Проверки качества данных")
    assert "SRM" in quality and "02" in _d3_nums(quality), "«Проверки качества данных»: нет SRM или ссылки на 02"

    for s in FIRST9:
        trap = re.search(r"(?m)^\*\*Ловушка:\*\*.*$", _section(text, s)).group(0)
        assert _d3_nums(trap), f"«{s}»: в «Ловушке» нет ссылки D3"


# ---------------------------------------------------------------- INV-3
def test_inv_3_cells_0_65_and_metadata_equal_base():
    """INV-3: на REV ячейки 0…65 побайтно (json indent=1, ensure_ascii=False) и метаданные равны BASE."""
    base, rev = _nb(BASE), _nb(REV)
    assert len(base["cells"]) == N_OLD, f"на BASE ячеек {len(base['cells'])}, ожидалось {N_OLD}"
    assert _dump(rev["cells"][:N_OLD]) == _dump(base["cells"]), "ячейки 0…65 изменены относительно BASE"
    assert rev.get("metadata") == base.get("metadata"), "метаданные ноутбука изменены"


@pytest.mark.parametrize("commit", COMMITS, ids=[c[:7] for c in COMMITS])
def test_inv_3_cells_0_65_equal_parent_per_commit(commit):
    """INV-3: на каждом коммите «B17a:» ячейки 0…65 равны родителю."""
    parent, own = _need(f"{commit}^", LECT), _need(commit, LECT)
    assert _dump(json.loads(own)["cells"][:N_OLD]) == _dump(json.loads(parent)["cells"][:N_OLD]), \
        f"коммит {commit[:7]}: ячейки 0…65 отличаются от родителя"


def test_inv_3_new_cells_structure():
    """INV-3: ячейки ≥ 66 — 3–5 markdown; первая — раздел процесса; по одной ячейке с «### Роли»,
    «### Если тестов 5–10 в квартал», «### Задание после занятия»; таблицы — 8 этапов и 5 ролей;
    в ячейке 5–10 — все ключи; в новых ячейках ссылки на оба файла плейбука; запреты."""
    cells = _nb(REV)["cells"][N_OLD:]
    assert 3 <= len(cells) <= 5, f"новых ячеек: {len(cells)}"
    assert all(c.get("cell_type") == "markdown" for c in cells), "среди новых ячеек есть не markdown"
    srcs = [_csrc(c) for c in cells]
    assert srcs[0].startswith(PROCESS_HEAD), f"первая новая ячейка: {srcs[0][:60]!r}"
    for head, n in NEW_CELL_HEADS.items():
        hits = [s for s in srcs if s.startswith(head)]
        assert len(hits) == n, f"ячеек, начинающихся с «{head}»: {len(hits)}"

    stage_tabs = [r for s in srcs for h, r in _tables(s) if h and h[0] == "Этап"]
    assert len(stage_tabs) == 1, f"таблиц этапов: {len(stage_tabs)}"
    assert [r[0] for r in stage_tabs[0]] == STAGES, f"этапы: {[r[0] for r in stage_tabs[0]]}"
    role_tabs = [r for s in srcs for h, r in _tables(s) if h and h[0] == "Роль"]
    assert len(role_tabs) == 1, f"таблиц ролей: {len(role_tabs)}"
    assert [r[0] for r in role_tabs[0]] == ROLES, f"роли: {[r[0] for r in role_tabs[0]]}"

    targets = []
    for s in srcs:
        targets += [posixpath.basename(u) for u in REL_RE.findall(s)]
        targets += [posixpath.basename(_d3_path(u)) for u in D3_RE.findall(s)]
    for fname in ("lifecycle-and-roles.md", "design-doc-template.md"):
        assert fname in targets, f"в новых ячейках нет ссылки на {fname}"

    joined = "\n".join(srcs)
    for bad in ["### Дизайн-документ", "<details", "в разы", "П7"]:
        assert bad not in joined, f"в новых ячейках запрещённая подстрока «{bad}»"


def test_inv_3_small_team_keys_exact():
    """INV-3: в ячейке «### Если тестов 5–10 в квартал» все 5 ключей ровно вида **ключ** (как R1)."""
    cells = [_csrc(c) for c in _nb(REV)["cells"][N_OLD:]]
    small = [s for s in cells if s.startswith("### Если тестов 5–10 в квартал")]
    assert len(small) == 1, f"ячеек 5–10: {len(small)}"
    for k in KEYS:
        assert f"**{k}**" in small[0], f"в ячейке 5–10 нет ключа **{k}**"


def test_inv_3_b07c_green_on_head():
    """INV-3: tests/test_B07c.py зелёный на HEAD (подпроцесс, тот же интерпретатор)."""
    r = subprocess.run([sys.executable, "-m", "pytest", "tests/test_B07c.py", "-q", "-p", "no:cacheprovider"],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    tail = (r.stdout + r.stderr)[-1500:]
    print(tail)
    assert r.returncode == 0, f"test_B07c.py: код {r.returncode}\n{tail}"


# ---------------------------------------------------------------- INV-4
def test_inv_4_no_guardrail_detectors_in_new_texts():
    """INV-4(а): R1, RA+RB (по абзацам, как в test_B04) — 0 срабатываний в новых текстах."""
    hits = []
    for key, text in _new_texts().items():
        for p in _paragraphs(text):
            if R1.search(p) or (RA.search(p) and RB.search(p)):
                hits.append((key, p[:120]))
    assert not hits, f"срабатывания детекторов B04: {hits}"


def test_inv_4_no_old_numbering_in_new_texts():
    """INV-4(б): детектор старой нумерации из test_B01 INV-1b — 0 в новых текстах."""
    hits = [(k, m.group(0)) for k, t in _new_texts().items() for m in OLD_RE.finditer(t)]
    assert not hits, f"старая нумерация: {hits}"


def test_inv_4_no_forward_refs_without_marker():
    """INV-4(в): ссылки вперёд из новых текстов (после «17») — только с маркером «позже в курсе»."""
    bad = {k: v for k, t in _new_texts().items() if (v := _forward_violations(t))}
    assert not bad, f"ссылки вперёд без маркера: {bad}"


def test_inv_4_number_rule_leaves_no_digits():
    """INV-4(г): после правила чисел в новых текстах не остаётся цифр."""
    left = {k: _numeric_residue(t) for k, t in _new_texts().items() if _numeric_residue(t)}
    assert not left, f"цифры вне правила: {left}"


def test_inv_4_forbidden_substrings():
    """INV-4(д): подстрок 0.001, 0.0005, «p <», «p<» нет в новых текстах."""
    hits = [(k, s) for k, t in _new_texts().items() for s in ["0.001", "0.0005", "p <", "p<"] if s in t]
    assert not hits, f"запрещённые подстроки: {hits}"


def test_inv_4_detectors_self_check():
    """INV-4 самопроверка: (г) срабатывает на «порог 0.001»; детектор ссылок вперёд ловит «П7»
    без маркера и молчит с маркером; детектор B04 — на тексте с «незначимо» и «безопасно» в одном абзаце."""
    assert _numeric_residue("порог 0.001"), "правило чисел не ловит «порог 0.001»"
    assert set(_forward_violations("см. занятие П7 ниже")) == {"П7"}, "не ловит ссылку вперёд без маркера"
    assert _forward_violations("см. занятие П7 (позже в курсе)") == [], "маркер не распознан"
    para = "Эффект незначим, поэтому раскатка безопасна."
    assert RA.search(para) and RB.search(para), "детектор RA/RB не срабатывает на контрольной фразе"


# ---------------------------------------------------------------- INV-5
def test_inv_5_readme_goals_and_overview():
    """INV-5: в «Цели занятия» ровно один пункт с «дизайн-документ» и «5–10»; в «Обзор» — абзац с «плейбук»."""
    text = _need(REV, README17)
    goals = [ln for ln in _section(text, "Цели занятия").splitlines() if ln.startswith("- ")]
    hits = [ln for ln in goals if "дизайн-документ" in ln and "5–10" in ln]
    assert len(hits) == 1, f"пунктов с «дизайн-документ» и «5–10» в целях: {len(hits)}"
    overview = _section(text, "Обзор")
    assert any("плейбук" in p for p in _paragraphs(overview)), "в «Обзор» нет абзаца со словом «плейбук»"
    base_goals = [ln for ln in _section(_need(BASE, README17), "Цели занятия").splitlines()
                  if ln.startswith("- ") and "дизайн-документ" in ln and "5–10" in ln]
    assert base_goals == [], "на BASE пункт «дизайн-документ» + «5–10» уже был"


def test_inv_5_passport_line_unchanged():
    """INV-5: паспортная строка «> **Курс:** …» README 17 равна BASE."""
    def passport(rev):
        lines = [ln for ln in _need(rev, README17).splitlines() if ln.startswith("> **Курс:**")]
        assert len(lines) == 1, f"строк паспорта на {rev[:7]}: {len(lines)}"
        return lines[0]
    assert passport(REV) == passport(BASE)


def test_inv_5_five_to_ten_in_three_places():
    """INV-5 / критерий 4: «5–10» — в R1 п. 3, R2 «Короткая версия» и R3 п. 3."""
    assert "Если тестов 5–10 в квартал" in _heads(_need(REV, LIFE)), "в плейбуке нет раздела 5–10"
    assert "Короткая версия (5–10 тестов в квартал)" in _heads(_need(REV, TPL)), "в шаблоне нет «Короткая версия»"
    cells = [_csrc(c) for c in _nb(REV)["cells"][N_OLD:] if c.get("cell_type") == "markdown"]
    assert any(s.startswith("### Если тестов 5–10 в квартал") and "5–10" in s for s in cells), \
        "в лекции 17 нет раздела «### Если тестов 5–10 в квартал»"


# ---------------------------------------------------------------- INV-6
def test_inv_6_task_files_within_allowed_list():
    """INV-6: файлы коммитов «B17a:» — только из разрешённого списка спеки."""
    bad = sorted(f for f in TASK_FILES if not any(fnmatch.fnmatch(f, p) for p in ALLOWED_FILES))
    print(f"[info] коммиты B17a: {[c[:7] for c in COMMITS]}; файлы: {sorted(TASK_FILES)}")
    assert not bad, f"файлы вне разрешённого набора: {bad}"


@pytest.mark.parametrize("path", [CANON, PLAN, README_C1], ids=["hours_canon", "PLAN", "README_C1"])
def test_inv_6_canon_and_course_docs_untouched(path):
    """INV-6: tests/hours_canon.py, PLAN.md и README курса не меняются между BASE и REV."""
    r = subprocess.run(["git", "diff", "--quiet", BASE, REV, "--", path], cwd=ROOT)
    assert r.returncode == 0, f"{path} изменён между BASE и REV"


def test_inv_6_adr_has_d1_to_d6():
    """INV-6: ADR 0015 на REV содержит пункты D1…D6."""
    text = _need(REV, ADR)
    missing = [f"D{i}" for i in range(1, 7) if not re.search(rf"\bD{i}\b", text)]
    assert not missing, f"в ADR нет пунктов: {missing}"


def test_inv_6_site_builds():
    """INV-6: python site/build_site.py — код 0 (рабочее дерево)."""
    r = subprocess.run([sys.executable, "site/build_site.py"], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8")
    tail = (r.stdout + r.stderr)[-1500:]
    print(tail)
    assert r.returncode == 0, f"build_site.py: код {r.returncode}\n{tail}"


@pytest.mark.parametrize("suite", ["tests/test_B02.py", "tests/test_B04.py", "tests/test_B29.py"])
def test_inv_6_regression_suites_green(suite):
    """INV-6: test_B02, test_B04, test_B29 зелёные (подпроцесс; медленные отмечены slow и пропущены)."""
    r = subprocess.run([sys.executable, "-m", "pytest", suite, "-q", "-m", "not slow", "-p", "no:cacheprovider"],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    tail = (r.stdout + r.stderr)[-1500:]
    print(tail)
    assert r.returncode == 0, f"{suite}: код {r.returncode}\n{tail}"
