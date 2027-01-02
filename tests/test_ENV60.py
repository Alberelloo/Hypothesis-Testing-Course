"""ENV-60: паспорт `> **Курс:** …` убран из README занятий исходника — один источник правды (CLAUDE.md §3.3).

Было: README каждого занятия начиналось строкой-паспортом
`> **Курс:** Дизайн и анализ экспериментов · **Мини-блок:** … · **Время:** 1.5 ч · **Статус:** ✅ готово`
(практики: `· **Тип:** семинар · … · **Опирается на:** … ·`), т.е. часы/статус/опоры жили в четырёх местах
(README занятия, README курса, PLAN.md, шапка ноутбука семинара). Стало (ENV-60):

- в README занятий исходника паспорта нет; после H1 ровно одна пустая строка, затем раздел `## `;
- канон часов, статуса, мини-блоков и опор практик — PLAN.md (таблицы «Теоретический блок» и
  «Практический блок» Курса I, строки `| I.<NN|ПN> |`); `tests/hours_canon.py` — ожидания тестов,
  сверяемые с PLAN.md (B02/B29/ENV-56 и здесь);
- копии, остающиеся в исходнике: таблицы README курса (часы, опоры; без статуса — ENV-56a) и шапка
  ноутбука семинара (cell 0: `**Время:**`, `**Опирается на:**`; П5–П7 — полная строка с `**Курс:**`,
  `**Тип:**`, `**Статус:**`); ноутбуки ENV-60 не менял.

Инварианты (задание формана, п. 1–4):

- ENV-60-1 `test_env60_1_no_passport_in_lesson_readmes`: в 24 README нет ни строки `> **Курс:**`, ни полей
  «Курс/Мини-блок/Время/Статус/Опирается на»; после H1 одна пустая строка, затем `## `.
- ENV-60-2 `test_env60_2_plan_rows_are_canon`: PLAN.md, 24 строк `| I.<id> |`: часы = `hours_canon.HOURS`,
  статус ✅, опоры практик = колонке README курса, мини-блок лекции непустой.
- ENV-60-3 `test_env60_3_notebook_header_copy_equals_plan`: шапка ноутбука семинара (cell 0) = PLAN.md по
  часам и опорам (П5–П7 — ещё `**Тип:** семинар`, `**Статус:** ✅ готово`).
- ENV-60-4 `test_env60_4_site_build_ok_and_header_without_readme_passport`: сайт (source) собирается rc 0
  (`lessons: 24`, `env: lessons …, slides …` — число слайдов из манифеста, ENV-68); шапка страницы занятия не получает паспорт из README
  (у лекций и П1–П4 на странице нет `**Курс:**`; у П5–П7 строка — из шапки ноутбука, не из README).
- ENV-60-5 `test_env60_5_lectoriy_hours_equal_canon`: «Лекторий» (source): `hours` 24 занятий = канон, подписи
  титульных слайдов `data/<slug>.json` — «<тип> · <часы> ч» из канона. ENV-60-fix2: `env/build.py::_plan_hours` берёт
  часы из PLAN.md разбором кита (`export.py::_plan_lessons` — тот же, что кладёт `items[].hours` экспорта), паспорт
  README больше не нужен — строгий `xfail` снят. `test_env60_5_plan_hours_canon_and_detectors`: `_plan_hours` = канон
  для 24 занятий; занятие вне Курса I (синтетика тестов) — None; битая строка PLAN.md — BuildError с id занятия.
- ENV-60-6 `test_env60_6_export_hours_equal_canon` / `test_env60_6_export_detects_broken_plan_rows`: экспорт берёт
  часы и опоры из канона PLAN.md (`export.py::_plan_lessons` / `_plan_item`, ENV-60-fix): 24 занятия = `hours_canon`,
  опоры практик = `DEPS`; нет строки занятия, нет числа в «Время», время не кратно 1.5, опора не `I.<id>` — ExportError.
- ENV-60-7 `test_env60_7_detectors_red_when_passport_returns`: детектор на копии README с возвращённым
  паспортом (оба вида строки) — красный; на исходнике — без замечаний.
"""
import importlib.util
import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hours_canon as hc  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
COURSE = ROOT / "1. Дизайн и анализ экспериментов"
# practice-kit/kit/export.py — только чтение (импорт модуля, без запуска CLI): _plan_lessons/_plan_item — часы и опоры читки
_EXPORT_SPEC = importlib.util.spec_from_file_location("env60_export", str(ROOT / "practice-kit" / "kit" / "export.py"))
EXPORT = importlib.util.module_from_spec(_EXPORT_SPEC)
_EXPORT_SPEC.loader.exec_module(EXPORT)
COURSE_README = COURSE / "README.md"
PLAN = ROOT / "PLAN.md"
DIR_RE = re.compile(r"^(\d\d|П\d)\. ")

