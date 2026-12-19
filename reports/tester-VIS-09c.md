# Тест-отчёт VIS-09c

**Задача:** VIS-09c (разметка `metadata.slideshow` пилотных лекций 02 и 16, перевыгонка фигур, слой
`PINNED_EDITS_VIS09C` для л02; круг 2 — чтение всегда auto и hero-кегль) · **Спека:** `specs/VIS-09c.md`
(Т.1–Т.8; круг 2, строки 363–510; инварианты VIS-31…VIS-34, VIS-77…VIS-83) · **Роль:** тестер
(`tester-vis09c`) · **Ветка:** `autonomous-merged` · **HEAD кодера:** `cd77f9e` (круг 2; круг 1 — `bff3a06`) ·
**База границ (START):** `a6274d6` = коммит спеки VIS-09c (первое изменение по задаче), база разведки —
`2758875` · **Конец диффа заморожен:** `cd77f9e` · **Дата:** 2026-12-19.
**Окружение:** Docker `course-tests:latest` — все pytest-прогоны; нативно `.venv-tests` (`PYTHONUTF8=1`) —
только проверки (c) (`design/build_tokens.py --check`, `site/build_site.py`) после Docker и разведочные
скрипты (не pytest). Ничего не устанавливалось, `--basetemp` не задавался, фигуры не перевыгонялись,
утечек `python -m http.server 8010` не обнаружено (`Get-CimInstance Win32_Process` до прогонов), процессы
на 8765 не трогались. Логи — `%TEMP%\vis09c-*.log`.

## Сводка

- **Итог: ALL_PASS.** VIS-31, VIS-32, VIS-33, VIS-34, VIS-77, VIS-78, VIS-79, VIS-80, VIS-81, VIS-82, VIS-83
  — PASS; VIS-30 (`tests/test_VIS09b.py`, не правился) — зелёный.
- `tests/test_VIS09c.py`: **23 функции-теста** (было 22; добавлен `test_inv_vis83_corpus_reading_independent_of_labels`).
  Целевой прогон только `tests/test_VIS09c.py` до полного блока: **`23 passed in 82.61s (0:01:22)`**.
- Прогон (a), полный блок брифа, Docker: **`418 passed, 24 skipped, 30 deselected in 1819.02s (0:30:19)`**; EXIT=0.
- Прогон (b) после коммита тестера (отчёт дополнен amend-ом — код тестов не менялся), Docker:
  **`77 passed, 6 skipped in 151.73s (0:02:31)`**; EXIT=0.
- Прогон (c), нативно после Docker: `env: lessons 24, slides 513` (rc=0), `design/tokens.json: OK` (rc=0).
- Тестер укрепил `tests/test_VIS09c.py` и закрыл реальную дыру в `tests/test_AI_core_untouched.py`
  (VIS-80: `outputs` markdown-записанной ячейки теперь красный, как в прочих слоях), обновил `tests/README.md`.
  Реализация (`env/build.py`), ноутбуки, `figures/**`, `specs/**`, ADR, бэклог, `docs/PROGRESS.md` тестером не
  правились; `tests/test_VIS09b.py`, `tests/test_ENV01.py` — не правились.

## Факты (из вывода кода и файлов)

- Разметка 02/16 относительно `bff3a06^` (вывод скрипта сравнения JSON): л02 — **117 ячеек, 39 помеченных**
  (`slide` 20, `fragment` 19), л16 — **71 ячейка, 29 помеченных** (`slide` 13, `fragment` 16); `source`,
  `outputs`, `cell_type`, `id`, `execution_count` и прочие ключи `metadata` — расхождений 0; на базе
  `metadata.slideshow` = 0; ролей `notes`/`skip`/`subslide` нет.
