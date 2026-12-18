# Отчёт кодера — VIS-01: ADR 0047 (черновик), `design/tokens.json`, генераторы токенов

**Задача:** VIS-01 (спека `specs/VIS-01.md`, круг 2; база содержимого `dace30a`, база границ `cb98712`; ветка
`vis-01-visual-language` на момент кодера; коммиты задачи `ad343e5`, `1b4523d` — на `autonomous-merged`).
**Статус (круг 2):** реализация в границах спеки выполнена и проверена. Переклей 24 манифестов, перевод
`figures/restyle.py`/`figures/restyle_gif.py` на `figures/palette.py` и `TOOL_FILES += figures/palette.py` перенесены
в VIS-02b по решению формана (бэклог VIS-01 п. 3 / VIS-02 п. 4, коммит `08d3469`): VIS-01 файлы хеша инструмента и
манифесты не трогает — они байт-равны `cb98712`, `tool_sha256` 24/24 манифестов равен хешу `TOOL_FILES` без docker.
`tests/test_ENV46.py` не правился и зелёный (ENV-94 сохранён). Полный быстрый набор в Docker (прогон формана, HEAD `1b4523d`):
9 failed / 4981 passed / 89 skipped — все красные вне VIS-01 (раздел «Полный быстрый набор в Docker» ниже).

## Круг 3 (исправление по ревью)

**Причина** (`reports/reviewer-VIS-01.md`, вердикт FIX, п. 1 «Расходится»): docstring `figures/palette.py:4` (источник —
`PALETTE_HEADER` в `design/build_tokens.py`; тот же перечень в docstring модуля) называл читателями констант `figures/restyle.py`,
`figures/fix_dark_svg.py` и `figures/restyle_gif.py` — остаток круга 1, не пересмотренный после решения формана. Перевод
`figures/restyle.py`/`figures/restyle_gif.py` на `figures/palette.py` в VIS-01 не делался — это VIS-02b (ADR 0047 D1/D7).

**Что исправлено** (HEAD `53f67de`, ветка `autonomous-merged`, вне коммита; логика генератора не менялась):

| Файл | Что |
|---|---|
| `design/build_tokens.py` | Docstring модуля (строка `figures/palette.py`) и `PALETTE_HEADER`: в VIS-01 константы читает только `figures/fix_dark_svg.py` (импорт по пути через `importlib`); `figures/restyle.py` и `figures/restyle_gif.py` держат собственные литералы, равные токенам (ENV-28/46), и перейдут на эти константы в VIS-02b. |
| `figures/palette.py` | Перегенерирован `design/build_tokens.py`: изменился только docstring, 7 констант — те же. |
| `docs/decisions/0047-visual-language.md` | Рекомендация ревьюера п. 2: «Контекст» — палитра живёт литералами в шести местах (источник и пять потребителей: `env/css/app.css`, `env/js/plotly-theme.js`, `figures/restyle.py`, `figures/restyle_gif.py`, `figures/style/dark.mplstyle`, `figures/fix_dark_svg.py`; `site/extra.css` копирует цвет подложки фигуры) — по grep базы `cb98712`; «Альтернативы» — «шесть мест правки (источник и пять потребителей)»; «История ревизий» — строка 4. Решения D1–D7 и статус «черновик» без изменений. |
| `reports/coder-VIS-01.md` | Этот раздел. Строка «Без изменений относительно круга 1» ниже относится к кругу 2: в круге 3 из перечисленных в ней файлов изменены `design/build_tokens.py` и `figures/palette.py` (только docstring). |

**Проверки круга 3** (числа — вывод команд):

| Что | Команда | Результат |
|---|---|---|
| Генератор, запись | `.venv-tests\Scripts\python.exe design\build_tokens.py`, затем повторно | rc=0, записан 1 файл (`figures/palette.py`); повторный запуск — rc=0, «записано 0 (идемпотентно)» |
| Генератор = файлы | `.venv-tests\Scripts\python.exe design\build_tokens.py --check` | rc=0, `design/tokens.json: OK` |
| Дифф круга 3 | `git diff --stat` (от `53f67de`) | 3 файла кодера (`design/build_tokens.py`, `figures/palette.py`, `docs/decisions/0047-visual-language.md`) и этот отчёт; других путей нет |
| Файлы хеша инструмента и манифесты | `git diff --stat cb98712 -- figures/restyle.py figures/restyle_gif.py figures/build.py figures/runner.py figures/rc figures/heavy.json figures/interact.json figures/timeouts.json tests/exec_helpers.py tests/test_ENV46.py site/build_site.py env/build.py "figures/*/manifest.json"` | пусто, rc=0 — не тронуты |

