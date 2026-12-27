# P1-02-2 — отчёт кодера C: фаза 2 (`setup` / `generate`)

**Дата:** 2026-12-27. **База:** main, HEAD `bbc1cc49` (перед коммитом; кодер D
закоммитил `9f381bf9` до моего коммита — его файлы не тронуты). **Коммит:**
`P1-02-2: generate/setup — варианты по списку, реестр assignments.csv, solutions/, students/<ФИО> (фаза 2)`.
Push не делал.

## 1. Что сделано (T2.1–T2.5, T6A.3)

- **T2.1.** `site/generate_and_publish.py` — argparse-CLI: `setup`, `generate`;
  `publish` / `status` / `verify` — заглушки: печать «реализуется в фазе 4 /
  5A / 3+6», код возврата 2 (принимают документированные опции, чтобы
  `publish --component ticket` тоже давал 2 и фразу). Модули:
  `students_list.py`, `course_config.py`, `variants.py`, `registry.py`,
  `teacher_repo.py`. Импорты — через `sys.path` каталога `site/` (не пакет).
- **T2.2.** `teacher_repo.clone_teacher` — `git clone --depth 1 …` в
  `.course-tools/work/teacher`; существующий клон того же URL переиспользуется,
  клон другого URL / не git → rc 2 с пояснением. Коммит от
  `Course tools <course-tools@users.noreply.github.com>`; имя преподавателя
  из `git config user.name` — строкой «Преподаватель: …» в теле коммита.
  Сообщения: «Выдача П1: инициализация курса (YYYY-MM-DD)» (setup),
  «Выдача П1: подготовлено N вариантов (YYYY-MM-DD)» (generate).
  `default_branch` — `refs/remotes/origin/HEAD`, а для пустого bare-клона —
  текущая ветка (иначе clone пустого Teacher не имеет origin/HEAD).
- **T2.3.** `variants.run_build` — subprocess
  `sys.executable -X utf8 -m practice_kit build <case_id> --seed <start>
  --out <внутри .course-tools/work/builds> --reviewer <reviewer из
  practice-kit/reviews/p1-clt-delta-ecom@1.json>`, cwd = корень Source.
  `ensure_variant` — цикл §2.5.1 (пропуск занятых стартов и занятых
  accepted, лог «start N: причина», `used_seeds` = {5100} ∪ seed всех
  `solutions/*/build-info.json`). `install_solution` — раскладка
  `solutions/p1-<seed>/` по §2.4; `install_student` — `students/<ФИО>/`
  (ноутбук + 4 файла data, без truth.json/README). Временные каталоги
  сборок удаляются (сразу после успешного копирования и/или в `finally`).
- **T2.4.** CSV реестра: UTF-8 с BOM, LF, запятая, 22 колонки B.3 в
  фиксированном порядке (`REGISTRY_COLUMNS`); чужой заголовок → rc 2.
  `students_list.read`: BOM/без, CRLF/LF, `#`-комментарии, пустые строки;
  обязательна колонка `ФИО`; ошибки — `StudentListError(message, lines)`.
  Дубликаты по `student_ref` **или** `student_slug` → ошибка с обеими
  строками (T6A.3, N4 — реализовано здесь, в фазе 2).
- **T2.5.** `--dry-run` печатает план (существующие «ФИО → вариант → билет»,
  для новых — «новая строка: …; старт seed …», итог) и ничего не пишет:
  сборщик/сеть/git не вызываются. Коды: 0 (в т.ч. «нет изменений»),
  1 (есть строки «сбой»: остальные обработаны, коммит сделан), 2 (неверные
  входы до любой записи: список, конфиг/secret, практика ≠ П1, нет клона
  Teacher «запустите setup», чужой заголовок реестра, битый manifest).
  Построчный вывод «ФИО → вариант → билет»; итог «подготовлено / уже
  было / сбоев»; предупреждение «в реестре есть, в списке нет: ФИО»;
  предупреждение «кит изменился» при расхождении `manifest.source.commit`.

