# Тест-отчёт VIS-11

**Задача:** VIS-11 (ADR: D3.1 «Колода презентации» в ADR 0034, D8 «Типографика слайда» в ADR 0047 — ревизия 9;
ре-бейзлайн пинов «ревизия 8» → «ревизия 9»; инварианты VIS-84…VIS-87) · **Спека:** `specs/VIS-11.md` ·
**Роль:** тестер (`tester-vis11`) · **Ветка:** `autonomous-merged` · **HEAD кодера:** `cc2fb0e` ·
**База границ и ре-бейзлайна:** `c3d9f03` (коммит спеки VIS-11) · **Дата:** 2026-12-19.
**Окружение:** Docker `course-tests:latest` — все pytest-прогоны; нативно `.venv-tests\Scripts\python.exe`
(Python 3.13) — только вспомогательные проверки без pytest (разбор манифеста/данных/токенов/CSS, вызов
проверяющих функций `test_VIS11.py` и `test_VIS09b.py`, git) и сборка `site/build_site.py` после Docker.
Ничего не устанавливалось, `--basetemp` не задавался, корпус и фигуры не перевыгонялись, untracked `research/`
не трогался.

## Сводка

- **Инварианты VIS-84, VIS-85, VIS-86, VIS-87 — все PASS. Итог: ALL_PASS.**
- `tests/test_VIS11.py`: **9 функций-тестов** (VIS-84…VIS-87 + 4 детектора мутантов). Тестер **усилил**
  VIS-86: `--slide-*` проверяются как реальные объявления CSS (комментарии не считаются) и по значениям
  `design/tokens.json`; добавлены детекторы (11) подмены значения и (12) удаления объявления при упоминании
  имени в комментарии. Число тестов не менялось (9), ожидания не ослаблены.
- Прогон (a), Docker, дерево кодера `cc2fb0e` (лог `%TEMP%\vis11-t-a.log`):
  **290 passed, 16 skipped, 25 deselected in 1513.33s (0:25:13)** (`rc=0`).
- Прогон (b), Docker, после коммита тестера, чистое дерево (лог `%TEMP%\vis11-t-b.log`):
  **106 passed, 6 skipped in 126.96s (0:02:06)** (`rc=0`).
- Прогон (c), нативно после Docker: `site/build_site.py` — `rc=0`, `env: lessons 24, slides 513`;
  `design/build_tokens.py --check` — `rc=0`, `design/tokens.json: OK`.
- Независимо подтверждено (нативно): манифест/данные — 24 занятия, `sum(deck_slides)` = **500**,
  `marked` — l02 (20 слайдов) и l16 (16), `auto` — 22 (464 слайда), чтение — **513** (l02 30, l16 19),
  `draft == (split == 'auto')` у всех 24, `deck_slides == len(deck.slides)` у всех 24, hero один — `l08[18]`
  (text_chars 147, `figure_min_fonts [12.854947]`, 12,854947 × 1728 / 900 = 24,68 ≥ 24); 13 токенов `slide.*`
  равны 13 объявлениям `--slide-*` CSS (включая px у canvas/font), все до первого `:root,` (строка 342).
- Границы: коммит кодера `cc2fb0e` — 9 путей, все ⊆ разрешённых спекой. Коммит тестера добавляет только
  `tests/test_VIS11.py`, `tests/README.md`, `reports/tester-VIS-11.md`.
- Замечание вне границ VIS-11: `tests/test_ENV68.py::test_env181_no_slides_literal_in_code_of_any_test_file`
  красный на текущем дереве из-за докстрингов `tests/test_VIS09c.py` (строки 40 и 1182, `slides 513`);
  это **предсуществующее** состояние (есть на `c3d9f03`), `test_VIS09c.py` в VIS-11 не входит и не менялся;
  в `tests/test_VIS11.py` литерала нет (см. «Расхождения»).

## По инвариантам

### VIS-84 — ADR 0034: D3.1 и ревизия 4

