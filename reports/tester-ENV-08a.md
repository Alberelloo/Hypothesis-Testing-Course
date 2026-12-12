# TESTER · ENV-08a — гейт по практикам и раздаче (П5)

**Вердикт: PASS.** Все инварианты спеки, относящиеся к 08a, подтверждены прогоном; красных тестов нет.
Найденных дефектов продукта — 0. Открытые пункты — процессные (ENV-70 без теста с ID) и зоны, которых
08a не касается (UI 08b-UI/08c, живая пара 08d).

- Дата: 2026-12-12 · ветка `autonomous-merged` · HEAD `b0d3c27` · рабочее дерево чистое.
- Объект: `env/practice.py`, `practice.ipynb` П5, `tests/test_ENV08.py`, `tests/test_B13_P5.py`, сборка `site/build_site.py`.
- Как проверялось: **только фактами** — прямой вызов `env/practice.py`, мутации ноутбука **в памяти** на временных
  копиях, прогон тестов и сборки в Docker (`course-tests:latest`). Формулировки отчётов кодера/ревьюера
  доказательством не служили.
- Код, тесты и ноутбуки не менялись. Скрипты и логи — `reports-local/tester-env08a/` (git-ignored):
  `gate.py` (30 проверок), `gate.log`, `plan.py`, `plan.txt`.

## 1. Сводка прогонов

| Прогон | Команда | Результат |
|---|---|---|
| Сборка сайта | `python site/build_site.py` (`SITE_BUILD_DIR` — временный) | **rc 0**; `lessons: 24`, `playbook pages: 5`, `bank pages: 9`, `env: lessons 24, slides 494` |
| Быстрый набор (Docker) | `pytest tests/test_ENV08.py tests/test_AI_12.py tests/test_B13_P5.py tests/test_ENV01.py -q -m "not slow"` | **93 passed, 7 deselected** in 128.02s — красных нет |
| Медленный (Docker, по одному) | `pytest tests/test_ENV08.py::test_ENV73_student_executes_to_first_checkpoint tests/test_ENV08.py::test_ENV29_part1_generator_reproducible -q` | **2 passed** in 8.94s |
| Скрипт гейта | `python reports-local/tester-env08a/gate.py` | **30/30 PASS**, FAIL: `[]` |

Классификация красных: **красных нет**, классифицировать нечего. Ни один тест не пришлось перезапускать.

## 2. Генерация student-версии — воспроизводимость

| Проверка | Метод | Результат |
|---|---|---|
| Два запуска CLI дают одинаковый файл | `python env/practice.py student <П5>/practice.ipynb --out <tmp>/run{1,2}` | rc 0 оба; `student: 29 ячеек, удалено 24, вставлено 6`; sha256 совпал |
| Прямой вызов `student_notebook` = CLI | `json.dumps(student, ensure_ascii=False, indent=1) + "\n"` в UTF-8 против файла CLI | байт-в-байт равны |
| Сборка даёт тот же файл | sha256 `site_build/env/handout/p5/practice.ipynb` | равен CLI |

sha256 student-ноутбука (все три источника совпали):
`668d94a8cb9edf60f26b11a4531e3696aadbd104a65ea939a38131fc63df50a2`.

## 3. Детекторы C.1/C.2 на искусственных утечках

Мутации — в памяти (`copy.deepcopy` ноутбука), прогон через `student_notebook(nb, key_dir=<П5>/data)`,
тот же путь, что зовёт сборка. Вывод скрипта приведён дословно (см. `reports-local/tester-env08a/gate.log`).

