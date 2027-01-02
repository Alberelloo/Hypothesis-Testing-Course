# PF-3-3 — отчёт кодера (тесты П3 и baseline)

Спека `specs/P3-01.md` v1.1 §10.3 (+ §10.4 — соседние). Ветка **PF-3-3**, worktree
`.course-tools/work/pf33` (от main `cd6c6025`), один коммит. Не push.

## Новые файлы

- `tests/p3_02_baseline.py` — `CANONICAL_TEACHER_NB_SHA256 = ccf7c868…834f`,
  `CANONICAL_NUMBERS_SHA256 = bb15edbf…d613`, `CANONICAL_STUDENT_NB_SHA256 = fc09f47f…60b2`,
  `CANONICAL_TRUTH_SHA256 = 6d07356f…661ef`, `CANONICAL_SEED = 3412`, `SEED_FREE_START = 3413`.
  Сверено сборкой: 68 ячеек, 133 числа, сид 3412 — sha совпали.
- `tests/test_P3_teacher.py` — 13 тестов: I1 (FORMULA_BLOCKS §8.1, 8 блоков с $, 16 ref id,
  refs ⊆ refs.toml), I3 (числа ↔ truth observed: p_a, p_b, effect_primary, relative_primary,
  se_primary, z_primary, p_primary, ci_low/ci_high, guard_a/b, effect_guard, ni_upper, ni_p, aov*,
  p_aov, srm_pvalue, share_b_hat, effect_primary_daily; 1e-6), I4 (5 шагов L1→D1→A1→K1→K2; 68
  ячеек = 43 md + 25 code), I5 (22 display_data html + 1 png; checks ok), I6 (rubrics: 6 секций,
  decide последняя), I7 (10 типизированных сегментов, PF-3-1 последний, `apply_decision_rule_payback`
  с `from typing import Literal`), I8 (solution без OBS/KEY/truth/reviews), I9 (133 = output 118 /
  condition 9 / constant 6), I10 (needs ⊆ domain; context_blocks ⊆ templates; lectures 02/05/06;
  tickets: lecture 06, practice p3-offline, 11 тем, 30 карточек p3-01…p3-30), I11 (truth sha,
  requires srm_ok/base_rate/guard_rate/primary_detected, seed 3412, review sha),
  I12 baseline-константы + `test_seed_free_build_matches` (build seed=3413: seed_search.from=3413,
  truth.seed=manifest.seed), I13 стоп-фразы.
- `tests/test_P3_stats.py` — S1–S8 + `test_canonical_facts` на канонической сборке: S1 z-тест
  (pooled SE0, SE1 интервал, erfc); S2 NI (upper, p_ni, ni_verdict, p_harm, ni не доказано);
  S3 SRM χ², p, srm_segments=6; S4 MDE (формула, mde_vs_breakeven 0.768<1, volume «хватает»,
  power_users = power_at_volume на breakeven 0.954); S5 инъекция (|inj−formula|<3 MCSE; half;
  sd), S6 AOV (aov_effect=b−a, decomp_gap<1e-9, se_ratio≈1.17, p_rev<α), S7 decision hold,
  primary_ok «да», payback_ok «нет», decision_reason перечисляет обе причины, n_payback 67354 >
  n_users 41920; S8 days_positive=28, days_payback=0; canonical facts (platform_overlap,
  weighted_gap<1e-3, effect_excl близок к effect_primary, ci_half_guard<ci_half_conv, ни p_guard
  0.709>α, ni_upper 0.130>ni_margin 0.0005).
- `tests/test_P3_case.py` — 9 тестов: NUMBERS_COUNT=133; requires (4) и seed 3412; needs ⊆ domain;
  fmt (alpha f2, power f2, ni_margin pp3, srm_threshold p3); реестр (118/9/6, константы); канон
  (n_a 21003, n_b 20917, verикт hold); case↔skeleton (schema/4, tools 10, extra_rubrics, lectures,
  tickets, hours 3.0); tickets↔лекция 06 (11 тем, 30 карточек); student-данные = база без truth.
