"""
Генератор синтетических данных для практики П4 «Последовательное тестирование».

Сервис бронирования отелей тестирует блок «Горящие предложения» на главной странице.
Одна строка — один пользователь, впервые попавший в тест (28 дней, сплит 50/50):

    user_id    идентификатор пользователя
    date       день первого захода
    group      A — без блока, B — с блоком
    booked     сделал ли бронирование (0/1)
    revenue    стоимость бронирования, ₽ (0, если брони нет)
    cancelled  отменил ли бронирование (0/1)

Истинные эффекты заданы в TRUE_PARAMS. Не подсматривайте в них до раздела 7:
там они раскрываются и в самой практике.

Запуск: python generate_data.py  (перезаписывает hotdeals_ab.csv рядом со скриптом)
"""

from pathlib import Path

import numpy as np
import pandas as pd
import math

SEED = 2027
START_DATE = "2026-09-07"            # понедельник
N_DAYS = 28
USERS_WEEKDAY, USERS_WEEKEND = 5_600, 7_000

TRUE_PARAMS = {
    "conv_weekday": 0.050,           # базовая конверсия в будни
    "conv_weekend": 0.056,           # базовая конверсия в выходные
    "effect_late": 0.002,            # долгосрочный эффект на конверсию
    "effect_early": 0.010,           # эффект на когорте первого дня
    "effect_decay_days": 4.0,        # скорость затухания эффекта по когортам
    "check_median": 12_000,          # медиана стоимости брони в группе A
    "check_sigma": 1.2,              # log-стандартное отклонение стоимости брони
    "check_ratio_b": 0.95,           # брони в B на 5% дешевле: скидки
    "cancel_a": 0.18,                # доля отмен среди броней в A
    "cancel_b": 0.195,               # доля отмен среди броней в B
}


def effect_by_cohort(day, params=TRUE_PARAMS):
    """Истинный эффект на конверсию для пользователей, пришедших в день day (с нуля)."""
    late, early = params["effect_late"], params["effect_early"]
    return late + (early - late) * np.exp(-day / params["effect_decay_days"])


def generate(seed=SEED, params=TRUE_PARAMS):
    rng = np.random.default_rng(seed)
    dates = pd.date_range(START_DATE, periods=N_DAYS)
    frames = []
    next_id = 100_000
    for day, date in enumerate(dates):
        weekend = date.dayofweek >= 5
        n_users = rng.poisson(USERS_WEEKEND if weekend else USERS_WEEKDAY)
        group = np.where(rng.random(n_users) < 0.5, "B", "A")
        is_b = group == "B"

        conv = params["conv_weekend"] if weekend else params["conv_weekday"]
        booked = rng.random(n_users) < conv + is_b * effect_by_cohort(day, params)

        median = params["check_median"] * np.where(is_b, params["check_ratio_b"], 1.0)
        check = rng.lognormal(np.log(median), params["check_sigma"])
        cancel = rng.random(n_users) < np.where(is_b, params["cancel_b"], params["cancel_a"])

        frames.append(pd.DataFrame({
            "user_id": np.arange(next_id, next_id + n_users),
            "date": date.strftime("%Y-%m-%d"),
            "group": group,
            "booked": booked.astype(int),
            "revenue": np.round(check * booked).astype(int),
            "cancelled": (booked & cancel).astype(int),
        }))
        next_id += n_users
    return pd.concat(frames, ignore_index=True)


