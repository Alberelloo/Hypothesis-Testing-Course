# Отчёт кодера — ENV-58c: графики л10 «Futility-анализ» — из кода (SVG-пары)

Дата: 2026-12-17. Роль: кодер. Задача: `specs/ENV-58.md`, блок 58c; аудит — `reports/audit-visualizations.md`.
База: HEAD `3648424` (ветка `autonomous-merged`). Коммит — `ENV-58c: графики л10 — SVG` (хеш — в ответе
кодера ведущему: отчёт входит в коммит). Все числа и хеши ниже — вывод кода; скрипт или тест назван рядом.
Локальные скрипты — `reports-local/env58c/` (в git не входят).

## 1. Что было

В markdown-ячейке `6_EN73xFVmBi` (базовый индекс 32, блок «1.4.1. Предварительная фиксация futility-границы»,
развёрнутый `<details>` «Рекурсивный алгоритм расчёта») три растровые вставки — кадры скрипта
`assets/make_figures.py`: `assets/l10_init.png` (инициализация: две стартовые плотности под H0 и под H1),
`assets/l10_trunc.png` (отсечение: правый хвост efficacy / левый futility), `assets/l10_conv.png` (свёртка:
«капли» от кусков области продолжения и их сумма). Дефекты: графики без кода в ноутбуке (числа на них не
воспроизводятся ячейками), белый холст в тёмной теме. Четвёртая вставка — GIF `assets/l10_recursion.gif`
(анимация всей рекурсии) — вне объёма 58c (кадры строит тот же скрипт; `test_V13` хранит скрипт, PNG и байты GIF
как эталон), осталась.

## 2. Как перерисовано

1. **Markdown-ячейка `6_EN73xFVmBi` не делилась и не переименовывалась** (ключи `test_B05::Q29_SOURCES`
   (`"6_EN73xFVmBi", "76,9"`) и структура `<details>` на месте). Три строки вставок заменены подписями-указателями
   с теми же текстами дословно: «*(рис. 1 — в ячейке ниже, после шага 4: инициализация — две стартовые плотности
   положения процесса в момент первого взгляда, под H0 и под H1)*», «*(рис. 2 — там же: отсечение — правый хвост
   для efficacy, левый — для futility)*», «*(рис. 3 — там же: свёртка — каждая выжившая точка порождает
   гауссиану, их сумма даёт плотность на следующем взгляде)*» (`reports-local/env58c/apply.py`; в alt-текстах цифр
   не было — контролируемые токены `test_B05` не изменились). Остальной текст ячейки побайтно как на базе.
2. **Новая code-ячейка `l10-recursion-steps`** (индекс 33 — сразу после `6_EN73xFVmBi`, перед `code-019`;
   тег `hide-input`, `execution_count: null` — как у `b14-plot`; в «Лектории» — свернутый блок «Код графика»,
   выводы видны). Источник — порт рекурсии `assets/make_figures.py` (`run_recursion`, `_convolve`, `_quantile`,
   `mass`): та же сетка `np.arange(-6.0, 6.0 + 0.01, 0.01)`, α(t) = 2 − 2Φ(Φ⁻¹(1 − α/2)/√t), β(t) = β·t³,
   учебный дизайн 5 взглядов t = 0.30, 0.50, 0.70, 0.85, 1.00, α = 0.05, β = 0.20, θ = Φ⁻¹(0.95) + Φ⁻¹(0.80);
   импорт только `matplotlib.pyplot` (plt в лекции не было; `np`, `norm`, `math` импортированы выше). Три фигуры
   воспроизводят сюжеты PNG теми же подписями, цветами (`#1b9e77` efficacy, `#d95f02` futility, `#555555` линии,
   viridis для «капель») и размерами; текст аннотации инициализации — цветом по умолчанию (в оригинале `#444444`
   — в тёмной теме был бы неразличим: `restyle` авторские цвета не меняет). Отличия от PNG: кривые для отрисовки
   прорежены (200 точек на [-2.4, 3.8]; каждая 5-я точка сетки в fig. 3 — расчёты на полной сетке), в заголовке
   fig. 3 масса «1.00» вычисляется, а не набрана. Печать (сохранена в ноутбуке; воспроизводится исполнением —
   `test_inv_58c_4`):
   `учебный дизайн: θ = 2.486, взгляды t = 0.30, 0.50, 0.70, 0.85, 1.00`; по взглядам 1…5: `e_k√t_k` = 1.85, 1.79,
   1.76, 1.76, 1.76; `f_k√t_k` = −0.66, −0.17, 0.45, 0.98, 1.63; `Δα_k` = 0.0003, 0.0052, 0.0136, 0.0144, 0.0165;
   `Δβ_k` = 0.0054, 0.0196, 0.0436, 0.0542, 0.0772; масса до отсечения = 1.000, 0.973, 0.756, 0.434, 0.212.
   Это же — числа абзаца анимации в `6_EN73xFVmBi` (раньше подтверждались только скриптом, вне ноутбука):
   «масса тает: 1,00→0,97→0,76→0,43→0,21», ΣΔβ = 0.2000 = β = 0,20, доли информации — те же (`test_inv_58c_4`).
