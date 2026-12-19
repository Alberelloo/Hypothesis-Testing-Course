# Тест-отчёт VIS-12

**Задача:** VIS-12 (докстринги `tests/test_VIS09c.py` без литерала «slides 513»; ENV-181; инвариант VIS-88) ·
**Спека:** `specs/VIS-12.md` · **Роль:** тестер (`tester-vis12`) · **Ветка:** `autonomous-merged` ·
**HEAD кодера:** `eb2b95f` · **База границ:** `12ed8f9` (коммит спеки) · **Дата:** 2026-12-19.
**Окружение:** Docker `course-tests:latest` — все pytest-прогоны; нативно `.venv-tests\Scripts\python.exe`
(Python 3.13) — вспомогательные проверки без pytest (AST-сравнение, вызов сканера `slides_literal_lines`,
разбор `ALLOWED_RX`, `site/build_site.py`). `--basetemp` не задавался, ничего не устанавливалось.

## Сводка

- **VIS-88 — все 4 пункта PASS. Итог: ALL_PASS.**
- `tests/test_VIS09c.py`: **25 тестов** (`--collect-only -q` в Docker: `25 tests collected in 1.12s`),
  в прогоне (a) все зелёные. AST без докстрингов совпадает с базой `12ed8f9`; имён тестов 25 = 25;
  assert'ов 165 = 165; `READING_SLIDES = 513`, `DECK_SLIDES_TOTAL = 500` совпадают.
- Прогон (a), Docker, дерево кодера `eb2b95f`: **98 passed, 6 skipped in 158.50s (0:02:38)** (`rc=0`).
- Прогон (b), Docker, после коммита тестера, чистое дерево: **44 passed in 86.66s (0:01:26)** (`rc=0`).
- Прогон (c), нативно после Docker: `rc=0`, `env: lessons 24, slides 513`.

## VIS-88 по пунктам

### 1. Сканер ENV-181 по `tests/*.py` — 0 находок

- `slides_literal_lines` (импорт из `tests/test_ENV68.py`) по всем `tests/*.py` — **`bad == {}`** (0 находок);
  отдельно по `tests/test_VIS09c.py` — `[]`.
- `test_env181_no_slides_literal_in_code_of_any_test_file` — **PASSED** в прогоне (a).
- Сырой поиск `slides\s*\d` по `tests/*.py` находит **одну** строку — комментарий
  `tests/test_ENV01.py:1041` (добавлен кодером: «…без литерала «slides 513»…»). Это `tokenize.COMMENT`,
  сканер ENV-181 комментарии исключает; в коде и докстрингах находок нет. См. «Расхождения», п. 1.

### 2. `tests/test_VIS09c.py` зелёный и не ослаблен

- `git show --stat eb2b95f` — 3 файла: `reports/coder-VIS-12.md`, `tests/test_ENV01.py` (+4),
  `tests/test_VIS09c.py` (+2/−2). Дифф `tests/test_VIS09c.py` — ровно две замены текста докстрингов
  (строки 40 и 1182: `slides 513` → `513 слайдов`), кода и assert'ов нет.
- Независимое AST-сравнение базы `12ed8f9` и рабочего дерева без докстрингов — **равны** (`True`).
- Имена 25 test-функций совпадают; `assert`-инструкций **165 = 165**; константы
  `READING_SLIDES = 513`, `DECK_SLIDES_TOTAL = 500` совпадают; строки с `513`:
  `[18, 40, 72, 75, 83, 1182, 1224]` — до и после одинаковы.
- VIS-77/78/81/83 не ослаблены: тело тестов и assert'ы байт-в-байт прежние (AST), все 25 тестов
  `tests/test_VIS09c.py` зелёные в (a).

### 3. Детектор (сканер не «заглушен»)

- В копию `tests/test_VIS09c.py` в `tmp_path` добавлена строка `X = 'slides 7'` →
  `slides_literal_lines` вернул `[(1549, "X = 'slides 7'")]`; в исходнике — `[]`.
- Тот же сканер по всем `tests/*.py` — `{}` (0 находок).

### 4. `tests/test_ENV01.py` — `ALLOWED_RX`

- Добавлены ровно 3 строки (+ комментарий), каждая по одному вхождению:
  `^specs/VIS-12\.md$` ×1, `^reports/(coder|tester|reviewer)-VIS-12\.md$` ×1,
  `^reports/cycles/VIS-12-.*\.json$` ×1.
- `^tests/test_VIS09c\.py$` уже был (строка 1033) — вхождение ×1, дубля нет.
- Давние дубли в `ALLOWED_RX` (21 паттерн, не VIS-12) присутствовали до задачи и не трогались.
- `test_ENV01E_diff_within_whitelist` — **PASSED** в (a).

## Границы

`git show --stat eb2b95f` — 3 пути: `reports/coder-VIS-12.md`, `tests/test_ENV01.py`, `tests/test_VIS09c.py` —
все ⊆ разрешённых спекой. `tests/test_ENV68.py`, `tests/test_VIS09b.py`, `specs/**`, `env/**`, ноутбуки,
`figures/**`, `design/**`, ADR, бэклог, `docs/PROGRESS.md` — не в диффе. Untracked `research/` не трогался.

## Прогоны

Утечки `python -m http.server 8010` перед прогонами проверены (`Get-CimInstance Win32_Process`, фильтр по
`CommandLine`, исключая свой PID и оболочки): процессов на 8010 нет; процессы на 8765 не трогались.

### (a) Целевой блок, Docker, дерево кодера `eb2b95f`

Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_ENV68.py tests/test_VIS09c.py tests/test_ENV01.py tests/test_VIS09b.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `%TEMP%\vis12-t-a.log`; дословные последние строки:
```
SKIPPED [6] tests/test_VIS09b.py:1617: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
98 passed, 6 skipped in 158.50s (0:02:38)
```
(`rc=0`.)

### (b) После коммита тестера, Docker, чистое дерево

Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_ENV68.py tests/test_VIS09c.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `%TEMP%\vis12-t-b.log`; дословные последние строки:
```
............................................                             [100%]
44 passed in 86.66s (0:01:26)
```
(`rc=0`; дерево чистое — untracked `research/` чужой, не трогался.)

### (c) Нативно после Docker

Команда:
```
$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe site\build_site.py
```
Лог `%TEMP%\vis12-t-c.log`; дословные последние строки:
```
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 513
```
(`rc=0`.)

## Изменения тестера

- `tests/test_VIS09c.py` — не правился: усиление детектора не потребовалось, ослаблять нечего.
- `reports/tester-VIS-12.md` — этот отчёт.

## Расхождения с кодером / спекой

1. **Сырой grep и комментарий.** Спека говорит «`grep -n 'slides\s*\d'` … не находит … нигде в тестах»;
   фактически одна находка есть — комментарий `tests/test_ENV01.py:1041`, добавленный кодером VIS-12
   («без литерала «slides 513»»). Сканер ENV-181 исключает комментарии (`tokenize.COMMENT`), поэтому
   инвариант VIS-88.1 выполнен (0 находок в коде/докстрингах); на тесты комментарий не влияет.
2. **Давние дубли `ALLOWED_RX`.** В списке есть 21 дублирующийся паттерн, не относящийся к VIS-12;
   новые три строки VIS-12 дублей не имеют. Файл `tests/test_ENV01.py` тестер не правил.
3. **Нарушений инвариантов VIS-88 не найдено.** Все прогоны зелёные, VIS-77/78/81/83 не ослаблены.
