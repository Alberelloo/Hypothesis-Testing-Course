# Тестер VIS-26, пакет 6 — лекция 06 «Подбор уровня значимости и размера выборки теста» (лёгкий контур)

**Задача:** VIS-26, пакет 6 (`specs/VIS-26-06.md` (52b96fd) + уточнение формана `b1e20cc`).
**База диффа:** `PKG_BASE = 18b6ccb`; кодер `7dfd390` (реализация) + `99bf196` (уточнение детектора
`test_neg_vis07_pinned_detectors`) + `4937008` (отчёт кодера); HEAD на входе — `4937008`, ветка
`autonomous-merged`.
**Контур:** лёгкий. Docker-pytest, полный набор, `-m slow`, `aggregator`, исполнение ноутбуков и
`test_VIZ_figures -m slow` не запускались; фигуры тестером не перевыгонялись (перевыгонка l06 — кодер,
`7dfd390`); сборка — только временные каталоги pytest (`TEMP=site_out/v26t`); порт 8765 не трогался;
своих `http.server 8010` нет (проверка `Get-CimInstance Win32_Process` до и после — только чужие
процессы 8765); в корне `tmp*` нет.
**Окружение прогонов:** `.venv-tests\Scripts\python.exe -m pytest` (Python 3.13.3), `PYTHONUTF8=1`,
`TEMP=TMP=TMPDIR=site_out/v26t`. Headless-браузер найден: Chrome-узел `test_vis194_06_browser_fill_overflow`
шёл без skip (27 слайдов, 1280×900).

## Вердикт

| Инвариант | Вердикт | Основание |
|---|---|---|
| VIS-193.06 — покрытие/состав колоды | **PASS** | 27 слайдов (2 title / 25 text / 0 columns / 0 hero), 11 секций, TOC 29 блоков / 33 пункта, покрытие 25/25, 0 фигур/code в колоде; детекторы на полной in-memory модели не вакуумны |
| VIS-194.06 — тексты/числа/Chrome | **PASS** | 25 md == §4 дословно (все 25 sha), 87 токенов подтверждены, 86 старых ячеек byte-equal (кроме 18 slideshow), Chrome over=∅, реестры — факт |
| VIS-195.06 — производство/слой/манифест/ADR | **PASS** | слой keys +06, cells {}, marks 95, new 123; манифест sha/cache, `verify == []`; ADR 22/16; allowlist 478; README |
| VIS-196.06 — границы/не ослаблено | **PASS** | дифф от `18b6ccb` ⊆ §8 + ратификация `b1e20cc`; другие ноутбуки/практики/замороженные области не тронуты; assert'ы не уменьшены |

## 1. Независимо проверенные факты (свежая сборка pytest, не только тесты кодера)

- **Ноутбук 06:** 86 → **111** ячеек (86 существующих + 25 новых md `vis26-06-*`), 111 уникальных id;
  меток `slideshow` **43** (27 slide + 16 fragment): 18 существующих (все `slide`) + 25 новых md
  (9 `slide` + 16 `fragment`). Существующие 86: `cell_type/source/outputs/execution_count/id` и
  `metadata` (кроме `slideshow`) — байт-в-байт `18b6ccb` (независимое сравнение JSON по всем 86;
  расхождений 0). 25 новых md: ровно `{cell_type, metadata{id, slideshow}, source}`, без top-level
  `id`, без ATX; у всех существующих, кроме 18 зарегистрированных, метки нет; все code-ячейки,
  служебные (`setup`, `b11-func-md`, `b11-check`, `l06-sources`), «тяжёлые» заголовки
  (`b11-intro`, `b11-weekly-md`, `b11-returning-md`, `b11-ratio-md`, `b11-cuped-md`, `b11-summary`,
  `Mm4jFhn1RXHT`, `l06-design-plane-intro`) и 5 VIS-07-ячеек без меток.
- **25 md vs §4:** текст всех 25 сверен независимым регэкспом по §4.2 — байт-в-байт; `sha256(source)`
  всех 25 == §4.1 (выборка: `vis26-06-part1` `fc7bcbf9d62d66ad…`, `vis26-06-weeks`
  `7b8a768227ed9af4…`, `vis26-06-users` `19616b9040a3cf63…`, `vis26-06-provocation`
  `d99e74f739531df6…`, `vis26-06-asymmetry` `68e2e8209fe95cbf…`); якоря `after` всех 25 == §4.1;
  `text_chars` всех 25 == §4.1 (`NEW_MD_TC`), bold-лид == `LEADS`.
