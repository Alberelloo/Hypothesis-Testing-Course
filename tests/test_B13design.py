"""Тесты B13-design: дизайн семинаров П5, П6 и «Найди поломку» (docs/seminar-designs/, ADR 0018).
INV-1…INV-7 из specs/B13-design.md.

Конвенции tests/README.md (регрессионные тесты задачи Bxx):
- объекты задачи — коммиты с темой, начинающейся с «B13-design:»; BASE = родитель первого из них;
- REV = последний коммит «B13-design:» (env B13DESIGN_REV переопределяет; B13DESIGN_REV=44d6168^ —
  демонстрация падения на состоянии до задачи, где каталога docs/seminar-designs/ ещё нет);
- файлы задачи = объединение файлов коммитов «B13-design:» против их родителей (INV-5);
- тексты дизайна, ADR и PROGRESS читаются с REV через git (ls-tree / show), а не из рабочего дерева;
- INV-7 собирает сайт в git worktree на REV во временной папке; worktree удаляется в finally;
- slow: вложенный прогон not-slow набора B01/B04/B12bank/B30 (INV-7, второй пункт).

Детекторы INV-6 — копии регэкспов из tests/test_B04.py (R1, RA, RB, INV-1) и tests/test_B01.py (OLD, INV-1b,
`[123]\\.П\\d+`). Совпадение строк исходников с копиями проверяет отдельный тест: импортировать модули
с побочными эффектами не нужно.
"""
import os
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import unquote

import pytest

ROOT = Path(__file__).resolve().parents[1]
TASK = "B13-design:"
DESIGN = "docs/seminar-designs"
INDEX = f"{DESIGN}/index.md"
P5 = f"{DESIGN}/p5-clusters.md"
P6 = f"{DESIGN}/p6-bayes-expected-loss.md"
BR = f"{DESIGN}/breakage-03.md"
SEMINARS = [P5, P6, BR]
ADR = "docs/decisions/0018-b13-seminar-designs.md"
ADR17 = "docs/decisions/0017-b12-bank.md"
NEW_FILES = [INDEX, P5, P6, BR, ADR]  # пять новых файлов: четыре в docs/seminar-designs/ и ADR 0018
UNIQUE_NAMES = {"p5-clusters.md", "p6-bayes-expected-loss.md", "breakage-03.md"}  # index.md в сайте есть везде

INDEX_HEADS = [
    "Назначение и статус", "Формат дизайна", "Сводка", "Общие требования к движку данных",
    "Шкала рубрики", "Что делается при реализации", "Расхождения с PLAN.md",
]
SEM_HEADS = [
    "Паспорт (проект)", "Цели обучения", "Место в маршруте", "Сценарий", "Ход занятия",
    "Поломки и ловушки", "Требования к движку данных", "Критерии успеха студента", "Рубрика",
    "Разминка", "Математическая корректность", "Открытые вопросы",
]
ENG_IDS = [f"ENG-{i}" for i in range(1, 8)]
HOURS_HEAD = ["Блок", "Минуты", "Что делает студент", "Уровень Блума"]
RUBRIC_HEAD = ["Критерий", "0 — не достигнут", "1 — частично", "2 — достигнут"]

# INV-2: паспорт по спеке — (Опирается на, Модуль) по файлам
PASSPORT_RE = re.compile(
    r"> \*\*Тип:\*\* семинар · \*\*Время:\*\* 1\.5 ч \(1 пара\) · \*\*Опирается на:\*\* [0-9П, ]+ · "
    r"\*\*Модуль:\*\* M[1-7] · \*\*Статус:\*\* дизайн"
)
PASSPORT_VALUES = {P5: ("02, 05, 06, 12", "M5"), P6: ("02, 13", "M6"), BR: ("02, 03, 04", "M3")}
TRAPS = {P5: {f"P5-T{i}" for i in range(1, 6)}, P6: {f"P6-T{i}" for i in range(1, 5)},
         BR: {f"BR-T{i}" for i in range(1, 5)}}
GOAL_END = re.compile(r"\((apply|analyze|evaluate)\)\.?$")
GOAL_BAN = re.compile(r"(?i)\bпонима|\bзнать\b")