| Мутация (в оставляемой ячейке) | Ожидание | Факт |
|---|---|---|
| Контроль: без мутаций | ok | `ok, student 29 ячеек` |
| `cell-044`: «Стандартная ошибка оценки ICC ≈ 0.011198.» (число только из `truth.csv`) | `BuildError` + id | `утечка эталона: cell-044: число 0.011198 совпадает с эталоном 0.0111983` |
| `cell-041`: `<details><summary>Ответ</summary>…` | `BuildError` + id | `признак ответа в student: cell-041: <details> с <summary>Ответ` |
| `cell-027`: `print(naive, crse, agg)` (имена только в вырезанных) | `BuildError` + имена и ячейки | `имя в student не определено: cell-027: agg (определено только в вырезанных: cell-022); crse (…cell-022); naive (…cell-012)` |
| `cell-044`: «Итого p = 0.4836.» — **число в конце предложения** (правило ревизии 2) | `BuildError` + id | `утечка эталона: cell-044: число 0.4836 совпадает с эталоном 0.483591` |
| Данные условия в `cell-009`: `k = 40, α = 0.05, 19016. заказов; ALPHA = 0.05` | без ошибки | `ok, student 29 ячеек` — ложных срабатываний нет |
| Регресс: вернуть старый `cell-041` с `<details>Ответ` и «69.0%» | `BuildError` | `признак ответа в student: cell-041: <details> с <summary>Ответ` |

Слепая зона ревизии 1 (число в конце фразы) закрыта: `p = 0.4836.` теперь ловится, как и без точки.

## 4. Разметка `metadata.practice` и состав student

| Проверка | Факт |
|---|---|
| Фазы | `W` warmup 10 · `I` intro 5 · `K1` 12 · `K2` 12 · `K3` 12 · `S` wrapup 9; три `kind=checkpoint` |
| Открыватель первый, id уникальны | `['W','I','K1','K2','K3','S']`; первая ячейка — открыватель |
| Удалено / вставлено | 24 / 6 → student **29** ячеек (совпадает с C.6) |
| Заготовки на точку | `work-K1/answer-K1`, `work-K2/answer-K2`, `work-K3/answer-K3`; маркеры `<!-- GROUP_ANSWER:K1..K3 -->` на месте |
| Решения вырезаны | 24 ячейки роли `solution`/`check`/`discussion`; пересечение с id student — пусто; тега `solution` в student нет |
| Ключ | ни одна code-ячейка student не читает ключ (`KEY_RX` — 0 совпадений); `truth` в прозе — 2 строки, обе формулировки «есть только в полной версии ноутбука» (C.7 ревизии 2) |
| Пакет раздачи | `handout/p5/` = `practice.ipynb` + `data/assignments.csv` + `data/orders.csv`; файлов `truth*`, `generate*.py` нет |
| Прочее | id уникальны; у code-ячеек есть `outputs`/`execution_count`; `nbformat`/`nbformat_minor`/`nb.metadata` равны teacher |

## 5. План 90 минут (`cell-000`)

Таблица в `cell-000` построчно сверена с `analyze_practice` (скрипт печатает ожидание против строки):

```
| Фаза | Блоки ноутбука | Время, мин |
| Разминка | вопросы без ноутбука | 10 |
| Подготовка | 0. Подготовка | 5 |
| Контрольная точка 1. Наивный анализ и его цена | 1. Наивный анализ | 12 + 2 + 3 + 5 |
| Контрольная точка 2. ICC, дизайн-эффект и корректный вывод | 2–3. … | 12 + 2 + 3 + 5 |
| Контрольная точка 3. Решение для продакта | 4–6. … | 12 + 2 + 3 + 5 |
| Итоги | итоги, самооценка по рубрике | 9 |
| **Итого** | 0–6 | **90** |
```

- Все шесть строк фаз найдены, `title` и `minutes` совпали с планом разметки; сумма чисел всех строк = **90**; «Итого» = 90.
- Легенда над таблицей называет этапы точки теми же числами, что `stages` (12 — работа, 2 — выкладка, 3 — объяснение, 5 — разбор).
- `plan.tasks`: минут нет ни в одном заголовке (`[t for t in tasks if "(N мин)"]` → `[]`); `stages` = `work/post/explain(teams=1)/review`.
- В тестах то же подтверждают `test_inv_1_time_plan_in_cell000_headings_without_minutes` (+ `test_inv_1_time_plan_detectors`)
  и `test_ENV28_time_plan_in_cell000_equals_manifest` — зелёные в прогоне §1.

## 6. Инварианты спеки ENV-08, относящиеся к 08a

