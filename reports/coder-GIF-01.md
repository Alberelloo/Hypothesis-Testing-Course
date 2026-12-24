# GIF-01 — кодер: возврат работающих GIF-анимаций (l01, l02 ×2, l04)

**Спека:** `specs/GIF-01.md`. **Ветка:** main, база `a421bbd7`. **Жалоба заказчика 2026-12-24:**
«часть gif анимаций перестала работать (например в 1 лекции как это выглядит для бутстрепа)».

## 1. Что сделано

### 1.1 Ноутбуки: ровно 4 markdown-ячейки (одна строка `<img>` в каждой)

| Занятие | Ячейка | Было (VIS-08a, PNG-кадр) | Стало (как до `9cd68b78`, ENV-46) |
|---|---|---|---|
| 01 | `#44` (сейчас idx 56) | `assets/l01_bootstrap.png`, alt «Кадр анимации: …» | `<img src="assets/l01_bootstrap.gif" alt="Анимация: бутстреп-выборки и накопление распределения среднего" width="100%">` |
| 02 | `#33` (idx 66) | `assets/l02_power_n.png`, alt с числами | `<img src="assets/l02_power_n.gif" alt="Анимация: с ростом выборки распределения статистики сужаются, а мощность растёт" width="100%">` |
| 02 | `#99` (idx 151) | `assets/l02_peeking.png`, alt с числами | `<img src="assets/l02_peeking.gif" alt="Анимация: в A/A-тестах доля ложных прокрасов растёт с каждым днём подглядывания" width="100%">` |
| 04 | `k4vNwSIhtva4` (idx 38) | `assets/l04_bh.png`, alt «Кадр анимации: Холм идёт от малых p-value …» | `<img src="assets/l04_bh.gif" alt="Анимация: Холм останавливается на третьем p-value и отвергает две гипотезы, BH идёт справа и отвергает шесть" width="760">` |

- В каждой ячейке изменена только строка `<img>`; source ячейки совпадает с исходным (ENV-46) sha256:
  - 01 `#44`: `91b4db8aa4ba1fdaece0acab20e6a4924b51bf671f017d6a6564afd884c3e2b5`
  - 02 `#33`: `c7a6d741f0cd49bb4f45439fee71d67555fdb3d1fb766a9270bb042267e57afb`
  - 02 `#99`: `9c983e83e6d27bd06c7f67451df9af868294f70b062461583e8249aa1f408a93`
  - 04 `k4vNwSIhtva4`: `394c953863a2164faa35fa1e1924ec7c99f51e32f64be931c55f2b99f4ac9695`
- PNG-кадры `assets/<stem>.png`, `-light.png`, `-dark.png` остались в репозитории (ссылок из markdown нет).
- GIF-файлы и пары тем не тронуты; их sha совпадают с записями `PINNED_EDITS_46["files"]`.

### 1.2 Перевыгонка (Docker `course-tests:latest`, системный `py -3.13`, `TEMP=C:\vgif1`, `PYTHONUTF8=1`)

```
py -3.13 figures/build.py --lesson 1   # rc=0, figures: 17 light + 17 dark, interact: ok 1 (20 кадров)
py -3.13 figures/build.py --lesson 2   # rc=0, figures: 24 light + 24 dark, interact: ok 2 (40 кадров)
py -3.13 figures/build.py --lesson 4   # rc=0, figures: 6 light + 6 dark, interact: ok 3 (60 кадров)
py -3.13 figures/build.py --lesson 1|2|4 --verify   # verify l01/l02/l04: key … OK (rc=0)
```

Изменены только три манифеста; в каждом — только `notebook_sha256`, `cache_key` и тайминги interact
(`t_first`/`t_frames`); SVG/PNG-кадры/`numbers.md`/`reports/viz-figures.json`/`figures/viz/preview.html`
byte-equal (git status: только manifest.json у l01/l02/l04). `_verify_lesson == []` (--verify OK у 1/2/4),
`preview_problems == []` (VIS-96 тест зелёный; `report['fingerprint'] == e65132cd…c6d6e` не менялся,
`report['totals'] == 212/206/6/35/400/25/1262/23`).

