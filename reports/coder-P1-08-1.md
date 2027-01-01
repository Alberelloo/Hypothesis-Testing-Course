# P1-08-1 — отчёт кодера B1 (DeepSeek Flash): kit — html-таблицы, критерии списком, без `.task`

Роль: кодер B1. Задача `P1-08-1` (волна 1, `specs/P1-08.md` §3 В-1/В-2/В-3, §4.1–4.3, §6 I2/I4/I5/I13;
`reports-local/p1-08-briefs.md` «Волна 1 — P1-08-1»). База — `1909e4fc` (спека P1-08), не push.
Скиллы: `lecture-authoring`, `stats-review`.

## Что сделано

1. **`kit/build.py::_display_data` — html-таблицы (В-3, §4.3).** Для объекта с `to_html` (DataFrame/Series)
   → `{"text/html": _table_html(obj), "text/plain": obj.to_string(index=False)}`;
   `_table_html(obj)` = `obj.to_html(index=False, border=1)` и `re.sub(r'\sstyle="[^"]*"', "", html)`
   (сетка атрибутом `border="1"`, без инлайновых стилей). Ветка стоит после Figure и до Markdown/HTML;
   `IPython.display.Markdown/HTML` не тронуты; `execute_result` последнего выражения — как был
   `text/plain`. Docstring `exec_cell` обновлён. Пример html из сборки (первые 20 строк):

   ```html
   <table border="1" class="dataframe">
     <thead>
       <tr>
         <th>проверка</th>
         <th>что найдено</th>
         <th>что сделано</th>
         <th>строк затронуто</th>
       </tr>
     </thead>
     <tbody>
       <tr>
         <td>точные дубли строк заказов</td>
         <td>180</td>
         <td>оставлена одна копия</td>
         <td>180</td>
       </tr>
       <tr>
         <td>посетитель в обеих группах</td>
         <td>35</td>
         <td>посетитель исключён целиком вместе с пользователями и заказами</td>
         ...
   ```

   В teacher после правки: `text/html + text/plain` — 10 display_data (все таблицы), `image/png +
   text/plain` — 6, `text/markdown` — 1 (старая записка K3 — уйдёт в волне 2). `style=` в html — 0.

2. **`_rubric_actions(rubric_text, where)` — критерии списком действий (В-1/В-2, §4.2).** Из `rubrics/<шаг>.md`
   берутся только строки таблицы `| **критерий** | что нужно было сделать | … |`: столбцы 1–2; ячейка 2
   режется по `<br>`, лидеры `• `/`- `/`– ` снимаются; вывод — `**<критерий>**`, пустая строка и пункты
   `- <пункт>`. H1 и вступление не попадают; колонки «Что не нужно»/«Средне» в тетрадь не рендерятся.
   Нет таблицы критериев → `BuildError("<шаг>: в рубрике нет таблицы критериев (P1-08 §4.2)")`.
   Ячейка: `<details>\n<summary>Что нужно было сделать</summary>\n\n…\n\n</details>` (роль `discussion`).
   Волна 1 рендерит старые однопунктные рубрики как есть (1 пункт — один пункт).

3. **Убран `<шаг>.task` (§4.1).** `_assemble_v4`: постановка = `text/<шаг>.md` целиком, без склейки
   `blocks["<шаг>.task"]`; `schema.CONTEXT_PARTS = ("discussion",)` — для `/4`; для `/2`–`/3` (П2–П7) добавлен
   `CONTEXT_PARTS_LEGACY = ("task", "discussion")` (валидатор выбирает по схеме; иначе валидатор П2–П7
   сломался бы — у них `.task` в `context_blocks`). `validate.py`: сообщение для `/4` — «часть шага
   называется discussion (в /4 ещё n<k> …)», для `/2`–`/3` — прежнее «task или discussion»; сообщение про
   целый блок — `{bid}.discussion` (или `{bid}.n<k>` у /4). `templates.toml`: удалены 5 блоков
   `[[block]] id="<шаг>.task"` (L1, A1, K1, K2, K3); `skeleton.toml`: удалены 5 строк `context_blocks`;
   `blocks.json` пересобран `compose --provider template` — блоков 31 → 26. `blocks.json`,
   `skeleton.toml` без `.task`.

