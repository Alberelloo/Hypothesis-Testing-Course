# Кодер P1-03 — отчёт

**Задачи:** `P1-03-1` — контракт `practice-skeleton/4` (волна 1) и `P1-03-2` — две фразы голосового задания (В-1).
**Вход:** HEAD `8188ac51`, main. **Спека:** `specs/P1-03.md`; бриф: `reports-local/p1-03-briefs-step1.md`.
**Коммиты:** `c04648bb` — `P1-03-1: контракт practice-skeleton/4 — минимальный студенческий ноутбук П1 (ADR 0058)`;
`P1-03-2: голосовые тексты задания под формат /4 (В-1)` (хэш — в ответе lead). Не push.

## Что сделано (P1-03-1)

- Кит: `schema.py` (`SCHEMA_V4`, `KINDS_V4`, `STUDENT_KINDS_V4`, `ROLES_V4`, `TOP_KEYS_V4`, `PHASE_KEYS_V4`,
  `SOLUTION_FIELD_TITLE`, `SOLUTION_FIELD_CELLS`, `PROCESS_MARKERS_V4`, `STEP_STRUCTURE_RX_V4`),
  `validate.py` (`v4`, `_phase`/`_phases_v4`, org-тексты `/4` с маркерами процесса и структуры шагов, сироты),
  `build.py` (`_assemble_v4`: 4 открывателя → преамбула → method/tool → case; «Рубрика модуля»; tickets/assessment для `/4`).
- `env/practice.py`: `KINDS_V4`, `STUDENT_KINDS_V4`, `_analyze_practice_v4`, ветка `/4` в `student_notebook`
  (8 ячеек: 0–3 открывателя + `# Решение` + 3 пустые code-ячейки с `practice.field = solution`), `_check_leaks_v3`
  переиспользован для `/4`. `/2` и `/3` не менялись.
- `site/build_versions.py`: dispatch по схеме, `_check_v4_practice`, копирование tickets в teacher для `/4`.
- П1-каркас: `schema = practice-skeleton/4`, блоки `I, DATA, TASK, CRIT, M-clt, M-delta, M-bootstrap, T-props,
  T-means, L1, A1, K1, K2, K3`; `text/I.md` переписан; добавлены `text/{DATA,TASK,CRIT}.md`; удалены
  `text/T.md`, `text/SUB.md`; в `assessment.md` — две фразы (пять пунктов задания, «в одном пункте»).
- Регенерации: `compose` (только хеши источников в `blocks.json`), `build`, запись ревью (`notebook_sha256`,
  reviewer), `tests/p1_02_baseline.py` (3 SHA), встроенный сжатый student-ноутбук в `tests/p1_02_fake_builder.py`.
- Документы: ADR 0058 (Контекст / Решение D1–D10 / Следствия / Триггер пересмотра), строка в ADR 0056,
  запись в `IMPROVEMENT-BACKLOG.md`, `specs/P1-01-format.md` (новая структура, без «заглуш»/«Ваш ответ»/«пять шагов»),
  фраза в `docs/design/product-architecture.md`, необязательное слово в `site/teacher_setup/student_README_template.md`
  («задание и критерии — одинаковые»).
- Тесты: `tests/test_ENV34c_p1.py` переписан под `/4` (I4/I5, N1–N3, N4–N8), `tests/test_ENV34a.py` — паритет `/4`
  и оргтексты, `tests/test_ENV08.py` — синтетические `/3` (жив) и `/4` (8 ячеек), `tests/test_P1_02_publish.py` —
  fixture `/4`, новые `tests/test_P1_03.py` и `tests/test_P1_03_docs.py`.

## Проверки

- `python -m practice_kit validate p1-clt-delta --strict` →
  `OK   practice-kit/skeletons/p1-clt-delta`; `итог: каркасов — 1, ошибок — 0, предупреждений — 0`.
