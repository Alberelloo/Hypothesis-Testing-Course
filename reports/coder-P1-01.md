# P1-01 — отчёт кодера

**Дата:** 2026-12-26 · **Ветка:** `main` локально, без push · **HEAD до задачи:** `885655bd`
**Коммиты:** `b9e42e98` (контракт `/3`, каркас П1, тесты), `62199834` (Teacher-сборка, one-pager),
`7741ff91` (документы, ADR 0056, PROGRESS/roadmap, этот отчёт), коммит 4 — `P1-01: правки раунда 2` (HEAD).
**Дифф:** `git diff --shortstat 885655bd..HEAD` — 45 файлов, +2927/−330 (включая этот отчёт и errata §10).
**Статус:** реализация готова, передано тестеру; формат и пороги сведения — на апрпув заказчика (one-pager
`specs/P1-01-format.md`). П2–П7 не переводились.

## Что сделано по коммитам

### Коммит 1 — `b9e42e98` «P1-01: контракт practice-skeleton/3 и каркас П1»

- **Контракт `/3`**: `schema.py` — `SCHEMA_V3`, `KINDS_V3`, `ROLES_V3`, `TOP_KEYS_V3`, `PHASE_KEYS_V3`,
  `TICKET_ORDERS`, `TICKET_COUNT = 30`, `TICKETS_SCHEMA`, `ORG_CONSTANTS`. `validate.py` — ветвление по `schema`:
  порядок `brief → ticket → case × N → submission`, запрет `minutes`/`bank` и `exercise`, `ticket_lecture`/`ticket_order`,
  проверка `tickets.toml` (30 карточек, темы, id, критерии) и `assessment.md`; организационные числа —
  `allowed_constants ∪ ORG_CONSTANTS`, `{{n.*}}` в них запрещён, `{{case.brief}}` — только в `brief`.
  `build.py` — `_assemble_v3` (34 ячейки Teacher), преамбула после `ticket`, комплект с `tickets.toml`,
  `tickets.md`, `assessment.md`, manifest → `skeleton.schema`. `env/practice.py` — `KINDS_V3`, `_analyze_practice_v3`,
  `student_notebook` `/3` (24 ячейки, 5 × 2 заглушки с тегом `placeholder`), C.1 без исключений фаз,
  C.2 и `_check_deps` без изменений; `/2`-ветка сохранена.
- **Каркас П1** `p1-clt-delta`: `skeleton.toml` на `/3`; `I.md` (brief), `T.md` (ticket), `SUB.md` (submission);
  `W.md`/`S.md` удалены; `tickets.toml` (30 карточек, `practice-tickets/1`), `assessment.md`; шаги — `kind = "case"`,
  без минут. `context_blocks` — `I` + task/discussion пяти шагов.
- **§4.8**: MCSE построчно в `solution/A1.py`; `check/A1.py` — `coverage_correct`, `small_n_undercovers`,
  `naive_below`, `repeats_reported` по `mcse` строки (R = 400/150); `A1.machine_checks` обновлён; `check/K3`
  и `solution/K3` первый порог — первая точка сетки по построчной MCSE (значения `n_min_*` не изменились);
  тексты `A1.md`, `M-clt.md`, `M-delta.md`, `K1.md`; `templates.toml` → `A1.discussion`, `K3.discussion`
  («Итоги» из `S.md` перенесены в K3-разбор); `compose` перегенерирован (`blocks.json`, 11 блоков).
  В `L1.md`/`A1.md` убраны устаревшие врезки «самостоятельная работа до пары / сверьтесь с эталоном».
- **Тесты**: переписан `tests/test_ENV34c_p1.py` (I2–I10, N1–N5; позже в коммите 2 добавлен N6);
  новый `tests/test_P1_01_tickets.py` (I4, рендер, N3); `test_ENV34a` — паритет `/3` и org-числа;
  allowlist `tests/test_ENV01.py` + `tests/allowlist_registry.py` (блок `P1-01`).
