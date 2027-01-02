"""PF-3-3: тесты учительской тетради П3 (формат /4, 5 шагов L1→D1→A1→K1→K2) — I1–I13 по §8.1 P3-01.

Модель — tests/test_P2_teacher.py; общие инварианты формата /4 параметризованы в tests/test_PF_common.py.
"""
import hashlib
import json
import re
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from practice_kit import build as B      # noqa: E402
from practice_kit import schema as S     # noqa: E402
import p3_02_baseline as BASE            # noqa: E402

CASE = "p3-offline-ecom"
KIT = ROOT / "practice-kit"
SKEL = KIT / "skeletons" / "p3-offline"
CASE_DIR = KIT / "cases" / CASE
REVIEW = KIT / "reviews" / f"{CASE}@1.json"
STEPS = ["L1", "D1", "A1", "K1", "K2"]
STEP_TYPES = ["data-prep", "design", "validate", "estimate", "present"]
TOOLS = ["sample_size", "_diff_props", "z_test_props", "ni_test", "z_test_means", "apply_decision_rule",
         "format_number", "power_at_volume", "psi_balance", "apply_decision_rule_payback"]

FORMULA_BLOCKS = {
    "D1.n2": {"mde"}, "D1.n3": {"mde-duration"}, "A1.n1": {"srm-chi2"},
    "A1.n3": {"mde", "icc-design-effect"}, "K1.n1": {"z-share", "alt-direction"},
    "K1.n2": {"roi-design"}, "K1.n3": {"metric-choice", "mde-duration"},
    "K1.n5": {"ni-test", "guardrail-position"},
}
REF_IDS = {"alt-direction", "design-speedup", "graphical-recipes", "guardrail-position",
           "icc-design-effect", "mde", "mde-duration", "method-choice", "metric-choice", "ni-test",
           "peeking", "pipeline", "roi-design", "srm-chi2", "unit-randomization", "z-share"}
NUMBERS_COUNT = 133
TRUTH_SHA = "6d07356f5a6651d7ceb92de050ad91f300bebbd7f5e9f1691e0448faa6b661ef"
STOP_COMMON = ("P1-0", "P1-05", "P1-09", "PF-0", "I11", "build.py", "tests/", "инвариант", "маркер",
               "tools-doc", "T-code", "K3")


def _src(cell):
    s = cell.get("source", [])
    return s if isinstance(s, str) else "".join(s)


def _practice(cell):
    return (cell.get("metadata") or {}).get("practice") or {}


def _markdown(nb):
    return "\n".join(_src(c) for c in nb["cells"] if c["cell_type"] == "markdown")


def _blocks():
    t = tomllib.loads((CASE_DIR / "llm" / "templates.toml").read_text(encoding="utf-8"))
    return {x["id"]: x["text"] for x in t["block"]}


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("p3_teacher") / "kit"
    B.build(CASE, out=out, reviewer="tests/test_P3_teacher.py")
    load = lambda name: json.loads((out / name).read_text(encoding="utf-8"))   # noqa: E731
    return {"out": out, "nb": load("practice.ipynb"), "numbers": load("numbers.json"),
            "manifest": load("manifest.json"), "truth": load("data/truth.json"),
            "rubrics": (out / "rubrics.md").read_text(encoding="utf-8")}


def test_i1_theory_on_place():
    """I1: формулы — только в FORMULA_BLOCKS; в каждом $, ≤ одной пары $$…$$, набор {{ref.*}} ровно
    указанный; больше $ нигде; 16 использованных id есть в refs.toml."""
    blocks = _blocks()
    refs = tomllib.loads((KIT / "kit" / "refs.toml").read_text(encoding="utf-8"))["refs"]
    used = set()
    for bid, text in blocks.items():
        refs_here = set(re.findall(r"\{\{ref\.([a-z0-9-]+)\}\}", text))
        used |= refs_here
        if bid in FORMULA_BLOCKS:
            assert "$" in text, bid
            assert text.count("$$") <= 2 and text.count("$$") % 2 == 0, bid
            assert refs_here == FORMULA_BLOCKS[bid], (bid, refs_here)
        else:
            assert "$" not in text, bid
        assert refs_here <= set(refs), (bid, refs_here - set(refs))
    assert used == REF_IDS
    assert len(refs) == 35      # PF-5-2: +4 id лекции 13
    for rid in REF_IDS:
        assert rid in refs