- Сборка (`site_build/env` / `built_site` в тестах): `schema_version = 2` (manifest и data), занятий 24,
  **сумма слайдов чтения 513** (л02 **30**, л16 **19**), **сумма `deck_slides` 497** (22 auto = 464 + 20 + 13),
  `deck_slides == len(deck.slides)` у всех 24. 02/16 — `deck.split = "marked"`, `draft = false`, колода
  **20 и 13**; остальные 22 — `auto`/`draft = true`. Строка сборки — `env: lessons 24, slides 513`.
- Раскладки: л02 — `title` 8, `text` 12, `hero` 0; л16 — `title` 5, `text` 8, `hero` 0; **единственный hero в
  корпусе — `l08[18]`** «Обычный гейткипинг» (`cells [66, 67, 68]`, `text_chars = 147`, `figures = 1`, кегль SVG
  `12.854947 × 1728 / 900 = 24.6815 ≥ 24`, aspect `1.778 > 1.2`).
- Л02, бывшие hero-слайды круга 1: `l02:4` (c15) — `text`, кегль `12.0 → 23.04 < 24`, aspect `2.9872`,
  `text_chars 17`; `l02:5` (c18) — `text`, `11.648 → 22.3642 < 24`, aspect `3.7821`, `text_chars 38`;
  `l02:18` (c101) — `text`, `11.0 → 21.12 < 24`, aspect `2.2819`, `text_chars 277`. Фигуры на слайдах
  остались (`figures = 1`).
- Лесной график 16 `b10d-estimate` — слайд 11, layout `text` (`text_chars = 1637 > 280`), единственная фигурная
  ячейка своего слайда (`figures = 1`), рядом `b10d-estimate-res-md`.
- Манифесты фигур: `figures/l02/manifest.json` `notebook_sha256 = 18a1051e…622b`, `cache_key = 33035c12…a6f`;
  `figures/l16/manifest.json` `notebook_sha256 = fccd9d92…a04f`, `cache_key = 2afc163d…d9dc`; `tool_sha256` 24
  манифестов = `25a05e1e…1cfa`. Эталоны: c101 light `e575a4ca…9304`/dark `a822d462…3aff`, gen026 light
  `89cb5877…4232`/dark `9f1a26c9…fab2` — совпадают. `git diff --name-status bff3a06^ bff3a06 -- figures/l02
  figures/l16` — только `M figures/l02/manifest.json`, `M figures/l16/manifest.json`; в диффе манифестов только
  `notebook_sha256`, `cache_key` и тайминги interact (`t_first`/`t_frames`); sha256 SVG/PNG не менялись.
  `reports/viz-figures.json` в диффе задачи отсутствует; totals `207/35/23/1252`, l02 `19/2`, l16 `11/2`.
- Дифф задачи `a6274d6..cd77f9e` (11 путей): ноутбуки 02 и 16 (других ноутбуков нет), `env/build.py`,
  `figures/l02/manifest.json`, `figures/l16/manifest.json`, `reports/coder-VIS-09c.md`, `tests/README.md`,
  `tests/test_AI_core_untouched.py`, `tests/test_ENV01.py`, `tests/test_VIS09b.py`, `tests/test_VIS09c.py` —
  все в разрешённых путях; `tests/test_VIS09b.py`, `tests/test_ENV01.py`, `tests/test_AI_core_untouched.py`
  в коммите круга 2 `cd77f9e` не менялись (`git diff --stat bff3a06 cd77f9e -- …` пуст).
- Правки круга 2 (`git show cd77f9e -- env/build.py`): `_strip_slideshow` снимает только метки колоды
  (`slide`/`subslide`/`fragment`), сохраняя `notes`/`skip` (ENV-4); `build_lesson_data` вызывает `_analyze(nb)`
  (режим/валидация) и `_analyze(_strip_slideshow(nb))` (чтение); `_deck_layout` — условие hero с `font_ok`;
  `min_font` изымается в `figure_min_fonts` до `c['figures']`. `_analyze`/`split_slides` не менялись
  (ENV-3 зелёный в (a)).

