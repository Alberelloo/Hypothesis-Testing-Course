# P1-09-1 — отчёт кодера B1 (волна 1, kit): блок P1-09 в tools.py, критерии-таблица, без notes, publish v4

Роль: кодер B1. Задача `P1-09-1` по `specs/P1-09.md` (§3 В-2=A, В-4=A, В-9=A; §4.2–4.3, §4.5, §4.7,
§5 I1–I14) и `reports-local/p1-09-briefs.md` «Волна 1 — P1-09-1 (кит)». Ветка **`P1-09-1`**, worktree
`.course-tools/work/p109-b1` от `main` `7b093b71`. Не push (слияние в main — lead).

## Что сделано

1. **`practice-kit/kit/tools.py` — блок P1-09 ниже маркера P1-05.** Строки 1–143 (всё выше маркера,
   включая две строки-комментария P1-05) — байт-в-байт. `git diff -U0 -- practice-kit/kit/tools.py`
   первый хунк `@@ -144 +144,44 @@`, т.е. **первая изменённая строка = 144 (≥ 142)**. Блок:
   - комментарий `# ---- P1-09: инструменты П1 (типизированные)…` + строка про копии `sample_size`/
     `format_number` (I11 P1-05, тест эквивалентности `tests/test_P1_09_tools.py`); `from typing import
     Literal, NamedTuple, Sequence`;
   - `DECISION_TEXT` (копия строки 102 дословно);
   - `sample_size(p_base: float, mde_abs: float, share_b: float, alpha: float = 0.05, power: float = 0.8) -> int`
     — тело прежних строк 16–23 + три проверки в начале (ValueError: `mde_abs <= 0`, `share_b` вне (0,1),
     `alpha`/`power` вне (0,1)); докстринг с «Аргументы / Возвращает / Вызывает»;
   - `var_ratio_delta(x: Sequence[float], y: Sequence[float]) -> tuple[float, float]` — тело прежнее
     (строки 151–170), аннотации + докстринг с разделами;
   - `class RatioStats(NamedTuple)` (8 полей: r, var, n, mean_x, mean_y, var_x, var_y, cov_xy) и
     `ratio_delta_stats(x: Sequence[float], y: Sequence[float]) -> RatioStats` — те же циклы и порядок
     операций (r, var побайтно равны `var_ratio_delta`), плюс компоненты (ddof=1); докстринг «Компоненты
     дисперсии отношения сумм: для таблицы дельта-метода шага A1»;
   - `effect_estimate(...)` — контракт §4.7.1 дословно (сигнатура с `*`, `Literal`, `margin: float | None`,
     `test`), входы share/ratio, все ошибки ValueError (пустая группа; доля вне {0,1}; длины пар не
     совпадают или < 2; среднее знаменателя 0 — из `var_ratio_delta`; alpha вне (0,1); неизвестные
     metric/alternative/test; margin is None и two-sided при non-inferiority), `relative` при
     `estimate_a == 0` → ZeroDivisionError; выход — ключи в порядке: `n_a, n_b, estimate_a, estimate_b,
     effect, relative, se, se_null, z, test, alternative, margin, p_value, p_harm, p_ni, bound, ci,
     proven`; операции в том же порядке, что в `z_test_props`/`ni_test`/`ratio_effect` (битовое
     совпадение на канонических и 200 случайных входах); докстринг по шаблону (первая строка + Аргументы/
     Возвращает/Вызывает + «Условия: …»);
   - `format_number(value: float | int | str, fmt: str) -> str` — полная типизированная: ветки `str`,
     `decision`, `int`, `ci:`, `pp`, `pct`, `rub`, `p`, `f`, иначе ValueError; рекурсия `floor` →
     `format_number(floor, f"f{digits}")`; докстринг v1 + `rub<d>`. `_format_number_v1` удалён;
   - `ratio_effect` — в волне 1 **остаётся** в блоке (типизирован, докстринг; K1 ещё вызывает, удаляет
     волна 2) — как требует §4.7.3 «переключатели».
   - `effect_estimate` docstring: «Оценка эффекта B − A: доля или отношение сумм, двусторонний/односторонний
     тест, интервал, неухудшение».

