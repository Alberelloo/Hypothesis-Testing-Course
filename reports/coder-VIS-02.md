# Отчёт кодера — VIS-02: типографика A (Inter + JetBrains Mono) в странице, коде, plotly и фигурах

**Задача:** VIS-02 (спека `specs/VIS-02.md`, ADR 0047 D2 = A, D3; база границ `31027a8`, база содержимого
`dace30a`; ветка `autonomous-merged`, HEAD на момент работы `a550ae1`). **Статус:** реализовано в границах
спеки Т.1–Т.7, прогоны зелёные (Docker — 169 passed / 24 skipped, пропуски — docker-id в `test_ENV28.py`).
Коммит один, сообщение:
`VIS-02: шрифты A — вендоринг woff2, @font-face, --font/--mono, plotly font.family, figures/fonts (TTF), VIS-3 ре-бейзлайн; фигурная часть — VIS-02b`.
Фигурная часть (регистрация шрифтов в `figures/runner.py`/`figures/rc/matplotlibrc`, перевыгонка 24 манифестов)
не делалась — это VIS-02b.

## Что сделано по пунктам спеки

### Т.1. Веб-вендоринг шрифтов (Inter + JetBrains Mono, woff2)

- `env/vendor/fonts/` — 8 вариативных woff2 (по одному файлу на сабсет) + 2 лицензии SIL OFL 1.1
  (`Inter-LICENSE.txt`, `JetBrainsMono-OFL.txt`). Файлы скачаны с Google Fonts (`fonts.googleapis.com`,
  современный UA Chrome) по CSS полного диапазона весов: `Inter:wght@100..900` (v21), `JetBrains+Mono:wght@100..800`
  (v24). Имена: `Inter-{latin,latin-ext,cyrillic,cyrillic-ext}.woff2`,
  `JetBrainsMono-{latin,latin-ext,cyrillic,cyrillic-ext}.woff2`.
- `env/vendor/vendor.json` — 10 новых записей (8 woff2 + 2 лицензии): `file`, `version` (Google `21`/`24` у woff2;
  `4.1`/`2.304` у лицензий из GitHub-релизов), `license` (`SIL OFL 1.1`), `url` (gstatic-URL сабсета; для лицензий —
  raw GitHub, закреплённый тегом `v4.1`/`v2.304`), `sha256` — посчитан кодом по фактическим файлам.
- Вес 8 woff2 = **248 036 Б** (0,24 МБ) — совпало с `reviews/visual-style/adr-0047-facts.md` §2.3–2.4 (сумма
  и каждый размер совпали; расхождений с отчётом нет).
- Лицензии скопированы из `site_out/style-preview/fonts/` (файлы из архивов шрифтов; sha256 совпали с
  `site_out/style-preview/fonts/fonts.json`).

### Т.2. `@font-face` и `--font`/`--mono` в `app.css`

- `env/css/app.css`: 8 объявлений `@font-face` добавлены **до `:root,`** (вне трёх блоков палитры; строки 9–79),
  с комментарием о версиях/лицензиях. `font-family: 'Inter'` с `font-weight: 100 900` и `'JetBrains Mono'`
  с `font-weight: 100 800`, `font-style: normal`, `font-display: swap`, `src: url(...) format('woff2')`,
  `unicode-range` — из CSS Google Fonts (полные диапазоны, перенесены на две строки).
- `src` — относительный путь от `env/css/app.css` к `env/vendor/fonts/`: `url('../vendor/fonts/…woff2')`
  (см. «Расхождения со спекой» п. 1).
- `design/tokens.json`: `themes.light.font` и `themes.dark.font` →
  `"Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif`;
  `themes.*.mono` → `"JetBrains Mono", ui-monospace, SFMono-Regular, "Cascadia Mono", "Segoe UI Mono", Consolas, monospace`.
  Число/имена 30 токенов палитры и `--selection-text` не менялись; дубль «как в системе» обновился генератором.
- `python design/build_tokens.py` обновил три блока палитры `app.css` (6 строк `--font`/`--mono`);
  `@font-face` генератор не тронул.

### Т.3. Токены шрифтов и plotly-тема

- `design/tokens.json`: топ-ключи и `SCHEMA_KEYS` не менялись; в `roles.plotly.light` и `roles.plotly.dark`
  добавлены `"font.family": "font"` и `"font.size": 13` (см. «Расхождения со спекой» п. 3).
