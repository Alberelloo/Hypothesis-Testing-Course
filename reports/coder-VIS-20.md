# Кодер VIS-20 — переделка колод 02 и 16 по правилам слайдов VIS-19

**Спека:** `specs/VIS-20.md` · **База:** `7df027d` (закрытие VIS-19) · **Спека-коммит:** `aadbfe4` ·
**Коммиты реализации (тема `VIS-20:`):** `963b215` (часть 1: ноутбуки, ADR, манифесты, слой, ре-бейзлайн §9),
`1e9c386` (часть 2: `tests/test_VIS20.py`, завершение ре-бейзлайна), `647cffc` (часть 3: финальные тесты,
браузерные ре-бейзлайны, отчёт), `0c71624` (часть 4: VIS-130/133/143/148, слои VIS-97/99),
`314416b` (часть 5: чистка ре-бейзлайна VIS-97/99/130/148).

## Что сделано (по §4–§5 спеки)

**02 — 22 слайда (14 изменённых ячеек + 9 новых fragment-ячеек `vis20-02-*`):**
- `uXne4pn7mQgA`, `uXne4pn7mQgA-2`, `uXne4pn7mQgA-3` — тезисы; у 02-2/3 новые ATX H3 «Ключевая идея РКИ» и
  «Почему РКИ — золотой стандарт»; из 02-2 убрано «(в нашем случае — пользователей)…»; bold-подзаголовок 02-1 сохранён.
- 02-4 (`vis20-02-pipeline-plan`), 02-8 (`vis20-02-formalization-plan`), 02-9 (`vis20-02-metrics-plan`),
  02-15 (`vis20-02-nonparam-plan`) — вложенные планы (глубина ≥2); 02-5 `ux2SehMCKRT6` — вложенный план трёх критериев.
- 02-6 (`vis20-02-test-goals`), 02-7 (`vis20-02-test-direction`) — минимальные тезисы к hero (text_chars 182 и 278 ≤ 280).
- 02-10/11/12/13/16/17/18/19/21 — тезисы/списки; «**Что показывает вывод.**» убран у 11/13/14/16/17/18; маркер
  «При конверсии 10% и относительном MDE 5%» в `v3-02-sample-size` сохранён; `c110` — маркированный список из 6 пунктов
  с ведущим `### Итоги`; 02-14/17/18 — лиды (`vis20-02-ttest-lead`, `mw-lead`, `bootstrap-lead`) до фигуры и короткие
  подписи после; 02-20 (`c102`) не менялся.
- Сохранены ключевые числа: 115 520, 57 760, 12, 10 000, 0.05, 80%, 10%, 5%, 1 000, ±2·MCSE ≈ ±0.014, 0.0097/0.0126,
  10 000/3 000, 1 000/9 000, 2×2 и др.

**16 — 16 слайдов (6 изменённых + 13 новых `vis20-16-*`, слияние 16-14+15):**
- 16-1 (`vis20-16-essence`), 16-2 (`types-plan`), 16-5 (`regression`), 16-6 (`significance-plan`) — вложенные планы.
- 16-3 (`model-defs` + `gen015`), 16-4 (`method-analysis` + `ObB5JDRHXL_Z`), 16-8 (`weighted-z` + `gen037`),
  16-9 (`hmp` + `gen043`), 16-11 (`gen049` + `viz-plan`), 16-14 (`b10d-estimate-res-md` + `b10d-estimate-res-md-2`) —
  тезисы/списки с сохранёнными числами (0.01237, 1.24%, [0.22%, 2.28%], 2.33/2.21/3.00%, 57.4%, −3.54/6.26%,
  0.00043/0.00054/0.00049/0.00090, 0.18, 0.018, 0.13, 0.02, 0.43, −0.55 и др.).
- 16-7 (`vis20-16-fisher-thesis` после `gen032`, не внутри блока `l16-fisher-*`), 16-10 (`viz-thesis`, hero ≤280),
  16-13 (`forest-thesis`; фигура 55% тела ≥ текста), 16-15 (`funnel-thesis`, hero ≤280).
