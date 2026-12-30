"""ENV-51 — «Лекторий»: визуально различимые переходы между блоками (GLM-02, шаги 1 и 2).

Постановка — IMPROVEMENT-BACKLOG.md, ENV-51; решение — docs/design/block-transitions.md §5, §7 (решения
владельца: Q1 границы по заголовкам, Q2 полоса текущего раздела сверху на десктопе / снизу на мобильном,
Q3 черта --accent, Q4 h5/h6 не мельче текста, Q5 главную не трогать, Q6 без сворачиваемых блоков).

Инварианты:
  ENV-159  (CSS) ритм заголовков: `.read .cell { margin: 0 0 1.1em }`, перед h2 ≥ 2× межъячеечного
           зазора, перед h3 ≥ 1.5×, перед h4 ≥ 1.2×; значения margin-top — в rem; исключения
           `.self-block` и `.read details` дают умеренный воздух (0.8em) и стоят после базовых правил.
  ENV-160  (CSS) шкала кеглей: h4 ≥ 1.02em, h5 ≥ 1.02em, h6 ≥ 1em (не мельче текста .read = 1.05rem),
           h2 > h3 > h4.
  ENV-161  (CSS) черта над h2: псевдоэлемент с content, шириной/высотой > 0 и фоном var(--accent);
           контраст --accent/--bg ≥ 3:1 в обеих темах.
  ENV-162  (CSS + JS) полоса текущего раздела: `.read-progress` sticky сверху на десктопе, fixed снизу
           в `@media (max-width: 60rem)`, цвет var(--muted) 0.85em (контраст ≥ 4.5:1 в обеих темах),
           `aria-hidden="true"`, текст из scroll-spy; `updateActive()` вызывается после рендера и при
           загрузке подсвечивает пункт оглавления.
  ENV-163  (CSS) главная не изменена: золотые значения ENV-41/ENV-41b (`--home-nav-w`, кегль пункта,
           `.home-shell`, `.module`, `.module-divider::after`) на месте; `test_ENV41.css_problems == []`.
  ENV-164  (JS) сворачиваемых блоков не добавлено: полоса — два span внутри div, без details/кнопок.

Плюс `scroll-margin-top: 1.25rem` у `.read [id]` (переход по оглавлению не прижимает цель к верху),
отсутствие горизонтального скролла на 390×844 (широкие формулы KaTeX и таблицы прокручиваются внутри
своего блока — до ENV-51 страница растягивалась до 798 px) и headless-замеры на read.html#l06 в обеих
темах и на 1400/390 px (без браузера — skip, стенд test_ENV26). Детекторы: без правила/с иным значением
`css_problems` не пуст.
"""
import functools
import json
import re
import time

import pytest

from exec_helpers import ROOT
import test_ENV41 as t41


# ENV-27 (CSS фигур) удалён P1-06; для ENV-51 нужны только разбор CSS и проверка @media-условий.
# Хелперы перенесены сюда дословно из tests/test_ENV27.py (ревизия pre-p1-06).
KNOWN_MEDIA = {
    "(prefers-color-scheme: dark)",
    "(max-width: 60rem)",
    "(max-height: 53rem)",
    "(prefers-reduced-motion: reduce)",
}


def _split_top(text, sep):
    parts, buf, depth = [], "", 0
    for ch in text:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == sep and depth == 0:
            parts.append(buf)
            buf = ""
        else:
            buf += ch
    parts.append(buf)
    return parts


def _blocks(text, media=None):
    i, n = 0, len(text)
    while i < n and text[i] != "}":
        if text[i].isspace():
            i += 1
            continue
        j = text.find("{", i)
        if j == -1:
            break
        head, depth, k = text[i:j].strip(), 1, j + 1
        while k < n and depth:
            depth += (text[k] == "{") - (text[k] == "}")
            k += 1
        body = text[j + 1:k - 1]
        if head.startswith("@"):
            m = re.match(r"@media\s+(.*)$", head, flags=re.S)
            if m:
                yield from _blocks(body, (media or []) + [re.sub(r"\s+", " ", m.group(1))])
        else:
            yield head, body, media
        i = k


@functools.lru_cache(maxsize=None)
def parse_css(css):
    rules = []
    for order, (head, body, media) in enumerate(_blocks(re.sub(r"/\*.*?\*/", "", css, flags=re.S))):
        decls = {}
        for item in body.split(";"):
            if ":" in item:
                prop, value = item.split(":", 1)
                decls[prop.strip().lower()] = re.sub(r"\s+", " ", value.strip())
        if decls:
            rules.append({"selectors": [re.sub(r"\s+", " ", s.strip()) for s in _split_top(head, ",")],
                          "decls": decls, "media": media, "order": order})
    return rules


def _media_conditions(css):
    return {re.sub(r"\s+", " ", cond.strip()) for rule in parse_css(css)
            if rule["media"] for cond in rule["media"]}


def media_problems(css):
    conditions = _media_conditions(css)
    return ([f"новое условие @media, разбор не проверен: {cond!r}" for cond in sorted(conditions - KNOWN_MEDIA)]
            + [f"условие в app.css отсутствует — запись разбора мёртвая: {cond!r}"
               for cond in sorted(KNOWN_MEDIA - conditions)])

ENV = ROOT / "env"
CSS = ENV / "css" / "app.css"
READ_JS = ENV / "js" / "read.js"
RENDER_JS = ENV / "js" / "render.js"
REM = 16
TEXT_EM = 1.05  # кегль текста .read = 1.05rem

# Пороги ENV-159 относительно межъячеечного зазора (1.1em текста .read = 18.48 px).
GAP_RATIO = {"h2": 2.0, "h3": 1.5, "h4": 1.2}
MIN_FONT_EM = {"h4": 1.02, "h5": 1.02, "h6": 1.0}  # ENV-160 / решение Q4


