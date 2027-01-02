"""Тесты B02: один источник правды (статусы, часы, «опирается на»).

Инварианты INV-1…INV-7 из specs/B02.md. Парсинг общий (хелперы ниже),
все тесты по корпусу Курса I (22 занятия, с П7 по B07a), а не по одному файлу.
"""
import glob
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import hours_canon  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
COURSE = ROOT / "1. Дизайн и анализ экспериментов"
PLAN = ROOT / "PLAN.md"
COURSE_README = COURSE / "README.md"

LECTURES = [f"{i:02d}" for i in range(1, 18)]
SEMINARS = ["П1", "П2", "П3", "П4", "П5", "П6", "П7"]  # П7 — B07a (ADR 0008); П5 — B13-P5 (ADR 0031); П6 — B13-P6 (ADR 0032)
ALL_NUMS = LECTURES + SEMINARS

# B29: смена ожидаемого состояния (ADR 0007, ревизия B29) — часы берутся из hours_canon.
# Эталон: целевая таблица из specs/B02.md. num -> (ключ в «Теме», статус, часы, «опирается на»)
TARGET = {
    "01": ("Бутстреп", "✅", hours_canon.HOURS["01"], []),  # L01-01: тема в PLAN — «Бутстреп»
    "02": ("Введение", "✅", hours_canon.HOURS["02"], []),
    "03": ("Метрики", "✅", hours_canon.HOURS["03"], []),
    "04": ("Множественное", "✅", hours_canon.HOURS["04"], []),
    "05": ("ускорения", "✅", hours_canon.HOURS["05"], []),
    "06": ("размер выборки", "✅", hours_canon.HOURS["06"], []),
    "07": ("малой мощности", "✅", hours_canon.HOURS["07"], []),
    "08": ("Графическое", "✅", hours_canon.HOURS["08"], []),
    "09": ("Последовательное", "✅", hours_canon.HOURS["09"], []),
    "10": ("Futility", "✅", hours_canon.HOURS["10"], []),
    "11": ("Switchback", "✅", hours_canon.HOURS["11"], []),
    "12": ("Кластерные", "✅", hours_canon.HOURS["12"], []),
    "13": ("Байесовские", "✅", hours_canon.HOURS["13"], []),
    "14": ("бандиты", "✅", hours_canon.HOURS["14"], []),
    "15": ("Interleaving", "✅", hours_canon.HOURS["15"], []),
    "16": ("Мета-анализ", "✅", hours_canon.HOURS["16"], []),
    "17": ("в компаниях", "✅", hours_canon.HOURS["17"], []),
    "П1": ("ЦПТ", "✅", hours_canon.HOURS["П1"], ["01", "02"]),
    "П2": ("чекаут", "✅", hours_canon.HOURS["П2"], ["02", "04", "П1"]),
    "П3": ("оффлайн", "✅", hours_canon.HOURS["П3"], ["02", "05", "06"]),
    "П4": ("Последовательное", "✅", hours_canon.HOURS["П4"], ["04", "07", "09", "П2"]),
    "П5": ("Байесовские", "✅", hours_canon.HOURS["П5"], ["13"]),  # PLAN-REG: П5 = Байес (была П6), опора 13
    "П6": ("Кластерные", "✅", hours_canon.HOURS["П6"], ["12"]),  # PLAN-REG: П6 = кластеры (была П5), опора 12
    "П7": ("Финальный", "✅", hours_canon.HOURS["П7"], ["02", "03", "04", "05", "06", "П2"]),
}

# Исключение из INV-4, захардкоженное по спеке: П1 → 02 (по номеру в тексте П1 не упоминается).
# PF-3-4: П3 → 06 — опора по билету (ticket_lecture = "06"); в теле старого /2-ноутбука 06 не упоминается.
BODY_MENTION_EXCEPTIONS = {("П1", "02"), ("П3", "06")}