2. **`practice-kit/kit/build.py`:**
   - `P1_TOOLS_MODE = "legacy"` и `P1_DF_RESULT = "allow"` рядом с `TOOLS_P1_05_MARKER` (комментарии —
     ссылка на §4.7.3 / §4.3). `_preamble_tools(ctx)` у ecom-prepay/1: `"legacy"` → весь `src` (как
     раньше); `"block"` → `src[:src.index("def sample_size")] + src[src.index(TOOLS_P1_05_MARKER):]`,
     `BuildError`, если маркер или `def sample_size` не найдены; прочим кейсам — прежнее `src[:cut]`.
   - `PREAMBLE_TAIL_V4` — копия `PREAMBLE_TAIL` по коду с аннотациями
     `publish(key: str, value: float | int | str, fmt: str = "f4", kind: str = "output") -> float | int | str`
     и докстрингом (§4.7.3); `_assemble_v4` теперь `PREAMBLE_HEAD + tools.strip("\n") + PREAMBLE_TAIL_V4`.
     `PREAMBLE_HEAD` / `PREAMBLE_TAIL` / `_assemble_v3` не тронуты.
   - `exec_cell(ns, source, cell_id, df_result="allow")`: при `"error"` и результате последнего выражения
     с атрибутом `to_html` → `BuildError(f"{cell_id}: DataFrame как результат ячейки — оберните в
     display(...): в тетради нет html-таблицы (P1-09 I3)")`; `"allow"` — прежний `execute_result`.
     В цикле `build()` передаётся `df_result=(P1_DF_RESULT if skel.schema == S.SCHEMA_V4 else "allow")`
     (волна 1 — `allow`; волна 2 переключит `P1_DF_RESULT = "error"`).
   - `_rubric_actions` → `_rubric_table(rubric_text, where="")`: markdown-таблица
     `| Критерий | Что нужно было сделать |\n|---|---|\n| **…** | • …<br>• … |` — 4 строки в порядке
     `RUBRIC_ASPECTS` (по игле аспекта), пункты из колонки 2 по `<br>` с префиксом `• `, 2–4 пункта,
     иначе `BuildError`; нет таблицы → `BuildError(…P1-09 §4.2)`; лишние строки → `BuildError`. Вызов —
     `md(f'<details>\n<summary>Что нужно было сделать</summary>\n\n{table}\n\n</details>', …)`.
   - ветка `text/<шаг>-notes.md` («Разбор: где ошибаются и почему») удалена из `_assemble_v4`; файлы
     notes в скелете не трогали (удаляет волна 2). Последняя ячейка шага — «Что получилось».
   - `check_markdown`: fenced-блоки (```` ```…``` ````) вырезаются `FENCED_BLOCK_RX` перед проверками
     `_tokens`, `TABLE_LINK_RX` и `enrich.check_text` **только** у ячейки
     `metadata.practice.kind == "tools-doc"` (комментарий: «исключение P1-09 §4.7.5 F-1: код функций —
     не текст; код уже исполнен и проверен как код»). Ячейки tools-doc в волне 1 нет (F-1 — волна 2).
   - докстринги `_assemble_v4`/`exec_cell` обновлены (таблица критериев, нет notes, df_result).

3. **`practice-kit/README.md`** — таблица `/4.1`: строка «Что нужно было сделать» = `<details>` с
   markdown-таблицей 2 колонки (P1-09 §4.2), строка «Разбор» убрана; абзац про `-notes.md` → ветка
   удалена; добавлена «Ревизия P1-09-1 (kit)» (критерии-таблица, notes, `PREAMBLE_TAIL_V4`,
   `exec_cell(df_result)`, fenced/tools-doc, блок P1-09, переключатели `P1_TOOLS_MODE`/`P1_DF_RESULT`,
   60 ячеек / 88 чисел).