## По инвариантам

### VIS-31 — без второго текста
- Тесты: `test_inv_vis31_slides_have_no_second_text` (стр. 246), `test_inv_vis31_detector_source_title_and_number_caught`
  (стр. 259); помощники `_vis31_problems` (стр. 208), `_vis31_number_problems` (стр. 230).
- Проверено на собранном бандле 02/16: каждый индекс `deck.slides[*].cells` есть в `data.cells`/ноутбуке;
  `data.cells[i].source == nb.cells[i].source`; `title` — ATX-заголовок первой markdown-ячейки слайда или
  `«Слайд N+1»` (у `c111` — «Слайд 20», допустимо Т.2); в `env/` нет файлов со `slide`/`deck` в имени, кроме
  `js/deck.js`; ключевые числа (`115520` — л02; `0.01237`, `57.4`, `0.018` — л16) есть в markdown слайдов и
  подтверждены `outputs` ноутбуков.
- Детекторы: подмена `source`/`title`, очистка `outputs` (число без вывода), файл `slides-l02.json` в `env/` —
  красные. **PASS.**

### VIS-32 — разметка не меняет чтение
- Тесты: `test_inv_vis32_markup_does_not_change_reading` (стр. 341), `test_inv_32_detector_reading_change_and_skip_caught`
  (стр. 367); `_vis32_reading_problems` (стр. 310).
- База сравнения — ноутбук без `metadata.slideshow` (`_strip_slideshow` теста снимает ключ целиком; у 02/16
  `notes`/`skip` нет — проверено, поэтому эквивалент `_strip_slideshow` сборки, сохраняющей `notes`/`skip`).
  Сравнение: `build.build_lesson_data(nb)` против `build.build_lesson_data(nb без меток)` — равны `slides`
  (модель чтения, без служебного `subtitle`, добавляемого `_build_lesson`), а `data.cells` — по
  `i, type, source, outputs, solution, role`; в собранных данных дополнительно `slide`. `skip == 0`,
  `notes`/`skip` в разметке отсутствуют; `env/js/read.js`, `render.js`, `index.js` в диффе задачи отсутствуют.
- Детекторы: изменённый `source` в модели чтения, метки `skip` и `notes` — красные. **PASS.**

### VIS-33 — ядро 03/07/12/15/П1–П2 не задето
- Тест: `test_inv_vis33_adr_core_untouched` (стр. 413); `_core_bytes_problems` (стр. 389); плюс
  `test_inv_1_core_bytes_equal_base` в `test_AI_core_untouched.py` (в (a) зелёный).
- Проверено: ноутбуки `ADR_CORE` (03, 07, 12, 15, П1, П2) байт-равны `a6274d6`; `metadata.slideshow` и
  `notes` в них нет; в `test_AI_core_untouched.core_files_errors(resolve_base(), ROOT)` — `[]`
  (критерий 1 по всем `CORE_KEYS`, включая л01–08/П1–П2); `notes`/`skip` нет ни в одном из 24 ноутбуков;
  других ноутбуков, кроме 02/16, в диффе задачи нет.
- Слой `PINNED_EDITS_VIS09C` (л02 в `CORE_KEYS`): 39 записей, роли 20 `slide`/19 `fragment`, задача
  `VIS-09c`, ключи `{'02'}`; `_pinned_vis09c_layer_errors(base)` = `[]`. По коду `_metadata_errors` допускает
  `metadata` = база либо база + ровно `{"slideshow": {"slide_type": <зарегистрированная роль>}}`; иное —
  «metadata изменён»/«slideshow не совпадает…». Проверено детекторами: `source` записанной markdown-ячейки
  (`pCN3YAobmTzY`) → `source изменён вне чисел`; `source` code-ячейки (`E2tV7JY0ibGs`) → `source изменён…`;
  изменение `execution_count` → `execution_count изменён`; удаление/перестановка ячеек → красные; чужой ключ
  `metadata` → `metadata изменён`; неверная роль/`notes`/`skip` → красные; лишняя метка вне записи → красная;
  мёртвая запись (`slideshow` снят) → `_pinned_vis09c_layer_errors` («мертва»). `outputs` markdown-записанной
  ячейки теперь красный (см. «Расхождения», п. 1 — дыру закрыл тестер); `outputs` code-ячейки остаются по
  общему правилу ENV-09/ENV-43 (перевыполнение).