| Манифест | `notebook_sha256` | `cache_key` |
|---|---|---|
| l01 | `6542b24f2b895f602f6d0ee448613b5337c73e2b0e1ef430c325ffdaaf104284` | `887dc92d1422732ff7db7ef2f714ea54766136fa9630fc0396aaaa6991729b42` |
| l02 | `093864fc41205fc7aa00950cf41460ced454e9fff5f3fef1faca6e1c7f65bb49` | `075b05f8e19d8e2490dc1190bae124f8fcbd6ea687933d577ccdb15f49ee41b6` |
| l04 | `b8d719a334d485a5d460fad9369cf79014ad312e636f701ea7fd227bf3e9f926` | `31463f016bdada4c48735b1e3a514b3398c826924f2b098d3043a98d87e5628b` |

`tool_sha256` у всех 24 = `732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458` (не менялся).

Собранный сайт (`py -3.13 site/build_site.py`, rc=0, `site_build/`): в `site_build/env/data` пары
`media` для этих 4 анимаций — gif light/dark, PNG-ссылок нет:
- `l01`: ячейка `i=56` → `{"assets/l01_bootstrap.gif": {light: notebooks/l01/assets/l01_bootstrap-light.gif, dark: notebooks/l01/assets/l01_bootstrap-dark.gif}}`
- `l02`: `i=66` → `l02_power_n.gif` (`…-light.gif`/`…-dark.gif`), `i=151` → `l02_peeking.gif` (пара)
- `l04`: `i=38` → `l04_bh.gif` (пара).

### 1.3 Тесты: VIS-92 переписан по факту (GIF-01.1…GIF-01.4)

`tests/test_VIS08a.py`:
- `GIF_STEMS` — (занятие, stem, оригинальный alt, width); `vis92_gif_ref_problems(nbs)` проверяет:
  ровно одна `<img src="assets/<stem>.gif">` с оригинальным alt/width в markdown и отсутствие
  `src="assets/<stem>(|-light|-dark).png"` на месте анимации.
- `test_inv_vis92_gifs_replaced_by_theme_frame_pairs` (имя сохранено для VIS-158.4) — 4 gif-ссылки
  с alt/width, gif-пары light/dark существуют и sha256 == ENV-46, PNG-кадры не удалены, PNG-ссылок нет.
- `test_inv_gif012_media_pairs_in_built_env_data(built_site)` — собранные `env/data/l01|l02|l04.json`
  отдают `media["assets/<stem>.gif"] == {light: notebooks/<slug>/assets/<stem>-light.gif, dark: …-dark.gif}`;
  детектор: подмена media на PNG-кадр — красный; gif-файлы есть в бандле.
- `test_inv_vis92_output_numbers_from_old_alt_confirmed` — числа старого alt (`0.316`, `93.5%`, `0.786`;
  `14`, `21.4%`) подтверждены выводом code-ячеек `def explore_power` / `false_positive_rate = []`;
  markdown-абзацы с анимацией (без тега `<img>`) — VIS-90 `numcheck`; детектор подмены `0.316` в выводе — красный.
- `test_inv_vis92_detector_left_gif_img_caught` (имя сохранено) — подмена gif→png / -light.png / -dark.png,
  снятие gif-ссылки и подмена alt «Анимация:»→«Кадр анимации:» — красные.
- `RESULT_MD` маркеры переведены на «Анимация: …»; `_md_number_text` для абзаца с анимацией берёт
  текст без тега `<img>` (атрибут width="100%" — не утверждение о выводе; alt GIF чисел не содержит).

`tests/test_AI_core_untouched.py`: **добавлен слой GIF-01** (`PINNED_EDITS_GIF01` — 4 ячейки, sha = исходная
GIF-разметка ENV-46), крючок `_pinned_gif01_cell_rec` в `_notebook_errors` и `_visgif01_cell_sha` в
liveness-проверке VIS-08A. Слой VIS-08A не ослаблен: 46 cells / 4 deleted / 18 files, историческая
проверка коммита `9cd68b78` сохранена. ENV-46-слой: 7 gif-файлов ×3 = 21 запись и их sha не тронуты.
Критерий 1 (`test_inv_1_core_bytes_equal_base`, 2 теста) — 2 passed. `-k "vis08a or vis26 or vis30 or vis25 or vis09"`
— 8 passed.

### 1.4 Каскад (только факты; детекторы сохранены)

- Реестр allowlist: новый блок `GIF-01` (3 rx: `specs/GIF-01.md`, `reports/(coder|tester|reviewer)-GIF-01.md`,
  `reports/cycles/GIF-01-.*.json`) перед `VIS-18` в `tests/allowlist_registry.py` и в `ALLOWED_RX`
  (`tests/test_ENV01.py`); FROZEN 439 не изменён (GIF-01 в список не-замороженных блоков, как VIS-17…VIS-21).
  Пины размера реестра 506 → 509: `test_VIS18.py` (+ пороги/позиции), `test_VIS21/22/23/24/25/27/29/30.py`,
  `test_VIS26_01/03/04/05/06/07/08/09/10/11/12/13/14/15/16/17.py` (assert `len(reg.flatten(...)) == 509`).
