# Кодер VIS-21 — тёмная тема: контраст аннотаций на плашках — корпусной остаток (l01, l08, p3, l15)

Дата: 2026-12-23. Ветка `main`. База: `9c049ccc`. Спека: `specs/VIS-21.md` (VIS-174…VIS-176).
Полный цикл выполнен в одном лице (спека → фигуры → перевыгонка → тесты → отчёт → коммит), без под-агентов.

## 1. Что изменено в ноутбуках (4 ячейки, только source)

Правило (те же имена и текст, что в l17 после VIS-17): в ячейке определены `_wcag_contrast`, `_cell_ink`
(`#1a1a1a`/`#ffffff` — с большим WCAG-контрастом к фону) и `_annot_ink(ax, mesh)` (фон — facecolors
QuadMesh после `update_scalarmappable()`; текст аннотации ищется по позиции `(j+0.5, i+0.5)`; маскированные
ячейки пропускаются); фон ячейки `imshow` — цвет `ListedColormap` по значению. `restyle.py` не тронут:
`#1a1a1a` и `#ffffff` не «цвет роли темы» и не перекрашиваются в тёмной теме.

- **l15 `gen027`** (`15. Interleaving тестирование/lecture.ipynb`, **ядро 15**, разрешение заказчика):
  перед `fig, ax = plt.subplots(...)` вставлены три функции + `from matplotlib.colors import to_rgb`;
  после `sns.heatmap(gain_grid, annot=True, fmt='.1f', cmap='Blues', …)` — строка
  `_annot_ink(ax, ax.collections[0])`. Только цвет текста аннотаций: heatmap, данные, числа, подписи,
  `figsize` не менялись. `outputs`/`execution_count`/`metadata` не тронуты (source-only, как VIS-24).
  Слой ядра `tests/test_AI_core_untouched.py::PINNED_EDITS_VIS21` = `('15','gen027')` (source sha
  `1b68cbfd…5125c9`); guard-исключение `VIS21_GUARD` для `('01','Gf7CoFW24qyR')` и `('08','gen105')`
  (они в `CORE_KEYS` после VIS-26/30) и допуск в `_vis26_state_errors`.
- **p3 `cell-038`** (`П3. Тестирование в оффлайн/practice.ipynb`, практика — ADR 0033 допускает): те же
  три функции перед `fig, axes = plt.subplots(1, 2, …)`; после `sns.heatmap(mde, annot=True, …)` —
  `_annot_ink(axes[0], axes[0].collections[0])`. Второй подграфик (линейный) не затронут.
- **l01 `Gf7CoFW24qyR`** (`01. Статистика в Python. Бутстрап/lecture.ipynb`, heavy PNG): три функции перед
  секцией «6. Тепловая карта корреляций»; после `sns.heatmap(corr_df, mask=mask, annot=True, cmap='coolwarm',
  …)` — `_annot_ink(axes[5], axes[5].collections[0])`. Прочие 5 подграфиков, `figsize`, подписи не менялись.
  Перерисована пара PNG `Gf7CoFW24qyR-1-{light,dark}.png` (2577×1577 как прежде); `…-2` (pairplot) byte-equal.
- **l08 `gen105`** (`08. Графическое Тестирование/lecture.ipynb`, interact): три функции вставлены перед
  `def augmented_demo`; в функции `cell_fills = ['#ECECE8', BLUE, '#DD8452']`, `ax.imshow` использует
  `ListedColormap(cell_fills)`, а `ax.text(...)` — `color=_cell_ink(to_rgb(cell_fills[int(matrix[row, column])]))`
  вместо `'white' if matrix[row, column] else 'black'` (строка перенесена на две). Числа/подписи не менялись.
  Перевыгнаны все 6 кадров k (значения 1…6) и ref (7 SVG-пар, 14 файлов).

`figures/runner.py`, `restyle*.py`, `palette.py`, `course_viz/**`, `figures/build.py`, `build_preview.py`,
`env/**`, `design/**`, `site/**` — **не менялись**; `tool_sha256` `732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458`
прежний.

## 2. Перевыгонка только 01, 08, 15, П3 (Docker `course-tests:latest`, системный `py -3.13`)

Команда: `TEMP=C:\v21t; PYTHONUTF8=1; py -3.13 figures/build.py --lesson <NN>` (cwd = корень репо).
Длительности: l15 273,1 с (13 фигур, 2 interact); l01 190,2 с (17 фигур, 1 interact); П3 105,1 с (10 фигур);
l08 84,8 с (17 фигур, 2 interact). Все rc=0; `_verify_lesson` == [], `_manifest_ok` == True.
Ignored `figures/<slug>/run-outputs.json` после прогона удалены. Docker-тесты pytest не запускались.

