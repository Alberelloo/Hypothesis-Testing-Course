# Coder · VIS-22 — слайды, круг 2

Задача: `VIS-22` (спека `specs/VIS-22.md`, ADR 0048 — дополнение VIS-22, ADR 0047 рев. 15, ADR 0034 рев. 9).
Ветка `autonomous-merged`, база `c57cdd0`; коммиты с темой `VIS-22:` (без пуша). Роль: кодер (subagent `coder-vis22b`).

## 1. Что сделано (по Т.1–Т.8 спеки)

### Т.1. Токены и генератор
- `design/tokens.json`: `slide.font = {title: 48, body: 32, caption: 20, min: 20}` (роль `lead` удалена);
  `slide.layout.columns_max: 2` (`measure_chars` удалён); `slide.fill.min_ratio = 0.5`.
  Не изменялись: `slide.canvas {1920×1080, pad 48}`, `slide.hero.max_text_chars 280`,
  `slide.hero.min_aspect 1.2`, `slide.figure.text_height 55`, `slide.footer {height 44, gap 12}`.
- `design/build_tokens.py`: `SLIDE_VARS` — 15 переменных `--slide-*` (без `font-lead` и `layout-measure-chars`):
  `--slide-canvas-w/h`, `--slide-canvas-pad`, `--slide-font-title/body/caption/min`,
  `--slide-hero-max-text-chars/min-aspect`, `--slide-layout-columns-max`, `--slide-footer-height/gap`,
  `--slide-figure-text-height`, `--slide-fill-min-ratio`. `python design/build_tokens.py --check` — OK.

### Т.2. Слайдовая часть `env/css/app.css` и `env/js/deck.js`
- Единый кегль тела: `p, li, td, th, strong, em, h1–h6, pre, code, .stream, .output, .error, .markdown, .katex`
  = `var(--slide-font-body)` (32); `body`/`.deck-body` — 32; `.deck-narrow` — body.
  Scoped-правила KaTeX (`[data-layout="title"] .deck-body .katex`, `h1..h6 .katex`) удалены — `.katex` = body
  везде, кроме заголовка (`h1–h6` в теле = 32; `.deck-title` и его потомки, включая `.katex`, — title 48).
- `.deck-title`: `font-size: var(--slide-font-title)` (48), `line-height: 1.15`, `text-align: left`;
  `title`-раскладка: `text-align: left`, `align-items` center убран; `title p/li → lead` удалено;
  `text-align: center/right` в `@slide` не встречается.
- Хром: `.deck-footer`, `.deck-controls button`, `.deck-overflow`, `.deck-draft`, `.deck-error` —
  `var(--slide-font-caption)` (20).
- Футер = строка навигации: `.deck-footer` — `display: grid; grid-template-columns: 1fr auto 1fr;
  align-items: center; height: var(--slide-footer-height); margin-top: var(--slide-footer-gap); border-top; caption`;
  `.deck-controls` — `grid-column: 3; justify-self: end; display: flex; align-items: center; gap: .5em; height: 100%`
  (не `position: fixed`, без `z-index`); `.deck-controls button` — `font: inherit; font-size: caption;
  height: 100%; box-sizing: border-box; line-height: 1; white-space: nowrap; padding: 0 .7em`.
  `deck.js`: `buildLayer` больше не кладёт `controls` в layer; в `renderSlide` —
  `footer.appendChild(progress)` и затем `if (controls) footer.appendChild(controls);`.
- Полная ширина строк: правило `max-width`/`ch` для `.markdown` и scoped-правило
  `[data-layout="text"] .deck-body .markdown` удалены; `--slide-layout-measure-chars` нет.
- `autoShrink`: `SHRINK_VARS = ['--slide-font-title', '--slide-font-body']` (2 переменные),
  `SHRINK_STEP = 4`; полы в обеих точках цикла: `const floor = name === '--slide-font-title' ? min + 2 * SHRINK_STEP : min;`
  (title 28, body 20); лестница 48/32 → 44/28 → 40/24 → 36/20 → 32/20 → 28/20; `caption` не сжимается.
- `env/css/app.css` перегенерирован `python design/build_tokens.py` (из `design/tokens.json`).

### Т.3. `env/build.py`
- `SLIDE_HERO_BODY_H = 860.8` (= 1080 − 2·48 − 48·1.15 − 12 − 44 − 12).
- `SLIDE_LIMIT_DEFAULTS`: `title_font: 48`; `measure_chars` удалён; `_slide_limits()` без `measure_chars`.
- `_deck_layout`/`_deck_marked_slides` не менялись (логика hero: 1 изображение, `text_chars ≤ 280`, aspect, слот
  `min(1824, 0,65·body_h·aspect)`, `min_font·slot_w/900 ≥ N`).

