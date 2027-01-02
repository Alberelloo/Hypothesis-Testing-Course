"""ENV-56a (specs/ENV-56.md, §A): README курса исходника под требования читателя.

Часть 56a — README исходника (курс, корневой, внутренние упоминания в README занятий) и завязанные
тесты. Экспорт/стенд (`export.py`, `_parse_blocks`) — 56b; линкчек экспорта и сайта, ENV-170…174
на читке — 56c. Здесь — то, что проверяется на исходнике:

- структура §A: `# Дизайн и анализ экспериментов` → `## Краткое описание` (**Целевая аудитория:** и **Формат:**
  по презентации, **Объём:** = `hours_canon.OBJEM_LINE`, следующая строка = `NORM_LINE`) → `## Пререквизиты`
  (ровно 3 строки по «Что нужно заранее» презентации) → `## Список материалов` (карта по Решению 3; README-PR:
  тематические таблицы заменены таблицами «Лекции»/«Практики» со стр. 2 презентации, тематическая карта и уровни —
  в Mermaid, часы — в PLAN.md);
- ENV-172 (исходник): README курса, корневой и README занятий не содержат ADR/спек/ревизий/задач,
  M1…M7, «Курс I», «скаффолд»;
- ENV-174 (карта): 7 тем с именами по спеке, 24 строки-ссылки с именами папок, уровни по Решению 3,
  параллельность названа, рекомендуемый порядок = PLAN.md, Mermaid-узлы = 24, `click … href` = папки;
- часы в таблицах = `hours_canon.HOURS` (Решение 3а);
- все относительные ссылки README курса и корневого README разрешаются в файл/каталог;
- ENV-60: паспорт `> **Курс:**` в README занятий исходника убран; канон часов/статуса/опор — PLAN.md
  (`test_env60_passport_removed_from_source_readmes`, сверка таблиц с PLAN.md — ниже).
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import hours_canon as hc  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
COURSE = ROOT / "1. Дизайн и анализ экспериментов"
README = COURSE / "README.md"
ROOT_README = ROOT / "README.md"
PLAN = ROOT / "PLAN.md"
DIR_RE = re.compile(r"^(\d\d|П\d)\. ")

THEMES = [   # PLAN-REG (ADR 0069): 6 модулей, короткие имена — как в PLAN.md/README
    "Основы A/B тестов", "Множественное тестирование гипотез", "Подробнее о компонентах тестов",
    "Последовательные дизайны", "Альтернативные дизайны", "Культура экспериментов",
]
BASE = ["01", "02", "П1", "04", "06", "07", "П2", "05", "03", "17", "П7"]
ADVANCED = ["08", "09", "10", "П4", "11", "12", "П3", "П5", "13", "П6", "14", "15", "16"]
# Опоры практик — канон PLAN.md (строки «| I.ПN |»), проверяется ниже через plan_deps().
DEPS = {
    "П1": ["01", "02"], "П2": ["02", "04", "П1"], "П3": ["02", "05", "06"], "П4": ["04", "07", "09", "П2"],
    "П5": ["13"], "П6": ["12"], "П7": ["02", "03", "04", "05", "06", "П2"],   # PLAN-REG: П5↔П6
}
# Регексы внутренних упоминаний. «спек»/«ревизи» — с левой границей слова: иначе ловят «раскрывает»,
# «эффективности», «Конспект» (04, 10, 16). Коды задач B../Q.. — не внутри латиницы/кириллицы.
INTERNAL_RX = [
    (r"\bADR\b", "ADR"), (r"\bENV-\d", "ENV-"), (r"(?<![А-Яа-яЁё])спек", "спеки"),
    (r"(?<![А-Яа-яЁё])ревизи", "ревизии"), (r"(?<![A-Za-zА-Яа-яЁё])B\d{2}\b", "B-задачи"),
    (r"(?<![A-Za-zА-Яа-яЁё])Q\d{2}\b", "Q-задачи"), (r"\bM[1-7]\b", "M1-M7"),
    (r"Курс\s+I\b", "Курс I"), (r"скаффолд", "скаффолд"),
]


def read(path):
    return Path(path).read_text(encoding="utf-8")


def text():
    return read(README)


def corpus():
    out = {}
    for p in sorted(COURSE.iterdir()):
        m = DIR_RE.match(p.name)
        if p.is_dir() and m:
            out[m.group(1)] = p
    return out


CORPUS = corpus()
ALL_NUMS = sorted(CORPUS, key=lambda n: (n[0] == "П", int(n[1:])))
H2 = re.compile(r"^## (.+)$", re.M)
H3 = re.compile(r"^### (.+)$", re.M)

# L01-01: отображаемое имя лекции 01 — «01. Бутстреп» (PLAN I.01), а имя папки/URL не менялось;
# ссылки таблиц и узлы карты показывают отображаемое имя, href ведёт в папку.
DISPLAY = {"01": "01. Бутстреп",
           "П2": "П2. Тестирование новой страницы чекаута. A/B-тест на z-тесте"}  # PLAN-REG В-6: имя П2


def display(num):
    return DISPLAY.get(num, CORPUS[num].name)


def split_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def section(name):
    """Текст раздела `## name` до следующего `## `."""
    t = text()
    s = t.index(f"## {name}\n")
    e = t.find("\n## ", s + 1)
    return t[s:e if e != -1 else len(t)]


def readme_tables(text):
    """[(заголовок, header, [[ячейки], …])] — таблицы `### Лекции` / `### Практики` раздела «Список материалов»
    (README-PR: таблицы со стр. 2 презентации заказчика)."""
    out, cur = [], None
    s = text.index("## Список материалов\n")
    e = text.find("\n## ", s + 1)
    for line in text[s:e if e != -1 else len(text)].splitlines():
        h = H3.match(line)
        if h:
            cur = [h.group(1).strip(), None, []]
            out.append(cur)
            continue
        if cur is None or not line.startswith("|"):
            continue
        cells = split_row(line)
        if cells[0] == "№":
            cur[1] = cells
        elif not all(re.fullmatch(r"-+", c) for c in cells):
            cur[2].append(cells)
    return [tuple(x) for x in out]


def material_tables():
    """Таблицы «Список материалов» README курса (в текущем формате — «Лекции» и «Практики»)."""
    return readme_tables(text())


def theme_card(text):
    """[(тема, [номера])] — семь subgraph'ов Mermaid-карты «Списка материалов» в порядке следования.
    Тематическая карта после README-PR живёт только в Mermaid (таблицы — по занятиям, со стр. 2 презентации)."""
    s = text.index("```mermaid\n") + len("```mermaid\n")
    block = text[s:text.index("\n```", s)]
    out, cur = [], None
    for line in block.splitlines():
        m = re.match(r'^\s*subgraph\s+\w+\["(.+?)"\]\s*$', line)
        if m:
            cur = (m.group(1), [])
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


PRESENTATION = ROOT / "docs" / "design" / "course-presentation.md"


def presentation_tables():
    """Таблицы стр. 2 презентации заказчика: (лекции, практики) — [[№, название, цель и умения, термины], …]."""
    lec, prac, cur = [], [], None
    for line in read(PRESENTATION).splitlines():
        if line.strip() == "### Лекции":
            cur = lec
            continue
        if line.strip() == "### Практики":
            cur = prac
            continue
        if cur is not None and line.startswith("|"):
            cells = split_row(line)
            if cells[0].isdigit():
                cur.append(cells)
    return lec, prac


def plan_order():
    """Плоский порядок PLAN.md (раздел Курса I): токены строк «→» под «### M<k> · …»."""
    t = read(PLAN)
    s = t.index("# Курс I ·")
    e = t.index("# Курс II ·")
    out = []
    for ln in t[s:e].splitlines():
        if "→" in ln and re.fullmatch(r"(\d\d|П\d)( → (\d\d|П\d))+", ln.strip()):
            out += [x.strip() for x in ln.strip().split("→")]
    return out


