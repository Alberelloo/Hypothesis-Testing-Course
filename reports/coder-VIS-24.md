# Кодер VIS-24 — χ² на 02-19: читаемость после выноса легенд

Дата: 2026-12-23. Ветка `main`. База: `e0466f4e`. Спека: `specs/VIS-24.md` (VIS-185, VIS-186).
Полный цикл выполнен в одном лице (спека → фигура → перевыгонка → тесты → отчёт → коммит), без под-агентов.

## 1. Что сделано

- **Выбрано:** «крупнее фигура в той же раскладке» (не 2 слайда): одна идея χ²-теста остаётся на слайде 02-19
  (text-раскладка, 432 знака), разбиение меняло бы разметку/колоду (28 → 29 и весь каскад VIS-25/26/30).
- **Ноутбук 02** (`1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb`),
  ячейка `JNAjYPDtFpqr` (idx 110, функция `plot_chi2_results`), только **source** (JSON-модель, CRLF):
  - `figsize=(20, 6)` → **`figsize=(21.5, 6)`**;
  - удалены `ax_counts.legend(... bbox=-0.82)` и `ax_relative.legend(... bbox=-0.66)` из середины функции;
  - после `plot_pvalue_cdf(...)`: `ax_pvalues.title.set_fontsize(plt.rcParams['axes.titlesize'])`,
    `ax_pvalues.get_legend().remove()`; `plt.suptitle(subtitle, y=1.02)` без `fontsize=14`;
  - `plt.tight_layout()`; затем петля по трём осям:
    `ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.52), ncol=2, frameon=False, borderaxespad=0.0,
    fontsize=0.9 * plt.rcParams['legend.fontsize'])` — легенды создаются ПОСЛЕ `tight_layout`, подписи и число
    легенд прежние (VIS-181 `WANT_LEGENDS` сохранены).
  - `outputs`/`execution_count`/`metadata` и общий helper `plot_pvalue_cdf` (другие фигуры) не тронуты.
- **Перевыгонка только l02**: `py -3.13 figures/build.py --lesson 02` (Docker `course-tests`, `TEMP=C:\v24t`,
  `PYTHONUTF8=1`, cwd=корень): rc=0, `figures: 24 light + 24 dark`, `interact: ok 2 (40 кадров)`; изменены только
  `figures/l02/JNAjYPDtFpqr-{light,dark}.svg` и `figures/l02/manifest.json`; `--verify` OK. Ignored
  `figures/l02/run-outputs.json` после прогона удалён (чистый клон; как VIS-23).
- **Штатно пересобраны**: `reports/viz-figures.json` (`pytest tests/test_VIZ_figures.py -m slow -k report_rebuild`
  — 1 passed), `figures/viz/preview.html` (`python figures/viz/build_preview.py` — 77 пар), baseline
  `tests/fixtures/viz-figures-baseline.json` (`after: "VIS-24"`).
- **Тесты**: новый `tests/test_VIS24.py` (9 тестов; VIS-185/186); реестр `VIS-24` (4 rx) перед `VIS-18`,
  `FROZEN` без VIS-24 (439 исторических), `test_ENV01.ALLOWED_RX` = `flatten(BLOCKS)` = **502**; пины 498→502,
  хвост, report sha/fp, preview sha, baseline sha/after, source sha, манифест l02; слой `PINNED_EDITS_VIS24`
  в `test_AI_core_untouched.py`; ADR 0047 — только факт в аддендуме D3 (ревизия 23); `tests/README.md` — секция VIS-24.
- **Визуальная проверка**: скриншоты 1280×900 обеих тем `site_out/vis24-shots/l02-19-chi2-{light,dark}.png`
  (Chrome headless через CDP, как VIS-19/25) и факты `site_out/vis24-shots/facts.json`.

## 2. Факты (до → после, из вывода кода/сборки/браузера)