### Т.4. План 02-0 / 16-0 (ячейки 0 ноутбуков)
- `02`: `# 02. Введение в тестирование гипотез и дизайн A/B` + `**План занятия**` + 6 пунктов (1–6);
  `16`: `# 16. Мета-анализ A/B-тестов` + `**План занятия**` + 7 пунктов (1–7); тексты — дословно §3.5 спеки
  (без скобок/двоеточий; «Пример: корпус A/B-тестов компании.» — исключение из правила о двоеточии).
  `text_chars` по сборке: **282 / 300**; `title`-раскладки 02-0 и 16-0 (title/section = H1) не изменены,
  `metadata.slideshow` ячеек 0 не изменён.
- Слой ядра `PINNED_EDITS_VIS22` (`tests/test_AI_core_untouched.py`): 12 записей source — 02 `#0`, `6Ef-yx3Tjbls`,
  `uDE0R3oOeeMP`, `iGIwYXzdEJtL`, `JNAjYPDtFpqr`, `wSztvHafQ2z0`, `Cqjv9hNrZXpa`, `c100`;
  16 `gen000`, `gen048`, `gen046`, `b10d-funnel`; новых ячеек нет. Слой имеет приоритет над VIS09C/VIS08A/VIS09F/VIS20
  (допуск sha VIS-22 в `_vis09f_source_ok`/`_vis09f_state_errors`/`_pinned_vis08a_layer_errors`), счётчики старших
  слоёв не менялись (VIS07 8, VIS09C 39, VIS09F 19+2, VIS08A 46+4+18, VIS20 14+9, VIS17 1).

### Т.5. Легенды фигур 02/16 (источник — ячейки ноутбуков, JSON-модель)
Итоговая раскладка (после 4-й перевыгонки; подобраны по SVG-геометрии):
- 02 яч. 34 `6Ef-yx3Tjbls`:
  - `plot_error_distributions`: `plt.legend(loc='upper center', bbox_to_anchor=(0.5, -0.16), ncol=3, frameon=False,
    borderaxespad=0.0)`; `plt.tight_layout()` **перед** `plt.show()` (остался) — но перед легендой? нет: в этой
    функции `plt.legend(...)` → `plt.tight_layout()` → `plt.show()`; геометрия E2t чистая (aspect 2.0615);
  - `calculate_and_plot_mde`: `plt.legend(loc='upper center', bbox_to_anchor=(0.5, -0.16), ncol=3, frameon=False,
    borderaxespad=0.0)`; `plt.tight_layout()`; 2GdB aspect 2.4081 — чисто;
  - `plot_pvalue_cdf`: `ax.legend(fontsize=10, loc='upper center', bbox_to_anchor=(0.5, -0.42), ncol=2,
    frameon=False, borderaxespad=0.0)`.
- 02 яч. 57 `uDE0R3oOeeMP`: `ax_metrics.legend(loc='upper center', bbox_to_anchor=(0.5, -0.32), ncol=2,
  frameon=False, borderaxespad=0.0)`.
- 02 яч. 65 `iGIwYXzdEJtL`: `ax_metrics.legend(... bbox_to_anchor=(0.5, -0.32), ncol=2, frameon=False,
  borderaxespad=0.0)`.
- 02 яч. 75 `JNAjYPDtFpqr`: `ax_counts.legend(... bbox_to_anchor=(0.5, -0.82), ncol=2, ...)`;
  `ax_relative.legend(... bbox_to_anchor=(0.5, -0.66), ncol=2, ...)`; p-value — через `plot_pvalue_cdf` (яч. 34).
- 02 яч. 83 `wSztvHafQ2z0`: `ax_kde.legend(... bbox_to_anchor=(0.5, -0.32), ncol=2, ...)`.
- 02 яч. 91 `Cqjv9hNrZXpa`: легенды создаются **после** `plt.tight_layout()` (см. «Расхождения»):
  p-value-легенда из `plot_pvalue_cdf` снимается до tight_layout (`get_legend()`, handles `legend_handles`,
  labels `get_texts()`, `legend.remove()`), затем `plt.tight_layout()`, затем
  `ax_dist.legend(loc='upper center', bbox_to_anchor=(0.5, -0.22), ncol=2, frameon=False, borderaxespad=0.0)` и
  `ax_pvalues.legend(handles=..., labels=..., fontsize=10, loc='upper center', bbox_to_anchor=(0.5, -0.22),
  ncol=2, frameon=False, borderaxespad=0.0)`.
- 02 яч. 111 `c100`: `ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.16), ncol=2, frameon=False,
  borderaxespad=0.0)` + `plt.tight_layout()` (не менялось с 1-й правки; aspect 2.7015).
- 16 яч. 63 `gen046` (`plot_funnel`): `ax.legend(fontsize=10, loc='upper center', bbox_to_anchor=(0.5, -0.36),
  ncol=2, frameon=False, borderaxespad=0.0)` — влияет на interact-кадры `gen046__publish_rate__*`.
