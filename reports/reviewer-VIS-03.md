# Ревью VIS-03

**Задача:** VIS-03 (библиотека архетипов `course_viz` + демо-ноутбук `figures/viz/demo.ipynb` + 16 SVG; VIS-8…VIS-11,
VIS-55…VIS-59) · **Ветка:** `autonomous-merged` · **HEAD ревью:** `31b49cc` (рабочее дерево чистое) ·
**База границ:** `9554937` (закрывающий VIS-06) · **Старт диффа:** `4870fb7` (коммит спеки) · **Коммит кодера:**
`c118ee1` · **Коммит тестера:** `31b49cc` (+127/−20 строки `tests/test_VIS03.py`) · **Роль:** ревьюер
(`reviewer-vis03`) · **Дата:** 2026-12-18. **Навыки:** `stats-review`, `course-pipeline`.
Прогон — только в контуре Docker `course-tests:latest` (Python 3.12); `site/build_site.py` не запускался (запрет
задания), фигуры не перевыгонялись, `--basetemp` не задавался, из файлов репозитория правил только этот отчёт.

## Вердикт

**PASS.** Реализация `c118ee1` (+ усиление тестера `31b49cc`, +127/−20 без ослабления) соответствует спеке
`specs/VIS-03.md` Т.1–Т.5 без пунктов сверх спеки. Каждый инвариант VIS-8…VIS-11, VIS-55…VIS-59 подтверждён тестом
с детектором (мутант → красный), а не «зелёным» без проверки. Мой независимый пересчёт (stdlib, без опоры на
`tests/test_VIS03.py`) воспроизвёл: 16 `demo-*.svg` суммарно **327 640 Б**, **10** уникальных hex — все из
`design/tokens.json` ∪ ахроматика, `foreign_colors_in_text == []` при `allowed_extra_colors == []`; `font-family` —
только Inter, `max font-size × 900 / viewBox_width` = **13,0092…14,333** (обе темы одинаково); демо-ноутбук
**377 219 Б**, 20 ячеек (10 code), `execution_count` 1…10, `%matplotlib inline`, 8 `image/png` (сигнатура PNG),
0 ошибок; 8 архетипов × `save` → 16 файлов, геометрия 8 пар равна (нормализованные `d` + viewBox + текст);
`course_viz/*.py` — корни импортов `{json, pathlib, re, numpy, matplotlib}` ⊆ разрешённых, без
`scipy`/`statsmodels`/`pandas`/`numpy.random`; 24/24 манифеста свежие (`tool_sha256 = _env_hashes(занятие)[2] =
25a05e1e…1cfa`, `notebook_sha256` = sha256 ноутбуков); дифф задачи `4870fb7..c118ee1` = 26 путей ⊆ разрешённых,
`TOOL_FILES`/`figures/<slug>/`/ноутбуки/манифесты = 0; `nb_allowed` расширен точечно без ослабления корпуса.
Мой Docker-регресс команды задания: **140 passed, 4 skipped, 2 deselected in 684.39s** (0 fail; skip — только
1×`test_VIS03.py:204` docker CLI в образе + 3×`test_VIS06.py:181` docker-id).

## Критерии приёмки (1–9)

