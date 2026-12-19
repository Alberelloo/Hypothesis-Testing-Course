# Тест-отчёт VIS-10

**Задача:** VIS-10 (ре-бейзлайн 11 тестов-стражей после VIS-02b/VIS-07/VIS-09b; инварианты VIS-74, VIS-75, VIS-76) ·
**Спека:** `specs/VIS-10.md` · **Роль:** тестер (`tester-vis10`) · **Ветка:** `autonomous-merged` ·
**HEAD кодера:** `8ad2ae0` · **База границ:** `e6d7447` (коммит спеки) · **Дата:** 2026-12-19.
**Окружение:** Docker `course-tests:latest` — все pytest-прогоны; нативно `.venv-tests\Scripts\python.exe`
(Python 3.13) — только вспомогательные проверки без pytest (разбор ноутбуков/манифестов, независимый AST-пересчёт,
sha256, вызов проверяющих функций `test_ENV57a`/`test_VIS10`, git). Ничего не устанавливалось, `--basetemp`
не задавался, корпус и фигуры не перевыгонялись.

## Сводка

- **Инварианты VIS-74, VIS-75, VIS-76 — все PASS. Итог: ALL_PASS.**
- `tests/test_VIS10.py`: **3 функции-теста** (у кодера было 2; тестер добавил 1 —
  `test_vis76_stray_root_variable_is_not_ignored`). В прогоне (c): **3 passed**.
- 11 стражей VIS-74 и `test_ENV01E_diff_within_whitelist` — **PASSED** в Docker-прогоне (a) на дереве кодера
  `8ad2ae0` (лог `%TEMP%\vis10-t-a.log`).
- Независимо подтверждено (нативно):
  - `figures/l06/manifest.json` — **8 фигур**: `b11-weekly`, `viz_expectation`, `QliO3mPOXe0v`, `RVDWY0RnnLCP`,
    `Mj9q78_oqbe3`, `Gc_niXtqCy2M`, `gen040`, `l06-design-plane`; все 8 ячеек есть в ноутбуке л06,
    у `l06-design-plane` один вывод `image/png` (`metadata.id = l06-design-plane`, code-ячейка);
  - независимый AST-пересчёт `interact`-вызовов по 24 ноутбукам — **35**; распределение совпадает с
    `AST_DISTRIBUTION`: `{'01': 1, '02': 2, '04': 3, '05': 4, '06': 2, '07': 3, '08': 2, '09': 3, '10': 3,
    '11': 1, '12': 5, '13': 1, '14': 1, '15': 2, '16': 2}`; `runner._ast_interact` — тоже 35;
  - sha256 `figures/l16/gen026-light.svg` = `89cb587788b19953a93ecf2527d2588a36b64b42d24979ee57a75a107d44c232`,
    `gen026-dark.svg` = `9f1a26c936dce7978848bfba3b672b7b0be8513a8600965947d0b87a6e75fab2` — совпадают с
    `GEN026_SHA` и с `figures/l16/manifest.json`;
  - CSS (`env/css/app.css`): темы `light/dark/system`, в каждой палитре 35 ключей, `--slide-*` в палитрах — **0**;
    `:root` база без `--slide-*` — ровно 5 `--box-*` (`--box-key`, `--box-example`, `--box-practice`, `--box-warn`,
    `--box-muted`), `--slide-*` — ровно 13; `FAMILIES` — 5; `box_mix(css) == (0.4, 0.12)`;
    `contrast_problems(css) == []`;
  - V1: корпус аудита **196** (195 + `l06-design-plane`), ENV-58 = **10**, итог без П5/П6 = **206**;
    в л06 8 code-ячеек с растровым выводом (по 1, включая `l06-design-plane`); `p5.ipynb` — 0, `p6.ipynb` — 1
    (вне счёта аудита);
  - ENV-181: токенизатор по всем `tests/*.py` (не-COMMENT токены) — **0** находок `slides <число>`; сырой
    построчный `grep` по `tests/*.py` — тоже 0 (литералов нет даже в комментариях);
  - `tests/test_ENV01.py`: блок VIS-10 — 4 регулярки (`specs/VIS-10\.md`, `tests/test_VIS10\.py`,
    `reports/(coder|tester|reviewer)-VIS-10\.md`, `reports/cycles/VIS-10-.*\.json`); `^specs/VIS-10\.md$` —
    ровно 1 вхождение (унаследована из `e6d7447`), дубля нет;
  - `tests/test_ENV57a.py`: посторонняя переменная `:root` (не `--slide-*`) по-прежнему ломает
    `len(base) == len(FAMILIES)` (мутант `--stray-vis76: 1px` → `AssertionError`, `len(base) == 6`); удаление
    `--box-key` → `AssertionError` (`len(base) == 4`); `--box-key: #f7f7f7` → 2 проблемы контраста
    (`рамка 1.16:1 < 1.5:1`, `штрих 1.06:1 < 3.0:1`); подмена `--slide-canvas-w` на `#3b6fd4` не меняет ни
    `contrast_problems`, ни палитры;
  - границы коммита `8ad2ae0`: 10 путей, все ⊆ разрешённых спекой; `tests/test_ENV66.py`, ноутбуки, `figures/**`,
    `env/**`, `design/**`, `course_viz/**`, ADR, `specs/**`, бэклог/PROGRESS — не в диффе.
