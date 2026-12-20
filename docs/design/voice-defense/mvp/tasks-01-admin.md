# Задачи T01–T06: фундамент и админ-конфигурация

Общие контракты — см. [README.md](README.md). Каждая задача ниже самодостаточна и ссылается на README §.

---

## T01 — Скаффолд, БД, конфиг, health

**Цель.** Поднять скелет сервиса: приложение, модели БД, миграции, чтение конфига, ObjectStore, health-эндпоинты, docker-compose.

**Зависит от:** —.

**Скоуп:** каталог `services/voice-defense/` (или согласованный корень репо): `app/`, `tests/`, `alembic/`, `.env.example`, `docker-compose.yml`, `README.md` (одна страница запуска).

**Результат.** Приложение стартует, БД мигрируется, health отвечает, тесты зелёные.

### Требования (FR)

- FR-1.1. Загрузка конфига из `.env` (см. README §4) через pydantic-settings; при отсутствии обязательных ключей — ошибка на старте с перечнем недостающих.
- FR-1.2. SQLAlchemy-модели точно повторяют README §5 (все таблицы и колонки, enum-значения как строки).
- FR-1.3. Alembic-миграция создаёт все таблицы; `alembic upgrade head` идемпотентно.
- FR-1.4. Интерфейс `ObjectStore` (README §7) + реализация MinIO (boto3) + in-memory fake для тестов.
- FR-1.5. `GET /healthz` → `200 {"status":"ok","db":true,"object_store":true}`. Если БД или object store недоступны → `503 {"status":"degraded","db":bool,"object_store":bool}`.
- FR-1.6. `docker-compose.yml`: postgres, minio, api. `README.md`: одна команда запуска, как создать `.env`.

### Контракты (API)

- `GET /healthz` → `200` / `503` (тело выше).
- `GET /readyz` → `200 {"status":"ready"}` (алиас healthz, готов к трафику).

### Корнер-кейсы

- БД недоступна на старте → сервис либо падает с понятной ошибкой, либо healthz=503 (выбрать и зафиксировать: **падать с понятной ошибкой**).
- Object store недоступен → healthz=503 (не роняет процесс).
- `.env` без `DATABASE_URL` → ошибка конфигурации на старте.
- Повторный `alembic upgrade head` → no-op.

### Тест-кейсы

- [ ] healthz=200 при поднятых postgres+minio (или fake).
- [ ] healthz=503 при недоступном object store (fake, бросает).
- [ ] старт без `DATABASE_URL` поднимает ошибку конфигурации.
- [ ] `ObjectStore` fake: put/get/delete/exists round-trip.
- [ ] миграция создаёт все таблицы из §5 (проверка по списку имён).

### Инварианты

- IN-1.1. Схема БД = README §5 (имена/типы не расходятся).
- IN-1.2. Секреты читаются только из env, не хардкодятся.

### DoD

- [ ] FR-1.1–1.6 выполнены; тесты зелёные.
- [ ] `.env.example` документирован; `docker compose up` поднимает стек.

---

## T02 — Аутентификация админки

**Цель.** JWT-аутентификация администратора; защита `/api/v1/admin/**`.

**Зависит от:** T01.

**Результат.** Login выдаёт JWT; защищённые ручки отклоняют анонимов.

### Требования (FR)

- FR-2.1. `POST /api/v1/admin/login` `{email,password}` → `200 {"token": str}`; иначе `401 {"error":{"code":"unauthorized",...}}`.
- FR-2.2. Сидирование admin из `ADMIN_EMAIL`/`ADMIN_PASSWORD` (bcrypt) при старте, если его нет в БД.
- FR-2.3. Dependency `require_admin`: проверяет `Authorization: Bearer <jwt>`; срок JWT 12 ч (`sub=admin_id`).
- FR-2.4. `GET /api/v1/admin/me` → `200 {"id":..,"email":..}` (без password_hash).

### Контракты (API)

- `POST /api/v1/admin/login` `{email: str, password: str}` → `{token: str}`.
- Ошибки: `401 unauthorized` (неверный логин/пароль), `422 validation_error` (нет полей).

### Корнер-кейсы

- Неверный пароль → 401, то же тело, что и «нет пользователя» (не раскрывать существование).
- Пустой/отсутствующий `Authorization` → 401.
- Просроченный/подделанный JWT → 401.
- `password_hash` никогда не возвращается.

