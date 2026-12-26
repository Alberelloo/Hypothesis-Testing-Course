# L01-03 · Отчёт кодера

**Дата:** 2026-12-26 · **Ветка:** `main` (локально, без push) · **База:** `23f7927f` · **Спека:** [specs/L01-03.md](../specs/L01-03.md).

## Коммиты

| Роль | Короткий hash | Полный hash | Состав |
|---|---|---|---|
| 1. Код, тесты, документы, спека | `880a4212` | `880a4212f9ca40154dc2c9530362ac89cbc0d2d8` | `env/{css/app.css,js/render.js,build.py,README.md}`, тесты, ADR 0055, PROGRESS, L01-02, `specs/L01-03.md` |
| 2. Boundary-снимок | `a84a7a7d` | `a84a7a7d0a99755aedf2a385c2d4fd69987ffed9` | только константы `L0103 = '880a4212'` в 28 тестах; 28 insertions / 28 deletions |
| 3. Отчёт и фиксация hash | hash этого коммита — `git log -1` | — | `reports/L01-03-coder.md`, фактические hash в PROGRESS, две точечные правки тестов |

После второго коммита третий меняет только документы и тесты; `env/` больше не менялся. Рабочая ветка — `main`; push не делался. Временный baseline-worktree удалён (`git worktree list` — только основной).

## Исправительный круг 1 по errata §8

**Коммит 4:** `__R2_HASH4__` — код, тесты, документы и `specs/L01-03.md` §8. **Коммит 5:** boundary-снимок (hash — `git log -1`), заменил `880a4212` → hash коммита 4 во всех 28 файлах; `git grep 880a4212 tests/` пуст. `env/css/app.css` и `env/build.py` в этом круге не менялись.

- **B1 откачен.** В `tests/test_VIS21.py` признано несанкционированным и удалено расширение `ALLOWED_RX` (9 регулярок в 8 строках, hunk от `f3e27e60`). Осталась только подстановка снимка `L0103`/`L0103_ENV` для `css/render` и разделение с `MATH01_ENV` (read/presenter). Whitelist VIS-21/VIS-26 не расширялся; `test_vis176_boundaries_only_vis21_paths` остаётся красным из-за baseline-путей, как и до круга.
- **R1 применён.** `renderMarkdown` больше не вызывает `wrapListScroll`. Он вызывается из `renderCellList` дважды под `if (container.closest('.read'))` — после `renderPracticeList` (ветка практики) и после обычного цикла. `read.js/deck.js/presenter.js/audience.js`, CSS и `build.py` не менялись. Вне `.read` обёрток 0: deck l01 все 23 слайда, audience («Бутстреп t-статистики»), presenter `#stage`, `#next`, `#notes`. Пиксели против baseline-env `23f7927f`: presenter `#stage` — **0 px**, audience slide4 — **0 px**, deck slide9 — **0 px**.
- **Новые проверки §8.2(в):** `test_l0103_no_wrappers_outside_read_all_views`, `test_l0103_deck_slide9_pixels_equal_baseline`, `test_l0103_presenter_and_audience_pixels_equal_baseline`, `test_l0103_synthetic_stress_wrapper_scrolls_at_390`, `test_l0103_unconditional_render_markdown_wrapper_mutant_is_red`; прежний `test_l0103_slides_wrapper_is_inert` заменён более строгим «0 обёрток вне `.read`». Стресс I8(в): synthetic tight-`li` с inline KaTeX шире колонки на 390 → wrapper scrollable (`sw > cw`), `documentElement.scrollWidth <= clientWidth`, `li overflow: visible`. Мутант с возвращённым безусловным вызовом в `renderMarkdown` даёт обёртки в deck → детектор красный.
- **Итоговые прогоны:** `tests/test_L01_03.py` — **22 passed in 214.13 s** (все 18 прежних не ослаблены, 4 новых теста/рефакторинг I9); сборка `python site/build_site.py` — **rc 0**, 24 занятия, 24 data-json, версия статики **`011f112f2c70`**, sha256 `app.css` прежний `7849bb94…5584b9`. `test_VIS21` после отката — только baseline-падение whitelist. Полный 35-файловый after не запускался (по указанию формена; тестер по §8.3).

## Что реализовано

- **CSS (§2.1–2.2).** Из `env/css/app.css` удалены три правила для `li` (VIS-28/L01-02/L01-02b), добавлено одно:
  `.read .markdown li > .li-scroll { display: block; max-width: 100%; overflow-x: auto; overflow-y: hidden; }`.
  Ни одного `li:has(.katex)`-правила и ни одного `list-style-position` в правилах нет; комментарий содержит `L01-03`, `li-scroll`, `wrapListScroll`.
