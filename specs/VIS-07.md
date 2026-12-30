> **Отменено ADR 0061** (P1-06: презентационный слой удалён).

# VIS-07: пилот — объясняющие ячейки в лекциях 06, 07, 09 (новые фигуры `course_viz`, перевыгонка трёх занятий)

## Зачем
VIS-06 зафиксировал факт: пилот 06/07/09 уже почти семантический (4 «честных» чужих цвета из 19 статичных
фигур, 0 в interact), а полная семантическая перекраска данных невозможна без правки plot-кода ноутбуков.
VIS-03 дал библиотеку `course_viz` (8 архетипов, рисует — не считает; токены/шрифт/D3 из единого источника),
VIS-04 — скилл `visual-design` с паттерном графической ячейки. VIS-07 — первый шаг, где **новые** объясняющие
ячейки пилота рисуются через `course_viz`: по 3–5 новых ячеек на лекцию 06/07/09 (слайд-кандидаты
`reviews/visual-style/narrative.md` §5), каждая — архетип, заголовок-вывод, абзац «что показывает вывод» с
числами из вывода ячейки и «печать допущения». Числа в тексте — только из выводов (ENV-3, CLAUDE.md §3.2);
библиотека только рисует, расчёт остаётся в ноутбуке. Ядро 07 не трогается: существующие ячейки 06/07/09
байт-в-байт, новые — только дополнения в конец основного тела.

## Статус и зависимости
- **Статус:** todo → in progress. **Зависит от** VIS-03 (закрыт), VIS-04 (закрыт), VIS-06 (закрыт).
- **ADR 0047 не правится** (утверждён, ревизия 8). `design/tokens.json`, `figures/palette.py`,
  `course_viz/**`, `figures/{runner,restyle,restyle_gif,fix_dark_svg,build,palette}.py`, `figures/rc/*`,
  `figures/style/*`, `figures/heavy.json`, `figures/interact.json`, `figures/timeouts.json`,
  `tests/exec_helpers.py` **не правятся** (все в `TOOL_FILES` или генерируются; см. Ф.2/Ф.4).
- **База границ диффа:** закрывающий коммит VIS-04 (`027243d`). Старт диффа задачи — первый коммит после
  него, добавивший `specs/VIS-07.md` (образец — VIS-06/VIS-03 `START`/`INHERITED_PATHS`).

## Границы
**Входит (VIS-07):**
1. `specs/VIS-07.md`, `reports/{coder,tester,reviewer}-VIS-07.md`, `reports/cycles/VIS-07-*.json`.
2. Ноутбуки `1. Дизайн и анализ экспериментов/{06,07,09}*/lecture.ipynb` — **только новые ячейки**
   (дополнения в конец основного тела; существующие ячейки байт-в-байт по `source`/`outputs`/`cell_type`/
   `metadata`; Т.2).
3. `figures/{l06,l07,l09}/**` — перевыгонка трёх занятий: `manifest.json` (новые `figures[]`/`interact[]`,
   новый `notebook_sha256`/`cache_key`; `tool_sha256` не меняется), SVG/PNG-пары, `interact/`,
   `run-outputs.json`, `numbers.md`.
4. `reports/viz-figures.json` — пересборка (новые totals/fingerprint; нарушения не растут, Т.5).
5. `tests/fixtures/viz-figures-pilot-baseline.json` — ре-бейзлайн счётчиков пилота (Т.5).
6. `tests/test_VIS06.py` — ре-бейзлайн VIS-51 (пары «19» → фактическое число), VIS-18 (равенство по
   счётчикам), VIS-53 (множество чужих цветов — без изменений).
7. `tests/test_AI_core_untouched.py` — новый слой `PINNED_EDITS_VIS07` (регистрация новых ячеек 06/07, Т.2/Ф.4).
8. `tests/test_VIS07.py` (новый) — инварианты VIS-19/20/21, VIS-64…VIS-68.
9. `tests/test_ENV01.py` — `ALLOWED_RX` (4 строки ниже).
10. `tests/README.md` — строка про `test_VIS07.py`.
11. `figures/viz/preview.html` — пересборка с новыми парами (`build_preview.py` **не меняется** — он читает
    манифесты).

**Не входит (VIS-07; тело граничного теста VIS-68):**
- `TOOL_FILES` (`figures/runner.py`, `restyle.py`, `palette.py`, `rc/matplotlibrc`, `style/dark.mplstyle`,
  `heavy.json`, `interact.json`, `timeouts.json`, `tests/exec_helpers.py`), `figures/build.py`,
  `figures/{restyle_gif,fix_dark_svg}.py`, `figures/viz/build_preview.py`.
- `course_viz/**`, `design/**`, `env/**`, `site/**`, `docs/decisions/**` (все ADR), `README.md`.
- `tests/fixtures/viz-figures-baseline.json` (VIS-16: нарушения не растут — база байт-равна),
  `tests/test_VIZ_figures.py` (VIS-15 считает totals из манифестов динамически — правка не нужна),
  `tests/test_VIS01.py`, `tests/test_VIS02b.py`, `tests/test_VIS03.py`.
- Ядра 03/07/12/15 и П1–П2 (в 07 — только НОВЫЕ ячейки; существующие не меняются). `IMPROVEMENT-BACKLOG.md`,
  `docs/PROGRESS.md` — только форман.