def check_scenario(df, params=TRUE_PARAMS):
    """Самопроверка: данные и сценарий соответствуют тому, что утверждает практика П4 (C0–C3)."""
    cols = ["user_id", "date", "group", "booked", "revenue", "cancelled"]
    assert list(df.columns) == cols, f"C0: столбцы {list(df.columns)} вместо {cols}"
    assert df["user_id"].is_unique, "C0: user_id не уникален"
    expected_dates = set(pd.date_range(START_DATE, periods=N_DAYS).strftime("%Y-%m-%d"))
    assert set(df["date"].astype(str)) == expected_dates, f"C0: даты не равны {N_DAYS} дням подряд от {START_DATE}"
    assert set(df["group"]) == {"A", "B"}, f"C0: группы {sorted(set(df['group']))} вместо ['A', 'B']"
    assert df["booked"].isin([0, 1]).all() and df["cancelled"].isin([0, 1]).all(), "C0: booked/cancelled не в {0, 1}"
    assert (df["cancelled"] <= df["booked"]).all(), "C0: отмена без брони"
    assert (df["revenue"] >= 0).all(), "C0: отрицательная revenue"
    assert (df.loc[df["booked"] == 0, "revenue"] == 0).all(), "C0: revenue > 0 без брони"

    n = len(df)
    n_b = int((df["group"] == "B").sum())
    srm_p = math.erfc(abs(n_b - n / 2) / math.sqrt(n / 4) / math.sqrt(2))
    assert srm_p > 0.001, f"C1: SRM, доля B = {n_b / n:.4f}, p = {srm_p:.2e}"

    rates = [params[k] for k in ("conv_weekday", "conv_weekend", "cancel_a", "cancel_b")]
    assert params["effect_early"] > params["effect_late"] > 0, "C2: нет затухающего эффекта новизны"
    assert params["effect_decay_days"] > 0, "C2: effect_decay_days <= 0"
    assert params["check_ratio_b"] < 1, "C2: брони в B не дешевле"
    assert params["cancel_b"] > params["cancel_a"], "C2: отмены в B не растут"
    assert all(0 < r < 1 for r in rates), "C2: конверсия или доля отмен вне (0, 1)"

    day = pd.to_datetime(df["date"]).sub(pd.Timestamp(START_DATE)).dt.days + 1
    is_b = df["group"] == "B"
    plan = df["cancelled"][day <= 14]
    a, b = plan[~is_b[day <= 14]], plan[is_b[day <= 14]]
    diff = b.mean() - a.mean()
    v = a.var(ddof=0) / len(a) + b.var(ddof=0) / len(b)
    cancel_p_d14 = 0.5 * math.erfc(diff / math.sqrt(v) / math.sqrt(2))
    assert cancel_p_d14 < 0.05, f"C3: рост отмен на день 14 не значим, p = {cancel_p_d14:.3f}"
    conv_diff = df.loc[is_b, "booked"].mean() - df.loc[~is_b, "booked"].mean()
    assert conv_diff > 0, f"C3: нет роста конверсии, разность = {conv_diff:.5f}"
    booked = df["booked"] == 1
    check_a = df.loc[booked & ~is_b, "revenue"].mean()
    check_b = df.loc[booked & is_b, "revenue"].mean()
    assert check_b < check_a, f"C3: брони в B не дешевле: {check_b:.0f} против {check_a:.0f}"
    return {"n": n, "n_b": n_b, "srm_p": float(srm_p), "cancel_p_d14": float(cancel_p_d14),
            "conv_diff_d28": float(conv_diff), "check_mean_a": float(check_a), "check_mean_b": float(check_b)}


def scenario_truth(params=TRUE_PARAMS):
    """Истина сценария без данных: параметры и средний эффект на конверсию по недельным когортам."""
    truth = {k: float(v) for k, v in params.items()}
    for week in range(4):
        days = np.arange(7 * week, 7 * week + 7)
        truth[f"effect_week{week + 1}"] = float(np.mean(effect_by_cohort(days, params)))
    return dict(sorted(truth.items()))


if __name__ == "__main__":
    out = Path(__file__).with_name("hotdeals_ab.csv")
    df = generate()
    df.to_csv(out, index=False)
    print(f"{out.name}: {len(df):,} строк")
    print(df.groupby("group")[["booked", "revenue", "cancelled"]].mean().round(4))
    checks = check_scenario(df)
    print("C0–C3 выполнены:", {k: round(float(v), 4) for k, v in checks.items()})
