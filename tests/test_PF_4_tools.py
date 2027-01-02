"""PF-4-1: типизированный блок инструментов П4 в `kit/tools.py` (P4-01 §10.1, приложение А).

Блок PF-4-1 — в конце tools.py после PF-3-1: gst_boundaries, msprt_log_lambda, msprt_radius,
always_valid_p, apply_decision_rule_sequential; `from typing import Literal, Sequence` — в сегменте
gst_boundaries. Байты tools.py до маркера `# ---- PF-4-1` не изменились относительно main
(45f5c2da — коммит, от которого ответвлена ветка PF-4-1).
"""
import inspect
import math
import random
import re
import subprocess
import sys
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

from practice_kit import schema as S      # noqa: E402
from practice_kit import tools as T       # noqa: E402

KIT = ROOT / "practice-kit"
TOOLS = KIT / "kit" / "tools.py"
P4_NAMES = ("gst_boundaries", "msprt_log_lambda", "msprt_radius", "always_valid_p",
            "apply_decision_rule_sequential")
BASE_COMMIT = "45f5c2da"
ND = NormalDist()
Z975 = ND.inv_cdf(0.975)
MCSE = math.sqrt(0.05 * 0.95 / 20000)


def _block():
    src = TOOLS.read_text(encoding="utf-8")
    i = src.index("# ---- PF-4-1")
    j = src.find("\n# ---- ", i + 1)
    return src[i:j] if j != -1 else src[i:]


def test_pf41_block_has_five_defs():
    """(а) Блок PF-4-1 после PF-3-1, заканчивает файл: ровно пять def; gst_boundaries с Literal, Sequence."""
    src = TOOLS.read_text(encoding="utf-8")
    hdr = "# ---- PF-4-1: типизированные инструменты П4 (в преамбуле только у кейсов на скелете p4-sequential)."
    assert src.count(hdr) == 1
    i = src.index(hdr)
    assert i > src.index("# ---- PF-3-1")
    block = _block()
    assert 'def beta_mean' not in block and src.find(block) == i     # PF-5-1: блок П4 больше не конец файла
    names = re.findall(r"(?m)^def ([A-Za-z_]\w*)\(", block)
    assert names == list(P4_NAMES), names
    assert re.search(r"(?m)^class ", block) is None
    _, seg = S.tool_segments(src)
    assert seg["gst_boundaries"].startswith("from typing import Literal, Sequence\n")


def test_pf41_block_appended_only():
    """Неизменность: tools.py до маркера PF-4-1 = main@45f5c2da (плюс две пустые строки-разделителя)."""
    src = TOOLS.read_bytes()
    i = src.index(b"# ---- PF-4-1")
    before = src[:i]
    proc = subprocess.run(["git", "show", f"{BASE_COMMIT}:practice-kit/kit/tools.py"], cwd=str(ROOT),
                          capture_output=True)
    assert proc.returncode == 0, proc.stderr.decode("utf-8", "replace")
    assert before.rstrip(b"\n") == proc.stdout.rstrip(b"\n")
    assert before.endswith(b'else "hold"\n\n\n')


def test_pf41_annotations():
    """(б) Аннотации: -> list[float] (gst), -> float ×3, -> Literal["rollout", "hold"]."""
    src = inspect.getsource(T.gst_boundaries)
    assert "-> list[float]" in src.split("\n")[0] or "-> list[float]" in src
    for name in ("msprt_log_lambda", "msprt_radius", "always_valid_p"):
        assert "-> float" in inspect.getsource(getattr(T, name))
    assert '-> Literal["rollout", "hold"]' in inspect.getsource(T.apply_decision_rule_sequential)
    for name in P4_NAMES:
        assert ") -> " in inspect.getsource(getattr(T, name)), name


