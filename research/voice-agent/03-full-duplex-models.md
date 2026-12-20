# Full-duplex: модели, API и как это понимать

## Два разных «full-duplex»

1. **Модельный (native) full-duplex** — одна модель одновременно слушает и генерирует речь: перебивания, backchannel («угу», «да»), паузы. Примеры: Moshi, PersonaPlex, Qwen3.8 Omni Realtime (по заявлению вендора).
2. **Продуктовый/каскадный full-duplex** — STT → LLM → TTS, но с потоковым вводом/выводом, VAD, перебиванием и обрезкой уже произнесённого ответа. Пользователь может перебить агента; это ощущается как живой диалог, но внутри три отдельные модели и больше задержек. Так устроены Yandex Realtime API, LiveKit/Pipecat-пайплайны, Unmute.

Заказчик просит «true full-duplex». Поэтому в таблице ниже отдельно отмечено, что именно заявлено.

## Сводная таблица

| Модель/API | Что это | Русский | Full-duplex | Инструменты/файлы | Доступ/лицензия | Комментарий |
|---|---|---|---|---|---|---|
| **Qwen3.8-Omni-Flash-Realtime** | Проприетарная API-модель (Alibaba/QwenCloud) | Да, русский в списке 28 некитайских языков; вход 60+, выход 30+ | **Да, заявлен full-duplex**; перебивание | Function calling, MCP, MCP-approval; мультимодальный вход (текст/аудио/видео) | QwenCloud/Alibaba Cloud; регион Singapore/Beijing; цена за токены; 60 RPM | Самый прямой кандидат на «настоящий» full-duplex с русским; вопрос доступа/оплаты из РФ и условий хранения |
| **Yandex Realtime API** | Управляемый каскад LLM + SpeechKit ASR + TTS | Да, русский основной | Продуктовый: перебивание через truncate; не S2S-модель | Function calling, MCP, File Search, Web Search, мультиагентность, переменные | Yandex AI Studio; российское облако; OpenAI-Realtime-совместимый WebSocket | Самый низкий барьер в РФ; данные в РФ; но строго это не модельный full-duplex |
| **Qwen3-Omni (open weights)** | Открытая модель 30B-A3B, Thinker–Talker | Да: 19 языков речи на вход, 10 на выход, русский есть | Заявлены realtime streaming/natural turn-taking; **native full-duplex не подтверждён** | Function calling (в cookbook), мультимодальный вход | Apache 2.0; веса на HF/ModelScope; API DashScope | Тяжёлая: нужен GPU (ориентир по квантованной карте — 32–48 ГБ VRAM; полные веса — больше); может быть self-hosted вариантом |
| **Moshi (Kyutai)** | Открытая S2S-модель 7B + кодек Mimi | **Нет**: только английский; FAQ прямо это говорит | **Да**, модельный full-duplex | Нет встроенных инструментов/файлов | Код MIT/Apache; веса CC-BY 4.0; GPU (24 ГБ для PyTorch; практическая задержка ~200 мс на L4) | Референс архитектуры; не подходит для русского без дообучения |
| **PersonaPlex-7B (NVIDIA)** | Открытая full-duplex S2S-модель; роль текстом + голос аудио | **Нет**: на HF язык `English`; в обсуждениях — English-only, другие языки не оптимизированы | **Да**, слушает и говорит одновременно; роль и голос | Нет встроенных файловых инструментов | NVIDIA Open Model License; веса на HF; 7B | Показывает, как можно задавать роль и голос в S2S; для русского — только после дообучения |
| **StepAudio 3 Realtime / Step-Audio 2** | Китайские realtime/S2S-модели StepFun | **Нет** (Chinese/English; в Step-Audio 2 оценка по CJK/EN/AR) | Realtime/двусторонний API | Есть API-инструменты? проверять | StepFun API; открытые веса Step-Audio 2 | Не подходит под русский без отдельного TTS/ASR-каскада |
| **GLM-4-Voice / GLM-Realtime** | Zhipu: end-to-end voice, realtime API | **Нет** (Chinese/English) | Realtime; родная модель — end-to-end | Realtime: function calling, MCP по документации | Open weights GLM-4-Voice; API BigModel | Не подходит под русский |
| **Doubao Realtime (Volcengine)** | End-to-end realtime speech API ByteDance | **Нет** (Chinese/English) | Realtime, stream | — | Volcengine | Не подходит под русский; TTS Doubao, наоборот, умеет ru |
| **MiniMax TTS** | TTS API (не диалоговая модель) | **Да**, 40 языков, русский есть | Нет (TTS); есть streaming и отмена для barge-in | — | MiniMax API | Компонент для каскада, не замена диалогу |
| **Sber GigaChat Omni** | Мультимодальная LLM (текст/изображение/аудио/видео) | Да (русский) | Нет: отвечает текстом | — | По сообщениям, веса MIT + API; 432B-A28B | Может быть сильной моделью для анализа, но не голосовым выводом |
| **Sber GigaChat Audio** | Аудио-LLM: до 120 минут аудио, таймкоды, саммари | Да | Нет: текст на выходе | — | GigaChat | Анализ записей/транскриптов, не realtime-диалог |
| **Sber Omnimodal Full-Duplex** | Анонс (ноябрь 2026): русский realtime-диалог + видео | Да | Заявлен full-duplex | — | Публичного API/весов в найденных источниках нет | Следить; потенциально главный русский вариант, если откроют доступ |

