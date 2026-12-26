"""Тесты B03: порядок прохождения M1…M7, карта номеров, пометки ссылок вперёд.

Инварианты INV-1…INV-7 из specs/B03.md, плюс проверка границ (какие файлы менял коммит B03).
Корпус — 21 папка Курса I, имя которой соответствует ^(\\d\\d|П\\d)\\. .
Парсинг ноутбуков: json.loads(path.read_text(encoding='utf-8')), текст ячейки — "".join(source).
"""
import difflib
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

import pytest

ROOT = Path(__file__).resolve().parent.parent
COURSE_DIR_NAME = "1. Дизайн и анализ экспериментов"
COURSE = ROOT / COURSE_DIR_NAME
COURSE_README = COURSE / "README.md"
PLAN = ROOT / "PLAN.md"
ROOT_README = ROOT / "README.md"
NUMBERING = ROOT / "docs" / "NUMBERING.md"
ADR4 = ROOT / "docs" / "decisions" / "0004-learning-order.md"
B03_COMMIT = "045a060"
B03_PARENT = B03_COMMIT + "^"
REPO_URL_TREE = "https://github.com/Alberelloo/Hypothesis-Testing-Course/tree/main/"

DIR_RE = re.compile(r"^(\d\d|П\d)\. ")

# ---------- эталон из specs/B03.md (таблица «Порядок») ----------
ORDER_EXPECTED = [
    ("M1", "Основы вывода", ["01", "02", "П1"]),
    ("M2", "Метрики и множественные проверки", ["03", "04", "П2"]),
    ("M3", "Ускорение, размер выборки и пилот", ["05", "06", "П3"]),
    ("M4", "Мощность, графические и последовательные дизайны", ["07", "08", "09", "П4"]),
    ("M5", "Альтернативные дизайны и сложные единицы", ["10", "11", "12", "П5"]),
    ("M6", "Байес, бандиты, ранжирование", ["13", "П6", "14", "15"]),  # П6 — B13-P6, ADR 0004 ревизия «B13-P6»
    ("M7", "Культура экспериментов", ["16", "17", "П7"]),  # П7 — B07a, ADR 0008 (последний в M7)
]
FLAT_EXPECTED = [n for _, _, nums in ORDER_EXPECTED for n in nums]
POS = {num: i + 1 for i, num in enumerate(FLAT_EXPECTED)}
MODULE_OF = {num: mod for mod, _, nums in ORDER_EXPECTED for num in nums}
SEMINARS = ["П1", "П2", "П3", "П4", "П5", "П6", "П7"]  # B13-P5, B13-P6: смена ожидаемого состояния

# Исторический порядок до ADR 0051: нужен только тесту про старый коммит ece0f4b.
HIST_FLAT = [
    "01", "02", "П1", "04", "08", "06", "07", "П2", "05", "03", "09", "10", "П4",
    "11", "12", "П3", "П5", "13", "П6", "14", "15", "16", "17", "П7",
]
HIST_POS = {num: i + 1 for i, num in enumerate(HIST_FLAT)}

# Эталон «старый номер» из specs/B03.md (INV-5), 10 — «—».
OLD_NUMBER_EXPECTED = {
    "01": "1.01", "02": "1.02", "04": "1.03", "05": "1.04", "06": "1.05", "07": "1.06",
    "08": "1.07", "03": "1.08", "09": "2.01", "10": "—", "11": "2.02", "12": "2.03",
    "13": "2.04", "14": "2.05", "15": "2.06", "16": "3.01", "17": "3.02",
    "П1": "1.П1", "П2": "1.П2", "П3": "1.П3", "П4": "2.П1", "П5": "—", "П6": "—", "П7": "—",  # П5 — B13-P5, П6 — B13-P6
}

# Эталон зависимостей из INV-4 (сейчас): П1 {01,02}; П2 {02,04,П1}; П3 {02,05}; П4 {04,07,09,П2}.
DEPS_EXPECTED = {
    "П1": {"01", "02"},
    "П2": {"02", "04", "П1"},
    "П3": {"02", "05"},
    "П4": {"04", "07", "09", "П2"},
    "П5": {"12"},  # B13-P5, ADR 0031 D3
    "П6": {"13"},  # B13-P6, ADR 0032 D8
    "П7": {"02", "03", "04", "05", "06", "П2"},  # B07a, ADR 0008 D1
}

# Известные ссылки вперёд из specs/B03.md (раздел «Ссылки вперёд в ноутбуках»).
KNOWN_FORWARD = {
    ("01", "П1"), ("02", "П1"), ("02", "04"), ("02", "П2"), ("02", "05"), ("02", "09"),
    ("02", "11"), ("02", "12"), ("02", "17"), ("П1", "05"), ("03", "04"), ("03", "П2"),
    ("03", "05"), ("03", "07"), ("03", "09"), ("03", "П4"), ("04", "П2"), ("04", "05"),
    ("04", "08"), ("04", "П4"), ("П2", "07"), ("П2", "17"), ("05", "09"), ("05", "17"),
    ("06", "09"), ("06", "12"), ("06", "16"), ("П3", "12"), ("07", "09"), ("07", "13"),
    ("07", "16"), ("09", "П4"), ("09", "10"), ("12", "15"), ("13", "16"),
}

