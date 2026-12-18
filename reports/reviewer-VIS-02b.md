# Ревью VIS-02b

**Задача:** VIS-02b (шрифт A в фигурах, типоразмеры D3, `restyle*` на `palette.py`, перевыгонка 24 занятий; круг 2 —
регрессы ENV-58 и ENV-45) · **Ветка:** `autonomous-merged` · **HEAD ревью:** `4ea467d` (рабочее дерево чистое,
кроме untracked `reviews/visual-style/env45-retint.md` — счётный документ формана) · **База границ:** `fcf9046`
(закрытие VIS-02) · **Коммит спеки:** `d8f829e` · **Коммиты кодера:** `67da2a9` (круг 1), `6915843` (круг 2) ·
**Коммиты тестера:** `8536c56` (круг 1), `4ea467d` (круг 2) · **Роль:** ревьюер (`reviewer-vis02b`) ·
**Дата:** 2026-12-18. **Навыки:** `stats-review`, `course-pipeline`. Прогон — только в контуре Docker
`course-tests:latest` (Python 3.12.16); из файлов репозитория правил только этот отчёт.

## Вердикт

**PASS.** Реализация `67da2a9` + `6915843` и тесты `8536c56` + `4ea467d` соответствуют спеке `specs/VIS-02b.md`
(круг 1: VIS-6, VIS-38…VIS-44; круг 2: VIS-45) без пунктов сверх спеки. Каждый инвариант подтверждён тестом с
детектором (не «зелёный» без проверки): VIS-6 по всему корпусу 200 light-SVG (мин. ratio 13.0004, `font-family`
— только `'Inter'`, включая маттекст), VIS-38 (addfont/family/mono/mathtext, `matplotlibrc` цел, findfont), VIS-39/40
(`restyle*` → `palette.py`, `palette.py` в `TOOL_FILES`), VIS-41 (24 свежих манифеста), VIS-42 (ENV-94 на атрибуты,
не ослаблен), VIS-43 (`.ipynb` в диффе 0), VIS-44 (границы), VIS-45 (`TALL_ASPECT = 1.65`, 62vh). Оба регресса круга 1
закрыты без подгонки тестов: ENV-45 I3 зелёный при 1,65 (`tests/test_ENV45.py` не менялся, порог читается динамически),
ENV-58 — эталон `C101_SHA256` = текущим байтам. Мой регресс в Docker (команда задания): **95 passed, 4 skipped,
0 failed** (`tests/test_VIS02b.py` 21 + `tests/test_ENV45.py` + `tests/test_ENV58.py` + `tests/test_VIS01.py` +
`tests/test_ENV01.py`; скипы — только docker-id `test_VIS02b.py:657` и 3 headless `test_ENV26.py:371`).

## Критерии приёмки (1–9)

