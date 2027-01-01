# L02-01f — отчёт кодера

**Спека:** `specs/L02-01f.md` v1.1 · **Стандарт:** `specs/STYLE-01.md` v1.0 · **Родитель:** `specs/L02-01.md`.
**Ветка:** `l02-01`, worktree `.course-tools/work/l02-01`; база слоя `fe6d4a1d` (принятый L02-01e).
Только HTC; синхронизация Teacher/student/Lectoria и merge в main не выполнялись (только `L02-01z`).

## Что сделано

- **Ноутбук 02 — 128 ячеек, source изменён ровно у 11 markdown-ячеек** [73], [74], [75], [77], [81], [82],
  [83], [85], [88], [91], [93] по точным текстам §2:
  - [73] `77q5NTfHezr2` — `**Предпосылки $\chi^2$-теста:**`, 3 условия (независимость, достаточный объём/E_i≥5, категории);
  - [74] `FvaAS43xez2e` — `**Формулировки $\chi^2$-критериев:**`, **2 display-формулы** (goodness-of-fit, independence), H0/H1/df сохранены;
  - [75] `o9S61L8YUv5X` — `**Критерий принятия решения:**`, 3 пункта p-value, без дублей;
  - [77] `v3-02-chi2` — verdict-бокс про χ² (A/B → 1, A/A-диагональ/ошибка I рода) + обычный абзац про панели и пунктир-ориентир;
  - [81] `o4XW0S6Kf58G` — `**Предпосылки $U$-теста:**`, 3 условия (независимость, медианы при сдвиге/одинаковой форме, порядковый уровень);
  - [82] `9ts1c0vxgEpu` — `**Формулировка $U$-теста:**`, **1 display-формула U**, H0/H1/U-статистика/смысл сохранены;
  - [83] `oCHWuHYIUzqg` — `**Критерий принятия решения:**`, критические значения/нормальное приближение/p-value;
  - [85] `v3-02-mw` — verdict-бокс U-теста: A/A-диагональ, α, два условия мощности (нормальные: сдвиг 2, σ=15, 1 000; экспоненциальные: 10→10.5, 9 000), KDE-хвост;
  - [88] `c77` — verdict-бокс U-vs-средние: форма распределения vs средние, нельзя отчитываться о росте среднего чека;
  - [91] `HXdp-KImUzvw` — `**Пайплайн бутстрепа:**`, 3 нумерованных шага с жирными подписями и 3 вложенными пунктами у шага 3, ссылка на лекцию 01, смысл сдвига к H0/нельзя объединять группы;
  - [93] `v3-02-bootstrap` — verdict-бокс: R=500/300, α≠0.05, MCSE 0.0097/0.0126, полоса 0.05±2·MCSE, KDE.
  - [69]/[70]/[71]/[72]/[76]/[78]/[79]/[80]/[84]/[86]/[87]/[89]/[90]/[92], code/выводы/PNG, [17]/[31]/[32], [18]/[22], 6 ATX-якорей и активы не менялись.
- **`tests/l0201_registry.json`:** пересчитаны 128 записей; source_sha изменились ровно у 11 f-ячеек; metadata/id/type и notebook_meta те же; `ported_outputs={}`.
- **`tests/p106_registry.json` (l02):** `changed` = `[2,4,5,6,7,8,9,10,12,13,16,17,18,19,21,22,23,25,28,30,32,35,37,38,40,42,44,46,47,48,49,51,54,55,56,57,58,59,62,63,64,65,66,67,73,74,75,76,77,81,82,83,84,85,87,88,91,92,93,98,102,108,112]`;
  sha f-ячеек новые, `changed=true`, `before_sha256`/id/type как в `06d750a3`; counts 128/45/173, totals 1753/503,
  l02 128/30 прежние; visible_sha `c9b37fb7…` пересчитан; slides_sha `bfdcd26e…` пересчитан (структура слайдов не менялась).
