# L02-01c — отчёт кодера

**Спека:** `specs/L02-01c.md` v1.0 · **Стандарт:** `specs/STYLE-01.md` v1.0 · **Родитель:** `specs/L02-01.md`.
**Ветка:** `l02-01`, worktree `.course-tools/work/l02-01`; база слоя `5189cfc2` (HEAD слоя b).
Только HTC; синхронизация Teacher/student/Lectoria и merge в main не выполнялись (только `L02-01z`).

## Что сделано

- **Ноутбук 02 — 128 ячеек, source изменён ровно у [19], [21], [23], [25], [28], [30]** (markdown):
  - [19] `vis20-02-test-goals` — первый абзац-бокс `**Что показывает вывод.** ` про чтение графика для
    superiority/non-inferiority/equivalence + 3 bullet с гипотезами (Superiority/Non-inferiority/Equivalence).
  - [21] `g1aJcvXavB1A` — сокращённый текст про односторонние/двусторонние тесты; **6 display-формул**
    (`$$…$$`), продуктовые примеры (выдача, устройство, удовлетворённость; среднее, две версии, удержание);
    медицинские примеры и старый завершающий абзац удалены; заголовки-абзацы bold, не ATX.
  - [23] `vis20-02-test-direction` — ровно один абзац-бокс `**Что показывает вывод.** ` про α/2 в хвостах,
    односторонний α и выбор направления до теста (иначе удвоение фактической ошибки I рода).
  - [25] `OUs12ravYdAN` — 3 блока стратегий (Fixed-Horizon/Sequential/Adaptive) с bold-заголовками и
    по 3 bullet (`Когда применять`, `Методы`, `Пример`) + таблица **4×5** (характеристика + 3 дизайна;
    шапка + 4 строки), в ячейках дизайнов короткие `• `-пункты через `<br>`, без `<ul>/<li>`; строки
    «Кол-во анализов»/«Лучше всего для», числовые примеры и длинные абзацы удалены.
  - [28] `noTrRxbrvB5m` — короткая формализация A/B: вводный абзац про H0/H1, `Далее фиксируют:` и
    **5 нумерованных шагов** с жирными метками, финальный абзац про ДИ и незначимый результат; без `$$`
    (только inline-математика), без старого числового примера и длинного вступления.
  - [30] `vis20-02-metrics-plan` — 5 bullet классификации метрик; убраны «занятие 04 (позже в курсе)» и
    «линеаризация»; остался синоним «дельта-метод».
  - [0]–[18], [20], [22], [24], [26], [27], [29], [31]–[127] (включая code/выводы/PNG), защищённые
    [17]/[31]/[32], [18]/[22] код/PNG, [20]/[24]/[26]/[29] ATX-заголовки, 6 ATX-якорей не менялись.
- **`tests/l0201_registry.json`:** пересчитаны 128 записей; source_sha изменились ровно у [19,21,23,25,28,30];
  metadata/id/type и `notebook_meta_sha256` без изменений; `ported_outputs={}`.
- **`tests/p106_registry.json` (l02):** `changed` = `[2,4,5,6,7,8,9,10,12,13,16,17,18,19,21,22,23,25,28,30,32,35,42,48,58,66,76,84,87,92,98,102,108,112]`;
  sha [19,21,23,25,28,30] новые, `changed=true`, `before_sha256`/id/type как в `06d750a3`; остальные cells
  без изменений; visible_sha `dc632035…` пересчитан; slides_sha `bfdcd26e…` пересчитан (слайды-метаданные
  при сохранении структуры не изменились); 128/45/173, totals 1753/503, l02 128/30, `numcheck_before["02"]`
  без изменений.
- **`tests/test_L02_01a.py`** — точечно по §3.2: жёсткие `boxes == 1` / `boxIds == ['cell-99']` заменены на
  `boxes >= 1` и `'cell-99' in boxIds`; TARGETS/негативы/структура/реестры/protected/якоря/границы сохранены.
