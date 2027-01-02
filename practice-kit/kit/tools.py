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

# ---- P1-05: инструменты сценария предоплаты (в преамбуле только у кейсов ecom-prepay/1).
# ---- До этого маркера build.py обрезает tools.py для преамбул П2–П7 и прежних кейсов — инвариант I11.
# ---- P1-09: инструменты П1 (типизированные). В преамбуле П1 — блок целиком, без легаси-функций выше маркера.
# Копии `sample_size`/`format_number` здесь — потому что I11 P1-05: выше маркера — байты П2–П7; эквивалентность
# копий легаси-функциям закрыта тестом tests/test_P1_09_tools.py.
from typing import Literal, NamedTuple, Sequence

DECISION_TEXT = {"hold": "не выкатывать (hold)", "rollout": "выкатывать (rollout)"}


def sample_size(p_base: float, mde_abs: float, share_b: float, alpha: float = 0.05, power: float = 0.8) -> int:
    """Размер выборки (обе группы вместе): двусторонний z-тест замечает MDE с заданной мощностью.

    Нормальная аппроксимация для двух долей: при H0 — объединённая оценка дисперсии, при H1 — без объединения.
    Доля группы B в выборке — `share_b`; при неравном сплите выборка нужна больше.

    Аргументы:
        p_base — базовая доля (группа A).
        mde_abs — минимальный обнаруживаемый эффект в абсолютных долях.
        share_b — доля группы B в выборке, в (0, 1).
        alpha — уровень значимости, в (0, 1).
        power — мощность, в (0, 1).

    Возвращает:
        Размер выборки (обе группы вместе), целое число.

    Вызывает:
        ValueError — mde_abs <= 0; share_b вне (0, 1); alpha или power вне (0, 1).
    """
    if mde_abs <= 0:
        raise ValueError("mde_abs должен быть > 0")
    if not 0.0 < share_b < 1.0:
        raise ValueError("share_b должен быть в (0, 1)")
    if not 0.0 < alpha < 1.0 or not 0.0 < power < 1.0:
        raise ValueError("alpha и power должны быть в (0, 1)")
    z_a = _NORM.inv_cdf(1.0 - alpha / 2.0)
    z_p = _NORM.inv_cdf(power)
    s_a, s_b = 1.0 - share_b, share_b
    p_a, p_b = p_base, p_base + mde_abs
    pooled = s_a * p_a + s_b * p_b
    under_h0 = math.sqrt(pooled * (1.0 - pooled) * (1.0 / s_a + 1.0 / s_b))
    under_h1 = math.sqrt(p_a * (1.0 - p_a) / s_a + p_b * (1.0 - p_b) / s_b)
    return math.ceil(((z_a * under_h0 + z_p * under_h1) / mde_abs) ** 2)


def var_ratio_delta(x: Sequence[float], y: Sequence[float]) -> tuple[float, float]:
    """Дельта-метод для отношения сумм: r̂ = Σx / Σy и Var(r̂) по паре (X_i, Y_i) на уровне единицы.

    Явная форма: Var(r̂) = (s_X²/Ȳ² − 2·X̄·s_XY/Ȳ³ + X̄²·s_Y²/Ȳ⁴)/n; выборочные (ко)дисперсии — ddof = 1.
    Условия: пары независимы и одинаково распределены; n достаточно для ЦПТ вектора средних (X̄, Ȳ);
    μ_Y > 0. Возвращает (r̂, Var(r̂)).

    Аргументы:
        x — числители на уровне наблюдения.
        y — знаменатели той же длины (n >= 2).

    Возвращает:
        Кортеж (r̂, Var(r̂)).

    Вызывает:
        ValueError — длины не совпадают или n < 2; среднее знаменателя равно нулю.
    """
    n = len(x)
    if n != len(y) or n < 2:
        raise ValueError("var_ratio_delta: нужны два массива одинаковой длины, n >= 2")
    xs, ys = [], []
    for v in x:
        xs.append(float(v))
    for v in y:
        ys.append(float(v))
    mx, my = sum(xs) / n, sum(ys) / n
    if my == 0.0:
        raise ValueError("var_ratio_delta: среднее знаменателя должно быть положительным (μ_Y > 0)")
    sxx = syy = sxy = 0.0
    for i in range(n):
        dx, dy = xs[i] - mx, ys[i] - my
        sxx += dx * dx
        syy += dy * dy
        sxy += dx * dy
    sxx, syy, sxy = sxx / (n - 1), syy / (n - 1), sxy / (n - 1)
    var = (sxx / my ** 2 - 2.0 * mx * sxy / my ** 3 + mx ** 2 * syy / my ** 4) / n
    return sum(xs) / sum(ys), var


class RatioStats(NamedTuple):
    """Компоненты дисперсии отношения сумм: для таблицы дельта-метода шага A1."""

    r: float
    var: float
    n: int
    mean_x: float
    mean_y: float
    var_x: float
    var_y: float
    cov_xy: float


def ratio_delta_stats(x: Sequence[float], y: Sequence[float]) -> RatioStats:
    """Компоненты дисперсии отношения сумм: для таблицы дельта-метода шага A1.

    Повторяет циклы `var_ratio_delta` в том же порядке: r и var совпадают с ней побайтно; добавляет
    средние, выборочные дисперсии (ddof = 1) и ковариацию.

    Аргументы:
        x — числители на уровне наблюдения.
        y — знаменатели той же длины (n >= 2).

    Возвращает:
        RatioStats: r, var, n, mean_x, mean_y, var_x, var_y, cov_xy.

    Вызывает:
        ValueError — длины не совпадают или n < 2; среднее знаменателя равно нулю.
    """
    n = len(x)
    if n != len(y) or n < 2:
        raise ValueError("var_ratio_delta: нужны два массива одинаковой длины, n >= 2")
    xs, ys = [], []
    for v in x:
        xs.append(float(v))
    for v in y:
        ys.append(float(v))
    mx, my = sum(xs) / n, sum(ys) / n
    if my == 0.0:
        raise ValueError("var_ratio_delta: среднее знаменателя должно быть положительным (μ_Y > 0)")
    sxx = syy = sxy = 0.0
    for i in range(n):
        dx, dy = xs[i] - mx, ys[i] - my
        sxx += dx * dx
        syy += dy * dy
        sxy += dx * dy
    sxx, syy, sxy = sxx / (n - 1), syy / (n - 1), sxy / (n - 1)
    var = (sxx / my ** 2 - 2.0 * mx * sxy / my ** 3 + mx ** 2 * syy / my ** 4) / n
    return RatioStats(sum(xs) / sum(ys), var, n, mx, my, sxx, syy, sxy)