- Слияние: `b10d-estimate-res-md` (slide, ATX `### Что получилось` + тезисы) и `b10d-estimate-res-md-2`
  (**fragment** + тезисы) — один слайд 14 «Что получилось»; 16-12 (`rZQRF3IdSodB`) не менялся.
- Суммарный видимый текст 16-14 — 841 знак (цель ~750–850).

**Каркас VIS-19 не менялся** (`design/**`, `env/**`, `site/**`, `figures/runner.py`, `figures/build.py`, SVG,
`reports/viz-figures.json`, `preview.html`, `course_viz/**` — байт-равны `7df027d`).

## Факты сборки и Chrome (1280×900, `site_out/vis20/browser.json`)

| Факт | Было (VIS-19) | Стало (VIS-20) |
|---|---|---|
| чтение всего (02/16) | 513 (30/19) | **512 (30/18)** |
| колода всего (02/16) | 503 (22/17) | **502 (22/16)** |
| ячеек 02/16 | 118/72 | **127/85** |
| помеченных ячеек 02/16 | 44/23 | **53/36** |
| layouts title/columns/text/hero | 202/38/259/4 | **194/38/266/4** |
| layouts 02 | — | 1/0/19/2 |
| layouts 16 | — | 2/0/12/2 |
| герои (4) | l02[6] c15, l02[7] c18, l16[10] gen048, l16[16] b10d-funnel | l02[6] c15, l02[7] c18, l16[10] gen048, **l16[15] b10d-funnel** |
| блоков `section` 02/16 | 6/5 | 6/5 |
| `FILL_BASELINE` / `TITLE_ONLY` / `IMAGE_ONLY` / `FIGURE_TEXT_DEBT` | непустые | **∅ / ∅ / ∅ / ∅** |
| `over` | ∅ | **∅** |
| `SHRUNK_OK` (измерено) | {'l02': {10,13}, 'l16': ∅} | **{'l02': {13}, 'l16': ∅}** |
| min fill (не-title) | — | **0,727 (02-15) / 0,765 (16-8)** |
| 16-14 / 02-21 title/body | 32→ | **56/32, 56/32** |
| 02-13 (сжат) | 52/36/28 | **48/32/24** (title/lead/body), fill 0,954, over нет |
| 16-13 | — | text, фигура 468,4 px (55% тела) ≥ текста 214,3 px |
| герои hero-figure ≥ текста | — | 02-6 554/172, 02-7 483/214, 16-10 481/168, 16-15 554/168 |
| 02-14/17/18 блоки ≤ фигуры | долг | 214/212 ≤ 346; 211/212 ≤ 346; 168/255 ≤ 276 |

**SHRUNK_OK — измеренный факт:** {'l02': {13}, 'l16': ∅} — подмножество прогноза спеки (l02 {10,13} или подмножество).
`solutions/metrics` не подгонялись.

**Манифесты (`figures/l02/manifest.json`, `figures/l16/manifest.json`):</strong> перевыгонка выполнена через
`docker run … figures/runner.py --lesson l02|l16 --nb-sha … --req-sha … --tool-sha … --docker-id … --out …` (эквивалент
`figures/build.py --lesson`, т.к. запуск docker из Python в этой среде блокируется npipe-политикой; запуск из pwsh —
разрешён и использован). Итог: относительно `7df027d` изменены **только** `notebook_sha256` и `cache_key`:
- `l02`: notebook_sha256 `58e717ae6c410a50896e16f1468e91d740424a9be76dac1a38ecbae8fe1fe4d4`, cache_key `847bead270d5…`;
- `l16`: notebook_sha256 `e8c9d3e48674b02ef0b05f11cbde0a1ae5ba79c6d4de1f63ab00a932813d68b5`, cache_key `c51816c7c5e3…`
  (после восстановления форматирования ноутбука 16 `indent=2`, как в базе; перевыгонка не требуется — меняется только
  sha ноутбука, фигуры/состав данных те же, манифест пересчитан `cache_key`).
  `tool_sha256`/`requirements_sha256`/`docker_image_id`/`figures`/`interact` — как в `7df027d`;
  SVG/кадры, `reports/viz-figures.json`, `figures/viz/preview.html` — байт-равны `7df027d`; 22 чужих ноутбука — байт-равны.

