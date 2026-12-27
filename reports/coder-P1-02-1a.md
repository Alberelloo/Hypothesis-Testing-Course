# P1-02, фаза 1A — отчёт кодера A

**Роль:** кодер A (DeepSeek Flash). **Дата:** 2026-12-27. **Ветка:** `main` (не push).
**База:** `b3e363d4` (уточнённая спека P1-02; baseline T0 снят на `be864556`).
**Коммит:** `P1-02-1a: кит --seed, билеты practice-tickets/2 (шкала 0–10, hints), тексты П1` — один коммит фазы 1A.

## Что сделано

### A1. Кит: `--seed`

- `practice-kit/kit/build.py`: сигнатура `build(case_ref, out=None, reviewer="", seed=None)`. При `seed is not None`
  `case["seed"]` заменяется **в памяти** до `DGP.search_seed` (файлы `case.toml`/`blocks.json` не меняются);
  в манифест добавлено поле `seed_override: int | null` (сразу после `seed`); `seed_search.from` = старт поиска.
  CLI: `python -m practice_kit build … --seed <int>`.
- Без `--seed` поведение то же; добавилось только поле `seed_override = null` (это зафиксировано в F1-I1).
- `render_tickets_md` переведён на `/2`: таблица «| Балл | Критерий |» (0/5/10), раздел «Подсказки экзаменатору»,
  вместо строки Follow-up — список `hints`.

### A2. Билеты `practice-tickets/2`

- `practice-kit/kit/schema.py`: `TICKETS_SCHEMA = "practice-tickets/2"`, `TICKET_ANCHORS = (0, 5, 10)`.
- `practice-kit/kit/validate.py`: валидатор `/2` — 30 записей, id ровно `p1-01…p1-30` без дублей; `topic` из тем
  `text/T.md` (нумерованный список «**Темы», 8 тем, каждая ≥ 3 билетов); непустые `question`, все `hints`
  (список ≥ 1) и три `text`; `criteria` — массив из трёх якорей `level ∈ {0,5,10}` без повторов; наличие ключа
  `followup` — отдельная ошибка; закрытые множества полей; `|`/переводы строк и числа — как раньше
  (`ORG_CONSTANTS` не расширялся).
- `practice-kit/skeletons/p1-clt-delta/tickets.toml` сконвертирован механически из `/1`
  (`reports-local/p1-02-baseline/tickets-v1.toml`): `id`/`topic`/`question` — как есть; критерии
  0 ← `not_reached`, 5 ← `partial`, 10 ← `reached` дословно; `hints = ["Если ответ неполный, выясните: " + followup]`;
  `followup` как поле удалён; `topics`, `lecture`, `practice` сохранены. Одноразовый скрипт —
  `reports-local/p1-02-convert-tickets.py` (не закоммичен).

### A3. Тексты П1 — шкала билета 0–10

- `practice-kit/skeletons/p1-clt-delta/text/{T,I,SUB}.md`: фразы о шкале билета «не достигнут / частично / достигнут»
  заменены на «от нуля до десяти» / «шкала билета — от нуля до десяти; … якоря …»; шкалы кейса и голоса не тронуты.
  Слова, а не цифры, — по решению архитектора: `build.check_markdown` (ENV-135) не знает `ORG_CONSTANTS` и
  отвергает цифровой токен `10`; `check_markdown` и `ORG_CONSTANTS` не менялись.
- `practice-kit/skeletons/p1-clt-delta/assessment.md`: тема T дополнена «Шкала билета — 0–10 (от нуля до десяти):
  якоря критериев 0 / 5 / 10»; добавлена строка-примечание «Билет: сырой балл 0–10 хранится в реестре; переход к
  `T ∈ {0,1,2}` для формулы — отдельная задача (до её решения `T` автоматически не вычисляется)». Формула
  `S = 5·T + 22.5·C + 22.5·V` не менялась.
- `site/version_export/teacher/tickets/README.md`: описание карточки `/2` (вопрос / hints / якоря 0-5-10, follow-up
  формулирует LLM) + та же строка-примечание.