- **Ревью**: `practice-kit/reviews/p1-clt-delta-ecom@1.json` — новый `notebook_sha256` (свежая сборка), версия 1;
  `reviewer` — нейтральная строка о пересборке (не PASS), финальную запись обновляет ревьюер по факту приёмки.

### Коммит 2 — `62199834` «P1-01: Teacher-сборка — билеты, оценивание, проверки»

- `site/build_versions.py`: копирует `builds[...]/tickets.toml` → `teacher/tickets/<slug>.toml` для `/3`;
  `_check_v3_practice` (`_check_outputs`): student без ролей/тегов `solution`/`check`/`discussion` и без строк
  «Разбор эталона», «Рубрика шага», «РАБОТА ГРУППЫ», «Ответ группы», «Достигнут»; teacher — ровно 5 solution-ячеек;
  банк на 30 записей; `teacher/{tickets.md,assessment.md}` на месте. Для `/2` прежние проверки не менялись.
- Шаблоны Teacher: `tickets/README.md` по §4.5; `assessment/README.md` — ссылка на `assessment.md` П1;
  `teacher/README.md` — «на П1 разбора предыдущего кейса нет — практика начинается с билета (ADR 0051 D6)».
- `specs/P1-01-format.md` — one-pager на аппрув (без ссылок на git-игнорируемые сборки; ссылки на них — здесь).
- `test_ENV34c_p1.py` — N6 (красный `_check_outputs` при теге `solution` в student).

### Коммит 3 — документы и ADR 0056

- `docs/decisions/0056-practice-skeleton-v3.md`;
- `docs/design/product-architecture.md §1A` — формула ADR 0053 и правило сведения для П1;
- `docs/design/voice-defense/pipelines/voice-p1-cpt-delta/texts-assignment.md` — лог обязателен, голос до разбора,
  билет, дедлайн/пересдача, первая валидная сдача;
- `practice-kit/README.md` — абзацы о `/3` в разделах сборки, крупного шага, добавления каркаса, валидатора;
- `docs/PROGRESS.md` — запись P1-01; roadmap — статусы R2-01/R2-06/R2-10 «для П1 сделано, П2–П7 — после апрпува»;
- этот отчёт.

## Изменённые ассерты старых тестов (ни один не удалён без замены)

| Тест | Было | Новый инвариант |
|---|---|---|
| `test_ENV34c_p1::test_skeleton_layout_and_steps_large` | `/2`, фазы/минуты, `W`/`S` | `test_p1_v3_layout`: I2 — kinds по порядку, без минут, `ticket-first`, пять case-шагов, `T/SUB/tickets/assessment` есть, `W/S` нет |
| `test_ENV34c_p1::test_student_version_has_no_truth_or_solution` | решения `self` остаются, групповые заглушки | `test_i7_student_notebook_structure`: I7 — 24 ячейки, нет ролей/тегов эталона, на каждый case две заглушки, C.1/C.2 зелёные |
| `test_ENV34c_p1::test_scenario_matches_practice_story` | один `coverage_mcse` на допуск | тот же сюжет с построчной `mcse` и порогами `n_min_* = 300/300/100/300`; добавлен I10-тест |
| `test_ENV34c_p1::test_env136_build_reproducible_and_cli` | (усилен) | + проверка наличия `tickets.*`, `assessment.md`, `skeleton.schema`, 85 чисел |
| `test_ENV34c_p1` — новые | — | I6, I8, I10, N1–N5 (позже N6), org-числа и паритет констант |
| `test_ENV34a::test_env127_schema_matches_env08` | паритет `/2` | + `SCHEMA_V3`, `KINDS_V3 == env.KINDS_V3`, `ROLES_V3`, `TICKET_COUNT` |
| `test_ENV34a` — новый | — | `test_p1_01_v3_org_texts_numbers_only_closed_set` |
| `test_ENV01.py`, `allowlist_registry.py` | — | добавлен блок `P1-01` (specs/reports/tests/ADR 0056) |

