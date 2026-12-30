# P1-06 — кодер E (волна 3): удаления и завязка тестов

Статус: работа сделана в рабочем дереве (не закоммичена — коммит делает lead).
База: HEAD `959e04f7`; в дереве также лежат правки волны 2 кодера D (env/site/CI).

## 1. Удалено (git rm)

| Что | Файлов |
|---|---|
| `course_viz/**` | 4 |
| `figures/**` (включая `figures/p1…p7`, Q6) | 1719 |
| `tests/test_VIS*.py` (32 файла: VIS01, 02, 02b, 03, 04, 06, 07, 08a, 09a, 09b, 09c, 09d, 09e, 09f, 10, 11, 13, 135, 136, 14, 15, 16, 17, 18, 19, 21, 22, 23, 24, 27, 28, 29) | 32 |
| `tests/test_VIZ_figures.py` | 1 |
| `tests/test_ENV09.py`, `test_ENV21.py`, `test_ENV31.py`, `test_ENV45.py` | 4 |
| `tests/test_ENV27.py` (ENV-105 — CSS фигур/пар тем; после P1-06 предмета нет) | 1 |

Итого удалено 1761 файл (включая 1723 файла `course_viz`+`figures`). Каталог `figures/` и `course_viz/`
на диске отсутствуют (включая ignored-остатки `run-outputs.json`, `__pycache__`).

## 2. Изменено (мои файлы)

- `design/build_tokens.py` — убраны потребители `figures/style/*.mplstyle`, `figures/palette.py`,
  генерация slide-региона (`SLIDE_BEGIN/END`, `SLIDE_VARS`, `render_slide_region`, вызов в `render_app_css`);
  остались `env/css/app.css`, `env/js/plotly-theme.js`, `site/extra.css` (I15).
  `python design/build_tokens.py --check` → OK, `python design/build_tokens.py` → 0 записано (идемпотентно).
- `practice-kit/kit/export.py` (Q13) — удалена `_figures()` и копирование `figures/<slug>/**`, проверка
  свежести манифеста; `FIGURES_INTERNAL` удалён; `forbidden_reason`: `manifest.json` теперь запрещён
  с причиной «manifest.json (манифест сборки или данных)» (раньше — «вне figures/»); из `read_paths`
  убраны `figures/<slug>`; из README-шаблона читки убраны `figures/` (структура и «Как читать»);
  docstring/комментарии без фигур. Каркасы, данные, тексты П1–П7 не тронуты.
- `tests/README.md` — удалена 41 запись-строка об удалённых тестах (`test_VIS*`, `test_VIZ_figures`,
  `test_ENV09/21/31/45`, `test_ENV27`).
- Тесты адаптированы (см. §3): `test_ENV01`, `test_ENV06`, `test_ENV07`, `test_ENV10`, `test_ENV11`,
  `test_ENV13`, `test_ENV14`, `test_ENV20`, `test_ENV23`, `test_ENV26`, `test_ENV29c`, `test_ENV34e`,
  `test_ENV34e_b`, `test_ENV57b`, `test_ENV58`, `test_L01_03`, `test_P1_02_contracts`, `test_P1_05_lecture`.

Не трогал: ноутбуки, `env/**`, `site/**`, `.gitignore`, `.github/workflows/publish_versions.yml`
(это волна 2 — кодер D сделал сам).

## 3. Адаптация тестов

- **test_ENV13** — оставлены пути медиа (`asset_base`, `links`, правила `src` в render.js) и маркер
  интерактива; удалены ENV-83/84 (пары тем, пиксели, make_figures) и ENV-86 (флаг `interactive` в
  данных); синтетика: `media`/`interactive` в данных отсутствуют, пары тем не копируются, `assets == 3`.
- **test_ENV34e** — `figures` в составе нет; манифестов `manifest.json` в читке нет; кейсы «код»/
  «numbers» перенесены на пути вне `figures/`; ассерты о фигурах лекций заменены на их отсутствие.
- **test_ENV34e_b** — убран `figures/manifest.json` из читаемых материалов; `lec_rx`, `shared` и
  список расходящихся путей — без `figures/`.
- **test_P1_02_contracts** — из `allowed` убран `lectures/03. A-B/figures/manifest.json`.
- **test_P1_05_lecture** — удалены `test_i4_figures_manifest_matches_notebook` и константа `MANIFEST`;
  остальные проверки л02 не тронуты.