## Детали по ключевым кандидатам

### Qwen3.8-Omni-Flash-Realtime

- Страница модели: https://www.qwencloud.com/models/qwen3.8-omni-flash-realtime?region=ap-southeast-1
- Заявлено: full-duplex audio-video interaction; speech interruption; 60+ языков входа, 30+ выхода; function calling и MCP; мультимодальный вход.
- Список голосов и языков: https://www.alibabacloud.com/help/en/model-studio/omni-voice-list. В «28 некитайских языках» есть русский; в голосах есть, например, `Alek`, `Tina`, `Katerina`. Для старых Qwen3-Omni — 9 некитайских языков, русский тоже есть.
- Параметры сессии: VAD `server_vad`/`semantic_vad`, перебивание, `instructions` (роль), `enable_input_audio_transcription` (транскрипция входа встроенной ASR), function calling/MCP: https://help.aliyun.com/en/model-studio/omni-realtime-python-sdk
- Регионы: Singapore и Beijing; нужен workspace-домен и API-ключ.
- Цена (на момент проверки): audio input $0.93/1M токенов, text/image/video input $0.23/1M, text output $0.7/1M, text+audio output $1.87/1M; лимит 60 RPM.
- Qwen3.8/3.5 Omni — проприетарные API-модели; открытые веса есть у Qwen3-Omni (предыдущее поколение): https://github.com/QwenLM/Qwen3-Omni

**Что проверить:** доступ из РФ/оплата; реальное качество русского голоса и распознавания; задержка первого аудио; работа function calling/MCP с файлами; удержание роли; цена одной 10–15-минутной защиты.

### Yandex Realtime API

- Блог с архитектурой и примерами: https://yandex.cloud/ru-kz/blog/realtime-api-voice-agents-yandex-ai-studio
- Каскад: LLM + SpeechKit ASR + TTS. Перебивание: клиент отслеживает, сколько аудио реально проиграно, и отправляет `conversation.item.truncate`; в историю попадает только произнесённая часть ответа.
- Инструменты: function calling, MCP, File Search (индекс по файлам), Web Search. Мультиагентность. Переменные в промпте. Настройки VAD/конца реплики.
- Протокол OpenAI Realtime по WebSocket; можно использовать OpenAI Agents SDK (это SDK/протокол, не модели OpenAI); примеры: https://github.com/yandex-ai-studio/yandex-ai-studio-api-examples
- Голоса и TTS/ASR — SpeechKit; streaming-распознавание/синтез: https://yandex.cloud/ru-kz/docs/speechkit/stt/streaming , https://yandex.cloud/ru-kz/docs/speechkit/tts/index
- Для API-сессий наш бэкенд должен сам сохранять события/транскрипт/аудио (в тестовом интерфейсе артефакты есть, но это не то же самое, что наш сервер).
- **Ориентир по цене (вторичные источники; проверить):** входящее аудио ~0,0264 ₽/с, исходящее TTS Live ~0,05 ₽/с (~3 ₽/мин), плюс токены LLM и инструменты: https://aidev.monster/golosovoj-ii-agent-dlya-zvonkov/ , https://vibecoding.ru/news/2026/11/13/yandex-speech-realtime-live-voice
- **Ограничение:** это каскад, а не одна S2S-модель. «True» модельный full-duplex не заявлен; продуктовая задержка/естественность будут зависеть от ASR/LLM/TTS и сети.