### Контраст до → после (WCAG; факты из кода/сканов)

| фигура | пар (тема) | было | стало | факт min |
|---|---|---|---|---|
| l15 `gen027` (SVG, `cell_annotations`) | 9 × {light, dark} | light 9,771; **dark 1,138** (9 из 9 на светлых ячейках) | **11,237** обе темы | `#1a1a1a` на `#f7fbff`-ячейках / `#ffffff` на тёмно-синих |
| p3 `cell-038` (SVG) | 20 × {light, dark} | light 3,169; **dark 1,023** | **5,331** обе темы | `#ffffff` на средней синей ячейке |
| l01 `Gf7CoFW24qyR` (heavy PNG; исполнение кода ячейки + `restyle_dark`) | 3 × {light, dark} | light 11,01 (`.15`); **dark 1,13** (`#e8eaed` на светлых ячейках coolwarm) | **12,70** обе темы, чернила `#1a1a1a` | ячейки корреляций около 0 — светлые |
| l08 `gen105` (interact; фон — пиксель встроенного PNG кадра) | 14 файлов × 15 = 210 | **dark 49 пар < 3** (7 на каждый из 7 dark-файлов, min 1,02 — `#e8eaed` на `#ECECE8`); **light 16 пар < 3** (min 2,80 — `#ffffff` на `#DD8452`) | **210/210 ≥ 4,5**, min **4,84** (`#ffffff` на `#4c72b0`) | `#1a1a1a` на `#ECECE8` 14,69 / на `#DD8452` 6,21; `#ffffff` на `#4c72b0` 4,84 |

Корпусной скан `tests/test_VIS17.py::_corpus_bad()` по 24 static light/dark SVG: **bad == {}**, `DEBT = {}`
(было `{l15/gen027: 1.138, p3/cell-038: 1.023}`; l01/l08 — не SVG-скан, теперь меряются `test_VIS21`).
Чернила аннотаций на плашках ∈ {`#1a1a1a`, `#ffffff`}; `#e8eaed` на плашках нет. Детекторы (мутанты):
подмена `#1a1a1a`→`#e8eaed` в dark SVG l15/p3/кадра l08 → пары < 3; удаление вызова `_annot_ink` в l01 →
dark 1,13; перевёрнутое правило `_cell_ink` и «всегда тёмный» → ошибки юнит-теста; старые SVG/кадры
(`9c049ccc`) дают 1,138 / 1,023 / 1,02.

### Данные/геометрия не изменились

- l15/p3: `viewBox` (aspect 2,26 / 3,2145), все `<text>` (строки, числа), все заливки `<path>` (заливки/tick-цвета)
  равны базе; менялись только `fill` у `<text>` аннотаций.
- l08: `viewBox` (1,7517/1,7362/1,7503/1,7508/1,7527/1,7527/ref 1,7503), все `<text>` и base64 встроенного
  PNG (imshow-картинка) равны базе; менялись только `fill` у 15 аннотаций.
- l01: PNG 2577×1577 как прежде; source ячейки = старый + вставка правил и вызова `_annot_ink`.
  Source-инвариант проверен обратной заменой (байт-в-байт старый source) для всех 4 ячеек.

## 3. Манифесты и эталоны (факты, sha256)

| slug | `notebook_sha256` | `cache_key` | `manifest.json` sha |
|---|---|---|---|
| l01 | `e89bec30955c41add422793ad1f3c488adc5ce735132f199f0400846d8060411` | `93b272ddfb595cdb08c813c21f3438b4070e7483b53b9696a9ba64b6593d4708` | `cb090beb0a8182e1894547de81a28e329d877573d0e67c983b99453f24ea00a8` |
| l08 | `3cc918452dbc355d767d22d5bbdbf2a553de9c18967819a26640d00052a1d52e` | `284d0c0fbd54b8c43419d9559c44c176b6ee0f9bff435d11270890dbc5211e67` | `545a5ee223eafc5c9fd90dcdb0ca5bdf31417843368bb02dc6e25711afeb266a` |
| l15 | `e77020222fbaae19cf5019d043ad1543bf76ba81412ed14f4fb2e068b47e91f8` | `788101e1727ad1016739d7531c3aa37354759872946856f32962e802ac5ccf63` | `c956bcf03a88bc5eafb945659d55a36fdfd2d6308328fcbe1b8835dbca80659e` |
| p3 | `bb510096c862503199aac841c829c6c1718c8b580aca6fa26973c5a9082f58b7` | `1236733d7eb317cecb3de1e0679bd7d00243f0d356a61c68454a2d78765034c9` | `b306cd0c9217efec6900e507d28ce09ccd6ebfc2328d90e5156cbf39941bb8b3` |