### Тест-кейсы

- [ ] login с верными кредо → 200 + валидный JWT.
- [ ] login с неверным паролем → 401.
- [ ] `GET /admin/me` без токена → 401; с токеном → 200 и нет поля password_hash.
- [ ] JWT с неверной подписью → 401.

### Инварианты

- IN-2.1. `password_hash` отсутствует во всех ответах.

### DoD

- [ ] FR-2.1–2.4; тесты зелёные.

---

## T03 — DialogModel CRUD + версия

**Цель.** Управление диалоговой моделью (голосовой агент).

**Зависит от:** T01.

### Требования (FR)

- FR-3.1. `POST /api/v1/admin/dialog-models` создаёт; `version=1`.
- FR-3.2. `GET /api/v1/admin/dialog-models` (пагинация, README §3), `GET /{id}`.
- FR-3.3. `PUT /{id}` обновляет и `version += 1` (атомарно).
- FR-3.4. Валидация полей (см. контракты). `provider` ∈ {`yandex_realtime`,`qwen_omni_realtime`}.
- FR-3.5. `question_bank` — массив `{id,text}`, `id` уникальны; `probing_instructions` — свободный текст; `turn_detection` — jsonb (default из README §3); `max_turns>0`, `max_duration_s>0`.
- FR-3.6. Каждое create/update пишет аудит: `write_audit(action=create|update, entity="dialog_model", entity_id=id)` (helper из T16).

### Контракты (API)

Тело DialogModel (POST/PUT):
```json
{
  "name": "str",
  "provider": "yandex_realtime",
  "model_id": "str|null",
  "voice": "str",
  "language": "ru-RU",
  "role_prompt": "str",
  "question_bank": [{"id":"q1","text":"..."}],
  "probing_instructions": "str",
  "turn_detection": {"silence_duration_ms":800,"threshold":0.5},
  "file_access": true,
  "max_turns": 20,
  "max_duration_s": 900
}
```
Ответ GET: то же + `id`, `version`, `created_at`, `updated_at`.

Ошибки: `404 not_found`, `422 validation_error` (невалидный provider/question_bank/положительные лимиты).

### Корнер-кейсы

- `provider=qwen_omni_realtime` — сохраняется (MVP), но голосовая сессия вернёт `not_implemented` (см. T10).
- `question_bank=[]` — допустимо; отсутствие поля — допустимо (пустой банк).
- `question_bank` с дублирующимся `id` → 422.
- `max_turns=0` / отрицательный → 422.
- PUT на несуществующий id → 404.
- PUT увеличивает `version` ровно на 1.

### Тест-кейсы

- [ ] create → version=1; поля round-trip.
- [ ] create с `provider="gpt"` → 422.
- [ ] create с дублем `id` в question_bank → 422.
- [ ] PUT дважды → version=3.
- [ ] GET несуществующего → 404.
- [ ] список с `limit`/`offset` возвращает `{items,total}`.

### Инварианты

- IN-3.1. `version` монотонно растёт (+1 за PUT).
- IN-3.2. `provider` только из разрешённого enum.

### DoD

- [ ] FR-3.1–3.5; тесты зелёные.

---

## T04 — VerifierModel CRUD + версия

**Цель.** Управление проверяющей моделью (текстовый оценщик).

**Зависит от:** T01.

### Требования (FR)

- FR-4.1. CRUD как в T03 (POST/GET list/GET id/PUT, `version` +1 за PUT).
- FR-4.2. `provider` должен быть ключом в `LLM_PROVIDERS` (README §4); иначе 422.
- FR-4.3. `criteria` — массив `{id,label,levels:[{level:int,description}]}`; `id` уникальны; `level` целые ≥0; есть хотя бы один уровень.
- FR-4.4. `reference_materials` — текст; `output_schema` — опциональный jsonb (в MVP игнорируется проверкой, но хранится).
- FR-4.5. Каждое create/update пишет аудит: `write_audit(action=create|update, entity="verifier_model", entity_id=id)`.

### Контракты (API)

```json
{
  "name": "str",
  "provider": "gigachat",
  "model_id": "str",
  "role_prompt": "str",
  "criteria": [
    {"id":"c1","label":"Обоснование","levels":[{"level":0,"description":"нет"},{"level":1,"description":"частично"},{"level":2,"description":"полно"}]}
  ],
  "reference_materials": "str",
  "output_schema": {}
}
```
Ответ GET: + `id`, `version`, `created_at`, `updated_at`.

