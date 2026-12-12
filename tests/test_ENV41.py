"""Тесты ENV-41: боковое оглавление главной — колонка шире, список целиком в кадре без внутренней прокрутки.

Пожелание заказчика: «Сделай слева оглавление пошире, чтобы оно вмещалось целиком без скрола вниз-вверх.»

Инварианты:
- ENV-41.1 (app.css): ширина колонки оглавления главной — `--home-nav-w` = clamp(14.5rem, линейно по ширине
  окна, 21rem): не меньше 300 px при ширине окна ≥ 1200 px и 300–360 px при 1600 px; у порога узкого окна
  (60rem = 960 px) — прежние 14.5rem, раскладка узкого окна не меняется.
- ENV-41.2 (app.css): пункты оглавления компактные — межстрочный интервал и поля пунктов не выше порогов, при
  которых список (7 модулей + 24 занятия) помещается по высоте (замер — ENV-41.3); для невысокого окна есть
  ступень «плотнее и мельче» (@media (max-height: 53rem)); предел высоты колонки (max-height: 100vh,
  overflow-y: auto) сохранён как запас на окна ниже 758 px.
- ENV-41.3 (headless-браузер по стенду test_ENV26, без браузера — skip): в окнах 1600×900, 1600×1000 и
  1600×1080 (в светлой теме) и 1600×1080 (в тёмной) колонка 300–360 px, вложенной прокрутки нет
  (scrollHeight ≤ clientHeight), все 31 пункт целиком в кадре, каждый пункт не длиннее двух строк;
  горизонтальной прокрутки страницы нет, контент не уже 700 px.
- ENV-41.4 (браузер): 1280×800 и 1200×800 — колонка либо свёрнута, либо без вложенной прокрутки, и в любом
  случае без горизонтальной; 800×900 — панель свёрнута в кнопку и закрыта (inert).
- ENV-41.5 (браузер): не сломано — дип-ссылка #l12 подсвечивает l12, не прокручивая список; пункт оглавления
  ведёт на read.html#<slug>; внешних запросов и исключений нет.

Детекторы обязательны: на прежнем CSS (колонка 14.5rem, прежние интервалы — OLD_RULES ниже) красные ENV-41.1
и ENV-41.2; в браузере детектор переполнения красен на колонке с принудительным max-height.
"""
import re

import pytest

from exec_helpers import ROOT

ENV = ROOT / "env"
INDEX_HTML = ENV / "index.html"
APP_CSS = ENV / "css" / "app.css"

NARROW_REM = 60          # порог узкого окна в app.css и js/index.js (ENV-32.6)
SHORT_REM = 53           # порог «невысокого окна» ENV-41.2 (848 px)
ITEMS = 31               # 7 модулей + 24 занятия
REM = 16

# Прежние объявления (до ENV-41): узкая колонка и свободные интервалы — список 1236 px, не помещался в 1080 px.
OLD_RULES = (
    (r"--home-nav-w:\s*clamp\([^;]*\);", "ENV-41.1", "--home-nav-w: 14.5rem;"),
    (r"\.home-nav \.toc-l0 \{ margin-top: [\d.]+em; line-height: [\d.]+; \}",
     "ENV-41.2", ".home-nav .toc-l0 { margin-top: 1.1em; line-height: 1.3; }"),
    (r"\.home-nav \.toc-l1 \{ font-weight: 400; line-height: [\d.]+; padding-top: [\d.]+em; padding-bottom: [\d.]+em; \}",
     "ENV-41.2", ".home-nav .toc-l1 { font-weight: 400; line-height: 1.35; padding-top: 0.3em; padding-bottom: 0.3em; }"),
)

NAV_W_RX = re.compile(
    r"--home-nav-w:\s*clamp\(\s*([\d.]+)rem\s*,\s*calc\(\s*([\d.]+)vw\s*-\s*([\d.]+)rem\s*\)\s*,\s*([\d.]+)rem\s*\)")


def _read(path):
    return path.read_text(encoding="utf-8")


def _rule_bodies(css, selector):
    """Тела правил `selector { … }` (селектор — целиком слева от `{`)."""
    return re.findall(r"(?<![\w.-])" + re.escape(selector) + r"\s*\{([^}]*)\}", css)


