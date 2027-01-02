# ENV-34d — реестры переноса учебных элементов семи практик в комплект practice-kit

Задача: `specs/ENV-34.md`, §G (ENV-134). Артефакты: `practice-kit/migration/П1.toml … П7.toml`
(`practice-migration/1`), архив сфер `practice-kit/examples/legacy-contexts.md`, тест `tests/test_ENV34d.py`.
База сравнения — `fe30963` (как в спеке), дерево — на момент коммита. Код практик не менялся.

## 1. Сводка: куда ушёл каждый элемент

Элемент — по правилу в шапке `tests/test_ENV34d.py`: ячейка `stub`/`solution`/`check`/`assert` (одна code-ячейка — один вид),
флаг `infra` (загрузка из сети), markdown `task` (письменное задание: «Ваш ответ» / «Письменный вывод/решение»), `rubric`,
`extra` («Дополнительные задания»); для генератора — каждый `assert` функции `check_scenario` с меткой `C<k>`;
плюс `context:sphere` (сфера практики) и элементы, которые есть только на базе (`base_only`).
Числа ниже — вывод скрипта подсчёта по реестрам (раздел 7); тест сверяет их с ноутбуками и генераторами.

| Практика | Каркас / кейс | Элементов | carry | tool | drop | TBD | Блокер |
|---|---|---|---|---|---|---|---|
| П1 | — / — | 13 | 10 | 0 | 3 | 10 | ENV-34c |
| П2 | p2-checkout / p2-checkout-ecom | 23 | 9 | 12 | 2 | 1 | — |
| П3 | — / — | 50 | 46 | 0 | 4 | 46 | ENV-34c |
| П4 | p4-sequential / p4-sequential-ecom (незакоммичены, чужая задача) | 61 | 58 | 0 | 3 | 9 | — |
| П5 | — / — | 36 | 34 | 0 | 2 | 34 | ENV-34c |
| П6 | p6-bayes / p6-bayes-ecom | 32 | 24 | 6 | 2 | 6 | — |
| П7 | p7-final / p7-final-ecom | 28 | 20 | 6 | 2 | 5 | — |
| **Итого** | | **243** | **201** | **24** | **18** | **111** | |

«carry» для П1, П3, П5 — это `step = "TBD"`: каркасов нет, id шагов не придумываем (в `note` — предлагаемый тип шага по §F:
data-prep / design / validate / estimate / present / decide). Из 111 TBD: 90 — элементы практик без каркаса, 21 — практики с каркасом (раздел 4).

### Что drop и почему (18)

| Что | Где | Причина |
|---|---|---|
| Kaggle `mashlyn/online-retail-ii-uci` (только на базе: ячейка 4 скачивала через `kagglehub`) | П1 `cell:f6c1c69c:infra` | внешние данные; с ENV-37d данные П1 синтетические (`data/generate_data.py`), внешних источников нет |
| `pilot_stores.csv` из RAW (только на базе: ячейка 42) | П3 `cell:cell-041:infra` | с ENV-37d файл заменён на `sales.csv` / `stores.csv` / `truth_pilot.csv`, читаются локально |
| столбцы истины `traffic_uplift, check_uplift, stockout_if_treated` в данных пилота (только на базе) | П3 `data:pilot_stores.csv:truth-columns` | утечка ключа в данные; теперь истина — только `truth_pilot.csv` длинным форматом, в данных её нет (тест `test_env134_truth_columns_not_in_data`) |
| загрузка из `raw.githubusercontent.com` | П2 `f1c725cb`, П3 `cell-006`, П4 `cell-047` и `cell-072` (ключ истины), П5 `cell-003`, П6 `cell-003`, П7 `cell-003` | комплект читает локальные CSV по схеме домена (ENV-141), сети нет; ключ истины — реестр чисел и `manifest.json` кейса |
| заготовка `z_crit` | П1 `cell:067758c3:stub` | обёртка над `norm.ppf(1 − α/2)`: в комплекте квантиль — прямой вызов, отдельного шага и инструмента нет |
| сфера как сфера | все семь, `context:sphere` | один домен `ecom-marketplace` (ADR 0043 D1); формулировки контекстов — в `practice-kit/examples/legacy-contexts.md`, сборкой не читаются |

### Инструменты (tool, 24 элемента = 8 задач × 3 ячейки)

