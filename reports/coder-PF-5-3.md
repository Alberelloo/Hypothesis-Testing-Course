# PF-5-3 — отчёт кодера (тесты П5 и baseline)

Спека `specs/P5-01.md` v1.0 §10.3 (+ §8.1, §8.2). Ветка **PF-5-3**, worktree
`.course-tools/work/pf53` (от main `bde4dcfe`), один коммит. Не push.

## Новые файлы

- `tests/p5_01_baseline.py` — `CANONICAL_TEACHER_NB_SHA256 = 3948a750…7484`, `CANONICAL_NUMBERS_SHA256
  = 12c91898…bd70`, `CANONICAL_STUDENT_NB_SHA256 = f95fc363…9ae4`, `CANONICAL_TRUTH_SHA256 =
  df1f4cc1…bdcf`, `CANONICAL_SEED = 1393`, `SEED_FREE_START = 1395`. Сборка: 53 ячейки, 153 числа,
  сид 1393 — sha совпали.
- `tests/test_P5_teacher.py` — 13 тестов: I1 (FORMULA_BLOCKS §8.1: 8 блоков с $, 12 ref id, refs ⊆
  refs.toml; всего 35), I3 (aov_a/b, ni_p, ni_upper, share_b_hat, srm_pvalue ↔ truth 1e-9; counts;
  n_final/x_final = truth; decision hold), I4 (4 шага D1→A1→K1→K2; 53 ячейки: 34 md, 19 code),
  I5 (13 display_data html, 1 png, 13 stream, checks ok), I6 (5 рубрик, decide последняя), I7
  (28 сегментов tools; mc_samples с import random; sample_size с Literal…Sequence), I8 (solution
  без OBS/KEY/truth/reviews), I9 (153 = output 130 / condition 20 / constant 3), I10 (needs ⊆
  domain; context_blocks ⊆ templates; lectures 13; tickets: lecture 13, practice p5-bayes, 11 тем,
  30 карточек p5-01…p5-30), I11 (truth sha; requires srm_ok/base_rate; seed 1393; review sha;
  truth.case = p5-bayes-ecom), I12 baseline + seed-free (`from=1395`, truth.seed=manifest.seed),
  I13 стоп-фразы.
- `tests/test_P5_stats.py` — S1–S9 + `test_canonical_facts`: S1 eps_theta = eps_rub/(value·users_per_day·
  horizon), eps_theta/mde<1, decision_day=14, early_day=1, вес приора убывает; S2 counts 77694→
  77394→77170, n_a 27971+n_b 27949; S3 SRM-χ²/erfc, срезы; S4 p_gt_sum/порог квадратуры, якоря,
  P(B>A) > 1/2; S5 MCSE = √(p(1−p)/S) по p_mc, ≤4 MCSE, max_mc_dev≤4, mc_draws 250000 ≥ needed; S6
  потери (loss_ratio_early 14.5>1, final<1, max_ratio 0.039), same_decision, colleague rule; S7
  апостериоры (сужение CI, сдвиг приором); S8 ni_upper>ni_margin, ni_verdict «не доказано»,
  value_same «да», 1−p_one≈p_flat, gap strong>flat, decision hold; S9 overlap early .294>final
  .027, overlap_narrowing = отношение, density_grid_points 1201; canonical facts §10.3.
- `tests/test_P5_case.py` — 9 тестов: NUMBERS_COUNT=153 (130/20/3); requires (2) и seed 1393;
  needs ⊆ domain; fmt; [plan]: mc_draws 250000, mc_seed 13, mc_se_target .001, eps_rub 5000,
  value_per_order 1500, early_day 1, colleague_threshold .9, приоры, decision_rule; case↔skeleton
  (schema/4, tools 28, extra_rubrics, lectures ["13"], tickets, hours 1.5); билеты ↔ лекция 13
  (11 тем, 30 карточек p5-01…p5-30); student-данные = база без truth (8 ячеек).
- `tests/test_PF_common.py` — в `PF` добавлен `p5-bayes-ecom`: steps D1,A1,K1,K2; step_types
  design/validate/estimate/present; tools 28; extra_rubrics decide.md; numbers_count 153;
  student_sha f95f…; truth_sha df1f…; figure_count 1; **html_tables=18**; baseline
  tests/p5_01_baseline.py; **stream_outputs=13** (новое поле `Expect`).

## Правки соседних тестов (§10.3)

- `tests/test_P1_05_kit.py` — `P27`: `"p6-bayes-ecom"` → `"p5-bayes-ecom"` (та же позиция).
  I11 для P5 после этого зелёный.
- `tests/test_P1_10_teacher.py` — `test_i3_i11_p1_05_untouched`: ревью p6-bayes-ecom → p5-bayes-ecom
  и убрано из «не тронутых» (список теперь p5-cluster-ecom, p7-final-ecom); `test_i6_rubrics_md`:
  p6-bayes → p5-bayes и убран из «без extra_rubrics» и git-diff списка skeletons (остались
  p5-cluster, p7-final).
- refs-счётчики `len(refs) == 35` в P1_10/P2/P3/P4_teacher уже были 35 в main (PF-5-2) — не трогал.

## Прогоны (PYTHONUTF8=1)

- `pytest tests/test_P5_stats.py tests/test_P5_case.py tests/test_P5_teacher.py -q` → **32 passed**.
- `pytest tests/test_PF_common.py -q` → **50 passed** (P1–P5).
- `pytest tests/test_P1_05_kit.py tests/test_P1_10_teacher.py tests/test_ENV34d.py
  tests/test_P1_10_kit.py -q` → 75 passed, 9 failed до правок; после правок P1_10_teacher:
  `test_P5_stats + test_P5_case + test_P5_teacher + test_P1_10_teacher` → **52 passed**.
- Сборка: 53 ячейки, 153 числа, сид 1393; sha совпали с baseline; seed-free from=1395.

## Отклонения

1. **`test_PF_common.py`: новое поле `Expect.stream_outputs` (default 0)** и `test_i11` проверяет
   `len(out_pre) == exp.stream_outputs` вместо «0 output <pre>». У П5 по §8.1 I5 — 13 print-выводов
   эталонов (stream), generic-тест считал их ошибкой; P5.stream_outputs=13, у остальных 0.
2. **html_tables=18** в PF Expect (nbconvert <table>), 13 display_data html-таблиц проверяет
   `test_P5_teacher::test_i5_artifacts` (html==13, png==1, stream==13).
3. **`test_ENV34d.py` — 7 failed** (П2 V1-шаг, П3, П4, П6, base fe30963 для П5/П6, needs metric_aov_first):
   это не §10.3; связано с переписанными migration-реестрами после PF-2..PF-5-2 — оставлено
   PF-5-4/соседям. Не трогал.
4. Статистические подгонки под канон: mcse_early_flat считается от p_mc_early_flat (0.932128), а не
   от точной p_early_flat; overlap_narrowing — отношение early/final (10.826), не строка.
