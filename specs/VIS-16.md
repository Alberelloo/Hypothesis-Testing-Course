> **Отменено ADR 0061** (P1-06: презентационный слой удалён).

# VIS-16 · Глобальный кегль фигур: минимальный `font-size` каждого SVG ≥ 13,0 для всех 24 занятий (единый формат; решение заказчика 2026-12-20)

**Статус:** todo (на реализацию; зависит от закрытых VIS-09f f2, VIS-08a, VIS-15).
**Трудоёмкость:** L (перевыгонка 24 занятий ≈1 ч+, см. «Риски»).
**База границ и фактов:** `d9d7f07` (HEAD, закрытие VIS-09f f2). Дерево чистое, кроме untracked `research/` и `docs/design/voice-defense*` (файлы заказчика — не трогать).
**Решение заказчика 2026-12-20 (вопрос 2, `1ab6539`):** «как считаешь нужным; но глобально для всех один формат, чтобы все презентации и слайды были в одной стилистике, проверяем только на 2 и 16» → правка **общего инструмента** и перевыгонка всех 24.

---

## 1. Зачем

Сейчас `figure_min_fonts` курса (минимум `font-size` в SVG-фигуре) — 4,004…20,579; **156 из 197** SVG-фигур < 13,0 (149 < 12,5). На слайдах подписи мелкие; «герой» по правилу VIS-09f возможен только при `min_font ≥ 12,5` и широком `aspect ≥ 3,23` (фактический слот `min(1728, 0,65·790,4·aspect)`). После VIS-09f f2 в 02 — 14 из 18 значений < 13,0 (минимум 9,36), в 16 — все 11 < 13,0 (минимум **4,004**, а не 5,72: 5,72 — у `l16-fisher-swap/region/region-0051`, 8,0 — у `b10d-estimate`, 10,0 — у `gen048`/`b10d-funnel`).

Заказчик просит один стиль для всех лекций → VIS-16 поднимает **минимальный** кегль каждой фигуры глобально, в общем инструменте, и перевыгоняет все 24 занятия. Ноутбуки не трогаются: меняются только инструмент, фигуры и ожидания тестов/документов.

---

## 2. Решение по механизму (Т.1)

### 2.1. Метрика и порог

- Метрика VIS-16 — **`figure_min_fonts`**, как её считает `env/build.py:649–655` (`_svg_min_font`: `min` по `font-size:\s*([0-9.]+)px` и `font-size="([0-9.]+)"` в **light**-SVG; 1 значение на фигуру, у тяжёлых PNG — `None`). Это **минимальный `font-size` в единицах viewBox (pt)**, а не нормированный на viewBox px; в документах VIS-09c он назван «px при 900». VIS-16 поднимает именно эту метрику (её же потребляет hero-правило `min_font · slot_w / 900 ≥ N`).
- **Порог: 13,0** (то же число, что у VIS-6/D3). В `figures/runner.py` (SETUP_TEMPLATE) вводится константа порога (например, `_MIN_FONT_PX21 = 13.0`) и **сохраняется** существующее условие VIS-6: `max(font-size) × 900 / viewBox_width ≥ 13`. Дополнительно вводится **минимум**: `min(font-size) ≥ 13.0` (обе величины — по сохранённому light-SVG).
- Никакие `figsize`/viewBox-геометрии не задаются и не масштабируются: `_apply_font_size21` (`runner.py:143–152`) остаётся как есть (D3, `pt = 13·width_pt/900`), меняется только **доводка** `_enforce_min_font21`.

### 2.2. Правка `figures/runner.py` (единственный изменяемый файл `TOOL_FILES`)

Сейчас (`runner.py:200–247`):
- `_svg_font_ratio21(path)` — `max(font-size) × 900 / viewBox_width`;
- `_enforce_min_font21(fig, lp)` — пока `ratio < 13.0`, масштабирует **все** тексты (`fig.findobj(_Text21)`) одним множителем `13.0 / ratio * 1.002` (иерархия кеглей сохраняется) и пересохраняет light-SVG; вызывается в `_capture_open` (`runner.py:266`) для всех не-тяжёлых захватов (включая SVG-кадры interact).

Требуется:
1. Добавить `_svg_min_font21(path)` — `min` по тем же двум regex, что `env/build.py::_svg_min_font` (и `tests/test_VIS09b.py::_svg_min_font`): `font-size:\s*([0-9.]+)px` и `font-size="([0-9.]+)"`; `None` — текста нет. `_svg_font_ratio21` сохранить (имя нужно `tests/test_VIS02b.py:398`).
2. `_enforce_min_font21(fig, lp)`:
   - после каждого сохранения читать `min_raw = _svg_min_font21(lp)` и `ratio = _svg_font_ratio21(lp)`;
   - условие выхода: `min_raw is None or ratio is None` (нет текста) **или** (`min_raw >= 13.0` **и** `ratio >= 13.0`);
   - иначе `factor = max(13.0 / min_raw, 13.0 / ratio) * 1.002`, масштабировать все `Text` (как сейчас), пересохранить `_save_light21(fig, lp, False)`, повторить (лимит итераций 8 сохранить);
   - докстринг/комментарий: «VIS-6: max ratio ≥ 13 **и** VIS-16: min font-size ≥ 13,0 (обе темы, т.к. dark — restyle той же фигуры; `figure_min_fonts` = min light-SVG)».
3. `figures/rc/matplotlibrc` **не менять**: `tests/test_VIS02b.py:345–352` требует ровно две некомментарные строки (`svg.hashsalt: env09-pilot`, `svg.fonttype: none`); кегль задаётся в SETUP_TEMPLATE, как и раньше (D3). `figures/style/dark.mplstyle`, `figures/palette.py`, `figures/restyle.py`, `figures/restyle_gif.py`, `figures/fix_dark_svg.py`, `figures/build.py`, `figures/heavy.json`, `figures/interact.json`, `figures/timeouts.json`, `tests/exec_helpers.py` — **не менять**.
4. Следствие: `tool_sha256` меняется (файл в `TOOL_FILES`, `figures/build.py:37–47`) → все 24 манифеста STALE; `requirements_sha256` не меняется (пакетов не ставить).

### 2.3. Что происходит с разными видами фигур

- **197 статичных SVG** (24 занятия, light+dark; dark — тот же кегль: проверено, мультимножества `font-size` light и dark совпадают у всех 197): все получат `min(font-size) ≥ 13,0` (фактически ≈13,03 из-за `×1,002`; у части фигур порог VIS-6 по `max ratio` поднимет кегль ещё немного). Фигуры, у которых уже `min ≥ 13,0` (41 значение), не масштабируются; их тексты/байты не меняются.
- **6 тяжёлых PNG-карточек** (`figures/heavy.json`: `l01 Gf7CoFW24qyR` ×2, `l09 TwqqpRb125sI`, `l12 gen038`, `p1 6138f219`, `p3 cell-008`): `figure_min_fonts = None`, метрики SVG нет; `_enforce_min_font21` к ним не применяется (как и сейчас), PNG-байты и aspect не меняются. Они **не входят** в условие `min_font ≥ 13,0` (честно: «AAA»-метрики для них не существует); их число/позиции фиксируются тестом (6 `None`).
- **interact**: 35 наборов = 400 SVG-кадров + 25 SVG-эталонов (`svg_files` = 1244 = 2×(197+400+25)). plotly-кадры (`l10` FigureWidget и др.) пишутся JSON, `font-size` px в SVG у них нет — **не измеряются** и в `figure_min_fonts` не входят (35 interact-наборов не входят в 203 статичных фигуры). SVG-кадры/эталоны проходят тот же `_capture_open` → тот же `_enforce_min_font21`: после VIS-16 **850** SVG-файлов `figures/<slug>/interact/*.svg` (было 808 из 850 < 13,0) также получат `min ≥ 13,0`; PNG-кадры (снятые по `svg_call_mb` / heavy) не масштабируются (как и сейчас). В VIS-143 проверяются и static SVG (197×2), и interact SVG (850, если в файле есть `font-size`).
- **plotly-текст** (JSON) и **растр** — вне метрики min_font; «единый формат» для них обеспечивается шрифтом/палитрой D2/D4 (без изменений).

---

## 3. Границы

### 3.1. Разрешённые пути (правки только здесь)

- `specs/VIS-16.md` (этот файл);
- `figures/runner.py` — **единственный** файл `TOOL_FILES` с правкой (см. Т.1); остальные 8 файлов `TOOL_FILES` (`restyle.py`, `palette.py`, `rc/matplotlibrc`, `style/dark.mplstyle`, `heavy.json`, `interact.json`, `timeouts.json`, `tests/exec_helpers.py`) байт-равны `d9d7f07`;
- `figures/(l\d\d|p\d)/**` — перевыгонка всех 24: `manifest.json`, `*.svg`, `*.png`, `interact/**` (`run-outputs.json` в git не входит; `numbers.md` не меняется);
- `figures/viz/preview.html` — только пересборка `python figures/viz/build_preview.py`; сам `build_preview.py` не меняется;
- `reports/viz-figures.json` — пересборка slow-командой (`tests/test_VIZ_figures.py`), руками не править;
- `docs/decisions/0047-visual-language.md` — ревизия **11** (D3: правило минимального кегля; история; шапка; строка VIS-22);
- `docs/decisions/0034-lecture-environment.md` — ревизия **6** (D3.1: факты hero 2 / список, «что меняется относительно ревизии 5»; шапка);
- `tests/test_VIS16.py` — **новый** (VIS-143, VIS-147, VIS-148, VIS-149, VIS-150 и детекторы);
- `tests/test_ENV01.py` — **только** +4 строки `ALLOWED_RX` в конец списка (без комментариев):
  ```python
      r"^specs/VIS-16\.md$",
      r"^tests/test_VIS16\.py$",
      r"^reports/(coder|tester|reviewer)-VIS-16\.md$",
      r"^reports/cycles/VIS-16-.*\.json$",
  ```
