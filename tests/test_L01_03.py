"""L01-03: маркеры списков с KaTeX и версионные URL статики «Лектория».

Инварианты I1–I15 спеки `specs/L01-03.md`: скролл inline-содержимого tight-пункта живёт в
`<span class="li-scroll">` (li не scroll-контейнер и marker — outside); сборка версионирует
css/js/vendor в HTML и относительные импорты ES-модулей одним sha-префиксом.
"""
import base64
import functools
import hashlib
import http.server
import importlib.util
import io
import json
import os
import re
import shutil
import socket
import subprocess
import tarfile
import threading
import time
import urllib.parse
import urllib.request
from contextlib import contextmanager
from pathlib import Path

import pytest
from PIL import Image, ImageChops

from exec_helpers import ROOT

ENV = ROOT / "env"
TESTS = Path(__file__).resolve().parent
SLUGS = [f"l{n:02d}" for n in range(1, 18)] + [f"p{n}" for n in range(1, 8)]

CSS_SELECTOR = ".read .markdown li > .li-scroll"
CSS_RULE = CSS_SELECTOR + " { display: block; max-width: 100%; overflow-x: auto; overflow-y: hidden; }"

t26 = pytest.importorskip("test_ENV26")
t57 = pytest.importorskip("test_ENV57a")
browser = t57.browser


def _normalize_versioned(text):
    """Убрать ровно суффиксы ?v=<12 hex>, чтобы сравнивать бандл с исходником."""
    return re.sub(r"\?v=[0-9a-f]{12}", "", text)


def _versioning_problems(rel, bundle, source):
    """Пусто, если бандл отличается от исходника только одним общим ?v=<12 hex> у статики.

    HTML: каждому локальному href/src css|js|vendor; JS: каждому относительному
    статическому/динамическому импорту или re-export. Так мутант с dynamic import тоже красный.
    """
    out = []
    if _normalize_versioned(bundle) != source:
        out.append(f"{rel}: бандл не равен исходнику после снятия ?v=")
    if rel.endswith((".html", ".htm")):
        rx = r'(?:href|src)="((?:css|js|vendor)/[^"]+)"'
    elif rel.endswith(".js"):
        rx = r"(?:\bfrom\s*|\bimport\s*\(\s*|\bimport\s+)['\"](\.{1,2}/[^'\"]+)['\"]"
    else:
        return out
    src_refs = re.findall(rx, source)
    refs = re.findall(rx, bundle)
    versions = []
    for ref in refs:
        m = re.fullmatch(r"(.+)\?v=([0-9a-f]{12})", ref)
        if not m or (m.group(1) + "?v=" + m.group(2)) != ref:
            out.append(f"{rel}: ссылка без корректного ?v=<12 hex>: {ref!r}")
        else:
            versions.append(m.group(2))
    if len(refs) != len(src_refs):
        out.append(f"{rel}: версионных ссылок {len(refs)}, в исходнике {len(src_refs)}")
    if len(set(versions)) > 1:
        out.append(f"{rel}: разные версии в одном файле: {sorted(set(versions))}")
    if src_refs and not versions:
        out.append(f"{rel}: ни одна ссылка статики не версионирована")
    return out


