# ADR 0054 · Автосборка student- и teacher-версий из исходного репозитория

**Дата:** 2026-12-26 · **Статус:** принято пользователем 2026-12-26.

## Решение

`Alberelloo/Hypothesis-Testing-Course` — единственный источник правды и место для всей разработки:
лекций, практик, тестов, ADR, отчётов, скиллов, бэклога, миграционных заметок и кода сборки.

Два публикуемых репозитория — **производные, только для использования**:

1. **Teacher-версия** — `Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027-Teacher-version` (private):
   только готовые материалы для преподавателя:
   - `README.md`, `lectures/` (17 лекций);
   - `practices/p1…p7/{student,teacher}/` — обе версии практик;
   - `tickets/`, `voice/` (роли/критерии/тексты voice-defence), `assessment/`.
2. **Student-версия** — `Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027` (public): только
   `README.md` и `lectures/`. Student-версии практик лежат в Teacher-версии.

В производные репозитории не попадают `docs/`, `specs/`, `reports/`, `tests/`, `.dsh/`, `dsh/`, скиллы,
`IMPROVEMENT-BACKLOG.md`, `MIGRATION.md`, исходники `practice-kit/`, `env/`, `site/` и прочие
разработческие материалы. Их правки не требуется вносить в производные репозитории.

## Сборка

- Скрипт: `site/build_versions.py --out site_out/build-versions`.
  1. `python -m practice_kit export --out …` — очищенные лекции и README курса.
  2. `python -m practice_kit build <case> --out … --reviewer <из reviews/*.json>` — свежая сборка каждой
     из 7 практик: student-версия (`student/`) и teacher-версия (результат сборки без `student/`).
  3. Сборка раскладывает `student/` и `teacher/` из шаблонов `site/version_export/`.
  4. Встроенная проверка: допустимые верхние пути, 7 практик с обеими версиями, отсутствие `truth` в
     student-частях, отсутствие технических каталогов.
- Шаблоны готовых README/инструкций для Teacher и Student: `site/version_export/`.
- Публикация: `site/publish_versions.py --build …` (GitHub Actions получает секрет
  `VERSIONS_TOKEN`). Скрипт клонирует target main, заменяет всё дерево на экспорт и делает обычный
  commit + push поверх текущей истории (без force-push).
- Workflow: `.github/workflows/publish_versions.yml` на `push` в `main` (фильтр путей: материалы курса,
  practice-kit, figures, voice-пайплайны, шаблоны и код сборки, PLAN.md) и `workflow_dispatch`.
  Зависимости раннера: Python 3.12, numpy 2.5.5, pandas 3.1.1, scipy 1.18.1, matplotlib 3.10.9
  (как в тестовом окружении).
- Старый `.github/workflows/pages.yml` удалён: публичный reader больше не содержит `export.json`,
  на который он опирался, а сайт сейчас — статическая страница-указатель на `gh-pages`. Код `site/`
  остаётся в исходнике; лекционный лендинг при необходимости собирается заново отдельной задачей.

## Следствия

- Сегодня чтобы что-то поменять в лекции, практике или Teacher-README: править исходник (или
  `site/version_export/`), коммитить в `main`; workflow пересоберёт и опубликует оба репозитория.
- Ручные правки в Teacher-версии или в публичном AITH будут перезаписаны следующей сборкой.
- В рабочем дереве исходника `practice-kit/out` остаётся игнорируемым; источник практик — `practice-kit/`.
- Статус и незавершённые задачи: `docs/design/practice-stage0-status-2026-12-25.md`,
  `reports/practice-migration-2026-12-26.md`, `docs/PROGRESS.md`.
