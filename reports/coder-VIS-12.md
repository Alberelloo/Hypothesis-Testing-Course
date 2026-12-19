# Отчёт кодера — VIS-12: докстринги `tests/test_VIS09c.py` без литерала «slides 513» (ENV-181)

**Задача:** VIS-12 (спека `specs/VIS-12.md`, Т.1–Т.2; инвариант VIS-88). **База:** `12ed8f9` (спека VIS-12),
ветка `autonomous-merged`. **Статус:** Т.1 и Т.2 выполнены в границах спеки; Docker-блок зелёный
(`98 passed, 6 skipped in 165.49s (0:02:45)`), сканер `slides\s*\d` по `tests/test_VIS09c.py` — 0 находок,
`test_ENV68.py::test_env181_no_slides_literal_in_code_of_any_test_file` зелёный.

## Что сделано по пунктам спеки

| Пункт | Файл:строка | Что |
|---|---|---|
| **Т.1** | `tests/test_VIS09c.py:40` | Модульный докстринг: `чтение marked = auto: slides 513 (02 — 30, 16 — 19) независимо от меток; на всём` → `чтение marked = auto: 513 слайдов (02 — 30, 16 — 19) независимо от меток; на всём`. Число 513 и скобки сохранены. |
| **Т.1** | `tests/test_VIS09c.py:1182` | Докстринг `test_inv_vis83_reading_marked_equals_auto`: `"""VIS-83: чтение marked = auto: slides 513 (02 — 30, 16 — 19) …` → `"""VIS-83: чтение marked = auto: 513 слайдов (02 — 30, 16 — 19) …`. Остальное содержание докстринга не менялось. |
| **Т.2 / ALLOWED_RX** | `tests/test_ENV01.py:1041-1044` | В конец `ALLOWED_RX` после блока VIS-11 добавлены комментарий VIS-12 и три строки: `^specs/VIS-12\.md$`, `^reports/(coder\|tester\|reviewer)-VIS-12\.md$`, `^reports/cycles/VIS-12-.*\.json$`. Строка спеки ранее отсутствовала (на базе `12ed8f9` `test_ENV01E_diff_within_whitelist` падал на `specs/VIS-12.md` — см. прогон «до»), поэтому добавлена, не дубль. `^tests/test_VIS09c\.py$` уже был (`tests/test_ENV01.py:1033`), не дублировался. `tests/test_VIS12.py` не существует — строка не добавлялась. |
| `tests/README.md` | — | Не правился: по спеке — только если строка ломает тест; описание VIS-83 корректно, `tests/README.md` уже покрыт `^tests/README\.md$`. |
| **Отчёт** | `reports/coder-VIS-12.md` | Этот файл. |

Других путей в коммите нет: `tests/test_VIS09c.py` (+2/−2, только две строки докстрингов),
`tests/test_ENV01.py` (+4/−0), `reports/coder-VIS-12.md` (новый). `tests/test_ENV68.py`,
`tests/test_VIS09b.py`, код/assert'ы/константы `tests/test_VIS09c.py`, `specs/VIS-12.md`, `env/**`,
ноутбуки, фигуры, `design/**`, `course_viz/**`, ADR, бэклог и `docs/PROGRESS.md` не правились.

## Проверки (Docker, образ `course-tests:latest`)

Команда (обе — без `--basetemp`, лог в `%TEMP%`):

```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_ENV68.py tests/test_VIS09c.py tests/test_ENV01.py tests/test_VIS09b.py -q -m "not slow" -p no:cacheprovider -rfEs
```

**До правки** (`%TEMP%\vis12-before.log`, база `12ed8f9`; прогон запущен до внесения правок, HEAD — коммит спеки):

```
FAILED tests/test_ENV68.py::test_env181_no_slides_literal_in_code_of_any_test_file
FAILED tests/test_ENV01.py::test_ENV01E_diff_within_whitelist - AssertionErro...
SKIPPED [6] tests/test_VIS09b.py:1617: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
2 failed, 96 passed, 6 skipped in 167.75s (0:02:47)
```

ENV-181 нашёл ровно два места: модульный докстринг `tests/test_VIS09c.py` (токен с строки 1, литерал на строке 40)
и докстринг теста (строка 1182): `{'test_VIS09c.py': [(1, '"""VIS-09c … VIS-83 (контентный+детект.)  чтение marked = auto: slides 513 …'), (1182, '"""VIS-83: чтение marked = auto: slides 513 …')]}`.
ENV-01E падал на `specs/VIS-12.md` (коммит спеки `12ed8f9` не был в белом списке).

**После правки** (`%TEMP%\vis12-after.log`):

```
SKIPPED [6] tests/test_VIS09b.py:1617: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
98 passed, 6 skipped in 165.49s (0:02:45)
```

exit code 0.

| Что | Команда | Результат |
|---|---|---|
| Утечки `python -m http.server 8010` перед прогонами | `Get-CimInstance Win32_Process` по `CommandLine`, фильтр `Name` python/powershell/pwsh и `-m http\.server\s+8010` | пусто (процессов на 8010 нет); 8765 не трогал |
| `slides <число>` в `tests/test_VIS09c.py` | `Select-String -Pattern 'slides\s*\d'` | 0 совпадений |
| Число `513` в `tests/test_VIS09c.py` до/после | `Select-String -Pattern '513'` по рабочему дереву и по `acbcc6c:tests/test_VIS09c.py` | строки с 513 совпадают: `18,40,72,75,83,1182,1224` (до и после) — код и константы не менялись |
| Дифф | `git diff --stat` | `tests/test_ENV01.py | 4 ++++`, `tests/test_VIS09c.py | 4 ++--` |

## Подтверждение «не ослаблено» (VIS-88)

- Изменены ровно две строки докстрингов Т.1 (строка 40 модульного докстринга и строка 1182 докстринга теста);
  `READING_SLIDES = 513` (строка 72), `DECK_SLIDES_TOTAL = 500` (строка 75), тело тестов и assert'ы
  VIS-77/78/81/83 не тронуты (дифф — только 2 строки `-`/`+` с текстом докстрингов).
- Сканер `test_ENV68.py` не «заглушен»: он не менялся, на базе был красным на двух токенах, после правки по
  `tests/*.py` находок нет (`test_ENV68.py::test_env181…` зелёный).
- `test_ENV01.py` — только `+4` строки в конец `ALLOWED_RX` (комментарий + 3 regex); существующие строки не удалены.
- `tests/test_VIS09c.py` целиком зелёный в составе блока (98 passed, 6 skipped).
