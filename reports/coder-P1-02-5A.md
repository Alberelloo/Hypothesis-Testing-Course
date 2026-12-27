# P1-02-5A-1 — кодер D: голосовой клиент V0, ensure_pipelines, `[voice]`, FakeVoice/stub, контракт

**Дата:** 2026-12-27. **База:** main `e96f58dd`. **Роль:** кодер D, волна 5A, шаг 5A-1 (библиотека, **без встраивания в CLI**).
**Коммит:** `P1-02-5A-1: voice_client/voice_pipelines/config + FakeVoice/stub + контракт` (сообщение — по указанию lead; в брифе §2 было более длинное). Не push.
**Бриф:** `reports-local/p1-02-briefs-step5.md` §2 (5A-1), решения D5A-1…D5A-12; спека `specs/P1-02.md` §2.9, фаза 5A (T5A.1, T5A.2, T5A.5, T5A.6; F5A-I1, I3, I5, I8, I9), Приложение A.1, B.4.
**Не сделано намеренно:** `site/generate_and_publish.py` не трогал (встраивание — 5A-2); `status`, `publish`, `verify` в CLI не менялись.

## Файлы

| Файл | Что |
|---|---|
| `site/voice_client.py` | переписан: `VoiceError(code/kind, message)`, `VoiceClient` Protocol V0, `VoiceServiceClient` (urllib, JSON, timeout 30 с, ленивый login, Bearer, ретраи login/GET 1+3 × 1/2/4 с, POST ссылок — одна попытка), `build_voice_client(config)`, `V1_NOT_IMPLEMENTED_WARNING`; сохранены `VOICE_NOT_CONFIGURED` и `NoVoiceClient.create_ticket_link/create_case_link` фазы 4 (плюс новые методы Protocol, без `[voice]` → `VoiceError("voice_not_configured")`) |
| `site/voice_pipelines.py` | **новый**: `Pipelines`, `find_pipeline_dir`, `load_pipeline_spec`, `load_ticket_cards`, `skeleton_id_for_case`, `practice_slug`, `strip_meta`, `hash8`, `ticket_hash_input`, `pipeline_name`, `build_model_payloads`, `build_pipeline_payload`, `probing_instructions`, `ensure_pipelines`, `find_orphans`, `link_state`, `map_status` |
| `site/course_config.py` | `VoiceConfig`; `CourseConfig.voice: VoiceConfig | None`; `_parse_voice`: `base_url`, `api_level` (`auto`/`v0`; `v1` → `ConfigError` «клиент V1 … не реализован»), `admin_user_env`, `admin_password_env`, `student_base_url` (default = `base_url`); без `[voice]` → `None` |
| `site/teacher_setup/course_config.toml` | одна закомментированная строка-подсказка `# student_base_url = ...` (ключ не добавлен; `test_f1_i7_course_config_template` цел) |
| `tests/p1_02_fake_voice.py` | **новый**: `FakeVoiceClient` (in-memory Protocol, состояние, счётчики `calls`/`counts`/`posts`, режимы `fail_connection`, `link_errors[n]="timeout"|"500"`, `revoke_conflict`, `v1_supported`, `add_session`), `StubVoiceServer` (ThreadingHTTPServer на `127.0.0.1:0` в потоке, stateful V0, пишет `requests`, `fail_next`, `link_failures`, `revoke_conflict`, `add_session`), `load_site_module` |
| `tests/fixtures/voice_v0/contract.json` | **новый**: 12 обменов (login; list/create dialog-models; list/create verifier-models; list/create pipelines; create_link/list_links/revoke; list/get sessions), токены-заглушки `TESTTOKEN…`, обезличено (UUID/ФИО тестовые; тексты pipeline.json/карточки — настоящие), `field_map` D5A-6, `service_gaps`, примеры ошибок 401/409 |
| `tests/test_P1_02_voice.py` | **новый**: 16 тестов (см. ниже) на FakeVoice и stub-сервер, без внешней сети |
| `reports/coder-P1-02-5A.md` | этот отчёт |

Запрещённые файлы не тронуты: `site/generate_and_publish.py`, `registry.py`, `teacher_repo.py`, `privacy.py`, `git_host.py`, `course_paths.py`, `build_versions.py`, `variants.py`, `students_list.py`, `windows.py`, `student_readme.py`, шаблон README, `docs/**`, `practice-kit/**`, `specs/**`, `.github/**`, чужие тесты — без изменений. Новых зависимостей нет.

