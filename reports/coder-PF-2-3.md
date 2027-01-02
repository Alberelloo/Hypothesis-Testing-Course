# PF-2-3 — отчёт кодера (тесты П2 и baseline)

Спека `specs/P2-01.md` v1.0 §10.3 (+ §10.4 — соседние тесты, которые ломаются). Ветка **PF-2-3**,
worktree `.course-tools/work/pf23` (от main `3e6dafdc`), один коммит. Не push.

## Новые файлы

- `tests/p2_02_baseline.py` — `CANONICAL_TEACHER_NB_SHA256 = 41cd6a78…fb102`,
  `CANONICAL_NUMBERS_SHA256 = 587f8c36…e527e`, `CANONICAL_STUDENT_NB_SHA256 = 0b44d586…740c8`,
  `CANONICAL_TRUTH_SHA256 = 2b16333f…38f5`, `CANONICAL_SEED = 2038`, `SEED_FREE_START = 2040`.
  Сверено сборкой: 60 ячеек, 83 числа, сид 2038 — все sha совпали.
- `tests/test_P2_teacher.py` — 13 тестов: I1 (теория по месту: FORMULA_BLOCKS §8, `$` только в них,
  refs ровно указанные, ссылки ∈ refs.toml), I3 (числа реестра ↔ truth observed, 1e-6), I4 (5 шагов
  D1→L1→A1→K1→K2, типы, 60 ячеек), I5 (9 html-таблиц display_data + 1 фигура, checks ok), I6
  (rubrics.md: 6 секций, decide последняя, 4 аспекта), I7 (7 типизированных сегментов преамбулы,
  `_diff_props` с `from typing import Literal`), I8 (в solution нет OBS/KEY/truth/reviews), I9 (83
  ключа, 5 констант, 4 условия `[fmt]` как condition), I10 (needs ⊆ domain, context_blocks ⊆
  templates, lectures, билеты, allowed_constants), I11 (truth sha, requires srm_ok/base_rate, seed
  2038, reviews notebook_sha = teacher), I12 baseline-константы = сборке, I13 стоп-фразы;
  `test_seed_free_build_matches` — сборка с seed=2040 (seed_search.from=2040, truth.seed=manifest.seed).
- `tests/test_P2_stats.py` — S1–S8 на канонической сборке: S1 z (pooled SE0, SE1 интервал, erfc);
  S2 NI (upper = effect + z_{1−α}SE1, p_ni = 1−Φ, proven ⇔ upper≤δ; вред — отдельный односторонний
  z с pooled SE0 ≠ ni p); S3 SRM χ², p=erfc(√(χ²/2)); S4 MDE при фактическом объёме (формула,
  mde_vs_plan, вердикт, np_min ≥ 5, sample_size == n_plan); S5 Холм m=1; S6 правило решения
  (hold); S7 AOV (эффект = b−a, relative, SE>0, интервал накрывает 0); S8 дневной эффект
  = effect_primary · users_per_day (план data/plan.json), days_positive = 14.
- `tests/test_P2_case.py` — 8 тестов: NUMBERS_COUNT=83; requires (srm_ok, base_rate) и seed 2038;
  needs (10) закрыты domain entities; fmt домена (alpha f2, power f2, ni_margin pp3, srm_threshold p3);
  реестр 83 (5 констант, 9 condition); канонические числа и вердикт hold; case↔skeleton (id, schema/4,
  checks_mode, tools, extra_rubrics, lectures, tickets, hours); student-data = база без truth (8 ячеек).

## Правки соседних тестов (§10.4 — то, что поломали PF-2-1/PF-2-2)

- `tests/test_PF_common.py` — в `PF` добавлен `p2-checkout-ecom`: steps=("D1","L1","A1","K1","K2"),
  step_types=("design","data-prep","validate","estimate","present"), tools (7, порядок §4.0),
  extra_rubrics=("rubrics/decide.md",), numbers_count=83, student_sha=0b44d586…, truth_sha=2b16333f…,
  figure_count=1, **html_tables=15**, baseline="tests/p2_02_baseline.py". `test_i4_structure` — порядок
  tools принимает и действующие, и первые определения (PF-2-1).
- `tests/test_P1_10_kit.py` — `_block_src()` режет блок P1-09 по `TOOLS_PF21_MARKER` (иначе в
  «преамбулу П1» попадал блок П2 с легаси-докстрингами); `test_rubrics_md_extra` для П2 считает
  rubrics.md с extra_rubrics (как у П1).
- `tests/test_P1_10_teacher.py` — `test_i3_i11_p1_05_untouched`: убраны из «не тронутых» tools.py
  (PF-2-1) и reviews П2 (PF-2-2); `test_i6_rubrics_md`: П2 исключён из списка «без extra_rubrics» и из
  git-diff-списка skeletons.
- `tests/test_P1_05_kit.py` — `test_i11_p2_p7_build_matches_review_sha`: rubrics.md для П2 считается
  с extra_rubrics; sha reviews/p2-checkout-ecom@1.json = новой teacher-тетради.

## Прогоны

- `pytest tests/test_P2_stats.py tests/test_P2_case.py tests/test_P2_teacher.py -q` → **29 passed**.
- `pytest tests/test_PF_common.py -q -k p2` → **10 passed**; `pytest tests/test_PF_2_tools.py -q` → 4 passed.
- После правок соседей: `pytest tests/test_P1_10_kit.py tests/test_P1_10_teacher.py
  tests/test_P1_05_kit.py tests/test_PF_00_kit.py -q` → **58 passed**.
- Полный `pytest tests -q` — см. лог `pf23-full1.txt` (итог в сообщении).
- Предсуществующее (не трогал): `tests/test_P1_07_kit.py` — 5 failed на main `3e6dafdc` (и на нашей
  ветке): тесты ещё ждут K3 у П1 (P1-10 удалил K3); к PF-2 не относятся.

## Отклонения

1. **html_tables Expect = 15, а не 9.** В `test_PF_common.py` поле `html_tables` — это число `<table`
   в nbconvert-HTML (у П1 = 17). У П2 их 15 (9 display_data html-таблиц + таблицы в `<details>` и
   т.п.). 9 html-таблиц (display_data text/html) проверяет `test_P2_teacher.py::test_i5_artifacts`
   (html==9, png==1).
2. S4: обращение `sample_size` бисекцией не делал — проверено `T.sample_size(...) == n_plan` и
   формула MDE; S7: var(AOV) из сырых данных не пересчитывал (только truth/number-согласованность);
   S8: без пересчёта дневной таблицы из данных (только формулы/числа). Остальные S — по формулам.
3. test_P1_07_kit (5) — предсуществующие на main, не мои; в отчёте отмечено.