- **Колода 06:** `split='marked'`, `draft=false`, **27** слайдов; layouts **title 2 / text 25 /
  columns 0 / hero 0**; 11 уникальных `section`; фрагментов 16; `tc` 27 значений == §3
  (`[1087, 571, 546, 424, 592, 427, 671, 855, 597, 641, 545, 485, 487, 406, 515, 400, 495, 514, 579,
  356, 643, 571, 450, 124, 341, 416, 610]`); слайд 0 = `['0']` (title), слайд 12 = ровно
  `['vis26-06-prior-scenarios']` (не блок), слайд 21 = `['vis26-06-conclusion']`, слайд 22 =
  `['vis26-06-design-plane']`, слайд 23 = `['b11-appendix']` (layout `title`); 17 заголовочных
  ячеек (`b11-part2` … `sZkaUkXFI9HZ`) в колоде; 9 новых md-слайдов = ровно свои ячейки
  (`TITLE_NEW_SLIDES`), 8 из них покрывают требуемые блоки по `title`.
- **Аномалии `section` (факт спеки):** слайды 1–6 — `section` = H1 «06. Подбор уровня значимости и
  размера выборки теста»; слайд 12 — «Распределение ожидаемых эффектов»; слайды 21–22 —
  «Ограничения модели»; слайд 23 — «Приложение (факультатив): а что, если α = 0.5?». В колоде
  **0 фигурных/interact/code-ячеек** (`figures` = 0 у всех 27; `fig_ids == []`, `code_ids == []`);
  8 static + 2 interact остаются в чтении; героев 06 нет (`heroes['06'] == []`).
- **Покрытие:** TOC 06 = **29** блоков = 25 требуемых + 4 служебных («Библиотеки и общие
  параметры» i=1, «Функция: длительность в полных неделях по своему логу» i=18, «Проверьте себя»
  i=22, «Источники» i=110 — индексы после вставок; в базе — 1/13/16/85); всего пунктов TOC **33**
  (H1 1 + H2 13 + H3 16 + H4 3 — зеркало `read.js` из `test_ENV40`); required 25, covered 25,
  `[cov[t] for _, t in req] == COVER_SLIDES`, непокрытых 0; `_vis26_problems(datas, manifest) == []`
  и `_vis193_06_problems == []`.
- **Порядок и якоря:** ENV-06 у 06 — одна группа `g1 = [70, 71]` = `O4avEBYmF7et`, `Gc_niXtqCy2M`;
  `l06-sources` последняя (i=110) сразу после `gen056` (i=109); VIS-07-цепочка
  `Mm4jFhn1RXHT → l06-design-plane-intro → l06-design-plane → l06-design-plane-result → l06-roi →
  l06-roi-result` (i=88…93) не разорвана; после `l06-roi-result` идут `vis26-06-conclusion` (94),
  `vis26-06-design-plane` (95), затем `b11-appendix` (96); все 25 якорей `AFTER` выполнены.
- **Числа тезисов:** уникальных числовых токенов в 25 md — 94; `−{0,…,6}` = **87** (`NUM_SOURCES`),
  лишних нет; тест сверяет все 87 с `source + outputs` базовых (до вставок) ячеек. Выборочно
  подтверждено выводами (OUT — outputs базовой ячейки): `71 158` → `b11-func` (i=14, OUT);
  `947 755.53` → `O4avEBYmF7et` (i=53, OUT) и `gen040` (i=57, OUT); `1 081 315.68` → `gen040`
  (i=57, OUT); `0.520%` → `gen054` (i=82, OUT); `0.800` → `l06-design-plane` (i=70, OUT);
  `3 737` → `gen032` (i=48, OUT); `0.346%` → `QliO3mPOXe0v` (i=35, OUT); `331398` →
  `l06-design-plane` (i=70, OUT); `0.312` → `o_aMUlYEUDto` (i=80, OUT); `2.42`, `5.86` → `gen040`
  (i=57, OUT). Текстом source базовой ячейки: `0.02265` → `b10d2-06-corpus` (i=28, SRC).
- **Корпус (24 занятия, свежая сборка):** колода **509**, чтение **512**, layouts
  **161/297/32/19**, героев **19** (без изм.; 06 — `[]`), ячеек в ноутбуках **1916** (24 код-ячейки
  в 06, 87 markdown). Колоды по занятиям: l01 26, l02 28, l16 18, l03 40, l04 23, l05 26, **l06 27**
  — прежние не сдвинуты; прочие колоды текущей сборки `env/manifest.json`: l07 22, l08 45, l09 17,
  l10 25, l11 8, l12 12, l13 22, l14 15, l15 11, l17 23, p1 13, p2 13, p3 29, p4 16, p5 15, p6 20,
  p7 15 (их ноутбуки не менялись — byte-equal `18b6ccb`).
