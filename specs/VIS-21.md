> **Отменено ADR 0061** (P1-06: презентационный слой удалён).

# VIS-21 — тёмная тема: контраст аннотаций на плашках — корпусной остаток (l01, l08, p3, l15)

Дата: 2026-12-23. Автор: форман (полный цикл в одном лице, без под-агентов). База фактов: `9c049ccc`
(закрытие VIS-24). Ветка `main`. Источник задачи — `IMPROVEMENT-BACKLOG.md` §VIS-21.

## 1. Зачем

После VIS-16/17 чернила аннотаций на плашках по WCAG сделаны в 06/10/16/17 (l17 — 5 фигур,
min 4,89:1). Остался тот же системный дефект: `figures/restyle.py::_restyle_text` перекрашивает
чёрный и `#262626` в `#e8eaed` тёмной темы, а заливки тепловых карт — цвета данных и светлые.
Нарушения в тёмной теме: l15 `gen027` (ядро 15) — min 1,138; p3 `cell-038` — 1,023;
l01 `Gf7CoFW24qyR` (heavy PNG) — 1,13; l08 `gen105` (interact) — 1,02 (49 пар < 3 в dark + 16 в light).
Цель — закрыть корпусной остаток: чернила аннотаций по фону ячейки (WCAG ≥ 3:1, целевой ≥ 4,5:1),
корпусной скан 24 static SVG — 0 нарушений, `DEBT = {}`.

## 2. Что делается

Правило (как в VIS-17, те же имена и текст): в ячейке определяются `_wcag_contrast`, `_cell_ink`
(`#1a1a1a`/`#ffffff` — с большим контрастом к фону) и `_annot_ink(ax, mesh)` (фон — facecolors
QuadMesh после `update_scalarmappable()`; текст ищется по позиции `(j+0.5, i+0.5)`; маскированные
пропускаются). Точечно:

- **l15 `gen027`** (`1. …/15. Interleaving тестирование/lecture.ipynb`, **ядро 15**, по разрешению
  заказчика): только цвет текста аннотаций heatmap `gain_grid` (`sns.heatmap … annot=True Blues`);
  в source той же ячейки — три функции + вызов `_annot_ink(ax, ax.collections[0])` после `sns.heatmap`.
  Смысл/данные/числа/подписи/геометрия не меняются. Слой ядра `PINNED_EDITS_VIS21` (source sha),
  outputs/execution_count/metadata не тронуты (как VIS-24: source-only).
- **p3 `cell-038`** (практика, ADR 0033 допускает): то же для `mde` (`annot=True Blues`),
  `_annot_ink(axes[0], axes[0].collections[0])`.
- **l01 `Gf7CoFW24qyR`** (heavy PNG, два вывода `-1`/`-2`): heatmap корреляций — подграфик 6
  (`axes[5]`, `annot=True coolwarm`); `_annot_ink(axes[5], axes[5].collections[0])` после `sns.heatmap`.
  Пара light/dark PNG перерисовывается тем же кодом (без изменения figsize/подписей).
- **l08 `gen105`** (interact, 6 кадров k + ref, 7 SVG-пар): в `augmented_demo` цвета ячеек —
  `cell_fills = ['#ECECE8', BLUE, '#DD8452']`; `ax.text(..., color=_cell_ink(to_rgb(cell_fills[int(matrix[row, column])])))`
  вместо `'white' if matrix[…] else 'black'`.
- `figures/runner.py`, `restyle*.py`, `palette.py`, `course_viz/**`, `build.py`, `build_preview.py` — **не меняются**;
  `tool_sha256` `732dc7b6…1458` прежний.
- Перевыгонка только задетых занятий (Docker `course-tests`, `py -3.13 figures/build.py --lesson …`):
  01, 08, 15, П3; свежие манифесты (`cache_key`, `notebook_sha256`, `_verify_lesson == []`).
  Штатно: `reports/viz-figures.json` (slow `report_rebuild`), `figures/viz/preview.html` (build_preview),
  `tests/fixtures/viz-figures-baseline.json` (`after: "VIS-21"`).
- ADR 0047 — аддендум D4 (VIS-21) и ревизия **24** (ADR 0048 — ссылка «текущая ревизия ADR 0047» → 24);
  `tests/README.md` — секция VIS-21.

## 3. Инварианты

