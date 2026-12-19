# Ревью VIS-11

**Задача:** VIS-11 (ADR: D3.1 «Колода презентации» в ADR 0034 ревизия 4, D8 «Типографика слайда» в ADR 0047
ревизия 9; ре-бейзлайн пинов «ревизия 8» → «ревизия 9» VIS-22/25/73; новый страж `tests/test_VIS11.py`) ·
**Спека:** `specs/VIS-11.md` (Т.1–Т.6, критерии 1–6, инварианты VIS-84…VIS-87) · **Ветка:** `autonomous-merged` ·
**HEAD ревью:** `762dc54` (коммит тестера) · **База границ/ре-бейзлайна:** `c3d9f03` (коммит спеки) ·
**Коммиты задачи:** `c3d9f03` (спека, архитектор), `cc2fb0e` (реализация, кодер), `762dc54` (тесты, тестер) ·
**Роль:** ревьюер (`reviewer-vis11`) · **Дата:** 2026-12-19 · **Навыки:** `stats-review`, `course-pipeline`,
`visual-design`.

Прогоны: Docker `course-tests:latest` (Python 3.12) — целевой блок задания; нативно `.venv-tests` — `site/build_site.py`
и `design/build_tokens.py --check` (после Docker, не одновременно) + разбор `site_build/env/manifest.json`/`data/*.json`
(stdlib). Из файлов репозитория правил только этот отчёт. Утечек `python -m http.server 8010` нет (`Get-CimInstance
Win32_Process`: процессы с `http.server` — только порт 8765, `site_build`, не трогал). `research/` — посторонний
untracked, не трогал.

## Вердикт

**PASS.** Оба ADR фиксируют уже принятые и реализованные решения без изменения кода/токенов; ре-бейзлайн пинов
VIS-22/25/73 выполнен без ослабления; новый страж `tests/test_VIS11.py` (9 тестов) покрывает VIS-84…VIS-87 с
детекторами мутантов и без литерала `slides <число>` и без импорта `site/build_site.py`; границы коммитов соблюдены.
Целевой Docker-блок — **290 passed / 16 skipped / 25 deselected** (exit 0); `site/build_site.py` rc 0
(`env: lessons 24, slides 513`); `design/build_tokens.py --check` rc 0. Числа корпуса в ADR 0034 D3.1 независимо
сверены с собранным манифестом (24 занятия, `sum(deck_slides)` = 500, чтение 513, marked l02/l16 = 20/16, auto 22 = 464).

## Критерии приёмки (1–6)

