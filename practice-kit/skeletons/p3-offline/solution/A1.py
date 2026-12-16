"""Эталон шага A1 «Цена неверной единицы анализа: A/A на истории» — каркас p3-offline, тип шага validate.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: журнал и таблица «пользователь × группа» из шага L1.
Артефакт: таблица A/A по метрикам и единицам анализа с MCSE и выводом.
Инструменты: не требуются.
Проверки: check/A1.py — repeats_enough, naive_unit_inflates, correct_unit_holds_level,
direction_depends_on_within_user.
"""
NUMBERS = (
    "aa_repeats",
    "fpr_mcse",
    "fpr_mobile_session",
    "fpr_mobile_user",
    "fpr_order_rep_session",
    "fpr_order_session",
    "fpr_order_user",
)

alpha = float(plan["alpha"])
z_crit = float(NormalDist().inv_cdf(1.0 - alpha / 2.0))
n_users_aa = len(users)

# Массивы истории: признак до воздействия (мобильная платформа) и исход (заказ) на уровне пользователя
user_mobile = (users["platform"] == "mobile").to_numpy().astype(float)
user_order = users["order"].to_numpy().astype(float)
user_position = pd.Series(np.arange(n_users_aa), index=users["user_id"].to_numpy())
sess_position = user_position.loc[events["user_id"]].to_numpy()
sess_mobile = (events["platform"] == "mobile").to_numpy().astype(float)
sess_order = events["order"].to_numpy().astype(float)
sess_order_rep = user_order[sess_position]      # наивная склейка: исход пользователя приписан всем его сессиям


def reject_two_prop(x_a, n_a, x_b, n_b):
    """Отвергает ли двусторонний z-тест двух долей H0 на уровне alpha."""
    pooled = (x_a + x_b) / (n_a + n_b)
    se = math.sqrt(pooled * (1.0 - pooled) * (1.0 / n_a + 1.0 / n_b))
    z = (x_b / n_b - x_a / n_a) / se
    return abs(z) > z_crit


aa_repeats = publish("aa_repeats", 2000, "int")
rng = np.random.default_rng(2025)
hits = {"mobile_session": 0, "mobile_user": 0, "order_rep_session": 0, "order_session": 0, "order_user": 0}
for _ in range(2000):
    is_b = rng.random(n_users_aa) < share_b
    is_a = ~is_b
    # Уровень пользователя — единица рандомизации
    a_m = float(user_mobile[is_a].sum())
    b_m = float(user_mobile[is_b].sum())
    if reject_two_prop(a_m, int(is_a.sum()), b_m, int(is_b.sum())):
        hits["mobile_user"] += 1
    a_o = float(user_order[is_a].sum())
    b_o = float(user_order[is_b].sum())
    if reject_two_prop(a_o, int(is_a.sum()), b_o, int(is_b.sum())):
        hits["order_user"] += 1
    # Уровень сессии — наивная единица
    sess_b = is_b[sess_position]
    sess_a = ~sess_b
    a_ms = float(sess_mobile[sess_a].sum())
    b_ms = float(sess_mobile[sess_b].sum())
    if reject_two_prop(a_ms, int(sess_a.sum()), b_ms, int(sess_b.sum())):
        hits["mobile_session"] += 1
    a_or = float(sess_order_rep[sess_a].sum())
    b_or = float(sess_order_rep[sess_b].sum())
    if reject_two_prop(a_or, int(sess_a.sum()), b_or, int(sess_b.sum())):
        hits["order_rep_session"] += 1
    a_os = float(sess_order[sess_a].sum())
    b_os = float(sess_order[sess_b].sum())
    if reject_two_prop(a_os, int(sess_a.sum()), b_os, int(sess_b.sum())):
        hits["order_session"] += 1

fpr_mcse = publish("fpr_mcse", math.sqrt(alpha * (1.0 - alpha) / aa_repeats), "f4")
fpr_mobile_session = publish("fpr_mobile_session", hits["mobile_session"] / aa_repeats, "f3")
fpr_mobile_user = publish("fpr_mobile_user", hits["mobile_user"] / aa_repeats, "f3")
fpr_order_rep_session = publish("fpr_order_rep_session", hits["order_rep_session"] / aa_repeats, "f3")
fpr_order_session = publish("fpr_order_session", hits["order_session"] / aa_repeats, "f3")
fpr_order_user = publish("fpr_order_user", hits["order_user"] / aa_repeats, "f3")

aa_table = pd.DataFrame([
    {"метрика": "доля мобильных (признак до воздействия)", "единица анализа": "сессия",
     "повторы": aa_repeats, "доля p < α": f"{fpr_mobile_session:.3f}", "цель": f"выше {alpha} + 2·MCSE",
     "MCSE": f"{fpr_mcse:.4f}", "вывод": "уровень завышен: внутри пользователя признак постоянен"},
    {"метрика": "доля мобильных (признак до воздействия)", "единица анализа": "пользователь",
     "повторы": aa_repeats, "доля p < α": f"{fpr_mobile_user:.3f}", "цель": f"{alpha} ± 2·MCSE",
     "MCSE": f"{fpr_mcse:.4f}", "вывод": "уровень держится"},
    {"метрика": "заказ пользователя, приписанный всем сессиям", "единица анализа": "сессия",
     "повторы": aa_repeats, "доля p < α": f"{fpr_order_rep_session:.3f}",
     "цель": f"выше {alpha} + 2·MCSE", "MCSE": f"{fpr_mcse:.4f}",
     "вывод": "уровень завышен: исход повторён в каждой сессии"},
    {"метрика": "естественная доля сессий с заказом", "единица анализа": "сессия",
     "повторы": aa_repeats, "доля p < α": f"{fpr_order_session:.3f}",
     "цель": f"не выше {alpha} + 2·MCSE", "MCSE": f"{fpr_mcse:.4f}",
     "вывод": "консервативен: внутри пользователя заказ не более одного"},
    {"метрика": "заказ пользователя", "единица анализа": "пользователь",
     "повторы": aa_repeats, "доля p < α": f"{fpr_order_user:.3f}", "цель": f"{alpha} ± 2·MCSE",
     "MCSE": f"{fpr_mcse:.4f}", "вывод": "уровень держится"},
])
print(f"A1: A/A {aa_repeats} пересплитов (MCSE {fpr_mcse:.4f}); мобильные: сессия {fpr_mobile_session:.3f} против "
      f"пользователь {fpr_mobile_user:.3f}; заказ-склейка по сессиям {fpr_order_rep_session:.3f}; "
      f"естественная сессионная {fpr_order_session:.3f} против пользовательской {fpr_order_user:.3f}; alpha {alpha}")
aa_table
