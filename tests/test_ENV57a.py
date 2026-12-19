"""Тесты ENV-57a: боксы и типографика материалов лекций (specs/ENV-57.md §2.1, §2.2).

Правило. Ноутбуки не меняются: на рендере (env/js/render.js, applyBoxes после renderMathInElement) абзац,
начинающийся с `<strong>Слово</strong>` из словаря BOX_TYPES (якорь — до «.», «:», «(» или конца, без учёта
регистра, номер после слова — необязателен), становится `<aside class="box" data-box="тип"><p class="box-label">Слово
</p>…</aside>` (область — абзац + подряд идущие ul/ol/blockquote/pre/table/.katex-display; абзац, заголовок, hr,
details, figure закрывают); blockquote с такой вводной — бокс целиком; <details> с типовой подписью получает
data-box; абзац из одного <strong> без словарной вводной → p.subhead (в оглавление не попадает, ENV-40).
Стили — только под .read (env/css/app.css): рамка/фон — color-mix цвета семьи к --border/--bg, подпись --text.

Инварианты:
  ENV-175   test_env175_dictionary_and_detector_source — словарь == таблице §2.1; applyBoxes вызывается после
            renderMathInElement в renderMarkdown; DOM-форма бокса/подписи/p.subhead/data-box задана исходником;
            test_env175_detector_is_red — мутации исходника красят детектор;
            test_env175_boxes_js_unit — unit applyBoxes/boxType в браузере на синтетике: каждый тип (definition
            в корпусе — 0), область с продолжителями и закрытие абзацем/заголовком/details, явная форма (цитата),
            details с типовой подписью, псевдозаголовки, вводная без тела;
            test_env175_boxes_dom_matches_sources — 24 занятия (с раскрытыми скрытыми решениями): счёт боксов
            по типам == независимому пересчёту по data/*.json (значит, ложных срабатываний нет: пересчёт видит
            только абзацы, начинающиеся со <strong>словарного слова</strong>); цитата l07 «Главный тезис» → бокс;
            заголовки/.practice-solution/details боксами не стали; пустых боксов нет; текст бокса виден (≥ 4.5:1).
  ENV-175.1 test_env175_1_css_boxes_and_contrast — CSS по спеке (рамка 40 %, фон 12 % — ENV-66, было 32/7: фоны семей были неразличимы;
            --text 700 0.95em, штрих --box-c 1.6em×3px; семьи key/example/practice/warn/muted (карта «тип → семья» ENV-66, по назначению); --box-* по одному разу в :root
            ссылками; литералов цвета вне блоков тем нет; сводки .markdown — var(--text), фокус 2px --accent);
            контрасты light/dark/system для пяти семей: текст и подпись ≥ 4.5:1 к фону бокса, рамка ≥ 1.5:1,
            штрих и контур фокуса ≥ 3:1;
            test_env175_1_detector_is_red — мутации CSS красят детектор.
  ENV-175.2 test_env175_2_spacing_dom — headless: списки padding-left 1.6em, li+li 0.3em, вложенный список
            ≥ 1.2em, blockquote 3px var(--border)/var(--bg-soft), hr 1px var(--border), p.subhead 1.2em/0.3em 650;
            p.subhead не в оглавлении (ENV-40); бокс не шире колонки (1400/390 px); ENV-51 и ENV-57b целы.
  ENV-175.3 test_env175_3_no_false_positives_js — <strong> словарного слова не в начале абзаца, «Ответы»,
            «Примерный», пункт списка — боксами не становятся (unit); на корпусе — равенство пересчёту (ENV-175).
  ENV-175.4 test_env175_4_details_typed_dom — details с типовой подписью → data-box, прочие без; счёт ==
            пересчёту по источникам (лекции; практики раскрыты).
"""
import json
import re
from collections import Counter

import pytest

from exec_helpers import ROOT

SLUGS = [f"l{n:02d}" for n in range(1, 18)] + [f"p{n}" for n in range(1, 8)]
ENV = ROOT / "env"
DATA = ROOT / "site_build" / "env" / "data"

# Словарь §2.1 (тип → якорные слова); порядок типов внутри типа не важен (матч точный по нормализованному ключу).
SPEC_DICT = {
    "definition": {"определение"},
    "theorem": {"теорема", "лемма", "утверждение", "следствие"},
    "takeaway": {"итог", "итог шага", "главный тезис", "большая идея", "вывод", "резюме"},
    "example": {"пример", "примеры", "ситуация N", "кейс", "анти-пример"},
    "exercise": {"попробуйте сами", "упражнение", "задание N"},
    "question": {"вопрос", "вопрос N", "ключевой вопрос"},
    "walkthrough": {"разбор", "что показывает вывод", "что получилось", "как читать"},
    "warning": {"важно", "внимание", "осторожно", "ловушка N", "типичная ошибка", "частая ошибка"},
    "remark": {"замечание", "справка", "пояснение", "нюанс", "подробнее"},
    "solution": {"ответ", "решение", "эталон"},
}
FAMILIES = {  # ENV-66: семья цвета по назначению (remark/solution — нейтральная, умолчание .read .box)
    "key": ("definition", "theorem", "takeaway", "walkthrough"),  # знать и понимать: итог, «что показывает вывод»
    "example": ("example",),
    "practice": ("exercise", "question"),  # попробуйте сами / проверьте себя
    "warn": ("warning",),
    "muted": ("remark", "solution"),
}


# ---------------------------------------------------------------- словарь из исходника и пересчёт по данным

def parse_box_types(render_js):
    """BOX_TYPES из env/js/render.js → {тип: {якорные слова}} (читается из файла, не импортируется)."""
    m = re.search(r"export const BOX_TYPES = \[(.*?)\n\];", render_js, flags=re.S)
    assert m, "в render.js нет export const BOX_TYPES = […]"
    out = {}
    for row in re.findall(r"\[\s*'([\w-]+)'((?:\s*,\s*'[^']+')+)\s*\]", m.group(1)):
        out[row[0]] = {w.strip()[1:-1] for w in row[1].split(",") if w.strip()}
    return out