У всех: `tool_sha256` `732dc7b6…1458` (прежний), `requirements_sha256` `cc94c7c2…c008`, `docker_image_id`
`sha256:b42878a2ac65…e905` — как в базе.

Изменённые фигуры:
- l15 `gen027-light.svg` `d0663e3833c4fc58332e456330855c306cd60321d5d4f3e912fc913a8f8eb9d3`,
  `gen027-dark.svg` `09de1521c6648e6590f18b36e6c0e6b5ad41e34ccb64888a3fcf0518102936c2`; прочие 12 фигур byte-equal.
- p3 `cell-038-light.svg` `cdc78d6ebf57c33afc44131d19676962e1b8074cbe163f9f20af428a943223eb`,
  `cell-038-dark.svg` `cfa3010fbe067b833beb304ec75619559e67435f6a1c0aae354da065abfdb89e`; прочие 9 byte-equal.
- l01 `Gf7CoFW24qyR-1-light.png` `08afc6ffd66117ec8466fb6acb249e4e26e820195ea49376ef95e4ab0bd33e10`,
  `Gf7CoFW24qyR-1-dark.png` `4a26dedf1d2bae519a2f0328fc05df84149b54f5f2258b6c447e857d119ef353` (формат png);
  `Gf7CoFW24qyR-2` и прочие 15 записей byte-equal; interact l01 — только тайминги.
- l08: все 17 фигур byte-equal; interact `gen105` — 14 файлов (`gen105__k__{0..5}-{light,dark}.svg` и
  `gen105__k__ref-…`), sha light/dark: k=1 `6e003f11…`/`6d3bf2ef…`, k=2 `dc2cd60e…`/`4fc55b45…`,
  k=3 `6c07f9a2…`/`af9bf2f7…`, k=4 `97417c5b…`/`0ac90dd9…`, k=5 и k=6 `7a0aed9c…`/`1b97fd85…`, ref =
  как k=3 (default); interact `gen069` — только тайминги (`t_first`/`t_frames`).
- Прочие 20 манифестов **byte-equal** базе `9c049ccc`.

Отчёт/эталоны (штатно): `pytest tests/test_VIZ_figures.py -m slow -k report_rebuild` (1 passed) —
`reports/viz-figures.json` sha `2e74d42657238f8b9ccac02fd93370f7ef4564370ca83b363f948d66cbd6e9f7`,
fingerprint `e65132cd7c1277b73207080f0adebe4aaa624534897d397e02cb6851e3b7dc6e`; totals
**212/206/6/35/400/25/1262/23** (без изменений); violations как в VIS-24: `aspect_non_d3` 140/375,
`foreign_color` 40/42, `kegel` 0/0, `duplicate_static_interact` 9, `missing_paragraph` 0; разделы
`lessons.{l01,l08,l15,p3}` отчёта **равны базе** (аспекты/нарушения/счётчики занятия не изменились).
`python figures/viz/build_preview.py` — `preview.html` 25232 байт, 77 пар light/dark; sha **не изменился**
`c1191e8bb83960e192fd40ff61d58c1391b1f973494b89bfeec9b8fc560d4a51` (= render(), `preview_problems == []`:
l01 PNG aspect/имена прежние). `tests/fixtures/viz-figures-baseline.json`: `after: "VIS-21"`, violations ==
отчёту, sha `b4bd6b8c638b79b4baf894ef0d85021537e1bd4997c899a3f71461a76460f07f`; пилотная база byte-equal.

Сборка сайта (`built_site` внутри `test_VIS21.py` / VIS-16/30/25/26): rc 0; layouts **161/297/32/19** (509),
герои **19** == списку; `_layout_problems == []`; `_hero_list` без изменений; deck-digest 01 изменился
только source `Gf7CoFW24qyR` (`94c1d267…` → `fa2df416300f28d556feb46d1e644a44b9033209e1a5f0a2e6d6db9103dd2e03`;
с базовым source == эталону dd16765 `be60215d…`), колода 01 — 26 слайдов; чтение 512 / колода 509;
reading-digest 01 `2a7b049c…` (изменена ровно одна видимая code-ячейка `478edd70…` → `2d1a3388…`).

## 4. Тесты и ре-бейзлайны (без ослабления)

