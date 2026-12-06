# Тест-отчёт Q31

## Сводка
- Инвариантов в спеке: 5 (INV-1…INV-5, specs/Q31.md)
- Покрыто тестами: 5 (10 тестовых функций, `tests/test_Q31.py`)
- Прошло / упало: 10 / 0
- Вердикт тестера: ALL_PASS
- Проверено также: `tests/test_Q17.py -m "not slow"` — 13 passed, 2 deselected (rc 0).
- Отклонение от брифа: детектор INV-2 запущен с `-vv` в дополнение к `--tb=short`. Без `-vv` pytest обрезал repr списка в сообщении `assert not changed, changed`, и подстрока «П3.» терялась (первый прогон: `FAILED`, но «П3.» в выводе нет). С `-vv` путь П3 печатается целиком. Сам тест test_Q17 не менялся.

## По инвариантам

### INV-1: Константа Q17_INV7_REV в ревизии Q31 и границы без REV/HEAD
- Тест: `tests/test_Q31.py::test_inv_1_a_module_constant_is_last_q17_commit`, `tests/test_Q31.py::test_inv_1_b_boundary_functions_do_not_read_rev_or_head`, `tests/test_Q31.py::test_inv_1_c_pytest_boundaries_green_without_env`
- Статус: PASS
- Код теста (фрагмент, относящийся к тесту; полный файл — в разделе «Полный файл» ниже):
```python
def test_inv_1_a_module_constant_is_last_q17_commit():
    tree = _tree(Q31_REV)
    asg = _module_assigns(tree, "Q17_INV7_REV")
    assert len(asg) == 1, f"присваиваний Q17_INV7_REV на Q31_REV: {len(asg)}"
    src = ast.unparse(asg[0].value)
    assert "Q17_COMMITS[-1]" in src, src
    assert "os.environ" in src and "Q17_INV7_REV" in src, src

def test_inv_1_b_boundary_functions_do_not_read_rev_or_head():
    tree = _tree(Q31_REV)
    for name in BOUNDARY_FNS:
        fn = _fn(tree, name)
        names = {n.id for n in ast.walk(fn) if isinstance(n, ast.Name)}
        strs = [n.value for n in ast.walk(fn) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
        assert "REV" not in names, f"{name}: читает REV"
        bad = [s for s in strs if "HEAD" in s]
        assert not bad, f"{name}: строки с HEAD: {bad}"
        assert "Q17_INV7_REV" in names, f"{name}: нет Q17_INV7_REV"

def test_inv_1_c_pytest_boundaries_green_without_env():
    r = _run_q17("inv_7_boundaries or r2_inv_6")
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-1000:]
    assert " passed" in r.stdout and "failed" not in r.stdout, r.stdout[-1500:]


# ---------------------------------------------------------------- INV-2

```
- Лог (строки прогона `-v`):
```
tests/test_Q31.py::test_inv_1_a_module_constant_is_last_q17_commit PASSED [ 10%]
tests/test_Q31.py::test_inv_1_b_boundary_functions_do_not_read_rev_or_head PASSED [ 20%]
tests/test_Q31.py::test_inv_1_c_pytest_boundaries_green_without_env PASSED [ 30%]
```

### INV-2: Детектор: на DET (fda65fa, последний «Q24:» с ядром) INV-7 красный и называет П3.; без env зелёный
- Тест: `tests/test_Q31.py::test_inv_2_detector_flags_core_change_from_q24`, `tests/test_Q31.py::test_inv_2_control_same_run_green_without_env`
- Статус: PASS
- Код теста (фрагмент, относящийся к тесту; полный файл — в разделе «Полный файл» ниже):
```python
def test_inv_2_detector_flags_core_change_from_q24():
    det = _det_commit()
    r = _run_q17("inv_7_boundaries", {"Q17_INV7_REV": det})
    assert r.returncode != 0, f"DET={det}: тест зелёный, детектор не сработал\n" + r.stdout[-2000:]
    assert "FAILED tests/test_Q17.py::test_inv_7_boundaries" in r.stdout, r.stdout[-3000:]
    assert "П3." in r.stdout, r.stdout[-3000:]

def test_inv_2_control_same_run_green_without_env():
    r = _run_q17("inv_7_boundaries")
    assert r.returncode == 0, r.stdout[-3000:]


# ---------------------------------------------------------------- INV-3

```
- Лог (строки прогона `-v`):
```
tests/test_Q31.py::test_inv_2_detector_flags_core_change_from_q24 PASSED [ 40%]
tests/test_Q31.py::test_inv_2_control_same_run_green_without_env PASSED  [ 50%]
```
- Лог детектора (подпроцесс `pytest tests/test_Q17.py -q -vv --tb=short -k inv_7_boundaries`, env `Q17_INV7_REV=fda65fa4fa66f74f35c758011c384f6be7543280`), фрагмент с сообщением assert:
```
tests/test_Q17.py::test_inv_7_boundaries FAILED                          [100%]
tests/test_Q17.py:226: in test_inv_7_boundaries
E   AssertionError: ['PLAN.md', 'README.md', '1. Дизайн и анализ экспериментов/07. Опасность малой мощности. Ошибки S и M типов/lecture.ipynb', '1. Дизайн и анализ экспериментов/П3. Тестирование в оффлайн/practice.ipynb', '1. Дизайн и анализ экспериментов/П4. Последовательное тестирование/practice.ipynb']
E   assert not ['PLAN.md', 'README.md', '1. Дизайн и анализ экспериментов/07. Опасность малой мощности. Ошибки S и M типов/lecture.ipynb', '1. Дизайн и анализ экспериментов/П3. Тестирование в оффлайн/practice.ipynb', '1. Дизайн и анализ экспериментов/П4. Последовательное тестирование/practice.ipynb']
FAILED tests/test_Q17.py::test_inv_7_boundaries - AssertionError: ['PLAN.md',...
```

