# P1-05-3 — отчёт кодера B (DeepSeek Flash): кейс «снижение порога предоплаты для новых пользователей»

Роль: кодер B. Задача `P1-05-3` (волна 2, спека `specs/P1-05.md` §4–§5, инварианты I5–I7, I9–I12).
Скиллы загружены: `lecture-authoring`, `stats-review`, `visual-design`.
База — `a34994f3`; волна 1b `90e6df4c` (кит) уже в дереве.

## Что сделано

### `case.toml` (p1-clt-delta-ecom)

- `title` = «Практика 1: снижение порога предоплаты для новых пользователей», `dgp = "ecom-prepay/1"`,
  `seed = 5100` (старт поиска; принятый сид — **5101**), домен/каркас без изменений.
- `brief` — каноническая легенда заказчика + только нейтральные факты: пороги **словами** («от трёх
  тысяч рублей» / «от полутора тысяч рублей» — числа только в `plan.json`, решение lead), заказы
  дешевле порога оплачиваются при получении, предоплата берётся со стоимости заказа, рандомизация —
  новый посетитель в момент первого захода, изменение затрагивает состав заказов и процесс обработки.
  «+5 %» из легенды заменено словами «на пять процентов» (решение lead: ENV-143 не пропускает
  числовой токен в I; `allowed_constants` остался `["0.001","0.05","0.95","1","2"]`).
- `[context]` — нейтральные факты (история, изменение, владелец, риск, единицы, ветки решения), без
  запрещённых слов и без придуманных механизмов.
- `[plan]` — три метрики: `primary` = `metric_first_order` (share), `guardrail` = `metric_registration`
  (share), `secondary` = `metric_aov_first` (ratio); `show` — alpha, power, share_b, srm_threshold,
  visitors_per_day, days, start_date, threshold_a, threshold_b; `fields` — horizon_days 30,
  mde_abs_plan 0.012, guard_margin_rel 0.05, guard_margin_abs 0.0275; `decision_rule` — выкатка при
  двустороннем p-value основной метрики ниже alpha и нижней границе выше нуля **плюс** неухудшение
  по guardrail (верхняя граница одностороннего интервала не выше границы плана); ratio — справочно;
  иначе hold. `srm_rule` как в P1-04.
- `[params]` (ровно `dgp_prepay.PARAM_KEYS`): `p_base=0.22` (ITT), `effect_mid=0.048`,
  `p_reg_base=0.55`, `effect_reg=0.004`, `share_b=.5`, `alpha=.05`, `power=.8`, `mde_abs=.012`,
  `srm_threshold=.001`, `threshold_a=3000`, `threshold_b=1500`, `n_dup_rows=180`,
  `n_both_groups=35`, `mobile_share=.55`; `[data]` — visitors_per_day 2800, days 14,
  start_date 2026-09-07; `[expect]` — primary_significant=true, guard_harm_detected=false,
  ni_proven=true.

### Каркас `p1-clt-delta` (schema /4, id/lectures/hours/ticket_* не менялись)

- `needs` — новые ключи домена: `unit`, `group`, `order`, `metric_first_order(+_unit)`,
  `metric_registration(+_unit)`, `metric_aov_first(+_unit)`, `table_visitors`, `table_users`,
  `table_orders`; `allowed_constants` прежний; `lectures`/`hours`/`ticket_lecture`/`ticket_order` —
  как было; `tickets.toml` и `assessment.md` не тронуты.
- `title` каркаса = «Практика 1: снижение порога предоплаты для новых пользователей»; заголовки
  блоков/шагов переписаны под новый сюжет; `machine_checks` — новые имена.