MARKER = "позже в курсе"

SEQ_RE = re.compile(r"^(\d\d|П\d)( → (\d\d|П\d))*$")
MODULE_HDR_RE = re.compile(r"^### (M\d+) · (.+)$", re.M)
DEPS_RE = re.compile(r"\*\*Опирается на:\*\*\s*([^·\n]+?)\s*(?:·|$)", re.M)
ROOT_SEQ_LINE_RE = re.compile(r"^(\d\d|П\d)( → (\d\d|П\d))+$", re.M)

# INV-3 детектор
LINK_A = re.compile(r"(?i)(лекци|заняти|практик|семинар)\w*\s+\[?(\d\d|П\d)(?!\d)")
LINK_B = re.compile(r"\]\((https://github\.com/Alberelloo/Hypothesis-Testing-Course/tree/main/[^)\s]+)\)")
COURSE2_BEFORE = re.compile(r"Курс\w*\s+II")
BARE_SEM_RE = re.compile(r"(?<![\w/.%-])(П\d)(?!\d)")


# ---------- общий парсинг ----------

def read_text(path):
    return Path(path).read_text(encoding="utf-8")


def cell_text(cell):
    src = cell.get("source")
    return "".join(src) if isinstance(src, list) else (src or "")


def load_nb(path):
    return json.loads(read_text(path))


def corpus():
    """num -> папка. 21 элемент, порядок по номеру."""
    out = {}
    for d in sorted(COURSE.iterdir()):
        if d.is_dir():
            m = DIR_RE.match(d.name + ". ")
            if m:
                out[m.group(1)] = d
    return out


CORPUS = corpus()
ALL_NUMS = sorted(CORPUS, key=lambda n: (n[0] == "П", n))


def notebook_path(num):
    folder = CORPUS[num]
    for name in ("lecture.ipynb", "practice.ipynb"):
        if (folder / name).exists():
            return folder / name
    return None