### Qwen3-Omni с открытыми весами

- README: https://github.com/QwenLM/Qwen3-Omni. Apache 2.0.
- 119 текстовых языков, 19 языков входа речи, 10 языков выхода речи; русский есть в обоих списках.
- 30B-A3B MoE; Thinker–Talker; мультимодальный вход; ответы текстом и речью; realtime streaming с естественным turn-taking; function calling доступен в cookbook.
- По карточкам квантованных версий ориентир — 32–48 ГБ VRAM (полные веса — больше); это не «запустить на маленькой ВМ».
- **Не подтверждено**, что это модельный full-duplex в смысле Moshi/PersonaPlex. Если нужен именно он, проверять именно поведение и, возможно, смотреть на Qwen3.8 Realtime API.

### Moshi и PersonaPlex

- **Moshi**: https://github.com/kyutai-labs/moshi. Два аудиопотока (пользователь и модель), full-duplex; английский. Теоретическая задержка 160 мс, практическая ~200 мс на L4. Код MIT/Apache, веса CC-BY 4.0.
- **PersonaPlex**: https://research.nvidia.com/labs/adlr/personaplex/ ; https://huggingface.co/nvidia/personaplex-7b-v1. Full-duplex, роль задаётся текстом, голос — аудиопромптом; 7B; лицензия NVIDIA Open Model License; английский. В обсуждении HF подтверждают English-only и спрашивают про другие языки.
- Оба полезны как архитектурные референсы и для бенчмарков, но не как готовое русское решение.

### Sber

- **GigaChat Omni** (27–28 ноября 2026): мультимодальная модель (текст/изображение/аудио/видео), отвечает текстом; сообщения о весах под MIT и API; 432B-A28B. Может быть кандидатом на роль «умной модели» для разбора: https://huggingface.co/ai-sage/GigaChat3.5-Omni-432B-A28B
- **GigaChat Audio**: аудио-LLM, принимает до 120 минут аудио, выдаёт таймкоды/описания/саммари; текст на выходе: https://giga.chat/blog/posts/gigachat-audio
- **Omnimodal Full-Duplex**: анонс (AI Journey, ноябрь–декабрь 2026) — русский realtime-диалог с одновременным анализом видео. Публичного API/весов не нашли: https://ai.cnews.ru/news/line/2026-11-30_sberbank_predstavil_omnimodal

## Исследования и бенчмарки

- **Full-Duplex-Bench v2** (ACL 2026, short): фреймворк оценки дуплексных диалоговых систем с автоматическим экзаменатором, сценарии Daily/Correction/Entity Tracking/Safety, темп Fast/Slow: https://aclanthology.org/2026.acl-short.4/ — полезно как модель для оценки нашего агента-экзаменатора.
- **Full-Duplex-Bench** (ASRU 2025): бенчмарк turn-taking для дуплексных spoken dialogue models: https://dblp.org/rec/conf/asru/LinLLWALL25.html
- **MoshiRAG** (Kyutai, апрель 2026): асинхронный поиск знаний для full-duplex speech LM; блог https://kyutai.org/blog/2026-04-30-moshi-rag/ , статья https://arxiv.org/abs/2604.12928 — концепт «модель продолжает слушать и говорить, а знания подтягиваются асинхронно». Полезно для подключения файлов/логов без остановки диалога.

## Практические выводы для нашего проекта

- Если «true full-duplex» понимать строго как модельный, то сегодня это **Qwen3.8 Omni Realtime** (API, доступ проверять) или будущие открытые/российские модели; Moshi/PersonaPlex не подходят по языку.
- Если достаточно **продуктового перебивания и потокового диалога**, то **Yandex Realtime API** — самый короткий путь с русским и данными в РФ.
- Каскад с русскими STT/TTS и китайской/российской LLM даёт больше контроля и приватности, но «true full-duplex» в модели нет; есть продуктовая реализация.
- Yandex и Qwen — не бесплатные и не локальные: аудио уходит провайдеру. Условия хранения нужно проверить до выбора.
- Ни один найденный готовый продукт не закрывает одновременно: русский + true full-duplex + загрузка файлов + индивидуальные ссылки + наша админка + передача в сильную модель. Собственный слой нужен в любом случае.
