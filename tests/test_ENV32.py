"""Тесты ENV-32: главная «Лектория» — боковое оглавление вместо списка блоков и оформление палитрой темы.

Пожелание заказчика (п. 4–5): «на главной тоже маленькое боковое оглавление, чтобы быстрее переключаться,
и уберём список блоков над "Модуль 1"»; «главную сделаем чуть красочнее — визуальное форматирование,
красивое изображение, разделительные блоки; сейчас скучно и бесцветно». Спеки в репозитории нет —
инварианты предложены кодером по брифу ведущего (как ENV-84…98 в ENV-20, ENV-99…101 в ENV-23).

Инварианты:
- ENV-32.1 (index.html, index.js, манифест): на главной один `<nav>` с `aria-label` (id="toc"); скрипт
  заполняет его по `manifest.blocks` — на каждый блок пункт-якорь раздела, на каждое занятие блока пункт;
  в навигации нет кнопок (занятие по-прежнему открывается названием, ENV-84).
- ENV-32.2 (index.html, index.js, app.css): списка блоков над «Модуль 1» (`.module-nav`) больше нет.
- ENV-32.3 (index.html, index.js, app.css, бандл): внешних ресурсов нет — только относительные адреса
  и локальные файлы; CSP не тронута (побайтно проверяет ENV-101).
- ENV-32.4 (index.js): ссылка занятия в оглавлении — тот же адрес, что у названия занятия (`hrefOf`),
  т.е. `read.html#<slug>`; второй раз адрес не собирается (литерал один — инвариант ENV-84).
- ENV-32.5 (index.js): scroll-spy — подписка на scroll с passive, кадр через requestAnimationFrame,
  активный пункт один (`current` + `aria-current="true"`), строка занятия имеет id = slug.
- ENV-32.6 (index.html, index.js, app.css): в узком окне (≤ 60rem, то же условие в JS и CSS) оглавление
  свёрнуто в кнопку-иконку с `aria-expanded`/`aria-controls`/`aria-label`; закрытая панель — `inert`
  (вне фокуса), Esc закрывает; в широком окне колонка sticky, кнопка скрыта; smooth-скролл отключается
  при prefers-reduced-motion.
- ENV-32.7 (app.css): новые цвета заданы во всех трёх блоках палитры, наборы переменных совпадают,
  каждый `var(--…)` определён; контраст текста новой главной ≥ 4.5:1 в светлой и тёмной теме.
- ENV-32.8 (бандл): index.html, js/index.js и css/app.css доезжают до стенда побайтно; в манифесте
  24 занятия, и блоки покрывают их все.
- ENV-32.9 (headless-браузер по стенду test_ENV26, без браузера — skip): в собранной главной
  24 ссылки оглавления = адреса названий, 0 внешних запросов, 0 исключений; активный пункт меняется
  при прокрутке (верх → ни одного, m2/l12/p7 → соответствующий, низ → последний); sticky колонка не
  перекрывает контент; в окне 800 px панель за `inert`, открывается кнопкой, закрывается Esc.

Детекторы обязательны: на прежней главной (a7ab517, вставлена ниже как OLD_INDEX_HTML / OLD_INDEX_JS)
красные ENV-32.1, 32.2, 32.4, 32.5, 32.6; на прежней палитре — ENV-32.7; на внешнем адресе — ENV-32.3.
"""
import re

import pytest

from exec_helpers import ROOT

ENV = ROOT / "env"
INDEX_HTML = ENV / "index.html"
INDEX_JS = ENV / "js" / "index.js"
APP_CSS = ENV / "css" / "app.css"

# Прежняя главная — дословно a7ab517: список блоков над «Модуль 1», оглавления нет.
OLD_INDEX_HTML = """<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self'; connect-src 'self' ws://127.0.0.1:* http://127.0.0.1:*; object-src 'none'; base-uri 'none'">
<title>Лекторий</title>
<link rel="stylesheet" href="css/app.css">
<link rel="stylesheet" href="vendor/katex/katex.min.css">
</head>
<body>
<button type="button" class="theme-toggle" id="btn-theme" aria-label="Тема"></button>
<main class="toc-page" id="app"></main>
<script src="vendor/markdown-it/markdown-it.min.js"></script>
<script src="vendor/katex/katex.min.js"></script>
<script type="module" src="js/index.js"></script>
</body>
</html>
"""

