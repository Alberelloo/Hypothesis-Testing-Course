"""Тесты B08: честные часы и пререквизиты Курса I.

Инварианты INV-1…INV-6 из specs/B08.md (раздел «Инварианты для тестов», ред. 2).
Парсинг таблиц и паспортов — по образцу tests/test_B02.py (TIME_RE, разбор таблиц).
Проверки «что изменила задача» — по коммитам с темой «B08:» против родителей
(правило tests/README.md, решение формана по B04). Учётные файлы DoD разрешены.
"""
import copy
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
COURSE_DIR_NAME = "1. Дизайн и анализ экспериментов"
COURSE = ROOT / COURSE_DIR_NAME
COURSE_README = COURSE / "README.md"
PLAN = ROOT / "PLAN.md"
ROOT_README = ROOT / "README.md"
BACKLOG = ROOT / "IMPROVEMENT-BACKLOG.md"
SPEC = ROOT / "specs" / "B08.md"
AUDIT_E1 = ROOT / "reviews" / "course-1-audit" / "e1-instructional-designer.md"
BASE = "14de535"  # база сравнения задачи B08 (родитель 99f930f)

DIR_RE = re.compile(r"^(\d\d|П\d)\. ")
TIME_RE = re.compile(r"\*\*Время:\*\*\s*([\d.]+)\s*ч")
LECTURES = [f"{i:02d}" for i in range(1, 18)]
# Охват B08 (аудит E1, спека B08): 21 занятие до появления П7.
B08_SEMINARS = ["П1", "П2", "П3", "П4"]
B08_NUMS = LECTURES + B08_SEMINARS
# П7 создан в B07a (ADR 0008): часы — по паспорту (3 ч, поблочный тайминг), в таблице E1 его нет.
NEW_AFTER_B08 = ["П7", "П5", "П6"]  # B13-P5, B13-P6: смена ожидаемого состояния — П5, П6 созданы (ADR 0031, 0032)
SEMINARS = B08_SEMINARS + NEW_AFTER_B08
ALL_NUMS = LECTURES + SEMINARS
# B29: смена ожидаемого состояния (ADR 0007, ревизия B29): часы — из hours_canon; правило E1 (INV-1) проверяется
# на ревизии последнего содержательного коммита B08 (дальнейшие дельты B07c, B10b и B29 в INV-1 не входят).
B08_REV = "e31f672"
EPS = 1e-9

# Значения ДО B08 (прежний TARGET B02). Источник — спека, раздел 1 и 2.
OLD = {
    "01": 1.5, "02": 3, "03": 3, "04": 1.5, "05": 1.5, "06": 1.5, "07": 1.5, "08": 1.5,
    "09": 1.5, "10": 1.5, "11": 1.5, "12": 3, "13": 1.5, "14": 1.5, "15": 1.5, "16": 1.5,
    "17": 2, "П1": 1.5, "П2": 1.5, "П3": 3, "П4": 2.5,
}

# Инвариант INV-4: ключ -> номера, которые должны стоять токенами в строке таблицы.
# ENV-56a (спека ENV-56 §A, решение формана): пререквизиты — ровно три строки: базовая статистика
# (распределения, тесты, линейная регрессия), основы матанализа, уверенный Python. Строк «Случайные
# процессы», «Основы ML», «Difference-in-Differences», «Базовый байес» больше нет: байес, мартингалы,
# DiD объясняются по ходу курса и не являются входным требованием.
PREREQ_KEYS = [
    ("статистик", ["01", "05", "11", "12", "16", "17"]),
    ("матанализ", ["06", "09", "10", "П1"]),
    ("Python", []),
]
PREREQ_REMOVED = ["Случайные процессы", "Основы ML", "Difference-in-Differences", "Базовый байес"]