- **`tests/test_L02_01b.py`** — точечно по §3.3: `changed == CHANGED` → подмножество; проверка source_sha
  для b-cell → `if i in CHANGED: != old`; `l02['changed'] == expected_changed` → подмножество; цикл sha → сверка
  всех 128 с ноутбуком; боксы → `'cell-99' in boxIds and boxes >= 1`; TARGETS [8,9,10,12,13,16], c6-актив,
  негативы, protected/якоря сохранены.
- **Новый `tests/test_L02_01c.py`:** INV-L02-01C-01…05 (структура/защищённые/якоря; точные тексты/боксы/таблица/
  формализация; реестры и стражи; build/headless 3 бокса и таблица [25]; границы/отчёты).
- `test_AI_core_untouched.py`, `test_P1_04/05/07_lecture.py`, `test_P1_06.py`, `test_ENV01.py` не менялись —
  работают через `l0201_registry`.
- `env/*`, `practice-kit/*`, `figures/l02`, `assets/*`, `tests/test_L01_*`, `l0104_registry.json`,
  Teacher/student/Lectoria, README/ADR не менялись.

## Команды и фактические результаты

Все прогоны — с `TEMP/TMP/TMPDIR` внутри `site_out/L02-01c`; AI-core — с `--basetemp` на коротком subst-пути.

| Команда | rc | Результат |
|---|---:|---|
| `python site/build_site.py` | 0 | 24 занятия, 503 слайда; l02 — 128 ячеек, 30 слайдов |
| `python env/build.py --check` | 0 | «Итог: 24 из 24 ok» |
| `pytest tests/test_L02_01c.py tests/test_L02_01b.py tests/test_L02_01a.py -q -k "not 05"` | 0 | **12 passed**, 3 deselected (14.79 с) |
| `pytest tests/test_L02_01a.py tests/test_L02_01b.py tests/test_L02_01c.py -q` (финально, после отчёта) | 0 | **15 passed** (15.30 с; лог `site_out/L02-01c/pytest_final.log`) |
| `pytest tests/test_P1_04_lecture.py tests/test_P1_05_lecture.py tests/test_P1_07_lecture.py -q` | 0 | **11 passed** (0.46 с) |
| `pytest tests/test_AI_core_untouched.py -q --basetemp=R:\b` | 0 | **17 passed** (4.93 с) |
| `pytest tests/test_P1_06.py -q -m "not slow and not aggregator"` | 1 | **15 passed** + baseline `test_p106_practices_untouched` (p2..p7 blocks.json, не регрессия) |
| `pytest tests/test_ENV01.py -q -k diff_within_whitelist` | 1 | только давний F7 `.github/workflows/publish_versions.yml` (после коммита) |

Headless (в составе `test_l02_01c_04_build_and_headless`): **3 walkthrough-бокса** — `cell-19`, `cell-23`,
`cell-99` (порядок DOM; label «Что показывает вывод», у [19]/[23] label + 1 содержательный `<p>`, у [99] как
было); 21 `details.code-block`, 35 `.katex-display`, 2 overflow (`cell-32` защищённый и `cell-46` — как в базе,
не чинились), 5 таблиц, `.frames-panel`=0, `input[type=range]`=0, 0 kernel-URL, ошибок загрузки нет; новые
фразы [19]/[23]/[25]/[28]/[30] видны, старые длинные/удалённые фразы в соответствующих ячейках отсутствуют;
таблица [25] в DOM — 5 `<tr>`, 4 столбца, все ячейки трёх дизайнов начинаются `• `, `<br>` отрендерен
(сырого `<br>` нет), `<ul>/<li>` внутри таблицы 0; «Направленность альтернативной гипотезы» и остальные
якоря присутствуют.

## Замечания / baseline

- `test_p106_practices_untouched` — baseline-долг P1-09/P1-10.
- ENV58/ENV57c/V3 historical B03 — те же baseline-падения, что в L02-01a/b, не связаны с правками слоя c;
  в целевом контуре этот слой их не запускал (см. отчёты a/b), ENV01 проверен после коммита.
- Синхронизация и merge — только в `L02-01z`; слой не влит в main.
