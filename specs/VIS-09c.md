> **Отменено ADR 0061** (P1-06: презентационный слой удалён).

# VIS-09c: разметка `metadata.slideshow` пилотных лекций 02 и 16 + перевыгонка фигур

## Зачем

VIS-09b собрал механику колоды презентации (`deck`/`deck_slides`, `split: auto|marked`, `draft`, раскладка
`layout` на сборке, вид «Слайды» с переключением), но ни один из 24 ноутбуков не размечен — все 24 живут как
`split: auto, draft: true` («черновая разбивка — не для показа», 513 слайдов 1:1 к чтению). 09c — финальный шаг
пилота: разметить **ровно две лекции — 02 и 16** (`metadata.slideshow` существующих ячеек, без новых ячеек и
`notes`), перевыгнать их фигуры и доказать, что режим «Слайды» показывает у этих занятий настоящую колоду
(без пометки draft), а 16 — forest plot-«герой». Остальные 22 занятия остаются auto/draft до отдельной задачи
разметки; 06/07/09 (пилот фигур VIS-06/VIS-07) в 09c не размечаются.

## Статус и зависимости

- **Статус:** todo → in progress. **Зависит от:** VIS-09a (закрыт), VIS-02 (закрыт), VIS-09b (закрыт — колода и
  вид реализованы), VIS-06/VIS-07 (закрыты — перевыгонка фигур пилота уже совместима; порядок «после VIS-06/08»
  из 09a фактически выполнен). ADR 0034 D3.1 / 0047 D8 — **не в этой задаче** (отдельная мелкая задача, 09b Т.7).
- **База разведки:** HEAD `2758875`, ветка `autonomous-merged`. База границ диффа — коммит, предшествующий первому
  изменению по задаче (фиксирует кодер как `START`, по образцу VIS-06/VIS-02b/VIS-09b).

## Границы

**Входит (VIS-09c):**
1. `specs/VIS-09c.md`, `reports/{coder,tester,reviewer}-VIS-09c.md`, `reports/cycles/VIS-09c-*.json`.
2. Ноутбуки `1. Дизайн и анализ экспериментов/02. …/lecture.ipynb` и `16. …/lecture.ipynb` — **только**
   `metadata.slideshow` существующих ячеек (`slide_type ∈ {slide, subslide, fragment}`; `skip`/`notes` не
   используются). `source`/`outputs`/`cell_type`/`id`/`execution_count` не меняются; новых ячеек нет.
3. `figures/l02/**`, `figures/l16/**` — перевыгонкой `python figures/build.py --lesson 2` и `--lesson 16`
   (образ `course-tests`, build.py сам поднимает docker). Меняется `manifest.json` (`notebook_sha256`,
   `cache_key`); SVG/PNG, `numbers.md`, `run-outputs.json` — **байт-идентичны** (разметка не меняет код/шрифт).
4. `tests/test_VIS09c.py` (новый), `tests/test_VIS09b.py` (ре-бейзлайн одной функции, см. Т.6),
   `tests/test_AI_core_untouched.py` (новый слой для л02, см. Т.7 — обязательное расширение, не ослабление),
   `tests/test_ENV01.py` (4 строки `ALLOWED_RX`), `tests/README.md`.
5. `reports/viz-figures.json` — **не меняется** (фигур не прибавилось; проверить, что перевыгонка не изменила
   SVG-байты → отчёт байт-идентичен).

**Не входит (запрещено):**
- Правка `source`/`outputs`/`cell_type` существующих ячеек, добавление/удаление ячеек, `notes`-ячейки, `skip`.
- Второй текст слайдов вне ноутбука; числа, набранные руками.
- Ядро 03/07/12/15 и П1–П2 — не трогается вовсе (VIS-33).
- `env/**` (в т.ч. `env/build.py`, `env/js/*`, `env/*.html`), `design/**`, `course_viz/**`, `figures/build.py`,
  `figures/runner.py`, `figures/restyle*.py`, `TOOL_FILES`, `site/**` (в т.ч. `site/build_site.py`).
- Разметка 06/07/09 и прочих занятий; presenter/audience и их тесты; ADR `docs/decisions/**` (D3.1/D8 — отдельно);
  бэклог/`docs/PROGRESS.md` — только форман.

**Разрешённые пути изменений** (тело граничного теста VIS-81):
```
^specs/VIS-09c\.md$
^1\. Дизайн и анализ экспериментов/02[^/]*/lecture\.ipynb$
^1\. Дизайн и анализ экспериментов/16[^/]*/lecture\.ipynb$
^figures/l02/
^figures/l16/
^tests/test_VIS09c\.py$
^tests/test_VIS09b\.py$
^tests/test_AI_core_untouched\.py$
^tests/test_ENV01\.py$
^tests/README\.md$
^reports/(coder|tester|reviewer)-VIS-09c\.md$
^reports/cycles/VIS-09c-.*\.json$
^reports/viz-figures\.json$    # только если перевыгонка реально изменила отчёт (ожидается — нет)
```
`IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md` — только форман.

## Факты разведки (числа и строки — из кода/файлов на HEAD `2758875`)

