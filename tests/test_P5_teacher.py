"""PF-5-3: тесты учительской тетради П5 (формат /4, 4 шага D1→A1→K1→K2) — I1–I13 по §8.1 P5-01."""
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
import p5_01_baseline as BASE            # noqa: E402

CASE = "p5-bayes-ecom"
KIT = ROOT / "practice-kit"
SKEL = KIT / "skeletons" / "p5-bayes"
CASE_DIR = KIT / "cases" / CASE
REVIEW = KIT / "reviews" / f"{CASE}@1.json"
STEPS = ["D1", "A1", "K1", "K2"]
STEP_TYPES = ["design", "validate", "estimate", "present"]
TOOLS = ["sample_size", "_diff_props", "z_test_props", "ni_test", "z_test_means", "apply_decision_rule",
         "format_number", "beta_mean", "beta_sd", "beta_log_pdf", "beta_pdf", "_beta_cf", "beta_ix",
         "beta_cdf", "beta_sf", "beta_quantile", "beta_interval", "p_gt_sum", "expected_loss_sum",
         "simpson", "posterior_grid", "p_gt_quad", "expected_loss_quad", "mc_samples",
         "mcse_proportion", "mcse_mean", "loss_below_threshold", "decide_by_plan"]
FORMULA_BLOCKS = {
    "D1.n2": {"mde"}, "D1.n3": {"bayes-stat"}, "A1.n2": {"srm-chi2"},
    "A1.n3": {"bayes-conversions"}, "A1.n4": {"bayes-mc-check"}, "K1.n1": {"bayes-ab"},
    "K1.n2": set(), "K1.n4": {"bayes-vs-freq"},
}
REF_IDS = {"mde", "srm-chi2", "ni-test", "guardrail-position", "peeking", "unit-randomization",
           "bayes-ab", "bayes-vs-freq", "bayes-stat", "bayes-conversions", "bayes-priors", "bayes-mc-check"}
NUMBERS_COUNT = 153
TRUTH_SHA = "df1f4cc1436ffa5aeedfd15fce83715503d89c947aa1a70e5e6d0a5699c9bdcf"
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
    out = tmp_path_factory.mktemp("p5_teacher") / "kit"
    B.build(CASE, out=out, reviewer="tests/test_P5_teacher.py")
    load = lambda name: json.loads((out / name).read_text(encoding="utf-8"))   # noqa: E731
    return {"out": out, "nb": load("practice.ipynb"), "numbers": load("numbers.json"),
            "manifest": load("manifest.json"), "truth": load("data/truth.json"),
            "rubrics": (out / "rubrics.md").read_text(encoding="utf-8")}


def test_i1_theory_on_place():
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
    assert len(refs) == 35 and len(used) == 12


def test_i3_numbers_equal_truth(built):
    t = built["truth"]
    o, c = t["observed"], t["counts"]
    n = {r["key"]: r["value"] for r in built["numbers"]}
    for key in ("aov_a", "aov_b", "ni_p", "ni_upper", "share_b_hat", "srm_pvalue"):
        assert n[key] == pytest.approx(o[key], rel=0.0, abs=1e-9), key
    for key in ("mismatch_rows", "rows_after_dups", "rows_clean", "rows_raw", "users_excluded"):
        assert n[key] == c[key], key
    assert n["n_final_a"] == o["n_a"] and n["n_final_b"] == o["n_b"]
    assert n["x_final_a"] == o["x_a"] and n["x_final_b"] == o["x_b"]
    assert n["decision"] == "hold" == t["verdict"]["decision"]
    assert n["effect_final"] == pytest.approx(o["effect_primary"], abs=1e-6)


def test_i4_four_steps(built):
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    blocks = skel["block"]
    assert [b.get("kind") or b.get("role") for b in blocks] == ["brief", "data", "task", "criteria"] + ["case"] * 4
    assert [b["id"] for b in blocks if b.get("kind") == "case"] == STEPS
    steps = [(b["id"], b["step"]) for b in blocks if "step" in b]
    assert [(bid, st["type"]) for bid, st in steps] == list(zip(STEPS, STEP_TYPES))
    assert skel.get("extra_rubrics") == ["rubrics/decide.md"]
    nb = built["nb"]
    assert len(nb["cells"]) == 53
    assert sum(1 for c in nb["cells"] if c["cell_type"] == "markdown") == 34
    assert sum(1 for c in nb["cells"] if c["cell_type"] == "code") == 19
    ids = {_practice(c).get("id") for c in nb["cells"]
           if _practice(c).get("role") in ("discussion", "solution")}
    assert ids == set(STEPS)
    assert sum(1 for c in nb["cells"] if c["cell_type"] == "markdown"
               and "<summary>Что нужно было сделать</summary>" in _src(c)) == 4


