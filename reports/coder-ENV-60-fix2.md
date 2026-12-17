# ENV-60-fix2 — часы занятий стенда из канона PLAN.md (отчёт кодера)

Задача: после ENV-60 (паспорт `> **Курс:**` убран из README занятий) `env/build.py::_lesson_hours` в source-режиме
читал паспорт, которого больше нет, → `hours: null` ×24 в `env/manifest.json` («Лекторий» без часов), из-за чего
16 из 24 `env/data/*.json` расходились между source- и repo-сборкой ключом `"subtitle": "Лекция · 1.5 ч"`
(красный `test_ENV34e_b::test_env163_bundle_matches_source_for_same_materials`, reports/coder-ENV-60-fix.md §3.1)
и стоял строгий `xfail test_env60_5_lectoriy_hours_equal_canon` (reports/coder-ENV-60.md §6.1). Ветка
`autonomous-merged`, база `b25a193`. Границы: `tests/test_ENV01.py`, `1. …/**`, `practice-kit/**`, `site/**`,
`figures/**`, `ai-track/**`, константы часов — не тронуты.

## 1. Что изменено

### `env/build.py`

- **Источник часов source-режима — канон PLAN.md.** Новая `_plan_hours(lesson)`: часы — колонка «Время» строки
  `| I.<id> |` (`id` занятия после точки: `01`…`17`, `П1`…`П7`). Разбор — **общая функция кита**
  `practice-kit/kit/export.py::_plan_lessons` (ENV-60-fix), а не вторая копия парсера: те же детекторы (нет числа
  в «Время», время не кратно 1.5, неверное число ячеек, опора не `I.<id>`, строка повторяется) и то же представление
  (`3` int, `1.5` float), что экспорт кладёт в `items[].hours` — часы source- и repo-сборки совпадают вплоть до типа.
- **Импорт кита из env проверен и допустим:** `practice-kit/kit/export.py` — код стенда: входит в sparse-checkout
  `pages.yml` (`site/`, `env/`, `practice-kit/kit/`; `tests/test_ENV53.py::STAND_CODE` — то же множество), копируется
  в копию кода стенда (`test_ENV34e_b::_copy_stand_code`), только stdlib, импорт без побочных эффектов (константы,
  `if __name__ == "__main__"`). Загрузка ленивая (importlib, как `site/build_site.py` делает для verify) и только
  когда часы не найдены раньше: в режиме repo часы приходят из `export.json` (`Lesson.hours`), `_plan_hours` не
  вызывается, PLAN.md не открывается — аудит открытых путей ENV-163 не затронут.
- Цепочка часов в `_build_lesson`: `Lesson.hours` (repo, export.json) → `_lesson_hours` (паспорт README; в исходнике
  его нет — остаётся для синтетических занятий тестов ENV-01/13/40, курс 9) → `_plan_hours` (source, канон).
  PLAN.md читается один раз за процесс (`_PLAN`). Битая строка PLAN.md — `BuildError` с текстом парсера
  (`PLAN.md: строка «| I.<id> |»: …`) и id занятия, как `ExportError` у экспорта; нет PLAN.md / export.py — тоже
  `BuildError`. Строки занятия в PLAN.md нет (занятие вне Курса I) — None, как раньше.
- Докстринги: модульный (часы source-режима — канон), `_lesson_hours`. `PASSPORT_TIME` сохранён.

### `tests/test_ENV60.py` (инварианты не ослаблены)

- `test_env60_5_lectoriy_hours_equal_canon`: снят строгий `xfail`; добавлено — каждый `"subtitle"` слайдов
  `env/data/<slug>.json` равен «<Лекция|Практика> · <часы канона> ч» и хотя бы у одного занятия подпись есть
  (иначе проверка подписей пуста).
- Новый `test_env60_5_plan_hours_canon_and_detectors`: `_plan_hours` для 24 занятий = `hours_canon.HOURS` =
  `EXPORT._plan_item` (тот же разбор, что у экспорта); занятие `9.99` (нет строки `| I.99 |`) — None; битая строка
  `| I.02 |` («Время» = 2) → `BuildError` с `lesson == "1.05"` и текстом «не кратно 1.5».
