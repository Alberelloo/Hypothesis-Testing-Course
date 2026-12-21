"""design/build_tokens.py — генератор файлов-потребителей токенов из design/tokens.json (VIS-01, ADR 0047 D1).

Единственный источник палитры — `design/tokens.json`. Скрипт переносит его значения в шесть потребителей;
вид «Лектория», сайта и фигур от переноса не меняется (VIS-01 — перенос, а не редизайн):

  env/css/app.css               три блока палитры in-place: строка `--имя: значение;` получает значение токена,
                                прочие строки (комментарии ENV-32/44/66, color-scheme) не трогаются
  env/js/plotly-theme.js        регион между `// @tokens:begin` и `// @tokens:end`
                                (PLOTLY_THEME_LIGHT, PLOTLY_THEME_DARK, TEXT_COLOR)
  figures/style/dark.mplstyle   целиком
  figures/style/light.mplstyle  целиком
  figures/palette.py            целиком — константы; в VIS-01 читает только figures/fix_dark_svg.py
                                (importlib, импорт по пути); figures/restyle.py и figures/restyle_gif.py
                                перейдут на эти константы в VIS-02b
  site/extra.css                строка с `/* @token: figure-bg */`

Роли (`roles.*` в tokens.json) — соответствие «ключ потребителя → имя токена» из `themes.<тема>`
(для mplstyle.light — путь `figure.light.*`). Зарезервированные значения роли, не цвета палитры:
`none` (mplstyle: прозрачный фон) и `transparent` (JS: 'rgba(0,0,0,0)').

    python design/build_tokens.py          записать изменившиеся файлы (идемпотентен)
    python design/build_tokens.py --check  ничего не писать; rc=1 и список `файл: что разошлось`

Только stdlib. UTF-8 без BOM; переводы строк — как в текущем файле, новые файлы — LF. Изменение токенов:
правка tokens.json → этот скрипт → коммит сгенерированных файлов.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOKENS = "design/tokens.json"

APP_CSS = "env/css/app.css"
PLOTLY_JS = "env/js/plotly-theme.js"
MPLSTYLE = {"dark": "figures/style/dark.mplstyle", "light": "figures/style/light.mplstyle"}
PALETTE_PY = "figures/palette.py"
EXTRA_CSS = "site/extra.css"

SCHEMA_KEYS = ("version", "themes", "color-scheme", "system", "figure", "palette", "roles", "slide")
RESERVED = ("none", "transparent")

# VIS-09b: токены слайда (slide.* в tokens.json) → CSS-переменные --slide-* отдельным блоком app.css ДО
# `:root,` (байт-равенство app.css от `:root,` и далее — VIS-3). Блок темо-независим: значений цветов в нём нет,
# он вне трёх блоков палитры (ENV-35/38). Единицы: px холста — у размеров и кеглей, числа — у лимитов/порогов.
SLIDE_BEGIN = "/* @tokens:slide:begin */\n"
SLIDE_END = "/* @tokens:slide:end */\n"
SLIDE_VARS = (
    (("canvas", "w"), "canvas-w", "px"),
    (("canvas", "h"), "canvas-h", "px"),
    (("canvas", "pad"), "canvas-pad", "px"),
    (("canvas", "min_width"), "canvas-min-width", "px"),
    (("font", "title"), "font-title", "px"),
    (("font", "lead"), "font-lead", "px"),
    (("font", "body"), "font-body", "px"),
    (("font", "caption"), "font-caption", "px"),
    (("font", "min"), "font-min", "px"),
    (("hero", "max_text_chars"), "hero-max-text-chars", ""),
    (("hero", "min_aspect"), "hero-min-aspect", ""),
    (("layout", "columns_max"), "layout-columns-max", ""),
    (("layout", "measure_chars"), "layout-measure-chars", ""),
    (("footer", "height"), "footer-height", "px"),
    (("footer", "gap"), "footer-gap", "px"),
    (("figure", "text_height"), "figure-text-height", ""),
    (("fill", "min_ratio"), "fill-min-ratio", ""),
)

# Объявление палитры: `--имя: значение;` + остаток строки (комментарий ENV-32/44/66 остаётся на месте).
_DECL = re.compile(r"^(?P<indent>[ \t]*)--(?P<name>[A-Za-z0-9-]+):[ \t]*(?P<value>.*?);(?P<rest>.*)$")
# Селектор блока палитры app.css (строка без отступов, до `{`) → блок; `system` — дубль тёмной темы в @media.
PALETTE_SELECTORS = (
    (':root[data-theme="light"] {', "light"),
    (':root[data-theme="dark"] {', "dark"),
    (':root:not([data-theme="light"]):not([data-theme="dark"]) {', "system"),
)
PLOTLY_BEGIN = "// @tokens:begin\n"
PLOTLY_END = "// @tokens:end\n"
TOKEN_LINE = re.compile(r"^(?P<head>[ \t]*background:[ \t]*)(?P<value>[^;]*);(?P<rest>.*?/\* @token: (?P<name>[\w.-]+) \*/.*)$")
MAX_REPORT = 8


class TokenError(ValueError):
    """Расхождение схемы tokens.json или структуры файла-потребителя."""


# ---------------------------------------------------------------- tokens.json

def load_tokens(root=ROOT):
    data = json.loads((root / TOKENS).read_text(encoding="utf-8"))
    if tuple(data) != SCHEMA_KEYS:
        raise TokenError(f"{TOKENS}: ключи {tuple(data)}, ожидаются {SCHEMA_KEYS} в этом порядке")
    if data["system"] not in ("light", "dark"):
        raise TokenError(f"{TOKENS}: system = {data['system']!r}, ожидается light или dark")
    if list(data["themes"]["light"]) != list(data["themes"]["dark"]):
        raise TokenError(f"{TOKENS}: наборы имён themes.light и themes.dark расходятся")
    return data


def _theme(tokens, block):
    """Тема значений блока: `system` — дубль темы, названной в tokens['system']."""
    return tokens["themes"][tokens["system"] if block == "system" else block]


def resolve(tokens, block, role):
    """Значение роли: имя токена → значение; `figure.<тема>.<ключ>` → значение figure; `none`/`transparent` — как есть;
    число (например, кегль `font.size` plotly в px) — как есть."""
    if isinstance(role, (int, float)) and not isinstance(role, bool):
        return role
    if role in RESERVED:
        return role
    if role.startswith("figure."):
        _, theme, key = role.split(".")
        return tokens["figure"][theme][key]
    try:
        return _theme(tokens, block)[role]
    except KeyError:
        raise TokenError(f"{TOKENS}: роли нет имени токена {role!r} (тема {block})") from None


# ---------------------------------------------------------------- app.css

def parse_palette_blocks(text):
    """{блок: [[имя без --, значение], …]} — упорядоченные объявления трёх блоков палитры app.css."""
    out, active = {}, None
    for line in text.splitlines():
        s = line.strip()
        if active is None:
            for selector, block in PALETTE_SELECTORS:
                if s == selector:
                    active = block
                    out[block] = []
                    break
            continue
        if s == "}":
            active = None
        m = _DECL.match(line)
        if m:
            out[active].append([m["name"], m["value"].strip()])
    missing = [b for _, b in PALETTE_SELECTORS if b not in out]
    if missing:
        raise TokenError(f"{APP_CSS}: нет блоков палитры {missing}")
    return out


def _slide_value(slide, path):
    """Значение slide.<путь> из tokens.json (число; bool и нечисловые значения — ошибка схемы)."""
    node = slide
    for part in path:
        if not isinstance(node, dict) or part not in node:
            raise TokenError(f"{TOKENS}: нет токена slide.{'.'.join(path)}")
        node = node[part]
    if isinstance(node, bool) or not isinstance(node, (int, float)):
        raise TokenError(f"{TOKENS}: slide.{'.'.join(path)} = {node!r}, ожидается число")
    return node


def render_slide_region(tokens):
    """Регион `--slide-*` app.css (маркеры @tokens:slide) по tokens.json — темо-независимый `:root {}` без цветов."""
    slide = tokens.get("slide")
    if not isinstance(slide, dict):
        raise TokenError(f"{TOKENS}: нет секции slide")
    out = [SLIDE_BEGIN,
           "/* VIS-09b: токены слайда (slide.* в design/tokens.json). Блок генерируется design/build_tokens.py;\n"
           "   темо-независим — значений цветов нет, вне трёх блоков палитры (ENV-35/38). */\n",
           ":root {\n"]
    for path, name, unit in SLIDE_VARS:
        value = _slide_value(slide, path)
        out.append(f"  --slide-{name}: {value}{unit};\n")
    out += ["}\n", SLIDE_END]
    return "".join(out)


def render_app_css(tokens, text):
    """app.css с значениями трёх блоков палитры из tokens.json; прочие строки — байт-в-байт.
    Блок `--slide-*` (VIS-09b) стоит до `:root,`: регион между маркерами заменяется, без маркеров — вставляется
    перед первой строкой `:root,`."""
    out, active = [], None
    for line in text.splitlines(keepends=True):
        body = line.rstrip("\r\n")
        ending = line[len(body):]                                  # перевод строки исходной строки (LF/CRLF)
        s = body.strip()
        if active is None:
            for selector, block in PALETTE_SELECTORS:
                if s == selector:
                    active = block
                    break
            out.append(line)
            continue
        if s == "}":
            active = None
            out.append(line)
            continue
        m = _DECL.match(body)
        if m:
            try:
                value = _theme(tokens, active)[m["name"]]
            except KeyError:
                raise TokenError(f"{APP_CSS}: в блоке {active} переменная --{m['name']} есть, токена нет") from None
            body = f"{m['indent']}--{m['name']}: {value};{m['rest']}"
        out.append(body + ending)
    css = "".join(out)
    region = render_slide_region(tokens)
    begin, end = css.find(SLIDE_BEGIN), css.find(SLIDE_END)
    if begin != -1 and end != -1 and end > begin:
        return css[:begin] + region + css[end + len(SLIDE_END):]
    pos = css.find(":root,")
    if pos == -1:
        raise TokenError(f"{APP_CSS}: нет строки ':root,' — куда вставить блок --slide-*")
    return css[:pos] + region + "\n" + css[pos:]


# ---------------------------------------------------------------- plotly-theme.js

def _nest(flat):
    root = {}
    for path, value in flat.items():
        node = root
        *head, key = path.split(".")
        for part in head:
            node = node.setdefault(part, {})
        node[key] = value
    return root


def _js_inline(node):
    if isinstance(node, dict):
        return "{ " + ", ".join(f"{k}: {_js_inline(v)}" for k, v in node.items()) + " }"
    if isinstance(node, (int, float)) and not isinstance(node, bool):
        return str(node)
    return f"'{node}'"


def _js_const(name, flat, multiline):
    lines = ["{"]
    for key, node in _nest(flat).items():
        if key in multiline:
            lines.append(f"  {key}: {{")
            lines += [f"    {k}: {_js_inline(v)}," for k, v in node.items()]
            lines.append("  },")
        else:
            lines.append(f"  {key}: {_js_inline(node)},")
    lines.append("};")
    return [f"export const {name} = {lines[0]}"] + lines[1:]


def render_plotly_region(tokens):
    """Содержимое региона plotly-theme.js (между маркерами): PLOTLY_THEME_LIGHT, PLOTLY_THEME_DARK, TEXT_COLOR."""
    out = []
    for name, theme in (("PLOTLY_THEME_LIGHT", "light"), ("PLOTLY_THEME_DARK", "dark")):
        roles = tokens["roles"][f"plotly.{theme}"]
        flat = {k: ("rgba(0,0,0,0)" if v == "transparent" else resolve(tokens, theme, v)) for k, v in roles.items()}
        out += _js_const(name, flat, multiline={"xaxis", "yaxis"}) + [""]
    light, dark = resolve(tokens, "light", "text"), resolve(tokens, "dark", "text")
    out.append(f"const TEXT_COLOR = {{ light: '{light}', dark: '{dark}' }};")
    return "\n".join(out) + "\n"


def render_plotly_js(tokens, text):
    """plotly-theme.js с регионом из tokens.json; вне маркеров — байт-в-байт."""
    begin, end = text.find(PLOTLY_BEGIN), text.find(PLOTLY_END)
    if begin == -1 or end == -1 or end < begin:
        raise TokenError(f"{PLOTLY_JS}: нет региона {PLOTLY_BEGIN.strip()} … {PLOTLY_END.strip()}")
    return text[:begin] + PLOTLY_BEGIN + render_plotly_region(tokens) + PLOTLY_END + text[end + len(PLOTLY_END):]


# ---------------------------------------------------------------- mplstyle

MPL_HEADER = {
    "dark": (
        "# Тёмная палитра фигур — одна на всё, значения равны переменным env/css/app.css\n"
        "# (:root[data-theme=\"dark\"]): --text {text}, --muted {muted}, --border {border}.\n"
        "# Файл описывает палитру для читателя и теста ENV-63; применяет её figures/restyle.py.\n"
        "#\n"
        "# Роли (как в ADR 0036 D2):\n"
        "#   текст (заголовок, подписи осей, легенда, аннотации)   -> --text   {text}\n"
        "#   оси, деления, контуры                                  -> --muted  {muted}\n"
        "#   сетка, рамка легенды                                   -> --border {border}\n"
        "#   фон фигуры и осей                                      -> прозрачный\n"
        "\n"
    ),
    "light": (
        "# Светлая палитра фигур — фактический стиль корпуса: seaborn.axes_style(\"whitegrid\"),\n"
        "# font_scale=1.1 (tests/requirements-tests.txt, seaborn 0.13.2). Значения перенесены в design/tokens.json\n"
        "# (figure.light); файл описывает палитру для читателя, файлы фигур из него не собираются.\n"
        "#\n"
        "# Роли (как в ADR 0036 D2):\n"
        "#   текст (заголовок, подписи осей, легенда, аннотации)   -> text       {text}\n"
        "#   оси                                                    -> axes-edge {edge}\n"
        "#   деления                                                -> tick       {tick}\n"
        "#   сетка                                                  -> grid       {grid}\n"
        "#   фон фигуры и осей                                      -> face       {face}\n"
        "\n"
    ),
}


def render_mplstyle(tokens, kind):
    """dark.mplstyle / light.mplstyle целиком: шапка-описание ролей + строки `ключ: \"значение\"` по roles.mplstyle.<kind>."""
    roles = tokens["roles"][f"mplstyle.{kind}"]
    values = {k: resolve(tokens, kind, v) for k, v in roles.items()}
    header = MPL_HEADER[kind].format(
        text=values["text.color"], muted=values.get("xtick.color", ""), border=values.get("grid.color", ""),
        edge=values.get("axes.edgecolor", ""), tick=values.get("xtick.color", ""), grid=values.get("grid.color", ""),
        face=values.get("figure.facecolor", ""))
    body = "".join(f'{k}: "{v}"\n' if v not in RESERVED else f"{k}: {v}\n" for k, v in values.items())
    return header + body


# ---------------------------------------------------------------- palette.py

PALETTE_HEADER = '''"""figures/palette.py — палитра фигур из design/tokens.json. Сгенерировано design/build_tokens.py, руками не править.