- `python -m practice_kit compose p1-clt-delta-ecom` → `блоков 11, провайдер template`.
- `python -m practice_kit build p1-clt-delta-ecom --reviewer "P1-03: /4" --out practice-kit/out/p1-03-canonical` →
  teacher 35, student 8, чисел 85, сид 5100, время сборки ≈ 10,4 с (повторная каноническая сборка совпала).
- SHA канонической сборки:
  - teacher `practice.ipynb` — `4f823503ac5d072d1890e902976adf3747576b57300831959a5257e75c34a9fd`
    (= `notebook_sha256` в `practice-kit/reviews/p1-clt-delta-ecom@1.json`);
  - student `student/practice.ipynb` — `d2966d07e8430cbf437c53be19b75a8666f3f532e69e0c61ef348eaacdbe4c9f`;
  - `numbers.json` — `92ba0de90a8cd274062e5389d6a9e7f77380a870b8503fecbf999f347fd4605d`.
- `pytest tests/test_P1_03.py tests/test_P1_03_docs.py tests/test_ENV34c_p1.py -q` → 36 passed
  (`test_ENV34c_p1.py` — 29 passed, `test_P1_03.py` + `test_P1_03_docs.py` — 7 passed).
- Точечно `test_ENV34a.py::test_env127_schema_matches_env08`, `test_ENV34a.py::test_p1_01_v3_org_texts_numbers_only_closed_set`,
  `test_ENV08.py::test_P1_03_synthetic_v3_stays_alive`, `test_ENV08.py::test_P1_03_synthetic_v4_gives_eight_cells` → 4 passed.
- `pytest tests/test_P1_02_kit_seed.py tests/test_P1_02_contracts.py -q` → 37 passed; единственный сбой
  `test_seed_override_free_start_cli` был из-за ещё не закоммиченного `blocks.json` (грязное дерево); после коммита
  `pytest tests/test_P1_02_kit_seed.py -q` → 5 passed.
- `python site/build_site.py` → без ошибок; последние строки: `lessons: 24`, `playbook pages: 5`, `bank pages: 9`,
  `env: lessons 24, slides 503`.
- `pytest tests/test_P1_02_contracts.py -q` → зелёный (в том числе контракт `assignment_text == texts-assignment.md`).
  `tests/test_P1_02_voice.py` — 50 passed / 1 failed: `test_f5a_config_voice_section` ждёт `https://voice.example`,
  а в `site/teacher_setup/course_config.toml` на `8188ac51` стоит `http://hypothesis_testing_voice_defence`
  (пре-существующее расхождение, к P1-03 не относится; механика голоса не тронута). Полный прогон — у тестера.

## Расхождения со спекой / решения сверх буквы

1. **`removed` в `/4`.** Спека §5.4 говорит «`removed` = индексы всех остальных ячеек». Для `analyze_practice`
   студенческой версии (и чтобы P3-I6 C.2 — `z_test_props(` в code-ячейке студента — давал красный `check_student`)
   teacher-only определяются по роли/тегу/`kind=case`: удаляются `solution/check/discussion/method/tool` и `case`;
   поле решения (`field = solution`) и собственные code-ячейки студента остаются. На teacher-ноутбуке П1
   `removed == range(4, 35)` (31 ячейка), на student — `[]`, `check_student` зелёный на обоих.
2. **`validate p1-clt-delta` id-формой.** CLI валидатора принимал только путь; добавлено краткое разрешение id
   каркаса в `practice-kit/skeletons/<id>` — чтобы команда из брифа/спеки §5.7 (`validate p1-clt-delta --strict`)
   работала буквально. Явный путь работает как раньше.
3. **`site/build_versions.py`, строка ~153.** Ветка копирования `tickets.toml` в `teacher/tickets/<slug>.toml`
   расширена с `/3` на `/3` и `/4` — иначе экспорт `/4` терял бы банк билетов и не проходил `_check_v4_practice`.
