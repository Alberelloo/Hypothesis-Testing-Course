"""Тесты ENV-21a (пилот предрасчитанной интерактивности, specs/ENV-21.md): лекция 06.

Инварианты:
- ENV-93 (структура): `figures/interact.json` — закрытая схема; ключ `interact` манифеста — записи с
  `cell`, `call`, `status` из закрытого множества; у `ok` — ось, сетка (индексы 0..n-1, без дублей,
  содержит `default`), `fixed`, кадры; у `static` — причина из закрытого множества и без кадров;
  файлы существуют, sha256 совпадает, лимиты файла/вызова/занятия/курса.
- ENV-94 (контент): число кадров = число значений сетки; кадр `default == true` ровно один и совпадает
  с эталоном живого вызова `__ref` (sha256 light и dark); `text == first_text`; значения `value=`
  в repr сохранённого widget-view равны `axis.default`/`fixed[].value`.
- ENV-96 (покрытие, часть 21a): независимый AST-пересчёт теста по 24 ноутбукам → 33 вызова
  `interact(` с распределением из спеки; кандидаты л06 = записи манифеста, у каждого один статус;
  `numcheck.py`/`num_explained.py` не читают `figures/*/interact/`.
- ENV-32 (кадры не меняют ноутбук, synthetic slow-тест): выводы ячеек с кадрами и без равны;
  RNG восстанавливается; служебные ячейки пусты и не «зависают»; обёртка ловит все формы (H1–H4).

Детекторы обязательны: убрать кадр, поменять sha256, `len(frames) != len(grid)`, подменить кадр по
умолчанию — красный.
"""
import ast
import copy
import hashlib
import importlib.util
import json
import re
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
C1 = "1. Дизайн и анализ экспериментов"
FIG = ROOT / "figures"
INTERACT_JSON = FIG / "interact.json"
SLUG = "l06"
MB = 1024 * 1024

STATUSES = ("ok", "static")
REASONS = ("manual", "decorator", "in_function", "unsupported_widget", "no_parameter",
           "unsupported_output", "no_output", "mixed_output", "slow", "timeout", "error",
           "too_heavy", "not_executed")
# specs/ENV-21.md «Зачем»: вызовы `interact(` по лекциям на 5ba0598 (сумма 33)
AST_DISTRIBUTION = {"01": 1, "02": 2, "04": 3, "05": 4, "06": 2, "07": 2, "08": 2, "09": 2, "10": 3,
                    "11": 1, "12": 5, "13": 1, "14": 1, "15": 2, "16": 2}


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _lesson_dir(slug):
    """Папка занятия по слагу figures/: `l06` → «06. …», `p1` → «П1. …» (как build.py::_num)."""
    num = slug[1:] if slug.lower().startswith("l") else "П" + slug[1:]
    hits = [d for d in (ROOT / C1).iterdir() if d.is_dir() and d.name.split(". ", 1)[0] == num]
    assert len(hits) == 1, slug
    return hits[0]


def _notebooks():
    """[(слаг, путь)] всех 24 ноутбуков курса: лекции — lecture.ipynb, семинары — practice.ipynb."""
    out = []
    for d in sorted((ROOT / C1).iterdir()):
        if not d.is_dir():
            continue
        num = d.name.split(". ", 1)[0]
        for name, slug in (("lecture.ipynb", "l" + num), ("practice.ipynb", "p" + num[1:])):
            if (d / name).is_file():
                out.append((slug, d / name))
    return out


def _ast_interact_calls(source):
    """Независимый от runner пересчёт кандидатов: ast.Call с именем interact/interact_manual/interactive."""
    cleaned = "\n".join(ln for ln in source.split("\n") if not re.match(r"\s*[%!]{1,2}\w", ln))
    try:
        tree = ast.parse(cleaned)
    except SyntaxError:
        return []
    names = {"interact", "interact_manual", "interactive"}
    return sorted(n.lineno for n in ast.walk(tree) if isinstance(n, ast.Call) and (
        (isinstance(n.func, ast.Name) and n.func.id in names)
        or (isinstance(n.func, ast.Attribute) and n.func.attr in names)))


