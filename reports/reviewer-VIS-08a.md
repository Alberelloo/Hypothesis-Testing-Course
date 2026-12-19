# Ревью VIS-08a

**Задача:** VIS-08a (раскатка дизайн-системы на пакет 01/02/04/05: 5 `interact`→архетипы
`two_bells`/`power_curve`/`aa_barometer`, снятие 4 статичных дублей ENV-179, GIF→кадры-пары тем,
base64→`assets/`, перекраска seaborn→D4, перевыгонка 4 занятий, слой `PINNED_EDITS_VIS08A`,
VIS-89…VIS-99) · **Ветка:** `autonomous-merged` · **HEAD на приёмке:** `5c9ba56` (рабочее дерево
чистое, кроме untracked `research/`) · **База границ (PRE):** `ccd0c6f` (спека с решением формана) ·
**Коммит кодера:** `9cd68b7` · **Коммит тестера:** `d90e035` · **Ре-бейзлайн стражей (VIS-13):**
`b2af1ff` → `7ca095c` → `9650691` → `6b7c50c` (ревью PASS) · **Роль:** ревьюер (`reviewer-vis08a`) ·
**Дата:** 2026-12-20. **Навыки:** `course-pipeline`, `stats-review`, `lecture-authoring`, `visual-design`.
Окружение: Docker `course-tests:latest` — регресс-блок; нативно `.venv-tests\Scripts\python.exe` —
независимые сверки (JSON/sha256/git) и сборка сайта/токены (после Docker, не одновременно). Ничего не
устанавливалось, фигуры не перевыгонялись, `--basetemp` не задавался, из файлов репозитория правился
только этот отчёт. Утечки `python -m http.server 8010` перед прогонами — чисто; процессы на 8765
(PID 24832/24720, `site_build`) не трогались.

## Вердикт

**PASS.** Реализация (`9cd68b7`, тестер `d90e035`) соответствует спеке `specs/VIS-08.md` Т.1–Т.11 без
пунктов сверх спеки (два зафиксированных отклонения — новые `assets/`-пути и позиционный сдвиг id —
требуются самими Т.4/Т.5 и решением формана, см. «Расхождения»). Каждый инвариант VIS-89…VIS-99
подтверждён тестом с детектором (мутант → красный), а не «зелёным» без проверки; ре-бейзлайн стражей
(VIS-51 `20→68`/`19→65`, V1 `196→192`/`206→202`) выполнен точными равенствами (`==`), а не `>=`, с
явными списками снятых ячеек. Мой независимый пересчёт (stdlib + JSON-разбор + sha256 + git, без опоры
на `tests/test_VIS08a.py`) воспроизвёл все ключевые факты: 5 interact-ячеек переписаны (ось и
`interact(` сохранены, без `save_pair(save=…)`/`setup('dark')`), 4 дубля сняты, `E2tV7JY0ibGs` на
месте (`metadata.slideshow = fragment`), l01 c46 и l05 ×4 байт-равны базе, 4 GIF→12 PNG-кадров, 6
base64→файлы `assets/`, `foreign_color` пакета 36→0, `tool_sha256` 24 = `25a05e1e…1cfa`, 4 манифеста
свежие, `metadata.slideshow` 24/24 байт-равен базе, дифф `ccd0c6f..9cd68b7` = 485 путей ⊆ разрешённых.
Мой Docker-регресс команды задания — **397 passed, 17 skipped, 30 deselected, 0 failed** (exit 0),
нативно `site/build_site.py` rc 0 (`env: lessons 24, slides 513`), `design/build_tokens.py --check` rc 0.
Красные 6 из прогона тестера (ENV-58 ×3, VIS-09c ×3) закрыты ре-бейзлайном VIS-13, который сам получил
PASS; мой регресс подтверждает их зелёными в полном блоке.

## Критерии приёмки (1–13)