- Прогон (a), Docker, дерево кодера: **182 passed, 20 skipped, 5 deselected in 331.53s (0:05:31)** (`rc=0`).
- Прогон (b), Docker, пограничные стражи: **165 passed, 11 skipped, 25 deselected in 322.28s (0:05:22)** (`rc=0`).
- Прогон (c), Docker, после коммита тестера (чистое дерево): **101 passed, 5 deselected in 295.25s (0:04:55)** (`rc=0`).

## По инвариантам

### VIS-74: 11 перечисленных тестов зелёные на HEAD `8ad2ae0`

Все 11 — PASSED в прогоне (a); лог `%TEMP%\vis10-t-a.log`.

| # | Тест | Файл:строка | Что заморожено (код) | Вердикт |
|---|---|---|---|---|
| 1 | `test_env_32_artifact_matches_notebook` | `tests/test_ENV09.py:105-115` | `notebook_sha256 == _sha256(NB06)`; `len(manifest["figures"]) == 8`; побайтные sha каждой SVG | PASS |
| 2 | `test_env_34_site_build_reads_artifact` | `tests/test_ENV09.py:204-221` | бандл побайтно равен `figures/`; `len(fig_cells) == 8` (поле `figures` в данных сборки) | PASS |
| 3 | `test_env_96_ast_recount_and_statuses` | `tests/test_ENV21.py:351-394` | независимый AST-пересчёт == 35, `per_lesson == AST_DISTRIBUTION`; `len(calls) == len(runner._ast_interact)`; л06 — 2 кандидата, оба `ok` | PASS |
| 4 | `test_env119_figure_unchanged_and_manifest_fresh` | `tests/test_ENV29c.py:252-259` | `GEN026_SHA` light/dark == манифест; `manifest["notebook_sha256"] == digest` ноутбука | PASS |
| 5 | `test_env175_1_css_boxes_and_contrast` | `tests/test_ENV57a.py:527-543` | `source_problems == []`; `box_mix == (0.40, 0.12)`; `contrast_problems == []`; ссылки `--box-*` → палитра; мутанты рамки/литерала | PASS |
| 6 | `test_env66_source` | `tests/test_ENV66.py:119-126` | `source_problems == []` (через `t57._theme_blocks`), 5 семей × 3 темы, цвета `--green`, min ΔE76 | PASS |
| 7 | `test_env66_detector_is_red[js]` | `tests/test_ENV66.py:147-156` | 4 мутанта `MUTATIONS_JS` (ENV-66.1) — каждый красный | PASS |
| 8 | `test_env66_detector_is_red[css]` | `tests/test_ENV66.py:137-156` | 5 мутантов `MUTATIONS_CSS` (ENV-66.2/66.3) — каждый красный | PASS |
| 9 | `test_env181_no_slides_literal_in_code_of_any_test_file` | `tests/test_ENV68.py:95-101` | tokenize-сканер `tests/*.py`: не-COMMENT токены без `slides <число>` | PASS |
| 10 | `test_inv_2_corpus_total_is_195` | `tests/test_V1.py:588-603` | `AUDIT_TOTAL = 196`, `EXPECTED_TOTAL = 206`; точные равенства в `_inv2_total_problems` (581–584) | PASS |
| 11 | `test_inv_2_corpus_total_detector_added_or_removed_raster_is_red` | `tests/test_V1.py:609-647` | мутанты +1/−1/0 красные; П5/П6 на счёт не влияют | PASS |

