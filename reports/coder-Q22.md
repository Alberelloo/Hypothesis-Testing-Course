# Отчёт кодера Q22

Спека: `specs/Q22.md`. Скиллы: lecture-authoring, stats-review.

## Что изменено
- П4 `practice.ipynb`, `cell-082` (`source`): после `deviations = deviation_table()` вставлены ровно строки из п. 1
  «Требуемого результата» (комментарий, `import inspect`, пустая строка, `dev_paths`, `dev_rate`, `print`); остальной
  `source` прежний.
- П4 `cell-082` (`outputs`): перед прежним `execute_result` добавлен один `stream` (stdout) из перевыполнения:
  `Внеплановый взгляд по тренду: доля 0.0254, MCSE 0.000157, путей 1,000,000`. `execute_result` и `execution_count` (53) не тронуты.
- П4 `cell-084`: «почти безвреден: 2.54% в нашем сценарии.» → «почти безвреден: в этом прогоне 2.54% (доля и её MCSE
  напечатаны в выводе ячейки с таблицей).» Доля из вывода 0.0254, так что 2.54 остаётся.
- `tests/test_Q05.py`: `LATER_EDITS = {"cell-087": "Q21", "cell-082": "Q22", "cell-084": "Q22"}`.
- `docs/PROGRESS.md`: запись Q22, пункт «2.54%» снят из «Ожидают решения», новая задача про `_later_cells` (ниже).
- `IMPROVEMENT-BACKLOG.md`: Q22 — статус code.
- Ноутбук записан через `json.dumps(nb, ensure_ascii=False, indent=1) + "\n"`; diff — только три места выше.

## Перевыполнение П4 (п. 2 плана)
Копия папки П4 (с правленым `source`) в scratch, исполнение целиком через `tests/exec_helpers.execute_notebook`
ядром `.venv-tests` (backend=None, без MPLBACKEND, cell_timeout=900, сетевой блок как в B06c, `< /dev/null`).
Сравнение `test_B06c._compare_runs` (stdout/stderr/text/plain, нормализация путей ipykernel):

```
elapsed 49.4
code cells 58 imgs (8, 8) errors []
MISMATCH cell-082 stdout '' | 'Внеплановый взгляд по тренду: доля 0.0254, MCSE 0.000157, путей 1,000,000\n'
other mismatches: 0
['stream', 'execute_result']
STREAM: 'Внеплановый взгляд по тренду: доля 0.0254, MCSE 0.000157, путей 1,000,000\n'
exec_result text/plain equal: True
exec_result html equal: True
                                                   Ложных срабатываний
План: 14 взглядов                                                0.025
Потеряны дни 3, 4, 9, границы пересчитаны                        0.025
Внеплановый взгляд по тренду, границы пересчитаны                0.025
Выход на день 21, последняя граница каждый день                  0.044
Выход на день 21, один взгляд                                    0.034
Близко к порогу: ещё неделя и обычный порог                      0.038
mSPRT: каждый день до дня 14                                     0.005
mSPRT: каждый день до дня 21                                     0.006
```
Расхождение одно — ожидаемый новый stdout `cell-082`; прочие 57 code-ячеек совпали, ошибок нет, картинок 8/8.
`execute_result` `cell-082` (text/plain и text/html) совпал с сохранённым.

## Проверки
- numcheck по `cell-084` (`("id","pct")`, источник `cell-082`): HEAD → `['2.54']`; рабочая копия → `[]`.
  Токены `cell-084`: `['2.5', '2.54', '3.4', '4.4', '3.8', '3']`.
- `python site/build_site.py` (`.venv-tests`) — rc 0.
- `pytest tests/test_Q05.py tests/test_B06c.py tests/test_B04.py tests/test_Q16.py tests/test_Q21.py -q -m "not slow"`
  (до коммита): 82 passed, 2 failed — `test_Q05::test_a_inv_3_…` (`cell-087: различаются ['source']`) и
  `test_Q21::test_inv_4_head_nb_boundary_no_violations`. Причина — не Q22 (см. ниже). Повторный прогон после коммита — в
  конце отчёта.

## Что не покрыто / найдено
- **Дефект механизма Q21 (не исправлен, вне спеки Q22):** `tests/test_Q05.py::_later_cells` проверяет
  `_is_ancestor(rev, found)` (rev — предок коммита задачи), а по докстрингу нужно `_is_ancestor(found, rev)`. Пока HEAD
  был равен коммиту Q21, всё было зелёным; после `3216aaf` (Q28) поверх `3dff9c1` (Q21) поздняя правка `cell-087` не
  применяется, и A-INV-3 красный. Записи Q22 по той же причине покраснеют после первого коммита поверх Q22. Нужна правка
  в одно слово (порядок аргументов) отдельным кругом/задачей; записано в `docs/PROGRESS.md`.
- `tests/test_Q22.py`, `tests/README.md` — работа тестера, не трогал (`tests/README.md` в рабочем дереве изменён
  параллельной сессией, в коммит Q22 не включён).
- Медленный B06c INV-1 отдельно не гонял: прогон копии выше — та же процедура, расхождение только ожидаемое.

## Прогон после коммита Q22
Тот же набор: 82 passed, 2 failed — те же два теста, нарушение одно: `cell-087: различаются ['source']`
(A_BASE=b8f88561f, REV=HEAD). `cell-082`/`cell-084` в нарушения не попали: запись `LATER_EDITS` Q22 применяется
(коммит Q22 = HEAD). Новых красных от Q22 нет.
