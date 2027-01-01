# L02-01e — отчёт кодера

**Спека:** `specs/L02-01e.md` v1.1 · **Стандарт:** `specs/STYLE-01.md` v1.0 · **Родитель:** `specs/L02-01.md`.
**Ветка:** `l02-01`, worktree `.course-tools/work/l02-01`; база слоя `5c9ef505` (принятый L02-01d).
Только HTC; синхронизация Teacher/student/Lectoria и merge в main не выполнялись (только `L02-01z`).

## Что сделано

- **Ноутбук 02 — 128 ячеек, source изменён ровно у 11 markdown-ячеек** [51], [54], [55], [56], [57], [59], [62],
  [63], [64], [65], [67] по точным текстам §2:
  - [51] `ZM2mdk8vdkwn` — 6 bullet про статистическую значимость/p-value/параметрические критерии/ДИ/онлайн-практику;
  - [54] `pirTWcjvYxbI` — что проверяет z-тест, 4 направления, без порога «30» и длинного вступления;
  - [55] `8Q3UXQ3dYxbI` — `**Предпосылки $z$-теста:**`, 3 предпосылки, внешняя ссылка на ЦПТ, без чисел-порогов;
  - [56] `zwKFHQQhYxbI` — `**Формулировка $z$-критерия:**`, **1 display-формула Z**, гипотезы и расшифровка обозначений;
  - [57] `eVpXBJeJUTah` — `**Критерий принятия решения:**`, 2 метода (p-value/ДИ), **1 display-формула ДИ z**;
  - [59] `v3-02-ztest` — verdict-бокс `**Что показывает вывод.** ` про FPR (A/A, ≈0.05), мощность (A/B),
    ±2·MCSE ≈ ±0.014 при 1 000 повторах + второй обычный абзац про панели/цвета;
  - [62] `ufMjpO1KZzcX` — что проверяет t-тест, 3 направления, без «(n<30)» и длинных повторов;
  - [63] `h9HGaM6VZ9IX` — `**Предпосылки $t$-теста:**`, 3 предпосылки (нормальность/независимость/гомогенность),
    Welch, без «50 на 50» и внешней ссылки ЦПТ;
  - [64] `owmHK_duKiwG` — `**Формулировка $t$-критерия:**`, **5 display-формул** (одновыборочный t, Стьюдент,
    Welch t, df Саттертуэйта, paired t), все формулы/обозначения/смысл сохранены;
  - [65] `64r9LoXmaoBf` — `**Критерий принятия решения:**`, 2 метода, **1 display-формула ДИ Welch**;
  - [67] `v3-02-ttests` — verdict-бокс `**Что показывает вывод.** ` (A/A-диагональ, разные условия 10 000
    наблюдений vs 3 000 пар, левый график — разница внутри пары).
  - [50]/[52]/[53] (якорь `$z$-тест`), [58]/[66] (код + outputs/PNG), [60]/[61]/[68], [0]–[49], [69]–[127],
    защищённые [17]/[31]/[32], [18]/[22], 6 ATX-якорей, активы не менялись.
- **`tests/l0201_registry.json`:** пересчитаны 128 записей; source_sha изменились ровно у 11 e-ячеек;
  metadata/id/type и notebook_meta те же; `ported_outputs={}`.
- **`tests/p106_registry.json` (l02):** `changed` = `[2,4,5,6,7,8,9,10,12,13,16,17,18,19,21,22,23,25,28,30,32,35,37,38,40,42,44,46,47,48,49,51,54,55,56,57,58,59,62,63,64,65,66,67,76,84,87,92,98,102,108,112]`;
  sha e-ячеек новые, `changed=true`, `before_sha256`/id/type как в `06d750a3`; counts 128/45/173, totals 1753/503,
  l02 128/30 прежние; visible_sha `39e86e80…` пересчитан; slides_sha `bfdcd26e…` пересчитан (метаданные слайдов
  при сохранении структуры не изменились).
- **`numcheck_before["02"]`:** фактический пересчёт совпал с d-состоянием — **16 ключей**, без изменений;
  удалённые в d 5 устаревших ключей отсутствуют.
