# P1-07-5a — отчёт кодера B1 (DeepSeek Flash): I12 «нарратив ↔ код» A1 и форматирование

Роль: кодер B1. Задача `P1-07-5a` (волна 5, ревью архитектора FAIL по I12; `specs/P1-07.md` §9 «Волна 5»,
I12; сообщение lead). База — `b7d672a3` (спека волны 5); по ходу работы coder C закоммитил `467c4938`
(P1-07-5b, docs-only) — коммит `P1-07-5a` лежит поверх него; его файлы не тронуты. Не push.

## I12: нарратив ↔ код

- **Причина.** `solution/A1.py` начинался с `from statistics import NormalDist` до первого `# %%`.
  `_split_solution` считал этот код «частью без заголовка», поэтому 5 частей файла сцеплялись с 4
  нарративами `A1.n1…n4` со сдвигом: под заголовком «SRM» шёл текст про мощность, под «MDE основной
  доли» — про средний чек и т.д.
- **`solution/A1.py`:** импорт `from statistics import NormalDist` перенесён внутрь части 1 (после
  `# %% SRM: сплит против плана`). Частей стало 4, каждая — со своим заголовком и нарративом:
  1. `SRM: сплит против плана` → `A1.n1`
  2. `MDE основной доли` → `A1.n2`
  3. `Дисперсия отношения дельта-методом` → `A1.n3`
  4. `Таблица MDE и граница guardrail` → `A1.n4`
- **Кит `practice-kit/kit/build.py::_split_solution(source, where="")`:**
  - код до первого `# %%` больше не отдельная часть — приклеивается к части 1 (через `\n\n`);
  - маркер `# %%` без заголовка → `BuildError` («часть эталона обязана называться»);
  - эталон без единого маркера → `BuildError`;
  - пустые части по-прежнему отбрасываются; возвращаются только пары `(заголовок, код)` (не `None`).
- **Кит `_assemble_v4`:** перед частью k — `### <заголовок # %%>` + нарратив `<шаг>.n<k>`; добавлен
  BuildError-страж: число частей эталона = числу непустых `<шаг>.n<k>` (иначе «нарратив ↔ код
  разъехались»). После правки: L1 5/5, A1 4/4, K1 5/5, K2 3/3, K3 3/3; teacher 69 → **67 ячеек**.
- **Тесты I12:**
  - `tests/test_P1_07_kit.py`: `test_split_solution_by_percent_markers` переписан (предупреждение:
    код до маркера → часть 1; маркер без заголовка → BuildError; файл без маркеров → BuildError) +
    новый `test_i12_no_code_before_first_marker_in_solution_files` (у всех 5 эталонов нет кода до
    первого `# %%`, у каждого маркера есть заголовок);
  - `tests/test_P1_07_teacher.py`: `test_i12_solution_parts_match_heading_and_narrative` (для каждого
    шага: число solution-ячеек = числу непустых `<шаг>.n<k>`; перед каждой solution — md с
    `### <заголовок # %%>` и нарративом своего k; код ячейки = части `_split_solution`; `part = k`;
    не `<details>`) и `test_i12_a1_has_four_parts_and_code_matches_narrative` (A1 = 4 части, заголовки
    по порядку, нарративы на месте, код частей — свой: NormalDist+srm_chi2 → mde_share_abs+sample_size →
    var_ratio_delta → mde_table+reg_margin_abs; до первого `# %%` в A1.py пусто).

## Форматирование (тот же коммит; меняет sha teacher)

- **A1 (`solution/A1.py`):** `p_pool` → `pct2` (22.86 %), `mde_share_abs` → `pp2` (1.19 п.п.),
  `mde_abs_plan` → `pp2` (1.20 п.п.). Тексты `A1.discussion` берут единицы из формата плейсхолдера.
- **Двойная точка:** в `templates.toml` после `{{n.reg_margin_abs}}` (A1.discussion, K3.discussion) и
  в новом предложении K2 — больше нет «. » сразу после единицы: «… — это 2.75 п.п.; единицы…»,
  «…против границы плана 2.75 п.п.; допущения…», «…сравнивают именно её.». Рендер-текст проверен:
  `п.п..`, ` %.`, ` ₽.` — 0.
- **K2 (`solution/K2.py`):** `ci_half_reg = z_alpha * reg_se` — полуширина **двустороннего** интервала,
  как на панели леса (0.98 п.п. при [−0.78; 1.19]); раньше было `reg_upper − reg_effect` (0.83 п.п. —
  односторонняя). `check/K2.py` обновлён: `ci_half_reg == z_alpha·reg_se` (и полуширина
  `(hi−lo)/2` панели). Текст `K2.discussion`: «Полуширина двустороннего интервала эффекта: … 0.98 п.п.
  у guardrail …», отдельно: «Вердикт по guardrail выносят не по этому двустороннему интервалу, а по
  односторонней верхней границе {{n.reg_upper}} против границы плана {{n.reg_margin_abs}} — сравнивают
  именно её» (1.04 п.п. vs 2.75 п.п.).
- **Деньги → `rub0` (`solution/K3.py`):** `rev_per_visitor_a/b`, `delta_rev_per_visitor`,
  `delta_rev_per_day_full`, `forecast_delta_30d` — формат `rub0`: «389 ₽», «418 ₽», «29 ₽»,
  «81 267 ₽», «2 438 010 ₽» (разряды через пробел, единица в тексте числа). Из записки (`decision_text`)
  и таблицы денег (`business_table`) убраны ручные « ₽» после этих плейсхолдеров; `check/K3.py`
  (business_numbers_consistent) сверяет те же форматы `rub0`.