**Разрешённые пути изменений** (тело граничного теста VIS-68):
`^specs/VIS-07\.md$`, `^tests/test_VIS07\.py$`, `^tests/test_AI_core_untouched\.py$`,
`^tests/test_VIS06\.py$`, `^tests/test_ENV01\.py$`, `^tests/README\.md$`,
`^1\. Дизайн и анализ экспериментов/(06|07|09)[^/]*/lecture\.ipynb$`,
`^figures/(l06|l07|l09)/`, `^figures/viz/preview\.html$`, `^reports/viz-figures\.json$`,
`^tests/fixtures/viz-figures-pilot-baseline\.json$`, `^reports/(coder|tester|reviewer)-VIS-07\.md$`,
`^reports/cycles/VIS-07-.*\.json$`; `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md` — только форман.

**Круг 2 добавляет** `^tests/test_ENV67\.py$` (ре-бейзлайн ENV-67 — см. §Круг 2).

**Точные строки `ALLOWED_RX` для `tests/test_ENV01.py`** (кодер добавляет; ноутбуки 06/07/09 уже покрыты
строками `r"^1\. Дизайн и анализ экспериментов/06[^/]*/lecture\.ipynb$"` (стр. 482) и
`r"^1\. Дизайн и анализ экспериментов/0[1-57-9][^/]*/lecture\.ipynb$"` (стр. 483); `figures/` — строкой
`^figures/` (стр. 477); `reports/viz-figures.json` — стр. 969; обе фикстуры — стр. 968/976;
`tests/test_VIS06.py`/`test_VIZ_figures.py`/`test_AI_core_untouched.py`/`tests/README.md` — строками выше;
новых — **четыре**):
```python
# VIS-07 (пилот: объясняющие ячейки 06/07/09 + перевыгонка трёх занятий; ноутбуки 06/07/09 покрыты
# строками выше, figures/ — ^figures/, reports/viz-figures.json, обе фикстуры, test_VIS06/VIZ_figures/
# AI_core_untouched/README — строками выше):
r"^specs/VIS-07\.md$",
r"^tests/test_VIS07\.py$",
r"^reports/(coder|tester|reviewer)-VIS-07\.md$",
r"^reports/cycles/VIS-07-.*\.json$",
```

## Факты разведки (числа — из кода/файлов, с указанием места)
- **Ф.1 Структура ноутбуков** (JSON-разбор, `json.loads`, не Get-Content): 06 — 81 ячейка (59 md + 22 code,
  nbformat 4.5, code-ячейки с `id` и `metadata.id`); 07 — 50 ячеек (35 md + 15 code, nbformat 4.0, только
  `metadata.id`); 09 — 51 ячейка (37 md + 14 code, nbformat 4.0, только `metadata.id`). Уже есть `interact`:
  06 `gen043`(optimum_demo)/`gen056`(asymmetry_demo), 07 `89a828b83d0e`(design_demo)/`6c1296ff7351`
  (shrinkage_demo), 09 `gen007`(peeking_demo)/`gen038`(gst_demo). Последняя ячейка каждого — markdown
  «## Источники» (ENV-67, id `l06-sources`/`l07-sources`/`l09-sources`). Импорты занятий: scipy.stats,
  numpy, pandas, seaborn, ipywidgets — новые ячейки переиспользуют их (не добавляют зависимостей).
- **Ф.2 `TOOL_FILES` и `interact.json`.** `figures/build.py:37-47` `TOOL_FILES` = `runner.py`, `restyle.py`,
  `palette.py`, `rc/matplotlibrc`, `style/dark.mplstyle`, `heavy.json`, `interact.json`, `timeouts.json`,
  `tests/exec_helpers.py`; `_env_hashes` (`build.py:120-129`) хеширует их → правка любого делает STALE 24
  манифеста. `figures/interact.json` (`grid: 20`, `overrides: []`, `frame_budget_s: 240`, лимиты
  `call_mb 18`/`svg_call_mb 1.5`/`lesson_mb 40`/`course_mb 60`) — **в `TOOL_FILES`**. Новая `interact`-ячейка
  **не требует** правки `interact.json`: раннер сам находит вызов по AST, берёт сетку `grid=20` и ось по
  умолчанию (`runner.py:861-878`); `overrides` нужны только для нестандартной сетки/оси — их не добавляем.
- **Ф.3 Интерактив = предрасчитанные кадры** (ENV-21a/ADR 0040, `runner.py:42-73,349-923`): `ipywidgets.interact`
  перехватывается обёрткой; кадры снимаются служебными ячейками по сетке виджета (поддержаны
  `FloatSlider/IntSlider/FloatLogSlider/SelectionSlider/Dropdown/Checkbox`); результат — `figures/<slug>/interact/`
  + ключ `interact[]` манифеста (`ok`/`static`). `ipywidgets==8.1.9` запнута (`tests/requirements-tests.txt:35`).
  Бюджеты проверяет `build.py --verify` (`_verify_interact`, `build.py:227-317`); превышение `svg_call_mb`
  автоматически переснимается PNG-парами (ENV-47) — это допустимо, не ослабление.