| № | Статус | Чем подтверждено |
|---|---|---|
| 1. VIS-89: 5 interact→архетипы; ось и `interact(` сохранены; l01 c46 и l05 ×4 байт-в-байт | выполнен | `test_inv_vis89_interact_to_archetypes` + детектор (7 мутантов: убран архетип → `plt.plot`, добавлен `save_pair(save=…)`, смена оси `base_rate=`→`bad_axis=`, прямой `title_takeaway(`, переименование `def explore_power(`, правка l01 c46 и l05 `interact(cuped_demo` — красные). Независимо: 02 index 34 `two_bells`/ось `delta`, 40 `power_curve`/`base_rate`; 04 index 15/35/72 `aa_barometer`/`aa_barometer`/`power_curve`, оси `alpha`/`m`/`N`; в каждой ровно 1 `interact(`, нет `save_pair(save`/`setup('dark')`; l01 c46 (index 46) и l05 ×4 — полное JSON-равенство базе. |
| 2. VIS-90: числа markdown == выводу code-ячейки | выполнен | `test_inv_vis90_markdown_numbers_confirmed_by_code_output` + `test_inv_vis90_run_outputs_agree_with_notebook_outputs` + детектор подмены числа на `999`. 9 абзацев/подписей `RESULT_MD` сверены по сохранённым выводам и `run-outputs.json` (02: 115 520/57 760/12 дней; δ=1, σ=5, n=500, SE 0.316, 93.5%, MDE 0.786; 14 взглядов→21.4%; 04: FWER 84.2%/FDR 12.4%; 0.7/0.8/3.1%; 6.3 vs 3.8–3.9; 5.1%, 0.1002 vs 0.1056, 11.3%). |
| 3. VIS-91: сняты 4 дубля, `E2tV7JY0ibGs` остаётся, `duplicate_static_interact` 13→9 | выполнен | `test_inv_vis91_duplicates_removed_four_and_b2_kept` + детектор возврата l02 #41/l04 #35. Независимо: 02 117→116 (снят `#41`), 04 88→85 (сняты `wpgH-4J28ndK`/`#35`/`TUvTnG90daBO`); `E2tV7JY0ibGs` в 02 (index 31, `metadata.slideshow = fragment`); отчёт: l02/l04 `duplicate_static_interact = 0`, корпус 9; `diagnostics.duplicate_b2` l02 c34↔E2tV7JY0ibGs `jaccard 0.027`, `duplicate: false`. |
| 4. VIS-92: 4 GIF→кадры; `<img src="assets/…gif">` нет | выполнен | `test_inv_vis92_gifs_replaced_by_theme_frame_pairs` + детектор возврата gif-`<img>`. Независимо: 12 PNG (`l01_bootstrap`/`l02_power_n`/`l02_peeking`/`l04_bh` × `{,light,dark}`), в markdown пакета 0 gif-`<img>` и 0 `](assets/…gif)`; alt l02 с числами из вывода. |
| 5. VIS-93: 6 base64→`assets/`, вес JSON упал | выполнен | `test_inv_vis93_base64_moved_to_assets` + детектор возврата `data:image/…;base64`. Независимо: 6 файлов существуют (`l02_evidence_pyramid.png`, `l02_pregnancy_test.jpeg`, `l05_stratified/webp`, `l05_poststrat.webp`, `l05_cupac.webp`, `l05_mlrate.png`), в markdown пакета 0 base64/`data:image/`. |
| 6. VIS-94: `foreign_color` пакета 36→0, корпус 76→40/126→42, второй канал | выполнен | `test_inv_vis94_recolor_d4_no_foreign_colors` + детекторы (`#ff0000` в SVG → красный; чужой hex в ячейке → красный; роль без второго канала → красный). Независимо: отчёт `foreign_color_figures` l01/l02/l04/l05 = 0/0/0/0; violations static 40/interact 42, aspect 147/318. |
| 7. VIS-95: манифесты свежие, `tool_sha256` 24 = `25a05e1e…1cfa`, `--verify` | выполнен (структурно; CLI skip) | `test_inv_vis95_manifests_fresh_and_tool_sha` + `test_inv_vis95_build_verify`. Независимо: 24 манифеста, `tool_sha256` = `25a05e1ee5961279a49880c1b3e598978f7e0bab10c3c70657375ed8de571cfa` (0 расхождений); `notebook_sha256` l01/l02/l04/l05 = sha256 файлов ноутбуков (свежие); `requirements_sha256 = cc94c7c285d2…`; `--verify` в образе — skip (нет docker CLI), эквивалент `_verify_lesson` зелёный через VIS-02b. |
| 8. VIS-96: отчёт/базы/превью согласованы; VIS-51 68/65; V1 192/202 | выполнен | `test_inv_vis96_report_baselines_preview` + `test_inv_vis96_rebaselines_exact_not_weakened` + детекторы (подмена fingerprint → расхождение; пропавшая пара превью → `preview_problems`). Независимо: totals 203/197/35/400/25/1244/23/6; violations colors 40/42, aspect 147/318, dups 9, kegel 0/0, paragraph 0; превью 136 `<img>` = 68 пар; `test_VIS06.py` `assert figures == 68`/`assert svg_figures == 65` (база — `== 20`/`== 19`); V1 `AUDIT_TOTAL = 196 − sum(VIS08A_REMOVED.values()) = 192`, `EXPECTED_TOTAL = 202`, `VIS08A_REMOVED` 4 × 1 растровый вывод (измерено `raster_count` на базе, не руками). |
| 9. VIS-97: слой `PINNED_EDITS_VIS08A` (46 cells/4 deleted/18 files); критерий 1 зелёный | выполнен | `test_inv_vis97_core_layer_and_sources` + детектор правки ячейки вне записи. Независимо: слой 46/4/18; deleted = ровно `{('02','#41'), ('04','wpgH-4J28ndK'), ('04','#35'), ('04','TUvTnG90daBO')}`; исторические стражи ENV-43/46/42a/58a/09c сцеплены цепочкой состояний и зелёные; `test_ENV67.py` зелёный (36 passed, из отчёта тестера). |
| 10. VIS-98: дифф `ccd0c6f..9cd68b7` (485 путей) ⊆ разрешённых; запрещённых нет | выполнен | `test_inv_vis98_boundary_task_diff` + детекторы списков/синтетической истории. Независимо: 485 путей; `FORBIDDEN_RX`-путей 0; только 4 ноутбука (01/02/04/05); `figures/` — только `l01/l02/l04/l05` + `viz/`; `IMPROVEMENT-BACKLOG.md`/`docs/PROGRESS.md` в диффе — 0. |
| 11. VIS-99: `metadata.slideshow` 24/24 байт-равен базе; VIS-09b/c зелёные | выполнен | `test_inv_vis99_slideshow_unchanged` + детектор смены роли `E2tV7JY0ibGs`. Независимо: слайд-карта всех 24 ноутбуков == `ccd0c6f` (0 расхождений), 02 — 39 пометок; VIS-09b зелёный; VIS-09c VIS-79/82 зелёные после VIS-13. |
| 12. Быстрый набор зелёный; slow детерминирован; сборка rc 0 | выполнен | Мой Docker-регресс команды задания — **397 passed, 17 skipped, 30 deselected, 0 failed** (exit 0); skip — только `--verify` (docker) и VIS-09b headless. Нативно `site/build_site.py` rc 0 (`env: lessons 24, slides 513`), `design/build_tokens.py --check` rc 0. |
| 13. Один коммит `VIS-08a: …`; PROGRESS/бэклог — форман | выполнен | Коммиты `9cd68b7`/`d90e035` с префиксом `VIS-08a:`; `IMPROVEMENT-BACKLOG.md`/`docs/PROGRESS.md` в диффе задачи — 0 (учётный `9114b3f` вне `9cd68b7`). |