**Тест:** `vis84_problems(adr34, build_src)` + `test_vis84_adr0034_deck_section_and_revision4` +
детекторы `test_vis84_detectors_mutants_are_caught`. Проверяет: шапку «черновик … утверждение … ревизия 4»;
разделы `D1…D8` по одному разу; `D3.1` сразу после `D3` и перед `D4`; в «Контексте» пометку «Что меняется
относительно ревизии 3» с `D3.1 … Колода презентации`; состав D3.1 (`split: auto|marked`, `draft`,
`deck_slides`, `_strip_slideshow`, `schema_version`, `layout_error`, `513`, `500`, «02/16 marked», «22 auto»,
«Вести» + `ADR 0047 D6`, `l08[18]`); согласие с `env/build.py` (`_strip_slideshow`, `deck_slides`,
`'draft': mode == 'auto'`, `SLIDE_FIG_VB = 900`, `_deck_layout`/`_deck_marked_slides`, `data_split` →
`return 'marked'`).

**Код и факты (read/grep):**
- `docs/decisions/0034-lecture-environment.md`: шапка (строка 3) — «черновик на утверждение заказчиком
  (ревизия 4 …)»; «Контекст» п. 8 (строки 41–42) — «Что меняется относительно ревизии 3: добавлен D3.1
  „Колода презентации“ (решение заказчика 2026-12-18; реализовано в VIS-09b/09c)»; `### D3.1. Колода
  презентации` — строки 71–90, после `### D3` (62) и до `### D4` (92); `### D4`…`### D8` не перенумерованы
  (заголовки 92, 98, 104, 112, 120). Состав D3.1 включает `deck = {'split': 'auto'|'marked', 'draft': bool,
  'slides': [...]}` (аддитивно, `schema_version` 2), `marked` (роли `slide`/`subslide`/`fragment`, `notes`/`skip`
  не входят, `draft: false`), `auto` (1:1 проекция чтения, `draft: true`), чтение не зависит от меток
  (`_strip_slideshow`, VIS-83), `deck_slides` в `env/manifest.json` `lessons[*]`, `layout`/`layout_error`
  в `env/build.py` (`_deck_layout`/`_deck_marked_slides`), факты корпуса, «Вести» отменены → `ADR 0047 D6`
  (presenter/audience скрыты, `ENV-20 п. 4`, `ENV-84`, `ENV-97`).
- `env/build.py`: `_strip_slideshow` (496–508), чтение — `_analyze(_strip_slideshow(nb))` (815);
  `_build_deck` (768–798) возвращает `{'split': mode, 'draft': mode == 'auto', 'slides': out}` (798);
  `_deck_layout` (714–732); `_deck_marked_slides` (735–765); `SLIDE_FIG_VB = 900.0` (523);
  `'deck_slides': len(data['deck']['slides'])` (1604); `data_split` (1615–1621) → `marked`, если есть
  `slide_type: slide`, иначе `auto`.
- Сверка с текущей сборкой `site_build/env/manifest.json` + `site_build/env/data/<slug>.json`:

| Факт | Проверено | Значение |
|---|---|---|
| Занятий | `len(lessons)` | 24 |
| `marked` | l02 / l16 | 20 / 16 слайдов (чтение 30 / 19) |
| `auto` | занятий / слайдов | 22 / 464 |
| `sum(deck_slides)` | сумма по 24 | 500 |
| Чтение | `sum(lessons[*].slides)` | 513 |
| `draft` | все 24 | `draft == (split == 'auto')` — да |
| `deck_slides` | все 24 | `== len(deck.slides)` — да |
| Hero | все колоды | один: `l08[18]` (figure_min_fonts `[12.854947]`, 24,68 ≥ 24) |

**Лог:** `test_vis84_adr0034_deck_section_and_revision4` и `test_vis84_detectors_mutants_are_caught` —
PASSED в (a) и (b); нативный вызов обеих функций — `OK`. Детекторы: снят `D3.1`, `D3.1` после `D4`,
убрано «marked», шапка «ревизия 3», нет пометки «что меняется», нет 500, нет `ADR 0047 D6`, перенумерован
`D4`, нет `_strip_slideshow` / `draft: mode == 'auto'` в `build.py` — каждый даёт проблемы.

