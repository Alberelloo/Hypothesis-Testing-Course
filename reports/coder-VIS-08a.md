# VIS-08a — отчёт кодера: раскатка дизайн-системы на пакет 01/02/04/05

Спека — `specs/VIS-08.md` (Т.1–Т.11; решение формана 2026-12-19 по `E2tV7JY0ibGs` — коммит `ccd0c6f`).
Ветка `autonomous-merged`, поверх `ccd0c6f`. Один коммит `VIS-08a: …`.

## Что сделано

### Т.1. `interact.json`/`TOOL_FILES` не тронуты
`figures/interact.json` не менялся (`overrides == []`), `TOOL_FILES` не тронуты, `tool_sha256` 24 манифестов = `25a05e1e…1cfa`
(`_env_hashes(занятие)[2]`). Конвертация — существующим `ipywidgets.interact`; кадры снимает перевыгонка.

### Т.2 / VIS-89. Пять interact-ячеек → архетипы `course_viz`
| ноутбук | ячейка (до → после снятия дублей) | ось | архетип | факт манифеста |
|---|---|---|---|---|
| 02 | c34 (индекс 34) | delta | `two_bells` | interact `c34__delta`, 20 PNG-кадров (SVG-вызов > `svg_call_mb` → PNG-пары, ENV-47) |
| 02 | c40 (индекс 40) | base_rate | `power_curve` | interact `c40__base_rate`, 20 SVG-кадров |
| 04 | c16 → **c15** | alpha | `aa_barometer` | interact `c15__alpha`, 20 SVG-кадров |
| 04 | c37 → **c35** | m | `aa_barometer` | interact `c35__m`, 20 SVG-кадров |
| 04 | c75 → **c72** | N | `power_curve` | interact `c72__N`, 20 SVG-кадров |

Расчёт остаётся в ноутбуке (те же формулы/симуляции; у 04 c37/C37 — 200 симуляций на кадр, FDR по методам, чтобы
`aa_barometer` показывал содержательные столбики, а не один прогон; у 04 c75/C75 — мощность правила корня от общего N).
`interact(`-вызов и ось сохранены, `save_pair(save=…)`/`setup('dark')` в ячейках нет; `title_takeaway`/`stamp_assumption`
приходят из архетипа; импорт `course_viz` — bootstrap-поиском корня репозитория (как VIS-07). В ячейках после
`interact(...)` печатается сохранённая сводка вызова по умолчанию (числа для markdown/VIS-90). `execution_count` ячеек
не менялся (остались `null`), сохранённые выводы переписаны на фактические выводы прогона (`display_data` виджета +
`stream` сводки) — как у VIS-07.

l01 `c46` и l05 ×4 (`7306ba9b0e17`, `894333b71090`, `658a38773c2c`, `885ff11f31ac`) — байт-в-байт.
Для `l02 c34` (`two_bells`, кадры PNG по ENV-47) после построения фигуры кегль текстов поднят ×1.15 (как
`l07-s-cloud` в VIS-07): иначе `_enforce_min_font21` масштабирует текст и кадр по умолчанию не равен `__ref`
(`verify_problems` VIS-02b); после правки `default_matches_ref: true`, `--verify` OK.

**Сдвиг позиционных id.** Снятие статичных дублей (Т.3) сдвинуло позиционные адреса ячеек после удалённых:
l02 `c77 → c76`, `c101 → c100`; l04 `c16 → c15`, `c37 → c35`, `c51 → c49`, `c75 → c72`, `c78 → c75`. Предположение
спеки «адрес в манифесте сохраняется» неверно для ячеек после удалённых; устойчивые `metadata.id` не добавлялись
(иначе каскадная правка и смена адреса). Это же задело config exceptions VIS-16: исключения `l04 c16/c37/c75`
перестали совпадать с новыми id → добавлены абзацы «Что показывает вывод» в следующие markdown-ячейки
`BuNlSBnTetoD`, `sfQkJ58-twOg`, `oQd4CR9i3TiX` (без правки `tests/viz-figures-config.json`, он вне границ).
Отчёт VIS-05 после этого: `missing_paragraph == 0`.

