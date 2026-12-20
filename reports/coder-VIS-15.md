# Coder VIS-15 — ре-бейзлайн латентных красных полного набора

Дата: 2026-12-20. Спека: `specs/VIS-15.md`. База сравнения: `aa858c0` (коммит регистрации VIS-15);
спека добавлена в `a7a71cd`. Реализация — коммит `VIS-15: …` (см. `git log -1`).

## Что сделано (Т.1–Т.6)

- **Т.1 B04/Q11/Q16.** `tests/test_B04.py`: `T2_ABS_CELL04` 81 → **78** с комментарием (81 − 3 после VIS-08a:
  сняты `wpgH-4J28ndK` #14, #35, `TUvTnG90daBO` #73; индекс раздела 04 — 76, code — 77, markdown — 78).
  `tests/test_Q11.py`: докстринг INV-7, `assert b04.T2_ABS_CELL04 == 78`, комментарии/сообщения «индекс из карты
  (`b04.T2_ABS_CELL04` = 78)». `Q11_UNCONFIRMED` остаётся `{}`; `num_explained` не менялся. `tests/test_Q16.py`
  не менялся.
- **Т.2 B14a (вариант (б)).** `tests/test_B14a.py::test_inv_5_site_details_before_hide_input`: проверка
  «`# @title` not in text» заменена на сравнение блока ` ```python ` из `<details>` с source code-ячейки,
  из которого удалена только ведущая строка `# @title` (если она первая; `lstrip().startswith("# @title")`);
  `# @title` в другой позиции сохраняется. Ноутбуки и `site/build_site.py` не менялись.
- **Т.3 ENV-06/ENV-16.** `tests/test_ENV06.py`: история групп (54/120 → 55/122 → 56/124 → **55/122 после VIS-08a**),
  `assert total_groups == 55`, `assert total_cells == 122`; синтетика: `fragment`/`slide` в чтении игнорируются
  (VIS-09c/VIS-83) → одна группа `[0, 1, 2]`; новый кейс границы слайда: `code`, `_md("## Заголовок")`, `code`
  → `groups == []` и разные `slide`.
- **Т.4 `tests/test_VIS15.py` (новый).** VIS-139 (индекс/карта/факт + детекторы: сдвиг индекса 77/79, снятие
  `abs`, подмена числа в markdown 78 и в абзацах VIS-08a, подмена anchor Q16), VIS-140 (правило `details` = source
  минус ведущая `# @title` на 02/05/10/12 + детекторы подмены копии), VIS-141 (ENV-16: бандл и независимый
  пересчёт 55/122, группы 02 `[83,84,85]` и 04 `[64,65]`, литералы ENV-06, синтетика/детекторы, удаление
  code-ячейки л02 меняет пару), VIS-142 (`ALLOWED_RX` +5, счётчики 13/19, разрешённые узлы 09e/09f/135/136 и
  B04/Q11/B14a/ENV06, неизменность прочих тестов и замороженных областей, границы окна `VIS-15:` и синтетическая
  история). Без импорта тяжёлых агрегаторов, без вложенных pytest-подпроцессов, сборка — через `built_site`.
- **Т.5 `tests/test_ENV01.py` + ре-бейзлайн.** Добавлены 4 строки к уже добавленной в `a7a71cd`
  `^specs/VIS-15\.md$` (итого +5 от `aa858c0`; +13/-0 от `7edd436`, +19/-0 от `8ebcf37`), без комментариев.
  Синхронно обновлены только allowlist-счётчики/списки: `tests/test_VIS09e.py::_env01_guard_problems`
  (локальные `vis15_rx`/`vis15_extras`, ветки 13/0 и 19/0), `tests/test_VIS09f.py` VIS-134 (комментарий и
  `(14, 0)` → `(19, 0)`), `tests/test_VIS135.py` (`_env01_problems`: 5 шаблонов VIS-15 и 13/0;
  `_vis09e_rebaseline_problems`: токены `(13, 0)`, `(19, 0)`; `_vis09f_rebaseline_problems`: ожидаемый
  комментарий и `(19, 0)`; детекторы `(14, 0)` → `(19, 0)`), `tests/test_VIS136.py` (`_env01_problems`:
  13/0 и 19/0; литерал `(19, 0)` в `test_inv_vis138_boundaries_and_guards`).
- **Т.6 `tests/README.md`.** Строка 312: текущий индекс Q11 T2 — **78** (VIS-15; до VIS-08a — 81, до V6 — 80);
  в «Историю правок» добавлена запись VIS-15 (после VIS-136).

## Факты (получены кодом/разведкой на рабочем дереве)

- 04: всего 85 ячеек; раздел «Позиция курса по guardrail-метрикам» — ячейки 76 (markdown-заголовок),
  77 (code `ni_n_per_group`), 78 (markdown с числами); `factual index` опорной фразы `\Delta_1/\delta = -0.25`
  = 78; `Q11_T2_DERIVATIONS` = 3 ключа `("04", 78, {0.25,0.50,0.75}) -> ("id","abs")`; `_t2_actual() == set()`,
  `Q11_UNCONFIRMED == {}`, `num_explained.errors("04") == []` (EXPLAINED — 3 записи); шесть абзацев VIS-08a в 04
  подтверждены выводами названных code-ячеек (unconfirmed = []).
- `b14-plot`: 02 — 36 строк, `# @title Код графика` на 16-й строке (первая — `import sys`); 05 — то же (16-я);
  10 — 26 строк, `# @title` первая; 12 — 31 строка, `# @title` первая. `plot_effects` есть только в 02/05
  (в 10 — `plot_futility`, в 12 — `plot_cluster_effects`); в `<details>` 02/05 встроенный `# @title` сохранён,
  в 10/12 ведущая директива удалена.
- ENV-16: по корпусу **55 групп / 122 ячейки** (бандл и независимый пересчёт `env.build_lesson_data` по 24
  ноутбукам совпадают); группы л02 `[83, 84, 85]`, л04 `[64, 65]`; остальные занятия — как в спеке.
  Синтетика: три code подряд → `[0,1,2]`; `fragment`/`slide` → `[0,1,2]`; `## Заголовок` между code → 0 групп
  и разные `slide`; md-не-заголовок / solution / hide-input → 0 групп; удаление ячейки 84 л02 даёт (55, 121).
- `test_ENV01.py`: от `aa858c0` ровно +5/-0; от `7edd436` — 13/0; от `8ebcf37` — 19/0; `^tests/test_Q11\.py$`,
  `^tests/test_VIS15\.py$`, отчёты/циклы VIS-15 — по одному разу.

## Границы

Затронуты только разрешённые пути: `tests/test_B04.py`, `tests/test_Q11.py`, `tests/test_B14a.py`,
`tests/test_ENV06.py`, `tests/test_VIS15.py` (новый), `tests/test_ENV01.py`, `tests/test_VIS09e.py`,
`tests/test_VIS09f.py`, `tests/test_VIS135.py`, `tests/test_VIS136.py`, `tests/README.md`,
`reports/coder-VIS-15.md`. Ноутбуки, `figures/**`, `site/**`, `env/**`, `design/**`, `course_viz/**`,
`test_Q16.py`, агрегаторы (`test_B17a/b`, `test_B17site`, `test_B18`, `test_B30`, `test_B06a`, `test_Q07`),
`docs/PROGRESS.md`, `IMPROVEMENT-BACKLOG.md`, ADR не изменялись.

## Расхождения со спекой (честно)

- В VIS-140 спека говорит «`plot_effects` есть» для страниц 10/12, но в `b14-plot` 10 и 12 функции называются
  `plot_futility` и `plot_cluster_effects` (строки `plot_effects` в этих ноутбуках нет). Проверка `plot_effects`
  поэтому выполняется для 02/05 (где он действительно есть); страницы 10/12 опознаются по `metadata.id ==
  "b14-plot"` + тег `hide-input`, сравнение копии идёт по всей source, `<details>` в начале проверяется на всех
  четырёх страницах.
- В VIS-139 «подмена цифры в копии абзаца»: один из шести абзацев VIS-08a в 04 («Столбики — доля ложных
  открытий среди отвергнутых») не содержит цифр. Детектор проверяет подмену цифры во всех абзацах, где цифры
  есть (5 из 6), и требует не менее 5 проверенных; подтверждение чисел проверяется для всех шести.
- В VIS-142 (б) спека называет узел `fn:test_inv_134_boundary_task_diff_and_frozen_corpus`, фактическое имя
  функции в `tests/test_VIS09f.py` — `test_inv_vis134_boundary_task_diff_and_frozen_corpus`; в ограничениях
  использовано фактическое имя.

## Прогоны

Логи: `%TEMP%\vis15-target.log`, `%TEMP%\vis15-aggregators.log`. Коммит `8dfd6bb` (до аменда отчёта).

- **Целевой Docker-блок** (после коммита; к списку задачи добавлен `tests/test_B14b.py` из критерия 1 спеки):
  `docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS15.py tests/test_B04.py tests/test_Q11.py tests/test_Q16.py tests/test_B14a.py tests/test_B14b.py tests/test_ENV06.py tests/test_VIS09e.py tests/test_VIS09f.py tests/test_VIS135.py tests/test_VIS136.py tests/test_ENV01.py -q -m "not slow" -p no:cacheprovider -rfEs`
  → `242 passed, 20 skipped, 7 deselected in 575.08s (0:09:35)` (скипы — headless-браузер, ожидаемо).
- **Агрегаторы B-трека**:
  `docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_B17a.py tests/test_B17b.py tests/test_B17site.py tests/test_B18.py tests/test_B30.py tests/test_B06a.py tests/test_Q07.py -q -m "not slow" -p no:cacheprovider -rfEs`
  → `278 passed, 12 deselected, 32 warnings in 3433.96s (0:57:13)` (предупреждения — `test_Q07` о «Бонферрони» вне Q07).
- **Нативно после Docker**: `$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe site\build_site.py`
  → rc 0, `env: lessons 24, slides 513`; `design\build_tokens.py --check`
  → rc 0, `design/tokens.json: OK`.

