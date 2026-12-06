> Отчёт перенесён форманом из текстового ответа тестера (тестеру запрещено писать файлы отчётов). Последний круг сверху, предыдущие ниже `---`.

# Тест-отчёт Q18 (тестер)

## Сводка
- Инвариантов в спеке: 4 (INV-1…INV-4, `specs/Q18.md`)
- Покрыто тестами: 4 из 4 (`tests/test_Q18.py`)
- Прошло / упало: 4 / 0 (`test_Q18.py`); быстрый набор `test_Q18.py` + `test_B17c.py -m "not slow"`: 49 / 0
- Мутаций: 9 (+ контроль), все 8 реальных мутаций пойманы
- Вердикт тестера: **ALL_PASS**
- Тесты не дописывались: ни одна мутация не прошла незамеченной, поэтому коммита с префиксом `Q18:` тестер не делал.
- Не запускались по указанию: slow-тест B17c INV-6, полный не-slow набор, `python site/build_site.py`.

Проверено по `git show --name-only e7fff81`: коммит меняет ровно `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`, `specs/Q18.md`, `tests/README.md`, `tests/test_B17c.py`, `tests/test_Q18.py`. Все файлы входят в белый список спеки.

## По инвариантам

### INV-1: `timeout=5400` в `subprocess.run` вызове INV-6 B17c; аргументы pytest и `pytest.mark.slow` на месте
- Тест: `tests/test_Q18.py::test_inv_1_timeout_5400_and_args_intact`
- Статус: PASS
- Код теста:
```python
def test_inv_1_timeout_5400_and_args_intact():
    fn = _func_node()
    calls = [n for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
             and n.func.attr == "run" and isinstance(n.func.value, ast.Name) and n.func.value.id == "subprocess"]
    assert len(calls) == 1
    kw = {k.arg: k.value for k in calls[0].keywords}
    assert isinstance(kw["timeout"], ast.Constant) and kw["timeout"].value == 5400
    consts = {n.value for n in ast.walk(calls[0].args[0]) if isinstance(n, ast.Constant)}
    for s in ("not slow", "--ignore=tests/test_B17c.py", "-p", "no:cacheprovider"):
        assert s in consts, s
    assert any("pytest.mark.slow" == ast.unparse(d) for d in fn.decorator_list)
```
(Хелпер `_func_node` и остальные хелперы — в `tests/test_Q18.py`.)
- Лог (прогон на HEAD `e7fff81`):
```
tests/test_Q18.py::test_inv_1_timeout_5400_and_args_intact PASSED        [ 25%]
```
- Мутации:
  - M1 `timeout=5400` → `1800`: **FAIL**, `assert (True and 1800 == 5400)`, `test_Q18.py:65`. Пойман.
  - M2 `5400` → `5399`: **FAIL**, `assert (True and 5399 == 5400)`. Пойман.
  - M4a `"not slow",` → `"slow",` в аргументах pytest: **FAIL**, `AssertionError: not slow`, `assert 'not slow' in {'--ignore=...', '-m', '-p', '-q', 'no:cacheprovider', 'pytest', ...}`. Пойман.
  - M4b удалён `"--ignore=tests/test_B17c.py", `: **FAIL**, `AssertionError: --ignore=tests/test_B17c.py`. Пойман.
  - M4c `"no:cacheprovider"` → `"no:cache"`: **FAIL**, `AssertionError: no:cacheprovider`. Пойман.

### INV-2: ровно одна строка `test_B17c.py` отличается от Q18_BASE, и это замена `1800` → `5400`
- Тест: `tests/test_Q18.py::test_inv_2_only_one_line_changed`
- Статус: PASS
- Код теста:
```python
def test_inv_2_only_one_line_changed():
    base = _show(_q18_base(), B17C).splitlines(keepends=True)
    rev = _show(REV, B17C).splitlines(keepends=True)
    assert len(base) == len(rev)
    diff = [i for i, (a, b) in enumerate(zip(base, rev)) if a != b]
    assert len(diff) == 1, diff
    i = diff[0]
    assert "timeout=1800" in base[i]
    assert base[i].replace("timeout=1800", "timeout=5400") == rev[i]
```
- Лог:
```
tests/test_Q18.py::test_inv_2_only_one_line_changed PASSED               [ 50%]
```
- Мутации:
  - M1 (`timeout=1800` в HEAD, файл совпадает с базой): **FAIL**, `Failed: нет коммита «Q18:», меняющего tests/test_B17c.py`. Пойман, но сообщение вводит в заблуждение: на самом деле Q18-коммит не меняет `test_B17c.py`. Тест ловит это корректно; текст сообщения можно уточнить отдельно, это не дефект покрытия.
  - M2 (`5399`): **FAIL**, `assert '        ...` (строка не равна ожидаемой `5400`). Пойман.
  - M3a правка docstring-строки 762 (`INV-6 (slow): полный` → `INV-6 (slow, правка): полный`): **FAIL**, `AssertionError: [761, 764]`. Пойман. Это правка «ещё одной строки», как и требовалось.
  - M3b правка assert-строки 765 (`[-2000:]` → `[-1999:]`): **FAIL**, `AssertionError: [764, 765]`. Пойман.
  - M4a (см. INV-1): **FAIL**, `assert 2 == 1`, `diff = [762, 764]`. Пойман.
  - M4b (см. INV-1): **FAIL**, `AssertionError: [763, 764]`. Пойман.
  - M4c (см. INV-1): **FAIL**, `AssertionError: [763, 764]`. Пойман.

