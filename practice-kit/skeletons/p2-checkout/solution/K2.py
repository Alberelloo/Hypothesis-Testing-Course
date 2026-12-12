"""Эталон шага K2 «Эффект и роли метрик» — каркас p2-checkout, тип шага estimate.

КОНТРАКТ (ENV-34a): реализация (ENV-34b) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: K1, D1.
Артефакт: таблица эффектов по ролям метрик.
Инструменты: z_test_props, ni_test.
Проверки: check/K2.py — effect_primary_within, ci_primary_within, guardrail_one_sided_within, ni_verdict_matches_key.
"""
# Ключи, которые эталон пишет в реестр чисел; тексты каркаса ссылаются на них как n.<ключ> (плейсхолдер n).
NUMBERS = (
    "effect_primary", # эффект по основной метрике, абсолютный
    "ci_primary",  # доверительный интервал эффекта основной метрики
    "p_primary",   # p-value основной метрики
    "p_guard_one_sided", # p-value одностороннего теста на вред по контрольной метрике
    "ni_upper",    # верхняя граница одностороннего интервала контрольной метрики
    "ni_p",        # p-value проверки неухудшения
)

plan = json.loads(Path("data/plan.json").read_text(encoding="utf-8"))
alpha = plan["alpha"]
family = int(plan["secondary_family_size"])       # семейство вторичных метрик объявлено в плане
in_a, in_b = users["group"] == "A", users["group"] == "B"

# Основная метрика — конверсия в заказ: двусторонний тест инструментом каркаса.
x_a, x_b = int(users.loc[in_a, "order"].sum()), int(users.loc[in_b, "order"].sum())
primary = z_test_props(x_a, n_a, x_b, n_b, alpha)
effect_primary = publish("effect_primary", primary["effect"], "pp3")
ci_primary = publish("ci_primary", list(primary["ci"]), "ci:pp3")
p_primary = publish("p_primary", primary["p_value"], "p3")

# Вторичная — средний чек среди покупателей; поправка Холма внутри объявленного семейства (при одной метрике в
# семействе поправка ничего не меняет — это свойство семейства, а не данных).
aov_a = users.loc[in_a & (users["order"] == 1), "revenue"].to_numpy(dtype=float)
aov_b = users.loc[in_b & (users["order"] == 1), "revenue"].to_numpy(dtype=float)
secondary = z_test_means(aov_a.mean(), aov_a.var(ddof=1), len(aov_a), aov_b.mean(), aov_b.var(ddof=1), len(aov_b), alpha)
p_secondary_holm = min(1.0, secondary["p_value"] * family)

# Контрольная — доля ошибок оплаты: вред — рост доли в B. Односторонний тест на вред и проверка неухудшения
# с границей из плана — два разных утверждения.
g_a, g_b = int(users.loc[in_a, "payment_error"].sum()), int(users.loc[in_b, "payment_error"].sum())
harm = z_test_props(g_a, n_a, g_b, n_b, alpha, alternative="greater")
p_guard_one_sided = publish("p_guard_one_sided", harm["p_value"], "p3")
ni = ni_test(g_a, n_a, g_b, n_b, plan["ni_margin"], alpha)
ni_upper = publish("ni_upper", ni["upper"], "pp3")
ni_p = publish("ni_p", ni["p_ni"], "p3")

effects = pd.DataFrame([
    {"метрика": plan["metric_primary"], "роль": "основная", "A": primary["p_a"], "B": primary["p_b"],
     "эффект": primary["effect"], "относительный": primary["relative"], "нижняя": primary["ci"][0],
     "верхняя": primary["ci"][1], "p-value": primary["p_value"]},
    {"метрика": plan["metric_secondary"], "роль": "вторичная", "A": secondary["mean_a"], "B": secondary["mean_b"],
     "эффект": secondary["effect"], "относительный": secondary["relative"], "нижняя": secondary["ci"][0],
     "верхняя": secondary["ci"][1], "p-value": p_secondary_holm},
    {"метрика": plan["metric_guard"], "роль": "контрольная", "A": ni["p_a"], "B": ni["p_b"],
     "эффект": ni["effect"], "относительный": ni["effect"] / ni["p_a"], "нижняя": float("nan"),
     "верхняя": ni["upper"], "p-value": harm["p_value"]},
])
print("Эффекты по ролям метрик (контрольная: верхняя граница одностороннего интервала, p-value — тест на вред):")
print(effects.to_string(index=False))

# Динамика эффекта основной метрики по дням (день — первое событие пользователя в окне).
daily = users.groupby(["day", "group"], as_index=False).agg(n=("user_id", "nunique"), orders=("order", "sum"))
daily["p"] = daily["orders"] / daily["n"]
daily = daily.pivot(index="day", columns="group", values="p").reset_index()
daily["effect"] = daily["B"] - daily["A"]
print(daily.to_string(index=False))
