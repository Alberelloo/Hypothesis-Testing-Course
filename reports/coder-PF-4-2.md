# PF-4-2 — отчёт кодера: каркас p4-sequential /4, тексты кейса, canonical 7300

Спека `specs/P4-01.md` v1.0 (`45f5c2da`). Ветка **PF-4-2**, worktree `.course-tools/work/pf42`,
создана от main `264e1def` (PF-4-1). Не push.

## Что сделано

- `practice-kit/skeletons/p4-sequential/**` переписан с `/2` на `/4` дословно по §3–§4.6 (28 файлов):
  - `skeleton.toml` (§4.0): 5 case-шагов **L1 → D1 → A1 → K1 → K2** (data-prep, design, validate, estimate, present),
    19 инструментов в `tools`, `extra_rubrics = ["rubrics/decide.md"]`;
  - `text/{I,DATA,TASK,CRIT,L1,D1,A1,K1,K2}.md` (9), `rubrics/{data-prep,design,validate,estimate,present,decide}.md` (6),
    `solution/{L1,D1,A1,K1,K2}.py` (5), `check/{L1,D1,A1,K1,K2}.py` (5), `tickets.toml`, `assessment.md`.
  - legacy `/2` удалён (`text/*` прежние, `K3`, `M-gst`, `M-msprt`, `M-srm`, `M-stop`, `S`, `T-size`, `T-ztest`, `W`,
    старые `solution/*`, `check/*`, `rubrics/*`).
- `practice-kit/cases/p4-sequential-ecom/llm/templates.toml`: 31 блок = `I` + 25 нарративов `n<k>`
  (L1 6, D1 5, A1 5, K1 5, K2 4) + 5 `<ш>.discussion` (§6, без H2). `llm/blocks.json` — только вывод compose.
  11 использованных `{{ref.*}}`.
- `practice-kit/cases/p4-sequential-ecom/case.toml`: заменён блоком §3.5 дословно (9970 байт); добавлена
  секция `[plan]` (+`[plan.fields]` c `min_days = 7`, `decision_rule`), обновлён комментарий строки сида;
  `seed = 7300` и значения `params`/`data`/`expect` не менялись.
- `practice-kit/reviews/p4-sequential-ecom@1.json`: `notebook_sha256` = `fb9b894e…b4750d`; в `reviewer`
  дописано «PF-4-2: каркас p4-sequential /4 — пять шагов L1→D1→A1→K1→K2, тексты, canonical seed 7300».
- `reports/coder-PF-4-2.md` — этот отчёт.
- `kit/`, DGP, `schema.py`, `validate.py`, `build.py`, П1–П3 — **не менялись**.

## Каноническая сборка 7300 (w1)

`build --case p4-sequential-ecom --out .course-tools/work/pf-4-2/w1 --reviewer "…"` → OK; `seed_search`:
7300 принят с первой попытки. **70 ячеек** (44 markdown + 26 code), **188 чисел**
(output 171 / condition 11 / constant 6).

| артефакт | sha256 |
|---|---|
| teacher `practice.ipynb` | `fb9b894ef03c12d2633d69bd3a557438199f1f7059ac3780f04283a9f0b4750d` |
| `numbers.json` | `e33eeb9af667284adb7f99cac162cd22116a2a6ebe5e7c7973a4492f03f0da52` |
| student `student/practice.ipynb` | `f37315a296f273506158bb2b09f85dae7000eaec57361bb5adc8621da8a3b5de` |
| `data/truth.json` | `7064dacf2b132caff9bad740eab9c4bc6afae853662edfa7fd57f310fde1f634` (байт-в-байт прежний) |

- `manifest.checks`: L1, D1, A1, K1, K2 — все `ok: true`. Имена проверок:
  L1 — counts_consistent, users_match_key, orders_match_events, daily_grid_complete;
  D1 — plan_window_consistent, boundaries_valid, power_and_inflation, reserve_consistent;
  A1 — split_consistent, conditions_consistent, aa_consistent, estimation_consistent;
  K1 — trajectory_consistent, crossing_logic, guard_logic, stop_logic, intervals_consistent, decision_consistent;
  K2 — table_from_numbers, cohorts_consistent, figure_trajectory_boundary.
- HTML-таблиц 19, фигур/PNG 1, stream/warnings в outputs 0, `<details>` 5, student — 8 ячеек.
- Сводки после подстановки: L1 109 слов / 7 предл. / max 22; D1 102 / 7 / 22; A1 98 / 6 / 29;
  K1 113 / 6 / 28; K2 105 / 6 / **30** (предел ≤30); чисел в предложении ≤4, запретных токенов нет.

