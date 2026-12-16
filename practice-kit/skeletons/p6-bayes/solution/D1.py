"""Эталон шага D1 «План до данных: порог потерь, приоры, момент решения» — каркас p6-bayes, тип шага design.

КОНТРАКТ (ENV-34a): реализация (ENV-34c) написана поверх данных генератора домена и инструментов каркаса
и исполняется на стадии `code` — код считает, в тексты уходят только ключи из NUMBERS.

Входы: параметры частотного плана из data/plan.json (базовая доля, сплит, окно, дневной поток, стартовая дата).
Артефакт: таблица байесовского плана (порог потерь в рублях и в конверсии, правило решения, момент решения)
и таблица приоров с весами; ниже — функции-инструменты практики, они даны готовыми.
Инструменты: не требуются.
Проверки: check/D1.py — eps_theta_matches_plan, priors_declared, decision_moment_fixed.
"""
NUMBERS = (
    "eps_rub",
    "value_per_order",
    "horizon_days",
    "horizon_users",
    "eps_theta_pp",
    "early_day",
    "decision_day",
    "n_early_plan",
    "n_final_plan",
    "prior_weight_early",
    "prior_weight_final",
    "colleague_threshold",
)

# ---------------------------------------------------------------- инструменты практики (даны готовыми)
# Только stdlib и numpy. Формулы и условия применимости — в блоке «Апостериор, P(B > A) и ожидаемые потери»
# после разбора шага; каждая функция считает одну величину, чтобы её можно было проверить отдельно.

def beta_mean(a, b):
    """Среднее Beta(a, b)."""
    return a / (a + b)


def beta_sd(a, b):
    """Стандартное отклонение Beta(a, b)."""
    return math.sqrt(a * b / ((a + b) ** 2 * (a + b + 1.0)))


def beta_log_pdf(y, a, b):
    """Логарифм плотности Beta(a, b) в точках `y` (массив); вне интервала (0, 1) — минус бесконечность."""
    y = np.asarray(y, dtype=float)
    out = np.full(y.shape, -np.inf)
    inside = (y > 0.0) & (y < 1.0)
    log_norm = math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)
    out[inside] = (a - 1.0) * np.log(y[inside]) + (b - 1.0) * np.log1p(-y[inside]) - log_norm
    return out


def beta_pdf(y, a, b):
    """Плотность Beta(a, b) в точках `y` (массив)."""
    return np.exp(beta_log_pdf(y, a, b))


def _beta_cf(a, b, x):
    """Непрерывная дробь регуляризованной неполной бета-функции (алгоритм Ленца) сразу для всех точек `x`.

    Сходится при x < (a + 1)/(a + b + 2); переход к симметричной ветке делает `beta_ix`.
    """
    tiny = 1e-300
    x = np.asarray(x, dtype=float)
    a = np.broadcast_to(np.asarray(a, dtype=float), x.shape)
    b = np.broadcast_to(np.asarray(b, dtype=float), x.shape)
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = np.ones_like(x)
    d = 1.0 - qab * x / qap
    d = 1.0 / np.where(np.abs(d) < tiny, tiny, d)
    h = d.copy()
    for m in range(1, 2001):
        m2 = 2.0 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / np.where(np.abs(d) < tiny, tiny, d)
        c = 1.0 + aa / c
        c = np.where(np.abs(c) < tiny, tiny, c)
        h = h * d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / np.where(np.abs(d) < tiny, tiny, d)
        c = 1.0 + aa / c
        c = np.where(np.abs(c) < tiny, tiny, c)
        delta = d * c
        h = h * delta
        if float(np.abs(delta - 1.0).max()) < 1e-14:
            break
    return h


def beta_ix(x, a, b):
    """Регуляризованная неполная бета-функция I_x(a, b) во всех точках `x` (массив).

    Ветка выбирается по симметрии: I_x(a, b) = 1 − I_{1−x}(b, a), дробь считается там, где она сходится быстрее.
    """
    x = np.asarray(x, dtype=float)
    out = np.zeros(x.shape, dtype=float)
    out[x >= 1.0] = 1.0
    inside = (x > 0.0) & (x < 1.0)
    if inside.any():
        xi = x[inside]
        flip = xi >= (a + 1.0) / (a + b + 2.0)
        aa = np.where(flip, b, a)
        bb = np.where(flip, a, b)
        xx = np.where(flip, 1.0 - xi, xi)
        log_norm = math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)
        front = np.exp(aa * np.log(xx) + bb * np.log1p(-xx) - log_norm) / aa
        value = front * _beta_cf(aa, bb, xx)
        out[inside] = np.where(flip, 1.0 - value, value)
    return out


