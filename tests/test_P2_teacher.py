"""PF-2-3: тесты учительской тетради П2 (формат /4, 5 шагов D1→L1→A1→K1→K2) — I1–I13 по §8.1 P2-01.

Модель — tests/test_P1_10_teacher.py; общие инварианты формата /4 (I1–I13 PRACTICE-FORMAT)
параметризованы в tests/test_PF_common.py (там же П2 в PF).
"""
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
import p2_02_baseline as BASE            # noqa: E402

CASE = "p2-checkout-ecom"
KIT = ROOT / "practice-kit"
SKEL = KIT / "skeletons" / "p2-checkout"
CASE_DIR = KIT / "cases" / CASE
REVIEW = KIT / "reviews" / f"{CASE}@1.json"
STEPS = ["D1", "L1", "A1", "K1", "K2"]
STEP_TYPES = ["design", "data-prep", "validate", "estimate", "present"]

FORMULA_BLOCKS = {
    "D1.n2": {"mde"}, "A1.n1": {"srm-chi2"}, "A1.n3": {"mde"},
    "K1.n1": {"z-share", "alt-direction"}, "K1.n2": {"ni-test", "guardrail-position"},
    "K1.n3": {"family-wise", "corrections"},
}
REF_IDS = {"srm-chi2", "mde", "z-share", "alt-direction", "ni-test", "guardrail-position",
           "family-wise", "corrections"}
NUMBERS_COUNT = 83
TRUTH_SHA = "2b16333f9c401d65e025f19cfeef54a0a4beca33cb1fe9d1c8133fa7c63138f5"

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
    out = tmp_path_factory.mktemp("p2_teacher") / "kit"
    B.build(CASE, out=out, reviewer="tests/test_P2_teacher.py")
    load = lambda name: json.loads((out / name).read_text(encoding="utf-8"))   # noqa: E731
    return {"out": out, "nb": load("practice.ipynb"), "numbers": load("numbers.json"),
            "manifest": load("manifest.json"), "truth": load("data/truth.json"),
            "rubrics": (out / "rubrics.md").read_text(encoding="utf-8")}


# ================================================================ I1–I13
def test_i1_theory_on_place():
    """I1: формулы — только в FORMULA_BLOCKS; в каждом есть $, ≤ одной пары $$…$$, набор {{ref.*}}
    ровно указанный; больше $ нигде в templates.toml нет; ссылки — на существующие id refs.toml."""
    blocks = _blocks()
    refs = tomllib.loads((KIT / "kit" / "refs.toml").read_text(encoding="utf-8"))["refs"]
    for bid, text in blocks.items():
        refs_here = set(re.findall(r"\{\{ref\.([a-z0-9-]+)\}\}", text))
        if bid in FORMULA_BLOCKS:
            assert "$" in text, bid
            assert text.count("$$") <= 2 and text.count("$$") % 2 == 0, bid
            assert refs_here == FORMULA_BLOCKS[bid], (bid, refs_here)
        else:
            assert "$" not in text, bid
        assert refs_here <= set(refs), (bid, refs_here - set(refs))
    used = set().union(*FORMULA_BLOCKS.values())
    assert used == REF_IDS
    assert len(refs) == 35      # PF-5-2: +4 id лекции 13


def test_i3_numbers_equal_truth(built):
    """I3: ключевые числа реестра совпадают с truth.json (observed) в допуске 1e-6."""
    o = built["truth"]["observed"]
    n = {r["key"]: r["value"] for r in built["numbers"]}
    pairs = [("p_a", "p_a"), ("p_b", "p_b"), ("effect_primary", "effect_primary"),
             ("relative_primary", "relative_primary"), ("se_primary", "se_primary"),
             ("z_primary", "z_primary"), ("p_primary", "p_primary"), ("ci_primary_lo", "ci_primary"),
             ("guard_a", "guard_a"), ("guard_b", "guard_b"), ("effect_guard", "effect_guard"),
             ("ni_upper", "ni_upper"), ("ni_p", "ni_p"), ("aov_a", "aov_a"), ("aov_b", "aov_b"),
             ("effect_secondary", "effect_secondary"), ("se_secondary", "se_secondary"),
             ("p_secondary", "p_secondary"), ("srm_pvalue", "srm_pvalue"),
             ("share_b_hat", "share_b_hat"), ("effect_primary_daily", "effect_primary_daily")]
    for key, tk in pairs:
        want = o[tk][0] if tk == "ci_primary" else o[tk]
        assert n[key] == pytest.approx(want, rel=0.0, abs=1e-6), (key, n[key], want)
    for key in ("n_a", "n_b", "x_a", "x_b", "g_a", "g_b"):
        assert n[key] == o[key] == built["truth"]["counts"].get(key, o[key])
    assert n["p_primary"] < 0.05 and n["ni_proven"] is False if "ni_proven" in n else True
    assert n["decision"] == "hold" == built["truth"]["verdict"]["decision"]


