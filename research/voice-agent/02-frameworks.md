# Фреймворки и self-hosted платформы

Терминологическое разделение:

- **Фреймворк** — библиотека/рантайм, из которого мы собираем своего агента.
- **Платформа** — готовое приложение с UI, workflow, звонками, логами.
- **Модель/API** — сам голосовой или текстовый интеллект (см. `03-full-duplex-models.md`).

## Сводно

| Проект | Тип | Лицензия | Транспорт | Фишки | Ограничения / что проверить |
|---|---|---|---|---|---|
| **LiveKit Agents** | Фреймворк (Python/Node) | Apache 2.0; модели turn detection — отдельная LiveKit Model License | WebRTC, SIP, свои клиентские SDK | semantic turn detection, перебивание, MCP, встроенное тестирование, self-host сервера LiveKit, плагины STT/LLM/TTS/Realtime | Нет русского из коробки; нужны свои плагины; LiveKit Cloud из РФ не проверен |
| **Pipecat** | Фреймворк (Python) | BSD-2-Clause | WebSocket, LiveKit, SmallWebRTC, Daily, WebRTC и др. | Много STT/LLM/TTS-плагинов, в т. ч. Qwen, DeepSeek, Piper, MiniMax, Fish, XTTS; S2S-плагины; Flows; клиентские SDK | Нативного Qwen-Omni S2S в списке не нашли; можно добавить свой; open-source, но эксплуатацию приложения пишем сами |
| **TEN Framework** | Фреймворк/агентные примеры | Apache 2.0 с доп. условиями; часть packages — Apache 2.0 | RTC (примеры на Agora), WebSocket | VAD, turn detection, RTC, мультиязычные примеры, self-host через Docker | Базовые примеры требуют Agora App ID + OpenAI + Deepgram + ElevenLabs; для РФ/русского всё переписывать; сложнее |
| **Vocode** | Библиотека | MIT (по обзору; проверить LICENSE) | Веб/телефония/встречи | Голосовые агенты на LLM, инструменты, запись | Проверить активность и наличие современного full-duplex/перебивания; не платформа |
| **Dograh** | Self-hosted платформа | BSD-2-Clause | Docker, браузер | «Открытая платформа голосовых ИИ-агентов», форк Pipecat; свой UI | Насколько поддерживает русский/full-duplex/файлы — проверить; не наша кастомная админка |
| **OpenRing** | Self-hosted платформа/API | Не проверял | Телефония (Twilio/Telnyx/Plivo/Vonage/SIP), API | Позиционируется как self-hosted Vapi-альтернатива; Vapi-совместимый JSON; локальный стек Whisper+Ollama+Kokoro | Очень молодой (0.1.x, ноябрь 2026); не подтверждено, что full-duplex; телефонный фокус; лицензия/качество — проверить |
| **FastRTC** | Библиотека | В репозитории встречается MIT и Apache-2.0 — уточнить | WebRTC | Автоматическое определение речи/очереди; встроенные STT/TTS; простой Python-стек | Не полный фреймворк агента; лицензия неоднозначна; сам turn detection — не level «как LiveKit» |
| **WhisperLiveKit** | STT-инфраструктура | Apache 2.0 | WebSocket/браузер | Потоковое распознавание, идентификация говорящих | Только STT; не диалоговый агент |
| **Unmute (Kyutai)** | Референсный стек | Проверить | WebSocket + Next.js | Готовый каскад STT→LLM→TTS; любой OpenAI-совместимый LLM; протокол, вдохновлённый OpenAI Realtime; loadtest; скрипты | Нет tool calling (в README просят контрибуцию); русский у Kyutai STT/TTS не заявлен; 16 ГБ VRAM; не наш UI/роли/файлы |
| **Vui / tring** | Малые/новые проекты | Проверить | WebSocket/WebRTC | Каскад STT→LLM→TTS, локальные модели | Мало данных о зрелости; не строить на них без проверки |

## LiveKit Agents

Источник: https://github.com/livekit/agents (README), https://docs.livekit.io/agents/

Сильные стороны для нашей задачи:

