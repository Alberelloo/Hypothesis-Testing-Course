"""Тесты ENV-66: три визуальных дефекта боксов чтения (заказчик — л02 «Цель тестирования»).

Правило.
  ENV-66.1 Область бокса: <ol> продолжает бокс, только если продолжает нумерацию нумерованного списка уже в
           боксе (л04 «Вывод»: шаги 1 → 2 → 3 → 4 через формулы). <ol start="N"> без списка в боксе (л02: «2. **Non-inferiority
           Tests…**» после «Примеры» — пункт внешней структуры) и список с разрывом нумерации — новый блок, бокс
           закрывается. Правило общее, не под л02: ядро — continuesBox(box, el) в render.js.
  ENV-66.2 Горизонтальная полоса под формулой — только если формула реально шире колонки (ENV-61). Причина полосы
           у формул \\begin{equation} л02 (10 из 27 при любой ширине): номер уравнения KaTeX <span class="tag"> прижат
           к правому краю, а его .vlist-t2 несёт margin-right: -2px и вылезает за край на 2 px (scrollWidth 1050 >
           clientWidth 1048). Правка — margin-right: 0 у .vlist-t2 тега; кегль формулы не тронут. Инвариант-замер:
           scrollWidth − clientWidth ≤ переполнение собственных .base формулы (+1 px на округление).
  ENV-66.3 Карта «тип → семья» по назначению (key: definition/theorem/takeaway/walkthrough; example; practice:
           exercise/question; warn; muted: remark/solution), фон 12 % / рамка 40 % (было 7/32 — фоны семей
           неразличимы, ΔE76 < 3). Цвета семей различимы в каждой теме, фоны семей — ΔE76 ≥ 4; контрасты текста,
           рамки и штриха — ENV-175.1 (tests/test_ENV57a.py).

Инварианты:
  test_env66_source — детектор исходников (66.1–66.3) чист; test_env66_detector_is_red — мутации красят его;
  test_env66_boxes_js_unit — applyBoxes в браузере на синтетике: чужой ol start=2 закрывает бокс, шаги вывода
           продолжают, ol start=1 без списка в боксе продолжает, вводная без тела + ol start>1 — подзаголовок;
  test_env66_l02_l04_dom — л02: «Примеры» + список внутри бокса, «2./3./4. … Tests» — вне боксов; л04: «Вывод»
           держит шаги 1–4 и 7 формул; число боксов занятий не изменилось (пересчёт ENV-175 — test_ENV57a);
  test_env66_formula_scroll — л02/л04/л08 × {1400, 390} × {светлая, тёмная}: полоса под формулой объясняется только
           шириной самой формулы; в боксе на 1400 — ни одной полосы; страница вбок не прокручивается;
  test_env66_colors_dom — вычисленные цвета: штрих подписи/сводки == цвет семьи темы, фон == примесь 12 %,
           подпись --text (≥ 4.5:1), фоны разных семей ΔE76 ≥ 4 (обе темы).
"""
import math

import pytest

from exec_helpers import ROOT

ENV = ROOT / "env"
t57 = pytest.importorskip("test_ENV57a")
t61 = pytest.importorskip("test_ENV61")  # KNOWN (известное исключение ENV-61) и MEASURE — для проверки «страница вбок не едет»
browser = t57.browser  # fixture ENV-57a: headless CDP; сборка — fixture conftest built_site
FAMILIES = t57.FAMILIES
TAG_RULE = ".read .markdown .katex-display .tag > .vlist-t2"
MIN_DE = 4.0


# ---------------------------------------------------------------- цвета

def _lab(rgb):
    def f(c):
        c /= 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (f(c) for c in rgb)
    x, y, z = r * 0.4124 + g * 0.3576 + b * 0.1805, r * 0.2126 + g * 0.7152 + b * 0.0722, r * 0.0193 + g * 0.1192 + b * 0.9505
    g_ = lambda v: v ** (1 / 3) if v > 0.008856 else 7.787 * v + 16 / 116  # noqa: E731
    fx, fy, fz = g_(x / 0.95047), g_(y), g_(z / 1.08883)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def de76(a, b):
    """CIE76 ΔE между двумя sRGB-цветами: < 2.3 — практически неразличимы, ≥ 4 — заметно разные."""
    la, lb = _lab(a), _lab(b)
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(la, lb)))


