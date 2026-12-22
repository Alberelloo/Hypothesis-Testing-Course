"""Тесты задачи B29 (specs/B29.md): реалистичная нагрузка, канон часов Курса I.

INV-1…INV-7 из спеки. Что изменила задача — по коммитам с темой «B29:» относительно их родителей
(`git diff <родитель> <коммит>`). Состояние корпуса — на HEAD. Ожидания часов — из tests/hours_canon.py;
таблица канона дополнительно читается из спеки (раздел «Итоговая таблица») как независимый источник.
"""
import ast
import io
import json
import re
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest
from _pytest.compat import ascii_escaped  # noqa: E402  — экранирование id параметров при сборке (pytest)

TESTS = Path(__file__).resolve().parent
ROOT = TESTS.parent
sys.path.insert(0, str(TESTS))
import types
import hours_canon as hc  # noqa: E402

COURSE_DIR = "1. Дизайн и анализ экспериментов"
COURSE = ROOT / COURSE_DIR
SPEC = ROOT / "specs" / "B29.md"
README_COURSE = COURSE / "README.md"
PLAN = ROOT / "PLAN.md"
BACKLOG = ROOT / "IMPROVEMENT-BACKLOG.md"
ADR7 = sorted((ROOT / "docs" / "decisions").glob("0007-*.md"))
ADR9 = sorted((ROOT / "docs" / "decisions").glob("0009-*.md"))

TIME_RE = re.compile(r"\*\*Время:\*\*\s*([\d.]+)\s*ч")
EPS = 1e-9
NUMS = sorted(hc.PAIRS)  # 22 существующих занятия
SEMINAR_NUMS = ["П1", "П2", "П3", "П4", "П7"]
TWO_PAIR = {"02", "05", "12", "П3", "П4", "П7", "17"}  # Q13: смена ожидаемого состояния (ADR 0007, ревизия Q13)
CHANGED_TESTS = ["test_B02.py", "test_B05.py", "test_B07a.py", "test_B07c.py", "test_B08.py"]
IMPORTING_TESTS = ["test_B02.py", "test_B07a.py", "test_B07c.py", "test_B08.py"]
STALE_LITERALS = ["46 ч", "62 ч", "65 ч", "63.25", "66.25", "47.25"]
EXPECTED_L_BACKLOG = {"B12", "B13", "B17", "B21", "B25"}


# ---------- помощники ----------

def read(path):
    return Path(path).read_text(encoding="utf-8")


def git(*args):
    r = subprocess.run(
        ["git", "-c", "core.quotepath=off", "-C", str(ROOT), *args],
        capture_output=True, check=True,
    )
    return r.stdout.decode("utf-8")


def b29_commits():
    """Список (sha, родитель) по коммитам с темой «B29:», от старых к новым."""
    shas = git("log", "--reverse", "--grep=^B29:", "--format=%H").split()
    return [(s, git("rev-parse", f"{s}^").strip()) for s in shas]


def first_parent():
    commits = b29_commits()
    assert commits, "нет коммитов с темой «B29:»"
    return commits[0][1]


def b29_files():
    files = set()
    for sha, par in b29_commits():
        files |= set(f for f in git("diff", "--name-only", par, sha).splitlines() if f)
    return files


def b29_diff_lines(relpath):
    """Изменённые строки файла по всем коммитам B29 (без заголовков), пары (знак, текст)."""
    out = []
    for sha, par in b29_commits():
        d = git("diff", "-U0", par, sha, "--", relpath)
        for line in d.splitlines():
            if (line.startswith("+") or line.startswith("-")) and not (line.startswith("+++") or line.startswith("---")):
                out.append((line[0], line[1:]))
    return out


def corpus():
    """Номер занятия -> папка. Папки Курса I с именем вида «NN. …» или «ПN. …»."""
    out = {}
    for p in COURSE.iterdir():
        m = re.match(r"^(\d\d|П\d)\. ", p.name)
        if p.is_dir() and m:
            out[m.group(1)] = p
    return out


CORPUS = corpus()


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def md_tables(lines):
    """Таблицы markdown: список (заголовок, строки). Строка-разделитель |---| обязательна."""
    out = []
    i = 0
    while i < len(lines) - 1:
        if lines[i].lstrip().startswith("|") and re.match(r"^\|(\s*:?-+:?\s*\|)+\s*$", lines[i + 1].strip()):
            header = cells(lines[i])
            rows = []
            j = i + 2
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                rows.append(cells(lines[j]))
                j += 1
            out.append((header, rows))
            i = j
        else:
            i += 1
    return out


