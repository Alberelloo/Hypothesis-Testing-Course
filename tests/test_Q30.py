"""Тесты Q30: таймауты вложенных полных быстрых наборов (specs/Q30.md), INV-1…INV-6.

Без подпроцессов pytest: только ast, git show и чтение текста. Вложенные полные наборы этим файлом НЕ запускаются.
- REV = env Q30_REV или HEAD (состояние коммитов, не рабочее дерево).
- INV2_REV = env Q30_INV2_REV или последний «Q30:»-коммит в истории REV, меняющий test_Q11/test_Q12 (V15:
  законные поздние правки этих файлов, напр. V6, не должны краснить INV-2; INV-3…INV-7 остаются на REV).
- BASE = родитель первого коммита с темой, начинающейся с «Q30:» (поиск по теме, не --grep).
- Детекторы: функции проверки принимают словарь текстов; тесты *_detector_* подают мутанты в памяти
  (рабочие файлы не трогаются) и требуют, чтобы проверка краснела.
- Решение формана (specs/Q30.md, «Решение формана»): tests/test_B12bank.py разрешён ровно одной строкой
  «@pytest.mark.slow» перед test_inv_6_nested_not_slow_suite_without_this_file_exit_0 (INV-5, INV-6).
"""
import ast
import fnmatch
import difflib
import functools
import math
import os
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REV = os.environ.get("Q30_REV", "HEAD")

T_MEAS = 2644                                   # замер Q1 (fe2c559), docs/PROGRESS.md
GROWTH = 1.2
MARGIN = 0.40
T_REF = math.ceil(T_MEAS * GROWTH)              # 3173
MIN_TIMEOUT = math.ceil((1 + MARGIN) * T_REF)   # 4443
NEW_TIMEOUT = 5400

Q11 = "test_Q11.py"
Q12 = "test_Q12.py"
B12 = "test_B12bank.py"
Q11_FUNC = "test_inv_5_full_non_slow_suite_exit_zero"
Q12_FUNC = "test_inv_5_full_not_slow_suite_green"
B12_FUNC = "test_inv_6_nested_not_slow_suite_without_this_file_exit_0"

# Таблица вложенных полных прогонов из specs/Q30.md (7 строк, инвентаризация на HEAD 04375b4).
TABLE = {
    ("test_B17c.py", "test_inv_6_slow_full_not_slow_suite_green_without_this_file"),
    ("test_Q17.py", "test_inv_5_not_slow_suite_has_no_named_reds"),
    ("test_Q11.py", Q11_FUNC),
    ("test_Q12.py", Q12_FUNC),
    ("test_B17site.py", "test_inv_5_not_slow_suite_green"),
    ("test_Q13.py", "test_inv_7_suite_not_slow_no_failures_on_head"),
    ("test_B12bank.py", B12_FUNC),
}

# Белый список файлов коммитов «Q30:» (specs/Q30.md, «Можно менять») + решение формана для test_B12bank.py.
ALLOWED_FILES = {
    "tests/test_Q11.py", "tests/test_Q12.py", "tests/test_Q30.py", "tests/README.md",
    "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md", "specs/Q30.md",
}
FOREMAN_EXTRA = {"tests/test_B12bank.py"}
ALLOWED_GLOBS = ("reports/*Q30*",)


# ---------------------------------------------------------------- git и чтение источников

def _git(*args):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return r.stdout


@functools.lru_cache(maxsize=None)
def _show(rev, path):
    return _git("show", f"{rev}:{path}")


@functools.lru_cache(maxsize=None)
def _base():
    out = _git("log", "--reverse", "--format=%H%x09%s", REV)
    for line in out.splitlines():
        h, _, s = line.partition("\t")
        if s.startswith("Q30:"):
            return _git("rev-parse", f"{h}^").strip()
    pytest.fail("нет коммита с темой «Q30:» в истории REV")


@functools.lru_cache(maxsize=None)
def _inv2_rev():
    """INV2_REV: env `Q30_INV2_REV` или последний «Q30:»-коммит в истории REV, меняющий test_Q11/test_Q12."""
    env = os.environ.get("Q30_INV2_REV")
    if env:
        return env
    out = _git("log", "--format=%H%x09%s", REV, "--", f"tests/{Q11}", f"tests/{Q12}")
    for line in out.splitlines():
        h, _, s = line.partition("\t")
        if s.startswith("Q30:"):
            return h
    pytest.fail("нет коммита с темой «Q30:», меняющего test_Q11/test_Q12, в истории REV (shallow-клон?)")