def _manifest(slug):
    return json.loads((FIG / slug / "manifest.json").read_text(encoding="utf-8"))


def _interact_manifests():
    """[(слаг, манифест)] занятий, чей манифест уже несёт ключ `interact`."""
    out = []
    for d in sorted(FIG.iterdir()):
        p = d / "manifest.json"
        if p.is_file() and "interact" in json.loads(p.read_text(encoding="utf-8")):
            out.append((d.name, json.loads(p.read_text(encoding="utf-8"))))
    return out


def _entry_files(entry):
    """[(путь от figures/<slug>/, sha256)] всех файлов записи."""
    out = []

    def pairs(files, sha):
        if isinstance(files, dict):
            files, sha = [files], [sha or {}]
        for f, s in zip(files or [], sha or []):
            out.extend((f[k], (s or {}).get(k)) for k in ("light", "dark") if isinstance(f.get(k), str))

    for fr in entry.get("frames") or []:
        pairs(fr.get("files"), fr.get("sha256"))
        out.extend((fr[k], (fr.get("sha256") or {}).get(k)) for k in ("txt", "html", "plotly") if fr.get(k))
    ref = entry.get("ref") or {}
    pairs(ref, ref.get("sha256"))
    for extra in ref.get("more") or []:
        pairs(extra, extra.get("sha256"))
    return out


# ---------------------------------------------------------------- ENV-93: структура

def test_env_93_interact_json_closed_schema():
    """ENV-93: `figures/interact.json` — закрытая схема (A): version 1, сетка 9, бюджет 120 с, лимиты
    файла/вызова/занятия/курса (D), исключения — только с `reason` и `task`."""
    cfg = json.loads(INTERACT_JSON.read_text(encoding="utf-8"))
    assert set(cfg) == {"version", "grid", "frame_budget_s", "limits", "overrides"}
    assert cfg["version"] == 1 and cfg["grid"] == 9 and cfg["frame_budget_s"] == 120
    assert set(cfg["limits"]) == {"file_mb", "call_mb", "lesson_mb", "course_mb"}
    assert cfg["limits"]["file_mb"] == 3 and cfg["limits"]["call_mb"] == 18
    assert cfg["limits"]["lesson_mb"] == 40 and cfg["limits"]["course_mb"] <= 30
    assert isinstance(cfg["overrides"], list)
    for ov in cfg["overrides"]:
        assert {"lesson", "cell", "reason", "task"} <= set(ov), ov
        assert set(ov) <= {"lesson", "cell", "axis", "grid", "reason", "task"}, ov
        assert ov["reason"].strip() and ov["task"].strip(), "исключение без обоснования и задачи"
    # конфиг входит в ключ кэша, как heavy.json
    build = _load("figures_build", ROOT / "figures" / "build.py")
    assert "figures/interact.json" in build.TOOL_FILES and "figures/heavy.json" in build.TOOL_FILES


