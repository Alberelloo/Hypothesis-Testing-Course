# Инфраструктурный аудит: как устроен визуальный стиль и конвейер рендера

**Дата:** 2026-12-17 · **Ревизия:** `7f22778` (рабочее дерево с незакоммиченными правками ноутбуков — аудит по файлам на диске) ·
**Автор:** infra-audit (субагент lead) · **Режим:** только чтение; изменён один файл — этот отчёт.
**Назначение:** фактическая база для проектирования единой дизайн-системы (типографика, палитра, графики, слайды).
**Метод:** чтение исходников (`env/css/app.css`, `env/js/*.js`, `env/*.html`, `figures/*`, `env/build.py`, `site/*`, ADR, бэклог),
статический разбор JSON 24 ноутбуков (`json.loads`, без nbformat) и файлов `figures/` скриптами на Python/PowerShell.
Все числа — либо константы из файлов (с путями), либо вывод скрипта (помечен «замер»). Оценки, вычисленные по константам,
помечены «оценка»; замеров в браузере не делалось.

---

## 1. Конвейер фигуры: от ноутбука до `read.html`

```
lecture.ipynb / practice.ipynb
  │  первая code-ячейка: SEED = 2026; sns.set_theme(style="whitegrid", font_scale=1.1);
  │  plt.rcParams['figure.facecolor']='white'; ['axes.grid']=True; ['grid.alpha']=0.3;
  │  палитра константами BLUE/RED/GREEN/GRAY = '#4C72B0','#C44E52','#55A868','#7F7F7F'
  ▼
figures/build.py  (stdlib-оркестратор; сайт его не запускает — ENV-34)
  │  ключ кэша = sha256(notebook + tests/requirements-tests.txt + TOOL_FILES) + `docker inspect course-tests:latest`
  │  TOOL_FILES = runner.py, restyle.py, rc/matplotlibrc, style/dark.mplstyle, heavy.json, interact.json,
  │               timeouts.json, tests/exec_helpers.py
  │  LIMIT_FILE = 3*1024*1024; флаги --verify / --force / --lesson
  ▼
Docker `course-tests:latest` (Python 3.12; MPLBACKEND=Agg; MPLCONFIGDIR=figures/rc)
  │  figures/rc/matplotlibrc: `svg.hashsalt: env09-pilot`, `svg.fonttype: none` (текст остаётся <text>, не пути)
  ▼
figures/runner.py  (nbclient через tests/exec_helpers.execute_notebook; копия занятия во временном каталоге)
  │  SETUP_TEMPLATE prepended к копии: InlineBackend.close_figures=False; plt.show → _capture_show;
  │  hook post_run_cell; rcParams['svg.hashsalt']='env09-pilot'
  │  _capture_open(fig):
  │    light: fig.savefig(<cell>-light.svg, format='svg', bbox_inches='tight', metadata={"Date": None})
  │            (тяжёлая ячейка из heavy.json → PNG, dpi=PNG_DPI=100)
  │    restyle.restyle_dark(fig)  — та же Figure, меняются только роли темы
  │    dark:  fig.savefig(<cell>-dark.svg, format='svg', bbox_inches='tight', transparent=True, metadata={"Date": None})
  │  interact: сетка n = int(_cfg21.get('grid', 20)) (стр. 748); кадры interact/<cell>__<axis>__<k>-light|-dark.svg;
  │            при svg_call_mb > 1.5 → PNG-пары; FigureWidget → <k>.plotly.json (ADR 0040)
  │  CELL_TIMEOUT=300, INTERACT_TIMEOUT=30, CELL_TIMEOUT_MIN/MAX 300/3600
  ▼
figures/<slug>/manifest.json
  │  keys: slug, lesson, notebook_sha256, requirements_sha256, tool_sha256, docker_image_id,
  │         figures[{cell, light, light_sha256, dark, dark_sha256}], interact[...], cache_key
  │  запись interact: cell, call, status, reason, axis{name,type,default,default_index,min,max,step}, fixed[],
  │                   grid[{index,value,label}], frames[{index,value,default,kind,text,bytes,files{light,dark},sha256}],
  │                   ref{light,dark,sha256}, first_text, t_first, t_frames, params[], default_matches_ref
  │  рядом: numbers.md, run-outputs.json
  ▼
env/build.py::_copy_figures  (шаг среды «Лектория», только читает артефакт)
  │  сверка sha256 ноутбука с манифестом (расхождение → BuildError, rc ≠ 0)
  │  копия в <OUT>/env/figures/<slug>/; aspect = _figure_aspect(light) → entry['aspect']
  │  (_svg_size: width/height в pt → px через _LENGTH_PX['pt'] = 96/72, иначе viewBox)
  │  ячейка получает c['figures'] (пары) и c['figure_aspects']
  ▼
бандл <OUT>/env/: manifest.json, data/<slug>.json, notes/<slug>.json, notebooks/<slug>/, figures/<slug>/…
  ▼
read.html#<slug>  (CSP: default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:;
  │                 font-src 'self'; connect-src 'self' ws://127.0.0.1:* http://127.0.0.1:*; object-src 'none')
  │  env/js/render.js:
  │    resolveMedia / renderFigurePair → <figure class="figure-svg"> с двумя <img> (.figure-svg-light/-dark)
  │    markFigureAspect(fig, aspect): TALL_ASPECT = 1.6 → data-aspect="tall"|"wide", --figure-aspect
  │    кадры: renderFrameMedia / preloadFrame / showFrame (подмена src); plotly: renderPlotly + plotly-theme.js
  │    SVG вставляется как <img> (не inline) → CSS-каскад страницы внутрь SVG не действует
  ▼
тема: env/js/theme.js → <html data-theme="light|dark">; палитра — только в env/css/app.css
```