## Что реализовано

### `voice_client.py` (T5A.1, T5A.5)

- `VoiceServiceClient(base_url, *, student_base_url=None, api_level="auto", admin_user_env=..., admin_password_env=..., timeout=30, sleep=None, env=None)`.
- Методы Protocol: `login`, `list_models(kind)`, `create_model(kind, payload)`, `list_pipelines`, `create_pipeline`, `create_link(pipeline_id, *, student_label, expires_at)`, `list_links`, `revoke_link`, `list_sessions(pipeline_id)`, `get_session(session_id)`, `probe_api_level()`.
- Пагинация `{items,total}`: `limit=100`, `offset=0,100,…` (client-side) для моделей/пайплайнов/ссылок/сессий.
- Ленивый `login`: `POST /api/v1/admin/login {"email","password"}` → `{"token"}` (принимается и `access_token` — Приложение A.1); `Authorization: Bearer` только после login; `User-Agent: hypothesis-course/p1-02`.
- Таймаут 30 с уходит в `urllib.request.urlopen(..., timeout=30)` (проверено spy в тесте).
- Повторы: `login` и GET — 1 попытка + 3 повтора, паузы 1/2/4 с, на сетевые ошибки/таймаут и 5xx; 4xx не повторяется никогда. `POST …/links` — ровно одна попытка; сетевой сбой/таймаут → `VoiceError(kind="unknown")` (D5A-4). Прочие POST (модели/пайплайн/revoke) тоже без повторов; сетевой сбой на POST → `unknown`.
- `create_link`: тело **ровно** `{"count": 1, "student_labels": [ФИО], "expires_at": ISO}`; возвращает `{id, url, status, expires_at}`, `url` относительный (`/i/…`) → `student_base_url.rstrip("/") + url`.
- `revoke_link`: `POST /api/v1/admin/links/{id}/revoke`, 409 → `VoiceError("voice_revoke_conflict")`.
- `probe_api_level`: `GET /openapi.json` (без auth/login), рекурсивный поиск ключа `external_ref` → `"v1"`, иначе `"v0"`.
- Ошибки: `VoiceError(code, message)`, есть алиас `kind` (`VoiceError(kind="unknown")` из брифа/спеки). Тексты: `voice_auth` (login/401), `voice_network` (GET после ретраев), `voice_http`, `voice_response`, `voice_revoke_conflict`, `voice_usage`, `voice_payload`, `voice_pipeline`, `unknown`, `voice_not_configured`. Токен/JWT/пароль не попадают в `repr`/`str` клиента и в тексты ошибок; клиент ничего не печатает. Ответ `message` сервера в ошибки **не эхо-выдаётся** (только короткий машинный `error.code`), поэтому чужие секреты в теле ответа не протекают.
- `repr`: `VoiceServiceClient(base_url='…')` (только URL, без токена/пароля).
- `build_voice_client(config)`: `CourseConfig`/`VoiceConfig` с `voice` → `VoiceServiceClient`; `voice is None` → `NoVoiceClient`. `NoVoiceClient` сохраняет фазу 4: те же `create_ticket_link`/`create_case_link`, печать `VOICE_NOT_CONFIGURED` один раз, `None`; новые методы поднимают `VoiceError("voice_not_configured")` (в 5A-2 при `voice is None` их не зовут).

### `voice_pipelines.py` (T5A.2, T5A.4, D5A-5…D5A-11)