STATUS_EMOJI_RE = re.compile(r"(✅|🛠|🚧)")
TIME_RE = re.compile(r"\*\*Время:\*\*\s*([\d.]+)\s*ч")
STATUS_RE = re.compile(r"\*\*Статус:\*\*\s*(✅|🛠|🚧)")
DEPS_RE = re.compile(r"\*\*Опирается на:\*\*\s*([^·\n]+?)\s*(?:·|$)", re.M)
DIR_RE = re.compile(r"^(\d\d|П\d)\. ")
H1_RE = re.compile(r"^# (\d\d|П\d)\. ", re.M)


# ---------- общий парсинг (спека, раздел «Инварианты для тестов», общий парсинг) ----------

def read(path):
    return Path(path).read_text(encoding="utf-8")


def corpus():
    """Номер занятия -> путь к папке. Корпус: подпапки с именем ^(\\d\\d|П\\d)\\. ."""
    out = {}
    for p in sorted(COURSE.iterdir()):
        m = DIR_RE.match(p.name)
        if p.is_dir() and m:
            out[m.group(1)] = p
    return out


CORPUS = corpus()


def nb_path(folder):
    lec = folder / "lecture.ipynb"
    return lec if lec.exists() else folder / "practice.ipynb"


def cell_text(cell):
    src = cell.get("source", "")
    return "".join(src) if isinstance(src, list) else src


def nb_cells(folder):
    return json.loads(read(nb_path(folder)))["cells"]


def passport_line(text):
    for line in text.splitlines():
        if line.startswith("> **Курс:**"):
            return line
    return None


def nb_passport_line(text):
    for line in text.splitlines():
        if line.startswith("> **"):
            return line
    return None


def fields(line):
    """Время, статус, «опирается на» из строки паспорта. None, если поля нет."""
    out = {"time": None, "status": None, "deps": None}
    if line is None:
        return out
    m = TIME_RE.search(line)
    if m:
        out["time"] = float(m.group(1))
    m = STATUS_RE.search(line)
    if m:
        out["status"] = m.group(1)
    m = DEPS_RE.search(line)
    if m:
        out["deps"] = [x.strip() for x in m.group(1).split(",") if x.strip()]
    return out


def split_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def course_readme_rows():
    """Строки таблиц README курса (README-PR: «Лекции»/«Практики» со стр. 2 презентации):
    [(num, {заголовок: значение})]; номера практик 1…7 → «П1»…«П7»."""
    rows, header, table = [], None, None
    for line in read(COURSE_README).splitlines():
        if line.startswith("### "):
            table, header = line[4:].strip(), None
            continue
        if not line.startswith("|"):
            continue
        cells = split_row(line)
        if cells and cells[0] == "№":
            header = cells
            continue
        if cells and header and re.fullmatch(r"\d\d|\d", cells[0]):
            num = cells[0] if len(cells[0]) == 2 else "П" + cells[0]
            rows.append((num, dict(zip(header, cells))))
    return rows


def plan_course1_rows():
    """Строки PLAN.md между «# Курс I ·» и «# Курс II ·»: [(num, {заголовок: значение, '_table': ...})]."""
    text = read(PLAN)
    section = text[text.index("# Курс I ·"):text.index("# Курс II ·")]
    rows, header = [], None
    for line in section.splitlines():
        if not line.startswith("|"):
            continue
        cells = split_row(line)
        if cells and cells[0] == "№":
            header = cells
            continue
        m = re.match(r"^\| *I\.(\d\d|П\d) *\|", line)
        if m and header:
            row = dict(zip(header, cells))
            row["_table"] = "theory" if "Мини-блок" in header else "practice"
            rows.append((m.group(1), row))
    return rows


def strip_i_prefix(items):
    return [x[2:] if x.startswith("I.") else x for x in items]