@pytest.mark.parametrize("slug,manifest", _interact_manifests() or [("l06", {})])
def test_env_93_manifest_interact_structure(slug, manifest):
    """ENV-93: структура ключа `interact`; сетка упорядочена, без дублей, содержит default;
    `len(frames) == len(grid)`; файлы существуют, sha256 совпадает; статусы и причины закрыты;
    лимиты файла (3 МБ), вызова (18 МБ), занятия (40 МБ)."""
    entries = manifest.get("interact")
    assert isinstance(entries, list), "нет ключа interact"
    cfg = json.loads(INTERACT_JSON.read_text(encoding="utf-8"))
    out = FIG / slug
    lesson_bytes = 0
    seen = set()
    for e in entries:
        key = (e.get("cell"), e.get("call"))
        assert key not in seen and all(key), f"пара (cell, call) не уникальна или пуста: {key}"
        seen.add(key)
        assert e["status"] in STATUSES, e
        assert set(e) >= {"cell", "call", "status", "axis", "grid", "fixed", "frames", "ref",
                          "first_text", "t_first", "t_frames"}, e
        for p in ({n for n, _ in _entry_files(e)}):
            assert (out / p).is_file(), f"нет файла {p}"
        if e["status"] == "static":
            assert e["reason"] in REASONS, e
            assert not e["frames"] and e["ref"] is None, e
            continue
        assert e["reason"] is None, e
        axis, grid, frames = e["axis"], e["grid"], e["frames"]
        assert axis["type"] in ("FloatSlider", "IntSlider", "FloatLogSlider", "SelectionSlider",
                                "Dropdown", "Checkbox"), axis
        if axis["type"] in ("Dropdown", "SelectionSlider", "Checkbox"):
            assert "options" in axis, axis
        else:
            assert set(axis) == {"name", "type", "default", "default_index", "min", "max", "step"}, axis
        assert [g["index"] for g in grid] == list(range(len(grid))), grid
        vals = [repr(g["value"]) for g in grid]
        assert len(set(vals)) == len(vals) and len(grid) <= cfg["grid"], grid
        if axis["type"] not in ("Dropdown", "SelectionSlider", "Checkbox"):
            assert [g["value"] for g in grid] == sorted(g["value"] for g in grid), "сетка не упорядочена"
        di = axis["default_index"]
        assert 0 <= di < len(grid) and grid[di]["value"] == axis["default"], "default не в сетке"
        assert len(frames) == len(grid), f"кадров {len(frames)} != значений сетки {len(grid)}"
        assert [f["index"] for f in frames] == [g["index"] for g in grid], "кадры не по значениям сетки"
        assert sum(1 for f in frames if f["default"]) == 1, "кадр по умолчанию не один"
        assert len({f["kind"] for f in frames}) == 1, "тип кадров различается"
        assert frames[di]["default"] is True
        assert [p["name"] for p in e["fixed"]] == [p["name"] for p in e["params"] if not p["axis"]], \
            "fixed расходится с параметрами (кроме оси)"
        assert all(p["name"] != axis["name"] for p in e["fixed"]), "ось попала в fixed"
        assert sum(p["axis"] for p in e["params"]) == 1, "ось в параметрах не одна"
        call_bytes = 0
        for f in frames:
            files = _entry_files({"frames": [f]})
            for name, sha in files:
                p = out / name
                assert p.stat().st_size <= 3 * MB, f"{name} > 3 МБ"
                assert _sha256(p) == sha, f"sha256 не совпадает: {name}"
                call_bytes += p.stat().st_size
            assert f["bytes"] == sum((out / n).stat().st_size for n, _ in files), "bytes кадра неверен"
        assert call_bytes <= 18 * MB, "файлы вызова > 18 МБ"
        stem = f"{e['cell']}__" + (f"c{e['call']}__" if e["call"] >= 2 else "") + axis["name"]
        for f in frames:
            assert f["files"]["light"] == f"interact/{stem}__{f['index']}-light.{frames[0]['kind']}"
            assert f["files"]["dark"] == f"interact/{stem}__{f['index']}-dark.{frames[0]['kind']}"
        if e["ref"]:
            assert e["ref"]["light"] == f"interact/{stem}__ref-light.{frames[0]['kind']}"
            assert e["ref"]["dark"] == f"interact/{stem}__ref-dark.{frames[0]['kind']}"
    if (out / "interact").is_dir():
        lesson_bytes = sum(p.stat().st_size for p in (out / "interact").rglob("*") if p.is_file())
        referenced = {n for e in entries for n, _ in _entry_files(e)}
        for p in (out / "interact").rglob("*"):
            if p.is_file():
                assert p.relative_to(out).as_posix() in referenced, f"файл без записи: {p.name}"
    assert lesson_bytes <= 40 * MB
    course = sum(p.stat().st_size for d in FIG.glob("*/interact") for p in d.rglob("*") if p.is_file())
    assert course <= 30 * MB


