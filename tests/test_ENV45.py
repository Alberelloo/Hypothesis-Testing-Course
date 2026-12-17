"""ENV-45: фигуры не растягиваются в огромные квадраты — предел по высоте без искажения пропорций.

Инварианты (бриф ENV-45):
I1. Данные: у каждой фигуры бандла (cell.figures и кадры interact с картинкой) записана пропорция файла
    aspect = ширина/высота; сверяется с самим файлом независимым разбором (PNG IHDR, атрибуты корня SVG).
I2. CSS: карточка figure[data-aspect="tall"] — width: auto и высота не выше 62vh (высота выводится из пропорции,
    не из ширины); карточка без атрибута и figure[data-aspect="wide"] — как в ENV-27 (width: 100%, height: auto).
    Детектор краснеет на CSS без правила ENV-45.
I3. JS: «квадратная или высокая» — aspect < TALL_ASPECT (одна константа в render.js), остальное — «широкая»;
    обе категории в корпусе непустые, обе гистограммы из примера заказчика (л01) — «квадратные».
I4. Headless (без браузера — skip): в окнах 1000×1080 и 1920×950 квадратные фигуры л01, л08, л10 не выше 62vh,
    пропорции всех картинок — в пределах ±1% от файла, широкие — по-прежнему во всю колонку; на широком окне
    предел действительно срабатывает (фигура из примера заказчика упирается в 62vh).

Стенд — helpers test_ENV26 (CDP, stdlib) и виртуальный каскад test_ENV27.
"""
import json
import re
import struct
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CSS = ROOT / "env" / "css" / "app.css"
RENDER = ROOT / "env" / "js" / "render.js"
CAP = "62vh"
VIEWPORTS = [(1000, 1080), (1920, 950)]
SLUGS = ["l01", "l08", "l10"]
CUSTOMER_EXAMPLE = "Gf7CoFW24qyR-2-light"  # вторая одиночная гистограмма л01, «Дискретные и Непрерывные переменные»


# ---- I1. данные -------------------------------------------------------------------------------------
_SVG_ROOT = re.compile(rb"<svg\b([^>]*)>", re.S)
_SVG_LEN = re.compile(rb'\b(width|height)="([\d.]+)([a-z%]*)"')
_UNIT = {"": 1.0, "px": 1.0, "pt": 96 / 72, "pc": 16.0, "in": 96.0, "cm": 96 / 2.54, "mm": 96 / 25.4}


def _file_aspect(path):
    """Пропорция файла независимым разбором (без env/build.py): PNG — IHDR, SVG — width/height корня."""
    head = path.read_bytes()[:65536]
    if head[:8] == b"\x89PNG\r\n\x1a\n":
        w, h = struct.unpack(">II", head[16:24])
        return w / h
    root = _SVG_ROOT.search(head)
    assert root, f"не PNG и не SVG: {path}"
    sizes = {k.decode(): float(v) * _UNIT[u.decode()] for k, v, u in _SVG_LEN.findall(root.group(1))}
    return sizes["width"] / sizes["height"]


def _figure_records(env_dir):
    """(откуда, путь к светлому файлу, aspect из данных) по всем занятиям бандла."""
    for data_path in sorted((env_dir / "data").glob("*.json")):
        data = json.loads(data_path.read_text(encoding="utf-8"))
        for cell in data.get("cells") or []:
            figs = cell.get("figures") or []
            figs = figs if isinstance(figs, list) else [figs]  # у ячейки одна фигура или список (мульти-фигура)
            aspects = cell.get("figure_aspects") or []
            assert len(aspects) == len(figs), (data_path.stem, cell["id"])
            for fig, aspect in zip(figs, aspects):
                assert "aspect" not in fig, "пропорция — ключом ячейки, запись фигуры не меняется (ENV-31)"
                yield f"{data_path.stem}:{cell['id']}:{Path(fig['light']).name}", env_dir / fig["light"], aspect
            for fr in (cell.get("interact") or {}).get("frames") or []:
                files = fr.get("files")
                if not files:
                    continue
                items = files if isinstance(files, list) else [files]
                aspects = fr.get("aspect") if isinstance(files, list) else [fr.get("aspect")]
                assert isinstance(aspects, list) and len(aspects) == len(items), (data_path.stem, cell["id"], fr)
                for item, aspect in zip(items, aspects):
                    yield f"{data_path.stem}:{cell['id']}:{item['light']}", env_dir / item["light"], aspect


