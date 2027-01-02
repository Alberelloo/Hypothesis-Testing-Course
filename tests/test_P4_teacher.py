"""PF-4-3: тесты учительской тетради П4 (формат /4, 5 шагов L1→D1→A1→K1→K2) — I1–I13 по §8.1 P4-01.

Модель — tests/test_P3_teacher.py; общие инварианты формата /4 параметризованы в tests/test_PF_common.py.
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
import p4_02_baseline as BASE            # noqa: E402

CASE = "p4-sequential-ecom"
KIT = ROOT / "practice-kit"
SKEL = KIT / "skeletons" / "p4-sequential"
CASE_DIR = KIT / "cases" / CASE
REVIEW = KIT / "reviews" / f"{CASE}@1.json"
STEPS = ["L1", "D1", "A1", "K1", "K2"]
STEP_TYPES = ["data-prep", "design", "validate", "estimate", "present"]
TOOLS = ["sample_size", "_diff_props", "z_test_props", "ni_test", "z_test_means", "apply_decision_rule",
         "format_number", "gst_boundaries", "msprt_log_lambda", "msprt_radius", "always_valid_p",
         "apply_decision_rule_sequential"]
FORMULA_BLOCKS = {
    "D1.n2": {"gst"}, "D1.n3": {"design-analysis"}, "D1.n5": {"msprt"},
    "A1.n1": {"srm-chi2"}, "A1.n3": {"peeking"},
}
REF_IDS = {"gst", "design-analysis", "msprt", "srm-chi2", "peeking", "unit-randomization",
           "after-stop", "guardrail-position", "ni-test", "practice-power", "graphical-recipes"}
NUMBERS_COUNT = 188
TRUTH_SHA = "7064dacf2b132caff9bad740eab9c4bc6afae853662edfa7fd57f310fde1f634"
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
    out = tmp_path_factory.mktemp("p4_teacher") / "kit"
    B.build(CASE, out=out, reviewer="tests/test_P4_teacher.py")
    load = lambda name: json.loads((out / name).read_text(encoding="utf-8"))   # noqa: E731
    return {"out": out, "nb": load("practice.ipynb"), "numbers": load("numbers.json"),
            "manifest": load("manifest.json"), "truth": load("data/truth.json"),
            "rubrics": (out / "rubrics.md").read_text(encoding="utf-8")}


def test_i1_theory_on_place():
    """I1: формулы — только в FORMULA_BLOCKS (5 блоков), ≤ одна пара $$; 11 ref id, все в refs.toml."""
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
    assert len(refs) == 35 and len(used) == 11      # PF-5-2: +4 id лекции 13


def test_i3_numbers_equal_truth(built):
    """I3: ключи пересечения numbers ↔ truth равны; counts точно; вердикт truth совпадает с numbers."""
    t = built["truth"]
    o, c = t["observed"], t["counts"]
    n = {r["key"]: r["value"] for r in built["numbers"]}
    for key in ("n_a", "n_b", "share_b_hat", "srm_pvalue"):
        assert n[key] == pytest.approx(o[key], rel=0.0, abs=1e-6), key
    for key in ("rows_raw", "dup_rows", "rows_after_dups", "users_excluded", "both_rows",
                "rows_clean", "mismatch_rows", "n_a", "n_b"):
        assert n[key] == c[key], key
    assert n["n_orders_raw"] == c["n_orders"] == 14135      # truth.counts.n_orders — до исключения
    assert n["n_a"] + n["n_b"] == n["n_users"] == 167920
    assert n["decision"] == "rollout" == t["verdict"]["decision"]
    assert t["verdict"]["ni_proven"] is True and t["verdict"]["guard_harm_detected"] is False
    assert n["stop_day"] == 10 and n["p_always_stop"] > n["alpha"]


def test_i4_five_steps(built):
    """I4: 5 шагов L1→D1→A1→K1→K2; 70 ячеек (44 markdown, 26 code); 5 критериальных details."""
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    blocks = skel["block"]
    assert [b.get("kind") or b.get("role") for b in blocks] == ["brief", "data", "task", "criteria"] + ["case"] * 5
    assert [b["id"] for b in blocks if b.get("kind") == "case"] == STEPS
    steps = [(b["id"], b["step"]) for b in blocks if "step" in b]
    assert [(bid, st["type"]) for bid, st in steps] == list(zip(STEPS, STEP_TYPES))
    assert skel.get("extra_rubrics") == ["rubrics/decide.md"]
    nb = built["nb"]
    assert len(nb["cells"]) == 70
    assert sum(1 for c in nb["cells"] if c["cell_type"] == "markdown") == 44
    assert sum(1 for c in nb["cells"] if c["cell_type"] == "code") == 26
    ids = {_practice(c).get("id") for c in nb["cells"]
           if _practice(c).get("role") in ("discussion", "solution")}
    assert ids == set(STEPS)
    assert sum(1 for c in nb["cells"] if c["cell_type"] == "markdown"
               and "<summary>Что нужно было сделать</summary>" in _src(c)) == 5


def test_i5_artifacts(built):
    """I5: 19 display_data html-таблиц, 1 фигура (image/png), checks ok."""
    nb = built["nb"]
    html = sum(1 for c in nb["cells"] for o in (c.get("outputs") or [])
               if o.get("output_type") == "display_data" and "text/html" in (o.get("data") or {}))
    png = sum(1 for c in nb["cells"] for o in (c.get("outputs") or [])
              if o.get("output_type") == "display_data" and "image/png" in (o.get("data") or {}))
    assert html == 19 and png == 1
    assert built["manifest"]["checks"] and all(v["ok"] for v in built["manifest"]["checks"].values())
    assert sum(_src(c).count("<details") for c in nb["cells"] if c["cell_type"] == "markdown") == 5


def test_i6_tail_decide_rubric(built):
    """I6: rubrics.md = 5 рубрик шагов + рубрика записки последней; 4 аспекта в каждой; K3 нет."""
    text = built["rubrics"]
    heads = [ln for ln in text.split("\n") if ln.startswith("## ")]
    assert len(heads) == 6, heads
    assert heads[-1] == "## Рубрика записки владельцу «Решение по последовательному тесту рекомендаций»"
    for sec in text.split("\n## ")[1:]:
        assert len([ln for ln in sec.split("\n") if ln.startswith("| **")]) == 4, sec[:60]
    assert "K3" not in _markdown(built["nb"])


def test_i7_preamble_typed_tools(built):
    """I7: преамбула — 12 сегментов tools; gst_boundaries с Literal, Sequence; PF-4-1 — последний блок."""
    cell = built["nb"]["cells"][4]
    text = _src(cell)
    assert _practice(cell).get("role") == "tool"
    for name in ("def z_test_props", "def ni_test", "def z_test_means", "def apply_decision_rule",
                 "def _diff_props", "def sample_size", "def format_number", "def gst_boundaries",
                 "def msprt_log_lambda", "def msprt_radius", "def always_valid_p",
                 "def apply_decision_rule_sequential"):
        assert name in text, name
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    assert skel["tools"] == TOOLS
    _, seg = S.tool_segments((KIT / "kit" / "tools.py").read_text(encoding="utf-8"))
    assert seg["gst_boundaries"].startswith("from typing import Literal, Sequence\n")
    assert seg["apply_decision_rule_payback"].startswith("from typing import Literal\n")
    assert set(TOOLS) <= set(S.tool_names())


def test_i8_teacher_variables():
    """I8: в solution/*.py нет OBS, KEY, truth, reviews."""
    sol = list((SKEL / "solution").glob("*.py"))
    assert sol and list((SKEL / "check").glob("*.py"))
    for p in sol:
        t = p.read_text(encoding="utf-8")
        for word in ("OBS", "KEY", "truth", "reviews"):
            assert not re.search(rf"(?<![A-Za-zА-Яа-я_]){word}(?![A-Za-zА-Яа-я_])", t), (p.name, word)


def test_i9_registry_188(built):
    """I9: 188 ключей; output 171, condition 11, constant 6."""
    rows = built["numbers"]
    assert len(rows) == NUMBERS_COUNT == len({r["key"] for r in rows})
    kinds = {}
    for r in rows:
        kinds[r.get("kind")] = kinds.get(r.get("kind"), 0) + 1
    assert kinds == {"output": 171, "condition": 11, "constant": 6}, kinds
    n = {r["key"]: r for r in rows}
    for k in ("alpha", "power", "ni_margin", "srm_threshold"):
        assert k in n and n[k].get("kind") == "condition", k


def test_i10_case_contract():
    """I10: needs ⊆ domain; context_blocks ⊆ templates; lectures 04/07/09/П2; tickets ↔ лекция 09."""
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    case = tomllib.loads((CASE_DIR / "case.toml").read_text(encoding="utf-8"))
    dom = tomllib.loads((KIT / "domains" / case["domain"] / "domain.toml").read_text(encoding="utf-8"))
    assert set(skel["needs"]) <= set(dom["entities"])
    assert set(skel["context_blocks"]) <= set(_blocks())
    assert skel["lectures"] == ["04", "07", "09", "П2"]
    course = ROOT / "1. Дизайн и анализ экспериментов"
    names = [d.name for d in course.iterdir() if d.is_dir()]
    for lit in ("04.", "07.", "09."):
        assert any(n.startswith(lit) for n in names), lit
    assert skel["ticket_lecture"] == "09" and skel["ticket_order"] == "ticket-then-review"
    tk = tomllib.loads((SKEL / "tickets.toml").read_text(encoding="utf-8"))
    assert tk["lecture"] == "09" and tk["practice"] == "p4-sequential"
    assert len(tk["topics"]) == 11 and len(tk["ticket"]) == 30
    assert [c["id"] for c in tk["ticket"]] == [f"p4-{i:02d}" for i in range(1, 31)]
    assert case["seed"] == 7300


def test_i11_truth_unchanged(built):
    """I11: truth sha 7064dacf…f634; requires 4 (srm_ok, base_rate, guard_rate, effect_large); reviews sha."""
    truth = (built["out"] / "data" / "truth.json").read_bytes()
    assert hashlib.sha256(truth).hexdigest() == TRUTH_SHA == BASE.CANONICAL_TRUTH_SHA256
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    req = {r["id"]: r for r in skel["requires"]}
    assert list(req) == ["srm_ok", "base_rate", "guard_rate", "effect_large"]
    assert (req["effect_large"]["metric"], req["effect_large"]["lo"], req["effect_large"]["hi"]) == ("z_primary", 4.0, 30.0)
    assert built["manifest"]["seed"] == 7300
    rev = json.loads(REVIEW.read_text(encoding="utf-8"))
    assert rev["notebook_sha256"] == _sha(built["out"] / "practice.ipynb") == BASE.CANONICAL_TEACHER_NB_SHA256


def test_i12_baseline_numbers_count(built):
    """I12: baseline = сборке; 188 ключей; CANONICAL_SEED 7300, SEED_FREE_START 7301."""
    assert len(built["numbers"]) == NUMBERS_COUNT
    assert _sha(built["out"] / "practice.ipynb") == BASE.CANONICAL_TEACHER_NB_SHA256
    assert _sha(built["out"] / "numbers.json") == BASE.CANONICAL_NUMBERS_SHA256
    assert _sha(built["out"] / "student" / "practice.ipynb") == BASE.CANONICAL_STUDENT_NB_SHA256
    assert BASE.CANONICAL_SEED == 7300 and BASE.SEED_FREE_START == 7301


def test_seed_free_build_matches(tmp_path):
    """I12: сборка со старта 7301 — seed_search.from=7301, принятый сид 7303; ключей 188."""
    out = tmp_path / "seed_free"
    B.build(CASE, out=out, reviewer="tests/test_P4_teacher.py", seed=BASE.SEED_FREE_START)
    rows = json.loads((out / "numbers.json").read_text(encoding="utf-8"))
    assert len(rows) == NUMBERS_COUNT
    mf = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert mf["seed_search"]["from"] == 7301
    assert mf["seed"] == BASE.SEED_FREE_ACCEPTED == 7303
    tr = json.loads((out / "data" / "truth.json").read_text(encoding="utf-8"))
    assert tr["seed"] == 7303


def test_i13_stop_phrases(built):
    """I13: стоп-фразы — 0 в teacher markdown и в текстах каркаса."""
    md = _markdown(built["nb"])
    assert not [p for p in STOP_COMMON if p in md]
    for p in list((SKEL / "text").glob("*.md")) + list((SKEL / "rubrics").glob("*.md")):
        t = p.read_text(encoding="utf-8")
        assert not [x for x in STOP_COMMON if x in t], p.name