def sources_for(num):
    """Значения полей по всем источникам, где поле есть. Возвращает dict источник -> fields-словарь.

    ENV-56a: README курса больше не несёт статуса (колонка «Статус» убрана из таблиц материалов).
    ENV-60: паспорт `> **Курс:**` убран из README занятий — строка «README занятия» всегда без полей
    (детектор возврата паспорта — `test_inv_2_no_passport_in_lesson_readme`); канон часов, статуса и опор —
    PLAN.md, «Опирается на» практик в README курса — колонка таблицы (у лекций пустая ячейка = поля нет);
    шапка ноутбука семинара — вторая копия, сверяется с PLAN.md."""
    folder = CORPUS[num]
    out = {}
    out["README занятия"] = fields(passport_line(read(folder / "README.md")))
    # README-PR: таблицы README курса заменены на «Лекции»/«Практики» со стр. 2 презентации — часов, статуса и
    # опор по занятиям там больше нет (канон — PLAN.md); копии остаются у PLAN.md и шапок ноутбуков семинаров.
    for n, row in plan_course1_rows():
        if n == num:
            out["PLAN.md"] = {
                "time": float(row["Время (ч)"]),
                "status": STATUS_EMOJI_RE.search(row["Статус"]).group(1),
                "deps": strip_i_prefix([x.strip() for x in row["Опирается на"].split(",")])
                if "Опирается на" in row else None,
            }
    out["шапка ноутбука"] = fields(nb_passport_line(cell_text(nb_cells(folder)[0])))
    return out


def canonical(items):
    """Лекции по возрастанию номера, затем семинары по возрастанию номера."""
    return sorted(items, key=lambda s: (s.startswith("П"), int(s.lstrip("П"))))


# ---------- тесты ----------

def test_corpus_has_21_lectures_and_seminars():
    """Предусловие корпуса: число занятий равно канону часов (B13-P6: 24 = 17 + 7 семинаров) и совпадение с эталоном."""
    # B13-P5: смена ожидаемого состояния — литерал 22 заменён на len(hours_canon.PAIRS)
    assert len(CORPUS) == len(hours_canon.PAIRS), (
        f"папок с номером: {len(CORPUS)}, ожидалось {len(hours_canon.PAIRS)}: {sorted(CORPUS)}")
    assert set(CORPUS) == set(ALL_NUMS)


# INV-1 (структурный): номер в имени папки, H1 README, H1 ноутбука совпадают; есть строка в README курса и PLAN.md Курса I.

@pytest.mark.parametrize("num", ALL_NUMS)
def test_inv_1_number_consistent_across_sources(num):
    folder = CORPUS[num]
    folder_num = DIR_RE.match(folder.name).group(1)
    readme_h1 = H1_RE.search(read(folder / "README.md"))
    nb_h1 = H1_RE.search(cell_text(nb_cells(folder)[0]))
    assert folder_num == num
    assert readme_h1 and readme_h1.group(1) == num, f"H1 README: {readme_h1 and readme_h1.group(0)}"
    assert nb_h1 and nb_h1.group(1) == num, f"H1 ноутбука: {nb_h1 and nb_h1.group(0)}"
    assert num in [n for n, _ in course_readme_rows()], "нет строки с номером в README курса"
    assert num in [n for n, _ in plan_course1_rows()], "нет строки с номером в PLAN.md Курса I"


def test_inv_1_no_duplicate_numbers_in_tables():
    course_nums = [n for n, _ in course_readme_rows()]
    assert sorted(course_nums) == sorted(ALL_NUMS), f"README курса: {course_nums}"
    plan_nums = [n for n, _ in plan_course1_rows()]
    assert len(plan_nums) == len(set(plan_nums)), f"дубли в PLAN.md: {plan_nums}"
    assert set(ALL_NUMS) <= set(plan_nums)


def test_inv_1_course_readme_tables_have_no_status_column():
    """README-PR: в README курса — таблицы «Лекции»/«Практики» со стр. 2 презентации (№ | Лекция/Практика |
    Цель и умения | Термины); колонок «Статус», «Уровень» и «Время (ч)» нет — статус и часы живут в PLAN.md,
    уровни — в Mermaid-карте."""
    headers = []
    for line in read(COURSE_README).splitlines():
        if line.startswith("|") and split_row(line)[0] == "№":
            headers.append(tuple(split_row(line)))
    assert headers == [("№", "Лекция", "Цель и умения", "Термины"),
                       ("№", "Практика", "Цель и умения", "Термины")], headers
    assert all("Статус" not in h for h in headers), headers


