# ENV-08b-fix — хвосты после ревизии 3 спеки: имена тестов, сверка `prole`, README (отчёт кодера)

Дата: 2026-12-12. Ветка `autonomous-merged`, HEAD на начало работы `12b43e8` (ревизия 3 `specs/ENV-08.md`).
Предмет — «Остаток по именам» спеки (L294: детекторы → `test_env126_…`, в тест исходников и headless-тест
внести недостающие номера) и незакрытая часть ENV-113 «*Данные:* `phase`/`prole` ячеек `data/<slug>.json` равны
`cell_phase`/`cell_prole` `analyze_practice`»: тест сверял только `phase`.

**Границы.** Изменены ровно четыре файла: `tests/test_ENV08b.py`, `tests/README.md`, `env/README.md`, этот отчёт.
Не тронуты: ноутбуки, `env/js/**`, `specs/**`, `figures/**`, `site/build_site.py`, `ai-track/**`, часы,
`env/build.py`, `env/practice.py`, отчёты тестера и ревьюера (все четыре пути входят в белый список ENV-01 E —
`^tests/test_ENV08b\.py$`, `^env/`, `^tests/README\.md$`, `^reports/.*ENV-08.*\.md$`; проверено прогоном `ALLOWED_RX`).

## 1. Имена тестов — по ревизии 3 спеки

Проверки не менялись: правка — только строки `def`, docstring функций и модуля, один комментарий.
`pytest --collect-only -q tests/test_ENV08b.py` → 6 тестов с именами из таблицы.

| Было (`a890c9b`) | Стало | Инварианты |
|---|---|---|
| `test_env114_env115_detector_is_red_without_browser` | `test_env126_detector_is_red_without_browser` | ENV-126 |
| `test_env114_headless_detector_is_red_on_regressed_stand` | `test_env126_headless_detector_is_red_on_regressed_stand` | ENV-126 |
| `test_env113_env115_env116_sources_gate_practice_mode_in_render` | `test_env113_env114_env115_env116_env124_sources_gate_practice_mode_in_render` | общая посылка; ENV-113, 114, 115, 116, 124 — исходники |
| `test_env113_env114_env115_env116_env117_headless_practice_hides_solutions_and_marks_self_work` | `test_env113_env114_env115_env116_env117_env124_env125_headless_practice_hides_solutions_and_marks_self_work` | ENV-113…117, 124, 125 — DOM |

Не менялись: `test_env113_practice_mode_follows_metadata_practice`, `test_env114_headless_solution_media_stay_hidden_until_revealed`
(оба начинаются с ID инварианта; в «Остатке по именам» спеки не названы).

Внесённые номера — только у проверок, которые **уже были внутри теста** (сверено по строкам файла после правки):

| Номер | Проверка внутри теста | Строки |
|---|---|---|
| ENV-124, исходники | `assert "if (practice && practiceSolutionCell(cell)) continue;" in fn(rjs, "function buildToc(data)")` — `buildToc` пропускает ячейки решения | 439 |
| ENV-114, исходники | «что скрыто»: `PRACTICE_SOLUTION_ROLES = ['solution', 'check', 'discussion']` и `practiceSolutionCell` — роль или тег `solution` | 445–446 |
| ENV-124, DOM | в `practice_problems`: `toc_ids & hidden` → «заголовки решения в оглавлении: …»; headless-тест требует пустого списка проблем | 221–223 → 532 |
| ENV-125, DOM | `for slug in ("l01", "p1")`: `lecture_problems(facts, slug, with_solutions=True) == []`, прежние `<details class="solution">` на месте, код на странице есть | 590–595 |

Docstring модуля: карта номеров приведена к ревизии 3 (ENV-113…117 по решению формана, новые ENV-124/125/126),
убран устаревший абзац «до ревизии 3 имена детекторов несут ENV-114/ENV-115».

## 2. Добавлен assert `prole` ↔ `cell_prole` (ENV-113)

`test_env113_practice_mode_follows_metadata_practice`, цикл по всем размеченным практикам манифеста (сейчас — П5):

```python
assert [c.get("phase") for c in data["cells"]] == analysis["cell_phase"]            # было
assert [c.get("prole") for c in data["cells"]] == analysis["cell_prole"], \
    "prole ячеек данных бандла расходится с cell_prole analyze_practice"            # добавлено
```

Факт на собранном бандле (свой скрипт: `analyze_practice(practice.ipynb П5)` против `site_build/env/data/p5.json`):
размеченных практик в манифесте — ровно `['p5']`; ячеек в данных 47 = ячеек в ноутбуке 47 = длина `cell_phase`/`cell_prole`;
`phase == cell_phase` — True, `prole == cell_prole` — True; роли: `None` 6 (открыватели), `task` 11, `starter` 6,
`solution` 8, `check` 7, `discussion` 9. Проверка не пустая — на подмене роли в одной ячейке равенство ломается:
`solution → task` (ячейка 6), `None → task` у открывателя (ячейка 0), `starter → None` (ячейка 5) — во всех трёх случаях False.