- **PASS** (с оговоркой по `outputs` code-ячеек в разделе «Расхождения»).

### VIS-34 — не STALE
- Тесты: `test_inv_vis34_manifests_not_stale` (стр. 454), `test_inv_34_detector_stale_manifest_caught` (стр. 467);
  `_freshness_problems` (стр. 431) — нативный эквивалент `figures/build.py --verify`: `notebook_sha256`
  (манифест = `_env_hashes(занятие)` = sha256 файла ноутбука), `requirements_sha256`, `tool_sha256`,
  `cache_key`, `_manifest_ok`; `built_site.proc.returncode == 0`; ручная сверка `notebook_sha256` 02/16 = 18a1051e… /
  fccd9d92… (см. «Факты»).
- Детекторы: подмена `notebook_sha256`, `cache_key`, `tool_sha256` — красные. **PASS.**

### VIS-77 — marked/draft и согласованность
- Тесты: `test_inv_vis77_marked_draft_and_consistency` (стр. 539), `test_inv_77_detector_mutants_marked_draft_schema_caught`
  (стр. 555); `_vis77_problems` (стр. 483).
- Проверено: 02/16 — `split = marked`, `draft is False`, чтение 30/19, колода 20/13; остальные 22 —
  `auto`/`draft is True`; `deck_slides == len(deck.slides)` и `manifest.slides == len(data.slides)` у всех 24;
  `schema_version == 2` (manifest и data); `sum(l['slides']) == 513`; `sum(deck_slides) == 497 ==
  sum(len(deck.slides))`; строка сборки `env: lessons 24, slides 513` в `built_site.proc.stdout`.
- Детекторы: пилот `auto`/`draft=true`, чужой `marked`, `schema_version=3`, порча `deck_slides`/`slides`,
  пропавшая строка сборки — красные. **PASS.**

### VIS-78 — marked-колода только из помеченных
- Тесты: `test_inv_vis78_marked_deck_only_marked_and_layout` (стр. 659),
  `test_inv_78_detector_unmarked_notes_skip_reorder_caught` (стр. 690); `_vis78_problems` (стр. 601).
- Проверено: каждый `deck.slides[*].cells` ⊆ множества ячеек с `metadata.slideshow.slide_type ∈
  {slide, subslide, fragment}`; индексы возрастают, дублей нет; каждый слайд начинается с одной `slide`-ячейки;
  колода покрывает все помеченные (39/29) и число слайдов = числу меток `slide` (20/13); `n` — порядковый номер;
  `layout`, `layout_error`, `figures`, `text_chars`, `title` согласованы с пересчётом `_deck_layout` (пересчёт
  VIS-78 передаёт `figures=None, interact=None`, но берёт кегль из `cell['figure_min_fonts']` — согласовано со
  сборкой после правки hero); лесной график 16 — единственная фигурная ячейка слайда 11, рядом
  `b10d-estimate-res-md`.
- Детекторы: непомеченная ячейка, обратный порядок, неверный `layout`, `notes`/`skip` в разметке — красные.
  **PASS.**

### VIS-79 — фигуры перевыгнаны, байты неизменны
- Тесты: `test_inv_vis79_figures_rebuilt_bytes_unchanged` (стр. 764), `test_inv_79_detector_changed_svg_or_tool_sha_caught`
  (стр. 792); `_figure_file_problems` (стр. 727), `_figure_identity_problems` (стр. 742).