`test_ENV34e.py`, `test_ENV55.py`, `test_ENV34c_p3…p7.py` не менялись.

## Проверки (логи)

Окружение: `.venv-tests\Scripts\python.exe`, `PYTHONUTF8=1`.

- `python -m practice_kit compose p1-clt-delta-ecom` → `OK … блоков 11, провайдер template`.
- `python -m practice_kit validate --all --strict` → 7 OK, «ошибок — 0, предупреждений — 0».
- `python -m practice_kit build p1-clt-delta-ecom --out practice-kit/out/p1-coder --reviewer coder-P1-01`
  → `OK … ячеек 34, чисел 85, сид 5100`; stability 17/20 (норма 0.8); manifest `skeleton.schema = practice-skeleton/3`.
- Сборка: teacher 34 ячейки (8 открывателей + 1 преамбула + 5 справочных + 5 × 4 teacher-only), student 24 ячейки
  (8 + 1 + 5 + 10 заглушек); 5 solution, 5 check, 5 рубрик `<details>` с «Достигнут», 5 разборов.
- `.venv-tests\Scripts\python.exe -m pytest tests/test_ENV34c_p1.py tests/test_P1_01_tickets.py -q`
  → **26 passed** (38.76 s), включает N1–N6.
- `.venv-tests\Scripts\python.exe -m pytest tests/test_ENV34a.py -m "not slow" -q` → **91 passed, 1 deselected**.
- `python -m practice_kit export --out practice-kit/out/_export_coder` → stdout
  `OK … предметов 33, файлов 1735, практик 7, коммит 62199834`; в stderr одна строка ИНФО ENV-55 (штатно).
- `python site/build_versions.py --out practice-kit/out/_versions_coder` → stdout `OK: student=… teacher=…`
  (предметов 33, файлов 1735, коммит fcb7eabc); `teacher/tickets/p1.toml` байт-в-байт = каркасу; 30 заголовков
  в `practices/p1/teacher/tickets.md`; `assessment.md` и `tickets.md` на месте; у p1 — 34 teacher / 24 student
  ячейки; teacher-ноутбуки p2–p7 равны сборкам `885655bd`. В stderr — штатная строка ИНФО ENV-55.
- `python site/build_site.py` → rc 0: `lessons: 24`, `playbook pages: 5`, `bank pages: 9`, `env: lessons 24, slides 503`.
- После чистого коммита: `pytest tests/test_ENV34c_p3.py -q` → **11 passed** (83.87 s) — прежний сбой
  воспроизводимости p3 был артефактом коммита во время фонового прогона (`source.dirty` изменился между двумя
  сборками), не дефектом. `p4–p7` в первом прогоне прошли (составной прогон p3–p7: 53 passed, тот самый 1 failed).
- `tests/test_ENV34e.py` на чистом HEAD запускался, но длинный прогон не дошёл до summary (в логе 2 точки,
  процесс завершён кодом 1) — **не засчитан**; `tests/test_ENV55.py` и полный `pytest` — за тестером.
- Известная базовая краснота: `tests/test_ENV01.py::test_ENV01E_diff_within_whitelist` падает на
  `.github/workflows/publish_versions.yml` (файл вне allowlist, в нашей задаче не менялся). Это не регрессия P1-01.

## Контроль П2–П7 (до/после)

Контрольный `build` в отдельном worktree на `885655bd` и после изменений (`practice-kit/out/_baseline885/*` и
`practice-kit/out/_after/*`): `notebook_sha256`, `student_sha256`, `numbers_sha256`, `truth_sha256` совпали для
всех шести; `git diff --stat 885655bd -- skeletons/p2…p7` пуст; `validate` каждого — OK.