def family_paint(css):
    """{тема: {семья: (цвет штриха, фон)}} из палитры и примесей .read .box — как в браузере."""
    pa_border, pa_bg = t57.box_mix(css)
    out = {}
    for theme, pal in t57._theme_blocks(css).items():
        bg_page = t57._rgb(pal["--bg"], pal)
        out[theme] = {}
        for fam in FAMILIES:
            c = t57._rgb(pal.get(f"--box-{fam}"), pal)
            out[theme][fam] = (c, t57._mix(c, pa_bg, bg_page) if c else None)
    return out


def min_tint_delta(css):
    """Минимальный ΔE76 между фонами семей по темам: {тема: ΔE}."""
    return {theme: min(de76(a[1], b[1]) for i, a in enumerate(fams.values()) for b in list(fams.values())[i + 1:])
            for theme, fams in family_paint(css).items()}


# ---------------------------------------------------------------- детектор исходников

def source_problems(render_js, css):
    """Нарушения ENV-66.1–66.3 в исходниках (пусто — всё выполнено)."""
    out = []
    if "function continuesBox(" not in render_js:
        return ["ENV-66.1: в render.js нет continuesBox(box, el)"]
    body = t57._fn_body(render_js, "applyBoxes")
    if body.count("continuesBox(") != 2 or "BOX_CONTINUERS.has(tail.tagName)" in body:
        out.append("ENV-66.1: продолжители в applyBoxes идут не через continuesBox (вводная без тела + цикл)")
    fn = render_js[render_js.index("function continuesBox("):]
    fn = fn[:fn.index("\n}\n")]
    for needle, why in (("':scope > ol'", "нумерация сверяется со списками уже в боксе"),
                        ("if (!lists.length) return start === 1;", "ol start>1 без нумерованного списка в боксе — не продолжение"),
                        ("+ prev.children.length;", "продолжение нумерации — последний номер списка в боксе + 1")):
        if needle not in fn:
            out.append(f"ENV-66.1: {why} — в continuesBox нет `{needle}`")
    rules = t57._rules(css)
    got = t57._decl(rules, TAG_RULE, "margin-right")
    if got != "0" or any(s.startswith(TAG_RULE) and " @media" in s for s, _ in rules):
        out.append(f"ENV-66.2: нужно `{TAG_RULE} {{ margin-right: 0; }}` вне @media, найдено {got!r}")
    if t57._decl(rules, ".read .markdown .katex-display", "overflow-x") != "auto":
        out.append("ENV-66.2: правило ENV-61 `.read .markdown .katex-display { overflow-x: auto }` не на месте")
    if t57.source_problems(render_js, css):
        out.append("ENV-66.3: детектор ENV-175.1 (семьи/примеси/контрасты) не чист — смотреть test_ENV57a")
    for theme, fams in family_paint(css).items():
        if None in (c for c, _ in fams.values()):
            out.append(f"ENV-66.3: {theme}: цвет семьи не разрешается в цвет: {fams}")
            continue
        if len({c for c, _ in fams.values()}) != len(FAMILIES):
            out.append(f"ENV-66.3: {theme}: цвета семей совпадают: {fams}")
    for theme, d in min_tint_delta(css).items():
        if d < MIN_DE:
            out.append(f"ENV-66.3: {theme}: фоны семей неразличимы (min ΔE76 {d:.1f} < {MIN_DE}) — примесь фона слишком слабая")
    return out


def test_env66_source():
    render_js = (ENV / "js" / "render.js").read_text(encoding="utf-8")
    css = (ENV / "css" / "app.css").read_text(encoding="utf-8")
    assert source_problems(render_js, css) == []
    paints = family_paint(css)
    assert set(paints) == {"light", "dark", "system"} and all(len(f) == 5 for f in paints.values())
    assert paints["light"]["practice"][0] == (26, 127, 55) and paints["dark"]["practice"][0] == (126, 231, 135)  # --green
    assert min_tint_delta(css)["light"] >= 4.5 and min_tint_delta(css)["dark"] >= 4.0, min_tint_delta(css)