# ---------------------------------------------------------------- разбор CSS

def _decls(css, selector, media=None, include_media=False):
    """Объединённые объявления правил с селектором selector: без @media либо с условием media."""
    out, found = {}, False
    for rule in parse_css(css):
        if media is None:
            if rule["media"] is not None and not include_media:
                continue
        elif not rule["media"] or media not in rule["media"]:
            continue
        if selector in rule["selectors"]:
            found = True
            out.update(rule["decls"])
    return out if found else None


def _order(css, selector):
    """Порядковый номер последнего правила с селектором selector (для проверки каскада исключений)."""
    orders = [r["order"] for r in parse_css(css) if selector in r["selectors"]]
    return max(orders) if orders else None


def _length_px(value, base=None):
    """'3rem' → px (база 16 px), '1.12em' → px от base, '3px' → 3; None — не разобрано."""
    m = re.fullmatch(r"(-?[\d.]+)(rem|em|px)", (value or "").strip())
    if not m:
        return None
    n, unit = float(m.group(1)), m.group(2)
    if unit == "px":
        return n
    if unit == "rem":
        return n * REM
    return None if base is None else n * base


def _palette(css):
    """Палитра двух явных тем: (light, dark) {--имя: значение} из корневых блоков app.css."""
    light, dark = {}, {}
    for rule in parse_css(css):
        if rule["media"] is not None:
            continue
        for sel in rule["selectors"]:
            if sel in (":root", ':root[data-theme="light"]'):
                light.update({k: v for k, v in rule["decls"].items() if k.startswith("--")})
            if sel == ':root[data-theme="dark"]':
                dark.update({k: v for k, v in rule["decls"].items() if k.startswith("--")})
    return light, dark


def _rgb(value, palette, depth=0):
    """CSS-значение → (r, g, b): #hex, rgb(...), var(--имя) из палитры темы."""
    v = (value or "").strip()
    m = re.fullmatch(r"var\(\s*(--[\w-]+)\s*\)", v)
    if m and depth < 10:
        return _rgb(palette.get(m.group(1)), palette, depth + 1)
    m = re.fullmatch(r"#([0-9a-fA-F]{6})", v)
    if m:
        h = m.group(1)
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    m = re.fullmatch(r"rgb\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)", v)
    if m:
        return tuple(int(x) for x in m.groups())
    return None