3. **Числа на рисунках = числа рекурсии.** На SVG напечатаны (текстом `<text>`): fig. 1 — `t_1=0.30`, `θt_1=0.75`;
   fig. 2 — `e_1√t_1=1.85`, `Δα_1=0.0003`, `f_1√t_1=−0.66`, `Δβ_1=0.0054`; fig. 3 — `θt_2=1.24`, «масса упала
   с 1.00 до 0.97 (пример: t_k=0.30, t_{k+1}=0.50, Δ=0.20)». Тест сверяет их с `run_recursion()` скрипта
   (`assets/make_figures.py` импортируется в тесте): сетка та же, `t/eb/fb/d_alpha/d_beta` равны точно, плотности
   `p_eff`, `p_fut` — `atol=1e-12`. Alt-тексты у code-фигур сайта нет (как у всех фигур ENV-09); `tests/test_V2.py`
   считает alt на ревизии V2 (`git show REV:`), не на HEAD — как в ENV-58a.
4. **Слой целостности не нужен:** `CORE_KEYS` в `tests/test_AI_core_untouched.py` — 01–08, П1, П2; л10 в ядро
   не входит, индексных записей ENV-43/46 по л10 нет. `tests/test_AI_core_untouched.py`, ADR 0042 не менялись.

## 3. Фигуры: сборка, пары, манифест (`figures/l10`)

- `python figures/build.py --lesson l10 --force` (Docker `course-tests:latest`, `b42878a2ac65`) — rc 0, **1020 с**
  (`reports-local/env58c/build_l10.log`): «DEBUG captured=3 light_svg=3», «figures: 3 light + 3 dark»,
  «interact: ok 3 (60 кадров)»; ошибок исполнения нет. `python reports-local/env58a/transfer_outputs.py l10
  --only 33 --write` (вывод новой ячейки — из прогона: печать + 3 `display_data` `image/png`; outputs прочих
  31 code-ячейки побайтно прежние — ассерт скрипта; у трёх plotly-ячеек [20, 30, 56] прогон даёт иные PNG-снимки —
  не переносились); манифест переклеен на итоговый ноутбук функциями `build.py`: `notebook_sha256 =
  5beb4112de7f8d0f5b403ce6e2ae52dc2d524f961de34f4b190bc5d9a4830d6f`,
  `cache_key = c7f64c713deb3ddcf008057de2f0c80cbd083124cd6dc987ed96bc96502badbb`.
  `python figures/build.py --lesson l10 --verify` → «verify l10: key c7f64c713deb… OK», rc 0.
- Ноутбук: 1 055 548 → 1 384 111 байт (`git show HEAD:… | wc -c`, `stat`), 70 → 71 ячеек. Рост +328 КБ —
  три PNG-вывода новой ячейки (85, 90, 139 КБ base64); сами `assets/l10_{init,trunc,conv}.png` (≈270 КБ)
  остались в папке: `test_V13` хранит их байты и перечень `assets/` как эталон анимации — удалять вне 58c.
- До задачи в `figures/l10` не было ни одной статической фигуры (манифест: `figures: []`, 3 interact-вызова);
  теперь — ровно одна ячейка с тремя парами (манифест; `test_inv_58c_2`):