| Практика | Задача | tool (kit/tools.py) | Шаг каркаса |
|---|---|---|---|
| П2 | 1. Размер выборки | `sample_size` | D1 (T-size) |
| П2 | 2. z-тест для двух долей | `z_test_props` | V1 (T-ztest) |
| П2 | 5. Тест для средних (`mean_test`) | `z_test_means` | K2 — **в `p2-checkout` инструмент не объявлен** (есть T-size, T-ztest, T-ni): провал владельца каркаса |
| П2 | 5б. Non-inferiority и мощность | `ni_test` | K3 (T-ni) |
| П6 | 5. z-тест рядом с P(B > A) | `z_test_props` | K1 (T-ztest) |
| П6 | Доп. 1. Второй запуск (`welch_amount`) | `z_test_means` | K1 (T-means; в K1.py каркаса — нормальная аппроксимация к Уэлчу) |
| П7 | 2. Размер выборки и длительность | `sample_size` | D1 (T-size) |
| П7 | 6. Guardrail (`guardrail_check`) | `ni_test` | K1 (T-ni) |

П4: инструментов нет — `gst_boundaries`, `msprt_log_lambda` и прочие суть методы (M-gst, M-msprt, M-stop), идут как `carry` в шаги.
П3, П5: каркасов нет; `match_controls`/`psi` (П3) и `anova_icc`/`cluster_means_ttest` (П5) — методы будущих каркасов, не инструменты kit.

## 2. Условия сценария генераторов → requires каркасов

| Практика | Условие (assert самопроверки) | requires каркаса | Закрыто? |
|---|---|---|---|
| П1 | assert нет (генератор ENV-37d; истина — `truth.csv`, `manifest.json`) | — (каркаса нет) | — |
| П2 | assert нет (истина — `TRUE_PARAMS`: p_base, share_b, эффект) | `srm_ok`, `base_rate` | да, параметрами кейса |
| П4 | C0 ×8: структура таблиц (столбцы, уникальность, даты подряд, 0/1, отмена ≤ бронь, revenue ≥ 0 и 0 без брони) | `schema` — схема комплекта ENV-141 + DGP kit | да, не требует requires |
| П4 | C1: SRM p > 0.001 | `srm_ok` | да |
| П4 | C2 ×5: затухающая новизна (effect_early > effect_late > 0, decay > 0, чек в B ниже, отмены в B растут) | **нет** → предлагается `effect_decay` | нет |
| П4 | C3 ×3: рост отмен на день 14 незначим, конверсия растёт, чек в B ниже | частично `effect_large` (z_primary 4–30); для отмен и чека — **нет** → `guard_flat` | частично |
| П6 | C1: после первого дня p ∈ [0.90; 0.99), L₽ > ε₽ (решение преждевременно) | **нет** → `early_not_decisive` | нет |
| П6 | C2: в финале L₽ < ε₽, p > 0.99 | **нет** → `final_decisive` | нет |
| П6 | C3: расхождение Монте-Карло с точным расчётом (рано ≥ 0.05, в финале < 0.02) | **нет** | нет |
| П6 | C4: чувствительность к приору в финале (разница < 0.01) | **нет** → `prior_insensitive` | нет |
| П6 | C5: 95% апостериорный интервал θ_B − θ_A не накрывает 0 | **нет** → `ci_excludes_zero` | нет |
| П6 | C6: выборочные средние Монте-Карло в пределах 4 SD от истины | свойство процедуры (M-mc, MCSE), не кейса | переносится в метод |
| П7 | C1: SRM по exposure < 0.001, по ITT > 0.05 | `srm_ok` закрывает только ITT; «поломка логирования видна» — **нет** → `exposure_srm_fires` | частично |
| П7 | C2: A/A по pre-периоду p > 0.05 | **нет** → `aa_pre_p` | нет |
| П7 | C3: длительность без CUPED > 14 дней, с CUPED ≤ 14 | **нет** → `cuped_duration_gain` | нет |
| П7 | C4: с CUPED нижняя граница 95% ДИ > 0 | **нет** → `effect_detectable_cuped` | нет |
| П7 | C5: guardrail — p_harm > 0.05 и верхняя 90% граница ≥ δ (NI не доказана) | `guard_rate` закрывает только достаточность событий; «NI не доказана» — **нет** → `ni_not_proven` | частично |
| П3 | C0 (без дыр 855), C1 ×2 (список директора вне пула; пул 60 + 20), C2 (нехватка в трети крупнейших), C3 ×2 (легенда нарушена) | каркаса нет → все `TBD`, предложения в `П3.toml` | — |
| П5 | C0 ×3, C1, C2 ×2, C3, C4, C5 ×2, «nolabel» (закрытые формулы placebo = statsmodels) | каркаса нет → все `TBD`, предложения в `П5.toml` | — |

**Вывод:** существующие `requires` (`srm_ok`, `base_rate`, `guard_rate`, `effect_large`) закрывают из условий сценариев
практик с каркасами только структуру таблиц (схемой), SRM по ITT и — частично — величину эффекта и число событий guardrail.
Учебные «сюжеты» практик (A/A по предпериоду, выигрыш длительности от CUPED, «NI не доказана», затухание новизны,
нерешительность первого среза, чувствительность к приору) не выражены в `requires` — каркас на новом сиде может их потерять
без сигнала. Это нужно закрыть в задачах владельцев каркасов (ENV-34c и далее), ключи-предложения перечислены в таблице.