def _luminance(rgb):
    def ch(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(x) for x in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    """Контраст WCAG 2.x двух rgb-кортежей."""
    la, lb = _luminance(a), _luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


# ---------------------------------------------------------------- ENV-159…164 (CSS)

def css_problems(css):
    """Проблемы CSS по инвариантам ENV-159…164 (пусто — всё выполнено)."""
    out = []
    light, dark = _palette(css)
    text_px = TEXT_EM * REM
    cell = _decls(css, ".read .cell")
    cell_gap = None
    m = re.fullmatch(r"0\s+0\s+([\d.]+)em", (cell or {}).get("margin", ""))
    if not m:
        out.append("ENV-159: .read .cell { margin: 0 0 1.1em } отсутствует или margin-top не 0")
    else:
        cell_gap = float(m.group(1)) * text_px
        if abs(float(m.group(1)) - 1.1) > 0.001:
            out.append(f"ENV-159: нижний отступ шага {m.group(1)}em вместо 1.1em")

    base = _decls(css, ".read .markdown :is(h2, h3, h4, h5, h6)")
    if not base or base.get("line-height") != "1.25" or base.get("margin-bottom") != "0.4em":
        out.append("ENV-159: нет общего правила .read .markdown :is(h2…h6) с line-height 1.25 и margin-bottom 0.4em")

    sizes = {}
    margins = {}
    for tag in ("h2", "h3", "h4", "h5", "h6"):
        d = _decls(css, f".read .markdown {tag}")
        if d is None:
            out.append(f"ENV-{160 if tag in ('h4', 'h5', 'h6') else 159}: нет правила .read .markdown {tag}")
            continue
        mt = d.get("margin-top", "")
        if not mt.endswith("rem"):
            out.append(f"ENV-159: margin-top у {tag} задан не в rem: {mt!r}")
        else:
            margins[tag] = _length_px(mt)
        fs = d.get("font-size", "")
        if not re.fullmatch(r"[\d.]+em", fs):
            out.append(f"ENV-160: font-size у {tag} задан не в em: {fs!r}")
        else:
            sizes[tag] = float(fs[:-2])

    if cell_gap and margins:
        for tag, ratio in GAP_RATIO.items():
            if tag in margins and margins[tag] + 0.01 < ratio * cell_gap:
                out.append(f"ENV-159: зазор перед {tag} {margins[tag]:.1f} px < {ratio}× межъячеечного "
                           f"({ratio * cell_gap:.1f} px)")
    for tag, minimum in MIN_FONT_EM.items():
        if tag in sizes:
            if sizes[tag] + 1e-9 < minimum:
                out.append(f"ENV-160: кегль {tag} {sizes[tag]}em < {minimum}em")
            if sizes[tag] * text_px + 0.01 < text_px:
                out.append(f"ENV-160: кегль {tag} меньше кегля текста .read ({TEXT_EM}rem)")
    if set(sizes) >= {"h2", "h3", "h4"} and not (sizes["h2"] > sizes["h3"] > sizes["h4"]):
        out.append(f"ENV-160: шкала h2 > h3 > h4 нарушена: {sizes}")

    # Исключения: умеренный воздух и каскад (правило исключения обязано идти после базовых).
    for sel, minimum_order_sel in (
        (".self-block .markdown :is(h2, h3, h4, h5, h6)", ".read .markdown h2"),
        (".read details .markdown :is(h2, h3, h4, h5, h6)", ".read .markdown h2"),
    ):
        d = _decls(css, sel)
        if d is None or d.get("margin-top") != "0.8em":
            out.append(f"ENV-159: нет исключения {sel} с margin-top 0.8em")
        elif not (_order(css, sel) > _order(css, minimum_order_sel)):
            out.append(f"ENV-159: исключение {sel} стоит раньше базового правила и не переопределит его")

    id_rule = _decls(css, ".read [id]")
    if not id_rule or id_rule.get("scroll-margin-top") != "1.25rem":
        out.append("ENV-159: нет .read [id] { scroll-margin-top: 1.25rem }")
    # В узком окне запас больше: якорь не уходит под фиксированную кнопку «Оглавление» (≈2.5rem от верха).
    id_mob = _decls(css, ".read [id]", media="(max-width: 60rem)") or {}
    mt_mob = _length_px(id_mob.get("scroll-margin-top")) if id_mob.get("scroll-margin-top") else None
    if mt_mob is None or mt_mob < 2.75 * REM:
        out.append(f"ENV-159: в узком окне scroll-margin-top {id_mob.get('scroll-margin-top')!r} "
                   f"не выводит якорь из-под кнопки «Оглавление»")

    # Черта h2 (ENV-161) и контраст в обеих темах.
    bar = _decls(css, ".read .markdown h2::before")
    if bar is None:
        out.append("ENV-161: нет псевдоэлемента .read .markdown h2::before")
    else:
        if bar.get("content") in (None, "none", "normal", "") or bar.get("display") != "block":
            out.append(f"ENV-161: черта h2 не рисуется: content={bar.get('content')!r}, display={bar.get('display')!r}")
        w, h = _length_px(bar.get("width")), _length_px(bar.get("height"))
        if not w or not h or w <= 0 or h <= 0:
            out.append(f"ENV-161: у черты h2 нет размера: width={bar.get('width')!r}, height={bar.get('height')!r}")
        if bar.get("background") != "var(--accent)":
            out.append(f"ENV-161: фон черты h2 {bar.get('background')!r} вместо var(--accent)")
        for name, pal in (("light", light), ("dark", dark)):
            acc, bg = _rgb(bar.get("background"), pal), _rgb(pal.get("--bg"), pal)
            if not acc or not bg or contrast(acc, bg) < 3.0:
                out.append(f"ENV-161: контраст черты h2 на фоне < 3:1 ({name})")

    # Полоса текущего раздела (ENV-162).
    pr = _decls(css, ".read-progress")
    if pr is None:
        out.append("ENV-162: нет правила .read-progress")
    else:
        if pr.get("position") != "sticky" or pr.get("top") != "0":
            out.append(f"ENV-162: на десктопе полоса не sticky сверху: position={pr.get('position')!r}, top={pr.get('top')!r}")
        if pr.get("color") != "var(--muted)":
            out.append(f"ENV-162: текст полосы {pr.get('color')!r} вместо var(--muted)")
        if pr.get("font-size") != "0.85em":
            out.append(f"ENV-162: кегль полосы {pr.get('font-size')!r} вместо 0.85em")
        if pr.get("background") != "var(--bg)" or "border-bottom" not in pr:
            out.append("ENV-162: у полосы нет подложки var(--bg)/нижней границы")
        for name, pal in (("light", light), ("dark", dark)):
            fg, bg = _rgb(pr.get("color"), pal), _rgb(pr.get("background"), pal)
            if not fg or not bg or contrast(fg, bg) < 4.5:
                out.append(f"ENV-162: контраст текста полосы < 4.5:1 ({name})")
    pr_mob = _decls(css, ".read-progress", media="(max-width: 60rem)")
    if pr_mob is None:
        out.append("ENV-162: нет мобильного правила .read-progress в @media (max-width: 60rem)")
    else:
        if pr_mob.get("position") != "fixed" or pr_mob.get("bottom") != "0" or pr_mob.get("left") != "0" or pr_mob.get("right") != "0":
            out.append(f"ENV-162: на мобильном полоса не fixed снизу: {pr_mob}")
    if any(r["decls"].get("transition") or r["decls"].get("animation") for r in parse_css(css)
           if ".read-progress" in r["selectors"]):
        out.append("ENV-162: у полосы анимация/переход — дизайн-решение требует статичности")

    # ENV-163: главная не изменена (ENV-41/41b + ключевые золотые значения).
    if t41.css_problems(css):
        out.append("ENV-163: главная изменилась: " + "; ".join(t41.css_problems(css)))
    home_shell = _decls(css, ".home-shell") or {}
    if not re.search(r"--home-nav-w:\s*clamp\(14\.5rem,\s*calc\(48\.75vw - 14\.75rem\),\s*34rem\)",
                     "; ".join(f"{k}: {v}" for k, v in home_shell.items())):
        out.append("ENV-163: --home-nav-w главной изменилась")
    if home_shell.get("max-width") != "90rem":
        out.append(f"ENV-163: .home-shell max-width {home_shell.get('max-width')!r} вместо 90rem")
    toc_l1 = _decls(css, ".home-nav .toc-l1") or {}
    if toc_l1.get("font-size") != "0.75rem":
        out.append(f"ENV-163: кегль пункта занятия главной {toc_l1.get('font-size')!r} вместо 0.75rem")
    module = _decls(css, ".module") or {}
    if module.get("margin") != "0 0 2.5rem" or module.get("scroll-margin-top") != "1.25rem":
        out.append(f"ENV-163: .module главной изменилась: {module}")
    divider = _decls(css, ".module-divider::after") or {}
    if divider.get("background") != "linear-gradient(90deg, var(--accent), var(--accent-2))":
        out.append(f"ENV-163: разделитель модулей главной изменился: {divider.get('background')!r}")

    # ENV-162: медиа-условия не выходят за разбор test_ENV27.
    media = media_problems(css)
    if media:
        out.append("ENV-162: @media-условия: " + "; ".join(media))
    return out


# ---------------------------------------------------------------- тесты CSS

def test_env159_160_161_162_163_css_invariants():
    """ENV-159…163 по исходнику app.css: ритм и шкала заголовков, черта, полоса, неизменная главная."""
    css = CSS.read_text(encoding="utf-8")
    problems = css_problems(css)
    assert problems == [], "\n".join(problems)
    # Явные пороги из брифа — числами, а не только «правило есть».
    cell = _decls(css, ".read .cell")
    assert cell["margin"] == "0 0 1.1em"
    gap = 1.1 * TEXT_EM * REM
    for tag, ratio in GAP_RATIO.items():
        mt = _length_px(_decls(css, f".read .markdown {tag}")["margin-top"])
        assert mt + 0.01 >= ratio * gap, (tag, mt, ratio * gap)
    for tag, minimum in MIN_FONT_EM.items():
        assert float(_decls(css, f".read .markdown {tag}")["font-size"][:-2]) >= minimum
    assert _decls(css, ".read [id]") == {"scroll-margin-top": "1.25rem"}
    assert _decls(css, ".read-progress")["font-size"] == "0.85em"
    # Обе темы: контрасты из палитры.
    light, dark = _palette(css)
    for pal in (light, dark):
        assert contrast(_rgb(pal["--accent"], pal), _rgb(pal["--bg"], pal)) >= 3.0
        assert contrast(_rgb(pal["--muted"], pal), _rgb(pal["--bg"], pal)) >= 4.5


def test_env159_detectors_are_red():
    """ENV-159…163, детекторы: убрать/испортить правило — css_problems не пуст ровно по коду инварианта."""
    css = CSS.read_text(encoding="utf-8")
    mutations = [
        (".read .cell { margin: 0 0 1.1em; }", ".read .cell { margin: 1.4em 0; }", "ENV-159"),
        (".read .markdown h2 { font-size: 1.6em; margin-top: 3rem; }",
         ".read .markdown h2 { font-size: 1.6em; margin-top: 1.4em; }", "ENV-159"),
        (".read .markdown h3 { font-size: 1.3em; margin-top: 2.1rem; }",
         ".read .markdown h3 { font-size: 1.3em; margin-top: 1rem; }", "ENV-159"),
        (".read .markdown h4 { font-size: 1.12em; margin-top: 1.6rem; }",
         ".read .markdown h4 { font-size: 1em; margin-top: 1.6rem; }", "ENV-160"),
        (".read .markdown h5 { font-size: 1.02em; margin-top: 1.4rem; }",
         ".read .markdown h5 { font-size: 0.83em; margin-top: 1.4rem; }", "ENV-160"),
        (".read .markdown h6 { font-size: 1em; margin-top: 1.4rem; text-transform: none; }",
         ".read .markdown h6 { font-size: 0.67em; margin-top: 1.4rem; text-transform: none; }", "ENV-160"),
        ("background: var(--accent);", "background: var(--border);", "ENV-161"),
        ("margin-top: 0.8em; }", "margin-top: 1.6rem; }", "ENV-159"),
        (".read [id] { scroll-margin-top: 1.25rem; }", ".read [id] { scroll-margin-top: 0; }", "ENV-159"),
        ("  position: sticky;\n  top: 0;", "  position: static;\n  top: 0;", "ENV-162"),
        ("    position: fixed;\n    left: 0;\n    right: 0;", "    position: static;\n    left: 0;\n    right: 0;",
         "ENV-162"),
        ("font-size: 0.85em;\n  line-height: 1.25;", "font-size: 0.6em;\n  line-height: 1.25;", "ENV-162"),
        ("--home-nav-w: clamp(14.5rem, calc(48.75vw - 14.75rem), 34rem);",
         "--home-nav-w: clamp(14.5rem, calc(48.75vw - 14.75rem), 21rem);", "ENV-163"),
    ]
    for old, new, code in mutations:
        assert old in css, old
        mutant = css.replace(old, new, 1)
        found = "\n".join(css_problems(mutant))
        assert code in found, (code, old, found)
    # Снятая черта h2: правило вырезано целиком.
    bar_start = css.index(".read .markdown h2::before {")
    bar_end = css.index("}", css.index("margin-bottom: 0.55rem;", bar_start)) + 1
    found = "\n".join(css_problems(css[:bar_start] + css[bar_end:]))
    assert "ENV-161" in found, found
    assert css_problems(css) == []  # на текущем CSS детектор зелёный


def test_env159_exception_cascade_matters():
    """Порядок каскада: переставить исключение .self-block перед базовыми h2…h6 — детектор красный."""
    css = CSS.read_text(encoding="utf-8")
    block = (".self-block .markdown :is(h2, h3, h4, h5, h6),\n"
             ".read details .markdown :is(h2, h3, h4, h5, h6) { margin-top: 0.8em; }\n")
    assert block in css
    moved = css.replace(block, "", 1)
    anchor = ".read .markdown h2 {"
    moved = moved.replace(anchor, block + anchor, 1)
    found = "\n".join(css_problems(moved))
    assert "ENV-159" in found and "раньше базового" in found, found


# ---------------------------------------------------------------- JS: полоса, aria-hidden, вызов после рендера

def _fn_body(js, head):
    start = js.index(head)
    return js[start:js.index("\n}\n", start) + 3]


def test_env162_read_js_builds_progress_bar_and_updates_it():
    """ENV-162: полоса строится в renderAll до ячеек, aria-hidden, без фокусируемых узлов; updateProgress
    вызывается в updateActive, updateActive — после рендера; при загрузке текущий пункт — первый."""
    rjs = READ_JS.read_text(encoding="utf-8")
    bar = _fn_body(rjs, "function progressBar() {")
    upd = _fn_body(rjs, "function updateProgress(current) {")
    active = _fn_body(rjs, "function updateActive() {")
    render_all = _fn_body(rjs, "function renderAll() {")
    assert "box.className = 'read-progress';" in bar
    assert "box.setAttribute('aria-hidden', 'true');" in bar
    assert "k.className = 'read-progress-k';" in bar and "t.className = 'read-progress-t';" in bar
    for forbidden in ("createElement('details')", "createElement('button')", "createElement('a')",
                      "tabIndex", "tabindex", "addEventListener"):
        assert forbidden not in bar, forbidden  # ENV-164: без сворачивания и новых фокусов
    assert "container.appendChild(progressBar());" in render_all
    assert render_all.index("container.appendChild(progressBar())") < render_all.index("renderCellList(")
    assert render_all.index("window.scrollTo(0, y);") < render_all.index("updateActive();")
    assert "updateProgress(current);" in active
    assert "if (!current) current = _tocItems[0];" in active
    # ENV-40: на загрузке пункт-заголовок занятия получает aria-current/текст полосы, но не класс current.
    assert "const titleItem = current.getAttribute('href') === '#' + PAGE_TITLE_ID;" in active
    assert "if (titleItem) a.classList.remove('current');" in active
    assert "k.textContent" in upd and "t.textContent" in upd
    assert "current.textContent" in upd
    assert "aria-current" in active  # ENV-06 не сломан
    # Порог scroll-spy прежний — 96 px.
    assert "getBoundingClientRect().top <= 96" in active
    # Хук слайда (необязательный) — только для ячеек с полем slide.
    render = RENDER_JS.read_text(encoding="utf-8")
    assert "box.dataset.slide = String(cell.slide);" in render
    assert "cell.slide !== undefined && cell.slide !== null" in render


# ---------------------------------------------------------------- headless-замеры (без браузера — skip)

MEASURE = r"""(() => {
  const px = (v) => Math.round(v * 10) / 10;
  const app = document.getElementById('app');
  const cs = (el, pe) => getComputedStyle(el, pe || null);
  const rgb = (s) => { const m = /rgba?\((\d+),\s*(\d+),\s*(\d+)/.exec(s || ''); return m ? [Number(m[1]), Number(m[2]), Number(m[3])] : null; };
  const steps = Array.from(app.children).filter((el) => el.classList.contains('cell') ||
    el.classList.contains('code-group') || el.tagName === 'DETAILS' || el.classList.contains('self-block'));
  const ownHead = (step) => step.querySelector(':scope > .markdown > h1, :scope > .markdown > h2, :scope > .markdown > h3, :scope > .markdown > h4, :scope > .markdown > h5, :scope > .markdown > h6');
  const plainGaps = [], headGaps = {};
  for (let i = 1; i < steps.length; i += 1) {
    const prev = steps[i - 1].getBoundingClientRect();
    const head = ownHead(steps[i]);
    if (!head) {
      const h = steps[i].querySelector(':scope > .markdown > h1, :scope > .markdown > h2, :scope > .markdown > h3, :scope > .markdown > h4, :scope > .markdown > h5, :scope > .markdown > h6');
      if (!h) plainGaps.push(px(steps[i].getBoundingClientRect().top - prev.bottom));
    } else if (['H2', 'H3', 'H4'].includes(head.tagName)) {
      (headGaps[head.tagName] = headGaps[head.tagName] || []).push(px(head.getBoundingClientRect().top - prev.bottom));
    }
  }
  const sizes = {};
  for (const tag of ['h2', 'h3', 'h4', 'h5', 'h6']) {
    const el = app.querySelector('.markdown ' + tag);
    if (!el) continue;
    const s = cs(el);
    sizes[tag] = { fontSize: px(parseFloat(s.fontSize)), marginTop: px(parseFloat(s.marginTop)) };
  }
  const h2 = app.querySelector('.markdown h2');
  let bar = null;
  if (h2) {
    const b = cs(h2, '::before');
    const bg = cs(h2);
    bar = { content: b.content, display: b.display, width: px(parseFloat(b.width)), height: px(parseFloat(b.height)),
            background: rgb(b.backgroundColor), color: rgb(bg.color) };
  }
  const firstCell = app.querySelector('.cell[id]');
  const firstHead = app.querySelector('.markdown h1[id], .markdown h2[id], .markdown h3[id], .markdown h4[id], .markdown h5[id], .markdown h6[id]');
  const pr = document.querySelector('.read-progress');
  let progress = null;
  if (pr) {
    const s = cs(pr), r = pr.getBoundingClientRect();
    const k = pr.querySelector('.read-progress-k'), t = pr.querySelector('.read-progress-t');
    progress = {
      ariaHidden: pr.getAttribute('aria-hidden'), position: s.position, top: s.top, bottom: s.bottom,
      fontSize: px(parseFloat(s.fontSize)), color: rgb(s.color), background: rgb(s.backgroundColor),
      rect: { top: px(r.top), bottom: px(r.bottom), left: px(r.left), right: px(r.right), height: px(r.height) },
      k: k ? k.textContent : null, t: t ? t.textContent : null,
      focusable: pr.querySelectorAll('a,button,input,select,textarea,[tabindex]').length,
      nodes: pr.querySelectorAll('*').length,
    };
  }
  const actives = Array.from(document.querySelectorAll('#toc a.current'));
  const activeText = actives.map((a) => a.textContent.replace(/\s+/g, ' ').trim());
  const ariaActives = Array.from(document.querySelectorAll('#toc a[aria-current="true"]'));
  const ariaText = ariaActives.map((a) => a.textContent.replace(/\s+/g, ' ').trim());
  const cells = Array.from(app.querySelectorAll('.cell[data-cell]'));
  return {
    theme: document.documentElement.getAttribute('data-theme'),
    innerW: innerWidth, innerH: innerHeight, docSW: document.documentElement.scrollWidth,
    hScroll: document.documentElement.scrollWidth > innerWidth,
    readFont: px(parseFloat(cs(app).fontSize)),
    plainGaps: plainGaps.slice(0, 5), headGaps, sizes, bar,
    progress, activeCount: actives.length, activeText, ariaCount: ariaActives.length, ariaText,
    cellMargin: firstCell ? cs(firstCell).margin : null,
    scrollMarginCell: firstCell ? cs(firstCell).scrollMarginTop : null,
    scrollMarginHead: firstHead ? cs(firstHead).scrollMarginTop : null,
    // ENV-57b: кодовые <details class="code-block"> считаются отдельно; details — решения и явные details
    // из markdown (то, что было до свёртки кода).
    details: app.querySelectorAll('details:not(.code-block)').length,
    codeDetails: app.querySelectorAll('details.code-block').length,
    codeGroups: app.querySelectorAll('.code-group').length,
    selfBlocks: app.querySelectorAll('.self-block').length,
    practiceSolutions: app.querySelectorAll('.practice-solution').length,
    selfBlockHeadMargins: Array.from(app.querySelectorAll('.self-block .markdown h2, .self-block .markdown h3'))
      .map((h) => px(parseFloat(cs(h).marginTop))),
    dataCells: cells.map((e) => e.getAttribute('data-cell')),
    dataSlideCells: app.querySelectorAll('.cell[data-slide]').length,
    idPairsOk: cells.every((e) => e.id === 'cell-' + e.getAttribute('data-cell')),
  };
})()"""

SCROLL_MID = "window.scrollTo(0, Math.round(document.getElementById('app').scrollHeight * 0.45)); 0"
AT_END = "window.scrollTo(0, document.documentElement.scrollHeight); 0"
MID_FACTS = r"""(() => {
  const px = (v) => Math.round(v * 10) / 10;
  const pr = document.querySelector('.read-progress'), r = pr ? pr.getBoundingClientRect() : null;
  const actives = Array.from(document.querySelectorAll('#toc a.current'));
  const ariaActives = Array.from(document.querySelectorAll('#toc a[aria-current="true"]'));
  return {
    scrollY: Math.round(scrollY),
    progressRect: r ? { top: px(r.top), bottom: px(r.bottom), left: px(r.left), right: px(r.right), height: px(r.height) } : null,
    progressText: pr ? pr.textContent.replace(/\s+/g, ' ').trim() : null,
    progressT: pr && pr.querySelector('.read-progress-t') ? pr.querySelector('.read-progress-t').textContent : null,
    activeCount: actives.length,
    activeText: actives.map((a) => a.textContent.replace(/\s+/g, ' ').trim()),
    ariaCount: ariaActives.length,
    ariaText: ariaActives.map((a) => a.textContent.replace(/\s+/g, ' ').trim()),
  };
})()"""
END_FACTS = r"""(() => {
  const px = (v) => Math.round(v * 10) / 10;
  const pr = document.querySelector('.read-progress'), r = pr ? pr.getBoundingClientRect() : null;
  const steps = Array.from(document.getElementById('app').children).filter((el) => el.classList.contains('cell') ||
    el.classList.contains('code-group') || el.tagName === 'DETAILS' || el.classList.contains('self-block'));
  const last = steps.length ? steps[steps.length - 1].getBoundingClientRect() : null;
  return {
    progressRect: r ? { top: px(r.top), bottom: px(r.bottom) } : null,
    lastBottom: last ? px(last.bottom) : null, innerH: innerHeight,
  };
})()"""
ANCHOR_JS = r"""(() => {
  const a = Array.from(document.querySelectorAll('#toc a')).find((x) => {
    const t = document.getElementById(x.getAttribute('href').slice(1));
    return !!t && x.getAttribute('href').startsWith('#cell-') && !!t.querySelector('h2, h3');
  });
  if (!a) return null;
  const href = a.getAttribute('href');
  a.click();
  window.__env51Target = href;
  return href;
})()"""
ANCHOR_FACTS = r"""(() => {
  const px = (v) => Math.round(v * 10) / 10;
  const t = document.getElementById(window.__env51Target.slice(1));
  const h = t ? (t.querySelector('h2, h3') || t) : null;
  const pr = document.querySelector('.read-progress');
  const r = pr ? pr.getBoundingClientRect() : null;
  const tg = document.querySelector('.toc-toggle');
  const tr = tg ? tg.getBoundingClientRect() : null;
  return { href: window.__env51Target, targetTop: h ? px(h.getBoundingClientRect().top) : null,
           targetBottom: h ? px(h.getBoundingClientRect().bottom) : null,
           toggleBottom: tr ? px(tr.bottom) : null,
           progressRect: r ? { top: px(r.top), bottom: px(r.bottom) } : null,
           activeText: Array.from(document.querySelectorAll('#toc a.current')).map((a) => a.textContent.replace(/\s+/g, ' ').trim()) };
})()"""


@pytest.fixture(scope="module")
def browser():
    t26 = pytest.importorskip("test_ENV26")
    with t26._headless() as cdp:
        yield cdp


def _open(cdp, origin, slug, theme, width, height, v):
    t26 = pytest.importorskip("test_ENV26")
    cdp.call("Emulation.setDeviceMetricsOverride",
             {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": False})
    cdp.call("Page.navigate", {"url": f"{origin}/read.html?theme={theme}&env51={v}#{slug}"})
    assert t26._wait(cdp, "document.readyState === 'complete' && document.querySelectorAll('#app .cell').length > 0"
                          " && !!document.querySelector('#app .read-progress')"), "чтение не отрисовалось с полосой"
    t26._settle(cdp, seconds=0.4)
    return t26


def _wait_scroll_settle(t26, cdp):
    """Ждёт остановки плавной прокрутки (scrollIntoView behavior: smooth)."""
    prev, stable = None, 0
    for _ in range(80):
        time.sleep(0.15)
        y = t26._evaluate(cdp, "Math.round(scrollY)")
        if y == prev:
            stable += 1
            if stable >= 5:
                return
        else:
            stable = 0
        prev = y


VIEWPORTS = [("light", 1400, 900), ("dark", 1400, 900), ("light", 390, 844), ("dark", 390, 844)]


@pytest.mark.parametrize("theme,width,height", VIEWPORTS, ids=[f"{t}-{w}x{h}" for t, w, h in VIEWPORTS])
def test_env51_headless_gaps_sizes_bar_and_progress(browser, built_site, theme, width, height):
    """ENV-159…162 в браузере: l06, обе темы, 1400 и 390 px — зазоры/кегли, черта с контрастом, полоса
    (sticky сверху / fixed снизу), aria-hidden, текст = текущий раздел; справа/снизу ничего не перекрыто."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    env_dir = built_site.out / "env"
    assert (env_dir / "css" / "app.css").read_bytes() == CSS.read_bytes()
    t26 = pytest.importorskip("test_ENV26")
    with t26._static_server(env_dir) as origin:
        m = _open(browser, origin, "l06", theme, width, height, f"{theme}-{width}")
        top = t26._evaluate(browser, MEASURE)
        assert top["theme"] == theme
        assert top["innerW"] == width and top["innerH"] == height

        # ENV-159: ритм — зазор до h2 ≥ 2×, до h3 ≥ 1.5×, до h4 ≥ 1.2× межъячеечного.
        assert top["plainGaps"], "на l06 нет шагов без заголовка — межъячеечный зазор не измерить"
        plain = top["plainGaps"][0]
        for tag, ratio in (("H2", 2.0), ("H3", 1.5), ("H4", 1.2)):
            assert top["headGaps"].get(tag), (tag, top["headGaps"])
            assert min(top["headGaps"][tag]) + 0.3 >= ratio * plain - 1.0, (tag, top["headGaps"][tag], plain)
        assert top["cellMargin"] == "0px 0px 18.48px", top["cellMargin"]  # было 23.52px 0px
        want_margin = "20px" if width > 960 else "56px"  # 1.25rem на десктопе; 3.5rem в узком окне
        assert top["scrollMarginCell"] == want_margin and top["scrollMarginHead"] in (want_margin, None), \
            (top["scrollMarginCell"], top["scrollMarginHead"], want_margin)

        # ENV-160: кегли h4 ≥ текста; шкала h2 > h3 > h4.
        read_font = top["readFont"]
        assert read_font == pytest.approx(16.8, abs=0.2)
        for tag in ("h4", "h5", "h6"):
            if tag in top["sizes"]:
                assert top["sizes"][tag]["fontSize"] + 0.05 >= read_font, (tag, top["sizes"][tag], read_font)
        assert top["sizes"]["h2"]["fontSize"] > top["sizes"]["h3"]["fontSize"] > top["sizes"]["h4"]["fontSize"]
        assert top["sizes"]["h4"]["marginTop"] == pytest.approx(25.6, abs=0.2)  # 1.6rem

        # ENV-161: черта h2 есть и видна, контраст --accent/--bg ≥ 3:1.
        bar = top["bar"]
        assert bar and bar["content"] not in ("none", "normal") and bar["display"] == "block"
        assert bar["width"] > 0 and bar["height"] > 0 and bar["background"]
        bg = top["progress"]["background"]  # --bg из вычисленного стиля (подложка полосы = var(--bg))
        assert contrast(bar["background"], bg) >= 3.0, (bar, bg, contrast(bar["background"], bg))

        # ENV-162: полоса на месте, декоративна, без фокусов, контраст текста ≥ 4.5:1.
        pr = top["progress"]
        assert pr["ariaHidden"] == "true" and pr["focusable"] == 0
        assert pr["position"] == ("sticky" if width > 960 else "fixed"), (width, pr["position"])
        assert pr["fontSize"] == pytest.approx(0.85 * read_font, abs=0.2)
        assert pr["color"] and pr["background"] and contrast(pr["color"], pr["background"]) >= 4.5
        assert pr["k"] and re.match(r"^\d+ / \d+ · $", pr["k"]), pr["k"]
        # после загрузки текущий пункт есть в aria-current (ENV-40: класс current у пункта-заголовка не
        # ставится на загрузке; разделы получают current при прокрутке), текст полосы = его заголовок.
        assert top["ariaCount"] == 1, (top["ariaCount"], top["ariaText"])
        assert top["activeCount"] <= 1, top["activeText"]
        assert pr["t"] == top["ariaText"][0], (pr["t"], top["ariaText"])
        if width > 960:
            assert pr["rect"]["left"] >= 272 - 1, pr["rect"]  # не перекрывает оглавление слева
            assert pr["rect"]["right"] <= width, pr["rect"]
            assert pr["rect"]["top"] + pr["rect"]["height"] <= 100  # в потоке сверху
        else:
            assert pr["rect"]["left"] == 0 and abs(pr["rect"]["right"] - (width - 15)) <= 2, (pr["rect"], width)
            assert pr["rect"]["bottom"] == height and pr["rect"]["top"] > height - 60, pr["rect"]

        # прокрутка к середине: полоса прилипла сверху/снизу, текст следует за разделом.
        t26._evaluate(browser, SCROLL_MID)
        t26._settle(browser, seconds=0.4)
        mid = t26._evaluate(browser, MID_FACTS)
        assert mid["activeCount"] == 1 and mid["ariaCount"] == 1, mid
        assert mid["progressT"] == mid["activeText"][0] == mid["ariaText"][0], mid
        if width > 960:
            assert abs(mid["progressRect"]["top"]) <= 1, mid["progressRect"]
            assert mid["progressRect"]["bottom"] < mid["progressRect"]["top"] + 30
        else:
            assert abs(mid["progressRect"]["bottom"] - height) <= 1, mid["progressRect"]
        # горизонтального скролла нет ни на одной ширине (390×844 — критерий приёмки).
        assert not top["hScroll"], (top["docSW"], top["innerW"])
        assert t26._evaluate(browser, "!document.documentElement.scrollWidth || document.documentElement.scrollWidth <= innerWidth")

        # конец страницы: мобильная полоса не перекрывает последний блок.
        t26._evaluate(browser, AT_END)
        t26._settle(browser, seconds=0.3)
        end = t26._evaluate(browser, END_FACTS)
        if width <= 960:
            assert end["lastBottom"] is not None and end["lastBottom"] <= end["progressRect"]["top"] + 1, end

        # порядок #cell-N/data-cell не изменился; details/.code-group на месте.
        cells = [int(x) for x in top["dataCells"]]
        assert len(cells) > 50 and cells == sorted(set(cells)), "порядок data-cell нарушен"
        assert top["idPairsOk"], "id ячейки не совпадает с cell-<data-cell>"
        assert top["dataSlideCells"] > 50, "хук data-slide не проставился"
        assert top["details"] >= 1 and top["codeGroups"] >= 1, (top["details"], top["codeGroups"])

        # переход по оглавлению: заголовок не прижат к верху и не спрятан под полосой.
        href = t26._evaluate(browser, ANCHOR_JS)
        assert href and t26._wait(browser, "!!window.__env51Target", 5)
        _wait_scroll_settle(t26, browser)
        anchor = t26._evaluate(browser, ANCHOR_FACTS)
        assert anchor["targetTop"] is not None
        assert anchor["targetTop"] >= 19.5, anchor  # scroll-margin-top: 1.25rem = 20 px (десктоп)
        if width > 960:
            assert anchor["targetTop"] >= anchor["progressRect"]["bottom"] - 0.5, anchor
        else:
            # мобильный: якорь ниже кнопки «Оглавление» (иначе заголовок спрятан под ней).
            assert anchor["targetTop"] >= anchor["toggleBottom"] - 0.5, anchor
        assert not t26._evaluate(browser, "document.querySelectorAll('#toc a.current').length !== 1")


def test_env51_headless_h5_h6_scale_and_l10_groups_p5_practice(browser, built_site):
    """ENV-160 на реальных h5/h6 (l16): кегли не мельче текста; l10: .code-group на месте (в l08 в бандле
    нет ни details решений, ни group — на нём проверяются кодовые details ENV-57b); l06 (details/.code-group)
    проверен в тесте выше;
    p5: практика не «разулась» — .self-block и скрытые решения на месте, воздух заголовков внутри 0.8em."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    t26 = pytest.importorskip("test_ENV26")
    env_dir = built_site.out / "env"
    with t26._static_server(env_dir) as origin:
        m16 = _open(browser, origin, "l16", "light", 1400, 900, "l16")
        top16 = t26._evaluate(browser, MEASURE)
        assert "h5" in top16["sizes"] and "h6" in top16["sizes"], top16["sizes"]
        for tag in ("h5", "h6"):
            assert top16["sizes"][tag]["fontSize"] + 0.05 >= top16["readFont"], (tag, top16["sizes"][tag])
        assert top16["sizes"]["h5"]["fontSize"] == pytest.approx(1.02 * 16.8, abs=0.2)
        assert top16["sizes"]["h6"]["fontSize"] == pytest.approx(16.8, abs=0.2)

        m10 = _open(browser, origin, "l10", "light", 1400, 900, "l10")
        top10 = t26._evaluate(browser, MEASURE)
        assert top10["codeGroups"] >= 1, top10["codeGroups"]
        assert [int(x) for x in top10["dataCells"]] == sorted(set(int(x) for x in top10["dataCells"]))

        m08 = _open(browser, origin, "l08", "light", 1400, 900, "l08")
        top08 = t26._evaluate(browser, MEASURE)
        # в l08 в данных бандла нет ни solution-, ни group-ячеек: details решений/.code-group здесь не проверить,
        # но код л08 свёрнут в details.code-block (ENV-57b; в чтении — все), а порядок ячеек и отсутствие
        # горизонтального скролла — регрессия ENV-51.
        assert top08["details"] == 0 and top08["codeGroups"] == 0, (top08["details"], top08["codeGroups"])
        assert top08["codeDetails"] >= 10, top08["codeDetails"]
        assert [int(x) for x in top08["dataCells"]] == sorted(set(int(x) for x in top08["dataCells"]))
        assert not top08["hScroll"]

        mp5 = _open(browser, origin, "p5", "light", 1400, 900, "p5")
        top5 = t26._evaluate(browser, MEASURE)
        assert top5["selfBlocks"] >= 1 and top5["practiceSolutions"] >= 1, \
            (top5["selfBlocks"], top5["practiceSolutions"])
        assert top5["selfBlockHeadMargins"], "в блоках «Решите сами» нет заголовков — исключение не проверить"
        assert max(top5["selfBlockHeadMargins"]) <= 24.0, top5["selfBlockHeadMargins"]  # 0.8em от h2 ≈ 21.5 px
        assert not top5["hScroll"]
        # стили .self-block (полоса слева) и метка на месте.
        style = t26._evaluate(browser, """(() => { const b = document.querySelector('.self-block'), l = document.querySelector('.self-label');
          return { border: getComputedStyle(b).borderLeftWidth, label: l ? l.textContent : null }; })()""")
        assert style["border"] == "3px" and style["label"] == "Решите сами", style
