# Отчёт кодера — ENV-57c: пустые выводы не попадают в чтение

Задача: первый шаг ENV-57 (спека `specs/ENV-57.md` §2.4, инварианты ENV-177, ENV-177.1). База `76d9759`,
ветка `autonomous-merged`. Бюджет 40 мин — уложился (~22 мин).

## 1. Что изменено

| Файл | Правка |
|---|---|
| `env/build.py` | `_clean_streams`: `if not cleaned.strip(): continue` — пробельный поток (`'\n'` после tqdm) отбрасывается, как и пустой; правила ENV-06/ENV-33 (tqdm, `NOISE_LINE`, ход сэмплирования, `Traceback`/ошибки не фильтруются) без изменений. Новые `_blank(value)`, `_output_empty(o)` (правило 2.4: `stream` — текст без непробельных символов; `display_data`/`execute_result` — `data` пуста или каждое значение пробельное; `error` — пусты `ename`/`evalue`/`traceback`; не-текст — json виджета, base64 — содержательный), `_drop_empty_outputs(outputs)`. В `build_lesson_data` (её вызывает `_build_lesson`) `outputs = [_drop_empty_outputs(c[0]) for c in cleaned]` — сразу после чистки, до `d['interactive']` и `d['outputs']`. `clean_outputs` = `_drop_empty_outputs(_clean_streams(...)[0])` — тождество ENV-01 B «данные == `clean_outputs(ноутбука)`» остаётся верным. `schema_version`, `outputs_filtered` не меняются: пометка — только о шуме ENV-33. |
| `env/js/render.js` | Хелперы `textOf(value)` (строка или список строк nbformat → строка) и `isBlank(value)`. Защита рендера: в `renderOutputs` ветка `stream` — пустой (в т.ч. слитый из соседних одноимённых) поток пропускается до создания `pre` (`i = j; continue`), ветка `error` — пустой текст (ename/evalue/traceback) не создаёт `pre`; в `renderRich` — пустые `text/plain` и `text/html` не создают `pre`/`iframe` (у обоих есть рамка → пустая рамка). DOM/классы непустых выводов не менялись. |
| `tests/test_ENV57c.py` | Новый файл, 6 тестов (см. §3). Детектор данных `empty_outputs` написан в тесте независимо от `build.py`. |

Ноутбуки, `site/build_site.py`, `practice-kit/**`, `figures/**`, `ai-track/**`, `tests/test_ENV01.py`, часы — не тронуты.

## 2. Было / стало

Счётчик — скрипт по правилу 2.4 (тот же код, что `empty_outputs` в `tests/test_ENV57c.py`), прогон по
`site_build/env/data/*.json` (24 занятия, ячейки `notes`/`skip` исключены):

```
до   (site_build от HEAD 76d9759):  l10: 2, остальные 22 занятия: 0   → TOTAL 2
     ('l10', 60, 1, 'stream', 'stderr', "'\\n'")
     ('l10', 63, 1, 'stream', 'stderr', "'\\n'")
после (python site/build_site.py, rc 0, 15 с): все 24 занятия: 0     → TOTAL 0
```

Причина: в ноутбуке л10 у ячеек 60 и 63 три потока — tqdm в stderr, результат в stdout и `'\n'` в stderr
(перевод строки, который tqdm печатает после своей строки). Прежняя чистка удаляла tqdm, а `'\n'` оставляла
(`cleaned == ''`), и на сайте стоял `<pre class="stream stderr">` с рамкой и пустым телом. Теперь в данных
l10/60 и l10/63 — только `stdout` + plotly `display_data`, `outputs_filtered` у них нет (шума ENV-33 там не было).
Пустых `display_data`/`execute_result`/`error` в корпусе нет (0 → 0) — правило на них работает в unit-тесте.

## 3. Тесты (`tests/test_ENV57c.py`)

| Тест | Что проверяет |
|---|---|
| `test_env177_no_empty_outputs_in_data` | ENV-177: в 24 `data/*.json` 0 пустых выводов; для каждой ячейки `outputs == env.clean_outputs(ноутбук)`; предусловие предмета: прежняя чистка (tqdm + шум, без отбраковки пробельных) оставила бы пустыми ровно потоки l10/60 и l10/63 — и их в данных нет |
| `test_env177_build_drops_empty_outputs` | unit: `_clean_streams` отбрасывает `'\n'`/`' \t'`, не обрезает непустые (`'a\n\n'`, `'\nb\n'`); `build_lesson_data` на синтетике убирает пустые stream/display_data/error, хранит `execute_result` с `'42'`, display_data с картинкой, ошибку с `ename`, пометку `outputs_filtered` — только о шуме; вход не мутирован; `_drop_empty_outputs` пропускает не-словари |
| `test_env177_detector_is_red` | ENV-177, отрицательный контроль: в копию реальной ячейки l10/60 подсажены `stream stderr '\n'`, `display_data {'text/plain': ['\n']}`, пустая `error` → детектор находит ровно `[0, 1, 2]`; непустой stdout и `{'image/png', 'text/plain': ['\n']}` не находит; прежняя чистка вывода ноутбука l10/60 даёт пустой индекс 1 |
| `test_env177_render_skips_empty_stream_js` | защита рендера структурно (работает и без Chrome): в ветках `stream`/`error` `isBlank(...)` стоит до `createElement('pre')`; в ветках `text/html`/`text/plain` — `isBlank(data[mime])) return;` до `renderHtml`/`createElement` |
| `test_env177_no_empty_output_dom[light\|dark]` | ENV-177.1, headless Chrome (стенд test_ENV26, без браузера — skip): 24 занятия × тема, после отрисовки и загрузки `iframe.html-output` — `emptyOutputBlocks(document) == []` (элементы `.outputs, .outputs > *, figure, iframe.html-output, .widget-card` с высотой > 0, без текста — для iframe по телу его документа — и без `img, svg, canvas, iframe, video, .katex`; число незагрузившихся iframe = 0, детектор не слеп); в l10 подсажен пустой `pre.stream.stderr` с рамкой → детектор находит ровно его, после снятия — `[]`; в бандле `render.js` байт в байт равен исходнику |

