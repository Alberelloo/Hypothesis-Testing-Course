"""Тесты Q07: П4 `cell-087` — регламент «Взглядов мало» только GST, сноска про Бонферрони с числами из 09
(specs/Q07.md, INV-1…INV-5; общие инварианты Q1 Q-INV-A…D, применимые к Q07).

Конвенции tests/README.md (регрессионные тесты задачи Qxx):
- объекты задачи — коммиты с темой, начинающейся с «Q07:»; BASE = родитель первого из них (201ffff^ = 313a465);
- REV = последний коммит «Q07:», меняющий *.ipynb (201ffff); env Q07_REV переопределяет REV
  (Q07_REV=201ffff^ — состояние до задачи; INV-1…INV-3 на нём обязаны падать);
- тексты ноутбуков читаются с BASE и REV через git show, разбор через json; сети нет;
- детекторы (`*_detector_*`) прогоняют те же предикаты на BASE или на мутанте независимо от Q07_REV
  и обязаны находить нарушения;
- INV-2 (Q-INV-C, Q11): числа 0.578 и 0.777 сверяются по значению с допуском 5e-4 против text/plain вывода
  ячейки лекции 09 без id; ячейка опознаётся по подстроке `looks_share = np.arange(1, 11) / 10`
  (в нотации спеки — `gen039`, ячейка с индексом 39);
- INV-4: регрессия — подпроцесс pytest по шести файлам с -m "not slow"; сайт — подпроцесс build_site.py;
- сверх спеки — только предупреждения (warnings), не падения.
"""
import copy
import json
import os
import re
import subprocess
import sys
import warnings
from pathlib import Path

import pytest

NESTED_ENV = "Q07_NESTED"
ROOT = Path(__file__).resolve().parents[1]
C1 = "1. Дизайн и анализ экспериментов"
P4 = f"{C1}/П4. Последовательное тестирование/practice.ipynb"
L09 = f"{C1}/09. Последовательное тестирование/lecture.ipynb"
ADR = "docs/decisions/0025-q07-p4-bonferroni.md"
TASK = "Q07:"
CELL = "cell-087"
TOL = 5e-4  # сверка по значению с допуском (Q-INV-C)
ROW_OLD = "| Взглядов мало, они известны заранее | **GST** или Бонферрони |\n"
ROW_NEW = "| Взглядов мало, они известны заранее | **GST** |\n"
ROW_NEW_NOLF = ROW_NEW.rstrip("\n")
R2_ANCHOR = ("| Малый трафик и неравный сплит | Сначала A/A-симуляция на своей метрике, нормальному приближению "
             "не верим |\n")
FOOT_LABEL = "Примечание к строке «Взглядов мало»"
FOOT = ("Примечание к строке «Взглядов мало»: Бонферрони допустим, но теряет мощность: 0.578 против 0.777 у GST "
        "O'Brien–Fleming в сравнении методов лекции 09 (10 взглядов, эффект равен MDE).\n")
GEN039_MARK = "looks_share = np.arange(1, 11) / 10"
BONF_LABEL = "Бонферрони"
GST_LABEL = "GST, O'Brien-Fleming"  # ASCII-апостроф и дефис, как в выводе 09
# файлы, которые коммиты «Q07:» могут менять (Q-INV-B: спека + учётные файлы DoD)
ALLOWED_FILES = {P4, ADR, "specs/Q07.md", "reports/coder-Q07.md", "reports/tester-Q07.md",
                 "reports/reviewer-Q07.md", "tests/test_Q07.py", "tests/README.md", "docs/PROGRESS.md",
                 "IMPROVEMENT-BACKLOG.md"}
REGRESSION = ["tests/test_B04.py", "tests/test_B06c.py", "tests/test_B16.py", "tests/test_B15a.py",
              "tests/test_B18.py", "tests/test_B12bank.py"]


# ---------------------------------------------------------------- git
def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", check=True, stdin=subprocess.DEVNULL).stdout


