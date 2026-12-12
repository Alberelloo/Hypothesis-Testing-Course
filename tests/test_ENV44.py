"""Тесты ENV-44: выделение текста в «Лектории» — палитрой темы; в тёмной теме не белым.

Постановка — бриф ведущего (спеки и записи в IMPROVEMENT-BACKLOG.md нет). Заказчик: «Сделай выделение
текста в тёмной теме не белым, а немного другим цветом, чтобы легче видеть это.» Идентификатор ENV-44 здесь —
имя задачи (как ENV-40/ENV-41, IMPROVEMENT-BACKLOG.md «Пометка об идентификаторах»); прежний инвариант
ENV-44 из specs/ENV-02.md (исполнение print(6*7)) — это ENV-02-44, он в tests/test_ENV02.py.

Инварианты:
- ENV-44.1 (app.css): правила `::selection` и `::-moz-selection` есть, объявлены раздельно (в общем
  селекторном списке браузер без префиксного псевдоэлемента отбросил бы оба) и одинаковы; фон и цвет текста
  заданы только переменными палитры (`var(--selection)`, `var(--selection-text)`) — без прямых значений цвета
  и без объявлений переменных: `--accent` и остальные переменные темы не переопределяются.
- ENV-44.2 (app.css): `--selection` и `--selection-text` определены в светлой, тёмной и «как в системе»
  палитрах; «как в системе» несёт значения тёмной темы.
- ENV-44.3 (расчёт по палитре): контраст текста выделения с фоном выделения ≥ 4.5:1 в обеих темах; в тёмной
  теме фон выделения — тёмный, не белый (относительная яркость ≤ 0.5, фон темнее текста); в светлой теме
  текст выделения не белый (белый на светлой подложке даёт контраст < 4.5 — красен); фон выделения отличим
  от фона страницы (≥ 1.3:1), иначе выделение не видно; фон — смесь акцента темы с фоном страницы (MIX:
  светлая 30 % акцента, тёмная 40 %) с точностью округления до 8 бит.
- ENV-44.4 (headless-браузер по стенду test_ENV26, без браузера — skip): на read.html?theme=<тема>#l01
  у программно выделенного фрагмента getComputedStyle(el, '::selection') даёт фон и цвет текста, равные
  палитре (±1/255 на канал), контраст ≥ 4.5:1 — в абзаце, коде и ссылке одинаково; на экране (скриншот
  выделенного диапазона) основной цвет — фон выделения, в тёмной теме в выделении нет белых пикселей текста.

Детекторы обязательны (test_env44_detector_*): на CSS без правил выделения, с объединёнными селекторами,
с прямым значением цвета в правиле, без переменной в палитре, с белым фоном или фоном страницы в тёмной
теме, с белым текстом в светлой теме — красны; в браузере — без правил (системное выделение) и с белым
текстом выделения в тёмной теме.
"""
import base64
import re
import struct
import time
import zlib
from collections import Counter

import pytest

from exec_helpers import ROOT

ENV = ROOT / "env"
APP_CSS = ENV / "css" / "app.css"

CONTRAST_MIN = 4.5        # WCAG 2.x AA для обычного текста (бриф: контраст ≥ 4.5:1)
VISIBLE_MIN = 1.3         # фон выделения отличим от фона страницы (расчёт: светлая 1.50, тёмная 2.09)
DARK_LUMA_MAX = 0.5       # «фон не белый» в тёмной теме: относительная яркость фона выделения
MIX = {"light": 0.30, "dark": 0.40, "system": 0.40}   # доля акцента темы в фоне выделения (комментарий в app.css)
VARS = ("--selection", "--selection-text")
EXPECTED_RULE = "background-color: var(--selection); color: var(--selection-text);"

PALETTES = {
    "light": re.compile(r':root\s*,\s*:root\[data-theme="light"\]\s*\{'),
    "dark": re.compile(r':root\[data-theme="dark"\]\s*\{'),
    "system": re.compile(r'@media\s*\(prefers-color-scheme:\s*dark\)\s*\{'),
}
THEMES = ("light", "dark")


# ---------------------------------------------------------------- разбор CSS