- **test_L01_03** — удалён блок deck/presenter/audience (пиксельные пины, `_baseline_env`, `_open_deck_slide`,
  `_open_audience`, `_open_presenter`, `DECK_OUTSIDE_JS`, `AUDIENCE_*`, `PRESENTER_*`,
  `test_l0103_no_wrappers_outside_read_all_views`, `test_l0103_deck_slide9_pixels_equal_baseline`,
  `test_l0103_presenter_and_audience_pixels_equal_baseline`, `test_l0103_unconditional_render_markdown_wrapper_mutant_is_red`;
  `test_l0103_vis28_css_detector_and_mutants` больше не импортирует удалённый `test_VIS28` — детектор
  встроен локально (`_css_problems`); списки HTML-страниц — `index.html`, `read.html`.
- **test_ENV01** — удалены тесты marked-режима/субслайдов, `notes/skip`-синтетика, граф `notes.js`,
  audience-тест; `test_ENV3_build_errors` оставляет только `lecture.code/run` (slideshow-валидации нет);
  scaffold/toc/home-link — только `index.html`/`read.html`.
- **test_ENV06** — TOC-тест без presenter.js; highlight только на read.html; ENV-24 reveal — только read.js;
  ENV-22: в л01 решений больше нет (`l01_solutions == 0`, only-ячейки решения удалены волной 1).
- **test_ENV07** — `page_files`: без audience/presenter.
- **test_ENV10** — `FOUR_PAGES`/`ENTRY_JS`: `index`, `read`.
- **test_ENV11** — ENV-56: убраны presenter-ассерты.
- **test_ENV14** — удалены три env90-теста (presenter/audience); ENV-89 не читает поле `interactive`.
- **test_ENV20** — ENV-98: CSP сравнивается с index.html; убраны presenter/audience-файлы и
  `@keyframes lectorium-spin` (CSS удалён D).
- **test_ENV23** — `PAGES`/`ENTRIES` без presenter/audience.
- **test_ENV26** — ENV-103: убраны `precalc`/spin CSS-токены и цикл по presenter/audience; из
  списка токенов render.js убраны исчезнувшие `inNotebook` (D переписал строку); удалён
  `test_env104_headless_read_makes_no_kernel_requests_slider_changes_frame` (слайдер кадров interact
  и `.precalc` удалены).
- **test_ENV29c** — удалены `GEN026_SHA` (читал `figures/l16/manifest.json` при импорте) и тест
  `test_env119_figure_unchanged_and_manifest_fresh`.
- **test_ENV57b** — `source_problems` без presenter/audience (сигнатура 3 источника), мутация
  presenter убрана, `test_env176_presenter_default_kept` удалён.
- **test_ENV58** — удалены фигурные тесты (манифесты l02/l10, пары тем, числа make_figures);
  остальные (ENV-178, ENV-58-1, ENV-58-4, ENV-58c-1, детекторы) сохранены; из ассерта l10 убрано
  упоминание `assets/make_figures.py`.
- **test_ENV27** — файл удалён целиком (ENV-105: CSS пар фигур, `.figure-svg`/`.figure-media`, precalc;
  предмет удалён P1-06).

## 4. Целевые прогоны (`.venv-tests\Scripts\python.exe`)

| Прогон | Результат |
|---|---|
| `design/build_tokens.py --check` (после волны D) | OK, 0 расхождений; `--write` → 0 записано |
| `practice_kit export --out …` в worktree-снимке HEAD+D+E (коммит-снимок, `.venv-tests`) | rc 0: «предметов 33, файлов 110, практик 7» |
| `pytest tests/test_ENV13.py -q` | 7 passed |
| `pytest tests/test_ENV01.py -q -m "not slow and not aggregator"` | 22 passed, 1 failed — `test_ENV01E_diff_within_whitelist` (падает и на pre-p1-06: ALLOWED_RX не покрывает давние пути) |
| `pytest tests/test_ENV06/07/10/11/14/20/23/26/57b -q -m "not slow and not aggregator"` | 54 passed, 2 failed — `test_ENV11::test_ENV53_order_matches_plan_and_steps_monotonic` и `test_ENV20::test_env84_main_single_read_mode_title_is_link`; **оба падают на pre-p1-06** (проверено в worktree тега) |
| `pytest tests/test_Q08/Q14/Q15/B16/B05/V7/V8/V12/V15/L01_03 -q -m "not slow and not aggregator"` | 151 passed, 15 failed, 4 errors (см. §5) |

`pytest tests` одним процессом **не собирается** (и на pre-p1-06): тесты `test_AI_*`/`test_ENV65`
импортируют пакет `variants` из `ai-track/`, а `tests/p1_02_fake_builder.load_site_module("variants")`
берёт его из `sys.modules` вместо `site/variants.py` → `AttributeError: module 'variants' has no
attribute 'run_build'` в `site/generate_and_publish.py:757`. Это не P1-06 (коллизия имён была до нас).
Отдельно по файлам (`test_P1_02_generate.py`, `test_P1_02_privacy.py`, …) собираются и работают.

## 5. Остаточные падения (вне моей волны / требуют решения lead)

- `test_L01_03` — 8 браузерных тестов (`cell36_all_markers_visible…`, `corpus_layout_invariants`):
  числа/видимость в живом Chrome после пересборки; не проверял на pre-p1-06 поштучно. Похоже на дрейф
  вёрстки после правок D (или baseline-факты); требуется отдельный разбор.
- `test_Q08` (3), `test_Q15` (2), `test_B05` (1+4 error), `test_V15` (1) — окружение (python3.12,
  cp1251/UnicodeEncodeError в subprocess) и git-исторические слои; не трогал Q/B/V, к P1-06 не относятся.
- `test_Q05` — после удаления `test_VIZ_figures`/`test_ENV21` AST-сканер `corpus_imports` ещё видит
  их импорт в `tests/_facts.py` (`_vizfig`) и `tests/test_ENV47.py` (xfail-тест про порог кадров),
  и ассерты про `figures/runner.py`. Требует вычистки `_facts.py`/`test_ENV47.py` — НЕ сделано.
- Файлы с реальной зависимостью от удалённого `figures/`, не входившие в бриф: `test_ENV48`, `test_ENV50`,
  `test_ENV47`, `test_ENV55`, `test_ENV28`, `test_ENV36`, `test_ENV68`, `test_ENV40`, `test_ENV58b`,
  `test_V13`, `test_Q12`, `test_ENV46`, `test_ENV33`, `test_B14b`, `test_AI_core_untouched`
  (последний — по Q9/волна F). Их нужно удалить/адаптировать отдельно.
