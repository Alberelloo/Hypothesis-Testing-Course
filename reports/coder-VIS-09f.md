# Кодер VIS-09f — круг 1 (f1): stream на слайдах, hero по фактическому слоту, ADR 0047 рев. 10

**Задача:** VIS-09f (f1), спека `specs/VIS-09f.md`, раздел «Круг 1 (f1, 2026-12-20): код/вид — stream, hero по
фактическому слоту, ADR рев. 10». База: `autonomous-merged`, HEAD `338be82` (коммит спеки f1); START задачи —
`8ebcf37` (коммит, добавивший `specs/VIS-09f.md`).

## Что сделано

1. **Т.1 stream (`env/js/deck.js::staticOutputs`).** `stream` отбрасывается; `execute_result` отбрасывается,
   только если `data ⊆ {text/plain}`; `display_data`, `error`, `execute_result` с `text/html` (таблицы),
   изображением или plotly остаются; widget-view отбрасывается как прежде. `render.js`/`read.js` не изменены
   (байт-равны `8ebcf37`): в чтении `pre.stream` и `pre.output` остаются.
2. **Т.2 hero (`env/build.py`).** Рядом с `SLIDE_FIG_VB = 900.0` добавлены `SLIDE_HERO_HEIGHT_FRAC = 0.65` и
   `SLIDE_HERO_BODY_H = 790.4` (= `canvas.h − 2·pad − font.title·1.15 − pad/4` по токенам). Добавлен
   `_cell_figure_count(cell, figures, interact)` (манифест `figures[cid]` dict → 1 / list → len, собранные
   `cell['figures']`, interact → 1, иначе число фигурных выводов). `_deck_layout`: `slot_w = min(canvas_w −
   2·pad, 0.65·790.4·aspect)`, hero ⟺ 1 фигурная ячейка & 1 изображение & `text_chars ≤ 280` & `aspect > 1.2` &
   (`min_font is None` или `min_font·slot_w/900 ≥ 24`). `slide['figures']` осталось числом фигурных ячеек.
   Факт: `l08[18]` `hero → text`; hero в корпусе 0; layouts title 206 / columns 38 / text 256 / hero 0.
3. **Т.3 ADR и документация.** `docs/decisions/0047-visual-language.md` — ревизия 10: шапка, D8 (новая
   hero-формула, «ровно одно изображение», stream-политика, KaTeX-пол `.mtight` 0.5em / `title ≥ 2N` только при
   `.katex`), строка VIS-22 «ревизия 10», инварианты VIS-130/132/133, строка 10 истории; строки 1–9 не тронуты.
   `docs/decisions/0034-lecture-environment.md` — ревизия не поднята, в D3.1 добавлена пометка об историческом
   факте VIS-09c и ссылка на ADR 0047 D8 рев. 10. `env/README.md` — stream-политика, hero-формула, KaTeX-пол.
   `tests/README.md` — ревизия 10 в текущих описаниях (VIS-01/09a/11), строка `test_VIS09f.py`, история правок.
4. **Т.4 `tests/test_VIS09f.py` (новый).** VIS-130 (JS-фильтр, байт-равенство чтения, данные корпуса, браузер
   02/16, детекторы), VIS-132 (floor, CSS, отсутствие `.mtight`-правила/токена, байт-равенство VIS-28, ADR,
   браузер 16-14 48/24 и 02-19 60/32, детекторы), VIS-133 (константы/формула, корпус, синтетика, браузер
   `l08[18]`, детекторы мутантов build), VIS-134 (границы коммитов, замороженные области, счётчики, whitelist
   ENV01, стражи VIS-127/VIS-106, детекторы синтетической истории/списков/ослабления).