# INV-6: детекторы — копии из tests/test_B04.py (INV-1) и tests/test_B01.py (INV-1b)
R1 = re.compile(r"(?i)значимо\s+не\s+(ухудш\w*|хуже|вырос\w*)")
RA = re.compile(r"(?i)(незначим\w*|не\s+значим\w*|значимо\s+не\s+измен\w*)")
RB = re.compile(r"(?i)(безопасн\w*|не\s+ухудшил\w*|вреда\s+нет|никакого\s+вреда|всё\s+выполнено)")
OLD_RE = re.compile(r"(?<![\d.,])(?:1\.0[1-8]|2\.0[1-9]|2\.1[01]|3\.0[12])(?![\d%])")
SEM_NUM_RE = re.compile(r"[123]\.П\d+")
PVAL_RE = re.compile(r"(?i)p(-value)?\s*(=|≈)\s*0[.,]\d")
B04_SRC = (ROOT / "tests" / "test_B04.py").read_text(encoding="utf-8")
B01_SRC = (ROOT / "tests" / "test_B01.py").read_text(encoding="utf-8")
DETECTOR_SRC = {
    "R1": (B04_SRC, r'R1 = re.compile(r"(?i)значимо\s+не\s+(ухудш\w*|хуже|вырос\w*)")'),
    "RA": (B04_SRC, r'RA = re.compile(r"(?i)(незначим\w*|не\s+значим\w*|значимо\s+не\s+измен\w*)")'),
    "RB": (B04_SRC, r'RB = re.compile(r"(?i)(безопасн\w*|не\s+ухудшил\w*|вреда\s+нет|никакого\s+вреда|всё\s+выполнено)")'),
    "OLD": (B01_SRC, r'OLD = r"(?:1\.0[1-8]|2\.0[1-9]|2\.1[01]|3\.0[12])"'),
    "SEM": (B01_SRC, r'pat = re.compile(r"[123]\.П\d+")'),
}

# INV-5: белый список файлов коммитов задачи (Границы спеки + тестер/ревьюер + спека и отчёт кодера)
ALLOWED_FILES = {
    INDEX, P5, P6, BR, ADR, "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md",
    "tests/test_B13design.py", "tests/README.md", "specs/B13-design.md",
    "reports/coder-B13-design.md", "reports/tester-B13-design.md", "reports/reviewer-B13-design.md",
}
FORBIDDEN_PREFIXES = ("1. Дизайн и анализ экспериментов/", "2. Causal Inference/", "site/", "PLAN.md", "README.md")


# ---------------------------------------------------------------- git
def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", check=True).stdout


def _task_commits():
    rows = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H\t%s").splitlines()]
    return [h for h, s in rows if s.startswith(TASK)]


def _files_of(commit):
    return {f for f in _git("show", "--name-only", "--format=", commit).splitlines() if f}


COMMITS = _task_commits()
assert COMMITS, "нет коммитов с темой «B13-design:»"
BASE = f"{COMMITS[0]}^"
REV = os.environ.get("B13DESIGN_REV", COMMITS[-1])
TASK_FILES = set().union(*(_files_of(c) for c in COMMITS))
REV_FILES = set(_git("ls-tree", "-r", "--name-only", REV).splitlines())


def _show(path, rev=None):
    """Текст файла на ревизии или None, если его там нет."""
    r = subprocess.run(["git", "-c", "core.quotepath=off", "show", f"{rev or REV}:{path}"], cwd=ROOT,
                       capture_output=True)
    return r.stdout.decode("utf-8") if r.returncode == 0 else None


TEXT = {p: _show(p) or "" for p in NEW_FILES}


# ---------------------------------------------------------------- разбор markdown
def _sections(text):
    """[(заголовок, тело)] по заголовкам «## » (не «###»); тело — до следующего «## »."""
    out, cur = [], None
    for ln in text.split("\n"):
        if ln.startswith("## "):
            cur = (ln[3:].strip(), [])
            out.append(cur)
        elif cur is not None:
            cur[1].append(ln)
    return [(h, "\n".join(b)) for h, b in out]


def _heads(text):
    return [h for h, _ in _sections(text)]


def _sec(text, head):
    """Тело раздела или пустая строка, если раздела нет (отсутствие ловит проверка списка H2)."""
    bodies = [b for h, b in _sections(text) if h == head]
    return bodies[0] if bodies else ""


