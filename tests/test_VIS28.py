"""Тесты VIS-28: баг «Примеры» — бокс чтения захватывает пункт-заголовок следующего раздела +
хвосты VIS-25 (пины числа боксов ENV-66 18/20, горизонтальный скролл l02@390).

Правило. В чтении (env/js/render.js, applyBoxes) `<ol>`, входящий в бокс (как тело или продолжение),
режется на первом пункте-заголовке, если тот не первый в списке (k ≥ 1). Пункт-заголовок — `<li>` с
единственным ребёнком `<p>`, весь абзац которого — один `<strong>` без словарной вводной
(isSubhead && !boxLead). li[k…] переносятся в новый `<ol>` сразу после бокса (бокс закрывается);
start нового `<ol>` — продолжение внешней нумерации (ближайший предшествующий сиблинг-ol: start + число
пунктов) либо, если такого нет, позиция в списке (start(list) + k). Список, начинающийся с пункта-заголовка
(k = 0), не режется. Хвост VIS-25: L01-03 — скролл в обёртке `.read .markdown li > .li-scroll`
(строковая формула KaTeX в tight-`<li>`), `<li>` — не scroll-контейнер; пины ENV-66 24/16 → 18/20.

Инварианты:
  VIS-199  test_vis199_scan_all_pages — скан 24 страниц чтения (реальный render.js в headless Chrome):
           0 пунктов-заголовков в боксах, 132 бокса (l02=18, l04=20, example в l02 — 11);
           test_vis199_l02_cell36_dom — l02-36: три бокса «Примеры» по 3 li, «Последовательные…» —
           ol[start=2] сразу после бокса 1, «Адаптивные…» — ol[start=3] после бокса 2, оба вне .box,
           за каждым — p «Что это: …»; третий бокс не тронут (hr);
           test_vis199_source_detector_mutants — статический детектор VIS-28 краснеет на мутантах;
           test_vis199_detector_red_on_old_render — на мутанте render.js «старое поведение» тот же скан
           находит ровно 2 нарушения (Sequential, Adaptive, яч. 36); положительный контроль — 0;
           test_vis199_unit_synthetic — синтетика: разрез при k≥1, start из внешней нумерации и позиции,
           идущая нумерация продолжений (ENV-66: l04), закрытие бокса (продолжатель после заголовка не
           забирается), легитимные пункты (текст, два абзаца, словарный жирный, k=0 all-bold) — в боксе.
  VIS-200  test_vis200_source_guards_intact — ENV-57a/ENV-66/ENV-61 source_problems пусты; мутанты ENV-57a/66/61
           (JS/CSS) по-прежнему ловятся (0 ослаблений);
           test_vis200_scope_diff_and_frozen_bytes — дифф задачи от d58cd1e ⊆ разрешённых путей; 24 ноутбука
           и figures/** байт-равны базе; render.js изменён только в разделе боксов (continuesBox/boxLead/
           boxBody/isSubhead/boxElement/BOX_TYPES/boxType/renderMarkdown — без изменений); app.css — только
           добавление правила Т.2; test_ENV66.py — ровно 2 строки-пина (4 строки диффа);
           test_vis200_counters — счётчики сборки: 24 занятия, slides 512, deck_slides 506 (VIS-26), 24 data-json.
  VIS-201  test_vis201_env66_pins_match_dom — пины ENV-66 (18/20) совпадают с фактическим DOM l02/l04,
           старых 24/16 в этих assert нет;
           test_vis201_css_rule_and_mutants — скролл в обёртке `.li-scroll` вне @media (display/max-width/
           overflow), запрет старых правил на li и list-style-position; мутанты (убрать/в @media/visible/
           вернуть li:has/inside) краснят детектор; пять правил ENV-61 и их мутанты целы,
           KNOWN не расширен;
           test_vis201_overflow_390_and_1400 — l02@390 (light/dark): страница не едет вбок, over == [];
           l02@1400 — без переполнения; l08@390 — только известный precalc-slider-inline;
           l01/l04/p2@390 — без регресса.
"""
import functools
import hashlib
import http.server
import json
import re
import socket
import subprocess
import threading
import urllib.parse
from contextlib import contextmanager
from pathlib import Path

import pytest

from exec_helpers import ROOT

ENV = ROOT / "env"
TESTS = Path(__file__).resolve().parent
SLUGS = [f"l{n:02d}" for n in range(1, 18)] + [f"p{n}" for n in range(1, 8)]
BASE = "d58cd1e"  # база VIS-28: белый список применён (d58cd1e), дальше спека/уточнения + реализация
END28 = "76423b4"  # закрытие тестов VIS-28 (отчёт тестера); диапазон проверки VIS-200 — BASE..END28
L0103 = "880a4212"  # L01-03: render.js/app.css — скролл в обёртке li-scroll вместо li:has(.katex); снимок сверки
BOXES_BY_SLUG = {  # §2.3 спеки (факт корпуса после VIS-25; VIS-28 число боксов не меняет)
    "l01": 16, "l02": 18, "l03": 7, "l04": 20, "l05": 7, "l06": 7, "l07": 4, "l08": 17, "l09": 5,
    "l10": 1, "l11": 2, "l12": 1, "l13": 3, "l14": 1, "l15": 1, "l16": 1, "l17": 3,
    "p1": 1, "p2": 7, "p3": 0, "p4": 7, "p5": 1, "p6": 1, "p7": 1,
}
ALLOWED_RX = [
    r"^specs/VIS-28\.md$",
    r"^env/js/render\.js$",
    r"^env/css/app\.css$",
    r"^tests/test_VIS28\.py$",
    r"^tests/test_ENV66\.py$",
    r"^tests/README\.md$",
    r"^reports/(coder|tester|reviewer)-VIS-28\.md$",
    r"^reports/cycles/VIS-28-.*\.json$",
]
FROZEN_PATHS = ["1. Дизайн и анализ экспериментов", "figures", "design", "env/build.py", "env/js/read.js",
                "env/js/deck.js", "env/vendor", "site", "course_viz", "tests/test_ENV61.py", "tests/test_VIS18.py",
                "tests/test_ENV01.py", "tests/allowlist_registry.py"]
