# ENV-09b-fix3 — отчёт кодера: тяжёлые фигуры — PNG-карточки по `heavy.json`

**Задача:** реализовать политику тяжёлых фигур ADR 0036 ревизии 1 (коммит `3dcb7c1`): явный список
`figures/heavy.json`, PNG-карточки в двух темах вместо SVG-пары для тяжёлых ячеек, проверка порога D4,
регенерация артефактов л01/л09, тесты ENV-74/75/76.

## Что изменено

| Файл | Изменение |
|---|---|
| `figures/heavy.json` | новый: `{"version": 1, "heavy": [л01 `Gf7CoFW24qyR`, л09 `TwqqpRb125sI`]}` — `cause: "file"`, поле `max_mb` (вес SVG-пары до перевода, обоснование) и `task` (задача, добавившая запись) |
| `figures/runner.py` | для тяжёлых ячеек в том же прогоне — растеризация `savefig(dpi=100)` в PNG (`<cell>-light.png`/`-dark.png`, dark — `transparent=True`), SVG-пара не создаётся; в манифесте `"format": "png"`; тяжёлая ячейка без `id` в ноутбуке — `SystemExit` |
| `figures/build.py` | `figures/heavy.json` в `tool_sha256` (ключ кэша); `--verify` дополнительно проверяет ENV-74/75/76 (нет SVG у тяжёлых, PNG ≤ 3 МБ, порог D4 по нетяжёлым ячейкам) |
| `env/build.py` | `_load_figures` копирует PNG-пару и проставляет `format: "png"` в поле `figures` ячейки; SVG-ячейки без `format` (обратная совместимость) |
| `env/js/render.js` | `renderFigureSvg` → `renderFigurePair` — одна пара light/dark для SVG и для PNG-карточки (те же классы переключения темы; светлая PNG непрозрачна, тёмная — прозрачна) |
| `tests/test_ENV09.py` | добавлены ENV-74 (только PNG, обе темы, ≤ 3 МБ), ENV-75 (порог D4 нетяжёлых), ENV-76 (валидность `heavy.json`, устойчивый id, `cause` из закрытого множества, «тяжёлая ячейка вне ноутбука» → ошибка) |

`figures/restyle.py` не менялся: `restyle_dark` перекрашивает объект `Figure`, формат-агностичен.

## Размеры пар до/после

| Ячейка | До (SVG light+dark), байт | После (PNG light+dark), байт | Файл PNG, байт (max) |
|---|---|---|---|
| л01 `Gf7CoFW24qyR` (2 фигуры) | 14 740 629 | 1 637 444 | 678 305 |
| л09 `TwqqpRb125sI` (1 фигура) | 10 175 716 | 190 049 | 100 960 |

Карточки одного размера (light=dark по пикселям: л01 2710×1709 и 1580×480 совпадают с выводом ячейки),
фон светлой непрозрачен (alpha 255), тёмной — прозрачен (alpha 0).

Порог D4: л01 — 1 484 369 ≤ 4 186 368 (было 16 224 998 > 7 414 812); л09 — 1 281 487 ≤ 2 725 836
(было 11 457 203 > 3 129 684).

## Проверки

- `python site/build_site.py` → rc 0, `lessons: 24`, `env: lessons 24, slides 494`.
- `python figures/build.py --lesson 01 --verify` и `--lesson 09 --verify` → `OK`; повтор без `--force` → `cache hit`.
- Docker `course-tests:latest`, `-m "not slow"` (`test_ENV01/06/08/09/10/11`): **76 passed, 3 deselected**.
- slow ENV-09 (`test_env_32_two_runs_equal`): **1 passed**.
- Скриншоты чтения л09 в обеих темах (DOM: 12 SVG + 2 PNG-карточки, по одной light/dark):
  `reports-local/shots/env09b-fix3-read-l09-light.png`, `reports-local/shots/env09b-fix3-read-l09-dark.png`.

## Границы

Изменены только разрешённые файлы: `figures/**` (heavy.json, build.py, runner.py, манифесты и артефакты
л01/л09), `env/build.py`, `env/js/render.js`, `tests/test_ENV09.py`. Не тронуты: ноутбуки,
`site/build_site.py`, `env/css/app.css`, `ai-track/`, часы, другие `figures/<slug>/`.