| факт | было (e0466f4e) | стало |
|---|---|---|
| `figsize` χ²-фигуры | (20, 6) | **(21.5, 6)** |
| viewBox light/dark | 1323,46 × 759,01 pt | **1624,16 × 540,96 pt** |
| aspect | 1,7437 (D3 1,8 ± 0,1) | **3,0024** (D3 3,0 ± 0,1) |
| `min(font-size)` (light+dark) | 13,026 | **21,142944** |
| VIS-6 `max × 900 / viewBox_w` | 18,425 | **13,018** (≥ 13) |
| фигура на слайде (формула CSS, canvas px) | 818 × 469 | **1421,3 × 473,4** (77,9 % ширины тела; 55 % высоты) |
| min-кегль при 1280×900 (формула) | 5,42 CSS px | **12,33 CSS px** |
| Chrome 1280×900: `img` | — | **939,45 × 312,91 CSS px** (1409,2 × 469,4 canvas-eq; 77,3 % тела) |
| Chrome: min-кегль на слайде | — | **12,23 CSS px** (21,143 × 939,45 / 1624,16) |
| Chrome: layout / fill | text | **text**; fill **0,961** (≥ 0,5) |
| легенды | 3 (вне осей, bbox −0,82/−0,66/−0,42) | **3** вне осей (`(0.5,-0.52)`), подписи == VIS-181, зазоры 88/66 pt |
| `aspect_non_d3.static` | 140 | **140** (было и стало в D3; l02 `aspect_non_d3` = 12 — как в базе) |
| `aspect_non_d3.interact`; `foreign_color`; `kegel`; `duplicate`; `missing_paragraph` | 375; 40/42; 0/0; 9; 0 | без изменений |
| totals | 212/206/6/35/400/25/1262/23 | без изменений |
| layouts корпуса | 161/297/32/19 (509) | без изменений |
| герои | 19 | без изменений (χ² не герой) |
| слайд 02-19 | text / 1 фигура / 432 знака | без изменений |
| deck-digest 02 (VIS-30) | `9d3511c4…a24f2` | **`3bbb240a…2aac0e`** (изменился только source χ²-ячейки; с базовым source == прежнему) |
| reading-digest 02 | `c9d82ff2…9fd16` | **`169f85f8…6e0f`** (одна видимая code-ячейка изменена — χ²) |
| fingerprint отчёта | `5828b093…5885` | **`d6eef311bac23c30fbe5254c74bf204bf2eda46bff94171814cdcbe2da3d171d`** |
| sha256 `reports/viz-figures.json` | `13adc36a…4468` | **`a3bba70fb419fef20bd129c8af1a8e372bd6851f54f3543ab47ccab49b76bac9`** |
| sha256 `figures/viz/preview.html` | `d19993bc…829d` | **`c1191e8bb83960e192fd40ff61d58c1391b1f973494b89bfeec9b8fc560d4a51`** |
| sha256 baseline | `22d021b3…b5a3` (after VIS-23) | **`c722824e64c8c951b4eb30764fa86812275b9815d8d0a812506e43b838bafac1`** (after VIS-24) |

### Манифест l02 (новый)

- `notebook_sha256` = `6d3a7e9d1bf57cc2d2c007f037755ee622d7c8a3e86ccb4036f3ae1409894404`
- `cache_key` = `4cd73b8c1f8e3445e12c85fcc519f8f974db55a528fb87806797835acaeac602` (было `509f59ec…ad52`)
- `tool_sha256` = `732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458` (не менялся)
- `requirements_sha256` = `cc94c7c285d2541e9f73cae760871c5adfba781fbbcdd82854a23f26b188c008` (не менялся)
- `docker_image_id` = `sha256:b42878a2ac6556eb5e4995576c89e364487d7529d0b577089d215c3ac49de905` (не менялся)
- `JNAjYPDtFpqr-light.svg` sha `6e87f533a6864349d1d6b9680adf3fbee39441b29d3ce149780d2dba4a33706d`
- `JNAjYPDtFpqr-dark.svg` sha `3afcbd42cd41326bf5c0f88002b5a7220e658b1cae869f7e827e486fc9929ea6`
- прочие 23 фигуры и interact — byte-equal базе.
- source `JNAjYPDtFpqr` sha256 = `c5936eaeb74f0f3b972416f01460e700edc0a83fec0e346d77176c932859727c`
  (было `5e39ed8e…eab0`).

## 3. Изменённые пути