def parse_order_section(text, after_h1=None):
    """Возвращает список (модуль, название, [номера], строка_последовательности_ok) из раздела
    «## Порядок прохождения». Если after_h1 задан — раздел ищется после первой строки `after_h1`.

    ENV-56a: в README курса раздел «Порядок прохождения» заменён картой в «## Список материалов»;
    порядок там — одна строка «Рекомендуемый порядок: 01 → … → П7» (ENV-174), а темы — подзаголовки
    «### <тема>» без M-кодов. Для README курса порядок читается из этой строки (см. readme_order_flat);
    PLAN.md парсится по-прежнему."""
    lines = text.split("\n")
    start = 0
    if after_h1 is not None:
        start = next((i for i, l in enumerate(lines) if l.startswith(after_h1)), None)
        if start is None:
            return None
    h = next((i for i in range(start, len(lines)) if lines[i] == "## Порядок прохождения"), None)
    if h is None:
        return None
    end = next((i for i in range(h + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    section = lines[h + 1:end]
    result = []
    for i, line in enumerate(section):
        m = re.match(r"^### (M\d+) · (.+)$", line)
        if not m:
            continue
        j = i + 1
        while j < len(section) and section[j].strip() == "":
            j += 1
        seq = section[j].strip() if j < len(section) else ""
        if SEQ_RE.match(seq):
            nums = seq.split(" → ")
        else:
            nums = None
        result.append((m.group(1), m.group(2), nums, seq))
    return result


RECOMMENDED_RE = re.compile(r"^Рекомендуемый порядок: (\d\d|П\d)( → (\d\d|П\d))*\s*$", re.M)


def readme_order_flat_tokens(text):
    """Порядок прохождения из README курса: токены строки «Рекомендуемый порядок: …» (ENV-174)."""
    m = RECOMMENDED_RE.search(text)
    return m.group(0).split(":", 1)[1].strip().split(" → ") if m else None


def order_from(parsed):
    return [(mod, name, nums) for mod, name, nums, _ in parsed]


# ---------- INV-1 ----------

def test_inv_1_readme_order_matches_canon():
    """INV-1 (ENV-56a): README курса содержит строку «Рекомендуемый порядок» из 24 токенов, побайтно
    равную эталонному порядку PLAN.md (M1…M7 → плоская последовательность)."""
    flat = readme_order_flat_tokens(read_text(COURSE_README))
    assert flat is not None, "в README курса нет строки «Рекомендуемый порядок: …»"
    assert flat == FLAT_EXPECTED, f"README: {flat}\nэталон: {FLAT_EXPECTED}"


def test_inv_1_plan_matches_readme():
    """INV-1: PLAN.md (раздел Курса I) содержит эталонный порядок, его плоская последовательность
    равна строке «Рекомендуемый порядок» README курса."""
    plan_text = read_text(PLAN)
    parsed = parse_order_section(plan_text, after_h1="# Курс I")
    assert parsed is not None, "в PLAN.md внутри «# Курс I» нет раздела «## Порядок прохождения»"
    assert order_from(parsed) == ORDER_EXPECTED, (
        f"PLAN: {order_from(parsed)}\nэталон: {ORDER_EXPECTED}"
    )
    plan_flat = [n for _, _, nums in order_from(parsed) for n in nums]
    assert readme_order_flat_tokens(read_text(COURSE_README)) == plan_flat, "PLAN.md и README курса расходятся"


def test_inv_1_sequence_is_permutation_of_corpus():
    """INV-1: последовательность — перестановка 24 номеров корпуса (с П7, B07a, П5, B13-P5, и П6, B13-P6), без повторов."""
    assert len(CORPUS) == 24, f"в корпусе {len(CORPUS)} папок, ожидалось 24: {sorted(CORPUS)}"
    flat = readme_order_flat_tokens(read_text(COURSE_README))
    assert flat is not None and len(flat) == len(set(flat)), f"повторы в порядке: {flat}"
    assert sorted(flat) == sorted(CORPUS), f"порядок {sorted(flat)} != корпус {sorted(CORPUS)}"


def test_inv_1_section_before_theory_block():
    """INV-1: в PLAN.md раздел «Порядок прохождения» стоит раньше «## Теоретический блок» (Курс I);
    в README курса (ENV-56a) строка порядка стоит внутри «## Список материалов», раньше таблиц тем."""
    readme = read_text(COURSE_README).split("\n")
    i_list = readme.index("## Список материалов")
    i_rec = next(i for i, l in enumerate(readme) if l.startswith("Рекомендуемый порядок:"))
    i_first_table = next(i for i, l in enumerate(readme) if l.startswith("| № |"))
    assert i_list < i_rec < i_first_table, "строка порядка не между «## Список материалов» и первой таблицей"
    plan_text = read_text(PLAN)
    lines = plan_text.split("\n")
    c1 = next(i for i, l in enumerate(lines) if l.startswith("# Курс I"))
    o = next(i for i in range(c1, len(lines)) if lines[i] == "## Порядок прохождения")
    t = next(i for i in range(c1, len(lines)) if lines[i] == "## Теоретический блок")
    assert o < t, "в PLAN.md раздел стоит после «## Теоретический блок» Курса I"


# ---------- INV-2 ----------

# B13-P5 (ревизия ADR 0004 «B13-P5», спека B13-P5 «Решение формана 2»): правило «в модуле не больше одного
# семинара, он последний; за каждым семинаром — лекция» заменено правилом для нескольких семинаров в модуле.
# Это смена ожидаемого состояния по решению формана; проверка не ослаблена — детекторы ниже.
# B13-P6 (ревизия ADR 0004 «B13-P6», спека B13-P6 «Решения формана 2», п. 1): одно именованное исключение из
# правила (1) — П6 может стоять в M6 сразу после 13. Любое другое место П6 в M6 и любой другой семинар внутри
# модуля — нарушение (детекторы p6_not_after_13, other_inside_module).
INSIDE_MODULE_EXCEPTIONS = {"П6": ("M6", "13")}

def inv2_problems(order, deps):
    """Нарушения порядка (ADR 0004, ревизия «B13-P5»): order — [(модуль, название, [номера])],
    deps — {семинар: множество опор}. Правила: (1) семинары модуля стоят подряд в конце модуля, после всех
    его лекций; (2) за блоком семинаров модуля следует лекция следующего модуля, кроме финального П7 —
    последнего элемента порядка; (3) после 15 стоит только П7; (4) семинар стоит после всех своих опор.
    Исключение из (1) (ревизия «B13-P6»): семинар из INSIDE_MODULE_EXCEPTIONS стоит в своём модуле сразу после
    своей лекции — тогда он не входит в блок семинаров конца модуля."""
    problems = []
    for mod, _, nums in order:
        sem = [i for i, n in enumerate(nums) if n.startswith("П")
               and not (INSIDE_MODULE_EXCEPTIONS.get(n, (None, None))[0] == mod and i > 0
                        and nums[i - 1] == INSIDE_MODULE_EXCEPTIONS[n][1])]
        if sem and sem != list(range(len(nums) - len(sem), len(nums))):
            problems.append(f"{mod}: семинары {[nums[i] for i in sem]} не подряд в конце модуля: {nums}")
    flat = [n for _, _, nums in order for n in nums]
    for i, n in enumerate(flat[:-1]):
        nxt = flat[i + 1]
        if n.startswith("П") and nxt.startswith("П"):
            mod_n = next(m for m, _, nums in order if n in nums)
            mod_next = next(m for m, _, nums in order if nxt in nums)
            if mod_n != mod_next:
                problems.append(f"после блока семинаров {mod_n} ({n}) идёт семинар {nxt}, а не лекция")
    if "П7" in flat and flat[-1] != "П7":
        problems.append(f"П7 не последний: {flat[-1]}")
    if "15" in flat:
        late = [n for n in flat[flat.index("15") + 1:] if n.startswith("П")]
        if late != ["П7"]:
            problems.append(f"семинары после 15 (допустим только П7): {late}")
    pos = {n: i for i, n in enumerate(flat)}
    for s, ds in deps.items():
        for d in ds:
            if s in pos and d in pos and pos[d] >= pos[s]:
                problems.append(f"{s} стоит раньше своей опоры {d}")
    return problems


THEME_HDR_RE = re.compile(r"^### (.+)$")


def readme_themes(text):
    """Темы карты README курса (README-PR): [(название, [номера])] по семи `subgraph` Mermaid-карты раздела
    «Список материалов»; номера — узлы `n01`/`nP1` в порядке следования (тематические таблицы заменены
    таблицами со стр. 2 презентации, группировка по темам осталась в карте)."""
    lines = text.split("\n")
    start = next(i for i, l in enumerate(lines) if l.startswith("```mermaid"))
    out, cur = [], None
    for line in lines[start + 1:]:
        if line.strip() == "```":
            break
        m = re.match(r'^\s*subgraph\s+\w+\["(.+?)"\]\s*$', line)
        if m:
            cur = (m.group(1).strip(), [])
            out.append(cur)
            continue
        if cur is None:
            continue
        if line.strip() == "end":
            cur = None
            continue
        n = re.match(r'^\s*(n(?:P\d+|\d{2}))\["', line)
        if n:
            key = n.group(1)
            cur[1].append(("П" + key[2:]) if key.startswith("nP") else key[1:])
    return out


THEME_NAME_EXPECTED = [
    "Основы вывода", "Метрики и множественные проверки", "Ускорение, размер выборки и пилот",
    "Мощность, графические и последовательные дизайны", "Альтернативные дизайны и сложные единицы",
    "Байес, бандиты, ранжирование", "Культура экспериментов",
]


def test_inv_2_canon_and_readme_order_satisfy_rules():
    """INV-2: эталон и порядок README курса удовлетворяют правилу ADR 0004 (ревизия «B13-P5»).
    ENV-56a: темы README — семь подзаголовков без M-кодов; порядок внутри тем = строки таблиц."""
    for s in SEMINARS:
        assert s in FLAT_EXPECTED, f"{s} отсутствует в порядке"
    assert inv2_problems(ORDER_EXPECTED, DEPS_EXPECTED) == []
    themes = readme_themes(read_text(COURSE_README))
    assert [name for name, _ in themes] == THEME_NAME_EXPECTED, [name for name, _ in themes]
    # Номера и разбиение по темам — как в PLAN.md (ORDER_EXPECTED); имена тем в README — новые,
    # по спеке ENV-56 (в PLAN.md остались старые названия модулей с M-кодами — их не меняем).
    assert [(m, nums) for m, _, nums in ORDER_EXPECTED] == [
        (f"M{i + 1}", nums) for i, (_, nums) in enumerate(themes)], [nums for _, nums in themes]
    parsed = [(f"M{i + 1}", name, nums) for i, (name, nums) in enumerate(themes)]
    problems = inv2_problems(parsed, DEPS_EXPECTED)
    assert not problems, "\n".join(problems)


def _with_module(mod, nums):
    return [(m, name, list(nums) if m == mod else list(ns)) for m, name, ns in ORDER_EXPECTED]


@pytest.mark.parametrize("order,deps,needle", [
    # семинары модуля не подряд в конце
    (_with_module("M5", ["11", "П3", "12", "П5"]), {}, "не подряд в конце модуля"),
    # семинар после 15, кроме П7 (П6 — гипотетический)
    (_with_module("M6", ["13", "14", "15", "П6"]), {}, "семинары после 15"),
    # семинар раньше своей опоры (П5 в конце M4 при опоре на 12)
    ([(m, name, (["09", "10", "П4", "П5"] if m == "M4" else [n for n in ns if n != "П5"]))
      for m, name, ns in ORDER_EXPECTED], {"П5": {"12"}}, "раньше своей опоры"),
    # П7 не последний
    (_with_module("M7", ["16", "П7", "17"]), {}, "П7 не последний"),
    # B13-P6: П6 в M6 не сразу после 13 — исключение не действует
    (_with_module("M6", ["13", "14", "П6", "15"]), {}, "не подряд в конце модуля"),
    # B13-P6: другой семинар внутри модуля сразу после своей лекции — исключение только для П6
    (_with_module("M4", ["09", "П4", "10"]), {}, "не подряд в конце модуля"),
], ids=["not_contiguous", "after_15", "before_dep", "p7_not_last", "p6_not_after_13", "other_inside_module"])
def test_inv_2_detectors(order, deps, needle):
    """INV-2 (защита детектора): заведомо плохой порядок даёт нарушение с нужным текстом."""
    problems = inv2_problems(order, deps)
    assert any(needle in p for p in problems), problems


# ---------- INV-3 ----------

def _course_url_path(url):
    """Путь после .../tree/main/ (с unquote) или None, если это не ссылка на Курс I."""
    if not url.startswith(REPO_URL_TREE):
        return None
    path = unquote(url[len(REPO_URL_TREE):])
    return path if path.startswith(COURSE_DIR_NAME + "/") else None


def find_forward_candidates(cell_md, own):
    """Детектор INV-3 (спека, раздел «Ссылки вперёд в ноутбуках»).
    Формы (a) текст «лекция/занятие/практика/семинар NN», (b) markdown-ссылка на папку Курса I,
    (c) голый номер семинара «П\\d» (круг 2, спека «Изменения»). Совпадение (c) — текст markdown-ссылки
    «[П1](…)» или попавшее внутрь уже найденной ссылки — не считается второй ссылкой.
    Возвращает dict: end -> (Y, start)."""
    found = {}
    # (b) markdown-ссылка на папку Курса I
    for m in LINK_B.finditer(cell_md):
        path = _course_url_path(m.group(1))
        if path is None:
            continue
        rest = path[len(COURSE_DIR_NAME) + 1:]
        dm = DIR_RE.match(rest.split("/")[0] + ". ")
        if not dm:
            continue
        found[m.end()] = (dm.group(1), m.start())
    # (a) текстовое упоминание «лекция/занятие/практика/семинар NN»
    for m in LINK_A.finditer(cell_md):
        window = cell_md[max(0, m.start() - 20):m.start()]
        if COURSE2_BEFORE.search(window):
            continue
        end = m.end()
        if cell_md[m.end():m.end() + 2] == "](":
            close = cell_md.find(")", m.end())
            if close == -1:
                continue
            url = cell_md[m.end() + 2:close]
            if "2. Causal Inference" in unquote(url):
                continue
            end = close + 1
        if end in found:
            continue  # та же ссылка, что и в (b)
        found[end] = (m.group(2), m.start())
    # (c) голый номер семинара: «(см. П1)». Курс II и совпадения внутри уже найденных ссылок — пропуск.
    for m in BARE_SEM_RE.finditer(cell_md):
        window = cell_md[max(0, m.start() - 20):m.start()]
        if COURSE2_BEFORE.search(window):
            continue
        if cell_md[m.end():m.end() + 2] == "](":
            continue  # текст markdown-ссылки «[П1](…)»: его считают (a) или (b)
        if any(st <= m.start() < en for en, (_, st) in found.items()):
            continue
        found[m.end()] = (m.group(1), m.start())
    return found


def _corpus_at(rev=None):
    """num -> путь ноутбука (относительно ROOT). rev=None: рабочее дерево; иначе — дерево коммита
    (`git ls-tree`), чтобы исторический коммит проверялся на своём корпусе, а не на текущем."""
    if rev is None:
        return {n: notebook_path(n).relative_to(ROOT).as_posix() for n in ALL_NUMS}
    files = _git("ls-tree", "-r", "--name-only", rev, "--", COURSE_DIR_NAME + "/").decode("utf-8").splitlines()
    out = {}
    for f in files:
        parts = f.split("/")
        if len(parts) == 3 and parts[2] in ("lecture.ipynb", "practice.ipynb"):
            m = DIR_RE.match(parts[1] + ". ")
            if m:
                out[m.group(1)] = f
    return out


def _nb_at(rel, rev=None):
    """Ноутбук по относительному пути: из рабочего дерева (rev=None) или `git show <rev>:path`."""
    if rev is None:
        return load_nb(ROOT / rel)
    return json.loads(_git("show", f"{rev}:{rel}").decode("utf-8"))


def forward_report(rev=None, position=None):
    """Ссылки вперёд по корпусу (INV-3): (список пар (X, Y), список нарушений без маркера).
    Корпус — _corpus_at(rev): на историческом коммите П7 отсутствует и в корпус не попадает."""
    forward, failures = [], []
    corpus_rev = _corpus_at(rev)
    position = POS if position is None else position
    for num in ALL_NUMS:
        if num not in corpus_rev:
            continue
        nb = _nb_at(corpus_rev[num], rev)
        for ci, cell in enumerate(nb["cells"]):
            if cell.get("cell_type") != "markdown":
                continue
            text = cell_text(cell)
            for end, (y, start) in sorted(find_forward_candidates(text, num).items()):
                if y == num or y not in position or num not in position or y not in corpus_rev:
                    continue
                if position[y] <= position[num]:
                    continue
                forward.append((num, y))
                if MARKER not in text[end:end + 40]:
                    ctx = text[max(0, start - 40):end + 40].replace("\n", " ")
                    failures.append(f"X={num} Y={y} cell={ci}: нет маркера; контекст: «{ctx}»")
    return forward, failures


def test_inv_3_every_forward_link_has_marker():
    """INV-3 на HEAD: у каждой ссылки вперёд стоит маркер «позже в курсе» в text[end:end+40];
    ссылок вперёд не меньше 25 (ADR 0004 + ADR 0005; число растёт с B04, поэтому не «== N»).
    Точный счёт — в test_inv_3_exact_count_on_commit_ece0f4b (через git show)."""
    forward, failures = forward_report(None)
    print(f"\nссылок вперёд найдено: {len(forward)}")
    print("пары (X→Y):", sorted(set(forward)))
    assert len(forward) >= 25, f"ссылок вперёд {len(forward)} < 25: детектор или корпус изменились"
    assert not failures, f"ссылок вперёд без маркера: {len(failures)}\n" + "\n".join(failures)


INV3_COUNT_COMMIT = "ece0f4b"  # круг 2 B03: ровно 25 ссылок вперёд (ADR 0004)


def test_inv_3_exact_count_on_commit_ece0f4b():
    """INV-3 (точный счёт на коммите B03): на ece0f4b через git show ровно 25 ссылок вперёд,
    все с маркером. Проверка на коммите, а не на HEAD: последующие задачи добавляют ссылки."""
    forward, failures = forward_report(INV3_COUNT_COMMIT, position=HIST_POS)
    print(f"\n{INV3_COUNT_COMMIT}: ссылок вперёд {len(forward)}")
    assert len(forward) == 25, f"на {INV3_COUNT_COMMIT} ссылок вперёд {len(forward)} != 25"
    assert not failures, "\n".join(failures)


def test_inv_3_control_pair_01_to_P1_cell78():
    """INV-3 (круг 2, контроль): в ячейке 78 лекции 01 голая ссылка «(см. П1)» детектируется как
    ссылка вперёд 01→П1 и помечена маркером «позже в курсе»."""
    nb = load_nb(notebook_path("01"))
    # ячейка ищется по содержимому, а не по индексу (V3 вставляет ячейки выше); должна быть ровно одна
    found = [c for c in nb["cells"] if "(см. П1" in cell_text(c)]
    assert len(found) == 1, f"ожидалась ровно одна ячейка 01 с «(см. П1», найдено {len(found)}"
    text = cell_text(found[0])
    cands = find_forward_candidates(text, "01")
    pairs = [(end, y) for end, (y, _) in cands.items()]
    hits = [end for end, y in pairs if y == "П1" and POS["П1"] > POS["01"]]
    assert hits, f"в ячейке 78 не найдена ссылка 01→П1; найдено: {pairs}; фрагмент: «{text[text.find('П1')-40:text.find('П1')+10]}»"
    assert any(MARKER in text[end:end + 40] for end in hits), "у ссылки 01→П1 (ячейка 78) нет маркера"


def test_inv_3_detector_finds_known_forward_links():
    """INV-3 (защита детектора): все известные из спеки ссылки вперёд найдены."""
    found = set()
    for num in ALL_NUMS:
        nb = load_nb(notebook_path(num))
        for cell in nb["cells"]:
            if cell.get("cell_type") == "markdown":
                for _, (y, _) in find_forward_candidates(cell_text(cell), num).items():
                    if POS.get(y, 0) > POS[num]:
                        found.add((num, y))
    missing = KNOWN_FORWARD - found
    assert not missing, f"известные ссылки вперёд не найдены детектором: {sorted(missing)}"


# ---------- INV-4 ----------

def plan_deps(num):
    """ENV-60: «Опирается на» занятия — ячейка 4 строки PLAN.md «| I.<num> |» (запись «I.01, I.02»; у лекций
    ячейки опор нет — пусто). С ENV-60 это единственное место опор: паспорт README убран (CLAUDE.md §3.3)."""
    rows = [l for l in read_text(PLAN).split("\n") if l.startswith(f"| I.{num} |")]
    assert len(rows) == 1, (num, rows)
    cells = [c.strip() for c in rows[0].strip().strip("|").split("|")]
    return [x.strip()[2:] for x in cells[4].split(",")] if num[0] == "П" else []


def test_inv_4_deps_only_backward_and_match_expected():
    """INV-4: «Опирается на» только назад (pos(dep) < pos(self)); набор зависимостей
    совпадает с эталоном из спеки. Лекции без поля проходят.
    ENV-60: канон опор — PLAN.md (строки «| I.ПN |»); в README занятия поля больше нет (детектор возврата)."""
    problems = []
    seen = {}
    for num in ALL_NUMS:
        text = read_text(CORPUS[num] / "README.md")
        assert not DEPS_RE.search(text), f"{num}: поле «Опирается на» вернулось в README занятия (ENV-60)"
        deps = plan_deps(num)
        if not deps:
            continue
        seen[num] = set(deps)
        for d in deps:
            if d not in CORPUS:
                problems.append(f"{num}: зависимость {d} не из корпуса")
            elif POS[d] >= POS[num]:
                problems.append(f"{num}: зависимость {d} не раньше занятия")
    for num, exp in DEPS_EXPECTED.items():
        assert seen.get(num) == exp, f"{num}: «Опирается на» {seen.get(num)} != эталон {exp}"
    assert not problems, "\n".join(problems)


# ---------- INV-5 ----------

NUM_TABLE_HEADER = "| Старый номер | Номер сейчас | Модуль | Позиция | Папка |"


def _numbering_rows():
    lines = read_text(NUMBERING).split("\n")
    h = lines.index(NUM_TABLE_HEADER)
    rows = []
    for line in lines[h + 2:]:
        if not line.startswith("|"):
            break
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        rows.append(cells)
    return rows


def test_inv_5_numbering_table_has_22_rows_and_old_numbers():
    """INV-5 (круг 2, по ревью B07a; B13-P5 — 23 строки, B13-P6 — 24): docs/NUMBERING.md — таблица из 24 строк,
    набор «Номер сейчас» равен корпусу (включая П5, П6 и П7); «Старый номер» совпадает с эталоном (у П5, П6, П7 — «—»)."""
    rows = _numbering_rows()
    assert len(rows) == 24, f"строк данных {len(rows)}, ожидалось 24"
    got = {r[1]: r[0] for r in rows}
    assert set(got) == set(CORPUS), f"«Номер сейчас» {sorted(got)} != корпус {sorted(CORPUS)}"
    mismatch = {n: (got[n], OLD_NUMBER_EXPECTED[n]) for n in CORPUS
                if got[n] != OLD_NUMBER_EXPECTED[n]}
    assert not mismatch, f"«Старый номер» расходится с эталоном (факт, эталон): {mismatch}"


def test_inv_5_module_position_folder_and_order():
    """INV-5: «Модуль» и «Позиция» совпадают с INV-1; «Папка» существует и начинается с номера;
    строки идут по возрастанию позиции."""
    rows = _numbering_rows()
    problems = []
    positions = []
    for r in rows:
        old, num, mod, pos, folder = r
        folder_name = folder.strip("`")
        if num not in CORPUS:
            problems.append(f"{num}: нет в корпусе")
            continue
        if MODULE_OF.get(num) != mod:
            problems.append(f"{num}: модуль {mod} != {MODULE_OF.get(num)}")
        if str(POS[num]) != pos:
            problems.append(f"{num}: позиция {pos} != {POS[num]}")
        if CORPUS[num].name != folder_name:
            problems.append(f"{num}: папка «{folder_name}» != «{CORPUS[num].name}»")
        if not (COURSE / folder_name).is_dir():
            problems.append(f"{num}: папки «{folder_name}» нет")
        positions.append(int(pos))
    assert positions == sorted(positions) and positions == list(range(1, 25)), (  # B13-P6: 1…24
        f"позиции не 1…24 по возрастанию: {positions}"
    )
    assert not problems, "\n".join(problems)


def test_inv_5_course_readme_links_numbering():
    """INV-5 (ENV-56a, смена ожидаемого состояния): ссылка на внутренний документ docs/NUMBERING.md
    из README курса удалена — читателю карта старых номеров не нужна. Сам документ и его таблица
    остаются (проверка выше): карта старых номеров — внутренняя документация."""
    assert "docs/NUMBERING.md" not in read_text(COURSE_README), "в README курса осталась ссылка на docs/NUMBERING.md"


# ---------- INV-6 ----------

def test_inv_6_b01_b02_green():
    """INV-6: pytest tests/test_B01.py tests/test_B02.py зелёный без изменений."""
    r = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "tests/test_B01.py", "tests/test_B02.py"],
        cwd=ROOT, capture_output=True, text=True, timeout=540,
    )
    tail = "\n".join(r.stdout.splitlines()[-25:])
    assert r.returncode == 0, f"test_B01/test_B02 упали (код {r.returncode}):\n{tail}\n{r.stderr[-1500:]}"


def test_inv_6_build_site_exit_zero(built_site):
    """INV-6: python site/build_site.py возвращает 0."""
    r = built_site.proc
    assert r.returncode == 0, f"build_site код {r.returncode}\nstdout:{r.stdout[-1500:]}\nstderr:{r.stderr[-1500:]}"


def test_inv_6_root_readme_pointer_without_sequence():
    """INV-6: корневой README указывает на карту прохождения в README курса и не содержит
    строки-последовательности и кодов модулей M1…M7 (ENV-56a)."""
    text = read_text(ROOT_README)
    assert "Карта прохождения" in text, "в корневом README нет указателя «Карта прохождения»"
    bad = ROOT_SEQ_LINE_RE.findall(text)
    assert not bad, f"в корневом README есть строка-последовательность: {bad}"
    assert not re.search(r"\bM[1-7]\b", text), f"в корневом README остались коды модулей: {re.findall(r'\bM[1-7]\b', text)}"
    assert "1. Дизайн и анализ экспериментов" in text, "корневой README не ссылается на курс"


def test_inv_6_adr_0004_exists_with_required_terms():
    """INV-6: docs/decisions/0004-learning-order.md существует и содержит M1, M7, «позже в курсе»,
    «ADR 0003», «_INDEX»."""
    assert ADR4.exists(), "нет docs/decisions/0004-learning-order.md"
    text = read_text(ADR4)
    for term in ["M1", "M7", MARKER, "ADR 0003", "_INDEX"]:
        assert term in text, f"в ADR 0004 нет «{term}»"


# ---------- INV-7 ----------

def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT,
                          capture_output=True, check=True).stdout