| # | Факт | Значение / источник |
|---|---|---|
| Ф.1 | Модель колоды | `env/build.py:26` `SLIDE_TYPES = ('slide','subslide','fragment','skip','notes')`; `:411` `mode = 'marked' if 'slide' in slide_types else 'auto'`; `:660` `_deck_marked_slides` — marked-слайды только из помеченных (`slide`/`subslide`/`fragment`); `:693` `_build_deck` → `{'split', 'draft': mode=='auto', 'slides'}`; `:646` `_deck_layout` → `title/hero/columns/text`; `:1516` `deck_slides = len(data['deck']['slides'])` в `env/manifest.json`; `:1527` `data_split` |
| Ф.2 | Страж фигур | `env/build.py:1009-1013` `BuildError` при `manifest.notebook_sha256 != sha256(ноутбука)` («пересоберите фигуры») |
| Ф.3 | Валидатор метаданных | `env/build.py:158-183` `_cell_meta` закрывает `slide_type ∈ SLIDE_TYPES`; прочие ключи `metadata` не валидируются |
| Ф.4 | Ноутбук 02 | 117 ячеек; `metadata.slideshow` = 0; фигурных ячеек (записи `figures/l02/manifest.json`) 15 cell-id (c15, c18, E2tV7JY0ibGs, 2GdBVwDU2DAP, c41, uDE0R3oOeeMP, iGIwYXzdEJtL×2, JNAjYPDtFpqr, wSztvHafQ2z0×2, c77, Cqjv9hNrZXpa×2, b14-plot, ccHNAKI-eeR2, l02-peeking-pvalue×2, c101); interact: c34, c40 |
| Ф.5 | Ноутбук 16 | 71 ячейка; `metadata.slideshow` = 0; фигурных ячеек 11 (gen014, gen026, l16-fisher-pairs/cloud/swap/region/region-0051, gen042, gen048, **b10d-estimate** — forest plot, b10d-funnel); interact: gen012, gen046 |
| Ф.6 | Forest plot-«герой» 16 | `figures/l16/manifest.json` cell `b10d-estimate` → `b10d-estimate-light.svg`/`-dark.svg` (лесной график корпуса, `combine_effects`); markdown-итог — `b10d-estimate-res-md` («Средний эффект … μ̂=0.01237 … I²=57.4%») |
| Ф.7 | Ядро AI-04 | `tests/test_AI_core_untouched.py:135` `CORE_KEYS = ["01","02","03","04","05","06","07","08","П1","П2"]` — **л02 ВХОДИТ в CORE_KEYS** (критерий 1, `:3451`); `:136` `CALC_KEYS = ["П3","П4"]`; `:231` `ADR_CORE = ("03","07","12","15","П1","П2")` (это «ядро» VIS-33 — л02/л16 НЕ входят). л16 вне CORE_KEYS/CALC_KEYS/ADR_CORE |
| Ф.8 | Механизм слоя ядра | `test_AI_core_untouched.py:856-882` `_pinned_cell_errors` — флагит любой `metadata`-дифф (`k не в (outputs, source, id, cell_type) и b[k] != h[k]`); существующие слои (ENV-42a/43/38/67, VIS-07) допускают только `source`/`outputs`; **`metadata.slideshow` нигде не допущен** → нужен новый слой |
| Ф.9 | ENV-01 белый список | `tests/test_ENV01.py:444` `ALLOWED_RX` уже содержит `^figures/` (`:477`), lecture 02 (`:483` `0[1-57-9]`) и 16 (`:484` `1[0-7]`); `:1044` `nb_allowed` покрывает `0[1-9]/lecture` и `1[0-7]/lecture`; `test_AI_core_untouched.py` — `:579`. Новых строк — ровно 4 (VIS-09c) |
| Ф.10 | `test_VIS09b.py` «все 24 auto/draft» | `:668` `all(d['deck']['split'] == 'auto' and d['deck']['draft'] is True …)`; `:669` `sum(deck_slides) == 513`; `:672` `deck_slides == len(data['deck']['slides']) == len(data['slides'])` — **эти три строки краснеют** после 09c (02/16 marked) |
| Ф.11 | VIS-70/VIS-71 не краснеют | `test_VIS09b.py:68-69` `TASK_START='54b4ff4'`, `ROUND2_CLOSING='ee2d221'` — дифф заморожен на теме `^VIS-09b:`; 09c-коммиты (`^VIS-09c:`) в него не входят. VIS-71 проверяет чтение (`slides`=513), свежесть 24 манифестов (`tool_sha256` единый) и «фигурные манифесты не в диффе **VIS-09b**» — всё остаётся зелёным |
| Ф.12 | Фигурные манифесты/эталоны | `figures/l02/manifest.json` `notebook_sha256=dfb9aa9b…`, `tool_sha256=25a05e1e…1cfa`; `figures/l16/manifest.json` `notebook_sha256=269c4220…`, тот же `tool_sha256`. `tests/test_ENV58.py:82` `C101_SHA256` (l02/c101) light `e575a4ca…`/dark `a822d462…`; `tests/test_ENV29c.py:49` `GEN026_SHA` (l16/gen026) dark `9f1a26c9…` — байты SVG, при перевыгонке не меняются |
| Ф.13 | Отчёт фигур | `reports/viz-figures.json` `totals`: `static_figures=207`, `interact_sets=35`, `lessons_with_figures=23`, `svg_files=1252`; l02 `static_figures=19`, `interact_sets=2`. Отчёт не считает `deck` → не меняется |
| Ф.14 | Номер инварианта | VIS-76 занят (VIS-10, `tests/test_VIS10.py`); первый свободный — **VIS-77** |

## Требуемый результат

### Т.1. Разметка — только `metadata.slideshow`, без изменения чтения

Для 02 и 16 добавляется `metadata.slideshow = {"slide_type": <role>}` помеченным ячейкам (таблица Т.2). Для всех
помеченных ячеек выполняются жёсткие ограничения:
- `source`, `outputs`, `cell_type`, `id` (top-level и `metadata.id`), `execution_count`, прочие ключи `metadata`
  (кроме `slideshow`) — **байт-в-байт равны** состоянию до разметки (база 09c);
- новые ячейки не добавляются, существующие не удаляются, порядок не меняется;
- `notes`/`skip` не используются (`slide_type ∉ {notes, skip}`);
- роли только `slide`, `subslide`, `fragment`; `subslide` — только если реально нужен шаг с родителем (в колоде он
  даёт отдельный слайд); в 02/16 достаточно `slide` + `fragment`.

Правка выполняется JSON-моделью (stdlib `json`/без nbformat — CLAUDE.md §8); результат — изменённый файл ноутбука
с добавленным ключом `metadata.slideshow` только у перечисленных ячеек.

### Т.2. Конкретный план разметки (по id ячеек)