def _text(rev, rel):
    r = subprocess.run(["git", "show", f"{rev}:{rel}"], cwd=ROOT, capture_output=True, stdin=subprocess.DEVNULL)
    assert r.returncode == 0, f"файла {rel} нет на ревизии {rev}: {r.stderr.decode('utf-8', 'replace').strip()}"
    return r.stdout.decode("utf-8")


def _files_of(commit):
    return {f for f in _git("show", "--name-only", "--format=", commit).splitlines() if f}


def _task_commits():
    rows = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H\t%s").splitlines()]
    return [h for h, s in rows if s.startswith(TASK)]


COMMITS = _task_commits()
assert COMMITS, "нет коммитов с темой «Q07:»"
NB_COMMITS = [h for h in COMMITS if any(f.endswith(".ipynb") for f in _files_of(h))]
assert NB_COMMITS, "нет коммитов «Q07:», меняющих *.ipynb"
BASE = f"{COMMITS[0]}^"
REV = os.environ.get("Q07_REV") or NB_COMMITS[-1]
TASK_FILES = set().union(*(_files_of(h) for h in COMMITS))


# ---------------------------------------------------------------- ноутбуки
def _nb(rev, rel):
    return json.loads(_text(rev, rel))


def _join(t):
    return "".join(t) if isinstance(t, list) else (t or "")


def _src(cell):
    return _join(cell.get("source", ""))


def _src_list(cell):
    s = cell.get("source", "")
    return list(s) if isinstance(s, list) else [s]


def _by_id(nb, cid):
    hits = [c for c in nb["cells"] if c.get("id") == cid]
    assert len(hits) == 1, f"ячейка {cid}: найдено {len(hits)}, ожидалась 1"
    return hits[0]


def _md_texts(nb):
    return [_src(c) for c in nb["cells"] if c.get("cell_type") == "markdown"]


def _dump(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False)


def _roundtrip_ok(raw, nb):
    return json.dumps(nb, ensure_ascii=False, indent=1) + "\n" == raw


def _whitelist_violations(files):
    return sorted(f for f in files if f not in ALLOWED_FILES)


def _qina_bad(files):
    return sorted(f for f in files
                  if (f.endswith("README.md") and not f.startswith("tests/")) or f in {"PLAN.md", "tests/hours_canon.py"})


def _qind_bad(files):
    return sorted(f for f in files if f.endswith(".ipynb") and f != P4)


# ---------------------------------------------------------------- INV-1: текст регламента П4
def inv1_row_errors(src):
    """(а) строк-таблиц с «Бонферрони» нет; (б) строка «| Взглядов мало…» — ровно одна и равна ROW_NEW."""
    errs = []
    for ln in src.splitlines():
        if ln.lstrip().startswith("|") and "Бонферрони" in ln:
            errs.append(f"строка таблицы с «Бонферрони»: {ln!r}")
    rows = [ln for ln in src.splitlines() if ln.startswith("| Взглядов мало")]
    if rows != [ROW_NEW_NOLF]:
        errs.append(f"строки «| Взглядов мало» = {rows!r}, ожидалась одна {ROW_NEW_NOLF!r}")
    return errs


def inv1_footnote_errors(src):
    """(в) «Бонферрони» в cell-087 ровно один раз; строка с ним содержит «мощност», 0.578, 0.777, «лекции 09»,
    «10 взглядов», «MDE»."""
    errs = []
    n = src.count("Бонферрони")
    if n != 1:
        errs.append(f"«Бонферрони» в {CELL}: {n} раз, ожидался 1")
    line = next((ln for ln in src.splitlines() if "Бонферрони" in ln), "")
    for term in ("мощност", "0.578", "0.777", "лекции 09", "10 взглядов", "MDE"):
        if term not in line:
            errs.append(f"в строке-сноске нет {term!r}: {line!r}")
    return errs


def inv1_markdown_errors(nb):
    """(г) во всех markdown-ячейках П4 строка с «Бонферрони» и «GST» вместе содержит «мощност»."""
    errs = []
    for text in _md_texts(nb):
        for ln in text.splitlines():
            if "Бонферрони" in ln and "GST" in ln and "мощност" not in ln:
                errs.append(f"markdown: строка с «Бонферрони» и «GST» без «мощност»: {ln[:120]!r}")
    return errs


