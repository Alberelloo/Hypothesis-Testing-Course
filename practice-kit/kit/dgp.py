"""Детерминированный генератор данных домена (ENV-34b; спека ENV-34 §B, ADR 0043 D2, D6).

Пайплайн «пользователи → сессии → заказы» с назначением групп A/B и грязью лога в объявленном числе.
Одни и те же входы (сид, параметры кейса, константы домена) дают те же байты таблиц на любой ОС (P10):
единственный источник случайности — `numpy.random.default_rng(seed)`; таблицы рисуются только
равномерными числами `Generator.random`, числа в CSV — целые, разделитель строк — `\\n`.

Ключ (истина и наблюдаемые числа) считается здесь же — теми же инструментами, что и эталон ноутбука, —
и едет в `truth.json` отдельно от таблиц (P2). Сети и внешних файлов нет; новых зависимостей нет (numpy).

Проверки правдоподобия — закрытый список P1–P10 спеки (ENV-146); каждая строка отчёта:
`{id, metric, value, lo, hi, ok}` — коридоры объявлены в `domain.toml` и `case.toml`, в коде их нет.
"""
import csv
import io
import math
from datetime import date, timedelta

import numpy as np

from . import tools

DGP_ID = "ecom-checkout/1"
TRUTH_SCHEMA = "practice-truth/1"
ROUND = 10                      # знаков в truth.json: проверке эталона хватает с запасом (допуск 1e-6)
USER_ID_BASE = 1_000_000
SESSION_ID_BASE = 5_000_000
ORDER_ID_BASE = 7_000_000
# P2: истина — только в truth; столбцов с такими частями имён в таблицах данных быть не должно.
FORBIDDEN_COLUMN_PARTS = ("effect", "true", "theta", "uplift", "impact", "treat")
TRUTH_SECTIONS = ("observed", "counts", "params")
PLAUSIBILITY_IDS = tuple(f"P{i}" for i in range(1, 11))


# ---------------------------------------------------------------- круглые скобки: helpers
def _r(x):
    return round(float(x), ROUND)


def _row(pid, metric, value, lo, hi):
    value = _r(value)
    return {"id": pid, "metric": metric, "value": value, "lo": float(lo), "hi": float(hi),
            "ok": bool(lo - 1e-12 <= value <= hi + 1e-12)}


