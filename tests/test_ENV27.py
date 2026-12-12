"""ENV-27 — один размер графиков на странице (решение заказчика, 2026-12-11).

Постановка — IMPROVEMENT-BACKLOG.md, ENV-27 (спеки нет; бриф ведущего). Заказчик: «Часть графиков
неправильного размера на странице (маленькие и сплющенные) — нужно их под один размер сделать».
Причина: figsize в ноутбуках разные (SVG 349×170 pt и 979×547 pt), а CSS задавал только
`max-width: 100%` — мелкие рисунки оставались мелкими рядом с широкими.

  ENV-105  структурный  CSS задаёт единую ширину (width: 100% — контентная колонка) и `height: auto`
                         для `figure.figure img` и `figure.figure-svg svg` (формулировка инварианта —
                         по бэклогу). Фактически SVG вставляется как `<img>` (render.js), поэтому то же
                         объявление обязано покрывать `figure.figure-svg img`; медиа-пару
                         `figure.figure-media img` (ENV-13) и кадры интерактива (те же классы figure)
                         включает та же декларация — иначе «все фигуры одного размера» ложь.
                         Пропорции не форсируются: `height` только `auto`, `object-fit` не задан (тем
                         более `fill`), `aspect-ratio`/`min-*`/`max-height` нет. Предел высоты при
                         `width: 100%` в Chrome ужимает только высоту (замер: рамка 1403×665 при
                         пропорции файла 466×352) — это растяжение, поэтому он запрещён тем же тестом.
                         Видимость пары light/dark по-прежнему задают правила темы: правило размера не
                         специфичнее `.figure-svg-dark { display: none; }` (иначе в светлой теме
                         показываются оба варианта — дефект, пойманный скриншотами в ENV-13).
  ENV-106  контентный  отношение ширины к высоте отрисованной фигуры совпадает с пропорциями файла
                         (±1%) — исполняемая проверка в браузере; замеры до/после — в отчёте кодера
                         (reports/coder-ENV-27.md). Здесь структурная часть: у картинки фигуры нет
                         свойств, меняющих пропорции заменяемого элемента.

Разбор CSS — без браузера: правила app.css каскадируются на виртуальную картинку каждого вида фигуры
(специфичность, порядок, @media темы и размеров окна) — `computed()`. Каждое @media-условие app.css
обязано быть в KNOWN_MEDIA и переключаться на своём пороге в двух окнах по высоте (700 и 1080 px) —
test_env105_known_media_conditions. Детекторы обязательны: прежний CSS (`max-width: 100%`, ширина не
задана) красный; мутации (фиксированная высота, object-fit: fill, обычные селекторы вместо :where(),
выпавший вид фигуры, неодинаковая ширина, снятый предел высоты, правило ступени невысокого окна,
задевшее фигуру, неизвестное @media-условие) — красные.
"""
import functools
import importlib.util
import re

import pytest

from exec_helpers import ROOT

ENV = ROOT / "env"
CSS = ENV / "css" / "app.css"

# Вид картинки фигуры: (тег, класс figure, класс варианта light/dark в паре).
TARGETS = {
    "png": ("img", "figure", ""),
    "svg-light": ("img", "figure-svg", "figure-svg-light"),
    "svg-dark": ("img", "figure-svg", "figure-svg-dark"),
    "svg-inline": ("svg", "figure-svg", ""),
    "media-light": ("img", "figure-media", "figure-media-light"),
    "media-dark": ("img", "figure-media", "figure-media-dark"),
}
# Состояние страницы: атрибут data-theme на <html> (None — «как в системе») и тёмная ли схема ОС.
STATES = {"light": ("light", False), "dark": ("dark", True), "auto-light": (None, False), "auto-dark": (None, True)}
VISIBLE = {"svg-light": {"light", "auto-light"}, "svg-dark": {"dark", "auto-dark"},
           "media-light": {"light", "auto-light"}, "media-dark": {"dark", "auto-dark"}}

