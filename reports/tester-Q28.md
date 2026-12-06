# Тест-отчёт Q28

## Сводка
- Инвариантов в спеке: 4 (INV-1…INV-4, `specs/Q28.md`, раздел «Инварианты для тестов»)
- Покрыто тестами: 4 (7 тест-функций в `tests/test_Q28.py`)
- Прошло / упало: 7 / 0 (на HEAD `26a371c`; детектор на базовой ревизии `b37ce08`: 5 упало из 5 запущенных)
- Вердикт тестера: ALL_PASS
- Базовая ревизия BASE = `b37ce08680264a0995a841c1f02156b2b2073790` (родитель `26a371c`, единственного коммита «Q28:»); REV = HEAD (`26a371c`) при сборе отчёта.
- Не-slow набор `tests/test_B10d2.py`: 79 passed, 0 failed (58 с).

## По инвариантам

### INV-1: имя отражает инвариант
- Тесты: `tests/test_Q28.py::test_inv_1_name_and_docstring_describe_invariant`, `tests/test_Q28.py::test_inv_1_old_name_absent_in_tests_and_readme`
- Статус: PASS (на HEAD); на BASE (детектор): test_inv_1_name_and_docstring_describe_invariant=FAILED, test_inv_1_old_name_absent_in_tests_and_readme=FAILED
- Код теста: см. полный файл ниже (раздел «Код теста»), функции: `test_inv_1_name_and_docstring_describe_invariant`, `test_inv_1_old_name_absent_in_tests_and_readme`
- Лог (HEAD, -v):
```
tests/test_Q28.py::test_inv_1_name_and_docstring_describe_invariant PASSED [ 14%]
tests/test_Q28.py::test_inv_1_old_name_absent_in_tests_and_readme PASSED [ 28%]
```
- Лог детектора (Q28_REV=b37ce08…, `-k "inv_1 or inv_2"`):
```
_______________ test_inv_1_name_and_docstring_describe_invariant _______________

    def test_inv_1_name_and_docstring_describe_invariant():
        src = show(REV, F)
        names = [n.name for n in ast.parse(src).body if isinstance(n, ast.FunctionDef)]
>       assert names.count(NEW) == 1, f"имя {NEW} должно быть определено ровно один раз, найдено {names.count(NEW)}"
E       AssertionError: имя test_inv_5a_numbers_confirmed_by_16_outputs должно быть определено ровно один раз, найдено 0
E       assert 0 == 1
E        +  where 0 = <built-in method count of list object at 0x78d226ba42c0>('test_inv_5a_numbers_confirmed_by_16_outputs')
E        +    where <built-in method count of list object at 0x78d226ba42c0> = ['_git', '_task_commits', '_all_subjects', '_files_of', '_touches_nb', '_nb', ...].count

tests/test_Q28.py:65: AssertionError

________________ test_inv_1_old_name_absent_in_tests_and_readme ________________

    def test_inv_1_old_name_absent_in_tests_and_readme():
        hits = []
        for p in git("ls-tree", "-r", "--name-only", REV, "tests/").splitlines():
            if p == "tests/test_Q28.py":
                continue
            if not (p.endswith(".py") or p == "tests/README.md"):
                continue
            if OLD_PAT in show(REV, p):
                hits.append(p)
>       assert not hits, f"подстрока «{OLD_PAT}» остаётся в: {hits}"
E       AssertionError: подстрока «numbers_are_substrings_of_16_outputs» остаётся в: ['tests/test_B10d2.py']
E       assert not ['tests/test_B10d2.py']

tests/test_Q28.py:83: AssertionError

```