4. **Тесты.**
   - `tests/test_P1_07_teacher.py`: метка `Что проверяли` → `Что нужно было сделать` (docstring, комментарий,
     assert).
   - `tests/test_P1_07_kit.py::test_exec_cell_display_order_and_mime_types`: добавлен `display(df)` →
     `display_data` с ключами `["text/html", "text/plain"]`; html содержит `<table`, `border="1"`,
     без `style=`; plain — `метрика`/`22.18 %`.
   - `tests/test_ENV34c_p1.py`: `expected_blocks` — `for part in ("discussion",)` (без `task`).
   - **новый `tests/test_P1_08_teacher.py`** (фикстура `built`, хелперы `_src/_practice/_role/_step_cells`):
     `test_i2_no_case_duplicate` (нет `**Кейс.**`; «Вы — аналитик маркетплейса» только в brief; `.task` нет
     в `templates.toml`/`blocks.json`/`context_blocks`; `task` нет в `CONTEXT_PARTS`) — **проходит**;
     `test_i3_no_legacy_or_service_language` (закрытый список стоп-фраз I3) — xfail волна 2 (сейчас
     «лес эффектов», «панел», «на светлом фоне», «обеих темах», «В ноутбуке»);
     `test_i4_criteria_are_action_lists` (структура: одна `<details><summary>Что нужно было
     сделать</summary>` на шаг, 4 аспекта в порядке `RUBRIC_ASPECTS`, ≥ 1 пункт, нет «Что не нужно»/
     «Средне») — структура проходит, xfail на 2–4 пункта со строчной буквы (волна 2);
     `test_i5_tables_html_and_plain_readable` (MIME: оба MIME, `<table`, нет `style=`, нет plain-only
     display_data, число html-таблиц = числу `display(<df>)` в solution-коде — 10) — проходит; xfail на
     правило T (≤ 100 знаков/строка, ≤ 7 столбцов, ячейка ≤ 28);
     `test_i13_nbconvert_renders_tables_and_images` (subprocess `python -m nbconvert --to html --stdout`;
     `<table` ≥ html-таблиц, `<img` ≥ PNG) — проходит; xfail на табличный `<pre>` длиннее 100 знаков
     (сейчас один — старый A1 mde_table);
     `test_i6_figures_contract` / `test_i11_figure_axes_labelled_grid_legend_markers` (захват Figure через
     обёртку `B._display_data` + `B.exec_cell`; K1 1 фигура, K2 2 с осями [3,3], K3 1 3×2 с ncols=2;
     подписи осей с единицами, заголовок, сетка, маркеры, легенда K3) — xfail волна 2;
     `test_i7_report_is_markdown_cell_above_figure` (md-ячейка «### Записка для бизнес-заказчика», ровно 2
     абзаца, без `##`/p-value, выше code с PNG, нет text/markdown-выводов) — xfail волна 2;
     `test_i8_no_decision_branching_in_k3` (AST: нет `If` по `decision`; нет publish next_step/
     decision_sections) — xfail волна 2; `test_i9_registry_keys_added_and_removed` (нет panels/
     decision_sections/next_step; есть max_conversion_delay_days) — xfail волна 2;
     `test_i12_daily_exposure_caveat_present` (в K3-нарративе `{{n.max_conversion_delay_days}}` и фраза
     «накоплен…») — xfail волна 2.
     Все xfail динамические (условие по сборке): после волны 2 тесты идут без xfail.

5. **`practice-kit/README.md`:** таблица `/4.1` — «Что нужно было сделать» (список действий: источник
   `rubrics/<шаг>.md`, колонки 1–2, `<br>`, «Что не нужно»/«Средне» не рендерятся), постановка = `text/<шаг>.md`
   без `.task`; абзац про `# %%` — код до маркера → часть 1, маркер без заголовка → BuildError; абзац
   `display_data` — DataFrame → `text/html` + `text/plain`, `execute_result` как прежде; строка
   `validate.py` — `CONTEXT_PARTS` `/4` = `discussion`; добавлена «Ревизия P1-08-1 (kit)».