# CSS до ENV-27 (env/css/app.css на 0feb006: строки 133–181 без правки размера).
OLD_CSS = """
img { max-width: 100%; height: auto; border-radius: 6px; }
figure.figure img { display: block; max-width: 100%; height: auto; }
.figure-svg-dark { display: none; }
:root[data-theme="dark"] .figure-svg-light { display: none; }
:root[data-theme="dark"] .figure-svg-dark { display: block; }
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]):not([data-theme="dark"]) .figure-svg-light { display: none; }
  :root:not([data-theme="light"]):not([data-theme="dark"]) .figure-svg-dark { display: block; }
}
figure.figure-media img { display: block; max-width: 100%; height: auto; }
figure.figure-media .figure-media-dark { display: none; }
:root[data-theme="dark"] figure.figure-media .figure-media-light { display: none; }
:root[data-theme="dark"] figure.figure-media .figure-media-dark { display: block; }
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]):not([data-theme="dark"]) figure.figure-media .figure-media-light { display: none; }
  :root:not([data-theme="light"]):not([data-theme="dark"]) figure.figure-media .figure-media-dark { display: block; }
}
"""


def _label(kind):
    tag, fig, variant = TARGETS[kind]
    return f"{kind} (figure.{fig} {tag}{('.' + variant) if variant else ''})"


# ---------------------------------------------------------------- разбор CSS

def _split_top(text, sep):
    """Разрезает текст по разделителю на верхнем уровне скобок."""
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
    """Правила текста: (заголовок, тело, условия @media). @media раскрываются, прочие at-правила пропускаются."""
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
    """[{selectors: [...], decls: {свойство: значение}, media: [условия] | None}] в исходном порядке."""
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


def _complex(selector):
    """Сложный селектор → [(составная часть, комбинатор слева от неё)], слева направо."""
    return _complex_tokens(selector)


@functools.lru_cache(maxsize=None)
def _complex_tokens(selector):
    out, buf, depth, comb = [], "", 0, " "
    for ch in selector:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if depth == 0 and (ch.isspace() or ch in ">+~"):
            if buf:
                out.append((buf, comb))
                buf, comb = "", " "
            if ch in ">+~":
                comb = ch
        else:
            buf += ch
    if buf:
        out.append((buf, comb))
    return tuple(out)


def _simples(compound):
    """Простые селекторы составной части: type/id/class/attr/func/pseudo/pelement."""
    i = 0
    if compound[0] == "*":
        yield ("type", "*")
        i = 1
    elif compound[0].isalpha():
        m = re.match(r"[a-zA-Z][\w-]*", compound)
        yield ("type", m.group().lower())
        i = m.end()
    while i < len(compound):
        ch = compound[i]
        if ch == "#":
            m = re.match(r"#[\w-]+", compound[i:])
            yield ("id", m.group()[1:])
            i += m.end()
        elif ch == ".":
            m = re.match(r"\.[\w-]+", compound[i:])
            yield ("class", m.group()[1:])
            i += m.end()
        elif ch == "[":
            j = compound.index("]", i)
            yield ("attr", compound[i:j + 1])
            i = j + 1
        elif ch == ":":
            m = re.match(r":{1,2}([\w-]+)(\()?", compound[i:])
            if not m:
                raise NotImplementedError(compound)
            name = m.group(1)
            if m.group(2):  # функциональный псевдокласс — аргумент до парной скобки
                depth, j = 1, i + m.end()
                while depth:
                    depth += (compound[j] == "(") - (compound[j] == ")")
                    j += 1
                yield ("func", name, compound[i + m.end():j - 1])
                i = j
            else:
                yield ("pelement" if compound[i:i + 2] == "::" else "pseudo", name)
                i += m.end()
        else:
            raise NotImplementedError(compound)


def _match_compound(compound, el):
    for s in _simples(compound):
        kind = s[0]
        if kind == "type":
            if s[1] != "*" and el["tag"] != s[1]:
                return False
        elif kind == "id":
            if el["id"] != s[1]:
                return False
        elif kind == "class":
            if s[1] not in el["classes"]:
                return False
        elif kind == "attr":
            m = re.match(r'\[\s*([\w-]+)\s*(?:=\s*"([^"]*)"\s*)?\]$', s[1])
            if m.group(2) is None:
                if m.group(1) not in el["attrs"]:
                    return False
            elif el["attrs"].get(m.group(1)) != m.group(2):
                return False
        elif kind == "func":
            alts = [_complex(a.strip()) for a in _split_top(s[2], ",")]
            if s[1] in ("where", "is"):
                if not any(_match_complex(a, el) for a in alts):
                    return False
            elif s[1] == "not":
                if any(_match_complex(a, el) for a in alts):
                    return False
            else:
                raise NotImplementedError(compound)
        elif kind == "pseudo":
            if s[1] != "root":
                raise NotImplementedError(compound)  # состояние (hover, focus) у статичной картинки не проверяем
            if el["tag"] != "html":
                return False
        else:  # псевдоэлемент — не сам элемент
            return False
    return True


