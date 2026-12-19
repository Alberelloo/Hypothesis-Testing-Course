# Ревью VIS-10

**Задача:** VIS-10 (ре-бейзлайн 11 тестов-стражей после VIS-02b/VIS-07/VIS-09b; инварианты VIS-74, VIS-75, VIS-76) ·
**Спека:** `specs/VIS-10.md` (Т.1–Т.9, критерии 1–5, инварианты VIS-74/75/76) · **Ветка:** `autonomous-merged` ·
**HEAD ревью:** `561ef4f` (коммит тестера; рабочее дерево чистое, кроме постороннего untracked `research/`) ·
**База границ (START):** `8d3d0b3` · **Коммиты задачи:** `e6d7447` (спека, архитектор), `8ad2ae0` (реализация, кодер),
`561ef4f` (тесты инвариантов, тестер) · **Роль:** ревьюер (`reviewer-vis10`) · **Дата:** 2026-12-19 ·
**Навыки:** `stats-review`, `course-pipeline`, `visual-design`.

Прогоны: Docker `course-tests:latest` (Python 3.12) — целевой блок задания и пограничные стражи; нативно `.venv-tests`
— только вспомогательная разведка (манифест/sha256/CSS/ноутбук, `Get-CimInstance Win32_Process`). Из файлов
репозитория правил только этот отчёт; `site/build_site.py` и перевыгонку не запускал; `--basetemp` не задавался.
Утечек `python -m http.server 8010` нет (`Get-CimInstance Win32_Process`: процессы с 8010 отсутствуют; на 8765 —
`http.server` на `site_build`, не трогал).

## Вердикт

**PASS.** Ре-бейзлайн выполнен без ослабления: все 11 стражей VIS-74 зелёные на HEAD, критерий 3
(`test_ENV01E_diff_within_whitelist`) зелёный, новый инвариант VIS-76 подтверждён тремя не-вакуумными тестами,
границы коммитов соблюдены. Целевой Docker-блок — **183 passed / 20 skipped / 5 deselected** (exit 0), пограничные
стражи — **116 passed / 10 skipped / 25 deselected** (exit 0). Все изменения — только замороженные ожидания/докстринг/
комментарии и добавления, ни одна проверка не ослаблена; `tests/test_ENV66.py` не правился и зелёный без своей правки.

## Критерии приёмки (1–5)

| № | Статус | Чем подтверждено |
|---|---|---|
| 1. 11 тестов VIS-74 зелёные на HEAD | **выполнен** | Docker-блок задания (10 файлов, HEAD `561ef4f`): **183 passed / 20 skipped / 5 deselected** (exit 0). В него входят все 11 id VIS-74 + `test_ENV01E_diff_within_whitelist` + 3 теста VIS-76; 0 fail. Тестер поимённо зафиксировал 11/11 PASSED на дереве кодера (`vis10-t-a.log`), плюс `test_ENV01E` PASSED в (a)/(c). |
| 2. Ре-бейзлайн не ослабил проверок (VIS-75) | **выполнен** | Пофайловый дифф `8d3d0b3..8ad2ae0` — только пины/комментарии/докстринг (детали в разделе «VIS-75»). Мутанты-детекторы по-прежнему красные (в 183 passed входят `test_env66_detector_is_red[js/css]`, `test_inv_2_corpus_total_detector_*`). |
| 3. `test_ENV01E_diff_within_whitelist` зелёный | **выполнен** | PASSED в целевом блоке (файл `tests/test_ENV01.py` в составе). В `ALLOWED_RX` блок VIS-10 — 4 пути (`specs/VIS-10\.md`, `tests/test_VIS10\.py`, `reports/(coder\|tester\|reviewer)-VIS-10\.md`, `reports/cycles/VIS-10-.*\.json`); `^specs/VIS-10\.md$` — ровно 1 вхождение (унаследована из `e6d7447`), дубля нет. |
| 4. `test_VIS09b.py`/`test_VIS10.py` без `slides <число>` (ENV-181) | **выполнен** | `grep 'slides\s+\d+'` по `tests/*.py` — 0 совпадений; `test_env181_no_slides_literal_in_code_of_any_test_file` PASSED. `slides N` (без цифры) и `510` (без «slides» перед ним) под `SLIDES_LITERAL_RX` не попадают; `ENV67_SLIDES_RX` (`494|510`) действует только на `test_ENV55.py`/`test_ENV60.py`, не на VIS-09b. |
| 5. Полный быстрый набор зелёный | **в фоне у формана** | Я полный набор не запускал (ограничение времени брифа: «за форманом (в фоне); тебе не обязательно»). Опираюсь на целевой блок + пограничные стражи + целевые блоки тестера (a)/(b)/(c). |

## Инварианты

### VIS-74 — 11 стражей зелёные на HEAD