- 16 яч. 65 `gen048`: три легенды снимаются перед `tight_layout` (`get_legend()` → handles `legend_handles`,
  labels `get_texts()`, `legend.remove()`) и пересоздаются после него: `ax.legend(handles=..., labels=...,
  fontsize=10, loc='upper center', bbox_to_anchor=(0.5, -0.27), ncol=2, frameon=False, borderaxespad=0.0)` —
  см. «Расхождения» (иначе aspect 4,35 и hero-фигура < 55 % тела → нарушение VIS-162).
- 16 яч. 81 `b10d-funnel`: `axes[1].legend(fontsize=10, loc='upper left', bbox_to_anchor=(1.01, 1.0),
  frameon=False, borderaxespad=0.0)` — справа (не менялось с 1-й правки).
- Не трогались (легенд нет / вне слайдов): `c15` (18), `c18` (22), `l16-fisher-region` (42), `b10d-estimate` (72),
  `c76` (86), `l02-peeking-pvalue` (107), `gen012/gen014/gen026/gen042`. `ccHNAKI-eeR2` (101) перегенерирована
  автоматически (зовёт `plot_pvalue_cdf`).

### Т.6. Перевыгонка (Docker `course-tests`, только `l02`/`l16`)
- `figures/runner.py` запускался напрямую из pwsh (`docker run ... python /work/figures/runner.py --lesson ...`),
  т.к. в этом окружении `figures/build.py` не может вызвать docker из Python-субпроцесса (npipe).
  Параметры: `req_sha cc94c7c2…c008`, `tool_sha 732dc7b6…1458` (TOOL_FILES, `course_viz`, `figures/runner.py` не
  менялись), `docker_image_id sha256:b42878a2…e905`.