- `site/version_export/teacher/assessment/README.md`: шкала билета 0–10 (от нуля до десяти), описание карточки `/2`
  + та же строка-примечание.
- `docs/design/product-architecture.md` §1A.2: шкала билета — **0–10** (от нуля до десяти; ссылка на
  `specs/P1-02.md` §2.6), якоря 0/5/10, сырой балл в реестре, переход к `T ∈ {0,1,2}` — отдельная задача. Соседний
  пункт §1A.5 («Устный билет — отдельный короткий контур, 0–2») приведён в соответствие одной фразой.
- `practice-kit/reviews/p1-clt-delta-ecom@1.json`: `notebook_sha256` = новый teacher-хеш
  `ec31a257…3945`; `reviewer` — честная подпись «P1-02-1a: ожидает R1 …; ранее: <прежняя строка целиком>»
  (по решению архитектора и прецеденту P1-01; иначе `export`/`test_ENV34e` красные). После R1 ревьюер отдельным
  коммитом поставит PASS.

### A4. Тесты

- Новый `tests/test_P1_02_kit_seed.py` (5 тестов): канонические SHA из `tests/p1_02_baseline.py`; изоляция
  `--seed 5100` (все файлы равны сборке без `--seed`, манифест отличается только `seed_override`); F1-I2 старый
  free-start через CLI; F1-I9 — при `--seed 5103` отличаются numbers/truth/3 CSV, `plan.json` равен каноническому.
- Новый `tests/test_P1_02_tickets_v2.py` (6 тестов): F1-I3 (схема `/2`, 30 карточек, hints, якоря 0/5/10, нет
  `followup`; все 30 `question` и три `text` дословно = `/1`; `hints[0]` = префикс + бывший followup);
  рендер tickets.md (`| 10 |` × 30, «Подсказки экзаменатору» × 30); F1-I4 — пять негативных контролей валидатора
  (29 карточек, `followup`, `level = 1`, пустой `hints`, дубль id), каждый с путём `tickets.toml` и причиной;
  два теста A3: шкала билета словами в T/I/SUB и отсутствие «0/1/2»/«0–2»/«0-2»; примечание, шаблоны Teacher,
  §1A.2 и неизменность формулы.
- Новый `tests/p1_02_baseline.py` (только константы): `CANONICAL_TEACHER_NB_SHA256`, `CANONICAL_STUDENT_NB_SHA256`,
  `CANONICAL_NUMBERS_SHA256`, `CANONICAL_SEED = 5100`, `SEED_FREE_START = 5103` (5103 собирается — подбирать не пришлось).
- Новый `tests/p1_02_build_compare.py` — модуль-помощник (не pytest) для тестера T1: сравнение с baseline T0 по
  ключам манифеста, побайтно файлов и поячеечно ноутбуков (правила F1-I1; ключевые слова — без учёта регистра).
  Регрессия против T0 в pytest не зашита.
- Новый `tests/fixtures/p1-clt-delta-ecom-tickets-v1.toml` — `/1`-фикстура (sha256 `4cbbd13c…286f`, равна blob
  из `git show 14bf7585:practice-kit/skeletons/p1-clt-delta/tickets.toml`).
- `tests/test_P1_01_tickets.py` обновлён под `/2` без ослабления: три образцовые карточки — `question` и три
  дескриптора дословно (плюс `hints[0]` = префикс + прежний followup), рендер — таблица «Балл | Критерий» 0/5/10.
- `tests/test_ENV34c_p1.py`: константа схемы → `/2`, добавлен `TICKET_ANCHORS == (0, 5, 10)`, фейковый банк в
  `_fake_versions_tree` → `/2`.
- `tests/test_ENV34a.py`: ожидание `(TICKETS_SCHEMA, TICKET_COUNT, TICKET_ANCHORS) == ("practice-tickets/2", 30, (0,5,10))`
  (F1-I8: `test_ENV34a -m "not slow"` зелёный).