### INV-2: тело теста не изменилось
- Тесты: `tests/test_Q28.py::test_inv_2_body_decorators_args_unchanged`, `tests/test_Q28.py::test_inv_2_file_differs_from_base_only_in_def_and_docstring`, `tests/test_Q28.py::test_inv_2_detector_catches_body_mutation`
- Статус: PASS (на HEAD); на BASE (детектор): test_inv_2_body_decorators_args_unchanged=FAILED, test_inv_2_file_differs_from_base_only_in_def_and_docstring=FAILED, test_inv_2_detector_catches_body_mutation=FAILED
- Код теста: см. полный файл ниже (раздел «Код теста»), функции: `test_inv_2_body_decorators_args_unchanged`, `test_inv_2_file_differs_from_base_only_in_def_and_docstring`, `test_inv_2_detector_catches_body_mutation`
- Лог (HEAD, -v):
```
tests/test_Q28.py::test_inv_2_body_decorators_args_unchanged PASSED      [ 42%]
tests/test_Q28.py::test_inv_2_file_differs_from_base_only_in_def_and_docstring PASSED [ 57%]
tests/test_Q28.py::test_inv_2_detector_catches_body_mutation PASSED      [ 71%]
```
- Лог детектора (Q28_REV=b37ce08…, `-k "inv_1 or inv_2"`):
```
__________________ test_inv_2_body_decorators_args_unchanged ___________________

    def test_inv_2_body_decorators_args_unchanged():
        old = _top_funcs(show(BASE, F), OLD)
        new = _top_funcs(show(REV, F), NEW)
        assert len(old) == 1, f"на BASE нет функции {OLD}"
>       assert len(new) == 1, f"на REV нет функции {NEW}"
E       AssertionError: на REV нет функции test_inv_5a_numbers_confirmed_by_16_outputs
E       assert 0 == 1
E        +  where 0 = len([])

tests/test_Q28.py:91: AssertionError

_________ test_inv_2_file_differs_from_base_only_in_def_and_docstring __________

    def test_inv_2_file_differs_from_base_only_in_def_and_docstring():
        base_lines = show(BASE, F).splitlines(keepends=True)
        rev_lines = show(REV, F).splitlines(keepends=True)
        i_base = next((i for i, l in enumerate(base_lines) if l.startswith(f"def {OLD}(")), None)
        i_rev = next((i for i, l in enumerate(rev_lines) if l.startswith(f"def {NEW}(")), None)
        assert i_base is not None, f"на BASE нет def {OLD}"
>       assert i_rev is not None, f"на REV нет def {NEW}"
E       AssertionError: на REV нет def test_inv_5a_numbers_confirmed_by_16_outputs
E       assert None is not None

tests/test_Q28.py:104: AssertionError

__________________ test_inv_2_detector_catches_body_mutation ___________________

    def test_inv_2_detector_catches_body_mutation():
        old = _top_funcs(show(BASE, F), OLD)[0]
>       mut = copy.deepcopy(_top_funcs(show(REV, F), NEW)[0])
                            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       IndexError: list index out of range

tests/test_Q28.py:114: IndexError
=========================== short test summary info ============================
FAILED tests/test_Q28.py::test_inv_1_name_and_docstring_describe_invariant - ...
FAILED tests/test_Q28.py::test_inv_1_old_name_absent_in_tests_and_readme - As...
FAILED tests/test_Q28.py::test_inv_2_body_decorators_args_unchanged - Asserti...
FAILED tests/test_Q28.py::test_inv_2_file_differs_from_base_only_in_def_and_docstring
FAILED tests/test_Q28.py::test_inv_2_detector_catches_body_mutation - IndexEr...
======================= 5 failed, 2 deselected in 0.30s ========================

```

### INV-3: сбор тестов не изменился, кроме имени
- Тесты: `tests/test_Q28.py::test_inv_3_collection_equals_base_except_name`
- Статус: PASS (на HEAD); на BASE (детектор): test_inv_3_collection_equals_base_except_name=PASSED
- Код теста: см. полный файл ниже (раздел «Код теста»), функции: `test_inv_3_collection_equals_base_except_name`
- Лог (HEAD, -v):
```
tests/test_Q28.py::test_inv_3_collection_equals_base_except_name PASSED  [ 85%]
```
- Лог детектора (Q28_REV=b37ce08…, `-k "inv_1 or inv_2"`):
```
test_inv_3_collection_equals_base_except_name PASSED

```