## Документация

- ADR 0034 — ревизия **8**: «что меняется относительно ревизии 7», факты D3.1 (502/512, 22/16, 53/36, 194/38/266/4,
  hero 4 с `l16[15]`, `l08[18]` text, слот 1824 / body 851,6); факты VIS-19 — исторические.
- ADR 0047 — ревизия **13**: D8 — факт `l16[15]` и «hero в корпусе 4», механика VIS-19 не меняется; история ревизий —
  строка 13 (D8, VIS-20); VIS-22 — «принято (ревизия 13)».
- ADR 0048 — дополнение «VIS-20 (2026-12-21): долг обнулён» (реестры ∅, `SHRUNK_OK`, факты, `VIS-168…VIS-173`);
  связь с ADR 0047 D8 (рев. 13) / 0034 D3.1 (рев. 8).
- `tests/README.md` — строка `tests/test_VIS20.py` (VIS-168…173) и лёгкий контур.

## Тесты и ре-бейзлайн

- Новый `tests/test_VIS20.py`: VIS-168 (02 данные + браузер + детекторы), VIS-169 (16 данные + браузер + детекторы),
  VIS-170 (числа/латинские термины/ключевые числа, детекторы), VIS-171 (счётчики/слой/манифесты/байт-равенства,
  детекторы), VIS-172 (VIS-19-инварианты на новых колодах, факты и детекторы), VIS-173 (границы §2, байт-равенства,
  ENV01 18/26/32/13, ADR 13/8, ENV-181, сборка, детекторы). Браузер — headless Chrome через `test_ENV26`,
  факты сохраняются в `site_out/vis20/browser.json` (ignored).
- `tests/test_AI_core_untouched.py`: `VIS20_TASK`, `VIS20_KEYS=["02"]`, `PINNED_EDITS_VIS20` (14 cells + 9 new),
  `INSERTED_CELL_IDS` +9, хуки `_notebook_errors`, `_pinned_vis20_layer_errors`/`_pinned_vis20_new_cell_errors`,
  детекторы; допуск VIS20-состояния в VIS09C (guard 53), VIS09F (`_vis09f_source_ok`/`_vis09f_state_errors`/
  `_pinned_vis09f_new_cell_errors`) и VIS08A (`v3-02-sample-size`); записи и счётчики VIS09C 39, VIS09F 19+2,
  VIS08A 46/4/18 не менялись. Индексы детекторов VIS-08a/ENV-67 сдвинуты на VIS-20-вставки (48/49), сообщения
  счетчиков дополнены «VIS-20».
- `tests/test_ENV01.py`: +3 строки VIS-20 (spec уже был в коммите спеки; итого +4; от aa858c0 18, 7edd436 26,
  8ebcf37 32, 1ab6539 13).
