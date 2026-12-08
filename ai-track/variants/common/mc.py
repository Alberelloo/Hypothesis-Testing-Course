"""Применимость нормального приближения к MC-долям в ключах вариантов (specs/AI-24c.md, B).

Допуск грейдера для MC-полей — `k·√2·MCSE` с `MCSE = √(p(1−p)/R)` (PPA-10). Это опирается на нормальное
приближение биномиальной доли; эвристика применимости — `R·p ≥ 10` и `R(1−p) ≥ 10` (то же правило, что
`perm_normal_approx` AI-06). Это не теорема: при нарушении MCSE плохо описывает разброс доли, и частота ложных
`fail` отличается от `2(1−Φ(k))`. Порог — правило учебника, а не калибруемое пилотом число (не PPA).
"""

MC_NORMAL_MIN = 10  # правило Rp ≥ 10, R(1−p) ≥ 10 (AI-06 perm_normal_approx); не PPA: не калибруется пилотом


def normal_approx_ok(p: float, reps: int) -> bool:
    """`reps·p ≥ MC_NORMAL_MIN` и `reps·(1−p) ≥ MC_NORMAL_MIN` для доли `p` по `reps` прогонам."""
    p, reps = float(p), int(reps)
    return reps * p >= MC_NORMAL_MIN and reps * (1 - p) >= MC_NORMAL_MIN