**Вердикт: PASS.**

### VIS-85 — ADR 0047: D8 и ревизия 9

**Тест:** `vis85_problems(adr47)` + `test_vis85_adr0047_d8_section_and_revision9` + детекторы.

**Код и факты:**
- `docs/decisions/0047-visual-language.md`: шапка (строка 3) — «принято (утверждён заказчиком 2026-12-18,
  ревизия 9)»; `### D8. Типографика слайда` — строки 177–201, после `### D7` (157) и до `## Альтернативы`
  (203); D1–D7 не перенумерованы (заголовки 53, 79, 98, 111, 130, 147, 157). D8: токены `slide.*` с N =
  `slide.font.min`; CSS (13 `--slide-*` до `:root,`); масштаб `k = min(vw/w, vh/h)`,
  `transform: scale(k)`, `transform-origin: 0 0`; hero-правило (`1 фигура` & `text_chars ≤ 280` &
  `aspect > 1.2` & `кегль × slot_w/900 ≥ N`, `slot_w = 1728`, `SLIDE_FIG_VB = 900`); отрицания (код не
  показывается, `notes` нет, печать/PDF — нет); ссылки VIS-27…30, VIS-35…37, VIS-70…73, VIS-82.
- «История ревизий»: строка 331 — `| 9 | 2026-12-19 | D8 «Типографика слайда» (…) | VIS-11 (… VIS-09b/09c …) |`.
- «Инварианты»: строка 238 — `VIS-22: ADR — принято (ревизия 9), D1–D8, …`.
- `grep 'ревизия 8'` по `docs/decisions/0047-visual-language.md` даёт **только строку 289**:
  «3. **D3 — квадрат 1,0 и порог 1,65: подтверждено (ревизия 8).** …» — историческая запись раздела
  «Решения заказчика» (на базе строка 263), в диффе `c3d9f03..cc2fb0e` не менялась; это запись о том, когда
  подтверждали D3, а не текущая ревизия ADR. Правильно оставлена.
- Термины VIS-22 (`Inter`, `JetBrains Mono`, `OFL` и остальные из списка `test_VIS01.py`) на месте.

**Лог:** тест и детекторы PASSED в (a) и (b); нативный вызов — `OK`. Мутанты: снят `### D8`, шапка
«ревизия 8», удалена строка 9 истории, потерян `Inter`, строка VIS-22 на «ревизия 8 / D1–D7» — красные.

**Вердикт: PASS.**

### VIS-86 — D8 ↔ `design/tokens.json` и код

**Тест:** `vis86_problems(adr47, tokens, css, deck_js, build_src)` +
`test_vis86_d8_consistent_with_tokens_and_code` + `test_vis86_detectors_mutants_are_caught`.
Числа D8 не литералы теста: `_slide_pairs(tokens)` читает все 13 листьев `slide.*` и требует в D8
`<путь> <значение>`; N связывается с `slide.font.min`; `--slide-*` сверяются с токенами по именам, значениям
и позиции до `:root,`; `deck.js` — `Math.min(vw/w, vh/h)`, `transform: scale(k)`, `transformOrigin`,
`--slide-canvas-w/h`; hero-кегль ≥ N считается из токенов (`slot_w = canvas.w − 2·pad = 1728`) и
`SLIDE_FIG_VB` из `build.py`; отрицания «код … не показывается» и «печать/PDF — нет».

**Сверка с токенами и кодом (независимо, нативно):**

