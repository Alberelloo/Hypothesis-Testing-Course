# Тест-отчёт VIS-14

**Задача:** VIS-14 (ре-бейзлайн стражей ENV-46, ENV-13, ENV-31 после VIS-08a; инварианты VIS-120, VIS-121, VIS-122) ·
**Спека:** `specs/VIS-14.md` · **Роль:** тестер (`tester-vis14`) · **Ветка:** `autonomous-merged` ·
**HEAD кодера:** `8cb290a` (родитель `96aad72`) · **База границ:** `24470b6` (первый коммит, добавивший `specs/VIS-14.md`) ·
**Дата:** 2026-12-20.
**Окружение:** Docker `course-tests:latest` — все pytest-прогоны; нативно `.venv-tests\Scripts\python.exe` (Python 3.13.3) —
только вспомогательные проверки без pytest (разбор ноутбуков/манифестов, sha256, вызовы помощников ENV-46/13/31, git,
одна сборка сайта в tmp-каталог). Ничего не устанавливалось, `--basetemp` не задавался, корпус и фигуры не перевыгонялись.

## Сводка

- **Инварианты VIS-120, VIS-121, VIS-122 — все PASS. Итог: ALL_PASS.**
- `tests/test_VIS14.py`: **10 тестов** (9 у кодера + 1 добавлен тестером —
  `test_vis122_detector_accounting_commit_with_non_accounting_path_is_red`); в прогоне (b) — **10 passed**.
- Прогон (a), Docker, дерево с правкой тестера: **151 passed, 6 skipped, 3 deselected in 383.86s (0:06:23)** (`rc=0`).
- Прогон (b), Docker, после коммита тестера: **29 passed, 5 skipped in 58.69s (0:00:58)** (`rc=0`).
- Нативно (c): `site/build_site.py` — **`env: lessons 24, slides 513`, `rc=0`**; `design/build_tokens.py --check` — **`design/tokens.json: OK`, `rc=0`**.
- Независимо подтверждено (нативно, без pytest):
  - локальных ссылок-картинок в корпусе **13** (уникальных `<img src>` / `![]()`); gif-ссылок ровно **3**:
    `06 assets/l06_rollout.gif` (`<img>`), `14 assets/l14_thompson.gif` (`<img>`), `10 assets/l10_recursion.gif` (`![…]`);
  - theme-кадров **7** = 3 gif + 4 PNG-кадра (`01 l01_bootstrap.png`, `02 l02_power_n.png`, `02 l02_peeking.png`,
    `04 l04_bh.png`, `06 l06_rollout.gif`, `14 l14_thompson.gif`, `10 l10_recursion.gif`); без пары — **6**
    (`l02_evidence_pyramid.png`, `l02_pregnancy_test.jpeg`, `l05_stratified.webp`, `l05_poststrat.webp`,
    `l05_cupac.webp`, `l05_mlrate.png`); полупар — **0**;
  - 7×3 gif-файлов на диске — **все** (отсутствующих 0), заголовки `GIF89a`; у всех 7 пар `light == исходник`
    и `dark != light` (4 PNG: `l01_bootstrap` sha256 `3b99972210fe…`, `l02_peeking` `00f5e8e7cfab…`,
    `l02_power_n` `9170b1c18138…`, `l04_bh` `c658c1fd052a…`);
  - сборка в tmp: `gif_ref_problems == []`, `theme_pair_problems == []`; theme-пар бандла ровно 7
    (3 gif + 4 PNG-кадра), множество совпадает с ожидаемым; `env83_problems == []`,
    счётчики `{'gif': 3, 'frame': 4, 'themed': 7, 'plain': 6}`;
  - независимый пересчёт близнецов по правилу `_mark_twin_figures` (по манифестам `figures/*/manifest.json` и данным
    бандла, отдельной реализацией) == пометки `twin_of` в бандле == `KNOWN_TWINS`:
    `{('l12','gen017'): ('gen015','above'), ('l15','gen013'): ('gen012','above'), ('l15','gen031'): ('gen030','above')}`;
    `NEAR_MISSES` — 5 записей; у `l04` дублей 0; `l04 c35` — interact (`status ok`, ось `m`, `default_index 4`),
    записи `figures` с `cell == 'c35'` нет;
  - `tests/test_ENV31.py` не содержит `c41`, `TUvTnG90daBO`, `wpgH-4J28ndK` и пары `('l04','c35')`;
  - `git log --reverse -- specs/VIS-14.md` первым даёт `24470b6`; `git show --stat 8cb290a` — ровно 7 файлов,
    все ⊆ разрешённых спекой; `tests/test_ENV01.py` в `8cb290a` — +3 регулярки (`test_VIS14`, отчёты VIS-14, циклы VIS-14)
    и обновлённый комментарий блока VIS-14 (строка `^specs/VIS-14\.md$` уже была с `24470b6`).