## Что сделано в круге 2 (поверх `ad343e5`)

| Файл | Что |
|---|---|
| `figures/restyle.py`, `figures/restyle_gif.py`, `figures/build.py` | Откат к `cb98712` байт-в-байт (`git checkout cb98712 -- …`): литералы `DARK_*` как в базе, строки `'figures/palette.py'` в `TOOL_FILES` нет (8 файлов базы). `git diff --quiet cb98712 -- <три файла>` → rc=0. Лишнее из круга 1 (`_load_palette()` в `restyle*.py`) снято; `restyle_gif.py` — CRLF базы (207 строк). |
| `tests/test_VIS01.py` | Переписаны VIS-2, VIS-23, VIS-24 под круг 2 (23 теста на момент коммита — 23 `def test_` в `1b4523d`; файл тестера усилен до 30 тестов, см. `reports/tester-VIS-01.md`; детекторы — на мутантах): удалены `test_inv_5_vis23b_cache_key` (docker), `test_inv_5_vis23d_report_has_l06_proof` (§Р.1), проверка `restyle`/`restyle_gif` из VIS-23в. VIS-2: `VIS2_FILE_EXCEPTIONS` — константа ровно два файла; `vis2_problems(found, exceptions)` требует, чтобы множество файлов с литералами совпало с ней (детектор 2: третий файл-исключение → нарушение); из `_py_literals` убрана ветка `restyle.py` (файл — исключение целиком), остались `_NAMED` и `"#000000"` в `is_role_dark`. VIS-23 (без docker, `_cache_key`/`_docker_id` заменены на `pytest.fail` через `monkeypatch`): (а) 24 манифеста байт-равны `cb98712` и `tool_sha256 == _env_hashes(занятие)[2]`, детектор — копия `build.py` с деревом `TOOL_FILES` во временном каталоге (хеш копии = хешу реального инструмента, один изменённый байт `TOOL_FILES`-файла меняет хеш); (б) `build.py` байт-равен `cb98712`, `palette.py` не в `TOOL_FILES`, детектор — добавленный `palette.py`/изменённый байт; (в) константы `fix_dark_svg` = токенам; (г) в `git diff --name-only cb98712 HEAD` нет манифестов, `restyle*.py`, `build.py`; (д) этот отчёт: статус VIS-02b и отсутствие утверждений о выполненном переклее. VIS-24: база `cb98712`, `ALLOWED_RX` = новый «Разрешённые пути» (+ `IMPROVEMENT-BACKLOG.md` — коммит формана), `FORBIDDEN_RX` — полный «Не входит» (файлы хеша инструмента, манифесты, файлы фигур, `test_ENV46.py`, `exec_helpers.py`, `heavy|interact|timeouts.json`, `env/js/*` кроме `plotly-theme.js`, `env/css/*` кроме `app.css`, `env/vendor/`, `env/*.html`, ADR 0001…0046), детектор `README.md` → нарушение. VIS-3: из `test_inv_3_vis3_transfer_is_byte_exact_vs_base` убран блок «`build.py` — одна вставка» (теперь это VIS-23б), проверка `light.mplstyle` против seaborn вынесена в отдельный тест, чтобы в `.venv-tests` без seaborn скипалась только она, а байт-равенство `app.css`/`plotly-theme.js`/`dark.mplstyle` базе `dace30a` проверялось. VIS-1, VIS-3 (фикстура, 30/30/30, `palette.data` 18/18/17/16), VIS-22 — без изменений. |
| `tests/README.md` | Строка `tests/test_VIS01.py`: VIS-2 (исключения — ровно два файла до VIS-02b), VIS-23 («пайплайн фигур не затронут»: манифесты и `build.py` байт-равны `cb98712`, `tool_sha256` = хешу `TOOL_FILES` без docker, `fix_dark_svg` = токенам; без `cache_key` и §Р.1), VIS-24 (база `cb98712`). |
| `tests/test_ENV01.py` | Комментарий блока VIS-01 в `ALLOWED_RX`: без `restyle*.py`, `build.py`, манифестов (сказано, что VIS-01 их не трогает). Сами regex не менялись; CRLF сохранён (1054/1054). |
| `docs/decisions/0047-visual-language.md` | ADR 0047 (черновик) по §Т.2: D1 (`palette.py` читает только `fix_dark_svg.py`; `restyle*` — литералы, равные токенам, до VIS-02b; `palette.py` не в `TOOL_FILES`), D7 (VIS-01 — только токены и генераторы, переклей §Р.1 круга 1 отменён; VIS-02b — перевыгонка + перевод `restyle*` + `TOOL_FILES += palette.py`), «Инварианты» (VIS-2, VIS-23, VIS-24), «Последствия» (цена разрыва «токены ↔ прогон» до VIS-02b), «Риски» (Р.1 — разрыв до VIS-02b вместо «переклей без прогона»; Р.2 — `test_ENV46.py` зелёный без правок, атрибуты — VIS-02b), «Что НЕ решается» (+ перевод `restyle*`, `TOOL_FILES += palette.py`, переклей — VIS-02b), «История ревизий» — строка 2 «круг 2: границы по решению формана (2026-12-17)». «Открытые вопросы» — без изменений (D2 A/B, D4 «плохо»/«тест», D3, D5, вес шрифтов, ENV-63b/V8). |
| `reports/coder-VIS-01.md` | Этот отчёт: статус — перенос в VIS-02b по решению формана; инструкция «прогон л06 и переклей» (ниже) — вход для VIS-02b, не шаг VIS-01. Завершающая правка круга 2 (вне коммита): заполнены строки «Тесты задачи, после коммита» и «Быстрый набор, после коммита», добавлен раздел «Полный быстрый набор в Docker» (числа — из логов прогона формана). |
| `specs/VIS-01.md` | Поправка круга 2 (архитектор; 250 строк) — в том же коммите. |