| Токен `slide.*` | Значение | D8 | `app.css` (строка) |
|---|---|---|---|
| `canvas.w` | 1920 | `canvas.w` 1920 | `--slide-canvas-w: 1920px` (86) |
| `canvas.h` | 1080 | `canvas.h` 1080 | `--slide-canvas-h: 1080px` (87) |
| `canvas.pad` | 96 | `canvas.pad` 96 | `--slide-canvas-pad: 96px` (88) |
| `canvas.min_width` | 1280 | `canvas.min_width` 1280 | `--slide-canvas-min-width: 1280px` (89) |
| `font.title` | 64 | `font.title` 64 | `--slide-font-title: 64px` (90) |
| `font.lead` | 44 | `font.lead` 44 | `--slide-font-lead: 44px` (91) |
| `font.body` | 36 | `font.body` 36 | `--slide-font-body: 36px` (92) |
| `font.caption` | 24 | `font.caption` 24 | `--slide-font-caption: 24px` (93) |
| `font.min` | 24 (= N) | `font.min` 24 (= N) | `--slide-font-min: 24px` (94) |
| `hero.max_text_chars` | 280 | `hero.max_text_chars` 280 | `--slide-hero-max-text-chars: 280` (95) |
| `hero.min_aspect` | 1.2 | `hero.min_aspect` 1.2 | `--slide-hero-min-aspect: 1.2` (96) |
| `layout.columns_max` | 2 | `layout.columns_max` 2 | `--slide-layout-columns-max: 2` (97) |
| `layout.measure_chars` | 70 | `layout.measure_chars` 70 | `--slide-layout-measure-chars: 70` (98) |

- `env/css/app.css`: 13 реальных объявлений `--slide-*` (строки 86–98) до первого `:root,` (строка 342);
  `:root,` палитры не сдвинут; значения совпадают с токенами (px у `canvas`/`font`, числа у `hero`/`layout`).
- `env/js/deck.js`: `const k = Math.min(vw / width, vh / height);` (248),
  `stage.style.transform = 'scale(' + k + ')';` (249), `transformOrigin = '0 0'` (250), размеры из
  `--slide-canvas-*` (241–243).
- `env/build.py`: `_deck_layout` — hero только при одной фигуре, `text_chars ≤ hero_max_text_chars`,
  `aspect > hero_min_aspect` и `min_font * slot_w / SLIDE_FIG_VB >= font_min` (714–732);
  `SLIDE_FIG_VB = 900.0` (523). D8 называет `slot_w = 1728`, `SLIDE_FIG_VB = 900`, `≥ 24`.
- Отрицания D8: «код на слайде не показывается», «печать/PDF — нет» (`@media print`/`@page` отсутствуют —
  VIS-37); `deck.js` — header «Код на слайде не выводится…».
- **VIS-22 `numbers_with_units`:** `test_inv_4_vis22_numbers_with_units_have_source` PASSED в (a) (D8 и D3.1
  не содержат абзацев с числом+единицей без ссылки-источника; `px` в D8 стоит без чисел рядом).

**Найденная тестером дыра в исходной проверке VIS-86 и исправление.** Исходный `vis86_problems` искал
`--slide-*` регуляркой `(--slide-[a-z0-9-]+)\s*:` по всему CSS, включая комментарии, и не сверял значения.
На текущем `app.css` строка 106 (комментарий) содержит `N = --slide-font-min:`, поэтому:
- удаление объявления `--slide-font-min: 24px;` (строка 94) исходная проверка **не замечала** (`[]`);
- подмена значения `--slide-font-min: 24px;` → `23px` исходная проверка **не замечала** (`[]`).
(Поведение VIS-27 в `tests/test_VIS09b.py` эти мутанты ловит, но страж VIS-11 — нет.)
Исправлено в `tests/test_VIS11.py`:
- добавлена `_css_slide_decls(css)`: вырезает `/* … */`, берёт только объявления в начале строки
  (`^[ \t]*(--slide-[a-z0-9-]+)\s*:\s*([^;]*);`), позиция и `:root,` считаются по очищенному тексту;
- `vis86_problems` строит ожидаемые имя+значение из токенов (`px` для `canvas`/`font`, иначе число), требует
  отсутствие пропусков/лишних/дублей, равенство значений и расположение всех объявлений до `:root,`;
- добавлены детекторы (11) подмена значения `--slide-font-min` на `n+1` и (12) удаление объявления при
  сохранённом упоминании в комментарии; оба краснеют, исходные файлы чисты.
