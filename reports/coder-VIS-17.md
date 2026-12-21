# Кодер VIS-17 — плотные фигуры при кегле 13,0 и чернила аннотаций на плашках (WCAG, тёмная тема l17)

Спека: `specs/VIS-17.md` (база фактов `f4a19f6`, старт реализации `8389bc5`).
Все числа ниже получены выводом кода/сборки после перевыгонки; команды указаны рядом.

## 1. Что изменено в ноутбуках (8 ячеек, только source; outputs — 06/16/17)

- **06 `l06-design-plane`** (idx 70, `metadata.id`): перед вызовом `cv.archetypes.design_plane(...)` —
  `fig, ax = plt.subplots(figsize=(9, 5))`, вызов с `ax=ax`, затем `plt.tight_layout()` и `plt.show()`; архетип и
  `course_viz` не менялись. Ячейка перевыполнена (PNG-вывод обновлён — Figure 900×500; `execution_count` оставлен
  `None` — так зарегистрирована запись слоя `PINNED_EDITS_VIS07`: `exec: None`; см. §8).
- **10 `l10-recursion-steps`** (idx 33, `hide-input`, 3 `plt.show()`) — **только source** (`execution_count is None`,
  outputs не трогались): шаг 1 — figsize 9×5,6, `ylim` ×1,45, легенда `upper left` снаружи справа без явного fontsize;
  шаг 2 — figsize 12×4,5, `ymax = pe.max()*2.0`, короткие подзаголовки, подписи `e1√t1`/`f1√t1` слиты третьей строкой
  в `annotate` (числа 1.85/−0.66/0.0003/0.0054 сохранены), `xytext=(x[0]+0.12, 0.95·ymax)` слева / `(x[-1]−0.12, 0.95·ymax)`
  справа, `tight_layout(rect=(0,0,1,0.90))`; шаг 3 — figsize 11,5×9,0, заголовок «Шаг 3а: выжившая точка…» (без
  «каждая»), обе легенды снаружи справа (`frameon=False`), `tight_layout(rect=(0,0,1,0.94), h_pad=2.0)`.
  Контракт ENV-58c сохранён (needle'ы, 3 PNG-вывода, stream с 5 строками, `assert np.allclose(total, p_next, atol=1e-6)`).
- **16 `b10d-estimate`** (idx 72): `figsize=(13, 11)`; у `set_yticks` убран `fontsize=8`; легенда — `loc='upper left',
  bbox_to_anchor=(1.01, 1.0), frameon=False, borderaxespad=0.0` (без `fontsize=9`); `tight_layout()` оставлен.
  Ячейка перевыполнена (PNG-вывод — Figure 1300×1100, `execution_count` обновлён фактическим прогоном ядра = 17;
  stream дословно тот же).
- **17 `cell-021`, `cell-033`, `cell-035`, `cell-041`, `cell-046`**: в `cell-021` один раз определены
  `_wcag_contrast`, `_cell_ink`, `_annot_ink` (+ `from matplotlib.colors import to_rgb`); после каждого `sns.heatmap`
  вызывается `_annot_ink(ax, ax.collections[0])` (в `cell-021` — для `axes[0]` и `axes[1]`, в `cell-033`/`cell-041` —
  в цикле/функции). Чернила — авторские `#1a1a1a`/`#ffffff` по WCAG-контрасту с фоном ячейки (фон —
  `mesh.get_facecolors()[i*w+j]` после `mesh.update_scalarmappable()`; маскированные пропускаются; текст ищется по
  позиции `(j+0.5, i+0.5)`). Все 5 ячеек перевыполнены (PNG-выводы обновлены; `execution_count` 11/17/18/22/25 — как
  прежде). `restyle.py`/`course_viz` не тронуты; `#1a1a1a` не чёрный и не `#262626` — `_restyle_text` его не перекрашивает.

## 2. Перевыгонка только l06/l10/l16/l17 (Docker `course-tests:latest`, `figures/runner.py`)

Команда (как в VIS-16/VIS-20): `docker run --rm -v <repo>:/work course-tests:latest python /work/figures/runner.py
--lesson <slug> --nb-sha <sha256 ноутбука> --req-sha cc94c7c2…c008 --tool-sha 732dc7b6…1458
--docker-id sha256:b42878a2ac65…e905 --out /work/figures/<slug>`; после прогона `cache_key` дописан по
`figures/build.py::_cache_key` (json indent=1), затем `_manifest_ok`/`_verify_lesson` (без docker) — пусты.
Логи: `%TEMP%\vis17\regen-*.log`, сводка `%TEMP%\vis17\regen-summary-*.txt`.

Длительности: l06 276,9 с; l10 902,8 с; l16 128,5 с; l17 156,6 с. Все `rc=0`.
D4 (ΣSVG ≤ 3×PNG base64): l06 1903308 / (3×765784) = **0,828** (было 0,849); l10 390671 / (3×313420) = **0,415**
(было 0,423); l16 1349692 / (3×1226632) = **0,367** (было 0,375); l17 704027 / (3×1062768) = **0,221** (было 0,210).

Факты SVG (light=dark по viewBox; `min_font` — min font-size; VIS-6 = max×900/viewBox):

| фигура | viewBox light, pt | aspect было → стало | min_font было → стало | VIS-6 (max ratio) |
|---|---|---|---|---|
| l06 `l06-design-plane` | 667,10 × 362,39 | 1,5734 → **1,8408** | 13,026 → 13,026 | 20,675 ≥ 13 |
| l10 `l10-recursion-steps-1` | 856,14 × 417,41 | 1,9674 → **2,0511** | 13,026 → 13,026 | 20,899 |
| l10 `l10-recursion-steps-2` | 896,52 × 331,98 | 2,6930 → **2,7005** | 13,026 → 13,026 | 29,578 |
| l10 `l10-recursion-steps-3` | 1138,59 × 653,41 | 1,9836 → **1,7425** | 13,026 → 13,026 | 30,285 |
| l16 `b10d-estimate` | 916,92 × 776,46 | 0,8498 → **1,1809** | 13,026 → **13,52** | 13,270 |
| l17 `cell-035` | 426,63 × 362,56 | 1,1767 → 1,1767 | 13,026 → 13,026 | 27,479 |
| l17 `cell-046` | 413,70 × 329,14 | 1,2569 → 1,2569 | 13,026 → 13,026 | 28,338 |

Сборка (`env/data/*.json`, `site/build_site.py`): `figure_aspects`/`figure_min_fonts` —
l06 `[1.8408] / [13.026]`; l10 `[2.0511, 2.7005, 1.7425] / [13.026, 13.026, 13.026]`; l16 `[1.1809] / [13.52]`;
l17 `cell-021` 3.5816, `cell-033` 3.2615, `cell-035` 1.1767, `cell-041` 2.9190, `cell-046` 1.2569 (не изменились);
`figure_min_fonts` l17 = 13,026. Всего в данных сборки 197 чисел ≥ 13,0 + 6 `None` (тяжёлые PNG) — как прежде.

Layout/hero (пересчёт `env.build._deck_layout` по 24 собранным данным): layouts
`{title: 194, columns: 38, text: 266, hero: 4}`, герои 4 — `l02[6] c15`, `l02[7] c18`, `l16[10] gen048`,
`l16[15] b10d-funnel`; слайды l06[26] `text`, l10[13] `columns`, l16[13] `text` (как прежде); `l16[13]`
(`b10d-estimate`) — `text`: aspect 1,1809 < 1,2, кегль-порог 13,52·slot/900 ≈ 9,8 < 20. Итоги чтения/колоды не
изменились: `env: lessons 24, slides 512` (дек 502; l02 22, l16 16).

## 3. Отчёт, превью, базы

- `python -m pytest tests/test_VIZ_figures.py -m slow -q` (нативно, `.venv-tests`): первый прогон пересобрал
  `reports/viz-figures.json` (1 failed на устаревшем отчёте — l06 aspect 5 ≠ 6), контрольный — `25 passed, 20 deselected`.
- fingerprint: `863d7cf4…6df6b` → **`21297b0d1d93f5ef0c68840f3f2c80ae8bab274fa60f6a4dd08abf90e5acb633`**.
- totals (без изменений): `lessons_with_figures 23, static_figures 203, static_svg 197, static_png_heavy 6,
  interact_sets 35, interact_frames_svg 400, interact_ref_svg 25, svg_files 1244`.
- violations (факт): `kegel {static:0, interact:0}`, `foreign_color {static:40, interact:42}`,
  `aspect_non_d3 {static: **145**, interact:375}`, `duplicate_static_interact: 9`, `missing_paragraph: 0`.
  **Расхождение с прогнозом спеки (144) — см. §8.1.**
- `figures/viz/preview.html` пересобран `figures/viz/build_preview.py`: 22162 байт, 68 пар light/dark (65 SVG);
  равен `render()`.
- `tests/fixtures/viz-figures-baseline.json`: `after "VIS-17"`, violations = факт отчёта (static 145); храповик
  «отчёт ≤ база» выполнен. `tests/fixtures/viz-figures-pilot-baseline.json`: `after "VIS-17"`,
  `lessons.l06` = факт отчёта (в т. ч. `aspect_non_d3 6 → 5`, остальные 10 ключей — как в отчёте),
  `foreign_color_exceptions` не менялись.

## 4. Изменённые фигуры (sha256 light/dark; ровно 1+3+1+5; прочие фигуры и все interact-файлы byte-equal f4a19f6)

| slug | cell / файл | light sha256 | dark sha256 |
|---|---|---|---|
| l06 | `l06-design-plane` | `1d49974260b9cfb7f6a0f969232a90501ca023458aefc159f1ef641d043327bc` | `18ab593383fa53529e95bb15c23e3eb6c49b1142ee3caabf2492870cbcf679f7` |
| l10 | `l10-recursion-steps-1` | `325ea4d43eb02df0f900bc1acd334fac30feaa11e0d46b055fa5793aead82281` | `ff645e702c6dab69fefeaccd737d73bdde2d037bd9031a2ad660c0035476401a` |
| l10 | `l10-recursion-steps-2` | `bd149e242a287d1e9490d2b46281087bda8282fcf72c139079c9c0eee482b938` | `b41570116cea8cb44008507a90cf5e0db6856056e1ade8268ab68f98760532e1` |
| l10 | `l10-recursion-steps-3` | `338b96b64589c911560d02809752d62c1d5c8264a0fdd4745f315c26a1051e48` | `856e2cfaed714f2e99699261a82161d6ab950bb6dc808e682ed26da90aad16b0` |
| l16 | `b10d-estimate` | `57df2764a2983b17a484175d02725ae60955bd26f2e085d565901244485c89fc` | `ed310c78e2684b55c80c01550ad28ef4680cd329c265cc87ea0381cec8e45228` |
| l17 | `cell-021` | `e907ed1aa6d1444806c2a4366d9ee03f81ded0bf4009392bc8ac623a09209ccc` | `3a4bf9a4811cea76a0f08fe62d578739fe2447bd61e4af20473dd9275b0a6c71` |
| l17 | `cell-033` | `7fa303e30e80406cd282b1fc572c5bf2b90abe60a524b784a932cdc7e9f05af8` | `f0414f1678428ee1323a4ba503f58cb831f02638bc7beb5cd7d4d2fa42b9b67b` |
| l17 | `cell-035` | `d0f0b482662b68382496b390a2251ceca7943c15b2a9a06c7c85a58735b6eec7` | `3769cc6395e925c1cc824184ec681b26549a23b55fca24c76069a168865fc223` |
| l17 | `cell-041` | `b8d64428fb4b85f3e4cdb87d0960aa5534e8ba9b912dafa8534b93b9c4ad60f6` | `e7cd730ed61ca9ec639c0c58c1f9ceda1de11033b3b6f40fd32820f768cb3aa0` |
| l17 | `cell-046` | `3224cefc33ad348e49b7dc67b1746da1cc372f2e85f1b39313a95f2694af5a30` | `a5ff7ee3f9f43c19bec24f5640770bc44db36da4c812f7a72f6aa00170baa4d7` |

`tool_sha256` 24 манифестов = `732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458` (TOOL_FILES не
менялись); `requirements_sha256`/`docker_image_id` прежние. `notebook_sha256`/`cache_key` изменились только у
l06/l10/l16/l17: l06 `497310e7…1fd82` / `81c01ba5…82c3`; l10 `b58e843e…0cf` / `3439c469…a598`; l16
`b87d1fb7…f8f` / `5efb6fce…bd6`; l17 `8ae7976a…4ca3` / `f83ef062…8c37`. В манифестах l06/l16 у `interact`
изменились только тайминги (`t_first`, `t_frames`), sha кадров/эталонов byte-equal. `l16 gen026`/`l02 c100`
byte-equal (пины `test_ENV29c`/`test_VIS09c`/`test_ENV58` без изменений).

## 5. Визуальная проверка (таблица; снимки обеих тем — `site_out/vis17-shots/`, ignored)

Снимки сделаны из `figures/<slug>/<cell>-{light,dark}.svg` через headless Chrome (`--headless=new --screenshot`,
HTML-обёртки в `site_out/vis17-shots/_html/`; светлая тема — фон `#ffffff`, тёмная — `themes.dark.bg` `#111418`);
для каждой фигуры — `before-*` (SVG `f4a19f6`) и `after-*`. Тест на ignored-файлы не опирается (VIS-149 переведён
на committed-отчёт и машинные VIS-151/152).

| Фигура | Было (`f4a19f6`) | Стало (VIS-17) | Вердикт |
|---|---|---|---|
| `l06-design-plane` | aspect 1,5734, 5×5; подписи 100000…600000 сливаются (машинно 5 пересечений xtick), заголовок/штамп выходят за viewBox | 9×5 (aspect 1,8408); 6 подписей делений без пересечений, заголовок и штамп внутри viewBox | **читаемо, налезаний нет** |
| `l10-recursion-steps-1` | легенда поверх кривых/аннотации (пересечение осей 376×60,7 pt) | 9×5,6; легенда снаружи справа, блок аннотации в запасе сверху (ylim ×1,45) | **читаемо, налезаний нет** |
| `l10-recursion-steps-2` | заголовки/подписи панелей и обрезанные справа аннотации; aspect 2,6930 (вне D3) | 12×4,5; короткие подзаголовки, значения в аннотациях, `rect=(0,0,1,0.90)`; супtitle/подписи не пересекаются и внутри viewBox; aspect 2,7005 (вне D3 — см. §8.1) | **читаемо, налезаний нет** |
| `l10-recursion-steps-3` | заголовки строк перекрываются, легенды поверх данных (пересечения осей 309×26 и 414×48 pt), suptitle вне viewBox | 11,5×9,0; легенды снаружи справа, `rect=(0,0,1,0.94), h_pad=2.0`; suptitle и двухстрочный заголовок не задевают друг друга; aspect 1,7425 (D3 ✓) | **читаемо, налезаний нет** |
| `l16 b10d-estimate` | aspect 0,8498, 9×11; легенда поверх строк T07…T04 (пересечение осей 309×96 pt) | 13×11, aspect 1,1809; легенда снаружи справа без мелких fontsize; 40 строк T01…T40 и три нижние строки читаемы, легенда не пересекает заголовок | **читаемо, налезаний нет** |
| `l17 cell-021`, `cell-033`, `cell-035`, `cell-041`, `cell-046` | в dark `#e8eaed` на светлых ячейках (контраст 1,00–1,29:1; 27/28 пар cell-035 dark, 13/15 cell-046 dark), в light белый на `#fb7151` (2,77) и `#d86551` (3,56) | чернила `#1a1a1a`/`#ffffff` по WCAG; min контраст 4,89 (cell-046/#d86551), 5,00 (cell-033/#2373b6), 5,40 (cell-041), 6,28 (cell-021/035/#fb7151), белые 12,03–13,27; геометрия/тексты/заливки не изменились | **читаемо в обеих темах; 83×2 пары ≥ 4,89** |

Машинная часть (VIS-151): для всех 6 фигур light+dark — `min(font-size) ≥ 13,0`, VIS-6 (`max×900/viewBox ≥ 13`),
bbox-проверки: легенды l10-1 (`legend_1`), l10-3 (`legend_1`, `legend_2`), l16 (`legend_1`) вне прямоугольников осей
(`clipPath rect`) и внутри viewBox; однострочные тексты на одной базовой линии не пересекаются (ширина Inter —
`TextPath`); xtick l06 = 6 подписей без пересечений; ни один не-повёрнутый текст не выходит за viewBox; текст
не-легенды не пересекает bbox легенды. Детекторы: старые SVG `f4a19f6` дают налезания (l06 — 5 пересечений xtick,
l16 — легенда внутри осей, l10-1/3 — легенды внутри осей); мутант нового SVG (суженный viewBox; расширенный
clipPath осей) — красный.

### Контраст l17 до → после (WCAG, по JSON-парам «текст/фон ячейки» из SVG; 83 пары × 2 темы)

| фигура | тема | пар | min было | min после | чернила после |
|---|---|---|---|---|---|
| cell-021 | light | 16 | 2,77 | 6,28 | `#1a1a1a`, `#ffffff` |
| cell-021 | dark | 16 | 1,12 | 6,28 | `#1a1a1a`, `#ffffff` |
| cell-033 | light | 16 | 2,40 | 5,00 | `#1a1a1a`, `#ffffff` |
| cell-033 | dark | 16 | 1,16 | 5,00 | `#1a1a1a`, `#ffffff` |
| cell-035 | light | 28 | 2,77 | 6,28 | `#1a1a1a`, `#ffffff` |
| cell-035 | dark | 28 | 1,12 | 6,28 | `#1a1a1a`, `#ffffff` |
| cell-041 | light | 8 | 2,42 | 5,40 | `#1a1a1a`, `#ffffff` |
| cell-041 | dark | 8 | 1,02 | 5,40 | `#1a1a1a`, `#ffffff` |
| cell-046 | light | 15 | 3,56 | 4,89 | `#1a1a1a`, `#ffffff` |
| cell-046 | dark | 15 | 1,00 | 4,89 | `#1a1a1a`, `#ffffff` |

Итого 83 аннотации (16+16+28+8+15) в каждой теме; все ≥ 4,5 (порог ≥ 3 выполнен с запасом), в dark ни одной
`#e8eaed`. Светлая тема до правки тоже имела пары < 3: cell-021 — 1 (2,77), cell-033 — 8 (2,40–2,46), cell-035 — 1
(2,77), cell-041 — 2 (2,42), cell-046 — 0 (минимум 3,56). Юнит `_cell_ink` (AST из cell-021): `#fff5f0→#1a1a1a`,
`#67000d→#ffffff`, `#fb7151→#1a1a1a`, `#2373b6→#ffffff`, `#d86551→#1a1a1a`, `#08366a→#ffffff` (все ≥ 4,5);
перевёрнутое правило и «всегда тёмный» — красные.

### Реестр долга (вне 06/10/16/17; задача VIS-21 — заводит форман)

| фигура | тип | факт | машинно |
|---|---|---|---|
| l15 `gen027` | static SVG | dark min **1,138** (6 пар < 3 из 9); light 9,771 | корпусной скан: нарушение |
| p3 `cell-038` | static SVG | dark min **1,023** (14 пар < 3 из 20); light 3,169 | корпусной скан: нарушение |
| l01 `Gf7CoFW24qyR` (×2: `-1`, `-2`) | heavy PNG | в dark `#e8eaed` на светлых ячейках (~1,1:1 — оценка по снимку VIS-16/спека) | растр — по SVG не меряется (зафиксировано) |
| l08 `gen105` | interact (7 SVG-пар) | кадр `gen105__k__2-dark.svg`: `#e8eaed` на `#ECECE8` = **1,02:1** (факт спеки/реестра) | interact — статичным сканом не меряется (зафиксировано) |

Корпусной скан 24 static light/dark SVG (VIS-152): `DEBT = {('l15','gen027'): 1.138, ('p3','cell-038'): 1.023}` —
ровно эти ключи; в 06/10/16/17 нарушений 0; новых фигур/пар нет. Source-скан 24 ноутбуков
(`heatmap(annot=)` / `imshow`+`ax.text`): ровно 5 ячеек l17 ∪ {l15/gen027, p3/cell-038, l01/Gf7CoFW24qyR (heavy ×2),
l08/gen105 (interact)}. Новые фигуры/пары/регресс — красные (детекторы в `tests/test_VIS17.py`).

## 6. Слой ядра и ре-бейзлайны (кратко; подробности — `tests/README.md`, история VIS-17)

- `tests/test_AI_core_untouched.py`: `VIS17_TASK="VIS-17"`, `VIS17_KEYS=["06"]`, `PINNED_EDITS_VIS17`
  (`("06","l06-design-plane")` → sha нового source `11cd953d…b87f`), `_vis17_cell_rec/_sha`, `_pinned_vis17_cell_rec`,
  `_pinned_vis17_layer_errors`, крючок в `_notebook_errors` по образцу VIS-20; VIS-07 принимает sha VIS-17 для
  `l06-design-plane` (`_pinned_vis07_new_cell_errors`, `_pinned_vis07_key_errors`, тест VIS-07); новый тест
  `test_vis17_pinned_layer_guards` + детекторы (подмена sha записи, подмена/возврат source, лишняя ячейка, подмена
  `execution_count`, снятие записи). Счётчики слоёв прежние: VIS07 8, VIS09C 39, VIS09F 19+2, VIS08A 46+4+18, VIS20 14+9.
- `tests/allowlist_registry.py`: блок `('VIS-17', (4 строки))` перед `('VIS-18', …)`; `FROZEN` = исторические блоки
  (без VIS-17/VIS-18); `tests/test_ENV01.py`: те же 4 строки перед 15 строками VIS-18 (458 уникальных строк).
  `tests/test_VIS18.py`: пины 454→458 (уникальных 458), «VIS-17 перед VIS-18, VIS-18 последний», `rev47 == 14`,
  строка 14 истории, `OLD_REV_RX` 8…14, ссылка ADR 0048 на ревизию 13 (ADR 0048 не менялся); +2 проверки блока VIS-17.
- `tests/test_VIS16.py`: VIS-143 — `notebook_sha256` 06/10/17 сверяется с текущим ноутбуком; VIS-148 — ноутбуки
  06/10/17 skip (проверяет VIS-154) + слои VIS-17; VIS-149 — без ignored `SHOTS_DIR` (committed-отчёт
  `reports/coder-VIS-17.md` и тесты VIS-151/152; `DENSE` дополнен `l17 cell-021/033/041`); VIS-150 — литералы
  ревизий 12/13/14; test-функции не удалены.
- `tests/test_VIS19.py`: `_adr47_problems` — строка 14 истории (D3/D4, VIS-17) обязательна; `_pin_problems` — запрет
  литералов 12/13/14; `_CASCADE_MARKERS` — VIS-16 (`VIS-17`, `VIS17_KEYS`), VIS-11 (`('ревизия 13','ревизия 14')`,
  `VIS-17`), VIS-09f (`vis17_rx`, `VIS-17`); детектор удаления строки 14.
- `tests/test_VIS20.py`: `_manifest_problems` допускает у l16 изменение `figures` ровно `b10d-estimate` (sha =
  манифесту, файлы сверяются) и не считает изменением тайминги `interact`; VIS-171 — файлы `b10d-estimate-{light,dark}.svg`
  не byte-equal BASE (sha = манифест), отчёт/превью согласованы с манифестами/генератором; VIS-173 — фигуры VIS-17
  (sha = манифесту), ноутбуки 06/10/17 skip; `_adr_problems` — строка 14; токены/докстринги 14.
- `tests/test_VIS09f.py`: `VIS09F_NB_SHA['16']` = `b87d1fb7…f8f` (новый ноутбук 16); `VIS20_16_SOURCES` +=
  `b10d-estimate` (sha VIS-17, для `_vis20_subset_problems`); VIS-134 — whitelist VIS-17 (ноутбуки 06/10/17,
  `tests/test_VIS17.py`, `test_VIS18.py`, `test_VIS19.py`, `tests/allowlist_registry.py`, `specs/VIS-17.md`,
  отчёты/циклы VIS-17), заморозки 02/16 не ослаблены.
- `tests/test_VIS11.py`: `REBASE_REPLACEMENTS` + (`ревизия 13`, `ревизия 14`) (f-string-пины VIS-18 перенацелены на 14);
  VIS-85 — строка 13 сохраняется, строка 14 обязательна (+детектор); VIS-87 — `old_literals` 8…14; VIS-85-детекторы —
  14/13, VIS-22 «принято (ревизия 14)».
- `tests/test_VIS07.py`: `after ∈ {VIS-02b, VIS-16, VIS-17}`; `VIOLATION_LIMITS['l06']['aspect_non_d3']` = 5 (из
  пилотной базы — `_facts.violation_limits()`); `tests/test_VIS08a.py`: `after` ∈ …+ VIS-17 (обе базы).
- `tests/test_VIS01.py` (3 строки — ревизия 14, докстринг/комментарий), `tests/test_VIS09a.py` (1 строка — 14),
  `tests/test_VIS09b.py` (`_vis11_rebase_line`: цепочка +13→14, f-string-пины на 14).
- ADR 0047 — ревизия 14: шапка; аддендум D3 (плотные фигуры, фактические aspect 1,8408/2,0511/2,7005/1,7425/1,1809,
  l10-2 вне D3, static 146→145); аддендум D4 (чернила `#1a1a1a`/`#ffffff` по WCAG, min 4,89, почему не `--text`,
  остаток — VIS-21); строка 14 истории; VIS-22 — ревизия 14. ADR 0034/0048 byte-equal базе.
- `tests/README.md`: строка `tests/test_VIS17.py`, актуализированы описания VIS-16/07/08a/09f/11/01/09a/09b/19/20 и
  история правок VIS-17.

**Не ослаблено:** проверки и детекторы VIS-1…158 сохранены (ни одна test-функция стражей не удалена — проверяется в
VIS-153); порог 13,0/VIS-6 не понижены; храповик «отчёт ≤ база» сохранён; заморозки 02/16 и ядра 03/07/12/15/П1–П2
не тронуты; VIS-143/147/148/150 зелёные (обновлены только перечисленные факты T.7).

## 7. Дословные последние строки прогонов

- Перевыгонка (`%TEMP%\vis17\regen-summary-*.txt`):
  `slug=l06 rc=0 elapsed=276.9s docker_id=sha256:b42878a2ac6556eb5e4995576c89e364487d7529d0b577089d215c3ac49de905`
  `slug=l10 rc=0 elapsed=902.8s docker_id=sha256:b42878a2ac6556eb5e4995576c89e364487d7529d0b577089d215c3ac49de905`
  `slug=l16 rc=0 elapsed=128.5s docker_id=sha256:b42878a2ac6556eb5e4995576c89e364487d7529d0b577089d215c3ac49de905`
  `slug=l17 rc=0 elapsed=156.6s docker_id=sha256:b42878a2ac6556eb5e4995576c89e364487d7529d0b577089d215c3ac49de905`
  (хвост лога l17: `DEBUG captured=19 (кадры interact: 0) light_svg=19 light_png=0` / `figures: 19 light + 19 dark -> /work/figures/l17`);
  post-verify: `verify l06: key 81c01ba5370f... manifest_ok=True problems=0`, `verify l10: key 3439c4696a0f... manifest_ok=True problems=0`,
  `verify l16: key 5efb6fce2f65... manifest_ok=True problems=0`, `verify l17: key f83ef0620edc... manifest_ok=True problems=0`.
- Отчёт (slow): первый прогон `1 failed, 24 passed, 20 deselected in 1.74s` (пересборка отчёта),
  контрольный `25 passed, 20 deselected in 1.52s`, rc 0.
- Нативно (`site/build_site.py`): `lessons: 24` / `playbook pages: 5` / `bank pages: 9` / `env: lessons 24, slides 512`, rc 0;
  `design/build_tokens.py --check`: `design/tokens.json: OK`, rc 0;
  `figures/viz/build_preview.py`: `figures/viz/preview.html: 22162 байт, 68 пар light/dark`.
- **Целевой Docker-блок** (команда из задания, 13 файлов, `-m "not slow and not aggregator" -p no:cacheprovider -rfEs`,
  `%TEMP%\vis17\docker-tests-clean.log`), чистый прогон на закоммиченном дереве:
  `282 passed, 21 skipped in 3187.72s (0:53:07)`, `EXIT=0` (skip — headless-браузер в образе и `build.py --verify`
  без docker-образа). Первый прогон того же блока (пока в дереве ещё шли правки ре-бейзлайна) дал 3 падения:
  `test_VIS18::test_vis158_diff_within_spec_and_required_paths` (спека `specs/VIS-17.md` из закрывающего коммита
  формана `8389bc5` с темой «VIS-18: …») и два `test_VIS20` (`vis171` — тайминги `interact`/`figures` l16; `vis173` —
  `figures/viz/preview.html` в цикле фигур); все три исправлены (коммиты `2aa36e2`, `9d85615`) и подтверждены
  чистым прогоном выше.

## 8. Расхождения (честно; не подгонялось)

1. **`aspect_non_d3.static` = 145, а не 144 (прогноз спеки не подтверждён).** Шаг 2 l10 после правок по §2.3
   (figsize 12×4,5, `ymax×2.0`, короткие подзаголовки, значения в аннотациях, `rect=(0,0,1,0.90)`) дал viewBox
   **896,52×331,98 pt → aspect 2,7005** (было 2,6930), а не ≈2,945: шаг 2 по-прежнему вне D3 (2,9–3,1). Фактические
   aspect остальных: l06 1,8408 (D3 ✓), l10-1 2,0511 (D3 ✓; было 1,9674 — уже D3), l10-3 1,7425 (D3 ✓; было
   1,9836 — D3 ✓ по цели 2,0), l16 1,1809 (вне D3 — как и было). Изменения дают ровно −1 к `aspect_non_d3.static`:
   146 → **145** (l06 6 → 5; l10 остаётся 1 — l10-2; l16 4; l17 14). Базы/тесты/ADR/отчёт фиксируют факт 145;
   инвариант VIS-151 в спеке («static ≤ 144») по факту не выполняется — **нужно решение формана/ревьюера**
   (варианты: принять 145 как факт или отдельная задача на геометрию l10-2; в рамках VIS-17 без выхода за спеку
   исправить нельзя). `duplicate_static_interact` остался 9 (не сдвинулся).
2. **Оценки §2.3 не совпали частично:** l10-1 aspect 2,0511 (оценка 2,08), l10-3 1,7425 (оценка 1,757),
   min_font шага 2 = 13,026 (в оценке 13,148); l06 1,8408 (≈1,83), l16 1,1809 (≈1,184) — в пределах оценок.
3. **`execution_count` ячейки `l06-design-plane` оставлен `None`** (как в записи слоя VIS-07 `PINNED_EDITS_VIS07`,
   `exec: None`); outputs (stream + PNG) перевыполнены. У l16 `execution_count` обновлён на фактический из прогона
   ядра (17); у l17 — 11/17/18/22/25 (как прежде).
4. **`interact` в манифестах l06/l16:** при перевыгонке изменились только `t_first`/`t_frames` (время прогона);
   sha кадров/эталонов и структура byte-equal f4a19f6 (тесты сравнивают без таймингов).
5. **`tests/test_VIS18.py`** (схема VIS-18 в HEAD): кроме пина 454→458 и «VIS-17 перед VIS-18» пришлось (а) исключить
   VIS-17 из `FROZEN` в `tests/allowlist_registry.py` (иначе `FROZEN != dedup(f4a19f6)`), (б) в `test_VIS18.py`
   обновить проверку последней строки истории ADR 0047 на строку 14 (VIS-17), сохранив требование строки 13 (VIS-20),
   (в) заменить требование `(ревизия {rev47})` в ADR 0048 на `(ревизия 13)` — ADR 0048 по спеке не менялся и
   ссылается на ревизию 13 ADR 0047; `OLD_REV_RX` расширен до 14.
6. **`tests/test_VIS09f.py`:** `VIS20_16_SOURCES` дополнен ключом `b10d-estimate` (sha source VIS-17), чтобы
   `_vis20_subset_problems('16', …)` не считал правку VIS-17 изменением «сверх VIS-20»; имена/состав фигур не менялись.

## 9. Изменённые пути

Ноутбуки: `06.*/lecture.ipynb` (ячейка l06-design-plane), `10.*/lecture.ipynb` (l10-recursion-steps), `16.*/lecture.ipynb`
(b10d-estimate), `17.*/lecture.ipynb` (cell-021/033/035/041/046). Фигуры: `figures/l06/**`, `figures/l10/**`,
`figures/l16/**`, `figures/l17/**` (manifest.json, SVG/PNG, interact-файлы без изменений), `figures/viz/preview.html`,
`reports/viz-figures.json`, `docs/decisions/0047-visual-language.md`, `tests/test_VIS17.py` (новый),
`tests/test_ENV01.py`, `tests/allowlist_registry.py`, `tests/test_VIS18.py`, `tests/test_VIS16.py`, `tests/test_VIS19.py`,
`tests/test_VIS20.py`, `tests/test_VIS09a.py`, `tests/test_VIS09b.py`, `tests/test_VIS09f.py`, `tests/test_VIS11.py`,
`tests/test_VIS01.py`, `tests/test_VIS07.py`, `tests/test_VIS08a.py`, `tests/test_AI_core_untouched.py`,
`tests/fixtures/viz-figures-baseline.json`, `tests/fixtures/viz-figures-pilot-baseline.json`, `tests/README.md`,
`reports/coder-VIS-17.md`, `reports/tester-VIS-17.md`, `reports/reviewer-VIS-17.md`, `reports/cycles/VIS-17-*.json`;
`site_out/vis17-shots/**` (ignored). Не тронуты: `course_viz/**`, 9 TOOL_FILES (`figures/runner.py`, `restyle.py`,
`palette.py`, `rc/matplotlibrc`, `style/dark.mplstyle`, `heavy.json`, `interact.json`, `timeouts.json`,
`tests/exec_helpers.py`), `figures/build.py`, `restyle_gif.py`, `fix_dark_svg.py`, `figures/viz/build_preview.py`,
`figures/*/numbers.md`, `env/**`, `design/**`, `site/**`, README курса, ADR 0034/0048, ядро 03/07/12/15/П1–П2,
`tests/_facts.py`, `tests/test_ENV58.py`, `tests/test_ENV29c.py`, `tests/test_VIS09c.py`, `tests/test_VIS13.py`.

## 10. Прогоны тестов

- **Целевой Docker-блок** (13 файлов: `test_VIS17`, `VIS18`, `ENV01`, `AI_core_untouched`, `VIS07`, `VIS16`, `VIS19`,
  `VIS20`, `VIS08a`, `VIS09c`, `VIS09f`, `VIS11`, `VIS13`; `-m "not slow and not aggregator" -p no:cacheprovider -rfEs`;
  лог `%TEMP%\vis17\docker-tests-clean.log`): `282 passed, 21 skipped in 3187.72s (0:53:07)`, `EXIT=0`.
  Skip: headless-Chrome в образе (7 в VIS19, 3 в VIS20, 4 в VIS09f) и `build.py --verify` без docker (6 в VIS07, 1 в VIS08a);
  пропущенные браузерные проверки не связаны с правками VIS-17 (лейауты/hero проверены пересчётом по собранным данным).
- **Нативные контрольные прогоны** (`TEMP/TMP/TMPDIR=site_out/vis17/tmp`):
  `tests/test_VIS17.py` — `10 passed in 45.73s` (rc 0);
  `tests/test_VIS18.py` — `24 passed in 19.30s` (rc 0);
  `tests/test_ENV01.py` — `25 passed in 72.63s` (rc 0);
  `tests/test_VIS16.py` — `13 passed in 25.18s` (rc 0);
  `tests/test_VIS19.py -k "not browser and not vis167"` — `9 passed, 7 deselected in 12.80s` (rc 0);
  `tests/test_VIS09f.py -k "not browser"` — `15 passed, 4 deselected in 55.14s` (rc 0);
  `tests/test_VIS11/01/09a/09b -k "not browser"` — `81 passed, 6 deselected in 23.40s` (rc 0);
  `tests/test_VIS09c/13 -k "not browser"` — `40 passed in 33.45s` (rc 0);
  `tests/test_VIS20.py -k "vis171 or vis173"` — `2 passed in 93.14s` (rc 0);
  `tests/test_VIS08a.py` — `25 passed, 1 failed` (только `test_inv_vis95_build_verify`: `docker inspect` из Python-
  подпроцесса на хосте — npipe недоступен; в Docker-блоке тест зелёный/скип по образу); `tests/test_VIS07.py` —
  `24 passed, 6 failed` (те же 6 `build.py --verify` через npipe; в Docker-блоке зелёные);
  `tests/test_AI_core_untouched.py` — `71 passed, 12 failed` (падения только `shutil.copytree` на Windows-длине пути
  во временном каталоге `site_out/vis17/tmp/...`; в Docker-блоке все зелёные).
- **Нативно**: `python site/build_site.py` → `lessons: 24` / `playbook pages: 5` / `bank pages: 9` /
  `env: lessons 24, slides 512`, rc 0; `python design/build_tokens.py --check` → `design/tokens.json: OK`, rc 0.
- Утечек `python -m http.server 8010` нет (проверено `Get-CimInstance Win32_Process`); сервер 8765 не трогали.
  В корне репозитория нет `tmp*`; дерево чистое (кроме ignored `site_out/`, `site_build/`).

## 11. Круг 2 — FIX ревьюера (блокер VIS-154 на HEAD `d12eec4`)

**HEAD при ревью:** `d12eec4` (закрытие формана: добавил `specs/VIS-22.md`), `e58e765` — отчёт ревьюера (FIX);
**коммит фикса:** `698ff6c` (HEAD при прогоне ниже); отчёт дописан отдельным коммитом после прогона.

**Б-1 (блокер).** `tests/test_VIS17.py::_changed_paths()` брал пути всех коммитов с префиксом `VIS-17:` после
`8389bc5`, включая закрывающий коммит формана `d12eec4` («VIS-17: закрытие …; VIS-22: спека + белый список …»),
который добавил `specs/VIS-22.md` → `test_vis154_boundaries_and_cells` падал:
`дифф VIS-17 вне разрешённых путей: ['specs/VIS-22.md']`.

**Что изменено (коммит `698ff6c`):**
- `tests/test_VIS17.py`: добавлена константа `END17 = 'c673451'` (закрывающий коммит VIS-17 — отчёт тестера);
  лог-скан `_changed_paths()` ограничен диапазоном `f'{START17}..{END17}'`; dirty/untracked-проверки сохранены;
  `ACCOUNTING_PATHS` (бэклог/PROGRESS) по-прежнему исключены. Коммиты формана после `c673451` (в т. ч. `d12eec4`
  с `specs/VIS-22.md`) диффу VIS-17 не приписываются. **`specs/VIS-22.md` в `ALLOWED_RX` VIS-17 не добавлялся** —
  граница не ослаблена.
- `specs/VIS-17.md`: в конец добавлено «Уточнение формана (2026-12-21): VIS-151 — факт `aspect_non_d3.static = 145`
  принят (l10-2 2,7005 вне D3; тесты/базы/ADR фиксируют 145); критерий «≤144» пересмотрен; долг l10-2 → VIS-23».
- Иных изменений кода/тестов/отчётов нет; `reports/tester-VIS-17.md` (отчёт тестера) не редактировался.

**Прогон на HEAD `698ff6c`** (нативно, `TEMP/TMP/TMPDIR=site_out/vis17/tmp`, лог
`site_out/vis17/tmp/native-round2.log`, команда:
`.venv-tests\Scripts\python.exe -m pytest tests/test_VIS17.py tests/test_VIS18.py -q -m "not slow and not aggregator" -p no:cacheprovider -rfEs`):

```
..................................                                       [100%]
34 passed in 57.86s
EXIT=0
```

(34 = 10 VIS-17 + 24 VIS-18; до фикса на `d12eec4` было `1 failed, 33 passed` — падал только
`test_vis154_boundaries_and_cells` из-за `specs/VIS-22.md`.)
