"""Детерминированный генератор `ecom-prepay/1` (P1-05, спека §5.3, §6).

Пайплайн «новый посетитель → регистрация → первый заказ → повторный заказ» плюс заказы существующих
пользователей и грязь лога в объявленном числе. Единица рандомизации — новый посетитель; гарандрейл —
доля зарегистрировавшихся среди назначенных новых посетителей; основная метрика — ITT по назначенным
новым посетителям (заказы бывают только у зарегистрировавшихся, знаменатель — все назначенные).

Те же инварианты P10, что у `kit/dgp.py`: единственный источник случайности — `numpy.random.default_rng(seed)`,
таблицы рисуются только равномерными числами `Generator.random`, числа в CSV — целые, разделитель строк — `\\n`,
UTF-8, без индекса. Общие помощники (`_row`, `_csv`, `_rounded`, `_exact_duplicates`, `_failed`) берутся из
`kit/dgp.py` без изменений.
"""
import math
from datetime import date, timedelta

import numpy as np

from . import tools
from .dgp import (TRUTH_SCHEMA, _csv, _exact_duplicates, _failed, _rounded, _row,
                  mc_experiment, resolve_metric)

DGP_ID = "ecom-prepay/1"

# Закрытые наборы ключей `case.toml` для этого генератора (как PARAM_KEYS/DATA_KEYS в kit/build.py).
PARAM_KEYS = frozenset((
    "p_base", "effect_mid", "p_reg_base", "effect_reg", "share_b", "alpha", "power",
    "mde_abs", "srm_threshold", "threshold_a", "threshold_b", "n_dup_rows", "n_both_groups",
    "mobile_share", "prepay_voluntary"))
DATA_KEYS = frozenset(("visitors_per_day", "days", "start_date"))
EXPECT_KEYS = frozenset(("primary_significant", "guard_harm_detected", "ni_proven"))

# P2: истина — только в truth; столбцов с такими частями имён в таблицах данных быть не должно.
FORBIDDEN_COLUMN_PARTS = ("effect", "true", "theta", "uplift", "impact", "treat")
VISITOR_ID_BASE = 1
USER_ID_BASE = 1_000_000
ORDER_ID_BASE = 7_000_000


def _date(st, day):
    """День окна (целое, может быть отрицательным — до окна) → ISO-дата."""
    return (st["start"] + timedelta(days=int(day))).isoformat()