- **`render.js`.** Перед `renderMarkdown` добавлена `export function wrapListScroll(root)`: обходит `root.querySelectorAll('li')`, пропускает loose (`> p`), собирает ведущий inline-прогон до первого блочного тега или `.katex-display`; оборачивает его в `<span class="li-scroll">` только при наличии `.katex` (включая формулы внутри `a/strong/em`); пустой/безформульный/loose прогон не меняет; блочные дети остаются прямыми. После errata §8 — вызовы только из `renderCellList` под `if (container.closest('.read'))`; `renderMarkdown` чист. Прочие функции не тронуты.
- **`env/build.py`.** Добавлены `_static_version(env_src)` (sha256 `путь + '\n' + байты` всех файлов `css/ js/ vendor/` в `sorted()`; skip `__pycache__`/`*.pyc`; 12 hex), `_stamp_html`, `_stamp_js`; `build_bundle` штампует 4 HTML и копии JS-файлов. Исходники `env/*.html` и `env/js/*.js` — без `?v=`, `css/` и `vendor/` копируются байт-в-байт. Фактическая версия после круга 1: **`011f112f2c70`** (до него `42e159e48e75`); sha256 `env/css/app.css` = `7849bb94229bd49d4106732aa34bb49029c9eb938dc64965e0e9abe2f15584b9` (совпадает с `site_build/env/css/app.css`).
- **Документы.** [ADR 0055](../docs/decisions/0055-list-markers-and-static-versioning.md) (контекст, два решения, отклонённые альтернативы, последствия; Cache-Control отложен, отдельная задача не заводилась); запись L01-03 и пометка к L01-02b в [docs/PROGRESS.md](../docs/PROGRESS.md); абзац в [env/README.md](../env/README.md); пометки в [specs/L01-02.md](../specs/L01-02.md). `IMPROVEMENT-BACKLOG.md`, `tests/README.md`, `IMPROVEMENT-*`, `:8765`, `site_out`, `serve.py`, `site/build_site.py`, `env/*.html` не тронуты.

### Тесты

- **`tests/test_L01_03.py`** (итого 22 теста после errata): source-детекторы CSS/JS и мутанты VIS-28 (5 мутантов), независимый content-hash и `_stamp_*`, версии в полном бандле, синтетика `wrapListScroll` + 4 DOM-мутанта, пиксели маркеров `#cell-36` на 1280/390 × light/dark (4 параметра) + инъекция старого CSS (ровно 2 из 6), корпусный аудит 24 занятий на 4 комбинациях темы/ширины, сохранение скролла VIS-28, отсутствие обёрток вне `.read` во всех видах, пиксельный baseline-контроль, stress I8(в), мутант безусловного вызова, тёплый HTTP-кэш (позитив и негативный контроль).
- **Обновлены по §3.4–3.5:** `test_L01_02.py` (скролл на обёртке, без пина старых строк); `test_VIS28.py` — новый CSS-детектор, 5 мутантов, снимок `L0103`, исторический END28-check переведён на локальную старую CSS-константу; `test_ENV26.py`, `test_ENV08b.py`, `test_ENV57b.py` — сравнение после `_normalize_versioned` + проверка единого `?v=<12 hex>`; `test_ENV01.py` — узкое расширение **после литерала** (`ALLOWED_RX += [...]`), чтобы не менять замороженный реестр/его счётчики; `test_VIS16/19/20/21/22/24/25/26*/27/30/09f/29.py` — снимок `render.js`/`app.css` переведён на L0103, read/presenter остались на MATH01, `env/build.py` получил узкий допуск L01-03; `test_VIS28.py:576` (VIS-200) сохраняет старую END28-константу локально.
- **Вне перечня §3.4, но необходимы из-за версионных URL:** в `test_ENV20.py`, `test_ENV23.py`, `test_ENV32.py`, `test_ENV57c.py` сравнения «бандл байт-в-байт с исходником» заменены на `_versioning_problems` (иначе зелёные до L01-03 тесты стали бы красными). Никакие чужие ассерты не сняты; в `test_ENV26.py` для проверки последнего script нормализуется только `?v=`.

## Проверки и числа

Окружение: `.venv-tests\Scripts\python.exe`, `PYTHONUTF8=1`, `-p no:cacheprovider`, чистый `built_site` из рабочего дерева; headless Chrome 159.