# Учётные и разрешённые пути коммитов B08 (спека, «Границы», «Можно менять» + учёт DoD).
ALLOWED_ROOT = {
    "PLAN.md", "README.md", "IMPROVEMENT-BACKLOG.md", "docs/PROGRESS.md",
    "specs/B08.md", "reports/coder-B08.md", "reports/tester-B08.md",
}
# Учётные файлы DoD (CLAUDE.md §6, tests/README.md): тесты и отчёты задачи B08 — разрешены (B08 INV-6a
# ослаблен только по учёту DoD; проверка файлов курса, сайта, reviews и лекций — без изменений).
DOD_ACCOUNTING = [r"tests/.+\.py", r"tests/README\.md", r"reports/[^/]+-B08\.md"]


# ---------- общий парсинг ----------

def read(path):
    return Path(path).read_text(encoding="utf-8")


def git(*args):
    r = subprocess.run(
        ["git", "-c", "core.quotepath=off", *args],
        cwd=str(ROOT), capture_output=True, encoding="utf-8", check=True,
    )
    return r.stdout


def git_show(rev, relpath):
    return git("show", f"{rev}:{relpath}")


def corpus():
    """Номер занятия -> папка. Корпус: подпапки Курса I с именем ^(\\d\\d|П\\d)\\. ."""
    out = {}
    for p in sorted(COURSE.iterdir()):
        m = DIR_RE.match(p.name)
        if p.is_dir() and m:
            out[m.group(1)] = p
    return out


CORPUS = corpus()


def nb_path(num):
    folder = CORPUS[num]
    return folder / ("practice.ipynb" if num in SEMINARS else "lecture.ipynb")


def cell_text(cell):
    src = cell.get("source", "")
    return "".join(src) if isinstance(src, list) else src


def split_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def passport_line(text):
    """Строка паспорта README занятия: первая строка «> **...», где есть **Время:**."""
    for line in text.splitlines():
        if line.startswith("> **") and "**Время:**" in line:
            return line
    return None


def passport_time(text):
    line = passport_line(text)
    m = TIME_RE.search(line or "")
    return float(m.group(1)) if m else None


def course_readme_rows():
    """Строки таблиц README курса: [(num, {заголовок: значение})]."""
    rows, header = [], None
    for line in read(COURSE_README).splitlines():
        if not line.startswith("|"):
            continue
        cells = split_row(line)
        if cells and cells[0] == "№":
            header = cells
            continue
        if cells and header and re.fullmatch(r"\d\d|П\d", cells[0]):
            rows.append((cells[0], dict(zip(header, cells))))
    return rows


def plan_course1_rows():
    """Строки PLAN.md Курса I: [(num, {заголовок: значение}, is_theory)]."""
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
        m = re.fullmatch(r"I\.(\d\d|П\d)", cells[0]) if cells else None
        if m and header:
            rows.append((m.group(1), dict(zip(header, cells)), "Мини-блок" in header))
    return rows


def audit_rows():
    """Таблица раздела 5 E1: num -> (колонка «Заявлено», колонка «Реально»)."""
    text = read(AUDIT_E1)
    section = text[text.index("## 5. "):text.index("**Выводы:**")]
    out = {}
    for line in section.splitlines():
        if not line.startswith("|"):
            continue
        cells = split_row(line)
        if len(cells) >= 3 and cells[0] in B08_NUMS:
            out[cells[0]] = (cells[1], cells[2])
    return out


def parse_first_number(s):
    return float(re.search(r"[\d.]+", s).group(0))


def parse_range(s):
    """«2.5–3» -> (2.5, 3.0); «1.5» -> (1.5, 1.5). Дефис и en-dash."""
    parts = re.split(r"\s*[–-]\s*", s.strip())
    lo = float(re.match(r"[\d.]+", parts[0]).group(0))
    hi = float(re.match(r"[\d.]+", parts[-1]).group(0))
    return lo, hi


def canon(z, lo, hi):
    """Правило раздела 1 спеки: оставить z, если он в [lo, hi], иначе середина без округления."""
    return z if lo - EPS <= z <= hi + EPS else (lo + hi) / 2