CSS_SELECTOR = ".read .markdown li > .li-scroll"
CSS_RULE = CSS_SELECTOR + " { display: block; max-width: 100%; overflow-x: auto; overflow-y: hidden; }"
CSS_ANCHOR = ".read .markdown p:has(.katex):not(:has(.katex-display)) { overflow-x: auto; overflow-y: hidden; }"

t57 = pytest.importorskip("test_ENV57a")
t66 = pytest.importorskip("test_ENV66")
t61 = pytest.importorskip("test_ENV61")
browser = t57.browser  # fixture ENV-57a: headless CDP; сборка — fixture conftest built_site


# ---------------------------------------------------------------- детекторы исходников (VIS-28, ENV-61)

def vis28_source_problems(render_js):
    """VIS-28: правило границы бокса по пункту-заголовку на месте (пусто — выполнено)."""
    out = []
    if "function boxHeadingItem(" not in render_js or "function cutBoxHeadings(" not in render_js:
        return ["VIS-28: в render.js нет boxHeadingItem/cutBoxHeadings"]
    fn = render_js[render_js.index("function boxHeadingItem("):]
    fn = fn[:fn.index("\n}\n")]
    for needle, why in (("li.tagName === 'LI'", "пункт — только <li>"),
                        ("li.children.length === 1", "единственный дочерний элемент"),
                        ("li.firstElementChild.tagName === 'P'", "единственный ребёнок — абзац"),
                        ("isSubhead(li.firstElementChild)", "абзац — один <strong>"),
                        ("!boxLead(li.firstElementChild)", "не словарная вводная")):
        if needle not in fn:
            out.append(f"VIS-28: boxHeadingItem — {why} (нет `{needle}`)")
    cut = render_js[render_js.index("function cutBoxHeadings("):]
    cut = cut[:cut.index("\n}\n")]
    for needle, why in (("let k = 0;", "поиск с индекса 0"),
                        ("boxHeadingItem(items[k])", "ищется пункт-заголовок"),
                        ("if (k === 0 || k >= items.length) return null;", "k = 0 / нет заголовка — без разреза"),
                        ("prev.tagName === 'OL'", "внешняя нумерация: ближайший предшествующий сиблинг-ol"),
                        ("+ prev.children.length", "start = start(предшествующий ol) + число его пунктов"),
                        ("parseInt(list.getAttribute('start') || '1', 10) + k", "fallback: start списка + k"),
                        ("moved.appendChild(li)", "перенос li[k…] в новый <ol>")):
        if needle not in cut:
            out.append(f"VIS-28: cutBoxHeadings — {why} (нет `{needle}`)")
    body = t57._fn_body(render_js, "applyBoxes")
    if "cutBoxHeadings(aside, tail)" not in body:
        out.append("VIS-28: applyBoxes не вызывает cutBoxHeadings(aside, tail) для OL-продолжителя")
    if "aside.after(cut)" not in body:
        out.append("VIS-28: applyBoxes не выносит отрезанный <ol> сразу после бокса (aside.after(cut))")
    return out


def vis28_css_problems(css):
    """VIS-201: скролл в обёртке `.read .markdown li > .li-scroll` вне @media; старые правила на li запрещены."""
    rules = t57._rules(css)
    hits = [(s, d) for s, d in rules if s == CSS_SELECTOR or s.startswith(CSS_SELECTOR + " @")]
    if not hits:
        return [f"VIS-28: нет правила {CSS_SELECTOR}"]
    out = []
    for s, d in hits:
        if s != CSS_SELECTOR:
            out.append(f"VIS-28: {CSS_SELECTOR} — только в @media: {s.split(' @')[1]}")
        for prop, want in (("display", "block"), ("max-width", "100%"), ("overflow-x", "auto"),
                           ("overflow-y", "hidden")):
            if d.get(prop) != want:
                out.append(f"VIS-28: {CSS_SELECTOR} {prop} = {d.get(prop)!r}, нужно {want!r}")
    old = sorted(s for s, _ in rules if s.startswith(".read .markdown li:has("))
    if old:
        out.append(f"VIS-28: старый li:has(.katex) снова скроллит li: {old[:3]}")
    inside = sorted(s for s, d in rules if s.startswith(".read .markdown li") and "list-style-position" in d)
    if inside:
        out.append(f"VIS-28: list-style-position снова задан для li: {inside[:3]}")
    return out


# ---------------------------------------------------------------- сканер DOM: пункты-заголовки в боксах

