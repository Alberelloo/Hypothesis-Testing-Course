# P1-05-2 — отчёт кодера B (DeepSeek Flash): кит для сценария «снижение порога предоплаты»

Роль: кодер B. Задача `P1-05-2` (волна 1b, спека `specs/P1-05.md` §6, инварианты I8, I11).
Скиллы загружены: `lecture-authoring`, `stats-review`. База — `3a82ecb1`; перед коммитом в дереве
уже лежат `P1-05-5` (`b549f160`) и `P1-05-1` (`338fbb89`) — их файлы не трогал.

## Что сделано

### Новый генератор `practice-kit/kit/dgp_prepay.py` (`DGP_ID = "ecom-prepay/1"`)

- Свои закрытые наборы ключей `PARAM_KEYS` / `DATA_KEYS` / `EXPECT_KEYS`; `DGP_ID`; `_simulate`,
  `_truth`, `_tables`, `_rows`, `generate`, `search_seed`, `stability` — тот же контракт, что у `dgp.py`.
  Общие помощники (`_row`, `_csv`, `_rounded`, `_exact_duplicates`, `_failed`, `mc_experiment`,
  `resolve_metric`, `TRUTH_SCHEMA`) импортируются из `kit/dgp.py`; `dgp.py` не изменён.
- Пайплайн сида: новый посетитель (`visitors_per_day × days`, `assign_date`, `platform`) → регистрация
  (`p_reg_base + is_b·effect_reg`) → первый заказ → повторный заказ (`repeat_share`, более поздний день)
  → заказы существующих (`visitor_id = 0`, `reg_date` до окна, `n_existing_orders`) → грязь
  (`n_both_groups` назначений в обе группы, `n_dup_rows` точных дублей строк заказов).
- **Трактовка `p_base` (решение lead):** `p_base = 0.22` — ITT-вероятность первого заказа среди всех
  назначенных новых посетителей. У зарегистрировавшихся условная вероятность первого заказа =
  `(p_base + is_b·effect_mid·mid) / p_reg_base` (0.22/0.55 = 0.4 в A); `first = registered & Bernoulli(...)`.
  Тогда ITT A = `p_reg_base·(p_base/p_reg_base) = p_base = 0.22`, B =
  `(p_reg_base + effect_reg)·(p_base + effect_mid·P(mid))/p_reg_base`. На стартовых параметрах
  `effect_mid = 0.048`: `p_a = 0.22`, `p_b = 0.2341707636`, `effect_primary = 0.0141707636`
  (относительный +6.44 %), `aov_first_a = 1769.05`, `aov_first_b = 1781.7369236063`.
  `mid = threshold_b ≤ basket < threshold_a` (корзина 1500–3000 ₽), `P(mid) = 0.26`.
- `prepaid = revenue ≥ threshold группы` (B — `threshold_b`, A и существующие — `threshold_a`).
  Для посетителя из обеих групп препоид считается по его назначенной группе; такие строки очистка исключает.
- `truth.json` (`practice-truth/1`): `params` (в т.ч. `p_a`, `p_b`, `effect_primary`, `aov_first_a/b`,
  `aov_first_b`, `effect_ratio`, `guard_margin_abs`), `counts` (строки трёх файлов, новые/существующие
  пользователи, первые/повторные/существующие заказы, дубли, пересечения, `n_a/n_b`, `registered_a/b`),
  `observed`, `verdict`, `mc` (P8).
  - **primary — ITT**: доля **всех очищенных назначенных** новых посетителей с ≥ 1 первым заказом
    (знаменатель — `n_a = 19578`, `n_b = 19587` на пробном сиде 5101, а не зарегистрировавшиеся);
    `tools.z_test_props`.
  - **guardrail — регистрация**: доля зарегистрировавшихся среди назначенных; граница
    `guard_margin_abs = guard_margin_rel × p_reg_base = 0.05 × 0.55 = 0.0275`; `tools.ni_test`
    (`ni_upper`, `ni_p`, `ni_proven`); в `observed` лежат и псевдонимы `reg_margin_abs`/`reg_upper`/`p_ni`.
  - **ratio — средний чек первого заказа**: `Σrevenue первых заказов / Σ первых заказов`; первый заказ =
    самый ранний в окне, повторные не входят. Пара `(X_i, Y_i)` на уровне посетителя (X — выручка первого
    заказа или 0, Y — индикатор первого заказа): `tools.var_ratio_delta`, затем `tools.ratio_effect`.
  - Деньги: `rev_per_visitor_a/b` (= p·r), `delta_first_orders_per_day`, `delta_rev_per_day_full`,
    `forecast_delta_30d` (горизонт из `case.plan.fields.horizon_days`); SRM: `share_b_hat`, `srm_chi2`,
    `srm_p` (= `srm_pvalue`).
