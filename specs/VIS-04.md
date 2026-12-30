> **Отменено ADR 0061** (P1-06: презентационный слой удалён).

# VIS-04: скилл `visual-design` и подключение к ролям

## Зачем
Бэклог VIS-04 (зависит от VIS-03, закрыт). `course_viz` уже рисует 8 архетипов по единым
токенам/шрифту, но правила **как выбирать и оформлять фигуру** разбросаны по ADR 0047,
`reviews/visual-style/narrative.md` §3, `docs/VISUAL-AUDIT.md` §5.1/§6 и `specs/VIS-03.md`
Т.3 — их не видит ни архитектор VIS-07/VIS-08, ни кодер, ни ревьюер. Скилл
`visual-design` переносит правила в загружаемый `.dsh/skills/visual-design/SKILL.md`
(по образцу `stats-review`) и подключает его к трём ролям пайплайна. Картинку модель не
видит, поэтому чек-лист скилла ссылается на машинные инварианты и тесты (`VIS-6`, `VIS-9`,
`VIS-10`, `VIS-16/18`, будущие `VIS-19/20`), а не «на глаз». Создание фигур, правка
ноутбуков и `course_viz` — **не** эта задача (VIS-07/VIS-08).

## Статус и зависимости
- **Статус:** todo → in progress. **Зависит от** VIS-03 (закрыт 2026-12-18, HEAD `15f7c63`);
  ADR 0047 утверждён (ревизия 8) и **не правится**.
- **База границ диффа:** `15f7c63` (закрывающий VIS-03). START — первый коммит после BASE,
  добавивший `specs/VIS-04.md`; закрывающий — первый коммит после START, добавивший
  `tests/test_VIS04.py` (образец — VIS-03 `START`/`INHERITED_PATHS`).
- Не правятся: 24 ноутбука, `figures/**` (манифесты, SVG, `TOOL_FILES`, `figures/viz/**`),
  `course_viz/**`, `design/**`, `env/**`, `site/**`, ADR, тесты-стражи
  `tests/test_VIS01.py`, `test_VIS02b.py`, `test_VIS03.py`, `test_VIZ_figures.py`,
  `test_VIS06.py`, конфиги/фикстуры `tests/viz-figures-*`, `reports/viz-figures.json`.

## Границы
**Входит (VIS-04):**
1. `.dsh/skills/visual-design/SKILL.md` (новый) — Т.1–Т.2.
2. `dsh/plugins/course-pipeline/assets/architect.md`, `coder.md`, `reviewer.md` — загрузка
   скилла для задач VIS и любой правки графической ячейки; `assets/skill.md` — список
   доменных навыков (Т.3).
3. `CLAUDE.md`: §9 (строка таблицы + абзац на стр. 123–130) и согласованность строки
   `.dsh/skills/` в §4 (стр. 55) — Т.3, VIS-14.
4. `dsh/README.md` (таблица, стр. 10–12) и `dsh/plugins/course-pipeline/README.md`
   (список доменных навыков, стр. 15–16) — строка `visual-design` (Т.3, VIS-14).
5. `tests/test_VIS04.py` (новый) — VIS-12, VIS-13, VIS-14, VIS-60…VIS-63;
   `tests/test_ENV01.py` — блок `ALLOWED_RX` (§ниже); `tests/README.md` — строка.
6. `specs/VIS-04.md`, `reports/{coder,tester,reviewer}-VIS-04.md`,
   `reports/cycles/VIS-04-*.json`.

**Не входит (VIS-04):**
- Ноутбуки корпуса (24), `figures/**` (в т.ч. `figures/viz/**`, `TOOL_FILES`
  `figures/build.py:37-47`), `course_viz/**`, `design/**`, `env/**`, `site/**`,
  `docs/decisions/**`, `README.md`.
- `docs/PIPELINE.md` (роли/модели, не перечень навыков), `docs/HANDOFF.md` (снимок
  передачи), `SKILLS.md` (легаси `.claude/skills/`, см. Риски) — не правятся.
- Код плагина: `dsh/plugins/course-pipeline/index.js`, `assets/cycle.js`,
  `cordis.patch.yml`, `package.json`; `assets/tester.md` (бэклог: три роли).
- Тесты-стражи VIS-01/02b/03/05/06, `tests/viz-figures-config.json`,
  `tests/fixtures/viz-figures-*.json`, `reports/viz-figures.json`; ядра 03/07/12/15 и П1–П2.
- `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md` — только форман (после PASS).

**Разрешённые пути изменений** (тело VIS-63):
`^\.dsh/skills/visual-design/SKILL\.md$`, `^specs/VIS-04\.md$`, `^tests/test_VIS04\.py$`,
`^tests/test_ENV01\.py$`, `^tests/README\.md$`, `^CLAUDE\.md$`, `^dsh/README\.md$`,
`^dsh/plugins/course-pipeline/README\.md$`,
`^dsh/plugins/course-pipeline/assets/(architect|coder|reviewer)\.md$`,
`^dsh/plugins/course-pipeline/assets/skill\.md$`,
`^reports/(coder|tester|reviewer)-VIS-04\.md$`, `^reports/cycles/VIS-04-.*\.json$`.