def test_inv_1_table_row_gst_only_on_rev():
    """INV-1 (а, б; крит. 1): в cell-087 REV нет строки таблицы с «Бонферрони»; строка «Взглядов мало»
    равна `| Взглядов мало, они известны заранее | **GST** |`."""
    src = _src(_by_id(_nb(REV, P4), CELL))
    errs = inv1_row_errors(src)
    assert not errs, "\n".join(errs)


def test_inv_1_footnote_one_bonferroni_with_terms_on_rev():
    """INV-1 (в; крит. 2): «Бонферрони» в cell-087 REV ровно один раз, в строке-сноске есть «мощност», «0.578»,
    «0.777», «лекции 09», «10 взглядов», «MDE»."""
    src = _src(_by_id(_nb(REV, P4), CELL))
    errs = inv1_footnote_errors(src)
    assert not errs, "\n".join(errs)


def test_inv_1_markdown_bonferroni_and_gst_lines_mention_power_on_rev():
    """INV-1 (г; крит. 1–2): во всех markdown-ячейках П4 на REV строка с «Бонферрони» и «GST» содержит «мощност»."""
    errs = inv1_markdown_errors(_nb(REV, P4))
    assert not errs, "\n".join(errs)


def test_inv_1_detector_power_on_base():
    """INV-1 (детектор): на BASE предикаты (а), (в) и (г) обязаны находить нарушения (строка таблицы с
    «Бонферрони», нет сноски с мощностью)."""
    base = _nb(BASE, P4)
    src = _src(_by_id(base, CELL))
    row = inv1_row_errors(src)
    foot = inv1_footnote_errors(src)
    md = inv1_markdown_errors(base)
    assert any("строка таблицы с «Бонферрони»" in e for e in row), f"(а) не сработал на BASE: {row}"
    assert foot, "(в) не сработал на BASE: нет ни одного нарушения"
    assert md, "(г) не сработал на BASE"


# ---------------------------------------------------------------- INV-2: числа сноски и 09
def gen039_cell(l09):
    hits = [c for c in l09["cells"] if c.get("cell_type") == "code" and GEN039_MARK in _src(c)]
    assert len(hits) == 1, f"ячеек с «{GEN039_MARK}» в 09: {len(hits)}, ожидалась 1"
    return hits[0]


def gen039_table(cell):
    """Первый блок text/plain-таблицы (до «Размер, %»): значения столбца «Эффект = MDE» строк
    «Бонферрони» и «GST, O'Brien-Fleming». Возвращает (dict метод→значение, список ошибок)."""
    # у ячейки несколько text/plain-выводов (фигура, таблица): берём тот, где таблица «Доля значимых»
    plains = [_join(o["data"]["text/plain"]) for o in cell.get("outputs", [])
              if "text/plain" in o.get("data", {}) and "Доля значимых" in _join(o["data"]["text/plain"])]
    plain = plains[0] if len(plains) == 1 else ""
    errs = [] if len(plains) == 1 else [f"text/plain с «Доля значимых» в ячейке 09: {len(plains)}, ожидался 1"]
    block = []
    for ln in plain.splitlines():
        if "Размер, %" in ln:
            break
        block.append(ln)
    text = "\n".join(block)
    for col in ("Доля значимых", "A/A", "Эффект = 1.5 MDE", "Эффект = MDE"):
        if col not in text:
            errs.append(f"в первом блоке 09 нет столбца/заголовка {col!r}")
    values = {}
    for label in (BONF_LABEL, GST_LABEL):
        rows = [ln for ln in block if ln.startswith(label)]
        if len(rows) != 1:
            errs.append(f"строк «{label}» в первом блоке 09: {len(rows)}, ожидалась 1")
            continue
        nums = re.findall(r"\d+\.\d+", rows[0])
        if len(nums) != 3:
            errs.append(f"в строке «{label}» {len(nums)} чисел, ожидалось 3: {rows[0]!r}")
            continue
        values[label] = float(nums[2])
    return values, errs


