"""Тесты B12-bank: банк закрытых вопросов для разминок в начале семинаров (ADR 0017). INV-1…INV-6 из
specs/B12-bank.md.

Конвенции tests/README.md (регрессионные тесты задачи Bxx):
- объекты задачи — коммиты с темой, начинающейся с «B12-bank:»; BASE = родитель первого из них;
- REV = последний коммит «B12-bank:», меняющий файлы курса (env B12BANK_REV переопределяет;
  B12BANK_REV=be7b243^ — демонстрация падения на состоянии до задачи);
- файлы задачи = объединение файлов коммитов «B12-bank:» против их родителей;
- содержимое банка (INV-1…INV-4), README курса и ADR читаются с REV через git (ls-tree / show),
  а не из рабочего дерева;
- INV-5 строит сайт в git worktree на REV во временной папке (tempfile); worktree удаляются в finally;
- slow: обход HTML после mkdocs build (INV-5); синтетика «нет bank/» — во второй worktree (INV-5).
- INV-6: вложенный прогон not-slow набора без этого файла (без рекурсии: `--ignore`).

Детекторы — копии (новые зависимости не нужны):
- R1, RB — tests/test_B04.py (INV-1); OLD_RE — tests/test_B01.py (INV-1b) и tests/test_B17b.py;
- D3_PREFIX, _folder_num, _lesson_refs, ORDER_FLAT — tests/test_B17b.py и tests/test_B03.py (INV-3).
"""
import json
import os
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

import pytest

ROOT = Path(__file__).resolve().parents[1]
TASK = "B12-bank:"
C1 = "1. Дизайн и анализ экспериментов"
BANK = f"{C1}/bank"
PREFIX = "https://github.com/Alberelloo/Hypothesis-Testing-Course/tree/main/"  # ADR 0002 D3
SITE_PREFIX = "/Hypothesis-Testing-Course/"  # site_url для абсолютных href (как в test_B30)
SKIP_SCHEMES = ("http:", "https:", "mailto:", "data:", "javascript:")
SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")

# INV-4: детекторы «незначимо ⇒ безопасно» — tests/test_B04.py INV-1 (R1, RB)
R1 = re.compile(r"(?i)значимо\s+не\s+(ухудш\w*|хуже|вырос\w*)")
RB = re.compile(r"(?i)(безопасн\w*|не\s+ухудшил\w*|вреда\s+нет|никакого\s+вреда|всё\s+выполнено)")
# старая нумерация — tests/test_B01.py INV-1b, tests/test_B17b.py
OLD = r"(?:1\.0[1-8]|2\.0[1-9]|2\.1[01]|3\.0[12])"
OLD_RE = re.compile(r"(?<![\d.,])" + OLD + r"(?![\d%])")
FORBIDDEN_SUBSTR = ["0.001", "0.0005", "**Опирается на:**", "**Курс:**", "**Статус:**"]
NUM_RE = re.compile(r"\d+[.,]\d+|\d{2,}")  # спека INV-4

# INV-3: порядок прохождения — tests/test_B17b.py (таблица «Порядок» M1…M7)
ORDER_FLAT = ["01", "02", "П1", "04", "08", "06", "07", "П2", "05", "03", "09", "10", "П4",
              "11", "12", "П3", "13", "14", "15", "16", "17", "П7"]
POS = {n: i for i, n in enumerate(ORDER_FLAT)}
LINK_A = re.compile(r"(?i)(лекци|заняти|практик|семинар)\w*\s+\[?(\d\d|П\d)(?!\d)")
BARE_SEM = re.compile(r"(?<![\w/.%-])(П\d)(?!\d)")
FOLDER_NUM_RE = re.compile(r"(\d\d|П\d)\. ")
D3_LINK = re.compile(r"\]\((" + re.escape(PREFIX) + r"[^)\s]*)\)")
SOURCE_OK = ("stats-review", "CONSOLIDATED §", "ADR 0013", "ADR 0005", "занятие ")
H1_RE = re.compile(r"^# Разминка к (П[1-7]): ")
Q_HEAD = re.compile(r"(?m)^## Вопрос (\d+)\. ")
LETTERS = "ABCD"


# ---------------------------------------------------------------- git
def _git(*args, cwd=ROOT):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=cwd, capture_output=True,
                          text=True, encoding="utf-8", check=True).stdout


def _task_commits():
    rows = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H\t%s").splitlines()]
    return [h for h, s in rows if s.startswith(TASK)]


def _files_of(commit):
    return {f for f in _git("show", "--name-only", "--format=", commit).splitlines() if f}