- **D5A-5.** `strip_meta` (рекурсивно убирает `source`/`status`), `hash8` (sha256 канонического JSON `sort_keys`, `ensure_ascii=False`, компактные разделители, первые 8 hex), `ticket_hash_input` = `{ticket: секция без метаданных, card: {id, question, hints, criteria}}`, `pipeline_name(course,slug,kind,ticket_id,hash8)`: билет `<course>-<slug>-ticket-<ticket_id>-<hash8>`, кейс `<course>-<slug>-case-<hash8>`; `practice_slug("p1-clt-delta") == "p1"`. 30 карточек → 30 разных hash8; `source`/`status` не влияют; правка текста меняет.
- **D5A-7.** `find_pipeline_dir(root, skeleton_id)` сканирует `docs/design/voice-defense/pipelines/*/pipeline.json`, требует ровно одно совпадение `practice == skeleton_id` (0/2 → `VoiceError`). `load_pipeline_spec(root, skeleton_id=None)`; `skeleton_id_for_case(root, case_id)` читает `practice-kit/cases/<case_id>/case.toml` → `skeleton`; `load_ticket_cards(root, skeleton_id)` читает `tickets.toml`. (Последние два — добавка, чтобы 5A-2 не изобретал путь от `case_id` к skeleton id.)
- **D5A-6.** `build_model_payloads(kind, section, card)` → `(dialog_payload, verifier_payload)` без `name`; `build_pipeline_payload(name, section, dialog_id, verifier_id)`. Тексты `role_prompt`/`consent_text`/`processing_text`/`assignment_text`/вопрос — побайтно из `pipeline.json`; `probing_instructions` = `probing_static` + hints карточки + «Якоря ответа (не зачитывать): 0: … / 5: … / 10: …» + «Уточнения формулируйте сами…». Уровни критериев билета — из карточки (`{level, description}`); кейса — из `descriptions` секции. Имена полей — по `openapi.json`: `DialogModelIn`, `VerifierModelIn`, `PipelineIn`, `CriterionLevel.description`, `QuestionItem {id,text}`, `LinkGenerateRequest`.
- **`ensure_pipelines(client, *, course, spec, cards=None, kinds=("ticket","case"), cache_path=None) -> Pipelines`**: каждый вызов листает `list_models("dialog")`, `list_models("verifier")`, `list_pipelines()`; создаёт недостающее диалог → верификатор → пайплайн; существующее по имени не пересоздаёт; никогда PUT/DELETE. `Pipelines(course, slug, ticket{ticket_id: pipeline_id}, case, names{name: id})`. Кэш — `teacher_repo.read_cache/write_cache` в `cache_path` (`.course-tools/teacher.json["voice_pipelines"]`, merge с прежними именами). Падение посреди (проверено: после 7 пайплайнов) → следующий вызов дозаводит остальные 24 по спискам сервиса, дублей нет.
- **D5A-10.** `find_orphans(client, pipelines, rows, fios)` — по пайплайнам билетов из реестра + кейсу; ссылка с `student_label ∈ fios` и `id ∉ id_ссылки_<kind>` → список словарей `{kind, ticket_id, pipeline_id, id, link_id, student_label, status, expires_at}`. Форматирование в текст и `revoke` — 5A-2.
- **D5A-11.** `link_state(link, sessions, *, now) -> (статус, warnings)` и `map_status(row, kind, link, sessions, *, now, criteria_ids=("approach","conditions","artifact","decision")) -> (updates, warnings)`. Статус: `revoked` → «отозвано»; `completed` или сессия с `assessment` (любой статус) → «завершено»; `expires_at < now` → «истекло»; иначе «выдано». `failed` без assessment → по времени + warning. `оценка_билета_черновик`/`оценка_билета` — уровень критерия `answer` при `draft`/`finalized`; `критерии_защиты_черновик`/`критерии_защиты` — `a/b/c/d` в порядке `criteria_ids`. `finalized` окончателен: заполненная финальная колонка не перезаписывается; при finalized черновик не трогается; меняются только `статус_*`/`оценка_*`/`критерии_*`.

## Тесты 5A-1 (16, `tests/test_P1_02_voice.py`)

