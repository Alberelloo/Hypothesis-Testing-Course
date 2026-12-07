"""Стадия 3: compare — заявленное <-> пересчитанное <-> эталон варианта (спека AI-09, ADR 0033 D3.4).

Допуски — только из Tolerances (config.tolerances, PPA-09/PPA-10); числовых констант, кроме 0, 1, 2, здесь нет.
Эталон — оценка на выданных данных (key.reference), не параметр DGP; dgp_truth не читается.
Решения (decisions) не сверяются (DL-12).
"""
import math
import numbers

MISSING = "missing"
SHARE_UNIT = "доля"


def _fields(task):
    return task["fields"]


def _is_num(v):
    return isinstance(v, numbers.Real) and not isinstance(v, bool)


def _check_mc(name, f, ref, method):
    where = f"ключ: reference.{name}.{method}"
    mcse = ref.get("mcse")
    if not _is_num(mcse) or not math.isfinite(mcse) or not mcse > 0:
        return [f"{where}: у MC-поля нужен конечный mcse > 0"]
    r = ref["value"]
    if f["unit"] == SHARE_UNIT:
        if not (_is_num(r) and 0 < r < 1):
            return [f"{where}: эталон доли вне (0, 1)"]
        sd = math.sqrt(r * (1 - r) / f["mc"]["reps"])
        if not (1 / 2 <= mcse / sd <= 2):
            return [f"{where}: mcse не согласован с mc.reps (DL-13)"]
        return []
    if r != 0 and not mcse <= abs(r):
        return [f"{where}: mcse больше |эталона| — поле шум при mc.reps"]
    return []


def _finite(v):
    return _is_num(v) and math.isfinite(v)


def _nonfinite(key) -> list[str]:
    """Решение формана 4: все числа ключа, которые читает сравнение, конечны."""
    errors = []
    for name, methods in key.get("reference", {}).items():
        for method, ref in methods.items():
            for what in ("value", "mcse"):
                if what in ref and not _finite(ref[what]):
                    errors.append(f"ключ: reference.{name}.{method}.{what}: неконечное число")
    for i, e in enumerate(key.get("known_errors", [])):
        if not _finite(e["value"]):
            errors.append(f"ключ: known_errors[{i}].value: неконечное число")
    return errors


def check_key(task, key) -> list[str]:
    """Ошибки ключа (С11): пустой список — ключ пригоден для compare_fields."""
    errors = _nonfinite(key)
    if errors:
        return errors
    reference = key.get("reference", {})
    names = set()
    for f in _fields(task):
        name = f["name"]
        names.add(name)
        for method in f["allowed_methods"]:
            ref = reference.get(name, {}).get(method)
            if ref is None:
                errors.append(f"ключ: нет reference.{name}.{method}")
                continue
            if "mc" in f:
                errors.extend(_check_mc(name, f, ref, method))
            elif ref["value"] == 0:
                errors.append(f"ключ: reference.{name}.{method}: эталон 0 — относительный допуск не определён")
    for i, e in enumerate(key.get("known_errors", [])):
        if e["field"] not in names:
            errors.append(f"ключ: known_errors[{i}].field — не поле задачи")
    return errors


def _tolerance(f, method, refs, tol, r_s):
    if "mc" not in f:
        return {"kind": "rel", "value": tol.rel}
    if method in f["allowed_methods"]:
        mu = refs[method]["mcse"]
    else:
        mu = max(refs[m]["mcse"] for m in f["allowed_methods"])
    r_ref = f["mc"]["reps"]
    return {"kind": "mc", "value": tol.k * math.sqrt(mu ** 2 + mu ** 2 * r_ref / r_s)}


def _close(a, b, f, T, scale):
    """|a − b| ≤ допуск: rel — относительно scale, mc — абсолютный T."""
    if "mc" in f:
        return abs(a - b) <= T["value"]
    return abs(a - b) <= T["value"] * scale


def compare_fields(task, results, output, key, tol) -> list[dict]:
    out = []
    for f in _fields(task):
        name = f["name"]
        claimed = results["values"][name]
        c, m = claimed["value"], claimed["method"]
        refs = key["reference"][name]
        T = _tolerance(f, m, refs, tol, claimed.get("reps"))
        allowed = m in f["allowed_methods"]
        rec = output["values"].get(name)
        if rec is None:
            x = MISSING
            consistency = "fail"
            correctness = "not_checked"
        else:
            x = rec["value"]
            consistency = "ok" if _close(c, x, f, T, max(abs(c), abs(x))) else "fail"
            if "mc" in f and (rec.get("reps") != claimed.get("reps") or rec.get("seed") != claimed.get("seed")):
                consistency = "fail"
            if not allowed:
                correctness = "fail"
            else:
                r = refs[m]["value"]
                correctness = "ok" if _close(x, r, f, T, abs(r)) else "fail"
        misconception = None
        if correctness == "fail":
            for e in key.get("known_errors", []):
                if e["field"] == name and _close(x, e["value"], f, T, abs(e["value"])):
                    misconception = e["misconception_id"]
                    break
        entry = {"field": name, "method": m, "claimed": c, "recomputed": x, "consistency": consistency,
                 "correctness": correctness, "misconception_id": misconception}
        if allowed:
            entry["reference"] = refs[m]["value"]
            entry["tolerance"] = T
        out.append(entry)
    return out