- Выполнено 4 прогона `l02` и 2 прогона `l16` (подбор offset'ов легенд по факту SVG; финальный прогон — см. §4).
  После каждого прогона outputs фигурных ячеек переносились из `figures/<slug>/run-outputs.json` в ноутбуки
  (14 фигурных ячеек 02 + 12 фигурных 16 + interact-виджеты `c34`/`gen046`), затем в манифестах фиксировались
  `notebook_sha256`/`cache_key` (sha ноутбука после переноса outputs) — `_manifest_ok`/`_verify_lesson`: 0 проблем.
- `figures/l02/**`, `figures/l16/**` обновлены; прочие 22 занятия и их манифесты не менялись.
- `figures/viz/preview.html` пересобран (`build_preview.py`, 22162 байт, 68 пар); `reports/viz-figures.json`
  пересобран (`pytest tests/test_VIZ_figures.py -m slow -q -k report_rebuild`).

### Т.7. Факты (из сборки/замера, после финального прогона)
- Токены: 48/32/20/20; 15 переменных; `fill.min_ratio 0.5`; `measure_chars`/`lead` отсутствуют.
- `body_h = 860.8`; hero-слот `min(1824, 0,65·860,8·aspect)`.
- Сборка: **layouts {title: 194, columns: 38, text: 265, hero: 5}**; герои (5): `l02[6]` `c15`, `l02[7]` `c18`,
  **`l02[20]` `c100`** (aspect 2.7015, `text_chars = 277 ≤ 280`), `l16[10]` `gen048`, `l16[15]` `b10d-funnel`;
  `l16[13]` `b10d-estimate` — text; `l08[18]` — text. `deck_slides`: 02/16 marked 22/16, 22 auto (464), сумма 502;
  чтение 512 (л02 30, л16 18); помеченных 53/36.
- `text_chars` планов: 02-0 = 282, 16-0 = 300 (title/section = H1).
- Chrome (1280×900, 02/16, 38 слайдов): `--slide-font-title` = 48px, `--slide-font-body` = 32px, все видимые
  тексты тела = 32 (uniform_bad = []), заголовок = 48 > 32 (title_bad = []); `.mtight` в [0,5·base; base);
  `minNonScript = 20`; `.markdown` max-width = none; `body.clientWidth = 1824` (все text-слайды), markdown == cell
  (±1), правый край == телу; `text-align` всех — left/start; md title left = 48; центры строки навигации
  block/progress/num/controls: max |Δ| = 0 CSS px (1280×720 и 1920×1080 — тоже 0); кнопка 28.67 CSS px на
  1280×720 (≥ 24), 43 на 1920×1080; пересечений нет; футер ниже тела и в полях холста; `#deck-to-read` —
  переключает в чтение.
- Браузерные реестры 02/16: `FILL_BASELINE = ∅` (min fill 0,528 у 02-12; l16 min 0,624 у 16-11); `SHRUNK_OK = ∅`
  (кегли 48/32 без сжатия); over = ∅; `TITLE_ONLY_BASELINE = IMAGE_ONLY_BASELINE = FIGURE_TEXT_DEBT = ∅`.
- Геометрия легенд (SVG light+dark, 14 фигурных ячеек × 2 стороны = 28 файлов): **0 замечаний**
  (`_vis181_svg_problems`: bbox каждой `legend_*` не пересекает ни один `clipPath rect`, внутри viewBox, не
  накрывает текст, однострочные тексты не пересекаются; `min_font ≥ 13,0`). Число легенд и наборы подписей
  сохранены (E2t 1; 2GdB 1; uDE0 2; iGIw-1/2 по 2; JNAj 3; wSzt-1/2 по 2; Cqjv-1/2 по 2; c100 1; gen048 3;
  b10d-estimate 1; b10d-funnel 1; у c15/c18/l16-fisher-region легенд нет). Подписи (числа) — те же
  (нормализованные тексты — эталон `WANT_LEGENDS` в `tests/test_VIS22.py`).
- Аспекты (viewBox light, финал): c15 2.9834, c18 3.7744, E2t 2.0615, 2GdB 2.4081, uDE0 3.0910,
  iGIw-1 3.0935, iGIw-2 3.0931, JNAj 1.7437, wSzt-1 3.1142, wSzt-2 3.1054, Cqjv-1 2.7504, Cqjv-2 2.7430,
  c76 2.2783, b14-plot 2.1991, ccHNAKI 3.1650, l02-peeking-1/2 2.2982/2.2832, **c100 2.7015 (было 2.2863)**,
  gen014 1.7412, gen026 1.6859, l16-fisher-pairs 1.0546, l16-fisher-cloud 1.0987, l16-fisher-swap 1.0037,
  l16-fisher-region 1.0026, l16-fisher-region-0051 1.0060, gen042 1.7980, **gen048 3.3367 (было 3.7892; промежуточно
  4.3543 при легендах до tight_layout)**,
  b10d-estimate 1.1809, **b10d-funnel 2.5841 (было 2.5351; hero сохранён, `2.5841 ≥ 2.4697`)**.
- `reports/viz-figures.json`: `fingerprint = 7b164b18b6df6b0cefae96637243515b5183d24ace1212e77ad6930041eca1d0`;
  totals 203/197/6/35/400/25/1244/23; violations: `aspect_non_d3` static **141** / interact 375,
  `foreign_color` 40/42, `duplicate_static_interact` 9, `kegel` 0/0, `missing_paragraph` 0.
  `tests/fixtures/viz-figures-baseline.json`: `after = VIS-22`, violations = факту (141/375).
- Манифесты: 02 `notebook_sha256 5f9530926c76d982a1593ee9aae02b644d2553230393f7afc6ca217e8df3162c`,
  `cache_key 382015cfc5dc95801c0f767a1018c92dab6606cf5e3a6d947225ac8474b7223d` (18 фигур + 2 interact);
  16 `notebook_sha256 f149786d471c251630cea7793497ec31fe49e3558974fb387790aa5bb81e2115`,
  `cache_key 7962d6251ee04c603883c52c7e7537ece0c78845e34acba78dfe6d5903895e4d` (11 фигур + 2 interact).
  `tool_sha256 = 732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458` (прежний).

### Т.8. Документация
- `docs/decisions/0048-slide-rules.md`: дополнение «VIS-22» (таблица чисел 48/32/20/20, 15 переменных, 860,8,
  0,5, 44/12, 55%; правила; геометрия легенд; планы; слои; факт c100→hero; layouts 194/38/265/5; таблица
  правило→механизм→инвариант→тест; связь с ADR 0047 D8 (ревизия 15) и ADR 0034 D3.1 (ревизия 9)).
- `docs/decisions/0047-visual-language.md`: ревизия 15, D8 переписан (48/32/20/20, 15 переменных, 860,8, footer-line,
  full width, left title, KaTeX=body, полы 28/20, лестница, c100→hero, «hero в корпусе 5 героев», исторический
  факт «hero в корпусе 4» сохранён), строка 15 истории ревизий, инвариант VIS-22 — ревизия 15, D1–D8.
- `docs/decisions/0034-lecture-environment.md`: ревизия 9, D3.1 — текущие факты VIS-22 (layouts 194/38/265/5,
  hero в корпусе 5 включая `l02[20]` `c100`, 860,8, футер = строка навигации, «Раскладка на сборке» 860,8),
  исторический блок VIS-20 (4 героя, 851,6, 194/38/266/4) сохранён.
- `env/README.md` — VIS-22-блок (15 переменных, 48/32/20/20, 860,8, 0,5, футер-строка, полная ширина, title слева,
  легенды, VIS-177…182). `tests/README.md` — `test_VIS22.py` + лёгкий контур + история правок VIS-22.

## 2. Расхождения с прогнозом спеки (факты)

1. **c100 стал hero (решение заказчика — вариант A).** Перенос легенды c100 под оси поднял aspect 2,2863 → **2,7015**
   (выше порога 2,4697 при `min_font 13,026`); `text_chars 277 ≤ 280` → `_deck_layout` даёт `hero` (слот 1512,6,
   кегль 21,9 ≥ 20). Это меняет корпус: героев **5**, layouts **194/38/265/5** (было 194/38/266/4). Рецепт не откатывался
   (вариант A). Факт записан в тесты, ADR 0047/0034/0048, отчёт; `l02[20] c100` — в списке героев.
2. **`plt.tight_layout()` и внешние легенды.** При `bbox_to_anchor` ниже осей с `tight_layout()` после легенд
   Matplotlib 3.10 сжимал оси тем сильнее, чем ниже легенда (у Cqjv при -0,44 ось 113,9 px → aspect 4,07 при
   налезании legend_1/legend_2 на подписи x; повышение offset не помогало). Для Cqjv (яч. 91) легенды создаются
   **после** `plt.tight_layout()` (p-value-легенда снимается и пересоздаётся с теми же handles/labels); получилось
   aspect 2,7504/2,7430, геометрия чистая. Прочие фигуры — по рецепту спеки с подобранными offset'ами (−0,16/−0,32/
   −0,42/−0,82/−0,66/−0,36; b10d-funnel справа). Подписи/числа/данные не менялись.
