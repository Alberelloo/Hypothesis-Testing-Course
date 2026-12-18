# DSH для курса

Здесь лежит всё, что нужно, чтобы работать над курсом в DeepSeek Harness (DSH), а не в Claude Code.

## Что внутри

| Путь | Что это |
|---|---|
| `dsh/plugins/course-pipeline/` | плагин: пресет «Курс: пайплайн», навык `course-pipeline`, инструменты `course_cycle` и `course_checks` |
| `.dsh/skills/course-design/` | навык: дизайн образовательного продукта |
| `.dsh/skills/lecture-authoring/` | навык: стандарт лекций, семинаров и README занятий |
| `.dsh/skills/stats-review/` | навык: проверка статистической корректности |
| `.dsh/skills/visual-design/` | навык: визуальный язык фигур — архетипы, подписи, обе темы |

## Быстрый старт

1. Установить плагин:

```
plugin_manager install_bundle --target <абсолютный путь к dsh/plugins/course-pipeline>
```

2. Перезапустить приложение (ESM-кеш) или переустановить бандл после правки `cordis.patch.yml`.
3. Новый чат → пресет **«Курс: пайплайн»**.
4. Первое сообщение — номер задачи из `IMPROVEMENT-BACKLOG.md`, например «сделай B33».


## Модели: «умные» и «быстрые»

Провайдеры подключаются через `@deepseek-ai/dsh-llm-pi-ai` в профиле
(`%USERPROFILE%\.dsh\profiles\desktop\cordis.patch.yml`). Сторонний провайдер — это
`api: openai-completions`, `baseURL`, `apiKeyEnv` и список моделей.

| Роль | Провайдер | Модель | Почему |
|---|---|---|---|
| Архитектура, концепции, ревью | `glm` (Z.ai) | `glm-5.4` | флагман, сильнее в продумывании решений |
| Реализация по готовой спеке | `deepseek-account` | `deepseek-v4-pro` | дешёвый и быстрый на детерминированных задачах |
| Тесты, прогоны, рутина | `deepseek-account` | `deepseek-flash` | самая быстрая и дешёвая |
| Длинный контекст 1M, картинки | `qwen` (Alibaba) | `qwen3.5-plus` | запасной путь для больших материалов |

Доступные модели GLM (проверено запросом `GET https://api.z.ai/api/paas/v4/models`):
`glm-5.4`, `glm-5.3`, `glm-5.3-flash`, `glm-5.2`, `glm-5.1`, `glm-5`, `glm-5-turbo`,
`glm-4.7`, `glm-4.6`, `glm-4.5`, `glm-4.5-air`.

Ключ **не хранится в конфиге**: `apiKeyEnv` — это ссылка на хранилище секретов DSH.
Ключ можно положить двумя способами:

1. **Через интерфейс DSH** (Settings → Providers): запись `GLM_API_KEY` попадёт в
   `.dsh/.credentials.yaml` — этого достаточно, переменная окружения не нужна.
2. **Через переменную окружения** с тем же именем:

```powershell
setx GLM_API_KEY "<ключ Z.ai>"
```

После изменения конфига **перезапустите приложение** — маршруты провайдеров читаются при старте.
Проверка: `list_subagent_models` должен показать `glm — Z.ai GLM` и `qwen — Alibaba Qwen`,
а в композере появится выбор GLM-5.4 для основного агента.

### Как поменять привязку ролей

Одна запись в профильном патче, без правки кода:

```yaml
- id: course-pipeline
  name: "@local/course-pipeline"
  config:
    roles:
      architect: { provider: glm, model: glm-5.4 }
      reviewer:  { provider: glm, model: glm-5.4 }
      coder:     { provider: deepseek-account, model: deepseek-v4-pro }
      tester:    { provider: deepseek-account, model: deepseek-flash }
```

### Если id модели другой

Список моделей у провайдера может отличаться от нашего. `baseURL` умеет отдавать каталог
(`GET {baseURL}/models`) — при настройке через интерфейс DSH модели можно получить
из эндпоинта и поправить список в патче. Если запрос падает с `UNKNOWN_MODEL`, значит id
не совпал; с `MISSING_CREDENTIAL` — не задан ключ.

## Почему так

Claude Code — продукт Anthropic, а целевое состояние — не зависеть от него. Полезное из прежней
инфраструктуры перенесено без потерь:

- роли (архитектор, кодер, тестер, ревьюер) стали ассетами плагина и ролями `course_cycle`;
- навыки стали проектными навыками DSH;
- регламент из `CLAUDE.md` §5 и `docs/PIPELINE.md` стал навыком `course-pipeline`;
- `coder-deep` и `reviewer-deep` больше не нужны: сила роли задаётся моделью в конфиге.

Подробности и таблица соответствия — в `dsh/plugins/course-pipeline/README.md`.
