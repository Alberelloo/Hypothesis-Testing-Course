# Отчёт кодера — VIS-10: ре-бейзлайн 11 тестов-стражей после VIS-02b/VIS-07/VIS-09b

**Задача:** VIS-10 (спека `specs/VIS-10.md`, Т.1–Т.9; инварианты VIS-74, VIS-75, VIS-76). **База:** `e6d7447`,
ветка `autonomous-merged`. **Статус:** Т.1–Т.9 выполнены в границах спеки; целевой Docker-блок (182 passed,
20 skipped) и 11 названных стражей VIS-74 + `test_ENV01E_diff_within_whitelist` зелёные; нативные сборка сайта и
`design/build_tokens.py --check` — rc 0. Расхождения со спекой — 4 пункта, все в границах (раздел «Расхождения»).

## Что сделано по пунктам спеки

| Пункт | Файл:строка | Что |
|---|---|---|
| **Т.1** | `tests/test_ENV09.py:110`, `:219` | `len(manifest.get("figures", [])) == 7` → `== 8`; `len(fig_cells) == 7` → `== 8` (VIS-07 добавил `l06-design-plane`, факт HEAD: `len(manifest["figures"]) == 8`). `notebook_sha256` (строка 109) и побайтное равенство фигур (111–115) не тронуты. |
| **Т.2** | `tests/test_ENV21.py:11`, `:65-67`, `:352`, `:372` | `AST_DISTRIBUTION`: `"07": 2 → 3`, `"09": 2 → 3`; докстринг модуля и теста: `33 вызова` → `35 вызовов`; комментарий: сохранено `(сумма 33)` на `5ba0598` + добавлено `VIS-07 добавил по +1 в л07 и л09 (сумма 35)`; `assert total == 33` → `== 35`. Независимый AST-пересчёт и сверка с `runner._ast_interact` (356–371) не тронуты; `code-035` не трогался. |
| **Т.3** | `tests/test_ENV29c.py:46-50` | `GEN026_SHA`: light `89cb587788b19953a93ecf2527d2588a36b64b42d24979ee57a75a107d44c232`, dark `9f1a26c936dce7978848bfba3b672b7b0be8513a8600965947d0b87a6e75fab2` (сверено с `figures/l16/manifest.json`); комментарий — «эталон после VIS-02b (перевыгонка под шрифт Inter)». Проверка «манифест свежий» (строки 258–259) не менялась. |
| **Т.4** | `tests/test_ENV57a.py:250-251` | `base.update(decls)` → `base.update({k: v for k, v in decls.items() if not k.startswith("--slide-")})` + комментарий. `box_mix`, `contrast_problems`, `source_problems`, `MUTATIONS_CSS`, `FAMILIES` не тронуты. `tests/test_ENV66.py` не правился — чинится через `t57._theme_blocks` (его `family_paint`/`source_problems` зовут `_theme_blocks`). |
| **Т.5** | `tests/test_VIS09b.py:30-31` | Докстринг: `строка сборки \`env: lessons 24, slides 513\`` → `строка сборки \`env: lessons 24, slides N\` (N — сумма слайдов чтения из манифеста, ENV-68; в спеке 09a указано 510 — корпус вырос, чтение не менялось)`. Число `510` оставлено; в файле больше нет `slides <число>` вне комментариев (проверено tokenize-сканером ENV-181). |
| **Т.6** | `tests/test_V1.py:530-532`, `:539-540`, `:562`, `:589-592`, `:625` | `AUDIT_TOTAL = 195 → 196` (+ комментарий: 196 = 195 аудит + 1 VIS-07 `l06-design-plane`); `EXPECTED_TOTAL = 205 → 206`; докстринг теста `195 + 10 = 205` → `195 + 10 + 1 = 206` со ссылкой на VIS-07. Точные равенства (`!=`/`==`), `POST_AUDIT`, `ENV58_RASTERS` и детекторы (+1/−1/0) не тронуты. |
| **Т.7** | `tests/test_ENV01.py:1026-1029` | В `ALLOWED_RX` перед `]` добавлены 4 строки: комментарий VIS-10 + `^tests/test_VIS10\.py$`, `^reports/(coder\|tester\|reviewer)-VIS-10\.md$`, `^reports/cycles/VIS-10-.*\.json$`. `^specs/VIS-10\.md$` уже в HEAD (`e6d7447`, строка 1019), не дублировалась. Остальные изменяемые файлы покрыты существующими строками: `test_ENV09.py` (479), `test_ENV21.py` (492), `test_ENV29c.py` (631), `test_ENV57a.py` (790), `test_ENV66.py` (809), `test_V1.py` (552), `test_VIS09b.py` (1014), `test_ENV01.py` (447), `tests/README.md` (572) — проверено по файлу. |
| **Т.8** | `tests/test_VIS10.py` (новый, 77 строк) | `test_vis76_slide_tokens_do_not_leak_into_theme_palettes`: для `light/dark/system` из `test_ENV57a._theme_blocks(css)` нет ключа `--slide-*`; независимо пересобранная база `:root` без `--slide-*` — ровно 5 `--box-*` (`len(base) == len(FAMILIES)`), `--slide-*` ровно 13. `test_vis76_slide_token_mutation_does_not_change_box_contrast`: подмена значения каждого из 13 `--slide-*` на `999px` и `#3b6fd4` не меняет `contrast_problems(css)` (`[]`) и `_theme_blocks(css)`. Файл не содержит `slides <число>` и не импортирует/не исполняет `site/build_site.py`. |
| **Т.9** | `tests/README.md:466` | Запись «История правок: VIS-10» сразу после VIS-02b: перечислены ENV-09 7→8, ENV-21 33→35, ENV-29c gen026, ENV-57a/66 `--slide-*`, VIS-09b докстринг, V1 195→196/205→206, test_VIS10/VIS-76; «ожидания не ослаблены, тесты зелёные». |
| **Отчёт** | `reports/coder-VIS-10.md` | Этот файл. |