PASSPORT_PREFIX = "> **Курс:**"
PASSPORT_MARKS = ("**Курс:**", "**Мини-блок:**", "**Время:**", "**Статус:**", "**Опирается на:**", "**Тип:**")
TIME_RX = re.compile(r"\*\*Время:\*\*\s*([\d.]+)\s*ч")
DEPS_RX = re.compile(r"\*\*Опирается на:\*\*\s*([^·\n]+?)\s*(?:·|$)")

# Опоры практик — канон PLAN.md (колонка «Опирается на»), та же запись, что в README курса.
DEPS = {
    "П1": ["01", "02"], "П2": ["02", "04", "П1"], "П3": ["02", "05", "06"], "П4": ["04", "07", "09", "П2"],
    "П5": ["13"], "П6": ["12"], "П7": ["02", "03", "04", "05", "06", "П2"],   # PLAN-REG: П5↔П6
}
# Обе исторические формы строки (лекция / семинар) — для детектора возврата.
PASSPORT_LECTURE = "> **Курс:** Дизайн и анализ экспериментов · **Мини-блок:** M1 Основы вывода · **Время:** 1.5 ч · **Статус:** ✅ готово"
PASSPORT_SEMINAR = ("> **Курс:** Дизайн и анализ экспериментов · **Тип:** семинар · **Время:** 1.5 ч · "
                    "**Опирается на:** 01, 02 · **Статус:** ✅ готово")


def read(path):
    return Path(path).read_text(encoding="utf-8")


def corpus():
    out = {}
    for p in sorted(COURSE.iterdir()):
        m = DIR_RE.match(p.name)
        if p.is_dir() and m:
            out[m.group(1)] = p
    return out


CORPUS = corpus()
ALL_NUMS = sorted(CORPUS, key=lambda n: (n[0] == "П", int(n[1:])))
LECTURES = [n for n in ALL_NUMS if n[0].isdigit()]
SEMINARS = [n for n in ALL_NUMS if n[0] == "П"]
ENV_ID = {n: f"1.{n}" for n in ALL_NUMS}          # id занятия в манифесте «Лектория» и H1 страницы сайта
PAGE = {n: (f"course-1/l{n}.ipynb" if n[0].isdigit() else f"course-1/p{n[1:]}.ipynb") for n in ALL_NUMS}


# ---------------------------------------------------------------- детектор и читатели канона
def passport_problems(text):
    """Замечания ENV-60 к README занятия: строка паспорта или любое поле паспорта в тексте."""
    out = []
    lines = [l for l in text.splitlines() if l.startswith(PASSPORT_PREFIX)]
    out += [f"строка паспорта: {l}" for l in lines]
    out += [f"поле паспорта «{m}»" for m in PASSPORT_MARKS if m in text]
    return out


def plan_row(num):
    """Ячейки строки PLAN.md «| I.<num> |»: теория [id, мини-блок, тема, что внутри, время, статус];
    практика [id, тема, что внутри, время, опоры (I.xx), данные, статус]."""
    rows = [l for l in read(PLAN).splitlines() if l.startswith(f"| I.{num} |")]
    assert len(rows) == 1, (num, rows)
    return [c.strip() for c in rows[0].strip().strip("|").split("|")]


def plan_hours(num):
    return float(plan_row(num)[3] if num[0] == "П" else plan_row(num)[4])


def plan_deps(num):
    return [x.strip()[2:] for x in plan_row(num)[4].split(",")] if num[0] == "П" else []