5. **Т.5 ре-бейзлайны.** `tests/test_VIS09b.py` (VIS-30/73/11: `_hero_slot_w`, `_cell_image_count`, «ровно одно
   изображение», `heroes == []`, `l08[18]` text, ревизия 10, цепочка 8→9→10), `tests/test_VIS09c.py` (VIS-82:
   формула/одно изображение, `all_heroes == []`, `l08[18]` text, кортеж `('c15','c18','c100')` сохранён),
   `tests/test_VIS09e.py` (`POST_OVERFLOW` → `{'l02': {1}, 'l16': set()}`, VIS-125 без «остатка stream», VIS-126
   hero = [], allowlist VIS-127 + новые имена, ветка «добавлено» по allowlist, база `test_ENV01` → `8ebcf37`,
   `VIS09F_ENV01_EXTRAS`), `tests/test_VIS11.py` (VIS-85/86/87: ревизия 10, строка 10, D8 ↔ формула/stream/KaTeX,
   `REBASE_REPLACEMENTS` 8→9→10), `tests/test_VIS01.py` и `tests/test_VIS09a.py` (пины на ревизию 10),
   `tests/test_VIS13.py` (`VIS09C_VIS09F_FNS`), `tests/test_ENV01.py` (+3 строки).

## Факты (после сборки `site/build_site.py`, rc 0; `design/build_tokens.py --check` rc 0)

- Чтение: lessons 24, slides 513; колода 500 (l02 20, l16 16); schema 2; помеченных ячеек 39/21.
- Layouts: title 206 / columns 38 / text 256 / hero 0. `l08[18]` — `text` (aspect 1.778, `slot_w` 913.47,
  `min_font` 12.854947, кегль в слоте 13.05 < 24; по старому слоту 1728 было бы 24.68 ≥ 24).
- Старое правило даёт ровно одного hero — `l08[18]`; переезд один.
- Stream по корпусу: 184 слайда со stream; 77 слайдов с `execute_result` + `text/plain`; только `text/plain` —
  5 выводов на `l02[9]`, `l10[2]`, `l10[8]`, `l10[11]`, `l10[17]`; 0 слайдов без markdown/вывода после фильтра.
  `02` stream-слайды `{9,11,12,14,15,16,18}`, `16` — `{7,13,15}`.
- HTML-таблицы `execute_result` с `text/html`: 114 уникальных выводов на 73 слайдах (118 — по всем
  `data.cells[*].outputs`, включая ячейки вне слайдов) — остаются на слайдах.
- `02-9` (`2GdBVwDU2DAP`): в данных outputs сохранены (stream + `execute_result` с `0.16679780437430508`);
  на слайде сырое число не показывается, «115 520» в markdown остаётся; 16-13 — forest (image/png display_data).
- `02-12/15/16` (по 2 изображения) и `c100` — `text`.
- Браузерные факты — в `site_out/vis09f/` (ignored): `stream-data-facts.json`, `browser-stream-facts.json`,
  `browser-katex-facts.json`, `hero-facts.json`, `browser-hero-l08-18-facts.json`.

## Расхождения и заметки

- Спека У.1 называет «118 `execute_result` `text/html`+`text/plain` (таблицы DataFrame) на 73 слайдах»; по
  собранным данным уникальных HTML-выводов на слайдах — **114** (118 — по всем `data.cells`, включая ячейки,
  не входящие в слайды). HTML-выводы фильтр не затрагивает; тест VIS-130 проверяет 184/77/5/0 и 73 слайда с
  HTML-таблицами, конкретное число 114 пишется в факты.
- Каскадная таблица спеки не называла `test_VIS09e.py::_vis13_guard_problems` и проверки VIS-126 (hero =
  `l08[18]`). Они обновлены без ослабления: `_vis13_guard_problems` теперь требует `VIS09C_VIS09F_FNS` при
  изменении `test_VIS09c.py`; VIS-126 ждёт `heroes == []` и ловит мутант `l08[18]` text→hero. `test_VIS09d.py`
  не изменялся.
