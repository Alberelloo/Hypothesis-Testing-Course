# ENV-60-fix — часы экспорта читки из канона PLAN.md (отчёт кодера)

Задача: после ENV-60 (паспорт `> **Курс:**` убран из README занятий) `python -m practice_kit export` падал с
`ОШИБКА ЭКСПОРТА 01: в паспорте README нет «**Время:** <число> ч»` (reports/coder-ENV-60.md §6.2). Ветка
`autonomous-merged`, база `0f97377`. Границы: `tests/test_ENV01.py`, `1. …/**`, `env/**`, `site/**`,
`practice-kit/skeletons/**`, `practice-kit/cases/**`, `ai-track/**`, константы часов — не тронуты.

## 1. Что изменено

### `practice-kit/kit/export.py`

- **Источник часов и опор — PLAN.md.** Новые `_plan_lessons(text)` → `{id: (hours, [id опор])}` и `_plan_item(plan, lid)`:
  разбираются строки Курса I `| I.NN |` (6 ячеек, «Время» — 5-я) и `| I.ПN |` (7 ячеек, «Время» — 4-я, «Опирается на» — 5-я,
  токены `I.<id>`); `PLAN_ROW_RX` не матчит `| II.xx |` (Курс II). Время — число > 0, кратное 1.5; `3` → `3` (int), как раньше.
  `_passport(readme_bytes, lid)`, `HOURS_RX`, `DEPS_RX`, `LESSON_ID_RX` удалены (читали паспорт README).
- **Понятные ошибки** (`ExportError`, id занятия в тексте): нет строки `| I.<id> |` в PLAN.md — «часы занятия неизвестны»;
  в строке нет числа в «Время»; время не кратно 1.5; неверное число ячеек; опора не `I.<id>`; строка повторяется;
  PLAN.md не UTF-8. Разминки (`bank`) часов не имеют — строк в PLAN.md у них нет, `BANK_ITEM_KEYS` без `hours` как было.
- **Воспроизводимость:** `PLAN.md` добавлен в `read_paths` проверки `git status` (экспорт его читает — изменённый PLAN.md
  → отказ, как для остальных исходников). В repo-режиме стенда `export()` не вызывается (только `verify`), PLAN.md
  там не читается — аудит открытых путей ENV-163 не затронут.
- `verify`: текст ошибки `hours` → «время занятия (PLAN.md, колонка «Время») — число ≥ 1, кратное 1.5» (правило то же).
- Докстринги/комментарии: модульный (состав читки, `hours`), `ITEM_KEYS`, `_readme`, `_practices_readme`, `_strip_passport`
  (предохранитель: паспорта в исходнике нет, снимок = исходник), блок `docs` в `export()`, «опора … из PLAN.md».

### Тесты (без ослабления инвариантов)

| Файл | Правка |
|---|---|
| `tests/test_ENV60.py` | `test_env60_6_export_hours_equal_canon`: снят строгий `xfail` — `_plan_lessons`/`_plan_item` дают 24 занятия = `hours_canon.HOURS` = строка PLAN.md, опоры практик = `DEPS`; в README занятий `**Время:**` нет (не источник). Новый `test_env60_6_export_detects_broken_plan_rows[01,02,П1,П7]`: нет строки / «—» в «Время» / «2» / лишняя ячейка / опора `II.03` → `ExportError` с id занятия; строка удалена → `_plan_item` отказывает, в разборе 23 занятия |
| `tests/test_ENV56b.py` | `test_env56b_reader_links_and_strip_passport`: тесты `_passport` заменены на `_plan_lessons`/`_plan_item` (чистые данные: строки Курса I, `II.01` игнорируется, нет строки / «—» / «2» → отказ). `test_env171_no_passport_in_reader_readmes`: раньше требовал «в исходнике ровно одна строка паспорта» — после ENV-60 это ложь; теперь: паспорта нет ни в исходнике, ни в снимке, снимок лекции = источник байт в байт; паспорт, дописанный в снимок, — verify красный (как было) |
| `tests/test_ENV34e.py` | `test_env164_composition_matches_source`: то же (снимок = источник, `_strip_passport` — тождество, паспорта в исходнике нет) вместо «ровно одна строка паспорта»; докстринг/комментарии — PLAN.md |

`test_ENV34e_b.py`, `test_ENV01.py` не правились (см. §3).

## 2. Проверки