- **Ф.4 Ядро 06/07 под `test_AI_core_untouched.py`.** `CORE_KEYS = ["01".."08","П1","П2"]`
  (`test_AI_core_untouched.py:135`); 09 ∉ CORE_KEYS. Критерий 1 `_notebook_errors` (`:286-341`) требует
  «состав, порядок, id, тип, metadata, execution_count ячеек == базе»; добавление ячеек в 06/07 без записи —
  красное. Механизм — слой `PINNED_EDITS_*` с новыми ячейками (якорь `after`, sha256 `source`, счётчик `exec`;
  прецеденты ENV-58a — новая code-ячейка л02, ENV-67 — новая markdown «Источники»). `test_ENV67.py`
  (`ENV67-1`, `sources_cell` `:66-70`) требует: последняя ячейка каждой из 17 лекций — «## Источники»;
  слой ENV-67 требует «Источники» «сразу после якоря» (`_at_anchor`, `test_AI_core_untouched.py:1909-1911,2644`).
  ⇒ новые ячейки вставляются **до** заголовка «## Заключение»/«## 8. Выводы» (основное тело), чтобы
  «## Источники» осталась последней и на своём якоре.
- **Ф.5 `ALLOWED_RX`/`nb_allowed` уже разрешают ноутбуки 06/07/09.** `test_ENV01.py:482-483` (лекции 06 и
  01–05/07–09), `nb_allowed` (`:1018-1020`) — `0[1-9][^/]*/lecture` покрывает 06/07/09; `test_AI_core_untouched.py`
  уже в белом списке (`:579`). `test_ENV1_notebooks_byte_for_byte` (`:72-96`) сверяет сборку сайта с источником
  байт-в-байт — не запрещает правку ноутбуков.
- **Ф.6 Проверка «числа в markdown = вывод».** `tests/test_B05.py` — только `10. Futility-анализ/lecture.ipynb`
  (`:30-31`); `tests/test_Q29.py` — 5 файлов (`B05`(10), `B06b`, `B07a`(П7), `B10c`(13), `B10d`(16)). Для
  06/07/09 такого автотеста нет; правило ENV-3/`visual-design` §2.12 держится новым `test_VIS07.py` (VIS-20).
- **Ф.7 Архетипы не дают чужих цветов и вне-D3.** `course_viz/archetypes.py`: все 8 используют только
  `color(role)` (токены); `design_plane` (`:121-148`) — дискретный `ListedColormap([h0, target])` с 2–3 уровнями
  `contourf` (без градиента hex), `fig(kind)` даёт D3 {3,0; 2,0; 1,8; 1,0}. VIS-03 VIS-9 подтвердил: демо SVG —
  0 чужих цветов. ⇒ новые фигуры не меняют `foreign_color_figures`/`aspect_non_d3` пилота и корпуса.
- **Ф.8 Что меняется в отчёте/базах.** `viz-figures-baseline.json` (VIS-16) — только `violations` (кегль 0/0,
  цвета 76/126, aspect 151/339, дубли 13, абзац 0) — **не меняется** (новые фигуры чистые). `test_VIZ_figures.py`
  VIS-15 считает totals динамически (`manifest_totals`, `:1011-1016`) — правка не нужна, нужна пересборка отчёта.
  `viz-figures-pilot-baseline.json` — ре-бейзлайн счётчиков (`static_figures`/`static_svg`/`interact_sets`/
  `interact_svg_pairs`); ключи нарушений (foreign/aspect/kegel/dup/paragraph) не растут. `test_VIS06.py:404`
  `assert figures == 19` — литерал, ре-бейзлайн на фактическое.
- **Ф.9 `test_VIS03.py` (VIS-55/56/57) остаётся зелёным.** 24 манифеста (`MANIFESTS = 24`), 24 ноутбука,
  23 слага с фигурами — не меняются (06/07/09 уже с фигурами); `tool_sha256` не меняется (Ф.2).

## Требуемый результат

### Т.1. Решение по «слайдеру» и `interact.json`/`TOOL_FILES` (главное)
«Слайдер n» (07) и «переключаемая граница» (09) делаются **существующим механизмом `ipywidgets.interact`**
(предрасчитанные кадры ENV-21a): `ipywidgets==8.1.9` в пинах (Ф.3). Новая `interact`-ячейка **не требует
правки `figures/interact.json`** (сетка `grid=20` и ось выбираются автоматически; `overrides` не добавляются) —
значит **`TOOL_FILES` не трогается, `tool_sha256` 24 манифестов не меняется, каскадной перевыгонки 24 нет**.
Кадры снимаются перевыгонкой `figures/build.py --lesson 6/7/9`; бюджеты проверяет `--verify`; превышение
`svg_call_mb` (1,5 МБ/вызов) автоматически переснимается PNG-парами (ENV-47) — это допустимо и не ослабляет
проверку. Отдельный `interact.json`-набор или правка `interact.json` — **запрещены** (STALE 24).

### Т.2. Что добавляется в 06/07/09 (ячейки, архетипы, данные)
Новые ячейки — **дополнения** с устойчивыми id `l06-*`/`l07-*`/`l09-*` (задаются `metadata.id`; в 06 — и
top-level `id`, следуя конвенции занятия), вставляются **непрерывным блоком непосредственно перед** заголовком
«## Заключение» (06, 09) / «## 8. Выводы» (07), чтобы «## Источники» (ENV-67) осталась последней и на якоре (Ф.4).
Каждая фигура: code-ячейка считает готовые массивы и вызывает архетип (без `save_pair(save=…)`/`setup('dark')` —
пару снимает раннер); markdown-ячейка «Что показывает вывод» — с числами из вывода code-ячейки;
`title_takeaway`/`stamp_assumption` — через архетип. Расчёт — в ноутбуке (scipy.stats/numpy, уже импортированы).