COMMITS = _task_commits()
assert COMMITS, "нет коммитов с темой «B12-bank:»"
C1_COMMITS = [h for h in COMMITS if any(f.startswith(C1 + "/") for f in _files_of(h))]
assert C1_COMMITS, "нет коммитов «B12-bank:», меняющих файлы курса"
BASE = f"{COMMITS[0]}^"
REV = os.environ.get("B12BANK_REV", C1_COMMITS[-1])
TASK_FILES = set().union(*(_files_of(c) for c in COMMITS))


# ---------------------------------------------------------------- корпус на REV (git, не рабочее дерево)
def _rev_files():
    return set(_git("ls-tree", "-r", "--name-only", REV).splitlines())


def _all_dirs(files):
    out = set()
    for f in files:
        p = posixpath.dirname(f)
        while p:
            out.add(p)
            p = posixpath.dirname(p)
    return out


REV_FILES = _rev_files()
REV_DIRS = _all_dirs(REV_FILES)
BANK_ENTRIES = sorted(posixpath.basename(f) for f in REV_FILES if posixpath.dirname(f) == BANK)
SET_NAMES = [n for n in BANK_ENTRIES if n != "index.md" and n.endswith(".md")]
BANK_TEXT = {n: _git("show", f"{REV}:{BANK}/{n}") for n in BANK_ENTRIES}
# параметры для parametrize; пустой список дал бы skip вместо провала
SET_PARAMS = SET_NAMES or ["__нет наборов на REV__"]
SEM_DIR = {}  # «П1» -> путь папки семинара Курса I на REV
LESSON_DIRS = set()  # папки занятий Курса I (лекции и семинары) на REV
for _d in REV_DIRS:
    if posixpath.dirname(_d) == C1:
        _m = re.match(r"^(\d{2}|П\d+)\. ", posixpath.basename(_d))
        if _m:
            LESSON_DIRS.add(_d)
            if _m.group(1).startswith("П"):
                SEM_DIR[_m.group(1)] = _d


# ---------------------------------------------------------------- разбор набора
def _questions(text):
    """(k, блок) для каждого «## Вопрос k.»; блок — до следующего «## » или конца файла."""
    out = []
    for part in re.split(r"(?m)^(?=## )", text):
        m = Q_HEAD.match(part)
        if m:
            out.append((int(m.group(1)), part))
    return out


def _parts(block):
    """(условие, варианты, текст внутри <details>, число <details>) для блока вопроса."""
    i = block.find("\n- **A.**")
    cond = block[:i] if i >= 0 else block
    opts = re.findall(r"(?m)^- \*\*([A-D])\.\*\* ", block)
    m = re.search(r'<details markdown="1">(.*?)</details>', block, re.S)
    det = m.group(1) if m else ""
    return cond, opts, det, block.count('<details markdown="1">')


def _correct(det):
    """Строка «**Правильный ответ: X.**» из details (ровно одна) или None."""
    hits = re.findall(r"\*\*Правильный ответ:[^*]*\*\*", det)
    if len(hits) != 1:
        return None
    m = re.fullmatch(r"\*\*Правильный ответ: ([A-D])\.\*\*", hits[0])
    return m.group(1) if m else None


def _lesson_refs(text):
    """Номера занятий/семинаров в тексте: «занятие NN», markdown-ссылка на папку Курса I, голый «ПN»."""
    out = [m.group(2) for m in LINK_A.finditer(text)]
    out += [_folder_num(unquote(m.group(1)[len(PREFIX):])) for m in D3_LINK.finditer(text)]
    out += [m.group(1) for m in BARE_SEM.finditer(text)]
    return [n for n in out if n]


def _folder_num(path):
    parts = path.split("/")
    m = FOLDER_NUM_RE.match(parts[1] + " ") if len(parts) > 1 else None
    return m.group(1) if m else None


def _h1_prefix(name):
    m = H1_RE.match(BANK_TEXT[name].split("\n", 1)[0])
    return m.group(1) if m else None


def _norm(x):
    return x.replace(",", ".")


def _number_violations(block):
    """INV-4: числа вариантов и разбора, которых нет в условии того же вопроса. Из разбора убираются поля
    «*Источник:*», цели ссылок, «занятие NN», «ПN», «ADR NNNN», «§N»."""
    i = block.find("\n- **A.**")
    cond = block[:i] if i >= 0 else block
    cond = re.sub(r"^## Вопрос \d+\. [^\n]*\n", "", cond)
    answer = block[i:] if i >= 0 else ""
    answer = re.sub(r"\*Источник:\*[^\n]*", " ", answer)
    answer = re.sub(r"\]\([^)]*\)", "]", answer)
    answer = re.sub(r"занят\w*\s+\d\d", " ", answer)
    answer = re.sub(r"П\d+", " ", answer)
    answer = re.sub(r"ADR \d{4}", " ", answer)
    answer = re.sub(r"§\s*\d+", " ", answer)
    cond_nums = {_norm(x) for x in NUM_RE.findall(cond)}
    return sorted({_norm(x) for x in NUM_RE.findall(answer)} - cond_nums)