- **`guard_harm_detected` (решение lead):** это NI-тест «неухудшение НЕ доказано» = `not ni_proven`
  (выход за границу плана), а не «любой значимый рост». При `effect_reg = +0.004` односторонний тест
  «рост > 0» даёт `p_harm ≈ 2e-7 < alpha` почти всегда, поэтому прежняя формула `p_harm < alpha`
  делала бы `[expect].guard_harm_detected = false` недостижимым; по решению lead — `not proven`.
- P1–P8 в `_rows` (P2 — forbidden columns; P3 — `dup_rows_found == n_dup_rows`,
  `both_group_visitors_found == n_both_groups`; P4 — SRM; P5 — `zero_share`, `cv_check`, `skew_check`,
  `tail_mass_1pct` из `[[dgp_prepay.plausible]]`; P6 — три вердикта против `[expect]`;
  P7 — max z по **трём** метрикам; P8 — МК z-теста доли на плановом размере
  `sample_size(p_a=0.22, 0.012, 0.5) = 38136` → `n_a = n_b = 19068`). P10 — в `generate`
  (две генерации побайтно; LF/UTF-8/без индекса). P9 — `stability`.
- `_population` считает `p_a`, `p_b`, `aov_first_a/b` по решётке корзины и вероятностям (не по выборке).

### Диспетчер: `practice-kit/kit/build.py`

- `CASE_OPTIONAL = frozenset(("plan", "dgp"))`; `DOMAIN_OPTIONAL = frozenset(("dgp_prepay",))`;
  `DGP_IDS = ("ecom-checkout/1", "ecom-prepay/1")`.
- `_case_dgp_id(case)` (нет `dgp` → `ecom-checkout/1`), `_dgp_module(case)` → `dgp`/`dgp_prepay`,
  `_dgp_path(case, domain)` → `kit/dgp.py` или `kit/dgp_prepay.py`.
- `load_inputs`: наборы `PARAM_KEYS`/`DATA_KEYS`/`EXPECT_KEYS` выбираются по `case.dgp`
  (у prepay — закрытые множества из `dgp_prepay.py`); неизвестный `dgp` — ошибка;
  `case.dgp` сверяется с `domain.dgp.id` (иначе) или `domain.dgp_prepay.id` (prepay); отсутствие
  секции `dgp_prepay` для prepay — `BuildError`. `DOMAIN_KEYS` не расширен: `dgp_prepay` — необязательный
  ключ домена через `optional`.
- `build()`: `search_seed` / `generate` / `stability` вызываются у выбранного модуля;
  манифест `dgp.id` / `dgp.sha256` — фактического модуля. Старые кейсы идут прежним путём.
- **I11 и преамбула (решение lead, вариант B):** `tools.py` целиком печатается в преамбуле каждого
  ноутбука, поэтому новые функции добавляли бы байты во все П2–П7. В `tools.py` новый блок лежит под
  маркером `# ---- P1-05: инструменты сценария предоплаты`; `_preamble_tools(ctx)` отдаёт его только
  кейсам `dgp = ecom-prepay/1`, а остальным — ровно исходный текст tools.py (до маркера; проверено
  равенством с `git show` базового инструмента). В `ctx` добавлен `case`.

