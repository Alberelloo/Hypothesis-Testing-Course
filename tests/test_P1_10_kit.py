"""P1-10-1 (kit, волна 1): преамбула П1 без строк-комментариев, без T-code (tools-doc), extra_rubrics.

I1/I3: `_preamble_tools` для П1 = шапка + типизированный блок P1-09, обе части без whole-line комментариев
(`_drop_comment_lines` по токенам tokenize); `compile()` проходит; имена `effect_estimate`, `sample_size`,
`format_number`, `var_ratio_delta`, `ratio_delta_stats`, `DECISION_TEXT` есть; легаси-функций нет; для П2 —
байт-в-байт `src[:cut].rstrip("\\n") + "\\n"`.
I2: `tools-doc`/`P1_TOOLS_DOC`/`_tools_doc_cell`/`P1_TOOLS_MODE` в ките нет; `cells[4]` — преамбула
(`jupyter.source_hidden`), `check_markdown` без исключения для fenced-блока.
I6: `extra_rubrics` — валидация и `rubrics.md` П1 (5 секций, последняя — рубрика записки).
"""
import ast
import json
import re
import shutil
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from practice_kit import build as B      # noqa: E402
from practice_kit import schema as S     # noqa: E402
from practice_kit import validate as V   # noqa: E402

KIT = ROOT / "practice-kit"
SKEL = KIT / "skeletons" / "p1-clt-delta"
CASE = "p1-clt-delta-ecom"


def _tools_src():
    return (KIT / "kit" / "tools.py").read_text(encoding="utf-8")


def _block_src():
    src = _tools_src()
    src = src[src.index(B.TOOLS_P1_05_MARKER):]
    if B.TOOLS_PF21_MARKER in src:      # PF-2-1: блок П2 ниже — не преамбула П1
        src = src[:src.index(B.TOOLS_PF21_MARKER)]
    return src


@pytest.fixture(scope="module")
def ctx():
    return B.load_inputs(B.resolve_case(CASE))


def test_preamble_block_mode_composition(ctx):
    block = B._preamble_tools(ctx)
    for name in ("effect_estimate", "sample_size", "format_number", "var_ratio_delta", "ratio_delta_stats",
                 "DECISION_TEXT"):
        assert name in block, name
    for needle in ("def effect_estimate", "def sample_size", "def var_ratio_delta",
                   "def ratio_delta_stats", "def format_number"):
        assert needle in block, needle
    for legacy in ("def z_test_props", "def ni_test", "def z_test_means", "def apply_decision_rule",
                   "def _diff_props", "def ratio_effect", "def _format_number_v1"):
        assert legacy not in block, legacy
    assert "from typing import Literal, NamedTuple, Sequence" in block
    assert "apply_decision_rule" not in block
    for line in block.split("\n"):
        assert not line.lstrip().startswith("#"), line
    compile(block, "preamble", "exec")
    # П2–П7: прежний срез sources байт-в-байт (I3)
    legacy = B.load_inputs(KIT / "cases" / "p2-checkout-ecom" / "case.toml")
    old = B._preamble_tools({"domain": legacy["domain"], "case": legacy["case"]})
    full = _tools_src()
    cut = full.index(B.TOOLS_P1_05_MARKER)
    assert old == full[:cut].rstrip("\n") + "\n"


def test_preamble_typing_and_docstrings():
    """Текст блока ниже маркера — он и есть преамбула П1."""
    tree = ast.parse(_block_src())
    funcs = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
    assert len(funcs) >= 5, [f.name for f in funcs]
    for fn in funcs:
        args = fn.args.posonlyargs + fn.args.args + fn.args.kwonlyargs
        assert all(a.annotation is not None for a in args), (fn.name, "аннотация аргумента")
        assert fn.returns is not None, (fn.name, "-> аннотация")
        doc = ast.get_docstring(fn)
        assert doc and doc.strip(), (fn.name, "докстринг")
        if len(args) >= 3:
            assert "Аргументы" in doc and "Возвращает" in doc, (fn.name, doc[:60])
    classes = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]
    assert any(c.name == "RatioStats" for c in classes)
    rs = next(c for c in classes if c.name == "RatioStats")
    fields = [n for n in rs.body if isinstance(n, ast.AnnAssign)]
    assert [f.target.id for f in fields] == ["r", "var", "n", "mean_x", "mean_y", "var_x", "var_y", "cov_xy"]
    assert all(f.annotation is not None for f in fields)


def test_exec_cell_df_result():
    pd_src = "import pandas as pd\ndf = pd.DataFrame({'a': [1, 2]})\ndf\n"
    outs = B.exec_cell({"__name__": "__main__"}, pd_src, "cell-df-allow", df_result="allow")
    assert any(o["output_type"] == "execute_result" for o in outs)
    with pytest.raises(B.BuildError) as exc:
        B.exec_cell({"__name__": "__main__"}, pd_src, "cell-df-error", df_result="error")
    assert "display" in str(exc.value) and "P1-09 I3" in str(exc.value)
    # display(df) в обоих режимах → display_data {text/html, text/plain}
    disp_src = "import pandas as pd\ndf = pd.DataFrame({'a': [1, 2]})\ndisplay(df)\n"
    for mode in ("allow", "error"):
        outs = B.exec_cell({"__name__": "__main__"}, disp_src, "cell-df-" + mode, df_result=mode)
        data = [o["data"] for o in outs if o["output_type"] == "display_data"]
        assert data and "text/html" in data[0] and "text/plain" in data[0]
        assert not any(o["output_type"] == "execute_result" for o in outs)


