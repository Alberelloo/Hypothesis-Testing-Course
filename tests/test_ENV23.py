"""Тесты ENV-23: plotly-выводы не теряются при AMD-загрузчике (require.js) в «Лектории».

Регрессия ENV-20 (диагноз ведущего, подтверждён на стенде): `read.html` подключил
`vendor/jupyter/require.js` (виджеты, ENV-02b). UMD-обёртка `vendor/plotly/plotly.min.js` при
`define.amd` регистрирует анонимный `define([], factory)` и не создаёт `window.Plotly`; прежняя
`loadPlotly` ждала onload и звала `window.Plotly.newPlot` → все plotly-выводы пустые (в л10 — 14).
Строки в бэклоге и спеки нет — инварианты предложены кодером по брифу ведущего (как ENV-84…98 в ENV-20).

Инварианты (структурные, без браузера; прогон в headless Chrome — reports/coder-ENV-23.md):
- ENV-99 (исходник env/js/render.js): `loadPlotly` устойчива к AMD — при `define.amd` и `requirejs`
  грузит plotly через require.js под тем же путём без `.js` и сама кладёт `window.Plotly`; без AMD
  остаётся обычный <script>; сбой загрузки (errback / onerror) разбирает очередь, а не вешает её.
- ENV-100 (исходник): после загрузки `renderPlotly` проверяет `window.Plotly` и при его отсутствии
  выводит ошибку «График не отобразился: …» на месте графика (класс `plotly-error`), а не пустой div;
  способ один на все страницы: `read.js`/`presenter.js`/`audience.js` импортируют общий `render.js`,
  путь plotly встречается только в нём, require.js подключён раньше входного модуля.
- ENV-101 (исходник и бандл): CSP не ослаблён — директива во всех четырёх страницах побайтно равна
  эталону (`script-src 'self'`, без `unsafe-eval` и внешних источников), inline-скриптов и `on*=`
  нет; в бандле `render.js` — тот же файл, что в исходнике (правка доезжает до стенда).

Детекторы обязательны: на тексте прежнего загрузчика (3a284f2, env/js/render.js:396–431, вставлен ниже
как OLD_PLOTLY) ENV-99 и ENV-100 красные; на CSP с `unsafe-eval` и на inline-скрипте красный ENV-101.
"""
import re
from pathlib import Path

from exec_helpers import ROOT

RENDER = ROOT / "env" / "js" / "render.js"
PAGES = ("index.html", "read.html", "presenter.html", "audience.html")
# Страница → входной модуль; все три импортируют общий render.js (ENV-100).
ENTRIES = {"read.html": "read.js", "presenter.html": "presenter.js", "audience.html": "audience.js"}

CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
       "img-src 'self' data: blob:; font-src 'self'; connect-src 'self' ws://127.0.0.1:* http://127.0.0.1:*; "
       "object-src 'none'; base-uri 'none'")

# Прежний загрузчик и рендер — дословно 3a284f2: env/js/render.js, строки 396–431 (контроль детекторов).
OLD_PLOTLY = r"""let _plotlyLoading = false;
let _plotlyQueue = [];
function loadPlotly(cb) {
  if (window.Plotly) { cb(); return; }
  _plotlyQueue.push(cb);
  if (_plotlyLoading) return;
  _plotlyLoading = true;
  const s = document.createElement('script');
  s.src = 'vendor/plotly/plotly.min.js';
  s.onload = () => { const q = _plotlyQueue; _plotlyQueue = []; q.forEach((f) => f()); };
  document.head.appendChild(s);
}

function renderPlotly(el, value, live) {
  let spec = value;
  if (typeof value === 'string') {
    try { spec = JSON.parse(value); } catch (e) { spec = null; }
  }
  const div = document.createElement('div');
  div.className = 'plotly';
  el.appendChild(div);
  loadPlotly(() => {
    try {
      const dark = resolvedTheme() === 'dark';
      const themed = applyPlotlyTheme(spec, dark);
      const plotlyOpts = live
        ? { staticPlot: false, responsive: true }
        : { staticPlot: true, responsive: true };
      window.Plotly.newPlot(div, (themed && themed.data) || [], (themed && themed.layout) || {}, plotlyOpts);
    } catch (e) {
      div.textContent = 'График не отобразился: ' + e.message;
    }
  });
}
"""

# ---------------------------------------------------------------- разбор JS (позиции сохраняются)

_REGEX_AFTER_KEYWORDS = {"return", "typeof", "case", "in", "of", "delete", "void", "new", "do", "else",
                         "yield", "await"}


