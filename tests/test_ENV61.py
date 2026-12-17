"""Тесты ENV-61: горизонтальный скролл страницы чтения (specs/ENV-61.md, п. 1).

Правило. Страница чтения (`read.html`, 24 занятия, обе темы) не прокручивается вбок: scrollWidth ≤ clientWidth
у html, body и `.read` при 1400 px (оглавление слева) и 390 px (телефон). Широкое содержимое прокручивается
внутри себя — блочная формула KaTeX, таблица, абзац со строковой формулой; строковый код рвётся.

Причины (замеры до правки, reports/coder-ENV-61.md §2):
  • 1400 px: колонка уже окна (оглавление 17rem, max-width 92rem), а правило ENV-51 для `.katex-display` и
    `table` действовало только в `@media (max-width: 60rem)` — формула л01 (1069 px при колонке 1048 px)
    и П2 растягивали страницу на 8 и 47 px (`pre` прокручивался внутри себя и ни при чём);
  • 390 px: скрытая MathML-копия формулы (`.katex-mathml`, `position: absolute`) в ячейке прокручиваемой
    таблицы убегала из неё (её containing block — позиционированный предок вне таблицы) и раздвигала
    documentElement у л04/л10/П1/П2 до 536…601 px;
  • 390 px: строковая формула длиннее колонки (л01 — предложение внутри $…$, 1059 px; л08) и строковый код
    без точек разрыва (`statsmodels.stats.meta_analysis.combine_effects`, л16; П3) рвали абзац.

Инварианты:
  ENV-61.1  test_env61_css_rules — пять правил живут вне @media с точными значениями; test_env61_detector_is_red —
            мутации (правило убрано, унесено в @media, иное значение) красят детектор;
  ENV-61.2  test_env61_no_horizontal_scroll — 24 занятия × {1400, 390} × {светлая, тёмная}, решения раскрыты:
            scrollWidth ≤ clientWidth у html/body/.read и ни один элемент ячейки не выходит за правый край
            колонки мимо прокручиваемого предка. Единственное известное исключение — л08 на 390 px: select
            предрасчёта (`select.precalc-select` в `.precalc-slider-inline`, ENV-57a; ширина опций) шире
            остатка линии сетки; детектор точен — переполнение ровно это, иначе красный.
"""
import re

import pytest

from exec_helpers import ROOT

ENV = ROOT / "env"
SLUGS = [f"l{n:02d}" for n in range(1, 18)] + [f"p{n}" for n in range(1, 8)]
WIDTHS = (1400, 390)
KNOWN = {("l08", 390): "precalc-slider-inline"}  # см. docstring модуля

RULES = {  # селектор → {свойство: значение}; все — вне @media
    ".read .markdown .katex-display": {"max-width": "100%", "overflow-x": "auto", "overflow-y": "hidden"},
    ".read .markdown table": {"display": "block", "max-width": "100%", "overflow-x": "auto"},
    ".read .katex": {"position": "relative"},
    ".read .markdown :is(p, li, td, th) code": {"overflow-wrap": "anywhere"},
    ".read .markdown p:has(.katex):not(:has(.katex-display))": {"overflow-x": "auto", "overflow-y": "hidden"},
}