def test_env45_data_carries_aspect_of_every_figure(built_site):
    env_dir = built_site.out / "env"
    records = list(_figure_records(env_dir))
    assert len(records) > 300, len(records)  # корпус фигур и кадров — не вырожденный набор
    bad = []
    for where, light, aspect in records:
        if not isinstance(aspect, float) or aspect <= 0 or abs(aspect - _file_aspect(light)) > 1e-3:
            bad.append((where, aspect, _file_aspect(light)))
    assert not bad, bad[:10]


# ---- I2. CSS ----------------------------------------------------------------------------------------
def _tall(aspect="tall"):
    html = {"tag": "html", "classes": set(), "attrs": {"data-theme": "light"}, "parent": None, "id": None}
    app = {"tag": "main", "classes": {"read", "with-toc"}, "attrs": {}, "parent": {"tag": "body", "classes": set(), "attrs": {}, "parent": html, "id": None}, "id": "app"}
    attrs = {} if aspect is None else {"data-aspect": aspect}
    fig = {"tag": "figure", "classes": {"figure-svg"}, "attrs": attrs, "parent": app, "id": None}
    return fig, {"tag": "img", "classes": {"figure-svg-light"}, "attrs": {}, "parent": fig, "id": None}


def _applies(media, narrow):
    """Условия @media правила для фигуры: светлая схема; (max-width: 60rem) — только в узком окне;
    прочие условия к фигуре не относятся (их разбирает test_ENV27)."""
    if not media:
        return True
    for cond in " ".join(media).split(" and "):
        cond = re.sub(r"\s+", " ", cond.strip())
        if cond == "(max-width: 60rem)":
            if not narrow:
                return False
        else:
            return False
    return True


def _cascade(css, el, narrow=False):
    """Каскад app.css на элемент фигуры (карточку или картинку). Без try/except намеренно: селектор, который
    разбор test_ENV27 не может ни применить, ни опровергнуть (hover/focus; положение среди соседей, до которого
    остальная часть совпала — ENV-57a/ENV-62), роняет тест, а не пропускается молча. Доказуемо неприменимые
    (`.read .box > :last-child`: `.box` в цепочке фигуры нет) _match_complex возвращает False."""
    t27 = pytest.importorskip("test_ENV27")
    hits = []
    for rule in t27.parse_css(css):
        if not _applies(rule["media"], narrow):
            continue
        for sel in rule["selectors"]:
            if t27._match_complex(t27._complex(sel), el):
                hits.append((t27.specificity(sel), rule["order"], rule["decls"]))
    out = {}
    for _, _, decls in sorted(hits, key=lambda h: (h[0], h[1])):
        out.update(decls)
    return out


def _tall_problems(css):
    """Что не так с пределом высоты: пусто — инвариант I2 выполнен (и для света, и для тёмной схемы)."""
    problems = []
    for narrow in (False, True):
        fig, img = _tall()
        c_fig, c_img = _cascade(css, fig, narrow), _cascade(css, img, narrow)
        if c_img.get("width") != "auto":
            problems.append(("tall width", c_img.get("width")))
        h = c_img.get("height", "")
        if CAP not in h or "100cqw" not in h or "var(--figure-aspect)" not in h:
            problems.append(("tall height", h))
        if c_img.get("max-height") != CAP:
            problems.append(("tall max-height", c_img.get("max-height")))
        if "object-fit" in c_img or "aspect-ratio" in c_img:
            problems.append(("tall искажение", c_img.get("object-fit")))
        if c_fig.get("container-type") != "inline-size":
            problems.append(("tall container-type", c_fig.get("container-type")))
        for other in (None, "wide"):
            fig, img = _tall(other)
            c_img = _cascade(css, img, narrow)
            if c_img.get("width") != "100%" or c_img.get("height") != "auto" or "max-height" in c_img:
                problems.append((f"width/height без tall ({other})", {k: c_img.get(k) for k in ("width", "height", "max-height")}))
    return problems


