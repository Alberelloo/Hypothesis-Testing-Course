# Отчёт кодера VIS-11

**Задача:** VIS-11 — ADR: колода презентации (D3.1 в ADR 0034, ревизия 4) и типографика слайда (D8 в ADR 0047,
ревизия 9); ре-бейзлайн пинов «ревизия 8» → «ревизия 9» (VIS-22/25/73).
**Спека:** `specs/VIS-11.md` (Т.1–Т.6). **База:** HEAD `c3d9f03`, ветка `autonomous-merged`.
**Статус:** реализовано Т.1–Т.6; прогоны зелёные; коммит один, не запушен.

## Что сделано

### Т.1 — ADR 0047, D8 «Типографика слайда», ревизия 9

- `docs/decisions/0047-visual-language.md`, шапка (строка 3): `ревизия 8` → `ревизия 9` (статус «принято»,
  «утверждён заказчиком 2026-12-18» сохранены).
- `### D8. Типографика слайда` — строки 177–201, после D7 (строка 157) и перед `## Альтернативы` (строка 203);
  D1–D7 не тронуты и не перенумерованы. Состав D8: токены `slide.*` (холст 1920×1080, pad 96, min_width 1280,
  кегли 64/44/36/24, N = `font.min` 24, hero 280/1.2, layout 2/70); 13 переменных `--slide-*` в `app.css` до
  первого `:root,`; масштаб `k = min(vw/w, vh/h)`, `transform: scale(k)`, `transform-origin: 0 0`; hero-правило
  (`1 фигура` & `text_chars ≤ 280` & `aspect > 1.2` & `кегль × slot_w/900 ≥ N`, `slot_w = 1920 − 2·96 = 1728`,
  `SLIDE_FIG_VB = 900`); отрицания (код не показывается; `notes` нет; печать/PDF — нет; «Вести» не возвращаются);
  ссылки VIS-27…30, VIS-35…37, VIS-70…73, VIS-82. Каждый абзац с единицами измерения несёт ссылку-источник
  (`design/tokens.json`, VIS-3, VIS-27, VIS-30, VIS-37, VIS-82) — VIS-22 `numbers_with_units` зелёный.
- «Инварианты», строка 238: `VIS-22: ADR — принято (ревизия 8), D1–D7` → `принято (ревизия 9), D1–D8`.
- «История ревизий», строка 331: добавлена строка `| 9 | 2026-12-19 | D8 «Типографика слайда» (…) | VIS-11 (…) |`
  дословно по спеке (с `VIS-09b/09c` и `VIS-11`).
- Историческая строка «Решения заказчика» п. 3 (`подтверждено (ревизия 8)`) не менялась.

### Т.2 — ADR 0034, D3.1 «Колода презентации», ревизия 4

- `docs/decisions/0034-lecture-environment.md`, шапка (строка 3): `ревизия 3` → `ревизия 4`; статус
  «черновик на утверждение заказчиком» сохранён.
- «Контекст», п. 8 (строка 41): «Что меняется относительно ревизии 3: добавлен D3.1 „Колода презентации“
  (решение заказчика 2026-12-18; реализовано в VIS-09b/09c)». Отдельной «Истории ревизий» нет.
- `### D3.1. Колода презентации` — строки 71–90, сразу после D3, перед D4 (строка 92); D4–D8 не перенумерованы.
  Состав: режим «Слайды»; `deck = {'split': 'auto'|'marked', 'draft': bool, 'slides': [...]}` (аддитивно,
  `schema_version` 2); `marked` (по `metadata.slideshow`, роли slide/subslide/fragment; notes/skip не входят;
  `draft: false`); `auto` (1:1 чтение, `draft: true`, нестираемая пометка); чтение не зависит от меток
  (`_strip_slideshow`, VIS-83); `deck_slides` в `env/manifest.json` `lessons[*]`; `layout`/`layout_error`
  в `env/build.py` (`_deck_layout`/`_deck_marked_slides`); факты корпуса: 02/16 marked (20/16), 22 auto (464),
  сумма `deck_slides` — 500, чтение — 513 (л02 — 30, л16 — 19), hero — `l08[18]` (кегль SVG 24,68 ≥ 24);
  «Вести» отменены → ADR 0047 D6; инварианты VIS-27…VIS-37, VIS-70…VIS-73, VIS-77…VIS-83.

