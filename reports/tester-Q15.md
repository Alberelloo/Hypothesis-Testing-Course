> Отчёт перенесён форманом из текстового ответа тестера (тестеру запрещено писать файлы отчётов). Последний круг сверху, предыдущие ниже `---`.

# Отчёт тестера Q15

## Сводка
- Инвариантов в спеке: 5 (INV-1…INV-5)
- Покрыто тестами: 5 (по одному тесту на инвариант, `tests/test_Q15.py`)
- Прошло / упало: 5 / 0
- Мутаций: 14, все 14 ловятся (во временной клоне, не в репо)
- Вердикт тестера: **ALL_PASS**
- Коммит: `b339435` (`Q15: тесты INV-1…5 …`), не запушен. В коммит вошли только `tests/test_Q15.py` и `tests/README.md` (строка в «Что уже есть»).
- Файл теста: `/root/Hypothesis-Testing-Course/tests/test_Q15.py`

Два отклонения от поручения:
1. Co-Authored-By в коммите: в поручении указан `Claude Opus 5.5`, но системная инструкция по атрибуции требует `Claude Haiku 5.5`, и это соответствует моей модели. Я использовал `Claude Haiku 5.5 <noreply@anthropic.com>`.
2. Отчёт не записан в файл `reports/tester-Q15.md`, а возвращён текстом, как и требовалось.

## Прогоны
- `.venv-tests/bin/pytest tests/test_Q15.py -q </dev/null` → `5 passed in 0.40s`, rc=0 (до коммита).
- `.venv-tests/bin/pytest tests/test_Q15.py -v </dev/null` после коммита → `5 passed in 0.78s`.
- Регрессия на README-зависимых тестах: `pytest tests/test_Q05.py tests/test_Q10.py tests/test_B01.py tests/test_B02.py tests/test_B15c.py tests/test_Q01.py tests/test_Q15.py -m "not slow" -q` → `619 passed, 2 skipped, 15 deselected in 41.50s`. Полный корпус `tests/ -q` не запускался.

## По инвариантам

### INV-1: единственный заголовок и его позиция
- Тест: `tests/test_Q15.py::test_inv_1_heading_is_single_and_between_table_and_section`
- Статус: PASS
- Проверяет: строка `### Известное поведение: ячейки с interact (Q15)` ровно одна (по `HEAD:tests/README.md`), заголовков с похожим текстом ровно один, строка `| 16 | \`None\`` и `## Сверка чисел` встречаются по одному разу, и `table < heading < section`.
- Лог:
```
tests/test_Q15.py::test_inv_1_heading_is_single_and_between_table_and_section PASSED [ 20%]
```
- Мутации:
  - дубль заголовка → FAIL: `должна встречаться ровно один раз, найдено 2`
  - заголовок перенесён перед таблицей → FAIL: `AssertionError: (174, 168, 210)`

### INV-2: контентные подстроки, пары занятие/индекс, несущее предложение
- Тест: `tests/test_Q15.py::test_inv_2_content_substrings_pairs_and_non_obvious_sentence`
- Статус: PASS
- Проверяет: все подстроки из спеки (`cell_timeout`, `total_timeout`, `NotebookTimeout`, `без исключения`, `0027-q10-test-isolation`, `7306ba9b0e17`, `gen046`, `gen012`, `Agg`); числа `02 05 16 34 7 22 46 44 12 47` отдельными токенами; таблица пар равна ожидаемому множеству (02/34, 05/7, 05/22, 05/46, 16/44, 16/12); фразы `nb.cells`, `с нуля`, `не диагностировались`; предложение с `не обязательно|не\s+.*зависш` рядом с `NotebookTimeout|назван`.
- Лог:
```
tests/test_Q15.py::test_inv_2_content_substrings_pairs_and_non_obvious_sentence PASSED [ 40%]
```
- Мутации:
  - убрано «а не обязательно зависшая» → FAIL: `нет предложения «названная ячейка не обязательно зависшая» рядом с NotebookTimeout/назван`
  - пропал `gen046` → FAIL: `в подразделе нет подстроки 'gen046'`
  - индекс 44 → 45 в таблице → FAIL: `в подразделе нет числа '44' (отдельным токеном)`

### INV-3: запреты и абзац «Исполнение ноутбуков»
- Тест: `tests/test_Q15.py::test_inv_3_forbidden_claims_absent_and_execution_paragraph_updated`
- Статус: PASS
- Проверяет: нет предложения `NotebookTimeout[^.]*называет[^.]*(зависш|interact)` без «не» в том же предложении; нет слов `pytest-timeout`, `предупрежд`, `детектир`; в абзаце «Исполнение ноутбуков» нет `следите по времени прогона` и есть `Известное поведение: ячейки с interact (Q15)`.
- Лог:
```
tests/test_Q15.py::test_inv_3_forbidden_claims_absent_and_execution_paragraph_updated PASSED [ 60%]
```
- Мутации:
  - добавлен `pytest-timeout` → FAIL: `в подразделе запрещённое слово 'pytest-timeout'`
  - «NotebookTimeout называет зависшую interact-ячейку» → FAIL: `NotebookTimeout называет зависшую ячейку: 'NotebookTimeout называет зависшую interact-ячейку.'`
  - возвращена фраза «следите по времени прогона» → FAIL: `старая фраза осталась: ...`