**Точные строки `ALLOWED_RX` для `tests/test_ENV01.py`** (новый блок; `tests/test_ENV01.py`,
`tests/README.md`, `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md` уже покрыты; `.dsh/`,
`CLAUDE.md`, `dsh/README.md`, `dsh/plugins/.../README.md` и `assets/*.md` в `ALLOWED_RX`
отсутствуют — Ф.4):
```python
# VIS-04 (скилл visual-design и подключение к ролям: ассеты трёх ролей и skill.md плагина,
# CLAUDE.md §9, README плагина/dsh/README — перечни навыков; спека/тест/отчёты/циклы):
r"^\.dsh/skills/visual-design/SKILL\.md$",
r"^specs/VIS-04\.md$",
r"^tests/test_VIS04\.py$",
r"^CLAUDE\.md$",
r"^dsh/README\.md$",
r"^dsh/plugins/course-pipeline/README\.md$",
r"^dsh/plugins/course-pipeline/assets/(architect|coder|reviewer)\.md$",
r"^dsh/plugins/course-pipeline/assets/skill\.md$",
r"^reports/(coder|tester|reviewer)-VIS-04\.md$",
r"^reports/cycles/VIS-04-.*\.json$",
```

## Факты разведки (проверено по файлам/коду)
- **Ф.1 Промпты ролей — в репозитории.** `dsh/plugins/course-pipeline/assets/architect.md`,
  `coder.md`, `tester.md`, `reviewer.md`; `index.js:25-29` читает их при загрузке модуля
  (`asset('architect.md')` …), `:228-248` подставляет `{{TASK}}`/`{{SPEC}}`;
  `cordis.patch.yml:119-136` монтирует плагин и задаёт модели ролей. Установленный плагин —
  **Junction** `C:\Users\Ivano\.dsh\profiles\desktop\node_modules\@local\course-pipeline`
  → `...\Hypothesis-Testing-Course\dsh\plugins\course-pipeline`; в
  `...\profiles\desktop\package.json` строка 22: `"@local/course-pipeline": "link:C:/.../dsh/plugins/course-pipeline"`.
  Править нужно **файлы репо**; копии в DSH-установке нет. После правки `assets/*` хост
  подхватит их только после **перезапуска приложения** (ESM-кеш;
  `dsh/plugins/course-pipeline/README.md:37-38`); `plugin_manager install_bundle --target
  <абс. путь dsh/plugins/course-pipeline>` — только для копийной установки/правки
  `cordis.patch.yml` (README:31-38). Проверка после рестарта — `course_cycle({task,
  dryRun:true})`: в `prompts.architect/coder/reviewer` есть путь скилла (ручной шаг формана).
- **Ф.2 Формат скиллов.** `.dsh/skills/{course-design,lecture-authoring,stats-review}/SKILL.md`
  — 122 / 103 / 129 строк; frontmatter `--- name: … description: … ---` (например,
  `stats-review/SKILL.md:1-4`), затем нумерованные H2-разделы. DSH подхватывает
  `.dsh/skills/*/SKILL.md`. Файла `visual-design` нет.
- **Ф.3 Тестов на скиллы нет.** В `tests/` нет проверок `.dsh/skills/**`; единственное
  упоминание — легаси `tests/test_B01.py:785` (`.claude/skills/lecture-authoring/SKILL.md`
  в его собственном разрешённом списке). `tests/test_Q05.py:1223` проверяет у `CLAUDE.md`
  только §8; `tests/test_B13h.py` `CLAUDE.md` не трогает. `test_VIS04.py` — первый тест скилла.
- **Ф.4 `ALLOWED_RX`.** `tests/test_ENV01.py:444-992` — 372 строки; строк `.dsh/`,
  `CLAUDE.md`, `dsh/README.md`, `dsh/plugins/course-pipeline/README.md`,
  `dsh/plugins/.../assets/*` нет (только `^dsh/plugins/course-pipeline/cordis\.patch\.yml$`,
  стр. 476). `_env_base()` (`:436-441`) берёт родителя первого коммита «ENV-01:»
  (`b8baf4b`); коммит переноса в DSH `8571e98` — его предок, поэтому существующие
  `.dsh/skills/` и `CLAUDE.md` в diff не входят, а их правки VIS-04 войдут. Строк VIS-04/
  `visual-design` нет — нужны все 10 строк §Границы.
- **Ф.5 Подключение ролей сейчас.** `architect.md:16-17` — `course-design` + `stats-review`;
  `coder.md:13` — `lecture-authoring`; `reviewer.md:13` — `stats-review`. Перечни доменных
  навыков по три: `assets/skill.md:63-69`, плагиновый `README.md:15-16`, `dsh/README.md:10-12`,
  `CLAUDE.md:55,123-130`; `SKILLS.md:8,34` всё ещё `.claude/skills/` (легаси).
  `docs/PIPELINE.md:6-16` называет роли/модели, файлов скиллов не перечисляет.