def strip_passports(t):
    """До ENV-60 убирала строки паспорта; паспорт убран из исходника — функция оставлена как защитный
    фильтр (для ревизий) и детекторов: на текущем дереве она ничего не вырезает."""
    return "\n".join(l for l in t.splitlines() if not l.startswith("> **Курс:**"))


def passport(num):
    """Строка паспорта README занятия или «» (ENV-60: всегда «», детектор возврата)."""
    return next((l for l in read(CORPUS[num] / "README.md").splitlines() if l.startswith("> **Курс:**")), "")


def plan_row(num):
    """Строка PLAN.md «| I.<num> |» -> список ячеек (теория: Время — ячейка 4; практика: Время — 3,
    «Опирается на» — 4). С ENV-60 — единственный источник часов/статуса/опор занятия."""
    rows = [l for l in read(PLAN).splitlines() if l.startswith(f"| I.{num} |")]
    assert len(rows) == 1, (num, rows)
    return [c.strip() for c in rows[0].strip().strip("|").split("|")]


def plan_deps(num):
    return [x.strip()[2:] for x in plan_row(num)[4].split(",")] if num[0] == "П" else []


def plan_hours(num):
    return float(plan_row(num)[3] if num[0] == "П" else plan_row(num)[4])


def mermaid_block():
    t = text()
    s = t.index("```mermaid\n") + len("```mermaid\n")
    return t[s:t.index("\n```", s)]