- Докстринг модуля: описание ENV-60-5 обновлено.

`tests/test_ENV34e_b.py`, `tests/test_ENV56b.py`, `tests/test_ENV01.py` не правились (см. §4).

## 2. Часы до / после

| | до (HEAD `b25a193`, source) | после (source, рабочее дерево) | repo (`items[].hours`, не менялся) |
|---|---|---|---|
| `env/manifest.json` `hours` | `null` ×24 | 24/24 = канон, сумма 46.5: `01 1.5, 02 3, 03 1.5, 04 1.5, 05 3, 06–11 1.5, 12 3, 13–16 1.5, 17 3, П1 1.5, П2 1.5, П3 3, П4 3, П5 1.5, П6 1.5, П7 3` | то же |
| `env/data/*.json` `"subtitle"` | нет (слайд без часов) | 9 лекций (01, 02, 04, 06, 08, 10, 13, 14, 16): `Лекция · 1.5 ч` / `Лекция · 3 ч` | `data/l*.json` = source байт в байт (`test_env163_bundle_matches_source_for_same_materials`) |

«До» — диагностика reports/coder-ENV-60-fix.md §2–3.1 (source-режим того же дерева: `hours: null` ×24; `env/build.py`
последний раз менялся в ENV-56b `63413a7`, до ENV-60). «После» — вывод скрипта по `site_build/env/` хостовой сборки
(`reports-local/_env60fix2/chk_site.py`: `manifest hours == canon: True | null: 0 | sum: 46.5`, `data/*.json with
subtitle: 9 of 24`).

## 3. Прогоны

| Прогон | Где | Результат |
|---|---|---|
| `python site/build_site.py` (source) | хост, Python 3.13.3, рабочее дерево с правкой | **rc 0** (16 с): `lessons: 24`, `playbook pages: 5`, `bank pages: 9`, `env: lessons 24, slides 494` (`reports-local/_env60fix2/build-site-host.log`) |
| `pytest tests/test_ENV60.py tests/test_ENV34e_b.py tests/test_ENV56b.py tests/test_ENV57a.py tests/test_ENV01.py -q -m "not slow" -p no:cacheprovider -rfEs` (рабочее дерево с правкой; `site_build/` — хостовая сборка выше, её читает ENV-57a) | Docker `course-tests:latest`, `--network none` | **rc 0: 166 passed, 6 skipped in 646.61s (0:10:46)** (`reports-local/_env60fix2/pytest-docker.log`). Зелёные: `test_ENV60.py` (снят `xfail` ENV-60-5 + новый тест `_plan_hours`), `test_ENV34e_b.py` (`test_env163_bundle_matches_source_for_same_materials` — `data/l*.json` source = repo байт в байт, `hours` равны), `test_ENV56b.py`, `test_ENV57a.py`, `test_ENV01.py` (на некоммитнутом дереве; о белом списке после коммита — §4.1). Skip — 6 браузерных ENV-57a (в образе нет Chrome/Edge/Chromium; ENV-104 проверен структурно), окруженческие, как в прошлых отчётах |

Не прогнано: slow-тесты (`test_env160_export_is_reproducible` и прочие `-m slow`), полный набор `tests/`.

## 4. Вне зоны / на что обратить внимание

1. `tests/test_ENV01.py::ALLOWED_RX` не правился (вне границ): после коммита `test_ENV01E_diff_within_whitelist`
   красен ровно на `reports/coder-ENV-60-fix2.md` — нужна строка `r"^reports/coder-ENV-60-fix2\.md$"`
   (`env/`, `tests/test_ENV60.py` уже закрыты).
2. `site/build_site.py:62` — комментарий `None — паспорт README (env/build.py)` устарел: None теперь означает
   «режим source, часы из PLAN.md». Путь `site/**` вне границ.
3. Хеш коммита — в ответе ведущему (отчёт входит в коммит).
