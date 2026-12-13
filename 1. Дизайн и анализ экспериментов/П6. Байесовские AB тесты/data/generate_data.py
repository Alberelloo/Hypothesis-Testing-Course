"""
Генератор синтетических данных для семинара П6 «Байесовские AB тесты».

Сценарий задан заранее: данные синтетические, а SEED выбран как первое зерно, начиная с 1, на котором
выполняются учебные условия C1–C6 (проверяются assert-ами при запуске). Проверены зёрна 1…SEED (SEED = 3);
при EARLY_DAYS = 2 на зёрнах 1…200 C1–C6 не выполнялись ни разу (C3 недостижимо), поэтому EARLY_DAYS = 1
(ADR 0032). Это фиксация сценария, а не свойство реальных данных и не свойство байесовского метода.

Подписочный сервис тестирует вёрстку страницы выбора тарифа: A — старая, B — новая. Единица рандомизации
и анализа — пользователь. Метрика — конверсия в оплату: доля пользователей, увидевших страницу, которые
оплатили тариф. Модель основного набора: конверсия пользователя — независимый Бернулли с θ своего варианта
(THETA_A, THETA_B), одинаковой во все дни; день показа — равномерный на 1…DAYS; в каждом варианте
USERS_PER_DAY · DAYS пользователей.

План до данных (plan.csv, зафиксирован FIXED_ON, раньше дня 1 = START_DATE): допустимые ожидаемые потери
EPS_RUB, ценность одной конверсии V_RUB, горизонт решения N_H пользователей и три приора Beta(a, b),
общие для A и B: flat = Beta(1, 1), weak = Beta(4, 96), strong_wrong = Beta(75, 2925) (центр 0.025,
a + b = 3000 — «сильный» приор с чужой страницы).

«Второй запуск» (second_run.csv): та же страница при другой структуре тарифов, конверсия THETA2 в обоих
вариантах, N2 пользователей на вариант; оплативший выбирает тариф 990 ₽ или 2490 ₽, доля дорогого тарифа
в A и B разная, поэтому средняя сумма оплаты V2_A = 990 + 1500 · P_EXP_A и V2_B = 990 + 1500 · P_EXP_B
различаются (перевод потерь через общее V на этом наборе недопустим).

Файлы слушателя (схема practice-data/1, specs/ENV-37 §A–C):
    users.csv       user_id, group (A|B), date (YYYY-MM-DD, день теста), converted (0|1)
    plan.csv        parameter, value, unit, fixed_on
    second_run.csv  user_id, group (A|B), converted (0|1), revenue_rub (0 при converted = 0), date
Ключ (известная истина генератора):
    truth.csv       scope, key, value, kind, unit — theta_A, theta_B, theta2_A, theta2_B, V2_A, V2_B,
                    V_rub, start_date (день 1 теста, понедельник)
Манифест данных:
    manifest.json   practice-data/1 (specs/ENV-37 §E): seed, grain, строки и sha256 таблиц

Условия сценария (check_scenario). Ранний срез — дни ≤ EARLY_DAYS, итоговый — все дни; L₽(B) = L(B) · V_RUB · N_H;
P(B > A) и L(B) считаются точно (quad):
    C1  ранний срез, flat: 0.90 ≤ P(B > A) < 0.99 и L₽(B) > EPS_RUB;
    C2  итоговый срез, flat: L₽(B) < EPS_RUB и P(B > A) > 0.99;
    C3  ранний срез: P(B > A) при strong_wrong меньше, чем при flat, минимум на 0.05; на итоговом срезе
        разница меньше 0.02;
    C4  итоговый срез, flat: |P(B > A) − (1 − p_one)| < 0.01, p_one — односторонний z-тест с объединённой дисперсией;
    C5  второй запуск: 95% интервал Уэлча для mean(amount | converted, B) − mean(amount | converted, A) не содержит 0;
    C6  итоговый срез, flat: апостериорные средние в пределах 4 апостериорных sd от THETA_A и THETA_B.

Запуск: python generate_data.py [--out DIR]   (по умолчанию — папка скрипта)
"""

import argparse
import datetime
import io
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import integrate, stats
from scipy.special import betaln