4. **Файлы вне списка §5 брифа (необходимы для зелёных тестов):** `tests/p1_02_fake_builder.py` — перегенерирован
   встроенный сжатый канонический student-ноутбук (sha изменился); `tests/test_P1_02_generate.py` — ожидание
   teacher-ячеек 34 → 35; `site/teacher_setup/student_README_template.md` — необязательное слово «задание и критерии».
5. **`specs/P1-01-format.md`.** Кроме строк 9, 11, 37 поправлены связанные места (строки 17, 23–24, 38), чтобы
   не осталось «на каждом шаге», «34/24 ячейки», «в одном шаге»; тест P3-I12 (нет «заглуш»/«Ваш ответ»/«пять шагов»)
   зелёный.
6. **`assessment.md` и «не содержит «шаг»».** В блоке V неизменяемым критерием остаётся «решение и следующий шаг»
   (D10: таблицы C/V не трогать), поэтому тест проверяет отсутствие «шаг» в блоке C и отсутствие «пять шагов» /
   «в одном шаге» во всём файле; фраза «пять пунктов задания» есть.
7. **Старые тесты `/3` в `test_ENV34c_p1.py`.** `test_p1_v3_org_constants_and_numeric_org_texts` читал `T.md`/`SUB.md`
   (удалены) — список файлов заменён на `I, DATA, TASK, CRIT`; N5 переписан на `/4`-оргтексты; N1/N2 теперь
   проверяют `/4`-каркас с schema `/3` и `/2`; добавлен N2b (перестановка data/task, ticket-блок, `{{n.*}}` в TASK,
   маркер в CRIT, сирота). Тесты `/2`/`/3`-кода в env не менялись (синтетика `/3` добавлена в `test_ENV08.py`).
8. **`specs/P1-03.md`** остался неотслеживаемым (файл архитектора, в явный список коммита не входил) — не коммитил.

## P1-03-3 — `env/build.py`: `/4` без `stages` (регрессия repo-режима `build_site`)

`_build_lesson` (`env/build.py`) для `/4` больше не читает `practice_info['stages']`, `['total']` и
`['warmup_bank']`: у `/4` их нет (спека §5.4), в манифест пишутся `plan`, `student`, `handout`, `warmup_bank: None`.
Ветка `/2` (и `/3`) не менялась: там по-прежнему `stages`/`total`/`warmup_bank` и копирование банка разминки.
Коммит `P1-03-3: env/build.py — /4 без stages (repo-режим build_site)`.

Проверка repo-режима (копия `site/`+`env/`+`export.py`, `--source repo --reader` из экспорта ENV34e_b) → `rc 0`,
`verify: OK`, `lessons: 24`, `env: lessons 24, slides 500`; в `env/manifest.json` практика П1 имеет
`practice = {plan, student, handout, warmup_bank}` без `stages`/`total`, у П2–П7 набор прежний.
`pytest tests/test_ENV34e_b.py -m "not slow" -q` в этом окружении: `5 passed, 2 failed` (ошибки `KeyError: 'stages'`
ушли). Два оставшихся падения — окружение/ссылки, не `/4`: (а) `test_env163_repo_build_reads_only_reader` —
`tempfile.gettempdir()` в песочнице отдаёт корень репозитория, поэтому `tmp_path` pytest лежит внутри ROOT и
аудит видит копию кода под ROOT; (б) `test_env163_links_rewritten_to_stand_and_reader` — `source`-сборка
переписывает ссылки ADR в `bank/index.md` в GitHub-URL, `repo`-сборка оставляет относительные (расхождение
до P1-03, `env/build.py` в этот раз не при чём). Целевые тесты `/4` после правки: 36 passed
(`test_ENV34c_p1.py`, `test_P1_03.py`, `test_P1_03_docs.py`).

## P1-03-2 (В-1)

`docs/design/voice-defense/pipelines/voice-p1-cpt-delta/texts-assignment.md`: две фразы (стр. 4, 19, 27) под новый
формат; `pipeline.json.case.pipeline.assignment_text` синхронно равен md байт-в-байт. Механика голоса не менялась.
Коммит `P1-03-2` (в него же дописан итог этого отчёта).
