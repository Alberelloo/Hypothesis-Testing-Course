# P1-02-6a-embed — кодер D: встраивание 6A (гейт видимости, `verify --privacy`)

**Дата:** 2026-12-27. **База:** main `e6e00648` (фаза 3 кодера C). **Роль:** кодер D (DeepSeek Flash), волна 3, шаг 3.3.
**Коммит:** `P1-02-6a: embed — гейт видимости в publish/verify (фаза 3)`.
**Бриф:** `reports-local/p1-02-briefs-step3.md` §3; спека `specs/P1-02.md` §2.10, §3 фаза 3, фаза 6A (T6A.2, T6A.5, F6A-I1…I6), §6, §8.

## Файлы

| Файл | Что |
|---|---|
| `site/generate_and_publish.py` | `GateError`, `_gate`; гейт в `cmd_setup`/`cmd_generate`/`cmd_publish`; видимость в `verify`; `_verify_privacy`, `_git_tracked_paths`, `_source_entries`; обновлена шапка-докстринг |
| `tests/test_P1_02_privacy.py` | новый раздел CLI-тестов 6A: `PrivacyWorld`, `_fake_github_visibility`, F6A-I1…I6, `verify --privacy --offline` (10 тестов, из них I2 параметризован public/internal) |
| `tests/test_P1_02_publish.py` | **только** согласованный с lead минимальный апдейт `test_verify_privacy_and_status_are_still_stubs` → `test_verify_privacy_is_implemented_and_status_is_still_stub`: осталась проверка `status`-заглушки, добавлено «`verify --privacy` без клона Teacher → rc 2, человеческое сообщение» |
| `reports/coder-P1-02-6a-embed.md` | этот отчёт |

`site/git_host.py`, `site/privacy.py` — **не менялись** (библиотека волны 2 достаточна). Код C (`publish_versions.py`, `build_versions.py`, `teacher_repo.py`, `tests/p1_02_fake_builder.py`) не тронут; `tests/test_P1_02_publish.py` — только один тест по явному разрешению lead (см. «Отклонения»).

## Что сделано

### T6A.2 — гейт видимости (`_gate`)

`GateError(NamedTuple)`: `rc`, `message` (два поля — C-хуки распаковывают `rc, message = gate`). `_gate(config, *, command, teacher_url, student_url, root=None)` возвращает `None` (можно, предупреждения уже напечатаны) или `GateError(2, message)`; предупреждения гейт печатает сам (`warning: …`), потому что C-хуки обрабатывают только отказ.

Порядок Teacher → Student:

- **Teacher.** `git_host.detect(teacher_url)`: `local` → warning «видимость локального репозитория Teacher не проверяется», команда продолжается; иначе `git_host.visibility(url, token=git_host.token_from_env(kind))`. `visibility != "private"` → текст `privacy.check_repositories(...).reason` = «репозиторий преподавателя должен быть приватным (сейчас: <vis>)», rc 2, для **любой** команды (setup/generate/publish/verify, в т. ч. `verify --privacy`). `HostError` → одна строка, rc 2; токен вычищается `git_host.redact` на всех печатаемых строках. Для GitHub без токена ответ 404 (GitHub скрывает приватный репозиторий) переводится в 401-текст «токен не задан или истёк: задайте COURSE_GITHUB_TOKEN»; иные коды — по T6A.4. `NotImplementedError` GitLab → rc 2 с текстом адаптера.
- **Student.** `local` или `None` → трактуется как `public`; `internal` остаётся `internal` и `privacy.check_repositories` считает его публичным. `publish` + public/internal + `allow_public_student_repo=false` → rc 2 «репозиторий студентов публичный; … allow_public_student_repo = true …». С флагом `true` → warning «публично станут: ФИО (N человек), ссылки-токены, данные вариантов» (N — строк `students_list.csv` клона Teacher, `root`). `generate` проверяет **только Teacher** (T6A.2/бриф §3.2: «generate — гейт Teacher»): видимость Student не запрашивается, сеть не нужна. `verify` (обе ветки) до рефуза не доходит из-за Student; вместо этого печатает «публикация недоступна: <причина>», когда `publish` был бы отклонён.
- **Точки вызова.**
  - `cmd_setup` — сразу после разбора `--teacher-repo`, до `clone_teacher` (конфига ещё нет, проверяется только Teacher).
  - `cmd_generate` — до `push_with_retry` (Teacher; `student_url=None`).
  - `cmd_publish` — (а) Teacher-only гейт **до** `ensure_clone`/fetch (F6A-I1: «до клона», без сети к GitHub); (б) полный Teacher+Student гейт после чтения конфига и **до** `cmd_generate` (F6A-I2: при публичном Student без флага Teacher не получает коммит; исходный C-хук стоял после generate — перенесён). Внутри `cmd_generate` гейт Teacher срабатывает ещё раз (штатно).
  - `cmd_verify` (без `--privacy`) — онлайн-ветка: Teacher-гейт до `ensure_clone`/fetch; для публичного Student без флага — warning «публикация недоступна: …» (не отказ). C-хука в `cmd_verify` не было; добавлен, чтобы F6A-I1 («отказ на любой команде») выполнялся и для обычного `verify`. `--offline` видимость не запрашивает (как и раньше).
  - `cmd_verify --privacy` — ветка `if args.privacy:` заменена на `_verify_privacy`.

