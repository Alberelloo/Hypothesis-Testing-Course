# P1-02-4 — кодер C: волна 4 (M4-1 и фаза 4)

## M4-1 — `manifest.json` teacher-only вне `lectures/`

**Дата:** 2026-12-27. **База:** main `dd18ae26` (решения волны 4). **Коммит:** `P1-02-4a: M4-1 — manifest.json teacher-only вне lectures, оговорки в course_paths` (сообщение — по указанию lead; в брифе было `P1-02-4: M4-1 …`).
**Не push.**

### Что сделано

1. `site/course_paths.py::is_teacher_only_path`: правило `manifest.json` применяется только вне `lectures/`.
   В цикле по `low`: `if name == "manifest.json" and low[0] == "lectures": continue`.
   Узко: только `manifest.json`. `build-info.json`, `report.md`, каталоги `check`/`solution` и остальные
   запрещённые имена под `lectures/` остаются teacher-only (например, `lectures/x/truth.json` → `True`).
   Докстринг дополнен; регистр/разделитель путей — как раньше.
2. `site/build_versions.py::_check_personal` (проверка Student на teacher-only пути):
   удалены `t_lectures` и оговорка «путь под `lectures/`, существующий в Teacher, не утечка».
   Теперь просто `if course_paths.is_teacher_only_path(p): problem`.
3. `site/generate_and_publish.py::_verify_privacy` (ветка `privacy.teacher_only_leaks`):
   удалены `t_paths`/`t_lectures` и оговорка `lectures/**/figures/manifest.json`; остался
   общий `privacy.teacher_only_leaks(s_paths)` → problem. Другие места `_verify_privacy` не менялись.
4. `tests/test_P1_02_contracts.py::test_f1_i5_is_teacher_only_path` расширен:
   добавлены `solutions/p1-1/manifest.json`, `practices/p1/teacher/manifest.json`,
   `students/Иванов/data/manifest.json`, `lectures/x/truth.json` → `True`;
   `lectures/03. A-B/figures/manifest.json` → `False`. Остальные кейсы без изменений.
5. Тесты `test_P1_02_publish.py`/`test_P1_02_privacy.py` менять не понадобилось: ожиданий,
   утверждавших старую оговорку, в них не было; после изменения предиката они зелёные.

### Файлы M4-1

- `site/course_paths.py`
- `site/build_versions.py`
- `site/generate_and_publish.py`
- `tests/test_P1_02_contracts.py`
- `reports/coder-P1-02-4.md`

Запрещённые брифом файлы (`git_host.py`, `privacy.py`, `publish_versions.py`, `teacher_repo.py`,
`registry.py`, `course_config.py`, `students_list.py`, `site/version_export/**`, `practice-kit/**`,
`1. Дизайн и анализ экспериментов/**`, `.github/**`, `specs/**`, `docs/**`) не тронуты.
`tests/test_P1_02_publish.py`, `tests/test_P1_02_privacy.py` — тоже без правок (не потребовались).

### Проверки

- `.venv-tests\Scripts\python.exe -X utf8 -m pytest tests/test_P1_02_contracts.py -q` → **33 passed in 0.14s**.
- `.venv-tests\Scripts\python.exe -X utf8 -m pytest tests/test_P1_02_publish.py tests/test_P1_02_privacy.py -m "not slow" -q` → **118 passed in 163.13s**.
- `git grep -n -E "figures/manifest|lectures.*manifest" -- site tests`:
  - `site/` — пусто (оговорок нет; правило описано в докстринге `course_paths`);
  - остались два попадания: (а) новая проверка в `tests/test_P1_02_contracts.py:120` —
    намеренный литерал из брифа; (б) предсуществующий `tests/test_ENV34e_b.py:180` — это
    ожидание экспорта лекции в аудите ENV-163, не оговорка M4-1 и не в разрешённых к правке файлах.
- Проверка реального экспорта после M4-1 (мысленно/по коду): `lectures/**/figures/manifest.json`
  теперь `False` в самом `is_teacher_only_path`, поэтому `_check_personal`/`_verify_privacy`
  не считают их утечками без локальных исключений. Реальный `t3-export` не пересобирался.
- Известное ограничение: `is_teacher_only_path("lectures/x/truth.json")` → `True` (не ослаблено);
  пути с `manifest.json` вне lectures (в т.ч. `practices/p1/teacher/manifest.json`) → `True`.

### Отклонения / вопросы

- Сообщение коммита — `P1-02-4a: …` по указанию lead (в брифе §3 указан вариант `P1-02-4: …`).
- Пункт брифа «grep пусто (кроме докстринга)» буквально невыполним без правки
  `tests/test_ENV34e_b.py` (предсуществующее ожидание `figures/manifest.json` в аудите экспорта)
  и без литерала теста, который сам бриф требует добавить; оба не являются оговорками.
- Остальное — по фазу 4 будет дополнение этого отчёта.