### INV-3: файлы коммитов `Q18:` входят в белый список; ни один коммит не назван `B17c:`
- Тест: `tests/test_Q18.py::test_inv_3_commit_boundaries`
- Статус: PASS
- Код теста:
```python
def test_inv_3_commit_boundaries():
    commits = _q18_commits()
    assert commits
    files = set()
    for h, s in commits:
        assert not s.startswith("B17c:")
        files |= set(_git("show", "--name-only", "--format=", h).split())
    bad = [f for f in files if f not in ALLOWED and not fnmatch.fnmatch(f, ALLOWED_GLOB)]
    assert not bad, bad
```
- Лог:
```
tests/test_Q18.py::test_inv_3_commit_boundaries PASSED                   [ 75%]
```
- Мутации:
  - M5 добавлен `tests/hours_canon.py` в коммит `Q18:` (amend): **FAIL**, `AssertionError: ['tests/hours_canon.py']`, `test_Q18.py:91`. Пойман.
  - M1, M2, M3, M4, M6: INV-3 остаётся PASS, как и должно быть. Эти мутации не касаются файлов коммита.

### INV-4: `tests/README.md` содержит запись Q18 (история правок) и строку про `tests/test_Q18.py`
- Тест: `tests/test_Q18.py::test_inv_4_readme_entries`
- Статус: PASS
- Код теста:
```python
def test_inv_4_readme_entries():
    lines = (ROOT / "tests/README.md").read_text(encoding="utf-8").splitlines()
    assert any(all(k in l for k in ("История правок", "Q18", "5400", "test_B17c")) for l in lines)
    assert any("tests/test_Q18.py" in l for l in lines)
```
- Лог:
```
tests/test_Q18.py::test_inv_4_readme_entries PASSED                      [100%]
```
- Мутации:
  - M6a удалена строка «История правок: Q18»: **FAIL**, `tests/test_Q18.py:96 assert False`. Пойман.
  - M6b удалена строка с `tests/test_Q18.py`: **FAIL**, `tests/test_Q18.py:97 assert False`. Пойман.

## Непокрытые инварианты
Нет. Все четыре инварианта спеки проверяются машинно. Вне охвата тестера остаются критерии спеки, которые требуют другого прогона: slow-тест B17c INV-6 и полный не-slow набор (запрет заказчика), `python site/build_site.py`. Их проверяет форман.

## Полный лог прогона

Основной прогон (тот же, что по указанию задачи), выполнен в рабочем дереве на HEAD `e7fff81`:
```
$ .venv-tests/bin/pytest tests/test_Q18.py tests/test_B17c.py -m "not slow" -q -p no:cacheprovider < /dev/null
.................................................                        [100%]
49 passed, 4 deselected in 2.65s
exit=0
```

Подробный прогон `tests/test_Q18.py`:
```
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
collected 4 items

tests/test_Q18.py::test_inv_1_timeout_5400_and_args_intact PASSED        [ 25%]
tests/test_Q18.py::test_inv_2_only_one_line_changed PASSED               [ 50%]
tests/test_Q18.py::test_inv_3_commit_boundaries PASSED                   [ 75%]
tests/test_Q18.py::test_inv_4_readme_entries PASSED                      [100%]
============================== 4 passed in 0.11s ===============================
```

Сводка мутаций (временный клон `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/clone`, каждая мутация — amend коммита `e7fff81`, рабочее дерево не менялось). Логи по каждой мутации лежат в `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/logs/`.

| Мутация | Что сделано | Результат | Кто поймал |
|---|---|---|---|
| M0 | контроль без правок | 4/4 PASS | — |
| M1 | `timeout=5400` → `1800` | 2 FAIL | INV-1, INV-2 |
| M2 | `5400` → `5399` | 2 FAIL | INV-1, INV-2 |
| M3a | правка docstring-строки | 1 FAIL | INV-2 |
| M3b | правка assert-строки | 1 FAIL | INV-2 |
| M4a | `"not slow"` → `"slow"` | 2 FAIL | INV-1, INV-2 |
| M4b | удалён `--ignore=...` | 2 FAIL | INV-1, INV-2 |
| M4c | `no:cacheprovider` → `no:cache` | 2 FAIL | INV-1, INV-2 |
| M5 | лишний файл `tests/hours_canon.py` в коммите `Q18:` | 1 FAIL | INV-3 |
| M6a | удалена строка «История правок: Q18» | 1 FAIL | INV-4 |
| M6b | удалена строка `tests/test_Q18.py` | 1 FAIL | INV-4 |

Вывод: все мутации, которые задача требует, ловятся. Коммит с тестами не делался, рабочее дерево не менялось (`git status` чистый, HEAD `e7fff81`). Замечание по качеству (не блокер): в M1 сообщение INV-2 «нет коммита «Q18:», меняющего tests/test_B17c.py» вводит в заблуждение, но провал корректен.

Файлы: `/root/Hypothesis-Testing-Course/tests/test_Q18.py` (не менялся), `/root/Hypothesis-Testing-Course/specs/Q18.md` (спека).