| кейс | teacher cells | notebook_sha256 (совпал) |
|---|---|---|
| p2-checkout-ecom | 35 | `7b1ffae34783777b…` |
| p3-offline-ecom | 46 | `89d4bfc41d618321…` |
| p4-sequential-ecom | 43 | `b554bd9a12ad2c85…` |
| p5-cluster-ecom | 37 | `799aa1b35afd4766…` |
| p6-bayes-ecom | 37 | `357a258b1d1a0feb…` |
| p7-final-ecom | 44 | `784fb7a04c5eb5bb…` |

Единственное отличие файлов комплекта `/2` — `manifest.json`: добавлено `skeleton.schema` и иной `source.commit`
(это требование I6/§3.2). Ноутбуки, student, реестр чисел и truth побайтно равны эталону HEAD.

## Расхождения с спекой и замечания

1. **`ORG_CONSTANTS` + `"6"`.** Точный текст `T.md` §4.2 (нумерованный список 1–8) даёт токен `6`, которого нет
   в приведённом в спеке кортеже; без него валидатор не пропускает буквальный текст. Добавлена строка `"6"` —
   единственное отличие закрытого списка; отмечено в PROGRESS. Остальные токены §4.1–4.3 входят в список.
2. **K3.** `solution/K3.py` и `check/K3.py` переведены на построчную MCSE (следствие §4.8 п. 1); значения
   `n_min_value/ratio/q/all = 300/300/100/300` и все 85 чисел не изменились.
3. **`L1.md`/`A1.md`** — удалены устаревшие врезки «самостоятельная работа до пары… сверьтесь с эталоном»:
   в student эталонов больше нет; это следствие формата `/3`, в перечне §4.8 не перечислено.
4. **Review.** `@1.json` перезаписан (sha новой сборки), версия 1; `reviewer` сейчас нейтральный — окончательный
   текст ставит ревьюер по факту приёмки. После любых изменений P1-ноутбука sha нужно снова обновить.
5. **`manifest.skeleton.schema`** добавлен и в `/2`-сборки (общее поле манифеста): manifest P2–P7 отличается,
   ноутбуки/student/числа/truth — нет.

## Раунд 2 — коммит 4 «P1-01: правки раунда 2» (errata §10.1)

Сделано **ровно R2-1…R2-10**; `specs/P1-01.md` (errata) включён в тот же коммит.

- **R2-1.** `assessment.md`: V-таблица → «2 — нет нулей и не более одной единицы; 1 — иначе, если нулей не больше
  одного; 0 — иначе». Тест перебирает все 3⁴ = 81 вектора и проверяет ровно один уровень; `(0,0,1,1) → 0`.
- **R2-2.** `templates.toml` → `K3.discussion`: убраны `{{case.expect_primary/guard/ni}}` и `{{case.next_step}}`;
  следующий шаг — пересчёт карты покрытия при смене метрики/единицы; `compose` перегенерирован (состав блоков 11).
- **R2-3.** p1-02 reached переписан без `|` («равномерную сходимость…»); `render_tickets_md` экранирует `|`;
  валидатор запрещает `|` и перевод строки в `question`/`followup`/`criteria`; тест числа колонок всех таблиц.
- **R2-4.** `_eff_role_v3`: теги `solution`/`check`/`discussion` важнее любой роли (включая `starter`);
  `_check_leaks_v3` пропускает только code-преамбулу с тегом `tool` и включает остальные task/starter в G.
  Добавлены N7 (три тега при `role=starter`) и N8 (число эталона в code `role=task` без тега `tool` → BuildError).
- **R2-5.** Восстановлены ассерты старого `test_ENV34c_p1` (таблица ниже).
- **R2-6.** `_check_v3_practice`: `solution == cases` по числу case-открывателей teacher; student-заглушек `2·cases`;
  тестовая фикстура N6 обновлена (5 case + 5 solution + 10 placeholder).
