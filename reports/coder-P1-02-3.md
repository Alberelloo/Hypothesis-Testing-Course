# P1-02-3 — кодер C: фаза 3 (preserve CI, `_check_personal`, `verify`, зеркало, retry)

**Дата:** 2026-12-27. **База:** main `24a72f5c` (волна 2). **Роль:** кодер C (DeepSeek Flash), волна 3.
**Коммит:** `P1-02-3: publish --component materials, verify, preserve в publish_versions.py, _check_personal, retry (фаза 3)`.
**Не сделано намеренно:** встраивание 6A (гейт видимости, `verify --privacy`, `git_host.py`, `privacy.py`) — зона кодера D; оставлены только хуки-заглушки.

## Файлы

| Файл | Что |
|---|---|
| `site/publish_versions.py` | preserve-семантика: удаляются/добавляются только `STUDENT_CI`/`TEACHER_CI`, чужие и неизвестные пути не трогаются; `--student-repo`/`--teacher-repo`/`--work-dir`; локальный путь без токена; решение о коммите по индексу; `-c core.autocrlf=false`; fallback-клон пустого bare без `--branch` |
| `site/build_versions.py` | импорт `course_paths`/`registry`/`students_list`/`variants`; `SOLUTION_FILES`; `_check_outputs(..., allow_personal=False)`; `PersonalReport` + `_check_personal(teacher_root, student_root=None)`; зеркало по blob'ам `HEAD`; `_check_outputs` не считает `.git` содержимым репозитория |
| `site/generate_and_publish.py` | `publish --component materials` (generate → гейт-хук → проверка Teacher → зеркало Student → проверка зеркала), `verify` (+`--offline`), `_gate`-заглушка и хуки D, `load_config_for_command()` / `teacher_url()` / `student_url()`, `--dry-run` без git/сети, `status` и `verify --privacy` — заглушки |
| `site/teacher_repo.py` | `clone_repo`/`clone_student`, `origin_url`, `fetch_ff_only`, `unpushed_commits`, `push_with_retry`, `ensure_clone`, `remove_tree`; `commit_if_changed(..., pathspecs=None)`; `_git` и клоны всегда с `-c core.autocrlf=false` |
| `tests/p1_02_fake_builder.py` | **новый**: вынесены `FakeBuilder`, `World`, канонический student-ноутбук, `_seed_bare_teacher`, `_write_fake_build`, `_tree_bytes`, `_write_list`, `load_site_module` (общий кэш модулей site/ для двух тестовых файлов) |
| `tests/test_P1_02_publish.py` | **новый**: 13 быстрых тестов фазы 3 (см. ниже) |
| `tests/test_P1_02_generate.py` | только необходимая замена: импорт общего helper'а вместо своих копий `FakeBuilder`/`World`/`_NB_B64` (как требует бриф), `SOLUTION_TREE = frozenset(BV.SOLUTION_FILES)` (T3.2), тест заглушек заменён на `status`-заглушку + `publish` не-materials → «фаза 4» (в фазе 3 `publish`/`verify` больше не заглушки) |
| `.github/workflows/publish_versions.yml` | ровно одна строка в `on.push.paths`: `"site/course_paths.py"` (после `"site/publish_versions.py"`) |
| `reports/coder-P1-02-3.md` | этот отчёт |

`site/git_host.py`, `site/privacy.py`, `tests/test_P1_02_privacy.py`, П2–П7, практика, формула, docs/specs — не тронуты.

## Что сделано по T3.1–T3.5