Константы — те же значения, что переменные светлой и тёмной темы env/css/app.css (перенос VIS-01, ADR 0047 D1).
В VIS-01 константы читает только figures/fix_dark_svg.py — импортом по пути
(Path(__file__).with_name("palette.py") через importlib): это надёжно и в прогоне figures/runner.py
(Docker монтирует репозиторий в /work), и в тестах, грузящих модуль по файлу. figures/restyle.py и
figures/restyle_gif.py пока держат собственные литералы, равные токенам (ENV-28/46), и перейдут на эти константы
в VIS-02b (ADR 0047 D1/D7). Изменение: правка design/tokens.json → python design/build_tokens.py → коммит
сгенерированных файлов.
"""

'''


def render_palette_py(tokens):
    dark = tokens["roles"]["figure.dark"]
    light = tokens["figure"]["light"]
    lines = [
        f'DARK_TEXT = "{_theme(tokens, "dark")[dark["text"]]}"      # themes.dark.{dark["text"]}',
        f'DARK_MUTED = "{_theme(tokens, "dark")[dark["muted"]]}"     # themes.dark.{dark["muted"]}',
        f'DARK_BORDER = "{_theme(tokens, "dark")[dark["border"]]}"    # themes.dark.{dark["border"]}',
        f'DARK_PLATE = "{_theme(tokens, "dark")[dark["plate"]]}"     # themes.dark.{dark["plate"]} (подложка подписи)',
        f'DARK_BG = "{_theme(tokens, "dark")[dark["bg"]]}"        # themes.dark.{dark["bg"]}',
        f'THEME_TEXT = "{light["text"]}"     # figure.light.text (цвет текста стиля seaborn whitegrid)',
        "LIGHT_FILLS = (" + ", ".join(f'"{c}"' for c in light["plate-fills"]) + ")  # figure.light.plate-fills",
    ]
    return PALETTE_HEADER + "\n".join(lines) + "\n"


# ---------------------------------------------------------------- extra.css

def render_extra_css(tokens, text):
    """site/extra.css: значение в строке `background: …; /* @token: имя */` — из tokens.json (светлая тема)."""
    roles = tokens["roles"]["extra.css"]
    for name, token in roles.items():
        values = {theme: tokens["themes"][theme][token] for theme in ("light", "dark")}
        if len(set(values.values())) != 1:
            raise TokenError(f"{EXTRA_CSS}: @token {name} → {token} расходится между темами {values}, "
                             "а сайт показывает один файл в обеих схемах")
    out, hits = [], 0
    for line in text.splitlines(keepends=True):
        body = line.rstrip("\r\n")
        m = TOKEN_LINE.match(body)
        if m:
            if m["name"] not in roles:
                raise TokenError(f"{EXTRA_CSS}: @token {m['name']} нет в roles.extra.css")
            hits += 1
            body = f"{m['head']}{resolve(tokens, 'light', roles[m['name']])};{m['rest']}"
        out.append(body + line[len(body):])
    if hits != len(roles):
        raise TokenError(f"{EXTRA_CSS}: строк @token {hits}, ролей {len(roles)}")
    return "".join(out)


# ---------------------------------------------------------------- всё вместе

def render_all(tokens, root=ROOT):
    """{относительный путь: текст} — новый вид шести файлов по tokens.json (читает текущие файлы)."""
    def read(rel):
        return (root / rel).read_bytes().decode("utf-8")

    whole = {MPLSTYLE[k]: render_mplstyle(tokens, k) for k in ("dark", "light")}
    whole[PALETTE_PY] = render_palette_py(tokens)
    for rel, text in list(whole.items()):
        path = root / rel
        if path.is_file() and "\r\n" in read(rel):       # переводы строк — как в текущем файле
            whole[rel] = text.replace("\n", "\r\n")
    out = {
        APP_CSS: render_app_css(tokens, read(APP_CSS)),
        PLOTLY_JS: render_plotly_js(tokens, read(PLOTLY_JS)),
        EXTRA_CSS: render_extra_css(tokens, read(EXTRA_CSS)),
    }
    out.update(whole)
    return out


def _diffs(rel, want, have):
    """Расхождения построчно: `rel: строка N: в файле …, по токенам …`."""
    a, b = want.split("\n"), have.split("\n")
    out = []
    for i in range(max(len(a), len(b))):
        x = a[i] if i < len(a) else None
        y = b[i] if i < len(b) else None
        if x != y:
            out.append(f"{rel}: строка {i + 1}: в файле {y!r}, по токенам {x!r}")
    if len(out) > MAX_REPORT:
        out = out[:MAX_REPORT] + [f"{rel}: … ещё {len(out) - MAX_REPORT} строк"]
    return out


def check(tokens, root=ROOT):
    """Список `файл: что разошлось` (пустой — файлы равны выводу генератора)."""
    problems = []
    for rel, want in render_all(tokens, root).items():
        path = root / rel
        if not path.is_file():
            problems.append(f"{rel}: файла нет")
            continue
        raw = path.read_bytes()
        if raw.startswith(b"\xef\xbb\xbf"):
            problems.append(f"{rel}: BOM")
        have = raw.decode("utf-8")
        if have != want:
            problems += _diffs(rel, want, have)
    return problems


def _write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Генератор файлов-потребителей токенов из design/tokens.json.")
    ap.add_argument("--check", action="store_true", help="ничего не писать; rc=1 и список расхождений")
    args = ap.parse_args(argv)
    try:
        tokens = load_tokens()
        if args.check:
            problems = check(tokens)
            for p in problems:
                print(p)
            print(f"{TOKENS}: {'OK' if not problems else f'расхождений {len(problems)}'}")
            return 1 if problems else 0
        written = []
        for rel, want in render_all(tokens).items():
            path = ROOT / rel
            if not path.is_file() or path.read_bytes() != want.encode("utf-8"):
                _write(path, want)
                written.append(rel)
        print(f"{TOKENS}: записано {len(written)}" + (": " + ", ".join(written) if written else " (идемпотентно)"))
        return 0
    except (TokenError, OSError, KeyError) as e:
        print(f"{TOKENS}: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