### INV-3: Пути frozen/ядра, порог 8, ALLOWED/ALLOWED_RE не ослаблены
- Тест: `tests/test_Q31.py::test_inv_3_frozen_and_core_paths_and_threshold_kept`, `tests/test_Q31.py::test_inv_3_allowed_lists_identical_to_base`
- Статус: PASS
- Код теста (фрагмент, относящийся к тесту; полный файл — в разделе «Полный файл» ниже):
```python
def test_inv_3_frozen_and_core_paths_and_threshold_kept():
    fn = _fn(_tree(Q31_REV), "test_inv_7_boundaries")
    strs = [n.value for n in ast.walk(fn) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
    names = {n.id for n in ast.walk(fn) if isinstance(n, ast.Name)}
    assert "tests/hours_canon.py" in strs, "нет tests/hours_canon.py"
    assert "PLAN.md" in strs, "нет PLAN.md (frozen)"
    assert "README.md" in strs, "нет README.md (frozen)"
    assert any("02. Введение" in s for s in strs), "нет README 02 в frozen"
    assert "README06" in names, "нет README06 в frozen"
    assert any(r"(03\.|07\.|12\.|15\.|П[1-4]\.)" in s for s in strs), "нет регэкспа ядра"
    assert any(isinstance(n, ast.Constant) and type(n.value) is int and n.value == 8
               for n in ast.walk(fn)), "нет порога 8"
    assert "B31" not in " ".join(strs) and "b8c3f1b" not in " ".join(strs), "блок B31 не удалён"
    assert "ALLOWED_RE" in names and "ALLOWED" in names, "нет проверки ALLOWED/ALLOWED_RE"
    assert "bad" in names, "нет проверки списка файлов коммитов"

def test_inv_3_allowed_lists_identical_to_base():
    t_rev, t_base = _tree(Q31_REV), _tree(Q31_BASE)
    for name in ("ALLOWED", "ALLOWED_RE"):
        a = _module_assigns(t_rev, name)
        b = _module_assigns(t_base, name)
        assert len(a) == 1 and len(b) == 1, (name, len(a), len(b))
        assert ast.dump(a[0].value) == ast.dump(b[0].value), f"{name} изменён относительно Q31_BASE"


# ---------------------------------------------------------------- INV-4

```
- Лог (строки прогона `-v`):
```
tests/test_Q31.py::test_inv_3_frozen_and_core_paths_and_threshold_kept PASSED [ 60%]
tests/test_Q31.py::test_inv_3_allowed_lists_identical_to_base PASSED     [ 70%]
```

