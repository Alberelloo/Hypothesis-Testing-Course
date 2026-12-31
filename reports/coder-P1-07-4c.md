# P1-07-4c — отчёт кодера C (DeepSeek Flash): страж ENV-55 разрешает графику /4 teacher

Роль: кодер C. Блокер I9 тестера: `site/build_versions.py` rc 1 — `practice_kit export` падал на
`_practice_media_guard` (ENV-55, ADR 0045) из-за PNG-фигур teacher-практики П1 (P1-07: `display_data
image/png` + `import matplotlib` в эталонах L1/K1/K2/K3). База — `97a9328a` (P1-07-4a). Коммит `P1-07-4c`,
не push.

## Решение

- `practice-kit/kit/export.py::_practice_media_guard(nb, where, allow_media=False)` — новый необязательный
  параметр: `allow_media=True` пропускает проверку графики; по умолчанию страж строгий (как раньше).
  Docstring: `/4` (P1-07, ADR 0062) — механизм фигур есть (`exec_cell` → `display_data image/png`, matplotlib
  Agg, экспорт кладёт teacher-ноутбук байт в байт), `/2,/3` — механизма нет (ENV-55, ADR 0045), страж прежний.
- В цикле экспорта (`practice-kit/kit/export.py`, вызов после `B.build`):
  `schema = manifest["skeleton"]["schema"]`; `_practice_media_guard(nb, where, allow_media=(schema ==
  "practice-skeleton/4"))`. PNG не вырезаются: экспорт пишет `nb_bytes` (teacher-ноутбук) без изменений.
- Тексты экспорта под новую политику: docstring модуля, комментарий к циклу, `_readme` (вместо «без фигур» —
  «таблицы и рисунки (если есть) в выводах ноутбука»), строка `ИНФО` — «/4 (П1) — PNG-рисунки в выводах
  ноутбука экспортируются как есть; /2,/3 — без фигур и под стражем (ENV-55, ADR 0045)».
- `tests/test_ENV55.py` (4 падения → зелёный): `exported` (rc 0); для П1 (`/4`) — `image/png` и импорт
  matplotlib в экспортированном ноутбуке есть, `_practice_media_guard(..., allow_media=True)` молчит, а
  дефолтный вызов по-прежнему строгий; для `/2,/3` — выводов `image/*` и импортов нет, страж молчит;
  отрицательный контроль (`test_env166_guard_stops_export`) переведён с П1 на П2 (`/2`): подсаженный
  `image/png`/`import matplotlib` → rc 1 с путём и ячейкой, читатель не записан; ожидания по README читки и
  `_readme` обновлены; в ENV-169 добавлена игла `P1-07-4c` (в ADR и README кита), старые иглы сохранены.
- `practice-kit/README.md`: раздел «Фигуры в экспорте» и состав практик — у `/4` PNG в выводах, у `/2,/3`
  без фигур; страж ENV-166 (`allow_media=False`), для `/4` — `allow_media=True`.
- `specs/ENV-55.md`: баннер-ревизия P1-07-4c + §7 «Ревизия P1-07-4c: графика /4 teacher разрешена» (причина,
  решение, инварианты).
- `docs/decisions/0045-practice-figures-in-export.md`: баннер-ревизия + раздел «Ревизия P1-07-4c (2026-12-31):
  графика /4 teacher разрешена» (исторический текст решения B сохранён).
- `docs/decisions/0062-analyst-teacher-notebook.md`: следствие об экспорте — страж ENV-55 разрешает графику
  `/4` teacher.
- `docs/PROGRESS.md`: запись P1-07-4c.

## Проверки

- До: `pytest tests/test_ENV55.py -q` → 4 failed, 9 passed (27.97s) — `test_env166_practice_export_has_no_figures_and_guard`,
  `test_env166_guard_stops_export[image_png_output]`, `test_env166_guard_stops_export[matplotlib_import]`,
  `test_env167_export_single_notice` (лог `.course-tools/work/p107/env55-before.log`).
- После: `pytest tests/test_ENV55.py -q` → **13 passed** in 195.03s (0:03:15); лог `.course-tools/work/p107/env55-after.log`.
- `site/build_versions.py --out .course-tools/work/p107/w4c-versions` → **rc 0** (`OK: student=… teacher=…`);
  в экспортированном teacher П1 `practices/…/teacher/practice.ipynb` — 6 выводов `display_data` с `image/png`;
  лог `.course-tools/work/p107/w4c-build-versions.log`.
- `pytest tests/test_P1_07_lecture.py tests/test_P1_07_kit.py tests/test_P1_07_case.py tests/test_P1_07_teacher.py -q`
  → **32 passed** in 46.11s; лог `.course-tools/work/p107/w4c-p107.log`.

## Файлы коммита P1-07-4c

`practice-kit/kit/export.py`, `practice-kit/README.md`, `tests/test_ENV55.py`, `specs/ENV-55.md`,
`docs/decisions/0045-practice-figures-in-export.md`, `docs/decisions/0062-analyst-teacher-notebook.md`,
`docs/PROGRESS.md`, `reports/coder-P1-07-4c.md`.