SEP_RE = re.compile(r"^\|(\s*:?-{3,}:?\s*\|)+\s*$")


def _cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _table(body):
    """(шапка, строки данных) таблицы раздела. Строки данных — после шапки и разделителя «|---».
    Если разделителя нет, шапка None и строк нет."""
    lines = [ln.strip() for ln in body.split("\n") if ln.strip().startswith("|")]
    if len(lines) < 2 or not SEP_RE.match(lines[1]):
        return None, []
    return _cells(lines[0]), [_cells(ln) for ln in lines[2:]]


def _items(body):
    return [ln[2:].strip() for ln in body.split("\n") if ln.startswith("- ")]


def _replace_in_section(text, head, old, new):
    """Копия текста: в теле раздела первое вхождение old заменено на new (для негативных проверок)."""
    body = _sec(text, head)
    assert old in body, f"в разделе «{head}» нет {old!r} (синтетика неприменима)"
    return text.replace(body, body.replace(old, new, 1), 1)


# ---------------------------------------------------------------- проверки формата (INV-2)
def _passport_problems(text, deps, mod):
    lines = [ln.strip() for ln in _sec(text, "Паспорт (проект)").split("\n")]
    matches = [ln for ln in lines if PASSPORT_RE.fullmatch(ln)]
    if len(matches) != 1:
        return [f"строк паспорта по формату: {len(matches)}"]
    line = matches[0]
    probs = []
    if f"**Опирается на:** {deps} · " not in line:
        probs.append(f"«Опирается на» не равно «{deps}»: {line}")
    if f"**Модуль:** {mod} · " not in line:
        probs.append(f"«Модуль» не равен «{mod}»: {line}")
    return probs


def _goals_problems(text):
    body = _sec(text, "Цели обучения")
    items = _items(body)
    probs = []
    if not 1 <= len(items) <= 2:
        probs.append(f"пунктов целей {len(items)}")
    for it in items:
        if not GOAL_END.search(it):
            probs.append(f"цель без уровня Блума в конце: {it[-70:]!r}")
    m = GOAL_BAN.search(body)
    if m:
        probs.append(f"запрещённое слово в целях: {m.group(0)!r}")
    return probs


def _hours_problems(text):
    head, rows = _table(_sec(text, "Ход занятия"))
    probs = []
    if head != HOURS_HEAD:
        return probs + [f"шапка «Ход занятия»: {head}"]
    mins = []
    for r in rows:
        if len(r) != 4 or not re.fullmatch(r"\d+", r[1]):
            return probs + [f"строка «Ход занятия» не разобрана: {r}"]
        mins.append(int(r[1]))
    if sum(mins) != 90:
        probs.append(f"сумма минут {sum(mins)} != 90")
    if not rows or "Разминка" not in rows[0][0] or not 10 <= mins[0] <= 15:
        probs.append(f"первый блок не «Разминка» 10–15 мин: {rows[0] if rows else None}")
    if not rows or "Письменный вывод" not in rows[-1][0] or mins[-1] < 10:
        probs.append(f"последний блок не «Письменный вывод» ≥ 10 мин: {rows[-1] if rows else None}")
    return probs


def _rubric_problems(text):
    head, rows = _table(_sec(text, "Рубрика"))
    probs = []
    if head != RUBRIC_HEAD:
        probs.append(f"шапка рубрики: {head}")
    if not 4 <= len(rows) <= 6:
        probs.append(f"строк рубрики {len(rows)}")
    for r in rows:
        if len(r) != 4 or not all(r):
            probs.append(f"строка рубрики без 4 непустых ячеек: {r}")
    key = [r for r in rows if r and "(ключевой)" in r[0]]
    if len(key) != 1:
        probs.append(f"строк с «(ключевой)» в первой ячейке: {len(key)}")
    return probs


def _warmup_problems(text):
    items = _items(_sec(text, "Разминка"))
    probs = []
    if not 3 <= len(items) <= 5:
        probs.append(f"тем разминки {len(items)}")
    for it in items:
        if "*Источник:*" not in it:
            probs.append(f"тема без «*Источник:*»: {it[:70]!r}")
    return probs