Без изменений относительно круга 1 (`ad343e5`): `design/tokens.json`, `design/build_tokens.py`, `env/css/app.css`,
`env/js/plotly-theme.js`, `site/extra.css`, `figures/style/dark.mplstyle`, `figures/style/light.mplstyle`,
`figures/palette.py`, `figures/fix_dark_svg.py` (грузит `palette.py` по пути через `importlib`, константы — атрибуты
модуля, тела функций не менялись, `rekey_manifest` остаётся для VIS-02b), `tests/fixtures/vis-01-app-css-baseline.json`.

## Проверки (все числа — вывод команд)

| Что | Команда | Результат |
|---|---|---|
| Откат к базе | `git diff --quiet cb98712 -- figures/restyle.py figures/restyle_gif.py figures/build.py` | rc=0 |
| Хеш инструмента | скрипт: `build._env_hashes(build._find_lesson(slug))[2]` по 24 манифестам | `palette in TOOL_FILES: False`, `TOOL_FILES n = 8`, `manifests: 24`, `stale: []` |
| Генератор = файлы | `python design/build_tokens.py --check` | rc=0, `design/tokens.json: OK` |
| Тесты задачи, до коммита | `.venv-tests\Scripts\python.exe -m pytest tests/test_VIS01.py -q -p no:cacheprovider` | 19 passed, 1 skipped (seaborn), 3 failed — VIS-23г, VIS-23д, VIS-24 сравнивают `HEAD`/отчёт и зелёные только после коммита с отчётом (см. строку «после коммита») |
| Набор спеки (шаг 5), до коммита | `pytest tests/test_VIS01.py tests/test_ENV46.py tests/test_ENV28.py tests/test_ENV01.py -q -p no:cacheprovider` | 103 passed, 27 failed, 1 skipped: 24 × `test_ENV28b_verify_ok_without_rerun[*]` — docker недоступен из субпроцесса в сессии кодера (ниже), 3 — предкоммитные VIS-23г/д, VIS-24; `test_ENV46.py::test_env94_restyle_is_reproducible_and_uses_theme_palette` — passed без правок |
| Тесты задачи, после коммита | та же команда | **22 passed, 1 skipped** — результат прогона файла тестера на момент кодера (до усиления файла тестером в круге 2): скип — только seaborn-проверка `light.mplstyle`, VIS-1…VIS-3, VIS-22…VIS-24 зелёные, детекторы — на мутантах. Актуальное состояние файла тестера — 30 тестов, 0 skipped в окружении с seaborn (`reports/tester-VIS-01.md`). Полный набор в Docker — 9 failed / 4981 passed / 89 skipped (все красные — вне VIS-01, см. раздел «Полный быстрый набор в Docker» ниже) |
| Быстрый набор, после коммита | Docker, образ `course-tests:latest` (Python 3.12.16, пины `tests/requirements-tests.txt`), 4 контейнера кусками по файлам `tests/` (`-m "not slow"`, 154 deselected); прогон формана на HEAD `1b4523d` + незакоммиченные `tests/test_VIS01.py` тестера | **9 failed, 4981 passed, 89 skipped, 154 deselected** (куски: 1 failed / 777 passed / 8 skipped; 2 / 1118 / 50; 4 / 1772 / 22; 2 / 1314 / 9); все 9 красных вне VIS-01 — 8 регрессия ENV-67 (воспроизведена на `cb98712` без VIS-01), 1 артефакт untracked-файла рабочего дерева; логи и разбор — раздел «Полный быстрый набор в Docker» ниже |
| Сборка сайта | `python site/build_site.py` | rc=0: lessons 24, playbook pages 5, bank pages 9, env: lessons 24, slides 510 |
| Границы | `git diff --name-only cb98712 HEAD`; `pytest tests/test_ENV01.py -k ENV01E` | 16 путей, все ⊆ «Разрешённые пути» (нет `restyle*.py`, `build.py`, манифестов, `test_ENV46.py`); `test_ENV01E_diff_within_whitelist` — 2 passed |