Код ключевой части:
```python
_CSS_PX_SECTIONS = ('canvas', 'font')

def _css_slide_decls(css):
    clean = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    decls = [(m.start(), m.group(1), m.group(2).strip())
             for m in re.finditer(r'(?m)^[ \t]*(--slide-[a-z0-9-]+)\s*:\s*([^;]*);', clean)]
    return clean, decls
```
Проверка на мутантах после правки: значение `23px` → проблема
`в app.css --slide-font-min: '23px', ожидается '24px' (design/tokens.json)`;
удаление объявления → проблема `в app.css нет --slide-* из токенов: ['--slide-font-min']`.

**Лог:** `test_vis86_d8_consistent_with_tokens_and_code` и
`test_vis86_detectors_mutants_are_caught` — PASSED в (a) и (b); нативный вызов обеих — `OK`.
Детекторы (1)–(12) красные на мутантах: N/canvas в D8 ≠ токену, убран `--slide-*` из CSS, `deck.js` без
`min`/`scale`, нет отрицаний, нет `k = min`, hero-кегль < N, неверное число переменных, значение CSS ≠
токену, удаление объявления при комментарии.

**Вердикт: PASS.**

### VIS-87 — пины VIS-22/25/73 не ослаблены

**Тест:** `vis87_problems(vis01, vis09a, vis09b)` + `test_vis87_pins_rebased_not_weakened` +
`test_vis87_vis01_diff_limited_to_vis22_rebaseline` + `test_vis87_detectors_weakening_is_caught`.
Дифф-проверка читает базу `c3d9f03:tests/test_VIS01.py`; при отсутствии git-объекта — `pytest.skip`
(в контуре git и объект доступны: тест выполнялся, не пропущен).

**Код и факты:**
- `tests/test_VIS01.py` (VIS-22), дифф `c3d9f03..cc2fb0e` — **7 строк**: 1 (докстринг модуля), 31 (таблица
  VIS-22: ревизия и `D1–D7` → `D1–D8`), 692 (комментарий-заголовок), 695–696 (докстринг функции: ревизия,
  `D1–D7` → `D1–D8`), 699 (assert: `'ревизия 9'`), 700 (`range(1, 8)` → `range(1, 9)`). Ассерт
  `assert 'принято' in head.lower() and re.search(r'утвержд', head.lower()) and 'ревизия 9' in head.lower()`
  сохранён; список терминов VIS-22 и цикл `range(1, 9)` сохранены; VIS-1/2/3 и прочие функции не тронуты
  (28 тестовых функций на месте; в диффе только строки VIS-22).
- `tests/test_VIS09a.py` (VIS-25): **4 строки** — 260, 271, 272, 333: только «ревизия 8» → «ревизия 9»;
  условия D6 («Вести» не возвращаются, `presenter.html`, `audience.html`, `ENV-20 п. 4`, `ENV-84`, `ENV-97`)
  и строка 6 истории ревизий не менялись.
- `tests/test_VIS09b.py` (VIS-73): needle строка 1458 — `('ревизия 9', 'VIS-22 «ревизия 9» не найден')`;
  проверки VIS-3 (палитра light/dark/system, шрифты, `version`, `:root,`), `VIS01_KEEP_FNS` и
  `_vis73_static_problems` не ослаблены.
- `tests/test_VIS11.py`: нет литерала `slides <число>` (токенизатор/`grep` — 0); `site/build_site.py` не
  импортируется (слово встречается только в докстринге «Импорт site/build_site.py не используется», импорта
  нет); дифф-тест не вакуумен (git-база `c3d9f03` доступна, `test_vis87_vis01_diff_limited_to_vis22_rebaseline`
  — PASSED в (a) и (b), в списке skipped его нет).
- 9 тестов `test_VIS11.py` PASSED в (a) (версия кодера) и (b) (версия тестера с усилением VIS-86).