- **06 (4–5 ячеек):** (а) md-вступление «Дизайн-плоскость n × MDE»; (б) code `l06-design-plane`: сетка мощности
  по n×MDE (нормальное приближение, переиспользуя `simulate_design`/`case` занятия) → `course_viz.archetypes.
  design_plane(n_grid, mde_grid, power_grid, point=(n_opt, mde_opt))`, заголовок-вывод + `stamp_assumption`;
  (в) md «Что показывает вывод» (точка дизайна n/MDE/мощность — числа из вывода); (г) code `l06-roi`: печать
  трёх чисел ROI «стандартный / оптимум / без теста» в ₽ (мотив 8, `narrative.md` §3); (д) md-таблица
  ROI-счётчика с этими числами. Мотив 8 «цена дизайна в деньгах» — **без архетипа** (таблица/абзац, новый
  архетип не выдумывается, `visual-design` §3 мотив 8).
- **07 (3–4 ячейки):** (а) md-вступление «Облако оценок и ошибка знака (S)»; (б) code `l07-s-cloud`
  (`interact(n=IntSlider(...))`): симуляция облака оценок (effect, se) при данном n, классификация значимых
  (`|effect|/se > z_α`) и S-ошибок (значимые с неверным знаком), печать долей; отрисовка `course_viz.archetypes.
  funnel(effect, se, contour=сигнатурный клин значимости)` — мотив 5 «отбор по значимости» → `funnel`
  (`visual-design` §3 мотив 5); (в) md «Что показывает вывод» (доля значимых, доля S-ошибок, минимум значимой
  — из печати вызова). Представление — effect×SE (воронка), **не** копия существующей статичной «фильтр
  значимости» (`34777e7daf50`, 1-D) — чтобы не дать дубль (Ф.8, dup 0).
- **09 (3–4 ячейки):** (а) md-вступление «Траектория статистики и граница остановки»; (б) code `l09-boundary`
  (`interact(method=Dropdown(['горизонталь','SPRT','OBF','anytime-valid']))`): одна траектория статистики + готовая
  граница для выбранного метода (границы уже считает 09: SPRT `-wL1R8qQluQs`, OBF `gen038`/`T2ArvFTq1WZA`,
  anytime `4xAzz9_sozIG`) → `course_viz.archetypes.trajectory_boundary(t, stat, boundary)` — мотив 4
  «граница и траектория» → `trajectory_boundary` (`visual-design` §3 мотив 4); (в) md «Что показывает вывод»
  (пересечение/экономия/FPR по методам — из печати вызова).

### Т.3. Перевыгонка 06/07/09 и свежесть (VIS-65)
Кодер запускает `python figures/build.py --lesson 6` (и 7, 9) в Docker `course-tests` (как VIS-02b) → новые
`manifest.json` (`figures[]`/`interact[]` с устойчивыми id, `notebook_sha256`/`cache_key` новые, `tool_sha256`
прежний), SVG/PNG-пары `<id>-light/-dark.svg`, `interact/<id>__…`, `run-outputs.json`. `tool_sha256` всех
24 манифестов == `_env_hashes(занятие)[2]` (Ф.2). `--verify` OK для трёх (нужен docker; без docker — skip).
`numbers.md` трёх занятий — дополняется записью о новых ячейках (числа из вывода).

### Т.4. Отчёт и базы (VIS-66/67)
`python -m pytest tests/test_VIZ_figures.py -m slow -q` пересобирает `reports/viz-figures.json` (новые totals
и fingerprint; детерминирован, VIS-46). `viz-figures-baseline.json` (VIS-16) **байт-равен** (нарушения не
растут). `viz-figures-pilot-baseline.json` — ре-бейзлайн счётчиков по фактическим числам отчёта (не руками);
ключи нарушений (foreign_color_figures 2/1/1, aspect_non_d3 5/4/6, kegel 0, dup 0, paragraph 0) **не растут**.
`figures/viz/preview.html` пересобирается `build_preview.py` (без правки генератора). `tests/test_VIS06.py`:
VIS-51 `assert figures == 19` → фактическое число пар; VIS-18 (равенство по счётчикам) — под новые числа;
VIS-53 (чужие цвета == 4 документированным) — без изменений.

### Т.5. Ядро 06/07 и сторож (VIS-66)
Новые ячейки 06/07 регистрируются в `tests/test_AI_core_untouched.py` новым слоем `PINNED_EDITS_VIS07`
(формат ENV-58a/ENV-67: каждая новая ячейка — {task, after, sha256 `source`, exec; якорь `after` — id ячейки,
после которой вставлен блок; соседние новые ячейки — якорь предыдущей новой}). `_notebook_errors` дополняется
проекцией `new_vis07` (как `new58a`/`new67`), плюс `_pinned_vis07_layer_errors` и негативные детекторы
(образец `test_neg_env58a_*`/`test_neg_env67_*`). Критерий 1 и `test_ENV67.py` остаются зелёными:
существующие ячейки 06/07 байт-в-байт, «## Источники» последняя и на якоре. 09 не требует слоя (∉ CORE_KEYS).

