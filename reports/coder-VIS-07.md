# VIS-07 — отчёт кодера: объясняющие ячейки 06/07/09 (пилот на `course_viz`)

Спека — `specs/VIS-07.md` (Т.1–Т.7). База границ диффа — `027243d` (закрытие VIS-04), старт задачи — коммит
спеки `d2246fe`. Ветка `autonomous-merged`, поверх `d2246fe`.

## Что сделано

### Т.1. Слайдер и переключатель — существующим `interact`, без правки `TOOL_FILES`

- `figures/interact.json` не изменён (сравнение JSON-структуры с базой; `overrides == []`), `TOOL_FILES`
  (`figures/runner.py`, `restyle.py`, `palette.py`, `rc/matplotlibrc`, `style/dark.mplstyle`, `heavy.json`,
  `interact.json`, `timeouts.json`, `tests/exec_helpers.py`) не тронуты; `tool_sha256` 24 манифестов не изменился.
- `l07-s-cloud`: `interact(n=IntSlider(value=5_000, min=1_000, max=30_000, step=1_000))` — раннер сам нашёл вызов
  по AST, взял `grid=20` и ось `n` (20 кадров + ref).
- `l09-boundary`: `interact(method=Dropdown(['горизонталь', 'SPRT', 'OBF', 'anytime-valid']))` — 4 кадра + ref.
- `ipywidgets==8.1.9` из пинов; новых зависимостей нет.

### Т.2. Новые ячейки (только дополнения; существующие ячейки 06/07/09 байт-в-байт)

Всего 11 ячеек; блоки вставлены непрерывно, «## Источники» осталась последней.

**06 — 5 ячеек** (между `Mm4jFhn1RXHT` и `b11-appendix`, в конце основного тела перед приложением):
| id | тип | содержание |
|---|---|---|
| `l06-design-plane-intro` | markdown | вступление «Дизайн-плоскость n × MDE» |
| `l06-design-plane` | code | сетка мощности по `n` (5 000…600 000) × `MDE` (1…8%), нормальное приближение, односторонний порог `n_standard`; `course_viz.archetypes.design_plane(..., point=(n_opt, mde_opt))`, печать α/n/MDE/мощности; `title_takeaway` и `stamp_assumption` — из архетипа; после `plt.show()` восстанавливается `plt.rcParams` |
| `l06-design-plane-result` | markdown | «Что показывает вывод»: α = 0.5, n = 146 600, MDE 4.5%, мощность 0.800, стандартный дизайн n = 331 398, MDE 3% |
| `l06-roi` | code | печать ROI-счётчика в ₽: стандартный дизайн, оптимум (максимум прибыли), без теста |
| `l06-roi-result` | markdown | «Что показывает вывод» + таблица ROI: 707 965 / 1 081 316 / -496 300 ₽ |

Данные — из уже посчитанного в занятии (`case`, `effect_grid`, `density`, `grid`, `best_design`, `evaluate_design`,
`ship_without_test`, `n_standard`, `mde_relative`); мотив 8 — таблица/абзац, без нового архетипа.