## Изменённые файлы (коммит 1a)

Изменены (15): `practice-kit/kit/build.py`, `practice-kit/kit/schema.py`, `practice-kit/kit/validate.py`,
`practice-kit/reviews/p1-clt-delta-ecom@1.json`, `practice-kit/skeletons/p1-clt-delta/tickets.toml`,
`practice-kit/skeletons/p1-clt-delta/text/{T,I,SUB}.md`, `practice-kit/skeletons/p1-clt-delta/assessment.md`,
`site/version_export/teacher/tickets/README.md`, `site/version_export/teacher/assessment/README.md`,
`docs/design/product-architecture.md`, `tests/test_ENV34a.py`, `tests/test_ENV34c_p1.py`, `tests/test_P1_01_tickets.py`.

Новые (6): `tests/test_P1_02_kit_seed.py`, `tests/test_P1_02_tickets_v2.py`, `tests/p1_02_baseline.py`,
`tests/p1_02_build_compare.py`, `tests/fixtures/p1-clt-delta-ecom-tickets-v1.toml`, `reports/coder-P1-02-1a.md`.

Не трогал: П2–П7, `practice-kit/kit/{compose,enrich,dgp,export}.py`, `env/js`, `site/*.py`, workflow, формулу,
`gradebook-template.csv`, `ORG_CONSTANTS`, `check_markdown`. Зависимостей не добавлял. Не push.

## Команды и результат

Все команды — из корня репозитория, окружение `.venv-tests\Scripts\python.exe`.

### Проверка перед коммитом (бриф A)

| Команда | Результат |
|---|---|
| `python -X utf8 -m practice_kit validate --all --strict` | rc 0: 7/7 `OK`, «ошибок — 0, предупреждений — 0; --strict: предупреждения считаются ошибками» |
| `python -X utf8 site/build_site.py` | rc 0; хвост: `lessons: 24`, `playbook pages: 5`, `bank pages: 9`, `env: lessons 24, slides 503` |
| `pytest tests/test_ENV34c_p1.py tests/test_P1_01_tickets.py tests/test_P1_02_kit_seed.py tests/test_P1_02_tickets_v2.py -q` | **47 passed in 56.78s** (28 + 8 + 5 + 6); время с параллельным прогоном соседнего кодера |
| `pytest -m "not slow"` | см. раздел «Полный быстрый прогон» ниже |
| `tickets.md` сборки (`practice-kit/out/p1-02-v2-canonical-a/tickets.md`) | «| 10 |» — **30**, «Подсказки экзаменатору» — **30**, «| Балл | Критерий |» — **30**, «| 0 |» — 30, «| 5 |» — 30 |
| `pytest tests/test_ENV34a.py -q -m "not slow"` | **91 passed, 1 deselected** in 32.30s |

### Сборки и baseline v2

| Команда | Результат |
|---|---|
| `python -X utf8 -m practice_kit build p1-clt-delta-ecom --reviewer "P1-02-1a canonical" --out practice-kit/out/p1-02-v2-canonical-a` | rc 0: `OK … — ячеек 34, чисел 85, сид 5100` |
| `python -X utf8 -m practice_kit build p1-clt-delta-ecom --seed 5103 --reviewer "P1-02-1a seed-free" --out practice-kit/out/p1-02-v2-seed5103` | rc 0: `OK … — ячеек 34, чисел 85, сид 5103` |
| `python -X utf8 -m practice_kit build p1-clt-delta-ecom --seed 5100 --reviewer "P1-02-1a canonical" --out practice-kit/out/p1-02-v2-seed5100` | rc 0: `OK … — ячеек 34, чисел 85, сид 5100` |
| `python -X utf8 tests/p1_02_build_compare.py practice-kit/out/p1-02-baseline practice-kit/out/p1-02-v2-canonical-a` | `OK: каноническая сборка … согласуется с T0 … по F1-I1` |

Канонические SHA v2 (`tests/p1_02_baseline.py`):