- `design/build_tokens.py`: `resolve()` принимает числовую роль (число — как есть), `_js_inline()` печатает
  числа без кавычек. Регион `@tokens` в `env/js/plotly-theme.js` получил
  `font: { color: '#…', family: '"Inter", -apple-system, …', size: 13 }` в обеих темах; вне региона файл не менялся.
  Также исправлен дефект `render_app_css` (потеря перевода строки при росте значения токена, см. «Расхождения со
  спекой» п. 4) — иначе три объявления `--font`/`--mono`/`--figure-bg` сливались в одну строку.

### Т.4. Типоразмеры фигур (D3) — спецификация

Механизм и перевыгонка — VIS-02b (входят в `TOOL_FILES`): `matplotlibrc`/`SETUP_TEMPLATE` (`font.family`, `figure.figsize`,
`font.size`), `figures/runner.py`, `figures/rc/`, `figures/style/*`, `figures/build.py`, `figures/heavy.json`,
`figures/interact.json`, `figures/timeouts.json`, `tests/exec_helpers.py`, `figures/restyle*.py`, `figures/palette.py`,
`figures/fix_dark_svg.py` не тронуты. В VIS-02 зафиксированы только типоразмеры D3 и правило кегля (спека Т.4,
`TALL_ASPECT = 1,6` не меняется); `VIS-6`/`VIS-7` в этой задаче не проверяются.

### Т.5. Ре-бейзлайн `VIS-3`

- `tests/fixtures/vis-01-app-css-baseline.json`: 30/30/30 пар, в каждом блоке изменены ровно 2 шрифтовые пары
  (`font`, `mono`) на новые значения; 28 цветовых пар без изменений.
- `tests/test_VIS01.py`: изменены только VIS-3-тесты (и константы `FONT_STACK`/`MONO_STACK`/`FONT_PAIR_VALUES`,
  docstring VIS-3):
  - `test_inv_3_vis3_fixture_equals_base_parse` — фикстура = разбору `git show dace30a:env/css/app.css`
    с новыми `font`/`mono`; изменены ровно `['font', 'mono']` в каждом блоке;
  - `test_inv_3_vis3_app_css_palette_unchanged` — 30/30/30 пар = фикстуре, 28 цветовых = базе, `font`/`mono` = новым,
    имена/порядок = базе, `system` = `dark`;
  - `test_inv_3_vis3_tokens_equal_fixture` — `themes.*` = фикстуре, шрифтовые пары = новым значениям;
  - `test_inv_3_vis3_transfer_is_byte_exact_vs_base` — `app.css` от `:root,` байт-равен `dace30a`, кроме 6 строк
    `--font:`/`--mono:` (проверяются индент, имя, хвост строки и новое значение); `plotly-theme.js` вне региона @tokens
    байт-равен `dace30a`, в регионе к строкам `font` добавлены только `family`/`size` (ожидаемая строка строится из
    базовой); `dark.mplstyle` байт-равен базе, `light.mplstyle` есть.
  `VIS-1`, `VIS-2`, `VIS-22`, `VIS-23`, `VIS-24` не менялись и зелёные; `list(tokens)`-assert (30 имён, топ-ключи)
  без изменений.

### Т.6. `tests/test_VIS02.py`

Новый файл (479 строк, 10 тестов): инварианты `VIS-4`, `VIS-5` и границы VIS-02 (подробно — docstring файла).
- `VIS-4`: `vendor.json` — по записи на каждый файл `env/vendor/fonts/*`, sha256 = файлу, версии 21/24/4.1/2.304,
  лицензия `SIL OFL 1.1`, вес 248 036 Б, sha256 Inter latin = `7607354f…`; 8 `@font-face` с диапазонами весов,
  unicode-range, `font-display: swap`, относительные `url` в `env/vendor/fonts/` (все файлы есть), внешних http(s)
  нет, объявления до `:root,`; `--font`/`--mono` = стеки Inter/JBM в 3 блоках и `themes.*`; `roles.plotly.*.font.family/size`
  → регион @tokens с `family`/`size`, `build_tokens.py --check` rc=0; собранный бандл (`built_site`) несёт те же
  шрифты и `vendor.json` с совпадающими sha256.
- `VIS-5`: подпроцесс `font_manager.addfont` на `figures/fonts/*.ttf` → `findfont('Inter')` и `findfont('JetBrains Mono')`
  возвращают файлы из `figures/fonts/`; без `addfont` — `NOT FOUND` (отрицательный детектор); `figures/fonts/fonts.json`
  — 6 TTF и лицензии: bytes/sha256/веса/версии 4.1 и 2.304 совпадают с диском, `manifest.json` нет.
