# P1-07-3 — отчёт кодера C (DeepSeek Flash): синхронизация после волн 0–2

Роль: кодер C. Задача — волна 3 `specs/P1-07.md` §7 по брифу `reports-local/p1-07-briefs.md`
(«Кодер C — P1-07-3»). Загружен скилл `lecture-authoring`. База: `fec09bb5` (main, волны 0–2
закоммичены), рабочая папка `.course-tools/work/p107/`. Коммит `P1-07-3`. Не push.

## 1. Baseline и запись ревью

- Каноническая сборка из HEAD: `python -X utf8 -m practice_kit build p1-clt-delta-ecom --out
  .course-tools/work/p107/w3-build --reviewer P1-07-3` → `OK … ячеек 69, чисел 90, сид 5101`;
  `manifest.checks` — 5/5 `ok`.
- `tests/p1_02_baseline.py`: `CANONICAL_TEACHER_NB_SHA256 = 031b42ef…b634b3`,
  `CANONICAL_STUDENT_NB_SHA256 = a8a39744…f2c667c`, `CANONICAL_NUMBERS_SHA256 = 5d4f4954…4d8c6`
  (сверены и с manifest, и с sha256 файлов сборки). `CANONICAL_START = 5100`,
  `CANONICAL_SEED = 5101`, `SEED_FREE_START = 5103` не менялись. Docstring обновлён.
- `practice-kit/reviews/p1-clt-delta-ecom@1.json`: `notebook_sha256` → `031b42ef…`, в `reviewer`
  дописано «P1-07: «аналитик в ноутбуке» — макет шага, открытая постановка, проверки на сборке,
  ссылки на разделы лекции 02 (спека specs/P1-07.md)».

## 2. Тесты под I-таблицу (что убрано/изменено)

- `tests/test_P1_05_case.py`: `NUMBERS_COUNT = 90`; в `params` добавлен `prepay_voluntary = 0.35`;
  в реестр-обязательные ключи добавлены `postpay_eligible_a/b`. Удалены перенесённые в
  `test_P1_07_*`: `test_brief_legend_and_no_hints`, `test_task_five_questions_and_crit_four_aspects`,
  `test_teacher_notebook_32_cells`, старая проверка 8-ячеечного student; `HINTS`/старые `LEGEND_*`
  удалены. Оставлена и обновлена проверка данных student = база (файлы + allowed∪ORG).
  `test_k3_note_has_five_sections_and_numbers` переписан под `display_data text/markdown`:
  разделы «Решение / Что это значит для бизнеса / Деньги / Риски и допущения / Следующий шаг»,
  «по первым заказам, повторные не включены», числа реестра своей сборки. В записи ревью
  дополнительно проверяется «P1-07» и «specs/P1-07.md» в `reviewer`.
- `tests/test_P1_05_teacher.py`: удалены старые `REF_RX`-проверки ссылок по id ячейки (их заменил
  I2 в `test_P1_07_teacher.py`); вместо карточки-навигатора — `test_m_delta_is_prose_with_section_links`
  (7 https-ссылок = `refs.toml`, нет таблицы ссылок, есть `X_i`/`Y_i`); рубрики — новое имя
  третьего аспекта «Объяснение и подача (артефакты: таблицы, график, записка)», шапка
  «Критерий | Что нужно было сделать | Что не нужно | Средне», 4 аспекта × 3 уровня, числа только
  `allowed_constants ∪ ORG`; маркеры теории в markdown и `templates.toml` — без пересказа.
- `tests/test_ENV34c_p1.py`: 90 чисел; вместо `len(cells) == 32` —
  `test_teacher_notebook_layout_v4` (4 открывателя, преамбула-tool, T-props/M-delta, шаги
  L1→A1→K1→K2→K3 блоками, нет kind=case, solution-ячейки с тегом); `removed` в `analyze_practice`
  теперь `range(4, len(cells))` (69 ячеек → 65 удаляемых).
- `tests/test_P1_02_kit_seed.py`: `len(numbers) == 90`; docstring — после P1-07-3.
- `tests/test_P1_05_kit.py` не менялся (2a уже обновил его под DGP; 21 passed в целевом прогоне).

## 3. Голос (`docs/design/voice-defense/pipelines/voice-p1-cpt-delta/`)

