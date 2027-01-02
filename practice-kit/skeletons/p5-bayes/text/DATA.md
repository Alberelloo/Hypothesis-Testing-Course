# Данные

Три таблицы и план — те же, что в предыдущих практиках.

| Файл | Строки | Что внутри |
|---|---|---|
| `data/assignments.csv` | одна на пользователя | `user_id`, `group` (A/B), `assign_date`, `platform` |
| `data/sessions.csv` | одна на сессию | `user_id`, `session_id`, `date`, `group`, `platform`, `pages`, `order` (`0` — нет, `1` — да), `revenue`, `payment_error` (`0` — нет, `1` — да) |
| `data/orders.csv` | одна на заказ | `order_id`, `session_id`, `user_id`, `date`, `group`, `revenue`, `items`, `fulfilment` |
| `data/plan.json` | — | параметры плана и правило решения (словарь ниже) |

Словарь `plan.json`: `metrics` — список с ролями (`primary` — `{{entities.metric_primary}}`, `share`, «{{entities.metric_primary_unit}}»;
`secondary` — `{{entities.metric_secondary}}`, `value`, «рублей на покупателя»; `guard` — `{{entities.metric_guard}}`, `share`, «доля
пользователей с ошибкой оплаты»); `p_base`, `mde_abs`, `share_b`, `alpha`, `power`, `ni_margin`, `srm_threshold`,
`users_per_day`, `days`, `start_date` — условия частотного плана из кейса; `eps_rub`, `value_per_order`,
`horizon_days` — мост в рубли: допустимые ожидаемые потери при запуске не того варианта, ценность одного заказа и
горизонт полной выкатки в днях; `early_day` — ранний срез, последний день сессий, которые в него входят;
`colleague_threshold` — порог правила коллеги, в план не входит; `level` — уровень достоверности интервалов;
`mc_draws`, `mc_se_target`, `mc_seed` — число сэмплов Монте-Карло, требуемая стандартная ошибка Монте-Карло и сид
генератора; `prior_flat_a`, `prior_flat_b`, `prior_weak_a`, `prior_weak_b`, `prior_strong_a`, `prior_strong_b` —
параметры трёх приоров; `decision_rule` — правило решения из двух условий; `srm_rule` — правило проверки сплита.

Журнал пишут две системы, записи дублируются, часть пользователей попала в тест дважды. Дата в `sessions.csv` — день
сессии; день относительно старта плана считается от `start_date`. Ранний срез — сессии не позднее `early_day`-го дня,
момент решения — не позднее последнего дня окна. Пользователь — единица рандомизации: заказчик — пользователь хотя бы
с одной сессией с заказом, ошибка оплаты — пользователь хотя бы с одной сессией с ошибкой.