| Инвариант | Метод | Результат |
|---|---|---|
| **ENV-27** (а–г) структурный | `test_ENV27_student_is_teacher_minus_solutions`, `test_ENV27_diff_is_only_removals_and_insertions` + независимо `gate.py` 7a/7b/3d/3e/3j/3k | **Покрыт тестом** (passed); вручную: student = teacher без вырезанных поэлементно (23 = 23, канонические ячейки равны), множество вырезанных = роли в точках, 2 заготовки на точку |
| **ENV-28** план и минуты | `test_ENV28_three_checkpoints_minutes_12`, `test_ENV28_time_plan_in_cell000_equals_manifest` | **Покрыт тестом** (passed); таблица и легенда сверены вручную (§5) |
| **ENV-29(1)** воспроизводимость генератора | `test_ENV29_part1_generator_reproducible` (slow) | **Покрыт тестом** (passed, Docker); независимо — воспроизводимость student-файла (§2) |
| **ENV-29(2)** данные handout = источник | `test_ENV29_part2_handout_data_equals_source` | **Покрыт тестом** (passed) |
| **ENV-65** закрытые множества и синтетика | `test_ENV65_handout_no_key_no_generator`, `test_ENV65_synthetic_build_errors`, `test_ENV65_synthetic_valid_minimal` | **Покрыт тестом** (passed); пакет без ключа проверен вручную (§4) |
| **ENV-66(1)** строки вырезанных не в student | `test_ENV66_part1_removed_lines_not_in_student` | **Покрыт тестом** (passed); моя независимая проверка **без** исключения теста (строки ≥ 20 символов из markdown-source и outputs вырезанных) — 0 совпадений |
| **ENV-66(2)** нет роли/тега solution | `test_ENV66_part2_no_solution_tag_or_role` + `gate.py` 3f/3g | **Покрыт тестом** (passed) |
| **ENV-66(3)** assert student ⊆ task/starter | `test_ENV66_part3_assert_subset_of_task_starter` + `gate.py` 7c | **Покрыт тестом** (passed); вручную: 0 ⊆ 0 |
| **ENV-67** `#btn-reveal` / аудитория | — | **Не покрыт и не относится к 08a**: инвариант UI (`practice.js`, `audience.js`) — часть ENV-08b-UI, файлов в 08a нет |
| **ENV-68** состав handout и неразмеченные практики | `test_ENV68_unmarked_lessons_no_handout_and_build_ok` | **Покрыт тестом** (passed); в бандле `env/handout/` только `p5` |
| **ENV-69** ключ только в `check` | `test_ENV69_key_only_in_check_cell` + `gate.py` 3h/7d | **Покрыт тестом** (passed); вручную: `truth.csv` читают только `cell-007`, `cell-012`, `cell-017`, `cell-022`, `cell-031` — все роли `check` |
| **ENV-70** границы правок | теста с ID нет | **Проверен вручную** (см. ниже) — согласен с замечанием ревьюера §5 п. 7: инвариант без теста |
| **ENV-71** детектор эталона | `test_ENV71_leak_detector_empty_on_p5`, `…_mutation_remove_role_leaks`, `…_leak_detector_synthetic`, `…_sentence_end_punctuation` | **Покрыт тестом** (4 passed); независимые мутации — §3 |
| **ENV-72** статические имена | `test_ENV72_static_names_synthetic` + `gate.py` 2c | **Покрыт тестом** (passed); вручную: имя из вырезанной ячейки → `BuildError` с источниками |
| **ENV-73** student до первой точки исполняется | `test_ENV73_student_executes_to_first_checkpoint` (slow) | **Покрыт тестом** (passed, Docker, 8.94 с); статически до K1 — 2 code-ячейки, зависимостей от вырезанного нет |

**ENV-70 — ручная проверка (границы).** Сравнение `practice.ipynb` по `cell.id`:

| Слой | `source` изменён | `outputs` изменены | Новые id |
|---|---|---|---|
| `0bf2947 → a59e254` (ENV-08a) | `cell-003`, `cell-007` | — | — |
| `a59e254 → f18ec5a` (ENV-08a-fix) | `cell-000`, `026`, `027`, `041`, `044` | `cell-027` | `cell-027b`, `cell-041b` |
| `f18ec5a → 9a34318` (ENV-09e-p5 — **другая задача**, свой коммит и запись) | `cell-002` (сид) | `cell-003`, `007`, `012`, `017`, `022`, `024`, `027b`, `031`, `036`, `039` | — |
| `9a34318 → d32aa49` (ENV-08a-fix3) | `cell-000`, `001`, `009`, `014`, `019`, `026`, `033`, `038` | — | — |