def effect_estimate(
    group_a: Sequence[float] | tuple[Sequence[float], Sequence[float]],
    group_b: Sequence[float] | tuple[Sequence[float], Sequence[float]],
    *,
    metric: Literal["share", "ratio"] = "share",
    alpha: float = 0.05,
    alternative: Literal["two-sided", "greater", "less"] = "two-sided",
    margin: float | None = None,
    test: Literal["superiority", "non-inferiority"] = "superiority",
) -> dict[str, float | int | bool | str | None | tuple[float | None, float | None]]:
    """Оценка эффекта B − A: доля или отношение сумм, двусторонний/односторонний тест, интервал, неухудшение.

    Для доли группы — массивы 0/1 по наблюдениям; для отношения — пары (x, y) одинаковой длины.
    Статистика z для долей — по объединённой стандартной ошибке при H0, интервал и неухудшение —
    по стандартной ошибке без объединения. Возвращает словарь с ключами в фиксированном порядке:
    n_a, n_b, estimate_a, estimate_b, effect, relative, se, se_null, z, test, alternative, margin,
    p_value, p_harm, p_ni, bound, ci, proven.

    Аргументы:
        group_a — наблюдения группы A: доли (0/1) или пара (x, y).
        group_b — наблюдения группы B: доли (0/1) или пара (x, y).
        metric — "share" (доля) или "ratio" (отношение сумм).
        alpha — уровень значимости, в (0, 1).
        alternative — "two-sided" | "greater" (рост в B) | "less" (снижение в B).
        margin — граница плана δ в единицах метрики; обязательна для non-inferiority.
        test — "superiority" (H0: эффект = 0) или "non-inferiority" (H0: вред >= δ).

    Возвращает:
        Словарь: n_a, n_b (int); estimate_a, estimate_b; effect = estimate_b − estimate_a;
        relative = effect / estimate_a; se — без объединения; se_null — при H0 (share — объединённая,
        ratio — = se); z = effect / se_null; test, alternative, margin; p_value (или None);
        p_harm, p_ni, bound (только non-inferiority, иначе None); ci — кортеж границ (None — открытая
        сторона); proven — bool.

    Вызывает:
        ValueError — пустая группа; значения доли вне {0, 1}; длины пар не совпадают или < 2;
        среднее знаменателя = 0; alpha вне (0, 1); неизвестные metric/alternative/test;
        margin is None при non-inferiority; alternative="two-sided" при non-inferiority.
        ZeroDivisionError — relative при estimate_a == 0.

    Условия: наблюдения независимы, n достаточно для нормального приближения, μ_Y > 0 для отношения;
    статистика для долей — по объединённой SE при H0, интервал — без объединения, поэтому у границы
    решения p-value и интервал могут разойтись.
    """
    if metric not in ("share", "ratio"):
        raise ValueError(f"metric = {metric!r}: допустимы share, ratio")
    if alternative not in ("two-sided", "greater", "less"):
        raise ValueError(f"alternative = {alternative!r}: допустимы two-sided, greater, less")
    if test not in ("superiority", "non-inferiority"):
        raise ValueError(f"test = {test!r}: допустимы superiority, non-inferiority")
    if not 0.0 < alpha < 1.0:
        raise ValueError(f"alpha = {alpha!r}: допустимо (0, 1)")
    if test == "non-inferiority":
        if alternative == "two-sided":
            raise ValueError("non-inferiority: допустимы alternative greater, less (two-sided нельзя)")
        if margin is None:
            raise ValueError("non-inferiority: нужна margin — граница плана δ в единицах метрики")
    if metric == "share":
        n_a, n_b = len(group_a), len(group_b)
        if n_a == 0 or n_b == 0:
            raise ValueError("share: пустая группа — нужны наблюдения 0/1 в обеих группах")
        for value in list(group_a) + list(group_b):
            if value not in (0, 1):
                raise ValueError("share: значение доли %r вне {0, 1} — допустимы только 0 и 1" % (value,))
        x_a, x_b = sum(group_a), sum(group_b)
        estimate_a = x_a / n_a
        estimate_b = x_b / n_b
        pooled = (x_a + x_b) / (n_a + n_b)
        se_null = math.sqrt(pooled * (1.0 - pooled) * (1.0 / n_a + 1.0 / n_b))
        se = math.sqrt(estimate_a * (1.0 - estimate_a) / n_a + estimate_b * (1.0 - estimate_b) / n_b)
    else:
        try:
            xa, ya = group_a
            xb, yb = group_b
        except (TypeError, ValueError):
            raise ValueError("ratio: группы — пары (x, y) одинаковой длины >= 2") from None
        if len(xa) != len(ya) or len(xb) != len(yb) or len(xa) < 2 or len(xb) < 2:
            raise ValueError("ratio: длины пар должны совпадать и быть >= 2: допустимы пары равной длины")
        n_a, n_b = len(xa), len(xb)
        estimate_a, var_a = var_ratio_delta(xa, ya)
        estimate_b, var_b = var_ratio_delta(xb, yb)
        se = math.sqrt(var_a + var_b)
        se_null = se
    effect = estimate_b - estimate_a
    relative = effect / estimate_a
    z = effect / se_null
    z_crit = _NORM.inv_cdf(1.0 - alpha / 2.0) if alternative == "two-sided" else _NORM.inv_cdf(1.0 - alpha)
    p_value = None
    p_harm = None
    p_ni = None
    bound = None
    if test == "superiority":
        if alternative == "two-sided":
            p_value = math.erfc(abs(z) / _SQRT2)
            ci = (effect - z_crit * se, effect + z_crit * se)
            proven = bool(p_value < alpha and ci[0] > 0.0)
        elif alternative == "greater":
            p_value = 0.5 * math.erfc(z / _SQRT2)
            ci = (effect - z_crit * se, None)
            proven = bool(p_value < alpha and ci[0] > 0.0)
        else:
            p_value = 0.5 * math.erfc(-z / _SQRT2)
            ci = (None, effect + z_crit * se)
            proven = bool(p_value < alpha and ci[1] < 0.0)
    else:
        z_harm = effect / se
        if alternative == "greater":
            p_harm = 0.5 * math.erfc(z_harm / _SQRT2)
            bound = effect + _NORM.inv_cdf(1.0 - alpha) * se
            p_ni = 0.5 * math.erfc((margin - effect) / se / _SQRT2)
            proven = bool(bound <= margin)
            ci = (None, bound)
        else:
            p_harm = 0.5 * math.erfc(-effect / se / _SQRT2)
            bound = effect - _NORM.inv_cdf(1.0 - alpha) * se
            p_ni = 0.5 * math.erfc((effect - margin) / se / _SQRT2)
            proven = bool(bound >= margin)
            ci = (bound, None)
    return {
        "n_a": n_a,
        "n_b": n_b,
        "estimate_a": estimate_a,
        "estimate_b": estimate_b,
        "effect": effect,
        "relative": relative,
        "se": se,
        "se_null": se_null,
        "z": z,
        "test": test,
        "alternative": alternative,
        "margin": margin,
        "p_value": p_value,
        "p_harm": p_harm,
        "p_ni": p_ni,
        "bound": bound,
        "ci": ci,
        "proven": proven,
    }


