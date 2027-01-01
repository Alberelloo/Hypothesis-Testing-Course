"""P1-09-1 (kit, волна 1): блок P1-09 в tools.py, типизированная преамбула, df_result, критерии-таблица,
исключение fenced-блока для tools-doc (F-1).

I8/I11: блок ниже маркера P1-05 (выше — байты П2–П7), каждый def типизирован и с докстрингом;
`_preamble_tools` в режиме `block` — шапка + блок P1-09; `PREAMBLE_TAIL_V4` — типизированный publish.
I2/I3: `_rubric_table` → markdown-таблица 2 колонки с `• …<br>• …`; `exec_cell(df_result=…)`;
`check_markdown`: формулы LaTeX, «95»/«1.96» — BuildError, fenced-блок — только tools-doc.
"""
import ast
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from practice_kit import build as B      # noqa: E402
from practice_kit import schema as S     # noqa: E402

KIT = ROOT / "practice-kit"
SKEL = KIT / "skeletons" / "p1-clt-delta"
CASE = "p1-clt-delta-ecom"


def _tools_src():
    return (KIT / "kit" / "tools.py").read_text(encoding="utf-8")


def _block_src():
    src = _tools_src()
    return src[src.index(B.TOOLS_P1_05_MARKER):]


@pytest.fixture(scope="module")
def ctx():
    return B.load_inputs(B.resolve_case(CASE))


def test_preamble_block_mode_composition(ctx, monkeypatch):
    assert B.P1_TOOLS_MODE == "block"           # волна 2: переключатель включён
    block = B._preamble_tools(ctx)
    for needle in ("def effect_estimate", "def sample_size", "def var_ratio_delta",
                   "def ratio_delta_stats", "def format_number"):
        assert needle in block, needle
    for legacy in ("def z_test_props", "def ni_test", "def z_test_means", "def apply_decision_rule",
                   "def _diff_props"):
        assert legacy not in block, legacy
    assert "from typing import Literal, NamedTuple, Sequence" in block
    assert "def ratio_effect" not in block       # волна 2: ratio_effect удалён (§4.7.2)
    # переходный legacy-режим остаётся: весь файл tools.py
    monkeypatch.setattr(B, "P1_TOOLS_MODE", "legacy")
    full = B._preamble_tools(ctx)
    assert "def z_test_props" in full and "def ratio_effect" not in full


def test_preamble_typing_and_docstrings():
    """Текст блока ниже маркера — он и есть преамбула П1 в режиме `block`."""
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
    fenced = "```python\nx = 10.0\n```\n"
    # F-1: fenced-блок пропускается только у ячейки tools-doc
    B.check_markdown([_md_cell(fenced, kind="tools-doc")], {}, [])
    with pytest.raises(B.BuildError):
        B.check_markdown([_md_cell(fenced)], {}, [])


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
    out = tmp_path_factory.mktemp("p1_09_kit_built") / "kit"
    B.build(CASE, out=out, reviewer="tests/test_P1_09_kit.py")
    return json.loads((out / "practice.ipynb").read_text(encoding="utf-8"))


def test_tools_doc_cell(built):
    """F-1 (§4.7.5): свёрнутая копия кода функций — тот же текст, что уходит в преамбулу."""
    assert B.P1_TOOLS_DOC is True
    ctx = B.load_inputs(B.resolve_case(CASE))
    src = B._preamble_tools(ctx)
    cell = B._tools_doc_cell(src)
    assert cell["cell_type"] == "markdown"
    assert cell["metadata"]["practice"] == {"kind": "tools-doc", "role": "tool", "id": "T-code"}
    text = cell["source"]
    assert "<details>" in text and "<summary>Инструменты каркаса: код функций (раскрыть)</summary>" in text
    m = re.search(r"```python\n(.*?)\n```", text, flags=re.S)
    assert m is not None and m.group(1).strip("\n") == src.strip("\n")
    cells = built["cells"]
    assert cells[4]["metadata"]["practice"]["kind"] == "tools-doc"
    assert cells[4]["metadata"]["practice"]["role"] == "tool"
    assert cells[4]["metadata"]["practice"]["id"] == "T-code"
    assert cells[5]["cell_type"] == "code" and cells[5]["metadata"]["tags"] == ["tool"]
    assert cells[5]["metadata"]["practice"]["role"] == "tool"
    # копия в собранной тетради (после render) равна тексту tools-части преамбулы
    m2 = re.search(r"```python\n(.*?)\n```", cells[4]["source"], flags=re.S)
    assert m2 is not None and m2.group(1).strip("\n") == src.strip("\n")
