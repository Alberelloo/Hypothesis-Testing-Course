"""PF-00: тест кита — tools по каркасу, таблица refs, compose /4 (I1–I6, K1–K11)."""
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from practice_kit import build as B      # noqa: E402
from practice_kit import schema as S     # noqa: E402
from practice_kit import validate as V   # noqa: E402
from practice_kit import refs as R       # noqa: E402
from practice_kit import enrich as E     # noqa: E402

KIT = ROOT / "practice-kit"
SKEL = KIT / "skeletons" / "p1-clt-delta"

TOOL_NAMES = ("sample_size", "_diff_props", "z_test_props", "ni_test", "z_test_means",
              "apply_decision_rule", "format_number", "var_ratio_delta", "RatioStats",
              "ratio_delta_stats", "effect_estimate", "power_at_volume", "psi_balance",
              "apply_decision_rule_payback", "gst_boundaries", "msprt_log_lambda", "msprt_radius",
              "always_valid_p", "apply_decision_rule_sequential",
              "beta_mean", "beta_sd", "beta_log_pdf", "beta_pdf", "_beta_cf", "beta_ix", "beta_cdf",
              "beta_sf", "beta_quantile", "beta_interval", "p_gt_sum", "expected_loss_sum", "simpson",
              "posterior_grid", "p_gt_quad", "expected_loss_quad", "mc_samples", "mcse_proportion",
              "mcse_mean", "loss_below_threshold", "decide_by_plan", "format_number_p6", "publish_p6",
              "cluster_summary", "icc_anova", "design_effect", "_ib_cf", "_ib_ix", "t_sf", "t_quantile",
              "cr1_diff", "mde_at_counts", "perm_pvalue", "perm_ci_inversion")


def _reasons(report):
    return [i.reason for i in report.errors]


def _copy(tmp_path, name="p1-clt-delta"):
    root = tmp_path / name
    shutil.copytree(SKEL, root)
    return root


def test_tool_segments_layout():
    src = S.TOOLS_PATH.read_text(encoding="utf-8")
    assert b"\r\n" not in S.TOOLS_PATH.read_bytes()
    head, seg = S.tool_segments(src)
    assert head == "\n".join(src.split("\n")[:9]) + "\n"
    assert S.tool_names() == TOOL_NAMES
    assert seg["sample_size"].startswith("from typing import Literal")
    assert "-> int:" in seg["sample_size"]
    assert seg["format_number"].startswith("def format_number(value: float | int | str")
    assert seg["RatioStats"].startswith("class RatioStats")
    assert seg["apply_decision_rule"].startswith("def apply_decision_rule")
    assert seg["z_test_props"].startswith("def z_test_props")
    for name, text in seg.items():
        assert text.endswith("\n") and text[0] != "\n" and not text.startswith("#"), name
    with pytest.raises(S.build_error()):
        S.tool_segments("x = 1\n")


def test_p1_tools_equal_legacy():
    ctx = B.load_inputs(B.resolve_case("p1-clt-delta-ecom"))
    legacy = B._preamble_tools(ctx)
    new = B._preamble_tools(ctx, ctx["skel"]["tools"])
    assert legacy.strip("\n") == new.strip("\n")
    assert new.endswith(")\n") and legacy.endswith(")\n\n")
    ctx2 = B.load_inputs(B.resolve_case("p2-checkout-ecom"))
    full = (KIT / "kit" / "tools.py").read_text(encoding="utf-8")
    cut = full.index(B.TOOLS_P1_05_MARKER)
    assert B._preamble_tools(ctx2) == full[:cut].rstrip("\n") + "\n"


def test_preamble_unknown_tool():
    ctx = B.load_inputs(B.resolve_case("p1-clt-delta-ecom"))
    with pytest.raises(B.BuildError) as exc:
        B._preamble_tools(ctx, ["sample_size", "nope"])
    assert "nope" in str(exc.value)


_TOOLS_LINE = ('tools = ["sample_size", "var_ratio_delta", "RatioStats", "ratio_delta_stats", '
               '"effect_estimate", "format_number"]')


def _set_line(root, new):
    toml = root / "skeleton.toml"
    t = toml.read_text(encoding="utf-8")
    assert t.count(_TOOLS_LINE) == 1
    toml.write_text(t.replace(_TOOLS_LINE, new), encoding="utf-8")


