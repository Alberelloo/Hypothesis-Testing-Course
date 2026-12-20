# Ревьюер VIS-14 — ре-бейзлайн стражей ENV-46, ENV-13, ENV-31 после VIS-08a

**Задача:** VIS-14 · **Спека:** `specs/VIS-14.md` · **Инварианты:** VIS-120, VIS-121, VIS-122 ·
**Ветка:** `autonomous-merged` · **HEAD на ревью:** `a638632` · **Коммиты задачи:** `8cb290a` (кодер), `a638632` (тестер) ·
**START:** `24470b6` (спека `specs/VIS-14.md`).

**Вердикт: PASS.**

## Что проверено и как

1. Спека, отчёты кодера и тестера, коммиты `8cb290a`/`a638632` прочитаны построчно (`git show`), диффы функций и тестов
   сверены с Т.1–Т.6.
2. Факт на диске пересчитан независимо (нативный Python, без pytest): ссылки-картинки корпуса, gif-ссылки, файлы
   `assets/`, байт-равенство пар; по собранному `site_build/env` и `figures/*/manifest.json` — независимый пересчёт
   близнецов (правило «обе темы по sha256, окно ≤ 4»).
3. Регресс в Docker `course-tests:latest` (команда из постановки), затем нативно сборка сайта и проверка токенов.
   Утечки `http.server 8010` перед прогонами не было (найдены только чужие процессы на 8765 — не тронуты).

## Критерии приёмки → доказательство → статус