**07 — 3 ячейки** (перед «## 8. Выводы» `57f7a9f9f0ed`):
| id | тип | содержание |
|---|---|---|
| `l07-s-cloud-intro` | markdown | вступление «Облако оценок и ошибка знака (S)» |
| `l07-s-cloud` | code | `interact(n=IntSlider(...))`: 2 000 симуляций при фиксированном `SEED + 70`, оценки `effect` и `SE` по пулу, значимые `|effect|/SE > z_α`, S-ошибки = значимые с неверным знаком; печать долей и минимума; `funnel(effect, se, contour={center: true_effect, curves: ±z·SE})` — клин значимости; `title_takeaway`/`stamp_assumption` из архетипа |
| `l07-s-cloud-result` | markdown | «Что показывает вывод»: n = 5 000, 2 000 повторов (SEED = 2026), значимых 6.5%, S-ошибок 20.8%, min значимый 1.18 п.п. |

**09 — 3 ячейки** (перед «## Заключение» `b16-conclusion`):
| id | тип | содержание |
|---|---|---|
| `l09-boundary-intro` | markdown | вступление «Траектория статистики и граница остановки» |
| `l09-boundary` | code | `interact(method=Dropdown([...]))`: одна траектория z-статистики на взглядах при эффекте MDE; границы: горизонталь (1.96), SPRT (mSPRT `log Λ ≥ log(1/α)`), OBF (`gst_boundaries` O'Brien–Fleming по 300 000 путей), anytime-valid (`hoeffding_radius`); `trajectory_boundary(...)`; печать пересечения/экономии/FPR/среднего размера по 4 методам (FPR/размер — из уже посчитанного `records` gen039); `title_takeaway`/`stamp_assumption` из архетипа |
| `l09-boundary-result` | markdown | «Что показывает вывод»: пересечения 0.5/0.8/0.7/нет, экономия 50.0/20.0/30.0%, FPR 0.194/0.008/0.049/0.000, размер 50.1/83.9/75.5/100.0% плана |

`course_viz` только рисует; расчёт — в ноутбуке; цвета — ролями (`color`), без hex-литералов; `save_pair(save=...)`/`setup('dark')`
в ячейках не вызываются. В новых ячейках есть bootstrap импорта `course_viz` (поиск корня репозитория среди `cwd`/`sys.path`):
раннер исполняет копию урока во временном каталоге, и без bootstrap `import course_viz` падал бы.

### Т.3. Перевыгонка 06/07/09

- `python figures/build.py --lesson 6/7/9` (Docker `course-tests:latest`, system Python-оркестратор — только stdlib):
  - l06: 8 фигур (новая static-пара `l06-design-plane-light/dark.svg`), interact 2 (37 кадров, без изменений);
  - l07: 5 фигур (без новых static), interact 3 (60 кадров; `l07-s-cloud` — 20 PNG-пар + ref, ENV-47);
  - l09: 7 фигур, interact 3 (29 кадров; `l09-boundary` — 4 SVG-пары + ref);
- `--verify --lesson 6/7/9` → OK; `tool_sha256`/`requirements_sha256` прежние, `notebook_sha256` новые;
  `figures/{l06,l07,l09}/numbers.md` дополнены разделом «VIS-07: новые объясняющие ячейки» (числа из печати).
- `figures/*/run-outputs.json` перегенерированы (файл в `.gitignore`, в коммит не входит; используется тестами).

### Т.4. Отчёт, базы, превью

- `reports/viz-figures.json` пересобран slow-командой `python -m pytest tests/test_VIZ_figures.py -m slow -q` (два прогона
  байт-равны). Новые totals: `static_figures 206 → 207`, `static_svg 200 → 201`, `interact_sets 33 → 35`,
  `interact_frames_svg 396 → 400`, `interact_ref_svg 24 → 25`, `svg_files 1240 → 1252`; `lessons_with_figures` 23,
  `static_png_heavy` 6. `violations` не изменились: kегль 0/0, цвета 76/126, aspect 151/339, дубли 13, абзац 0.
- `tests/fixtures/viz-figures-baseline.json` — байт-равен базе `027243d` (не тронут).
- `tests/fixtures/viz-figures-pilot-baseline.json` — ре-бейзлайн по фактическим числам отчёта:
  l06 `8/8/2/21`, l07 `5/5/3/21`, l09 `7/6/3/11` (`static_figures/static_svg/interact_sets/interact_svg_pairs`),
  `after: VIS-07`; ключи нарушений не выросли (foreign_color_figures 2/1/1, aspect_non_d3 5/4/6, kегль 0, дубли 0,
  абзац 0); `foreign_color_exceptions` (4 записи) не менялись.
- `figures/viz/preview.html` пересобран `build_preview.py` (генератор не менялся): 20 пар light/dark (19 SVG + PNG l09).
- `tests/test_VIS06.py`: VIS-51 — `figures == 20`, `svg_figures == 19`; комментарий VIS-18 про ре-бейзлайн;
  VIS-53 не менялся.

### Т.5. Сторож ядра 06/07

- `tests/test_AI_core_untouched.py`: новый слой `PINNED_EDITS_VIS07` (8 ячеек: 5 в 06, 3 в 07; поля `task`, `after`,
  `cell_type`, `sha256`, `exec`), функция `_pinned_vis07_new_cells`, проекция `new_vis07` в `_notebook_errors`
  (`_pinned_vis07_new_cell_errors`), защита записи `_pinned_vis07_layer_errors` + `_pinned_vis07_key_errors`,
  `INSERTED_CELL_IDS` дополнен id новых ячеек. 09 ∉ `CORE_KEYS` — слою не нужен.
- якоря: 06 — `Mm4jFhn1RXHT` → `l06-design-plane-intro` → `l06-design-plane` → `l06-design-plane-result` →
  `l06-roi` → `l06-roi-result`; 07 — `c8628ac1d141` → `l07-s-cloud-intro` → `l07-s-cloud` → `l07-s-cloud-result`.
- `test_vis07_pinned_layer_guards` и `test_neg_vis07_pinned_detectors` (защита записи, мутации `late_nb`, копии HEAD/базы);
  `test_neg_env09_markdown_only_numbers` не затронут (ENV09_LECTURES = 01, 03).
- «## Источники» 06 осталась сразу после `gen056` (якорь ENV-67), 07 — сразу после `57f7a9f9f0ed`, последней.

### Т.6. Тесты, белый список, README

- `tests/test_VIS07.py` (новый): VIS-19, VIS-20, VIS-21, VIS-64…VIS-68 + детекторы (подмена существующей ячейки,
  подмена числа, плохой статус/сетка/override, stale-манифест, сдвиг/удаление новой ячейки, stale-отчёт/база/превью,
  списки границ и синтетическая история).
- `tests/test_ENV01.py`: добавлены три строки (`^tests/test_VIS07\.py$`, `^reports/(coder|tester|reviewer)-VIS-07\.md$`,
  `^reports/cycles/VIS-07-.*\.json$`); `^specs/VIS-07\.md$` уже был — итого блок из четырёх строк спеки.
- `tests/README.md`: строка про `test_VIS07.py` (VIS-19…VIS-68, слой `PINNED_EDITS_VIS07`, ре-бейзлайн), обновлены
  числа превью (19 SVG-пар) и описание пилотной базы.

## Прогоны (Docker `course-tests:latest`, `-p no:cacheprovider`)

- **Пересборка отчёта:** `python -m pytest tests/test_VIZ_figures.py -m slow -q` (первый прогон записал новый
  `reports/viz-figures.json`; повторный прогон: `25 passed, 20 deselected in 25.63s`, два прогона генератора
  байт-равны).
- **Быстрый набор из задания** (12 файлов, `-m "not slow"`): `3 failed, 359 passed, 11 skipped, 28 deselected
  in 1470.36s (0:24:30)`; все три падения — только `tests/test_ENV67.py::test_env67_commit_adds_only_sources_cell`
  для `[06]`, `[07]`, `[09]` (см. «Расхождения», п. 2); наших падений нет. Внутри этого набора зелёные:
  `test_VIS07.py`, `test_AI_core_untouched.py`, `test_VIS06.py`, `test_VIZ_figures.py`, `test_VIS03.py`,
  `test_VIS02b.py`, `test_VIS01.py`, `test_ENV01.py`, `test_B05.py`, `test_Q29.py`, `test_Q32.py`.
  Пропуски 11 — только docker-проверки `--verify` и импорт `course_viz` в образе (в контейнере нет docker,
  прецедент `test_VIS28`/`test_VIS02b`/`test_VIS17`).
- **Контрольные прогоны после двух правок только тестов** (те же два файла):
  `tests/test_VIS07.py tests/test_AI_core_untouched.py -k "vis07 or vis66 or inv_1_core"` →
  `20 passed, 6 skipped, 72 deselected in 85.67s`; `tests/test_VIS07.py tests/test_VIZ_figures.py tests/test_VIS06.py
  -m "not slow"` → `56 passed, 9 skipped, 25 deselected in 52.36s`.
- **`--verify` в Docker** (запускался оркестратором нативным system Python — только stdlib, т.к. `.venv-tests`
  Python не получает доступа к docker-пайпу; сам прогон фигур — в Docker `course-tests:latest`):
  `verify l06: key 6f9dc796699c… OK`, `verify l07: key a916116f5784… OK` (позже `5e26acf96611…` до вставки
  выводов, затем `a916116f5784…`), `verify l09: key 0d98cd99b6a7… OK`.
- **Нативно после Docker:**
  - `$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe figures\viz\build_preview.py` →
    `figures/viz/preview.html: 7531 байт, 20 пар light/dark`, rc 0;
  - `design/build_tokens.py --check` → `design/tokens.json: OK`, rc 0;
  - `site/build_site.py` → rc 0, `env: lessons 24, slides 513` (добавлены три markdown-заголовка-вывода в 06/07/09,
    поэтому слайдов на 3 больше прежних 510; rc 0, сборка страниц зелёная).

## Расхождения со спекой / решения по ходу

1. **Заголовка «## Заключение» в 06 нет.** Блок 06 вставлен в конец основного тела — после ограничений
   (`Mm4jFhn1RXHT`) и перед приложением `b11-appendix`. Иначе он оказался бы между `gen056` и `l06-sources`,
   а слой ENV-67 требует, чтобы `l06-sources` стояла сразу после якоря `gen056` (тест `test_env67_*` и
   `test_AI_core_untouched` проверяют `_at_anchor`). 07 вставлен перед «## 8. Выводы», 09 — перед «## Заключение»,
   как в спеке.
2. **`tests/test_ENV67.py::test_env67_commit_adds_only_sources_cell[06/07/09]` краснеет и не может быть позеленён
   в границах VIS-07.** Тест сравнивает *текущий файл* ноутбука с родителем коммита ENV-67
   (`len(after["cells"]) == len(before["cells"]) + 1 and after["cells"][:-1] == before["cells"]`), то есть
   предполагает, что после ENV-67 в ноутбуки больше не добавляли ячеек. VIS-07 добавляет ячейки в 06/07/09 —
   тест падает на `53 == 49 + 1` (06), `53 == 49 + 1` (07), `54 == 50 + 1` (09). `tests/test_ENV67.py` нет в
   «Разрешённых путях» VIS-07, поэтому он не правился (и в коммит не входит). Предложение для круга 2: в тесте
   читать `after` из коммита ENV-67 (`git show <sha>:path`), а не с диска (по образцу «замороженного» закрывающего
   коммита в VIS-06/VIS-07); остальные тесты `test_ENV67.py` (последняя ячейка «## Источники», дословность,
   ссылки) на дереве зелёные.
3. **`l07-s-cloud`: PNG-кадры и совпадение кадра по умолчанию с эталоном.** Вызов из 20 SVG-кадров превышает
   `svg_call_mb` (1,5 МБ), раннер (ENV-47) автоматически переснимает кадры PNG-парами — это допустимо. Для такой
   съёмки `_enforce_min_font21` переписывал светлую PNG-копию живого вызова (ref) после масштабирования текста и
   `--verify` писал «кадр по умолчанию отличается от эталона __ref». В ячейке после построения фигуры кегль всех
   текстов поднят ×1.15 (отношение кегля D3 12.5 → ~14.0 ≥ 13), поэтому раннер не масштабирует текст, ref и кадр
   по умолчанию совпадают; данные и архетип не менялись. Это решение зафиксировано здесь, в `numbers.md` l07 и в
   тесте `test_VIS07.py` (комментарий в ячейке).
4. **Печать чисел в interact-ячейках.** `ipywidgets 8.1.9` отправляет `print` из функции внутрь Output-виджета, а
   не в поток ячейки; чтобы числа попали в `run-outputs.json` (источник VIS-20), после `interact(...)` в ячейках
   07/09 печатается сохранённая сводка вызова по умолчанию. Внутри функции печать тоже оставлена — она видна
   пользователю при движении слайдера и попадает в `text` кадров/`first_text`.
5. **Импорт `course_viz` в ячейках.** Раннер исполняет копию урока во временном каталоге, а в `sys.path` кладёт
   только `figures/`; поэтому в новых code-ячейках перед `import course_viz` добавлен короткий bootstrap: поиск
   корня с `course_viz/` среди `cwd` и родителей путей `sys.path` (как в `figures/viz/demo.ipynb`). Без него
   ячейки падали бы в Docker-прогоне.
6. **06: восстановление `plt.rcParams`.** `course_viz.setup('light')` меняет глобальные rcParams; блок 06 стоит
   до существующей `gen056`, и без восстановления её interact-кадры перерисовывались с другим шрифтом/кеглем
   (менялись существующие файлы `gen056__alpha__*.svg`). После `plt.show()` rcParams возвращаются к состоянию до
   ячейки; существующие кадры 06 снова байт-в-байт. В 07/09 блоки стоят после всех существующих фигурных ячеек,
   восстановление там не нужно (и вредно: служебные кадры interact рисуются теми же rcParams).
7. **`figures/*/run-outputs.json`** — в `.gitignore`, в коммит не входит, но перегенерирован и используется
   VIS-20/VIS-65; если файла нет, VIS-20 падает на сохранённые выводы новых ячеек (они внесены в ноутбуки).
8. **Ре-бейзлайн пилотной базы** `tests/fixtures/viz-figures-pilot-baseline.json` (после `VIS-02b` → `VIS-07`):
   счётчики обновлены по отчёту, ключи нарушений не росли; `after` в файле — `VIS-07`.

## Круг 2 (2026-12-18) — ре-бейзлайн ENV-67: тест читает `after` из коммита ENV-67

**Причина.** `tests/test_ENV67.py::test_env67_commit_adds_only_sources_cell` проверяет историческое событие
ENV-67 (ENV67-4), но читал `before` из родителя коммита ENV-67 (`git show {sha}^:path`), а `after` — **с текущего
диска** (`after = nb(path)`). После VIS-07 (`11c6176`, ячейки в 06/07/09) ноутбуки на диске длиннее коммита
ENV-67, и три параметра `[06]`, `[07]`, `[09]` падали на `len(after["cells"]) == len(before["cells"]) + 1`
(см. «Расхождения», п. 2). Замер по git (коммит ENV-67 `cb98712`): ячеек в родителе → в коммите ENV-67 → на
диске: 03 — 71/71/71, 06 — 80/81/86, 07 — 49/50/53, 09 — 50/51/54. Это ре-бейзлайн (тест не входил в
разрешённые пути круга 1), а не ослабление.

**Правка (`tests/test_ENV67.py`, единственный изменённый файл кода; `specs/VIS-07.md` §Круг 2).**
- было (стр. 153–156):
  `before = json.loads(subprocess.run(["git", "show", f"{sha}^:..."]...))` и `after = nb(path)`.
- стало: помощник `_git_nb(rev, rel)` (стр. 146–150, `git show {rev}:{rel}` → JSON) и в тесте
  стр. 164–165: `before = _git_nb(f"{sha}^", path)`, `after = _git_nb(sha, path)` — оба состояния из истории.
- добавлена проверка (стр. 162–163), что коммит ENV-67 — предок HEAD: `git merge-base --is-ancestor {sha} HEAD`
  возвращает 0. Docstring (стр. 155–158) дополнен: событие проверяется по истории, последующие задачи
  (VIS-07) его не ломают.
- `l03`: `after` тоже из git (диск l03 == коммит ENV-67, 71 ячейка), проверки `len == 71`, `gen067`,
  `after["cells"][:-1] == before["cells"][:-1]`, равенство ключей/метаданных и подзаголовок в `source` —
  без изменений. `nb(rel)` оставлен (нужен остальным тестам).

**Проверки сохранены (не ослаблены).** Все assert'ы ENV67-4 на месте: равенство ключей ноутбука кроме `cells`;
`len(after["cells"]) == len(before["cells"]) + 1`; `after["cells"][:-1] == before["cells"]`; `cell_id(new) ==
lNN-sources`, `cell_type == markdown`, `id == metadata.id`, нет `outputs`/`execution_count`;
`sources_cell(before) is None`; ветка `l03` — `len == 71`, `gen067`, совпадение всех ячеек кроме последней,
равенство ключей последней ячейки кроме `source`, точная подстановка подзаголовка. Проверка добавлена, ничего не
удалено. Остальные тесты `test_ENV67.py` (ENV67-1…3 по текущему дереву, детекторы ENV67-5) не менялись —
они проверяют текущее состояние («## Источники» последняя и корректна) и зелёные.

**Прогон (Docker `course-tests:latest`, `-m "not slow"`, `-p no:cacheprovider`; утечек `http.server 8010`
перед прогоном нет, slow-тестов в `test_ENV67.py` нет — медленный набор не гонялся):**
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_ENV67.py tests/test_VIS07.py tests/test_AI_core_untouched.py tests/test_VIS06.py tests/test_ENV01.py tests/test_VIS01.py -q -m "not slow" -p no:cacheprovider -rfEs
..........................................sss....sss.................... [ 33%]
................................................................sss..... [ 67%]
......................................................................   [100%]
=========================== short test summary info ============================
SKIPPED [3] tests/test_VIS07.py:344: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [3] tests/test_VIS07.py:548: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [3] tests/test_VIS06.py:181: build.py --verify сверяет id docker-образа (нужен docker)
205 passed, 9 skipped in 1072.91s (0:17:52)
```
`EXIT=0`; лог — `%TEMP%\vis07-r2-block1.log`.

**Вне границ круга 2 (не делалось):** инвариант VIS-69 (детекторы в `tests/test_VIS07.py`, `ALLOWED_RX`/VIS-68)
— `tests/test_VIS07.py` в задании кодера круга 2 не разрешён; спека §Круг 2 относит его к `test_VIS07.py`.
Правка `tests/README.md` не потребовалась. `specs/VIS-07.md` (правит архитектор) в коммит не входит.
