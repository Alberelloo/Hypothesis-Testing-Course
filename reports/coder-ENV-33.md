# Отчёт кодера — ENV-33: фильтр технического шума в выводах «Лектория»

Дата: 2026-12-12. Ветка `autonomous-merged`. Спеки `specs/ENV-33.md` нет — работа по заданию формана.
Коммиты задачи: `0a62fda` (тесты `tests/test_ENV33.py`, счётчик ENV-19 в `tests/test_ENV06.py`, отчёт)
и `56de591` (`env/build.py`, строки белого списка в `tests/test_ENV01.py`). Первый коммит реализации
`3833adf` был сброшен из ветки чужим `git reset HEAD~1` в общем рабочем дереве (объект жив, в ветке его нет);
`56de591` восстанавливает те же правки: расхождение с `3833adf` по пяти файлам задачи — только этот отчёт.
В коммитах нет чужих правок рабочего дерева. Тесты и сборка выше прогнаны на рабочем дереве, где параллельно
шли незакоммиченные правки ENV-31/ENV-32 (см. «Прочее»); на чистом дереве HEAD форману нужно перепрогнать
`course_checks`.

> Совпадение идентификаторов: `ENV-33` — также имя существующего инварианта «числа в markdown = выводы
> ячеек» (numcheck, `tests/test_Q11.py`, `tests/test_Q16.py`). Эта задача — про фильтр предупреждений,
> к numcheck отношения не имеет.

## Что сделано

Фильтр живёт на сборке бандла (`env/build.py`), notebooks, `env/js/**`, `site/build_site.py` не менялись.

- `NOISE_LINE` — закрытый кортеж шаблонов `_NoiseLine(rx, why, kind, task, source_line)`; `noise_line(line)`
  возвращает запись, с которой строка совпадает **целиком**, иначе `None`.
- `_clean_streams(outputs) -> (outputs, kinds)` — один проход по строкам `stream` (только `stream`): удаляются
  строки `PROGRESS_LINE` (tqdm, ENV-06, как прежде) и строки `NOISE_LINE`; строка исходника с отступом
  (`  from … import …`) удаляется только непосредственно за предупреждением из списка. `clean_outputs`
  сохранил сигнатуру (список → список) — ENV-01-B (`c["outputs"] == env.clean_outputs(...)`) и
  `test_ENV19_clean_outputs_synthetic` не менялись.
- В данных ячейки: `outputs_filtered: ["warnings"]` — только у content-ячейки, где сработал шаблон ENV-33;
  у ячеек, где удалился только tqdm, пометки нет (это механизм ENV-06).

### Шаблоны закрытого списка (3)

| № | Регулярное выражение (целая строка) | source line | Почему шум (`why`) |
|---|---|---|---|
| 1 | `^WARNING \(pytensor\.configdefaults\): g\+\+ not detected![^\n]*$` | нет | в окружении нет g++: pytensor не соберёт C-код и считает на Python |
| 2 | `^(?:\S*[\\/])?(?:preliz\|pymc\|pytensor\|arviz\|statsmodels\|matplotlib)[\\/][^\s:]*:\d+: (?:FutureWarning\|DeprecationWarning): [^\n]*$` | да | Future/DeprecationWarning изнутри перечисленных библиотек — про их внутренние API |
| 3 | `^\S+:\d+: UserWarning: FigureCanvasAgg is non-interactive[^\n]*$` | да | холст Agg неинтерактивен: рисунок сохранён в PNG, окно не открывается |

Новый шаблон добавляется только вместе с задачей (`task`) и обоснованием (`why`); в `tests/test_ENV33.py`
для него обязательна пара примеров (положительный/отрицательный) — иначе тест `…E_closed_list…` красный.

## Что отфильтровано (числа — вывод скрипта сверки по собранному бандлу)

| Занятие | Удалено потоков | Изменено внутри потока | Ячейка |
|---|---|---|---|
| л13 | 2 | 0 | индекс 2, id `gen002`, role `content`, ячейка импортов — `outputs == []`, `outputs_filtered == ["warnings"]` |
| остальные 23 занятия | 0 | 0 | — |