### INV-4: индексы и id ячеек на HEAD
- Тест: `tests/test_Q15.py::test_inv_4_corpus_cells_are_interact_code_cells_at_head`
- Статус: PASS
- Проверяет (ноутбуки `lecture.ipynb` занятий 02, 05, 16 через `git show HEAD:…` и json): ячейка `nb["cells"][idx]` существует, `cell_type == "code"`, в source есть `interact`; для 05/7 id `7306ba9b0e17`, для 16/44 `gen046`, для 16/12 `gen012`.
- Лог:
```
tests/test_Q15.py::test_inv_4_corpus_cells_are_interact_code_cells_at_head PASSED [ 80%]
```
- Мутации:
  - в 16/44 удалено `interact` → FAIL: `занятие 16, ячейка 44: в source нет interact`
  - id ячейки 16/12 изменён на `gen013` → FAIL: `занятие 16, ячейка 12: id 'gen013', ожидался 'gen012'`

### INV-5: границы коммитов и код не тронут
- Тест: `tests/test_Q15.py::test_inv_5_q15_commits_touch_only_whitelist_and_code_untouched`
- Статус: PASS
- Проверяет: коммиты `git log --reverse --format=%H --grep=^Q15:`, у каждого тема начинается с `Q15:`; `git diff-tree --no-renames --root` по каждому коммиту; union файлов ⊆ белый список; для `tests/*.py` единственный допустимый статус `A tests/test_Q15.py`; `git diff <первый Q15>^ HEAD -- tests/exec_helpers.py tests/conftest.py` пуст.
- Лог:
```
tests/test_Q15.py::test_inv_5_q15_commits_touch_only_whitelist_and_code_untouched PASSED [100%]
```
- Мутации:
  - коммит трогает `tests/exec_helpers.py` → FAIL: `пути вне белого списка: [('88a1bee', 'M', 'tests/exec_helpers.py')]`
  - коммит трогает `tests/test_B01.py` → FAIL: `пути вне белого списка: [('af0b076', 'M', 'tests/test_B01.py')]`
  - коммит трогает `docs/decisions/0027-…md` → FAIL: `пути вне белого списка: [('112e273', 'M', 'docs/decisions/0027-q10-test-isolation.md')]`
  - тема `Q99: …`, `Q15:` только в теле → FAIL: `тема коммита не начинается с «Q15:»: 'Q99: mutation'`

## Мутационная проверка: метод
- Временная клона репо (`git clone`) в scratchpad, мутации коммитятся в клоне, после каждой `git reset --hard 78ec6a4`. Репо не менялось. Скрипт `scratchpad/mut.py` удалён вместе с клоном.
- Суммарно 14 мутаций, все дали FAIL нужного теста, остальные тесты в каждом случае PASS (кроме случаев, где мутация по природе задевает и INV-5, например коммит трогает ноутбук вне белого списка).

## Попутно найденные дефекты тестов (исправлены до коммита)
- В первом варианте INV-1 проверка «похожих строк» считала и строку-ссылку в абзаце «Исполнение ноутбуков». Ограничено заголовками (`#`), по спеке.
- Первая мутация INV-4 была ошибочной: замена `interact` → `interact_off` оставляла подстроку `interact`. Заменено на `intxract`, после чего INV-4 падает корректно.

## Непокрытые инварианты и ограничения
- Всё кроме INV-4 проверяет текст README и git-историю; ничего не исполняется. INV-4 статический (json, не запуск ячеек), как и требует спека.
- Тесты читают `HEAD`, поэтому незакоммиченные правки README не проверяются.
- Тест INV-2 требует точного равенства таблицы пар (а не «содержит»), что строже формулировки спеки; при расширении таблицы тест упадёт и потребует обновления `TABLE_PAIRS`.
- Полный корпус `tests/ -q` не прогонялся (только README-зависимые тесты, см. выше).
- В репо есть чужие незакоммиченные изменения (`IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`, `specs/Q14.md`, `specs/Q16.md`, ноутбук 7. Финальный кейс, ADR 0014, `specs/Q05.md`). Они не трогались и не включались в коммит.

## Полный лог прогона (финальный, после коммита)
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
cachedir: .pytest_cache
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 5 items

tests/test_Q15.py::test_inv_1_heading_is_single_and_between_table_and_section PASSED [ 20%]
tests/test_Q15.py::test_inv_2_content_substrings_pairs_and_non_obvious_sentence PASSED [ 40%]
tests/test_Q15.py::test_inv_3_forbidden_claims_absent_and_execution_paragraph_updated PASSED [ 60%]
tests/test_Q15.py::test_inv_4_corpus_cells_are_interact_code_cells_at_head PASSED [ 80%]
tests/test_Q15.py::test_inv_5_q15_commits_touch_only_whitelist_and_code_untouched PASSED [100%]

============================== 5 passed in 0.78s ===============================
```

Код теста и полный текст мутаций не вставлены в отчёт: они в файлах `/root/Hypothesis-Testing-Course/tests/test_Q15.py` и в скрипте мутаций (удалён вместе с клоном, описан выше).