Прогоны:

- локально (`.venv-tests`, Chrome есть): `pytest tests/test_ENV57c.py -q` → **6 passed** (69,8 с; DOM light 25,5 с,
  dark 30,4 с, сборка сайта фикстурой 11,4 с).
- Docker `course-tests:latest` (браузера нет → 2 DOM-теста skipped):
  `pytest tests/test_ENV57c.py tests/test_ENV33.py tests/test_ENV09.py tests/test_ENV01.py tests/test_ENV06.py -q -m "not slow" -p no:cacheprovider`
  → **68 passed, 2 skipped, 1 deselected, 4 failed** (148 с). Разбор падений — §4: два — ожидаемое следствие
  ENV-57c в тестах ENV-33 (классификатор пустых строк), два — в `test_ENV06.py`, из них ENV-16 к задаче отношения не имеет.
  `tests/test_ENV57c.py` — 4 passed, 2 skipped; `tests/test_ENV09.py`, `tests/test_ENV01.py` — всё зелёное.
- `python site/build_site.py` → **rc 0** (`lessons: 24`, `env: lessons 24, slides 494`).

## 4. Что не закрыто (вне границ кодера — нужны правки тестов, 3 строки)

ENV-177 и прежние тесты ENV-33/ENV-19 вместе не выполнимы: те кодировали «пробельный поток остаётся в данных».
Поведение по спеке верно, инварианты ENV-33 (ход сэмплирования, ошибки, полезные выводы) сохранены — краснеет
только классификация пустых строк. `tests/test_ENV33.py` и `tests/test_ENV06.py` вне разрешённых путей — не правил.

1. `tests/test_ENV33.py::test_ENV33_B_three_lessons_nonstream_outputs_untouched[l10]` и `…_corpus_…`:
   `AssertionError: ('l10', 60) {'meaningful'} <= {'tqdm', 'warnings'}`. `_removed_origins` не пропускает пробельные
   строки (в отличие от `_stream_origin` в test_ENV06) — удалённый поток `'\n'` даёт строки `['']` → «meaningful».
   Правка (одно условие в начале цикла `for s in lines:` функции `_removed_origins`):

   ```python
           if not s.strip():
               continue  # ENV-57c: пробельная строка (перевод строки после tqdm) — не смысловой вывод
   ```

2. `tests/test_ENV06.py::test_ENV19_two_streams_removed`: `removed['empty'] == [('l10', 60), ('l10', 63)]`, тест ждёт `[]`.
   Docstring теста: «третий класс шума даст красный, пока не описан с задачей» — класс описан задачей ENV-57c.
   Правка (строки 316–318):

   ```python
       # ENV-57c: пробельный поток (перевод строки после tqdm) — ровно 2, те же ячейки л10; описан с задачей ENV-57c.
       assert sorted(removed["empty"]) == [("l10", 60), ("l10", 63)], removed["empty"]
       assert removed["mixed"] == [], removed
   ```

3. `tests/test_ENV06.py::test_ENV16_groups_consistent`: `assert total_groups == 55` → 56. **К ENV-57c не относится**:
   `_compute_groups` не читает `outputs` (проверено: в теле функции нет `outputs`), ожидание 55 устарело от ранних
   правок ноутбуков; в обязательный набор тестера не входит. Фиксировать отдельной задачей.

4. Белый список ENV-01 E (`tests/test_ENV01.py::ALLOWED_RX`): для отчёта нужна строка
   `r"^reports/coder-ENV-57c\.md$",` (или по плану спеки §3 — шире: `r"^reports/.*ENV-57.*\.md$"` под отчёты
   тестера/ревьюера). `^specs/ENV-57\.md$`, `^tests/test_ENV57c\.py$`, `^env/` уже есть.

## 5. Решения (для ревьюера)

1. `_drop_empty_outputs` вызывается в `build_lesson_data` — именно там `_build_lesson` вызывает чистку и собирает
   данные (`d['outputs']`, `d['interactive']`); так `build_lesson_data` самодостаточна (её зовут тесты ENV-33 D).
2. `clean_outputs` композиция двух шагов — иначе тождество ENV-01 B (`outputs == clean_outputs(ноутбука)`,
   `tests/test_ENV01.py:370`) стало бы ложным при появлении пустой `display_data`. Поведение на текущем корпусе
   то же, что у `_clean_streams` (пустых display_data нет).
3. В рендере пустой `error` и пустой `text/html` тоже не создают элемент — у `pre.error` и `iframe.html-output`
   есть рамка (app.css), пустая рамка — тот же дефект, что в ENV-177. Отката к следующему mime при пустом
   выбранном нет — вне спеки (риск 8 спеки).
4. Список `text/plain` в рендере по-прежнему показывается как прежде (через запятую) — менялась только проверка
   пустоты; непустые выводы DOM не меняют.
5. `_blank` для пустого списка `[]` — пуст (nbformat: пустой список строк).

## 6. Коммит

`ENV-57c: пустые выводы не попадают в чтение` — `env/build.py`, `env/js/render.js`, `tests/test_ENV57c.py`,
`reports/coder-ENV-57c.md`. Чужие пути (README занятий, `practice-kit/**`, `reports/audit-visualizations.md`) не индексировались.
Хеш — в ответе форману (в сам отчёт попасть не может).