def _match_complex(tokens, el):
    (compound, comb), rest = tokens[-1], tokens[:-1]
    if not _match_compound(compound, el):
        return False
    if not rest:
        return True
    if comb == ">":
        return el["parent"] is not None and _match_complex(rest, el["parent"])
    if comb == " ":
        node = el["parent"]
        while node is not None:
            if _match_complex(rest, node):
                return True
            node = node["parent"]
        return False
    raise NotImplementedError(comb)


@functools.lru_cache(maxsize=None)
def specificity(selector):
    """Специфичность (a, b, c): :where() даёт 0, :not()/:is() — максимум по аргументам."""
    return _spec(_complex(selector))


def _spec(tokens):
    out = [0, 0, 0]
    for compound, _ in tokens:
        for s in _simples(compound):
            if s[0] == "id":
                out[0] += 1
            elif s[0] in ("class", "attr", "pseudo"):
                out[1] += 1
            elif s[0] in ("type", "pelement"):
                out[2] += 1
            elif s[0] == "func" and s[1] != "where":
                out = [x + y for x, y in zip(out, max(_spec(_complex(a.strip())) for a in _split_top(s[2], ",")))]
    return tuple(out)


def _element(tag, classes=(), parent=None, attrs=None, el_id=None):
    return {"tag": tag, "classes": set(classes), "attrs": attrs or {}, "parent": parent, "id": el_id}


def _picture(kind, data_theme):
    """Картинка фигуры вида kind на странице чтения: html > body > main.read#app > figure.<fig> > картинка."""
    tag, fig, variant = TARGETS[kind]
    html = _element("html", attrs={} if data_theme is None else {"data-theme": data_theme})
    app = _element("main", ("read", "with-toc"), parent=_element("body", parent=html), el_id="app")
    return _element(tag, (variant,) if variant else (), parent=_element("figure", (fig,), parent=app))


# 1rem в медиа-условиях = 16 px: базовый кегль браузера (в app.css кегль html не переопределён).
# Пороги app.css: узкое окно — 60rem = 960 px (флаг narrow), невысокое (ступень ENV-41) — 53rem = 848 px.
REM_PX = 16
# Высота окна по умолчанию для разбора — высокая: ступень ≤ 848 px не действует, результат прежний.
DEFAULT_WINDOW_HEIGHT = 1080
# Высоты окна, на которых проверяется каскад: ниже и выше ступени ENV-41 (848 px).
WINDOW_HEIGHTS = (700, 1080)

KNOWN_MEDIA = {
    "(prefers-color-scheme: dark)",
    "(max-width: 60rem)",
    "(max-height: 53rem)",  # ENV-41: уплотнение оглавления главной в невысоком окне
    "(prefers-reduced-motion: reduce)",
}


def _limit_px(cond):
    """Порог условия «(max-width: Nrem)» / «(max-height: Nrem)» в px; None — условие не о размере окна."""
    m = re.fullmatch(r"\(max-(?:width|height): (\d+(?:\.\d+)?)rem\)", cond)
    return float(m.group(1)) * REM_PX if m else None


def _media_applies(media, scheme_dark, narrow, window_height=DEFAULT_WINDOW_HEIGHT):
    """Условия @media: prefers-color-scheme — по состоянию страницы, max-width — по флагу narrow
    (ширина окна ≤ 60rem = 960 px), max-height — по высоте окна (истинно, пока window_height ≤ порога:
    53rem = 848 px), prefers-reduced-motion — считается действующим. Условие вне KNOWN_MEDIA — красный;
    условие, которое есть в KNOWN_MEDIA, но не переключается, ловит test_env105_known_media_conditions."""
    if media is None:
        return True
    for cond in " ".join(media).split(" and "):
        cond = re.sub(r"\s+", " ", cond.strip())
        assert cond in KNOWN_MEDIA, f"новое условие @media, разбор не проверен: {cond!r}"
        if cond == "(prefers-color-scheme: dark)" and not scheme_dark:
            return False
        if cond == "(max-width: 60rem)" and not narrow:
            return False
        if cond.startswith("(max-height:") and window_height > _limit_px(cond):
            return False
    return True


def _media_conditions(css):
    return {re.sub(r"\s+", " ", cond.strip()) for rule in parse_css(css) if rule["media"] for cond in rule["media"]}