def inv2_errors(src, l09):
    """(INV-2) числа сноски {0.578, 0.777} сверяются по значению с «Эффект = MDE» 09 при |Δ| < TOL;
    первое число сноски — Бонферрони, второе — GST; 10 взглядов сверяется с np.arange(1, 11) в ячейке 09."""
    errs = []
    lines = [ln for ln in src.splitlines() if "Бонферрони" in ln]
    if len(lines) != 1:
        return [f"строк с «Бонферрони» в {CELL}: {len(lines)}, ожидалась 1 (строка-сноска)"]
    foot = lines[0]
    nums = [float(x) for x in re.findall(r"\d+\.\d+", foot)]
    if len(nums) != 2:
        return [f"в строке-сноске {len(nums)} десятичных чисел, ожидалось 2: {foot!r}"]
    cell09 = gen039_cell(l09)
    values, terr = gen039_table(cell09)
    errs += terr
    if set(values) == {BONF_LABEL, GST_LABEL}:
        a, b = nums
        if abs(a - values[BONF_LABEL]) >= TOL:
            errs.append(f"сноска {a} ≠ 09 «{BONF_LABEL}» {values[BONF_LABEL]} (допуск {TOL})")
        if abs(b - values[GST_LABEL]) >= TOL:
            errs.append(f"сноска {b} ≠ 09 «{GST_LABEL}» {values[GST_LABEL]} (допуск {TOL})")
    m = re.search(r"\((\d+) взглядов", foot)
    if not m or int(m.group(1)) != len(range(1, 11)):
        errs.append(f"«N взглядов» в сноске: {m.group(1) if m else None}, ожидалось {len(range(1, 11))}")
    if "np.arange(1, 11) / 10" not in _src(cell09):
        errs.append("в ячейке 09 нет подстроки «np.arange(1, 11) / 10»")
    return errs


def test_inv_2_footnote_numbers_match_lecture09_on_rev():
    """INV-2 (крит. 3; Q-INV-C): 0.578 и 0.777 в сноске REV совпадают по значению (|Δ| < 5e-4) со столбцом
    «Эффект = MDE» строк «Бонферрони» и «GST, O'Brien-Fleming» первого блока вывода ячейки 09."""
    src = _src(_by_id(_nb(REV, P4), CELL))
    errs = inv2_errors(src, _nb(REV, L09))
    assert not errs, "\n".join(errs)


def test_inv_2_lecture09_table_values_read_as_expected_on_rev():
    """INV-2 (опора сверки): значения 09 в первом блоке — 0.578 (Бонферрони) и 0.777 (GST O'Brien–Fleming)."""
    values, errs = gen039_table(gen039_cell(_nb(REV, L09)))
    assert not errs, "\n".join(errs)
    assert abs(values["Бонферрони"] - 0.578) < TOL, values
    assert abs(values["GST, O'Brien-Fleming"] - 0.777) < TOL, values


def test_inv_2_detector_power_on_base():
    """INV-2 (детектор): на BASE строка-сноска отсутствует (единственная строка с «Бонферрони» без чисел) —
    предикат обязан падать."""
    base_src = _src(_by_id(_nb(BASE, P4), CELL))
    errs = inv2_errors(base_src, _nb(REV, L09))
    assert errs, "детектор INV-2 не сработал на BASE"


def test_inv_2_detector_substituted_0587_fails_on_rev():
    """INV-2 (детектор, спека): подмена 0.578 на 0.587 в копии сноски REV обязана падать (|0.587−0.578| > 5e-4)."""
    src = _src(_by_id(_nb(COMMITS[-1], P4), CELL))  # коммит задачи, не Q07_REV
    mutated = src.replace("0.578", "0.587")
    assert mutated != src, "подмена не применилась"
    errs = inv2_errors(mutated, _nb(REV, L09))
    assert any("0.587" in e for e in errs), f"детектор не сработал на 0.587: {errs}"


