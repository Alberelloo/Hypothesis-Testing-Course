# Кодер VIS-23 — l10-recursion-steps шаг 2: aspect 2,70 → 3,0 (D3)

Дата: 2026-12-23. Ветка `main`. База: `b682209`. Спека: `specs/VIS-23.md` (VIS-183, VIS-184).
Полный цикл выполнен в одном лице (спека → фигура → перевыгонка → тесты → отчёт → коммит), без под-агентов.

## 1. Что сделано

- **Ноутбук 10** (`1. Дизайн и анализ экспериментов/10. Futility-анализ/lecture.ipynb`), ячейка
  `l10-recursion-steps` (idx 33): только **source**, один литерал
  `figsize=(12.0, 4.5)` → **`figsize=(13.9, 4.5)`** (шаг 2, `plt.subplots(1, 2, …)`). Остальной код
  (аннотации, `ymax = pe.max() * 2.0`, позиции, `tight_layout(rect=(0, 0, 1, 0.90))`, `suptitle`,
  `plt.show()` ×3), все `outputs`/`execution_count`/`metadata` — без изменений. diff ноутбука — 1 строка.
- **Перевыгонка только l10**: `py -3.13 figures/build.py --lesson 10` (Docker `course-tests:latest`,
  `TEMP=C:\v23t`, `PYTHONUTF8=1`): rc=0, `figures: 3 light + 3 dark`, `interact: ok 3 (60 кадров)`.
  Изменены только `figures/l10/l10-recursion-steps-2-{light,dark}.svg` и `figures/l10/manifest.json`;
  шаги 1/3 и interact-файлы byte-equal базе.
- **Штатно пересобраны**: `reports/viz-figures.json` (`pytest tests/test_VIZ_figures.py -m slow -k
  report_rebuild` — 1 passed), `figures/viz/preview.html` (`python figures/viz/build_preview.py`),
  `tests/fixtures/viz-figures-baseline.json` (`after: "VIS-23"`, violations = факт отчёта).
- **Тесты**: новый `tests/test_VIS23.py` (9 тестов, VIS-183/184); ре-бейзлайн фактов в
  `test_VIS17/18/22/25/26*/27/29/30/07/08a/16`, реестр `VIS-23` (4 rx) перед `VIS-18`, `FROZEN` без VIS-23
  (439 исторических), `test_ENV01.ALLOWED_RX` = `flatten(BLOCKS)` = **498**.
- **ADR 0047** — только факт в аддендуме D3 (ревизия не менялась: 23; нового решения нет, D3 не
  пересматривается). `tests/README.md` — описание `tests/test_VIS23.py` и история правок VIS-23.
- **Визуальная проверка**: скриншоты обеих тем `site_out/vis23-shots/l10-2-{light,dark}.png` (ignored;
  Chrome headless; dark — на тёмной подложке `#1f2126`). Таблица — §5.

## 2. Факты (до → после, из вывода кода/сборки)