| № | Статус | Чем подтверждено |
|---|---|---|
| 1. VIS-8: импорт в host и Docker; корни ⊆ stdlib+numpy+matplotlib+seaborn | выполнен | `test_inv_vis8_import_in_process_and_docker` + `test_inv_vis8_import_roots_within_allowed` + детектор. Независимо: `import course_viz` в Docker на хосте → `VIS8-OK 0.1.0`, `len(__all__)=19`; AST 4 файлов → корни `{json, pathlib, re, numpy, matplotlib}`; `figures.*` не импортируются (корень `figures` вне `ALLOWED_ROOTS`). |
| 2. VIS-9: 16 SVG, `foreign_colors_in_text == []` при `allowed_extra_colors == []` | выполнен | `test_inv_vis9_demo_svgs_foreign_colors_empty` (канонический `foreign_colors_in_text`/`token_colors`/`load_config` из `test_VIZ_figures.py`, не переписан) + детектор. Независимо: 16 файлов / 327 640 Б / 10 уникальных hex (`#4c72b0,#c44e52,#55a868,#7f7f7f,#262626,#5c6470,#cccccc,#9aa3af,#e8eaed,#ffffff`) — все в токенах ∪ ахроматика, чужих 0, `rgba()` нет. |
| 3. VIS-10: 8×2 = 16 файлов; геометрия равна, данные совпадают, роли различаются | выполнен | `test_inv_vis10_each_archetype_saves_light_dark_pair` + детектор (подмена текста/пути/координаты/цвета данных/роли). Независимо: все 8 пар `_svg_geometry` равны; данные ⊆ `{h0,h1,target}`; `#262626` только в light, `#e8eaed` только в dark. Нормализация `_norm_path_d` корректна (см. ниже). |
| 4. VIS-11: AST — нет scipy/statsmodels/pandas/numpy.random; детектор | выполнен | `test_inv_vis11_package_ast_does_not_compute` + детектор 8 мутантов. Независимо прочитал `core.py`/`archetypes.py`: только `np.asarray/arange/linspace/interp/argmin/abs/where/any/vstack/histogram/mean/allclose` — рисование/геометрия; `np.random`, scipy, pandas, statsmodels отсутствуют. |
| 5. VIS-55/56/57: 24/24/23, `figures/viz/` без манифеста, `tool_sha256` неизменен | выполнен | `test_inv_vis55_*` (3) + `test_inv_vis56_*` (2) + `test_inv_vis57_*` (2). Независимо: 24 манифеста, `tool_sha256` = `25a05e1e…1cfa`, 24 ноутбука, `reports/viz-figures.json` = 23 слага (без `p5`/`viz`); `figures/viz/` = только `build_demo.py`, `build_preview.py`, `preview.html`, `demo.ipynb`, 16 SVG (без `manifest.json`/`interact/`/`demo.html`). |
| 6. VIS-58: обе темы — Inter и кегль ≥ 13 px | выполнен | `test_inv_vis58_demo_svgs_inter_and_min_font_size` (правило `vis6_problems` для light **и** dark) + детектор. Независимо: `font-family='Inter'` во всех 16, ratio 13,0092…14,333 (light == dark). |
| 7. VIS-59: дифф `START..<закрывающий>` ⊆ разрешённых, «Не входит» нет | выполнен | 5 тестов (границы + 4 синтетических детектора). `BASE=9554937`, `START=4870fb7`, `INHERITED_PATHS` = 4 пути (`9554937..4870fb7`), задача = 26 путей ⊆ `ALLOWED_RX`, полный дифф = inherited ∪ task; закрывающий коммит заморожен на `c118ee1` (не HEAD `31b49cc`). Сверил сам. |
| 8. Быстрый набор зелёный; сборка/токены rc 0; отчёт VIS-05 байт-равен | выполнен | Мой Docker-регресс команды задания — 140 passed / 4 skipped / 2 deselected (0 fail). `reports/viz-figures.json` в диффе задачи — 0 (не пересобирался). |
| 9. Один коммит `VIS-03: …`; PROGRESS/бэклог — форман | выполнен | `c118ee1` (кодер) и `31b49cc` (тестер) — оба с префиксом `VIS-03:`; `IMPROVEMENT-BACKLOG.md`/`docs/PROGRESS.md` в диффе задачи — 0 (только унаследованные из коммита спеки). |

## Инварианты