_ROW_RX = re.compile(r"^\|\s*\*\*(.+?)\*\*\s*\|\s*(.*?)\s*\|\s*$")


def test_rubric_table():
    text = (SKEL / "rubrics" / "estimate.md").read_text(encoding="utf-8")
    table = B._rubric_table(text, where="K1")
    lines = table.split("\n")
    assert lines[0] == "| Критерий | Что нужно было сделать |"
    assert lines[1] == "|---|---|"
    rows = [m.groups() for m in (_ROW_RX.match(l) for l in lines[2:]) if m]
    assert len(rows) == 4
    for (head, body), (needle, _label) in zip(rows, S.RUBRIC_ASPECTS):
        assert needle in head.lower(), (head, needle)
        parts = body.split("<br>")
        assert 2 <= len(parts) <= 4
        assert all(p.startswith("• ") for p in parts), body[:100]
    assert "Что не нужно" not in table and "Средне" not in table
    # нет таблицы критериев → BuildError
    with pytest.raises(B.BuildError):
        B._rubric_table("# Рубрика\n\nпросто текст без таблицы\n")


def _md_cell(source, kind=None):
    practice = {"role": "discussion"}
    if kind:
        practice["kind"] = kind
    return {"cell_type": "markdown", "id": "cell-000", "metadata": {"practice": practice}, "source": source}


def test_check_markdown_formulas():
    formula = "См. $z_{1-\\alpha/2}$, $\\bar Y^{3}$ и $\\chi^2$ — формулы."
    B.check_markdown([_md_cell(formula)], {}, [])                 # числа 1, 2, 3 — однозначные: проходят
    with pytest.raises(B.BuildError):
        B.check_markdown([_md_cell("уровень доверия 95 %")], {}, [])
    with pytest.raises(B.BuildError):
        B.check_markdown([_md_cell("граница 1.96")], {}, [])
    # P1-10 §4.2: исключения для fenced-блока больше нет — в любой markdown-ячейке число → BuildError
    fenced = "```python\nx = 10.0\n```\n"
    with pytest.raises(B.BuildError):
        B.check_markdown([_md_cell(fenced)], {}, [])
    with pytest.raises(B.BuildError):
        B.check_markdown([_md_cell(fenced, kind="tools-doc")], {}, [])


def test_drop_comment_lines():
    src = ("import x  # инлайн\n\n"
           "def f():\n"
           "    \"\"\"Док\n"
           "    # не комментарий\n"
           "    \"\"\"\n"
           "    return x\n"
           "\n\n\n\n"
           "def g():\n"
           "    return 2  # ещё инлайн\n")
    out = B._drop_comment_lines(src)
    assert "# не комментарий" in out
    assert "import x  # инлайн" in out
    assert "return 2  # ещё инлайн" in out
    assert "\n\n\n\n" not in out
    assert "return x\n\n\ndef g():" in out          # 4 пустых строки → 2 (PEP 8)
    compile(out, "dropped", "exec")
    # whole-line комментарий с отступом — уходит; строка-код остаётся
    assert "def f" in out and "def g" in out
    assert B._drop_comment_lines("# один\nx = 1\n# два\n").strip() == "x = 1"


def _norm_ast(tree):
    """Стереть аннотации и докстринги — тело publish должно совпасть с PREAMBLE_TAIL."""
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            node.returns = None
            for a in node.args.posonlyargs + node.args.args + node.args.kwonlyargs:
                a.annotation = None
            if (node.body and isinstance(node.body[0], ast.Expr)
                    and isinstance(node.body[0].value, ast.Constant)
                    and isinstance(node.body[0].value.value, str)):
                node.body = node.body[1:]
    return ast.dump(tree)


def test_preamble_tail_v4_typed():
    v4 = B.PREAMBLE_TAIL_V4
    tree = ast.parse(v4)
    fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "publish")
    args = fn.args.args
    assert [a.arg for a in args] == ["key", "value", "fmt", "kind"]
    assert all(a.annotation is not None for a in args) and fn.returns is not None
    doc = ast.get_docstring(fn)
    assert doc.startswith("Публикует число в реестр")
    assert "numbers.json" in doc
    assert _norm_ast(ast.parse(v4)) == _norm_ast(ast.parse(B.PREAMBLE_TAIL))
    # PREAMBLE_TAIL (v3) не тронут: publish без аннотаций
    old = ast.parse(B.PREAMBLE_TAIL)
    old_fn = next(n for n in ast.walk(old) if isinstance(n, ast.FunctionDef) and n.name == "publish")
    assert old_fn.returns is None


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("p1_10_kit_built") / "kit"
    B.build(CASE, out=out, reviewer="tests/test_P1_10_kit.py")
    return {"out": out, "nb": json.loads((out / "practice.ipynb").read_text(encoding="utf-8"))}