### Т.6. Инварианты VIS-19/20/21 + VIS-64…VIS-68
Новый `tests/test_VIS07.py`: VIS-19 (новые ячейки с устойчивыми id; существующие 06/07/09 байт-в-байт),
VIS-20 (числа в абзаце «что показывает вывод» == выводу названной code-ячейки по значению, через
`run-outputs.json`/Q11-помощник), VIS-21 (interact-кадры в бюджетах `interact.json` — `--verify`), VIS-64
(TOOL_FILES/`build.py`/`course_viz` не тронуты; `tool_sha256` 24 == источникам), VIS-65 (3 манифеста свежие),
VIS-66 (ядро 06/07: регистрация слоя, существующие байт-в-байт, «Источники» на месте), VIS-67 (отчёт/базы/
превью/тесты согласованы; нарушения не выросли), VIS-68 (границы диффа). Определения — §Инварианты.

### Т.7. Учётные файлы
`docs/PROGRESS.md`, статус `IMPROVEMENT-BACKLOG.md` — форман (DoD). ADR 0047/0042 не правятся (решение
«interact без правки interact.json» и «слой VIS07» фиксируются в PROGRESS/бэклоге и этой спеке; нового ADR нет).

## Критерии приёмки
1. `VIS-19`: в 06/07/09 добавлены только новые ячейки с устойчивыми id `lNN-*`; все существующие ячейки
   (и их `outputs`) байт-в-байт равны базе `027243d` (по JSON-ключам, не по «выглядит так же»).
2. `VIS-20`: каждое число в новых markdown-ячейках «Что показывает вывод» подтверждается выводом названной
   code-ячейки по значению (Q11-помощник / `run-outputs.json`); детектор — подмена числа → красный.
3. `VIS-21`: `figures/build.py --verify --lesson 6/7/9` OK (кадры уложились в бюджеты `interact.json`; без
   docker — skip); новых `interact.json`-override нет.
4. `VIS-64`: дифф задачи не трогает `TOOL_FILES`/`figures/build.py`/`course_viz/**`; `tool_sha256` всех 24
   манифестов == `_env_hashes(занятие)[2]`; `test_VIS01`/`test_VIS02b`/`test_VIS03` зелёные без правок.
5. `VIS-65`: 3 пилотных манифеста свежие (`notebook_sha256` == sha256 новых ноутбуков (ENV-1),
   `tool_sha256`/`requirements_sha256` == источникам); 24 манифеста, 24 ноутбука, 23 слага — как прежде.
6. `VIS-66`: `test_AI_core_untouched.py` (критерий 1 + слой VIS07 + детекторы) и `test_ENV67.py` зелёные;
   существующие ячейки 06/07 байт-в-байт; «## Источники» последняя и на якоре.
7. `VIS-67`: `reports/viz-figures.json` пересобран (fingerprint == пересчёту); `viz-figures-baseline.json`
   байт-равен; `viz-figures-pilot-baseline.json` — счётчики по факту, нарушения не выросли; `preview.html`
   содержит пары всех SVG-фигур пилота (новое число); `test_VIS06.py` зелёный с обновлёнными литералами.
8. `VIS-68`: дифф `START..<закрывающий VIS-07>` ⊆ «Разрешённые пути», путей из «Не входит» нет.
9. Быстрый набор зелёный (`test_VIS07.py`, `test_VIS06.py`, `test_VIZ_figures.py`, `test_VIS03.py`,
   `test_VIS01.py`, `test_VIS02b.py`, `test_ENV01.py`, `test_ENV67.py`, `test_AI_core_untouched.py`,
   `test_B05.py`, `test_Q29.py`, `test_Q32.py`); slow-пересборка отчёта детерминирована;
   `site/build_site.py` rc 0; `design/build_tokens.py --check` rc 0.
10. Коммит один, сообщение `VIS-07: …`; `docs/PROGRESS.md`/бэклог — форман.

## Инварианты для тестов
Нумерация: `VIS-19`/`VIS-20`/`VIS-21` — из бэклога VIS-07; новые — `VIS-64…VIS-68` (первый свободный;
`VIS-1…63` заняты — подтверждено grep).

- **VIS-19** — новые ячейки с устойчивыми id, существующие не тронуты: у каждой новой ячейки 06/07/09
  `metadata.id` (и `id` в 06) начинается с `l0{6,7,9}-`; все ячейки, которых нет в базе `027243d`, — ровно
  перечисленный в спеке список; прочие ячейки (по `source`/`outputs`/`cell_type`/`metadata`) равны базе.
  Структурный (fast, два JSON) + детектор (изменить существующую ячейку → красный).
- **VIS-20** — числа в абзаце «что показывает вывод» == выводу названной code-ячейки по значению (Q11-помощник
  `num_explained`, допуск по последнему знаку, явный список производных); источник — `figures/<slug>/run-outputs.json`
  (`cell_id → outputs`) или повторный прогон ячейки. Контентный (fast по `run-outputs.json`; детектор — подмена).
- **VIS-21** — interact-кадры в бюджетах: `figures/build.py --verify --lesson 6/7/9` (нужен docker; без docker —
  skip, как `test_VIS28`/`test_VIS02b`); в `figures/interact.json` нет новых `overrides` (дифф == []);
  каждый новый `interact[]` манифеста имеет статус `ok`/`static` закрытого множества и сетку ≤ `grid`. Исполняемость.