def _js_code(text):
    """Код без «шума»: комментарии и содержимое строк/шаблонов/регулярок — пробелами; длины и позиции
    те же, что в text (скобки и имена остаются). Разбор стартует из состояния «код» — применять к тексту,
    начинающемуся вне строки и комментария (файл целиком, начало функции)."""
    out = []
    i, n = 0, len(text)
    prev = ""            # последний значимый символ кода
    word, last_word = "", ""
    while i < n:
        c = text[i]
        if c in "'\"`":
            q = c
            out.append(q)
            i += 1
            while i < n and text[i] != q:
                if text[i] == "\\":
                    out.append("  " if i + 1 < n else " ")
                    i += 2
                    continue
                out.append("\n" if text[i] == "\n" else " ")
                i += 1
            if i < n:
                out.append(q)
                i += 1
            prev, word, last_word = q, "", ""
            continue
        if text.startswith("//", i):
            j = text.find("\n", i)
            j = n if j < 0 else j
            out.append(" " * (j - i))
            i = j
            continue
        if text.startswith("/*", i):
            j = text.find("*/", i + 2)
            j = n if j < 0 else j + 2
            out.append(re.sub(r"[^\n]", " ", text[i:j]))
            i = j
            continue
        regex_start = c == "/" and (prev == "" or last_word in _REGEX_AFTER_KEYWORDS
                                    or (prev not in ")]_$" and not prev.isalnum()))
        if regex_start:
            j, in_class = i + 1, False
            while j < n and text[j] != "\n":
                ch = text[j]
                if ch == "\\":
                    j += 2
                    continue
                if ch == "[":
                    in_class = True
                elif ch == "]":
                    in_class = False
                elif ch == "/" and not in_class:
                    break
                j += 1
            end = min(j + 1, n)
            out.append("/" + re.sub(r"[^\n]", " ", text[i + 1:end]))
            i = end
            prev, word, last_word = "/", "", ""
            continue
        out.append(c)
        if not c.isspace():
            if c.isalnum() or c in "_$":
                word += c
            else:
                last_word, word = word, ""
            prev = c
        i += 1
    return "".join(out)


def _match(code, i, open_ch, close_ch):
    """Индекс сразу за парной закрывающей скобкой (код без строк и комментариев)."""
    depth = 0
    for j in range(i, len(code)):
        if code[j] == open_ch:
            depth += 1
        elif code[j] == close_ch:
            depth -= 1
            if depth == 0:
                return j + 1
    raise AssertionError(f"нет парной скобки {close_ch!r} для {open_ch!r} на позиции {i}")


def _fn(code, name):
    """Объявление `function <name>(…) {…}` → (начало, конец); None, если нет."""
    m = re.search(r"\bfunction\s+" + re.escape(name) + r"\s*\(", code)
    if not m:
        return None
    return m.start(), _match(code, code.find("{", m.end()), "{", "}")


def _args(code, lpar):
    """Аргументы вызова `f(` (lpar — позиция «(») верхнего уровня, обрезанные."""
    end = _match(code, lpar, "(", ")") - 1
    args, depth, start = [], 0, lpar + 1
    for j in range(lpar + 1, end):
        c = code[j]
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        elif c == "," and depth == 0:
            args.append(code[start:j].strip())
            start = j + 1
    tail = code[start:end].strip()
    if tail:
        args.append(tail)
    return args


def _const(code, raw, name):
    """`const <name> = …;` → (инициализатор в коде, он же в исходном тексте); None, если нет."""
    m = re.search(r"\bconst\s+" + re.escape(name) + r"\s*=", code)
    if not m:
        return None
    end = code.find(";", m.end())
    if end < 0:
        return None
    return code[m.end():end].strip(), raw[m.end():end].strip()


# ---------------------------------------------------------------- ENV-99: загрузчик