MUTATIONS_JS = [
    ("while (tail && continuesBox(aside, tail)) {",
     "while (tail && (BOX_CONTINUERS.has(tail.tagName) || tail.classList.contains('katex-display'))) {", "ENV-66.1: продолжители"),
    ("if (!lists.length) return start === 1;", "if (!lists.length) return true;", "ENV-66.1: ol start>1"),
    ("+ prev.children.length;", "+ 1;", "ENV-66.1: продолжение нумерации"),
    ("else if (!(tail && continuesBox(null, tail))) lead = null;",
     "else if (!(tail && BOX_CONTINUERS.has(tail.tagName))) lead = null;", "ENV-66.1: продолжители"),
]
MUTATIONS_CSS = [
    (".read .markdown .katex-display .tag > .vlist-t2 { margin-right: 0; }", "", "ENV-66.2"),
    (".read .markdown .katex-display .tag > .vlist-t2 { margin-right: 0; }",
     "@media (max-width: 60rem) { .read .markdown .katex-display .tag > .vlist-t2 { margin-right: 0; } }", "ENV-66.2"),
    ("--box-example: var(--accent-2);", "--box-example: var(--accent);", "ENV-66.3: light: цвета семей совпадают"),
    ("--box-practice: var(--green);", "--box-practice: var(--stderr);", "ENV-66.3: light: цвета семей совпадают"),
    ("var(--box-c) 12%, var(--bg)", "var(--box-c) 7%, var(--bg)", "ENV-66.3: light: фоны семей неразличимы"),
]


@pytest.mark.parametrize("which", ["js", "css"])
def test_env66_detector_is_red(which):
    render_js = (ENV / "js" / "render.js").read_text(encoding="utf-8")
    css = (ENV / "css" / "app.css").read_text(encoding="utf-8")
    assert source_problems(render_js, css) == []
    for old, new, expect in (MUTATIONS_JS if which == "js" else MUTATIONS_CSS):
        src, st = (render_js.replace(old, new, 1), css) if which == "js" else (render_js, css.replace(old, new, 1))
        assert src != render_js or st != css, f"мутация не применима: {old!r}"
        problems = source_problems(src, st)
        assert any(p.startswith(expect) for p in problems), (expect, problems)


# ---------------------------------------------------------------- ENV-66.1: unit в браузере

UNIT_JS = r"""
(() => {
  const m = window.__env57a;
  const md = (t) => { const d = document.createElement('div'); m.renderMarkdown(d, t, {}); return d.querySelector('.markdown'); };
  const shape = (root) => Array.from(root.children).map((c) => c.tagName.toLowerCase() + (c.className && c.className !== 'markdown' ? '.' + String(c.className).split(' ')[0] : '') + (c.getAttribute('start') ? '[start=' + c.getAttribute('start') + ']' : '') + (c.dataset && c.dataset.box ? '[' + c.dataset.box + ']' : ''));
  const box = (r) => { const b = r.querySelector(':scope > aside.box'); if (!b) return null; const i = Array.from(b.parentElement.children).indexOf(b); return { inner: shape(b).filter((s) => s !== 'p.box-label'), next: b.nextElementSibling ? shape(b.parentElement)[i + 1] : null }; };
  const out = {};
  // л02: «Примеры» + маркированный список — бокс; «2. **… Tests**» — пункт внешней структуры, вне бокса
  const l02 = md('1. **Superiority Tests**\n\n**Примеры:**\n\n* a\n* b\n\n2. **Non-inferiority Tests (тест не меньшей эффективности)**\n\ntекст');
  out.l02 = { shape: shape(l02), box: box(l02), label: l02.querySelector('.box-label').textContent, inOl: Array.from(l02.querySelectorAll('ol li')).map((li) => !!li.closest('.box')) };
  // л04: «Вывод» — шаги одного вывода 1 → 2 → 3 через формулы продолжают бокс; обычный абзац закрывает
  const l04 = md('**Вывод**\n\n1. Шаг один:\n\n$$x^2\n$$\n\n2. Шаг два:\n\n$$y\n$$\n\n3. Шаг три:\n\n$$z\n$$\n\nИтак.');
  out.l04 = { shape: shape(l04), box: box(l04) };
  // ol start=1 без нумерованного списка в боксе — продолжение; ul после ol — продолжение
  out.fresh = box(md('**Примеры:**\n\n* a\n\n1. шаг\n\n* b'));
  out.ulAfter = box(md('**Вывод**\n\n1. шаг\n\n$$x$$\n\n* замечание\n\n2. шаг два'));
  // разрыв нумерации (снова 1 после 1) и start=3 без списка в боксе — новый блок
  const restart = md('**Примеры:**\n\n1. a\n\n$$x$$\n\n1. b');
  out.restart = { shape: shape(restart), box: box(restart) };
  out.jump = box(md('**Примеры:**\n\n* a\n\n3. **X**'));
  // вводная без тела + ol start=2 — подзаголовок, не бокс из чужого списка; вводная без тела + ol start=1 — бокс
  const leadJump = md('**Замечание**\n\n2. Продолжение внешнего списка');
  out.leadOnlyJump = [leadJump.querySelectorAll('aside.box').length, leadJump.querySelectorAll('p.subhead').length, shape(leadJump)];
  const leadFresh = md('**Примеры**\n\n1. a');
  out.leadOnlyFresh = [leadFresh.querySelectorAll('aside.box').length, leadFresh.querySelectorAll('p.subhead').length, box(leadFresh).inner];
  // внутри <details> — то же правило
  const det = md('<details><summary>Ответ</summary>\n\n**Примеры:**\n\n* a\n\n2. **X**\n\n</details>');
  out.inDetails = [det.querySelectorAll('aside.box').length, Array.from(det.querySelectorAll('ol')).map((o) => o.getAttribute('start') + ':' + !!o.closest('.box')).join()];
  return out;
})()"""