| Инвариант | Подтверждён тестером | Качество теста (читал `tests/test_VIS03.py`, 1050 строк) |
|---|---|---|
| VIS-8 | да — 3 fast | `import_roots` (стр. 183–193) AST `Import`/`ImportFrom` уровня 0; список модулей ровно `{__init__,_tokens,archetypes,core}`; Docker-подтест `pytest.skip` без docker CLI (осознанный гейт, как `test_ENV28`); детектор чужих корней (`scipy`/`pandas`/`figures.runner`). |
| VIS-9 | да — 2 fast | Канонический детектор VIS-05 переиспользован (`foreign_colors_in_text`, `token_colors`, `load_config`); `allowed_extra_colors == []` проверено явно; детектор `#123456` → красный, `#808080`/hex-токена → зелёный. |
| VIS-10 | да — 2 fast | `_norm_path_d` (стр. 150–162) + `_svg_geometry` (164–180) — мультимножество нормализованных `d` (не число путей), viewBox, тексты; `_data_colors` исключает роли темы; возврат `Figure` и D3-размеры по Т.3; детектор сдвига координаты при том же числе путей, подмены цвета данных/роли. |
| VIS-11 | да — 2 fast | `ast_problems` (417–474): импорты, `scipy/statsmodels/pandas`, `numpy.random`/`np.random.*` (в т.ч. через алиасы), Name-алиас `random`; детектор 8 мутантов + разрешённая `np.mean/np.linspace/np.exp` → `[]`. |
| VIS-55 | да — 3 fast | `build.TOOL_FILES ==` списку из 9; дифф и `tool_sha256` 24 манифестов; детектор изменённого байта **каждого** из 9 `TOOL_FILES` (тестер усилил с одного `runner.py`); детектор путей `tool_hits`/`in_forbidden`/`outside_allowed`. |
| VIS-56 | да — 2 fast | `MANIFESTS VIS-01 == 24`, `COURSE.glob == 24`, слагов отчёта == 23 (без `p5`/`viz`); детектор лишнего `figures/viz/manifest.json` и лишнего ноутбука корпуса. |
| VIS-57 | да — 2 fast | `viz_dir_problems` VIS-06 + явные `not exists` (`manifest.json`/`interact`/`demo.html`); глоб манифестов == 24 без `viz`; детектор на синтетике. |
| VIS-58 | да — 2 fast | `vis6_problems` для light **и** dark (усиление до критерия 6), `dark_font_problems` для dark; детектор малого кегля/чужого семейства в обеих темах. |
| VIS-59 | да — 5 fast | Константы `BASE`/`START`/`INHERITED_PATHS`/`ALLOWED_RX`/`FORBIDDEN_RX` (857–888); `_closing_commit` — первый после `START`, добавивший `tests/test_VIS03.py` (=`c118ee1`); 4 синтетических детектора (наследование, заморозка конца, мутант внутри диапазона, путь вне списка). |

## Соответствие спеке и границы

**Сверх спеки — нет.** Я сверил `git diff --name-only`:

- задача `4870fb7..c118ee1` = **26** путей: 4 `course_viz/*.py`, `figures/viz/build_demo.py`,
  `figures/viz/demo.ipynb`, 16 `figures/viz/demo-*-{light,dark}.svg`, `reports/coder-VIS-03.md`,
  `tests/README.md`, `tests/test_ENV01.py`, `tests/test_VIS03.py` — все ⊆ `ALLOWED_RX` (стр. 862–873).
- унаследованные `9554937..4870fb7` = ровно 4 пути `INHERITED_PATHS`: `IMPROVEMENT-BACKLOG.md`,
  `docs/PROGRESS.md`, `specs/VIS-03.md`, `tests/test_ENV01.py`.
- полный дифф `9554937..c118ee1` = inherited ∪ task; `outside_allowed == []`, `in_forbidden == []`.
- «Не входит» не тронуто: ноутбуки корпуса — 0, `figures/<slug>/` — 0, `TOOL_FILES` — 0, `figures/*.py`
  инструмента — 0, `env/**`/`design/**`/`site/**`/`docs/decisions/**` — 0, `tests/test_VIS01.py`/
  `test_VIS02b.py`/`test_VIZ_figures.py`/`test_VIS06.py` — 0, `tests/viz-figures-config.json`/
  `tests/fixtures/*` — 0, `reports/viz-figures.json` — 0; `IMPROVEMENT-BACKLOG.md`/`docs/PROGRESS.md` — только
  унаследованные.

**`ALLOWED_RX` в `tests/test_ENV01.py`.** Все 5 строк из спеки на месте: `^specs/VIS-03\.md$` и `^course_viz/`
внесены коммитом спеки (архитектор), кодер добавил 3 (`^tests/test_VIS03\.py$`,
`^reports/(coder|tester|reviewer)-VIS-03\.md$`, `^reports/cycles/VIS-03-.*\.json$`); `figures/viz/*` покрыт
строкой `^figures/` выше, `tests/README.md` — строками выше. +8/−2 в `c118ee1` (3 строки `ALLOWED_RX` + правка
`nb_allowed` + 2 комментария).

**`nb_allowed` (`test_ENV01E_diff_within_whitelist`).** Расширен ровно литералом `figures/viz/demo` — итоговая
регулярка:
```
^(?:1\. Дизайн и анализ экспериментов/(?:0[1-9][^/]*/lecture|1[0-7][^/]*/lecture|П[1-7][^/]*/practice)|figures/viz/demo)\.ipynb$
```
`figures/viz/demo.ipynb` — True; `figures/viz/other.ipynb`/`figures/viz/lecture.ipynb`/`figures/viz/demo.ipynb2`/
`figures/l06/lecture.ipynb`/`other/figures/viz/demo.ipynb` — False; корпусные `lecture.ipynb`/`practice.ipynb` —
True. Корпус не ослаблен: это не «любой `.ipynb` в `figures/viz/`».