| Что | Результат |
|---|---|
| `python site/build_site.py` (через venv) | **rc 0**; `lessons: 24`; manifest — 24 занятия, 24 `data/*.json`; `site_build/env/css/app.css` байт-равен исходнику |
| `tests/test_L01_03.py` после круга 1 (22 теста) | **22 passed in 214.13 s** (единый прогон; все прежние 18 не ослаблены) |
| Обновлённые bundle-сторожа: ENV26×2, ENV08b, ENV23, ENV32, ENV20 | **6 passed** |
| ENV57b/c (затронутые headless-проверки, light) | **2 passed** (97 с) |
| `test_VIS28::test_vis200_scope_diff_and_frozen_bytes` после правки HIST-константы | **1 passed** |
| `test_VIS28::test_vis201_css_rule_and_mutants`, `test_vis200_source_guards_intact`, `test_vis201_overflow_390_and_1400` (в boundary-прогоне) | passed (входят в 7 passed) |
| Baseline из чистого worktree `23f7927f` (35 файлов, 31 мин 30 с) | **113 failed, 157 passed**; лог `reports-local/l01-03-coder/baseline.log` |
| Boundary-прогон круга 0 (до §8; 33 node-id, 34 результата) | 7 passed, 27 failed; после точечной правки VIS-200 — passed, остаётся **26 failed**, все 26 входят в baseline (`0` новых имён). В круге 1 снимок ещё не переставлен до коммита 5; полный after — за тестером |

**Важно (актуально после §8):** полный after-прогон 35 файлов не запускался по указанию формена; тестер снимет его на финальном HEAD по §8.3. В круге 0 сравнение «красные после ⊆ baseline» выполнено для baseline 113 имён и граничных узлов (26 оставшихся — чужие whitelist/sha/проекционные долги; не чинил). В круге 1 `tests/test_L01_03.py` 22/22 зелёные, `test_VIS21` после отката B1 остаётся только baseline-красным (чужие пути), снимок L0103 заменён в коммите 5. Baseline-лог до правок сохранён только в ignored `reports-local`.

## Факты по инвариантам (headless)

- **I1:** `#cell-36` — 3 `ol > li` + 3 вложенных `ul > li`; все **6 из 6** видны пиксельно на 1280/390 × light/dark (4/4 теста). В CSSOM-инъекции старого правила видны ровно **2 из 6**: `ol[1]` и один вложенный bullet (`[False, True, False] + 1`).
- **I2/I3/I4/I5/I10:** 24 занятия × {1280,390} × {light,dark}: **2521 `li`**, **277 `ol`**, **483 `ul`**, 4451 `.katex`, 356 `.katex-display`; **wrappers 610 == tightOwn 610**, missing/extra/looseWrapped/wrapperBlock = **0**; `overflow != visible` у `li` = **0**; `inside` = **0**; вложенных блоков в обёртке = **0**. Значения воспроизводятся в обеих темах.
- **I6:** висячий отступ — **0 нарушений**; число tight-обёрток с ≥2 текстовыми строками по Range-группировке: **299 @1280**, **560 @390** (у B до правки 310/564 считали по разным `top`; наша группировка по перекрытию объединяет фрагменты одной строки). **Известное расхождение:** метрика `wrapper.scrollHeight > clientHeight + 1` даёт **64 @1280 / 49 @390** (высота KaTeX-strut на 2–4 px больше line-box), а не 0 из R4; это не чернила/не горизонтальный выезд, пиксели маркеров и `over == []` чисты, но в отчёте фиксирую фактическое число, не подменяя нулём.
- **I7:** `documentElement.scrollWidth <= clientWidth` на 24×{1280,390}×темы выполняется; единственное исключение — известное `l08@390` (450 > 375, ≤450, не выросло). **I8:** в фактическом корпусе скроллятся обёртки `p3@1280`, `l13@390`, `p1@390` (overflow-x auto, page `over == []`); на `l02@390` обёртки имеют `overflow-x:auto`, но их `scrollWidth == clientWidth` (у `#cell-62` вовсе нет `li-scroll` — формулы в `<p>`), поэтом literal-ожидание спеки «у l02 cell62/96 scrollWidth > clientWidth» не подтвердилось; страница не выезжает, `test_VIS28::test_vis201_overflow_390_and_1400` зелёный.
- **I9 (errata §8):** вне `.read` обёрток 0: deck l01 все 23 слайда, audience, presenter `#stage`/`#next`/`#notes`; пиксели против baseline `23f7927f`: presenter `#stage` **0 px**, audience slide4 **0 px**, deck slide9 **0 px**. Исходно инертная inline-обёртка давала presenter-сдвиг 1 px (2523 px diff) — R1 применён (см. выше).
- **I11:** все 4 HTML и все JS бандла — единый `?v=011f112f2c70` (после круга 1; до него `42e159e48e75`), 0 ссылок без суффикса; исходники без `?v=`; `v == _static_version(env)`; независимый пересчёт sha256 совпал; `__pycache__/*.pyc` игнорируются; изменение 1 байта `app.css` меняет `v`; повторный `_stamp_*` идемпотентен; динамический import-мутант красный.
- **I12:** тёплый кэш Chrome (сохраняемый профиль, `Page.reload {ignoreCache:false}`): позитив — после финального HTML в CSSOM есть `.li-scroll`, в журнале `GET /css/app.css?v=011f112f2c70`; негатив без `?v=` — правила нет, `GET /css/app.css` не наблюдался. **2 passed**. **I13:** см. I1 — инъекция старого CSS даёт ровно 2/6. **I14/I15:** результаты выше; сборка rc0, 24 data-json, CSS совпадает.