def _all_questions():
    return [(n, k, blk) for n in SET_NAMES for k, blk in _questions(BANK_TEXT[n])]


# ---------------------------------------------------------------- INV-1 (структура)
def test_inv_1_bank_entries_index_and_five_to_seven_sets():
    """INV-1: в bank/ есть index.md, остальных .md 5–7, README.md нет."""
    assert "index.md" in BANK_ENTRIES, f"нет index.md в bank/ на REV: {BANK_ENTRIES}"
    assert "README.md" not in BANK_ENTRIES, "в bank/ лежит README.md (его примет B01/B04 за README занятия)"
    assert 5 <= len(SET_NAMES) <= 7, f"наборов {len(SET_NAMES)}: {SET_NAMES}"


@pytest.mark.parametrize("name", SET_PARAMS)
def test_inv_1_set_h1_and_single_seminar_d3(name):
    """INV-1: H1 — «# Разминка к (П[1-7]): »; строка «> **Семинар:**» содержит ровно одну D3-ссылку
    на папку этого семинара на REV."""
    text = BANK_TEXT.get(name, "")
    sem = _h1_prefix(name)
    assert sem, f"{name}: H1 не по шаблону: {text.split(chr(10), 1)[0]!r}"
    lines = [ln for ln in text.splitlines() if ln.startswith("> **Семинар:**")]
    assert len(lines) == 1, f"{name}: строк «> **Семинар:**» {len(lines)}"
    urls = D3_LINK.findall(lines[0])
    assert len(urls) == 1, f"{name}: D3-ссылок в строке семинара {len(urls)}: {urls}"
    folder = posixpath.normpath(unquote(urls[0][len(PREFIX):]))
    assert folder == SEM_DIR.get(sem), f"{name}: ссылка на {folder!r}, папка {sem} на REV: {SEM_DIR.get(sem)!r}"


@pytest.mark.parametrize("name", SET_PARAMS)
def test_inv_1_questions_numbered_from_1_and_3_to_5(name):
    """INV-1: «## Вопрос k.» идут подряд с 1; других «## »-заголовков нет; вопросов 3–5."""
    text = BANK_TEXT.get(name, "")
    qs = _questions(text)
    nums = [k for k, _ in qs]
    assert nums == list(range(1, len(nums) + 1)), f"{name}: номера {nums}"
    heads = [ln for ln in text.splitlines() if ln.startswith("## ")]
    assert len(heads) == len(qs), f"{name}: заголовков «## » {len(heads)}, вопросов {len(qs)}: {heads}"
    assert 3 <= len(qs) <= 5, f"{name}: вопросов {len(qs)}"


def test_inv_1_index_table_row_per_set_links_resolve():
    """INV-1: в index.md таблица «| Набор | Семинар | Занятия | Вопросов |» — по строке на набор;
    ссылки набора разрешаются в файлы bank/ на REV; в ячейке семинара — D3."""
    rows = [ln for ln in BANK_TEXT["index.md"].splitlines() if ln.startswith("| [")]
    assert len(rows) == len(SET_NAMES), f"строк набора {len(rows)}, наборов {len(SET_NAMES)}"
    targets = []
    for row in rows:
        cells = [c.strip() for c in row.strip().strip("|").split("|")]
        assert len(cells) == 4, f"ячеек {len(cells)}: {row[:120]}"
        m = re.fullmatch(r"\[[^\]]*\]\(([^)\s]+)\)", cells[0])
        assert m, f"ячейка набора без относительной ссылки: {cells[0][:120]}"
        targets.append(m.group(1))
        assert D3_LINK.search(cells[1]), f"ячейка семинара без D3: {cells[1][:120]}"
    assert sorted(targets) == sorted(SET_NAMES), f"ссылки таблицы {sorted(targets)} != наборы {sorted(SET_NAMES)}"
    for t in targets:
        assert posixpath.normpath(posixpath.join(BANK, t)) in REV_FILES, f"ссылка не разрешается: {t}"