### INV-4: Границы Q31: файлы коммитов в белом списке; прочие функции и модульный уровень не тронуты
- Тест: `tests/test_Q31.py::test_inv_4_q31_commits_touch_only_whitelist`, `tests/test_Q31.py::test_inv_4_other_functions_and_module_level_unchanged`
- Статус: PASS
- Код теста (фрагмент, относящийся к тесту; полный файл — в разделе «Полный файл» ниже):
```python
def test_inv_4_q31_commits_touch_only_whitelist():
    files = set()
    for sha in Q31_COMMITS:
        files |= _files_of(sha)
    bad = sorted(f for f in files if f not in WHITELIST and not any(r.match(f) for r in WHITELIST_RE))
    assert not bad, bad

def test_inv_4_other_functions_and_module_level_unchanged():
    t_rev, t_base = _tree(Q31_REV), _tree(Q31_BASE)

    def fns(t):
        return {n.name: ast.dump(n) for n in t.body if isinstance(n, ast.FunctionDef)}

    f_rev, f_base = fns(t_rev), fns(t_base)
    assert set(f_rev) == set(f_base), (sorted(set(f_rev) ^ set(f_base)))
    changed = sorted(k for k in f_rev if f_rev[k] != f_base[k])
    assert changed == sorted(BOUNDARY_FNS), changed

    def rest(t):
        out = []
        for i, n in enumerate(t.body):
            if isinstance(n, ast.FunctionDef):
                continue
            if i == 0 and isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant):
                continue  # docstring модуля
            if isinstance(n, ast.Assign) and any(isinstance(x, ast.Name) and x.id == "Q17_INV7_REV"
                                                 for x in n.targets):
                continue  # новая константа
            out.append(ast.dump(n))
        return out

    assert rest(t_rev) == rest(t_base), "вне функций и новой константы/docstring есть правки"
    assert len(_module_assigns(t_rev, "Q17_INV7_REV")) == 1


# ---------------------------------------------------------------- INV-5

```
- Лог (строки прогона `-v`):
```
tests/test_Q31.py::test_inv_4_q31_commits_touch_only_whitelist PASSED    [ 80%]
tests/test_Q31.py::test_inv_4_other_functions_and_module_level_unchanged PASSED [ 90%]
```

### INV-5: Строка в tests/README.md (История правок) с Q31, test_Q17, Q17_INV7_REV
- Тест: `tests/test_Q31.py::test_inv_5_readme_history_line`
- Статус: PASS
- Код теста (фрагмент, относящийся к тесту; полный файл — в разделе «Полный файл» ниже):
```python
def test_inv_5_readme_history_line():
    lines = (ROOT / README_T).read_text(encoding="utf-8").splitlines()
    hits = [ln for ln in lines if all(s in ln for s in ("Q31", "test_Q17", "Q17_INV7_REV"))]
    assert hits, "в tests/README.md нет строки с Q31, test_Q17, Q17_INV7_REV"
    assert any("История правок" in ln for ln in hits), hits

```
- Лог (строки прогона `-v`):
```
tests/test_Q31.py::test_inv_5_readme_history_line PASSED                 [100%]
```

## Непокрытые инварианты
Нет. Все инварианты INV-1…INV-5 спеки покрыты машинными проверками. Замечание: INV-2 зависит от истории git (DET = `fda65fa`, последний «Q24:» с ядром П3); при переписывании истории фикстура пересчитывается по теме коммита, но не по хешу.

