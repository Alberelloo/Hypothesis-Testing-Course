# MVP-раскройка: мини-сервис голосовой защиты кейсов

**Статус:** историческая MVP-раскройка; сервис реализован, задачи T01–T18 закрыты. **Дата:** 2026-12-20 (обновлено 2026-12-21).
**Цель папки:** дать исполняющим моделям (быстрым, но не знающим контекст) однозначные задачи. Каждая задача самодостаточна, ссылается на этот README за общими контрактами.

**Связанные документы:** спека [../../voice-defense-service.md](../../voice-defense-service.md), системный дизайн [../system-design.md](../system-design.md), решения [../adr.md](../adr.md), исследование [../../../../research/voice-agent/](../../../../research/voice-agent/).

---

## 0. Правила исполнения

1. Сначала прочитай этот README целиком, потом только свою задачу.
2. Не выходи за скоуп задачи; не «улучшай» контракты без записи.
3. Всё, что неоднозначно, — решается строго по README, а не «по здравому смыслу».
4. Пиши тесты на каждый инвариант и корнер-кейс из задачи; прогоняй их.
5. Одна задача — один коммит. Ключи/аудио/файлы студентов — в `.gitignore`, не в git.
6. Не пиши в БД сидирование промтов реального курса — только фикстуры тестов.

---

## 1. Скоуп MVP

**Входит (DoD):** T01–T18 (T15 и UI T17–T18 реализованы как расширения базового MVP).
**Не входит в MVP:** WebRTC, группы, телефония, полная история версий (храним снапшоты, не все ревизии), калибровка проверяющей модели, полноценный rate limiting (минимум — на загрузку и админку).

**MVP-постановка (вертикальный срез):**
- Рабочие провайдеры голоса — **Yandex Realtime API** и **Qwen Omni Realtime** (T15).
- Админка: диалоговая модель, проверяющая модель, пайплайн, генерация ссылок.
- Студент: страница ссылки, согласие, загрузка файлов, голосовая защита (WS), запасной ввод текстом.
- Проверка: асинхронный воркер строит пакет и зовёт текстовый LLM → черновик.
- Админка сессий: список, карточка (транскрипт, аудио, файлы, черновик), финализация, экспорт.

---

## 2. Зафиксированный стек

| Слой | Выбор (строго) |
|---|---|
| Язык | Python 3.12 |
| Веб | FastAPI + uvicorn |
| БД | PostgreSQL 16, SQLAlchemy 2.0 (синхронный сеанс), Alembic |
| Object store | MinIO через boto3 за интерфейсом `ObjectStore` |
| Очередь | таблица `jobs` в PostgreSQL (без Redis) |
| Аутентификация | админка — JWT; студент — bearer-токен ссылки |
| Пароли/хэши | `passlib[bcrypt]` для admin, SHA-256 для токенов ссылок |
| LLM-проверка | OpenAI-совместимый HTTP-клиент (httpx) |
| Тесты | pytest + httpx TestClient + тестовая Postgres/MinIO (или fake-`ObjectStore`) |

Пути в репо (новый сервис): `services/voice-defense/` (или корень отдельного репо — уточнить при инициализации). Внутри: `app/`, `tests/`, `alembic/`, `.env.example`.

---

## 3. Общие конвенции

- **ID:** UUID v4, строка (`str(uuid.uuid4())`).
- **Время:** ISO-8601 UTC (`2026-12-20T18:00:00Z`), хранение `timestamptz`.
- **Пагинация:** query `limit` (default 20, max 100), `offset` (default 0). Ответ списка: `{"items": [...], "total": N}`.
- **Ошибки:** HTTP-статус + тело `{"error": {"code": "STRING", "message": "..."}}`.
- **Названия полей:** snake_case в JSON, совпадают с колонками БД.
- **`question_bank`:** JSON-массив объектов `{"id": str, "text": str}`. `id` уникален в пределах банка.
- **`criteria`:** JSON-массив `{"id": str, "label": str, "levels": [{"level": int, "description": str}]}`. `level` — от 0 до max; 0 = «не выполнено».
- **`turn_detection`:** JSON-объект, провайдер-специфичный. Для Yandex: `{"type": "server_vad", "silence_duration_ms": 1800, "threshold": 0.5}` (значения по умолчанию).