- **Мастер:** `VIS26_DONE = {02: VIS-25, 01, 16, 03, 04, 05, 06: VIS-26}` (7 записей);
  `VIS26_DEBT` — 10 лекций / **146**; `_vis26_problems` сверяет `DEBT == required\covered`; факты 06
  в мастере: blocks 29, required 25, slides 27, cells 111; `heroes['06'] == []`; детектор DEBT
  переведён на `'07'`; `changed_lec` мастера — 01/16/03/04/05/06.
- **Слой `PINNED_EDITS_VIS26`:** `VIS26_KEYS == ['01','16','03','04','05','06']`, `cells == {}`,
  marks **95** (01 — 24, 03 — 21, 04 — 13, 05 — 19, 06 — 18), new **123** (120 markdown + 3 code:
  28/2/25/22/21/25), `INSERTED_CELL_IDS` +25, marks-keys {01,03,04,05,06}, new-keys все шесть.
  Старшие слои прежние: VIS07 8, VIS09C 39, VIS09F 19+2, VIS08A 46+4+18, VIS20 14+9, VIS22 12,
  VIS17 1, VIS25 24+21+22. `_pinned_vis26_layer_errors == []`,
  `_pinned_vis26_new_cell_errors('06') == []`, `core_files_errors(keys=['06']) == []` и с
  `keys=['01','03','04','05','06'] == []`.
- **Манифест l06:** `notebook_sha256 = 12fc72c9c36c8a64a31ca943bd344e224ffae4ae1930e806929d2f6da9b1d722`
  (== sha файла ноутбука; ≠ базовому `497310e7…1fd82`), `cache_key =
  87c3a55d9908fa285288bd5d7c0f838274d0dea01b5409518a9d0a2b3fc687ac` (== `_cache_key(...)`; ≠ базовому
  `81c01ba5…382c3`); diff ключей к `18b6ccb` ровно `{cache_key, interact, notebook_sha256}`;
  8 figures / 2 interact; `figures` == базовым (8 записей, имена `cell` — устойчивые id, sha те же),
  `_strip_t(interact)` == базовому (2 набора; тайминги `gen043`/`gen056`), `tool_sha256`
  `732dc7b6bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458`, `requirements_sha256` и
  `docker_image_id` прежние, `_manifest_ok` и `_verify_lesson('l06') == []`; переименований нет.
- **Байт-в-байт `18b6ccb`:** 16 static SVG (8×light/dark), 78 файлов interact (17 PNG-кадров ×2 +
  ref ×2 у `gen043`; 20 SVG-кадров ×2 + ref ×2 у `gen056`), `figures/l06/numbers.md`, baseline,
  `reports/viz-figures.json` (sha `cbbe2ed3…e36b`), `figures/viz/preview.html` (sha `d19993bc…829d`) —
  проверено независимо (94 файла манифеста); fingerprint
  `8b878a4b34bb915c6fcba4195a62123940be30bb9ae958aab417dd226e66caa8` == live; totals
  `212/206/6/35/400/25/1262`; aspect `141/375`.
- **ADR / allowlist / README:** 0047 ревизия **22**, 0034 ревизия **16**, 0048 — подраздел «VIS-26,
  пакет 6»; allowlist — **478** строк (`registry_problems == []`, `block_problems('VIS-26') == []`);
  `tests/README.md` содержит раздел «VIS-26, пакет 6» и `test_VIS26_06.py`, строки мастера
  обновлены (DONE 06, DEBT 10/146).
- **TOC чтения 06** — 29 блоков / 33 пункта, чтение 06 — 32 (`len(data['slides']) == 32`), как в
  `18b6ccb`; боксы l06 = 7 (не менялись — `test_VIS28` в прогоне VIS-27/28 зелёный; `test_ENV66`
  по отчёту кодера — 115 passed в группе A).

## 2. Chrome-факты (свежий замер тестера, headless 1280×900; `site_out/vis26-06-shots/tester-browser-facts.json`)

- 27 слайдов; layouts `{title: 2, text: 25}` (нормализовано к `{title: 2, text: 25}`, hero 0);
  `_page_contract_problems == []` (over = ∅, горизонтального скролла нет), `indicator` False у всех.
- `FILL_DEBT_06 = {1, 2, 3, 4, 5, 10, 12, 15, 19, 21, 22, 24, 25}` — 13 не-title слайдов с
  `fill < 0.5`; минимум **0.302** на слайде **3** (единственный с этим значением);
  `fill.min_ratio = 0.5` в `design/tokens.json` не понижен.
- `SHRUNK_OK_06 = {0: '24px'}`; title слайда 0 — `40px`; bodyVar-множество `{'32px', '24px'}`,
  titleVar `{'48px', '40px'}`; `minNonScript = 20` у всех; `bodyClientWidth = 1824` у всех.
- `dots = 27` у всех, `numText == '{n+1} / 27'` для всех 27; `blockText == section` для всех 27
  (включая 1–6 с section=H1 и 21–22 с section=«Ограничения модели»); слайд 23 — `title`.