def test_env66_boxes_js_unit(browser, built_site):
    t26 = t57._site(built_site)
    with t26._static_server(built_site.out / "env") as origin:
        t57._open(t26, browser, origin, "l01", "light")
        t26._evaluate(browser, t57.LOAD_MODULE)
        assert t26._wait(browser, "!!window.__env57a && typeof window.__env57a.renderMarkdown === 'function'", 20)
        out = t26._evaluate(browser, UNIT_JS)
    assert out["l02"]["shape"] == ["ol", "aside.box[example]", "ol[start=2]", "p"] and out["l02"]["label"] == "Примеры", out["l02"]
    assert out["l02"]["box"] == {"inner": ["ul"], "next": "ol[start=2]"} and out["l02"]["inOl"] == [False, False], out["l02"]
    assert out["l04"]["shape"] == ["aside.box[takeaway]", "p"], out["l04"]
    assert out["l04"]["box"]["inner"] == ["ol", "span.katex-display", "ol[start=2]", "span.katex-display", "ol[start=3]", "span.katex-display"], out["l04"]
    assert out["l04"]["box"]["next"] == "p"
    assert out["fresh"]["inner"] == ["ul", "ol", "ul"], out["fresh"]
    assert out["ulAfter"]["inner"] == ["ol", "span.katex-display", "ul", "ol[start=2]"], out["ulAfter"]
    assert out["restart"]["shape"] == ["aside.box[example]", "ol"] and out["restart"]["box"]["inner"] == ["ol", "span.katex-display"], out["restart"]
    assert out["restart"]["box"]["next"] == "ol", out["restart"]
    assert out["jump"]["inner"] == ["ul"] and out["jump"]["next"] == "ol[start=3]", out["jump"]
    assert out["leadOnlyJump"] == [0, 1, ["p.subhead", "ol[start=2]"]] and out["leadOnlyFresh"] == [1, 0, ["ol"]], out
    assert out["inDetails"] == [1, "2:false"], out  # бокс «Примеры» внутри details; «2.» — вне его


# ---------------------------------------------------------------- корпус: DOM, формулы, цвета

