# PF-5-2 — отчёт кодера: каркас p5-bayes /4, тексты кейса, canonical 1393

Спека `specs/P5-01.md` v1.0 (`f600b529`). Ветка **PF-5-2**, worktree `.course-tools/work/pf52`,
от main `23710ac2` (PF-5-1). Не push.

## Что сделано

- **Переименование (git mv):**
  `practice-kit/skeletons/p6-bayes` → `practice-kit/skeletons/p5-bayes`;
  `practice-kit/cases/p6-bayes-ecom` → `practice-kit/cases/p5-bayes-ecom`;
  `practice-kit/reviews/p6-bayes-ecom@1.json` → `practice-kit/reviews/p5-bayes-ecom@1.json`.
  Старые `/2`-файлы каркаса удалены (30 шт.), записан новый `/4` — **24 файла**:
  `skeleton.toml`, `text/{I,DATA,TASK,CRIT,D1,A1,K1,K2}.md` (8), `rubrics/{design,validate,estimate,present,decide}.md` (5),
  `solution/{D1,A1,K1,K2}.py` (4), `check/{D1,A1,K1,K2}.py` (4), `tickets.toml`, `assessment.md`.
- `skeleton.toml` (§4.0): 4 case-шага **D1 → A1 → K1 → K2** (design, validate, estimate, present),
  `schema = "practice-skeleton/4"`, `checks_mode = "build"`, `extra_rubrics = ["rubrics/decide.md"]`,
  28 инструментов (блок PF-5-1), `lectures = ["13"]`, `ticket_lecture = "13"`, `ticket_order = "review-then-ticket"`,
  `hours = 1.5`.
- `cases/p5-bayes-ecom/case.toml` — §3.5 дословно (11834 байт): `id = "p5-bayes-ecom"`, `skeleton = "p5-bayes"`,
  переписанный `brief`, добавлен `[plan]` (`[plan.fields]`: `mc_draws`, `decision_rule` и др.);
  сид 1393 не менялся; `params`/`data`/`expect`/`context`/`domain`/`version` — значения прежние.
- `cases/p5-bayes-ecom/llm/templates.toml`: 23 блока — `I` + 18 нарративов `n<k>`
  (D1 4, A1 5, K1 5, K2 4) + 4 `discussion` (§6, без H2); `llm/blocks.json` — только вывод `compose`.
  12 использованных `{{ref.*}}`.
- `practice-kit/kit/refs.toml`: +4 id лекции 13 (`bayes-stat`, `bayes-conversions`, `bayes-priors`,
  `bayes-mc-check`), заголовки дословно из лекции 13; всего 35 id.
- **Сопутствующие файлы §10.2:**
  `practice-kit/export.toml` (П5 → case `p5-bayes-ecom`), `practice-kit/migration/П5.toml`
  (`practice = "П5"`, пути к `П5. Байесовские AB тесты/…`, `skeleton = "p5-bayes"`, `case = "p5-bayes-ecom"`,
  note про четыре шага; оба K3-элемента → `status = "drop"`, `step` убран, причина «записка владельцу —
  задание студента по rubrics/decide.md, эталона в /4 нет»),
  `practice-kit/README.md` (маппинг П5 = `p5-bayes` / `p5-bayes-ecom`),
  `practice-kit/examples/legacy-contexts.md` (строки П6 → П5, `p5-bayes`),
  `docs/NUMBERING.md` (действующие slug-имена байесовской практики).
- **Тесты §10.2:** в пяти местах `len(refs) == 31` → 35 (`test_P1_10_teacher.py`, `test_P2_teacher.py`,
  `test_P3_teacher.py`, `test_P4_teacher.py`, `test_PF_00_kit.py`) с комментарием «PF-5-2: +4 id лекции 13».
- `practice-kit/reviews/p5-bayes-ecom@1.json`: `case` → `p5-bayes-ecom`, `notebook_sha256` → новый sha,
  в `reviewer` дописано «PF-5-2: каркас p5-bayes /4 — … canonical seed 1393».
- `reports/coder-PF-5-2.md` — этот отчёт.
- `kit/tools.py`, DGP, `schema.py`, `validate.py`, `build.py`, П1–П4, `p5-cluster`/`p5-cluster-ecom`,
  `migration/П6.toml` — **не трогал**.

## Каноническая сборка 1393 (w1)