- `texts-assignment.md`: «Контекст» приведён к B4/B6 (дата словами, 14 дней, пороги, «при получении
  или заранее, по выбору покупателя»); блок `# Задание` — **TASK.md посимвольно** (целиком, вставлен
  без правок); добавлен раздел «Что оценивается» — CRIT.md посимвольно (базовое требование +
  4 критерия); «Что загрузить»/«Когда и как считается оценка» обновлены под открытое задание
  (без «пяти пунктов»); «Что будет на голосовой защите» — прежние темы + процесс.
- `criteria-verifier.md`: 4 критерия CRIT.md × 3 уровня (0/1/2) + базовое требование:
  `approach` «Подход выбран верно и обоснован», `decision` «Итоговое решение сходится с
  правильными ответами», `explanation` «Объяснение — деловое и понятное», `process`
  «Процесс (на устном разборе)». Прежние «Условия применимости»/«Артефакт» как отдельные
  критерии убраны (по B8/CRIT).
- `pipeline.json`: `case.verifier_model.criteria` — новые id/label/descriptions (id изменены:
  было `approach/conditions/artifact/decision`), `case.pipeline.assignment_text` — verbatim из
  `texts-assignment.md` (без завершающего `\n`). Остальное (ticket.*, consent/processing,
  role_prompt, allowed_file_types) не менялось.
- `README.md` пайплайна: описание CRIT-критериев, состава задания, `pipeline.json` как слепок md.
- Следствие смены id: `site/voice_pipelines.py::CASE_CRITERIA_IDS` → `("approach", "decision",
  "explanation", "process")`; обновлены литеральные ожидания в `tests/test_P1_02_contracts.py`,
  `tests/test_P1_02_voice.py` (список id + assessment-фикстуры), `tests/test_P1_02_publish.py`
  (assessment-фикстуры `test_tc5a_3…`; ожидаемые строки «2/1/2/0», «1/0/2/1» сохранены).
- `tests/test_P1_02_voice.py::_md_strip_document` приведён к семантике
  `voice_pipelines.strip_document_meta`: убирается только первый H1, поэтому вложенный
  `# Задание` из TASK.md остаётся в `intro_description` (иначе ожидание теста расходилось с
  продакшн-кодом).

## 4. `site/build_versions.py::_check_v4_practice`

- Учит макет «аналитик в ноутбуке»: при отсутствии `kind: case` шаги берутся из
  `metadata.practice.id` (discussion/solution), в каждом шаге есть discussion, части
  solution = `1..n`, `role: check` в teacher запрещён. Историческая ветка (есть case-открыватели)
  сохранена. Student-часть не менялась, кроме цифрового детектора: нумерация списка
  «1. … 4.» в новом CRIT (единственные цифры в student-md) не считается числом-утверждением.
- Локальная проверка на w3-build (скрипт `.course-tools/work/p107/w3_check_v4.py`): положительный
  прогон ОК; добавление role=check → `SystemExit` (отрицательный ОК).
- `site/variants.py` не менялся: в нём нет логики по числу ячеек/структуре П1.

## 5. Документы

- `docs/PROGRESS.md` — запись 2026-12-31 о P1-07 (волны 0–3, коммиты, hashes; что не сделано:
  публикация сайта и проверка якорей онлайн — шаг DoD lead; перевыдача «Тест Тест Тестович»
  по specs/P1-03.md §10.3).
- `IMPROVEMENT-BACKLOG.md` — раздел «Практика П1 „аналитик в ноутбуке“ (P1-07, 2026-12-31)»:
  статус, коммиты, DoD lead, ссылки на спеку/ADR 0062.
- `docs/HANDOFF.md` — две строки в таблицу граблей: (1) ссылки teacher на лекцию работают только
  после публикации сайта (`site/build_site.py` → `mkdocs build -f site_build/mkdocs.yml
  -d ../site_out` → gh-pages; после правки хука чистить `.cache/mkdocs-jupyter`); (2) проверки П1
  исполняются на сборке — `manifest.checks`, в тетради `role: check` нет; плюс запись P1-07 в
  конце файла с DoD lead.

## 6. Дополнительно (вне буквального списка брифа — иначе падали бы тесты P1-02)

- `tests/p1_02_fake_builder.py`: пересобран zlib+base64 канонический student-ноутбук
  (`_NB_B64`) под новый `CANONICAL_STUDENT_NB_SHA256`; без этого модуль падал на импорте и
  не собирались `test_P1_02_publish.py`/`test_P1_02_generate.py`.