- **Ф.6 `course_viz` (VIS-03, не меняется).** `course_viz/__init__.py:7-26,30-50` —
  8 архетипов (`two_bells`, `power_curve`, `design_plane`, `aa_barometer`,
  `trajectory_boundary`, `forest`, `effect_ci`, `funnel`) и 8 функций ядра (`setup`, `fig`,
  `color`, `title_takeaway`, `stamp_assumption`, `log_axis`, `legend_outside`, `save_pair`);
  `core.py:22-27` — D3 `wide3 (9,0×3,0)`, `wide2 (9,0×4,5)`, `single (9,0×5,0)`,
  `square (5,0×5,0)`; `:32-33` — 13 px на колонку 900 px; `:79-110` `setup`, `:118-126`
  `fig`, `:142-159` заголовок/печать, `:162-193` лог-ось/легенда, `:401` `save_pair`;
  `archetypes.py:63,96,121,151,178,209,249,273` — 8 архетипов. Есть `figures/viz/demo.ipynb`
  (20 ячеек), 16 `figures/viz/demo-*-{light,dark}.svg`, `figures/viz/preview.html` (7211 Б),
  `reports/viz-figures.json`.
- **Ф.7 Захват фигур в корпусе.** `figures/build.py:479-505` — CLI `--lesson` (обязателен),
  `--force`, `--verify`; `:79` принимает `'06'`, `'6'`, `'l06'`; `:320-321` `_cell_id` =
  `metadata.id` или `id` (не `c<индекс>`); `:507-510` cache-hit без правки ноутбука.
  `figures/runner.py:250-284` снимает открытые фигуры (light → restyle → dark),
  `:1508-1545` пишет `<cell_id>-light.svg`/`-dark.svg` и запись манифеста; в л06 81/81
  code-ячеек имеют `id` (`b11-weekly`, `viz_expectation`, …). `TOOL_FILES` — `build.py:37-47`.
- **Ф.8 Стиль/числа.** ADR 0047 ревизия 8: D2 Inter + JetBrains Mono; D3 — четыре
  типоразмера, кегль ≥ 13 px при колонке 900 px; D4 — `h0/h1/target/neutral`, «плохо» =
  `h1`, контраст текста ≥ 4,5:1 в обеих темах (`0047-visual-language.md:79-128`).
  `reviews/visual-style/style-preview.md:78-86`: `target` на белом 2,92:1, `accent` на
  `bg-soft` 4,44:1; D3 8,5 pt → 13,28 px. Это известные исключения токенов, не разрешение
  нарушать 4,5:1 для текста; палитра D4 в VIS-04 не меняется.
- **Ф.9 Мотивы.** `reviews/visual-style/narrative.md:92-107` — 12 сквозных мотивов (жирные
  названия 1–12); §3 — источник каталога; `specs/VIS-03.md` Т.3 — обязательные подписи
  8 архетипов. Сопоставление v1: 1→`two_bells`; 2→`power_curve`/`design_plane`;
  3→`aa_barometer`; 4→`trajectory_boundary`; 5→`funnel`; 6→`aa_barometer` (FPR по
  единицам/кластерам); 7→`power_curve` (кластеры как ось n); 9→`aa_barometer`;
  11→`effect_ci`/`forest`; у 8/10/12 отдельного архетипа нет (12 — сквозная
  `stamp_assumption`). Новый архетип в VIS-04 не выдумывается.
- **Ф.10 Тесты-опоры.** `tests/test_VIS02b.py:204` `vis6_problems` (VIS-6);
  `tests/test_VIS03.py:61-64` `ARCHETYPES`, `:239,332,821` (VIS-9/10/58), `:913` границы;
  `tests/test_VIZ_figures.py:190` `foreign_colors_in_text`, `:1005,1064` VIS-15/16, `:1400`
  slow; `tests/test_VIS06.py` VIS-17/18/50…54; конфиг `tests/viz-figures-config.json`,
  `reports/viz-figures.json`.
- **Ф.11 Номера.** `VIS-12`…`VIS-14` — из бэклога, нигде не использованы; `VIS-60+` в
  репозитории не встречаются (grep) — первый свободный `VIS-60`.

## Требуемый результат

### Т.1. `.dsh/skills/visual-design/SKILL.md` — содержание и структура
YAML-frontmatter как у существующих скиллов:
```yaml
---
name: visual-design
description: <когда загружать: задачи VIS-* и любая правка графической ячейки/фигуры/превью>
---
```
(в `description` — «VIS» и «фигур/графическ»). Объём — ориентир 120–180 строк (у
существующих 103–129), без пересказа ADR целиком.

Обязательные H2-разделы (дословно; VIS-60):
```markdown
## 1. Когда загружать
## 2. Принципы
## 3. Каталог «мотив → архетип → обязательные подписи»
## 4. Паттерн графической ячейки
## 5. Чек-лист инвариантами, а не на глаз
## 6. Чего не делать
```
Содержание (токены обязательны, регистр не важен; VIS-60):
1. **Когда загружать:** задачи VIS-* и любая правка графической ячейки/фигуры/превью;
   архитектор — до спеки, кодер — до правки, ревьюер — при приёмке; не для текста.