- Новый `tests/test_VIS21.py` (13 тестов): VIS-174 (SVG l15/p3, l01 исполнением кода + restyle_dark, l08
  выборкой пикселя фона встроенного PNG, корпусной скан, юнит-правило/детекторы), VIS-175 (манифесты,
  отчёт/база/preview, сборка: layouts/герои/deck-digest 01, реестр), VIS-176 (границы, source-инвариант
  обратной заменой, слой AI-ядра, неослабление), guard заглушек.
- Реестр: блок `VIS-21` (4 rx) перед `VIS-18` в `tests/allowlist_registry.py` и `tests/test_ENV01.py`;
  `FROZEN` — `'VIS-21'` в исключении (439 исторических); `ALLOWED_RX` = **506** уникальных rx.
- `test_VIS18`: 506, хвост `[-1]=VIS-18, [-2]=VIS-21 (4), [-3]=VIS-24 (4), [-4]=VIS-23 (4), [-5]=VIS-29 (3),
  [-6]=VIS-30 (13), [-12]=VIS-17`, FROZEN-исключение; `rev47 == 24`; строки истории ADR 0047 сдвинуты
  (хвост 24 VIS-21 / 23 VIS-30 / 22…17 VIS-26); ADR 0048 — ссылка «текущая ревизия ADR 0047» 24
  (`docs/decisions/0048-slide-rules.md` в whitelist VIS-21/23/24).
- `test_VIS17`: `DEBT = {}`; `PLATE_DEBT` — только состав source-скана (4 фигуры вне 06/10/16/17, все
  починены и меряются test_VIS21), проверки `== PLATE_DEBT`; `after == 'VIS-21'`; ALLOWED_RX + VIS-21 пути;
  skip манифестов/ноутбуков l08/l15/p3; ADR rev 24.
- `test_VIS16`: манифесты l08/l15/p3 исключены из `notebook_sha256 == базе` (сверяются с текущим файлом);
  VIS16_ALLOWED_RX + VIS-21 пути; skip ноутбуков 08/15/П3; ADR rev 24.
- `test_VIS23/24/29/30/27`: `after`/`baseline` sha, report sha/fingerprint, реестр 506, хвост, VIS-21
  пути в whitelist (узко), core 15 — только gen027 source; VIS-30: `DECK_DIGEST['01']` и `READ_DIGEST['01']`
  новые + узкая проверка диффа чтения 01 (одна code-ячейка 478edd70…→2d1a3388…), 08/15/П3 в changed_lec,
  l01 манифест — ровно Gf7CoFW24qyR-1 PNG, ревизии ADR 24; VIS-27: skip l08/l15/p3, изменённые figures +
  VIS-21, baseline/report/fp sha, 506.
- `test_VIS25`: манифест l01 — допустим diff `figures` ровно Gf7CoFW24qyR-1; skip l08/l15/p3 в цикле;
  манифесты l01 vs dd16765 — ровно Gf7CoFW24qyR-1 PNG; реестр 506; ADR 24; ноутбуки 08/15/П3 в списке.
- `test_VIS26` + `_01/_03/_04/_05/_06/_16`: ADR rev 24, 'ревизия 24', 506, report/baseline/fp sha, мутант
  ревизии `ревизия 24`→`ревизия 23`; `changed_lec` + 08/15/П3; VIS-21 пути в ALLOWED_DIFF_RX (l08/.+, l15,
  p3, l01 PNG, манифесты); замороженные figures: ожидаемые файлы VIS-21 вырезаются с проверкой; в
  `_vis195_01_problems`/`test_vis196_01` source `Gf7CoFW24qyR` допускается только с sha VIS-21.
- `test_VIS22`: ADR-пины 24 (`_adr_problems`: rev47, шапка, строки VIS-25/VIS-26), 506, мутант 24→23.
- `test_VIS07`/`test_VIS08a`: допуск `after == 'VIS-21'`; в VIS08a — узкий допуск source по `_vis24_cell_sha`/
  `_vis21_cell_sha` в `test_inv_vis97_core_layer_and_sources` (плюс `test_inv_vis96` after).
- `test_VIS09c`: `_core_bytes_problems` — для 15 разрешена только source-правка `gen027` с sha VIS-21
  (остальные ключи/ячейки/метки — прежняя строгость); 25 passed.
- `test_VIS09f`: VIS-21 whitelist (spec/test/отчёты); ноутбуки 08/15/П3 — новый branch; `site/build_site.py`
  (пре-существующее красное после README-PR) не трогали.