def _git_nb(parent_rev, rel):
    raw = _git("show", f"{parent_rev}:{rel}")
    return json.loads(raw.decode("utf-8"))


def _allowed_inv7(text_adr):
    """Блок <!-- INV7-ALLOW ... --> в ADR 0004: строки вида «путь | индекс ячейки»."""
    m = re.search(r"<!--\s*INV7-ALLOW(.*?)-->", text_adr, re.S)
    if not m:
        return set()
    out = set()
    for line in m.group(1).splitlines():
        mm = re.search(r"(\S.*?)\s*[|:]\s*(\d+)\s*$", line.strip())
        if mm:
            out.add((mm.group(1).strip(), int(mm.group(2))))
    return out


def _nav_free(text):
    return text.replace(", позже в курсе", "").replace(" позже в курсе", "")


def _word_changes(old, new):
    a, b = old.split(), new.split()
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    return sum(max(i2 - i1, j2 - j1) for tag, i1, i2, j1, j2 in sm.get_opcodes() if tag != "equal")


def b03_commits():
    """Коммиты с темой «B03:», от старого к новому (как _b01_commits в test_B01)."""
    log = _git("log", "--reverse", "--format=%H%x00%s").decode("utf-8").splitlines()
    return [line.split("\x00")[0] for line in log if line.split("\x00", 1)[1].startswith("B03:")]