### Т.3 — ре-бейзлайн пинов (не ослабление)

- `tests/test_VIS01.py`: строки 1, 31, 692, 695, 696, 699 — `'ревизия 8'` → `'ревизия 9'`; строки 31, 696 —
  `D1–D7` → `D1–D8`; строка 700 — `range(1, 8)` → `range(1, 9)`. Итого 7 строк, `git diff` — только VIS-22.
- `tests/test_VIS09a.py`: строки 260, 271, 272, 333 — `'ревизия 8'` → `'ревизия 9'` (все 4 места).
- `tests/test_VIS09b.py`: строка 1458 — needle `('ревизия 8', 'VIS-22 «ревизия 8» не найден')` →
  `('ревизия 9', 'VIS-22 «ревизия 9» не найден')`; плюс вынужденное расширение стража VIS-73 — см. «Расхождения».
- `tests/test_VIS02b.py` не тронут. VIS-1/2/3 и прочие функции `test_VIS01.py` не тронуты.

### Т.4 — `tests/test_VIS11.py` (новый)

9 тестов (по одному на VIS-84…VIS-87 + детекторы мутантов), читает ADR 0034/0047, `design/tokens.json`,
`env/build.py` (текст), `env/css/app.css`, `env/js/deck.js`, исходники тестов-стражей; **без** импорта
`site/build_site.py` и **без** литерала `slides <число>`/`deck_slides <число>` (ENV-181-сканер по `tests/*.py`
находок в новом файле не даёт):

- `test_vis84_adr0034_deck_section_and_revision4` — VIS-84 (D3.1 после D3/до D4, D1–D8 на месте, шапка
  «черновик … ревизия 4», пометка «что меняется», состав D3.1, `_strip_slideshow`/`deck_slides`/
  `draft: mode == 'auto'`/`SLIDE_FIG_VB = 900` в `env/build.py`);
- `test_vis85_adr0047_d8_section_and_revision9` — VIS-85 (D8 после D7/до «Альтернатив», шапка «ревизия 9»,
  строка 9 истории с D8 и VIS-09b/09c/11, термины VIS-22, строка VIS-22 «ревизия 9, D1–D8»);
- `test_vis86_d8_consistent_with_tokens_and_code` — VIS-86 (все числа D8 читаются из `tokens.json` — не литерал
  теста; N = `slide.font.min`; canvas/pad/шрифты/hero/layout; `--slide-*` до `:root,`; `k = min(vw/w, vh/h)`;
  `transform: scale(k)`; «код … не показывается»; «печать/PDF — нет»; hero-кегль ≥ N, `slot_w`, `SLIDE_FIG_VB`);
- `test_vis87_pins_rebased_not_weakened` — VIS-87 (VIS-22/25/73 «ревизия 9», `range(1, 9)`, D1–D8, все 28 функций
  `test_VIS01.py` на месте, условия VIS-25/73 не ослаблены);
- `test_vis87_vis01_diff_limited_to_vis22_rebaseline` — VIS-87: дифф `tests/test_VIS01.py` от коммита спеки
  `c3d9f03` — только три разрешённые замены (иначе красный; при отсутствии git-объекта — skip);
- `test_vis84_detectors_mutants_are_caught`, `test_vis85_detectors_mutants_are_caught`,
  `test_vis86_detectors_mutants_are_caught`, `test_vis87_detectors_weakening_is_caught` — детекторы: снят D3.1 /
  D3.1 после D4 / нет «marked» / нет ревизии 4 / нет пометки / нет 500 / нет ADR 0047 D6 / нет `_strip_slideshow`
  в build.py / перенумерован D4; снят `### D8` / нет «ревизия 9» / нет строки истории 9 / потерян Inter / строка
  VIS-22 без D1–D8; N или canvas ≠ токену / нет `--slide-*` / deck.js без min или scale / нет отрицаний / нет
  `k = min` / hero-кегль < N / неверное число переменных; возврат «ревизия 8», `range(1, 8)`, D1–D7, откат
  needle VIS-73, снятие VIS-3 в VIS-73, удаление функции VIS-1, ослабление VIS-22 вне разрешённых замен.