def test_tools_validation(tmp_path):
    root = _copy(tmp_path / "ok")
    assert V.validate(root).errors == []

    root = _copy(tmp_path / "missing")
    toml = root / "skeleton.toml"
    t = toml.read_text(encoding="utf-8")
    assert t.count(_TOOLS_LINE + "\n") == 1
    toml.write_text(t.replace(_TOOLS_LINE + "\n", ""), encoding="utf-8")
    assert any("tools — для /4 обязателен" in r for r in _reasons(V.validate(root)))

    root = _copy(tmp_path / "notlist")
    _set_line(root, 'tools = "sample_size"')
    assert any("tools — для /4 обязателен" in r for r in _reasons(V.validate(root)))

    root = _copy(tmp_path / "unknown")
    _set_line(root, _TOOLS_LINE[:-1] + ', "nope"]')
    assert any("не определено в kit/tools.py" in r for r in _reasons(V.validate(root)))

    root = _copy(tmp_path / "order")
    _set_line(root, 'tools = ["var_ratio_delta", "sample_size", "RatioStats", "ratio_delta_stats", '
                    '"effect_estimate", "format_number"]')
    assert any("порядок обязан совпадать" in r for r in _reasons(V.validate(root)))

    root = _copy(tmp_path / "dup")
    _set_line(root, 'tools = ["sample_size", "sample_size", "var_ratio_delta", "RatioStats", '
                    '"ratio_delta_stats", "effect_estimate", "format_number"]')
    assert any("tools — для /4 обязателен" in r for r in _reasons(V.validate(root)))

    root = tmp_path / "p2"
    shutil.copytree(KIT / "skeletons" / "p2-checkout", root)
    toml = root / "skeleton.toml"
    toml.write_text(toml.read_text(encoding="utf-8") + '\ntools = ["sample_size"]\n', encoding="utf-8")
    assert any("tools" in r for r in _reasons(V.validate(root)))


P1_REFS = {
    "delta-example": ("02", "Сквозной пример: отношение двух средних — шаги 1–4"),
    "ni-test": ("02", "Non-inferiority Tests (тест не меньшей эффективности)"),
    "mde": ("02", "MDE & sample size calculation"),
    "srm-chi2": ("02", "$\\chi^2$-тест"),
    "z-share": ("02", "$z$-тест"),
    "alt-direction": ("02", "Направленность альтернативной гипотезы"),
}


def test_refs_table_complete():
    refs = R.load_refs()
    assert len(refs) == 35      # PF-5-2: +4 id лекции 13
    assert {k: (refs[k]["lecture"], refs[k]["heading"]) for k in P1_REFS} == P1_REFS
    for rid in refs:
        assert R.re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", rid), rid
    for rid, item in refs.items():
        assert R.check_heading(item["lecture"], item["heading"]) == item["heading"], rid
    assert {r["lecture"] for r in refs.values()} == {"02", "04", "05", "06", "07", "08", "09", "12", "13"}


def test_refs_bad_id_rejected(tmp_path):
    text = (KIT / "kit" / "refs.toml").read_text(encoding="utf-8")
    assert text.count("[refs.pipeline]") == 1
    path = tmp_path / "refs.toml"
    path.write_text(text.replace("[refs.pipeline]", "[refs.Bad_Id]"), encoding="utf-8")
    with pytest.raises(S.build_error()) as exc:
        R.load_refs(path)
    assert "id из латиницы" in str(exc.value)


def test_compose_v4_blocks():
    inp = B.load_inputs(B.resolve_case("p1-clt-delta-ecom"))
    blocks = E.template_blocks(inp)
    assert set(blocks) == set(inp["skel"]["context_blocks"])
    assert not any(b.endswith(".task") for b in blocks)
    n_keys = {k for ks in B.declared_numbers(inp["skel_dir"]).values() for k in ks} | set(inp["domain"]["fmt"])
    args = (n_keys, [float(x) for x in inp["skel"]["allowed_constants"]], inp["skel"]["context_blocks"],
            set(inp["case"]["context"]), inp["domain"]["entities"])
    E.validate_blocks(blocks, *args)
    with pytest.raises(B.BuildError) as exc:
        E.validate_blocks({**blocks, "L1.task": "x"}, *args)
    assert "не совпадают с context_blocks" in str(exc.value)
