# L02-01g — отчёт кодера

**Спека:** `specs/L02-01g.md` v1.1 · **Стандарт:** `specs/STYLE-01.md` v1.0 · **Родитель:** `specs/L02-01.md`.
**Ветка:** `l02-01`, worktree `.course-tools/work/l02-01`; база слоя `7f2f034f` (принятый L02-01f).
Только HTC; синхронизация Teacher/student/Lectoria и merge в main не выполнялись (только `L02-01z`).

## Что сделано

- **Ноутбук 02 — 128 ячеек, source изменён ровно у 4 markdown-ячеек** по точным текстам §2:
  - [94] `b14-func-md` — сокращённая документация `compare_groups`/`EffectResult`: сигнатура, поля
    (`estimate`, `ci_low`, `ci_high`, `p_value`, `se`, `n_control`, `n_treatment`, `details`), 3 метода
    (`welch`, `z`, `bootstrap`), предупреждения о единице рандомизации/SRM, `ValueError`; убраны «занятие 01»,
    «занятие 05, позже в курсе», «раздел … ниже»; заголовок `### Функция: сравнение двух групп по своему логу` сохранён.
  - [99] `b14-demo-md` — изменяемый verdict-бокс: первый абзац-бокс с оценкой **217.08**, истинной разницей
    **92.70** внутри всех трёх интервалов и оговоркой «один прогон — иллюстрация»; 4 bullet (Данные; Уэлч и z;
    Бутстреп; Сверка) и последний абзац про `plot_effects` — plain вне бокса; числа 2000, 72.17/362.00,
    72.21/361.96, 0.0033, 68.74/357.11, 0.0045, `NaN`, `seed`, `n_resamples`, строка `B14 сверка с лекцией: OK` сохранены.
  - [101] `4qCsn_nmdoaq` — без ATX (заголовок только в [100]): зачем проверять критерий; A/A (FPR/ошибка I рода),
    A/B (мощность/ошибка II рода/MDE); условия исторических данных и data-drift, два выхода при сомнениях.
  - [103] `ez5ppyVNwQRD` — новый verdict-бокс: равномерность p-value при верной $H_0$ и точка $(\alpha,1-\beta)$
    при $H_1$; plain-вывод и **одна display-формула** с `\mid`; все абзацы после первого — вне бокса.
  - [95] `b14-func`, [96] `b14-demo`, [97] `b14-check`, [98] `b14-plot` (metadata `hide-input`/`jupyter.source_hidden`),
    [102] `ccHNAKI-eeR2`, [100] ATX, [42]/[48] интерактивы, [17]/[31]/[32], [18]/[22], [0]–[93], [104]–[127],
    6 ATX-якорей, активы не менялись.
- **`tests/l0201_registry.json`:** пересчитаны 128 записей; source_sha изменились ровно у [94,99,101,103];
  metadata/id/type и notebook_meta те же; `ported_outputs={}`.
- **`tests/p106_registry.json` (l02):** `changed` = `[2,4,5,6,7,8,9,10,12,13,16,17,18,19,21,22,23,25,28,30,32,35,37,38,40,42,44,46,47,48,49,51,54,55,56,57,58,59,62,63,64,65,66,67,73,74,75,76,77,81,82,83,84,85,87,88,91,92,93,94,98,99,101,102,103,108,112]`;
  sha [94,99,101,103] новые, `changed=true`, `before_sha256`/id/type как в `06d750a3`; counts 128/45/173,
  totals 1753/503, l02 128/30 прежние; visible_sha `1b2175f1…` пересчитан; slides_sha `bfdcd26e…` пересчитан.
- **`numcheck_before["02"]`:** фактический пересчёт совпал с d/e/f-состоянием — **16 ключей**, без изменений;
  5 устаревших ключей отсутствуют.