DOM_JS = r"""
(() => {
  const md = Array.from(document.querySelectorAll('#app .markdown')).find((m) => /Non-inferiority Tests/.test(m.textContent) && m.querySelector('ol[start="2"]'));
  const out = { l02: [], l04: null };
  if (md) {
    for (const ol of md.querySelectorAll('ol[start]')) {
      const prev = ol.previousElementSibling;
      out.l02.push({ start: ol.getAttribute('start'), inBox: !!ol.closest('.box'), prevBox: prev ? prev.matches('aside.box') : null,
        prevLabel: prev && prev.matches('aside.box') ? prev.querySelector('.box-label').textContent : null,
        prevInner: prev && prev.matches('aside.box') ? Array.from(prev.children).map((c) => c.tagName.toLowerCase()).join() : null,
        olInBox: prev && prev.matches('aside.box') ? prev.querySelectorAll('ol').length : null,
        text: ol.textContent.trim().slice(0, 30) });
    }
  }
  const b4 = Array.from(document.querySelectorAll('#app aside.box')).find((b) => /Вывод/.test(b.querySelector('.box-label').textContent) && b.querySelector('ol'));
  if (b4) out.l04 = { type: b4.dataset.box, ols: Array.from(b4.querySelectorAll(':scope > ol')).map((o) => o.start), katex: b4.querySelectorAll('.katex-display').length, next: b4.nextElementSibling.tagName.toLowerCase() };
  out.boxes = document.querySelectorAll('#app aside.box').length;
  return out;
})()"""


def test_env66_l02_l04_dom(browser, built_site):
    t26 = t57._site(built_site)
    with t26._static_server(built_site.out / "env") as origin:
        t57._open(t26, browser, origin, "l02", "light")
        r = t26._evaluate(browser, DOM_JS)
        assert len(r["l02"]) == 3 and r["boxes"] == 18, r  # VIS-28: пересчёт после VIS-25 (переписать 02); до VIS-25 было 24
        for row, start in zip(r["l02"], ("2", "3", "4")):
            assert row["start"] == start and "Tests" in row["text"], row
            assert (row["inBox"], row["prevBox"], row["prevLabel"], row["prevInner"], row["olInBox"]) == (False, True, "Примеры", "p,ul", 0), row  # p — подпись бокса
        t57._open(t26, browser, origin, "l04", "light")
        r = t26._evaluate(browser, DOM_JS)
        assert r["l04"] == {"type": "takeaway", "ols": [1, 2, 3, 4], "katex": 7, "next": "p"} and r["boxes"] == 20, r  # VIS-28: пересчёт после VIS-25; было 16


SCROLL_JS = r"""
(() => {
  const res = [];
  for (const k of document.querySelectorAll('#app .katex-display')) {
    const cw = k.clientWidth, sw = k.scrollWidth, right = k.getBoundingClientRect().right;
    let contentRight = right, tagRight = null;
    for (const b of k.querySelectorAll(':scope > .katex > .katex-html > .base')) contentRight = Math.max(contentRight, b.getBoundingClientRect().right);
    for (const t of k.querySelectorAll('.tag, .tag *')) tagRight = Math.max(tagRight ?? right, t.getBoundingClientRect().right);
    res.push({ cw, sw, over: Math.round(contentRight - right), tagOver: tagRight === null ? null : Math.round(tagRight - right), inBox: !!k.closest('.box'), hasTag: !!k.querySelector('.tag') });
  }
  const de = document.documentElement;
  return { res, page: de.scrollWidth - de.clientWidth };
})()"""


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("width", [1400, 390])
def test_env66_formula_scroll(browser, built_site, theme, width):
    """Полоса под формулой — только от ширины самой формулы (ENV-66.2): тег номера внутри колонки, переполнение —
    ровно её .base (+2 px распорки KaTeX); в боксе на 1400 — ни одной полосы; страница вбок не едет (кроме известного
    ENV-61 select предрасчёта л08/390 — переполнение ровно оно, без формул и боксов)."""
    t26 = t57._site(built_site)
    with t26._static_server(built_site.out / "env") as origin:
        for slug in ("l02", "l04", "l08"):
            t57._open(t26, browser, origin, slug, theme, width)
            r = t26._evaluate(browser, SCROLL_JS)
            if r["page"] > 0:  # страница вбок едет только там, где знает ENV-61 (л08/390 — select предрасчёта), и не из-за формул
                assert (slug, width) in t61.KNOWN, (slug, theme, r["page"])
                m = t26._evaluate(browser, t61.MEASURE)
                assert m["over"] and all(t61.KNOWN[(slug, width)] in p for p in m["over"]) and not any("katex" in p or "box" in p for p in m["over"]), (slug, theme, m)
            assert r["res"], slug
            for f in r["res"]:
                assert f["sw"] - f["cw"] <= max(0, f["over"]) + 2, (slug, f)  # полоса объясняется только .base формулы
                if f["hasTag"]:
                    assert f["tagOver"] <= 1, (slug, f)  # до правки: тег номера вылезал на 2 px → полоса у каждой \begin{equation}
                if width == 1400 and f["inBox"]:
                    assert f["sw"] <= f["cw"], (slug, f)
            if slug == "l02":
                assert sum(f["hasTag"] for f in r["res"]) >= 10, r["res"]  # 10 формул \begin{equation} — с тегом номера
                if width == 1400:
                    assert not [f for f in r["res"] if f["sw"] > f["cw"]], r["res"]  # до правки — 10 полос