`course_config.load(path)` — dataclass `CourseConfig` / `PracticeConfig`
(поля брифа + `max_start_tries=40`, `practices[]`), `ConfigError(message,
hint)`; проверки: нет файла, не TOML, `schema != "course-config/1"`,
пустой `secret` («запустите setup»), нет `[[practice]] id="П1"`, время
окон не парсится (ISO, локальное в `timezone` конфига через `zoneinfo`;
aware-значения приводятся к этой зоне), `max_start_tries/window_minutes/
deadline_hours < 1`. «Окно в прошлом» здесь не проверяется (фаза 4).

`registry`: `REGISTRY_COLUMNS`, `read`, `write`, `find(rows, student_ref,
practice, attempt)`, `upsert(rows, fio, practice, attempt=1, /, **fields)`
(существующей строке `фио/практика/попытка` не меняются). `find` сравнивает
`student_ref` после нормализации (в CSV лежит отображаемое ФИО).

`variants`: `PRACTICE_KEYS = {"П1": "p1"}`, `seed_start`, `ticket_for`,
`run_build`, `ensure_variant` (builder инъектируется), а также
`variant_seed`, `collect_used_seeds`, `install_solution`, `install_student`,
`install_student_from_solution` (для повторного generate без сборки).
`ensure_variant` возвращает `VariantResult(seed, reason, starts_tried,
builds_run, manifest, out_dir, log)`; `starts_tried` — просмотренные
кандидаты (включая пропущенные занятые), `builds_run` — вызовы сборщика.

`teacher_repo`: `clone_teacher`, `install_templates` (байт-в-байт, только
недостающие), `set_secret` (точечная текстовая замена значения в строке
`secret = ""` секции `[seeds]`; остальные байты и комментарии не меняются;
возвращает, было ли изменение), `commit_if_changed(repo_root, message,
body) -> sha|None` (проверка `git status --porcelain -z`; `git add -A`
внутри Teacher-клона), `push` (один push, ветка из `default_branch`),
`default_branch`, `teacher_line`, `read_cache`/`write_cache`.

`setup`: clone → шаблоны (если нет) → `secrets.token_hex(32)` при пустом
`secret` (не печатается; `secret` из вывода/ошибок не попадает) → коммит
и push только при изменениях → кэш `.course-tools/teacher.json`
`{"teacher_repo", "setup_at" (ISO с offset)}` → печать
«заполните students_list.csv, проверьте course_config.toml». Повторный
setup: «нет изменений», коммита нет, secret тот же.

`generate` (по строке списка): билет присваивается всегда (при первом
появлении строки; сохраняется) и не зависит от variant; при существующем
`вариант` и совпадающем `seed` в `build-info.json` — использовать как есть
(сравнение `source.commit` с HEAD Source → предупреждение «кит изменился»);
иначе — пересборка с тем же seed (при смене `source.commit` —
`примечание = "кит изменён при пересборке"`); новый — поиск по §2.5.1.
После неудачи — `примечание = "сбой: <причина>"`, вариант пуст, билет и
`создано` заполнены, остальные студенты обрабатываются; следующий запуск
перепробует (при успехе «сбой…» из примечания снимается). `создано` —
`datetime.now(tz).isoformat(timespec="seconds")`, один раз. В конце:
`registry.write`, `commit_if_changed`, при новом коммите — push.
`students/<ФИО>/` пишется в том же прогоне, что и `solutions/<variant>/`.

## 2. Тесты и логи

Логи — `reports-local/p1-02-coder-c/` (каталог git-ignored, не коммичен).

