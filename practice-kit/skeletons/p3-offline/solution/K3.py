"""Эталон шага K3 «Решение и регламент» — каркас p3-offline, тип шага decide.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: эффект и окупаемость (K1), баланс, контрольная метрика и ITT (K2), план (D1).
Артефакт: отчёт владельцу и таблица регламента.
Инструменты: DECISION_TEXT.
Проверки: check/K3.py — decision_follows_rule, report_matches_key, regulation_consistent.
"""
NUMBERS = (
    "decision",
    "primary_ok",
    "payback_met",
    "ni_ok_stop",
    "order_units_point",
    "order_units_lb",
    "order_units_threshold",
    "units_phrase_point",
    "units_phrase_lb",
    "next_step",
    "regulation_rules",
)

# Правило плана: значимость и положительная нижняя граница, окупаемость по нижней границе, неухудшение
primary_ok_bool = bool(primary["p_value"] < alpha and float(primary["ci"][0]) > 0.0)
payback_ok_bool = bool(float(primary["ci"][0]) > breakeven)
ni_ok_bool = bool(ni["proven"])
decision = "rollout" if (primary_ok_bool and payback_ok_bool and ni_ok_bool) else "hold"
publish("decision", decision, "decision")
primary_ok = "да" if primary_ok_bool else "нет"
payback_met = "да" if payback_ok_bool else "нет"
ni_ok_stop = "да" if ni_ok_bool else "нет"
publish("primary_ok", primary_ok, "str")
publish("payback_met", payback_met, "str")
publish("ni_ok_stop", ni_ok_stop, "str")

# Эффект в единицах владельца: заказы в день при полном потоке — по точечной оценке и по нижней границе
per_day_k3 = int(plan["users_per_day"])
units_point = int(round(float(primary["effect"]) * per_day_k3))
units_lb = int(round(float(primary["ci"][0]) * per_day_k3))
units_threshold = int(round(float(breakeven) * per_day_k3))
order_units_point = publish("order_units_point", units_point, "int")
order_units_lb = publish("order_units_lb", units_lb, "int")
order_units_threshold = publish("order_units_threshold", units_threshold, "int")


def orders_phrase(count):
    """Число с согласованным словом: заказ, заказа, заказов."""
    tail, hundred = count % 10, count % 100
    if tail == 1 and hundred != 11:
        return f"{count} заказ"
    if 2 <= tail <= 4 and not 12 <= hundred <= 14:
        return f"{count} заказа"
    return f"{count} заказов"


publish("units_phrase_point", orders_phrase(units_point) + " в день", "str")
publish("units_phrase_lb", orders_phrase(units_lb) + " в день", "str")
units_phrase_point = orders_phrase(units_point) + " в день"
units_phrase_lb = orders_phrase(units_lb) + " в день"

if decision == "rollout":
    next_step = "раскатывать поэтапно; на полной волне следить за основной и контрольной метрикой по правилу плана"
else:
    next_step = ("не выкатывать: окупаемость по нижней границе интервала не доказана, неухудшение по контрольной "
                 "метрике не доказано; следующий шаг — новый план с достижимым порогом окупаемости и границей "
                 "неухудшения; текущий тест не продлевать")
publish("next_step", next_step, "str")

conditions = pd.DataFrame([
    {"условие": "основная метрика значима и нижняя граница интервала выше нуля",
     "выполнено": "да" if primary_ok_bool else "нет",
     "основание": f"p {primary['p_value']:.3g}, интервал [{primary['ci'][0]:.4f}; {primary['ci'][1]:.4f}]"},
    {"условие": "нижняя граница интервала выше порога окупаемости",
     "выполнено": "да" if payback_ok_bool else "нет",
     "основание": f"нижняя граница {primary['ci'][0]:.4f} против порога {breakeven:.4f}"},
    {"условие": "неухудшение по контрольной метрике доказано",
     "выполнено": "да" if ni_ok_bool else "нет",
     "основание": f"верхняя граница {ni['upper']:.4f} против границы {plan['ni_margin']:.4f}"},
])
report = pd.DataFrame([
    {"раздел": "Решение", "содержание": f"{DECISION_TEXT[decision]}; условие окупаемости — "
                                        f"{'выполнено' if payback_ok_bool else 'не выполнено'}, "
                                        f"условие неухудшения — {'выполнено' if ni_ok_bool else 'не выполнено'}"},
    {"раздел": "Основание", "содержание": f"эффект конверсии {primary['effect']:.4f} с интервалом "
                                          f"[{primary['ci'][0]:.4f}; {primary['ci'][1]:.4f}]; нижняя граница "
                                          f"({orders_phrase(units_lb)} в день) против порога окупаемости "
                                          f"({orders_phrase(units_threshold)} в день); точечная оценка — "
                                          f"{orders_phrase(units_point)} в день; контрольная метрика: верхняя граница "
                                          f"{ni['upper']:.4f} против {plan['ni_margin']:.4f}"},
    {"раздел": "Условия", "содержание": "единица анализа — пользователь; сопоставимость платформы проверена до "
                                        "воздействия; исключение пользователей с ошибкой оплаты не является основной "
                                        "оценкой; порог окупаемости зафиксирован до данных"},
    {"раздел": "Следующий шаг", "содержание": next_step},
])
regulation = pd.DataFrame([
    {"правило": "единица анализа", "разрешено": "одно число на пользователя",
     "запрещено": "считать сессии одного пользователя независимыми", "основание": "рандомизация по пользователю"},
    {"правило": "сопоставимость групп", "разрешено": "проверять признаки до воздействия: платформа, неделя входа, PSI",
     "запрещено": "исключать пользователей по признаку после воздействия", "основание": "баланс до воздействия и ITT"},
    {"правило": "порог окупаемости", "разрешено": "сравнивать с порогом нижнюю границу интервала",
     "запрещено": "менять порог после данных и сравнивать порог с p-value", "основание": "порог фиксируется до данных"},
    {"правило": "контрольная метрика", "разрешено": "читать неухудшение по верхней границе одностороннего интервала",
     "запрещено": "объявлять неухудшение по незначимому p-value", "основание": "незначимо не означает безопасно"},
    {"правило": "решение и следующий шаг", "разрешено": "решение по правилу плана; при отказе — новый план",
     "запрещено": "продлевать текущий тест без нового плана и выкатывать по значимости",
     "основание": "правило решения плана"},
])
regulation_rules = publish("regulation_rules", len(regulation), "int")
print(f"K3: {DECISION_TEXT[decision]} — значимость {'да' if primary_ok_bool else 'нет'}, окупаемость "
      f"{'да' if payback_ok_bool else 'нет'}, неухудшение {'да' if ni_ok_bool else 'нет'}; по нижней границе "
      f"{orders_phrase(units_lb)} в день против порога {orders_phrase(units_threshold)} в день, "
      f"точечная оценка {orders_phrase(units_point)} в день; {next_step}")
conditions, report, regulation