`build --case p5-bayes-ecom --out .course-tools/work/pf-5-2/w1 --reviewer "…"` → OK; `seed_search`:
1393 принят с первой попытки. **53 ячейки** (34 markdown + 19 code), **153 числа**
(output 130 / condition 20 / constant 3).

| артефакт | sha256 |
|---|---|
| teacher `practice.ipynb` | `3948a7502d7afe3430634fe68e6465770d11eb909f2f752f1d07c630744d7484` |
| `numbers.json` | `12c91898cd64c5578acdde3d4d7ae304b7af79730646c5c0909a18dd6896bd70` |
| student `student/practice.ipynb` | `f95fc36338f4969866f3dae1a4f28ba5bc82483bdc1479357f0b7a3d83039ae4` |
| `data/truth.json` | `df1f4cc1436ffa5aeedfd15fce83715503d89c947aa1a70e5e6d0a5699c9bdcf` (совпал с ориентиром) |

- `manifest.checks`: D1, A1, K1, K2 — все `ok: true`.
- HTML-таблиц 13, фигур/PNG 1, `<details>` 4, stream-выводов 13 — это ровно `print` эталонов (I5 v1.0;
  из check — 0). Student 8 ячеек. `site/build_versions.py::_check_v4_practice('p5', …)` → OK.
- Сводки после подстановки: D1 105 слов / 6 предложений / max 22; A1 138 / 7 / 27; K1 111 / 6 / 26;
  K2 116 / 6 / 27; чисел в предложении ≤4, запретных токенов нет.

## Free-seed 1395

`build --case p5-bayes-ecom --out .course-tools/work/pf-5-2/free --seed 1395 …` → OK, сид **1395**
(первая попытка). 53 ячейки, 153 числа, все checks true; teacher `467c0d9a…`, numbers `d1c92ae4…`,
truth `048ebfb7…`, student `f95fc363…` (тот же).

Проверка нейтральности по правилу §10.2 (канонизация словесных значений реестра в `@`, чисел со знаком
сравнения в `#`): markdown-ячеек с отличиями — **0**, кодовых ячеек с отличиями — **0**; список ключей
`numbers.json` совпадает (153). Исход `colleague_rule_early` отличается: канон «катить B» → free «не катить B».

## Проверки

- `practice_kit validate practice-kit/skeletons/p5-bayes --strict` → OK, ошибок 0, предупреждений 0.
- `practice_kit compose p5-bayes-ecom --provider template` → OK, 23 блока.
- `site/build_site.py` → rc 0.
- `pytest tests/test_PF_5_tools.py tests/test_PF_00_kit.py -q` → **22 passed**.
- `pytest tests/test_P1_10_teacher.py::test_reg_refs_links tests/test_P2_teacher.py::test_i1_theory_on_place
  tests/test_P3_teacher.py::test_i1_theory_on_place tests/test_P4_teacher.py::test_i1_theory_on_place -q`
  → **4 passed**.
- `pytest 'tests/test_ENV34d.py::test_env134_migration_registry[\u041f5]' -q` → **1 passed**.
- Полный `pytest tests -q -x` не гонялся; соседние тесты §10.4, ещё ссылающиеся на `p6-bayes*`
  (`test_ENV34c_p6`, `test_ENV54`, `test_P1_05_kit` P27 и др.), — PF-5-3/PF-5-4.
  Полный `test_ENV34d.py` прогнан: **26 passed, 7 failed** — падения вне §10.2: migration_registry P2–P4/P6
  (унаследованные /4-шаги), base fe30963 для П5 после переименования пути и общий needs-fit; P5-registry зелёный.

## Для p5_01_baseline (PF-5-3)

```python
CANONICAL_TEACHER_NB_SHA256 = "3948a7502d7afe3430634fe68e6465770d11eb909f2f752f1d07c630744d7484"
CANONICAL_NUMBERS_SHA256 = "12c91898cd64c5578acdde3d4d7ae304b7af79730646c5c0909a18dd6896bd70"
CANONICAL_STUDENT_NB_SHA256 = "f95fc36338f4969866f3dae1a4f28ba5bc82483bdc1479357f0b7a3d83039ae4"
CANONICAL_TRUTH_SHA256 = "df1f4cc1436ffa5aeedfd15fce83715503d89c947aa1a70e5e6d0a5699c9bdcf"
CANONICAL_SEED = 1393
SEED_FREE_START = 1395
```