# Прежний скрипт главной — дословно a7ab517: env/js/index.js, строки 53–64 (список блоков).
OLD_INDEX_JS = """  // Якорная навигация по модулям.
  const nav = document.createElement('nav');
  nav.className = 'module-nav';
  nav.setAttribute('aria-label', 'Модули');
  for (const block of blocks) {
    if (!block.id) continue;
    const a = document.createElement('a');
    a.href = '#' + block.id.toLowerCase();
    a.textContent = block.short || block.title || '';
    nav.appendChild(a);
  }
  root.appendChild(nav);
"""

NARROW = "(max-width: 60rem)"

# Что должно быть в скрипте главной, чтобы оглавление и scroll-spy работили (ENV-32.1, 32.4–32.6).
HOME_VARS = ("--accent", "--accent-soft", "--accent-2", "--accent-2-soft", "--hero-1", "--hero-2",
             "--text", "--muted", "--bg", "--bg-soft", "--panel", "--border", "--shadow", "--radius")
JS_MARKERS = (
    ("const navEl = document.getElementById('toc');", "ENV-32.1", "скрипт не обращается к nav#toc"),
    ("head.className = 'toc-l0';", "ENV-32.1", "нет пункта-якоря модуля"),
    ("head.href = '#' + block.id.toLowerCase();", "ENV-32.1", "пункт модуля не ведёт на раздел"),
    ("a.className = 'toc-l1';", "ENV-32.1", "нет пункта занятия"),
    ("a.setAttribute('data-slug', slug);", "ENV-32.1", "у пункта занятия нет data-slug"),
    ("hrefOf[l.slug] = title.getAttribute('href');", "ENV-32.4", "адрес названия занятия не запомнен"),
    ("a.href = hrefOf[slug];", "ENV-32.4", "пункт оглавления берёт не адрес названия занятия"),
    ("item.id = l.slug;", "ENV-32.5", "у строки занятия нет id = slug"),
    ("window.addEventListener('scroll', onScroll, { passive: true });", "ENV-32.5", "нет подписки на scroll (passive)"),
    ("requestAnimationFrame(", "ENV-32.5", "обработка прокрутки не throttled через rAF"),
    ("item.link.classList.toggle('current', on);", "ENV-32.5", "активный пункт не получает класс current"),
    ("item.link.setAttribute('aria-current', 'true');", "ENV-32.5", "активный пункт не получает aria-current"),
    ("item.link.removeAttribute('aria-current');", "ENV-32.5", "прочие пункты не снимают aria-current"),
    ("const NARROW = '%s';" % NARROW, "ENV-32.6", "условие узкого окна в JS расходится с CSS"),
    ("btnToc.setAttribute('aria-expanded', String(open));", "ENV-32.6", "кнопка не обновляет aria-expanded"),
    ("navEl.inert = narrow.matches && !open;", "ENV-32.6", "закрытая панель не исключена из фокуса"),
    ("ev.key === 'Escape'", "ENV-32.6", "Esc не закрывает панель"),
    ("backdrop.addEventListener('click'", "ENV-32.6", "клик мимо панели не закрывает её"),
)

# Пары «цвет текста — подложка» новой главной и где они встречаются.
CONTRAST_PAIRS = (
    ("text", "bg", "пункты оглавления, заголовки"),
    ("text", "accent-soft", "активный пункт оглавления, бейдж шага лекции"),
    ("muted", "bg", "номера в оглавлении, метаданные, описание занятия"),
    ("muted", "accent-soft", "номер в активном пункте оглавления"),
    ("accent-2", "bg", "номер модуля в оглавлении, надзаголовок «Модуль N»"),
    ("text", "accent-2-soft", "бейдж шага практики"),
    ("text", "hero-1", "заголовок шапки (левый край градиента)"),
    ("text", "hero-2", "заголовок шапки (правая часть градиента)"),
    ("muted", "hero-1", "подзаголовок на градиенте"),
    ("muted", "hero-2", "подзаголовок на градиенте"),
)


def _read(path):
    return path.read_text(encoding="utf-8")


def _rule_bodies(css, selector):
    """Тела правил `selector { … }` (селектор — целиком слева от `{`)."""
    return re.findall(re.escape(selector) + r"\s*\{([^}]*)\}", css)