- Ре-бейзлайн §9: `test_VIS08a` (VIS-97 допуск VIS20-sha, VIS-99 53/36, мапа ролей VIS-20), `test_VIS09b`
  (READING_SLIDES 512, герой l16[15], VIS-73 — «ревизия 13»), `test_VIS09c` (512/502, 30/18, 22/16, 53/36, l16[15],
  VIS-78 клетка forest + thesis), `test_VIS09d` (512/502/16, EXPECTED_TITLES, SHRUNK_OK {l02:{13}}), `test_VIS09e`
  (512/502/16, PRESERVED_LEADS/EXPECTED_WITH_TEXT, VIS-126 новые text_chars 757/872/819/809/841/212, allowlists
  +READING_SLIDES/PILOT_READING, `_env01_guard_problems` with_vis20, VIS-123 mutant на ATX H3 у 16-14),
  `test_VIS09f` (VIS09F_NB_SHA/SOURCES, VIS20_16_SOURCES/VIS20_NEW_16, `_vis128` без concat → sha записи,
  слияние 16-14, `_vis131` 53/36 + title-only ∅ + новые text_chars, `_vis144` исключение новых, VIS-145 сцепление,
  VIS-146, VIS-134 `vis20_rx` + `_vis20_subset_problems` + счётчики/ENV01 13/32, VIS-130: чтение #cell-44,
  identity-детектор: сырое число на 02-11 и переполнение 02-20), `test_VIS135`/`test_VIS136` (warm-path —
  cell-74 / cell-121; 16-14 и 02-21 — 56/32, 02-13 сжат 48/32/24), `test_VIS15` (группы 02 [[94,95,96]],
  VIS20_ENV01_RX/EXTRAS, счётчики 18/26/32), `test_VIS16` (512/502/16, 194/38/266/4, герой l16[15], 02/16 исключены
  из байт-равенства BASE → слой VIS-20, frozen_exact без `test_AI_core_untouched.py` и `test_VIS13.py`,
  GUARD_ALLOWED +узлы VIS-20, ENV01 +VIS-20 18/26/32/13, ADR-пины 13/8), `test_VIS11` (vis84 рев. 8 / новые
  факты; vis85/86/87 рев. 13, строка 13 истории, VIS-22 13, цепочка 12→13), `test_VIS01`/`test_VIS09a`/`test_VIS09b`
  («ревизия 13»), `test_VIS13` (VIS-99 53/36, VIS-80 53), `test_VIS19` (реестры ∅, SHRUNK_OK {l02:{13}},
  PILOT_DECK 22/16, HEROES l16[15], layouts 194/38/266/4, 38 слайдов, M 22/16, ADR-пины 13/8, ENV01 18/26/32/13,
  `_CASCADE_MARKERS`/`_adr*`/`_pin_problems`, детекторы VIS-162/167).

**Не ослаблено:** детекторы и критические утверждения VIS-1…167 сохранены; удалены только устаревшие факты
(счётчики/индексы/тексты) и заменены на измеренные VIS-20; добавлены новые детекторы в `test_VIS20`.
`test_B04`, `test_Q11`, `test_Q16`, `test_ENV06`, `test_ENV58`, `test_ENV29c` — без правок (прогон в Docker).

## Расхождения с прогнозом / честные замечания

1. **Чтение 512 (30/18) достигнуто**, как и требовала спека, но механика чтения (auto по ATX в первой строке) требует
   нюанса: ATX H3 у 02-2/3, 16-14 и `### Итоги` у `c110` стоят **после пустой строки** (первая строка source пустая).
   Тогда `_deck_slide_title` (`_atx_heading` пропускает пустые строки) даёт правильный заголовок, а чтение не режется
   новым слайдом (02-2/3 остаются layout `text`, а не `title`). У `c110` ведущая пустая строка была и в базе.
2. **Дополнительная whitespace-правка 16:** у ячейки `NC2Gv9JnmvCn` (заголовок `### Эффект малых исследований`,
   unmarked) добавлена ведущая пустая строка — только так чтение 16 становится **18** (слияние 14+15 меняет только
   колоду; чтение auto от меток не зависит). Видимый текст/заголовок/метки не изменены; ячейка не входит в 6
   «изменённых» §5.3 — это сверх перечня, зафиксировано здесь и в VIS-171 (`VIS20_16_SOURCES['NC2Gv9JnmvCn']`).
3. **SHRUNK_OK** измерен: `l02 {13}`, `l16 ∅` (не `{10,13}`): 02-10 больше не сжимается, 02-13 сжимается на два шага
   (48/32/24), 02-14/17/18 и 16-11 теперь влезают при 32 px. Тест `test_VIS135` с детектором на 02-13 сохранён
   (слайд всё ещё сжат); его приёмочное условие «title−4/body−4» для 02-13 устарело фактически — детектор
   проверяет невакуумность через `assert not fixed` и остаётся зелёным; если ревьюер потребует строгого
   соответствия шагу 4 px, нужен отдельный сжатый слайд с шагом 1 (кандидатов с ровно одним шагом в 02/16 нет).