4. **Тесты.**
   - **новый `tests/test_P1_09_kit.py`** — `test_preamble_block_mode_composition` (monkeypatch
     `P1_TOOLS_MODE="block"`: есть `def effect_estimate/sample_size/var_ratio_delta/ratio_delta_stats/
     format_number`, `class RatioStats`, `from typing import …`; нет легаси-`def z_test_props|ni_test|
     z_test_means|apply_decision_rule|_diff_props`; в волне 1 `def ratio_effect` в блоке остаётся —
     см. «Расхождения»); `test_preamble_typing_and_docstrings` (AST блока: аннотации всех аргументов и
     `->`, докстринг, «Аргументы»/«Возвращает» при ≥ 3 параметрах; `RatioStats` — 8 аннотированных
     полей); `test_exec_cell_df_result` (`"error"` → BuildError на голом df; `"allow"` → execute_result;
     `display(df)` в обоих режимах → display_data html+plain); `test_rubric_table` (на
     `rubrics/estimate.md`: шапка, 4 строки в порядке `RUBRIC_ASPECTS`, `• `, `<br>`; нет
     «Что не нужно»/«Средне»; без таблицы — BuildError); `test_check_markdown_formulas` (`$z_{1-\alpha/2}$`,
     `$\bar Y^{3}$`, `$\chi^2$` проходят; «95 %» и «1.96» → BuildError; fenced `10.0` у `tools-doc` —
     проходит, у обычной markdown — BuildError); `test_preamble_tail_v4_typed` (AST: у `publish`
     аннотации; тело после стирания аннотаций/докстринга совпадает с `PREAMBLE_TAIL`; старый
     `PREAMBLE_TAIL` без аннотаций).
   - **новый `tests/test_P1_09_tools.py`** — `test_effect_estimate_matches_legacy` (канонические счётчики
     из `.course-tools/work/p109/w1/numbers.json`; 200 случайных входов `random.Random(5101)` для
     share/two-sided и NI(greater), 200 случайных ratio-пар; сравнение `math.isclose(abs_tol=1e-12)`,
     `proven`/кортежи поэлементно); `test_format_number_block_matches_v1` (таблица значение×формат:
     int, f0/f2/f4, p2/p3, pp1/pp2, pct1, ci:f2/pp2/pct1, decision, str, rub0; эталон — `format_number`
     v1 над маркером + прежнее правило `rub`); `test_sample_size_block_matches_v1` (100 случайных
     допустимых + три ValueError); `test_ratio_delta_stats_consistent` (r, var == `var_ratio_delta`);
     `test_effect_estimate_errors` (каждый случай §4.7.1 → ValueError; relative при estimate_a == 0 →
     ZeroDivisionError).
   - **новый `tests/test_P1_09_teacher.py`** — ожидания волны 2 с динамическим
     `pytest.xfail("волна 2: …")` по сборке: `test_i1_theory_on_place` (6 блоков-формул A1.n1–n3,
     K1.n1–n3, refs по таблице §4.1, ≤1 `$$`, нет `$` вне них, запрещённые слова, M-delta нет),
     `test_i3_no_execute_result_and_tables_html` (0 execute_result, html-таблиц ≥ 12, plain/style),
     `test_i4_summaries_plain_language` (5 «Что получилось» + записка: 90–140 слов, 4–7 предложений,
     ≤30 слов, ≤4 чисел, запрещённые токены/backtick/`$`/идентификаторы; записка — 2 абзаца 60–110),
     `test_i5_no_notes`, `test_i6_k2_grid_2x3` (захват Figure: одна фигура, 6 осей, сетка 2×3, PNG=1,
     `"levels"`/`"effect"` в K2.py), `test_i7_k3_cumulative` (9 новых ключей, разности b−a, оговорка
     `max_conversion_delay_days`, сетка K3 3×2), `test_i9_old_keys_unchanged` (снимок
     `tests/p1_09_baseline_numbers.json`), `test_i10_refs` (6 id §4.8), `test_i12_numbers_count` (97),
     `test_i13_nbconvert` (`<img`=4, `<details`=5, критериальные `<details>` с `<table`, нет выходных
     `<pre>`, формулы в HTML), `test_i14_stop_phrases` (+6 новых стоп-фраз §6).
   - `tests/test_P1_08_teacher.py`: `test_i4_criteria_are_action_lists` →
     **`test_i4_criteria_tables_with_bullets`** (парсер таблицы §4.2: шапка/разделитель, 4 строки в
     порядке `RUBRIC_ASPECTS`, 2–4 пункта `• ` через `<br>`, со строчной буквы, нет «Что не нужно»/
     «Средне»); `test_i13…` — пороги: `<img` ≥ 4, `<details` = 5, внутри каждого критериального
     `<details>` — `<table` с 4 строками `<tbody>`; `spy_exec(*args, **kwargs)` (новый параметр
     `exec_cell`).
   - `tests/test_P1_07_teacher.py` — убран допуск завершающего `<details>Разбор`; теперь последняя
     ячейка шага — `discussion` «Что получилось» и без `<details>`.
   - `tests/test_P1_05_kit.py::test_preamble_tools_only_for_prepay_keeps_i11` — обновлено под новый
     блок: `new` (legacy) содержит `def effect_estimate`…; добавлена проверка block-режима
     (monkeypatch `P1_TOOLS_MODE="block"`: состав шапка+блок, нет легаси-def). Без этой правки тест
     падал: он требовал `_format_number_v1`/`def ratio_effect`, которых в новом блоке нет/…
   - `tests/test_P1_02_kit_seed.py` — только докстринг: «после P1-09-1 (60 ячеек teacher, 88 чисел)».