- **VIS-174 (контраст ≥ 3:1 в обеих темах; скан 0; детектор).** l15 `gen027`: 9 пар × 2 темы — все ≥ 4,5:1
  (факт min 11,237; было dark 1,138); p3 `cell-038`: 20 пар × 2 — все ≥ 4,5 (min 5,331; было dark 1,023);
  l01 `Gf7CoFW24qyR`: 3 пары × 2 темы (исполнение фактического кода ячейки + `restyle_dark`) ≥ 4,5
  (min 12,70; было dark 1,13); l08 `gen105`: 14 файлов × 15 = 210 пар (фон — пиксель встроенного PNG
  кадра) ≥ 4,5 (min 4,84; было dark 1,02 / 49 пар, light 2,80 / 16 пар). Чернила ∈ {#1a1a1a, #ffffff},
  `#e8eaed` на плашках нет. Корпусной скан 24 static light/dark SVG — 0 нарушений (< 3:1), `DEBT = {}`.
  Детекторы: подмена цвета аннотации на `#e8eaed`, перевёрнутое правило `_cell_ink`, «всегда тёмный»,
  старые SVG → красные.
- **VIS-175 (перевыгонка/эталоны/храповик; VIS-143/151/152/153 не ослаблены).** Манифесты l01/l08/l15/p3
  свежие (`_manifest_ok`, `_verify_lesson == []`, `cache_key` = `_cache_key`, `notebook_sha256` ==
  ноутбуках), tool/requirements/docker прежние; изменились ровно: l15 `gen027` light+dark, p3 `cell-038`
  light+dark, l01 `Gf7CoFW24qyR-1` PNG light+dark, l08 interact `gen105` (14 кадров+ref), и их манифесты;
  прочие фигуры/кадры byte-equal базе (тайминги interact — вне сверки); манифесты 20 других занятий
  byte-equal. Отчёт: sha/fingerprint новые, totals 212/206/6/35/400/25/1262/23, violations как в VIS-24
  (aspect_non_d3 static 140, interact 375, foreign_color 40/42, kegel 0/0, duplicate 9, missing_paragraph 0);
  база `after == 'VIS-21'`, violations == отчёту, храповик пуст; пилотная база byte-equal; preview ==
  render() (sha не изменился: aspect/имена l01 прежние), `preview_problems == []`; layouts 161/297/32/19,
  герои 19, сборка зелёная; deck-digest 01 меняется только source `Gf7CoFW24qyR`, колода 01 — 26 слайдов.
  Реестр: 506 уникальных rx, блок `VIS-21` (4 rx) перед `VIS-18` (хвост … VIS-24 → VIS-21 → VIS-18),
  FROZEN 439 без VIS-21.
- **VIS-176 (границы; данные/числа/подписи не изменены; детекторы).** Дифф VIS-21 ⊆ whitelist
  (`tests/test_VIS21.py::ALLOWED_RX`); замороженные файлы и ядро 03/07/12/15/П1–П2: в 15 изменена только
  source-ячейка `gen027` (слой `PINNED_EDITS_VIS21`), 03/07/12/П1/П2 byte-equal; в 01/08/П3 изменены только
  source-ячейки `Gf7CoFW24qyR`/`gen105`/`cell-038`; остальные 20 ноутбуков и прочие ячейки byte-equal;
  source каждой ячейки = старый source + вставка правил и строки цвета аннотаций (обратная замена даёт
  байт-в-байт старый source — числа, подписи, вызовы не изменены); viewBox/тексты/заливки static SVG и
  встроенные PNG кадров byte-equal базе; ADR 0047 ревизия 24; tests/README упоминает test_VIS21.
  Детекторы: путь вне whitelist, чужая ячейка, лишний ноутбук, мутант source, подмена sha слоя → красные.

## 4. Границы

Меняются: ноутбуки 01/08/15/П3 (source четырёх ячеек); фигуры l01 (2 PNG), l08 (14 SVG кадров gen105),
l15 (gen027 ×2), p3 (cell-038 ×2) и их манифесты; `reports/viz-figures.json`; `figures/viz/preview.html`
(побайтно прежний); `tests/fixtures/viz-figures-baseline.json`; `docs/decisions/0047-visual-language.md`;
`tests/README.md`; `tests/allowlist_registry.py`, `tests/test_ENV01.py`, `tests/test_AI_core_untouched.py`,
`tests/test_VIS21.py` (новый), ре-бейзлайн-узлы стражей (факты/границы VIS-17/18/16/07/08a/09f/22/23/24/25/26*/27/29/30);
`specs/VIS-21.md`; `reports/{coder,tester,reviewer}-VIS-21.md`; `reports/cycles/VIS-21-round-1.json`.

Не меняются: `figures/runner.py`, `restyle*.py`, `palette.py`, `course_viz/**`, `env/**`, `design/**`,
`site/**`, `tests/viz-figures-config.json`, ядро 03/07/12/15/П1–П2 сверх `gen027` (source, только цвет
текста аннотаций), данные/числа/подписи/геометрия фигур. `docs/PROGRESS.md` и `IMPROVEMENT-BACKLOG.md` —
закрытие форманом (в boundary-тесте — `ACCOUNTING_PATHS`).

## 5. Проверка

`tests/test_VIS21.py` (VIS-174…176 + детекторы, 13 тестов); ре-бейзлайн-стражи; лёгкий контур нативно
(`.venv-tests`, TEMP=`site_out\v21t`, `PYTHONUTF8=1`); скриншоты `site_out/vis21-shots/` (Chrome headless,
1280×900, обе темы) — факты контраста до/после в `reports/coder-VIS-21.md`.