| Фигура | Файл | Байт | sha256 |
|---|---|---|---|
| 1 light | `l10-recursion-steps-1-light.svg` | 65 180 | `cf835d8d9ab1ce6db5fee0c6d7d6423865397b3d9ea9f72623f193ea623cebe2` |
| 1 dark | `l10-recursion-steps-1-dark.svg` | 69 422 | `1c31eb4d04fa3a7af3e95c13a31bdfa644cc732b9c13866883d496474a613a29` |
| 2 light | `l10-recursion-steps-2-light.svg` | 54 042 | `521745cf73150ba73ee8c4b28e9b00cb28ca28d24831cbf4373fc39aa377de21` |
| 2 dark | `l10-recursion-steps-2-dark.svg` | 56 922 | `3f6ab5a938a4e4beba2f39084a194e6ab488ceaa94daba545f12305ae0d92ec6` |
| 3 light | `l10-recursion-steps-3-light.svg` | 85 079 | `b25eac3bb19ca5ab91d754b27bf1681be54fe5f50b0cb7fe33c43cb07ca4ffde` |
| 3 dark | `l10-recursion-steps-3-dark.svg` | 89 286 | `8da414a6dc3577324e343df4248bf9c1e94254d5372a2f6ae8ef4300a266dbb6` |

  Сумма шести файлов 419 931 байт; ~30–45 КБ в каждом — разметка текста (маттекст по глифам, `<text>`/`<tspan>`).
  Тексты `<text>` в парах равны (25, 44 и 36 элементов); light — белый холст без тёмного текста, dark — без белого,
  текст `#e8eaed`; цвета `#1b9e77`/`#d95f02` в обеих темах (`test_inv_58c_3`). Воспроизводимость: пробный прогон
  ячейки тем же rc (`reports-local/env58c/dryrun.py`) дал все шесть файлов с теми же байтами, что и сборка.
  Порог `course_mb` (`figures/interact.json`) считает только `figures/*/interact` — SVG-фигуры в него не входят.
- Сайт: `python site/build_site.py` — rc 0 (24 занятия), без WARNING «image not found»; `site_build/env/data/l10.json`
  ссылается на `figures/l10/l10-recursion-steps-{1,2,3}-{light,dark}.svg`, из растров — только
  `assets/l10_recursion.gif` (разложен в `site_build/env/notebooks/l10/assets/` с парой light/dark);
  пары скопированы в `site_build/env/figures/l10/`.

## 4. `tests/test_ENV58.py` (+6 тестов; файл уже в белом списке ENV-01)

`test_inv_178_l10_markdown_has_no_raster_plots` (детектор: в markdown л10 ровно одна растровая вставка — GIF
в `6_EN73xFVmBi`; три PNG убраны; подписи с alt-текстами дословно; абзац с числами и «76,9%» на месте),
`test_inv_178_l10_detector_returned_picture_is_red` (возвращение `![](assets/l10_init.png)`, `<img src>`,
base64, другой GIF-файл, перенос GIF в другую markdown-ячейку, удаление GIF — красные, по сообщению),
`test_inv_58c_1_new_cell_placement_source_and_outputs` (ячейка после `6_EN73xFVmBi`, перед `code-019`, hide-input,
`execution_count` null, источник — рекурсия с той же сеткой, три `plt.show()`, без base64/imread/png, в выводах
3 `display_data` и печать), `test_inv_58c_2_manifest_matches_notebook_and_files` (ключ = sha256 ноутбука,
`cache_key` записан, ровно ячейка `l10-recursion-steps` с тремя парами, sha256 файлов, нет PNG, 3 interact-вызова
по 20 кадров), `test_inv_58c_3_new_pairs_are_themed_text` (темы, `<text>`, равенство текстов в паре, цвета данных),
`test_inv_58c_4_numbers_match_make_figures_and_animation_paragraph` (исполнение источника: печать = сохранённой,
3 фигуры; `grid`/`looks` равны `run_recursion()` скрипта; числа на SVG — из `looks`; t, массы по взглядам и ΣΔβ = β
из абзаца анимации — из вывода ячейки).

## 5. pytest