- Пилотные реестры 02/16 (`FILL_BASELINE`, `SHRUNK_OK`, `FIGURE_TEXT_DEBT`) не расширены
  (`set(...) == {'l02','l16'}`); реестры 01/03/04/05 не менялись (в диффе — только строки
  ADR-токенов); долг 06 — отдельные `FILL_DEBT_06`/`SHRUNK_OK_06` в `tests/test_VIS26_06.py`.

## 3. Визуальная оценка (просмотрено 12 скриншотов из `site_out/vis26-06-shots/`)

`l06-00-light/dark`, `l06-01-light`, `l06-07-light/dark`, `l06-12-light`, `l06-17-dark`,
`l06-21-dark`, `l06-22-light`, `l06-23-dark`, `l06-24-light`, `l06-26-dark`:

- **Слайд 0** (title, 1087 tc, body 24px, title 40px) — «План занятия» целиком в кадре, список
  части 2 и примечание доходят до футера с запасом; в обеих темах читается, контраст нормальный.
- **Слайд 1** — bold-лид-титул и 4 тезиса с формулой $n=\dfrac{…}{\mathrm{MDE}^2}$ (KaTeX
  отрендерен), хвост «в части 1» не обрезан.
- **Слайд 7** (855 tc, fragment `vis26-06-part2` после c17) — самый тяжёлый текст; в обеих темах
  помещается (body 32px, fill ≥ 0.5). Замечание: первый тезис нового md дословно повторяет первую
  фразу существующей ячейки c17 («Часть 1 отвечала… под деньги…») — содержательная тавтология
  в рамках дословного §4, не дефект вёрстки; на будущее — кандидат на сокращение в тексте спеки.
- **Слайд 12** (487 tc) — 4 тезиса, много пустого места внизу (fill 0.487 → в `FILL_DEBT_06`);
  текст и формулы $P(\theta>0)$ читаются, «13 / 27» на месте.
- **Слайд 17** (514 tc) — заголовок «Поиск оптимальных α и n» с KaTeX, 4 тезиса, обе темы ок.
- **Слайд 21** (dark, 571 tc) — «Заключение», 4 тезиса, section-подпись «Ограничения модели».
- **Слайд 22** (light, 450 tc) — «Дизайн-плоскость n × MDE…», 3 тезиса с формулой; ок.
- **Слайд 23** (dark, title-layout, 124 tc) — заголовок + одна строка «Раздел перенесён…»;
  штатный title-слайд, ок.
- **Слайд 24** (light, 341 tc) — title с KaTeX «…при α = 0.5?», bold-лид «А что, если α = 0.5?»,
  3 тезиса; ок.
- **Слайд 26** (dark, 610 tc) — «Асимметрия вероятности внедрения», 4 тезиса с формулой
  $1-\Phi(z_{1-\alpha}-NCP)$ и долями 0.356/0.183/0.500/0.180/0.028; всё в кадре, контраст ок.
- **Наблюдение (не дефект пакета):** в футере-подписи секции на слайдах 17 и 24–26 сырой LaTeX
  `$alpha$` («Поиск оптимальных $alpha$ и $n$», «Проведение тестирования при $alpha = 0.5$?»):
  block-label рендерится как plain text, тогда как title/H2 рендерятся KaTeX-ом. Причина —
  существующие ATX-заголовки H2 с inline-математикой (source не меняется, `blockText == section`
  требует спека); лечится отдельной задачей (рендер block-label или чистка заголовков), вне §8.
- Переполнений, обрезаний текста, наложений на футер/контролы нет; обе темы читаемы.
  Фигур в колоде нет — оценивать шрифты/палитру фигур нечего; 8 static + 2 interact остаются в
  чтении и байт-в-байт `18b6ccb`.

## 4. Оценка долгов

- **FILL_DEBT_06 — 13 из 25 не-title (min 0.302, слайд 3): принять как долг, не FIX.** Это
  короткие тезисы (tc 312–671) и fragment-слайды; порог `fill.min_ratio = 0.5` не понижен,
  реестр зафиксирован фактом; для сравнения: 04 — 21 слайд в долге, 03 — 18, 05 — 12, 01 — 13.
  Слайд 3 (424 tc, 3 тезиса) — нормальный короткий тезис, пустое место внизу — стилистический
  долг, не дефект читаемости.
- **SHRUNK_OK_06 = {0: '24px'} (title 40px): принять как долг, не FIX.** Ужатие только на
  title-слайде 0; `minNonScript = 20` не нарушен, скриншот 0 в обеих темах читается; пороги/полы
  не менялись.
