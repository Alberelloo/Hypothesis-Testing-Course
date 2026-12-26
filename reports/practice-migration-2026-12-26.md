# P3 · Миграция AITH-2027: Teacher-репозиторий и очистка публичного AITH

**Дата:** 2026-12-26 · **Статус:** основной перенос выполнен; HTC ещё не стал generic-сборщиком.
**Переименование 2026-12-26:** репозиторий `Teacher-AITH-2027` переименован в
`Design_and_Analysis_of_Experiments-AITH-2027 [Teacher version]` (GitHub slug
`Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027-Teacher-version`); описание репозитория — точное
отображаемое имя. README Teacher переписан без процессных деталей; состояние миграции — `MIGRATION.md`.
**Основание:** [ADR 0052](../docs/decisions/0052-course-instance-repositories.md), решение пользователя от 2026-12-26.
**Ограничение:** seed не ротирован; публичный доступ к репозиториям остаётся открытым; history не переписывалась.

## 1. Design_and_Analysis_of_Experiments-AITH-2027 [Teacher version] (private)

Репозиторий: `https://github.com/Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027-Teacher-version` · `isPrivate=true`.

| Коммит | Что |
|---|---|
| `0c8a279` | начальная README-заготовка (2026-12-25) |
| `93aefa0` | полный рабочий снимок `Hypothesis-Testing-Course`: tracked-файлы на `main@794e073a` + 24 untracked-документа этапа 0; без `.github/`; README переписан под Teacher; добавлены `student/README.md`, `teacher/README.md`, `tickets/README.md`, `assessment/README.md`, `assessment/gradebook-template.csv` |
| `6e665b4` | force-add `practice-kit/out`: 7 канонических сборок (112 файлов), т.к. `out/` в `.gitignore` |
| `861da27` | README: зафиксирована очистка публичного AITH |
| `eeda0d9` | синхронизированы отчёт миграции и статус этапа 0 |
| `bf7310f` | README переписан как чистый справочник; статус/миграция вынесены в `MIGRATION.md`; актуальные документы |

Сборки: `p1-clt-delta-ecom@1`, `p2-checkout-ecom@1`, `p3-offline-ecom@1`, `p4-sequential-ecom@1`,
`p5-cluster-ecom@1`, `p6-bayes-ecom@1`, `p7-final-ecom@1` — в каждой `student/practice.ipynb` + `student/data/`
и teacher-версия `practice.ipynb` + `data/` с истиной, `numbers.*`, `rubrics.md`, `report.md`, `manifest.json`.
Всего в Teacher-репозитории ≈4407 файлов (по GitHub tree на `main`; счётчик растёт с коммитами документов).

Также перенесены: исходники `practice-kit` (skeletons/cases/domains/reviews), `1. Дизайн и анализ экспериментов/`
(80.5 МБ), `figures`, `docs/design/voice-defense` (роли/промпты), ADR/roadmap/отчёты, текущий `PLAN.md` и
`docs/PROGRESS.md`. Teacher README — чистый справочник по структуре и оцениванию; состояние миграции и
незавершённые задачи — `MIGRATION.md`.

## 2. Публичный Design_and_Analysis_of_Experiments-AITH-2027 (main)

- До: `deb9372` — `lectures/`, `practices/`, `bank/`, `export.json`, `README.md`.
- После: **`1f88cc4`** — только `lectures/` (1732 файла) и `README.md`; `practices/`, `bank/`, `export.json`
  удалены. Затем `f36d689` — README очищен от процессных деталей и ссылается на новое имя Teacher.
- В 4 лекциях (02–05) обновлены `lecture.ipynb` и `figures/manifest.json` — перенесены 22 маркера маршрута
  ADR 0051 и новые notebook_sha.
- Вверху README — что публично только лекции/README; маршрут; когда проходят практики; формат; срок сдачи;
  формула 10/45/45; куда пишется оценивание (закрытый Teacher/assessment), без ПДн.
- `lectures/README.md` переписан как карта лекций.
- Проверка ссылок: 17 в корневом README и 18 в `lectures/README` — все локальные цели существуют.

## 3. gh-pages и сайт

- До: `92be8fa` — 1920 файлов, 237.1 МБ; в `env/notebooks/p1…p7/practice.ipynb` найдены teacher-маркеры
  `solution` (4, 6, 13, 13, 6, 7, 6 ячеек); сайт был публично доступен.
- После: **`1949ca5`**, затем `8c62dba` — только `.nojekyll` и `index.html` (страница-указатель с новым именем
  Teacher). GitHub Pages: **built**; страница отвечает HTTP 200 (проверено `web_fetch`).
- Текущее дерево `gh-pages` не содержит teacher-версий. Старая сборка сайта сохранена локально в
  `site_out/aith-public-gh-pages` (не в git), при необходимости её можно пересобрать только из лекций.

## 4. Что проверено и что нет

**Проверено:**
- GitHub API: Teacher private; main public: top-level = `lectures`, `README.md`; `practices/`, `bank/`,
  `export.json` отсутствуют; `lectures` = 1732 файла.
- В публичном клоне: `solution`/`check` тегов в ноутбуках — 0; `truth` файлов — 0; каталогов practices/bank - нет.
- `gh-pages` дерево: 2 файла; Pages `status=built`; URL отдаёт новую страницу.
- Локальные ссылки новых README — 17 + 18, битых 0.

**Не проверено / осталось:**
- история `main` и `gh-pages` (старые коммиты) всё ещё содержит teacher-версии; history не переписывалась,
  seed не ротирован, доступ открыт — это осознанное ограничение по решению пользователя;
- `Hypothesis-Testing-Course` всё ещё содержит ecom-домен, роли/промпты и не является generic-сборщиком —
  следующий шаг; до него Teacher snapshot и HTC нужно синхронизировать вручную;
- публичный сайт теперь — страница-указатель, а не лекционный лендинг; пересборка лекционного сайта не делалась;
- перенос не проверялся прогоном всех тестов в Teacher-репозитории.

## 5. Ссылки

- [ADR 0052](../docs/decisions/0052-course-instance-repositories.md)
- [ADR 0053](../docs/decisions/0053-practice-grade-formula.md) — формула оценивания
- [Статус этапа 0](../docs/design/practice-stage0-status-2026-12-25.md)