| Команда | Результат |
|---|---|
| `pytest tests/test_P1_02_generate.py -m "not slow" -q` | **36 passed, 2 deselected** (финальный прогон после последней правки — 87.2 c) |
| `pytest tests/test_P1_02_contracts.py tests/test_P1_02_generate.py -m "not slow" -q` | 69 passed, 2 deselected (91.8 c; загрузка модулей не конфликтует с фазой 1B) |
| `pytest tests/test_P1_02_generate.py::test_tc2_1_real_generate_three_and_repeat -q -rA` | **1 passed** (66.5 c; `generate` 3 студентов — **55.0 c**, повторный generate — 0.41 c без коммита) |
| `python site/build_site.py` | rc 0, 34.6 c |

Медленный TC2-5 (70 студентов, реальные сборки) написан, но **кодером не
запускался** — по брифу §2.6 его запускает тестер. Команда:
`pytest tests/test_P1_02_generate.py -m slow -q -s` (оба slow-теста) или
`pytest tests/test_P1_02_generate.py::test_tc2_5_seventy_students_real_builds_under_threshold -q -s`.
Тест печатает фактические секунды, число сборок и среднее на студента,
проверяет ≤ 30 мин (1800 c), 70 строк, 70 уникальных seed, ни одного 5100.

Покрытие быстрых тестов (все — с фейковым сборщиком, bare Teacher на диске):
- F2-I1 двойной прогон на двух Teacher с одинаковым secret (сравнение
  `assignments.csv` без `создано`, `solutions/**`, `students/**` побайтно);
- F2-I2 подмена `seed_start` (monkeypatch): старт 5100 пропущен без
  сборки, accepted в занятом seed → следующий старт; нет двух
  `build-info.json` с одним seed; `variant` ↔ каталог 1:1;
- F2-I3 списки 3 и 70 → у общих студентов равны `вариант` и `билет`;
- F2-I4 повторный generate → «нет изменений», HEAD тот же,
  `commit_if_changed` → None, `создано` и строки те же, сборщик не звался;
- F2-I5 70 студентов, диапазон `p1-01…p1-30`, независимый пересчёт HMAC
  (`ticket|p1|ref|attempt`), `ticket_for` ×30, билет не производное seed;
- F2-I6 `students/<ФИО>/` = ровно `practice.ipynb` + `data/`×4, sha256
  ноутбука = `CANONICAL_STUDENT_NB_SHA256`; тест константы состава
  `solutions/<variant>/` (11 файлов, переименования);
- F2-I7 `socket.socket`/`create_connection` → исключение; generate с
  локальным bare Teacher проходит;
- N1 (добавлен 4-й — чужие байты и строки не изменены), N2 (удалён из
  списка — ничего не удалено, предупреждение, rc 0), N3 (пустой список →
  rc 2, 0 коммитов), N4 (три вида дублей → rc 2, строки 2 и 3, 0
  коммитов), N6 (все 40 стартов падают → «сбой» + причина, rc 1, коммит;
  следующий запуск с рабочим сборщиком перепробует, билет/создано те же),
  N13 (`a/b`, `CON`, `имя.`, 81 символ → rc 2 и «строка 3»);
- `setup`: шаблоны байт-в-байт, secret 64 hex и не в stdout/stderr,
  изменилась только строка secret (комментарий сохранён), автор коммита
  Course tools, тело с «Преподаватель: …», push в bare, кэш с offset;
  повтор → без коммита; чужой клон в `.course-tools/work/teacher` → rc 2
  и клон не тронут;
- заглушки `publish/status/verify` → rc 2 и «реализуется в фазе N»;
- `--dry-run` (пустой и после generate): план, «старт seed», «новая
  строка», ничего не записано, git/сборщик не тронуты;
- `course_config.load` (ошибки и успешная загрузка), `students_list.read`
  (BOM/CRLF/комментарии/номера строк, только колонка ФИО), `registry`
  (22 колонки, BOM+LF, roundtrip, find/upsert);
- пересборка существующего варианта с тем же seed при несовпавшем seed в
  `build-info.json`: variant не меняется, `source.commit` сменился →
  «кит изменился» и `примечание = "кит изменён при пересборке"`;
  reuse-as-is сборщика не вызывает.