# ---------------------------------------------------------------- INV-2 (один правильный ответ)
@pytest.mark.parametrize("name", SET_PARAMS)
def test_inv_2_options_once_in_order_and_one_details(name):
    """INV-2: варианты «- **A.**»…«- **D.**» по одному разу по порядку; <details markdown="1"> и
    <summary>Ответ и разбор</summary> — ровно по одному на вопрос."""
    qs = _questions(BANK_TEXT.get(name, ""))
    assert qs, f"{name}: вопросов нет"
    for k, block in qs:
        _, opts, det, n_det = _parts(block)
        assert opts == list(LETTERS), f"{name} вопрос {k}: варианты {opts}"
        assert n_det == 1, f"{name} вопрос {k}: <details> {n_det}"
        assert det.count("<summary>Ответ и разбор</summary>") == 1, f"{name} вопрос {k}: summary"


@pytest.mark.parametrize("name", SET_PARAMS)
def test_inv_2_exactly_one_correct_answer_followed_by_conditions(name):
    """INV-2: в разборе ровно один «**Правильный ответ: X.**» (X ∈ A–D), за ним «**Условия:**»."""
    qs = _questions(BANK_TEXT.get(name, ""))
    assert qs
    for k, block in qs:
        _, _, det, _ = _parts(block)
        hits = re.findall(r"\*\*Правильный ответ:[^*]*\*\*", det)
        assert len(hits) == 1, f"{name} вопрос {k}: строк правильного ответа {len(hits)}"
        assert _correct(det) in list(LETTERS), f"{name} вопрос {k}: {hits[0]!r} не X∈A–D"
        assert "**Условия:**" in det and det.index("**Условия:**") > det.index(hits[0]), \
            f"{name} вопрос {k}: «**Условия:**» отсутствует или стоит раньше ответа"


@pytest.mark.parametrize("name", SET_PARAMS)
def test_inv_2_each_wrong_option_once_with_misconception_and_source(name):
    """INV-2: для каждой Y ≠ X ровно одна строка «- **Y — неверно.**», для X — ни одной; в каждой есть
    «*Заблуждение:*» и «*Источник:*», в источнике — одна из подстрок SOURCE_OK или D3-URL."""
    qs = _questions(BANK_TEXT.get(name, ""))
    assert qs
    for k, block in qs:
        _, _, det, _ = _parts(block)
        corr = _correct(det)
        neg = re.findall(r"(?m)^- \*\*([A-D]) — неверно\.\*\*(.*)$", det)
        letters = sorted(l for l, _ in neg)
        want = sorted(set(LETTERS) - {corr})
        assert letters == want, f"{name} вопрос {k}: строки «неверно» {letters}, ожидалось {want} (X={corr})"
        for l, rest in neg:
            assert "*Заблуждение:*" in rest, f"{name} вопрос {k} {l}: нет *Заблуждение:*"
            assert "*Источник:*" in rest, f"{name} вопрос {k} {l}: нет *Источник:*"
            src = rest.split("*Источник:*", 1)[1]
            ok = any(s in src for s in SOURCE_OK) or PREFIX in src
            assert ok, f"{name} вопрос {k} {l}: источник без допустимой формы: {src[:150]!r}"


def test_inv_2_each_letter_correct_at_least_3_times_of_21():
    """INV-2: по банку 21 вопрос; каждая буква A–D — правильный ответ не меньше 3 раз."""
    correct = Counter()
    total = 0
    for name, k, block in _all_questions():
        total += 1
        correct[_correct(_parts(block)[2])] += 1
    assert total == 21, f"вопросов в банке {total}, ожидалось 21"
    counts = {L: correct[L] for L in LETTERS}
    assert all(counts[L] >= 3 for L in LETTERS), f"правильные буквы: {counts}"


# ---------------------------------------------------------------- INV-3 (ссылки и порядок)
def test_inv_3_every_d3_url_points_to_existing_course1_folder():
    """INV-3: каждый D3-URL (PREFIX) после unquote — существующая на REV папка Курса I."""
    bad, seen = [], 0
    for n in BANK_ENTRIES:
        for url in D3_LINK.findall(BANK_TEXT[n]):
            seen += 1
            rel = posixpath.normpath(unquote(url[len(PREFIX):]).rstrip("/"))
            if not (rel.startswith(C1 + "/") and rel in REV_DIRS):
                bad.append((n, rel))
    assert seen > 0, "D3-ссылок в банке нет"
    assert not bad, f"D3 не ведут в папки Курса I на REV: {bad}"