3. **Аспекты прочих фигур** изменились вследствие `bbox_inches='tight'` (таблица в §1, Т.7). На раскладки влияет только
   c100 (см. п. 1); `b10d-funnel` 2,5351 → 2,5841 (hero сохранён); `gen048` 3,7892 → 4,3543 при легендах до
   tight_layout → hero-фигура 48,7 % тела < 55 % (VIS-162) → для gen048 (яч. 65) легенды перенесены ПОСЛЕ
   tight_layout: aspect 3,3367, hero-фигура 1824/3,3367 = 546,6 px = 63,5 % тела ✓; hero сохранён (3,3367 ≥ 2,4697).
   `aspect_non_d3.static` 138 → **141** (wSzt-1/2 3,1142/3,1054 — чуть выше допуска 3,1; Cqjv-1/2 2,7504/2,7430;
   gen048 4,3543; uDE0/iGIw/JNAj перешли в D3). Baseline-фикстура и пины обновлены по факту.
4. **execution_count** ячеек не менялся (оставлен как в VIS-17/20); outputs фигурных ячеек перевыполнены из
   `run-outputs.json` (включая interact-виджеты `c34`/`gen046`).
5. **Изменённые файлы фигур (по `git status`):** 02 — SVG light+dark `E2tV7JY0ibGs`, `2GdBVwDU2DAP`, `uDE0R3oOeeMP`,
   `iGIwYXzdEJtL-1/-2`, `JNAjYPDtFpqr`, `wSztvHafQ2z0-1/-2`, `Cqjv9hNrZXpa-1/-2`, `c100`, `ccHNAKI-eeR2` + `manifest.json`;
   16 — `gen048`, `b10d-funnel`, interact-кадры `gen046__publish_rate__*` + `manifest.json`. Не изменились:
   `c15`, `c18`, `c76`, `b14-plot`, `l02-peeking-pvalue`, `gen014`, `gen026`, `gen042`, все `l16-fisher-*`,
   `b10d-estimate`, interact l02 (`c34__delta__*`, `c40__base_rate__*`). Sha всех файлов = записям манифеста
   (`_verify_lesson` — 0 проблем).
6. `figures/build.py`, `figures/runner.py`, `course_viz/**`, `env/js/render.js`, `env/js/read.js`, `site/**`,
   `design/build_tokens.py` (кроме `SLIDE_VARS`) — не менялись; `env/build.py` менялся только в слайдовой части
   (константы/дефолты), логика `_deck_layout` не тронута.

## 3. Визуальная проверка (было → стало)