def _media_bodies(css, condition):
    """Тела всех блоков `@media (condition) { … }` с учётом вложенных фигурных скобок."""
    out, pos = [], 0
    while True:
        i = css.find("@media %s" % condition, pos)
        if i < 0:
            return out
        j = css.find("{", i)
        depth, pos = 1, j + 1
        while depth and pos < len(css):
            depth += (css[pos] == "{") - (css[pos] == "}")
            pos += 1
        out.append(css[j + 1:pos - 1])


def _prop(body, name):
    m = re.search(r"(?<![\w-])" + re.escape(name) + r":\s*([\d.]+)(px|rem|em)?", body)
    if not m:
        return None
    value = float(m.group(1))
    unit = m.group(2) or ""
    if unit == "px":
        return value
    return value * REM if unit == "rem" else value  # em считаем в em — сравниваем с порогом в em


def nav_width_px(css, window_px):
    """Ширина колонки оглавления (px) при ширине окна `window_px` по формуле --home-nav-w."""
    m = NAV_W_RX.search(css)
    assert m, "нет формулы --home-nav-w: clamp(…rem, calc(…vw - …rem), …rem)"
    lo, k, c, hi = (float(v) * (REM if unit == "rem" else 1)
                    for v, unit in zip(m.groups(), ("rem", "vw", "rem", "rem")))
    return max(lo, min(k * window_px / 100 - c, hi))


def css_problems(css):
    """ENV-41.1–41.2 по исходнику app.css: список проблем (пусто — инварианты выполнены)."""
    out = []

    # ENV-41.1: ширина колонки.
    if not NAV_W_RX.search(css):
        out.append("ENV-41.1: --home-nav-w задана не формулой clamp(…rem, calc(…vw - …rem), …rem)")
    else:
        w960, w1200, w1600 = (nav_width_px(css, w) for w in (NARROW_REM * REM, 1200, 1600))
        if abs(w960 - 14.5 * REM) > 0.5:
            out.append(f"ENV-41.1: у порога узкого окна ({NARROW_REM * REM} px) колонка {w960:.0f} px, а не прежние 14.5rem")
        if w1200 < 300:
            out.append(f"ENV-41.1: при окне 1200 px колонка {w1200:.0f} px < 300 px")
        if not 300 <= w1600 <= 360:
            out.append(f"ENV-41.1: при окне 1600 px колонка {w1600:.0f} px вне диапазона 300–360 px")

    # ENV-41.2: компактность пунктов (пороги — при них список помещается по высоте, ENV-41.3).
    l0 = _rule_bodies(css, ".home-nav .toc-l0")
    l1 = _rule_bodies(css, ".home-nav .toc-l1")
    if not l0 or not l1:
        out.append("ENV-41.2: нет правил .home-nav .toc-l0 / .home-nav .toc-l1")
    else:
        if _prop(l0[0], "margin-top") > 0.8 or _prop(l0[0], "line-height") > 1.25:
            out.append("ENV-41.2: пункт модуля реже порога (margin-top ≤ 0.8em, line-height ≤ 1.25)")
        if _prop(l1[0], "line-height") > 1.25 or max(_prop(l1[0], "padding-top"), _prop(l1[0], "padding-bottom")) > 0.2:
            out.append("ENV-41.2: пункт занятия реже порога (line-height ≤ 1.25, поля ≤ 0.2em)")
    base_font = _prop("".join(_rule_bodies(css, ".toc-sidebar.home-nav")), "font-size")
    short = "".join(_media_bodies(css, "(max-height: %drem)" % SHORT_REM))
    short_font = _prop("".join(_rule_bodies(short, ".toc-sidebar.home-nav")), "font-size")
    if base_font is None or short_font is None or not short_font < base_font:
        out.append(f"ENV-41.2: в невысоком окне (≤ {SHORT_REM}rem) шрифт оглавления не уменьшен ({short_font} ↦ {base_font})")
    if not _rule_bodies(short, ".home-nav .toc-l1"):
        out.append("ENV-41.2: в невысоком окне пункты занятия не уплотнены")
    # Запас на окна ниже 758 px: список не убегает за экран — колонка ограничена по высоте и прокручивается.
    wide = "".join(_rule_bodies(css, ".toc-sidebar.home-nav"))
    base = "".join(_rule_bodies(css, ".toc-sidebar"))
    if "max-height: 100vh" not in wide or "overflow-y: auto" not in base:
        out.append("ENV-41.2: у колонки нет запаса на невысокое окно (max-height: 100vh + overflow-y: auto)")
    return out