## По инвариантам

### VIS-120: ENV-46 зелёный по факту + детектор

Код: `tests/test_ENV46.py` — `GIFS` (7 файлов на диске, стр. 45–46), `GIF_REFS` (3, стр. 48), `FRAME_REFS` (4, стр. 50);
`gif_refs_of` (81–91), `gif_ref_problems` (94–123), `_theme_expected_pairs` (126–133), `bundle_theme_pairs` (136–146),
`theme_pair_problems` (149–189); ENV-91 (234–240), ENV-95 (289–296). Чистые функции — через них работают детекторы VIS-120.

| Что проверено | Код | Вердикт |
|---|---|---|
| `GIFS` — 7 (не сокращён); ENV-92/93/94/96 не тронуты (дифф `8cb290a`: тела ENV-92/93/94/96 отсутствуют) | `test_ENV46.py:45-46,243-317` | PASS |
| ENV-91: `data:image/gif` нет; 3 `GIF_REFS` — по одной ссылке в своём занятии, файл существует, `GIF87a/GIF89a`; множество всех gif-ссылок корпуса точно = 3; лишняя ссылка — проблема | `test_ENV46.py:94-123,234-240`; факт: `gif_ref_problems == []` | PASS |
| ENV-95: все 7 theme-пар бандла (3 gif + 4 PNG-кадра), `cell.media[ref] == {light, dark}` (ровно ключи), путь = `asset_base + <stem>-<theme><suffix>`, файлы бандла байт-в-байт = файлам пары в занятии, `ref in cell['source']`, точное множество | `test_ENV46.py:149-189,289-296`; факт: `theme_pair_problems == []`, 7 пар | PASS |
| 4 PNG-кадра: light == исходник, dark != light; 7×3 gif-файлов на диске | `test_VIS14.py:154-181`; факт нативно | PASS |
| Детектор возврата gif в л01/л02/л04: in-memory `<img src="assets/<frame>.gif">` в первую markdown-ячейку; помощник даёт проблему с именем gif; после восстановления — чисто | `test_VIS14.py:184-198` | PASS |
| ENV-45-подобных ослаблений нет: старые проверки 7 файлов сохранены в ENV-92/93/94/96; ENV-95 расширен с gif на все theme-пары | дифф `8cb290a` | PASS |

### VIS-121: ENV-13/ENV-83 зелёный по факту + детекторы

Код: `tests/test_ENV13.py` — `THEMED_REFS`/`PLAIN_REFS`/`THEME_COUNTS` (48–66), чистая `env83_problems` (166–224),
тест ENV-83 (227–235); детекторы — `tests/test_VIS14.py:215-259`. ENV-81/82/84–87 в диффе не менялись
(изменены только докстринг/константы/ENV-83; ENV-81 — 131–145, ENV-82 — 148–161, ENV-84 — 240–265,
ENV-85 — 270–359, ENV-86 — 362–377, ENV-87 — 380–400).

| Что проверено | Код | Вердикт |
|---|---|---|
| 7 темизируемых (3 gif + 4 PNG-кадра): `pair == {light, dark}`, пути с сохранением расширения, бандл байт-в-байт = исходникам занятия, `-light` == исходник, `-dark` != `-light` | `test_ENV13.py:166-224,227-235`; факт: `env83_problems == []`, счётчики 3/4/7/6 | PASS |
| 6 нетематических — `pair is None`; появление пары — проблема; неизвестная картинка — проблема | `test_ENV13.py:216-221`; факт: 6 | PASS |
| Проверка `l10_recursion-light.gif == l10_recursion.gif` сохранена | `test_ENV13.py:234-235` | PASS |
| Детекторы: пара убрана из `media` (in-memory) → проблема; `-dark.png` удалён в копии бандла → проблема; подменены байты `-light.png` в копии бандла → проблема (`не равен исходнику`); после восстановления — чисто | `test_VIS14.py:215-252` | PASS |
| Полупара не подхватывается: `env._themed_pair` при только `-light` → `None` | `test_VIS14.py:254-259`; синтетика ENV-85 (`test_ENV13.py:297-345`) зелёная | PASS |
| `gifs >= 1` заменено точными 3/4/7/6; `l10` покрыт общим правилом | `test_ENV13.py:187,233` | PASS |