## 3. Объединение `needs` каркасов: хватает ли одного домена

| Каркас | needs | n |
|---|---|---|
| p2-checkout | `unit`, `product`, `metric_primary`, `metric_secondary`, `metric_guard`, `table_assign`, `table_events` | 7 |
| p4-sequential | `unit`, `session`, `order`, `metric_primary`, `metric_secondary`, `metric_guard`, `table_assign`, `table_events`, `table_orders` | 9 |
| p6-bayes | `unit`, `product`, `session`, `order`, `metric_primary`, `metric_secondary`, `table_assign`, `table_events`, `table_orders` | 9 |
| p7-final | `unit`, `product`, `session`, `order`, `metric_primary`, `metric_secondary`, `metric_guard`, `table_assign`, `table_events`, `table_orders` | 10 |

Объединение — 10 ключей: `metric_guard`, `metric_primary`, `metric_secondary`, `order`, `product`, `session`,
`table_assign`, `table_events`, `table_orders`, `unit`. Все есть в `[entities]` `ecom-marketplace` (12 ключей;
не используется только `group`). **Одного домена достаточно, эскалации нет** (тест `test_env134_needs_fit_single_domain`).
Это подтверждает открытый вопрос 1 ADR 0043: домен — e-commerce с доставкой и самовывозом.
Оговорки по будущим каркасам (П3, П5): их кластерная единица в домене — пункт самовывоза (`orders.fulfilment = pickup`,
`pickup_share = 0.3`), а не магазин/даркстор; для П3 (пары магазинов, DiD, предпериод) единица «магазин» в схеме домена
отсутствует — при проектировании каркаса П3 это решение нужно принять явно (ADR), реестр его не подменяет.

## 4. TBD — что не закрыто

Для практик с каркасом каждый TBD назван по id (тест `test_env134_tbd_listed_in_report`):

- **П2 (1):** `cell:2d422eba:extra` — «Дополнительные задания» (подглядывание закрыто П4; обратная задача размера выборки): в формате каркаса нет слота для внеаудиторных заданий.
- **П4 (9):** `cell:cell-087:extra` — «Дополнительные задания» (4 задачи; регламент для команды уходит в K3); `gen:C2:1`, `gen:C2:2`, `gen:C2:3`, `gen:C2:4`, `gen:C2:5` (затухающая новизна), `gen:C3:1`, `gen:C3:2`, `gen:C3:3` (отмены незначимы, конверсия растёт, чек в B ниже) — в `requires` каркаса этих условий нет.
- **П6 (6):** `gen:C1:1`, `gen:C2:1`, `gen:C3:1`, `gen:C4:1`, `gen:C5:1`, `gen:C6:1` — сюжет «ранний срез не решает, финал решает» и чувствительность к приору не выражены в `requires`.
- **П7 (5):** `gen:C1:1`, `gen:C2:1`, `gen:C3:1`, `gen:C4:1`, `gen:C5:1` — см. таблицу раздела 2.

Для практик без каркаса (П1 — 10, П3 — 46, П5 — 34) TBD — это `step = "TBD"` с блокером `ENV-34c`: все `carry`-элементы
и условия генераторов П3/П5. Формат каркаса (§F) не предусматривает слота для «Дополнительные задания» — по всем
пяти практикам, где они есть (П1, П2, П3, П4, П6), это вопрос к архитектору: слот `kind = "extra"` или перенос в README.

Зависимость: каркас `p4-sequential` и кейс `p4-sequential-ecom` на момент реестра есть только в рабочем дереве
(незакоммичены, другая задача). Тест проверяет шаги П4 по файлам на диске; если их убрать — `carry` П4 станет красным
до появления каркаса в HEAD.

## 5. База `fe30963` против текущего дерева

Тест `test_env134_base_fe30963_covered` пересчитывает элементы базы по id ячеек (`git show fe30963:<ноутбук>`) и требует,
чтобы всё, чего нет в дереве, было зарегистрировано как `base_only`/`drop`.

| Практика | Ячеек база → дерево | Расхождение |
|---|---|---|
| П1 | 51 → 52 | база: ячейка 4 — Kaggle (`f6c1c69c`, base_only/drop); дерево: добавлена ячейка 47 (`b7c1e2d4`) — сверка истины с ключом `truth.csv` (carry/TBD); раздел данных переписан (ENV-37d) |
| П2 | 54 → 54 | элементы те же; генератор правлен (truth.csv, manifest.json), assert в нём нет и на базе, и в дереве |
| П3 | 108 → 108 | база: `cell-041` — `pilot_stores.csv` из RAW (base_only/drop), столбцы истины в данных (base_only/drop); генератор на базе `generate_pilots.py` с 15 assert (метки C0–C3), в дереве — `generate_data.py` с 6 assert (те же метки; ENV-37d-fix2) |
| П4 | 92 → 92 | элементы те же; генератор: 17 assert, метки C0–C3 на базе и в дереве |
| П5 | 47 → 47 | элементы те же; генератор: на базе 11 assert, в дереве 10 (метки C0–C5 + nolabel те же) |
| П6 | 58 → 58 | элементы те же; генератор: 6 assert, метки C1–C6 |
| П7 | 60 → 60 | элементы те же; генератор: 5 assert, метки C1–C5 |