Кратко по коду и фактам:

1. **ENV-09 (ENV-32).** Код (105–115): сверка `notebook_sha256`, `assert len(manifest.get("figures", [])) == 8`,
   затем для каждой фигуры обеих тем `is_file()` и `_sha256(...) == f["{side}_sha256"]`. Изменён только
   литерал `7 → 8` (строка 110); `notebook_sha256` и побайтные проверки не тронуты. Факт: манифест л06 —
   8 фигур (список выше), 8-я `l06-design-plane`. Детектор: удалить фигуру из манифеста → `7 != 8` (красный);
   изменить файл фигуры → расхождение sha (красный).
2. **ENV-09 (ENV-34).** Код (204–221): `bundle` побайтно равен `src` (`set(bundle) == set(src)` и
   `bundle[name] == src[name]`), `fig_cells = [c for c in data["cells"] if "figures" in c]`,
   `assert len(fig_cells) == 8` (строка 219). Факт: сборка размечает фигуру по записям манифеста
   (`env/build.py::_cell_is_figure`), 8 записей → 8 ячеек с полем `figures`. Детектор: −1 фигура в манифесте
   → 7 ячеек ≠ 8 (красный). Изменён только литерал (219).
3. **ENV-21 (ENV-96).** Код (65–67): `AST_DISTRIBUTION` — `"07": 3`, `"09": 3`; строка 372:
   `assert total == 35 and per_lesson == AST_DISTRIBUTION`. Независимый пересчёт (356–371, `ast.Call`
   `interact/interact_manual/interactive`) и сверка `len(calls) == len(runner._ast_interact(src))` (367)
   не тронуты; л06 (374–390) — 2 кандидата `ok`. Факт: AST-пересчёт по 24 ноутбукам — 35, распределение
   совпадает; `runner._ast_interact` — 35. Детектор: убрать interact-вызов → 34 ≠ 35 и распределение
   расходится (красный). Изменены только ожидания и комментарии/докстринги (11, 65–67, 352, 372).
4. **ENV-29c.** Код (46–50): `GEN026_SHA` light/dark; тест (252–259) сверяет sha манифеста с эталоном и
   `manifest["notebook_sha256"] == digest`. Сверка свежести манифеста (258–259) не менялась. Факт: sha256
   файлов `gen026-light.svg`/`gen026-dark.svg` — ровно новые литералы, совпадают с манифестом l16.
   Детектор: любой байт SVG меняет sha → красный; устаревший манифест → красный.
5. **ENV-57a.** Код (`_theme_blocks`, 238–256): в `base` из `:root` идут только объявления без префикса
   `--slide-` (строка 251); `assert ... len(base) == len(FAMILIES)` (255) — 5. `FAMILIES` (61–67),
   `box_mix` (294–300), `contrast_problems` (303–320), `source_problems`, `MUTATIONS_CSS` (493–504, 10 шт.)
   не тронуты. Факт: 3 темы × 35 ключей, `--slide-*` в палитрах 0, база 5 `--box-*`, `box_mix == (0.40, 0.12)`,
   `contrast_problems == []`. Детекторы/мутанты: `--box-key: #f7f7f7` → 2 проблемы контраста; посторонняя
   переменная `:root` → `AssertionError` (`len(base) == 6`); удаление `--box-key` → `AssertionError`
   (`len(base) == 4`); подмена `--slide-canvas-w` → без изменений. Все 10 `MUTATIONS_CSS` и 9 `MUTATIONS_JS`
   зелёные в (a).
