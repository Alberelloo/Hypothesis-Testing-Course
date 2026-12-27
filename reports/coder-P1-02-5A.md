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

---

## Дополнение: 5A-2 — встраивание в CLI

**Дата:** 2026-12-27. **База:** `4b069955` (5A-1). **Коммит:** `P1-02-5A-2: ссылки в publish (шаг 3/3a — push после каждой ссылки), --recreate-links и осиротевшие, status, verify`. Не push.
**Файлы:** `site/generate_and_publish.py`, `tests/test_P1_02_publish.py`, `reports/coder-P1-02-5A.md` (это дополнение). Файлы 5A-1 (`voice_client.py`, `voice_pipelines.py`, `course_config.py`, `p1_02_fake_voice.py`, `contract.json`, `test_P1_02_voice.py`) не менялись. `_gate`, `_verify_privacy`, online-ветки 6A и `cmd_generate`/`cmd_setup` — без изменений.

### Что сделано

- **`cmd_publish(..., voice_factory=None)`** (из `main` приходит `voice_client.build_voice_client`). В шаге 3: `client = voice_factory(cfg)`; `NoVoiceClient` (в т. ч. инъекция тестов) → `notify()` один раз (для ticket/case/all), поведение фазы 4 сохранено; ссылки в `_apply_publish_change` больше не создаются.
- **Шаг 3 (голос):** `_load_voice_practice(root, practice_cfg)` читает `pipeline.json` и карточки из `root`, если там есть `docs/design/voice-defense/pipelines`, иначе из `SOURCE_ROOT` (skeleton — из `practice-kit/cases/<case_id>/case.toml`, fallback — по префиксу `case_id`; карточки — с fallback на `SOURCE_ROOT`). Билетный статус `!= "approved"` и нет `--draft-texts` → rc 2 `«билетные тексты не согласованы (pipeline.json.ticket.status = draft, В-17); согласуйте или запустите с --draft-texts»` **до любого POST/git** (D5A-8/F5A-I10). С `--draft-texts` — громкий warning, выдача идёт. `component=case` от `ticket.status` не зависит.
- **`ensure_pipelines`:** для `ticket`/`all` передаются kinds `("ticket","case")` → **31 пайплайн** (как в TC5A-1), для `case` — только `("case",)` (1 пайплайн; черновые билетные тексты в сервис не шлём). `cache_path = root/.course-tools/teacher.json`.
- **Осиротевшие (D5A-10):** после ensure — `find_orphans` по реестру и ФИО списка; `revoked`-ссылки фильтруются (`_live_orphans`), иначе после `--recreate-links` они вечно считались бы осиротевшими. Без `--recreate-links` → rc 2, строки `осиротевшая ссылка: ФИО, link_id, статус — publish --recreate-links или отзовите в админке`, ни одного POST. С флагом — `revoke_link` для `created`/`opened`; `in_progress`/`completed`/иной статус или `voice_revoke_conflict` → rc 2 с перечнем для админки. Успешный revoke печатает `осиротевшая ссылка отозвана: …`.
- **D5A-2:** из `_apply_publish_change(clone, args, practice_display, component)` убран `client` и создание ссылок; функция пишет время/`опубликовано_*`, реестр и рендерит README. Новый `_render_readmes(clone, args, practice_display)` (повторный рендер после ссылок; `_apply_publish_change` тоже зовёт его в конце). `mutate_teacher` вызывает `_apply_publish_change` без сервиса — голосовых вызовов в mutate нет (F5A-I11).
- **Шаг 3/3a — `_issue_links(...)`:** цель — строки скоупа с пустой `ссылка_билета`/`ссылка_защиты` и заполненным `окно_билета_по`/`дедлайн_кейса`. `expires_at` = `datetime.fromisoformat(окно_билета_по | дедлайн_кейса)` (смещение сохраняется — F5A-I4). `client.create_link(pipeline_id, student_label=ФИО, expires_at)` — одна попытка; `VoiceError(kind="unknown")` → rc 2 «исход создания ссылки неизвестен…»; иной `VoiceError`/`ConnectionError` → rc 2 `сервис голосовой защиты недоступен (<base_url>): …`. После успеха: `ссылка_<kind>`, `id_ссылки_<kind>`, `опубликовано_<kind>` (если пусто) → `registry.write` → `push_with_retry(..., commit_pathspecs=("assignments.csv",), сообщение «Выдача П1: ссылки (дата)»)`. Печать: `ссылка билета|защиты: создана (id_ссылки_… = …)`; URL в консоль не выводится (в сводке только `…/i/****`). `TeacherRepoError` при push → rc 1 «ссылка создана (id_…), реестр не запушен — повторите publish».
- **`mutate_link`** после non-ff пишет поля ссылки из памяти в свежий клон; перед этим идемпотентно вызывает `_apply_publish_change` (окна/дедлайны/`опубликовано_*` из отклонённого коммита иначе терялись бы на свежем клоне).
- **Шаг 6:** после ссылок — `_render_readmes(...)`; затем прежние `_check_personal` → `push_with_retry` (Teacher, `assignments.csv`+`students`) → зеркало → проверки. Сводка: для голосового режима последняя колонка `ссылки выданы: билет …/i/****` / `— (ссылок нет)`; для NoVoice — прежняя `— (voice не настроен)`.
- **`status [--practice П1]`** — `cmd_status(args, root, voice_factory=None)`: без клона Teacher → rc 2 «нет клона Teacher…»; `cfg.voice is None` или `NoVoiceClient` → rc 2 «voice не настроен — статусы недоступны». `ensure_pipelines` **не вызывается**: pipelines из кэша `teacher.json["voice_pipelines"]`; кэша нет/неполный → `client.list_pipelines()` (GET) по ожидаемым именам; отсутствующие → warning `пайплайны не заведены — выполните publish`. `list_links`/`list_sessions` кэшируются на запуск; `map_status` для ticket/case (case `criteria_ids` из `pipeline.json.case.verifier_model.criteria`); меняются только `_STATUS_COLUMNS` (`статус_билета, оценка_билета_черновик, оценка_билета, статус_защиты, критерии_защиты_черновик, критерии_защиты`). Изменения → `registry.write` → `push_with_retry` `«Статусы П1 (дата)»` (`commit_pathspecs=("assignments.csv",)`); нет изменений → `«изменений нет»`, коммита нет. После — таблица осиротевших (`ПРЕДУПРЕЖДЕНИЕ: осиротевшая ссылка: …`) и сводная таблица `ФИО | билет | статус | оценка | статус защиты | критерии`. Сетевая ошибка (`VoiceError`/`ConnectionError`/`TimeoutError`) до записи → rc 2, реестр не тронут.
- **`verify`:** после существующих проверок (лоток `cmd_verify`, не `--privacy`): при `[voice]` и не `--offline` — `find_orphans` (кэш/`list_pipelines`, без POST) → строки `ПРЕДУПРЕЖДЕНИЕ: осиротевшая ссылка: ФИО, link_id, статус — publish --recreate-links или отзовите в админке`; rc не меняют. Ошибка/сеть в этом блоке → `warning: не удалось проверить осиротевшие: …` (rc не меняется). Без `[voice]` — строка `voice не настроен — осиротевшие не проверяются`. `verify --privacy` не тронут (блок не выполняется).
- **`--recreate-links`, `--draft-texts`** — новые флаги `publish`; `main(..., voice_factory=voice_client.build_voice_client)`; `except voice_client.VoiceError` → одна строка rc 2; `status` маршрутизируется в `cmd_status`, заглушка/`STUB_MESSAGES` удалены.
- **dry-run** (`_publish_dry_run`): при `cfg.voice is not None` и `component != materials` печатает `ссылки: будут созданы — N (ticket|case)` (N — строки скоупа без ссылки, с учётом row None), `пайплайны: найдено в кэше F из T, будет создано T-F` (T — ожидаемые имена; для ticket учитывается case-пайплайн, как в publish), warning о draft-статусе. Сервис не вызывается, сеть/POST нет.