# ---------------------------------------------------------------- структура §A

def test_env56_structure_h1_and_h2_in_order():
    t = text()
    assert t.splitlines()[0] == "# Дизайн и анализ экспериментов", t.splitlines()[0]
    h2 = H2.findall(t)
    assert h2 == ["Краткое описание", "Пререквизиты", "Список материалов"], h2


def test_env56_brief_format_objem_norm_lines():
    sec = section("Краткое описание")
    lines = sec.splitlines()
    assert "A/B" in sec and len(sec.strip()) > 0
    aud = [l for l in lines if l.startswith("**Целевая аудитория:**")]
    assert len(aud) == 1, aud
    for phrase in ("начинающие аналитики", "data scientists", "планировать и проводить A/B-тесты",
                   "практикующие специалисты", "подтянуть или углубить понимание методов"):
        assert phrase.casefold() in aud[0].casefold(), f"в «Целевой аудитории» нет «{phrase}»: {aud[0]}"
    fmt = [l for l in lines if l.startswith("**Формат:**")]
    assert len(fmt) == 1, fmt
    for word in ("Jupyter", "Python"):
        assert word.casefold() in fmt[0].casefold(), f"в «Формат» нет «{word}»: {fmt[0]}"
    objem = [l for l in lines if l.startswith("**Объём:**")]
    assert objem == [hc.OBJEM_LINE], objem
    i = lines.index(hc.OBJEM_LINE)
    assert lines[i + 1] == hc.NORM_LINE, lines[i + 1]
    for rx, name in INTERNAL_RX:
        assert not re.search(rx, sec), f"в «Кратком описании» внутреннее упоминание {name}"
    assert "первой частью" not in sec and "Статусы" not in sec and "Статус" not in sec


def test_env56_course_is_standalone_not_course_one():
    assert not re.search(r"Курс\w*\s+I\b", strip_passports(text())), "README курса называет курс «Курс I»"


# ---------------------------------------------------------------- ENV-172 (исходник)

@pytest.mark.parametrize("rx,name", INTERNAL_RX, ids=[n for _, n in INTERNAL_RX])
def test_env172_no_internals_in_course_readme(rx, name):
    assert not re.search(rx, strip_passports(text())), f"в README курса внутреннее упоминание «{name}»"


@pytest.mark.parametrize("rx,name", INTERNAL_RX, ids=[n for _, n in INTERNAL_RX])
def test_env172_no_internals_in_root_readme(rx, name):
    assert not re.search(rx, strip_passports(read(ROOT_README))), f"в корневом README внутреннее упоминание «{name}»"


@pytest.mark.parametrize("num", ALL_NUMS)
def test_env172_no_internals_in_lesson_readme_outside_passport(num):
    t = read(CORPUS[num] / "README.md")
    body = strip_passports(t)
    bad = [name for rx, name in INTERNAL_RX if re.search(rx, body)]
    # В README занятий «M2»/«M3» и т.п. в тексте — не код модуля, а, например, метка сценария; для
    # занятий проверяем только ADR/ENV/спек/ревизии/задачи/скаффолд/«Курс I», коды модулей — по
    # заголовкам «### M<k> ·» и «модул M<k>».
    bad = [b for b in bad if b != "M1..M7"]
    assert not bad, f"{num}: внутренние упоминания {bad}"
    assert not re.search(r"^#{2,3} M[1-7]\b|\bмодул\w* M[1-7]\b", body, re.M | re.I), f"{num}: код модуля в README занятия"