6. **ENV-66.** Файл не менялся (0 путей в диффе `8ad2ae0^..8ad2ae0`); `family_paint` (63–73) и
   `source_problems` (84–116) вызывают `t57._theme_blocks`/`t57.source_problems` → тест зелёный благодаря
   правке `_theme_blocks`. `test_env66_source` PASSED (a).
7. **ENV-66 [js].** 4 мутанта `MUTATIONS_JS` (129–136) — PASSED (a).
8. **ENV-66 [css].** 5 мутантов `MUTATIONS_CSS` (137–144) — PASSED (a).
9. **ENV-68 (ENV-181).** `SLIDES_LITERAL_RX` (70) и `slides_literal_lines` (75–83) не менялись;
   `test_env181_no_slides_literal_in_code_of_any_test_file` (95–101) — PASSED (a). Изменён только
   докстринг `tests/test_VIS09b.py:30-31`: `slides 513` → `slides N` (N — из манифеста), число `510` оставлено.
   Факт: 0 находок сканера по `tests/*.py` (и 0 сырых строк); ни в `test_VIS09b.py`, ни в `test_VIS10.py`
   литерала нет. Детектор сканера (`test_env181_detector_...`, 104–117) по-прежнему ловит литерал в
   коде/докстринге.
10. **V1 (INV-2).** Код (529–532): `POST_AUDIT`, `AUDIT_TOTAL = 196`; (542–550) `ENV58_RASTERS` (10 выводов,
    7 ячеек); (562) `EXPECTED_TOTAL = 206`; `_inv2_total_problems` (565–585) — точные `!=` (`total != AUDIT_TOTAL`,
    `total + env58 != EXPECTED_TOTAL`); тест (588–603) — `assert EXPECTED_TOTAL == AUDIT_TOTAL + sum(ENV58_RASTERS.values())`.
    Изменены только пины 195→196/205→206 и комментарии/докстринг; `POST_AUDIT`/`ENV58_RASTERS` и точные
    равенства не тронуты. Факт: аудит 196, ENV-58 10, итог 206; `l06-design-plane` — 1 `image/png`, не в
    `POST_AUDIT` и не в `ENV58_RASTERS`. PASSED (a).
11. **V1 (детектор).** Код (609–647): нетронутый корпус — без проблем; (+1) лишний PNG в л01 → ровно
    `AUDIT_TOTAL + 1` и `EXPECTED_TOTAL + 1`; (−1) у `l02-peeking-pvalue` → `растровых выводов 1, ожидалось 2`
    и `EXPECTED_TOTAL - 1`; (0) ячейка удалена → красный; П6 не влияет. PASSED (a).

### VIS-75: ре-бейзлайн не ослабил проверок

Доказательства по каждому файлу — в таблице и пунктах VIS-74 выше; отдельно:

- **ENV-09** — дифф `8ad2ae0^..8ad2ae0` по `tests/test_ENV09.py`: ровно 2 замены `== 7` → `== 8` (строки 110,
  219); `notebook_sha256` (109) и побайтные сравнения фигур (111–115) дословно как были.
- **ENV-21** — дифф: `AST_DISTRIBUTION` (07/09 2→3), `total == 33` → `== 35` и тексты (33→35);
  независимый AST-пересчёт (356–371) и сверка с `runner._ast_interact` (367) не тронуты.
- **ENV-29c** — дифф: только `GEN026_SHA` и комментарий (46–50); «манифест свежий» (258–259) не тронут.
- **ENV-57a/ENV-66** — дифф `test_ENV57a.py`: одна строка фильтра (251) + комментарий; `box_mix`,
  `contrast_problems` (пороги 4.5/1.5/3.0), `source_problems`, `MUTATIONS_CSS` не тронуты; `test_ENV66.py`
  не в диффе. Исключается только `--slide-*`: посторонняя переменная `:root` по-прежнему краснит
  `len(base) == len(FAMILIES)` (проверено мутантом). Мутанты `MUTATIONS_CSS`/`MUTATIONS_JS` (слабый контраст
  рамки, литерал вместо ссылки, совпадение цветов семей, слабый фон) зелёные в (a).