def media_problems(css):
    """ENV-105: что не так с @media-условиями текста (пусто — каждое известно разбору, лишних записей нет)."""
    conditions = _media_conditions(css)
    return ([f"новое условие @media, разбор не проверен: {cond!r}" for cond in sorted(conditions - KNOWN_MEDIA)]
            + [f"условие в app.css отсутствует — запись разбора мёртвая: {cond!r}"
               for cond in sorted(KNOWN_MEDIA - conditions)])


def computed(css, kind, state="light", narrow=False, window_height=DEFAULT_WINDOW_HEIGHT):
    """Каскад app.css для картинки фигуры: {свойство: значение} по всем применимым правилам."""
    data_theme, scheme_dark = STATES[state]
    el = _picture(kind, data_theme)
    hits, skipped = [], []
    for rule in parse_css(css):
        if not _media_applies(rule["media"], scheme_dark, narrow, window_height):
            continue
        for sel in rule["selectors"]:
            try:
                ok = _match_complex(_complex(sel), el)
            except NotImplementedError:
                if re.search(r"(?:^|[\s>+~])(?:img|svg)(?![\w-])", sel):
                    skipped.append(sel)
                continue
            if ok:
                hits.append((specificity(sel), rule["order"], rule["decls"]))
    assert not skipped, f"{_label(kind)}: непроверяемые селекторы с img/svg: {skipped}"
    out = {}
    for _, _, decls in sorted(hits, key=lambda h: (h[0], h[1])):  # специфичнее и позднее — важнее
        out.update(decls)
    return out


def figure_problems(css):
    """ENV-105: что в CSS ещё мешает «все фигуры одной ширины, пропорции из файла» (пусто — инвариант выполнен)."""
    problems, widths = [], {}
    for kind in TARGETS:
        for state in ("light", "dark"):
            for narrow in (False, True):
                for window_height in WINDOW_HEIGHTS:  # и в невысоком окне: ступень ENV-41 не должна задевать фигуры
                    c = computed(css, kind, state, narrow, window_height)
                    widths.setdefault(kind, set()).add(c.get("width"))
                    if c.get("width") is None:
                        problems.append(f"{_label(kind)}: width не задан — картинка остаётся в натуральном размере figsize")
                    if c.get("height") != "auto":
                        problems.append(f"{_label(kind)}: height: {c.get('height')!r} — пропорции форсируются, нужно auto")
                    if c.get("max-width") not in ("100%", "none"):
                        problems.append(f"{_label(kind)}: max-width: {c.get('max-width')!r} ужимает картинку")
                    if state in VISIBLE.get(kind, STATES) and c.get("display") != "block":
                        problems.append(f"{_label(kind)}: display: {c.get('display')!r}, нужно block")
                    if c.get("margin") != "0 auto":
                        problems.append(f"{_label(kind)}: margin: {c.get('margin')!r}, картинка не центрируется (нужно 0 auto)")
                    for prop in ("object-fit", "aspect-ratio", "min-height", "min-width", "max-height"):
                        if prop in c:
                            problems.append(f"{_label(kind)}: {prop}: {c[prop]!r} — влияет на пропорции")
    if len({frozenset(w) for w in widths.values()}) != 1:
        problems.append(f"ширина не единая: {widths}")
    elif widths["png"] != {"100%"}:
        problems.append(f"ширина не колонка, а {widths['png']!r}")
    for rule in parse_css(css):
        if rule["decls"].get("object-fit") == "fill":
            problems.append(f"object-fit: fill в правиле {rule['selectors']}")
    for name, pair in (("svg", ("svg-light", "svg-dark")), ("media", ("media-light", "media-dark"))):
        for state in STATES:
            shown = [k for k in pair if computed(css, k, state).get("display") != "none"]
            want = [k for k in pair if state in VISIBLE[k]]
            if shown != want:
                both = "видны оба варианта" if len(shown) == 2 else f"виден {shown}"
                problems.append(f"пара {name}: тема {state} — {both}, должен быть виден {want[0]}")
    return problems


# ---------------------------------------------------------------- ENV-105 (структура)