def test_inv_7_notebooks_only_navigation_changes():
    """INV-7: каждый коммит с темой «B03:», менявший ноутбук Курса I, сравнивается с родителем
    (`h^:path` против `h:path`, не с рабочим деревом). Проверки: число ячеек, cell_type,
    outputs и source code-ячеек; в markdown-ячейках после удаления маркеров различие ≤ 6 слов
    (кроме явного списка INV7-ALLOW в ADR 0004). Ноутбуки должны быть затронуты хотя бы одним коммитом."""
    allowed = _allowed_inv7(read_text(ADR4)) if ADR4.exists() else set()
    num_of = {notebook_path(n).relative_to(ROOT).as_posix(): n for n in ALL_NUMS}
    commits = b03_commits()
    assert commits, "нет коммитов «B03:»"
    touched_nb = []
    problems = []
    for h in commits:
        files = _git("show", "--name-only", "--no-renames", "--format=", h).decode("utf-8").split("\n")
        for rel in (f for f in files if f in num_of):
            touched_nb.append((h[:7], rel))
            num = num_of[rel]
            old = _git_nb(f"{h}^", rel)
            new = _git_nb(h, rel)
            oc, nc = old["cells"], new["cells"]
            if len(oc) != len(nc):
                problems.append(f"{h[:7]} {rel}: число ячеек {len(oc)} -> {len(nc)}")
                continue
            for i, (o, n) in enumerate(zip(oc, nc)):
                if o.get("cell_type") != n.get("cell_type"):
                    problems.append(f"{h[:7]} {rel} cell {i}: cell_type изменён")
                    continue
                if n["cell_type"] == "code":
                    if cell_text(o) != cell_text(n):
                        problems.append(f"{h[:7]} {rel} cell {i}: source code-ячейки изменён")
                    if o.get("outputs") != n.get("outputs"):
                        problems.append(f"{h[:7]} {rel} cell {i}: outputs изменены")
                elif n["cell_type"] == "markdown":
                    ot, nt = cell_text(o), cell_text(n)
                    if ot == nt:
                        continue
                    ch = _word_changes(ot, _nav_free(nt))
                    if ch > 6 and (rel, i) not in allowed and (num, i) not in allowed:
                        problems.append(f"{h[:7]} {rel} cell {i}: {ch} слов изменено (>6), не в INV7-ALLOW")
    print(f"\nкоммиты B03: {[c[:7] for c in commits]}; пары (коммит, ноутбук): {touched_nb}")
    assert touched_nb, "ни один коммит B03 не менял ноутбуки Курса I"
    assert not problems, "\n".join(problems)