# INV-2 (структурный): часы и статус совпадают во всех источниках и равны целевой таблице.

@pytest.mark.parametrize("num", ALL_NUMS)
def test_inv_2_no_passport_in_lesson_readme(num):
    """ENV-60: в README занятия нет паспорта — ни строки `> **Курс:**`, ни полей «Время»/«Статус»/
    «Мини-блок»/«Опирается на» (канон — PLAN.md). Детектор: возвращённый паспорт — красный."""
    text = read(CORPUS[num] / "README.md")
    assert passport_line(text) is None, f"{num}: паспорт вернулся в README: {passport_line(text)}"
    for mark in ("**Курс:**", "**Время:**", "**Статус:**", "**Мини-блок:**", "**Опирается на:**"):
        assert mark not in text, f"{num}: в README занятия осталось «{mark}»"


@pytest.mark.parametrize("num", ALL_NUMS)
def test_inv_2_hours_and_status_match_target(num):
    _, status, hours, _ = TARGET[num]
    srcs = sources_for(num)
    readme = srcs["README занятия"]
    # ENV-60: паспорт убран из README занятия; статус обязан жить в PLAN.md (единственный источник).
    assert readme == {"time": None, "status": None, "deps": None}, f"{num}: README занятия: {readme}"
    assert srcs["PLAN.md"]["status"] is not None, f"{num}: в PLAN.md нет статуса"
    for name, f in srcs.items():
        if f.get("time") is not None:
            assert f["time"] == hours, f"{num}: часы в «{name}» = {f['time']}, ожидалось {hours}"
        if f.get("status") is not None:
            assert f["status"] == status, f"{num}: статус в «{name}» = {f['status']}, ожидалось {status}"


# INV-3 (контентный): «опирается на» у П1–П4 одинаково во всех источниках, где поле есть, равно целевой таблице,
# в каноническом порядке; README занятия поля не несёт (ENV-60).

@pytest.mark.parametrize("num", SEMINARS)
def test_inv_3_deps_agree_and_canonical(num):
    target = TARGET[num][3]
    srcs = sources_for(num)
    assert canonical(target) == target, "эталон не в каноническом порядке"
    assert set(srcs) == {"README занятия", "PLAN.md", "шапка ноутбука"}, sorted(srcs)
    assert srcs["README занятия"]["deps"] is None, f"{num}: паспорт с опорами вернулся в README занятия"
    for name, f in srcs.items():
        if name == "README занятия":
            continue
        deps = f.get("deps")
        assert deps is not None, f"{num}: в «{name}» нет поля «Опирается на»"
        assert deps == target, f"{num}: в «{name}» {deps}, ожидалось {target}"
        assert deps == canonical(deps), f"{num}: в «{name}» не канонический порядок: {deps}"


# INV-4 (контентный): каждый элемент существует, строго раньше текущего, и упомянут в теле ноутбука.