| Тест | Что подтверждает |
|---|---|
| `test_f5a_i1_ensure_pipelines_idempotent` | F5A-I1/D5A-5/D5A-9: 31 пайплайн (30+кейс), 31 dialog + 31 verifier, имена по формату, второй вызов → 0 новых POST, кэш `voice_pipelines` |
| `test_f5a_i1_ensure_pipelines_continues_after_failure` | F5A-I1/D5A-9: падение после 7 пайплайнов → следующий вызов дозаводит 24, дублей нет |
| `test_f5a_names_and_hash8` | D5A-5: формат имён, hash8 стабилен/не зависит от source/status/меняется от текста, 30 разных hash8, strip_meta не мутирует |
| `test_f5a_find_pipeline_dir` | D5A-7: 1 совпадение → путь; 0/2 → VoiceError; load_pipeline_spec |
| `test_f5a_config_voice_section` | D5A-12: шаблон → `voice.base_url == https://voice.example`, `api_level == auto`, `student_base_url == base_url`; без секции → None; v1/мусорный api_level → ConfigError; кастомные env-имена; `build_voice_client`: None → NoVoiceClient, иначе VoiceServiceClient, timeout 30, repr без секретов |
| `test_f5a_probe_api_level_on_stub` | D5A-12: stub без/с `external_ref` → v0/v1, без login/Authorization |
| `test_f5a_i8_pipeline_json_verbatim_in_payloads` | F5A-I8/D5A-6: role_prompt, consent/processing/assignment_text, вопрос, hints, якоря 0/5/10, критерии из карточки — побайтно в записанных телах stub (ticket и case) |
| `test_f5a_i5_link_request_body` | F5A-I5: тело create_link ровно `{count:1, student_labels:[ФИО], expires_at}`; в телах нет ключей вариант/seed/student_ref/context/external_ref/idempotency_key; question_bank только у билетной модели |
| `test_f5a_i9_retry_policy` | F5A-I9: GET ×2 ConnectionError → успех 3-й (паузы 1,2); 4×ConnectionError → VoiceError (1+3, паузы 1,2,4); 401/404/422 → ровно 1 запрос; create_link timeout → ровно 1 запрос, `VoiceError(kind="unknown")` |
| `test_f5a_i3_no_secrets_in_errors_and_repr` | F5A-I3: пароль/JWT/токен ссылки не в repr/VoiceError (login 401, 500 с секретом в message сервера, таймаут); stdout клиента пуст |
| `test_f5a_i3_client_against_stub_prints_no_token` | F5A-I3: против stub в stdout/stderr нет токена |
| `test_f5a_client_against_stub` | E2E по фикстурам: login → list → create models/pipeline → create_link → list_links → sessions → revoke; Authorization только после login; timeout 30 уходит в `urlopen`; относительный url → полный; токен не печатается |
| `test_f5a_client_paginates_100` | Пагинация: 150 пайплайнов → 2 GET (limit=100, offset 0/100) |
| `test_f5a_map_status` | D5A-11: revoked / completed+draft / completed+finalized / assessment у created / expired / выдано / failed без assessment + warning / finalized не перезаписывается / criteria case 2/1/2/0, draft, чужой link_id |
| `test_f5a_find_orphans` | D5A-10 (чистая часть): осиротевшие по билету и кейсу, id из реестра исключает, чужой student_label не считается |
| `test_contract_fixture_is_redacted_and_complete` | контракт: все 12 вызовов, TESTTOKEN-заглушки, нет JWT-подстрок/access.log, create_pipeline содержит processing_text/assignment_text/consent_text/status=active, есть field_map/service_gaps |

## Проверки и результаты

Окружение: `.venv-tests\Scripts\python.exe -X utf8`, `-p no:cacheprovider`.

- `pytest tests/test_P1_02_voice.py -q` → **16 passed in 4.81s**.
- `pytest tests/test_P1_02_voice.py tests/test_P1_02_contracts.py -q` → **49 passed in 12.30s**.
- Вся быстрая семья `tests/test_P1_02_*.py -m "not slow" -q` → **241 passed, 2 deselected in 483.03s** (лог `reports-local/p1-02-5a1-fast.log`, не коммитится).
- `git grep -n -E "eyJ|access\.log|p102-voice-smoke" -- tests site` → пусто.
- `course_config.load` без секции `[voice]` → `voice is None` (тест `test_f5a_config_voice_section`, файл без `[voice]`).
- **Живой read-only стенд** (`http://127.0.0.1:8010`, healthz 200): `login` → OK; `list_pipelines()` → 3 пайплайна (имена стенда: «Yandex + DeepSeek», «Yandex-пайплайн», «Демо-пайплайн»); `probe_api_level()` → `v0`; `repr(client)` не содержит admin-пары. Секреты читались из `voice-defence/.env` в память, не печатались; лог — `reports-local/p1-02-5a1-live-readonly.log` (не коммитится). Ничего не создавал/не менял (только login/list/probe).

## Отклонения / находки, требующие внимания архитектора и тестера