| факт | было (b682209) | стало |
|---|---|---|
| `l10-recursion-steps-2` viewBox light/dark | 896,516 × 331,977 pt | **1010,965 × 335,496 pt** |
| aspect `l10-recursion-steps-2` | 2,7005 (вне D3) | **3,0133** (D3 3,0 ± 0,1 ✓) |
| `min(font-size)` шага 2 (light+dark) | 13,026 | **13,026** (≤ 13,0 не опускался) |
| VIS-6 `max × 900 / viewBox_width` | — | **26,23** (≥ 13) |
| шаги 1 / 3 (aspect) | 2,0511 / 1,7425 | 2,0511 / 1,7425 (byte-equal) |
| `aspect_non_d3.static` (отчёт) | **141** | **140** |
| `aspect_non_d3.interact` | 375 | 375 |
| `lessons.l10.aspect_non_d3` | 1 | **0** |
| `foreign_color` static/interact | 40/42 | 40/42 |
| `kegel` static/interact; `missing_paragraph`; `duplicate_static_interact` | 0/0; 0; 9 | 0/0; 0; 9 |
| totals | 212/206/6/35/400/25/1262/23 | без изменений |
| layouts корпуса | 161/297/32/19 (509) | без изменений |
| герои | 19 | без изменений (l10-героев нет) |
| `l10[13]` layout | columns | columns (пересчёт `_recompute_layouts` совпадает) |
| fingerprint отчёта | `8b878a4b…caa8` | **`5828b093fd8dac4adf51c0553f212057dbda31b2a7f348e33116aca7671a5885`** |
| sha256 `reports/viz-figures.json` | `cbbe2ed3…e36b` | **`13adc36a4a315d5f1553d9e7e1e6738db7db101ba3634bbfc0ab16cc0a3b4468`** |
| sha256 `figures/viz/preview.html` | `d19993bc…829d` | `d19993bc…829d` (**не изменился**: l10 не входит в превью) |
| sha256 baseline | — | `22d021b399696da5e565154b7e552194664f5d392042ba820157c62abdb2b5a3` |

**Важно о числе из бэклога:** в записи VIS-23 указано «`aspect_non_d3.static = 145` → ≤144», но 145 — факт
момента VIS-17. После VIS-22/25/26/30 в актуальном отчёте на базе `b682209` стоит **141**
(`reports/viz-figures.json`, `viz-figures-baseline.json after "VIS-26"`). Поэтому фактически **141 → 140**
(а не 145 → 144); все пины обновлены по факту.

### Манифест l10 (новый)

- `notebook_sha256` = `2a1a24bdd9269c1b56ea66790a2273af40b92481c5651fc9da3fd0da0b416d24`
- `cache_key` = `440f213561994a0f5480a9eb7bf29788d4fee95e93c67cdfe2e501e36ea64e73` (было `b124248c…f675`)
- `tool_sha256` = `732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458` (не менялся)
- `requirements_sha256` = `cc94c7c285d2541e9f73cae760871c5adfba781fbbcdd82854a23f26b188c008` (не менялся)
- `docker_image_id` = `sha256:b42878a2ac6556eb5e4995576c89e364487d7529d0b577089d215c3ac49de905` (не менялся)
- `l10-recursion-steps-2-light.svg` sha `a6b171af42ee5b174adfba94ae331bb0b159bdce1022a5c32e648a67b338ffbd`
- `l10-recursion-steps-2-dark.svg` sha `004b82b62259dfc6f2a45c68337de9e151e68d5575472e1426111bd70c3ef1a6`
- шаги 1/3 sha не менялись (`325ea4d4…2281`/`ff645e70…401a`, `338b96b6…1e48`/`856e2cfa…16b0`).
- source l10-recursion-steps sha256 = `86402ed97c6e77cdd28e3705ef40e02e8cb3d679a8adc8aed1b5a5f14a8bb23d`.

## 3. Изменённые пути

Ноутбук 10 (только source ячейки `l10-recursion-steps`); `figures/l10/l10-recursion-steps-2-{light,dark}.svg`,
`figures/l10/manifest.json`; `reports/viz-figures.json`; `figures/viz/preview.html` — **не изменился**
(проверено sha; `build_preview.py` перезапущен штатно); `tests/fixtures/viz-figures-baseline.json`;
`docs/decisions/0047-visual-language.md`; `tests/README.md`; `specs/VIS-23.md`, `tests/test_VIS23.py`,
`tests/allowlist_registry.py`, `tests/test_ENV01.py`, `tests/test_VIS07.py`, `tests/test_VIS08a.py`,
`tests/test_VIS16.py`, `tests/test_VIS17.py`, `tests/test_VIS18.py`, `tests/test_VIS22.py`,
`tests/test_VIS25.py`, `tests/test_VIS26.py`, `tests/test_VIS26_01.py`, `tests/test_VIS26_03.py`,
`tests/test_VIS26_04.py`, `tests/test_VIS26_05.py`, `tests/test_VIS26_06.py`, `tests/test_VIS26_16.py`,
`tests/test_VIS27.py`, `tests/test_VIS29.py`, `tests/test_VIS30.py`; отчёты ролей/цикл.
Ничего в `figures/runner.py`, `restyle*.py`, `palette.py`, `build.py`, `build_preview.py`, `course_viz/**`,
`env/**`, `design/**`, `site/**`, `tests/viz-figures-config.json`, ядре 03/07/12/15/П1–П2 не тронуто
(проверяется `tests/test_VIS23.py::test_vis184_boundaries_only_vis23_paths`).