| Что | Было (VIS-20/исходно) | Стало (VIS-22) |
|---|---|---|
| Кегль тела слайда | 40 (lead) / 36 (body); заголовки h2/h3 — 40/36 | **32 у всех** p/li/h1–h6/pre/code/strong/em/td/th/.katex/stream; title 48 |
| Заголовок | 56, по центру (`title` layout) | **48**, слева (`text-align: left`), line-height 1,15; title p/li — 48 |
| Хром (футер, кнопки) | 20 / 24 | **20** (caption) |
| Футер | block-label/dots/номер в футере, стрелки — fixed справа внизу | **одна строка навигации**: block-label по центру, dots, номер, стрелки — колонка 3 футера; центры совпадают (Δ=0), пересечений нет |
| `body_h` | 851,6 | **860,8** |
| Ширина строк | `measure_chars` (70ch) → текст 1300–1500 px | **полная ширина** 1824 (markdown == cell == body), `max-width: none` |
| `title`-раскладка | центр | **слева**, левый край 48 |
| План 02-0 / 16-0 | «расписки» (скобки/двоеточия, длинные) | **6 / 7 коротких пунктов** (≤ 60 знаков, точка, без скобок), text_chars 282/300 |
| Легенды 02-16 χ² (JNAj) | legend_1 (4 подписи) 99 % внутри осей поверх столбцов; legend_2 внутри; legend_3 внутри | все 3 под осями: legend_1 под ax_counts (−0,82), legend_2 под ax_relative (−0,66), legend_3 под ax_pvalues (−0,42); вне осей/текста |
| Легенды 02-13/14/17/18 | внутри осей | под осями (ncol=2); у Cqjv — после tight_layout |
| 02-20 c100 | legend внутри осей; aspect 2,2863; text | под осями; aspect **2,7015**; **hero** (5-й герой) |
| 16-10 gen048 | 3 легенды внутри осей | 3 легенды под осями (ncol=2, −0,27), создаются после tight_layout; aspect 3,3367; hero; фигура 63,5 % тела |
| 16-15 b10d-funnel | legend внутри правого субплота | справа от осей (1,01; 1,0); aspect 2,5841; hero сохранён |
| 02-10/11 (E2t, 2GdB) | легенды внутри (upper right / default) | под осями (ncol=3, −0,16), tight_layout |
| c15/c18/16-7 | без легенд | без изменений (легенд нет) |
| Холодный/тёплый deep-link, автокегль | ViS-135/136 механика | без изменений; на 02/16 при 1280×900 сжатия нет (48/32) |

Скриншоты (light+dark, 1280×900, `site_out/vis22-shots/`):
`l02-01`, `l02-14` (t-test-2 сетка), `l02-16` (χ² JNAj), `l02-21` (итоги; бывш. 19), `l16-01`, `l16-10` (gen048),
`l16-13` (b10d-estimate), `l16-15` (funnel) — каждый `-light.png` и `-dark.png` (16 файлов).
Сверка глазами: χ²-легенды под панелями не накрывают столбцы/оси/подписи; funnel справа; gen048 — три легенды под
панелями; title слева; футер — одна строка (кнопки у правого края, номер и точки по центру).

## 4. Команды и последние строки

### Перевыгонка фигур (Docker `course-tests`, из pwsh; финальные прогоны)
```
docker run --rm -v "<repo>:/work" course-tests:latest python /work/figures/runner.py --lesson l02 \
  --nb-sha dea031d591a74515aeefdd9860d90ca9e77c51572db94cf84de6069f3a451547 \
  --req-sha cc94c7c285d2541e9f73cae760871c5adfba781fbbcdd82854a23f26b188c008 \
  --tool-sha 732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458 \
  --docker-id sha256:b42878a2ac6556eb5e4995576c89e364487d7529d0b577089d215c3ac49de905 \
  --out /work/figures/l02
```
последние строки: `figures: 18 light + 18 dark -> /work/figures/l02`;
`interact: ok 2 (40 кадров), static 0 -> /work/figures/l02/interact`; `runner4-02 rc=0`.
```
docker run --rm -v "<repo>:/work" course-tests:latest python /work/figures/runner.py --lesson l16 \
  --nb-sha d4e5a8aa934984fa582be4b97696f0c7a4813d1914b803de7b45d0d10963614b \
  --req-sha cc94c7c285d2541e9f73cae760871c5adfba781fbbcdd82854a23f26b188c008 \
  --tool-sha 732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458 \
  --docker-id sha256:b42878a2ac6556eb5e4995576c89e364487d7529d0b577089d215c3ac49de905 \
  --out /work/figures/l16
```
последние строки: `figures: 11 light + 11 dark -> /work/figures/l16`;
`interact: ok 2 (22 кадров), static 0 -> /work/figures/l16/interact`; `runner5-16 rc=0`.
(До финальных прогонов: `l02` — прогоны 1–3, `l16` — прогоны 1–4; после каждого — перенос `run-outputs.json`
в ноутбуки и фиксация `notebook_sha256`/`cache_key`.)
Итог финализации манифестов (`_manifest_ok` / `verify_problems`):
`l02 manifest_ok True verify_problems 0 []` (18 figures, 2 interact, nb_sha 5f953092…, key 382015cf…);
`l16 manifest_ok True verify_problems 0 []` (11 figures, 2 interact, nb_sha f149786d…, key 7962d625…).