### Т.5 — `tests/test_ENV01.py`

- `ALLOWED_RX`: `^specs/VIS-11\.md$` уже был в HEAD (коммит спеки `c3d9f03`); добавлены
  `^tests/test_VIS11\.py$`, `^reports/(coder|tester|reviewer)-VIS-11\.md$`, `^reports/cycles/VIS-11-.*\.json$`;
  комментарий обновлён на «ревизия 9». Покрытие остальных изменённых путей уже было: `docs/decisions/0034-*.md`
  (строка 515), `docs/decisions/0047-*.md` (940), `tests/test_VIS01.py` (942), `tests/test_VIS09a.py` (950),
  `tests/test_VIS09b.py` (1014), `tests/README.md` (572).

### Т.6 — `tests/README.md`

- Строка 170: «ADR 0047 утверждён — ревизия 8» → «ревизия 9»; «утверждён (ревизия 7 …)», `D1–D7` → «ревизия 9»,
  `D1–D8`.
- Строка 179: «(ревизия 8: …)» → «(ревизия 9: …)».
- Строка 465 (история VIS-02b «ревизия 7 → 8») не менялась.
- После описания `test_VIS09c.py` (строка 466) добавлено описание `tests/test_VIS11.py` (строка 467); в конец
  «Истории правок» (после VIS-10, строка 468) — запись VIS-11 (строка 469).

## Прогоны

Перед прогонами проверены утечки `python -m http.server 8010` (`Get-CimInstance Win32_Process`, фильтр по
CommandLine): процессов нет (до и после); порт 8765 не трогался.

Docker (`course-tests:latest`), полный контур:
`tests/test_VIS11.py tests/test_VIS01.py tests/test_VIS09a.py tests/test_VIS09b.py tests/test_VIS09c.py
tests/test_ENV01.py tests/test_VIS02b.py tests/test_VIS06.py tests/test_VIS07.py tests/test_VIZ_figures.py
tests/test_AI_core_untouched.py -q -m "not slow" -p no:cacheprovider -rfEs` — последние строки:

```
SKIPPED [6] tests/test_VIS09b.py:1617: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS02b.py:657: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [3] tests/test_VIS06.py:181: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [3] tests/test_VIS07.py:444: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [3] tests/test_VIS07.py:655: build.py --verify сверяет id docker-образа (нужен docker)
290 passed, 16 skipped, 25 deselected in 1513.03s (0:25:13)
```

Точечно `tests/test_VIS09b.py -k vis73` (после правки стража VIS-73):

```
...                                                                      [100%]
3 passed, 32 deselected in 1.51s
```

Нативно (после Docker):

```
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 513
rc=0
```

`design/build_tokens.py --check`:

```
design/tokens.json: OK
rc=0
```

## Не ослаблено — что именно изменено

- `tests/test_VIS01.py` (VIS-22): 7 строк — только `'ревизия 8'`→`'ревизия 9'` (1, 692, 695, 699), `D1–D7`→`D1–D8`
  (31, 696), `range(1, 8)`→`range(1, 9)` (700). Ассерт
  `'принято' in head.lower() and re.search(r'утвержд', head.lower()) and 'ревизия 9' in head.lower()` сохранён;
  список терминов VIS-22 и цикл по D1–D8 сохранены; VIS-1/2/3/23/24 и остальные функции не тронуты
  (`git diff -- tests/test_VIS01.py` — только VIS-22; проверка `test_vis87_vis01_diff_limited_to_vis22_rebaseline`).