def course_readme_hours():
    out = {}
    for header, rows in md_tables(read(README_COURSE).splitlines()):
        if "Время (ч)" in header:
            col = header.index("Время (ч)")
            for r in rows:
                out[r[0]] = r[col]
    return out


def plan_kurs1_lines():
    lines = read(PLAN).splitlines()
    s = next(i for i, l in enumerate(lines) if l.startswith("# Курс I ·"))
    e = next(i for i, l in enumerate(lines) if l.startswith("# Курс II ·"))
    return lines[s:e]


def plan_kurs1_tables():
    return [(h, r) for h, r in md_tables(plan_kurs1_lines()) if "Время (ч)" in h]


def plan_kurs1_hours():
    out = {}
    for header, rows in plan_kurs1_tables():
        col = header.index("Время (ч)")
        for r in rows:
            out[r[0]] = r[col]
    return out


def plan_itog_table(text):
    lines = text.splitlines()
    s = next(i for i, l in enumerate(lines) if l.strip() == "## Итог")
    e = next((i for i in range(s + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    tabs = md_tables(lines[s:e])
    assert len(tabs) == 1, f"в «Итог» таблиц: {len(tabs)}"
    header, rows = tabs[0]
    return {r[0].replace("*", "").strip(): (r[1].replace("*", "").strip(), r[2].replace("*", "").strip())
            for r in rows}


def spec_canon_rows():
    """Строки «Итоговой таблицы» спеки B29: (номер, пар, часы). Колонка «Было» не используется."""
    text = read(SPEC)
    sec = text.split("### Итоговая таблица", 1)[1].split("Итоги:", 1)[0]
    rows = re.findall(r"^\| (\d\d|П\d)(?: \(план\))? \| ([\d.]+) \| (\d) \| ([\d.]+) \|", sec, re.M)
    return [(n, int(p), float(h)) for n, _, p, h in rows]


def parse_objem(line):
    """«22 занятия · 42 ч» и т.п.: список (число занятий, часы)."""
    found = re.findall(r"(\d+) (?:занятия|занятий|лекций|семинаров) · ([\d.]+) ч", line)
    return [(int(a), float(b)) for a, b in found]


def parse_itog_value(value):
    m = re.fullmatch(r"(\d+) занят\w+ · ([\d.]+) ч", value)
    assert m, f"не разобрано: {value!r}"
    return int(m.group(1)), float(m.group(2))


def adr7_revision_section():
    text = read(ADR7[0])
    assert "## Ревизия B29" in text, "нет раздела «## Ревизия B29»"
    sec = text.split("## Ревизия B29", 1)[1]
    if "## Ревизия Q13" in sec:  # Q13: смена ожидаемого состояния (ADR 0007, ревизия Q13)
        sec = sec.split("## Ревизия Q13", 1)[0]
    return sec


def canon_b29():
    """Канон часов на последнем коммите B29 (исторические тексты B29 сверяются с ним).  # Q13: смена ожидаемого состояния (ADR 0007, ревизия Q13)"""
    sha = git("log", "--grep=^B29:", "-n1", "--format=%H").strip()
    ns = {}
    exec(git("show", f"{sha}:tests/hours_canon.py"), ns)
    return ns


def literal_strings_no_docstrings(path):
    """Строковые и числовые константы модуля, кроме докстрингов (ast — комментарии не попадают)."""
    tree = ast.parse(read(path))
    doc_ids = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            b = node.body
            if b and isinstance(b[0], ast.Expr) and isinstance(b[0].value, ast.Constant) \
                    and isinstance(b[0].value.value, str):
                doc_ids.add(id(b[0].value))
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and id(node) not in doc_ids:
            out.append((getattr(node, "lineno", 0), node.value))
    return out


def export_tree(rev, dest):
    data = subprocess.run(["git", "-C", str(ROOT), "archive", rev], capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(data)) as tf:
        if hasattr(tarfile, "data_filter"):
            tf.extractall(dest, filter="data")
        else:
            tf.extractall(dest)
    return dest


def collect(root_dir, fname):
    r = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", f"tests/{fname}"],
        cwd=str(root_dir), capture_output=True, encoding="utf-8", timeout=300,
    )
    ids = [l.strip() for l in r.stdout.splitlines() if "::" in l]
    return r.returncode, ids, r.stdout + r.stderr


@pytest.fixture(scope="module")
def parent_tree(tmp_path_factory):
    return export_tree(first_parent(), tmp_path_factory.mktemp("parent_B29"))


@pytest.fixture(scope="module")
def head_tree(tmp_path_factory):
    return export_tree("HEAD", tmp_path_factory.mktemp("head_B29"))


# ---------- INV-1: канон часов корректен и единственен ----------

def test_inv_1_corpus_is_22_folders_equal_canon():
    # B13-P5: смена ожидаемого состояния — 22 → 23 (П5 создан, ADR 0031 D4); B13-P6: 23 → 24 (ADR 0032 D7)
    assert len(CORPUS) == 24, sorted(CORPUS)
    assert set(CORPUS) == set(hc.PAIRS), (set(CORPUS) ^ set(hc.PAIRS))


@pytest.mark.parametrize("num", NUMS)
def test_inv_1_pairs_in_1_or_2_and_hours_formula(num):
    assert hc.PAIRS[num] in (1, 2), hc.PAIRS[num]
    assert hc.HOURS[num] == pytest.approx(1.5 * hc.PAIRS[num], abs=EPS)


def test_inv_1_two_pair_set_is_exactly_criterion_a_and_b():
    assert {n for n, v in hc.PAIRS.items() if v == 2} == TWO_PAIR
    # B13-P5: смена ожидаемого состояния — П5 перенесён из планируемых в PAIRS с той же 1 парой
    # B13-P6: смена ожидаемого состояния — П6 перенесён из планируемых в PAIRS с той же 1 парой; планируемых нет
    assert hc.PLANNED_PAIRS == {}
    assert hc.PAIRS["П5"] == 1 and hc.PAIRS["П6"] == 1


@pytest.mark.parametrize("num", NUMS)
def test_inv_1_no_passport_entries_in_lesson_readme(num):
    """ENV-60: паспорт убран из README занятия — записей **Время:** ровно 0 и нет строки `> **Курс:**`
    (до ENV-60 здесь была ровно одна запись, равная канону). Канон часов занятия — PLAN.md
    (test_inv_2_plan_kurs1_row_equals_canon). Детектор: возвращённый паспорт — красный."""
    text = read(CORPUS[num] / "README.md")
    found = TIME_RE.findall(text)
    assert found == [], f"{num}: паспорт вернулся в README, **Время:** {found}"
    assert "> **Курс:**" not in text, f"{num}: строка паспорта вернулась в README"


def test_inv_1_spec_canon_table_equals_module():
    assert canon_b29()["PAIRS"]["17"] == 1  # Q13: смена ожидаемого состояния (ADR 0007, ревизия Q13)
    hc = types.SimpleNamespace(**canon_b29())  # Q13: смена ожидаемого состояния (ADR 0007, ревизия Q13)
    rows = spec_canon_rows()
    assert len(rows) == 24, f"строк таблицы спеки: {len(rows)}"
    got = {n: (p, h) for n, p, h in rows}
    expect = {n: (hc.PAIRS[n], hc.HOURS[n]) for n in hc.PAIRS}
    expect.update({n: (hc.PLANNED_PAIRS[n], hc.PLANNED_HOURS[n]) for n in hc.PLANNED_PAIRS})
    assert got.keys() == expect.keys(), set(got) ^ set(expect)
    for n in expect:
        assert got[n][0] == expect[n][0], f"{n}: пар в спеке {got[n][0]}, в модуле {expect[n][0]}"
        assert got[n][1] == pytest.approx(expect[n][1], abs=EPS), f"{n}: часы в спеке {got[n][1]}, в модуле {expect[n][1]}"


def test_inv_1_canon_literals_identical_to_spec_text():
    assert canon_b29()["PAIRS"]["17"] == 1  # Q13: смена ожидаемого состояния (ADR 0007, ревизия Q13)
    hc = types.SimpleNamespace(**canon_b29())  # Q13: смена ожидаемого состояния (ADR 0007, ревизия Q13)
    spec = read(SPEC)
    for name in ("OBJEM_LINE", "NORM_LINE", "PLAN_RULE_LINE"):
        lit = getattr(hc, name)
        assert lit in spec, f"{name} из hours_canon не совпадает с текстом спеки"


def test_inv_1_canon_is_single_source_no_stale_totals_in_tests():
    """Старые итоги (62/65/46/…) не должны остаться в тестах задачи-часовых ожиданий.
    test_B10a/test_B10b исключены: они закреплены на своих TIP и спекой B29 не трогаются."""
    skip = {"hours_canon.py", "test_B29.py", "test_B10a.py", "test_B10b.py"}
    bad = {}
    for p in sorted(TESTS.glob("*.py")):
        if p.name in skip:
            continue
        for lit in STALE_LITERALS + ["22 занятия · 62 ч", "24 занятия · 65 ч", "17 занятий · 46 ч"]:
            if lit in read(p):
                bad.setdefault(p.name, []).append(lit)
    assert not bad, f"старые итоги в тестах: {bad}"


# ---------- INV-2: одно значение во всех копиях ----------

@pytest.mark.parametrize("num", NUMS)
def test_inv_2_course_readme_has_no_hours_and_lists_lesson(num):
    """README-PR: README курса больше не несёт колонку «Время (ч)» (таблицы заменены на «Лекции»/«Практики» со
    стр. 2 презентации — цели, умения, термины); занятие в них есть, часы по занятиям — канон PLAN.md
    (test_inv_2_plan_kurs1_row_equals_canon), сводка — строка «Объём» (INV-3)."""
    rows = {("П" + r[0] if len(r[0]) == 1 else r[0])
            for h, rs in md_tables(read(README_COURSE).splitlines())
            if h and h[0] == "№" for r in rs if r and re.fullmatch(r"\d\d|\d", r[0])}
    assert num in rows, f"{num}: нет строки в README курса"
    assert "Время (ч)" not in read(README_COURSE), "в README курса вернулась колонка часов"


@pytest.mark.parametrize("num", NUMS)
def test_inv_2_plan_kurs1_row_equals_canon(num):
    v = plan_kurs1_hours()["I." + num]
    assert float(v) == pytest.approx(hc.HOURS[num], abs=EPS), f"I.{num}: PLAN {v}"


def test_inv_2_plan_planned_rows_p5_p6_are_1_5():
    hrs = plan_kurs1_hours()
    assert float(hrs["I.П5"]) == 1.5 and float(hrs["I.П6"]) == 1.5, (hrs.get("I.П5"), hrs.get("I.П6"))


@pytest.mark.parametrize("num", SEMINAR_NUMS)
def test_inv_2_notebook_first_markdown_cell_equals_canon(num):
    nb = json.loads(read(CORPUS[num] / "practice.ipynb"))
    md = next(c for c in nb["cells"] if c.get("cell_type") == "markdown")
    src = "".join(md["source"]) if isinstance(md["source"], list) else md["source"]
    found = TIME_RE.findall(src)
    assert len(found) == 1, f"{num}: в первой markdown-ячейке {found}"
    assert float(found[0]) == pytest.approx(hc.HOURS[num], abs=EPS), f"{num}: ноутбук {found[0]}"


@pytest.mark.parametrize("num", NUMS)
def test_inv_2_all_copies_same_value(num):
    # ENV-60: паспорт README больше не копия часов (записей **Время:** в README занятия нет); копии —
    # README курса, PLAN.md и первая markdown-ячейка семинара.
    readme_text = read(CORPUS[num] / "README.md")
    assert TIME_RE.findall(readme_text) == [], f"{num}: паспорт вернулся в README занятия"
    values = {float(plan_kurs1_hours()["I." + num])}
    if num in SEMINAR_NUMS:
        nb = json.loads(read(CORPUS[num] / "practice.ipynb"))
        md = next(c for c in nb["cells"] if c.get("cell_type") == "markdown")
        src = "".join(md["source"]) if isinstance(md["source"], list) else md["source"]
        values.add(float(TIME_RE.findall(src)[0]))
    assert all(abs(v - hc.HOURS[num]) < EPS for v in values), f"{num}: значения {values}, канон {hc.HOURS[num]}"


# ---------- INV-3: итоги равны суммам и литералам ----------

def test_inv_3_objem_single_line_exact():
    objem = [l for l in read(README_COURSE).splitlines() if l.startswith("**Объём:**")]
    assert objem == [hc.OBJEM_LINE], objem


def test_inv_3_objem_pairs_equal_sums_of_canon():
    line = hc.OBJEM_LINE
    got = parse_objem(line)
    lectures = [n for n in CORPUS if n[0].isdigit()]
    seminars = [n for n in CORPUS if not n[0].isdigit()]
    assert sorted(lectures) == sorted(hc.LECTURES) and sorted(seminars) == sorted(hc.SEMINARS)
    lec_h = sum(hc.HOURS[n] for n in hc.LECTURES)
    sem_h = sum(hc.HOURS[n] for n in hc.SEMINARS)
    all_h = sum(hc.HOURS.values())
    planned_h = sum(hc.PLANNED_HOURS.values())
    # B13-P5: смена ожидаемого состояния — 22 → 23 занятия, 5 → 6 семинаров (ADR 0031 D4)
    # B13-P6: смена ожидаемого состояния — 23 → 24 занятия, 6 → 7 семинаров; четвёртая пара — итог плана (ADR 0032 D7)
    expect = [(24, all_h), (17, lec_h), (7, sem_h), (24, all_h + planned_h)]
    assert len(got) == 4, got
    for i, (g, e) in enumerate(zip(got, expect)):
        assert g[0] == e[0] and g[1] == pytest.approx(e[1], abs=EPS), f"пара {i}: строка {g}, по канону {e}"
    assert expect == [(24, 46.5), (17, 31.5), (7, 15.0), (24, 46.5)], expect  # Q13, B13-P5, B13-P6: смена ожидаемого состояния (ADR 0007, 0031, 0032)


def test_inv_3_norm_line_exact_and_next_to_objem():
    lines = read(README_COURSE).splitlines()
    idx = lines.index(hc.OBJEM_LINE)
    assert lines[idx + 1] == hc.NORM_LINE, lines[idx + 1]


def test_inv_3_plan_rule_line_is_line_6():
    lines = read(PLAN).splitlines()
    assert lines[5] == hc.PLAN_RULE_LINE, lines[5]


def test_inv_3_plan_itog_kurs1_literals_equal_sums_of_tables():
    itog = plan_itog_table(read(PLAN))
    k1 = {k: v[0] for k, v in itog.items()}
    assert k1["Теоретический блок"] == hc.ITOG["Теоретический блок"], k1
    assert k1["Практический блок"] == hc.ITOG["Практический блок"], k1
    assert k1["Итого"] == hc.ITOG["Итого"], k1
    tabs = plan_kurs1_tables()
    assert len(tabs) == 2, f"таблиц Курса I в PLAN: {len(tabs)}"
    th_hours = [float(r[tabs[0][0].index("Время (ч)")]) for r in tabs[0][1]]
    pr_hours = [float(r[tabs[1][0].index("Время (ч)")]) for r in tabs[1][1]]
    assert parse_itog_value(k1["Теоретический блок"]) == (len(th_hours), pytest.approx(sum(th_hours), abs=EPS))
    assert parse_itog_value(k1["Практический блок"]) == (len(pr_hours), pytest.approx(sum(pr_hours), abs=EPS))
    tot = parse_itog_value(k1["Итого"])
    assert tot == (len(th_hours) + len(pr_hours), pytest.approx(sum(th_hours) + sum(pr_hours), abs=EPS))
    assert tot == (24, pytest.approx(46.5, abs=EPS))  # Q13: смена ожидаемого состояния (ADR 0007, ревизия Q13)


def test_inv_3_plan_itog_course2_unchanged_vs_parent():
    old = plan_itog_table(git("show", f"{first_parent()}:PLAN.md"))
    new = plan_itog_table(read(PLAN))
    assert {k: v[1] for k, v in old.items()} == {k: v[1] for k, v in new.items()}, (old, new)


# ---------- INV-4: ADR 0007 (ревизия B29) и ADR 0009 ----------

def test_inv_4_adr7_status_mentions_revision():
    status = [l for l in read(ADR7[0]).splitlines() if l.startswith("**Статус:**")]
    assert status and "ревизия B29" in status[0], status


def test_inv_4_adr7_revision_section_terms():
    sec = adr7_revision_section()
    for term in ["P1.6", "ADR 0008", "1.5 ч", "ADR 0009"]:
        assert term in sec, f"в разделе ревизии B29 нет подстроки {term!r}"


def test_inv_4_adr7_revision_table_24_rows_equal_canon():
    assert canon_b29()["PAIRS"]["17"] == 1  # Q13: смена ожидаемого состояния (ADR 0007, ревизия Q13)
    hc = types.SimpleNamespace(**canon_b29())  # Q13: смена ожидаемого состояния (ADR 0007, ревизия Q13)
    sec = adr7_revision_section()
    rows = re.findall(r"^\| (\d\d|П\d) \| (\d) \| ([\d.]+) \|\s*$", sec, re.M)
    assert len(rows) == 24, f"строк таблицы ревизии: {len(rows)}"
    got = {n: (int(p), float(h)) for n, p, h in rows}
    expect = {n: (hc.PAIRS[n], hc.HOURS[n]) for n in hc.PAIRS}
    expect.update({n: (hc.PLANNED_PAIRS[n], hc.PLANNED_HOURS[n]) for n in hc.PLANNED_PAIRS})
    assert got.keys() == expect.keys(), set(got) ^ set(expect)
    for n in expect:
        assert got[n][0] == expect[n][0] and got[n][1] == pytest.approx(expect[n][1], abs=EPS), (n, got[n], expect[n])


def test_inv_4_adr7_revision_totals_lines():
    sec = adr7_revision_section()
    assert any("42 ч" in l for l in sec.splitlines()), "нет строки с «42 ч»"
    assert any("45 ч" in l for l in sec.splitlines()), "нет строки с «45 ч»"


def test_inv_4_adr7_old_terms_kept_for_b08_inv5():
    text = read(ADR7[0])
    for term in ["README-под-факт", "Модуль 0", "B28", "e1-instructional-designer", "середин", "ADR 0003"]:
        assert term in text, f"в ADR 0007 нет подстроки {term!r} (тест B08 INV-5)"


def test_inv_4_adr9_status_and_sections():
    status = [l for l in read(ADR9[0]).splitlines() if l.startswith("**Статус:**")]
    assert status and "заменён в части часов" in status[0] and "B29" in status[0], status
    text = read(ADR9[0])
    assert "## B10a" in text and "## B10b" in text, "нет разделов ## B10a / ## B10b"


# ---------- INV-5: тесты сменили ожидания без ослабления ----------

@pytest.mark.parametrize("fname", IMPORTING_TESTS)
def test_inv_5_imports_hours_canon(fname):
    text = read(TESTS / fname)
    assert re.search(r"^(import hours_canon\b|from hours_canon import)", text, re.M), f"{fname}: нет импорта hours_canon"


@pytest.mark.parametrize("fname", IMPORTING_TESTS)
def test_inv_5_no_stale_hour_literals_outside_comments_docstrings(fname):
    bad = []
    for lineno, val in literal_strings_no_docstrings(TESTS / fname):
        if isinstance(val, str):
            bad += [(lineno, lit) for lit in STALE_LITERALS if lit in val]
        elif isinstance(val, float) and val in (63.25, 66.25, 47.25):
            bad.append((lineno, val))
    assert not bad, f"{fname}: устаревшие литералы в коде: {bad}"


@pytest.mark.parametrize("fname", CHANGED_TESTS)
def test_inv_5_no_skip_xfail_added_in_b29_commits(fname):
    added = []
    for sha, par in b29_commits():
        d = git("diff", "-U0", par, sha, "--", f"tests/{fname}")
        added += [l for l in d.splitlines()
                  if l.startswith("+") and not l.startswith("+++") and re.search(r"skip|xfail", l, re.I)]
    assert not added, f"{fname}: добавлены skip/xfail коммитами B29: {added}"


@pytest.mark.parametrize("fname", CHANGED_TESTS)
def test_inv_5_skip_xfail_count_not_increased(fname):
    old = len(re.findall(r"skip|xfail", git("show", f"{first_parent()}:tests/{fname}"), re.I))
    new = len(re.findall(r"skip|xfail", read(TESTS / fname), re.I))
    assert new <= old, f"{fname}: skip/xfail {old} → {new}"


@pytest.mark.parametrize("fname", CHANGED_TESTS)
def test_inv_5_collected_tests_not_fewer_than_parent(fname, parent_tree, head_tree):
    rc0, ids0, log0 = collect(parent_tree, fname)
    rc1, ids1, log1 = collect(head_tree, fname)
    assert rc0 == 0, f"collect на родителе: rc={rc0}\n{log0[-1500:]}"
    assert rc1 == 0, f"collect на HEAD: rc={rc1}\n{log1[-1500:]}"
    missing = sorted(set(ids0) - set(ids1))
    retired = _retired_params(fname, parent_tree, head_tree, ids1)   # ENV-63a: параметры снятых строк пререквизитов
    assert not [m for m in missing if m not in retired], f"пропали тесты относительно родителя: {[m for m in missing if m not in retired]}"
    assert not [r for r in retired if r in ids1], "снятые параметры вернулись в коллекцию"
    assert len(ids1) >= len(ids0) - len(retired), f"собрано {len(ids1)} < {len(ids0)} − {len(retired)} (снятые ENV-56a)"


# ENV-63a: параметризация test_B08::test_inv_4_prereq_key_row_has_all_numbers идёт по строкам таблицы пререквизитов
# README (PREREQ_KEYS). ENV-56a (d9bf1d4, спека ENV-56 §A, ADR 0042 «Слой ENV-56a») сократила таблицу до трёх строк —
# параметры снятых строк пропали из коллекции. Это не потеря проверок: снятие строк — само инвариант HEAD
# (PREREQ_REMOVED и test_inv_4_prereq_section_placed_and_structured). Пропущены могут быть ровно id этой параметризации
# с ключами, снятыми из PREREQ_KEYS (сверка литералов родителя и HEAD по ast, без импорта), и ни один иной тест.
RETIRED_PARAMS = {"test_B08.py": "test_inv_4_prereq_key_row_has_all_numbers"}


def _literal(src, name):
    """Значение литерала `name = [...]` из исходника теста (ast.literal_eval), без импорта модуля."""
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise AssertionError(f"в исходнике нет литерала {name}")


def _retired_params(fname, parent_tree, head_tree, ids1):
    """ENV-63a: id параметров, пропавших из коллекции HEAD вместе со снятыми строками пререквизитов (пусто для
    файлов вне RETIRED_PARAMS): ключи PREREQ_KEYS родителя, которых нет в PREREQ_KEYS HEAD; HEAD обязан назвать снятые
    строки (PREREQ_REMOVED) и держать тест, снимающий их; параметры HEAD — ровно по его PREREQ_KEYS."""
    if fname not in RETIRED_PARAMS:
        return set()
    test = RETIRED_PARAMS[fname]
    src0, src1 = (read(Path(tree) / "tests" / fname) for tree in (parent_tree, head_tree))
    keys0 = [k for k, _ in _literal(src0, "PREREQ_KEYS")]
    keys1 = [k for k, _ in _literal(src1, "PREREQ_KEYS")]
    gone = [k for k in keys0 if k not in keys1]
    assert gone and len(keys1) < len(keys0), f"PREREQ_KEYS не сокращались: {keys0} → {keys1}"
    assert _literal(src1, "PREREQ_REMOVED"), "HEAD не называет снятые строки пререквизитов (PREREQ_REMOVED)"
    assert "def test_inv_4_prereq_section_placed_and_structured" in src1 and "ENV-56a" in src1, \
        "HEAD не держит тест, снимающий строки пререквизитов (ENV-56a)"
    live = {f"tests/{fname}::{test}[{ascii_escaped(k)}]" for k in keys1}   # pytest экранирует не-ASCII id при сборке
    assert {i for i in ids1 if i.startswith(f"tests/{fname}::{test}[")} == live, "параметры HEAD вне его PREREQ_KEYS"
    return {f"tests/{fname}::{test}[{ascii_escaped(k)}]" for k in gone}


def test_inv_5_b08_inv1_collects_21_params_and_reads_revision(head_tree):
    rc, ids, log = collect(head_tree, "test_B08.py")
    assert rc == 0, log[-1500:]
    inv1 = [i for i in ids if "test_inv_1_hours_recomputed_from_audit_rule" in i]
    assert len(inv1) == 21, f"параметров test_inv_1_hours_recomputed_from_audit_rule: {len(inv1)}"
    text = read(TESTS / "test_B08.py")
    assert 'B08_REV = "e31f672"' in text, "test_B08 не читает ревизию e31f672"
    git("cat-file", "-e", "e31f672^{commit}")


# ---------- INV-6: бэклог ----------

def backlog_sections():
    text = read(BACKLOG)
    head = text.split("\n## P0", 1)[0]
    secs = {}
    for part in re.split(r"^(?=#{2,3} )", text, flags=re.M):
        m = re.match(r"^### (B\d+[a-z]?) ·", part)
        if m:
            secs[m.group(1)] = part
    return head, secs, text


def _field(body, name):
    m = re.search(r"^\*\*" + name + r":\*\*\s*(.*)$", body, re.M)
    return m.group(1).strip() if m else None


def test_inv_6_header_rule_present():
    head, _, _ = backlog_sections()
    assert "больше 3 дней" in head and "декомпозиц" in head, head[:400]


def test_inv_6_l_tasks_not_done_marked_exactly():
    _, secs, _ = backlog_sections()
    got = set()
    for tid, body in secs.items():
        status = _field(body, "Статус") or ""
        effort = _field(body, "Трудоёмкость") or ""
        if status.startswith("done") or not effort:
            continue
        if not re.search(r"(?<![A-Za-zА-Яа-я])L(?![A-Za-zА-Яа-я])", effort.split(" · ")[0]):
            continue
        if "**Декомпозиция" in body:
            continue
        got.add(tid)
        assert "декомпозировать перед взятием" in effort, f"{tid}: {effort!r}"
    assert got == EXPECTED_L_BACKLOG, f"L-задачи: {sorted(got)}, ожидались {sorted(EXPECTED_L_BACKLOG)}"


def test_inv_6_b29_in_p1_before_b10():
    _, secs, text = backlog_sections()
    assert "B29" in secs and "B10" in secs, "нет B29 или B10 в бэклоге"
    p1 = text.index("\n## P1")
    p2 = text.index("\n## P2")
    assert p1 < text.index(secs["B29"]) < text.index(secs["B10"]) < p2


# ---------- INV-7: исполняемость и границы ----------

def test_inv_7_site_build_exit_zero(built_site):
    r = built_site.proc
    assert r.returncode == 0, f"код {r.returncode}\n{r.stderr[-1500:]}"


def _allowed(f):
    if re.fullmatch(re.escape(COURSE_DIR) + r"/[^/]+/README\.md", f):
        return True
    if re.fullmatch(re.escape(COURSE_DIR) + r"/(П3|П4)\. [^/]+/practice\.ipynb", f):
        return True
    if re.fullmatch(r"docs/decisions/000[79]-[^/]+\.md", f):
        return True
    if re.fullmatch(r"reports/(coder|tester|reviewer)-B29\.md", f):  # учётные файлы DoD (как DOD_ACCOUNTING B08)
        return True
    return f in {
        COURSE_DIR + "/README.md", "PLAN.md", "IMPROVEMENT-BACKLOG.md", "docs/PROGRESS.md",
        "tests/hours_canon.py", "tests/test_B29.py", "tests/test_B02.py", "tests/test_B05.py",
        "tests/test_B07a.py", "tests/test_B07c.py", "tests/test_B08.py", "tests/README.md",
        "specs/B29.md",
    }


def test_inv_7_b29_commits_touch_only_allowed_files():
    bad = sorted(f for f in b29_files() if not _allowed(f))
    assert not bad, f"файлы коммитов B29 вне «Можно менять»: {bad}"


@pytest.mark.parametrize("num", ["П3", "П4"])
def test_inv_7_seminar_notebook_diff_is_one_line(num):
    rel = f"{COURSE_DIR}/{CORPUS[num].name}/practice.ipynb"
    lines = b29_diff_lines(rel)
    assert len(lines) == 2 and [s for s, _ in lines] == ["-", "+"], lines
    assert "**Время:**" in lines[0][1] and "**Время:**" in lines[1][1], lines


@pytest.mark.parametrize("num", NUMS)
def test_inv_7_course_readme_changes_only_passport_line(num):
    rel = f"{COURSE_DIR}/{CORPUS[num].name}/README.md"
    lines = b29_diff_lines(rel)
    if not lines:
        return
    assert all("**Время:**" in t for _, t in lines), lines
    assert sorted(s for s, _ in lines) == ["+", "-"], lines


def test_inv_7_lectures_and_course2_untouched():
    for f in b29_files():
        assert not f.endswith("lecture.ipynb"), f
        assert not f.startswith("2. Causal Inference/") and not f.startswith("site/"), f