- **over = ∅** — переполнений нет; `layout_error` нет; columns 0.
- **Стилевой долг фигур l06** (6 static с легендой в осях, `foreign_color_figures` 2,
  `aspect_non_d3` 5 static + 21 interact) — не чинился, фигуры не менялись (byte-equal); в колоду
  06 не входит ни одна фигура, героев нет.

## 5. Найдено тестером / правки в `tests/test_VIS26_06.py` (файл — в границах тестера)

1. **Добавлена проверка «всего пунктов TOC 33 (H1 1 + H2 13 + H3 16 + H4 3)»** в
   `test_vis193_06_coverage_and_deck`: через зеркало `read.js` — `test_ENV40.toc_entries(d, None)`
   (инвариант §9 VIS-193.06: «TOC 06 = 29 блоков …; всего TOC-пунктов 33» ранее проверялся только
   косвенно через `test_ENV40`; теперь закреплён в пакетном тесте). Докстринг дополнен.
   Число тестов в файле не изменилось — **5** (`test_vis193_06_coverage_and_deck`,
   `test_194_06_texts_composition_figures`, `test_vis194_06_browser_fill_overflow`,
   `test_vis195_06_production`, `test_vis196_06_boundaries`).
2. Детекторы VIS-193.06 кодера проверены на невакуумность: перед мутантами стоит контроль
   `_vis193_06_problems(mut0, manifest, m26) == []` на полной in-memory модели
   (`_build_data_full` с фигурами/кадрами манифеста) и `[layout for slides] == LAYOUTS`; мутанты
   реально меняют данные (ATX → TOC 30, метки → 28 слайдов, снятие метки → 26 слайдов и т.д.).
   Правок не потребовалось.
3. Прочие инварианты §9 в `tests/test_VIS26_06.py` закрыты кодерами корректно (слой 95/123,
   манифест, байт-в-байт, границы, Chrome-реестры); ослаблений не найдено.

## 6. Логи прогонов (дословные последние строки)

Окружение всех прогонов: `PYTHONUTF8=1`, `TEMP=TMP=TMPDIR=site_out/v26t`,
`.venv-tests\Scripts\python.exe -m pytest`.

1) Пакет (мастер + 06/01/16/03/04/05, `-q -m "not slow and not aggregator"`, включает Chrome-узлы),
**до правки тестера** (состояние файлов кодера `4937008`):
```
34 passed in 126.37s (0:02:06)
```
2) Тот же пакет **после правки тестера** (финальный прогон):
```
34 passed in 116.97s (0:01:56)
```
3) `tests/test_VIS26_06.py --collect-only -q`:
```
5 tests collected in 0.18s
```
4) `tests/test_VIS26_06.py -q` (после правки тестера, 5 тестов, включая Chrome):
```
5 passed in 27.95s
```
5) `tests/test_AI_core_untouched.py -q -k "vis26"`:
```
2 passed, 85 deselected in 14.97s
```
6) `tests/test_AI_core_untouched.py -q -k "vis26 or vis07"` (включая
`test_neg_vis07_pinned_detectors` и `test_vis07_pinned_layer_guards`):
```
4 passed, 83 deselected in 23.59s
```
7) `tests/test_VIS18.py tests/test_ENV01.py -q -k "vis155 or vis158 or ENV01E"` (до коммита
тестера; правка `tests/test_VIS26_06.py` входит в allowlist VIS-26, окно грязного дерева не
мешало):
```
13 passed, 36 deselected in 13.72s
```
8) `tests/test_ENV09.py -q`:
```
12 passed, 1 warning in 51.57s
```
9) `tests/test_VIS07.py -q -m "not slow and not aggregator"` — 6 падений, все на Docker API
(среда: `permission denied ... npipe:////./pipe/dockerDesktopLinuxEngine`), в тестах
`test_inv_vis21_verify_interact_budgets[06/07/09]` и `test_inv_vis65_verify_manifest_ok[06/07/09]`;
остальные 24 (VIS-19/20/66/67/68/69, в т.ч. `vis19_problems` для 06/07/09) зелёные:
```
6 failed, 24 passed in 11.09s
FAILED tests/test_VIS07.py::test_inv_vis21_verify_interact_budgets[06] - AssertionError: 06: docker inspect course-tests:latest не удался: permission denied while trying to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine
FAILED tests/test_VIS07.py::test_inv_vis21_verify_interact_budgets[07] - AssertionError: 07: docker inspect course-tests:latest не удался: permission denied while trying to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine
FAILED tests/test_VIS07.py::test_inv_vis21_verify_interact_budgets[09] - AssertionError: 09: docker inspect course-tests:latest не удался: permission denied while trying to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine
FAILED tests/test_VIS07.py::test_inv_vis65_verify_manifest_ok[06] - AssertionError: 06: docker inspect course-tests:latest не удался: permission denied while trying to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine
FAILED tests/test_VIS07.py::test_inv_vis65_verify_manifest_ok[07] - AssertionError: 07: docker inspect course-tests:latest не удался: permission denied while trying to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine
FAILED tests/test_VIS07.py::test_inv_vis65_verify_manifest_ok[09] - AssertionError: 09: docker inspect course-tests:latest не удался: permission denied while trying to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine
```
10) `tests/test_VIS09c.py -q`:
```
25 passed in 23.17s
```
11) `tests/test_VIS27.py tests/test_VIS28.py -q`:
```
20 passed in 54.58s
```
12) `tests/test_VIS09f.py -q -m "not slow and not aggregator"`:
```
19 passed in 110.48s (0:01:50)
```
13) После коммита тестера (чистое дерево) —
`tests/test_VIS18.py tests/test_ENV01.py -q -k "vis155 or vis158 or ENV01E"` (VIS-158 проверяет дифф
VIS-18 на dirty-состояние):
```
13 passed, 36 deselected in 13.76s
```
14) После коммита тестера — границы VIS-196 по семи файлам VIS-26
(`-q -k "vis196"`, чистое дерево):
```
7 passed, 27 deselected in 26.10s
```

