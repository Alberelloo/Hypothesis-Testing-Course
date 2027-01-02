"""PF-5-1: типизированный блок инструментов П5 в `kit/tools.py` (P5-01 §10.1, приложение А).

Блок PF-5-1 — в конце tools.py после PF-4-1: 21 функция бета-расчётов, квадратур и Монте-Карло;
`import random` — внутри сегмента mc_samples. Байты tools.py до маркера PF-5-1 не изменились
относительно main (f600b529 — коммит, от которого ответвлена ветка PF-5-1).
"""
import inspect
import math
import random
import re
import subprocess
import sys
from pathlib import Path
from statistics import NormalDist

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
BASE_COMMIT = "f600b529"

P5_NAMES = ("beta_mean", "beta_sd", "beta_log_pdf", "beta_pdf", "_beta_cf", "beta_ix", "beta_cdf",
            "beta_sf", "beta_quantile", "beta_interval", "p_gt_sum", "expected_loss_sum", "simpson",
            "posterior_grid", "p_gt_quad", "expected_loss_quad", "mc_samples", "mcse_proportion",
            "mcse_mean", "loss_below_threshold", "decide_by_plan")


def _block():
    src = TOOLS.read_text(encoding="utf-8")
    i = src.index("# ---- PF-5-1")
    j = src.find("\n# ---- ", i + 1)
    return src[i:j] if j != -1 else src[i:]


def test_pf51_block_has_21_defs():
    """(а) Блок PF-5-1 после PF-4-1, заканчивает файл: ровно 21 def в порядке §10.1."""
    src = TOOLS.read_text(encoding="utf-8")
    hdr = "# ---- PF-5-1: типизированные инструменты П5 (в преамбуле только у кейсов на скелете p5-bayes)."
    assert src.count(hdr) == 1
    i = src.index(hdr)
    assert i > src.index("# ---- PF-4-1")
    block = _block()
    assert src[i + len(block):].startswith("\n# ---- PF-6-1")   # PF-6-1: блок П5 теперь перед П6
    names = re.findall(r"(?m)^def ([A-Za-z_]\w*)\(", block)
    assert names == list(P5_NAMES), names
    assert re.search(r"(?m)^class ", block) is None
    _, seg = S.tool_segments(src)
    assert seg["mc_samples"].startswith("import random\n")


def test_pf51_block_appended_only():
    """Неизменность: tools.py до маркера PF-5-1 = main@f600b529 (+ две пустые строки-разделителя)."""
    src = TOOLS.read_bytes()
    i = src.index(b"# ---- PF-5-1")
    before = src[:i]
    proc = subprocess.run(["git", "show", f"{BASE_COMMIT}:practice-kit/kit/tools.py"], cwd=str(ROOT),
                          capture_output=True)
    assert proc.returncode == 0, proc.stderr.decode("utf-8", "replace")
    assert before.rstrip(b"\n") == proc.stdout.rstrip(b"\n")
    assert before.endswith(b'else "hold"\n\n\n')


def _sig(name):
    return inspect.signature(getattr(T, name))


def test_pf51_signatures():
    """(б) Сигнатуры и аннотации через inspect.signature."""
    s = _sig("beta_mean")
    assert list(s.parameters) == ["a", "b"]
    assert all(p.annotation is float for p in s.parameters.values()) and s.return_annotation is float
    assert str(_sig("beta_sd")) == str(s)
    for n in ("beta_log_pdf", "beta_pdf"):
        assert list(_sig(n).parameters) == ["x", "a", "b"] and _sig(n).return_annotation is float
    assert list(_sig("beta_ix").parameters) == ["x", "a", "b"] and _sig("beta_ix").return_annotation is float
    assert list(_sig("beta_cdf").parameters) == ["x", "a", "b"] and _sig("beta_cdf").return_annotation is float
    assert list(_sig("beta_sf").parameters) == ["x", "a", "b"] and _sig("beta_sf").return_annotation is float
    assert list(_sig("beta_quantile").parameters) == ["q", "a", "b"]
    bi = _sig("beta_interval")
    assert list(bi.parameters) == ["a", "b", "level"] and bi.parameters["level"].default == 0.95
    assert list(_sig("p_gt_sum").parameters) == ["a_first", "b_first", "a_second", "b_second"]
    assert list(_sig("expected_loss_sum").parameters) == ["a_first", "b_first", "a_second", "b_second"]
    assert list(_sig("simpson").parameters) == ["y", "f"]
    pg = _sig("posterior_grid")
    assert list(pg.parameters) == ["a_first", "b_first", "a_second", "b_second", "half_width", "points"]
    assert pg.parameters["half_width"].default == 8.0 and pg.parameters["points"].default == 1201
    assert list(_sig("p_gt_quad").parameters) == ["a_first", "b_first", "a_second", "b_second", "y"]
    assert list(_sig("expected_loss_quad").parameters) == ["a_first", "b_first", "a_second", "b_second", "y"]
    ms = _sig("mc_samples")
    assert list(ms.parameters) == ["a_first", "b_first", "a_second", "b_second", "draws", "seed"]
    assert list(_sig("mcse_proportion").parameters) == ["p", "draws"]
    assert list(_sig("mcse_mean").parameters) == ["values"]
    assert list(_sig("loss_below_threshold").parameters) == ["loss", "eps_theta"]
    assert _sig("loss_below_threshold").return_annotation is bool
    assert list(_sig("decide_by_plan").parameters) == ["loss_ok", "ni"]
    for name in P5_NAMES:
        s = _sig(name)
        assert s.return_annotation is not inspect.Signature.empty, name
        for p in s.parameters.values():
            assert p.annotation is not inspect.Signature.empty, (name, p.name)