def beta_cdf(y, a, b):
    """CDF Beta(a, b) в точках `y`: P(θ ≤ y)."""
    return beta_ix(y, a, b)


def beta_sf(y, a, b):
    """Верхний хвост Beta(a, b) в точках `y`: P(θ > y) = I_{1−y}(b, a) — точен и там, где CDF почти единица."""
    y = np.asarray(y, dtype=float)
    return beta_ix(1.0 - y, b, a)


def beta_quantile(q, a, b):
    """Квантиль уровня `q` для Beta(a, b): бинарный поиск по CDF."""
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if float(beta_ix(np.array([mid]), a, b)[0]) < q:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def beta_interval(a, b, level):
    """Равнохвостый интервал Beta(a, b) уровня `level`: (нижний квантиль, верхний квантиль)."""
    tail = (1.0 - level) / 2.0
    return beta_quantile(tail, a, b), beta_quantile(1.0 - tail, a, b)


def _log_beta(a, b):
    """ln B(a, b) для параметров одной длины (скаляры разносятся до длины массива)."""
    a, b = np.broadcast_arrays(np.atleast_1d(np.asarray(a, dtype=float)), np.atleast_1d(np.asarray(b, dtype=float)))
    out = np.empty(a.shape, dtype=float)
    for j in range(len(out)):
        out[j] = math.lgamma(a[j]) + math.lgamma(b[j]) - math.lgamma(a[j] + b[j])
    return out


def p_gt_sum(a_first, b_first, a_second, b_second):
    """P(θ_second > θ_first) для независимых Beta(a_first, b_first) и Beta(a_second, b_second) — точно.

    Конечная сумма (формула Миллера): P = Σ_i B(a_first + i, b_first + b_second) /
    [(b_second + i)·B(1 + i, b_second)·B(a_first, b_first)], i от нуля до a_second − 1, поэтому
    `a_second` — целое положительное (апостериор Beta(a + x, b + n − x) при целом априорном a).
    """
    assert float(a_second).is_integer() and a_second >= 1, "p_gt_sum: первый параметр второго распределения — целое"
    i = np.arange(int(a_second), dtype=float)
    log_terms = (_log_beta(a_first + i, b_first + b_second) - np.log(b_second + i)
                 - _log_beta(1.0 + i, b_second) - _log_beta(a_first, b_first))
    return float(np.exp(log_terms).sum())


def expected_loss_sum(a_first, b_first, a_second, b_second):
    """Ожидаемые потери от выбора второго варианта: L = E[max(θ_first − θ_second, 0)] — точно.

    Опирается на тождество E[θ·1{θ > y}] = m·P(θ' > y), где θ' ~ Beta(a + 1, b), m = a/(a + b), и на формулу
    Миллера; целыми должны быть `a_first` и `a_second`. Тот же расчёт квадратурой — `expected_loss_quad`.
    """
    m_first, m_second = beta_mean(a_first, b_first), beta_mean(a_second, b_second)
    t1 = p_gt_sum(a_second, b_second, a_first + 1.0, b_first)   # P(θ'_first > θ_second)
    t2 = p_gt_sum(a_first, b_first, a_second + 1.0, b_second)   # P(θ'_second > θ_first)
    return m_first * t1 - m_second * (1.0 - t2)


def simpson(y, f):
    """Интеграл `f` по равномерной сетке `y` с чётным числом интервалов (формула Симпсона)."""
    h = float(y[1] - y[0])
    w = np.ones(len(y))
    w[1:-1:2] = 4.0
    w[2:-1:2] = 2.0
    return float(h / 3.0 * (w * f).sum())


def posterior_grid(a_first, b_first, a_second, b_second, half_width=8.0, points=1201):
    """Равномерная сетка, накрывающая оба апостериора в пределах ±half_width стандартных отклонений от среднего."""
    m_first, m_second = beta_mean(a_first, b_first), beta_mean(a_second, b_second)
    sd_first, sd_second = beta_sd(a_first, b_first), beta_sd(a_second, b_second)
    lo = max(1e-9, min(m_first - half_width * sd_first, m_second - half_width * sd_second))
    hi = min(1.0 - 1e-9, max(m_first + half_width * sd_first, m_second + half_width * sd_second))
    return np.linspace(lo, hi, points)


def p_gt_quad(a_first, b_first, a_second, b_second, y):
    """P(θ_second > θ_first) = ∫ f_second(y)·F_first(y) dy по сетке `y` — квадратура Симпсона."""
    return simpson(y, beta_pdf(y, a_second, b_second) * beta_ix(y, a_first, b_first))