Публичный MkDocs-сайт (`site/build_site.py`) SVG **не получает** (ADR 0036 D1, M0 заморожен): там ноутбук рендерит
mkdocs-jupyter (`execute: false`) с PNG-выводами; тема Material (`primary: indigo`, `accent: indigo`, schemes `default`/`slate`),
`site/extra.css`: `.md-grid { max-width: 85rem }`, таблицы `.md-typeset table { width:100%; font-size:.8rem }`,
`.jupyter-wrapper … img { background:#fff; border-radius:4px; max-width:100% }`. Это вторая, независимая система стилей.

---

## 2. Текущие дизайн-токены

Единственное место определения — `:root` в `env/css/app.css` (стр. 8–48 light, 49–86 dark, 87–143 дубликат dark для
`prefers-color-scheme: dark` при отсутствии атрибута). Никакого файла токенов/JSON нет; остальные слои копируют литералы (см. §7).

### 2.1. Цвета

| Имя | light | dark | Где живёт | Назначение |
|---|---|---|---|---|
| `--bg` | `#ffffff` | `#111418` | app.css | фон страницы |
| `--bg-soft` | `#f6f7f9` | `#181c22` | app.css; restyle.py `DARK_PLATE`; dark.mplstyle | подложки: `th`, blockquote, `.presenter .notes`, bbox аннотаций в dark-SVG |
| `--panel` | `#ffffff` | `#1b2027` | app.css | панели (presenter, details, iframe) |
| `--text` | `#1a1d21` | `#e8eaed` | app.css; plotly-theme.js; restyle.py `DARK_TEXT`; dark.mplstyle; fix_dark_svg.py | основной текст; цвет текста графиков (light в SVG — `#262626`, не `#1a1d21`) |
| `--muted` | `#5c6470` | `#9aa3af` | app.css; plotly-theme.js; restyle.py `DARK_MUTED`; dark.mplstyle | вторичный текст, оси/деления графиков, подписи слайдов |
| `--border` | `#e3e6ea` | `#2b313a` | app.css; plotly-theme.js; restyle.py `DARK_BORDER`; dark.mplstyle | рамки, сетка графиков |
| `--accent` | `#3b6fd4` | `#6f9bef` | app.css | ссылки, `summary`, черта h2, активные состояния |
| `--accent-soft` | `#e8f0fc` | `#22304a` | app.css | мягкая подложка акцента |
| `--accent-2` | `#b45309` | `#f0b45f` | app.css | второй акцент (kicker модулей) |
| `--accent-2-soft` | `#fcefdc` | `#3b2d1a` | app.css | подложка второго акцента |
| `--code-bg` | `#f2f3f5` | `#20262e` | app.css | `pre`, код |
| `--stderr` | `#b3261e` | `#f2b8b5` | app.css | поток ошибок; `--box-warn` |
| `--green` | `#1a7f37` | `#7ee787` | app.css | успех (= `--tok-string`) |
| `--figure-bg` | `#ffffff` | `#ffffff` | app.css | подложка PNG-карточки `figure.figure` (без артефакта) — **в тёмной теме остаётся белой** |
| `--hero-1` / `--hero-2` | `#e4edfb` / `#fdefe2` | `#18263e` / `#2e2318` | app.css | градиент главной: `linear-gradient(115deg, var(--hero-1) 0%, var(--hero-2) 58%, var(--bg) 100%)` |
| `--selection` | `#c4d4f2` | `#374a6e` | app.css | выделение (`--selection-text: var(--text)`) |
| `--tok-comment/-meta` | `#5c6470` | `#9aa3af` | app.css | подсветка кода |
| `--tok-keyword` | `#9c27b0` | `#d7aefb` | app.css | » |
| `--tok-string` | `#1a7f37` | `#7ee787` | app.css | » |
| `--tok-number/-literal` | `#b35900` | `#ffb454` | app.css | » |
| `--tok-title/-built-in` | `#3b6fd4` | `#6f9bef` | app.css | » |
| `--box-key/-example/-practice/-warn/-muted` | семейство (app.css стр. 509–529; `--box-warn: var(--stderr)`) | | aside.box | боксы; рамка `color-mix(in srgb, var(--box-c) 40%, var(--border))`, фон `color-mix(… 12%, var(--bg))` |
| `--md-*` (Material) | indigo primary/accent | slate | mkdocs.yml (генерируется site/build_site.py) | публичный сайт — отдельная палитра |

### 2.2. Типографика