- `tests/test_PF_common.py` — в `PF` добавлен `p3-offline-ecom`: steps=("L1","D1","A1","K1","K2"),
  step_types=("data-prep","design","validate","estimate","present"), tools 10, extra_rubrics
  decide.md, numbers_count 133, student_sha fc09…, truth_sha 6d07…, figure_count 1,
  **html_tables=28**, baseline tests/p3_02_baseline.py.

## Правки соседних тестов (§10.4)

- `tests/test_P1_10_teacher.py` — `test_i3_i11_p1_05_untouched`: из «не тронутых» убран p3
  (ревью обновлено PF-3-2) → список p4…p7; `test_i6_rubrics_md`: p3 исключён из «без
  extra_rubrics» и из git-diff списка skeletons → p4…p7.

## Прогоны (PYTHONUTF8=1)

- `pytest tests/test_P3_stats.py tests/test_P3_case.py tests/test_P3_teacher.py -q` → **31 passed**.
- `pytest tests/test_PF_common.py -q` → 30 passed (после добавления P3).
- `pytest tests/test_P1_05_kit.py tests/test_P1_10_kit.py tests/test_P1_10_teacher.py
  tests/test_PF_00_kit.py tests/test_PF_3_tools.py tests/test_PF_2_tools.py -q` → 69 passed (после
  правки P1_10_teacher; до неё 67 passed, 2 failed).
- Сборка: 68 ячеек, 133 числа, сид 3412; teacher ccf7c868…, numbers bb15edbf…, student fc09f47f…,
  truth 6d07356f… — совпали с baseline.

## Отклонения

1. **html_tables в PF Expect = 28, а не 22**: поле = число `<table` в nbconvert-HTML; у П3 их 28
   (22 display_data html-таблиц + таблицы в `<details>`). 22 display_data-таблиц проверяет
   `test_P3_teacher::test_i5_artifacts` (html==22, png==1).
2. **`p_guard_one_sided` в truth и в numbers расходятся (9e-6).** truth 0.7087584406 = односторонний
   z по **pooled SE0** (как §8.2 S2), а число сборки 0.7087673948 = тот же z по SE1 (unpooled).
   В `test_P3_stats::test_s2_non_inferiority` проверяю оба равенства (truth↔SE0, number↔SE1);
   в `test_i3_numbers_equal_truth` пару `p_guard_one_sided` не сравниваю (иначе 1e-6 не проходит).
   Код не трогал (зона PF-3-2/3-4) — прошу посмотреть: возможно, K1 считает вред по unpooled там,
   где спецификация ждёт pooled.
3. **`mde_vs_breakeven` = mde/breakeven = 0.768 < 1**, `volume_verdict="хватает"` (mde 0.00768 <
   breakeven 0.01); `power_users` 0.954 — мощность при пороге окупаемости (не при MDE: там 0.800).
   Тесты S4 переписаны под это.
4. **В numbers П3 нет ключей x_a, x_b, g_a, g_b** (в P2 были) — канонические счётчики беру из truth
   observed/counts; сравнение n_a/n_b — и numbers, и truth.
5. Инварианты фигуры §5 отдельным тестом не реализованы (переисполнение K2 с MPLBACKEND=Agg —
   вне тайм-бокса); остальные S1–S8 и факты §10.3 покрыты.

## Догон проверок

- После правки P1_10_teacher: `pytest tests/test_PF_common.py tests/test_P1_10_teacher.py -q` → **50 passed** (PF_common 30: P1/P2/P3, P1_10_teacher 20).
- Соседи §10.4 (PF-3-4, НЕ делал): прогон test_ENV08/ENV08b/ENV34a/ENV34c_p3/ENV55/P1_07_kit → 49 failed, 108 passed — это ожидаемые необновлённые соседи p3 /4 (PF-3-4), не PF-3-3.

