# Дизайн AI-перестройки Курса I — указатель

> Ветка `feat/ai-redesign` (от `autonomous-merged` @ `d74dd70`, 2026-12-07) — **только документы**; материалы курса в
> этой ветке не меняются. Контент принят 2026-12-07 на `d74dd70` (Ф0 пройдена); решения заказчика 2026-12-08 —
> ADR 0033 ревизия 2. **Реализация — в ветке `feat/ai-impl` от `autonomous-merged`** (спеки, код, тесты задач AI-nn).
>
> **С 2026-12-25 действующее видение практики — [ADR 0050](../decisions/0050-practice-format.md) и
> [`product-architecture.md` §1A](product-architecture.md):** индивидуальный практикум с устным билетом,
> разбором предыдущего кейса по данным всех студентов, открытым окном сдачи 2,5–3,5 часа и личными
> результатом/логом/голосовой защитой. Всё, что в документах AI-трека ниже (cases, implementation, roadmap,
> backlog-ai, open-questions, pre-pilot-assumptions, stack, vkr-fit, REVIEW, external-references) описывает
> групповой P1, разминку 10–12 минут, три контрольные точки, self-фазу или групповую доску, — **исторический
> слой до 2026-12-25**, а не действующая концепция практики.

## Рабочие документы (актуальные)

| Документ | Что это | Статус |
|---|---|---|
| [`product-architecture.md`](product-architecture.md) | Архитектура продукта «курс + платформа»: слои, среда ведения занятий, сдача материалами и голосом, решения D-1…D-16 на утверждение; **§1A — действующее видение практики** | черновик; **ревизия 4 от 2026-12-25: действующее видение практики — [ADR 0050](../decisions/0050-practice-format.md)**; ревизия 3 от 2026-12-09: локальное ядро и офлайн, сдача без MR с логом и голосом (ADR 0034, 0035 — черновики) |
| [`../decisions/0050-practice-format.md`](../decisions/0050-practice-format.md) | **Решение о действующем формате практики:** индивидуальный практикум, устный билет, разбор предыдущего кейса, открытое окно сдачи, оценка | **принято заказчиком 2026-12-25**; действует с пилота; изменено ADR 0051–0052 |
| [`../decisions/0051-practice-stage0.md`](../decisions/0051-practice-stage0.md) | **Этап 0: опорные лекции и маршрут, оценивание, правила окна/пересдачи, банк и follow-up, ёмкость 70, самопилот, перенос показа в лекцию 01** | **принято заказчиком 2026-12-25** |
| [`../decisions/0052-course-instance-repositories.md`](../decisions/0052-course-instance-repositories.md) | **Границы репозиториев:** общий сборщик, приватный Design_and_Analysis_of_Experiments-AITH-2027 [Teacher version] (student + teacher), публичный AITH-2027 (только лекции и README) | **принято заказчиком 2026-12-25**; основной перенос выполнен 2026-12-26 |
| [`../decisions/0053-practice-grade-formula.md`](../decisions/0053-practice-grade-formula.md) | **Формула оценивания:** 10% устный билет / 45% кейс / 45% голосовая защита; 7 практик равного веса; итог 0–100; порог пока не вводится | **принято заказчиком 2026-12-26** |
| [`../decisions/0054-version-export-pipeline.md`](../decisions/0054-version-export-pipeline.md) | **Автосборка версий курса:** HTC — источник правды; Teacher-версия — только готовые материалы; публичный AITH — только лекции+README; сборка и публикация через GitHub Actions | **принято пользователем 2026-12-26** |
| [`practice-readiness-roadmap-2026-12-25.md`](practice-readiness-roadmap-2026-12-25.md) | **Аудит готовности к ADR 0050 и roadmap:** что уже есть, что работает, что противоречит, top-10 P0, этапы 0–3, чек-лист до пилота | рабочий план от 2026-12-25; не ADR; основан на двух поколениях проверок DeepSeek Flash + финальная сводка GLM-5.4; решения этапа 0 — ADR 0051–0052 |
| [`practice-stage0-status-2026-12-25.md`](practice-stage0-status-2026-12-25.md) | **Живой трекер этапа 0:** что уже решено (ADR 0051–0052), статус R0-01…R0-11 и гейты выхода | обновлено 2026-12-25; этап 0 не закрыт |
| [`lecture01-rework-2026-12-25.md`](lecture01-rework-2026-12-25.md) | **Проект переработки лекции 01:** убрать вводное повторение, оставить бутстрап, добавить демо-задание и показ потока/сдачи | проект; ноутбук не менялся, реализация — отдельная задача |
| [`../decisions/0033-ai-redesign.md`](../decisions/0033-ai-redesign.md) | ADR: решения по P1, P2, T1, T3, P4, отвергнутое, инварианты, приёмка, открытые вопросы | черновик на проверку заказчику |
| [`stack.md`](stack.md) | Варианты стека (≥ 3), ограничения, рекомендация | черновик на проверку заказчику |
| [`cases.md`](cases.md) | Сценарии: студент, преподаватель, CI/грейдер, сдача, разбор, спорная оценка | черновик на проверку заказчику |
| [`implementation.md`](implementation.md) | Архитектура, модули, интерфейсы, интеграция с репозиторием | черновик на проверку заказчику |
| [`roadmap.md`](roadmap.md) | Фазы, зависимости, оценки (пара = 1.5 ч) | черновик на проверку заказчику |
| [`backlog-ai.md`](backlog-ai.md) | Бэклог AI-трека (ссылка из `IMPROVEMENT-BACKLOG.md`) | черновик на проверку заказчику |
| [`open-questions.md`](open-questions.md) | Открытые вопросы OQ-1…OQ-12 (ADR 0033 §9): варианты, цена, рекомендация, ответы | закрыты 2026-12-08 (ADR 0033 ревизия 2) |
| [`decisions-log.md`](decisions-log.md) | Журнал решений голосованием трёх ролей (DL-n) при нехватке ответа заказчика | действует с 2026-12-08 |
| [`pre-pilot-assumptions.md`](pre-pilot-assumptions.md) | Реестр предпилотных допущений (PPA-n): параметры, которые проверит апробация, и ключи конфигурации | действует с 2026-12-08 |
| [`REVIEW.md`](REVIEW.md) | Чек-лист заказчику: проверка контента до реализации | черновик на проверку заказчику |
| [`vkr-fit.md`](vkr-fit.md) | Соответствие критериям ВКР (трек Education) | черновик на проверку заказчику |
| [`external-references.md`](external-references.md) | Разбор Designed to Scale и LearnHarness | черновик на проверку заказчику |
| [`voice-defense-service.md`](voice-defense-service.md) | Мини-сервис устной голосовой защиты: спека, дизайн, MVP-раскройка и интеграция в AITH-2027 | **внутреннее, не для студентов** (в читку/сайт не экспортируется; см. [`voice-defense/README.md`](voice-defense/README.md)); перенесено из ветки `voice-defense` (коммиты `0dc4058`, `95c5ded`); сервис реализован; карта сдач — [`voice-defense/course-integration.md`](voice-defense/course-integration.md) |