- **ENV-181** — дифф `test_VIS09b.py`: только докстринг (30–31); сканер по-прежнему ловит литерал;
  в `tests/*.py` таких строк нет.
- **V1** — дифф: только пины и комментарии; `POST_AUDIT`, `ENV58_RASTERS`, точные `!=`/`==` и детекторы
  (+1/−1/0) сохранены; тест детектора PASSED (a).
- **ENV-01** — в `ALLOWED_RX` добавлены 3 регулярки + комментарий (1026–1029); существующие строки не
  удалялись; `^specs/VIS-10\.md$` — одна (1019, из `e6d7447`).

### VIS-76: `--slide-*` не попадают в палитры тем/боксов

Тесты (`tests/test_VIS10.py`, 3 шт.):

- `test_vis76_slide_tokens_do_not_leak_into_theme_palettes` (43–57): для каждой темы из
  `test_ENV57a._theme_blocks(css)` нет ключа с префиксом `--slide-`; независимый разбор `:root`
  (`_root_base`, 33–40) без `--slide-*` даёт ровно 5 `--box-*` = `FAMILIES`; `--slide-*` ровно 13.
- `test_vis76_slide_token_mutation_does_not_change_box_contrast` (60–80): `contrast_problems(css) == []`;
  для каждого из 13 `--slide-*` подмена значения на `999px` и `#3b6fd4` не меняет `contrast_problems`
  (`[]`) и `_theme_blocks`.
- `test_vis76_stray_root_variable_is_not_ignored` (83–95, **добавлен тестером**): фильтр исключает только
  `--slide-*` — посторонняя переменная `:root` (`--stray-vis76: 1px`) по-прежнему даёт
  `AssertionError` в `len(base) == len(FAMILIES)`, а лишний `--slide-stray-vis76` палитры не меняет.

Код ключевого теста (43–57):
```python
palettes = t57._theme_blocks(css)
assert set(palettes) == {"light", "dark", "system"}, sorted(palettes)
for theme, pal in palettes.items():
    leaked = sorted(k for k in pal if k.startswith("--slide-"))
    assert leaked == [], f"VIS-76: {theme}: --slide-* попали в палитру темы: {leaked}"
base = {k: v for k, v in _root_base(css).items() if not k.startswith("--slide-")}
assert len(base) == len(t57.FAMILIES), (len(base), sorted(base))
assert all(k.startswith("--box-") for k in base), sorted(base)
assert set(base) == {f"--box-{fam}" for fam in t57.FAMILIES}, sorted(base)
slide = sorted(k for k in _root_base(css) if k.startswith("--slide-"))
assert len(slide) == 13 and not (set(slide) & set(base)), slide
```

Факты: 3 темы, по 35 ключей; `--slide-*` в палитрах — 0; база — 5 `--box-*`; `--slide-*` в `:root` — 13;
`contrast_problems(css) == []`. Страж не «вакуумный»: мутант `--box-key: #f7f7f7` → 2 проблемы контраста
(тест 2 краснеет на `contrast_problems(css) == []`); мутант «посторонняя переменная `:root`» → `AssertionError`
(тест 3 краснеет); мутант «лишний `--slide-*`» → палитры не меняются (тест 3 зелёный). Совпадение палитр
при подмене `--slide-canvas-w` проверено отдельно: `contrast_problems` и `_theme_blocks` равны базовым.
Лог: 3/3 PASSED в прогоне (c); вызов трёх функций нативно — `VIS-76 native function calls: OK (3/3)`.

### ENV-01E (критерий 3): `test_ENV01E_diff_within_whitelist`

- Код: `tests/test_ENV01.py:1017-1029` — блок VIS-10: `^specs/VIS-10\.md$` (1019, было в `e6d7447`),
  `^tests/test_VIS10\.py$` (1027), `^reports/(coder|tester|reviewer)-VIS-10\.md$` (1028),
  `^reports/cycles/VIS-10-.*\.json$` (1029) + комментарий (1026). Дубля `^specs/VIS-10\.md$` нет (вхождение 1).
