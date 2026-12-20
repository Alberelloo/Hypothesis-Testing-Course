# Задачи T11–T13: проверка и админка сессий

Общие контракты — [README.md](README.md) §5, §10.

---

## T11 — Воркер проверки (пакет → LLM → черновик)

**Цель.** После защиты собрать пакет сессии и вызвать проверяющую модель.

**Зависит от:** T04, T05, T10.

### Требования (FR)

- FR-11.1. `schedule_verification(session_id)` — создаёт `jobs(type=verifier, payload={"session_id":...}, status=pending)`. Идемпотентно: если по session уже есть `pending`/`running` job — не создавать дубль.
- FR-11.2. Worker (фоновый процесс/цикл) берёт `pending` job, ставит `running`, выполняет, ставит `done`/`failed` (+`last_error`, +`attempts`).
- FR-11.3. Пропуск пустых сессий: если у сессии нет ни одной `turns(role=student)` — job → `done`, но `Assessment` не создаётся; в `jobs.last_error` не пишем ошибку.
- FR-11.4. Построение `SessionPackage`:
  - `turns` (seq, role, text, ts_start/ts_end, audio_duration_s);
  - `files` (name, kind, sha256, extracted_text);
  - `dialog` мета (provider, model_id, voice);
  - `verifier` = `verifier_config` из `links.config_snapshot` (role_prompt, criteria, reference_materials);
  - `meta` (duration_s, usage_cost);
  - `grader_report` — отсутствует в MVP (null).
- FR-11.5. Вызов LLM через OpenAI-совместимый адаптер: `provider` из verifier_config → настройки из `LLM_PROVIDERS` (base_url, api_key, default_model); `model_id` из verifier_config (или default_model). Таймаут запроса 120 с; при `provider_unavailable`/сетевой ошибке — до 3 попыток с backoff (1с/2с/4с), затем job → `failed`.
- FR-11.6. Промпт проверки строится из `role_prompt` + `criteria` (JSON) + `reference_materials` + `SessionPackage`; требование к модели: вернуть строго JSON по README §10, без markdown.
- FR-11.7. Парсинг результата: JSON → проверить, что `criteria` непустой, `id` совпадают с конфигом, `level` в диапазоне; иначе `last_error="invalid_verifier_output"`, job → `failed`.
- FR-11.8. Создать/обновить `Assessment` (одна запись на сессию): `status=draft`, `criteria_results`, `summary`, `gaps`, `recommended_followup`, `verifier_config` (снапшот). Обновление перезаписывает draft, не создавая дубль.

### Контракты (SessionPackage, внутренний)

```json
{
  "session_id": "...",
  "student_label": "...",
  "dialog": {"provider":"yandex_realtime","model_id":"...","voice":"..."},
  "verifier": {"role_prompt":"...","criteria":[...],"reference_materials":"..."},
  "turns": [{"seq":1,"role":"agent","text":"...","ts_start":0.0,"ts_end":1.2,"audio_duration_s":1.2}],
  "files": [{"name":"...","kind":"code","sha256":"...","extracted_text":"..."}],
  "meta": {"duration_s":540,"usage_cost":{...}},
  "grader_report": null
}
```

### Корнер-кейсы

- Сессия не `completed` → job пропустить (`failed`, `last_error="session_not_completed"`).
- LLM вернул не-JSON или не по схеме → `failed` `invalid_verifier_output`.
- `criteria` в конфиге пустой → не бывает (T04 запрещает).
- Повторный вызов `schedule_verification` по `done`-сессии с `Assessment(draft)` → создать новый `pending` job (re-run); с `finalized` → 409 (re-assess запрещён после финализации).
- LLM-провайдер недоступен → `failed` `provider_unavailable`, job можно ретраить.

### Тест-кейсы (mock LLM)

- [ ] schedule создаёт ровно один pending job; повторный вызов не дублирует.
- [ ] worker выполняет job → Assessment(draft) с результатом.
- [ ] пустая сессия → job done, Assessment не создан.
- [ ] невалидный JSON от LLM → job failed `invalid_verifier_output`.
- [ ] level вне диапазона → failed.
- [ ] id критерия не из конфига → failed.
- [ ] re-run при finalized → 409/не создаёт job.

### Инварианты

- IN-11.1. Одна запись `Assessment` на сессию.
- IN-11.2. `Assessment.status` меняется только `draft→finalized`.
- IN-11.3. Проверяющая модель получает только данные сессии, не чужое.