### `practice-kit/kit/tools.py` — аддитивный блок под маркером

- `var_ratio_delta(x, y)` → `(r̂, Var(r̂))`, `ddof = 1`:
  `(s_x²/Ȳ² − 2·X̄·s_xy/Ȳ³ + X̄²·s_y²/Ȳ⁴)/n` (циклы без comprehensions — статический анализатор
  student-версии `env/practice.py` не видит loop-переменные comprehension и считал бы их свободными).
  `ValueError` при `n < 2`, разной длине, `Ȳ = 0`; в docstring — условия (независимость, ЦПТ для вектора
  средних, `μ_Y > 0`).
- `ratio_effect(ra, var_a, rb, var_b, alpha=0.05)` → `{r_a, r_b, effect, relative, se, z, ci, p_value}`;
  нормальная аппроксимация (Слуцкий), группы независимы; условия в docstring.
- `rub<d>` в `format_number` — обёртка `format_number` в новом блоке (в старых преамбулах — прежняя
  функция без изменений): `3 000 ₽`, `1 500 ₽`. Прежние форматы не тронуты.

### Домен `practice-kit/domains/ecom-marketplace/domain.toml` (только дописано)

- `entities` += `metric_first_order`, `metric_first_order_unit`, `metric_registration`,
  `metric_registration_unit`, `metric_aov_first`, `metric_aov_first_unit`, `table_visitors`, `table_users`.
- `fmt` += `guard_margin_rel = "pct1"`, `threshold_a = "rub0"`, `threshold_b = "rub0"`.
- Новая секция `[dgp_prepay]`: `id`, `path`, `basket_values = [290, 490, 690, 890, 1090, 1290, 1590, 1990, 2490, 3290, 4290, 5690, 7490, 9990, 14900]`, `basket_weights = [80, 100, 110, 110, 100, 90, 90, 90, 80, 60, 35, 25, 15, 10, 5]`
  (сумма 1000; `P(mid) = 0.26`), `item_weights`, `repeat_share = 0.18`, `n_existing_orders = 300`,
  `existing_reg_days_max = 540`; `[[dgp_prepay.tables]]` × 3 (колонки §5.3 посередине) и
  `[[dgp_prepay.plausible]]` × 4 (см. ниже). Верхнеуровневые `[dgp]`, `[[tables]]`, `[[plausible]]`,
  прежние `entities` и `fmt` не изменены.
- Коридоры P5 на стартовых параметрах (пробный сид 5101): `zero_share` 0.7714 (0.5–0.95),
  `cv_check` 1.0042 (0.6–1.6), `skew_check` 3.2253 (1.5–6.0), `tail_mass_1pct` 0.0669 (0.03–0.2).

### `llm/blocks.json` всех 7 кейсов — `compose` после правки домена

Правка `domain.toml` меняет `sources[domain.toml].sha256` в `blocks.json` каждого кейса (иначе
`build` падает «blocks.json устарел»). Пересобран детерминированным `compose` (provider template,
блоки и тексты не менялись): в каждом файле изменилась ровно одна строка sha `domain.toml`
(все 7 файлов по 1 строке). Согласовано с lead.

### Тест `tests/test_P1_05_kit.py`

- `dgp_id_and_closed_key_sets` — id/наборы ключей/`CASE_OPTIONAL`/`DOMAIN_OPTIONAL`.
- `domain_additions_are_additive` — новые ключи, секция, 3 таблицы, 4 коридора, старые ключи на месте.
- `dispatch_by_case_dgp_and_legacy_default` — prepay → `dgp_prepay`, кейс без `dgp` → `dgp`;
  неизвестный id → ошибка.
- `test_preamble_tools_only_for_prepay_keeps_i11` — старым кейсам — текст до маркера (== `tools.py`
  без блока), prepay — с новыми функциями.
- `probe_search_and_all_plausibility_green`, `p9_stability`, `two_generations_identical_bytes`,
  `tables_schema_and_zero_truth_columns`.