5. **Каноническая пересборка / baseline.**
   `python -m practice_kit build --case p1-clt-delta-ecom --out .course-tools/work/p109/w1 --reviewer
   "<прежний>; P1-09-1: kit — блок P1-09, критерии-таблица, без notes, publish v4"` →
   `OK … ячеек 60, чисел 88, сид 5101`.

   | | было (P1-08-5) | стало (P1-09-1) |
   |---|---|---|
   | teacher sha | `560bdd3b4f9f986f0f2c0453685681d3592b4dbc4ae0303286305c09f94f0864` | **`43502dcf690d2029c38263da6d53d838d2ebf4bd553e3f9edbb5cb97ff1915d8`** |
   | numbers sha | `f9ad6fb34dceb989357186ce8416d4eaabd3325b3d51de9b2dab7a91a46c6ffa` | **`7de47af3a012abc8e4821350beacc19e88bf2cd2bdb679c48f2b8ac23faf8c73`** |
   | student sha | `a8a39744ba0770b597333c51f936d5fe9a7b3c47f93ff2fe8108a2eb2f2c667c` | **не изменился** |
   | ячеек / чисел | 65 / 88 | 60 / 88 |

   - **numbers sha изменился** (в брифе было «не должен»): удаление 5 notes-ячеек сдвинуло id ячеек, и
     у 59 из 88 записей `numbers.json` сменилось только поле `cell` (`cell-0NN`). `value`, `text`,
     `fmt`, `kind` всех 88 ключей и сам набор ключей — прежние (сверено с `.course-tools/work/p108/r5/
     numbers.json`). Lead подтвердил: «Да, это ожидаемо … Обновляй CANONICAL_NUMBERS_SHA256».
     Спека §4.9 также требует новые значения после пересборки. Baseline обновлён (teacher + numbers +
     докстринг).
   - review `practice-kit/reviews/p1-clt-delta-ecom@1.json`: `notebook_sha256` → `43502dcf…`,
     `reviewer` += `; P1-09-1: kit — блок P1-09, критерии-таблица, без notes, publish v4` (CRLF).
   - `tests/p1_02_baseline.py`: teacher/number sha новые, student/seed/start без изменений, докстринг —
     P1-09-1, 60 ячеек.

## Прогоны

- `pytest tests/test_P1_09_kit.py tests/test_P1_09_tools.py tests/test_P1_09_teacher.py
  tests/test_P1_08_teacher.py tests/test_P1_07_teacher.py -q -rxX` → **38 passed, 11 xfailed** (все
  11 xfail — новые контент-тесты `test_P1_09_teacher.py`; волна 2).
- `pytest tests/test_ENV34c_p1.py -q` → 10 passed (после фикса: в сообщении `effect_estimate` были
  `{{0, 1}}` — двойные фигурные скобки ловил тест «нет `{{`/`}}` в ячейках»; заменено на `%r` +
  `{0, 1}`).
- `pytest tests/test_AI_core_untouched.py -q --basetemp=.tmp` → 17 passed (в worktree длинный путь
  `…\.course-tools\work\p109-b1\pytest-of-Ivano\…` бьётся о MAX_PATH → WinError 3; с коротким
  `--basetemp=.tmp` всё зелено — артефакт окружения, не кода).
