> **Отменено ADR 0061** (P1-06: презентационный слой удалён).

# VIS-22 · Слайды, круг 2: футер в строку навигации, единый кегль текста, заголовок 48, полная ширина строк, план слева и без «расписок», легенды фигур 02/16 вне осей

**Статус:** спека к реализации · **Задача:** VIS-22 (`IMPROVEMENT-BACKLOG.md`, «VIS-22 · Слайды, круг 2») ·
**Зависит от:** VIS-19 (каркас слайдов, ADR 0048), VIS-20 (колоды 02/16), VIS-17 (перевыгонка 06/10/16/17, рев. 14) ·
**База разведки:** ветка `autonomous-merged`, HEAD `9d85615` (VIS-17 закоммичен: `9922cff` + 2 фикса; VIS-18 — `8389bc5`).
**Роль:** архитектор. Код, тесты, ноутбуки, фигуры, бэклог и PROGRESS этой спекой не меняются.

---

## 1. Зачем

Заказчик после просмотра колод 02/16 (2026-12-21) дал 6 замечаний (дословно — бэклог, VIS-22):

1. «давай опустим ниже номерацию слайдов и название слайда (чтобы на уровне стрелок переключения)» — нижняя строка
   слайда = строка навигации: номер «N / M» и block-label (название блока, которое заказчик зовёт «названием слайда»)
   на одной высоте со стрелками (`.deck-controls`), а не отдельной строкой выше.
2. «текст должен быть одинакового размера везде» — весь содержательный текст тела слайда одного кегля
   (bullet-points, абзацы, жирные лиды/strong, подзаголовки h1–h6 в теле, короткие тезисы-заголовки); иерархия —
   только «заголовок слайда > текст». Сейчас: lead 40 / body 32 / h1–h3 в теле 56 / h4–h6 в теле 40 / `.katex`
   по контексту / `code` (в т.ч. inline) 20.
3. «сейчас на части графиков подписи легенды перекрывают весь график (2 лекция слайд хи квадрат график наблюдаемые
   и ожидаемые частоты)» — на 02-16 (UI «17 / 22») легенды «Ожидание (контроль)/(тест)», «Контроль (набл.)»,
   «Тест (набл.)» поверх столбцов; проверить все фигуры 02/16 на перекрытие легендой данных и вынести легенды
   наружу/перекомпоновать.
4. «почему-то текст не на полную строку расписывается, а переносится — надо полные строки (см 17 слайд в 2 лекции)» —
   убрать ограничение ширины текста `measure_chars 70` / `max-width: 70ch`: строки на всю ширину тела (до полей).
5. «давай чуть поменьше заголовки делать» — кегль заголовка слайда уменьшить (56 → 48) при сохранении иерархии.
6. «план занятий выравнивай по левому краю и убери лишние расписки (например оставь Идеальное тестирование и
   рандомизированные эксперименты, дальше не надо)» — слайд-план (титул занятия, слайд n=0) выровнять по левому
   краю (сейчас `title`-раскладка центрирует) и убрать пояснительные хвосты в пунктах плана 02 и 16.

**Факт по χ² (исправление неточности постановки):** «n=16» — это **номер слайда 0-based** (`l02[16]`, UI «17 / 22»),
а не размер данных. В сценарии χ² (ячейка 75, id `JNAjYPDtFpqr`): `sample_size=1_000`, 4 категории,
`simulations=1_000`, `alpha=0.05`, `seed=42`. Числа и данные не меняются.

Скриншот `site_out/vis21-look/l02-16-chi2.png` (снят до VIS-22): в первом субплоте легенда из 4 строк лежит
поверх столбцов и линий ожидания, во втором — «Контроль/Тест» поверх столбцов; третий субплот — легенда из 5 строк
внутри осей (в незанятом углу). Плюс текст тела обрывается на ~70 % ширины тела (ограничение `70ch`), футер
отдельной строкой выше стрелок, заголовок 56.

---

## 2. Факты разведки (проверено на HEAD `9d85615`)

### 2.1. Каркас

- `design/tokens.json` → `slide`: `canvas {w:1920, h:1080, pad:48, min_width:1280}`; `font {title:56, lead:40, body:32,
  caption:20, min:20}`; `hero {max_text_chars:280, min_aspect:1.2}`; `layout {columns_max:2, measure_chars:70}`;
  `footer {height:44, gap:12}`; `figure {text_height:55}`; `fill {min_ratio:0.7}` (строки 174–206).
- `design/build_tokens.py::SLIDE_VARS` — 17 переменных `--slide-*`, среди них `font-lead`, `layout-measure-chars`.
- `env/css/app.css` (блок `/* @slide:begin */…/* @slide:end */`, строки 106–470):
  - `--slide-*` (строки 85–103); `.deck-canvas` flex column, padding 48, `font-size: body`, line-height 1.35;
  - `.deck-title` 56, line-height 1.15, margin-bottom `pad/4` (166–175); `.deck-body` flex:1 (176–185);
  - `.deck-footer` grid `1fr auto 1fr`, height 44, margin-top 12, border-top, `font-size: caption` (190–207);
  - `.deck-canvas h1–h3` → title (255–262), `h4–h6` → lead (263–270), `p/li/td/th` → body (248–254),
    `pre, code, .stream, .output, .error` → caption (271–277);
  - `.katex` = body (281) + scoped-правила: title-раскладка → lead (285), тело h1–h3 → title (286–288),
    h4–h6 → lead (289–291); `.deck-title .katex` → title (323–329);
  - `.deck-canvas[data-layout="title"]` центрирует: `align-items:center; text-align:center` (303–306), `.deck-title
    margin-top:auto` (307), `.deck-body {flex:0 1 auto; align-items:center; margin-bottom:auto; container-type:normal;
    text-align:center}` (308–314), `.markdown/.deck-title {text-align:center}` (315–316), `p, li → lead` (318–319);
  - `[data-layout="text"] .deck-body .markdown { max-width: calc(var(--slide-layout-measure-chars) * 1ch) }` (338–340);
  - `.deck-controls` — `position: fixed; right: 1rem; bottom: 1rem; z-index: 55` (438–445), кнопки `font: inherit`
    (16 px, не из `--slide-*`; вне `.deck-canvas`, поэтому в замер `minNonScript` не входят);
  - `.deck-narrow` `font-size: lead` (465); `.deck-overflow/.deck-draft/.deck-error` → caption.
- `env/js/deck.js`:
  - `buildLayer()` создаёт `.deck-controls` (prev/next/`#deck-to-read`) и делает `layer.appendChild(controls)` (96–119);
  - `SHRINK_STEP = 4`, `SHRINK_VARS = ['--slide-font-title','--slide-font-lead','--slide-font-body']` (268–269);
    полы: title `min + 2·SHRINK_STEP` = 28, lead `min + SHRINK_STEP` = 24, body `min` = 20 (282–283, 288–289);
  - `renderSlide()` собирает `.deck-title`, `.deck-body`, `.deck-footer` (block, progress=dots+num), кладёт футер в
    `.deck-canvas` после тела (351–374); `contentOverflow()` меряет только `.deck-body` и `canvas.scrollHeight`.
- `env/build.py` (строки 576–632, 807–830):
  - `SLIDE_FIG_VB = 900`, `SLIDE_HERO_HEIGHT_FRAC = 0.65`, `SLIDE_HERO_BODY_H = 851.6`;
  - `SLIDE_LIMIT_DEFAULTS = {hero_max_text_chars:280, hero_min_aspect:1.2, columns_max:2, measure_chars:70,
    font_min:20, canvas_w:1920, canvas_h:1080, title_font:56, canvas_pad:48, footer_h:44, footer_gap:12}`;
  - `_slide_limits()` читает их из tokens.json (включая `measure_chars` и `title_font`);
  - `_deck_layout()`: `slot_w = min(canvas_w − 2·pad, 0.65·SLIDE_HERO_BODY_H·aspect)`, `font_ok = min_font·slot_w/900 ≥ font_min`;
  - `_text_chars(source)` — видимая длина markdown; `_deck_section` — block-label из H2/H1/title.

### 2.2. Измеренные факты на HEAD (Bruiser Chrome-замер VIS-19/20, 1280×900; `site_out/vis20/browser.json`, ignored)

- 02: 22 слайда, 16: 16; чтение 512, колода 502; layouts `{title:194, columns:38, text:266, hero:4}`;
  герои: `l02[6]` (`c15`), `l02[7]` (`c18`), `l16[10]` (`gen048`), `l16[15]` (`b10d-funnel`); блоков `section` 6/5.
- `body.clientHeight` = 852 (формула 851,6), `body.clientWidth` = 1824; `FILL_BASELINE = ∅` (минимум 02-15 = 0,727,
  16-8 = 0,765); `SHRUNK_OK = {'l02': {13}, 'l16': ∅}` (на 02-13 `bodyVar = 24px`); `over = ∅`;
  `TITLE_ONLY_BASELINE = IMAGE_ONLY_BASELINE = FIGURE_TEXT_DEBT = ∅`.
- `text_chars` слайда-плана: `l02[0] = 504`, `l16[0] = 458`; `l02[16] = 398`.
- Аспекты/кегли фигур 02/16 (данные сборки `site_build/env/data/l0X.json` — сверять с манифестами после перевыгонки):

| слайд | фигурная ячейка (id) | файл(ы) SVG | aspect | min_font |
|---|---|---|---|---|
| 02-6 | 18 `c15` | c15 | 2,9834 | 13,026 |
| 02-7 | 22 `c18` | c18 | 3,7744 | 13,026 |
| 02-10 | 38 `E2tV7JY0ibGs` (вызов `plot_error_distributions`, яч. 34) | E2tV7JY0ibGs | 1,8451 | 13,026 |
| 02-11 | 44 `2GdBVwDU2DAP` (вызов `calculate_and_plot_mde`, яч. 34) | 2GdBVwDU2DAP | 2,1345 | 14,56 |
| 02-13 | 57 `uDE0R3oOeeMP` | uDE0R3oOeeMP | 2,5662 | 13,026 |
| 02-14 | 65 `iGIwYXzdEJtL` | iGIwYXzdEJtL-1/-2 | 2,5662 / 2,5658 | 13,026 |
| 02-16 | 75 `JNAjYPDtFpqr` | JNAjYPDtFpqr | 3,1129 | 13,026 |
| 02-17 | 83 `wSztvHafQ2z0` | wSztvHafQ2z0-1/-2 | 2,5770 / 2,5697 | 13,026 |
| 02-18 | 91 `Cqjv9hNrZXpa` | Cqjv9hNrZXpa-1/-2 | 3,2242 / 3,2156 | 13,026 |
| 02-20 | 111 `c100` | c100 | 2,2863 | 13,026 |
| 16-7 | 42 `l16-fisher-region` | l16-fisher-region | 1,0026 | 13,026 |
| 16-10 | 65 `gen048` (вызов `plot_funnel`, яч. 63 `gen046`) | gen048 | 3,7892 | 13,026 |
| 16-13 | 72 `b10d-estimate` | b10d-estimate | 1,1809 | 13,52 |
| 16-15 | 81 `b10d-funnel` | b10d-funnel | 2,5351 | 13,026 |