## Free-seed старт 7301

`build --case p4-sequential-ecom --out .course-tools/work/pf-4-2/free --seed 7301 …` → **OK**, но `seed_search`
от `7301`: 7301 отклонён (`P6:guard_harm_detected`, `select:est_vs_truth_max_z`, `select:srm_pvalue_low`),
7302 отклонён (`select:srm_pvalue_low`), принят **7303**. Итог: 70 ячеек, 188 чисел, все checks true,
teacher `7f307f7a…`, numbers `795edb6f…`, truth `32058d03…`, student `f37315a2…` (тот же).
Сравнение с каноном: список ключей `numbers.json` совпадает (188, тот же порядок); код-ячейки идентичны;
markdown-ячейки после маскировки чисел со знаком минус совпадают (0 отличий) — как §10.2/I12.

## Проверки

- `practice_kit validate practice-kit/skeletons/p4-sequential --strict` → OK, ошибок 0, предупреждений 0.
- `practice_kit compose p4-sequential-ecom --provider template` → OK, 31 блок.
- `site/build_site.py` → rc 0.
- `pytest tests/test_P1_05_kit.py::test_i11_p2_p7_build_matches_review_sha tests/test_PF_4_tools.py tests/test_PF_00_kit.py -q`
  → **25 passed** (I11 для P2–P7 после обновления review — все 6; P4 sha = review = manifest = `fb9b894e…`).
- `pytest tests/test_PF_2_tools.py tests/test_PF_3_tools.py tests/test_PF_4_tools.py tests/test_PF_00_kit.py -q`
  → **30 passed**.
- `tests/p4_02_baseline.py` по §10.3 — волна PF-4-3, здесь не создавался.
- Полный `pytest tests -q -x` не гонялся; соседние тесты §10.4 (`test_ENV08/34/55`, `test_P1_07_kit`,
  `test_P1_10_kit/teacher` и т. п.) — PF-4-4.

## Отклонения / замечания

1. **`case.toml`.** §10.2 говорит «добавляется `[plan]` (§3.5 дословно; сид 7300 не меняется…)»; §3.5-блок
   дословно заменяет файл целиком: кроме `[plan]`/`[plan.fields]` и комментария строки сида там также
   поправлены `brief`/`context`/`expect`-фразы (без изменения seed и значений `params`/`data`/`expect`).
   Заменил файл блоком §3.5 дословно (9970 байт). Без `[plan]` D1/`plan.json` не собрать.
2. **Free-seed.** В §10.2 сказано «сборка со свободного сида 7301 проходит»; фактически `--seed 7301` —
   это старт поиска: 7301/7302 не проходят отбор (см. выше), принят 7303; сборка OK. Считаю это
   ожидаемым поведением seed_search (как §11 п.13), а не дефектом; отмечаю для тестера PF-4-3
   (проверять `seed_search.from == 7301`, `seed >= 7301`, а не `seed == 7301`).
3. **Шапка/порядок templates.** Собран из пяти toml-блоков §4.1.2–§4.5.2 в порядке шагов; шапка + `I` —
   только в первом (как велит §4.1.2), `discussion` = §6 без H2 (build сам ставит `### Что получилось`),
   проверено побайтно.
4. Прочих правок кода/кита нет; `solution/*.py` и `check/*.py` совпадают с блоками спеки v1.0.
   Рассинхронов вида P3-01 v1.0 не обнаружено: build 7300 и `--seed 7301` зелёные с первого прогона.

## Для p4_02_baseline (PF-4-3)

```python
CANONICAL_TEACHER_NB_SHA256 = "fb9b894ef03c12d2633d69bd3a557438199f1f7059ac3780f04283a9f0b4750d"
CANONICAL_NUMBERS_SHA256 = "e33eeb9af667284adb7f99cac162cd22116a2a6ebe5e7c7973a4492f03f0da52"
CANONICAL_STUDENT_NB_SHA256 = "f37315a296f273506158bb2b09f85dae7000eaec57361bb5adc8621da8a3b5de"
CANONICAL_TRUTH_SHA256 = "7064dacf2b132caff9bad740eab9c4bc6afae853662edfa7fd57f310fde1f634"
CANONICAL_SEED = 7300
SEED_FREE_START = 7301
```