### Корнер-кейсы

- `provider` отсутствует в `LLM_PROVIDERS` → 422 с кодом `validation_error`.
- `criteria=[]` — допустимо? **Нет**: хотя бы один критерий → иначе 422.
- уровень с `level<0` или дубль `id` → 422.

### Тест-кейсы

- [ ] create с валидным provider из LLM_PROVIDERS → 201.
- [ ] create с неизвестным provider → 422.
- [ ] create с пустым criteria → 422.
- [ ] PUT увеличивает version.

### Инварианты

- IN-4.1. `criteria` непустой; `id` уникальны.
- IN-4.2. `provider` разрешён (есть в LLM_PROVIDERS).

### DoD

- [ ] FR-4.1–4.4; тесты зелёные.

---

## T05 — Pipeline CRUD + снапшот моделей

**Цель.** Связывание диалоговой и проверяющей моделей в пайплайн.

**Зависит от:** T03, T04.

### Требования (FR)

- FR-5.1. `POST /api/v1/admin/pipelines` создаёт; при создании замораживает `dialog_config` и `verifier_config` (полные поля текущих версий моделей).
- FR-5.2. `GET list`, `GET /{id}`, `PUT /{id}`.
- FR-5.3. PUT меняет параметры; если `dialog_model_id`/`verifier_model_id` изменились — повторно замораживает конфиги от новых моделей.
- FR-5.4. `status` ∈ {`draft`,`active`,`archived`}; переходы: `draft→active`, `active→archived`, `draft→archived`. Переход из `archived` запрещён.
- FR-5.5. `allowed_file_types` — массив расширений без точки (`["txt","md","json","csv","py","ipynb","log","pdf","docx"]`); `max_file_size_bytes>0`, `max_total_bytes>=max_file_size_bytes`, `default_duration_s>0`, `max_files>0`.
- FR-5.6. Каждое create/update пишет аудит: `write_audit(action=create|update, entity="pipeline", entity_id=id)`.

### Контракты (API)

```json
{
  "name": "str",
  "dialog_model_id": "uuid",
  "verifier_model_id": "uuid",
  "allowed_file_types": ["txt","md","json","csv","py","ipynb","log","pdf","docx"],
  "max_file_size_bytes": 10000000,
  "max_total_bytes": 50000000,
  "max_files": 20,
  "default_duration_s": 900,
  "consent_text": "str",
  "student_texts": {"intro_title": "str", "intro_steps": [{"title": "str", "text": "str"}]},
  "status": "active"
}
```
Ответ GET: + `id`, `dialog_config`, `verifier_config`, `created_at`, `updated_at`; `student_texts` возвращается с дефолтами для отсутствующих ключей.

### Корнер-кейсы

- `dialog_model_id`/`verifier_model_id` не найдены → 422 (или 404) — **зафиксировать 422 с code `validation_error`**.
- Смена модели после создания пайплайна **не** меняет существующий `dialog_config` (снапшот не трогается), пока PUT не перепривяжет модель.
- `max_total_bytes < max_file_size_bytes` → 422.
- `status` переход `archived→active` → 422.
- `allowed_file_types` пуст → 422.

### Тест-кейсы

- [ ] create → `dialog_config` равен полям модели на момент создания.
- [ ] редактирование модели после create не меняет `dialog_config` пайплайна.
- [ ] PUT со сменой `dialog_model_id` → `dialog_config` обновлён.
- [ ] create с `max_total_bytes < max_file_size_bytes` → 422.
- [ ] переход `active→archived` ок; `archived→active` → 422.

### Инварианты

- IN-5.1. `dialog_config`/`verifier_config` — снапшот на момент привязки.
- IN-5.2. `status` меняется только по разрешённым переходам.

### DoD

- [ ] FR-5.1–5.5; тесты зелёные.

---

## T06 — Генерация и отзыв ссылок

**Цель.** Выдавать студентам индивидуальные ссылки на пайплайн.

**Зависит от:** T05.

### Требования (FR)