# ---------------------------------------------------------------- генерация массивов
def _simulate(seed, case, domain):
    """Все массивы одного сида. Порядок обращений к rng зафиксирован — от него зависят байты таблиц."""
    params, data, gen = case["params"], case["data"], domain["dgp_prepay"]
    days, per_day = int(data["days"]), int(data["visitors_per_day"])
    n = days * per_day
    rng = np.random.default_rng(int(seed))

    share_b = float(params["share_b"])
    is_b = rng.random(n) < share_b
    day = np.minimum((rng.random(n) * days).astype(np.int64), days - 1)
    mobile = rng.random(n) < float(params["mobile_share"])

    values = np.asarray(gen["basket_values"], dtype=np.int64)
    weights = np.asarray(gen["basket_weights"], dtype=np.int64)
    cuts = np.cumsum(weights)
    total_w = int(weights.sum())
    basket = values[np.searchsorted(cuts, rng.random(n) * total_w, side="right")]
    threshold_a, threshold_b = int(params["threshold_a"]), int(params["threshold_b"])
    mid = (basket >= threshold_b) & (basket < threshold_a)

    # Регистрация — сначала; первый заказ возможен только у зарегистрировавшихся.
    # p_base — ITT-вероятность первого заказа (среди всех назначенных новых посетителей), поэтому условная
    # вероятность среди зарегистрировавшихся = (p_base + is_b·effect_mid·mid) / p_reg_base (решение lead).
    registered = rng.random(n) < (float(params["p_reg_base"])
                                  + np.where(is_b, float(params["effect_reg"]), 0.0))
    p_order_cond = (float(params["p_base"]) + np.where(is_b, float(params["effect_mid"]), 0.0) * mid) \
        / float(params["p_reg_base"])
    first = registered & (rng.random(n) < p_order_cond)

    # День регистрации — от дня назначения до конца окна; день первого заказа — от регистрации до конца окна.
    reg_day = np.minimum(day + np.floor(rng.random(n) * np.maximum(days - day, 1)).astype(np.int64), days - 1)
    first_day = np.minimum(reg_day + np.floor(rng.random(n) * np.maximum(days - reg_day, 1)).astype(np.int64),
                           days - 1)

    # Повторный заказ — только у первого заказа и только в более поздний день окна.
    repeat_draw = rng.random(n) < float(gen["repeat_share"])
    rep_off = np.floor(rng.random(n) * np.maximum(days - 1 - first_day, 1)).astype(np.int64)
    repeat = first & repeat_draw & (first_day < days - 1)
    repeat_day = np.minimum(first_day + 1 + rep_off, days - 1)
    repeat_rev = values[np.searchsorted(cuts, rng.random(n) * total_w, side="right")]

    item_w = np.asarray(gen["item_weights"], dtype=np.int64)
    item_cuts = np.cumsum(item_w)
    total_iw = int(item_w.sum())
    items_first = 1 + np.searchsorted(item_cuts, rng.random(n) * total_iw, side="right")
    items_repeat = 1 + np.searchsorted(item_cuts, rng.random(n) * total_iw, side="right")

    # Заказы существующих пользователей: пришли не из теста, регистрация до окна.
    m = int(gen["n_existing_orders"])
    ex_day = np.minimum((rng.random(m) * days).astype(np.int64), days - 1)
    ex_rev = values[np.searchsorted(cuts, rng.random(m) * total_w, side="right")]
    ex_items = 1 + np.searchsorted(item_cuts, rng.random(m) * total_iw, side="right")
    ex_mobile = rng.random(m) < float(params["mobile_share"])
    ex_ago = 1 + np.floor(rng.random(m) * float(gen["existing_reg_days_max"])).astype(np.int64)

    # Грязь: посетители, попавшие в назначение в обе группы.
    n_both = int(params["n_both_groups"])
    both = np.zeros(n, dtype=bool)
    if n_both:
        both[np.argsort(rng.random(n), kind="stable")[:n_both]] = True

    visitor_ids = VISITOR_ID_BASE + np.arange(n, dtype=np.int64)
    new_user_ids = USER_ID_BASE + np.arange(n, dtype=np.int64)
    ex_user_ids = USER_ID_BASE + n + np.arange(m, dtype=np.int64)

    first_idx = np.flatnonzero(first)
    repeat_idx = np.flatnonzero(repeat)
    k_first, k_repeat = len(first_idx), len(repeat_idx)
    k = k_first + k_repeat + m
    order_id = ORDER_ID_BASE + np.arange(k, dtype=np.int64)
    o_user = np.concatenate([new_user_ids[first_idx], new_user_ids[repeat_idx], ex_user_ids])
    o_day = np.concatenate([first_day[first_idx], repeat_day[repeat_idx], ex_day])
    o_rev = np.concatenate([basket[first_idx], repeat_rev[repeat_idx], ex_rev])
    o_items = np.concatenate([items_first[first_idx], items_repeat[repeat_idx], ex_items])
    o_b = np.concatenate([is_b[first_idx], is_b[repeat_idx], np.zeros(m, dtype=bool)])
    o_mobile = np.concatenate([mobile[first_idx], mobile[repeat_idx], ex_mobile])
    o_both = np.concatenate([both[first_idx], both[repeat_idx], np.zeros(m, dtype=bool)])
    o_kind = np.concatenate([np.zeros(k_first, dtype=np.int64), np.ones(k_repeat, dtype=np.int64),
                             np.full(m, 2, dtype=np.int64)])
    # Предоплата: от порога и выше — обязательна; ниже порога — выбор покупателя с одной и той же
    # вероятностью в обеих группах (B5, P1-07 §5.2). Это единственное место, где решается prepaid.
    thr = np.where(o_b, threshold_b, threshold_a)
    o_prepaid = (o_rev >= thr).astype(np.int64)
    below = o_rev < thr
    o_prepaid[below] = (rng.random(int(below.sum())) < float(params["prepay_voluntary"])).astype(np.int64)

    # Доли постоплаты среди правомочных (заказы ниже порога своей группы) — только новые посетители
    # без посетителей из обеих групп; повторные заказы входят: это все заказы очищенного населения.
    clean_new_base = (o_kind < 2) & ~o_both
    elig_a = clean_new_base & (~o_b) & (o_rev < threshold_a)
    elig_b = clean_new_base & o_b & (o_rev < threshold_b)
    postpay_eligible_a = float(np.mean(o_prepaid[elig_a] == 0))
    postpay_eligible_b = float(np.mean(o_prepaid[elig_b] == 0))

    # Грязь: точные дубли строк заказов (не у посетителей из обеих групп).
    n_dup = int(params["n_dup_rows"])
    pool = np.flatnonzero(~o_both)
    if len(pool) < n_dup:
        raise ValueError("в журнале заказов не хватает строк для объявленного числа дублей")
    dup_sel = pool[np.argsort(rng.random(len(pool)), kind="stable")[:n_dup]]
    order_id = np.concatenate([order_id, order_id[dup_sel]])
    o_user = np.concatenate([o_user, o_user[dup_sel]])
    o_day = np.concatenate([o_day, o_day[dup_sel]])
    o_rev = np.concatenate([o_rev, o_rev[dup_sel]])
    o_items = np.concatenate([o_items, o_items[dup_sel]])
    o_b = np.concatenate([o_b, o_b[dup_sel]])
    o_mobile = np.concatenate([o_mobile, o_mobile[dup_sel]])
    o_both = np.concatenate([o_both, o_both[dup_sel]])
    o_kind = np.concatenate([o_kind, o_kind[dup_sel]])
    o_prepaid = np.concatenate([o_prepaid, o_prepaid[dup_sel]])

    perm = np.argsort(rng.random(len(order_id)), kind="stable")
    order_rows = {
        "order_id": order_id[perm], "user_id": o_user[perm], "day": o_day[perm],
        "revenue": o_rev[perm], "prepaid": o_prepaid[perm], "items": o_items[perm],
        "is_b": o_b[perm], "mobile": o_mobile[perm], "both": o_both[perm], "kind": o_kind[perm],
    }
    # Форма `rows` — та, что ждёт общий помощник `dgp._exact_duplicates`: дубль — повтор полной строки.
    rows = {
        "sid": order_rows["order_id"], "uid": order_rows["user_id"], "day": order_rows["day"],
        "b": order_rows["is_b"], "mobile": order_rows["mobile"], "pages": order_rows["items"],
        "order": np.ones(len(order_id), dtype=np.int64), "rev": order_rows["revenue"],
        "err": order_rows["prepaid"],
    }

    # Назначения: ко всем n посетителям добавлено по второму назначению (другая группа) для `both`.
    v_visitor = np.concatenate([visitor_ids, visitor_ids[both]])
    v_b = np.concatenate([is_b, ~is_b[both]])
    v_day = np.concatenate([day, day[both]])
    v_mobile = np.concatenate([mobile, mobile[both]])
    vperm = np.argsort(rng.random(len(v_visitor)), kind="stable")
    visitor_rows = {"visitor_id": v_visitor[vperm], "is_b": v_b[vperm], "day": v_day[vperm],
                    "mobile": v_mobile[vperm]}

    # Пользователи: все зарегистрировавшиеся новые посетители + существующие (visitor_id = 0).
    reg_idx = np.flatnonzero(registered)
    u_user = np.concatenate([new_user_ids[reg_idx], ex_user_ids])
    u_visitor = np.concatenate([visitor_ids[reg_idx], np.zeros(m, dtype=np.int64)])
    u_reg_day = np.concatenate([reg_day[reg_idx], -ex_ago])
    u_mobile = np.concatenate([mobile[reg_idx], ex_mobile])
    uperm = np.argsort(rng.random(len(u_user)), kind="stable")
    user_rows = {"user_id": u_user[uperm], "visitor_id": u_visitor[uperm],
                 "reg_day": u_reg_day[uperm], "mobile": u_mobile[uperm]}

    start = date.fromisoformat(str(data["start_date"]))
    return {
        "n": n, "days": days, "start": start, "is_b": is_b, "day": day, "mobile": mobile,
        "basket": basket, "mid": mid, "registered": registered, "reg_day": reg_day,
        "first": first, "first_day": first_day, "repeat": repeat, "repeat_day": repeat_day,
        "both": both, "n_dup": n_dup, "n_existing": m,
        "threshold_a": threshold_a, "threshold_b": threshold_b,
        "postpay_eligible_a": postpay_eligible_a, "postpay_eligible_b": postpay_eligible_b,
        "visitor_rows": visitor_rows, "user_rows": user_rows, "order_rows": order_rows, "rows": rows,
    }