# ---------------------------------------------------------------- покрытие ловушек (INV-3)
def _trap_ids(text):
    _, rows = _table(_sec(text, "Поломки и ловушки"))
    return [r[0] for r in rows if r]


def _mentions(body, id_):
    return re.search(rf"(?<![\w-]){re.escape(id_)}(?!\d)", body) is not None


def _coverage_gaps(text, ids):
    req = _sec(text, "Требования к движку данных")
    crit = _sec(text, "Критерии успеха студента")
    gaps = []
    for i in sorted(ids):
        if not _mentions(req, i):
            gaps.append((i, "нет в «Требования к движку данных»"))
        if not _mentions(crit, i):
            gaps.append((i, "нет в «Критерии успеха студента»"))
    return gaps


# ---------------------------------------------------------------- ссылки (INV-4)
LINK_RE = re.compile(r"\]\((<[^>\n]+>|[^)\s]+)\)")


def _local_targets(path, text):
    """[(цель как в тексте, нормализованный путь)] для локальных ссылок; внешние и якоря пропускаются."""
    out = []
    for m in LINK_RE.finditer(text):
        t = m.group(1)
        if t.startswith("<") and t.endswith(">"):
            t = t[1:-1]
        if not t or t.startswith(("http://", "https://", "mailto:", "#")):
            continue
        p = unquote(t.split("#", 1)[0])
        if not p:
            continue
        out.append((t, posixpath.normpath(posixpath.join(posixpath.dirname(path), p))))
    return out


# ---------------------------------------------------------------- детекторы (INV-6)
def _detector_hits(text):
    """Все срабатывания R1, R2 (RA и RB в одном абзаце), старой нумерации, [123].П, p-value по абзацам."""
    hits = []
    for p in re.split(r"\n\s*\n", text):
        snippet = p.strip()[:100]
        m = R1.search(p)
        if m:
            hits.append(f"R1 {m.group(0)!r}: {snippet!r}")
        if RA.search(p) and RB.search(p):
            hits.append(f"R2 (RA+RB): {snippet!r}")
        for name, rx in (("старая нумерация", OLD_RE), ("[123].П", SEM_NUM_RE), ("p-value", PVAL_RE)):
            m = rx.search(p)
            if m:
                hits.append(f"{name} {m.group(0)!r}: {snippet!r}")
    return hits


# ================================================================ INV-1 (структура)
def test_inv_1_design_dir_contains_exactly_four_files():
    """INV-1: в docs/seminar-designs/ ровно четыре файла: index и три семинара."""
    got = sorted(f for f in REV_FILES if f.startswith(DESIGN + "/"))
    assert got == sorted([INDEX] + SEMINARS), f"файлы папки на {REV}: {got}"


def test_inv_1_index_h2_sequence_equals_spec():
    """INV-1: список H2 в index.md — точное равенство 7 заголовкам спеки."""
    assert _heads(TEXT[INDEX]) == INDEX_HEADS, f"H2 index.md: {_heads(TEXT[INDEX])}"


@pytest.mark.parametrize("path", SEMINARS)
def test_inv_1_h2_sequence_equals_spec_for_seminar(path):
    """INV-1: список H2 файла семинара — точное равенство 12 заголовкам спеки."""
    assert _heads(TEXT[path]) == SEM_HEADS, f"{path}: H2 {_heads(TEXT[path])}"


def test_inv_1_summary_has_three_rows_and_spec_header():
    """INV-1: в «Сводка» 3 строки данных (шапка — как в спеке, «Требуемый результат», пункт 3)."""
    head, rows = _table(_sec(TEXT[INDEX], "Сводка"))
    assert head == ["Семинар", "Файл", "Модуль и место", "Опирается на", "Пары · часы", "Большая идея"], head
    assert len(rows) == 3, f"строк данных в «Сводка»: {len(rows)}"


def test_inv_1_eng_table_has_ids_eng1_to_eng7():
    """INV-1: в «Общие требования к движку данных» есть ID ENG-1…ENG-7."""
    _, rows = _table(_sec(TEXT[INDEX], "Общие требования к движку данных"))
    ids = {r[0] for r in rows if r}
    assert set(ENG_IDS) <= ids, f"нет ID: {sorted(set(ENG_IDS) - ids)}"


