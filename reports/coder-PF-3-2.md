# PF-3-2 — отчёт кодера: каркас p3-offline /4, тексты кейса, canonical 3412

Спека `specs/P3-01.md` v1.1 (`7b9a9741`; v1.0 была `b45ab1af`, фикс §8.1 I2/I5,
§11 п.14 и §10.2). Ветка **PF-3-2**, worktree `.course-tools/work/pf32`; ветка создана от
`1ffc8872` (PF-3-1), затем `git merge --ff-only main` → `7b9a9741` (до коммита). Не push.

## Что сделано

- `practice-kit/skeletons/p3-offline/**` переписан с `/2` на `/4` дословно по §3–§4.6 (28 файлов):
  - `skeleton.toml` (§4.0): 5 case-шагов **L1 → D1 → A1 → K1 → K2** (data-prep, design, validate, estimate, present),
    10 инструментов в `tools`, `extra_rubrics = ["rubrics/decide.md"]`;
  - `text/{I,DATA,TASK,CRIT,L1,D1,A1,K1,K2}.md` (9), `rubrics/{data-prep,design,validate,estimate,present,decide}.md` (6),
    `solution/{L1,D1,A1,K1,K2}.py` (5), `check/{L1,D1,A1,K1,K2}.py` (5), `tickets.toml`, `assessment.md`.
  - legacy `/2` удалён (`text/*` прежние, старые `solution/`, `check/`, `rubrics/estimate-robust.md`, `K3`, `V1`, `M-*`, `T-*`, `S`, `W`).
- `practice-kit/cases/p3-offline-ecom/llm/templates.toml`: 30 блоков = `I` + 24 нарратива `n<k>`
  (L1 6, D1 4, A1 4, K1 6, K2 4) + 5 `<ш>.discussion` (§6, без H2). `llm/blocks.json` — только вывод compose.
  Все 16 `{{ref.*}}` на месте.
- `practice-kit/cases/p3-offline-ecom/case.toml`: заменён блоком §3.5 дословно (9957 байт; `seed = 3412` не изменился).
  См. «Отклонения»: §10.2 говорит «только комментарий», но §3.5 содержит ещё обновлённые brief/context/expect и
  новую секцию `[plan]` (без неё `plan.json` / D1 не собрать).
- `practice-kit/reviews/p3-offline-ecom@1.json`: `notebook_sha256` = новый teacher sha
  `ccf7c868…f8834f`; в `reviewer` дописано «PF-3-2: каркас p3-offline /4 — пять шагов L1→D1→A1→K1→K2,
  тексты, canonical seed 3412».
- `reports/coder-PF-3-2.md` — этот отчёт.
- `kit/`, DGP, `schema.py`, `validate.py`, `build.py`, П1, П2 — **не менялись**.

## Каноническая сборка 3412 (w1)

`build --case p3-offline-ecom --out .course-tools/work/pf-3-2/w1 --reviewer "…"` → OK; `seed_search`:
первая попытка 3412 принята. **68 ячеек** (43 markdown + 25 code — как I4), **133 числа** (118 output / 9 condition / 6 constant).

| артефакт | sha256 |
|---|---|
| teacher `practice.ipynb` | `ccf7c868db624a9f6eb7879e85e0ae943c0d4e471911d6dd8d26d63f5af8834f` |
| `numbers.json` | `bb15edbfa9ad2b536db72217abd7ddcb6dce50b5ef1a1008db36dc4062a0d613` |
| student `student/practice.ipynb` | `fc09f47f007cb4ff26b4247ac7bedcd6670a635bb32c369ee7b2e6cc718960b2` |
| `data/truth.json` | `6d07356f5a6651d7ceb92de050ad91f300bebbd7f5e9f1691e0448faa6b661ef` (байт-в-байт прежний) |

- `manifest.checks`: L1, D1, A1, K1, K2 — все `ok: true`; HTML-таблиц **22** (I5 v1.1), фигур/PNG 1,
  stream/warnings в outputs 0, `<details>` 5, student — 8 ячеек.
- Сводки после подстановки (I2): L1 103 слова / 7 предложений / max 22; D1 126 / 7 / 26;
  A1 121 / 6 / 28; **K1 130 / 7 / 24**; K2 123 / 7 / 25; чисел в предложении ≤ 4, запретных токенов нет.