def course_readme_rows():
    """{num: {заголовок: значение}} из таблиц README курса (README-PR: «Лекции»/«Практики» со стр. 2
    презентации; номера практик 1…7 → «П1»…«П7»)."""
    out, header = {}, None
    for ln in read(COURSE_README).splitlines():
        if ln.startswith("### "):
            header = None
            continue
        if not ln.startswith("|"):
            continue
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if cells and cells[0] == "№":
            header = cells
            continue
        if header and cells and re.fullmatch(r"\d\d|\d", cells[0]):
            num = cells[0] if len(cells[0]) == 2 else "П" + cells[0]
            out[num] = dict(zip(header, cells))
    return out


def notebook_header(num):
    nb = json.loads((CORPUS[num] / "practice.ipynb").read_text(encoding="utf-8"))
    src = "".join(nb["cells"][0]["source"])
    return next((l for l in src.splitlines() if l.startswith("> **")), "")


def site_page_cells(path):
    nb = json.loads(Path(path).read_text(encoding="utf-8"))
    return ["".join(c["source"]) for c in nb["cells"] if c.get("cell_type") == "markdown"]


# ---------------------------------------------------------------- ENV-60-1: паспорт убран, структура цела
@pytest.mark.parametrize("num", ALL_NUMS)
def test_env60_1_no_passport_in_lesson_readmes(num):
    text = read(CORPUS[num] / "README.md")
    assert passport_problems(text) == [], f"{num}: {passport_problems(text)}"
    lines = text.splitlines()
    assert re.match(rf"^# {re.escape(num)}\. \S", lines[0]), f"{num}: первая строка {lines[0]!r}"
    assert lines[1] == "", f"{num}: после H1 ожидается одна пустая строка, got {lines[1]!r}"
    assert lines[2].startswith("## "), f"{num}: третья строка ожидается разделом «## », got {lines[2]!r}"
    assert not (lines[0].endswith(" ") or text.startswith("\n")), f"{num}: мусор вокруг H1"


def test_env60_1_no_passport_in_course_and_root_readme():
    """Корневой и README курса полей паспорта не несут (часы — в таблицах, статус — только PLAN.md)."""
    for p in (COURSE_README, ROOT / "README.md"):
        t = read(p)
        assert not [l for l in t.splitlines() if l.startswith(PASSPORT_PREFIX)], p
        for mark in ("**Курс:**", "**Время:**", "**Статус:**", "**Опирается на:**", "**Тип:**"):
            assert mark not in t, f"{p.name}: «{mark}»"
    assert len(CORPUS) == 24 and len(ALL_NUMS) == 24


# ---------------------------------------------------------------- ENV-60-2: PLAN.md — канон
@pytest.mark.parametrize("num", ALL_NUMS)
def test_env60_2_plan_rows_are_canon(num):
    cells = plan_row(num)
    assert float(cells[3] if num[0] == "П" else cells[4]) == pytest.approx(hc.HOURS[num]), (num, cells)
    assert cells[-1] == "✅", (num, cells[-1])
    # README-PR: таблицы README курса заменены на «Лекции»/«Практики» со стр. 2 презентации — часов и опор по
    # занятиям там больше нет; канон — PLAN.md (сверка PLAN.md ↔ hours_canon выше и в тесте INV-1).
    if num[0] == "П":
        assert len(cells) == 7 and cells[4].split(", ") and all(x.startswith("I.") for x in cells[4].split(", ")), cells
        assert plan_deps(num) == DEPS[num], (num, cells)
    else:
        assert len(cells) == 6 and cells[1].strip(), (num, cells)


