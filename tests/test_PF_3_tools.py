"""PF-3-1: типизированный блок инструментов П3 в `kit/tools.py` (P3-01 §10.1, инвариант I7).

Блок PF-3-1 — в конце `tools.py` после блока PF-2-1: `power_at_volume`, `psi_balance`,
`apply_decision_rule_payback`; `from typing import Literal` — внутри сегмента
`apply_decision_rule_payback`. Байты tools.py до маркера `# ---- PF-3-1` не изменились.
"""
import inspect
import math
import random
import re
import subprocess
import sys
from pathlib import Path
from statistics import NormalDist

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

from practice_kit import schema as S      # noqa: E402
from practice_kit import tools as T       # noqa: E402

KIT = ROOT / "practice-kit"
TOOLS = KIT / "kit" / "tools.py"
P3_NAMES = ("power_at_volume", "psi_balance", "apply_decision_rule_payback")
BASE_COMMIT = "94f257d0"
ND = NormalDist()


def _block():
    src = TOOLS.read_text(encoding="utf-8")
    i = src.index("# ---- PF-3-1")
    j = src.find("\n# ---- ", i + 1)
    return src[i:j] if j != -1 else src[i:]


def test_pf31_block_has_three_defs():
    """(а) Блок PF-3-1 после PF-2-1: ровно три def — power_at_volume, psi_balance, apply_decision_rule_payback."""
    src = TOOLS.read_text(encoding="utf-8")
    assert src.count("# ---- PF-3-1: типизированные инструменты П3") == 1
    assert "# ---- PF-3-1: типизированные инструменты П3 (в преамбуле только у кейсов на скелете p3-offline)." in src
    i = src.index("# ---- PF-3-1")
    assert i > src.index("# ---- PF-2-1")
    block = _block()
    names = re.findall(r"(?m)^def ([A-Za-z_]\w*)\(", block)
    assert names == list(P3_NAMES), names
    assert re.search(r"(?m)^class ", block) is None
    # PF-4-1: после блока PF-3-1 добавлен блок П4 — PF-3-1 больше не конец файла
    assert 'def gst_boundaries' not in block and src.find(block) == i


def test_pf3_block_appended_only():
    """Инвариант неизменности: tools.py до маркера PF-3-1 байт-в-байт = 94f257d0:practice-kit/kit/tools.py."""
    src = TOOLS.read_bytes()
    i = src.index(b"# ---- PF-3-1")
    before = src[:i]
    proc = subprocess.run(["git", "show", f"{BASE_COMMIT}:practice-kit/kit/tools.py"], cwd=str(ROOT),
                          capture_output=True)
    assert proc.returncode == 0, proc.stderr.decode("utf-8", "replace")
    # до маркера — тот же текст; отличаются только две пустые строки-разделителя (TOOL_SEGMENT_SEP)
    assert before.rstrip(b"\n") == proc.stdout.rstrip(b"\n")
    assert before.endswith(b'else "hold"\n\n\n')


def test_pf31_annotations():
    """(б) Inspect-источник каждой функции — типизированный: -> float / -> Literal["rollout", "hold"]."""
    for name in ("power_at_volume", "psi_balance"):
        src = inspect.getsource(getattr(T, name))
        assert "-> float" in src and "-> float:" in src.split("\n")[0], (name, src.split("\n")[0])
    src = inspect.getsource(T.apply_decision_rule_payback)
    assert '-> Literal["rollout", "hold"]' in src
    assert src.lstrip().startswith("def apply_decision_rule_payback(")
    # импорт Literal — внутри сегмента apply_decision_rule_payback
    _, seg = S.tool_segments(TOOLS.read_text(encoding="utf-8"))
    assert seg["apply_decision_rule_payback"].startswith("from typing import Literal\n")
    assert seg["psi_balance"].startswith("def psi_balance")
    assert seg["power_at_volume"].startswith("def power_at_volume")


def test_pf31_tool_names():
    """(в) S.tool_names() заканчивается тремя именами П3; test_PF_00_kit.TOOL_NAMES ему равен."""
    names = S.tool_names()
    # PF-4-1: после П3 добавлен блок П4 — имена П3 больше не хвост списка
    k3 = names.index("power_at_volume")
    assert names[k3:k3 + 3] == P3_NAMES
    import test_PF_00_kit as K00
    assert K00.TOOL_NAMES == names
    assert len(K00.TOOL_NAMES) == 53      # PF-6-1: +13 имён П6