- Тексты (все переписаны):
  - `I.md` — заголовок + `{{case.brief}}` + «Что нужно команде»;
  - `DATA.md` — три файла + `plan.json`: зернистость, все колонки/ключи, окно теста, пороги
    (`threshold_a`/`threshold_b` названы, значения — в `plan.json`); **без подсказок** о грязи;
  - `TASK.md` — ровно пять вопросов product-менеджера §5.6 (без методов, без «SRM/MDE/дублей»);
  - `CRIT.md` — четыре аспекта plain language (имена = колонки рубрик);
  - `T-props.md` — только входы/выходы функций (`z_test_props`, `ni_test`, `sample_size`,
    `var_ratio_delta`, `ratio_effect`, `apply_decision_rule`, `format_number`), без теории;
  - `M-delta.md` — карточка-навигатор (3 строки таблицы лекции + ссылки; пара `(X_i, Y_i)` —
    выручка первого заказа и признак первого заказа);
  - `L1/A1/K1/K2/K3.md` — вопрос шага, что на входе, что сделать, артефакт, проверки.
- Рубрики `rubrics/{data-prep,validate,estimate,present,decide}.md` — 4 аспекта × 3 уровня, язык
  «что видно в ноутбуке», «Не достигнут» с типичной ошибкой и почему она привлекательна; без чисел
  (проверено `number_tokens`: 0 токенов).
- Teacher-тексты без пересказа теории: нет `\nabla`, `\Sigma`, `O_p`, «Слуцкого»; ссылки в формате
  «лекция 02, ячейка `<id>`, раздел «<название>»» (проверяется `test_P1_05_teacher.py` по ноутбукам 02).

### Решения и проверки

- `solution/L1.py` — очистка: точные дубли заказов; посетители из обеих групп исключаются целиком
  вместе с пользователями и заказами; население — назначенные новые посетители (registered:
  `visitor_id > 0` и `reg_date` в окне; существующие — `visitor_id = 0` и `reg_date` до окна); первый
  заказ = самый ранний (`order_date`, tie — `order_id`); повторные/существующие — в счётчики;
  `prepaid` сверен с порогом группы (B — `threshold_b`, A и существующие — `threshold_a`).
  `NUMBERS` (16): `visitors_raw, both_group_visitors, visitors_clean, n_a, n_b, users_raw, users_new,
  users_existing, orders_raw, dup_rows, orders_after_dups, orders_clean, first_orders, repeat_orders,
  existing_orders, prepaid_mismatches`.
- `solution/A1.py` — SRM (`srm_chi2`, `share_b_hat`, `srm_p`), MDE основной ITT-доли
  (`p_a_hat, p_pool, mde_share_abs, mde_share_rel, mde_abs_plan, n_min_share, volume_share`), MDE
  отношения (`r_a, se_ratio_a, r_b, se_ratio_b, mde_ratio_abs, mde_ratio_rel, mde_ratio_vs_effect`),
  граница guardrail в п.п. (`reg_margin_abs`). `var_ratio_delta` из кита.
- `solution/K1.py` — основная доля: `z_test_props` (ITT, знаменатель — все очищенные назначенные);
  guardrail: `ni_test` против `reg_margin_abs`; средний чек первого заказа: `ratio_effect` по паре
  (выручка первого заказа, признак первого заказа) на уровне посетителя; строка решения
  `apply_decision_rule`; `aov_vs_zero`. `NUMBERS`: 25 ключей (`conv_*`, `reg_*`, `aov_*`, `decision`,
  `aov_vs_zero`); `reg_margin_abs` и `r_a/r_b/se_ratio_*` не дублируются (они в A1).
- `solution/K2.py` — сводная таблица по трём метрикам и фигура 1 × 3 (точка-интервал по группам),
  SVG на `currentColor` (обе темы), без сетевых/тяжёлых зависимостей. `NUMBERS`: `table_rows,
  panels, ci_half_share, ci_half_reg, ci_half_ratio`.