- **R2-7.** Убраны «выходят на …»/«держит уровень» (K2.md, K2.arrive, rubrics/validate.md, solution/K3.py);
  `; В этих данных` → `; в этих данных` (и `— в этих данных` в K1.discussion); p1-15 reached дополнен условием
  «при росте дисперсии с абсолютной величиной X»; README — «новое организационное число».
- **R2-8.** В `text/I.md` добавлена фраза о том, что «Проверки» — проверки эталонного решения преподавателя, ключей
  у студента нет; follow-up — подсказка для формулировки, не зачитывается — в шаблоне `tickets/README.md` и в
  `assessment.md` (раздел T, ADR 0051 D4).
- **R2-9.** One-pager `specs/P1-01-format.md` переписан: «П1 — полноценно оцениваемая практика», обе таблицы C/V,
  примеры S (100/50/0 и T=2,C=1,V=2 → 77.5), пути к копиям сборки в `reports-local/p1-01-format-preview/`
  (`student-practice.ipynb`, `teacher-practice.ipynb`, `tickets.md`, `assessment.md`), оговорка о статическом
  follow-up; пункт про review-JSON убран из «На аппрув».
- **R2-10.** В `IMPROVEMENT-BACKLOG.md` добавлена долговая запись **R2-13** (reader-export практик отдаёт
  teacher-ноутбук, `export.py:1013`; при возобновлении публикации — student и review-sha). Код `export.py` не менялся.

**Таблица восстановленных ассертов (R2-5):**

| Старый ассерт `test_ENV34c_p1` | Где восстановлен |
|---|---|
| `student/data` = ровно 4 файла, нет `truth.json` | `test_i7_student_notebook_structure`: `assignments.csv`, `orders.csv`, `plan.json`, `sessions.csv`; `truth.json` отсутствует |
| маркеры решений `rev_sess_se_delta` / `picture_table` / `library_table` отсутствуют в коде student | там же: в student-коде нет ни одного; дополнительно контроль — все три есть в teacher-коде |
| `inputs` шагов ⊆ id блоков ∪ `needs` (или пусто) | `test_p1_v3_layout`: то же условие для каждого из 5 шагов |
| `test_discussion_follows_declared_expectation` (A/B-ветвление в разборе) | обновлён под R2-2: вердикт ключа = `[expect]`; ни одна из 8 ветвящихся фраз не осталась в markdown |

**Проверки раунда 2.** `compose` → 11 блоков; `validate --all --strict` — 7/7 OK, 0 ошибок/предупреждений;
`build p1-clt-delta-ecom` → teacher 34 / student 24, 85 чисел, seed 5100; `export --out practice-kit/out/_export_coder_r2`
→ **rc 0** (stdout `OK … предметов 33, файлов 1735, практик 7, коммит 1542b95b9387`; в stderr — штатная ИНФО ENV-55);
`tests/test_ENV34c_p1.py` + `tests/test_P1_01_tickets.py` → **36 passed**; `tests/test_ENV34a.py -m "not slow"` →
**91 passed, 1 deselected**. Новые SHA: teacher `1df35a5e382e4b5330e668301c71aed62146377de2f2afe6acfb110a2499bb02`,
student `1d038aa82e7a71e07744c997180b702ca8b5bbb5f8b0f4621f687fce105673f2`; review-sha обновлён,
`reviewer` оставлен нейтральным (PASS не ставился). `test_ENV34e`/`test_ENV55` не перезапускались — тестеру.

## Что осталось

- тестер: I11–I14 (export/verify, repeatability сборки, `build_versions`, `build_site`), полный прогон
  `pytest` (включая `test_ENV34e`, `test_ENV55`, `test_ENV34c_p3…p7` после чистого коммита), N-контроли;
- ревьюер: PASS и обновление `reviewer` в `practice-kit/reviews/p1-clt-delta-ecom@1.json`;
- заказчик: аппрув формата и порогов C/V (one-pager `specs/P1-01-format.md`); после него — перенос `/3` на П2–П7.
