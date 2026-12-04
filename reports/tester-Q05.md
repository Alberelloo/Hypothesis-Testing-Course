> Отчёт перенесён форманом из текстового ответа тестера (тестеру запрещено писать файлы отчётов). Последний круг сверху, предыдущие ниже `---`.

# Тест-отчёт Q05

## Сводка
- Инвариантов в спеке: 6 (INV-1…INV-6)
- Покрыто тестами: 6 из 6, всего 12 тестов в `tests/test_Q05.py` (9 быстрых, 3 slow)
- Прошло / упало по тестам: 12 / 0
- По инвариантам: INV-1, INV-3, INV-4, INV-5, INV-6 — PASS. INV-2 — **не выполнен, эскалация**: установка из файла и freeze прошли, но критерий исхода A «`2 passed`» не выполнен; задокументированная краснота B06c подтверждена.
- Вердикт тестера: SOME_FAIL (только INV-2, и это ожидаемо для исхода B; спека требует именно такой статус)

## По инвариантам

Код тестов лежит в `/root/Hypothesis-Testing-Course/tests/test_Q05.py` под указанными именами, поэтому здесь он не продублирован. Полные логи — в `scratchpad/q05t/` (пути ниже).

### INV-1: файл версий — точные пины `==`
- Тесты: `tests/test_Q05.py::test_inv_1_requirements_are_exact_pins` — PASS; `tests/test_Q05.py::test_inv_1_detector_ge_and_editable_fail_in_memory` — PASS
- Проверка: каждая значимая строка матчит `^[A-Za-z0-9][A-Za-z0-9._-]*==[0-9][^\s=;#]*$`; имена уникальны по PEP 503; шапка содержит «Python 3.12» и «0028»; пинов 105.
- Детектор: в памяти `numpy==2.4.6` → `numpy>=2.4.6` и добавленная строка `-e .` — валидатор ловит оба (PASS).
- Лог: `scratchpad/q05t/fast.log`

### INV-2 (slow): venv из файла, freeze и B06c
- Тесты:
  - `tests/test_Q05.py::test_inv_2_install_from_file_gives_freeze_equal_to_file` — PASS
  - `tests/test_Q05.py::test_inv_2_b06c_pair_exit_b_documented_red` — PASS как проверка задокументированной красноты
- Что сделано: venv `python3.12` в `tmp_path/.venv-tests` (путь содержит `.venv-tests`), `pip install -r tests/requirements-tests.txt`, код 0, установка 73.5 с. `pip freeze --all` без строки `pip` даёт 105 пар, равных файлу (только в файле: []; только в freeze: []). `pip check`: «No broken requirements found».
- Пара B06c в этом venv: `pytest -m slow -q` по двум тестам, rc=1, `1 failed, 1 passed in 81.57s`. Красный только `test_inv_1_head_executes_without_errors_and_outputs_match_head`; `test_inv_1_second_run_is_deterministic` зелёный.
- Расхождения head-теста совпадают с ADR 0028, база: 5 ячеек, `расхождения с HEAD (5)`: `cell-008` (stdout: HEAD 0.050, прогон 0.049), `cell-009` [plain], `cell-039` [plain], `cell-077` [plain], `q06-p4-aa-mcse` [stdout]. Тест сверяет множество id с константой `EXPECTED_B06C_RED` и число 5.
- Статус по спеке: **не выполнен, эскалация**. Критерий исхода A («оба slow-теста зелёные, `2 passed`») не выполняется. Тест `test_B06c` не ослаблялся.
- Лог: `scratchpad/q05t/slow2.log` (строки 15–25 и 69–71)

### INV-3: README описывает создание venv из файла
- Тест: `tests/test_Q05.py::test_inv_3_readme_describes_venv_from_file` — PASS
- Детектор: `tests/test_Q05.py::test_inv_3_detector_old_readme_fails` — PASS (README из `df2b2aa^` падает: нет `pip install -r tests/requirements-tests.txt`, нет `3.12`, есть `pip install -q pytest`)
- Проверка: в разделе «## Окружение» есть `-m venv .venv-tests`, `pip install -r tests/requirements-tests.txt`, `3.12`; нет `pip install -q pytest`.
- Лог: `scratchpad/q05t/fast.log`

### INV-4: покрытие импортов и ограничения B10c
- Тесты:
  - `tests/test_Q05.py::test_inv_4_required_names_and_constraints` — PASS. Обязательные имена есть; `pymc` major 5, `arviz` major 0, `preliz==0.21.0`, `matplotlib` 3.10.9 < 3.11.
  - `tests/test_Q05.py::test_inv_4_corpus_imports_are_in_requirements` — PASS
  - `tests/test_Q05.py::test_inv_4_detector_removed_xxhash_fails` — PASS (без строки `xxhash==` в памяти `xxhash` попадает в missing)