| Токен | Значение | Где | Назначение |
|---|---|---|---|
| `--font` | `-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif` | app.css | системный стек; веб-шрифтов нет (CSP `font-src 'self'`) |
| `--mono` | `ui-monospace, SFMono-Regular, "Cascadia Mono", "Segoe UI Mono", Consolas, monospace` | app.css | код, `.precalc-name`, таймер |
| базовый кегль чтения | `font-size: 1.05rem; line-height: 1.6` | `.read` | ≈16,8 px / 26,9 px при 16 px root |
| `h1–h6` | `font-weight: 700; line-height: 1.2; letter-spacing: -0.01em; margin: 0.4em 0 0.35em` | app.css стр. 144 | глобально |
| `.read .markdown h2…h6` | `1.6em / mt 3rem` (+ черта `h2::before` 3rem×3px `--accent`), `h3 1.3em / 2.1rem`, `h4 1.12em / 1.6rem`, `h5 1.02em / 1.4rem`, `h6 1em / 1.4rem`; line-height 1.25 | app.css стр. 391–396 | ритм разделов (ENV-51) |
| `pre` | `font-size: 0.92em; line-height: 1.45; padding: 0.85em 1em; border-radius: 8px; bg var(--code-bg)` | app.css стр. 153 | код |
| `p.subhead` | `font-weight: 650` | app.css | подзаголовок |
| таблицы | `th,td { border 1px solid var(--border); padding: 0.45em 0.7em }`, `th { background: var(--bg-soft) }` | app.css | |
| `details` | `border 1px var(--border); radius 8px; padding 0.6em 0.9em; bg var(--panel)`; `summary { color: var(--accent); weight 600 }` | app.css | решения, код |
| TOC | `.toc-sidebar { width: 17rem; max-width: 86vw; font-size: 0.9em }`; `.toc-l0 0.98em/700`, `.toc-l1 0.90em/600`, `.toc-l2 0.84em/500 --muted`, `.toc-l3 0.79em/400 --muted` | app.css | оглавление чтения |
| главная | `.toc-page h1 clamp(2.4rem, 4.2vw, 3.4rem)`, `.lede 1.08rem / 1.5 / max-width 34rem`, `.module-title 1.75rem`, `.module-kicker 0.82rem uppercase --accent-2`, `a.lesson-title 1.08rem/600`, `.lesson-meta 0.82em`, `.art-label 15px/700` | app.css | |
| прогресс | `.read-progress` 0.85em, sticky (desktop) / fixed bottom (mobile) | app.css, read.js | |

### 2.3. Размеры, отступы, радиусы, тени, ширина колонки

| Токен | Значение | Где |
|---|---|---|
| `--radius` | `12px` (обе темы) | app.css |
| `--shadow` | light `0 1px 3px rgba(16,24,40,0.08), 0 8px 24px rgba(16,24,40,0.06)`; dark `0 1px 3px rgba(0,0,0,0.4), 0 10px 28px rgba(0,0,0,0.4)` | app.css |
| локальные радиусы | `pre/details/iframe/html-output 8px`, `img 6px` | app.css |
| `.read` | `max-width: 92rem; padding: 2rem 1.5rem 6rem` | app.css стр. 379 |
| `.read.with-toc` | `margin-left: 17rem; max-width: min(92rem, calc(100vw - 17rem - 2rem))` | app.css стр. 666 |
| `.read .cell` | `margin: 0 0 1.1em` (≈18,5 px) | app.css стр. 389 |
| `ul/ol` | `padding-left: 1.6em` | app.css |
| blockquote | `border-left: 3px var(--border); bg var(--bg-soft)` | app.css |
| `.home-shell` | `--home-nav-w: clamp(14.5rem, calc(48.75vw - 14.75rem), 34rem); max-width: 90rem` | app.css |
| брейкпоинты | `@media (max-width: 60rem)` (стр. 433, 679, 935 — TOC в оверлей, одна колонка); `@media (max-height: 53rem)` (плотность главной); `prefers-color-scheme: dark`; `prefers-reduced-motion: reduce`. **`@media print`/`@page` в `env/` нет** | app.css |
| презентер | `.presenter { grid-template-columns: minmax(0,1.6fr) minmax(0,1fr); grid-template-rows: auto auto 1fr; gap 0.9rem; padding 0.9rem; height 100vh }`; `.timer 1.4em/700 tabular-nums` | app.css стр. 559–608 |

### 2.4. Фигура: размеры (ENV-27 / ENV-45)

| Правило | Значение | Где |
|---|---|---|
| единая ширина | `:where(figure.figure, figure.figure-svg, figure.figure-media) img { display:block; width:100%; max-width:100%; height:auto; margin:0 auto }` — **без max-width в px и без max-height** | app.css стр. 224–231 |
| высокая фигура | `TALL_ASPECT = 1.6` (render.js стр. 329): при aspect < 1.6 → `data-aspect="tall"`, `--figure-aspect`; CSS `container-type: inline-size; width:auto; max-width:100%; height: min(62vh, calc(100cqw / var(--figure-aspect))); max-height: 62vh` | app.css стр. 243–251 |
| карточка | `figure.figure` (PNG без артефакта): bg `--figure-bg`, рамка, `--radius`, `padding 0.6rem`, тень; `figure.figure-svg` и `figure.figure-media`: фон transparent, та же рамка/тень/отступ (класс `figure-svg` получают и PNG-пары тяжёлых ячеек — render.js стр. 673) | app.css стр. 171–207 |
| источник aspect | `env/build.py::_figure_aspect` (SVG: width/height pt × 96/72, иначе viewBox; PNG/GIF/JPEG — заголовок файла), иначе `img.naturalWidth/naturalHeight` после загрузки | build.py, render.js |
| интерактив | `iframe.html-output { width:100%; border 1px var(--border); radius 8px; bg var(--panel) }`; `.plotly { width: 100% }`; ползунок `.precalc-slider { --precalc-thumb: 18px }` | app.css |

**Оценка масштаба текста в SVG (по константам, не замер).** Текст в SVG задан в pt (`font-size: 12.1px` — деления, `13.2px` — подписи осей/заголовок; viewBox в pt). Так как карточка тянется на ширину колонки, фактический кегль = `size × (W_col_px / (width_pt × 96/72))`, где `W_col` ≈ `min(92rem, 100vw − 19rem) − 48px − 19px`. При 1440 px (W_col ≈ 1069 px): медианная фигура 921,95 pt (1229 px) → ×0,87 → деления ≈ 10,5 px; фигура 349 pt → ×2,3 → ≈ 28 px; фигура 1575 pt (aspect 1,1 → `tall`, высота ограничена 62vh ≈ 558 px при 900 px) → ×0,29 → ≈ 3,5 px. Кегль текста графиков не фиксирован ничем и гуляет в ~8 раз.