def test_env45_css_caps_tall_figures_by_height_and_leaves_the_rest_as_in_env27():
    css = CSS.read_text(encoding="utf-8")
    assert _tall_problems(css) == []


def _without_env45(css):
    """CSS без блока ENV-45 целиком: комментарий и оба правила (`container-type` карточки; ширина/высота/предел
    картинки). Комментарии убраны как в parse_css, границы — по селектору и `var(--figure-aspect)` в объявлении,
    а не по первому `}` после `--figure-aspect`: то встречается и в комментарии блока (ENV-62: прежде вырезались
    только комментарий и container-type, правило размера оставалось — «старый CSS» был не старым)."""
    text = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    start = text.index(':where(figure[data-aspect="tall"])')
    removed = text[start:text.index("}", text.index("var(--figure-aspect)", start)) + 1]
    assert removed.count("}") == 2 and "container-type: inline-size" in removed and "max-height: 62vh" in removed, removed
    return text[:start] + text[start + len(removed):]


def test_env45_detector_is_red_on_old_css():
    """Детектор красный именно по существу ENV-45 (у tall-карточки нет ширины auto, предела и container-type),
    а не из-за постороннего падения разбора (ENV-62) и не только из-за container-type."""
    problems = _tall_problems(_without_env45(CSS.read_text(encoding="utf-8")))
    assert ("tall width", "100%") in problems, problems          # осталась ширина колонки ENV-27
    assert ("tall max-height", None) in problems, problems       # предел снят
    assert ("tall container-type", None) in problems, problems   # контейнер для 100cqw не объявлен
    assert not [p for p in problems if "без tall" in p[0]], problems   # широкие карточки и прежде были верными


# ---- I3. JS -----------------------------------------------------------------------------------------
def _threshold():
    m = re.search(r"^const TALL_ASPECT = ([\d.]+);", RENDER.read_text(encoding="utf-8"), re.M)
    assert m, "в render.js нет константы TALL_ASPECT"
    return float(m.group(1))


def test_env45_js_classifies_by_one_threshold_and_the_customer_example_is_tall(built_site):
    js = RENDER.read_text(encoding="utf-8")
    threshold = _threshold()
    assert re.search(r"aspect < TALL_ASPECT \? 'tall' : 'wide'", js), "класс фигуры должен выводиться из TALL_ASPECT"
    assert js.count("data-aspect") >= 1 and "markFigureByLoad(fig, img)" in js  # без пропорции в данных — по загрузке
    records = list(_figure_records(built_site.out / "env"))
    tall = [where for where, _, a in records if a < threshold]
    wide = [where for where, _, a in records if a >= threshold]
    assert tall and wide, (len(tall), len(wide))
    example = [where for where, _, _ in records if "l01:" in where and "Gf7CoFW24qyR-" in where]
    assert len(example) == 2 and all(w in tall for w in example), (example, threshold)


# ---- I4. headless -----------------------------------------------------------------------------------
MEASURE = r"""(() => Array.from(document.querySelectorAll('figure.figure, figure.figure-svg, figure.figure-media')).map((f) => {
  const img = Array.from(f.querySelectorAll('img')).find((i) => getComputedStyle(i).display !== 'none');
  if (!img) return null;
  const r = img.getBoundingClientRect(), fr = f.getBoundingClientRect(), cs = getComputedStyle(f);
  return { done: img.complete && img.naturalWidth > 0 && r.width > 0, src: img.getAttribute('src').split('/').pop(),
           aspect: f.getAttribute('data-aspect'), ar: parseFloat(f.style.getPropertyValue('--figure-aspect')),
           nw: img.naturalWidth, nh: img.naturalHeight, w: r.width, h: r.height,
           inner: fr.width - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight)
                       - parseFloat(cs.borderLeftWidth) - parseFloat(cs.borderRightWidth), vh: innerHeight };
}))()"""
ALL_LOADED = ("(() => Array.from(document.querySelectorAll('figure img')).every("
              "(i) => getComputedStyle(i).display === 'none' || (i.complete && i.naturalWidth > 0)))()")
