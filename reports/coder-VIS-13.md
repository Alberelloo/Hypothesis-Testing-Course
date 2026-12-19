# Отчёт кодера — VIS-13: ре-бейзлайн стражей ENV-58 и VIS-09c после VIS-08a

**Задача:** VIS-13 (спека `specs/VIS-13.md`, Т.1–Т.5 и уточнение формана Т.6; инварианты VIS-105…VIS-108).
**База:** `1953ff6` (коммит спеки), ветка `autonomous-merged`. **Статус:** Т.1–Т.6 выполнены в границах спеки.
Круг 1: ре-бейзлайн ENV-58/VIS-09c, `tests/test_VIS13.py` (VIS-105…VIS-107); 5 из 6 целевых тестов зелёные,
`test_inv_58_2_manifest_matches_notebook_and_files` был красный из-за расхождения факта со спекой (Т.6).
Круг 2 (уточнение формана Т.6): удалены 16 осиротевших tracked-файлов `figures/l02|l04`, ENV-58-2 зелёный
(проверка `not glob("c101-*.svg")` сохранена), добавлен VIS-108, VIS-107 разрешает только удаления сирот;
целевой Docker-блок круга 2 — `153 passed, 1 skipped, 25 deselected`, exit=0. Нативные сборка сайта и
`design/build_tokens.py --check` — rc 0. Коммиты: круг 1 — `b2af1ff` (до amend с отчётом), круг 2 —
`VIS-13: круг 2 — удалены 16 осиротевших файлов figures/l02|l04; VIS-108; VIS-107` (этот отчёт и уточнение
спеки включены amend-ом).

## Что сделано по пунктам спеки