---

## 3. Стиль графиков matplotlib

### 3.1. Что задано в ноутбуках (замер по JSON 24 ноутбуков)

| Параметр | Факт |
|---|---|
| тема | `sns.set_theme(style="whitegrid", font_scale=1.1)` — 18 ноутбуков (01, 03–09, 11–17, П3, П4, П7); `sns.set_theme('whitegrid')` / `sns.set_style("whitegrid")` без `font_scale` — 02, П1, П2; **нет ни set_theme, ни set_style — 10 (plotly), П5, П6** |
| rcParams | `figure.facecolor='white'` ×18, `axes.grid=True` ×16, `grid.alpha=0.3` ×16; одиночные: `figure.figsize` (02: `(16, 6)`), `font.size` (02: 12, П1: 11), `figure.dpi`. Переопределений `font.family` — 0 |
| палитра | `BLUE/RED/GREEN/GRAY = '#4C72B0','#C44E52','#55A868','#7F7F7F'` (seaborn deep) — 12 ноутбуков; + `ORANGE '#DD8452'`, `PURPLE '#8172B3'` — 03, 07, 12, 14, 17; иные: 04 `REFERENCE_COLOR '#52514e', REAL_COLOR '#2a78d6', NULL_COLOR '#eb6834'`; 10 (plotly) `C_FUT '#d95f02', C_EFF '#1b9e77', C_CONT '#999999'`. Всего в коде 49 разных hex-литералов, 219 вхождений; топ: `#4c72b0`×22, `#c44e52`×20, `#e74c3c`×20, `#55a868`×19, `#3498db`×16, `#7f7f7f`×16, `#222222`×16 |
| figsize | 114 различных пар (w, h), 201 вхождение; топ: `(14, 4.5)`×9, `(16, 6)`×8, `(10, 4.5)`×6, `(11, 4.5)`×6, `(16, 5)`×5, `(17, 4.6)`×5; экстремумы `(22, 20)`, `(18, 9)`, `(9, 11)`, `(13, 11)`, `(9, 2.6)` |
| заголовки | `set(title=…)`/`set_title` — ≈243 (regex), `suptitle` ×13, `ax.text`/`annotate` ×49; заголовок формулируется как вывод (л06: `ax_l.set(title='Визиты по дням истории (красное — выходные)')`) |
| формат чисел | три стиля тысяч: `spaced()` (л06: `f'{value:,.0f}'.replace(',', ' ')`), `format_n_ru()` (л07: `f"{int(n):_}".replace("_", " ")`), `«10,000»`/`«10000»` (VISUAL-AUDIT §4.8); доли — f-string `%` (128 спецификаций) и `FuncFormatter`/`PercentFormatter` ×17 |
| легенды | `loc` литералом: `left`×22, `upper left`×14, `upper right`×12, `lower right`×12, `lower center`×5, `upper center`×4; `bbox={'facecolor': 'white'}` ×3 (ENV-28) |
| шрифт | не задан; seaborn подставляет `font.sans-serif = ['Arial', 'DejaVu Sans', 'Liberation Sans', 'Bitstream Vera Sans', sans-serif]` — этот список и пишется в SVG (`font-family: 'Arial', 'DejaVu Sans', 'Liberation Sans', 'Bitstream Vera Sans', sans-serif`) |

### 3.2. Файлы инструмента

- `figures/rc/matplotlibrc` (9 строк): `svg.hashsalt: env09-pilot`; `svg.fonttype: none`. Остальное — дефолты matplotlib + `sns.set_theme` в коде ячейки (ADR 0036 D2: rc-стиль был бы перекрыт `sns.set_theme`).
- `figures/style/dark.mplstyle` (18 строк): `text.color "#e8eaed"`, `axes.edgecolor "#9aa3af"`, `xtick.color/ytick.color "#9aa3af"`, `grid.color "#2b313a"`, `legend.edgecolor "#2b313a"`, `figure.facecolor: none`, `axes.facecolor: none` — документированная палитра для читателя/теста ENV-63; сам restyle использует собственные константы.
- `figures/restyle.py` (183 строки): `DARK_TEXT "#e8eaed"`, `DARK_MUTED "#9aa3af"`, `DARK_BORDER "#2b313a"`, `DARK_PLATE "#181c22"`, `_TOL = 0.005`. `restyle_dark(fig)`: фон фигуры и осей → transparent; заголовки/подписи осей → text; `tick_params(colors=DARK_MUTED)`; spines → muted; видимые gridlines → border; `ax.texts`: bbox face → plate без рамки, текст цвета темы → text; чёрные линии → muted; чёрные края коллекций → muted; рамка легенды прозрачная, край → border; `fig.texts`/`fig.legends` — то же. **Цвета данных не трогаются.** Таблица светлых значений берётся из фактических стилей корпуса (`sns.axes_style`, rc), не литералами.
- `figures/fix_dark_svg.py` (378 строк): пост-проход по готовым dark-SVG (ENV-28b): `THEME_TEXT "#262626"`, `LIGHT_FILLS ("#ffffff","#f8f8f8","#f0f0f0","#eaeaea")`, правки с XML-проверкой, идемпотентно; `--lesson | --all | --check --all`.
- Светлая SVG несёт фон: `patch_1 style="fill: #ffffff"` (фигура) и `patch_2 fill: #ffffff"` (оси); тёмная — без заливок (`transparent=True`), карточка `figure.figure-svg` transparent.