- `test_AI_core_untouched`: слой `PINNED_EDITS_VIS21` (`('15','gen027')` = source sha `1b68cbfd…5125c9`,
  new 0), `_vis21_cell_rec/_vis21_cell_sha/_pinned_vis21_cell_rec/_pinned_vis21_layer_errors`; hook в
  `_notebook_errors` (приоритет после VIS-24); `VIS21_GUARD` (01 Gf7CoFW24qyR `2d1a3388…`, 08 gen105
  `01f313cf…`) — допуск в общем коде-ячейке и в `_vis26_state_errors` (01 метка VIS-26).

## 5. Визуальная проверка (Chrome headless, 1280×900, обе темы)

Скриншоты (ignored, для человека): `site_out/vis21-shots/*-{light,dark}.png` (HTML-страницы с фигурой на
подложке `#ffffff`/`#1f2126`; CSS max 96vw/96vh) и `facts.json` (rc/size/bg). Сняты: l15 `gen027`,
p3 `cell-038`, l08 `gen105__k__2` (кадр k=3), l01 `Gf7CoFW24qyR-1` — обе темы.

| тема | что видно | вердикт |
|---|---|---|
| l15 light/dark | 3×3 Blues: на светлых ячейках `#1a1a1a`, на тёмно-синей `#ffffff`; подписи осей/цветовая шкала читаемы | читаемо, контраст min 11,24 |
| p3 light/dark | матрица MDE: тёмные чернила на светлых, белые на тёмно-синих; второй график (линии BLUE) не изменился | читаемо, min 5,33 |
| l08 light/dark | 5×3 плашки: `#1a1a1a` на `#ECECE8`/`#DD8452`, `#ffffff` на синих; цифры p-value читаемы (длинные значения по-прежнему чуть подрезаны соседними — исходная геометрия, не VIS-21) | читаемо, min 4,84 |
| l01 light/dark | подграфик 6 (матрица корреляций): аннотации `#1a1a1a` на светлых coolwarm-ячейках; прочие 5 подграфиков не изменились | читаемо, min 12,70 |

## 6. Коммиты (ветка main)

- `007f97d7` — реализация: ноутбуки 01/08/15/П3 (source 4 ячеек), фигуры и манифесты 01/08/15/П3,
  отчёт/база, ADR 0047 (рев. 24), тесты VIS-174…176 (`tests/test_VIS21.py`), реестр 506, слой AI-ядра,
  ре-бейзлайн фактов, `specs/VIS-21.md`.
- `85c9776a` — отчёты ролей (кодер/тестер/ревьюер PASS VIS-174…176), цикл и фиксы ре-бейзлайна
  (whitelist VIS-21/23/24: `tests/test_VIS09c.py`; `rev47 == 24` в test_VIS18).
- `fde500d3` — ре-бейзлайн хвостов: история ADR 0047 (строка 24 — VIS-21), ссылка ADR 0048 на ревизию 24,
  whitelist VIS-21/23/24 (`docs/decisions/0048-slide-rules.md`).
- финальный коммит отчётов тестера/ревьюера (фактические логи) — см. `git log`.

## 7. Примечания / грабли

- Docker-перевыгонка: только системный `py -3.13`, `TEMP=C:\v21t`, `PYTHONUTF8=1`, cwd = корень
  (.venv-tests Python не имеет доступа к docker npipe).
- Нативные pytest: `TEMP/TMP/TMPDIR=site_out\v21t` (в C:\v21t .venv-tests Python не пишет — tempfile падал
  бы в корень); `-p no:cacheprovider`; после прогонов `pytest-of-*`/`tmp*` в корне нет.
- Chrome из `.venv-tests` Python (subprocess) не мог создать профиль (PermissionError/rc 21) — сняли
  из PowerShell напрямую (`--headless=new --no-sandbox --user-data-dir=C:\v21t\chrome-*`), HTML готовил Python.
- **Пре-существующие (не VIS-21):** `test_VIS22.py::test_vis181_browser_figures_and_screenshots` и
  `test_VIS25.py::…browser` — нет ignored-снимков `site_out/vis22-shots/*`/`vis25-shots/*`;
  `test_VIS08a.py::test_inv_vis95_build_verify` (docker inspect из .venv-tests — среда, в Docker-блоке зелёный);
  `test_VIS09f.py::test_inv_vis134_boundary_task_diff_and_frozen_corpus` — `site/build_site.py` после README-PR
  (README-PR не трогали).
- `l08 gen105`: кадры k=5 и k=6 по данным совпадают (набор добавленных гипотез не растёт), поэтому их sha
  равны; default-кадр совпадает с ref — как в базе.
- `l01 Gf7CoFW24qyR` — два вывода (`-1` рисунок с heatmap, `-2` pairplot); перерисована только пара `-1`.