def test_no_tools_doc_preamble_hidden(built):
    """P1-10 §4.2: T-code (tools-doc) удалён; преамбула — cells[4], скрытая, без комментариев."""
    nb = built["nb"]
    cells = nb["cells"]
    assert not hasattr(B, "P1_TOOLS_DOC")
    assert not hasattr(B, "_tools_doc_cell")
    assert not hasattr(B, "P1_TOOLS_MODE")
    assert not any(((c.get("metadata") or {}).get("practice") or {}).get("kind") == "tools-doc" for c in cells)
    assert len(cells) == 51
    cell = cells[4]
    assert cell["cell_type"] == "code"
    assert cell["metadata"]["practice"]["role"] == "tool"
    assert cell["metadata"]["jupyter"]["source_hidden"] is True
    assert cell["metadata"]["tags"] == ["tool"]
    assert cells[5]["metadata"]["practice"]["id"] == "L1"
    # I1: whole-line комментарии в преамбуле — только белый список из PREAMBLE_HEAD/PREAMBLE_TAIL_V4
    src = cell["source"] if isinstance(cell["source"], str) else "".join(cell["source"])
    allowed = {ln for ln in (B.PREAMBLE_HEAD + "\n" + B.PREAMBLE_TAIL_V4).split("\n")
               if ln.lstrip().startswith("#")}
    comments = [ln for ln in src.split("\n") if ln.lstrip().startswith("#")]
    assert comments, "в преамбуле не осталось ни одной строки-комментария (белый список пуст)"
    assert set(comments) <= allowed, [ln for ln in comments if ln not in allowed][:5]
    for needle in ("P1-0", "I11", "build.py", "tests/", "инвариант", "маркер", "apply_decision_rule", "Копии"):
        assert needle not in src, needle
    compile(src, "preamble", "exec")


def _reasons(report):
    return [i.reason for i in report.errors]


def _copy(tmp_path, name="p1-clt-delta"):
    root = tmp_path / name
    shutil.copytree(SKEL, root)
    return root


def test_extra_rubrics_validation(tmp_path):
    root = _copy(tmp_path / "ok")
    assert not V.validate(root).errors

    root = _copy(tmp_path / "nofile")
    toml = root / "skeleton.toml"
    t = toml.read_text(encoding="utf-8")
    t = t.replace('extra_rubrics = ["rubrics/decide.md"]', 'extra_rubrics = ["rubrics/nope.md"]')
    toml.write_text(t, encoding="utf-8")
    assert any("файла нет" in r for r in _reasons(V.validate(root)))

    root = _copy(tmp_path / "notlist")
    toml = root / "skeleton.toml"
    t = toml.read_text(encoding="utf-8")
    t = t.replace('extra_rubrics = ["rubrics/decide.md"]', 'extra_rubrics = "rubrics/decide.md"')
    toml.write_text(t, encoding="utf-8")
    assert any("непустой список" in r for r in _reasons(V.validate(root)))

    root = _copy(tmp_path / "nokey")
    toml = root / "skeleton.toml"
    t = toml.read_text(encoding="utf-8")
    t = t.replace('\nextra_rubrics = ["rubrics/decide.md"]\n', "\n")
    toml.write_text(t, encoding="utf-8")
    assert any("файл не указан в skeleton.toml" in r for r in _reasons(V.validate(root)))


def test_rubrics_md_extra(built):
    text = (built["out"] / "rubrics.md").read_text(encoding="utf-8")
    assert text.count("## ") == 5, text.count("## ")
    heads = [ln for ln in text.split("\n") if ln.startswith("## ")]
    assert heads[-1] == "## Рубрика записки для бизнес-заказчика"
    assert len(heads) == 5
    tail = text.split("## Рубрика записки для бизнес-заказчика", 1)[1]
    assert tail.count("| **") == 4
    # PF-2-2: П2 — уже /4 с extra_rubrics; rubrics.md = рубрики шагов + рубрики без шага (как у П1)
    out2 = built["out"].parent / "p2"
    B.build("p2-checkout-ecom", out=out2, reviewer="tests/test_P1_10_kit.py")
    got = (out2 / "rubrics.md").read_text(encoding="utf-8")
    p2_dir = KIT / "skeletons" / "p2-checkout"
    skel = tomllib.loads((p2_dir / "skeleton.toml").read_text(encoding="utf-8"))
    step_of = {b["id"]: b for b in skel["block"] if "kind" in b and "step" in b}
    parts = [
        f"## {b['title']}\n\n{(p2_dir / b['step']['rubric']).read_text(encoding='utf-8').strip()}"
        for b in step_of.values()]
    for ref in skel.get("extra_rubrics", []):
        text = (p2_dir / ref).read_text(encoding="utf-8").strip()
        title = next(ln for ln in text.split("\n") if ln.startswith("# "))[2:].strip()
        parts.append(f"## {title}\n\n{text}")
    expect = "\n\n".join(parts) + "\n"
    assert got == expect