# ================================================================ INV-2 (форматы)
@pytest.mark.parametrize("path", SEMINARS)
def test_inv_2_passport_line_and_values(path):
    """INV-2: строка паспорта по регэкспу спеки; «Опирается на» и «Модуль» — по таблице значений."""
    deps, mod = PASSPORT_VALUES[path]
    assert not _passport_problems(TEXT[path], deps, mod), _passport_problems(TEXT[path], deps, mod)


@pytest.mark.parametrize("path", SEMINARS)
def test_inv_2_goals_one_or_two_items_with_bloom_and_no_banned_words(path):
    """INV-2: 1–2 пункта «- », каждый оканчивается на (apply)/(analyze)/(evaluate); нет «понимать»/«знать»."""
    assert not _goals_problems(TEXT[path]), _goals_problems(TEXT[path])


@pytest.mark.parametrize("path", SEMINARS)
def test_inv_2_hours_sum_90_warmup_first_and_writeup_last(path):
    """INV-2: сумма минут «Ход занятия» = 90; первый блок — «Разминка» 10–15; последний — «Письменный вывод» ≥ 10."""
    assert not _hours_problems(TEXT[path]), _hours_problems(TEXT[path])


@pytest.mark.parametrize("path", SEMINARS)
def test_inv_2_rubric_header_rows_and_single_key_criterion(path):
    """INV-2: шапка рубрики точная; 4–6 строк по 4 непустые ячейки; ровно одна первая ячейка с «(ключевой)»."""
    assert not _rubric_problems(TEXT[path]), _rubric_problems(TEXT[path])


@pytest.mark.parametrize("path", SEMINARS)
def test_inv_2_warmup_3_to_5_items_with_source(path):
    """INV-2: в «Разминка» 3–5 пунктов, в каждом «*Источник:*»."""
    assert not _warmup_problems(TEXT[path]), _warmup_problems(TEXT[path])


def test_inv_2_negative_minutes_sum_detected():
    """INV-2 (синтетика): в П5 сумма минут 91 — проверка минут падает."""
    broken = _replace_in_section(TEXT[P5], "Ход занятия", "| 15 |", "| 16 |")
    assert any("сумма минут" in p for p in _hours_problems(broken)), _hours_problems(broken)


def test_inv_2_negative_key_criterion_removed_detected():
    """INV-2 (синтетика): без «(ключевой)» в П5 рубрика падает."""
    broken = _replace_in_section(TEXT[P5], "Рубрика", "(ключевой)", "")
    assert any("(ключевой)" in p for p in _rubric_problems(broken)), _rubric_problems(broken)


# ================================================================ INV-3 (ловушки и содержание)
@pytest.mark.parametrize("path", SEMINARS)
def test_inv_3_trap_id_sets_exact(path):
    """INV-3: набор ID ловушек из первой колонки «Поломки и ловушки» — точно {T1…T5} для П5, {T1…T4} для П6 и «Найди поломку»."""
    ids = _trap_ids(TEXT[path])
    assert len(ids) == len(set(ids)), f"повторы ID: {ids}"
    assert set(ids) == TRAPS[path], f"{path}: {sorted(ids)} != {sorted(TRAPS[path])}"


@pytest.mark.parametrize("path", SEMINARS)
def test_inv_3_every_trap_in_requirements_and_criteria(path):
    """INV-3: каждый ID ловушки встречается и в «Требования к движку данных», и в «Критерии успеха студента».
    Перед покрытием — набор ловушек равен ожидаемому (иначе пустой файл дал бы пустой список и пустое покрытие)."""
    ids = set(_trap_ids(TEXT[path]))
    assert ids == TRAPS[path], f"{path}: набор ловушек {sorted(ids)} != {sorted(TRAPS[path])}"
    gaps = _coverage_gaps(TEXT[path], ids)
    assert not gaps, f"{path}: непокрытые ловушки: {gaps}"


def test_inv_3_negative_p5_t3_removed_from_criteria_fails_coverage():
    """INV-3 (негативная проверка из спеки): удаление P5-T3 из «Критерии успеха» на копии текста даёт разрыв покрытия."""
    assert not _coverage_gaps(TEXT[P5], _trap_ids(TEXT[P5])), "контроль: исходный файл без разрывов"
    body = _sec(TEXT[P5], "Критерии успеха студента")
    broken = TEXT[P5].replace(body, body.replace("P5-T3", "P5-x3"), 1)
    assert body != body.replace("P5-T3", "P5-x3"), "синтетика не применилась"
    gaps = _coverage_gaps(broken, _trap_ids(broken))
    assert ("P5-T3", "нет в «Критерии успеха студента»") in gaps, f"разрыва нет: {gaps}"