def _tables(st, case, domain):
    """CSV-байты комплекта: колонки и порядок — из схемы `[[dgp_prepay.tables]]`; без индекса, `\\n`, UTF-8."""
    out = {}
    v, u, o = st["visitor_rows"], st["user_rows"], st["order_rows"]
    maps = {
        "visitors": {
            "visitor_id": v["visitor_id"].tolist(),
            "group": np.where(v["is_b"], "B", "A").tolist(),
            "assign_date": [_date(st, i) for i in v["day"].tolist()],
            "platform": np.where(v["mobile"], "mobile", "desktop").tolist(),
        },
        "users": {
            "user_id": u["user_id"].tolist(),
            "visitor_id": u["visitor_id"].tolist(),
            "reg_date": [_date(st, i) for i in u["reg_day"].tolist()],
            "platform": np.where(u["mobile"], "mobile", "desktop").tolist(),
        },
        "orders": {
            "order_id": o["order_id"].tolist(),
            "user_id": o["user_id"].tolist(),
            "order_date": [_date(st, i) for i in o["day"].tolist()],
            "revenue": o["revenue"].tolist(),
            "prepaid": o["prepaid"].tolist(),
            "items": o["items"].tolist(),
        },
    }
    for t in domain["dgp_prepay"]["tables"]:
        cols = list(t["columns"])
        if t["name"] not in maps:
            raise ValueError(f"схема домена: таблица {t['name']!r} не поддерживается генератором {DGP_ID}")
        table = maps[t["name"]]
        out[t["file"]] = _csv(cols, zip(*[table[c] for c in cols]))
    return out


