"""
Генератор синтетических данных для практики П2 «Тестирование новой страницы чекаута».

Одна строка — один пользователь, дошедший до чекаута за время теста (14 дней):

    user_id            идентификатор пользователя
    date               день первого захода на чекаут
    group              A — старый чекаут, B — новый (20% трафика)
    converted          оформил ли заказ (0/1)
    revenue_rub        выручка с пользователя, ₽ (0, если заказа нет)
    checkout_time_sec  время на странице чекаута, с
    payment_error      была ли ошибка оплаты (0/1)

В данные специально подложены проблемы логирования: дубли строк и пользователи,
попавшие в обе группы. Истинные эффекты заданы в TRUE_PARAMS — не подсматривайте
в них до конца практики. Схема данных — practice-data/1 (specs/ENV-37 §A–C):
истина сценария вынесена в truth.csv (длинный ключ §D), формат таблиц объявлен
в manifest.json (§E).

Запуск: python generate_data.py [--out DIR]  (по умолчанию — папка скрипта)
"""

import argparse
import hashlib
import io
import sys
from pathlib import Path

import numpy as np
import pandas as pd

_ROOT = Path(__file__).resolve().parents[3]
if str(_ROOT / "env") not in sys.path:
    sys.path.insert(0, str(_ROOT / "env"))
import schema  # noqa: E402
import schema_convert  # noqa: E402  (единый словарь длинного ключа)  (env/schema.py: манифест practice-data/1, specs/ENV-37 §E)

SEED = 2035
SALT = "checkout-v2"
SHARE_B = 0.20
START_DATE = "2026-09-07"            # понедельник
N_DAYS = 14
USERS_PER_DAY = 7_500

TRUE_PARAMS = {
    #            A        B
    "conv":     (0.700,   0.711),    # конверсия в заказ
    "aov_mu":   (7.80,    7.80),     # log-среднее суммы заказа (средний чек не меняется)
    "aov_sigma": 0.80,
    "time_mu":  (np.log(95), np.log(95 * 0.98)),   # медиана времени на чекауте: −2% в B
    "time_sigma": 0.60,
    "pay_err":  (0.0200,  0.0225),   # доля пользователей с ошибкой оплаты
}

N_DUPLICATES = 250                   # строки, записанные в лог дважды
N_BOTH_GROUPS = 60                   # пользователи, попавшие в обе группы

# kind/unit ключа истины (§D): словарь конвертера `env/schema_convert.py` править в ENV-37c
# запрещено, а П2 в его TRUTH_META нет, поэтому доменный словарь живёт рядом со сценарием.
TRUTH_META = {
    "seed": ("seed", "—"), "start_date": ("param", "date"),
    "conv_a": ("param", "доля"), "conv_b": ("param", "доля"),
    "aov_mu_a": ("param", "—"), "aov_mu_b": ("param", "—"), "aov_sigma": ("param", "—"),
    "time_mu_a": ("param", "—"), "time_mu_b": ("param", "—"), "time_sigma": ("param", "—"),
    "pay_err_a": ("param", "доля"), "pay_err_b": ("param", "доля"),
    "n_duplicates": ("count", "—"), "n_both_groups": ("count", "—"),
}


def truth_table():
    """truth.csv в длинном формате §D: значения — константы TRUE_PARAMS без округления."""
    keys = [
        ("seed", SEED), ("start_date", START_DATE),
        ("conv_a", TRUE_PARAMS["conv"][0]), ("conv_b", TRUE_PARAMS["conv"][1]),
        ("aov_mu_a", TRUE_PARAMS["aov_mu"][0]), ("aov_mu_b", TRUE_PARAMS["aov_mu"][1]),
        ("aov_sigma", TRUE_PARAMS["aov_sigma"]),
        ("time_mu_a", float(np.log(95))), ("time_mu_b", float(np.log(95 * 0.98))),
        ("time_sigma", TRUE_PARAMS["time_sigma"]),
        ("pay_err_a", TRUE_PARAMS["pay_err"][0]), ("pay_err_b", TRUE_PARAMS["pay_err"][1]),
        ("n_duplicates", N_DUPLICATES), ("n_both_groups", N_BOTH_GROUPS),
    ]
    rows = [("global", key, _num_text(value), *TRUTH_META[key]) for key, value in keys]
    return pd.DataFrame(rows, columns=schema_convert.TRUTH_COLUMNS)