def _no_comments(css):
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def _block(css, rx):
    """Текст внутри скобок блока, на который указывает `rx` (с учётом вложенных скобок)."""
    m = rx.search(css)
    assert m, f"блок палитры не найден: {rx.pattern}"
    b = css.rfind("{", 0, m.end())
    assert b >= 0, f"regex блока палитры не кончается скобкой: {rx.pattern}"
    depth, j = 0, b
    while j < len(css):
        depth += (css[j] == "{") - (css[j] == "}")
        if depth == 0:
            break
        j += 1
    assert j > b and depth == 0, "не закрыта скобка блока палитры"
    return css[b + 1:j]


def _palette(css, key):
    """Переменные палитры `key`: имя → значение."""
    return dict(re.findall(r"(--[\w-]+)\s*:\s*([^;]+);", _block(css, PALETTES[key])))


def _rule_bodies(css, selector):
    """Тела правил `selector { … }` (селектор — целиком слева от `{`)."""
    return re.findall(r"(?<![\w-])" + re.escape(selector) + r"\s*\{([^}]*)\}", css)


def _norm(body):
    return re.sub(r"\s+", " ", body.strip())


def _resolve(pal, name):
    """Цвет переменной палитры: шестнадцатеричный литерал или var()-ссылка внутри той же палитры."""
    value = pal[name].strip()
    ref = re.fullmatch(r"var\(\s*(--[\w-]+)\s*\)", value)
    if ref:
        return _resolve(pal, ref.group(1))
    lit = re.fullmatch(r"#([0-9a-f]{6})", value, re.IGNORECASE)
    assert lit, f"{name}: не разобрано значение {value!r}"
    return tuple(int(lit.group(1)[i:i + 2], 16) for i in (0, 2, 4))