- Манифесты: `figures/l02/manifest.json` — 18 записей `figures` (в т.ч. по 2 у ячеек 65/83/91 и фигуры вне слайдов
  `c76`, `b14-plot`, `ccHNAKI-eeR2`, `l02-peeking-pvalue`), `figures/l16/manifest.json` — 11 записей;
  `tool_sha256` 24 манифестов = `732dc7b6…1458`
  (TOOL_FILES: `figures/runner.py`, `figures/build.py`, `restyle*.py`, `figures/palette.py` и др. — **не менять**).

### 2.3. Аудит легенд фигур, показанных на слайдах 02/16 (по SVG light; dark — та же геометрия)

Метод: `<g id="legend_N">` (bbox по путям и текстам) против прямоугольников осей (`<clipPath><rect>` — область
данных) и против геометрии данных (столбы/линии/точки). Ни одна легенда, кроме 16-13, не вынесена за оси:
все `legend_*` лежат **внутри** своей области осей; у части — прямо поверх данных.

| # | слайд | ячейка → функция (строка) | легенды сейчас | перекрытие (факт) | фикс |
|---|---|---|---|---|---|
| 1 | 02-10 | 38 → `plot_error_distributions` в яч. 34 `6Ef-yx3Tjbls`, `plt.legend(loc='upper right')` | legend_1: 5 входов (`$H_0$: эффекта нет`, `$H_1$: эффект δ = 2.5`, `Критическое значение`, `Ошибка I рода: α = 0.05`, `Ошибка II рода: β = 0.20`) | внутри axes_1 (bbox 576..850 × 34..163; оси 76,4..857,6 × 26,9..415) — поверх кривых/заливок | легенда **под осями** (`loc='upper center', bbox_to_anchor=(0.5, -0.16), ncol=3, frameon=False, borderaxespad=0.0`), добавить `plt.tight_layout()` перед `plt.show()` |
| 2 | 02-11 | 44 → `calculate_and_plot_mde` в яч. 34, `plt.legend()` | legend_1: 3 (`Мощность 1-β(δ)`, `Целевая мощность = 0.80`, `MDE ≈ 0.167`) | внутри axes_1 (62..301 × 31..99) | под осями (ncol=3), `plt.tight_layout()` |
| 3 | 02-13 | 57 `uDE0R3oOeeMP`, `ax_metrics.legend()` | legend_1: `Контроль`, `Тест`; legend_2: 5 (из `plot_pvalue_cdf`: `A/A эксперимент`, `A/B эксперимент`, `Порог α`, `Эмпирическое α = 0.040`, `Мощность = 0.951`) | обе внутри своих осей | `ax_metrics.legend(...)` → под оси (ncol=2, frameon=False); legend_2 — правкой `plot_pvalue_cdf` (яч. 34) |
| 4 | 02-14 | 65 `iGIwYXzdEJtL`, `ax_metrics.legend()` | -1: legend_1 `Контроль/Тест`, legend_2 5 (`α = 0.052`, `Мощность = 0.941`); -2: legend_1 `Разница (Тест - Контроль)`, legend_2 5 (`α = 0.051`, `Мощность = 0.780`) | внутри осей; у -2 legend_1 перекрывает столбцы (`patch_17/19/21`) и линию (`line2d_13`) | `ax_metrics.legend(...)` → под оси (ncol=2); p-value — яч. 34 |
| 5 | 02-16 | 75 `JNAjYPDtFpqr`, `ax_counts.legend()`, `ax_relative.legend()` | legend_1: 4 (`Ожидание (контроль)`, `Ожидание (тест)`, `Контроль (набл.)`, `Тест (набл.)`); legend_2: `Контроль`, `Тест`; legend_3: 5 (`A/A эксперимент`, `A/B эксперимент`, `Порог α`, `Эмпирическое α = 0.050`, `Мощность = 0.997`) | legend_1 — 99 % внутри axes_1, поверх 6 столбцов (`patch_3..5`, `patch_7..9`) и линий ожиданий (`line2d_14/15`); legend_2 — внутри axes_2 поверх столбцов (`patch_24/25`); legend_3 — внутри axes_3 | `ax_counts.legend(...)` → под оси (ncol=2); `ax_relative.legend(...)` → под оси (ncol=2); legend_3 — яч. 34 |
| 6 | 02-17 | 83 `wSztvHafQ2z0`, `ax_kde.legend()` | legend_1: 4 (`Контроль`, `Тест`, `Медиана контроль`, `Медиана тест`); legend_2: 5 (`α = 0.050`, `Мощность = 0.830` / `0.800`) | внутри осей | `ax_kde.legend(...)` → под оси (ncol=2); p-value — яч. 34 |
| 7 | 02-18 | 91 `Cqjv9hNrZXpa`, `ax_dist.legend()` | legend_1: 4 (`Контроль`, `Тест`, `ДИ контроля`, `ДИ теста`); legend_2: 5 (`α = 0.060`, `Мощность = 0.854` / `α = 0.037`, `Мощность = 0.670`) | внутри осей | `ax_dist.legend(...)` → под оси (ncol=2); p-value — яч. 34 |
| 8 | 02-20 | 111 `c100`, `ax.legend()` | legend_1: 2 (`Фактическая ошибка I рода`, `Заявленная α = 0.05`) | внутри axes_1 | `ax.legend(...)` → **под оси** (ncol=2, frameon=False) + `plt.tight_layout()` — так aspect не растёт (см. §3.6: остаётся `text`) |
| 9 | 16-7 | 42 `l16-fisher-region` | легенды нет | — | не трогать |
| 10 | 16-10 | 65 `gen048` → `plot_funnel` в яч. 63 `gen046`, `ax.legend(fontsize=10)` | legend_1/2/3 по 4: `Не опубликовано`, `Опубликовано`, `Мета-оценка …`, `Простое среднее …` (`-0.001/-0.007`, `0.013/0.041`, `0.019/0.126`) | внутри axes_1/2/3 | `ax.legend(...)` в `plot_funnel` → под оси (ncol=2, frameon=False); меняет и interact-кадры `gen046__publish_rate__*` |
| 11 | 16-13 | 72 `b10d-estimate` | legend_1: 5 | **уже вне осей** (VIS-17: `bbox_to_anchor=(1.01, 1.0)`) | не трогать |
| 12 | 16-15 | 81 `b10d-funnel`, `axes[1].legend(fontsize=10)` | legend_1: 4 (`p &lt; 1%`, `1% &lt; p &lt; 5%`, `5% &lt; p &lt; 10%`, `p &gt; 10%`) | внутри axes_1 (правый субплот) поверх областей значимости (`patch_8..11`) | `axes[1].legend(loc='upper left', bbox_to_anchor=(1.01, 1.0), frameon=False, borderaxespad=0.0)` — **справа от осей** (как 16-13); `plt.tight_layout()`; **aspect не должен упасть ниже 2,4697** (иначе hero→text) |
| — | 02-6, 02-7 | `c15`, `c18` | легенды нет | — | не трогать |

Общий помощник `plot_pvalue_cdf` определён в ячейке 34 (`6Ef-yx3Tjbls`, строка `ax.legend(fontsize=10)`); его зовут
ячейки 57, 65, 75, 83, 91 (слайды 02-13/14/16/17/18) и вне слайдов — 101 (`ccHNAKI-eeR2`; после правки перегенерируется
тоже). `plot_error_distributions` и `calculate_and_plot_mde` — там же (яч. 34), их зовут ячейки 38 и 44; `interact`
по `delta` в яч. 34 даёт кадры `c34__delta__*` (перегенерируются).

### 2.4. План занятия (ячейка 0)

- `1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb`, ячейка 0
  (без `metadata.id`, ключ слоя `#0`), `slideshow: slide`; текст: `# 02. Введение в тестирование гипотез и дизайн A/B`,
  `**План занятия**`, нумерованный список 1–6 (с хвостами после двоеточий у пп. 1, 3, 4, 6).
- `…/16. Мета-анализ AB тестов/lecture.ipynb`, ячейка 0 (id `gen000`), список 1–7 (хвосты у пп. 1, 3, 5, 7).
- Layout слайда 0 в обеих колодах — `title` (единственная ATX-markdown ячейка, без фигур): условие
  `_deck_layout` (`not fig_idx and len(md_idx)==1 and _is_atx`) от длины текста не зависит; `section` слайда 0 —
  H1 (`02. Введение…` / `16. Мета-анализ A/B-тестов`), не меняется; `title` не меняется.

### 2.5. Пины, которые сломаются (полный каскад — §6)

Ключевые: `test_VIS19.py` (17 переменных, шкала 56/40/32/20/20, `body_h 851,6`, `.katex`=контекст, title=center,
`SHRUNK_OK`, герои/layouts, ADR-пины 15/8); `test_VIS09b.py` (`_slide_tokens` 56/40/32, `SLIDE_VAR_MAP` 17,
пороги hero 18,28/9,87); `test_VIS09c/09d/09e/09f` (851,6, полы 28/24/20, `SHRINK_VARS` с lead, `SHRUNK_OK`,
`VIS09F_NB_SHA`); `test_VIS135/136` (56/32, `n+8/n+4`); `test_VIS11` (ADR 0047 D8/0034 D3.1 — 17 переменных,
851,6, 1824, `SLIDE_HERO_BODY_H = 851.6`); `test_VIS16` (`'ревизия 12'`, totals, пороги); `test_VIS17`
(`aspect_non_d3.static == 145`, `interact == 375`, ADR 14, байт-равенство ADR 0034/0048); `test_VIS18`
(458 строк, `VIS-17` предпоследний, `FROZEN`); `test_VIS20` (`каркас VIS-19 не менялся BASE..HEAD`, байт-равенство
фигур BASE, `SHRUNK_OK`); `test_AI_core_untouched` (sha source ячеек, приоритет слоёв); `allowlist_registry.py`
(блок VIS-22, `FROZEN`), `test_ENV01.py` (ALLOWED_RX +4 → 462); `tests/README.md`, `env/README.md`.

---

## 3. Решения (что именно сделать)

### 3.1. Т.1 — Числа: шкала, единый кегль, полы autoShrink, fill

**`design/tokens.json` → `slide`** (после):

```json
"slide": {
  "canvas": {"w": 1920, "h": 1080, "pad": 48, "min_width": 1280},
  "font": {"title": 48, "body": 32, "caption": 20, "min": 20},
  "hero": {"max_text_chars": 280, "min_aspect": 1.2},
  "layout": {"columns_max": 2},
  "footer": {"height": 44, "gap": 12},
  "figure": {"text_height": 55},
  "fill": {"min_ratio": 0.5}
}
```