- Границы: изменения VIS-02 (дифф от коммита спеки `a550ae1` до закрывающего коммита VIS-02; после коммита — заморожен
  на первом коммите, добавившем `tests/test_VIS02.py`, до коммита — рабочее дерево против `a550ae1`) ⊆ «Разрешённые
  пути» спеки, путей из «Не входит» нет; весь дифф от базы `31027a8` — только унаследованные пути прошлых задач
  (`31027a8..a550ae1`) или разрешённые VIS-02. Детекторы: списки (вне разрешённых / запрещённые / разрешённые пути) и
  синтетическая история в `tmp_path` (путь после закрывающего коммита не влияет, мутант внутри диапазона ловится).

### Т.7. Учётные и документационные файлы

- `tests/README.md`: добавлена строка `tests/test_VIS02.py` (VIS-4/VIS-5/границы); в строке `test_VIS01.py` уточнено
  описание VIS-3 (28 цветовых пар = базе, `font`/`mono` — новые значения, ре-бейзлайн VIS-02).
- `tests/test_ENV01.py`: `ALLOWED_RX` дополнен строками `^tests/test_VIS02\.py$`,
  `^reports/(coder|tester|reviewer)-VIS-02\.md$`, `^reports/cycles/VIS-02-.*\.json$` (строка `^specs/VIS-02\.md$` уже была);
  комментарий блока VIS-02.
- `docs/PROGRESS.md`, `IMPROVEMENT-BACKLOG.md` — не трогались (только форман, DoD).
- `figures/fonts/fonts.json`: метаданные 6 TTF (bytes/sha256/weight/cyrillic_ok) и 2 лицензий; версии GitHub-релизов
  4.1 и 2.304; источники — `site_out/style-preview/fonts/fonts.json`. TTF перенесены из `site_out/style-preview/fonts/`
  (Inter 4.1, JetBrains Mono 2.304, кириллица проверена там же).

## Файлы и строки

| Файл | +/− |
|---|---|
| `design/build_tokens.py` | +8 / −2 (числовая роль, `_js_inline` чисел, сохранение перевода строки в `render_app_css`) |
| `design/tokens.json` | +8 / −4 (font/mono ×2, font.family/size ×2) |
| `env/css/app.css` | +79 / −6 (8 `@font-face` + 73 строки; 6 строк `--font`/`--mono`) |
| `env/js/plotly-theme.js` | +2 / −2 (строки `font` в обеих темах) |
| `env/vendor/vendor.json` | +71 / −1 (10 записей шрифтов/лицензий; формат `indent=1` сохранён) |
| `env/vendor/fonts/*` | новый каталог: 8 woff2 + 2 txt (лицензии) |
| `figures/fonts/*` | новый каталог: 6 TTF + 2 txt + `fonts.json` (125 строк) |
| `tests/fixtures/vis-01-app-css-baseline.json` | +6 / −6 (6 значений font/mono в трёх блоках) |
| `tests/test_VIS01.py` | +79 / −18 (VIS-3) |
| `tests/test_VIS02.py` | новый, 479 строк |
| `tests/README.md` | +2 / −1 |
| `tests/test_ENV01.py` | +6 / −1 |
| `reports/coder-VIS-02.md` | этот отчёт |

Файлы из `TOOL_FILES` и 24 манифеста, фигурные файлы, ноутбуки, `site/build_site.py`, `env/build.py`, `env/*.html`,
`env/js/*` кроме `plotly-theme.js`, ADR, `docs/decisions/**`, `docs/PROGRESS.md`, `IMPROVEMENT-BACKLOG.md` —
не менялись.

## Фактические размеры и sha256

### 8 woff2 (`env/vendor/fonts/`)

| Файл | Байт | sha256 |
|---|---:|---|
| `Inter-latin.woff2` | 48 368 | `7607354f1c7c3affaa83d5efbc70b35528d5f4a9d2976f5537c21a5ffc9caa90` |
| `Inter-latin-ext.woff2` | 85 164 | `8bfb02595f5ea5b0869793008207c2b3cd9f8bebb4760c53f761c23c5d80b110` |
| `Inter-cyrillic.woff2` | 18 780 | `1edcfd00add24ab7d3d5615c581ebcfcb05f18490679092d25ed39551dba086c` |
| `Inter-cyrillic-ext.woff2` | 25 988 | `3dbdfc81234bd786067d769931f1d0906c68d28680f642b5a3f2de7b46abb0fe` |
| `JetBrainsMono-latin.woff2` | 40 404 | `18be452724bfdc236c074ca94a249a7f41a86752c7d04ab258ce9ed5651f6a7e` |
| `JetBrainsMono-latin-ext.woff2` | 15 196 | `79bfdab9ba467e26eea4122e6f2567e188dd8a09a8c730d501fc487c4ab99c6e` |
| `JetBrainsMono-cyrillic.woff2` | 12 108 | `d274604c40757f98f07df623a8b8fb5194508a6fa4f5413a7a107f09e3b7452a` |
| `JetBrainsMono-cyrillic-ext.woff2` | 2 028 | `593ccd6fe36e299e151aeae4521be9bfe83ac487d96d7cdb44f50be4a04041c7` |
| **Итого** | **248 036** | |