| Критерий | Доказательство | Статус |
|---|---|---|
| 4 упавших теста зелёные (`test_ENV46.py::test_env91…`, `::test_env95…`, `test_ENV13.py::test_env83…`, `test_ENV31.py::test_env31_bundle…) | Docker-регресс: `151 passed, 6 skipped, 3 deselected` (`rc=0`), в составе — все перечисленные файлы | PASS |
| VIS-120: `GIFS` 7 не сокращён; ENV-92/93/94/96 не тронуты | Дифф `8cb290a`: изменены только докстринги, `GIFS`/`GIF_REFS`/`FRAME_REFS`, новые помощники, ENV-91, ENV-95; тела ENV-92/93/94/96 отсутствуют в диффе. `GIFS` = 7 (01, 02×2, 04, 06, 14, 10) | PASS |
| VIS-120: `GIF_REFS` 3 = факту (06/14/10), `FRAME_REFS` 4 (01/02/02/04) | Независимый разбор ноутбуков: локальных ссылок-картинок 13; gif-ссылок ровно 3 — `06 l06_rollout.gif`, `10 l10_recursion.gif`, `14 l14_thompson.gif`; PNG-кадры 4 — `01 l01_bootstrap`, `02 l02_power_n`, `02 l02_peeking`, `04 l04_bh` | PASS |
| VIS-120: ENV-91 — ровно 3 gif-ссылки, файлы существуют; возврат gif → красный | `gif_ref_problems`: нет `data:image/gif`, по одной ссылке на каждый из 3, заголовок `GIF87a/89a`, лишние ссылки — проблема; детектор `test_vis120_detector_returned_gif_in_01_02_04_is_red` мутирует in-memory копию ноутбука 01/02/04 и требует красный | PASS |
| VIS-120: ENV-95 — все 7 theme-пар (3 gif + 4 PNG), точное множество, байт-в-байт | `theme_pair_problems`: `Cell.media[ref] == {light, dark}` (ровно ключи), путь `asset_base + stem-theme+suffix`, файл бандла == файлу занятия, `ref in source`, точное множество `_theme_expected_pairs()` (3 gif + 4 PNG), `len == 7`; факт: `theme_pair_problems == []`, 7 пар | PASS |
| VIS-120: 4 PNG-кадра — `-light == исходник`, `-dark != -light`, файлы на диске | Независимо: у всех 4 (01/02×2/04) `light == src` True, `dark != light` True; `test_vis120_env46_guard_matches_fact` проверяет то же и наличие 7×3 gif и 4×3 PNG | PASS |
| VIS-121: 7 темизируемых (3 gif + 4 PNG), 6 без пары, счётчики 3/4/7/6 | `THEMED_REFS`/`PLAIN_REFS`/`THEME_COUNTS` в `test_ENV13.py`; факт: 7 = 3 gif + 4 PNG, без пары 6 (`l02_evidence_pyramid.png`, `l02_pregnancy_test.jpeg`, `l05_stratified.webp`, `l05_poststrat.webp`, `l05_cupac.webp`, `l05_mlrate.png`); тест требует точные счётчики | PASS |
| VIS-121: пара `{light, dark}`, пути с расширением, `-light == исходник`, `-dark != -light`, байт-в-байт | `env83_problems` проверяет всё перечисленное (включая `l10_line`/`l10`: `l10_recursion-light.gif == l10_recursion.gif` сохранено); факт: `env83_problems == []`; правило `l10` не ослаблено | PASS |
| VIS-121: ENV-81/82/84–87 не тронуты | Дифф `8cb290a` по `test_ENV13.py`: изменены докстринг, константы и блок ENV-83 (новый `env83_problems` + ENV-83); тела ENV-81/82/84–87 отсутствуют в диффе | PASS |
| VIS-121: детекторы (PNG-пара без `-dark`/без пары/подмена байтов) — красные; полупара не подхватывается | `test_vis121_detector_frame_pair_mutations_are_red`: (1) пара убрана из `media` → проблема; (2) `-dark.png` удалён в копии бандла → проблема; (3) байты `-light.png` подменены в копии бандла → «не равен исходнику»; (4) только `-light` без `-dark` → `_themed_pair is None`; синтетика ENV-85 зелёная | PASS |
| VIS-122: `KNOWN_TWINS` == 3, `NEAR_MISSES` == 5; удалённых id и `('l04','c35')` нет | `test_ENV31.py`: `KNOWN_TWINS` = `l12 gen017`, `l15 gen013`, `l15 gen031`; `NEAR_MISSES` = `l01 c48`, `l02 E2tV7JY0ibGs`, `l12 gen011`, `l12 gen024`, `l13 gen011`; в файле нет `c41`, `TUvTnG90daBO`, `wpgH-4J28ndK`; `('l04','c35')` нет в обоих списках; `test_vis122_env31_guard_matches_fact` дублирует проверки | PASS |
| VIS-122: `l12 gen017` (`stream`/`twin_of`), `l04` — interact без дублей | `l12 gen017`: `stream == 1`, `_twins_of(l12) == {"17": ("gen015","above")}`, `twin_of` не на карточке `gen015`; `l04 c35` — interact (ось `m`, `default_index 4`), не фигура в манифесте, `_twins_of(l04) == {}`; в `test_ENV31.py` параметр `INTERACT_NO_TWINS = "l04"` в headless-наборе | PASS |
| VIS-122: `marked == KNOWN_TWINS`, независимый пересчёт == `KNOWN_TWINS` | Собственный независимый пересчёт по `site_build/env` + `figures/*/manifest.json`: recomputed == marked == `{('l12','gen017'): ('gen015','above'), ('l15','gen013'): ('gen012','above'), ('l15','gen031'): ('gen030','above')}`; `l04` — 0 дублей; тест `test_vis122_env31_guard_matches_fact` и тест `test_ENV31.py` проверяют независимый `_expected_twins` и `marked == KNOWN_TWINS` | PASS |
| VIS-122: детектор лишнего байт-равного статика → красный | `test_vis122_detector_extra_twin_and_pair_substitution_are_red`: синтетическая пара `twin`/`w` помечается `_mark_twin_figures`, `_marked`/`_expected_twins` дают `{('twin','a-light.svg'): ('w','below')}` (вне `KNOWN_TWINS`), подмена `light_sha256` снимает близнеца (`[]`, `{}`); синтетическое правило ENV-31 зелёное | PASS |
| VIS-122: границы `START=24470b6`, окно — коммиты `VIS-14:` без учётных, чужие VIS-09d не в диффе; детекторы | `test_vis122_boundary_task_diff_within_allowed`: START == `24470b6`, обязательные 7 путей в диффе, все пути ⊆ разрешённых, forbidden пуст, чужие `test_VIS09d.py`/`reports/*VIS-09d.md` есть в `start..HEAD`, но не в диффе; детекторы списков и синтетической истории + тест тестера на «учётный коммит с не-учётным путём» — зелёные | PASS |
| Границы: `8cb290a` — 7 файлов, `a638632` — 3 файла, все ⊆ разрешённых; чужие файлы не в диффе | `git show --stat`: `8cb290a` — `reports/coder-VIS-14.md`, `tests/README.md`, `tests/test_ENV01.py`, `tests/test_ENV13.py`, `tests/test_ENV31.py`, `tests/test_ENV46.py`, `tests/test_VIS14.py`; `a638632` — `reports/tester-VIS-14.md`, `tests/README.md`, `tests/test_VIS14.py`; ноутбуки, `figures/**`, `env/**`, `design/**`, `specs/**`, ADR, бэклог, PROGRESS, чужие тесты — 0 путей | PASS |
| `tests/test_ENV01.py` — только +3 строки VIS-14 (+комментарий) | Дифф `8cb290a`: в блок VIS-14 добавлены 3 регулярки и обновлён комментарий; `^specs/VIS-14\.md$` уже была с `24470b6`; чужие строки не тронуты; `test_ENV01E_diff_within_whitelist` в Docker-регрессе зелёный | PASS |
| Регресс быстрого набора | Docker: `151 passed, 6 skipped, 3 deselected in 385.78s (0:06:25)`, `rc=0`; нативно: `env: lessons 24, slides 513`, `build_rc=0`; `design/tokens.json: OK`, `tokens_rc=0` | PASS |
| Отчёт тестера: каждый инвариант с кодом и логом | `reports/tester-VIS-14.md`: 10 тестов `test_VIS14.py`, ALL_PASS, логи (a)/(b)/(c), независимые проверки, расхождения 1–6 | PASS |

## Замечания (не блокируют PASS)

1. **START/окно по теме `VIS-14:`.** Буквальный дифф `24470b6..HEAD` включал бы чужие коммиты VIS-09d после спеки
   (`tests/test_VIS09d.py`, отчёты VIS-09d). Кодер отобрал только коммиты темы `VIS-14:` (плюс исключение чисто
   учётных), списки `ALLOWED_RX`/`FORBIDDEN_RX` не расширены; детектор синтетической истории и невакуумная проверка
   наличия чужих путей в `start..HEAD` это закрепляют. Соответствует строке 84 спеки («согласовать START/закрывающий,
   не ослаблять список»). Принято.
2. **Т.5 «+4 строки» → фактически +3.** Строка `^specs/VIS-14\.md$` уже добавлена `24470b6`; блок VIS-14 в
   `ALLOWED_RX` содержит ровно 4 регулярки, чужие строки не изменены. Не ослабление, принято.
3. **Тестер добавил 1 тест** (`test_vis122_detector_accounting_commit_with_non_accounting_path_is_red`) и невакуумную
   сверку чужих VIS-09d-путей. Инварианты не ослаблены, факты не менялись; `test_VIS14.py` — 10 тестов.
4. **Headless-проверки ENV-31 в Docker — skip** (5 skip, нет Chrome): структурный контроль `l04`/данных бандла и
   синтетическое правило в Docker зелёные; headless-часть (`.dup-note`, метка «эталон»), как и раньше, требует
   браузера. Ограничение среды, не ослабление проверки.
5. **Мелкое наблюдение к детектору `test_vis122_detector_extra_twin_and_pair_substitution_are_red`:** сравнение
   `extra != KNOWN_TWINS` тривиально истинно из-за другого slug (`l99`), т.е. само по себе не прогоняет боевое
   сравнение. Содержательная часть покрыта: `_mark_twin_figures` помечает синтетический лишний дубль, подмена пары
   снимает пометку, а боевое сравнение `marked == KNOWN_TWINS` проверяется в `test_ENV31.py` и
   `test_vis122_env31_guard_matches_fact`. Ослаблением не является.
6. **ENV-181:** в `tests/test_VIS14.py` и докстрингах изменённых тестов литерала числа слайдов нет (проверено
   поиском); `site/build_site.py` в `test_VIS14.py` только упомянут в запрещённых путях и докстринге, не
   запускается и не импортируется.

## Дословные логи

Docker (команда из постановки):
```
...............sssss................................................ [ 45%]
.s...................................................................... [ 91%]
.............                                                            [100%]
=========================== short test summary info ============================
SKIPPED [5] tests/test_ENV26.py:371: нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно
SKIPPED [1] tests/test_VIS08a.py:720: build.py --verify требует docker-образа
151 passed, 6 skipped, 3 deselected in 385.78s (0:06:25)
```
(`rc=0`, background job завершён с exit code 0.)

Нативно:
```
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 513
build_rc=0
design/tokens.json: OK
tokens_rc=0
```

Независимый пересчёт близнецов:
```
recomputed: {('l12', 'gen017'): ('gen015', 'above'), ('l15', 'gen013'): ('gen012', 'above'), ('l15', 'gen031'): ('gen030', 'above')}
marked: {('l12', 'gen017'): ('gen015', 'above'), ('l15', 'gen013'): ('gen012', 'above'), ('l15', 'gen031'): ('gen030', 'above')}
equal: True
l04 marked: [] l04 recomputed: []
```

Независимый разбор ссылок корпуса:
```
local img refs: 13
('01', 'assets/l01_bootstrap.png', True)
('02', 'assets/l02_evidence_pyramid.png', True)
('02', 'assets/l02_pregnancy_test.jpeg', True)
('02', 'assets/l02_power_n.png', True)
('02', 'assets/l02_peeking.png', True)
('04', 'assets/l04_bh.png', True)
('05', 'assets/l05_stratified.webp', True)
('05', 'assets/l05_poststrat.webp', True)
('05', 'assets/l05_cupac.webp', True)
('05', 'assets/l05_mlrate.png', True)
('06', 'assets/l06_rollout.gif', True)
('10', 'assets/l10_recursion.gif', True)
('14', 'assets/l14_thompson.gif', True)
gif: [('06', 'assets/l06_rollout.gif', True), ('10', 'assets/l10_recursion.gif', True), ('14', 'assets/l14_thompson.gif', True)]
01 l01_bootstrap ['l01_bootstrap-dark.gif', 'l01_bootstrap-dark.png', 'l01_bootstrap-light.gif', 'l01_bootstrap-light.png', 'l01_bootstrap.gif', 'l01_bootstrap.png']
  png light==src True dark!=light True
02 l02_power_n ['l02_power_n-dark.gif', 'l02_power_n-dark.png', 'l02_power_n-light.gif', 'l02_power_n-light.png', 'l02_power_n.gif', 'l02_power_n.png']
  png light==src True dark!=light True
02 l02_peeking ['l02_peeking-dark.gif', 'l02_peeking-dark.png', 'l02_peeking-light.gif', 'l02_peeking-light.png', 'l02_peeking.gif', 'l02_peeking.png']
  png light==src True dark!=light True
04 l04_bh ['l04_bh-dark.gif', 'l04_bh-dark.png', 'l04_bh-light.gif', 'l04_bh-light.png', 'l04_bh.gif', 'l04_bh.png']
  png light==src True dark!=light True
06 l06_rollout ['l06_rollout-dark.gif', 'l06_rollout-light.gif', 'l06_rollout.gif']
14 l14_thompson ['l14_thompson-dark.gif', 'l14_thompson-light.gif', 'l14_thompson.gif']
10 l10_recursion ['l10_recursion-dark.gif', 'l10_recursion-light.gif', 'l10_recursion.gif']
```

## Итог

Все критерии приёмки и инварианты VIS-120, VIS-121, VIS-122 выполнены; ожидания стражей не ослаблены,
пере-бейзлайн точен и подтверждён фактом на диске, детекторы красные на мутациях, границы соблюдены, регресс и
сборка зелёные. **Вердикт: PASS.**