- **`tests/test_L02_01d.py`** адаптирован точечно по §3.4: `changed == CHANGED` → подмножество; source_sha
  для d-cell → `if i in CHANGED: != old`; `l02['changed'] == expected_changed` → подмножество; цикл sha всех
  128 с ноутбуком; headless wait boxes `>= 6`, список 6 боксов → подмножество + `boxes >= 6`; overflow
  остаётся `{cell-32}`; numcheck/TARGETS/негативы/protected/якоря сохранены.
- **`tests/test_L02_01a/b/c`** не менялись: после d они уже кумулятивные (box subset/contains, overflow
  `{cell-32}`, numcheck 16 ключей) и зелёные с e.
- **Новый `tests/test_L02_01e.py`:** INV-L02-01E-01…05.
- `test_AI_core_untouched.py`, `test_P1_04/05/07_lecture.py`, `test_P1_06.py`, `test_ENV01.py` не менялись.
- `env/*`, `practice-kit/*`, `figures/l02`, `assets/*`, `tests/test_L01_*`, `l0104_registry.json`,
  Teacher/student/Lectoria, README/ADR не менялись.

## Команды и фактические результаты

Все прогоны — с `TEMP/TMP/TMPDIR` внутри `site_out/L02-01e`; AI-core — с `--basetemp` на коротком subst-пути.

| Команда | rc | Результат |
|---|---:|---|
| `python site/build_site.py` | 0 | 24 занятия, 503 слайда; l02 — 128 ячеек, 30 слайдов |
| `python env/build.py --check` | 0 | «Итог: 24 из 24 ok» |
| `pytest tests/test_L02_01e.py tests/test_L02_01d.py tests/test_L02_01c.py tests/test_L02_01b.py tests/test_L02_01a.py -q -k "not 05"` | 0 | **21 passed**, 5 deselected (19.14 с) |
| `pytest tests/test_L02_01a.py tests/test_L02_01b.py tests/test_L02_01c.py tests/test_L02_01d.py tests/test_L02_01e.py -q` (финально, после отчёта) | 0 | **26 passed** (19.61 с; лог `site_out/L02-01e/pytest_final.log`) |
| `pytest tests/test_P1_04_lecture.py tests/test_P1_05_lecture.py tests/test_P1_07_lecture.py -q` | 0 | **11 passed** (0.44 с) |
| `pytest tests/test_AI_core_untouched.py -q --basetemp=R:\b` | 0 | **17 passed** (4.76 с) |
| `pytest tests/test_P1_06.py -q -m "not slow and not aggregator"` | 1 | **15 passed** + baseline `test_p106_practices_untouched` (p2..p7 blocks.json, не регрессия) |
| `pytest tests/test_ENV01.py -q -k diff_within_whitelist` | 1 | только давний F7 `.github/workflows/publish_versions.yml` (после коммита) |

Headless (в составе `test_l02_01e_04_build_and_headless`): **8 walkthrough-боксов** в порядке `cell-19`,
`cell-23`, `cell-40`, `cell-44`, `cell-49`, `cell-59`, `cell-67`, `cell-99`; label «Что показывает вывод»;
у 59/67 и остальных новых label + 1 `<p>`, у 99 как было; 21 `details.code-block`, 35 `.katex-display`,
**overflow ровно `cell-32`**, 5 таблиц, 2 `.cell-interactive` ([42],[48]), frames/ranges=0, 0 kernel-URL,
ошибок загрузки нет; новые фразы видны, старые длинные/пороговые/медицинские в [51]/[54]/[62]/[63]
отсутствуют; `$z$-тест` и остальные якоря на месте.

## Замечания / baseline

- `test_p106_practices_untouched` — baseline-долг P1-09/P1-10.
- ENV58/ENV57c/V3 historical B03 — те же baseline-падения, что в a/b/c/d, не связаны с правками e;
  в целевом контуре e не запускались, ENV01 проверен после коммита.
- Синхронизация и merge — только в `L02-01z`; слой не влит в main.
