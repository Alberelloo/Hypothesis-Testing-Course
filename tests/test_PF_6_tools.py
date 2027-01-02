"""PF-6-1 (v1.2): блок инструментов П6 в kit/tools.py: format_number_p6, publish_p6 + 11 инструментов."""
import inspect
import math
import random
import re
import sys
from pathlib import Path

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
P6_NAMES = ("format_number_p6", "publish_p6", "cluster_summary", "icc_anova", "design_effect",
            "_ib_cf", "_ib_ix", "t_sf", "t_quantile", "cr1_diff", "mde_at_counts", "perm_pvalue",
            "perm_ci_inversion")


def _block():
    src = TOOLS.read_text(encoding="utf-8")
    i = src.index("# ---- PF-6-1")
    j = src.find("\n# ---- ", i + 1)
    return src[i:j] if j != -1 else src[i:]


def test_pf61_block_has_13_defs():
    src = TOOLS.read_text(encoding="utf-8")
    hdr = "# ---- PF-6-1: типизированные инструменты П6 (в преамбуле только у кейсов на скелете p6-cluster)."
    assert src.count(hdr) == 1
    i = src.index(hdr)
    assert i > src.index("# ---- PF-5-1")
    block = _block()
    assert src.endswith(block)
    assert re.findall(r"(?m)^def ([A-Za-z_]\w*)\(", block) == list(P6_NAMES)
    _, seg = S.tool_segments(src)
    assert seg["format_number_p6"].startswith("from typing import Sequence\nimport math as _math\n")


def test_pf61_annotations():
    for name in P6_NAMES:
        s = inspect.signature(getattr(T, name))
        assert s.return_annotation is not inspect.Signature.empty, name
        for p in s.parameters.values():
            assert p.annotation is not inspect.Signature.empty, (name, p.name)
    fp = inspect.signature(T.format_number_p6)
    assert list(fp.parameters) == ["value", "fmt"]
    pp = inspect.signature(T.publish_p6)
    assert list(pp.parameters) == ["key", "value", "fmt", "kind"]
    assert pp.parameters["fmt"].default == "f4" and pp.parameters["kind"].default == "output"
    assert inspect.signature(T.design_effect).parameters["cv"].default == 0.0
    assert inspect.signature(T.cr1_diff).parameters["alpha"].default == 0.05
    assert inspect.signature(T.perm_ci_inversion).parameters["tol"].default == 1e-09
    assert inspect.signature(T.perm_ci_inversion).parameters["max_expand"].default == 200


def test_pf61_tool_names():
    names = S.tool_names()
    assert names[-13:] == P6_NAMES
    import test_PF_00_kit as K00
    assert K00.TOOL_NAMES == names
    assert len(K00.TOOL_NAMES) == 53


def test_pf61_local_formatter():
    fn = T.format_number_p6
    assert fn(-1e-5, "pp2") == "0.00 п.п."
    assert fn(-0.004, "f2") == "0.00"
    assert fn((-1e-5, 0.5), "ci:pp2") == "[0.00; 50.00] п.п."
    assert fn((-0.004, 1), "ci:f2") == "[0.00; 1.00]"
    assert fn(-0.006, "f2") == "-0.01"
    assert fn(-0.00004, "pct2") == "0.00 %"
    assert fn((-0.15, 1.19), "ci:pp2") == "[-15.00; 119.00] п.п."
    assert fn(-1e-7, "p3") == "-1e-07"
    assert fn(0.04006, "p3") == "0.0401"
    # без минус-нуля совпадает с общим format_number; общий format_number не менялся
    for v, f in ((0.25, "f2"), (0.1, "pp1"), (1.5, "pct1"), ((0.01, 0.02), "ci:f2"), (1234.5, "f1")):
        assert fn(v, f) == T.format_number(v, f)
    assert T.format_number(-1e-5, "pp2") == "-0.00 п.п."


def test_publish_p6_uses_local_formatter(monkeypatch):
    registry = {}
    calls = []
    def fake_publish(key, value, fmt, kind):
        calls.append((key, value, fmt, kind))
        registry[key] = {"key": key, "value": value, "fmt": fmt, "kind": kind, "text": "old"}
    monkeypatch.setattr(T, "publish", fake_publish, raising=False)
    monkeypatch.setattr(T, "REGISTRY", registry, raising=False)
    out = T.publish_p6("зазор", (-1.8e-5, 0.0142), "ci:pp2")
    assert out == (-1.8e-5, 0.0142)
    assert registry["зазор"]["text"] == "[0.00; 1.42] п.п."
    assert calls == [("зазор", (-1.8e-5, 0.0142), "ci:pp2", "output")]


def test_cluster_summary():
    s = T.cluster_summary([2, 2, 4])
    assert s["n_clusters"] == 3 and s["m_bar"] == pytest.approx(8 / 3)
    assert s["min"] == 2 and s["max"] == 4
    arr = [2.0, 2.0, 4.0]
    m = sum(arr) / 3
    sd = math.sqrt(sum((x - m) ** 2 for x in arr) / 3)
    assert s["cv"] == pytest.approx(sd / m, abs=1e-12)
    with pytest.raises(ValueError):
        T.cluster_summary([])