- FR-6.1. `POST /api/v1/admin/pipelines/{pipeline_id}/links` генерирует N ссылок. Только `status=active` пайплайна.
- FR-6.2. Токен: 32 случайных байта, urlsafe-base64; в БД только `token_hash = sha256(token).hexdigest()`.
- FR-6.3. Ответ содержит **полный токен** (в поле `url`) ровно один раз; последующие GET списка токен не возвращают.
- FR-6.4. `GET /api/v1/admin/pipelines/{pipeline_id}/links` (пагинация, без токена).
- FR-6.5. `POST /api/v1/admin/links/{id}/revoke` → `status=revoked`. Разрешено только из `created`/`opened`; `completed`/`revoked`/`expired` → 409 conflict.
- FR-6.6. `config_snapshot` на ссылке = `{dialog_config, verifier_config, pipeline:{allowed_file_types, max_file_size_bytes, max_total_bytes, max_files, default_duration_s, consent_text}}` на момент генерации. `student_texts` в снапшот не входит: правки текстов этапов действуют на все ссылки пайплайна сразу.
- FR-6.7. generate/revoke пишут аудит: `write_audit(action=generate|revoke, entity="link", entity_id=link_id, meta={count: N})`.

### Контракты (API)

- `POST /pipelines/{pipeline_id}/links` тело:
```json
{"count": 5, "student_labels": ["Иванов","Петров",...], "expires_at": "2026-12-25T18:00:00Z"}
```
`student_labels` опционален; если задан, длина == count. `count` ∈ [1,100]. Ответ:
```json
{"links":[{"id":"uuid","student_label":"Иванов","status":"created","expires_at":"...","url":"/i/<token>"}]}
```
- Ошибки: `404 not_found` (пайплайн), `409 conflict` (не active), `422 validation_error` (count/labels/expires_at в прошлом).

### Корнер-кейсы

- Пайплайн `draft`/`archived` → 409.
- `student_labels` длина ≠ count → 422.
- `expires_at` в прошлом → 422.
- Повторный GET списка не содержит `token`/`url` с токеном.
- Revoke уже `completed` → 409.
- Истёкшая по времени ссылка считается `expired` на чтении (не физическое обновление в БД обязательно — см. T07).

### Тест-кейсы

- [ ] generate 5 ссылок → 5 уникальных токенов; в БД нет plaintext токена.
- [ ] generate на неактивном пайплайне → 409.
- [ ] labels length mismatch → 422.
- [ ] GET списка не возвращает токен.
- [ ] revoke из `created` → `revoked`; из `completed` → 409.

### Инварианты

- IN-6.1. Plaintext-токен существует только в ответе generate (и в URL), в БД — только хэш.
- IN-6.2. `config_snapshot` фиксируется при генерации.

### DoD

- [ ] FR-6.1–6.7; тесты зелёные.

---

## T16 — Аудит действий администратора

**Цель.** Полный журнал мутирующих действий админа (append-only).

**Зависит от:** T02.

### Требования (FR)

- FR-16.1. Таблица `audit_logs` (README §5); helper `write_audit(action, entity, entity_id, actor_email, meta=None)` пишет строку с `created_at`.
- FR-16.2. `actor` = `email` из JWT текущего админа.
- FR-16.3. `GET /api/v1/admin/audit?entity=&action=&limit=&offset=` → пагинированный список (свежие сверху).
- FR-16.4. T03–T06 и T12 обязаны вызывать `write_audit` (action/entity зафиксированы в их FR).

### Контракты (API)

`GET /api/v1/admin/audit` → `{"items":[{"id":"uuid","actor":"...","action":"create","entity":"dialog_model","entity_id":"...","meta":{},"created_at":"..."}],"total":N}`.

### Корнер-кейсы

- Записи аудита не редактируются и не удаляются (только append).
- `meta` необязателен; при отсутствии сериализуется как `{}`.
- Чтение (GET) и студенческие ручки аудит не пишут.

### Тест-кейсы

- [ ] create диалоговой модели → строка `entity=dialog_model`, `action=create`, `actor=email`.
- [ ] finalize оценки (T12) → `entity=assessment`, `action=finalize`.
- [ ] GET /admin/audit с фильтром `entity` и пагинацией.
- [ ] GET-запрос не создаёт запись аудита.

### Инварианты

- IN-16.1. `audit_logs` append-only.

### DoD

- [ ] FR-16.1–16.4; тесты зелёные.
