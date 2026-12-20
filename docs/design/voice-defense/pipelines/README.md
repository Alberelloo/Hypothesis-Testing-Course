# Пайплайны голосовой защиты

Здесь лежат человекочитаемые документы для пайплайнов Voice Defence. Один пайплайн — одна сдача. В каждой папке только Markdown-документы; JSON-конфиги и скрипты сюда не кладём.

## Папки

| Код | Практика | Папка |
|---|---|---|
| `voice-p1-cpt-delta` | П1 (18) — ЦПТ и дельта-метод | [`voice-p1-cpt-delta/`](voice-p1-cpt-delta/README.md) |
| `voice-p2-checkout-ztest` | П2 (19) — Чекаут и z-тест | [`voice-p2-checkout-ztest/`](voice-p2-checkout-ztest/README.md) |
| `voice-p3-offline` | П3 (20) — Оффлайн-тестирование | [`voice-p3-offline/`](voice-p3-offline/README.md) |
| `voice-p4-sequential` | П4 (21) — Последовательное тестирование | [`voice-p4-sequential/`](voice-p4-sequential/README.md) |
| `voice-p5-cluster` | П5 (22) — Кластерные A/B-тесты | [`voice-p5-cluster/`](voice-p5-cluster/README.md) |
| `voice-p6-bayes` | П6 (23) — Байесовские A/B-тесты | [`voice-p6-bayes/`](voice-p6-bayes/README.md) |
| `voice-final` | П7 (24) — Финальный кейс | [`voice-final/`](voice-final/README.md) |

## Состав каждой папки

- `README.md` — краткое описание пайплайна и файлов;
- `role-voice.md` — роль и план вопросов голосового экзаменатора;
- `role-verifier.md` — роль проверяющего LLM-агента;
- `criteria-voice.md` — что обязательно выяснить в голосовом диалоге;
- `criteria-verifier.md` — критерии и уровни оценки;
- `texts-consent.md` — текст согласия;
- `texts-processing.md` — тексты этапов страницы сдачи;
- `texts-assignment.md` — само задание и состав сдачи.

## Порядок работы

1. Обсудить одну практику и зафиксировать её пайплайн.
2. Перенести роли, критерии и тексты в админку Voice Defence.
3. Проверить на пилоте 3–5 студентов, скорректировать вопросы и рубрику.
4. После пилота перенести структуру на остальные практики и финальный кейс.

Общая карта сдач и открытые вопросы — в [`../course-integration.md`](../course-integration.md).