Всего по корпусу: stream-выводов 372 → 370 (tqdm, ENV-06) → 368 (ENV-33); не-stream выводов 362 = 362.
Пометка в бандле ровно одна: `('l13', 2, 'content', 'gen002', ['warnings'], 0)`.
В собранном бандле подстрок: `g++ not detected` — 0, `FutureWarning` — 0, `DeprecationWarning` — 0,
`FigureCanvasAgg` — 0. В л13 служебные строки остались: «Initializing NUTS» — 15, «Sampling…» — 21.

Визуальная проверка `read.html#l13`: браузера в окружении нет — проверено по данным бандла
(`site_build/env/data/l13.json`): в выводах л13 нет ни одного stream со словом `Warning`; ход сэмплирования
(`Initializing NUTS…`, `Sampling …`) на месте. Критерий закреплён тестом `test_ENV33_A_lecture13_…`.

## Осознанно оставлено (и почему)

- **Служебные строки PyMC** (`Initializing NUTS using jitter+adapt_diag...`, `Auto-assigning NUTS sampler...`,
  `Multiprocess/Sequential sampling …`, `NUTS: [...]`, `Sampling: [...]`, `Sampling … took … seconds.`) —
  заказчик просил сохранить ход байесовского расчёта; тест `…E_pymc_service_lines_are_kept`.
- **`Pandas4Warning` в П4** (практика, ячейка после `simulate_rules`: `/tmp/ipykernel_7/…py:5: Pandas4Warning:
  DatetimeIndex.dayofweek is deprecated…` и её строка исходника `weekend = dates.dayofweek >= 5`) —
  осознанно не отфильтровано: pandas нет в списке, предупреждение поднято кодом самого занятия; его исправляют
  в ячейке, а не прячут. Поток остался дословно, пометки нет (тест `…B_practice4_pandas_warning_kept`).
- Предупреждения из кода занятия (путь `/tmp/ipykernel_…`), других классов (`RuntimeWarning`) и других
  библиотек (sklearn, pandas) — остаются видимыми. Ошибки: `error`-выводы фильтр не смотрит, строки
  `Traceback`/`…Error` в `stream` не совпадают ни с одним шаблоном.
- Частичные совпадения (`"x " + предупреждение`, предупреждение внутри полезного текста) не задеваются:
  шаблоны якорены на целую строку.

## Почему изменился счётчик в `tests/test_ENV06.py` (решение формана — вариант A)

`test_ENV19_two_streams_removed` считал все удалённые потоки одним числом (`removed == 2`). После ENV-33
общее число стало бы 4, смешав два разных механизма. По решению формана счётчик разделён по происхождению,
«чтобы позеленеть» ничего не подгонялось:

- `tqdm` (ENV-06): ровно 2 потока, л10, ячейки 60 и 63 — прежний смысл числа 2 сохранён дословно;
- `warnings` (ENV-33): ровно 2 потока, обе в одной ячейке импортов л13 (`import pymc as pm` в source);
- смысловой поток не удалён ни в одном занятии (`meaningful == []`); классы `mixed`/`empty` — 0; потоки в
  notes/skip — 0 (они не попадают в данные по ENV-4, а не из-за чистки; охват прежнего общего счётчика сохранён
  отдельным числом `hidden`). Появится третий класс шума — тест красный, пока счётчик не описан с задачей.

Каждое число снабжено комментарием с задачей (ENV-06 / ENV-33). Остальные тесты файла не тронуты — сверка
по AST с `HEAD`: функций было 20, стало 23 (добавлены только помощники `_stream_text`, `_stream_origin`,
`_is_projection`); изменена одна функция `test_ENV19_two_streams_removed`; удалённых нет; узлы уровня модуля
идентичны. Число `assert` в ней: **до 1 → после 8**. Имя функции сохранено (на него ссылается
`reports/coder-ENV-06.md`), смысл имени описан в docstring.

