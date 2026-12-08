"""Ключ варианта П4 (specs/AI-30.md; implementation.md §4.3; ADR 0033 D3.4).

`make_key(ns, variant_id, seed, commit)` → dict, валидный по `ai-track/contracts/variant-key.schema.json`.
`ns` — пространство имён после ячеек ноутбука П4 (`cells.toml`) на данных варианта плюс `ns["_gen"]` — модуль
генератора семинара (`runpy.run_path`). Эталоны — оценки **методами ноутбука на данных варианта**, не
`TRUE_PARAMS`; `dgp_truth` — только для отбора и разбора.

Поле границы GST в ключе отсутствует (решение формана 1 к спеке): граница — промежуточное значение ноутбука,
на ранних днях формульное, на поздних — Монте-Карло; проверяемый результат GST — день остановки.
"""
import hashlib
import math
import tomllib
from pathlib import Path

AI_TRACK = Path(__file__).resolve().parents[2]

from engine.io import canonical_json  # noqa: E402

TASK_ID = "p4-group-sequential"
CONTRACT_VERSION = 1
KEY_VERSION = 1
GENERATOR_NAME = "course:П4/generate_data@AI-29"
KNOWN_ERRORS_PATH = Path(__file__).with_name("known_errors.toml")
DAYS = ("d14", 14), ("d28", 28)          # фиксированные дни отчёта cell-086; третий — день остановки
NAIVE_CONF = 0.95                        # обычный односторонний ДИ в known_errors (спека: «95 %»)

# (поле, метод, единица, описание) — порядок полей задачи
_SERIES = (("conv", "msprt", "разность долей", "конверсии B − A и радиус доверительной последовательности mSPRT"),
           ("rev", "msprt", "₽ на пользователя", "выручки с порогом CAP B − A и радиус последовательности mSPRT"),
           ("cancel", "msprt_alpha10", "разность долей",
            "долей отмен B − A и радиус последовательности mSPRT при α = 10 %"))


def _day_suffixes():
    return ("stop",) + tuple(s for s, _ in DAYS)


def task_fields() -> list:
    """Поля задачи П4 (тестовый `task` фикстуры; условие кейса — AI-31) с `allowed_methods` по таблице спеки."""
    f = [{"name": "stop_day_gst", "kind": "number", "unit": "день", "allowed_methods": ["gst_obf_replay"],
          "description": "Первый день пересечения границы GST O'Brien–Fleming конверсией (прогон за 14 дней)"},
         {"name": "msprt_conv_first_day", "kind": "number", "unit": "день", "allowed_methods": ["msprt"],
          "description": "Первый день срабатывания mSPRT по конверсии за 28 дней (τ по плану)"}]
    for prefix, method, unit, what in _SERIES:
        for s in _day_suffixes():
            day = "день остановки GST" if s == "stop" else f"день {s[1:]}"
            f.append({"name": f"{prefix}_diff_{s}", "kind": "number", "unit": unit, "allowed_methods": [method],
                      "description": f"Оценка разности {what.split(' и ')[0]}, {day}"})
            f.append({"name": f"{prefix}_radius_{s}", "kind": "number", "unit": unit, "allowed_methods": [method],
                      "description": f"Радиус: {what}, {day}"})
    for s in ("stop", "d14"):
        day = "день остановки GST" if s == "stop" else "день 14"
        f.append({"name": f"cancel_p1_{s}", "kind": "number", "unit": "p-value", "allowed_methods": ["z_one_sided"],
                  "description": f"Односторонний p-value обычного z-теста роста отмен, {day} (разовый тест)"})
    f += [{"name": "harm_day", "kind": "number", "unit": "день", "allowed_methods": ["msprt_alpha10"],
           "description": "Первый день, когда последовательность отмен (α = 10 %) целиком выше нуля"},
          {"name": "ni_upper_min", "kind": "number", "unit": "разность долей", "allowed_methods": ["msprt_alpha10"],
           "description": "Минимум за 28 дней верхней границы последовательности отмен (α = 10 %)"},
          {"name": "ni_upper_min_day", "kind": "number", "unit": "день", "allowed_methods": ["msprt_alpha10"],
           "description": "День, на котором достигается минимум верхней границы последовательности отмен"}]
    for w in range(1, 5):
        f.append({"name": f"cohort_w{w}_effect", "kind": "number", "unit": "разность долей",
                  "allowed_methods": ["cohort_wald"], "description": f"Эффект на конверсию в когорте недели {w}"})
        f.append({"name": f"cohort_w{w}_se", "kind": "number", "unit": "разность долей",
                  "allowed_methods": ["cohort_wald"], "description": f"Стандартная ошибка эффекта когорты недели {w}"})
    return f


def load_known_errors(path=KNOWN_ERRORS_PATH):
    with open(path, "rb") as fh:
        return tomllib.load(fh)