| Пункт | Файл:строка | Что |
|---|---|---|
| **Т.1** | `tests/test_ENV58.py:81` | `OLD_CELLS` 14 → 13: убран `c41`, `c77` → `c76`, `c101` → `c100` (комментарий — T.3 VIS-08a сняла дубль c41). |
| **Т.1** | `tests/test_ENV58.py:85-86` | `C101_SHA256` → `C100_SHA256`: light `89fc273c3e4e0f27b67c1db99811313735ade58330e75e33464f85bfbec79966`, dark `74a56d5ea20219904f7c8227c92169cd8595e8be5d0e9e112805e06494c0f8dd` (значения — записи `c100` из `figures/l02/manifest.json`; комментарий — T.6 VIS-08a перекрасила FWER-ячейку). |
| **Т.1** | `tests/test_ENV58.py:91-98` | `ILLUSTRATIONS` (base64-перечень) → `{}` (T.5 VIS-08a: base64 → assets; в markdown л02 0 base64); вместо него `ILLUSTRATION_FILES`: `#6` → `assets/l02_evidence_pyramid.png`, `EKCHvEqVdW_c` → `assets/l02_pregnancy_test.jpeg`; GIF-кадры `l02_power_n.png`/`l02_peeking.png` — вне ENV-178 (комментарий), `RASTER_FILE_ITEM` в л02 не переносился. |
| **Т.1** | `tests/test_ENV58.py:121-136` | `base64_image_errors` — прежний детектор, перечень пуст ⇒ любая base64-вставка в любой markdown-ячейке л02 — ошибка (ужесточение, не ослабление); докстринг обновлён. |
| **Т.1** | `tests/test_ENV58.py:139-155` | Новый `illustration_file_errors(nb, base_dir=None)`: каждая из двух иллюстраций — файл `assets/` существует и упомянута в своей ячейке (`#<индекс>`/id); без sha-payload. |
| **Т.1** | `tests/test_ENV58.py:158-172` | `test_inv_178_l02_markdown_has_no_base64_images`: `base64_image_errors == []` + `illustration_file_errors == []` + прямые ссылки на оба файла в `#6`/`EKCHvEqVdW_c`; прежние проверки якорных ячеек сохранены. |
| **Т.1** | `tests/test_ENV58.py:174-237` | `test_inv_178_detector_returned_picture_is_red`: возврат `![](data:image/png;base64,…)`/`<img src="data:…">` в `BkqrvZre9LbJ`, `W_q-Fxdq-JWW` и base64 в ячейке иллюстрации — красные; кейсы «подмена/удаление base64-иллюстрации» заменены на «удаление/переименование файла иллюстрации» (копия `assets/` без jpeg; переименованная ссылка); нетронутая копия зелёная. |
| **Т.1** | `tests/test_ENV58.py:240-256` | `test_inv_58_2_manifest_matches_notebook_and_files`: 13 ячеек/16 пар, `by_cell["c100"]`, имена `c100-light.svg`/`c100-dark.svg`, sha `C100_SHA256`, `not glob("c101-*.svg")`; `notebook_sha256` и побайтная сверка файлов не тронуты. |
| **Т.2** | `tests/test_VIS09c.py:24-27`, `:37-39` | Докстринги модуля: c101 (l02) → c100; totals 207/35/23/1252 → 203/35/23/1244; VIS-82 — `c15/c18/c100`. |
| **Т.2** | `tests/test_VIS09c.py:80-81` | `C101_LIGHT`/`C101_DARK` → `C100_LIGHT`/`C100_DARK` с новыми sha (файлы `c100-{light,dark}.svg`). |
| **Т.2** | `tests/test_VIS09c.py:84` | `REPORT_TOTALS`: `static_figures` 207 → 203, `svg_files` 1252 → 1244; `interact_sets` 35, `lessons_with_figures` 23 без изменений. |
| **Т.2** | `tests/test_VIS09c.py:86-88` | Устаревший комментарий источника 115 520: `c41/v3-02-sample-size` → вывод позиционной ячейки `c40` (л02; факт подтверждён: outputs `#40` печатают «Нужно 115 520 пользователей»). |
| **Т.2** | `tests/test_VIS09c.py:753`, `:757` | `_figure_identity_problems`: докстринг и refs `{'l02': {'c100': (C100_LIGHT, C100_DARK)}, …}`. |
| **Т.2** | `tests/test_VIS09c.py:776`, `:792` | Докстринг VIS-79 — c100; `report['lessons']['l02']['static_figures'] == 19` → `== 18` (interact_sets == 2 прежний). |
| **Т.2** | `tests/test_VIS09c.py:809` | Детектор VIS-79: `cell = 'c100' if slug == 'l02' else 'gen026'`. |
| **Т.2** | `tests/test_VIS09c.py:1067`, `:1090`, `:1094` | VIS-82: докстринг/комментарий/кортеж `('c15', 'c18', 'c100')`. `GEN026_*` (l16) и `TOOL_SHA` не менялись; VIS-80/83/99, `_task_paths`/заморозка VIS-79 (`ROUND2_CLOSING`) не тронуты; `VIS-81`-список с `figures/l02/c101-light.svg` (замороженный дифф VIS-09c) оставлен как есть. |
| **Т.3** | `tests/test_VIS13.py` (новый, 586 строк) | **VIS-105** (`test_vis105_env58_guard_matches_fact` :237; детекторы base64 :254 и файла иллюстрации :273): base64 в markdown л02 = 0; файлы иллюстраций на месте и в своих ячейках; `C100_SHA256` теста ENV-58 = sha256 файлов `c100`; `OLD_CELLS` ⊆ манифесту (13, без c41/c77/c101, с c76/c100), пар 16. **VIS-106** (`test_vis106_vis09c_guard_matches_fact` :335; детекторы sha/totals/static/c101 :366; неизменность VIS-80/83 :394 и VIS-99 :417): `C100_*` = sha файлов c100; totals `{203, 35, 23, 1244}`; `l02.static_figures == 18`; VIS-82 → c100; VIS-79 refs/детектор — c100; детекторы подмены красные; VIS-80/83 не правятся относительно `1953ff6`; VIS-99 в `test_VIS08a.py` не правлен. **VIS-107** (`test_vis107_boundary_task_diff_within_allowed` :488; детекторы списков :511 и синтетической истории :561): дифф `START..<закрывающий>` ⊆ «Разрешённые пути», путей из «Не входит» нет; обязательные правки (ENV-58, VIS-09c, VIS-13, ENV01, README) входят. Литерала `slides <число>` в файле нет; `site/build_site.py` не импортируется и не исполняется. |
| **Т.4** | `tests/test_ENV01.py:1055-1060` | В `ALLOWED_RX` +4 строки: `^specs/VIS-13\.md$` (уже была — не дублировалась), `^tests/test_VIS13\.py$`, `^reports/(coder\|tester\|reviewer)-VIS-13\.md$`, `^reports/cycles/VIS-13-.*\.json$`; `^tests/test_ENV58\.py$` (856) и `^tests/test_VIS09c\.py$` (1033) уже покрыты — не дублировались; комментарий обновлён. |
| **Т.5** | `tests/README.md:471-472` | Запись про `tests/test_VIS13.py` и «История правок: VIS-13» (ENV-58 base64→ноль, c41 снят, c100/c76; VIS-09c totals 203/1244, `static_figures` l02 18, VIS-79/82 c100). |
| **Отчёт** | `reports/coder-VIS-13.md` | Этот файл. |

