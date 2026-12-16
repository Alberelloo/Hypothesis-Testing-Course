"""Эталон шага K1 «Прогон логов по дням и остановка» — каркас p4-sequential, тип шага estimate.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: таблица «пользователь × группа» с дневной сеткой (L1); границы, τ, минимальная длительность (D1);
всегда-валидные функции (A1); ключ кейса data/truth.json (для сверки, не для расчёта).
Артефакт: таблица траектории, таблица остановки, таблица «если бы подождали».
Инструменты: z_test_props.
Проверки: check/K1.py — stop_day_matches_replay, full_log_matches_key, intervals_consistent, guardrail_follows_rule.
"""
NUMBERS = (
    "cross_day",
    "stop_day_gst",
    "ni_day",
    "harm_day",
    "stop_day",
    "last_condition",
    "n_stop",
    "effect_stop",
    "se_stop",
    "ci_naive_stop",
    "ci_repeat_stop",
    "z_stop",
    "b_stop",
    "p_always_stop",
    "tau_msprt",
    "tau_g",
    "ci_cs_stop",
    "ni_upper_stop",
    "effect_at_nmax",
    "ci_at_nmax",
    "effect_full",
    "ci_full",
    "optimism_se",
    "optimism_phrase",
)

truth = json.loads(Path("data/truth.json").read_text(encoding="utf-8"))
key = truth["observed"]
ni_margin = float(plan["ni_margin"])
day_idx = users["day"].to_numpy() - 1
is_b = (users["group"] == "B").to_numpy()


def daily_cumulative(metric):
    """Накопленные к каждому дню объёмы, доли, эффект, SE (без объединения), z (с объединением) и информация V."""
    m = users[metric].to_numpy().astype(float)
    n_b = np.cumsum(np.bincount(day_idx, weights=is_b.astype(float), minlength=days_total))
    x_b = np.cumsum(np.bincount(day_idx, weights=is_b * m, minlength=days_total))
    x_all = np.cumsum(np.bincount(day_idx, weights=m, minlength=days_total))
    n_all = np.cumsum(np.bincount(day_idx, minlength=days_total))
    n_a, x_a = n_all - n_b, x_all - x_b
    p_a, p_b = x_a / n_a, x_b / n_b
    p_bar = x_all / n_all
    return pd.DataFrame({
        "день": np.arange(1, days_total + 1), "n_a": n_a, "n_b": n_b, "x_a": x_a, "x_b": x_b,
        "p_a": p_a, "p_b": p_b, "эффект": p_b - p_a,
        "se": np.sqrt(p_a * (1.0 - p_a) / n_a + p_b * (1.0 - p_b) / n_b),
        "z": (p_b - p_a) / np.sqrt(p_bar * (1.0 - p_bar) * (1.0 / n_a + 1.0 / n_b)),
        "V": 1.0 / (p_bar * (1.0 - p_bar) * (1.0 / n_a + 1.0 / n_b)),
    })


# Траектория основной метрики и границы плана: границы стоят только в дни взглядов — с дня минимальной
# длительности до конца окна; раньше и позже окна взглядов нет
cum = daily_cumulative("order")
z_k = cum["z"].to_numpy()
V_k = cum["V"].to_numpy()
diff_k = cum["эффект"].to_numpy()
se_k = cum["se"].to_numpy()
b_k = np.full(days_total, np.nan)
b_k[min_days - 1:days_window] = boundaries
crossed_k = np.zeros(days_window, dtype=bool)
crossed_k[min_days - 1:] = np.abs(z_k[min_days - 1:days_window]) >= boundaries
cross_day = publish("cross_day", int(np.argmax(crossed_k)) + 1 if crossed_k.any() else days_window, "int")

# Остановка по границе: первый день взгляда с пересечением — расписание взглядов уже начинается не раньше min_days
stop_day_gst = publish("stop_day_gst", cross_day, "int")