### DoD

- [ ] FR-11.1–11.8; тесты зелёные.

---

## T12 — Админка сессий и финализация

**Цель.** Список/карточка сессий, просмотр транскрипта/аудио/файлов, финализация черновика.

**Зависит от:** T10, T11, T16.

### Требования (FR)

- FR-12.1. `GET /api/v1/admin/sessions` — пагинация, фильтры `pipeline_id`, `status`, `q` (по student_label).
- FR-12.2. `GET /api/v1/admin/sessions/{id}` — карточка: link/student_label, status, duration, provider/model/voice, usage_cost, `turns` (по seq), `files`, `assessment` (если есть), error.
- FR-12.3. Аудио: `GET /api/v1/admin/sessions/{id}/user-audio` (student.wav) и `GET /api/v1/admin/turns/{turn_id}/audio` (agent.wav). 404 если нет.
- FR-12.4. `POST /api/v1/admin/sessions/{id}/assess` — ручной re-run проверки (только если нет `finalized`): вызывает `schedule_verification`.
- FR-12.5. `POST /api/v1/admin/assessments/{id}/finalize` — финализация. Тело опционально: если есть — заменяет `criteria_results`/`summary`/`gaps`/`recommended_followup` и ставит `status=finalized`, `finalized_by=email`, `finalized_at=now`; без тела — финализирует как есть.
- FR-12.6. Аудит: `assess` → `write_audit(action=update, entity="assessment", entity_id=id)`; `finalize` → `write_audit(action=finalize, entity="assessment", entity_id=id)`.

### Контракты (API)

`POST /assessments/{id}/finalize`:
```json
{"criteria_results":[...], "summary":"...", "gaps":[...], "recommended_followup":"..."}
```
→ `200` с обновлённым assessment.

### Корнер-кейсы

- Сессия/assessment не найден → 404.
- Финализировать уже `finalized` → 409.
- `finalize` с `criteria_results` не по схеме → 422.
- `assess` при `finalized` → 409; при статусе сессии не `completed` → 409; при уже `pending` job → `conflict` (уже в очереди).
- `user-audio`/`turn-audio` без файла → 404.

### Тест-кейсы

- [ ] список с фильтрами и пагинацией.
- [ ] карточка содержит turns по seq и files.
- [ ] user-audio и turn-audio возвращают байты; 404 при отсутствии.
- [ ] assess → создаёт job (проверяется в T11).
- [ ] finalize без тела → finalized.
- [ ] finalize с телом → заменяет результат и ставит finalized.
- [ ] повторный finalize → 409.

### Инварианты

- IN-12.1. `finalized` необратим; `finalized_by`/`finalized_at` заполнены.
- IN-12.2. Админские ручки требуют JWT (T02).

### DoD

- [ ] FR-12.1–12.5; тесты зелёные.

---

## T13 — Экспорт пакета сессии

**Цель.** Скачать всё по сессии одним архивом.

**Зависит от:** T10, T11.

### Требования (FR)

- FR-13.1. `GET /api/v1/admin/sessions/{id}/export` → `application/zip`, attachment `session-{id}.zip`.
- FR-13.2. Состав архива:
  - `transcript.json` — turns (seq, role, text, ts, audio_duration_s, barge_in);
  - `transcript.md` — человекочитаемый диалог;
  - `audio/user.wav` (если есть);
  - `audio/turn-{seq}.wav` (аудио агента);
  - `files/{name}` — оригиналы;
  - `assessment.json` — если есть;
  - `meta.json` — session + link + config_snapshot (без секретов).
- FR-13.3. Отсутствующие объекты — пропускать (не падать), указывать в `missing.txt`.

### Корнер-кейсы

- Сессия не найдена → 404.
- Нет файлов/аудио → архив без этих разделов + `missing.txt`.
- Объект в ObjectStore удалён, но в БД есть ссылка → пропуск + запись в `missing.txt`.

### Тест-кейсы (fake ObjectStore)

- [ ] export возвращает zip; внутри все ожидаемые файлы.
- [ ] `transcript.md` содержит реплики в порядке seq.
- [ ] отсутствующий объект → `missing.txt` содержит путь.
- [ ] 404 для несуществующей сессии.

### Инварианты

- IN-13.1. Экспорт не содержит ключей/секретов.
- IN-13.2. Экспорт отражает ровно сохранённые данные сессии.

### DoD

- [ ] FR-13.1–13.3; тесты зелёные.
