# PLAN-REG-3 — отчёт кодера C (DeepSeek Flash): docs волны 3 (ADR 0069, PROGRESS, HANDOFF, BACKLOG)

Роль: кодер C (docs). Задача — `specs/PLAN-REG.md` v1.1 §6, волна **REG-3**. Ветка **`PLAN-REG-3`**,
worktree `.course-tools/work/p111-reg3` от `main` **`a529c81e`** (merge `PLAN-REG-2`; REG-1 `a67de6f4`,
REG-2 `645b8822` + `90af3433`). Коммит `PLAN-REG-3: docs — ADR 0069, PROGRESS, HANDOFF, бэклог`. Не push.

## Что сделано

- **`docs/decisions/0069-learning-order-six-modules.md`** — новый ADR «Порядок прохождения: шесть модулей»:
  контекст (четвёртый запрос заказчика — перегруппировка), таблица 6 модулей с названиями дословно и
  короткими именами `MODULE_SHORT`, часы 6/4.5/10.5/6/12/7.5 и 24 занятия · 46.5 ч; M3 `05→03→06→07→П3`
  дословно (В-1); П5 = Байесовские (`p6-bayes`), П6 = Кластерные (`p5-cluster`) — папки/H1/migration
  переставлены, slugs не переименованы (до PF-5/PF-6), маппинг в NUMBERING/README, export.toml и
  schema_convert переставлены; канон PLAN.md и зеркала (README курса, NUMBERING, MODULE_SHORT, MAP_NOTE);
  правило «семинар после всех своих опор»; 13 ложных маркеров (а не 10) — 03/06/07/12 — и минимальные
  правки practice.ipynb; границы диффа; «почему так» и следствия, в т.ч. замечание о 6 парах 02 в
  KNOWN_FORWARD после L02-01.
- **`docs/decisions/0004-learning-order.md`** — в шапку добавлена одна строка «Пересмотрено ADR 0069
  (2027-01-02)…»; остальной текст исторический не менялся.
- **`docs/PROGRESS.md`** — запись P1-11 / PLAN-REG (REG-1, REG-2, docs; часы, названия, коммиты, CI
  53216062769 success, замечание про test_B03 после L02-01, REG-4 — далее).
- **`docs/HANDOFF.md`** — 3 строки граблей в таблицу (порядок/зеркала; П5↔П6 и slugs; правило семинаров
  и ссылки вперёд) + абзац P1-11 в конце.
- **`IMPROVEMENT-BACKLOG.md`** — раздел «П1-11 / PLAN-REG: перегруппировка занятий — шесть модулей,
  новый порядок, П5↔П6 (2027-01-02)» со статусом, фактами, долгом/замечанием и документами.
- **`reports/coder-PLAN-REG-3.md`** — этот отчёт.

## Проверки

- Только markdown-документы; код/тесты не менялись. `git status` чист после коммита; main не тронут.
- Факты сверены: `specs/PLAN-REG.md` v1.1 (§1–§6), `reports/coder-PLAN-REG-1.md`,
  `reports/coder-PLAN-REG-2.md`, `tests/test_B03.py` на `a529c81e` (6 кортежей, порог ≥25),
  `docs/NUMBERING.md`, `PLAN.md`, `env/build.py::MODULE_SHORT`.
- Локальный прогон `pytest tests/test_B03.py -q` на `a529c81e` (только чтение): **21 passed, 2 failed** —
  после слияния L02-01 (лекция 02 переписана) `forward_report()` даёт 32 ссылки вперёд, 0 failures, но
  `KNOWN_FORWARD` ещё содержит 6 пар лекции 02 (02→П1, 02→П2, 02→05, 02→09, 02→11, 02→12). Это стык
  L02-01 × PLAN-REG-2, не REG-3; зафиксировано в PROGRESS/HANDOFF/BACKLOG/ADR; нужна отдельная
  синхронизация `KNOWN_FORWARD` в REG-2 (порог ≥25 выполняется).
- Отклонения от буквы спеки (согласованы lead в REG-1): 13 маркеров вместо 10 (включая 12→15) и
  минимальные правки practice.ipynb. Остальные исторические тесты — по отчёту REG-2 (вне REG-3).

## Файлы коммита

`docs/decisions/0069-learning-order-six-modules.md`, `docs/decisions/0004-learning-order.md`,
`docs/PROGRESS.md`, `docs/HANDOFF.md`, `IMPROVEMENT-BACKLOG.md`, `reports/coder-PLAN-REG-3.md`.
