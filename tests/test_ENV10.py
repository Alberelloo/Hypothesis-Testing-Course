"""Тесты ENV-10 (M2): две темы «Лектория» — светлая/тёмная — у сервиса и у графиков.

Инварианты ENV-35…ENV-38 — из IMPROVEMENT-BACKLOG.md (задача ENV-10); плюс ENV-58 (ENV-11):
описание занятия на главной не обрывается посреди слова. Только stdlib + pytest и фикстура
built_site; браузер и Node не запускаются. env/build.py загружается importlib из ROOT/env/build.py.
Правятся только файлы env/** (реализация темы) и этот тест — никаких ноутбуков.
"""
import importlib.util
import json
import re
from pathlib import Path

import pytest

from exec_helpers import ROOT


def _load_env_build():
    spec = importlib.util.spec_from_file_location("env_build", str(ROOT / "env" / "build.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


env = _load_env_build()

FOUR_PAGES = ("index.html", "read.html", "audience.html", "presenter.html")
ENTRY_JS = ("index.js", "read.js", "audience.js", "presenter.js")


def _src(*parts):
    return (ROOT.joinpath(*parts)).read_text(encoding="utf-8")


def _manifest(site):
    return json.loads((site.out / "env" / "manifest.json").read_text(encoding="utf-8"))


def _rule_body(css, selector_rx):
    """Тело правила CSS по regex-селектору (первое совпадение), с учётом вложенных скобок."""
    m = selector_rx.search(css)
    assert m, f"селектор не найден: {selector_rx.pattern}"
    b = css.find("{", m.end())
    assert b != -1, "нет открывающей скобки"
    depth = 0
    j = b
    while j < len(css):
        if css[j] == "{":
            depth += 1
        elif css[j] == "}":
            depth -= 1
            if depth == 0:
                break
        j += 1
    assert depth == 0, "не закрыта скобка правила"
    return css[b + 1:j]


def _var_keys(body):
    return set(re.findall(r"(--[\w-]+)\s*:", body))


# ---------------------------------------------------------------- ENV-35

def test_ENV35_both_themes_same_variable_set():
    """Обе темы ([data-theme="light"] и [data-theme="dark"]) определяют одинаковый набор переменных."""
    css = _src("env", "css", "app.css")
    light = _rule_body(css, re.compile(r':root\s*,\s*:root\[data-theme="light"\]'))
    dark = _rule_body(css, re.compile(r':root\[data-theme="dark"\]'))
    light_keys = _var_keys(light)
    dark_keys = _var_keys(dark)
    assert light_keys, "светлая тема не определяет CSS-переменных"
    assert dark_keys, "тёмная тема не определяет CSS-переменных"
    assert light_keys == dark_keys, (
        f"расхождение палитры: только light={sorted(light_keys - dark_keys)}, "
        f"только dark={sorted(dark_keys - light_keys)}"
    )


# ---------------------------------------------------------------- ENV-36

def test_ENV36_theme_switch_no_reload_and_persists():
    """Переключение темы не перезагружает страницу и сохраняется; ?theme= поддержан."""
    js = _src("env", "js", "theme.js")

    # 1. Нет механизмов перезагрузки страницы.
    for banned in ("location.reload", "location.assign", "location.replace", "location.href"):
        assert banned not in js, banned
    assert "window.location" not in js

    # 2. Предпочтение сохраняется под ключом lectorium.theme.v1.
    assert "lectorium.theme.v1" in js
    assert "localStorage.getItem" in js
    assert "localStorage.setItem" in js

    # 3. Дип-ссылка ?theme=… применяется как разовый выбор.
    assert "URLSearchParams(location.search).get('theme')" in js

    # 4. Обработчик инициализации вызывается на всех четырёх страницах; кнопка .theme-toggle
    #    (обработчик клика по ней в theme.js) есть во всех четырёх HTML.
    for entry in ENTRY_JS:
        e = _src("env", "js", entry)
        assert "initTheme()" in e, entry
        assert "./theme.js" in e, entry
    for name in FOUR_PAGES:
        html = _src("env", name)
        assert 'class="theme-toggle"' in html, name
    assert "querySelectorAll('.theme-toggle')" in js
    assert "addEventListener('click'" in js


# ---------------------------------------------------------------- ENV-37

def test_ENV37_iframe_outputs_get_theme_palette():
    """iframe-выводы (text/html) получают палитру текущей темы: инжектятся переменные и color-scheme."""
    r = _src("env", "js", "render.js")
    m = re.search(r"HTML_OUT_VARS\s*=\s*\[(.*?)\]", r, re.S)
    assert m, "нет списка HTML_OUT_VARS"
    vars_block = m.group(1)
    for v in ("--bg", "--text", "--muted", "--border", "--accent", "--panel"):
        assert f"'{v}'" in vars_block, v
    # color-scheme инжектится по текущей теме (data-theme), а не по prefers-color-scheme ОС.
    assert "color-scheme" in r
    assert "getAttribute('data-theme')" in r
    assert ":root{" in r
    assert "color-scheme: ' + scheme" in r


# ---------------------------------------------------------------- ENV-38

# Запрещённые литералы цвета: #fff/#ffffff, #000/#000000, ключевые слова white/black.
# «white-space» (свойство) не считается цветом — после ключевого слова не может идти «-»/буква.
FORBIDDEN = re.compile(
    r"#(?:fff(?:fff)?|000(?:000)?)(?![\da-f])|(?:white|black)(?![-a-z0-9])",
    re.IGNORECASE,
)


_PALETTE_SELECTORS = (
    re.compile(r':root\s*,\s*:root\[data-theme="light"\]'),
    re.compile(r':root\[data-theme="dark"\]'),
    re.compile(r'@media\s*\(prefers-color-scheme:\s*dark\)'),
)


def _palette_spans(css):
    """Индексы [start, end) блоков определения палитры (:root-темы и @media prefers-color-scheme)."""
    spans = []
    for rx in _PALETTE_SELECTORS:
        m = rx.search(css)
        assert m, f"блок палитры не найден: {rx.pattern}"
        b = css.find("{", m.end())
        assert b != -1, "нет открывающей скобки"
        depth = 0
        j = b
        while j < len(css):
            if css[j] == "{":
                depth += 1
            elif css[j] == "}":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        assert depth == 0, "не закрыта скобка блока палитры"
        spans.append((m.start(), j + 1))
    return spans


def _outside_text(css, spans):
    out = []
    prev = 0
    for s, e in spans:
        out.append(css[prev:s])
        prev = e
    out.append(css[prev:])
    return "".join(out)


def test_ENV38_no_literal_colors_outside_palette():
    """В app.css/html-output.css нет литералов #fff/#000/white/black вне блоков определения палитры."""
    for path in (("env", "css", "app.css"), ("env", "css", "html-output.css")):
        css = _src(*path)
        spans = _palette_spans(css) if path[-1] == "app.css" else []
        outside = _outside_text(css, spans)
        bad = []
        for m in FORBIDDEN.finditer(outside):
            lineno = outside[:m.start()].count("\n") + 1
            bad.append(f"строка {lineno}: {m.group(0)!r}")
        assert not bad, f"{'/'.join(path)}: литералы цвета вне палитры: {bad}"


# ---------------------------------------------------------------- ENV-58 (ENV-11)

def _about_source_line(readme_text):
    """Первая строка README, из которой строится `about` (зеркало env._lesson_about без обрезки)."""
    for line in readme_text.split("\n"):
        s = line.strip()
        if not s or s.startswith("#") or s.startswith("> **Курс:**"):
            continue
        return s
    return ""


def test_ENV58_about_not_truncated_mid_word(built_site):
    """Описание занятия на главной не обрывается посреди слова.

    `about` строится _first_sentence() по границе слова. На данных манифеста: если описание
    обрезано (заканчивается «…»), то обрезанный префикс — начало полного первого предложения,
    и символ полного предложения сразу после префикса — пробел/конец, а не буква (иначе слово
    разорвано).
    """
    manifest = _manifest(built_site)
    for l in manifest["lessons"]:
        about = l["about"]
        assert isinstance(about, str) and about.strip(), l["slug"]
        readme = (ROOT / l["folder"] / "README.md").read_text(encoding="utf-8").replace("\r\n", "\n")
        full = env._first_sentence(_about_source_line(readme), 10 ** 6)
        assert full, l["slug"]
        if about.endswith("…"):
            base = about[:-1]
            assert base, l["slug"]
            assert full.startswith(base), (l["slug"], about, full)
            nxt = full[len(base):len(base) + 1]
            assert not nxt or nxt.isspace(), (l["slug"], about, repr(nxt))
        else:
            assert about == full, (l["slug"], about, full)