## Архив (перенесено из-вне git 2026-12-07, текст без правок)

| Документ | Дата | Статус |
|---|---|---|
| [`archive/ai-concept-final.md`](archive/ai-concept-final.md) | 2026-12-02 | итоговая согласованная концепция → ADR 0033 |
| [`archive/stack-decision.md`](archive/stack-decision.md) | 2026-12-01 | анализ стека → `stack.md` |
| [`archive/ai-concept.md`](archive/ai-concept.md) | 2026-12-01 | первый вариант, заменён финальным |
| [`archive/radical-ideas.md`](archive/radical-ideas.md) | 2026-12-01 | сырые идеи, не решения |
| [`archive/handoff-v1.md`](archive/handoff-v1.md) | 2026-12-01 | передача контекста (историческая) |
| [`archive/modernization.md`](archive/modernization.md) | 2026-11-26 | аудит модернизации (сводный) |
| [`archive/modernize-ai.md`](archive/modernize-ai.md) | 2026-11-26 | аудит: AI-компоненты |
| [`archive/modernize-pedagogy.md`](archive/modernize-pedagogy.md) | 2026-11-26 | аудит: педагогика |

Задания заказчика: [`mandates/MANDATE-AI.md`](mandates/MANDATE-AI.md), [`mandates/MANDATE-VKR.md`](mandates/MANDATE-VKR.md),
[`mandates/MANDATE-EXT.md`](mandates/MANDATE-EXT.md), критерии ВКР [`mandates/vkr-criteria.md`](mandates/vkr-criteria.md).

Аудит курса: [`../../reviews/course-1-audit/CONSOLIDATED.md`](../../reviews/course-1-audit/CONSOLIDATED.md).
Оригиналы вне репозитория (`/root/course-design/`, `/root/course-review/reports/`) не удалены.