- **`numcheck_before["02"]`:** фактический пересчёт совпал с d/e-состоянием — **16 ключей**, без изменений; 5 устаревших ключей отсутствуют.
- **`tests/test_L02_01e.py`** адаптирован точечно по §3.4: `changed == CHANGED` → подмножество; source_sha
  для e-cell → `if i in CHANGED: != old`; `l02['changed'] == expected_changed` → подмножество; цикл sha всех
  128 с ноутбуком; headless wait boxes `>= 8`, список 8 боксов → подмножество + `len(boxes) >= 8`; overflow
  `{cell-32}`, numcheck/TARGETS/негативы/protected/якоря сохранены.
- **`tests/test_L02_01a/b/c/d`** не менялись: после e они уже кумулятивные и зелёные с f.
- **Новый `tests/test_L02_01f.py`:** INV-L02-01F-01…05.
- `test_AI_core_untouched.py`, `test_P1_04/05/07_lecture.py`, `test_P1_06.py`, `test_ENV01.py` не менялись.
- `env/*`, `practice-kit/*`, `figures/l02`, `assets/*`, `tests/test_L01_*`, `l0104_registry.json`,
  Teacher/student/Lectoria, README/ADR не менялись.

## Команды и фактические результаты

Все прогоны — с `TEMP/TMP/TMPDIR` внутри `site_out/L02-01f`; AI-core — с `--basetemp` на коротком subst-пути.

| Команда | rc | Результат |
|---|---:|---|
| `python site/build_site.py` | 0 | 24 занятия, 503 слайда; l02 — 128 ячеек, 30 слайдов |
| `python env/build.py --check` | 0 | «Итог: 24 из 24 ok» |
| `pytest tests/test_L02_01f.py tests/test_L02_01e.py tests/test_L02_01d.py tests/test_L02_01c.py tests/test_L02_01b.py tests/test_L02_01a.py -q -k "not 05"` | 0 | **25 passed**, 6 deselected (21.63 с) |
| `pytest tests/test_L02_01a.py tests/test_L02_01b.py tests/test_L02_01c.py tests/test_L02_01d.py tests/test_L02_01e.py tests/test_L02_01f.py -q` (финально, после отчёта) | 0 | **31 passed** (22.48 с; лог `site_out/L02-01f/pytest_final.log`) |
| `pytest tests/test_P1_04_lecture.py tests/test_P1_05_lecture.py tests/test_P1_07_lecture.py -q` | 0 | **11 passed** (0.45 с) |
| `pytest tests/test_AI_core_untouched.py -q --basetemp=R:\b` | 0 | **17 passed** (4.95 с) |
| `pytest tests/test_P1_06.py -q -m "not slow and not aggregator"` | 1 | **15 passed** + baseline `test_p106_practices_untouched` (p2..p7 blocks.json, не регрессия) |
| `pytest tests/test_ENV01.py -q -k diff_within_whitelist` | 1 | только давний F7 `.github/workflows/publish_versions.yml` (после коммита) |

Headless (в составе `test_l02_01f_04_build_and_headless`): **12 walkthrough-боксов** в порядке `cell-19`,
`cell-23`, `cell-40`, `cell-44`, `cell-49`, `cell-59`, `cell-67`, `cell-77`, `cell-85`, `cell-88`, `cell-93`,
`cell-99`; label «Что показывает вывод»; у 77/85/88/93 label + 1 `<p>`, у 99 как было; 21 `details.code-block`,
35 `.katex-display`, **overflow ровно `cell-32`**, 5 таблиц, 2 `.cell-interactive`, frames/ranges=0, 0 kernel-URL,
ошибок загрузки нет; новые фразы видны, старые длинные/удалённые в соответствующих f-ячейках отсутствуют;
якорь `$\chi^2$-тест` и остальные на месте.

## Замечания / baseline

- `test_p106_practices_untouched` — baseline-долг P1-09/P1-10.
- ENV58/ENV57c/V3 historical B03 — те же baseline-падения, что в a–e, не связаны с правками f; в целевом
  контуре f не запускались, ENV01 проверен после коммита.
- [77] по §2.4 — бокс-абзац + обычный абзац вне бокса (2 абзаца в source, в боксе 1 `<p>`); [85]/[88]/[93] — один абзац.
- Синхронизация и merge — только в `L02-01z`; слой не влит в main.