## 4. Ре-бейзлайны (только факты; детекторы и проверки сохранены)

- `tests/test_VIS17.py`: VIS-151 — добавлен диапазон aspect `l10-recursion-steps-2` ∈ [2,9; 3,1]; VIS-151/153 —
  `aspect_non_d3.static` 141→140, baseline `after` `'VIS-26'`→`'VIS-23'`, docstring-факты; VIS-154 — источник
  `l10-recursion-steps` = sha VIS-23 (`VIS23_CELL_SHA`), `VIS17_CELL_SHA` остаётся историческим снимком;
  добавлен детектор возврата `figsize=(12.0, 4.5)` (source sha → красный). Удалено 0 test-функций.
- Реестр: `tests/allowlist_registry.py` — блок `('VIS-23', 4 rx)` перед `VIS-18`, `FROZEN` — `'VIS-23'` в
  исключении (439 исторических без изменений); `tests/test_ENV01.py::ALLOWED_RX` — те же 4 строки перед
  VIS-18; `test_VIS18.py` — 494→498, индексы хвоста (`[-1]=VIS-18`, `[-2]=VIS-23 (4)`, `[-3]=VIS-29 (3)`,
  `[-4]=VIS-30 (13)`, `[-10]=VIS-17`), FROZEN-исключение; `test_VIS22/25/26/26_01/26_03/26_04/26_05/26_06/26_16/27/29/30`
  — 494→498; `test_VIS29`/`test_VIS30` — порядок хвоста.
- Факты отчёта: `test_VIS22/25/26*/07/08a` — `aspect_non_d3` 141→140; `test_VIS26_03/04/05/06/16/27/30` —
  report sha `13adc36a…4468`, fingerprint `5828b093…5885`; `test_VIS07/08a` — `after` допускает `'VIS-23'`.
- `tests/test_VIS27.py`: `source` l10-recursion-steps = sha VIS-23 (вместо равенства базе); изменённые figures
  VIS-23 = шаг 2 (light+dark) + manifest l10; baseline sha заменён на факт после VIS-23; пины отчёта/FP.
- `tests/test_VIS29.py` (VIS-205): дифф VIS-23 (от `b682209`) вынесен в `tests/test_VIS23.py`; здесь он
  исключается после проверки ⊆ whitelist VIS-23; ноутбук 10 — единственный изменённый, проверяется VIS-23.
- `tests/test_VIS30.py` (VIS-208): в диффе от `dd16765` появилась лекция 10 (VIS-23) — ожидание расширено
  ровно этим путём (содержание — `tests/test_VIS23.py`).
- `tests/test_VIS16.py` (VIS-148): pre-existing красный из-за принятого слоя README-PR (0976e11): `site/build_site.py`
  изменён относительно базы VIS-16 `d9d7f07`; добавлено узкое исключение, как в VIS-25/26/30: файл обязан
  совпадать со снимком `cb3676e`. Без этого VIS-153 (вызывает VIS-148) не мог быть зелёным.

## 5. Визуальная проверка

Скриншоты (ignored, для человека): `site_out/vis23-shots/l10-2-light.png`, `site_out/vis23-shots/l10-2-dark.png`
(Chrome headless 1400×560, dark — на подложке `#1f2126`).