def python_box_type(text, dictionary):
    """Тот же ключ, что boxType в render.js: до «.», «:», «(», номер-хвост отбрасывается, нижний регистр."""
    key = re.sub(r"\s+\d+$", "", re.split(r"[.:(]", text, maxsplit=1)[0].strip().lower())
    for typ, words in dictionary.items():
        if key in {re.sub(r" N$", "", w) for w in words}:
            return typ
    return None


LEAD_RE = re.compile(r"^\s*(?:>\s*)*\*\*\s*([^*]+?)\s*\*\*")


def _shown_cells(slug):
    data = json.loads((DATA / f"{slug}.json").read_text(encoding="utf-8"))
    return [c for c in data["cells"] if c.get("role") not in ("notes", "skip") and c["type"] == "markdown"]  # read.js


def source_boxes(slug, dictionary):
    """Независимый пересчёт боксов по data/<slug>.json: блок-абзац (в т.ч. первая строка цитаты), начинающийся
    со <strong>словарного слова</strong> → Counter типов."""
    out = Counter()
    for cell in _shown_cells(slug):
        for block in re.split(r"\n\s*\n", cell.get("source") or ""):
            m = LEAD_RE.match(block.strip())
            if m and python_box_type(m.group(1), dictionary):
                out[python_box_type(m.group(1), dictionary)] += 1
    return out


def source_typed_details(slug, dictionary):
    """details с типовой подписью (Counter типов) и без — по источнику; подпись — без тегов, ключ как boxType."""
    typed, untyped = Counter(), 0
    for cell in _shown_cells(slug):
        for sm in re.findall(r"<summary>(.*?)</summary>", cell.get("source") or "", flags=re.S):
            typ = python_box_type(re.sub(r"<[^>]+>", "", sm), dictionary)
            typed[typ] += 1 if typ else 0
            untyped += 0 if typ else 1
    return typed, untyped


# ---------------------------------------------------------------- детектор исходников (ENV-175, 175.1, 175.2)

def _rules(css):
    """[(селектор, {свойство: значение})] без комментариев; правила из @media несут суффикс « @media …»."""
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


def _decl(rules, selector, prop):
    return next((d[prop] for s, d in rules if s == selector and prop in d), None)


def _fn_body(src, name):
    body = src[src.index(f"export function {name}("):]
    return body[:body.index("\n}\n")]


def source_problems(render_js, css):
    """Нарушения ENV-175/175.1/175.2 в исходниках (пусто — всё выполнено)."""
    out = []
    dic = parse_box_types(render_js)
    if dic != SPEC_DICT:
        out.append(f"ENV-175: BOX_TYPES ≠ словарю §2.1: {dic}")
    md = _fn_body(render_js, "renderMarkdown")
    if "applyBoxes(node)" not in md or md.index("applyBoxes(node)") < md.index("renderMathInElement(node)"):
        out.append("ENV-175: applyBoxes не вызывается в renderMarkdown после renderMathInElement")
    section = render_js[render_js.index("export const BOX_TYPES"):render_js.index("export function renderMarkdown(")]
    for needle, why in (("className = 'box'", "aside без класса box"),
                        ("'box-label'", "нет p.box-label"),
                        ("dataset.box = lead.type", "тип не пишется в data-box"),
                        ("classList.add('subhead')", "псевдозаголовок не помечается p.subhead"),
                        ("createElement('aside')", "бокс не aside"),
                        ("dataset.box = type", "details с типовой подписью не получает data-box"),
                        ("const type = boxType(label);", "словарь не используется"),
                        (".replace(/ N$/, '') === key", "нормализация номера «N» в словаре"),
                        (".replace(/\\s+\\d+$/, '')", "нормализация номера во вводной")):
        if needle not in section:
            out.append(f"ENV-175: {why} — в разделе боксов render.js нет `{needle}`")
    code = re.sub(r"//[^\n]*", "", section)
    if re.search(r"createElement\('h[1-6]'\)|innerHTML\s*=|\.heading\b|practice-solution", code):
        out.append("ENV-175: раздел боксов создаёт заголовки/лезет в разметку или в .practice-solution")

    rules = _rules(css)
    box = next((d for s, d in rules if s == ".read .box"), None)
    if not box:
        out.append("ENV-175.1: нет правила .read .box")
    else:
        want = {"border": "1px solid color-mix(in srgb, var(--box-c) 40%, var(--border))",
                "background": "color-mix(in srgb, var(--box-c) 12%, var(--bg))",
                "border-radius": "8px", "padding": "0.7em 0.95em", "margin": "0.9em 0"}
        for k, v in want.items():
            if box.get(k) != v:
                out.append(f"ENV-175.1: .read .box {k} = {box.get(k)!r}, ожидалось {v!r}")
    if _decl(rules, ".read :is(.box, details[data-box])", "--box-c") != "var(--box-muted)":
        out.append("ENV-175.1: умолчание --box-c: var(--box-muted) нужно и боксам, и details[data-box] (remark/solution)")
    lab = next((d for s, d in rules if s == ".read .box-label"), None)
    if not lab or lab.get("color") != "var(--text)" or lab.get("font-weight") != "700" or lab.get("font-size") != "0.95em":
        out.append(f"ENV-175.1: .read .box-label не по спеке (--text, 700, 0.95em): {lab}")
    before = next((d for s, d in rules if s.endswith("::before") and ".box-label" in s and "summary" in s), None)
    if not before or before.get("background") != "var(--box-c)" or before.get("width") != "1.6em" or before.get("height") != "3px":
        out.append(f"ENV-175.1: штрих подписи/сводки не --box-c 1.6em×3px: {before}")
    for fam, types in FAMILIES.items():
        for typ in types:
            found = [s for s, d in rules if ".read" in s and f'[data-box="{typ}"]' in s and ".box" in s and "details" in s]
            if fam != "muted" and not any(d.get("--box-c") == f"var(--box-{fam})" for s, d in rules if s in found):
                out.append(f"ENV-175.1: тип {typ} не получает семью --box-{fam} (.box и details[data-box])")
    for var, ref in (("--box-key", "--accent"), ("--box-example", "--accent-2"), ("--box-practice", "--green"),
                     ("--box-warn", "--stderr"), ("--box-muted", "--muted")):
        where = [s for s, d in rules if var in d]
        if where != [":root"] or _decl(rules, ":root", var) != f"var({ref})" or len(re.findall(rf"{re.escape(var)}\s*:", css)) != 1:
            out.append(f"ENV-175.1: {var} должен быть объявлен один раз в :root как var({ref}): {where}")
    summ = next((d for s, d in rules if s == ".read .markdown summary"), None)
    if not summ or summ.get("color") != "var(--text)":
        out.append(f"ENV-175.1: сводки .markdown не --text: {summ}")
    if not any(s.endswith("summary:focus-visible") and ".read" in s and d.get("outline") == "2px solid var(--accent)"
               for s, d in rules):
        out.append("ENV-175.1: нет видимого контура фокуса сводки в чтении (2px --accent)")
    for sel, prop, val in ((".read .markdown ul, .read .markdown ol", "padding-left", "1.6em"),
                           (".read .markdown ul, .read .markdown ol", "margin", "0.5em 0"),
                           (".read .markdown li + li", "margin-top", "0.3em"),
                           (".read .markdown li::marker", "color", "var(--muted)"),
                           (".read .markdown li > ul, .read .markdown li > ol", "margin", "0.3em 0"),
                           (".read .markdown blockquote", "border-left", "3px solid var(--border)"),
                           (".read .markdown blockquote", "background", "var(--bg-soft)"),
                           (".read .markdown blockquote", "margin", "0.8em 0"),
                           (".read .markdown hr", "border-top", "1px solid var(--border)"),
                           (".read .markdown hr", "margin", "1.6em 0"),
                           (".read .markdown p.subhead", "margin", "1.2em 0 0.3em"),
                           (".read .markdown p.subhead", "font-weight", "650")):
        if _decl(rules, sel, prop) != val:
            out.append(f"ENV-175.2: `{sel} {{ {prop}: … }}` = {_decl(rules, sel, prop)!r}, ожидалось {val!r}")
    if _decl(rules, "aside.box", "margin") != "1em 0" or _decl(rules, ".slide aside.box", "margin") != _decl(rules, ".slide p", "margin"):
        out.append("ENV-175: aside.box вне чтения не нейтрален (margin как у p)")
    for s, d in rules:  # стили боксов/типографики — только под .read (кроме нейтрального aside.box)
        if ("box" in s or "subhead" in s) and not s.startswith(".read") and s not in ("aside.box", ".slide aside.box"):
            out.append(f"ENV-175: правило `{s}` вне .read — стили боксов только для чтения")
    if "/* ENV-57a" in css:  # литералы цвета — только в блоках тем; в разделе ENV-57a их нет
        section = css[css.index("/* ENV-57a"):]
        section = section[:section.index("/* ---- ведущий")] if "/* ---- ведущий" in section else section
        if re.search(r"#[0-9a-fA-F]{3,8}\b|rgba?\(|hsl\(", re.sub(r"/\*.*?\*/", "", section, flags=re.S)):
            out.append("ENV-175.1: в разделе ENV-57a app.css есть литерал цвета вне блока темы")
    else:
        out.append("ENV-175.1: нет раздела ENV-57a в app.css")
    return out