def test_inv_3_relative_links_resolve_from_bank():
    """INV-3: относительные ссылки разрешаются от bank/ в файлы REV (без схем, без якорей)."""
    bad, seen = [], 0
    for n in BANK_ENTRIES:
        for t in re.findall(r"\]\(([^)\s]+)\)", BANK_TEXT[n]):
            if t.startswith(SKIP_SCHEMES) or t.startswith(("#", "<")) or SCHEME.match(t):
                continue
            seen += 1
            path = unquote(t.split("#", 1)[0])
            target = posixpath.normpath(posixpath.join(BANK, path))
            if target not in REV_FILES:
                bad.append((n, t, target))
    assert seen > 0, "относительных ссылок в банке нет"
    assert not bad, f"не разрешаются от bank/: {bad}"


@pytest.mark.parametrize("name", SET_PARAMS)
def test_inv_3_each_question_has_where_studied_with_d3(name):
    """INV-3: в каждом вопросе есть «**Где разобрано:**», а после него хотя бы одна D3-ссылка."""
    qs = _questions(BANK_TEXT.get(name, ""))
    assert qs
    for k, block in qs:
        i = block.find("**Где разобрано:**")
        assert i >= 0, f"{name} вопрос {k}: нет «**Где разобрано:**»"
        assert D3_LINK.search(block[i:]), f"{name} вопрос {k}: после «Где разобрано» нет D3"


@pytest.mark.parametrize("name", SET_PARAMS)
def test_inv_3_referenced_lessons_precede_seminar_in_order(name):
    """INV-3: номера занятий/семинаров в тексте набора (кроме полей «*Источник:*») и кроме самого
    семинара стоят в ORDER_FLAT раньше семинара набора."""
    text = BANK_TEXT.get(name, "")
    sem = _h1_prefix(name)
    assert sem in POS, f"{name}: семинар {sem!r} нет в ORDER_FLAT"
    body = re.sub(r"\*Источник:\*[^\n]*", " ", text)
    refs = [n for n in _lesson_refs(body) if n != sem]
    late = [n for n in refs if n not in POS or POS[n] >= POS[sem]]
    assert not late, f"{name}: ссылки не раньше {sem} в порядке курса: {sorted(set(late))}; все: {sorted(set(refs))}"


# ---------------------------------------------------------------- INV-4 (детекторы и числа)
def test_inv_4_R1_and_RB_zero_over_bank():
    """INV-4: детекторы B04 (R1 «значимо не ухудш…», RB «безопасн…») дают 0 по всем файлам банка."""
    assert BANK_TEXT, "банк на REV пуст"
    hits = [(n, m.group(0)) for n in BANK_ENTRIES for rx in (R1, RB) for m in rx.finditer(BANK_TEXT[n])]
    assert not hits, f"детекторы сработали: {hits[:10]}"


def test_inv_4_OLD_RE_zero_over_bank():
    """INV-4: старая нумерация занятий (OLD_RE из B01/B17b) — 0 по банку."""
    assert BANK_TEXT, "банк на REV пуст: проверка «0 срабатываний» была бы пустой"
    hits = [(n, m.group(0)) for n in BANK_ENTRIES for m in OLD_RE.finditer(BANK_TEXT[n])]
    assert not hits, f"OLD_RE: {hits[:10]}"


def test_inv_4_forbidden_substrings_absent():
    """INV-4: в банке нет «0.001», «0.0005», «**Опирается на:**», «**Курс:**», «**Статус:**»."""
    assert BANK_TEXT, "банк на REV пуст: проверка «нет подстрок» была бы пустой"
    hits = [(n, s) for n in BANK_ENTRIES for s in FORBIDDEN_SUBSTR if s in BANK_TEXT[n]]
    assert not hits, f"запрещённые подстроки: {hits}"


@pytest.mark.parametrize("name", SET_PARAMS)
def test_inv_4_numbers_in_options_and_answers_appear_in_condition(name):
    """INV-4: числа \\d+[.,]\\d+|\\d{2,} в вариантах и разборе вопроса (после вырезания полей, целей ссылок,
    «занятие NN», «ПN», «ADR NNNN», «§N») входят в множество чисел условия того же вопроса."""
    qs = _questions(BANK_TEXT.get(name, ""))
    assert qs
    bad = {}
    for k, block in qs:
        v = _number_violations(block)
        if v:
            bad[k] = v
    assert not bad, f"{name}: числа без опоры в условии (вопрос → числа): {bad}"


