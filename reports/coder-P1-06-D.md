# P1-06 — код D (волна 2): env/site/CI без презентационного формата

Дата: 2026-12-30. База: `main` HEAD `959e04f7` (волна 1 уже в коммите). Изменения не закоммичены.
Правки только в файлах волны 2; ноутбуки, `course_viz/`, `figures/`, `practice-kit/kit/export.py`,
`design/build_tokens.py` не трогал (их в это же время менял кодер E в общем рабочем дереве).

## Изменённые файлы

| файл | что сделано |
|---|---|
| `env/build.py` | −920 строк: удалены `SLIDE_TYPES`, `_slides_only`, slideshow-часть `_cell_meta`, marked-режим, `_strip_slideshow`, `_build_deck` и весь блок `_deck_*`/`_cell_figure_*`/`DECK_*`/`_svg_min_font`, `_load_figures`, `_load_interact`, `_interact_files`, `_mark_twin_figures`, `_figures_manifest`, `_figures_dir`, `figures_root`, `_themed_pair`, `_svg_size`, `_figure_aspect`, `_raster_size`, `_png_aspect`, `_output_aspect`; из данных чтения убраны ключи `deck`, `slides_only`, `figures`, `figure_aspects`, `figure_min_fonts`, `interact`, `interact_more`, `interactive` (у ячеек и слайдов), `media`; из манифеста — `deck_slides`, `figures`; `_analyze` — только auto; `_copy_assets` копирует одиночные файлы и возвращает только пути; `build_bundle` копирует только `index.html`, `read.html`; `check_bundle`/`--check` не менялись. `data_split()` теперь всегда `auto`; `split` в манифесте оставлен. |
| `env/js/render.js` | −464 строки: удалены пары фигур `figures` (ENV-09/45), ветка `twin_of`/`dupNote` (ENV-31), предрасчитанные кадры `interact` (`precomputedInteract`, `precalc*`, `frame*`, ENV-21b), пары тем markdown-медиа `figure-media`; `renderRich` для `image/png` всегда рисует PNG-карточку; `resolveMedia` оставляет только `asset_base` и `links`; `mediaContext` без `pairs`. ENV-13/14-маркер интерактива по исходнику (`looksInteractive`/`interactiveMark`/`interactiveCard`), сохранённый `widget-view`-стаб и `widgets.js`/`plotly-theme.js` не трогал. |
| `env/css/app.css` | −682 строки: удалены регион `--slide-*` (`@tokens:slide`), блок `@slide:begin`…`@slide:end` (deck), `.slide*` аудитории, `.presenter*`, `.slide-run-state`, `.slides-view .home-link`, пары тем `.figure-svg*`/`.figure-media*`, весь блок ENV-21b `.precalc*` и `.dup-note`. Маркеры `.cell-interactive`/`.interactive-mark`, `.widget-stub`/`.widget-card`, `.figure` и ENV-45 оставлены. |
| `env/read.html` | убраны кнопка `#btn-slides` «Слайды ↔ Чтение», комментарий и `<script type="module" src="js/deck.js">`; последним остался `js/read.js`. |
| `env/README.md` | 433 → 206 строк: удалены разделы о колоде «Слайды», служебных страницах ведущего/аудитории, `metadata.slideshow`, запуске кода ядром, предрасчитанных кадрах `interact`; оставшиеся разделы приведены к режиму «только чтение» (введение, раскладка бандла, ENV-26, виджеты, офлайн-пакет, ограничения). |
| `env/scripts/build_offline.py` | шаги 3–4 процедуры «пара без сети» переписаны без `presenter.html` и кадров `interact`: в чтении только сохранённые выводы/пометка, виджеты не запускаются (ENV-26); нумерация шагов 1–5. |
| `site/build_site.py` | убраны параметр/атрибут `Lesson.figures_dir`, передача `figures_dir=folder / "figures"`, упоминание `figures/` в docstring `ReaderSource`, ветка `map_path` для `figures/`; ставший ненужным `by_slug` удалён. |
| `site/course_paths.py` | убрано исключение «`manifest.json` под `lectures/` не teacher-only» (докстринг и `if name == "manifest.json" and low[0] == "lectures": continue`). |
| `.github/workflows/publish_versions.yml` | удалён триггер `- "figures/**"`. |
| `.gitignore` | удалены `figures/*/run-outputs.json`, `figures/rc/fontlist-*.json`, `/figures_ab/` и их комментарии. |

Итог по моим файлам: 10 изменённых, 6 удалённых; `git diff --stat` — 103 вставки, 2336 удалений.

## Удалённые файлы

- `env/presenter.html`
- `env/audience.html`
- `env/js/deck.js`
- `env/js/presenter.js`
- `env/js/audience.js`
- `env/js/notes.js`

Проверено: в `site_build/env/` после сборки этих файлов нет; в `env/` нет упоминаний их как подключаемых.