def spec_canon_table():
    """Раздел 2 спеки: num -> «Канон после B08»."""
    out = {}
    for line in read(SPEC).splitlines():
        m = re.match(r"^\| *(\d\d|П\d) *\| *([\d.]+) *\| *([^|]+?) *\| *([\d.]+) *\|$", line)
        if m:
            out[m.group(1)] = float(m.group(4))
    return out


def first_markdown_time(path):
    nb = json.loads(read(path))
    md = [c for c in nb["cells"] if c.get("cell_type") == "markdown"][0]
    m = TIME_RE.search(cell_text(md))
    return float(m.group(1)) if m else None


def course_readme_rel(num):
    return f"{COURSE_DIR_NAME}/{CORPUS[num].name}/README.md"


def prereq_section():
    text = read(COURSE_README)
    assert text.count("## Пререквизиты") == 1, "раздел «## Пререквизиты» должен быть один"
    start = text.index("## Пререквизиты")
    # ENV-56a: раздел «Порядок прохождения» заменён картой в «## Список материалов»
    end = text.index("## Список материалов", start)
    return text[start:end]


def prereq_table_rows():
    rows = []
    for line in prereq_section().splitlines():
        if not line.startswith("|"):
            continue
        cells = split_row(line)
        if cells[0] == "Что нужно" or all(re.fullmatch(r"-+", c) for c in cells):
            continue
        rows.append(cells)
    return rows


def objem_pairs():
    lines = [ln for ln in read(COURSE_README).splitlines() if ln.startswith("**Объём:**")]
    assert len(lines) == 1, f"строк с «**Объём:**»: {len(lines)}"
    return re.findall(r"(\d+)\s+[А-Яа-яЁё]+\s+·\s+([\d.]+)\s*ч", lines[0])


def b08_commits():
    out = []
    for line in git("log", f"{BASE}..HEAD", "--format=%H%x09%s").splitlines():
        sha, subject = line.split("\t", 1)
        if subject.startswith("B08:"):
            out.append((sha, subject))
    return out


def commit_allowed(path):
    if path in ALLOWED_ROOT:
        return True
    if any(re.fullmatch(p, path) for p in DOD_ACCOUNTING):
        return True
    if re.fullmatch(r"docs/decisions/0007-.*\.md", path):
        return True
    for num, folder in CORPUS.items():
        if path == f"{COURSE_DIR_NAME}/{folder.name}/README.md":
            return True
        if num in ("П3", "П4") and path == f"{COURSE_DIR_NAME}/{folder.name}/practice.ipynb":
            return True
    return path == f"{COURSE_DIR_NAME}/README.md"


# ---------- INV-1: часы выведены из таблицы E1 по правилу раздела 1 ----------

def test_inv_1_corpus_and_audit_cover_21_items():
    """Корпус — занятия канона (с П7, B07a, П5, B13-P5, и П6, B13-P6); таблица E1 и OLD — прежние 21 занятие (охват B08)."""
    assert sorted(CORPUS) == sorted(ALL_NUMS), f"корпус: {sorted(CORPUS)}"
    assert sorted(audit_rows()) == sorted(B08_NUMS), f"таблица E1: {sorted(audit_rows())}"
    assert sorted(OLD) == sorted(B08_NUMS)