## 7. Не ослаблено / границы

- **Дифф от `PKG_BASE = 18b6ccb`:** 33 файла (32 до отчёта тестера + этот отчёт) — ноутбук
  только 06; `figures/l06/manifest.json` (только sha/cache/тайминги interact; прочие файлы
  `figures/l06/**` и все 94 файла манифеста — byte-equal); ADR 0034/0047/0048; `specs/VIS-26-06.md`;
  `reports/coder-VIS-26-06.md`, `reports/tester-VIS-26-06.md`; `tests/README.md`;
  `tests/test_AI_core_untouched.py`, `tests/test_ENV09.py` (ратификация `b1e20cc`),
  `tests/test_VIS07.py`, `test_VIS08a`, `test_VIS09b`, `test_VIS09c`, `test_VIS09f`, `test_VIS11`,
  `test_VIS16/17/18/19/20/22/25/27/28`, `test_VIS26.py`, `test_VIS26_01/03/04/05/06/16` — все в §8
  (плюс `tests/test_ENV09.py` по уточнению). `IMPROVEMENT-BACKLOG.md`/`docs/PROGRESS.md` не
  тронуты; вне разрешённых путей — ничего.
- **Другие занятия/практики:** `git diff --name-only 18b6ccb -- "1. Дизайн и анализ экспериментов"`
  = только ноутбук 06; практики не тронуты; `course_viz`, `env`, `design`, `site`, `data`,
  `figures/runner.py|build.py|restyle*|palette.py`, `tests/_facts.py`, `tests/test_B13h.py`,
  `research`, `docs/design`, `specs/VIS-19/20/22/25/26/27/28.md` — пустой дифф; `tests/test_VIS09e.py`,
  `test_VIS13.py`, `test_VIS06.py`, `test_VIS09d.py`, `test_B04.py`, `test_Q11.py`, `test_V15.py`
  не изменялись (вне диффа; их проверки — прежние).
- **86 существующих ячеек 06** — byte-equal `18b6ccb` по `cell_type/source/outputs/execution_count/id`
  и `metadata` (кроме `slideshow` ровно у 18 зарегистрированных); 25 новых md — ровно
  `{cell_type, metadata, source}`; 5 VIS-07 ячеек 06 — byte-equal базе и строго цепочкой
  (`metadata == {'id': cid}`, top-level `id`); `vis26-06-conclusion`/`vis26-06-design-plane` — после
  `l06-roi-result`, до `b11-appendix`; между `gen056` и `l06-sources` пусто.