F2-I7 соблюдается и в продукте: `generate` не использует `urllib`/`socket`,
сеть — только `git push` в origin (локальный bare в тестах).

## 3. Факты о реальной сборке

Пробная реальная сборка `--seed 5103` (`.course-tools/work/probe-build`,
git-ignored) — дерево комплекта из **19 файлов**:

```
assessment.md, data/{assignments.csv,orders.csv,plan.json,sessions.csv,truth.json},
manifest.json, numbers.json, numbers.md, practice.ipynb, report.md, rubrics.md,
student/{practice.ipynb, data/{assignments.csv,orders.csv,plan.json,sessions.csv}},
tickets.md, tickets.toml
```

`solutions/p1-<seed>/` после `install_solution` — **11 файлов** (константа
`SOLUTION_TREE` в тесте): `build-info.json`, `numbers.json`, `numbers.md`,
`report.md`, `rubrics.md`, `teacher-solution.ipynb`,
`data/{assignments.csv,orders.csv,plan.json,sessions.csv,truth.json}`.
`students/<ФИО>/` — 5 файлов: `practice.ipynb` + `data/`×4 (без README,
без truth.json). В реальной сборке `data/<4>` корня и `student/data/<4>`
побайтно равны — поэтому повторный `generate` (reuse) не меняет байты
`students/` при перекопировании data из `solutions/`.

Контроль SHA: student-ноутбук seed 5103 = `52ab5194…` (= `CANONICAL_STUDENT_NB_SHA256`);
teacher-ноутбук seed 5103 = `8f3c80fa0aac634022bb10b63f024a81d3d121b91b5dbd2dbe2d05c5e8daf835`
≠ `ec31a257…` (канонический teacher — только seed 5100). В прогоне TC2-1
(seed задан случайным secret из setup, поэтому варианты от прогона к
прогону другие) teacher-solution sha256: `47597e9e…`, `aee6f6fa…`,
`d82ad625…`; student-ноутбук у всех — канонический.

## 4. Отклонения от брифа / решения, требующие внимания

1. **Бриф §2.6 (TC2-1) против спеки: `teacher-solution.ipynb` НЕ равен
   `CANONICAL_TEACHER_NB_SHA256`.** В брифе сказано «`teacher-solution.ipynb`
   sha256 = `CANONICAL_TEACHER_NB_SHA256`», но спека требует этого только
   для student-ноутбука (F2-I6), а §1.1 и F1-I9 утверждают, что teacher-ноутбук
   (числа/разборы/outputs) зависит от seed; канонический SHA — для seed 5100,
   который никогда не назначается (P-Inv: резерв). Действовал по спеке:
   проверяю `sha256(teacher-solution.ipynb) == build-info["notebook_sha256"]`
   (и 34 ячейки), а также `!= CANONICAL_TEACHER_NB_SHA256` в slow-тесте.
   Прошу архитектора поправить формулировку брифа/ожидание тестера.
2. **Дополнительный keyword у `course_config.load`**: `load(path, *,
   require_secret=True)`; `setup` вызывает с `False` до заполнения secret.
   `load(path)` по умолчанию ведёт себя по брифу.
3. **Тестовые хуки в CLI**: `main(argv, *, root=None, builder=…)` и
   `cmd_generate(args, root, builder)`. `root` — каталог с `.course-tools`
   (по умолчанию корень Source), `builder` — сборщик (по умолчанию
   `variants.run_build`). В реальном CLI это не меняет поведение; нужно
   для быстрых тестов без реальных сборок и для изоляции от рабочего
   `.course-tools/work/teacher`.
4. **`.course-tools/work/teacher` — рабочее место преподавателя.** `generate`
   коммитит все изменения Teacher-клона (`git add -A` внутри клона), поэтому
   правка `students_list.csv`, сделанная в этом клоне, входит в тот же
   коммит «Выдача П1: подготовлено …». Отдельного `git pull`/обновления
   клона в фазе 2 нет (брифом не задано). Прошу подтвердить, что это
   ожидаемая модель (иначе понадобится явный источник правды для списка).