`git show --numstat` коммита реализации (до добавления этого отчёта amend-ом): `tests/README.md` +1/−0, `tests/test_ENV01.py` +4/−0, `tests/test_ENV09.py` +2/−2,
`tests/test_ENV21.py` +5/−5, `tests/test_ENV29c.py` +3/−3, `tests/test_ENV57a.py` +2/−1, `tests/test_V1.py` +11/−8,
`tests/test_VIS09b.py` +2/−2, `tests/test_VIS10.py` +77/−0 (новый; в коммит входит после amend с отчётом).
Других путей в коммите нет; `tests/test_ENV66.py`, ноутбуки, `figures/**`, `env/**`, `design/**`, `course_viz/**`,
ADR, `specs/**`, бэклог/PROGRESS и прочие тесты не правились.

## Проверки (все числа — вывод команд; Docker, образ `course-tests:latest`)

| Что | Команда | Результат (дословно) |
|---|---|---|
| Утечки `python -m http.server 8010` | `Get-CimInstance Win32_Process` по `CommandLine` (фильтр 8010) | пусто — процессов нет; 8765 не трогал |
| Целевой блок (задание формана) | `docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_ENV09.py tests/test_ENV21.py tests/test_ENV29c.py tests/test_ENV57a.py tests/test_ENV66.py tests/test_V1.py tests/test_ENV68.py tests/test_VIS09b.py tests/test_ENV01.py tests/test_VIS10.py -q -m "not slow" -p no:cacheprovider -rfEs` → `%TEMP%\vis10-block.log` | последние строки: `SKIPPED [6] tests/test_VIS09b.py:1590: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена` / `182 passed, 20 skipped, 5 deselected in 322.61s (0:05:22)` / `exit=0` |
| 11 стражей VIS-74 + критерий 3 + VIS-76 (поимённо) | тот же образ: 11 id из VIS-74 + `tests/test_ENV01.py::test_ENV01E_diff_within_whitelist` + `tests/test_VIS10.py`, `-v` → `%TEMP%\vis10-vis74.log` | 14 строк `PASSED`: `test_env_32_artifact_matches_notebook`, `test_env_34_site_build_reads_artifact`, `test_env_96_ast_recount_and_statuses`, `test_env119_figure_unchanged_and_manifest_fresh`, `test_env175_1_css_boxes_and_contrast`, `test_env66_source`, `test_env66_detector_is_red[js]`, `test_env66_detector_is_red[css]`, `test_env181_no_slides_literal_in_code_of_any_test_file`, `test_inv_2_corpus_total_is_195`, `test_inv_2_corpus_total_detector_added_or_removed_raster_is_red`, `test_ENV01E_diff_within_whitelist`, `test_vis76_slide_tokens_do_not_leak_into_theme_palettes`, `test_vis76_slide_token_mutation_does_not_change_box_contrast`; `14 passed in 48.09s` / `exit=0` |
| Факты HEAD (разведка) | `python -c`: манифест l06, манифест l16/gen026, независимый AST-пересчёт `interact(` | `l06 figures: 8`; `gen026 light 89cb5877…d44c232, dark 9f1a26c9…e75fab2`; `total 35`, распределение `{'01':1,'02':2,'04':3,'05':4,'06':2,'07':3,'08':2,'09':3,'10':3,'11':1,'12':5,'13':1,'14':1,'15':2,'16':2}` |
| Литерал `slides <число>` (ENV-181) | tokenize-сканер по `tests/*.py` (не-COMMENT токены) | до правки: только `test_VIS09b.py` (докстринг, строка 1 токена); после — пусто, `test_VIS10.py []`, `test_VIS09b.py []` |
| Сборка сайта (нативно, после Docker) | `$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe site\build_site.py` | последние строки: `bank pages: 9` / `env: lessons 24, slides 513` / `build_rc=0` |
| Токены (нативно) | `.venv-tests\Scripts\python.exe design\build_tokens.py --check` | `design/tokens.json: OK` / `tokens_rc=0` |
| VIS-76 (санити, вне pytest) | импорт `tests/test_ENV57a.py` и `tests/test_VIS10.py` в `.venv-tests` | `themes ['dark', 'light', 'system']`; `slide leak {'light': [], 'dark': [], 'system': []}`; `contrast []`; `VIS-76 tests ok` |

