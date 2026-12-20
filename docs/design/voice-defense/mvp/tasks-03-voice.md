# Задачи T09–T10: голосовой слой

Общие контракты — [README.md](README.md) §8–§9.

---

## T09 — VoiceBackend + YandexRealtimeBackend

**Цель.** Реализовать провайдер-агностичный интерфейс и рабочий адаптер Yandex Realtime API.

**Зависит от:** T01.

### Требования (FR)

- FR-9.1. Интерфейс `VoiceBackend` ровно как в README §8 (включая `send_text`).
- FR-9.2. `SessionConfig` (dataclass) с полями из README §8; сериализуется в конфиг провайдера.
- FR-9.3. `YandexRealtimeBackend`:
  - открывает WS к Yandex Realtime (URL/ключи из env `YANDEX_API_KEY`, `YANDEX_FOLDER_ID`);
  - `connect` передаёт роль (`role_prompt`), `voice`, `language`, `turn_detection` (тишина/порог), инструкции, лимиты, включение транскрипции входа;
  - `send_audio` кодирует PCM-чанк (16 кГц mono) в base64 и шлёт в провайдера;
  - `send_text` шлёт текстовую реплику;
  - `events()` нормализует события провайдера в `Event` (README §8): `session_created`, `ready`, `user_transcript`, `agent_text`, `agent_audio`, `agent_turn_start/end`, `tool_call`, `tool_output`, `interrupted`, `usage`, `finished`, `error`;
  - `interrupt()` останавливает текущий ответ: отправляет `response.cancel`, а при известном `item_id` — также `conversation.item.truncate`; при `input_audio_buffer.speech_started` во время ответа агента вызывается автоматически;
  - `pause()`/`resume()` отключают и возвращают VAD через `session.update`, чтобы приостановить диалог;
  - `events()` дополнительно отдаёт `user_speech_started` всегда при начале речи пользователя;
  - `close()` идемпотентен.
- FR-9.4. Транспорт инъектируем (тесты используют fake-WS, воспроизводящий скрипт событий; реального сетевого вызова в тестах нет).
- FR-9.5. При ошибке соединения/события провайдера — `Event(type="error", code="provider_error", message=...)`.

### Контракты (структуры)

```python
class SessionConfig:
    provider: str            # "yandex_realtime"
    model_id: str | None
    voice: str
    language: str
    role_prompt: str
    question_bank: list[dict]
    probing_instructions: str
    turn_detection: dict
    file_access: bool
    max_turns: int
    max_duration_s: int
    file_context: str        # краткая карточка сдачи (текст)
```

`Event` — dataclass с полем `type` и опциональными полями согласно §8.

### Корнер-кейсы

- Провайдер отдаёт событие `error` → нормализуется в `Event(type="error")`, соединение закрывается.
- `agent_audio` приходит кусками → отдаётся как последовательность `Event(type="agent_audio", data=...)` без склейки.
- `user_transcript` с `final=false` (промежуточный) и `final=true` (финальный).
- `interrupt()` до `ready` — no-op (или отложить); `close()` без `connect()` — no-op.
- Пустой аудио-чанк — не отправлять.

### Тест-кейсы (на fake-WS)

- [ ] connect передаёт role_prompt/voice/language/turn_detection в сессию.
- [ ] send_audio кодирует в base64 и шлёт.
- [ ] последовательность провайдерских событий → корректная последовательность `Event`.
- [ ] `user_transcript` final=true и final=false различаются.
- [ ] `agent_audio` кусками → столько же `agent_audio` событий.
- [ ] `interrupt()` шлёт `response.cancel` (и truncate при известном item_id).
- [ ] `speech_started` во время ответа агента автоматически отправляет `response.cancel`.
- [ ] `pause()` отключает VAD, `resume()` возвращает его.
- [ ] ошибка провайдера → `Event(type="error")`.
- [ ] close идемпотентен.

### Инварианты

- IN-9.1. Все адаптеры отдают только нормализованные `Event`, без вендор-специфики наружу.
- IN-9.2. Ключи Yandex не логируются и не покидают сервер.

### DoD

- [ ] FR-9.1–9.5; тесты на fake-WS зелёные.

---

## T10 — WS-сессия диалога + реплики/аудио

**Цель.** Провести защиту: создать сессию, стримить аудио, писать реплики и аудио, обрабатывать перебивание и текстовый ввод, корректно завершать.

**Зависит от:** T07, T08, T09.

### Требования (FR)