def _luma(rgb):
    def channel(c):
        c /= 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    """Контраст по WCAG 2.x: (L1 + 0.05) / (L2 + 0.05)."""
    hi, lo = sorted((_luma(a), _luma(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def _mix(accent, bg, share):
    """color-mix(in srgb, акцент share, фон 1-share) с округлением до 8 бит — так красит браузер."""
    return tuple(round(share * a + (1 - share) * b) for a, b in zip(accent, bg))


def _hex(rgb):
    return "#%02x%02x%02x" % tuple(rgb)


def selection_colors(css):
    """Разрешённые по палитре цвета: фон страницы, акцент, фон и текст выделения — для каждой палитры."""
    out = {}
    for key in PALETTES:
        pal = _palette(css, key)
        out[key] = {name: _resolve(pal, name) for name in ("--bg", "--accent", *VARS)}
    return out


def css_problems(css):
    """ENV-44.1–44.3 по исходнику app.css: список проблем (пусто — инварианты выполнены)."""
    out = []
    nc = _no_comments(css)

    # ENV-44.1: два раздельных одинаковых правила; цвета — только переменные палитры.
    plain, moz = _rule_bodies(nc, "::selection"), _rule_bodies(nc, "::-moz-selection")
    if len(plain) != 1:
        out.append(f"ENV-44.1: правил ::selection {len(plain)}, а не 1")
    if len(moz) != 1:
        out.append(f"ENV-44.1: правил ::-moz-selection {len(moz)}, а не 1")
    for name, bodies in (("::selection", plain), ("::-moz-selection", moz)):
        for body in bodies:
            if _norm(body) != EXPECTED_RULE:
                out.append(f"ENV-44.1: {name} {{ {_norm(body)} }} — ожидалось {{ {EXPECTED_RULE} }}")
    if len(plain) == 1 and len(moz) == 1 and _norm(plain[0]) != _norm(moz[0]):
        out.append("ENV-44.1: правила ::selection и ::-moz-selection расходятся")
    if re.search(r"::selection\s*,|,\s*::(?:moz-)?selection", nc):
        out.append("ENV-44.1: селекторы объединены в список — браузер без ::-moz-selection отбросит оба")

    # ENV-44.2: переменные во всех трёх палитрах; «как в системе» — со значениями тёмной.
    pals = {}
    for key in PALETTES:
        pals[key] = _palette(nc, key)
        for name in VARS:
            if name not in pals[key]:
                out.append(f"ENV-44.2: в палитре {key} нет {name}")
    for name in VARS:
        if name in pals["dark"] and name in pals["system"] and pals["dark"][name] != pals["system"][name]:
            out.append(f"ENV-44.2: {name} в «как в системе» ({pals['system'][name].strip()}) "
                       f"расходится с тёмной темой ({pals['dark'][name].strip()})")

    # ENV-44.3: контраст, «не белый» в тёмной теме, видимость, происхождение цвета (смесь акцента с фоном).
    for key in THEMES:
        try:
            pal = selection_colors(nc)[key]
        except (KeyError, AssertionError) as e:
            out.append(f"ENV-44.3: {key}: палитра не разрешается ({e})")
            continue
        sel, txt, bg, accent = pal["--selection"], pal["--selection-text"], pal["--bg"], pal["--accent"]
        c = contrast(txt, sel)
        if c < CONTRAST_MIN:
            out.append(f"ENV-44.3: {key}: контраст текста выделения с фоном {c:.2f} < {CONTRAST_MIN}")
        if key == "dark" and (_luma(sel) > DARK_LUMA_MAX or _luma(sel) >= _luma(txt)):
            out.append(f"ENV-44.3: dark: фон выделения {_hex(sel)} светлый/белый (яркость {_luma(sel):.3f})")
        v = contrast(sel, bg)
        if v < VISIBLE_MIN:
            out.append(f"ENV-44.3: {key}: фон выделения не отличим от фона страницы ({v:.2f} < {VISIBLE_MIN})")
        want = _mix(accent, bg, MIX[key])
        if sel != want:
            out.append(f"ENV-44.3: {key}: фон выделения {_hex(sel)} — не смесь акцента {MIX[key]:.0%} "
                       f"с фоном страницы ({_hex(want)})")
    return out


# ---------------------------------------------------------------- ENV-44.1–44.3 (исходник)

def test_env44_css_selection_rules_palette_and_contrast():
    """ENV-44.1–44.3 по исходнику app.css; печать — цвета и контрасты обеих тем."""
    css = APP_CSS.read_text(encoding="utf-8")
    problems = css_problems(css)
    for key in THEMES:
        pal = selection_colors(_no_comments(css))[key]
        sel, txt = pal["--selection"], pal["--selection-text"]
        print(f"[ENV-44] {key}: фон выделения {_hex(sel)}, текст {_hex(txt)}, "
              f"контраст {contrast(txt, sel):.2f}:1, отличим от фона страницы {contrast(sel, pal['--bg']):.2f}:1")
    print("[ENV-44] проблемы CSS:", problems or "нет")
    assert not problems


def _sub(css, pattern, repl):
    new, n = re.subn(pattern, repl, css)
    assert n == 1, (pattern, n)
    return new


def test_env44_detector_is_red_on_old_and_broken_css():
    """Детектор: каждое нарушение даёт красный код своего инварианта; на текущем CSS — зелёно."""
    css = APP_CSS.read_text(encoding="utf-8")
    rules = r"(?m)^::selection \{[^\n]*\}\n::-moz-selection \{[^\n]*\}\n"
    dark_bg = _hex(selection_colors(_no_comments(css))["dark"]["--bg"])
    light_text = r"(?m)^  (--selection-text: )var\(--text\)(;\n  color-scheme: light;)"
    dark_sel = r"(?m)^(  --selection: )[^;]+(;\n  --selection-text: [^;]+;\n  color-scheme: dark;)"
    broken = (
        ("ENV-44.1", "нет правил выделения (CSS до ENV-44)", lambda c: _sub(c, rules, "\n")),
        ("ENV-44.1", "селекторы объединены в список",
         lambda c: _sub(c, rules, lambda m: "::selection, ::-moz-selection {" + m.group(0).split("{", 1)[1].split("\n")[0] + "\n")),
        ("ENV-44.1", "прямое значение цвета в правиле",
         lambda c: _sub(c, r"(?m)^(::selection \{ background-color: )var\(--selection\)", r"\1#374a6e")),
        ("ENV-44.2", "в светлой палитре нет --selection",
         lambda c: _sub(c, r"(?m)^  --selection: [^;]+;\n(  --selection-text: [^;]+;\n  color-scheme: light;)", r"\1")),
        ("ENV-44.3", "белый фон выделения в тёмной теме", lambda c: _sub(c, dark_sel, r"\1#ffffff\2")),
        ("ENV-44.3", "фон выделения в тёмной теме = фон страницы",
         lambda c: _sub(c, dark_sel, lambda m: m.group(1) + dark_bg + m.group(2))),
        ("ENV-44.3", "белый текст выделения в светлой теме", lambda c: _sub(c, light_text, r"\1#ffffff\2")),
    )
    for code, what, break_it in broken:
        codes = {p.split(":")[0] for p in css_problems(break_it(css))}
        assert code in codes, (what, code, codes)
    assert css_problems(css) == [], "на текущем CSS детектор должен быть зелёным"


# ---------------------------------------------------------------- ENV-44.4 (headless-браузер, стенд test_ENV26)

VISIBLE_JS = ("const visible = (e) => e.textContent.trim().length >= 8 && !e.closest('[hidden]') "
              "&& e.getClientRects().length > 0;")

# Первый видимый элемент по селектору `sel` с текстом; прямоугольник его содержимого — в координатах документа.
LOCATE = r"""(() => {
  %s
  const el = Array.from(document.querySelectorAll(%s)).find(visible);
  if (!el) return null;
  const range = document.createRange(); range.selectNodeContents(el);
  const r = range.getBoundingClientRect();
  return { tag: el.tagName.toLowerCase(), theme: document.documentElement.getAttribute('data-theme'),
           rect: [r.left + scrollX, r.top + scrollY, r.width, r.height] };
})()""" % (VISIBLE_JS, "%s")

# Выделяет тот же элемент и снимает вычисленный стиль ::selection.
SELECT = r"""(() => {
  %s
  const el = Array.from(document.querySelectorAll(%s)).find(visible);
  if (!el) return null;
  const range = document.createRange(); range.selectNodeContents(el);
  const sel = getSelection(); sel.removeAllRanges(); sel.addRange(range);
  const cs = getComputedStyle(el, '::selection');
  return { selBg: cs.backgroundColor, selColor: cs.color, selected: sel.toString().length };
})()""" % (VISIBLE_JS, "%s")

CLEAR = "(() => { getSelection().removeAllRanges(); return 1; })()"

# Удаляет из загруженных таблиц стилей правила ::selection и ::-moz-selection (состояние «CSS до ENV-44»).
DROP_RULES = r"""(() => { let n = 0; for (const sh of document.styleSheets) { let rules; try { rules = sh.cssRules; } catch (e) { continue; }
  for (let i = rules.length - 1; i >= 0; i--) {
    if (rules[i].selectorText === '::selection' || rules[i].selectorText === '::-moz-selection') { sh.deleteRule(i); n += 1; } } }
  return n; })()"""

WHITE_TEXT = r"""(() => { const st = document.createElement('style'); st.id = 'env44-white';
  st.textContent = '::selection { color: rgb(255, 255, 255); } ::-moz-selection { color: rgb(255, 255, 255); }';
  document.head.appendChild(st); return 1; })()"""

TARGETS = {"абзац": "#app .cell p", "код": "#app .cell pre", "ссылка": "#app .cell a[href]"}
FRAME_TRIES, FRAME_SLEEP = 25, 0.2   # headless Chrome отдаёт прошлый кадр композитора: ждём свежий, ≤ 5 с


def _rgb(css_color):
    """'rgb(55, 74, 110)' → (55, 74, 110); None — цвета нет (прозрачный, пустой)."""
    if not css_color or css_color == "transparent" or re.fullmatch(r"rgba\(\s*0,\s*0,\s*0,\s*0\)", css_color):
        return None
    m = re.fullmatch(r"rgba?\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)(?:,\s*[\d.]+)?\)", css_color)
    assert m, f"не разобран цвет {css_color!r}"
    return tuple(round(float(v)) for v in m.groups())


def style_problems(theme, sel_bg, sel_color, want):
    """ENV-44.4 по вычисленному стилю ::selection: фон и цвет — из палитры, контраст ≥ 4.5, в тёмной не белый."""
    bg, txt = _rgb(sel_bg), _rgb(sel_color)
    if bg is None:
        return [f"ENV-44.4: {theme}: у ::selection нет фона ({sel_bg!r}) — действует системное выделение"]
    out = []
    for name, got, exp in (("фон", bg, want["--selection"]), ("текст", txt, want["--selection-text"])):
        if max(abs(g - e) for g, e in zip(got, exp)) > 1:
            out.append(f"ENV-44.4: {theme}: {name} {got} ≠ палитра {exp}")
    if contrast(txt, bg) < CONTRAST_MIN:
        out.append(f"ENV-44.4: {theme}: контраст текста выделения с фоном {contrast(txt, bg):.2f} < {CONTRAST_MIN}")
    if theme == "dark" and _luma(bg) > DARK_LUMA_MAX:
        out.append(f"ENV-44.4: dark: фон выделения {_hex(bg)} светлый/белый")
    return out


def pixel_problems(theme, pixels, want):
    """ENV-44.4 по пикселям скриншота выделенного диапазона: основной цвет — фон выделения; в тёмной теме
    нет чисто белых пикселей текста (системное выделение красит текст белым). → (проблемы, цвет, белых)."""
    counts = Counter(pixels)
    top, total = counts.most_common(1)[0][0], sum(counts.values())
    out = []
    if max(abs(a - b) for a, b in zip(top, want["--selection"])) > 2:
        out.append(f"ENV-44.4: {theme}: основной цвет кадра {top} — не фон выделения {want['--selection']}")
    if counts[top] < total // 4:
        out.append(f"ENV-44.4: {theme}: выделение занимает {counts[top]} из {total} пикселей кадра (меньше четверти)")
    white = counts.get((255, 255, 255), 0)
    if theme == "dark" and white:
        out.append(f"ENV-44.4: dark: в выделении белый текст — {white} пикселей #ffffff из {total}")
    return out, top, white


def _png_pixels(data):
    """PNG скриншота CDP (8 бит, RGB/RGBA, без чересстрочности) → список пикселей (r, g, b)."""
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "скриншот не PNG"
    pos, idat, size, bpp = 8, [], None, None
    while pos < len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + length]
        if kind == b"IHDR":
            w, h, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB", body)
            assert depth == 8 and ctype in (2, 6) and interlace == 0, (depth, ctype, interlace)
            size, bpp = (w, h), 3 if ctype == 2 else 4
        elif kind == b"IDAT":
            idat.append(body)
        pos += 12 + length
    width, height = size
    raw = zlib.decompress(b"".join(idat))
    stride = width * bpp
    pixels, prev = [], bytearray(stride)
    for y in range(height):
        ftype = raw[y * (stride + 1)]
        line = bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride):
            a, b, c = (line[i - bpp] if i >= bpp else 0), prev[i], (prev[i - bpp] if i >= bpp else 0)
            if ftype == 1:
                line[i] = (line[i] + a) & 255
            elif ftype == 2:
                line[i] = (line[i] + b) & 255
            elif ftype == 3:
                line[i] = (line[i] + (a + b) // 2) & 255
            elif ftype == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        pixels.extend(tuple(line[x:x + 3]) for x in range(0, stride, bpp))
        prev = line
    return pixels


def test_env44_headless_selection_is_theme_colored(built_site):
    """ENV-44.4: собранное чтение read.html?theme=<тема>#l01 в headless-браузере (CDP, стенд test_ENV26)."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    env_dir = built_site.out / "env"
    assert (env_dir / "css" / "app.css").read_bytes() == APP_CSS.read_bytes(), "бандл несёт не тот app.css"
    t26 = pytest.importorskip("test_ENV26")
    evaluate, wait, settle = t26._evaluate, t26._wait, t26._settle
    want = selection_colors(_no_comments(APP_CSS.read_text(encoding="utf-8")))
    step = 0

    with t26._static_server(env_dir) as origin, t26._headless() as cdp:
        cdp.call("Emulation.setDeviceMetricsOverride",
                 {"width": 1280, "height": 900, "deviceScaleFactor": 1, "mobile": False})
        # Активное выделение: без авторских правил системные цвета — как в окне в фокусе (детектор ниже).
        cdp.call("Emulation.setFocusEmulationEnabled", {"enabled": True})

        def open_read(theme):
            nonlocal step
            step += 1
            cdp.call("Page.navigate", {"url": f"{origin}/read.html?theme={theme}&v={step}#l01"})
            ready = (f"document.readyState === 'complete' && location.search.includes('v={step}') && "
                     f"document.documentElement.getAttribute('data-theme') === '{theme}' && "
                     "document.querySelectorAll('#app .cell').length > 0")
            assert wait(cdp, ready), f"страница чтения ({theme}) не отрисовалась"
            settle(cdp, seconds=0.5)

        def capture(loc):
            x, y, w, h = loc["rect"]
            assert w > 50 and h > 10, ("пустой кадр выделения", loc["rect"])
            res = cdp.call("Page.captureScreenshot", {
                "format": "png", "captureBeyondViewport": True,
                "clip": {"x": x, "y": y, "width": w, "height": h, "scale": 1}}, timeout=60)
            return _png_pixels(base64.b64decode(res["data"]))

        def top_color(pixels):
            return Counter(pixels).most_common(1)[0][0]

        def reference(loc):
            """Основной цвет кадра без выделения — когда два кадра подряд совпали (кадр устоялся)."""
            evaluate(cdp, CLEAR)
            prev, top = None, None
            for _ in range(FRAME_TRIES):
                prev, top = top, top_color(capture(loc))
                if prev == top:
                    return top
                time.sleep(FRAME_SLEEP)
            return top

        def highlighted(theme, target):
            """(стиль ::selection, пиксели кадра с выделением) для `target` или None, если элемента нет."""
            loc = evaluate(cdp, LOCATE % repr(target))
            if loc is None:
                return None
            assert loc["theme"] == theme, (theme, target, loc)
            ref = reference(loc)
            info = evaluate(cdp, SELECT % repr(target))
            assert info["selected"] >= 8, (theme, target, info)
            pixels = []            # ждём кадр, где выделение уже нарисовано (цвет кадра отличается от эталона)
            for tries in range(1, FRAME_TRIES + 1):
                pixels = capture(loc)
                if top_color(pixels) != ref:
                    break
                time.sleep(FRAME_SLEEP)
            print(f"[ENV-44] {theme} <{loc['tag']}> кадр {loc['rect'][2]:.0f}x{loc['rect'][3]:.0f} px: "
                  f"без выделения {ref}, с выделением {top_color(pixels)}, попыток {tries}")
            return info, pixels

        for theme in THEMES:
            open_read(theme)
            problems, kinds = [], 0
            for name, target in TARGETS.items():
                got = highlighted(theme, target)
                if got is None:
                    continue
                kinds += 1
                info, pixels = got
                found = style_problems(theme, info["selBg"], info["selColor"], want[theme])
                found_px, top, white = pixel_problems(theme, pixels, want[theme])
                problems += found + found_px
                print(f"[ENV-44] {theme}/{name}: ::selection фон {info['selBg']}, текст {info['selColor']}; "
                      f"основной цвет {top}, белый текст {white} px")
            assert kinds >= 2, (theme, "в занятии не нашлось абзаца и кода для выделения")
            assert not problems, problems

            # Детектор 1 — CSS до ENV-44 (правил выделения нет): системное выделение, не палитра темы.
            # (Chrome отбрасывает правило ::-moz-selection при разборе — в его таблице одно правило.)
            assert evaluate(cdp, DROP_RULES) >= 1, "в таблице стилей не найдено правил выделения"
            info, pixels = highlighted(theme, TARGETS["абзац"])
            assert style_problems(theme, info["selBg"], info["selColor"], want[theme]), "стиль детектора зелёный без правил"
            found_px, top, white = pixel_problems(theme, pixels, want[theme])
            assert found_px, "пиксели детектора зелёные без правил"
            print(f"[ENV-44] детектор «без правил» {theme}: фон {info['selBg']}, текст {info['selColor']}, "
                  f"основной цвет {top}, белый текст {white} px; {found_px}")

            # Детектор 2 — правила на месте, но текст выделения белый: стиль красен в обеих темах,
            # в тёмной краснеет и «белый текст» на экране (жалоба заказчика).
            open_read(theme)
            evaluate(cdp, WHITE_TEXT)
            info, pixels = highlighted(theme, TARGETS["абзац"])
            assert style_problems(theme, info["selBg"], info["selColor"], want[theme]), "стиль детектора зелёный на белом тексте"
            found_px, top, white = pixel_problems(theme, pixels, want[theme])
            if theme == "dark":
                assert any("белый текст" in p for p in found_px), found_px
            print(f"[ENV-44] детектор «белый текст» {theme}: {found_px}")

        assert not cdp.exceptions(), cdp.exceptions()
        # favicon.ico страница не объявляет; его 404 — запрос самого браузера, не ресурс бандла.
        failures = [f for f in cdp.http_failures() if not f[1].endswith("/favicon.ico")]
        assert not failures, failures