def _num_text(value):
    """Значение ключа как текст: int — целым, float — repr-точностью (§«Округления нет»)."""
    if isinstance(value, str):
        return value
    if isinstance(value, (int, np.integer)):
        return str(int(value))
    return repr(float(value))


def write_csv(frame, path):
    """CSV схемы §E: UTF-8 без BOM, `\\n`, без индекса (pandas на Windows иначе пишет CRLF)."""
    buf = io.StringIO()
    frame.to_csv(buf, index=False, lineterminator="\n")
    Path(path).write_text(buf.getvalue(), encoding="utf-8", newline="")


GRAIN = {"checkout_ab.csv": "obs", "truth.csv": "truth"}


def assign_group(user_id, salt=SALT, share_b=SHARE_B):
    """Детерминированное назначение группы хешем от соли и user_id."""
    h = int(hashlib.md5(f"{salt}:{user_id}".encode()).hexdigest(), 16)
    return "B" if h % 10_000 < share_b * 10_000 else "A"


def generate(seed=SEED):
    rng = np.random.default_rng(seed)

    users_per_day = rng.poisson(USERS_PER_DAY, size=N_DAYS)
    n = int(users_per_day.sum())
    dates = np.repeat(pd.date_range(START_DATE, periods=N_DAYS).strftime("%Y-%m-%d"), users_per_day)
    user_ids = rng.choice(np.arange(1_000_000, 10_000_000), size=n, replace=False)
    groups = np.array([assign_group(u) for u in user_ids])
    is_b = (groups == "B").astype(int)

    def pick(param):
        a, b = TRUE_PARAMS[param]
        return np.where(is_b, b, a)

    converted = (rng.random(n) < pick("conv")).astype(int)
    order_value = rng.lognormal(pick("aov_mu"), TRUE_PARAMS["aov_sigma"])
    revenue = np.round(converted * order_value, 2)
    checkout_time = np.round(rng.lognormal(pick("time_mu"), TRUE_PARAMS["time_sigma"]), 1)
    payment_error = (rng.random(n) < pick("pay_err")).astype(int)

    df = pd.DataFrame({
        "user_id": user_ids,
        "date": dates,
        "group": groups,
        "converted": converted,
        "revenue_rub": revenue,
        "checkout_time_sec": checkout_time,
        "payment_error": payment_error,
    })

    # Пользователи в обеих группах: повторная запись с «чужой» группой и своими метриками
    both = df.sample(N_BOTH_GROUPS, random_state=seed).copy()
    both["group"] = np.where(both["group"] == "A", "B", "A")
    both["converted"] = (rng.random(N_BOTH_GROUPS) < 0.7).astype(int)
    both["revenue_rub"] = np.round(both["converted"] * rng.lognormal(7.8, 0.8, N_BOTH_GROUPS), 2)

    # Дубли: те же строки ещё раз
    dups = df.sample(N_DUPLICATES, random_state=seed + 1)

    df = pd.concat([df, both, dups], ignore_index=True)
    return df.sample(frac=1, random_state=seed + 2).reset_index(drop=True)


def main(out_dir=None):
    out = Path(out_dir) if out_dir else Path(__file__).resolve().parent
    out.mkdir(parents=True, exist_ok=True)
    data = generate()
    write_csv(data, out / "checkout_ab.csv")
    write_csv(truth_table(), out / "truth.csv")
    manifest = schema.manifest_for_dir(out, "П2", GRAIN, SEED, truth_file="truth.csv")
    schema.save_manifest(manifest, out)
    print(f"checkout_ab.csv: {len(data)} строк; truth: {len(truth_table())} ключей")
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--out", default=None)
    main(parser.parse_args().out)