### VIS-122: ENV-31 зелёный по факту + детекторы + границы

Код: `tests/test_ENV31.py` — `KNOWN_TWINS` (46–50), `NEAR_MISSES` (52–53), `INTERACT_NO_TWINS = "l04"` (55);
тест (а)/(д) (171–210), headless-параметр (401–415) с проверкой `l04`: interact есть, дублей 0.
`tests/test_VIS14.py` — факт (264–304), детекторы (306–334), границы/история (339–585).

| Что проверено | Код | Вердикт |
|---|---|---|
| `KNOWN_TWINS` == 3 фактам (`l12 gen017`, `l15 gen013`, `l15 gen031`); `NEAR_MISSES` == 5 фактам; без `l02 c41`, `l04 TUvTnG90daBO`, `wpgH-4J28ndK`; `('l04','c35')` нет в обоих списках | `test_ENV31.py:46-55`; `test_VIS14.py:264-275`; проверка строк файла | PASS |
| `marked == KNOWN_TWINS`; независимый пересчёт == `KNOWN_TWINS` (нативно — отдельной реализацией); у занятий с interact пересчёт == пометки, у остальных — пусто | `test_ENV31.py:171-194`; `test_VIS14.py:276-295` | PASS |
| `l12 gen017`: печать (`stream == 1`) и `twin_of` сохранены; `twin_of` не на карточке interact `gen015`; `GEN017`/`stream`-проверка не ослаблена | `test_ENV31.py:197-204` | PASS |
| `l04 c35` — interact (ось `m`), не фигура в манифесте; дублей у `l04` 0 | `test_ENV31.py:205-210`; `test_VIS14.py:296-303` | PASS |
| Детектор лишнего байт-равного статика: `_mark_twin_figures` помечает синтетическую пару, `_marked`/`_expected_twins` дают `{('twin','a-light.svg'): ('w','below')}`, лишнее ≠ `KNOWN_TWINS`; подмена sha светлой версии снимает близнеца (`[]`, `{}`, ≠ `KNOWN_TWINS`) | `test_VIS14.py:306-334` | PASS |
| Границы: `START == 24470b6` (первый коммит `specs/VIS-14.md`), окно `start..<закрывающий>` — только коммиты темы `VIS-14:` без чисто учётных; чужие VIS-09d в дифф задачи не входят; пути задачи ⊆ разрешённых, «Не входит» — пусто; обязательные 7 путей входят | `test_VIS14.py:388-463` | PASS |
| Детектор списков: разрешённые пути проходят, `env/figures/design/site/ADR/бэклог/PROGRESS/ноутбуки/другие спеки/чужие тесты и отчёты` — forbidden | `test_VIS14.py:466-490` | PASS |
| Детектор синтетической истории: чужой коммит после спеки (VIS-09d) не входит; правка после закрывающего не входит; чисто учётный коммит задачи не входит; запрещённый путь внутри коммита задачи ловится (`in_forbidden == ['env/build.py']`) | `test_VIS14.py:516-550` | PASS |
| Детектор «учётный коммит с не-учётным путём» (добавлен тестером): коммит темы `VIS-14:` с `IMPROVEMENT-BACKLOG.md` + `env/build.py` **не** исключается, `in_forbidden` = `{IMPROVEMENT-BACKLOG.md, env/build.py}`; чисто учётный коммит (`backlog + PROGRESS`) исключён; правка после закрывающего не входит | `test_VIS14.py:552-585` | PASS |
| Независимый пересчёт совпадает с `KNOWN_TWINS` и пометками бандла (нативно): 3 пары, `l04` — 0 дублей | вне pytest | PASS |

## Границы