### 6 TTF (`figures/fonts/`)

| Файл | Байт | sha256 |
|---|---:|---|
| `Inter-Regular.ttf` | 411 640 | `40d692fce188e4471e2b3cba937be967878f631ad3ebbbdcd587687c7ebe0c82` |
| `Inter-Medium.ttf` | 417 300 | `97ad806f526e41546d46365bb3a393145f75b7b1568913db74549ad8b8dba872` |
| `Inter-SemiBold.ttf` | 419 744 | `78a843fade9d4612a5567302fb595b56976eb5fcebf4fea5a5912d638bafcde3` |
| `Inter-Bold.ttf` | 420 428 | `288316099b1e0a47a4716d159098005eef7c0066921f34e3200393dbdb01947f` |
| `JetBrainsMono-Regular.ttf` | 273 900 | `a0bf60ef0f83c5ed4d7a75d45838548b1f6873372dfac88f71804491898d138f` |
| `JetBrainsMono-Bold.ttf` | 277 828 | `5590990c82e097397517f275f430af4546e1c45cff408bde4255dad142479dcb` |
| **Итого** | **2 220 840** | |

Лицензии: `Inter-LICENSE.txt` 4 380 Б `262481e844521b326f5ecd053e59b98c8b2da78c8ee1bdbb6e8174305e54935a`;
`JetBrainsMono-OFL.txt` 4 399 Б `30f0c136e3c88e422d0791acd97238870f9054a9729bc34cf2ff0d4ed8cac4ad` (в `env/vendor/fonts/`
и `figures/fonts/`). Записи `vendor.json` — с этими же sha256.

## Проверки (дословные последние строки)

1. **Целевой Docker-прогон** (команда из задания; образ `course-tests:latest`, `-m "not slow"`, `-p no:cacheprovider`):

```
SKIPPED [24] tests/test_ENV28.py:262: build.py --verify сверяет id docker-образа
169 passed, 24 skipped in 369.94s (0:06:09)
```

`test_VIS02.py` — 10 passed, `test_VIS01.py` — без изменений логики VIS-1/VIS-2/VIS-22/VIS-23/VIS-24, VIS-3 зелёный;
`test_ENV01.py` (в т.ч. `test_ENV01A_vendor_json`, `test_ENV01A_css_js_no_external`, `test_ENV01E_diff_within_whitelist`) —
зелёный; пропуски только docker-id в `test_ENV28.py`.

2. **Нативный генератор токенов**:

```
$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe design\build_tokens.py --check
design/tokens.json: OK
rc=0
```

3. **Нативная сборка сайта** (после Docker-прогона; фоновых `python -m http.server 8010` не найдено):

```
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 510
site rc=0
```

4. **Шрифты**: скачано 8 файлов, сумма 248 036 Б (совпадает с `adr-0047-facts.md` §2.3–2.4); sha256 посчитаны
   `Get-FileHash`/`hashlib` по фактическим файлам; `font_manager.addfont` + `findfont` в `.venv-tests` находит
   `Inter` → `figures/fonts/Inter-Regular.ttf`, `JetBrains Mono` → `figures/fonts/JetBrainsMono-Regular.ttf`;
   без `addfont` — оба `NOT FOUND`.

## Что не делалось (VIS-02b)

1. Регистрация шрифтов в фигурах: `figures/runner.py` (`SETUP_TEMPLATE`: `font_manager.addfont`, `font.family`),
   `figures/rc/matplotlibrc` (типоразмеры D3, `font.family`), `figures/style/*.mplstyle`, `figures/heavy.json`,
   `figures/interact.json`, `figures/timeouts.json`, `tests/exec_helpers.py`, `figures/build.py`,
   `figures/restyle*.py`, `figures/palette.py`, `figures/fix_dark_svg.py` — не менялись (входят в `TOOL_FILES`;
   правка сделала бы 24 манифеста STALE).
2. Перевыгонка 24 манифестов и SVG/PNG/GIF — VIS-02b; `VIS-6` (кегль ≥ 13 px) и `VIS-7` (aspect) в VIS-02 не
   проверяются и их тестов в `test_VIS02.py` нет.
