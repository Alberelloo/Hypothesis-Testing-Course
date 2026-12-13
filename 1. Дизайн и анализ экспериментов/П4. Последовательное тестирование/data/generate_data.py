"""
Генератор синтетических данных для практики П4 «Последовательное тестирование».

Сервис бронирования отелей тестирует блок «Горящие предложения» на главной странице.
Одна строка — один пользователь, впервые попавший в тест (28 дней, сплит 50/50):

    user_id      идентификатор пользователя
    date         день первого захода
    group        A — без блока, B — с блоком
    converted    сделал ли бронирование (0/1), бывший booked
    revenue_rub  стоимость бронирования, ₽ (0, если брони нет)
    cancelled    отменил ли бронирование (0/1)

Истинные эффекты заданы в TRUE_PARAMS. Не подсматривайте в них до раздела 7:
там они раскрываются и в самой практике. Схема данных — practice-data/1
(specs/ENV-37 §A–C): истина сценария вынесена в truth.csv (длинный ключ §D),
формат таблиц объявлен в manifest.json (§E).

Запуск: python generate_data.py [--out DIR]  (по умолчанию — папка скрипта)
"""

import argparse
import io
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

_ROOT = Path(__file__).resolve().parents[3]
if str(_ROOT / "env") not in sys.path:
    sys.path.insert(0, str(_ROOT / "env"))
import schema  # noqa: E402
import schema_convert  # noqa: E402  (единый словарь длинного ключа)  (env/schema.py: манифест practice-data/1, specs/ENV-37 §E)

TRUTH_META = {
    "seed": ("seed", "—"), "start_date": ("param", "date"),
    "conv_weekday": ("param", "доля"), "conv_weekend": ("param", "доля"),
    "effect_early": ("param", "доля"), "effect_late": ("param", "доля"),
    "effect_decay_days": ("param", "—"), "check_median": ("param", "₽"),
    "check_sigma": ("param", "—"), "check_ratio_b": ("param", "—"),
    "cancel_a": ("param", "доля"), "cancel_b": ("param", "доля"),
}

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


def _num_text(value):
    """Значение ключа как текст: int — целым, float — repr-точностью (§«Округления нет»)."""
    if isinstance(value, str):
        return value
    if isinstance(value, (int, np.integer)):
        return str(int(value))
    return repr(float(value))


def truth_table():
    """truth.csv в длинном формате §D: значения — константы TRUE_PARAMS без округления."""
    keys = [("seed", SEED), ("start_date", START_DATE),
            ("conv_weekday", TRUE_PARAMS["conv_weekday"]), ("conv_weekend", TRUE_PARAMS["conv_weekend"]),
            ("effect_early", TRUE_PARAMS["effect_early"]), ("effect_late", TRUE_PARAMS["effect_late"]),
            ("effect_decay_days", TRUE_PARAMS["effect_decay_days"]),
            ("check_median", TRUE_PARAMS["check_median"]), ("check_sigma", TRUE_PARAMS["check_sigma"]),
            ("check_ratio_b", TRUE_PARAMS["check_ratio_b"]),
            ("cancel_a", TRUE_PARAMS["cancel_a"]), ("cancel_b", TRUE_PARAMS["cancel_b"])]
    rows = [("global", key, _num_text(value), *TRUTH_META[key]) for key, value in keys]
    return pd.DataFrame(rows, columns=schema_convert.TRUTH_COLUMNS)


def write_csv(frame, path):
    """CSV схемы §E: UTF-8 без BOM, `\\n`, без индекса (pandas на Windows иначе пишет CRLF)."""
    buf = io.StringIO()
    frame.to_csv(buf, index=False, lineterminator="\n")
    Path(path).write_text(buf.getvalue(), encoding="utf-8", newline="")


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
            "converted": booked.astype(int),
            "revenue_rub": np.round(check * booked).astype(float),
            "cancelled": (booked & cancel).astype(int),
        }))
        next_id += n_users
    return pd.concat(frames, ignore_index=True)


def check_scenario(df, params=TRUE_PARAMS):
    """Самопроверка: данные и сценарий соответствуют тому, что утверждает практика П4 (C0–C3)."""
    cols = ["user_id", "date", "group", "converted", "revenue_rub", "cancelled"]
    assert list(df.columns) == cols, f"C0: столбцы {list(df.columns)} вместо {cols}"
    assert df["user_id"].is_unique, "C0: user_id не уникален"
    expected_dates = set(pd.date_range(START_DATE, periods=N_DAYS).strftime("%Y-%m-%d"))
    assert set(df["date"].astype(str)) == expected_dates, f"C0: даты не равны {N_DAYS} дням подряд от {START_DATE}"
    assert set(df["group"]) == {"A", "B"}, f"C0: группы {sorted(set(df['group']))} вместо ['A', 'B']"
    assert df["converted"].isin([0, 1]).all() and df["cancelled"].isin([0, 1]).all(), "C0: converted/cancelled не в {0, 1}"
    assert (df["cancelled"] <= df["converted"]).all(), "C0: отмена без брони"
    assert (df["revenue_rub"] >= 0).all(), "C0: отрицательная revenue_rub"
    assert (df.loc[df["converted"] == 0, "revenue_rub"] == 0).all(), "C0: revenue_rub > 0 без брони"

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
    conv_diff = df.loc[is_b, "converted"].mean() - df.loc[~is_b, "converted"].mean()
    assert conv_diff > 0, f"C3: нет роста конверсии, разность = {conv_diff:.5f}"
    booked = df["converted"] == 1
    check_a = df.loc[booked & ~is_b, "revenue_rub"].mean()
    check_b = df.loc[booked & is_b, "revenue_rub"].mean()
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


GRAIN = {"hotdeals_ab.csv": "obs", "truth.csv": "truth"}


def main(out_dir=None):
    out = Path(out_dir) if out_dir else Path(__file__).resolve().parent
    out.mkdir(parents=True, exist_ok=True)
    df = generate()
    checks = check_scenario(df)
    write_csv(df, out / "hotdeals_ab.csv")
    write_csv(truth_table(), out / "truth.csv")
    manifest = schema.manifest_for_dir(out, "П4", GRAIN, SEED, truth_file="truth.csv")
    schema.save_manifest(manifest, out)
    print(f"hotdeals_ab.csv: {len(df):,} строк")
    print(df.groupby("group")[["converted", "revenue_rub", "cancelled"]].mean().round(4))
    print("C0–C3 выполнены:", {k: round(float(v), 4) for k, v in checks.items()})
    return checks


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--out", default=None)
    main(parser.parse_args().out)