- `tests/test_VIS09a.py` (VIS-25): 4 строки — только номер ревизии в докстрингах и проверке; условия D6
  (`«Вести»`, «не возвращаются», `presenter.html`, `audience.html`, `ENV-20 п. 4`, `ENV-84`, `ENV-97`) и строка 6
  истории ревизий не менялись.
- `tests/test_VIS09b.py` (VIS-73): needle переведён на «ревизия 9»; добавлен `_vis11_rebase_line` и допуск в
  `_vis01_rebase_problems` только для трёх точных замен ре-бейзлайна VIS-22 вне `VIS3_FN`; проверки VIS-3
  (палитра light/dark/system, шрифты, version, `:root,`) не менялись; прежние детекторы VIS-73 (`vis73` — 3 passed)
  по-прежнему ловят снятие проверки палитры и 9-й ключ tokens.json. Любая иная правка `tests/test_VIS01.py` вне
  `VIS3_FN` и любая правка VIS-3 — красная (проверяется `test_vis87_detectors_weakening_is_caught`).
- `tests/test_VIS02b.py` — без изменений; ноутбуки, `design/**`, `env/**`, `figures/**`, `specs/**`,
  `course_viz/**`, `site/build_site.py`, бэклог и `docs/PROGRESS.md` не тронуты.

## Расхождения со спекой

1. **VIS-73: одной строки 1458 недостаточно (спека не учла конфликт стража).** `tests/test_VIS09b.py`
   `_vis01_rebase_problems(old, new)` сравнивает `tests/test_VIS01.py` с базой `4d855ab` и запрещает любые правки
   вне `test_inv_3_vis3_tokens_equal_fixture`. Ре-бейзлайн VIS-22 по Т.3 меняет 7 строк вне этой функции, и без
   правки стража два теста `vis73` краснеют (14 сообщений «ре-бейзлайн VIS-3 изменил строку вне …»). Сделано
   возможное: в `tests/test_VIS09b.py` (VIS-73) добавлена функция `_vis11_rebase_line` и допуск в
   `_vis01_rebase_problems` — вне `VIS3_FN` допускаются **только** точные замены «ревизия 8»→«ревизия 9»,
   D1–D7→D1–D8, range(1, 8)→range(1, 9); все прочие правки вне `VIS3_FN` и все правки внутри `VIS3_FN` вне
   `_allowed_vis3_line` — по-прежнему нарушения. Это расширение сверх буквы Т.3 (в Т.3 указана только строка
   1458), но не ослабление: проверяется, что ре-бейзлайн не задел VIS-3, а VIS-22 отдельно проверяется
   `tests/test_VIS11.py` (VIS-87). Без этого пункта критерий «прогоны зелёные» невыполним.
2. **Т.5: `^specs/VIS-11\.md$` уже был в `ALLOWED_RX`** (коммит спеки `c3d9f03`), поэтому добавлены только
   3 новые строки (test_VIS11, отчёты, циклы) и обновлён комментарий; по существу требования Т.5 выполнены.
3. **`test_VIS11.py` читает базу `c3d9f03` для дифф-проверки VIS-01**; при отсутствии git-объекта тест делает
   `skip` (в проверенном контуре git и база доступны, тест прошёл). Это не ослабление: структурные проверки
   VIS-87 остаются.
4. **T.6: нумерация строк после вставки** — описание `test_VIS11.py` встало на строку 467 (после VIS-09c),
   запись в «Историю правок» — в конец файла (строка 469, после VIS-10, который был последней строкой 467 до
   вставки); историческая строка 465 не тронута.

## Границы

Изменены только разрешённые спекой пути: `docs/decisions/0034-lecture-environment.md`,
`docs/decisions/0047-visual-language.md`, `tests/test_VIS01.py` (VIS-22), `tests/test_VIS09a.py` (VIS-25),
`tests/test_VIS09b.py` (VIS-73), `tests/test_VIS11.py` (новый), `tests/test_ENV01.py` (`ALLOWED_RX`),
`tests/README.md`, `reports/coder-VIS-11.md`. `research/` — чужие untracked, не трогал.