### Коды ошибок (фиксированный набор)

`unauthorized`, `forbidden`, `not_found`, `validation_error`, `link_expired`, `link_revoked`, `link_invalid`, `provider_unavailable`, `provider_error`, `session_not_found`, `session_not_in_progress`, `limit_reached`, `file_too_large`, `file_type_not_allowed`, `total_size_exceeded`, `not_implemented`, `conflict`, `internal_error`.

---

## 4. Конфигурация окружения (`.env`)

```
DATABASE_URL=postgresql+psycopg://user:pass@localhost:5432/voice_defense
JWT_SECRET=<random>
ADMIN_EMAIL=admin@example.com
ADMIN_PASSWORD=<seed пароль; хэш создаётся при сидировании>
S3_ENDPOINT=http://localhost:9000
S3_ACCESS_KEY=minioadmin
S3_SECRET_KEY=minioadmin
S3_BUCKET=voice-defense
YANDEX_API_KEY=<...>          # голосовой провайдер
YANDEX_FOLDER_ID=<...>        # если требуется
LLM_PROVIDERS={"gigachat":{"base_url":"...","api_key":"...","default_model":"..."},"qwen":{"base_url":"...","api_key":"...","default_model":"..."}}
```

- `LLM_PROVIDERS` — JSON-объект: ключ = имя провайдера (используется в `verifier_models.provider`), значение = `{"base_url", "api_key", "default_model"}`.
- Секреты никогда не возвращаются в API и не пишутся в git.

---

## 5. Схема БД (канон)

Типы: `id uuid pk`, `*_at timestamptz`, JSON-поля `jsonb`.

```text
admin_users(id, email unique, password_hash, created_at)

dialog_models(
  id, name, provider, model_id, voice, language,
  role_prompt text, question_bank jsonb, probing_instructions text,
  turn_detection jsonb, file_access bool, max_turns int, max_duration_s int,
  version int, created_at, updated_at
)
-- provider ∈ ('yandex_realtime','qwen_omni_realtime'); MVP работает только yandex_realtime.
-- version: +1 при каждом PUT (увеличивается сервером).

verifier_models(
  id, name, provider, model_id, role_prompt text,
  criteria jsonb, reference_materials text, output_schema jsonb,
  version int, created_at, updated_at
)
-- provider: имя из LLM_PROVIDERS.

pipelines(
  id, name,
  dialog_model_id uuid, verifier_model_id uuid,
  dialog_config jsonb, verifier_config jsonb,   -- замороженный снапшот моделей
  allowed_file_types jsonb, max_file_size_bytes int, max_total_bytes int,
  default_duration_s int, consent_text text,
  student_texts jsonb,                           -- тексты этапов для студента
  status text,                                   -- draft|active|archived
  created_at, updated_at
)
-- student_texts — редактируемые подписи/описания этапов; читаются студенческой страницей из текущего пайплайна.

links(
  id, pipeline_id uuid, student_label text,
  token_hash text unique, status text, expires_at timestamptz,
  consent_accepted_at timestamptz,   -- null, пока не принято согласие
  config_snapshot jsonb, created_at
)
-- status ∈ ('created','opened','in_progress','completed','expired','revoked')
-- config_snapshot = {dialog_config, verifier_config, pipeline:{allowed_file_types,
--                    max_file_size_bytes, max_total_bytes, default_duration_s, consent_text}}

submission_files(
  id, link_id uuid, name text, kind text, size_bytes int,
  sha256 text, storage_key text, extracted_text text, created_at
)

sessions(
  id, link_id uuid, pipeline_id uuid,
  status text, provider text, model_id text, voice text, language text,
  config_snapshot jsonb, user_audio_storage_key text, user_audio_duration_s float,
  started_at, ended_at, error text, usage_cost jsonb,
  pause_total_s float, pause_count int, created_at
)
-- status ∈ ('in_progress','completed','failed')
-- usage_cost = {"input_tokens":int,"output_tokens":int,"audio_in_s":float,"audio_out_s":float,
--               "cost":float, "verifier_cost":float?, "total_cost":float?,
--               "verifier_input_tokens":int?, "verifier_output_tokens":int?}
-- cost — стоимость диалога в рублях; verifier_cost — проверяющей LLM; total_cost = cost + verifier_cost.

turns(
  id, session_id uuid, seq int, role text, text text,
  ts_start float, ts_end float, thinking_time_s float?,
  agent_audio_storage_key text, audio_duration_s float,
  tool_events jsonb, barge_in bool, created_at
)
-- role ∈ ('student','agent'); seq монотонно растёт в сессии.

assessments(
  id, session_id uuid, status text, criteria_results jsonb, summary text,
  gaps jsonb, recommended_followup text, verifier_config jsonb,
  created_at, finalized_by text, finalized_at
)
-- status ∈ ('draft','finalized')

jobs(
  id, type text, payload jsonb, status text, attempts int,
  last_error text, created_at, locked_at
)
-- type ∈ ('verifier'); status ∈ ('pending','running','done','failed')

audit_logs(
  id, actor text, action text, entity text, entity_id text,
  meta jsonb, created_at
)
-- action ∈ ('create','update','revoke','finalize','generate','login');
-- entity ∈ ('dialog_model','verifier_model','pipeline','link','assessment');
-- actor = email админа; meta — доп. детали (например, число ссылок).
```