@functools.lru_cache(maxsize=None)
def _q30_commits():
    out = _git("log", "--reverse", "--format=%H%x09%s", REV)
    res = []
    for line in out.splitlines():
        h, _, s = line.partition("\t")
        if s.startswith("Q30:"):
            res.append(h)
    return res


@functools.lru_cache(maxsize=None)
def _test_sources(rev):
    """{basename: text} для tests/test_*.py на ревизии rev."""
    names = _git("ls-tree", "-r", "--name-only", rev, "tests/").split()
    return {Path(p).name: _show(rev, p) for p in names if re.fullmatch(r"tests/test_[^/]*\.py", p)}


# ---------------------------------------------------------------- AST-помощники

def _func_or_none(tree, name):
    nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name]
    return nodes[0] if len(nodes) == 1 else None


def _is_mark_expr(node, name):
    """pytest.mark.<name> или pytest.mark.<name>(...)."""
    if isinstance(node, ast.Call):
        node = node.func
    return (isinstance(node, ast.Attribute) and node.attr == name and isinstance(node.value, ast.Attribute)
            and node.value.attr == "mark" and isinstance(node.value.value, ast.Name)
            and node.value.value.id == "pytest")


def _has_slow(fn, tree):
    if any(_is_mark_expr(d, "slow") for d in fn.decorator_list):
        return True
    for n in tree.body:
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "pytestmark" for t in n.targets):
            vals = n.value.elts if isinstance(n.value, (ast.List, ast.Tuple)) else [n.value]
            if any(_is_mark_expr(v, "slow") for v in vals):
                return True
    return False


def _str_args(call):
    """Строковые константы позиционных аргументов; элементы литерала-списка/кортежа тоже."""
    out = []
    for a in call.args:
        if isinstance(a, ast.Constant) and isinstance(a.value, str):
            out.append(a.value)
        elif isinstance(a, (ast.List, ast.Tuple)):
            out += [e.value for e in a.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)]
    return out


def _kw(call, name):
    for k in call.keywords:
        if k.arg == name:
            return k.value
    return None


def _num(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return node.value
    return None


def _is_subprocess_run(call):
    f = call.func
    return isinstance(f, ast.Attribute) and f.attr == "run" and isinstance(f.value, ast.Name) and f.value.id == "subprocess"


def _is_nested_full(call):
    s = _str_args(call)
    return "not slow" in s and ("tests" in s or "tests/" in s)


def _param_default(fn, name):
    """default-узел параметра name (None, если default нет). KeyError, если параметра нет."""
    a = fn.args
    pos = a.posonlyargs + a.args
    defaults = [None] * (len(pos) - len(a.defaults)) + list(a.defaults)
    for arg, d in zip(pos, defaults):
        if arg.arg == name:
            return d
    for arg, d in zip(a.kwonlyargs, a.kw_defaults):
        if arg.arg == name:
            return d
    raise KeyError(name)


class Unresolved(Exception):
    pass


def _effective_timeout(call, funcs):
    """Эффективный таймаут вложенного вызова: число, None (таймаута нет) или Unresolved."""
    tk = _kw(call, "timeout")
    if tk is not None:
        n = _num(tk)
        if n is None:
            raise Unresolved(f"timeout= не число: {ast.unparse(tk)}")
        return n
    f = call.func
    if isinstance(f, ast.Name) and f.id in funcs:
        helper = funcs[f.id]
        runs = [c for c in ast.walk(helper) if isinstance(c, ast.Call) and _is_subprocess_run(c)]
        if len(runs) != 1:
            raise Unresolved(f"помощник {f.id}: subprocess.run найдено {len(runs)}")
        t = _kw(runs[0], "timeout")
        if t is None:
            return None
        n = _num(t)
        if n is not None:
            return n
        if isinstance(t, ast.Name):
            try:
                d = _param_default(helper, t.id)  # kw вызова отсутствует (проверено выше) → default
            except KeyError:
                raise Unresolved(f"помощник {f.id}: параметр {t.id} не найден")
            if d is None:
                return None
            n = _num(d)
            if n is None:
                raise Unresolved(f"помощник {f.id}: default {t.id} не число")
            return n
        raise Unresolved(f"помощник {f.id}: timeout={ast.unparse(t)} не разрешим")
    return None


def scan(sources):
    """[(файл, функция, эффективный таймаут|None, строка)] по вложенным полным прогонам внутри test_* (верхний уровень
    и методы классов). Неразрешимый таймаут — AssertionError с сообщением."""
    res = []
    for fname in sorted(sources):
        tree = ast.parse(sources[fname], filename=fname)
        funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
        tests = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]
        for cls in (n for n in tree.body if isinstance(n, ast.ClassDef)):
            tests += [m for m in cls.body if isinstance(m, ast.FunctionDef) and m.name.startswith("test_")]
        for fn in tests:
            for call in ast.walk(fn):
                if isinstance(call, ast.Call) and _is_nested_full(call):
                    try:
                        t = _effective_timeout(call, funcs)
                    except Unresolved as e:
                        raise AssertionError(f"{fname}::{fn.name}:{call.lineno}: неразрешимый таймаут: {e}")
                    res.append((fname, fn.name, t, call.lineno))
    return res