def test_power_at_volume_formula():
    """(г) 200 случайных наборов: power = Φ(δ/SE − z) + Φ(−δ/SE − z), SE — по объединённой доле; δ=0 → alpha."""
    rng = random.Random(0)
    for _ in range(200):
        n_a = rng.randint(50, 200000)
        n_b = rng.randint(50, 200000)
        p = rng.uniform(0.02, 0.5)
        delta = rng.uniform(0.0, 0.05)
        alpha = 0.05
        se = math.sqrt(p * (1.0 - p) * (1.0 / n_a + 1.0 / n_b))
        z = ND.inv_cdf(1.0 - alpha / 2.0)
        shift = delta / se
        want = ND.cdf(shift - z) + ND.cdf(-shift - z)
        got = T.power_at_volume(n_a, n_b, p, delta, alpha)
        assert math.isclose(got, want, rel_tol=0.0, abs_tol=1e-12), (n_a, n_b, p, delta, got, want)
    assert math.isclose(T.power_at_volume(1000, 1000, 0.3, 0.0), 0.05, rel_tol=0.0, abs_tol=1e-12)
    assert math.isclose(T.power_at_volume(21003, 20917, 0.085, 0.0), 0.05, rel_tol=0.0, abs_tol=1e-12)


def test_psi_balance_properties_and_canon():
    """(д) PSI симметрична, нулевые доли пропускает, равные доли → 0; канон сида 3412 — 2.602572165748248e-07."""
    assert T.psi_balance([0.2, 0.3, 0.5], [0.2, 0.3, 0.5]) == 0.0
    assert math.isclose(T.psi_balance([0.1, 0.9], [0.2, 0.8]), T.psi_balance([0.2, 0.8], [0.1, 0.9]),
                        rel_tol=0.0, abs_tol=1e-15)
    # нулевые доли пропускаются: категория с нулём в любой группе не даёт вклада
    got = T.psi_balance([0.0, 0.5, 0.5], [0.1, 0.45, 0.45])
    want = (0.45 - 0.5) * math.log(0.45 / 0.5) * 2
    assert math.isclose(got, want, rel_tol=0.0, abs_tol=1e-15)
    # канонические доли платформ сида 3412 (p3_proto/registry.json: mobile_a, mobile_b, psi)
    mobile_a, mobile_b = 0.5957720325667761, 0.5960223741454319
    psi = T.psi_balance([mobile_a, 1.0 - mobile_a], [mobile_b, 1.0 - mobile_b])
    assert math.isclose(psi, 2.602572165748248e-07, rel_tol=0.0, abs_tol=1e-9)
    assert psi < 0.1                       # порог PSI — константа метода
    assert T.psi_balance([0.5, 0.5], [0.6, 0.4]) >= 0.0


def test_apply_decision_rule_payback_truth_table():
    """(е) Все четыре условия необходимы: p < α, ci_lo > 0, ci_lo ≥ breakeven, ni["proven"]; иначе hold."""
    good = {"p_value": 0.01, "ci": (0.012, 0.03)}
    assert T.apply_decision_rule_payback(good, {"proven": True}, 0.01, 0.05) == "rollout"
    # 1) p-value не ниже alpha
    assert T.apply_decision_rule_payback({"p_value": 0.05, "ci": (0.012, 0.03)}, {"proven": True}, 0.01, 0.05) == "hold"
    # 2) нижняя граница не выше нуля
    assert T.apply_decision_rule_payback({"p_value": 0.01, "ci": (0.0, 0.03)}, {"proven": True}, 0.01, 0.05) == "hold"
    # 3) нижняя граница ниже порога окупаемости (но выше нуля)
    assert T.apply_decision_rule_payback({"p_value": 0.01, "ci": (0.009, 0.03)}, {"proven": True}, 0.01, 0.05) == "hold"
    # 4) неухудшение не доказано
    assert T.apply_decision_rule_payback(good, {"proven": False}, 0.01, 0.05) == "hold"
    # граница: ci_lo == breakeven — уже rollout
    assert T.apply_decision_rule_payback({"p_value": 0.01, "ci": (0.01, 0.03)}, {"proven": True}, 0.01, 0.05) == "rollout"
    # канонические значения П3 (сид 3412): значим, ci_lo > 0, но ci_lo < breakeven 0.01 и proven false → hold
    primary = {"p_value": 2.050834403861822e-07, "ci": (0.0088662963, 0.0196078754)}
    assert primary["p_value"] < 0.05 and primary["ci"][0] > 0.0 and primary["ci"][0] < 0.01
    assert T.apply_decision_rule_payback(primary, {"proven": False}, 0.01, 0.05) == "hold"
    assert T.apply_decision_rule_payback(primary, {"proven": True}, 0.01, 0.05) == "hold"