## Числа и факты (выборочная сверка)

| Величина | Спека/отчёты | Моя независимая сверка |
|---|---|---|
| 16 демо-SVG | 327 640 Б | сумма on-disk размеров = 327 640 Б (two_bells 100 343, design_plane 53 414, funnel 35 616, forest 27 381, effect_ci 24 787, power_curve 24 339, aa_barometer 23 652, trajectory_boundary 38 108) |
| уникальные hex | 10 | 10, все в `tokens.json` ∪ ахроматика; `foreign_colors_in_text == []`, `rgba()` нет |
| кегль/шрифт | Inter, ratio 13,009…14,333 | `font-family='Inter'` во всех 16; ratio 13,0092 (aa_barometer) … 14,3330 (design_plane), light == dark |
| демо-ноутбук | 377 219 Б, 20 ячеек, 8 PNG | 377 219 Б; 20 ячеек (10 code); `execution_count` 1…10; `%matplotlib inline`; 8 `image/png` (сигнатура `\x89PNG\r\n\x1a\n`); 0 ошибок; вызовы всех 8 `render("<имя>", …)` |
| манифесты / слаги | 24 / 24 / 23 | glob `figures/*/manifest.json` = 24; ноутбуков корпуса = 24; `reports/viz-figures.json` = 23 слага (без `p5`, без `viz`) |
| `tool_sha256` | `25a05e1e…1cfa` | `25a05e1ee5961279a49880c1b3e598978f7e0bab10c3c70657375ed8de571cfa` = `_env_hashes(занятие)[2]` у всех 24; `notebook_sha256` = sha256 ноутбуков |
| импорт в Docker | `VIS8-OK 0.1.0`, 19 имён | воспроизвёл: `VIS8-OK 0.1.0`, `19` |
| корни импортов пакета | {stdlib, numpy, matplotlib} | `{json, pathlib, re, numpy, matplotlib}` ⊆ разрешённых |
| геометрия 8 демо-пар | равна | все 8 `_svg_geometry` равны (viewBox + мультимножество `d` + тексты); у демо-пар нет дублирующего закрывающего `L` (артефакт проявляется в корпусе, не в демо) |
| дифф задачи | 26 путей | 26 путей ⊆ `ALLOWED_RX`; `TOOL_FILES`/`figures/<slug>/` = 0 |

## Математика (stats-review)

1. **VIS-9 (чужой цвет).** Точное сравнение hex по нижнему регистру `#rrggbb`/`rgb()/rgba()`, хроматичность —
   `r==g==b`, множество «своих» = `token_colors()` ∪ `allowed_extra_colors`. Сходится со спекой §Математика (3).
   `allowed_extra_colors == []` — не «подкрашено»; 10 уникальных hex демо — ровно палитра D4 + роли тем +
   ахроматика (`#ffffff`/`#cccccc`/`#262626`/`#7f7f7f`).
2. **VIS-10 (геометрия).** Нормализация `_norm_path_d` удаляет только дублирующий закрывающий сегмент
   `L <x0> <y0> z`, когда последняя `L` возвращается **ровно** в начальную точку `M x0 y0` (артефакт
   matplotlib при `facecolor=none`). Любое иное отличие `d` остаётся и ловится; я воспроизвёл это на корпусе:
   единственная различающаяся пара `figures/l06/Gc_niXtqCy2M-{light,dark}.svg` — реальный сдвиг по y (2 пути,
   `17.028635` vs `-376.112365`), не замаскирован нормализацией. Ослабления нет (тестер заменил сравнение числа
   путей на сравнение мультимножества `d` — это усиление).
3. **VIS-11 (пакет «не считает»).** В пакете нет генерации выборок (`np.random` запрещён и отсутствует), нет
   тестов/распределений (scipy/statsmodels отсутствуют), нет p-value/β/MDE/τ². Единственные «суммарные» операции
   — `np.histogram(density=True)` (плотность выборки в `two_bells._as_curve`) и `np.mean(effect)` (дефолтный
   центр вертикали в `funnel`): обе детерминированы, без случайности, и явно разрешены спекой VIS-11
   («numpy-арифметика… нужна для отрисовки»; `np.mean` назван в §Инварианты). Это геометрия/отрисовка, а не
   статистический вывод — порог/границы/интервалы/мощности/FPR приходят готовыми. Математику курса задача не меняет.

## Замечания

