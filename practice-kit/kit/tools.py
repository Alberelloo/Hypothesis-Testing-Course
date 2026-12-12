# Инструменты каркаса: готовые функции. Вход — параметры плана и счётчики, выход — числа и вердикты по границе.
# Решение даёт правило плана (apply_decision_rule), а не сам тест. Только стандартная библиотека.
import math
from statistics import NormalDist

_NORM = NormalDist()
_SQRT2 = math.sqrt(2.0)


def sample_size(p_base, mde_abs, share_b, alpha=0.05, power=0.8):
    """Размер выборки (обе группы вместе): двусторонний z-тест замечает MDE с заданной мощностью.

    Нормальная аппроксимация для двух долей: при H0 — объединённая оценка дисперсии, при H1 — без объединения.
    Доля группы B в выборке — `share_b`; при неравном сплите выборка нужна больше.
    """
    z_a = _NORM.inv_cdf(1.0 - alpha / 2.0)
    z_p = _NORM.inv_cdf(power)
    s_a, s_b = 1.0 - share_b, share_b
    p_a, p_b = p_base, p_base + mde_abs
    pooled = s_a * p_a + s_b * p_b
    under_h0 = math.sqrt(pooled * (1.0 - pooled) * (1.0 / s_a + 1.0 / s_b))
    under_h1 = math.sqrt(p_a * (1.0 - p_a) / s_a + p_b * (1.0 - p_b) / s_b)
    return math.ceil(((z_a * under_h0 + z_p * under_h1) / mde_abs) ** 2)


def _diff_props(x_a, n_a, x_b, n_n):
    """Доли групп, эффект (B − A), стандартные ошибки с объединением (H0) и без (для интервала)."""
    p_a, p_b = x_a / n_a, x_b / n_n
    pooled = (x_a + x_b) / (n_a + n_n)
    se0 = math.sqrt(pooled * (1.0 - pooled) * (1.0 / n_a + 1.0 / n_n))
    se1 = math.sqrt(p_a * (1.0 - p_a) / n_a + p_b * (1.0 - p_b) / n_n)
    return p_a, p_b, p_b - p_a, se0, se1


def z_test_props(x_a, n_a, x_b, n_b, alpha=0.05, alternative="two-sided"):
    """z-тест двух долей: эффект B − A, доверительный интервал уровня 1 − alpha, z и p-value.

    Статистика — разность долей, делённая на стандартную ошибку с объединённой оценкой доли при H0;
    интервал считается по стандартной ошибке без объединения, поэтому у границы решения p-value и интервал
    могут разойтись. Сторона альтернативы задаётся планом: "two-sided" | "greater" (рост в B) | "less".
    """
    p_a, p_b, effect, se0, se1 = _diff_props(x_a, n_a, x_b, n_b)
    z = effect / se0
    if alternative == "two-sided":
        p_value = math.erfc(abs(z) / _SQRT2)
        z_crit = _NORM.inv_cdf(1.0 - alpha / 2.0)
    elif alternative == "greater":
        p_value = 0.5 * math.erfc(z / _SQRT2)
        z_crit = _NORM.inv_cdf(1.0 - alpha)
    elif alternative == "less":
        p_value = 0.5 * math.erfc(-z / _SQRT2)
        z_crit = _NORM.inv_cdf(1.0 - alpha)
    else:
        raise ValueError(f"alternative = {alternative!r}: допустимы two-sided, greater, less")
    return {"p_a": p_a, "p_b": p_b, "effect": effect, "relative": effect / p_a, "se": se1, "z": z,
            "ci": (effect - z_crit * se1, effect + z_crit * se1), "p_value": p_value}