Файлы коммита реализации (numstat до amend с отчётом): `tests/README.md` +2/−0, `tests/test_ENV01.py` +5/−2,
`tests/test_ENV58.py` +76/−37, `tests/test_VIS09c.py` +16/−15, `tests/test_VIS13.py` +586/−0 (новый).
Других путей нет; ноутбуки, `figures/**`, `env/**`, `design/**`, `course_viz/**`, `site/**`, ADR, `specs/**`,
бэклог/PROGRESS и прочие тесты не правились.

## Проверки (числа — вывод команд; Docker, образ `course-tests:latest`)

| Что | Команда | Результат (дословно) |
|---|---|---|
| Утечки `python -m http.server 8010` | `Get-CimInstance Win32_Process`, фильтр по `CommandLine` (исключены свой PID и оболочки) | пусто — процессов нет; 8765 не трогал |
| Полный блок задания | `docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_ENV58.py tests/test_VIS09c.py tests/test_VIS13.py tests/test_ENV01.py tests/test_VIS08a.py tests/test_VIS09b.py tests/test_AI_core_untouched.py -q -m "not slow" -p no:cacheprovider -rfEs` → `%TEMP%\vis13-suite.log` | последние строки: `FAILED tests/test_ENV58.py::test_inv_58_2_manifest_matches_notebook_and_files` / `FAILED tests/test_VIS13.py::test_vis107_boundary_task_diff_within_allowed - A...` / `SKIPPED [1] tests/test_VIS08a.py:720: build.py --verify требует docker-образа` / `SKIPPED [6] tests/test_VIS09b.py:1617: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена` / `2 failed, 203 passed, 7 skipped in 1358.14s (0:22:38)` / `exit=1`. Второй красный — баг самого теста VIS-107 (сравнение короткого `1953ff6` с полным hash); исправлен (см. ниже). |
| Точечный прогон после исправления VIS-107 | `docker run … python -m pytest tests/test_VIS13.py tests/test_ENV01.py::test_ENV01E_diff_within_whitelist tests/test_ENV58.py::test_inv_178_l02_markdown_has_no_base64_images tests/test_ENV58.py::test_inv_178_detector_returned_picture_is_red tests/test_ENV58.py::test_inv_58_2_manifest_matches_notebook_and_files -q -m "not slow" -p no:cacheprovider -rfE` → `%TEMP%\vis13-targeted.log` | последние строки: `FAILED tests/test_ENV58.py::test_inv_58_2_manifest_matches_notebook_and_files` / `1 failed, 13 passed in 17.19s` / `exit=1`; единственный красный — расхождение п. 1 ниже (`AssertionError: устаревшие c101-*.svg (та же фигура, прежняя позиция) не удалены`, на диске `figures/l02/c101-dark.svg`, `c101-light.svg`). |
| Сборка сайта (нативно, после Docker) | `$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe site\build_site.py` | последние строки: `bank pages: 9` / `env: lessons 24, slides 513` / `build_rc=0` |
| Токены (нативно) | `.venv-tests\Scripts\python.exe design\build_tokens.py --check` | `design/tokens.json: OK` / `tokens_rc=0` |
| 6 целевых тестов критерия 1 | из полного блока | `test_inv_178_l02_markdown_has_no_base64_images`, `test_inv_178_detector_returned_picture_is_red`, `test_inv_vis79_figures_rebuilt_bytes_unchanged`, `test_inv_79_detector_changed_svg_or_tool_sha_caught`, `test_inv_vis82_hero_requires_svg_font_at_least_n` — зелёные; `test_inv_58_2_manifest_matches_notebook_and_files` — красный (п. 1 «Расхождения»). |

## Подтверждение «не ослаблено»

- **ENV-178** — перечень base64-иллюстраций сужен до ∅ (было 2 исключения) ⇒ проверка ужесточена; сам детектор
  `base64_image_errors` и его красные кейсы сохранены; добавлены проверки файлов иллюстраций и детектор их
  удаления/переименования. Ни один `assert` не удалён.
- **ENV-58-2** — `== 17` → `== 16`, `== 14` ячеек → `== 13`, эталон sha переведён на `c100`; точные равенства
  (`==`, не `>=`), побайтная сверка файлов манифеста и `notebook_sha256` не тронуты.