- **Не ослаблено (выборочно проверено по диффу и прогонами):**
  - `tests/test_ENV09.py` — единственная правка: в `ALLOWED_06` добавлены ровно 6 токенов
    `1000, 315.68, 331398, 755.53, 947, 965.48` с комментарием про пробельные разделители тысяч
    (уточнение `b1e20cc`); ни одна проверка не снята; `12 passed`.
  - `tests/test_VIS07.py::vis19_problems` — узкая ветка для `key == '06'`: существующие 06 =
    база 027243d + ровно 18 зарегистрированных `slideshow` (все slide), прочее byte-equal; новые id
    06 = 5 VIS-07 + 25 `vis26-06-*`; 5 VIS-07 — непрерывным блоком в проекции без VIS-26-новых,
    перед `b11-appendix`, `metadata == {'id': cid}`, top-level id, source sha == слою; VIS-26-новые —
    `{cell_type, metadata, source}`, sha слою; ветка 07/09 — текстуально прежняя; в diff только
    эта функция и докстринг (+73/−12). `vis19_problems(nb06, base027243d, '06') == []`; VIS-07-слой
    ловит перенос conclusion/design-plane в цепочку.
  - `test_VIS09c`: `_vis77_problems` marked-ветка +`l06`; детектор «заведомо auto» переведён на
    `bad['l07']`; VIS-78 — 06: 43 метки/27 slide/16 fragment; VIS-80 — слой 95/123, keys +06;
    VIS-33/`_core_bytes_problems` — без изм. (06 не ADR_CORE); VIS-82 герои 19.
  - `test_VIS09f`: VIS-130 — **134/67/2/101/65**, `stream_l06 == []`; VIS-133 layouts
    161/297/32/19, герои 19; VIS-134 — `vis26_pilots` +l06, manifest-exception +l06, ветка
    ноутбуков (01,03,04,05,06).
  - `test_VIS09b`: pilot_slugs +l06; `test_VIS08a`: VIS-99 ветка +06 (43 метки, 27/16,
    `vis26-06-*`), детекторы 06; `test_VIS11`: ADR 0047 рев. 22 / 0034 рев. 16, D8/D3.1-факты
    пакета 6, «устаревшие» пакета 5 (кроме «героев 19» — текущее); `test_VIS16`: deck 509,
    layouts 509, `GUARD_ALLOWED` VIS-07 (`fn:vis19_problems`, `doc:module`), allowlist +06;
    `test_VIS17`: layouts/509, ветка manifest l06 (сверка с `18b6ccb` — только sha/cache/interact;
    к BASE `f4a19f6` допускается `figures` — VIS-17), `_vis17_notebooks_problems` — skip 06,
    ревизии 22/16; `test_VIS18/19/20/22/25/27/28`: 509/161/297/32/19/1916, ADR 22/16, D8/D3.1-токены,
    VIS-163 не менялся (дифф `test_VIS19.py` не содержит `vis163`/`browser_math`);
    `test_VIS26.py` (мастер): DONE/DEBT, факты 06, heroes, ADR, слой, `changed_lec`, детекторы
    сохранены; `test_VIS26_01/16/03/04/05`: ревизии 22/16, слой 95/123, DEBT 146, changed_lec +06,
    AI-границы +06, manifest-исключения l06, `REBASE_NODES` +`test_VIS26_06.py`.
  - `test_AI_core_untouched.py`: `VIS26_KEYS` +06, marks 95 / new 123, 06-детекторы (снятие
    `KcBAScD7_CiB`, подмена sha `vis26-06-part1`, INSERTED, сдвиг, лишние метки, лишний md,
    нечисловая правка), `test_neg_vis07_pinned_detectors` узко ожидает для 06 законную ошибку
    VIS-26-якоря `vis26-06-conclusion` при удалении `l06-roi-result` (для 07 — `[]`); прогон
    `-k "vis26 or vis07"` — 4 passed.
  - `assert`-счётчик в 25 ре-бейзлайн-узлах (`REBASE_NODES_06`) не уменьшен против `18b6ccb`
    (`test_vis196_06_boundaries`); удалённые строки в diff изменённых тестов — только переякоренные
    литералы ревизий/счётчиков.
- **TOC 29 / чтение 32 / ENV-06 g1 [70,71] / ENV-67 `l06-sources`** — подтверждено тестом
  `test_vis196_06_boundaries` и независимо (§1).

## 8. Находки и расхождения (честно)

1. **Находка (долг, не чинится в пакете 6): устаревший тест-пин VIS-14.** `tests/test_ENV31.py`
   `NEAR_MISSES = [("l01", "c60"), ("l02", "E2tV7JY0ibGs"), ("l12", "gen011"), …]`, а
   `tests/test_VIS14.py` `EXPECTED_NEAR_MISSES = [('l01', 'c48'), ('l02', 'E2tV7JY0ibGs'), …]` —
   после R100→c60 из VIS-26 пакета 1 (лекция 01, файл вне §8 пакета 6; `test_ENV31.py` и
   `test_VIS14.py` не менялись и не входят в разрешённые пути) `test_VIS14::test_vis122_env31_guard_matches_fact`
   смотрит на `env31.NEAR_MISSES` и падает на `('l01', 'c60') != ('l01', 'c48')`. Это НЕ регресс
   пакета 6 и не трогалось по границам; форману — отдельная задача (обновить ожидание VIS-14 до
   `('l01','c60')` либо перепроверить ENV-31), на пайплайн-гейт сейчас не влияет (лёгкий контур
   пакета 6 файл не запускал; кодер фиксировал то же в группе D).