def test_inv_4_selfcheck_number_rule_catches_0_75():
    """INV-4 (самопроверка): правило чисел ловит 0.75 в разборе, если его нет в условии, и молчит, если есть."""
    head = "## Вопрос 1. Тест\n\nКонверсия выросла на 0.03 при α = 0.05.\n\n"
    opts = "- **A.** да\n- **B.** нет\n- **C.** может\n- **D.** не знаю\n\n"
    det = ('<details markdown="1">\n<summary>Ответ и разбор</summary>\n\n'
           "**Правильный ответ: A.** Порог 0.75 задан без опоры. **Условия:** выборка велика.\n\n"
           "- **B — неверно.** Нет. *Заблуждение:* z. *Источник:* stats-review §2.\n</details>\n")
    bad_block = head + opts + det
    assert _number_violations(bad_block) == ["0.75"], f"детектор не поймал 0.75: {_number_violations(bad_block)}"
    ok_block = head.replace("0.03", "0.03 и 0.75") + opts + det
    assert _number_violations(ok_block) == [], "детектор ложно сработал, когда 0.75 есть в условии"


def test_inv_4_selfcheck_RB_catches_bezopasno():
    """INV-4 (самопроверка): RB ловит «безопасно», R1 ловит «значимо не ухудшилась»; текст без них — нет."""
    assert RB.search("Раскатываем: метрика безопасна.")
    assert R1.search("Эффект значимо не ухудшилась в сегменте.")
    assert not RB.search("Метрика не изменилась в пределах интервала.")
    assert not R1.search("Эффект не значим.")


# ---------------------------------------------------------------- INV-5 (публикация)
def _mkdocs_exe():
    env = os.environ.get("B12BANK_MKDOCS")
    if env:
        if Path(env).is_file():
            return env
        pytest.skip(f"B12BANK_MKDOCS не указывает на файл: {env}")
    exe = ROOT / ".venv-site" / "bin" / "mkdocs"
    if exe.is_file():
        return str(exe)
    pytest.skip("нет .venv-site/bin/mkdocs: создайте .venv-site и установите site/requirements.txt")


def _make_worktree(tmp, name, rev):
    wt = tmp / name
    _git("worktree", "add", "--detach", str(wt), rev)
    return wt


@pytest.fixture(scope="module")
def rev_site():
    """Сборка сайта на REV в git worktree во временной папке (код 0). Удаление в finally."""
    tmp = Path(tempfile.mkdtemp(prefix="b12bank-rev-"))
    wt = None
    try:
        wt = _make_worktree(tmp, "rev", REV)
        r = subprocess.run([sys.executable, "-I", str(wt / "site" / "build_site.py")], cwd=wt,
                           capture_output=True, text=True, encoding="utf-8", timeout=900)
        yield {"wt": wt, "code": r.returncode, "out": r.stdout, "err": r.stderr}
    finally:
        if wt is not None:
            subprocess.run(["git", "worktree", "remove", "--force", str(wt)], cwd=ROOT,
                           capture_output=True, text=True, encoding="utf-8")
        shutil.rmtree(tmp, ignore_errors=True)


@pytest.fixture(scope="module")
def nobank_site():
    """Сборка сайта на REV без папки bank/ (во второй worktree, временная папка). Удаление в finally."""
    tmp = Path(tempfile.mkdtemp(prefix="b12bank-nobank-"))
    wt = None
    try:
        wt = _make_worktree(tmp, "nobank", REV)
        shutil.rmtree(wt / BANK, ignore_errors=True)
        r = subprocess.run([sys.executable, "-I", str(wt / "site" / "build_site.py")], cwd=wt,
                           capture_output=True, text=True, encoding="utf-8", timeout=900)
        yield {"wt": wt, "code": r.returncode, "err": r.stderr}
    finally:
        if wt is not None:
            subprocess.run(["git", "worktree", "remove", "--force", str(wt)], cwd=ROOT,
                           capture_output=True, text=True, encoding="utf-8")
        shutil.rmtree(tmp, ignore_errors=True)


def test_inv_5_build_site_exit_0_on_rev(rev_site):
    """INV-5: python site/build_site.py на REV возвращает 0."""
    assert rev_site["code"] == 0, f"код {rev_site['code']}\n{rev_site['err'][-2000:]}"
    assert "bank pages:" in rev_site["out"], f"в выводе нет «bank pages:»: {rev_site['out'][-400:]}"


@pytest.mark.parametrize("name", [n for n in BANK_ENTRIES if n.endswith(".md")] or ["__нет файлов__"])
def test_inv_5_each_bank_file_published(rev_site, name):
    """INV-5: для каждого bank/*.md есть site_build/docs/course-1/bank/<name>."""
    p = rev_site["wt"] / "site_build" / "docs" / "course-1" / "bank" / name
    assert p.is_file(), f"нет опубликованного файла {p.relative_to(rev_site['wt'])}"