def test_i5_artifacts(built):
    nb = built["nb"]
    html = sum(1 for c in nb["cells"] for o in (c.get("outputs") or [])
               if o.get("output_type") == "display_data" and "text/html" in (o.get("data") or {}))
    png = sum(1 for c in nb["cells"] for o in (c.get("outputs") or [])
              if o.get("output_type") == "display_data" and "image/png" in (o.get("data") or {}))
    stream = sum(1 for c in nb["cells"] for o in (c.get("outputs") or [])
                 if o.get("output_type") == "stream")
    assert html == 13 and png == 1 and stream == 13
    assert built["manifest"]["checks"] and all(v["ok"] for v in built["manifest"]["checks"].values())


def test_i6_tail_decide_rubric(built):
    text = built["rubrics"]
    heads = [ln for ln in text.split("\n") if ln.startswith("## ")]
    assert len(heads) == 5, heads
    assert heads[-1] == "## Рубрика записки владельцу «Решение по байесовскому плану потерь»"
    for sec in text.split("\n## ")[1:]:
        assert len([ln for ln in sec.split("\n") if ln.startswith("| **")]) == 4, sec[:60]
    assert "K3" not in _markdown(built["nb"])


def test_i7_preamble_typed_tools(built):
    text = _src(built["nb"]["cells"][4])
    assert _practice(built["nb"]["cells"][4]).get("role") == "tool"
    for name in ("def beta_mean", "def decide_by_plan", "def z_test_props", "def beta_sd",
                 "def sample_size", "def format_number"):
        assert name in text, name
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    assert skel["tools"] == TOOLS
    _, seg = S.tool_segments((KIT / "kit" / "tools.py").read_text(encoding="utf-8"))
    assert seg["mc_samples"].startswith("import random\n")
    assert seg["sample_size"].startswith("from typing import Literal")
    assert "Sequence" in seg["sample_size"].split("\n")[0]        # ... Literal, NamedTuple, Sequence
    assert seg["_diff_props"].startswith("from typing import Literal\n")
    names = S.tool_names()
    k5 = names.index(TOOLS[7])
    assert names[k5:k5 + 21] == tuple(TOOLS[7:])   # PF-6-1: после П5 добавлен блок П6 (13 имён)


def test_i8_teacher_variables():
    sol = list((SKEL / "solution").glob("*.py"))
    assert sol and list((SKEL / "check").glob("*.py"))
    for p in sol:
        t = p.read_text(encoding="utf-8")
        for word in ("OBS", "KEY", "truth", "reviews"):
            assert not re.search(rf"(?<![A-Za-zА-Яа-я_]){word}(?![A-Za-zА-Яа-я_])", t), (p.name, word)


def test_i9_registry_153(built):
    rows = built["numbers"]
    assert len(rows) == NUMBERS_COUNT == len({r["key"] for r in rows})
    kinds = {}
    for r in rows:
        kinds[r.get("kind")] = kinds.get(r.get("kind"), 0) + 1
    assert kinds == {"output": 130, "condition": 20, "constant": 3}, kinds
    n = {r["key"]: r for r in rows}
    for k in ("alpha", "power"):
        assert k in n and n[k].get("kind") == "condition", k


def test_i10_case_contract():
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    case = tomllib.loads((CASE_DIR / "case.toml").read_text(encoding="utf-8"))
    dom = tomllib.loads((KIT / "domains" / case["domain"] / "domain.toml").read_text(encoding="utf-8"))
    assert set(skel["needs"]) <= set(dom["entities"])
    assert set(skel["context_blocks"]) <= set(_blocks())
    assert skel["lectures"] == ["13"]
    assert skel["ticket_lecture"] == "13" and skel["ticket_order"] == "review-then-ticket"
    tk = tomllib.loads((SKEL / "tickets.toml").read_text(encoding="utf-8"))
    assert tk["lecture"] == "13" and tk["practice"] == "p5-bayes"
    assert len(tk["topics"]) == 11 and len(tk["ticket"]) == 30
    assert [c["id"] for c in tk["ticket"]] == [f"p5-{i:02d}" for i in range(1, 31)]
    assert case["seed"] == 1393