- **T3.1 / preserve.** `_publish(repo, export, branch, token, message, *, managed, work_dir)`: клон в `work_dir/<student|teacher>` (по умолчанию `tempfile.mkdtemp(prefix="publish-versions-")`), удаляются только managed-пути, копируется экспорт, `git add -A -- <managed-пути, существующие после копирования>`, коммит только если `git diff --cached --quiet` дал rc 1. Автор/email — `github-actions[bot]`. Неизвестные верхние пути печатаются «не управляется: <путь>», персональные пути второго писателя — молча. `main` без новых опций повторяет прежний интерфейс CI; локальный путь клонируется без токена.
- **T3.2.** `_check_personal` не бросает исключений, возвращает `PersonalReport(problems, warnings)` (NamedTuple — чтобы `build_versions` грузился без регистрации в `sys.modules`, как в `test_ENV34c_p1.py`). Проверки: верхний уровень Teacher ⊆ `TOP_ALLOWED_TEACHER` (учительское «не управляется» — problem), реестр (заголовок 22 колонки через `registry.read`, уникальность `(student_ref, практика, попытка)`), состав `students/<ФИО>/` (practice.ipynb + data×4; README.md опционален), teacher-only имена под `students/`, JSON/теги/маркеры student-ноутбука, sha256 к `practices/p1/student/practice.ipynb` (если канонического файла нет — warning и пропуск), папка ↔ строка реестра в обе стороны, состав `solutions/<variant>/` = `SOLUTION_FILES`, `build-info.seed` = seed из имени, пересборка/осиротевший — warnings, побайтное равенство данных варианта, `students_list.csv` ↔ реестр (в обе стороны — warnings), зеркало Student (верхний уровень, множества путей `students/<ФИО>/`, sha256 blob'ов `HEAD` через `git cat-file blob`; лишняя папка — problem; teacher-only пути в Student — problem; ученические неизвестные верхние пути — warning «не управляется»). Все git-вызовы — с `-c core.autocrlf=false -c core.quotePath=false`.
- **T3.3.** `publish --component materials`: (1) sync Teacher + чтение списка/конфига/проверка; (2) `cmd_generate(args, root, builder)` как функция (логика generate внутри `push_with_retry`, коммит при изменениях; при rc≠0 публикация останавливается, Student не тронут); (3) хук D; (4) `_check_personal(teacher, None)` — problems → печать, rc 1; (5) Student-клон по `[repositories] student`, `push_with_retry` с mutate: копия каждой `students/<ФИО>/` целиком с удалением лишних файлов внутри папки, `git add -A -- students`, сообщение «Выдача П1: материалы (YYYY-MM-DD)»; (6) `_check_personal(teacher, student)` — problems → rc 1; (7) «материалы опубликованы: N студентов». Повтор — «нет изменений» в обоих, rc 0. `--component ticket|case|all` (и без `--component`) → rc 2 «компонент … — фаза 4». `--dry-run` только читает кэш Teacher/уже существующий клон Student, печатает «ФИО → будет скопировано / уже равно», не вызывает git и сеть, не создаёт клонов.
- **T3.4.** `push_with_retry`: `ensure_clone` (fetch+`pull --ff-only`; non-ff → свежий клон) → `mutate` → `commit_if_changed` при изменениях / иначе push, если `unpushed_commits > 0` (дополнение R2-а) → push; non-fast-forward → следующий цикл (лог «push отклонён, цикл N»); исчерпаны 3 цикла → `TeacherRepoError` (main → rc 2); иная ошибка push → сразу ошибка. Возвращает `PushRetryResult(cycles, pushed, head)` (счётчик циклов доступен тесту). `fetch_ff_only`, `unpushed_commits`, `push_with_retry` — в `teacher_repo.py`. `cmd_setup`/`cmd_generate` тоже синхронизируют клон и пушат через retry; коммиты Teacher ставят только `TEACHER_TEACHER`-pathspec (чужие/CI пути не попадают), тело коммита с «Преподаватель: …» сохранено. `fetch_ff_only` делает fetch с явным refspec `+refs/heads/*:refs/remotes/origin/*`: клон пустого репозитория не имеет refspec и иначе не создаёт `origin/main` (без этого после первого push `unpushed_commits` считал коммит непушнутым).
- **T3.5.** `build_versions.py` и `publish_versions.py` импортируют константы/функции из `course_paths.py`; локальных определений `STUDENT_CI`/`TEACHER_CI` больше нет (grep: только `site/course_paths.py`). В workflow добавлен `site/course_paths.py`.
- **`verify` фазы 3.** Без записи в репозитории: online — те же клоны (fetch + ff-only), `--offline` — без сети, по кэшу. Валидация конфига/списка (исключения → problems), `_check_personal(teacher, student)`, `_check_outputs(student, teacher, allow_personal=True, allow_unknown=True)` в try (`SystemExit` → problem), вывод строк `problem: …` / `warning: …`, сводка `problems: N, warnings: M`, rc 0 если problems пусто, иначе 1. Нет клона Teacher → rc 2; нет клона Student — problem (rc 1). `verify --privacy` — заглушка «реализуется в фазе 3, шаг 2», `status` — «в фазе 5A».

## Хуки для кодера D (оставлены ровно заглушки)

- `_gate(config, *, command, teacher_url=None, student_url=None)` → `None`.
- Блок `# --- 6A (кодер D): гейт видимости перед записью ---` в `cmd_publish` (шаг 3, после generate, до проверки Teacher и до Student), в `cmd_setup` (после `url = args.teacher_repo`, до клона), в `cmd_generate` (после чтения конфига/одобрения практики, до `push_with_retry`).
- Ветка `if args.privacy:` в `cmd_verify` — заглушка, тело заменит D.
- Общие `load_config_for_command(root=None)`, `teacher_url(root=None)` (origin клона, иначе кэш `teacher.json`), `student_url(config)` (из `[repositories] student`).
- `git_host.py`/`privacy.py` не импортируются.

## Отклонения от брифа / решения, требующие внимания ревьюера

1. **Нет нового `student_repo.py`.** Student-клон и общие helper'ы в `teacher_repo.py`: `clone_repo(url, dest, label)`, `clone_student(url, dest)` (сообщения сохраняют «клон другого репозитория»), `origin_url`.
2. **`_check_outputs(..., allow_unknown=False)` — добавленный необязательный параметр.** `verify` вызывает с `allow_unknown=True`: иначе неизвестный `NOTES.txt` в корне Student (F3-I3, должен быть warning и rc 0) давал бы `SystemExit` из-за «лишние файлы». CI-сборка и все прочие вызовы идут с default `False` — лишнее по-прежнему ошибка (F3-I6). Teacher-only верхние пути Student (например `assignments.csv`, `solutions/`) остаются problem'ами через `_check_personal`.
3. **Teacher-only пути в Student «нигде» — с точечным исключением для общего CI-слоя лекций.** Реальный экспорт HEAD (`.course-tools/work/t3-export`) содержит 17 файлов `lectures/**/figures/manifest.json`; `course_paths.is_teacher_only_path` считает имя `manifest.json` запретным (тест F1-I5), поэтому буквальная проверка «все `git ls-files` Student» валила бы `verify` на настоящем экспорте. Скан `git ls-files -z` идёт по всему Student, но путь, который (а) начинается с `lectures/` и (б) существует в `lectures/` Teacher, не считается утечкой — это общий CI-артефакт. Все остальные teacher-only пути где угодно в Student → problem. Реальная проверка: `verify` на `t3-export` + фейковый персональный слой → `problems: 0, warnings: 0`, rc 0. Прошу ревьюера подтвердить, что это трактовка §2.10/P-Inv 3 (запрет под `students/` и корневые teacher-only) допустима; при иной трактовке нужна правка `course_paths.py`/F1-I5 (вне моей зоны).
4. **`push_with_retry` получил необязательные kwargs** `commit_pathspecs`, `commit_body`, `before_push`: первые два — чтобы коммитить только managed-пути и сохранить тело «Преподаватель: …»; `before_push` — тестовый хук для TC3-5/симуляции сбоя (в продакшене не передаётся). `commit_if_changed` получил `pathspecs=None` (default — прежний `git add -A`/`status`). Без `pathspecs` поведение фазы 2 не изменилось.
5. **`cmd_setup` тоже использует `push_with_retry`** (fetch+pull и 3 цикла) и `commit_pathspecs=TEACHER_TEACHER`: требование T3.4 «в начале каждой команды над клоном Teacher — fetch + pull --ff-only»; семантика сообщения/контента коммита setup сохранена.
6. **Windows read-only `.git/objects`**: `shutil.rmtree` клона падал с `WinError 5` при retry/повторном `_publish` в одном `--work-dir`. Добавлены `remove_tree` (teacher_repo) и `_remove_tree` (publish_versions), снимающие read-only перед удалением. Без этого TC3-5 и повторный CI publish на Windows не работают.
7. **Пустой bare:** `publish_versions._clone` при ошибке клона с `--branch` повторяет клон без `--branch` (для пустого Student в F3-I6-тесте/Bare). `fetch_ff_only` при отсутствии remote-ветки возвращает True (тянуть нечего).
8. **`test_P1_02_generate.py` пришлось поправить не только импорт** (в рамках требования брифа «импортируй в оба теста»): старый тест `test_stubs_return_rc2_and_phase_text` проверял `publish`/`verify` как заглушки фазы 2 — заменён на `test_status_stub_and_phase4_component_text` (status 5A; publish без materials → «фаза 4»). Остальные 35 быстрых тестов фазы 2 не менялись и проходят.

## Тесты (быстрые)

Команда (`.venv-tests`): `pytest tests/test_P1_02_publish.py tests/test_P1_02_generate.py tests/test_P1_02_contracts.py tests/test_P1_02_privacy.py -m "not slow" -q`
— **178 passed, 2 deselected in 209.68s** (лог `reports-local/p1-02-3-coder-fast.log`, не коммитится). Дополнительно: `pytest tests/test_ENV34c_p1.py -q -k n6` — 1 passed.
`python site/build_site.py` — rc 0 (`lessons: 24`, `env: lessons 24, slides 503`).

`tests/test_P1_02_publish.py` (13 тестов, все проходят):
- `test_f3_i1_mirror_blob_equality_after_publish` — F3-I1 (независимо: `ls-tree` + `git cat-file blob` sha256), verify rc 0;
- `test_f3_i2_script_and_ci_writers_coexist` — F3-I2 (publish → CI → publish → CI; верхние уровни, lectures/practices целы, personal цел);
- `test_f3_i3_unknown_path_survives_ci_and_verify_warns` — F3-I3 (`NOTES.txt` после CI на месте; verify rc 0, warning «не управляется: NOTES.txt»);
- `test_f3_i4_truth_json_fails_verify_and_publish_touches_no_student` — F3-I4 (verify rc 1 с путём; publish rc 1; 0 новых коммитов Student);
- `test_f3_i5_publish_versions_commits_only_ci_paths_and_is_idempotent` — F3-I5 (diff только CI-пути, автор `github-actions[bot]`, персональный слой цел, повтор без коммита);
- `test_f3_i6_check_outputs_ci_and_personal_layers` — F3-I6 (`allow_personal` True/False);
- `test_tc3_5_push_conflict_on_student_retries_and_keeps_foreign_commit` — TC3-5 (хук `before_push` коммитит `NOTES.txt` в bare Student между коммитом и push; `cycles == 2`, чужой коммит в истории, прежний HEAD — предок, blob-зеркало и verify зелёные);
- `test_retry_a_failed_push_then_repeat_publish_pushes_ahead_commit` — R2-а (сбой push → rc 2, локальный коммит впереди; повторный publish дотолкал без новых изменений);
- `test_retry_b_remote_teacher_commit_is_pulled_fast_forward` — R2-б (новый коммит в bare Teacher с правкой списка → ff-only pull, генерация 4-го, зеркало, verify);
- `test_publish_materials_idempotent_and_dry_run_no_network` — повтор → 0 коммитов в обоих, rc 0; `--dry-run` при заблокированных `socket.socket`/`create_connection`: ни клона Student, ни коммитов, «будет скопировано» до и «уже равно» после;
- `test_autocrlf_true_blob_mirror_still_green` — `GIT_CONFIG_GLOBAL` с `core.autocrlf=true/eol=crlf`: publish rc 0, blob-sha равны, verify rc 0;
- `test_publish_versions_creates_missing_managed_paths_and_empty_student` — Teacher без lectures/README и полностью пустой Student → CI publish rc 0 (pathspec из существующих после копирования; fallback клона пустого bare);
- `test_verify_privacy_and_status_are_still_stubs` — заглушки фазы 3.

## Проверка на реальном экспорте (вспомогательно, не slow-тесты тестера)

- `build_versions._check_outputs(t3-export/student, t3-export/teacher)` и с `allow_personal=True` — ОК (реальный экспорт HEAD `24a72f5c`, собран тестером 3.0).
- Временный мир: фейковый `generate` → `publish --component materials` (без CI) → `publish_versions.main --build .course-tools/work/t3-export` на те же bare → `verify` → `problems: 0, warnings: 0`, rc 0. Это проверка сочетания реального CI-слоя (включая 17 `figures/manifest.json`) с персональным слоем; не заменяет slow TC3-1/TC3-2 тестера с реальными сборками.

## Известные ограничения / вопросы

- `publish --component materials` при `generate` rc 1 (есть строки «сбой») возвращает rc 1 и не начинает зеркало — сознательно, чтобы не публиковать частичный набор; брифом это не оговорено.
- `verify` без CI-слоя (`README.md`/`lectures`/`practices`/… отсутствуют) вернёт rc 1 (`_check_outputs` → «неполный экспорт») — так устроена обязательная часть `_check_outputs`; персональный слой при этом проверяется (F3-I4 работает и в мире без CI: проверка `_check_personal(teacher, None)` до записи).
- `verify` online может создать отсутствующий Student-клон в `.course-tools/work/student` (кэш); репозитории не пишутся. `--offline` этого не делает.
- В отчёте не приводятся тайминги реальных TC3-1/TC3-2: их запускает тестер T3.
- Вопрос ревьюеру: п. 3 отклонений (исключение для `lectures/**/figures/manifest.json`) и п. 2 (`allow_unknown` для verify).