| Прогон | Команда | Результат |
|---|---|---|
| Docker `course-tests:latest`, рабочее дерево с чужими правками (ENV-56b: `practice-kit/kit/export.py`; ENV-58b: л16, `env/build.py`, `site/build_site.py`, `figures/l16/**`, `tests/test_ENV34e*.py`, `tests/test_ENV58b.py`) — до коммита | `docker run --rm --network none -v <репозиторий>:/work -w /work course-tests:latest python -m pytest tests/test_ENV58.py tests/test_AI_core_untouched.py tests/test_ENV01.py tests/test_V2.py tests/test_B05.py tests/test_V13.py tests/test_ENV13.py tests/test_ENV46.py tests/test_ENV48.py -q -m "not slow" -p no:cacheprovider` | **162 passed, 7 failed in 799.19s** (`reports-local/env58c/pytest_docker_tree.log`): `test_inv_58c_1` — дефект теста (ожидал 4 строки печати «взгляд k», их 5 — по числу взглядов; исправлен до коммита), остальные 6 — не о л10: `test_inv_1_core_bytes_equal_base`, `test_inv_5_hours_canon_blob`, `test_env37d_pinned_layer_guards`, `test_neg_env37d_pinned_detectors`, `test_env37d_p3_layer_guards` — только «П1: … README.md — не совпадает с зарегистрированным ENV-37d» / «tests/hours_canon.py изменён относительно базы» (те же, что в ENV-58a), `test_ENV01E_build_site_functions_unchanged` — чужая незакоммиченная правка `env/build.py`/`site/build_site.py` (ENV-58b) в дереве |
| Docker, то же дерево, после исправления теста | `… python -m pytest tests/test_ENV58.py -q -m "not slow" -p no:cacheprovider` | **12 passed in 9.37s** (6 тестов 58a + 6 тестов 58c) |
| Docker, изолированный клон HEAD `3648424` + файлы задачи (временный коммит `ca3bceb5`, `reports-local/env58c/make_clone.py`), набор ведущего + затронутые | та же команда, репозиторий = клон | **163 passed, 6 failed in 888.90s** (`reports-local/env58c/pytest_docker_clone.log`): единственная по задаче — `test_ENV01E_diff_within_whitelist` («файл вне белого списка: reports/coder-ENV-58c.md»); остальные 5 — `test_inv_1_core_bytes_equal_base`, `test_inv_5_hours_canon_blob`, `test_env37d_pinned_layer_guards`, `test_neg_env37d_pinned_detectors`, `test_env37d_p3_layer_guards` — те же «П1: … README.md — не совпадает с зарегистрированным ENV-37d» / «tests/hours_canon.py изменён относительно базы»: красные и на чистом HEAD без файлов задачи (коммит л10 их не касается — в сообщениях только П1 и `hours_canon.py`), не относятся к 58c. `tests/test_ENV58.py`, `tests/test_ENV01.py` (кроме E), `tests/test_V2.py`, `tests/test_B05.py`, `tests/test_V13.py`, `tests/test_ENV13.py`, `tests/test_ENV46.py`, `tests/test_ENV48.py` — зелёные; `test_ENV01E_build_site_functions_unchanged` в клоне зелёная |

Ожидаемая красная до правки белого списка: `tests/test_ENV01.py::test_ENV01E_diff_within_whitelist` — в
`ALLOWED_RX` нет строки `^reports/coder-ENV-58c\.md$` (остальные пути задачи — `^figures/`, `^tests/test_ENV58\.py$`,
ноутбук занятия — в списке; подтверждено прогоном в клоне с временным коммитом); `tests/test_ENV01.py` не трогал
(по указанию) — строку добавляет ведущий.
`tests/test_Q12.py`, `tests/test_Q03.py` (инварианты на ревизиях V2/Q03 через `git show REV:`) правку HEAD
не затрагивают — не запускались.

## 6. Границы

Коммит содержит ровно: ноутбук л10 (правка `6_EN73xFVmBi` + новая code-ячейка `l10-recursion-steps`),
`figures/l10/` (манифест, `run-outputs.json`, 6 новых SVG), `tests/test_ENV58.py`, этот отчёт — по явным путям
через временный индекс (`reports-local/env58c/commit.py`: общим индексом не пользовался). `assets/make_figures.py`,
PNG и GIF в `assets/`, `tests/test_AI_core_untouched.py`, ADR, README, `env/**`, `practice-kit/**` не менялись;
чужие правки рабочего дерева не индексировались. `tests/README.md` не трогал (строка «История правок: ENV-58a»
у `test_ENV58.py` уже есть — дополнить «ENV-58c» ведущему, если нужно).