# ---------------------------------------------------------------- контрасты (ENV-175.1)

def _theme_blocks(css):
    """Действующие палитры light/dark/system: {--имя: значение}. Корневые блоки без темы каскадом действуют во всех
    темах (там --box-*), тематические блоки их дополняют — как в браузере."""
    body = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    part_rx = r':root(?:\[data-theme="(?:light|dark)"\]|:not\(\[data-theme="(?:light|dark)"\]\))*'
    base, themes = {}, {}
    for m in re.finditer(r"(:root[^{]*)\{([^{}]*)\}", body):
        s = m.group(1).strip()
        if not all(re.fullmatch(part_rx, part.strip()) for part in s.split(",")):
            continue
        decls = dict(re.findall(r"(--[\w-]+)\s*:\s*([^;]+);", m.group(2)))
        if s == ":root":
            # VIS-09b: темо-независимые токены слайда не считаются переменными тем/боксов
            base.update({k: v for k, v in decls.items() if not k.startswith("--slide-")})
        else:
            key = "dark" if s == ':root[data-theme="dark"]' else ("system" if ":not(" in s else "light")
            themes.setdefault(key, {}).update(decls)
    assert set(themes) == {"light", "dark", "system"} and len(base) == len(FAMILIES), (list(themes), len(base))
    return {k: base | v for k, v in themes.items()}


def _rgb(value, palette=None, depth=0):
    """'#rrggbb' | 'var(--имя)' | 'color(srgb r g b)' | 'rgb(r, g, b)' → (r, g, b)."""
    v = (value or "").strip()
    m = re.fullmatch(r"var\(\s*(--[\w-]+)\s*\)", v)
    if m and depth < 12:
        return _rgb(palette.get(m.group(1)), palette, depth + 1)
    m = re.fullmatch(r"#([0-9a-fA-F]{6})", v)
    if m:
        h = m.group(1)
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    m = re.fullmatch(r"(?:color\(srgb ([\d.]+) ([\d.]+) ([\d.]+)\)|rgb\((\d+), (\d+), (\d+)\))", v)
    if m:
        nums = m.groups()
        return tuple(round(float(x) * 255) if i < 3 else int(x) for i, x in enumerate(nums[:3] if nums[0] else nums[3:]))
    return None


def _mix(a, pa, b):
    """color-mix(in srgb, a pa%, b): Chrome смешивает каналы sRGB как есть (сверено с вычисленным цветом рамки)."""
    return tuple(round(pa * x + (1 - pa) * y) for x, y in zip(a, b))