def test_pf51_tool_names():
    """(в) S.tool_names() кончается 21 именем П5; TOOL_NAMES равен и длина 40."""
    names = S.tool_names()
    k5 = names.index(P5_NAMES[0])
    assert names[k5:k5 + 21] == P5_NAMES   # PF-6-1: после П5 добавлен блок П6 (13 имён)
    import test_PF_00_kit as K00
    assert K00.TOOL_NAMES == names
    assert len(K00.TOOL_NAMES) == 53


def test_beta_ix_anchors():
    """(г) beta_ix: Beta(1,1)=x, Beta(2,1)=x², Beta(1,2)=1−(1−x)², Beta(2,2) в 1/2 = 1/2, симметрия."""
    for x in (0.1, 0.25, 0.5, 0.9):
        assert math.isclose(T.beta_ix(x, 1, 1), x, rel_tol=0, abs_tol=1e-12)
        assert math.isclose(T.beta_ix(x, 2, 1), x * x, rel_tol=0, abs_tol=1e-12)
        assert math.isclose(T.beta_ix(x, 1, 2), 1 - (1 - x) ** 2, rel_tol=0, abs_tol=1e-12)
        for a, b in ((2, 1), (1, 3), (2, 2), (3, 5)):
            assert math.isclose(T.beta_ix(x, a, b) + T.beta_ix(1 - x, b, a), 1.0, rel_tol=0, abs_tol=1e-12)
    assert math.isclose(T.beta_ix(0.5, 2, 2), 0.5, rel_tol=0, abs_tol=1e-12)


def test_beta_quantile_interval_mean_sd():
    for x, a, b in ((0.02, 1, 1), (0.5, 2, 2), (0.3, 2.5, 4.5)):
        q = T.beta_ix(x, a, b)
        assert math.isclose(T.beta_quantile(q, a, b), x, rel_tol=0, abs_tol=1e-9)
    lo, hi = T.beta_interval(1, 1, 0.95)
    assert math.isclose(lo, 0.025, abs_tol=1e-9) and math.isclose(hi, 0.975, abs_tol=1e-9)
    assert math.isclose(T.beta_mean(2, 2), 0.5, abs_tol=1e-12)
    assert math.isclose(T.beta_sd(1, 1), 1 / math.sqrt(12), abs_tol=1e-12)


def test_beta_pdf_symmetry_and_simpson_integral():
    for x, a, b in ((0.2, 2, 3), (0.37, 1.5, 4.5), (0.8, 2, 2)):
        assert math.isclose(T.beta_pdf(x, a, b), T.beta_pdf(1 - x, b, a), rel_tol=0, abs_tol=1e-12)
        assert math.isclose(T.beta_log_pdf(x, a, b), math.log(T.beta_pdf(x, a, b)), abs_tol=1e-10)
    y = [i / 2000 for i in range(2001)]
    # beta_pdf(0, a, b) = 0 в этом коде (краевые точки дают 0); для гладких a,b≥2 интеграл = 1
    for a, b in ((2, 3), (2, 2), (3, 5)):
        assert math.isclose(T.simpson(y, [T.beta_pdf(x, a, b) for x in y]), 1.0, abs_tol=1e-6)


def test_simpson_exact_and_errors():
    y = [i / 20 for i in range(21)]
    for fn, want in ((lambda x: 1.0, 1.0), (lambda x: x, 0.5), (lambda x: x * x, 1 / 3),
                     (lambda x: x ** 3, 0.25)):
        assert math.isclose(T.simpson(y, [fn(x) for x in y]), want, abs_tol=1e-12)
    with pytest.raises(ValueError):
        T.simpson(y[:-1], [fn(x) for x in y[:-1]])            # чётное число точек
    with pytest.raises(ValueError):
        T.simpson([0.0, 0.1, 0.3, 0.4, 0.9], [1.0] * 5)     # неравномерная сетка
    with pytest.raises(ValueError):
        T.simpson(y, [1.0] * 20)                             # разные длины


