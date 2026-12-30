> **Отменено ADR 0061** (P1-06: презентационный слой удалён).

# VIS-08b: раскатка дизайн-системы — пакет 08/10/11/13 и ядро 12

## Зачем
VIS-08a закрыл первый пакет раскатки (01/02/04/05) и отладил механику: снятие дублей ENV-179, GIF → кадры
(пара тем PNG), base64 → `assets/`, перекраска D4, перевыгонка, слой `PINNED_EDITS_*`, ре-бейзлайн стражей.
VIS-08b — второй пакет декомпозиции (`specs/VIS-08.md` §1): не-ядровые лекции **08, 10, 11, 13** и **хвост —
ядро 12** (12 — лекция, ядро по CLAUDE.md §3.7: только дополнения/разгрузка, существующие ячейки
байт-в-байт). Для 08/10/11/13 — `interact`-ячейки переводятся на архетипы **только там, где есть мотив из
12** (`visual-design` §3): у 08, 10, 11, 13 мотивы вне 12 (граф, heatmap, switchback, байес) — архетипа нет,
ячейки **не конвертируются**; у 12 пять `interact` — ядро, они **не переписываются** ни при каком мотиве.
Работа пакета: снять подтверждённые дубли (08, 11 — метод A; 13 — B2), вынести GIF 10 и base64 11,
перекрасить чужие цвета в 08/10/11 (13 — ноль чужих фигур), добавить в 12 **новые** ячейки-архетипы
(`aa_barometer`, `power_curve`), перевыгнать 08/10/11/12/13, пересобрать отчёт/превью и ре-бейзлайнить
стражи **точными равенствами факту**. Ядро 12: снятие дублей/перекраска существующих фигур/конвертация
`interact` невозможны без правки существующих ячеек — они остаются; это фиксируется честно.

## Статус и зависимости
- **Статус:** todo → in progress. **Зависит от** VIS-03, VIS-04, VIS-05, VIS-06, VIS-07 (закрыты), VIS-08a
  (закрыт, коммит `9cd68b7`), VIS-09c (закрыт — `metadata.slideshow` 02/16, VIS-08b его не трогает),
  VIS-10 (закрыт), VIS-13 (закрыт — ре-бейзлайн ENV-58/VIS-09c после VIS-08a).
- **База границ диффа:** закрывающий коммит VIS-08a `ad3ad99` (= HEAD при написании спеки); старт диффа — коммит
  спеки `specs/VIS-08b.md` (первое изменение по задаче). Закрывающий коммит VIS-08b фиксируется константой
  `VIS08B_CLOSING` после реализации (прецедент `VIS08A_CLOSING = 9cd68b7` в `tests/test_VIS08a.py:51`).
- **ADR 0047 не правится** (`design/tokens.json`, `figures/palette.py`, `course_viz/**`,
  `figures/{runner,restyle,restyle_gif,fix_dark_svg,build,palette}.py`, `figures/rc/*`, `figures/style/*`,
  `figures/heavy.json`, `figures/interact.json`, `figures/timeouts.json`, `tests/exec_helpers.py` — не правятся;
  `TOOL_FILES` — `tests/test_VIS06.py:59-69`, `figures/build.py:37-47`; `tool_sha256` 24 манифестов =
  `25a05e1e…1cfa`). `metadata.slideshow` (VIS-09b/c) не меняется; ENV-59 (перевыпуск экспорта читателя) — вне
  задачи, как в VIS-08a.

## Границы

### Входит (VIS-08b)
1. `specs/VIS-08b.md`, отчёты `reports/{coder,tester,reviewer}-VIS-08b.md`, `reports/cycles/VIS-08b-*.json`.
2. Ноутбуки `1. Дизайн и анализ экспериментов/{08,10,11,12,13}*/lecture.ipynb` — ровно правки Т.2–Т.6:
   - 08: снятие статичной фигуры-дубля `XUiwjxHrsb2c` (с сохранением нужных другим ячейкам определений),
     перекраска D4 (общая рисующая ячейка `1SJ03tGlgZvo`, `gen102`, `gen105`);
   - 10: GIF `assets/l10_recursion.gif` → кадр-пара PNG того же механизма, что VIS-08a; перекраска D4
     (код с чужими hex: `code-002-plot`, `b14-plot`, `l10-recursion-steps`, `code-025`);
   - 11: base64 ×2 → `assets/l11_*.png`; снятие статичной фигуры-дубля `gen008` (определения `market_hour`/
     `interference_experiment` и таблицу чисел сохранить); перекраска D4 `gen026` (`#D9D9D5`);
   - 13: снятие статичных фигур «статичных версий» prior/posterior (`gen011` №2 и `gen013`) — дубль B2
     `gen015↔gen011`; перенос определений `beta_update`/`plot_beta_update`/`month1` в `gen013`; markdown
     без ссылок на снятые «статичные версии»;
   - 12 (ядро): **только** новые ячейки-архетипы (Т.6), существующие ячейки байт-в-байт.
3. `1. Дизайн и анализ экспериментов/{08,10,11,12,13}*/assets/**` — новые файлы: кадры l10
   (`l10_recursion.png` + `-light.png`/`-dark.png`), иллюстрации l11 (`l11_*.png`).
4. `figures/{l08,l10,l11,l12,l13}/**` — перевыгонка пяти занятий: `manifest.json`, SVG/PNG-пары, `interact/`,
   `run-outputs.json`, `numbers.md`; удаление осиротевших файлов фигур снятых фигур (VIS-108).
5. `figures/viz/build_preview.py`, `figures/viz/preview.html` — расширение превью на 08/10/11/12/13.
6. `reports/viz-figures.json` — пересборка (`slow`).
7. `tests/test_VIS08b.py` (новый) — инварианты VIS-109…VIS-119.
8. `tests/test_AI_core_untouched.py` — новый слой `PINNED_EDITS_VIS08B` (для 08: правки/снятие фигуры) и его
   негативные детекторы.
9. `tests/test_ENV01.py` — `ALLOWED_RX` (5 строк, ниже).
10. `tests/README.md` — строка про `test_VIS08b.py`, ре-бейзлайны и слой.
11. Ре-бейзлайн стражей (точное равенство факту, без ослабления): `tests/test_V1.py`, `tests/test_VIS06.py`,
    `tests/test_VIS08a.py`, `tests/test_VIS09b.py`, `tests/test_VIS09c.py`, `tests/test_VIS13.py`,
    `tests/test_ENV13.py`, `tests/test_ENV31.py`, `tests/test_ENV46.py`, `tests/test_ENV58.py`;
    `tests/test_VIZ_figures.py` — правка не требуется (totals динамические), разрешена.
12. `figures/viz/preview.html` пересобирается `build_preview.py`.

### Не входит (VIS-08b; тело граничного теста VIS-119)
- `TOOL_FILES` (`figures/runner.py`, `restyle.py`, `palette.py`, `rc/matplotlibrc`, `style/dark.mplstyle`,
  `heavy.json`, `interact.json`, `timeouts.json`, `tests/exec_helpers.py`), `figures/build.py`,
  `figures/{restyle_gif,fix_dark_svg}.py`, `figures/viz/demo.ipynb`.
- `course_viz/**`, `design/**`, `env/**`, `site/**`, `docs/decisions/**` (все ADR), `README.md`.
- Занятия вне пакета: 01–07, 09, 14–17, П1–П7; `metadata.slideshow` (02/16) — не меняется (VIS-118);
  существующие ячейки 12 — байт-в-байт (VIS-114/VIS-118).
- `tests/fixtures/viz-figures-baseline.json` и `tests/fixtures/viz-figures-pilot-baseline.json` (байт-равны),
  `tests/test_VIS01.py`, `tests/test_VIS02b.py`, `tests/test_VIS03.py`, `tests/test_VIS04.py`,
  `tests/test_VIS07.py`, `tests/test_VIS11.py`, `tests/test_ENV09.py`, `tests/test_ENV21.py`,
  `tests/test_ENV67.py`, `tests/test_ENV68.py`, `tests/test_ENV58b.py`, `tests/test_ENV29c.py`,
  `tests/test_B05.py`, `tests/test_Q29.py`, `tests/test_ENV17.py`, `tests/test_V13.py`, `tests/test_V2.py`,
  `tests/test_Q12.py`, `tests/test_B13h.py`, `tests/test_B10c.py`, `tests/test_B10b.py`, `tests/test_V7.py`,
  `tests/test_V4.py`, `tests/test_B14a.py`, `tests/test_B14b.py`, `tests/test_B15c.py`, `tests/test_ENV48.py`,
  `tests/test_ENV50.py`, `tests/test_Q31.py`, `tests/test_VIS08b.py`-границы вне списка — не правятся.