**Правило версий:** `version` увеличивается на 1 при каждом обновлении сущности (сервером, атомарно). История старых ревизий в MVP не хранится. `pipelines.dialog_config`/`verifier_config` — снапшот на момент создания/перепривязки пайплайна; `links.config_snapshot` — снапшот на момент генерации ссылки.

**Констрейнты и индексы:**
- UNIQUE: `admin_users.email`, `links.token_hash`, `assessments.session_id` (одна проверка на сессию).
- FK с индексами: `links.pipeline_id`, `sessions.link_id`, `sessions.pipeline_id`, `submission_files.link_id`, `turns.session_id`, `assessments.session_id`, `jobs.status`.
- Композитный индекс `turns(session_id, seq)`.
- `pipelines.max_files` (лимит числа файлов на ссылку, default 20) — добавляется в снапшот ссылки.

---

## 6. Аутентификация

- **Админка:** `POST /api/v1/admin/login` `{email,password}` → `{token}` (JWT, `sub=admin id`, срок 12 ч). Все `/api/v1/admin/**` требуют `Authorization: Bearer <token>`.
- **Студент:** ссылка вида `/i/{token}`. `token` — 32 случайных байта, urlsafe-base64. В БД хранится `token_hash = sha256(token).hexdigest()`. Все `/api/v1/student/**` и WS принимают `token` в пути, сервер ищет по хэшу.

---

## 7. ObjectStore (интерфейс)

```python
class ObjectStore:
    def put(self, key: str, data: bytes, content_type: str) -> None
    def get(self, key: str) -> bytes
    def delete(self, key: str) -> None
    def exists(self, key: str) -> bool
```

Ключи: `files/{link_id}/{file_id}`, `audio/sessions/{session_id}/user.wav`, `audio/turns/{turn_id}.wav`. Реализация — MinIO; в тестах допускается in-memory fake.

---

## 8. Абстракция голосового провайдера

```python
class VoiceBackend:
    async def connect(self, cfg: SessionConfig) -> None
    async def send_audio(self, chunk: bytes) -> None
    async def send_text(self, text: str) -> None   # запасной текстовый ввод
    async def events(self) -> AsyncIterator[Event]
    async def interrupt(self) -> None
    async def pause(self) -> None      # опционально: остановить ответ и отключить VAD
    async def resume(self) -> None     # опционально: вернуть VAD
    async def close(self) -> None
```

