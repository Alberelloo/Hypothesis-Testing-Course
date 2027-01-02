"""PF-6-4: тесты учительской тетради П6 (p6-cluster, /4, шаги L1→A1→K1→K2) — I1–I14 по §8.1 P6-01."""
import hashlib
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from practice_kit import build as B      # noqa: E402
from practice_kit import schema as S     # noqa: E402
import p6_01_baseline as BASE            # noqa: E402

CASE = "p6-cluster-ecom"
KIT = ROOT / "practice-kit"
SKEL = KIT / "skeletons" / "p6-cluster"
CASE_DIR = KIT / "cases" / CASE
REVIEW = KIT / "reviews" / f"{CASE}@1.json"
STEPS = ["L1", "A1", "K1", "K2"]
STEP_TYPES = ["data-prep", "validate", "estimate", "present"]
TOOLS = ["sample_size", "_diff_props", "z_test_props", "ni_test", "apply_decision_rule", "format_number",
         "mcse_proportion", "format_number_p6", "publish_p6", "cluster_summary", "icc_anova", "design_effect",
         "_ib_cf", "_ib_ix", "t_sf", "t_quantile", "cr1_diff", "mde_at_counts", "perm_pvalue", "perm_ci_inversion"]
FORMULA_BLOCKS = {
    "L1.n3": {"srm-chi2"}, "L1.n4": {"icc-design-effect"}, "A1.n1": {"icc-design-effect"},
    "A1.n2": {"icc-design-effect"}, "K1.n1": {"z-share"}, "K1.n3": {"cluster-analysis"},
    "K1.n4": {"icc-design-effect"}, "K2.n1": {"cluster-analysis"},
}
REF_IDS = {"cluster-analysis", "cluster-checklist", "guardrail-position", "icc-design-effect", "mde",
           "ni-test", "srm-chi2", "unit-randomization", "z-share"}
NUMBERS_COUNT = 164
TRUTH_SHA = "74f76f272cd55eea8062bfc69d0e40f45bb5afbdbcc12f73054282d05dd5505d"
STOP_COMMON = ("P1-0", "P1-05", "P1-09", "PF-0", "I11", "build.py", "tests/", "инвариант", "маркер",
               "tools-doc", "T-code", "K3")
MINUS_ZERO = re.compile(r"(?<![\d.])-0\.0+(?![\d])")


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


def _html(nb):
    return "\n".join(str(o["data"].get("text/html", "")) for c in nb["cells"] for o in (c.get("outputs") or [])
                     if o.get("output_type") == "display_data")