## Инварианты (качество тестов, читал `tests/test_VIS08a.py`, 1080 строк)

| Инвариант | Подтверждён | Качество теста |
|---|---|---|
| VIS-89 | да — 2 fast | `vis89_problems` сверяет ровно 5 ячеек по маркеру `interact(<fn>`, вызов архетипа, отсутствие `save_pair(save`/`setup('dark')`/прямых `title_takeaway(`/`stamp_assumption(`, сохранение определения функции расчёта; l01 c46/l05 ×4 — полное JSON-равенство; детектор покрывает 7 мутантов. |
| VIS-90 | да — 3 fast | `vis90_problems` через `numcheck.unconfirmed` (Q11) по сохранённым выводам code-ячейки; второй тест сверяет `run-outputs.json` (skip на чистом клоне); детектор подмены числа на `999`. |
| VIS-91 | да — 2 fast | `vis91_problems`: нет needle снятых ячеек, фигур в манифестах, `duplicate_static_interact` l02/l04 = 0 и корпус 9, `E2tV7JY0ibGs` в ноутбуке и манифесте, B2 l02 `jaccard 0.027`/`duplicate false`; детектор возврата l02 #41 и l04 #35. |
| VIS-92 | да — 2 fast | `vis92_gif_ref_problems`: наличие `assets/<stem>.png` + `-light`/`-dark`, ровно одна `src="assets/<stem>.png"`, непустой alt, числа alt 02 подтверждены выводом; детектор возврата gif-`<img>`. |
| VIS-93 | да — 2 fast | `vis93_base64_problems`: нет `base64,`/`data:image/` в markdown пакета; 6 файлов существуют, упомянуты, на базе их не было; вес JSON 02/05 упал ≥ 0,8 веса файлов; детектор возврата base64. |
| VIS-94 | да — 2 fast | `vis94_problems`: отчёт пакета `foreign_color_figures/interact = 0`; в изменённых code-ячейках нет хроматических hex; второй канал (`_has_second_channel`: `linestyle`/`marker`/`hatch`/`label`/`ax.text`/палитра); `_svg_foreign_problems` (VIS-05-классификатор) — пусто по статике и ref-SVG пакета; детектор `#ff0000` → красный. |
| VIS-95 | да — 2 fast + skip | Точные `tool_sha256`/`requirements_sha256`/`cache_key`/`_manifest_ok`; interact-наборы пакета `status ok`/сетка 20; `interact.json`/`TOOL_FILES` байт-равны PRE; `--verify` — осознанный skip в образе, `_verify_lesson` зелёный через VIS-02b. |
| VIS-96 | да — 3 fast | `vis96_report_problems` = fingerprint == пересчёту по 24 манифестам + точные totals/violations + базы байт-равны + храповик VIS-16 + `preview.html == render()`; ре-бейзлайн `test_inv_vis96_rebaselines_exact_not_weakened`: `== 68/65`, `== 192/202`, `VIS08A_REMOVED` 4, VIS-52 функции байт-равны PRE, `raster_count` снятых ячеек измерено на базе; детекторы подмены fingerprint/пары превью. |
| VIS-97 | да — 2 fast | `VIS08A_TASK/KEYS`, `_pinned_vis08a_layer_errors == []`, `core_files_errors == []`, 46 cells/4 deleted/18 files, наличие исторических guard-функций, «Источники» последняя, существующие ячейки вне записи байт-в-байт, ровно 5 interact-ячеек записи; детектор правки ячейки 01 вне записи. |
| VIS-98 | да — 4 fast | `START = rev-parse ccd0c6f`, закрывающий заморожен на `9cd68b7` (тема `VIS-08a:`), дифф 485 путей ⊆ `ALLOWED_RX`, `FORBIDDEN_RX` = 0, `test_VIS08a.py` входит, бэклог/PROGRESS нет; детекторы списков и синтетической истории. |
| VIS-99 | да — 2 fast | 24 ноутбука, сравнение слайд-карты клетка-в-клетку на базовых позициях (`_base_pos_cells`, удалённые → `None`), 02 — 39 пометок; детектор смены роли `E2tV7JY0ibGs`. |