`SessionConfig`: provider, model_id, voice, language, role_prompt, question_bank, probing_instructions, turn_detection, max_turns, max_duration_s, file_context (краткая карточка сдачи).

Нормализованные `Event` (поле `type`):
- `session_created` `{provider_session_id, resumed}`
- `history` `{session_id, turns}` — история реплик при продолжении уже начатой сессии
- `ready`
- `user_transcript` `{text, final}`
- `agent_text` `{text, final}`
- `agent_audio` `{data: bytes}` (чанк)
- `agent_turn_start` / `agent_turn_end` `{seq}`
- `user_speech_started` — VAD провайдера зафиксировал начало речи студента
- `tool_call` `{name, args}` / `tool_output` `{name, result}`
- `interrupted`
- `error` `{code, message}`
- `usage` `{input_tokens, output_tokens, audio_in_s, audio_out_s}`
- `finished`

Реализованы оба адаптера: `YandexRealtimeBackend` (T09) и `QwenOmniBackend` (T15).

---

## 9. WS-протокол диалога (`/ws/student/{token}/call`)

Клиент → сервер (JSON envelope `{"type": "...", ...}`):
- `start` — начать/создать сессию.
- `audio` `{data: "<base64 PCM 16k mono>"}`.
- `text` `{text}` — запасной текстовый ввод (одна реплика студента).
- `interrupt` — пользователь перебивает (резервный ручной сигнал).
- `pause` — приостановить запись: сервер останавливает текущий ответ и отключает VAD провайдера.
- `resume` — продолжить запись и вернуть VAD.
- `finish` — завершить сессию.
- `ping` — `pong`.

Сервер → клиент: типы из §8 (`session_created`, `history`, `ready`, `user_transcript`, `user_speech_started`, `agent_text`, `agent_audio`, `agent_turn_start/end`, `tool_event`, `interrupted`, `error`, `usage`, `finished`) + `paused`, `resumed`, `pong`.

Коды закрытия WS: `1000` — норма; `4401` — `unauthorized`/`link_invalid`; `4409` — `link_expired`/`link_revoked`; `4001` — `provider_error`; `4002` — `limit_reached`.

---

## 10. Формат результата проверки (фиксированный)

```json
{
  "criteria": [
    {"id": "c1", "level": 2, "justification": "...", "evidence": [{"quote": "...", "ref": "turn:5"}]}
  ],
  "summary": "...",
  "gaps": ["..."],
  "recommended_followup": "..."
}
```

- `id` берётся из `criteria` конфига; `level` в диапазоне 0..max для критерия.
- `evidence.ref` — `turn:<seq>` или `file:<sha256>`.

---

## 11. Глобальные инварианты (обязаны выполняться во всех задачах)

- IN-1. Ключи/пароли провайдеров и admin не попадают в ответы API и в git.
- IN-2. Студенческие аудио/файлы/транскрипты не в git (объекты — в ObjectStore, метаданные — в БД).
- IN-3. Ни один endpoint студента не отдаёт данные чужой ссылки (проверка по `token_hash` + `link_id`).
- IN-4. `seq` реплик в сессии монотонно растёт с шагом 1.
- IN-5. Завершённая сессия не принимает новые `audio`/`text` (только `finish` идемпотентен).
- IN-6. `version` моделей увеличивается ровно на 1 за один PUT; удаление — soft (не реализуем в MVP: нет удаления, только `status=archived` для пайплайна).
- IN-7. Числа/оценки проверяющая модель не выводит как истину — она пишет черновик; `finalized` только после действия человека.
- IN-8. Повторный запуск проверки по завершённой сессии создаёт новый `jobs` (или обновляет существующий `pending`), но не дублирует `assessments` (idempotency по `session_id`).
- IN-9. Каждое мутирующее действие админа (create/update модели и пайплайна, generate/revoke ссылки, finalize оценки) пишет строку в `audit_logs` с actor=email.
- IN-10. При обрыве WS-соединения сессия остаётся `in_progress` и допускает resume до окончания `max_duration_s` (+ grace); по истечении срока финализируется. Активное соединение на ту же ссылку заменяется новым без создания второй сессии; история реплик восстанавливается.