# ---------------------------------------------------------------- INV-3: структура и байты
def reverse_r1_r2(src_list):
    """Обратные замены на списке элементов source cell-087 REV: ROW_NEW → ROW_OLD; удаляются элемент сноски
    и следующий за ним «\\n». Возвращает (список, список ошибок)."""
    lst = list(src_list)
    errs = []
    idx = [i for i, e in enumerate(lst) if e == ROW_NEW]
    if len(idx) != 1:
        return None, [f"элемент ROW_NEW встречается {len(idx)} раз, ожидался 1"]
    lst[idx[0]] = ROW_OLD
    fidx = [i for i, e in enumerate(lst) if e == FOOT]
    if len(fidx) != 1:
        return None, [f"элемент-сноска FOOT встречается {len(fidx)} раз, ожидался 1"]
    i = fidx[0]
    if i + 1 >= len(lst) or lst[i + 1] != "\n":
        return None, ["за сноской не идёт элемент «\\n»"]
    del lst[i:i + 2]
    return lst, errs


def inv3_other_cells_errors(base, rev):
    """Список id REV = BASE; каждая ячейка ≠ cell-087 равна BASE по json; метаданные ноутбука равны BASE."""
    errs = []
    ids_b = [c.get("id") for c in base["cells"]]
    ids_r = [c.get("id") for c in rev["cells"]]
    if ids_r != ids_b:
        return ["список id REV не равен BASE"]
    cb = {c.get("id"): c for c in base["cells"]}
    cr = {c.get("id"): c for c in rev["cells"]}
    for cid in ids_b:
        if cid != CELL and _dump(cr[cid]) != _dump(cb[cid]):
            errs.append(f"ячейка {cid} отличается от BASE")
    meta_b = {k: v for k, v in base.items() if k != "cells"}
    meta_r = {k: v for k, v in rev.items() if k != "cells"}
    if _dump(meta_r) != _dump(meta_b):
        errs.append("метаданные ноутбука отличаются от BASE")
    return errs


def inv3_cell087_errors(base, rev):
    """cell-087 после обратных замен R1/R2 равна BASE; не-source поля cell-087 равны BASE."""
    rc, bc = _by_id(rev, CELL), _by_id(base, CELL)
    errs = []
    if _dump({k: v for k, v in rc.items() if k != "source"}) != _dump({k: v for k, v in bc.items() if k != "source"}):
        errs.append(f"{CELL}: не-source поля отличаются от BASE")
    back, rerr = reverse_r1_r2(_src_list(rc))
    errs += rerr
    if back is not None and back != _src_list(bc):
        errs.append(f"{CELL} после обратных замен не равна BASE")
    return errs


def inv3_old_lines_errors(base):
    """Старая строка R1 и якорь R2 встречаются в BASE ровно один раз среди всех элементов source всех ячеек."""
    elems = [e for c in base["cells"] for e in _src_list(c)]
    return [f"в BASE старая строка встречается {elems.count(old)} раз: {old[:60]!r}"
            for old in (ROW_OLD, R2_ANCHOR) if elems.count(old) != 1]


def test_inv_3_ids_and_other_cells_and_metadata_equal_base_on_rev():
    """INV-3 (крит. 4; Q-INV-D): список id П4 на REV равен BASE; ячейки ≠ cell-087 равны BASE по json;
    метаданные ноутбука равны BASE."""
    errs = inv3_other_cells_errors(_nb(BASE, P4), _nb(REV, P4))
    assert not errs, "\n".join(errs)


def test_inv_3_cell087_reverse_substitution_gives_base_on_rev():
    """INV-3 (крит. 4): cell-087 REV после обратных замен (ROW_NEW→ROW_OLD, удаление сноски и её «\\n») даёт source,
    равный BASE; не-source поля cell-087 равны BASE."""
    errs = inv3_cell087_errors(_nb(BASE, P4), _nb(REV, P4))
    assert not errs, "\n".join(errs)