**Строгая оценка расширения VIS-73 (`_vis11_rebase_line` / допуск в `_vis01_rebase_problems`).**
Код (строки 1488–1531): `_vis11_rebase_line(old, new)` применяет к `old` ровно три замены
`('ревизия 8','ревизия 9')`, `('D1–D7','D1–D8')`, `('range(1, 8)','range(1, 9)')` и требует точного
равенства результата `new`. В `_vis01_rebase_problems` допуск действует только для `replace`-блока равной
длины (`paired`) вне `VIS3_FN`; любая иная замена/добавление/удаление вне `VIS3_FN` — проблема; внутри
`VIS3_FN` по-прежнему действует только `_allowed_vis3_line` (круг 2 VIS-3).
Проверено нативно импортом `tests/test_VIS09b.py` и вызовом `_vis01_rebase_problems`:
- чистый текущий `test_VIS01.py` против базы `4d855ab` — `[]`;
- ослабление assert VIS-22 (снят `re.search(r'утвержд')`) — 2 проблемы («изменил строку вне …»,
  «добавил строку вне …»);
- правка другой строки (в строку `def test_inv_1_vis1_…` дописано `# ревизия 9`) — 2 проблемы;
- ослабление palette-assert внутри VIS-3 (`assert True`) — 2 проблемы;
- удаление assert-строки VIS-22 — проблемы;
- чистая ребаза базы (`ревизия 8`→`9`, `D1–D7`→`D1–D8`, `range(1, 8)`→`range(1, 9)`) — `[]` (ожидаемо);
- откат только `range(1, 9)`→`range(1, 8)` равен базе и VIS-73-стражем не виден, но VIS-87 в
  `tests/test_VIS11.py` его ловит (в `vis87_problems` есть проверка `range(1, 9)` в VIS-01 и в теле VIS-22).
В базе `4d855ab` подстроки «ревизия 8» / `D1–D7` / `range(1, 8)` встречаются ровно в 7 строках (1, 31, 691,
694, 695, 698, 699) — все они относятся к VIS-22 (докстринг модуля/таблица VIS-22/комментарий/докстринг
VIS-22/assert/цикл); в другие места «ревизия 8» в `test_VIS01.py` не входит, поэтому замена «в другом
месте» на текущем корпусе не срабатывает (добавление текста с «ревизия 9» в чужую строку — красное, см.
мутант выше). **Вывод: расширение не ослабляет страж VIS-73**; оно вынужденно (без него VIS-22-ре-бейзлайн
краснит `_vis01_rebase_problems`), допускает ровно то, что требуется Т.3, и оставляет любую иную правку
красной; правка `tests/test_VIS09b.py` сверх этого не требуется. Замечание на будущее: разрешение
сформулировано по подстроке, а не по списку строк VIS-22; при появлении этих подстрок в другом месте
разрешение сработает и там — сейчас таких мест нет.

**Лог:** `test_vis73_tokens_keys_and_vis3_rebase`, `test_vis73_vis3_test_is_red_on_extra_top_key_and_missing_slide`
и браузерные VIS-73 — зелёные в (a) (browser — skip без headless, причина в логе); в (b)
`tests/test_VIS09b.py` — все структурные зелёные, 6 skip (headless). VIS-22 (`test_VIS01.py`) и VIS-25
(`test_VIS09a.py`) — PASSED в (a) и (b).

**Вердикт: PASS.**

## «Не ослаблено» — что именно изменено

- `test_VIS01.py`: только VIS-22, 7 строк точных замен; ни одна проверка не снята; VIS-1/2/3, VIS-23/24 и
  остальные 28 функций не тронуты (дифф `-- tests/test_VIS01.py` от `c3d9f03` — 7/7 строк).
- `test_VIS09a.py`: только VIS-25, 4 строки номера ревизии; условия D6 и история не тронуты.
- `test_VIS09b.py`: VIS-73 needle ревизии + допуск `_vis11_rebase_line` (разбор выше); VIS-3-проверки и
  прежние детекторы сохранены.
- `tests/test_VIS02b.py`, `tests/test_VIS10.py` и прочие тесты — не в диффе.
- Тестер: VIS-86 **усилен** (не ослаблен); VIS-84/85/87 и детекторы не ослаблялись.

## Границы