def test_env60_2_hours_canon_sums_match_plan():
    """Часы PLAN.md (Курс I) = hours_canon: суммы теории/практики и строки «Итог» — из канона."""
    rows = {n: plan_row(n) for n in ALL_NUMS}
    assert len(rows) == 24
    assert set(course_readme_rows()) == set(ALL_NUMS), "в таблицах README курса не все 24 занятия"
    theory = sum(float(rows[n][4]) for n in LECTURES)
    practice = sum(float(rows[n][3]) for n in SEMINARS)
    assert theory == pytest.approx(sum(hc.HOURS[n] for n in hc.LECTURES)) == pytest.approx(31.5), theory
    assert practice == pytest.approx(sum(hc.HOURS[n] for n in hc.SEMINARS)) == pytest.approx(15), practice
    plan = read(PLAN)
    assert f"| Теоретический блок | {hc.ITOG['Теоретический блок']} |" in plan
    assert f"| Практический блок | {hc.ITOG['Практический блок']} |" in plan
    assert f"**{hc.ITOG['Итого']}**" in plan
    assert hc.OBJEM_LINE.startswith("**Объём:** 24 занятия · 46.5 ч (17 лекций · 31.5 ч, 7 семинаров · 15 ч)")
    assert read(COURSE_README).count(hc.OBJEM_LINE) == 1 and read(COURSE_README).count(hc.NORM_LINE) == 1


# ---------------------------------------------------------------- ENV-60-3: копия в шапке ноутбука
@pytest.mark.parametrize("num", SEMINARS)
def test_env60_3_notebook_header_copy_equals_plan(num):
    line = notebook_header(num)
    assert line, f"{num}: в cell 0 нет шапки `> **…**`"
    time = TIME_RX.search(line)
    deps = DEPS_RX.search(line)
    assert time and float(time.group(1)) == pytest.approx(plan_hours(num)) == pytest.approx(hc.HOURS[num]), (num, line)
    got = [x.strip() for x in deps.group(1).split(",")] if deps else []
    assert got == plan_deps(num) == DEPS[num], (num, line)
    if num in ("П5", "П6", "П7"):
        assert line.startswith(PASSPORT_PREFIX) and "**Тип:** семинар" in line and line.endswith("**Статус:** ✅ готово"), line
        assert plan_row(num)[-1] == "✅"
    else:
        assert not line.startswith(PASSPORT_PREFIX) and "**Курс:**" not in line, line


@pytest.mark.parametrize("num", LECTURES)
def test_env60_3_lecture_notebooks_have_no_passport(num):
    nb = json.loads((CORPUS[num] / "lecture.ipynb").read_text(encoding="utf-8"))
    head = "".join("".join(c["source"]) for c in nb["cells"][:2] if c.get("cell_type") == "markdown")
    assert passport_problems(head) == [], f"{num}: в первых ячейках лекции {passport_problems(head)}"


# ---------------------------------------------------------------- ENV-60-4: сайт (source)
def test_env60_4_site_build_ok_and_header_without_readme_passport(built_site):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    # ENV-68 (ENV-181): число слайдов и занятий в строке «env:» — из манифеста сборки (`env/manifest.json`,
    # `lessons[*].slides`), а не литералом: следующее добавление слайда тестов не трогает. `lessons: 24` — число
    # занятий корпуса, проверяется отдельно и задачей не менялось.
    assert "lessons: 24" in built_site.proc.stdout
    manifest = json.loads((built_site.out / "env" / "manifest.json").read_text(encoding="utf-8"))
    lessons = manifest["lessons"]
    slides = sum(l["slides"] for l in lessons)
    assert f"env: lessons {len(lessons)}, slides {slides}" in built_site.proc.stdout
    docs = built_site.out / "docs"
    for num in ALL_NUMS:
        cells = site_page_cells(docs / PAGE[num])
        assert cells and cells[0].startswith(f"# {ENV_ID[num]}. "), (num, cells[0][:40] if cells else None)
        joined = "\n".join(cells)
        assert "**Статус:**" not in joined and "**Мини-блок:**" not in joined, num
        kurs = [l for l in joined.splitlines() if l.startswith(PASSPORT_PREFIX)]
        if num in ("П5", "П6", "П7"):
            # строка — копия из шапки ноутбука (cell 0), не из README: README её больше не содержит;
            # сайт снимает «· **Статус:** …» (site/build_site.py::build_lesson) — остальное слово в слово
            expect = re.sub(r"\s*·\s*\*\*Статус:\*\*[^\n]*", "", notebook_header(num))
            assert expect != notebook_header(num) and len(kurs) == 1 and kurs[0] == expect, (num, kurs)
            assert read(CORPUS[num] / "README.md").find(kurs[0]) == -1
        else:
            assert kurs == [] and "**Курс:**" not in joined, (num, kurs)
            assert ("**Время:**" in joined) == (num[0] == "П"), num     # копия часов — только шапка семинара