def test_inv_3_old_lines_unique_in_base_and_bytes_format_on_rev():
    """INV-3 (крит. 4): старая строка R1 и якорь R2 встречаются в BASE ровно один раз среди всех элементов source;
    байты REV равны json.dumps(indent=1, ensure_ascii=False) + «\\n»."""
    errs = inv3_old_lines_errors(_nb(BASE, P4))
    assert not errs, "\n".join(errs)
    raw = _text(REV, P4)
    assert _roundtrip_ok(raw, json.loads(raw)), "байты REV не равны json.dumps(indent=1, ensure_ascii=False)+«\\n»"


def test_inv_3_detector_structure_flags_base_and_mutants():
    """INV-3 (детектор): обратная замена на BASE падает (нет ROW_NEW); правка чужой ячейки на копии REV
    помечается; переформатирование с indent=2 помечается."""
    base, rev = _nb(BASE, P4), _nb(REV, P4)
    back, errs = reverse_r1_r2(_src_list(_by_id(base, CELL)))
    assert errs and back is None, "детектор обратной замены не сработал на BASE"
    mut = copy.deepcopy(rev)
    c0 = next(c for c in mut["cells"] if c.get("id") != CELL and c.get("cell_type") == "code")
    c0["source"] = _src(c0) + " "
    errs_m = inv3_other_cells_errors(base, mut)
    assert any("отличается от BASE" in e for e in errs_m), f"детектор чужой правки не сработал: {errs_m}"
    raw_ind2 = json.dumps(rev, ensure_ascii=False, indent=2) + "\n"
    assert not _roundtrip_ok(raw_ind2, rev), "детектор формата не сработал на indent=2"


# ---------------------------------------------------------------- INV-4: регрессия, сайт, белый список
def test_inv_4_regression_files_not_slow_pass():
    """INV-4 (крит. 5): pytest по test_B04, test_B06c, test_B16, test_B15a, test_B18, test_B12bank с -m "not slow"
    проходит (подпроцесс текущей среды). Защита от рекурсии: test_B12bank (INV-6) сам запускает набор tests/ без
    себя, а этот набор содержит test_Q07; дочерний прогон получает Q07_NESTED=1, и здесь тест в нём пропускается."""
    if os.environ.get(NESTED_ENV):
        pytest.skip("вложенный прогон (Q07_NESTED=1): регрессия проверяется верхним уровнем, без рекурсии")
    env = {**os.environ, NESTED_ENV: "1"}
    r = subprocess.run([sys.executable, "-m", "pytest", *REGRESSION, "-m", "not slow", "-q", "-p", "no:cacheprovider"],
                       cwd=ROOT, capture_output=True, text=True, timeout=1500, stdin=subprocess.DEVNULL, env=env)
    assert r.returncode == 0, f"регрессия код {r.returncode}\n{r.stdout[-2500:]}\n{r.stderr[-800:]}"


def test_inv_4_build_site_exit_zero():
    """INV-4 (крит. 6): python site/build_site.py возвращает 0."""
    r = subprocess.run([sys.executable, "site/build_site.py"], cwd=ROOT, capture_output=True, text=True,
                       timeout=540, stdin=subprocess.DEVNULL)
    assert r.returncode == 0, f"build_site код {r.returncode}\nstderr:{r.stderr[-1500:]}"


def test_inv_4_commit_files_within_whitelist():
    """INV-4 (Q-INV-B; крит. 6): файлы коммитов «Q07:» входят в белый список задачи."""
    bad = _whitelist_violations(TASK_FILES)
    assert not bad, f"файлы вне белого списка: {bad}"


def test_inv_4_detector_whitelist_flags_foreign_files():
    """INV-4 (детектор белого списка): ядро 03, site/, PLAN.md, tests/hours_canon.py и README занятия — помечаются."""
    foreign = {"site/build_site.py", "PLAN.md", "tests/hours_canon.py", f"{C1}/03. Фиктивное занятие/lecture.ipynb",
               f"{C1}/П3. Тестирование в оффлайн/README.md"}
    assert set(_whitelist_violations(TASK_FILES | foreign)) == foreign, "детектор белого списка не сработал"