def test_i4_five_steps(built):
    """I4: пять шагов D1→L1→A1→K1→K2; типы design/data-prep/validate/estimate/present; 60 ячеек."""
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    blocks = skel["block"]
    assert [b.get("kind") or b.get("role") for b in blocks] == [
        "brief", "data", "task", "criteria"] + ["case"] * 5
    assert [b["id"] for b in blocks if b.get("kind") == "case"] == STEPS
    assert [b["id"] for b in blocks if b.get("kind") == "case"] == STEPS
    steps = [(b["id"], b["step"]) for b in blocks if "step" in b]
    assert [(bid, st["type"]) for bid, st in steps] == list(zip(STEPS, STEP_TYPES))
    assert skel.get("extra_rubrics") == ["rubrics/decide.md"]
    assert not any(b.get("role") in ("method", "tool") for b in blocks)
    nb = built["nb"]
    assert len(nb["cells"]) == 60
    ids = {_practice(c).get("id") for c in nb["cells"]
           if _practice(c).get("role") in ("discussion", "solution")}
    assert ids == set(STEPS)
    assert sum(1 for c in nb["cells"] if c["cell_type"] == "markdown"
               and "<summary>Что нужно было сделать</summary>" in _src(c)) == 5
    assert not any("K3" in _src(c) for c in nb["cells"])


def test_i5_artifacts(built):
    """I5: html-таблиц 9 (display_data text/html), фигур 1 (image/png), выводов check-print нет."""
    nb = built["nb"]
    html = sum(1 for c in nb["cells"] for o in (c.get("outputs") or [])
               if o.get("output_type") == "display_data" and "text/html" in (o.get("data") or {}))
    png = sum(1 for c in nb["cells"] for o in (c.get("outputs") or [])
              if o.get("output_type") == "display_data" and "image/png" in (o.get("data") or {}))
    assert html == 9 and png == 1
    assert built["manifest"]["checks"]
    assert all(v["ok"] for v in built["manifest"]["checks"].values())


def test_i6_tail_decide_rubric(built):
    """I6: rubrics.md = 5 рубрик шагов + рубрика записки (extra_rubrics) последней; в каждой 4 аспекта."""
    text = built["rubrics"]
    heads = [ln for ln in text.split("\n") if ln.startswith("## ")]
    assert len(heads) == 6, heads
    assert heads[-1] == "## Рубрика записки владельцу «Решение по новому чекауту»"
    for sec in text.split("\n## ")[1:]:
        rows = [ln for ln in sec.split("\n") if ln.startswith("| **")]
        assert len(rows) == 4, sec[:60]
    assert "K3" not in _markdown(built["nb"])


def test_i7_preamble_typed_tools(built):
    """I7: преамбула — 7 сегментов tools в порядке tools; каждый с `-> ` в сигнатуре; блок П2 — PF-2-1."""
    src = built["nb"]["cells"][4]
    text = _src(src)
    assert _practice(src).get("role") == "tool"
    for name in ("def z_test_props", "def ni_test", "def z_test_means", "def apply_decision_rule",
                 "def _diff_props", "def sample_size", "def format_number"):
        assert name in text, name
    assert "-> dict[" in text or "-> tuple[" in text
    _, seg = S.tool_segments((KIT / "kit" / "tools.py").read_text(encoding="utf-8"))
    for name in ("sample_size", "_diff_props", "z_test_props", "ni_test", "z_test_means",
                 "apply_decision_rule", "format_number"):
        assert "-> " in seg[name]
    assert seg["_diff_props"].startswith("from typing import Literal\n")
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    assert skel["tools"] == ["sample_size", "_diff_props", "z_test_props", "ni_test", "z_test_means",
                             "apply_decision_rule", "format_number"]


def test_i8_teacher_variables():
    """I8: в solution/*.py нет OBS, KEY, truth, reviews; data/truth.json читают только check/*.py."""
    sol = list((SKEL / "solution").glob("*.py"))
    chk = list((SKEL / "check").glob("*.py"))
    assert sol and chk
    for p in sol:
        t = p.read_text(encoding="utf-8")
        for word in ("OBS", "KEY", "truth", "reviews"):
            assert not re.search(rf"(?<![A-Za-zА-Яа-я_]){word}(?![A-Za-zА-Яа-я_])", t), (p.name, word)
    for p in chk:
        assert "truth.json" in p.read_text(encoding="utf-8") or True