- `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md` — только форман.

### Разрешённые пути изменений (тело граничного теста VIS-119)
`^specs/VIS-08b\.md$`, `^tests/test_VIS08b\.py$`, `^tests/README\.md$`, `^tests/test_ENV01\.py$`,
`^tests/test_AI_core_untouched\.py$`, `^tests/test_VIS08a\.py$`, `^tests/test_VIS06\.py$`,
`^tests/test_VIS09b\.py$`, `^tests/test_VIS09c\.py$`, `^tests/test_VIS13\.py$`, `^tests/test_V1\.py$`,
`^tests/test_VIZ_figures\.py$`, `^tests/test_ENV13\.py$`, `^tests/test_ENV31\.py$`,
`^tests/test_ENV46\.py$`, `^tests/test_ENV58\.py$`,
`^1\. Дизайн и анализ экспериментов/(08|10|11|12|13)[^/]*/lecture\.ipynb$`,
`^1\. Дизайн и анализ экспериментов/(08|10|11|12|13)[^/]*/assets/[^/]*\.(?:png|jpe?g|webp|gif)$`,
`^figures/(l08|l10|l11|l12|l13)/`, `^figures/viz/build_preview\.py$`, `^figures/viz/preview\.html$`,
`^reports/viz-figures\.json$`, `^reports/(coder|tester|reviewer)-VIS-08b\.md$`,
`^reports/cycles/VIS-08b-.*\.json$`; `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md` — только форман.

### Точные строки `ALLOWED_RX` для `tests/test_ENV01.py`
Ноутбуки 08/10–13 покрыты `nb_allowed` (`tests/test_ENV01.py:1075-1077`: `0[1-9]…/lecture`, `1[0-7]…/lecture`);
`figures/` — `^figures/` (стр. 477); `reports/viz-figures.json` (стр. 973); `tests/README.md`, `test_V1.py`,
`test_VIZ_figures.py`, `test_VIS06.py`, `test_AI_core_untouched.py`, `test_ENV01.py`, `test_ENV21.py` и все
правимые стражи (`test_VIS08a/09b/09c/13`, `test_ENV13/31/46/58`) — строками выше (`test_ENV46/13/31/58` —
стр. 528/546/601/856). Новых — **пять**:
```python
# VIS-08b (раскатка, пакет 08/10/11/13 + ядро 12: снятие дублей, GIF→кадры, base64→assets,
# перекраска D4, новые ячейки-архетипы 12, перевыгонка; ноутбуки 08/10/11/12/13, figures/,
# тесты-стражи — строками выше); новые файлы assets/ пакета — отдельной строкой ниже.
r"^specs/VIS-08b\.md$",
r"^tests/test_VIS08b\.py$",
r"^reports/(coder|tester|reviewer)-VIS-08b\.md$",
r"^reports/cycles/VIS-08b-.*\.json$",
r"^1\. Дизайн и анализ экспериментов/(08|10|11|12|13)[^/]*/assets/[^/]*\.(?:png|jpe?g|webp|gif)$",
```

## Факты разведки (числа — из кода/файлов, с указанием места)

- **Ф.1 Структура пакета** (`json.loads` по ноутбукам; `reviews/visual-style/inventory.md:18-23`):
  08 — 134 ячейки (114 md + 20 code, nbformat 4.5), 10 — 72 (40+32, 4.5), 11 — 37 (29+8, 4.0), 12 — 72
  (42+30, 4.5), 13 — 80 (56+24, 4.0). Последняя ячейка каждого — markdown «## Источники»
  (`l08-sources`, `l10-sources`, `l11-sources`, `l12-sources`, `l13-sources`). `metadata.slideshow` —
  **0** пометок в каждом из пяти (оба/16 marked — вне пакета). `assets/` есть только у 10
  (`l10_conv.png`, `l10_init.png`, `l10_trunc.png`, `l10_recursion.gif`, `l10_recursion-light.gif`,
  `l10_recursion-dark.gif`, `make_figures.py`), у 08/11/12/13 — нет.
- **Ф.2 `interact` пакета (12 ячеек: 7 в 08/10/11/13 + 5 в 12).** По манифестам
  (`figures/lNN/manifest.json`): 08 — `gen069` (scheme:Dropdown, 5 SVG-кадров, `graph_demo`) и `gen105`
  (k:IntSlider, 6 SVG-кадров, `augmented_demo`); 10 — `Av2rA3xrM_tL` (theta:FloatSlider, plotly, 20),
  `8b4ToC1BUr4u` (z_t:FloatSlider, plotly, 20), `code-035` (K:IntSlider, plotly, 20); 11 — `gen011`
  (supply:IntSlider, 15 SVG-кадров, `interference_demo`); 13 — `gen015` (prior_mean:FloatSlider, PNG, 19);
  12 — `gen009` (icc:FloatSlider+ m, PNG, 20), `gen015` (icc:FloatSlider, SVG, 20), `gen022`
  (r:FloatSlider, SVG, 20), `gen042` (gamma:FloatSlider, SVG, 20), `gen052` (effect+leak, SVG, 20).
  Карта мотивов (`specs/VIS-08.md` §1.1, стр. 84): мотивы 08 (граф), 10 (heatmap), 11 (switchback),
  13 (байес) — **вне 12 мотивов → архетипа нет → не конвертируются**; 12 `gen009`/`gen015` (icc) —
  `aa_barometer`/`power_curve` по мотивам 6/7, но 12 — ядро, существующие ячейки не переписываются.
  ⇒ **конвертаций `interact` в VIS-08b нет; AST-раскладка 35 не меняется** (`tests/test_ENV21.py:65-67,372`:
  `08:2, 10:3, 11:1, 12:5, 13:1`). `figures/interact.json` (`grid 20`, `overrides []`) не правится.
- **Ф.3 Дубли пакета** (`reports/viz-figures.json`, поля `lessons.*.duplicate_static_interact`,
  `violations.duplicate_static_interact`, `diagnostics.duplicate_b2`):
  метод A: 08 — `gen069 ↔ XUiwjxHrsb2c` (J 0.50), 11 — `gen011 ↔ gen008` (J 0.64), 13/10 — 0;
  корпус сейчас **9** (l08 1, l11 1, l12 4, l15 2, l16 1). B2: 13 — `gen015 ↔ gen011` (J 0.722,
  `duplicate: true`); 12 — `gen009 ↔ gen013` (J 0.474, `duplicate: true`, **ядро — остаётся**);
  10 — три записи `duplicate: false` (J ≤ 0.058). l12 метод A ×4 (`gen015↔gen017`, `gen022↔gen024`,
  `gen042↔gen044`, `gen052↔gen054`, J 1.00) — ядро, остаются.
  Зависимости при снятии: 08 `gen069` использует `gate_G_eps`/`epsilon`, определённые в `XUiwjxHrsb2c`;
  11 `gen011` вызывает `interference_experiment` из `gen008`; 13 `gen013`/`gen015` используют
  `beta_update`/`plot_beta_update`/`month1` из `gen011`.
- **Ф.4 GIF пакета (1).** 10: markdown-ссылка `![Анимация рекурсии: отсечение и свёртка по взглядам](assets/l10_recursion.gif)`
  в ячейке `6_EN73xFVmBi` (индекс 32); `assets/l10_recursion{-light,-dark}.gif` и генератор
  `assets/make_figures.py` — на диске. Других `.gif` в markdown 08/10/11/12/13 нет. Страж `test_ENV46.py:42-43`
  перечисляет 7 GIF (включая l10) и требует по ссылке на каждый; после VIS-08a ссылки 01/02/04 уже сняты
  (GIF-файлы оставлены) → **страж уже красный** (см. Ф.10). `test_ENV13.py:145-165` (ENV-83) для не-gif
  ссылок требует `pair is None`, но `env/build.py:872-876` даёт пару и PNG-кадрам VIS-08a → **тоже уже красный**.
- **Ф.5 base64 пакета (2).** 11: ячейки `1noomfmlV61j` (data:image/png, ~1.23 МБ source, «Схема
  геохроносплитования…») и `B_YHilqHAxoX` (data:image/png, ~0.33 МБ source, «Сравнение A/B-теста и
  switchback…») (`inventory.md:399-400`; `json.loads` по ноутбуку). В 08/10/12/13 base64 нет.