def test_env60_passport_removed_from_source_readmes():
    """ENV-60: паспорт `> **Курс:**` убран из README занятий исходника (решение формана по ENV-56:
    канон часов/статуса/опор переезжает в PLAN.md; детектор возврата паспорта — красный)."""
    for num in ALL_NUMS:
        assert passport(num) == "", f"{num}: паспорт вернулся в README: {passport(num)}"
        t = read(CORPUS[num] / "README.md")
        for mark in ("**Курс:**", "**Время:**", "**Статус:**", "**Мини-блок:**", "**Опирается на:**"):
            assert mark not in t, f"{num}: в README занятия остался «{mark}»"
        assert plan_row(num)[-1] == "✅", f"{num}: статус PLAN.md {plan_row(num)[-1]!r}"
    assert "**Статус:**" not in text() and "Статусы:" not in text(), "в README курса остался статус"


# ---------------------------------------------------------------- пререквизиты

def test_env56_prereqs_exactly_three_rows():
    sec = section("Пререквизиты")
    rows = [split_row(l) for l in sec.splitlines() if l.startswith("|")]
    header = rows[0]
    assert header == ["Что нужно", "Где используется", "Где подтянуть"], header
    data = [r for r in rows[1:] if not all(re.fullmatch(r"-+", c) for c in r)]
    assert len(data) == 3, data
    keys = ["статистик", "матанализ", "Python"]
    for r, k in zip(data, keys):
        assert k.casefold() in r[0].casefold(), (r, k)
    # README-PR: требования — по презентации заказчика («Что нужно заранее»).
    stats = data[0][0].casefold()
    for phrase in ("мер тенденции", "распределени", "статистических критериев"):
        assert phrase in stats, (data[0][0], phrase)
    math = data[1][0].casefold()
    for phrase in ("высшей математики", "интеграл", "другой аппарат"):
        assert phrase in math, (data[1][0], phrase)
    assert "Python" in data[2][0] and "numpy" in " ".join(data[2]) and "pandas" in " ".join(data[2])
    for gone in ("Случайные процессы", "Основы ML", "Difference-in-Differences", "Базовый байес", "Курс II"):
        assert gone not in sec, f"в пререквизитах осталась строка «{gone}»"


def test_env56_prereq_usage_numbers_exist_in_corpus():
    sec = section("Пререквизиты")
    for n in re.findall(r"(?<![\wА-Яа-яЁё])(\d\d|П\d)(?![\wА-Яа-яЁё])", sec):
        assert n in CORPUS, f"в пререквизитах несуществующий номер {n}"


# ---------------------------------------------------------------- ENV-174 (карта)

def test_env174_seven_themes_without_module_codes():
    names = [t for t, _ in theme_card(text())]
    assert names == THEMES, names
    assert not re.search(r"^### M\d", text(), re.M), "в заголовках карты остались коды модулей"


PRAC_TITLE_V6 = {"П2": "Тестирование новой страницы чекаута. A/B-тест на z-тесте"}


def test_env174_tables_match_presentation_and_folder_links():
    """README-PR: вместо семи тематических таблиц — «Лекции» (17) и «Практики» (7) со стр. 2 презентации;
    «Цель и умения» и «Термины» — дословно из презентации, ссылки ведут в папки всех 24 занятий."""
    lec_pres, prac_pres = presentation_tables()
    # PLAN-REG: в README курса практики перенумерованы (П5 ↔ П6); строки презентации идут по старым
    # номерам — сопоставляем по новому порядку номеров: 1,2,3,4, през-6 (Байес), през-5 (кластеры), 7.
    prac_pres = [prac_pres[i] for i in (0, 1, 2, 3, 5, 4, 6)]
    assert len(lec_pres) == 17 and len(prac_pres) == 7
    tables = material_tables()
    assert [t for t, _, _ in tables] == ["Лекции", "Практики"], [t for t, _, _ in tables]
    (lec_name, lec_head, lec_rows), (prac_name, prac_head, prac_rows) = tables
    assert lec_head == ["№", "Лекция", "Цель и умения", "Термины"], lec_head
    assert prac_head == ["№", "Практика", "Цель и умения", "Термины"], prac_head
    assert len(lec_rows) == 17 and len(prac_rows) == 7
    seen = []
    for r, p in zip(lec_rows, lec_pres):
        num, link, goal, terms = r
        assert len(r) == 4 and num == p[0], (r, p[0])
        assert link == f"[{display(num)}](<{CORPUS[num].name}/>)", (num, link)
        assert goal == p[2] and terms == p[3], (num, goal[:60], p[2][:60])
        seen.append(num)
    for i, (r, p) in enumerate(zip(prac_rows, prac_pres)):
        num, link, goal, terms = r
        pnum = "П" + str(i + 1)
        assert len(r) == 4 and num == str(i + 1), (r, i + 1)
        title = PRAC_TITLE_V6.get(pnum, p[1])     # В-6 PLAN-REG: П2 — «… A/B-тест на z-тесте»
        assert link == f"[{title}](<{CORPUS[pnum].name}/>)", (pnum, link)
        assert goal == p[2] and terms == p[3], (pnum, goal[:60], p[2][:60])
        seen.append(pnum)
    assert sorted(seen) == sorted(ALL_NUMS) and len(set(seen)) == 24, seen
    assert set(BASE) | set(ADVANCED) == set(ALL_NUMS) and not set(BASE) & set(ADVANCED)