def test_env105_all_figure_images_share_column_width_and_keep_aspect():
    """ENV-105: единая ширина колонки и height: auto у каждого вида фигуры, пропорции не форсируются, пары целы."""
    css = CSS.read_text(encoding="utf-8")
    problems = figure_problems(css)
    assert problems == [], "\n".join(problems)
    for kind in TARGETS:
        c = computed(css, kind)
        assert c["width"] == "100%" and c["height"] == "auto", (_label(kind), c)
    # Явно — формулировка инварианта из бэклога: одно объявление размера адресовано и PNG-карточке
    # (`figure.figure img`), и SVG-фигуре (`figure.figure-svg svg` — и её реальному виду, `img`).
    size_rules = [rule for rule in parse_css(css) if rule["decls"].get("width") == "100%"
                  and rule["decls"].get("height") == "auto"]
    assert len(size_rules) == 1, [r["selectors"] for r in size_rules]
    for kind in TARGETS:
        assert any(_match_complex(_complex(s), _picture(kind, "light")) for s in size_rules[0]["selectors"]), \
            f"{_label(kind)} вне единого правила {size_rules[0]['selectors']}"
    assert media_problems(css) == []


def test_env105_svg_pair_is_inserted_as_img_so_svg_selector_alone_matches_nothing():
    """ENV-105: SVG-фигура приходит <img src=…svg> (render.js) — правило обязано покрывать `figure.figure-svg img`."""
    r = (ENV / "js" / "render.js").read_text(encoding="utf-8")
    assert "createElementNS" not in r and "<svg" not in r
    for token in ("light.className = 'figure-svg-light';", "dark.className = 'figure-svg-dark';"):
        assert token in r, token
    css = CSS.read_text(encoding="utf-8")
    assert any(_match_complex(_complex(s), _picture("svg-light", "light"))
               for rule in parse_css(css) if rule["decls"].get("width") == "100%" for s in rule["selectors"])