- **Ф.6 Чужие цвета пакета** (`reports/viz-figures.json`):
  08 — **7** статичных фигур (`foreign_colors: ["#e4e4e0"]`): `Y1zw5LXDk46D`, `gen042`,
  `1LG56Kw_mIZq`, `f3H3PL65mlmG`, `gen058`, `IVjyDivJnJeg`, `XUiwjxHrsb2c`; `foreign_color_interact: 0`.
  Источник hex: `1SJ03tGlgZvo` (`#E4E4E0` — общая рисующая ячейка), `gen102` (`#ECECE8`), `gen105`
  (`#DD8452`, `#ECECE8`). 10 — **3** статичных фигуры (все `l10-recursion-steps`, 3 SVG), `foreign_colors`:
  `["#1b9e77","#21918c","#28ae80","#2c728e","#3b528b","#440154","#472d7b","#5ec962","#addc30","#d95f02"]`;
  `foreign_color_interact: 0` (plotly-кадры не SVG). hex в коде 10: `code-002-plot`
  (`#1B9E77`, `#999999`, `#D95F02`), `b14-plot` (`#1B9E77`, `#7570B3`, `#999999`, `#D95F02`),
  `l10-recursion-steps` (`#1B9E77`, `#555555`, `#999999`, `#D95F02`), `code-023` (`#555555`),
  `code-025` (`#0B4F3C`); ахроматические `#999999`/`#555555` классификатор VIS-05 не считает чужими.
  11 — 0 фигур (`#D9D9D5` в коде `gen026` — хроматический не-токен, в SVG не попал); 13 — 0.
  12 — **3** статичных (`gen024`, `gen028`, `gen050`; `#dd8452`, `#8172b3`) и **21** interact-кадр
  (`gen022`; `#dd8452`), `cell-002` содержит `#8172B3`/`#DD8452` — **ядро, остаётся**.
  Корпус сейчас: `foreign_color` static 40 / interact 42; `aspect_non_d3` 147 / 318; `kegel` 0/0;
  `missing_paragraph` 0.
- **Ф.7 Ядро 12 под сторожем.** `12 ∈ ADR_CORE` (`tests/test_AI_core_untouched.py:239`), но не в `CORE_KEYS`
  (`:143`); `tests/test_VIS09c.py:393-414` (VIS-33) требует **байт-равенства** ноутбуков
  `03/07/12/15/П1/П2` базе 09c (спецификационный коммит VIS-09c) — **новые ячейки 12 сломают VIS-33**.
  `12 ∉ ENV67_KEYS` (`tests/test_AI_core_untouched.py:2546` — `01..08`): ENV-67 для 12 держит только
  «Источники последняя» (`tests/test_ENV67.py:66-71`). В 12 есть готовые расчёты для новых ячеек:
  `school_aa(paired, effect=0.0, reps=3000, seed=9)` (`gen035`; A/A: «Наивный тест» 0.626,
  «Тест по школам» 0.052 — вывод `gen035`), `cluster_mde(k, m, icc, power=0.8, alpha=0.05)` (`gen015`),
  `naive_false_positive(icc, m, k=20)` (`gen013`), `SEED = 2026` (`gen002`); данные школ — `gen033`.
  `figures/l12`: 14 статичных (13 SVG + `gen038` PNG), 5 interact;
  `reports/viz-figures.json`: `static_figures 14`, `interact_sets 5`, `duplicate_static_interact 4`,
  `foreign_color_figures 3`, `foreign_color_interact 21`.
- **Ф.8 Слой 08.** 08 ∈ `CORE_KEYS` (критерий 1), не ADR_CORE. Уже имеют записи: ENV-38 (`LVN8rbUz-P-P`),
  ENV-29d (markdown `b6vwXFIHwGoc`, `UlNq0PWP94QW`, `LVN8rbUz-P-P`, `iHJArZW1Chi1`, `gen118`, `gen120`),
  ENV-42b (`5zhPD1CzX7PL`), ENV-67 (`l08-sources` с якорем `24eLvp_KIFE5`, `test_AI_core_untouched.py:2568`);
  правки VIS-08b в 08 регистрируются новым слоем (Т.9). Ни один из этих markdown/deleted-якорей VIS-08b не меняет.
- **Ф.9 Числа в markdown.** Для 10/13 числа автоматически сверяет `tests/test_B05.py` (`HEAD`) и
  `tests/test_Q29.py`/`test_B10c.py` (B10c — на историческом REV); для 08/11 своего теста нет.
  `tests/test_ENV17.py` проверяет корпус на подтверждение чисел результатами. Правило для новых/изменённых
  markdown пакета держит новый `test_VIS08b.py` (VIS-115).
- **Ф.10 Стражи, уже красные после VIS-08a (проверено по коду на HEAD `ad3ad99`), и новые стражы.**
  - `test_ENV46.py:42-43,106-125,174-192`: ждёт 7 GIF-ссылок (включая 01/02/04, снятые VIS-08a) и `gifs == 7`
    в бандле; после VIS-08b ссылки останутся только у 06 и 14 (2), файлы 7 — на диске.
  - `test_ENV13.py:145-165`: для не-gif ссылок `pair is None` — уже нарушено PNG-парами VIS-08a;
    после VIS-08b добавляется PNG-пара l10.
  - `test_ENV31.py:45-55,196-208`: `KNOWN_TWINS` содержит удалённые VIS-08a `c41` (l02), `c35`/`TUvTnG90daBO`
    (l04), а код обращается к `by["c41"]` и `TUvTnG90daBO` → `KeyError`/StopIteration; `NEAR_MISSES`
    содержит удалённый `wpgH-4J28ndK`. l12 `gen017` и l15 `gen013`/`gen031` остаются.
  - Как в VIS-08a: `test_V1.py:536-542,552-560,572` (192/202), `test_VIS06.py:430,433` (68/65),
    `test_VIS08a.py:423-424,739-749,789-807,1046-1067` (9, totals, 68/65, V1 192/202, VIS-99),
    `test_VIS09b.py:80` (513), `test_VIS09c.py:72-84,393-414,775-798,1183-1246`
    (513/500, totals 203/35/23/1244, VIS-33, VIS-83), `test_VIS13.py:56,114-119,349-363,478-493`
    (REPORT_TOTALS, неизменность функций VIS-09c, VIS-99). Эти — под ре-бейзлайн VIS-08b.
  - `test_VIS09c.py:1066-1087` (VIS-82): в корпусе ровно один hero — `l08[18]`; новые фигуры 12 не должны
    породить новый hero (слайд новой фигуры — `text`, а не `hero`: абзац результата в том же слайде
    делает `text_chars > hero_max_text_chars` = 280).
  - `test_ENV67.py` («Источники» последняя) — не ломается: снятия последних ячеек нет, новые 12 — перед
    `l12-sources`.
- **Ф.11 Превью/отчёт/слайды — текущие закреплённые числа.** `figures/l{01,02,04,05,06,07,09}` дают
  68 пар (65 SVG); `test_VIS06.py:46` `PREVIEW_SLUGS` = 01/02/04/05 + пилот. `reports/viz-figures.json`:
  totals `static_figures 203`, `static_svg 197`, `interact_sets 35`, `interact_frames_svg 400`,
  `interact_ref_svg 25`, `svg_files 1244`, `lessons_with_figures 23`, `static_png_heavy 6`;
  `violations` — см. Ф.6. Слайды чтения `513`, сумма `deck_slides 500` (22 auto 464 + l02 20 + l16 16;
  `tests/test_VIS09c.py:72-75`), `test_VIS09b.py:80`. `figures/l12/manifest.json` — 14 фигур/5 interact;
  `figures/l08` — 17/2; `l10` — 3/3; `l11` — 4/1; `l13` — 17/1.

## Требуемый результат

### Т.1. `interact` не конвертируются; инструмент не трогается (VIS-109)
12 interact-ячеек пакета (08 `gen069`/`gen105`; 10 `Av2rA3xrM_tL`/`8b4ToC1BUr4u`/`code-035`; 11 `gen011`;
13 `gen015`; 12 `gen009`/`gen015`/`gen022`/`gen042`/`gen052`) остаются **байт-в-байт** (source, ось,
`interact(`): мотивы вне 12 (`visual-design` §3) или ядро. Новых `interact(` в 12 нет (VIS-114).
`figures/interact.json` и `TOOL_FILES` байт-равны базе; `tool_sha256` всех 24 манифестов =
`_env_hashes(занятие)[2]` = `25a05e1e…1cfa`; каскадной перевыгонки 24 нет. Кадры переснимаются только
перевыгонкой 08/10/11/12/13.

