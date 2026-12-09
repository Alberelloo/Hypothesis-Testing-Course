# Отчёт кодера — Q32

Задача: Q29 — семь чисел без своей ячейки-источника → явный реестр `Q29_PARAMS` с категориями.
Спека: `specs/Q32.md`.

## Что изменено

### Тесты сверки (пять файлов)

- **`tests/test_B05.py`** — `Q29_SOURCES`: удалены пять ключей, ушедших в `Q29_PARAMS`
  (`("md-031","30")`, `("md-031","50")`, `("md-031","20")`, `("065a0ed6","1")`, `("065a0ed6","5")`),
  оставлен смешанный `("md-031","5") → ("code-003",)` с обновлённым комментарием. Добавлен `Q29_PARAMS`
  (6 записей: 5 чистых + смешанный `("md-031","5")`), удалён `Q29_UNCONFIRMED`. `q29_check(nb, sources,
  params=None)` — порядок обходов: `ALLOWED` → `Q29_PARAMS` по ключу → `Q29_SOURCES`. Тест
  `test_inv_1_markdown_numbers_found_in_outputs_on_head` переписан: полнота `Q29_SOURCES ∪ {чистые Q29_PARAMS}`,
  `q29_check(...) == []`, сообщение «нет источника и нет записи в Q29_PARAMS».
- **`tests/test_B10d.py`** — `Q29_SOURCES`: удалены `("b10d-prior-md","95%")` и `("b10d-prior-use-md","5%")`.
  Добавлен `Q29_PARAMS` (2 записи: `95%` — design_param со свидетельством в `b10d-check`, `5%` — illustration),
  удалён `Q29_UNCONFIRMED`. `q29_check(nb, sources, base_nb=None, params=None)`; `_q29_assert` переписан.
- **`tests/test_B06b.py`**, **`tests/test_B07a.py`**, **`tests/test_B10c.py`** — `Q29_UNCONFIRMED = {}` заменён
  на `Q29_PARAMS = {}`; `q29_check(..., params=None)`; тесты INV-1/INV-4/INV-5 переписаны под новую полноту.

### Валидатор (`tests/test_Q29.py`)

- `_check(..., params=None)` пробрасывает параметр в `q29_check` модуля.
- Добавлен `q29_params_errors(name, data, sources, params)` — собирает все ошибки реестра: структура записи,
  категория из закрытого набора, `why` (≥ 40 симв., без «ожидает решения»), якоря (ровно один раз, токен по
  границам числа, маркер категории, попарное непересечение диапазонов), полнота вхождений (чистый ключ —
  `len(anchors) == n_occ`; смешанный — `1 ≤ len(anchors) < n_occ`), свидетельство `design_param` (source —
  кортеж из одного id, literal в source, связь токен↔literal, ключ не подтверждается выводом source-ячейки).
- `test_inv_1_...` переписан: `Q29_SOURCES ∪ чистые == T − E`, `Q29_SOURCES ⊆ T − E`, `q29_check(...) == []`,
  `q29_params_errors(...) == []`; проверка «ключ упомянут в PROGRESS как „ожидает решения“» удалена.
- `test_inv_2_...`: детекторы на всех ключах `Q29_SOURCES` (раньше исключались ключи `Q29_UNCONFIRMED`).

### Документация

- **`tests/README.md`** — раздел «Названные ячейки-источники (Q29)»: абзац `Q29_UNCONFIRMED` заменён на
  `Q29_PARAMS` (формат записи, три категории с маркерами, свидетельство `design_param`, смешанный ключ,
  обязанность обновлять якоря); добавлен «История правок: Q32».
- **`docs/PROGRESS.md`** — семь строк «ожидает решения» зачёркнуты одной записью «Закрыто Q32» (8 запис:
  B05 — 6, B10d — 2); запись Q32 в таблицу «Сделано»; строки 61 и 69 («7 чисел — ожидает решения») исправлены.
- **`docs/design/REVIEW.md`** — вопрос В2 закрыт (рекомендация одобрена, печать в 16 не делается); строка Q29
  больше не содержит «ждут решения».
- **`IMPROVEMENT-BACKLOG.md`** — Q32: статус `code`, файлы и ссылка на спеку.

## Проверки

- `python -m pytest tests/test_Q29.py -q -m "not slow"` → **31 passed**.
- Пять тестов INV-1/INV-4/INV-5 в файлах сверки (8 тестов: B05×2, B06b×3, B07a, B10c, B10d) → **8 passed**.
- `python -m pytest tests/test_B29.py -q -m "not slow" -k inv_5` → **24 passed** (часы/литералы/skip-xfail/сбор
  тестов не затронуты).
- `python site/build_site.py` → rc 0 (24 занятия).

Полный набор критерия 3 с system-python 3.13/numpy 2.3.5 частично краснеет в исполняемых тестах
(`test_B07a` генератор/venv-путь, `test_B14b` исполнение ячеек, `test_B05` core-фикстура) — это дрейф окружения
и linux-ориентированный путь `.venv-tests/bin/python`, не связанные с правкой; Q29-инварианты зелёные.

## Что не удалось / осталось непокрытым

- `tests/test_Q32.py` — по спеке пишет тестер (не кодер); в отчёте не создавался.
- `reports/tester-Q32.md`, `reports/reviewer-Q32.md` — роли тестера/ревьюера, не кодера.
- Полный прогон критерия 3 в целевом окружении `.venv-tests` (numpy 2.5.5) не выполнялся: в нём нет pytest
  (в этой рабочей копии `.venv-tests` не доустановлен); исполняемые тесты сверялись в system-python.

## Круг 2

Дефект (ровно один): `tests/test_Q32.py::test_inv_1_detector_value_printed_by_source_rejected` красный —
сообщение детектора (б4) INV-1 не содержит слово «печатает», которого требует спека `specs/Q32.md`
(п. 4, строка 146). Фактически возвращалось «ключ подтверждается выводом source-ячейки (не параметр)».

Исправлено (реализация, не тест и не спека): в `tests/test_Q29.py` в `q29_params_errors` изменён текст
сообщения — добавлено «: она его печатает». Теперь:
`…: ключ подтверждается выводом source-ячейки: она его печатает (не параметр)`.
Ключи/категории реестров `Q29_PARAMS` не тронуты; проверка не ослаблена.

Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" course-tests:latest python -m pytest tests/test_Q29.py tests/test_Q32.py tests/test_B05.py tests/test_B06b.py tests/test_B07a.py tests/test_B10c.py tests/test_B10d.py -q -m "not slow"
```
Хвост вывода: `2 failed, 211 passed, 7 deselected in 198.98s` — оба FAILED предсуществующие и не связаны с
правкой: `tests/test_B07a.py::test_inv_4_task1_check_rejects_lazy_clean_logs` и
`test_inv_4_task1_check_accepts_reference_solution` (нет `/work/.venv-tests/bin/python` — Linux-venv,
отсутствует в образе/репо).

Целевой тест и весь `test_Q29.py` зелёные:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" course-tests:latest python -m pytest "tests/test_Q32.py::test_inv_1_detector_value_printed_by_source_rejected" tests/test_Q29.py -q -m "not slow"
```
→ `32 passed in 27.24s`.

Сборка: `python site/build_site.py` → `lessons: 24` (rc 0).