| тема | что видно | вердикт |
|---|---|---|
| light | suptitle «Шаг 2 — отсечение: …», заголовки Efficiency/Futility, 3-строчные аннотации слева/справа над кривыми; оси и подписи B(t₁), «плотность p₁ᵉᶠᶠ / p₁ᶠᵘᵗ» читаемы; зазоры между субплотами достаточны | читаемо, налезаний и обрезки нет |
| dark | те же тексты цветами тёмной темы (#e8eaed, зелёный/оранжевый данные) на тёмном фоне; аннотации не пересекают кривые, заголовки и друг друга | читаемо, налезаний и обрезки нет |

Машинная часть: `test_VIS17.geometry_problems(light/dark, ()) == []` (тексты внутри viewBox, однострочные
тексты одной базовой линии не пересекаются, легенды/текст — вне), `test_VIS23` (VIS-183), плюс визуальный
осмотр скриншотов. «Одна идея на фигуру» (шаг 2 свёртки — отсечение хвостов) не менялась.

## 6. Примечания / грабли

- **TEMP для `.venv-tests` Python**: `C:\v23t` из venv-python недоступен на запись (PermissionError) →
  `tempfile.gettempdir()` откатывался в корень репозитория. Для прогонов pytest использован
  `TEMP/TMP/TMPDIR=site_out\v23t` (внутри ignored `site_out`), для Docker-перевыгонки — `C:\v23t`
  (системный `py -3.13`). После прогонов удалены `pytest-of-Ivano`/`tmp*` из корня.
- **`figures/l10/run-outputs.json`** (ignored) перевыгонка перезаписала под новую геометрию; закоммиченные
  `outputs` ячейки `l10-recursion-steps` по спеке не трогаются (снимок VIS-27, статические оракулы VIS-27/29).
  Артефакт удалён после прогона (чистый клон) — иначе VIS-29/VIS-203 сравнивал бы закоммиченные outputs со
  «свежим» прогоном и падал; синхронизация outputs — вне VIS-23.
- **README-PR** (site/build_site.py) — pre-existing долг тестов VIS-16/17; закрыт узким исключением по
  снимку `cb3676e` (как уже сделано в VIS-25/26/30), без ослабления: любая правка сверх снимка — красная.
- `test_VIS22.py::test_vis181_browser_figures_and_screenshots` падает в этой среде: нет ignored-снимков
  `site_out/vis22-shots/*.png` (браузерный прогон VIS-22 не запускался); к VIS-23 отношения не имеет,
  остальные 6 тестов `test_VIS22.py -m "not slow and not aggregator"` — passed.

## 7. Команды прогонов (нативно, TEMP=`site_out\v23t`, PYTHONUTF8=1, `-p no:cacheprovider`)

```
.venv-tests\Scripts\python.exe -m pytest tests/test_VIS23.py -q                                          # 9 passed
.venv-tests\Scripts\python.exe -m pytest tests/test_VIS17.py -q -m "not slow and not aggregator"         # 10 passed
.venv-tests\Scripts\python.exe -m pytest tests/test_VIS18.py -q -m "not slow and not aggregator"         # 24 passed
.venv-tests\Scripts\python.exe -m pytest tests/test_VIS30.py -q                                          # 7 passed
.venv-tests\Scripts\python.exe -m pytest tests/test_VIS29.py -q                                          # 6 passed
.venv-tests\Scripts\python.exe -m pytest tests/test_ENV01.py -q -k ENV01E                                # 2 passed
.venv-tests\Scripts\python.exe -m pytest tests/test_VIS07.py -q -k "not verify"                          # 24 passed, 6 deselected
.venv-tests\Scripts\python.exe -m pytest tests/test_VIS16.py -q -m "not slow and not aggregator"         # 13 passed
.venv-tests\Scripts\python.exe -m pytest tests/test_VIS27.py -q -m "not slow and not aggregator"         # 8 passed (бонус)
.venv-tests\Scripts\python.exe -m pytest tests/test_VIZ_figures.py -m slow -k report_rebuild -q          # 1 passed
```