Правила (из VIS-09a Т.4/Т.5 и SKILL `visual-design` §2): слайд начинает markdown-ячейка с ATX-заголовком
(её заголовок = заголовок слайда; новый заголовок не пишется); одна мысль на слайд — одна фигура-герой или один
вывод; фигура идёт с существующим абзацем «что показывает вывод» (числа — из выводов); код на слайде не
показывается (code-ячейки входят в колоду, рендер слайда выводит только фигуру/вывод); `skip` не используется.
Техническая оговорка: заголовок слайда берётся из **первой строки** `source` markdown-ячейки (`_is_atx`/
`_atx_title`, `env/build.py:144-155`); у ячейки `c111` («### Итоги») `source` начинается с пустой строки, поэтому её
заголовок вычислится как «Слайд N+1» — это осознанно допустимо (кодер фиксирует в отчёте), не дефект.

**Лекция 02** — ~20 слайдов (слайд-старты `slide`, остальное — `fragment`):

| ячейка (id) | роль | что на слайде |
|---|---|---|
| `c0` | slide | титул «02. Введение в тестирование гипотез и дизайн A/B» (+ план занятия из той же ячейки) |
| `pCN3YAobmTzY` | slide | «Идеальное тестирование» |
| `uXne4pn7mQgA` | fragment | «Рандомизированный эксперимент и почему ему можно верить» (тезис) |
| `rSIMbd32tDQs` | slide | «Пайплайн тестирования гипотез» |
| `TuElxZDcuxFN` | slide | «Виды тестов» |
| `R-nEelZILGkU` | slide | «Цель тестирования» |
| `c15` | fragment | фигура-герой: ДИ Equivalence/Superiority/Non-inferiority |
| `Yu17ZIC7SgiU` | slide | «Направленность альтернативной гипотезы» |
| `c18` | fragment | фигура: одно-/двусторонние зоны α |
| `yrhf9Bwpp1ul` | slide | «Формализация A/B тестирования» |
| `C7EexPnndybG` | slide | «Типы метрик» |
| `q6VH4dXpdLVi` | slide | «Матрица ошибок, ошибки 1 и 2 рода» |
| `E2tV7JY0ibGs` | fragment | фигура-герой: распределения H₀/H₁ (α/β) |
| `F5iuu1ofk41B` | fragment | вывод «Ошибка 1 рода (α) … критическое значение … мощность» |
| `uTzY45NLdXCm` | slide | «MDE & sample size calculation» |
| `2GdBVwDU2DAP` | fragment | фигура: MDE (мощность vs эффект) |
| `v3-02-sample-size` | fragment | вывод «нужно 115 520 пользователей …» (числа из вывода `c41`) |
| `H3bKpU2gdh2H` | slide | «Статистические критерии» |
| `OzbHpIzQUOvs` | slide | «z-тест» |
| `uDE0R3oOeeMP` | fragment | фигура: z-тест (A/A — p-value равномерны) |
| `v3-02-ztest` | fragment | вывод «синяя линия A/A идёт вдоль диагонали … α̂ близко к 0.05» |
| `A-r6XjYfUTiB` | slide | «t-тест» |
| `iGIwYXzdEJtL` | fragment | фигура: t-тесты |
| `v3-02-ttests` | fragment | вывод «в обоих сценариях A/A по диагонали …» |
| `--ELfN5-UO55` | slide | «Непараметрические тесты» |
| `JzbqcXGjUnYb` | slide | «χ²-тест» |
| `JNAjYPDtFpqr` | fragment | фигура: χ² |
| `v3-02-chi2` | fragment | вывод «A/A по диагонали, A/B почти сразу до единицы» |
| `ctYfLI8rUO9H` | slide | «Mann–Whitney U test» |
| `wSztvHafQ2z0` | fragment | фигура: U-тест |
| `v3-02-mw` | fragment | вывод «U-тест держит α …» |
| `qyv9t7hDUztC` | slide | «Бутстреп» |
| `Cqjv9hNrZXpa` | fragment | фигура: бутстреп |
| `v3-02-bootstrap` | fragment | вывод «эмпирическое α в полосе 0.05 ± 2·MCSE …» |
| `mSGKrYOpd3Qx` | slide | «Основные проблемы тестов» |
| `YDS4seyU6t9u` | slide | «Проблема подглядывания (peeking)» |
| `c101` | fragment | фигура-герой: доля ложных прокрасов растёт с числом взглядов |
| `c103` | fragment | вывод «за две недели ошибка I рода вчетверо выше заявленной» |
| `c111` | slide | «Итоги» |

**Лекция 16** — ~13 слайдов; forest plot — герой слайда «Пример: корпус A/B-тестов»:

| ячейка (id) | роль | что на слайде |
|---|---|---|
| `gen000` | slide | титул «16. Мета-анализ A/B-тестов» |
| `gen003` | slide | «Сущность мета-анализа» |
| `TDOwZGet0wAx` | fragment | определение мета-анализа |
| `audYDGjuw9XH` | fragment | сильные стороны и ограничения |
| `NXglTVi6_oA4` | slide | «Типы и методы мета-анализа» |
| `wP7bjhHZfhXx` | slide | «Выбор модели» |
| `gen014` | fragment | фигура: покрытие fixed/DL/HK при разных τ |
| `gen015` | fragment | вывод «фиксированные эффекты верны только при τ=0 … HK 94–95%» |
| `FwoQ3a_ifpkI` | slide | «Выбор метода анализа» |
| `PrS84BcYkPrJ` | slide | «Регрессионный мета-анализ» |
| `gen026` | fragment | фигура: мета-регрессия |
| `gen027` | fragment | вывод «две SE совпали … масштаб остатков …» |
| `MRCkU2FenluI` | slide | «Синтез значимостей» |
| `zgZ5fvpw1AgY` | slide | «Метод Фишера» |
| `l16-fisher-region` | fragment | фигура: красная область p1·p2 ≤ 0.045 |
| `fisher-md-interpretation` | fragment | вывод «P[0.051,0.051] = 0.018 — значимо …» |
| `eg-6K9pm1EH4` | slide | «Метод Weighted Z-score» |
| `HufCiG5zFRhZ` | slide | «Harmonic Mean p-value» |
| `gen042` | fragment | фигура: доли ложных срабатываний коррелированных тестов |
| `gen043` | fragment | вывод «Фишер при зависимости разрушается … HMP близок …» |
| `CVSyTdhDEZDp` | slide | «Визуализация и интерпретация графиков» |
| `gen048` | fragment | фигура: воронка при трёх долях публикации |
| `gen049` | fragment | вывод «при 5% незначимых среднее растёт до 0.13 …» |
| `rZQRF3IdSodB` | slide | «Пример: корпус A/B-тестов компании» |
| `b10d-estimate` | fragment | **фигура-герой: forest plot корпуса** |
| `b10d-estimate-res-md` | fragment | вывод «μ̂=0.01237 … интервал Хартунга—Кнаппа [0.22%, 2.28%] … I²=57.4%» |
| `NC2Gv9JnmvCn` | slide | «Эффект малых исследований» |
| `b10d-funnel` | fragment | фигура: воронка корпуса |
| `gen060` | fragment | вывод «асимметрии нет … тест Эггера p=0.43» |

Остаются **только в чтении** (не размечаются): все непомеченные ячейки, включая `c1`/`gen002` (setup), `c34`/`c40`
(интерактивные калькуляторы 02), `c6` (справка-иерархия), `b15-session-break`/`b12a-02-check`/`b12a-02-task*`/
`l02-sources`/`l16-sources`, код проверок (`b10d-check`, `b10d-prior`), «Модель»/«Код для демонстрации»/«Объяснение»
(02: `pfZpt4kjjeJj`, `rfatG62ejbxw`; 16: `b10d-estimate-md`), `b14-func*` (функция-копипаста).

### Т.3. Перевыгонка фигур 02/16

`python figures/build.py --lesson 2` и `python figures/build.py --lesson 16` (Docker `course-tests`, ~186 с / ~47 с
по VIS-02b). Результат: в `figures/l02|16/manifest.json` новые `notebook_sha256` (= sha256 размеченных ноутбуков) и
`cache_key`; `tool_sha256` остаётся `25a05e1ee5961279a49880c1b3e598978f7e0bab10c3c70657375ed8de571cfa`; все SVG/PNG,
`numbers.md`, `run-outputs.json` — байт-идентичны прежним (разметка не меняет `source`/`outputs`/шрифт). Проверка —
VIS-79 и эталоны ENV-58/ENV-29c (должны остаться зелёными без правок).

### Т.4. Сборка даёт marked-колоду для 02/16

После разметки `data_split(nb)` возвращает `marked` для 02/16, `auto` для остальных 22. `_build_deck` для 02/16 —
только помеченные ячейки (непомеченные остаются в чтении), `draft: false`; `deck_slides` в `env/manifest.json`
равно `len(deck.slides)` (для 02 — 39 помеченных ячеек → 20 слайдов; для 16 — 29 помеченных ячеек → 13 слайдов). Слайдов чтения
(`data.slides`) по-прежнему 513 суммарно; строка сборки `env: lessons 24, slides 513` не меняется.

### Т.5. Слой ядра для л02 (обязательное расширение `test_AI_core_untouched.py`)

л02 входит в `CORE_KEYS` (Ф.7), поэтому добавление `metadata.slideshow` красит критерий 1 (`test_inv_1_core_bytes_
equal_base`) сообщением «metadata изменён», а существующие слои (`_pinned_cell_errors`) допускают только `source`/
`outputs`. **Решение (новый слой, не ослабление):**
- В `tests/test_AI_core_untouched.py` — запись `PINNED_EDITS_VIS09C` (или аналогичная) для занятия `"02"`: перечень
  помеченных ячеек `(key, cell_id) -> {"task": "VIS-09c", "slideshow": {"slide_type": <роль>}}` (роль — точное
  значение из Т.2). Формат записи — по образцу `PINNED_EDITS_VIS07`/`PINNED_EDITS_67` (комментарий с решением
  ведущего/ссылкой на ADR 0042 и эту спеку).
- Новое правило ячейки `_pinned_slideshow_errors` (или флаг в `_pinned_cell_errors`): для записанной ячейки
  `metadata` может отличаться от базы **только** добавлением ключа `slideshow` со значением ровно
  `{"slide_type": <роль>}`; `source`/`outputs`/`id`/`cell_type`/`execution_count` и прочие ключи `metadata` — равны
  базе; иное расхождение — красное.
- Защита записи `_pinned_vis09c_layer_errors` (мёртвая запись / лишняя ячейка / не та роль — красное) + негативные
  детекторы (изменённый `source`, добавленный посторонний ключ `metadata`, `slide_type` вне `slide/subslide/fragment`,
  `skip`/`notes` — красные).
- `test_inv_1_core_bytes_equal_base` по ключу `"02"` после слоя зелёный; `test_inv_1_*` по остальным 9 ключам и
  критерии 2–5 не затронуты. л16 вне `CORE_KEYS`/`CALC_KEYS`/`ADR_CORE` — слой не нужен.

### Т.6. Ре-бейзлайн `tests/test_VIS09b.py` (ровно одна функция)

`test_vis29_layouts_are_computed_on_build` (строки **660–672**) переводится с «все 24 auto/draft, сумма = 513» на
текущее состояние после 09c:
- строка **668**: заменить `all(d['deck']['split'] == 'auto' and d['deck']['draft'] is True …)` на проверку
  `PILOTS = {'02','16'}` → `split == 'marked'` и `draft is False`, остальные 22 → `split == 'auto'` и `draft is True`
  (пилоты — именованный набор, зеркало спеки, не литерал «ровно 2»);
- строка **669**: `sum(deck_slides) == READING_SLIDES` — снять/заменить на `sum(deck_slides) == sum(len(d['deck']['slides']) for d)` (общая сумма уже не 513: marked-колоды 02/16 короче чтения);
- строка **672**: `deck_slides == len(data['deck']['slides']) == len(data['slides'])` — ослабить до
  `deck_slides == len(data['deck']['slides'])` (равенство числу слайдов **чтения** сохраняется только для auto;
  для marked `deck_slides ≤ len(data['slides'])`).

Проверка `draft == (split == 'auto')` и `deck_slides == len(deck.slides)` (в `_layout_data_problems` и `_reading_data_
problems`) **не ослабляется** — они уже корректны для marked. VIS-70/VIS-71/VIS-72 и остальные тесты `test_VIS09b.py`
**не трогаются** (Ф.11): VIS-70/VIS-71 заморожены на теме `^VIS-09b:` и остаются зелёными.

### Т.7. Тесты 09c (`tests/test_VIS09c.py` + `ALLOWED_RX`)

`tests/test_VIS09c.py` (новый; stdlib + pytest; без docker — перевыгонка проверяется свежестью манифестов и
`--verify`-эквивалентом нативно, сам `build.py` в docker гоняет кодер): тесты на VIS-31…VIS-34 (из 09a, теперь
проверяются) и VIS-77…VIS-81. `tests/test_ENV01.py` `ALLOWED_RX` — ровно 4 новые строки (остальные пути покрыты Ф.9):
```python
r"^specs/VIS-09c\.md$",
r"^tests/test_VIS09c\.py$",
r"^reports/(coder|tester|reviewer)-VIS-09c\.md$",
r"^reports/cycles/VIS-09c-.*\.json$",
```
`tests/README.md` — строка про `test_VIS09c.py`.

### Т.8. «Вести»/таймер/заметки/печать не появляются

09c не трогает `env/**` — VIS-37 (и ENV-20/84/97, ENV-26/103/104) остаётся зелёным без правок; кодер/тестер
подтверждают это прогоном целевого блока, а не правкой.

## Критерии приёмки

1. Дифф задачи ⊆ «Разрешённые пути»; путей из «Не входит» нет (VIS-81).
2. В 02/16 только добавлены `metadata.slideshow` (роли `slide`/`fragment`), без изменения `source`/`outputs`/
   `cell_type`/`id`/порядка и без новых ячеек/`notes`/`skip` (VIS-31, VIS-32).
3. `deck.split == 'marked'`, `deck.draft is False` для 02/16; остальные 22 `auto`/`draft: true`; `deck_slides ==
   len(deck.slides)` для всех 24 (VIS-77, VIS-78).
4. Каждый marked-слайд — только помеченные ячейки, в порядке возрастания индекса; `layout` ∈
   {title, hero, columns, text} по правилам 09b Т.4; лесной график 16 — единственная фигура своего слайда (VIS-78).
5. `figures/l02|16/manifest.json.notebook_sha256` = sha256 размеченных ноутбуков; `tool_sha256` 24 = `25a05e1e…1cfa`;
   SVG/PNG байт-идентичны (ENV-58 `C101_SHA256`, ENV-29c `GEN026_SHA` зелёные без правок) (VIS-34, VIS-79).
6. `test_AI_core_untouched.py` критерий 1 зелёный: л02 через новый слой `PINNED_EDITS_VIS09C` (не ослаблением),
   л16/ядро не задеты; VIS-33 подтверждён (03/07/12/15/П1/П2 байт-равны базе) (VIS-80).
7. `test_VIS09b.py` зелёный с ре-бейзлайном ровно одной функции (Т.6); VIS-70/VIS-71/VIS-72 без правок (VIS-81).
8. Быстрый набор зелёный: `tests/test_VIS09c.py`, `test_VIS09b.py`, `test_VIS09a.py`, `test_VIS07.py`, `test_VIS06.py`,
   `test_VIZ_figures.py`, `test_VIS03.py`, `test_VIS02b.py`, `test_VIS01.py`, `test_ENV01.py`, `test_AI_core_untouched.py`,
   `test_ENV09.py`, `test_ENV21.py`, `test_ENV67.py`, `test_ENV58.py`, `test_ENV29c.py`, `test_V1.py`, `test_B13h.py`;
   `site/build_site.py` rc 0 (без «пересоберите фигуры»); `design/build_tokens.py --check` rc 0.
9. Один коммит `VIS-09c: …`; `docs/PROGRESS.md`/бэклог — форман.

## Инварианты для тестов

Нумерация: VIS-31…VIS-34 — из 09a (09c-скоуп, теперь проверяются); новые — **VIS-77…VIS-81** (VIS-76 занят VIS-10).

- **VIS-31** — без второго текста. Контентный. Каждый `deck.slides[*].cells` 02/16 → `source` из ноутбука
  (`data.cells[i].source == nb.cells[i].source`); в `env/` нет файлов с текстом слайдов; числа слайда — из `outputs`
  ячеек. Нарушение: текст вне ноутбука, число не из вывода.
- **VIS-32** — разметка не меняет чтение. Контентный. Для 02/16 `data.cells[*]` до/после равны по `i, type, source,
  outputs`; `skip == 0`; `read.js`/`render.js`/`index.js` не тронуты. Нарушение: расхождение или `skip > 0`.
- **VIS-33** — ядро 03/07/12/15 и П1–П2 не задето. Контентный. Ядро байт-равно базе 09c; `metadata.slideshow` им не
  добавляется; `notes` нет; AI-04 критерий 1 зелёный. Нарушение: изменение ядра, `notes`.
- **VIS-34** — не STALE после разметки. Структурный. `figures/<slug>/manifest.json.notebook_sha256` = sha256 ноутбука
  для 02/16; `site/build_site.py` rc 0; числа текста = выводам (B05/Q29). Нарушение: STALE-манифест, расхождение чисел.
- **VIS-77** — marked/draft и согласованность. Структурный + контентный. Для `PILOTS = {'02','16'}`:
  `deck.split == 'marked'`, `deck.draft is False`; остальные 22 `auto`/`draft: true`; `deck_slides == len(deck.slides)`
  для всех 24; `manifest.schema_version == 2`, `data.schema_version == 2`; `sum(l['slides']) == 513`; строка сборки
  `env: lessons 24, slides 513`. Нарушение: расхождение marked/draft/schema/deck_slides.
- **VIS-78** — marked-колода только из помеченных ячеек. Контентный + структурный. Каждый `deck.slides[*].cells` 02/16
  ⊆ множества ячеек с `metadata.slideshow.slide_type ∈ {slide, subslide, fragment}`; индексы возрастают; `layout` ∈
  {title, hero, columns, text} по правилам Т.4 09b; лесной график 16 — единственная фигура своего слайда. Нарушение:
  непомеченная/`notes`/`skip`-ячейка в колоде, неверный порядок/layout.
- **VIS-79** — фигуры перевыгнаны, байты неизменны. Структурный. `notebook_sha256` 02/16 = sha256 размеченных ноутбуков;
  `tool_sha256` 24 = `25a05e1e…1cfa`; `light_sha256`/`dark_sha256` c101 (l02) = `e575a4ca…`/`a822d462…`, gen026 (l16) =
  `89cb5877…`/`9f1a26c9…`; `reports/viz-figures.json` totals неизменны (207/35/23/1252). Нарушение: STALE/tool-дрейф/
  изменение SVG-байтов.
- **VIS-80** — AI-04 критерий 1 зелёный (слой л02). Структурный + детекторы. `test_inv_1_core_bytes_equal_base`
  зелёный; `PINNED_EDITS_VIS09C` называет одну задачу `VIS-09c` и ровно занятие `02`; правило допускает только
  аддитивный `slideshow` (иное изменение `metadata`/`source`/`outputs` красное); л16 вне ядра; VIS-33 зелёный.
  Нарушение: ослабление критерия 1 или незарегистрированное изменение `metadata` л02.
- **VIS-81** — границы 09c. Структурный. `git diff --name-only START..<закрывающий>` ⊆ «Разрешённые пути»; путей из
  «Не входит» нет. Детекторы списков + синтетическая история (образец `test_VIS07.py::test_inv_vis68_*`). Нарушение:
  путь вне списка (ноутбуки 06/07/09, `env/`, `figures/build.py`, `site/`, `course_viz/`).

## Математическая корректность

Расчёты курса задача не меняет (stats-review). Разметка — чистые метаданные: `source`/`outputs` ячеек байт-равны,
поэтому числа на слайдах — те же, что в чтении, и подтверждены выводами (ENV-3/B05/Q29). Forest plot 16 — уже
посчитанная фигура `b10d-estimate` (модель случайных эффектов DL, интервал Хартунга—Кнаппа, I²); разметка её не
пересчитывает. Числа, которые кодер вправе видеть на слайдах (115 520, μ̂=0.01237, I²=57.4%, 0.018 и т.п.), — из
существующих markdown-выводов, цитирующих `outputs` соседних code-ячеек; новые числа не вводятся.

## План изменений

1. **Кодер (flash):** разметить `metadata.slideshow` в ноутбуках 02 и 16 (JSON-моделью, ровно таблицы Т.2) →
   `python figures/build.py --lesson 2` и `--lesson 16` (docker) → новый слой `PINNED_EDITS_VIS09C` +
   правило/защита/детекторы в `tests/test_AI_core_untouched.py` → ре-бейзлайн `tests/test_VIS09b.py` (одна функция Т.6)
   → `tests/test_VIS09c.py` (VIS-31…34, VIS-77…81) → 4 строки `tests/test_ENV01.py` → `tests/README.md`; сверить
   байт-идентичность SVG/`numbers.md`/`run-outputs.json` и `reports/viz-figures.json`.
2. **Тестер (flash):** VIS-31…34 + VIS-77…81 (каждый — кодом + логом); регресс быстрого набора (критерий 8);
   `site/build_site.py` rc 0 в `course-tests` (docker; нативно pytest нельзя); свежесть — `figures/build.py --verify`.
3. **Ревьюер (pro):** PASS по критериям приёмки (не «тесты зелёные»); один коммит `VIS-09c: …`; форман — PROGRESS/бэклог.

## Риски и как их снять

| Риск | Снятие |
|---|---|
| **Главный: л02 в `CORE_KEYS`** → критерий 1 красится «metadata изменён», стандартные слои metadata не допускают | Т.5/VIS-80: новый слой `PINNED_EDITS_VIS09C` с правилом «только аддитивный `slideshow`» (не ослабление), защита + детекторы |
| marked-колода 02/16 даёт «мало/много» слайдов (в т.ч. переполнение/`layout: text` вместо `hero` у forest plot) | VIS-29/78: раскладка видна на пилоте, не глушится; forest plot — единственная фигура слайда, `hero`-ли `layout` — вычисляет сборка (текст-лимит 280 не жёсткое требование пилота, а цель) |
| `test_VIS09b.py` «513/все auto» покраснели | Т.6: ре-бейзлайн ровно `test_vis29_layouts_are_computed_on_build` (668–672), без ослабления `draft == (split == auto)` и `deck_slides == len(deck.slides)` |
| Перевыгонка меняет SVG-байты (шрифт/детерминизм) → ENV-58/ENV-29c/VIS-15/VIS-55 красные | Т.3/VIS-79: разметка не меняет код/шрифт; тестер сверяет `light_sha256`/`dark_sha256` c101/gen026; при неожиданном дрейфе — эскалация, а не ре-бейзлайн эталонов |
| Время перевыгонки (l02 ~186 с, l16 ~47 с) | гонять точечно docker-образом; нативно pytest нельзя (ограничение задачи) |
| `reports/viz-figures.json` перезапишется медленным тестом | байт-идентичен (SVG те же); проверить, что не в диффе; `deck` в отчёт не входит |
| Случайное трогание `env/`/`figures/build.py`/ядра | VIS-81 + VIS-33 + границы; кодер не выходит за разрешённые пути |

## Что НЕ делается

- Правка `source`/`outputs`/`cell_type` существующих ячеек; новые ячейки; `notes`; `skip`; второй текст; числа руками.
- Перевыгонка занятий кроме 02/16; разметка 06/07/09 и прочих; правка `env/**`, `design/**`, `course_viz/**`,
  `figures/build.py`/`runner.py`/`restyle*`, `TOOL_FILES`, `site/**`, `docs/decisions/**` (D3.1/D8 — отдельная задача).
- Правка `tests/test_VIS09b.py` сверх одной функции Т.6; правка `test_VIS09a.py`, `test_VIS07.py`, `test_VIS06.py`,
  `test_VIZ_figures.py`, `test_VIS03.py`, `test_VIS02b.py`, `test_VIS01.py`, ENV-тестов сверх 4 строк `ALLOWED_RX`.
- «Вести»/таймер/заметки/печать (VIS-37 в силе); presenter/audience и их тесты.

## Документация

- `docs/PROGRESS.md` (форман): VIS-09c done — 02/16 marked (draft=false), forest plot-«герой» 16, перевыгонка l02/l16,
  слой ядра `PINNED_EDITS_VIS09C` (л02), ре-бейзлайн `test_VIS09b.py::test_vis29_*`.
- `IMPROVEMENT-BACKLOG.md` (форман): статус VIS-09c; пометка «л02 в CORE_KEYS — слой ядра»; открыта разметка остальных
  22 занятий отдельной задачей.
- `tests/README.md` — строка `test_VIS09c.py`.

---

## Круг 2 (2026-12-19) — чтение и герой

Уточнение круга 1 по отчёту кодера `reports/coder-VIS-09c.md` («Расхождения со спекой», п. 1–2). Спека 09b не
меняется; границы круга 1 дополняются внизу. Две правки **только** в `env/build.py`, плюс точечные правки
`tests/test_VIS09c.py`.

### Причина (факты — из кода/вывода на HEAD круга 1)

| # | Факт | Значение / источник |
|---|---|---|
| К2.1 | Чтение перестало быть инвариантным | `env/build.py:467` `elif mode == 'auto' and ctype == 'markdown' and _is_atx(...)`: в `mode='marked'` авто-разбивка чтения по ATX-заголовкам отключена, модель чтения строится по меткам `slide`/`fragment`. Разметка 02/16 дала **л02 30→20, л16 19→13**, сумма слайдов чтения **513 → 497**, строка сборки `env: lessons 24, slides 497`. Красные: `test_VIS09b.py::test_vis71_reading_data_and_manifest_unchanged` (ждёт `READING_SLIDES = 513`, `test_VIS09b.py:80/1262`), `tests/test_VIS09c.py` VIS-77 (2 теста, `READING_SLIDES = 513`, `:60/488`). Правка `env/build.py` не была в границах круга 1. |
| К2.2 | VIS-30 красный на hero л02 | `test_VIS09b.py::test_vis30_hero_conditions_on_built_data` → `_hero_svg_font_problems` (`:850-858`): `slot_w = canvas.w − 2×pad = 1920 − 2×96 = 1728`, `N = font.min = 24`, порог `svg_font_px × 1728 / 900 ≥ 24`, т.е. **svg-кегль ≥ 12.5 px**. Красные (диагноз кодера): `l02:4` (c15) 12.0 → 23.04 < 24; `l02:5` (c18) 11.648 → 22.36 < 24; `l02:18` (c101) 11.0 → 21.12 < 24. Hero-правило 09b Т.4 (1 фигура + `text_chars ≤ 280` + `aspect > 1.2`) кегля SVG не учитывает; у фигур л02 кегль 11–12 pt (VIS-6 по `13 × viewBox/900` = 8.32 — ок, но для слота 1728 нужно ≥ 12.5). Перевыгнать фигуры нельзя (VIS-79 — SVG байт-идентичны; `figures/runner.py` — TOOL_FILES). |
| К2.3 | Согласованные числа | `design/tokens.json:174-196`: `slide.canvas = {w:1920, h:1080, pad:96, min_width:1280}`, `slide.font.min = 24`, `slide.hero = {max_text_chars:280, min_aspect:1.2}`. `slot_w = 1728`, порог SVG-кегля = `24 × 900 / 1728 = 12.5`. l08 hero (12.85 → 24.67) остаётся hero. |
| К2.4 | Кегль SVG-фигур — только в SVG-файлах | Фигурные ячейки л02/16 в ноутбуке имеют `outputs` только `image/png` (+ `text/plain`), `image/svg+xml` нет (проверено на c15/c18/c101): SVG-кегль читается из `figures/<slug>/<cell>-light.svg`, как это делает `test_VIS09b.py::_svg_min_font` (`:819-823`, regex `font-size:\s*([\d.]+)px` + `font-size="([\d.]+)"`, min). c15-light.svg: min `font-size: 12px`; l08 gen017-light.svg: min `10px` (не hero-фигура l08). |
| К2.5 | Forest 16 — `text` | `b10d-estimate` слайд 11: `text_chars = 1637 > 280`, `layout: text`, `figures = 1` — уже допустимо (09b Т.4; спека 09c «Риски»). Не меняется. |

### Решение

#### Правка 1 — чтение всегда auto (не зависит от `metadata.slideshow`)

Корневая причина — `env/build.py:467`, но правится **не** строка 467 и **не** `_analyze` напрямую: `_analyze`
обслуживает ещё `split_slides(nb)` (`:495-498`) и тесты ENV-3 (`tests/test_ENV01.py:148-197` — `split_slides`
marked/subslide/notes обязаны сохранить текущее поведение; ENV-3 входит в регресс круга 2). Правка — на
вызове в `build_lesson_data`:

- Добавить хелпер `_strip_slideshow(nb)`: `copy.deepcopy(nb)`, у каждой ячейки удалить только ключ
  `metadata.slideshow` (прочие `metadata` — `id`, `lecture`, `tags` — не трогать).
- `env/build.py:739` `mode, slides, roles, slide_of, codes, runs = _analyze(nb)` заменить на:
  ```python
  mode, _m_slides, _m_roles, _m_slide_of, codes, runs = _analyze(nb)          # режим + валидация slide_type (C.1)
  _, slides, roles, slide_of, _c, _r = _analyze(_strip_slideshow(nb))         # чтение — всегда auto (VIS-83)
  ```
  (`mode`/`codes`/`runs` берутся из исходного `nb`; `mode` = `'marked' if 'slide' in slide_types else 'auto'`
  (`:411`) ≡ `data_split(nb)` (`:1527`), можно взять `data_split(nb)` — результат тот же. `slides/roles/slide_of`
  — из ноутбука без меток, т.е. всегда auto.)
- `_analyze` не меняется; `split_slides`/ENV-3 не задеваются. `_build_deck(nb, cells, slides, mode, ...)`
  (`:783`) уже берёт колоду по `mode == 'marked'` → `_deck_marked_slides` (`:660`) — отдельно от чтения.

Результат (должно подтвердить сборкой): `data.slides` сумма **513** (л02 **30**, л16 **19**); `data.cells`
по `i, type, source, outputs, solution` (и `role`, и `skip==0`) равны до/после разметки; `data.deck` 02/16 —
`marked` (20/13, `draft: false`), 22 — `auto` (`draft: true`, 1:1 чтению); `sum(deck_slides) = 497` (не 513:
marked-колоды короче чтения, VIS-29 ре-бейзлайн Т.6), `deck_slides == len(deck.slides)` у всех 24.

#### Правка 2 — `layout: hero` только при кегле SVG-фигуры в слоте ≥ N

Hero-правило 09b Т.4 дополняется проверкой кегля (той же формулой, что VIS-30), **но с ослаблением «кегль
неизвестен — не отвергаем»** — иначе синтетика `test_VIS09b.py::test_vis30_synthetic_layout_rules` (SVG
`<svg …></svg>` без font-size) и PNG-фигуры ломаются. Проверка зеркалит `test_VIS09b.py::_hero_svg_font_problems`
(`:850-858`): красный только когда кегль определён и `< N` (`font is not None and font * slot_w / 900 < n`).

- `env/build.py:510` `SLIDE_LIMIT_DEFAULTS` — добавить `'canvas_w': 1920, 'canvas_pad': 96, 'font_min': 24`
  (репо-режим без `design/`).
- `env/build.py:520-544` `_slide_limits()` — добавить в `sources` три пары `('canvas_w', ('canvas','w'))`,
  `('canvas_pad', ('canvas','pad'))`, `('font_min', ('font','min'))`; `slot_w = limits['canvas_w'] − 2×limits['canvas_pad']`
  (=1728), `N = limits['font_min']` (=24). Возврат `limits` аддитивный — потребитель `_deck_layout` единственный.
- Новый хелпер `_svg_min_font(text)` — побайтно тот же regex/min, что `test_VIS09b.py::_svg_min_font`
  (`:819-823`), иначе расхождение решения сборки с VIS-30.
- `env/build.py:1032-1034` в `_load_figures` рядом с `aspect` вычислить `entry['min_font'] = _svg_min_font(светлый SVG)`
  (только для не-`png`-фигур; для `format:'png'` и без font-size — `None`). Это служебное поле записи фигуры.
- Новый хелпер `_cell_figure_min_font(cell, figures, interact)` (зеркало `_cell_figure_aspect` `:625-643`):
  сперва `cell['figure_min_fonts']` (уже собранная ячейка — для пересчёта VIS-78), затем `figures[cell_id].min_font`,
  затем `interact`-кадры (SVG-кегля нет → None), затем SVG в `outputs`; иначе `None`.
- `env/build.py:646-657` `_deck_layout` — в ветку hero добавить (константа `SLIDE_FIG_VB = 900.0` — viewBox-ширина
  фигур курса, зеркало нормировки `× slot_w / 900` в VIS-30):
  ```python
  min_font = _cell_figure_min_font(by_i[fig_idx[0]], figures, interact)
  slot_w = limits['canvas_w'] - 2 * limits['canvas_pad']
  font_ok = (min_font is None) or (min_font * slot_w / SLIDE_FIG_VB >= limits['font_min'])
  ```
  Условие hero: `text_chars ≤ limits['hero_max_text_chars'] and aspect is not None and aspect > limits['hero_min_aspect'] and font_ok`.
- `env/build.py:1428` в `_build_lesson` — `min_font` изымается из записи фигуры **до** `c['figures']` (набор
  ключей пары остаётся ⊆ `{light, dark, format}` — ENV-31, `tests/test_ENV31.py:195`): добавить
  `c['figure_min_fonts'] = [r.pop('min_font', None) for r in recs]` (параллельно `c['figure_aspects']`). В `data.cells`
  появляется аддитивный ключ `figure_min_fonts` (по образцу `figure_aspects`, ENV-45 `tests/test_ENV45.py:58`).

Результат: л02 `l02:4/5/18` (c15/c18/c101) → `layout: text` (кегль 12.0/11.648/11.0 < 12.5); l08 hero
(12.85 ≥ 12.5) остаётся `hero`; в 02/16 hero теперь нет (честно — фигура-герой появится после отдельной
перевыгонки фигур с крупным кеглем, VIS-08/отдельно). `tests/test_VIS09b.py` **не меняется** — VIS-30
(в т.ч. `test_vis30_synthetic_layout_rules` и `test_vis30_detector_hero_svg_font_below_n_is_caught`) зелёный
за счёт «кегль неизвестен → не отвергаем».

**Согласование VIS-78 (пересчёт раскладки в `tests/test_VIS09c.py:595-600`).** Сейчас пересчёт зовёт
`build._deck_layout(..., figures=None, interact=None)`; после правки 2 он обязан получить тот же кегль, что и
сборка, иначе `layout` в пересчёте разойдётся с `deck.slides[*].layout` (для л02 4/5/18: сборка даст `text` по
кеглю, пересчёт без кегля — `hero`). Два допустимых пути (на выбор кодера):
- (а) в `_vis78_problems` передать в `_deck_layout` реальные `figures`/`interact` (загрузить как в сборке), либо
- (б) `_deck_layout` уже читает `cell['figure_min_fonts']` первым источником (см. выше) — тогда пересчёт
  `figures=None` сам возьмёт кегль из собранной ячейки и совпадёт со сборкой.

### Разрешённые пути круга 2 (дополнение к границам круга 1)

```
^env/build\.py$              # только правки 1 и 2 выше
^tests/test_VIS09c\.py$      # VIS-77 (513; marked 02/16, 22 auto); детекторы: «hero с малым кеглем → text», «чтение marked = auto»
^tests/README\.md$           # при необходимости
^reports/(coder|tester|reviewer)-VIS-09c\.md$
^reports/cycles/VIS-09c-.*\.json$
```

`tests/test_VIS09b.py`, `tests/test_ENV01.py`, `tests/test_AI_core_untouched.py`, ноутбуки, `figures/**`,
`specs/VIS-09b.md`, `design/**`, `site/**` — **не трогать**. Бэклог/`docs/PROGRESS.md` — форман.

### Инварианты круга 2

- **VIS-32 (уточнён)** — разметка не меняет чтение целиком. Контентный. Для 02/16 `data.cells[*]` до/после равны
  по `i, type, source, outputs, solution` **и `role`**; `data.slides` до/после равны (слайды чтения = auto, не по
  меткам); `skip == 0`; `read.js`/`render.js`/`index.js` не тронуты. Детектор: метка `slide`/`fragment` не меняет
  `data.slides` (число слайдов и границы) против ноутбука без `metadata.slideshow`.
- **VIS-77 (уточнён)** — `sum(l.slides) == 513` (чтение, л02 30, л16 19); 02/16 `deck.split=='marked'`/`draft is False`,
  22 `auto`/`draft: true`; `deck_slides == len(deck.slides)` у всех 24; `sum(deck_slides) == 497` (сумма длин
  deck.slides); `schema_version == 2` (manifest и data); строка сборки `env: lessons 24, slides 513`.
- **VIS-30** — hero с кеглем ≥ N; после правки 2 выполняется по построению (hero в корпусе — только там, где кегль
  SVG ≥ N; л02 hero нет, l08 остаётся). `test_VIS09b.py` не меняется.
- **VIS-82 (новый)** — hero-правило кегля. Структурный + детектор. `layout: hero` ⟺ ровно 1 фигурная ячейка &
  `text_chars ≤ 280` & `aspect > 1.2` & (кегль SVG неопределим **или** `svg_font_px × slot_w/900 ≥ N`). Детекторы
  (синтетика/мутант через `_deck_of`/`_deck_layout`): SVG с кеглем < 12.5 → `text`; кегль ≥ 12.5 → `hero`; SVG без
  font-size → `hero` не отвергается; PNG (кегль неопределим) → `hero` не отвергается.
- **VIS-83 (новый)** — чтение marked = auto. Структурный + детектор. Для произвольного ноутбука
  `build_lesson_data(nb)` и `build_lesson_data(_strip_slideshow(nb))` дают одинаковые `slides`/`roles`/`slide_of`/
  `data.cells` (по `i,type,source,outputs,solution,role`), а `data.deck` при наличии меток — `marked`, без меток —
  `auto`. Детекторы: снять метки → `slides` 513 и `deck` auto; добавить `slide`-метку → `slides` не меняются,
  `deck` marked. Проверка на всём корпусе: сумма `slides` = 513 независимо от разметки 02/16.

### Тесты для тестера (точечно, нативный pytest запрещён — Docker `course-tests`)

- `tests/test_VIS09c.py` — VIS-31…VIS-34, VIS-77…VIS-81 + новые VIS-82/VIS-83 (каждый — кодом + логом; VIS-77
  теперь 513, VIS-78 — с согласованным пересчётом кегля).
- `tests/test_VIS09b.py` — **без правок**, должны быть зелёные: `test_vis29_layouts_are_computed_on_build`
  (ре-бейзлайн Т.6), `test_vis30_hero_conditions_on_built_data`, `test_vis30_synthetic_layout_rules`,
  `test_vis30_detector_*`, `test_vis71_reading_data_and_manifest_unchanged` (513).
- `tests/test_ENV01.py` (ENV-3 `split_slides` — не изменён), `tests/test_ENV31.py` (ключи пары фигур),
  `tests/test_ENV45.py` (`figure_aspects`), `tests/test_AI_core_untouched.py`, `tests/test_VIZ_figures.py`,
  `tests/test_VIS09a.py`, `tests/test_VIS07.py`/`06`, `tests/test_ENV67.py`, `tests/test_ENV09.py`/`ENV21.py`/
  `test_V1.py`, `tests/test_B13h.py` (research/ — не трогать). `site/build_site.py` rc 0, строка
  `env: lessons 24, slides 513`.

### Риски и как их снять

| Риск | Снятие |
|---|---|
| Изменить `_analyze`/`split_slides` напрямую → ENV-3 красный | Правка 1 только в `build_lesson_data`; `_analyze` не трогается; ENV-3 в регрессе |
| «Строгий» hero-кегль (`min_font` обязателен) → синтетика VIS-30 (`_svg_output` без font-size) и PNG-фигуры ломаются | «Кегль неизвестен → не отвергаем» (зеркало `_hero_svg_font_problems`); VIS-82 формулирует именно это |
| Пересчёт VIS-78 (`figures=None`) разойдётся со сборкой после правки 2 | `_cell_figure_min_font` читает `cell['figure_min_fonts']` первым; либо VIS-78 передаёт реальные figures; тестер гонит VIS-78 |
| `min_font` просочится в `data.cells[*].figures` → ENV-31 (`set(pair) ⊆ {light,dark,format}`) | `_build_lesson:1428` изымает `min_font` до `c['figures']` (как `aspect`); ENV-31 в регрессе |
| VIS-71 «заморожен на ee2d221» — не проверить 513 на HEAD | VIS-71 читает `READING_SLIDES=513` и манифест сборки (не git-HEAD); число 513 проверяется сборкой. Кодер/тестер подтверждают, что дифф `^VIS-09c:` не входит в замороженный диапазон `54b4ff4..ee2d221` (тема `^VIS-09b:`) |
| `reports/viz-figures.json` / перевыгонка | Не меняются (SVG байт-идентичны; правки — только `env/build.py`, фигуры не перевыгоняются) |
| `deck_slides` сумма «513» в формулировке заказчика — ошибка чтения | Корректно: `sum(deck_slides) = 497` (= сумма длин deck.slides), `sum(slides чтения) = 513`. В спеке зафиксировано 497; тест не должен ожидать 513 для deck |
| Валидация `slide_type` в `build_lesson_data` | Сохраняется: `_analyze(nb)` (для режима/валидации) не убирается; `_deck_marked_slides` валидирует метки marked-ноутбуков через `_cell_meta` |

## Уточнения после ревью (2026-12-19, форман — по замечаниям ревьюера)

1. **VIS-80 / `outputs`:** `outputs` markdown-записанных ячеек равны базе (проверка добавлена тестером); `outputs` code-ячеек
   остаются по действующему правилу ENV-09/ENV-43 (перевыполнение) — `test_neg_env43_pinned_detectors` требует этой свободы для
   пересекающихся ячеек л02 (58/74/81/100); `source` для VIS-31/32 байт-равен. Отдельной задачи не требуется.
2. **`_strip_slideshow`** (круг 2) снимает только `slide`/`subslide`/`fragment`, `notes`/`skip` сохраняет: буквальное удаление
   ключа целиком валит ENV-4 (notes-ячейка становится content); у 02/16 `notes`/`skip` нет — чтение совпадает с «ноутбуком без
   разметки».
3. **`sum(deck_slides) = 497`** (22 auto = 464 + 02: 20 + 16: 13); сумма `slides` чтения = 513 (л02 30, л16 19).
4. `tests/test_ENV01.py` — 3 новые строки `ALLOWED_RX` (`^specs/VIS-09c\.md$` уже была); тестер правил `tests/test_AI_core_untouched.py`
   (усиление VIS-80: markdown-`outputs` теперь красный) — вне замороженного диффа `a6274d6..cd77f9e`, VIS-81 это не покрывает осознанно.

## Круг 3 (2026-12-19) — разбит переполненный слайд 16-11; перевыгонка l16

**Причина:** визуальная приёмка пилота (headless Chrome) показала переполнение слайда 16-11: текст 1637 симв. + блок вывода + forest plot
(= 2631 px > 815 тела). Это следствие разметки (слишком много на слайд), не кода; `layout: text` и VIS-30 при этом были зелёными.

**Сделано:** разметка 16 переработана (только `metadata.slideshow`): слайд 11 разбит на три — n12 `rZQRF3IdSodB` (`title`), n13
`b10d-estimate` (`text`, forest), n14 `b10d-estimate-res-md` (`text`, вывод); сняты метки с 4, 5, 14, 24, 25, 39, 50, 67, 69 (длинные,
не влезают даже поодиночке — остаются в чтении); добавлена `fragment` 45 `gen037` (число `0.018` для VIS-31); повышены до `slide`
57, 61, 62, 68. Итог: **16 — 16 слайдов, 21 пометка (16 `slide` + 5 `fragment`), чтение 19; 02 — без изменений (20/39, чтение 30);
`sum(deck_slides)` = 500 (464+20+16), `sum(slides)` = 513.** Перевыгонка `figures/build.py --lesson 16`: изменился только
`figures/l16/manifest.json` (`notebook_sha256` → `0fbbc3d4…`, `cache_key`, тайминги), SVG/PNG байт-идентичны (VIS-79).

**Инварианты:** VIS-77 — 16 слайдов / 21 пометка / 500 / 513; VIS-78 — раскладка и порядок 16 по таблице `reports/coder-VIS-09c.md`
(круг 3); VIS-81 — старый тест заморожен на `cd77f9e`, добавлен `test_inv_vis81_round3_commit_within_allowed` (+ детектор): коммиты после
`cd77f9e`, правящие ноутбук 16 или `figures/l16/manifest.json`, обязаны иметь тему `VIS-09c:` и дифф ⊆ разрешённых путей.
**Остаточное переполнение (документировано, не закрыто):** 16 — 2 из 16: n13 forest 823/815 (8 px: stream 217 + figure 558 + 48; фигура
портретная и кегль 8.0 → `text`, не `hero`), n14 `b10d-estimate-res-md` 1248/815 (433 px; снять метку нельзя — VIS-31 требует числа
колоды); 02 — 10 из 20 (метки закреплены `PINNED_EDITS_VIS09C`; часть метками не лечится — нужны source/CSS). **Заголовки «Слайд 12/14/15/16»**
у code-стартовых слайдов — допустимо Т.2 (нет ATX-заголовка; source не меняется).
**Вне 09c → VIS-09d «Причёсывание слайдов пилота»:** авто-уменьшение кегля текста до N при переполнении; заголовки code-стартовых
слайдов (из существующего текста, без второго текста); перевыгонка фигур пилота с кеглем ≥ 12,5 pt (правка `runner.py` — TOOL_FILES →
полная перевыгонка 24 занятий, ~1 ч); редакторская разбивка длинных markdown-ячеек 02.
