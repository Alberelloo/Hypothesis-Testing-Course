# P1-02-1b — отчёт кодера B (DeepSeek Flash)

**Дата:** 2026-12-27 · **Ветка:** `main` локально, без push.
**HEAD:** на старте `be864556`; затем архитектор добавил `b3e363d4` («P1-02: уточнить инварианты фазы 1») и уточнение §2.9.1 в рабочем дереве (решение GLM через lead); родитель этого коммита — `32fa2acc` (P1-02-1a, кодер A).
**Коммит:** один, `P1-02-1b: константы managed-путей, шаблоны преподавателя, pipeline.json П1, .gitignore`.

Файлы этого коммита (только мои; правки кодера A и архитектора в общем рабочем дереве не коммитил):

- `site/course_paths.py` (новый)
- `site/teacher_setup/students_list.csv` (новый)
- `site/teacher_setup/course_config.toml` (новый)
- `site/teacher_setup/student_README_template.md` (новый)
- `docs/design/voice-defense/pipelines/voice-p1-cpt-delta/pipeline.json` (новый)
- `docs/design/voice-defense/pipelines/voice-p1-cpt-delta/role-voice-ticket.md` (новый)
- `docs/design/voice-defense/pipelines/voice-p1-cpt-delta/texts-assignment-ticket.md` (новый)
- `tests/test_P1_02_contracts.py` (новый)
- `.gitignore` (+ `.course-tools/`)
- `reports/coder-P1-02-1b.md` (этот отчёт)

Запретных путей (site/build_versions.py, site/publish_versions.py, `.github/workflows/*`,
`practice-kit/**`, `1. Дизайн и анализ экспериментов/**`, П2–П7) не касался. Зависимостей не
добавлял (только stdlib).

## Что сделано

### B1. `site/course_paths.py`

Только stdlib (`unicodedata`), без I/O.

- Константы ровно по брифу: `STUDENT_CI = {"README.md", "lectures"}`,
  `STUDENT_TEACHER = {"students"}`, `TEACHER_CI = {"README.md", "lectures", "practices",
  "tickets", "voice", "assessment"}`, `TEACHER_TEACHER = {"students_list.csv",
  "course_config.toml", "assignments.csv", "students", "solutions"}`,
  `TOP_ALLOWED_STUDENT = STUDENT_CI | STUDENT_TEACHER`,
  `TOP_ALLOWED_TEACHER = TEACHER_CI | TEACHER_TEACHER`.
- `student_ref(name)`: NFKC → strip → схлопывание всех пробельных серий в один пробел →
  нижний регистр → `ё→е`. Порядок «lower, затем ё→е» выбран, чтобы `Ёлкина` давала `елкина`
  (иначе заглавная `Ё` осталась бы `ё`); результат для примеров F1-I5 совпадает.
- `validate_folder_name(name)`: `ValueError` с причиной на пустое имя; длину > 80; символы
  `<>:"/\|?*`; управляющие символы (Unicode `Cc`, включая C0/DEL); точку или пробел в конце;
  зарезервированные Windows имена `CON PRN AUX NUL COM1…COM9 LPT1…LPT9` без учёта регистра
  (проверяется основа до первой точки — `CON.txt` тоже отклоняется). Успех → `None`.
- `student_slug(student_ref)`: нормализованный `student_ref`, каждая серия пробелов → один
  дефис, кириллица сохраняется (`"иванов  иван иванович"` → `"иванов-иван-иванович"`); длина
  ≤ 128 (при допустимом имени папки ≤ 80 выполняется; длиннее — `ValueError`, а не обрезка,
  чтобы не склеивать разных студентов).
- `variant_id(practice, seed)` → `<practice>-<seed>` (`p1-5103`).
- `assignment_id(course, practice, student_ref, attempt)` →
  `<course>-<practice>-<student_slug(student_ref)>-<attempt>`:
  `aith2027-p1-иванов-иван-иванович-1`. Принимает и ФИО, и уже готовый слаг.