- **VIS-64** — граница инструмента: дифф `START..<закрывающий>` не содержит ни одного `TOOL_FILES`-файла,
  `figures/build.py`, `figures/restyle_gif.py`, `figures/fix_dark_svg.py`, `figures/viz/build_preview.py`, ни
  `course_viz/`; `tool_sha256` всех 24 манифестов == `_env_hashes(занятие)[2]`. Структурный (fast) + детектор.
- **VIS-65** — свежесть пилотных манифестов: у `figures/{l06,l07,l09}/manifest.json` `tool_sha256`/`notebook_sha256`/
  `requirements_sha256` == источникам; `notebook_sha256` == sha256 ноутбука (ENV-1); `cache_key` сходится;
  `--verify` OK для трёх (или skip). Структурный + исполняемость.
- **VIS-66** — ядро 06/07 и «Источники»: `test_AI_core_untouched.py::test_…` (критерий 1) зелёный, слой
  `PINNED_EDITS_VIS07` регистрирует ровно новые ячейки 06/07 (якорь `after`, sha256, exec; детектор — сдвинуть/
  удалить новую ячейку → красный); существующие ячейки 06/07 байт-в-байт; `test_ENV67.py` зелёный («Источники»
  последняя и на якоре). Контентный (fast) + детекторы.
- **VIS-67** — отчёт/базы/превью согласованы: `reports/viz-figures.json` пересобран (fingerprint == пересчёту по
  24 манифестам, VIS-46); `viz-figures-baseline.json` байт-равен базе `027243d` (нарушения не выросли);
  `viz-figures-pilot-baseline.json` — ключи нарушений (foreign_color_figures 2/1/1, aspect_non_d3 5/4/6, kegel 0,
  dup 0, paragraph 0) ≤ прежним, счётчики == отчёту; `preview.html` содержит light+dark пары всех SVG-фигур трёх
  манифестов; `test_VIS06.py` зелёный. Структурный/контентный (fast, два JSON + HTML).
- **VIS-68** — границы: дифф `START..<закрывающий VIS-07>` ⊆ «Разрешённые пути», путей из «Не входит» нет;
  детекторы списков + синтетической истории (по образцу `test_VIS06.py::test_inv_vis54_*`). Структурный (fast).

## Математическая корректность
Математику курса задача не меняет (stats-review): новые ячейки переиспользуют уже корректные расчёты занятий
(06 — мощность/ROI из `simulate_design`/`evaluate_design`; 07 — Type S/M через λ=|θ|/SE и фильтр значимости;
09 — границы SPRT/OBF/anytime из существующих ячеек) и передают **готовые** массивы в `course_viz`, который
не считает статистику (VIS-11). Требования к новым числам: (1) каждое число в markdown получено печатью
code-ячейки (VIS-20, допуск по последнему знаку); (2) каждая симуляция — с оговоркой «в этом прогоне, при таком
генераторе»/`stamp_assumption`, фиксированным сидом (константа `SEED = 2026`, ADR 0036 D5) и указанием числа
повторов; (3) обозначения — по словарю `stats-review` §6 (λ для |θ|/SE, не переиспользовать иначе; α/β/n/SE —
в их смыслах); (4) «переключаемая граница» 09 — сравнение, а не утверждение «метод X всегда лучше»: числа
(FWER/мощность/экономия) — из печати ячейки. Вычислительные величины, которые задача использует: aspect
`viewBox_width/viewBox_height` (цели D3 ±0,1), кегль `max font-size × 900/viewBox_width ≥ 13` (VIS-6),
«чужой цвет» — точное сравнение hex (VIS-05), `tool_sha256`/`_env_hashes` — как в `figures/build.py`.

## План изменений
1. Кодер: новые ячейки 06/07/09 (Т.2) — правка ноутбуков JSON-моделью, только дополнения; `figures/build.py
   --lesson 6/7/9` (Docker) → манифесты/SVG/interact/`run-outputs.json`; `numbers.md` трёх занятий.
2. Кодер: слой `PINNED_EDITS_VIS07` в `tests/test_AI_core_untouched.py` (Т.5); пересборка
   `reports/viz-figures.json` (slow); ре-бейзлайн `viz-figures-pilot-baseline.json` и `test_VIS06.py`
   (VIS-51/18); пересборка `figures/viz/preview.html`; `tests/test_VIS07.py` (VIS-19/20/21/64…68);
   `tests/test_ENV01.py` ALLOWED_RX; `tests/README.md`.
3. Тестер: VIS-19/20/21/64…68 + детекторы (мутант числа, мутант существующей ячейки, мутант ядра, мутант
   бюджета, синтетические git-границы); регресс `test_VIS06`/`test_VIZ_figures`/`test_VIS03`/`test_VIS01`/
   `test_VIS02b`/`test_ENV01`/`test_ENV67`/`test_AI_core_untouched`/`test_B05`/`test_Q29`/`test_Q32`;
   `site/build_site.py` rc 0; `design/build_tokens.py --check` rc 0; slow-пересборка отчёта.
4. Ревьюер: PASS по критериям приёмки (не «тесты зелёные»). Один коммит `VIS-07: …`; форман — PROGRESS/бэклог.

## Риски и как их снять
- **Главный: `TOOL_FILES`/`interact.json`.** Снят Т.1/Ф.2/Ф.3: новые `interact`-ячейки не правят
  `interact.json` (сетка `grid=20` и ось — автоматически); `overrides` не добавляются; `tool_sha256` не меняется.
  Правка `interact.json` (новый override) — запрещена границей VIS-68.