`git show --stat 8cb290a` — **7 файлов**: `reports/coder-VIS-14.md`, `tests/README.md`, `tests/test_ENV01.py`,
`tests/test_ENV13.py`, `tests/test_ENV31.py`, `tests/test_ENV46.py`, `tests/test_VIS14.py` — все ⊆ «Разрешённые пути»
`specs/VIS-14.md`. Ноутбуки, `figures/**`, `env/**`, `design/**`, `course_viz/**`, `site/**`, `specs/**` (кроме VIS-14),
ADR, `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`, `tests/test_VIS09d.py`, `tests/test_VIS13.py`, `tests/test_VIS08a.py`,
`tests/test_ENV58.py` — не в диффе (0 путей). `tests/test_ENV01.py` — только блок VIS-14: `+3` регулярки
(`tests/test_VIS14.py`, `reports/(coder|tester|reviewer)-VIS-14.md`, `reports/cycles/VIS-14-.*.json`) и обновлённый
комментарий; `^specs/VIS-14\.md$` уже была; чужие строки (включая VIS-09d) не изменены. Коммит тестера:
`tests/test_VIS14.py`, `tests/README.md`, `reports/tester-VIS-14.md` — все разрешены. Untracked `research/` — чужой,
не трогался; параллельная VIS-09d (`5882e34`, `65a931a` и её чужие файлы) — не трогалась и в дифф VIS-14 не входит.

## Прогоны

Утечки `python -m http.server 8010` перед прогонами проверены (`Get-CimInstance Win32_Process`, фильтр по
`CommandLine`, исключая свой PID и оболочки): процессов с 8010 нет; на 8765 виден только чужой сервер (не трогался).

### (a) Целевой блок, Docker, дерево с правкой тестера (до коммита тестера)

Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_ENV46.py tests/test_ENV13.py tests/test_ENV31.py tests/test_VIS14.py tests/test_ENV01.py tests/test_VIS08a.py tests/test_VIS13.py tests/test_ENV58.py tests/test_ENV09.py tests/test_ENV21.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis14-t-a.log`; дословные последние строки:
```
SKIPPED [5] tests/test_ENV26.py:371: нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно
SKIPPED [1] tests/test_VIS08a.py:720: build.py --verify требует docker-образа
151 passed, 6 skipped, 3 deselected in 383.86s (0:06:23)
```
(`rc=0`; 3 deselected — slow-тесты, не гонялись; headless-проверки ENV-31/браузеры — skip в контейнере без Chrome;
`tests/test_VIS14.py` в этом дереве — 10 passed, отдельный прогон `-q tests/test_VIS14.py`: `10 passed in 52.42s`.)

### (b) После коммита тестера, Docker, чистое дерево

Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_ENV46.py tests/test_ENV13.py tests/test_ENV31.py tests/test_VIS14.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis14-t-b.log`; дословные последние строки:
```
SKIPPED [5] tests/test_ENV26.py:371: нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно
29 passed, 5 skipped in 58.69s
```
(`rc=0`; дерево чистое — только untracked `research/`; в составе `tests/test_VIS14.py` — 10 passed, `test_ENV31.py`
headless — 5 skip. После коммита дополнительно `tests/test_ENV01.py -q -m "not slow"`:
`25 passed in 80.86s`, `rc=0`, лог `С:\Users\Ivano\AppData\Local\Temp\vis14-t-env01-post.log`. На финальном
закоммиченном дереве (после правки только отчёта) граничные/детекторы VIS-122 и `test_ENV01E_diff_within_whitelist`
прогнаны ещё раз: `5 passed in 14.92s`, `rc=0`, лог `vis14-t-final-boundary.log`.)

### (c) Нативные проверки после Docker

Команда:
```
$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe site\build_site.py
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis14-t-c-build.log`; дословно:
```
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 513
```
Команда:
```
.venv-tests\Scripts\python.exe design\build_tokens.py --check
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis14-t-c-tokens.log`; дословно:
```
design/tokens.json: OK
```

## Расхождения с кодером / спекой

1. **START и чужие коммиты VIS-09d (расхождение 1 кодера подтверждено).** Спека (`specs/VIS-14.md:54,84`) называет
   START «коммит спеки `specs/VIS-14.md` (после закрытия VIS-09d)». Факт: спека добавлена `24470b6`, после него
   историю продолжили чужие коммиты VIS-09d (`6ec86c1`, `5e71809`, `713c5dc`, `96aad72`, а в ходе работы — ещё
   `5882e34`, `65a931a`). Буквальный дифф `24470b6..<закрывающий>` включил бы пути из «Не входит». Решение кодера
   (согласовано строкой 84 спеки): в дифф задачи входят только коммиты темы `VIS-14:` (плюс исключение чисто учётных
   `IMPROVEMENT-BACKLOG.md`/`docs/PROGRESS.md`); `ALLOWED_RX`/`FORBIDDEN_RX` не расширены, START = `24470b6`.
   Тест `test_vis122_boundary_task_diff_within_allowed` закрепляет это и проверяет, что чужие файлы VIS-09d реально
   есть в `start..HEAD`, но не в диффе задачи; детектор синтетической истории — то же на синтетике. Ослабления нет.