### Т.3 / VIS-91. Сняты 4 статичных дубля (решение формана)
Удалены: l02 `#41` (`sample_size_calculator(base_rate=0.10, mde_relative=0.05)`), l04 `wpgH-4J28ndK` (статика к c16),
`#35` (`plot_thresholds()`-статика к c37; функции `plot_thresholds` перенесены в interact-ячейку), `TUvTnG90daBO`
(статика к c75; `calculate_mde`/`optimal_allocation`/`uniform_allocation`/`compare_allocations` перенесены в interact-ячейку).
`simulate_pvalues`/`error_rates` перенесены из удалённой ячейки 14 в interact-ячейку 16 (нужны c51/c67).
`E2tV7JY0ibGs` (ячейка 31, `metadata.slideshow = fragment`, VIS-09c) **оставлен байт-в-байт**.
Markdown-абзацы, описывавшие только снятую статику (l02 `v3-02-sample-size`, l04 #15/#34/#36), переписаны под
новый вывод с числами из вывода; перенесённые функции/числа сверены: B2-пара l02 `c34↔E2tV7JY0ibGs` осталась в
`diagnostics.duplicate_b2` (Jaccard 0.027, `duplicate: false` — после `two_bells` картинки разные). Отчёт:
`duplicate_static_interact`: l02 0, l04 0, корпус 13 → 9.

### Т.4 / VIS-92. GIF → кадр-пара тем (механизм ADR 0047 D5 / ENV-13)
Механизм: последний кадр каждого GIF — `assets/<stem>.png` + пара тем `assets/<stem>-light.png` и
`assets/<stem>-dark.png` (из `*-light.gif` / `*-dark.gif`); в markdown `<img src="assets/<stem>.png" alt="Кадр анимации: …">`.
Ридер (`env/build.py::_copy_assets/_themed_pair`) сам переключает пару тем; JS не нужен. GIF-файлы на диске
оставлены (на них по-прежнему указывает запись ENV-46, `<img src="…gif">` в чтении нет). Файлы:
l01 `l01_bootstrap{.png,-light,-dark}.png`; l02 `l02_power_n*.png`, `l02_peeking*.png`; l04 `l04_bh*.png`.
Числа в alt — из вывода: `l02_power_n` (δ=1, σ=5, n=500, α=0.05, SE 0.316, мощность 93.5%, MDE 0.786 — вывод c34) и
`l02_peeking` (14 взглядов → 21.4% — вывод c101/FWER-ячейки). l01/l04 alt без чисел.

### Т.5 / VIS-93. base64 → `assets/`
6 вложений вынесены в файлы: l02 `assets/l02_evidence_pyramid.png` (ячейка `#6`), `assets/l02_pregnancy_test.jpeg`
(`EKCHvEqVdW_c`); l05 `assets/l05_stratified.webp`, `l05_poststrat.webp`, `l05_cupac.webp`, `l05_mlrate.png`
(ячейки `395534058e95`, `ed472069ee99`, `efdccde945d7`, `0d753c3908f9`). Контентные иллюстрации — одна тема
(не «фигуры», пары light/dark по ADR 0047 не требуются); markdown ссылается на файлы. В markdown пакета
`data:image/…;base64` и `base64,` нет.

### Т.6 / VIS-94. Перекраска seaborn → семантическая палитра D4
Цвета — роли `course_viz.color(role)` (`h0`, `h1`, `target`, `neutral`), второй канал — штрих/маркер/подпись/alpha;
hex→hex не использовался. Изменённые ячейки plot-кода: l01 `sMhHp7OSHyG4`, `#44`, `JTHQL7SAxONi`, `rWVQEMQKDMKY`,
`1sHUYctqGG6B`, `weAzxvhS7ymZ`, `M39Ha70c7zkY`; l02 `#15`, `#18`, `6Ef-yx3Tjbls`, `uDE0R3oOeeMP`, `iGIwYXzdEJtL`,
`JNAjYPDtFpqr`, `wSztvHafQ2z0`, `#77`, `Cqjv9hNrZXpa`, `b14-plot`, `ccHNAKI-eeR2`, `l02-peeking-pvalue`, `#100`;
l04 палитра `METHOD_STYLE`/`REAL_COLOR`/`NULL_COLOR`/`REFERENCE_COLOR` в ячейке `#2` (6 методов: 4 роли + разные
маркеры/подписи; было 6 чужих цветов) + `#7` и `fY53dN_K1Mh5` (литерал `#c9c8c2` — не ахроматический, заменён на
`cv.color('neutral')`); l05 `b14-plot`. `foreign_color_figures` пакета: l01 7→0, l02 19→0, l04 9→0, l05 1→0;
`foreign_color_interact` 0. Корпус: `foreign_color` static 76→40, interact 126→42; `aspect_non_d3` 151→147 /
339→318; `duplicate_static_interact` 13→9; `kegel` 0/0; `missing_paragraph` 0.

### Т.7 / VIS-95. Перевыгонка 01/02/04/05
`python figures/build.py --lesson 1/2/4/5` (Docker `course-tests:latest`), логи — `site_out/vis08a-logs/l0{1,2,4,5}-build.log`,
повторные прогоны — `l02-rebuild.log`, `l04-rebuild.log`, `l04-rebuild2.log` (после записи фактических выводов ячеек
и абзацев/перекраски l04). Итог: l01 14 фигур, interact 1 (20 кадров); l02 18 фигур, interact 2 (40 кадров);
l04 6 фигур, interact 3 (60 кадров); l05 10 фигур, interact 4 (80 кадров). 4 манифеста свежие (`notebook_sha256` =
sha256 ноутбука, `tool_sha256` = `25a05e1e…1cfa` у всех 24), `run-outputs.json`/`numbers.md` перегенерированы;
`figures/l04/interact/c16|c37|c75` переименованы в `c15|c35|c72` (старые файлы удалены раннером).

### Т.8/Т.9 / VIS-96
- `reports/viz-figures.json` пересобран slow-командой `python -m pytest tests/test_VIZ_figures.py -m slow -q`
  в Docker (два прогона; второй: `25 passed, 20 deselected`). Новые totals: `static_figures 203`, `static_svg 197`,
  `interact_sets 35`, `interact_frames_svg 400`, `interact_ref_svg 25`, `svg_files 1244`, `lessons_with_figures 23`,
  `static_png_heavy 6`.
- `tests/fixtures/viz-figures-baseline.json`, `viz-figures-pilot-baseline.json` — байт-равны (не тронуты; нарушения
  не выросли).
- `figures/viz/build_preview.py` расширен на `PACKAGE = (l01, l02, l04, l05)` + пилот; `preview.html` пересобран:
  `22162 байт, 68 пар light/dark` (65 SVG-пар: 45 пакет + 20 пилот).
- `tests/test_VIS06.py`: VIS-51 использует `preview_manifests()` (пакет + пилот), литералы факта `figures == 68`,
  `svg_figures == 65`; VIS-18 (пилотная база) не тронут.
- `tests/test_V1.py`: новый явный `VIS08A_REMOVED` (4 снятые ячейки, по 1 PNG-выводу), `AUDIT_TOTAL = 196 − 4 = 192`,
  `EXPECTED_TOTAL = AUDIT_TOTAL + Σ(ENV58_RASTERS) = 202`; детекторы (±1) сохранены.
- `tests/test_ENV01.py`: добавлены 3 строки VIS-08a (тест/отчёты/циклы) + строка новых `assets/` пакета
  (`…/0[1245]*/assets/*.{png,jpg,jpeg,webp}` — спека не включила новые файлы assets в разрешённые пути, а Т.4/Т.5
  их требуют; без строки ENV-01E краснеет).
- `tests/README.md`: строка про `test_VIS08a.py`, ре-бейзлайн VIS-51/V1 и расхождения.

### Т.10 / VIS-97. Слой `PINNED_EDITS_VIS08A` (ядро 01/02/04/05)
`tests/test_AI_core_untouched.py`: запись 46 изменённых ячеек (41 + 3 абзаца l04 + 2 ячейки перекраски l04 `#7`/`fY53dN_K1Mh5`),
4 удаления (`deleted` с sha256 состояния до задачи + `sha256_base` для `#41`,
изменённой ENV-43), 18 новых файлов `assets/` по sha256. `_notebook_errors`: приоритет VIS-08a по точному sha256
(мутация уходит старым слоям с их сообщениями), проекция удалённых ячеек — `None` на базовой позиции
(`_base_pos_cells(nb, key)`), `_pinned_vis08a_deleted_errors`, `_pinned_new_file_errors` принимает файлы VIS-08a.
Старые слои — цепочка состояний: ENV-46 (4 GIF-ячейки) и ENV-58a (`l02-peeking-pvalue`) принимают следующее
зарегистрированное состояние VIS-08a; ENV-43 (ячейки 27/58/74/81/100) — приоритет VIS-08a, удалённая `#41`
исключена из живой записи ENV-43 (`_pinned_layer_errors` пропускает её); VIS-09c — позиции с учётом удалённой
ячейки. Новые тесты: `test_vis08a_pinned_layer_guards`, `test_neg_vis08a_pinned_detectors`; `test_env43_*`/`test_env46_*`/
`test_env42a_*`/`test_env58a_*`/`test_env67_*`/`test_vis09c_*` адаптированы под цепочку и сдвиг позиций после
удаления ячеек без ослабления проверок (исторические коммиты проверяются как прежде; в детекторах ENV-46 мутация
GIF-ссылки заменена на мутацию src кадра-пары, индекс ENV-42a l04 64/65 → 62/63, счётчик ячеек без суффикса
VIS-08a, в shared-детекторе l01/78 учтён слой VIS-08a).

### Т.11 / VIS-98/99. `tests/test_VIS08a.py`
VIS-89…VIS-99 + детекторы: архетипы/ось/`interact(`; числа markdown по `numcheck` с подменой; дубли (4 снятых,
E2tV7JY0ibGs на месте, duplicate 9, возврат дубля); GIF-кадры; base64→assets и вес JSON; перекраска (0 чужих у
пакета, чужой hex в SVG/ячейке); свежесть манифестов/`tool_sha256` (+`--verify` при наличии docker); отчёт/базы/
превью; слой ядра; границы диффа и детекторы списков; `metadata.slideshow` всех 24 ноутбуков против `ccd0c6f`
(02 — 39 пометок). Границы: `ALLOWED_RX` включают `figures/viz/build_preview.py` (Т.8), новые `assets/` пакета;
`FORBIDDEN_RX` — TOOL_FILES, `course_viz`, `design`, `env`, `site`, ADR, чужие занятия, фикстуры, тесты-стражи.

## Прогоны
- `design/build_tokens.py --check` → `design/tokens.json: OK`, rc 0.
- `site/build_site.py` → rc 0, `env: lessons 24, slides 513`.
- Slow-пересборка отчёта (Docker): `25 passed, 20 deselected in 27.94s` (второй прогон, rc 0).
- Docker-контур VIS-08a (`test_VIS08a.py` + 14 стражей, `-m "not slow"`):
  - круг 1: `17 failed, 400 passed, 18 skipped, 30 deselected in 1825.62s (0:30:25)` — падения выявлены и разобраны
    (цепочки слоёв, позиционные ключи, детекторы; см. «Расхождения»), затем исправлены;
  - круг 2 (после правок): `4 failed, 413 passed, 18 skipped, 30 deselected in 1939.84s (0:32:19)` —
    3 падения `tests/test_VIS09c.py::test_inv_vis79_*` (2) и `test_inv_vis82_*` — неустранимые в границах VIS-08a
    конфликты (см. «Расхождения», п. 1–2; `tests/test_VIS09c.py` вне разрешённых путей), 1 — `test_neg_env46_pinned_detectors`
    (в тестовом помощнике `_env46_change_src` пропал `_save` после перехода на кадр-пару; исправлено в финальном
    коммите VIS-08a) и перепроверено `-k env46`: `2 passed, 76 deselected in 86.24s (0:01:26)`.
  - `tests/test_ENV58.py` (вне контура, вне границ) — ожидаемо красный: ENV-178/base64 и `OLD_CELLS` c41/c77/c101,
    см. «Расхождения», п. 1 (лог — `site_out/vis08a-logs/env58-check.log`).
- `figures/build.py --verify --lesson 1/2/4/5`: `verify l01: key 218ab0ff029c… OK`, `verify l02: key 674d7b9cdbd7… OK`,
  `verify l04: key 23cc919e24c5… OK`, `verify l05: key 25614479c219… OK` (rc 0).

## Расхождения со спекой / решения по ходу
1. **`tests/test_ENV58.py` не может остаться зелёным в границах VIS-08a.** ENV-178 требует, чтобы в markdown л02
   были ровно две base64-иллюстрации в ячейках `#6` и `EKCHvEqVdW_c`, а `OLD_CELLS`/`test_inv_58_2` — фигуры `c41`,
   `c77`, `c101` (sha эталона `c101`) в манифесте `figures/l02`. Т.5 требует вынести base64 в `assets/`, Т.3 — снять
   `c41`, перекраска Т.6 меняет `c101`. `tests/test_ENV58.py` вне «Разрешённых путей» (не правился). Требуется
   отдельный ре-бейзлайн ENV-178/ENV-58 на следующую задачу (список иллюстраций — файлы `assets/l02_*.{png,jpeg}`,
   `OLD_CELLS` без `c41`, c101→c100, sha по факту).
2. **`tests/test_VIS09c.py` VIS-79 и VIS-82 не могут остаться зелёными.** VIS-79 пинует sha фигур `l02 c101`
   (перекрашена: `#e74c3c → cv.color('h1')`), `report.totals` 207/1252 и `lessons.l02.static_figures == 19`; Т.3/Т.6
   меняют c101→c100, число фигур l02 19→18, totals → 203/1244. VIS-82 обращается к прочитанной ячейке по ключу `'c101'`
   (`cells['c101']['i']`) — после снятия `c41` позиционный ключ стал `c100` (KeyError). `tests/test_VIS09c.py` вне
   границ (не правился). `VIS-80` (слой `PINNED_EDITS_VIS09C`, критерий 1) и VIS-83 (чтение 513 слайдов) остаются
   зелёными; `metadata.slideshow` не менялся (VIS-99).
3. **Позиционные адреса не сохраняются** после снятия дублей (см. Т.2): `c41` l02 → `c77→c76`, `c101→c100`;
   l04 `c16→c15`, `c37→c35`, `c75→c72`, `c51→c49`, `c78→c75`. Для l04 это также отключило config exceptions
   VIS-16 (c16/c37/c75) — компенсировано абзацами «Что показывает вывод» в следующих markdown-ячейках (конфиг
   `tests/viz-figures-config.json` вне границ). `tests/test_ENV58.py` (c77/c101) и `test_VIS09c` (c101) см. п. 1–2.
4. **Новые `assets/` пакета не были в «Разрешённых путях» спеки** (Т.4/Т.5 их создают). Добавлена строка в
   `tests/test_ENV01.py` и в `ALLOWED_RX` `tests/test_VIS08a.py`:
   `^1\. Дизайн и анализ экспериментов/(01|02|04|05)[^/]*/assets/[^/]*\.(?:png|jpe?g|webp)$`.
5. **Число записей слоя** — `cells` 46 (переписанные, markdown, перекраска, 3 абзаца l04), `deleted` 4, `files` 18
   (6 base64 + 4×3 кадра). `sha256_base` у `#41` — потому что до VIS-08a ячейка была состоянием ENV-43, а база
   AI-04 (`d74dd70`) — другая; критерий 1 принимает оба нетронутых состояния (база/до задачи), удаление держит
   защита слоя VIS-08a.
6. **Сохранённые выводы interact-ячеек** обновлены на фактические выводы прогона (виджет + `stream` сводки), как
   у VIS-07: VIS-90 сверяет числа с сохранёнными выводами (и `run-outputs.json` с ними согласован). У ячеек
   перекраски выводы-картинки не переписывались (чтение берёт фигуры из манифеста, как у существующих ячеек VIS-07).
7. **B2 l02 `c34↔E2tV7JY0ibGs`** остался в `diagnostics.duplicate_b2`, но Jaccard упал до 0.027 (`duplicate:false`):
   после перевода c34 на `two_bells` картинки больше не совпадают; это диагностика, не violations.