- **Ядро 06/07 (`test_AI_core_untouched.py`).** Снят Т.5/Ф.4: новые ячейки регистрируются слоем
  `PINNED_EDITS_VIS07` (прецеденты ENV-58a/ENV-67); вставка до «## Заключение»/«## 8. Выводы» держит
  «## Источники» последней и на якоре (`test_ENV67.py`). Без слоя критерий 1 красный — это не «подгонка теста»,
  а штатная регистрация дополнения (ADR 0042).
- **Дубль «статика + interact» (07).** Новое «облако оценок» 07 (effect×SE, `funnel`) может текстово пересечься
  со статичной `34777e7daf50` (1-D «фильтр значимости») → dup > 0 → VIS-16/VIS-18 красные. Снят: представление
  выбирается отличным (воронка effect×SE со сигнатурным клином), тестер сверяет `duplicate_static_interact == 0`
  по отчёту; если дубль всё же есть — кодер меняет подписи/оси, а не добавляет исключение.
- **Числа в новых markdown.** Автотеста «числа = вывод» для 06/07/09 нет (Ф.6), но правило держит VIS-20
  (`run-outputs.json`/Q11-помощник); числа набраны руками — дефект, не ре-бейзлайн.
- **Ре-бейзлайн счётчиков.** `viz-figures-pilot-baseline.json` и `test_VIS06.py:404` меняются на **фактические**
  числа из пересобранного отчёта (не руками); ключи нарушений не растут. `viz-figures-baseline.json` байт-равен —
  любое новое нарушение цвета/aspect/абзаца/дубля — баг, не ре-бейзлайн.
- **Перевыгонка трёх занятий (время/детерминизм).** ~несколько минут в Docker (VIS-02b: 24 занятия ≈ 50 мин);
  детерминизм — `SEED` фиксирован, `numbers.md` фиксирует прогон; `--verify` подтверждает бюджеты.
- **Превью и `test_VIS06`.** `build_preview.py` не меняется (читает манифесты); `preview.html` пересобирается;
  `test_VIS06.py` VIS-51/18 ре-бейзлайнится, VIS-53 (чужие цвета == 4) не меняется — новые фигуры чистые (Ф.7).

## Круг 2 (2026-12-18) — ре-бейзлайн ENV-67