@pytest.mark.parametrize("num", B08_NUMS)
def test_inv_1_hours_recomputed_from_audit_rule(num):
    z = OLD[num]
    zayavl, realno = audit_rows()[num]
    # z — прежнее значение: совпадает с паспортом на BASE и с первым числом колонки «Заявлено» E1.
    base_time = passport_time(git_show(BASE, course_readme_rel(num)))
    # B29: смена ожидаемого состояния (ADR 0007, ревизия B29)
    assert base_time == z, f"{num}: в {BASE} часы {base_time}, в OLD {z}"
    assert parse_first_number(zayavl) == z, f"{num}: «Заявлено» E1 = {zayavl!r}, OLD = {z}"
    lo, hi = parse_range(realno)
    expected_rule = canon(z, lo, hi)
    expected = expected_rule  # на ревизии B08_REV дельт B07c/B10b ещё нет
    spec_tbl = spec_canon_table()
    assert num in spec_tbl, f"{num}: нет строки в таблице раздела 2 спеки"
    assert spec_tbl[num] == pytest.approx(expected_rule, abs=EPS), (  # спека B08 — снимок правила до B07c
        f"{num}: спека {spec_tbl[num]}, правило {expected} (z={z}, E1 Реально {realno!r} → [{lo}, {hi}])"
    )
    actual = passport_time(git_show(B08_REV, course_readme_rel(num)))
    assert actual == pytest.approx(expected, abs=EPS), (
        f"{num}: паспорт на {B08_REV} {actual}, правило {expected} (z={z}, E1 Реально {realno!r} → [{lo}, {hi}])"
    )


# ---------- INV-2: одно значение часов во всех местах ----------

def test_inv_2_plan_p5_p6_stay_1_5_and_p7_three():
    """П5, П6 — планируемые, остаются 1.5 ч. П7 (B07a, ADR 0008 D2) — 3 ч по паспорту."""
    rows = {n: r for n, r, _ in plan_course1_rows()}
    for num in ("П5", "П6"):
        assert num in rows, f"нет строки I.{num} в PLAN.md"
        assert float(rows[num]["Время (ч)"]) == 1.5, f"I.{num}: {rows[num]['Время (ч)']}"
    assert float(rows["П7"]["Время (ч)"]) == 3.0, f"I.П7: {rows['П7']['Время (ч)']}"


@pytest.mark.parametrize("num", ALL_NUMS)
def test_inv_2_hours_same_in_all_places(num):
    # B29: смена ожидаемого состояния (ADR 0007, ревизия B29)
    canonical = hours_canon.HOURS[num]
    # ENV-60: паспорт убран из README занятия — часов в нём нет (детектор возврата паспорта); копии часов —
    # README курса и PLAN.md (канон) + hours_canon.
    readme_text = read(CORPUS[num] / "README.md")
    assert passport_time(readme_text) is None, f"{num}: паспорт вернулся в README: {passport_line(readme_text)}"
    assert TIME_RE.search(readme_text) is None, f"{num}: в README занятия осталась запись **Время:**"

    # README-PR: таблицы README курса заменены на «Лекции»/«Практики» со стр. 2 презентации и часов по занятиям
    # не несут; копии часов — PLAN.md (канон), hours_canon и первая markdown-ячейка семинара, сводка — «Объём».
    assert "Время (ч)" not in read(COURSE_README), "в README курса вернулась колонка часов"

    plan_rows = {n: r for n, r, _ in plan_course1_rows()}
    assert num in plan_rows, f"{num}: нет строки I.{num} в PLAN.md"
    plan_h = float(plan_rows[num]["Время (ч)"])
    assert plan_h == pytest.approx(canonical, abs=EPS), f"PLAN.md: {plan_h}"

    if num in SEMINARS:
        nb_h = first_markdown_time(nb_path(num))
        assert nb_h == pytest.approx(canonical, abs=EPS), f"шапка practice.ipynb: {nb_h}"


# ---------- INV-3: суммы равны заявленному ----------

def plan_itog_cells():
    text = read(PLAN)
    itog = text[text.index("## Итог"):text.index("# Курс I ·")]
    cells = {}
    for line in itog.splitlines():
        if line.startswith("|"):
            c = split_row(line)
            cells[c[0].replace("*", "")] = c[1].replace("*", "")
    return cells