- **VIS-79 / VIS-82** — только новые sha/идентификатор позиционной фигуры и totals (точные `==`); детекторы
  подмены sha/tool_sha, `_figure_file_problems`, `_task_paths`/заморозка VIS-79, VIS-80/83/99 не менялись
  (подтверждено `tests/test_VIS13.py::test_vis106_vis80_vis83_not_weakened` и `::test_vis106_vis99_not_weakened`).
- **VIS-13** — новый файл: 10 тестов (VIS-105 ×3, VIS-106 ×4, VIS-107 ×3) с детекторами; `==`/`not in` прежние.

## Расхождения со спекой

1. **Т.1, `not glob("c101-*.svg")` — факт на диске расходится со спекой.** Спека: после ре-бейзлайна
   `test_inv_58_2_manifest_matches_notebook_and_files` зелёный с проверкой `not glob("c101-*.svg")` («устаревшие
   c101-*.svg не удалены»). Факт HEAD `1953ff6`: в `figures/l02/` лежат `c101-light.svg`/`c101-dark.svg`
   (sha `e575a4ca…`/`a822d462…` — прежний эталон), а также `c41-{light,dark}.svg` и `c77-{light,dark}.svg`;
   все шесть — tracked в git, в манифесте `figures/l02/manifest.json` их нет (там `c100` и `c76`). VIS-08a
   (9cd68b7) перевыгнала л02 и обновила манифест, но осиротевшие файлы не удалила (её спек `specs/VIS-08.md`
   требовал «их фигур нет в манифестах», а не на диске). Я **не подгонял**: проверку не ослабил, файлы
   `figures/**` не удалял (вне границ VIS-13). Следствие: критерий приёмки 1 спеки по этому одному тесту не
   выполнялся, пока файлы не удалены. **Закрыто уточнением формана (Т.6, круг 2, 2026-12-19):** удалены все
   16 сирот `figures/l02|l04` (`git rm`); `test_inv_58_2_manifest_matches_notebook_and_files` зелёный
   (проверка `not glob("c101-*.svg")` сохранена); см. раздел «Круг 2».
2. **Мелочь (исправлено в ходе работы):** в первом полном прогоне `test_vis107_boundary_task_diff_within_allowed`
   краснел из-за моей же ошибки — сравнивал короткий hash `1953ff6` с полным, который возвращает `git log`.
   Исправлено на `rev-parse`: точечный прогон — `13 passed, 1 failed` (единственный красный — п. 1).

## Для формана и тестера (вне границ кодера)

- `test_ENV01.py::test_ENV01E_diff_within_whitelist` зелёный (точечный прогон); `tests/README.md`,
  `reports/coder|tester|reviewer-VIS-13.md`, `reports/cycles/VIS-13-*.json` покрыты строками `ALLOWED_RX`.
- `docs/PROGRESS.md`, статус VIS-13 в `IMPROVEMENT-BACKLOG.md` — форман после PASS.
- Полный быстрый набор (критерий 5) — за тестером; кодер запускал только блок задания.

## Круг 2 (уточнение формана, 2026-12-19): осиротевшие файлы `figures/l02|l04`

**Статус:** Т.6 выполнен; VIS-107 дополнен (в `figures/**` разрешены только удаления 16 сирот), добавлен
VIS-108; целевой Docker-блок круга 2 зелёный: `153 passed, 1 skipped, 25 deselected in 206.21s`, exit=0.
Коммит круга 2 — `VIS-13: круг 2 — удалены 16 осиротевших файлов figures/l02|l04; VIS-108; VIS-107`
(в него включены уточнение спеки, внесённое форманом в `specs/VIS-13.md`, запись в `tests/README.md` и этот
отчёт — amend-ом).

### Что сделано