def test_env174_theme_card_follows_plan_order_within_theme():
    """Тематическая группировка осталась в Mermaid-карте: порядок узлов внутри subgraph — рекомендуемый
    (PLAN.md), а плоский порядок карты равен строке «Рекомендуемый порядок»."""
    order = plan_order()
    card = theme_card(text())
    assert len(card) == 6 and sum(len(ns) for _, ns in card) == 24, card
    pos = {n: i for i, n in enumerate(order)}
    for theme, nums in card:
        ps = [pos[n] for n in nums]
        assert ps == sorted(ps), f"узлы темы не в рекомендуемом порядке: {nums}"
    assert [n for _, nums in card for n in nums] == order
    # уровни — классы Mermaid (base/adv) — уже проверены test_env174_mermaid…; часы канона — в PLAN.md
    for num in ALL_NUMS:
        assert plan_hours(num) == pytest.approx(hc.HOURS[num]), (num, plan_hours(num), hc.HOURS[num])


def test_env174_recommended_order_line_equals_plan():
    rec = [l for l in text().splitlines() if l.startswith("Рекомендуемый порядок:")]
    assert len(rec) == 1, rec
    tokens = [x.strip() for x in rec[0].split(":", 1)[1].strip().split("→")]
    assert tokens == plan_order(), (tokens, plan_order())
    assert len(tokens) == 24 and set(tokens) == set(ALL_NUMS)


def test_env174_route_linear_and_culture_last():
    sec = section("Список материалов")
    assert "Рекомендуемый порядок: 01 → 02 → П1 → 04 → 08 → П2 → 05 → 03 → 06 → 07 → П3 → 09 → 10 → П4 → 11 → 13 → П5 → 14 → 15 → 12 → П6 → 16 → 17 → П7" in sec
    assert re.search(r"Культура экспериментов.{0,80}последн", sec, re.S | re.I), "«Культура экспериментов» не объявлена последней"
    order = plan_order()
    assert order == ["01", "02", "П1", "04", "08", "П2", "05", "03", "06", "07", "П3", "09", "10", "П4",
                     "11", "13", "П5", "14", "15", "12", "П6", "16", "17", "П7"]
    assert order[-3:] == ["16", "17", "П7"], order[-3:]


def test_env174_mermaid_flowchart_lr_24_nodes_click_folders_and_levels():
    block = mermaid_block()
    assert block.lstrip().startswith("flowchart LR"), block[:40]
    nodes = dict(re.findall(r'^\s*(n\w+)\["([^"]+)"\]\s*$', block, re.M))
    assert len(nodes) == 24, nodes
    by_name = {v: k for k, v in nodes.items()}
    assert set(by_name) == {display(n) for n in ALL_NUMS}, set(by_name) ^ {display(n) for n in ALL_NUMS}
    clicks = dict(re.findall(r'^\s*click (n\w+) href "([^"]+)"\s*$', block, re.M))
    assert len(clicks) == 24, clicks
    for node, href in clicks.items():
        assert node in nodes, f"click на неизвестный узел {node}"
        assert href.endswith("/"), href
        assert (COURSE / href).is_dir(), f"click ведёт не в папку занятия: {href}"
        num = re.match(r"^(\d\d|П\d)", nodes[node]).group(1)   # L01-01: подпись узла — отображаемое имя
        assert href.rstrip("/") == CORPUS[num].name, (node, nodes[node], href)
    assert block.count("subgraph") == 6, block.count("subgraph")
    for theme in THEMES:
        assert f'"{theme}"' in block, f"в Mermaid нет темы «{theme}»"
    base_cls = re.search(r"^\s*class ([\w,]+) base\s*$", block, re.M)
    adv_cls = re.search(r"^\s*class ([\w,]+) adv\s*$", block, re.M)
    assert base_cls and adv_cls, "нет классов base/adv"
    base_def = re.search(r"^\s*classDef base ([^\n]*)$", block, re.M)
    adv_def = re.search(r"^\s*classDef adv ([^\n]*)$", block, re.M)
    assert base_def and adv_def, "нет classDef base/adv"
    assert "dasharray" in adv_def.group(1) and "dasharray" not in base_def.group(1), (base_def.group(1), adv_def.group(1))
    base_nodes = set(base_cls.group(1).split(","))
    adv_nodes = set(adv_cls.group(1).split(","))
    assert not base_nodes & adv_nodes and base_nodes | adv_nodes == set(nodes), (base_nodes ^ adv_nodes, set(nodes))
    name_to_num = {display(n): n for n in ALL_NUMS}
    assert {name_to_num[nodes[k]] for k in base_nodes} == set(BASE), base_nodes
    assert {name_to_num[nodes[k]] for k in adv_nodes} == set(ADVANCED), adv_nodes