def _loader_problems(code, raw):
    """ENV-99: что не так с загрузчиком plotly (пусто — инвариант выполнен)."""
    fn = _fn(code, "loadPlotly")
    if not fn:
        return ["нет функции loadPlotly"]
    body, body_raw = code[fn[0]:fn[1]], raw[fn[0]:fn[1]]
    problems = []
    if "window.define.amd" not in body:
        problems.append("AMD не определяется: в коде нет window.define.amd")

    # AMD-ветка: requirejs([модуль], ok, errback) и глобаль кладём сами.
    req = re.search(r"\bwindow\.requirejs\s*\(", body)
    if not req:
        problems.append("при AMD plotly не грузится через require.js (UMD не создаст window.Plotly)")
    else:
        args = _args(body, req.end() - 1)
        if len(args) != 3:
            problems.append(f"у requirejs {len(args)} аргумент(а/ов) из 3: без errback сбой вешает очередь")
        if not re.search(r"window\.Plotly\s*=\s*\w+", body):
            problems.append("AMD-ветка не кладёт window.Plotly")

    # Обычный путь (без AMD) сохранён: <script src> + onload, и сбой тоже разбирает очередь.
    if not re.search(r"createElement\(\s*['\"]script['\"]\s*\)", body_raw):
        problems.append("нет обычного пути: document.createElement('script')")
    if not re.search(r"\.onload\s*=", body):
        problems.append("у скрипта нет onload")
    if not re.search(r"\.onerror\s*=", body):
        problems.append("у скрипта нет onerror: при сбое загрузки очередь висит")

    # Один путь на оба способа: require.js подставляет .js к имени модуля → тот же файл.
    src = re.search(r"\.src\s*=\s*(\w+)\s*;", body)
    mod = re.fullmatch(r"\[\s*(\w+)\s*\]", _args(body, req.end() - 1)[0]) if req else None
    if not src or not mod:
        problems.append("пути <script> и AMD-модуля не заданы константами (единый источник пути)")
        return problems
    c_src, c_mod = _const(code, raw, src.group(1)), _const(code, raw, mod.group(1))
    if not c_src or not c_mod:
        problems.append("не найдены константы пути plotly")
        return problems
    path = re.fullmatch(r"['\"]([^'\"]+)['\"]", c_src[1])
    derived = re.fullmatch(re.escape(src.group(1)) + r"\.slice\(\s*0\s*,\s*-\s*['\"]([^'\"]+)['\"]\.length\s*\)",
                           c_mod[1])
    if not path or not derived:
        problems.append("AMD-модуль не выведен из пути скрипта (PLOTLY_SRC.slice(0, -'.js'.length))")
        return problems
    src_path, suffix = path.group(1), derived.group(1)
    if suffix != ".js" or not src_path.endswith(suffix):
        problems.append("AMD-модуль не получается из пути скрипта отбрасыванием .js")
    if not (ROOT / "env" / src_path).is_file():
        problems.append(f"файла нет в env/: {src_path}")
    return problems


def _split(text):
    """(код без шума, исходный текст) одинаковой длины."""
    return _js_code(text), text


def test_env99_load_plotly_survives_amd_loader():
    code, raw = _split(RENDER.read_text(encoding="utf-8"))
    assert _loader_problems(code, raw) == [], _loader_problems(code, raw)
    # Предпосылка: vendored-обёртка при define.amd уходит в анонимный модуль, а не в глобаль.
    head = (ROOT / "env" / "vendor" / "plotly" / "plotly.min.js").read_text(encoding="utf-8")[:2000]
    assert '"function"==typeof define&&define.amd?define([],e)' in head
    assert ":t.Plotly=e()" in head


def test_env99_detector_is_red_on_old_loader():
    code, raw = _split(OLD_PLOTLY)
    problems = _loader_problems(code, raw)
    # Обычный путь в старом коде был; красны ровно AMD, errback и onerror.
    assert any("require.js" in p for p in problems), problems
    assert any("onerror" in p for p in problems), problems
    assert any("window.Plotly" in p for p in problems), problems
    assert not any("обычного пути" in p or "onload" in p for p in problems), problems
    # Разборчик детектора не путает скобки в строках, комментариях и регулярках с скобками кода.
    sample = "const a = '{\"x\"}'; // } {\nconst r = /'/g; /* } */ f(() => { return 1; });\n"
    blanked = _js_code(sample)
    assert len(blanked) == len(sample)
    assert blanked.count("{") == blanked.count("}") == 1
    assert _fn(blanked + "function probe(a) { if (a) { return 2; } return 3; }", "probe") is not None


# ---------------------------------------------------------------- ENV-100: рендер и общность

def _render_problems(code, raw):
    """ENV-100: что не так с обработкой отсутствующего plotly (пусто — инвариант выполнен)."""
    fn = _fn(code, "renderPlotly")
    if not fn:
        return ["нет функции renderPlotly"]
    body = code[fn[0]:fn[1]]
    m = re.search(r"\bloadPlotly\s*\(\s*\(\s*\)\s*=>\s*\{", body)
    if not m:
        return ["renderPlotly не передаёт loadPlotly колбэк"]
    b = body.find("{", m.end() - 1)
    cb = body[b:_match(body, b, "{", "}")]
    newplot = cb.find(".newPlot(")
    if newplot < 0:
        return ["в колбэке нет newPlot"]
    head = cb[:newplot]
    got = re.search(r"\b(?:const|let|var)\s+(\w+)\s*=\s*window\.Plotly\s*;", head)
    if not got:
        return ["после загрузки нет проверки window.Plotly до newPlot"]
    name = got.group(1)
    guard = re.search(r"if\s*\(\s*!\s*" + re.escape(name) + r"\s*\)\s*\{", head)
    if not guard:
        return ["нет ветки «window.Plotly нет»"]
    if not re.search(re.escape(name) + r"\.newPlot\(", cb):
        return ["newPlot зовётся мимо проверенной переменной"]
    g = head.find("{", guard.end() - 1)
    call = re.search(r"\b(\w+)\s*\(", head[g:_match(head, g, "{", "}")])
    if not call:
        return ["ветка «Plotly нет» ничего не показывает"]
    helper = _fn(code, call.group(1))
    if not helper:
        return [f"ветка «Plotly нет» зовёт неизвестную функцию {call.group(1)}"]
    helper_raw, helper_code = raw[helper[0]:helper[1]], code[helper[0]:helper[1]]
    if "График не отобразился: " not in helper_raw or not re.search(r"\.textContent\s*=", helper_code):
        return ["ошибка не выводится текстом на месте графика"]
    if "plotly-error" not in helper_raw:
        return ["у ошибки нет класса plotly-error"]
    return []