## Классификация `grep -n "a421bbd7" tests/` (после L01-03)

Всего 43 строки. Для `env/js/render.js` и `env/css/app.css` сравнения со снимком MATH-01 заменены на `L0103 = 880a4212`; ниже — оставшиеся вхождения и их статус.

| Файл | Строк | Классификация |
|---|---:|---|
| `tests/test_VIS09f.py` | 1 | только комментарий README-PR/MATH-01 у `site/build_site.py` (снимок `cb3676e`, не L01-03) |
| `tests/test_VIS16.py` | 1 | константа `MATH01`; используется только для `read.html`/`presenter.html`; `render.js` — L0103 |
| `tests/test_VIS19.py` | 1 | исторический комментарий; фактический render-снимок — L0103 |
| `tests/test_VIS21.py` | 2 | исторический комментарий + fallback для `read/presenter`; `css/render` — L0103 |
| `tests/test_VIS23.py` | 1 | только исторический комментарий (пути/gif-заморозка не менялись) |
| `tests/test_VIS24.py` | 2 | исторический комментарий + fallback для `read/presenter`; `css/render` — L0103 |
| `tests/test_VIS25.py` | 1 | константа `MATH01` для read/presenter; `css/render` — L0103 |
| `tests/test_VIS26.py`, `test_VIS26_01.py` | по 1 | только `read/presenter` в `_math01_env`; `css/render` — L0103 |
| `tests/test_VIS26_03.py` … `test_VIS26_17.py` (15 файлов) | по 2 | исторический комментарий в границах пакета + только `read/presenter`; `css/render` — L0103 |
| `tests/test_VIS27.py` | 1 | пин, что `MATH01='a421bbd7'` остался в `test_VIS16`; сам render проверяется по L0103 |
| `tests/test_VIS30.py` | 1 | только `presenter/read` (MATH01); `css/render` — L0103, `env/build.py` — допуск L01-03 в VIS29 |

Ни одного сравнения текущего `render.js`/`app.css` с `a421bbd7` не осталось; `env/build.py` сравнивается с L0103-снимком только в узком допуске VIS-29. Исторические комментарии/константы для read/presenter — чужие пути, их не менял.

## Известные проблемы / честные оговорки

1. Полный after-прогон 35 файлов на финальном HEAD не запускался (по указанию формена; тестер по §8.3). В круге 1 `test_L01_03.py` — 22/22 passed; `test_VIS21` после отката B1 остаётся baseline-красным из-за чужих путей.
2. **R4 принят как ограничение (§8):** счётчик `wrapper.scrollHeight > clientHeight + 1` = 64 @1280 / 49 @390; A/B `overflow: visible` показывает скрытые чернила у 10 обёрток (33 px): 6 пре-существовали на baseline, 4 новых — по 1 px. Класс существует с VIS-28/ENV-61; записано в ADR 0055.
3. **I8 переформулирован (§8):** l02@390 — 273/273 (у #cell-62 формулы в `<p>`); VIS-28 проверяется неизменным `test_vis201_overflow_390_and_1400`, реальными прокручиваемыми p3@1280, l13@390, p1@390 и синтетическим stress-тестом на 390.
4. Yandex Browser пользователя не проверялся (риск R7); ему нужен один `Ctrl+Shift+R`, при отрицательном результате — скриншот/Network.
5. В `tests/README.md` реестр не дописывался (решение формена); `IMPROVEMENT-BACKLOG.md` не тронут; `Cache-Control` отдельной задачей не заводился.
6. `B1` — несанкционированное расширение `ALLOWED_RX` в `tests/test_VIS21.py` — признано ошибкой кодера и полностью откачено; в whitelist VIS-21/VIS-26 больше ничего не добавлялось.