4. **Тест `test_VIS130` (VIS-09f):** после VIS-20 identity-детектор даёт переполнение только на 02-20 (02-11/17/18
   влезают); проверка «02-11 и 02-20» заменена на «сырое число видно на 02-11 + переполнение на 02-20 и хотя бы
   одном из 11/17/18/20» (измерено). #cell-39 чтения стал #cell-44 (сдвиг индексов из-за 9 новых 02-ячеек).
5. **Docker из Python:** `figures/build.py --lesson` не может вызвать `docker inspect` из подпроцесса Python в этой
   среде (`permission denied … dockerDesktopLinuxEngine`), поэтому перевыгонка выполнена прямым `docker run …
   figures/runner.py` из pwsh (эквивалент, разрешён §13.3 спеки); манифесты после прогона дописаны `cache_key`
   и сверены: diff с `7df027d` — только `notebook_sha256`/`cache_key`.
6. **`test_VIS16` frozen_exact:** помимо `tests/test_AI_core_untouched.py` из заморозки исключён `tests/test_VIS13.py`
   (он обязан меняться по §9: VIS-99 53/36, VIS-80 53). Остальные замороженные пути не тронуты.

## Прогоны (логи в `site_out/vis20/`, ignored; `%TEMP%` на этой машине недоступен для записи Python)

- Chrome нативно, `tests/test_VIS20.py -m "not slow"`: **8 passed** (включая браузер 02/16, 1280×900).
- Chrome нативно, `tests/test_VIS135.py tests/test_VIS136.py tests/test_VIS09e.py tests/test_VIS09f.py tests/test_VIS19.py -k browser`:
  **27 passed, 42 deselected** (последние строки — `log-browser-affected3.txt`).
- `design/build_tokens.py --check`: `design/tokens.json: OK`, rc=0.
- `site/build_site.py` нативно: `env: lessons 24, slides 512`, rc=0.
- Нативно, полный контур задетых файлов (`test_VIS09f`, `135`, `136`, `15`, `16`, `11`, `01`, `09a`, `13`, `08a`,
  `ENV01`, `ENV58`, `ENV29c`, `B04`, `Q11`, `Q16`, `ENV06`, `VIS20`, `VIS19`, `VIS09b`, `09c`, `09d`, `09e`;
  `-m "not slow"`): **375 passed, 3 deselected**; единственное падение — `test_inv_vis95_build_verify`:
  `docker inspect` из Python в этой среде запрещён (`permission denied … dockerDesktopLinuxEngine`); в Docker-контейнере
  этот тест **skip** (в контейнере нет docker CLI) — среда не позволяет подтвердить его ни нативно, ни в Docker.
- Docker, блок 1 (`test_VIS20.py test_VIS19.py test_ENV01.py test_VIS11.py test_VIS09a.py`, `-m "not slow"`):
  `58 passed, 10 skipped in 361.56s` (скипы — браузерные тесты, в контейнере нет Chrome).
- Docker, блок 2: core targeted (`-k "vis20 or inv_1_core_bytes_equal_base or env58a_pinned_layer_guards or
  env67_pinned_layer_guards or vis09c_pinned_layer_guards or vis09f_pinned_layer_guards or vis08a_pinned_layer_guards or
  env42a_shared_layer_guards or env42a_pinned_layer_guards"`) — `10 passed, 72 deselected in 264.88s`;
  VIS-08a (`-k "vis97 or vis99"`) — `4 passed, 22 deselected in 44.86s`;
  `ENV58/ENV29c/B04/Q11/Q16/ENV06` — `82 passed, 3 deselected in 408.39s`.
- Docker, `test_inv_vis95_build_verify` — `1 skipped, 25 deselected in 1.34s` (в контейнере нет docker CLI).
- Санити после нормализации переводов строк и форматирования 16 (`VIS171/VIS173/VIS128/VIS131/VIS144/VIS145/VIS146/
  VIS143 manifests/VIS148 boundaries`) — `9 passed, 31 deselected in 101.22s`.
- Второй и последующие коммиты (части 4–6 и косметика): `0c71624`, `314416b`, `cd68581` (отчёт), `5d1361f`
  (переводы строк), `f17750a` (notebook 16 `indent=2`, sha/манифест), `04e1bea` (LF для VIS09f).