- **Итоговый прогон (после коммита):** `pytest tests/test_P1_09_kit.py tests/test_P1_09_tools.py
  tests/test_P1_05_kit.py tests/test_P1_05_case.py tests/test_P1_05_teacher.py tests/test_P1_07_teacher.py
  tests/test_P1_08_teacher.py tests/test_P1_09_teacher.py tests/test_ENV34c_p1.py tests/test_P1_02_kit_seed.py
  tests/test_P1_02_voice.py tests/test_P1_02_publish.py tests/test_AI_core_untouched.py -q --basetemp=.tmp`
  → **155 passed, 11 xfailed in 747.70s (0:12:27)** (11 xfailed — только контент-тесты
  `test_P1_09_teacher.py`, волна 2).
- `python -m practice_kit validate practice-kit/skeletons/p1-clt-delta --strict` → OK.
- nbconvert: `python -m nbconvert --to html --output-dir .course-tools/work/p109/nbc --output w1
  .course-tools/work/p109/w1/practice.ipynb` → rc 0, HTML 1 325 700 байт: `<table` 14, `<img` 5,
  `<details` 5, `<pre` 24. Фрагмент критериального `<details>`:

  ```html
  <details> <summary>Что нужно было сделать</summary> <table> <thead> <tr> <th>Критерий</th>
  <th>Что нужно было сделать</th> </tr> </thead> <tbody> <tr>
  <td><strong>Выбор подхода и основание</strong></td>
  <td>• названы правила очистки, симметричные группам и опирающиеся на признаки до воздействия<br/>
  • определены население — назначенные новые посетители и единица анализа — посетитель<br/>
  • обосновано, почему заказы — не независимые наблюдения</td> </tr> … (4 строки тела)
  ```

- `python site/build_site.py` → rc 0.

## Расхождения спеки/брифа (как решено)

1. **`ratio_effect` в блоке.** §4.7.3: «в волне 1 остаётся в блоке (K1 его ещё вызывает), волна 2
   удаляет» — так и сделано (типизирован, докстринг). Из-за этого `test_preamble_block_mode_composition`
   не утверждает его отсутствие (в брифе список «не содержит» включал `ratio_effect`); после волны 2
   (удаление `ratio_effect`) условие станет верным. В тесте это отмечено комментарием.
2. **numbers sha** — см. выше: меняется из-за `cell`; lead подтвердил.
3. **`tests/test_P1_05_kit.py`** — бриф говорил «без правок», но новый блок удаляет
   `_format_number_v1` и делает `ratio_effect` типизированным, а старый тест требовал
   `_format_number_v1` в преамбуле; тест обновлён (см. п. 4).
4. **`P1_TOOLS_MODE`/`P1_DF_RESULT`** — в волне 1 оба `legacy`/`allow` (бриф: «не включать»);
   `_assemble_v4` передаёт `df_result` явно через `P1_DF_RESULT` (волна 2 меняет одну константу).
5. `refs.toml` и ячейка `tools-doc` (F-1) — волна 2 (в волне 1 только механизм fenced-исключения).

## xfail, оставленные волне 2 (`tests/test_P1_09_teacher.py`)

`test_i1_theory_on_place`, `test_i3_no_execute_result_and_tables_html`, `test_i4_summaries_plain_language`,
`test_i5_no_notes`, `test_i6_k2_grid_2x3`, `test_i7_k3_cumulative`, `test_i9_old_keys_unchanged`,
`test_i10_refs`, `test_i12_numbers_count`, `test_i13_nbconvert`, `test_i14_stop_phrases`.

## Файлы коммита

`practice-kit/kit/tools.py`, `practice-kit/kit/build.py`, `practice-kit/README.md`,
`practice-kit/reviews/p1-clt-delta-ecom@1.json`, `tests/p1_02_baseline.py`,
`tests/test_P1_02_kit_seed.py`, `tests/test_P1_05_kit.py`, `tests/test_P1_07_teacher.py`,
`tests/test_P1_08_teacher.py`, `tests/test_P1_09_kit.py` (новый), `tests/test_P1_09_tools.py` (новый),
`tests/test_P1_09_teacher.py` (новый), `reports/coder-P1-09-1.md`.

Не входят: контент кейса (волна 2) — `rubrics/*`, тексты, эталоны, check, NUMBERS, `refs.toml`,
`templates.toml`, `blocks.json`, `skeleton.toml`; student не тронут. `tools.py` выше маркера P1-05 и
`PREAMBLE_HEAD`/`PREAMBLE_TAIL` не изменены.