Слои 08a, 08a-fix, 08a-fix3 целиком укладываются в закрытый список C.7/ENV-70 (включая семь заголовков блоков
без «(N мин)» и таблицу `cell-000`); `nb.metadata` не менялся; ни один id не потерян. Единственное изменение вне
списка — `cell-002` и перенос `outputs` в коммите ENV-09e-p5: это отдельная задача со своим гейтом, к 08a не относится.

## 7. Найденные дефекты

**Дефектов продукта не найдено.** Ни один инвариант 08a не нарушен; ни один тест не красный; ни одна мутация
не прошла молча.

Отдельно фиксирую три **своих** ошибки в проверках (не дефект кода — исправлены и перезапущены, итог `30/30 PASS`):
1. Проверка «в student нет `truth`» искала подстроку и падала на прозе `cell-000`/`cell-001` — по C.7 ревизии 2 там
   законное упоминание «есть только в полной версии». Заменена на проверку code-ячеек через `KEY_RX` (ENV-69).
2. Парсер строки «Итого» не снимал `**…**` — проверка суммы падала на разметке, а не на плане. Исправлено.
3. Парсер суммы строк падал на строке шапки «Время, мин». Исправлено.
Это ровно те места, где легко «позеленеть» подгонкой, поэтому отчёт фиксирует их явно: менялись **проверки**,
инварианты и ожидания — нет.

## 8. Что не проверено

- **UI** (панель ведущего, карточка задания, эталон, таймер, доска) — критерии приёмки 2, 3, 7 и ENV-30/39/40/67:
  файлов `env/js/practice.js`, `board.js` в 08a нет; это 08b-UI и 08c.
- **Живая пара и замер 90 минут** (критерий 8, ENV-08d) — не проводилась.
- **Полный набор тестов курса** — гонялись только `test_ENV08`, `test_AI_12`, `test_B13_P5`, `test_ENV01` + два slow
  (§1). `course_checks` не запускался; сборка проверена напрямую.
- `test_inv_4_notebook_executes_without_errors` (slow, INV-4 B13) — не запускал: это инвариант B13, не ENV-08;
  teacher-ноутбук исполняется, что видно из выходов отчёта ревьюера, но своим прогоном я это не подтверждаю.
- **Слепые зоны токенизации** C.1 (`.4836`, десятичная запятая, число словами) — по спеке это граница формата,
  не проверяется тестом на текущем корпусе. Подтверждаю, что в текстах П5 таких форм записи чисел-результатов нет
  (ревью текста заданий: числа с ≥ 2 значащими цифрами в `task`-ячейках — только данное условия).
- ENV-29(1) для остальных практик — они не размечены (08e), проверять нечего.

## 9. Вердикт

**PASS по ENV-08a.** Все инварианты 08a (ENV-27, 28, 29, 65, 66, 68, 69, 71, 72, 73) покрыты зелёными тестами
и подтверждены независимой проверкой фактами; ENV-70 проверен вручную и укладывается в границы. Условия
закрытия задачи по DoD выполнены со стороны тестера. Открытым для DoD остаётся только то, что назвал ревьюер
(`reports/reviewer-ENV-08a-fix.md` §7): ENV-70 без теста с ID — процессное замечание, не дефект реализации.

## Приложение · воспроизведение

```text
# 1) сборка
$env:SITE_BUILD_DIR="$env:TEMP\env08a-tester-site"; python site/build_site.py
# → lessons: 24 / env: lessons 24, slides 494, rc 0

# 2) быстрый набор — 93 passed, 7 deselected
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest \
  python -m pytest tests/test_ENV08.py tests/test_AI_12.py tests/test_B13_P5.py tests/test_ENV01.py -q -m "not slow"

# 3) два slow по одному — 2 passed
… python -m pytest "tests/test_ENV08.py::test_ENV73_student_executes_to_first_checkpoint" \
                   "tests/test_ENV08.py::test_ENV29_part1_generator_reproducible" -q

# 4) гейт: генерация, детекторы, разметка, план (30 проверок)
python reports-local/tester-env08a/gate.py      # 30/30 PASS
python reports-local/tester-env08a/plan.py      # план точек и подфазы
```