Skip с причиной (на момент кодера): `test_inv_3_vis3_light_mplstyle_is_seaborn_whitegrid` — в `.venv-tests` кодера не было seaborn (пины
`tests/requirements-tests.txt`: seaborn 0.13.2); остальные проверки VIS-3 в этом окружении выполнялись. После пересоздания `.venv-tests` по
пинам seaborn в нём есть — у тестера проверка выполнена, не скипнута (`reports/tester-VIS-01.md`: 30 passed, 0 skipped); полный набор
выполняется в образе `course-tests` (раздел «Полный быстрый набор в Docker»).

## Docker в сессии кодера

`docker inspect course-tests:latest` из pwsh отвечает (`sha256:b42878a2…`), но из python-субпроцесса — `permission denied
while trying to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine` (именованный канал для
дочерних процессов закрыт границей сессии, как в круге 1). Поэтому 24 `test_ENV28b_verify_ok_without_rerun[*]`
(`build.py --verify` зовёт `_docker_id()`) в сессии кодера красные — это ENV-28, они не входят в инварианты VIS-01 и от
правок задачи не зависят (в круге 1 с тем же образом падали так же). В тестах VIS-01 проверок, зависящих от docker,
нет: `_cache_key`/`_docker_id` в VIS-23а заменены на `pytest.fail`, скип «нет docker» невозможен по построению.

## Полный быстрый набор в Docker (прогон формана после коммита `1b4523d`)

Полный быстрый набор прогнан форманом в Docker, образ `course-tests:latest` (Python 3.12.16, пины `tests/requirements-tests.txt`),
4 контейнера кусками по файлам `tests/`, на HEAD `1b4523d` + незакоммиченные `tests/test_VIS01.py` тестера:
**9 failed, 4981 passed, 89 skipped, 154 deselected**. По кускам (failed / passed / skipped / deselected):
1 / 777 / 8 / 18; 2 / 1118 / 50 / 52; 4 / 1772 / 22 / 41; 2 / 1314 / 9 / 43. Логи:
`C:\Users\Ivano\AppData\Local\Temp\vis01-docker-chunk-{0,1,2,3}.log`.

Все 9 красных не связаны с VIS-01: среди них нет тестов `tests/test_VIS01.py` и нет `test_ENV28b_verify_ok_without_rerun[*]`
(красных в сессии кодера — раздел выше).

- **8 — регрессия ENV-67** (коммит `cb98712` других правок: «Источники» во всех лекциях → слайдов 494 → 510; в markdown л10 появились
  числа-идентификаторы `10.1201`, `0543.62059`, `10.1007`, не классифицированные в карте Q29):
  `tests/test_B05.py::test_inv_1_markdown_numbers_found_in_outputs_on_head`,
  `tests/test_Q29.py::test_inv_1_q29_keys_complete_precise_and_unconfirmed_match[B05]`,
  `tests/test_Q32.py::test_inv_2_unconfirmed_removed_and_registry_complete[B05]`,
  `tests/test_Q32.py::test_inv_4_q29_fast_suite_green`,
  `tests/test_B14b.py::test_inv_6_test_b05_numbers_green_without_new_allowed`,
  `tests/test_B06a.py::test_inv_6_site_builds_and_b01_b05_suites_green`,
  `tests/test_ENV55.py::test_env168_source_practice_figures_intact`,
  `tests/test_ENV60.py::test_env60_4_site_build_ok_and_header_without_readme_passport`.
  Воспроизведены форманом на базе `cb98712` без VIS-01 (клон, тот же Docker) — красные те же 8 тестов, итоговые строки прогонов на базе
  `4 failed, 4 passed` в каждом логе: `C:\Users\Ivano\AppData\Local\Temp\vis01-base-repro.log`,
  `C:\Users\Ivano\AppData\Local\Temp\vis01-base-repro2.log`.