def test_inv_3a_plan_itog_literals_equal_table_sums():
    itog = plan_itog_cells()
    plan = plan_course1_rows()
    theory = [r for _, r, t in plan if t]
    practice = [r for _, r, t in plan if not t]
    th = (len(theory), sum(float(r["Время (ч)"]) for r in theory))
    pr = (len(practice), sum(float(r["Время (ч)"]) for r in practice))
    tot = (th[0] + pr[0], th[1] + pr[1])
    # B29: смена ожидаемого состояния (ADR 0007, ревизия B29)
    for label in hours_canon.ITOG:
        assert itog[label] == hours_canon.ITOG[label], itog[label]
    assert th == (17, pytest.approx(31.5, abs=EPS))  # Q13: смена ожидаемого состояния (ADR 0007, ревизия Q13)
    assert pr == (7, pytest.approx(15.0, abs=EPS))
    assert tot == (24, pytest.approx(46.5, abs=EPS))  # Q13: смена ожидаемого состояния (ADR 0007, ревизия Q13)


def test_inv_3b_objem_single_line_four_pairs():
    pairs = objem_pairs()
    # B29: смена ожидаемого состояния (ADR 0007, ревизия B29)
    # B13-P5: смена ожидаемого состояния — литералы (22, 43.5), (5, 12) берутся из hours_canon (23 · 45, 6 · 13.5)
    expected = [(len(hours_canon.PAIRS), sum(hours_canon.HOURS.values())),
                (len(hours_canon.LECTURES), sum(hours_canon.HOURS[n] for n in hours_canon.LECTURES)),
                (len(hours_canon.SEMINARS), sum(hours_canon.HOURS[n] for n in hours_canon.SEMINARS)),
                (24, 46.5)]  # Q13: смена ожидаемого состояния (ADR 0007, ревизия Q13)
    assert [(int(a), float(b)) for a, b in pairs] == [(n, pytest.approx(h, abs=EPS)) for n, h in expected], pairs


def test_inv_3b_objem_pairs_equal_table_sums():
    pairs = objem_pairs()
    rows = plan_course1_rows()
    nums = [n for n, _, _ in rows]
    assert sorted(nums) == sorted(ALL_NUMS), f"PLAN.md: {nums}"
    hours = {n: float(r["Время (ч)"]) for n, r, _ in rows}
    def agg(keys):
        return len(keys), sum(hours[k] for k in keys)
    got = [(int(a), float(b)) for a, b in pairs]
    expect = [
        agg(ALL_NUMS),                 # всего: таблицы PLAN.md (канон часов; README-PR часов по занятиям не несёт)
        agg(LECTURES),                 # лекции
        agg(SEMINARS),                 # семинары
    ]
    plan_tot = [r for _, r, t in plan_course1_rows()]
    expect.append((len(plan_tot), sum(float(r["Время (ч)"]) for r in plan_tot)))
    for i, (g, e) in enumerate(zip(got, expect)):
        assert g[0] == e[0] and abs(g[1] - e[1]) < 1e-9, f"пара {i}: в строке {g}, по таблицам {e}"
    itog = plan_itog_cells()["Итого"]
    # B29: смена ожидаемого состояния (ADR 0007, ревизия B29)
    assert itog == hours_canon.ITOG["Итого"]
    assert got[3] == (24, pytest.approx(46.5, abs=EPS))  # Q13: смена ожидаемого состояния (ADR 0007, ревизия Q13)


# ---------- INV-4: пререквизиты названы и привязаны к занятиям ----------