def _media_bodies(css, condition):
    """Тела всех блоков `@media (condition) { … }` с учётом вложенных фигурных скобок."""
    out, pos = [], 0
    while True:
        i = css.find("@media %s" % condition, pos)
        if i < 0:
            return out
        j = css.find("{", i)
        depth = 1
        pos = j + 1
        while depth and pos < len(css):
            depth += (css[pos] == "{") - (css[pos] == "}")
            pos += 1
        out.append(css[j + 1:pos - 1])


def external_problems(name, text):
    """ENV-32.3: внешние ресурцы в HTML/CSS/JS."""
    out = []
    if re.search(r"""\b(?:src|href|poster|srcset|action)\s*=\s*["'](?:https?:)?//""", text):
        out.append(f"ENV-32.3: {name}: атрибут с внешним адресом")
    if re.search(r"@import\b|url\(\s*['\"]?(?:https?:)?//", text, re.I):
        out.append(f"ENV-32.3: {name}: внешний @import/url()")
    if name.endswith(".js") and re.search(r"https?://", text):
        out.append(f"ENV-32.3: {name}: абсолютный адрес в скрипте")
    return out


def index_problems(html, js, css):
    """ENV-32.1–32.7 по исходникам: список проблем (пусто — инварианты выполнены)."""
    out = []

    # ENV-32.1: один <nav> с aria-label; ENV-32.4: без кнопок.
    navs = re.findall(r"<nav\b[^>]*>", html)
    if len(navs) != 1:
        out.append(f"ENV-32.1: в index.html должен быть один <nav>, найдено {len(navs)}")
    else:
        if 'id="toc"' not in navs[0]:
            out.append("ENV-32.1: у <nav> нет id=\"toc\"")
        if not re.search(r'aria-label="[^"]+"', navs[0]):
            out.append("ENV-32.1: у <nav> нет aria-label")
        inner = re.search(r"<nav\b[^>]*>(.*?)</nav>", html, re.S)
        if inner and "<button" in inner.group(1):
            out.append("ENV-32.4: внутри оглавления есть кнопка")
    for token, code, why in JS_MARKERS:
        if token not in js:
            out.append(f"{code}: {why}")
    if js.count("'read.html#'") != 1:
        out.append("ENV-32.4: литерал 'read.html#' должен встречаться один раз (адрес собирает название занятия)")
    # ENV-32.4: ссылка оглавления — тот же атрибут, что у названия занятия (относительный read.html#<slug>).
    if "a.href = hrefOf[slug];" in js and "title.getAttribute('href')" not in js:
        out.append("ENV-32.4: оглавление получает абсолютный адрес вместо атрибута названия занятия")
    if "createElement('button')" in js:
        out.append("ENV-32.4: скрипт главной создаёт кнопку")

    # ENV-32.2: списка блоков больше нет ни в разметке, ни в скрипте, ни в стилях.
    for name, text in (("index.html", html), ("index.js", js), ("app.css", css)):
        if "module-nav" in text:
            out.append(f"ENV-32.2: {name}: остался список блоков .module-nav")

    # ENV-32.3: внешних ресурсов нет.
    for name, text in (("index.html", html), ("index.js", js), ("app.css", css)):
        out.extend(external_problems(name, text))

    # ENV-32.6: кнопка-иконка, sticky колонка в широком окне, панель — в узком, reduced-motion.
    btn = re.search(r'<button\b[^>]*\bid="btn-toc"[^>]*>', html)
    for attr in ('aria-expanded="false"', 'aria-controls="toc"'):
        if not btn or attr not in btn.group(0):
            out.append(f"ENV-32.6: у #btn-toc нет {attr}")
    if not btn or not re.search(r'aria-label="[^"]+"', btn.group(0)):
        out.append("ENV-32.6: у #btn-toc нет aria-label")
    wide = _rule_bodies(css, ".toc-sidebar.home-nav")
    if not any("position: sticky" in b for b in wide):
        out.append("ENV-32.6: в широком окне оглавление главной не sticky")
    toggle = _rule_bodies(css, ".home-nav-toggle")
    if not toggle or not any("display: none" in b for b in toggle):
        out.append("ENV-32.6: в широком окне кнопка оглавления не скрыта")
    narrow = "".join(_media_bodies(css, NARROW))
    if ".toc-sidebar.home-nav" not in narrow or "translateX(-100%)" not in narrow:
        out.append("ENV-32.6: в узком окне оглавление главной не уходит за экран")
    if not any("display: inline-flex" in b for b in _rule_bodies(narrow, ".home-nav-toggle")):
        out.append("ENV-32.6: в узком окне кнопка оглавления не показана")
    calm = "".join(_media_bodies(css, "(prefers-reduced-motion: reduce)"))
    if "scroll-behavior: auto" not in calm or "scroll-behavior: smooth" not in css:
        out.append("ENV-32.6: плавный скролл не отключается при prefers-reduced-motion")

    # ENV-32.7: палитра.
    out.extend(palette_problems(css))
    return out