| Прогон | Где | Результат |
|---|---|---|
| `python -m practice_kit export --out /tmp/reader` из чистого клона HEAD (`git clone` → `git status` чист), дерево `336dccc` | Docker `course-tests:latest` (Python 3.12.16), `--network none` | **rc 0**: `OK /tmp/reader — предметов 33, файлов 1646, практик 7, коммит 336dccce216f` (+ `ИНФО фигуры практик…`); состав = ENV-59 (33/1646) |
| `python -m practice_kit verify /tmp/reader` | Docker | **rc 0**: `OK — предметов 33, файлов 1646 (лекций 17, практик 7, разминок 9)` |
| `export.json`: `items[].hours` | Docker, скрипт по манифесту | 24 занятия: `01 1.5, 02 3, 03 1.5, 04 1.5, 05 3, 06–11 1.5, 12 3, 13–16 1.5, 17 3, П1 1.5, П2 1.5, П3 3, П4 3, П5 1.5, П6 1.5, П7 3`; сумма 46.5; у 9 разминок ключа `hours` нет — те же значения, что и до ENV-60 (`hours_canon.HOURS`) |
| `pytest tests/test_ENV60.py tests/test_ENV56b.py tests/test_ENV34e.py tests/test_ENV34e_b.py tests/test_ENV01.py -q -m "not slow" -rfE` (репозиторий в `/work`, полная история; дерево `336dccc` + чужая незакоммиченная правка `reports/coder-ENV-60.md`) | Docker, `--network none` | **172 passed, 2 failed, 1 xfailed, 1 deselected in 857.57s** (`reports-local/_env60fix/pytest-docker.log`). Зелёные: `test_ENV60.py` (снят `xfail` ENV-60-6 — 5 новых/обновлённых тестов часов экспорта), `test_ENV56b.py` (23, включая экспорт из клона: `hours` = канон, `verify`, стенд `--source repo`), `test_ENV34e.py` (экспорт, схема, ENV-164 состав, 11 детекторов verify), `test_ENV34e_b.py` кроме одного (см. §3.1), `test_ENV01.py` кроме одного (§3.2). xfail — строгий `test_env60_5_lectoriy_hours_equal_canon` («Лекторий» source, `env/**`); deselected — slow `test_env160_export_is_reproducible` |
| `python site/build_site.py` (source) из клона HEAD | Docker | **rc 0**: `lessons: 24`, `playbook pages: 5`, `bank pages: 9`, `env: lessons 24, slides 494` |
| `python site/build_site.py --source repo --reader <экспорт>` (диагностика §3.1) | Docker | **rc 0**, `lessons: 24`, `env: lessons 24, slides 492`; манифест «Лектория»: `hours` 24/24 = канон (source-режим того же дерева: `hours: null` ×24) |

Не прогнано: медленный `test_env160_export_is_reproducible` (два экспорта байт в байт; недетерминированного в экспорт не добавлено — PLAN.md читается как отслеживаемый исходник и входит в проверку `git status`); полный набор `tests/`.

## 3. Вне зоны / на что обратить внимание

1. `tests/test_ENV34e_b.py::test_env163_bundle_matches_source_for_same_materials` — **красный не из-за экспорта**: падает на строке 194 (`lec_src == lec_repo`), до сверки часов. Причина — `env/build.py::_lesson_hours` (source-режим) читал паспорт README, после ENV-60 даёт `hours: None` ×24, а repo-режим теперь берёт часы из `export.json` = канон; поэтому в 16 из 24 `env/data/<слаг>.json` repo-сборка отличается от source ровно ключом `"subtitle": "Лекция · 1.5 ч"` (диагностика `reports-local/_env60fix/bundle-diff-docker.log`: diff `data/l14.json` — 8 строк, единственное изменение `subtitle`). Это тот же разлом, что §6.1 reports/coder-ENV-60.md (строгий `xfail` `test_env60_5_lectoriy_hours_equal_canon`); правка — fallback на PLAN.md в `env/**`, отдельная задача. Тест не подгонялся.
2. `tests/test_ENV01.py::ALLOWED_RX` не правился (вне границ): `test_ENV01E_diff_within_whitelist` красен ровно на
   `reports/coder-ENV-60-fix.md` — нужна строка `r"^reports/coder-ENV-60-fix\.md$"`; `practice-kit/**`, `tests/test_ENV60.py`,
   `tests/test_ENV56b.py`, `tests/test_ENV34e*.py` уже закрыты (в прогоне — единственный красный `test_ENV01.py`).
3. `practice-kit/README.md` §«Репозиторий читки» (строки 70, 78: «время — из паспортов исходника») не правился — путь вне
   границ; формулировка устарела, источник теперь PLAN.md.
4. `practices/README.md` и корневой `README.md` читки формируются из тех же часов/опор, что и раньше (1.5/3 ч, DEPS П1–П7),
   поэтому байты экспорта относительно ENV-59 меняются только `source.commit`/`kit_sha256` (export.py входит в kit_sha256).
5. Чужая незакоммиченная правка `reports/coder-ENV-60.md` (ведущий заполняет `{{LEAD}}`) в коммит не индексировалась.
6. Хеш коммита — в ответе ведущему (отчёт входит в коммит; после прогонов коммит дополнен результатами через `--amend`,
   код и тесты между прогонами и amend не менялись).