def test_env41_css_column_is_wide_and_items_compact():
    """ENV-41.1, ENV-41.2 по исходнику app.css."""
    problems = css_problems(_read(APP_CSS))
    print("[ENV-41] проблемы CSS:", problems or "нет")
    assert not problems


def test_env41_detector_is_red_on_old_css():
    """ENV-41.1 красен на колонке 14.5rem, ENV-41.2 — на прежних интервалах и без ступени для невысокого окна."""
    css = _read(APP_CSS)
    old = css
    for pattern, _, replacement in OLD_RULES:
        old, n = re.subn(pattern, lambda _m, r=replacement: r, old)
        assert n == 1, (pattern, n)
    old, n = re.subn(r"@media \(max-height: %drem\) \{.*?\n\}\n" % SHORT_REM, "", old, flags=re.S)
    assert n == 1, n
    codes = {p.split(":")[0] for p in css_problems(old)}
    assert {"ENV-41.1", "ENV-41.2"} <= codes, codes
    assert not css_problems(css), "на текущем CSS детектор должен быть зелёным"


# ---------------------------------------------------------------- headless-браузер (стенд test_ENV26)

MEASURE = r"""(() => {
  const nav = document.querySelector('nav#toc'), main = document.querySelector('main');
  const links = Array.from(nav.querySelectorAll('a'));
  const n = nav.getBoundingClientRect(), cs = getComputedStyle(nav);
  const limit = n.top + nav.clientHeight;
  let inside = 0;
  for (const a of links) { const b = a.getBoundingClientRect(); if (b.top >= n.top - 0.5 && b.bottom <= limit + 0.5) inside += 1; }
  const lines = links.map((a) => { const s = getComputedStyle(a);
    return Math.max(1, Math.round((a.getBoundingClientRect().height - parseFloat(s.paddingTop) - parseFloat(s.paddingBottom)) / parseFloat(s.lineHeight))); });
  return {
    innerW: window.innerWidth, innerH: window.innerHeight,
    navW: n.width, navRight: n.right,
    clientH: nav.clientHeight, scrollH: nav.scrollHeight, scrollTop: nav.scrollTop,
    nested: nav.scrollHeight > nav.clientHeight + 1, position: cs.position,
    items: links.length, inside, maxLines: Math.max(...lines),
    mainW: main.getBoundingClientRect().width, mainLeft: main.getBoundingClientRect().left,
    hScroll: document.documentElement.scrollWidth > window.innerWidth,
    toggle: getComputedStyle(document.getElementById('btn-toc')).display,
    inert: nav.hasAttribute('inert'), theme: document.documentElement.getAttribute('data-theme'),
  };
})()"""

ACTIVE = r"""Array.from(document.querySelectorAll('nav#toc a[aria-current="true"]'))
  .map((a) => a.getAttribute('data-slug') || a.getAttribute('href'))"""


def _fits(m, where):
    """ENV-41.3: колонка 300–360 px, вложенной прокрутки нет, все пункты в кадре, ≤ 2 строк, без горизонтальной."""
    assert m["position"] == "sticky" and m["toggle"] == "none", (where, m)
    assert 300 <= m["navW"] <= 360, (where, m["navW"])
    assert not m["nested"] and m["scrollH"] <= m["clientH"] + 1, (where, m["scrollH"], m["clientH"])
    assert m["items"] == ITEMS and m["inside"] == ITEMS, (where, m["inside"], m["items"])
    assert m["maxLines"] <= 2, (where, m["maxLines"])
    assert not m["hScroll"], (where, "горизонтальная прокрутка страницы")
    assert m["mainW"] >= 700 and m["navRight"] <= m["mainLeft"], (where, m["mainW"], m["navRight"], m["mainLeft"])