@pytest.mark.parametrize("num", ALL_NUMS)
def test_inv_4_deps_exist_earlier_and_mentioned(num):
    srcs = sources_for(num)
    union = []
    for f in srcs.values():
        for x in f.get("deps") or []:
            if x not in union:
                union.append(x)
    if num in LECTURES:
        assert union == [], f"у лекции {num} появилось поле «Опирается на»: {union}"
        return
    # Тело (спека, INV-4, круг 2): из ячейки 0 убираются только H1 (^# ) и строки паспорта (^> **),
    # остальной текст ячейки 0 идёт в тело; плюс все остальные ячейки.
    cells = nb_cells(CORPUS[num])
    head_lines = cell_text(cells[0]).splitlines()
    head_body = [ln for ln in head_lines if not ln.startswith("# ") and not ln.startswith("> **")]
    body = "\n".join(head_body + [cell_text(c) for c in cells[1:]])
    assert "**Опирается на:**" not in body, f"{num}: строка паспорта попала в тело ноутбука"
    cur_k = int(num[1:])
    for x in union:
        assert x in CORPUS, f"{num}: «{x}» не существует в корпусе"
        if x in LECTURES:
            earlier = True  # любая лекция раньше любого семинара
            pat = re.compile(rf"(лекци\w*|заняти\w*|практик\w*|семинар\w*)\s+{x}")
        else:
            earlier = int(x[1:]) < cur_k
            pat = re.compile(rf"(?<![\wА-Яа-я]){x}(?!\d)")
        assert earlier, f"{num}: «{x}» не раньше текущего занятия"
        if (num, x) in BODY_MENTION_EXCEPTIONS:
            continue
        assert pat.search(body), f"{num}: «{x}» не упомянут в теле ноутбука (regex {pat.pattern})"


# INV-5 (структурный): строки теоретической таблицы PLAN.md Курса I идут по возрастанию номера; тема содержит ключ.

def test_inv_5_plan_theory_rows_in_order():
    theory = [n for n, r in plan_course1_rows() if r["_table"] == "theory"]
    assert theory == LECTURES, f"порядок строк теории: {theory}"


@pytest.mark.parametrize("num", LECTURES)
def test_inv_5_plan_theme_contains_key(num):
    rows = {n: r for n, r in plan_course1_rows() if r["_table"] == "theory"}
    key = TARGET[num][0]
    theme = rows[num]["Тема"]
    assert key.casefold() in theme.casefold(), f"в строке I.{num} тема «{theme}» без ключа «{key}»"


# INV-6 (структурный): «Итог» PLAN.md, столбец Курса I, равен числам из таблиц Курса I.

def test_inv_6_summary_equals_table_sums():
    text = read(PLAN)
    itog = text[text.index("## Итог"):text.index("# Курс I ·")]
    cells = {}
    for line in itog.splitlines():
        if line.startswith("|"):
            c = split_row(line)
            cells[c[0].replace("*", "")] = c
    def course1(label):
        cell = cells[label][1].replace("*", "")
        m = re.search(r"(\d+) заняти\w* · ([\d.]+) ч", cell)
        assert m, f"не распарсилось «{label}»: {cell!r}"
        return int(m.group(1)), float(m.group(2)), cell

    rows = plan_course1_rows()
    theory = [r for _, r in rows if r["_table"] == "theory"]
    practice = [r for _, r in rows if r["_table"] == "practice"]
    th_sum = sum(float(r["Время (ч)"]) for r in theory)
    pr_sum = sum(float(r["Время (ч)"]) for r in practice)
    expected = {
        "Теоретический блок": (len(theory), th_sum),
        "Практический блок": (len(practice), pr_sum),
        "Итого": (len(theory) + len(practice), th_sum + pr_sum),
    }
    # B29: смена ожидаемого состояния (ADR 0007, ревизия B29)
    literal = hours_canon.ITOG
    for label, (cnt, hrs) in expected.items():
        n, h, cell = course1(label)
        assert (n, h) == (cnt, hrs), f"«{label}»: в «Итог» {cell!r}, по таблицам {cnt} · {hrs} ч"
        assert cell == literal[label], f"«{label}»: {cell!r} != {literal[label]!r}"


# INV-7 (структурный): ADR 0003 существует с нужными подстроками; сайт собирается с кодом 0.

def test_inv_7_adr_0003_has_required_terms():
    files = glob.glob(str(ROOT / "docs" / "decisions" / "0003-*.md"))
    assert files, "нет docs/decisions/0003-*.md"
    text = read(files[0])
    for term in ["README занятия", "канонич", "10", "🛠"]:
        assert term in text, f"в ADR 0003 нет подстроки {term!r}"


def test_inv_7_site_build_exit_zero(built_site):
    r = built_site.proc
    assert r.returncode == 0, f"код {r.returncode}\nstderr: {r.stderr[-2000:]}"