| № | Статус | Чем подтверждено |
|---|---|---|
| 1. VIS-38/VIS-5: findfont, `svg.fonttype: none` | выполнен | `test_inv_vis38_setup_template_registers_fonts_and_family`, `…executes_addfont_and_finds_families` (подпроцесс `findfont(..., fallback_to_default=False)` находит Inter и JetBrains Mono), `…detector_foreign_family_and_no_font_settings`. `figures/rc/matplotlibrc` — ровно `svg.hashsalt: env09-pilot` + `svg.fonttype: none` (некомментарные строки 8–9). PASSED в моём прогоне. |
| 2. VIS-6: ≥ 13 px в колонке 900 px, font-family Inter | выполнен | `test_inv_vis6_light_svgs_font_size_and_family` + `…detector_small_font_and_foreign_family_are_caught`. Моя независимая сверка корпуса: 200 статичных light-SVG, нарушений `ratio < 13` — 0, мин. `13.000445` (`l13/gen081-light.svg`), `font-family` без Inter — 0 (200 статичных + 420 кадров interact — все только `'Inter'`). PASSED. |
| 3. VIS-39/VIS-2: restyle* без литералов палитры | выполнен | `test_inv_vis39_restyle_constants_from_palette_and_no_literals` + детектор. Прочитал `figures/restyle.py:29-42` и `figures/restyle_gif.py:33-44`: `DARK_*` импортируются из `figures/palette.py` через `importlib`; `"black"` только в `_is_black`/`_recolor_black_edges` (детектор ахроматики, не палитра); числовые пороги `restyle_gif` не тронуты. PASSED. |
| 4. VIS-40/41: `palette.py` в `TOOL_FILES`, 24 свежих манифеста, `--verify` | выполнен | `figures/build.py:40` — `'figures/palette.py'` в `TOOL_FILES` (9 файлов). `test_inv_vis40_*`, `test_inv_vis41_manifests_fresh_hashes` (+ `_verify_lesson` без docker по всем 24), `test_inv_vis41_detector_tampered_manifest_is_caught`. docker-id `--verify` — осознанный skip (1, как `test_ENV28`); на хосте 24/24 OK по отчётам кодера/тестера с логом. PASSED. |
| 5. VIS-43/ENV-1: `.ipynb` не изменены | выполнен | `test_inv_vis43_notebooks_untouched_and_manifest_nb_sha_equal_sources`. `git diff --name-only fcf9046 4ea467d -- '*.ipynb'` — 0; `notebook_sha256` 24 манифестов = sha256 источников. PASSED. |
| 6. VIS-42/ENV-94: атрибуты модуля, не ослаблен | выполнен | Дифф `tests/test_ENV46.py` (`fcf9046..67da2a9`): ровно удалён `import ast` + `consts = {'DARK_BG': rg.DARK_BG, 'DARK_TEXT': rg.DARK_TEXT}` вместо `ast.parse`+`literal_eval`; сверка с `--bg/--text` `app.css` и цикл `restyle_gif(...) == -dark.gif` (6 GIF) сохранены. PASSED. |
| 7. Границы: дифф ⊆ разрешённых путей | выполнен | Круг 1: дифф задачи `d8f829e..67da2a9` — 1572 пути, `outside_allowed == []`, `in_forbidden == []` (тест VIS-44). Круг 2: `git diff --name-only 8536c56 4ea467d` — 9 файлов, все ⊆ разрешённых путей круга 2 (`env/js/render.js`, `tests/test_ENV58.py`, `tests/test_VIS01.py`, `tests/test_VIS02b.py`, `tests/README.md`, `docs/decisions/0047-visual-language.md`, `specs/VIS-02b.md`, 2 отчёта). «Не входит» (ноутбуки, `figures/**` в круге 2, `env/css/**`, `tests/test_ENV45.py`, `docs/PROGRESS.md`, `IMPROVEMENT-BACKLOG.md`) — 0. PASSED. |
| 8. Быстрый набор зелёный | выполнен | Мой Docker-регресс команды задания — 95 passed / 4 skipped / 0 failed; прогон тестера (a) — 112 passed / 4 skipped (с `test_ENV27.py`); сборка сайта `python site/build_site.py` rc=0 по отчёту кодера (не запускал сам — ограничение). |
| 9. Коммиты `VIS-02b: …`, PROGRESS/бэклог — форман | выполнен (4 коммита, атомарны) | `git log --oneline fcf9046..HEAD` → `67da2a9` (кодер к1), `8536c56` (тестер к1), `6915843` (кодер к2), `4ea467d` (тестер к2); сообщения с `VIS-02b:`. `docs/PROGRESS.md`/`IMPROVEMENT-BACKLOG.md` в диффах задачи (`d8f829e..67da2a9`, `8536c56..4ea467d`) — 0 (только форман). |

## Инварианты