COLOR_JS = r"""
(() => {
  const rgb = (s) => { const a = (String(s).match(/[\d.]+/g) || []).map(Number).slice(0, 3); return s.startsWith('color(srgb') ? a.map((x) => Math.round(x * 255)) : a; };
  const boxes = [];
  for (const b of document.querySelectorAll('#app aside.box')) {
    const cs = getComputedStyle(b), lab = b.querySelector(':scope > .box-label');
    boxes.push({ type: b.dataset.box, bg: rgb(cs.backgroundColor), stroke: rgb(getComputedStyle(lab, '::before').backgroundColor), label: rgb(getComputedStyle(lab).color), text: rgb(cs.color) });
  }
  const dets = Array.from(document.querySelectorAll('#app details[data-box] > summary')).map((s) => ({ type: s.parentElement.dataset.box, stroke: rgb(getComputedStyle(s, '::before').backgroundColor), color: rgb(getComputedStyle(s).color) }));
  return { boxes, dets, text: rgb(getComputedStyle(document.querySelector('#app .markdown')).color) };
})()"""


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_env66_colors_dom(browser, built_site, theme):
    """Вычисленные цвета боксов корпуса: штрих — цвет семьи темы, фон — примесь 12 %, подпись --text (≥ 4.5:1), семьи различимы."""
    css = (ENV / "css" / "app.css").read_text(encoding="utf-8")
    paint = family_paint(css)[theme]
    t26 = t57._site(built_site)
    seen = {}
    with t26._static_server(built_site.out / "env") as origin:
        for slug in ("l02", "l04", "l08", "p2"):
            t57._open(t26, browser, origin, slug, theme)
            r = t26._evaluate(browser, COLOR_JS)
            assert r["boxes"], slug
            for b in r["boxes"]:
                fam = next(f for f, types in FAMILIES.items() if b["type"] in types)
                stroke, bg = paint[fam]
                assert tuple(b["stroke"]) == stroke, (slug, b, fam, stroke)
                assert all(abs(x - y) <= 1 for x, y in zip(b["bg"], bg)), (slug, b, fam, bg)
                assert tuple(b["label"]) == tuple(b["text"]) == tuple(r["text"]) and t57.contrast(r["text"], b["bg"]) >= 4.5, (slug, b)
                assert t57.contrast(stroke, b["bg"]) >= 3.0, (slug, b)
                seen[b["type"]] = tuple(b["bg"])
            for d in r["dets"]:
                stroke, _ = paint[next(f for f, types in FAMILIES.items() if d["type"] in types)]
                assert tuple(d["stroke"]) == stroke and tuple(d["color"]) == tuple(r["text"]), (slug, d, stroke)
    assert len(seen) == 9, sorted(seen)  # все типы корпуса, кроме definition (его нет — ENV-57a)
    fams = {fam: seen[typ] for fam, types in FAMILIES.items() for typ in types if typ in seen}
    assert len(fams) == 5, fams
    deltas = sorted((de76(a, b), x, y) for i, (x, a) in enumerate(fams.items()) for y, b in list(fams.items())[i + 1:])
    assert deltas[0][0] >= MIN_DE, deltas[:2]