### T6A.5 — `verify --privacy`

`_verify_privacy(args, root)` (без записи, клоны не создаёт/не фетчит):

1. нет клона Teacher → rc 2 «нет клона Teacher — запустите setup».
2. список/конфиг — ошибки в `problems`; имена и `student_ref` для сканов.
3. видимость: online — `_gate(command="verify")` (Teacher не private → rc 2; Student как T6A.2; предупреждение о флаге/публикации); `--offline` — `_gate` не вызывается, warning «видимость не проверена (--offline)».
4. `privacy.scan_student_tree(student_clone, names + refs)` — проблемы ФИО вне `students/<своё ФИО>/`.
5. `privacy.teacher_only_leaks` по `git ls-files -z` Student (`-c core.quotePath=false`); teacher-only имя `lectures/**/figures/manifest.json`, существующее в `lectures/` Teacher, исключено — та же оговорка, что в `build_versions._check_personal` C (реальный CI-экспорт содержит 17 таких файлов).
6. `privacy.scan_source` по `git ls-files -z` **корня Source** (`root`): путь + содержимое текстовых файлов (бинарные с NUL → только путь); ищутся отображаемые ФИО, `student_ref` и токены `COURSE_GITHUB_TOKEN`/`COURSE_GITLAB_TOKEN`; `.course-tools` — находка. Если `root` не git-репозиторий (в тестовых мирах с bare-клонами) — warning «Source не git-репозиторий — проверка Source пропущена», не problem.
7. нет клона Student → problem «нет клона Student — проверка Student пропущена» (как в фазе 3).
8. печать `warning: …` / `problem: …`, сводка `problems: N, warnings: M`, rc 0 если problems пусто, иначе 1. Исключение — отказ гейта (Teacher не private / `HostError` / GitLab): rc 2.

### Тесты уровня CLI (без сети)

В `tests/test_P1_02_privacy.py` добавлен `PrivacyWorld` (Teacher+Student bare, локальные URL в конфиге, флаг настраивается) и `_fake_github_visibility`: `git_host.detect` → github-хост, `git_host.visibility` → заданные `teacher`/`student` без сети. Соответствие инвариантам:

| Инвариант | Тест |
|---|---|
| F6A-I1 | `test_f6a_i1_cli_teacher_public_refused_for_every_command`: Teacher public → setup/generate/publish/status/verify/verify --privacy rc 2; 0 коммитов, 0 вызовов сборщика, клона Student нет, setup не создал клон Teacher |
| F6A-I2 | `test_f6a_i2_cli_public_student_blocks_only_publish[public]` и `[internal]`: publish rc 2 (в т. ч. без предварительного generate) — Teacher без нового коммита, Student без клона; generate rc 0 (пишет Teacher); internal = public |
| F6A-I3 | `test_f6a_i3_cli_public_student_with_flag_warns_and_publishes`: флаг true → «публично станут: ФИО (3 человек), ссылки-токены, данные вариантов», publish rc 0, материалы в Student |
| F6A-I4 | `test_f6a_i4_cli_duplicate_student_names_rc2`: дубликат → generate rc 2, обе строки, 0 коммитов, 0 вызовов сборщика (плюс существующий `test_n4_duplicates_rc2_both_lines` проходит) |
| F6A-I5 | `test_f6a_i5_cli_full_run_keeps_source_clean`: setup → generate → publish --component materials в git-клоне Source с `.gitignore`; `git status --porcelain` пуст, `git ls-files` без `.course-tools/`, без ФИО в путях и содержимом; затем `verify --privacy` rc 0 на локальных bare |
| F6A-I6 | `test_f6a_i6_cli_token_never_leaks`: `COURSE_GITHUB_TOKEN` задан; generate+publish+verify --privacy → токена нет в stdout/stderr, в `remote get-url origin` обоих клонов, ни в одном файле `.course-tools`; visibility получает токен только аргументом (в URL его нет) |
| `--offline` | `test_verify_privacy_offline_skips_visibility_and_is_clean_locally`: при online-публичном Teacher `verify --privacy --offline` rc 0, warning «видимость не проверена», вызовов visibility нет; online — rc 2 |

### Результаты прогонов

Окружение `.venv-tests\Scripts\python.exe`, `PYTHONIOENCODING=utf-8`, `-p no:cacheprovider`.

- `pytest tests/test_P1_02_privacy.py -k "f6a_i or verify_privacy_offline" -q` → **10 passed, 95 deselected in 36.45s**.
- `pytest tests/test_P1_02_publish.py -q` → **13 passed in 141.35s** (включает обновлённый тест с `verify --privacy` и все F3-тесты C).
- `pytest tests/test_P1_02_privacy.py tests/test_P1_02_generate.py -q` (до фикса) → **141 passed, 1 failed in 879.13s**: `test_f2_i7_generate_no_network_with_socket_blocked`. Причина: гейт `generate` запрашивал видимость Student, а в тестовом `World` конфиг шаблона указывает на github.com → urllib открывал сокет. Исправлено: `generate` проверяет только Teacher (T6A.2); Student не запрашивается.
- После фикса: `pytest tests/test_P1_02_generate.py::test_f2_i7_generate_no_network_with_socket_blocked tests/test_P1_02_privacy.py -k "f6a_i or verify_privacy_offline or f2_i7" -q` → **11 passed, 95 deselected in 31.64s**. Полный прогон privacy+generate после фикса не повторялся (lead: завершать целевые тесты и коммитить); изменён только путь `command == "generate"` (Student больше не запрашивается), затронутые F6A-тесты и F2-I7 перепрогнаны.
- Дымовой прогон до фикса: `test_setup_templates_secret_cache_and_commit` + `test_f3_i1_mirror_blob_equality_after_publish` → **2 passed in 13.93s**.
- `python -m py_compile site/generate_and_publish.py tests/test_P1_02_publish.py` — OK.
- `build_site.py`, ENV34e/`n6`, полный not-slow — не запускал (по указанию lead завершать целевыми тестами).

## Отклонения / решения, требующие внимания ревьюера