- FR-10.1. `WS /ws/student/{token}/call`. Аутентификация по токену ссылки.
- FR-10.2. Старт: если `link.status=opened` и сессии нет → создать `sessions` (provider/model_id/voice/language из `config_snapshot`, `status=in_progress`, `started_at=now`), перевести `link.status=in_progress`, отправить `session_created`. Требует `consent_accepted_at != null`; иначе `error {code:"consent_required"}` и close `4401`.
- FR-10.3. `provider=qwen_omni_realtime` → `Event(type="error", code="not_implemented")` и close `4001` (до T15).
- FR-10.4. Аудио: `audio` → `backend.send_audio`; параллельно пишется полный студенческий поток в `audio/sessions/{session_id}/user.wav` (ObjectStore), `user_audio_duration_s` на финише.
- FR-10.5. Реплики: `user_transcript(final=true)` → создать/обновить `turns(role=student, text)`; `agent_text(final=true)` → создать `turns(role=agent, text)`; `seq` монотонный.
- FR-10.6. Аудио агента: куски `agent_audio` накапливаются, на `agent_turn_end` пишутся в `audio/turns/{turn_id}.wav`, в `turns.agent_audio_storage_key` и `audio_duration_s`.
- FR-10.7. Перебивание: `interrupt` от клиента → `backend.interrupt()`; текущему agent-turn выставить `barge_in=true`.
- FR-10.8. Текстовый ввод: `text` → создать `turns(role=student, text)`, `backend.send_text(text)`.
- FR-10.9. Лимиты: достигнут `max_turns` (число student-реплик) → close `4002`, завершить сессию; `max_duration_s` → завершить как `completed`.
- FR-10.10. Завершение: `finish` → записать `user.wav`, `ended_at`, `status=completed`, `link.status=completed`, отправить `finished`, close `1000`. Затем вызвать `schedule_verification(session_id)` (идемпотентно, см. T11).
- FR-10.11. Обрыв клиента без `finish`: сессия остаётся `in_progress` и доступна для продолжения до конца `max_duration_s` (+ grace); повторное подключение с тем же токеном возобновляет её (server отправляет `session_created` с `resumed=true`, при наличии реплик — `history`, затем продолжает). Новый сокет на уже активную ссылку заменяет старый и продолжает ту же сессию, не создавая вторую. В роль/инструкции провайдера добавляется история реплик. По истечении окна: есть ≥1 student-реплика → `completed` (+`schedule_verification`), иначе `failed` (`client_disconnected`). Провайдерская ошибка → 1 ретрай, при неудаче `failed` (`provider_error`), close `4001`.
- FR-10.12. `usage`-события суммируются в `sessions.usage_cost` (поля input_tokens/output_tokens/audio_in_s/audio_out_s; cost=0 на этом этапе).

### Контракты (WS)

Протокол — README §9. Порядок сообщений клиента: `start` → (`audio` | `text` | `interrupt`) … → `finish`.

### Корнер-кейсы

- `start` на `link.status=completed/revoked/expired` → close `4409` без сессии.
- `start` без принятого согласия → `consent_required`, close `4401`.
- Повторный `start` при существующей `in_progress`-сессии — вернуть текущую сессию (не создавать дубль).
- `audio` до `start` — игнорировать (или close 4001) — **зафиксировать: игнорировать с `error`-событием**.
- `finish` до `start` — close `4409`.
- Пустая сессия (ни одной student-реплики) + `finish` → `completed`, но проверка не запускается (см. T11).
- `user_transcript` final=false — не создавать turn (только стримить в клиент).
- Два `finish` подряд — второй no-op (идемпотентность).
- Обрыв без `finish` → сессия в `in_progress`; reconnect тем же токеном до конца сессии → resume с историей (не создаёт новую сессию); новый сокет вытесняет старый; после истечения сессии — финализация по правилу FR-10.11.

### Тест-кейсы (fake-`VoiceBackend`, TestClient WS)

- [ ] start создаёт сессию и переводит link в `in_progress`.
- [ ] audio-чанки доходят до backend и пишутся в user.wav (fake ObjectStore).
- [ ] user/agent реплики сохраняются с монотонным seq.
- [ ] agent-аудио на `agent_turn_end` попадает в ObjectStore и в turn.
- [ ] interrupt выставляет barge_in и зовёт backend.interrupt.
- [ ] text создаёт student-turn и зовёт send_text.
- [ ] max_turns → close 4002 и завершение.
- [ ] finish → completed, link=completed, `finished`.
- [ ] обрыв без finish → сессия `in_progress`; reconnect тем же токеном → resume (тот же session_id) с `history`; активный старый сокет заменяется; на ссылку остаётся одна сессия.
- [ ] обрыв без finish + истечение 60 с (fake-таймер) → с репликой `completed`, без реплик `failed`.
- [ ] qwen provider → `not_implemented`, close 4001.
- [ ] завершённая ссылка не стартует новую сессию.

### Инварианты

- IN-10.1. `seq` монотонный.
- IN-10.2. Завершённая сессия не принимает `audio`/`text`.
- IN-10.3. Студенческий аудио и аудио агента в ObjectStore, не в git.
- IN-10.4. `usage_cost` накапливается, не перезаписывается.

### DoD

- [ ] FR-10.1–10.12; тесты зелёные.