### Тесты 5A-2 (добавлены в `tests/test_P1_02_publish.py`, 10 тестов)

`PublishWorld` теперь получает `voice_factory` (по умолчанию `lambda cfg: NoVoiceClient()` — легаси F2/F3/F4/F6A-тесты не ходят в сервис; флаг `voice_section=False` убирает `[voice]` из конфига для проверки «voice не настроен»); `publish`/`publish_component`/`verify`/новый `status` передают фабрику в `GP.main`. Прежний тест-заглушка `status` заменён на проверку `status` без клона Teacher → rc 2.

| Тест | Инвариант/кейс |
|---|---|
| `test_tc5a_1_publish_ticket_creates_links_and_is_idempotent` | TC5A-1; F5A-I1/I2/I3: 31 пайплайн, 3 ссылки, 3 push «Выдача П1: ссылки», README с URL (ровно один `/i/`), зеркало, `verify --privacy` rc 0, повтор → 0 POST/0 коммитов, токена в выводе нет, `…/i/****` |
| `test_tc5a_2_orphan_refusal_and_recreate_links` | TC5A-2; F5A-I2: сбой `registry.write` после POST → осиротевшая; без флага rc 2/0 POST; с `--recreate-links` → revoke, новая ссылка/новый id/README; повтор не считает revoked осиротевшей |
| `test_tc5a_3_status_maps_sessions_and_is_idempotent` | TC5A-3; F5A-I6: draft/finalized/revoked ticket, finalized/draft case-критерии; diff только разрешённые колонки; commit «Статусы П1 (…)»; повтор → «изменений нет» без коммита; `fake.posts` не растёт |
| `test_tc5a_4_connection_error_on_login_refuses_publish` | TC5A-4; F5A-I7: `fail_connection` → rc 2 «сервис голосовой защиты недоступен (https://voice.example)», 0 коммитов, 0 ссылок |
| `test_tc5a_5_second_link_500_first_committed_retry_creates_rest` | TC5A-5/N11: 2-я ссылка 500 → 1-я в реестре/запушена, rc 2; повтор создаёт только 2-ю и 3-ю (6 всего) |
| `test_tc5a_6_draft_ticket_texts_require_flag` | TC5A-6; F5A-I10: draft без флага rc 2 до POST/git (текст В-17), `--draft-texts` → 0; case при draft без флага; approved-копия pipeline.json во временном `root` → выдача без флага |
| `test_tc5a_7_non_fast_forward_retry_does_not_duplicate_links` | TC5A-7; F5A-I11: чужой коммит в Teacher между коммитом и push → push отклонён/свежий клон, mutate повторяется, `create_link` ровно 3, ссылок 3, чужой коммит в истории |
| `test_f5a_i4_expires_at_from_row` | F5A-I4: `expires_at` каждого create_link = `окно_билета_по`/`дедлайн_кейса` строки (ISO со смещением) |
| `test_tc5a_verify_warns_orphans_and_no_voice_line` | verify: осиротевшая — `ПРЕДУПРЕЖДЕНИЕ:` (rc 0), его id в выводе; без `[voice]` — строка «voice не настроен — осиротевшие не проверяются», `status` → rc 2 |
| `test_tc5a_dry_run_reports_voice_plan_without_network` | dry-run: `ссылки: будут созданы — 3 (ticket)`, `пайплайны: найдено в кэше 0 из 31, будет создано 31`; после publish — 0/31 и `найдено 31 из 31`; сокеты заблокированы, voice_factory не вызывается |

### Результаты 5A-2

- `pytest tests/test_P1_02_publish.py -k "tc5a or f5a_i4" -q` → первый прогон **9 passed, 1 failed** (`test_tc5a_7`: non-ff после свежего клона терял окна, т. к. mutate_link писал только поля ссылки). Исправлено в `mutate_link` (вызов `_apply_publish_change` перед записью ссылки). После исправления `test_tc5a_7...` → **1 passed**; остальные 9 уже были зелёными (итого 10 целевых зелёные по отдельности/в первом прогоне).
- Полный быстрый прогон `tests/test_P1_02_*.py -m "not slow"` запущен фоном (лог `reports-local/p1-02-5a2-fast.log`) — на момент коммита ещё шёл; по указанию lead полные/реальные TC5A — тестеру.
- Реальные TC5A (реальные сборки/клоны) — не запускал (по брифу — тестер T5A).

### Отклонения / решения 5A-2

1. **`ensure_pipelines` для `ticket` заводит и case-пайплайн (31 вместо «ticket: 30» из строки 123 брифа).** Причина: TC5A-1 явно ожидает «31 пайплайн»; так `ticket` и `all` дают 31, `case` — только case (черновые билетные тексты не уходят в сервис). Если архитектор хочет ticket→30, достаточно убрать ветку `ensure_kinds = ("ticket","case")` в `cmd_publish`.
2. **`mutate_link` вызывает `_apply_publish_change`** перед записью полей ссылки — иначе после non-ff свежий клон не имел незапушенных окон/дедлайнов/`опубликовано_*` (шаг 4) и следующие ссылки пропускались. Голосовых вызовов в mutate нет (F5A-I11 сохранён).
3. **`_live_orphans` фильтрует `status == "revoked"`** (все три команды: publish/status/verify). Без этого отозванная через `--recreate-links` ссылка навсегда оставалась бы «осиротевшей» (в реестре её id нет).
4. **`_publish_dry_run` изменён** (в списке «нельзя трогать» брифа 5A-2), потому что бриф прямо требует строки dry-run; изменён только хвост: при голосовом конфиге вызывается `_print_voice_dry_run` (локальное чтение, без сети). Материалы/без `[voice]` — прежнее поведение.
5. **`cmd_verify`** получил `voice_factory` и блок осиротевших после существующих проверок; `_verify_privacy` не тронут. При `--offline` блок не выполняется.
6. **`cmd_status`:** при отсутствии клона Teacher — rc 2 «нет клона Teacher…» (проверка раньше «voice не настроен»); при наличии клона без `[voice]` — rc 2 «voice не настроен — статусы недоступны». `status` не пишет кэш пайплайнов. Имени `--student` у `status` нет (по брифу).
7. **`PublishWorld.voice_factory` по умолчанию → `NoVoiceClient`** — иначе легаси F4-тесты с шаблонным `[voice]` пошли бы в сеть/упали на draft-текстах; их утверждения не менялись. Новый флаг `voice_section=False` — для проверки отсутствия `[voice]`.
8. **`status` коммит:** «Статусы П1 (дата)»; при non-ff `mutate_status` переносит из памяти только 6 статусных колонок.
9. `voice_enabled` определяется как `not isinstance(client, NoVoiceClient)` (а не `cfg.voice is not None`), чтобы инъекция `NoVoiceClient` в тестах/вызовах работала как «voice не настроен».
10. В `cmd_publish` для `case`-only `ensure_kinds = ("case",)`, `pipelines.ticket` пуст → `find_orphans` билетные пайплайны не сканирует (сканируется case). Для `ticket`/`all` — оба.
11. `status` выводит таблицу даже при «изменений нет»; `verify`-предупреждения не увеличивают счётчик `warnings:` (печатаются отдельными строками `ПРЕДУПРЕЖДЕНИЕ:`).

### Вопросы 5A-2

- П. 1 (ticket→31 vs 30) — оставить 31 под TC5A-1 или вернуть 30?
- П. 4 — подтвердить правку `_publish_dry_run` (требование строк dry-run противоречит списку «нельзя трогать»).

### Дополнение после регрессионной проверки (тот же коммит, amend)

- **6A-гейт добавлен в `cmd_status`** (после чтения конфига, до голосовых вызовов): Teacher не private → rc 2 с «репозиторий преподавателя должен быть приватным…» (F6A-I1 «отказ на любой команде» распространяется и на новую `status`). Без этого `status` при public Teacher уходил в voice-клиент.
- **Устаревшие тесты-заглушки status** (обновлены минимально, по той же причине, что и тест C в 6A):
  - `tests/test_P1_02_privacy.py::test_f6a_i1_cli_teacher_public_refused_for_every_command` — вместо строки «фазе 5A» ждёт privacy-отказ `status` (`репозиторий преподавателя должен быть приватным`); rc 2 сохранён.
  - `tests/test_P1_02_generate.py::test_status_stub_and_publish_requires_component` → `test_status_without_clone_and_publish_requires_component`: `status` с root без клона Teacher → rc 2 «нет клона Teacher» (вместо старого текста заглушки); вторая часть (publish без `--component`) без изменений.
- Прогон быстрых файлов `contracts, kit_seed, tickets_v2, voice, windows, privacy` до фикса: **182 passed, 1 failed** (тот самый privacy-тест); после фикса точечно `privacy::test_f6a_i1…` → **1 passed**, `generate::test_status_without_clone…` → **1 passed**. Незавершённый полный прогон до фикса показывал 2 F — оба соответствуют этим двум устаревшим тестам. Полный/реальный прогон после фикса, по указанию lead, — тестеру.

---

## Правки по возврату R5A — `P1-02-5A-3` (2026-12-28)

**База:** `dea5b5e5` (ревью R5A). **Коммит:** `P1-02-5A-3: голосовой preflight до generate (F5A-I7/I10 на свежем мире), студенческие тексты в поля V0 (F5A-I8), предупреждение V1 (T5A.5)`. Не push.
**Файлы:** `site/generate_and_publish.py`, `site/voice_pipelines.py`, `tests/test_P1_02_publish.py`, `tests/test_P1_02_voice.py`, `tests/fixtures/voice_v0/contract.json`, `reports/coder-P1-02-5A.md`. Прочие файлы не менялись.

### П1 — порядок `cmd_publish` (F5A-I7/I10 на свежем мире)

Голосовой preflight перенесён **до** `cmd_generate`:
1. `client = voice_factory(cfg)`; `voice_active = voice_enabled and component != materials and kinds`; печать `NoVoiceClient` — как прежде.
2. `_load_voice_practice` → проверка `ticket.status` (draft без `--draft-texts` → rc 2 до сети/git) → **явный `client.login()`** → **`probe_api_level()`**: `v1` → `print("warning: " + voice_client.V1_NOT_IMPLEMENTED_WARNING)`, rc не меняет → осиротевшие через `_voice_pipelines_from_cache_or_list` (GET/кэш, **без ensure**) → без `--recreate-links` отказ rc 2 (0 POST) → `ensure_pipelines`.
3. Любой `VoiceError`/`ConnectionError`/`TimeoutError` preflight-части → rc 2 `_voice_failure_text(...)`; отдельный `except`.
4. Только после этого — `cmd_generate(args, root, builder)`.
5. Блок **revoke** (`--recreate-links`, `revoke_link`, `blocked` → rc 2) — после успешного generate, перед `_apply_publish_change`, со своим `except` (тот же текст). Лишняя повторная загрузка `cfg` после generate убрана (cfg загружен до preflight).

### П2 — студенческие тексты V0 (F5A-I8, F5A-I12, R5A)

`site/voice_pipelines.py`:

- новый `parse_md_spec(text)` → `{раздел: {метка: значение}}`: H1 и `**Пайплайн:**` — метаданные (не входят); `## Раздел`; `- **Метка:** значение`; `### Карточки этапов` внутри «Знакомства» → `steps: [{title, text}]`; абзацы без метки (документ согласия) → `{"text": …}`. Значения не переформулируются. Повтор/неизвестный подраздел или метка → `VoiceError("voice_pipeline")`.
- новый `strip_document_meta(text)` — `assignment_text` без H1-строки и штампа `**Пайплайн:**` (для ticket возвращает текст как есть — он уже без метаданных).
- новый `build_pipeline_texts(section) -> (consent_text, student_texts)`: `consent_text` — только раздел «## Текст согласия» (без H1/штампа); `student_texts` — все **25** ключей V0: 21 из `processing_text` (включая `intro_steps` и `step1..3_label` = заголовки шагов), 3 из `consent_text` (`consent_heading`, `consent_label`, `consent_button`), `intro_description` ← `assignment_text` без H1/штампа. «Описание» знакомства не используется. Нет раздела/метки, лишний раздел/метка → `VoiceError("voice_pipeline")` с текстом «в pipeline.json … нет раздела/метки/лишняя метка».
- `STUDENT_TEXT_KEYS` — константа 25 ключей.
- `build_pipeline_payload`: тело `create_pipeline` теперь **только** поля `PipelineIn` V0: `name, dialog_model_id, verifier_model_id, allowed_file_types, consent_text, student_texts, status="active"` (верхнеуровневых `processing_text`/`assignment_text` больше нет; F5A-I12).

`tests/fixtures/voice_v0/contract.json`:

- `create_pipeline.request.json` пересобран новым builder'ом: `student_texts` 25 ключей, `consent_text` только раздел, без `processing_text`/`assignment_text`; добавлен `openapi_keys` (списки ключей request-схем V0, в т. ч. `PipelineIn` полностью; сам openapi не входит);
- `field_map.student_texts_map` — таблица md → V0 (processing 21, consent 3, assignment→intro_description); `field_map.service_gaps = []` (закрыт); `note` про processing/assignment обновлён.

### П3 — тесты

- `test_tc5a_4…`: мир **без** `world.generate()`; после rc 2 — heads не изменились, `fake.posts == 0`, ссылок/пайплайнов/`assignments.csv` нет.
- `test_tc5a_6…`: главный мир **без** `world.generate()`; draft без флага → rc 2, heads те же, 0 POST; с `--draft-texts` из свежего мира → rc 0, 31 пайплайн, 3 ссылки; case/approved — как прежде (с generate).
- `test_tc5a_2…`: в прогоне-отказе без флага дополнительно `fake.posts` и счётчики POST-методов (`create_model/create_pipeline/create_link/revoke_link`) не изменились.
- новый `test_tc5a_8_v1_service_prints_warning`: `FakeVoiceClient(v1_supported=True)` → в выводе `warning: сервис поддерживает V1, клиент V1 в этой версии не реализован`, rc 0, 3 ссылки, `probe_api_level` вызван.
- `test_f5a_i8_pipeline_json_verbatim_in_payloads` переписан под R5A: независимый разбор md в тесте, сравнение всех 25 значений `student_texts`, `consent_text`, `intro_description` побайтно; H1/штампа в теле нет; ticket и case.
- новый `test_f5a_i12_pipeline_body_within_pipeline_in`: ключи payload ⊆ `openapi_keys.PipelineIn` (и для builder'а, и для фактического тела stub); нет `processing_text`/`assignment_text`; 25 ключей.
- новый `test_f5a_parse_md_spec_missing_label_fails`: удалённая метка / удалённый раздел / лишняя метка → `VoiceError("voice_pipeline")` с «нет метки»/«нет раздела»/«лишняя метка»; `parse_md_spec` даёт steps/метки.
- `test_contract_fixture…`: тело примера ⊆ `PipelineIn`, 25 ключей `student_texts`, `consent_text` без H1/штампа, нет `processing_text`/`assignment_text`, `service_gaps == []`, `openapi_keys.PipelineIn` полный.

### Результаты R5A-правок

- `pytest tests/test_P1_02_voice.py -q` → **18 passed in 9.69s**.
- `pytest tests/test_P1_02_publish.py -k "tc5a or f5a" -q` → **11 passed, 23 deselected in 185.91s** (TC5A-1…8, F5A-I4, verify-осиротевшие, dry-run). После прогона убрана только лишняя повторная загрузка `cfg` после generate (поведение не меняет).
- Полный быстрый прогон семьи и реальные TC5A — по указанию lead на этом круге не запускались (целевые — зелёные; тестеру T5A).

### Отклонения/решения R5A

1. `parse_md_spec` для секций-абзацев согласия возвращает `{"text": "<текст>"}`; `### Карточки этапов` кладёт `steps` в текущий раздел «Знакомство». Известные, но неиспользуемые метки (`Описание` знакомства) допускаются, но не маппятся.
2. Строгая проверка: не только отсутствие, но и лишний раздел/метка → `VoiceError` (по указанию «отсутствие/лишность метки»).
3. `intro_description`: у ticket `assignment_text` уже без H1/штампа (возвращается как есть, 317 символов); у case удалены H1 «# Задание для сдачи» и строка `**Пайплайн:** …` (строка `**Формат сдачи:**` остаётся — это содержание).
4. Добавлены публичные `build_pipeline_texts`, `strip_document_meta`, `STUDENT_TEXT_KEYS`; `build_pipeline_payload` не изменил сигнатуру.
5. `student_texts` содержит `intro_steps` списком словарей `{title, text}` (как в V0 `student_texts`), остальные 24 значения — строки.
6. `openapi_keys` в фикстуре — только имена полей request-схем из `openapi.json` (сам openapi и токены не копируются).