def expected_loss_quad(a_first, b_first, a_second, b_second, y):
    """L = ∫ f_second(y)·[m_first·SF_{a_first + 1, b_first}(y) − y·SF_{a_first, b_first}(y)] dy по сетке `y`."""
    m_first = beta_mean(a_first, b_first)
    integrand = beta_pdf(y, a_second, b_second) * (
        m_first * beta_sf(y, a_first + 1.0, b_first) - y * beta_sf(y, a_first, b_first))
    return simpson(y, integrand)


def mc_samples(a_first, b_first, a_second, b_second, draws, seed):
    """Независимые сэмплы из двух апостериоров (один генератор с фиксированным сидом)."""
    rng = np.random.default_rng(int(seed))
    first = rng.beta(a_first, b_first, int(draws))
    second = rng.beta(a_second, b_second, int(draws))
    return first, second


def mcse_mean(p, draws):
    """Стандартная ошибка Монте-Карло для средней доли: sqrt(p·(1 − p)/S)."""
    return math.sqrt(p * (1.0 - p) / draws)


def mcse_sd(values):
    """Стандартная ошибка Монте-Карло для среднего: выборочное sd / √S."""
    values = np.asarray(values, dtype=float)
    return float(values.std(ddof=1) / math.sqrt(len(values)))


def launch_by_loss(loss):
    """Первое условие плана — правило потерь: запускать B, если ожидаемые потери L(B) в конверсии ниже порога eps_theta."""
    return bool(loss < eps_theta)


def decide_by_plan(loss_ok, ni):
    """Правило решения плана целиком — код "rollout" или "hold".

    Выкатываем, только если выполнены оба условия, записанные до данных: правило потерь — по основной метрике
    при каждом приоре плана (`loss_ok`) — и неухудшение по контрольной метрике файла плана (`ni` — результат
    ni_test: верхняя граница одностороннего интервала не выше границы ni_margin из плана). Иначе — hold;
    причину называет отчёт. Контрольная метрика — тот же частотный заслон, что в правиле файла плана.
    """
    return "rollout" if bool(loss_ok) and bool(ni["proven"]) else "hold"


# ---------------------------------------------------------------- план до данных (фиксируется до данных кейса)
# Порог потерь, ценность заказа и горизонт — решение владельца с аналитиком, а не результат теста.
# Условия частотного плана (базовая доля, сплит, поток, окно, стартовая дата) — из файла плана сборки.
plan = json.loads(Path("data/plan.json").read_text(encoding="utf-8"))
PLAN = {
    "eps_rub": 5000.0,            # допустимые ожидаемые потери решения, ₽ на горизонте
    "value_per_order": 1500.0,    # ценность одного заказа для платформы, ₽ — оценка финансового плана
    "horizon_days": 50,           # горизонт решения, дней: столько дней полной выкатки видит поток теста
    "early_day": 1,               # ранний срез — конец первого дня: посмотреть, не решать
    "colleague_threshold": 0.9,   # правило коллеги (не плана): «P(B > A) выше порога — катим B»
    "level": 0.95,                # уровень равнохвостого апостериорного интервала
    "mc_draws": 200000,           # сэмплов Монте-Карло на расчёт
    "mc_se_target": 0.001,        # требуемая MCSE для числа сэмплов
    "mc_seed": 13,                # сид Монте-Карло: зафиксирован, чтобы расчёт повторялся
}
# Тексты правила потерь (первое условие плана): по нему на шаге A1 сравнивают приоры и срезы; итог по плану —
# после второго условия (контрольная метрика), на шаге оценки.
LAUNCH_TEXT = {True: "запускать B по правилу потерь (потери ниже порога; второе условие плана — неухудшение по контрольной метрике)",
               False: "не запускать по правилу потерь (потери не ниже порога)"}
# Правило решения — два условия, оба из файла плана и этого плана: потери по основной метрике при каждом приоре
# и неухудшение по контрольной метрике (граница ni_margin и уровень alpha — из файла плана). Потери по контрольной
# метрике не считают: её заслон частотный, с границей, зафиксированной до данных.
alpha_plan, ni_margin_plan = float(plan["alpha"]), float(plan["ni_margin"])
decision_rule = (
    f"запускать B, только если выполнены оба условия плана: ожидаемые потери L(B) в конверсии ниже порога "
    f"eps_theta = eps_rub / (ценность заказа × горизонт) при каждом приоре плана и по контрольной метрике "
    f"«{plan['metric_guard']}» неухудшение доказано — верхняя граница одностороннего интервала уровня "
    f"1 − {format_number(alpha_plan, 'f2')} не выше границы ni_margin = {format_number(ni_margin_plan, 'pp3')} из файла плана; "
    f"иначе не запускать (hold)"
)

eps_rub = publish("eps_rub", PLAN["eps_rub"], "int")
value_per_order = publish("value_per_order", PLAN["value_per_order"], "int")
horizon_days = publish("horizon_days", PLAN["horizon_days"], "int")
horizon_users = publish("horizon_users", int(plan["users_per_day"]) * PLAN["horizon_days"], "int")