def test_inv_3_p5_learning_mindset_only_in_route_and_negated():
    """INV-3 (П5): `learning_mindset` — только в «Место в маршруте», и в каждом таком абзаце есть «не использ»."""
    text = TEXT[P5]
    for head in _heads(text):
        if head != "Место в маршруте":
            assert "learning_mindset" not in _sec(text, head), f"learning_mindset в разделе «{head}»"
    route = _sec(text, "Место в маршруте")
    assert "learning_mindset" in route, "в «Место в маршруте» нет learning_mindset (отрицания)"
    for para in re.split(r"\n\s*\n", route):
        if "learning_mindset" in para:
            assert "не использ" in para, f"абзац без «не использ»: {para[:120]!r}"


def test_inv_3_p5_terms_cr2_icc_ratio_sums():
    """INV-3 (П5): в файле есть CR2, ICC, «отношени» и «сумм»."""
    for term in ("CR2", "ICC", "отношени", "сумм"):
        assert term in TEXT[P5], f"в p5-clusters.md нет «{term}»"


def test_inv_3_p6_eps_and_rubles_in_scenario_or_lesson():
    """INV-3 (П6): в «Сценарий» или «Ход занятия» есть ε и «руб»."""
    body = _sec(TEXT[P6], "Сценарий") + "\n" + _sec(TEXT[P6], "Ход занятия")
    assert "ε" in body, "нет ε в «Сценарий»/«Ход занятия»"
    assert "руб" in body, "нет «руб» в «Сценарий»/«Ход занятия»"


def test_inv_3_p6_pba_and_expected_loss_terms():
    """INV-3 (П6): есть «P(B > A)» и «ожидаем» и «потер»."""
    text = TEXT[P6]
    assert "P(B > A)" in text, "нет P(B > A)"
    assert "ожидаем" in text and "потер" in text, "нет «ожидаем» + «потер»"


def test_inv_3_breakage_e4_clean_p7_route_and_twitman():
    """INV-3 («Найди поломку»): есть «E4 — чистый»; «П7» в «Место в маршруте»; есть «Твайман»."""
    text = TEXT[BR]
    assert "E4 — чистый" in text, "нет фразы «E4 — чистый»"
    assert "П7" in _sec(text, "Место в маршруте"), "нет П7 в «Место в маршруте»"
    assert "Твайман" in text, "нет «Твайман»"


# ================================================================ INV-4 (ссылки)
@pytest.mark.parametrize("path", NEW_FILES)
def test_inv_4_local_links_resolve(path):
    """INV-4: каждая локальная ссылка файла (без http(s), якорей) после unquote и нормализации существует на REV."""
    links = _local_targets(path, TEXT[path])
    assert links, f"{path}: локальных ссылок нет (проверка не имеет смысла)"
    bad = [(t, n) for t, n in links if n not in REV_FILES]
    assert not bad, f"{path}: не разрешаются: {bad}"


def test_inv_4_index_links_to_adr_0018_and_seminars_to_adr_0017():
    """INV-4: из index.md есть ссылка на docs/decisions/0018-*.md; из каждого файла семинара — на ADR 0017."""
    idx = {n for _, n in _local_targets(INDEX, TEXT[INDEX])}
    assert any(re.fullmatch(r"docs/decisions/0018-[^/]*\.md", n) for n in idx), "нет ссылки на ADR 0018 из index"
    for p in SEMINARS:
        got = {n for _, n in _local_targets(p, TEXT[p])}
        assert any(re.fullmatch(r"docs/decisions/0017-[^/]*\.md", n) for n in got), f"{p}: нет ссылки на ADR 0017"


# ================================================================ INV-5 (белый список, по git)
def _outside_whitelist(files):
    return sorted(f for f in files if f not in ALLOWED_FILES)