### 3.3. Что видно внутри SVG (замер, л06)

| Файл | viewBox (pt) | `<text>` | `<path>` | `<image>` | fills (light) | stroke (light → dark) |
|---|---|---|---|---|---|---|
| `gen040` | 850.08×286.85 (aspect 2.96) | 21 | 21 | 0 | `#ffffff`×2 | `#cccccc`×13 → `#2b313a`×9; `#262626` → `#9aa3af` (текст) |
| `b11-weekly` | 921.95×272.95 (3.38) | 31 | 113 | 0 | `#ffffff`×3 | |
| `Gc_niXtqCy2M` | 1123.20×400.54 (2.80) | 45 | 2062 | 2 (base64 PNG — растрированный слой) | данные `#0d3f76`, `#4f9bc7`, `#144e8a`… (не меняются) | |
| `interact/gen056__alpha__0` | 849.94×343.49 (2.48) | 19 | 27 | 0 | `#ffffff`×2 | |

Шрифтовые размеры в файле: `12.1px` (деления), `13.2px` (подписи осей, заголовок), в плотных — `10px`, `8.47px`; единица — px при viewBox в pt (1 pt = 1 px при 72 dpi). Текст — `<text>` с `text-anchor`, `transform="rotate(-0 …)"` (пути не используются). Один и тот же `<image xlink:href="data:image/png;base64,…">` встречается и в light, и в dark — растровый слой не перекрашивается.

---

## 4. Слой Plotly / JS

| Компонент | Факт | Где |
|---|---|---|
| использование | л10 — вся графика на plotly (`go.Figure` ×9, `FigureWidget` ×3 в `interact`, `pio.templates.default = "plotly_white"`); функция `style(fig, height=440, …)`: `template="plotly_white"`, `title font size=15`, `legend font size=11`, `margin l60 r20 t70 b50`, `gridcolor="rgba(0,0,0,0.07)"`; палитра занятия `C_FUT '#d95f02'`, `C_EFF '#1b9e77'`, `C_CONT '#999999'` | ноутбук л10, code-ячейка 3 |
| тема «Лектория» | `env/js/plotly-theme.js` (125 строк): `PLOTLY_THEME_LIGHT` — `paper_bgcolor/plot_bgcolor 'rgba(0,0,0,0)'`, `font.color '#1a1d21'`, `annotationdefaults.arrowcolor '#5c6470'`, `hoverlabel.bgcolor '#ffffff'`, оси `gridcolor '#e3e6ea'`, `zerolinecolor/linecolor '#5c6470'`, `tickfont.color '#5c6470'`, `title.font.color '#1a1d21'`, легенда прозрачная; DARK — `#e8eaed` / `#9aa3af` / `#2b313a` / hoverlabel `#111418`. `applyPlotlyTheme(spec, dark)` глубоко мержит в `layout.template.layout`, `replaceTraces` (line/marker/error), `replaceLayout` (annotations/shapes/title) — заменяются **только** чёрные/белые (`BLACKS`/`WHITES`) | plotly-theme.js |
| чего тема не задаёт | **нет `font.family`, `font.size`, масштаба** → plotly рисует своим дефолтом `"Open Sans", verdana, arial, sans-serif` (вендорного Open Sans в `env/vendor` нет → фактический шрифт браузерный fallback). Кегли л10 заданы в ноутбуке (15/11 px) — третья типографика рядом с CSS и matplotlib | plotly-theme.js, л10 |
| рендер | `renderPlotly(el, value, live)`: `staticPlot: live ? false : true`, `responsive: true`; plotly грузится через `vendor/jupyter/require.js`; в чтении — статично (ENV-26) | render.js |
| кадры | `…__<k>.plotly.json` (`kind: plotly`), эталон `…__ref.plotly.json`; пары light/dark нет — темы применяет JS при рендере (ADR 0040). Курс: 27 кадров JSON, кадр 10 079–439 906 Б (ADR 0040, 2026-12-11) | runner.py, ADR 0040 |
| HTML-вывод | `iframe.html-output` (sandbox `allow-same-origin`), стили `env/css/html-output.css`; палитра передаётся списком `HTML_OUT_VARS = --bg, --bg-soft, --panel, --text, --muted, --border, --accent, --accent-soft, --font, --mono`; кегль `--html-out-font-size` | render.js, html-output.css |
| подсветка кода | highlight.js (vendored), токены `--tok-*` | app.css |
| формулы | KaTeX (vendored css+js, `font-src 'self'` — шрифты KaTeX в `env/vendor/katex`) | read.html |

---

## 5. Слой слайдов (presenter / audience)