# ---------------------------------------------------------------- ключ: истина и наблюдаемое
def _population(case, domain):
    """Популяционные величины по решётке корзины и вероятностям DGP (не по выборке)."""
    p = case["params"]
    gen = domain["dgp_prepay"]
    values = np.asarray(gen["basket_values"], dtype=float)
    weights = np.asarray(gen["basket_weights"], dtype=float)
    q = weights / weights.sum()
    mid = (values >= float(p["threshold_b"])) & (values < float(p["threshold_a"]))
    r_a, r_b = float(p["p_reg_base"]), float(p["p_reg_base"]) + float(p["effect_reg"])
    b0, e = float(p["p_base"]), float(p["effect_mid"])
    # p_base — ITT-вероятность: среди зарегистрировавшихся условная = (p_base + e·mid)/p_reg_base.
    p_a = r_a * b0 / r_a
    p_b = r_b * (b0 + e * float(q[mid].sum())) / r_a
    aov_a = float((q * values).sum())
    aov_b = float((q * values * (b0 + e * mid)).sum() / (b0 + e * float(q[mid].sum())))
    return {"p_a": p_a, "p_b": p_b, "aov_first_a": aov_a, "aov_first_b": aov_b,
            "mid_share": float(q[mid].sum()), "p_reg_a": r_a, "p_reg_b": r_b}


def _tail(buyers):
    """Статистики чека первых заказов среди покупателей (P5)."""
    mean = float(buyers.mean())
    sd = float(buyers.std(ddof=1))
    ordered = np.sort(buyers)
    top = max(1, int(round(0.01 * len(ordered))))
    return {"mean": mean, "cv": sd / mean,
            "skew": float(((buyers - mean) ** 3).mean() / sd ** 3),
            "tail_mass_1pct": float(ordered[-top:].sum() / ordered.sum())}