### Причина
VIS-07 (круг 1, коммит `11c6176`) добавил ячейки в 06/07/09 (06 — 5, 07 — 3, 09 — 3; вставлены до
«## Источники», которая осталась последней и на своём якоре). Полный быстрый набор дал **3 failed** — только
`tests/test_ENV67.py::test_env67_commit_adds_only_sources_cell[06]`, `[07]`, `[09]` (см. `reports/coder-VIS-07.md`,
«Расхождения», п. 2). Причина: тест читает `before` из родителя коммита ENV-67 (`git show {sha}^:{rel}`,
`tests/test_ENV67.py:153-154`), а `after` — **с текущего диска** (`after = nb(path)`, стр. 155), и требует
`len(after["cells"]) == len(before["cells"]) + 1` и `after["cells"][:-1] == before["cells"]` (стр. 165). После
VIS-07 число ячеек на диске 06/07/09 больше, чем «коммит ENV-67 + 1»: `86 == 80 + 1` (06), `53 == 49 + 1` (07),
`54 == 50 + 1` (09) — на диске 86/53/54 ячеек против 81/50/51 в коммите ENV-67 `cb98712` (замерено `git show`).
`tests/test_ENV67.py` не входит в «Разрешённые пути» круга 1, поэтому круг 1 его не правил — это не дефект
кодера, а ре-бейзлайн.

### Решение
В `test_env67_commit_adds_only_sources_cell` и `before`, и `after` читать **из git-объектов** (`git show
{sha}^:{rel}` и `git show {sha}:{rel}`), а не с диска: строку 155 `after = nb(path)` заменить на git-чтение
(`after = _git_nb(sha, path)` или эквивалент `git show {sha}:{rel}`; `before` — аналогично через помощника).
Все проверки сохраняются **без ослабления**: `len(after)==len(before)+1`, `after["cells"][:-1]==before["cells"]`,
`id == lNN-sources` (и `metadata.id`), отсутствие `outputs`/`execution_count`, равенство ключей/метаданных
ноутбука, `sources_cell(before) is None`. Ветка `l03` (`gen067`) — логика без изменений: диск l03 == коммит
ENV-67 (71 ячейка, не менялся после ENV-67), поэтому обе формы `after` дают одинаковый результат. Другие тесты
`test_ENV67.py` (`test_env67_sources_section_present_and_from_readme`, `test_env67_link_counts_match_readme`,
`test_env67_detectors`) **не менять**: они читают текущий диск и проверяют, что «## Источники» последняя и
корректна, — VIS-07 вставил ячейки до неё, они зелёные. Вспомогательный `nb(rel)` остаётся (используется
другими тестами). Это ре-бейзлайн без ослабления: проверяется историческое событие ENV-67, и последующие
задачи (VIS-07, VIS-08, …) его больше не ломают.

### Разрешённые пути круга 2 (расширение)
`^tests/test_ENV67\.py$`, `^tests/test_VIS07\.py$` (инвариант VIS-69 + `ALLOWED_RX` границы),
`^reports/(coder|tester|reviewer)-VIS-07\.md$`, `^reports/cycles/VIS-07-.*\.json$`; всё остальное — как в VIS-07.
`^tests/test_ENV67\.py$` **уже** в белом списке `test_ENV01.py` (`ALLOWED_RX`, стр. 811) — правка `test_ENV01.py`
не нужна; `^specs/VIS-07\.md$` тоже уже есть (стр. 1000). В `tests/test_VIS07.py` граничный `ALLOWED_RX` (VIS-68)
и детектор списков дополняются `^tests/test_ENV67\.py$`; диапазон диффа VIS-68 охватывает и круг 2 (закрывающий
коммит VIS-07 ре-бейзлайнится на последний коммит VIS-07, чтобы дифф `d2246fe..<закрывающий круга 2>` включал
`tests/test_ENV67.py` и был ⊆ разрешённых путей).

### Инвариант VIS-69 (новый; VIS-64…68 заняты, VIS-69 свободен)
`test_env67_commit_adds_only_sources_cell` читает `after` из коммита ENV-67 (git), а не с диска; тест зелёный при
том, что на 06/07/09 диск длиннее коммита ENV-67 (86/53/54 против 81/50/51). Детекторы: (1) статически — тело
теста не присваивает `after = nb(path)` (после круга 2 `after` — из git) и содержит проверку
`len(after["cells"]) == len(before["cells"]) + 1`; (2) поведенчески — вариант с `after = nb(path)` на 06/07/09
красный (диск ≠ коммит ENV-67), а git-вариант зелёный; (3) мутант, убирающий «ровно +1» (или
`sources_cell(before) is None`), — красный. Размещение — в `tests/test_VIS07.py` (тест с ID `VIS-69` в имени;
проверяемый объект — `tests/test_ENV67.py`).

### Отсутствие конфликта с существующими проверками
`tests/test_VIS07.py` уже содержит `test_inv_vis66_core_layer_and_sources_anchor`, который проверяет ENV-67 «на
дереве» (`env67.sources_errors` для 06/07 и `_at_anchor` для `l06/l07-sources`): это проверки текущего состояния
(«Источники» последняя и на якоре), они остаются зелёными после круга 2 и не конфликтуют с VIS-69 (который
проверяет историческое событие через git).

### Тесты для тестера после круга 2
`tests/test_ENV67.py`, `tests/test_VIS07.py`, `tests/test_AI_core_untouched.py`, `tests/test_VIS06.py`,
`tests/test_ENV01.py`, `tests/test_VIS01.py` — быстрый набор (`-m "not slow"`); регресс остального быстрого
набора — как в VIS-07 Т.6/критерий 9 (те же 12 файлов).

## Что НЕ делается
- Не правятся `TOOL_FILES`, `figures/build.py`, `figures/{restyle,restyle_gif,fix_dark_svg,palette}.py`,
  `figures/rc/*`, `figures/style/*`, `figures/heavy.json`, `figures/interact.json`, `figures/timeouts.json`,
  `tests/exec_helpers.py`, `course_viz/**`, `figures/viz/build_preview.py`.
- Не меняются существующие ячейки 06/07/09 (только новые дополнения); ядро 07 — байт-в-байт.
- Не меняются `design/**`, `env/**`, `site/**`, ADR (в т.ч. 0047/0042), `tests/fixtures/viz-figures-baseline.json`,
  `tests/test_VIZ_figures.py`, `tests/test_VIS01.py`, `tests/test_VIS02b.py`, `tests/test_VIS03.py`,
  ядра 03/12/15 и П1–П2.
- Не вводится новый архетип (мотив 8 «цена дизайна» — таблица/абзац) и новые зависимости (используются
  уже запнутые scipy/numpy/pandas/seaborn/ipywidgets).
- Не правится `interact.json` (никаких `overrides`).

## Документация
- `docs/PROGRESS.md` (форман): VIS-07 done — объясняющие ячейки 06/07/09 на `course_viz` (06 — design_plane +
  ROI-счётчик; 07 — облако оценок с фильтром p<0.05 и S-зоной через `funnel` + слайдер n; 09 — траектория с
  переключаемой границей через `trajectory_boundary`), слайдер — существующим `interact` без правки
  `interact.json`/`TOOL_FILES`; перевыгонка трёх занятий; слой `PINNED_EDITS_VIS07` в стороже ядра.
- `IMPROVEMENT-BACKLOG.md` (форман): статус VIS-07; пометка о решении «interact без правки interact.json»
  (расхождение с предпосылкой «новые interact = правка interact.json» снято фактом Ф.3).
- `tests/README.md` — `test_VIS07.py` (+ строка про слой `PINNED_EDITS_VIS07` и ре-бейзлайн пилота).

## Открытые вопросы
Технические, не блокеры: (1) точное число кадров новых `interact` (07 — IntSlider grid 20 → 20 кадров + ref;
09 — Dropdown 4 варианта → 4 кадра + ref) и PNG/SVG-разрешение (авто по `svg_call_mb`) — кодер измеряет,
тестер сверяет с `--verify`; (2) точная сигнатура/данные `funnel`-контура 07 (сигнатурный клин `|effect|=z_α·SE`)
— кодер фиксирует, тестер сверяет мотив 5; (3) якоря `after` блока новых ячеек (первая — id ячейки перед
заголовком заключения, далее — id предыдущей новой) — кодер фиксирует в `PINNED_EDITS_VIS07`.