## Полный файл теста
```python
"""Тесты Q31 (тестер): границы INV-7/R2-INV-6 в tests/test_Q17.py проверяются на последнем коммите «Q17:».
INV-1…INV-5 из specs/Q31.md.

- Q31_REV = последний коммит «Q31:», меняющий tests/test_Q17.py; Q31_BASE = родитель первого коммита «Q31:».
- Коммиты Q17 — тема начинается с «Q17:» (как в test_Q17, фильтр по %s, не --grep).
- Модуль tests/test_Q17.py НЕ импортируется: его код разбирается через ast из git show, его pytest запускается
  подпроцессом с stdin=DEVNULL и -p no:cacheprovider (правило «модули тестов друг друга не импортируют»).
- INV-2 (детектор): DET = последний коммит «Q24:», меняющий ядро (03/07/12/15/П1–П4, *.ipynb). На DET
  test_Q17::test_inv_7_boundaries обязан упасть и назвать файл ядра (П3.); без env тот же запуск зелёный.
"""
import ast
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QPATH = "tests/test_Q17.py"
README_T = "tests/README.md"
C1 = "1. Дизайн и анализ экспериментов"
CORE = re.compile(rf"^{re.escape(C1)}/(03\.|07\.|12\.|15\.|П[1-4]\.)")
WHITELIST = {"tests/test_Q17.py", "tests/test_Q31.py", "tests/README.md", "specs/Q31.md",
             "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md"}
WHITELIST_RE = [re.compile(r"^reports/.*Q31.*$")]
BOUNDARY_FNS = ("test_inv_7_boundaries", "test_r2_inv_6_boundaries")


def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", check=True).stdout


def _log():
    rows = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H\t%s").splitlines()]
    return rows


def _commits(prefix):
    return [h for h, s in _log() if s.startswith(prefix)]


def _files_of(sha):
    return set(_git("show", "--name-only", "--format=", sha).splitlines())


Q31_COMMITS = _commits("Q31:")
assert Q31_COMMITS, "нет коммитов с темой «Q31:»"
Q31_REV = [h for h in Q31_COMMITS if QPATH in _files_of(h)][-1]
Q31_BASE = f"{Q31_COMMITS[0]}^"
Q17_COMMITS = _commits("Q17:")
assert Q17_COMMITS, "нет коммитов с темой «Q17:»"


def _det_commit():
    """DET: последний коммит «Q24:», меняющий файл ядра (*.ipynb из 03/07/12/15/П1–П4)."""
    hits = [h for h, s in _log() if s.startswith("Q24:")
            and any(CORE.match(f) and f.endswith(".ipynb") for f in _files_of(h))]
    assert hits, "нет коммита «Q24:», меняющего ядро"
    return hits[-1]


def _tree(rev):
    return ast.parse(_git("show", f"{rev}:{QPATH}"))


def _fn(tree, name):
    fns = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name]
    assert len(fns) == 1, f"{name}: найдено {len(fns)}"
    return fns[0]


def _module_assigns(tree, name):
    return [n for n in tree.body if isinstance(n, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)]


def _run_q17(k_expr, env_extra=None):
    """Подпроцесс pytest по tests/test_Q17.py; переменные ревизии из окружения убраны, если не заданы явно.
    --tb=short; -vv нужен, чтобы pytest не обрезал repr списка в сообщении assert (без него «П3.» теряется
    в середине обрезки: `assert not changed, changed` печатает список с многоточием)."""
    env = {k: v for k, v in os.environ.items() if k not in ("Q17_INV7_REV", "Q17_REV")}
    if env_extra:
        env.update(env_extra)
    return subprocess.run(
        [sys.executable, "-m", "pytest", QPATH, "-q", "-vv", "-p", "no:cacheprovider", "--tb=short", "-k", k_expr],
        cwd=ROOT, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8",
        timeout=900)


# ---------------------------------------------------------------- INV-1
def test_inv_1_a_module_constant_is_last_q17_commit():
    tree = _tree(Q31_REV)
    asg = _module_assigns(tree, "Q17_INV7_REV")
    assert len(asg) == 1, f"присваиваний Q17_INV7_REV на Q31_REV: {len(asg)}"
    src = ast.unparse(asg[0].value)
    assert "Q17_COMMITS[-1]" in src, src
    assert "os.environ" in src and "Q17_INV7_REV" in src, src


def test_inv_1_b_boundary_functions_do_not_read_rev_or_head():
    tree = _tree(Q31_REV)
    for name in BOUNDARY_FNS:
        fn = _fn(tree, name)
        names = {n.id for n in ast.walk(fn) if isinstance(n, ast.Name)}
        strs = [n.value for n in ast.walk(fn) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
        assert "REV" not in names, f"{name}: читает REV"
        bad = [s for s in strs if "HEAD" in s]
        assert not bad, f"{name}: строки с HEAD: {bad}"
        assert "Q17_INV7_REV" in names, f"{name}: нет Q17_INV7_REV"


def test_inv_1_c_pytest_boundaries_green_without_env():
    r = _run_q17("inv_7_boundaries or r2_inv_6")
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-1000:]
    assert " passed" in r.stdout and "failed" not in r.stdout, r.stdout[-1500:]


# ---------------------------------------------------------------- INV-2
def test_inv_2_detector_flags_core_change_from_q24():
    det = _det_commit()
    r = _run_q17("inv_7_boundaries", {"Q17_INV7_REV": det})
    assert r.returncode != 0, f"DET={det}: тест зелёный, детектор не сработал\n" + r.stdout[-2000:]
    assert "FAILED tests/test_Q17.py::test_inv_7_boundaries" in r.stdout, r.stdout[-3000:]
    assert "П3." in r.stdout, r.stdout[-3000:]


def test_inv_2_control_same_run_green_without_env():
    r = _run_q17("inv_7_boundaries")
    assert r.returncode == 0, r.stdout[-3000:]


# ---------------------------------------------------------------- INV-3
def test_inv_3_frozen_and_core_paths_and_threshold_kept():
    fn = _fn(_tree(Q31_REV), "test_inv_7_boundaries")
    strs = [n.value for n in ast.walk(fn) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
    names = {n.id for n in ast.walk(fn) if isinstance(n, ast.Name)}
    assert "tests/hours_canon.py" in strs, "нет tests/hours_canon.py"
    assert "PLAN.md" in strs, "нет PLAN.md (frozen)"
    assert "README.md" in strs, "нет README.md (frozen)"
    assert any("02. Введение" in s for s in strs), "нет README 02 в frozen"
    assert "README06" in names, "нет README06 в frozen"
    assert any(r"(03\.|07\.|12\.|15\.|П[1-4]\.)" in s for s in strs), "нет регэкспа ядра"
    assert any(isinstance(n, ast.Constant) and type(n.value) is int and n.value == 8
               for n in ast.walk(fn)), "нет порога 8"
    assert "B31" not in " ".join(strs) and "b8c3f1b" not in " ".join(strs), "блок B31 не удалён"
    assert "ALLOWED_RE" in names and "ALLOWED" in names, "нет проверки ALLOWED/ALLOWED_RE"
    assert "bad" in names, "нет проверки списка файлов коммитов"


def test_inv_3_allowed_lists_identical_to_base():
    t_rev, t_base = _tree(Q31_REV), _tree(Q31_BASE)
    for name in ("ALLOWED", "ALLOWED_RE"):
        a = _module_assigns(t_rev, name)
        b = _module_assigns(t_base, name)
        assert len(a) == 1 and len(b) == 1, (name, len(a), len(b))
        assert ast.dump(a[0].value) == ast.dump(b[0].value), f"{name} изменён относительно Q31_BASE"


# ---------------------------------------------------------------- INV-4
def test_inv_4_q31_commits_touch_only_whitelist():
    files = set()
    for sha in Q31_COMMITS:
        files |= _files_of(sha)
    bad = sorted(f for f in files if f not in WHITELIST and not any(r.match(f) for r in WHITELIST_RE))
    assert not bad, bad


def test_inv_4_other_functions_and_module_level_unchanged():
    t_rev, t_base = _tree(Q31_REV), _tree(Q31_BASE)

    def fns(t):
        return {n.name: ast.dump(n) for n in t.body if isinstance(n, ast.FunctionDef)}

    f_rev, f_base = fns(t_rev), fns(t_base)
    assert set(f_rev) == set(f_base), (sorted(set(f_rev) ^ set(f_base)))
    changed = sorted(k for k in f_rev if f_rev[k] != f_base[k])
    assert changed == sorted(BOUNDARY_FNS), changed

    def rest(t):
        out = []
        for i, n in enumerate(t.body):
            if isinstance(n, ast.FunctionDef):
                continue
            if i == 0 and isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant):
                continue  # docstring модуля
            if isinstance(n, ast.Assign) and any(isinstance(x, ast.Name) and x.id == "Q17_INV7_REV"
                                                 for x in n.targets):
                continue  # новая константа
            out.append(ast.dump(n))
        return out

    assert rest(t_rev) == rest(t_base), "вне функций и новой константы/docstring есть правки"
    assert len(_module_assigns(t_rev, "Q17_INV7_REV")) == 1


# ---------------------------------------------------------------- INV-5
def test_inv_5_readme_history_line():
    lines = (ROOT / README_T).read_text(encoding="utf-8").splitlines()
    hits = [ln for ln in lines if all(s in ln for s in ("Q31", "test_Q17", "Q17_INV7_REV"))]
    assert hits, "в tests/README.md нет строки с Q31, test_Q17, Q17_INV7_REV"
    assert any("История правок" in ln for ln in hits), hits
```

## Полный лог прогона
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 10 items

tests/test_Q31.py::test_inv_1_a_module_constant_is_last_q17_commit PASSED [ 10%]
tests/test_Q31.py::test_inv_1_b_boundary_functions_do_not_read_rev_or_head PASSED [ 20%]
tests/test_Q31.py::test_inv_1_c_pytest_boundaries_green_without_env PASSED [ 30%]
tests/test_Q31.py::test_inv_2_detector_flags_core_change_from_q24 PASSED [ 40%]
tests/test_Q31.py::test_inv_2_control_same_run_green_without_env PASSED  [ 50%]
tests/test_Q31.py::test_inv_3_frozen_and_core_paths_and_threshold_kept PASSED [ 60%]
tests/test_Q31.py::test_inv_3_allowed_lists_identical_to_base PASSED     [ 70%]
tests/test_Q31.py::test_inv_4_q31_commits_touch_only_whitelist PASSED    [ 80%]
tests/test_Q31.py::test_inv_4_other_functions_and_module_level_unchanged PASSED [ 90%]
tests/test_Q31.py::test_inv_5_readme_history_line PASSED                 [100%]

============================== 10 passed in 2.25s ==============================
```
