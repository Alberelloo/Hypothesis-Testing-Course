# PF-4-3 — отчёт кодера (тесты П4 и baseline)

Спека `specs/P4-01.md` v1.0 §10.3 (+ §8.1, §8.2, §10.4-соседи). Ветка **PF-4-3**, worktree
`.course-tools/work/pf43` (от main `b20e68b0`), один коммит. Не push.

## Новые файлы

- `tests/p4_02_baseline.py` — `CANONICAL_TEACHER_NB_SHA256 = fb9b894e…750d`, `CANONICAL_NUMBERS_SHA256
  = e33eeb9a…da52`, `CANONICAL_STUDENT_NB_SHA256 = f37315a2…b5de`, `CANONICAL_TRUTH_SHA256 =
  7064dacf…f634`, `CANONICAL_SEED = 7300`, `SEED_FREE_START = 7301`, `SEED_FREE_ACCEPTED = 7303`.
  Сборка: 70 ячеек, 188 чисел, сид 7300 — sha совпали.
- `tests/test_P4_teacher.py` — 13 тестов: I1 (FORMULA_BLOCKS §8.1: 5 блоков с $, 11 ref id, refs ⊆
  refs.toml), I3 (n_a/n_b/share_b_hat/srm_pvalue ↔ truth; counts; вердикт rollout), I4 (5 шагов
  L1→D1→A1→K1→K2; 70 ячеек = 44 md + 26 code), I5 (19 display_data html + 1 png), I6 (6 рубрик,
  decide последняя), I7 (12 сегментов tools, gst_boundaries c Literal, Sequence), I8 (solution без
  OBS/KEY/truth/reviews), I9 (188 = output 171 / condition 11 / constant 6), I10 (needs ⊆ domain;
  context_blocks ⊆ templates; lectures 04/07/09/П2; tickets: lecture 09, practice p4-sequential,
  11 тем, 30 карточек p4-01…p4-30), I11 (truth sha, requires srm_ok/base_rate/guard_rate/effect_large,
  seed 7300, review sha), I12 baseline + `test_seed_free_build_matches` (from 7301 → принят 7303),
  I13 стоп-фразы.
- `tests/test_P4_stats.py` — S1–S10 на канонической сборке: S1 counts (rows 232032→231510, n_a+n_b=
  n_users), S2 план (sample_size==n_fixed 66374; окно 14 дней; 8 взглядов 7…14; n_max 84000),
  S3 границы (T.gst_boundaries на t=k/14: obf 2.7718→2.1504, pocock 2.157→2.4724; траты первых
  взглядов), S4 мощностью (0.8633 ≥ 0.8−3·0.00243; Pocock 0.8125; R 1.0657 ∈[1;1.6];
  n_gst_required = ceil(R·n_fixed); window_ok «окно вмещает запас»), S5 резерв (V_max по p_bar_max
  D1, c=7.936, τ=0.005363, msprt_z_max 3.035 > obf_b_last), S6 SRM (χ², p, 6 разрезов), S7 np_min
  311.9 ≥ 100, S8 A/A (fpr_peek 0.2092 > α+3·0.00436; fpr_gst 0.0452 в коридоре; fpr_msprt 0.0072),
  S9 оценка после остановки (coverage naive≤repeated≤cs; ratio >1; при MDE остановившихся больше),
  S10 факты (cross_day=stop_day=10, ni_day=7, harm_day=0, msprt_day=14, decision rollout,
  effect_stop 0.006334 > effect_at_nmax 0.006145, p_always_stop 0.095>α, вложенность интервалов,
  optimism_se 0.083, saving_share 0.2896, heterogeneity_p 0.1806>α, figure 1×2, дневной эффект).
- `tests/test_P4_case.py` — 9 тестов: NUMBERS_COUNT=188; requires (4) и seed 7300; needs ⊆ domain;
  fmt (alpha f2, power f2, ni_margin pp3, srm_threshold p3); реестр (171/11/6); канон (verdict
  rollout, stop_day 10); case↔skeleton (schema/4, tools 12, extra_rubrics, lectures, tickets,
  hours 3.0), params/data; [plan] min_days=7, decision_rule, metrics primary+guard; tickets↔лекция 09;
  student-данные = база без truth (8 ячеек).
- `tests/test_PF_common.py` — в `PF` добавлен `p4-sequential-ecom`: steps L1,D1,A1,K1,K2;
  step_types data-prep/design/validate/estimate/present; tools 12; extra_rubrics decide.md;
  numbers_count 188; student_sha f373…; truth_sha 7064…; figure_count 1; **html_tables=25**;
  baseline tests/p4_02_baseline.py.

## Правки соседних тестов (§10.4)

- `tests/test_P1_10_teacher.py` — `test_i3_i11_p1_05_untouched`: из «не тронутых» убран p4 (ревью
  обновлено PF-4-2) → список p5…p7; `test_i6_rubrics_md`: p4 исключён из «без extra_rubrics» и
  из git-diff списка skeletons → p5…p7.

## Прогоны (PYTHONUTF8=1)

- `pytest tests/test_P4_stats.py tests/test_P4_case.py tests/test_P4_teacher.py -q` → **32 passed**.
- `pytest tests/test_PF_common.py -q` → **40 passed** (P1–P4).
- `pytest tests/test_P1_10_teacher.py tests/test_P1_10_kit.py tests/test_P1_05_kit.py
  tests/test_PF_00_kit.py tests/test_PF_4_tools.py -q` → 68 passed, 2 failed (P1_10_teacher p4) →
  после правки `test_P1_10_teacher.py` → **20 passed**.
- Сборка: 70 ячеек, 188 чисел, сид 7300; sha совпали с baseline (teacher fb9b894e…, numbers
  e33eeb9a…, student f37315a2…, truth 7064dacf…). Seed-free: from=7301, принят 7303.

## Отклонения

1. **§8.2 S1: «n_a + n_b = n_users 168080» — фактически 167920** (84041 + 83879); numbers и truth
   согласны на 167920. В тесте — 167920 (похоже на опечатку в спеке).
2. **truth.counts.n_orders = 14135** — это счётчик ДО исключения; numbers.n_orders = 14126,
   n_orders_raw = 14135, orders_excluded = 9. Сравниваю truth с n_orders_raw, а у n_orders —
   тождество n_orders + orders_excluded = n_orders_raw; иначе I3 «counts точно» не сходится.
3. **Pocock-границы не «почти горизонтальны» в численном смысле**: max−min = 0.317 (2.157 → 2.474).
   В тесте порог < 0.4 (в спеке числа нет), плюс poc[-1] > obf[-1].
4. **V_max — по p_bar_max решения D1**: `(n_max_a·p_base + n_max_b·(p_base + mde_abs))/n_max`
   (p_base 0.08, mde_abs 0.006 → p_bar 0.083), а не по наблюдаемой объединённой доле; формула из
   §8.2 S5 сокращена, полная — в D1-решении.
5. **html_tables=25** в PF Expect (поле — число `<table` в nbconvert-HTML); 19 display_data
   html-таблиц проверяет `test_P4_teacher::test_i5_artifacts` (html==19, png==1).
6. **В [plan] кейса 2 метрики (primary, guard)**, а не 3 — тест проверяет роли.
7. Инварианты фигуры §5 (переисполнение K2) отдельным тестом не реализованы; остальные S1–S10 и
   факты §10.3 покрыты. Соседи §10.4 (ENV-тесты и пр.) не трогались — это PF-4-4.
