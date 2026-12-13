"""
Генератор синтетических данных для семинара П7 «Финальный кейс».

Сценарий задан заранее: данные синтетические, а SEED подобран так, чтобы выполнялись
учебные условия C1–C5 (проверяются assert-ами в конце запуска). Это фиксация сценария,
а не свойство реальных данных.

Маркетплейс 14 дней тестирует новую главную страницу приложения, сплит 50/50,
единица рандомизации — пользователь, назначение — при первом заходе в тест.

Файлы:
    assignments.csv  user_id, group (A|B), date (YYYY-MM-DD), platform (ios|android|web),
                     app_version, user_agent
    events.csv       user_id, ts (YYYY-MM-DDTHH:MM:SSZ, UTC), event (exposure|purchase|support_ticket),
                     amount_rub (₽, только у purchase; пусто ⇔ не purchase)
    pre_period.csv   user_id, pre_revenue_rub_1 (дни −28…−15 до старта),
                     pre_revenue_rub_2 (дни −14…−1 до старта), ₽

Грязь ровно четырёх типов: точные дубли строк events; боты (user_agent содержит «bot»);
пользователи в обеих группах; события вне окна теста.
Поломка: в группе B у android 5.2 с дня 8 теряются события exposure.

Истинные эффекты — константы TRUE_* ниже; не подсматривайте в них до конца семинара.
Схема данных — practice-data/1 (specs/ENV-37 §A–C): истина сценария вынесена в truth.csv
(длинный ключ §D), формат таблиц объявлен в manifest.json (§E). Время — UTC: `date` —
день, `ts` — момент с суффиксом Z (§B).

Запуск: python generate_data.py [--out DIR]   (по умолчанию — папка скрипта)
"""

import argparse
import io
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

_ROOT = Path(__file__).resolve().parents[3]
if str(_ROOT / "env") not in sys.path:
    sys.path.insert(0, str(_ROOT / "env"))
import schema  # noqa: E402
import schema_convert  # noqa: E402  (единый словарь длинного ключа)  (env/schema.py: манифест practice-data/1, specs/ENV-37 §E)

SEED = 4
START_DATE = pd.Timestamp("2026-10-05")   # понедельник, день 1 теста
N_DAYS = 14
USERS_PER_DAY = 2_850                     # новых участников в день, обе группы

TRUE_REV_LIFT = 0.05          # относительный эффект на выручку на пользователя
TRUE_CONV_LIFT = 0.03         # относительный рост частоты покупок (конверсия растёт чуть меньше)
TRUE_TICKET_DIFF_PP = 0.15    # рост доли пользователей с обращением, п.п.
BASE_TICKET = 0.040           # доля пользователей с обращением в A
BROKEN_PLATFORM = "android"
BROKEN_VERSION = "5.2"
BROKEN_FROM_DAY = 8

N_BOTS = 250
N_BOTH_GROUPS = 90
N_DUPLICATES = 1_500
N_OUT_OF_WINDOW = 600

# параметры плана (как в разделах 2–3 ноутбука)
ALPHA, POWER, MDE_REL, DELTA_NI = 0.05, 0.80, 0.05, 0.003

TRUTH_META = {
    "seed": ("seed", "—"), "start_date": ("param", "date"),
    "rev_lift": ("param", "доля"), "conv_lift": ("param", "доля"),
    "ticket_diff_pp": ("param", "п.п."), "base_ticket": ("param", "доля"),
    "n_bots": ("count", "пользователь"), "n_both_groups": ("count", "пользователь"),
    "n_duplicates": ("count", "—"), "n_out_of_window": ("count", "—"),
    "broken_from_day": ("count", "—"),
}


def _num_text(value):
    "Значение ключа как текст: int — целым, float — repr-точностью (§«Округления нет»)."
    if isinstance(value, str):
        return value
    if isinstance(value, (int, np.integer)):
        return str(int(value))
    return repr(float(value))


def truth_table():
    "truth.csv в длинном формате §D: значения — константы TRUE_* без округления."
    keys = [("seed", SEED), ("start_date", START_DATE.strftime("%Y-%m-%d")),
            ("rev_lift", TRUE_REV_LIFT), ("conv_lift", TRUE_CONV_LIFT),
            ("ticket_diff_pp", TRUE_TICKET_DIFF_PP), ("base_ticket", BASE_TICKET),
            ("n_bots", N_BOTS), ("n_both_groups", N_BOTH_GROUPS),
            ("n_duplicates", N_DUPLICATES), ("n_out_of_window", N_OUT_OF_WINDOW),
            ("broken_from_day", BROKEN_FROM_DAY)]
    rows = [("global", key, _num_text(value), *TRUTH_META[key]) for key, value in keys]
    return pd.DataFrame(rows, columns=schema_convert.TRUTH_COLUMNS)