2. **Принципы:** «одна идея на фигуру»; «заголовок-вывод» (`title_takeaway`; не «График 1»);
   «подписи осей» с единицами, «без заглушек» (`x`/`value`), лог-ось — `log_axis` с пометкой
   «(лог. шкала)»; «печать допущения» (`stamp_assumption`, «свойство модели, не константа»);
   «обе темы» — light/dark из одного вызова (`save_pair`/раннер), данные не перекрашиваются;
   кегль `13 px` при колонке 900 px (D3, `fig(kind)`/`setup`); контраст текста `4,5:1` в
   обеих темах (ADR 0047 D4; известные исключения `target`/`accent` — не текст, палитра не
   меняется); цвет — не единственный канал (маркер/штрих/подпись); цвета только через
   `color(role)` (`h0`, `h1`, `target`, `neutral`); легенда снаружи (`legend_outside`);
   число в подписи/абзаце — из вывода ячейки; библиотека только рисует / «не считает»
   (VIS-11).
3. **Каталог** — таблица Т.2 + ссылки на `specs/VIS-03.md` Т.3 и `narrative.md` §3.
4. **Паттерн графической ячейки** (для VIS-07/VIS-08; в VIS-04 только описан): код
   ячейки считает статистику и передаёт готовые массивы; `import course_viz` (например,
   `import course_viz as cv`); расчёт — в ноутбуке; у ячейки **устойчивый** `id`
   (top-level `id`/`metadata.id`, например `l06-design-plane`), не `c<индекс>`, не
   переименовывать (от него имена `<id>-light.svg`/`-dark.svg` и запись манифеста);
   ячейка показывает фигуру выводом (`fig`/`plt.show()`), `course_viz` применяет
   `setup('light')` сам; в ячейке занятия **не** вызывать `save_pair(save=...)` и не ставить
   `setup('dark')` — пару снимает `figures/runner.py` при сборке; `save=` — для автономных
   генераторов (демо); после правки — `python figures/build.py --lesson <slug>` (slug:
   `06`/`6`/`l06`; Docker `course-tests`), свежесть — `--lesson <slug> --verify`; манифест
   `figures/<slug>/manifest.json` и `reports/viz-figures.json` руками не править; правка
   ноутбука — только JSON-моделью; новые ячейки — дополнения, существующие не менять (VIS-19).
5. **Чек-лист** — таблица «требование → машинная проверка»: ссылки на
   `tests/test_VIS02b.py` (`VIS-6`), `tests/test_VIS03.py` (`VIS-9`, `VIS-10`, `VIS-58`),
   `tests/test_VIZ_figures.py` (`VIS-16`, `reports/viz-figures.json`), `tests/test_VIS06.py`
   (`VIS-18`), будущие `VIS-19`/`VIS-20`; `figures/build.py --lesson`/`--verify`;
   `title_takeaway`, `stamp_assumption`, `log_axis`, `legend_outside` и отсутствие
   заглушек осей — по исходнику/тестам, **не на глаз**; фраза «модель картинки не видит»;
   «одна идея»/эстетика — критерий спеки/ревью, не автотест; человеческая приёмка — по
   `figures/viz/preview.html`/сайту.
6. **Чего не делать:** не считать статистику в `course_viz` (VIS-11: без scipy/pandas/
   numpy.random); не хардкодить `hex` (только `color(role)`/токены); не менять `course_viz`
   в VIS-04 (нехватка API — VIS-07/отдельная задача); не менять ноутбуки ядра
   `03/07/12/15` и `П1–П2` сверх разрешённого спекой; не добавлять зависимости; не менять
   `TOOL_FILES`/`figures/runner.py`/`restyle*` (STALE 24 манифестов) и не перевыгонять; не
   править ADR 0047/`design/tokens.json`; не править тесты-стражи VIS-01/02b/03/05/06; не
   «улучшать заодно»; не `save_pair(save=...)`/`setup('dark')` в ячейке занятия. Во всём
   файле нет hex-литерала `#rrggbb`.

### Т.2. Каталог «мотив → архетип → обязательные подписи» (§3 скилла)
Таблица из 12 строк: «Мотив» — **дословно** жирное название из `narrative.md` §3 (без `**`);
«Архетип» — только имена `course_viz` в обратных кавычках (8, у мотивов без архетипа «—»,
без имён в кавычках); «Обязательные подписи» — токены ниже. Каноническая таблица:

| № | Мотив (`narrative.md` §3) | Архетип `course_viz` | Обязательные подписи |
|---|---|---|---|
| 1 | Два распределения H0/H1 и зона перекрытия | `two_bells` | `title_takeaway`; оси «θ», «плотность»; `stamp_assumption`; `legend_outside` |
| 2 | Обмен α / β / n / MDE | `power_curve`, `design_plane` | `title_takeaway`; `power_curve`: оси «n», «мощность», `log_axis` при n на декадах, `legend_outside`; `design_plane`: оси «n», «MDE», colorbar, `stamp_assumption` |
| 3 | Прямая честности: p-value при H0 равномерен / A/A держит 5% | `aa_barometer` | `title_takeaway`; оси «метод», «доля ложных срабатываний»; линия α (`nominal`); `stamp_assumption` |
| 4 | Подглядывание и инфляция α; граница и траектория | `trajectory_boundary` | `title_takeaway`; оси «доля данных», «статистика»; `stamp_assumption` |
| 5 | Отбор по значимости: победители завышены | `funnel` | `title_takeaway`; оси «эффект», «SE»; `stamp_assumption` |
| 6 | Единица рандомизации = единица анализа; зависимость сжимает SE | `aa_barometer` | `title_takeaway`; оси «метод/единица», «доля ложных срабатываний»; `stamp_assumption` |
| 7 | Мощность покупается кластерами, а не пользователями | `power_curve` | `title_takeaway`; ось «n (кластеры)», «мощность»; `log_axis` при n на декадах; `legend_outside` |
| 8 | Цена дизайна в деньгах и времени | — | Архетипа v1 нет; ROI-счётчик — таблица/абзац; новый архетип не выдумывать |
| 9 | Ловушка → цифры на A/A → правило | `aa_barometer` | `title_takeaway`; оси; `stamp_assumption`; линия α |
| 10 | Компромисс смещение ↔ дисперсия | — | Архетипа v1 нет; не выдумывать |
| 11 | Что отчитывать: интервал, не p | `effect_ci`, `forest` | `title_takeaway`; ось «эффект»; `legend_outside`; у `effect_ci` — заголовок «интервал, не p» |
| 12 | Честные оговорки: «модель игрушечная», «не переносить цифры» | — (сквозной) | `stamp_assumption` («свойство модели, не константа») на всех архетипах, где модель игрушечная |

Тест VIS-61 ищет в колонке «Обязательные подписи» строк с архетипом (без учёта регистра):
`two_bells` — `title_takeaway`, `stamp_assumption`, `legend_outside`, «θ», «плотность»;
`power_curve` — `title_takeaway`, `legend_outside`, `log_axis`, «мощность»; `design_plane` —
`title_takeaway`, `stamp_assumption`, `colorbar`, «MDE»; `aa_barometer` — `title_takeaway`,
`stamp_assumption`, «доля ложных срабатываний»; `trajectory_boundary` — `title_takeaway`,
`stamp_assumption`, «доля данных»; `funnel` — `title_takeaway`, `stamp_assumption`, «SE»;
`effect_ci` — `title_takeaway`, `legend_outside`, «эффект», «интервал, не p»; `forest` —
`title_takeaway`, `legend_outside`, «эффект».

### Т.3. Подключение к ролям и документации
- `assets/architect.md` (после п. 2 «Что делать»), `coder.md` (после п. 2), `reviewer.md`
  (после п. 2): пункт «Для задач `VIS-*` и любой правки графической ячейки загрузи и
  выполни скилл `.dsh/skills/visual-design/SKILL.md`» (путь обязателен; «VIS» и
  «графическ» — в том же абзаце). `tester.md` не меняется.
- `assets/skill.md` — в «Доменные навыки» (стр. 63–69) пункт `visual-design` («задачи VIS-*
  и правка графических ячеек»).
- `CLAUDE.md` §9: строка таблицы (формат таблицы §9):
  ```
  | `.dsh/skills/visual-design/` | Визуальный язык фигур: архетипы, подписи, обе темы, инварианты |
  ```
  и абзац после таблицы: «архитектор, кодер и ревьюер дополнительно берут `visual-design`
  для задач VIS и любой правки графической ячейки». §4 (стр. 55): в описании `.dsh/skills/`
  добавить «визуальный дизайн фигур». Иных правок `CLAUDE.md` нет.
- `dsh/README.md` (стр. 10–12) и `dsh/plugins/course-pipeline/README.md` (стр. 15–16):
  добавить `visual-design` в перечень доменных навыков.
- **Промпты ролей физически в репо** (Ф.1): правка этих файлов — и есть подключение; копий
  в DSH-установке нет (Junction). После правки — **перезапуск приложения**; форман (вне
  тестов) проверяет `course_cycle({task, dryRun:true})` → `prompts.architect/coder/reviewer`;
  для копийной установки на другой машине — `plugin_manager install_bundle --target
  <абс. путь dsh/plugins/course-pipeline>` + рестарт.

### Т.4. Тесты `tests/test_VIS04.py` и учётные файлы
Новый файл: VIS-12/13/14/60…63, детекторы мутантов (убрана строка/ссылка/архетип/путь →
красный), синтетические git-границы по образцу `tests/test_VIS03.py:855-1049`.
`tests/test_ENV01.py` — блок `ALLOWED_RX` (§Границы); `tests/README.md` — строка про
`test_VIS04.py`; `docs/PROGRESS.md`/бэклог — форман; ADR не нужен.