_ROOT = Path(__file__).resolve().parents[3]
if str(_ROOT / "env") not in sys.path:
    sys.path.insert(0, str(_ROOT / "env"))
import schema  # noqa: E402  (env/schema.py: манифест practice-data/1, specs/ENV-37 §E)
import schema_convert  # noqa: E402  (единый словарь kind/unit ключа истины)

SEED = 3                      # первое зерно с 1, на котором выполняются C1–C6 (проверены зёрна 1…3)
THETA_A = 0.040               # истинная конверсия A
THETA_B = 0.046               # истинная конверсия B
USERS_PER_DAY = 2000          # пользователей в день на вариант (в среднем: день равномерный)
DAYS = 14
EARLY_DAYS = 1                # ранний срез: дни 1…EARLY_DAYS (при 2 на зёрнах 1…200 C1–C6 недостижимы, ADR 0032)
START_DATE = "2026-11-02"     # дата дня 1
FIXED_ON = "2026-10-30"       # дата фиксации плана, раньше дня 1

V_RUB = 1500                  # ценность одной конверсии, ₽
N_H = 200_000                 # пользователей на горизонте решения
EPS_RUB = 5_000               # допустимые ожидаемые потери решения «запускаем B», ₽
PRIORS = {"flat": (1, 1), "weak": (4, 96), "strong_wrong": (75, 2925)}   # Beta(a, b), общие для A и B

THETA2 = 0.045                # второй запуск: конверсия в обоих вариантах
N2 = 10_000                   # второй запуск: пользователей на вариант
TARIFFS = (990, 2490)         # ₽
P_EXP_A = 0.34                # доля дорогого тарифа среди оплативших в A: V2_A = 1500
P_EXP_B = 0.11                # то же в B: V2_B = 1155

V2_A = TARIFFS[0] + (TARIFFS[1] - TARIFFS[0]) * P_EXP_A
V2_B = TARIFFS[0] + (TARIFFS[1] - TARIFFS[0]) * P_EXP_B


def day_to_date(day):
    """§B: `date = start_date + (day − 1)`; `day` — производное число, в данных не хранится."""
    return (datetime.date.fromisoformat(START_DATE) + datetime.timedelta(days=int(day) - 1)).isoformat()


def last_date(max_day):
    """Дата последнего дня среза «первые max_day дней»."""
    return day_to_date(max_day)


def write_csv(frame, path):
    """CSV схемы §E: UTF-8 без BOM, `\\n`, без индекса (pandas на Windows иначе пишет CRLF)."""
    buf = io.StringIO()
    frame.to_csv(buf, index=False, lineterminator="\n")
    Path(path).write_text(buf.getvalue(), encoding="utf-8", newline="")


def truth_table():
    """truth.csv в длинном формате §D: scope,key,value,kind,unit; kind/unit — словарь конвертера (§F)."""
    keys = [("theta_A", THETA_A), ("theta_B", THETA_B), ("theta2_A", THETA2), ("theta2_B", THETA2),
            ("V2_A", V2_A), ("V2_B", V2_B), ("V_rub", float(V_RUB))]
    meta = schema_convert.TRUTH_META["П6"]
    rows = [("global", key, repr(float(value)), *meta[key]) for key, value in keys]
    rows.append(("global", "start_date", START_DATE, "param", "date"))
    return pd.DataFrame(rows, columns=list(schema_convert.TRUTH_COLUMNS))