- `tests/test_VIS09f.py`: `NB_SHA['02']` → `093864fc…bb49`.
- `tests/test_VIS21.py`: `NB_SHA['l01']` → `6542b24f…4284`, `CACHE_KEY['l01']` → `887dc92d…9b42`;
  хвост реестра; manifest-тест допускает l02 как перевыгнанный штатно (фигуры byte-equal, interact без
  таймингов равен, меняются только notebook_sha256/cache_key/тайминги); манифесты прочих 19 — byte-equal.
- `tests/test_VIS24.py`: `NB02_SHA`, `L02_CACHE_KEY`; хвост реестра.
- `tests/test_VIS23.py`, `test_VIS24.py`, `test_VIS21.py`: в кумулятивные `ALLOWED_RX` добавлены пути GIF-01
  (notebook 01/02/04, figures/l01|l02|l04 manifest, spec/reports/cycles); хвост реестра VIS-21 → GIF-01 → VIS-18.
- `tests/test_VIS27.py::test_vis198_projection_only_outputs_ten_cells`: для l02 2 ячейки GIF-01
  (индексы 52 и 130 проекции) допущены как «изменился только source» (sha = слою GIF-01, прочие ключи = базе);
  `changed` не считает их «изменениями вне 10». `tests/test_VIS29.py` projection-обёртка зелёная.
- `tests/test_VIS26_01.py::_vis195_01_problems` (production): source `#44` допускается по sha GIF-01
  (прочие ключи — базе). `tests/test_VIS26_04.py::test_vis195_04_production`: source `k4vNwSIhtva4`
  допускается по sha GIF-01 (прочие ключи — базе).
- `tests/test_VIS30.py`: `READ_DIGEST['02'|'01'|'04']` обновлены по факту (GIF-разметка снова видима чтению:
  02 `960f72a2…091d`, 01 `c1fb0eb6…f5e3`, 04 `6bf07c74…612f`); `_vis205_problems` допускает ровно
  GIF-пары (VIS-08a PNG-кадр → GIF-01, по записям слоёв) в diff к git-базе BASES; числа видимых/слайдов/TOC
  не изменились. `DECK_DIGEST`, `TOC_DIGEST`, `CORPUS`, report/preview sha — без изменений.
- `tests/README.md`: обновлено описание VIS-92 и добавлен раздел GIF-01.

## 2. «Не ослаблено»

- VIS-92: проверка alt/width стала точной (полное равенство оригиналу), PNG-детектор и детектор alt/gif-ссылки
  добавлены; проверка чисел не удалена, а перенесена на вывод code-ячеек (`vis90_problems` + явные строки вывода).
- Слой VIS-08A: число записей/удалений/файлов и историческая проверка коммита не менялись; допуск — только
  по точному sha слоя GIF-01 (`_visgif01_cell_sha`), а не по «любому sha».
- ENV-46-слой и ENV-58/VIS-09c/f/VIS-16/17/… — без удаления проверок и детекторов; обновлялись только
  фактические sha/счётчики/позиции/кумулятивные whitelist-списки.
- FROZEN (439) не тронут; замороженные файлы `figures/runner.py`, `build.py`, `restyle*`, `palette.py`,
  `env/build.py`, `env/js/*`, `design/tokens.json`, `site/build_site.py`, `course_viz/**` — byte-equal.
- PNG-кадры и GIF-файлы не удалялись/не менялись; ядро 03/07/12/15/П1–П2 не тронуто.

## 3. Прогоны (нативно, `.venv-tests\Scripts\python.exe -m pytest -p no:cacheprovider`, `PYTHONUTF8=1`)

- `tests/test_VIS08a.py -q` → **27 passed, 1 failed**: единственный красный — `test_inv_vis95_build_verify`
  (docker недоступен из .venv-tests: `permission denied … dockerDesktopLinuxEngine`), известный пре-существующий;
  через `py -3.13 figures/build.py --lesson 1|2|4 --verify` — `OK` (Docker доступен системному Python 3.13).
- `tests/test_AI_core_untouched.py -q -k "vis08a or vis26 or vis30 or vis25 or vis09"` → **8 passed**;
  `-k "inv_1 or core_bytes"` → **2 passed**.