def _forbidden(files):
    return sorted(f for f in files
                  if f.endswith((".ipynb", ".csv")) or "data" in f.split("/")
                  or f.startswith(FORBIDDEN_PREFIXES))


def test_inv_5_task_files_within_allowed_list():
    """INV-5: объединение файлов коммитов «B13-design:» (против родителей) ⊂ белый список спеки
    + specs/B13-design.md, reports/{coder,tester,reviewer}-B13-design.md (добавлено по решению формана).
    Проверка по коммитам, не по REV: состояние до задачи её не меняет (это ожидаемо)."""
    bad = _outside_whitelist(TASK_FILES)
    assert not bad, f"файлы вне белого списка: {bad}"


def test_inv_5_no_forbidden_paths_in_task_files():
    """INV-5: нет *.ipynb, *.csv, сегмента data/, префиксов курсов, site/, PLAN.md, README.md (верхний уровень)."""
    bad = _forbidden(TASK_FILES)
    assert not bad, f"запрещённые пути в коммитах задачи: {bad}"


def test_inv_5_negative_synthetic_paths_flagged():
    """INV-5 (синтетика): чужой файл, ноутбук, csv, data/, PLAN.md и README.md верхнего уровня попадают в списки нарушений."""
    synthetic = {
        f"{DESIGN}/index.md",
        "1. Дизайн и анализ экспериментов/01. Введение/lecture.ipynb",
        "data/x.csv", "PLAN.md", "README.md", "site/build_site.py", "notes.txt",
    }
    assert _outside_whitelist(synthetic) == sorted(synthetic - ALLOWED_FILES)
    forb = _forbidden(synthetic)
    for f in ("1. Дизайн и анализ экспериментов/01. Введение/lecture.ipynb", "data/x.csv", "PLAN.md",
              "README.md", "site/build_site.py"):
        assert f in forb, f"не поймано: {f}"
    assert f"{DESIGN}/index.md" not in forb


def test_inv_5_backlog_diff_lines_mention_b13():
    """INV-5: каждая изменённая строка IMPROVEMENT-BACKLOG.md в коммитах задачи содержит «B13»."""
    changed = []
    for c in COMMITS:
        diff = _git("show", "--unified=0", "--format=", c, "--", "IMPROVEMENT-BACKLOG.md")
        for ln in diff.splitlines():
            if (ln.startswith("+") and not ln.startswith("+++")) or (ln.startswith("-") and not ln.startswith("---")):
                changed.append(ln)
    assert changed, "в коммитах задачи нет изменённых строк IMPROVEMENT-BACKLOG.md (ожидалась строка B13-design)"
    bad = [ln for ln in changed if "B13" not in ln]
    assert not bad, f"строки без «B13»: {bad}"


# ================================================================ INV-6 (детекторы)
@pytest.mark.parametrize("key", sorted(DETECTOR_SRC))
def test_inv_6_detector_copies_match_source_literal(key):
    """INV-6: литерал регэкспа-копии совпадает со строкой в tests/test_B04.py или tests/test_B01.py."""
    src, line = DETECTOR_SRC[key]
    assert line in src, f"строка {key} не найдена в исходнике: {line}"


@pytest.mark.parametrize("path", NEW_FILES)
def test_inv_6_detectors_silent_on_every_paragraph(path):
    """INV-6: в абзацах пяти новых файлов молчат R1, R2 (RA и RB вместе), старая нумерация, [123].П, выдуманный p-value.
    Пустой или отсутствующий файл не считается «молчащим»: сначала проверяется, что текст прочитан с REV."""
    assert TEXT[path].strip(), f"{path} не прочитан с {REV} (молчание на пустом тексте не проверка)"
    hits = _detector_hits(TEXT[path])
    assert not hits, f"{path}: срабатывания: {hits}"


def test_inv_6_detectors_fire_on_synthetic_positives():
    """INV-6 (детектирующая сила): на синтетике каждый детектор срабатывает (иначе молчание ничего не значит)."""
    assert R1.search("Эффект значимо не ухудшился.")
    assert RA.search("Эффект незначим") and RB.search("вреда нет")
    assert OLD_RE.search("lift 1.05 в тесте")
    assert SEM_NUM_RE.search("см. 2.П3")
    assert PVAL_RE.search("p = 0,03 в выводе")
    hits = _detector_hits("Эффект незначим, вреда нет.\n\nНичего.")
    assert any(h.startswith("R2") for h in hits), hits