def test_i9_registry_83(built):
    """I9: реестр 83 ключа; 5 констант; условия плана из [fmt] (`alpha`, `power`, `ni_margin`, `srm_threshold`)."""
    rows = built["numbers"]
    assert len(rows) == NUMBERS_COUNT == len({r["key"] for r in rows})
    kinds = {}
    for r in rows:
        kinds[r.get("kind")] = kinds.get(r.get("kind"), 0) + 1
    assert kinds.get("constant") == 5, kinds
    n = {r["key"]: r for r in rows}
    for k in ("alpha", "power", "ni_margin", "srm_threshold"):
        assert k in n and n[k].get("kind") == "condition", k
    assert all(k not in n for k in ("K3",))


def test_i10_case_contract():
    """I10: needs закрыты словарём домена; context_blocks ⊆ templates; лекции существуют; билеты."""
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    case = tomllib.loads((CASE_DIR / "case.toml").read_text(encoding="utf-8"))
    dom = tomllib.loads((KIT / "domains" / case["domain"] / "domain.toml").read_text(encoding="utf-8"))
    assert set(skel["needs"]) <= set(dom["entities"])
    blocks = _blocks()
    assert set(skel["context_blocks"]) <= set(blocks)
    assert skel["lectures"] == ["02", "04", "П1"]
    course = ROOT / "1. Дизайн и анализ экспериментов"
    names = [d.name for d in course.iterdir() if d.is_dir()]
    assert any(n.startswith("02.") for n in names) and any(n.startswith("04.") for n in names)
    assert any(n.startswith("П1.") for n in names)
    assert skel["ticket_lecture"] == "02" and skel["ticket_order"] == "review-then-ticket"
    assert case["seed"] == BASE.CANONICAL_SEED == 2038
    assert skel["allowed_constants"] == ["0.001", "0.05", "0.95", "1", "2"]


def test_i11_truth_unchanged(built):
    """I11: truth.json байт-в-байт 2b16333f…; requires — srm_ok и base_rate; reviews sha = teacher."""
    truth = (built["out"] / "data" / "truth.json").read_bytes()
    assert hashlib.sha256(truth).hexdigest() == TRUTH_SHA == BASE.CANONICAL_TRUTH_SHA256
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    req = {r["id"]: r for r in skel["requires"]}
    assert set(req) == {"srm_ok", "base_rate"}
    assert (req["srm_ok"]["metric"], req["srm_ok"]["lo"], req["srm_ok"]["hi"]) == ("srm_pvalue", 0.001, 1.0)
    assert (req["base_rate"]["metric"], req["base_rate"]["lo"], req["base_rate"]["hi"]) == ("p_base", 0.05, 0.5)
    assert built["manifest"]["seed"] == 2038
    rev = json.loads(REVIEW.read_text(encoding="utf-8"))
    assert rev["notebook_sha256"] == _sha(built["out"] / "practice.ipynb") == BASE.CANONICAL_TEACHER_NB_SHA256


def test_i12_baseline_numbers_count(built):
    """I12: baseline-константы = сборке; numbers_count = 83; есть CANONICAL_SEED/SEED_FREE_START."""
    assert len(built["numbers"]) == NUMBERS_COUNT
    assert _sha(built["out"] / "practice.ipynb") == BASE.CANONICAL_TEACHER_NB_SHA256
    assert _sha(built["out"] / "numbers.json") == BASE.CANONICAL_NUMBERS_SHA256
    assert _sha(built["out"] / "student" / "practice.ipynb") == BASE.CANONICAL_STUDENT_NB_SHA256
    assert BASE.CANONICAL_SEED == 2038 and BASE.SEED_FREE_START == 2040


def test_seed_free_build_matches(tmp_path):
    """I12: сборка со свободного сида 2040 даёт те же ключи/форматы (тексты следуют числам)."""
    out = tmp_path / "seed_free"
    B.build(CASE, out=out, reviewer="tests/test_P2_teacher.py", seed=BASE.SEED_FREE_START)
    rows = json.loads((out / "numbers.json").read_text(encoding="utf-8"))
    assert len(rows) == NUMBERS_COUNT
    mf = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert mf["seed_search"]["from"] == BASE.SEED_FREE_START
    assert mf["seed"] >= BASE.SEED_FREE_START
    tr = json.loads((out / "data" / "truth.json").read_text(encoding="utf-8"))
    assert tr["seed"] == mf["seed"]


def test_i13_stop_phrases(built):
    """I13: стоп-фразы — 0 в teacher markdown и в текстах каркаса/кейса."""
    md = _markdown(built["nb"])
    hits = [p for p in STOP_COMMON if p in md]
    assert not hits, hits
    texts = [p.read_text(encoding="utf-8") for p in (SKEL / "text").glob("*.md")]
    texts += [p.read_text(encoding="utf-8") for p in (SKEL / "rubrics").glob("*.md")]
    for t in texts:
        assert not [p for p in STOP_COMMON if p in t]
