# L02-01b — отчёт кодера

**Спека:** `specs/L02-01b.md` v1.0 · **Стандарт:** `specs/STYLE-01.md` v1.0 · **Родитель:** `specs/L02-01.md`.
**Ветка:** `l02-01`, worktree `.course-tools/work/l02-01`; база слоя `9c7b7b1e` (HEAD слоя a).
Только HTC; синхронизация Teacher/student/Lectoria и merge в main не выполнялись (только `L02-01z`).

## Что сделано

- **Ноутбук 02 — 128 ячеек, source изменён ровно у [8], [9], [10], [12], [13], [16]** (markdown):
  - [8] `c6` — из справки «иерархия доказательности» удалена ровно одна строка
    `*   Внешние классификации приведены по источникам из README; в курсе не проверяются.`; `<details>/<summary>`,
    строка изображения с alt/путём, абзац про blinding, 3 bullet (Guyatt/Sackett 1995; Оксфорд 2009/2011;
    GRADE) сохранены; `README`/«в курсе не проверяются» отсутствуют.
  - [9] — точный текст §2.2: корреляция vs причинность, смешивающие факторы, пример «трендовых товаров»,
    A/B с 3 шагами (контроль/тест, стандарт/новый баннер, конверсия), рандомизация, «золотой стандарт»;
    длинные абзацы про исследования 2000-х/мета-анализы и `observational studies` удалены.
  - [10] — точный текст §2.3: 6 коротких bullet с жирными метками (время/затраты, конфликт интересов,
    этика, внешняя валидность, методологические ограничения, сетевые эффекты) + краткий вывод.
  - [12] — 7 bullet плана; последние два («Роли», «Итерация») сжаты по §2.4.
  - [13] — точный текст §2.5: короткий вводный абзац, 7 нумерованных этапов с жирными метками, абзац
    «**Роли и цикл.**»; code-fence, СПП/кошелёк, 5%/20%/+1% и длинные повторы удалены.
  - [16] — `### Цель тестирования` без двух завершающих пробелов.
  - [0]–[7], [11], [14], [15], [17]–[127] (включая code/выводы/PNG) не менялись; [11]/[14]/[15] и
    защищённые [17]/[31]/[32], 6 ATX-якорей сохранены.
- **`tests/l0201_registry.json`:** пересчитаны все 128 записей; изменились source_sha только у [8,9,10,12,13,16];
  metadata/id/type и `notebook_meta_sha256` без изменений; `ported_outputs={}`.
- **`tests/p106_registry.json` (l02):** `changed` = `[2,4,5,6,7,8,9,10,12,13,16,17,18,22,32,35,42,48,58,66,76,84,87,92,98,102,108,112]`;
  sha [8,9,10,12,13,16] новые, `changed=true`, `before_sha256`/id/type как в базе `06d750a3`; остальные cells
  не изменились; `visible_sha256` = `c8307aa9…` пересчитан; `slides_sha256` = `bfdcd26e…` (слайды — метаданные
  `title/cells/...`, при сохранении структуры не изменились, но пересчитаны по `l02.json`); 128/45/173,
  totals 1753/503, l02 visible 128/slides 30, `numcheck_before["02"]` без изменений.
- **`tests/test_L02_01a.py`** адаптирован точечно по §3.4: `changed == CHANGED` → `set(CHANGED) <= set(changed)`;
  удалён только устаревший цикл равенства base для остальных ячеек; проверка `l02['changed'] == [...]` →
  `set([2,4,5,6,7,17,18,22,32,35,42,48,58,66,76,84,87,92,98,102,108,112]) <= set(l02['changed'])`.
  TARGETS/негативы/protected/SHA/якоря/границы сохранены.
- **Новый `tests/test_L02_01b.py`:** INV-L02-01B-01…05 (структура/защищённые/якоря; точные тексты/актив/негативы/длины;
  реестры и стражи; build/headless; границы/отчёты). `test_AI_core_untouched.py`, `test_P1_04/05/07_lecture.py`,
  `test_P1_06.py`, `test_ENV01.py` в этом слое не менялись.
- `env/*`, `practice-kit/*`, `figures/l02`, `assets/*`, `tests/test_L01_*`, `l0104_registry.json`,
  Teacher/student/Lectoria, README/ADR не менялись.

## Команды и фактические результаты

Все прогоны — с `TEMP/TMP/TMPDIR` внутри `site_out/L02-01b`; AI-core — с `--basetemp` на коротком subst-пути
внутри `site_out` (длинные пути Windows ломают `copytree` ассетов).

| Команда | rc | Результат |
|---|---:|---|
| `python site/build_site.py` | 0 | 24 занятия, 503 слайда; l02 — 128 ячеек, 30 слайдов |
| `python env/build.py --check` | 0 | «Итог: 24 из 24 ok» |
| `pytest tests/test_L02_01b.py tests/test_L02_01a.py -q -k "not 05"` | 0 | **8 passed**, 2 deselected (16.83 с) |
| `pytest tests/test_P1_04_lecture.py tests/test_P1_05_lecture.py tests/test_P1_07_lecture.py -q` | 0 | **11 passed** (0.72 с) |
| `pytest tests/test_AI_core_untouched.py -q --basetemp=R:\b` | 0 | **17 passed** (6.72 с) |
| `pytest tests/test_P1_06.py -q -m "not slow and not aggregator"` | 1 | **15 passed** + baseline `test_p106_practices_untouched` (p2..p7 blocks.json, не регрессия) |
| `pytest tests/test_ENV58.py tests/test_ENV06.py tests/test_ENV57c.py -q` | 1 | 26 passed, 2 preexisting: ENV58 `execution_count` у `l02-peeking-pvalue` не None в базе; ENV57c `render.js` без маркера `dupNote`; `test_ENV58` image/asset проверки проходят |
| `pytest tests/test_V1.py -q -m "not slow and not aggregator" -k "not corpus_total"` | 0 | 27 passed, 4 deselected (14.12 с) |
| `pytest tests/test_V2.py tests/test_V3.py -q` | 1 | 60 passed, 1 preexisting `test_V3.py::test_inv_5_test_b03_cell_lookup_green_on_rev` (исторический B03, не связано с l02) |
| `pytest tests/test_L02_01a.py tests/test_L02_01b.py -q` (финально, после отчёта) | 0 | **10 passed** (13.36 с; лог `site_out/L02-01b/pytest_final.log`) |

Headless (в составе `test_l02_01b_04_build_and_headless`): 1 walkthrough-бокс `#cell-99`, 21 `details.code-block`,
35 `.katex-display`, 2 overflow (`#cell-32` защищённый и `#cell-46` — как в базе, не чинились), 5 таблиц,
`.frames-panel`=0, `input[type=range]`=0, 0 kernel-URL, ошибок загрузки нет; новые фразы [9]/[10]/[12]/[13]/[16]
видны, старые длинные фразы отсутствуют; в DOM `#cell-8` есть `<details>` с summary и `<img>` с alt
`Пирамида иерархии доказательности: от описаний отдельных случаев внизу к метаанализам и систематическим обзорам наверху`
и путём `assets/l02_evidence_pyramid.png`; `README` в тексте c6 отсутствует.

## Замечания / baseline

- ENV58 (execution_count), ENV57c (render.js/dupNote) и V3 исторический B03 — те же baseline-падения, что в
  L02-01a, не связаны с правками слоя b; не чинились.
- `test_p106_practices_untouched` — baseline-долг P1-09/P1-10.
- Синхронизация и merge — только в `L02-01z`; слой не влит в main.