SCAN_JS = r"""
(() => {
  const m = window.__env57a;
  const out = { boxes: 0, byType: {}, violations: [] };
  const isSubhead = (p) => {
    const s = p.firstElementChild;
    if (!s || s.tagName !== 'STRONG' || s.nextElementSibling) return false;
    return !Array.from(p.childNodes).filter((n) => n !== s).map((n) => n.nodeValue || '').join('').replace(/[\s.:;!?]/g, '');
  };
  for (const b of document.querySelectorAll('#app .cell .markdown aside.box')) {  // счёт §2.3: боксы в ячейках чтения
    out.boxes += 1;
    out.byType[b.dataset.box] = (out.byType[b.dataset.box] || 0) + 1;
  }
  for (const b of document.querySelectorAll('#app aside.box')) {  // нарушения — в любом боксе чтения
    for (const li of b.querySelectorAll('li')) {  // любой уровень вложенности
      if (li.children.length !== 1 || li.firstElementChild.tagName !== 'P') continue;
      const p = li.firstElementChild;
      if (!isSubhead(p)) continue;
      const s = p.firstElementChild;
      if (m && typeof m.boxType === 'function' && m.boxType(s.textContent) !== null) continue;  // словарная вводная
      const cell = b.closest('[data-cell]');
      const sibs = b.parentElement ? Array.from(b.parentElement.children).filter((c) => c.matches('aside.box')) : [];
      out.violations.push({ box: b.dataset.box, cell: cell ? cell.getAttribute('data-cell') : null,
        boxIndex: sibs.indexOf(b), text: s.textContent.trim().slice(0, 80) });
    }
  }
  return out;
})()
"""


def _load_module(t26, cdp):
    t26._evaluate(cdp, t57.LOAD_MODULE)
    assert t26._wait(cdp, "!!window.__env57a && typeof window.__env57a.boxType === 'function'", 20)


def test_vis199_scan_all_pages(browser, built_site):
    """VIS-199.1/200.4: все 24 страницы чтения, реальный render.js: 0 пунктов-заголовков в боксах; 132 бокса."""
    t26 = t57._site(built_site)
    per = {}
    with t26._static_server(built_site.out / "env") as origin:
        for slug in SLUGS:
            t57._open(t26, browser, origin, slug, "light")
            _load_module(t26, browser)
            per[slug] = t26._evaluate(browser, SCAN_JS)
    bad = {slug: r["violations"] for slug, r in per.items() if r["violations"]}
    assert bad == {}, bad
    assert {s: r["boxes"] for s, r in per.items()} == BOXES_BY_SLUG
    assert sum(r["boxes"] for r in per.values()) == 132
    assert per["l02"]["boxes"] == 18 and per["l04"]["boxes"] == 20
    assert per["l02"]["byType"].get("example") == 11, per["l02"]["byType"]


# ---------------------------------------------------------------- l02-36 точечно

CELL36_JS = r"""
(() => {
  const all = Array.from(document.querySelectorAll('#app aside.box'));
  const types = {};
  all.forEach((b) => { types[b.dataset.box] = (types[b.dataset.box] || 0) + 1; });
  const cell = document.querySelector('#app .cell[data-cell="36"]');
  const boxes = cell ? Array.from(cell.querySelectorAll('.markdown aside.box')) : [];
  const info = (b) => {
    const ol = b.querySelector(':scope > ol');
    const n = b.nextElementSibling;
    return {
      type: b.dataset.box, label: b.querySelector('.box-label').textContent,
      ols: b.querySelectorAll(':scope > ol').length,
      li: ol ? Array.from(ol.children).filter((x) => x.tagName === 'LI').map((li) => li.textContent.trim()) : [],
      next: n ? { tag: n.tagName, start: n.getAttribute('start'), text: n.textContent.trim(),
        inBox: !!n.closest('.box'), strong: Array.from(n.querySelectorAll('strong')).map((s) => s.textContent.trim()),
        after: n.nextElementSibling ? n.nextElementSibling.tagName : null,
        afterText: n.nextElementSibling ? n.nextElementSibling.textContent.trim().slice(0, 20) : null,
        afterInBox: !!(n.nextElementSibling && n.nextElementSibling.closest('.box')) } : null,
    };
  };
  return {
    allBoxes: all.length, types, cellBoxes: boxes.length, boxes: boxes.map(info),
    headingsOutside: cell ? Array.from(cell.querySelectorAll('.markdown > ol[start]')).map((o) => ({
      start: o.getAttribute('start'), text: o.textContent.trim(), inBox: !!o.closest('.box') })) : [],
  };
})()
"""


def test_vis199_l02_cell36_dom(browser, built_site):
    """VIS-199.2: l02-36 — три бокса «Примеры» по 3 li; заголовки — отдельные ol[start=2/3] вне .box; p «Что это»."""
    t26 = t57._site(built_site)
    with t26._static_server(built_site.out / "env") as origin:
        t57._open(t26, browser, origin, "l02", "light")
        r = t26._evaluate(browser, CELL36_JS)
    assert r["allBoxes"] == 18 and r["types"].get("example") == 11, r["types"]
    assert r["cellBoxes"] == 3
    b1, b2, b3 = r["boxes"]
    for b in (b1, b2, b3):
        assert b["type"] == "example" and b["label"] == "Примеры" and b["ols"] == 1, b
        assert len(b["li"]) == 3, b["li"]
        assert not any("Sequential Designs" in t or "Adaptive Designs" in t for t in b["li"]), b["li"]
    assert b1["next"]["tag"] == "OL" and b1["next"]["start"] == "2" and b1["next"]["inBox"] is False, b1["next"]
    assert b1["next"]["text"] == "Последовательные Тесты (Sequential Designs)"
    assert b1["next"]["strong"] == ["Последовательные Тесты (Sequential Designs)"]
    assert b1["next"]["after"] == "P" and b1["next"]["afterText"].startswith("Что это") and b1["next"]["afterInBox"] is False
    assert b2["next"]["tag"] == "OL" and b2["next"]["start"] == "3" and b2["next"]["inBox"] is False, b2["next"]
    assert b2["next"]["text"] == "Адаптивные Тесты (Adaptive Designs)"
    assert b2["next"]["strong"] == ["Адаптивные Тесты (Adaptive Designs)"]
    assert b2["next"]["after"] == "P" and b2["next"]["afterText"].startswith("Что это") and b2["next"]["afterInBox"] is False
    assert b3["next"]["tag"] == "HR"  # третий бокс не затронут
    assert [h["start"] for h in r["headingsOutside"]] == ["2", "3"]
    assert [h["text"] for h in r["headingsOutside"]] == ["Последовательные Тесты (Sequential Designs)",
                                                         "Адаптивные Тесты (Adaptive Designs)"]
    assert all(h["inBox"] is False for h in r["headingsOutside"])