def test_inv_5_nav_lines_after_overview_index_first(rev_site):
    """INV-5: строки «Разминки · …» (по одной на файл) идут сразу после «Обзор курса» Курса I;
    первая — index.md; число строк равно числу файлов банка; подпись — H1 файла."""
    lines = (rev_site["wt"] / "site_build" / "mkdocs.yml").read_text(encoding="utf-8").splitlines()
    ov = [i for i, ln in enumerate(lines) if ln == "    - Обзор курса: course-1/index.md"]
    assert len(ov) == 1, f"строк «Обзор курса» Курса I: {len(ov)}"
    assert "index.md" in BANK_ENTRIES, "в банке на REV нет index.md: сравнивать nav не с чем"
    want = sorted(BANK_ENTRIES, key=lambda n: (n != "index.md", n))
    block = lines[ov[0] + 1: ov[0] + 1 + len(want)]
    got = []
    for ln in block:
        m = re.fullmatch(r'    - "Разминки · (.+)": course-1/bank/(\S+)', ln)
        assert m, f"строка после «Обзор курса» не строка банка: {ln!r}"
        got.append((m.group(2), m.group(1)))
    assert [g[0] for g in got] == want, f"файлы в nav {[g[0] for g in got]} != {want}"
    for name, label in got:
        h1 = BANK_TEXT[name].split("\n", 1)[0].removeprefix("# ").replace('"', "'")
        assert label == h1, f"подпись {label!r} != H1 {h1!r} у {name}"
    assert not lines[ov[0] + 1 + len(want)].startswith('    - "Разминки ·'), "строк банка больше, чем файлов"


def test_inv_5_published_bank_has_no_tree_links_to_lesson_folders(rev_site):
    """INV-5: в опубликованном банке нет github.com/…/tree/main/ на папки занятий (D3 превращены в страницы)."""
    d = rev_site["wt"] / "site_build" / "docs" / "course-1" / "bank"
    pages = sorted(d.glob("*.md"))
    assert pages, "в опубликованном банке нет страниц"
    bad, tree = [], 0
    for p in pages:
        for url in D3_LINK.findall(p.read_text(encoding="utf-8")):
            tree += 1
            folder = posixpath.normpath(unquote(url[len(PREFIX):]).rstrip("/"))
            if folder in LESSON_DIRS:
                bad.append((p.name, folder))
    assert not bad, f"tree-ссылки на папки занятий в опубликованном банке: {bad}"
    print(f"опубликовано страниц банка {len(pages)}; оставшихся tree-ссылок: {tree}")


def test_inv_5_synthetic_no_bank_dir_build_passes_without_bank_lines(nobank_site):
    """INV-5 (синтетика): во временной копии без bank/ сборка проходит и строк банка в nav нет."""
    assert nobank_site["code"] == 0, f"сборка без bank/: код {nobank_site['code']}\n{nobank_site['err'][-2000:]}"
    assert not (nobank_site["wt"] / "site_build" / "docs" / "course-1" / "bank").exists()
    yml = (nobank_site["wt"] / "site_build" / "mkdocs.yml").read_text(encoding="utf-8")
    assert "Разминки · " not in yml and "course-1/bank/" not in yml


@pytest.mark.slow
def test_inv_5_mkdocs_build_and_zero_broken_hrefs(rev_site):
    """INV-5 (slow): mkdocs build собранного на REV сайта — код 0; обход HTML — 0 битых внутренних href;
    страницы банка входят в обход."""
    mk = _mkdocs_exe()
    assert rev_site["code"] == 0, f"сборка REV: код {rev_site['code']}"
    wt = rev_site["wt"]
    with tempfile.TemporaryDirectory(prefix="b12bank-html-") as d:
        dest = Path(d) / "out"
        r = subprocess.run([mk, "build", "-f", str(wt / "site_build" / "mkdocs.yml"), "-d", str(dest)],
                           cwd=str(wt), capture_output=True, text=True, encoding="utf-8", timeout=900)
        assert r.returncode == 0, f"mkdocs build: код {r.returncode}\n{(r.stdout + r.stderr)[-3000:]}"
        res = _crawl(dest)
    assert res["pages"] > 0, "в сборке нет HTML-страниц"
    assert res["bank_pages"] > 0, "страницы банка не попали в обход HTML"
    assert not res["broken"], f"битых внутренних href: {len(res['broken'])}\n" + "\n".join(
        f"  {p} → {h} ({why})" for p, h, why in res["broken"][:30])
    print(f"HTML-страниц {res['pages']}, из них банка {res['bank_pages']}, внутренних href {res['internal']}, "
          f"разрешено {res['ok']}, битых 0")