def format_number(value: float | int | str, fmt: str) -> str:
    """Число → текст тетради по формату реестра: один формат для numbers.json и плейсхолдеров вида «n.<ключ>».

    `int` — целое; `f<d>` — `d` знаков после запятой; `p<d>` — p-value с `<d>` значащими цифрами, ниже порога —
    «<порог»; `pp<d>`, `pct<d>` — ×100 с единицей (процентные пункты, проценты) и `d` знаками; `ci:<формат>` —
    интервал «[a; b]»; `decision` — текст правила плана; `str` — как есть; `rub<d>` — рубли с `d` знаками
    и пробелом между разрядами.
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
    if fmt.startswith("rub"):
        return f"{float(value):,.{int(fmt[3:])}f}".replace(",", " ") + " ₽"
    if fmt.startswith("p"):
        digits = int(fmt[1:])
        floor = 10.0 ** (-digits)
        if 0.0 < float(value) < floor:
            return "<" + format_number(floor, f"f{digits}")
        return f"{float(value):.{digits}g}"
    if fmt.startswith("f"):
        return f"{float(value):.{int(fmt[1:])}f}"
    raise ValueError(f"формат {fmt!r}: допустимы int, f<d>, p<d>, pp<d>, pct<d>, rub<d>, ci:<формат>, decision, str")

# ---- PF-2-1: типизированные копии инструментов каркаса p2-checkout (в преамбуле только у кейсов на скелете p2-checkout).
# ---- PF-2-1: типизированные инструменты П2
# P2-01 §10.1: типизированные копии легаси-функций выше маркера P1-05; имена совпадают намеренно —
# каркас p2-checkout (/4) собирает преамбулу из этих сегментов, легаси-каркасы /1–/3 — из легаси-блока.
# Эквивалентность легаси-формулам — tests/test_PF_2_tools.py.
from typing import Literal


def _diff_props(x_a: int, n_a: int, x_b: int, n_n: int) -> tuple[float, float, float, float, float]:
    """Доли групп, эффект (B − A), стандартные ошибки с объединением (H0) и без (для интервала)."""
    p_a, p_b = x_a / n_a, x_b / n_n
    pooled = (x_a + x_b) / (n_a + n_n)
    se0 = math.sqrt(pooled * (1.0 - pooled) * (1.0 / n_a + 1.0 / n_n))
    se1 = math.sqrt(p_a * (1.0 - p_a) / n_a + p_b * (1.0 - p_b) / n_n)
    return p_a, p_b, p_b - p_a, se0, se1


def z_test_props(x_a: int, n_a: int, x_b: int, n_b: int, alpha: float = 0.05,
                 alternative: Literal["two-sided", "greater", "less"] = "two-sided"
                 ) -> dict[str, float | tuple[float, float]]:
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


def ni_test(x_a: int, n_a: int, x_b: int, n_b: int, margin: float, alpha: float = 0.05
            ) -> dict[str, float | bool]:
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


def z_test_means(mean_a: float, var_a: float, n_a: int, mean_b: float, var_b: float, n_b: int,
                 alpha: float = 0.05) -> dict[str, float | tuple[float, float]]:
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


def apply_decision_rule(primary: dict[str, float | tuple[float, float]], ni: dict[str, float | bool],
                        alpha: float) -> Literal["rollout", "hold"]:
    """Правило решения из плана: код "rollout" или "hold".

    Выкатываем, только если по основной метрике эффект значим (двусторонний p-value ниже alpha) и его
    доверительный интервал лежит выше нуля, а по контрольной метрике неухудшение доказано (верхняя граница
    одностороннего интервала не выше границы плана). Иначе — не выкатываем; причину называет отчёт.
    """
    primary_ok = primary["p_value"] < alpha and primary["ci"][0] > 0.0
    return "rollout" if primary_ok and ni["proven"] else "hold"


# ---- PF-3-1: типизированные инструменты П3 (в преамбуле только у кейсов на скелете p3-offline).
# P3-01 §10.1: новый блок после блока П2; существующие сегменты и их байты не меняются.


def power_at_volume(n_a: int, n_b: int, p_pool: float, delta: float, alpha: float = 0.05) -> float:
    """Мощность двустороннего z-теста двух долей при заданных объёмах групп и истинном эффекте delta (B − A).

    Нормальная аппроксимация: мощность = Φ(delta/SE − z_{1−α/2}) + Φ(−delta/SE − z_{1−α/2}), где SE —
    стандартная ошибка разности долей по объединённой доле p_pool при объёмах n_a и n_b. Второе слагаемое —
    дальний хвост: при мощности около плановой он мал, а при delta = 0 функция возвращает уровень значимости.
    """
    se = math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / n_a + 1.0 / n_b))
    z_crit = _NORM.inv_cdf(1.0 - alpha / 2.0)
    shift = delta / se
    return _NORM.cdf(shift - z_crit) + _NORM.cdf(-shift - z_crit)


def psi_balance(shares_a: list[float], shares_b: list[float]) -> float:
    """Устойчивость состава групп (PSI): сумма по категориям (p_b − p_a)·ln(p_b/p_a).

    Доли категорий признака до воздействия в группах A и B — списки одной длины в одном порядке; категория
    с нулевой долей в любой группе пропускается. Порог PSI — константа метода, а не результат.
    """
    value = 0.0
    for p_a, p_b in zip(shares_a, shares_b):
        if p_a > 0.0 and p_b > 0.0:
            value += (p_b - p_a) * math.log(p_b / p_a)
    return value


from typing import Literal


def apply_decision_rule_payback(primary: dict[str, float | tuple[float, float]], ni: dict[str, float | bool],
                                 breakeven: float, alpha: float) -> Literal["rollout", "hold"]:
    """Правило решения из плана с порогом окупаемости: код "rollout" или "hold".

    Выкатываем, только если по основной метрике эффект значим (двусторонний p-value ниже alpha), его
    доверительный интервал лежит выше нуля и нижняя граница не ниже порога окупаемости `breakeven` —
    минимального эффекта, при котором запуск оправдан, — а по контрольной метрике неухудшение доказано
    (верхняя граница одностороннего интервала не выше границы плана). Иначе — не выкатываем; причину называет отчёт.
    """
    primary_ok = primary["p_value"] < alpha and primary["ci"][0] > 0.0
    payback_ok = primary["ci"][0] >= breakeven
    return "rollout" if primary_ok and payback_ok and ni["proven"] else "hold"


# ---- PF-4-1: типизированные инструменты П4 (в преамбуле только у кейсов на скелете p4-sequential).
# P4-01 §10.1: новый блок после блока П3; существующие сегменты и их байты не меняются. Только стандартная библиотека:
# границы — расчёт (численное интегрирование), симуляции мощности и ложных срабатываний остаются в решении шагов.


from typing import Literal, Sequence


def gst_boundaries(t_k: Sequence[float], alpha: float = 0.05, spending: Literal["obf", "pocock"] = "obf") -> list[float]:
    """Границы b_k для |Z_k| группового последовательного теста (Лан–ДеМетс) на взглядах t_k, последний взгляд t_K = 1.

    Функция траты — накопленная к доле информации t ошибка I рода: O'Brien–Fleming 2·[1 − Φ(z_{1−α/2}/√t)],
    Pocock α·ln[1 + (e − 1)·t]. Граница b_k подбирается численным интегрированием (Армитедж–Макферсон–Роу):
    плотность Z_k переносится с предыдущего взгляда условным нормальным законом Z_k | Z_{k−1} ~ N(ρ·Z_{k−1}, 1 − ρ²),
    ρ = √(t_{k−1}/t_k), только по области продолжения |Z_{k−1}| < b_{k−1}; b_k берётся так, чтобы масса за ним
    равнялась приросту траты. При H0 плотность симметрична, поэтому верхний хвост — половина прироста.
    Это расчёт, а не симуляция: результат воспроизводим до шага сетки (0,005). Если прирост траты меньше массы
    за пределами сетки, граница равна inf — остановка на этом взгляде практически невозможна.
    """
    t = [float(x) for x in t_k]
    if not t or t[0] <= 0.0 or abs(t[-1] - 1.0) > 1e-9 or any(b <= a for a, b in zip(t, t[1:])):
        raise ValueError("t_k — возрастающие доли информации: 0 < t_1 < … < t_K = 1")
    if not 0.0 < alpha < 1.0:
        raise ValueError("alpha — уровень значимости в (0, 1)")
    z_two = _NORM.inv_cdf(1.0 - alpha / 2.0)
    if spending == "obf":
        def spend(x: float) -> float:
            return 2.0 * (1.0 - _NORM.cdf(z_two / math.sqrt(x)))
    elif spending == "pocock":
        def spend(x: float) -> float:
            return alpha * math.log(1.0 + (math.e - 1.0) * x)
    else:
        raise ValueError("spending — 'obf' или 'pocock'")
    step, z_max = 0.005, 8.0
    count = int(round(z_max / step)) + 1
    grid = [i * step for i in range(count)]
    weights = [step] * count
    weights[0] = step / 2.0
    density = [0.0] * count
    bounds: list[float] = []
    b_prev, t_prev, spent = z_max, 0.0, 0.0
    for k, t_k_ in enumerate(t):
        increment = spend(t_k_) - spent
        if k == 0:
            b = _NORM.inv_cdf(1.0 - increment / 2.0)
            density = [math.exp(-0.5 * z * z) / math.sqrt(2.0 * math.pi) for z in grid]
        else:
            rho = math.sqrt(t_prev / t_k_)
            sd = math.sqrt(1.0 - rho * rho)
            src_hi = count if math.isinf(b_prev) else min(count, int(b_prev / step) + 1)   # точки сетки ниже b_prev
            edge = step / 2.0 + max(0.0, b_prev - grid[src_hi - 1]) if src_hi < count else weights[src_hi - 1]
            tgt_hi = min(count, int((min(b_prev, z_max) + 6.0 * sd) / step) + 2)
            norm = 1.0 / (sd * math.sqrt(2.0 * math.pi))
            prev, density = density, [0.0] * count          # источник и приёмник — разные массивы
            for i in range(src_hi):
                mass = prev[i] * (edge if i == src_hi - 1 else weights[i])
                if mass == 0.0:
                    continue
                centre = rho * grid[i]
                density[:tgt_hi] = [d + mass * norm * (math.exp(-0.5 * ((z - centre) / sd) ** 2)
                                                        + math.exp(-0.5 * ((z + centre) / sd) ** 2))
                                    for d, z in zip(density[:tgt_hi], grid[:tgt_hi])]
            tail, tail_mass = [0.0] * count, 0.0
            for j in range(count - 1, -1, -1):
                tail_mass += density[j] * weights[j]
                tail[j] = tail_mass
            target = increment / 2.0
            if target > tail[0]:
                raise ValueError("прирост траты превышает массу выживших путей: расписание взглядов с t_1 слишком поздним?")
            if target < tail[count - 1]:
                b = math.inf
            else:
                j = next(j for j in range(count) if tail[j] <= target)   # хвост убывает: первый индекс с хвостом ≤ цели
                frac = (tail[j - 1] - target) / (tail[j - 1] - tail[j])
                b = grid[j - 1] + frac * step
        bounds.append(float(b))
        b_prev, t_prev, spent = b, t_k_, spend(t_k_)
    return bounds


def msprt_log_lambda(z: float, v: float, tau: float) -> float:
    """Логарифм отношения правдоподобия смеси (mSPRT) для эффекта B − A: ln Λ = −½·ln(1 + u) + Z²·u/(2·(1 + u)).

    u = V·τ², где V — информация к текущему моменту (1/SE² оценки эффекта), Z — нормированная статистика эффекта
    (оценка/SE), τ — масштаб эффекта в смеси нормальных альтернатив. При H0 Λ — мартингал с единичным средним,
    поэтому P(∃t: Λ_t ≥ 1/α) ≤ α (неравенство Вилля) — при любом правиле остановки.
    """
    u = v * tau * tau
    return -0.5 * math.log(1.0 + u) + z * z * u / (2.0 * (1.0 + u))


def msprt_radius(v: float, tau: float, alpha: float = 0.05) -> float:
    """Полуширина всегда-валидного интервала (доверительной последовательности) mSPRT в единицах эффекта.

    r = √(2(1 + u)/u · [ln(1/α) + ½·ln(1 + u)]) / √V при u = V·τ². Интервал «оценка ± r» накрывает истинный эффект
    в каждый момент с вероятностью не ниже 1 − α одновременно; он совпадает с областью, где mSPRT уровня α ещё не сработал.
    """
    u = v * tau * tau
    return math.sqrt(2.0 * (1.0 + u) / u * (math.log(1.0 / alpha) + 0.5 * math.log(1.0 + u))) / math.sqrt(v)


def always_valid_p(log_lambda: Sequence[float]) -> float:
    """Always-valid p-value: min(1, exp(−max_s≤t ln Λ_s)) по накопленному максимуму статистики смеси.

    Корректен при остановке в любой день — в том числе по решению владельца, а не плана; при H0 распределён
    суперравномерно. Вход — значения ln Λ по дням от первого до текущего включительно.
    """
    return min(1.0, math.exp(-max(float(x) for x in log_lambda)))


def apply_decision_rule_sequential(primary_crossed: bool, effect_positive: bool, ni: dict[str, float | bool],
                                   harm_detected: bool) -> Literal["rollout", "hold"]:
    """Правило решения последовательного плана: код "rollout" или "hold".

    Выкатываем, только если к дню остановки статистика основной метрики пересекла границу плана взглядов
    (двусторонний тест), оценка эффекта положительна, по контрольной метрике неухудшение доказано — верхняя граница
    одностороннего всегда-валидного интервала не выше границы плана (ni["proven"]), — и всегда-валидный тест на вред
    не сработал. «Неухудшение не доказано» и «вред обнаружен» — разные причины отказа; обе дают hold.
    """
    return "rollout" if primary_crossed and effect_positive and ni["proven"] and not harm_detected else "hold"


# ---- PF-5-1: типизированные инструменты П5 (в преамбуле только у кейсов на скелете p5-bayes).
# P5-01 §10.1: новый блок после блока П4; существующие сегменты и их байты не меняются. Только стандартная библиотека:
# бета-функции — непрерывная дробь (Ленц), P(B > A) — сумма Миллера для целого a второй группы, ожидаемые потери —
# сумма и квадратура Симпсона по сетке; Монте-Карло — random.Random (MT19937) с фиксированным сидом. Скаляры.


def beta_mean(a: float, b: float) -> float:
    """Среднее Beta(a, b): a / (a + b)."""
    return a / (a + b)


def beta_sd(a: float, b: float) -> float:
    """Стандартное отклонение Beta(a, b): √[a·b / ((a + b)²·(a + b + 1))]."""
    return math.sqrt(a * b / ((a + b) ** 2 * (a + b + 1.0)))


def beta_log_pdf(x: float, a: float, b: float) -> float:
    """Логарифм плотности Beta(a, b) в точке `x`; вне (0, 1) — минус бесконечность."""
    if not 0.0 < x < 1.0:
        return -math.inf
    return (a - 1.0) * math.log(x) + (b - 1.0) * math.log1p(-x) - (math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b))


def beta_pdf(x: float, a: float, b: float) -> float:
    """Плотность Beta(a, b) в точке `x` (нормировка через lgamma — устойчива при сотнях и тысячах в параметрах)."""
    return math.exp(beta_log_pdf(x, a, b))


def _beta_cf(a: float, b: float, x: float, max_iter: int = 2000, eps: float = 1e-14) -> float:
    """Непрерывная дробь регуляризованной неполной бета-функции (алгоритм Ленца) в точке x ∈ (0, 1).

    Сходится при x < (a + 1)/(a + b + 2); переход к симметричной ветке делает `beta_ix`.
    """
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    d = 1.0 / (tiny if abs(d) < tiny else d)
    h = d
    for m in range(1, max_iter + 1):
        m2 = 2.0 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (tiny if abs(d) < tiny else d)
        c = 1.0 + aa / c
        c = tiny if abs(c) < tiny else c
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (tiny if abs(d) < tiny else d)
        c = 1.0 + aa / c
        c = tiny if abs(c) < tiny else c
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            return h
    raise ArithmeticError(f"непрерывная дробь бета-функции не сошлась за {max_iter} итераций")


def beta_ix(x: float, a: float, b: float) -> float:
    """Регуляризованная неполная бета-функция I_x(a, b) = P(Beta(a, b) ≤ x); на [0, 1].

    Ветка выбирается по симметрии: I_x(a, b) = 1 − I_{1−x}(b, a), дробь считается там, где она сходится быстрее.
    """
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    flip = x >= (a + 1.0) / (a + b + 2.0)
    aa, bb, xx = (b, a, 1.0 - x) if flip else (a, b, x)
    log_norm = math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)
    front = math.exp(aa * math.log(xx) + bb * math.log1p(-xx) - log_norm) / aa
    value = front * _beta_cf(aa, bb, xx)
    return 1.0 - value if flip else value


def beta_cdf(x: float, a: float, b: float) -> float:
    """CDF Beta(a, b) в точке `x`: P(θ ≤ x)."""
    return beta_ix(x, a, b)


def beta_sf(x: float, a: float, b: float) -> float:
    """Верхний хвост Beta(a, b) в точке `x`: P(θ > x) = I_{1−x}(b, a) — точен и там, где CDF почти единица."""
    return beta_ix(1.0 - x, b, a)


def beta_quantile(q: float, a: float, b: float) -> float:
    """Квантиль уровня `q` для Beta(a, b): бинарный поиск по CDF (60 шагов — до ~1e-18 по оси)."""
    if not 0.0 <= q <= 1.0:
        raise ValueError("q — уровень квантили в [0, 1]")
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if beta_ix(mid, a, b) < q:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def beta_interval(a: float, b: float, level: float = 0.95) -> tuple[float, float]:
    """Равнохвостый интервал Beta(a, b) уровня `level`: (квантиль (1 − level)/2, квантиль 1 − (1 − level)/2).

    Это утверждение о параметре при данном приоре, а не частотная гарантия покрытия.
    """
    tail = (1.0 - level) / 2.0
    return beta_quantile(tail, a, b), beta_quantile(1.0 - tail, a, b)


def p_gt_sum(a_first: float, b_first: float, a_second: int, b_second: float) -> float:
    """P(θ_second > θ_first) для независимых Beta(a_first, b_first) и Beta(a_second, b_second) — точно.

    Конечная сумма (формула Миллера): P = Σ_i B(a_first + i, b_first + b_second) /
    [(b_second + i)·B(1 + i, b_second)·B(a_first, b_first)], i от нуля до a_second − 1, поэтому
    `a_second` — целое положительное (апостериор Beta(a + x, b + n − x) при целом априорном a).
    """
    if not float(a_second).is_integer() or a_second < 1:
        raise ValueError("a_second — целое положительное (первый параметр второго распределения)")
    log_base = math.lgamma(a_first) + math.lgamma(b_first) - math.lgamma(a_first + b_first)
    total = 0.0
    for i in range(int(a_second)):
        log_term = (math.lgamma(a_first + i) + math.lgamma(b_first + b_second) - math.lgamma(a_first + b_first + b_second + i)
                    - math.log(b_second + i) - (math.lgamma(1.0 + i) + math.lgamma(b_second) - math.lgamma(1.0 + i + b_second))
                    - log_base)
        total += math.exp(log_term)
    return total


def expected_loss_sum(a_first: int, b_first: float, a_second: int, b_second: float) -> float:
    """Ожидаемые потери от выбора второго варианта: L = E[max(θ_first − θ_second, 0)] — точно.

    Опирается на тождество E[θ·1{θ > y}] = m·P(θ' > y), где θ' ~ Beta(a + 1, b), m = a/(a + b), и на формулу
    Миллера; целыми должны быть `a_first` и `a_second`. Тот же расчёт квадратурой — `expected_loss_quad`.
    """
    m_first, m_second = beta_mean(a_first, b_first), beta_mean(a_second, b_second)
    t1 = p_gt_sum(a_second, b_second, a_first + 1, b_first)   # P(θ'_first > θ_second)
    t2 = p_gt_sum(a_first, b_first, a_second + 1, b_second)   # P(θ'_second > θ_first)
    return m_first * t1 - m_second * (1.0 - t2)


def simpson(y: Sequence[float], f: Sequence[float]) -> float:
    """Интеграл значений `f` по равномерной сетке `y` с чётным числом интервалов (формула Симпсона)."""
    if len(y) != len(f) or len(y) < 3 or len(y) % 2 == 0:
        raise ValueError("simpson: сетка и значения одной длины, нечётное число точек ≥ 3")
    h = y[1] - y[0]
    if any(abs((y[i + 1] - y[i]) - h) > 1e-12 * max(1.0, abs(h)) for i in range(len(y) - 1)):
        raise ValueError("simpson: сетка равномерная")
    total = f[0] + f[-1] + 4.0 * sum(f[1:-1:2]) + 2.0 * sum(f[2:-1:2])
    return h / 3.0 * total


def posterior_grid(a_first: float, b_first: float, a_second: float, b_second: float, half_width: float = 8.0,
                   points: int = 1201) -> list[float]:
    """Равномерная сетка из `points` точек (нечётное), накрывающая оба апостериора в пределах ±half_width sd от среднего."""
    m_first, m_second = beta_mean(a_first, b_first), beta_mean(a_second, b_second)
    sd_first, sd_second = beta_sd(a_first, b_first), beta_sd(a_second, b_second)
    lo = max(1e-9, min(m_first - half_width * sd_first, m_second - half_width * sd_second))
    hi = min(1.0 - 1e-9, max(m_first + half_width * sd_first, m_second + half_width * sd_second))
    if points % 2 == 0 or points < 3:
        raise ValueError("points — нечётное число точек ≥ 3")
    step = (hi - lo) / (points - 1)
    return [lo + i * step for i in range(points)]


def p_gt_quad(a_first: float, b_first: float, a_second: float, b_second: float, y: Sequence[float]) -> float:
    """P(θ_second > θ_first) = ∫ f_second(y)·F_first(y) dy по сетке `y` — квадратура Симпсона (контроль суммы)."""
    return simpson(y, [beta_pdf(x, a_second, b_second) * beta_ix(x, a_first, b_first) for x in y])


def expected_loss_quad(a_first: float, b_first: float, a_second: float, b_second: float, y: Sequence[float]) -> float:
    """L = ∫ f_second(y)·[m_first·SF_{a_first + 1, b_first}(y) − y·SF_{a_first, b_first}(y)] dy по сетке `y`."""
    m_first = beta_mean(a_first, b_first)
    return simpson(y, [beta_pdf(x, a_second, b_second) * (m_first * beta_sf(x, a_first + 1.0, b_first)
                                                           - x * beta_sf(x, a_first, b_first)) for x in y])


import random


def mc_samples(a_first: float, b_first: float, a_second: float, b_second: float, draws: int,
               seed: int) -> tuple[list[float], list[float]]:
    """Независимые сэмплы из двух апостериоров: один генератор MT19937 с фиксированным сидом, сначала первая группа.

    Числа воспроизводимы в одной версии Python (алгоритм `betavariate` стабилен); сид — параметр плана.
    """
    rng = random.Random(int(seed))
    first = [rng.betavariate(a_first, b_first) for _ in range(int(draws))]
    second = [rng.betavariate(a_second, b_second) for _ in range(int(draws))]
    return first, second


def mcse_proportion(p: float, draws: int) -> float:
    """Стандартная ошибка Монте-Карло для доли (например, P(B > A) по сэмплам): √[p·(1 − p)/S]."""
    return math.sqrt(p * (1.0 - p) / draws)


def mcse_mean(values: Sequence[float]) -> float:
    """Стандартная ошибка Монте-Карло для среднего произвольной величины (например, потерь): sd / √S, sd несмещённое."""
    n = len(values)
    if n < 2:
        raise ValueError("mcse_mean: нужно не меньше двух значений")
    mean = sum(values) / n
    var = sum((v - mean) ** 2 for v in values) / (n - 1)
    return math.sqrt(var / n)


def loss_below_threshold(loss: float, eps_theta: float) -> bool:
    """Первое условие плана — правило потерь: запускать B, если ожидаемые потери L(B) в конверсии ниже порога eps_theta."""
    return bool(loss < eps_theta)


def decide_by_plan(loss_ok: bool, ni: dict[str, float | bool]) -> Literal["rollout", "hold"]:
    """Правило решения байесовского плана: код "rollout" или "hold".

    Выкатываем, только если по основной метрике ожидаемые потери ниже порога плана при всех приорах (loss_ok)
    и по контрольной метрике неухудшение доказано частотным инструментом (ni["proven"]): верхняя граница
    одностороннего интервала не выше границы плана. Иначе — не выкатываем; причину называет отчёт.
    """
    return "rollout" if loss_ok and ni["proven"] else "hold"


# ---- PF-6-1: типизированные инструменты П6 (в преамбуле только у кейсов на скелете p6-cluster).
# Числа П6 печатаются через format_number_p6 и публикуются через publish_p6 (без минус-нуля, I14);
# общий format_number/publish не меняются — сборки П1–П5 байт-в-байт.
from typing import Sequence
import math as _math


def format_number_p6(value: float | int | str | Sequence[float], fmt: str) -> str:
    """Число → текст тетради П6 по формату реестра: один формат для numbers.json и плейсхолдеров «n.<ключ>».

    Копия типизированного `format_number` (PF-2-1) с одним расхождением — `fixed`: число, округлённое до нуля,
    знака не несёт («-0.00» не печатается, I14). Общий `format_number` не меняется: его тексты — в сборках П1–П5
    (байт-в-байт), поэтому в П6 шаги печатают числа только через `format_number_p6`.

    `int` — целое; `f<d>` — `d` знаков после запятой; `p<d>` — p-value с `<d>` значащими цифрами, ниже порога —
    «<порог»; `pp<d>`, `pct<d>` — ×100 с единицей (процентные пункты, проценты) и `d` знаками; `ci:<формат>` —
    интервал «[a; b]»; `decision` — текст правила плана; `str` — как есть; `rub<d>` — рубли с `d` знаками
    и пробелом между разрядами.
    """
    def fixed(x: float, digits: int) -> str:
        text = f"{x:.{digits}f}"
        return text[1:] if text.startswith("-") and float(text) == 0.0 else text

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
        parts = [fixed(p * 100.0, int(inner)) if unit else fixed(p, int(inner[1:])) for p in value]
        return "[" + "; ".join(parts) + "]" + unit
    if fmt.startswith("pp"):
        return fixed(float(value) * 100.0, int(fmt[2:])) + " п.п."
    if fmt.startswith("pct"):
        return fixed(float(value) * 100.0, int(fmt[3:])) + " %"
    if fmt.startswith("rub"):
        return f"{float(value):,.{int(fmt[3:])}f}".replace(",", " ") + " ₽"
    if fmt.startswith("p"):
        digits = int(fmt[1:])
        floor = 10.0 ** (-digits)
        if 0.0 < float(value) < floor:
            return "<" + format_number_p6(floor, f"f{digits}")
        return f"{float(value):.{digits}g}"
    if fmt.startswith("f"):
        return fixed(float(value), int(fmt[1:]))
    raise ValueError(f"формат {fmt!r}: допустимы int, f<d>, p<d>, pp<d>, pct<d>, rub<d>, ci:<формат>, decision, str")


def publish_p6(key: str, value: float | int | str | Sequence[float], fmt: str = "f4", kind: str = "output"
               ) -> float | int | str | Sequence[float]:
    """Публикует число П6 в реестр тетради и возвращает исходное значение — как `publish` из хвоста преамбулы,
    но текст числа считает `format_number_p6` (без минус-нуля, I14). `publish` и `REGISTRY` — из хвоста преамбулы:
    общий `publish` не меняется (сборки П1–П5 байт-в-байт), в шагах П6 вызывается только `publish_p6`."""
    publish(key, value, fmt, kind)
    REGISTRY[key]["text"] = format_number_p6(value, fmt)
    return value


def cluster_summary(sizes: Sequence[float]) -> dict[str, float | int]:
    """Сводка размеров кластеров по одному числу на кластер (сеанс на пользователя, заказы на магазин).

    n_clusters — число кластеров; m_bar — средний размер; cv — коэффициент вариации размеров (стандартное
    отклонение с делителем на число кластеров, делённое на среднее — так же, как в формуле дизайн-эффекта);
    min, max — крайние размеры.
    """
    arr = [float(s) for s in sizes]
    if not arr:
        raise ValueError("cluster_summary: пустая последовательность размеров")
    g = len(arr)
    m_bar = sum(arr) / g
    sd = _math.sqrt(sum((m - m_bar) ** 2 for m in arr) / g)
    return {"n_clusters": g, "m_bar": m_bar, "cv": sd / m_bar, "min": min(arr), "max": max(arr)}


def icc_anova(values: Sequence[float], cluster_ids: Sequence[int]) -> float:
    """Внутриклассовая корреляция (ICC) дисперсионным анализом: ρ̂ = (MSB − MSW) / (MSB + (m* − 1)·MSW).

    values — исход каждого наблюдения, cluster_ids — кластер того же наблюдения (параллельные последовательности).
    MSB и MSW — средние квадраты между кластерами и внутри них; m* = (N − Σ m_i²/N)/(G − 1) — средний размер без
    вклада квадратов размеров (при равных размерах совпадает с m). Если внутри кластеров значения неразличимы
    (MSW = 0), ICC равен единице; оценка не обрезается — отрицательная корреляция внутри кластера допустима.
    """
    if len(values) != len(cluster_ids) or not values:
        raise ValueError("icc_anova: values и cluster_ids — параллельные непустые последовательности")
    sum_by, sq_by, n_by = {}, {}, {}
    for v, c in zip(values, cluster_ids):
        v = float(v)
        sum_by[c] = sum_by.get(c, 0.0) + v
        sq_by[c] = sq_by.get(c, 0.0) + v * v
        n_by[c] = n_by.get(c, 0) + 1
    n_total, g = len(values), len(n_by)
    if g < 2:
        raise ValueError("icc_anova: нужно как минимум два кластера")
    if g == n_total:
        return 0.0                                   # все размеры равны единице — внутри кластеров нет вариации
    grand = sum(sum_by.values()) / n_total
    ssb = sum(n_by[c] * (sum_by[c] / n_by[c] - grand) ** 2 for c in n_by)
    ssw = sum(max(0.0, sq_by[c] - sum_by[c] ** 2 / n_by[c]) for c in n_by)
    msb, msw = ssb / (g - 1), ssw / (n_total - g)
    if msw <= 1e-12 * max(msb, 1.0):
        return 1.0
    m_star = (n_total - sum(m * m for m in n_by.values()) / n_total) / (g - 1)
    return (msb - msw) / (msb + (m_star - 1.0) * msw)


def design_effect(icc: float, m_bar: float, cv: float = 0.0) -> float:
    """Дизайн-эффект: во сколько раз дисперсия оценки при кластерной рандомизации больше, чем при независимых
    наблюдениях того же объёма. DE = 1 + ((1 + CV²)·m̄ − 1)·ρ; при равных размерах (CV = 0) — 1 + (m̄ − 1)·ρ."""
    if m_bar < 1.0:
        raise ValueError("design_effect: средний размер кластера не меньше единицы")
    return 1.0 + ((1.0 + cv * cv) * m_bar - 1.0) * icc


def _ib_cf(a: float, b: float, x: float, max_iter: int = 2000, eps: float = 1e-14) -> float:
    """Цепная дробь регуляризованной неполной беты (алгоритм Ленца) в точке x ∈ (0, 1) — для хвоста t-распределения."""
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (tiny if abs(d) < tiny else d)
    h = d
    for m in range(1, max_iter + 1):
        m2 = 2.0 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (tiny if abs(d) < tiny else d)
        c = 1.0 + aa / c
        c = tiny if abs(c) < tiny else c
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (tiny if abs(d) < tiny else d)
        c = 1.0 + aa / c
        c = tiny if abs(c) < tiny else c
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            return h
    raise ArithmeticError(f"цепная дробь неполной беты не сошлась за {max_iter} итераций")


def _ib_ix(x: float, a: float, b: float) -> float:
    """Регуляризованная неполная бета I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    flip = x >= (a + 1.0) / (a + b + 2.0)
    aa, bb, xx = (b, a, 1.0 - x) if flip else (a, b, x)
    log_norm = _math.lgamma(a) + _math.lgamma(b) - _math.lgamma(a + b)
    front = _math.exp(aa * _math.log(xx) + bb * _math.log1p(-xx) - log_norm) / aa
    value = front * _ib_cf(aa, bb, xx)
    return 1.0 - value if flip else value


def t_sf(t: float, df: float) -> float:
    """P(T_df > t) — верхний хвост t-распределения: ½·I_{df/(df + t²)}(df/2, ½) при t > 0, зеркально при t < 0."""
    if df <= 0:
        raise ValueError("t_sf: степени свободы df должны быть положительными")
    if t == 0.0:
        return 0.5
    p = 0.5 * _ib_ix(df / (df + t * t), 0.5 * df, 0.5)
    return p if t > 0.0 else 1.0 - p


def t_quantile(q: float, df: float) -> float:
    """Квантиль t-распределения уровня q (0 < q < 1) — обращением t_sf бисекцией (точность 1e-12)."""
    if not 0.0 < q < 1.0:
        raise ValueError("t_quantile: уровень q должен лежать в (0, 1)")
    if q == 0.5:
        return 0.0
    sign, qq = (1.0, q) if q > 0.5 else (-1.0, 1.0 - q)
    lo, hi = 0.0, 1.0
    while t_sf(hi, df) > 1.0 - qq:
        hi *= 2.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if t_sf(mid, df) > 1.0 - qq:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-12:
            break
    return sign * 0.5 * (lo + hi)


def cr1_diff(y: Sequence[float], sizes: Sequence[float], is_b: Sequence[bool], alpha: float = 0.05) -> dict[str, float | int | tuple[float, float]]:
    """Разность средних по группам с кластерно-робастной стандартной ошибкой CR1.

    Кластер i вносит сумму y_i (например, число сессий с заказом пользователя) и размер m_i (его сессий); средние
    по группам — отношения сумм: p̂_g = Σ_{i∈g} y_i / Σ_{i∈g} m_i. Эффект — p̂_B − p̂_A. Остатки кластеров
    e_i = y_i − m_i·p̂_g; Var = (Σ_{i∈A} e_i²/N_A² + Σ_{i∈B} e_i²/N_B²)·G/(G−1)·(N−1)/(N−2), где N_g — сумма
    размеров в группе, N — все наблюдения, G — число кластеров. Интервал и p-value — по t с df = G − 1
    (число независимых единиц — кластеры, а не наблюдения). Условия: независимы кластеры, каждый кластер целиком
    в одной группе, G не мало (десятки и больше).
    """
    if not (len(y) == len(sizes) == len(is_b)):
        raise ValueError("cr1_diff: y, sizes и is_b — параллельные последовательности по кластерам")
    y_b = [float(v) for v, m, b in zip(y, sizes, is_b) if b]
    m_b = [float(m) for m, b in zip(sizes, is_b) if b]
    y_a = [float(v) for v, m, b in zip(y, sizes, is_b) if not b]
    m_a = [float(m) for m, b in zip(sizes, is_b) if not b]
    g, n_obs = len(y_a) + len(y_b), sum(m_a) + sum(m_b)
    if len(y_a) < 2 or len(y_b) < 2:
        raise ValueError("cr1_diff: в каждой группе нужно как минимум два кластера")
    n_a, n_b = sum(m_a), sum(m_b)
    p_a, p_b = sum(y_a) / n_a, sum(y_b) / n_b
    s_a = sum((v - m * p_a) ** 2 for v, m in zip(y_a, m_a))
    s_b = sum((v - m * p_b) ** 2 for v, m in zip(y_b, m_b))
    var = (s_a / n_a ** 2 + s_b / n_b ** 2) * g / (g - 1.0) * (n_obs - 1.0) / (n_obs - 2.0)
    se = _math.sqrt(var)
    effect = p_b - p_a
    t = effect / se
    df = g - 1
    half = t_quantile(1.0 - alpha / 2.0, float(df)) * se
    return {"effect": effect, "se": se, "df": df, "t": t, "p_value": 2.0 * t_sf(abs(t), float(df)),
            "ci": (effect - half, effect + half), "p_a": p_a, "p_b": p_b, "n_obs": n_obs, "n_clusters": g}


def mde_at_counts(n_a: int, n_b: int, p_base: float, alpha: float = 0.05, power: float = 0.8) -> float:
    """Наименьший эффект (абсолютный, в долях), который z-тест двух долей замечает с мощностью `power` при
    данных размерах групп n_a и n_b: обращение `sample_size` бисекцией (та же формула плана, что и при
    планировании). Для кластерного теста передают эффективные размеры n_g/DE — кластерная SE в √DE раз больше."""
    share_b = n_b / (n_a + n_b)
    total = n_a + n_b
    if sample_size(p_base, 1e-9, share_b, alpha, power) <= total:
        raise ValueError("mde_at_counts: размер групп не соответствует p_base (проверьте счётчики)")
    lo, hi = 1e-9, 0.999 - p_base
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if sample_size(p_base, mid, share_b, alpha, power) <= total:
            hi = mid
        else:
            lo = mid
        if hi - lo < 1e-12:
            break
    return hi


def perm_pvalue(stat_obs: float, stats_null: Sequence[float]) -> dict[str, float | int]:
    """Двусторонний перестановочный p-value: доля перестановочных статистик не меньше наблюдённой по модулю,
    с поправкой «+1»: p = (1 + #{|T*| ≥ |T|}) / (R + 1). p_min = 1/(R + 1) — минимально достижимое значение."""
    extreme = sum(1 for s in stats_null if abs(float(s)) >= abs(float(stat_obs)) - 1e-12)
    r = len(stats_null)
    if r < 1:
        raise ValueError("perm_pvalue: нужна хотя бы одна перестановочная статистика")
    return {"p_value": (1.0 + extreme) / (r + 1.0), "n_extreme": extreme, "repeats": r, "p_min": 1.0 / (r + 1.0)}


def perm_ci_inversion(stat_obs: float, intercepts: Sequence[float], slopes: Sequence[float], alpha: float = 0.05,
                      tol: float = 1e-9, max_expand: int = 200) -> tuple[float, float]:
    """Перестановочный интервал обращением теста (лекция 12): в него входят все τ₀, при которых тот же
    перестановочный тест на тех же перестановках не отвергает H₀: эффект = τ₀.

    Для каждой перестановки r статистика при сдвиге τ₀ линейна: T*_r(τ₀) = intercepts[r] − τ₀·slopes[r], наблюдённая
    — stat_obs − τ₀; p(τ₀) считается через perm_pvalue. Допущение — постоянный аддитивный эффект у всех кластеров;
    при конечном числе перестановок p(τ₀) ступенчата, поэтому границы — с точностью tol (бисекция между
    «не отвергаем» и «отвергаем»). Если граница не найдена за max_expand шагов — она бесконечна (inf).
    """
    if len(intercepts) != len(slopes) or not intercepts:
        raise ValueError("perm_ci_inversion: intercepts и slopes — параллельные непустые последовательности")
    if not 0.0 < alpha < 1.0:
        raise ValueError("perm_ci_inversion: alpha должен лежать в (0, 1)")

    def p_at(tau: float) -> float:
        return perm_pvalue(stat_obs - tau, [a - tau * c for a, c in zip(intercepts, slopes)])["p_value"]

    if p_at(stat_obs) < alpha:
        raise ValueError("perm_ci_inversion: тест при τ₀ = оценке отвергает — проверьте знак и статистику")
    spread = max(1e-12, 0.25 * max(abs(float(a)) for a in intercepts))
    bounds = []
    for direction in (1.0, -1.0):
        inside = stat_obs
        step = spread
        found = None
        for _ in range(max_expand):
            outside = inside + direction * step
            if p_at(outside) < alpha:
                found = outside
                break
            inside = outside
        if found is None:
            bounds.append(direction * float("inf"))
            continue
        lo, hi = inside, found                      # p(lo) ≥ alpha, p(hi) < alpha
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            if p_at(mid) >= alpha:
                lo = mid
            else:
                hi = mid
            if abs(hi - lo) < tol:
                break
        bounds.append(0.5 * (lo + hi))
    return (bounds[1], bounds[0])