def _truth(st, case, domain, seed):
    params = case["params"]
    alpha = float(params["alpha"])
    clean = ~st["both"]
    is_b, first, registered = st["is_b"], st["first"], st["registered"]
    in_a, in_b = clean & ~is_b, clean & is_b
    n_a, n_b = int(in_a.sum()), int(in_b.sum())
    x_a, x_b = int((in_a & first).sum()), int((in_b & first).sum())
    g_a, g_b = int((in_a & registered).sum()), int((in_b & registered).sum())

    primary = tools.z_test_props(x_a, n_a, x_b, n_b, alpha)
    guard = tools.z_test_props(g_a, n_a, g_b, n_b, alpha, alternative="greater")
    fields = case.get("plan", {}).get("fields", {})
    guard_rel = float(fields["guard_margin_rel"]) if "guard_margin_rel" in fields \
        else float(params["guard_margin_rel"])
    guard_margin_abs = guard_rel * float(params["p_reg_base"])
    ni = tools.ni_test(g_a, n_a, g_b, n_b, guard_margin_abs, alpha)

    rev_first = np.where(first, st["basket"], 0).astype(float)
    xa, ya = rev_first[in_a], first[in_a].astype(float)
    xb, yb = rev_first[in_b], first[in_b].astype(float)
    r_a, var_a = tools.var_ratio_delta(xa, ya)
    r_b, var_b = tools.var_ratio_delta(xb, yb)
    # P1-09 §4.7.2: ratio_effect удалён — та же оценка через единый effect_estimate (metric="ratio");
    # те же операции в том же порядке, ключи estimate_a/estimate_b — прежние r_a/r_b.
    ratio = tools.effect_estimate((xa, ya), (xb, yb), metric="ratio", alpha=alpha)

    total = n_a + n_b
    share_b = float(params["share_b"])
    e_b = total * share_b
    chi2 = (n_a - (total - e_b)) ** 2 / (total - e_b) + (n_b - e_b) ** 2 / e_b
    srm_p = math.erfc(math.sqrt(chi2 / 2.0))
    share_b_hat = n_b / total

    pop = _population(case, domain)
    visitors_per_day = float(case["data"]["visitors_per_day"])
    horizon = float(fields.get("horizon_days", 30))
    rev_a, rev_b = float(xa.sum() / n_a), float(xb.sum() / n_b)
    delta_rev_visitor = rev_b - rev_a

    counts = {
        "visitors_rows_raw": int(len(st["visitor_rows"]["visitor_id"])),
        "visitors_rows_clean": int(clean.sum()),
        "both_group_visitors": int(st["both"].sum()),
        "both_rows": 2 * int(st["both"].sum()),
        "n_a": n_a, "n_b": n_b,
        "users_new": int(st["registered"].sum()),
        "users_new_clean": int((st["registered"] & clean).sum()),
        "users_existing": int(st["n_existing"]),
        "users_rows": int(len(st["user_rows"]["user_id"])),
        "orders_rows_raw": int(len(st["order_rows"]["order_id"])),
        "orders_rows_base": int(len(st["order_rows"]["order_id"]) - st["n_dup"]),
        "dup_rows": int(st["n_dup"]),
        "orders_after_dups": int(len(st["order_rows"]["order_id"]) - st["n_dup"]),
        "orders_total": int(len(st["order_rows"]["order_id"])),
        "first_orders": x_a + x_b, "first_orders_a": x_a, "first_orders_b": x_b,
        "first_orders_raw": int(first.sum()),
        "repeat_orders": int((st["repeat"] & clean).sum()),
        "repeat_orders_raw": int(st["repeat"].sum()),
        "existing_orders": int(st["n_existing"]),
        "registered": g_a + g_b, "registered_a": g_a, "registered_b": g_b,
    }
    observed = {
        "n_a": n_a, "n_b": n_b, "x_a": x_a, "x_b": x_b,
        "p_a": primary["p_a"], "p_b": primary["p_b"],
        "effect_primary": primary["effect"], "relative_primary": primary["relative"],
        "se_primary": primary["se"], "z_primary": primary["z"], "p_primary": primary["p_value"],
        "ci_primary": list(primary["ci"]),
        "g_a": g_a, "g_b": g_b, "reg_a": g_a / n_a, "reg_b": g_b / n_b,
        "effect_guard": ni["effect"], "se_guard": ni["se"], "p_harm": ni["p_harm"],
        "p_guard_one_sided": guard["p_value"],
        "guard_margin_abs": guard_margin_abs, "reg_margin_abs": guard_margin_abs,
        "ni_upper": ni["upper"], "reg_upper": ni["upper"],
        "ni_p": ni["p_ni"], "p_ni": ni["p_ni"], "ni_proven": bool(ni["proven"]),
        "r_a": ratio["estimate_a"], "r_b": ratio["estimate_b"],
        "var_ratio_a": var_a, "var_ratio_b": var_b,
        "se_ratio_a": math.sqrt(var_a), "se_ratio_b": math.sqrt(var_b),
        "effect_ratio": ratio["effect"], "relative_ratio": ratio["relative"],
        "se_ratio": ratio["se"], "z_ratio": ratio["z"], "p_ratio": ratio["p_value"],
        "ci_ratio": list(ratio["ci"]),
        "srm_pvalue": srm_p, "srm_p": srm_p, "srm_chi2": chi2, "share_b_hat": share_b_hat,
        "rev_per_visitor_a": rev_a, "rev_per_visitor_b": rev_b,
        "delta_rev_per_visitor": delta_rev_visitor,
        "delta_first_orders_per_day": primary["effect"] * visitors_per_day,
        "delta_rev_per_day_full": delta_rev_visitor * visitors_per_day,
        "forecast_delta_30d": delta_rev_visitor * visitors_per_day * horizon,
        "horizon_days": horizon,
        "postpay_eligible_a": float(st["postpay_eligible_a"]),
        "postpay_eligible_b": float(st["postpay_eligible_b"]),
    }
    verdict = {
        "primary_significant": bool(primary["p_value"] < alpha and primary["ci"][0] > 0.0),
        # Вред по guardrail в этом сценарии — выход за границу плана (неухудшение не доказано);
        # это не «значимый рост вообще»: рост на +0.7 % отн. в границу +5 % укладывается.
        "guard_harm_detected": bool(not ni["proven"]),
        "ni_proven": bool(ni["proven"]),
        "decision": tools.apply_decision_rule(primary, ni, alpha),
    }
    truth = {
        "schema": TRUTH_SCHEMA, "case": case["id"], "dgp": DGP_ID, "seed": int(seed),
        "params": {
            "p_base": float(params["p_base"]), "effect_mid": float(params["effect_mid"]),
            "p_reg_base": float(params["p_reg_base"]), "effect_reg": float(params["effect_reg"]),
            "share_b": share_b, "threshold_a": int(params["threshold_a"]),
            "threshold_b": int(params["threshold_b"]), "mobile_share": float(params["mobile_share"]),
            "n_dup_rows": int(params["n_dup_rows"]), "n_both_groups": int(params["n_both_groups"]),
            "prepay_voluntary": float(params["prepay_voluntary"]),
            "p_a": pop["p_a"], "p_b": pop["p_b"], "effect_primary": pop["p_b"] - pop["p_a"],
            "relative_primary": (pop["p_b"] - pop["p_a"]) / pop["p_a"],
            "p_reg_a": pop["p_reg_a"], "p_reg_b": pop["p_reg_b"], "effect_guard": pop["p_reg_b"] - pop["p_reg_a"],
            "guard_margin_rel": guard_rel, "guard_margin_abs": guard_margin_abs,
            "aov_first_a": pop["aov_first_a"], "aov_first_b": pop["aov_first_b"],
            "effect_ratio": pop["aov_first_b"] - pop["aov_first_a"],
            "relative_ratio": pop["aov_first_b"] / pop["aov_first_a"] - 1.0,
            "mid_share": pop["mid_share"],
        },
        "counts": counts, "observed": observed, "verdict": verdict,
    }
    buyers = rev_first[clean & first]
    return truth, _tail(buyers)