Заготовки по правилу «`raise NotImplementedError` без тега»: П1 4, П2 6, П3 13, П4 13, П5 6, П6 7, П7 6 = 55 (в приложении А
спеки на `a7ab517` — 55). Проверки с `assert`: 57 (solution 57, check 7 в П5). Каждой заготовке соответствует решение
и проверка с тем же статусом; исключений нет.

## 6. Что требует решения ведущего (эскалация)

1. `requires` каркасов не покрывают сюжеты практик (раздел 2): без новых ключей каркасы на других сидах теряют
   учебные ситуации молча — это ровно то, что запрещает ENV-134. Нужно расширить `[[requires]]` в p4/p6/p7
   (предложения — в таблице) или явно принять, что сюжет держится на фиксированном сиде кейса.
2. Слот для «Дополнительные задания» в формате каркаса (раздел 4).
3. `p2-checkout` не объявляет `z_test_means`, хотя Задание 5 практики — тест для средних (`mean_test`).
4. П3: в домене нет единицы «магазин» — решение при проектировании каркаса П3.

## 7. Как пересчитать числа этого отчёта

```bash
python -m pytest tests/test_ENV34d.py -q -m "not slow"          # 33 проверки: статусы, полнота, база, needs
python - <<'EOF'
import tomllib, collections
from pathlib import Path
for p in sorted(Path("practice-kit/migration").glob("П*.toml")):
    r = tomllib.loads(p.read_text(encoding="utf-8")); els = r["element"]
    c = collections.Counter(e["status"] for e in els)
    tbd = sum(1 for e in els if e.get("step") == "TBD" or e.get("requires") == "TBD")
    print(r["practice"], len(els), dict(c), "TBD", tbd)
EOF
```

Прогон в Docker (`course-tests:latest`, `--network none`, до коммита):
`python -m pytest tests/test_ENV34d.py tests/test_ENV01.py -q -m "not slow" -p no:cacheprovider`
→ **58 passed in 108.36s**, rc 0 (33 — `test_ENV34d.py`, 25 — `test_ENV01.py`); `python site/build_site.py` → rc 0
(`lessons: 24, playbook pages: 5, bank pages: 9`).

## 5. Актуализация `needs` после PF-2…PF-5-2 (PF-5-4)

| Каркас | needs |
|---|---|
| p1-clt-delta | `unit`, `group`, `order`, `metric_first_order`, `metric_first_order_unit`, `metric_registration`, `metric_registration_unit`, `metric_aov_first`, `metric_aov_first_unit`, `table_visitors`, `table_users`, `table_orders` |
| p2-checkout | `unit`, `group`, `order`, `metric_primary`, `metric_primary_unit`, `metric_secondary`, `metric_guard`, `table_assign`, `table_events`, `table_orders` |
| p3-offline | `unit`, `group`, `session`, `order`, `product`, `metric_primary`, `metric_primary_unit`, `metric_secondary`, `metric_guard`, `table_assign`, `table_events`, `table_orders` |
| p4-sequential | `unit`, `group`, `session`, `order`, `product`, `metric_primary`, `metric_primary_unit`, `metric_guard`, `table_assign`, `table_events`, `table_orders` |
| p5-bayes | `unit`, `product`, `session`, `order`, `metric_primary`, `metric_primary_unit`, `metric_secondary`, `metric_guard`, `table_assign`, `table_events`, `table_orders` |
| p5-cluster | `unit`, `product`, `session`, `order`, `metric_primary`, `metric_secondary`, `metric_guard`, `table_assign`, `table_events`, `table_orders` |
| p7-final | `unit`, `product`, `session`, `order`, `metric_primary`, `metric_secondary`, `metric_guard`, `table_assign`, `table_events`, `table_orders` |

Объединение — 20 ключей: `group`, `metric_aov_first`, `metric_aov_first_unit`, `metric_first_order`,
`metric_first_order_unit`, `metric_guard`, `metric_primary`, `metric_primary_unit`, `metric_registration`,
`metric_registration_unit`, `metric_secondary`, `order`, `product`, `session`, `table_assign`, `table_events`,
`table_orders`, `table_users`, `table_visitors`, `unit`. Все есть в `[entities]` `ecom-marketplace`.