3. `tests/test_ENV46.py`, `tests/test_ENV28.py`, `tests/test_V8.py`, ноутбуки, `site/build_site.py`, `env/build.py`,
   `env/*.html`, `env/js/*` (кроме `plotly-theme.js`), `env/css/html-output.css`, ADR 0047/остальные ADR,
   `docs/PROGRESS.md`, `IMPROVEMENT-BACKLOG.md` — не менялись.
4. Типоразмеры не применяются к существующим `figsize` (193 ячейки); полное применение — VIS-03/VIS-06/08.

## Расхождения со спекой

1. **Путь `url()` в `@font-face`.** Буква спеки Т.2/§Ф.8: `url('fonts/Inter-latin.woff2')`. Файлы по Т.1 лежат в
   `env/vendor/fonts/`, а `app.css` — в `env/css/app.css`; бандл копирует `env/css` и `env/vendor` рядом
   (`env/build.py::build_bundle`), поэтому `url('fonts/…')` разрешался бы в несуществующий `env/css/fonts/…`.
   Использовано `url('../vendor/fonts/…woff2')` — относительный путь, ведущий в `env/vendor/fonts/` (тест VIS-4
   проверяет именно это). Внешних ссылок нет.
2. **База границ `31027a8..<закрывающий коммит>` включает чужие задачи.** Между закрытием VIS-01 (`31027a8`) и
   коммитом спеки (`a550ae1`) в истории есть коммиты ENV-68/VIS-09/принятия ADR 0047: 22 пути, среди них
   `docs/decisions/0047-visual-language.md`, `specs/VIS-09.md`, `reports/*ENV-68*`, `tests/test_Q29.py` и др. Они не
   входят в «Разрешённые пути» спеки VIS-02, а ADR 0047 в «Не входит». Буквальное «дифф `31027a8..close` ⊆
   Разрешённые пути» невыполнимо без учёта этих коммитов. Граничный тест считает изменения VIS-02 как дифф от
   `a550ae1` (коммит спеки) до закрывающего коммита (заморожен на первом коммите, добавившем `tests/test_VIS02.py`;
   до коммита — рабочее дерево против `a550ae1`), проверяет их ⊆ разрешённых и отсутствие «Не входит», а весь дифф
   `31027a8..close` — как объединение унаследованных путей (`31027a8..a550ae1`) и разрешённых VIS-02. Это описано в
   docstring и `tests/README.md`.
3. **`font.size` для plotly.** Спека оставила точное число на кодера (открытый вопрос). Выбрано `13` px — порог
   читаемости курса «≥ 13 px в колонке 900 px» (D3, VIS-6); `roles.plotly.{light,dark}.font.size = 13`,
   `roles.plotly.*.font.family = "font"` (токен `font` → стек Inter). Генератор дополнен числовой ролью
   (`resolve`, `_js_inline`).
4. **Дефект генератора `render_app_css`.** При росте значения токена (новые стеки `font`/`mono` длиннее прежних)
   строка `out.append(body + line[len(body):])` отрезала перевод строки (`line` короче нового `body`) — три
   объявления `--font`/`--mono`/`--figure-bg` сливались в одну строку. Исправлено: окончание строки (`LF`/`CRLF`)
   сохраняется до подстановки значения (`ending = line[len(body):]`), файлы восстановлены и перегенерированы.
   `design/build_tokens.py` — в разрешённых путях спеки; поведение для прочих строк не изменилось (VIS-1 зелёный).
5. **`VIS-3` — plotly-регион.** Кроме `font`/`mono` в `app.css` Т.3 меняет регион `@tokens` `plotly-theme.js`
   (добавлены `family`/`size`); соответствующий байт-эквивалентный тест VIS-3 переформулирован: вне региона файл
   байт-равен `dace30a`, в регионе к двум строкам `font` добавлены только `family` (стек Inter) и `size: 13`.
6. **Лицензии в `vendor.json`.** Спека Т.1 задаёт `version` Google `21`/`24` для woff2; для лицензий в записях стоят
   версии исходных релизов `4.1` / `2.304` (из `fonts.json`) и `url` — raw GitHub, закреплённый тегом.
7. **`unicode-range` в `@font-face`** перенесён на две строки (валидный CSS; тесты нормализуют пробелы).

## Для формана (вне границ кодера)

- Обновить `docs/PROGRESS.md` (VIS-02 done; фигурная часть — VIS-02b) и статус VIS-02 в `IMPROVEMENT-BACKLOG.md`
  (в т.ч. перенос `VIS-6` на VIS-02b, `VIS-7` — на VIS-06).
- `specs/VIS-02.md` уже в репозитории (коммит `a550ae1`), кодeром не менялся.