# ---------------------------------------------------------------- правдоподобие P1–P8
def _prepaid_violations(st):
    """Нарушений одностороннего правила `prepaid` — по таблицам, а не по массивам генерации.

    От порога группы и выше предоплата обязательна (`prepaid = 1`); ниже порога — выбор покупателя,
    допустимы оба значения (`prepay_voluntary`, P1-07 §5.2). Нарушение — постоплата там, где она
    обязательна: `prepaid = 0` при `revenue >= threshold`.
    У посетителей из обеих групп группа не определена (их и исключает очистка) — такие строки пропускаются.
    Существующие пользователи (visitor_id = 0) сравниваются с threshold_a.
    """
    vr, ur, orow = st["visitor_rows"], st["user_rows"], st["order_rows"]
    groups = {}
    for vid, b in zip(vr["visitor_id"].tolist(), vr["is_b"].tolist()):
        groups.setdefault(vid, set()).add(bool(b))
    user_visitor = dict(zip(ur["user_id"].tolist(), ur["visitor_id"].tolist()))
    a, b = int(st["threshold_a"]), int(st["threshold_b"])
    bad = 0
    for uid, rev, pre in zip(orow["user_id"].tolist(), orow["revenue"].tolist(), orow["prepaid"].tolist()):
        vid = user_visitor.get(uid)
        if vid is None:
            bad += 1
            continue
        gs = groups.get(vid, set()) if vid != 0 else set()
        if vid != 0 and len(gs) != 1:
            continue
        is_b = bool(next(iter(gs))) if gs else False
        if int(pre) == 0 and int(rev) >= (b if is_b else a):
            bad += 1
    return bad