- `solution/K3.py` — записка markdown из пяти разделов §5.7: «Решение», «Что это значит для
  продукта», «Деньги», «Риски и условия», «Следующий шаг»; без «p-value»; выручка на посетителя =
  конверсия × средний чек; `delta_first_orders_per_day`, `delta_rev_per_day_full`,
  `forecast_delta_30d`, `forecast_first_orders_30d`, `next_step` по `decision`. `NUMBERS`: 10.
- `check/*.py` — новые контракты: L1 `counts_consistent, one_row_per_visitor, orders_match_log,
  prepaid_matches_threshold`; A1 `srm_ok, three_metrics_fixed, mde_share_consistent,
  mde_ratio_consistent, guard_margin_consistent`; K1 `counts_match_key, primary_matches_key,
  guardrail_matches_key, ratio_matches_key, decision_matches_key`; K2 `table_matches_key,
  figure_three_panels, ci_drawn`; K3 `report_sections, decision_consistent,
  business_numbers_consistent`. Все сверяют с `data/truth.json`, пересчитывают из CSV/переменных,
  проверка ratio — обе формы дисперсии (`closed` и `Var(X−r̂Y)/(n·Ȳ²)`).
- `llm/templates.toml` → `compose` → `llm/blocks.json`: 11 блоков; все не-константные ключи
  реестра использованы через `{{n.*}}`; строки-выводы (`volume_share`, `mde_ratio_vs_effect`,
  `aov_vs_zero`, `decision`, `next_step`) — вычисляемые, без ветвления по `[expect]`.

### Реестр чисел: 85 = 16 (L1) + 18 (A1) + 25 (K1) + 5 (K2) + 10 (K3) + 3 условия плана
(`alpha`, `power`, `srm_threshold`) + ... план-условия: `guard_margin_rel`, `threshold_a`,
`threshold_b` + 5 allowed-констант. Каждый ключ назван в `templates.toml` или `text/*.md`.

### Калибровка

- `effect_mid = 0.048` → популяционный ITT-эффект `0.0141708` (относительный +6.44 %), ITT-база
  A `0.22`; `sample_size(0.22, 0.012, 0.5) = 38136`; на каноническом сиде `n_min_share = 39153` при
  фактическом `39165` → `volume_share = «хватает»`.
- Старт `5100`: 5100 отклонён (`select:srm_pvalue_low`), принят **5101** (`tries` 2).
  `stability 17/20` (порог 0.8; отказы 5108, 5111, 5112 — `P6:primary_significant`).
- `--seed 5103` → принят 5105 (`tries` 3); `--seed 5104` → 5105 (`tries` 2). Параметры и данные
  те же, меняется реализация (см. таблицу).
- `sample_size` / `p_ni` / `p-value` в тексте: строки-выводы проверены на обоих полученных сидах
  (5101 и 5105): `volume_share=хватает`, `mde_ratio_vs_effect=больше`, `aov_vs_zero=интервал
  накрывает ноль`, `decision=rollout`, `next_step` — соответствующий; «на этом сиде» в текстах нет.

### Ключ → значение (старт сида: 5100 → 5101, 5103 → 5105, 5104 → 5105)