def generate(seed=SEED):
    """Возвращает (users, plan, second_run, truth) как DataFrame. Детерминирован по seed."""
    rng = np.random.default_rng(seed)
    n_var = USERS_PER_DAY * DAYS

    # основной набор
    parts = []
    for group, theta in [("A", THETA_A), ("B", THETA_B)]:
        days = rng.integers(1, DAYS + 1, size=n_var)
        parts.append(pd.DataFrame({
            "group": group,
            "date": [day_to_date(d) for d in days],
            "converted": (rng.random(n_var) < theta).astype(int),
        }))
    users = pd.concat(parts, ignore_index=True)
    users.insert(0, "user_id", rng.choice(np.arange(100_000, 1_000_000), size=len(users), replace=False))
    users = users.sort_values(["date", "user_id"], kind="mergesort").reset_index(drop=True)

    # второй запуск: у него нет дней — снимок внутри окна теста, все строки датированы днём старта
    parts = []
    for group, p_exp in [("A", P_EXP_A), ("B", P_EXP_B)]:
        conv = (rng.random(N2) < THETA2).astype(int)
        amount = np.where(rng.random(N2) < p_exp, TARIFFS[1], TARIFFS[0]) * conv
        parts.append(pd.DataFrame({"group": group, "converted": conv, "revenue_rub": amount.astype(float)}))
    second_run = pd.concat(parts, ignore_index=True)
    second_run.insert(0, "user_id", rng.choice(np.arange(1_000_000, 2_000_000), size=len(second_run), replace=False))
    second_run["date"] = START_DATE
    second_run = second_run.sort_values("user_id", kind="mergesort").reset_index(drop=True)

    plan_rows = [("eps_rub", EPS_RUB, "₽"), ("V_rub", V_RUB, "₽ за конверсию"), ("N_h", N_H, "пользователей")]
    for name, key in [("flat", "flat"), ("weak", "weak"), ("strong", "strong_wrong")]:
        a, b = PRIORS[key]
        plan_rows += [(f"prior_{name}_a", a, "—"), (f"prior_{name}_b", b, "—")]
    plan = pd.DataFrame(plan_rows, columns=["parameter", "value", "unit"])
    plan["fixed_on"] = FIXED_ON

    truth = truth_table()
    return users, plan, second_run, truth


# ---------------------------------------------------------------- расчёты (те же формулы, что в ноутбуке)
def counts(users, max_day):
    """{группа: (x, n)} по пользователям первых max_day дней (date ≤ последний день среза)."""
    s = users[users["date"] <= last_date(max_day)].groupby("group")["converted"].agg(["sum", "size"])
    return {v: (int(s.loc[v, "sum"]), int(s.loc[v, "size"])) for v in ["A", "B"]}


def posterior(x, n, a, b):
    """Сопряжённость: Beta(a, b) и x успехов из n -> Beta(a + x, b + n - x)."""
    return a + x, b + n - x


def p_b_gt_a_exact(post_a, post_b):
    """P(θ_B > θ_A) = ∫ f_B(y) F_A(y) dy на области, где сосредоточена плотность B."""
    da, db = stats.beta(*post_a), stats.beta(*post_b)
    lo, hi = db.ppf([1e-10, 1 - 1e-10])
    val, _ = integrate.quad(lambda y: db.pdf(y) * da.cdf(y), lo, hi, limit=200)
    return val


def p_b_gt_a_miller(post_a, post_b):
    """Формула Эвана Миллера для целого первого параметра апостериора B."""
    a_a, b_a = post_a
    a_b, b_b = post_b
    i = np.arange(a_b)
    terms = betaln(a_a + i, b_a + b_b) - np.log(b_b + i) - betaln(1 + i, b_b) - betaln(a_a, b_a)
    return float(np.exp(terms).sum())


def expected_loss_b(post_a, post_b):
    """L(B) = E[max(θ_A − θ_B, 0)] = ∫ f_B(y) [m_A S_{a+1,b}(y) − y S_{a,b}(y)] dy."""
    a_a, b_a = post_a
    da, da1, db = stats.beta(a_a, b_a), stats.beta(a_a + 1, b_a), stats.beta(*post_b)
    m_a = a_a / (a_a + b_a)
    lo, hi = db.ppf([1e-10, 1 - 1e-10])
    val, _ = integrate.quad(lambda y: db.pdf(y) * (m_a * da1.sf(y) - y * da.sf(y)), lo, hi, limit=200)
    return val


def z_test_pooled(x_a, n_a, x_b, n_b):
    """z-тест с объединённой дисперсией: (z, p_one для H1: θ_B > θ_A, p_two)."""
    p_pool = (x_a + x_b) / (n_a + n_b)
    z = (x_b / n_b - x_a / n_a) / np.sqrt(p_pool * (1 - p_pool) * (1 / n_a + 1 / n_b))
    return z, stats.norm.sf(z), 2 * stats.norm.sf(abs(z))


