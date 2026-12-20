# Отчёт кодера — VIS-135

**Задача:** VIS-135 · Слайды: пересчёт `autoShrink` после загрузки шрифтов (холодный deep-link 16-14 — 4 px).
**Спека:** `specs/VIS-135.md` (стартовый коммит `7edd436`). **Ветка:** `autonomous-merged`.
**Коммит:** `VIS-135: слайды — пересчёт autoShrink/contentOverflow после document.fonts.ready (loadingdone); холодный deep-link 16-14 → 48/24 без переполнения; tests/test_VIS135.py (VIS-135/136)`.

## Что сделано

### Т.1 — `env/js/deck.js` (+25 строк)

- Строка 75: `let fontsWait = false;` — флаг ожидания `document.fonts.ready` (подписки не копятся).
- Строки 231–251: новые функции (имена фиксированы спекой):
  - `refreshSlideAfterFonts()` (строка 234): `if (!opened || !canvas || !document.fonts || document.fonts.status !== 'loaded') return; renderSlide();` — закрытое вью no-op; `current`/URL/тема/`scrollY`/`fit`/`k` не трогаются.
  - `awaitSlideFonts()` (строка 239): при отсутствии `document.fonts`, `status === 'loaded'` или уже установленном `fontsWait` — выход; иначе `fontsWait = true; document.fonts.ready.then(() => { fontsWait = false; refreshSlideAfterFonts(); });`.
  - `watchSlideFonts()` (строка 248): `document.fonts.addEventListener('loadingdone', refreshSlideAfterFonts)`; промежуточные `loadingdone` при `status !== 'loaded'` отсекает guard в `refreshSlideAfterFonts()`.
- Строка 360: `awaitSlideFonts();` — в конце `renderSlide()` после блока `.deck-overflow`.
- Строка 564: `watchSlideFonts();` — один раз в `main()` после `buildLayer();` до обработчика `resize`.
- `autoShrink()`, `contentOverflow()`, `fit()`, `openSlides()`, `showSlide()`, `closeSlides()` не изменены; `location.reload` не вызывается; `overflow: hidden` и новых литералов кегля нет. Перерисовка идёт существующим `renderSlide()` (сброс inline-переменных `removeProperty` в `autoShrink` + повторный замер/пометка).

### Т.2 — `tests/test_VIS135.py` (новый, 8 тестов)

Свои CDP/JS-helper'ы; `_open_slide` из `test_VIS09f.py` не используется; инфраструктура `test_ENV26` (`_headless`/`_static_server`/`_evaluate`/`_wait`); без браузера браузерные тесты `skip`; факты — `site_out/vis135/` (ignored). Литерала числа слайдов в файле нет (ENV-181).