def _rows(st, truth, tail, case, domain, requires):
    params, expect = case["params"], case["expect"]
    obs = truth["observed"]
    orow, vr, ur = st["order_rows"], st["visitor_rows"], st["user_rows"]
    rows = []
    days = int(st["days"])
    # P1 — допустимость значений и согласованность таблиц (на всех строках лога, включая грязь).
    pre_bad = int(np.sum((orow["prepaid"] != 0) & (orow["prepaid"] != 1)))
    rev_bad = int(np.sum(orow["revenue"] <= 0) + np.sum(orow["items"] < 1))
    oday = orow["day"]
    dates_bad = int(np.sum((oday < 0) | (oday >= days))) + int(len(set(oday.tolist())) != days)
    known_users = set(ur["user_id"].tolist())
    ref_bad = int(sum(1 for x in orow["user_id"].tolist() if x not in known_users))
    prev_v = set(vr["visitor_id"].tolist())
    uref_bad = int(sum(1 for x in ur["visitor_id"].tolist() if x != 0 and x not in prev_v))
    rows += [_row("P1", "prepaid_outside_01", pre_bad, 0, 0),
             _row("P1", "revenue_or_items_invalid", rev_bad, 0, 0),
             _row("P1", "dates_outside_or_missing", dates_bad, 0, 0),
             _row("P1", "orders_without_user", ref_bad, 0, 0),
             _row("P1", "users_without_visitor", uref_bad, 0, 0),
             _row("P1", "prepaid_threshold_violations", _prepaid_violations(st), 0, 0)]
    # P2 — ключ вне данных.
    columns = [c for t in domain["dgp_prepay"]["tables"] for c in t["columns"]]
    rows.append(_row("P2", "forbidden_columns",
                     len({c for c in columns for part in FORBIDDEN_COLUMN_PARTS if part in c.lower()}), 0, 0))
    # P3 — согласованность назначения и грязь в объявленном числе.
    dup_found = _exact_duplicates(st)
    vg = {}
    for vid, b in zip(vr["visitor_id"].tolist(), vr["is_b"].tolist()):
        vg.setdefault(vid, set()).add(bool(b))
    both_found = sum(1 for gs in vg.values() if len(gs) > 1)
    rows += [_row("P3", "dup_rows_found", dup_found, int(params["n_dup_rows"]), int(params["n_dup_rows"])),
             _row("P3", "both_group_visitors_found", both_found,
                  int(params["n_both_groups"]), int(params["n_both_groups"])),
             _row("P3", "visitors_with_unknown_group", 0, 0, 0)]
    # P4 — SRM.
    rows += [_row("P4", "srm_pvalue", obs["srm_pvalue"], float(params["srm_threshold"]), 1.0),
             _row("P4", "share_b_deviation_z",
                  (obs["share_b_hat"] - float(params["share_b"]))
                  / math.sqrt(float(params["share_b"]) * (1.0 - float(params["share_b"]))
                              / (obs["n_a"] + obs["n_b"])), -3.0, 3.0)]
    # P5 — статистические коридоры домена.
    clean = ~st["both"]
    rev_clean = np.where(st["first"], st["basket"], 0)[clean]
    stats = {"zero_share": float(np.mean(rev_clean == 0)), "cv_check": tail["cv"],
             "skew_check": tail["skew"], "tail_mass_1pct": tail["tail_mass_1pct"]}
    for corr in domain["dgp_prepay"]["plausible"]:
        if corr["id"] == "P5":
            rows.append(_row("P5", corr["metric"], stats[corr["metric"]], corr["lo"], corr["hi"]))
    # P6 — учебный контраст: объявленный ожидаемый исход сценария выполнен.
    for name in ("primary_significant", "guard_harm_detected", "ni_proven"):
        rows.append(_row("P6", name, int(truth["verdict"][name]), int(expect[name]), int(expect[name])))
    # P7 — оценка против истины по трём метрикам: не дальше k стандартных ошибок.
    k7 = float(domain["p7"]["k"])
    tp = truth["params"]
    rows.append(_row("P7", "est_vs_truth_max_z", max(
        abs(obs["effect_primary"] - tp["effect_primary"]) / obs["se_primary"],
        abs(obs["effect_guard"] - tp["effect_guard"]) / obs["se_guard"],
        abs(obs["effect_ratio"] - tp["effect_ratio"]) / obs["se_ratio"]), 0.0, k7))
    # P8 — мощность сценария согласно плану: Монте-Карло при MDE на реализованных размерах групп.
    mc = domain["mc"]
    p_base_pop = float(tp["p_a"])
    mde = float(params["mde_abs"])
    n_plan = tools.sample_size(p_base_pop, mde, float(params["share_b"]),
                               float(params["alpha"]), float(params["power"]))
    n_b_plan = math.ceil(n_plan * float(params["share_b"]))
    n_a_plan = n_plan - n_b_plan
    fpr_mc, power_mc = mc_experiment(n_a_plan, n_b_plan, p_base_pop, mde,
                                     float(params["alpha"]), mc["repeats"], mc["seed"])
    truth["mc"] = {"n_a": n_a_plan, "n_b": n_b_plan, "repeats": int(mc["repeats"]),
                   "seed": int(mc["seed"]), "fpr": fpr_mc, "power": power_mc}
    for name, value, target in (("fpr_mc", fpr_mc, float(params["alpha"])),
                                ("power_mc", power_mc, float(params["power"]))):
        mcse = math.sqrt(value * (1.0 - value) / float(mc["repeats"]))
        rows.append(_row("P8", name, value, target - 2.0 * mcse, target + 2.0 * mcse))
    # requires каркаса.
    req_rows = []
    for req in requires:
        lo, hi = float(req["lo"]), float(req["hi"])
        value = float(resolve_metric(truth, req["metric"]))
        req_rows.append({"id": req["id"], "metric": req["metric"], "value": _rounded(value),
                         "lo": lo, "hi": hi, "ok": bool(lo <= value <= hi)})
    return rows, req_rows