def test_env105_bundle_carries_the_same_css(built_site):
    """ENV-105: бандл несёт app.css байт-в-байт — правка доезжает до стенда без ручных шагов."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    assert (built_site.out / "env" / "css" / "app.css").read_bytes() == CSS.read_bytes()


def test_env105_detector_is_red_on_old_css():
    """ENV-105, детектор: прежний CSS (только max-width: 100%) красный ровно по причине дефекта заказчика."""
    problems = figure_problems(OLD_CSS)
    found = "\n".join(problems)
    for kind in TARGETS:
        assert f"{_label(kind)}: width не задан" in found, (kind, problems)
    assert "пара" not in found  # видимость пар и прежде была верной — детектор не приписывает лишнего
    assert figure_problems(CSS.read_text(encoding="utf-8")) == []


UNIFIED_IMG = ":where(figure.figure, figure.figure-svg, figure.figure-media) img,\n"


@pytest.mark.parametrize("old, new, needle", [
    ("  height: auto;\n", "  height: 240px;\n",
     "height: '240px'"),                                     # фиксированная высота плющит
    ("  height: auto;\n", "  height: auto;\n  object-fit: fill;\n",
     "object-fit: fill"),                                    # явное растяжение
    ("  height: auto;\n", "  height: auto;\n  max-height: 70vh;\n",
     "max-height: '70vh'"),                                  # предел высоты: Chrome ужимает только высоту
    (UNIFIED_IMG, "figure.figure img, figure.figure-svg img, figure.figure-media img,\n",
     "пара svg: тема light — видны оба варианта"),            # обычный селектор перебивает скрытие тёмного
    (UNIFIED_IMG, ":where(figure.figure, figure.figure-svg) img,\n",
     f"{_label('media-light')}: width не задан"),             # выпала медиа-пара
    (UNIFIED_IMG + ":where(figure.figure-svg) svg {", UNIFIED_IMG.rstrip(",\n") + " {",
     f"{_label('svg-inline')}: width не задан"),              # выпал встроенный SVG из формулировки ENV-105
    ("@media (max-height: 53rem) {\n", "@media (max-height: 53rem) {\n  figure.figure img { height: 240px; }\n",
     "height: '240px'"),                                     # ступень задела фигуру: видно только при высоте 700
])
def test_env105_mutations_are_red(old, new, needle):
    """ENV-105, мутации: каждое отступление от правила размера ловится детектором."""
    css = CSS.read_text(encoding="utf-8")
    assert old in css, old
    problems = "\n".join(figure_problems(css.replace(old, new, 1)))
    assert needle in problems, problems


def test_env105_uneven_width_is_red():
    """ENV-105, мутация: добавленное правило с иной шириной для одного вида фигуры — «единой ширины» больше нет."""
    css = CSS.read_text(encoding="utf-8") + "\nfigure.figure img { width: 80%; }\n"
    assert "ширина не единая" in "\n".join(figure_problems(css))


def _spec_truth(cond, scheme_dark, narrow, window_height):
    """Эталон @media-условия по спецификации CSS Media Queries: только от того, от чего оно может зависеть.
    Числа — пороги app.css (53rem = 848 px), а не результат разбора."""
    return {
        "(prefers-color-scheme: dark)": scheme_dark,          # схема ОС страницы
        "(max-width: 60rem)": narrow,                          # окно не шире 960 px
        "(max-height: 53rem)": window_height <= 848,           # окно не выше 53rem = 848 px
        "(prefers-reduced-motion: reduce)": True,              # разбор считает действующим всегда
    }[cond]


def test_env105_known_media_conditions():
    """ENV-105: каждое @media-условие app.css известно разбору (в обе стороны: без неизвестных и без мёртвых
    записей), и разбор даёт результат спецификации в двух окнах по высоте — 700 px (ступень ENV-41 действует)
    и 1080 px (нет). Условие, которое лишь записано в KNOWN_MEDIA, но не переключается, — красный."""
    css = CSS.read_text(encoding="utf-8")
    assert media_problems(css) == [], media_problems(css)
    conditions = _media_conditions(css)
    # Пороги — не руками: rem-коэффициент один для ширины и высоты (960 px — порог узкого окна, 848 px — ступени).
    assert (53 * REM_PX, 60 * REM_PX) == (848, 960)
    assert [_limit_px(c) for c in ("(max-height: 53rem)", "(max-width: 60rem)")] == [848, 960]
    for cond in sorted(conditions):
        for scheme_dark in (False, True):
            for narrow in (False, True):
                for height in WINDOW_HEIGHTS:
                    want = _spec_truth(cond, scheme_dark, narrow, height)
                    assert _media_applies([cond], scheme_dark, narrow, height) is want, \
                        (cond, scheme_dark, narrow, height, want)
    # Ступень ENV-41 включительная по порогу: 848 px — ещё невысокое окно, 849 px — уже высокое.
    assert _media_applies(["(max-height: 53rem)"], False, True, 848) is True
    assert _media_applies(["(max-height: 53rem)"], True, False, 849) is False


@pytest.mark.parametrize("unknown", ["(min-height: 10rem)", "(max-height: 54rem)"])
def test_env105_unknown_media_condition_is_red(unknown):
    """ENV-105, детектор: условие вне KNOWN_MEDIA — красный. `(min-height: 10rem)` — незнакомый вид условия,
    `(max-height: 54rem)` — знакомая форма с другим порогом: «форма та же» не значит «порог сверен»."""
    css = CSS.read_text(encoding="utf-8")
    mutant = css.replace("@media (max-height: 53rem) {", f"@media {unknown} {{", 1)
    assert mutant != css and f"@media {unknown} {{" in mutant
    found = "\n".join(media_problems(mutant))
    assert f"новое условие @media, разбор не проверен: {unknown!r}" in found, found
    # Тот же мутант в каскаде: неизвестное условие не молчит (иначе правило считалось бы всегда истинным
    # или всегда ложным) — падает ровно с этой диагностикой, а не с чужой причиной.
    with pytest.raises(AssertionError, match="новое условие @media, разбор не проверен"):
        figure_problems(mutant)


def test_offline_readme_does_not_offer_run_button_in_reading(tmp_path):
    """Бриф, п.6 (сопровождение ENV-26): README офлайн-пакета не зовёт жать ▶ в чтении — там кнопок нет."""
    spec = importlib.util.spec_from_file_location("build_offline_env27", str(ENV / "scripts" / "build_offline.py"))
    bo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bo)
    bo.write_readme(tmp_path / "README.md", version="t", python_version="3.12", platform="win_amd64")
    text = (tmp_path / "README.md").read_text(encoding="utf-8")
    assert "нажмите **\u25b6** на code-ячейке" in text  # ▶ остался служебному окну ведущего
    step = text[text.index("нажмите **\u25b6**") - 60:text.index("нажмите **\u25b6**")]
    assert "в окне ведущего (`presenter.html`)" in step, step
    for stale in ("чтение с живым исполнением", "read.html#l06`) и нажмите", "фигура пересчитывается"):
        assert stale not in text, stale
    assert "кнопок\n   запуска в чтении нет" in text