- **`tests/test_L02_01f.py`** адаптирован точечно по §3.4: `changed == CHANGED` → подмножество; source_sha для
  f-cell → `if i in CHANGED: != old`; `l02['changed'] == expected_changed` → подмножество; цикл sha всех 128
  с ноутбуком; headless wait boxes `>= 12`, список 12 боксов → подмножество + `len(boxes) >= 12`; overflow
  `{cell-32}`, numcheck/TARGETS/негативы/protected/якоря сохранены.
- **`tests/test_L02_01a/e` (и b/c/d)** не менялись: после f они уже кумулятивные и зелёные с g.
- **Новый `tests/test_L02_01g.py`:** INV-L02-01G-01…05.
- `test_AI_core_untouched.py`, `test_P1_04/05/07_lecture.py`, `test_P1_06.py`, `test_ENV01.py` не менялись.
- `env/*`, `practice-kit/*`, `figures/l02`, `assets/*`, `tests/test_L01_*`, `l0104_registry.json`,
  Teacher/student/Lectoria, README/ADR не менялись.

## Команды и фактические результаты

Все прогоны — с `TEMP/TMP/TMPDIR` внутри `site_out/L02-01g`; AI-core — с `--basetemp` на коротком subst-пути.

| Команда | rc | Результат |
|---|---:|---|
| `python site/build_site.py` | 0 | 24 занятия, 503 слайда; l02 — 128 ячеек, 30 слайдов |
| `python env/build.py --check` | 0 | «Итог: 24 из 24 ok» |
| `pytest tests/test_L02_01g.py tests/test_L02_01f.py tests/test_L02_01e.py tests/test_L02_01d.py tests/test_L02_01c.py tests/test_L02_01b.py tests/test_L02_01a.py -q -k "not 05"` | 0 | **29 passed**, 7 deselected (24.77 с) |
| `pytest tests/test_L02_01a.py … tests/test_L02_01g.py -q` (финально, после отчёта) | 0 | **36 passed** (28.73 с; лог `site_out/L02-01g/pytest_final.log`) |
| `pytest tests/test_P1_04_lecture.py tests/test_P1_05_lecture.py tests/test_P1_07_lecture.py -q` | 0 | **11 passed** (0.46 с) |
| `pytest tests/test_AI_core_untouched.py -q --basetemp=R:\b` | 0 | **17 passed** (4.81 с) |
| `pytest tests/test_P1_06.py -q -m "not slow and not aggregator"` | 1 | **15 passed** + baseline `test_p106_practices_untouched` (p2..p7 blocks.json, не регрессия) |
| `pytest tests/test_ENV01.py -q -k diff_within_whitelist` | 1 | только давний F7 `.github/workflows/publish_versions.yml` (после коммита) |

Headless (в составе `test_l02_01g_04_build_and_headless`): **13 walkthrough-боксов** в порядке `cell-19`,
`cell-23`, `cell-40`, `cell-44`, `cell-49`, `cell-59`, `cell-67`, `cell-77`, `cell-85`, `cell-88`, `cell-93`,
`cell-99`, `cell-103`; label «Что показывает вывод», у каждого label + 1 содержательный `<p>` (у 99/103 тоже);
21 `details.code-block`, 35 `.katex-display`, **overflow ровно `cell-32`**, 5 таблиц, 2 `.cell-interactive`
([42],[48]), frames/ranges=0, 0 kernel-URL, ошибок загрузки нет; в DOM `#cell-98` есть `<details class="code-block">`
с summary, после раскрытия виден `def plot_effects`; новые фразы [94]/[99]/[101]/[103] видны, старые длинные
и внутренние отсылки в [94] отсутствуют; «Проверка корректности критерия» присутствует как заголовок [100],
в [101] её нет.

## Замечания / baseline

- `test_p106_practices_untouched` — baseline-долг P1-09/P1-10.
- ENV58/ENV57c/V3 historical B03 — те же baseline-падения, что в a–f, не связаны с правками g; в целевом
  контуре g не запускались, ENV01 проверен после коммита.
- Синхронизация и merge — только в `L02-01z`; слой не влит в main.