def _violations(found):
    return [(f, fn, t) for f, fn, t, _ in found if t is not None and t < MIN_TIMEOUT]


def _print_table(found):
    print("\nвложенные полные прогоны (файл::функция timeout):")
    for f, fn, t, ln in sorted(found):
        print(f"  {f}::{fn}  timeout={t}  (строка {ln})")


# ---------------------------------------------------------------- проверки (принимают словарь текстов)

def _inv1_problems(src):
    p = []
    t11 = ast.parse(src[Q11])
    fn = _func_or_none(t11, Q11_FUNC)
    if fn is None:
        return [f"{Q11}: нет функции {Q11_FUNC}"]
    if not _has_slow(fn, t11):
        p.append(f"{Q11}: нет декоратора pytest.mark.slow")
    runs = [c for c in ast.walk(fn) if isinstance(c, ast.Call) and _is_subprocess_run(c)]
    if len(runs) != 1:
        p.append(f"{Q11}: subprocess.run в функции: {len(runs)}, ожидался 1")
    else:
        tk = _kw(runs[0], "timeout")
        n = _num(tk) if tk is not None else None
        if n != NEW_TIMEOUT:
            p.append(f"{Q11}: timeout={n!r}, ожидалась константа {NEW_TIMEOUT}")
        if n is not None and n < MIN_TIMEOUT:
            p.append(f"{Q11}: timeout {n} < MIN_TIMEOUT {MIN_TIMEOUT}")
        s = _str_args(runs[0])
        for need in ("-m", "not slow", "-q", "tests/"):
            if need not in s:
                p.append(f"{Q11}: в аргументах нет {need!r}")
    t12 = ast.parse(src[Q12])
    fn = _func_or_none(t12, Q12_FUNC)
    if fn is None:
        return p + [f"{Q12}: нет функции {Q12_FUNC}"]
    calls = [c for c in ast.walk(fn) if isinstance(c, ast.Call) and isinstance(c.func, ast.Name)
             and c.func.id == "_pytest_sub"]
    if len(calls) != 1:
        p.append(f"{Q12}: вызовов _pytest_sub: {len(calls)}, ожидался 1")
    else:
        tk = _kw(calls[0], "timeout")
        n = _num(tk) if tk is not None else None
        if n != NEW_TIMEOUT:
            p.append(f"{Q12}: timeout={n!r}, ожидалась константа {NEW_TIMEOUT}")
        if n is not None and n < MIN_TIMEOUT:
            p.append(f"{Q12}: timeout {n} < MIN_TIMEOUT {MIN_TIMEOUT}")
        s = _str_args(calls[0])
        for need in ("tests/", "-m", "not slow", "-q", "--ignore=tests/test_Q12.py"):
            if need not in s:
                p.append(f"{Q12}: позиционный аргумент {need!r} отсутствует")
    if not any(isinstance(n, ast.Constant) and n.value == "Q12_FULL" for n in ast.walk(fn)):
        p.append(f"{Q12}: в теле нет Q12_FULL")
    if not any(isinstance(n, ast.Attribute) and n.attr == "skip" and isinstance(n.value, ast.Name)
               and n.value.id == "pytest" for n in ast.walk(fn)):
        p.append(f"{Q12}: в теле нет pytest.skip")
    helper = _func_or_none(t12, "_pytest_sub")
    if helper is None:
        p.append(f"{Q12}: нет функции _pytest_sub")
    else:
        try:
            d = _num(_param_default(helper, "timeout"))
        except KeyError:
            d = None
        if d != 1800:
            p.append(f"{Q12}: default timeout _pytest_sub = {d!r}, ожидался 1800")
    return p