def test_i3_numbers_equal_truth(built):
    """I3: числа реестра совпадают с truth.json (observed) в допусках §8.1."""
    o = built["truth"]["observed"]
    n = {r["key"]: r["value"] for r in built["numbers"]}
    pairs = [("p_a", "p_a"), ("p_b", "p_b"), ("effect_primary", "effect_primary"),
             ("relative_primary", "relative_primary"), ("se_primary", "se_primary"),
             ("z_primary", "z_primary"), ("p_primary", "p_primary"),
             ("guard_a", "guard_a"), ("guard_b", "guard_b"), ("effect_guard", "effect_guard"),
             ("ni_upper", "ni_upper"), ("ni_p", "ni_p"),
             ("aov_a", "aov_a"), ("aov_b", "aov_b"), ("aov_effect", "effect_secondary"),
             ("aov_relative", "relative_secondary"), ("p_aov", "p_secondary"),
             ("srm_pvalue", "srm_pvalue"), ("share_b_hat", "share_b_hat"),
             ("effect_primary_daily", "effect_primary_daily")]
    for key, tk in pairs:
        assert n[key] == pytest.approx(o[tk], rel=0.0, abs=1e-6), (key, n[key], o[tk])
    assert n["ci_low"] == pytest.approx(o["ci_primary"][0], abs=1e-6)
    assert n["ci_high"] == pytest.approx(o["ci_primary"][1], abs=1e-6)
    assert n["n_a"] == o["n_a"] == built["truth"]["counts"]["n_a"]
    assert n["n_b"] == o["n_b"] == built["truth"]["counts"]["n_b"]
    assert n["ni_verdict"] == "не доказано" and n["decision"] == "hold"
    assert built["truth"]["verdict"]["decision"] == "hold"
    assert n["breakeven"] == 0.01


def test_i4_five_steps(built):
    """I4: пять шагов L1→D1→A1→K1→K2; типы data-prep/design/validate/estimate/present; 68 ячеек
    (43 markdown, 25 code)."""
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    blocks = skel["block"]
    assert [b.get("kind") or b.get("role") for b in blocks] == [
        "brief", "data", "task", "criteria"] + ["case"] * 5
    assert [b["id"] for b in blocks if b.get("kind") == "case"] == STEPS
    steps = [(b["id"], b["step"]) for b in blocks if "step" in b]
    assert [(bid, st["type"]) for bid, st in steps] == list(zip(STEPS, STEP_TYPES))
    assert skel.get("extra_rubrics") == ["rubrics/decide.md"]
    assert not any(b.get("role") in ("method", "tool") for b in blocks)
    nb = built["nb"]
    assert len(nb["cells"]) == 68
    assert sum(1 for c in nb["cells"] if c["cell_type"] == "markdown") == 43
    assert sum(1 for c in nb["cells"] if c["cell_type"] == "code") == 25
    ids = {_practice(c).get("id") for c in nb["cells"]
           if _practice(c).get("role") in ("discussion", "solution")}
    assert ids == set(STEPS)
    assert sum(1 for c in nb["cells"] if c["cell_type"] == "markdown"
               and "<summary>Что нужно было сделать</summary>" in _src(c)) == 5
    assert not any("K3" in _src(c) for c in nb["cells"])


def test_i5_artifacts(built):
    """I5: 22 display_data html-таблицы, 1 фигура; checks ok; print-check в тетрадь не попал."""
    nb = built["nb"]
    html = sum(1 for c in nb["cells"] for o in (c.get("outputs") or [])
               if o.get("output_type") == "display_data" and "text/html" in (o.get("data") or {}))
    png = sum(1 for c in nb["cells"] for o in (c.get("outputs") or [])
              if o.get("output_type") == "display_data" and "image/png" in (o.get("data") or {}))
    assert html == 22 and png == 1
    assert built["manifest"]["checks"] and all(v["ok"] for v in built["manifest"]["checks"].values())
    assert sum(_src(c).count("<details") for c in nb["cells"] if c["cell_type"] == "markdown") == 5