- `tests/test_ENV58.py -q` → **13 passed**.
- `tests/test_VIS30.py::test_vis205_reading_restored tests/test_VIS30.py::test_vis206_decks_preserved` → **2 passed**.
- `tests/test_VIS26_01.py::test_vis195_01_production tests/test_VIS26_04.py::test_vis195_04_production
  tests/test_VIS27.py::test_vis198_projection_only_outputs_ten_cells
  tests/test_VIS29.py::test_vis203_projection_green_without_run_outputs
  tests/test_VIS21::test_vis175_registry_vis21_block_and_frozen …` → соответствующие тесты passed после каскада.

### Пре-существующие красные (воспроизведены на чистом worktree HEAD `a421bbd7`, не наши)

Проверено на `git worktree add --detach C:\htc-head-check a421bbd7`: те же тесты красные на HEAD без наших правок:

- кумулятивные boundary-тесты `test_VIS21::test_vis176_boundaries_only_vis21_paths`,
  `test_VIS23::test_vis184_boundaries_only_vis23_paths`,
  `test_VIS24::test_vis186_boundaries_only_vis24_paths`,
  `test_VIS29::test_vis205_boundaries_and_nonweakening` — после MATH-01 (`df75af93`,`4fd2503b`,`a421bbd7`)
  в диффе вне whitelist: `README.md`, `docs/HANDOFF.md`, `env/css/app.css`, `env/js/render.js`,
  `env/presenter.html`, `env/read.html`, `practice-kit/kit/export.py` (наши пути добавлены в whitelist
  VIS-21/23/24, остались только эти 7 пре-существующих);
- `test_VIS25::test_vis192_boundaries_registry_adr`, `test_VIS25::test_vis191_freshness_and_browser`
  (ignored-скриншоты), `test_VIS26::test_vis196_master_boundaries` и package-boundary
  `test_VIS26_01/03/04/05/06/07/08/09/10/11/12/13/14/15/16/17` — boundary/frozen/include MATH-01
  (env-файлы) — красные на HEAD;
- `test_VIS16::test_inv_vis148_boundaries_and_frozen_areas`, `test_VIS17::test_vis153_report_baselines_preview`
  (ADR-ревизии 34/27 vs пины 33/26), `test_VIS19::test_vis164_left_align_and_nested_lists`,
  `test_VIS22::test_vis181_legends_outside_static`, `test_VIS22::test_vis182_cascade_boundaries_adr`,
  `test_VIS27::test_vis202_rebaseline_kept_tests_and_detectors`, `test_VIS28::test_vis200_scope_diff_and_frozen_bytes`,
  `test_VIS30::test_vis208_cascade_layers_boundaries` — красные на HEAD;
- `test_VIS22::test_vis181_browser_figures_and_screenshots` — нет скриншотов `site_out/vis22-shots` (Chrome-контур);
  `test_VIS28::test_vis199_l02_cell36_dom` + детектор — известные пре-существующие (заявлены в задании).
- `test_VIS17::test_vis154_boundaries_and_cells` до коммита краснел только из-за untracked `specs/GIF-01.md`
  (считает рабочее дерево); после коммита GIF-01 дифф задачи не VIS-17 — зелёный.
- `test_VIS18::test_vis158_diff_within_spec_and_required_paths` — аналогично: считает dirty-дифф, после
  коммита GIF-01 зелёный (проверяется отдельно).

## 4. Грабли / замечания

- Имена тест-функций VIS-92 в `test_VIS08a.py` сохранены (`test_inv_vis92_gifs_replaced_by_theme_frame_pairs`,
  `test_inv_vis92_detector_left_gif_img_caught`): `test_VIS18::test_vis158_test_functions_not_removed` требует
  сохранения базовых имён (VIS-158.4).
- Ноутбуки записаны через `json.dumps(..., ensure_ascii=False, indent=1) + "\n"` — формат совпадает с
  исходным байт-в-байт, поэтому дифф — ровно 4 строки.
- `.venv-tests` не может подключиться к Docker Desktop (`permission denied … npipe`); перевыгонка/--verify
  выполнялись системным `py -3.13`. Медленный набор и браузерные тесты не запускались (вне задачи).
- `figures/*/run-outputs.json` (ignored) перевыгонка могла перезаписать под новые outputs; в `git status`
  не попадают. `tests/test_VIS08a.py::test_inv_vis90_run_outputs_agree_with_notebook_outputs` и
  `test_VIS29::test_vis203_projection_green_without_run_outputs` зелёные.