def _inv2_problems(base_src, rev_src, name):
    b = base_src[name].splitlines()
    r = rev_src[name].splitlines()
    if len(b) != len(r):
        return [f"{name}: число строк {len(b)} → {len(r)}"]
    diff = [i for i, (x, y) in enumerate(zip(b, r)) if x != y]
    if len(diff) != 1:
        return [f"{name}: отличаются {len(diff)} строк(и), ожидалась 1"]
    i = diff[0]
    if b[i].replace("timeout=3600", "timeout=5400") != r[i]:
        return [f"{name}: строка {i + 1} отличается не заменой timeout=3600 → timeout=5400"]
    return []


def _inv3_problems(sources):
    p = []
    try:
        found = scan(sources)
    except AssertionError as e:
        return [str(e)]
    have = {(f, fn) for f, fn, _, _ in found}
    missing = TABLE - have
    if missing:
        p.append(f"в корпусе не найдены строки таблицы: {sorted(missing)}")
    for f, fn, t in _violations(found):
        p.append(f"{f}::{fn}: timeout {t} < MIN_TIMEOUT {MIN_TIMEOUT}")
    return p


def _inv6_problems(sources):
    p = []
    try:
        found = scan(sources)
    except AssertionError as e:
        return [str(e)]
    trees = {}
    for f, fn, t, ln in found:
        tree = trees.setdefault(f, ast.parse(sources[f]))
        node = _func_or_none(tree, fn)
        if node is None:
            # метод класса: ищем во всех FunctionDef файла
            cands = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == fn]
            node = cands[0] if cands else None
        if node is None or not _has_slow(node, tree):
            p.append(f"{f}::{fn} (строка {ln}) запускает вложенный полный набор без pytest.mark.slow")
    return p


def _mutate(text, old, new, count=1):
    assert text.count(old) == count, f"мутант: ожидалось вхождений {count}, найдено {text.count(old)}"
    return text.replace(old, new)


# ---------------------------------------------------------------- INV-1

def test_inv_1_timeouts_q11_q12_give_margin_40pct():
    """INV-1: Q11 и Q12 — таймаут 5400, ≥ MIN_TIMEOUT (4443); структура вызовов и декораторов по спеке."""
    src = _test_sources(REV)
    probs = _inv1_problems(src)
    print(f"\nREV={REV}: T_MEAS={T_MEAS}, T_REF={T_REF}, MIN_TIMEOUT={MIN_TIMEOUT}, NEW={NEW_TIMEOUT}")
    print(f"проблем: {probs}")
    assert probs == []


def test_inv_1_detector_timeout_3600_is_red():
    """INV-1 детектор: в тексте test_Q11.py 3600 вместо 5400 — проверка краснеет (и на Q12 — тоже)."""
    src = dict(_test_sources(REV))
    src[Q11] = _mutate(src[Q11], "timeout=5400", "timeout=3600")
    probs = _inv1_problems(src)
    print(f"\nмутант Q11=3600 → проблемы: {probs}")
    assert any("timeout=3600" in x for x in probs), probs
    src = dict(_test_sources(REV))
    src[Q12] = _mutate(src[Q12], "timeout=5400)", "timeout=3600)")
    probs = _inv1_problems(src)
    print(f"мутант Q12=3600 → проблемы: {probs}")
    assert any("timeout=3600" in x for x in probs), probs


# ---------------------------------------------------------------- INV-2

