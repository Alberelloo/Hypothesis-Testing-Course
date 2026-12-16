# Отчёт кодера — ENV-57c-fix2: тесты пустых выводов без жёстких индексов

Задача: ENV-57c-fix2 (ведение ведущего агента). Роль: кодер. База: HEAD `03c4773`, ветка `autonomous-merged`,
рабочее дерево с чужими незакоммиченными правками (ENV-58b: л16, `figures/l16/**`, `tests/test_ENV58b.py`,
`reports/coder-ENV-56c.md`, `reports/coder-ENV-58b.md`) — не индексировались. Бюджет 20 мин — уложился (~17 мин).
Коммит: `ENV-57c-fix2: тесты пустых выводов без жёстких индексов` (хеш — в ответе ведущему: отчёт входит в коммит).
Локальные скрипты и логи — `reports-local/env57c-fix2/` (в git не входят).

## 1. Что было красным (до правки, Docker `course-tests:latest`, `b42878a2ac65`)

`pytest tests/test_ENV57c.py tests/test_ENV33.py tests/test_ENV06.py tests/test_ENV01.py -q -m "not slow"
-p no:cacheprovider` → **3 failed, 58 passed, 2 skipped in 136.66s** (`pytest_before.log`). Все три — жёсткие
индексы ячеек л10, сдвинувшиеся после ENV-58c (новая code-ячейка `l10-recursion-steps` на индексе 33 → все
следующие ячейки +1: 60 → 61, 63 → 64):

| Тест | Падение |
|---|---|
| `test_ENV57c.py::test_env177_no_empty_outputs_in_data` (стр. 141) | `[('l10', 61), ('l10', 64)] == [('l10', 60), ('l10', 63)]` — предусловие предмета было прибито к индексам |
| `test_ENV57c.py::test_env177_detector_is_red` (стр. 187) | `KeyError: 'outputs'` — `nb["cells"][60]` теперь markdown-ячейка (бывшая 59) |
| `test_ENV06.py::test_ENV19_two_streams_removed` (стр. 313; стр. 324 пала бы следом) | `[('l10', 61), ('l10', 64)] != [('l10', 60), ('l10', 63)]` |

`tests/test_ENV33.py`, `tests/test_ENV01.py` — зелёные и до правки. Само поведение (ENV-177: в 24 `data/*.json`
0 пустых выводов) верно — краснели только индексы в предусловиях.

Факт по корпусу (`reports-local/env57c-fix2/inspect_l10.py` — тот же детектор, что в тесте): пустые после прежней
чистки потоки — ровно `l10/61` (`code-heatmap`, пустый индекс 1, `'\n'` stderr) и `l10/64`
(`code-powerloss-heatmap`, пустый индекс 1); в обеих ячейках в сырых выводах 1 строка tqdm и `tqdm` в источнике;
в остальных 22 занятиях — 0.

## 2. Что изменено

| Файл | Правка |
|---|---|
| `tests/test_ENV57c.py` | (1) Хелперы `_text`, `_has_progress_line` (есть ли в сырых stream-выводах ячейки строка прогресса `env.PROGRESS_LINE`) и `_scan_corpus(built_site)` — один проход по **всем** ячейкам чтения **всех 24** занятий (кроме `notes`/`skip`): `empty_in_data` (пустые в данных), `legacy_empty` (пустые после прежней чистки — предмет задачи; для этих ячеек сохраняются сырые выводы `raw[(slug, i)]`), `mismatches` (данные ≠ `clean_outputs`). Фикстура `corpus_scan` (module) — проход один на модуль, оба теста данных пользуются им. (2) `test_env177_no_empty_outputs_in_data`: инварианты без изменений (`empty_in_data == []`, `mismatches == []`, 24 занятия, `legacy_empty` непусто); вместо прибивки к `[("l10", 60), ("l10", 63)]` — каждый пустой-после-прежней-чистки вывод опознаётся **по данным**: это пробельный `stream`, и в его ячейке есть строка прогресса tqdm (т.е. предмет — перевод строки после tqdm). (3) `test_env177_detector_is_red`: ячейка берётся **по факту** — `corpus_scan.legacy_empty[0]` (первая, чей реальный вывод прежняя чистка оставила пустым), а не `c["i"] == 60`; подсадка и проверка `[0, 1, 2]` без изменений; реальный вывод этой же ячейки из ноутбука → `empty_outputs(_legacy_clean(raw)) == [k]` и текст пробельный. (4) Docstring модуля — упоминание, что ячейки опознаются по данным, а не по индексам. |
| `tests/test_ENV06.py` | `test_ENV19_two_streams_removed`: tqdm — `len(removed["tqdm"]) == len(set(...)) == 2` (два потока в двух разных ячейках), занятие ровно `{"l10"}`, в источнике каждой ячейки есть `tqdm` (`source_of` уже собирался тестом); пустые — `sorted(removed["empty"]) == sorted(removed["tqdm"])` («те же ячейки, что tqdm, по одной на ячейку») вместо буквального списка индексов. |

