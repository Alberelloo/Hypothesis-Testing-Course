"""Ключ варианта П5 из движка (specs/AI-24.md, AI-24b; implementation.md §4.3; ADR 0033 D3.4).

`make_key(variant, variant_id, commit)` → dict, валидный по `ai-track/contracts/variant-key.schema.json`.
Эталоны (`reference`) — оценки **на данных варианта**, не параметры DGP: принятые варианты отобраны по C0–C5,
это условное распределение данных, и эталон обязан относиться к выданным таблицам.
"""
import math
import tomllib
from pathlib import Path

from engine import ENGINE_VERSION
from variants.common.mc import normal_approx_ok

TASK_ID = "p5-group-clusters"
CONTRACT_VERSION = 1
KEY_VERSION = 1
PACK_SCENARIO = "ecom/p5_clusters"
KNOWN_ERRORS_PATH = Path(__file__).with_name("known_errors.toml")

DGP_TRUTH_KEYS = ("icc", "sigma_e", "sigma_u", "theta", "tau", "theta_cluster_avg", "theta_unit_avg", "k",
                  "m_mean_realized", "cv_realized", "de_equal", "de_unequal", "icc_se", "icc_tol", "breakages")

# поле → метод (id) → поле истины варианта, где лежит значение эталона
REFERENCE_METHODS = {
    "icc_hat": ("anova", "icc_hat"),
    "naive_p": ("welch_orders", "naive_p"),
    "se_naive": ("welch_orders", "se_naive"),
    "cluster_p": ("cr1_t_kminus1", "cluster_p"),
    "se_cluster": ("cr1_t_kminus1", "se_cluster"),
    "agg_p": ("student_store_means", "agg_p"),
    "de_emp": ("cr1_over_welch_sq", "de_emp"),
}
PLACEBO_FIELDS = ("placebo_naive_rate", "placebo_cluster_rate", "placebo_agg_rate")
PLACEBO_METHOD = "permutation"


def generator_name():
    return f"engine:{PACK_SCENARIO}@{ENGINE_VERSION}"


def load_known_errors(path=KNOWN_ERRORS_PATH):
    """Секции `known_errors.toml`: {поле истины: {field, misconception_id, label}}."""
    with open(path, "rb") as f:
        return tomllib.load(f)


def _plain(value):
    """Скаляр истины → встроенный тип Python (bool/int/float/str); нечисловые float не допускаются."""
    if isinstance(value, bool) or isinstance(value, str):
        return value
    if isinstance(value, int):
        return int(value)
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(f"нечисловое значение в ключе: {value!r}")
    return value


def mc_violation(truth):
    """Первое поле `PLACEBO_FIELDS`, где нарушено `R·p ≥ 10`, `R(1−p) ≥ 10` при `R = placebo_reps`; иначе None.

    Поля П5 оцениваются грейдером с допуском `k·√2·MCSE` (PPA-10) — без нормального приближения вариант
    отбраковывается (specs/AI-24c.md, B).
    """
    reps = int(truth["placebo_reps"])
    for field in PLACEBO_FIELDS:
        if not normal_approx_ok(_plain(truth[field]), reps):
            return field
    return None


def make_key(variant, variant_id, commit) -> dict:
    """Ключ принятого варианта: генератор, истина DGP, эталоны на данных, известные ошибки, самопроверки.

    Если MC-доля не допускает нормального приближения (`mc_violation`) — `ValueError("mc_normal_approx: …")`.
    """
    if not variant.accepted:
        raise ValueError("ключ строится только для принятого варианта")
    t = variant.truth
    bad = mc_violation(t)
    if bad is not None:
        raise ValueError(f"mc_normal_approx: {bad} p={_plain(t[bad])!r} R={int(t['placebo_reps'])}")
    reference = {field: {method: {"value": _plain(t[src])}} for field, (method, src) in REFERENCE_METHODS.items()}
    reps = int(t["placebo_reps"])
    for field in PLACEBO_FIELDS:
        p_hat = _plain(t[field])
        reference[field] = {PLACEBO_METHOD: {"value": p_hat, "mcse": math.sqrt(p_hat * (1 - p_hat) / reps)}}
    known_errors = [
        {"field": spec["field"], "value": _plain(t[name]), "misconception_id": spec["misconception_id"],
         "label": spec["label"]}
        for name, spec in load_known_errors().items()
    ]
    return {
        "task_id": TASK_ID,
        "contract_version": CONTRACT_VERSION,
        "variant_id": variant_id,
        "key_version": KEY_VERSION,
        "generator": {"name": generator_name(), "commit": commit, "seed": int(variant.seed),
                      "params_sha256": variant.params_sha256},
        "dgp_truth": {k: _plain(t[k]) for k in DGP_TRUTH_KEYS},
        "reference": reference,
        "known_errors": known_errors,
        "self_checks": {**{c.name: bool(c.passed) for c in variant.checks}, "mc_normal_approx": True},
    }