def _rules(css):
    """[(селектор, {свойство: значение})] без комментариев; правила из @media несут суффикс « @media …» (как ENV-57a)."""
    body = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    decls = lambda text: dict((k.strip(), v.strip()) for k, v in re.findall(r"([\w-]+)\s*:\s*([^;{}]+);", text))  # noqa: E731
    out = []
    media = r"@media[^{]*\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}"
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", re.sub(media, "", body)):
        out.append((m.group(1).strip(), decls(m.group(2))))
    for mm in re.finditer(media, body):
        for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", mm.group(0)[mm.group(0).index("{"):]):
            out.append((m.group(1).strip() + " @" + mm.group(0)[:mm.group(0).index("{")].strip(), decls(m.group(2))))
    return out


def scroll_problems(css):
    """Детектор правила ENV-61.1: каждое правило из RULES есть вне @media ровно с этими значениями."""
    rules = _rules(css)
    out = []
    for selector, want in RULES.items():
        hits = [(s, d) for s, d in rules if s == selector or s.startswith(selector + " @")]
        if not hits:
            out.append(f"нет правила {selector}")
            continue
        for s, d in hits:
            if s != selector:
                out.append(f"{selector} — только в @media: {s.split(' @')[1]}")
            for prop, value in want.items():
                if d.get(prop) != value:
                    out.append(f"{selector} {prop}: {d.get(prop)!r} ≠ {value!r}")
    return out


def test_env61_css_rules():
    css = (ENV / "css" / "app.css").read_text(encoding="utf-8")
    assert scroll_problems(css) == [], scroll_problems(css)
    # узкие правила ENV-51 не продублированы внутри @media (одно место правды)
    narrow = [s for s, _ in _rules(css) if s.endswith("@media (max-width: 60rem)")]
    assert not [s for s in narrow if "katex-display" in s or s.startswith(".read .markdown table")], narrow


MUTATIONS = [  # (что заменить, на что) — каждая мутация обязана быть замечена
    (".read .markdown .katex-display { max-width: 100%; overflow-x: auto; overflow-y: hidden; }", ""),
    (".read .markdown table { display: block; max-width: 100%; overflow-x: auto; }", ""),
    (".read .katex { position: relative; }", ".read .katex { position: static; }"),
    (".read .markdown :is(p, li, td, th) code { overflow-wrap: anywhere; }",
     ".read .markdown :is(p, li, td, th) code { overflow-wrap: normal; }"),
    (".read .markdown p:has(.katex):not(:has(.katex-display)) { overflow-x: auto; overflow-y: hidden; }",
     ".read .markdown p:has(.katex):not(:has(.katex-display)) { overflow-x: auto; }"),
    (".read .markdown .katex-display { max-width: 100%; overflow-x: auto; overflow-y: hidden; }",
     "@media (max-width: 60rem) { .read .markdown .katex-display { max-width: 100%; overflow-x: auto; overflow-y: hidden; } }"),
    (".read .markdown table { display: block; max-width: 100%; overflow-x: auto; }",
     "@media (max-width: 60rem) { .read .markdown table { display: block; max-width: 100%; overflow-x: auto; } }"),
    (".read .markdown .katex-display { max-width: 100%; overflow-x: auto; overflow-y: hidden; }",
     ".read .markdown .katex-display { max-width: 100%; overflow-x: visible; overflow-y: hidden; }"),
]


@pytest.mark.parametrize("old,new", MUTATIONS)
def test_env61_detector_is_red(old, new):
    css = (ENV / "css" / "app.css").read_text(encoding="utf-8")
    assert old in css, old
    problems = scroll_problems(css.replace(old, new, 1))
    assert problems, f"мутация не замечена: {old} → {new!r}"


def test_env61_detector_green_on_head():
    """Сам детектор не «красный всегда»: на текущем css — пусто, на пустом css — пять «нет правила»."""
    css = (ENV / "css" / "app.css").read_text(encoding="utf-8")
    assert scroll_problems(css) == []
    assert len(scroll_problems("")) == len(RULES)


# ---------------------------------------------------------------- ENV-61.2: страница не едет вбок

OPEN_SOLUTIONS = "(() => { for (const d of document.querySelectorAll('#app details.practice-solution, #app details.solution')) d.open = true; return true; })()"

MEASURE = r"""
(() => {
  const de = document.documentElement, body = document.body, read = document.querySelector('#app.read') || document.querySelector('.read');  // колонка — сам main#app.read
  const rr = read.getBoundingClientRect();
  const over = [];
  for (const el of document.querySelectorAll('#app .cell *')) {
    const r = el.getBoundingClientRect();
    if (!(r.width || r.height) || r.right <= rr.right + 0.5) continue;
    let e = el.parentElement, contained = false;
    for (; e && e !== read; e = e.parentElement) { if (getComputedStyle(e).overflowX !== 'visible') { contained = true; break; } }
    if (!contained) {
      const path = [];
      for (let k = 0, x = el; k < 4 && x && x.id !== 'app'; k++, x = x.parentElement) path.unshift(x.tagName.toLowerCase() + (typeof x.className === 'string' && x.className ? '.' + x.className.trim().split(/\s+/).join('.') : '') + (x.id ? '#' + x.id : ''));
      over.push(path.join(' > '));
    }
  }
  return { deSW: de.scrollWidth, deCW: de.clientWidth, bodySW: body.scrollWidth, bodyCW: body.clientWidth,
           readSW: read.scrollWidth, readCW: read.clientWidth, over };
})()
"""


@pytest.fixture
def browser():
    t26 = pytest.importorskip("test_ENV26")
    with t26._headless() as cdp:
        yield cdp


def _open(t26, cdp, origin, slug, theme, width):
    cdp.call("Emulation.setDeviceMetricsOverride", {"width": width, "height": 900, "deviceScaleFactor": 1, "mobile": False})
    cdp.call("Page.navigate", {"url": f"{origin}/read.html?theme={theme}&env61={slug}#{slug}"})
    assert t26._wait(cdp, "document.readyState === 'complete' && document.querySelectorAll('#app .cell').length > 0"
                          f" && performance.getEntriesByType('resource').some((e) => e.name.endsWith('/data/{slug}.json'))"), f"чтение {slug} не отрисовалось"
    t26._evaluate(cdp, OPEN_SOLUTIONS)
    t26._settle(cdp, seconds=0.3)


@pytest.mark.parametrize("theme,width", [("light", 1400), ("light", 390), ("dark", 1400), ("dark", 390)])
def test_env61_no_horizontal_scroll(browser, built_site, theme, width):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    t26 = pytest.importorskip("test_ENV26")
    with t26._static_server(built_site.out / "env") as origin:
        for slug in SLUGS:
            _open(t26, browser, origin, slug, theme, width)
            r = t26._evaluate(browser, MEASURE)
            fits = r["deSW"] <= r["deCW"] and r["bodySW"] <= r["bodyCW"] and r["readSW"] <= r["readCW"] and not r["over"]
            if fits:
                continue
            known = KNOWN.get((slug, width))
            assert known and width == 390 and all(known in p for p in r["over"]), (slug, theme, width, r)
            assert r["over"], (slug, theme, width, r)  # исключение — ровно известный select, не «всё плохо»
