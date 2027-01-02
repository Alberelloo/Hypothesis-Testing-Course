# L02-02d — отчёт кодера

**Спека:** `specs/L02-02d.md` v1.2 · **База:** `a2a05c66` (принятый c), ветка `l02-02`, worktree `.course-tools/work/l02-02`.
Только HTC; main/Teacher/student/Lectoria не менялись (синхронизация/merge — в L02-02z). Push не выполнялся.

## Что сделано

- **metadata.toc=false ровно у 9 id** (новые индексы): [32] `l02-delta-method`, [34] `pfZpt4kjjeJj`, [36] `rfatG62ejbxw`, [53] `OzbHpIzQUOvs`, [60] `A-r6XjYfUTiB`, [70] `JzbqcXGjUnYb`, [77] `ctYfLI8rUO9H`, [88] `qyv9t7hDUztC`, [93] `b14-func-md` — metadata `{"id": ..., "toc": false}`; у остальных 118 metadata не менялась; id/type/order/outputs/execution_count/структура — как c.
- **[32] `l02-delta-method`**: удалена ровно секция от `#### Где ошибаются` до `**Когда дельта-метод работает плохо:**`; target **len 9757**, sha256 **`ea2d66d39af9bd3e2c1189b9459975ed4cdc973e33f7c27955b3ca960c9fbdf7`**; 4 ATX в порядке «Сквозной пример…», «Эффект между группами», «Таблица «Когда какой метод»», «Условия применимости и проверка»; 8 display; «Когда…» + 3 bullet, «Условия применимости и проверка», «Рецепт.», «Главные выводы» сохранены; `delta-example` и 6 прочих refs-заголовков уникальны.
- **`env/build.py`**: `build_lesson_data` читает `metadata.toc` (default True) и добавляет `d['toc'] = False` только при точном `False`; `l02.json` содержит `"toc": false` ровно у 9 ячеек, у остальных поля нет. `schema_version=2` не менялся.
- **`env/js/read.js::buildToc`**: после проверки `type !== 'markdown'` добавлено `if (cell.toc === false) continue;`; `anchorHeadings`/`renderCellList`/CSS не менялись.
- **`tests/test_ENV40.py`**: `toc_entries` пропускает `cell.get("toc") is False`; в JS-тест добавлена проверка `assert "if (cell.toc === false) continue;" in build`.
- **`tests/l0201_registry.json`**: 127 cells; source_sha изменён только у [32] (`ea2d…`); metadata_sha изменён ровно у 9 id (`toc=false`); notebook_meta без изменений; `l0201_problems(nb)==[]`.
- **`tests/p106_registry.json`**: `changed` остаётся **54** (тот же список c); `cells[32]['sha256']` = target `ea2d…`; remaining sha как c; after 127/only_removed 46/before 173/slideshow 64/0/19/vis_ids/ids_after 127; reading 1752/502, l02 127/29; visible_sha `7c34b5a8…c172` пересчитан, slides_sha `ce4115b4…6821` не изменился (проверено); `numcheck_before["02"]` — фактический пересчёт **13 ключей** (без изменений относительно c; `PsZii5EdGQID` отсутствует).
- **Тесты L02**: `test_L02_01a…h`, `test_L02_02a/b/c` адаптированы к d (metadata permite 9 toc=false; source относительно BASE_D изменён только [32]; TOC 25; headless overflow ровно `{cell-32 955/874, cell-46 994/906}`; restored c-тексты/kept-current сохранены). Новый **`tests/test_L02_02d.py`** — INV-L02-02D-01…05.
- **`tests/test_P1_05_lecture.py`**: `SECTIONS` 11 пунктов (без «Где ошибаются»); `SHA256_BLOCK` = `ea2d…`; i3 допускает у [32] ровно `toc:false`; остальные проверки сохранены.
- **`tests/test_P1_07_lecture.py`**: `HEADINGS` 4 пункта (без «Где ошибаются»); [17] по-прежнему 3 `####`; total [32]+[17] = 7; normalized test доказывает, что отличие old base — ровно удалённая секция; i3 допускает `toc:false` у [32].
- **`tests/test_AI_core_untouched.py`**: только `P107_CELLS[("02","l02-delta-method")]` → `ea2d…`; `("02","PsZii5EdGQID")` hash b не менялся; `P107_BASE`/ключи/правила не менялись.
- `env/build.py`, `env/js/read.js`, `test_ENV40.py` — единственные изменения вне ноутбука/тестов/реестров; `practice-kit`, assets, README, refs.toml, другие лекции, P1_09_tools, Q17/B12a/Q09/B15a не менялись.

## Ожидаемые результаты

- L02_02d + L02_02c + L02_02b + L02_02a + L02_01a…h: **61 passed** (если фактическое число иное — все узлы зелёные).
- L02 + P1_04/05/07_lecture: **72 passed**; P1-стражи — фактически (baseline `P1_07_teacher::test_i2` сохраняется); AI-core — 16/1 baseline `test_inv_1_core_bytes_equal_base`; P1_06 fast — baseline 12/4; Q17 target — зелёный; ENV40/ENV06 — ENV40 зелёный, ENV06 baseline ENV22; ENV01 — только F7 workflow.
- build rc0 24/502; env-check 24/24; headless: DOM 124, 14 боксов (id c), 21 codeBlock, 34 katex, overflow ровно `{cell-32 955/874, cell-46 994/906}`, 5 таблиц, 2 интерактива, frames/ranges 0, **TOC 25** (после «Типы метрик» — «Матрица ошибок…», 9 скрытых пунктов отсутствуют, контент скрытых ячеек в DOM присутствует).

**Открытых вопросов нет.** Синхронизация и merge — в L02-02z; слой не влит в main/Teacher/student.