1. **`PipelineIn` V0 не содержит `processing_text`/`assignment_text`.** Открытый `openapi.json` (`%TEMP%\p102-voice-smoke\openapi.json`) и `app/routers/admin_pipelines.py` (`class PipelineIn`) имеют поля: `name, dialog_model_id, verifier_model_id, allowed_file_types, max_file_size_bytes, max_total_bytes, max_files, default_duration_s, consent_text, student_texts, status` — **нет** `processing_text`, `assignment_text`, `assignment_text` сервис не хранит, и `student_texts` мы не передаём по D5A-6. При этом D5A-6/F5A-I8 требуют эти тексты «побайтно в теле». Сделано: оба поля кладутся **верхним уровнем** тела `POST /api/v1/admin/pipelines` (как требует D5A-6); Pydantic V0 молча игнорирует лишние поля (как `external_ref` в smoke §6.2) → они не сохраняются и до студента не доходят; `student_texts` не передаётся. Зафиксировано в `contract.json → field_map.service_gaps`. Это расхождение спеки с реальным V0-сервисом — решение за архитектором (возможно, нужен маппинг `processing_text` → `student_texts` отдельной задачей).
2. **`CriterionLevel` V0 = `{level, description}`**, а не `{level, text}` (D5A-6 писал `text`); в `build_model_payloads` текст уровня карточки идёт в `description`. `QuestionItem` V0 требует `{id, text}`, поэтому `question_bank = [{"id": ticket_id, "text": question}]`.
3. **`status: "active"` в `create_pipeline`.** В `PipelineIn` default — `draft`, а `POST …/links` на не-`active` отдаёт 409 «Pipeline is not active» (smoke §5.1). Поэтому payload пайплайна включает `status="active"` (в списке D5A-6 поля не названо, но без него выдача ссылок невозможна).
4. **Повторы: 1 + 3 = 4 попытки**, паузы 1/2/4 с; 5xx повторяются только у login/GET; иные POST — без повторов, сетевой сбой на POST → `VoiceError(kind="unknown")`.
5. **`VoiceError`:** одновременно `.code` и `.kind` (в брифе оба имени: `VoiceError(code, message)` и `VoiceError(kind="unknown")`).
6. **Предупреждение о V1 (`auto`, если `/openapi.json` содержит `external_ref`) не печатается автоматически.** Клиент печатать не должен (бриф: «клиент в консоль не делает»); `probe_api_level()` возвращает `v1`, а константа `V1_NOT_IMPLEMENTED_WARNING = "сервис поддерживает V1, клиент V1 в этой версии не реализован"` экспортирована. Место вызова и печати warning — 5A-2 (в брифе 5A-2 это не оговорено явно): предлагаю в 5A-2 при `client.probe_api_level() == "v1"` напечатать `warning: …`. `api_level = "v1"` из конфига уже отклоняется `ConfigError` при `load()` (D5A-12).
7. **`build_voice_client` не делает сетевых вызовов** (не пробует V1) — чтобы сборка клиента была чистой; probe — отдельный метод.
8. **Добавочные публичные функции** сверх списка брифа: `skeleton_id_for_case`, `load_ticket_cards`, `practice_slug`, `ticket_hash_input`, `build_pipeline_payload`, `probing_instructions`, `link_state`, `Pipelines.pipeline_for`. `load_pipeline_spec(root, skeleton_id=None)` — без id допустим, только если pipeline.json ровно один. `skeleton_id_for_case` читает `practice-kit/cases/<case_id>/case.toml` (поле `skeleton`), т. к. в конфиге `case_id = p1-clt-delta-ecom`, а `practice` пайплайна = `p1-clt-delta`.
9. **`ensure_pipelines` сигнатура:** `(client, *, course, spec, cards=None, kinds=("ticket","case"), cache_path=None)`; `cards` — карточки из `load_ticket_cards`; `kinds` — какие пайплайны нужны (ticket → 30, case → 1). Кэш `voice_pipelines` — merge (старые имена не удаляются, новые добавляются) в `teacher_repo.read_cache/write_cache`.
10. **`map_status` возвращает `(updates, warnings)`**, а не строку; `row` нужен для проверки «finalized окончателен». Формат критериев case — из `criteria_ids` (по умолчанию approach/conditions/artifact/decision).
11. **`StubVoiceServer`** — stateful-заглушка (создаёт id, пагинирует, проверяет Bearer, отдаёт 409 для не-active/revoke-конфликта; `expires_at` не нормализует к UTC, в отличие от реального сервиса — это не важно для контракта клиента). `FakeVoiceClient` — независимый in-memory двойник для 5A-1/5A-2.
12. В `reports-local` остался чужой/тестовый каталог `tmp2kkk4dxa` (появился при прогоне быстрой семьи; в коммит не входит, `git add` — только явные пути).

## Вопросы

- По п. 1: оставить `processing_text`/`assignment_text` в теле `create_pipeline` как есть (сервис игнорирует) и считать F5A-I8 «в теле запроса» выполненным, или нужна отдельная маппинг-задача под `student_texts`?
- По п. 6: где в 5A-2 вызывать `probe_api_level()` и печатать warning про V1?