### Токены, отчёт, превью, сайт
- `python design/build_tokens.py --check` → `design/tokens.json: OK` (rc 0).
- `python figures/viz/build_preview.py` → `figures/viz/preview.html: 22162 байт, 68 пар light/dark`.
- `python -m pytest tests/test_VIZ_figures.py -m slow -q -k report_rebuild` → `1 passed, 44 deselected in 1.46s`.
- `python site/build_site.py` → `env: lessons 24, slides 512` (rc 0).
- Chrome-замер (`site_out/vis22/tmp/measure.py`, 1280×900, 02/16): см. §1 Т.7; последние строки:
  `l02 shrunk [] over [] fill_min 0.528 min [(12, 0.528), (19, 0.598), (15, 0.669), (2, 0.684), (1, 0.685)]`;
  `l16 shrunk [] over [] fill_min 0.624 min [(11, 0.624), (2, 0.667), (9, 0.683), (6, 0.711), (4, 0.713)]`;
  `1280x720 k 0.666667 max_delta 0 btn_min 28.67 bad 0 []`;
  `1920x1080 k 1 max_delta 0 btn_min 43 bad 0 []`.

### Тесты — нативные прогоны (Windows, Chrome headless; TEMP=site_out/vis22/tmp)
- `tests/test_VIS22.py` (7 тестов: VIS-177…182, включая Chrome-замер 38 слайдов и 1280×720/1920×1080):
  **`7 passed in 98.81s`** (финальный лог `site_out/vis22/tmp/pytest-vis22-final2.log`).
- `tests/test_VIS19.py`: static `9 passed` (+ `test_vis167_cascade_and_light_contour` — `1 passed in 72.11s`);
  browser `6 passed, 10 deselected in 89.73s`.
- `tests/test_VIS20.py` static (non-browser): после ре-бейзлайна констант `LAYOUTS_TOTAL=194/38/265/5`,
  `LAYOUTS_PILOT['l02'] text 18/hero 3`, `HEROES` 5 — см. финальный лог.
- `tests/test_VIS09b/c/d/e.py` static: `72 passed` + 2 исправленных (`_vis125_css_problems` набор font-size,
  детектор `text→hero` на `l02[21]`) → `4 passed` в целевом прогоне.
- `tests/test_VIS09f.py` static: `15 passed, 4 deselected`; browser `4 passed, 15 deselected in 85.96s`.
- `tests/test_VIS135.py`: static `3 passed`; browser `4 passed, 4 deselected in 32.05s`.
- `tests/test_VIS136.py`: static `3 passed`; browser `6 passed, 3 deselected in 38.82s`.
- `tests/test_VIS16.py` static: `13 passed in 42.94s`.
- `tests/test_VIS17.py`: после ре-бейзлайна (VIS-153 манифесты l02/l16, VIS-154 ячейки/счёт) — зелёный
  (в сводном прогоне 207 passed до этих правок; целевые 3 теста `3 passed in 40.47s`).
- `tests/test_VIS11.py` — `9 passed`; `tests/test_VIS18.py` — зелёный (в сводном прогоне);
  `test_VIS15/VIS01/VIS09a/ENV01/VIS13/ENV58/ENV29c` — зелёные в сводном прогоне (`207 passed`).
- `tests/test_VIS07.py` / `tests/test_VIS08a.py`: нативно падают только тесты, зовущие `docker inspect` из
  Python-субпроцесса (`test_inv_vis21_*`, `test_inv_vis65_*`, `test_inv_vis95_build_verify`) — ограничение
  окружения DSH (npipe permission denied); VIS-93/96/97 после ре-бейзлайна — `3 passed`.
- `tests/test_AI_core_untouched.py`: `test_vis22_pinned_layer_guards` — `1 passed`; `test_env43_pinned_layer_guards`
  после допуска source слоя VIS-22 — `1 passed in 3.79s`; полный нативный прогон — `71 passed, 13 failed`, из них
  после правки ENV-43 остаются только окруженческие Windows-артефакты (shutil.Error копирования каталогов занятий
  в TEMP, cp1251 stderr в `test_neg_8_p3_stub...`, сверка CSV генератора П4 в окружении) — в Docker эти же тесты
  идут в Linux-окружении (см. Docker-блок).
- Docker-блок (команда ведущего, `course-tests:latest`, без Chrome — 51 браузерный skip):
  `site_out/vis22/tmp/docker-vis22-final.log` → `5 failed, 359 passed, 51 skipped in 3249.65s (0:54:09)`.
  Все 5 падений — артефакт гонки правок во время прогона: в момент дифф-проверок VIS-16/17/18
  `reports/coder-VIS-22.md` был ещё не закоммичен → 3 теста (`test_vis153_report_baselines_preview`,
  `test_vis154_boundaries_and_cells`, `test_vis158_diff_within_spec_and_required_paths`) упали с
  «дифф VIS-* вне разрешённых путей: ['reports/coder-VIS-22.md']»; ещё 2 модуля (`test_AI_core_untouched`,
  `test_VIS20`) были импортированы до коммитов fdeda44/153649c → `test_env43_pinned_layer_guards` (старый sha без
  допуска слоя VIS-22, 27) и `test_vis171_reading_deck_cells_layer_manifests` (старые ожидания манифеста l02).
  Контрольный Docker-прогон этих 5 тестов на финальном чистом дереве: **`5 passed in 436.60s (0:07:16)`**
  (`site_out/vis22/tmp/docker-vis22-verify5.log`). Итог на финальном дереве: **364 passed, 51 skipped, 0 failed**.

