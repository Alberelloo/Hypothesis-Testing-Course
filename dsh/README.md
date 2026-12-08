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

## Почему так

Claude Code — продукт Anthropic, а целевое состояние — не зависеть от него. Полезное из прежней
инфраструктуры перенесено без потерь:

- роли (архитектор, кодер, тестер, ревьюер) стали ассетами плагина и ролями `course_cycle`;
- навыки стали проектными навыками DSH;
- регламент из `CLAUDE.md` §5 и `docs/PIPELINE.md` стал навыком `course-pipeline`;
- `coder-deep` и `reviewer-deep` больше не нужны: сила роли задаётся моделью в конфиге.

Подробности и таблица соответствия — в `dsh/plugins/course-pipeline/README.md`.