- ре-бейзлайн тестов (только названные узлы, §5): `tests/test_VIS01.py`, `tests/test_VIS09a.py`, `tests/test_VIS09b.py`, `tests/test_VIS11.py`, `tests/test_VIS07.py`, `tests/test_VIS08a.py`, `tests/test_VIS09c.py`, `tests/test_VIS09e.py`, `tests/test_VIS09f.py`, `tests/test_VIS15.py`, `tests/test_ENV58.py`, `tests/test_ENV29c.py`;
- `tests/fixtures/viz-figures-pilot-baseline.json` — значения из нового отчёта (если изменились); `tests/fixtures/viz-figures-baseline.json` — только если новый отчёт нарушит храповик (значения из нового отчёта; `after` обновить);
- `tests/README.md` — строка нового `test_VIS16.py`, актуализация описаний затронутых тестов и история правок VIS-16;
- `reports/coder-VIS-16.md`, `reports/tester-VIS-16.md`, `reports/reviewer-VIS-16.md`, `reports/cycles/VIS-16-*.json`;
- `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md` — **только форман** (после PASS), не кодер.

### 3.2. Не входит (не править)

Ноутбуки `*.ipynb` (ни один, включая `source` и `outputs`; перевыгонка исполняет копию и пишет только `figures/<slug>/`), `env/**` (включая `env/build.py`, `env/js/**`, `env/css/**`, `env/README.md`), `design/**` (N=24, canvas, токены не меняются), `course_viz/**`, `site/**`, `figures/build.py`, `figures/palette.py`, `figures/restyle*.py`, `figures/fix_dark_svg.py`, `figures/rc/matplotlibrc`, `figures/style/*.mplstyle`, `figures/heavy.json`, `figures/interact.json`, `figures/timeouts.json`, `tests/exec_helpers.py`, `figures/viz/build_preview.py`, `figures/<slug>/numbers.md`, `tests/test_AI_core_untouched.py`, `tests/test_VIS135.py`, `tests/test_VIS136.py`, `tests/test_VIS13.py` (исторические снимки PRE_F2; ожидается без правок), `tests/test_VIS06.py` (код; фикстура его базы — можно), `tests/test_VIZ_figures.py`, `tests/test_ENV13.py`, `tests/test_ENV31.py`, `tests/test_ENV46.py`, `tests/test_VIS14.py`, `tests/test_VIS02b.py`, `tests/test_VIS03.py`, `tests/test_ENV09.py`, `tests/test_ENV28.py`, `research/`, `docs/design/voice-defense*`, `docs/PROGRESS.md`, `IMPROVEMENT-BACKLOG.md`, `specs/*` кроме VIS-16, `README.md`, ADR 0036, ручной запуск `site/build_site.py` и перевыгонка фигур **архитектором** (это работа кодера).

---

## 4. Факты разведки (проверено на `d9d7f07`)

### 4.1. Текущее распределение `figure_min_fonts` (собранные данные `site_build/env/data/*.json`; `figure_min_fonts` — 203 записи: 197 чисел + 6 `None`)

| Занятие | значений | < 13,0 | min | | Занятие | значений | < 13,0 | min |
|---|---|---|---|---|---|---|---|---|
| l01 | 12 | 9 | 8,32 | | l13 | 17 | 14 | 8,736 |
| l02 | 18 | 14 | 9,36 (`b14-plot`) | | l14 | 2 | 2 | 10,0 |
| l03 | 10 | 10 | 9,0 | | l15 | 13 | 10 | 6,552 |
| l04 | 6 | 4 | 11,44 | | l16 | 11 | **11** | **4,004** |
| l05 | 10 | 6 | 9,36 | | l17 | 19 | 18 | 6,864 |
| l06 | 8 | 5 | 4,42 (`l06-design-plane`) | | p1 | 1 | 0 | 18,331 |
| l07 | 5 | 4 | 10,0 | | p2 | 3 | 1 | 9,36 |
| l08 | 17 | 16 | 9,0 | | p3 | 9 | 8 | 9,36 |
| l09 | 6 | 2 | 10,4 | | p4 | 8 | 5 | 9,0 |
| l10 | 3 | 3 | 6,552 | | p6 | 1 | 0 | 13,52 |
| l11 | 4 | 1 | 11,44 | | p7 | 1 | 1 | 9,36 |
| l12 | 13 | 12 | 8,84 | | p5 | 0 | — | — |

Итого: <13,0 — **156**, <12,5 — **149**; распределение: <5 — 3, [5,8) — 14, [8,10) — 33, [10,12) — 90, [12,13) — 16, ≥13 — 41. Минимум — `l16-fisher-pairs`/`l16-fisher-cloud` (4,004), `l06-design-plane` (4,42), `l10-recursion-steps` (6,552/7,35/6,65), `l16-fisher-swap/region/region-0051` (5,72), `l17 cell-046` (6,864), `l15` (6,552). Максимум — 20,579 (l05).

6 `None` (тяжёлые PNG): `l01 Gf7CoFW24qyR` ×2, `l09 TwqqpRb125sI`, `l12 gen038`, `p1 6138f219`, `p3 cell-008`.
В 02/16: l02 — 14 из 18 <13 (минимум 9,36, а не 10,0; 10,0 — у `uDE0R3oOeeMP`/2-фигурных и др.); l16 — 11 из 11 <13 (`4,004` ×2, `5,72` ×3, `8,0`, `8,84` ×2, `9,36`, `10,0` ×2).

### 4.2. Файлы, куда смотрит сборка

- `reports/viz-figures.json` (`d9d7f07`): fingerprint `1f9583d9…f5f5`; totals `{lessons_with_figures: 23, static_figures: 203, static_svg: 197, static_png_heavy: 6, interact_sets: 35, interact_frames_svg: 400, interact_ref_svg: 25, svg_files: 1244}`; violations `{kegel: {static:0, interact:0}, foreign_color: {static:40, interact:42}, aspect_non_d3: {static:147, interact:318}, duplicate_static_interact: 9, missing_paragraph: 0}`.
- Базовая линия `tests/fixtures/viz-figures-baseline.json`: `after: VIS-02b`, violations `{kegel 0/0, foreign_color 76/126, aspect_non_d3 151/339, duplicate 13, missing 0}` (храповик: отчёт ≤ базы). Пилотная база `tests/fixtures/viz-figures-pilot-baseline.json`: `after: VIS-07`; l06 `{static 8/8, interact_sets 2, interact_svg_pairs 21, aspect_non_d3 5, aspect_non_d3_interact 21, …}`, l07 `{5/5, 3, 21, 4, 21, …}`, l09 `{7/6, 3, 11, 6, 6, …}` (проверяется равенством отчёту, `test_VIS06` VIS-18 и `test_VIS07` VIS-67).
- `figures/viz/preview.html` (`build_preview.py`, 68 пар / 65 SVG; подписи `slug · cell · aspect {:.2f}`) — пересобрать: aspect-значения в подписях могут измениться.
- `figures/<slug>/manifest.json` — `tool_sha256` нов; `notebook_sha256`/`requirements_sha256` прежние; `cache_key` нов; sha всех фигур/кадров нов (кроме фигур с уже `min≥13` и PNG-карточек).
- `figures/build.py::TOOL_FILES` (37–47) и `_env_hashes` (120–129): `runner.py` в списке → единый новый `tool_sha256` для всех 24.

### 4.3. Hero/layout после VIS-16 (пересчёт по `env/build.py::_deck_layout`, `d9d7f07` + замена `figure_min_fonts` на `max(значение, 13,0)`, `min_font=None` как прежде)

- чтение — **513** слайдов (без изменений), колода — **503**, 02 — **22**, 16 — **17**; `text_chars`/ячейки/заголовки не меняются.
- layout-итоги: `title` **202**, `columns` **38**, `text` **261**, `hero` **2** (было 202/38/263/0).
- герои ровно два:
  - **l02, слайд 7** (`Yu17ZIC7SgiU` + **`c18`**): tc 38, aspect 3,8173, min_font 11,648→≥13,0, slot 1728 → 13,0·1728/900 = 24,96 ≥ 24;
  - **l16, слайд 10** (`CVSyTdhDEZDp` + **`gen048`**): tc 37, aspect 3,9021, min_font 10,0→≥13,0, slot 1728 → 24,96 ≥ 24.