2. **Т.5 «+4 строки» — фактически +3 новых регулярки.** Строка `r"^specs/VIS-14\.md$"` уже была в HEAD (`24470b6`),
   кодер добавил 3 регулярки и обновил комментарий блока VIS-14; блок VIS-14 в `ALLOWED_RX` — ровно 4 регулярки
   (стр. 1067–1071 `tests/test_ENV01.py`), чужие строки не тронуты. Не ослабление.
3. **Детекторы VIS-121 и проверка `-light == исходник`.** В `env83_problems` сверка `-light`/`-dark` с парой идёт по
   исходникам занятия (`ROOT / entry['folder']`), а детектор подмены байтов мутирует копию бандла — срабатывает ветка
   «файл бандла light не равен исходнику», и тест требует подстроку `не равен исходнику`. Это красный детектор
   подмены; отдельно факты `-light == исходник` и `-dark != -light` подтверждены нативно по всем 7 картинкам.
   Дыры/ослабления не найдено.
4. **Тестер добавил 1 тест** — `test_vis122_detector_accounting_commit_with_non_accounting_path_is_red`
   (учётный коммит задачи с не-учётным путём не исключается и краснеет) и сделал проверку чужих VIS-09d-путей
   невакуумной (`assert rel in foreign`). Инварианты не ослаблены, факты не менялись. `tests/test_VIS14.py` — 10 тестов.
5. **Нарушений инвариантов VIS-120/121/122 не найдено.** Ре-бейзлайн не ослабил проверки: `GIFS` = 7, ENV-92/93/94/96
   не тронуты, ENV-95 проверяет все 7 theme-пар точным множеством и байт-в-байт, ENV-83 обобщён на PNG-кадры и
   проверяет точные счётчики/пары/байты, ENV-31 сохраняет `marked == KNOWN_TWINS`, независимый `_expected_twins`,
   `NEAR_MISSES`, п. (д); удалены только проверки удалённых по VIS-08a ячеек (`l02 c41`, `l04 TUvTnG90daBO`).
6. **Headless-часть ENV-31** (пометка `.dup-note`, метка «эталон» в браузере) в Docker-прогонах — skip (нет Chrome);
   структурно `l04`-контроль и данные бандла проверены в (a)/(b), логика правила — синтетикой `test_ENV31.py`.

## Изменения тестера

| Файл | Изменение |
|---|---|
| `tests/test_VIS14.py` | +1 тест `test_vis122_detector_accounting_commit_with_non_accounting_path_is_red` (учётный коммит с не-учётным путём не исключается — forbidden-пути ловятся; чисто учётный исключён); в граничном тесте добавлено `assert rel in foreign` (чужие пути VIS-09d реально есть в `start..HEAD`, но не в диффе задачи). Итог: 10 тестов. |
| `tests/README.md` | в строку истории VIS-14 добавлена фраза о детекторе тестера и 10 тестах `test_VIS14.py`. |
| `reports/tester-VIS-14.md` | этот отчёт. |

`tests/test_ENV46.py`, `tests/test_ENV13.py`, `tests/test_ENV31.py`, `tests/test_ENV01.py`, `tests/test_VIS09d.py`,
`tests/test_VIS13.py`, `tests/test_ENV58.py`, `specs/**`, ноутбуки, `figures/**`, `env/**`, `design/**`, ADR, бэклог,
`docs/PROGRESS.md`, `research/` — не правились.

## Итог

**ALL_PASS.** VIS-120 — ENV-46 зелёный по факту (3 gif-ссылки, 7×3 gif, 4 PNG-кадра, ENV-95 на 7 theme-парах), детектор
возврата gif красный; VIS-121 — ENV-13/ENV-83 зелёный (7 темизируемых = 3 gif + 4 PNG-кадра, 6 без пары, точные
счётчики, байт-в-байт), детекторы красные, полупара не подхватывается; VIS-122 — ENV-31 зелёный (`KNOWN_TWINS` == 3,
`NEAR_MISSES` == 5, без удалённых id и `('l04','c35')`, `l04` — interact без дублей, независимый пересчёт ==
`KNOWN_TWINS`), детекторы и границы START..`<закрывающий>` с чужими VIS-09d закреплены. Все прогоны зелёные;
провалов нет.