def test_icc_anova():
    assert T.icc_anova([1, 1, 1, 1], [1, 1, 2, 2]) == pytest.approx(1.0)
    vals = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0]
    ids = [1, 1, 2, 2, 3, 3, 4, 4]
    a = T.icc_anova(vals, ids)
    assert -1 / (len(vals) / len(set(ids)) - 1) < a < 1
    perm = [8.0, 7.0, 6.0, 5.0, 4.0, 3.0, 2.0, 1.0]
    assert T.icc_anova(vals, ids) == pytest.approx(T.icc_anova(perm, ids), abs=1e-12)


def test_design_effect():
    assert T.design_effect(0.0, 5.0) == 1.0
    for rho in (0.05, 0.2, 0.5):
        assert T.design_effect(rho, 10.0, 0.0) == pytest.approx(1 + 9 * rho)
        assert T.design_effect(rho, 10.0, 0.5) >= T.design_effect(rho, 10.0, 0.0)
    with pytest.raises(ValueError):
        T.design_effect(0.1, 0.5)


def test_t_distribution():
    assert T.t_sf(0.0, 10.0) == 0.5
    assert T.t_quantile(0.975, 30) == pytest.approx(2.042, abs=1e-3)
    for t, df in ((1.5, 10.0), (2.0, 30.0), (0.5, 5.0)):
        assert T.t_quantile(1 - T.t_sf(t, df), df) == pytest.approx(t, abs=1e-9)
    assert T.t_quantile(0.975, 1e9) == pytest.approx(1.959964, abs=1e-6)


def test_cr1_diff():
    rng = random.Random(1)
    ys, cs, bs = [], [], []
    for g, p in ((0, 0.1), (1, 0.12)):
        for _ in range(1000):
            ys.append(float(sum(1 for _ in range(2) if rng.random() < p)))
            cs.append(2.0)
            bs.append(bool(g))
    r = T.cr1_diff(ys, cs, bs)
    assert set(r) == {"effect", "se", "df", "t", "p_value", "ci", "p_a", "p_b", "n_obs", "n_clusters"}
    assert r["df"] == r["n_clusters"] - 1 == 1999
    assert r["n_obs"] == 4000
    assert r["effect"] == pytest.approx(r["p_b"] - r["p_a"], abs=1e-12)
    tc = T.t_quantile(1 - 0.05 / 2, float(r["df"]))
    assert r["ci"] == pytest.approx((r["effect"] - tc * r["se"], r["effect"] + tc * r["se"]), abs=1e-12)
    assert r["t"] == pytest.approx(r["effect"] / r["se"], abs=1e-12)
    assert r["p_value"] == pytest.approx(2 * T.t_sf(abs(r["t"]), r["df"]), abs=1e-12)
    n_a = n_b = 2000
    z = T.z_test_props(int(round(r["p_a"] * n_a)), n_a, int(round(r["p_b"] * n_b)), n_b)
    assert abs(r["se"] - z["se"]) / z["se"] < 0.05
    # копии (ICC=1): se ≥ наивной
    rng2 = random.Random(2)
    yc, bc = [], []
    for g, p in ((0, 0.1), (1, 0.12)):
        for _ in range(500):
            yc.append(2.0 if rng2.random() < p else 0.0)
            bc.append(bool(g))
    rc = T.cr1_diff(yc, [2.0] * 1000, bc)
    zn = T.z_test_props(int(sum(yc[:500]) / 2), 1000, int(sum(yc[500:]) / 2), 1000)
    assert rc["se"] >= zn["se"] * 0.999
    with pytest.raises(ValueError):
        T.cr1_diff([1.0, 0.0], [1.0, 1.0], [True, False])
    with pytest.raises(ValueError):
        T.cr1_diff([1.0, 0.0, 0.5], [1.0, 1.0], [True, False])


def test_mde_at_counts():
    assert T.mde_at_counts(100, 100, 0.5) > T.mde_at_counts(1000, 1000, 0.5)
    n_a = n_b = 500
    mde = T.mde_at_counts(n_a, n_b, 0.5)
    n = T.sample_size(0.5, mde, n_b / (n_a + n_b))
    assert n_a + n_b - 2 < n <= n_a + n_b


def test_perm_pvalue():
    assert T.perm_pvalue(1.0, [1.0, -1.0, 0.0]) == {"p_value": 0.75, "n_extreme": 2, "repeats": 3, "p_min": 0.25}
    with pytest.raises(ValueError):
        T.perm_pvalue(1.0, [])


def test_perm_ci_inversion():
    lo, hi = T.perm_ci_inversion(0.0, [1.0] * 100, [1.0] * 100)
    assert lo == -math.inf
    assert hi == pytest.approx(0.5, abs=1e-9)
    lo2, hi2 = T.perm_ci_inversion(0.3, [1.0] * 50, [1.0] * 50)
    assert lo2 <= 0.3 <= hi2
    with pytest.raises(ValueError):
        T.perm_ci_inversion(0.0, [], [])
    with pytest.raises(ValueError):
        T.perm_ci_inversion(0.0, [1.0], [1.0, 2.0])
    with pytest.raises(ValueError):
        T.perm_ci_inversion(0.0, [1.0] * 10, [1.0] * 10, alpha=0.0)