Целевой блок (`test_ENV09.py test_ENV21.py test_ENV29c.py test_ENV57a.py test_ENV66.py test_V1.py test_ENV68.py
test_VIS09b.py test_ENV01.py test_VIS10.py`, `-m "not slow"`): **183 passed / 20 skipped / 5 deselected** (exit 0).
Skip — только «нет headless-браузера» (ENV-104/структурные проверки и браузерный слой VIS-09b). 11 id VIS-74
(`test_env_32_*`, `test_env_34_*`, `test_env_96_*`, `test_env119_*`, `test_env175_1_*`, `test_env66_source`,
`test_env66_detector_is_red[js]`, `test_env66_detector_is_red[css]`, `test_env181_*`,
`test_inv_2_corpus_total_is_195`, `test_inv_2_corpus_total_detector_added_or_removed_raster_is_red`) — все PASSED
(тестер подтвердил поимённо на дереве кодера; мой прогон на HEAD — тот же блок, 0 fail). Разница 182→183 в моём
прогоне против кодера — добавленный тестером 3-й тест VIS-76.

### VIS-75 — не ослаблено (пофайловый дифф `8d3d0b3..8ad2ae0`)

- **ENV-09** — ровно 2 замены `== 7` → `== 8` (строки 110, 219). `notebook_sha256` (109) и побайтное сравнение каждой
  SVG манифесту (111–115) дословно сохранены.
- **ENV-21** — `AST_DISTRIBUTION` `"07"/"09"` 2→3, `assert total == 35`, докстринги/комментарии 33→35. Независимый
  AST-пересчёт (`_ast_interact_calls`, `ast.Call` по `interact/interact_manual/interactive`) и сверка
  `len(calls) == len(runner._ast_interact(src))` (356–371) не тронуты; л06 — 2 кандидата `ok` (374–390).
- **ENV-29c** — только `GEN026_SHA` light/dark + комментарий. Проверка «манифест свежий» (258–259) не тронута.
  Независимо: `sha256(gen026-light.svg) = 89cb5877…d44c232`, `sha256(gen026-dark.svg) = 9f1a26c9…e75fab2` — совпадают
  с литералами.
- **ENV-57a** — одна строка фильтра (`base.update({k:v for k,v in decls.items() if not k.startswith("--slide-")})`)
  + комментарий. `box_mix` (294–300, из `.read .box`), `contrast_problems` (303–320, пороги 4.5/1.5/3.0),
  `source_problems`, `MUTATIONS_CSS`, `FAMILIES` (5 семей) не тронуты. Исключается **только** `--slide-*`.
- **ENV-66** — файл не в диффе (0 путей в `8ad2ae0^..8ad2ae0` и `8d3d0b3..HEAD`); зелёный через `t57._theme_blocks`.
- **ENV-181** — сканер (`SLIDES_LITERAL_RX`/`slides_literal_lines`) не менялся; изменён только докстринг VIS-09b.
  `grep 'slides\s+\d+'` по `tests/*.py` — 0 совпадений.
- **V1** — `AUDIT_TOTAL` 195→196, `EXPECTED_TOTAL` 205→206 (+ комментарии/докстринг). Точные равенства
  (`_inv2_total_problems`, `EXPECTED_TOTAL == AUDIT_TOTAL + sum(ENV58_RASTERS.values())`), `POST_AUDIT`,
  `ENV58_RASTERS` и детекторы (+1/−1/0) не тронуты. Независимо: л06 — 8 code-ячеек с `image/png` (по 1), 8-я
  `l06-design-plane` (1 png, не в `POST_AUDIT`, не в `ENV58_RASTERS`); корпус 196, ENV-58 10, итог 206.
- **ENV-01** — только `+7` строк в `ALLOWED_RX` (3 — спека `e6d7447`: комментарий + `^specs/VIS-10\.md$`; 4 — кодер:
  комментарий + 3 regex). Существующие строки не удалялись.

### VIS-76 — `--slide-*` не попадают в палитры тем/боксов

- Независимо (разбор `env/css/app.css`): блоки `:root` без тематического селектора содержат **18** объявлений —
  ровно **5 `--box-*`** (`--box-key/example/practice/warn/muted` = `FAMILIES`) + **13 `--slide-*`** (canvas-w/h/pad/
  min-width, font-title/lead/body/caption/min, hero-max-text-chars/min-aspect, layout-columns-max/measure-chars),
  прочих — **0**. В палитрах light/dark/system `--slide-*` — 0 (тесты + тестер: по 35 ключей на тему).
- 3 теста `tests/test_VIS10.py` зелёные: (1) нет `--slide-*` в палитрах, база — ровно 5 `--box-*`;
  (2) подмена каждого из 13 `--slide-*` на `999px`/`#3b6fd4` не меняет `contrast_problems(css)` (`[]`) и
  `_theme_blocks(css)`; (3, тестер) посторонняя переменная `:root` (`--stray-vis76`) по-прежнему нарушает
  `len(base) == len(FAMILIES)`, лишний `--slide-*` палитры не меняет. Страж не вакуумный: `--box-key: #f7f7f7` →
  2 проблемы контраста (тест 2 краснеет на `contrast_problems == []`), посторонняя `:root`-переменная →
  `AssertionError` (тест 3 краснеет).