def test_i6_tail_decide_rubric(built):
    """I6: rubrics.md = 5 рубрик шагов + рубрика записки последней; в каждой 4 аспекта; K3 нет."""
    text = built["rubrics"]
    heads = [ln for ln in text.split("\n") if ln.startswith("## ")]
    assert len(heads) == 6, heads
    assert heads[-1] == "## Рубрика записки владельцу «Решение по пилоту кнопки оформления»"
    for sec in text.split("\n## ")[1:]:
        assert len([ln for ln in sec.split("\n") if ln.startswith("| **")]) == 4, sec[:60]
    assert "K3" not in _markdown(built["nb"])


def test_i7_preamble_typed_tools(built):
    """I7: преамбула — 10 сегментов tools в порядке tools; типизированные; PF-3-1 последний блок."""
    text = _src(built["nb"]["cells"][4])
    assert _practice(built["nb"]["cells"][4]).get("role") == "tool"
    for name in ("def z_test_props", "def ni_test", "def z_test_means", "def apply_decision_rule",
                 "def _diff_props", "def sample_size", "def format_number", "def power_at_volume",
                 "def psi_balance", "def apply_decision_rule_payback"):
        assert name in text, name
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    assert skel["tools"] == TOOLS
    _, seg = S.tool_segments((KIT / "kit" / "tools.py").read_text(encoding="utf-8"))
    for name in TOOLS:
        if name == "apply_decision_rule_payback":
            assert seg[name].startswith("from typing import Literal\n")
        else:
            assert seg[name].lstrip().startswith("def ") or seg[name].startswith("from typing import"), name
    # PF-4-1: после П3 добавлен блок П4 — имена П3 больше не хвост S.tool_names()
    for name in ("power_at_volume", "psi_balance", "apply_decision_rule_payback"):
        assert name in S.tool_names()


def test_i8_teacher_variables():
    """I8: в solution/*.py нет OBS, KEY, truth, reviews; data/truth.json — только в check/*.py."""
    sol = list((SKEL / "solution").glob("*.py"))
    chk = list((SKEL / "check").glob("*.py"))
    assert sol and chk
    for p in sol:
        t = p.read_text(encoding="utf-8")
        for word in ("OBS", "KEY", "truth", "reviews"):
            assert not re.search(rf"(?<![A-Za-zА-Яа-я_]){word}(?![A-Za-zА-Яа-я_])", t), (p.name, word)


def test_i9_registry_133(built):
    """I9: 133 ключа; вывод 118, condition 9, constant 6."""
    rows = built["numbers"]
    assert len(rows) == NUMBERS_COUNT == len({r["key"] for r in rows})
    kinds = {}
    for r in rows:
        kinds[r.get("kind")] = kinds.get(r.get("kind"), 0) + 1
    assert kinds == {"output": 118, "condition": 9, "constant": 6}, kinds
    n = {r["key"]: r for r in rows}
    for k in ("alpha", "power", "ni_margin", "srm_threshold"):
        assert k in n and n[k].get("kind") == "condition", k