**Блокирующие — нет.**

**Необязательные (не мешают PASS):**

1. **`design_plane` — `ListedColormap([h0, target])` (расхождение кодера 3).** Не «костыль»: непрерывная
   интерполяция `h0→target` породила бы промежуточные hex вне `design/tokens.json` и нарушила бы VIS-9. Две
   дискретные зоны (`levels=[lo, split, hi]`, `split=0.8` при охвате, иначе середина) + линия уровня `neutral` +
   colorbar «мощность» — честное дискретное представление «ниже/выше целевой мощности». Демо-SVG подтверждает:
   в `demo-design_plane-*.svg` только `#4c72b0`/`#55a868` (+ `#7f7f7f`/тема), промежуточных hex нет.
2. **`two_bells` `np.histogram(density=True)` (расхождение кодера 4).** Статистикой не является: детерминированная
   гистограмма по переданной выборке (без случайности, без проверки гипотезы, без p-value/β). Демо и основные
   тесты передают готовые кривые `(x, плотность)` и готовый порог; `threshold=None` — точка пересечения
   переданных кривых (`np.interp`+`np.argmin`), геометрия. Допустимо по Т.3/§Математика.
3. **Формулировка кодера «закрывающую L вместо z» (расхождение тестера 2).** Неточно: тёмная пара с
   `facecolor=none` содержит и `L <старт>`, и `z` (L **перед** z, не вместо). Тестер сформулировал верно;
   данные/инвариант не затронуты.
4. **Побайтовая воспроизводимость демо-SVG (расхождение тестера 4).** Нативно (Python 3.13, Windows CRLF)
   `build_demo.py` воспроизводит закоммиченные 16 SVG байт-в-байт; в образе (Python 3.12) рендер отличается LF и
   форматом `-0`/`0` в маркере `D` `demo-forest-*.svg` (2 байта). T.4 «детерминирован (байт-равен повторному)»
   проверяется внутри среды (тест `test_build_demo_is_deterministic`, два прогона байт-равны), совпадение с
   коммитом — нативно (16/16). Побайтовая сверка в Docker не добавлялась — **приемлемо** (это была бы проверка
   среды, а не кода); инварианты VIS-9/10/58 проверяют свойства, не байты. Пометки в README не требуется.
5. **VIS-8 Docker-часть — skip в Docker-прогоне.** Внутри образа нет docker CLI → `SKIPPED [1] test_VIS03.py:204`;
   импорт в образе подтверждён на хосте (`VIS8-OK 0.1.0`, 19 имён) — предусмотрено спекой («без docker — skip»),
   **приемлемо как «подтверждено»** (эквивалент `import course_viz` в точном образе выполнен). Пометки в README не
   требуется.
6. **VIS-58 — противоречие спеки (расхождение тестера 3).** §Инварианты для dark называл только `font-family`,
   критерий 6 и задача — «обе темы: Inter и кегль ≥ 13 px». Тестер применил `vis6_problems` к обеим темам —
   усиление до критерия 6, не ослабление (фактические ratios dark == light: 13,0092…14,333).
7. **Счётчик в отчёте кодера.** «`tests/test_VIS03.py` (963 строки)» — устарело после правок тестера (теперь
   1050 строк, 30 функций-тестов). Неточность прозы, на вердикт не влияет.

## Что не проверено

- `python site/build_site.py` сам не запускал (запрет задания) — опираюсь на rc=0 из отчётов кодера/тестера
  (`env: lessons 24, slides 510`) и на зелёные `test_ENV01.py`/`test_VIS01.py`/`test_VIS06.py`/`test_Q05.py` в моём
  Docker-прогоне.
- `design/build_tokens.py --check` не перезапускал (токены в диффе не тронуты, `design/**` = 0) — опираюсь на
  `design/tokens.json: OK` из отчёта тестера и на факт, что `design/` не менялся.
- Полный быстрый набор `tests/ -m "not slow"` (весь корпус) не перепрогонял — опираюсь на целевой Docker-регресс
  команды задания (140 passed / 4 skipped) и на полный целевой прогон тестера (179 passed / 5 skipped / 27
  deselected).
- Headless-рендер `demo.ipynb` в браузере не выполнялся — спекой не требуется; исполненность подтверждена
  `execution_count` + 8 PNG-сигнатурами + `%matplotlib inline` (структурно).
- Перевыгонка фигур и `--force` не запускались — по Т.1/VIS-55 запрещено; свежесть подтверждена хешами.