- **Заголовок 48** (было 56): «чуть поменьше»; при 1280×720 (k = 0,667) это 32,0 px; отношение к телу 48/32 = 1,5 —
  иерархия «заголовок > текст» видна и на сжатых слайдах (полы 28 > 20).
- **Единый кегль тела 32**: `font.lead` **удаляется** (не «равен body», а отдельного токена нет — иначе появится
  второй источник правды). Всё содержание `.deck-canvas` — `var(--slide-font-body)`: `p, li, td, th, strong, em,
  h1–h6` (в теле), `code` (включая inline), `pre, .stream, .output, .error`, `.deck-lead` нет. Хром (не содержание):
  `.deck-footer` (block-label, номер, точки), кнопки `.deck-controls`, `.deck-overflow`, `.deck-draft`, `.deck-error`
  → `var(--slide-font-caption)` (20 = N); `.deck-narrow` (сообщение вне холста) → `var(--slide-font-body)`.
  Кеглей содержания только два: заголовок `--slide-font-title` и всё тело `--slide-font-body`.
- **`caption` 20 = N = min** (без изменений): это кегль хрома (футер/кнопки/индикатор), не содержательного текста.
- **`layout.measure_chars` удаляется** (см. Т.3).
- **`footer.height 44`, `footer.gap 12`** — значения без изменений; меняется роль (строка навигации, Т.2).
- **17 → 15 переменных `--slide-*`**: удалены `--slide-font-lead` и `--slide-layout-measure-chars`;
  `design/build_tokens.py::SLIDE_VARS` — без строк `(("font","lead"), …)` и `(("layout","measure_chars"), …)`;
  блок `@tokens:slide` в `env/css/app.css` перегенерировать `python design/build_tokens.py` (идемпотентно).
- **autoShrink:** `SHRINK_STEP = 4`; `SHRINK_VARS = ['--slide-font-title', '--slide-font-body']`; полы:
  title `min + 2·SHRINK_STEP` = **28**, body `min` = **20**; caption не уменьшается. Лестница (title/body):
  48/32 → 44/28 → 40/24 → 36/20 → 32/20 → 28/20 (максимум 5 шагов); на каждом шаге `title > body` строго,
  `title ≥ N+8`, `body ≥ N`; caption (20) не уменьшается. Формулы полов в `deck.js` — в обеих точках
  (расчёт `steps` и присвоение `value`), как сейчас.
- **`.katex`:** база `.deck-canvas .katex { font-size: var(--slide-font-body) }` остаётся; scoped-правила
  «title-раскладка → lead», «h1–h3 → title», «h4–h6 → lead» **удаляются** (в теле везде body, в т.ч. в заголовках
  h1–h6 тела); остаётся только `.deck-title … .katex → var(--slide-font-title)`. `.mtight` — без правок.
- **`fill.min_ratio`: 0,7 → 0,5.** Причина (в ADR 0048 и 0047 D8): после снятия `70ch` (Т.3) строки стали длиннее,
  высотная заполненность текстовых слайдов закономерно упала (оценка по переносу: 02-1 ≈ 0,85→0,65; 02-12 ≈ 0,74→0,55;
  16-11 ≈ 0,88→0,63; 16-9 ≈ 0,94→0,58; 02-2/3/15/19/21, 16-2/4/5/6/8/14 — около 0,55–0,70). Порог 0,70 калиброван под
  колонку 70ch и после правила 4 заказчика («полные строки») перестал означать «наполовину пустой». Правило 3
  заказчика буквально: «не должны быть … наполовину пустыми» → порог **0,5** («заполнено не меньше половины тела»).
  Метрика не меняется: `fill = (max_i(child_i.offsetTop + child_i.offsetHeight) − min_i(child_i.offsetTop)) /
  body.clientHeight` по непустым `.deck-cell`; `title` в fill не входит. `FILL_BASELINE` — по-прежнему измеренный
  реестр долга; ожидается ∅ (минимум замера — в отчёт). Если измеренный минимум < 0,5 — записать слайд в
  `FILL_BASELINE` и в отчёт (не понижать порог повторно).

### 3.2. Т.2 — Футер = строка навигации (в одной строке со стрелками)

**DOM (env/js/deck.js):**
- `buildLayer()` по-прежнему создаёт `.deck-controls` (кнопки `.deck-prev`, `.deck-next`, `#deck-to-read` — id,
  обработчики, подписи/`title` не меняются), но **не** делает `layer.appendChild(controls)`.
- `renderSlide()` в конце собирает `.deck-footer` (как сейчас: `.deck-block` = `slide.section`, `.deck-progress` =
  `.deck-dots` ровно M точек + текущая `.deck-dot-current`/`aria-current="step"` + `.deck-num` «N / M») и
  **добавляет в него `.deck-controls`**: `if (controls) footer.appendChild(controls);` после `footer.appendChild(progress);`
  (узел один и тот же, переносится между рендерами; `canvas.textContent = ''` в начале рендера его лишь отсоединяет).
- Футер по-прежнему последний ребёнок `.deck-canvas` (после `.deck-body`), в `.deck-body` не входит; `contentOverflow()`,
  `autoShrink()`, `fit()`, `showLayoutError()`, `savedSlide`, переходы, URL — без изменений. `.deck-draft`/`.deck-error`
  остаются в `.deck-layer` (fixed). На `deck-too-narrow` (`.deck-stage {display:none}`) кнопки скрыты вместе с
  холстом — переключение в чтение остаётся кнопкой `#btn-slides`; это осознанное следствие, зафиксировать в ADR/README.

**CSS (env/css/app.css, блок `@slide`):**
- `.deck-footer` — без изменений сетки: `display: grid; grid-template-columns: 1fr auto 1fr; align-items: center;
  height: var(--slide-footer-height); margin-top: var(--slide-footer-gap); border-top: 1px solid var(--border);
  font-size: var(--slide-font-caption); line-height: 1; text-align: left`. `.deck-block` — колонка 1 (ellipsis как
  сейчас), `.deck-progress` — колонка 2 (dots + num по центру строки).
- `.deck-controls` **больше не fixed**: `grid-column: 3; justify-self: end; display: flex; align-items: center;
  gap: 0.5em; height: 100%; z-index` не нужен. Кнопки: `font: inherit; font-size: var(--slide-font-caption);
  color: var(--text); background: var(--bg); border: 1px solid var(--border); border-radius: 6px; padding: 0 0.7em;
  height: 100%; box-sizing: border-box; line-height: 1; cursor: pointer; white-space: nowrap` (hover — как сейчас).
  Вне слайдового блока правил `.deck-controls` нет — old-блок 438–455 переписать внутри `@slide`.
- Строка навигации живёт внутри холста в координатах холста: на 1280×720 (k = 0,667) кнопки 44 холста = 29,3 CSS px
  (≥ 24 px — цель нажатия), текст кнопок 20 холста = 13,3 px = N·k; на 1920×1080 — 44 px/20 px. И это необходимо
  технически: все тексты внутри `.deck-canvas` входят в `minNonScript` замера (≥ N·k), поэтому кегль кнопок —
  `var(--slide-font-caption)` (20), а не 16.
- Холст: `.deck-canvas` padding 48 остаётся; `body_h = 1080 − 2·48 − 48·1.15 − 48/4 − 44 − 12 = **860,8**`
  (заголовок 55,2; gap заголовка 12; футер 44; отступ футера 12). `env/build.py::SLIDE_HERO_BODY_H = 860.8`
  (формула и комментарий по токенам), hero-слот `slot_w = min(1824, 0,65·860,8·aspect) = min(1824, 559,52·aspect)`.
  `body.clientHeight` замер ≈ 861.

**Ожидаемая геометрия строки (холст, 1920):** футер занимает y = 1080 − 48 − 44 = 988 … 1032; блок-подпись слева
(x = 48), прогресс по центру, кнопки справа (до x = 1872). Вертикальные центры `.deck-block`, `.deck-progress`,
`.deck-num`, `.deck-controls` совпадают (grid `align-items: center`), допуск замера 1 CSS px (в координатах холста —
1/k). Пересечения блок-подписи/прогресса/кнопок нет: колонки сетки; длинная подпись обрезается ellipsis в своей
колонке (не залезает на прогресс).

### 3.3. Т.3 — Полная ширина строк

- Удалить правило `.deck-canvas[data-layout="text"] .deck-body .markdown { max-width: calc(var(--slide-layout-measure-chars) * 1ch); }`
  (строки 338–340). Никакого `max-width`/`ch`-ограничения у текста слайда нет.
- Удалить токен `layout.measure_chars`, переменную `--slide-layout-measure-chars`, ключ `measure_chars` из
  `env/build.py::SLIDE_LIMIT_DEFAULTS` и `_slide_limits()` (в `_deck_layout` он не используется).
- `.deck-body` — flex column, `align-items` по умолчанию `stretch`: `.deck-cell` и `.deck-body .markdown` тянутся
  на всю ширину тела (1824). В `columns` — ширина колонки сетки; в `title` — `.deck-body` растянут (Т.4).
  Переносы слов/строк не ломаются: `.markdown` без `white-space: nowrap`; `table`/`pre` — как сейчас (скролл при
  необходимости не запрещён; горизонтального скролла холста быть не должно — проверяется).

### 3.4. Т.4 — `title`-раскладка: левый край (план занятия и все title-слайды)

`.deck-canvas[data-layout="title"]` теряет горизонтальное центрирование (вертикальное центрирование остаётся,
чтобы титул/план оставались титульным слайдом):

```css
.deck-canvas[data-layout="title"] { text-align: left; }                       /* было align-items:center; text-align:center */
.deck-canvas[data-layout="title"] .deck-title { margin-top: auto; }
.deck-canvas[data-layout="title"] .deck-body {
  flex: 0 1 auto; margin-bottom: auto; container-type: normal; text-align: left;
}
.deck-canvas[data-layout="title"] .deck-footer { text-align: left; }
```

Удалить: `.deck-canvas[data-layout="title"] .markdown, .deck-canvas[data-layout="title"] .deck-title { text-align: center }`
и `.deck-canvas[data-layout="title"] p, .deck-canvas[data-layout="title"] li { font-size: var(--slide-font-lead) }`.
`align-items: center` у `.deck-canvas[data-layout="title"]` и `.deck-body` убрать (иначе `.deck-title`/`.deck-body`
сжимаются по контенту и центрируются по горизонтали). Проверяются все title-слайды всех 24 колод (CSS один для
всех): 02 — `l02[0]`; 16 — `l16[0]`, `l16[12]` (разделитель «Пример: корпус A/B-тестов компании»); в `auto`-колодах
title-раскладка тоже станет левой — это ожидаемо (правило 12 заказчика: обязательное левое выравнивание).
`fill` для `title` исключён (как и было).

### 3.5. Т.5 — План занятия 02-0 и 16-0: точные новые тексты