| ключ | 5100 → 5101 | 5103 → 5105 | 5104 → 5105 |
|---|---|---|---|
| seed | 5101 | 5105 | 5105 |
| share_b_hat | 0.5001148985 | 0.5008553555 | 0.5008553555 |
| srm_chi2 | 0.0020681731 | 0.1146176433 | 0.1146176433 |
| srm_p | 0.9637269707 | 0.7349470400 | 0.7349470400 |
| p_a_hat | 0.2217795485 | 0.2236431531 | 0.2236431531 |
| p_pool | 0.2286480276 | 0.2279075705 | 0.2279075705 |
| mde_share_abs | 0.0118903546 | 0.0118767995 | 0.0118767995 |
| mde_share_rel | 0.0536133952 | 0.0531060279 | 0.0531060279 |
| n_min_share | 39153 | 39068 | 39068 |
| volume_share | хватает | хватает | хватает |
| mde_ratio_abs | 105.0030150655 | 106.1011903697 | 106.1011903697 |
| mde_ratio_rel | 0.0599115225 | 0.0595733450 | 0.0595733450 |
| mde_ratio_vs_effect | больше | больше | больше |
| conv_a | 0.2217795485 | 0.2236431531 | 0.2236431531 |
| conv_b | 0.2355133507 | 0.2321574225 | 0.2321574225 |
| conv_effect | 0.0137338022 | 0.0085142694 | 0.0085142694 |
| conv_rel | 0.0619254675 | 0.0380707806 | 0.0380707806 |
| conv_p | 0.0012124489 | 0.0446000238 | 0.0446000238 |
| conv_ci_lo | 0.0054165689 | 0.0002059816 | 0.0002059816 |
| conv_ci_hi | 0.0220510355 | 0.0168225572 | 0.0168225572 |
| reg_a | 0.5514352845 | 0.5530206149 | 0.5530206149 |
| reg_b | 0.5535304028 | 0.5525591354 | 0.5525591354 |
| reg_effect | 0.0020951183 | -0.0004614795 | -0.0004614795 |
| reg_upper | 0.0103606634 | 0.0078035536 | 0.0078035536 |
| p_ni | 2.1451688e-07 | 1.3129172e-08 | 1.3129172e-08 |
| aov_a | 1752.6347305389 | 1781.0178408051 | 1781.0178408051 |
| aov_b | 1773.6678950791 | 1763.7044356610 | 1763.7044356610 |
| aov_effect | 21.0331645402 | -17.3134051442 | -17.3134051442 |
| aov_rel | 0.0120008831 | -0.0097210734 | -0.0097210734 |
| aov_p | 0.5746708701 | 0.6475576742 | 0.6475576742 |
| aov_ci_lo | -52.4260065269 | -91.5408498412 | -91.5408498412 |
| aov_ci_hi | 94.4923356073 | 56.9140395529 | 56.9140395529 |
| aov_vs_zero | интервал накрывает ноль | интервал накрывает ноль | интервал накрывает ноль |
| decision | rollout | rollout | rollout |
| rev_per_visitor_a | 388.6985391766 | 398.3124456494 | 398.3124456494 |
| rev_per_visitor_b | 417.7224689845 | 409.4570758564 | 409.4570758564 |
| delta_rev_per_visitor | 29.0239298079 | 11.1446302070 | 11.1446302070 |
| delta_first_orders_per_day | 38.4546462132 | 23.8399543474 | 23.8399543474 |
| delta_rev_per_day_full | 81267.0034621305 | 31204.9645797397 | 31204.9645797397 |
| forecast_delta_30d | 2438010.1038639154 | 936148.9373921904 | 936148.9373921904 |
| next_step | Выкатить … | Выкатить … | Выкатить … |

### Регенерации

- `compose p1-clt-delta-ecom` → `llm/blocks.json` (11 блоков).
- Каноническая сборка: `practice.ipynb` sha `fd7b95cb56aba138a27ef9d6793f8063d61733666ca93d83428a7de6e70b552b`,
  student — `48feb6548abc66b315853c4c5336ab11ca7555219efd580a23e3121e98af9e13`,
  numbers — `b7fed9e88f35037ee375ac94b026ca440351062bb83817ca1957b12be8a8f4f3` (85 чисел).
- `practice-kit/reviews/p1-clt-delta-ecom@1.json`: `notebook_sha256` = teacher sha; reviewer — история
  + P1-05.
- `tests/p1_02_baseline.py`: teacher/student/numbers sha; `CANONICAL_SEED = 5101`,
  `CANONICAL_START = 5100`, `SEED_FREE_START = 5103`.
- `tests/p1_02_fake_builder.py`: `_NB_B64` перегенерирован (новый student), `STUDENT_TREE` и
  `_write_fake_build` — `visitors.csv, users.csv, orders.csv, plan.json`.