### Т.5. Границы и замороженные артефакты
Дифф задачи не содержит путей из «Не входит»: 24 ноутбука, `course_viz/**`,
`figures/**` (включая `figures/viz/**`, `TOOL_FILES`), `design/**`, `env/**`, `site/**`,
ADR, тесты-стражи, `SKILLS.md`, `docs/PIPELINE.md`, `docs/HANDOFF.md`, `README.md`,
`IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`. Манифесты (24), `tool_sha256`, `course_viz`
не меняются; перевыгонки нет; `site/build_site.py` и `design/build_tokens.py --check`
остаются зелёными.

## Критерии приёмки
1. **VIS-12/60:** `.dsh/skills/visual-design/SKILL.md` есть; frontmatter `name:
   visual-design` + непустой `description` с «VIS» и «фигур/графическ»; 6 дословных
   H2-разделов; токены §Т.1; нет `#rrggbb`.
2. **VIS-61:** 12 строк каталога с дословными названиями мотивов `narrative.md` §3;
   имена в колонке «Архетип» — ровно 8 архетипов; обязательные токены подписей §Т.2 есть.
3. **VIS-62:** имена API/архетипов в скилле ⊆ `course_viz.__all__` и есть все 16; скилл
   упоминает и эти пути существуют: `course_viz/`, `design/tokens.json`,
   `figures/build.py`, `figures/viz/demo.ipynb`, `figures/viz/preview.html`,
   `reports/viz-figures.json`, `tests/test_VIS02b.py`, `tests/test_VIS03.py`,
   `tests/test_VIZ_figures.py`, `tests/test_VIS06.py`; `figures/build.py` содержит
   `--lesson`; ID `VIS-6/9/10/16/18/19/20` есть в скилле и в репозитории; в §5 есть
   «модель картинки не видит».
4. **VIS-13:** три ассета содержат точный путь скилла и в том же абзаце «VIS» и
   «графическ»; `index.js:25-29` читает эти ассеты; `tester.md` не изменён; `skill.md`
   упоминает `visual-design`.
5. **VIS-14:** `CLAUDE.md` §9 — строка `.dsh/skills/visual-design/` и абзац с
   `visual-design`; §4 упоминает визуальный дизайн; `dsh/README.md` и README плагина
   содержат `visual-design`; иных правок `CLAUDE.md` нет.
6. **VIS-63:** дифф START..<закрывающий> ⊆ разрешённых путей; путей из «Не входит» нет;
   `inherited = BASE..START` ⊆ {`specs/VIS-04.md`, `tests/test_ENV01.py`,
   `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`}; `full = inherited ∪ task`; закрывающий
   коммит замораживает конец; детекторы работают; в `tests/test_ENV01.py` — все 10 строк
   `ALLOWED_RX`.
7. **Регресс** (Docker `course-tests`; нативный pytest на этой машине не используется):
   `test_VIS04.py`, `test_ENV01.py`, быстрый набор `test_VIS01/02b/03/VIZ_figures/VIS06/Q05`
   зелёные (slow не запускать); `site/build_site.py` rc 0; `design/build_tokens.py --check`
   rc 0; `reports/viz-figures.json` байт-равен.
8. Один коммит кодера `VIS-04: …`; отчёты `reports/*-VIS-04.md`; статус/итог в бэклоге и
   `docs/PROGRESS.md` — форман после PASS.
9. Ручная проверка формана после перезапуска DSH: скилл виден в каталоге навыков,
   `course_cycle({task:"VIS-04", dryRun:true})` отдаёт промпты трёх ролей с путём скилла
   (состояние хоста; тесты репо этого не проверяют).

## Инварианты для тестов
Нумерация: `VIS-12`…`VIS-14` — из бэклога; новые — `VIS-60`…`VIS-63` (первый свободный —
`VIS-60`, Ф.11). Один инвариант — минимум один тест с ID в имени.

- **VIS-12** (структурный, fast): `.dsh/skills/visual-design/SKILL.md` есть и непуст;
  YAML-frontmatter (первый блок `---…---`) содержит `name: visual-design` и непустой
  `description`; тело содержит `course_viz`. Детектор: нет frontmatter/пустой description/
  нет `course_viz` → проблема.
- **VIS-13** (структурный, fast): три ассета существуют; каждый содержит точный путь
  `.dsh/skills/visual-design/SKILL.md` и в том же абзаце «VIS» и «графическ» (без учёта
  регистра); `index.js` содержит `asset('architect.md')`, `asset('coder.md')`,
  `asset('reviewer.md')`; `assets/skill.md` содержит `visual-design`. Детектор: убрать
  упоминание из ассета → проблема.
- **VIS-14** (структурный, fast): `CLAUDE.md` §9 (между `## 9.` и `## 10.`) содержит
  строку таблицы с `.dsh/skills/visual-design/` (в обратных кавычках) и `visual-design` в
  абзаце об обязательных скиллах (архитектор/кодер/ревьюер, VIS/графические ячейки);
  §4 содержит «визуальн» в строке `.dsh/skills/`; `dsh/README.md` содержит
  `.dsh/skills/visual-design/`; README плагина содержит `visual-design`. Детектор: убрать
  строку из §9 → проблема.