- остаются `text`: l02-6 `c15` (aspect 2,987, slot 1534,7 → 22,17 < 24), l02-20 `c100` (2,307 → 17,12), l08-18 `IVjyDivJnJeg` (1,778, slot 913,5 → 13,19), l16-16 `b10d-funnel` (2,569, slot 1320,1 → 19,07); 2-изображенческие l02-14/17/18 — `text`.
- «по старому правилу» (слот 1728) героями были бы 6 слайдов: `l02[6] c15`, `l02[7] c18`, `l02[20] c100`, `l08[18] IVjyDivJnJeg`, `l16[10] gen048`, `l16[16] b10d-funnel`; переезд старого правила в новое — 4 слайда (`c15`, `c100`, `l08[18]`, `b10d-funnel`).
- aspect после перевыгонки может сдвинуться (tight-bbox): у c18/gen048 запас до порога ≥10 %, у c15 для перехода в hero нужно +8,3 % (маловероятно: рост кегля увеличивает и высоту); **обязательно пересчитать по факту** (§5, T.5/T.6) и зафиксировать фактические aspect/min_font; если фактический набор отличается — кодер фиксирует расхождение в отчёте и ре-бейзлайн ведётся по фактическому пересчёту (не подгонкой), а не по этой оценке.

---

## 5. Требуемый результат

### T.1 — Механизм (см. §2): `figures/runner.py`, порог 13,0 для min и VIS-6 для max; `figures/runner.py` — единственный изменённый `TOOL_FILES`; `matplotlibrc` не трогать.

### T.2 — Полная перевыгонка 24 занятий