- Проверено: `notebook_sha256` 02/16 = sha256 размеченных ноутбуков; все 24 манифеста с единым
  `tool_sha256` = `25a05e1ee5961279a49880c1b3e598978f7e0bab10c3c70657375ed8de571cfa`; все файлы фигур/кадров
  манифестов существуют и совпадают по sha256 с `light_sha256`/`dark_sha256`; эталоны c101 (l02) и gen026 (l16)
  совпадают (четыре sha256 — см. «Факты»); `reports/viz-figures.json` totals 207/35/23/1252, l02 19/2, l16 11/2;
  дифф задачи по фигурам — только `figures/l02/manifest.json` и `figures/l16/manifest.json`, отчёт не в диффе.
  `git diff --name-status bff3a06^ bff3a06 -- figures/l02 figures/l16` — только эти два манифеста; изменений
  SVG/PNG нет.
- Детекторы: подменённый `light_sha256` эталона, `tool_sha256` — красные. **PASS.**

### VIS-80 — AI-04 критерий 1 зелёный (слой л02)
- Тесты: `test_inv_vis80_ai_core_layer` (стр. 809), `test_inv_80_detector_ai_core_layer_non_additive_red`
  (стр. 861); в `test_AI_core_untouched.py` — `test_vis09c_pinned_layer_guards`, `test_inv_1_core_bytes_equal_base`
  (оба в (a) зелёные).
- Проверено: `VIS09C_TASK == "VIS-09c"`, `VIS09C_KEYS == ["02"]`, 39 записей, 20 `slide` + 19 `fragment`;
  `02 ∈ CORE_KEYS`, `02 ∉ ADR_CORE`, `16 ∉ CORE_KEYS/CALC_KEYS/ADR_CORE`; `core_files_errors(base, ROOT) == []`
  (критерий 1 целиком, л02 через слой); `_pinned_vis09c_layer_errors(base) == []`; правило `_metadata_errors`
  допускает базу и базу+аддитивный `slideshow` зарегистрированной роли, иначе красный (проверены оба
  «виновника»: роль и посторонний ключ — разные сообщения); защита ловит мёртвую запись, лишнюю разметку,
  роль вне `{slide, subslide, fragment}`.
- Детекторы: изменённый `source` записанной markdown-ячейки, посторонний ключ `metadata`, неаддитивный
  `slideshow`, `notes`/`skip`, лишняя метка, мёртвая запись, не та роль — красные; `outputs` markdown-записанной
  ячейки — красный (после закрытия дыры тестером); `outputs` code-ячейки — по общему правилу ENV-09/ENV-43.
  **PASS** (оговорка по `outputs` code-ячеек — «Расхождения», п. 1).

### VIS-81 — границы 09c
- Тесты: `test_inv_vis81_boundary_task_diff_within_allowed` (стр. 1353),
  `test_inv_vis81_detector_lists` (стр. 1374), `test_inv_vis81_detector_synthetic_history` (стр. 1433);
  `_start_commit` (стр. 1312), `_closing_commit` (стр. 1316), `_task_paths` (стр. 1345).
- Проверено: START — первый коммит после `2758875`, добавляющий `specs/VIS-09c.md` (`a6274d6`); конец
  **заморожен** на `cd77f9e` (круг 2), поэтому коммиты тестера/ревьюера в дифф не входят; дифф
  `a6274d6..cd77f9e` (11 путей, см. «Факты») ⊆ разрешённых путей круга 1 + круга 2; `env/build.py` разрешён
  (круг 2, только правки 1–2 спеки), прочие `env/**`, `design/**`, `site/**`, `course_viz/**`, инструмент
  фигур, чужие ноутбуки/тесты, ADR, бэклог/PROGRESS — запрещены; по фигурам в диффе только два
  `manifest.json`; `tests/test_VIS09c.py` и `env/build.py` в диффе есть.