- Добавлены недостающие в таблице имена allowlist, ровно изменённые/добавленные VIS-09f:
  `_svg_output_font`, `_deck_of_svg`, `_cell_image_count`, `_hero_slot_w`.
- **Браузер 16-14:** в холодном headless-сеансе первый рендер слайда до `fonts.ready` давал title 52 px
  (fallback-шрифт в `autoShrink`); в тесте `_open_slide` после загрузки шрифтов перерисовывает слайд
  (`resize`), после чего факт совпадает со спекой — 16-14 title 48 = 2N / body 24 = N, 02-19 — 60/32.
  Это свойство пре-существующего порядка «рендер → загрузка шрифтов», не VIS-09f; поведение `autoShrink`
  не менялось.
- **Детектор KaTeX-пола:** на 16-14 снятие пола `2N` не меняет исход (слайд сам останавливается на title 48 =
  2N, body 24); детектор VIS-132 снимает пол в копии бандла и проверяет самый длинный слайд с формулой
  (`_formula_text_slide` → `l11[5]`, пол связывает): видимый `.mtight` уходит ниже N×k.
- `site_out/` и `site_build/` в коммит не входят; `research/` не трогался.

## Прогоны

- Сборка: `site/build_site.py` rc 0 (`env: lessons 24, slides 513`), `design/build_tokens.py --check` rc 0.
- Chrome (нативно): `pytest tests/test_VIS09f.py tests/test_VIS09b.py tests/test_VIS09e.py -k browser -q
  -p no:cacheprovider -rfE` — **16 passed, 47 deselected in 545.58s** (факты — `site_out/vis09f/`).
- Docker (`course-tests:latest`, контур тестера): см. `reports/tester-VIS-09f.md` и финальный ответ кодера.


## Круг 2 (f2, 2026-12-20): разбивка 02-1/16-14, 4 метки, 15 metadata.id, слой PINNED_EDITS_VIS09F, перевыгонка 02/16

**База:** `autonomous-merged`, HEAD `35bab50` (коммит спеки f2), дерево чистое, кроме untracked `research/`.
**Реализовано по спеке f2** (`specs/VIS-09f.md`, «Круг 2»):

- **Т.1 Ноутбуки 02/16.** 02: ячейка 5 `uXne4pn7mQgA` → `uXne4pn7mQgA` (P0+P1; fragment; metadata id сохранён) + новые
  markdown-ячейки `uXne4pn7mQgA-2` (P2) и `uXne4pn7mQgA-3` (P3+P4) сразу после неё; 16: ячейка 62
  `b10d-estimate-res-md` → Q0 + новая `b10d-estimate-res-md-2` (Q1+Q2). Разбивка только по `\n\n`;
  `'\n\n'.join(частей) == исходный source` байт-в-байт (sha source частей: 02 1a `f5e12c6f…02bd7`,
  1b `9acd9165…68d514`, 1c `2f8b6d21…ed839cd1`; 16 14 `8b0f516f…9394a`, 15 `5003a919…b6bfe`); новые ячейки —
  markdown, `metadata = {id, slideshow: {slide_type: slide}}`, без `outputs`/`execution_count`. 02 116→118, 16 71→72;
  sha файлов: 02 `659582c0…24b73c8`, 16 `d3afcf65…8348306c`.
- **Т.2 `metadata.id` 15 ячеек 02** — аддитивно `c6, c15, c18, c33, c34, c39, c40, c75, c76, c77, c99, c100, c102, c107, c110`
  (индексы после вставки 8/17/20/35/36/41/42/77/78/79/101/102/104/109/112); 16 — без изменений id. Все 116 прежних
  data-id 02 и 71 — 16 сохранены, дублей нет.