После правки `runner.py` — `python figures/build.py --lesson N` для всех 24 (N: 1…17, П1…П7; слаг — `build.py`), на хосте с Docker (`course-tests:latest`). Порядок: быстрые 01–05, 07–09, 11–17, семинары; тяжёлые 06/10 и П3 — отдельно; логи — в `%LOCALAPPDATA%\Temp\` (не в репозиторий). Прогон ≈60+ мин (оценка; VIS-02b — 3–4 ч), блоками; повтор занятия после падения идемпотентен по `cache_key`. `figures/timeouts.json`/`heavy.json` не менять; при таймауте ячейки — повтор/эскалация, не «подгонка» лимитов (правка `timeouts.json` изменила бы `tool_sha256` и снова сделала бы все манифесты STALE).
Критерий каждого занятия: манифест переписан (`tool_sha256 == _env_hashes(занятие)[2]`, `notebook_sha256`/`requirements_sha256` прежние, `cache_key` сходится, `_manifest_ok`), `_verify_lesson` пуст (D4, heavy, interact-лимиты и sha), SVG/PNG/кадры соответствуют манифесту. `--verify` через docker inspect из Python-subproc на Windows может падать (npipe, как в VIS-09f) — эквивалент: `_manifest_ok` + `_verify_lesson` (или `--verify` в среде, где docker доступен).
Ноутбуки не переписываются: `figure_min_fonts`/`figure_aspects` пересчитываются сборкой из новых SVG; `notebook_sha256` 24 манифестов = sha256 ноутбуков.

### T.3 — Отчёт и превью

- `reports/viz-figures.json` — пересобрать документированной командой (`python -m pytest tests/test_VIZ_figures.py -m slow -q`; в Docker или `.venv-tests`; slow-тест `build_report` пишет файл); `fingerprint` = пересчёту по 24 манифестам; totals ожидаются 203/35/23/1244 (197 SVG + 6 PNG; 400+25 кадров/эталонов); violations — фактические (kegel 0/0, foreign_color без изменений 40/42; `aspect_non_d3`, `duplicate_static_interact` — из отчёта). Ожидается, что **форматы кадров не переворачиваются** (SVG→PNG только при превышении `svg_call_mb` 1,5 МБ; ближайшие к порогу: `l12 gen015` 1,053 МБ min 10,0; `l16 gen046` 1,033 МБ min 8,84; `l01 c46` 1,483 МБ min 14,56 — не масштабируется; рост SVG при масштабировании текста мал — текстовые теги <3 % байт). Если переворот всё же случился — totals/форматы меняются по факту: кодер фиксирует в отчёте, ре-бейзлайнит totals/тесты по факту и не подгоняет.
- `figures/viz/preview.html` — пересобрать `python figures/viz/build_preview.py`; 68 пар / 65 SVG; сверка генератором (`test_VIS06::test_inv_vis51_preview_is_generated_deterministically`).
- Базы: `tests/fixtures/viz-figures-pilot-baseline.json` — раздел `lessons` = фактическим значениям нового отчёта для l06/l07/l09 (все 11 ключей; если не изменились — не трогать); `foreign_color_exceptions` не менять. `tests/fixtures/viz-figures-baseline.json` — обновить только если новые violations превышают базу; значения — из отчёта; `after` — `VIS-16` (и в пилотной базе при правке). Руками числа не вводить: брать из `reports/viz-figures.json`.

### T.4 — ADR

- **ADR 0047 — ревизия 11** (`docs/decisions/0047-visual-language.md`):
  - шапка: `ревизия 10` → `ревизия 11`;
  - **D3** — аддендум (не ломая существующий текст): минимальный кегль фигур: у всех статичных SVG (24 занятия, обе темы) `min(font-size) ≥ 13,0` (в единицах SVG; `figure_min_fonts`), при сохранении VIS-6 `max(font-size)×900/viewBox ≥ 13`; механизм — `_enforce_min_font21` в `figures/runner.py` (масштабирует все тексты с сохранением иерархии, `figsize` не меняется); 197 SVG + 6 тяжёлых PNG (без SVG-метрики) + interact (SVG-кадры тем же путём, plotly/PNG не измеряются); плотные Fisher/forest при 13,0 — визуальная проверка, переделка формата — отдельной задачей; источник — `specs/VIS-16.md` (VIZ-16; для правила «чисел с единицами» — ссылка на VIS-16 есть);
  - «История ревизий»: строка `| 11 | 2026-12-20 | D3: минимальный кегль фигур ≥ 13,0 (VIS-16) | VIS-16 (спека specs/VIS-16.md) |` (сохранить строки 9/10 и все термины VIS-22);
  - «Инварианты»: строка `VIS-22: ADR — принято (ревизия 10), D1–D8…` → `ревизия 11`;
  - D2/D5/D8 и остальные разделы — без изменений (факты шрифтов/каналов/правила hero не меняются).
- **ADR 0034 — ревизия 6** (`docs/decisions/0034-lecture-environment.md`): шапка `ревизия 5` → `ревизия 6`; в «Контекст» — пункт «Что меняется относительно ревизии 5» (факты D3.1 после VIS-16); D3.1: «факты корпуса (VIS-09f f2)» сохранить как исторические, добавить актуальные **после VIS-16**: 02/16 marked 22/17, 22 auto (464), `deck_slides` 503, чтение 513 (30/19), помеченных 44/23, **hero в корпусе 2 — `l02[7]` (`c18`) и `l16[10]` (`gen048`)**; `l08[18]` — text; layouts 202/38/261/2; правило VIS-09f (формула слота, кегль ≥ N) не меняется. Остальные факты (513/503/44/23) остаются.
- Каскад пинов ревизий (в тестах, §5 T.6): `tests/test_VIS01.py` VIS-22 (`ревизия 10`→`11`), `tests/test_VIS09a.py` VIS-25, `tests/test_VIS09b.py` VIS-73/`_vis11_rebase_line`, `tests/test_VIS11.py` VIS-84/85/87 (ADR 0034 `ревизия 5`→`6`, `hero в корпусе 0`→`2`, ADR 0047 `ревизия 10`→`11`, история/строка VIS-22, `REBASE_REPLACEMENTS` + `('ревизия 10','ревизия 11')`). Все проверки (D1–D8, термины, D6, VIS-1/2/3) сохраняются; ничего не удаляется.

### T.5 — `tests/test_VIS16.py` (новый): инварианты VIS-143, VIS-147, VIS-148, VIS-149, VIS-150

Страж без литерала `slides <число>` (ENV-181), без вложенных запусков `site/build_site.py`/pytest; использует фикстуру `built_site` (данные `env/data/*.json` + `env/manifest.json`) и прямое чтение SVG/манифестов/фикстур; `ROOT`/git — как в других VIS-тестах. Минимум тестов и детекторов:

1. **VIS-143 (кегль, манифесты, отчёт/превью; fast).**
   - По 24 манифестам (`figures/(l\d\d|p\d)/manifest.json`): `static_figures == 203`, `static_svg == 197`, `static_png_heavy == 6`, `lessons_with_figures == 23`.
   - Для каждой записи `figures[]` с `light`/`dark` `.svg`: `min(font-size)` в **обоих** файлах ≥ 13,0 (`_svg_min_font` — те же два regex, что `env/build.py`); 197×2 файлов. Для 6 PNG-записей (`format == 'png'`): `min_font` не определяется; множество ячеек ровно `{l01/Gf7CoFW24qyR (2), l09/TwqqpRb125sI, l12/gen038, p1/6138f219, p3/cell-008}`.
   - Для всех SVG-файлов `figures/<slug>/interact/**/*.svg` (850, включая `__ref`): если есть `font-size` — `min ≥ 13,0`; plotly/PNG — не проверяются (явно зафиксировать в отчёте).
   - По `built_site` (`env/data/*.json`): все числовые значения `figure_min_fonts` ≥ 13,0 (ровно 197), `None` — ровно 6 (в 5 heavy-ячейках); `kegel_static == 0` и `kegel_violations == 0` в отчёте (VIS-6 сохранён); VIS-6 `max ratio ≥ 13` по всем 197 light-SVG.
   - Механизм: в `figures/runner.py` SETUP_TEMPLATE есть `_svg_font_ratio21`, `_svg_min_font21`, `_enforce_min_font21`, порог 13.0 применяется к `min` и к `ratio`; синтетика: `min_font_problems(svg)` на SVG с `font-size: 12.99px` → нарушение, с `13.0`/`13.026` → чисто; мутант: понизить порог в копии шаблона/подменить одну `font-size` в копии реального SVG → детектор красный.
   - Свежесть: `{m['tool_sha256'] for m in 24 манифеста}` == `{_env_hashes(lesson)[2]}` == новый единый sha (константа VIS16_TOOL_SHA, значение — из кода, не руками); `notebook_sha256` == sha256 ноутбуков; `requirements_sha256` == sha256 `tests/requirements-tests.txt`; `_manifest_ok` для всех 24; `_verify_lesson` пуст для всех 24 (без docker — эта часть выполняется в Docker-тестах; в fast допустима проверка `_manifest_ok`+`_env_hashes`, `_verify_lesson` — в отдельном тесте/как в `test_VIS02b::VIS-41`).
   - Отчёт/превью: `reports/viz-figures.json` fingerprint == пересчёту `test_VIZ_figures.fingerprint_of(load_manifests())`; totals == ожидаемым (203/197/6/35/400/25/1244/23); `figures/viz/preview.html` == `build_preview.py::render()`; пары 68/65; `_svg_min_font` у `l02 c18`, `l16 gen048` ≥13,0 и в данных `figure_min_fonts` тех же ячеек ≥13,0.
2. **VIS-147 (hero/layout; данные `built_site`).**
   - Чтение 513, колода 503, l02 22, l16 17 (не изменились); наборы `cells` и `text_chars` слайдов 02/16 и остальных не изменились относительно снимка `d9d7f07` (кроме `layout` двух слайдов).
   - Пересчёт `env.build._deck_layout` по всем слайдам 24 колод из собранных данных даёт ровно `{'title': 202, 'columns': 38, 'text': 261, 'hero': 2}`; список hero = `[('l02', 7, 'c18'), ('l16', 10, 'gen048')]`; у героев `min_font ≥ 13,0`, `min_font·slot_w/900 ≥ 24`, ровно 1 фигурная ячейка/1 изображение, `text_chars ≤ 280`, `aspect > 1,2`.
   - `l02[6] c15`, `l02[20] c100`, `l08[18] IVjyDivJnJeg`, `l16[16] b10d-funnel` — `text`; `l02[14/17/18]` — `text` (2 изображения); `l08[18]` — `text` при `min_font·slot/900 < 24` (фактические aspect/min_font — из данных, не литерал); ни одного другого `hero`.
   - Детекторы: в копии данных `min_font` героя → 12,0 и/или `aspect` → 1,1 ⇒ пересчёт даёт `text`; подмена `layout` на hero у `l02[6]`/`l08[18]` ⇒ проверка красная; удаление `min_font` у героя (None) не делает его не-героем (правило прежнее) — сохранено.
   - Согласованность «не подгонка»: сумма layout = 503 = сумме слайдов колод; все 24 колоды (auto+marked) пересчитаны; `text_chars` не тронуты.
3. **VIS-148 (границы/стражи; fast, git от `d9d7f07` + рабочее дерево).**
   - Дифф VIS-16 (коммиты темы `VIS-16:` + рабочее дерево) ⊆ разрешённых путей §3.1; ничего из §3.2; ноутбуки (24 `.ipynb`) и `source` фигурных ячеек байт-равны `d9d7f07`; `notebook_sha256` == файлам.
   - `figures/runner.py` отличается от `d9d7f07`, остальные 8 `TOOL_FILES` байт-равны `d9d7f07`; `env/**`, `design/**`, `course_viz/**`, `site/**`, `figures/build.py`, `figures/palette.py`, `figures/restyle*.py`, `figures/fix_dark_svg.py`, `figures/viz/build_preview.py`, `figures/<slug>/numbers.md`, `tests/exec_helpers.py` байт-равны `d9d7f07`.
   - Слои ядра не ослаблены: `tests/test_AI_core_untouched.py` байт-равен `d9d7f07`; `core_files_errors`/`_pinned_vis09f_layer_errors` зелёные (как в VIS-09f/09e).
   - Изменения в страж-тестах ограничены узлами из T.6 (проверка «вне разрешённых узлов байт-равно `d9d7f07`», как VIS-142): для каждого файла — множество разрешённых `fn:`/`var:`; остальное (импорты/докстринг/комментарии вне разрешённых узлов) — байт-равно. Проверяемые инварианты VIS-1/2/3, 22/23/24, 25, 51–53, 65–67, 73, 77–83, 89–99, 100–104, 105–108, 120–138, 139–142 не ослаблены.
   - Детекторы: путь вне whitelist (ноутбук/`env/`/`site/`/`design/`/`course_viz/`/`figures/build.py`/прочий тест) — красный; изменённый ноутбук — красный; ослабленная проверка в разрешённом узле (снятое assert-условие из перечня) — красный; `slides <число>` в новом файле — ловится существующим ENV-181 (в `tests/test_VIS16.py` его нет).
4. **VIS-149 (плотные фигуры; машинная часть + фиксируемые артефакты).**
   - В 197 SVG входят и проверяются на `min ≥ 13,0`: `l16-fisher-pairs`, `l16-fisher-cloud` (было 4,004), `l16-fisher-swap`, `l16-fisher-region`, `l16-fisher-region-0051` (5,72), `l06-design-plane` (4,42), `l10-recursion-steps` (3 фигуры: 6,552/7,35/6,65), `l16 b10d-estimate` (8,0), `l17 cell-046` (6,864) и остальные < 8; фигуры не потеряны/не переименованы, `figure_aspects` присутствуют; превью содержит пары light/dark этих ячеек (для входящих в preview-пакет l01/l02/l04/l05/l06/l07/l09 — `b10d-estimate` и Fisher в preview не входят, для них — прямые файлы/сборка).
   - В `reports/coder-VIS-16.md` — раздел «Визуальная проверка плотных фигур»: снимки/скриншоты обеих тем (например, `site_out/vis16-shots/` — ignored) для `l16-fisher-region` + `l16-fisher-pairs` (Fisher), `l16 b10d-estimate` (forest), `l06-design-plane`, `l10-recursion-steps`, `l17 cell-035/046`; вердикт «читаемо / есть налезания» по каждой; при налезании — что именно и почему, без понижения порога и без правки ноутбуков. Ревьюер проверяет снимки/вердикт (модель картинки не видит; «выглядит хорошо» не является машинной проверкой — это человеческая приёмка).
   - Решение при неустранимом налезании (без смены figsize/исходника): порог 13,0 **не понижать**, ноутбук **не менять**; зафиксировать в отчёте и эскалировать форману как отдельную задачу (перерисовка в широкий формат/иная геометрия — вне VIS-16). Машинная часть VIS-149 остаётся зелёной (все ≥13,0).
5. **VIS-150 (каскад allowlist/стражей; fast).**
   - `tests/test_ENV01.py`: `ALLOWED_RX` отличается от `d9d7f07` ровно +4/-0 строки — четыре шаблона VIS-16 в конце, без комментариев; каждый встречается ровно 1 раз; прежние шаблоны не удалены и не переставлены.
   - `tests/test_VIS09e.py::_env01_guard_problems`: от `7edd436` ровно +17/-0, от `8ebcf37` ровно +23/-0; добавленные строки = VIS-135 ∪ VIS-136 ∪ VIS-15 ∪ VIS-16; VIS-16-блок ровно 4 строки; исторические вызовы со снимком PRE_F2 (без VIS-16) дают прежние +13/+19 (параметр/ветка); детекторы: удаление/дубль/лишняя строка/комментарий в блоке VIS-16 — красные.
   - `tests/test_VIS09f.py::VIS-134`: от `8ebcf37` +23/-0; `tests/test_VIS15.py`: от `7edd436` 17, от `8ebcf37` 23, от `aa858c0` +9/-0 (VIS-15 5 + VIS-16 4); списки/счётчики согласованы; `tests/test_VIS135.py`/`test_VIS136.py` не изменены и зелёные (их снимки PRE_F2 — исторические).
   - `tests/README.md` обновлён; `tests/test_VIS16.py` без литерала `slides <число>`; ре-бейзлайн пинов ревизий ADR (VIS-22/25/73/84/85/86/87) с детекторами (мутант «ревизия 10»/«ревизия 5»/«hero в корпусе 0» — красный).

### T.6 — Полный список ре-бейзлайнов (файл → узел → было → стало)

Ниже — **все** тесты, пинящие байты/итоги/слои/превью/hero/layout. Числа-хеши/значения отчёта берутся из вывода кода после перевыгонки (в отчёте кодера — команда/вывод); «новый sha» = `_env_hashes(lesson)[2]` (единый для 24), «новый C100/GEN026» = sha256 файлов после перевыгонки/записи манифеста.

1. **`tests/test_ENV01.py`** — `ALLOWED_RX`: +4 строки VIS-16 в конец (см. §3.1); больше ничего.
2. **`tests/test_VIS01.py`** — `test_inv_4_vis22_adr_is_accepted_with_decisions` (и докстринг): `'ревизия 10'` → `'ревизия 11'` (стр. 692–699); VIS-23а/б, VIS-1/2/3, VIS-24 — без изменений (VIS-23а живой: `_env_hashes`).
3. **`tests/test_VIS09a.py`** — `vis25_adr_problems`: `'ревизия 10'` → `'ревизия 11'` (стр. 259–286; докстринги 260/333); остальное (D6-термины, строка 6 истории) без изменений.
4. **`tests/test_VIS09b.py`**:
   - `test_vis30_hero_conditions_on_built_data`: `heroes == []` → `[('l02', 7), ('l16', 10)]` (стр. 905, докстринг 897–898); `l08[18]` — `text` (ассерты по данным остаются: `font*slot/900 < n`; теперь font ≈ 13,03, но 13,03·913,5/900 ≈ 13,2 < 24); VIS-28/29 и синтетика (`_vis30` с 13/12.6/12.4) — без изменений;
   - `_vis73_static_problems` (стр. 1564): `'ревизия 10'`/`'VIS-22 «ревизия 10» не найден'` → `'ревизия 11'`/`'VIS-22 «ревизия 11» не найден'`;
   - `_vis11_rebase_line` (стр. 1595–1602): в цепочку добавить `('ревизия 10', 'ревизия 11')` (после `('ревизия 9','ревизия 10')`, до `D1–D7`); докстринг.
5. **`tests/test_VIS11.py`**:
   - `REBASE_REPLACEMENTS` (93–98): добавить `('ревизия 10', 'ревизия 11')`;
   - `vis84_problems` (190–251) + докстринг теста (499–501) + детекторы (567–570, 586–588): шапка ADR 0034 `'ревизия 5'` → `'ревизия 6'`; фраза `'hero в корпусе 0'` → `'hero в корпусе 2'` (в D3.1 — новые факты; старые 503/22/17/44/23 и `l08[18]` text сохраняются); мутанты — строки `ревизия 6`/`hero в корпусе 2`;
   - `vis85_problems` (256–289) + докстринги + детекторы (608–636): `'ревизия 10'` → `'ревизия 11'` в шапке и в строке VIS-22 «Инвариантов»; добавить проверку строки 11 истории (2026-12-20, D3, VIS-16); строки 9/10 и термины сохранить; мутанты — возврат к 10/9;
   - `vis87_problems` (419–476) + детекторы (746–776, 793): запрет 8/9/10 и требование 11 в `tests/test_VIS01.py`/`test_VIS09a.py`; кортеж `('ревизия 11', 'VIS-22 «ревизия 11» не найден')` в `test_VIS09b.py`; условия VIS-25/73 и VIS-1/2/3 сохранить; `_vis01_line_change_problems` работает через `REBASE_REPLACEMENTS` (число строк test_VIS01 не меняется — только замены строк).
6. **`tests/test_VIS08a.py`**:
   - `TOOL_SHA` (стр. 52) → новый sha;
   - `test_inv_vis95_manifests_fresh_and_tool_sha` (673–717): в проверке `for rel in TOOL_FILES: (ROOT/rel).read_bytes() == _show(PRE, rel)` — `figures/runner.py` исключить (он изменён VIS-16; проверить, что содержит min-порог), остальные 8 — байт-равны PRE; `interact.json` — равен PRE; `{tool_sha} == {TOOL_SHA}` и == `_env_hashes`; `interact`-наборы пакета ok/20 — без изменений; докстринг;
   - `test_inv_vis96_report_baselines_preview` (731–765): `report['totals']` — без изменений (203/197/6/35/400/25/1244); `report['violations'] == {...}` (743–749) → **фактическим** значениям из нового отчёта (kegel 0/0, foreign_color 40/42, missing_paragraph 0; `aspect_non_d3`/`duplicate_static_interact` — из отчёта; если дубли изменились — из отчёта); строку 750–751 (`fixtures == _show(PRE, …)`) заменить на инвариант актуальных баз: схемы баз, храповик `viz.ratchet_problems(report['violations'], baseline['violations']) == []`, пилотная база == отчёту по l06/l07/l09 (как VIS-06 VIS-18); превью == `mod.render()` (764) и 68/65 (VIS-51) — без изменений; детектор (768–781) не меняется.
7. **`tests/test_VIS09c.py`**:
   - `TOOL_SHA`, `C100_LIGHT`, `C100_DARK`, `GEN026_LIGHT`, `GEN026_DARK` (80–84) → новые значения (из манифеста/файлов);
   - `test_inv_vis79_figures_rebuilt_bytes_unchanged` — только докстринг (строка «25a05e1e…1cfa» → новый); тело/детектор не меняются; `_figure_identity_problems` не меняется;
   - `test_inv_vis82_hero_requires_svg_font_at_least_n` (1111–1164): `all_heroes == []` (1132) → `[('l02', 7), ('l16', 10)]`; в цикле по `('c15', 'c18', 'c100')` (1147–1155) — **кортеж сохранить дословно** (его проверяет `test_VIS13::vis82_cell_problems`), но: `c15` и `c100` — `text` и `min(fonts)*slot/900 < N`; `c18` — `hero` и `min(fonts)*slot/900 ≥ N`; `l08[18]` — `text`, `min(fonts)*slot/900 < N` (фактические aspect/кегль — из данных; при сдвиге aspect обновить фактические числа, не литерал «1.778/913.5» без проверки); `('l02',7)`/`('l16',10)` — в списке hero; докстринг;
   - `test_inv_82_detector_hero_low_svg_font_caught` — без изменения (мутанты `c15→hero`, `l08[18]→hero`, 2 изображения → hero остаются красными).
8. **`tests/test_VIS09e.py`**:
   - `_VIS09C_ALLOWED_FNS` (1722–1732): + `'var:C100_LIGHT'`, `'var:C100_DARK'`, `'var:GEN026_LIGHT'`, `'var:GEN026_DARK'`, `'var:TOOL_SHA'` (VIS-79/82 перевыгонка);
   - `_env01_guard_problems` (1834–1904): добавить `vis16_rx` (4 шаблона) и `vis16_extras` (4 строки) и параметр `with_vis16=False`; при `True`: ветка 7edd436 — `expected_lines = VIS135_EXTRAS + VIS136_EXTRAS + vis15_extras + vis16_extras`, `expected_diff = (17, 0)`; ветка 8ebcf37 — `… + vis16_extras`, `(23, 0)`; проверять каждый `vis16_rx` ровно 1 раз; при `False` (исторические снимки PRE_F2 в test_VIS09e/135/136) — прежние 13/19;
   - `test_inv_127_guards_not_weakened` (1907–1940): `cur_env01` (PRE_F2) проверять с `with_vis16=False` (как было); `live_env01 == cur_env01` (1937–1938) заменить на: `live_env01` отличается от `cur_env01` ровно +4/-0 строками VIS-16 (exact lines/позиция в конце `ALLOWED_RX`), и `_env01_guard_problems(live_env01, base_env01, with_vis16=True) == []`;
   - `test_inv_vis125_structure_data_and_detectors` (1062–1103): `assert all(s['layout'] != 'hero' …)` (1082–1083) заменить на: 2-изображенческие `l02[14/17/18]` — `text` (остаётся), а `hero` у пилотов ровно `l02[7]` и `l16[10]` (остальные слайды — не hero); `vis82`-вызов остаётся;
   - `test_inv_vis126_text_chars_recompute_links_hero` (1274–1310): `assert heroes == []` (1310) → `== [('l02', 7), ('l16', 10)]`; докстринг (1274–1275); остальное (`text_chars`, crossings, layout 02/16) — без изменений.
9. **`tests/test_VIS09f.py`**:
   - `VIS09C_ALLOWED_FNS` (185–194): + те же 5 `var:` (как в test_VIS09e); `PROTECTED_VIS09C_VARS` (226): оставить только `('REPORT_TOTALS',)` (C100/GEN026/TOOL_SHA меняются вместе с перевыгонкой; их актуальность проверяют test_VIS09c/test_VIS16); `PROTECTED_VIS09C_FNS` (216–225): убрать `test_inv_vis79_figures_rebuilt_bytes_unchanged` (меняется докстринг) и заменить token-проверкой ключевых условий VIS-79 (`_figure_identity_problems`, `tool_sha256`, `REPORT_TOTALS`, `light_sha256`/`dark_sha256`), `_figure_identity_problems` и детектор VIS-79 оставить защищёнными;
   - `_guard_problems` (1836–1912): вызов `mod_e._env01_guard_problems(env01_src, base_env01_src)` → с `with_vis16=True`; `_VIS09C_ALLOWED_FNS`/`_VIS09B_ALLOWED_FNS`/`_VIS09D_*`/`VIS13_*` сверки — по обновлённым значениям (VIS09B без изменений; VIS09C +5 var);
   - `test_inv_vis133_hero_formula_and_corpus` (1013–1123): `heroes == []` → `[('l02', 7), ('l16', 10)]`; `layouts == {'title': 202, 'columns': 38, 'text': 263}` → `{'title': 202, 'columns': 38, 'text': 261, 'hero': 2}`; `old_heroes == [('l08', 18)]` → `[('l02', 6), ('l02', 7), ('l02', 20), ('l08', 18), ('l16', 10), ('l16', 16)]`; `moved == [('l08', 18)]` → `[('l02', 6), ('l02', 20), ('l08', 18), ('l16', 16)]`; блок `l08[18]` (1044–1051): `font18` теперь ≥ 13,0; заменить «по старому слоту 1728 прошло бы» на фактическую проверку `font18*1728/900 >= 24` и `font18*slot18/900 < 24`; aspect/slot — по данным (при сдвиге — фактические значения); блок `l02` (1053–1064): `l02[14/17/18]` и `l02[20]` — `text` (сохранить), `l02[7]` — `hero`; синтетика/детекторы — без изменений; докстринг;
   - `test_inv_vis133_browser_l08_text_and_slot_width` (1139–1165): `abs(font - 12.854947) < 0.001` (1150) → фактическое новое значение (≥ 13,0; из данных/сборки) или `font >= 13.0`; остальные проверки (`font*w/900 < n`, `layout == 'text'`) остаются; докстринг;
   - `_vis146_manifest_problems` (1620–1633): `diff_keys != ['cache_key', 'notebook_sha256']` → `['cache_key', 'notebook_sha256', 'tool_sha256']`; `tool_sha256 != '25a05e…'` → новому; `notebook_sha256 == VIS09F_NB_SHA` (для 02/16) — остаётся; docker/requirements — те же;
   - `_fig_tree_problems` (1636–1659): убрать байтовое равенство PRE_F2 для SVG/interact l02/l16; проверять: имена файлов l02/l16 (без `run-outputs.json`) не изменились, нет новых/пропавших/сирот, каждый файл = sha в манифесте (все 24 манифеста свежие); детекторы: подмена/лишний файл по-прежнему красные (через manifest/sha и перечень файлов);
   - `test_inv_vis146_rebuild_only_manifests` (1662–1717): переписать под VIS-16: 24 манифеста свежие (`_env_hashes`, `_manifest_ok`, `_verify_lesson` пуст), tool_sha новый, notebook_sha = VIS09F_NB_SHA для 02/16, cache_key сходится; файлы l02/l16 соответствуют манифестам; `reports/viz-figures.json` fingerprint == пересчёту, totals 203/35/23/1244, l02/l16 static_figures 18/11; `figures/viz/preview.html` == генератору; 22 «чужих» манифеста тоже перевыгнаны (tool_sha новый, sha фигур = файлам) — не байт-равны PRE_F2; детекторы STALE/подмены sha/файла/лишнего файла — сохранить; докстринг;
   - `test_inv_vis134_boundary_task_diff_and_frozen_corpus` (1931–2050): историческую часть (окно `VIS-09f:` коммитов, `REQUIRED_PATHS`, `F2_FORBIDDEN_RX`, ноутбуки 22==PRE_F2, 02/16==VIS09F_NB_SHA, 513/503, 22/17, 44/23, 118/72) сохранить; блок `changed` vs PRE_F2 (1965–1977): добавить whitelist VIS-16 (изменения в `figures/**`, `reports/viz-figures.json`, `tests/test_ENV01.py`, `tests/test_VIS01.py`, `tests/test_VIS09a.py`, `tests/test_VIS09b.py`, `tests/test_VIS09c.py`, `tests/test_VIS09e.py`, `tests/test_VIS09f.py`, `tests/test_VIS11.py`, `tests/test_VIS15.py`, `tests/test_VIS07.py`, `tests/test_VIS08a.py`, `tests/test_VIS16.py`, `tests/test_ENV58.py`, `tests/test_ENV29c.py`, `tests/test_VIS13.py` (если), фикстуры `tests/fixtures/viz-figures-*.json`, `tests/README.md`, `docs/decisions/0047...`, `docs/decisions/0034...`, `specs/VIS-16.md`, `reports/*VIS-16*`) — остальные заморозки (notebooks, design, course_viz, site, env/js, env/build, env/README, tests/exec_helpers) не ослаблять; манифесты l02/l16 (1993–2000): `diff_keys` → `['cache_key', 'notebook_sha256', 'tool_sha256']`, tool_sha → новый; «прочие 22 манифеста байт-равны PRE_F2» (2001–2007) → свежесть/`tool_sha`/sha фигур = файлам; `report/preview` байт-равны PRE_F2 (2009–2012) → fingerprint/генератор; `c100` байт-равен PRE_F2 (2013–2017) → sha == `test_ENV58.C100_SHA256`/манифест; `TOOL_FILES` байт-равны PRE_F2 (2018–2023) → только `runner.py` изменён, остальные 8 равны; `cur_env01 == pre_env01` (2041) → +4/-0 строки VIS-16; `_line_diff_counts(base_env01, cur_env01) == (19, 0)` (2050) → `(23, 0)`; докстринг;
   - `test_inv_vis134_guards_not_weakened_and_detectors` (2164–2255): обновить `PROTECTED_VIS09C_VARS`/`PROTECTED_VIS09C_FNS` (см. выше), проверки `vis09e._VIS09C_ALLOWED_FNS == VIS09C_ALLOWED_FNS`, token-проверки VIS-79/80/97/99 сохранить; `_guard_problems` — с `with_vis16=True`; докстринг.
10. **`tests/test_VIS15.py`**:
    - добавить `VIS16_ENV01_RX`/`VIS16_ENV01_EXTRAS` (4 шаблона/4 строки);
    - `_env01_allowlist_problems` (555–571): ожидаемые добавленные строки = `VIS15_ENV01_RX + VIS16_ENV01_RX` (после `pre_rx`); `_line_diff_counts(pre_src, cur_src) == (VIS15_ENV01_EXTRAS + VIS16_ENV01_EXTRAS, [])` (9 строк); проверка `count == 1` для обоих блоков;
    - `test_inv_vis142_env01_allowlist` (574–594): счётчики от `7edd436` `13` → `17`, от `8ebcf37` `19` → `23`; детекторы: удаление/дубль/лишняя строка VIS-16 — красные; докстринг.
11. **`tests/test_ENV58.py`** — `C100_SHA256` (85–86) → новые sha файлов `figures/l02/c100-{light,dark}.svg` (после перевыгонки; взять из манифеста/файлов); `OLD_CELLS`, 13/16, `ILLUSTRATION_FILES` — без изменений; докстринг/комментарий «T.6 VIS-08a» дополнить «VIS-16».
12. **`tests/test_ENV29c.py`** — `GEN026_SHA` (47–50) → новые sha `figures/l16/gen026-{light,dark}.svg`; остальное без изменений.
13. **`tests/test_VIS07.py`** — `VIOLATION_LIMITS` (745–755) → фактические значения нового отчёта для l06/l07/l09 (все ключи; если не изменились — оставить); `test_inv_vis67_report_baselines_preview_consistent` (786–805): строку 791 `_show(BASE, 'tests/fixtures/viz-figures-baseline.json') == VIZ_BASELINE_PATH.read_bytes()` заменить на проверку разбора базы (schema, violations) и храповика `ratchet_problems(report['violations'], baseline['violations']) == []` (и `after in {'VIS-02b','VIS-16'}`); `pilot_baseline == отчёт` (через `vis67_report_problems`) и превью-проверки сохранить; `svg_pairs == 19` без изменений; докстринг; детекторы (808+) не меняются.
14. **`tests/fixtures/viz-figures-pilot-baseline.json`** — `lessons` (все 11 ключей l06/l07/l09) → фактические значения нового отчёта; `foreign_color_exceptions` — не менять; `after` → `"VIS-16"` (при правке).
15. **`tests/fixtures/viz-figures-baseline.json`** — обновить `violations` только если новый отчёт > базы (иначе байты не менять); `after` → `"VIS-16"` (при правке).
16. **`tests/README.md`** — новая строка `tests/test_VIS16.py` (VIS-143/147–150); актуализировать описания: VIS-09f (hero 2, layouts 202/38/261/2, VIS-133/134/146), VIS-09b/c/e (hero/факты), VIS-11/01/09a (ревизии 11/6), VIS-07/08a (базы/TOOL_SHA), ENV-58/ENV-29c (sha), VIS-15 (счётчики 17/23/9); история правок VIS-16 с полным перечнем ре-бейзлайнов и «ожидания не ослаблены, детекторы в tests/test_VIS16.py; ноутбуки/env/design/course_viz/site не тронуты».
17. **Без правок (ожидается)**: `tests/test_VIS06.py` (код; база — см. п. 14), `tests/test_VIZ_figures.py` (отчёт/храповик — через фикстуры), `tests/test_VIS13.py` (динамически читает `env58.C100_SHA256`/`vis.C100_*`; totals 203/35/23/1244, OLD_CELLS 13/16 не меняются; VIS-82-кортеж сохраняется), `tests/test_VIS135.py`/`test_VIS136.py` (исторические снимки PRE_F2; их вызовы `_env01_guard_problems` — без `with_vis16`, ожидания 13/19 прежние), `tests/test_AI_core_untouched.py`, `tests/test_VIS14.py`, `tests/test_ENV13/31/46.py`, `tests/test_VIS02b.py` (VIS-6/38/41: D4/verify — проверить после перевыгонки), `tests/test_VIS03.py`, `tests/test_ENV09.py`, `tests/test_ENV21/47/28/40.py` (живые проверки; форматы кадров/лимиты — по факту).

### T.7 — `tests/README.md`, отчёты ролей, циклы

- `tests/README.md` — по T.6 п. 16.
- `reports/coder-VIS-16.md` — что сделано (правка механизма, перевыгонка 24 с логами/временем, отчёт/превью, ADR, ре-бейзлайны), точные новые значения (tool_sha, C100/GEN026 sha, violations, hero/layout факты, фактические aspect/min_font c18/gen048/c15/l08[18]/b10d-funnel), раздел «Визуальная проверка плотных фигур» с путями снимков и вердиктом, список изменённых путей; никаких чисел «руками» — с командами/выводом.
- `reports/tester-VIS-16.md` — код тестов и логи по каждому инварианту VIS-143/147/148/149/150 + детекторы; целевые Docker-прогоны (см. «Критерии приёмки»).
- `reports/reviewer-VIS-16.md` — PASS/FAIL по критериям и инвариантам, проверка «не ослаблено» (изменения в страж-тестах — только названные узлы), снимки/вердикт VIS-149, отсутствие сверх-спековых правок.
- `reports/cycles/VIS-16-*.json` — инструмент `course_cycle`.

---

## 6. Критерии приёмки

1. `tests/test_VIS16.py` зелёный в Docker (`course-tests:latest`), каждый инвариант VIS-143/147/148/149/150 подтверждён тестом с детектором; в отчёте тестера — код тестов и логи.
2. Целевой Docker-блок зелёный (после перевыгонки и коммита кодера):
   `tests/test_VIS16.py tests/test_ENV01.py tests/test_VIS01.py tests/test_VIS09a.py tests/test_VIS09b.py tests/test_VIS09c.py tests/test_VIS09e.py tests/test_VIS09f.py tests/test_VIS11.py tests/test_VIS15.py tests/test_VIS07.py tests/test_VIS08a.py tests/test_ENV58.py tests/test_ENV29c.py tests/test_VIS13.py tests/test_VIS135.py tests/test_VIS136.py tests/test_VIZ_figures.py tests/test_VIS02b.py` (по мере времени — блоками; полный быстрый набор — после закрытия, в фоне, форман).
3. Сборка сайта: `python site/build_site.py` rc=0 (через тесты/`built_site`; фикстуры `built_site`-тестов проходят); `site/` не изменён.
4. 24 манифеста свежие (`_env_hashes`, `_manifest_ok`, `_verify_lesson` пуст), `reports/viz-figures.json` fingerprint == пересчёту, `figures/viz/preview.html` == генератору; 197 static SVG (light+dark) и SVG-кадры interact имеют `min(font-size) ≥ 13,0`; VIS-6 (max ratio ≥13) зелёный.
5. Hero/layout по факту: чтение 513, колода 503, 02 22, 16 17; layouts 202/38/261/2; герои `l02[7] c18` и `l16[10] gen048` (или фактический пересчёт, если aspect сдвинулся — с объяснением в отчёте); `text_chars`/ячейки не изменились.
6. Ноутбуки (24) и `source` фигурных ячеек не изменены; `env/**`, `design/**`, `course_viz/**`, `site/**`, `figures/build.py`, `figures/rc/matplotlibrc`, `figures/style/dark.mplstyle`, `figures/palette.py`, `restyle*.py`, `figures/timeouts.json`, `figures/heavy.json`, `figures/interact.json` и пр. — байт-равны `d9d7f07`; изменённый `figures/runner.py` — единственный из `TOOL_FILES`.
7. `tests/test_VIS135.py`/`test_VIS136.py` не изменены и зелёные; `tests/test_VIS13.py` зелёный; allowlist-счётчики 17/23/9 согласованы (`tests/test_ENV01.py` +4 строки).
8. ADR 0047 ревизия 11, ADR 0034 ревизия 6; каскад пинов (VIS-22/25/73/84/85/86/87) обновлён без ослабления; `tests/README.md` обновлён; отчёты ролей/циклы есть.
9. `IMPROVEMENT-BACKLOG.md`/`docs/PROGRESS.md` — обновляет форман после PASS; коммит(ы) `VIS-16: …` — кодер/тестер по регламенту.

---

## 7. Инварианты

- **VIS-143** (контентный; fast + Docker): `min(font-size) ≥ 13,0` у всех 197 статичных SVG (light и dark; 24 занятия) и у всех 850 SVG interact-кадров/эталонов (где есть текст; plotly/PNG не измеряются); в данных сборки все числовые `figure_min_fonts` ≥ 13,0 (197) и ровно 6 `None` в 5 тяжёлых ячейках; VIS-6 (`max×900/viewBox ≥ 13`) сохранён; механизм — `_enforce_min_font21` в `figures/runner.py` (min raw ≥13 и max ratio ≥13, 13,0); `tool_sha256` 24 манифестов == `_env_hashes` == новый единый sha; `notebook_sha256`/`requirements_sha256` прежние; отчёт/превью согласованы (fingerprint, totals 203/197/6/35/400/25/1244/23, 68/65); детекторы (SVG 12,99 → нарушение; подмена min/порога/манифеста → красный).
- **VIS-147** (контентный + детекторы): hero/layout пересчитаны из данных сборки по правилу `env/build.py::_deck_layout`: reading 513, deck 503, 02 22, 16 17; layouts `{title:202, columns:38, text:261, hero:2}`; герои ровно `l02[7] c18` и `l16[10] gen048`; `l02[6] c15`, `l02[20] c100`, `l08[18] IVjyDivJnJeg`, `l16[16] b10d-funnel`, `l02[14/17/18]` — `text`; ячейки/`text_chars`/заголовки не изменились; детекторы (снизить кегль героя <12,5 / сузить аспект → text; подменить layout → красный).
- **VIS-148** (структурный + детекторы): дифф VIS-16 ⊆ разрешённых путей; ноутбуки/`source`/`env`/`design`/`course_viz`/`site`/`figures/build.py`/`palette.py`/`restyle*`/`rc`/`style`/`heavy.json`/`interact.json`/`timeouts.json`/`exec_helpers.py`/`build_preview.py`/`numbers.md`/`test_AI_core_untouched.py` байт-равны `d9d7f07`; изменённые страж-тесты — только в названных узлах T.6; инварианты VIS-1/2/3, 22/23/24, 25, 51–53, 65–67, 73, 77–83, 89–99, 100–104, 105–108, 120–138, 139–142 не ослаблены; ENV-181 (нет литерала `slides <число>` в новых/изменённых тестах); детекторы (запрещённый путь/ноутбук/ослабленный guard → красный).
- **VIS-149** (контентный + человеческая приёмка): плотные фигуры (`l16-fisher-*`, `b10d-estimate`, `l06-design-plane`, `l10-recursion-steps`, `l17 cell-035/046`, все <8 до VIS-16) достигли `min ≥ 13,0`, не потеряны/не переименованы, figsize/исходники не менялись; `site_out/vis16-shots/` + раздел «Визуальная проверка» в `reports/coder-VIS-16.md` с вердиктом по обеим темам; ревьюер подтверждает просмотр; при налезании — описано, порог не понижен, ноутбуки не тронуты, эскалация отдельной задачей; честно: «читаемость» машинно не проверяется.
- **VIS-150** (структурный + детекторы): `tests/test_ENV01.py` — ровно +4 строки `ALLOWED_RX` (specs/VIS-16.md, tests/test_VIS16.py, reports/(coder|tester|reviewer)-VIS-16.md, reports/cycles/VIS-16-.*.json; без комментариев); счётчики: от `7edd436` +17/-0, от `8ebcf37` +23/-0, от `aa858c0` +9/-0 (VIS-15 5 + VIS-16 4); VIS-16-блок ровно 4 строки; `_env01_guard_problems`/VIS-134/VIS-15 согласованы; `test_VIS135`/`test_VIS136` не изменены и зелёные; пины ревизий ADR (VIS-22/25/73/84/85/86/87: 11/6) обновлены без ослабления; `tests/README.md` обновлён; детекторы (удаление/дубль/лишняя строка/комментарий/возврат ревизии 10/5/hero 0 → красный).
- **Нумерация:** VIS-143 зарезервирован VIS-16 (`specs/VIS-09f.md:761`); VIS-144…146 заняты f2 → новые VIS-147, VIS-148, VIS-149, VIS-150. Не путать с существующим инвариантом **VIS-16** в `tests/test_VIZ_figures.py` (храповик нарушений VIS-05) — это не эта задача.

---

## 8. Математическая корректность

- Задача не меняет статистику/формулы/данные/числа курса: ни один ноутбук и ни один вывод не меняется; меняется только типографика фигур (кегль текста) и производные факты (байты, sha, aspect/min_font, hero/layout).
- Метрика: `min_font = min(font-size)` в SVG (единицы viewBox); правило VIS-6 — `max(font-size) × 900 / viewBox_width ≥ 13`; VIS-16 добавляет `min(font-size) ≥ 13,0` и сохраняет VIS-6; нормализация min на viewBox и формула hero (`min_font·slot_w/900`) не меняются (env/build.py вне задачи). Числа «в px при 900» в документах — историческое название метрики; в спеке и отчётах честно указывать, что `figure_min_fonts` — min `font-size` из SVG (не нормированный).
- Hero: `slot_w = min(1728, 0,65·790,4·aspect)`, `font_ok = min_font·slot_w/900 ≥ 24`; `min_font` после VIS-16 ≈ max(old, 13,03) (проверять фактические значения; не считать «13,0» ровной дробью без измерения). Порог aspect для hero при min_font 13,0: `slot_w ≥ 1661,54` ⇒ `aspect ≥ 3,234` (при min 13,026 — `aspect ≥ 3,228`). Итоги: 2 героя (l02[7], l16[10]) — подтверждается пересчётом `_deck_layout`.
- Числа в отчёте/ADR — только из кода/данных (команда + вывод); набранные руками хеши/счётчики — дефект. `figure_min_fonts`/`figure_aspects` в данных — только из сборки.

---

## 9. План

1. Кодер (flash): Т.1 — правка `figures/runner.py` (min+max порог 13,0; константа; комментарии), без иных `TOOL_FILES`; проверить на одном занятии (например, l06 или l16) мини-прогоном? — перевыгонка всё равно полная; можно начать с 06/16 как пилотов (проверить `min_font ≥ 13,0`, D4/verify, hero-пересчёт), затем остальные 22 блоками; зафиксировать `tool_sha256` (единый новый), C100/GEN026 sha, итоги отчёта.
2. Кодер: Т.2 перевыгонка 24 (Docker, логи в `%LOCALAPPDATA%\Temp\`), Т.3 отчёт (`tests/test_VIZ_figures.py -m slow -q`) и превью (`build_preview.py`), Т.4 ADR 0047/0034, Т.6 ре-бейзлайны, Т.7 `tests/test_VIS16.py` и `tests/README.md`; коммит `VIS-16: …` (после перевыгонки; манифесты переклеиваются один раз).
3. Тестер (flash): пишет/дополняет `tests/test_VIS16.py`, прогоняет целевой Docker-блок (см. критерии), проверяет каждый инвариант VIS-143/147/148/149/150 + детекторы, фиксирует коды/логи в `reports/tester-VIS-16.md`; `--verify`/`_verify_lesson`; сборка сайта (в тестах, `built_site`).
4. Ревьюер (pro): PASS/FAIL по критериям и инвариантам, проверяет отсутствие ослаблений (только названные узлы; VIS-1/2/3… не ослаблены), снимки VIS-149, отсутствие сверх-спековых путей; отчёт `reports/reviewer-VIS-16.md`.
5. После PASS — форман: полный быстрый набор в фоне (Docker, `-m "not slow"`, лог в `%LOCALAPPDATA%\Temp\`), обновление `docs/PROGRESS.md` и статуса VIS-16 в бэклоге.
6. Перед прогонами — проверка утечек `python -m http.server 8010` (`Get-CimInstance Win32_Process`; 8765 не трогать); Docker-тесты точечно; `git worktree/prune/gc/stash/checkout/reset` и установка пакетов запрещены.

---

## 10. Риски и как их снять

- **Время перевыгонки.** ≈60+ мин (VIS-02b — 3–4 ч); 24 занятия блоками, логи в `%LOCALAPPDATA%\Temp\`; при падении — повтор занятия (идемпотентно), при таймауте — процедура ENV-18 без правки `timeouts.json` (иначе `tool_sha256` снова изменится); `run-outputs.json` в git не входит.
- **Каскад ре-бейзлайнов** (десятки узлов, §5 T.6): именно поэтому список полный и с детекторами. Риск пропустить: после перевыгонки прогнать целевой Docker-блок (включая VIS-09f/09e/09c/09b/11/01/09a/15/07/08a/ENV58/ENV29c/VIS13/VIS135/136/VIZ_figures/VIS02b) и добить красные только по фактам (никаких удалений проверок). Внешний вид ре-бейзлайнов — только названные узлы (VIS-148).
- **Aspect сдвигается (tight-bbox).** Может измениться `figure_aspects`/подписи превью/`aspect_non_d3`/layout. Фактические значения — из сборки/отчёта; если hero-набор/итоги отличаются от §4.3 — зафиксировать и ре-бейзлайнить по факту; это не «подгонка», а пересчёт. Возможен рост `aspect_non_d3`/`duplicate_static_interact` → фикстуры баз обновляются по T.3/T.6 п. 14–15; если новый отчёт не влезает в старую базу — обновить базу фактическими значениями (VIS-16 — законное изменение корпуса), не ослабляя храповик (он остаётся «отчёт ≤ базы»).
- **Форматы interact-кадров.** При росте SVG-вызова >1,5 МБ `runner.py` переводит вызов в PNG — меняются totals/форматы (199/400/25/1244, VIS-79/105/96/143). Ожидается, что не случится (см. §5 T.3; ближайшие — l12 gen015 1,053 МБ, l16 gen046 1,033 МБ, l01 c46 1,483 МБ с min 14,56 и без масштабирования; текстовые теги — малая доля байт). Если случится — зафиксировать в отчёте, обновить totals/тесты по факту, не «зажимать» лимиты.
- **D4 (SVG ≤ 3×PNG base64).** Текущий запас: l06 0,84, p1 0,896 (p1 не масштабируется: min 18,33), остальные ≤0,65; рост SVG от кегля мал (текст — доли процента байт). `_verify_lesson`/VIS-41 проверят; при превышении — не ослаблять порог, разбирать причину (возможно, вынести в отдельную задачу), а не править `build.py`.
- **Плотные фигуры (Fisher 0,99; forest 0,82; design_plane; l10-recursion-steps).** При min 13,0 текст в маленькой фигуре крупный: возможны налезания/обрезка (bbox_inches='tight' расширяет viewBox — aspect может вырасти; у Fisher title/оси могут стать вплотную). Цель — `min_font ≥ 13,0` для всех (не понижать порог); визуальная проверка обеих тем обязательна (VIS-149, снимки в отчёте). Если налезание неустранимо без переделки геометрии/исходника — описать честно и эскалировать как отдельную задачу (перерисовка в широкий формат); в этой задаче ноутбуки/figsize не менять.
- **VIS-06/VIS-38/VIS-50/VIS-65/Ф.41 и пр.** проверки `TOOL_FILES`/свежести живут на `_env_hashes` — после перевыгонки зелёные; `matplotlibrc` не трогать (VIS-38 ждёт ровно две строки).
- **ENV-181 (`slides <число>`).** `tests/test_VIS16.py` и правки докстрингов не должны содержать литерал вида `slides 513`/`slides 2`; писать «слайдов 513», «deck_slides — 503».
- **Q11/Q16/полный набор.** Тесты, читающие HEAD через `git show`, прогонять после коммита кодера; полный быстрый набор — после закрытия (в фоне).
- **npipe/Docker.** `--verify` через docker inspect из Python-subproc может падать на Windows (как в VIS-09f) — эквивалент `_manifest_ok`/`_verify_lesson`/`_env_hashes` в Python; Docker-тесты точечно.

## 11. Что НЕ делается

- Не меняются ноутбуки (ни `source`, ни `outputs`; 24 `.ipynb` байт-равны `d9d7f07`), `env/**`, `design/**` (N=24, canvas, токены), `course_viz/**`, `site/**`, `figures/build.py`, `figures/palette.py`, `figures/restyle*.py`, `figures/fix_dark_svg.py`, `figures/rc/matplotlibrc`, `figures/style/*`, `figures/heavy.json`, `figures/interact.json`, `figures/timeouts.json`, `tests/exec_helpers.py`, `figures/viz/build_preview.py`, `numbers.md`, `README.md` курса, ADR 0036, `docs/PROGRESS.md`/`IMPROVEMENT-BACKLOG.md` (только форман), `research/`, `docs/design/voice-defense*`.
- Не меняются `design/tokens.json` (`slide.font.min` = 24 и N=24 — дизайн-токены, не кегль фигур), формула hero и `env/build.py`, `TALL_ASPECT` (1,65) и CSS/JS.
- Не ослабляются и не удаляются инварианты VIS-1/2/3, 22–25, 51–53, 65–67, 73, 77–83, 89–99, 100–104, 105–108, 120–138, 139–142, 143; в стражах меняются только перечисленные в T.6 узлы/значения (детекторы сохраняются).
- Не расширяется `allowed` у `test_VIS135/136` (их снимки PRE_F2 исторические; они не меняются), не чинится `research/`, не трогаются файлы заказчика.
- Не понижается порог 13,0 и не подгоняются тесты под неверное поведение; при невыполнимости (налезание плотных фигур) — описание/эскалация, а не «исключение».
- Не запускаются вручную `site/build_site.py` (сборка — в тестах), не перевыгоняются фигуры архитектором, не коммитится форман в этой роли.

## 12. Документация

- `specs/VIS-16.md` (этот файл); `reports/coder-VIS-16.md`, `reports/tester-VIS-16.md`, `reports/reviewer-VIS-16.md`, `reports/cycles/VIS-16-*.json`.
- `docs/decisions/0047-visual-language.md` (ревизия 11), `docs/decisions/0034-lecture-environment.md` (ревизия 6).
- `tests/README.md` — описание `test_VIS16.py`, актуализация затронутых описаний, история правок VIS-16.
- `IMPROVEMENT-BACKLOG.md` (статус VIS-16) и `docs/PROGRESS.md` — форман после PASS.