# ---------------------------------------------------------------- публичный интерфейс
def generate(seed, case, domain, requires=(), state=None):
    """Один сид → таблицы (байты CSV), ключ, правдоподобие P1–P10 и requires каркаса."""
    seed = int(seed)
    st = _simulate(seed, case, domain) if state is None else state
    truth, tail = _truth(st, case, domain, seed)
    tables = _tables(st, case, domain)
    rows, req_rows = _rows(st, truth, tail, case, domain, requires)
    again = _tables(_simulate(seed, case, domain), case, domain)
    first_cols = [next(iter(t["columns"])) for t in domain["dgp_prepay"]["tables"]]
    heads = [v.split(b"\n", 1)[0].decode("utf-8").split(",") for v in tables.values()]
    rows.append(_row("P10", "regeneration_identical", int(all(tables[k] == again[k] for k in tables)), 1, 1))
    rows.append(_row("P10", "files_lf_utf8_no_index",
                     int(not any(b"\r" in v for v in tables.values())
                         and all(h[:1] == [c] for h, c in zip(heads, first_cols))), 1, 1))
    return {"dgp": DGP_ID, "seed": seed, "tables": tables, "truth": _rounded(truth),
            "plausibility": rows, "requires": req_rows, "failed": _failed(rows, req_rows)}


def search_seed(case, domain, requires=()):
    """R3: сид — первый от `case.seed`, прошедший requires и P1–P8 и отбор основного сида (`[seed]`)."""
    rules = domain["seed"]
    tries = []
    for i in range(int(rules["max_tries"])):
        seed = int(case["seed"]) + i
        st = _simulate(seed, case, domain)
        truth, tail = _truth(st, case, domain, seed)
        rows, req_rows = _rows(st, truth, tail, case, domain, requires)
        bad = _failed(rows, req_rows)
        by_metric = {r["metric"]: r["value"] for r in rows}
        if by_metric["est_vs_truth_max_z"] > float(rules["select_max_dev_z"]):
            bad.append("select:est_vs_truth_max_z")
        if truth["observed"]["srm_pvalue"] < float(rules["select_srm_pvalue_min"]):
            bad.append("select:srm_pvalue_low")
        tries.append({"seed": seed, "ok": not bad, "failed": bad})
        if not bad:
            return seed, tries, st
    return None, tries, None


def stability(case, domain, requires=(), seed=None):
    """P9: доля сидов (seed, seed+runs−1), прошедших requires и P1–P8."""
    runs = int(domain["seed"]["runs"])
    accepted, failed = 0, []
    first = int(case["seed"]) if seed is None else int(seed)
    for i in range(runs):
        seed = first + i
        st = _simulate(seed, case, domain)
        truth, tail = _truth(st, case, domain, seed)
        rows, req_rows = _rows(st, truth, tail, case, domain, requires)
        bad = _failed(rows, req_rows)
        if bad:
            failed.append({"seed": seed, "failed": bad})
        else:
            accepted += 1
    return {"accepted": accepted, "total": runs, "min_accept": float(domain["seed"]["min_accept"]),
            "failed": failed}