def test_env174_mermaid_edges_follow_order_and_practice_deps():
    """Рёбра — порядок внутри тем (цепочки) и опоры практик: у каждого семинара есть входящее ребро
    от каждой опоры (напрямую или через цепочку внутри своей темы)."""
    block = mermaid_block()
    nodes = dict(re.findall(r'^\s*(n\w+)\["([^"]+)"\]\s*$', block, re.M))
    num_of = {k: re.match(r"^(\d\d|П\d)", v).group(1) for k, v in nodes.items()}
    node_of = {v: k for k, v in num_of.items()}
    edges = set()
    for chain in re.findall(r"^\s*((?:n\w+ *(?:-->|-\.->|---|-\.-) *)+n\w+)\s*$", block, re.M):
        parts = [p.strip() for p in re.split(r"-->|-\.->|---|-\.-", chain)]
        for a, b in zip(parts, parts[1:]):
            edges.add((a, b))
    order = plan_order()
    # внутри тем: последовательные занятия темы (узлы subgraph'а) соединены
    for _theme, nums in theme_card(text()):
        for a, b in zip(nums, nums[1:]):
            assert (node_of[a], node_of[b]) in edges, f"нет ребра {a} → {b}"
    # опоры практик: от каждой опоры достижим семинар по рёбрам
    adj = {}
    for a, b in edges:
        adj.setdefault(a, set()).add(b)

    def reachable(src):
        seen, stack = set(), [src]
        while stack:
            x = stack.pop()
            for y in adj.get(x, ()):
                if y not in seen:
                    seen.add(y)
                    stack.append(y)
        return seen

    for p, deps in DEPS.items():
        for d in deps:
            assert node_of[p] in reachable(node_of[d]), f"{p} недостижим из опоры {d}"


# ---------------------------------------------------------------- ссылки

LINK_RE = re.compile(r"\]\(<([^>]+)>\)|\]\(([^)\s]+)\)")


@pytest.mark.parametrize("path", [README, ROOT_README], ids=["course", "root"])
def test_env56_relative_links_resolve(path):
    t = read(path)
    links = [a or b for a, b in LINK_RE.findall(t)]
    rel = [l for l in links if not re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", l) and not l.startswith("#")]
    assert len(rel) >= (25 if path == README else 3), f"в README курса ожидалось 25 относительных ссылок: {rel}"
    for l in rel:
        target = (path.parent / l.split("#")[0]).resolve()
        assert target.exists(), f"{path.name}: битая ссылка {l!r}"
        assert target.is_relative_to(ROOT.resolve()), f"ссылка вне корня: {l!r}"
    if path == README:
        folders = {l for l in rel if re.match(r"^(\d\d|П\d)\. ", l)}
        assert len(folders) == 24, f"ссылок на папки занятий: {len(folders)}"


def test_env56_bank_link_present_and_resolves():
    assert "Разминки: [банк закрытых вопросов](bank/index.md)" in text()
    assert (COURSE / "bank" / "index.md").is_file()


def test_env56_no_numbering_link_no_module_zero_no_status_legend():
    t = text()
    assert "docs/NUMBERING.md" not in t
    assert "Модуль 0" not in t
    assert "Статусы:" not in t
    assert "Мини-блок" not in t


# ---------------------------------------------------------------- корневой README

def test_env56_root_readme_points_to_map_without_modules():
    t = read(ROOT_README)
    assert "Карта прохождения" in t
    assert not re.search(r"\bM[1-7]\b", t)
    assert "Статусы:" not in t
    assert "[PLAN.md](PLAN.md)" in t
