# PF-6-2 — отчёт кодера: каркас p6-cluster /4, тексты кейса, seed_select, canonical 8296

Спека `specs/P6-01.md` v1.2 (`c3bf13ef`). Ветка **PF-6-2**, worktree `.course-tools/work/pf62`,
от main `f236fde2` (PF-6-1). Не push.

## Что сделано

- **Переименование (git mv):** `practice-kit/skeletons/p5-cluster` → `p6-cluster`,
  `practice-kit/cases/p5-cluster-ecom` → `p6-cluster-ecom`,
  `practice-kit/reviews/p5-cluster-ecom@1.json` → `p6-cluster-ecom@1.json`.
  Старые `/2`-файлы каркаса удалены, записан новый `/4` — **24 файла**:
  `skeleton.toml` (§4.0: 4 шага **L1 → A1 → K1 → K2**, types data-prep/validate/estimate/present,
  20 инструментов включая `format_number_p6`/`publish_p6`, `extra_rubrics = ["rubrics/decide.md"]`,
  `lectures = ["12"]`, `hours = 1.5`), `text/*` (8), `rubrics/*` (5), `solution/*` (4), `check/*` (4),
  `tickets.toml`, `assessment.md`.
- `cases/p6-cluster-ecom/case.toml` — §3.5 дословно (11702 байта): `id = "p6-cluster-ecom"`,
  `skeleton = "p6-cluster"`, `[[seed_select]]` 2 строки, `[plan]`, `seed = 8296`; `templates.toml` —
  23 блока (`I` + L1.n1–5, A1.n1–3, K1.n1–5, K2.n1–5 + 4 discussion), `blocks.json` — вывод `compose`.
- **`kit/dgp.py` — две дословные правки §10.2:** `_truth` (перед `verdict = {`) добавляет при
  `case.get("seed_select")` наблюдаемые `n_sessions_a/b`, `x_copy_a/b`, `effect_naive_primary`, `p_naive_primary`;
  `search_seed` заменена целиком (отбор по `[[seed_select]]` → `select:<id>` в `failed`; в stability не входит).
- **`kit/build.py` — три дословные правки §10.2:** `CASE_OPTIONAL` + `"seed_select"`;
  `SEED_SELECT_KEYS`, `SEED_SELECT_METRICS`, `_check_seed_select` перед `declared_numbers`;
  вызов `_check_seed_select` в `load_inputs` после проверки `seed`.
- `practice-kit/export.toml` (П6 → `p6-cluster-ecom`), `practice-kit/README.md` (маппинг П6 → `p6-cluster` /
  `p6-cluster-ecom`), `practice-kit/reviews/p6-cluster-ecom@1.json` (`case` = p6-cluster-ecom,
  `notebook_sha256` = фактический teacher sha, в reviewer дописано PF-6-2).
- `reports/coder-PF-6-2.md` — этот отчёт.
- `kit/tools.py`, `schema.py`, `validate.py`, П1–П5, старые П5-кластерные файлы не остались (переименованы),
  `migration/П6.toml` — вне PF-6-2 (PF-6-3).

## Каноническая сборка 8296 (w1)

`practice_kit build --case p6-cluster-ecom --out .course-tools/work/pf-6-2/w1 --reviewer "PF-6-2: …"` → OK;
`seed_search`: 8296 принят с первой попытки. **53 ячейки** (34 markdown + 19 code), **164 числа**
(145 output / 16 condition / 3 constant), checks L1/A1/K1/K2 все true, html-таблиц 12, PNG 1, stream 4,
`<details>` 4, student 8 ячеек.

| артефакт | sha256 |
|---|---|
| teacher `practice.ipynb` | `6a238f130afcf773c4d3b5b0952daff5783917ba9202f71dbb51b4bdfd3696b7` |
| `numbers.json` | `aaea3ddcabb3edb39862efb03907568bf9c9e9f9a8561c6b7668d017f9125b37` |
| student `student/practice.ipynb` | `6a46ec3dbb8094b9cf96e6761a982d418c044111d77cb14ed05d64e0903a89e0` |
| `data/truth.json` | `74f76f272cd55eea8062bfc69d0e40f45bb5afbdbcc12f73054282d05dd5505d` |

