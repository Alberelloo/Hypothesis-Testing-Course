"""Тесты ENV-01 (M1a): «Лекторий» — бандл, модель слайдов, рендер без исполнения.

Спека specs/ENV-01.md. Только stdlib + pytest + фикстура built_site (второй прогон сборки —
только ENV-01-D). env/build.py загружается importlib из ROOT/env/build.py; ноутбук — json.loads.
Браузер и Node не запускаются. В файле нет строковых литералов, начинающихся с каталога сборки
(инварианты Q10): каталог сборки доступен только как built_site.out.
"""
import ast
import hashlib
import importlib.util
import json
import re
import subprocess
from html.parser import HTMLParser
from pathlib import Path
from types import SimpleNamespace

import pytest

from exec_helpers import ROOT, build_site


def _load_env_build():
    spec = importlib.util.spec_from_file_location("env_build", str(ROOT / "env" / "build.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


env = _load_env_build()


# ---------------------------------------------------------------- helpers

def _env_dir(site):
    return site.out / "env"


def _all_lessons(site):
    return json.loads((_env_dir(site) / "manifest.json").read_text(encoding="utf-8"))["lessons"]


def _nb(lesson):
    return json.loads((ROOT / lesson["folder"] / lesson["notebook"]["name"]).read_text(encoding="utf-8"))


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def _tree(d):
    d = Path(d)
    return {p.relative_to(d).as_posix(): p.read_bytes() for p in sorted(d.rglob("*")) if p.is_file()}


def _md(src, **meta):
    return {"cell_type": "markdown", "source": src.splitlines(True) or [src], "metadata": meta, "id": "x"}


def _code(src, **meta):
    cell = {"cell_type": "code", "source": src.splitlines(True) or [src], "metadata": meta, "id": "c"}
    cell.setdefault("outputs", [])
    return cell


# ---------------------------------------------------------------- ENV-1

def test_ENV1_notebooks_byte_for_byte(built_site):
    lessons = _all_lessons(built_site)
    assert len(lessons) == 24
    assert sum(1 for l in lessons if l["kind"] == "theory") == 17
    assert sum(1 for l in lessons if l["kind"] == "practice") == 7

    env_dir = _env_dir(built_site)
    paths = set()
    for l in lessons:
        src = ROOT / l["folder"] / l["notebook"]["name"]
        assert src.is_file(), l["folder"]
        dst = env_dir / l["notebook"]["path"]
        assert dst.is_file(), l["notebook"]["path"]
        assert _sha256(dst) == _sha256(src) == l["notebook"]["sha256"], l["id"]
        paths.add((ROOT / l["folder"] / l["notebook"]["name"]).relative_to(ROOT).as_posix())

    tree = set()
    for course_dir in (p for p in ROOT.iterdir() if p.is_dir() and re.match(r"^\d\. ", p.name)):
        for folder in course_dir.iterdir():
            if not folder.is_dir():
                continue
            for nb in folder.glob("*.ipynb"):
                if nb.name in ("lecture.ipynb", "practice.ipynb"):
                    tree.add(nb.relative_to(ROOT).as_posix())
    assert paths == tree


# ---------------------------------------------------------------- ENV-2

def test_ENV2_slide_structure(built_site):
    env_dir = _env_dir(built_site)
    for l in _all_lessons(built_site):
        assert l["slides"] >= 1, l["id"]
        assert len(l["cell_ids"]) == l["cells"], l["id"]
        assert l["split"] in ("auto", "marked"), l["id"]

        data = json.loads((env_dir / l["data"]["path"]).read_text(encoding="utf-8"))
        assert _sha256(env_dir / l["data"]["path"]) == l["data"]["sha256"], l["id"]
        assert _sha256(env_dir / l["notes"]["path"]) == l["notes"]["sha256"], l["id"]

        idx = [c["i"] for c in data["cells"]]
        assert idx == list(range(l["cells"])), l["id"]

        seen = {}
        for s in data["slides"]:
            for i in s["cells"]:
                assert i not in seen, (l["id"], i)
                seen[i] = s["n"]
            for i in s["notes"]:
                assert i not in seen, (l["id"], i)
                seen[i] = s["n"]
        for c in data["cells"]:
            if c["role"] == "skip":
                assert c["i"] not in seen, (l["id"], c["i"])
            else:
                assert c["i"] in seen, (l["id"], c["i"])
                assert c["slide"] == seen[c["i"]], (l["id"], c["i"])

        for s in data["slides"]:
            assert len(s["cells"]) >= 1, (l["id"], s["n"])
        assert len(data["slides"]) == l["slides"], l["id"]


# ---------------------------------------------------------------- ENV-3

def test_ENV3_corpus_split_matches_markers(built_site):
    for l in _all_lessons(built_site):
        nb = _nb(l)
        has_slide = any(
            isinstance((c.get("metadata") or {}).get("slideshow"), dict)
            and (c.get("metadata") or {}).get("slideshow").get("slide_type") == "slide"
            for c in nb["cells"]
        )
        assert (l["split"] == "marked") == has_slide, l["id"]


def test_ENV3_synthetic_auto_and_marked():
    nb = {"cells": [_md("# A"), _md("text"), _md("## B")]}
    r = env.split_slides(nb)
    assert r["split"] == "auto"
    assert len(r["slides"]) == 2
    assert r["slides"][0]["cells"] == [0, 1]
    assert r["slides"][1]["cells"] == [2]

    nb2 = {"cells": [_md("# A"), _md("text", slideshow={"slide_type": "slide"}), _md("## B")]}
    r2 = env.split_slides(nb2)
    assert r2["split"] == "marked"
    assert len(r2["slides"]) == 2
    assert r2["slides"][0]["cells"] == [0]  # немаркированный пролог
    assert r2["slides"][1]["cells"] == [1, 2]  # заголовок в marked слайд не начинает


def test_ENV3_setext_and_indent_not_headers():
    nb = {"cells": [_md("==="), _md("    # title"), _md("# Real")]}
    r = env.split_slides(nb)
    assert r["split"] == "auto"
    assert len(r["slides"]) == 2
    assert r["slides"][0]["cells"] == [0, 1]
    assert r["slides"][1]["cells"] == [2]


def test_ENV3_subslide_parent():
    nb = {"cells": [_md("# A"), _md("x", slideshow={"slide_type": "subslide"}), _md("y")]}
    r = env.split_slides(nb)
    assert len(r["slides"]) == 2
    assert r["slides"][0]["kind"] == "slide" and r["slides"][0]["parent"] is None
    assert r["slides"][1]["kind"] == "subslide"
    assert r["slides"][1]["parent"] == r["slides"][0]["n"]


def test_ENV3_build_errors():
    with pytest.raises(env.BuildError):  # notes на code-ячейке
        env.split_slides({"cells": [_md("# A"), _code("x = 1", slideshow={"slide_type": "notes"})]})
    with pytest.raises(env.BuildError):  # notes до первого слайда
        env.split_slides({"cells": [_md("n", slideshow={"slide_type": "notes"})]})
    with pytest.raises(env.BuildError):  # пустой слайд (метка slide на raw-ячейке)
        env.split_slides({"cells": [
            {"cell_type": "raw", "source": ["x"], "metadata": {"slideshow": {"slide_type": "slide"}}, "id": "r"},
            _md("# B", slideshow={"slide_type": "slide"}),
        ]})
    with pytest.raises(env.BuildError):  # slide_type вне закрытого множества
        env.split_slides({"cells": [_md("# A", slideshow={"slide_type": "bogus"})]})
    with pytest.raises(env.BuildError):  # lecture.code вне закрытого множества
        env.split_slides({"cells": [_code("x = 1", lecture={"code": "nope"})]})
    with pytest.raises(env.BuildError):  # lecture.run вне закрытого множества
        env.split_slides({"cells": [_code("x = 1", lecture={"run": "nope"})]})


# ---------------------------------------------------------------- ENV-4

def test_ENV4_notes_skip_have_no_source(built_site):
    env_dir = _env_dir(built_site)
    for l in _all_lessons(built_site):
        data = json.loads((env_dir / l["data"]["path"]).read_text(encoding="utf-8"))
        for c in data["cells"]:
            if c["role"] in ("notes", "skip") and not c.get("slides_only"):
                # VIS-30: slides-only skip (role=skip + slides_only=true) несёт source/outputs для колоды;
                # обычные notes/skip — без source/outputs, как прежде (ENV-4).
                assert "source" not in c, (l["id"], c["i"])
                assert "outputs" not in c, (l["id"], c["i"])


def test_ENV4_notes_verbatim_only_in_notes_file(built_site):
    env_dir = _env_dir(built_site)
    for l in _all_lessons(built_site):
        nb = _nb(l)
        data = json.loads((env_dir / l["data"]["path"]).read_text(encoding="utf-8"))
        notes = json.loads((env_dir / l["notes"]["path"]).read_text(encoding="utf-8"))
        for c in data["cells"]:
            if c["role"] == "notes":
                src = "".join(nb["cells"][c["i"]].get("source", []))
                assert notes["notes"][str(c["i"])] == src, l["id"]


def test_ENV4_synthetic_notes_via_build(tmp_path):
    nb = {"cells": [
        _md("# A"),
        _md("заметка ведущего", slideshow={"slide_type": "notes"}),
        _md("скрыто", slideshow={"slide_type": "skip"}),
    ]}
    folder = tmp_path / "x"
    folder.mkdir()
    nbpath = folder / "lecture.ipynb"
    nbpath.write_text(json.dumps(nb, ensure_ascii=False), encoding="utf-8")
    readme = folder / "README.md"
    readme.write_text("# X\n\n> **Курс:** Тест · **Время:** 1.5 ч\n", encoding="utf-8")

    lesson = SimpleNamespace(id="9.99", slug="x99", kind="theory", course_no=9, number=99,
                             title="X", rel="x", folder=folder, notebook=nbpath, readme=readme)
    out = tmp_path / "out"
    env.build_bundle([(9, folder, [lesson])], out)

    data = json.loads((out / "env" / "data" / "x99.json").read_text(encoding="utf-8"))
    notes = json.loads((out / "env" / "notes" / "x99.json").read_text(encoding="utf-8"))
    by_i = {c["i"]: c for c in data["cells"]}
    assert "source" not in by_i[1] and "outputs" not in by_i[1]  # notes
    assert "source" not in by_i[2] and "outputs" not in by_i[2]  # skip
    assert notes["notes"]["1"] == "заметка ведущего"
    assert (out / "env" / "notebooks" / "x99" / "lecture.ipynb").is_file()


def _js_imports(path):
    text = path.read_text(encoding="utf-8")
    out = set()
    for m in re.finditer(r"(?:from\s*|import\s*)['\"]([^'\"]+)['\"]", text):
        out.add(m.group(1))
    return out


def _graph_reaches(js_dir, start, target):
    seen = set()
    stack = [start]
    while stack:
        cur = stack.pop()
        if cur == target:
            return True
        if cur in seen:
            continue
        seen.add(cur)
        for imp in _js_imports(js_dir / cur):
            if imp.endswith(".js") and (js_dir / imp.replace("./", "")).is_file():
                stack.append(imp.replace("./", ""))
    return False


def test_ENV4_import_graph_notes_only_presenter():
    js_dir = ROOT / "env" / "js"
    readers = [p.name for p in js_dir.glob("*.js") if "notes/" in p.read_text(encoding="utf-8")]
    assert readers == ["notes.js"]

    for entry in ("read.js", "index.js", "audience.js"):
        assert not _graph_reaches(js_dir, entry, "notes.js"), entry
    assert _graph_reaches(js_dir, "presenter.js", "notes.js")


# ---------------------------------------------------------------- ENV-01-A

class _AttrCollector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.values = []

    def handle_starttag(self, tag, attrs):
        for name, val in attrs:
            if name in ("src", "href", "poster", "srcset", "action") and val:
                self.values.append(val)


def test_ENV01A_html_no_external_urls(built_site):
    env_dir = _env_dir(built_site)
    for html in env_dir.glob("**/*.html"):
        p = _AttrCollector()
        p.feed(html.read_text(encoding="utf-8"))
        for v in p.values:
            assert not v.startswith(("http://", "https://", "//")), f"{html}: {v}"


def test_ENV01A_css_js_no_external(built_site):
    env_dir = _env_dir(built_site)
    for p in list((env_dir / "css").glob("**/*")) + list((env_dir / "js").glob("**/*")):
        if not p.is_file():
            continue
        text = p.read_text(encoding="utf-8")
        assert "http://" not in text and "https://" not in text, p.name
        assert "@import" not in text, p.name
        for m in re.finditer(r"url\(([^)]*)\)", text):
            assert "http" not in m.group(1), p.name


def _no_urls(obj, path=""):
    """Нет http(s):// вне ключей source/outputs/passport/title (title — подстрока source)."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("source", "outputs", "passport", "title"):
                continue
            _no_urls(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            _no_urls(v, f"{path}[{i}]")
    elif isinstance(obj, str):
        assert "http://" not in obj and "https://" not in obj, f"{path}: {obj!r}"


def test_ENV01A_manifest_data_no_urls(built_site):
    env_dir = _env_dir(built_site)
    _no_urls(json.loads((env_dir / "manifest.json").read_text(encoding="utf-8")), "manifest")
    for p in (env_dir / "data").glob("*.json"):
        _no_urls(json.loads(p.read_text(encoding="utf-8")), p.name)


def test_ENV01A_vendor_json(built_site):
    env_dir = _env_dir(built_site)
    vj = json.loads((env_dir / "vendor" / "vendor.json").read_text(encoding="utf-8"))
    listed = set()
    for e in vj:
        f = env_dir / "vendor" / e["file"]
        assert f.is_file(), e["file"]
        assert _sha256(f) == e["sha256"], e["file"]
        listed.add(e["file"].replace("\\", "/"))
    actual = set()
    for p in (env_dir / "vendor").rglob("*"):
        if p.is_file() and p.name != "vendor.json":
            actual.add(p.relative_to(env_dir / "vendor").as_posix())
    assert actual == listed


# ---------------------------------------------------------------- ENV-01-B

def test_ENV01B_source_outputs_verbatim(built_site):
    env_dir = _env_dir(built_site)
    for l in _all_lessons(built_site):
        nb = _nb(l)
        data = json.loads((env_dir / l["data"]["path"]).read_text(encoding="utf-8"))
        assert l["cell_ids"] == [c.get("id") for c in nb["cells"]], l["id"]
        for c in data["cells"]:
            i = c["i"]
            src = "".join(nb["cells"][i].get("source", []))
            if c["role"] in ("notes", "skip"):
                continue
            assert c["source"] == src, (l["id"], i)
            assert c["outputs"] == env.clean_outputs(nb["cells"][i].get("outputs", [])), (l["id"], i)
        for c in nb["cells"]:
            md = c.get("metadata") or {}
            sw = md.get("slideshow")
            if isinstance(sw, dict) and "slide_type" in sw:
                assert sw["slide_type"] in ("slide", "subslide", "fragment", "skip", "notes"), l["id"]
            lec = md.get("lecture")
            if isinstance(lec, dict):
                if "code" in lec:
                    assert lec["code"] in ("show", "collapse", "hide"), l["id"]
                if "run" in lec:
                    assert lec["run"] in ("auto", "manual"), l["id"]


# ---------------------------------------------------------------- ENV-01-C

CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
       "img-src 'self' data: blob:; font-src 'self'; connect-src 'self' ws://127.0.0.1:* http://127.0.0.1:*; "
       "object-src 'none'; base-uri 'none'")


def test_ENV01C_scaffold(built_site):
    env_dir = _env_dir(built_site)
    for name in ("index.html", "read.html", "audience.html", "presenter.html"):
        text = (env_dir / name).read_text(encoding="utf-8")
        assert CSP in text, name
        assert not re.search(r"<script(?![^>]*\bsrc=)[^>]*>", text), name
        assert not re.search(r"\son\w+\s*=", text), name

    for p in (env_dir / "js").glob("*.js"):
        assert "import(" not in p.read_text(encoding="utf-8"), p.name

    docs = built_site.out / "docs"
    assert not (env_dir / "manifest.json").resolve().is_relative_to(docs.resolve())
    assert not docs.resolve().is_relative_to((env_dir / "manifest.json").resolve().parent)

    vendor = env_dir / "vendor"
    assert (vendor / "markdown-it" / "markdown-it.min.js").is_file()
    assert (vendor / "katex" / "katex.min.js").is_file()
    assert (vendor / "katex" / "katex.min.css").is_file()
    assert (vendor / "plotly" / "plotly.min.js").is_file()


# ---------------------------------------------------------------- ENV-01-D

def test_ENV01D_reproducible(built_site, tmp_path):
    dest = tmp_path / "second"
    proc = build_site(ROOT, dest=dest)
    assert proc.proc.returncode == 0, proc.proc.stderr[-2000:]
    a = _tree(_env_dir(built_site))
    b = _tree(dest / "env")
    assert set(a) == set(b)
    for rel in a:
        assert a[rel] == b[rel], rel


# ---------------------------------------------------------------- ENV-01-E

def _git(*args):
    r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=str(ROOT),
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise RuntimeError(r.stderr)
    return r.stdout.strip()


def _env_base():
    for line in _git("log", "--reverse", "--format=%H%x1f%s").splitlines():
        h, subj = line.split("\x1f", 1)
        if subj.startswith("ENV-01:"):
            return _git("rev-parse", h + "^")
    pytest.skip("нет коммитов с темой «ENV-01:», BASE не определён")


ALLOWED_RX = [
    r"^site/build_site\.py$",
    r"^env/",
    r"^tests/test_ENV01\.py$",
    r"^tests/test_ENV02\.py$",
    r"^tests/test_ENV02c\.py$",
    r"^tests/requirements-tests\.txt$",
    r"^\.gitignore$",
    r"^reports/.*ENV-01.*\.md$",
    r"^reports/.*ENV-02.*\.md$",
    r"^reports/.*ENV-05.*\.md$",
    r"^reports/cycles/ENV-01-.*\.json$",
    r"^reports/cycles/ENV-02-.*\.json$",
    r"^reports/.*ENV-10.*\.md$",
    r"^reports/.*ENV-12.*\.md$",
    r"^reports/.*ENV-?10.*\.md$",
    r"^reports/.*ENV-series.*\.md$",
    r"^reports/tester-media-audit\.md$",
    r"^docs/design/README\.md$",
    # GLM-очередь: отдельный список поручений владельца курса (docs/GLM-QUEUE.md)
    r"^docs/GLM-QUEUE\.md$",
    # GLM-01 (презентация к лекции 02) отклонена заказчиком и удалена 2026-12-16:
    # пути удалённых файлов всё равно видны в diff base..HEAD — фиксируем их удаление.
    r"^build_presentation/glm/",
    r"^reports/glm01-presentation\.md$",
    # GLM-02: исследование переходов между блоками «Лектория» — документ и отчёт
    r"^docs/design/block-transitions\.md$",
    r"^reports/glm02-block-transitions\.md$",
    # ENV-49: раздел «Карта репозитория» и строка про кодировку имён в README.md
    r"^README\.md$",
    r"^docs/design/.*\.(docx|pdf|md)$",
    r"^docs/HANDOFF\.md$",
    r"^dsh/plugins/course-pipeline/cordis\.patch\.yml$",
    r"^figures/",
    r"^reports/.*ENV-09.*\.md$",
    r"^tests/test_ENV09\.py$",
    r"^tests/test_B01\.py$",
    r"^tests/exec_helpers\.py$",
    r"^1\. Дизайн и анализ экспериментов/06[^/]*/lecture\.ipynb$",
    r"^1\. Дизайн и анализ экспериментов/0[1-57-9][^/]*/lecture\.ipynb$",
    r"^1\. Дизайн и анализ экспериментов/1[0-7][^/]*/lecture\.ipynb$",
    r"^env/scripts/",
    r"^env/requirements-kernel\.txt$",
    r"^reports/.*ENV-02c.*\.md$",
    r"^specs/ENV-09\.md$",
    r"^specs/ENV-21\.md$",
    # ENV-21 (предрасчитанная интерактивность): тест и отчёты кода/тестера; figures/ и specs/ покрыты выше.
    r"^tests/test_ENV21\.py$",
    r"^reports/.*ENV-21.*\.md$",
    r"^specs/ENV-20\.md$",
    r"^docs/decisions/0036-.*\.md$",
    r"^reports/.*ENV-11.*\.md$",
    r"^tests/test_ENV10\.py$",
    r"^tests/test_ENV11\.py$",
    r"^specs/ENV-10\.md$",
    r"^specs/ENV-11\.md$",
    r"^specs/ENV-01\.md$",
    r"^specs/ENV-02\.md$",
    r"^specs/ENV-06\.md$",
    r"^specs/ENV-08\.md$",
    r"^tests/test_ENV06\.py$",
    r"^reports/.*ENV-06.*\.md$",
    r"^reports/cycles/ENV-06-.*\.json$",
    r"^tests/test_ENV07\.py$",
    r"^reports/.*ENV-07.*\.md$",
    r"^reports/cycles/ENV-07-.*\.json$",
    r"^docs/PROGRESS\.md$",
    r"^IMPROVEMENT-BACKLOG\.md$",
    r"^docs/decisions/0034-.*\.md$",
    r"^docs/decisions/0035-.*\.md$",
    r"^docs/decisions/0037-.*\.md$",
    r"^docs/decisions/0041-.*\.md$",
    r"^docs/decisions/0042-.*\.md$",
    r"^docs/decisions/0044-.*\.md$",
    r"^reports/coder-ENV-46\.md$",
    r"^reports/coder-ENV-44\.md$",
    r"^reports/coder-ENV-45\.md$",
    r"^reports/coder-ENV-47\.md$",
    r"^tests/test_ENV44\.py$",
    r"^tests/test_ENV45\.py$",
    r"^tests/test_ENV46\.py$",
    r"^tests/test_ENV47\.py$",
    r"^docs/decisions/0043-.*\.md$",
    r"^specs/ENV-34\.md$",
    r"^docs/decisions/0040-.*\.md$",
    r"^tests/test_ENV23\.py$",
    r"^reports/.*ENV-23.*\.md$",
    # ENV-18 (поячеечный профиль лимитов, ADR 0036 D9): тест и отчёты; figures/ (timeouts.json, build.py,
    # runner.py, README, артефакты л10) покрыты строкой `^figures/` выше.
    r"^tests/test_ENV18\.py$",
    r"^reports/.*ENV-18.*\.md$",
    r"^docs/design/product-architecture\.md$",
    r"^env/practice\.py$",
    r"^tests/test_ENV08\.py$",
    r"^reports/.*ENV-08.*\.md$",
    r"^1\. Дизайн и анализ экспериментов/П5[^/]*/practice\.ipynb$",
    r"^1\. Дизайн и анализ экспериментов/П[0-9][^/]*/data/[^/]*\.(?:csv|json)$",
    # ENV-13 (медиа markdown в «Лектории»): тест, отчёт, пара тем GIF лекции 10 и её генератор.
    r"^tests/test_ENV13\.py$",
    r"^reports/.*ENV-13.*\.md$",
    r"^1\. Дизайн и анализ экспериментов/10[^/]*/assets/make_figures\.py$",
    r"^1\. Дизайн и анализ экспериментов/10[^/]*/assets/[^/]*\.gif$",
    r"^tests/test_V13\.py$",   # ENV-13: белый список V13 пополнен парой тем того же GIF
    # ENV-V1-fix: подсчёт растровых выводов корпуса после SVG-фигур ENV-58.
    r"^tests/test_V1\.py$",
    r"^reports/coder-ENV-V1-fix\.md$",
    # ENV-14 (живой интерактив в «Лектории»): тест и отчёт кода.
    r"^tests/test_ENV14\.py$",
    r"^reports/.*ENV-14.*\.md$",
    # ENV-15 (отступы вложенных списков в markdown): тест и отчёты; ноутбуки 01, 13, 16 покрыты строками выше.
    r"^tests/test_ENV15\.py$",
    r"^reports/.*ENV-15.*\.md$",
    # ENV-20 (один режим «Читать» + устойчивый запуск ядра): тест и отчёт кода; правки env/, tests/test_ENV01.py
    # и tests/test_ENV07.py покрыты строками выше.
    r"^tests/test_ENV20\.py$",
    r"^reports/.*ENV-20.*\.md$",
    # ENV-17 (numcheck: подтверждает только результат, не логи и не repr виджетов): сам модуль, тест и отчёты;
    # tests/README.md покрыт строкой ENV-09d-fix ниже.
    r"^tests/numcheck\.py$",
    r"^tests/test_ENV17\.py$",
    r"^reports/.*ENV-17.*\.md$",
    # ENV-09d-fix: база тестов под ENV-09 — поздняя правка cell-002 (л17) и белые списки.
    r"^tests/test_B07c\.py$",
    r"^tests/test_V5\.py$",
    r"^tests/README\.md$",
    # ENV-09e (ADR 0036 D7/D8): перевыполнение семинаров — practice.ipynb П1, П2, П3, П4, П6, П7 (44c4ac6, 9d6b609,
    # ad28436, 3ea4960, 53c4dc0, ae33f09; П5 уже покрыт строкой ENV-08); сторожа под перевыполнение (ede2a1f — LATER_EDITS
    # в Q17 и правило ENV-60 для ядра AI-04) и база тестов ENV-09e-fix. Фигуры p1…p7 и отчёты ENV-09e покрыты строками
    # `^figures/` и `.*ENV-09.*\.md$` выше — отдельных строк не нужно.
    r"^1\. Дизайн и анализ экспериментов/П[1-7][^/]*/practice\.ipynb$",
    r"^tests/test_Q17\.py$",
    r"^tests/test_AI_core_untouched\.py$",
    # ENV-22 (ADR 0040): anywidget для FigureWidget л10 — ADR, отчёт; пины, runner, кадры л10 и манифесты
    # (переклейка ключей) покрыты строками `^tests/requirements-tests\.txt$` и `^figures/` выше.
    r"^reports/.*ENV-22.*\.md$",
    # ENV-23 (plotly не теряется при AMD/require.js): тест и отчёты; правки env/ покрыты строкой `^env/`.
    # ENV-26 (чтение без запуска ячеек — решение заказчика 2026-12-11): тест и отчёты; правки env/ покрыты
    # строкой `^env/` выше.
    r"^tests/test_ENV26\.py$",
    r"^reports/.*ENV-26.*\.md$",
    r"^reports/.*ENV-27.*\.md$",
    r"^reports/.*ENV-45.*\.md$",
    r"^reports/.*ENV-28.*\.md$",
    r"^reports/tester-ENV-25-28\.md$",
    r"^reports/course-review-lectures\.md$",
    r"^reports/audit-practices-data\.md$",
    r"^reports/coder-ENV-31\.md$",
    r"^reports/coder-ENV-32\.md$",
    r"^reports/coder-ENV-33\.md$",
    r"^tests/test_ENV31\.py$",
    r"^tests/test_ENV32\.py$",
    r"^tests/test_ENV33\.py$",
    r"^reports/review-verify-top5\.md$",
    r"^reports/coder-ENV-08b\.md$",
    r"^reports/coder-ENV-08-fix3\.md$",
    r"^reports/reviewer-ENV-08a-fix\.md$",
    r"^tests/test_ENV27\.py$",
    r"^tests/test_ENV28\.py$",
    # ENV-25 / ENV-25b (база тестов под перевыполнение ENV-09, остаток таблицы «Не закрыто» ENV-09): поимённые записи
    # поздних правок в тестах, общий помощник tests/later_edits.py, отчёты кодера. Ноутбуки, env/ и figures/ не трогают.
    r"^tests/later_edits\.py$",
    r"^tests/test_B04\.py$",
    r"^tests/test_Q05\.py$",
    r"^tests/test_Q15\.py$",
    r"^tests/test_Q16\.py$",
    r"^tests/test_B13_P5\.py$",
    r"^tests/test_B14a\.py$",
    r"^tests/test_AI_12\.py$",
    r"^tests/test_AI_24_parity\.py$",
    r"^tests/test_AI_28\.py$",
    r"^tests/test_AI_30\.py$",
    r"^tests/test_AI_31\.py$",
    r"^reports/coder-ENV-25b?\.md$",
    # ENV-08b (практики в чтении: подсветка самостоятельной работы и скрытое решение): тест задачи.
    r"^tests/test_ENV08b\.py$",
    # ENV-29a (правки л02, л10, л14, л16 по подтверждённым находкам ревизии): отчёт кодера; ноутбуки лекций
    # и figures/ покрыты строками выше, tests/test_ENV01.py — строкой в начале списка.
    r"^reports/.*ENV-29.*\.md$",
    # ENV-29c (ловушка усечения τ² в л16 показана кодом): тест задачи; ноутбук л16 и figures/ покрыты строками выше.
    r"^tests/test_ENV29c\.py$",
    # ENV-32 (главная «Лектория»: боковое оглавление вместо списка блоков, оформление палитрой): тест и отчёты;
    # env/ покрыт строками выше.
    r"^reports/.*ENV-32.*\.md$",
    # ENV-33 (фильтр технического шума в выводах «Лектория»): тест и отчёты; env/ и tests/test_ENV06.py
    # (счётчик ENV-19 по происхождению) покрыты строками выше.
    r"^reports/.*ENV-33.*\.md$",
    # ENV-31 (один интерактивный график вместо пары «статичный + интерактивный», метка «эталон» на ползунке):
    # тест и отчёты задачи; env/ покрыт строками выше.
    r"^reports/.*ENV-31.*\.md$",
    # ENV-35 (тексты ноутбуков без обещаний скрытой ENV-31 статичной версии): отчёт кодера; ноутбук л12
    # и figures/l12/manifest.json (только notebook_sha256/cache_key) покрыты строками выше.
    r"^reports/.*ENV-35.*\.md$",
    # ENV-40 (оглавление чтения соответствует структуре занятия: первый ATX-заголовок ячейки вне кода и $$,
    # глубина относительно структуры; л01 ячейка 62 #### -> ###): тесты задачи, отчёт кодера и аудит оглавлений;
    # ноутбук л01, env/ и figures/l01/manifest.json (notebook_sha256/cache_key) покрыты строками выше,
    # tests/test_ENV06.py (правило уровней ENV-18) — строкой в начале списка.
    r"^tests/test_ENV40\.py$",
    r"^tests/test_B05\.py$",
    r"^tests/test_ENV34a\.py$",
    r"^tests/test_ENV41\.py$",
    r"^reports/.*ENV-40.*\.md$",
    r"^reports/toc-audit\.md$",
    r"^reports/course-walkthrough-verify\.md$",
    # ENV-34a (формат каркаса practice-skeleton/2, валидатор, пилотный каркас): код kit-а с прокладкой импорта
    # practice_kit/ (каталог practice-kit/ не импортируется из-за дефиса), каркасы, тест и отчёт кодера.
    r"^practice-kit/",
    r"^practice_kit/",
    r"^reports/.*ENV-34a.*\.md$",
    # ENV-34b (DGP, сборщик комплекта из каркаса и кейса, LLM-стадия text): кейс, домен и код kit-а покрыты
    # строками `^practice-kit/` и `^practice_kit/` выше; сборка лежит в practice-kit/out/ и в git не попадает
    # (practice-kit/.gitignore); добавлены тест и отчёт кодера.
    r"^tests/test_ENV34b\.py$",
    r"^reports/.*ENV-34b.*\.md$",
    # ENV-34c (каркас П7 «Финальный кейс» на skeleton.toml и кейс e-commerce к нему): каркас и кейс покрыты
    # строкой `^practice-kit/` выше; сборка лежит в practice-kit/out/ и в git не попадает; тест и отчёт кодера.
    r"^tests/test_ENV34c_p7\.py$",
    r"^reports/.*ENV-34c.*\.md$",
    # ENV-34c (каркас П6 «Байесовские AB тесты» на skeleton.toml и кейс e-commerce к нему): аналогично П7 —
    # каркас и кейс покрыты строкой `^practice-kit/` выше, сборка в git не попадает; добавлен тест кодера.
    r"^tests/test_ENV34c_p6\.py$",
    r"^tests/test_ENV34c_p4\.py$",
    r"^tests/test_ENV34c_p3\.py$",
    r"^tests/test_ENV34c_p1\.py$",
    r"^tests/test_ENV34c_p5\.py$",
    # ENV-51 (переходы между блоками «Лектория», по GLM-02): тест и отчёт кодера.
    r"^tests/test_ENV51\.py$",
    # ENV-53: CI/Pages собирают сайт из репозитория читки; описание команд в README кита.
    r"^\.github/workflows/pages\.yml$",
    r"^tests/test_ENV53\.py$",
    r"^reports/coder-ENV-53\.md$",
    # ENV-54: отчёт настоящего ревью семи практик
    r"^reports/review-practices\.md$",
    # ENV-54-fix: тест D1/D3 и отчёт
    r"^tests/test_ENV54\.py$",
    r"^reports/coder-ENV-54-fix\.md$",
    r"^reports/coder-ENV-54-fix2\.md$",
    r"^reports/coder-ENV-51\.md$",
    # ENV-34d (реестры переноса учебных элементов П1–П7 в комплект: practice-kit/migration/** и архив сфер
    # practice-kit/examples/legacy-contexts.md покрыты строкой `^practice-kit/` выше): тест реестров и сводный отчёт.
    r"^tests/test_ENV34d\.py$",
    r"^reports/migration-ENV-34d\.md$",
    # ENV-34e-a (команды export/verify кита — репозиторий читки по export.json; practice-kit/** покрыт строкой
    # `^practice-kit/` выше): тест и отчёт кодера.
    r"^tests/test_ENV34e\.py$",
    r"^tests/test_ENV34e_b\.py$",
    r"^tests/test_ENV34e_c\.py$",
    r"^reports/coder-ENV-34e-c\.md$",
    r"^site/publish_reader\.py$",
    r"^reports/coder-ENV-34e-b\.md$",
    r"^reports/coder-ENV-34e-a\.md$",
    # ENV-41 (боковое оглавление главной шире и целиком в кадре без внутренней прокрутки): тест и отчёты;
    # env/ покрыт строкой `^env/` выше.
    r"^reports/.*ENV-41.*\.md$",
    # ENV-42c (дефекты 10, 11, 12 отчёта course-walkthrough-verify: binding-границы л10, термины и σ̂²_U л11,
    # н/д и мощность по методам л12): отчёт кодера; ноутбуки лекций и figures/ покрыты строками выше,
    # tests/test_ENV01.py — строкой в начале списка.
    r"^reports/coder-ENV-42c\.md$",
    # ENV-42a (дефекты 01, 03, 04 из §2A/2B отчёта course-walkthrough-verify: критерий Уэлча в diff_p, «%» вместо
    # «п.п.», тезис об устойчивости к выбросам, граница m0/m·α, «покрытие сопоставимо», подпись подвыборки):
    # отчёты кодера/тестера/ревьюера; ноутбуки лекций и figures/ покрыты строками выше.
    r"^reports/.*ENV-42a.*\.md$",
    # ENV-42b (дефекты л05, л07, л08, л09 из §2A отчёта course-walkthrough-verify: клип CTR и цена
    # винзоризации, ошибка M на расчётной выборке, пересечение в замкнутой процедуре, условия границы
    # Хёффдинга и первая граница O'Brien–Fleming): отчёт кодера; ноутбуки лекций и figures/ покрыты
    # строками выше, tests/test_ENV01.py — строкой в начале списка.
    r"^reports/coder-ENV-42b\.md$",
    # ENV-42d (дефекты л13, л14, л16, л17 из §2A/2B отчёта course-walkthrough-verify: δ в Monetization, калибровка
    # p_ppc и предупреждение вместо assert, числа uplift_panel, условие k≥3, srm_p с запланированными долями,
    # единое преобразование «хеш → число»): отчёт кодера; ноутбуки лекций и figures/ покрыты строками выше,
    # tests/test_ENV01.py, test_ENV17.py, test_B07c.py, test_V5.py — строками в начале списка.
    r"^reports/coder-ENV-42d\.md$",
    # ENV-43 (§2B отчёта course-walkthrough-verify: числа, цитируемые в тексте л02, л12, л13, должны печататься
    # в выводе ячейки, а не жить только в подписях графиков): отчёт кодера; ноутбуки лекций и figures/ покрыты
    # строками выше, tests/test_ENV01.py — строкой в начале списка.
    r"^reports/coder-ENV-43\.md$",
    r"^reports/coder-ENV-43-layer\.md$",
    # ENV-44 (выделение текста — палитрой темы, в тёмной теме не белым): тест и отчёт кодера; env/ (app.css)
    # и tests/test_ENV01.py (этот список) покрыты строками в начале списка.
    # ENV-46 (GIF-анимации лекций в теме, не на белом холсте): тест и отчёт кодера; инструмент перекраски палитры
    # figures/restyle_gif.py и артефакты figures/<slug>/ покрыты строкой `^figures/` выше, ноутбуки л01, л02, л04,
    # л06, л14 — строками выше; tests/test_ENV01.py (этот список) — строкой в начале списка.
    r"^reports/.*ENV-46.*\.md$",
    r"^1\. Дизайн и анализ экспериментов/(?:0[1246]|14)[^/]*/assets/[^/]*\.gif$",
    # ENV-47 (сетка интерактива в 20 равномерных точках вместо 9; вызовы с SVG-кадрами тяжелее 1,5 МиБ
    # пересняты PNG-парами): тест и отчёт кодера; figures/interact.json, figures/runner.py, figures/build.py,
    # figures/<slug>/** и tests/test_ENV21.py (сетка 9 → конфиг) покрыты строками выше, tests/test_ENV01.py
    # (этот список) — строкой в начале списка.
    # ENV-48 (л10 §3.1: статичный график сравнения методов убран из ноутбука, остался интерактив): тест и отчёт
    # кодера; ноутбук л10, figures/l10/** и tests/test_ENV01.py (этот список) покрыты строками выше.
    r"^tests/test_ENV48\.py$",
    r"^reports/coder-ENV-48\.md$",
    # ENV-50 (восстановление состояния объектов-генераторов вокруг съёмки кадров, инвариант ENV-151): тест и
    # отчёт кодера; figures/runner.py, figures/l10/** и tests/test_ENV01.py (этот список) покрыты строками выше.
    r"^tests/test_ENV50\.py$",
    r"^reports/coder-ENV-50\.md$",
    # ENV-47b (раскатка сетки 20 на все занятия: кадры и манифесты переклеены инструментом ENV-50): отчёт кодера;
    # figures/<slug>/** и figures/interact.json покрыты строкой `^figures/` выше, tests/test_ENV01.py
    # (этот список) — строкой в начале списка.
    r"^reports/coder-ENV-47b\.md$",
    # ENV-47c (концы ползунка в сетке кадров): отчёт кодера; figures/runner.py, figures/<slug>/**,
    # figures/interact.json и tests/test_ENV47.py покрыты строками выше.
    r"^reports/coder-ENV-47c\.md$",
    # ENV-36 (истина пилота П3 вынесена из данных ученика в data/truth_pilot.csv, который не попадает
    # в раздачу): тест и отчёт кодера; ноутбук семинара П3 — строкой nb_allowed ниже, figures/p3 —
    # строкой `^figures/` выше, tests/test_ENV01.py (этот список) — строкой в начале списка.
    r"^tests/test_ENV36\.py$",
    r"^reports/coder-ENV-36\.md$",
    r"^1\. Дизайн и анализ экспериментов/П3[^/]*/data/(?:pilot_stores\.csv|truth_pilot\.csv|generate_pilots\.py)$",
    # ENV-36-layer (слой правок П3 в стороже ядра: ячейка cell-041, pilot_stores.csv, новый truth_pilot.csv и
    # генератор зарегистрированы по sha256 содержимого): отчёт кодера слоя; tests/test_AI_core_untouched.py,
    # tests/README.md и docs/decisions/0042-*.md покрыты строками выше.
    r"^reports/coder-ENV-36-layer\.md$",
    # ENV-37a (схема данных практик, валидатор и конвертер старых файлов): тест задачи и отчёт кодера;
    # env/schema.py и env/schema_convert.py покрыты строкой `^env/` выше, env/practice.py — строкой ENV-08,
    # спека specs/ENV-37.md пришла коммитом архитектора до этой задачи (b6319ea).
    r"^specs/ENV-37\.md$",
    r"^specs/ENV-34e\.md$",
    r"^specs/ENV-55\.md$",
    r"^specs/ENV-56\.md$",
    r"^specs/ENV-57\.md$",
    r"^specs/ENV-58\.md$",
    r"^tests/test_ENV56\.py$",
    r"^tests/test_ENV57\.py$",
    r"^tests/test_ENV57c\.py$",
    # ENV-57a: боксы и типографика материалов лекций.
    r"^tests/test_ENV57a\.py$",
    # ENV-59: перевыпуск экспорта, сайт из репозитория читки, страница практик.
    r"^tests/test_ENV59\.py$",
    # ENV-60: паспорт «Курс: …» убран из README занятий исходника; слой и тесты.
    r"^1\. Дизайн и анализ экспериментов/[^/]+/README\.md$",
    r"^tests/test_ENV60\.py$",
    # ENV-61: горизонтальный скролл л01, предсуществующие красные, мелкие комментарии.
    r"^tests/test_ENV61\.py$",
    r"^reports/coder-ENV-61\.md$",
    r"^reports/coder-ENV-62\.md$",
    r"^reports/coder-ENV-63a\.md$",
    r"^reports/coder-ENV-63b\.md$",
    r"^reports/coder-ENV-63c\.md$",
    r"^reports/coder-ENV-64\.md$",
    r"^reports/coder-ENV-64b\.md$",
    # ENV-65: утечка опций pandas из AI-трека и независимость сборки кита от глобального состояния.
    r"^tests/test_ENV65\.py$",
    r"^reports/coder-ENV-65\.md$",
    # ENV-66: боксы — заголовки не забираются, формулы без скролла, цвета по назначению.
    r"^tests/test_ENV66\.py$",
    r"^reports/coder-ENV-66\.md$",
    r"^tests/test_ENV67\.py$",
    r"^reports/coder-ENV-67\.md$",
    # VIS (трек «Визуальный язык курса», мандат 2026-12-17): отчёты разведки — инвентарь визуализаций, карта
    # нарратива, аудит инфраструктуры стиля (черновики; IMPROVEMENT-BACKLOG.md и docs/PROGRESS.md — учётные файлы DoD).
    r"^reviews/visual-style/[^/]*\.md$",
    r"^ai-track/variants/common/nbexec\.py$",
    # ENV-63b: долг Q/V-трека — исправленные тесты.
    r"^tests/test_Q08\.py$",
    r"^tests/test_Q32\.py$",
    r"^tests/test_V8\.py$",
    # ENV-63c: долг AI-трека — пересобранные фикстуры и исправленные тесты.
    r"^tests/test_AI_08\.py$",
    r"^tests/test_AI_10\.py$",
    r"^tests/test_AI_29\.py$",
    r"^ai-track/fixtures/cases/p4-group/[^/]+/src/solution\.py$",
    r"^ai-track/fixtures/engine-p5/(README\.md|registry\.csv|keys/p5-group-clusters/v-[0-9a-f]{12}\.json)$",
    r"^ai-track/fixtures/variants-p4/(README\.md|registry\.csv|task\.json|keys/p4-group-sequential/v-[0-9a-f]{12}\.json|data/v-[0-9a-f]{12}/manifest\.json)$",
    r"^ai-track/variants/p4/(build\.py|README\.md)$",
    r"^tests/test_B10c\.py$",
    r"^tests/test_B10d\.py$",
    r"^tests/test_B11\.py$",
    r"^tests/test_B29\.py$",
    r"^tests/test_meta_structure\.py$",
    r"^reports/coder-ENV-60\.md$",
    r"^reports/coder-ENV-60-fix\.md$",
    r"^reports/coder-ENV-60-fix2\.md$",
    r"^reports/coder-ENV-59\.md$",
    r"^reports/coder-ENV-57a\.md$",
    # ENV-57b: кодовые ячейки в чтении свёрнуты по умолчанию.
    r"^tests/test_ENV57b\.py$",
    r"^reports/coder-ENV-57b\.md$",
    r"^reports/coder-ENV-57c\.md$",
    r"^reports/coder-ENV-57c-fix\.md$",
    r"^reports/coder-ENV-57c-fix2\.md$",
    r"^reports/audit-visualizations\.md$",
    r"^reports/coder-ENV-56a\.md$",
    # ENV-56b: экспорт и стенд под новые пути, README читателя без паспорта.
    r"^tests/test_ENV56b\.py$",
    r"^reports/coder-ENV-56b\.md$",
    r"^tests/linkcheck\.py$",
    r"^tests/test_ENV56c\.py$",
    r"^reports/coder-ENV-56c\.md$",
    r"^reports/coder-ENV-56a-layer\.md$",
    r"^reports/coder-ENV-58b\.md$",
    # ENV-58a: графики л02 «подглядывание» перерисованы в SVG; тест и отчёт.
    r"^tests/test_ENV58\.py$",
    r"^tests/test_ENV58b\.py$",
    r"^reports/coder-ENV-58a\.md$",
    r"^reports/coder-ENV-58c\.md$",
    r"^docs/decisions/0046-.*\.md$",
    r"^docs/decisions/0045-.*\.md$",
    r"^tests/test_ENV55\.py$",
    r"^reports/coder-ENV-55\.md$",
    r"^tests/test_ENV37\.py$",
    r"^reports/coder-ENV-37a\.md$",
    # ENV-37b (П5/П6 по единой схеме): тест задачи и отчёт кодера; data/** практик — строка
    # `П[0-9]/data/*.(csv|json)` выше, генераторы практик (`data/generate_data.py`, они пишут
    # схему и манифест) — новая строка `*.py` ниже, ноутбук П6 — строкой `П[1-7]/practice.ipynb`
    # выше, figures/p6/**, env/practice.py (манифест не едет в раздачу) — строками ^figures/ и ^env/.
    r"^tests/test_ENV37b\.py$",
    r"^reports/coder-ENV-37b\.md$",
    # ENV-37b: `tests/test_B13_P6.py` переписан по именам схемы (group/date/revenue_rub, длинный ключ,
    # манифест в data/), проверки чисел C1–C6 не ослаблены, но строки в белом списке 37b не было —
    # test_ENV01E был красным на HEAD. Строка добавлена ENV-37b-fix (одна запись на файл).
    r"^tests/test_B13_P6\.py$",
    # ENV-37b-layer (слой правок П6 в стороже ядра: ячейки practice.ipynb и файлы data/ зарегистрированы по
    # sha256 содержимого): отчёт кодера слоя; tests/test_AI_core_untouched.py, tests/README.md и
    # docs/decisions/0042-*.md покрыты строками выше.
    r"^reports/coder-ENV-37b-layer\.md$",
    # ENV-37b-fix (метрика без денег через манифест, идемпотентный конвертер): отчёт кодера;
    # env/schema*.py покрыты `^env/`, манифест и генератор П6 — строками data/** выше,
    # тесты ENV-37* — строками выше.
    r"^reports/coder-ENV-37b-fix\.md$",
    # ENV-37c (П2/П4/П7 по единой схеме: revenue_rub, converted, date, пустота events, истина в ключ):
    # тест задачи и отчёт кодера; data/** практик, генераторы и ноутбуки П2/П4/П7 покрыты строками
    # `П[0-9]/data/*.(csv|json|py)` и `П[1-7]/practice.ipynb` выше, figures/p2|p4|p7/** — строкой `^figures/`.
    r"^tests/test_ENV37c\.py$",
    r"^reports/coder-ENV-37c\.md$",
    # ENV-37c-fix (конвертер знает `truth.csv` П2/П4/П7: роль `truth`, длинный ключ не пересобирается,
    # `kind`/`unit` из файла): отчёт кодера; env/schema_convert.py покрыт `^env/`, тесты ENV-37* —
    # строками выше, `reports/coder-ENV-37c.md` не правился.
    r"^reports/coder-ENV-37c-fix\.md$",
    # ENV-37c-layer (слой правок П2/П4/П7 в стороже ядра: ячейки practice.ipynb, файлы data/ и счётчики
    # перевыполнения зарегистрированы по sha256 содержимого): отчёт кодера слоя; tests/test_AI_core_untouched.py,
    # tests/README.md и docs/decisions/0042-*.md покрыты строками выше.
    r"^reports/coder-ENV-37c-layer\.md$",
    # ENV-37d (П3 на синтетических данных единой схемы: генератор всей панели без сети, sales/stores
    # по словарю, ключ длинным форматом, ноутбук читает по схеме): тест задачи и отчёт кодера; data/** П3
    # (sales.csv, stores.csv, truth_pilot.csv, manifest.json) и генератор — строками `П[0-9]/data/*`
    # выше, ноутбук — `П[1-7]/practice.ipynb` (nb_allowed), figures/p3/** — строкой `^figures/`.
    r"^tests/test_ENV37d\.py$",
    r"^reports/coder-ENV-37d-p3\.md$",
    r"^1\. Дизайн и анализ экспериментов/П[0-9][^/]*/data/[^/]*\.py$",
    # ENV-37d (П1: синтетический журнал заказов генератором по единой схеме — events.csv, truth.csv длинным
    # ключом, manifest.json; ноутбук мигрировал на data/ и перевыполнен, числа в тексте — из выводов):
    # тест задачи и отчёт кодера; data/** П1 и генератор — строками выше, ноутбук — `П[1-7]/practice.ipynb`
    # (nb_allowed), figures/p1/** — строкой `^figures/`; README занятия (данные, обзор) — строка ниже.
    r"^tests/test_ENV37d_p1\.py$",
    r"^reports/coder-ENV-37d-p1\.md$",
    r"^1\. Дизайн и анализ экспериментов/П1[^/]*/README\.md$",
    # ENV-56a: README курса и завязанные тесты под структуру читателя.
    r"^1\. Дизайн и анализ экспериментов/README\.md$",
    r"^tests/hours_canon\.py$",
    r"^tests/ai_bank_helpers\.py$",
    r"^tests/test_B02[^\.]*\.py$",
    r"^tests/test_B03[^\.]*\.py$",
    r"^tests/test_B07a[^\.]*\.py$",
    r"^tests/test_B08[^\.]*\.py$",
    # ENV-37d-fix (роль panel и паспорт магазина в схеме, П1/П3 без исключений): отчёт кодера; env/schema*.py
    # покрыт `^env/`. ENV-37d (П3, финал: data_seed 2042, summer_gap, ρ = 0.7 — текст и числа по выводам):
    # README занятия (обзор, данные, источники); сам отчёт — `^reports/coder-ENV-37d-p3\.md$` выше.
    r"^reports/coder-ENV-37d-fix\.md$",
    r"^reports/coder-ENV-37d-p1-layer\.md$",
    r"^reports/coder-ENV-37d-p3-layer\.md$",
    # ENV-37d-fix2: AI-трек и тесты П3 после перехода на синтетику (генератор generate_data.py, сид 2042)
    r"^ai-track/generators\.toml$",
    r"^tests/test_AI_26\.py$",
    r"^tests/test_AI_27a\.py$",
    r"^tests/test_AI_27b\.py$",
    r"^tests/test_AI_24c\.py$",
    r"^reports/coder-ENV-37d-fix2\.md$",
    r"^1\. Дизайн и анализ экспериментов/П3[^/]*/README\.md$",
    # VIS-01 (ADR 0047, черновик): единый источник токенов design/tokens.json + генератор design/build_tokens.py;
    # потребители: три блока env/css/app.css и регион env/js/plotly-theme.js (покрыты `^env/`), figures/palette.py,
    # figures/style/*.mplstyle, figures/fix_dark_svg.py (покрыты `^figures/`); строка @token в site/extra.css;
    # ADR 0047, спека, тест с фикстурой, отчёты и циклы задачи; файлы хеша инструмента (restyle*.py, build.py), манифесты фигур
    # и tests/test_ENV46.py задача не трогает — байт-равны cb98712 (перевод restyle* на palette.py и переклей — VIS-02b).
    r"^design/",
    r"^site/extra\.css$",
    r"^docs/decisions/0047-.*\.md$",
    r"^specs/VIS-01\.md$",
    r"^tests/test_VIS01\.py$",
    r"^tests/fixtures/vis-01-.*\.json$",
    r"^reports/(coder|tester|reviewer)-VIS-01\.md$",
    r"^reports/cycles/VIS-01-.*\.json$",
    # VIS-09a (спека-черновик презентационного режима «Лектория», форма Б мандата 2026-12-17): спека на обсуждение с заказчиком;
    # факты по открытым вопросам ADR 0047 — reviews/visual-style/adr-0047-facts.md (покрыт строкой reviews/visual-style выше).
    r"^specs/VIS-09\.md$",
    # VIS-09a (закрытие 09a: тесты VIS-25/VIS-26, README, отчёт кодера; спека specs/VIS-09.md покрыта строкой выше).
    r"^tests/test_VIS09a\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-09a\.md$",
    r"^reports/cycles/VIS-09a-.*\.json$",
    # VIS-02 (типографика A, ADR 0047 D2–D3): вендоринг woff2/ttf, @font-face, --font/--mono, plotly font.*,
    # типоразмеры. env/ (vendor.json, vendor/fonts/*, app.css, plotly-theme.js), figures/ (fonts/*), design/
    # (tokens.json, build_tokens.py), tests/test_VIS01.py и tests/fixtures/vis-01-*.json покрыты строками выше.
    r"^specs/VIS-02\.md$",
    r"^tests/test_VIS02\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-02\.md$",
    r"^reports/cycles/VIS-02-.*\.json$",
    # VIS-02b (перевыгонка фигур под шрифт A + перевод restyle* на palette.py): фигурная часть шрифта и
    # палитры, TOOL_FILES += palette.py, переклей 24 манифестов. figures/ покрыт строкой `^figures/` выше;
    # tests/test_VIS01.py, tests/test_ENV46.py, tests/README.md — строками выше.
    r"^specs/VIS-02b\.md$",
    r"^tests/test_VIS02b\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-02b\.md$",
    r"^reports/cycles/VIS-02b-.*\.json$",
    # VIS-05 (машинный контроль фигур): тест, конфиг порогов/исключений, базовая линия, отчёт-артефакт, спека.
    # figures/** не правится (только читается); tests/README.md покрыт строкой выше.
    r"^specs/VIS-05\.md$",
    r"^tests/test_VIZ_figures\.py$",
    r"^tests/viz-figures-config\.json$",
    r"^tests/fixtures/viz-figures-baseline\.json$",
    r"^reports/viz-figures\.json$",
    r"^reports/(coder|tester|reviewer)-VIS-05\.md$",
    r"^reports/cycles/VIS-05-.*\.json$",
    # VIS-06 (пилот 06/07/09: замер + превью + решение; фигуры не перевыгоняются, ноутбуки не правятся):
    # figures/viz/* покрыт строкой `^figures/`; reports/viz-figures.json, tests/README.md — строками выше.
    r"^specs/VIS-06\.md$",
    r"^tests/test_VIS06\.py$",
    r"^tests/fixtures/viz-figures-pilot-baseline\.json$",
    r"^reports/(coder|tester|reviewer)-VIS-06\.md$",
    r"^reports/cycles/VIS-06-.*\.json$",
    # VIS-03 (библиотека архетипов course_viz + демо-ноутбук figures/viz/demo.ipynb): пакет верхнего уровня, спека,
    # тест; строки теста/отчётов добавляет кодер VIS-03; точечная правка nb_allowed — в спеке (первый некорпусный .ipynb).
    r"^specs/VIS-03\.md$",
    r"^course_viz/",
    # VIS-04 (скилл visual-design и подключение к ролям: ассеты трёх ролей и skill.md плагина,
    # CLAUDE.md §9, README плагина/dsh/README — перечни навыков; спека/тест/отчёты/циклы):
    r"^\.dsh/skills/visual-design/SKILL\.md$",
    r"^specs/VIS-04\.md$",
    r"^tests/test_VIS04\.py$",
    r"^CLAUDE\.md$",
    r"^dsh/README\.md$",
    r"^dsh/plugins/course-pipeline/README\.md$",
    r"^dsh/plugins/course-pipeline/assets/(architect|coder|reviewer)\.md$",
    r"^dsh/plugins/course-pipeline/assets/skill\.md$",
    r"^reports/(coder|tester|reviewer)-VIS-04\.md$",
    r"^reports/cycles/VIS-04-.*\.json$",
    r"^tests/test_VIS03\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-03\.md$",
    r"^reports/cycles/VIS-03-.*\.json$",
    # VIS-07 (пилот объясняющих ячеек 06/07/09: новые ячейки с архетипами course_viz, слой PINNED_EDITS_VIS07,
    # перевыгонка трёх занятий, базы/превью) — строки теста/отчётов добавит кодер VIS-07.
    r"^specs/VIS-07\.md$",
    # VIS-07 (пилот: объясняющие ячейки 06/07/09 + перевыгонка трёх занятий; ноутбуки 06/07/09 покрыты
    # строками выше, figures/ — ^figures/, reports/viz-figures.json, обе фикстуры, test_VIS06/VIZ_figures/
    # AI_core_untouched/README — строками выше):
    r"^tests/test_VIS07\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-07\.md$",
    r"^reports/cycles/VIS-07-.*\.json$",
    # VIS-09b (режим «Слайды» в «Лектории»: deck/deck_slides, токены slide.*, deck.js, read.html, env/build.py) —
    # тест, отчёты и циклы задачи.
    r"^specs/VIS-09b\.md$",
    r"^tests/test_VIS09b\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-09b\.md$",
    r"^reports/cycles/VIS-09b-.*\.json$",
    # VIS-10 (ре-бейзлайн 11 тестов-стражей после VIS-02b/VIS-07/VIS-09b): спека; остальные строки (тест-контроль, отчёты,
    # циклы) и строки изменяемых тест-файлов добавит кодер VIS-10.
    r"^specs/VIS-10\.md$",
    # ENV-68: хвост ENV-67 — число слайдов из манифеста, реестр идентификаторов источников Q29_IDENTIFIERS; тест, отчёты, циклы.
    r"^tests/test_Q29\.py$",
    r"^tests/test_ENV68\.py$",
    r"^specs/ENV-68\.md$",
    r"^reports/(coder|tester|reviewer)-ENV-68\.md$",
    r"^reports/cycles/ENV-68-.*\.json$",
    # VIS-10 (ре-бейзлайн тестов-стражей после VIS-02b/VIS-07/VIS-09b): тест-контроль, отчёты, циклы (спека — строкой выше).
    r"^tests/test_VIS10\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-10\.md$",
    r"^reports/cycles/VIS-10-.*\.json$",
    # VIS-09c (разметка metadata.slideshow лекций 02 и 16 + перевыгонка фигур; слой PINNED_EDITS_VIS09C) — спека
    # строкой выше; тест, отчёты ролей и циклы добавляет кодер VIS-09c.
    r"^specs/VIS-09c\.md$",
    r"^tests/test_VIS09c\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-09c\.md$",
    r"^reports/cycles/VIS-09c-.*\.json$",
    # VIS-11 (ADR: D3.1 в ADR 0034, D8 в ADR 0047 — ревизия 9; ре-бейзлайн пинов «ревизия 8») — спека, тест, отчёты, циклы.
    r"^specs/VIS-11\.md$",
    r"^tests/test_VIS11\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-11\.md$",
    r"^reports/cycles/VIS-11-.*\.json$",
    # VIS-12 (докстринги tests/test_VIS09c.py без литерала «slides 513», ENV-181; VIS-88) — спека, отчёты, циклы.
    r"^specs/VIS-12\.md$",
    r"^reports/(coder|tester|reviewer)-VIS-12\.md$",
    r"^reports/cycles/VIS-12-.*\.json$",
    # VIS-08 (раскатка дизайн-системы на остальные занятия; пакет a — 01, 02, 04, 05) — спека; тест, отчёты и циклы
    # добавит кодер VIS-08a.
    r"^specs/VIS-08\.md$",
    # VIS-08a (раскатка, пакет 01/02/04/05: interact→архетипы, снятие дублей ENV-179, GIF→кадры, base64→assets,
    # перекраска D4, перевыгонка; ноутбуки 01–05, figures/, тесты-стражи — строками выше); новые файлы assets/
    # пакета (кадры GIF и вынесенные base64 — Т.4/Т.5 specs/VIS-08.md) — отдельной строкой ниже.
    r"^tests/test_VIS08a\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-08a\.md$",
    r"^reports/cycles/VIS-08a-.*\.json$",
    r"^1\. Дизайн и анализ экспериментов/(01|02|04|05)[^/]*/assets/[^/]*\.(?:png|jpe?g|webp)$",
    # VIS-13 (ре-бейзлайн стражей ENV-58 и VIS-09c после VIS-08a: позиционные id c101→c100, перекраска, totals) — спека,
    # тест-контроль, отчёты ролей и циклы задачи.
    r"^specs/VIS-13\.md$",
    r"^tests/test_VIS13\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-13\.md$",
    r"^reports/cycles/VIS-13-.*\.json$",
    # VIS-09d (пилот 02/16: (а) автокегль текста при переполнении до N, (б) заголовки code-стартовых слайдов; решение
    # заказчика 2026-12-20) — спека; тест, отчёты и циклы добавит кодер VIS-09d.
    r"^specs/VIS-09d\.md$",
    r"^tests/test_VIS09d\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-09d\.md$",
    r"^reports/cycles/VIS-09d-.*\.json$",
    # VIS-14 (ре-бейзлайн ENV-46/ENV-13/ENV-31 после VIS-08a): спека, тест-контроль, отчёты, циклы.
    r"^specs/VIS-14\.md$",
    r"^tests/test_VIS14\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-14\.md$",
    r"^reports/cycles/VIS-14-.*\.json$",
    # VIS-08b (раскатка, пакет 08/10/11/13 + ядро 12) — спека; тест, отчёты, циклы и новые assets/ — в своём блоке VIS-08b.
    r"^specs/VIS-08b\.md$",
    # VIS-09e (пилот 02/16, часть 1 — код: дубль заголовка, высота фигуры в text, сетка 2 колонок, text_chars без URL) — спека;
    # тест, отчёты и циклы добавит кодер VIS-09e.
    r"^specs/VIS-09e\.md$",
    r"^tests/test_VIS09e\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-09e\.md$",
    r"^reports/cycles/VIS-09e-.*\.json$",
    # VIS-09f (пилот 02/16, часть 2 — на согласовании: разбивка, кегли фигур, stream, пустые слайды, KaTeX, hero-порог) — спека;
    # тест, отчёты и циклы добавит кодер VIS-09f.
    r"^specs/VIS-09f\.md$",
    r"^tests/test_VIS09f\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-09f\.md$",
    r"^reports/cycles/VIS-09f-.*\.json$",
    # VIS-135 (слайды: пересчёт autoShrink после загрузки шрифтов; холодный deep-link 16-14) — спека; тест, отчёты и циклы
    # добавит кодер VIS-135.
    r"^specs/VIS-135\.md$",
    # VIS-135: пути реализации — тест, отчёты ролей и циклы задачи.
    r"^tests/test_VIS135\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-135\.md$",
    r"^reports/cycles/VIS-135-.*\.json$",
    r"^specs/VIS-136\.md$",
    r"^tests/test_VIS136\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-136\.md$",
    r"^reports/cycles/VIS-136-.*\.json$",
    r"^specs/VIS-15\.md$",
    r"^tests/test_VIS15\.py$",
    r"^tests/test_Q11\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-15\.md$",
    r"^reports/cycles/VIS-15-.*\.json$",
    r"^specs/VIS-16\.md$",
    r"^tests/test_VIS16\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-16\.md$",
    r"^reports/cycles/VIS-16-.*\.json$",
    r"^specs/VIS-19\.md$",
    r"^tests/test_VIS19\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-19\.md$",
    r"^reports/cycles/VIS-19-.*\.json$",
    r"^docs/decisions/0048-.*\.md$",
    r"^specs/VIS-20\.md$",
    r"^tests/test_VIS20\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-20\.md$",
    r"^reports/cycles/VIS-20-.*\.json$",
    r"^specs/VIS-17\.md$",
    r"^tests/test_VIS17\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-17\.md$",
    r"^reports/cycles/VIS-17-.*\.json$",
    r"^specs/VIS-22\.md$",
    r"^tests/test_VIS22\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-22\.md$",
    r"^reports/cycles/VIS-22-.*\.json$",
    r"^specs/VIS-25\.md$",
    r"^tests/test_VIS25\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-25\.md$",
    r"^reports/cycles/VIS-25-.*\.json$",
    r"^specs/VIS-28\.md$",
    r"^tests/test_VIS28\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-28\.md$",
    r"^reports/cycles/VIS-28-.*\.json$",
    r"^specs/VIS-27\.md$",
    r"^tests/test_VIS27\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-27\.md$",
    r"^reports/cycles/VIS-27-.*\.json$",
    r"^specs/VIS-26.*\.md$",
    r"^tests/(test_VIS26.*|test_V15)\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-26.*\.md$",
    r"^reports/cycles/VIS-26.*\.json$",
    r"^specs/VIS-30.*\.md$",
    r"^tests/test_VIS30.*\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-30.*\.md$",
    r"^reports/cycles/VIS-30.*\.json$",
    r"^env/build\.py$",
    r"^env/js/deck\.js$",
    r"^1\. Дизайн и анализ экспериментов/(01|02|03|04|05|06|16)\.[^/]+/lecture\.ipynb$",
    r"^tests/(test_VIS25|test_VIS26|test_VIS26_01|test_VIS26_16|test_VIS26_03|test_VIS26_04|test_VIS26_05|test_VIS26_06|test_AI_core_untouched|test_VIS09c|test_VIS09f|test_VIS20|test_VIS27|test_VIS11|test_VIS13|test_VIS16|test_VIS17|test_VIS18|test_VIS19|test_VIS22|test_VIS08a|test_ENV01|test_ENV06|test_ENV40|test_ENV67)\.py$",
    r"^tests/(allowlist_registry|_facts)\.py$",
    r"^tests/fixtures/viz-figures-(pilot-)?baseline\.json$",
    r"^figures/l(01|02|03|04|05|06|16)/manifest\.json$",
    r"^figures/viz/preview\.html$",
    r"^docs/decisions/(0034-lecture-environment|0047-visual-language|0048-slide-rules|0049-slides-only-layer)\.md$",
    r"^specs/VIS-29\.md$",
    r"^tests/test_VIS29\.py$",
    r"^reports/coder-VIS-29\.md$",
    r"^specs/VIS-23.*\.md$",
    r"^tests/test_VIS23.*\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-23.*\.md$",
    r"^reports/cycles/VIS-23.*\.json$",
    r"^specs/VIS-24.*\.md$",
    r"^tests/test_VIS24.*\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-24.*\.md$",
    r"^reports/cycles/VIS-24.*\.json$",
    r"^specs/VIS-21.*\.md$",
    r"^tests/test_VIS21.*\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-21.*\.md$",
    r"^reports/cycles/VIS-21.*\.json$",
    r"^specs/GIF-01\.md$",
    r"^reports/(coder|tester|reviewer)-GIF-01\.md$",
    r"^reports/cycles/GIF-01-.*\.json$",
    r"^specs/VIS-18\.md$",
    r"^tests/allowlist_registry\.py$",
    r"^tests/_facts\.py$",
    r"^tests/test_VIS18\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-18\.md$",
    r"^reports/cycles/VIS-18-.*\.json$",
    r"^docs/PIPELINE\.md$",
    r"^tests/conftest\.py$",
    r"^tests/test_B17a\.py$",
    r"^tests/test_B17b\.py$",
    r"^tests/test_B17site\.py$",
    r"^tests/test_B18\.py$",
    r"^tests/test_B30\.py$",
    r"^tests/test_B06a\.py$",
    r"^tests/test_Q07\.py$",
    r"^specs/P1-01.*\.md$",
    r"^tests/test_P1_01_tickets\.py$",
    r"^reports/.*P1-01.*\.md$",
    r"^reports/cycles/P1-01-.*\.json$",
    r"^docs/decisions/0056-.*\.md$",
]

# L01-03: узкие пути задачи и уже принятых L01-01/02; литерал-реестр не меняется (append extension).
ALLOWED_RX += [
    r"^specs/L01-0[123].*\.md$",
    r"^tests/test_L01_0[123].*\.py$",
    r"^reports/.*L01-0[123].*\.md$",
    r"^reports/cycles/L01-0[123]-.*\.json$",
    r"^docs/decisions/0055-.*\.md$",
]


def test_ENV01E_diff_within_whitelist():
    base = _env_base()
    rev = _git("rev-parse", "HEAD")
    changed = _git("diff", "--name-only", base, rev).splitlines()
    # voice-defense (интеграция 0dc4058/95c5ded/8300ed0, вне VIS-*): внутренние материалы research/voice-agent/** —
    # в читку/сайт не экспортируются, в блоки белого списка VIS-* не входят (docs/design/voice-defense* уже покрыт
    # общим rx docs/design/.*). Узкое исключение только для этого каталога; прочее — как прежде.
    for f in changed:
        assert any(re.match(rx, f) for rx in ALLOWED_RX) or f.startswith("research/voice-agent/"), \
            f"файл вне белого списка: {f}"
    # ENV-09: ноутбуки меняет только блок перевыполнения — точный путь л06 (ADR 0036 D8).
    # ENV-08: практика П5 меняется только метаданными practice (и переносом ключа, ENV-69).
    # ENV-09e: practice.ipynb семинаров П1–П7 перевыполнены (ADR 0036 D8): П1, П2 — ядро, ровно SEED + outputs
    # (test_AI_core_untouched, критерий 1); П3, П4 — INV-13, слой outputs по LATER_EDITS (критерий 4).
    # VIS-03: демо-ноутбук вне корпуса figures/viz/demo.ipynb разрешён точечно (specs/VIS-03.md, Ф.2).
    nb_allowed = re.compile(
        r"^(?:1\. Дизайн и анализ экспериментов/"
        r"(?:0[1-9][^/]*/lecture|1[0-7][^/]*/lecture|П[1-7][^/]*/practice)|figures/viz/demo)\.ipynb$")
    ipynb_changed = [f for f in changed if f.endswith(".ipynb")]
    assert all(nb_allowed.match(f) for f in ipynb_changed), f"изменены ноутбуки вне ENV-09/ENV-08: {ipynb_changed}"


def test_ENV01E_build_site_functions_unchanged():
    base = _env_base()
    base_src = _git("show", f"{base}:site/build_site.py").replace("\r\n", "\n")
    rev_src = (ROOT / "site" / "build_site.py").read_text(encoding="utf-8").replace("\r\n", "\n")

    def top_funcs(src):
        out = {}
        for node in ast.parse(src).body:
            if isinstance(node, ast.FunctionDef) and node.name != "main":
                out[node.name] = ast.dump(node, annotate_fields=False, include_attributes=False)
        return out

    # ENV-56b: поимённое исключение — make_link_rewriter единственная изменяемая функция;
    # её поведение закрепляют ENV-173/174 (тесты ссылок и карты), остальные функции — без изменений.
    allowed = {"make_link_rewriter"}
    base_funcs, rev_funcs = top_funcs(base_src), top_funcs(rev_src)
    assert set(base_funcs) - allowed == set(rev_funcs) - allowed
    for name in set(base_funcs) | set(rev_funcs):
        if name not in allowed:
            assert base_funcs.get(name) == rev_funcs.get(name), name
    assert "make_link_rewriter" in rev_funcs


# ---------------------------------------------------------------- ENV-11..ENV-15 (ENV-05)

def _src(*parts):
    return (ROOT.joinpath(*parts)).read_text(encoding="utf-8")


def test_ENV11_slide_title_not_duplicated():
    r = _src("env", "js", "render.js")
    # Заголовок слайда рендерится inline-маркдауном (renderMarkdownInline), чтобы
    # «06. …» не превращался в <ol start="6">, и только один раз.
    assert "renderMarkdownInline" in r
    assert "stripLeadingHeading" in r
    assert "firstTitleCell" in r
    assert "stripHeading: i === titleCell" in r
    # Ячейка, которая была только заголовком, не рендерится повторно.
    assert "уже показанный как slide.title" in r


def test_ENV12_math_rendered_inside_html_blocks():
    r = _src("env", "js", "render.js")
    # Пост-обработка отрендеренного DOM: проход по текстовым узлам, $...$/$$...$$ → KaTeX.
    assert "renderMathInElement" in r
    assert "SHOW_TEXT" in r
    # Пропускаем код/скрипты и уже отрендеренный KaTeX, чтобы не трогать литеральные `$`.
    assert "'CODE'" in r and "'PRE'" in r and "katex" in r
    assert "renderMathInElement(node)" in r
    # Блочная $$...$$ не оставляет сырых $ — правило прерывает абзац.
    assert "alt: ['paragraph']" in r


def test_ENV13_widget_view_no_text_plain():
    r = _src("env", "js", "render.js")
    assert "Виджет доступен при исполнении" in r
    # Если в выводах ячейки есть widget-view, text/plain (repr функции/виджета) не показываем.
    assert "hasWidget" in r
    assert "suppressText" in r
    assert "if (suppressText) return" in r


def test_ENV14_sidebar_toc_present_and_persistent():
    presenter = _src("env", "presenter.html")
    read = _src("env", "read.html")
    pjs = _src("env", "js", "presenter.js")
    rjs = _src("env", "js", "read.js")
    for html in (presenter, read):
        assert 'class="toc-sidebar"' in html, html
        assert 'id="toc"' in html, html
    # Состояние панели запоминается (один и тот же ключ в обоих режимах).
    assert "lectorium.toc.v1" in pjs and "lectorium.toc.v1" in rjs
    assert "toc-hidden" in pjs and "toc-hidden" in rjs
    # Presenter и read: иерархия по уровням заголовков (ENV-18); read — якоря #cell-.
    assert "toc-l" in pjs and "toc-l" in rjs
    assert "headingOf" in rjs and "#cell-" in rjs


def test_ENV15_audience_full_width_and_read_wider():
    css = _src("env", "css", "app.css")
    m = re.search(r"\.slide\s*\{([^}]*)\}", css)
    assert m, "нет правила .slide"
    # Аудитория: контент занимает всю ширину окна (нет капса 62rem) → ≥ 90%.
    assert "max-width: none" in m.group(1)
    assert "width: 100%" in m.group(1)
    m2 = re.search(r"\.read\s*\{([^}]*)\}", css)
    assert m2, "нет правила .read"
    # Чтение: шире прежних 56rem — до 92rem.
    assert "max-width: 92rem" in m2.group(1)


# ---------------------------------------------------------------- MATH-01: формулы и навигация «Лектория»

def test_ENV01_math_inline_display_dollars():
    """MATH-01: `$$…$$` внутри абзаца — формула-выключка (display), а не сырой текст.

    Регрессия (лекция 01, ЭФР; лекция 10, факты): «…: $$F_n(x)=…$$где $\\mathbf{1}…$ — …» и
    «$$Z_t=…$$</summary>» — блочное правило срабатывало только на строке с `$$` в начале, а в
    абзаце `$$` оставался текстом: KaTeX получал «где»/«</summary>» и рвал разметку. Теперь
    mathInline разбирает `$$…$$` в любом месте строки (display), а mathBlock не съедает хвост.
    """
    r = _src("env", "js", "render.js")
    inline = r.split("function mathInline", 1)[1].split("function mathBlock", 1)[0]
    assert "src.indexOf('$$', start + 2)" in inline
    assert "token.markup = '$$'" in inline and "token.display = true" in inline
    assert "displayMode: tokens[idx].display === true" in r
    block = r.split("function mathBlock", 1)[1].split("function makeMarkdown", 1)[0]
    assert "if (state.src.slice(close + 2, max).trim()) return false;" in block
    assert "if (line.slice(ci + 2).trim()) return false;" in block
    # Класс ошибки KaTeX и пост-обработка mathToHtml живы (не удалены правкой).
    assert "katex-error" in r and "function mathToHtml" in r


def test_ENV01_home_link_to_index():
    """MATH-01: из «Чтения» и «Ведущего» есть ссылка на главную «Лектория» (index.html) — список занятий."""
    for name in ("read.html", "presenter.html"):
        html = _src("env", name)
        assert 'class="home-link" id="home-link" href="index.html"' in html, name
        assert "← Все занятия" in html, name
    css = _src("env", "css", "app.css")
    assert ".home-link {" in css and ".home-link:hover" in css
    # В «Слайдаx» кнопка оглавления скрыта — ссылка встаёт в верхний ряд рядом с переключателем вида.
    assert "body.slides-view .home-link { top: 0.6rem; left: auto; right: 13.6rem; white-space: nowrap; z-index: 50; }" in css