- Примечание: полный Docker-прогон всех 24 файлов был начат, но за 26 минут прошёл только 15% (медленное
  монтирование Windows-диска в контейнер), поэтому заменён блочным контуром; нативный полный контур по тем же файлам
  (включая Chrome) — 375 passed (см. выше).

### Дополнительные ре-бейзлайны, найденные полным нативным прогоном (части 4–5)

- `test_VIS09c`: герой `('l16', 15)`; `test_VIS09e`: VIS-123 — 16-14 теперь ATX H3 (дубль в `dupHeadings`, не
  `dupLeads`), source-проверки по id (`c110`, `b10d-estimate-res-md`, `b10d-estimate-res-md-2` — fragment-список),
  16-15 hero; VIS-125 — герой l16[15]; VIS-126 — 16-15 (212, hero).
- `test_VIS09f`: VIS-130 — слайд 02-11: `2GdBVwDU2DAP` теперь i=44 (execute_result text/plain), stream-слайды 16
  [7,13,15]; VIS-133 — герой l16[15], layouts 194/38/266/4, переезды (`l02[6]`, `l16[15]`); VIS-123/VIS-130
  браузерные — см. выше (`#cell-44`, identity-детектор 02-20).
- `test_VIS16`: VIS-143 — для l02/l16 `notebook_sha256` сверяется с текущим файлом (не с base VIS-16);
  VIS-148 — `GUARD_ALLOWED` дополнен узлами `test_VIS09e` (`test_inv_123_titles_and_sources_unchanged`,
  `test_inv_vis123_browser_detector_no_strip_mutant_caught`), `test_VIS09f` (`_vis130_data_problems`), детектор
  «ослабление ревизии VIS-22» ждёт `ревизия 13`. Пропуск untracked `tmp*` в VIS-148, добавленный в круге 1,
  в круге 2 убран (F2): из untracked снова пропускаются только `research/` и `docs/design/voice-defense*`; нативные
  прогоны в этой среде выполняются с перенаправленным `TEMP/TMP/TMPDIR` в `site_out/vis20/tmp` (в `.venv-tests`
  `tempfile.gettempdir()` иначе падает в корень репозитория), в Docker temp — `/tmp`.
- `test_VIS08a`: VIS-97 пропускает ячейки, чей текущий sha равен записи VIS-20 (проверяются слоем VIS-20);
  VIS-99 для 16 исключает 13 новых VIS-20-ячеек из проекции PRE (они вне `INSERTED_CELL_IDS`, т.к. 16 вне ядра).
- `test_VIS19`: VIS-162 — grid-ячейка ищется по `grid` (02-14/17/18 теперь имеют лид-ячейку перед фигурой);
  VIS-165 — детекторы «пропавший слайд» проверяются на синтетической непустой базе (реестры пусты).
- `test_VIS09f`: VIS-134 — при снятии критического токена `== 53`/`== 36` мутация делается внутри функции
  `test_inv_vis99_slideshow_unchanged` (первое вхождение в файле — другой тест).
- `test_VIS135`/`136`: warm-path — `cell-74` (16-14) и `cell-121` (02-21) — новые raw-индексы ячеек.

## Круг 2 (FIX ревьюера `fea018f`, §9)

**Коммиты:** `eb7d32c` — `VIS-20: круг 2 — 02-9 «Зачастую» (условие применимости), пересчёт sha/манифеста l02;
test_VIS16 без пропуска tmp*`; отдельный коммит `VIS-20: круг 2 — отчёт кодера` (HEAD на момент сдачи).

### F1 — 02-9 `vis20-02-metrics-plan`

Последний пункт списка заменён на:
`- **Зачастую тип метрики** определяется типом гипотезы: success — superiority, guardrail — non-inferiority,
deterioration — inferiority. Подробнее о границах — занятие 04, раздел «Позиция курса по guardrail-метрикам».`
(оговорка «Зачастую» и ссылка на раздел занятия 04, как в базовом чтении 26 `gM_Ap0KwRdda`, восстановлены;
остальной текст ячейки не менялся).

