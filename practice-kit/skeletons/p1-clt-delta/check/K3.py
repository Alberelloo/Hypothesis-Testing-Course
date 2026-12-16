"""Машинные проверки шага K3 «Какой ДИ отдать в библиотеку метрик» — каркас p1-clt-delta,
тип шага decide.

report_sections     — в письменном решении четыре непустых раздела формата «Решение → основание → условия →
                      следующий шаг».
decision_consistent — минимальные объёмы согласованы с картой покрытия; решение называет дельта-метод и
                      кластерный бутстреп, запрещает наивный расчёт по сессиям.
"""
LEVEL = 0.95
TITLES = ["Решение", "Основание", "Условия", "Следующий шаг"]

# report_sections
lines = decision_text.splitlines()
headings = [line[3:].strip() for line in lines if line.startswith("## ")]
assert decision_sections == 4, "report_sections: разделов не четыре"
assert headings == TITLES, f"report_sections: заголовки разделов не совпадают с форматом: {headings}"
for i, title in enumerate(TITLES):
    start = next(j for j, line in enumerate(lines) if line.strip() == f"## {title}")
    end = next((j for j in range(start + 1, len(lines)) if lines[j].startswith("## ")), len(lines))
    body = "\n".join(lines[start + 1:end]).strip()
    assert body, f"report_sections: раздел «{title}» пуст"
assert set(library_table.columns) == {"метрика", "процедура", "минимальный n", "условие применимости",
                                      "запрещённый приём"}, "report_sections: в таблице решения не те столбцы"
assert len(library_table) == 3, "report_sections: в таблице решения не три типа метрик"

# decision_consistent
def _first_n(metric, method, mcse):
    part = coverage_table[(coverage_table["metric"] == metric) & (coverage_table["method"] == method)]
    part = part.sort_values("n")
    ok = part[(part["coverage"] - LEVEL).abs() <= 3.0 * mcse]
    assert len(ok) > 0, f"decision_consistent: нет объёма в допуске для {metric}/{method}"
    return int(ok["n"].iloc[0])


assert n_min_value == _first_n("value", "normal", coverage_mcse), "decision_consistent: порог value не из покрытия"
assert n_min_ratio == _first_n("ratio", "delta_cluster", coverage_mcse), "decision_consistent: порог ratio не из покрытия"
assert n_min_q == _first_n("percentile", "bootstrap_cluster", coverage_mcse_q), \
    "decision_consistent: порог перцентиля не из покрытия"
assert n_min_all == max(n_min_value, n_min_ratio, n_min_q), "decision_consistent: общий порог не максимум"
assert n_min_value > n_small and n_min_ratio > n_small, \
    "decision_consistent: порог не отсекает малое n, на котором покрытие недобирало"
assert "дельта-метод" in decision_text and "кластерный бутстреп" in decision_text, \
    "decision_consistent: в решении не названы дельта-метод или кластерный бутстреп"
assert "наивный расчёт по сессиям" in decision_text.lower() and "не отдаём" in decision_text.lower(), \
    "decision_consistent: решение не запрещает наивный расчёт по сессиям"

print("K3: решение из четырёх разделов; минимальные объёмы согласованы с картой покрытия; запреты названы")