Правило: **пункт плана = короткое название темы** (как заголовок раздела); пояснения после двоеточия/тире,
примеры в скобках и уточняющие придаточные снимаются: они дублируют содержание следующих слайдов и блок-планы
VIS-20. Нумерация, `**План занятия**`, H1-заголовок и порядок пунктов сохраняются; перечисления тем, которые и
составляют название (16-6), остаются; «Пример: корпус A/B-тестов компании» — имя раздела (H2 колоды), двоеточие
часть названия. Тексты — дословно (точка в конце, как в исходнике):

**02, ячейка 0 (`#0`) — новый source (целиком):**

```markdown
# 02. Введение в тестирование гипотез и дизайн A/B

**План занятия**

1. Идеальное тестирование и рандомизированные эксперименты.
2. Пайплайн тестирования гипотез и виды тестов.
3. Формализация.
4. Статистические критерии.
5. Проверка критерия и распределение p-value.
6. Основные проблемы.
```

**16, ячейка 0 (`gen000`) — новый source (целиком):**

```markdown
# 16. Мета-анализ A/B-тестов

**План занятия**

1. Что такое мета-анализ.
2. Модели фиксированных и случайных эффектов.
3. Методы для бинарных и непрерывных исходов.
4. Мета-регрессия.
5. Синтез значимостей.
6. Лесной и воронкообразный графики, публикационное смещение.
7. Пример: корпус A/B-тестов компании.
```

- Что снято (было → стало): 02-1 «…: почему A/B-тест даёт причинно-следственный вывод и какие у него ограничения»;
  02-3 «: гипотезы, метрики, ошибки 1 и 2 рода, MDE и размер выборки»; 02-4 «: $z$, $t$, $\chi^2$, Манн–Уитни,
  бутстреп»; 02-6 «: подглядывание, нарушения рандомизации, SRM, A/A/B-тесты»; 16-1 «, его сильные стороны и
  ограничения»; 16-3 «(Мантель — Хензель, разность средних)»; 16-5 «: методы Фишера, Стоуффера и HMP»;
  16-7 « — τ², интервал предсказания и приор для нового теста». Пункты 02-2, 02-5, 16-2, 16-4, 16-6 не меняются.
- Смысл сохранён: каждый пункт называет тему блока/раздела; детали живут в блок-планах VIS-20 и на слайдах.
  Формулы в 02-4 сняты вместе с хвостом (`$z$…` есть на слайдах 13–18); латинский термин «p-value» остаётся
  (02-5) — новых латинских слов нет; новых чисел нет (нумерация — маркдаун-список, не текст).
- `text_chars` (build._text_chars): 02-0 `504 → 282`, 16-0 `458 → 300` (ре-бейзлайн ожиданий, `_text_chars` не
  меняется). `metadata`/`slideshow` ячеек 0, H1-строки, `section`, `title`, число слайдов (22/16, 512/502) — без
  изменений. Правка — только `source` этих двух ячеек (JSON-моделью, UTF-8, LF, как в ноутбуке).
- **Слой ядра:** `tests/test_AI_core_untouched.py` — новая запись `PINNED_EDITS_VIS22` (см. §6): для 02 — ячейка
  `#0` (без id) с sha256 нового source; для 16 — `gen000`. Существующие слои (VIS09C/VIS08A/VIS09F/VIS20/ENV43)
  не переписывать; VIS-22-слой имеет приоритет над ними для перечисленных в §6 ячеек (по образцу VIS-20).

### 3.6. Т.6 — Легенды фигур 02/16: вынести за оси, метки и данные не менять

**Требование:** у каждой фигуры, показанной на слайдах 02 и 16 (таблица §2.3, 14 фигурных ячеек; light и dark),
**каждая** группа `<g id="legend_*">` лежит **вне всех областей осей** (`<clipPath><rect>` — область данных) и
внутри viewBox; легенда не накрывает никакой текст (заголовки/подписи осей/тики); однострочные тексты не налезают
друг на друга. Легенды **не удаляются и не переписываются**: тот же набор меток, те же handles/цвета/стили, те же
подписи с числами (числа — из вывода ячейки, не набирать руками). «Вынести наружу» = сменить только размещение
(`bbox_to_anchor`/`loc`/`ncol`/`frameon`, при необходимости `tight_layout`/`figsize`).

**Правки (ячейки ноутбуков 02/16; строки — по тексту, индексы не важны):**
- 02, яч. 34 `6Ef-yx3Tjbls` (три функции-помощника):
  - `plot_error_distributions`: `plt.legend(loc='upper right')` → легенда под осями (`loc='upper center',
    bbox_to_anchor=(0.5, -0.16), ncol=3, frameon=False, borderaxespad=0.0`); добавить `plt.tight_layout()` перед `plt.show()`;
  - `calculate_and_plot_mde`: `plt.legend()` → под осями (ncol=3, frameon=False), `plt.tight_layout()`;
  - `plot_pvalue_cdf`: `ax.legend(fontsize=10)` → `ax.legend(fontsize=10, loc='upper center',
    bbox_to_anchor=(0.5, -0.22), ncol=2, frameon=False, borderaxespad=0.0)` (подпись оси x остаётся над легендой;
    точные координаты — по замеру, лишь бы вне осей и без налезаний).
- 02, яч. 57 `uDE0R3oOeeMP`: `ax_metrics.legend()` → под оси (ncol=2, frameon=False, borderaxespad=0.0);
- 02, яч. 65 `iGIwYXzdEJtL`: `ax_metrics.legend()` → под оси (ncol=2);
- 02, яч. 75 `JNAjYPDtFpqr`: `ax_counts.legend()` и `ax_relative.legend()` → под свои оси (ncol=2; у counts 4 входа —
  2×2, у relative 2 входа — 1×2); третий субплот — через `plot_pvalue_cdf` (яч. 34);
- 02, яч. 83 `wSztvHafQ2z0`: `ax_kde.legend()` → под оси (ncol=2);
- 02, яч. 91 `Cqjv9hNrZXpa`: `ax_dist.legend()` → под оси (ncol=2);
- 02, яч. 111 `c100`: `ax.legend()` → **под оси** (ncol=2, frameon=False, borderaxespad=0.0) + `plt.tight_layout()` —
  aspect при этом не растёт (см. ниже: c100 остаётся `text`);
- 16, яч. 63 `gen046` (`plot_funnel`): `ax.legend(fontsize=10)` → под оси (ncol=2, frameon=False) — влияет на
  `gen048` (слайд 16-10) и на interact-кадры `gen046__publish_rate__*`;
- 16, яч. 81 `b10d-funnel`: `axes[1].legend(fontsize=10)` → `axes[1].legend(fontsize=10, loc='upper left',
  bbox_to_anchor=(1.01, 1.0), frameon=False, borderaxespad=0.0)` — **справа** от осей (как 16-13), `plt.tight_layout()`.
- Не трогать: `c15` (яч. 18), `c18` (яч. 22), `l16-fisher-region` (яч. 42) — легенд нет; `b10d-estimate` (яч. 72) —
  уже вне осей (VIS-17); `course_viz/**`, `figures/runner.py`, `figures/build.py`, `figures/restyle*.py`.
- Вне слайдов: `l02-peeking-pvalue` (яч. 107), `c76` (яч. 86), `gen012/gen014/gen026/gen042` (16) — не на слайдах,
  не править. `ccHNAKI-eeR2` (яч. 101) перегенерируется сам (зовёт `plot_pvalue_cdf`).

**Почему c100 — под оси, а b10d-funnel — справа:** `bbox_inches='tight'` при сохранении SVG меняет viewBox, а
значит и `aspect` → `_deck_layout` пересчитывает hero по порогу кегля:
`slot_w = min(1824, 559,52·aspect)`, `font_ok: min_font·slot_w/900 ≥ 20`; при `min_font ≈ 13,026` это
`aspect ≥ 2,4697` (при 13,52 — 2,3795); cap `1824` достигается при `aspect ≥ 3,2599`. Отсюда:
- `c100`: `text_chars = 277 ≤ 280`; при росте aspect до ≥ 2,4697 слайд 20 стал бы `hero` (сейчас aspect 2,2863 →
  слот 1279,2 → кегль 18,51 < 20 → `text`). Легенда **под осями** уменьшает/не увеличивает aspect → слайд остаётся `text`,
  набор раскладок не меняется.
- `b10d-funnel`: `text_chars = 212 ≤ 280`, aspect 2,5351 → слот 1418,4 → кегль 20,53 ≥ 20 (запас всего 2,7 %).
  Легенда **справа** увеличивает (не уменьшает) aspect → hero сохраняется. Если сделать её снизу — aspect упадёт
  ниже 2,4697 и слайд станет `text` (потеря героя) — запрещено.
- `gen048` (aspect 3,7892, cap 1824) — hero при любом разумном размещении легенды (порог 2,4697); `l02[6]` и
  `l02[7]` не трогаются. Итог: **ожидаемые герои — те же 4** (`l02[6] c15`, `l02[7] c18`, `l16[10] gen048`,
  `l16[15] b10d-funnel`), **layouts 194/38/266/4**. Окончательно — по замеру манифеста/сборки (см. Т.7).

**Перевыгонка:** только `02` и `16` (Docker `course-tests`, `python figures/build.py --lesson 02` / `--lesson 16`,
затем `--verify`): обновляются SVG (light+dark), `figures/l02/manifest.json`, `figures/l16/manifest.json`
(`*_sha256`, `aspect`?, `min_font`?, `notebook_sha256`, `cache_key`, interact-кадры `c34__delta__*` в l02 и
`gen046__publish_rate__*` в l16), outputs фигурных ячеек в ноутбуках (PNG-выводы перевыполнены; `execution_count`
— как в VIS-17), `figures/viz/preview.html` и `reports/viz-figures.json` пересобрать (как в VIS-17; `after=VIS-22`,
fingerprint == пересчёту, totals/`violations` — по факту). Манифесты руками не править. `reports/viz-figures.json`
контролируется slow-набором (`python -m pytest tests/test_VIZ_figures.py -m slow -q`, окружение роли).
**Данные/статистика не меняются**: те же `seed`, те же массивы, те же подписи; меняется только геометрия легенд.

### 3.7. Т.7 — Пересчёт фактов (после реализации и перевыгонки; числа — из сборки и Chrome-замера)

1. `body_h = 860,8` (= `SLIDE_HERO_BODY_H`), hero-слот `min(1824, 559,52·aspect)`; `SLIDE_LIMIT_DEFAULTS`/
   `_slide_limits` — title_font 48, без `measure_chars`.
2. Аспекты/`min_font` 14 фигурных ячеек 02/16 — из новых манифестов; пересчёт `_deck_layout` по всем 24 колодам
   (`_recompute_layouts`) == данные; **ожидаемо** layouts 194/38/266/4, герои 4 (список выше), `GRID_SLIDES`
   `{'l02': {14, 17, 18}, 'l16': ∅}`; `l16[13]` text; если замер даёт другое — зафиксировать факт в тесте и
   объяснить в отчёте (причина — aspect), не подгонять.