| № | Статус | Чем подтверждено |
|---|---|---|
| 1. ADR 0034 D3.1 (VIS-84) | **выполнен** | D3.1 на строках 71–90, после `### D3` (62), до `### D4` (92); заголовки D4–D8 (92, 98, 104, 112, 120) не перенумерованы; шапка (стр. 3) — «черновик на утверждение заказчиком (ревизия 4 …)», статус «черновик» сохранён; «Контекст» п. 8 (стр. 41–42) — «Что меняется относительно ревизии 3 …». Состав D3.1: `split: auto\|marked`, `draft`, `deck_slides`, `_strip_slideshow`, `schema_version`, `layout_error`, 513/500, «02/16 marked», «22 auto», hero `l08[18]`, «Вести» → ADR 0047 D6 — всё на месте и согласовано с `env/build.py` (`_strip_slideshow` 496–508, `draft: mode == 'auto'` 798, `SLIDE_FIG_VB = 900` 523, `_deck_layout` 714–732, `_deck_marked_slides` 735–765, `deck_slides` 1604). |
| 2. ADR 0047 D8 + ревизия 9 (VIS-85) | **выполнен** | D8 на строках 177–201, после `### D7` (157), до `## Альтернативы` (203); заголовки D1–D7 (53, 79, 98, 111, 130, 147, 157) не перенумерованы; шапка (стр. 3) — «принято (утверждён заказчиком 2026-12-18, ревизия 9)»; строка 9 «Истории ревизий» (стр. 331) дословно по спеке Т.1; «Инварианты» VIS-22 (стр. 238) — «принято (ревизия 9), D1–D8»; `grep 'ревизия 8'` по ADR 0047 — только стр. 289 («подтверждено (ревизия 8)» — историческая запись «Решений заказчика» п. 3, не менялась). |
| 3. D8 ↔ токены/код (VIS-86) | **выполнен** | Все 13 листьев `slide.*` (`design/tokens.json` 174–196: canvas 1920×1080/pad 96/min_width 1280, font 64/44/36/24/min 24, hero 280/1.2, layout 2/70) названы в D8 с теми же значениями; 13 объявлений `--slide-*` в `app.css` (86–98, блок `@tokens:slide`) до `:root,` (342), значения равны токенам; `deck.js` — `k = Math.min(vw / width, vh / height)` (248), `transform = 'scale(' + k + ')'` (249), `transformOrigin = '0 0'` (250), центрирование (251–252); D8 — «код … не показывается», «печать/PDF — нет» (в `app.css` нет `@media print`/`@page`, `deck.js` рендерит только статические выводы code-ячеек). Hero-кегль ≥ N: `slot_w = 1920 − 2·96 = 1728`, `SLIDE_FIG_VB = 900` (523). |
| 4. Пины не ослаблены (VIS-87) | **выполнен** | `test_VIS01.py` (VIS-22) — 7 строк (1, 31, 692, 695–696, 699–700): только «ревизия 8»→«ревизия 9», `D1–D7`→`D1–D8`, `range(1, 8)`→`range(1, 9)`; assert статуса «принято» + `утвержд` + `ревизия 9` сохранён; `test_VIS09a.py` (VIS-25) — 4 строки (260, 271–272, 333) только номера ревизии; `test_VIS09b.py` (VIS-73) — needle 1458 → «ревизия 9» + расширение `_vis11_rebase_line` (см. «Замечания», не ослабляет). `tests/test_VIS11.py` — 9 тестов, без `slides <число>` (grep `slides\s+\d+` — 0), без импорта `site/build_site.py`. |
| 5. `test_ENV01E_diff_within_whitelist` зелёный | **выполнен** | `ALLOWED_RX` VIS-11: `^specs/VIS-11\.md$` (унаследован из `c3d9f03`), `^tests/test_VIS11\.py$`, `^reports/(coder\|tester\|reviewer)-VIS-11\.md$`, `^reports/cycles/VIS-11-.*\.json$` (стр. 1036–1040) — все пути задачи покрыты, дубля нет; PASSED в Docker-блоке. |
| 6. Сборка/токены не тронуты | **выполнен** | `site/build_site.py` rc 0 (`env: lessons 24, slides 513`); `design/build_tokens.py --check` rc 0 (`design/tokens.json: OK`); `site/build_site.py`, `design/**`, `env/**` — 0 путей в диффе. |

## Инварианты

### VIS-84 — ADR 0034: D3.1 и ревизия 4

Проверено чтением ADR 0034 целиком и сверкой с `env/build.py` и собранным манифестом. D3.1 (71–90) — подраздел D3
(после 62, до 92); `_decision_ids`-порядок `D1…D8` с `D3.1` между `D3` и `D4`; D4–D8 не перенумерованы. Шапка —
«черновик на утверждение заказчиком (ревизия 4 …)»; «Контекст» п. 8 (41–42) — «Что меняется относительно ревизии 3:
добавлен D3.1 „Колода презентации“ (решение заказчика 2026-12-18; реализовано в VIS-09b/09c)». Состав D3.1:
`deck = {'split': 'auto'|'marked', 'draft': bool, 'slides': [...]}` (аддитивно, `schema_version` 2), `marked`
(роли slide/subslide/fragment, `notes`/`skip` не входят, `draft: false`), `auto` (1:1 чтение, `draft: true`),
чтение не зависит от меток (`_strip_slideshow`, VIS-83), `deck_slides` в `env/manifest.json` `lessons[*]`,
`layout`/`layout_error` в `env/build.py`, факты корпуса, «Вести» отменены → ADR 0047 D6.

Независимая сверка чисел с собранной сборкой (`site_build/env/manifest.json` + `data/<slug>.json`, stdlib):

| Факт | Значение |
|---|---|
| занятий | 24 |
| `marked` | l02 (20 слайдов, draft false), l16 (16 слайдов, draft false) |
| `auto` | 22 занятия / 464 слайда |
| `sum(deck_slides)` | 500 |
| чтение | 513 (л02 30, л16 19) |
| `draft == (split == 'auto')` | все 24 — да |
| `deck_slides == len(deck.slides)` | все 24 — да |
| hero | один — `l08[18]` «Обычный гейткипинг» (1 фигура, `text_chars` 147) |