def test_inv_2_minimal_diff_q11_q12():
    """INV-2: относительно BASE на INV2_REV в test_Q11.py и test_Q12.py отличается ровно одна строка, замена 3600 → 5400."""
    rev_id = _inv2_rev()
    if not os.environ.get("Q30_INV2_REV"):
        subject = _git("log", "-1", "--format=%s", rev_id).strip()
        assert subject.startswith("Q30:"), subject
    base, rev = _test_sources(_base()), _test_sources(rev_id)
    print(f"\nBASE={_base()[:12]} INV2_REV={rev_id[:12]}")
    probs = _inv2_problems(base, rev, Q11) + _inv2_problems(base, rev, Q12)
    for name in (Q11, Q12):
        bl, rl = base[name].splitlines(), rev[name].splitlines()
        print("\n".join(difflib.unified_diff(bl, rl, f"BASE/{name}", f"INV2_REV/{name}", lineterm="", n=0)))
    assert probs == [], probs


def test_inv_2_detector_no_change_is_red():
    """INV-2 детектор: тот же BASE как REV (правки нет) — проверка краснеет (0 отличий ≠ 1)."""
    base = _test_sources(_base())
    probs = _inv2_problems(base, base, Q11)
    print(f"\nмутант «правки нет» → {probs}")
    assert probs, "проверка пропустила отсутствие правки"


def test_inv_2_detector_head_drift_is_red():
    """INV-2 детектор: сравнение BASE ↔ HEAD непусто, пока на HEAD есть законная правка V6 в test_Q11.py
    (проверка видит её как лишнее отличие, т.е. смена ревизии не ослабила сравнение). Если это перестанет
    быть верным (правка V6 уйдёт/сольётся), тест покраснеет: пересмотреть детектор."""
    probs = _inv2_problems(_test_sources(_base()), _test_sources("HEAD"), Q11)
    print(f"\nBASE ↔ HEAD → {probs}")
    assert probs, "проверка не видит дрейф HEAD относительно BASE"


# ---------------------------------------------------------------- INV-3

def test_inv_3_scan_all_nested_full_runs_with_timeouts():
    """INV-3: сканер по всему корпусу REV находит строки таблицы (≥ 7); каждый таймаут ≥ MIN_TIMEOUT."""
    found = scan(_test_sources(REV))
    _print_table(found)
    have = {(f, fn) for f, fn, _, _ in found}
    assert TABLE <= have, f"не найдено: {sorted(TABLE - have)}"
    assert _violations(found) == [], _violations(found)
    # таблица для протокола: строки с известным таймаутом
    timeouts = {(f, fn): t for f, fn, t, _ in found}
    assert timeouts[("test_Q11.py", Q11_FUNC)] == NEW_TIMEOUT
    assert timeouts[("test_Q12.py", Q12_FUNC)] == NEW_TIMEOUT


def test_inv_3_detector_q11_3600_reports_only_q11():
    """INV-3 детектор: Q11 с 3600 — сканер сообщает ровно test_Q11.py::test_inv_5_full_non_slow_suite_exit_zero."""
    src = dict(_test_sources(REV))
    src[Q11] = _mutate(src[Q11], "timeout=5400", "timeout=3600")
    v = _violations(scan(src))
    print(f"\nмутант Q11=3600 → нарушения: {v}")
    assert v == [(Q11, Q11_FUNC, 3600)]


def test_inv_3_detector_q12_timeout_removed_is_default_1800():
    """INV-3 детектор: из вызова Q12 удалён timeout=5400 → эффективный таймаут 1800 (default помощника) → нарушение."""
    src = dict(_test_sources(REV))
    src[Q12] = _mutate(src[Q12], ", timeout=5400)", ")")
    found = scan(src)
    v = _violations(found)
    print(f"\nмутант Q12 без timeout → нарушения: {v}")
    assert (Q12, Q12_FUNC, 1800) in v, v


def test_inv_3_detector_unresolvable_timeout_fails():
    """INV-3 детектор: нечисловой timeout= в синтетическом модуле — провал с сообщением (не None)."""
    synth = {"test_synth.py": (
        "import subprocess\n"
        "T = 99\n"
        "def test_x():\n"
        "    subprocess.run(['pytest', '-m', 'not slow', 'tests/'], timeout=T)\n")}
    with pytest.raises(AssertionError, match="неразрешимый таймаут"):
        scan(synth)


# ---------------------------------------------------------------- INV-4