- Free-seed `--seed 3413`: сборка **OK** (68 ячеек, 133 числа, сид 3413, все checks true, truth
  `77079749…`). Сравнение с каноном: список ключей `numbers.json` совпадает (133, тот же порядок);
  markdown-ячейки после маскировки чисел со знаком минус совпадают (0 отличий). `student` sha = `fc09f47f…`
  (тот же), `notebook_sha256` = `5e707eaf…` (данные другие — ожидаемо).
- П1, П2 не пересобирались специально; I11 по P2–P7 после обновления review — 6 passed.

## Проверки

- `practice_kit validate practice-kit/skeletons/p3-offline --strict` → OK, ошибок 0, предупреждений 0.
- `practice_kit compose p3-offline-ecom --provider template` → OK, 30 блоков.
- `site/build_site.py` → rc 0.
- `pytest tests/test_P1_05_kit.py::test_i11_p2_p7_build_matches_review_sha -q` → **6 passed** (P2–P7; P3 sha =
  review = manifest = `ccf7c868…`).
- `pytest tests/test_PF_3_tools.py tests/test_PF_00_kit.py tests/test_PF_2_tools.py -q` → **18 passed**.
- `tests/p3_02_baseline.py` по §10.3 — волна PF-3-3, здесь не создавался. Фактические константы для него:
  teacher `ccf7c868…`, numbers `bb15edbf…`, student `fc09f47f…`, truth `6d07356f…`, `CANONICAL_SEED = 3412`,
  `SEED_FREE_START = 3413`.
- Полный `pytest tests -q -x` не гонялся; соседние тесты §10.4 (ENV08/34/55, P1_07/10_kit и т. п.) — PF-3-4.

## Отклонения / история с исправлением спеки

1. **P3-01 v1.0 содержала три дефекта; lead исправил спеку в `7b9a9741` (v1.1).** После v1.0 я сообщил:
   (a) HTML-таблиц фактически 22, а не 14 — перечисление I5 было неполным; v1.1 подтвердила 22 и перечислила все;
   (b) free-seed 3413 падал на сценарном assert'е `check/K1.py:63` (`decomposition_consistent: …выручка
   на пользователя растёт`), т.к. check'и были завязаны на исход канона; v1.1 сделала check'и сид-нейтральными
   (§11 п.14): они проверяют согласованность и вердикт-из-чисел, сценарные факты ушли в будущие test_P3_stats;
   (c) K1-сводка после подстановки была 139 слов и имела предложения 31 и 34 слова; v1.1 переписала K1
   (сырых 103 слова, после подстановки 130 слов, 7 предложений, max 24 слова). После `7b9a9741` все
   изменённые check/narrative/сводки переизвлечены из новой спеки дословно.
2. **`case.toml`.** В §10.2 написано «только комментарий строки сида», но §3.5 прямо говорит «дословно
   (заменяет файл целиком…)» и содержит, кроме комментария, новый `brief`, `context`, `if_*`/`next_step_*`,
   изменённые `expect`-строки и новую секцию `[plan]` (метрики, правило решения, пороги). Взял §3.5 дословно;
   `seed = 3412` и байты значений `params`/`data`/`expect`/`seed` не менялись. Без `[plan]` D1/`plan.json` не собрать.
3. **Шапка/порядок сборки.** `templates.toml` собран из пяти toml-блоков §4.1.2–§4.5.2 в порядке шагов
   (шапка + `I` — только в первом, как сказано в §4.1.2: «…дописываются… без разделителей»);
   `discussion` = текст §6 без H2 (сборка сама ставит `### Что получилось`), проверено побайтно по §6.
4. Прочих правок кода/кита нет; `check/*.py` и `solution/*.py` совпадают с блоками v1.1.

## Для p3_02_baseline (PF-3-3)

```python
CANONICAL_TEACHER_NB_SHA256 = "ccf7c868db624a9f6eb7879e85e0ae943c0d4e471911d6dd8d26d63f5af8834f"
CANONICAL_NUMBERS_SHA256 = "bb15edbfa9ad2b536db72217abd7ddcb6dce50b5ef1a1008db36dc4062a0d613"
CANONICAL_STUDENT_NB_SHA256 = "fc09f47f007cb4ff26b4247ac7bedcd6670a635bb32c369ee7b2e6cc718960b2"
CANONICAL_TRUTH_SHA256 = "6d07356f5a6651d7ceb92de050ad91f300bebbd7f5e9f1691e0448faa6b661ef"
CANONICAL_SEED = 3412
SEED_FREE_START = 3413
```