`tests/test_ENV01.py`: в `ALLOWED_RX` добавлены две строки — `^tests/test_ENV33\.py$`,
`^reports/.*ENV-33.*\.md$`.

## Тесты `tests/test_ENV33.py` (20 тестов, только stdlib + pytest)

| Пункт ТЗ | Тесты |
|---|---|
| а) в бандле нет строк закрытого списка | `test_ENV33_A_bundle_has_no_noise_lines_and_marks_match_source`, `test_ENV33_A_lecture13_log_without_warnings_keeps_sampling` |
| б) полезное не тронуто, 3 занятия | `test_ENV33_B_three_lessons_nonstream_outputs_untouched[l10\|l13\|p4]`, `…_corpus_nonstream_outputs_untouched`, `…_practice4_pandas_warning_kept` |
| в) не скрывает Error/Traceback | `test_ENV33_C_errors_and_tracebacks_not_hidden`, `…_corpus_error_outputs_untouched` |
| г) мутация: шум в копии → фильтр срабатывает | `test_ENV33_D_mutation_noise_inserted_into_copy_is_filtered` (шум вставлен в копию реального вывода л13; прежняя чистка ENV-06 его не убирает — удаляет именно фильтр ENV-33), `…_in_lesson_data_marks_cell_and_drops_noise_only_stream` |
| д) неизвестный варнинг не отбрасывается | `test_ENV33_E_unknown_warning_is_kept[6]`, `…_pymc_service_lines_are_kept`, `…_noise_line_requires_whole_line`, `…_closed_list_is_explicit_and_justified` |

## Логи проверок

Сборка (локально, `.venv-tests`): `python site/build_site.py` → `rc=0`, `lessons: 24`, `env: lessons 24, slides 494`.

Docker (`course-tests:latest`, Python 3.12.16), итоговый прогон:

```
docker run --rm -v "<репозиторий>:/work" -w /work course-tests:latest \
  python -m pytest tests/test_ENV01.py tests/test_ENV06.py tests/test_ENV33.py -q -m "not slow" -p no:cacheprovider
..................F......................................                [100%]
FAILED tests/test_ENV01.py::test_ENV01E_diff_within_whitelist - AssertionError
1 failed, 56 passed in 86.21s (0:01:26)
```

Все тесты ENV-01-A/B/C/D, ENV-06 (включая `test_ENV19_two_streams_removed`) и ENV-33 — зелёные.

**Не закрыто, причина не в этой задаче.** `test_ENV01E_diff_within_whitelist` падает на файле
`docs/decisions/0043-practice-architecture.md` — он пришёл коммитом `c98fbe9` («ENV-34: ADR 0043 и спека»),
сделанным параллельно во время этой работы; в белом списке его нет. Добавлять строку за ENV-34 не стал —
это правка чужой задачи. В первом прогоне (до `c98fbe9`) тот же тест был зелёным.

Прочее, увиденное по ходу и оставленное вне границ:

- В общем рабочем дереве параллельно правятся `env/css/app.css`, `env/index.html`, `env/js/index.js`,
  `env/js/render.js`, `tests/test_ENV31.py` и три hunk'а ENV-31 в `env/build.py` (`_figures_manifest`,
  `_pairs`, `_mark_twin_figures`). Они не входят в коммит ENV-33; сборка и тесты выше шли с ними в рабочем дереве.
- Первый Docker-прогон дал красный `test_ENV01D_reproducible` (`css/app.css`): файл меняли между двумя
  сборками внутри одного прогона. В двух следующих прогонах тест зелёный — к ENV-33 отношения не имеет.
- `env/README.md` (строки 207–208) упоминает только чистку tqdm и не знает про `NOISE_LINE` — вне границ задачи.
- Формулировка инварианта ENV-19 в `specs/ENV-06.md` («`clean_outputs` удаляет только такие сегменты»)
  теперь описывает только класс tqdm — спека вне границ, обновить её должен форман/архитектор.
- Служебная строка «We recommend running at least N chains…» в список шаблонов не входит и не фильтруется:
  в ноутбуках она встречается 15 раз, в бандле — те же 15.