def _load_build():
    spec = importlib.util.spec_from_file_location("env_build_l0103", ENV / "build.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _fn_body(src, name):
    start = src.index(f"export function {name}(")
    return src[start:src.index("\n}\n", start) + 3]


def _wrap_fn_source():
    return _fn_body((ENV / "js" / "render.js").read_text(encoding="utf-8"), "wrapListScroll").replace(
        "export function wrapListScroll(", "function wrapListScroll(", 1)


def _open_read(cdp, origin, slug, theme, width):
    cdp.call("Emulation.setDeviceMetricsOverride",
             {"width": width, "height": 900, "deviceScaleFactor": 1, "mobile": False})
    cdp.call("Page.navigate", {"url": f"{origin}/read.html?theme={theme}&l0103={slug}#{slug}"})
    assert t26._wait(cdp,
                     "document.readyState === 'complete' && document.querySelectorAll('#app .cell').length > 0"
                     f" && performance.getEntriesByType('resource').some((e) => e.name.endsWith('/data/{slug}.json'))"), \
        f"чтение {slug} не отрисовалось"
    t26._settle(cdp, seconds=0.3)


# ---------------------------------------------------------------- исходники и детекторы

def test_l0103_css_and_render_source():
    css = (ENV / "css" / "app.css").read_text(encoding="utf-8")
    code = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    assert ".read .markdown li:has(" not in code
    assert "list-style-position" not in code
    assert css.count(CSS_SELECTOR) == 1
    rules = t57._rules(css)
    assert [(s, d) for s, d in rules if s == CSS_SELECTOR] == [(
        CSS_SELECTOR, {"display": "block", "max-width": "100%", "overflow-x": "auto", "overflow-y": "hidden"})]
    block = css[css.index("/* VIS-28 → L01-03"):css.index(CSS_SELECTOR)]
    assert all(token in block for token in ("L01-03", "li-scroll", "wrapListScroll"))

    render = (ENV / "js" / "render.js").read_text(encoding="utf-8")
    assert render.index("export function wrapListScroll(root)") < render.index("export function renderMarkdown(")
    comment = render[render.rindex("// L01-03", 0, render.index("export function wrapListScroll")):render.index(
        "export function wrapListScroll")]
    assert "L01-03" in comment and "li-scroll" in comment
    assert "renderCellList" in comment and ".read" in comment
    body = _fn_body(render, "wrapListScroll")
    for token in ("root.querySelectorAll('li')", "classList.contains('katex-display')", "run.length", "hasKatex",
                  "document.createElement('span')", "wrap.className = 'li-scroll'", "li.insertBefore(wrap, run[0])"):
        assert token in body, token
    for tag in ("'P'", "'UL'", "'OL'", "'PRE'", "'TABLE'", "'BLOCKQUOTE'", "'DETAILS'", "'SUMMARY'",
                "'DIV'", "'HR'", "'FIGURE'", "'ASIDE'", "'SECTION'", "'DL'"):
        assert tag in body, tag
    md = _fn_body(render, "renderMarkdown")
    assert "wrapListScroll" not in md
    cells = _fn_body(render, "renderCellList")
    assert cells.count("wrapListScroll(container);") == 2
    assert cells.count("if (container.closest('.read')) {") == 2
    guarded = re.findall(r"if \(container\.closest\('\.read'\)\) \{\s*wrapListScroll\(container\);", cells)
    assert len(guarded) == 2, guarded
    assert "renderCellList" in cells and "renderPracticeList" in cells
    assert render.count("wrapListScroll(node);") == 0


def test_l0103_vis28_css_detector_and_mutants():
    import test_VIS28 as v28
    css = (ENV / "css" / "app.css").read_text(encoding="utf-8")
    assert v28.vis28_css_problems(css) == []
    assert v28.CSS_SELECTOR == CSS_SELECTOR and v28.CSS_RULE == CSS_RULE
    mutants = [
        css.replace(CSS_RULE, "", 1),
        css.replace(CSS_RULE, "@media (max-width: 60rem) { " + CSS_RULE + " }", 1),
        css.replace(CSS_RULE, CSS_RULE.replace("overflow-x: auto", "overflow-x: visible"), 1),
        css + "\n.read .markdown li:has(.katex) { overflow-x: auto; overflow-y: hidden; }\n",
        css + "\n.read .markdown li { list-style-position: inside; }\n",
    ]
    for mut in mutants:
        assert mut != css and v28.vis28_css_problems(mut), mut[:200]


def _independent_static_version(env_src):
    h = hashlib.sha256()
    paths = []
    for sub in ("css", "js", "vendor"):
        for p in (env_src / sub).rglob("*"):
            rel = p.relative_to(env_src)
            if p.is_file() and "__pycache__" not in rel.parts and p.suffix != ".pyc":
                paths.append((rel.as_posix(), p))
    for rel, p in sorted(paths):
        h.update(rel.encode("utf-8") + b"\n" + p.read_bytes())
    return h.hexdigest()[:12]


def test_l0103_static_version_is_content_hash_and_stamp_helpers(tmp_path):
    build = _load_build()
    v = build._static_version(ENV)
    assert re.fullmatch(r"[0-9a-f]{12}", v)
    assert v == _independent_static_version(ENV)
    copy = tmp_path / "env-copy"
    shutil.copytree(ENV, copy)
    assert build._static_version(copy) == v
    (copy / "js" / "__pycache__").mkdir(exist_ok=True)
    (copy / "js" / "__pycache__" / "ignored.pyc").write_bytes(b"ignored")
    assert build._static_version(copy) == v
    with (copy / "css" / "app.css").open("ab") as f:
        f.write(b"\n")
    assert build._static_version(copy) != v

    for name in ("index.html", "read.html", "audience.html", "presenter.html"):
        src = (ENV / name).read_text(encoding="utf-8")
        assert "?v=" not in src
        stamped = build._stamp_html(src, v)
        assert _versioning_problems(name, stamped, src) == [], name
        assert set(re.findall(r"\?v=([0-9a-f]{12})", stamped)) == {v}
        assert build._stamp_html(stamped, v) == stamped
    for p in sorted((ENV / "js").rglob("*.js")):
        rel = p.relative_to(ENV).as_posix()
        src = p.read_text(encoding="utf-8")
        assert "?v=" not in src, rel
        stamped = build._stamp_js(src, v)
        assert _versioning_problems(rel, stamped, src) == [], rel
        assert set(re.findall(r"\?v=([0-9a-f]{12})", stamped)) <= {v}
        if stamped != src:
            assert set(re.findall(r"\?v=([0-9a-f]{12})", stamped)) == {v}
        assert build._stamp_js(stamped, v) == stamped
    assert build._stamp_html('<link href="css/app.css"><img src="img/x.png">', "aaaaaaaaaaaa") == \
        '<link href="css/app.css?v=aaaaaaaaaaaa"><img src="img/x.png">'
    mut = build._stamp_js(src, v) + "\nimport('./render.js');\n"
    assert _versioning_problems("js/read.js", mut, src), "dynamic import без ?v не пойман"


def test_l0103_built_bundle_has_one_version_and_verbatim_sources(built_site):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    env_dir = built_site.out / "env"
    build = _load_build()
    v = build._static_version(ENV)
    versions = set()
    for name in ("index.html", "read.html", "audience.html", "presenter.html"):
        b = (env_dir / name).read_text(encoding="utf-8")
        s = (ENV / name).read_text(encoding="utf-8")
        assert _versioning_problems(name, b, s) == [], name
        versions |= set(re.findall(r"\?v=([0-9a-f]{12})", b))
    for p in sorted((ENV / "js").rglob("*.js")):
        rel = p.relative_to(ENV).as_posix()
        b = (env_dir / rel).read_text(encoding="utf-8")
        s = p.read_text(encoding="utf-8")
        assert _versioning_problems(rel, b, s) == [], rel
        versions |= set(re.findall(r"\?v=([0-9a-f]{12})", b))
    for sub in ("css", "vendor"):
        for p in (ENV / sub).rglob("*"):
            if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc":
                assert (env_dir / p.relative_to(ENV)).read_bytes() == p.read_bytes(), p
    assert versions == {v}
    bad = []
    for p in (env_dir / "js").glob("*.js"):
        for spec in re.findall(r"(?:\bfrom\s*|\bimport\s*\(\s*|\bimport\s+)['\"](\.{1,2}/[^'\"]+)['\"]",
                               p.read_text(encoding="utf-8")):
            if not re.fullmatch(r".+\.js\?v=[0-9a-f]{12}", spec):
                bad.append((p.name, spec))
    assert bad == [], bad
    assert (env_dir / "css" / "app.css").read_bytes() == (ENV / "css" / "app.css").read_bytes()
    manifest = json.loads((env_dir / "manifest.json").read_text(encoding="utf-8"))
    assert len(manifest["lessons"]) == 24
    assert len(list((env_dir / "data").glob("*.json"))) == 24


def test_l0103_wrap_list_scroll_synthetic_and_mutants():
    src = _wrap_fn_source()
    js = r"""
((src) => {
  const fn = new Function(src + '\nreturn wrapListScroll;')();
  const cases = {
    loose: '<ul><li><p>a <span class="katex">K</span></p></li></ul>',
    plain: '<ul><li>plain <strong>x</strong></li></ul>',
    inline: '<ul><li>before <a><span class="katex">K</span></a> after</li></ul>',
    nested: '<ul><li>before <span class="katex">K</span><ul><li>nested</li></ul> tail</li></ul>',
    display: '<ol><li><span class="katex-display"><span class="katex">D</span></span></li></ol>',
    empty: '<ul><li></li></ul>',
  };
  const root = document.createElement('div');
  const shapes = {};
  const problems = [];
  for (const [name, html] of Object.entries(cases)) {
    root.innerHTML = html;
    fn(root);
    const wraps = [...root.querySelectorAll('.li-scroll')];
    shapes[name] = {wraps: wraps.length, html: root.innerHTML};
    if (name === 'loose' && wraps.length) problems.push(name + ': обёрнут loose');
    if ((name === 'plain' || name === 'display' || name === 'empty') && wraps.length) problems.push(name + ': лишняя обёртка');
    if (name === 'inline') {
      const li = root.querySelector('li');
      if (wraps.length !== 1 || li.firstElementChild !== wraps[0] || !wraps[0].querySelector('a > .katex')) problems.push(name + ': нет обёртки inline');
    }
    if (name === 'nested') {
      const li = root.querySelector('li');
      if (wraps.length !== 1 || li.querySelector(':scope > ul') == null || wraps[0].querySelector('ul')) problems.push(name + ': вложенный список попал в обёртку');
    }
    if (wraps.some((w) => w.querySelector('p,ul,ol,pre,table,blockquote,details,.katex-display'))) problems.push(name + ': блок в обёртке');
  }
  return {problems, shapes};
})(%s)
""" % json.dumps(src)
    with t26._headless() as cdp:
        cdp.call("Page.navigate", {"url": "about:blank"})
        res = t26._evaluate(cdp, js)
    assert res["problems"] == [], res["problems"]
    assert res["shapes"]["inline"]["wraps"] == 1 and res["shapes"]["nested"]["wraps"] == 1
    assert res["shapes"]["plain"]["html"] == "<ul><li>plain <strong>x</strong></li></ul>"

    mutants = {
        "no-call": "function wrapListScroll(root) {}",
        "no-katex-condition": src.replace("if (!run.length || !hasKatex) continue;", "if (!run.length) continue;"),
        "includes-display": src.replace("BLOCKS.has(node.tagName) || node.classList.contains('katex-display')",
                                         "BLOCKS.has(node.tagName)"),
        "on-loose": src.replace("'P', ", "", 1).replace(
            "    if (Array.from(li.children).some((child) => child.tagName === 'P')) continue;\n", ""),
    }
    for name, mut in mutants.items():
        assert mut != src, name
        js_mut = js.replace(json.dumps(src), json.dumps(mut))
        with t26._headless() as cdp:
            cdp.call("Page.navigate", {"url": "about:blank"})
            got = t26._evaluate(cdp, js_mut)
        assert got["problems"], f"мутант {name} не пойман DOM-детектором"


# ---------------------------------------------------------------- I1, I13: пиксели маркеров

MARKER_ITEMS_JS = r"""
(() => {
  const items = [
    ...document.querySelectorAll('#cell-36 .markdown > ol > li'),
    ...document.querySelectorAll('#cell-36 .markdown > ol > li ul > li'),
  ];
  return items.map((li, i) => {
    const cs = getComputedStyle(li);
    return {i, tag: li.parentElement.tagName, lsp: cs.listStylePosition, ox: cs.overflowX, oy: cs.overflowY,
            wrap: !!li.querySelector(':scope > .li-scroll')};
  });
})()
"""


def _scroll_marker_rect(cdp, i):
    return t26._evaluate(cdp, r"""
(() => {
  const li = [...document.querySelectorAll('#cell-36 .markdown > ol > li'),
              ...document.querySelectorAll('#cell-36 .markdown > ol > li ul > li')][%d];
  li.scrollIntoView({block: 'center', inline: 'nearest'});
  const r = li.getBoundingClientRect();
  const body = getComputedStyle(document.body).backgroundColor;
  const html = getComputedStyle(document.documentElement).backgroundColor;
  return {left: r.left, top: r.top, bottom: r.bottom, right: r.right, body, html};
})()
""" % i)


def _marker_pixels(cdp, i, bg):
    r = _scroll_marker_rect(cdp, i)
    time.sleep(0.08)
    shot = cdp.call("Page.captureScreenshot", {"format": "png"}, timeout=60)
    im = Image.open(io.BytesIO(base64.b64decode(shot["data"]))).convert("RGB")
    x0 = max(0, int(r["left"] - 48))
    x1 = min(im.width, max(x0 + 1, int(r["left"])))
    y0 = max(0, int(r["top"]))
    y1 = min(im.height, max(y0 + 1, int(r["top"] + 24)))
    px = im.load()
    return sum(1 for y in range(y0, y1) for x in range(x0, x1)
               if (abs(px[x, y][0] - bg[0]) + abs(px[x, y][1] - bg[1]) + abs(px[x, y][2] - bg[2])) / 3 >= 40)


def _rgb(css_color):
    m = re.search(r"rgba?\((\d+),\s*(\d+),\s*(\d+)", css_color)
    assert m, css_color
    return tuple(int(x) for x in m.groups())


def _marker_visibility(cdp):
    items = t26._evaluate(cdp, MARKER_ITEMS_JS)
    out = []
    for it in items:
        r = _scroll_marker_rect(cdp, it["i"])
        bg = _rgb(r["body"] if r["body"] not in ("rgba(0, 0, 0, 0)", "transparent") else r["html"])
        out.append(_marker_pixels(cdp, it["i"], bg) > 0)
    return items, out


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("width", [1280, 390])
def test_l0103_cell36_all_markers_visible_and_old_css_negative(browser, built_site, theme, width):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    with t26._static_server(built_site.out / "env") as origin:
        _open_read(browser, origin, "l01", theme, width)
        items, visible = _marker_visibility(browser)
        assert len(items) == 6, items
        assert [x["wrap"] for x in items] == [False, False, False, True, True, False], items
        assert all(x["lsp"] == "outside" and x["ox"] == "visible" and x["oy"] == "visible" for x in items), items
        assert visible == [True] * 6, (theme, width, visible, items)
        # I13: отрицательный контроль — удаляем правило обёртки из CSSOM и возвращаем старое li:has.
        changed = t26._evaluate(browser, r"""
(() => {
  let removed = 0;
  for (const sheet of [...document.styleSheets]) {
    let rules;
    try { rules = sheet.cssRules; } catch (e) { continue; }
    for (let i = rules.length - 1; i >= 0; i--) {
      if (rules[i].selectorText === '.read .markdown li > .li-scroll') { sheet.deleteRule(i); removed++; }
    }
  }
  const st = document.createElement('style');
  st.textContent = '.read .markdown li:has(.katex):not(:has(.katex-display)) { overflow-x: auto; overflow-y: hidden; }';
  document.head.appendChild(st);
  return removed;
})()
""")
        assert changed >= 1
        _, old_visible = _marker_visibility(browser)
        assert sum(old_visible) == 2, (theme, width, old_visible)
        assert old_visible[:3] == [False, True, False], old_visible
        assert sum(old_visible[3:]) == 1, old_visible


# ---------------------------------------------------------------- I2–I7, I10: корпус

AUDIT_JS = r"""
(() => {
  const q = (sel, root) => [...(root || document).querySelectorAll(sel)];
  const BLOCKS = new Set(['P','UL','OL','PRE','TABLE','BLOCKQUOTE','DETAILS','SUMMARY','DIV','HR','FIGURE','ASIDE','SECTION','DL']);
  const isBlock = (n) => n.nodeType === 1 && (BLOCKS.has(n.tagName) || n.classList.contains('katex-display'));
  const katexIn = (node) => {
    if (node.nodeType !== 1) return false;
    const els = node.classList.contains('katex') ? [node, ...node.querySelectorAll('.katex')] : [...node.querySelectorAll('.katex')];
    return els.some((k) => !k.closest('.katex-display'));
  };
  const lis = q('.read .markdown li');
  const wrappers = q('.read .markdown span.li-scroll');
  const out = {li: lis.length, ol: q('.read .markdown ol').length, ul: q('.read .markdown ul').length,
    katex: q('.read .markdown .katex').length, display: q('.read .markdown .katex-display').length,
    wraps: wrappers.length, tightOwn: 0, missing: 0, extra: 0, looseWrapped: 0, overflowLi: 0, insideLi: 0,
    wrapperBlock: 0, wrapperOverflowY: 0, multi: 0, indentBad: 0, scrollable: 0,
    deSW: document.documentElement.scrollWidth, deCW: document.documentElement.clientWidth};
  wrappers.forEach((w) => {
    if (w.querySelector('p, ul, ol, pre, table, blockquote, details, .katex-display')) out.wrapperBlock++;
    if (w.scrollHeight > w.clientHeight + 1) out.wrapperOverflowY++;
    if (w.scrollWidth > w.clientWidth + 1) out.scrollable++;
  });
  function linesOf(el) {
    const rects = [];
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    let n;
    while ((n = walker.nextNode())) {
      if (!n.nodeValue.trim()) continue;
      const p = n.parentElement;
      if (!p || p.closest('.katex-mathml') || p.closest('.katex') || p.closest('li') !== el) continue;
      const range = document.createRange(); range.selectNodeContents(n);
      for (const rr of range.getClientRects()) if (rr.width > 0 && rr.height > 0) rects.push({top: rr.top, bottom: rr.bottom, left: rr.left});
    }
    rects.sort((a, b) => a.top - b.top);
    const lines = [];
    for (const rr of rects) {
      const line = lines.find((l) => rr.top < l.bottom - 0.01 && rr.bottom > l.top + 0.01);
      if (line) { line.top = Math.min(line.top, rr.top); line.bottom = Math.max(line.bottom, rr.bottom); line.left = Math.min(line.left, rr.left); }
      else lines.push({...rr});
    }
    const boxes = [...el.querySelectorAll('.katex')].filter((k) => !k.closest('.katex-display') && k.closest('li') === el)
      .map((k) => k.getBoundingClientRect()).filter((r) => r.width > 0 && r.height > 0);
    for (const line of lines) for (const r of boxes) if (r.top < line.bottom && r.bottom > line.top) line.left = Math.min(line.left, r.left);
    return lines;
  }
  for (const li of lis) {
    const cs = getComputedStyle(li);
    if (cs.overflowX !== 'visible' || cs.overflowY !== 'visible') out.overflowLi++;
    if (cs.listStylePosition !== 'outside') out.insideLi++;
    const loose = [...li.children].some((c) => c.tagName === 'P');
    const direct = [...li.children].filter((c) => c.tagName === 'SPAN' && c.classList.contains('li-scroll'));
    if (loose && direct.length) out.looseWrapped++;
    if (loose) continue;
    let own = false;
    let active = true;
    for (const node of li.childNodes) {
      if (!active) break;
      if (node.nodeType === 1 && node.tagName === 'SPAN' && node.classList.contains('li-scroll')) {
        if (katexIn(node)) own = true;
        continue;
      }
      if (isBlock(node)) { active = false; break; }
      if (katexIn(node)) own = true;
    }
    if (own) out.tightOwn++;
    if (own && !direct.length) out.missing++;
    if (direct.length && !own) out.extra++;
    if (direct.length) {
      const lns = linesOf(li);
      if (lns.length >= 2) {
        out.multi++;
        const r = li.getBoundingClientRect();
        const contentLeft = r.left + parseFloat(cs.borderLeftWidth) + parseFloat(cs.paddingLeft);
        if (lns.some((x) => Math.abs(x.left - contentLeft) > 1)) out.indentBad++;
      }
    }
  }
  return out;
})()
"""


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("width", [1280, 390])
def test_l0103_corpus_layout_invariants(browser, built_site, theme, width):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    per = {}
    with t26._static_server(built_site.out / "env") as origin:
        for slug in SLUGS:
            _open_read(browser, origin, slug, theme, width)
            per[slug] = t26._evaluate(browser, AUDIT_JS)
    total = {k: sum(v[k] for v in per.values()) for k in (
        "li", "ol", "ul", "katex", "display", "wraps", "tightOwn", "missing", "extra", "looseWrapped",
        "overflowLi", "insideLi", "wrapperBlock", "multi", "indentBad", "scrollable", "wrapperOverflowY")}
    assert total["li"] == 2521 and total["ol"] == 277 and total["ul"] == 483, total
    assert total["katex"] == 4451 and total["display"] == 356, total
    assert total["wraps"] == total["tightOwn"] == 610, total
    for key in ("missing", "extra", "looseWrapped", "overflowLi", "insideLi", "wrapperBlock", "indentBad"):
        assert total[key] == 0, (theme, width, key, total[key], per)
    assert total["multi"] == {1280: 299, 390: 560}[width], (theme, width, total["multi"])
    over = [(slug, v["deSW"], v["deCW"]) for slug, v in per.items() if v["deSW"] > v["deCW"]]
    if width == 390:
        assert over == [("l08", 450, 375)], (theme, over)
        assert per["l08"]["deSW"] <= 450
    else:
        assert over == [], (theme, over)


# ---------------------------------------------------------------- I8: прокрутка обёртки сохранена

SCROLL_JS = r"""
(() => {
  const ws = [...document.querySelectorAll('.read .markdown .li-scroll')];
  return {total: ws.length,
          notAuto: ws.filter((w) => getComputedStyle(w).overflowX !== 'auto' || getComputedStyle(w).overflowY !== 'hidden').length,
          scrollable: ws.filter((w) => w.scrollWidth > w.clientWidth + 1).length};
})()
"""


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_l0103_vis28_scroll_preserved_in_wrappers(browser, built_site, theme):
    """VIS-28: overflow не уехал в документ. В фактическом корпусе скроллятся обёртки p3@1280 и l13/p1@390;
    l02@390 проверяется на отсутствие выезда (t61.MEASURE.over == []), как в неизменённом VIS-201."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    with t26._static_server(built_site.out / "env") as origin:
        for slug, width in (("p3", 1280), ("l13", 390), ("p1", 390)):
            _open_read(browser, origin, slug, theme, width)
            r = t26._evaluate(browser, SCROLL_JS)
            assert r["total"] > 0 and r["scrollable"] > 0 and r["notAuto"] == 0, (slug, width, r)
            m = t26._evaluate(browser, pytest.importorskip("test_ENV61").MEASURE)
            assert m["deSW"] <= m["deCW"] and m["bodySW"] <= m["bodyCW"] and m["readSW"] <= m["readCW"] and m["over"] == [], (slug, m)
        _open_read(browser, origin, "l02", theme, 390)
        r = t26._evaluate(browser, SCROLL_JS)
        assert r["total"] > 0 and r["notAuto"] == 0, r
        m = t26._evaluate(browser, pytest.importorskip("test_ENV61").MEASURE)
        assert m["deSW"] <= m["deCW"] and m["over"] == [], m


# ---------------------------------------------------------------- I8(в): синтетический stress

STRESS_JS = r"""
(async () => {
  const container = document.querySelector('#cell-36') || document.querySelector('#app.read');
  const inline = [...document.querySelectorAll('#cell-36 .katex, .read .markdown .katex')]
    .filter((k) => !k.closest('.katex-display') && k.getBoundingClientRect().width > 0);
  const sample = inline.reduce((a, b) => b.getBoundingClientRect().width > a.getBoundingClientRect().width ? b : a);
  const copies = Math.max(4, Math.ceil(900 / Math.max(1, sample.getBoundingClientRect().width)));
  const root = document.createElement('div');
  root.className = 'markdown';
  root.id = 'l0103-stress-root';
  const ul = document.createElement('ul');
  const li = document.createElement('li');
  li.id = 'l0103-stress-li';
  li.appendChild(document.createTextNode('Синтетическая длинная формула: '));
  const hold = document.createElement('span');
  hold.style.whiteSpace = 'nowrap';
  for (let i = 0; i < copies; i++) {
    if (i) hold.appendChild(document.createTextNode(' + '));
    hold.appendChild(sample.cloneNode(true));
  }
  li.appendChild(hold);
  ul.appendChild(li);
  root.appendChild(ul);
  container.appendChild(root);
  const mod = await import('/js/render.js');
  mod.wrapListScroll(root);
  const wrap = li.querySelector(':scope > span.li-scroll');
  const liCs = getComputedStyle(li);
  const wrapCs = wrap ? getComputedStyle(wrap) : null;
  const out = {
    hasWrapper: !!wrap, sw: wrap ? wrap.scrollWidth : null, cw: wrap ? wrap.clientWidth : null,
    overflowX: wrapCs ? wrapCs.overflowX : null, liOverflowX: liCs.overflowX, liOverflowY: liCs.overflowY,
    deSW: document.documentElement.scrollWidth, deCW: document.documentElement.clientWidth,
  };
  root.remove();
  return out;
})()
"""


def _evaluate_async(cdp, expression, timeout=60):
    res = cdp.call("Runtime.evaluate", {"expression": expression, "returnByValue": True, "awaitPromise": True},
                   timeout=timeout)
    if "exceptionDetails" in res:
        detail = res["exceptionDetails"]
        raise AssertionError(f"ошибка в странице: {detail.get('text')} "
                             f"{(detail.get('exception') or {}).get('description', '')}")
    return res["result"].get("value")


def test_l0103_synthetic_stress_wrapper_scrolls_at_390(browser, built_site):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    with t26._static_server(built_site.out / "env") as origin:
        _open_read(browser, origin, "l01", "light", 390)
        r = _evaluate_async(browser, STRESS_JS)
    assert r["hasWrapper"] is True, r
    assert r["cw"] > 0 and r["sw"] > r["cw"], r
    assert r["overflowX"] == "auto", r
    assert r["liOverflowX"] == "visible" and r["liOverflowY"] == "visible", r
    assert r["deSW"] <= r["deCW"], r


# ---------------------------------------------------------------- I9: вне .read обёрток нет

BASELINE_REV = "23f7927f"
SLIDE_TITLE = "Бутстреп t-статистики"
PRESENTER_STATE = {"lesson": "l01", "slide": 4, "fragment": 0, "reveal": {}, "kernel": None, "queue": [], "edits": {}}
PRESENTER_STATE_JS = json.dumps(json.dumps(PRESENTER_STATE, ensure_ascii=False), ensure_ascii=False)


def _baseline_env(tmp_path, built_env):
    """Baseline-бандл 23f7927f: готовый tester baseline-env или сборка из git + текущие data."""
    preferred = ROOT / "reports-local" / "l01-03-tester" / "baseline-env"
    if preferred.is_dir():
        return preferred
    base = tmp_path / "baseline-env"
    shutil.copytree(built_env, base)
    for sub in ("css", "js", "vendor"):
        shutil.rmtree(base / sub)
    for name in ("index.html", "read.html", "audience.html", "presenter.html"):
        (base / name).unlink()
    raw = subprocess.run(["git", "archive", "--format=tar", BASELINE_REV, "env"], cwd=ROOT,
                         capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(raw)) as tf:
        members = [m for m in tf.getmembers()
                   if m.name.startswith(("env/css/", "env/js/", "env/vendor/"))
                   or m.name in ("env/index.html", "env/read.html", "env/audience.html", "env/presenter.html")]
        for m in members:
            dest = base / Path(m.name).relative_to("env")
            if m.isdir():
                dest.mkdir(parents=True, exist_ok=True)
            elif m.isfile():
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(tf.extractfile(m).read())
    assert "li-scroll" not in (base / "css" / "app.css").read_text(encoding="utf-8")
    assert "wrapListScroll" not in (base / "js" / "render.js").read_text(encoding="utf-8")
    return base


def _capture_raw(cdp):
    res = cdp.call("Page.captureScreenshot", {"format": "png"}, timeout=90)
    return base64.b64decode(res["data"])


def _pixel_diff(raw_a, raw_b, crop=None):
    a = Image.open(io.BytesIO(raw_a)).convert("RGB")
    b = Image.open(io.BytesIO(raw_b)).convert("RGB")
    assert a.size == b.size, (a.size, b.size)
    if crop:
        box = (int(crop["x"]), int(crop["y"]), int(crop["x"] + crop["width"]), int(crop["y"] + crop["height"]))
        a, b = a.crop(box), b.crop(box)
    d = ImageChops.difference(a, b)
    if d.getbbox() is None:
        return 0
    return sum(1 for px in d.getdata() if max(px[:3]) > 0)


def _set_view(cdp, width=1600, height=1000):
    cdp.call("Emulation.setDeviceMetricsOverride",
             {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": False})


def _set_presenter_state(cdp, origin):
    cdp.call("Page.navigate", {"url": origin + "/manifest.json"})
    assert t26._wait(cdp, "document.readyState === 'complete'", 30)
    t26._evaluate(cdp, "localStorage.setItem('lectorium.state.v1', " + PRESENTER_STATE_JS + ");"
                       " localStorage.setItem('lectorium.toc.v1','0'); 1")


def _open_deck_slide(cdp, origin, n, theme="light"):
    _set_view(cdp)
    cdp.call("Page.navigate", {"url": f"{origin}/read.html?view=slides&slide={n}&theme={theme}#l01"})
    ok = t26._wait(cdp, "document.readyState === 'complete' && document.body.classList.contains('slides-view')"
                        " && !!document.querySelector('.deck-canvas') && !!document.querySelector('.deck-canvas .deck-title')"
                        " && document.fonts.status === 'loaded'", 90)
    assert ok, f"deck slide {n} не открылся"
    t26._wait(cdp, "[...document.images].every((i) => i.complete)", 30)
    t26._settle(cdp, seconds=0.35)
    time.sleep(0.15)


def _open_audience(cdp, origin, theme="light"):
    _set_view(cdp)
    _set_presenter_state(cdp, origin)
    cdp.call("Page.navigate", {"url": f"{origin}/audience.html?theme={theme}&kernel=off#l01"})
    ok = t26._wait(cdp, "document.readyState === 'complete' && document.querySelectorAll('#slide .cell').length > 0"
                        " && document.fonts.status === 'loaded'", 90)
    assert ok, "audience не отрисовался"
    t26._settle(cdp, seconds=0.5)
    time.sleep(0.2)


def _open_presenter(cdp, origin, theme="light"):
    _set_view(cdp)
    _set_presenter_state(cdp, origin)
    cdp.call("Page.navigate", {"url": f"{origin}/presenter.html?theme={theme}#l01"})
    ok = t26._wait(cdp, "document.readyState === 'complete'"
                        " && document.querySelectorAll('#stage .cell, #stage .slide-title').length > 0"
                        " && document.fonts.status === 'loaded'", 90)
    assert ok, "presenter не отрисовался"
    t26._settle(cdp, seconds=0.6)
    time.sleep(0.3)


DECK_OUTSIDE_JS = r"""
(() => {
  const all = [...document.querySelectorAll('.li-scroll')];
  return {total: all.length, outside: all.filter((w) => !w.closest('.read')).length,
          deck: document.querySelectorAll('.deck-canvas .li-scroll, .slide .li-scroll').length,
          title: ((document.querySelector('.deck-canvas .deck-title') || {}).innerText || '').trim()};
})()
"""

AUDIENCE_INFO_JS = r"""
(() => {
  const root = document.querySelector('#slide');
  const all = [...document.querySelectorAll('.li-scroll')];
  return {wraps: all.length, title: root ? ((root.querySelector('.slide-title') || {}).innerText || '').trim() : ''};
})()
"""

PRESENTER_INFO_JS = r"""
(() => {
  const stage = document.querySelector('#stage');
  const next = document.querySelector('#next');
  const notes = document.querySelector('#notes');
  const all = [...document.querySelectorAll('.li-scroll')];
  return {
    wraps: all.length, outside: all.filter((w) => !w.closest('.read')).length,
    stage: stage ? stage.querySelectorAll('.li-scroll').length : -1,
    next: next ? next.querySelectorAll('.li-scroll').length : -1,
    notes: notes ? notes.querySelectorAll('.li-scroll').length : -1,
    stageTitle: stage ? ((stage.querySelector('.slide-title') || {}).innerText || '').trim() : '',
    nextTitle: next ? ((next.querySelector('.slide-title') || {}).innerText || '').trim() : '',
    nextCells: next ? next.querySelectorAll('.cell').length : 0,
    notesChildren: notes ? notes.children.length : 0,
    notesText: notes ? (notes.innerText || '').trim() : '',
  };
})()
"""


def test_l0103_no_wrappers_outside_read_all_views(built_site):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    with t26._static_server(built_site.out / "env") as origin, t26._headless() as cdp:
        for n in range(23):
            _open_deck_slide(cdp, origin, n, "light")
            r = t26._evaluate(cdp, DECK_OUTSIDE_JS)
            assert r["outside"] == 0 and r["deck"] == 0, (n, r)
        _open_audience(cdp, origin, "light")
        a = t26._evaluate(cdp, AUDIENCE_INFO_JS)
        assert a["wraps"] == 0 and SLIDE_TITLE in a["title"], a
        _open_presenter(cdp, origin, "light")
        p = t26._evaluate(cdp, PRESENTER_INFO_JS)
        assert p["wraps"] == 0 and p["outside"] == 0, p
        assert p["stage"] == p["next"] == p["notes"] == 0, p
        assert SLIDE_TITLE in p["stageTitle"], p
        assert p["nextCells"] > 0 and p["nextTitle"], p
        assert p["notesChildren"] > 0 and "Заметки" in p["notesText"], p


def _deck_png(env_dir, n=9, theme="light"):
    with t26._static_server(env_dir) as origin, t26._headless() as cdp:
        _open_deck_slide(cdp, origin, n, theme)
        return _capture_raw(cdp)


def _presenter_snapshot(env_dir, theme="light"):
    with t26._static_server(env_dir) as origin, t26._headless() as cdp:
        _open_presenter(cdp, origin, theme)
        info = t26._evaluate(cdp, PRESENTER_INFO_JS)
        rect = t26._evaluate(cdp, "(() => { const r = document.querySelector('#stage').getBoundingClientRect();"
                                  " return {x: r.left, y: r.top, width: r.width, height: r.height}; })()")
        return {"raw": _capture_raw(cdp), "info": info, "rect": rect}


def _audience_snapshot(env_dir, theme="light"):
    with t26._static_server(env_dir) as origin, t26._headless() as cdp:
        _open_audience(cdp, origin, theme)
        return {"raw": _capture_raw(cdp), "info": t26._evaluate(cdp, AUDIENCE_INFO_JS)}


def test_l0103_deck_slide9_pixels_equal_baseline(tmp_path, built_site):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    final_env = built_site.out / "env"
    baseline_env = _baseline_env(tmp_path, final_env)
    final = _deck_png(final_env, 9, "light")
    baseline = _deck_png(baseline_env, 9, "light")
    assert _pixel_diff(final, baseline) == 0


def test_l0103_presenter_and_audience_pixels_equal_baseline(tmp_path, built_site):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    final_env = built_site.out / "env"
    baseline_env = _baseline_env(tmp_path, final_env)
    fp = _presenter_snapshot(final_env)
    bp = _presenter_snapshot(baseline_env)
    assert fp["info"]["outside"] == 0 and fp["info"]["stage"] == fp["info"]["next"] == fp["info"]["notes"] == 0, fp
    assert bp["info"]["wraps"] == 0, bp
    assert _pixel_diff(fp["raw"], bp["raw"], fp["rect"]) == 0
    fa = _audience_snapshot(final_env)
    ba = _audience_snapshot(baseline_env)
    assert fa["info"]["wraps"] == 0 and ba["info"]["wraps"] == 0, (fa, ba)
    assert _pixel_diff(fa["raw"], ba["raw"]) == 0


@contextmanager
def _mutant_render_server(directory, render_path):
    class Handler(http.server.SimpleHTTPRequestHandler):
        def translate_path(self, path):
            if urllib.parse.urlsplit(path).path == "/js/render.js":
                return str(render_path)
            return super().translate_path(path)
        def log_message(self, *args):
            pass
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Handler, directory=str(directory)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        httpd.shutdown(); httpd.server_close()


def test_l0103_unconditional_render_markdown_wrapper_mutant_is_red(tmp_path, built_site):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    src = (built_site.out / "env" / "js" / "render.js").read_text(encoding="utf-8")
    needle = "  renderMathInElement(node);\n  highlightFences(node);"
    assert src.count(needle) == 1
    mutated = src.replace(needle, "  renderMathInElement(node);\n  wrapListScroll(node);\n  highlightFences(node);", 1)
    mutant = tmp_path / "render-mutant.js"
    mutant.write_text(mutated, encoding="utf-8")
    with _mutant_render_server(built_site.out / "env", mutant) as origin, t26._headless() as cdp:
        _open_deck_slide(cdp, origin, 9, "light")
        r = t26._evaluate(cdp, DECK_OUTSIDE_JS)
    assert r["deck"] > 0 and r["outside"] > 0, r


# ---------------------------------------------------------------- I12: тёплый HTTP-кэш

HAS_WRAP_RULE_JS = r"""
(() => {
  for (const sheet of [...document.styleSheets]) {
    let rules;
    try { rules = sheet.cssRules; } catch (e) { continue; }
    for (const rule of rules) if (rule.selectorText === '.read .markdown li > .li-scroll') return true;
  }
  return false;
})()
"""


@contextmanager
def _warm_headless(profile):
    exe = t26._find_browser()
    if not exe:
        pytest.skip("нет headless-браузера (Chrome/Edge/Chromium): L01-03 headless-часть пропущена")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]
    Path(profile).mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen(
        [exe, "--headless=new", "--no-sandbox", f"--remote-debugging-port={port}", f"--user-data-dir={profile}",
         "--no-first-run", "--no-default-browser-check", "--disable-gpu", "--disable-extensions",
         "--window-size=1280,900", "about:blank"],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        base = f"http://127.0.0.1:{port}"
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        deadline = time.monotonic() + 30
        while True:
            try:
                opener.open(base + "/json/version", timeout=2).read(); break
            except OSError:
                if time.monotonic() > deadline:
                    pytest.skip(f"браузер не поднялся: {exe}")
                time.sleep(0.2)
        target = json.loads(opener.open(urllib.request.Request(base + "/json/new?about:blank", method="PUT"), timeout=10).read())
        cdp = t26._CDP(target["webSocketDebuggerUrl"])
        for domain in ("Network", "Page", "Runtime"):
            cdp.call(f"{domain}.enable")
        yield cdp
    finally:
        try:
            proc.terminate(); proc.wait(timeout=10)
        except (OSError, subprocess.SubprocessError):
            pass
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], timeout=15,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        if proc.poll() is None:
            proc.kill()


@contextmanager
def _logged_server(directory):
    reqs = []
    class Handler(http.server.SimpleHTTPRequestHandler):
        def do_GET(self):
            reqs.append(self.path)
            return super().do_GET()
        def log_message(self, *args):
            pass
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Handler, directory=str(directory)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{port}", reqs
    finally:
        httpd.shutdown(); httpd.server_close()


def _warm_cache_once(tmp_path, built_env, positive):
    """Фаза 1 — старый CSS без ?v=; фаза 2 — финальный CSS; HTML версионный (positive) или без ?v=."""
    served = tmp_path / "served"
    shutil.copytree(built_env, served)
    old_css = (built_env / "css" / "app.css").read_text(encoding="utf-8")
    assert old_css.count(CSS_RULE) == 1
    old_css = old_css.replace(CSS_RULE, "", 1)
    phase1_html = {p.name: _normalize_versioned(p.read_text(encoding="utf-8")) for p in built_env.glob("*.html")}
    past = time.time() - 2 * 86400
    def put_phase1():
        (served / "css" / "app.css").write_text(old_css, encoding="utf-8")
        for name, text in phase1_html.items():
            p = served / name
            p.write_text(text, encoding="utf-8")
            os.utime(p, (past, past))
        os.utime(served / "css" / "app.css", (past, past))
    def put_phase2():
        shutil.rmtree(served)
        shutil.copytree(built_env, served)
        if not positive:
            for p in served.glob("*.html"):
                p.write_text(_normalize_versioned(p.read_text(encoding="utf-8")), encoding="utf-8")
        for p in served.glob("*.html"):
            os.utime(p, None)
        os.utime(served / "css" / "app.css", (past, past))
    put_phase1()
    profile = tmp_path / "profile"
    with _logged_server(served) as (origin, reqs), _warm_headless(profile) as cdp:
        cdp.call("Emulation.setDeviceMetricsOverride",
                 {"width": 1280, "height": 900, "deviceScaleFactor": 1, "mobile": False})
        cdp.call("Page.navigate", {"url": origin + "/read.html?theme=light&warm=l0103#l01"})
        assert t26._wait(cdp, "document.readyState === 'complete' && document.querySelectorAll('#app .cell').length > 0"
                              " && performance.getEntriesByType('resource').some((e) => e.name.endsWith('/data/l01.json'))", 60)
        t26._settle(cdp, seconds=0.3)
        assert t26._evaluate(cdp, HAS_WRAP_RULE_JS) is False
        t26._evaluate(cdp, "window.__l0103OldOrigin = performance.timeOrigin")
        put_phase2()
        reqs.clear()
        cdp.call("Page.reload", {"ignoreCache": False})
        assert t26._wait(cdp, "window.__l0103OldOrigin === undefined && document.readyState === 'complete'"
                              " && document.querySelectorAll('#app .cell').length > 0", 60)
        t26._settle(cdp, seconds=0.4)
        return {"has_rule": t26._evaluate(cdp, HAS_WRAP_RULE_JS),
                "css_requests": [p for p in reqs if p.startswith("/css/app.css")]}


def test_l0103_warm_cache_versioned_url_fetches_new_css(tmp_path, built_site):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    env_dir = built_site.out / "env"
    v = _load_build()._static_version(ENV)
    r = _warm_cache_once(tmp_path / "positive", env_dir, positive=True)
    assert r["has_rule"] is True, r
    assert f"/css/app.css?v={v}" in r["css_requests"], r


def test_l0103_warm_cache_negative_control_unversioned(tmp_path, built_site):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    r = _warm_cache_once(tmp_path / "negative", built_site.out / "env", positive=False)
    if r["has_rule"] or r["css_requests"]:
        pytest.skip(f"негативный контроль тёплого кэша не воспроизведён текущим Chrome: {r}")
    assert r["has_rule"] is False and r["css_requests"] == [], r
