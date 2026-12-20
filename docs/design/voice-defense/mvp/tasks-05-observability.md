# Задачи T14–T15: наблюдаемость, стоимость, Qwen-адаптер

Общие контракты — [README.md](README.md).

---

## T14 — Наблюдаемость и стоимость сессии

**Цель.** Логи с контекстом сессии, расчёт стоимости, минимальные метрики.

**Зависит от:** T10, T11.

### Требования (FR)

- FR-14.1. Структурированные логи (JSON): обязательные поля `session_id`, `event`, `provider` (где применимо), `turn` (где применимо); **без** секретов/персональных аудио.
- FR-14.2. `compute_cost(provider, usage) -> float` в рублях. Тарифы из env `COST_RATES` (JSON). Отсутствие/пустой → стоимость 0. Некорректный JSON → ошибка конфигурации на старте.
- FR-14.3. При завершении сессии: `sessions.usage_cost.cost = compute_cost(provider, usage)` (диалог; использует audio_in_s/audio_out_s/input_tokens/output_tokens). После вызова проверяющей LLM `usage_cost.verifier_cost` пополняется по её токенам, а `usage_cost.total_cost = cost + verifier_cost`.
- FR-14.4. `GET /api/v1/admin/metrics` → `200`:
```json
{
  "sessions_total": 10, "sessions_completed": 7, "sessions_failed": 3,
  "duration_total_s": 5400, "cost_total": 12.5, "cost_currency": "RUB",
  "cost_by_pipeline": {"<pipeline_id>": {"sessions": 4, "cost": 6.2, "cost_avg": 1.55, "dialog_cost": 5.8, "verifier_cost": 0.4}}
}
```
- FR-14.5. Ошибки провайдера/LLM логируются с `session_id` и `error`.
- FR-14.6. `GET /api/v1/admin/costs` → `200`: итог в рублях и группы по пайплайнам (`cost_total`, `cost_avg`, `sessions_count`, `dialog_cost_total`, `verifier_cost_total`, `dialog_model_name`, `verifier_model_name`, `session_statuses`, `link_statuses`, `links_count`) с разбивкой `items` по сессиям (`dialog_cost`, `verifier_cost`, `total_cost`, `dialog_model_name`, `verifier_model_name`, `student_label`, `status`, `duration_s`).

### Корнер-кейсы

- `COST_RATES` отсутствует/пустой → стоимость 0 (не падать).
- `usage_cost` отсутствует (failed до записи usage) → cost=0, duration учтён.
- Метрики без сессий → нули, `cost_by_pipeline={}`.

### Тест-кейсы

- [ ] `compute_cost` по заданным тарифам возвращает корректное число; пустой тариф → 0.
- [ ] завершение сессии записывает cost>0 при ненулевых тарифах.
- [ ] проверяющая LLM добавляет `verifier_cost` по фактическим токенам; `total_cost = cost + verifier_cost`.
- [ ] `/admin/metrics` и `/admin/costs` агрегируют корректно (fixture с несколькими сессиями).
- [ ] логи не содержат API-ключей (проверка по образцу).
- [ ] невалидный `COST_RATES` → ошибка на старте.

### Инварианты

- IN-14.1. `cost` считается по факту usage и тарифам, не хардкодится.
- IN-14.2. В логах нет секретов.

### DoD

- [ ] FR-14.1–14.5; тесты зелёные.

---

## T15 — Qwen-адаптер (следующий этап, не MVP)

**Цель.** Подключить Qwen3.8-Omni-Flash-Realtime как второй голосовой бэкенд.

**Зависит от:** T09, T10.

### Требования (FR)

- FR-15.1. `QwenOmniBackend` реализует `VoiceBackend` (README §8): `connect/send_audio/send_text/events/interrupt/close`.
- FR-15.2. Конфиг: `voice` (из списка Qwen, напр. `Tina`/`Alek`), `language`, `turn_detection` (`server_vad`/`semantic_vad`, пороги), `enable_input_audio_transcription=true`.
- FR-15.3. `send_audio`: PCM 16 кГц mono; `send_text`: текстовая реплика.
- FR-15.4. `events()` нормализует Qwen-события в те же `Event`-типы, что и Yandex (в т. ч. `interrupted`, `usage`, `finished`).
- FR-15.5. `interrupt()` → speech interruption.
- FR-15.6. В T10 снять `not_implemented` для `qwen_omni_realtime`; провайдер выбирается по `dialog_models.provider`.

### Корнер-кейсы

- `server_vad` vs `semantic_vad` — разные параметры; невалидный режим → `validation_error`.
- Выходной аудио Qwen 24 кГц → клиент воспроизводит как есть (или адаптер ресемплит) — **зафиксировать: адаптер отдаёт байты без ресемпла, клиент указывает sample_rate в `agent_audio`** (добавить поле `sample_rate` в событие).
- `voice` не из списка Qwen → `validation_error`/`provider_error`.

### Тест-кейсы (fake-WS)

- [ ] connect передаёт voice/language/VAD/transcription.
- [ ] события Qwen → нормализованные `Event`.
- [ ] `interrupt()` шлёт interruption.
- [ ] `agent_audio` с `sample_rate=24000`.
- [ ] в T10 сессия с `qwen_omni_realtime` стартует (не `not_implemented`).

### Инварианты

- IN-15.1. Наружу — только нормализованные `Event` (как IN-9.1).
- IN-15.2. Ключ Qwen не логируется.

### DoD

- [ ] FR-15.1–15.6; тесты зелёные; сквозной сценарий на Qwen проходит (если доступен ключ).