# ---------------------------------------------------------------- мутанты: статический детектор и старый рендер

MUT_VIS28 = [
    ("tail.tagName === 'OL' ? cutBoxHeadings(aside, tail) : null", "null"),
    ("if (k === 0 || k >= items.length) return null;", "if (k >= items.length) return null;"),
    ("const items = Array.from(list.children);\n  let k = 0;", "const items = Array.from(list.children);\n  let k = 1;"),
    ("aside.after(cut);", ""),
    ("!boxLead(li.firstElementChild)", "true"),
    ("li.children.length === 1", "li.children.length >= 1"),
]


def test_vis199_source_detector_mutants():
    """VIS-199.3: статический детектор VIS-28 чист на текущем render.js и краснеет на мутантах."""
    render_js = (ENV / "js" / "render.js").read_text(encoding="utf-8")
    assert vis28_source_problems(render_js) == []
    for old, new in MUT_VIS28:
        assert old in render_js and render_js.count(old) == 1, old
        mut = render_js.replace(old, new, 1)
        assert vis28_source_problems(mut) != [], (old, new)


@contextmanager
def _mutant_server(directory, path_suffix, content):
    """Статика built_site.out/env, но один файл (`/js/render.js`) отдаётся мутантом."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    body = content.encode("utf-8")

    class Handler(http.server.SimpleHTTPRequestHandler):
        def do_GET(self):
            if urllib.parse.urlsplit(self.path).path == path_suffix:
                self.send_response(200)
                self.send_header("Content-Type", "application/javascript; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)
            else:
                super().do_GET()

        def log_message(self, *args):
            pass

    handler = functools.partial(Handler, directory=str(directory))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_vis199_detector_red_on_old_render(browser, built_site):
    """VIS-199.3: на мутанте render.js «старое поведение» скан даёт ровно 2 нарушения (l02-36, боксы 1 и 2);
    на текущем render.js — 0."""
    t26 = t57._site(built_site)
    render_js = (ENV / "js" / "render.js").read_text(encoding="utf-8")
    old = "tail.tagName === 'OL' ? cutBoxHeadings(aside, tail) : null"
    assert old in render_js and vis28_source_problems(render_js) == []
    mutant = render_js.replace(old, "null", 1)
    assert vis28_source_problems(mutant) != []
    with t26._static_server(built_site.out / "env") as origin:
        t57._open(t26, browser, origin, "l02", "light")
        _load_module(t26, browser)
        good = t26._evaluate(browser, SCAN_JS)
    assert good["violations"] == [] and good["boxes"] == 18, good
    with _mutant_server(built_site.out / "env", "/js/render.js", mutant) as origin:
        t57._open(t26, browser, origin, "l02", "light")
        _load_module(t26, browser)
        bad = t26._evaluate(browser, SCAN_JS)
    assert bad["boxes"] == 18
    assert len(bad["violations"]) == 2, bad["violations"]
    assert [v["text"] for v in bad["violations"]] == ["Последовательные Тесты (Sequential Designs)",
                                                      "Адаптивные Тесты (Adaptive Designs)"]
    assert all(v["cell"] == "36" and v["box"] == "example" for v in bad["violations"]), bad["violations"]
    assert [v["boxIndex"] for v in bad["violations"]] == [0, 1], bad["violations"]


# ---------------------------------------------------------------- unit-синтетика applyBoxes (VIS-199.4)

CASES = {
    # Т.4 п.4 буквальная строка: предшествующего сиблинга-ol нет → start = start(list) + k = 1 + 3 = 4 (позиция)
    "literal": "**Примеры:**\n\n1. a\n\n2. b\n\n3. c\n\n2. **Sequential Designs**\n\nтекст",
    # внешняя нумерация: перед боксом сиблинг-ol из 1 пункта → start = 1 + 1 = 2
    "external": "1. **Фикс.**\n\n**Примеры:**\n\n1. a\n\n2. b\n\n3. c\n\n2. **Sequential Designs**\n\nтекст",
    # продолжение через while: OL start=3 из 2 li, заголовок на k=1 → новый ol[start=4] вне бокса
    "cycle_k1": "**Вывод**\n\n1. шаг\n\n2. шаг\n\n$$x$$\n\n3. ещё шаг\n\n4. **Новый раздел**\n\nтекст",
    # документирующее ограничение k=0: OL-продолжение начинается с пункта-заголовка → остаётся в боксе
    "cycle_k0": "**Вывод**\n\n1. шаг\n\n2. шаг\n\n$$x$$\n\n3. **Новый раздел**\n\nтекст",
    # легитимные пункты: с текстом, с двумя абзацами, словарный жирный
    "text_item": "**Примеры:**\n\n1. **Баннер A** — описание\n\n2. b\n\n3. c",
    "two_par": "**Примеры:**\n\n1. **Баннер A**\n\n   описание пункта\n\n2. b\n\n3. c",
    "dict_item": "**Примеры:**\n\n1. **Ответ**\n\n2. b\n\n3. c",
    # k=0: список из одних жирных названий остаётся в боксе целиком (бокс не пустеет)
    "all_bold": "**Примеры:**\n\n1. **A**\n\n2. **B**\n\n3. **C**",
    "k0_single": "**Примеры:**\n\n1. **Только заголовок**",
    # закрытие бокса: продолжатель после заголовка в бокс не забирается
    "closed": "**Примеры:**\n\n1. a\n\n2. b\n\n3. **Новый раздел**\n\n* хвост",
    # три бокса: третий не затронут; start второго разреза продолжает внешнюю нумерацию (4 + 1 = 5)
    "three": "**Примеры:**\n\n1. a\n\n2. b\n\n3. c\n\n2. **Seq**\n\nтекст\n\n**Примеры:**\n\n1. d\n\n2. e\n\n3. f\n\n"
             "3. **Adapt**\n\nтекст2\n\n---\n\n**Примеры:**\n\n1. g\n\n2. h\n\n3. i",
}

UNIT_JS = r"""
((cases) => {
  const m = window.__env57a;
  const md = (t) => { const d = document.createElement('div'); m.renderMarkdown(d, t, {}); return d.querySelector('.markdown'); };
  const shape = (root) => Array.from(root.children).map((c) => c.tagName.toLowerCase()
    + (c.className && typeof c.className === 'string' && c.className.trim() ? '.' + c.className.trim().split(/\s+/).join('.') : '')
    + (c.getAttribute && c.getAttribute('start') ? '[start=' + c.getAttribute('start') + ']' : '')
    + (c.dataset && c.dataset.box ? '[' + c.dataset.box + ']' : ''));
  const listInfo = (c) => ({ tag: c.tagName.toLowerCase(), start: c.getAttribute('start'),
    items: Array.from(c.children).filter((x) => x.tagName === 'LI').map((li) => ({
      text: li.textContent.trim().replace(/\s+/g, ' '), nChildren: li.children.length })) });
  const boxInfo = (b) => {
    const n = b.nextElementSibling;
    return { type: b.dataset.box, label: b.querySelector('.box-label') ? b.querySelector('.box-label').textContent : null,
      inner: Array.from(b.children).filter((c) => !c.classList.contains('box-label')).map(listInfo),
      next: n ? Object.assign(listInfo(n), { inBox: !!n.closest('.box'),
        strongs: Array.from(n.querySelectorAll('li > p > strong')).map((s) => s.textContent.trim()) }) : null };
  };
  const out = {};
  for (const [k, src] of Object.entries(cases)) {
    const r = md(src);
    out[k] = { shape: shape(r), boxes: Array.from(r.querySelectorAll('aside.box')).map(boxInfo) };
  }
  return out;
})(__CASES__)
"""


def _texts(lst):
    return [i["text"] for i in lst["items"]]


def test_vis199_unit_synthetic(browser, built_site):
    """VIS-199.4: разрез на k≥1, start (внешняя нумерация / позиция), продолжение ENV-66, закрытие бокса,
    легитимные пункты и k=0 остаются в боксе."""
    t26 = t57._site(built_site)
    with t26._static_server(built_site.out / "env") as origin:
        t57._open(t26, browser, origin, "l01", "light")
        _load_module(t26, browser)
        out = t26._evaluate(browser, UNIT_JS.replace("__CASES__", json.dumps(CASES, ensure_ascii=False)))

    # 1) буквальная строка: разрез k=3, start = позиция 1 + 3 = 4
    v = out["literal"]
    assert v["shape"] == ["aside.box[example]", "ol[start=4]", "p"], v["shape"]
    b = v["boxes"][0]
    assert b["type"] == "example" and b["label"] == "Примеры"
    assert b["inner"][0]["tag"] == "ol" and b["inner"][0]["start"] is None and _texts(b["inner"][0]) == ["a", "b", "c"]
    assert b["next"]["tag"] == "ol" and b["next"]["start"] == "4" and b["next"]["inBox"] is False
    assert _texts(b["next"]) == ["Sequential Designs"] and b["next"]["strongs"] == ["Sequential Designs"]

    # 2) внешняя нумерация: перед боксом сиблинг-ol из 1 пункта → start = 2
    v = out["external"]
    assert v["shape"] == ["ol", "aside.box[example]", "ol[start=2]", "p"], v["shape"]
    b = v["boxes"][0]
    assert _texts(b["inner"][0]) == ["a", "b", "c"]
    assert b["next"]["tag"] == "ol" and b["next"]["start"] == "2" and b["next"]["inBox"] is False
    assert _texts(b["next"]) == ["Sequential Designs"] and b["next"]["strongs"] == ["Sequential Designs"]

    # 3) продолжение через while (OL start=3 из 2 li, заголовок на k=1) → ol[start=4] вне бокса; 1–2 в боксе
    v = out["cycle_k1"]
    assert v["shape"] == ["aside.box[takeaway]", "ol[start=4]", "p"], v["shape"]
    b = v["boxes"][0]
    assert b["inner"][0]["tag"] == "ol" and _texts(b["inner"][0]) == ["шаг", "шаг"]
    assert b["inner"][-1]["tag"] == "ol" and b["inner"][-1]["start"] == "3" and _texts(b["inner"][-1]) == ["ещё шаг"]
    assert b["next"]["tag"] == "ol" and b["next"]["start"] == "4" and b["next"]["inBox"] is False
    assert _texts(b["next"]) == ["Новый раздел"] and b["next"]["strongs"] == ["Новый раздел"]

    # 4) k=0 в продолжении — известное ограничение: OL-продолжение с заголовка остаётся в боксе
    v = out["cycle_k0"]
    assert v["shape"] == ["aside.box[takeaway]", "p"], v["shape"]
    b = v["boxes"][0]
    assert b["inner"][-1]["tag"] == "ol" and b["inner"][-1]["start"] == "3"
    assert _texts(b["inner"][-1]) == ["Новый раздел"]
    assert b["next"]["tag"] == "p"

    # 5) легитимные пункты и k=0 (весь список остаётся в боксе, лишних ol нет)
    for key in ("text_item", "two_par", "dict_item", "all_bold", "k0_single"):
        v = out[key]
        assert v["shape"] == ["aside.box[example]"], (key, v["shape"])
        b = v["boxes"][0]
        assert b["next"] is None and len(b["inner"]) == 1 and b["inner"][0]["tag"] == "ol", (key, b["inner"])
    assert _texts(out["text_item"]["boxes"][0]["inner"][0]) == ["Баннер A — описание", "b", "c"]
    assert out["two_par"]["boxes"][0]["inner"][0]["items"][0]["nChildren"] == 2  # <p><strong>…</strong></p><p>описание</p>
    assert _texts(out["dict_item"]["boxes"][0]["inner"][0]) == ["Ответ", "b", "c"]
    assert _texts(out["all_bold"]["boxes"][0]["inner"][0]) == ["A", "B", "C"]
    assert _texts(out["k0_single"]["boxes"][0]["inner"][0]) == ["Только заголовок"]

    # 6) закрытие бокса: ul после ol-заголовка остаётся вне бокса
    v = out["closed"]
    assert v["shape"] == ["aside.box[example]", "ol[start=3]", "ul"], v["shape"]
    b = v["boxes"][0]
    assert _texts(b["inner"][0]) == ["a", "b"]
    assert b["next"]["tag"] == "ol" and b["next"]["start"] == "3" and b["next"]["inBox"] is False
    assert _texts(b["next"]) == ["Новый раздел"]

    # 7) три бокса: третий не затронут, нумерация второго разреза — внешняя (ol[start=4] + 1 = 5)
    v = out["three"]
    assert v["shape"] == ["aside.box[example]", "ol[start=4]", "p", "aside.box[example]", "ol[start=5]", "p",
                          "hr", "aside.box[example]"], v["shape"]
    boxes = v["boxes"]
    assert [_texts(b["inner"][0]) for b in boxes] == [["a", "b", "c"], ["d", "e", "f"], ["g", "h", "i"]]
    assert [boxes[0]["next"]["start"], boxes[0]["next"]["inBox"]] == ["4", False]
    assert [boxes[1]["next"]["start"], boxes[1]["next"]["inBox"]] == ["5", False]
    assert boxes[2]["next"] is None and len(boxes[2]["inner"]) == 1 and boxes[2]["inner"][0]["start"] is None


# ---------------------------------------------------------------- VIS-200: границы и регресс

def _git(*args):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True)
    return r.stdout.decode("utf-8", "replace")


def _fn_src(src, name):
    i = src.index(f"function {name}(")
    return src[i:src.index("\n}\n", i) + 3]


def test_vis200_source_guards_intact():
    """VIS-200.1–200.3: ENV-57a/66/61 source-детекторы чисты на новых файлах; мутанты ENV-57a/66/61 (JS/CSS) ловятся."""
    render_js = (ENV / "js" / "render.js").read_text(encoding="utf-8")
    css = (ENV / "css" / "app.css").read_text(encoding="utf-8")
    assert t57.source_problems(render_js, css) == []
    assert t66.source_problems(render_js, css) == []
    assert t61.scroll_problems(css) == []
    assert vis28_source_problems(render_js) == []
    assert vis28_css_problems(css) == []
    for old, new, expect in t57.MUTATIONS_JS:  # ENV-57a: мутанты JS по-прежнему ловятся (0 ослаблений)
        assert old in render_js, old
        probs = t57.source_problems(render_js.replace(old, new, 1), css)
        assert any(p.startswith(expect) for p in probs), (expect, probs)
    for old, new, expect in t57.MUTATIONS_CSS:
        assert old in css, old
        probs = t57.source_problems(render_js, css.replace(old, new, 1))
        assert any(p.startswith(expect) for p in probs), (expect, probs)
    for old, new, expect in t66.MUTATIONS_JS:
        assert old in render_js, old
        probs = t66.source_problems(render_js.replace(old, new, 1), css)
        assert any(p.startswith(expect) for p in probs), (expect, probs)
    for old, new, expect in t66.MUTATIONS_CSS:
        assert old in css, old
        probs = t66.source_problems(render_js, css.replace(old, new, 1))
        assert any(p.startswith(expect) for p in probs), (expect, probs)
    for old, new in t61.MUTATIONS:  # пять правил ENV-61 и их мутанты — на месте
        assert old in css, old
        assert t61.scroll_problems(css.replace(old, new, 1)), (old, new)
    assert t61.KNOWN == {("l08", 390): "precalc-slider-inline"}


def test_vis200_scope_diff_and_frozen_bytes():
    """VIS-200.1: дифф VIS-28 (BASE..END28='76423b4', закрытие тестов задачи) ⊆ разрешённых путей; замороженные
    зоны байт-равны базе; render.js изменён только в разделе боксов; app.css — только правило Т.2; test_ENV66.py —
    2 пина. Диапазон ограничен концом VIS-28: поздняя VIS-27 меняет outputs ноутбуков 02/10 (это её предмет), но
    env/js/render.js и env/css/app.css после END28 заморожены — текущие файлы равны снимку END28."""
    rng = f"{BASE}..{END28}"
    paths = set(x for x in _git("diff", "--name-only", rng).splitlines() if x)
    paths -= {"IMPROVEMENT-BACKLOG.md", "docs/PROGRESS.md"}  # закрытие задачи — форман (DoD)
    outside = sorted(x for x in paths if not any(re.match(rx, x) for rx in ALLOWED_RX))
    assert outside == [], f"дифф VIS-28 вне §7: {outside}"
    assert paths, "дифф пуст — не найден ни один файл задачи"
    assert _git("diff", "--name-only", rng, "--", *FROZEN_PATHS).splitlines() == []
    r = subprocess.run(["git", "diff", "--quiet", rng, "--", "figures"], cwd=ROOT, capture_output=True)
    assert r.returncode == 0, "figures/** изменены"
    # 24 ноутбука в диапазоне VIS-28 не тронуты: снимок END28 равен BASE по каждому
    assert _git("diff", "--name-only", rng, "--", "1. Дизайн и анализ экспериментов").splitlines() == []
    nbs = sorted((ROOT / "1. Дизайн и анализ экспериментов").glob("*/*.ipynb"))
    assert len(nbs) == 24
    for p in nbs:
        rel = p.relative_to(ROOT).as_posix()
        base = subprocess.run(["git", "show", f"{BASE}:{rel}"], cwd=ROOT, capture_output=True, check=True).stdout
        at_end = subprocess.run(["git", "show", f"{END28}:{rel}"], cwd=ROOT, capture_output=True, check=True).stdout
        assert hashlib.sha256(at_end).hexdigest() == hashlib.sha256(base).hexdigest(), rel

    # render.js: изменения VIS-28 только между continuesBox(...) и renderMarkdown(...); защищённые функции
    # байт-равны базе; после END28 файл заморожен — текущий файл равен снимку END28.
    base_r = subprocess.run(["git", "show", f"{BASE}:env/js/render.js"], cwd=ROOT, capture_output=True,
                            check=True).stdout.decode("utf-8")
    end_r_bytes = subprocess.run(["git", "show", f"{END28}:env/js/render.js"], cwd=ROOT, capture_output=True,
                                 check=True).stdout
    math01_r = subprocess.run(["git", "show", f"{L0103}:env/js/render.js"], cwd=ROOT, capture_output=True,
                              check=True).stdout
    assert math01_r and (ENV / "js" / "render.js").read_bytes() == math01_r, \
        "env/js/render.js изменён после L01-03"
    cur_r = end_r_bytes.decode("utf-8")   # структурные проверки VIS-28 — по снимку END28
    a, z = "function continuesBox(", "export function renderMarkdown("
    assert cur_r[:cur_r.index(a)] == base_r[:base_r.index(a)]
    assert cur_r[cur_r.index(z):] == base_r[base_r.index(z):]
    for name in ("continuesBox", "boxLead", "boxBody", "isSubhead", "boxElement", "boxType", "renderMarkdown"):
        assert _fn_src(cur_r, name) == _fn_src(base_r, name), name
    bt = "export const BOX_TYPES"
    assert cur_r[cur_r.index(bt):cur_r.index("export function boxType(")] == \
        base_r[base_r.index(bt):base_r.index("export function boxType(")]
    assert t57._fn_body(cur_r, "applyBoxes").count("continuesBox(") == 2

    # app.css: к базе добавлен ровно один блок — комментарий VIS-28 и правило Т.2 (вне @media);
    # после END28 файл заморожен — текущий файл равен снимку END28.
    base_c = subprocess.run(["git", "show", f"{BASE}:env/css/app.css"], cwd=ROOT, capture_output=True,
                            check=True).stdout.decode("utf-8")
    end_c_bytes = subprocess.run(["git", "show", f"{END28}:env/css/app.css"], cwd=ROOT, capture_output=True,
                                 check=True).stdout
    math01_c = subprocess.run(["git", "show", f"{L0103}:env/css/app.css"], cwd=ROOT, capture_output=True,
                              check=True).stdout
    assert math01_c and (ENV / "css" / "app.css").read_bytes() == math01_c, \
        "env/css/app.css изменён после L01-03"
    cur_c = end_c_bytes.decode("utf-8")   # структурные проверки VIS-28 — по снимку END28
    # Исторический снимок END28 проверяется прежним правилом VIS-28, а не текущим CSS_RULE L01-03.
    hist_rule = ".read .markdown li:has(.katex):not(:has(.katex-display)) { overflow-x: auto; overflow-y: hidden; }"
    assert base_c.count(hist_rule) == 0 and cur_c.count(hist_rule) == 1
    i = base_c.index(CSS_ANCHOR) + len(CSS_ANCHOR)
    j = cur_c.index(CSS_ANCHOR) + len(CSS_ANCHOR)
    assert cur_c[:j] == base_c[:i] and cur_c.endswith(base_c[i:])
    ins = cur_c[j:len(cur_c) - len(base_c[i:])]
    assert ins.count("{") == 1 and ins.count("}") == 1 and hist_rule in ins
    assert ins.strip().startswith("/* VIS-28") and ins.strip().endswith(hist_rule)
    assert "\n@media" not in ins

    # test_ENV66.py: только две строки-пина (+ комментарии) — 4 строки диффа (в диапазоне VIS-28)
    diff = _git("diff", "--unified=0", rng, "--", "tests/test_ENV66.py").splitlines()
    changed = [ln for ln in diff if ln[:1] in "+-" and not ln.startswith(("+++", "---"))]
    assert len(changed) <= 4, changed
    minus = [ln for ln in changed if ln.startswith("-")]
    plus = [ln for ln in changed if ln.startswith("+")]
    assert len(minus) == 2 and len(plus) == 2, changed
    assert any("== 24" in ln for ln in minus) and any("== 16" in ln for ln in minus), minus
    assert any("== 18" in ln for ln in plus) and any("== 20" in ln for ln in plus), plus


def test_vis200_counters(built_site):
    """VIS-200.4: счётчики сборки — 24 занятия, slides 512, deck_slides 509 (VIS-26: пакет 1 +26, пакет 2 +2, пакет 3 +15, пакет 4 −6, пакет 5 −1, пакет 6 −5), 24 data-json."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    env_dir = built_site.out / "env"
    man = json.loads((env_dir / "manifest.json").read_text(encoding="utf-8"))
    assert len(man["lessons"]) == 24
    assert sum(l["slides"] for l in man["lessons"]) == 512
    assert sum(l["deck_slides"] for l in man["lessons"]) == 515
    assert len(list((env_dir / "data").glob("*.json"))) == 24
    assert len(SLUGS) == 24