- **1 — артефакт рабочего дерева:** `tests/test_B13h.py::test_inv_6_changed_paths_within_allowed_set` берёт в «изменённые пути»
  незакоммиченные untracked-файлы (`git status --porcelain` → `?? reports/tester-VIS-01.md`); исчезает после коммита отчёта тестера.

Сборка сайта и генератор (проверка формана): `python site/build_site.py` rc=0 («env: lessons 24, slides 510»);
`python design/build_tokens.py --check` rc=0.

## Что не сделано и почему

В границах VIS-01 — ничего. Перечисленное ниже — не шаги VIS-01, а вход для спеки VIS-02b (бэклог VIS-02 п. 4):

1. Перевод `figures/restyle.py`/`figures/restyle_gif.py` на `figures/palette.py` и `TOOL_FILES += figures/palette.py`
   (после этого `palette.py` входит в хеш инструмента).
2. Эквивалентность перевода доказывается реальным прогоном л06 в docker — sha256 пар light/dark до/после по манифесту
   (инструкция круга 1: `python figures/build.py --lesson 06 --force`, сверка по `git show <база>:figures/l06/manifest.json`,
   стоп при расхождении), затем переклей `tool_sha256`/`cache_key` 24 манифестов (`python figures/fix_dark_svg.py --all`,
   24 × `build.py --lesson <slug> --verify`). В VIS-01 эти команды не запускались, манифесты не менялись.
3. `tests/test_ENV46.py` → чтение констант атрибутами модуля (вместе с переводом `restyle_gif.py`); файлы-исключения
   VIS-2 (`VIS2_FILE_EXCEPTIONS`) снимаются — тест упадёт с «список исключений устарел», это ожидаемо.

## Трактовки спеки (места, где тест пришлось тронуть сверх буквы «VIS-3 — без изменений»)

- **VIS-3 vs VIS-23б.** `test_inv_3_vis3_transfer_is_byte_exact_vs_base` круга 1 утверждал «`build.py` — одна вставка
  `palette.py` в `TOOL_FILES`», что противоречит Т.4/критерию 4/VIS-23б (`build.py` байт-равен `cb98712`). Блок удалён;
  инвариант `build.py` теперь держит VIS-23б. Проверка `light.mplstyle` против seaborn вынесена в отдельный тест:
  в монолите `importorskip` скипал и байт-равенство базе (критерий 2 требовал бы «skip» вместо «зелёный»).
- **VIS-2, ветка `restyle.py`.** Замечание круга 1 про `"black"` в `_recolor_black_edges` снято: `restyle.py` —
  исключение-файл целиком, поточная ветка ахроматики для него не нужна; закрытый список детекторов Python —
  `_NAMED` и `"#000000"` в `is_role_dark` (`fix_dark_svg.py`), как в спеке.
- **`IMPROVEMENT-BACKLOG.md`** в `ALLOWED_RX` теста VIS-24 — потому что коммит формана `08d3469` уже в диффе от
  `cb98712` (спека: учётный файл DoD, разрешён). Кодер файл не трогал.

## Для формана (вне границ кодера)

- `docs/PROGRESS.md`, статус VIS-01 в `IMPROVEMENT-BACKLOG.md` — по DoD; решения заказчика по ADR 0047 (D2 A/B,
  D4 «плохо»/«тест», D3) — «ждёт»; спека VIS-02 не стартует до утверждения ADR.
- Окружение машины запуска (уточнение круга 2 — факт для Р.3 ADR 0047): единственный Python — 3.13.3 (пины — 3.12, ADR 0028); на момент
  кодера `.venv-tests` был без seaborn, pytest 8.4.2 — кодер ничего не устанавливал. Позднее `.venv-tests` пересоздан, пакеты соответствуют
  `tests/requirements-tests.txt` (pytest 9.2.0, seaborn 0.13.2, matplotlib 3.10.9 …), но полный набор вне контейнера на этой машине рабочим
  контуром не является (AI-трек POSIX, `docs/PROGRESS.md` «Окружение тестов на Windows-машине»). Рабочие контуры тестов: Docker
  `course-tests:latest` и (для файлов без tmp_path/docker) нативный `.venv-tests`.