- `is_teacher_only_path(path)`: путь нормализуется (`\` → `/`, `./`, пустые сегменты),
  регистр не важен. `True` для любого компонента: `solutions`, `check`, `solution`,
  `students_list.csv`, `course_config.toml`, `report.md`, `manifest.json`, `build-info.json`,
  `assessment.md`, префиксов `tickets*`, `truth*`, `rubrics*`, `numbers*`; и для **корневого**
  `assignments.csv`. Учебный `students/<ФИО>/data/assignments.csv` → `False`.
  Это консервативная проверка «по имени» для будущего `verify` (не сам `verify`).

### B2. Шаблоны `site/teacher_setup/`

- `students_list.csv` — UTF-8 **с BOM** (`EF BB BF`), запятая, LF, заголовок
  `ФИО,группа,примечание` и 3 строки-примера дословно из B.1.
- `course_config.toml` — по B.2 с русскими комментариями: `schema = "course-config/1"`,
  `course = "aith2027"`, `timezone = "Europe/Moscow"`, репозитории, `privacy.
  allow_public_student_repo = true` (комментарий «только на тестовый период»),
  `seeds.secret = ""`, `max_start_tries = 40`, `[[practice]]` П1 (`case_id`, `version = 1`,
  `tickets = 30`), `[practice.ticket]` (`window_start`, `window_minutes = 10`),
  `[practice.case]` (`issue_at`, `deadline_hours = 8`), `[voice]`.
  **Отклонение от буквы B.2 (согласовано, см. ниже):** строковый ключ кейса назван
  `case_id`, а не `case`.
- `student_README_template.md` — текст B.5 (все 6 ключей `{fio}`, `{ticket_url}`,
  `{window_start}`, `{window_end}`, `{case_url}`, `{deadline}`), плюс HTML-комментарий с
  правилом замены пустых ссылок текстами-заглушками по §2.7. Слов «solution», «truth»,
  «рубрика» нет; `str.format` с шестью ключами проверен тестом.
- Эти три файла лежат только в `site/teacher_setup/` и в `site/version_export/teacher/`
  отсутствуют (проверено тестом).

### B3. `pipeline.json` + билетные черновики

- `docs/design/voice-defense/pipelines/voice-p1-cpt-delta/pipeline.json`:
  `schema == "voice-pipeline/1"`, `practice == "p1-clt-delta"`, ключи `ticket`, `case`.
- **Кейс — дословно из существующих `*.md`:** `role_prompt` ← `role-voice.md`,
  `verifier_model.role_prompt` ← `role-verifier.md`, `consent_text` ← `texts-consent.md`,
  `processing_text` ← `texts-processing.md`, `assignment_text` ← `texts-assignment.md`.
  4 критерия кейса: `id/label` (`approach/conditions/artifact/decision` — метки дословно из
  таблицы `criteria-verifier.md`), `levels == [0, 1, 2]` (целые), а тексты уровней —
  в дополнительном поле `descriptions` (`{"0": …<br>…"2": …}`) дословно из
  `criteria-verifier.md`. В B.4 показан только `levels: [0,1,2]`; отдельного поля для
  дословных дескрипторов в схеме нет, поэтому добавлено `descriptions` — без него
  «содержательные тексты перенести дословно» не выполнить.
- **Билет — новый черновик §2.9.1 (В-17).** Добавлены два md-файла с H1:
  `role-voice-ticket.md` и `texts-assignment-ticket.md`. H1 — точные заголовки GLM с
  «черновик … статус: draft … В-17». Тела файлов побайтно равны блокам кода §2.9.1.
  В JSON: `ticket.status = "draft"`; `ticket.dialog_model.role_prompt` = тело
  `role-voice-ticket.md`, `"source": "role-voice-ticket.md"`;
  `ticket.dialog_model.probing_static` = блок §2.9.1 дословно;
  `ticket.verifier_model.role_prompt` = блок §2.9.1 дословно, `"source":
  "specs/P1-02.md#2.9.1"`; `ticket.pipeline.assignment_text` = тело
  `texts-assignment-ticket.md`, `"source": "texts-assignment-ticket.md"`.
  `consent_text`/`processing_text` билета = те же `texts-consent.md`/`texts-processing.md`,
  что у кейса. `question_bank` в JSON отсутствует.
- Лимиты и типы файлов: билет — `max_turns = 8`, `max_duration_s = 420`,
  `allowed_file_types = ["txt"]`, критерий `{"id": "answer", "label": "Ответ на билет",
  "levels": [0, 5, 10]}`; кейс — `max_turns = 40`, `max_duration_s = 1800`,
  `allowed_file_types = ["ipynb", "md", "txt", "csv"]`.
- `provider/model_id/voice/language` — см. отдельный раздел ниже.

### B4. `.gitignore`

Добавлен `.course-tools/` (с комментарием «локальное состояние скрипта преподавателя»).

### B5. `tests/test_P1_02_contracts.py`

33 теста (33 passed). Покрытие:

- **F1-I5:** `student_ref` (примеры из брифа + NBSP/табы/повторы пробелов), `student_slug` и
  `assignment_id` (включая пример из §2.2), `validate_folder_name` — отклонение
  `a/b`, `x:`, `CON`, `имя.`, пустое, 81 символ, `имя `, `a<b`, `a"b`, `a\b`, `\x01`, `\x7f`,
  `con`, `COM1`, `lpt9`, `NUL.txt`; принимает `Иванов Иван Иванович`, 80 символов;
  `variant_id`; таблица `is_teacher_only_path` (teacher-only и разрешённые пути, включая
  `data/assignments.csv`).
- **F1-I6:** константы равны §2.8, пересечения пусты, объединения равны `TOP_ALLOWED_*`.
- **F1-I7:** CSV (BOM, LF, запятая, `ФИО`, 3 строки), конфиг (`tomllib`; `secret == ""`;
  `window_start < window_start + window_minutes`; `deadline_hours ∈ [1, 24]`, `issue_at`
  разбирается как местное время), `pipeline.json` (schema; 4 критерия кейса с
  `levels == [0,1,2]`; метки и дескрипторы есть в `criteria-verifier.md`; билетные
  критерии `[0,5,10]`; лимиты/типы файлов; нет `question_bank`; непустые строковые поля),
  побайтное равенство промптов/assignment_text телам md, `ticket.status == "draft"`,
  `source`-поля, `probing_static` и верификатор билета = блокам §2.9.1, README-шаблон
  (6 ключей, `str.format`, нет запрещённых слов, есть тексты-заглушки), шаблоны вне
  CI-экспорта Teacher.
- **B4:** `.course-tools/` есть в `.gitignore`.

`test_f1_i7_ticket_draft_texts_and_status` читает §2.9.1 из `specs/P1-02.md` (эта правка
спеки — в рабочем дереве архитектора, не в моём коммите; на коммите без неё тест упадёт на
поиске блока). На рабочем дереве с §2.9.1 — зелёный.

## Как `build_versions.py` копирует папку (только чтение)

`site/build_versions.py:96-106` (`_assemble_teacher`) обходит `pipeline.glob("*.md")`,
пропускает только `README.md` и `shutil.copy2` переносит остальные `*.md` в
`teacher/voice/pipelines/<имя>/`. Значит, новые `role-voice-ticket.md` и
`texts-assignment-ticket.md` уедут в CI-экспорт Teacher (это допустимо по §2.9.1:
преподаватель видит промпт экзаменатора); `pipeline.json` не копируется (не `*.md`).
Тестов, считающих число/состав файлов этой папки, в `tests/` нет (grep по
`voice-p1-cpt-delta` находит только мой тест); ничего обновлять не пришлось.
`site/build_versions.py` не менял.

## Проверка перед коммитом

| Команда | Результат |
|---|---|
| `python site/build_site.py` | **rc 0** (хвост лога: `lessons: 24`, `playbook pages: 5`, `bank pages: 9`, `env: lessons 24, slides 503`) |
| `python -m pytest tests/test_P1_02_contracts.py -q` | **33 passed** in 0.47–0.53 s |
| `python -m pytest tests/test_P1_02_contracts.py tests/test_ENV34a.py tests/test_ENV34c_p1.py tests/test_B01.py -q -m "not slow"` | **601 passed, 4 skipped, 4 failed**; те же 4 падения `test_B01` воспроизведены на worktree `b3e363d4` без моих изменений (предсуществующие, из-за кодировки вывода git на этой машине) → новых красных нет |
| `pytest tests/ -m "not slow"` | полный набор не доведён: по указанию lead остановлен на ~22% (см. ниже); вердикт «новых красных нет» по полному набору — за тестером T1 |

### Полный прогон `pytest -m "not slow"`

Полный «not slow» шёл в фоне (`pytest tests/ -q -m "not slow"`, TEMP/TMP/TMPDIR =
`site_out/p1-02-1b/tmp`, лог `reports-local/p1-02-1b-pytest-notslow.log`). По указанию lead
он остановлен на ~22%, чтобы не блокировать волну 1; полный «not slow» с baseline отдельно
снимет тестер T1. Вердикта «полный not slow без новых красных» в этом отчёте поэтому нет.
Замечено попутно: запуск `pytest -m "not slow"` без аргумента `tests/` пытается собирать
устаревшие копии в `pytest-of-Ivano/` (4048 ошибок коллекции, к моим файлам отношения не
имеют) — правильная команда с явным `tests/`.

## Отклонения от буквы спеки / решения (подтверждены lead/GLM)

1. **B.2: `case` → `case_id`.** Буквальный B.2 не парсится `tomllib`: в `[[practice]]` строковый
   `case = "p1-clt-delta-ecom"` и таблица `[practice.case]` — «Cannot overwrite a value».
   Переименовал строковый ключ в `case_id`; таблицу `[practice.case]`
   (`issue_at`, `deadline_hours`) оставил. F1-I7 «шаблоны парсятся `tomllib`» иначе
   невыполним. GLM подтвердил как канон.
2. **`assignment_id` + `student_slug`.** §2.2: формула `<course>-<practice>-<student_ref>-
   <attempt>`, но пример — с дефисами (`aith2027-p1-иванов-иван-иванович-1`), при том что
   `student_ref` содержит пробелы. Сделал публичную `student_slug(student_ref)` (каждая
   серия пробелов → один `-`, кириллица сохраняется, ≤ 128) и `assignment_id` через неё.
   GLM подтвердил как канон.
3. **Билетные тексты — §2.9.1, статус `draft` (В-17).** В `role-voice.md`/`texts-assignment.md`
   билетного варианта не было; архитектор добавил §2.9.1 с текстами и H1. Сделал новые
   `role-voice-ticket.md`/`texts-assignment-ticket.md`, `ticket.status = "draft"`, `source`.
   Тексты — авторский черновик архитектора, не мои формулировки; согласование с заказчиком
   до живого прогона 5A. После правки — `status: "approved"` и перегенерация JSON.
4. **`descriptions` у критериев кейса** — дополнительное поле к `levels: [0,1,2]`, чтобы
   дословные тексты уровней из `criteria-verifier.md` были в машинном манифесте
   (B.4 показывает только `levels`; другого места для них нет).
5. **`is_teacher_only_path`** — по компонентам пути без учёта регистра; корневой
   `assignments.csv` отличается от учебного `data/assignments.csv`; префиксы
   `tickets*`/`truth*`/`rubrics*`/`numbers*` проверяются у любого компонента (в т.ч.
   каталога) — консервативно, для проверки утечек.
6. **Билетные `dialog_model.provider/model_id/voice/language`** — см. следующий раздел:
   `model_id: "TBD"`, остальные — из конфигурации/дефолтов сервиса (действующих пайплайнов
   курса в репозитории сервиса нет).

## Источник `provider/model_id/voice/language`

Смотрел **только чтением** `C:\Users\Ivano\Desktop\voice-defence` (ветка рабочего дерева
`loadtest/70` `8410613`, `main` `97e7b2e`; между ними отличия только в
`student_ws.py`/loadtest-скрипте/доке — к настройкам моделей отношения не имеют).
**Действующих пайплайнов курса в репозитории сервиса нет:** `seed_admin`
(`app/security.py:40-53`) создаёт только администратора из env; папки/скрипта с seed
моделей нет; `reports-local/p1-02-context-voice.md` §2.3 фиксирует то же. Локальная БД
стенда `vd-postgres` (только SELECT) содержит лишь тестовые фикстуры (`D`/`V`/`P`,
verifier provider `test`, `test-model`) — не курсовые пайплайны.

| Поле JSON | Значение | Откуда |
|---|---|---|
| `dialog_model.provider` (билет и кейс) | `yandex_realtime` | `.env`: `YANDEX_REALTIME_URL` заполнен (Yandex Realtime), `QWEN_API_KEY` пуст и `QWEN_REALTIME_URL` пуст → Qwen не настроен; README §«Голосовые провайдеры» (строки 140–150): для двунаправленного диалога — Yandex Realtime, модель `speech-realtime-max-tts-live` |
| `dialog_model.language` | `ru-RU` | дефолт `DialogModelIn.language` (`app/routers/admin_dialog_models.py:28`) и колонки (`app/models.py:51`); B.4 спеки |
| `dialog_model.voice` | `denis` | дефолт формы админки для новой DialogModel (`app/static/admin.js:806`, `value="denis"`) и подсказка там же: «Для Yandex-агента сейчас проверен голос denis». В `.env` голос не задаётся |
| `dialog_model.model_id` | `TBD` | **не определено однозначно:** поле `DialogModel.model_id` необязательно (`admin_dialog_models.py:25-26`), Yandex-адаптер его не использует — модель сидит в `YANDEX_REALTIME_URL` (`…/speech-realtime-max-tts-live/latest`, README:142–148); реальных пайплайнов, где был бы введён `model_id`, нет |
| `verifier_model.provider` | `deepseek` | README:152–160: «укажите провайдера `deepseek` и модель `deepseek-chat`»; `.env`: `LLM_PROVIDERS` содержит только `deepseek` |
| `verifier_model.model_id` | `deepseek-chat` | `.env`: `LLM_PROVIDERS` → `default_model: "deepseek-chat"`; README:157–160 |

Итог: `model_id` диалоговой модели остался `TBD` (заменять, когда появится реально
заведённый пайплайн/решение архитектора); остальные значения — из локального `.env`,
README и дефолтов формы админки, а не из «уже настроенных действующих пайплайнов»
(их в репозитории нет). Сервис не менял.

## Вопросы / что дальше

- **В-17:** `role-voice-ticket.md` и `texts-assignment-ticket.md` — черновик; заказчику
  согласовать до живого прогона 5A. После согласования `ticket.status → "approved"`,
  JSON перегенерировать дословно (писал одноразовым скриптом в `reports-local/`,
  он git-ignored).
- `dialog_model.model_id = "TBD"` — заполнить, когда станет известен настроенный пайплайн.
- Правка §2.9.1 в `specs/P1-02.md` — в рабочем дереве (не в моём коммите); мой тест
  сверяет `probing_static`/верификатор билета с ней.