- **«**Кейс.** владелец…» ×4:** `case.toml` `context.owner` → «Владелец направления «Оформление
  заказа»» (заглавная); шаблоны не менялись. `{{case.owner}}` используется только после «**Кейс.**».
- **L1.task:** убран дубль порогов — предложение «Порог предоплаты: группа A — {{n.threshold_a}},
  группа B — {{n.threshold_b}}.» удалено: `{{case.change}}` уже называет пороги (3 000 / 1 500 ₽).
  `tests/test_P1_05_case.py::test_numbers_registry_count_and_all_used`: к текстам-источникам
  добавлен `case.toml` — пороги реестра остались только в `case.change` (иначе «threshold_a не
  используется»); комментарий в тесте.
- **`blocks.json`** пересобран `compose` после правок `templates.toml`/`case.toml` (блоков 31).

## Каноническая пересборка

`python -m practice_kit build p1-clt-delta-ecom --out .course-tools/work/p107/w5-canonical --reviewer
«<прежний reviewer>; P1-07-5a: I12 — нарратив ↔ код A1, форматирование»` → `OK … ячеек 67, чисел 90,
сид 5101`.

| | было (P1-07-4a) | стало (P1-07-5a) |
|---|---|---|
| teacher sha | `45332f5aa1cbee9faff10a7d8af1f2a4204748888c740f13abff6c825cc6be11` | **`713b2f861310f759598f55c5c3ebce7c47832ddc6b9ff26dfea3e150b636f140`** |
| numbers sha | `5d4f4954fedd104ed1d27d11fcd0c4211e48f533716255fa3ea46a316004d8c6` | **`60655204568f32723ede747e1122f8c5327bfeeda29913016d67833960cd56e9`** |
| student sha | `a8a39744ba0770b597333c51f936d5fe9a7b3c47f93ff2fe8108a2eb2f2c667c` | без изменений |
| ячеек | 69 | 67 |

- `practice-kit/reviews/p1-clt-delta-ecom@1.json`: `notebook_sha256` → `713b2f86…`, `reviewer` +=
  `; P1-07-5a: I12 — нарратив ↔ код A1, форматирование` (CRLF сохранён).
- `tests/p1_02_baseline.py`: `CANONICAL_TEACHER_NB_SHA256` → `713b2f86…`,
  `CANONICAL_NUMBERS_SHA256` → `60655204…` (изменились форматы чисел), `CANONICAL_STUDENT_NB_SHA256`
  без изменений, `CANONICAL_SEED = 5101`; docstring → P1-07-5a, 67 ячеек.
- values в `numbers.json` не менялись (только `text`/`fmt`), 90 записей; `data/truth.json` не менялся.

## Прогоны (`.venv-tests\Scripts\python.exe`, Python 3.13.3)

- До commit'а (дерево с правками): `pytest tests/test_P1_07_kit.py tests/test_P1_07_teacher.py
  tests/test_P1_07_case.py tests/test_P1_07_lecture.py tests/test_P1_05_case.py
  tests/test_ENV34c_p1.py tests/test_P1_02_kit_seed.py -q` → 56 passed, 2 failed; оба падения —
  следствие незрелых ожиданий/грязного дерева: `test_numbers_registry_count_and_all_used`
  (пороги теперь только в `case.change` — тест исправлен) и `test_seed_override_free_start_cli`
  (проверяет `git status practice-kit/cases` — до commit'а файлы изменены).
- **После commit'а (дерево чистое):** `pytest tests/test_P1_07_kit.py tests/test_P1_07_teacher.py
  tests/test_P1_07_case.py tests/test_P1_07_lecture.py tests/test_ENV34c_p1.py
  tests/test_P1_02_kit_seed.py -q` → **50 passed in 63.48s**; `pytest tests/test_P1_05_case.py
  tests/test_P1_05_teacher.py tests/test_AI_core_untouched.py tests/test_P1_02_voice.py -q` →
  **47 passed in 54.80s**; `pytest tests/test_P1_05_kit.py -q` → **21 passed in 102.48s** (П2–П7 sha =
  записям ревью — не затронуты).
- `python -m practice_kit validate practice-kit/skeletons/p1-clt-delta --strict` → OK, ошибок 0,
  предупреждений 0; `validate --all --strict` → 7/7 OK.
- `pytest tests/test_P1_07_kit.py tests/test_P1_07_teacher.py -q` → 26 passed (35 с) — до обновления
  baseline (базовые тесты I12 не трогают sha).
- Тексты teacher после правок: `п.п..`/` %.`/` ₽.` — 0; `1.19 п.п.`, `1.20 п.п.`, `22.86 %`,
  `0.98 п.п.`, `1.04 п.п.`, `2.75 п.п.`, `81 267 ₽`, `2 438 010 ₽` — на месте.

## Файлы коммита

`practice-kit/kit/build.py`, `practice-kit/skeletons/p1-clt-delta/solution/{A1,K2,K3}.py`,
`practice-kit/skeletons/p1-clt-delta/check/{K2,K3}.py`,
`practice-kit/cases/p1-clt-delta-ecom/{case.toml,llm/templates.toml,llm/blocks.json}`,
`practice-kit/reviews/p1-clt-delta-ecom@1.json`, `tests/p1_02_baseline.py`,
`tests/test_P1_07_kit.py`, `tests/test_P1_07_teacher.py`, `tests/test_P1_05_case.py`,
`reports/coder-P1-07-5a.md`.

Не входят: docs `467c4938` (coder C, 5b); `A1.n1…n4` и прочие тексты-нарративы не менялись; student
не менялся.