def test_pf41_tool_names():
    """(в) S.tool_names() кончается пятью именами; test_PF_00_kit.TOOL_NAMES равен и длина 19."""
    names = S.tool_names()
    k4 = names.index(P4_NAMES[0])         # PF-6-1: хвост tool_names сдвинут
    assert names[k4:k4 + 5] == P4_NAMES
    import test_PF_00_kit as K00
    assert K00.TOOL_NAMES == names
    assert len(K00.TOOL_NAMES) == 53      # PF-6-1: +13 имён П6


def test_gst_boundaries_anchors():
    """(г) Внешние якоря: OBF 5 равных взглядов — 4.383…; Pocock — 2.44, 2.43, 2.41, 2.40, 2.39."""
    t = [0.2, 0.4, 0.6, 0.8, 1.0]
    obf = T.gst_boundaries(t, 0.05, "obf")
    poc = T.gst_boundaries(t, 0.05, "pocock")
    # аналитически: OBF — z_{1−α/2}/√t_1; Pocock — из траты α·ln(1+(e−1)·t_1)
    assert obf[0] == pytest.approx(ND.inv_cdf(1 - 0.05 / 2) / math.sqrt(0.2), abs=0.02)
    poc0 = ND.inv_cdf(1 - 0.05 * math.log(1 + (math.e - 1) * 0.2) / 2)
    assert poc[0] == pytest.approx(poc0, abs=0.02)
    assert obf[0] == pytest.approx(4.383, abs=0.01)
    assert poc[0] == pytest.approx(2.438, abs=0.01)
    for got, want in zip(poc, [2.44, 2.43, 2.41, 2.40, 2.39]):
        assert got == pytest.approx(want, abs=0.01), (got, want)
    obf2 = T.gst_boundaries([0.5, 1.0], 0.05, "obf")
    assert obf2[0] == pytest.approx(2.797, abs=0.03) and obf2[1] == pytest.approx(1.977, abs=0.03)
    assert all(a > b for a, b in zip(obf, obf[1:])) and all(x > Z975 for x in obf)
    assert Z975 <= obf[-1] <= 2.2
    assert max(poc) - min(poc) < 0.06 and all(x > Z975 for x in poc)
    assert T.gst_boundaries([1.0], 0.05, "obf") == [pytest.approx(Z975)]
    assert T.gst_boundaries([1.0], 0.05, "pocock") == [pytest.approx(Z975)]


def test_gst_boundaries_errors():
    for bad in ([0.5, 0.5, 1.0], [0.6, 0.4, 1.0], [0.5, 0.8], [0.0, 1.0]):
        with pytest.raises(ValueError):
            T.gst_boundaries(bad, 0.05, "obf")
    for alpha in (0.0, 1.0, -0.1):
        with pytest.raises(ValueError):
            T.gst_boundaries([0.5, 1.0], alpha, "obf")
    with pytest.raises(ValueError):
        T.gst_boundaries([0.5, 1.0], 0.05, "nope")


def test_gst_boundaries_level_under_null():
    """(г) Уровень держится: 20000 броуновских путей, частота пересечения в α ± 3·MCSE."""
    rng = np.random.default_rng(0)
    for t in ([0.2, 0.4, 0.6, 0.8, 1.0], [k / 14 for k in range(7, 15)]):
        n = len(t)
        for spending in ("obf", "pocock"):
            b = np.array(T.gst_boundaries(t, 0.05, spending))
            inc = rng.normal(0.0, 1.0, (20000, n))
            dt = np.diff([0.0] + list(t))
            Z = np.cumsum(inc * np.sqrt(dt), axis=1) / np.sqrt(np.array(t))
            hit = float(np.any(np.abs(Z) >= b, axis=1).mean())
            assert abs(hit - 0.05) <= 3 * MCSE, (t[-1], spending, hit)