5. **`tmp_path` вместо `.course-tools/test-work/` (Приложение C спеки).**
   Бриф §2.6 прямо предписывает `tmp_path`; на этой машине
   `tempfile.gettempdir()` откатывается в cwd, поэтому pytest кладёт
   `tmp_path` в `pytest-of-Ivano/` внутри клона Source (каталог в
   `.gitignore`), т. е. вне системного `%TEMP%`. Bare-репозитории в
   `tmp_path` работают, git-статус Source не загрязняется. Если тестер
   принципиально ждёт `.course-tools/test-work/` — это правка только
   фикстуры World.
6. **Выбор при битом `solutions/*/build-info.json`**: `collect_used_seeds`
   → `VariantError` → rc 2 до записи (а не молчаливый пропуск). Пустой
   каталог без `build-info.json` пропускается (не входит в used_seeds).
   Пересборка с тем же seed срабатывает, если `build-info.json` отсутствует
   или `seed` в нём не равен варианту.
7. **`примечание`**: «сбой: <причина>» (перезаписывает прежнее), при
   успехе снимается только если начиналось с «сбой»; «кит изменён при
   пересборке» ставится только на ветке пересборки при расхождении
   `source.commit`; при reuse-as-is — только предупреждение в stdout.
8. **`clone_teacher`** для существующего клона сверяет `remote.origin.url`
   с URL (точное совпадение или тот же локальный путь); `--depth 1` для
   локального bare git игнорирует (предупреждение git в stderr, rc 0) —
   для сетевого GitHub глубина соблюдается.

## 5. Известные ограничения (осознанно, по фазам)

- Один `git push` без retry и без цикла «клон → изменение → коммит → push»
  (T3.4 — фаза 3). Если push не удался после коммита, локальный коммит
  остаётся в клоне, а следующий запуск увидит «нет изменений» и повторно
  push не сделает — это лечится в фазе 3 (retry); в фазе 2 не реализовано.
- `publish/status/verify`, `--student/--attempt`, README студента, ссылки
  voice, зеркало в Student, проверки видимости (6A) — не этой фазы:
  `publish/status/verify` — заглушки rc 2; `generate` Student не трогает,
  ссылок не создаёт (как требует бриф).
- Проверки «окно в прошлом»/`deadline_hours ∈ [1,24]` — фаза 4; здесь
  только парсинг и положительность.
- `generate` не проверяет `practice.version` конфига против manifest;
  один supported `практика = П1` (`PRACTICE_KEYS`), `--attempt` не входит
  в фазу 2 (попытка всегда 1).
- Одно «окно» и один `case_id` на практику П1; П2–П7 не поддержаны.

## 6. Вопросы

1. Подтвердить п. 4.1 (teacher-solution = sha сборки, не канонический) и
   поправить бриф/проверку тестера.
2. Подтвердить п. 4.4 (коммит правок списка из Teacher-клона вместе с
   generate) или назвать ожидаемый способ доставки правок списка в клон.
3. Нужен ли `generate`-пуш, если в клоне уже есть незапушенные коммиты
   (после сбоя push) до фазы 3? Сейчас — нет (см. §5).

## 7. Файлы (только мои; явный список для `git add --`)

```
site/generate_and_publish.py
site/students_list.py
site/course_config.py
site/variants.py
site/registry.py
site/teacher_repo.py
tests/test_P1_02_generate.py
reports/coder-P1-02-2.md
```

Чужие файлы (`site/git_host.py`, `site/privacy.py`,
`tests/test_P1_02_privacy.py`, `reports/coder-P1-02-6a.md` — кодер D) в мой
коммит не входят; после `git show --stat --oneline HEAD` сверяю список.