- **VIS-60** (контентный, fast): 6 дословных H2-заголовков; в §1 — «VIS», «графическ»;
  в §2 — «одна идея», «заголовок-вывод», «подписи осей», «без заглушек», «печать
  допущения», «обе темы», `13 px`, `4[.,]5:1`, `title_takeaway`, `stamp_assumption`,
  `log_axis`, `legend_outside`, `save_pair`, `color(role)`, «не считает»/«только рисует»;
  в §4 — `import course_viz`, «устойчив», `figures/build.py`, `--lesson`,
  `figures/runner.py`, `save_pair`; в §6 — `hex`, `TOOL_FILES`, «зависимост»,
  «03/07/12/15», «П1–П2», `course_viz`; во всём файле нет `#[0-9a-fA-F]{6}`. Детектор:
  удалить обязательный токен → проблема.
- **VIS-61** (контентный, fast): разбор §3: 12 строк с номерами 1–12; в колонке «Мотив» —
  дословные названия всех 12 мотивов из `narrative.md` §3 (тест извлекает жирные названия
  из `narrative.md:92-107`); в колонке «Архетип» — обратные кавычки только с 8 именами из
  `course_viz` (каждое хотя бы раз); в колонке «Обязательные подписи» строк с архетипом —
  токены §Т.2. Детектор: убрать строку/архетип/токен → проблема.
- **VIS-62** (контентный/структурный, fast): backticked-имена API/архетипов в скилле ⊆
  `course_viz.__all__` и есть все 16; скилл упоминает и эти пути существуют (список
  §Критерии 3; пути с `<...>`/`*` не файлы); `figures/build.py` содержит `--lesson`; ID
  `VIS-6/9/10/16/18/19/20` есть в скилле и в `IMPROVEMENT-BACKLOG.md`/`specs/`; в §5 есть
  «модель картинки не видит». Детектор: подменить путь/имя на несуществующее → проблема.
- **VIS-63** (структурный, fast): BASE=`15f7c63`; START — первый коммит после BASE,
  добавивший `specs/VIS-04.md`; closing — первый после START, добавивший
  `tests/test_VIS04.py`; `_task_paths` = diff START..closing (или START..HEAD до closing);
  `outside_allowed == []`, `in_forbidden == []`; `inherited ⊆` 4 файла §Критерии 6;
  `full(BASE..closing) == inherited ∪ task`; закрывающий коммит замораживает конец.
  FORBIDDEN: `^1\. Дизайн и анализ экспериментов/`, `^course_viz/`, `^figures/`,
  `^design/`, `^env/`, `^site/`, `^docs/decisions/`, `^README\.md$`, `^SKILLS\.md$`,
  `^docs/PIPELINE\.md$`, `^docs/HANDOFF\.md$`, `^IMPROVEMENT-BACKLOG\.md$`,
  `^docs/PROGRESS\.md$`, `^tests/test_VIS01\.py$`, `^tests/test_VIS02b\.py$`,
  `^tests/test_VIS03\.py$`, `^tests/test_VIZ_figures\.py$`, `^tests/test_VIS06\.py$`,
  `^tests/viz-figures-config\.json$`, `^tests/fixtures/viz-figures-.*\.json$`,
  `^reports/viz-figures\.json$`,
  `^dsh/plugins/course-pipeline/(index\.js|assets/cycle\.js|cordis\.patch\.yml|package\.json)$`,
  `^dsh/plugins/course-pipeline/assets/tester\.md$`. Детекторы списков и синтетической
  истории — по образцу `tests/test_VIS03.py:855-1049`.

## Математическая корректность
Математика курса не меняется; статистика в скилле не считается (VIS-11). Числа скилла —
свойства дизайн-системы, называть корректно:
- **Кегль `13 px`** — расчётный при рендере в колонку 900 px (D3: `pt = 13 × width_pt / 900`;
  `course_viz/core.py:32-33,71-76`; VIS-6); не обещать 13 px в любом масштабе.
- **Контраст `4,5:1`** — порог WCAG AA **для текста** в обеих темах (ADR 0047 D4). Токены
  данных — не текст: `target` на белом 2,92:1, `accent` на `bg-soft` 4,44:1
  (`style-preview.md:78-86`) — известные исключения; скилл не утверждает, что вся палитра
  ≥ 4,5:1, и не меняет токены в VIS-04.
- **Aspect** D3 {3,0; 2,0; 1,8; 1,0} ±0,1 (`course_viz/core.py:22-27`); «мощность = площадь» —
  геометрическая заливка готовых кривых, не интегрирование и не проверка гипотезы (VIS-03).
Скилл не вводит новых статистических утверждений; условия применимости и числа — по
`stats-review` (число — из вывода ячейки).

## План изменений
1. Кодер: `.dsh/skills/visual-design/SKILL.md` (Т.1–Т.2).
2. Кодер: правки Т.3 — три ассета ролей + `assets/skill.md`, `CLAUDE.md` (§4/§9),
   `dsh/README.md`, README плагина; 10 строк `ALLOWED_RX`; `tests/test_VIS04.py`;
   `tests/README.md`.