def test_i11_truth_unchanged(built):
    truth = (built["out"] / "data" / "truth.json").read_bytes()
    assert hashlib.sha256(truth).hexdigest() == TRUTH_SHA == BASE.CANONICAL_TRUTH_SHA256
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    req = {r["id"]: r for r in skel["requires"]}
    assert list(req) == ["srm_ok", "base_rate"]
    assert (req["srm_ok"]["metric"], req["srm_ok"]["lo"]) == ("srm_pvalue", 0.001)
    assert (req["base_rate"]["metric"], req["base_rate"]["lo"], req["base_rate"]["hi"]) == ("p_base", 0.05, 0.5)
    assert built["manifest"]["seed"] == 1393
    rev = json.loads(REVIEW.read_text(encoding="utf-8"))
    assert rev["notebook_sha256"] == _sha(built["out"] / "practice.ipynb") == BASE.CANONICAL_TEACHER_NB_SHA256
    assert built["truth"]["case"] == "p5-bayes-ecom"


def test_i12_baseline_numbers_count(built):
    assert len(built["numbers"]) == NUMBERS_COUNT
    assert _sha(built["out"] / "practice.ipynb") == BASE.CANONICAL_TEACHER_NB_SHA256
    assert _sha(built["out"] / "numbers.json") == BASE.CANONICAL_NUMBERS_SHA256
    assert _sha(built["out"] / "student" / "practice.ipynb") == BASE.CANONICAL_STUDENT_NB_SHA256
    assert BASE.CANONICAL_SEED == 1393 and BASE.SEED_FREE_START == 1395


def test_seed_free_build_matches(tmp_path):
    out = tmp_path / "seed_free"
    B.build(CASE, out=out, reviewer="tests/test_P5_teacher.py", seed=BASE.SEED_FREE_START)
    rows = json.loads((out / "numbers.json").read_text(encoding="utf-8"))
    assert len(rows) == NUMBERS_COUNT
    mf = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert mf["seed_search"]["from"] == 1395
    assert mf["seed"] >= 1395
    tr = json.loads((out / "data" / "truth.json").read_text(encoding="utf-8"))
    assert tr["seed"] == mf["seed"]


def test_i13_stop_phrases(built):
    md = _markdown(built["nb"])
    assert not [p for p in STOP_COMMON if p in md]
    for p in list((SKEL / "text").glob("*.md")) + list((SKEL / "rubrics").glob("*.md")):
        t = p.read_text(encoding="utf-8")
        assert not [x for x in STOP_COMMON if x in t], p.name


def test_i14_platform_stable_outputs():
    """I14 (v1.1): формат `.Ne`/`.Ng` в эталонах — только для точных плановых констант (белый список `{eps_theta:.3e}`);
    разности почти равных величин (зазор сумма/квадратура) печатаются пороговым утверждением, а не числом."""
    allowed = {"{eps_theta:.3e}"}
    for step in STEPS:
        src = (SKEL / "solution" / f"{step}.py").read_text(encoding="utf-8")
        fragile = re.findall(r"\{[^{}]*:\.\d+[eEgG][^{}]*\}", src)
        assert not [f for f in fragile if f not in allowed], (step, fragile)
    a1 = (SKEL / "solution" / "A1.py").read_text(encoding="utf-8")
    assert "QUAD_GAP_TOL = 1e-9" in a1 and "quad_gap_ok = bool(max_quad_gap <= QUAD_GAP_TOL)" in a1
    assert "max_quad_gap:.2e" not in a1
    chk = (SKEL / "check" / "A1.py").read_text(encoding="utf-8")
    assert "QUAD_GAP_TOL == 1e-9" in chk and "quad_gap_ok is True" in chk


def test_i14_canonical_outputs(built):
    """I14: в канонической тетради зазор сумма/квадратура — утверждением «не выше 1e-9 — точность сетки», не числом `e-11`."""
    streams = ["".join(o.get("text", "")) for c in built["nb"]["cells"] if c["cell_type"] == "code"
               for o in c.get("outputs", []) if o.get("output_type") == "stream"]
    gap = [t for t in streams if "максимум расхождения сумма/квадратура" in t]
    assert len(gap) == 1 and "максимум расхождения сумма/квадратура не выше 1e-9 — точность сетки" in gap[0]
    assert not re.search(r"\d\.\d\de-1[01]", gap[0])