def _rounded(obj):
    """JSON-видимое значение: float округлён до ROUND знаков, типы numpy — в python."""
    if isinstance(obj, bool) or isinstance(obj, np.bool_):
        return bool(obj)
    if isinstance(obj, (int, np.integer)):
        return int(obj)
    if isinstance(obj, (float, np.floating)):
        return _r(obj)
    if isinstance(obj, dict):
        return {k: _rounded(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_rounded(v) for v in obj]
    return obj


def resolve_metric(truth, metric):
    """Метрика `requires` каркаса → значение из ключа: observed → counts → params."""
    for section in TRUTH_SECTIONS:
        if metric in truth[section]:
            return truth[section][metric]
    raise KeyError(f"метрика requires {metric!r} нет в ключе (observed, counts, params)")


def _within(value, lo, hi):
    return bool(lo <= value <= hi)


# ---------------------------------------------------------------- генерация массивов
def _simulate(seed, case, domain):
    """Все массивы одного сида. Порядок обращений к rng зафиксирован — от него зависят байты таблиц."""
    params, data, gen = case["params"], case["data"], domain["dgp"]
    days, per_day = int(data["days"]), int(data["users_per_day"])
    n = days * per_day
    rng = np.random.default_rng(int(seed))

    share_b = float(params["share_b"])
    is_b = rng.random(n) < share_b
    day = np.minimum((rng.random(n) * days).astype(np.int64), days - 1)
    shares = [float(x) for x in gen["session_shares"]]
    u = rng.random(n)
    k = 1 + (u >= shares[0]).astype(np.int64) + (u >= shares[0] + shares[1]).astype(np.int64)
    mobile = rng.random(n) < float(params["mobile_share"])
    conv = rng.random(n) < (float(params["p_base"]) + np.where(is_b, float(params["effect_primary"]), 0.0))
    guard = rng.random(n) < (float(params["guard_base"]) + np.where(is_b, float(params["effect_guard"]), 0.0))
    order_at = np.floor(rng.random(n) * k).astype(np.int64)
    error_at = np.floor(rng.random(n) * k).astype(np.int64)
    weights = np.asarray(gen["order_weights"], dtype=np.int64)
    values = np.asarray(gen["order_values"], dtype=np.int64)
    value = values[np.searchsorted(np.cumsum(weights), rng.random(n) * int(weights.sum()), side="right")]
    item_w = np.asarray(gen["item_weights"], dtype=np.int64)
    items = np.searchsorted(np.cumsum(item_w), rng.random(n) * int(item_w.sum()), side="right") + 1
    pickup = rng.random(n) < float(gen["pickup_share"])
    uid = USER_ID_BASE + np.argsort(rng.random(n), kind="stable")

    total = int(k.sum())
    s_user = np.repeat(np.arange(n), k)
    starts = np.concatenate(([0], np.cumsum(k)[:-1]))
    s_idx = np.arange(total) - np.repeat(starts, k)
    pages = 1 + np.floor(rng.random(total) * int(gen["pages_max"])).astype(np.int64)

    # Грязь лога: пользователи в обеих группах и точные дубли строк (числа объявлены в кейсе).
    n_both, n_dup = int(params["n_both_groups"]), int(params["n_dup_rows"])
    both = np.zeros(n, dtype=bool)
    both[np.argsort(rng.random(n), kind="stable")[:n_both]] = True
    s_both = both[s_user]
    rank = np.argsort(rng.random(total), kind="stable")
    dup = rank[~s_both[rank]]
    if len(dup) < n_dup:
        raise ValueError("в логе не хватает строк для объявленного числа дублей")
    dup = dup[:n_dup]

    sid = SESSION_ID_BASE + np.arange(total)
    s_day = np.minimum(day[s_user] + s_idx, days - 1)
    s_order = conv[s_user] & (s_idx == order_at[s_user])
    s_rev = np.where(s_order, value[s_user], 0)
    s_err = guard[s_user] & (s_idx == error_at[s_user])
    oi = np.flatnonzero(s_order)

    take = np.concatenate([np.arange(total), np.flatnonzero(s_both), dup])
    flipped = np.concatenate([np.zeros(total, dtype=bool),
                              np.ones(int(s_both.sum()), dtype=bool), np.zeros(n_dup, dtype=bool)])
    rows = {
        "sid": sid[take], "uid": uid[s_user[take]], "day": s_day[take],
        "b": is_b[s_user[take]] ^ flipped, "mobile": mobile[s_user[take]],
        "pages": pages[take], "order": s_order[take], "rev": s_rev[take], "err": s_err[take],
    }
    perm = np.argsort(rng.random(len(take)), kind="stable")
    rows = {key: arr[perm] for key, arr in rows.items()}

    a_user = np.concatenate([np.arange(n), np.flatnonzero(both)])
    assign = {
        "uid": uid[a_user],
        "b": is_b[a_user] ^ np.concatenate([np.zeros(n, dtype=bool), np.ones(n_both, dtype=bool)]),
        "day": day[a_user], "mobile": mobile[a_user],
    }
    perm_a = np.argsort(rng.random(len(a_user)), kind="stable")
    assign = {key: arr[perm_a] for key, arr in assign.items()}

    start = date.fromisoformat(str(data["start_date"]))
    return {
        "n": n, "days": days, "k": k, "is_b": is_b, "day": day, "mobile": mobile, "conv": conv,
        "guard": guard, "value": value, "items": items, "pickup": pickup, "uid": uid, "both": both,
        "s_user": s_user, "s_idx": s_idx, "s_day": s_day, "s_order": s_order, "s_rev": s_rev,
        "s_err": s_err, "sid": sid, "oi": oi, "rows": rows, "assign": assign,
        "n_dup": n_dup, "dates": [(start + timedelta(days=i)).isoformat() for i in range(days)],
    }


def _tables(st, case, domain):
    """CSV-байты комплекта: колонки и порядок — из схемы домена; без индекса, `\\n`, UTF-8."""
    out = {}
    r, a = st["rows"], st["assign"]
    for t in domain["tables"]:
        cols = list(t["columns"])
        if t["name"] == "assignments":
            data = zip(a["uid"].tolist(), np.where(a["b"], "B", "A").tolist(),
                       [st["dates"][i] for i in a["day"].tolist()], np.where(a["mobile"], "mobile", "desktop").tolist())
        elif t["name"] == "sessions":
            data = zip(r["sid"].tolist(), r["uid"].tolist(), [st["dates"][i] for i in r["day"].tolist()],
                       np.where(r["b"], "B", "A").tolist(), np.where(r["mobile"], "mobile", "desktop").tolist(),
                       r["pages"].tolist(), r["order"].astype(np.int64).tolist(),
                       r["rev"].astype(np.int64).tolist(), r["err"].astype(np.int64).tolist())
        elif t["name"] == "orders":
            oi = st["oi"]
            data = zip((ORDER_ID_BASE + np.arange(len(oi))).tolist(), st["uid"][st["s_user"][oi]].tolist(),
                       st["sid"][oi].tolist(), [st["dates"][i] for i in st["s_day"][oi].tolist()],
                       np.where(st["is_b"][st["s_user"][oi]], "B", "A").tolist(), st["s_rev"][oi].tolist(),
                       st["items"][st["s_user"][oi]].tolist(),
                       np.where(st["pickup"][st["s_user"][oi]], "pickup", "delivery").tolist())
        else:
            raise ValueError(f"схема домена: таблица {t['name']!r} не поддерживается генератором {DGP_ID}")
        out[t["file"]] = _csv(cols, data)
    return out


def _csv(header, rows):
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8")


# ---------------------------------------------------------------- ключ: истина и наблюдаемое
def _truth(st, case, domain, seed):
    params, expect = case["params"], case["expect"]
    alpha = float(params["alpha"])
    clean = ~st["both"]
    is_b, conv, guard = st["is_b"], st["conv"], st["guard"]
    in_a, in_b = clean & ~is_b, clean & is_b
    n_a, n_b = int(in_a.sum()), int(in_b.sum())
    x_a, x_b = int((in_a & conv).sum()), int((in_b & conv).sum())
    g_a, g_b = int((in_a & guard).sum()), int((in_b & guard).sum())

    primary = tools.z_test_props(x_a, n_a, x_b, n_b, alpha)
    harm = tools.z_test_props(g_a, n_a, g_b, n_b, alpha, alternative="greater")
    ni = tools.ni_test(g_a, n_a, g_b, n_b, float(params["ni_margin"]), alpha)
    aov_a, aov_b = st["value"][in_a & conv].astype(float), st["value"][in_b & conv].astype(float)
    secondary = tools.z_test_means(aov_a.mean(), aov_a.var(ddof=1), len(aov_a),
                                   aov_b.mean(), aov_b.var(ddof=1), len(aov_b), alpha)

    total = n_a + n_b
    share_b = float(params["share_b"])
    e_b = total * share_b
    chi2 = (n_a - (total - e_b)) ** 2 / (total - e_b) + (n_b - e_b) ** 2 / e_b
    srm_p = math.erfc(math.sqrt(chi2 / 2.0))
    share_z = (n_b / total - share_b) / math.sqrt(share_b * (1.0 - share_b) / total)

    k_both = int(st["k"][st["both"]].sum())
    counts = {
        "rows_raw": int(len(st["rows"]["sid"])),
        "dup_rows": st["n_dup"],
        "rows_after_dups": int(len(st["rows"]["sid"])) - st["n_dup"],
        "users_excluded": int(st["both"].sum()),
        "both_rows": 2 * k_both,
        "rows_clean": int(st["k"][clean].sum()),
        "mismatch_rows": int(np.sum(st["is_b"][st["s_user"]][~st["both"][st["s_user"]]]
                                    != st["is_b"][st["s_user"]][~st["both"][st["s_user"]]])),
        "n_a": n_a, "n_b": n_b, "n_orders": int(len(st["oi"])),
    }
    observed = {
        "n_a": n_a, "n_b": n_b, "x_a": x_a, "x_b": x_b,
        "p_a": primary["p_a"], "p_b": primary["p_b"],
        "effect_primary": primary["effect"], "relative_primary": primary["relative"],
        "se_primary": primary["se"], "z_primary": primary["z"], "p_primary": primary["p_value"],
        "ci_primary": list(primary["ci"]),
        "g_a": g_a, "g_b": g_b, "guard_a": harm["p_a"], "guard_b": harm["p_b"],
        "effect_guard": harm["effect"], "se_guard": harm["se"], "p_guard_one_sided": harm["p_value"],
        "ni_upper": ni["upper"], "ni_p": ni["p_ni"], "ni_proven": ni["proven"],
        "aov_a": secondary["mean_a"], "aov_b": secondary["mean_b"],
        "effect_secondary": secondary["effect"], "relative_secondary": secondary["relative"],
        "se_secondary": secondary["se"], "ci_secondary": list(secondary["ci"]),
        "p_secondary": secondary["p_value"], "secondary_family_size": 1,
        "srm_pvalue": srm_p, "share_b_hat": n_b / total,
        "effect_primary_daily": primary["effect"] * float(case["data"]["users_per_day"]),
    }
    if case.get("seed_select"):
        # PF-6-2 (P6-01 §10.2): наблюдаемые метрики наивного теста по строкам журнала — только для кейсов с таблицей
        # `[[seed_select]]` (отбор основного сида по ним). Копия конверсии пользователя приписана каждой его сессии
        # очищенного журнала (пользователи в обеих группах исключены, дубли строк удалены; группа события = назначению).
        # truth.json кейсов без таблицы байт-в-байт прежний.
        sess_a, sess_b = int(st["k"][in_a].sum()), int(st["k"][in_b].sum())
        x_copy_a, x_copy_b = int(st["k"][in_a & conv].sum()), int(st["k"][in_b & conv].sum())
        naive = tools.z_test_props(x_copy_a, sess_a, x_copy_b, sess_b, alpha)
        observed.update({"n_sessions_a": sess_a, "n_sessions_b": sess_b, "x_copy_a": x_copy_a, "x_copy_b": x_copy_b,
                         "effect_naive_primary": naive["effect"], "p_naive_primary": naive["p_value"]})
    verdict = {
        "primary_significant": bool(primary["p_value"] < alpha and primary["ci"][0] > 0.0),
        "guard_harm_detected": bool(harm["p_value"] < alpha),
        "ni_proven": bool(ni["proven"]),
        "decision": tools.apply_decision_rule(primary, ni, alpha),
    }
    weights = np.asarray(domain["dgp"]["order_weights"], dtype=float)
    values = np.asarray(domain["dgp"]["order_values"], dtype=float)
    truth = {
        "schema": TRUTH_SCHEMA, "case": case["id"], "dgp": DGP_ID, "seed": int(seed),
        "params": {
            "p_base": float(params["p_base"]), "p_b": float(params["p_base"]) + float(params["effect_primary"]),
            "effect_primary": float(params["effect_primary"]),
            "guard_base": float(params["guard_base"]),
            "guard_b": float(params["guard_base"]) + float(params["effect_guard"]),
            "effect_guard": float(params["effect_guard"]), "share_b": share_b,
            "aov_mean": float((values * weights / weights.sum()).sum()), "effect_secondary": 0.0,
            "n_dup_rows": int(params["n_dup_rows"]), "n_both_groups": int(params["n_both_groups"]),
        },
        "counts": counts, "observed": observed, "verdict": verdict,
    }
    return truth, _tail(aov_a, aov_b)


def _tail(*groups):
    """Статистики чека среди покупателей (P5): доля нулей считается по пользователям отдельно."""
    buyers = np.concatenate(groups)
    mean = float(buyers.mean())
    sd = float(buyers.std(ddof=1))
    ordered = np.sort(buyers)
    top = max(1, int(round(0.01 * len(ordered))))
    return {"mean": mean, "cv": sd / mean, "skew": float(((buyers - mean) ** 3).mean() / sd ** 3),
            "tail_mass_1pct": float(ordered[-top:].sum() / ordered.sum())}


def plan_sizes(case):
    """Размеры плана: `sample_size` каркаса, делённый по сплиту плана → (всего, A, B)."""
    p = case["params"]
    n_plan = tools.sample_size(float(p["p_base"]), float(p["mde_abs"]), float(p["share_b"]),
                               float(p["alpha"]), float(p["power"]))
    n_b = math.ceil(n_plan * float(p["share_b"]))
    return n_plan, n_plan - n_b, n_b


def _pvalues(x_a, n_a, x_b, n_n):
    pooled = (x_a + x_b) / (n_a + n_n)
    se0 = np.sqrt(pooled * (1.0 - pooled) * (1.0 / n_a + 1.0 / n_n))
    z = (x_b / n_n - x_a / n_a) / se0
    return np.array([math.erfc(abs(v) / math.sqrt(2.0)) for v in z])


def mc_experiment(n_a, n_b, p_base, mde, alpha, repeats, seed):
    """Монте-Карло критерия на планах A/A (эффект 0) и A/B (эффект = MDE): `(fpr, power)`.

    Биномиальная схема, один поток rng: счётчики A общие для обоих планов. Эталон ноутбука (V1)
    повторяет те же три вызова в том же порядке — числа совпадают с P8 до последнего знака.
    """
    rng = np.random.default_rng(int(seed))
    x_a = rng.binomial(int(n_a), p_base, size=int(repeats))
    x_b0 = rng.binomial(int(n_b), p_base, size=int(repeats))
    x_b1 = rng.binomial(int(n_b), p_base + mde, size=int(repeats))
    return (float(np.mean(_pvalues(x_a, n_a, x_b0, n_b) < alpha)),
            float(np.mean(_pvalues(x_a, n_a, x_b1, n_n := n_b) < alpha)))


# ---------------------------------------------------------------- правдоподобие P1–P8
def _rows(st, truth, tail, case, domain, requires):
    params, expect = case["params"], case["expect"]
    obs, r = truth["observed"], st["rows"]
    rows = []
    # P1 — допустимость значений (на всех строках лога, включая грязь).
    flags_bad = int(np.sum((r["order"] != 0) & (r["order"] != 1)) + np.sum((r["err"] != 0) & (r["err"] != 1)))
    rev_bad = int(np.sum(r["rev"] < 0) + np.sum((r["rev"] == 0) != (r["order"] == 0)))
    orders_bad = abs(len(st["oi"]) - int(np.sum(st["s_order"]))) + int(
        int(st["s_rev"][st["oi"]].sum()) != int(st["value"][st["s_user"][st["oi"]]].sum()))
    dates_bad = int(len(set(r["day"].tolist())) != st["days"]) + int(np.sum((r["day"] < 0) | (r["day"] >= st["days"])))
    rows += [_row("P1", "flag_values_outside_01", flags_bad, 0, 0),
             _row("P1", "revenue_rule_violations", rev_bad, 0, 0),
             _row("P1", "orders_vs_sessions_mismatch", orders_bad, 0, 0),
             _row("P1", "dates_outside_or_missing", dates_bad, 0, 0)]
    # P2 — ключ вне данных.
    columns = [c for t in domain["tables"] for c in t["columns"]]
    rows.append(_row("P2", "forbidden_columns",
                     len({c for c in columns for part in FORBIDDEN_COLUMN_PARTS if part in c.lower()}), 0, 0))
    # P3 — согласованность назначения: грязь найдена в объявленном числе, чистые — ровно в одной группе.
    dup_found = _exact_duplicates(st)
    a_uid, a_cnt = np.unique(st["assign"]["uid"], return_counts=True)
    both_found = int(np.sum(a_cnt > 1))
    clean_uid = a_uid[a_cnt == 1]
    rows += [_row("P3", "dup_rows_found", dup_found, int(params["n_dup_rows"]), int(params["n_dup_rows"])),
             _row("P3", "both_group_users_found", both_found, int(params["n_both_groups"]), int(params["n_both_groups"])),
             _row("P3", "users_without_single_group", len(np.unique(st["uid"])) - len(clean_uid)
                  - int(params["n_both_groups"]), 0, 0)]
    # P4 — SRM и баланс долей групп.
    rows += [_row("P4", "srm_pvalue", obs["srm_pvalue"], float(params["srm_threshold"]), 1.0),
             _row("P4", "share_b_deviation_z", (obs["share_b_hat"] - float(params["share_b"]))
                  / math.sqrt(float(params["share_b"]) * (1.0 - float(params["share_b"])) / (obs["n_a"] + obs["n_b"])),
                  -3.0, 3.0)]
    # P5 — статистические коридора домена.
    rev_clean = np.where(st["conv"], st["value"], 0)[~st["both"]]
    stats = {"zero_share": float(np.mean(rev_clean == 0)), "cv_check": tail["cv"],
             "skew_check": tail["skew"], "tail_mass_1pct": tail["tail_mass_1pct"]}
    for corr in domain["plausible"]:
        if corr["id"] == "P5":
            rows.append(_row("P5", corr["metric"], stats[corr["metric"]], corr["lo"], corr["hi"]))
    # P6 — учебный контраст: объявленный ожидаемый исход сценария выполнен.
    for name in ("primary_significant", "guard_harm_detected", "ni_proven"):
        rows.append(_row("P6", name, int(truth["verdict"][name]), int(expect[name]), int(expect[name])))
    # P7 — оценка против истины: не дальше k стандартных ошибок.
    k7 = float(domain["p7"]["k"])
    rows.append(_row("P7", "est_vs_truth_max_z", max(
        abs(obs["effect_primary"] - truth["params"]["effect_primary"]) / obs["se_primary"],
        abs(obs["effect_guard"] - truth["params"]["effect_guard"]) / obs["se_guard"]), 0.0, k7))
    # P8 — мощность сценария согласно плану: Монте-Карло при MDE на реализованных размерах групп.
    mc = domain["mc"]
    _n_plan, n_a_plan, n_b_plan = plan_sizes(case)
    fpr_mc, power_mc = mc_experiment(n_a_plan, n_b_plan, float(params["p_base"]), float(params["mde_abs"]),
                                     float(params["alpha"]), mc["repeats"], mc["seed"])
    truth["mc"] = {"n_a": n_a_plan, "n_b": n_b_plan, "repeats": int(mc["repeats"]), "seed": int(mc["seed"]),
                   "fpr": fpr_mc, "power": power_mc}
    for name, value, target in (("fpr_mc", fpr_mc, float(params["alpha"])),
                                ("power_mc", power_mc, float(params["power"]))):
        mcse = math.sqrt(value * (1.0 - value) / float(mc["repeats"]))
        rows.append(_row("P8", name, value, target - 2.0 * mcse, target + 2.0 * mcse))
    # requires каркаса: каждая метрика — в своём коридоре.
    req_rows = []
    for req in requires:
        lo, hi = float(req["lo"]), float(req["hi"])
        value = float(resolve_metric(truth, req["metric"]))
        req_rows.append({"id": req["id"], "metric": req["metric"], "value": _r(value), "lo": lo, "hi": hi,
                         "ok": _within(value, lo, hi)})
    return rows, req_rows


def _exact_duplicates(st):
    """Число точных дублей строк лога: повторы полных строк среди строк с повторяющимся session_id."""
    r = st["rows"]
    sid, count = np.unique(r["sid"], return_counts=True)
    mask = np.isin(r["sid"], sid[count > 1])
    if not mask.any():
        return 0
    same = np.stack([r["sid"][mask], r["uid"][mask], r["day"][mask], r["b"][mask].astype(np.int64),
                     r["mobile"][mask].astype(np.int64), r["pages"][mask], r["order"][mask],
                     r["rev"][mask], r["err"][mask]], axis=1)
    return int(np.sum(np.unique(same, axis=0, return_counts=True)[1] - 1))


def _failed(rows, req_rows):
    return [f"{r['id']}:{r['metric']}" for r in rows if not r["ok"]] + \
           [f"requires:{r['id']}" for r in req_rows if not r["ok"]]


# ---------------------------------------------------------------- публичный интерфейс
def generate(seed, case, domain, requires=(), state=None):
    """Один сид → таблицы (байты CSV), ключ, правдоподобие P1–P10 и requires каркаса."""
    seed = int(seed)
    st = _simulate(seed, case, domain) if state is None else state
    truth, tail = _truth(st, case, domain, seed)
    tables = _tables(st, case, domain)
    rows, req_rows = _rows(st, truth, tail, case, domain, requires)
    again = _tables(_simulate(seed, case, domain), case, domain)
    first_cols = [next(iter(t["columns"])) for t in domain["tables"]]
    heads = [v.split(b"\n", 1)[0].decode("utf-8").split(",") for v in tables.values()]
    rows.append(_row("P10", "regeneration_identical", int(all(tables[k] == again[k] for k in tables)), 1, 1))
    rows.append(_row("P10", "files_lf_utf8_no_index",
                     int(not any(b"\r" in v for v in tables.values()) and all(h[:1] == [c] for h, c in zip(heads, first_cols))),
                     1, 1))
    return {"dgp": DGP_ID, "seed": seed, "tables": tables, "truth": _rounded(truth),
            "plausibility": rows, "requires": req_rows, "failed": _failed(rows, req_rows)}


def search_seed(case, domain, requires=()):
    """R3: сид — первый от `case.seed`, прошедший requires и P1–P8 и отбор основного сида (домен `[seed]`, кейс `[[seed_select]]`).

    Возвращает `(seed | None, tries, state)`; история попыток уходит в манифест сборки. Отбор основного
    сида строже устойчивости: учебные числа не должны выглядеть выбросом (оценка близко к истине, SRM не у границы).
    PF-6-2: строка `[[seed_select]]` `{id, metric, lo, hi}` кейса требует, чтобы наблюдаемая метрика `metric`
    (ключ `observed` истины: `p_naive_primary`, `effect_naive_primary`) основного сида лежала в `[lo, hi]`;
    невыполненная — `select:<id>` в `failed`. Только основного сида: в устойчивость (`stability`) не входит.
    """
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
        for sel in case.get("seed_select", []):
            value = truth["observed"].get(sel["metric"])
            if value is None or not _within(value, float(sel["lo"]), float(sel["hi"])):
                bad.append(f"select:{sel['id']}")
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
