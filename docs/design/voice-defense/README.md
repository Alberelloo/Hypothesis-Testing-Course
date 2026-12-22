# Voice Defense — внутренние материалы (НЕ для студентов)

Этот каталог — **служебная документация команды курса** (спеки, дизайн, MVP-раскройка, пайплайны и критерии устной голосовой защиты).
Он **не публикуется** в «Лектории»/сайте курса и **не входит** в публичную читку (AITH-2027): сборка сайта берёт только `README.md`, `lectures/`, `practices/`, `bank/`
из экспорта; `docs/design/**` и `research/**` в экспорт и в `site_build/docs` не попадают (проверено сборкой: в `site_build/docs` только `course-1/`, `index.md`, `extra.css`).

Студенты видят только сам сервис голосовой сдачи: персональную ссылку, выданную админкой Voice Defence, страницу согласия, диалог с голосовым экзаменатором и результат.
Роли/критерии/пайплайны ниже — для команды (настройка админки, проверка критериев, развитие сервиса), не для обучающихся.

## Что здесь

| Файл/каталог | Что это |
|---|---|
| [`../voice-defense-service.md`](../voice-defense-service.md) | Спека сервиса: продукт, роли, критерии, MVP |
| [`system-design.md`](system-design.md) | Системный дизайн сервиса |
| [`adr.md`](adr.md) | Принятые решения (ADR) по сервису |
| [`course-integration.md`](course-integration.md) | Карта сдач: как голосовая защита встроена в практики П1–П6 и финальный кейс |
| [`mvp/`](mvp/) | Раскройка MVP по задачам (admin, student, voice, verifier, observability, ui) |
| [`pipelines/`](pipelines/) | Пайплайны голосовой защиты: `voice-p1-cpt-delta`, `voice-p2-checkout-ztest`, `voice-p3-offline`, `voice-p4-sequential`, `voice-p5-cluster`, `voice-p6-bayes`, `voice-final` — у каждого свои `role-voice.md`, `criteria-voice.md`, `role-verifier.md`, `criteria-verifier.md`, тексты (`texts-*.md`) и README |

Исследование по голосовым агентам — `research/voice-agent/` (тоже внутреннее, не экспортируется).

_Материалы перенесены cherry-pick'ом из ветки `voice-defense` (коммиты `0dc4058`, `95c5ded`) в `autonomous-merged` 2026-12-22, чтобы сохранить сервис в основном проекте; видимость для студентов — как описано выше._