1. **Позиция publish-гейта изменена относительно C-хука.** Исходный блок стоял после `cmd_generate`, т. е. при публичном Student без флага `publish` успевал записать Teacher. По F6A-I2 («Teacher без коммита») полный гейт перенесён до `cmd_generate`; добавлен Teacher-only гейт до `ensure_clone`, чтобы F6A-I1 не доходил до fetch по GitHub (тестовый `teacher_url` может быть github-подобным при локальном клоне). Следствие: Teacher-visibility запрашивается 2–3 раза за publish (ранний гейт, полный гейт, гейт внутри `cmd_generate`); для реального GitHub это лишние GET, на корректность не влияет.
2. **`_gate` получил keyword `root`** (нужен для `student_count` из `students_list.csv` клона Teacher) и `root`-аргумент в вызовах. Сигнатура C-заглушки (`config, *, command, teacher_url, student_url`) сохранена; `root` необязателен.
3. **`generate` не проверяет Student** (бриф §3.2: «generate — гейт Teacher»). Первая версия проверяла и Student → падал F2-I7 (сокет заблокирован, в `World` URL Student из шаблона = github.com) и резко замедляла остальные generate-тесты сетевыми вызовами.
4. **Обычный `verify` (без `--privacy`) тоже проверяет видимость** (в онлайн-ветке, до fetch): иначе F6A-I1 «Teacher public → отказ на любой команде» не выполнялся бы для `verify`. C-хука там не было — добавлен компактный вызов `_gate(command="verify")` в существующую ветку `if not offline:`; локальные проверки, формат вывода и `--offline` не менялись. Для публичного Student без флага обычный `verify` не отказывает, а печатает warning «публикация недоступна: …».
5. **`verify --privacy` при Teacher не private возвращает rc 2** (отказ гейта, текст в stdout), а не rc 1-«problem»: так буквально требует бриф §3.4 (F6A-I1: «setup/generate/publish/status/verify rc 2»). Это расходится с §3.2 «verify — без отказа: результат в отчёт как problem/warning»; компромисс: текст отказа — это тот же `privacy.check_repositories(...).reason`, печатается как сообщение; для всех прочих problems (утечки, ФИО, Source) rc 1 и сводка. Если ревьюер считает приоритетным §3.2 — достаточно поменять в `_verify_privacy` обработку `gate.rc` на добавление `problem` с rc 1.
6. **`verify --privacy` не фетчит клоны** (в отличие от фазы 3 `verify`): проверяет текущие `.course-tools/work/{teacher,student}` + онлайн-видимость. `--offline` не ходит в сеть вовсе. При отсутствии клона Student — problem rc 1.
7. **`scan_source` при `root` не git-репозитории** — warning и пропуск (иначе локальные bare-миры без git init давали бы rc 1; F6A-I5-тест делает Source настоящим git-клоном и сканирует его).
8. **Исключение `lectures/**/figures/manifest.json`** в `teacher_only_leaks` для `verify --privacy` повторяет оговорку C (`_check_personal`): на реальном CI-экспорте 17 таких файлов, иначе чистый Student был бы красным.
9. **Токен.** В URL клонов не подставляется (C-код не менялся), в гейте токен передаётся только `git_host.visibility(url, token=...)` (реальный адаптер кладёт его в `Authorization: Bearer`). Тексты ошибок и предупреждений проходят `git_host.redact`.
10. **`--dry-run` у generate/publish** по-прежнему выходит до гейта (ранний `return` C). Записи/сети там нет; видимость не запрашивается. Не менял, чтобы не трогать алгоритмы C.
11. **`tests/test_P1_02_publish.py`** — единственная правка сверх списка D: `test_verify_privacy_and_status_are_still_stubs` утверждал, что `verify --privacy` — заглушка «фазе 3, шаг 2»; после встраивания он неизбежно красный. По явному разрешению lead (сообщение в чат) тест переименован в `test_verify_privacy_is_implemented_and_status_is_still_stub`: проверяет `status`-заглушку и что `verify --privacy` без клона Teacher → rc 2 с «нет клона Teacher» (без старого текста заглушки).

## Известные ограничения / вопросы

- `verify --privacy` не вызывает `_check_outputs`/`_check_personal` (это `verify` фазы 3); по T6A.5 его состав — видимость + сканы. Запускать оба (`verify` и `verify --privacy`) имеет смысл вместе.
- `Student`-гейт для `verify`/`verify --privacy` при `visibility=None` от GitHub-адаптера трактуется как `public` (решение 4); `privacy.check_repositories` для `publish` отказал бы по «видимость не определена» — `_gate` до этого не доходит, т. к. `visibility()` для GitHub возвращает только строку.
- Нет токена для GitHub: реальный `visibility` без токена отдаст 404 → гейт печатает 401-текст. Если GitHub ответит 401/403 — сообщения T6A.4 как есть.
- Вопрос ревьюеру: п. 5 (rc 2 для `verify --privacy` при Teacher не private vs §3.2) — оставить как есть по брифу §3.4?