## Подтверждение «не ослаблено» (что именно изменено)

- **ENV-09** — только два литерала числа фигур: строка 110 `== 7` → `== 8`, строка 219 `== 7` → `== 8`.
  `notebook_sha256` и побайтное сравнение каждой SVG-фигуры манифесту — дословно как были.
- **ENV-21** — только ожидание: `"07"` и `"09"` в `AST_DISTRIBUTION` (2 → 3), `total == 33` → `== 35` и
  тексты-комментарии/докстринги (33 → 35). Независимый AST-пересчёт, сверка `len(calls) == len(runner._ast_interact(src))`,
  кандидаты л06 (2, оба `ok`) — не тронуты.
- **ENV-29c** — только `GEN026_SHA` light/dark и комментарий над ним; проверка свежести манифеста не тронута.
- **ENV-57a** — в `_theme_blocks` исключён только префикс `--slide-` из `base`; `len(base) == len(FAMILIES)`,
  `box_mix(css) == (0.40, 0.12)`, пороги контраста (4.5 / 1.5 / 3.0), `source_problems` и все мутанты `MUTATIONS_CSS`
  (слабый фон/рамка, литерал вместо ссылки, совпадение семей) — не тронуты. `test_ENV66.py` не менялся и зелёный.
- **ENV-181 / VIS-09b** — изменены только строки 30–31 докстринга (формулировка без `slides <число>`); ни одна
  проверка не менялась; сканер `test_ENV68.py` действует по-прежнему (литерал в коде/докстринге — находка).
- **V1** — `AUDIT_TOTAL = 196`, `EXPECTED_TOTAL = 206`, комментарии/докстринг; точные равенства
  `total != AUDIT_TOTAL`, `total + env58 != EXPECTED_TOTAL`, `EXPECTED_TOTAL == AUDIT_TOTAL + sum(ENV58_RASTERS.values())`
  и детекторы (`+1/−1/0`) не тронуты. `POST_AUDIT` и `ENV58_RASTERS` не менялись.
- **ENV-01** — только `+4` строки в конец `ALLOWED_RX` (комментарий + 3 regex); ни одна существующая строка не удалена.
- **VIS-10** — новый файл: 2 теста VIS-76 (без ослаблений; `_theme_blocks` дополнительно проверяется независимым
  пересчётом базы `:root`). `tests/README.md` — +1 строка истории.

## Расхождения со спекой

1. **Т.2, комментарий строки 65.** Спека: `(сумма 33)` → `(сумма 35)`. Оставил факт `5ba0598 (сумма 33)` и добавил
   `VIS-07 добавил по +1 в л07 и л09 (сумма 35)`: иначе комментарий приписал бы сумме 35 базу `5ba0598`, где было 33.
   Тестовые ожидания — ровно `"07": 3`, `"09": 3`, `total == 35`.
2. **Т.6, комментарии.** Сверх буквы обновлены комментарии, которые иначе противоречили бы новым пинам:
   `итог 204` → `итог 205` (строка 625, следствие `EXPECTED_TOTAL = 206`), и переформулирована строка 537–540
   (195 аудит + 1 VIS-07 = 196; 196 + 10 = 206). Код детекторов и ассерты не менялись.
3. **Т.7, позиция строк.** Спека: «вставить перед `]` списка (после строки 1022)»; фактически после строки 1022
   идёт хвост блока ENV-68 (1023–1025) и затем `]`. Вставил перед `]` (строки 1026–1029). Строку
   `^specs/VIS-10\.md$` не добавлял: она уже в HEAD (`e6d7447`), дублирование запрещено рисками спеки.
4. **Т.8, состав стража.** Сверх минимума спеки в `test_VIS10.py` добавлены: независимый пересчёт `:root`-базы
   (5 `--box-*`, 13 `--slide-*`) и подмена значения каждого из 13 `--slide-*` (два значения) — это тот же
   инвариант VIS-76, без выхода за границы; новых путей/файлов не вводил.

## Для формана и тестера (вне границ кодера)

- `test_ENV01E_diff_within_whitelist` после amend-коммита с `reports/coder-VIS-10.md` должен оставаться зелёным:
  путь покрыт строкой `^reports/(coder|tester|reviewer)-VIS-10\.md$`; отчёты тестера/ревьюера и
  `reports/cycles/VIS-10-*.json` — теми же строками.
- Полный быстрый набор (критерий 5 спеки) — в фоне, после PASS; кодер его не запускал.
- `docs/PROGRESS.md`, статус VIS-10 в `IMPROVEMENT-BACKLOG.md` — форман после PASS.