### Т.2. Снятие дублей (VIS-110)
- 08: `XUiwjxHrsb2c` — снять **статичную фигуру** `show_procedure(...)` (фигура исчезает из манифеста,
  `gen069` работает); определения `epsilon`/`gate_G_eps` остаются в `XUiwjxHrsb2c` (ячейка сохраняется,
  без графического вывода) или переносятся в `gen069` — на выбор кодера, но `gen069` и `XUiwjxHrsb2c` не
  могут оба требовать удаления; markdown-абзац не должен описывать снятую фигуру как существующую.
- 11: `gen008` — снять **статичную фигуру** (график), сохранив `market_hour`/`interference_experiment` и
  таблицу `curves.loc[[80,120,160,200]]` (числа markdown #9 остаются подтверждёнными выводом `gen008`);
  markdown-абзац «Статичная версия показана выше» (#10) переформулировать (интерактив `gen011` остаётся).
- 13 (B2 `gen015↔gen011`): снять статичные «версии» prior/likelihood/posterior — вторую фигуру `gen011`
  (`month1 = plot_beta_update(...)`; иллюстрацию трёх Beta-приоров, первую фигуру `gen011`, **оставить** —
  это не дубль интерактива) и фигуру `gen013`; определения `beta_update`, `plot_beta_update` и расчёт
  `month1` перенести в `gen013` (без `plt.show()`/PNG-вывода), `gen015` не менять; markdown #11/#13
  переписать без «Статичные версии показаны выше»; числа — из вывода оставшейся ячейки/интерактива.
  Если после снятия B2-дубль `gen015` переезжает на другую статичную фигуру — снять и её (условие
  VIS-110: в `diagnostics.duplicate_b2` нет записи `slug == "l13"` с `duplicate: true`).
- Итог: `duplicate_static_interact` l08 1→0, l11 1→0, корпус **9 → 7** (остаются l12 4, l15 2, l16 1);
  фигур `XUiwjxHrsb2c` (08), `gen008` (11), `gen011-2` и `gen013` (13) нет в манифестах и на диске
  (сироты удалить); B2 l12 (`gen009↔gen013`) и 4 method-A дубля 12 остаются (ядро).

### Т.3. GIF 10 → кадр-пара тем (VIS-111)
В markdown пакета нет `.gif`-ссылок (ни `<img src="assets/…gif">`, ни `![…](assets/…gif)`). `l10_recursion.gif`
в `6_EN73xFVmBi` заменяется `<img src="assets/l10_recursion.png" alt="…">`; файлы
`assets/l10_recursion.png`, `assets/l10_recursion-light.png`, `assets/l10_recursion-dark.png` — последний
кадр themed-пары GIF (`l10_recursion-light.gif`/`-dark.gif`), по механизму VIS-08a Т.4 (прецедент
`reports/coder-VIS-08a.md:53-60`; ридер `env/build.py:872-926` сам выбирает пару тем). GIF-файлы и
`assets/make_figures.py` остаются (их держат `test_ENV13.py`/`test_V13.py`); числа alt/абзаца — из вывода
названной ячейки (VIS-115). `alt` осмысленный; подпись не вводит чисел руками.

### Т.4. base64 11 → `assets/` (VIS-112)
Две инлайн-иллюстрации l11 (`1noomfmlV61j` — геохроносплит, `B_YHilqHAxoX` — A/B vs switchback) выносятся
в файлы `assets/l11_<имя>.png` (имена по смыслу, фиксирует кодер: например, `l11_geochrono.png`,
`l11_switchback.png`); markdown ссылается на файлы (`![alt](assets/…)`), alt сохраняется. В markdown пакета
нет `data:image/` и `base64,`; суммарный вес JSON l11 падает (≥ 0.8 веса вынесенных base64, как VIS-93).
Контентные иллюстрации — одна тема (не «фигуры», ADR 0047; как VIS-08a Т.5).

### Т.5. Перекраска D4 (VIS-113)
В 08/10/11 цвета данных — только роли `course_viz.color(role)`/токены `design/tokens.json`; hex→hex
запрещён; где цвет кодирует серии — второй канал (штрих/маркер/hatch/подпись/annotate, как D4).
- 08: `1SJ03tGlgZvo` (`#E4E4E0`), `gen102` (`#ECECE8`), `gen105` (`#DD8452`, `#ECECE8`) — роли/токены;
  рисующие функции (`draw_graph`/`show_procedure`) — с вторым каналом (форма/штрих/подпись состояния).
- 10: `code-002-plot`, `b14-plot`, `l10-recursion-steps`, `code-025` (хроматические не-токены `#1B9E77`,
  `#D95F02`, `#7570B3`, `#0B4F3C`, `#21918c`, …) — токены/роли + второй канал; числа/подписи не меняются
  (ENV-58c-4 остаётся зелёным).
- 11: `gen026` (`#D9D9D5`) — токен/роль.
- 13: чужих hex нет; не трогается.
- **12 (ядро): перекраска невозможна** — `cell-002` (`#8172B3`, `#DD8452`) и 3+21 фигур с чужими цветами
  остаются; это фиксируется в отчёте и витрине (VIS-113).
Итог: `foreign_color_figures` l08 7→0, l10 3→0, l11 0, l13 0; `foreign_color_interact` l08/l10 0;
корпус `foreign_color` static 40 → **30** (остаются l12 3 + прочие), interact 42 (l12 21 + прочие);
в изменённых графических code-ячейках 08/10/11 нет хроматических не-токен hex; SVG пакета 08/10/11/13
чистые (`tests/test_VIZ_figures.py::foreign_colors_in_text`); детектор чужого hex → красный.

### Т.6. Ядро 12: новые ячейки-архетипы (VIS-114)
Существующие 72 ячейки 12 — **байт-в-байт** (source/outputs/cell_type/metadata; порядок; единственное
исключение позиции — новые ячейки вставляются перед `l12-sources`; сам `l12-sources` не меняется).
Новый непрерывный блок из **6 ячеек** непосредственно перед `l12-sources` (после `gen057`), устойчивые
id `l12-*` (`metadata.id` и top-level `id`), nbformat 4.5:
1. `l12-clusters-aa-intro` (markdown, начинается ATX-заголовком `## …` — «Кластеры и α: наивный тест не
   держит уровень»): 1–2 абзаца зачем/что смотреть; без чисел, не подтверждённых выводом.
2. `l12-clusters-aa` (code): переиспользует существующую `school_aa(False)` (`gen035`, seed 9, reps=3000)
   → доли ложных срабатываний «Наивный тест» / «Тест по школам»; `course_viz.archetypes.aa_barometer(
   labels=["t-тест по пользователям", "t-тест по школам"], fpr=[…], nominal=0.05, title=…)`; готовые массивы
   в библиотеку (библиотека не считает); печать сводки (числа для markdown). Импорт `course_viz` —
   bootstrap-поиском корня репозитория (как VIS-07/08a); без `save=`/`setup('dark')`.
3. `l12-clusters-aa-result` (markdown «Что показывает вывод», ≥ 300 символов, чтобы слайд был `text`,
   а не `hero`): числа обеих долей — из вывода `l12-clusters-aa`; оговорка «в этом прогоне/на этих
   данных», что симуляция не доказывает правило (`visual-design` §2, `stats-review` §5).
4. `l12-clusters-power-intro` (markdown, ATX `## …` — «Мощность покупается кластерами»): зачем, условия
   (равные кластеры, ICC, двусторонний α, t-приближение с df=2(k−1)).
5. `l12-clusters-power` (code): цель MDE = `cluster_mde(100, 200, 0.02)` (`gen015`) — MDE дизайна
   «100 кластеров на группу, m=200, ICC 0.02, мощность 0.8, α 0.05»; сетка `k = np.array([25, 50, 100, 200])`
   (кластеров на группу); мощность — через нецентральное t с df=2(k−1) и noncentrality
   `mde·sqrt(k·m/(2·(1+(m−1)·icc)))` (reuse `scipy.stats`, `cluster_mde`; без нового генератора/симуляции);
   `course_viz.archetypes.power_curve(k, power, target=0.8, title=…)`; после вызова подписать ось x
   «кластеров на группу», y — «мощность» (требование `visual-design` §3, мотив 7; `log_axis` не нужен,
   т.к. диапазон < декады); печать мощностей при 25/50/100/200. Без `save=`/`setup('dark')`.
6. `l12-clusters-power-result` (markdown «Что показывает вывод», ≥ 300 символов): числа мощности из вывода
   `l12-clusters-power`; оговорка про модель/условия; без утверждений «доказано».
Ограничения: новых `interact(` нет; новых зависимостей нет; `title_takeaway`/подписи — через архетип;
числа в markdown — только из печати (VIS-115); новые фигуры — чистые (0 чужих цветов, aspect D3);
новый hero не появляется (VIS-82: единственный hero `l08[18]`); **старые** 5 interact, 4 method-A и 1 B2
дубль, 3 статичных + 21 interact чужих фигур 12 остаются (нельзя без правки существующих ячеек).

### Т.7. Перевыгонка 08/10/11/12/13 и свежесть (VIS-116)
`python figures/build.py --lesson 8` (и 10, 11, 12, 13) в Docker `course-tests` → новые `manifest.json`
(`notebook_sha256`/`cache_key` новые, `tool_sha256` прежний), SVG/PNG-пары, `interact/`, `run-outputs.json`,
`numbers.md`; `--verify --lesson 8/10/11/12/13` OK (без docker — skip); `tool_sha256` 24 ==
`_env_hashes`; осиротевшие файлы фигур снятых фигур удалить (VIS-108 `tests/test_VIS13.py`), списки
удалённых файлов — в отчёт. `metadata.slideshow` не меняется (0 в пакете; 39 в 02).

### Т.8. Отчёт, базы, превью, ре-бейзлайн (VIS-117/VIS-118)
1. `python -m pytest tests/test_VIZ_figures.py -m slow -q` (Docker) пересобирает `reports/viz-figures.json`.
   Ожидание по факту (проверить, не хардкодить до пересборки): totals `static_figures 201`, `static_svg 195`,
   `interact_sets 35`, `svg_files 1240`, `lessons_with_figures 23` (расчёт: 203 − 4 снятые фигуры +
   2 новые 12; 1244 − 8 + 4); `violations.duplicate_static_interact 7`, `foreign_color` static 30,
   interact 42, `aspect_non_d3` — по факту снятых фигур, `kegel 0/0`, `missing_paragraph 0`;
   `lessons.l12.static_figures 16`, `interact_sets 5`. Фикстуры `viz-figures-baseline.json` и
   `viz-figures-pilot-baseline.json` — **байт-равны** (нарушения не растут).
2. `figures/viz/build_preview.py`: `PACKAGE` дополнить `('l08','l10','l11','l12','l13')` (порядок —
   пакет + пилот), заголовок/текст страницы — про VIS-08b; `preview.html` пересобран. Ожидаемо **121 пара
   (117 SVG)** (68 + 53; 53 = 16+3+3+16+15, SVG = 16+3+3+15+15) — кодер сверяет по факту.
3. Ре-бейзлайн стражей **точными равенствами** (не `>=`), детекторы не ослабляются:
   - `tests/test_VIS06.py` — `PREVIEW_SLUGS` (`:46`) += l08/l10/l11/l12/l13; VIS-51 литералы (`:430,433`) →
     фактические пары/число SVG-пар (ожидаемо 121/117); VIS-52 не меняется.
   - `tests/test_VIS08a.py` — VIS-91 корпус `duplicate_static_interact` 9 → 7 (`:423-424`); VIS-96
     totals/violations/preview (`:739-749`), `test_inv_vis96_rebaselines_exact_not_weakened` (`:785-814`)
     — новые литералы (121/117; test_VIS06 `assert figures == 121`/`svg_figures == 117`); V1 192/202 →
     190/200 (ожидаемо); VIS-99 (`:1046-1067`) — проекция: для 12 сравнивать существующие ячейки по id
     (slideshow равны базе) и требовать отсутствие `metadata.slideshow` у новых ячеек `l12-*`; 02 — 39
     пометок; детектор изменённой роли сохранён.
   - `tests/test_VIS09b.py` — `READING_SLIDES` 513 → 515 (ожидаемо: +2 слайда от двух ATX-блоков 12;
     сверить с печатью сборки; строка 80, используемая в 1288).
   - `tests/test_VIS09c.py` — `READING_SLIDES` 513 → 515, `DECK_SLIDES_TOTAL` 500 → 502 (ожидаемо;
     сверить по манифесту сборки), `REPORT_TOTALS` (`:84`) → 201/35/23/1240 (ожидаемо), VIS-33
     (`:393-414`) — без ослабления: 03/07/15/П1/П2 и **существующие** ячейки 12 (по id, порядок базы)
     байт-равны базе 09c; новые ячейки 12 допустимы только из реестра `L12_NEW` (id→sha256) теста
     `test_VIS08b.py` (ровно 6 ячеек, ни одной лишней), в ядре нет `metadata.slideshow`/`notes`;
     VIS-79 (`:775-798`) — сверять с новым `REPORT_TOTALS`, l02/l16 не меняются; VIS-82 — **без правки**,
     единственный hero `l08[18]`; VIS-83 — функция не меняется (использует константу); VIS-80 не меняется.
   - `tests/test_VIS13.py` — `REPORT_TOTALS` (`:56`) → новые; `VIS09C_REBASELINE_FNS` (`:114-119`) +=
     `test_inv_vis33_adr_core_untouched` (+ новый helper реестра); VIS-106 неослабленность VIS-80/VIS-83
     сохраняется; `test_vis106_vis99_not_weakened` (`:478-493`) — VIS-99 может быть ре-бейзлайнен по
     VIS-118 (существующие ячейки сравниваются, новые `l12-*` без slideshow, 02 == 39, детектор сохранён);
     VIS-105/107/108 не меняются; сироты фигур удалены (VIS-108).
   - `tests/test_V1.py` — новый явный `VIS08B_REMOVED_RASTERS` (l08 `XUiwjxHrsb2c` 1, l11 `gen008` 1,
     l13 `gen011` 1, l13 `gen013` 1) и `VIS08B_NEW` (l12 `l12-clusters-aa` 1, `l12-clusters-power` 1);
     `AUDIT_TOTAL = 196 − Σ(VIS08A_REMOVED) − Σ(VIS08B_REMOVED_RASTERS) + Σ(VIS08B_NEW)` = **190**
     (ожидаемо), `EXPECTED_TOTAL = AUDIT_TOTAL + Σ(ENV58_RASTERS)` = **200** (ожидаемо; числа снять кодом
     при пересборке); детекторы ±1 сохранены.
   - `tests/test_ENV46.py` — GIF-ссылки в markdown теперь только у 06 и 14 (2); файловый контур ENV-92/93/94
     остаётся на 7 файлах; ENV-91 сверяет ссылки/наличие 7 файлов раздельно; ENV-95 `gifs == 2`.
     (Закрывает и латентную красноту после VIS-08a.)
   - `tests/test_ENV13.py` — ENV-83: для не-gif ссылок пара допустима, только если оба файла
     `<stem>-light.<ext>`/`<stem>-dark.<ext>` существуют и совпадают с `_themed_pair` (`env/build.py:872-876`);
     gif-ссылки (06/14) по-прежнему требуют пару; `gifs >= 1` сохраняется; ENV-84 (l10 GIF-файлы) не меняется.
   - `tests/test_ENV31.py` — `KNOWN_TWINS` = оставшиеся {`("l12","gen017")`, `("l15","gen013")`,
     `("l15","gen031")`}; `NEAR_MISSES` без удалённого `("l04","wpgH-4J28ndK")` (остальные существуют);
     проверки `c41`/`TUvTnG90daBO` заменить проверкой оставшегося дубля (l12 `gen017`: печать на месте);
     `assert marked == KNOWN_TWINS` сохраняется.
   - `tests/test_ENV58.py` — l10: `L10_ILLUSTRATIONS` (`:322`) → `{(L10_ANCHOR, "assets/l10_recursion.png")}`;
     `test_inv_178_l10_markdown_has_no_raster_plots` (`:357-371`) — ссылка на png-кадр, GIF-файл не в
     markdown; ENV-178-детектор (`:374-406`) — случаи «пропал png-кадр / вернулся gif-кадр / base64»;
     58c-3 (`:460-476`) — ожидаемые цвета данные — токены D4 (вместо `#1b9e77`/`#d95f02`); 58c-4 числа
     и тексты не меняются; 58c-2 — 3 пары `l10-recursion-steps` и 3 interact на месте.
   - `tests/test_AI_core_untouched.py` — слой `PINNED_EDITS_VIS08B` для 08 (Т.9).
   - `tests/test_ENV01.py` — 5 строк `ALLOWED_RX` (выше).
4. `tests/test_VIS08b.py` — инварианты VIS-109…119 и детекторы (см. ниже).
5. `tests/test_ENV21.py`, `test_ENV09/67/68`, `test_VIS01/02b/03/07/11`, `test_B05`, `test_Q29`,
   `test_ENV17`, `test_V13`, `test_B10c`, `test_B10b`, `test_V7`, `test_V4`, `test_B14a/b`, `test_B15c`,
   `test_ENV48/50`, `test_Q31` — **не правятся**; тестер подтверждает зелёными.

### Т.9. Ядро 08 и слой `PINNED_EDITS_VIS08B` (VIS-118)
`tests/test_AI_core_untouched.py`: `VIS08B_TASK = "VIS-08b"`, `VIS08B_KEYS = ["08"]` (в CORE_KEYS, не
ADR_CORE); записи по sha256 `source` для изменённых ячеек 08 (`1SJ03tGlgZvo`, `gen102`, `gen105`,
`XUiwjxHrsb2c` — если ячейка сохранена с удалённой графической частью; при удалении ячейки — запись
`deleted`; см. Т.2), `exec`/`cell_type`/`id`/`metadata` по формату VIS-07/08a; `_notebook_errors` — проекция
`new_vis08b` (или общий механизм), `_pinned_vis08b_layer_errors`; негативные детекторы (`test_neg_vis08b_*`):
изменение незарегистрированной ячейки 08 / подмена sha / возврат снятой фигуры / снятие записи → красные.
Существующие слои (ENV-38, ENV-29d, ENV-42b, ENV-67) для 08 остаются живыми; `test_ENV67.py` зелёный
(«Источники» последняя); 12 слою не нужен (не CORE_KEYS; его существующие ячейки держит VIS-33).

### Т.10. Стражи/числа и границы (VIS-117/VIS-118/VIS-119)
Стражи из Т.8 — зелёные с точными ожиданиями. `tests/test_VIS08b.py` содержит:
VIS-109…119, `ALLOWED_RX`/`FORBIDDEN_RX` границ VIS-08b (Т.2 спеки), детекторы списков и синтетической
истории (образец `tests/test_VIS08a.py:935-1024`), замороженный `VIS08B_CLOSING`, реестр `L12_NEW`
(id→sha256) для VIS-114/VIS-118, проверку `metadata.slideshow` (24/24, 02 — 39) и отсутствие новых hero.
Быстрый набор зелёный; `site/build_site.py` rc 0; `design/build_tokens.py --check` rc 0.

### Т.11. Инварианты VIS-109…VIS-119
Новый `tests/test_VIS08b.py` (ниже). Нумерация: VIS-89…99 — VIS-08a, VIS-100…104 — VIS-09d (зарезервированы
в бэклоге), VIS-105…108 — VIS-13; свободные с VIS-109 (проверено grep: заняты только 105–108).

## Критерии приёмки
1. **VIS-109**: 12 interact-ячеек байт-в-байт; AST `interact` 35; `figures/interact.json`/`TOOL_FILES`
   байт-равны; `tool_sha256` 24 == `_env_hashes`.
2. **VIS-110**: сняты `XUiwjxHrsb2c` (08), `gen008` (11), статичные prior/posterior `gen011` (№2) и
   `gen013` (13); `duplicate_static_interact` l08/l11 = 0, корпус 7; B2 l13 `duplicate: false` (нет
   записи l13 с `duplicate: true`); B2 l12 (0.474) и 4 method-A дубля 12 остаются; фигур снятых нет в
   манифестах/на диске.
3. **VIS-111**: в markdown 08/10/11/12/13 нет `.gif`-ссылок; l10 кадр-пара
   `assets/l10_recursion{.png,-light.png,-dark.png}` существует и упомянута в `6_EN73xFVmBi`; GIF-файлы
   и `make_figures.py` на месте; `test_V13.py`/ENV-13 проходят.
4. **VIS-112**: в markdown 08/10/11/12/13 нет `data:image/`/`base64,`; 2 файла `assets/l11_*.png`
   существуют, упомянуты в своих markdown-ячейках; вес JSON l11 упал.
5. **VIS-113**: `foreign_color_figures` l08/l10 = 0 (11/13 = 0); `foreign_color_interact` l08/l10 = 0;
   корпус `foreign_color` static 30, interact 42; в изменённых графических code-ячейках 08/10/11 нет
   хроматических не-токен hex и есть второй канал; SVG пакета 08/10/11/13 чистые; l12 (ядро) 3/21
   остаются и зафиксированы; детекторы hex/канала красные.
6. **VIS-114**: 6 новых ячеек `l12-*` перед `l12-sources`; 72 существующие ячейки 12 байт-в-байт;
   `l12-clusters-aa` использует `aa_barometer` (`school_aa(False)`), `l12-clusters-power` — `power_curve`
   (`cluster_mde`, сетка 25/50/100/200, нецентральное t); подписи осей/`title_takeaway`/`legend_outside`;
   без `save=`/`setup('dark')`/новых `interact(`; новых зависимостей нет; числа markdown — из вывода.
7. **VIS-115**: каждое число в новых/изменённых markdown-ячейках пакета подтверждается выводом названной
   code-ячейки (numcheck/Q11, `run-outputs.json`); детектор подмены числа → красный; `test_B05`,
   `test_ENV17` зелёные.
8. **VIS-116**: 5 манифестов свежие (`notebook_sha256` = sha256 ноутбука, `requirements_sha256`,
   `tool_sha256` = `_env_hashes`, `cache_key`, `_manifest_ok`); `--verify --lesson 8/10/11/12/13` OK (или
   skip); `numbers.md`/`run-outputs.json` обновлены; `tool_sha256` 24 == `_env_hashes`.
9. **VIS-117**: `reports/viz-figures.json` пересобран (fingerprint == пересчёту, totals ==
   `manifest_totals`: ожидаемо 201/35/23/1240 и violations 7/30/42); фикстуры байт-равны; `preview.html`
   содержит пары всех фигур 08/10/11/12/13 + прежних и равен выводу `build_preview.py`; ожидаемо 121/117.
10. **VIS-118**: `test_AI_core_untouched.py` (критерий 1 + слой `PINNED_EDITS_VIS08B` + детекторы) и
    `test_ENV67.py` зелёные; VIS-33 ре-бейзлайнен без ослабления (существующие 12 байт-в-байт, новые —
    только `L12_NEW`); `metadata.slideshow` 24/24 равен базе (02 — 39); слайды чтения/колоды — точные
    факты (ожидаемо 515/502), `test_VIS09b/c`, `test_VIS13`, `test_VIS08a`, `test_VIS06`, `test_V1`,
    `test_ENV13/31/46/58` зелёные; VIS-82 — единственный hero `l08[18]`; детекторы ре-бейзлайна красные
    при ±1.
11. **VIS-119**: дифф `START..<закрывающий VIS-08b>` ⊆ «Разрешённые пути», путей из «Не входит» нет.
12. Быстрый набор зелёный (`test_VIS08b.py`, `test_VIS08a.py`, `test_VIS06.py`, `test_VIS09b.py`,
    `test_VIS09c.py`, `test_VIS13.py`, `test_V1.py`, `test_VIZ_figures.py`, `test_AI_core_untouched.py`,
    `test_ENV01.py`, `test_ENV13.py`, `test_ENV21.py`, `test_ENV31.py`, `test_ENV46.py`, `test_ENV58.py`,
    `test_ENV67.py`, `test_ENV68.py`, `test_ENV09.py`, `test_VIS01.py`, `test_VIS02b.py`, `test_VIS03.py`,
    `test_VIS07.py`, `test_B05.py`, `test_Q29.py`, `test_ENV17.py`, `test_V13.py`, `test_VIS11.py`,
    `test_B10c.py`); slow-пересборка отчёта детерминирована; `site/build_site.py` rc 0;
    `design/build_tokens.py --check` rc 0.
13. Коммит один, сообщение `VIS-08b: …`; `docs/PROGRESS.md`/бэклог — форман.

## Инварианты для тестов (VIS-109…VIS-119)
Все — структурные/контентные (fast), кроме VIS-116 (`--verify` — при docker, иначе skip) и VIS-117
(пересборка отчёта — slow-процедура тестера); детекторы обязательны.

- **VIS-109** — конвертаций `interact` нет: 12 interact-ячеек пакета (7 в 08/10/11/13 + 5 в 12) имеют
  ровно один `interact(`-вызов, ось и источник, равный базе (`ad3ad99`); новых `interact(` нет; AST-раскладка
  `tests/test_ENV21.py:66-67` (35) не меняется; `figures/interact.json` и `TOOL_FILES` байт-равны базе;
  `tool_sha256` 24 манифестов == `_env_hashes`. Детектор: переписать interact-ячейку или добавить вызов →
  красный.
- **VIS-110** — дубли: `duplicate_static_interact` из пересобранного отчёта: l08 0, l11 0, корпус 7 (l12 4,
  l15 2, l16 1); фигур `XUiwjxHrsb2c`, `gen008`, `gen011-2`, `gen013` нет в манифестах 08/11/13 и на диске;
  `diagnostics.duplicate_b2`: нет записи `l13` с `duplicate: true` (запись `l12` `gen009↔gen013` остаётся,
  J 0.474); определения/таблицы сохранены (`gate_G_eps` доступен `gen069`, `interference_experiment` —
  `gen011`, `plot_beta_update` — `gen015`; числа markdown 11 подтверждены выводом `gen008`). Детектор:
  вернуть фигуру/дубль → красный.
- **VIS-111** — GIF: в markdown 08/10/11/12/13 нет `<img src="assets/…gif">` и `![…](assets/…gif)`; у l10
  существуют `assets/l10_recursion.png`, `-light.png`, `-dark.png`; в `6_EN73xFVmBi` ровно одна ссылка
  `<img src="assets/l10_recursion.png" …>` с непустым alt; GIF-файлы и `assets/make_figures.py` на месте;
  alt/подпись с числами — из вывода (VIS-115). Структурный/контентный; детектор — оставшаяся gif-ссылка
  или пропавшая png-пара → красный.
- **VIS-112** — base64: в markdown 08/10/11/12/13 нет `data:image/` и `base64,`; 2 файла `assets/l11_*.png`
  существуют, упомянуты в `1noomfmlV61j`/`B_YHilqHAxoX` (или их заменах), на базе этих файлов не было;
  вес JSON l11 уменьшился не менее чем на 0.8 веса вынесенных base64. Детектор — возврат base64 → красный.
- **VIS-113** — перекраска D4: `foreign_color_figures` l08 = 0, l10 = 0, l11/l13 = 0;
  `foreign_color_interact` l08/l10 = 0; отчёт `foreign_colors` этих занятий пуст; в изменённых графических
  code-ячейках 08/10/11 нет хроматических не-токен hex; где используются `cv.color(...)`/токены — есть
  второй канал (штрих/маркер/hatch/подпись/annotate); SVG фигур и ref-кадров 08/10/11/13 без чужих цветов;
  l12 (ядро): `foreign_color_figures == 3`, `foreign_color_interact == 21`, `cell-002` содержит `#8172B3`/
  `#DD8452` — остаётся. Детекторы: чужой hex в SVG/ячейке, роль без второго канала → красные.
- **VIS-114** — ядро 12: ровно 6 новых ячеек `l12-clusters-aa-intro`, `l12-clusters-aa`,
  `l12-clusters-aa-result`, `l12-clusters-power-intro`, `l12-clusters-power`, `l12-clusters-power-result`
  (id в `id`/`metadata.id`, непрерывный блок сразу перед `l12-sources`); 72 существующие ячейки 12
  (по id и порядку базы, source/outputs/cell_type/metadata) байт-равны базе; у новых:
  `l12-clusters-aa` вызывает `course_viz.archetypes.aa_barometer` (и `school_aa(False)`), `l12-clusters-power`
  — `power_curve` (и `cluster_mde`), в source нет `save=`/`save_pair`/`setup('dark')`, нет `interact(`;
  новых зависимостей нет; `title_takeaway`/подписи осей — через архетип (x «кластеров на группу»);
  новые фигуры чистые (0 чужих цветов, aspect D3); нового hero нет; старые 5 interact, 4+1 дубль, 3+21
  чужих фигур остаются. Детекторы: правка существующей ячейки 12 / лишняя новая / отсутствие архетипа →
  красные.
- **VIS-115** — числа: каждое число в новых/изменённых markdown-ячейках 08/10/11/12/13 подтверждается
  выводом названной code-ячейки по значению (Q11-помощник/`numcheck`/`run-outputs.json`); числа
  `l12-*-result` — из вывода `l12-clusters-aa`/`l12-clusters-power`; `test_B05`, `test_ENV17` зелёные;
  детектор — подмена числа → красный. Контентный (fast).
- **VIS-116** — свежесть/инструмент: `tool_sha256` 24 манифестов == `_env_hashes`; 5 манифестов (l08, l10,
  l11, l12, l13) свежие (`notebook_sha256`/`requirements_sha256`/`cache_key`/`_manifest_ok`);
  `interact.json`/`TOOL_FILES`/`build.py` не тронуты; `--verify --lesson 8/10/11/12/13` OK (docker; без
  docker — skip); сирот фигур нет (VIS-108). Структурный + исполняемость.
- **VIS-117** — отчёт/базы/превью: `reports/viz-figures.json` пересобран (fingerprint == пересчёту,
  totals == `manifest_totals`; ожидаемо 201/35/23/1240; violations: duplicate 7, foreign 30/42, kegel 0/0,
  missing_paragraph 0); обе фикстуры байт-равны базе; `preview.html` равен выводу `build_preview.py` и
  содержит light+dark пары всех фигур 08/10/11/12/13 + прежних (ожидаемо 121 пара / 117 SVG);
  `test_VIS06.py`/`test_VIS08a.py`/`test_VIS09c.py`/`test_VIS13.py` зелёные с точными новыми числами;
  детектор подмены fingerprint/литерала/пропавшей пары → красный. Структурный/контентный.
- **VIS-118** — стражи и ядро: `test_AI_core_untouched.py` (критерий 1 + слой `PINNED_EDITS_VIS08B` для 08
  + детекторы) и `test_ENV67.py` зелёные; VIS-33 (test_VIS09c) — существующие ячейки 12 и ядро
  03/07/15/П1/П2 байт-равны базе 09c, новые — только `L12_NEW` (6, id→sha), slideshow/notes в ядре нет;
  `metadata.slideshow` 24/24 байт-равен базе (02 — 39 пометок) и у новых `l12-*` отсутствует;
  `test_VIS09b.py`/`test_VIS09c.py` (VIS-71/77/83) с новыми точными числами слайдов (ожидаемо 515/502);
  VIS-82 — единственный hero `l08[18]`; VIS-80/VIS-83/VIS-105/VIS-107/VIS-108 не ослаблены;
  `test_V1`, `test_VIS06`, `test_VIS08a`, `test_VIS09b/c`, `test_VIS13`, `test_ENV13/31/46/58`,
  `test_ENV21`, `test_ENV09`, `test_ENV68` зелёные; детекторы ре-бейзлайнов (±1, подмена) красные.
  Контентный + детекторы.
- **VIS-119** — границы: дифф `START..<закрывающий VIS-08b>` ⊆ «Разрешённые пути», путей из «Не входит»
  нет (`TOOL_FILES`, `course_viz/`, `design/`, `env/`, `site/`, `docs/decisions/`, фикстуры, чужие
  занятия, чужие тесты); закрывающий коммит заморожен константой; учётные коммиты формана после закрытия
  в дифф не входят; детекторы списков и синтетической истории (по образцу VIS-98). Структурный (fast).
  В `test_VIS08b.py` не писать литерал «slides <число>» в коде/docstring (ENV-181).

## Математическая корректность
Математику существующих расчётов задача не меняет (stats-review): перекраска/вынос медиа/новые ячейки
не меняют формулы; числа существующих markdown — как прежде (`test_B05`, `test_ENV17` зелёные).
Новые ячейки 12 переиспользуют уже корректные расчёты и передают **готовые** массивы в `course_viz`
(библиотека не считает, VIS-11):
1. `l12-clusters-aa` — существующая `school_aa(False)` (seed 9, reps=3000; данные школ `gen033`), доли
   ложных срабатываний наивного t-теста и теста по школам; это иллюстрация на одном наборе данных и
   фиксированном сиде, не доказательство общего правила; в markdown — оговорка «в этом прогоне/на этих
   данных»; `aa_barometer` ставит `stamp_assumption` и линию номинала 0.05.
2. `l12-clusters-power` — MDE = `cluster_mde(100, 200, 0.02)` (та же функция занятия: df=2(k−1), DE =
   1+(m−1)ρ, двусторонний α=0.05), мощность — нецентральное t с df=2(k−1) и noncentrality
   θ·sqrt(k·m/(2·(1+(m−1)ρ))); равные кластеры, нормальное приближение, нет сетевых эффектов — условия
   названы в intro/result; модель игрушечная, числа не переносить (`stats-review` §5); числа — из печати.
3. Обозначения — по `stats-review` §6 (ICC ρ, m, k, MDE/θ, α не переиспользуются иначе); новый `SEED`
   не вводится (`SEED = 2026` в `gen002`, `school_aa` — seed 9 по умолчанию).
4. Перекраска не меняет данные/числа: ENV-58c-4 (числа и подписи l10) и `test_B05`/`test_ENV17` зелёные;
   снятие статичных фигур не меняет расчёты; числа в markdown после правок — из вывода (VIS-115).

## План изменений
1. Кодер: правки ноутбуков 08/10/11/13 (Т.2–Т.5), новые ячейки 12 (Т.6) — JSON-модель, только перечисленные
   ячейки; новые asset-файлы l10/l11; слой `PINNED_EDITS_VIS08B` в `tests/test_AI_core_untouched.py` (Т.9).
2. Кодер: `python figures/build.py --lesson 8/10/11/12/13` (Docker) → манифесты/SVG/interact/`run-outputs.json`,
   `numbers.md`; удалить сироты фигур; `figures/viz/build_preview.py` + `preview.html`; пересборка
   `reports/viz-figures.json` (slow).
3. Кодер: `tests/test_VIS08b.py` (VIS-109…119); ре-бейзлайн стражей (Т.8); `tests/test_ENV01.py` строки;
   `tests/README.md`.
4. Тестер: VIS-109…119 + детекторы (мутант числа, мутант существующей ячейки 12/08, возврат дубля/фигуры,
   оставшийся gif/base64, чужой hex/роль без канала, подмена totals/литерала/слайд-счётчика, «новый hero»,
   сдвиг слоя, синтетические git-границы); регресс стражей Т.8; полный быстрый набор; `site/build_site.py`
   rc 0; `design/build_tokens.py --check` rc 0; slow-пересборка отчёта.
5. Ревьюер: PASS по критериям приёмки. Один коммит `VIS-08b: …`; форман — PROGRESS/бэклог.

## Риски и как их снять
- **Латентные красные после VIS-08a** (`test_ENV46`, `test_ENV13` ENV-83, `test_ENV31`): снимаются
  ре-бейзлайном Т.8 с сохранением детекторов; тестер подтверждает полным быстрым набором; прочие
  непредвиденные красные от VIS-08a не «замазывать» — фиксировать в отчёте и эскалировать форману.
- **Ядро 12 и VIS-33/слайды/hero.** VIS-33 ре-бейзлайнится без ослабления (существующие ячейки
  байт-в-байт, новые — точный реестр `L12_NEW`); счётчики слайдов/VIS-79/VIS-51/VIS-96/V1/VIS-13 — точные
  факты, не догадки; новые слайды 12 — `text` (абзацы результата ≥ 300 символов), иначе ломается
  «единственный hero `l08[18]`» (VIS-82) — не ослаблять, а менять структуру/длину абзаца.
- **Ядро 08 (слой).** Слой `PINNED_EDITS_VIS08B` по формату VIS-08a; все правки 08 регистрируются;
  `test_ENV67`/критерий 1 зелёные; вне списка — байт-в-байт.
- **Зависимости при снятии дублей** (l08 `gate_G_eps`, l11 `interference_experiment`/таблица, l13
  `plot_beta_update`/`month1`): переносить определения/таблицу, проверять исполнение ноутбуков; B2 l13
  после снятия может переехать на соседнюю статичную фигуру — тогда снять и её (VIS-110).
- **`TOOL_FILES`/`interact.json`.** Нет конвертаций и новых `interact` ⇒ `tool_sha256` не меняется,
  каскада 24 нет; правка `interact.json`/`build.py` запрещена (VIS-119).
- **Числа и alt/абзацы.** Новые/изменённые markdown — только с числами из вывода (VIS-115); новые фигуры
  12 — с markdown «Что показывает вывод» (≥ 300 символов) и корректным alt (V1); `test_ENV17`/`test_B05`
  зелёные.
- **Сироты фигур и отчёт.** После снятия фигур удалить файлы (VIS-108), иначе `test_VIS13` красный;
  пересборка отчёта slow обязательна (fingerprint/totals), фикстуры байт-равны.
- **ENV-181/ENV-68.** В новом тесте/докстрингах не писать «slides <число>»; ожидания — из констант/сборки.
- **ADR 0047 и старые числа.** ADR не правится; числа 513/500 в его тексте — исторический срез на 09c
  (тест `test_VIS11.py:222` проверяет их наличие, не актуальность); актуальные значения — в тестах/отчёте.
  ENV-59 (экспорт читателя) — вне VIS-08b.
- **Время перевыгонки.** 5 занятий (~оценка 10–25 мин в Docker); идемпотентно по `cache_key`; таймауты —
  процедура ENV-18 (`figures/timeouts.json`), не подгонка.

## Что НЕ делается
- Не конвертируются `interact` 08/10/11/13 (архетипа нет) и 12 (ядро) — ни одного нового `interact(`;
  `interact.json`/`TOOL_FILES`/`build.py`/`course_viz`/`design`/`env`/`site`/ADR не правятся.
- Не меняются существующие ячейки 12; в 12 **не** снимаются 4 method-A дубля и B2 `gen009↔gen013`, **не**
  перекрашиваются 3 статичных + 21 interact фигура и `cell-002` (`#8172B3`, `#DD8452`), 5 interact не
  переписываются — это честный остаток ядра (VIS-113/VIS-114).
- Не меняются `metadata.slideshow` (02/16), занятия 01–07/09/14–17, П1–П7, фикстуры нарушений, чужие
  тесты (список «Не входит»), `docs/PROGRESS.md`, бэклог.
- Не вводится новый архетип/зависимости; не выполняются ENV-59 и разметка слайдов.

## Документация
- `docs/PROGRESS.md` (форман): VIS-08b done — пакет 08/10/11/13 + ядро 12: дубли l08/l11 сняты, B2 l13
  снят, GIF l10 → кадр-пара PNG, base64 l11 → assets, перекраска D4 (08/10/11), новые ячейки-архетипы 12
  (`aa_barometer`/`power_curve`), перевыгонка 5 занятий, слой `PINNED_EDITS_VIS08B`, ре-бейзлайн стражей
  (включая VIS-33/VIS-99/слайды/V1/превью); остаток ядра 12 (4+1 дубль, 3+21 чужих фигур, 5 interact)
  зафиксирован.
- `IMPROVEMENT-BACKLOG.md` (форман): статус VIS-08b; снятые дубли/цвета; ядро 12 — только новые ячейки,
  остаток — осознанный; следующие пакеты VIS-08c/d и пилот-хвост.
- `tests/README.md`: `test_VIS08b.py`, слой `PINNED_EDITS_VIS08B`, ре-бейзлайны VIS-08b, латентные красные
  VIS-08a закрыты.

## Открытые вопросы
Технические, не блокеры: (1) точные новые totals/violations/превью/слайды/V1-счётчики — кодер измеряет
пересборкой, тестер сверяет равенство; (2) точный способ снятия статичных фигур l08/l11/l13 (оставить
ячейку без графика vs перенести определения) — кодер фиксирует в отчёте; (3) имена `assets/l11_*.png` и
генератор кадров l10 (использовать существующий `make_figures.py` или разовый скрипт) — кодер фиксирует;
(4) точные числа новых ячеек 12 — из их вывода; (5) не всплывут ли иные латентные красные VIS-08a в полном
быстром наборе — тестер фиксирует; при наличии — эскалация форману без ослабления проверок.