- open-source ядро и сервер LiveKit можно поднять на своей ВМ;
- WebRTC-клиенты для браузера/мобильных платформ — хорошо для «ссылки, открыл, говоришь»;
- semantic turn detection (модель, отдельная лицензия), перебивание, шумоподавление;
- MCP-инструменты, тестовый фреймворк, субагенты/хендоффы;
- стек: можно выбрать STT/LLM/TTS или Realtime API; есть Python и Node SDK.

Что важно для нас:

- русского из коробки нет: нужны плагины или кастомные провайдеры для ASR/TTS/LLM;
- потоковый TTS и LLM для русского придётся подключать самим;
- LiveKit используется как транспорт/оркестратор, а ссылки, загрузка файлов, хранение и админка — наш код;
- лицензия LiveKit Agents — Apache 2.0, но модели turn detection — LiveKit Model License (не Apache) — проверить условия, если коммерческое использование.

## Pipecat

Источники: https://github.com/pipecat-ai/pipecat, https://docs.pipecat.ai

- Python, BSD-2-Clause; WebRTC/WebSocket/транспорты; мультиагентность и Flows; клиентские SDK.
- Очень широкий список сервисов: в STT/LLM/TTS есть DeepSeek, Qwen, Piper, MiniMax, Fish, XTTS, Whisper и др.
- В S2S-списке на момент проверки не было Qwen-Omni; при необходимости можно написать кастомный сервис.
- Подходит, если мы хотим самостоятельно собрать пайплайн и добавить русские ASR/TTS и наш веб-слой.

## TEN Framework

Источник: https://github.com/TEN-framework/ten-framework

- Open-source, ориентирован на realtime-диалоги; есть TEN VAD и TEN Turn Detection (последний заявлен как full-duplex).
- Примеры agent examples требуют Agora App ID/Certificate + OpenAI + Deepgram + ElevenLabs. Это не наш стек из-за доступа/языка, но архитектуру можно переписать под свои модели.
- Лицензия: Apache 2.0 с дополнительными условиями (см. LICENSE), часть пакетов — Apache 2.0. Нужна юридическая проверка, если код пойдёт в продукт.

## Dograh, OpenRing, Vocode

- **Dograh** — self-hosted платформа, BSD-2-Clause, на форке Pipecat; ставка на «разверни контейнеры и звони». Может быть быстрым каркасом, но русский и full-duplex не заявлены: https://www.dograh.com/hub/blogs/self-host-voice-agent-docker
- **OpenRing** — открытый self-hosted аналог Vapi; говорит на JSON Vapi; умеет локальный стек Whisper/Ollama/Kokoro. Очень новый; лицензию и реальное качество проверить: https://pypi.org/project/openring/
- **Vocode** — библиотека для голосовых агентов; MIT; есть интеграции с телефонией/встречами; возраст/активность и поддержку перебивания стоит проверить: https://docs.vocode.dev/welcome

## Прочие небольшие проекты

- **Vui** — потоковый ассистент STT→LLM→TTS на Python/WebRTC: https://pypi.org/project/vui-tts/
- **tring** — «open-source voice agent stack» с локальными моделями и streaming faster-whisper: https://pypi.org/project/tring/
- **WhisperLiveKit** — потоковое STT с идентификацией говорящих: https://github.com/QuentinFuxa/WhisperLiveKit
- **FastRTC** — WebRTC-библиотека с VAD/turn-taking и STT/TTS: https://github.com/gradio-app/fastrtc

## Что из этого важно для выбора

Нужно различать три решения, которые можно комбинировать:

1. **Транспорт/оркестрация:** LiveKit Agents, Pipecat, TEN, FastRTC или свой WebSocket-сервер.
2. **Интеллект:** managed realtime API (Yandex, Qwen) или каскад из STT+LLM+TTS.
3. **Приложение:** ссылки, файлы, роль, админка, хранение, аналитик — этого нет ни в одном фреймворке «под нас», пишется своё.

Практический вывод: **LiveKit Agents** и **Pipecat** — основные кандидаты на каркас, если строить каскад; **Yandex Realtime / Qwen Omni** позволяют вообще не собирать голосовой каскад, но добавляют зависимость от managed-провайдера. **TEN** — альтернатива, но с более тяжёлым входом и Agora-зависимостью в примерах. **Dograh/OpenRing** — быстрый старт, но нужно проверять, закрывают ли они русский, full-duplex и файлы.