- `tests/test_P1_02_generate.py` (slow): снят `len(cells) == 32` (заменено на «> 8 и есть
  solution-ячейка»).

## 7. Прогоны (`.venv-tests\Scripts\python.exe -X utf8 -m pytest -q`)

- Целевой набор тестера (11 файлов: `test_P1_07_lecture/kit/case/teacher`, `test_P1_05_case/teacher/kit`,
  `test_ENV34c_p1`, `test_P1_02_kit_seed`, `test_P1_02_voice`, `test_AI_core_untouched`):
  **113 passed, 1 skipped** in 276.47s (лог `.course-tools/work/p107/w3-pytest.log`).
- `test_P1_02_voice.py` + `test_P1_02_contracts.py`: **51 passed** (6.65s / 5.84s).
- `test_P1_02_contracts.py` + `test_P1_02_publish.py::test_tc5a_3_status_maps_sessions_and_is_idempotent`:
  **34 passed** in 43.31s.
- Ранее после правок: `test_P1_05_case`, `test_P1_05_teacher`, `test_ENV34c_p1`,
  `test_P1_02_kit_seed` — **26 passed** in 90.27s.
- `w3_check_v4.py` — OK (см. §4).
- Не запускались: полный набор (долгий), `test_P1_02_generate.py` (slow, реальные сборки),
  `test_P1_06.py` (исторический boundary-тест, см. отклонения), `site/build_site.py` /
  `mkdocs build` (сайт не менялся в этой волне, кроме `build_versions.py`/`voice_pipelines.py`).

## 8. Отклонения / что важно знать

1. **id критериев голоса изменены** (`conditions/artifact` → `decision/explanation/process` в новом
   порядке): CRIT.md (B8) переопределил четыре критерия, старые id/labels им больше не отвечали.
   Затронуты `pipeline.json`, `CASE_CRITERIA_IDS` и три теста P1-02 (contracts/voice/publish) —
   literal-ожидания и assessment-фикстуры. `consent_text`/`processing_text`/`ticket.*` не тронуты.
2. **`_md_strip_document` в тесте** теперь удаляет только первый H1 (как продовый
   `strip_document_meta`), иначе вложенный `# Задание` из TASK.md расходился с ожиданием.
3. **Цифровой детектор `_check_v4_practice`** игнорирует маркеры нумерованного списка (иначе новый
   CRIT с «1. … 4.» не проходил student-проверку экспорта); других цифр в student-md нет.
4. **`test_P1_06.py` не обновлялся**: это исторический boundary-тест P1-06 (сравнение с базой до
   P1-06 и проверка старых id ячеек лекции/текстов П1); после волн 0–2 он устарел. В брифе волны 3
   и в списке тестера его нет; мой запуск был остановлен после >20 мин (он пересобирает лекции),
   поэтому его текущий статус не фиксирую как результат. Рекомендация: отдельное решение
   lead/ревьюера о перебазировании или снятии boundary-теста P1-06.
5. Не сделано (DoD lead, после слияния): пересборка/публикация сайта и онлайн-проверка id из
   `refs.toml`; перевыдача «Тест Тест Тестович» по specs/P1-03.md §10.3.
6. `assessment.md`, `tickets.toml`, `specs/P1-07.md`, П2–П7 не менялись.

## 9. Файлы коммита P1-07-3

`tests/p1_02_baseline.py`, `tests/test_P1_05_case.py`, `tests/test_P1_05_teacher.py`,
`tests/test_ENV34c_p1.py`, `tests/test_P1_02_kit_seed.py`, `tests/test_P1_02_voice.py`,
`tests/test_P1_02_contracts.py`, `tests/test_P1_02_publish.py`, `tests/test_P1_02_generate.py`,
`tests/p1_02_fake_builder.py`,
`practice-kit/reviews/p1-clt-delta-ecom@1.json`,
`docs/design/voice-defense/pipelines/voice-p1-cpt-delta/{texts-assignment.md,criteria-verifier.md,README.md,pipeline.json}`,
`site/build_versions.py`, `site/voice_pipelines.py`,
`docs/PROGRESS.md`, `IMPROVEMENT-BACKLOG.md`, `docs/HANDOFF.md`, `reports/coder-P1-07-3.md`.