| Артефакт | SHA-256 |
|---|---|
| teacher `practice.ipynb` | `ec31a257d3ea3de425b182d5423f29b361006b99d0aa75f0c43afd779d193945` |
| student `student/practice.ipynb` | `52ab51943a7ba2a111045e162874193ee0edbe3308b8153452da51e3c1c3a01f` |
| `numbers.json` | `d0e08dc4f0e6f13d9cbe003a578776b2473e4e955f73dfbda5a2fea026108dfb` (= T0) |

Сравнение T0 → канон v2 (через `tests/p1_02_build_compare.py`): `numbers.json`, `data/truth.json`,
`data/assignments.csv`, `data/sessions.csv`, `data/orders.csv`, `data/plan.json` и `student/data/*` побайтно равны T0;
`manifest`: `seed = 5100`, `seed_search`, `seed_stability`, `tables`, `truth_sha256`, `numbers_sha256`, `scenario`,
`plausibility`, `text`, `llm`, `env` равны T0; добавлено `seed_override = null`; `sources`: изменились хеши ровно
5 файлов A2/A3 (`text/T.md`, `text/I.md`, `text/SUB.md`, `assessment.md`, `tickets.toml`), остальные равны T0;
ноутбуки: teacher 34 ячейки, student 24; все code-ячейки побайтно равны T0; изменены только markdown-ячейки —
teacher: `cell-000`, `cell-001`, `cell-033`; student: `cell-000`, `cell-001`, `cell-023`; каждая изменённая строка
unified diff содержит «билет»/«0–10»/«0-10»/«десяти»/«критери» (без учёта регистра).
Законно отличаются: `manifest.source.commit/dirty` (другой коммит/дерево), `review.reviewer`, `notebook_sha256`,
`student_sha256`, хеши `sources` пяти файлов A2/A3.

Изоляция override (`--seed 5100` против сборки без `--seed`, один коммит/ревьюер): наборы файлов равны, байты
всех файлов равны, кроме `manifest.json`; в манифестах единственное различие — `seed_override`: `null` vs `5100`.

Free-start `--seed 5103`: `manifest.seed_search.from = 5103`, `manifest.seed_override = 5103`,
`manifest.seed = 5103` (∈ [5103, 5123)), `seed_search.tries[0].seed = 5103`; `data/truth.json:seed = 5103`;
`student/practice.ipynb` sha = `52ab5194…a01f` (канон); `case.toml:seed` на диске остался `5100`;
`git status --porcelain -- practice-kit/cases` пуст.
F1-I9: при 5103 `numbers.json` → `577e1fb9…6024`, `truth.json` → `a264ab27…9643`,
`assignments.csv` → `12bf10df…0ef0`, `sessions.csv` → `5dae9ece…c6d0`, `orders.csv` → `b147edec…bc18` (все ≠ канона);
`data/plan.json` → `69a34acb…6762` = каноническому (от seed не зависит).

## Соответствие инвариантам

| Инвариант | Как проверен |
|---|---|
| **F1-I1** (регрессия против T0) | `tests/p1_02_build_compare.py` на `practice-kit/out/p1-02-baseline` → канон v2: `OK` (см. выше). В pytest — `test_canonical_matches_phase_1a_baseline` (сверка с константами baseline v2), `test_seed_5100_override_is_byte_identical_to_canonical`, `test_seed_5100_override_keeps_data` |
| **F1-I2** | `test_seed_override_free_start_cli`: CLI `--seed 5103` rc 0, from/override/seed, truth.seed, student sha, `git status practice-kit/cases/` пуст, `case.toml:seed == 5100` |
| **F1-I9** | `test_seed_override_really_changes_data` (numbers/truth/3 CSV ≠ канона; plan.json == канону) и `test_seed_5100_override_keeps_data` (5100 → всё равно канонике) |
| **F1-I3** | `test_P1_02_tickets_v2.py`: `test_f1_i3_tickets_schema_and_header`, `test_f1_i3_all_30_cards_are_verbatim_v1_with_hints`, `test_f1_i3_tickets_md_has_anchor_table_and_examiner_hints` |
| **F1-I4** | `test_f1_i4_validator_red_on_broken_tickets`: 29 карточек → «записей 29»; `followup` → ошибка с `followup`; `level = 1` → «level = 1»; пустой `hints` → ошибка про `hints`; дубль id → «повторяется»; у каждого — путь `…/tickets.toml` |
| **F1-I8** | `tests/test_ENV34c_p1.py`, `tests/test_P1_01_tickets.py`, `tests/test_ENV34a.py -m "not slow"` — зелёные (см. прогоны) |
| TC1-3 | `validate --all --strict` 7/7 OK; счётчики tickets.md 30/30/30 |
| TC1-6 | константы `tests/p1_02_baseline.py` заполнены одной канонической сборкой; тестер T1 сверит независимо |