Ноутбук 02 (только source ячейки `JNAjYPDtFpqr`); `figures/l02/JNAjYPDtFpqr-{light,dark}.svg`;
`figures/l02/manifest.json`; `reports/viz-figures.json`; `figures/viz/preview.html`;
`tests/fixtures/viz-figures-baseline.json`; `docs/decisions/0047-visual-language.md`; `tests/README.md`;
`specs/VIS-24.md`; `tests/test_VIS24.py`; `tests/allowlist_registry.py`; `tests/test_ENV01.py`;
`tests/test_AI_core_untouched.py`; `tests/test_VIS07.py`; `test_VIS08a.py`; `test_VIS09f.py`; `test_VIS16.py`;
`test_VIS17.py`; `test_VIS18.py`; `test_VIS22.py`; `test_VIS23.py`; `test_VIS25.py`; `test_VIS26.py`;
`test_VIS26_01.py`; `test_VIS26_03.py`; `test_VIS26_04.py`; `test_VIS26_05.py`; `test_VIS26_06.py`;
`test_VIS26_16.py`; `test_VIS27.py`; `test_VIS29.py`; `test_VIS30.py`; отчёты ролей/цикл.
Ничего в `figures/runner.py`, `restyle*.py`, `palette.py`, `build.py`, `build_preview.py`, `course_viz/**`,
`env/**`, `design/**`, `site/**`, `tests/viz-figures-config.json`, ядре 03/07/12/15/П1–П2 не тронуто
(`tests/test_VIS24.py::test_vis186_boundaries_only_vis24_paths`).

## 4. Ре-бейзлайны (только факты; детекторы сохранены)

- Реестр: `('VIS-24', 4 rx)` перед `VIS-18`; `FROZEN` — `'VIS-24'` в исключении (439 исторических);
  `ALLOWED_RX` в test_ENV01 — 4 строки; 498→502 везде (test_VIS18/22/23/25/26*/27/29/30).
- `test_VIS18`: 502, хвост `[-1]=VIS-18, [-2]=VIS-24 (4), [-3]=VIS-23 (4), [-4]=VIS-29 (3), [-5]=VIS-30 (13),
  [-11]=VIS-17`, FROZEN-исключение.
- `test_ENV01.ALLOWED_RX` — 4 строки; ENV01E зелёный.
- `test_VIS23`: 502, хвост (`[-2]=VIS-24, [-3]=VIS-23, [-4]=VIS-29, [-5]=VIS-30`), baseline `after 'VIS-24'`,
  report/preview/fp, l02-манифест сверяется с e0466f4e (меняется только JNAj + sha/cache/timings), ALLOWED_RX
  дополнен VIS-24 (свой boundary-тест видит дифф от b682209).
- `test_VIS22`: 502; в diff-loop ноутбука 02 допущен source χ²-ячейки по записи `PINNED_EDITS_VIS24`
  (затем — снова строгая сверка sha); остальное как прежде.
- `test_VIS25`: 502; в loop чужих манифестов ветка `l10` приведена к факту VIS-23 (l10-шаг 2 + тайминги
  interact — пре-существующее расхождение: VIS-23 не обновил эту ветку, `test_VIS25` с тех пор падал на
  `figures/l10/manifest.json` до браузерной части; исправлено узко по факту VIS-23).
- `test_VIS26`/`_01`/`_03`/`_04`/`_05`/`_06`/`_16`: 502; report sha/fp/preview sha; baseline sha (было
  byte-equal PKG_BASE — с VIS-23 это уже неверно: `after` стал VIS-23, теперь VIS-24); boundary: дифф от
  PKG_BASE включает VIS-23 (ноутбук 10, figures/l10, specs/tests/отчёты VIS-23) и VIS-24 (ноутбук 02,
  figures/l02 JNAj, specs/tests/отчёты VIS-24); all_lec + '10'; frozen-списки + `figures/l10/manifest.json`;
  05 — preview sha/фильтр (пре-существующее: не фильтровался с VIS-30); 06 — проверка l*-фигур diff == VIS-23/24;
  `_01` — ветка l10 по факту VIS-23, l02-манифест: ровно JNAjYPDtFpqr.
- `test_VIS27`: 502; baseline sha/after, report sha/fp; источник l02[110] = sha VIS-24 (`VIS24_L02_CELL_SHA`),
  outputs/прочие ключи = VIS-27/базе; изменённые figure-файлы l02 = JNAj light/dark + manifest l02;
  манифест l02: diff ⊆ {sha, cache, figures, interact}, изменена ровно запись JNAj; в `test_vis198_*` список
  изменённых figures расширен JNAj-парой.
- `test_VIS29` VIS-205: дифф VIS-24 вынесен в свой boundary-тест (по границе e0466f4e) и исключён из проверок
  VIS-29; ноутбуки 10 и 02 — свои тесты; 502, хвост.