- `site/build_versions.py`, `site/variants.py`: имена данных P1 `assignments/sessions` →
  `visitors/users` (`SOLUTION_FILES`, `_STUDENT_FOLDER_*`, `_STUDENT_DATA_FILES`,
  `STUDENT_DATA_FILES`).
- `tests/test_P1_02_generate.py` (32 ячейки teacher /4 вместо 35), `tests/test_P1_02_publish.py`
  (имена данных), `tests/test_P1_03.py` (новые колонки/ключи/ключевые слова TASK),
  `tests/test_P1_02_kit_seed.py` (85 чисел, имена данных, `CANONICAL_START`/`CANONICAL_SEED`).
- Удалён устаревший `tests/test_P1_04_case.py` (он проверял старый сюжет P1-04; заменён новым
  `tests/test_P1_05_case.py`).

### Новые тесты

- `tests/test_P1_05_case.py` (13 тестов): контракт case.toml, легенда/без подсказок, три метрики
  plan.json, студент 8 ячеек и данные, TASK 5 / CRIT 4, реестр 85 и использование ключей, канонические
  числа/вердикт/устойчивость, teacher 32, записка K3 из 5 разделов, I10 на стартах 5100/5103/5104,
  review-запись = сборке.
- `tests/test_P1_05_teacher.py` (5 тестов): отсутствие маркеров теории в markdown teacher-сборки,
  разрешение всех ссылок по id ячейки и заголовку раздела в лекциях 02/03, карточка-навигатор
  M-delta (3 строки), рубрики (4 аспекта, без чисел вне allowed, язык «в ноутбуке»), шаблоны.
- Переписан `tests/test_ENV34c_p1.py` под новый кейс (9 тестов): strict-валидация, /4-раскладка,
  контракты check/solution, воспроизводимость CLI, P1–P10, teacher/student структура, пакет
  tickets/assessment, числа ↔ truth.

## Результаты прогонов (`.venv-tests\Scripts\python.exe -m pytest`)

- `practice_kit validate practice-kit/skeletons/p1-clt-delta --strict` → **OK**, 0 ошибок/0 предупреждений.
- `tests/test_P1_05_case.py tests/test_P1_05_teacher.py` → **16 passed**.
- `tests/test_ENV34c_p1.py` → **9 passed**.
- `tests/test_P1_03.py tests/test_P1_04_plan.py tests/test_P1_04_lecture.py tests/test_ENV65.py` → зелёные
  (после обновления ожиданий/имен).
- `tests/test_P1_02_kit_seed.py` → зелёный после коммита (проверка `git status --porcelain -- practice-kit/cases`
  требует чистого дерева; до коммита один тест падал только на этом).
- `site/build_versions.py --out .course-tools/work/p105/ver` → rc 0 (после коммита; P2–P7 sha = review
  записям).
- OK-сборки: старт 5100 → принятый 5101; `--seed 5103` → 5105; `--seed 5104` → 5105.

## Отклонения/оговорки

- Каноническая легенда заказчика содержит «+5 %»; по решению lead заменено словами «на пять
  процентов» (ENV-143/ENV-133 C.1 не пропускают числовой токен в студенческий текст). Пороги
  (3000/1500) — словами в brief, цифры только в `plan.json` и `threshold_a/threshold_b` (fmt rub0).
  `allowed_constants` не менялся.
- `guard_harm_detected = not ni_proven` (решение lead, китом P1-05-2); на каноническом сиде
  `ni_proven=true`, `guard_harm_detected=false`.
- В `truth`-числах `r_a/r_b` (A1) и `aov_a/aov_b` (K1) — одно и то же отношение, названо по-разному
  для текстов; `NUMBERS` не дублирует ключи между шагами.
- `p_a_hat` — наблюдаемая ITT-доля A (знаменатель — все назначенные новые посетители, не
  зарегистрировавшиеся).