def _imports(path):
    return set(re.findall(r"(?:from\s*|import\s*)['\"]([^'\"]+)['\"]", path.read_text(encoding="utf-8")))


def _reaches(js_dir, entry, target):
    seen, stack = set(), [entry]
    while stack:
        cur = stack.pop()
        if cur == target:
            return True
        if cur in seen:
            continue
        seen.add(cur)
        for imp in _imports(js_dir / cur):
            rel = imp.removeprefix("./")
            if rel.endswith(".js") and (js_dir / rel).is_file():
                stack.append(rel)
    return False


def test_env100_missing_plotly_shows_error_on_place():
    code, raw = _split(RENDER.read_text(encoding="utf-8"))
    assert _render_problems(code, raw) == [], _render_problems(code, raw)


def test_env100_detector_is_red_on_old_render():
    code, raw = _split(OLD_PLOTLY)
    assert _render_problems(code, raw) == ["после загрузки нет проверки window.Plotly до newPlot"]


def test_env100_same_fix_on_every_page():
    js_dir = ROOT / "env" / "js"
    # Путь plotly — только в общем render.js: своей загрузки ни у одной страницы нет.
    owners = [p.name for p in js_dir.glob("*.js") if "plotly.min" in p.read_text(encoding="utf-8")]
    assert owners == ["render.js"]
    for page, entry in ENTRIES.items():
        text = (ROOT / "env" / page).read_text(encoding="utf-8")
        require_at = text.find('src="vendor/jupyter/require.js"')
        module_at = text.find(f'src="js/{entry}"')
        assert 0 <= require_at < module_at, f"{page}: require.js не раньше входного модуля"
        assert 'type="module"' in text[module_at - 20:module_at], page
        assert _reaches(js_dir, entry, "render.js"), f"{page}: {entry} не импортирует render.js"


# ---------------------------------------------------------------- ENV-101: CSP и бандл

def _csp_problems(text):
    """ENV-101: чем ослаблена страница (пусто — инвариант выполнен)."""
    m = re.search(r'<meta\s+http-equiv="Content-Security-Policy"\s+content="([^"]*)"', text)
    problems = [] if m else ["нет CSP meta"]
    if m and m.group(1) != CSP:
        problems.append("CSP отличается от эталона")
    if m and ("unsafe-eval" in m.group(1) or "https://" in m.group(1)):
        problems.append("в CSP есть unsafe-eval или внешний источник")
    if re.search(r"<script(?![^>]*\bsrc=)[^>]*>", text):
        problems.append("inline <script>")
    if re.search(r"\son\w+\s*=", text):
        problems.append("on*-атрибут")
    return problems


def test_env101_csp_not_weakened_in_sources():
    for page in PAGES:
        assert _csp_problems((ROOT / "env" / page).read_text(encoding="utf-8")) == [], page


def test_env101_detector_is_red_on_weakened_csp():
    weak = ('<meta http-equiv="Content-Security-Policy" content="default-src \'self\'; script-src \'self\' '
            '\'unsafe-eval\'; https://cdn.example; object-src \'none\'">\n<script>alert(1)</script>'
            '<body onload="x()">')
    assert _csp_problems(weak) == ["CSP отличается от эталона", "в CSP есть unsafe-eval или внешний источник",
                                   "inline <script>", "on*-атрибут"]


def test_env101_bundle_carries_fix_and_csp(built_site):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    env_dir = built_site.out / "env"
    for page in PAGES:
        assert _csp_problems((env_dir / page).read_text(encoding="utf-8")) == [], page
    # Бандл собран из рабочего дерева: render.js отличается только ?v= у импортов.
    from test_L01_03 import _versioning_problems
    assert _versioning_problems(
        "js/render.js", (env_dir / "js" / "render.js").read_text(encoding="utf-8"),
        RENDER.read_text(encoding="utf-8")) == []