3. Chrome-замер 02/16 (38 слайдов, 1280×900; плюс 1280×720 и 1920×1080 для строки навигации):
   `fill` (порог 0,5) — `FILL_BASELINE = ∅` ожидается, минимум в отчёт; `SHRUNK_OK` — измеренный (до правки
   `l02 {13}`; после — по замеру; если 02-13 перестал сжиматься — `SHRUNK_OK = ∅`, тесты VIS-135/136 переориентировать
   на фактически сжимаемый слайд/синтетику, не ослабляя); `over = ∅`; `contentBottom ≤ body.clientHeight+1`;
   без горизонтального скролла; `minNonScript ≥ N·k` (хром-текст = 20 = N); `TITLE_ONLY/IMAGE_ONLY/FIGURE_TEXT_DEBT = ∅`.
   `body.clientWidth = 1824`; `body.clientHeight ≈ 861`.
4. `text_chars`: 02-0 = 282, 16-0 = 300; остальные `text_chars` не меняются; `reading` 512 / `deck` 502, 22/16,
   число ячеек 127/85, помеченных 53/36, `section`-блоки 6/5 — без изменений.
5. `VIS09F_NB_SHA['02']`, `['16']` — новые sha256 файлов ноутбуков после перевыгонки; `tool_sha256` 24 манифестов =
   `732dc7b6…1458` (не менялся); `aspect_non_d3.static`/`aspect_non_d3.interact`, `violations`, `totals`,
   `fingerprint` отчёта — по факту; `figures/viz/preview.html` == `render()` (VIS-171/173).
6. `tests/fixtures/viz-figures-pilot-baseline.json` — только если измеритель пилота (l06/l07/l09) даст иное;
   их фигуры не перевыгоняются, ожидается без изменений.

### 3.8. Т.8 — Документация

- **ADR 0048** (`docs/decisions/0048-slide-rules.md`): дополнение «VIS-22 (2026-12-21)» — числа и правила:
  заголовок 48, единый кегль тела 32 (lead удалён), caption 20 = N, 15 переменных, `measure_chars` удалён,
  футер = строка навигации (block-label слева, dots+номер по центру, `.deck-controls` справа в той же строке
  внутри `.deck-canvas`), `body_h = 860,8`, слот `min(1824, 0,65·860,8·aspect)`, `fill.min_ratio = 0,5` (почему),
  `title`-раскладка left, план 02-0/16-0 (точные списки, `text_chars` 282/300), легенды фигур 02/16 вне осей.
  Обновить таблицу «правило → токен → инвариант → тест» (VIS-177…182) и строку чисел; **исторические факты
  VIS-19/20 сохранить как исторические**.
- **ADR 0047** (`0047-visual-language.md`): шапка «ревизия **15**»; D8 переписать под новые числа: шкала
  `font.title 48 / body 32 / caption 20 / min 20`, «15 переменных», `body_h = 860,8`, слот
  `slot_w = min(1824, 0,65·body_h·aspect)` (cap при aspect ≥ 3,2599, порог hero-кегля при 13,026 — aspect ≥ 2,4697),
  полы autoShrink 28/20, «нет lead», «нет measure», `.katex = var(--slide-font-body)` (scoped-правила удалены,
  `.deck-title .katex` = title), footer-строка навигации, title left, fill 0,5; история — строка 15
  (D8, VIS-22); «Инварианты» — строка `VIS-22: ADR — принято (ревизия 15), D1–D8`; старые значения (56/40/32, 17,
  851,6, 3,296, 0,6, 0,7 и т.п.) — только как исторические или убрать из D8.
- **ADR 0034** (`0034-lecture-environment.md`): D3.1 — ревизия **9**: `body_h = 860,8`, layouts 194/38/266/4,
  герои 4 (список), `512/502`, `22/16`, `53/36`, `l08[18]` text, `section` 6/5, футер = строка навигации;
  старые факты — только как исторические; история ревизий — строка 9.
- `env/README.md` — блок слайдов: шкала 48/32/20/20, 15 переменных, футер-строка навигации, полная ширина, title
  left, fill 0,5, легенды наружу (VIS-22).
- `tests/README.md` — строка `tests/test_VIS22.py` (VIS-177…182) и лёгкий контур VIS-22.
- `tests/_facts.py` — без изменений (читает ревизии/итоги динамически); `tests/allowlist_registry.py` — блок VIS-22
  (4 строки) **перед** блоком VIS-18 (после VIS-17), `FROZEN` исключает и VIS-22; `tests/test_ENV01.py` — те же
  4 строки в том же месте; итого 462 уникальных строки.

---

## 4. Границы

**Разрешённые пути (и только они):**
`specs/VIS-22.md`; `design/tokens.json` (`slide.*`), `design/build_tokens.py`; `env/css/app.css`;
`env/js/deck.js`; `env/build.py`; `env/README.md`; `docs/decisions/0048-slide-rules.md`,
`docs/decisions/0047-visual-language.md`, `docs/decisions/0034-lecture-environment.md`;
`1. Дизайн и анализ экспериментов/02. …/lecture.ipynb` (яч. 0, 34, 57, 65, 75, 83, 91, 111 (+ outputs фигурных
ячеек при перевыгонке)); `…/16. …/lecture.ipynb` (яч. 0, 63, 81 (+ outputs)); `figures/l02/**`, `figures/l16/**`
(перевыгонка: SVG, interact-кадры, manifest.json); `figures/viz/preview.html`; `reports/viz-figures.json`;
`tests/test_VIS22.py`; `tests/allowlist_registry.py`; `tests/test_ENV01.py`; `tests/test_AI_core_untouched.py`;
`tests/test_VIS18.py`; `tests/README.md`; ре-бейзлайн-тесты: `tests/test_VIS19.py`, `tests/test_VIS20.py`,
`tests/test_VIS09b.py`, `tests/test_VIS09c.py`, `tests/test_VIS09d.py`, `tests/test_VIS09e.py`, `tests/test_VIS09f.py`,
`tests/test_VIS135.py`, `tests/test_VIS136.py`, `tests/test_VIS15.py`, `tests/test_VIS16.py`, `tests/test_VIS11.py`,
`tests/test_VIS17.py`, `tests/test_VIS01.py`/`test_VIS09a.py` (только если маркер ревизии), `tests/test_VIS13.py`
(если пины отчёта), `tests/test_ENV58.py`/`test_ENV29c.py` (только если динамические sha/итоги не сходятся — они
читают `_facts`, обычно без правок); `reports/coder-VIS-22.md`, `reports/tester-VIS-22.md`,
`reports/reviewer-VIS-22.md`, `reports/cycles/VIS-22-*.json`; `site_out/vis22-shots/**` (скриншоты, ignored).

**Запрещено:** `course_viz/**`; `figures/runner.py`, `figures/build.py`, `figures/restyle*.py`, `figures/palette.py`
(TOOL_FILES); `env/js/render.js`, `env/js/read.js`, `site/**`; `specs/VIS-19.md`, `specs/VIS-20.md` и прочие
спеки; ноутбуки, кроме 02/16 (03/07/12/15 и П1–П2 — ядро; 06/10/17 — VIS-17; 01/08/15/П3 — VIS-21; 08b/c/d);
`metadata.slideshow` 02/16; `data/`; `docs/PROGRESS.md` и `IMPROVEMENT-BACKLOG.md` (учёт формана); `research/`,
`docs/design/voice-defense*`; тесты-стражи VIS-01/02b/03/05/06 в части, не названной §6; удаление/ослабление
проверок и детекторов; git-операции (worktree/prune/gc/stash/checkout/reset), установка пакетов; Docker-тесты
и `site/build_site.py` — архитектором; перед браузерными прогонами — проверка чужих `python -m http.server 8010`
(8765 не трогать).

---

## 5. Инварианты (VIS-177…VIS-182; VIS-174…176 — VIS-21, не трогать; VIS-177+ свободны)

Тест — `tests/test_VIS22.py`; переиспользовать детекторы `test_VIS19.py`/`test_VIS17.py` (`svg_geometry`,
`geometry_problems`) и `tests/test_ENV26.py` (Chrome, 1280×900; отдельные прогоны 1280×720 и 1920×1080). Общее
правило: **каждый инвариант имеет детектор-мутант** (испорченный факт/CSS/SVG/данные → красный), и ни один старый
инвариант не удаляется и не ослабляется (переносятся только ожидаемые значения).

**VIS-177 — единый кегль текста тела; заголовок 48 > тело 32.**
- Статика: `tokens.slide.font == {title:48, body:32, caption:20, min:20}`; нет `lead`; 15 переменных `--slide-*` ==
  токенам (нет `--slide-font-lead`, `--slide-layout-measure-chars`); каждое `font-size` блока `@slide` — `var(--slide-*)`
  и ≥ N; `.deck-canvas h1…h6`, `p, li, td, th`, `pre, code, .stream, .output, .error` → `var(--slide-font-body)`;
  `.deck-title …` → `var(--slide-font-title)` (line-height 1.15); `.deck-canvas .katex` → body, scoped-правила
  h1–h6/title-раскладки удалены, `.deck-title .katex` → title; `.deck-footer/.deck-controls` → caption;
  `SHRINK_VARS == ['--slide-font-title','--slide-font-body']`, полы 28/20, лестница 48/32→…→28/20, `title > body`
  на каждом шаге, caption не уменьшается.
- Браузер (02/16, 38 слайдов): для каждого видимого текстового узла внутри `.deck-body` (кроме `.mtight`/mathml)
  computed font-size == computed `--slide-font-body` холста (на несжатом слайде 32; на сжатом — сжатое значение;
  включая `strong`, inline `code`, `h1–h6` тела, `.katex` тела); для `.deck-title` — == `--slide-font-title` (48;
  сжатое — при autoShrink); на каждом слайде `titleSize > bodySize` строго (и в `title`-раскладке); `bodySize ≥ N·k`;
  `.mtight` в `[0.5·base, base)`; `minNonScript ≥ N·k`.
- Мутанты: заголовок = тело; тело 40 при 32; `.katex` h3 = 48 при 32; `font-size: 18px` литерал; возврат lead-scoped
  правила; caption в `SHRINK_VARS` → красные.

**VIS-178 — футер = строка навигации (block-label, dots+номер, стрелки — одна строка).**
- Статика: `renderSlide` кладёт `.deck-controls` в `.deck-footer` (`footer.appendChild(controls)`), футер — после
  тела в `.deck-canvas`, вне `.deck-body`; `buildLayer` не кладёт controls в `layer`; CSS: `.deck-controls` не
  `position: fixed` (grid-элемент колонки 3, `justify-self: end`, height 100 %), кнопки `var(--slide-font-caption)`,
  `height: 100%`, `white-space: nowrap`; `.deck-footer` grid `1fr auto 1fr`, height 44, margin-top 12, border-top;
  `_body_h` = `1080 − 2·48 − 48·1.15 − 48/4 − 44 − 12 = 860,8` == `SLIDE_HERO_BODY_H` (формула в build.py и CSS
  согласованы; `--slide-footer-height` 44, `--slide-footer-gap` 12).