| Инвариант | Подтверждён тестером | Качество теста (читал `tests/test_VIS02b.py`) |
|---|---|---|
| VIS-6 | да — 2 теста, мой прогон совпадает | `vis6_problems` (стр. 198–222): `ratio = max(sizes) × 900 / width` с `width = parts[2]` (третий токен viewBox = ширина, НЕ высота — проверил: ошибка «`parts[-1]`» дала бы ложные падения на высоких фигурах вроде `b10d-estimate` 641×786, где верный ratio 13.12 ≥ 13); ловит малый кегль, чужое семейство и второе семейство маттекста (`cmex10`). Отрицательный контроль на текущем корпусе — `[]`. |
| VIS-38 | да — 3 теста | `vis38_template_problems` (стр. 339–359): addfont для `fonts/*.ttf`, `font.family`/`sans-serif` = Inter, `monospace` = JetBrains Mono, `mathtext.fallback='None'`; исполняемый подпроцесс находит обе семьи; перехват `plt.figure` на `figsize=(15,4.5)` → `font.size = 15.6` (= 13×15×72/900). Детектор прогоняет мутанты через `vis38_template_problems` (не `.replace()` в строке). |
| VIS-39 | да — 2 теста | Константы restyle* сверяются и с `palette.py`, и с токенами `themes.dark.*`; детекторы подмены `palette.py` и возврата литерала; `"black"` в `_is_black`/`_recolor_black_edges` — норма, в `paint()` — литерал. |
| VIS-40 | да — 1 тест | Мутируется последний байт **каждого** из 9 файлов `TOOL_FILES` → `_env_hashes[2]` меняется и возвращается; снятие `palette.py` из списка тоже меняет хеш. |
| VIS-41 | да — 4 теста (+ детектор подмены манифеста тестера) | 24 манифеста: `tool_sha256 == _env_hashes[2]`, `notebook_sha256 == sha256(ноутбука)`, `requirements_sha256`, `cache_key`, `_manifest_ok`, `_verify_lesson` без docker; `--verify` с docker-id — skip осознанный. |
| VIS-42 | да — 2 теста | `env46_env94_problems` требует существование функции ENV-94 без skip/xfail и ключевые утверждения; детекторы `literal_eval`/skip-декоратор/замена `-dark.gif`→`-light.gif`/удаление функции. |
| VIS-43 | да — 1 тест | Полный дифф `fcf9046..<закрывающий>` без `*.ipynb`; `notebook_sha256` 24 = источникам. |
| VIS-44 | да — 5 тестов | task = `d8f829e..<закрывающий>`, full = унаследованные `fcf9046..d8f829e` (заморожены `INHERITED_PATHS`) ∪ задача; закрывающий коммит заморожен на `67da2a9` (первый после базы с `tests/test_VIS02b.py`), не HEAD. |
| VIS-45 (круг 2) | да — 2 теста | `vis45_problems` (стр. 952–990): `TALL_ASPECT` парсится из `render.js` (`^const TALL_ASPECT = ([\d.]+);`), сверяется с `VIS45_TALL_ASPECT = 1.65`, ровно 2 знака; классификация `aspect < TALL_ASPECT ? 'tall' : 'wide'`; CSS-предел через `_tall_problems` из `test_ENV45.py`. Детекторы: `1.6`/`1.66`/`1.650`, снятая классификация, `62vh`→`80vh`, снятый блок ENV-45 — все ловятся (мутации строятся подстановкой в распарсенный литерал, не зависят от жёсткой строки). |

## Соответствие спеке и границы

**Сверх спеки — нет.** Реализация делает ровно Т.1–Т.6 (круг 1) и изменения круга 2; `figures/palette.py`,
`figures/rc/matplotlibrc`, `figures/style/*`, `figures/fonts/**`, `figures/heavy.json`, `figures/interact.json`,
`figures/timeouts.json`, `tests/exec_helpers.py`, ноутбуки, `env/**` (кроме `env/js/render.js` в круге 2),
`design/**`, `site/**`, ядра 03/07/12/15/П1–П2, `tests/test_ENV28/V8/ENV34e_b/ENV56b`, `tests/test_ENV45.py` —
в диффах задачи отсутствуют (прямая проверка git). Новых зависимостей нет (перевод на `palette.py` через
`importlib` stdlib, как `fix_dark_svg.py`).