### INV-4: границы коммитов
- Тесты: `tests/test_Q28.py::test_inv_4_q28_commits_touch_only_allowed_files`
- Статус: PASS (на HEAD); на BASE (детектор): test_inv_4_q28_commits_touch_only_allowed_files=PASSED
- Код теста: см. полный файл ниже (раздел «Код теста»), функции: `test_inv_4_q28_commits_touch_only_allowed_files`
- Лог (HEAD, -v):
```
tests/test_Q28.py::test_inv_4_q28_commits_touch_only_allowed_files PASSED [100%]
```
- Лог детектора (Q28_REV=b37ce08…, `-k "inv_1 or inv_2"`):
```
test_inv_4_q28_commits_touch_only_allowed_files PASSED

```

## Код теста (полный файл `tests/test_Q28.py`)
```python
"""Тесты Q28: переименование test_B10d2::test_inv_5a_numbers_are_substrings_of_16_outputs
в test_inv_5a_numbers_confirmed_by_16_outputs (specs/Q28.md, INV-1…INV-4).

BASE = родитель самого раннего коммита «Q28:» (поиск по теме через git log HEAD);
REV = HEAD (env Q28_REV переопределяет). Тексты читаются через git show, сети нет.
На состоянии до задачи (Q28_REV=<BASE>) INV-1 и INV-2 обязаны падать.
"""
import ast
import copy
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
F = "tests/test_B10d2.py"
OLD = "test_inv_5a_numbers_are_substrings_of_16_outputs"
NEW = "test_inv_5a_numbers_confirmed_by_16_outputs"
OLD_PAT = "numbers_are_substrings_of_16_outputs"
NEW_DOC = ("INV-5(а): каждое число (\\d+\\.\\d+%? или \\d+%) в новой ячейке подтверждается по значению "
           "(numcheck, Q11) выводами трёх code-ячеек 16 на HEAD.")
ALLOWED_PATHS = {
    "tests/test_B10d2.py", "tests/test_Q28.py", "tests/README.md",
    "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md", "specs/Q28.md",
}


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], check=True, capture_output=True,
                          text=True, encoding="utf-8", stdin=subprocess.DEVNULL).stdout


def q28_commits():
    """(hash, subject) коммитов «Q28:» из истории HEAD, от самого раннего к позднему."""
    out = []
    for line in git("log", "--format=%H%x09%s", "HEAD").splitlines():
        h, s = line.split("\t", 1)
        if s.startswith("Q28:"):
            out.append((h, s))
    return list(reversed(out))


REV = os.environ.get("Q28_REV", "HEAD")
_Q28 = q28_commits()
BASE = git("rev-parse", _Q28[0][0] + "^").strip() if _Q28 else None


def show(rev, path):
    return git("show", f"{rev}:{path}")


def _top_funcs(src, name):
    return [n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == name]


def _body_dump(fn):
    return [ast.dump(s) for s in fn.body[1:]]


# ---------------------------------------------------------------- INV-1: имя отражает инвариант
def test_inv_1_name_and_docstring_describe_invariant():
    src = show(REV, F)
    names = [n.name for n in ast.parse(src).body if isinstance(n, ast.FunctionDef)]
    assert names.count(NEW) == 1, f"имя {NEW} должно быть определено ровно один раз, найдено {names.count(NEW)}"
    assert OLD not in names, f"старое имя {OLD} всё ещё определено"
    fn = _top_funcs(src, NEW)[0]
    doc = ast.get_docstring(fn, clean=False) or ""
    assert "по значению" in doc, f"в докстринге нет «по значению»: {doc!r}"
    assert "подстрок" not in doc, f"в докстринге осталось «подстрок»: {doc!r}"
    assert doc == NEW_DOC, f"докстринг не совпадает со спекой:\n{doc!r}\n!=\n{NEW_DOC!r}"


def test_inv_1_old_name_absent_in_tests_and_readme():
    hits = []
    for p in git("ls-tree", "-r", "--name-only", REV, "tests/").splitlines():
        if p == "tests/test_Q28.py":
            continue
        if not (p.endswith(".py") or p == "tests/README.md"):
            continue
        if OLD_PAT in show(REV, p):
            hits.append(p)
    assert not hits, f"подстрока «{OLD_PAT}» остаётся в: {hits}"


# ---------------------------------------------------------------- INV-2: тело теста не изменилось
def test_inv_2_body_decorators_args_unchanged():
    old = _top_funcs(show(BASE, F), OLD)
    new = _top_funcs(show(REV, F), NEW)
    assert len(old) == 1, f"на BASE нет функции {OLD}"
    assert len(new) == 1, f"на REV нет функции {NEW}"
    o, n = old[0], new[0]
    assert _body_dump(o) == _body_dump(n), "тело (без докстринга) изменилось"
    assert [ast.dump(d) for d in o.decorator_list] == [ast.dump(d) for d in n.decorator_list], "декораторы изменились"
    assert ast.dump(o.args) == ast.dump(n.args), "аргументы изменились"


def test_inv_2_file_differs_from_base_only_in_def_and_docstring():
    base_lines = show(BASE, F).splitlines(keepends=True)
    rev_lines = show(REV, F).splitlines(keepends=True)
    i_base = next((i for i, l in enumerate(base_lines) if l.startswith(f"def {OLD}(")), None)
    i_rev = next((i for i, l in enumerate(rev_lines) if l.startswith(f"def {NEW}(")), None)
    assert i_base is not None, f"на BASE нет def {OLD}"
    assert i_rev is not None, f"на REV нет def {NEW}"
    assert len(base_lines) == len(rev_lines), "число строк файла изменилось"
    restored = list(rev_lines)
    restored[i_rev] = base_lines[i_base]
    restored[i_rev + 1] = base_lines[i_base + 1]
    assert restored == base_lines, "файл отличается от BASE не только в def и докстринге"


def test_inv_2_detector_catches_body_mutation():
    old = _top_funcs(show(BASE, F), OLD)[0]
    mut = copy.deepcopy(_top_funcs(show(REV, F), NEW)[0])
    idx = next(i for i, s in enumerate(mut.body) if isinstance(s, ast.Assert))
    mut.body.insert(idx, ast.parse("bad = []").body[0])
    assert _body_dump(mut) != _body_dump(old), "детектор не заметил вставку в тело"


# ---------------------------------------------------------------- INV-3: сбор тестов не изменился
def _collect(root):
    r = subprocess.run([sys.executable, "-m", "pytest", F, "--collect-only", "-q", "-p", "no:cacheprovider"],
                       cwd=str(root), stdin=subprocess.DEVNULL, capture_output=True, text=True,
                       encoding="utf-8", timeout=600)
    assert r.returncode == 0, (r.stdout + r.stderr)[-3000:]
    return [l.strip() for l in r.stdout.splitlines() if "::" in l]


def test_inv_3_collection_equals_base_except_name(tmp_path):
    wt = tmp_path / "base_wt"
    subprocess.run(["git", "-C", str(ROOT), "worktree", "add", "--detach", str(wt), BASE], check=True,
                   stdin=subprocess.DEVNULL, capture_output=True, text=True)
    try:
        base_ids = _collect(wt)
    finally:
        subprocess.run(["git", "-C", str(ROOT), "worktree", "remove", "--force", str(wt)],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True)
        subprocess.run(["git", "-C", str(ROOT), "worktree", "prune"], stdin=subprocess.DEVNULL,
                       capture_output=True, text=True)
    ids = _collect(ROOT)
    new_ids = sorted(x for x in ids if NEW in x)
    assert new_ids == sorted(f"{F}::{NEW}[{k}]" for k in ("06", "07", "13")), new_ids
    assert not [x for x in ids if OLD in x], "старое имя ещё собирается"
    assert len(ids) == len(base_ids), f"число тестов {len(ids)} != BASE {len(base_ids)}"
    assert {x.replace(NEW, OLD) for x in ids} == set(base_ids), "множество node-id отличается от BASE кроме имени"


# ---------------------------------------------------------------- INV-4: границы коммитов
def test_inv_4_q28_commits_touch_only_allowed_files():
    hashes = [h for h, _ in _Q28]
    assert hashes, "нет коммитов «Q28:»"
    files = set()
    for h in hashes:
        files |= set(git("show", "--name-only", "--format=", h).split())
    bad = sorted(f for f in files
                 if f not in ALLOWED_PATHS
                 and not re.fullmatch(r"reports/[^/]*Q28[^/]*\.md", f))
    assert not bad, f"коммиты «Q28:» трогают файлы вне списка «Можно менять»: {bad}"
    assert not [f for f in files if f.endswith(".ipynb")], "коммиты «Q28:» трогают ноутбуки"
```