## Соответствие спеке и границы

**Сверх спеки — нет.** Дифф `ccd0c6f..9cd68b7` = 485 путей, все ⊆ `ALLOWED_RX`: 4 ноутбука,
`figures/l01|l02|l04|l05/**` (454), `figures/viz/build_preview.py` + `preview.html`, 18 новых файлов
`assets/` пакета, `reports/viz-figures.json`, `reports/coder-VIS-08a.md`,
`tests/{test_VIS08a.py,test_AI_core_untouched.py,test_ENV01.py,test_V1.py,test_VIZ_figures.py,test_VIS06.py,test_ENV21.py,README.md}`,
`specs/VIS-08.md`.

**«Не входит» не тронуто.** `TOOL_FILES` (`figures/runner.py`/`restyle.py`/`palette.py`/`rc/*`/`style/*`/
`heavy.json`/`interact.json`/`timeouts.json`/`tests/exec_helpers.py`), `figures/build.py`,
`figures/{restyle_gif,fix_dark_svg}.py`, `course_viz/**`, `design/**`, `env/**`, `site/**`,
`docs/decisions/**`, `README.md` — 0 путей в диффе. Ядра 03/07/12/15 и П1–П2, занятия 06–17, П1–П7 —
0 (меняются только 4 ноутбука пакета). Фикстуры `viz-figures-baseline.json`/`viz-figures-pilot-baseline.json`,
`tests/test_VIS01/02b/03/04/07/09b/09c/ENV67/ENV09/ENV68/ENV58/ENV29c/B13h.py` — не в диффе (сверено
независимо: `FORBIDDEN_RX`-скан даёт 0).

