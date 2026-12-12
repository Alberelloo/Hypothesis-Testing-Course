"""Тесты ENV-41: боковое оглавление главной — колонка шире, список в кадре; ENV-41b — каждая строка в одну линию.

Пожелания заказчика:
- ENV-41: «Сделай слева оглавление пошире, чтобы оно вмещалось целиком без скрола вниз-вверх.»
- ENV-41b: «Сделай шире сами строки, чтобы название вместилось на 1 строке — слева ещё много места.»

Инварианты:
- ENV-41.1 (app.css): ширина колонки оглавления главной — `--home-nav-w` = clamp(14.5rem, линейно по ширине
  окна, 34rem): у порога узкого окна (60rem = 960 px) прежние 14.5rem = 232 px; при окне 1600 px — не меньше
  380 px (замер: 544 px) и не больше порога, при котором контент остаётся ≥ 760 px (сетка 90rem → 568 px);
  при окне 1280 px контент ≥ 600 px. Кегль пункта занятия — 12 px (нижний предел брифа ENV-41b).
- ENV-41.2 (app.css): пункты оглавления компактные — межстрочный интервал и поля пунктов не выше порогов, при
  которых список (7 модулей + 24 занятия) помещается по высоте (замер — ENV-41.3, ENV-41.6); для невысокого окна
  есть ступень «плотнее и мельче» (@media (max-height: 53rem)); предел высоты колонки (max-height: 100vh,
  overflow-y: auto) сохранён как запас на низкие окна (ENV-41.6).
- ENV-41.3 (headless-браузер по стенду test_ENV26, без браузера — skip): в окнах 1600×900, 1600×1000 и
  1600×1080 (в светлой теме) и 1600×1080 (в тёмной) колонка ≥ 380 px, все 24 занятия и 7 модулей занимают ровно
  одну строку — по высоте пункта и по scrollWidth ≤ clientWidth у клона с white-space: nowrap, в том числе в
  активном весе (font-weight: 600), — вложенной прокрутки нет (scrollHeight ≤ clientHeight), все 31 пункт целиком
  в кадре; горизонтальной прокрутки страницы нет, контент не уже 760 px.
- ENV-41.4 (браузер): 1280×800 и 1200×800 — колонка либо свёрнута, либо без вложенной прокрутки, без
  горизонтальной, контент при 1280 ≥ 600 px; 800×900 — панель свёрнута в кнопку и закрыта (inert), кегль пункта
  занятия в панели прежний (≥ 13 px): правка ENV-41b касается только колонки.
- ENV-41.5 (браузер): не сломано — дип-ссылка #l12 подсвечивает l12, не прокручивая список; самый длинный
  пункт (#p1) активен (вес 600) и остаётся в одну строку; пункт оглавления ведёт на read.html#<slug>; внешних
  запросов и исключений нет.
- ENV-41.6 (браузер): вложенная прокрутка описана ожиданием по высоте окна (ширина 1600 px): 900, 1000, 1080 px —
  нет; 600 px — есть (список 667 px выше окна): колонка ограничена высотой окна и последний пункт доступен
  прокруткой колонки.

Детекторы обязательны: на прежнем CSS (колонка 14.5rem; потолок ENV-41 21rem = 336 px; прежние интервалы —
OLD_RULES ниже) красны ENV-41.1 и ENV-41.2; в браузере детектор ширины красен на колонке 21rem (есть пункт
занятия в две строки), детектор переполнения — на колонке с принудительным max-height.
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
LESSONS = 24
REM = 16
SCROLLBAR = 15           # полоса прокрутки страницы (Windows, замер: окно 1600 → clientWidth 1585)
NAV_MIN_1600 = 380       # ENV-41b: колонка при окне 1600 px не уже 380 px
MAIN_MIN_1600 = 760      # ENV-41b: контент при окне 1600 px
MAIN_MIN_1280 = 600      # ENV-41b: контент при окне 1280 px
LESSON_FONT_MIN = 12     # ENV-41b: нижний предел кегля пункта занятия (px)
# ENV-41.6: ожидание вложенной прокрутки по высоте окна (ширина 1600 px): True — список выше окна.
NESTED_BY_HEIGHT = {900: False, 1000: False, 1080: False, 600: True}

# Прежние объявления, на которых детектор красен (каждое применяется отдельно к текущему CSS):
# до ENV-41 — узкая колонка и свободные интервалы; ENV-41 до ENV-41b — потолок 21rem и кегль пункта 0.90em.
OLD_RULES = (
    (r"--home-nav-w:\s*clamp\([^;]*\);", "ENV-41.1", "--home-nav-w: 14.5rem;"),
    (r"--home-nav-w:\s*clamp\([^;]*\);", "ENV-41.1",
     "--home-nav-w: clamp(14.5rem, calc(43.75vw - 11.75rem), 21rem);"),
    (r"(\.home-nav \.toc-l1 \{ font-weight: 400; )font-size: 0\.75rem; ", "ENV-41.1", r"\1"),
    (r"\.home-nav \.toc-l0 \{ margin-top: [\d.]+em; line-height: [\d.]+; \}",
     "ENV-41.2", ".home-nav .toc-l0 { margin-top: 1.1em; line-height: 1.3; }"),
    (r"\.home-nav \.toc-l1 \{ font-weight: 400; (?:font-size: [\d.]+rem; )?line-height: [\d.]+; padding-top: [\d.]+em; padding-bottom: [\d.]+em; \}",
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


def main_width_px(css, window_px, nav_px):
    """Ширина контентной колонки (px) по правилу .home-shell: сетка, поля 0 2rem, промежуток 3rem, потолок max-width."""
    body = _rule_bodies(css, ".home-shell")[0]
    pad = re.search(r"(?<![\w-])padding:\s*[\d.]+\s+([\d.]+)rem", body)
    shell_max, gap = _prop(body, "max-width"), _prop(body, "column-gap")
    assert pad and shell_max and gap, "не разобраны поля/потолок/промежуток .home-shell"
    return min(shell_max, window_px - SCROLLBAR) - 2 * float(pad.group(1)) * REM - gap - nav_px


def css_problems(css):
    """ENV-41.1–41.2 по исходнику app.css: список проблем (пусто — инварианты выполнены)."""
    out = []

    # ENV-41.1: ширина колонки и кегль пункта занятия.
    if not NAV_W_RX.search(css):
        out.append("ENV-41.1: --home-nav-w задана не формулой clamp(…rem, calc(…vw - …rem), …rem)")
    else:
        w960, w1200, w1280, w1600 = (nav_width_px(css, w) for w in (NARROW_REM * REM, 1200, 1280, 1600))
        if abs(w960 - 14.5 * REM) > 0.5:
            out.append(f"ENV-41.1: у порога узкого окна ({NARROW_REM * REM} px) колонка {w960:.0f} px, а не прежние 14.5rem")
        if w1200 < 300:
            out.append(f"ENV-41.1: при окне 1200 px колонка {w1200:.0f} px < 300 px")
        if w1600 < NAV_MIN_1600:
            out.append(f"ENV-41.1: при окне 1600 px колонка {w1600:.0f} px < {NAV_MIN_1600} px (ENV-41b)")
        m1600 = main_width_px(css, 1600, w1600)
        if m1600 < MAIN_MIN_1600:
            out.append(f"ENV-41.1: при окне 1600 px контент {m1600:.0f} px < {MAIN_MIN_1600} px (колонка {w1600:.0f} px)")
        m1280 = main_width_px(css, 1280, w1280)
        if m1280 < MAIN_MIN_1280:
            out.append(f"ENV-41.1: при окне 1280 px контент {m1280:.0f} px < {MAIN_MIN_1280} px (колонка {w1280:.0f} px)")
    l1 = _rule_bodies(css, ".home-nav .toc-l1")
    font = _prop(l1[0], "font-size") if l1 else None
    if font is None or font < LESSON_FONT_MIN:
        out.append(f"ENV-41.1: кегль пункта занятия {font} px < {LESSON_FONT_MIN} px или не задан (ENV-41b)")

    # ENV-41.2: компактность пунктов (пороги — при них список помещается по высоте, ENV-41.3, ENV-41.6).
    l0 = _rule_bodies(css, ".home-nav .toc-l0")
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
    # Запас на низкие окна (ENV-41.6): список не убегает за экран — колонка ограничена по высоте и прокручивается.
    wide = "".join(_rule_bodies(css, ".toc-sidebar.home-nav"))
    base = "".join(_rule_bodies(css, ".toc-sidebar"))
    if "max-height: 100vh" not in wide or "overflow-y: auto" not in base:
        out.append("ENV-41.2: у колонки нет запаса на невысокое окно (max-height: 100vh + overflow-y: auto)")
    return out


def test_env41_css_column_is_wide_and_items_compact():
    """ENV-41.1, ENV-41.2 по исходнику app.css."""
    css = _read(APP_CSS)
    problems = css_problems(css)
    print("[ENV-41] ширина колонки:", {w: round(nav_width_px(css, w)) for w in (960, 1200, 1280, 1600)},
          "контент:", {w: round(main_width_px(css, w, nav_width_px(css, w))) for w in (1280, 1600)})
    print("[ENV-41] проблемы CSS:", problems or "нет")
    assert not problems


def test_env41_detector_is_red_on_old_css():
    """ENV-41.1 красен на колонке 14.5rem, на потолке ENV-41 21rem и без кегля 12 px; ENV-41.2 — на прежних
    интервалах и без ступени для невысокого окна."""
    css = _read(APP_CSS)
    for pattern, code, replacement in OLD_RULES:
        old, n = re.subn(pattern, lambda _m, r=replacement: r, css)
        assert n == 1, (pattern, n)
        codes = {p.split(":")[0] for p in css_problems(old)}
        assert code in codes, (code, codes, replacement)
    # всё вместе (состояние до ENV-41: плоские 14.5rem, прежние интервалы, кегль пункта не задан) — красны оба кода
    old = css
    for pattern, _, replacement in OLD_RULES[:1] + OLD_RULES[3:]:
        old, n = re.subn(pattern, lambda _m, r=replacement: r, old)
        assert n == 1, (pattern, n)
    old, n = re.subn(r"@media \(max-height: %drem\) \{.*?\n\}\n" % SHORT_REM, "", old, flags=re.S)
    assert n == 1, n
    codes = {p.split(":")[0] for p in css_problems(old)}
    assert {"ENV-41.1", "ENV-41.2"} <= codes, codes
    assert not css_problems(css), "на текущем CSS детектор должен быть зелёным"


# ---------------------------------------------------------------- headless-браузер (стенд test_ENV26)

# По каждому пункту: число строк (высота без полей / line-height). ENV-41b: «в одну строку» — клон пункта с
# white-space: nowrap в той же колонке не выходит за свою ширину (scrollWidth ≤ clientWidth); проверка повторена
# для активного пункта (класс current → font-weight: 600 у пункта занятия — строка шире).
MEASURE = r"""(() => {
  const nav = document.querySelector('nav#toc'), main = document.querySelector('main');
  const links = Array.from(nav.querySelectorAll('a'));
  const n = nav.getBoundingClientRect(), cs = getComputedStyle(nav);
  const limit = n.top + nav.clientHeight;
  let inside = 0;
  for (const a of links) { const b = a.getBoundingClientRect(); if (b.top >= n.top - 0.5 && b.bottom <= limit + 0.5) inside += 1; }
  const linesOf = (a) => { const s = getComputedStyle(a);
    return Math.max(1, Math.round((a.getBoundingClientRect().height - parseFloat(s.paddingTop) - parseFloat(s.paddingBottom)) / parseFloat(s.lineHeight))); };
  const nowrapOver = (a, active) => { const c = a.cloneNode(true); c.classList.toggle('current', active);
    c.style.cssText = 'white-space: nowrap;'; nav.appendChild(c);
    const over = c.scrollWidth - c.clientWidth; c.remove(); return over; };
  const lessons = links.filter((a) => a.classList.contains('toc-l1')), modules = links.filter((a) => a.classList.contains('toc-l0'));
  const lines = links.map(linesOf);
  const s1 = lessons.length ? getComputedStyle(lessons[0]) : null;
  return {
    innerW: window.innerWidth, innerH: window.innerHeight,
    navW: n.width, navRight: n.right,
    clientH: nav.clientHeight, scrollH: nav.scrollHeight, scrollTop: nav.scrollTop,
    nested: nav.scrollHeight > nav.clientHeight + 1, position: cs.position, maxHeight: cs.maxHeight,
    items: links.length, inside, maxLines: Math.max(...lines),
    lessons: lessons.length, modules: modules.length,
    lessonsOneLine: lessons.filter((a) => linesOf(a) === 1).length,
    modulesOneLine: modules.filter((a) => linesOf(a) === 1).length,
    nowrapOver: links.filter((a) => nowrapOver(a, false) > 0).length,
    nowrapOverActive: lessons.filter((a) => nowrapOver(a, true) > 0).length,
    rowW: s1 ? lessons[0].clientWidth : 0,
    lessonFont: s1 ? parseFloat(s1.fontSize) : null, lessonWeight: s1 ? s1.fontWeight : null,
    mainW: main.getBoundingClientRect().width, mainLeft: main.getBoundingClientRect().left,
    hScroll: document.documentElement.scrollWidth > window.innerWidth,
    toggle: getComputedStyle(document.getElementById('btn-toc')).display,
    inert: nav.hasAttribute('inert'), theme: document.documentElement.getAttribute('data-theme'),
  };
})()"""

ACTIVE = r"""Array.from(document.querySelectorAll('nav#toc a[aria-current="true"]'))
  .map((a) => ({ slug: a.getAttribute('data-slug') || a.getAttribute('href'), weight: getComputedStyle(a).fontWeight,
                 lines: Math.round((a.getBoundingClientRect().height - parseFloat(getComputedStyle(a).paddingTop)
                   - parseFloat(getComputedStyle(a).paddingBottom)) / parseFloat(getComputedStyle(a).lineHeight)) }))"""

LAST_REACHABLE = r"""(() => { const nav = document.querySelector('nav#toc'); nav.scrollTop = nav.scrollHeight;
  const last = nav.querySelector('a:last-child'), n = nav.getBoundingClientRect(), b = last.getBoundingClientRect();
  return { scrollTop: nav.scrollTop, reached: b.bottom <= n.top + nav.clientHeight + 0.5, navBottom: n.top + nav.clientHeight,
           lastBottom: b.bottom }; })()"""


def _one_line(m, where):
    """ENV-41b: 24 занятия и 7 модулей — ровно одна строка, в том числе активный пункт занятия (вес 600)."""
    assert m["lessons"] == LESSONS and m["modules"] == ITEMS - LESSONS, (where, m["lessons"], m["modules"])
    assert m["maxLines"] == 1 and m["lessonsOneLine"] == LESSONS and m["modulesOneLine"] == ITEMS - LESSONS, \
        (where, "строк в одну линию: занятий", m["lessonsOneLine"], "модулей", m["modulesOneLine"])
    assert m["nowrapOver"] == 0, (where, "пунктов шире своей строки при nowrap:", m["nowrapOver"])
    assert m["nowrapOverActive"] == 0, (where, "активных пунктов занятия шире своей строки при nowrap:", m["nowrapOverActive"])
    assert m["lessonFont"] >= LESSON_FONT_MIN, (where, m["lessonFont"])


def _fits(m, where):
    """ENV-41.3: колонка ≥ 380 px, всё в одну строку, вложенной прокрутки нет, все пункты в кадре, без горизонтальной."""
    assert m["position"] == "sticky" and m["toggle"] == "none", (where, m)
    assert m["navW"] >= NAV_MIN_1600, (where, m["navW"])
    assert not m["nested"] and m["scrollH"] <= m["clientH"] + 1, (where, m["scrollH"], m["clientH"])
    assert m["items"] == ITEMS and m["inside"] == ITEMS, (where, m["inside"], m["items"])
    _one_line(m, where)
    assert not m["hScroll"], (where, "горизонтальная прокрутка страницы")
    assert m["mainW"] >= MAIN_MIN_1600 and m["navRight"] <= m["mainLeft"], (where, m["mainW"], m["navRight"], m["mainLeft"])


def test_env41_headless_sidebar_fits_without_inner_scroll(built_site):
    """ENV-41.3–41.6: собранная главная в headless-браузере (CDP, стенд test_ENV26)."""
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
        # ENV-41.3, ENV-41.6: ширина 1600 px — типовые высоты: всё в одну строку, список целиком в кадре
        for height in (900, 1000, 1080):
            m = open_home(1600, height)
            assert m["innerW"] == 1600 and m["innerH"] == height, (height, m)
            _fits(m, f"1600×{height}")
            print(f"[ENV-41] 1600×{height}: колонка {m['navW']:.0f} px (строка пункта {m['rowW']} px, кегль занятия "
                  f"{m['lessonFont']} px), список {m['scrollH']} px из {m['clientH']}, пунктов в кадре {m['inside']}/{m['items']}, "
                  f"в одну строку: занятий {m['lessonsOneLine']}/{m['lessons']}, модулей {m['modulesOneLine']}/{m['modules']}, "
                  f"контент {m['mainW']:.0f} px")
        dark = open_home(1600, 1080, theme="dark")
        assert dark["theme"] == "dark", dark
        _fits(dark, "1600×1080 dark")

        # ENV-41.4: 1280×800 и 1200×800 — без горизонтальной прокрутки; колонка свёрнута или целиком в кадре
        for width in (1280, 1200):
            m = open_home(width, 800)
            assert not m["hScroll"], (width, m)
            collapsed = m["toggle"] != "none" and m["inert"]
            assert collapsed or not m["nested"], (width, m["scrollH"], m["clientH"])
            assert m["mainW"] >= MAIN_MIN_1280, (width, m["mainW"])
            print(f"[ENV-41] {width}×800: колонка {m['navW']:.0f} px, свёрнута: {collapsed}, список {m['scrollH']} px из "
                  f"{m['clientH']}, в одну строку: занятий {m['lessonsOneLine']}/{m['lessons']}, контент {m['mainW']:.0f} px")
        m = open_home(800, 900)
        assert m["toggle"] != "none" and m["inert"] and not m["hScroll"], m
        # кегль пункта занятия в панели узкого окна прежний (0.90em от 0.92em ≈ 13.25 px): 12 px — только для колонки
        assert m["lessonFont"] >= 13, ("панель узкого окна, кегль пункта занятия", m["lessonFont"])
        print(f"[ENV-41] 800×900 (панель свёрнута): кегль занятия {m['lessonFont']} px")

        # ENV-41.5: scroll-spy и переход по названию занятия; самый длинный пункт активен и в одну строку
        for hash, slug in (("l12", "l12"), ("p1", "p1"), ("p7", "p7")):
            m = open_home(1600, 1000, hash="#" + hash)
            active = t26._evaluate(cdp, ACTIVE)
            assert [a["slug"] for a in active] == [slug], (hash, active)
            assert active[0]["weight"] == "600" and active[0]["lines"] == 1, (hash, active)
            assert m["scrollTop"] == 0, (hash, "список пришлось прокручивать внутри", m["scrollTop"])
        assert not cdp.exceptions(), cdp.exceptions()
        external = [u for u in cdp.urls() if not u.startswith(origin)]
        assert external == [], external
        failures = [f for f in cdp.http_failures() if not f[1].endswith("/favicon.ico")]
        assert not failures, failures

        # ENV-41.6: вложенная прокрутка по высоте окна — 1600×600: список выше окна, колонка ограничена 100vh,
        # последний пункт доступен прокруткой колонки
        for height, expected in NESTED_BY_HEIGHT.items():
            m = open_home(1600, height)
            assert m["nested"] is expected, (height, "вложенная прокрутка", m["nested"], m["scrollH"], m["clientH"])
            if expected:
                assert m["clientH"] == height, (height, m["clientH"])
                last = t26._evaluate(cdp, LAST_REACHABLE)
                assert last["reached"] and last["scrollTop"] > 0, (height, last)
                print(f"[ENV-41] 1600×{height}: вложенная прокрутка есть — список {m['scrollH']} px из {m['clientH']}, "
                      f"в кадре {m['inside']}/{m['items']}, последний пункт доступен (scrollTop {last['scrollTop']})")
            else:
                assert m["inside"] == m["items"], (height, m["inside"], m["items"])

        # детектор ширины красен (ENV-41b): на колонке ENV-41 (21rem = 336 px) есть пункт занятия в две строки
        # и пункт шире своей строки при nowrap
        base = open_home(1600, 1080)
        _fits(base, "1600×1080 перед детектором ширины")
        t26._evaluate(cdp, """(() => { const st = document.createElement('style'); st.id = 'env41-old-width';
          st.textContent = '.home-shell { --home-nav-w: 21rem; }'; document.head.appendChild(st); return 1; })()""")
        old = t26._evaluate(cdp, MEASURE)
        assert old["navW"] < NAV_MIN_1600 and old["lessonsOneLine"] < LESSONS and old["nowrapOver"] > 0, old
        print(f"[ENV-41] детектор ширины (колонка {old['navW']:.0f} px): в одну строку занятий {old['lessonsOneLine']}/{old['lessons']}")
        t26._evaluate(cdp, "document.getElementById('env41-old-width').remove(); 0")
        _fits(t26._evaluate(cdp, MEASURE), "1600×1080 после снятия детектора ширины")

        # детектор переполнения красен: колонка с принудительным низким потолком даёт вложенную прокрутку
        t26._evaluate(cdp, """(() => { const st = document.createElement('style'); st.id = 'env41-short';
          st.textContent = 'nav#toc { max-height: 200px !important; }'; document.head.appendChild(st); return 1; })()""")
        short = t26._evaluate(cdp, MEASURE)
        assert short["nested"] and short["inside"] < short["items"], short
        t26._evaluate(cdp, "document.getElementById('env41-short').remove(); 0")
        assert not t26._evaluate(cdp, MEASURE)["nested"], "после снятия потолка список должен помещаться"

        t26._evaluate(cdp, "document.querySelector('nav#toc a[data-slug=\"l06\"]').click(); 0")
        assert t26._wait(cdp, "location.pathname.endsWith('/read.html') && location.hash === '#l06'"), "пункт оглавления не открыл занятие"