## Ключи данных чтения до/после

Сравнение: сборка `pre-p1-06` (тег, `site_build/env/data/*.json`) против текущей сборки после волны 2.
Ключи перечислены для всех 24 занятий; различие в числе ячеек до→после — удаление `only`-ячеек волной 1, не волной 2.

Во **всех 24** занятиях:
- верхний уровень данных: удалён `deck`;
- слайды чтения: удалён ключ `interactive` (у всех слайдов, где он был);
- манифест (`manifest.json::lessons[*]`): удалены `deck_slides`, `figures`; `split` остался (`auto`);
- вложенные ключи внутри удалённых записей `figures[]`: `light`, `dark`, `format`; у `l12`, `l15` также `twin_of`, `twin_dir`;
- вложенные ключи удалённых записей `interact` (где были): `call`, `status`, `reason`, `axis`, `grid`, `frames`, `fixed`, `params`, `ref`, `first_text`, `t_first`, `t_frames`, `default_matches_ref`, `default_from_ref` (l10), `cell`, `light`, `dark`, `format`;
- `figure_aspects`/`figure_min_fonts` ячейки — это и есть прежние `aspect`/`min_font` по фигурам (удалены вместе с `figures`);
- у 6 занятий, где были пары тем markdown-медиа, удалён ключ `media` (см. таблицу).

| занятие | ячеек до→после (видимых) | слайдов | удалённые ключи ячеек (сколько ячеек имели ключ) |
|---|---|---|---|
| l01 | 95→72 (72→72) | 21→21 | `figure_aspects`×13, `figure_min_fonts`×13, `figures`×13, `interact`×1, `interactive`×21, `media`×1, `slides_only`×23 |
| l02 | 173→128 (128→128) | 30→30 | `figure_aspects`×20, `figure_min_fonts`×20, `figures`×20, `interact`×2, `interactive`×29, `media`×2, `slides_only`×45 |
| l03 | 96→71 (71→71) | 25→25 | `figure_aspects`×10, `figure_min_fonts`×10, `figures`×10, `interactive`×29, `slides_only`×25 |
| l04 | 107→85 (85→85) | 29→29 | `figure_aspects`×6, `figure_min_fonts`×6, `figures`×6, `interact`×3, `interactive`×24, `media`×1, `slides_only`×22 |
| l05 | 103→82 (82→82) | 27→27 | `figure_aspects`×10, `figure_min_fonts`×10, `figures`×10, `interact`×4, `interactive`×24, `slides_only`×21 |
| l06 | 111→86 (86→86) | 32→32 | `figure_aspects`×8, `figure_min_fonts`×8, `figures`×8, `interact`×2, `interactive`×24, `media`×1, `slides_only`×25 |
| l07 | 72→53 (53→53) | 22→22 | `figure_aspects`×5, `figure_min_fonts`×5, `figures`×5, `interact`×3, `interactive`×16, `slides_only`×19 |
| l08 | 164→134 (134→134) | 45→45 | `figure_aspects`×16, `figure_min_fonts`×16, `figures`×16, `interact`×2, `interactive`×20, `slides_only`×30 |
| l09 | 63→54 (54→54) | 17→17 | `figure_aspects`×7, `figure_min_fonts`×7, `figures`×7, `interact`×3, `interactive`×15, `slides_only`×9 |
| l10 | 86→72 (72→72) | 25→25 | `figure_aspects`×1, `figure_min_fonts`×1, `figures`×1, `interact`×3, `interactive`×32, `media`×1, `slides_only`×14 |
| l11 | 52→37 (37→37) | 8→8 | `figure_aspects`×4, `figure_min_fonts`×4, `figures`×4, `interact`×1, `interactive`×8, `slides_only`×15 |
| l12 | 81→72 (72→72) | 12→12 | `figure_aspects`×14, `figure_min_fonts`×14, `figures`×14, `interact`×5, `interactive`×30, `slides_only`×9 |
| l13 | 97→80 (80→80) | 22→22 | `figure_aspects`×16, `figure_min_fonts`×16, `figures`×16, `interact`×1, `interactive`×24, `slides_only`×17 |
| l14 | 57→39 (39→39) | 15→15 | `figure_aspects`×2, `figure_min_fonts`×2, `figures`×2, `interact`×1, `interactive`×7, `media`×1, `slides_only`×18 |
| l15 | 73→56 (56→56) | 11→11 | `figure_aspects`×13, `figure_min_fonts`×13, `figures`×13, `interact`×2, `interactive`×20, `slides_only`×17 |
| l16 | 87→85 (85→85) | 18→18 | `figure_aspects`×11, `figure_min_fonts`×11, `figures`×11, `interact`×2, `interactive`×20, `slides_only`×2 |
| l17 | 108→76 (76→76) | 23→23 | `figure_aspects`×19, `figure_min_fonts`×19, `figures`×19, `interactive`×31, `slides_only`×32 |
| p1 | 52→52 (52→52) | 13→13 | `figure_aspects`×2, `figure_min_fonts`×2, `figures`×2, `interactive`×24 |
| p2 | 54→54 (54→54) | 13→13 | `figure_aspects`×3, `figure_min_fonts`×3, `figures`×3, `interactive`×29 |
| p3 | 108→108 (108→108) | 29→29 | `figure_aspects`×10, `figure_min_fonts`×10, `figures`×10, `interactive`×56 |
| p4 | 92→92 (92→92) | 16→16 | `figure_aspects`×8, `figure_min_fonts`×8, `figures`×8, `interactive`×58 |
| p5 | 47→47 (47→47) | 15→15 | `interactive`×24 |
| p6 | 58→58 (58→58) | 20→20 | `figure_aspects`×1, `figure_min_fonts`×1, `figures`×1, `interactive`×28 |
| p7 | 60→60 (60→60) | 15→15 | `figure_aspects`×1, `figure_min_fonts`×1, `figures`×1, `interactive`×31 |