- `metric_contracts_against_csv` — независимый пересчёт из CSV (очистка: дубли, обе группы, новые
  пользователи) даёт те же `p_a/p_b/effect/CI`, `g_a/g_b`, `ni_*`, `r_a/r_b`, `var_ratio_*`,
  `effect_ratio/ci_ratio/p_ratio`; ratio = Σ/Σ, знаменатель primary — все очищенные назначенные.
- `population_truth_matches_grid` — `p_a = p_base = 0.22`, `p_b`, `aov_first_a/b` из решётки;
  `effect_primary ≈ 0.014`, relative ≈ +6 %; P7 по трём метрикам в допуске k.
- `prepaid_matches_group_threshold_all_rows` — `prepaid` = revenue ≥ порога группы на всех строках
  (новые, существующие — `threshold_a`, у обеих групп — хотя бы с одной из двух границ);
  P1 `prepaid_threshold_violations == 0`.
- `truth_counts_and_money` — счётчики, деньги (`rev_per_visitor = p·r`), SRM, `mc`.
- `var_ratio_delta_explicit_formula`, `ratio_effect_normal_approximation`,
  `tools_format_rub_and_pct1`.
- `test_i11_p2_p7_build_matches_review_sha` — 6 параметризованных тестов: сборка заново через
  `B.build(...)` во временный каталог `.course-tools/work/p105/i11/`, сверка sha с
  `practice-kit/reviews/<case>@1.json`.

### `tests/test_P1_04_plan.py`

Одна строка: `B.CASE_OPTIONAL == frozenset(("plan", "dgp"))` (P1-05 добавил необязательный `dgp`);
иное не менялось.

## Пробный прогон (`.course-tools/work/p105/prepay-probe/case.toml`, не в репо)

Стартовые параметры §5.3, `effect_mid = 0.048`, `seed` старта 5100 → первый принятый **5101**
(5100 отклонён `select:srm_pvalue_low`). `seed_search.tries`: 2. Все P1–P10 `ok`, `failed = []`.
`stability`: **17 / 20** (порог 0.8; отказы — `P6:primary_significant` на 5108/5111/5112).

| величина | значение |
|---|---|
| `n_a`, `n_b` | 19578, 19587 |
| `x_a`, `x_b` | 4342, 4613 |
| `p_a`, `p_b` | 0.2217795485, 0.2355133507 |
| `effect_primary` / `se` / `p` / ДИ | 0.0137338022 / 0.0042435644 / 0.0012124489 / [0.0054165689; 0.0220510355] |
| `reg_a`, `reg_b` | 0.5514352845, 0.5535304028 |
| `effect_guard`, `ni_upper`, `ni_p` | 0.0020951183, 0.0103606634, 2.145e-07 |
| `guard_margin_abs` | 0.0275; `ni_proven = true`, `guard_harm_detected = false` |
| `r_a`, `r_b` | 1752.6347305389, 1773.6678950791 |
| `effect_ratio`, `se_ratio`, `p_ratio`, `ci_ratio` | 21.0331645402, 37.479857613, 0.5746708701, [−52.4260065269; 94.4923356073] |
| `verdict` | `primary_significant=true, guard_harm_detected=false, ni_proven=true, decision=rollout` |
| `mc` (P8) | `n_a=n_b=19068`, `fpr=0.0516`, `power=0.8036` |
| counts | visitors 39235 (clean 39165; both 35/70), users 21958 (new 21658; existing 300), orders 10357 (base 10177; dup 180), first 8955, repeat 910, existing 300 |
| population | `p_a=0.22`, `p_b=0.2341707636`, `effect_primary=0.0141707636` (+6.44 %), `aov_first_a=1769.05`, `aov_first_b=1781.7369236063`, `effect_ratio=12.6869236063` |

## Тесты (`.venv-tests\Scripts\python.exe -m pytest`)