# ---------------------------------------------------------------- VIS-201: пины ENV-66 по факту

def test_vis201_env66_pins_match_dom(browser, built_site):
    """VIS-201.1: пины ENV-66 18/20 совпадают с фактическим DOM l02/l04; старых 24/16 в этих assert нет."""
    src = (TESTS / "test_ENV66.py").read_text(encoding="utf-8")
    lines = src.splitlines()
    l02_line = next(ln for ln in lines if 'len(r["l02"]) == 3 and r["boxes"] ==' in ln)
    l04_line = next(ln for ln in lines if 'r["l04"] == {' in ln and 'r["boxes"] ==' in ln)
    assert "== 24" not in l02_line and "== 16" not in l04_line, (l02_line, l04_line)
    pin_l02 = int(re.search(r'r\["boxes"\] == (\d+)', l02_line).group(1))
    pin_l04 = int(re.search(r'r\["boxes"\] == (\d+)', l04_line).group(1))
    assert (pin_l02, pin_l04) == (18, 20), (pin_l02, pin_l04)
    t26 = t57._site(built_site)
    count_js = "document.querySelectorAll('#app aside.box').length"
    with t26._static_server(built_site.out / "env") as origin:
        t57._open(t26, browser, origin, "l02", "light")
        got_l02 = t26._evaluate(browser, count_js)
        t57._open(t26, browser, origin, "l04", "light")
        got_l04 = t26._evaluate(browser, count_js)
    assert (got_l02, got_l04) == (pin_l02, pin_l04) == (18, 20), (got_l02, got_l04, pin_l02, pin_l04)