def _luminance(rgb):
    def ch(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(x) for x in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = _luminance(a), _luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def box_mix(css):
    """Доли color-mix рамки и фона бокса — из .read .box (не из головы)."""
    rule = next(d for s, d in _rules(css) if s == ".read .box")
    b = re.fullmatch(r"1px solid color-mix\(in srgb, var\(--box-c\) (\d+)%, var\(--border\)\)", rule["border"])
    g = re.fullmatch(r"color-mix\(in srgb, var\(--box-c\) (\d+)%, var\(--bg\)\)", rule["background"])
    assert b and g, (rule["border"], rule["background"])
    return int(b.group(1)) / 100, int(g.group(1)) / 100


def contrast_problems(css):
    """Контрасты ENV-175.1 в light/dark/system для пяти семей (пусто — всё выполнено)."""
    out = []
    pa_border, pa_bg = box_mix(css)
    for theme, pal in _theme_blocks(css).items():
        for fam in FAMILIES:
            c = _rgb(pal.get(f"--box-{fam}"), pal)
            if c is None:
                out.append(f"ENV-175.1: {theme}: --box-{fam} не разрешается в цвет ({pal.get(f'--box-{fam}')!r})")
                continue
            bg = _mix(c, pa_bg, _rgb(pal["--bg"], pal))
            border = _mix(c, pa_border, _rgb(pal["--border"], pal))
            for name, a, b, need in (("текст", _rgb(pal["--text"], pal), bg, 4.5), ("рамка", border, bg, 1.5),
                                     ("штрих", c, bg, 3.0), ("фокус", _rgb(pal["--accent"], pal), _rgb(pal["--panel"], pal), 3.0)):
                k = contrast(a, b)
                if k < need:
                    out.append(f"ENV-175.1: {theme}/{fam}: контраст {name} {k:.2f}:1 < {need}:1")
    return out


# ---------------------------------------------------------------- стенд

LOAD_MODULE = "import('./js/render.js').then((m) => { window.__env57a = m; })"

UNIT_JS = r"""
(() => {
  const m = window.__env57a;
  const md = (t) => { const d = document.createElement('div'); m.renderMarkdown(d, t, {}); return d.querySelector('.markdown'); };
  const shape = (root) => Array.from(root.children).map((c) => c.tagName.toLowerCase() + (c.className && String(c.className).split(' ')[0] !== 'markdown' ? '.' + String(c.className).split(' ')[0] : '') + (c.dataset && c.dataset.box ? '[' + c.dataset.box + ']' : ''));
  const out = {};
  const cases = {
    definition: '**Определение.** Доверительный интервал — это …',
    theorem: '**Теорема (контроль FWER замкнутой процедурой).** Замкнутая процедура …',
    takeaway: '**Итог шага:** график передаёт уровень …',
    example: '**Пример 1. Три интерфейса корзины**',
    exercise: '**Попробуйте сами.** Измените …',
    question: '**Вопрос.** Почему именно uplift …?',
    walkthrough: '**Что показывает вывод.** Тест Хеллера …',
    warning: '**Ловушка 2:** путать B с n',
    remark: '**Замечание**\n\nМетод прост, но консервативен.',
    solution: '**Решение: блок в текущем виде не раскатываем.** По правилу …',
  };
  out.types = {};
  for (const [k, src] of Object.entries(cases)) {
    const b = md(src).querySelector(':scope > aside.box');
    out.types[k] = b ? [b.dataset.box, b.querySelector(':scope > .box-label').textContent, b.textContent.replace(b.querySelector('.box-label').textContent, '').trim()] : null;
  }
  // область: продолжители входят; обычный абзац, заголовок, hr и details закрывают
  const scope = md('**Типичная ошибка:** путать.\n\n* пункт 1\n* пункт 2\n\n$$\nx^2\n$$\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n> цитата\n\n```python\nx = 1\n```\n\nОбычный абзац.\n\n## Заголовок\n\n---\n\n**Важно:** текст\n\n<details><summary>Ответ</summary>\n\n**Ловушка 1:** внутри\n\n</details>\n\nпосле details');
  out.scope = shape(scope);
  out.scopeInner = shape(scope.querySelector('aside.box'));
  const imp = scope.querySelectorAll('aside.box')[1];
  out.important = { inner: shape(imp), next: imp.nextElementSibling.tagName.toLowerCase() };
  // явная форма: цитата с вводной → бокс целиком (2 абзаца); цитата без словарной вводной остаётся цитатой
  const bq = md('> **Главный тезис.** Проблема низкой мощности …\n\n> Второй абзац цитаты.');
  out.bqTyped = shape(bq) + '|' + (bq.querySelector('aside.box') ? bq.querySelector('aside.box').querySelectorAll(':scope > p').length : 0);
  out.bqPlain = shape(md('> **Курс:** Дизайн и анализ экспериментов · **Тип:** семинар')).join();
  // details: типовая подпись → data-box, прочие без; внутри details абзац с вводной — бокс
  const det = md('<details><summary><b>Ответ</b> (нажмите, чтобы раскрыть)</summary>\n\n**Типичная ошибка:** путать.\n\n</details>\n\n<details><summary>Эталон письменного вывода (раскройте)</summary>\n\nx\n\n</details>');
  out.details = Array.from(det.querySelectorAll(':scope > details')).map((d) => (d.dataset.box || '-') + ':' + d.querySelector(':scope > summary').textContent.slice(0, 6));
  out.detailsInnerBox = !!det.querySelector('details[data-box="solution"] aside.box[data-box="warning"]');
  // псевдозаголовки: один <strong> (хвост «:»/«.» вне strong допустим); не бокс, без id
  const sub = md('**План занятия**\n\n**Основные методы**:\n\n**Курс:** Дизайн и анализ экспериментов · **Тип:** семинар\n\n**1. Sample Ratio Mismatch (SRM)**');
  out.subheads = Array.from(sub.querySelectorAll(':scope > p.subhead')).map((p) => p.textContent + (p.id ? '#' : ''));
  out.subheadsRest = shape(sub).filter((s) => s !== 'p.subhead');
  // ложные срабатывания
  const fp = md('Сравните **ответ** с эталоном.\n\n**Ответы:** три варианта.\n\n**Примерный** план.\n\n* **Пример.** пункт списка не абзац');
  out.falsePositives = fp.querySelectorAll('aside.box').length + fp.querySelectorAll('p.subhead').length;
  // вводная без тела, следующее — заголовок: подзаголовок, не пустой бокс; вводная + продолжитель — бокс
  out.leadOnly = (() => { const r = md('**Пример**\n\n## Заголовок'); return r.querySelectorAll('aside.box').length + 'b/' + r.querySelectorAll('p.subhead').length + 's'; })();
  out.leadCont = (() => { const r = md('**Примеры:**\n\n* a\n* b'); return r.querySelectorAll('aside.box').length + 'b/' + r.querySelectorAll('ul > li').length + 'li'; })();
  out.boxType = ['Попробуйте сами', 'попробуйте сами', 'Ловушка 2', 'Ситуация 1', 'вопрос 3', 'Вопрос', 'итог шага', 'Итого', 'Шаг 1', 'Ответ (нажмите, чтобы раскрыть)', 'примерный']
    .map((s) => s + '=' + m.boxType(s));
  out.boxTypesOrder = m.BOX_TYPES.map((r) => r[0]);
  return out;
})()
"""

OPEN_SOLUTIONS = "(() => { for (const d of document.querySelectorAll('#app details.practice-solution, #app details.solution')) d.open = true; return true; })()"

DOM_FACTS = r"""
(() => {
  const q = (s) => Array.from(document.querySelectorAll(s));
  const px = (s) => Math.round(parseFloat(s) * 1000) / 1000;
  const types = {};
  const cells = new Set();
  for (const b of q('#app aside.box')) {
    types[b.dataset.box] = (types[b.dataset.box] || 0) + 1;
    const c = b.closest('[data-cell]');
    if (c) cells.add(c.getAttribute('data-cell'));
  }
  const det = q('#app .markdown details');
  const typed = {};
  for (const d of det) if (d.dataset.box) typed[d.dataset.box] = (typed[d.dataset.box] || 0) + 1;
  const sub = q('#app p.subhead');
  const subCells = new Set(sub.map((p) => p.closest('[data-cell]') && p.closest('[data-cell]').getAttribute('data-cell')));
  const tocOk = q('#toc a[href^="#"]').every((a) => { const t = document.querySelector(a.getAttribute('href')); return t && (t.matches('.cell, details.solution') || /^H[1-6]$/.test(t.tagName)); });  // ENV-40: цели — ячейки/заголовки, не p.subhead
  const b = q('#app aside.box')[0];
  let box = null;
  if (b) {
    const cs = getComputedStyle(b), label = b.querySelector(':scope > .box-label'), lab = getComputedStyle(label), be = getComputedStyle(label, '::before');
    box = { type: b.dataset.box, border: cs.borderTopColor, borderWidth: cs.borderTopWidth, bg: cs.backgroundColor, radius: cs.borderTopLeftRadius,
            padding: cs.paddingTop + ' ' + cs.paddingLeft, margin: cs.marginTop + ' ' + cs.marginBottom,
            labelColor: lab.color, labelWeight: lab.fontWeight, labelSize: lab.fontSize, beforeBg: be.backgroundColor, beforeW: be.width, beforeH: be.height,
            textColor: label.nextElementSibling ? getComputedStyle(label.nextElementSibling).color : null,
            w: b.getBoundingClientRect().width, h: b.getBoundingClientRect().height };
  }
  const sum = q('#app .markdown details > summary')[0];
  let summary = null;
  if (sum) {
    const before = getComputedStyle(sum, '::before');
    sum.focus();
    const cs = getComputedStyle(sum);
    summary = { color: cs.color, outline: cs.outlineStyle + ' ' + cs.outlineWidth + ' ' + cs.outlineColor, beforeBg: before.backgroundColor,
                typed: sum.parentElement.dataset.box || null };
    sum.blur();
  }
  const ul = q('#app .markdown > ul')[0], li = q('#app .markdown ul > li')[0];
  const nested = q('#app .markdown li > ul, #app .markdown li > ol')[0];
  const bq = q('#app .markdown blockquote')[0], hr = q('#app .markdown hr')[0];
  const cs = (e, p) => getComputedStyle(e)[p];
  const h2 = q('#app .markdown h2')[0];
  return {
    boxes: q('#app aside.box').length, cells: cells.size, types, det: det.length, typed,
    subheads: sub.length, subCells: subCells.size, subheadIds: sub.filter((p) => p.id).length, tocN: q('#toc a').length, tocOk,
    inHead: q('#app :is(h1,h2,h3,h4,h5,h6) aside.box').length, solIsBox: q('#app details.practice-solution.box, #app details.practice-solution > .box-label').length,
    inLi: q('#app li > aside.box').length, empty: q('#app aside.box').filter((b) => !b.querySelector(':scope > .box-label') || !b.querySelector(':scope > .box-label').nextElementSibling).length,
    leadLeft: q('#app aside.box > .box-label + * strong:first-child').filter((s) => /^[А-ЯЁ][а-яё]+[.:]/.test(s.textContent)).length,
    box, summary,
    lists: ul ? { padding: cs(ul, 'paddingLeft'), liMargin: li && li.nextElementSibling ? cs(li.nextElementSibling, 'marginTop') : null } : null,
    nestedIndent: nested ? nested.getBoundingClientRect().left - nested.parentElement.parentElement.getBoundingClientRect().left : null,
    subhead: sub[0] ? { margin: cs(sub[0], 'marginTop') + ' ' + cs(sub[0], 'marginBottom'), weight: cs(sub[0], 'fontWeight') } : null,
    bq: bq ? [cs(bq, 'borderLeftWidth'), cs(bq, 'borderLeftStyle'), cs(bq, 'borderLeftColor'), cs(bq, 'backgroundColor'), cs(bq, 'marginTop'), cs(bq, 'paddingLeft')] : null,
    hr: hr ? [cs(hr, 'borderTopWidth'), cs(hr, 'borderTopStyle'), cs(hr, 'borderTopColor'), cs(hr, 'marginTop')] : null,
    hScroll: document.documentElement.scrollWidth > innerWidth, view: innerWidth,
    cellMargin: cs(q('#app .cell')[0], 'margin'), progress: !!document.querySelector('#app .read-progress'),
    bar: h2 ? getComputedStyle(h2, '::before').display + ' ' + getComputedStyle(h2, '::before').height : null,
    codeDetails: q('#app details.code-block').length, codeOpen: q('#app details.code-block[open]').length,
    theme: document.documentElement.dataset.theme, fonts: px(getComputedStyle(document.querySelector('#app .markdown')).fontSize),
  };
})()
"""


def _open(t26, cdp, origin, slug, theme, width=1400):
    cdp.call("Emulation.setDeviceMetricsOverride", {"width": width, "height": 900, "deviceScaleFactor": 1, "mobile": False})
    # смена только #hash не перезагружает страницу, а read.js читает slug один раз — отдельный query за показ
    cdp.call("Page.navigate", {"url": f"{origin}/read.html?theme={theme}&env57a={slug}#{slug}"})
    assert t26._wait(cdp, "document.readyState === 'complete' && document.querySelectorAll('#app .cell').length > 0"
                          " && !!document.querySelector('#app .read-progress')"
                          f" && performance.getEntriesByType('resource').some((e) => e.name.endsWith('/data/{slug}.json'))"), f"чтение {slug} не отрисовалось"
    t26._evaluate(cdp, OPEN_SOLUTIONS)
    t26._settle(cdp, seconds=0.3)
    for kind in ("keyDown", "keyUp"):  # клавиатурная модальность: после Tab программный фокус даёт :focus-visible
        cdp.call("Input.dispatchKeyEvent", {"type": kind, "key": "Tab", "code": "Tab", "windowsVirtualKeyCode": 9})


@pytest.fixture
def browser():
    t26 = pytest.importorskip("test_ENV26")
    with t26._headless() as cdp:
        yield cdp


def _site(built_site):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    return pytest.importorskip("test_ENV26")


# ---------------------------------------------------------------- ENV-175: исходник и детекторы

def test_env175_dictionary_and_detector_source():
    render_js = (ENV / "js" / "render.js").read_text(encoding="utf-8")
    css = (ENV / "css" / "app.css").read_text(encoding="utf-8")
    assert source_problems(render_js, css) == []
    assert parse_box_types(render_js) == SPEC_DICT
    assert list(parse_box_types(render_js)) == list(SPEC_DICT)  # порядок приоритета §2.1


MUTATIONS_JS = [
    ("['warning', 'важно', 'внимание', 'осторожно', 'ловушка N', 'типичная ошибка', 'частая ошибка'],", "['warning', 'важно'],", "ENV-175: BOX_TYPES"),
    ("  applyBoxes(node);\n", "", "ENV-175: applyBoxes"),
    ("label.className = 'box-label';", "label.className = 'box-lbl';", "ENV-175: нет p.box-label"),
    ("aside.dataset.box = lead.type;", "aside.dataset.kind = lead.type;", "ENV-175: тип не пишется"),
    ("if (container === root && isSubhead(el)) el.classList.add('subhead');", "", "ENV-175: псевдозаголовок"),
    ("    if (type) det.dataset.box = type;\n", "", "ENV-175: details с типовой"),
    ("const type = boxType(label);", "const type = null;", "ENV-175: словарь не используется"),
    ("w.replace(/ N$/, '') === key", "w === key", "ENV-175: нормализация номера «N»"),
    (".replace(/\\s+\\d+$/, '');", ";", "ENV-175: нормализация номера во вводной"),
]
MUTATIONS_CSS = [
    (".read .box-label { margin: 0 0 0.45em; color: var(--text);", ".read .box-label { margin: 0 0 0.45em; color: var(--accent);", "ENV-175.1: .read .box-label"),
    ("  --box-key: var(--accent);\n", "", "ENV-175.1: --box-key"),
    ("var(--box-c) 40%, var(--border)", "var(--box-c) 12%, var(--border)", "ENV-175.1: .read .box border"),
    (".read .markdown summary { color: var(--text); }", ".read .markdown summary { color: var(--accent); }", "ENV-175.1: сводки"),
    (".read details > summary:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }", "", "ENV-175.1: нет видимого контура"),
    (".read .markdown ul, .read .markdown ol { margin: 0.5em 0; padding-left: 1.6em; }", ".read .markdown ul, .read .markdown ol { margin: 0.5em 0; padding-left: 0.8em; }", "ENV-175.2"),
    (".read .markdown hr { border: 0; border-top: 1px solid var(--border);", ".read .markdown hr { border: 0; border-top: 1px solid #e3e6ea;", "ENV-175.1: в разделе ENV-57a"),
    (".slide aside.box { margin: 0.35em 0; }", ".slide aside.box { margin: 2em 0; }", "ENV-175: aside.box вне чтения"),
    (".read :is(.box, details[data-box]) { --box-c: var(--box-muted); }", "", "ENV-175.1: умолчание --box-c"),
    ('[data-box="walkthrough"]) { --box-c: var(--box-key); }', '[data-box="walkthrough-x"]) { --box-c: var(--box-key); }', "ENV-175.1: тип walkthrough"),
]


@pytest.mark.parametrize("old,new,expect", MUTATIONS_JS)
def test_env175_detector_is_red(old, new, expect):
    render_js = (ENV / "js" / "render.js").read_text(encoding="utf-8")
    css = (ENV / "css" / "app.css").read_text(encoding="utf-8")
    assert old in render_js, f"мутация не применима: {old!r}"
    problems = source_problems(render_js.replace(old, new, 1), css)
    assert any(p.startswith(expect) for p in problems), (expect, problems)


@pytest.mark.parametrize("old,new,expect", MUTATIONS_CSS)
def test_env175_1_detector_is_red(old, new, expect):
    render_js = (ENV / "js" / "render.js").read_text(encoding="utf-8")
    css = (ENV / "css" / "app.css").read_text(encoding="utf-8")
    assert old in css, f"мутация не применима: {old!r}"
    problems = source_problems(render_js, css.replace(old, new, 1))
    assert any(p.startswith(expect) for p in problems), (expect, problems)


# ---------------------------------------------------------------- ENV-175.1: CSS и контрасты

def test_env175_1_css_boxes_and_contrast():
    css = (ENV / "css" / "app.css").read_text(encoding="utf-8")
    render_js = (ENV / "js" / "render.js").read_text(encoding="utf-8")
    assert source_problems(render_js, css) == []
    assert box_mix(css) == (0.40, 0.12)
    probs = contrast_problems(css)
    assert probs == [], probs
    for theme, pal in _theme_blocks(css).items():  # ссылки --box-* разрешаются в каждой теме к цвету палитры
        for fam, ref in (("key", "--accent"), ("example", "--accent-2"), ("practice", "--green"), ("warn", "--stderr"), ("muted", "--muted")):
            if f"--box-{fam}" in pal:
                assert pal[f"--box-{fam}"] == f"var({ref})", (theme, fam)
            assert _rgb(pal.get(ref), pal) is not None, (theme, ref)
    # мутация: слабее рамка/фон или литерал вместо ссылки — детектор красный
    weak = css.replace("var(--box-c) 40%, var(--border)", "var(--box-c) 4%, var(--border)", 1)
    assert contrast_problems(weak), "контраст рамки 4 % должен быть ниже 1.5:1"
    lit = css.replace("  --box-key: var(--accent);\n", "  --box-key: #3b6fd4;\n", 1)
    assert any(p.startswith("ENV-175.1: --box-key") for p in source_problems(render_js, lit))


# ---------------------------------------------------------------- ENV-175/175.3: unit в браузере

def test_env175_boxes_js_unit(browser, built_site):
    t26 = _site(built_site)
    with t26._static_server(built_site.out / "env") as origin:
        _open(t26, browser, origin, "l01", "light")
        t26._evaluate(browser, LOAD_MODULE)
        assert t26._wait(browser, "!!window.__env57a && typeof window.__env57a.renderMarkdown === 'function'", 20)
        out = t26._evaluate(browser, UNIT_JS)
    assert out["boxTypesOrder"] == list(SPEC_DICT), out["boxTypesOrder"]
    assert out["boxType"] == ["Попробуйте сами=exercise", "попробуйте сами=exercise", "Ловушка 2=warning", "Ситуация 1=example",
                              "вопрос 3=question", "Вопрос=question", "итог шага=takeaway", "Итого=null", "Шаг 1=null",
                              "Ответ (нажмите, чтобы раскрыть)=solution", "примерный=null"], out["boxType"]
    t = out["types"]
    for typ, got in t.items():
        assert got and got[0] == typ, (typ, got)
    assert t["definition"][1:] == ["Определение", "Доверительный интервал — это …"]
    assert t["theorem"][1] == "Теорема" and t["theorem"][2].startswith("(контроль FWER замкнутой процедурой). Замкнутая")
    assert t["example"][1:] == ["Пример 1", "Три интерфейса корзины"]
    assert t["warning"][1:] == ["Ловушка 2", "путать B с n"]
    assert t["remark"][1:] == ["Замечание", "Метод прост, но консервативен."]
    assert t["solution"][1] == "Решение" and "блок в текущем виде не раскатываем." in t["solution"][2]
    assert t["exercise"][1] == "Попробуйте сами" and t["question"][1] == "Вопрос" and t["takeaway"][1] == "Итог шага"
    assert t["walkthrough"][1] == "Что показывает вывод"
    # область: абзац + ul + формула + таблица + цитата + код внутри; абзац закрывает; заголовок/hr/details не внутри бокса
    assert out["scope"] == ["aside.box[warning]", "p", "h2", "hr", "aside.box[warning]", "details[solution]", "p"], out["scope"]
    assert out["scopeInner"] == ["p.box-label", "p", "ul", "span.katex-display", "table", "blockquote", "pre"], out["scopeInner"]
    assert out["important"] == {"inner": ["p.box-label", "p"], "next": "details"}, out["important"]
    assert out["bqTyped"] == "aside.box[takeaway],blockquote|2" and out["bqPlain"] == "blockquote", out
    assert [d.split(":")[0] for d in out["details"]] == ["solution", "-"] and out["details"][0].startswith("solution:Ответ"), out["details"]
    assert out["detailsInnerBox"], "абзац с вводной внутри details не стал боксом"
    assert out["subheads"] == ["План занятия", "Основные методы:", "1. Sample Ratio Mismatch (SRM)"], out["subheads"]
    assert out["subheadsRest"] == ["p"], out["subheadsRest"]  # «Курс … · Тип …» — обычный абзац
    assert out["falsePositives"] == 0 and out["leadOnly"] == "0b/1s" and out["leadCont"] == "1b/2li", out


# ---------------------------------------------------------------- ENV-175/175.3/175.4: корпус

def test_env175_boxes_dom_matches_sources(browser, built_site):
    """Светлая тема, 24 занятия (скрытые решения раскрыты): боксы по типам == пересчёту по источникам; ENV-175.4 —
    details по типам == пересчёту; ENV-175.3 — заголовки/списки/.practice-solution боксами не стали, пустых нет."""
    t26 = _site(built_site)
    dic = parse_box_types((ENV / "js" / "render.js").read_text(encoding="utf-8"))
    with t26._static_server(built_site.out / "env") as origin:
        subheads_total = 0
        for slug in SLUGS:
            _open(t26, browser, origin, slug, "light")
            r = t26._evaluate(browser, DOM_FACTS)
            want = source_boxes(slug, dic)
            assert Counter(r["types"]) == want, (slug, dict(r["types"]), dict(want))
            assert r["boxes"] == sum(want.values()) and r["cells"] >= (1 if want else 0), (slug, r["boxes"])
            assert (r["inHead"], r["inLi"], r["solIsBox"], r["empty"], r["leadLeft"]) == (0, 0, 0, 0, 0), (slug, r)
            assert r["subheadIds"] == 0 and r["tocOk"] and r["tocN"] > 0, (slug, r["subheads"], r["tocN"])  # p.subhead без id → вне ENV-40
            subheads_total += r["subheads"]
            want_typed, want_untyped = source_typed_details(slug, dic)
            assert Counter(r["typed"]) == want_typed and r["det"] == sum(want_typed.values()) + want_untyped, (slug, r["typed"], dict(want_typed))
            b = r["box"]
            if not want:
                assert b is None, (slug, b)
                continue
            assert b and b["w"] > 0 and b["h"] > 0, slug
            assert (b["borderWidth"], b["radius"], b["padding"]) == ("1px", "8px", "11.76px 15.96px") and b["margin"] in ("15.12px 0px", "15.12px 15.12px"), b  # 0.9em; 0 — схлопнутая рамка ячейки
            assert b["labelWeight"] == "700" and b["labelSize"] == "15.96px" and b["beforeW"].startswith("25.5") and b["beforeH"] == "3px", b
            assert b["labelColor"] == b["textColor"] == "rgb(26, 29, 33)", b
            bg = _rgb(b["bg"])
            assert contrast((26, 29, 33), bg) >= 4.5 and contrast(_rgb(b["beforeBg"]), bg) >= 3.0, (slug, b["bg"], b["beforeBg"])
            assert _rgb(b["border"]) and contrast(_rgb(b["border"]), bg) >= 1.5, (slug, b["border"], b["bg"])
            assert r["theme"] == "light"
            if r["summary"]:
                assert r["summary"]["outline"] == "solid 2px rgb(59, 111, 212)" and r["summary"]["color"] == "rgb(26, 29, 33)", r["summary"]
                if r["summary"]["typed"]:
                    assert r["summary"]["beforeBg"].startswith("rgb("), r["summary"]  # штрих семьи — не прозрачный
    assert sum(sum(source_boxes(s, dic).values()) for s in SLUGS) >= 120 and subheads_total >= 200


@pytest.mark.parametrize("theme", ["dark"])
def test_env175_boxes_dom_dark(browser, built_site, theme):
    """Тёмная тема: те же боксы (л01, л07, л08, л10, П2, П6), подпись --text, штрих семьи, фокус сводки виден."""
    t26 = _site(built_site)
    dic = parse_box_types((ENV / "js" / "render.js").read_text(encoding="utf-8"))
    with t26._static_server(built_site.out / "env") as origin:
        for slug in ("l01", "l07", "l08", "l10", "p2", "p6"):
            _open(t26, browser, origin, slug, theme)
            r = t26._evaluate(browser, DOM_FACTS)
            assert Counter(r["types"]) == source_boxes(slug, dic), (slug, r["types"])
            assert Counter(r["typed"]) == source_typed_details(slug, dic)[0], (slug, r["typed"])
            b, s = r["box"], r["summary"]
            assert b["labelColor"] == b["textColor"] == "rgb(232, 234, 237)" and b["bg"].startswith("color(srgb"), b
            bg = _rgb(b["bg"])
            assert contrast((232, 234, 237), bg) >= 4.5 and contrast(_rgb(b["beforeBg"]), bg) >= 3.0 and contrast(_rgb(b["border"]), bg) >= 1.5, b
            if s:  # summaries нет в л07 — там нет <details> в markdown
                assert s["color"] == "rgb(232, 234, 237)" and s["outline"] == "solid 2px rgb(111, 155, 239)", s  # :focus-visible → 2px --accent
                if s["typed"]:
                    assert s["beforeBg"].startswith("color(srgb") or s["beforeBg"].startswith("rgb("), s
            if slug == "l07":
                assert r["types"].get("takeaway") == 1  # цитата «Главный тезис» стала боксом (обычные цитаты остаются)
            if slug == "l08":
                assert r["codeDetails"] >= 10 and r["codeOpen"] == 0 and r["types"].get("theorem") == 1  # ENV-57b цел
            assert r["cellMargin"] == "0px 0px 18.48px" and r["progress"] and r["bar"].startswith("block") and b["w"] <= 1400, slug  # ENV-51 цел; бокс в колонке


# ---------------------------------------------------------------- ENV-175.2: типографика в браузере

@pytest.mark.parametrize("theme,width", [("light", 1400), ("dark", 1400), ("light", 390)])
def test_env175_2_spacing_dom(browser, built_site, theme, width):
    """Отступы списков/цитат/линий/подзаголовков по спеке (вычисленные стили); p.subhead вне оглавления (ENV-40);
    бокс не шире колонки на 1400 и 390 px; ENV-51 (ритм, полоса h2) и ENV-57b (код свёрнут) целы."""
    t26 = _site(built_site)
    text, border, soft = {"light": ("rgb(26, 29, 33)", "rgb(227, 230, 234)", "rgb(246, 247, 249)"),
                          "dark": ("rgb(232, 234, 237)", "rgb(43, 49, 58)", "rgb(24, 28, 34)")}[theme]
    seen = {"lists": 0, "nested": 0, "bq": 0, "hr": 0, "summary": 0, "subhead": 0}
    with t26._static_server(built_site.out / "env") as origin:
        for slug in ("l01", "l08", "l16", "p5"):
            _open(t26, browser, origin, slug, theme, width)
            r = t26._evaluate(browser, DOM_FACTS)
            assert r["fonts"] == 16.8 and r["theme"] == theme, (r["fonts"], r["theme"])  # 1.05rem — база em-отступов материалов
            assert r["box"] and r["box"]["w"] <= r["view"] and r["box"]["bg"].startswith("color(srgb") and r["box"]["border"].startswith("color(srgb"), r["box"]
            assert r["subheadIds"] == 0 and r["tocOk"], (slug, r["tocN"])  # p.subhead без id — вне оглавления (ENV-40)
            assert r["cellMargin"] == "0px 0px 18.48px" and r["progress"] and r["bar"].startswith("block"), slug  # ENV-51 цел
            if slug == "l08":
                assert r["codeDetails"] >= 10 and r["codeOpen"] == 0  # ENV-57b цел
            if r["lists"]:
                seen["lists"] += 1
                assert r["lists"]["padding"] == "26.88px" and r["lists"]["liMargin"] in ("5.04px", None), (slug, r["lists"])  # 1.6em = 26.875 → 26.88; li+li 0.3em
            if r["nestedIndent"] is not None:
                seen["nested"] += 1
                assert r["nestedIndent"] >= 1.2 * r["fonts"], (slug, r["nestedIndent"])  # вложенный список ≥ 1.2em
            if r["subhead"]:
                seen["subhead"] += 1
                assert r["subhead"]["margin"] in ("20.16px 0px 5.04px", "20.16px 5.04px") and r["subhead"]["weight"] == "650", r["subhead"]  # 1.2em 0 0.3em
            if r["bq"]:
                seen["bq"] += 1
                assert r["bq"] == ["3px", "solid", border, soft, "13.44px", "16.8px"], r["bq"]  # 0.8em 0; padding 0.15em 1em
            if r["hr"]:
                seen["hr"] += 1
                assert r["hr"][:3] == ["1px", "solid", border] and r["hr"][3] == "26.88px", r["hr"]  # margin 1.6em 0
            if r["summary"]:
                seen["summary"] += 1
                assert r["summary"]["color"] == text and r["summary"]["outline"] == f"solid 2px {'rgb(59, 111, 212)' if theme == 'light' else 'rgb(111, 155, 239)'}", r["summary"]
    assert all(v >= 1 for v in seen.values()), seen  # каждый факт измерен хотя бы на одном занятии