- Корпус: `tests/*.py` (ast) и code-ячейки всех `*.ipynb` Курса I (ast, при ошибке разбора — регулярка). Сторонних модулей 21: arviz, ipykernel, ipywidgets, kagglehub, matplotlib, nbclient, nbformat, networkx, numpy, packaging, pandas, plotly, preliz, pymc, pytest, scipy, seaborn, sklearn→scikit-learn, statsmodels, tqdm, xxhash. Все есть в файле. Список исключений пуст, как в ADR 0028.
- Лог: `scratchpad/q05t/fast.log` (строка «сторонние модули корпуса (21)»)

### INV-5 (slow): ядро nbclient из проверяемого venv
- Тест: `tests/test_Q05.py::test_inv_5_nbclient_kernel_runs_in_checked_venv` — PASS (1.6 с)
- Проверка: синтетический ноутбук `import sys, numpy; print(sys.prefix); print(numpy.__version__)` исполнен через `tests/exec_helpers.execute_notebook` (backend Agg) интерпретатором venv. Вывод: `['<venv>/.venv-tests', '2.4.6']`. Путь первой строки совпадает с venv (`resolve`), версия numpy — из файла.
- Лог: `scratchpad/q05t/slow2.log` (строка «вывод ядра»)

### INV-6: границы коммитов
- Тесты:
  - `tests/test_Q05.py::test_inv_6_commit_boundaries` — PASS
  - `tests/test_Q05.py::test_inv_6_detector_boundary_check_flags_violations` — PASS (детектор, не требуется спекой)
- Проверка: коммиты «Q05:» = `df2b2aa`. Файлы: `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`, `docs/decisions/0028-q05-test-environment.md`, `reports/coder-Q05.md`, `tests/README.md`, `tests/requirements-tests.txt`. Все в белом списке, `*.ipynb` нет. ADR содержит `requirements-tests.txt` и «Исход B». В `docs/PROGRESS.md` есть строка `эскалация Q05:`.
- Лог: `scratchpad/q05t/fast.log`

## Детекторы
| Инвариант | Мутация | Результат |
|---|---|---|
| INV-1 | `numpy==X` → `numpy>=X`; добавлена строка `-e .` | ловится (PASS) |
| INV-3 | README из `df2b2aa^` | падает (PASS) |
| INV-4 | удалена строка `xxhash==…` | `xxhash` в missing (PASS) |
| INV-6 | `*.ipynb` и `site/build_site.py` | ловятся (PASS) |

## Непокрытые инварианты и ограничения
- **INV-2 по критерию исхода A не выполнен** (см. выше). Для исхода A нужны новый набор версий, полный регрессионный slow-набор и перепроверка тестов с захардкоженным `.venv-tests`. Этого в задаче нет, это решение заказчика (ADR 0028, «эскалация Q05»).
- Полный slow-набор (82 теста) и `pytest tests/ -q` не запускались. Регрессии в других slow-тестах при статус-кво numpy 2.4.6 тестер не проверял. Coder тоже не прогонял полный набор. Это непокрытая зона.
- Тест INV-4 (в) проверяет наличие распределения в файле, а не его импорт в текущем окружении. Модули, импортируемые только в необязательных ячейках, проверяются по файлу, без отдельного перечисления «отсутствующих в окружении».
- INV-6 проверяет коммиты, а не рабочее дерево. `tests/README.md` и `tests/test_Q05.py` сейчас не закоммичены, это ожидаемо.
- Строка в `tests/README.md` («Что уже есть») добавлена по указанию задачи, один insert, `git diff --stat`: 1 строка. Это единственное изменение файлов, кроме нового `tests/test_Q05.py`.
- `reports/tester-Q05.md` не записан: по правилам тестер возвращает отчёт текстом. Полные логи — в scratchpad.
- Временные venv (`scratchpad/q05t/base-*`) удалены. `.venv-tests` не менялся (105 пакетов, bin не трогался).

## Пути к логам
- Быстрые тесты (9 passed): `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q05t/fast.log`
- Slow-прогон, итоговый (3 passed, 163 с): `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q05t/slow2.log`
- Первый slow-прогон, устаревший: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/q05t/slow.log`. В нём моя проверка числа расхождений искала «расхождений», а B06c пишет «расхождения», поэтому тест упал. Regex исправлен, slow-набор перезапущен целиком.
- Тестовый файл: `/root/Hypothesis-Testing-Course/tests/test_Q05.py`

## Прочее
- Коммитов не было. `git status`: `M tests/README.md`, `?? tests/test_Q05.py`, `?? specs/Q05.md` (последний не мой, он из задачи Q05).