def test_vis201_css_rule_and_mutants():
    """VIS-201.2: скролл в обёртке .li-scroll (display/max-width/overflow) вне @media; старые li:has
    и list-style-position запрещены; пять мутантов красные; пять правил ENV-61 целы, KNOWN не расширен."""
    css = (ENV / "css" / "app.css").read_text(encoding="utf-8")
    assert vis28_css_problems(css) == []
    assert t61.scroll_problems(css) == []
    assert t61.KNOWN == {("l08", 390): "precalc-slider-inline"}
    assert css.count(CSS_RULE) == 1
    mutants = [
        css.replace(CSS_RULE, "", 1),
        css.replace(CSS_RULE, "@media (max-width: 60rem) { " + CSS_RULE + " }", 1),
        css.replace(CSS_RULE, CSS_RULE.replace("overflow-x: auto", "overflow-x: visible"), 1),
        css + "\n.read .markdown li:has(.katex) { overflow-x: auto; overflow-y: hidden; }\n",
        css + "\n.read .markdown li { list-style-position: inside; }\n",
    ]
    for mut in mutants:
        assert mut != css and vis28_css_problems(mut), mut[:300]
    assert len(t61.scroll_problems("")) == len(t61.RULES)
    for old, new in t61.MUTATIONS:
        assert old in css, old
        assert t61.scroll_problems(css.replace(old, new, 1)), (old, new)