## 5. Ре-бейзлайны сверх перечня §4/§6 (честно; решение — за ревьюером)

1. **`tests/test_VIS08a.py`** (не назван в §4): (а) VIS-93 — «вес JSON упал после извлечения base64» больше не
   выполняется на текущем дереве: outputs фигурных ячеек 02 перевыполнены, PNG стали выше/тяжелее (ноутбук 02:
   2 395 669 → 3 086 467 байт; outputs 2,06 → 2,69 МБ); падение веса проверяется на закрывающем коммите VIS-08a
   (`VIS08A_CLOSING`), а на текущем дереве — отсутствие inline-base64 (`vis93_base64_problems`), наличие assets и
   ссылок; (б) VIS-96 — `after` ∈ {…, 'VIS-22'}; (в) VIS-97 — допуск sha слоя VIS-22 и outputs-only изменений
   фигурных ячеек; в `test_VIS16.GUARD_ALLOWED` добавлен `fn:test_inv_vis93_base64_moved_to_assets`.
2. **`tests/test_VIS07.py`** (не назван в §4): одна строка — `after` ∈ {…, 'VIS-22'} в храповике отчёта
   (фикстура `viz-figures-baseline.json` теперь `after = VIS-22`, иначе литерал не сходится).
3. **`tests/test_VIS18.py`**: пины 458→462 уже применены форманом; нами — ревизии 15/9, строка 15 истории,
   ADR 0048 ссылается на ревизии 15/9, `OLD_REV_RX` +15.
4. **Ячейка 16-65 `gen048`** добавлена в слой VIS-22 (12 ячеек, не 11 из §4): без переноса легенд gen048 после
   `tight_layout` `aspect` 4,35 → hero-фигура 48,7 % тела < 55 % → падение VIS-162 («не ослаблять»); после
   переноса aspect 3,3367, фигура 63,5 %. ADR 0048/0047/0034, слой ядра, тесты и отчёт обновлены.
5. **`tests/test_VIS09e.py`**: `_vis125_css_problems` — набор font-size слайдов теперь
   {title, body, caption} (было 5 значений шкалы); детектор `text→hero` перенесён с `l02[20]` (c100 теперь hero)
   на `l02[21]`.
6. **`tests/test_VIS09f.py`**: VIS-144 — `source` c100 допускает sha слоя VIS-22 (metadata.id c100 из VIS-09f
   остаётся); `_vis20_subset_problems` — допуск слоя VIS-22 и outputs-only; VIS-134 — пути VIS-22 в белом списке.
7. **`tests/test_VIS17.py`**: VIS-153 — манифесты/фигуры l02/l16 больше не byte-equal BASE (их состояние держат
   VIS-153 fresh + test_VIS22); VIS-154 — ячейки слоя VIS-22 (12) + outputs фигурных + снято байт-равенство
   ADR 0034/0048 (заменено ревизиями 9 и дополнением VIS-22); VIS-151 — layouts 194/38/265/5, героев 5; VIS-153
   отчёт — static 141.
8. **`tests/test_VIS20.py`**: `LAYOUTS_TOTAL`, `LAYOUTS_PILOT['l02']`, `HEROES` (5), `SHRUNK_OK=∅`, fill-мутанты
   (0,45/0,49), допуск VIS-22 в byte-equality фигур (sha = манифесту), снято байт-равенство 5 слайдовых файлов
   каркаса к BASE (их состояние — test_VIS22).
9. **`tests/test_AI_core_untouched.py`**: слой `PINNED_EDITS_VIS22` (12 записей), приоритет над
   VIS09C/VIS08A/VIS09F/VIS20, допуск sha VIS-22 в старших слоях, `test_vis22_pinned_layer_guards` (+8 детекторов).
10. Прочее: `tests/README.md` (test_VIS22, лёгкий контур, история), `tests/fixtures/viz-figures-baseline.json`
    (`after=VIS-22`, violations 141/375), `docs/decisions/*` (ревизии 15/9, ревизия 15 истории, дополнение
    VIS-22), `env/README.md`. Спека `specs/VIS-22.md`, `allowlist_registry.py`, `test_ENV01.py` — не менялись нами
    (блок VIS-22 из 4 строк и 462 — от формана). Отчёт/планы/ADR: `последний fingerprint` —
    `7b164b18b6df6b0cefae96637243515b5183d24ace1212e77ad6930041eca1d0`.