2. **ENV-09 / ENV-33:** `numcheck.NUM_RE` не группирует пробельные разделители тысяч, поэтому 6
   токенов §4 (`1000, 315.68, 331398, 755.53, 947, 965.48`) ратифицированы в `ALLOWED_06` уточнением
   `b1e20cc`; значения подтверждены выводами базовых ячеек (`947755.530`, `1081315.679`, `707965.48`,
   `331398`). Проверка не ослаблена (добавлены только эти токены).
3. **Опечатка §3 спеки:** `OLD_MARKS` в §3 содержит `vPy_J0wQcQcUm`, фактический id ячейки c22 —
   `vPy_J0wCQcUm`; в тестах/слое использован фактический id (ратифицировано `b1e20cc`). В `CARDS`/
   `AFTER`/§4.1 спеки — верный id. Это была опечатка спеки, не реализации.
4. **Мастер vs пакетная (слайд 11):** удаление слайда 11 «Распределение ожидаемых эффектов» мастер
   `_vis26_problems` не ловит (у слайда 12 тот же `section`, покрытие блока сохраняется; мастер
   зелёный — проверено `assert m26._vis26_problems(mut, manifest) == []`), пакетная
   `_vis193_06_problems` краснеет по составу/titles; слайды 1/17/21 ловит и мастер. Спека §9
   говорит о мастере для 1/11/17/21 — фактически 11 ловит пакетная (зафиксировано в тесте, не
   ослабление: инвариант покрыт).
5. **Перенос `vis26-06-conclusion`/`vis26-06-design-plane` в середину VIS-07-цепочки** колоду не
   меняет (между ними только непомеченные ячейки VIS-07; относительный порядок slide-меток тот же),
   поэтому ни мастер, ни `_vis193_06_problems` не краснеют; нарушение ловит VIS-07-слой
   `_pinned_vis07_new_cell_errors` (проверено тестом).
6. **`test_VIS17` и манифест l06:** относительно BASE `f4a19f6` манифест l06 включает и `figures`
   (правка VIS-17 `l06-design-plane`, уже бывшая в базе); корректная сверка «только sha/cache/
   interact» — к состоянию перед пакетом `18b6ccb` (так и сделано: diff ключей ровно
   `{cache_key, interact, notebook_sha256}`).
7. **Среда:** Docker API в этой сессии отдаёт `permission denied` (npipe dockerDesktopLinuxEngine) →
   6 падений в `test_VIS07.py` (`vis21`/`vis65` для 06/07/09), остальные 24 прошли; это не дифф
   пакета (файл теста VIS07 менялся только в `vis19_problems`). Полный `test_AI_core_untouched` (широкий
   `-k`) и группа D в этом прогоне не повторялись — опираюсь на отчёт кодера (там 3 failed/84 passed,
   все среда: STOP П4, kagglehub, предсуществующий ENV-42b; Q08/Q17/B06a/B06b/VIS14 — среда/пины).
8. **Не запускалось (лёгкий контур):** полный набор, Docker-pytest, `-m slow`/`aggregator`,
   исполнение ноутбуков (`test_B05`/`test_Q02`), `test_VIZ_figures -m slow`, перевыгонка фигур.
   Новые md — только markdown без кода (состав 25 ячеек подтверждён). Chrome-замер выполнен
   браузерным узлом `test_vis194_06_browser_fill_overflow` (браузер найден, без skip); факты
   тестера — `site_out/vis26-06-shots/tester-browser-facts.json`.
9. **Наблюдение по контенту (не дефект):** на слайде 7 первый тезис нового md дублирует первую
   фразу существующей c17; тексты §4 дословны (sha), поэтому это не правится в пакете 6 —
   кандидат на будущую правку формулировки.
10. **Наблюдение по вёрстке (не дефект пакета):** в футере-подписи секции слайдов 17, 24–26 сырой
    LaTeX `$alpha$` (block-label как plain text); причина — существующие H2-заголовки с
    inline-математикой (source не меняется; `blockText == section`); отдельная задача на рендер
    block-label либо чистку заголовков.

## 9. Итог

VIS-193.06, VIS-194.06, VIS-195.06, VIS-196.06 — **PASS**. Тестовый файл
`tests/test_VIS26_06.py` — 5 тестов; правка тестера (проверка «всего пунктов TOC 33» + докстринг)
включена в этот отчёт и коммит тестера. Реализация кодера `7dfd390`/`99bf196`/`4937008`
соответствует спеке `specs/VIS-26-06.md` (включая уточнение `b1e20cc`); факты §6 спеки подтверждены
свежей сборкой; Chrome-долги (`FILL_DEBT_06`, `SHRUNK_OK_06`) приняты как зарегистрированные
храповиком факты, over = ∅. Единственная открытая находка вне пакета — устаревший пин VIS-14
(`l01/c48` vs `ENV31.NEAR_MISSES` `l01/c60`), файлы вне §8, форману.