# ================================================================ INV-7 (исполняемость и корпус)
def test_inv_7_build_site_exit_zero_and_no_design_in_site():
    """INV-7: `python site/build_site.py` на REV завершается с кодом 0; в site_build/ нет сегмента seminar-designs,
    нет файлов с именами p5-clusters.md, p6-bayes-expected-loss.md, breakage-03.md и байтовой строки seminar-designs."""
    tmp = Path(tempfile.mkdtemp(prefix="b13wt-"))
    wt = tmp / "wt"
    try:
        _git("worktree", "add", "--detach", str(wt), REV)
        r = subprocess.run([sys.executable, "site/build_site.py"], cwd=wt, capture_output=True, text=True,
                           encoding="utf-8")
        assert r.returncode == 0, f"код {r.returncode}\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}"
        site = wt / "site_build"
        assert site.is_dir(), "site_build/ не создан"
        files = [p for p in site.rglob("*") if p.is_file()]
        seg = [str(p.relative_to(site)) for p in site.rglob("*") if "seminar-designs" in p.parts]
        names = [str(p.relative_to(site)) for p in files if p.name in UNIQUE_NAMES]
        with_text = [str(p.relative_to(site)) for p in files if b"seminar-designs" in p.read_bytes()]
        assert not seg, f"каталоги seminar-designs в сайте: {seg}"
        assert not names, f"файлы дизайна в сайте: {names}"
        assert not with_text, f"файлы сайта со строкой seminar-designs: {with_text[:10]}"
    finally:
        subprocess.run(["git", "-c", "core.quotepath=off", "worktree", "remove", "--force", str(wt)],
                       cwd=ROOT, capture_output=True)
        shutil.rmtree(tmp, ignore_errors=True)
        _git("worktree", "prune")


@pytest.mark.slow
def test_inv_7_nested_not_slow_suite_of_b01_b04_b12bank_b30_green():
    """INV-7: pytest -m "not slow" tests/test_B01.py tests/test_B04.py tests/test_B12bank.py tests/test_B30.py
    зелёный (вложенный прогон; рабочее дерево, а не REV; пропуски допускаются с причиной)."""
    r = subprocess.run([sys.executable, "-m", "pytest", "tests/test_B01.py", "tests/test_B04.py",
                        "tests/test_B12bank.py", "tests/test_B30.py", "-m", "not slow", "-q",
                        "-p", "no:cacheprovider"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, f"код {r.returncode}\n{r.stdout[-3000:]}\n{r.stderr[-1000:]}"


def test_inv_7_adr_0018_has_d1_to_d5_and_not_published():
    """INV-7: ADR 0018 на REV существует, содержит D1…D5 и «не публикуется»."""
    text = TEXT[ADR]
    assert text, f"ADR 0018 не найден на {REV}"
    for d in ("D1", "D2", "D3", "D4", "D5"):
        assert re.search(rf"\b{d}\b", text), f"в ADR 0018 нет {d}"
    assert "не публикуется" in text, "в ADR 0018 нет «не публикуется»"


def test_inv_7_progress_has_b13_design_row():
    """INV-7: docs/PROGRESS.md на REV содержит строку журнала «| B13-design |» (план, п. 3).
    Упоминание «(B13-design)» в прозе не считается: до задачи оно есть в кандидатах B13 (проверено на 44d6168^)."""
    prog = _show("docs/PROGRESS.md") or ""
    rows = [ln for ln in prog.split("\n") if ln.startswith("| B13-design |")]
    assert len(rows) == 1, f"строк журнала «| B13-design |» на {REV}: {len(rows)}"


# ================================================================ собственные проверки теста
def test_self_negative_detector_helpers_flag_synthetic_violations():
    """Самопроверка: синтетика с нарушениями формата даёт непустые проверки (проверки не молчат всегда)."""
    assert _passport_problems(TEXT[P5].replace("02, 05, 06, 12", "02, 05"), "02, 05, 06, 12", "M5")
    assert _goals_problems("## Цели обучения\n\n- Понимать тест (understand).\n")
    assert _warmup_problems("## Разминка\n\n- **Тема.** Без источника.\n")