- Детекторы: списки разрешённых/запрещённых путей (включая `env/build.py` — разрешён, `env/js/deck.js` —
  запрещён); синтетическая история: START/закрывающий, правка после закрывающего в дифф не входит, запрещённый
  путь (`env/js/deck.js`) внутри задачи красный, `env/build.py` внутри задачи разрешён. **PASS.**
- Примечание: в круге 1 закрывающий был первым коммитом, добавившим `tests/test_VIS09c.py` (`bff3a06`), из-за
  чего дифф круга 2 (`env/build.py`) в границы не попадал; тестер заморозил конец на `cd77f9e` и добавил
  `env/build.py` в разрешённые пути круга 2 (см. «Расхождения», п. 2).

### VIS-82 — hero-правило кегля
- Тесты: `test_inv_vis82_hero_requires_svg_font_at_least_n` (стр. 1055),
  `test_inv_82_detector_hero_low_svg_font_caught` (стр. 1099); `_vis82_problems` (стр. 989),
  `_cell_aspect_value` (стр. 976), `_svg_font_file` (стр. 925), `_cell_svg_fonts` (стр. 944), `_deck_of_svg`
  (стр. 1030), `_deck_of_png` (стр. 1043).
- Проверено на корпусе: hero ⟺ ровно 1 фигурная ячейка & `figures == 1` & `text_chars ≤ 280` & `aspect > 1.2` &
  (кегль SVG неизвестен или `min_font × 1728 / 900 ≥ 24`); `layout: hero` есть ровно у `l08[18]`, у него
  `text_chars 147`, `aspect 1.778`, кегль `12.854947 → 24.6815 ≥ 24`; у л02 и л16 hero нет; l02 c15/c18/c101 —
  `text` с `figures = 1`, кегли `12.0/11.648/11.0` → `23.04/22.3642/21.12 < 24`, aspect `2.9872/3.7821/2.2819 > 1.2`,
  `text_chars 17/38/277 ≤ 280` (то есть в `text` они ушли именно по кеглю). `min_font`/`aspect` не просочились
  в `c['figures']` (ключи пары — только `light`/`dark` и т.п.), кегль — в `figure_min_fonts`.
- Детекторы (синтетика через `build_lesson_data`): SVG-кегль `< 12.5` → `text`, `≥ 12.5` → `hero`; SVG без
  `font-size` → `hero`; PNG (кегль неизбежен) → `hero`; квадратная фигура (aspect 1) → `text`; мутанты
  собранных данных «l02 c15 → hero» и «l08 hero → text» — красные. `tests/test_VIS09b.py` в `cd77f9e` не
  менялся; VIS-30 (`test_vis30_hero_conditions_on_built_data`, синтетика и детекторы) в (a) зелёный. **PASS.**

### VIS-83 — чтение marked = auto
- Тесты: `test_inv_vis83_reading_marked_equals_auto` (стр. 1171),
  `test_inv_vis83_corpus_reading_independent_of_labels` (стр. 1211), `test_inv_83_detector_label_dependent_reading_caught`
  (стр. 1238); `_vis83_reading_problems` (стр. 1146).
- Проверено: для 02/16 `build_lesson_data(nb)` и `build_lesson_data(nb без меток)` дают одинаковые `slides`,
  `cells` по `i,type,source,outputs,solution,role,slide`; `собранные data.slides` = сборке без разметки; чтение
  02/16 — 30/19 (сумма 513); снятие меток → `deck.split = "auto"`, перестановка меток (`slide`↔`fragment`) чтение
  не меняет и даёт `marked`, добавление `fragment` → `auto` (метки `slide` нет), добавление `slide` → `marked`
  при тех же слайдах чтения. На всём корпусе (24 занятия, лекции и семинары): `slides` и `cells` равны чтению
  без меток, `deck.split` = `marked` только при наличии `slide`-метки, сумма слайдов = 513.