Числа 513/500/20/16/464/30/19 в D3.1 совпадают со сборкой (не набраны руками; приведены со ссылкой «VIS-09c, круг 3»
и согласуются с `docs/PROGRESS.md:1016`). Hero-кегль 24,68 ≥ 24 подтверждён тестером (`figure_min_fonts [12.854947]`,
12,854947 × 1728 / 900 = 24,68) и `docs/PROGRESS.md:975`. `test_vis84_adr0034_deck_section_and_revision4` +
`test_vis84_detectors_mutants_are_caught` — PASSED в Docker-блоке.

### VIS-85 — ADR 0047: D8 и ревизия 9

D8 (177–201) после D7 (157), до «Альтернатив» (203); D1–D7 не перенумерованы. Шапка (3) — «принято … утверждён …
ревизия 9». История ревизий (331): `| 9 | 2026-12-19 | D8 «Типографика слайда» (…) | VIS-11 (… VIS-09b/09c …) |`
дословно по спеке Т.1. «Инварианты» (238): `VIS-22: ADR — принято (ревизия 9), D1–D8, …`. `grep 'ревизия 8'` по
ADR 0047 — только строка 289 («Решения заказчика» п. 3 «подтверждено (ревизия 8)» — историческая запись о D3, не
текущая ревизия; в диффе `c3d9f03..cc2fb0e` не менялась). Термины VIS-22 (`Inter`, `JetBrains Mono`, `OFL`, …) на
месте. `test_vis85_adr0047_d8_section_and_revision9` + детекторы — PASSED в Docker-блоке.

### VIS-86 — D8 ↔ `design/tokens.json` и код

Сверка листьев `slide.*` (13) с текстом D8 — все названы с теми же значениями; N = `slide.font.min` = 24.
CSS: 13 объявлений `--slide-*` в блоке `/* @tokens:slide:begin */ … /* @tokens:slide:end */` (строки 86–98) до
`:root,` (342); значения = токенам (`px` у `canvas`/`font`, числа у `hero`/`layout`). `deck.js`: `k = Math.min(vw /
width, vh / height)` (248), `stage.style.transform = 'scale(' + k + ')'` (249), `transformOrigin = '0 0'` (250),
центрирование (251–252). Отрицания: «код на слайде не показывается» (`deck.js:5`, code-ячейки рендерят только
`staticOutputs`, 205–214), «печать/PDF — нет» (`@media print`/`@page` отсутствуют в `app.css`). Hero: `_deck_layout`
(714–732) — hero ⟺ 1 фигура & `text_chars ≤ 280` & `aspect > 1.2` & `min_font × slot_w / SLIDE_FIG_VB ≥ font_min`;
`SLIDE_FIG_VB = 900.0` (523). `test_vis86_d8_consistent_with_tokens_and_code` + 12 детекторов мутантов — PASSED.

Оценка усиления тестера (не вакуумно, не ослабляет): `_css_slide_decls(css)` вырезает `/* … */`, берёт только
объявления `--slide-*` в начале строки (`^[ \t]*(--slide-[a-z0-9-]+)\s*:\s*([^;]*);`), сверяет имя+значение с токенами
(`px` для `canvas`/`font`), дубли и позицию до `:root,`; детекторы (11) подмена `--slide-font-min: 24px`→`23px` и
(12) удаление объявления при сохранённом упоминании в комментарии — оба красные, исходник чист. Исходная проверка
искала `--slide-*` по всему CSS (включая комментарии) и не сверяла значения — найденная тестером дыра закрыта.

### VIS-87 — пины не ослаблены

Дифф `c3d9f03..cc2fb0e` пофайлово:
- `test_VIS01.py` (VIS-22): 7/7 строк — 1 (докстринг модуля), 31 (таблица VIS-22: «ревизия 9», `D1–D8`), 692
  (комментарий-заголовок), 695–696 (докстринг функции: «ревизия 9», `D1–D8`), 699 (assert `'ревизия 9'`), 700
  (`range(1, 9)`). Ни одна проверка не снята; VIS-1/2/3, VIS-23/24 и прочие 28 функций не тронуты.
- `test_VIS09a.py` (VIS-25): 4/4 строки — 260, 271–272, 333: только «ревизия 8»→«ревизия 9»; условия D6 («Вести»
  не возвращаются, `presenter.html`/`audience.html`, `ENV-20 п. 4`, `ENV-84`, `ENV-97`) и строка 6 истории не менялись.
