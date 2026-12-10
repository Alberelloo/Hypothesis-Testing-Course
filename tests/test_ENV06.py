"""Тесты ENV-06a (M1a-fix-2): группы кода, оглавление, прогресс-бары, подсветка,
таблицы/вывод, решения, тема графиков, reveal. Спека specs/ENV-06.md.

Только stdlib + pytest + фикстура built_site; браузер и Node не запускаются.
env/build.py загружается importlib из ROOT/env/build.py; ноутбук — json.loads.
"""
import importlib.util
import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from exec_helpers import ROOT, build_site


def _load_env_build():
    spec = importlib.util.spec_from_file_location("env_build", str(ROOT / "env" / "build.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


env = _load_env_build()


def _env_dir(site):
    return site.out / "env"


def _all_lessons(site):
    return json.loads((_env_dir(site) / "manifest.json").read_text(encoding="utf-8"))["lessons"]


def _nb(lesson):
    return json.loads((ROOT / lesson["folder"] / lesson["notebook"]["name"]).read_text(encoding="utf-8"))


def _sha256(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def _src(*parts):
    return (ROOT.joinpath(*parts)).read_text(encoding="utf-8")


def _md(src, **meta):
    return {"cell_type": "markdown", "source": src.splitlines(True) or [src], "metadata": meta, "id": "x"}


def _code(src, **meta):
    cell = {"cell_type": "code", "source": src.splitlines(True) or [src], "metadata": meta, "id": "c"}
    cell.setdefault("outputs", [])
    return cell


# ---------------------------------------------------------------- ENV-16 (группы)

def test_ENV16_groups_consistent(built_site):
    env_dir = _env_dir(built_site)
    manifest = json.loads((env_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["schema_version"] == 2
    total_groups = 0
    total_cells = 0
    for l in _all_lessons(built_site):
        data = json.loads((env_dir / l["data"]["path"]).read_text(encoding="utf-8"))
        assert data["schema_version"] == 2, l["id"]
        assert data["groups"] == l["groups"], l["id"]
        group_cells = {g["id"]: g["cells"] for g in data["groups"]}
        seen = set()
        for g in data["groups"]:
            assert len(g["cells"]) >= 2, (l["id"], g["id"])
            assert g["id"].startswith("g"), (l["id"], g["id"])
            assert g["kind"] in ("imports", "functions", "plotting", "code"), (l["id"], g["id"])
            slide = data["cells"][g["cells"][0]]["slide"]
            for k, idx in enumerate(g["cells"]):
                c = data["cells"][idx]
                assert c["type"] == "code", (l["id"], idx)
                assert c["role"] == "content", (l["id"], idx)
                assert c["code"] == "show", (l["id"], idx)
                assert c["solution"] is False, (l["id"], idx)
                assert c["group"] == g["id"], (l["id"], idx)
                assert c["slide"] == slide, (l["id"], idx)
                if k > 0:
                    assert g["cells"][k] == g["cells"][k - 1] + 1, (l["id"], g["id"])
                assert idx not in seen, (l["id"], idx)
                seen.add(idx)
        for c in data["cells"]:
            if c["type"] == "code":
                assert c["group"] is None or c["group"] in group_cells, (l["id"], c["i"])
                if c["group"] is not None:
                    assert c["i"] in group_cells[c["group"]], (l["id"], c["i"])
        total_groups += len(data["groups"])
        total_cells += sum(len(g["cells"]) for g in data["groups"])
    # ENV-09b-fix2: +1 группа и +2 ячейки к прежним 54/120. ENV-08a разбил П5 cell-027
    # на task `cell-027` + check `cell-027b`: две подряд группируемые code-ячейки образуют
    # новую группу g2=[27,28] (раньше cell-027 стоял один перед markdown «Задание 4»).
    # Проверено по данным сборки: по корпусу стало 55 групп и 122 ячейки в группах.
    assert total_groups == 55
    assert total_cells == 122


def test_ENV16_groups_synthetic():
    lesson = SimpleNamespace(id="9.99", slug="x99")

    nb = {"cells": [_code("a = 1"), _code("b = 2"), _code("c = 3")]}
    data = env.build_lesson_data(nb, lesson)
    assert len(data["groups"]) == 1
    assert data["groups"][0]["cells"] == [0, 1, 2]
    assert [c["group"] for c in data["cells"]] == ["g1", "g1", "g1"]

    # markdown / solution / hide-input / fragment / slide между ячейками → групп нет.
    nb = {"cells": [_code("a = 1"), _md("текст"), _code("c = 3")]}
    assert env.build_lesson_data(nb, lesson)["groups"] == []

    nb = {"cells": [_code("a = 1"), _code("b = 2", tags=["solution"]), _code("c = 3")]}
    assert env.build_lesson_data(nb, lesson)["groups"] == []

    nb = {"cells": [_code("a = 1"), _code("b = 2", tags=["hide-input"]), _code("c = 3")]}
    assert env.build_lesson_data(nb, lesson)["groups"] == []

    nb = {"cells": [_code("a = 1"), _code("b = 2", slideshow={"slide_type": "fragment"}), _code("c = 3")]}
    assert env.build_lesson_data(nb, lesson)["groups"] == []

    nb = {"cells": [_code("a = 1"), _code("b = 2", slideshow={"slide_type": "slide"}), _code("c = 3")]}
    data = env.build_lesson_data(nb, lesson)
    # метка slide на клетке 1 начинает новый слайд → клетки 0 и 1 не группируются,
    # а клетки 1–2 (один слайд) — группа.
    assert len(data["groups"]) == 1
    assert data["groups"][0]["cells"] == [1, 2]
    assert data["cells"][0]["group"] is None

    # неверная lecture.group → BuildError.
    with pytest.raises(env.BuildError):
        env.build_lesson_data({"cells": [_code("a = 1", lecture={"group": "bogus"}), _code("b = 2")]}, lesson)


# ---------------------------------------------------------------- ENV-18 (оглавление)

def test_ENV18_toc_levels():
    css = _src("env", "css", "app.css")
    pads = []
    sizes = []
    for i in range(4):
        m = re.search(r"\.toc-l%d\s*\{([^}]*)\}" % i, css)
        assert m, f"нет .toc-l{i}"
        body = m.group(1)
        pm = re.search(r"padding-left:\s*([0-9.]+)rem", body)
        sm = re.search(r"font-size:\s*([0-9.]+)em", body)
        assert pm and sm, f".toc-l{i}"
        pads.append(float(pm.group(1)))
        sizes.append(float(sm.group(1)))
    assert pads == sorted(pads) and len(set(pads)) == 4
    assert sizes == sorted(sizes, reverse=True) and len(set(sizes)) == 4

    m = re.search(r"\.toc-sidebar\s*\{([^}]*)\}", css)
    assert m and "padding: 3.6rem" in m.group(1), "нет padding-top 3.6rem"
    assert "@media (max-width: 60rem)" in css

    pjs = _src("env", "js", "presenter.js")
    rjs = _src("env", "js", "read.js")
    for js in (pjs, rjs):
        assert "toc-l" in js, js
        assert "aria-current" in js, js
    assert "Math.min(h.level, 4) - 1" in pjs
    assert "Math.min(h.level, 4) - 1" in rjs


# ---------------------------------------------------------------- ENV-19 (прогресс-бары)

def test_ENV19_no_progress_lines(built_site):
    env_dir = _env_dir(built_site)
    for l in _all_lessons(built_site):
        data = json.loads((env_dir / l["data"]["path"]).read_text(encoding="utf-8"))
        for c in data["cells"]:
            for o in c.get("outputs", []):
                if o.get("output_type") == "stream":
                    text = o.get("text", "")
                    assert "\r" not in text, (l["id"], c["i"])
                    for seg in re.split(r"[\r\n]", text):
                        assert not env.PROGRESS_LINE.match(seg), (l["id"], c["i"])


def test_ENV19_clean_outputs_synthetic():
    outputs = [
        {"output_type": "stream", "name": "stdout", "text": "hello\r71it [00:01, 1.00s/it]\nworld\n"},
        {"output_type": "stream", "name": "stderr", "text": "71it [00:01, 1.00s/it]\n"},
        {"output_type": "stream", "name": "stdout", "text": "keep me\n"},
        {"output_type": "display_data", "data": {"text/plain": "x"}},
    ]
    cleaned = env.clean_outputs(outputs)
    texts = [o.get("text") for o in cleaned if o.get("output_type") == "stream"]
    assert texts == ["hello\nworld\n", "keep me\n"]
    assert cleaned[-1]["output_type"] == "display_data"


def test_ENV19_two_streams_removed(built_site):
    env_dir = _env_dir(built_site)
    removed = 0
    for l in _all_lessons(built_site):
        nb = _nb(l)
        data = json.loads((env_dir / l["data"]["path"]).read_text(encoding="utf-8"))
        nb_streams = sum(1 for c in nb["cells"] for o in c.get("outputs", []) if o.get("output_type") == "stream")
        data_streams = sum(1 for c in data["cells"] for o in c.get("outputs", []) if o.get("output_type") == "stream")
        removed += nb_streams - data_streams
    assert removed == 2


# ---------------------------------------------------------------- ENV-20 (тема plotly)

def test_ENV20_plotly_theme():
    theme = _src("env", "js", "plotly-theme.js")
    assert "PLOTLY_THEME_DARK" in theme
    assert "PLOTLY_THEME_LIGHT" in theme
    for lit in ("#111418", "#e8eaed", "#2b313a", "#9aa3af"):
        assert lit in theme
    assert "rgba(0,0,0,0)" in theme
    for key in ("paper_bgcolor", "plot_bgcolor", "gridcolor", "zerolinecolor", "linecolor", "tickfont", "legend"):
        assert key in theme

    r = _src("env", "js", "render.js")
    assert "applyPlotlyTheme" in r
    assert "staticPlot: true" in r
    assert r.index("applyPlotlyTheme") < r.index("newPlot")

    css = _src("env", "css", "app.css")
    m = re.search(r"figure\.figure\s*\{([^}]*)\}", css)
    assert m and "border:" in m.group(1)

    ho = _src("env", "css", "html-output.css")
    assert "#fff" not in ho
    assert "#ffffff" not in ho
    assert "white" not in ho.replace("white-space", "")


# ---------------------------------------------------------------- ENV-21 (highlight.js)

def test_ENV21_highlight_vendor(built_site):
    env_dir = _env_dir(built_site)
    vj = json.loads((env_dir / "vendor" / "vendor.json").read_text(encoding="utf-8"))
    hl = [e for e in vj if e["file"].startswith("highlight.js/")]
    assert len(hl) == 2
    for e in hl:
        assert e["license"] == "BSD-3-Clause", e["file"]
        f = env_dir / "vendor" / e["file"]
        assert f.is_file(), e["file"]
        assert _sha256(f) == e["sha256"], e["file"]
    assert (env_dir / "vendor" / "highlight.js" / "highlight.min.js").is_file()
    assert (env_dir / "vendor" / "highlight.js" / "LICENSE").is_file()

    for name in ("read.html", "audience.html", "presenter.html"):
        assert "vendor/highlight.js/highlight.min.js" in (env_dir / name).read_text(encoding="utf-8"), name

    r = _src("env", "js", "render.js")
    assert "language: 'python'" in r
    assert "ignoreIllegals: true" in r
    assert "window.hljs" in r

    css = _src("env", "css", "app.css")
    for cls in ("hljs-comment", "hljs-keyword", "hljs-string", "hljs-number",
                "hljs-title", "hljs-built_in", "hljs-meta", "hljs-literal"):
        assert "." + cls in css, cls
    assert css.count("var(--tok-") >= 8


# ---------------------------------------------------------------- ENV-22 (решения)

def test_ENV22_solution_synthetic():
    lesson = SimpleNamespace(id="9.99", slug="x99")
    nb = {"cells": [_md("##### Решение"), _code("x = 1"), _md("ответ"), _md("#### Следующее")]}
    data = env.build_lesson_data(nb, lesson)
    assert [c["solution"] for c in data["cells"]] == [True, True, True, False]

    nb = {"cells": [_md("## 9. Решение кейса"), _code("x = 1")]}
    data = env.build_lesson_data(nb, lesson)
    assert [c["solution"] for c in data["cells"]] == [False, False]

    nb = {"cells": [_md("текст", tags=["solution"])]}
    assert env.build_lesson_data(nb, lesson)["cells"][0]["solution"] is True


def test_ENV22_solution_head(built_site):
    env_dir = _env_dir(built_site)
    total_tagged = 0
    l01_solutions = 0
    p6_etalon = False
    for l in _all_lessons(built_site):
        nb = _nb(l)
        data = json.loads((env_dir / l["data"]["path"]).read_text(encoding="utf-8"))
        for i, c in enumerate(data["cells"]):
            if "solution" in ((nb["cells"][i].get("metadata") or {}).get("tags") or []):
                total_tagged += 1
            if c["solution"] and l["slug"] == "l01":
                l01_solutions += 1
            if (l["slug"] == "p6" and c["type"] == "markdown" and c["solution"]
                    and "Эталон" in (c.get("source", "") or "")):
                p6_etalon = True
    assert total_tagged == 55
    # Фактически в l01 пять разделов «##### Решение» (клетки 17, 21, 25, 29, 33) → 15 клеток;
    # в спеке (ENV-22) написано 3/9 — счётчик спеки расходится с данными ноутбука.
    assert l01_solutions == 15
    assert p6_etalon

    r = _src("env", "js", "render.js")
    rc = r[r.index("export function renderCell"):]
    assert rc.index("cell.solution") < rc.index("cell.type === 'markdown'")


# ---------------------------------------------------------------- ENV-23 (таблицы/вывод)

def test_ENV23_html_output_css(built_site):
    env_dir = _env_dir(built_site)
    assert (env_dir / "css" / "html-output.css").is_file()
    ho = _src("env", "css", "html-output.css")
    assert "table.dataframe" in ho
    assert "background: transparent" in ho
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", ho)
    assert "rgb(" not in ho

    css = _src("env", "css", "app.css")
    assert "pre.stream, pre.output, pre.error" in css
    assert "white-space: pre" in css

    for p in list((ROOT / "env" / "css").glob("*.css")) + list((ROOT / "env" / "js").glob("*.js")):
        text = p.read_text(encoding="utf-8")
        assert "pre-wrap" not in text, p.name
        assert "looksLikeTable" not in text, p.name

    r = _src("env", "js", "render.js")
    assert "HTML_OUT_VARS" in r
    assert "css/html-output.css" in r
    for v in ("--bg", "--bg-soft", "--panel", "--text", "--muted", "--border",
              "--accent", "--accent-soft", "--font", "--mono"):
        assert v in r, v


# ---------------------------------------------------------------- ENV-24 (reveal)

def test_ENV24_reveal_state():
    store = _src("env", "js", "store.js")
    assert "reveal" in store

    pjs = _src("env", "js", "presenter.js")
    assert "state.reveal" in pjs
    assert "reveal: {}" in pjs
    assert "setState({ reveal" in pjs

    ajs = _src("env", "js", "audience.js")
    assert "state.reveal" in ajs

    rjs = _src("env", "js", "read.js")
    assert "lectorium.reveal.v1" in rjs