def _streams(nb):
    return "\n".join("".join(o.get("text", "")) for c in nb["cells"] for o in (c.get("outputs") or [])
                     if o.get("output_type") == "stream")


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("p6_teacher") / "kit"
    B.build(CASE, out=out, reviewer="tests/test_P6_teacher.py")
    load = lambda name: json.loads((out / name).read_text(encoding="utf-8"))   # noqa: E731
    return {"out": out, "nb": load("practice.ipynb"), "numbers": load("numbers.json"),
            "manifest": load("manifest.json"), "truth": load("data/truth.json"),
            "student": load("student/practice.ipynb"),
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
    assert len(refs) == 35 and len(used) == 9


def test_i2_texts_and_summaries(built):
    md = _markdown(built["nb"])
    paras = re.findall(r"### Что получилось\s*\n+([^\n]+)", md)
    assert len(paras) == 4
    for p in paras:
        assert 90 <= len(p.split()) <= 140
        assert "_" not in p and "`" not in p and "$" not in p and "√" not in p
        for bad in ("SD", "SE", "ITT", "SRM", "MCSE", "AOV", "HDI", "NI", "CI"):
            assert not re.search(rf"(?<![A-Za-zА-Яа-я]){bad}(?![A-Za-zА-Яа-я])", p), (bad, p[:80])


def test_i3_numbers_equal_truth(built):
    t = built["truth"]
    o, c = t["observed"], t["counts"]
    n = {r["key"]: r["value"] for r in built["numbers"]}
    for key in ("ni_p", "ni_upper", "share_b_hat", "srm_pvalue", "effect_primary", "p_primary"):
        assert n[{"effect_primary": "effect_user", "p_primary": "p_user"}.get(key, key)] == pytest.approx(
            o[key], rel=0.0, abs=1e-9), key
    for key in ("mismatch_rows", "rows_after_dups", "rows_clean", "rows_raw", "users_excluded"):
        assert n[key] == c[key], key
    assert n["n_a"] == o["n_a"] and n["n_b"] == o["n_b"]
    assert n["x_a"] == o["x_a"] and n["x_b"] == o["x_b"]
    assert n["n_sessions"] == o["n_sessions_a"] + o["n_sessions_b"]
    assert n["decision"] == "hold" == t["verdict"]["decision"]
    assert n["effect_user"] == pytest.approx(o["effect_primary"], abs=1e-6)
    assert n["p_user"] == pytest.approx(o["p_primary"], abs=1e-6)


def test_i4_one_notebook(built):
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


def test_i5_artifacts(built):
    nb = built["nb"]
    html = sum(1 for c in nb["cells"] for o in (c.get("outputs") or [])
               if o.get("output_type") == "display_data" and "text/html" in (o.get("data") or {}))
    png = sum(1 for c in nb["cells"] for o in (c.get("outputs") or [])
              if o.get("output_type") == "display_data" and "image/png" in (o.get("data") or {}))
    stream = sum(1 for c in nb["cells"] for o in (c.get("outputs") or [])
                 if o.get("output_type") == "stream")
    assert (html, png, stream) == (12, 1, 4)
    assert built["manifest"]["checks"] and all(v["ok"] for v in built["manifest"]["checks"].values())


def test_i6_tail_decide_rubric(built):
    text = built["rubrics"]
    heads = [ln for ln in text.split("\n") if ln.startswith("## ")]
    assert len(heads) == 5, heads
    assert heads[-1] == "## Рубрика записки владельцу «Решение по кластерному тесту: единица, стандартная ошибка, правило»"
    for sec in text.split("\n## ")[1:]:
        assert len([ln for ln in sec.split("\n") if ln.startswith("| **")]) == 4, sec[:60]
    assert "K3" not in _markdown(built["nb"])


def test_i7_preamble_typed_tools(built):
    cell = built["nb"]["cells"][4]
    text = _src(cell)
    assert _practice(cell).get("role") == "tool"
    for name in ("def format_number_p6", "def publish_p6", "def cluster_summary", "def perm_pvalue",
                 "def perm_ci_inversion", "def z_test_props", "def sample_size"):
        assert name in text, name
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    assert skel["tools"] == TOOLS
    _, seg = S.tool_segments((KIT / "kit" / "tools.py").read_text(encoding="utf-8"))
    assert seg["sample_size"].startswith("from typing import Literal")
    assert "def beta_mean" not in text and "def decide_by_plan" not in text


def test_i8_teacher_vars_not_in_student_texts(built):
    sol = list((SKEL / "solution").glob("*.py"))
    assert sol and list((SKEL / "check").glob("*.py"))
    for p in sol:
        t = p.read_text(encoding="utf-8")
        for word in ("OBS", "KEY", "truth", "reviews"):
            assert not re.search(rf"(?<![A-Za-zА-Яа-я_]){word}(?![A-Za-zА-Яа-я_])", t), (p.name, word)
    assert "truth" not in _markdown(built["student"])


def test_i9_registry_164(built):
    rows = built["numbers"]
    assert len(rows) == NUMBERS_COUNT == len({r["key"] for r in rows})
    kinds = {}
    for r in rows:
        kinds[r.get("kind")] = kinds.get(r.get("kind"), 0) + 1
    assert kinds == {"output": 145, "condition": 16, "constant": 3}, kinds
    assert len(re.findall(r"### Что получилось", _markdown(built["nb"]))) == 4
    assert _sha(built["out"] / "data" / "truth.json") == TRUTH_SHA == BASE.CANONICAL_TRUTH_SHA256


def test_i10_student(built):
    student = built["student"]
    assert len(student["cells"]) == 8
    smd = _markdown(student)
    assert "truth" not in smd
    assert not any("publish" in _src(c) for c in student["cells"])
    assert hashlib.sha256((built["out"] / "student" / "practice.ipynb").read_bytes()).hexdigest() == \
        built["manifest"]["student_sha256"]


def test_i11_nbconvert(built):
    proc = subprocess.run([sys.executable, "-m", "nbconvert", "--to", "html", "--stdout",
                           str(built["out"] / "practice.ipynb")], capture_output=True, text=True, encoding="utf-8")
    assert proc.returncode == 0, proc.stderr[-1000:]
    html = proc.stdout
    assert html.count("<table") == 17 and html.count("<img") == 1 and html.count("<details") == 4
    assert "solution/" not in html and "check/" not in html and "truth" not in html


def test_i12_manifest_and_rubrics(built):
    mf = built["manifest"]
    assert mf["notebook_sha256"] == _sha(built["out"] / "practice.ipynb") == BASE.CANONICAL_TEACHER_NB_SHA256
    assert mf["numbers_sha256"] == _sha(built["out"] / "numbers.json") == BASE.CANONICAL_NUMBERS_SHA256
    assert mf["student_sha256"] == _sha(built["out"] / "student" / "practice.ipynb") == BASE.CANONICAL_STUDENT_NB_SHA256
    rev = json.loads(REVIEW.read_text(encoding="utf-8"))
    assert rev["notebook_sha256"] == mf["notebook_sha256"]
    assert built["truth"]["case"] == "p6-cluster-ecom"
    assert BASE.CANONICAL_SEED == 8296 and BASE.SEED_FREE_START == 4257
    assert len([ln for ln in built["rubrics"].split("\n") if ln.startswith("## ")]) == 5


def test_i13_stop_phrases(built):
    md = _markdown(built["nb"])
    assert not [p for p in STOP_COMMON if p in md]
    for p in list((SKEL / "text").glob("*.md")) + list((SKEL / "rubrics").glob("*.md")):
        t = p.read_text(encoding="utf-8")
        assert not [x for x in STOP_COMMON if x in t], p.name


def test_i14_platform_stable_outputs(built):
    for step in STEPS:
        src = (SKEL / "solution" / f"{step}.py").read_text(encoding="utf-8")
        assert re.findall(r"\{[^{}]*:\.\d+[eEgGfF][^{}]*\}", src) == [], step
    assert not re.search(r"\d+\.\d{5,}", _html(built["nb"]))
    assert not re.search(r"\d+\.\d{5,}", _streams(built["nb"]))


def test_i14_canonical_outputs(built):
    n = {r["key"]: r["value"] for r in built["numbers"]}
    assert n["n_users"] == 25120 and n["n_orders"] == 2012
    assert n["decision"] == "hold" and n["ni_verdict"] == "неухудшение не доказано"


def test_i14_no_minus_zero(built):
    for r in built["numbers"]:
        assert not MINUS_ZERO.search(str(r.get("text", ""))), r["key"]
    assert not MINUS_ZERO.search(_html(built["nb"]))
    assert not MINUS_ZERO.search(_streams(built["nb"]))
    assert not MINUS_ZERO.search(_markdown(built["nb"]))


def test_p6_local_formatter(built):
    for step in STEPS:
        src = (SKEL / "solution" / f"{step}.py").read_text(encoding="utf-8")
        assert not re.search(r"(?<![\w])format_number\(", src), step
        assert not re.search(r"(?<![\w])publish\(", src), step
    pre = _src(built["nb"]["cells"][4])
    assert "def format_number_p6(" in pre and "def publish_p6(" in pre


def test_seed_free_build_matches(tmp_path):
    out = tmp_path / "seed_free"
    B.build(CASE, out=out, reviewer="tests/test_P6_teacher.py", seed=BASE.SEED_FREE_START)
    rows = json.loads((out / "numbers.json").read_text(encoding="utf-8"))
    assert len(rows) == NUMBERS_COUNT
    mf = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert mf["seed_search"]["from"] == 4257
    assert mf["seed"] >= 4257
    tr = json.loads((out / "data" / "truth.json").read_text(encoding="utf-8"))
    assert tr["seed"] == mf["seed"]
    for r in rows:
        assert not MINUS_ZERO.search(str(r.get("text", ""))), r["key"]
    nb = json.loads((out / "practice.ipynb").read_text(encoding="utf-8"))
    assert not MINUS_ZERO.search(_html(nb)) and not MINUS_ZERO.search(_streams(nb))
    assert not MINUS_ZERO.search(_markdown(nb))