**`ALLOWED_RX` в `tests/test_ENV01.py`.** Три новые regex спеки (`^tests/test_VIS08a\.py$`,
`^reports/(coder|tester|reviewer)-VIS-08a\.md$`, `^reports/cycles/VIS-08a-.*\.json$`; строка
`^specs/VIS-08\.md$` уже была в `ccd0c6f`) + строка новых `assets/` пакета
`^1\. Дизайн и анализ экспериментов/(01|02|04|05)[^/]*/assets/[^/]*\.(?:png|jpe?g|webp)$`. Сходится
со спекой (с поправкой «Расхождения» №4).

## Числа и факты (независимая сверка)

| Величина | Спека/отчёты | Моя независимая сверка |
|---|---|---|
| переписанные interact-ячейки | 02 c34/c40, 04 c16/c37/c75 | 02 index 34 (`two_bells`, ось `delta`), 40 (`power_curve`, `base_rate`); 04 index 15 (`aa_barometer`, `alpha`), 35 (`aa_barometer`, `m`), 72 (`power_curve`, `N`); 1 `interact(`, 0 `save_pair`/`setup('dark')` |
| снятые дубли | 02 `#41`; 04 `wpgH-4J28ndK`/`#35`/`TUvTnG90daBO` | 02 117→116, 04 88→85; needle отсутствуют; `E2tV7JY0ibGs` index 31, `slideshow = {'slide_type': 'fragment'}` |
| l01 c46 / l05 ×4 | байт-в-байт | полное JSON-равенство базе (5 из 5) |
| GIF-кадры | 4 стема × 3 | 12 PNG (`{,light,dark}`), gif-`<img>` в markdown 0 |
| base64-файлы | 6 файлов | 6 существуют (в т.ч. 64 508/78 185/31 614/25 076/9 890/28 620 Б), base64 в markdown 0 |
| `foreign_color` | 36→0 (пакет), 76→40/126→42 | l01/l02/l04/l05 = 0/0/0/0; violations static 40/interact 42 |
| `duplicate_static_interact` | 13→9 | отчёт: l02 0, l04 0, корпус 9; B2 l02 `jaccard 0.027027`, `duplicate false` |
| totals отчёта | 203/1244/35 | `static_figures 203`, `static_svg 197`, `interact_sets 35`, `interact_frames_svg 400`, `interact_ref_svg 25`, `svg_files 1244`, `lessons_with_figures 23`, `static_png_heavy 6` |
| `tool_sha256` 24 | `25a05e1e…1cfa` | все 24 манифеста = `25a05e1ee596…1cfa` (0 расхождений) |
| манифесты пакета свежие | `notebook_sha256` = sha256 | l01 `de8d4b737879…`, l02 `d2039b9a596f…`, l04 `b2f5498968b9…`, l05 `53c0d0a3e07e…` == sha256 ноутбуков |
| превью | 68 пар | 136 `<img>` = 68 пар; `test_VIS06.py` `== 68`/`== 65` |
| V1 | 192/202, 4 removed | `AUDIT_TOTAL = 196 − 4 = 192`, `EXPECTED_TOTAL = 192 + 10 = 202`, `VIS08A_REMOVED` = 4 × 1 |
| слой VIS08A | 46/4/18 | cells 46, deleted 4 (ровно 4 снятых), files 18 |
| `metadata.slideshow` | 24/24 байт-равен | слайд-карта 24 ноутбуков == `ccd0c6f` (0 расхождений) |
| VIS-13 (ре-бейзлайн) | c100 sha, 0 base64, 0 сирот | `c100-light` `89fc273c…`/`c100-dark` `74a56d5e…` = sha файлов; `ILLUSTRATIONS = {}`; `OLD_CELLS` 13 без c41/c77/c101; c41/c77/c101-файлы удалены; 24 каталога `figures/`, 1677 файлов, 0 сирот |