# ---------------------------------------------------------------- INV-5: ADR 0025
def test_inv_5_adr_has_required_terms_on_rev():
    """INV-5 (документ): ADR 0025 содержит «гибрид», «0.578», «0.777», «gen039», «cell-087», «ADR 0020»."""
    missing = _adr_missing(_text(REV, ADR))
    assert not missing, f"в ADR нет: {missing}"


def _adr_missing(adr):
    """Термины INV-5; «гибрид» без учёта регистра (в ADR заголовок «D1. Гибрид»)."""
    low = adr.lower()
    return [t for t in ("гибрид", "0.578", "0.777", "gen039", "cell-087", "adr 0020") if t not in low]


def test_inv_5_detector_adr_without_hybrid_is_flagged():
    """INV-5 (детектор): ADR без слова «гибрид» (любого регистра) помечается — термин попадает в список недостающих."""
    adr = re.sub("гибрид", "", _text(COMMITS[-1], ADR), flags=re.IGNORECASE)  # коммит задачи, не Q07_REV
    assert _adr_missing(adr) == ["гибрид"], f"детектор не сработал: {_adr_missing(adr)}"


# ---------------------------------------------------------------- Q-INV-A, Q-INV-D
def test_qinv_a_no_readme_hours_passports_touched():
    """Q-INV-A: в коммитах Q07 нет README занятий, PLAN.md, tests/hours_canon.py (часы, паспорта, шапки не меняются)."""
    bad = _qina_bad(TASK_FILES)
    assert not bad, f"затронуты учётные по Q-INV-A файлы: {bad}"


def test_qinv_d_only_p4_notebook_changed():
    """Q-INV-D: из ноутбуков коммиты Q07 меняют ровно П4; ядро 03/07/12/15 и прочие занятия не трогают."""
    assert not _qind_bad(TASK_FILES), f"посторонние ноутбуки: {_qind_bad(TASK_FILES)}"
    assert sorted(f for f in TASK_FILES if f.endswith(".ipynb")) == [P4]


def test_qinv_a_detector_readme_of_lesson_is_flagged():
    """Q-INV-A (детектор): README занятия и PLAN.md в списке файлов задачи помечаются."""
    fake = {f"{C1}/П4. Последовательное тестирование/README.md", "PLAN.md"}
    assert _qina_bad(TASK_FILES | fake) == sorted(fake), "детектор Q-INV-A не сработал"


def test_qinv_d_detector_foreign_notebook_is_flagged():
    """Q-INV-D (детектор): ноутбук ядра 03 в списке файлов задачи помечается."""
    fake = {f"{C1}/03. Фиктивное занятие/lecture.ipynb"}
    assert _qind_bad(TASK_FILES | fake) == sorted(fake), "детектор Q-INV-D не сработал"


# ---------------------------------------------------------------- сверх спеки (только информационно)
def test_info_beyond_spec_hints():
    """Сверх спеки (информационно, не падает): кандидат П4 cell-010 «порог 0.05 / 14» (ADR 0025); упоминания
    «Бонферрони» в Курсе I вне 09 и cell-087 П4 (кандидаты, если найдутся)."""
    notes = []
    p4 = _nb(REV, P4)
    if "порог 0.05" in _src(_by_id(p4, "cell-010")):
        notes.append("П4 cell-010: «порог 0.05 / 14» — кандидат из ADR 0025 (вне Q07)")
    for rel in _git("ls-tree", "-r", "--name-only", REV).splitlines():
        if not rel.startswith(C1) or rel == P4 or "/09. " in rel:
            continue
        if rel.endswith(".ipynb"):
            for c in _nb(REV, rel).get("cells", []):
                if "Бонферрони" in _src(c):
                    notes.append(f"{rel} {c.get('id')}: «Бонферрони» (вне Q07)")
        elif rel.endswith(".md"):
            if "Бонферрони" in _text(REV, rel):
                notes.append(f"{rel}: «Бонферрони» (вне Q07)")
    for n in notes:
        warnings.warn(n)