# ---------------------------------------------------------------- ENV-60-5: «Лекторий» (source)
def _env_build():
    spec = importlib.util.spec_from_file_location("env60_build", str(ROOT / "env" / "build.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_env60_5_lectoriy_hours_equal_canon(built_site):
    """ENV-60-fix2: часы «Лектория» в source-режиме — канон PLAN.md (`env/build.py::_plan_hours`, разбор кита): те же
    значения, что экспорт кладёт в `items[].hours` для режима repo; подпись титульного слайда — «<тип> · <часы> ч»."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    env_dir = built_site.out / "env"
    lessons = json.loads((env_dir / "manifest.json").read_text(encoding="utf-8"))["lessons"]
    hours = {l["id"]: l["hours"] for l in lessons}
    assert len(hours) == 24, len(hours)
    label = {"theory": "Лекция", "practice": "Практика"}
    with_subtitle = 0
    for num in ALL_NUMS:
        assert hours[ENV_ID[num]] is not None, f"{num}: «Лекторий» без часов"
        assert float(hours[ENV_ID[num]]) == pytest.approx(hc.HOURS[num]) == pytest.approx(plan_hours(num)), num
        lesson = next(l for l in lessons if l["id"] == ENV_ID[num])
        data = json.loads((env_dir / lesson["data"]["path"]).read_text(encoding="utf-8"))
        subs = {s["subtitle"] for s in data["slides"] if "subtitle" in s}
        assert subs <= {f'{label[lesson["kind"]]} · {"%g" % hc.HOURS[num]} ч'}, (num, subs)
        with_subtitle += bool(subs)
    assert with_subtitle, "ни одно занятие не имеет титульного слайда с подписью — проверка подписей пуста"


def test_env60_5_plan_hours_canon_and_detectors(tmp_path, monkeypatch):
    """ENV-60-fix2: `_plan_hours` — часы из канона PLAN.md разбором кита (`export.py::_plan_lessons`): 24 занятия =
    `hours_canon.HOURS` = `items[].hours` экспорта (тот же разбор); занятие вне Курса I (синтетика тестов) — None;
    битая строка PLAN.md — BuildError с id занятия и текстом парсера (сборка не берёт часы откуда-то ещё)."""
    env = _env_build()
    plan = EXPORT._plan_lessons(read(PLAN))
    for num in ALL_NUMS:
        assert env._plan_hours(SimpleNamespace(id=ENV_ID[num])) == hc.HOURS[num] == EXPORT._plan_item(plan, num)[0], num
    assert env._plan_hours(SimpleNamespace(id="9.99")) is None                       # нет строки «| I.99 |»
    row = next(l for l in read(PLAN).splitlines() if l.startswith("| I.02 |"))
    broken = tmp_path / "PLAN.md"
    broken.write_text(read(PLAN).replace(row, _plan_row_edit(row, 4, "2")), encoding="utf-8")
    monkeypatch.setattr(env, "PLAN_PATH", broken)
    monkeypatch.setattr(env, "_PLAN", {})
    with pytest.raises(env.BuildError, match=re.escape("I.02 |")) as info:
        env._plan_hours(SimpleNamespace(id="1.05"))
    assert info.value.lesson == "1.05" and "кратно 1.5" in str(info.value)


# ---------------------------------------------------------------- ENV-60-6: экспорт (часы из PLAN.md, ENV-60-fix)
def test_env60_6_export_hours_equal_canon():
    """Экспорт читки берёт часы и опоры из канона PLAN.md, а не из паспорта README (его нет): 24 занятия =
    `hours_canon.HOURS`; опоры практик = `DEPS` (README занятий часами не обладают — `_plan_lessons` их не читает)."""
    plan = EXPORT._plan_lessons(read(PLAN))
    assert sorted(plan) == sorted(ALL_NUMS), sorted(plan)
    for num in ALL_NUMS:
        hours, deps = EXPORT._plan_item(plan, num)
        assert float(hours) == pytest.approx(hc.HOURS[num]) == pytest.approx(plan_hours(num)), (num, hours)
        assert deps == plan_deps(num), (num, deps)
        assert "**Время:**" not in read(CORPUS[num] / "README.md"), num               # паспорт README не источник


def _plan_row_edit(row, index, value):
    cells = [c.strip() for c in row.strip().strip("|").split("|")]
    cells[index] = value
    return "| " + " | ".join(cells) + " |"


@pytest.mark.parametrize("num", ["01", "02", "П1", "П7"])
def test_env60_6_export_detects_broken_plan_rows(num):
    """Детектор (ENV-60-fix): в PLAN.md нет строки занятия / нет числа в «Время» / время не кратно 1.5 / опора не
    `I.<id>` — экспорт отказывает (`ExportError` с id занятия), а не берёт часы откуда-то ещё; исходный PLAN.md чист."""
    text = read(PLAN)
    rows = [l for l in text.splitlines() if l.startswith(f"| I.{num} |")]
    assert len(rows) == 1 and text.count(rows[0]) == 1, (num, rows)
    row = rows[0]
    at = 3 if num[0] == "П" else 4                                              # колонка «Время»
    hours_cell = row.strip().strip("|").split("|")[at].strip()
    broken = {
        "нет числа в «Время»": _plan_row_edit(row, at, "—"),
        "время не кратно 1.5": _plan_row_edit(row, at, "2"),
        "лишняя ячейка": _plan_row_edit(row, at, hours_cell) + " x |",
    }
    reasons = {"нет числа в «Время»": "Время", "время не кратно 1.5": "кратно 1.5", "лишняя ячейка": "ячеек"}
    if num[0] == "П":
        broken["опора не занятие Курса I"] = _plan_row_edit(row, 4, "I.01, II.03")
        reasons["опора не занятие Курса I"] = "опора"
    plan = EXPORT._plan_lessons(text)
    assert plan[num] == (float(plan_row(num)[at]), plan_deps(num))             # исходная строка читается
    for name, plan_text in broken.items():
        with pytest.raises(EXPORT.ExportError, match=re.escape(f"I.{num} |")) as info:
            EXPORT._plan_lessons(plan_text)
        assert reasons[name] in str(info.value), (name, str(info.value))       # причина — по виду дефекта
    with pytest.raises(EXPORT.ExportError, match=re.escape("I.99 |") if num[0] != "П" else re.escape("I.П9 |")):
        EXPORT._plan_item(plan, "99" if num[0] != "П" else "П9")              # занятия нет в PLAN.md
    without = EXPORT._plan_lessons(text.replace(row + "\n", ""))
    assert num not in without and len(without) == 23
    with pytest.raises(EXPORT.ExportError, match=re.escape(f"I.{num} |")):      # строки нет — часы неизвестны
        EXPORT._plan_item(without, num)


# ---------------------------------------------------------------- ENV-60-7: детекторы
@pytest.mark.parametrize("num", ["01", "10", "П1", "П7"])
@pytest.mark.parametrize("passport", [PASSPORT_LECTURE, PASSPORT_SEMINAR])
def test_env60_7_detectors_red_when_passport_returns(num, passport):
    """Детектор ENV-60: паспорт, возвращённый в README (любая из двух исторических форм, на любой позиции),
    даёт замечание; исходник замечаний не имеет."""
    text = read(CORPUS[num] / "README.md")
    assert passport_problems(text) == []
    for lines in ([text.splitlines()[0], "", passport, *text.splitlines()[1:]],   # как было: H1, пусто, паспорт
                  [*text.splitlines(), "", passport],                               # в конец
                  [passport, *text.splitlines()]):                                  # первой строкой
        problems = passport_problems("\n".join(lines))
        assert any("строка паспорта" in p for p in problems), (num, problems)
        assert {"поле паспорта «**Время:**»", "поле паспорта «**Статус:**»"} <= set(problems), (num, problems)
    # сам детектор стреляет и на одно поле без строки паспорта
    assert passport_problems(text + "\n**Время:** 1.5 ч\n") == ["поле паспорта «**Время:**»"]
    assert passport_problems(text.replace("## ", "## **Мини-блок:** ", 1)) == ["поле паспорта «**Мини-блок:**»"]