**Расхождение 1 — маттекст на Inter (`mathtext.fallback='None'`).** Т.1 не упоминает mathtext, но без
`fontset='custom'`+`fallback='None'` маттекст пишет `font-family: 'cmex10'` — VIS-6 нарушился бы на части SVG.
Кодер зафиксировал это и доказал на корпусе (все 200 light-SVG — только `'Inter'`). Корректно и в духе спеки
(«font-family — Inter, вкл. mathtext» — пункт 1 задания ревьюера).

**Расхождение 2 — доводка кегля `_enforce_min_font21` (л05/л09).** Перехват `plt.figure` выставляет кегль по
`figsize[0]×72`, но у л05 `c4411ef6d009` (figsize 17 in = 1224 pt) и л09 `gen039` tight-bbox шире figsize; одно
правило по figsize не даёт ≥ 13. `_enforce_min_font21` (runner.py:226-247) масштабирует **все** тексты одним
множителем (`13/ratio × 1.002`, до 8 итераций) по фактическому `viewBox`, иерархия кеглей сохраняется, `figsize`
не меняется; применяется только к SVG (не к PNG heavy). Следствие — рост `viewBox` у л05 (+11,93 % по ширине) и
л09 (+2,07 %). Это **в пределах D3**: требование «≥ 13 px в колонке 900 px» считается от фактического viewBox,
`figsize` (дизайн-решение) не тронут, аспект сохраняется с умеренным сдвигом. Документировано кодом (стр. 228-231)
и отчётом (расхождение п. 3). Не выход за D3.

**Расхождение 3 — база диффа VIS-44 (`d8f829e` vs `fcf9046`).** Между `fcf9046` (закрытие VIS-02) и `d8f829e`
(спека VIS-02b) лежит коммит спеки формана с `IMPROVEMENT-BACKLOG.md`/`docs/PROGRESS.md`. Тест считает задачу
`d8f829e..<закрывающий>`, а полный дифф — унаследованные `fcf9046..d8f829e` (заморожены `INHERITED_PATHS`) ∪
задача. Честная интерпретация (аналогично VIS-02, tester-VIS-02 п. 2); не ослабление.

**`TALL_ASPECT` 1,6 → 1,65 (круг 2) — решение продукта, зафиксировано ADR.** Порог поднят решением заказчика
2026-12-18 (ADR 0047 ревизия 8, D3, «Решения заказчика» п. 3, «История ревизий» стр. 8). Не «подгонка под тест»:
пример заказчика `l01:Gf7CoFW24qyR-1` стал 1,6341 из-за честного следствия D3 (шрифт Inter + кегль 29,12 pt для
figsize 28 in меняют tight-bbox PNG heavy), а не из-за правки figsize. Альтернатива (B) выбрана как единственная
минимальная, возвращающая инвариант ENV-45 I3 без правки ноутбуков и без редизайна геометрии (`env45-retint.md` §4).

## Числа и факты (выборочная сверка)

| Величина | Спека/отчёты | Моя сверка |
|---|---|---|
| 200 light-SVG, мин. ratio | 200, мин. 13.0004 | 200 статичных; `max font-size × 900 / viewBox_width` (ширина = 3-й токен) → мин. **13.000445** (`l13/gen081-light.svg`), нарушений 0 |
| font-family | только `'Inter'` | 200 статичных + 420 кадров interact — 0 объявлений без Inter |
| `TALL_ASPECT` | 1.65 (два знака) | `env/js/render.js:331` — `const TALL_ASPECT = 1.65;`; классификация `render.js:339`; 62vh `app.css:323-324` |
| C101_SHA256 light | `e575a4ca…9304` | `Get-FileHash` `c101-light.svg` → `E575A4CA…9304` (= `test_ENV58.py:82`, = `manifest.json`) |
| C101_SHA256 dark | `a822d462…e3aff` | `Get-FileHash` `c101-dark.svg` → `A822D462…E3AFF` (= `test_ENV58.py:83`, = `manifest.json`) |
| `matplotlibrc` | hashsalt + fonttype none | строки 8–9 ровно `svg.hashsalt: env09-pilot` / `svg.fonttype: none` |
| `TOOL_FILES` | `palette.py` на стр. 40 | `figures/build.py:37-47` — 9 файлов, `'figures/palette.py'` на стр. 40 |
| `test_ENV45.py` в круге 2 | не менялся | `git diff 8536c56 4ea467d -- tests/test_ENV45.py` — пусто; `_threshold()` читает порог из `render.js` динамически |