# Неухудшение по контрольной метрике: верхняя граница одностороннего последовательного интервала по дням.
# τ для контрольной метрики — из её же максимальной информации (та же постоянная c из плана): масштаб эффекта
# контрольной метрики; правило — текущий минимум границы
cum_g = daily_cumulative("payment_error")
z_g, V_g, diff_g = cum_g["z"].to_numpy(), cum_g["V"].to_numpy(), cum_g["эффект"].to_numpy()
g_bar = float(users["payment_error"].mean())
v_max_g = 1.0 / (g_bar * (1.0 - g_bar) * (1.0 / n_max_a + 1.0 / n_max_b))
tau_g = publish("tau_g", math.sqrt(c_tau / v_max_g), "f4")
upper_g = diff_g + msprt_radius(V_g, tau_g, 2.0 * alpha) / np.sqrt(V_g)      # односторонняя граница уровня α
upper_run = np.minimum.accumulate(upper_g)
ni_ok = upper_run <= ni_margin
ni_day = publish("ni_day", int(np.argmax(ni_ok)) + 1 if ni_ok.any() else days_total, "int")
log_lambda_g = msprt_log_lambda(z_g, V_g, tau_g)
harm_k = (log_lambda_g >= math.log(1.0 / (2.0 * alpha))) & (diff_g > 0)
harm_day = publish("harm_day", int(np.argmax(harm_k)) + 1 if harm_k.any() else 0, "int")

# Полное правило остановки: пересечение границы в день взгляда и неухудшение — к одному дню
both = crossed_k & ni_ok[:days_window]
stop_day = publish("stop_day", int(np.argmax(both)) + 1 if both.any() else days_window, "int")
if not both.any():
    last_condition = "не выполнено: тест дошёл до конца окна"
elif stop_day_gst >= ni_day:
    last_condition = "граница основной метрики"
else:
    last_condition = "неухудшение по контрольной метрике"
publish("last_condition", last_condition, "str")

# Оценка в день остановки: наивный, повторный (граница взгляда) и всегда-валидный интервалы; всегда-валидный p-value
s = stop_day - 1
n_stop = publish("n_stop", int(cum["n_a"].iloc[s] + cum["n_b"].iloc[s]), "int")
effect_stop = publish("effect_stop", float(diff_k[s]), "pp2")
se_stop = publish("se_stop", float(se_k[s]), "pp2")
ci_naive_stop = publish("ci_naive_stop", (float(diff_k[s] - z_two * se_k[s]), float(diff_k[s] + z_two * se_k[s])), "ci:pp2")
z_stop = publish("z_stop", float(z_k[s]), "f2")
b_stop = publish("b_stop", float(boundaries[s - min_days + 1]), "f2")
ci_repeat_stop = publish("ci_repeat_stop", (float(diff_k[s] - boundaries[s - min_days + 1] * se_k[s]),
                                            float(diff_k[s] + boundaries[s - min_days + 1] * se_k[s])), "ci:pp2")
log_lambda_k = msprt_log_lambda(z_k, V_k, tau)
p_always_stop = publish("p_always_stop", float(always_valid_p(log_lambda_k)[s]), "p3")
crossed_msprt = log_lambda_k >= math.log(1.0 / alpha)
tau_msprt = publish("tau_msprt", int(np.argmax(crossed_msprt)) + 1 if crossed_msprt.any() else 0, "int")
radius_cs = float(msprt_radius(V_k[s], tau, alpha) / math.sqrt(V_k[s]))
ci_cs_stop = publish("ci_cs_stop", (float(diff_k[s] - radius_cs), float(diff_k[s] + radius_cs)), "ci:pp2")
ni_upper_stop = publish("ni_upper_stop", float(upper_run[s]), "pp2")

# Если бы подождали: фиксированный анализ в конце окна и по всему логу — инструментом каркаса
at_nmax = z_test_props(int(cum["x_a"].iloc[days_window - 1]), int(cum["n_a"].iloc[days_window - 1]),
                       int(cum["x_b"].iloc[days_window - 1]), int(cum["n_b"].iloc[days_window - 1]), alpha)
full = z_test_props(int(cum["x_a"].iloc[-1]), int(cum["n_a"].iloc[-1]),
                    int(cum["x_b"].iloc[-1]), int(cum["n_b"].iloc[-1]), alpha)
effect_at_nmax = publish("effect_at_nmax", float(at_nmax["effect"]), "pp2")
def ci_pair(res):
    """Доверительный интервал из результата z_test_props как пара float — для публикации в реестр."""
    lo, hi = res["ci"]
    return (float(lo), float(hi))