OPEN_DETAILS = "document.querySelectorAll('details').forEach((d) => { d.open = true; })"


def _measure(cdp, t26, origin, slug, width, height):
    cdp.call("Page.navigate", {"url": f"{origin}/read.html?theme=light&env45={width}x{height}#{slug}"})
    assert t26._wait(cdp, "document.readyState === 'complete' && document.querySelectorAll('#app .cell').length > 0"), \
        "страница чтения не отрисовалась"
    t26._evaluate(cdp, OPEN_DETAILS)
    assert t26._wait(cdp, ALL_LOADED, 60), "картинки не загрузились"
    return [r for r in t26._evaluate(cdp, MEASURE) if r and r["done"]]


@pytest.mark.parametrize("width,height", VIEWPORTS, ids=[f"{w}x{h}" for w, h in VIEWPORTS])
def test_env45_headless_tall_figures_fit_62vh_wide_keep_full_width(built_site, width, height):
    t26 = pytest.importorskip("test_ENV26")
    env_dir = built_site.out / "env"
    threshold, capped, checked = _threshold(), [], 0
    with t26._static_server(env_dir) as origin, t26._headless() as cdp:
        cdp.call("Emulation.setDeviceMetricsOverride",
                 {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": False})
        for slug in SLUGS:
            for r in _measure(cdp, t26, origin, slug, width, height):
                checked += 1
                dev = abs((r["w"] / r["h"]) / (r["nw"] / r["nh"]) - 1)
                assert dev <= 0.01, (slug, r, dev)  # пропорции — из файла (ENV-106)
                expected = "tall" if r["ar"] < threshold else "wide"
                assert r["aspect"] == expected, (slug, r)
                if r["aspect"] == "tall":
                    assert r["h"] <= 0.62 * height + 1, (slug, r)  # ENV-45: не огромный квадрат
                    if abs(r["h"] - 0.62 * height) <= 1.5:
                        capped.append((slug, r["src"]))
                else:
                    assert abs(r["w"] - r["inner"]) <= 1, (slug, r)  # ENV-105: во всю колонку
    assert checked >= 25, checked
    if width == 1920:
        assert any(CUSTOMER_EXAMPLE in src for _, src in capped), capped  # пример заказчика упирается в предел


def test_env45_headless_dark_theme_keeps_the_cap(built_site):
    t26 = pytest.importorskip("test_ENV26")
    env_dir = built_site.out / "env"
    with t26._static_server(env_dir) as origin, t26._headless() as cdp:
        cdp.call("Emulation.setDeviceMetricsOverride",
                 {"width": 1920, "height": 950, "deviceScaleFactor": 1, "mobile": False})
        cdp.call("Page.navigate", {"url": f"{origin}/read.html?theme=dark&env45=dark#l01"})
        assert t26._wait(cdp, "document.readyState === 'complete' && document.querySelectorAll('#app .cell').length > 0")
        t26._evaluate(cdp, OPEN_DETAILS)
        assert t26._wait(cdp, ALL_LOADED, 60), "картинки не загрузились"
        assert t26._evaluate(cdp, "document.documentElement.getAttribute('data-theme')") == "dark"
        rows = [r for r in t26._evaluate(cdp, MEASURE) if r and r["done"]]
    dark = [r for r in rows if "-dark." in r["src"] and r["aspect"] == "tall"]
    assert dark and all(r["h"] <= 0.62 * 950 + 1 and abs((r["w"] / r["h"]) / (r["nw"] / r["nh"]) - 1) <= 0.01 for r in dark), dark
