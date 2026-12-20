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