def test_env41_headless_sidebar_fits_without_inner_scroll(built_site):
    """ENV-41.3–41.5: собранная главная в headless-браузере (CDP, стенд test_ENV26)."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    env_dir = built_site.out / "env"
    assert (env_dir / "css" / "app.css").read_bytes() == APP_CSS.read_bytes(), "бандл несёт не тот app.css"
    t26 = pytest.importorskip("test_ENV26")
    step = [0]

    def open_home(width, height, theme="light", hash=""):
        step[0] += 1
        cdp.call("Emulation.setDeviceMetricsOverride",
                 {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": False})
        # у каждого открытия свой запрос (v=N): дип-ссылка обрабатывается скриптом один раз, при загрузке
        cdp.call("Page.navigate", {"url": f"{origin}/index.html?theme={theme}&v={step[0]}{hash}"})
        assert t26._wait(cdp, "document.readyState === 'complete' && document.querySelectorAll('nav#toc a[data-slug]').length === 24")
        t26._settle(cdp, seconds=0.4)
        return t26._evaluate(cdp, MEASURE)

    with t26._static_server(env_dir) as origin, t26._headless() as cdp:
        # ENV-41.3: типовые высоты — список целиком в кадре, без внутренней прокрутки
        for height in (900, 1000, 1080):
            m = open_home(1600, height)
            assert m["innerW"] == 1600 and m["innerH"] == height, (height, m)
            _fits(m, f"1600×{height}")
            print(f"[ENV-41] 1600×{height}: колонка {m['navW']:.0f} px, список {m['scrollH']} px из {m['clientH']}, "
                  f"пунктов в кадре {m['inside']}/{m['items']}, строк ≤ {m['maxLines']}, контент {m['mainW']:.0f} px")
        dark = open_home(1600, 1080, theme="dark")
        assert dark["theme"] == "dark", dark
        _fits(dark, "1600×1080 dark")

        # ENV-41.4: 1280×800 и 1200×800 — без горизонтальной прокрутки; колонка свёрнута или целиком в кадре
        for width in (1280, 1200):
            m = open_home(width, 800)
            assert not m["hScroll"], (width, m)
            collapsed = m["toggle"] != "none" and m["inert"]
            assert collapsed or not m["nested"], (width, m["scrollH"], m["clientH"])
            print(f"[ENV-41] {width}×800: колонка {m['navW']:.0f} px, свёрнута: {collapsed}, "
                  f"список {m['scrollH']} px из {m['clientH']}, пунктов в кадре {m['inside']}/{m['items']}")
        m = open_home(800, 900)
        assert m["toggle"] != "none" and m["inert"] and not m["hScroll"], m

        # ENV-41.5: scroll-spy и переход по названию занятия; внешних запросов и исключений нет
        for hash, slug in (("l12", "l12"), ("p7", "p7")):
            m = open_home(1600, 1000, hash="#" + hash)
            assert t26._evaluate(cdp, ACTIVE) == [slug], (hash, t26._evaluate(cdp, ACTIVE))
            assert m["scrollTop"] == 0, (hash, "список пришлось прокручивать внутри", m["scrollTop"])
        assert not cdp.exceptions(), cdp.exceptions()
        external = [u for u in cdp.urls() if not u.startswith(origin)]
        assert external == [], external
        failures = [f for f in cdp.http_failures() if not f[1].endswith("/favicon.ico")]
        assert not failures, failures

        # детектор переполнения красен: колонка с принудительным низким потолком даёт вложенную прокрутку
        t26._evaluate(cdp, """(() => { const st = document.createElement('style'); st.id = 'env41-short';
          st.textContent = 'nav#toc { max-height: 200px !important; }'; document.head.appendChild(st); return 1; })()""")
        short = t26._evaluate(cdp, MEASURE)
        assert short["nested"] and short["inside"] < short["items"], short
        t26._evaluate(cdp, "document.getElementById('env41-short').remove(); 0")
        assert not t26._evaluate(cdp, MEASURE)["nested"], "после снятия потолка список должен помещаться"

        t26._evaluate(cdp, "document.querySelector('nav#toc a[data-slug=\"l06\"]').click(); 0")
        assert t26._wait(cdp, "location.pathname.endsWith('/read.html') && location.hash === '#l06'"), "пункт оглавления не открыл занятие"