- `test_VIS09b.py` (VIS-73): needle 1458 → `('ревизия 9', 'VIS-22 «ревизия 9» не найден')`; плюс расширение
  `_vis11_rebase_line` + допуск в `_vis01_rebase_problems` (см. «Замечания»).
- `tests/test_VIS11.py`: 9 тестов (`test_vis84_*`, `test_vis85_*`, `test_vis86_*`, `test_vis87_pins_*`,
  `test_vis87_vis01_diff_*`, 4 детектора мутантов); числа D8 читаются из `tokens.json` (не литерал теста); без
  литерала `slides <число>` (`grep 'slides\s+\d+'` — 0, строка 7 упоминает «литерала числа слайдов … нет», сканер
  `SLIDES_LITERAL_RX` это не ловит); без импорта `site/build_site.py` (импорты: ast/json/re/subprocess/pathlib/pytest).
  Дифф-проверка читает git-базу `c3d9f03` (объект в контуре есть — тест выполнялся, не skip).

Все 9 тестов `test_VIS11.py` PASSED в Docker-блоке (версия тестера на HEAD `762dc54`).

## Соответствие спеке и границы

`git show --stat cc2fb0e` — 9 путей: `docs/decisions/0034-lecture-environment.md`,
`docs/decisions/0047-visual-language.md`, `reports/coder-VIS-11.md`, `tests/README.md`, `tests/test_ENV01.py`,
`tests/test_VIS01.py`, `tests/test_VIS09a.py`, `tests/test_VIS09b.py`, `tests/test_VIS11.py` — все ⊆ «Разрешённых
путей» спеки. `git show --stat 762dc54` — 3 пути: `reports/tester-VIS-11.md`, `tests/README.md`, `tests/test_VIS11.py`
— все ⊆ разрешённых (тестер правил только свой отчёт + страж + README, ADR/`tests/test_VIS01.py`/`test_VIS09a.py`/
`test_VIS09b.py`/`test_ENV01.py` не трогал).

В диффе `c3d9f03..HEAD` нет `specs/VIS-09*.md` (кроме `specs/VIS-11.md` из коммита спеки), `design/**`, `env/**`,
`figures/**`, ноутбуков, `course_viz/**`, `site/build_site.py`, `tests/test_VIS02b.py`, `IMPROVEMENT-BACKLOG.md`,
`docs/PROGRESS.md` (0 путей в `cc2fb0e`/`762dc54`). `tests/test_ENV01.py` — только комментарий (2→1 строку) + 3 новые
строки `ALLOWED_RX` (test_VIS11, отчёты, циклы); `^specs/VIS-11\.md$` уже был в `c3d9f03`.

Рабочее дерево на HEAD `762dc54`: помимо untracked `research/` есть несохранённое изменение `IMPROVEMENT-BACKLOG.md`
(+10 строк — регистрация задачи VIS-12 форманом, вне границ VIS-11). В коммит ревьюера не входит.

## Замечания (не блокируют)

1. **Расширение VIS-73 сверх буквы Т.3 — принято, не ослабление.** Спека Т.3 называла только needle строки 1458,
   но страж `_vis01_rebase_problems` (сравнивает `tests/test_VIS01.py` с базой `4d855ab` и запрещает правки вне
   `VIS3_FN`) краснел бы на законном ре-бейзлайне VIS-22 (7 строк вне `VIS3_FN`). Кодер добавил `_vis11_rebase_line`
   и допуск в `_vis01_rebase_problems`: вне `VIS3_FN` допускается **только** `replace`-блок равной длины, где
   `new == old` после ровно трёх замен («ревизия 8»→«ревизия 9», `D1–D7`→`D1–D8`, `range(1, 8)`→`range(1, 9)`).
   Любая иная замена/вставка/удаление вне `VIS3_FN` и любая правка внутри `VIS3_FN` (кроме `_allowed_vis3_line`)
   — по-прежнему нарушение; VIS-3 (палитра/шрифты/`:root,`) не тронут. Тестер независимо прогнал мутанты (ослабление
   assert VIS-22, правка чужой строки, `assert True` в VIS-3, удаление assert-строки) — все красные. Замечание на
   будущее (озвучено и тестером): разрешение сформулировано по подстроке, а не по списку строк VIS-22; сейчас эти
   подстроки вне VIS-22 в `test_VIS01.py` не встречаются, поэтому дыры нет. Не блокирует.