- Браузер (38 слайдов, 1280×900; и 1280×720, 1920×1080 для строки): `.deck-controls` внутри `.deck-footer`;
  вертикальные центры `.deck-block`, `.deck-progress`, `.deck-num`, `.deck-controls` совпадают (|Δ| ≤ 1 CSS px);
  горизонтальных пересечений block/progress/controls (и `.deck-num` с `.deck-controls`) нет; футер ниже тела
  (`footer.offsetTop ≥ body.offsetTop + body.offsetHeight − 1`), его низ внутри полей холста
  (`footer.bottom ≤ canvas.height − pad + 1`); block = `section`, точек M, номер «N / M», текущая точка и
  `aria-current="step"` (VIS-160 сохранён); `over = ∅`, `indicator == false`; кнопки видны, `#deck-to-read` кликом
  переводит в чтение (VIS-36/35 без регресса), высота кнопки на 1280×720 ≥ 24 CSS px; на `title`-слайдах строка та же.
- Мутанты: controls вне футера/в `layer`; `position: fixed`; номер пересекает controls; block не по центру строки
  (Δ > 2 px); `body_h` не 860,8 → красные.

**VIS-179 — полная ширина строк (нет measure).**
- Статика: нет `measure_chars` в tokens/`_slide_limits`/`SLIDE_LIMIT_DEFAULTS`; нет `--slide-layout-measure-chars`;
  в блоке `@slide` нет `max-width` и единиц `ch` (вне комментариев); правило `[data-layout="text"] … .markdown
  { max-width … }` отсутствует.
- Браузер (02/16): у каждого `.deck-body .markdown` computed `max-width == 'none'`; ширина `.markdown` == ширине
  своего `.deck-cell` (±1 px) и в `text` == `body.clientWidth` (1824; ≥ 0,99); правый край текстового блока
  совпадает с правым краем тела (±1 px в координатах холста) — в т.ч. на 02-16; в `columns` ширина = колонка
  сетки; горизонтального скролла холста нет.
- Мутанты: вернуть `max-width: 70ch` / токен measure; сузить `.markdown` → красные.

**VIS-180 — план 02-0/16-0: лево, без «расписок», слой VIS-22.**
- Данные: `l02[0]` и `l16[0]` — layout `title`, title/section не изменены; source ячейки 0 (после снятия H1-строки)
  == эталону §3.5 (сравнение нормализованного текста построчно, включая пустые строки/порядок); список — ровно
  6 (02) / 7 (16) пунктов, нумерация 1..n, `**План занятия**` на месте; в пунктах нет `(`/`)`, нет двоеточий (кроме
  «Пример: корпус A/B-тестов компании»), длина пункта ≤ 60 знаков, каждый оканчивается точкой; `text_chars`
  (`build._text_chars`) = 282 / 300; `metadata`/`slideshow` ячеек 0 и H1 не изменены.
- Слой: `tests/test_AI_core_untouched.py::PINNED_EDITS_VIS22` содержит `('02', '#0')` и `('16', 'gen000')` с
  sha256 нового source; детектор: возврат старого текста/любая иная правка → красный; слои VIS09C/VIS20/VIS09F
  по счётчикам целы.
- Статика CSS: в блоке `@slide` нет `text-align: center/right` (ни одного правила); `.deck-canvas[data-layout="title"]`
  не содержит `align-items: center`/`text-align: center`; `p, li → lead` для title удалён.
- Браузер (02/16): на 02-0, 16-0 и 16-12 (`l16[12]`) computed `text-align` у `.deck-canvas`, `.deck-title`,
  `.deck-body`, `.markdown`, `p/li` — `left`/`start`; у `.deck-title` левый край == левому полю холста (48 ± 1 в
  координатах холста); на остальных 38 слайдах тоже нет `center` ни у одного текстового элемента.
- Мутанты: title снова center; пункт с хвостом после двоеточия; пропавший пункт; чужой sha слоя → красные.

**VIS-181 — легенды фигур 02/16 вне осей; данные и метки не искажены.**
- Геометрия SVG (light и dark, 14 фигурных ячеек §2.3; `test_VIS17.svg_geometry/geometry_problems`):
  для каждого `<g id="legend_*">` bbox не пересекает ни один прямоугольник осей (`clipPath rect`), легенда внутри
  viewBox, ни один не-легендный текст не пересекает bbox легенды, однострочные тексты не налезают, тексты внутри
  viewBox. У `c15`, `c18`, `l16-fisher-region` легенд нет (и не появилось).
- Сохранность легенд (анти-чит): число групп `legend_*` у каждой фигуры не меньше, чем до правки (E2t 1; 2GdB 1;
  uDE0 2; iGIw-1 2; iGIw-2 2; JNAj 3; wSztv-1/2 2; Cqjv-1/2 2; c100 1; gen048 3; b10d-estimate 1; b10d-funnel 1),
  и наборы подписей (нормализованный текст, `html.unescape`) равны эталонным — перечислить в тесте по факту
  текущего SVG (напр., χ²: `Ожидание (контроль)`, `Ожидание (тест)`, `Контроль (набл.)`, `Тест (набл.)`,
  `Контроль`, `Тест`, `A/A эксперимент`, `A/B эксперимент`, `Порог α`, `Эмпирическое α = 0.050`,
  `Мощность = 0.997`; c100: `Фактическая ошибка I рода`, `Заявленная α = 0.05`; funnel: `p < 1%`, `1% < p < 5%`,
  `5% < p < 10%`, `p > 10%`; gen048: `Не опубликовано`, `Опубликовано`, `Мета-оценка …`, `Простое среднее …`
  с теми же числами; и т.д.). Числа в подписях не изменились.
- Манифесты/сборка: sha256 SVG == манифесту (`_facts.figure_sha`), `min_font ≥ 13,0`, `aspect` совпадает с SVG
  (viewBox); `_recompute_layouts` по 24 колодам == данные; layouts 194/38/266/4, герои 4 (список §3.6) — по факту
  замера; `l16[13]` — `text`; `aspect_non_d3.static` — факт отчёта; отчёт `reports/viz-figures.json` свежий
  (`after`/`command` VIS-22, fingerprint == пересчёту, totals 203/197/6/35/400/25/1244/23 без изменений, если
  перевыгонка не изменила число кадров); `figures/viz/preview.html` == `render()`.
- Браузер (02/16, VIS-162/161 на новых фигурах): высота img == формуле (`min(55% body_h, body_w/aspect)`, hero 65cqh,
  сетка — ширина колонки, ±2 px/±2 %), `текст ≤ блок фигуры`, `fill ≥ 0,5` вне FILL_BASELINE (∅), `over = ∅`,
  `SHRUNK_OK` — измеренный, `minNonScript ≥ N·k`; 02-16 и 16-15 — скриншоты в `site_out/vis22-shots/` (light+dark,
  как минимум χ², funnel, gen048, t-test-2), в отчёт — фактическая сверка.
- Детекторы: старый SVG χ² (`git show HEAD:figures/l02/JNAjYPDtFpqr-light.svg`) даёт «legend_1/2 внутри осей» →
  красный; мутант нового SVG (сдвинуть легенду внутрь осей / удалить легенду / сменить подпись / сузить viewBox) →
  красный; `_deck_layout`-мутант (aspect ниже 2,4697 у funnel) → hero теряется, ловится сверкой.

**VIS-182 — каскад, границы, неослабление, ADR.**
- Ре-бейзлайн §6 выполнен: перечисленные файлы/узлы изменены ровно под новые числа; ни одна проверка/детектор не
  удалены и не ослаблены (перенос ожиданий — да, снятие asserts — нет; мутанты остаются красными); VIS-1…176
  зелёные на новом дереве (кроме сознательно пере-бейзлайненных ожиданий §6).
- ADR: `0047` ревизия **15** (D8 с новыми числами, строка 15 истории, «VIS-22: ADR — принято (ревизия 15), D1–D8»);
  `0034` ревизия **9** (D3.1: 860,8, 194/38/266/4, герои 4, строка 9 истории); `0048` — дополнение VIS-22 (числа
  48/32/20/20, 15 переменных, 860,8, 0,5, 44/12, план, легенды, таблица правило→инвариант→тест с VIS-177…182);
  `_facts.adr_revision(47) == 15`, `adr_revision(34) == 9`, `adr_revision(48) == 1` (шапка 0048 не нумерована —
  как сейчас).
- Границы: дифф коммитов `VIS-22:` ⊆ разрешённых путей §4 (учётные бэклог/PROGRESS исключаются); запрещённые пути
  не тронуты; `tool_sha()` == `732dc7b6…1458`; TOOL_FILES/`figures/runner.py`/`figures/build.py`/`course_viz/**`/
  `env/js/render.js`/`env/js/read.js`/`site/**` байт-равны HEAD-базе; ноутбуки, кроме 02/16, байт-равны (06/10/17 —
  VIS-17, 01/08/15/П3 — VIS-21, не в диффе); в 02/16 изменены только ячейки 0 и фигурные (source) + outputs
  фигурных ячеек (+ interact-виджет ячейки 34/63, если он в outputs); `metadata.slideshow` не изменён; ядро
  03/07/12/15/П1–П2 не тронуто.
- Реестр: `allowlist_registry.py` — блок `VIS-22` из 4 строк (`^specs/VIS-22\.md$`, `^tests/test_VIS22\.py$`,
  `^reports/(coder|tester|reviewer)-VIS-22\.md$`, `^reports/cycles/VIS-22-.*\.json$`) перед `VIS-18` (после VIS-17);
  `FROZEN` без VIS-22; `test_VIS18.py`: 458→462, «VIS-17 перед VIS-22 перед VIS-18»,
  `VIS-18` последний; `test_ENV01.py`: `ALLOWED_RX` + те же 4 строки в том же месте; `registry_problems == []`,
  `block_problems(..., 'VIS-22') == []`; `test_VIS22.py` без литерала «slides N» (ENV-181).
- Документация §3.8 обновлена; `python site/build_site.py` зелёный; лёгкий контур §7 зелёный.

**Математическая корректность.** Формулы, данные, сиды и выводы не меняются; меняется только размещение легенд
(подписи, handles, числа — те же) и текст плана (смысл тем сохранён). Числа в подписях легенд (α, мощность, MDE,
FH-оценки) — по-прежнему из вывода ячейки; после перевыгонки сверить, что подписи совпали со старыми (тесты VIS-170
и пины VIS-181). Порог fill 0,5 и правило «полные строки» — компоновка, не статистика; в ADR — с оговоркой, что
это калибровка метрики под новую ширину строки.

---

## 6. Каскад ре-бейзлайнов (файл → узел → было → стало)

Общее правило: не удалять проверки/детекторы; менять только ожидаемые значения/разрешённые узлы/списки; мутанты
обновлять под новые числа так, чтобы они оставались красными.