def test_inv_7_changed_files_within_scope():
    """Границы B03: объединение файлов всех коммитов с темой «B03:» лежит в разрешённом наборе;
    PLAN.md и README курса не меняют строк таблиц (только добавлен раздел); код Курса II и
    tests/test_B01.py, tests/test_B02.py, site/ не тронуты."""
    log = _git("log", "--format=%H%x00%s").decode("utf-8").splitlines()
    b03 = [line.split("\x00")[0] for line in log if line.split("\x00", 1)[1].startswith("B03:")]
    assert any(h.startswith(B03_COMMIT) for h in b03), f"коммит {B03_COMMIT} не найден среди коммитов «B03:»: {b03}"
    files = set()
    for h in b03:
        out = _git("show", "--name-only", "--format=", h).decode("utf-8").split("\n")
        files.update(f for f in out if f.strip())

    accounting = [
        re.compile(r"^tests/test_B03\.py$"),
        re.compile(r"^tests/README\.md$"),
        re.compile(r"^reports/[^/]+-B03\.md$"),
        re.compile(r"^docs/PROGRESS\.md$"),
        re.compile(r"^IMPROVEMENT-BACKLOG\.md$"),
        re.compile(r"^specs/B03\.md$"),
    ]
    allowed_fixed = {
        f"{COURSE_DIR_NAME}/README.md", "PLAN.md", "README.md", "docs/NUMBERING.md",
        "docs/decisions/0004-learning-order.md",
    }
    corpus_nb = {notebook_path(n).relative_to(ROOT).as_posix() for n in ALL_NUMS}
    bad = [f for f in files
           if f not in allowed_fixed and f not in corpus_nb
           and not any(p.match(f) for p in accounting)]
    assert not bad, f"изменены неразрешённые файлы: {sorted(bad)}"

    # PLAN.md: изменения только в разделе Курса I, раздел Курса II не тронут.
    # Проверка историческая — по самому коммиту B03: ADR 0029 позже вынес Курс II
    # в отдельный репозиторий, и текущий PLAN.md намеренно изменился.
    plan_old = _git("show", f"{B03_PARENT}:PLAN.md").decode("utf-8")
    plan_new = _git("show", f"{B03_COMMIT}:PLAN.md").decode("utf-8")

    def course2(t):
        i = t.find("\n# Курс II")
        return t[i:] if i != -1 else None

    assert course2(plan_old) == course2(plan_new), "в PLAN.md изменён раздел Курса II"

    # README курса: таблицы не менялись — в коммите нет удалённых строк
    numstat = _git("show", "--numstat", "--format=", B03_COMMIT).decode("utf-8").splitlines()
    dels = {p[2]: int(p[1]) for p in (l.split("\t") for l in numstat) if len(p) == 3}
    for f in (f"{COURSE_DIR_NAME}/README.md", "PLAN.md"):
        assert dels.get(f, 0) == 0, f"в {f} удалены строки ({dels.get(f)}): таблицы должны остаться"