- **Т.3 4 метки `fragment`:** 02 `ux2SehMCKRT6`, `ZM2mdk8vdkwn`, `0TbNDT6sd4LV`; 16 `ObB5JDRHXL_Z` (source не менялся).
  Новый слой `PINNED_EDITS_VIS09F` в `tests/test_AI_core_untouched.py`: 19 записей существующих (15 id + 3 fragment +
  1 sha `uXne4pn7mQgA`) + 2 новые; `INSERTED_CELL_IDS` +3 (`uXne4pn7mQgA-2`, `uXne4pn7mQgA-3`, `b10d-estimate-res-md-2`);
  `_metadata_errors`/`_pinned_cell_errors` — аддитивные `extra_id`/роль; `_pinned_vis09c_layer_errors` допускает
  `extra_id` и роли VIS09F; `PINNED_EDITS_VIS09C` — 39 записей (20 slide / 19 fragment) сохранены; VIS08A/ENV-43/46/
  ENV-58a/ENV-67 защиты не ослаблены; новые тесты `test_vis09f_pinned_layer_guards` и
  `test_neg_vis09f_pinned_detectors` (мутанты: id/source/метки/новые ячейки/лишняя разметка — красные),
  `test_vis09c_pinned_layer_guards` — карта 39+3+2=44.
- **Т.4 Перевыгонка 02/16.** `figures/runner.py` в Docker `course-tests:latest` для `l02`/`l16` (docker inspect из
  Python-подпроцесса в этой сессии недоступен — см. «Расхождения»), затем `cache_key` пересчитан по `_cache_key`.
  Изменены **только** `figures/l02/manifest.json` и `figures/l16/manifest.json` — ровно `notebook_sha256` и
  `cache_key`; `tool_sha256`/`requirements_sha256`/`docker_image_id` прежние; `t_first`/`t_frames` восстановлены
  из базового манифеста (runner пишет новые тайминги, спекой они не разрешены). Все SVG/interact/`numbers.md`/
  `figures/viz/preview.html`/`reports/viz-figures.json` байт-равны базе.
- **Т.5 ADR 0034 — ревизия 5**, D3.1: факты 503/22/17, чтение 513/30/19, помеченных 44/23, hero в корпусе 0,
  `l08[18]` → text, исторический факт VIS-09c сохранён; ADR 0047 не менялся.
- **Т.6 Тесты.** `tests/test_VIS09f.py`: новые VIS-128/131/144/145/146, обновлены VIS-130/132/133/134 (+ браузерные
  детекторы/факты), `ALLOWED_RX`/`FORBIDDEN_RX`/`REQUIRED_PATHS`/F2_FORBIDDEN_RX, заморозки относительно `PRE_F2=1ab6539`.
  Ре-бейзлайны: `test_VIS09c.py` (503/22/17, 44/23, VIS-80=44, VIS-82 детектор 02-14, `ROUND3_CLOSING=4c822f4`);
  `test_VIS09d.py` (PILOT_DECK 22/17, DECK 503, EXPECTED_TITLES f2 (8 записей), VIS-101 `SHRUNK_OK={10,12,13,17,21}`,
  VIS-103 — историческое сравнение START..закрывающий VIS-09d); `test_VIS09e.py` (POST_OVERFLOW ∅/∅, лиды/грид/текст
  f2: 231/860/262/100, 16-14 426, 16-15 702, 02-1/2/3 528/705/488; VIS-123/124/125/126 на новую нумерацию;
  `_VIS09C_ALLOWED_FNS` +имена f2, `_VIS09D_F2_ALLOWED`/`_VIS09D_F2_SHRUNK_OK`, `_vis13_guard_problems` требует и
  `VIS09C_VIS09F2_FNS`; `test_inv_127` — база guard'ов `PRE_F2`, живое 513/503, 02 через слой, 16 через
  `VIS09F_NB_SHA`); `test_VIS08a.py` (VIS-97 через `_vis09f_state_errors`, VIS-99 22 не-пилота + 02=44/16=23, детекторы);
  `test_ENV58.py`/`test_VIS13.py` (`#6`→`c6`, `VIS09C_VIS09F2_FNS`, VIS-80/99 критические проверки вместо байт-равенства);
  `test_VIS11.py` (VIS-84 рев. 5 и детекторы 503/500/44-23/hero 0); `test_VIS15.py` (группы 02 `[[85,86,87]]`,
  VIS-142 читает снимок `PRE_F2`); `test_VIS135.py`/`test_VIS136.py` (16-14 64/36, 02-21 60/32, warm cell-112/21,
  `l11[5]` — эталон переполнения холодного/тёплого индикатора; исторические стражи читают снимок `PRE_F2`);
  `tests/test_ENV01.py` — 0 строк. `tests/README.md` обновлён.