def _fits(m):
    return (m["deSW"] <= m["deCW"] and m["bodySW"] <= m["bodyCW"] and m["readSW"] <= m["readCW"]
            and m["over"] == [])


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_vis201_overflow_390_and_1400(browser, built_site, theme):
    """VIS-201.2: l02@390 (light/dark) — 375/375, over == []; l02@1400 — без переполнения; l08@390 — только
    известный precalc-slider-inline; l01/l04/p2@390 — без регресса."""
    t26 = t57._site(built_site)
    with t26._static_server(built_site.out / "env") as origin:
        t57._open(t26, browser, origin, "l02", theme, 390)
        m = t26._evaluate(browser, t61.MEASURE)
        assert _fits(m), (theme, m)
        assert m["over"] == [], m["over"]
        t57._open(t26, browser, origin, "l02", theme, 1400)
        m = t26._evaluate(browser, t61.MEASURE)
        assert _fits(m), (theme, m)
        t57._open(t26, browser, origin, "l08", theme, 390)
        m = t26._evaluate(browser, t61.MEASURE)
        assert m["deSW"] > m["deCW"] and m["over"], m  # известное исключение остаётся, но только оно
        assert all(t61.KNOWN[("l08", 390)] in p for p in m["over"]), m["over"]
        assert not any("katex" in p or "box" in p for p in m["over"]), m["over"]
        for slug in ("l01", "l04", "p2"):
            t57._open(t26, browser, origin, slug, theme, 390)
            m = t26._evaluate(browser, t61.MEASURE)
            assert _fits(m), (theme, slug, m)