- `seed_stability`: **19/20**, `min_accept = 0.8`; единственный отказ — 8309 (`P6:guard_harm_detected`).
- `[[seed_select]]`: `p_naive_primary = 0.040064… ∈ [0; 0.05]`, `effect_naive_primary = 0.006002… ∈ [0; 1]`;
  `srm_pvalue = 0.7050`.
- Сводки после подстановки: L1 96 слов / 6 предложений / max 24; A1 104 / 7 / 19; K1 106 / 7 / 20;
  K2 103 / 7 / 21; чисел в предложении ≤4, запретных токенов нет.
- `site/build_versions.py::_check_v4_practice('p6', …)` на раскладке w1 → OK.

## Free seed 4257

`--seed 4257` → OK с первой попытки (seed_search: [{4257, ok: True}]), 53 ячейки, 164 числа, checks все true;
teacher `f7ffd512…`, numbers `80331c2c…`, student `6a46ec3d…` (тот же), truth `c9897d16…`.
После канонизации словесных значений реестра в `@` и чисел со знаком/сравнением в `#`: **markdown-отличий 0,
code-отличий 0**, ключи `numbers.json` совпадают (164).

## Проверки

- `practice_kit validate practice-kit/skeletons/p6-cluster --strict` → OK, 0/0.
- `practice_kit compose p6-cluster-ecom --provider template` → OK, 23 блока.
- `site/build_site.py` → rc 0.
- `pytest tests/test_PF_6_tools.py tests/test_PF_00_kit.py` → **20 passed**.
- `pytest tests/test_P5_teacher.py` → **15 passed** (регресс: правки dgp/build условные, П5 не затронут).
- `pytest tests/test_P1_05_kit.py` и старые `/2`-тесты P6 — не в этой волне (PF-6-3/PF-6-4): они ещё
  ссылаются на `p5-cluster-ecom`/`p5-cluster`; не трогал. Новых `tests/test_P6_*` и `p6_01_baseline.py`
  до PF-6-4 нет (константы ниже — для неё).

## Отклонения / замечания

1. В тикете указано «19 частей `# %%`», но по спеке и фактическим эталонам (и по I4/I12) частей **18**:
   L1 5, A1 3, K1 5, K2 5; build I12 сошёлся (18 нарративов `n<k>` = 18 частей). Вероятно, опечатка тикета.
2. `case.toml` заменён блоком §3.5 целиком (там новые id/skeleton/brief/`[[seed_select]]`/`[plan]`), seed 8296
   и прежние `params`/`data`/`expect`/`context` значения не менялись.
3. `README.md`/`export.toml` обновлены по §10.2; `migration/П6.toml`, `docs/NUMBERING`, `/2`-тесты —
   по плану PF-6-3/PF-6-4, не трогал.
4. Иных расхождений нет; канон 8296 и free 4257 собрались с первого раза.

## Константы для `tests/p6_01_baseline.py` (PF-6-4)

```python
CANONICAL_TEACHER_NB_SHA256 = "6a238f130afcf773c4d3b5b0952daff5783917ba9202f71dbb51b4bdfd3696b7"
CANONICAL_NUMBERS_SHA256 = "aaea3ddcabb3edb39862efb03907568bf9c9e9f9a8561c6b7668d017f9125b37"
CANONICAL_STUDENT_NB_SHA256 = "6a46ec3dbb8094b9cf96e6761a982d418c044111d77cb14ed05d64e0903a89e0"
CANONICAL_TRUTH_SHA256 = "74f76f272cd55eea8062bfc69d0e40f45bb5afbdbcc12f73054282d05dd5505d"
CANONICAL_SEED = 8296
SEED_FREE_START = 4257
```