## Математика (stats-review)

1. **Конвертация переиспользует существующие расчёты.** 02 `two_bells` (`explore_power`) — мощность/MDE
   из существующих формул занятия; 02 `power_curve` (`sample_size_calculator`) — n от base_rate/mde; 04
   `aa_barometer` (`fwer_fdr_demo`, `plot_thresholds`) — FWER/FDR и пороги Бонферрони–Холм–BH; 04
   `power_curve` (`allocation_demo`) — мощность правила корня от N. Новых формул не вводится; `course_viz`
   получает готовые массивы и не считает (VIS-11 соблюдён).
2. **Числа.** VIS-90 сверяет каждый result-абзац с сохранённым выводом code-ячейки (и `run-outputs.json`);
   подмена числа → красный. Набранных руками чисел в переписанных абзацах нет.
3. **Сид.** `fwer_fdr_demo` использует `np.random.default_rng(42)` (4000 симуляций), `plot_thresholds` —
   сид по ползунку (по умолчанию 7). Это существующие сиды исходных ячеек (не `SEED = 2026` из §2.8) —
   отклонение от формулировки спеки, но воспроизводимость сохранена (фиксированный сид на кадр), числа
   подтверждены VIS-90; на корректность не влияет (замечание №4).
4. **Снятие дубля не меняет расчёт.** Интерактив воспроизводит числа снятой статики (сверено тестером,
   markdown-абзацы переписаны под новый вывод и подтверждены VIS-90); функции `plot_thresholds`/
   `calculate_mde`/`optimal_allocation`/`uniform_allocation`/`compare_allocations` перенесены в
   interact-ячейки, а не удалены молча.
5. **Перекраска — семантика, не hex→hex.** Роли `cv.color(h0|h1|target|neutral)` + второй канал
   (штрих/маркер/подпись/alpha); `restyle`-hex→hex не использовался; чужих hex в SVG пакета нет
   (VIS-94 `_svg_foreign_problems` пусто).

## Замечания

**Блокирующие — нет.**

**Необязательные (не мешают PASS):**