- `git show --stat cc2fb0e`: 9 путей — `docs/decisions/0034-lecture-environment.md`,
  `docs/decisions/0047-visual-language.md`, `reports/coder-VIS-11.md`, `tests/README.md`,
  `tests/test_ENV01.py`, `tests/test_VIS01.py`, `tests/test_VIS09a.py`, `tests/test_VIS09b.py`,
  `tests/test_VIS11.py` — все ⊆ разрешённых `specs/VIS-11.md` («Границы»). В диффе нет `specs/**`,
  `design/**`, `env/**`, `figures/**`, ноутбуков, `course_viz/**`, `site/build_site.py`,
  `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`, `tests/test_VIS02b.py` (0 путей).
- `tests/test_ENV01.py`: только 3 новые строки `ALLOWED_RX` (`tests/test_VIS11.py`, отчёты, циклы VIS-11) +
  обновлённый комментарий; `^specs/VIS-11\.md$` уже был в `c3d9f03` (дубля нет). `test_ENV01E_diff_within_whitelist`
  — PASSED в (a) и (b).
- Тестер: изменены `tests/test_VIS11.py`, `tests/README.md`, добавлен `reports/tester-VIS-11.md`; ADR,
  `specs/**`, `design/**`, `env/**`, `tests/test_VIS01.py`, `tests/test_VIS09a.py`, `tests/test_VIS09b.py`,
  `tests/test_ENV01.py`, бэклог, `docs/PROGRESS.md` — не правились. Untracked `research/` — чужой, не тронут.

## Прогоны

Утечки `python -m http.server 8010` перед прогонами проверены (`Get-CimInstance Win32_Process`, фильтр по
`CommandLine`, исключая свой PID и оболочки): процессов с портом 8010 нет; процессы на 8765 не трогались
(в выводе — только `http.server 8765`). После прогонов — снова 8010 нет.

### (a) Целевой блок, Docker, дерево кодера `cc2fb0e`

Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS11.py tests/test_VIS01.py tests/test_VIS09a.py tests/test_VIS09b.py tests/test_VIS09c.py tests/test_ENV01.py tests/test_VIS02b.py tests/test_VIS06.py tests/test_VIS07.py tests/test_VIZ_figures.py tests/test_AI_core_untouched.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis11-t-a.log`; дословные последние строки:
```
SKIPPED [6] tests/test_VIS09b.py:1617: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS02b.py:657: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [3] tests/test_VIS06.py:181: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [3] tests/test_VIS07.py:444: build.py --verify сверяет id docker-образа (нужен docker)
SKIPPED [3] tests/test_VIS07.py:655: build.py --verify сверяет id docker-образа (нужен docker)
290 passed, 16 skipped, 25 deselected in 1513.33s (0:25:13)
```
(`rc=0`; запуск начат на дереве кодера `cc2fb0e` до правки тестера; `tests/test_VIS11.py` — 9 PASSED.)

### (b) После коммита тестера, Docker, чистое дерево

Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS11.py tests/test_VIS01.py tests/test_VIS09a.py tests/test_VIS09b.py tests/test_ENV01.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis11-t-b.log`; дословные последние строки:
```
SKIPPED [6] tests/test_VIS09b.py:1617: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
106 passed, 6 skipped in 126.96s (0:02:06)
```
(`rc=0`; дерево чистое — один коммит тестера (после amend с отчётом — тот же набор файлов), untracked `research/`
чужой; `tests/test_VIS11.py` — 9 PASSED, `test_ENV01E_diff_within_whitelist` — PASSED.)

### (c) Нативно после Docker

```
$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe site\build_site.py
```
Последние строки (`rc=0`):
```
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 513
```
```
$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe design\build_tokens.py --check
```
Вывод (`rc=0`):
```
design/tokens.json: OK
```
Сборка и проверка токенов регресс не затронули: `site/build_site.py` и `design/tokens.json` не в диффе.

## Расхождения с кодером / спекой