def test_posterior_grid():
    a1, b1, a2, b2 = 1 + 2294, 1 + 27971 - 2294, 1 + 2498, 1 + 27949 - 2498
    grid = T.posterior_grid(a1, b1, a2, b2)
    assert len(grid) % 2 == 1 and len(grid) == 1201
    lo, hi = grid[0], grid[-1]
    for a, b in ((a1, b1), (a2, b2)):
        m, sd = T.beta_mean(a, b), T.beta_sd(a, b)
        assert lo <= m - 8.0 * sd and hi >= m + 8.0 * sd
    assert 0.0 < lo < hi < 1.0
    assert all(a < b for a, b in zip(grid, grid[1:]))
    with pytest.raises(ValueError):
        T.posterior_grid(a1, b1, a2, b2, points=1200)


def test_p_gt_sum_anchors():
    assert math.isclose(T.p_gt_sum(2, 3, 2, 3), 0.5, abs_tol=1e-12)
    assert math.isclose(T.p_gt_sum(2, 1, 1, 2), 1 / 6, abs_tol=1e-12)
    pairs = [(2, 3, 4, 5), (1, 1, 2, 3), (3.0, 2.0, 5, 4.0)]
    for a, b, c, d in pairs:
        assert math.isclose(T.p_gt_sum(a, b, c, d) + T.p_gt_sum(c, d, a, b), 1.0, abs_tol=1e-12)
    with pytest.raises(ValueError):
        T.p_gt_sum(1.0, 1.0, 1.5, 2.0)


def test_expected_loss_sum_identity():
    """L(B) − L(A) = E[θ_A] − E[θ_B]; L ≥ 0."""
    for a1, b1, a2, b2 in ((2, 3, 4, 5), (5, 9, 4, 11), (10, 20, 3, 7)):
        loss_b = T.expected_loss_sum(a1, b1, a2, b2)
        loss_a = T.expected_loss_sum(a2, b2, a1, b1)
        assert loss_b >= 0 and loss_a >= 0
        assert math.isclose(loss_b - loss_a, T.beta_mean(a1, b1) - T.beta_mean(a2, b2), abs_tol=1e-12)


def test_quadrature_matches_sum_on_canonical_posteriors():
    """p_gt_quad/expected_loss_quad = сумма 1e-6 на трёх апостериорах плана (плоский/слабый/сильный)."""
    n_a, n_b, x_a, x_b = 27971, 27949, 2294, 2498      # счётчики канонического сида 1393
    priors = {"плоский": (1, 1), "слабый": (8, 92), "сильный": (75, 2925)}
    for name, (a0, b0) in priors.items():
        a1, b1 = a0 + x_a, b0 + n_a - x_a
        a2, b2 = a0 + x_b, b0 + n_b - x_b
        y = T.posterior_grid(a1, b1, a2, b2)
        assert math.isclose(T.p_gt_quad(a1, b1, a2, b2, y), T.p_gt_sum(a1, b1, a2, b2), abs_tol=1e-6), name
        assert math.isclose(T.expected_loss_quad(a1, b1, a2, b2, y),
                            T.expected_loss_sum(a1, b1, a2, b2), abs_tol=1e-6), name


def test_mc_samples():
    a1, b1, a2, b2, draws, seed = 3.0, 5.0, 4.0, 6.0, 7, 42
    f1, s1 = T.mc_samples(a1, b1, a2, b2, draws, seed)
    f2, s2 = T.mc_samples(a1, b1, a2, b2, draws, seed)
    assert f1 == f2 and s1 == s2
    assert len(f1) == len(s1) == draws
    assert all(0.0 < v < 1.0 for v in f1 + s1)
    rng = random.Random(seed)
    want = [rng.betavariate(a1, b1) for _ in range(draws)] + [rng.betavariate(a2, b2) for _ in range(draws)]
    assert f1 + s1 == want
    f3, s3 = T.mc_samples(a1, b1, a2, b2, draws, float(seed) + 0.7)   # int(seed) = 42
    assert f3 == f1 and s3 == s1


def test_mcse_and_loss_threshold():
    assert math.isclose(T.mcse_proportion(0.5, 10000), 0.005, abs_tol=1e-15)
    vals = [0.1, 0.25, 0.2, 0.31, 0.15]
    n = len(vals)
    m = sum(vals) / n
    sd = math.sqrt(sum((v - m) ** 2 for v in vals) / (n - 1))
    assert math.isclose(T.mcse_mean(vals), sd / math.sqrt(n), abs_tol=1e-15)
    with pytest.raises(ValueError):
        T.mcse_mean([0.1])
    assert T.loss_below_threshold(0.01, 0.02) is True
    assert T.loss_below_threshold(0.02, 0.02) is False     # граница — не ниже


def test_decide_by_plan_truth_table():
    assert T.decide_by_plan(True, {"proven": True}) == "rollout"
    assert T.decide_by_plan(True, {"proven": False}) == "hold"
    assert T.decide_by_plan(False, {"proven": True}) == "hold"
    assert T.decide_by_plan(False, {"proven": False}) == "hold"