def test_msprt_log_lambda_formula():
    """(д) ln Λ = −½ ln(1+u) + Z²u/(2(1+u)), u = Vτ²: 200 наборов, 1e-12; при Z=0 < 0."""
    rng = random.Random(0)
    for _ in range(200):
        z = rng.uniform(-4.0, 4.0)
        v = rng.uniform(0.1, 100.0)
        tau = rng.uniform(0.01, 1.0)
        u = v * tau * tau
        want = -0.5 * math.log(1.0 + u) + z * z * u / (2.0 * (1.0 + u))
        assert math.isclose(T.msprt_log_lambda(z, v, tau), want, rel_tol=0.0, abs_tol=1e-12)
    assert T.msprt_log_lambda(0.0, 10.0, 0.5) < 0.0


def test_msprt_martingale_mean():
    """(д) Мартингальность: 20000 броуновских путей, 14 взглядов, mean(exp(lnΛ_t)) ∈ [0.9; 1.1]."""
    t = np.array([k / 14 for k in range(1, 15)])
    rng = np.random.default_rng(0)
    inc = rng.normal(0.0, 1.0, (20000, 14))
    dt = np.diff(np.concatenate(([0.0], t)))
    Z = np.cumsum(inc * np.sqrt(dt), axis=1) / np.sqrt(t)
    tau = 0.05
    u = t * tau * tau
    ll = -0.5 * np.log(1.0 + u) + Z * Z * u / (2.0 * (1.0 + u))
    means = np.exp(ll).mean(axis=0)
    assert ((means >= 0.9) & (means <= 1.1)).all(), means


def test_msprt_radius_is_boundary():
    """(д) msprt_radius: Λ(r·√V, V, τ) = 1/α с точностью 1e-9."""
    for v, tau, alpha in ((100.0, 0.05, 0.05), (25.0, 0.2, 0.01), (4.0, 0.5, 0.1)):
        r = T.msprt_radius(v, tau, alpha)
        ll = T.msprt_log_lambda(r * math.sqrt(v), v, tau)
        assert math.isclose(ll, math.log(1.0 / alpha), rel_tol=0.0, abs_tol=1e-9), (v, tau, alpha, ll)
    assert T.msprt_radius(100.0, 0.05, 0.05) > 0


def test_always_valid_p():
    """(д) always_valid_p: не возрастает, лежит в (0, 1], для lnΛ = ln(1/α) даёт α."""
    seq = [-0.5, 1.0, 2.0, 1.5, 3.0, 2.0]
    p = [T.always_valid_p(seq[: k + 1]) for k in range(len(seq))]
    assert all(p[i] >= p[i + 1] for i in range(len(p) - 1)), p
    assert all(0.0 < x <= 1.0 for x in p)
    assert T.always_valid_p([-1.0, -2.0]) == 1.0
    alpha = 0.05
    assert math.isclose(T.always_valid_p([math.log(1.0 / alpha)]), alpha, rel_tol=0.0, abs_tol=1e-15)
    assert math.isclose(T.always_valid_p([-0.1, math.log(1.0 / alpha), 0.0]), alpha, abs_tol=1e-15)


def test_apply_decision_rule_sequential_truth_table():
    """(е) Все четыре условия необходимы; каждое нарушение → hold; канон сида 7300 → rollout."""
    good = (True, True, {"proven": True}, False)
    assert T.apply_decision_rule_sequential(*good) == "rollout"
    assert T.apply_decision_rule_sequential(False, True, {"proven": True}, False) == "hold"
    assert T.apply_decision_rule_sequential(True, False, {"proven": True}, False) == "hold"
    assert T.apply_decision_rule_sequential(True, True, {"proven": False}, False) == "hold"
    assert T.apply_decision_rule_sequential(True, True, {"proven": True}, True) == "hold"
    # канон сида 7300: граница пересечена, эффект положителен, неухудшение доказано, вреда нет
    assert T.apply_decision_rule_sequential(True, True, {"proven": True}, False) == "rollout"
    assert T.apply_decision_rule_sequential(True, True, {"proven": True}, True) == "hold"