- Тест `test_ENV01E_diff_within_whitelist` (1033–1048) — PASSED в (a) (дерево кодера) и в (c) (после
  коммита тестера: пути `reports/tester-VIS-10.md`, `tests/test_VIS10.py`, `tests/README.md` покрыты).

## Границы

`git diff --name-only 8ad2ae0^ 8ad2ae0` — 10 путей:
`reports/coder-VIS-10.md`, `tests/README.md`, `tests/test_ENV01.py`, `tests/test_ENV09.py`,
`tests/test_ENV21.py`, `tests/test_ENV29c.py`, `tests/test_ENV57a.py`, `tests/test_V1.py`,
`tests/test_VIS09b.py`, `tests/test_VIS10.py` — все ⊆ разрешённых спекой (`specs/VIS-10.md`, «Границы»).
`tests/test_ENV66.py` — не в диффе; ноутбуки, `figures/**`, `env/**`, `design/**`, `course_viz/**`,
`docs/decisions/**`, `specs/**`, `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md` — не в диффе (0 путей).
Untracked `research/` — чужой, не трогался. Кодер не пушил; тестер не пушит.

## Прогоны

Утечки `python -m http.server 8010` перед прогонами проверены (`Get-CimInstance Win32_Process`, фильтр по
`CommandLine`, исключая свой PID и оболочки): процессов с 8010 нет; процессы на 8765 не трогались
(в выводе фильтра — только `http.server 8765`).

### (a) Целевой блок, Docker, дерево кодера `8ad2ae0`

Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_ENV09.py tests/test_ENV21.py tests/test_ENV29c.py tests/test_ENV57a.py tests/test_ENV66.py tests/test_V1.py tests/test_ENV68.py tests/test_VIS09b.py tests/test_ENV01.py tests/test_VIS10.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis10-t-a.log`; дословные последние строки:
```
SKIPPED [1] tests/test_ENV57a.py:548: нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно
SKIPPED [1] tests/test_ENV57a.py:584: нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно
SKIPPED [1] tests/test_ENV57a.py:621: нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно
SKIPPED [3] tests/test_ENV57a.py:649: нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно
SKIPPED [1] tests/test_ENV66.py:193: нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно
SKIPPED [1] tests/test_ENV66.py:237: нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно
SKIPPED [4] tests/test_ENV66.py:266: нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно
SKIPPED [2] tests/test_ENV66.py:307: нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно
SKIPPED [6] tests/test_VIS09b.py:1590: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
182 passed, 20 skipped, 5 deselected in 331.53s (0:05:31)
```
(`rc=0`; 182 passed соответствует версии `tests/test_VIS10.py` кодера — 2 теста; запуск начат до правки
тестером, `test_vis76_stray_root_variable_is_not_ignored` добавлен после и прогнан в (c).)

### (b) Пограничные стражи, Docker, дерево до коммита тестера

Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIZ_figures.py tests/test_VIS01.py tests/test_VIS02b.py tests/test_VIS06.py tests/test_VIS07.py tests/test_VIS03.py tests/test_VIS04.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis10-t-b.log`; дословные последние строки:
```
SKIPPED [1] tests/test_VIS02b.py:657: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [3] tests/test_VIS06.py:181: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [3] tests/test_VIS07.py:444: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [3] tests/test_VIS07.py:655: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [1] tests/test_VIS03.py:204: docker недоступен: импорт в образе course-tests не проверить
165 passed, 11 skipped, 25 deselected in 322.28s (0:05:22)
```
(`rc=0`; `tests/test_VIS05.py` не существует — не запускался; все headless-проверки — skip.)