def test_inv_4_prereq_section_placed_and_structured():
    text = read(COURSE_README)
    brief_at = text.index("## Краткое описание")
    start = text.index("## Пререквизиты")
    assert brief_at < start < text.index("## Список материалов"), (
        "раздел не между «## Краткое описание» и «## Список материалов»")
    header = [split_row(ln) for ln in prereq_section().splitlines()
              if ln.startswith("|") and split_row(ln)[0] == "Что нужно"]
    assert header == [["Что нужно", "Где используется", "Где подтянуть"]], f"заголовок таблицы: {header}"
    data = [r for r in prereq_table_rows() if r[0] != "Что нужно"]
    # ENV-56a: смена ожидаемого состояния — ровно три строки (было шесть)
    assert len(data) == 3, f"строк данных в таблице пререквизитов: {len(data)}"
    sec = prereq_section()
    for gone in PREREQ_REMOVED:
        assert gone not in sec, f"в пререквизитах осталась строка «{gone}»"
    assert "Курс II" not in sec and "скаффолд" not in sec and "B18" not in sec, "внутренние упоминания в пререквизитах"
    assert "numpy" in sec and "pandas" in sec, "в пререквизитах нет numpy/pandas"


def _has_token(text, tok):
    return re.search(rf"(?<![0-9A-Za-zА-Яа-яЁё]){re.escape(tok)}(?![0-9A-Za-zА-Яа-яЁё])", text) is not None


@pytest.mark.parametrize("key,nums", PREREQ_KEYS, ids=[k for k, _ in PREREQ_KEYS])
def test_inv_4_prereq_key_row_has_all_numbers(key, nums):
    data = [r for r in prereq_table_rows() if r[0] != "Что нужно"]
    matched = [r for r in data if key.casefold() in " ".join(r).casefold()]
    assert len(matched) == 1, f"строк с ключом «{key}»: {len(matched)}"
    line = " ".join(matched[0])
    for n in nums:
        assert _has_token(line, n), f"в строке «{key}» нет номера {n}: {line!r}"
    # README-PR: требования — по презентации заказчика («Что нужно заранее»)
    if key == "статистик":
        for word in ("мер тенденции", "распределени", "статистических критериев"):
            assert word.casefold() in line.casefold(), f"в строке «{key}» нет «{word}»: {line!r}"
    if key == "матанализ":
        for word in ("высшей математики", "интеграл", "другой аппарат"):
            assert word.casefold() in line.casefold(), f"в строке «{key}» нет «{word}»: {line!r}"


def test_inv_4_root_readme_names_regression_and_bayes():
    """README-PR (имя теста сохранено — B29/Q32 следят за неизменностью node-id): корневой README называет
    целевую аудиторию и три требования презентации («Что нужно заранее»: статистика — меры тенденции,
    распределения, критерии; Python; основы высшей математики с интегралами) и не называет «Курс I» и байес
    как требование."""
    text = read(ROOT_README)
    a_start = text.index("## Целевая аудитория")
    aud = text[a_start:text.index("\n## ", a_start)]
    assert "начинающие аналитики и data scientists" in aud, aud
    assert "планировать и проводить A/B-тесты" in aud, aud
    assert "практикующие специалисты" in aud and "подтянуть или углубить понимание методов" in aud, aud
    start = text.index("## Что нужно заранее")
    end = text.index("\n## ", start)
    sec = text[start:end]
    lines = sec.splitlines()
    assert re.search(r"статистика.*мер тенденции.*распределени.*статистических критериев", sec, re.S | re.I), \
        f"нет статистики по презентации: {lines}"
    assert "основы высшей математики" in sec.casefold() and "интеграл" in sec.casefold(), f"нет матанализа: {lines}"
    assert re.search(r"Python", sec), f"нет Python: {lines}"
    assert not re.search(r"Курс\w*\s+I\b", sec), f"в пререквизитах корневого README остался «Курс I»: {lines}"
    assert "байес" not in sec.casefold(), f"байес остался входным требованием: {lines}"


# ---------- INV-5: решение зафиксировано ----------

def test_inv_5_adr_0007_exists_with_terms():
    files = glob.glob(str(ROOT / "docs" / "decisions" / "0007-*.md"))
    assert files, "нет docs/decisions/0007-*.md"
    text = read(files[0])
    for term in ["README-под-факт", "Модуль 0", "B28", "e1-instructional-designer", "середин", "ADR 0003"]:
        assert term in text, f"в ADR 0007 нет подстроки {term!r}"