| Что | Факт | Где |
|---|---|---|
| источник слайда | `metadata.slideshow.slide_type` ∈ `slide`/`subslide`/`fragment`/`skip`/`notes`; без тегов `slide` — автонарезка по ATX-заголовкам | env/build.py, env/README |
| рендер | `renderSlideCells(container, data, slide, fragment, reveal, onToggle, extra)` — **тот же рендер ячеек, что и в чтении**: markdown, код (свернут/скрыт по ролям), фигуры-пары, кадры, plotly; `.slide-title` (inline markdown), `.slide-subtitle`, `.slide-run-state` chip | render.js |
| аудитория | `audience.html`: `<div class="slide" id="slide">`; `audience.js` — `render()` → `renderSlideCells(box, data, slide, state.fragment, state.reveal, null, renderOpts())`; `OWN_LIMIT_MS = 300*1000`, `PRESENTER_WAIT_MS = 700`; `?autorun=1` / `?kernel=off`; `subscribeTheme(() => render())` | audience.js (302 строки) |
| ведущий | `presenter.js` (695 строк): `DEFAULT_TIMER = 90*60`, `CELL_LIMITS = [60,300,900,0]`, `cellLimitMs = 300*1000`; `goNext/goPrev` — сначала фрагмент, потом слайд; `#stage`, `#next` (следующий слайд без фрагментов), `#notes`, `#toc`, счётчик; `openAudience()` → `audience.html#slug` + `requestFullscreen()` | presenter.js |
| типографика слайда | `.slide { width:100%; max-width:none; padding: 3vh 2vw; font-size: clamp(1.05rem, 2.2vw, 1.5rem); line-height: 1.5 }`; `h1 clamp(1.6rem,4.2vw,3rem)`, `h2 clamp(1.35rem,3.2vw,2.2rem)`, `h3 clamp(1.15rem,2.6vw,1.7rem)`; `.slide-title clamp(1.6rem,4.2vw,3rem) 700 -0.015em 1.15`; `.slide-subtitle clamp(1.05rem,2vw,1.4rem) --muted`; `aside.box` на слайде — нейтральный отступ `0.35em 0` | app.css стр. 349–376 |
| масштаб | **нет** `transform: scale`/`zoom`/фиксированного холста 16:9: масштаб только через `vw`-clamp; фрагменты — показ/скрытие по индексам; сетки слайда (title/body/columns) нет | app.css (grep), presenter.js |
| чего нет | своей палитры/токенов для слайда, ограничения ширины строки (`.slide max-width: none`), выравнивания по сетке, режима «слайд из заголовка-вывода + одна фигура», print/PDF-экспорта, нижнего колонтитула (номер/занятие) | — |

---

## 6. Решения и инварианты, на которые опирается стиль

| Правило | Содержание | Источник |
|---|---|---|
| ENV-27 | один размер: каждая картинка фигурной карточки — `width: 100%; height: auto` контентной колонки, по центру; пропорции только из файла (ENV-105/106) | бэклог ENV-27, app.css |
| ENV-45 | `TALL_ASPECT = 1.6`, `62vh`, `100cqw` — высокие фигуры вписываются в колонку и в высоту без искажений | render.js, app.css |
| ENV-28 | тёмная тема без плашек: `restyle_dark` перекрашивает роли (bbox, легенды, оси, сетка), данные не трогает; ENV-107/108 | бэклог ENV-28, restyle.py |
| ENV-09 / ADR 0036 | свет и тьма — **одна фигура одного прогона** (`restyle` той же `Figure`); светлая таблица ролей — из фактических стилей корпуса; тёмная — из `app.css`; `svg.hashsalt` и `metadata Date None` — байтовая воспроизводимость; SVG через `<img>` — инлайн отклонён (инъекции, второй путь рендера) | ADR 0036 D2 |
| ENV-62/63 | геометрия light/dark равна (мультимножество путей), фон dark прозрачен; одна палитра: `dark.mplstyle` = CSS (тест), светлая таблица — не литералы | ADR 0036 |
| вес | файл ≤ 3 МБ (`LIMIT_FILE = 3*1024*1024`), Σ(light+dark SVG) ≤ 3× PNG base64 занятия (ENV-75); тяжёлые — PNG-пары по явному `heavy.json` (ENV-74/76): 5 ячеек (л01 `Gf7CoFW24qyR`, л09 `TwqqpRb125sI`, л12 `gen038`, п1 `6138f219`, п3 `cell-008`); кадры: `file_mb 3, call_mb 18, lesson_mb 40, course_mb 60, svg_call_mb 1.5`, `grid 20`, `frame_budget_s 240` (`figures/interact.json`) | build.py, interact.json |
| ядро | 03, 07, 12, 15, П1, П2: только `outputs`, числа markdown и строка `SEED` (ENV-60); текстовый слой вне ядра — только по ADR 0042 | CLAUDE.md §3.7, ADR 0036 D8, ADR 0042 |
| числа | каждое число текста = вывод ячейки (ENV-33, `numcheck`); числа в заголовках графиков и подписях — из кода, не руками | CLAUDE.md §3.2, ADR 0036 D6 |
| ENV-26 | чтение статично: нет ▶/■/⟳, `read.html` не грузит `kernel.js`/`widgets.js`, 0 запросов к ядру (ENV-103/104); интерактив — предрасчитанные кадры ENV-21 | бэклог ENV-26 |
| ENV-10 | две полноценные темы + переключатель ☀/☾/◐, одна палитра на всё (ENV-35…38: одинаковый набор переменных, нет `#fff/#000` вне палитры) | бэклог ENV-10, theme.js |
| ENV-58 | план: аудит «JS-рендер vs готовые SVG/PNG», нет пар «статичный график + интерактив того же расчёта» (ENV-178/179); перевод выводов на JS-рендер из данных — решение по объёму | бэклог ENV-58 |
| B25 | единый модуль графиков (`setup_style()`, `log_axis`, `ci_label`, `legend_outside`, палитра для дальтоников, `heatmap(grid=False)`, `fmt_n`, «≤ 3 панелей, ширина ≤ 15″»); ослаблен до «новые и перевыполненные ячейки» | бэклог B25, VISUAL-AUDIT §6 |
| ENV-57 | боксы по типам (`BOX_TYPES`: definition/theorem/takeaway/example/exercise/question/walkthrough/warning/remark/solution), код свёрнут по умолчанию (≤ 3 строк без вывода — сводкой) | бэклог ENV-57, render.js |

