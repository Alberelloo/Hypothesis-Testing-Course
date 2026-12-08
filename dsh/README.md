# DSH для курса

Здесь лежит всё, что нужно, чтобы работать над курсом в DeepSeek Harness (DSH), а не в Claude Code.

## Что внутри

| Путь | Что это |
|---|---|
| `dsh/plugins/course-pipeline/` | плагин: пресет «Курс: пайплайн», навык `course-pipeline`, инструменты `course_cycle` и `course_checks` |
| `.dsh/skills/course-design/` | навык: дизайн образовательного продукта |
| `.dsh/skills/lecture-authoring/` | навык: стандарт лекций, семинаров и README занятий |
| `.dsh/skills/stats-review/` | навык: проверка статистической корректности |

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
| Архитектура, концепции, ревью | `glm` (Z.ai) | `glm-5` | сильнее в продумывании решений |
| Реализация по готовой спеке | `deepseek-account` | `deepseek-v4-pro` | дешёвый и быстрый на детерминированных задачах |
| Тесты, прогоны, рутина | `deepseek-account` | `deepseek-flash` | самая быстрая и дешёвая |
| Длинный контекст 1M, картинки | `qwen` (Alibaba) | `qwen3.5-plus` | запасной путь для больших материалов |

Ключи **не хранятся в конфиге**: `apiKeyEnv` читает переменные окружения.
Задайте их один раз (Windows, PowerShell):

```powershell
setx GLM_API_KEY "<ключ Z.ai>"
setx DASHSCOPE_API_KEY "<ключ Alibaba DashScope>"
```

После этого **перезапустите приложение** — конфиг читается при старте. Проверка:
инструмент `list_subagent_models` должен показать провайдеры `glm` и `qwen`,
а в композере появится выбор GLM-5 для основного агента.

### Как поменять привязку ролей

Одна запись в профильном патче, без правки кода:

```yaml
- id: course-pipeline
  name: "@local/course-pipeline"
  config:
    roles:
      architect: { provider: glm, model: glm-5 }
      reviewer:  { provider: glm, model: glm-5 }
      coder:     { provider: deepseek-account, model: deepseek-v4-pro }
      tester:    { provider: deepseek-account, model: deepseek-flash }
```

### Если id модели другой

Список моделей у провайдера может отличаться от нашего. `baseURL` умеет отдавать каталог
(`GET {baseURL}/models`) — при настройке через интерфейс DSH модели можно получить
из эндпоинта и поправить список в патче. Если запрос падает с `UNKNOWN_MODEL`, значит id
не совпал; с `MISSING_CREDENTIAL` — не задана переменная окружения.

## Почему так

Claude Code — продукт Anthropic, а целевое состояние — не зависеть от него. Полезное из прежней
инфраструктуры перенесено без потерь:

- роли (архитектор, кодер, тестер, ревьюер) стали ассетами плагина и ролями `course_cycle`;
- навыки стали проектными навыками DSH;
- регламент из `CLAUDE.md` §5 и `docs/PIPELINE.md` стал навыком `course-pipeline`;
- `coder-deep` и `reviewer-deep` больше не нужны: сила роли задаётся моделью в конфиге.

Подробности и таблица соответствия — в `dsh/plugins/course-pipeline/README.md`.