- Детекторы: чтение по старым правилам (`split_slides` по меткам) отличается от auto-чтения; подмена
  `source` ловится. **PASS.**

## Прогоны

### (a) Полный блок брифа, Docker
Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS09c.py tests/test_VIS09b.py tests/test_VIS09a.py tests/test_AI_core_untouched.py tests/test_VIZ_figures.py tests/test_VIS07.py tests/test_VIS06.py tests/test_VIS01.py tests/test_VIS02b.py tests/test_ENV01.py tests/test_ENV09.py tests/test_ENV21.py tests/test_ENV31.py tests/test_ENV45.py tests/test_ENV58.py tests/test_ENV67.py tests/test_ENV29c.py tests/test_V1.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis09c-a.log`; дословный хвост:
```
SKIPPED [6] tests/test_VIS09b.py:1602: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [3] tests/test_VIS07.py:444: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [3] tests/test_VIS07.py:655: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [3] tests/test_VIS06.py:181: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [1] tests/test_VIS02b.py:657: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [8] tests/test_ENV26.py:371: нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно
418 passed, 24 skipped, 30 deselected in 1819.02s (0:30:19)
```
EXIT=0.

### (b) После коммита тестера, Docker
Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS09c.py tests/test_VIS09b.py tests/test_ENV01.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Дерево перед прогоном: `git status --short` — `M specs/VIS-09c.md` (изменение архитектора, круг 2; в коммит
тестера не входило) и `?? research/` (чужой untracked, не трогали); остальное чисто. Лог
`C:\Users\Ivano\AppData\Local\Temp\vis09c-b.log`; дословный хвост:
```
SKIPPED [6] tests/test_VIS09b.py:1602: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
77 passed, 6 skipped in 151.73s (0:02:31)
```
EXIT=0.

### (c) Нативно после Docker (`.venv-tests`, `PYTHONUTF8=1`)
```
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 513
RC_SITE=0
design/tokens.json: OK
RC_TOKENS=0
```
(логи `%TEMP%\vis09c-c-site.log`, `%TEMP%\vis09c-c-tokens.log`; `site_build/` gitignored, дерево не загрязнено).

## Расхождения

1. **VIS-80: `outputs` записанных ячеек (закрыта дыра тестером; остаётся оговорка по code-ячейкам).** Спека
   (Т.5, VIS-80) требует: у записанной ячейки `source`/`outputs`/… равны базе, иное — красное. В круге 1
   правило `_metadata_errors` проверяло только `metadata`, а `outputs` markdown-записанной ячейки
   (`pCN3YAobmTzY`) при добавлении проходили критерий 1 зелёными (минимальное воспроизведение: копия л02,
   `c['outputs']=[{"output_type":"stream","name":"stdout","text":["лишний вывод\n"]}]` для ячейки 3 →
   `core_files_errors(base, копия, keys=['02']) == []`). Тестер закрыл дыру в `tests/test_AI_core_untouched.py`
   (в `_notebook_errors` для VIS-09c-записанных не-code ячеек добавлена проверка `outputs == база`; в
   ENV_TEXT_EDITS-ветке — та же для markdown) и добавил детектор в `tests/test_VIS09c.py`
   (`test_inv_80_detector_ai_core_layer_non_additive_red`, мутация `md_outputs` → «outputs изменён»). Теперь
   `outputs` markdown-записанной ячейки красный, как в прочих слоях.
   **Оговорка:** `outputs` code-ячейки по-прежнему меняются свободно — это общее правило ENV-09e/ENV-43
   (перевыполнение), и существующий детектор `test_neg_env43_pinned_detectors` прямо требует свободы outputs
   для записанных code-ячеек л02 (58, 74, 81, 100, пересекаются с VIS09C). Запирание outputs code-ячеек в
   Vis09c-слое сломало бы этот действующий страж; буква Т.5 в части code-`outputs` расходится с принятым
   правилом ENV-09. Это не ослабление слоя (он только добавляет аддитивный `slideshow`), но требует решения
   форман/архитектора: уточнить текст Т.5 или менять правило ENV-09/ENV-43 отдельной задачей. Минимальное
   воспроизведение: копия л02, очистить `outputs` у `E2tV7JY0ibGs` → `core_files_errors(...) == []`.
2. **VIS-81 в круге 1 не видел круг 2 (исправлено тестером).** `_closing_commit` брал первый коммит после
   START, добавляющий `tests/test_VIS09c.py` (`bff3a06`), поэтому коммит круга 2 `cd77f9e` (`env/build.py`)
   в дифф задачи не попадал, а `env/build.py` был в `FORBIDDEN_RX`. Тестер заморозил конец на `cd77f9e`
   (`ROUND2_CLOSING`), добавил `^env/build\.py$` в `ALLOWED_RX` (круг 2; прочие `env/**` запрещены) и обновил
   детекторы списков/синтетической истории и утверждения граничного теста (`env/build.py` и
   `tests/test_VIS09c.py` в диффе; `closing == cd77f9e`). Дифф `a6274d6..cd77f9e` — 11 путей ⊆ разрешённых.
3. **`_strip_slideshow` сборки сохраняет `notes`/`skip`** (круг 2, спека предписывала удалить ключ целиком).
   У 02/16 `notes`/`skip` нет (проверено VIS-33), поэтому чтение совпадает с «ноутбуком без
   `metadata.slideshow`»; тест VIS-32/83 сравнивает через свой `_strip_slideshow` (снимает ключ целиком), на
   02/16/синтетике VIS-83 это эквивалентно; ENV-4 (`notes` как часть чтения) зелёный. Не дефект, зафиксировано
   кодером.
4. **`specs/VIS-09c.md` в рабочем дереве изменён** (архитектор добавил раздел «Круг 2», 151 строка) и в
   коммиты кодера не входил; тестер спеки не касался. В дифф задачи `a6274d6..cd77f9e` (заморожен) это
   изменение не входит. Стоит закоммитить/учесть форманy.
5. **`tests/test_ENV01.py`: новых строк 3, а не 4** (как и зафиксировал кодер): `^specs/VIS-09c\.md$` уже была в
   HEAD; добавлены `test_VIS09c.py`, `reports/(coder|tester|reviewer)-VIS-09c.md`, `reports/cycles/VIS-09c-.*\.json`.
   ENV-01 в (a) зелёный.
6. **Браузерные/headless-тесты в Docker — skip** (как в образе `course-tests`): структурные части VIS-09b и
   прочих инвариантов зелёные; ручная браузерная проверка — за ревьюером/форманом (вне 09c).
7. **`tests/test_B13h.py` не запускался** по указанию задания (untracked `research/` — чужой, не трогали).

## Итог

**ALL_PASS** по инвариантам VIS-31, VIS-32, VIS-33, VIS-34, VIS-77, VIS-78, VIS-79, VIS-80, VIS-81, VIS-82,
VIS-83 (VIS-30 зелёный без правок `test_VIS09b.py`). Тестер закрыл две дыры тестов: VIS-80 (`outputs`
markdown-записанной ячейки теперь красный; `outputs` code-ячеек — по действующему правилу ENV-09/ENV-43,
оговорка в «Расхождениях», п. 1) и VIS-81 (границы видят круг 2, конец заморожен на `cd77f9e`,
`env/build.py` разрешён только правками 1–2). Факты: чтение 513 (л02 30, л16 19), колода 20/13, сумма
`deck_slides` 497, hero ровно `l08[18]`, l02 c15/c18/c101 — `text` (кегли 12.0/11.648/11.0 → 23.04/22.3642/21.12),
SVG 0 изменённых, tool_sha256 24 манифестов единый.