2. **Т.5: 3 строки `ALLOWED_RX`, а не 4.** `^specs/VIS-11\.md$` уже был в HEAD (`c3d9f03`), кодер добавил 3 строки
   (test_VIS11, отчёты, циклы) и обновил комментарий. По существу требования Т.5 выполнены; дубля нет.
3. **Дифф-проверка VIS-01 читает git-базу `c3d9f03`** и при отсутствии объекта делает `skip`; в проверенном контуре
   объект доступен, тест выполнялся (не skip), структурные проверки VIS-87 от git не зависят. Не ослабление.
4. **T.6: нумерация строк `tests/README.md`.** Описание `test_VIS11.py` — строка 467 (после VIS-09c), запись в
   «Историю правок» — строка 469; историческая строка 465 (VIS-02b «ревизия 7 → 8») не тронута. Соответствует спеке.
5. **ENV-181 / `test_VIS09c.py` — предсуществующий красный тест вне границ VIS-11.** `tests/test_ENV68.py::
   test_env181_no_slides_literal_in_code_of_any_test_file` красный: сканер `SLIDES_LITERAL_RX = slides\s+\d+`
   (по токенам `tokenize`, не-комментарии — в т.ч. docstring) находит `slides 513` в докстрингах
   `tests/test_VIS09c.py` (строки 40, 1182). `tests/test_VIS09c.py` в диффе VIS-11 отсутствует (0 путей в
   `cc2fb0e`/`762dc54`), в разрешённые пути не входит; состояние предсуществующее (файл не менялся с `c3d9f03`).
   `tests/test_VIS11.py` — 0 находок сканера. Это дефект задачи VIS-09c (её тестер не прогонял `test_ENV68.py`);
   зарегистрирован отдельной задачей **VIS-12** (в `IMPROVEMENT-BACKLOG.md`, несохранённое изменение формана) —
   корректный способ: переформулировать две строки докстрингов без `slides <число>`, прогнать `test_ENV68.py`.
   PASS по VIS-11 от этого не зависит (инвариант ENV-181 для нового файла выполнен, `test_ENV68.py` в обязательные
   прогоны VIS-11 не входит).

## Прогоны (логи и факты)

- **Docker целевой блок** (`course-tests:latest`, команда задания, HEAD `762dc54`):
  `tests/test_VIS11.py tests/test_VIS01.py tests/test_VIS09a.py tests/test_VIS09b.py tests/test_VIS09c.py
  tests/test_ENV01.py tests/test_VIS02b.py tests/test_VIS06.py tests/test_VIS07.py tests/test_VIZ_figures.py
  tests/test_AI_core_untouched.py -q -m "not slow" -p no:cacheprovider -rfEs` —
  **290 passed, 16 skipped, 25 deselected in 1514.99s (0:25:14)**, exit 0. Skip — только «нет headless-браузера»
  (6) и `build.py --verify` (нужен docker-образ внутри контейнера; 10).
- **Нативно после Docker:** `site/build_site.py` — rc 0, `lessons: 24`, `env: lessons 24, slides 513`;
  `design/build_tokens.py --check` — rc 0, `design/tokens.json: OK`.
- **Разведка (нативно, stdlib, не pytest):** `site_build/env/manifest.json` — 24 занятия, `sum(deck_slides)` = 500,
  чтение 513; `data/l02.json`/`data/l16.json` — marked 20/16 (draft false); `data/l08.json` — единственный hero
  `l08[18]` (1 фигура, `text_chars` 147).
- **ENV-181:** `grep 'slides\s+\d+'` по `tests/test_VIS11.py` — 0; импорт `site/build_site.py` отсутствует.
- Порты: утечек `python -m http.server 8010` нет (процессы `http.server` — только порт 8765, `site_build`, не трогал).

## Что не проверено

- Полный быстрый набор `tests/ -m "not slow"` не перепрогонялся (вне задания; за форманом в фоне). Опираюсь на
  целевой блок + целевые блоки тестера (a) 290/16/25 и (b) 106/6.
- `tests/test_ENV68.py` (сканер ENV-181) в целевой блок не входил; красный `test_env181_*` — предсуществующий, вне
  границ VIS-11 (см. замечание 5; исправление — VIS-12).