### (c) После коммита тестера, Docker, чистое дерево

Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS10.py tests/test_ENV01.py tests/test_ENV09.py tests/test_ENV21.py tests/test_V1.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis10-t-c.log`; дословные последние строки:
```
........................................................................ [ 71%]
.............................                                            [100%]
101 passed, 5 deselected in 295.25s (0:04:55)
```
(`rc=0`; дерево чистое — один коммит тестера, untracked `research/` — чужой. В составе прогона
`tests/test_VIS10.py` — 3 passed, `test_ENV01E_diff_within_whitelist` — PASSED. Целевой `-v` по
`tests/test_VIS10.py` после коммита: 3 PASSED, `3 passed in 1.22s`.)

## Расхождения с кодером / спекой

1. **Т.7: 4 строки против 3 новых.** Спека перечисляет 4 строки, включая `^specs/VIS-10\.md$`, но эта строка
   уже была в HEAD (`e6d7447`, строка 1019) — кодер добавил только 3 регулярки + комментарий; дубля нет
   (проверено: вхождение `^specs/VIS-10\.md$` — ровно 1). Состав блока VIS-10 — все 4 пути спеки.
2. **Т.2, комментарий.** Кодер сохранил историческое `5ba0598 (сумма 33)` и добавил `VIS-07 … (сумма 35)`
   вместо замены на `(сумма 35)`; ожидания — ровно `"07": 3`, `"09": 3`, `total == 35`. Фактически точнее
   спеки, ослабления нет.
3. **Т.6, комментарий детектора.** Обновлён комментарий `итог 204` → `итог 205` (следствие `EXPECTED_TOTAL = 206`,
   мутант −1); ассерты детектора не менялись.
4. **Т.8, `len(slide) == 13`.** В `test_vis76_slide_tokens_do_not_leak_into_theme_palettes` есть пин
   «ровно 13 `--slide-*`» — он не сформулирован в VIS-76 как инвариант, но соответствует факту `:root`
   на HEAD и не ослабляет проверку. Замечание на будущее: добавление 14-го токена слайда потребует
   обновить этот пин (как и 5 тестов VIS-76 он переживёт); сейчас — не дефект.
5. **Устаревший комментарий в `tests/test_ENV01.py:1017-1018`** (из коммита спеки `e6d7447`):
   «остальные строки … добавит кодер VIS-10» теперь неактуален (строки добавлены на 1026–1029). Тестер
   файл не правил (граница: `test_ENV01.py` — только реальная дыра, её нет); на тесты не влияет.
6. **Тестер добавил 1 тест** — `test_vis76_stray_root_variable_is_not_ignored` (детектор границы фильтра
   `--slide-*`, VIS-75/76) и строку в `tests/README.md`. Инварианты не ослаблены, факты не менялись.
7. **Нарушений инвариантов не найдено.** Все 11 стражей VIS-74, VIS-76 и `test_ENV01E` зелёные; ни одна
   проверка не ослаблена.

## Изменения тестера

| Файл | Изменение |
|---|---|
| `tests/test_VIS10.py` | +1 тест `test_vis76_stray_root_variable_is_not_ignored` (посторонняя переменная `:root` по-прежнему ломает `len(base) == len(FAMILIES)`, лишний `--slide-*` палитры не меняет); в докстринг модуля добавлено его описание. Итог: 3 теста. |
| `tests/README.md` | в строку истории VIS-10 добавлена фраза о детекторе границы фильтра тестера. |
| `reports/tester-VIS-10.md` | этот отчёт. |

`tests/test_ENV09.py`, `tests/test_ENV21.py`, `tests/test_ENV29c.py`, `tests/test_ENV57a.py`,
`tests/test_ENV66.py`, `tests/test_V1.py`, `tests/test_VIS09b.py`, `tests/test_ENV01.py`, `specs/**`,
ноутбуки, `figures/**`, `env/**`, `design/**`, `course_viz/**`, ADR, бэклог, `docs/PROGRESS.md` — не правились.

## Итог

**ALL_PASS.** VIS-74 — 11/11 PASSED (Docker (a)); VIS-75 — ни одна проверка не ослаблена (диффы — только
замороженные ожидания/докстринг, независимые факты совпадают, мутанты зелёные); VIS-76 — 3/3 PASSED
(включая добавленный детектор границы фильтра), страж не «вакуумный»; критерий 3 (`test_ENV01E`) — PASSED;
границы — 10 путей коммита `8ad2ae0` ⊆ разрешённых. Провалов нет.