def test_inv_5_backlog_b28_between_p1_and_p2():
    text = read(BACKLOG)
    heads = re.findall(r"^### B28 ·.*$", text, re.M)
    assert len(heads) == 1, f"заголовков ### B28: {len(heads)}"
    assert "Модуль 0" in heads[0], heads[0]
    p1 = re.search(r"^## P1\b", text, re.M)
    p2 = re.search(r"^## P2\b", text, re.M)
    b28 = text.index(heads[0])
    assert p1 and p2, "нет ## P1 или ## P2"
    assert p1.start() < b28 < p2.start(), "B28 не между ## P1 и ## P2"


# ---------- INV-6: ничего лишнего не тронуто ----------

def test_inv_6_b08_commits_exist():
    assert len(b08_commits()) >= 1, "нет коммитов с темой «B08:» после 14de535"


def test_inv_6a_b08_commits_touch_only_allowed_files():
    bad = {}
    for sha, subject in b08_commits():
        parent = git("rev-parse", f"{sha}^").strip()
        files = [f for f in git("diff", "--name-only", parent, sha).splitlines() if f]
        extra = [f for f in files if not commit_allowed(f)]
        if extra:
            bad[f"{sha[:7]} {subject}"] = extra
        assert not any(f.endswith("lecture.ipynb") or f.startswith("2. Causal Inference/")
                       or f.startswith("site/") or f.startswith("reviews/") for f in files), files
    assert not bad, f"файлы вне разрешённого списка: {bad}"


@pytest.mark.parametrize("num", B08_NUMS)
def test_inv_6b_passport_unchanged_except_time(num):
    """Паспорт сравнивается с BASE (14de535), где П7 ещё не существовал, — поэтому только B08_NUMS.
    ENV-60: на HEAD паспорта в README нет — историческая проверка «B08 меняла в паспорте только время»
    идёт по ревизии B08_REV; на дереве — детектор возврата паспорта."""
    rel = course_readme_rel(num)
    old_line = passport_line(git_show(BASE, rel))
    rev_line = passport_line(git_show(B08_REV, rel))
    assert passport_line(read(ROOT / rel)) is None, f"{num}: паспорт вернулся в README занятия (ENV-60)"
    assert old_line and rev_line, f"{num}: нет строки паспорта в BASE/B08_REV"
    norm = lambda s: TIME_RE.sub("**Время:** X ч", s)
    assert norm(rev_line) == norm(old_line), f"{num}:\n  было:  {old_line}\n  стало: {new_line}"


@pytest.mark.parametrize("num", ["П3", "П4"])
def test_inv_6c_seminar_notebook_only_first_cell_one_element(num):
    rel = f"{COURSE_DIR_NAME}/{CORPUS[num].name}/practice.ipynb"
    old = json.loads(git_show(BASE, rel))
    new = json.loads(git_show(B08_REV, rel))
    assert len(old["cells"]) == len(new["cells"]), "число ячеек изменилось"
    src_old = old["cells"][0]["source"]
    src_new = new["cells"][0]["source"]
    assert isinstance(src_old, list) and isinstance(src_new, list), "source не список"
    assert len(src_old) == len(src_new), "число элементов source первой ячейки изменилось"
    diff = [i for i, (a, b) in enumerate(zip(src_old, src_new)) if a != b]
    assert len(diff) == 1, f"отличающихся элементов source: {len(diff)}"
    i = diff[0]
    assert "**Время:**" in src_old[i] and "**Время:**" in src_new[i], (src_old[i], src_new[i])
    restored = copy.deepcopy(new)
    restored["cells"][0]["source"][i] = src_old[i]
    assert restored == old, "после замены одного элемента ноутбук не совпал с BASE (выводы/метаданные)"


def test_inv_6d_site_build_exit_zero(built_site):
    r = built_site.proc
    assert r.returncode == 0, f"код {r.returncode}\nstderr: {r.stderr[-2000:]}"