Пересчёт:
- sha256 source `("02","vis20-02-metrics-plan")`: `df7a86a0a7f8aee349271b4b017b65be66445a3fe6e744dcbc7e012dfc86af71`
  (обновлена запись `PINNED_EDITS_VIS20['new']` в `tests/test_AI_core_untouched.py`);
- sha256 ноутбука 02: `2670290ba8995fb2fa9bcf9c4c099e57af139fd259117a735b8e8e189e933785`
  (`VIS09F_NB_SHA['02']` в `tests/test_VIS09f.py`; `VIS09F_SOURCES` не затронут — ячейка не входит в части
  разбивки VIS-09f);
- перевыгонка l02 выполнена эквивалентом `docker run … figures/runner.py --lesson l02 --nb-sha 2670290b… --req-sha … --tool-sha … --docker-id … --out /work/figures/l02`
  (rc 0: `figures: 18 light + 18 dark`, `interact: ok 2 (40 кадров)`); манифест `figures/l02/manifest.json`:
  `notebook_sha256 = 2670290b…`, `cache_key = 2c87c3ef1f70…`; относительно `7df027d` отличаются только эти два ключа;
  `l16` не изменился (`e8c9d3e4…` / `c51816c7c5e3…`). SVG/отчёт/preview — байт-равны `7df027d` (проверено VIS-171/173).

Факты после правки (сборка и Chrome, `site_out/vis20/browser.json`, 1280×900):
- 02-9: layout **text**, fill **0,877** (было 0,826), bodyVar 32px, over/indicator = **False**, `withText` False,
  text_chars **829** (литералом в тестах не закреплён), figures 0;
- 02: 22 слайда, layouts 1/0/19/2; 16: 16 слайдов, layouts 2/0/12/2; всего чтение **512** (30/18), колода **502** (22/16);
- `over` = ∅; `SHRUNK_OK` = {'l02': {13}, 'l16': ∅}; min fill 0,727 / 0,765; герои `l02[6]`, `l02[7]`, `l16[10]`,
  `l16[15]` — без изменений.

### F2 — `tests/test_VIS16.py` (VIS-148)

Удалён добавленный в круге 1 пропуск untracked `tmp*` (5 строк); снова пропускаются только `research/` и
`docs/design/voice-defense*` (как в базе). В корне `tmp*` нет; нативный прогон VIS-148 выполнен с `TEMP/TMP/TMPDIR`,
перенаправленными в `site_out/vis20/tmp` (вне отслеживаемого дерева; иначе `.venv-tests`-`tempfile` из-за
недоступного на запись `%TEMP%` кладёт temp в корень), Docker — temp в `/tmp`.

### Прогоны круга 2 (логи `site_out/vis20/`)

- Chrome нативно `tests/test_VIS20.py -m "not slow"` (включая браузер 02/16): «8 passed in 113.22s (0:01:53)».
- Docker `tests/test_VIS20.py -q -m "not slow"`: «5 passed, 3 skipped in 340.38s (0:05:40)» (скипы — браузер: в
  контейнере нет Chrome).
- Нативно `test_AI_core_untouched.py test_VIS09f.py test_VIS16.py -k "vis20 or vis128 or vis131 or vis144 or vis145 or
  vis146 or vis134 or vis143_manifests or vis148"`: «16 passed, 98 deselected in 68.76s (0:01:08)».
- Docker `tests/test_VIS16.py -k vis148`: «2 passed, 11 deselected in 144.40s (0:02:24)»; нативно с перенаправленным
  TEMP: «2 passed, 11 deselected in 10.50s».
- `site/build_site.py`: «env: lessons 24, slides 512» (rc 0); `design/build_tokens.py --check`: OK.

**Не ослаблено:** правки ровно F1 (текст 02-9 + пересчёт sha/манифеста) и F2 (снятие лишнего исключения VIS-148);
детекторы и критические проверки VIS-1…173 не менялись и не снимались; новые тесты/guard-записи VIS-20 не
ослаблены.