ci_at_nmax = publish("ci_at_nmax", ci_pair(at_nmax), "ci:pp2")
effect_full = publish("effect_full", float(full["effect"]), "pp2")
ci_full = publish("ci_full", ci_pair(full), "ci:pp2")
optimism_se = publish("optimism_se", float((diff_k[s] - at_nmax["effect"]) / se_k[s]), "f2")
if abs(optimism_se) <= 2.0:
    optimism_phrase = f"в пределах двух SE от оценки конца окна (разница {optimism_se:.2f} SE)"
else:
    optimism_phrase = f"{'выше' if optimism_se > 0 else 'ниже'} оценки конца окна на {abs(optimism_se):.2f} SE"
publish("optimism_phrase", optimism_phrase, "str")

trajectory = cum[["день", "n_a", "n_b", "эффект", "se", "z"]].copy()
trajectory["граница"] = b_k
trajectory["взгляд"] = (trajectory["день"] >= min_days) & (trajectory["день"] <= days_window)
trajectory["пересёк"] = crossed_k.tolist() + [False] * (days_total - days_window)
trajectory["за окном"] = trajectory["день"] > days_window
stop_table = pd.DataFrame([
    {"величина": "день пересечения границы", "значение": f"{cross_day}"},
    {"величина": "день остановки по границе (взгляды с дня минимальной длительности)", "значение": f"{stop_day_gst}"},
    {"величина": "первый день с доказанным неухудшением", "значение": f"{ni_day}"},
    {"величина": "первый день с сигналом вреда (односторонний mSPRT)", "значение": "нет" if harm_day == 0 else f"{harm_day}"},
    {"величина": "день остановки по правилу", "значение": f"{stop_day} — последним сработало: {last_condition}"},
    {"величина": "накопленный объём в день остановки", "значение": f"{n_stop}"},
    {"величина": "оценка в день остановки", "значение": f"{effect_stop:.4f} (SE {se_stop:.4f}); z {z_stop:.2f} против границы {b_stop:.2f}"},
    {"величина": "наивный интервал в день остановки", "значение": f"[{ci_naive_stop[0]:.4f}; {ci_naive_stop[1]:.4f}]"},
    {"величина": "повторный интервал в день остановки", "значение": f"[{ci_repeat_stop[0]:.4f}; {ci_repeat_stop[1]:.4f}]"},
    {"величина": "всегда-валидный интервал в день остановки", "значение": f"[{ci_cs_stop[0]:.4f}; {ci_cs_stop[1]:.4f}]"},
    {"величина": "всегда-валидный p-value в день остановки", "значение": f"{p_always_stop:.3f}; mSPRT остановился бы в день "
                                                                         f"{'—' if tau_msprt == 0 else tau_msprt}"},
    {"величина": "верхняя граница по контрольной метрике в день остановки", "значение": f"{ni_upper_stop:.4f} против границы {ni_margin:.4f}"},
])
wait_table = pd.DataFrame([
    {"оценка": "день остановки (повторный интервал)", "эффект": f"{effect_stop:.4f}",
     "интервал": f"[{ci_repeat_stop[0]:.4f}; {ci_repeat_stop[1]:.4f}]", "правило": f"день {stop_day}"},
    {"оценка": "конец окна (фиксированный анализ)", "эффект": f"{effect_at_nmax:.4f}",
     "интервал": f"[{ci_at_nmax[0]:.4f}; {ci_at_nmax[1]:.4f}]", "правило": f"день {days_window}"},
    {"оценка": "весь лог (фиксированный анализ)", "эффект": f"{effect_full:.4f}",
     "интервал": f"[{ci_full[0]:.4f}; {ci_full[1]:.4f}]", "правило": f"день {days_total}"},
])
print(f"K1: пересечение в день {cross_day}, по правилу с минимальной длительностью {stop_day_gst}, неухудшение с дня {ni_day}; "
      f"остановка в день {stop_day} ({last_condition}); оценка {effect_stop:.4f} (z {z_stop:.2f} ≥ {b_stop:.2f}), "
      f"всегда-валидный p {p_always_stop:.3f}, mSPRT — день {tau_msprt or '—'}; конец окна {effect_at_nmax:.4f}, "
      f"весь лог {effect_full:.4f}; завышение {optimism_se:.2f} SE")
trajectory, stop_table, wait_table