| Пункт | Файл | Что |
|---|---|---|
| **Т.6** | `figures/l02/*`, `figures/l04/*` | `git rm` 16 осиротевших tracked-файлов: `figures/l02/c101-{light,dark}.svg`, `c41-{light,dark}.svg`, `c77-{light,dark}.svg` (6) и `figures/l04/TUvTnG90daBO-{light,dark}.svg`, `c35-{light,dark}.svg`, `c51-{light,dark}.svg`, `c78-{light,dark}.svg`, `wpgH-4J28ndK-{light,dark}.svg` (10). Только удаление: манифесты, `reports/viz-figures.json`, `preview.html` не менялись. `test_inv_58_2_manifest_matches_notebook_and_files` зелёный (проверка `not glob("c101-*.svg")` сохранена). |
| **VIS-107** | `tests/test_VIS13.py` | `ORPHAN_FILES` (16 путей); `ALLOWED_RX` +2 шаблона удаления `figures/l02/(c41\|c77\|c101)-(light\|dark)\.svg` и `figures/l04/(TUvTnG90daBO\|c35\|c51\|c78\|wpgH-4J28ndK)-(light\|dark)\.svg`; `_diff_status` (`git diff --name-status --no-renames`); `in_forbidden_changes`/`figures_change_problems`: удаление ровно 16 сирот разрешено, любое добавление/изменение в `figures/**` и удаление иного файла figures — красное; `_closing_commit` — последний коммит, меняющий `tests/test_VIS13.py` (круг 2 входит в дифф задачи); граничный тест требует наличия всех 16 удалений в диффе; детекторы списков и синтетической истории дополнены (D сироты — ок, A/M — красные). |
| **VIS-108** | `tests/test_VIS13.py` | `_manifest_mentioned_files` (пары статичных фигур light/dark + кадры/ref interact: `files.light/dark` и `plotly`); `orphan_problems(FIG)`: в 24 `figures/<slug>/` (`l01…l17`, `p1…p7`) нет файлов, не упомянутых в `manifest.json` (служебные `manifest.json`, `numbers.md`, `run-outputs.json`; обход рекурсивный, включая `interact/`); тесты `test_vis108_no_orphan_figures` (факт: сирот 0) и `test_vis108_detector_orphan_in_copy_is_red` (копия 24 манифестов зелёная; сирота в корне и в `interact/` — красная; копия без манифеста — красная). |
| **README** | `tests/README.md` | Записи VIS-13 дополнены кругом 2 (удаление 16 сирот, VIS-108, уточнение VIS-107); `specs/VIS-13.md` — уточнение формана (не правил, включил в коммит). |

Numstat коммита круга 2 (до amend с отчётом): `tests/test_VIS13.py` +211/−25, `tests/README.md` +2/−2,
`specs/VIS-13.md` +13/−0, 16 удалённых SVG — 0 добавлений / −11 568 строк (файлы удалены целиком).
Других путей нет (`env/**`, ноутбуки, манифесты, `reports/viz-figures.json`, ADR, бэклог/PROGRESS не тронуты).

### Проверки круга 2 (Docker, образ `course-tests:latest`)

| Что | Команда | Результат (дословно) |
|---|---|---|
| Утечки `python -m http.server 8010` | `Get-CimInstance Win32_Process`, фильтр по `CommandLine` (исключены свой PID и оболочки) | пусто — процессов нет; 8765 не трогал |
| Целевой блок круга 2 | `docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_ENV58.py tests/test_VIS09c.py tests/test_VIS13.py tests/test_ENV01.py tests/test_VIS08a.py tests/test_VIS01.py tests/test_VIZ_figures.py -q -m "not slow" -p no:cacheprovider -rfEs` → `%TEMP%\vis13-round2.log` | последние строки: `SKIPPED [1] tests/test_VIS08a.py:720: build.py --verify требует docker-образа` / `153 passed, 1 skipped, 25 deselected in 206.21s (0:03:26)` / `exit=0`; `test_B13h` не гонялся |
| VIS-107 boundary до amend | прямая проверка `test_vis107_boundary_task_diff_within_allowed` в `.venv-tests` | `PASS vis107 boundary (round 2)`; closing — коммит круга 2; в диффе задачи 23 файла, из них 16 — удаления сирот |
| Сборка сайта (нативно, после Docker) | `$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe site\build_site.py` | последние строки: `bank pages: 9` / `env: lessons 24, slides 513` / `build_rc=0` |
| Токены (нативно) | `.venv-tests\Scripts\python.exe design\build_tokens.py --check` | `design/tokens.json: OK` / `tokens_rc=0` |

### Расхождения круга 2

- Расхождение п. 1 закрыто уточнением Т.6: все 16 сирот удалены, ENV-58-2 зелёный, проверка `not glob("c101-*.svg")`
  не ослаблена.
- Уточнение спеки говорит «24 `figures/lNN/`»; фактически каталогов `lNN` 17 (`l01…l17`), а с семинарами
  `p1…p7` — 24 занятия. VIS-108 проверяет все 24 каталога `figures/<slug>/` (`l\d{2}|p\d`) — так число 24
  сходится; это не ослабление. `plotly`-кадры `interact/` (л10) учтены как упомянутые в манифесте (иначе было
  бы 63 ложные сироты).