### Факты (замер)

- Колода: **503** (02 — 22, 16 — 17); чтение: **513** (02 — 30, 16 — 19); ячеек 02/16: **118/72**.
- Помеченных: 02 **44**, 16 **23**; пустых title-слайдов **8**: 02 `{4,8,9,15}`, 16 `{1,2,5,6}`.
- `text_chars`: 02-1/2/3 = **528/705/488**; 16-14 = **426**, 16-15 = **702**; 02-21 = **815**; метки 231/860/262/100.
- Раскладка корпуса: title **202** / columns **38** / text **263** / hero **0**.
- Браузер (Chrome 1280×900, все 39 слайдов): переполненных 02 — **∅**, 16 — **∅**; hero — пусто;
  `SHRUNK_OK` = 02 `{10,12,13,17,21}`, 16 `∅`; 16-14 — title/body **64/36** (katex 6, minSize 24);
  02-21 — **60/32** (katex 4); 16-13 forest виден; 02-11 без сырого `0.166797…` и с «115 520»;
  чтение `#cell-39` содержит `pre.output` с сырым числом и `pre.stream`; 02-1/2/3 — 64/36 без сжатия;
  02-12 (860 знаков) — 52/24 без переполнения (метка оставлена).
- ENV-16: 55 групп / 122 ячейки, группы 02 — `[[85,86,87]]`.
- Фигуры: SVG/кадры/`numbers.md`/preview/отчёт — 0 изменённых байт; `TOOL_SHA` `25a05e1e…`; `C100` sha прежние;
  `cache_key` l02 `1f51de1a…f9aaa9`, l16 `9ff1787b…ef1d`; `notebook_sha256` = sha файлов ноутбуков.

### Расхождения и заметки f2

- **Docker из Python-подпроцесса:** в этой сессии `python figures/build.py --lesson …` и `--verify` из кода падают
  на `docker inspect` (`permission denied … npipe:////./pipe/dockerDesktopLinuxEngine`), тогда как `docker run` из
  PowerShell работает. Поэтому прогон фигур выполнен эквивалентной командой `docker run --rm -v … course-tests:latest
  python figures/runner.py --lesson l02|l16 --nb-sha … --req-sha … --tool-sha … --docker-id … --out /work/figures/lXX`,
  `cache_key` добавлен по `build._cache_key`, а условие `--verify` проверено теми же функциями `build._manifest_ok`/
  `build._verify_lesson` (l02/l16: ok True, problems []). Тест `test_VIS146` делает то же без docker.
- **`run-outputs.json`** (ignored) перезаписан runner'ом; в git его нет, сравнить байты с базой невозможно; тест
  VIS-146 сравнивает с `PRE_F2` все tracked-файлы фигур кроме двух `manifest.json`.
- **Тайминги манифеста:** runner записал новые `t_first`/`t_frames`; по спеке меняются только `notebook_sha256`/
  `cache_key`, поэтому тайминги восстановлены из базового манифеста (иначе diff манифеста был бы шире спеки).
- **16-14 в браузере:** после разбивки (426 знаков) autoshrink не срабатывает: фактически title/body **64/36**
  (в f1 было 48/24), minSize 24; это зафиксировано в VIS-132/135/136 вместо прежних 2N/N. На fallback-шрифте
  16-14 больше не переполняется; эталон реального переполнения для холодного/тёплого индикатора — `l11[5]`
  (11227 знаков, только markdown).