## 3. README

- `env/README.md` L195: «Проверки — `tests/test_ENV08b.py` (ENV-113…117)» → «(ENV-113…117, 124…126)». Остальное не менялось;
  ссылка L172 на `test_env113_practice_mode_follows_metadata_practice` остаётся верной (имя не менялось).
- `tests/README.md`: в «Историю правок» добавлена одна запись (конец файла) — что переименовано, какие номера и почему
  внесены в имена, «проверки не удалялись», число assert'ов до/после.

## 4. Число проверок (подсчёт `^\s*assert ` по файлу; «до» — `git show HEAD:tests/test_ENV08b.py`, `12b43e8`)

| | Тестов | assert'ов всего | в теле тестов | вне тестов (хелпер `_open`) |
|---|---|---|---|---|
| до (`a890c9b`/`12b43e8`) | 6 | **88** | 86 | 2 |
| после переименования | 6 | **88** | 86 | 2 |
| после добавления assert `prole` | 6 | **89** | 87 | 2 |

По тестам, до → после: `…practice_mode_follows_metadata_practice` 8 → **9**; тест исходников 20 → 20;
детектор без браузера 9 → 9; headless 32 → 32; детектор на стенде 5 → 5; медиа 12 → 12.
Сверка множеств строк: удалённых assert'ов — **0**, изменённых — **0** (ни одна прежняя строка `assert` не пропала из файла),
добавленных — **1**. Проверки не ослаблены и не сужены.

## 5. Прогоны

| Прогон | Команда | Результат |
|---|---|---|
| Хост, Chrome (`.venv-tests`, Python 3.13.3) | `python -m pytest tests/test_ENV08b.py -q` | **6 passed in 17.21s**, rc 0 (браузерные не skipped) |
| Docker `course-tests:latest` (`b42878a2ac65`), набор формана | `python -m pytest tests/test_ENV01.py tests/test_ENV08.py tests/test_ENV08b.py tests/test_ENV26.py -q -m "not slow"` | **49 passed, 4 skipped, 2 deselected in 58.14s**, rc 0 (skip — 4 браузерных: в образе нет Chrome) |
| Коллекция имён | `pytest tests/test_ENV08b.py --collect-only -q` | 6 tests collected |
| Сборка | `python site/build_site.py` | **rc 0**, `env: lessons 24, slides 494` |

Оба прогона — на итоговом `tests/test_ENV08b.py` (sha256 ниже). После запуска Docker менялся только `tests/README.md`
(документация; тестами не читается) и дописывался этот отчёт; повторный прогон того же набора после коммита — в ответе ведущему.

## 6. Хеши

- HEAD на начало: `12b43e853bc52664789a7656f527348281e0b8b0`.
- `tests/test_ENV08b.py` до: `b8f604ba2e72d6b6961d63b2acc65c5ad71241cdf99a5a430093f3c7a14fe298`; после:
  `0bb1fbc2afa7b88154fc387586c2b006885e9eb89cf86cc3aa9c8d0a295148ce`.
- `env/README.md`: `28a899b50e5ccf0903f968aa920ac2db9cd1ab652eb06ac591c6b899715ce151`.
- `tests/README.md`: `ac7fe0c30de92baf2544116b9215f27b2273fe0399c4c3f6680ecc1ad862b52f`.
- Концы строк не смешаны: `tests/test_ENV08b.py` — CRLF (674 строки, как в индексе), оба README — LF.

## 7. Наблюдения — не правились (вне границы задачи)

1. **ENV-124: красный случай детектора не покрыт тестом.** Спека для ENV-124 называет детектор ENV-126 с сообщением
   «заголовки решения в оглавлении: […]», ветвь в `practice_problems` есть (L221–223), но ни в безбраузерном, ни в стендовом
   тесте детектора нет снимка, где ячейка решения попала в `toc` (в базовом `facts()` — `["cell-0 Условие"]`).
   Зелёная сторона закрыта (исходники L439, DOM через `practice_problems` в headless-тесте). Кандидат тестеру: 2 строки
   (`facts(toc=["cell-0 Условие", "cell-2 Ответ"])` → «заголовки решения в оглавлении: [2]»).
2. **`specs/ENV-08.md`** (вне моих границ): таблица «тест → инварианты» (L285–292) приводит имена на `a890c9b` — теперь
   четыре из них устарели; «Остаток по именам» (L294) этой правкой закрыт. Архитектору — отметить в следующей ревизии.
3. **`IMPROVEMENT-BACKLOG.md` L1316** («занести в `tests/README.md`») — запись добавлена; статус — за форманом.
4. Отчёты `tester-ENV-08b.md` и `reviewer-ENV-08b.md` приводят прежние имена — это фиксация состояния на момент гейта,
   их править не нужно.

## 8. Чего не проверено

- Визуально ничего не смотрел: правка не касается UI (`env/js/**`, CSS не менялись), браузерные проверки — те же тесты.
- Полный быстрый набор и slow-набор не запускались — только наборы из п. 5 (по условию задачи).