| Файл | Узел | Было → стало |
|---|---|---|
| `tests/test_VIS19.py` | `SLIDE_VAR_MAP` | 17 → 15 (`font-lead`, `layout-measure-chars` убраны) |
| | `_scale_problems` | font `{56,40,32,20,20}` → `{48,32,20,20}`; иерархия `title > body ≥ caption ≥ min`; `fill.min_ratio` 0,7 → 0,5; footer 44/12, figure 55 — те же |
| | `_css_var_problems` | 17 → 15 переменных |
| | `_limits_problems` | `title_font` 56 → 48; `measure_chars` убран; footer 44/12 |
| | `_ladder_problems` | `SHRINK_VARS` → `['--slide-font-title','--slide-font-body']`; полы title `min+2·4`=28, body `min`=20; ветка lead удалена; лестница 48/32 → 44/28 → 40/24 → 36/20 → 32/20 → 28/20; детекторы: пол title ниже, body ниже N, caption в списке, возврат KaTeX-пола |
| | `_title_css_problems` | title-переменная 48; line-height 1.15 → `body_h` 860,8 |
| | `_hierarchy_page_problems` | title > body строго для всех, включая `title`; 48/32 (сжатые — из переменных) |
| | `_PAGE_JS`/`page_facts` | + `bodyUniform`/`bodySizes` (все видимые тексты `.deck-body`), `titleTextSize`; + поля строки навигации (`footerRect`, `blockRect`, `progressRect`, `controlsInFooter`, `centerDeltas`, `btnMinHeight`); `leadVar` убрать/не требовать; `numControlsOverlap` остаётся |
| | `_footer_js_problems` | + `footer.appendChild(controls)`, controls не в `layer`; `_footer_page_problems`: + controls в футере, центры строки, нет пересечений block/progress/controls |
| | `_body_h`, `_canvas_contract_problems`, VIS-161 | `body_h` 851,6 → 860,8; `SLIDE_HERO_BODY_H` 860.8; `.deck-footer` правила (44/12/grid) те же; + `.deck-controls` не fixed; `.deck-body` flex:1 |
| | `_fill_problems`, VIS-161 | порог из токенов 0,5; `FILL_BASELINE` — измеренный (ожид. ∅); `SHRUNK_OK` — измеренный (до правки `l02 {13}`; после — факт); `over = ∅` |
| | `_shrink_fact_problems` | lead убран; `title ≥ n+8`, `body ≥ n`, `title > body ≥ caption ≥ n`; сжатые кегли — из замера |
| | `KATEX_CONTEXT_RULES`, `_math_static_problems`, `_CONTEXT_VAR_KEYS`, `_math_page_problems` | scoped-правила title-раскладки/h1–h3/h4–h6 удалены (тест проверяет их **отсутствие**); `.katex` тела (в т.ч. в h1–h6 и title-раскладке) == `bodyVar`; `.deck-title .katex` == `titleVar`; детекторы: вернуть scoped-правило/`.katex`=title/`.mtight`-override → красные |
| | `_SYNTH_HEADING_JS`, `_synth_problems`, `_heading_katex_problems` | h3/h4/p и `.katex` — все == body (32); сжатые — из переменной; контекст h1–h6 больше не title/lead |
| | `_align_css_problems`, `_align_page_problems`, VIS-164 | `center` запрещён везде (и `title`); title-слайды `alignBody/alignCanvas/alignMd/alignTitle` ∈ {left, start}; детектор «title снова center» → красный |
| | VIS-160 `want02/want16` (section-группы), VIS-165 | без изменений (6/5 блоков, layouts 194/38/266/4, герои 4 — по факту); `GRID_SLIDES`, `TITLE_ONLY/IMAGE_ONLY/FIGURE_TEXT_DEBT` = ∅; `HEROES` — по замеру (ожид. те же 4) |
| | `_adr48_problems` | числа: + 48/32/20/20, 15 переменных, 860,8, 0,5, 44/12, 55, 0,7→0,5 (историч.), 1824, VIS-177…182; токены «851,6»/«17» заменить на 860,8/15 (или исторические пометить) |
| | `_adr47_problems` | рев. 15 (`_facts.adr_revision(47)`), D8-токены: `'15 переменных'`, 48/32/20, 860,8, `slot_w = min(1824, 0,65·body_h·aspect)`, `body_h = 860,8`, полы 28/20, нет lead/measure, `.katex`=body, footer-строка, fill 0,5; история — строка 15; `VIS-22: … (ревизия 15)`; старые 56/40/851,6/0,7 как текущие — красные |
| | `_adr34_problems` | рев. 9; D3.1: 502/512/22/16/53/36/194/38/266/4/hero 4/`l08[18]`/l02[6]/l02[7]/l16[10]/l16[15]/860,8/1824/`_deck_section`/`section` |
| | `_pin_problems`, `_cascade_problems`, VIS-166/167 | маркеры-литералы обновить под новые значения (напр. `test_VIS09d` `SHRUNK_OK`, `test_VIS09e` `with_vis19`→…, `test_VIS09f` `851.6`→`860.8`, `1824`; `test_VIS16` `'text': 266, 'hero': 4` — если герои/раскладки те же; `'ревизия 12'`→15) |
| `tests/test_VIS20.py` | `SHRUNK_OK`, `FILL_BASELINE`, `HEROES`, `LAYOUTS_TOTAL/PILOT`, `GRID_SLIDES` | по факту замера (ожид. без изменений; `SHRUNK_OK` — замер) |
| | `test_vis172` (каркас VIS-19 не менялся `BASE..HEAD`) | снять проверки `design/tokens.json`, `design/build_tokens.py`, `env/css/app.css`, `env/js/deck.js`, `env/build.py` из байт-равенства BASE..HEAD (их меняет VIS-22 по спеке); оставить `env/js/render.js`, `env/js/read.js`, `site/build_site.py`, `figures/build.py`, `figures/runner.py`; вместо этого — VIS-22-проверки (в `test_VIS22.py`) |
| | `test_vis173` (байт-равенство фигур BASE) | допуск изменённых VIS-22 фигур l02/l16 (перечень ячеек §2.3/§3.6) + их манифесты; прочие фигуры — байт-равны |
| | `_adr_problems` | рев. через `_facts` (ок); строка `VIS-22: ADR — принято (ревизия {rev47})` — динамическая (ок) |
| `tests/test_VIS09b.py` | `SLIDE_VAR_MAP`, `_slide_tokens`, `_canvas_problems` | 15 переменных; font `{title,body,caption,min}`; 48/32/20/20; `layout` без measure |
| | `_hero_slot_w`/пороги/`test_vis30_*` | `body_h` 860,8; пороги: aspect 2 → 16,09; 1,778 → 18,09; 4,0 → 9,87; 3,9 → 9,87; c100 2,2863 → 14,07; 2,9834 → 10,78; 2,5351 → 12,69; cap при 3,2599; `heroes == [('l02',6),('l02',7),('l16',10),('l16',15)]` (замер) |
| | `test_vis28_*` (литералы 36px→32px и т.п., `--slide-font-*`), `_FONT_FACTS_JS` | без lead; величины по токенам; видимый текст ≥ N·k (кнопки/футер = 20) |
| `tests/test_VIS09c.py` | `_body_h`, пороги hero | 851,6 → 860,8; пороги пересчитаны (aspect 4 → 9,87); `all_heroes` — по замеру; динамические C100/gen026 sha не правятся |
| `tests/test_VIS09d.py` | `_vis100_problems`, лестница, `VIS-101`/`VIS-100` детекторы | `SHRINK_VARS` 2 шт., полы 28/20, лестница 48/32→…→28/20; `no_lead`-мутант заменить на мутант пола body/title; `with_caption`; `_FACTS_JS` без `lead`; `PRE_OVERFLOW` — по замеру |
| `tests/test_VIS09e.py` | `_VIS09D_F2_SHRUNK_OK`, `_vis124`/`_vis101` факты, `SHRINK_VARS`-литерал (стр. 812), `PRESERVED_LEADS` | `SHRUNK_OK` и переполнение — по замеру; lead-поля/пороги убрать (body/title); `PRESERVED_LEADS` (02-0 «План занятия» и пр.) не меняются, если фразы на месте; `EXPECTED_TITLES/EXPECTED_WITH_TEXT/EXPECTED_GRID/POST_OVERFLOW` — по замеру |
| `tests/test_VIS09f.py` | `VIS09F_NB_SHA['02'],['16']` | новые sha256 ноутбуков после перевыгонки |
| | `_slide_tokens`, `body_h`-проверки, пороги слота, `VIS-128/131/133/144/146` | font set без lead; 860,8; `1824` остаётся; пороги: 1,778 → 18,09, 4 → 9,87, 3,9 → 9,87; 02/16 static_figures 18/11, interact_sets 2/2 — без изменений (если перевыгонка не меняет число фигур/кадров) |
| `tests/test_VIS135.py` | дефолты 56/32 → 48/32; сценарии 16-14/02-21 | проверки без сжатия на 16-14/02-21 (48/32) — по замеру; `lead`-поле убрать |
| `tests/test_VIS136.py` | `_MEASURE_JS` (`lead`), сценарии 02-13 (сжатие), 01-19/16-14, l11[5] | полы title 28/body 20; 48/32; «title=2N» → 28; `60/32` → `48/32`; если 02-13 не сжимается — холодный deep-link сценарий перевести на слайд из измеренного `SHRUNK_OK` (мутанты сохранить) |
| `tests/test_VIS15.py` | ENV-16 группы 55/122, `VIS20_ENV01_RX`, allowlist-проверки | без изменений, если группы/индексы не сдвинулись (ячейки не добавляются/не удаляются); проверить `block_problems(..., 'VIS-22')` |
| `tests/test_VIS16.py` | `EXPECTED_*`, `min font 13.0`, `VIS-143/147/148/149/150`, totals, пороги 9,87 | totals 203/197/6/35/400/25/1244/23 (по факту); `'text': 266, 'hero': 4` — по замеру; `'ревизия 12'`→15; маркеры `with_vis19/20` + vis22; пороги 18,28→18,09 |
| `tests/test_VIS11.py` | `vis84_problems` (ADR 0034 D3.1), `vis85_problems` (ADR 0047 D8), `SLIDE_HERO_BODY_H` | 851,6→860,8; 17→15 переменных; 56/40/32/20→48/32/20; 0,7→0,5; пороги слота; рев. 9/15; строка `VIS-22 … (ревизия 15)`; мутанты — под новые числа |
| `tests/test_VIS17.py` | VIS-153: `aspect_non_d3.static == 145`, `interact == 375`, layouts/heroes, `aspect` l16 b10d-estimate (1,1…1,27) | по факту отчёта/замера; VIS-154: `'ревизия 14'`→`_facts.adr_revision(47)`=15, `'VIS-22: ADR — принято (ревизия 14)'`→15; байт-равенство ADR 0034/0048 к START17 снять (их меняет VIS-22) — заменить проверкой ревизий/дополнения; `TOOL_SHA` не меняется |
| `tests/test_VIS18.py` | 458 → 462; `FROZEN` без VIS-22; `block_names()[-2]=='VIS-22'`, `[-3]=='VIS-17'`, `[-1]=='VIS-18'`; `test_vis155_*`, docstring | обновить пины и докстринги; `test_vis156` rev — динамический (ок) |
| `tests/allowlist_registry.py` | `BLOCKS`: блок `('VIS-22', (4 строки))` перед `VIS-18`; `FROZEN` | исключить и `VIS-22`; итого 462 уникальных |
| `tests/test_ENV01.py` | `ALLOWED_RX` | + те же 4 строки в том же месте (перед строк VIS-18) |
| `tests/test_AI_core_untouched.py` | новый слой `VIS22_TASK='VIS-22'`, `VIS22_KEYS=['02','16']`, `PINNED_EDITS_VIS22['cells']`: `('02','#0')`, `('02','6Ef-yx3Tjbls')`, `('02','uDE0R3oOeeMP')`, `('02','iGIwYXzdEJtL')`, `('02','JNAjYPDtFpqr')`, `('02','wSztvHafQ2z0')`, `('02','Cqjv9hNrZXpa')`, `('02','c100')`, `('16','gen000')`, `('16','gen046')`, `('16','b10d-funnel')` — sha256 нового source; `new: {}` (новых ячеек нет); приоритет слоя в `_notebook_errors`/`_pinned_cell_errors`/`_vis09f_*`/`_pinned_vis08a_*` (как VIS-20); `_pinned_vis22_layer_errors` + детекторы; счётчики слоёв VIS09C 39, VIS09F 19+2, VIS08A 46+4+18, VIS20 14+9 — без изменений; `INSERTED_CELL_IDS` без изменений | новый слой |
| `tests/README.md`, `env/README.md` | строка VIS-22, лёгкий контур; блок слайдов | по §3.8 |
| `reports/viz-figures.json`, `figures/viz/preview.html` | пересборка | `after=VIS-22`; fingerprint/totals/violations — по замеру |
| `tests/fixtures/viz-figures-pilot-baseline.json` | пилот l06/l07/l09 | не меняется, если замер пилота тот же |