## Математика (stats-review)

1. **Правило кегля.** `px = pt × 900 / viewBox_width_pt` — масштаб при рендере SVG в колонку 900 px; требование
   `px ≥ 13` ⇔ `pt ≥ 13 × viewBox_width / 900`. Единицы сходятся (viewBox и font-size в одних pt). Контрольные
   числа спеки верны: 900/576 = 1,5625; 8,5→13,28, 9,5→14,84, 11,5→17,97 px.
2. **TALL_ASPECT 1,65.** Порог 8:5 = 1,6 был выбран по «пустому промежутку» корпуса до перевыгонки; после смены
   шрифта промежуток сместился, и 1,6 перестал быть границей кластера (3 перехода tall→wide, все через tight-bbox,
   figsize не менялся). При 1,65 tall = 54 / wide = 664 (718 всего); все 15 «новых tall» объективно выше 62vh на
   полной ширине колонки (1403/aspect > 589 px для aspect < 2,38), поэтому ограничение по высоте семантически
   корректно. Обе категории непусты — тест I3 не вырождается.
3. **`bbox_inches='tight'`.** Аспект файла = аспект tight-bbox, а не figsize (runner.py:219/221). Это известное и
   ожидаемое поведение matplotlib, не дефект: figsize в ноутбуках не менялся (ENV-1/VIS-43), фигуры не «подогнаны»
   под порог — порог поднят под честный эффект шрифта/кегля.

## Замечания

**Блокирующие — нет.**

**Необязательные:**
1. `tests/README.md:170` — в описании `test_VIS01.py` первое «ревизия 7 → 8» исправлено, но в середине того же
   абзаца осталось «ADR 0047 — утверждён (**ревизия 7**; раздел «Решения заказчика»)». Косметика документации
   (проза, не ассерт), на тесты не влияет; поправить при следующем касании README.
2. `env/css/app.css:308` — комментарий ENV-45 по-прежнему говорит «ширина/высота файла < 1.6»; логика от числа не
   зависит (`data-aspect` ставит `render.js`, CSS использует только 62vh). Файл вне круга 2. Косметика, не блокирует.
3. Отчёт тестера закоммичен до прогона (b) круга 2 (результат (b) — в финальном сообщении, не в отчёте). Прогон (a)
   (112 passed / 4 skipped, команда и лог) задокументирован полностью; мой независимый регресс команды задания
   (95 passed / 4 skipped / 0 failed) закрывает пробел. Необязательное: дописать строку (b) при удобном случае.
4. `tests/test_ENV58.py:81` — в комментарии остались префиксы старых sha256 (`60a1925f…`/`03d656ac…`) как
   документация перехода; функциональных ссылок на старые значения нет (`C101_SHA256` содержит только новые).
   Корректно, не ослабление.

## Что не проверено

- `python site/build_site.py` сам не запускал (ограничение задания) — опираюсь на rc=0 по отчёту кодера
  (уроки 24, слайды 510) и на `test_ENV01.py`/`test_ENV45.py` в моём прогоне (сборка в тестах во временный каталог).
- `figures/build.py --verify` с docker-id на хосте (24/24) не перепрогонял — опираюсь на лог тестера
  (`vis02b-verify.log`: `verify ok=24 bad=0`) и на тело `_verify_lesson` (без docker) в моём прогоне VIS-41.
- Headless-часть ENV-45 I4 (визуальный каскад 62vh в браузере) — skip без Chrome (3 теста, `test_ENV26.py:371`),
  структурная часть I1/I2/I3 зелёная; это осознанный гейт окружения, не дыра.
- Полный быстрый набор `tests/ -m "not slow"` (169+ тестов) сам не перепрогонял — опираюсь на прогон (a) тестера
  (112 passed / 4 skipped по целевому набору) и свой регресс пяти файлов команды задания.