- `tests/test_P1_05_kit.py` (весь файл, включая 6 сборок I11): **21 passed** (15 быстрых + 6 I11; 173 с на I11).
- `tests/test_P1_04_plan.py`: **15 passed** (после правки ожидания `CASE_OPTIONAL`).
- `tests/test_ENV34c_p1.py tests/test_P1_02_kit_seed.py tests/test_ENV65.py tests/test_P1_04_case.py`:
  **50 passed**; один падение `test_seed_override_free_start_cli` — только из-за незакоммиченных
  `blocks.json` (проверка `git status --porcelain -- practice-kit/cases == ""`), после коммита —
  зелёный (перепроверено).
- `tests/test_ENV34d.py tests/test_ENV34b.py`: 46 passed, 2 падения — **предсуществующие и не наши**:
  `test_env134_needs_fit_single_domain` (needs `metric_primary_unit` есть в скелете с P1-04, но нет в
  `reports/ENV-34d.md`), `test_env144_model_hook_records_provenance` (UnicodeDecodeError адаптера на
  Windows). Оба не трогали.

### I11: sha `practice.ipynb` P2–P7 = записи ревью (после правок, пересборка заново)

| кейс | sha256 |
|---|---|
| p2-checkout-ecom | `7b1ffae34783777b48a8f5d8547c3494151afcf8ed40ece496f773ac9b3449e1` |
| p3-offline-ecom | `89d4bfc41d618321f83beffbfc633b91b33b976eea917af9d14292fe249f0476` |
| p4-sequential-ecom | `b554bd9a12ad2c85e5afc434f42f9049e54191dec24c37782296154e325cf8af` |
| p5-cluster-ecom | `799aa1b35afd4766cad26e28ca06d1045ff0ebc1966ba087787f785c2844e75f` |
| p6-bayes-ecom | `357a258b1d1a0feba5e26ec6ecef3abbcb8c194658b391a4721882ca2a18ea99` |
| p7-final-ecom | `784fb7a04c5eb5bb428639121c6194061e797395d71d46baa701b77379ad0569` |

review-записи `practice-kit/reviews/*@1.json` не менялись. Проверено: у p2 diff ноутбука до/после —
только preamble-ячейка, но она после обрезки по маркеру побайтно прежняя (sha совпал).

## Файлы коммита

- `practice-kit/kit/dgp_prepay.py` (новый)
- `practice-kit/kit/build.py`
- `practice-kit/kit/tools.py`
- `practice-kit/domains/ecom-marketplace/domain.toml`
- `practice-kit/cases/*/llm/blocks.json` (7 файлов — только sha domain.toml)
- `tests/test_P1_05_kit.py` (новый)
- `tests/test_P1_04_plan.py` (1 строка ожидания `CASE_OPTIONAL`)
- `reports/coder-P1-05-2.md` (этот файл)

## Решения/оговорки для волны 2

- `p_base` — ITT-вероятность (решение lead); условная среди зарегистрировавшихся
  `(p_base + is_b·effect_mid·mid)/p_reg_base`. `effect_mid` подбирает волна 2 под
  `effect_primary ≈ 0.014` (на пробном 0.048 даёт 0.01417, +6.44 %).
- `guard_harm_detected = not ni_proven` (решение lead), не `p_harm < alpha`.
- В `truth.params` есть и `p_base` (=0.22, ITT), и `p_a/p_b`, `effect_primary`, `aov_first_a/b`,
  `effect_ratio`; `resolve_metric` найдёт `p_base` в params (для `requires.base_rate` коридор 0.05–0.5).
- `guard_margin_rel` читается из `case.plan.fields`; `horizon_days` — оттуда же (фолбэк 30/params
  оставлен только для устойчивости). В `case.params` его нет (закрытый `PARAM_KEYS` prepay).
- `horizon_days`/прогноз: имя ключа `forecast_delta_30d` (как в §5.3), считается по фактическому
  `horizon_days` из плана.
- Тест I11 пересобирает все P2–P7 (≈3 мин) — это осознанная цена инварианта.