class _Html(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == "a" and d.get("href") is not None:
            self.hrefs.append(d["href"])


def _crawl(site):
    """Обход *.html (кроме 404.html), как в tests/test_B30.py INV-1."""
    pages = {}
    for p in sorted(site.rglob("*.html")):
        rel = p.relative_to(site).as_posix()
        if rel != "404.html":
            h = _Html()
            h.feed(p.read_text(encoding="utf-8"))
            pages[rel] = h.hrefs
    ok, broken, internal = 0, [], 0
    for page in sorted(pages):
        for href in pages[page]:
            if href.startswith(SKIP_SCHEMES) or href.startswith("#"):
                continue
            internal += 1
            path = unquote(href.partition("#")[0].split("?", 1)[0])
            if path.startswith("/"):
                if not path.startswith(SITE_PREFIX):
                    broken.append((page, href, "абсолютный путь без префикса"))
                    continue
                joined = posixpath.normpath(path[len(SITE_PREFIX):] or ".")
            else:
                joined = posixpath.normpath(posixpath.join(posixpath.dirname(page), path))
            if joined == ".." or joined.startswith("../"):
                broken.append((page, href, "выход за пределы сайта"))
                continue
            if (site / joined).is_file() or (site / joined / "index.html").is_file():
                ok += 1
            else:
                broken.append((page, href, f"нет {joined} ни файлом, ни каталогом с index.html"))
    bank_pages = sum(1 for p in pages if p.startswith("course-1/bank/"))
    return {"pages": len(pages), "internal": internal, "ok": ok, "broken": broken, "bank_pages": bank_pages}


# ---------------------------------------------------------------- INV-6 (регрессия и границы)
def test_inv_6_nested_not_slow_suite_without_this_file_exit_0():
    """INV-6: вложенный pytest tests/ -m "not slow" без этого файла завершается с кодом 0."""
    r = subprocess.run([sys.executable, "-m", "pytest", "tests/", "-q", "-m", "not slow",
                        "--ignore=tests/test_B12bank.py", "-p", "no:cacheprovider"],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, f"код {r.returncode}\n{r.stdout[-3000:]}\n{r.stderr[-1000:]}"


def test_inv_6_task_files_within_allowed_list():
    """INV-6: файлы коммитов «B12-bank:» (против родителей) ⊂ список спеки + два явных исключения
    (tests/test_meta_structure.py — правка META-1 из отчёта кодера; reports/{coder,tester,reviewer}-B12-bank.md — отчёты ролей пайплайна)."""
    def allowed(f):
        if f.startswith(BANK + "/") and "/" not in f[len(BANK) + 1:] and f.endswith(".md"):
            return True
        if re.fullmatch(r"docs/decisions/0017-[^/]*\.md", f):
            return True
        return f in {f"{C1}/README.md", "site/build_site.py", "tests/test_B12bank.py", "tests/README.md",
                     "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md", "specs/B12-bank.md",
                     "tests/test_meta_structure.py", "reports/coder-B12-bank.md",
                     "reports/tester-B12-bank.md", "reports/reviewer-B12-bank.md"}
    bad = sorted(f for f in TASK_FILES if not allowed(f))
    assert not bad, f"файлы вне белого списка: {bad}"


def test_inv_6_no_ipynb_in_task_files():
    """INV-6: среди файлов коммитов «B12-bank:» нет *.ipynb."""
    bad = sorted(f for f in TASK_FILES if f.endswith(".ipynb"))
    assert not bad, f"ноутбуки в коммитах задачи: {bad}"


def test_inv_6_course_readme_one_added_line_with_bank_index():
    """INV-6: в README курса добавлена ровно одна непустая строка, в ней bank/index.md (BASE → REV)."""
    path = f"{C1}/README.md"
    diff = _git("diff", "--unified=0", BASE, REV, "--", path)
    added = [ln[1:] for ln in diff.splitlines() if ln.startswith("+") and not ln.startswith("+++")]
    nonempty = [ln for ln in added if ln.strip()]
    assert len(nonempty) == 1, f"непустых добавленных строк {len(nonempty)}: {nonempty}"
    assert "bank/index.md" in nonempty[0], f"строка без bank/index.md: {nonempty[0]!r}"


def test_inv_6_adr_0017_mentions_bank_0013_0015_0016():
    """INV-6: ADR 0017 на REV упоминает «bank/», «ADR 0013», «ADR 0015» и «ADR 0016»."""
    names = sorted(f for f in REV_FILES if re.fullmatch(r"docs/decisions/0017-[^/]*\.md", f))
    assert len(names) == 1, f"ADR 0017 на REV: {names}"
    text = _git("show", f"{REV}:{names[0]}")
    for s in ("bank/", "ADR 0013", "ADR 0015", "ADR 0016"):
        assert s in text, f"в ADR 0017 нет «{s}»"