1. **`--verify` CLI в образе — skip.** В `course-tests:latest` нет docker CLI, поэтому
   `test_inv_vis95_build_verify` осознанно skip (как в VIS-07). Эквивалент (`_manifest_ok`/`cache_key`/
   хеши и `_verify_lesson` по 24 манифестам через VIS-02b) зелёный. Совпадает с задокументированным
   ограничением окружения.
2. **Спека §2.6 предполагала сохранение позиционного адреса** после снятия дублей — факт иной (сдвиг
   `c77→c76`, `c101→c100` в 02; `c16→c15`, `c37→c35`, `c75→c72`, `c51→c49`, `c78→c75` в 04). Кодер
   корректно не стал добавлять `metadata.id` (иначе каскадная правка и смена адреса), компенсировал
   отключённые config exceptions VIS-16 абзацами «Что показывает вывод» (`missing_paragraph == 0`).
   Текст спеки при случае стоит уточнить; на вердикт не влияет.
3. **Новые `assets/` не были в «Разрешённых путях» спеки** (§2.2 перечисляет ноутбуки/`figures/**`/тесты,
   но не файлы `assets/`, которые требуют Т.4/Т.5). Добавлена строка в `ALLOWED_RX` (`test_VIS08a.py`) и
   `test_ENV01.py`. Необходимое и корректное уточнение границы, не выход за спеку.
4. **Сид §2.8.** Переписанные симуляции 04 используют существующие сиды (`default_rng(42)`, сид по
   ползунку), а не `SEED = 2026`. Воспроизводимость сохранена, числа подтверждены VIS-90; это отклонение
   от буквы спеки, но не ослабление (исходные ячейки имели те же сиды).
5. **B2 l02 Жаккард 0.91→0.027.** После перевода c34 на `two_bells` картинки с `E2tV7JY0ibGs` больше не
   совпадают — пара осталась в `diagnostics.duplicate_b2` (`duplicate: false`), что и требуется (B2 не
   снималась, `E2tV7JY0ibGs` размечена). Диагностика, не violations.
6. **Косметика `tests/test_V1.py:636`** — комментарий «итог 205» устарел от прежнего 206; точные равенства
   используют `EXPECTED_TOTAL` и не задеты. Файл тестеру не разрешён.
7. **VIS-13 (пересечение по смыслу с VIS-08a).** Пересечения нет: VIS-13 — ре-бейзлайн стражей, которые
   VIS-08a *сломала по факту* (снятие c41 сдвинуло позиции, перекраска сменила sha, снятие дубля — totals).
   VIS-08a была обязана НЕ править `test_ENV58.py`/`test_VIS09c.py` (они в «Не входит»), поэтому обновление
   факта выделено в отдельную задачу. Инварианты не дублируются: VIS-89…99 тестируют *изменения*, VIS-105…108 —
   *корректность ре-бейзлайна стражей*. ENV-178 при этом ужесточён (перечень base64 → ∅, детектор возврата
   красный), sha/totals — точные `==`. Мой регресс подтверждает ENV-58/VIS-09c зелёными.

## Что не проверено

- Полный быстрый набор `tests/ -m "not slow"` (весь корпус) не перепрогонял — опираюсь на целевой
  Docker-блок команды задания (397 passed / 0 failed) + прогон тестера VIS-13 (a) `309 passed` и
  ревьюера VIS-13 (`241 passed, 7 skipped`). `test_B13h` не гонялся (`research/` untracked).
- `--verify` CLI в образе — skip (нет docker CLI); эквивалент подтверждён `_verify_lesson`/VIS-02b.
- Перевыгонка фигур и `--force` не запускались — по Т.1 запрещено/не требуется; свежесть подтверждена
  хешами (`notebook_sha256` == sha256 ноутбуков, `tool_sha256` == источнику).
- Медленный блок `test_VIZ_figures.py -m slow` сам не перегонял — опираюсь на отчёт кодера (25 passed,
  fingerprint/базы пересобраны) и независимую сверку fingerprint/totals против манифестов.