def test_env_93_detector(tmp_path_factory):
    """ENV-93/94 (детекторы, валидатор `figures/build.py --verify`): настоящий артефакт л06 — без
    проблем; убрать кадр, поменять sha256, `len(frames) != len(grid)`, подменить кадр по умолчанию — красный."""
    build = _load("figures_build", ROOT / "figures" / "build.py")
    src = FIG / SLUG
    manifest = _manifest(SLUG)
    assert manifest["interact"], "пилот л06: ключ interact пуст"
    assert build._verify_interact(src, manifest) == []

    def check(mutate, drop=None):
        tmp = tmp_path_factory.mktemp(SLUG)
        shutil.copytree(src / "interact", tmp / "interact")
        m = copy.deepcopy(manifest)
        mutate(m)
        if drop:
            (tmp / "interact" / drop).unlink()
        return build._verify_interact(tmp, m)

    frame = manifest["interact"][0]["frames"][3]

    def drop_frame(m):
        m["interact"][0]["frames"].pop(3)

    def bad_sha(m):
        m["interact"][0]["frames"][0]["sha256"]["light"] = "0" * 64

    def wrong_len(m):
        m["interact"][0]["grid"].pop()

    def other_default(m):
        frames = m["interact"][0]["frames"]
        real = next(f["index"] for f in frames if f["default"])
        for f in frames:
            f["default"] = f["index"] == (real + 1) % len(frames)   # «по умолчанию» — соседний кадр

    assert any("нет файла" in p for p in check(lambda m: None, drop=Path(frame["files"]["light"]).name))
    assert any("sha256" in p for p in check(bad_sha))
    assert any("число кадров" in p for p in check(drop_frame))
    assert any("число кадров" in p for p in check(wrong_len))
    assert any("отличается от эталона живого вызова" in p for p in check(other_default)), check(other_default)


# ---------------------------------------------------------------- ENV-94: контент

def test_env_94_default_frame_equals_live_output():
    """ENV-94: кадр `default == true` совпадает с тем, что живой виджет сделал сам: sha256 light/dark
    кадра = эталону `__ref`; `text == first_text`; в ячейке с сохранённым widget-view значения `value=`
    в repr виджета равны `axis.default` и `fixed[].value` (в порядке сигнатуры)."""
    manifest = _manifest(SLUG)
    ok = [e for e in manifest["interact"] if e["status"] == "ok"]
    assert len(ok) == 2, "пилот л06: ожидаются 2 записи ok"
    nb = json.loads((_lesson_dir(SLUG) / "lecture.ipynb").read_text(encoding="utf-8"))
    cells = {c.get("id") or (c.get("metadata") or {}).get("id"): c for c in nb["cells"]}
    for e in ok:
        default = next(f for f in e["frames"] if f["default"])
        assert e["ref"], f"{e['cell']}: нет эталона __ref живого вызова"
        assert default["sha256"] == e["ref"]["sha256"], \
            f"{e['cell']}: кадр по умолчанию отличается от живого вывода: {default['sha256']} != {e['ref']['sha256']}"
        assert default["text"] == e["first_text"], f"{e['cell']}: text != first_text"
        assert e["default_matches_ref"] is True
        assert e["t_frames"] >= 0 and e["t_first"] >= 0
        # сохранённый widget-view в репозиторном ноутбуке: repr виджетов в порядке сигнатуры
        views = [o for o in cells[e["cell"]].get("outputs", [])
                 if "application/vnd.jupyter.widget-view+json" in (o.get("data") or {})]
        if not views:
            continue
        text = "".join(views[0]["data"].get("text/plain") or [])
        values = re.findall(r"\w+\((?:[^()]*)\bvalue=([^,)]+)", text)
        expected = [str(p["value"]) for p in e["params"]]
        assert [v.strip("'\"") for v in values] == expected, (text, expected)