def _vars(text):
    return dict(re.findall(r"(--[a-z0-9-]+)\s*:\s*(#[0-9a-fA-F]{6})", text))


def palettes(css):
    """Переменные трёх блоков палитры: светлая, тёмная, «как в системе» (тёмная)."""
    def block(start, end):
        i = css.index(start)
        return css[i:css.index(end, i)]
    return {
        "light": _vars(block(':root[data-theme="light"] {', "color-scheme: light;")),
        "dark": _vars(block(':root[data-theme="dark"] {', "color-scheme: dark;")),
        "system": _vars(block("@media (prefers-color-scheme: dark)", "color-scheme: dark;")),
    }


def _luminance(hex_color):
    rgb = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(fg, bg):
    a, b = _luminance(fg), _luminance(bg)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


def palette_problems(css):
    """ENV-32.7: одинаковые наборы переменных, все var(--…) определены, контраст ≥ 4.5:1."""
    out = []
    pal = palettes(css)
    names = {theme: set(v) for theme, v in pal.items()}
    if names["light"] != names["dark"] or names["dark"] != names["system"]:
        out.append(f"ENV-32.7: наборы переменных палитры расходятся: "
                   f"{sorted(names['light'] ^ names['dark'])} / {sorted(names['dark'] ^ names['system'])}")
    # Переменные, на которых собрана новая главная, должны быть заданы (палитра — по всем трём блокам выше).
    defined = set(re.findall(r"(--[a-z0-9-]+)\s*:", css))
    missing = [v for v in HOME_VARS if v not in defined]
    if missing:
        out.append(f"ENV-32.7: переменные главной используются, но не заданы: {missing}")
    for new in ("--accent-2", "--accent-2-soft", "--hero-1", "--hero-2"):
        if new not in names["light"]:
            out.append(f"ENV-32.7: в палитре нет {new}")
    for theme in ("light", "dark"):
        for fg, bg, where in CONTRAST_PAIRS:
            if fg in pal[theme] and bg in pal[theme]:
                ratio = contrast(pal[theme][fg], pal[theme][bg])
                if ratio < 4.5:
                    out.append(f"ENV-32.7: {theme}: контраст {fg} на {bg} {ratio:.2f}:1 < 4.5 ({where})")
    return out


# ---------------------------------------------------------------- структурные инварианты

def test_env32_index_sources_pass_detectors():
    """ENV-32.1–32.7 по исходникам главной."""
    problems = index_problems(_read(INDEX_HTML), _read(INDEX_JS), _read(APP_CSS))
    print("[ENV-32] проблемы исходников:", problems or "нет")
    assert not problems


def test_env32_detector_is_red_on_old_index():
    """Детекторы 32.1, 32.2, 32.4, 32.5, 32.6 красны на прежней главной, 32.7 — на прежней палитре,
    32.3 — на внешнем адресе."""
    old_css = _read(APP_CSS)
    for new in ("--accent-2", "--accent-2-soft", "--hero-1", "--hero-2"):
        old_css = re.sub(r"\n\s*%s:\s*#[0-9a-fA-F]{6};" % re.escape(new), "", old_css)
    codes = {p.split(":")[0] for p in index_problems(OLD_INDEX_HTML, OLD_INDEX_JS, old_css)}
    assert {"ENV-32.1", "ENV-32.2", "ENV-32.4", "ENV-32.5", "ENV-32.6", "ENV-32.7"} <= codes, codes
    external = external_problems("index.html", OLD_INDEX_HTML.replace("css/app.css", "https://cdn.example/a.css"))
    assert external and external[0].startswith("ENV-32.3"), external