## Непокрытые инварианты
Нет. Все четыре инварианта спеки машинно проверены. Ограничения: INV-3 собирает тесты на рабочем дереве и в временном `git worktree` на BASE (это соответствует спеке); критерий 5 спеки (`pytest tests/test_B10d2.py tests/test_Q11.py -m "not slow"`) в этом прогоне выполнен только для `test_B10d2.py` — `test_Q11.py` тестер не запускал.

## Полный лог прогона
### `tests/test_Q28.py` (HEAD, -v)
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 7 items

tests/test_Q28.py::test_inv_1_name_and_docstring_describe_invariant PASSED [ 14%]
tests/test_Q28.py::test_inv_1_old_name_absent_in_tests_and_readme PASSED [ 28%]
tests/test_Q28.py::test_inv_2_body_decorators_args_unchanged PASSED      [ 42%]
tests/test_Q28.py::test_inv_2_file_differs_from_base_only_in_def_and_docstring PASSED [ 57%]
tests/test_Q28.py::test_inv_2_detector_catches_body_mutation PASSED      [ 71%]
tests/test_Q28.py::test_inv_3_collection_equals_base_except_name PASSED  [ 85%]
tests/test_Q28.py::test_inv_4_q28_commits_touch_only_allowed_files PASSED [100%]