def welch_ci(sample_a, sample_b, level=0.95):
    """Разность средних B − A и интервал Уэлча."""
    res = stats.ttest_ind(sample_b, sample_a, equal_var=False)
    ci = res.confidence_interval(level)
    return float(np.mean(sample_b) - np.mean(sample_a)), float(ci.low), float(ci.high)


def check_scenario(users, plan, second_run, truth):
    """Assert-ы C1–C6 (см. docstring модуля). Возвращает словарь проверенных величин."""
    pv = plan.set_index("parameter")["value"]
    scale = pv["V_rub"] * pv["N_h"]
    out = {}
    res = {}
    for slice_name, max_day in [("early", EARLY_DAYS), ("final", DAYS)]:
        c = counts(users, max_day)
        for prior, (a, b) in PRIORS.items():
            post_a, post_b = posterior(*c["A"], a, b), posterior(*c["B"], a, b)
            res[slice_name, prior] = {"p": p_b_gt_a_exact(post_a, post_b),
                                      "loss_rub": expected_loss_b(post_a, post_b) * scale,
                                      "post_a": post_a, "post_b": post_b}
        out[f"z_{slice_name}"], out[f"p_one_{slice_name}"], _ = z_test_pooled(*c["A"], *c["B"])
    e, f = res["early", "flat"], res["final", "flat"]
    # C1
    assert 0.90 <= e["p"] < 0.99 and e["loss_rub"] > pv["eps_rub"], f"C1: {e['p']=}, {e['loss_rub']=}"
    # C2
    assert f["loss_rub"] < pv["eps_rub"] and f["p"] > 0.99, f"C2: {f['p']=}, {f['loss_rub']=}"
    # C3
    d_early = e["p"] - res["early", "strong_wrong"]["p"]
    d_final = abs(f["p"] - res["final", "strong_wrong"]["p"])
    assert d_early >= 0.05 and d_final < 0.02, f"C3: {d_early=}, {d_final=}"
    # C4
    gap = abs(f["p"] - (1 - out["p_one_final"]))
    assert gap < 0.01, f"C4: {gap=}"
    # C5
    paid = second_run[second_run["converted"] == 1]
    diff, lo, hi = welch_ci(paid.loc[paid.group == "A", "revenue_rub"],
                            paid.loc[paid.group == "B", "revenue_rub"])
    assert not (lo <= 0 <= hi), f"C5: [{lo}, {hi}]"
    # C6
    tv = truth.set_index("key")["value"]
    tv = tv[tv.index != "start_date"].astype(float)
    for v, post in [("A", f["post_a"]), ("B", f["post_b"])]:
        a, b = post
        mean, sd = a / (a + b), np.sqrt(a * b / ((a + b) ** 2 * (a + b + 1)))
        assert abs(mean - tv[f"theta_{v}"]) <= 4 * sd, f"C6 {v}: {mean=}, {sd=}"
    out.update({"p_early_flat": e["p"], "loss_rub_early_flat": e["loss_rub"], "p_final_flat": f["p"],
                "loss_rub_final_flat": f["loss_rub"], "p_early_strong": res["early", "strong_wrong"]["p"],
                "p_final_strong": res["final", "strong_wrong"]["p"], "c4_gap": gap,
                "welch_diff": diff, "welch_low": lo, "welch_high": hi})
    return out


GRAIN = {"users.csv": "obs", "second_run.csv": "obs", "plan.csv": "plan", "truth.csv": "truth"}


def main(out_dir=None):
    out = Path(out_dir) if out_dir else Path(__file__).resolve().parent
    out.mkdir(parents=True, exist_ok=True)
    users, plan, second_run, truth = generate()
    res = check_scenario(users, plan, second_run, truth)
    write_csv(users, out / "users.csv")
    write_csv(plan, out / "plan.csv")
    write_csv(second_run, out / "second_run.csv")
    write_csv(truth, out / "truth.csv")
    manifest = schema.manifest_for_dir(out, "П6", GRAIN, SEED, truth_file="truth.csv",
                                      metric={"users.csv": "converted"})
    schema.save_manifest(manifest, out)
    print(f"users: {len(users)}, second_run: {len(second_run)}")
    print("C1–C6 выполнены:", {k: round(float(v), 6) for k, v in res.items()})
    return res


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--out", default=None)
    main(parser.parse_args().out)