def test_inv_4_constants_match_progress_and_readme():
    """INV-4: замер 2644 с — в docs/PROGRESS.md; T_REF = 3173, MIN_TIMEOUT = 4443; числа — в tests/README.md."""
    progress = _show(REV, "docs/PROGRESS.md")
    readme = _show(REV, "tests/README.md")
    assert "за 2644 с" in progress, "в PROGRESS нет «за 2644 с»"
    assert T_MEAS == 2644 and T_REF == 3173 and MIN_TIMEOUT == 4443
    for s in ("2644", "3173", "4443"):
        assert s in readme, f"в tests/README.md нет {s}"


def test_inv_4_margin_percentages_are_computed_values():
    """INV-4 (контентный, числа текста = вычисленные): 5400 к 2644 — 104% / 51%; к 3173 — 70% / 41%."""
    pct = lambda x: f"{round(x * 100)}%"
    expected = [
        pct(NEW_TIMEOUT / T_MEAS - 1), pct((NEW_TIMEOUT - T_MEAS) / NEW_TIMEOUT),
        pct(NEW_TIMEOUT / T_REF - 1), pct((NEW_TIMEOUT - T_REF) / NEW_TIMEOUT),
    ]
    print(f"\nвычислено: {expected}")
    assert expected == ["104%", "51%", "70%", "41%"]
    readme = _show(REV, "tests/README.md")
    for s in expected:
        assert s in readme, f"в tests/README.md нет {s}"


# ---------------------------------------------------------------- INV-5

def test_inv_5_q30_commits_touch_only_allowed_files():
    """INV-5: объединение файлов коммитов «Q30:» ⊂ белый список (спека + решение формана); *.ipynb нет."""
    commits = _q30_commits()
    assert commits, "нет коммитов «Q30:»"
    files = set()
    for h in commits:
        files |= set(_git("show", "--name-only", "--format=", h).split())
    print(f"\nкоммиты Q30: {[c[:9] for c in commits]}")
    print(f"файлы: {sorted(files)}")
    allowed = ALLOWED_FILES | FOREMAN_EXTRA
    bad = sorted(f for f in files
                 if f not in allowed and not any(fnmatch.fnmatch(f, g) for g in ALLOWED_GLOBS))
    nb = sorted(f for f in files if f.endswith(".ipynb"))
    assert bad == [], f"вне белого списка: {bad}"
    assert nb == [], f"ноутбуки: {nb}"


# ---------------------------------------------------------------- INV-6

def test_inv_6_no_nonslow_test_runs_nested_full_suite():
    """INV-6: каждый вложенный полный прогон (сканер INV-3) находится в тесте с pytest.mark.slow."""
    sources = _test_sources(REV)
    found = scan(sources)
    print(f"\nвложенных полных прогонов на REV: {len(found)}")
    probs = _inv6_problems(sources)
    print(f"нарушения: {probs}")
    assert len(found) >= len(TABLE)
    assert probs == [], probs


def test_inv_6_detector_removing_slow_from_b12bank_is_red():
    """INV-6 детектор: снять @pytest.mark.slow с test_inv_6 в test_B12bank (в памяти) — проверка краснеет."""
    sources = dict(_test_sources(REV))
    sources[B12] = _mutate(sources[B12], "@pytest.mark.slow\ndef " + B12_FUNC, "def " + B12_FUNC)
    probs = _inv6_problems(sources)
    print(f"\nмутант без slow на B12bank INV-6 → {probs}")
    assert any(B12_FUNC in x for x in probs), probs


def test_inv_6_b12bank_diff_is_single_marker_line():
    """Доп. (решение формана): test_B12bank.py относительно BASE — ровно одна добавленная строка «@pytest.mark.slow»
    непосредственно перед test_inv_6."""
    b = _test_sources(_base())[B12].splitlines()
    r = _test_sources(REV)[B12].splitlines()
    assert len(r) == len(b) + 1, f"строк {len(b)} → {len(r)}"
    idx = [i for i in range(len(r)) if (r[:i] == b[:i] and r[i + 1:] == b[i:])]
    assert idx, "различие — не одна вставленная строка"
    i = idx[0]
    assert r[i] == "@pytest.mark.slow", f"вставлено: {r[i]!r}"
    assert r[i + 1].startswith("def " + B12_FUNC + "("), f"после вставки: {r[i + 1]!r}"