---

## 7. План ролей и лёгкий контур

- **Кодер (flash):** Т.1–Т.6, Т.8; токены → `python design/build_tokens.py`; CSS/JS/build; правка ячеек 02/16
  (JSON-моделью; `metadata` не трогать; UTF-8/LF); перевыгонка 02 и 16 (Docker `course-tests`), пересборка
  превью/отчёта; слой VIS-22; отчёт `reports/coder-VIS-22.md` с числами замера (аспекты, `SHRUNK_OK`, fill-мин,
  sha, `text_chars`).
- **Тестер (flash):** `tests/test_VIS22.py` (VIS-177…182, детекторы к каждому), ре-бейзлайн §6; Chrome-замер 02/16
  (38 слайдов; 1280×900 + 1280×720/1920×1080 для строки навигации; скриншоты `site_out/vis22-shots/` light+dark
  02-16, 16-15, 16-10, 02-14); SVG-геометрия light+dark; отчёт `reports/tester-VIS-22.md` с кодами и логами.
- **Ревьюер (pro):** PASS/FAIL по критериям §5 и замечаниям §1 (а не «тесты зелёные»); проверить, что легенды не
  потеряны, числа подписей те же, план сохранил смысл, title-слайды 02/16 и 16-12 слева, строка навигации читаема
  на 1280×720, `fill`-порог 0,5 обоснован, ре-бейзлайн не ослабил проверки; отчёт `reports/reviewer-VIS-22.md`.
- **Лёгкий контур:** `tests/test_VIS22.py` + `test_VIS19.py`, `test_VIS20.py`, `test_VIS09b.py`, `test_VIS09c.py`,
  `test_VIS09d.py`, `test_VIS09e.py`, `test_VIS09f.py`, `test_VIS135.py`, `test_VIS136.py`, `test_VIS15.py`,
  `test_VIS16.py`, `test_VIS11.py`, `test_VIS17.py`, `test_VIS18.py`, `test_ENV01.py`, `test_ENV68.py`,
  `test_AI_core_untouched.py` (+ `test_VIS13.py`, `test_ENV58.py`, `test_ENV29c.py` — если заденет отчёт).
  Команды ролей: `pytest` в окружении репозитория (Docker `course-tests` — по правилам проекта); сборка
  `python site/build_site.py`; `python design/build_tokens.py --check`; `figures/build.py --lesson 02|16 --verify`.
  Медленный набор (`-m slow`, `test_VIZ_figures.py` — пересборка отчёта) — по одному тесту/в окружении роли;
  архитектор Docker и сборку не запускает. Перед браузерными прогонами — нет чужих `http.server 8010` (8765 не трогать).

---

## 8. Риски и как их снимать

1. **Aspect после переноса легенд** (bbox_inches='tight') → пересчёт `_deck_layout`/hero. Снятие: c100 — легенда под
   осями (aspect не растёт → `text`), b10d-funnel — справа (aspect не падает → hero); после перевыгонки — пересчёт
   `_recompute_layouts` по 24 колодам и запись фактических аспектов/героев/layouts в отчёт и тест; расхождение с
   ожиданием — STOP/эскалация, не подгонять.
2. **Герой-порог funnel** (запас 2,7 %): любое размещение легенды, уменьшающее aspect ниже 2,4697, теряет hero.
   Снятие: фиксированный рецепт «справа» + тест-сверка героев.
3. **`tight_layout()` и внешние легенды:** легенда вне осей может не учитываться `tight_layout` — `bbox_inches='tight'`
   при сохранении SVG всё равно расширит viewBox (текст не обрежется); проверить геометрией (`geometry_problems`:
   легенда внутри viewBox, тексты не налезают) и глазами (скриншоты).
4. **Fill после полной ширины:** высотная заполненность падает (оценка §3.1); порог 0,5 — осознанная перекалибровка
   под правило 4; минимум замера в отчёт; если какой-то слайд < 0,5 — в `FILL_BASELINE` (долг), не понижать порог.
5. **`SHRUNK_OK` и сценарии VIS-135/136:** 02-13 мог перестать сжиматься (заголовок 48 и шире строки) — тесты
   переориентировать на фактический сжимаемый слайд/синтетику, холодный deep-link сохранить.
6. **Перевыгонка 02/16** задевает interact-кадры (`c34__delta__*`, `gen046__publish_rate__*`), `notebook_sha256`,
   `cache_key`, отчёт/превью, `VIS09F_NB_SHA`; `reports/viz-figures.json` пересобирать только slow-набором (окружение
   роли), не руками.
7. **Слой ядра:** 02 в `CORE_KEYS`; без `PINNED_EDITS_VIS22` с приоритетом над VIS08A/VIS09F/VIS20 тест
   `test_AI_core_untouched` покраснеет на sha source ячеек; все старые счётчики слоёв сохранить.
8. **Каскад стражей** широк (13+ файлов); правило: менять только ожидания, мутанты оставлять красными. Каждый
   шаг — лёгкий контур; при расхождении прогноза и замера — фиксировать факт и объяснять, не «позеленить».
9. **Скриншоты/шум:** временные файлы — только `site_out/vis22-shots/` (ignored); не коммитить site_build/site_out.

---

## 9. Что НЕ делается

- `course_viz/**`, `figures/runner.py`, `figures/build.py`, `restyle*.py`, TOOL_FILES — не меняются; перевыгонка
  только 02 и 16 (не 01/06/08/10/15/17/П3 — VIS-17/21).
- Никаких новых раскладок (`plan` не вводится), новых токенов/переменных сверх удаления двух, новых зависимостей,
  правок `render.js`/`read.js`/`site/**`.
- Не переписываются тексты слайдов 02/16, кроме плана (ячейка 0); не меняются `metadata.slideshow`, порядок ячеек,
  число слайдов/ячеек, `section`.
- Не меняются метки/данные/числа фигур (кроме размещения легенд); не перерисовываются стили/палитра/темы.
- Не трогаются 03/07/12/15, П1–П2, VIS-21 (01/08/15/П3), VIS-08b/c/d, VIS-17-файлы (кроме ре-бейзлайнов §6);
  бэклог/PROGRESS — не меняются (учёт формана); `research/`, `docs/design/voice-defense*` — не трогать.
- Не ослабляются/не удаляются инварианты и детекторы VIS-1…176; не подгоняются тесты под неверное поведение.
- Не печатается PDF, нет заметок ведущего; в git ничего не коммитится архитектором.

---

## 10. Критерии приёмки (для ревьюера)

1. Шесть замечаний §1 закрыты: (1) block-label, dots/номер и стрелки — одна строка навигации внизу холста (на 1280×720
   и 1920×1080 центры совпадают, пересечений нет); (2) весь текст тела — один computed-кегль body (32; сжатое —
   одинаково для всех элементов), заголовок 48 > body; (3) у всех слайд-фигур 02/16 легенды вне осей (геометрия SVG
   light+dark), метки/числа сохранены; (4) `max-width`/`measure`/`ch` в слайдовом CSS нет, текст до правого поля;
   (5) заголовок 48 (на 1280×720 — 32 px); (6) план 02-0/16-0 слева (все title-слайды), пункты — точные списки §3.5.
2. Токены `slide.*` — единственный источник: 15 переменных == токенам; `build_tokens.py --check` чист; `env/build.py`
   дефолты/`_slide_limits`/`SLIDE_HERO_BODY_H = 860.8` согласованы с токенами.
3. Инварианты VIS-177…182 подтверждены тестером (код + лог), у каждого — работающий детектор; ре-бейзлайн §6
   выполнен без удаления проверок; `tests/test_VIS22.py` без литерала «slides N»; assembly зелёная.
4. Перевыгонка 02/16: манифесты/фигуры/preview/отчёт согласованы (`_facts.figure_sha` == файлы, `tool_sha` прежний,
   отчёт свежий, fingerprint == пересчёту); layouts 194/38/266/4 и герои 4 (или объяснённое фактом расхождение);
   `FILL_BASELINE = ∅` (или честный реестр), `over = ∅`, `SHRUNK_OK` = замер, `TITLE_ONLY/IMAGE_ONLY/FIGURE_TEXT_DEBT = ∅`.
5. Документация §3.8: ADR 0048 дополнение, ADR 0047 рев. 15, ADR 0034 рев. 9, README; `adr_revision(47)=15`,
   `(34)=9`; реестр allowlist 462, блок VIS-22 перед VIS-18; границы §4 соблюдены (дифф коммитов VIS-22).
6. Сборка сайта `python site/build_site.py` без ошибок; лёгкий контур зелёный; скриншоты 02-16 / 16-15 / 16-10 /
   02-14 (light+dark) в `site_out/vis22-shots/` приложены к отчёту тестера; ревьюер сверил глазами строку навигации,
   план, χ²-легенды и отсутствие обрезаний.