- `test_inv_vis135_structure_and_detectors` — структурный страж (три функции, guard'ы `opened`/`canvas`/`status === 'loaded'`, `document.fonts.ready.then`, `fontsWait`, `loadingdone`, `awaitSlideFonts()` после блока `.deck-overflow`, ровно один `watchSlideFonts();` в `main()` между `buildLayer()` и `resize`, `autoShrink`/`contentOverflow`/`fit` байт-равны `7edd436`) + мутанты: убран `watchSlideFonts();`, убран `awaitSlideFonts();`, убран `renderSlide()` из `refreshSlideAfterFonts`, снят guard `status`, потерян `loadingdone`, правка `autoShrink`, вызов `awaitSlideFonts()` до пометки — все красные; база `7edd436` страж не проходит (не вакуумен).
- `test_inv_vis135_browser_cold_deep_link_16_14` — холодный путь: свежий `_headless()`, `Network.setCacheDisabled(true)` до `Page.navigate`, метрики 1280×900 **до** навигации, прямой `…/read.html?view=slides&slide=14#l16`, шрифты `*vendor/fonts/*.woff2` придержаны `Fetch.enable` до `.deck-title` и отпущены `Fetch.continueRequest`; **resize не шлётся**. `loadingdone` при `status === 'loading'` состояние не меняет; после `fonts.status === 'loaded'` и `fonts.ready` без resize: **title 48px = 2N, body 24px = N**, `contentBottom 803 ≤ body.clientHeight 832`, индикатор **false**, URL `?view=slides&slide=14#l16` сохранён, `k = 0.666667`; после `fonts.ready` — те же значения; два `loadingdone` состояние (`title/body/переполнение/индикатор/URL/тема/scrollY/fit/k/titleText`) не меняют.
- `test_inv_vis135_browser_cold_deep_link_02_19` — отдельный свежий профиль, `?view=slides&slide=19#l02`: **60/32**, `contentBottom 795 ≤ body.clientHeight 821`, индикатор false, URL сохранён.
- `test_inv_vis135_browser_warm_path` — свежий профиль → `read.html#l16` → `#cell-62` в видимую область → клик `#btn-slides` без resize: 16-14 — **48/24**, индикатор false; `read.html#l02` → `#cell-110` → слайд 19: **60/32**, индикатор false; закрытое вью на два `loadingdone` — no-op (`.deck-canvas` нет, URL/чтение не изменились).
- `test_inv_vis135_browser_detector_neutralized_refresh` — копия бандла с нейтрализованным `refreshSlideAfterFonts()` (ранний `return`), холодный 16-14: без пересчёта title/body 48/24, но **индикатор переполнения остаётся true** (приёмочное условие «48/24 + нет переполнения/индикатора» красное) — детектор не вакуумен.
- `test_inv_vis136_task_boundaries` — окно коммитов `VIS-135:` от `7edd436`: дифф ⊆ разрешённых путей; обязательные пути (`env/js/deck.js`, `tests/test_VIS135.py`, `tests/test_ENV01.py`, `tests/README.md`, `reports/coder-VIS-135.md`) в диффе; `tests/test_VIS09b/09d/09e/09f.py` байт-равны `7edd436`; `autoShrink`/`contentOverflow`/`fit` не изменены; `test_ENV01.py` ровно +4/-0 строки и ровно три новых шаблона VIS-135; ноутбуки/`figures/**`/`design/**`/`env/**` кроме `deck.js`/ADR/бэклог/PROGRESS в дифф задачи не входят.
- `test_inv_vis136_detector_synthetic_history` — синтетическая история: учётный коммит исключается, коммит задачи с запрещённым путём и «учётный» коммит с не-учётным путём ловятся.
- `test_inv_vis136_detector_allowlist_and_checks_removed` — лишний шаблон `ALLOWED_RX`, удаление шаблона VIS-135, лишняя строка `test_ENV01`, правка замороженного теста, правка `autoShrink`, снятие `renderSlide()` в `refresh` — красные.

### Т.4 — документация и учёт

- `tests/test_ENV01.py`: +4/-0 строки перед `]` — `^tests/test_VIS135\.py$`, `^reports/(coder|tester|reviewer)-VIS-135\.md$`, `^reports/cycles/VIS-135-.*\.json$` и комментарий-строка (спека `^specs/VIS-135\.md$` уже была в `7edd436`).
- `tests/README.md`: запись VIS-135 в «Историю правок» после VIS-09f.

## Границы

Изменены только разрешённые пути: `env/js/deck.js`, `tests/test_VIS135.py` (новый), `tests/test_ENV01.py` (+4 строки), `tests/README.md`, `reports/coder-VIS-135.md`. `env/css/app.css`, `env/build.py`, `render.js`/`read.js`, ноутбуки, `figures/**`, `design/**`, `course_viz/**`, `TOOL_FILES`, `specs/**`, ADR, бэклог/PROGRESS, существующие тесты (кроме +строк ENV01) не тронуты. `research/` (untracked) не трогался. `site_out/vis135/` — ignored, в коммит не входит.

## Прогоны

### Chrome нативно (`tests/test_VIS135.py -k browser`)

```
....                                                                     [100%]
4 passed, 4 deselected in 22.39s
```

Факты (`site_out/vis135/browser-cold-16-14.json`, `browser-cold-02-19.json`, `browser-warm-path.json`, `browser-detector-neutralized.json`):

| Сценарий | title | body | contentBottom / body.clientHeight | индикатор | URL |
|---|---|---|---|---|---|
| Холодный 16-14 (после шрифтов, без resize) | 48px | 24px | 803 / 832 | false | `?view=slides&slide=14#l16` |
| Холодный 16-14 после `fonts.ready` | 48px | 24px | — | false | то же |
| Холодный 16-14 после двух `loadingdone` | 48px | 24px | 803 / 832 | false | то же |
| Холодный 02-19 | 60px | 32px | 795 / 821 | false | `?view=slides&slide=19#l02` |
| Тёплый 16-14 (`#cell-62` → `#btn-slides`) | 48px | 24px | 803 / 832 | false | `?view=slides&slide=14#l16` |
| Тёплый 02-19 (`#cell-110` → `#btn-slides`) | 60px | 32px | 795 / 821 | false | `?view=slides&slide=19#l02` |
| Детектор (пересчёт нейтрализован) | 48px | 24px | 803 / 832 | **true** | `?view=slides&slide=14#l16` |

До загрузки шрифтов (придержаны `Fetch`) замер: 48/24, индикатор true, `fonts: loading`; два `loadingdone` при `status !== 'loaded'` состояние не изменили.

### Docker (набор из Т.3/Т.4)

Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS135.py tests/test_VIS09f.py tests/test_VIS09e.py tests/test_VIS09d.py tests/test_VIS09b.py tests/test_ENV01.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Итог: **3 failed, 83 passed, 22 skipped in 166.69s (0:02:46)**. Красные — три устаревших стража `test_ENV01`-allowlist в замороженных файлах (см. «Расхождения», п. 4):
`test_VIS09f.py::test_inv_vis134_boundary_task_diff_and_frozen_corpus`,
`test_VIS09f.py::test_inv_vis134_guards_not_weakened_and_detectors`,
`test_VIS09e.py::test_inv_127_guards_not_weakened`.
Целевые проверки регресса Т.3 + `test_ENV01E` отдельным прогоном в Docker:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS135.py <VIS-28/29, VIS-100/101, VIS-124/125, VIS-130/132/133, test_ENV01E> -q -m "not slow" -p no:cacheprovider -rfEs
. ssss................... [100%]
20 passed, 4 skipped in 55.59s
```
(4 skipped — браузерные сценарии в Docker без Chrome.)

Нативные Chrome-прогоны:
```
.venv-tests\Scripts\python.exe -m pytest tests/test_VIS135.py -k browser -q -p no:cacheprovider -rfEs
.... [100%]
4 passed, 4 deselected in 22.39s

.venv-tests\Scripts\python.exe -m pytest tests/test_VIS09f.py tests/test_VIS09e.py tests/test_VIS09b.py -k browser -q
................ [100%]
16 passed, 47 deselected in 313.18s (0:05:13)
```
Нативная сборка/токены (после Chrome):
```
python site/build_site.py → env: lessons 24, slides 513, rc 0
python design/build_tokens.py --check → design/tokens.json: OK, rc 0
```

## Расхождения со спекой (честно)

1. **Детектор и 52/24.** Спека ожидает, что при нейтрализованном пересчёте холодный 16-14 даст 52/24. В этом окружении Chrome при удержании всех `*vendor/fonts/*.woff2` через `Fetch` до `.deck-title` fallback-замер даёт **48/24 + индикатор переполнения true** (лестница `autoShrink` доходит до полов 2N/N, но переполнение остаётся), а не 52/24 (52/24 + 4 px — состояние гонки без удержания). Поведенческий детектор от этого не ослабевает: без пересчёта приёмочное условие «48/24 + нет переполнения и индикатора» красное (`indicator true`), тест ловит дефект. Удержание шрифтов оставлено для детерминизма (спекой разрешено).
2. **`test_ENV01.py` «ровно +4 строки».** В базе `7edd436` уже есть `^specs/VIS-135\.md$` (и 2 строки комментария), а недостающих шаблонов три. Чтобы дифф от базы был ровно `+4/-0`, добавлены три шаблона и одна строка комментария; проверка в `test_inv_vis136_task_boundaries` фиксирует ровно три новых шаблона и `+4/-0`.
3. **Тёплый путь и `scroll-margin-top`.** В чтении `.read [id] { scroll-margin-top: 1.25rem; }` оставляет сверху 1.25rem предыдущей ячейки, и `scroll-spy` выбирает предыдущий слайд. В тесте после `scrollIntoView({block:'start'})` прокрутка доводится на `rect.top + 2`, чтобы `#cell-62`/`#cell-110` были первой видимой ячейкой; resize не шлётся. Ожидания (48/24, 60/32) не менялись.
4. **Невыполнимое требование Т.3/Т.4 vs VIS-136 (красные 3 стража).** Т.4 требует «ровно +4 строки» в `tests/test_ENV01.py` (`ALLOWED_RX`), а VIS-136/T.3 запрещают менять `tests/test_VIS09e.py`/`tests/test_VIS09f.py` (байт-равны `7edd436`). При этом в них есть стражи, жёстко фиксирующие allowlist `test_ENV01`: `test_VIS09e.py::_env01_guard_problems` (база `8ebcf37`, `cur_rx[len(base_rx):] == VIS09F_ENV01_EXTRAS` и diff ровно `+3/-0`) и `test_VIS09f.py::test_inv_vis134_boundary_task_diff_and_frozen_corpus` (`_line_diff_counts(base_env01, cur_env01) == (3, 0)`). Любая строка VIS-135 в `ALLOWED_RX` их неизбежно красит. По границам спеки эти тесты не тронуты (байт-равны `7edd436`), их проверки не ослаблены — расхождение зафиксировано здесь; нужно решение формана (либо разрешить ре-бейзлайн этих двух стражей с обновлением баз/ожиданий, либо пересмотреть Т.4/Т.3). Три красных теста — только эти стражи; целевые проверки VIS-28/29, 100/101, 124/125, 130/132/133, VIS-135/136 и `test_ENV01E` зелёные.

## Круг 2 (2026-12-20) — Т.5: ре-бейзлайн стражей allowlist

Решение формана: в `specs/VIS-135.md` добавлен раздел «Уточнение формана (2026-12-20): Т.4/+4 строки и стражи allowlist в `test_VIS09e.py`/`test_VIS09f.py`» (Т.5). Блокер расхождения 1 снят.

Изменено (только разрешённые T.5 места):
- `specs/VIS-135.md`: раздел Т.5 (добавлен форманом, включён в коммит).
- `tests/test_VIS09e.py`:
  - `VIS135_ENV01_BASE = '7edd436'`; `VIS135_ENV01_EXTRAS` (4 строки: комментарий + 3 шаблона); `VIS135_ENV01_RX`; `VIS09F_ENV01_EXTRAS` → `VIS09F_ENV01_RX` (3 шаблона VIS-09f, нужны для проверки блока); `VIS09F_ENV01_BASE = '8ebcf37'` сохранён (его проверяет VIS-134 `test_VIS09f`); добавлены `VIS135_ENV01_SPEC_LINES`/`VIS09F_ENV01_ADDED` для точного списка строк ветки `8ebcf37`.
  - `_env01_guard_problems`: для базы `7edd436` — diff ровно `+4/-0` (3 шаблона + 1 комментарий), добавленные строки сверяются точно; блоки VIS-09e (4), VIS-09f (4), VIS-135 (4) присутствуют ровно по одному разу; недостающие/лишние строки — красные. Для вызова из замороженного `test_VIS09f.py` (база `8ebcf37`) — ровно `+10/-0` с точным списком строк (VIS-09f 3 + коммит спеки VIS-135 3 + VIS-135 4), без ослабления.
  - `test_inv_127_guards_not_weakened`: `base_env01` читается из `VIS135_ENV01_BASE` (`7edd436`), docstring обновлён; прочие проверки не тронуты.
- `tests/test_VIS09f.py`: только VIS-134 `_line_diff_counts` — `(3,0)` → `(10,0)` (+ комментарий). Остальные узлы файла байт-равны `7edd436`.
- `tests/test_VIS135.py`: VIS-136 — разрешённые пути += `tests/test_VIS09e.py`, `tests/test_VIS09f.py`; `tests/test_VIS09b/09d.py` по-прежнему байт-равны базе; `_vis09e_rebaseline_problems`/`_vis09f_rebaseline_problems` проверяют, что изменения лежат только в разрешённых T.5 местах (AST + построчные диапазоны); детекторы ре-бейзлайна: удаление строки блока (VIS-09e/VIS-09f/VIS-135), лишняя строка, правка 09e/09f вне разрешённых мест, откат `(10,0)`→`(3,0)` — красные.
- `tests/README.md`: запись VIS-135 дополнена T.5.

Расхождение по числу в T.5: указано `(3,0) → (7,0)` (VIS-09f 3 + VIS-135 4). Фактический diff `8ebcf37 → HEAD` для `tests/test_ENV01.py` — **+10/-0**: помимо 3 строк VIS-09f и 4 строк VIS-135 есть ещё 3 строки коммита спеки `7edd436` (2 комментария + `^specs/VIS-135\.md$`). Поэтому в `test_VIS09f` ожидание `(10,0)`; `(7,0)` недостижимо без удаления строк. Для базы `7edd436` в `_env01_guard_problems` — ровно `+4/-0`, как в T.5.

Прогоны круг 2:
- Docker, точечно (`tests/test_VIS135.py`, `test_VIS09e::test_inv_127_guards_not_weakened`, `test_VIS09f::test_inv_vis134_boundary_task_diff_and_frozen_corpus`, `test_VIS09f::test_inv_vis134_guards_not_weakened_and_detectors`, `-k "not browser"`): `7 passed, 4 deselected in 148.66s (0:02:28)`.
- Docker, полный набор (`tests/test_VIS135.py tests/test_VIS09f.py tests/test_VIS09e.py tests/test_VIS09d.py tests/test_VIS09b.py tests/test_ENV01.py -q -m "not slow"`): `86 passed, 22 skipped in 173.13s (0:02:53)` — всё зелёное (headless skip).
- Docker, чистое дерево (`tests/test_VIS09e.py tests/test_VIS09f.py tests/test_ENV01.py -q -m "not slow"`): `43 passed, 10 skipped in 198.69s (0:03:18)`.