def write_csv(frame, path):
    "CSV схемы §E: UTF-8 без BOM, LF, без индекса (pandas на Windows иначе пишет CRLF)."
    buf = io.StringIO()
    frame.to_csv(buf, index=False, lineterminator="\n")
    Path(path).write_text(buf.getvalue(), encoding="utf-8", newline="")


GRAIN = {"assignments.csv": "assign", "events.csv": "events",
         "pre_period.csv": "pre", "truth.csv": "truth"}


def _ts(rng, day):
    """ISO-время внутри дня `day` (1 — первый день теста)."""
    sec = rng.integers(0, 86_400, size=len(day))
    t = START_DATE + pd.to_timedelta(np.asarray(day) - 1, unit="D") + pd.to_timedelta(sec, unit="s")
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def generate(seed=SEED):
    rng = np.random.default_rng(seed)

    # --- пользователи и назначение
    per_day = rng.poisson(USERS_PER_DAY, N_DAYS)
    n = int(per_day.sum())
    day = np.repeat(np.arange(1, N_DAYS + 1), per_day)
    uid = rng.choice(np.arange(1_000_000, 9_999_999), size=n + N_BOTS, replace=False)
    user_id, bot_id = uid[:n], uid[n:]
    group = np.where(rng.random(n) < 0.5, "A", "B")
    platform = rng.choice(["ios", "android", "web"], size=n, p=[0.35, 0.45, 0.20])
    version = np.where(rng.random(n) < 0.45, "5.2", "5.1")
    version = np.where(platform == "web", "web", version)
    ua = np.select(
        [platform == "ios", platform == "android"],
        [np.char.add(np.char.add("ShopApp/", version.astype(str)), " (iPhone; iOS 17.6)"),
         np.char.add(np.char.add("ShopApp/", version.astype(str)), " (Linux; Android 14)")],
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/129.0",
    )
    is_b = group == "B"

    # --- активность: частота покупок за 14 дней, вероятность визита в день
    lam = rng.gamma(shape=0.3, scale=4.0, size=n)
    visit_p = rng.beta(2, 5, size=n)
    amount_mu, amount_sigma = 7.0, 0.6

    # pre-период: две половины по 14 дней
    def period_revenue(rate):
        k = rng.poisson(rate)
        tot = np.zeros(len(rate))
        idx = np.repeat(np.arange(len(rate)), k)
        np.add.at(tot, idx, rng.lognormal(amount_mu, amount_sigma, k.sum()))
        return np.round(tot, 2)

    pre1, pre2 = period_revenue(lam), period_revenue(lam)

    # --- события теста
    left = N_DAYS - day + 1                                         # дней в тесте с назначения
    freq = lam * left / N_DAYS * np.where(is_b, 1 + TRUE_CONV_LIFT, 1.0)
    k_buy = rng.poisson(freq)
    bi = np.repeat(np.arange(n), k_buy)
    buy_day = day[bi] + np.floor(rng.random(len(bi)) * left[bi]).astype(int)
    amt_mult = np.where(is_b[bi], (1 + TRUE_REV_LIFT) / (1 + TRUE_CONV_LIFT), 1.0)
    buy_amt = np.round(rng.lognormal(amount_mu, amount_sigma, len(bi)) * amt_mult, 2)

    # exposure: день назначения + повторные визиты
    rep = np.repeat(np.arange(n), left)
    off = np.arange(len(rep)) - np.repeat(np.cumsum(left) - left, left)
    vis_day = day[rep] + off
    keep = (off == 0) | (rng.random(len(rep)) < visit_p[rep])
    ei, exp_day = rep[keep], vis_day[keep]

    # поломка логирования exposure
    broken = (is_b[ei] & (platform[ei] == BROKEN_PLATFORM) & (version[ei] == BROKEN_VERSION)
              & (exp_day >= BROKEN_FROM_DAY))
    ei, exp_day = ei[~broken], exp_day[~broken]

    # обращения в поддержку
    p_t = BASE_TICKET + np.where(is_b, TRUE_TICKET_DIFF_PP / 100, 0.0)
    has_t = rng.random(n) < p_t
    ti = np.flatnonzero(has_t)
    ti = np.concatenate([ti, ti[rng.random(len(ti)) < 0.1]])        # у части — второе обращение
    t_day = day[ti] + np.floor(rng.random(len(ti)) * left[ti]).astype(int)

    events = pd.concat([
        pd.DataFrame({"user_id": user_id[ei], "ts": _ts(rng, exp_day), "event": "exposure", "amount_rub": np.nan}),
        pd.DataFrame({"user_id": user_id[bi], "ts": _ts(rng, buy_day), "event": "purchase", "amount_rub": buy_amt}),
        pd.DataFrame({"user_id": user_id[ti], "ts": _ts(rng, t_day), "event": "support_ticket", "amount_rub": np.nan}),
    ], ignore_index=True)

    assignments = pd.DataFrame({
        "user_id": user_id, "group": group,
        "date": (START_DATE + pd.to_timedelta(day - 1, unit="D")).strftime("%Y-%m-%d"),
        "platform": platform, "app_version": version, "user_agent": ua,
    })
    pre = pd.DataFrame({"user_id": user_id, "pre_revenue_rub_1": pre1, "pre_revenue_rub_2": pre2})

    # --- грязь 1: боты (признак до воздействия — user_agent)
    b_day = rng.integers(1, N_DAYS + 1, N_BOTS)
    bots = pd.DataFrame({
        "user_id": bot_id, "group": rng.permutation(np.repeat(["A", "B"], N_BOTS // 2)),
        "date": (START_DATE + pd.to_timedelta(b_day - 1, unit="D")).strftime("%Y-%m-%d"),
        "platform": "web", "app_version": "web",
        "user_agent": rng.choice(["Mozilla/5.0 (compatible; Googlebot/2.1)", "Mozilla/5.0 (compatible; YandexBot/3.0)",
                                  "Mozilla/5.0 (compatible; AhrefsBot/7.0)"], N_BOTS),
    })
    k_bot = rng.integers(10, 40, N_BOTS)
    bj = np.repeat(np.arange(N_BOTS), k_bot)
    bot_day = np.minimum(b_day[bj] + rng.integers(0, 3, len(bj)), N_DAYS)
    bot_events = pd.DataFrame({"user_id": bot_id[bj], "ts": _ts(rng, bot_day), "event": "exposure", "amount_rub": np.nan})
    assignments = pd.concat([assignments, bots], ignore_index=True)
    events = pd.concat([events, bot_events], ignore_index=True)
    pre = pd.concat([pre, pd.DataFrame({"user_id": bot_id, "pre_revenue_rub_1": 0.0, "pre_revenue_rub_2": 0.0})],
                    ignore_index=True)

    # --- грязь 2: пользователи в обеих группах (вторая строка назначения с другой группой)
    both = assignments.iloc[:n].sample(N_BOTH_GROUPS, random_state=seed).copy()
    both["group"] = np.where(both["group"] == "A", "B", "A")
    assignments = pd.concat([assignments, both], ignore_index=True)

    # --- грязь 3: события вне окна теста (до старта и после конца)
    oi = rng.integers(0, n, N_OUT_OF_WINDOW)
    o_day = np.where(rng.random(N_OUT_OF_WINDOW) < 0.5, rng.integers(-2, 1, N_OUT_OF_WINDOW),
                     rng.integers(N_DAYS + 1, N_DAYS + 4, N_OUT_OF_WINDOW))
    o_ev = rng.choice(["exposure", "purchase"], N_OUT_OF_WINDOW, p=[0.6, 0.4])
    o_amt = np.where(o_ev == "purchase", np.round(rng.lognormal(amount_mu, amount_sigma, N_OUT_OF_WINDOW), 2), np.nan)
    events = pd.concat([events, pd.DataFrame({"user_id": user_id[oi], "ts": _ts(rng, o_day),
                                              "event": o_ev, "amount_rub": o_amt})], ignore_index=True)

    # --- грязь 4: точные дубли строк events
    events = pd.concat([events, events.sample(N_DUPLICATES, random_state=seed + 1)], ignore_index=True)

    events = events.sample(frac=1, random_state=seed + 2).sort_values("ts", kind="stable").reset_index(drop=True)
    assignments = assignments.sample(frac=1, random_state=seed + 3).reset_index(drop=True)
    pre = pre.sample(frac=1, random_state=seed + 4).reset_index(drop=True)
    return assignments, events, pre


# ---------------------------------------------------------------- самопроверка сценария
def _clean(assignments, events):
    a = assignments[~assignments["user_agent"].str.contains("bot", case=False)]
    n_groups = a.groupby("user_id")["group"].nunique()
    a = a[a["user_id"].isin(n_groups.index[n_groups == 1])].drop_duplicates("user_id")
    e = events.drop_duplicates()
    ts = pd.to_datetime(e["ts"], utc=True).dt.tz_localize(None)   # §B: ts в UTC с Z
    e = e[(ts >= START_DATE) & (ts < START_DATE + pd.Timedelta(days=N_DAYS))]
    return a, e[e["user_id"].isin(a["user_id"])]


def check_scenario(assignments, events, pre):
    a, e = _clean(assignments, events)
    z = stats.norm.ppf
    # C1: SRM
    exp_users = a[a["user_id"].isin(e.loc[e["event"] == "exposure", "user_id"])]
    srm_exp = stats.chisquare(exp_users["group"].value_counts().to_numpy()).pvalue
    srm_itt = stats.chisquare(a["group"].value_counts().to_numpy()).pvalue
    assert srm_exp < 0.001 and srm_itt > 0.05, f"C1: {srm_exp=}, {srm_itt=}"
    # C2: A/A по pre-периоду
    d = a.merge(pre, on="user_id", how="left")
    d["pre"] = d["pre_revenue_rub_1"] + d["pre_revenue_rub_2"]
    p_aa = stats.ttest_ind(d.loc[d.group == "B", "pre"], d.loc[d.group == "A", "pre"], equal_var=False).pvalue
    assert p_aa > 0.05, f"C2: {p_aa=}"
    # C3: длительность без CUPED > 14, с CUPED <= 14
    base, sd = d["pre_revenue_rub_2"].mean(), d["pre_revenue_rub_2"].std()
    rho = d["pre_revenue_rub_1"].corr(d["pre_revenue_rub_2"])
    k = (z(1 - ALPHA / 2) + z(POWER)) ** 2
    n_plain = k * 2 * sd ** 2 / (MDE_REL * base) ** 2
    n_cuped = n_plain * (1 - rho ** 2)
    days = lambda n_g: 7 * int(np.ceil(2 * n_g / USERS_PER_DAY / 7))
    assert days(n_plain) > 14 and days(n_cuped) <= 14, f"C3: {days(n_plain)=}, {days(n_cuped)=}"
    # C4: CUPED по основной метрике
    rev = e[e["event"] == "purchase"].groupby("user_id")["amount_rub"].sum()
    d["y"] = d["user_id"].map(rev).fillna(0.0)
    theta = np.cov(d["y"], d["pre"])[0, 1] / d["pre"].var()
    d["y_cuped"] = d["y"] - theta * (d["pre"] - d["pre"].mean())
    ya, yb = d.loc[d.group == "A", "y_cuped"], d.loc[d.group == "B", "y_cuped"]
    diff = yb.mean() - ya.mean()
    se = np.sqrt(ya.var() / len(ya) + yb.var() / len(yb))
    assert diff - z(0.975) * se > 0, f"C4: lower={diff - z(0.975) * se}"
    # C5: guardrail
    tick = set(e.loc[e["event"] == "support_ticket", "user_id"])
    d["t"] = d["user_id"].isin(tick).astype(float)
    pa, pb = d.loc[d.group == "A", "t"].mean(), d.loc[d.group == "B", "t"].mean()
    na, nb = (d.group == "A").sum(), (d.group == "B").sum()
    se_t = np.sqrt(pa * (1 - pa) / na + pb * (1 - pb) / nb)
    p_harm = stats.norm.sf((pb - pa) / se_t)
    upper90 = pb - pa + z(0.95) * se_t
    assert p_harm > 0.05 and upper90 >= DELTA_NI, f"C5: {p_harm=}, {upper90=}"
    return {"srm_exp": srm_exp, "srm_itt": srm_itt, "p_aa": p_aa, "days_plain": days(n_plain),
            "days_cuped": days(n_cuped), "rho": rho, "cuped_lower": diff - z(0.975) * se,
            "p_harm": p_harm, "upper90_pp": 100 * upper90}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--out", default=str(Path(__file__).resolve().parent))
    out = Path(parser.parse_args().out)
    out.mkdir(parents=True, exist_ok=True)
    assignments, events, pre = generate()
    write_csv(assignments, out / "assignments.csv")
    write_csv(events, out / "events.csv")
    write_csv(pre, out / "pre_period.csv")
    write_csv(truth_table(), out / "truth.csv")
    manifest = schema.manifest_for_dir(out, "П7", GRAIN, SEED, truth_file="truth.csv")
    schema.save_manifest(manifest, out)
    res = check_scenario(assignments, events, pre)
    print(f"assignments: {len(assignments)}, events: {len(events)}, pre_period: {len(pre)}")
    print("C1–C5 выполнены:", {k: round(float(v), 4) for k, v in res.items()})