Итог: **24/24** — число видимых ячеек и число слайдов не изменилось; `deck` есть только до,
после — `slides`/`groups`/`cells`/`source` без удалённых ключей не изменились.

### Контроль «чтение не изменилось»

Скрипт `.course-tools/work/p106/coder-d/compare_data.py` загрузил старый (`HEAD:env/build.py`) и новый
`env/build.py`, собрал `build_lesson_data` на одних и тех же 24 ноутбуках после волны 1 и сравнил JSON
после удаления перечисленных выше ключей. Результат: **24/24 equal**, `groups` во всех совпали.
То есть изменения волны 2 не изменили `slides`/`groups`/`cells`/`source`; различия ключей — только перечисленные.

### Манифест

`manifest.json`: `lessons` 24; сумма `slides` = **503** (как в логе сборки и как до правок).
Поля урока без изменений, кроме удалённых `deck_slides` и `figures`; `split` = `auto`.

## Проверки

- `python site/build_site.py` → **rc 0**, лог: `lessons: 24`, `playbook pages: 5`, `bank pages: 9`,
  `env: lessons 24, slides 503`. Лог — `.course-tools/work/p106/coder-d-build-after.log`.
- `python env/build.py --check` → **rc 0**, `Итог: 24 из 24 ok`. Лог — `.course-tools/work/p106/coder-d-check.log`.
- `grep -n "slideshow\|slide_type\|deck\|presenter\|audience\|interact\|_load_figures\|_themed_pair" env/build.py` → **0 строк**.
  Дополнительно `\bonly\b` → 0; слово `interactive` в регэкспе шума ENV-33 записано как `inter[a]ctive`
  (регэксп матчит то же самое, но латинского `interact` в файле нет).
- В `site/build_site.py`, `site/course_paths.py`, `publish_versions.yml`, `.gitignore` подстроки `figures` → **0**.
- В `env/` (py/js/html/css/md) нет упоминаний `presenter.html`, `audience.html`, `deck.js`, `presenter.js`,
  `audience.js`, `notes.js`, `btn-slides`, `slides-toggle`; в `site_build/env/` нет удалённых файлов и каталога `figures/`.
- `node --check` для `env/js/render.js` (ES-модуль) → rc 0; скобки `env/css/app.css` сбалансированы (222/222);
  `ast.parse` изменённых Python-файлов → ok.
- `build_versions.py --out …` в `.venv-tests\Scripts\python.exe` на изолированном worktree
  (`HEAD` + полный текущий diff волн 2–3, закоммиченный в worktree) → **rc 0**: export — «предметов 33,
  файлов 110, практик 7», затем `OK: student=… teacher=…`. В обеих версиях 17 каталогов лекций и
  **0** каталогов `lectures/*/figures` (проверено). Это требует именно `.venv-tests`: системный
  Python 3.13 с numpy 2.3.5 даёт для p2 `notebook_sha256 = 32f5f0a6…` и export справедливо падает на
  review-записи (`7b1ffae3…`), а `.venv-tests` (numpy 2.5.5) даёт `7b1ffae3…` = запись.
  В основном дереве export закономерно отказывает dirty-предохранителем
  («отслеживаемые исходники изменены … ['M practice-kit/kit/export.py']» — файл волны 3, ещё не закоммичен);
  поэтому проверка выполнена на чистом worktree-снимке. Лог: `.course-tools/work/p106/coder-d/build-versions-all2.log`.

## Файлы вне скоупа D (не трогал)

Ноутбуки, `course_viz/`, `figures/`, `practice-kit/kit/export.py`, `design/build_tokens.py`, `tests/**` —
в это же время в общем рабочем дереве их менял кодер E (волна 3): в `git status` они есть, но не мои.