def _plain(value):
    if value is None:
        raise ValueError("значение поля ключа не определено (None)")
    if isinstance(value, (bool, str)):
        return value
    if isinstance(value, int):
        return int(value)
    if hasattr(value, "item") and isinstance(value.item(), int) and not isinstance(value.item(), bool):
        return int(value.item())
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(f"нечисловое значение в ключе: {value!r}")
    return value


def params_sha256(params) -> str:
    return hashlib.sha256(canonical_json({k: _plain(v) for k, v in params.items()}).encode("utf-8")).hexdigest()


def stop_day(ns):
    """День остановки GST — `first_day(gst_conv)` ноутбука (None, если границу не пересекли)."""
    return ns["first_day"](ns["gst_conv"])


def one_sided_p(ns, result, day) -> float:
    """`norm.sf(diff/sqrt(V))` на день `day` — формула `one_sided_p` из cell-086 без округления до строки."""
    row = result.loc[day]
    return float(ns["norm"].sf(row["diff"] / math.sqrt(row["V"])))


def reference_values(ns) -> dict:
    """{поле: (метод, значение)} — эталоны на данных варианта; значение может быть None (поле не определено)."""
    stop = stop_day(ns)
    days = {"stop": stop, **dict(DAYS)}
    out = {"stop_day_gst": ("gst_obf_replay", stop),
           "msprt_conv_first_day": ("msprt", ns["first_day"](ns["msprt_full"]))}
    frames = {"conv": ns["msprt_full"], "rev": ns["full_rev"], "cancel": ns["full_cancel"]}
    for prefix, method, _, _ in _SERIES:
        res = frames[prefix]
        for s, d in days.items():
            ok = d is not None and d in res.index
            out[f"{prefix}_diff_{s}"] = (method, float(res.loc[d, "diff"]) if ok else None)
            out[f"{prefix}_radius_{s}"] = (method, float(res.loc[d, "radius"]) if ok else None)
    for s in ("stop", "d14"):
        d = days[s]
        out[f"cancel_p1_{s}"] = ("z_one_sided", one_sided_p(ns, ns["full_cancel"], d) if d is not None else None)
    upper = ns["upper_cancel"]
    out["harm_day"] = ("msprt_alpha10", ns["harm_day"])
    out["ni_upper_min"] = ("msprt_alpha10", float(upper.min()))
    out["ni_upper_min_day"] = ("msprt_alpha10", int(upper.idxmin()))
    weekly = ns["weekly"]
    for w in range(1, 5):
        out[f"cohort_w{w}_effect"] = ("cohort_wald", float(weekly.loc[w, "effect"]))
        out[f"cohort_w{w}_se"] = ("cohort_wald", float(weekly.loc[w, "se"]))
    return out


def naive_ni_upper(ns) -> float:
    """Верхняя граница обычного одностороннего 95 % ДИ роста отмен на день остановки (наивный NI)."""
    row = ns["full_cancel"].loc[stop_day(ns)]
    return float(row["diff"] + ns["norm"].ppf(NAIVE_CONF) * math.sqrt(row["V"]))


KNOWN_ERROR_VALUES = {"naive_ni_upper": naive_ni_upper}

SELF_CHECKS = ("C0", "C1", "C2", "C3", "M1", "M2", "M3", "M4", "M5", "M6", "M7")


def make_key(ns, variant_id, seed, commit) -> dict:
    """Ключ варианта: генератор, истина DGP, эталоны на данных, известные ошибки, самопроверки (все true)."""
    gen = ns["_gen"]
    reference = {field: {method: {"value": _plain(value)}} for field, (method, value) in reference_values(ns).items()}
    known_errors = [{"field": spec["field"], "value": _plain(KNOWN_ERROR_VALUES[name](ns)),
                     "misconception_id": spec["misconception_id"], "label": spec["label"]}
                    for name, spec in load_known_errors().items()]
    return {
        "task_id": TASK_ID,
        "contract_version": CONTRACT_VERSION,
        "variant_id": variant_id,
        "key_version": KEY_VERSION,
        "generator": {"name": GENERATOR_NAME, "commit": commit, "seed": int(seed),
                      "params_sha256": params_sha256(gen["TRUE_PARAMS"])},
        "dgp_truth": {k: _plain(v) for k, v in gen["scenario_truth"]().items()},
        "reference": reference,
        "known_errors": known_errors,
        "self_checks": {c: True for c in SELF_CHECKS},
    }


REQUIRED_CHECKS = ("Проверить SRM за 14 плановых дней", "Разности считать как B − A",
                   "Выручку капировать порогом CAP плана до анализа")


def fixture_task(variant_id, data) -> dict:
    """Тестовый `task` фикстуры (условие кейса — AI-31): все поля `reference`, `data` — манифест варианта."""
    return {"task_id": TASK_ID, "contract_version": CONTRACT_VERSION, "variant_id": variant_id, "data": data,
            "entrypoint": {"module": "src/solution.py", "function": "run", "args": ["data_dir"]},
            "results_schema": {"id": "results", "version": 1}, "fields": task_fields(),
            "required_checks": list(REQUIRED_CHECKS)}