## Соответствие спеке и границы

`git diff --name-only 8d3d0b3 HEAD` — 14 путей: `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md` (оба — только в коммите
спеки `e6d7447`, регистрация задачи архитектором), `specs/VIS-10.md`, `reports/coder-VIS-10.md`,
`reports/tester-VIS-10.md`, `tests/README.md`, `tests/test_ENV01.py`, `tests/test_ENV09.py`, `tests/test_ENV21.py`,
`tests/test_ENV29c.py`, `tests/test_ENV57a.py`, `tests/test_V1.py`, `tests/test_VIS09b.py`, `tests/test_VIS10.py`.

Коммиты кодера (`8ad2ae0`, 10 путей) и тестера (`561ef4f`, 3 пути) — все ⊆ «Разрешённые пути» спеки.
`tests/test_ENV66.py`, ноутбуки, `figures/**`, `env/**`, `design/**`, `course_viz/**`, ADR, `site/build_site.py` —
0 в диффе. Сверх спеки — нет (единственное дополнение — 3-й тест VIS-76 тестера, тот же инвариант VIS-75/76, без
выхода за границы).

## Замечания (не блокируют)

1. **Устаревший комментарий-обещание** `tests/test_ENV01.py:1017-1018` — «остальные строки (тест-контроль, отчёты,
   циклы) и строки изменяемых тест-файлов добавит кодер VIS-10». Строки уже добавлены (1026–1029), комментарий из
   коммита спеки `e6d7447`. На тесты не влияет; при следующем касании файла стоит переформулировать. Не блокирует.
2. **`assert len(slide) == 13`** в `tests/test_VIS10.py:57` — пин «ровно 13 `--slide-*`» сверх буквы инварианта VIS-76
   (там требуется только «нет `--slide-*` в палитрах» + «подмена не меняет контраст»). Сейчас точен (13 токенов
   подтверждены независимо); добавление 14-го токена слайда потребует обновить этот пин (мутационный тест 2 и тест 3
   переживут — у них `>= 13`/эквивалентность). Форвард-обслуживание, не ослабление. Не блокирует.
3. **Комментарий ENV-21** (строка 65) сохранил историческое `5ba0598 (сумма 33)` и добавил `VIS-07 … (сумма 35)`
   вместо буквальной замены «(сумма 33)→(сумма 35)» из спеки. Фактически точнее спеки (база `5ba0598` действительно
   имела 33), ожидания — ровно `"07": 3, `"09": 3, `total == 35`. Не блокирует.
4. **`^specs/VIS-10\.md$` уже была** в HEAD (`e6d7447`, строка 1019) — кодер не дублировал (риск спеки про дубли).
   Состав блока VIS-10 в `ALLOWED_RX` — все 4 пути спеки. Не блокирует.
5. **3-й тест тестера** (`test_vis76_stray_root_variable_is_not_ignored`) — корректный детектор границы фильтра
   (исключается только `--slide-*`, не «все незнакомые»), закрывает риск спеки «не задеть будущие посторонние
   переменные». Не блокирует.

## Прогоны (логи и факты)

- **Docker целевой блок** (`course-tests:latest`, команда задания, HEAD `561ef4f`): **183 passed, 20 skipped,
  5 deselected in 327.95s (0:05:27)**, exit 0. Skip — только «нет headless-браузера».
- **Docker пограничные стражи** (`test_VIZ_figures.py test_VIS01.py test_VIS02b.py test_VIS06.py test_VIS07.py`):
  **116 passed, 10 skipped, 25 deselected in 266.14s (0:04:26)**, exit 0. Skip — только `build.py --verify` (нужен
  docker-образ внутри контейнера) и headless.
- **Разведка (нативно, не pytest):** `figures/l06/manifest.json` — 8 фигур (8-я `l06-design-plane`);
  `sha256(gen026-{light,dark}.svg)` = литералы `GEN026_SHA`; `env/css/app.css` `:root`-база — 5 `--box-*` + 13
  `--slide-*` (прочих 0); л06 `l06-design-plane` — code-ячейка, 1 `image/png`.
- **ENV-181:** `grep 'slides\s+\d+'` по `tests/*.py` — 0 совпадений (и `test_env181_*` PASSED в блоке).
- Порты: утечек `python -m http.server 8010` нет; процесс на 8765 не трогался.

## Что не проверено

- **Полный быстрый набор** `tests/ -m "not slow"` не перепрогонялся (ограничение времени брифа; за форманом в фоне).
  Опираюсь на целевой блок + пограничные стражи + целевые блоки тестера (a) 182/20/5, (b) 165/11/25, (c) 101/5.
- `site/build_site.py` и перевыгонка фигур не запускались (запрещено спекой; `built_site`-fixture в tmp — часть
  прогона тестов, не правка репозитория).