- **`test_VIS09e` guard-база:** `test_inv_127_guards_not_weakened` сверяет guard-функции текущего дерева с
  состоянием `PRE_F2=1ab6539` (f1), а не с коммитом спеки VIS-09e: f2-изменения в `test_VIS09d/c/13/09f/09e`
  перечислены allowlist'ами и пиннятся фактическими значениями; исторические стражи VIS-135/136/15 читают
  снимок `PRE_F2` через `git show`.
- `tests/test_ENV01.py` не менялся (0 строк f2).


### Круг 2, круг 2 (исправление FIX-ревью, 2026-12-20)

Ревьюер: **FIX** (`reports/reviewer-VIS-09f.md`, «Круг 2 (f2)»). Исправлено ровно названное:

1. **Б-1 (VIS-145, блокирующее).** `_vis09f_state_errors` теперь при роли в записи VIS09F требует её наличия
   на дереве: если `metadata.slideshow != {"slide_type": role}` и `_metadata_errors` не дал ошибки про
   `slideshow`, добавляется ошибка «запись мертва: роль metadata.slideshow … снята или не найдена». Допуск базы
   в `_metadata_errors` (`bm == hm → []`) не менялся; критерий 1 и слой VIS-09c на снятие роли у трёх
   VIS09F-only записей остаются зелёными (копия выглядит как база), ловит именно слой VIS-09F. Добавлены
   мутанты снятия роли для `ux2SehMCKRT6`, `ZM2mdk8vdkwn`, `0TbNDT6sd4LV` в
   `tests/test_AI_core_untouched.py::test_vis09f_pinned_layer_guards` и в `tests/test_VIS09f.py::test_inv_vis145_layer_and_chaining`;
   существующие мутанты (`#15`, VIS09C-слой, новые ячейки) сохранены. Репро Б-1 (снятие `slideshow` в копии л02):
   - `ux2SehMCKRT6`: `_pinned_vis09f_layer_errors` = 1 (`02: запись ux2SehMCKRT6 (VIS-09f): запись мертва: роль metadata.slideshow 'fragment' снята или не найдена`), VIS09C = 0, `core_files_errors` = 0;
   - `ZM2mdk8vdkwn`: VIS09F = 1 (`… запись ZM2mdk8vdkwn (VIS-09f): запись мертва …`), VIS09C = 0, core = 0;
   - `0TbNDT6sd4LV`: VIS09F = 1 (`… запись 0TbNDT6sd4LV (VIS-09f): запись мертва …`), VIS09C = 0, core = 0.
2. **М-1.** `fn:test_inv_vis102_titles_from_existing_text` убран из `_VIS09D_F2_ALLOWED` (`tests/test_VIS09e.py`) и
   из `VIS09D_F2_ALLOWED` (`tests/test_VIS09f.py`): функция в f2 не менялась и байт-равна `1ab6539`.
3. **М-2.** `tests/README.md`, строка `tests/test_VIS09f.py`: остатки f1-чисел заменены на f2-факты — 513/503,
   22/17, 44/23, `test_ENV01` +19/-0 от `8ebcf37` (+13/-0 от `7edd436`, +5/-0 от `aa858c0`; 0 строк f2),
   `over(02)=∅`/`over(16)=∅`, 02-11/`#cell-39`, 16-14 64/36, 02-21 60/32, allowlist `VIS09C_VIS09F2_FNS`,
   критические проверки VIS-80/99 сохранены.

Остальное (VIS-128/131/144/146/134) не трогалось. Прогон после исправлений (Docker, `tests/test_AI_core_untouched.py
tests/test_VIS09f.py tests/test_VIS09e.py -q -m "not slow" -p no:cacheprovider -rfEs`) — в финальном ответе кодера.