3. Тестер (Docker `course-tests`, точечно): `test_VIS04.py`, `test_ENV01.py`, быстрый
   регресс `test_VIS01/02b/03/VIZ_figures/VIS06/Q05`; slow не запускать; проверить
   `reports/viz-figures.json` байт-равен, 24 манифеста свежие, `site/build_site.py` rc 0,
   `design/build_tokens.py --check` rc 0, детекторы мутантов.
4. Ревьюер: PASS по критериям 1–8 (не «тесты зелёные»); сверить каталог с `narrative.md` §3
   и VIS-03 Т.3; границы — с §Границы; отметить ручной шаг формана (критерий 9).
5. Форман: после PASS — PROGRESS/бэклог; перезапуск DSH и `dryRun`; `install_bundle` —
   только если бандл не link.

## Риски и как их снять
- **Промпты в хосте закешированы.** `index.js:25-29` читает ассеты при импорте: правка
  репо не меняет промпты запущенного DSH. Снятие: рестарт после коммита; ручной `dryRun`
  (критерий 9); VIS-13 проверяет репо-ассеты и `index.js`, в отчёте — честно, что живой хост
  не проверен. Junction подтверждён (Ф.1); `install_bundle` — для копийной установки.
- **ENV-01E whitelist.** Без 10 строк новый набор красный (Ф.4). Снятие: точные строки
  §Границы; VIS-63 независимо проверяет разрешённые пути; `test_ENV01.py` — только
  добавление строк.
- **Правка `CLAUDE.md`.** Меняются только §4 (стр. 55) и §9 (стр. 123–130); `test_Q05.py:1223`
  проверяет §8 (не задет); VIS-14 ловит строку/абзац; ревьюер сверяет дифф.
- **Раздувание/дубль ADR.** Ориентир 120–180 строк (существующие 103–129); каталог —
  таблица, остальное — ссылки на ADR/спеку/тесты.
- **«Чек-лист инвариантами» шире машинной проверки.** «Одна идея»/эстетика автотестом не
  проверяются; скилл обязан это сказать и не подменять проверку фразой «выглядит хорошо»;
  машинные пункты — ссылки на реальные тесты (VIS-62), ручная приёмка — по превью/сайту.
- **Нехватка API `course_viz`.** Для мотивов 8/10 (и частично 12) архетипа v1 нет;
  `course_viz` не меняется — в каталоге «—», новый архетип — отдельной задачей. VIS-61
  требует ровно 8 архетипов, «—» допустим.
- **Легаси-списки.** `SKILLS.md` (`.claude/skills/`, три навыка), `docs/PIPELINE.md`,
  `docs/HANDOFF.md` не правятся (вне границ): канон — `CLAUDE.md` §9, синхронизированы
  `dsh/README.md` и README плагина; кандидат отдельной задачи — привести `SKILLS.md` к
  `.dsh/skills/` и четырём навыкам.
- **Унаследованный коммит спеки.** Коммит спеки может включить ENV-01/бэклог/PROGRESS;
  VIS-63 вычисляет inherited из git и допускает только 4 файла (не жёсткое равенство);
  лишнее в inherited — FAIL, списки не подгонять.

## Что НЕ делается
- Не правятся ноутбуки (VIS-07/VIS-08), `figures/**`, `course_viz/**`, `design/**`,
  `env/**`, `site/**`, ADR (в т.ч. 0047), `docs/PIPELINE.md`, `docs/HANDOFF.md`,
  `SKILLS.md`, `README.md`; не меняются `TOOL_FILES`, манифесты, перевыгонки нет.
- Не меняются тесты-стражи VIS-01/02b/03/05/06, `tests/viz-figures-*`,
  `reports/viz-figures.json`; не добавляются зависимости; не правится код плагина и
  `assets/tester.md`, модели ролей; бэклог/PROGRESS — только форман.
- Не создаются фигуры; визуальная приёмка «на глаз» не является доказательством.

## Документация
- `docs/PROGRESS.md` (форман): VIS-04 done — скилл (6 разделов, каталог 12→8, паттерн
  ячейки, чек-лист); ассеты трёх ролей + skill.md, `CLAUDE.md` §4/§9, README плагина/dsh;
  тесты VIS-12/13/14/60…63; ALLOWED_RX +10 строк; рестарт/dryRun — ручной шаг.
- `IMPROVEMENT-BACKLOG.md` (форман): VIS-04 done и итог; пометка «промпты ролей — в репо
  (link), рестарт для подхвата; `SKILLS.md` — легаси вне VIS-04».
- `tests/README.md` — `test_VIS04.py`. ADR не требуется (решений заказчика нет).

## Открытые вопросы
Не блокирующие: (1) точные формулировки пунктов в трёх ассетах (смысл/путь/триггер
обязательны); (2) длина SKILL.md в пределах ориентира; (3) синхронизация `SKILLS.md` и
снимков `docs/PIPELINE.md`/`docs/HANDOFF.md` — отдельной задачей, в VIS-04 не правятся.