# Порог в конверсии: потери L(B) — в единицах конверсии, значит L(B) × ценность × горизонт — потери в рублях
eps_theta = eps_rub / (value_per_order * horizon_users)
eps_theta_pp = publish("eps_theta_pp", eps_theta, "pp5")

# Момент решения и ранний срез: дни от старта окна
early_day = publish("early_day", PLAN["early_day"], "int")
decision_day = publish("decision_day", int(plan["days"]), "int")
colleague_threshold = publish("colleague_threshold", PLAN["colleague_threshold"], "f2")

# Приоры: плоский без информации; слабый — центр на базовой доле плана, вес мал; сильный — центр на конверсии
# другой страницы (поиск), где она втрое ниже, вес большой. Источник каждого приора записан в таблице.
p_base_plan = float(plan["p_base"])
PRIORS = {
    "плоский": (1.0, 1.0),
    "слабый": (round(p_base_plan * 100.0), round((1.0 - p_base_plan) * 100.0)),
    "сильный": (75.0, 2925.0),
}
PRIOR_SOURCE = {
    "плоский": "нет информации о конверсии: любое значение равновозможно",
    "слабый": "историческая конверсия этой же страницы, около сотни наблюдений",
    "сильный": "оценка по другой странице (поиск), где конверсия заметно ниже; вес — тысячи наблюдений",
}

# Ожидаемые объёмы групп по потоку и окну частотного плана — вес приора считается до данных
n_early_plan = publish("n_early_plan", int(round(int(plan["users_per_day"]) * float(plan["share_b"]))), "int")
n_final_plan = publish("n_final_plan", int(round(int(plan["users_per_day"]) * int(plan["days"]) * float(plan["share_b"]))), "int")

prior_rows = []
for prior_name, (a0, b0) in PRIORS.items():
    prior_rows.append({
        "приор": prior_name, "a": a0, "b": b0, "a + b": a0 + b0, "центр": beta_mean(a0, b0),
        "вес на раннем срезе": (a0 + b0) / (a0 + b0 + n_early_plan),
        "вес на моменте решения": (a0 + b0) / (a0 + b0 + n_final_plan),
        "источник": PRIOR_SOURCE[prior_name],
    })
priors_table = pd.DataFrame(prior_rows)
prior_weight_early = publish("prior_weight_early", float(priors_table.loc[priors_table["приор"] == "сильный", "вес на раннем срезе"].iloc[0]), "pct1")
prior_weight_final = publish("prior_weight_final", float(priors_table.loc[priors_table["приор"] == "сильный", "вес на моменте решения"].iloc[0]), "pct1")

bayes_plan = pd.DataFrame([
    {"параметр": "порог ожидаемых потерь", "значение": f"{format_number(eps_rub, 'int')} ₽ на горизонте решения"},
    {"параметр": "ценность одного заказа", "значение": f"{format_number(value_per_order, 'int')} ₽; условие — одинакова в группах, проверяется на шаге оценки"},
    {"параметр": "горизонт решения", "значение": f"{format_number(horizon_days, 'int')} дней полной выкатки = {format_number(horizon_users, 'int')} пользователей"},
    {"параметр": "порог потерь в конверсии eps_theta", "значение": f"{eps_theta:.3e} = {format_number(eps_theta, 'pp5')}"},
    {"параметр": "правило решения", "значение": decision_rule},
    {"параметр": "контрольная метрика (второе условие)", "значение": f"{plan['metric_guard']}: неухудшение доказано, если верхняя граница "
                                                                     f"одностороннего интервала уровня 1 − {format_number(alpha_plan, 'f2')} не выше "
                                                                     f"{format_number(ni_margin_plan, 'pp3')} — граница из файла плана; иначе — hold"},
    {"параметр": "ранний срез", "значение": f"конец дня {format_number(early_day, 'int')}: посмотреть, не решать"},
    {"параметр": "момент решения", "значение": f"конец дня {format_number(decision_day, 'int')}: одно решение по правилу плана — потери и контрольная метрика"},
    {"параметр": "правило коллеги (в план не входит)", "значение": f"P(B > A) выше {format_number(colleague_threshold, 'f2')} — катить B"},
])
print(f"D1: порог {format_number(eps_rub, 'int')} ₽ = {eps_theta:.3e} по конверсии ({format_number(eps_theta, 'pp5')}); сильный приор весит "
      f"{format_number(prior_weight_early, 'pct1')} на раннем срезе и {format_number(prior_weight_final, 'pct1')} на моменте решения")
print(bayes_plan.to_string(index=False))
priors_table