## Полный быстрый прогон

_(заполняется после коммита: результат `pytest -m "not slow"`, экспорт и `tests/test_ENV34e*.py`)_

## Отклонения и уточнения (решения архитектора получены)

1. **Путь банка.** В брифе указан `practice-kit/cases/p1-clt-delta-ecom/tickets.toml`, но такого файла нет;
   единственный банк `/1` — `practice-kit/skeletons/p1-clt-delta/tickets.toml` (на него ссылается `skeleton.toml`).
   Конвертирован он.
2. **Файл baseline.** `reports-local/p1-02-baseline/sha256.txt` не существует; фактические хеши — в `hashes.txt`
   (и `manifest.json`), ими и пользовался помощник сравнения.
3. **Цифры шкалы в ноутбуках — словами** («от нуля до десяти», «ноль, пять и десять»): `build.check_markdown`
   (ENV-135) отвергает цифровой токен `10` (он не смотрит в `ORG_CONSTANTS`). `check_markdown`/`ORG_CONSTANTS`
   не менял. В `assessment.md`, шаблонах Teacher и §1A.2 первое упоминание — «0–10 (от нуля до десяти)», далее «0–10».
4. **Дополнительно к списку файлов брифа** (всё — по уточнённой спеке/решению архитектора от 2026-12-27):
   `tests/p1_02_baseline.py` и `tests/p1_02_build_compare.py` (T1.8 + поручение тестеру T1),
   `practice-kit/reviews/p1-clt-delta-ecom@1.json` (`notebook_sha256` + честная подпись reviewer — иначе
   `export`/`test_ENV34e`/CI красные), `tests/test_ENV34a.py` (ожидание константы схемы `/2` — иначе F1-I8
   «test_ENV34a -m not slow зелёный» не выполняется), §1A.5 одной фразой (внутренняя согласованность с §1A.2).
5. **Ключевые слова F1-I1 сравниваются без учёта регистра** («Билет» в начале строки) — так в уточнённой спеке;
   отражено в докстринге помощника.
6. **F1-I9**: `data/plan.json` от seed не зависит — при `--seed 5103` он побайтно равен каноническому;
   тест фиксирует это равенство явно.
7. **Вне рамки, не менял** (осталось упоминание `/1`): `practice-kit/README.md` (строки 156, 205),
   `docs/decisions/0056-practice-skeleton-v3.md` (строка 52) и комментарий `skeleton.toml:12`. `skeleton.toml`
   не трогал сознательно: его хеш входит в `manifest.skeleton` и по F1-I1 должен остаться равен T0.
8. Новых зависимостей нет; П2–П7, `compose/enrich/dgp/export`, `env/js`, `site/*.py`, workflow, формула,
   `gradebook-template.csv` не тронуты; push не делал. Разовые скрипты и логи — в `reports-local/` (не в git),
   сборки — в `practice-kit/out/` (git-ignored).

## Вопросы

Нет: противоречие F1-I1 с A3 и остальные вопросы закрыты архитектором (уточнённая спека `b3e363d4` + решения
от 2026-12-27).