1. **VIS-73: расширение `_vis01_rebase_problems` (расхождение 1 кодера) — принято, не ослабление.**
   Спека Т.3 называла только строку 1458 needle, но без допуска `_vis11_rebase_line` страж VIS-73 краснел
   на законном ре-бейзлайне VIS-22. Разбор и мутанты — в VIS-87 выше: допускаются ровно 3 точные замены вне
   `VIS3_FN`, всё иное (включая любую правку VIS-3 и VIS-1/2/23/24) — красное. `tests/test_VIS09b.py` тестер
   не менял.
2. **Т.5: `^specs/VIS-11\.md$` уже был в `ALLOWED_RX`** (коммит спеки `c3d9f03`); кодер добавил 3 строки
   (тест, отчёты, циклы) и обновил комментарий. Покрытие полное, дубля нет.
3. **Дифф-проверка VIS-01 читает базу `c3d9f03`** и при отсутствии git-объекта делает skip; в Docker git и
   объект доступны — тест выполнялся (не skip), при нативном вызове тоже `OK`; структурные проверки VIS-87
   от git не зависят.
4. **T.6: нумерация строк** — описание `test_VIS11.py` (строка 467), история правок VIS-11 (строка 469);
   историческая строка 465 про VIS-02b не тронута. Тестер дописал в строки 467/469 упоминание усиления VIS-86.
5. **Тестер усилил VIS-86** (см. выше): `--slide-*` — реальные объявления без комментариев, значения
   сверяются с токенами; добавлены 2 детектора. Это не ослабление: на текущих файлах чисто, на новых
   мутантах красно.
6. **Вне границ VIS-11 (наблюдение):** `tests/test_ENV68.py::test_env181_no_slides_literal_in_code_of_any_test_file`
   красный на текущем дереве: сканер находит `slides 513` в докстрингах `tests/test_VIS09c.py` (строки 40,
   1182). Проверено: то же есть на базе `c3d9f03` (предсуществующее, не VIS-11), `tests/test_VIS09c.py` в
   диффе VIS-11 отсутствует и в разрешённые пути не входит; `tests/test_VIS11.py` — 0 находок сканера
   (`ENV-181` для нового файла выполнен). В обязательные прогоны VIS-11 `test_ENV68.py` не входит; исправление
   `test_VIS09c.py` — вне границ задачи, не делалось.

## Изменения тестера

| Файл | Изменение |
|---|---|
| `tests/test_VIS11.py` | VIS-86: `_css_slide_decls(css)` (вырезает комментарии, берёт только объявления `--slide-*` в начале строки), сверка значений с `design/tokens.json`, дублей и позиции до `:root,`; добавлены детекторы (11) подмены значения `--slide-font-min` на `n+1` и (12) удаления объявления при упоминании в комментарии; обновлены докстринги. Итог: 9 тестов. |
| `tests/README.md` | в описании `test_VIS11.py` — уточнение про реальные объявления `--slide-*` и значения токенов; в истории VIS-11 — запись об усилении VIS-86 тестером. |
| `reports/tester-VIS-11.md` | этот отчёт. |

`tests/test_VIS09b.py`, `tests/test_VIS01.py`, `tests/test_VIS09a.py`, `tests/test_ENV01.py`, ADR `0034`/`0047`,
`specs/**`, `design/**`, `env/**`, `figures/**`, ноутбуки, `course_viz/**`, бэклог, `docs/PROGRESS.md` — не
правились.

## Итог

**ALL_PASS.** VIS-84 — PASS (D3.1, ревизия 4, согласие с `build.py` и фактами сборки); VIS-85 — PASS (D8,
ревизия 9, история, историческая «ревизия 8» не тронута); VIS-86 — PASS (13 токенов ↔ D8 ↔ CSS ↔ `deck.js`,
hero-правило, отрицания; страж усилен тестером); VIS-87 — PASS (пины VIS-22/25/73 переведены без ослабления,
дифф `test_VIS01.py` — только VIS-22, расширение VIS-73 строго оценено и не ослабляет). Все прогоны (a), (b),
(c) зелёные; границы соблюдены. Провалов по VIS-84…VIS-87 нет; единственное замечание — предсуществующий
красный ENV-181 на `tests/test_VIS09c.py` вне границ VIS-11.