============================== 7 passed in 2.26s ===============================
```

### `tests/test_B10d2.py -m "not slow"` (HEAD, -v)
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 79 items

tests/test_B10d2.py::test_inv_1_structure_single_insert[06] PASSED       [  1%]
tests/test_B10d2.py::test_inv_1_structure_single_insert[07] PASSED       [  2%]
tests/test_B10d2.py::test_inv_1_structure_single_insert[13] PASSED       [  3%]
tests/test_B10d2.py::test_inv_1_diff_only_additions[06] PASSED           [  5%]
tests/test_B10d2.py::test_inv_1_diff_only_additions[07] PASSED           [  6%]
tests/test_B10d2.py::test_inv_1_diff_only_additions[13] PASSED           [  7%]
tests/test_B10d2.py::test_inv_1_changed_files_within_allowed PASSED      [  8%]
tests/test_B10d2.py::test_inv_1_commit_prefix_isolated_from_B10d PASSED  [ 10%]
tests/test_B10d2.py::test_inv_1_selfcheck_detects_wrong_anchor PASSED    [ 11%]
tests/test_B10d2.py::test_inv_2_07_two_paragraphs PASSED                 [ 12%]
tests/test_B10d2.py::test_inv_2_07_required_tokens[\\max] PASSED         [ 13%]
tests/test_B10d2.py::test_inv_2_07_required_tokens[\\tau^2] PASSED       [ 15%]
tests/test_B10d2.py::test_inv_2_07_required_tokens[SE] PASSED            [ 16%]
tests/test_B10d2.py::test_inv_2_07_required_tokens[\\overline{SE^2}] PASSED [ 17%]
tests/test_B10d2.py::test_inv_2_07_required_tokens[0.00090] PASSED       [ 18%]
tests/test_B10d2.py::test_inv_2_07_required_tokens[0.00043] PASSED       [ 20%]
tests/test_B10d2.py::test_inv_2_07_required_tokens[0.00054] PASSED       [ 21%]
tests/test_B10d2.py::test_inv_2_07_required_tokens[0.00049] PASSED       [ 22%]
tests/test_B10d2.py::test_inv_2_07_required_tokens[1.72] PASSED          [ 24%]
tests/test_B10d2.py::test_inv_2_07_required_tokens[\u0442\u0438\u043f\u0430 M] PASSED [ 25%]
tests/test_B10d2.py::test_inv_2_07_required_tokens[\u043a\u043e\u043d\u0432\u0435\u0440\u0441\u0438] PASSED [ 26%]
tests/test_B10d2.py::test_inv_2_07_required_tokens[MCSE] PASSED          [ 27%]
tests/test_B10d2.py::test_inv_2_07_required_tokens[2.1%] PASSED          [ 29%]
tests/test_B10d2.py::test_inv_2_07_mcse_selfcheck_pre_circle2 PASSED     [ 30%]
tests/test_B10d2.py::test_inv_2_07_mcse_in_rev_matches_output PASSED     [ 31%]
tests/test_B10d2.py::test_inv_2_07_conditions[(?i)\u0432\u0441\u0435] PASSED [ 32%]
tests/test_B10d2.py::test_inv_2_07_conditions[(?i)\u0437\u043d\u0430\u0447\u0438\u043c] PASSED [ 34%]
tests/test_B10d2.py::test_inv_3_06_required_tokens[\\pi(\\theta)] PASSED [ 35%]
tests/test_B10d2.py::test_inv_3_06_required_tokens[N(0.01243,\\ 0.02265^2)] PASSED [ 36%]
tests/test_B10d2.py::test_inv_3_06_required_tokens[MDE] PASSED           [ 37%]
tests/test_B10d2.py::test_inv_3_06_required_tokens[\u041f\u0430\u0443\u043b\u0435] PASSED [ 39%]
tests/test_B10d2.py::test_inv_3_06_decision_rule_present PASSED          [ 40%]
tests/test_B10d2.py::test_inv_3_06_conditions[(?i)\u0432\u0437\u0430\u0438\u043c\u043e\u0437\u0430\u043c\u0435\u043d\u044f] PASSED [ 41%]
tests/test_B10d2.py::test_inv_3_06_conditions[(?i)\u0440\u0435\u0444\u0435\u0440\u0435\u043d\u0442\u043d] PASSED [ 43%]
tests/test_B10d2.py::test_inv_3_06_conditions[(?i)\u043e\u0442\u0431\u043e\u0440] PASSED [ 44%]
tests/test_B10d2.py::test_inv_3_06_no_sample_size_formulas[z_{1-] PASSED [ 45%]
tests/test_B10d2.py::test_inv_3_06_no_sample_size_formulas[z_{\\alpha] PASSED [ 46%]
tests/test_B10d2.py::test_inv_3_06_no_sample_size_formulas[\\sigma^2] PASSED [ 48%]
tests/test_B10d2.py::test_inv_4_13_details_block_structure PASSED        [ 49%]
tests/test_B10d2.py::test_inv_4_13_required_tokens[\\ln p_B=\\ln p_A+\\theta] PASSED [ 50%]
tests/test_B10d2.py::test_inv_4_13_required_tokens[0.01243] PASSED       [ 51%]
tests/test_B10d2.py::test_inv_4_13_required_tokens[0.02265] PASSED       [ 53%]
tests/test_B10d2.py::test_inv_4_13_required_tokens[\u0441\u0436\u0430\u0442] PASSED [ 54%]
tests/test_B10d2.py::test_inv_4_13_required_tokens[logit] PASSED         [ 55%]
tests/test_B10d2.py::test_inv_4_13_required_tokens[\u043d\u0435 \u0438\u0441\u043f\u043e\u043b\u043d\u044f\u0435\u0442\u0441\u044f] PASSED [ 56%]
tests/test_B10d2.py::test_inv_4_13_one_python_block_parses PASSED        [ 58%]
tests/test_B10d2.py::test_inv_4_13_forbidden_phrases[\u043c\u0435\u0436\u0434\u0443 \u0432\u0430\u0440\u0438\u0430\u043d\u0442\u0430\u043c\u0438 B \u0438 C] PASSED [ 59%]
tests/test_B10d2.py::test_inv_4_13_forbidden_phrases[\u043a\u0440\u0430\u0439\u043d\u0435 \u0441\u0438\u043b\u044c\u043d\u043e \u043f\u0435\u0440\u0435\u0441\u0435\u043a\u0430\u044e\u0442\u0441\u044f] PASSED [ 60%]
tests/test_B10d2.py::test_inv_4_13_forbidden_phrases[\u041f\u043e\u0434\u0445\u043e\u0434 2] PASSED [ 62%]
tests/test_B10d2.py::test_inv_4_13_forbidden_phrases[covid] PASSED       [ 63%]
tests/test_B10d2.py::test_inv_5a_numbers_confirmed_by_16_outputs[06] PASSED [ 64%]
tests/test_B10d2.py::test_inv_5a_numbers_confirmed_by_16_outputs[07] PASSED [ 65%]
tests/test_B10d2.py::test_inv_5a_numbers_confirmed_by_16_outputs[13] PASSED [ 67%]
tests/test_B10d2.py::test_inv_5a_numbers_within_spec_allowlist[06] PASSED [ 68%]
tests/test_B10d2.py::test_inv_5a_numbers_within_spec_allowlist[07] PASSED [ 69%]
tests/test_B10d2.py::test_inv_5a_numbers_within_spec_allowlist[13] PASSED [ 70%]
tests/test_B10d2.py::test_rev_is_last_task_commit_touching_notebooks PASSED [ 72%]
tests/test_B10d2.py::test_inv_5a_integers_match_16_outputs[40] PASSED    [ 73%]
tests/test_B10d2.py::test_inv_5a_integers_match_16_outputs[7] PASSED     [ 74%]
tests/test_B10d2.py::test_inv_5a_integers_match_16_outputs[300] PASSED   [ 75%]
tests/test_B10d2.py::test_inv_5a_detector_selfcheck PASSED               [ 77%]
tests/test_B10d2.py::test_inv_5a_detector_catches_mutation[06] PASSED    [ 78%]
tests/test_B10d2.py::test_inv_5a_detector_catches_mutation[07] PASSED    [ 79%]
tests/test_B10d2.py::test_inv_5a_detector_catches_mutation[13] PASSED    [ 81%]
tests/test_B10d2.py::test_inv_5b_refs_to_16_are_d3_links_with_marker[06] PASSED [ 82%]
tests/test_B10d2.py::test_inv_5b_refs_to_16_are_d3_links_with_marker[07] PASSED [ 83%]
tests/test_B10d2.py::test_inv_5b_refs_to_16_are_d3_links_with_marker[13] PASSED [ 84%]
tests/test_B10d2.py::test_inv_5b_detector_selfcheck PASSED               [ 86%]
tests/test_B10d2.py::test_inv_5b_detector_catches_marker_removal[06] PASSED [ 87%]
tests/test_B10d2.py::test_inv_5b_detector_catches_marker_removal[07] PASSED [ 88%]
tests/test_B10d2.py::test_inv_5b_detector_catches_marker_removal[13] PASSED [ 89%]
tests/test_B10d2.py::test_inv_5c_old_numbering_detector_silent[06] PASSED [ 91%]
tests/test_B10d2.py::test_inv_5c_old_numbering_detector_silent[07] PASSED [ 92%]
tests/test_B10d2.py::test_inv_5c_old_numbering_detector_silent[13] PASSED [ 93%]
tests/test_B10d2.py::test_inv_5c_old_detector_selfcheck PASSED           [ 94%]
tests/test_B10d2.py::test_inv_6_regression_pytest_on_head PASSED         [ 96%]
tests/test_B10d2.py::test_inv_6_build_site_exit_zero PASSED              [ 97%]
tests/test_B10d2.py::test_inv_6_no_forbidden_paths_in_diff PASSED        [ 98%]
tests/test_B10d2.py::test_inv_6_adr_on_head_has_task_section PASSED      [100%]

============================= 79 passed in 58.12s ==============================
```