- `test_VIS30` VIS-205/206/208: reading-digest 02 = новый факт (`169f85f8…`) + узкая проверка «изменена ровно
  одна видимая code-ячейка (5e39ed8e… → c5936eae…)»; deck-digest 02 = новый факт (`3bbb240a…`) + проверка
  возврата к эталону dd16765 при базовом source; манифест l02 в VIS-208/`_26_01`: diff ⊆ {sha, cache,
  figures, interact}, изменена ровно запись JNAj; report/preview/fp/baseline pins; 502, хвост.
- `test_VIS07`/`test_VIS08a`: `after` допускает `'VIS-24'`.
- `test_VIS17`: `after == 'VIS-24'`; `aspect_non_d3.static` остаётся 140; ALLOWED_RX + VIS-24 пути.
- `test_VIS16`: VIS16_ALLOWED_RX + VIS-24 пути (specs/VIS-24.md, test_VIS23/24/29, отчёты VIS-24); VIS-148
  по-прежнему зелёный (якорь sha ноутбука 02 — `VIS09F_NB_SHA['02']` = новый факт).
- `test_VIS09f`: `VIS09F_NB_SHA['02']` = `6d3a7e9d…14404` (VIS-24: source χ²-ячейки; outputs не тронуты).
- `test_AI_core_untouched`: новый слой `PINNED_EDITS_VIS24` (`("02","JNAjYPDtFpqr")` = sha VIS-24; 1 ячейка,
  new {}), `_vis24_cell_rec/_sha`, `_pinned_vis24_cell_rec/_layer_errors`; ветка в `_notebook_errors` перед
  `vis22`; допуск `_vis24_cell_sha` в guard'ах VIS-22 и VIS-08a; детектор мутанта source VIS-24 и обновлённый
  мутант VIS-22 (`bbox_to_anchor=(0.5, -0.52)` → `(0.5, 0.98)`).

## 5. Визуальная проверка

Скриншоты (ignored, для человека): `site_out/vis24-shots/l02-19-chi2-light.png`,
`site_out/vis24-shots/l02-19-chi2-dark.png` (Chrome headless, 1280×900, CDP; факты — `facts.json`).

| тема | что видно | вердикт |
|---|---|---|
| light | заголовок «χ²-тест», 4 тезиса, под ним 3 панели (наблюдаемые/ожидаемые частоты, доли, накопленные доли p-value) 939×313 CSS px; легенды под осями, раздельно (зазоры 88/66 pt в SVG), не перекрывают подписи осей и данные; подписи читаемы | читаемо, налезаний/обрезки нет |
| dark | те же панели/подписи цветами тёмной темы (#e8eaed и данные); легенды вне осей; текст и подписи осей читаемы | читаемо, налезаний/обрезки нет |

Машинная часть: `test_VIS17.geometry_problems(light/dark, want_legends=all)` == [], `_vis181_legend_problems`
== [] (наборы подписей прежние), area-детектор «легенда внутри осей» — красный (тест VIS-185). Chrome:
`layout=text`, `fill=0,961`, `minNonScript=20`, `errors` нет.

## 6. Примечания / грабли

- **Пре-существующие красные (не VIS-24, воспроизведены):**
  - `test_VIS22.py::test_vis181_browser_figures_and_screenshots` и
    `test_VIS25.py::test_vis191_freshness_and_browser` падают на отсутствии ignored-снимков
    `site_out/vis22-shots/*.png` / `site_out/vis25-shots/*.png` (не пересоздавались по указанию).
  - Пакеты VIS-26 (03/04/05/06/16/01) и `test_VIS25` с момента VIS-23 не были ре-бейзлайнены под факты
    VIS-23 (baseline `after` / l10-манифест / boundary whitelist) — исправлено узко в этом цикле
    (см. §4), без ослабления проверок.
- **TEMP**: `.venv-tests` Python не может писать в `C:\v24t` → для pytest `TEMP/TMP/TMPDIR=site_out\v24t`;
  для Docker-перевыгонки — `C:\v24t` (системный `py -3.13`). После прогонов удалить `pytest-of-Ivano`/`tmp*`
  из корня, если появились.
- `figures/l02/run-outputs.json` (ignored) перевыгонка создала под новую геометрию; outputs ноутбука не
  синхронизировались (вне VIS-24) — артефакт удалён после прогона (как VIS-23 для l10).

## 7. Команды прогонов (нативно, TEMP=`site_out\v24t`, PYTHONUTF8=1, `-p no:cacheprovider`)

См. `reports/tester-VIS-24.md` (логи и последние строки).