---

## 7. Разрывы и возможности

1. **Нет единого источника токенов.** Палитра живёт в 5 местах литералами: `app.css` (`:root` ×2 + media-дубль), `plotly-theme.js`, `restyle.py`, `dark.mplstyle`, `fix_dark_svg.py` (+ `html-output.css` через `HTML_OUT_VARS`). Связь matplotlib↔CSS — ручное копирование hex с комментарием «значения равны переменным env/css/app.css» и тестом ENV-63. *Возможность:* один машиночитаемый файл палитры (например `env/tokens.json`), из которого генерируются `:root`, plotly-тема и Python-константы; CSS-переменные — производные.
2. **Три типографики.** CSS — системный стек (`--font`); matplotlib — seaborn `font.sans-serif` (`Arial` → `DejaVu Sans`…) с `font_scale=1.1` (12,1/13,2 pt в SVG, реальный кегль зависит от ширины колонки, §2.4); plotly — дефолт `"Open Sans", verdana, arial, sans-serif` без семьи/кегля в теме, кегли заданы в ноутбуке л10 (15/11). Плюс Material на публичном сайте. *Возможность:* зафиксировать один шрифтовой стек и шкалу кеглей для графиков (в `matplotlibrc`/`setup_style()` и в plotly-теме), а кегль SVG-текста — через фиксированную «опорную ширину» фигуры (например 1000 px) вместо «ширина колонки».
3. **Стиль размазан по 24 ноутбукам.** 3 варианта `set_theme`, 3 ноутбука без темы, 49 hex-литералов, 114 разных `figsize`, 3 формата тысяч, легенды 8 разными `loc`, `bbox facecolor white` ×3. ADR 0036 D2 прямо называет причину перехвата: «стиль в 21 месте задаётся в коде». *Возможность:* B25a/b — модуль стиля + шаблон setup-ячейки, инвариант «одна setup-ячейка»; миграция при касании (ядро — последним).
4. **Шрифт SVG не внедрён.** `svg.fonttype: none` → `<text>` с `font-family: 'Arial', 'DejaVu Sans', …` рендерится шрифтом читателя (`<img>`-SVG, `font-src 'self'`); метрики для раскладки считал matplotlib в Docker-образе, где Arial может отсутствовать (VISUAL-AUDIT §4.7 фиксирует DejaVu в PNG). Итог: разные читатели видят разный шрифт и, потенциально, разные переносы/выравнивания подписей. *Возможность:* зафиксировать шрифт в `matplotlibrc` (`font.family`) с проверкой наличия в образе; либо веб-шрифт в `env/vendor` + указание его первым в стеке.
5. **Кегль текста графиков не контролируется** (оценка §2.4: ~3,5…28 px на 1440 px). Средние 182 из 200 фигур — широкие (aspect ≥ 1.6), 18 — высокие (ограничение 62vh); 2 — выше, чем шире. *Возможность:* шкала figsize (2–3 типоразмера: широкая 16:5, двойная 2-панельная, квадратная) и проверка «кегль ≥ 11 px при опорной ширине» в тесте по `viewBox`.
6. **Цвета данных вне палитры.** `restyle` не трогает данные — правильно; но палитра данных (seaborn deep `#4C72B0…`) не связана с UI-акцентом `--accent #3b6fd4`; `RED/GREEN` как единственное различие — P2/P3 по VISUAL-AUDIT §4.6. *Возможность:* палитра данных как часть дизайн-системы (blue/orange «хорошо/плохо», второе различие — маркер/штрих), тестируемая на контраст в обеих темах (данные не меняются restyle'ом — те же hex в dark).
7. **Слайдовый слой — не дизайн-система.** Тот же рендер ячеек, `vw`-clamp, `max-width: none`, нет холста/сетки/масштаба/колонтитула/print. *Возможность:* типы слайдов (заголовок-вывод + одна фигура; двухколоночный; формула), фиксированный холст с `transform: scale`, `@media print` для PDF.
8. **Документация дрейфует:** `env/README.md` стр. 231 — «по умолчанию 9 значений», фактически `figures/interact.json "grid": 20` и `runner.py` стр. 748 `get('grid', 20)` (л06 `gen043` — 17 кадров по шагу слайдера 0,25, `gen056` — 20). *Возможность:* число из конфига в README генерируется или ссылается на файл.
9. **Публичный сайт — вторая система** (Material indigo/slate, PNG на белой подложке `#fff`, `.md-grid 85rem`, таблицы `.8rem`), SVG-пары туда не попадают (M0). *Возможность:* токены `extra.css` из того же `tokens.json`; тема slate согласована с `--bg #111418`.
10. **`--figure-bg` белый в тёмной теме** — PNG-выводы без артефакта остаются белой карточкой в dark (ENV-06 G.3); после перевыгонов таких почти нет (5 тяжёлых идут парами через `figure-svg`), но правило живёт. *Возможность:* убрать токен или задать `--figure-bg: var(--bg)` в dark для карточек без артефакта (с проверкой читаемости PNG с белым фоном).

---

## 8. Факты о весе и форматах

| Факт | Значение | Источник |
|---|---|---|
| `figures/` всего | `.svg` 1198 файлов / 34,02 МБ; `.png` 298 файлов / 17,88 МБ | замер (`Get-ChildItem figures -Recurse`) |
| фигурные SVG-пары (без `interact/`) | 200 light-файлов → 100 пар + 18 tall/182 wide; ширина 349,2…1574,96 pt, медиана 921,95 pt; высота 157,9…1435,3 pt; aspect: `<1` — 2, `1–1.6` — 16, `1.6–2.5` — 70, `2.5–3.5` — 82, `≥3.5` — 30 | замер по `viewBox` |
| крупнейшие light-SVG | `28cdb08c` 805 КБ (1575×1435 pt, aspect 1,1), `gen019` 479,7 КБ, `Gc_niXtqCy2M` 411,7 КБ, `SY-4Cth72bUE` 359,5 КБ, `c4411ef6d009` 314,2 КБ | замер |
| л06 (пример занятия) | `b11-weekly` 38,7 КБ (light 38 700 Б / dark 38 776 Б), `gen040` 12,0 КБ, `RVDWY0RnnLCP` 18,2 КБ, `QliO3mPOXe0v` 69 КБ, `viz_expectation` 130 КБ, `Mj9q78_oqbe3` 239,6 КБ, `Gc_niXtqCy2M` 421,6 КБ; dark ≈ light + 50…600 Б | замер |
| кадры л06 | `gen043__prior_mean__0..16` PNG-пары 130–194 КБ/кадр (ref 85/91 КБ); `gen056__alpha__0..19` SVG-пары ≈15 КБ/кадр | manifest.json, замер |
| кадры курса (ADR 0040, 2026-12-11) | 33 вызова: 280 кадров (253 SVG + 27 `plotly.json`), 596 файлов, 29 446 206 Б из 31 457 280 Б (запас 1,92 МиБ) | ADR 0040 |
| SVG-заголовок | `width/height` в **pt** + `viewBox` в тех же единицах, `version="1.1"`, `<metadata>` RDF без даты; `<defs><style>*{stroke-linejoin: round; stroke-linecap: butt}</style>` | gen040-light.svg |
| текст | `<text>` (не пути): `style="font-size: 12.1px; font-family: 'Arial', 'DejaVu Sans', 'Liberation Sans', 'Bitstream Vera Sans', sans-serif; text-anchor: middle; fill: #262626"`; dark — `fill: #9aa3af` (деления), `#e8eaed` (подписи/заголовки) | gen040-*.svg |
| фон | light: `patch_1 fill #ffffff` (фигура) + `patch_2 fill #ffffff` (оси); dark: заливок нет (`transparent=True`), CSS-карточка transparent | gen040-*.svg, restyle.py |
| растр внутри SVG | `<image xlink:href="data:image/png;base64,…">` (растрированные слои heat-map) — не перекрашивается, одинаков в light/dark | Gc_niXtqCy2M |
| сетка/оси | light grid `stroke: #cccccc; stroke-opacity: 0.3` (из `grid.alpha=0.3`), dark grid `stroke: #2b313a; stroke-opacity: 0.3`; spines light `#7f7f7f` → dark `#9aa3af`; текст light `#262626`×21 → dark `#9aa3af`×14 (деления) + `#e8eaed`×7 (подписи/заголовок); цвета данных `#c44e52`×2, `#55a868`×3 — одинаковы в обеих темах | gen040-*.svg |
| веб-шрифты в бандле | только KaTeX (`env/vendor/katex/fonts`, 20 файлов woff/woff2/ttf); Open Sans не вендорится — упоминается лишь как дефолт plotly в `env/vendor/plotly/*.js` | env/vendor |
| PNG | `PNG_DPI = 100`; тяжёлые ячейки и кадры при `svg_call_mb > 1.5`; карточка `figure.figure`/`figure-svg` с `padding 0.6rem` | runner.py, interact.json |
| `viewBox` → `aspect` | `env/build.py::_figure_aspect`: 4 знака; `pt` → `×96/72` (`_LENGTH_PX`); в бандле `cell.figure_aspects`, у кадров `fr.aspect` | build.py |
| бандл | `manifest.json` (slug, data, notes, figures), `data/<slug>.json`, `notes/`, `notebooks/<slug>/data/`, `figures/<slug>/` (+ `interact/`); публичный MkDocs — только PNG | env/README, build.py |

---

## Приложение А. Точки расширения для дизайн-системы

1. **`figures/rc/matplotlibrc` + `setup_style()` (B25a)** — шрифт, кегли, figsize-шкала, палитра данных, формат чисел: один раз в инструменте, проверить `fc-list` в образе; ядра 03/07/12/15/П1–П2 касаются только через ENV-09-перевыгон.
2. **`env/js/plotly-theme.js` + `HTML_OUT_VARS`** — добавить `font.family/size`, единый масштаб; генерировать из того же источника, что `:root`.
3. **`app.css :root` → `tokens.json`** (и `site/extra.css` из него же) + слайдовые правила (холст, сетка, print) — без изменения JS-контрактов (`data-aspect`, `--figure-aspect`, `figure-svg/figure-media`).

## Приложение Б. Что проверялось скриптами (воспроизведение)

- Ноутбуки: `json.loads` по `1. Дизайн и анализ экспериментов/*/lecture.ipynb|practice.ipynb`, regex по `source` code-ячеек (`set_theme`, `font_scale`, `figsize`, hex-литералы, `loc=`, `bbox`).
- SVG: `Get-ChildItem figures -Recurse -Filter *-light.svg` → `viewBox` → aspect; счёт `<text>/<path>/<image>`, `font-family`, `fill/stroke`.
- Веса: `Get-ChildItem figures -Recurse -Include *.svg,*.png | Measure-Object Length -Sum`.