def ni_test(x_a, n_a, x_b, n_b, margin, alpha=0.05):
    """Проверка неухудшения по контрольной метрике: вред — рост доли в B.

    Возвращает p-value одностороннего теста на вред, верхнюю границу одностороннего интервала уровня
    1 − alpha, p-value против «вред не меньше границы» и вердикт: неухудшение доказано, если верхняя
    граница не выше `margin`. Граница — параметр плана, её фиксируют до запуска.
    """
    p_a, p_b, effect, _se0, se = _diff_props(x_a, n_a, x_b, n_b)
    z_harm = effect / se
    p_harm = 0.5 * math.erfc(z_harm / _SQRT2)
    upper = effect + _NORM.inv_cdf(1.0 - alpha) * se
    p_ni = 0.5 * math.erfc((margin - effect) / se / _SQRT2)
    return {"p_a": p_a, "p_b": p_b, "effect": effect, "se": se, "p_harm": p_harm,
            "upper": upper, "p_ni": p_ni, "proven": bool(upper <= margin)}


def z_test_means(mean_a, var_a, n_a, mean_b, var_b, n_b, alpha=0.05):
    """Сравнение двух средних по нормальной аппроксимации (ЦПТ): разность B − A, интервал, z и p-value.

    Для среднего чека это нормальная аппроксимация к критерию Уэлча: при десятках тысяч наблюдений
    квантили t- и нормального распределений совпадают в используемой точности. Выборочные дисперсии —
    несмещённые (ddof = 1).
    """
    effect = mean_b - mean_a
    se = math.sqrt(var_a / n_a + var_b / n_b)
    z = effect / se
    z_crit = _NORM.inv_cdf(1.0 - alpha / 2.0)
    return {"mean_a": mean_a, "mean_b": mean_b, "effect": effect, "relative": effect / mean_a, "se": se,
            "z": z, "ci": (effect - z_crit * se, effect + z_crit * se),
            "p_value": math.erfc(abs(z) / _SQRT2)}


def apply_decision_rule(primary, ni, alpha):
    """Правило решения из плана: код "rollout" или "hold".

    Выкатываем, только если по основной метрике эффект значим (двусторонний p-value ниже alpha) и его
    доверительный интервал лежит выше нуля, а по контрольной метрике неухудшение доказано (верхняя граница
    одностороннего интервала не выше границы плана). Иначе — не выкатываем; причину называет отчёт.
    """
    primary_ok = primary["p_value"] < alpha and primary["ci"][0] > 0.0
    return "rollout" if primary_ok and ni["proven"] else "hold"


DECISION_TEXT = {"hold": "не выкатывать (hold)", "rollout": "выкатывать (rollout)"}


def format_number(value, fmt):
    """Число → текст тетради по формату реестра: один формат для numbers.json и плейсхолдеров вида «n.<ключ>».

    `int` — целое; `f<d>` — `d` знаков после запятой; `p<d>` — p-value с `<d>` значащими цифрами, ниже порога —
    «<порог»; `pp<d>`, `pct<d>` — ×100 с единицей (процентные пункты, проценты) и `d` знаками; `ci:<формат>` —
    интервал «[a; b]»; `decision` — текст правила плана; `str` — как есть.
    """
    if fmt == "str":
        return str(value)
    if fmt == "decision":
        return DECISION_TEXT[str(value)]
    if fmt == "int":
        return str(int(round(float(value))))
    if fmt.startswith("ci:"):
        inner, unit = fmt[3:], ""
        if inner.startswith("pp"):            # единица — одна на весь интервал
            inner, unit = inner[2:], " п.п."
        elif inner.startswith("pct"):
            inner, unit = inner[3:], " %"
        parts = []
        for part in value:
            parts.append(f"{part * 100:.{int(inner)}f}" if unit else f"{part:.{int(inner[1:])}f}")
        return "[" + "; ".join(parts) + "]" + unit
    if fmt.startswith("pp"):
        return f"{float(value) * 100.0:.{int(fmt[2:])}f} п.п."
    if fmt.startswith("pct"):
        return f"{float(value) * 100.0:.{int(fmt[3:])}f} %"
    if fmt.startswith("p"):
        digits = int(fmt[1:])
        floor = 10.0 ** (-digits)
        if 0.0 < float(value) < floor:
            return "<" + format_number(floor, f"f{digits}")
        return f"{float(value):.{digits}g}"
    if fmt.startswith("f"):
        return f"{float(value):.{int(fmt[1:])}f}"
    raise ValueError(f"формат {fmt!r}: допустимы int, f<d>, p<d>, pp<d>, pct<d>, ci:<формат>, decision, str")