# ---------------------------------------------------------------- ENV-96: покрытие (часть 21a)

def test_env_96_ast_recount_and_statuses():
    """ENV-96 (часть 21a): независимый AST-пересчёт по 24 ноутбукам — 33 вызова с распределением из
    спеки; кандидаты л06 (2) соответствуют записям манифеста, у каждого ровно один статус;
    `numcheck.py`/`num_explained.py` не читают `figures/*/interact/`."""
    runner = _load("figures_runner", ROOT / "figures" / "runner.py")
    per_lesson, total = {}, 0
    assert len(_notebooks()) == 24
    for slug, path in _notebooks():
        nb = json.loads(path.read_text(encoding="utf-8"))
        n = 0
        for c in nb["cells"]:
            if c.get("cell_type") != "code":
                continue
            src = c.get("source", "")
            src = "".join(src) if isinstance(src, list) else src
            calls = _ast_interact_calls(src)
            assert len(calls) == len(runner._ast_interact(src)), f"runner расходится с тестом: {slug}"
            n += len(calls)
        if n:
            per_lesson[slug[1:]] = n
        total += n
    assert total == 33 and per_lesson == AST_DISTRIBUTION, per_lesson

    manifest = _manifest(SLUG)
    entries = manifest["interact"]
    nb = json.loads((_lesson_dir(SLUG) / "lecture.ipynb").read_text(encoding="utf-8"))
    cands = runner._interact_candidates(nb["cells"])
    assert len(cands) == 2 and {cid for cid, _ in cands.values()} == {e["cell"] for e in entries}
    assert len(entries) == sum(len(runner._ast_interact(src)) for _cid, src in cands.values())
    assert len({(e["cell"], e["call"]) for e in entries}) == len(entries), "статус не один на кандидата"
    assert all(e["status"] in STATUSES for e in entries)
    assert [e["status"] for e in entries] == ["ok", "ok"], entries
    assert all(len(e["frames"]) == 9 for e in entries), "по 9 кадров на вызов (сетка 9)"

    for rel in ("tests/numcheck.py", "tests/num_explained.py"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "interact" not in text, f"{rel} читает figures/*/interact/"


# ---------------------------------------------------------------- ENV-32: кадры не меняют ноутбук (спайк H1–H4)

DEMO = '''def demo(mu=0.0, n=5, label=0, flag=True):
    x = np.linspace(-3, 3, 100)
    plt.figure(figsize=(4, 3))
    plt.plot(x, np.exp(-(x - mu) ** 2 / 2))
    plt.title(f"mu={mu} n={n} label={label} flag={flag}")
    plt.show()
    print("rand", round(random.random(), 6), "np", round(float(np.random.random()), 6))

interact(demo, mu=FloatSlider(value=0.0, min=-2, max=2, step=0.25), n=IntSlider(value=5, min=1, max=20),
         label=Dropdown(options=[("a", 0), ("b", 1)], value=0), flag=Checkbox(value=True))
'''


def _cell(cid, src):
    return {"cell_type": "code", "id": cid, "metadata": {}, "execution_count": None, "outputs": [],
            "source": src}


def _synthetic_nb():
    """Формы из спеки (H1): FloatSlider+IntSlider, Dropdown, interact_manual; текстовая функция;
    без вывода; interact внутри def; хвостовая ячейка — свидетельство сохранности ГСЧ. ГСЧ посеян,
    как в ноутбуках занятий (SEED): без посева состояния двух прогонов несопоставимы."""
    return {"cells": [
        _cell("imports", "import random\nimport numpy as np\nimport matplotlib.pyplot as plt\n"
                         "from ipywidgets import FloatSlider, IntSlider, Dropdown, Checkbox, interact, "
                         "interact_manual\nSEED = 2026\nrandom.seed(SEED)\nnp.random.seed(SEED)\n"),
        _cell("demo1", DEMO),
        _cell("demo2", "interact_manual(demo, mu=FloatSlider(value=0.0, min=-2, max=2))\n"),
        _cell("demo3", 'def text_demo(k=2):\n    return f"k={k} rand={round(random.random(), 6)}"\n\n'
                       'interact(text_demo, k=IntSlider(value=2, min=1, max=4))\n'),
        _cell("demo4", "def noop(k=1):\n    return None\n\ninteract(noop, k=IntSlider(value=1, min=1, max=3))\n"),
        _cell("demo5", "def unused():\n    interact(demo, mu=FloatSlider(value=0.0, min=-2, max=2))\n"),
        _cell("tail", "print('tail', round(random.random(), 6), round(float(np.random.random()), 6))\n"),
    ], "metadata": {}, "nbformat": 4, "nbformat_minor": 5}


def _run_synthetic(runner, work, with_frames):
    """Прогон синтетического ноутбука производственным путём (setup-ячейка, служебные ячейки, лимиты)."""
    import nbformat
    sys.path.insert(0, str(ROOT / "tests"))
    from exec_helpers import execute_notebook

    raw = _synthetic_nb()
    cfg = json.loads(INTERACT_JSON.read_text(encoding="utf-8"))
    cands = runner._interact_candidates(raw["cells"]) if with_frames else {}
    capture_dir = work / "capture"
    capture_dir.mkdir()
    setup = dict(_cell("_figures_setup", ""), source=runner._setup_source(
        str(capture_dir), [], cfg, "l99", cands, []))
    cells, orig_of = runner._run_cells(raw, cands, setup)
    nb = nbformat.from_dict({"cells": cells, "metadata": {}, "nbformat": 4, "nbformat_minor": 5})
    nb = execute_notebook(
        nb, cwd=str(work), backend=None, allow_errors=True, cell_timeout=runner._timeout_policy(cfg, 5, 60),
        extra_env={"MPLBACKEND": "module://matplotlib_inline.backend_inline", "MPLCONFIGDIR": str(work / "mpl")})
    frames = capture_dir / "frames.json"
    calls = json.loads(frames.read_text(encoding="utf-8")) if frames.is_file() else {}
    return nb, orig_of, cands, calls, capture_dir


def _texts(cell):
    out = []
    for o in cell.get("outputs", []):
        if o.get("output_type") == "stream":
            out.append("".join(o["text"]) if isinstance(o["text"], list) else o["text"])
        elif o.get("output_type") == "error":
            out.append("ERROR " + o["ename"])
    return out


@pytest.mark.slow
def test_env_32_synthetic_frames_do_not_change_notebook(tmp_path):
    """ENV-32/H1–H4 (synthetic): обёртка ловит `from ipywidgets import interact` и `interact_manual`;
    ось и `fixed` — по параметрам после разбора аббревиатур; служебные ячейки пусты и не «зависают»;
    SVG кадра по умолчанию и `__ref` побайтно равны; ГСЧ восстанавливается (кадры равны по `rand`,
    выводы всех ячеек равны прогону без кадров)."""
    pytest.importorskip("ipywidgets")
    pytest.importorskip("nbclient")
    runner = _load("figures_runner", ROOT / "figures" / "runner.py")
    a_dir, b_dir = tmp_path / "a", tmp_path / "b"
    a_dir.mkdir()
    b_dir.mkdir()
    nb_a, orig_of, cands, calls, capture = _run_synthetic(runner, a_dir, with_frames=True)
    nb_b = _run_synthetic(runner, b_dir, with_frames=False)[0]

    # H3: служебные ячейки исполнены (не по лимиту), выводы пусты
    svc = [c for c in nb_a.cells if (c.get("id") or "").startswith("_figures_")]
    assert len(svc) == 7, [c.get("id") for c in svc]   # setup + 5 служебных + flush
    assert all(c.get("outputs") in (None, []) for c in svc[1:]), "служебная ячейка напечатала вывод"
    assert all(c.get("execution_count") is not None for c in svc), "служебная ячейка не завершилась"
    # кадры не меняют выводы ноутбука
    by_id_b = {c.get("id"): c for c in nb_b.cells}
    for c in nb_a.cells:
        if (c.get("id") or "").startswith("_figures_"):
            continue
        assert _texts(c) == _texts(by_id_b[c.get("id")]), f"выводы изменились: {c.get('id')}"
        assert not any(o.get("output_type") == "error" for o in c.get("outputs", [])), c.get("id")
    tail = next(c for c in nb_a.cells if c.get("id") == "tail")
    assert re.fullmatch(r"tail 0\.\d+ 0\.\d+", "".join(_texts(tail)).strip()), _texts(tail)
    assert "".join(_texts(tail)) == "".join(_texts(by_id_b["tail"])), "ГСЧ после кадров отличается"

    out = tmp_path / "inter"
    out.mkdir()
    entries = runner._interact_entries(calls.get("calls", []), cands, {}, capture, out)
    by_cell = {(e["cell"], e["call"]): e for e in entries}
    assert not calls.get("register_errors"), calls.get("register_errors")
    assert sorted(by_cell) == [("demo1", 1), ("demo2", 1), ("demo3", 1), ("demo4", 1), ("demo5", 1)]
    assert [by_cell[k]["status"] for k in sorted(by_cell)] == ["ok", "static", "ok", "static", "static"]
    assert by_cell[("demo2", 1)]["reason"] == "manual"
    assert by_cell[("demo4", 1)]["reason"] == "no_output"
    assert by_cell[("demo5", 1)]["reason"] == "in_function"
    demo1 = by_cell[("demo1", 1)]
    # H2: параметры после разбора аббревиатур
    assert demo1["axis"]["name"] == "mu" and demo1["axis"]["type"] == "FloatSlider"
    assert demo1["axis"]["default"] == 0.0 and demo1["axis"]["default_index"] == 4
    assert [(p["name"], p["type"], p["value"]) for p in demo1["fixed"]] == [
        ("n", "IntSlider", 5), ("label", "Dropdown", 0), ("flag", "Checkbox", True)]
    assert [p["value"] for p in demo1["grid"]] == [-2.0, -1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0]
    assert len(demo1["frames"]) == len(demo1["grid"]) == 9
    assert {f["kind"] for f in demo1["frames"]} == {"svg"}
    default = next(f for f in demo1["frames"] if f["default"])
    # H4: кадр по умолчанию = эталон живого вызова, байт в байт
    assert default["sha256"] == demo1["ref"]["sha256"] and demo1["default_matches_ref"] is True
    assert _sha256(out / Path(default["files"]["light"]).name) == default["sha256"]["light"]
    for name in (default["files"]["light"], default["files"]["dark"], demo1["ref"]["light"], demo1["ref"]["dark"]):
        assert (out / Path(name).name).is_file(), name
    # ГСЧ: каждый кадр стартует из S0 — печатные значения одинаковы и равны живому первому вызову
    texts = {f["text"] for f in demo1["frames"]}
    assert len(texts) == 1 and re.fullmatch(r"rand 0\.\d+ np 0\.\d+\n?", texts.pop()), demo1["frames"][0]["text"]
    assert default["text"] == demo1["first_text"]
    assert by_cell[("demo3", 1)]["status"] == "ok" and {f["kind"] for f in by_cell[("demo3", 1)]["frames"]} == {"text"}
    d3 = by_cell[("demo3", 1)]
    assert [f["index"] for f in d3["frames"]] == [0, 1, 2, 3] and "k=2 rand=" in d3["frames"][1]["text"]
    assert all(f"k={k} rand=" in f["text"] for f, k in zip(d3["frames"], [1, 2, 3, 4])), "кадр не тот параметр"
    rand = {f["text"].split("rand=")[1] for f in d3["frames"]}
    assert len(rand) == 1 and d3["frames"][1]["text"] == d3["first_text"], "ГСЧ не восстановлен"
    assert next(f for f in d3["frames"] if f["default"])["text"] == d3["first_text"]