## Каноническая пересборка

`python -m practice_kit build --case p1-clt-delta-ecom --out .course-tools/work/p108/w1 --reviewer
«<прежний reviewer>; P1-08-1: kit — html-таблицы, критерии списком, без .task»` → `OK … ячеек 67,
чисел 90, сид 5101`.

| | было (P1-07-5c) | стало (P1-08-1) |
|---|---|---|
| teacher sha | `45050f5c85ac4e018e319ffa28378cb0dc3a0e36e31f07faf7d2c872c087c659` | **`dedf96adcc9bbf688c9927d476e68188b5e5f238471f715d54ce9d242bcf84a4`** |
| numbers sha | `60655204568f32723ede747e1122f8c5327bfeeda29913016d67833960cd56e9` | **не изменился** |
| student sha | `a8a39744ba0770b597333c51f936d5fe9a7b3c47f93ff2fe8108a2eb2f2c667c` | **не изменился** |
| ячеек / чисел | 67 / 90 | 67 / 90 |

- `practice-kit/reviews/p1-clt-delta-ecom@1.json`: `notebook_sha256` → `dedf96ad…`, `reviewer` +=
  `; P1-08-1: kit — html-таблицы, критерии списком, без .task` (CRLF сохранён).
- `tests/p1_02_baseline.py`: `CANONICAL_TEACHER_NB_SHA256` → `dedf96ad…`; `CANONICAL_NUMBERS_SHA256`
  (`60655204…`) и `CANONICAL_STUDENT_NB_SHA256` (`a8a39744…`) не менялись; docstring → P1-08-1.
- сырые значения чисел не менялись.

## Прогоны (после коммита)

- `pytest tests/test_P1_08_teacher.py -q` → **1 passed, 10 xfailed** (волна 1: только
  `test_i2_no_case_duplicate` без xfail; остальные — динамический xfail до волны 2).
- `pytest tests/test_P1_07_teacher.py tests/test_P1_07_kit.py -q` → 26 passed.
- `pytest tests/test_ENV34c_p1.py -q` → 10 passed.
- **Полный целевой набор (после commit'а):** `pytest tests/test_P1_08_teacher.py
  tests/test_P1_07_teacher.py tests/test_P1_07_kit.py tests/test_P1_07_case.py
  tests/test_P1_05_case.py tests/test_P1_05_teacher.py tests/test_ENV34c_p1.py
  tests/test_P1_02_kit_seed.py tests/test_P1_02_voice.py -q` → **76 passed, 10 xfailed in 182.35s**
  (10 xfailed — только волна-2 проверки нового test_P1_08_teacher.py).
- `python -m practice_kit validate practice-kit/skeletons/p1-clt-delta --strict` → OK (0 ошибок,
  0 предупреждений); `validate --all --strict` → 7/7 OK (П2–П7 не сломаны: `CONTEXT_PARTS_LEGACY`).

## Файлы коммита

`practice-kit/kit/build.py`, `practice-kit/kit/schema.py`, `practice-kit/kit/validate.py`,
`practice-kit/cases/p1-clt-delta-ecom/llm/templates.toml`, `…/llm/blocks.json`,
`practice-kit/skeletons/p1-clt-delta/skeleton.toml`, `practice-kit/README.md`,
`practice-kit/reviews/p1-clt-delta-ecom@1.json`, `tests/p1_02_baseline.py`,
`tests/test_P1_07_teacher.py`, `tests/test_P1_07_kit.py`, `tests/test_ENV34c_p1.py`,
`tests/test_P1_08_teacher.py` (новый), `reports/coder-P1-08-1.md`.

Не входят: контент кейса (волна 2) — `rubrics/*`, тексты, эталоны, check, NUMBERS; student и
`text/{I,DATA,TASK,CRIT}.md` не тронуты.