---

## 12. Карта задач

| ID | Задача | Зависит от | Файл |
|---|---|---|---|
| T01 | Скаффолд, БД, миграции, конфиг, health | — | [tasks-01-admin.md](tasks-01-admin.md) |
| T02 | Аутентификация админки (JWT) | T01 | tasks-01-admin.md |
| T16 | Аудит действий администратора | T02 | tasks-01-admin.md |
| T03 | DialogModel CRUD + версия | T01,T16 | tasks-01-admin.md |
| T04 | VerifierModel CRUD + версия | T01,T16 | tasks-01-admin.md |
| T05 | Pipeline CRUD + снапшот моделей | T03,T04,T16 | tasks-01-admin.md |
| T06 | Генерация/отзыв ссылок | T05,T16 | tasks-01-admin.md |
| T07 | Страница студента (мета + согласие) | T06 | [tasks-02-student.md](tasks-02-student.md) |
| T08 | Загрузка файлов + извлечение текста | T06,T07 | tasks-02-student.md |
| T09 | VoiceBackend + Yandex-адаптер | T01 | [tasks-03-voice.md](tasks-03-voice.md) |
| T10 | WS-сессия диалога + реплики/аудио | T07,T08,T09 | tasks-03-voice.md |
| T11 | Воркер проверки (пакет → LLM → draft) | T04,T05,T10 | [tasks-04-verifier.md](tasks-04-verifier.md) |
| T12 | Админка сессий и финализация | T10,T11,T16 | tasks-04-verifier.md |
| T13 | Экспорт пакета сессии | T10,T11 | tasks-04-verifier.md |
| T14 | Наблюдаемость и стоимость сессии | T10,T11 | [tasks-05-observability.md](tasks-05-observability.md) |
| T15 | Qwen-адаптер (расширение) | T09,T10 | tasks-05-observability.md |
| T17 | Студенческая страница (UI) | T07,T08,T10 | [tasks-06-ui.md](tasks-06-ui.md) |
| T18 | Админ-интерфейс (UI) | T02,T03,T04,T05,T06,T12,T13,T14 | tasks-06-ui.md |

**Порядок:** T01 → T02 → T16 → {T03,T04,T09} → T05 → T06 → {T07,T08} → T10 → T11 → {T12,T13,T14} → T15 → {T17,T18}.

---

## 13. Definition of Done (для всего MVP)

1. T01–T18 выполнены; тесты каждой задачи зелёные.
2. Сквозной сценарий работает: admin в UI создаёт модели и пайплайн → генерирует ссылку → студент в UI загружает файлы и проходит голосовую защиту (Yandex/Qwen) → сервер сохраняет транскрипт/аудио → воркер выдаёт черновик → admin финализирует → экспорт скачивается.
3. Ключи не утекают; данные студента не в git; чужие сессии недоступны.
4. Запуск одной командой (см. T01); `.env.example` заполнен документацией.

---

## 14. Стратегия тестирования (глобально)

- **Unit:** адаптеры и логика на fake-`VoiceBackend`/`ObjectStore`/LLM; без сети и реальных ключей.
- **Integration:** FastAPI TestClient + тестовая PostgreSQL + fake-ObjectStore; проверка контрактов API/WS и инвариантов.
- **E2E smoke:** сквозной сценарий со скриптованным fake-провайдером (последовательность `Event`).
- **Golden-фикстуры:** фиксированные `SessionPackage` и результат проверки для регрессий.
- **Правило:** секреты провайдеров не используются в тестах; реальные сетевые вызовы — только в ручном спайке.