`env/**`, ноутбуки, `figures/**`, `practice-kit/**`, `site/**`, `tests/test_ENV01.py`, `ai-track/**`, часы — не тронуты.

## 3. Почему инвариант не ослаблен

- ENV-177 — «в 24 `data/*.json` 0 пустых выводов по правилу 2.4» — проверяется по-прежнему **по всему корпусу**:
  `empty_in_data == []` собирается по каждой ячейке каждого занятия (`_scan_corpus`, 24 занятия — ассерт), и
  тождество ENV-01 B `outputs == clean_outputs(ноутбука)` — тоже по каждой ячейке (`mismatches == []`).
- Отрицательный контроль детектора (`test_env177_detector_is_red`) — без изменений: подсадка `stream '\n'`,
  пустой `display_data`, пустой `error` → ровно `[0, 1, 2]`, непустой stdout и `{'image/png', 'text/plain': ['\n']}`
  не находятся; плюс реальный вывод из ноутбука. Изменился только способ выбрать ячейку — по факту, не по номеру.
- Предусловие предмета («в ноутбуках есть пробельные потоки, которые прежняя чистка пропускала в данные») стало
  **строже по содержанию и свободнее по индексам**: раньше — буквальный список индексов; теперь — для каждого
  такого вывода проверяется, что это пробельный `stream` в ячейке со строкой tqdm. Сдвиг нумерации ячеек
  (ENV-58c и любой будущий) тест не роняет; исчезновение предмета — роняет (`assert legacy_empty`).
- В `test_ENV06` классы `tqdm` и `empty` связаны между собой (`empty == tqdm` по ячейкам) — это и есть прежний
  смысл «ровно 2, те же ячейки л10», без повторения индексов; классы `meaningful`/`mixed`, счётчик `warnings`
  (2 потока в одной ячейке импортов л13 с `import pymc as pm`), `hidden == 0` — без изменений.

## 4. Другие тесты с жёсткими ссылками на l10/60, l10/63

Grep по `tests/` (`l10.*\b6[0-9]\b`, `\[\s*(60|63|61|64)\s*\]\s*\(.*outputs`, `"i"\s*==\s*(60|63|61|64)`): жёсткие
индексы были только в `tests/test_ENV57c.py` и `tests/test_ENV06.py` (поправлены). Остальные ссылки на эти ячейки
— по id: `code-heatmap` / `code-powerloss-heatmap` (`tests/test_B05.py`, `test_B15b.py`, `test_ENV17.py`,
`test_ENV18.py`, `test_ENV50.py`) — сдвигу индексов не подвержены, не правил. `tests/test_ENV33.py` — без индексов.

## 5. pytest

| Прогон | Команда | Результат |
|---|---|---|
| Docker, до правки | `python -m pytest tests/test_ENV57c.py tests/test_ENV33.py tests/test_ENV06.py tests/test_ENV01.py -q -m "not slow" -p no:cacheprovider` | **3 failed, 58 passed, 2 skipped in 136.66s** (`pytest_before.log`) |
| Docker, после правки | та же команда | **61 passed, 2 skipped in 120.73s** (`pytest_after.log`); skipped — 2 DOM-теста ENV-177.1 (в образе нет Chrome, `pytest.importorskip("test_ENV26")`), их код не менялся |
| Docker, три прежде красных, `-v` | `… test_env177_no_empty_outputs_in_data test_env177_detector_is_red test_ENV19_two_streams_removed -v` | **3 passed in 48.11s** (`pytest_three.log`) |
| Docker, сборка сайта | `python site/build_site.py` | **rc 0**: `lessons: 24`, `env: lessons 24, slides 494` (`build_site.log`) |

## 6. Белый список ENV-01 (для ведущего — `tests/test_ENV01.py` не трогал)

`test_ENV01E_diff_within_whitelist` смотрит `git diff --name-only base..HEAD`: после коммита для отчёта нужна
строка в `ALLOWED_RX` рядом с `^reports/coder-ENV-57c-fix\.md$` (стр. 787):

```python
    r"^reports/coder-ENV-57c-fix2\.md$",
```

`^tests/test_ENV57c\.py$`, `^tests/test_ENV06\.py$` — уже есть. В прогоне до коммита `tests/test_ENV01.py` зелёный.

## 7. Коммит

`ENV-57c-fix2: тесты пустых выводов без жёстких индексов` — ровно `tests/test_ENV57c.py`, `tests/test_ENV06.py`,
`reports/coder-ENV-57c-fix2.md` (по явным путям, `git commit -- <пути>`); чужие правки рабочего дерева не индексировались.