def test_env32_bundle_carries_index_sources(built_site):
    """ENV-32.3, ENV-32.8: правки главной доезжают до стенда побайтно; внешних ресурсов нет;
    в манифесте 24 занятия, блоки покрывают их все."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    bundle = built_site.out / "env"
    from test_L01_03 import _versioning_problems
    for src, dst in ((INDEX_HTML, "index.html"), (INDEX_JS, "js/index.js"), (APP_CSS, "css/app.css")):
        assert _versioning_problems(
            dst, (bundle / dst).read_text(encoding="utf-8"), src.read_text(encoding="utf-8")) == [], \
            f"бандл отличается от исходника: {dst}"
    for name in ("index.html", "js/index.js", "css/app.css"):
        assert not external_problems(name, (bundle / name).read_text(encoding="utf-8"))
    manifest = __import__("json").loads((bundle / "manifest.json").read_text(encoding="utf-8"))
    slugs = {lesson["slug"] for lesson in manifest["lessons"]}
    in_blocks = [slug for block in manifest["blocks"] for slug in block["slugs"]]
    assert len(slugs) == 24 and set(in_blocks) == slugs and len(in_blocks) == 24, (len(slugs), in_blocks)


# ---------------------------------------------------------------- headless-браузер (стенд test_ENV26)

NAV_FACTS = r"""(() => {
  const nav = document.querySelector('nav#toc');
  const titles = {};
  for (const a of document.querySelectorAll('main a.lesson-title')) titles[a.closest('li').id] = a.getAttribute('href');
  return {
    navs: document.querySelectorAll('nav').length,
    moduleNav: !!document.querySelector('nav.module-nav'),
    label: nav ? nav.getAttribute('aria-label') : null,
    modules: nav.querySelectorAll('a.toc-l0').length,
    moduleHrefs: Array.from(nav.querySelectorAll('a.toc-l0')).map((a) => a.getAttribute('href')),
    links: Array.from(nav.querySelectorAll('a[data-slug]')).map((a) => [a.getAttribute('data-slug'), a.getAttribute('href')]),
    buttons: nav.querySelectorAll('button').length,
    titles,
    rows: document.querySelectorAll('li.lesson-row').length,
    art: !!document.querySelector('svg.home-art') && document.querySelectorAll('svg.home-art path[d^="M"]').length >= 3,
    dividers: document.querySelectorAll('hr.module-divider').length,
    hero: !!document.querySelector('.home-hero'),
  };
})()"""

ACTIVE = r"""Array.from(document.querySelectorAll('nav#toc a[aria-current="true"]'))
  .map((a) => a.getAttribute('data-slug') || a.getAttribute('href'))"""

WIDE_LAYOUT = r"""(() => { const nav = document.querySelector('nav#toc'), main = document.querySelector('main');
  const cs = getComputedStyle(nav), n = nav.getBoundingClientRect(), m = main.getBoundingClientRect();
  return { position: cs.position, toggle: getComputedStyle(document.getElementById('btn-toc')).display,
           navRight: Math.round(n.right), mainLeft: Math.round(m.left), inert: nav.hasAttribute('inert'),
           hScroll: document.documentElement.scrollWidth > window.innerWidth }; })()"""

NARROW_STATE = r"""(() => { const nav = document.querySelector('nav#toc'), btn = document.getElementById('btn-toc');
  const link = nav.querySelector('a');
  if (link) link.focus();
  return { inert: nav.hasAttribute('inert'), expanded: btn.getAttribute('aria-expanded'),
           toggle: getComputedStyle(btn).display, transform: getComputedStyle(nav).transform,
           focusInNav: !!link && document.activeElement === link,
           hScroll: document.documentElement.scrollWidth > window.innerWidth }; })()"""


def test_env32_headless_index_sidebar_spy_and_drawer(built_site):
    """ENV-32.9: собранная главная в headless-браузере (CDP, стенд test_ENV26)."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    t26 = pytest.importorskip("test_ENV26")
    env_dir = built_site.out / "env"
    manifest = __import__("json").loads((env_dir / "manifest.json").read_text(encoding="utf-8"))
    expected = [(lesson["slug"], "read.html#" + lesson["slug"])
                for block in manifest["blocks"] for slug in block["slugs"]
                for lesson in manifest["lessons"] if lesson["slug"] == slug]
    # Первый урок каждого модуля: когда раздел прокручен к верху, он уже в кадре.
    first_in_module = {block["id"].lower(): block["slugs"][0] for block in manifest["blocks"]}

    with t26._static_server(env_dir) as origin, t26._headless() as cdp:
        cdp.call("Page.navigate", {"url": f"{origin}/index.html?theme=light"})
        assert t26._wait(cdp, "document.readyState === 'complete' && document.querySelectorAll('nav#toc a[data-slug]').length > 0")
        t26._settle(cdp, seconds=0.5)
        facts = t26._evaluate(cdp, NAV_FACTS)

        # оглавление: один <nav> с подписью, список блоков ушёл, пункт на каждое занятие — с адресом названия
        assert facts["navs"] == 1 and facts["label"] and not facts["moduleNav"] and facts["buttons"] == 0, facts
        assert facts["modules"] == len(manifest["blocks"]) == 7, facts["modules"]
        assert facts["moduleHrefs"] == ["#" + block["id"].lower() for block in manifest["blocks"]], facts["moduleHrefs"]
        assert facts["links"] == [list(pair) for pair in expected] and facts["rows"] == 24, facts["links"]
        assert all(facts["titles"][slug] == href for slug, href in expected), facts["titles"]
        assert facts["hero"] and facts["art"] and facts["dividers"] == 6, facts

        # внешних запросов и исключений нет
        assert not cdp.exceptions(), cdp.exceptions()
        external = [u for u in cdp.urls() if not u.startswith(origin)]
        assert external == [], external
        # favicon.ico браузер запрашивает сам у любой страницы без <link rel="icon"> (4 страницы бандла) —
        # не ресурс главной и не запрос к сети; прочие сбои загрузки недопустимы.
        failures = [f for f in cdp.http_failures() if not f[1].endswith("/favicon.ico")]
        assert not failures, failures

        # scroll-spy: активный пункт меняется при прокрутке, активен ровно один
        assert t26._evaluate(cdp, ACTIVE) == [], "в начале страницы активных пунктов быть не должно"
        for target, expected_active in (("m2", ("#m2", first_in_module["m2"])), ("l12", ("l12",)), ("p7", ("p7",))):
            t26._evaluate(cdp, "document.getElementById('%s').scrollIntoView({ behavior: 'instant', block: 'start' }); 0" % target)
            t26._settle(cdp, seconds=0.3)
            current = t26._evaluate(cdp, ACTIVE)
            assert len(current) == 1 and current[0] in expected_active, (target, current)
        t26._evaluate(cdp, "window.scrollTo(0, document.documentElement.scrollHeight); 0")
        t26._settle(cdp, seconds=0.3)
        assert t26._evaluate(cdp, ACTIVE) == ["p7"], "внизу страницы активен последний пункт"

        # широкое окно: sticky колонка слева от контента, кнопка скрыта, панель не inert
        wide = t26._evaluate(cdp, WIDE_LAYOUT)
        assert wide["position"] == "sticky" and wide["toggle"] == "none" and not wide["inert"], wide
        assert wide["navRight"] <= wide["mainLeft"] and not wide["hScroll"], wide

        # узкое окно (800 px): панель за inert и вне фокуса, открывается кнопкой, закрывается Esc
        cdp.call("Emulation.setDeviceMetricsOverride",
                 {"width": 800, "height": 900, "deviceScaleFactor": 1, "mobile": False})
        t26._settle(cdp, seconds=0.4)
        closed = t26._evaluate(cdp, NARROW_STATE)
        assert closed["inert"] and closed["expanded"] == "false" and closed["toggle"] != "none", closed
        assert not closed["focusInNav"] and not closed["hScroll"], closed
        t26._evaluate(cdp, "document.getElementById('btn-toc').click(); 0")
        t26._settle(cdp, seconds=0.5)
        opened = t26._evaluate(cdp, NARROW_STATE)
        assert not opened["inert"] and opened["expanded"] == "true" and opened["transform"] == "none", opened
        assert opened["focusInNav"], "в открытой панели ссылки должны получать фокус"
        t26._evaluate(cdp, "document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true })); 0")
        t26._settle(cdp, seconds=0.5)
        assert t26._evaluate(cdp, NARROW_STATE) == {**closed, "focusInNav": False}, "Esc не закрыл панель"