def test_i10_case_contract():
    """I10: needs ⊆ domain, context_blocks ⊆ templates, lectures, tickets↔лекция 06, 30 карточек."""
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    case = tomllib.loads((CASE_DIR / "case.toml").read_text(encoding="utf-8"))
    dom = tomllib.loads((KIT / "domains" / case["domain"] / "domain.toml").read_text(encoding="utf-8"))
    assert set(skel["needs"]) <= set(dom["entities"])
    assert set(skel["context_blocks"]) <= set(_blocks())
    assert skel["lectures"] == ["02", "05", "06"]
    course = ROOT / "1. Дизайн и анализ экспериментов"
    names = [d.name for d in course.iterdir() if d.is_dir()]
    for lit in ("02.", "05.", "06."):
        assert any(n.startswith(lit) for n in names), lit
    assert skel["ticket_lecture"] == "06" and skel["ticket_order"] == "ticket-then-review"
    tk = tomllib.loads((SKEL / "tickets.toml").read_text(encoding="utf-8"))
    assert tk["lecture"] == "06" and tk["practice"] == "p3-offline"
    assert len(tk["topics"]) == 11 and len(tk["ticket"]) == 30
    assert [c["id"] for c in tk["ticket"]] == [f"p3-{i:02d}" for i in range(1, 31)]
    assert case["seed"] == BASE.CANONICAL_SEED == 3412


def test_i11_truth_unchanged(built):
    """I11: truth sha 6d07356f…; requires 4 (srm_ok, base_rate, guard_rate, primary_detected); reviews sha."""
    truth = (built["out"] / "data" / "truth.json").read_bytes()
    assert hashlib.sha256(truth).hexdigest() == TRUTH_SHA == BASE.CANONICAL_TRUTH_SHA256
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    req = {r["id"]: r for r in skel["requires"]}
    assert list(req) == ["srm_ok", "base_rate", "guard_rate", "primary_detected"]
    assert (req["srm_ok"]["metric"], req["srm_ok"]["lo"]) == ("srm_pvalue", 0.001)
    assert (req["base_rate"]["metric"], req["base_rate"]["lo"], req["base_rate"]["hi"]) == ("p_base", 0.05, 0.5)
    assert (req["guard_rate"]["metric"], req["guard_rate"]["lo"], req["guard_rate"]["hi"]) == ("guard_base", 0.002, 0.05)
    assert (req["primary_detected"]["metric"], req["primary_detected"]["lo"], req["primary_detected"]["hi"]) == ("p_primary", 0.0, 0.05)
    assert built["manifest"]["seed"] == 3412
    rev = json.loads(REVIEW.read_text(encoding="utf-8"))
    assert rev["notebook_sha256"] == _sha(built["out"] / "practice.ipynb") == BASE.CANONICAL_TEACHER_NB_SHA256


def test_i12_baseline_numbers_count(built):
    """I12: baseline-константы = сборке; numbers_count = 133; CANONICAL_SEED=3412, SEED_FREE_START=3413."""
    assert len(built["numbers"]) == NUMBERS_COUNT
    assert _sha(built["out"] / "practice.ipynb") == BASE.CANONICAL_TEACHER_NB_SHA256
    assert _sha(built["out"] / "numbers.json") == BASE.CANONICAL_NUMBERS_SHA256
    assert _sha(built["out"] / "student" / "practice.ipynb") == BASE.CANONICAL_STUDENT_NB_SHA256
    assert BASE.CANONICAL_SEED == 3412 and BASE.SEED_FREE_START == 3413


def test_seed_free_build_matches(tmp_path):
    """I12: сборка со свободного сида 3413 проходит (requires), набор ключей и форматы те же."""
    out = tmp_path / "seed_free"
    B.build(CASE, out=out, reviewer="tests/test_P3_teacher.py", seed=BASE.SEED_FREE_START)
    rows = json.loads((out / "numbers.json").read_text(encoding="utf-8"))
    assert len(rows) == NUMBERS_COUNT
    mf = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert mf["seed_search"]["from"] == BASE.SEED_FREE_START
    assert mf["seed"] >= BASE.SEED_FREE_START
    tr = json.loads((out / "data" / "truth.json").read_text(encoding="utf-8"))
    assert tr["seed"] == mf["seed"]


def test_i13_stop_phrases(built):
    """I13: стоп-фразы — 0 в teacher markdown и в текстах каркаса."""
    md = _markdown(built["nb"])
    assert not [p for p in STOP_COMMON if p in md]
    for p in list((SKEL / "text").glob("*.md")) + list((SKEL / "rubrics").glob("*.md")):
        t = p.read_text(encoding="utf-8")
        assert not [x for x in STOP_COMMON if x in t], p.name
