# L02-01a — отчёт кодера

**Спека:** `specs/L02-01a.md` v1.0 · **Стандарт:** `specs/STYLE-01.md` v1.0 · **Родитель:** `specs/L02-01.md` v1.0.
**Ветка:** `l02-01`, worktree `.course-tools/work/l02-01` от `06d750a3`. Только HTC; синхронизация
Teacher/student/Lectoria и merge не выполнялись (только финальный слой z).

## Что сделано

- **Ноутбук 02 — 128 ячеек, изменены source ровно 5 markdown-ячеек** по §2 спеки:
  - [2] `j6qO7TW6mdP_` — вступление: 2 предложения про A/B-тестирование как РКИ; маркетинговая вода удалена.
  - [4] `L1I-ZjVVpJYB` — идеальное тестирование: 3 шага + короткая финальная мысль.
  - [5] `uXne4pn7mQgA` — bold-заголовок сохранён, 4 bullet (идеальный эксперимент не дублируется).
  - [6] `uXne4pn7mQgA-2` — ATX `### Ключевая идея РКИ` сохранён, 5 bullet, дубли рандомизации объединены.
  - [7] `uXne4pn7mQgA-3` — ATX `### Почему РКИ — золотой стандарт` сохранён, 5 bullet + 4 вложенных ограничения,
    фраза про справку ниже сохранена.
  - Ведущая пустая строка перед ATX в [6]/[7] сохранена как в базе (иначе меняется разбиение на слайды).
  - Остальные 123 ячейки (id/type/metadata/source), code/выводы/PNG, формулы, таблицы, активы,
    защищённые [17]/[31]/[32] и 6 ATX-якорей не менялись. Перевыполнение ноутбука не требовалось.
- **Новый `tests/l0201_registry.json`:** 128 cells (id/type/source_sha256/metadata_sha256), notebook_meta_sha256,
  ported_outputs `{}`. Канонизация — как в AI-core.
- **`tests/test_AI_core_untouched.py`:** добавлены `L0201_REGISTRY`, `l0201_problems(nb)` (проверка meta, 128 cells,
  id/type/source/meta sha, сообщения `02: … L02-01a`), ветка `key == "02"` в `_notebook_errors`;
  в `test_p107_layer_is_registered_and_live` жёсткое `changed == [17, 32]` заменено `l0201_problems(now) == []`
  (плюс сохранены проверки 128 cells, метаданных, P107_CELLS SHA для 17/32, code-файлов). Негативные контроли
  (порча любой ячейки/metadata/кода) остаются красными.
- **`tests/test_P1_05_lecture.py` / `tests/test_P1_07_lecture.py`:** жёсткое `changed == [17, 32]` заменено
  `l0201_problems(nb) == []`; protected SHA/структура/неизменность не-source ключей [17]/[31]/[32] и все
  остальные проверки сохранены. `test_P1_04_lecture.py` не менялся.
- **`tests/p106_registry.json` (l02):** changed `[2,4,5,6,7,17,18,22,32,35,42,48,58,66,76,84,87,92,98,102,108,112]`;
  sha [2,4,5,6,7] новые, `changed=true`, `before_sha256`/id/type прежние; `visible_sha256`/`slides_sha256`
  пересчитаны (`ce931d0c…`, `bfdcd26e…`); 128/45/173, totals 1753/503, l02 visible 128/slides 30,
  `numcheck_before["02"]` без изменений. Суммы `test_P1_06` не менялись (128/45 те же).
- **`tests/test_ENV01.py`:** добавлен узкий блок L02-01a (`specs/L02-01.*.md`, `tests/test_L02_01.*.py`,
  `reports/.*L02-01.*.md`, `reports/cycles/L02-01.*.json`, `tests/l0201_registry.json`).
- **Новый `tests/test_L02_01a.py`:** INV-L02-01A-01…05 (структура/защищённые/якоря; точные тексты/пули/негативы;
  реестры и стражи; build/headless; границы).
- `tests/test_L01_*`, `tests/l0104_registry.json`, `test_P1_06.py`, `env/*`, `practice-kit/*`, `figures/l02`,
  `assets/*`, README/ADR не менялись.

## Команды и фактические результаты

Все прогоны — с `TEMP/TMP/TMPDIR` внутри `site_out/L02-01a`; AI-core — с `--basetemp` на коротком subst-пути
внутри `site_out` (длинные пути Windows в исходном TEMP не дают `shutil.copytree` скопировать ассеты).

| Команда | rc | Результат |
|---|---:|---|
| `python site/build_site.py` | 0 | 24 занятия, 503 слайда; l02 — 128 ячеек, 30 слайдов |
| `python env/build.py --check` | 0 | «Итог: 24 из 24 ok» |
| `pytest tests/test_L02_01a.py -q` | 0 | **5 passed** (включая headless; 8.79 с; лог `site_out/L02-01a/pytest_new_final.log`) |
| `pytest tests/test_AI_core_untouched.py -q --basetemp=R:\b` | 0 | **17 passed** (9.22 с) |
| `pytest tests/test_P1_04_lecture.py tests/test_P1_05_lecture.py tests/test_P1_07_lecture.py -q` | 0 | все passed (в общем прогоне 27 passed вместе с L02 и AI-core до environmental-падений AI-core; после short-path AI-core 17 passed) |
| `pytest tests/test_P1_06.py -q -m "not slow and not aggregator"` | 1 | **15 passed** + baseline `test_p106_practices_untouched` (p2..p7 blocks.json, не регрессия) |
| `pytest tests/test_ENV58.py tests/test_ENV06.py tests/test_ENV57c.py -q` | 1 | 26 passed, 2 failed preexisting: ENV58 `execution_count=20` у `l02-peeking-pvalue` (не None в базе), ENV57c `render.js` не содержит ожидаемого маркера `dupNote` (не наши правки) |
| `pytest tests/test_V1.py -q -m "not slow and not aggregator" -k "not corpus_total"` | 0 | 27 passed, 4 deselected |
| `pytest tests/test_V2.py tests/test_V3.py -q` | 1 | 60 passed, 1 failed preexisting `test_V3.py::test_inv_5_test_b03_cell_lookup_green_on_rev` (исторический B03 ждёт «(см. П1» в ячейке 01; не связано с l02) |
| `pytest tests/test_ENV01.py -q -k diff_within_whitelist` | 1 | только давний F7 `.github/workflows/publish_versions.yml` (после коммита) |

Headless (в составе `test_l02_01a_04_build_and_headless`): `read.html#l02` — 105 markdown + 20 `.cell-code`
(включая 42/48 как `cell-interactive`; в l02.json 23 code-ячейки, b14-функции сгруппированы) = 125 `.cell`
(чтение опускает 3 пустых md-элемента), **21 `details.code-block`**, **35 `.katex-display`**, 2 overflow
(`#cell-32` защищённый и `#cell-46` — как в базе, не чинились), 5 таблиц, **1 walkthrough-бокс** (`#cell-99`),
`.frames-panel`=0, `input[type=range]`=0, 0 kernel-URL, ошибок загрузки нет; ключевые фразы новых [2]/[4]/[5]/[6]/[7]
видны, старых маркетинговых фраз нет.

## Замечания / baseline

- ENV58 (execution_count) и ENV57c (render.js) падают на базе `06d750a3` вне l02-зависимостей — зафиксированы,
  не чинились по §4/§5 спеки.
- `test_p106_practices_untouched` — baseline-долг P1-09/P1-10.
- Синхронизация Teacher/student/Lectoria и merge в main не выполнялись — это z.
