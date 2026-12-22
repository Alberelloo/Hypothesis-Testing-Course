"""ENV-50 — восстановление ГСЧ вокруг съёмки кадров (инвариант ENV-151; specs/ENV-21.md, «Математическая
корректность»: перед каждым кадром — S0, после кадров — S1).

ENV-151: выводы ячеек занятия не зависят от того, снимались ли кадры интерактива.

Факт (reports/coder-ENV-48.md §6): кадры интерактива расходуют общий генератор занятия
(`rng = np.random.default_rng(SEED)` в первой code-ячейке), а исполнитель `figures/runner.py` восстанавливал
только глобальные `random`/`np.random`; в прогоне фигур ячейки л10 после интерактива (`code-sweep-plot`,
`code-heatmap`) расходились с сохранёнными выводами ноутбука.

- test_env151_frames_leave_generator_state_untouched (slow): синтетический ноутбук прогоняется
  производственным путём (setup-ячейка, служебные ячейки кадров, лимиты — как `test_ENV21::_run_synthetic`).
  Функция interact расходует глобальные `random`/`np.random`, `np.random.Generator` на верхнем уровне,
  `Generator` в списке и `RandomState` в словаре (один уровень вложенности). Хвостовая ячейка печатает
  следующие извлечения всех источников: они равны эталону (та же последовательность, посчитанная в ядре
  свежими генераторами до интерактива) и прогону без кадров. Детектор: убрать восстановление
  объектов-генераторов — хвост расходится с эталоном по объектам-генераторам и только по ним.
- test_env151_template_restores_generators_around_frames (fast): структура исполнителя — срез S0/S1 включает
  объекты-генераторы, восстановление вызывается перед каждым кадром (в цикле по сетке) и после кадров (finally).
- test_env151_l10_run_outputs_match_stored_notebook (fast, артефакт): после `figures/build.py --lesson 10
  --force` массивы фигур и печать в `figures/l10/run-outputs.json` равны сохранённым выводам ноутбука.
"""
import ast
import base64
import importlib.util
import json
import re
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
C1 = "1. Дизайн и анализ экспериментов"
FIG = ROOT / "figures"
L10 = "l10"
PLOTLY = "application/vnd.plotly.v1+json"
OBJECTS = ("g", "rs", "l")     # извлечения объектов-генераторов: Generator (имя), RandomState (словарь), Generator (список)
GLOBALS = ("py", "np")         # извлечения глобальных random / np.random

IMPORTS = """import random
import numpy as np
import matplotlib.pyplot as plt
from ipywidgets import FloatSlider, interact
SEED = 2026
random.seed(SEED)
np.random.seed(SEED)
rng = np.random.default_rng(1)           # общий генератор занятия — верхний уровень (как в л10)
box = {"rs": np.random.RandomState(7)}   # RandomState в словаре — один уровень
gens = [np.random.default_rng(3)]        # Generator в списке — один уровень
"""

REF = '''def _draw(py, np_rs, g, rs, l, k):
    """Одно извлечение из каждого источника; порядок фиксирован, k — только метка."""
    return {"k": round(k, 3), "py": round(py.random(), 6), "np": round(float(np_rs.random()), 6),
            "g": round(float(g.normal()), 6), "rs": round(float(rs.normal()), 6),
            "l": round(float(l.normal()), 6)}


# эталон: та же последовательность свежими генераторами — живой вызов (k=1.0), затем хвостовая ячейка
_ref = (random.Random(SEED), np.random.RandomState(SEED), np.random.default_rng(1),
        np.random.RandomState(7), np.random.default_rng(3))
print("ref_live", sorted(_draw(*_ref, 1.0).items()))
print("ref_tail", sorted(_draw(*_ref, 0.0).items()))
'''

DEMO = '''def demo(k=1.0):
    print("demo", sorted(_draw(random, np.random, rng, box["rs"], gens[0], k).items()))
    plt.figure(figsize=(3, 2))
    plt.plot([0, 1, 2], [0, k, 0])
    plt.show()


interact(demo, k=FloatSlider(value=1.0, min=0.0, max=2.0, step=0.5))
'''

TAIL = 'print("tail", sorted(_draw(random, np.random, rng, box["rs"], gens[0], 0.0).items()))\n'


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _cell(cid, src):
    return {"cell_type": "code", "id": cid, "metadata": {}, "execution_count": None, "outputs": [],
            "source": src}


def _nb():
    return {"cells": [_cell("imports", IMPORTS), _cell("ref", REF), _cell("demo", DEMO), _cell("tail", TAIL)],
            "metadata": {}, "nbformat": 4, "nbformat_minor": 5}


def _run(runner, work, with_frames):
    """Прогон синтетического ноутбука производственным путём: setup-ячейка (`SETUP_TEMPLATE` +
    `INTERACT_TEMPLATE`), служебные ячейки кадров после интерактива, лимиты прогона фигур (interact 30 с).
    Возвращает (ноутбук, кандидаты AST, frames.json, каталог захвата)."""
    import nbformat
    sys.path.insert(0, str(ROOT / "tests"))
    from exec_helpers import execute_notebook

    raw = _nb()
    cfg = json.loads((FIG / "interact.json").read_text(encoding="utf-8"))
    cands = runner._interact_candidates(raw["cells"]) if with_frames else {}
    capture = work / "capture"
    capture.mkdir()
    setup = dict(_cell("_figures_setup", ""),
                 source=runner._setup_source(str(capture), [], cfg, "l99", cands, []))
    cells, _ = runner._run_cells(raw, cands, setup)
    nb = execute_notebook(
        nbformat.from_dict({"cells": cells, "metadata": {}, "nbformat": 4, "nbformat_minor": 5}),
        cwd=str(work), backend=None, allow_errors=True, cell_timeout=runner._timeout_policy(cfg, 30, 60),
        extra_env={"MPLBACKEND": "module://matplotlib_inline.backend_inline",
                   "MPLCONFIGDIR": str(work / "mpl")})
    frames = capture / "frames.json"
    calls = json.loads(frames.read_text(encoding="utf-8")) if frames.is_file() else {}
    return nb, cands, calls, capture


def _stdout(cell):
    return "".join(o["text"] if isinstance(o["text"], list) else o["text"]
                   for o in cell.get("outputs", []) if o.get("output_type") == "stream" and o.get("name") == "stdout")


def _printed(text, tag):
    """Словарь из строки `<tag> {...}` (печать через `sorted(dict.items())`)."""
    for line in text.splitlines():
        if line.startswith(tag + " "):
            return dict(ast.literal_eval(line[len(tag) + 1:]))
    raise AssertionError(f"нет печати {tag!r} в {text!r}")


def _entry(runner, calls, cands, capture, out):
    out.mkdir()
    entries = runner._interact_entries(calls.get("calls", []), cands, {}, capture, out)
    assert len(entries) == 1, [(e["cell"], e["status"], e.get("reason"), e.get("detail")) for e in entries]
    return entries[0]


@pytest.mark.slow
def test_env151_frames_leave_generator_state_untouched(tmp_path, monkeypatch):
    """ENV-151 (synthetic): после съёмки кадров хвостовая ячейка видит то же состояние `random`/`np.random`,
    `Generator` (верхний уровень, список) и `RandomState` (словарь), что эталон и прогон без кадров;
    каждый кадр печатает те же извлечения, что живой вызов (перед кадром — S0). Детектор: без восстановления
    объектов-генераторов хвост расходится с эталоном ровно по `g`/`rs`/`l` (глобальные восстанавливаются)."""
    pytest.importorskip("ipywidgets")
    pytest.importorskip("nbclient")
    runner = _load("figures_runner", FIG / "runner.py")
    a, b, c = (tmp_path / n for n in "abc")
    for d in (a, b, c):
        d.mkdir()
    nb_a, cands, calls, capture = _run(runner, a, with_frames=True)
    nb_b = _run(runner, b, with_frames=False)[0]
    by_id_a = {x.get("id"): x for x in nb_a.cells}
    by_id_b = {x.get("id"): x for x in nb_b.cells}

    # служебные ячейки исполнены и пусты; выводы ячеек равны прогону без кадров, ошибок нет
    svc = [x for x in nb_a.cells if (x.get("id") or "").startswith("_figures_")]
    assert len(svc) == 3, [x.get("id") for x in svc]   # setup + кадровая + flush
    assert all(x.get("outputs") in (None, []) for x in svc[1:]), "служебная ячейка напечатала вывод"
    assert all(x.get("execution_count") is not None for x in svc), "служебная ячейка не завершилась"
    for cid in ("imports", "ref", "demo", "tail"):
        assert not any(o.get("output_type") == "error" for o in by_id_a[cid].get("outputs", [])), cid
        assert _stdout(by_id_a[cid]) == _stdout(by_id_b[cid]), f"выводы изменились: {cid}"

    # эталон считается в ядре свежими генераторами (без интерактива) — верен и без кадров
    ref_live = _printed(_stdout(by_id_b["ref"]), "ref_live")
    ref_tail = _printed(_stdout(by_id_b["ref"]), "ref_tail")
    assert ref_live["k"] == 1.0 and ref_tail["k"] == 0.0
    assert all(ref_live[k] != ref_tail[k] for k in OBJECTS + GLOBALS), "эталон не расходует генераторы"
    assert _printed(_stdout(by_id_b["tail"]), "tail") == ref_tail, "прогон без кадров не равен эталону"
    # ENV-151: с кадрами хвостовая ячейка видит то же состояние всех источников
    assert _printed(_stdout(by_id_a["tail"]), "tail") == ref_tail, "кадры сдвинули ГСЧ занятия"

    e = _entry(runner, calls, cands, capture, tmp_path / "inter_a")
    assert not calls.get("register_errors"), calls.get("register_errors")
    assert e["status"] == "ok" and e["reason"] is None, (e["status"], e.get("reason"), e.get("detail"))
    assert [g["value"] for g in e["grid"]] == [0.0, 0.5, 1.0, 1.5, 2.0] and len(e["frames"]) == 5
    assert {f["kind"] for f in e["frames"]} == {"svg"}
    # живой вызов и каждый кадр (перед кадром — S0, в том числе для объектов-генераторов) печатают одно и то же
    assert _printed(e["first_text"], "demo") == ref_live, "живой вызов не равен эталону"
    for f in e["frames"]:
        assert f["text"] is not None and _printed(f["text"], "demo")["k"] == f["value"], f
        assert {k: v for k, v in _printed(f["text"], "demo").items() if k != "k"} == \
            {k: v for k, v in ref_live.items() if k != "k"}, f"кадр {f['index']} снят не из S0"

    # детектор: восстановление объектов-генераторов убрано — хвост расходится с эталоном по g/rs/l и только
    broken = runner.INTERACT_TEMPLATE.replace("_gens_restore21(st[2])", "pass  # ENV-50 detector")
    assert broken != runner.INTERACT_TEMPLATE, "детектор не нашёл вызов восстановления в шаблоне"
    monkeypatch.setattr(runner, "INTERACT_TEMPLATE", broken)
    nb_c, cands_c, calls_c, capture_c = _run(runner, c, with_frames=True)
    tail = _printed(_stdout(next(x for x in nb_c.cells if x.get("id") == "tail")), "tail")
    assert {k for k in tail if tail[k] != ref_tail[k]} == set(OBJECTS), tail
    assert all(tail[k] == ref_tail[k] for k in GLOBALS), "глобальные random/np.random не восстановлены"
    e_c = _entry(runner, calls_c, cands_c, capture_c, tmp_path / "inter_c")
    assert e_c["status"] == "ok" and len(e_c["frames"]) == 5, "детекторный прогон снял кадры иначе"


def test_env151_template_restores_generators_around_frames():
    """ENV-151 (структура исполнителя, быстрый контроль в `-m "not slow"`): S0/S1 — глобальные `random`/
    `np.random` и срез объектов-генераторов (`np.random.Generator`/`RandomState` в пространстве имён, верхний
    уровень + один уровень списков/кортежей/словарей/множеств); восстановление — перед каждым кадром (S0,
    внутри цикла по сетке) и после кадров (S1, в `finally`)."""
    runner = _load("figures_runner", FIG / "runner.py")
    fn = {n.name: n for n in ast.parse(runner.INTERACT_TEMPLATE).body if isinstance(n, ast.FunctionDef)}
    src = {name: ast.unparse(node) for name, node in fn.items()}
    assert "_np21.random.Generator" in src["_gens21"] and "_np21.random.RandomState" in src["_gens21"]
    assert ".bit_generator.state" in src["_gens21"] and ".get_state()" in src["_gens21"]
    assert "globals()" in src["_gens21"], "срез берётся не из пространства имён ноутбука"
    nested = [n for n in ast.walk(fn["_gens21"]) if isinstance(n, ast.If) and isinstance(n.test, ast.Call)
              and isinstance(n.test.func, ast.Name) and n.test.func.id == "isinstance"
              and len(n.test.args) > 1 and isinstance(n.test.args[1], ast.Tuple)]
    assert len(nested) == 1, "обход вложенных контейнеров ровно один (один уровень)"
    nested = nested[0]
    assert {ast.unparse(x) for x in nested.test.args[1].elts} == {"list", "tuple", "dict", "set", "frozenset"}
    assert "enumerate" in ast.unparse(nested) and ".items()" in ast.unparse(nested), "вложенные объекты не обходятся"
    assert src["_rng21"].count("_gens21()") == 1 and ".getstate()" in src["_rng21"] and ".get_state()" in src["_rng21"]
    assert ".bit_generator.state = state" in src["_gens_restore21"] and ".set_state(state)" in src["_gens_restore21"]
    assert "_gens_restore21(st[2])" in src["_rng_restore21"]
    assert ".setstate(st[0])" in src["_rng_restore21"] and ".set_state(st[1])" in src["_rng_restore21"]

    def restore_in(node, key):
        return [x for x in ast.walk(node) if isinstance(x, ast.Call) and isinstance(x.func, ast.Name)
                and x.func.id == "_rng_restore21" and len(x.args) == 1 and isinstance(x.args[0], ast.Subscript)
                and isinstance(x.args[0].slice, ast.Constant) and x.args[0].slice.value == key]

    def calls(node, name):
        return [x for x in ast.walk(node) if isinstance(x, ast.Call) and isinstance(x.func, ast.Name)
                and x.func.id == name]

    loops = [n for n in ast.walk(fn["_shoot21_frames"]) if isinstance(n, ast.For)
             and restore_in(n, "s0") and calls(n, "_frame21")]
    assert loops, "восстановление S0 не стоит внутри цикла съёмки кадров"
    assert any(isinstance(stmt, ast.Expr) and restore_in(stmt, "s0") for l in loops for stmt in l.body), \
        "перед кадром нет отдельного вызова _rng_restore21(r['s0'])"
    guard = [n for n in ast.walk(fn["_shoot21_call"]) if isinstance(n, ast.Try) and calls(n, "_shoot21_frames")]
    assert len(guard) == 1 and any(restore_in(stmt, "s1") for stmt in guard[0].finalbody), \
        "после кадров нет восстановления S1 в finally вокруг съёмки"


def _lesson_dir(slug):
    num = slug[1:]
    hits = [d for d in (ROOT / C1).iterdir() if d.is_dir() and d.name.split(". ", 1)[0] == num]
    assert len(hits) == 1, slug
    return hits[0]


def _text(v):
    return "".join(v) if isinstance(v, list) else str(v)


def _fig_arrays(fig, path=""):
    """Все типизированные массивы plotly-JSON: путь → байты `bdata` (побитно)."""
    out = {}
    if isinstance(fig, dict):
        if "bdata" in fig and "dtype" in fig:
            out[path] = (fig["dtype"], base64.b64decode(fig["bdata"]))
        else:
            for k, v in fig.items():
                out.update(_fig_arrays(v, f"{path}.{k}"))
    elif isinstance(fig, list):
        for i, v in enumerate(fig):
            out.update(_fig_arrays(v, f"{path}[{i}]"))
    return out


def _figures(outputs):
    out = []
    for o in outputs or []:
        payload = (o.get("data") or {}).get(PLOTLY)
        if payload is not None:
            out.append(_fig_arrays(json.loads(payload) if isinstance(payload, str) else payload))
    return out


FUNCTION_REPR_RE = re.compile(r"^<function __main__\.")


def _service_function_repr(o):
    """VIS-27: авто-repr `interact(...)` — `execute_result` с единственным `text/plain` вида `<function __main__.…>`.

    Такой вывод — сервисный шум (удалён VIS-27 из сохранённых outputs l10[20,30,56]); `run-outputs.json`
    (ignored, перевыгонка не нужна) его по-прежнему содержит, поэтому сравнение rich() его пропускает — и в
    stored, и в fresh. Остальные `execute_result`/`display_data` (text/html, text/plain, plotly) сравниваются как прежде.
    """
    data = o.get("data") or {}
    return (o.get("output_type") == "execute_result" and set(data) == {"text/plain"}
            and bool(FUNCTION_REPR_RE.match(_text(data["text/plain"]))))


def compare_run_to_notebook(nb, run):
    """`run-outputs.json` ↔ сохранённые выводы ноутбука по каждой code-ячейке прогона: массивы фигур
    (побитно), stdout, text/html и text/plain результатов. stderr не сравнивается (tqdm печатает время),
    widget-view — тоже (model_id случаен). VIS-27: авто-repr `interact` (`execute_result` с единственным
    `text/plain` вида `<function __main__.…>`) не сравнивается ни в stored, ни в fresh. Возвращает список
    расхождений с числами."""
    problems = []
    for i, c in enumerate(nb["cells"]):
        if i not in run or c["cell_type"] != "code":
            continue
        cid = (c.get("metadata") or {}).get("id") or c.get("id")
        stored, fresh = c.get("outputs") or [], run[i].get("outputs") or []
        tag = f"[{i}] {cid}"
        sf, rf = _figures(stored), _figures(fresh)
        if len(sf) != len(rf):
            problems.append(f"{tag}: фигур {len(sf)} / {len(rf)}")
        for a, b in zip(sf, rf):
            diff = []
            for k in sorted(set(a) | set(b)):
                if k not in a or k not in b or a[k] != b[k]:
                    delta = ""
                    if k in a and k in b and a[k][0] == b[k][0] and a[k][0] in ("f8", "f4"):
                        x = np.frombuffer(a[k][1], dtype=np.dtype(a[k][0]))
                        y = np.frombuffer(b[k][1], dtype=np.dtype(b[k][0]))
                        if x.shape == y.shape and x.size:
                            delta = f", max|Δ| = {float(np.max(np.abs(x - y))):.4g}"
                    diff.append(k + delta)
            if diff:
                problems.append(f"{tag}: различаются массивы фигуры: {len(diff)} из {len(set(a) | set(b))}; "
                                + "; ".join(diff))
        if _stdout({"outputs": stored}) != _stdout({"outputs": fresh}):
            problems.append(f"{tag}: stdout различается: сохранённый {_stdout({'outputs': stored})!r} | "
                            f"прогон {_stdout({'outputs': fresh})!r}")

        def rich(outputs):
            return [(o.get("output_type"), k, _text(v)) for o in outputs or []
                    if o.get("output_type") in ("execute_result", "display_data")
                    and not _service_function_repr(o)
                    for k, v in (o.get("data") or {}).items() if k in ("text/html", "text/plain", "text/markdown")
                    and "widget-view" not in (o.get("data") or {})]
        if rich(stored) != rich(fresh):
            problems.append(f"{tag}: различаются text/html или text/plain результатов")
    return problems


def test_env151_l10_run_outputs_match_stored_notebook():
    """ENV-151 (артефакт прогона л10): `figures/l10/run-outputs.json` пишет исполнитель при каждом прогоне
    (в git не попадает — ADR 0036); после `python figures/build.py --lesson 10 --force` массивы фигур, печать
    и таблицы равны сохранённым выводам `lecture.ipynb` — в том числе ячеек после интерактива `code-035`
    (`code-sweep-plot`, `code-heatmap`). До ENV-50: 5 массивов из 1080 различались, печать «от 2.3% до 5.0%»
    → «до 5.1%» (reports/coder-ENV-48.md §6)."""
    run_path = FIG / L10 / "run-outputs.json"
    if not run_path.is_file():
        pytest.skip("figures/l10/run-outputs.json нет — прогон фигур л10 в этом дереве не выполнялся")
    nb = json.loads((_lesson_dir(L10) / "lecture.ipynb").read_text(encoding="utf-8"))
    run = {c["cell_index"]: c for c in json.loads(run_path.read_text(encoding="utf-8"))}
    code_cells = sum(1 for c in nb["cells"] if c["cell_type"] == "code")
    assert len(run) == code_cells, (len(run), code_cells)
    assert {"code-035", "code-sweep-plot", "code-heatmap"} <= {c["cell_id"] for c in run.values()}
    problems = compare_run_to_notebook(nb, run)
    assert not problems, "\n".join(problems)


def test_env151_compare_detects_shifted_arrays():
    """Детектор сравнения (тот же приём, что ENV-32/H4): сдвиг одного числа в массиве фигуры прогона и
    подмена печати замечаются; нетронутый артефакт л10 замечаний не даёт (или пропуск — файла нет)."""
    run_path = FIG / L10 / "run-outputs.json"
    if not run_path.is_file():
        pytest.skip("figures/l10/run-outputs.json нет — прогон фигур л10 в этом дереве не выполнялся")
    nb = json.loads((_lesson_dir(L10) / "lecture.ipynb").read_text(encoding="utf-8"))
    run = {c["cell_index"]: json.loads(json.dumps(c)) for c in
           json.loads(run_path.read_text(encoding="utf-8"))}
    assert compare_run_to_notebook(nb, run) == []
    sweep = next(i for i, c in run.items() if c["cell_id"] == "code-sweep-plot")
    heat = next(i for i, c in run.items() if c["cell_id"] == "code-heatmap")
    arrays = _figures(run[sweep]["outputs"])[0]
    key = next(k for k, (dt, raw) in arrays.items() if dt == "f8")
    moved = np.frombuffer(arrays[key][1], dtype=np.float64).copy()
    moved[0] += 0.25
    payload = next(o for o in run[sweep]["outputs"] if PLOTLY in (o.get("data") or {}))
    fig = json.loads(payload["data"][PLOTLY]) if isinstance(payload["data"][PLOTLY], str) else payload["data"][PLOTLY]
    node = fig
    parts = key.strip(".").replace("[", ".").replace("]", "").split(".")
    for part in parts[:-1]:
        node = node[int(part)] if isinstance(node, list) else node[part]
    leaf = node[int(parts[-1])] if isinstance(node, list) else node[parts[-1]]
    assert base64.b64decode(leaf["bdata"]) == arrays[key][1]
    leaf["bdata"] = base64.b64encode(moved.tobytes()).decode("ascii")
    payload["data"][PLOTLY] = fig
    stdout = next(o for o in run[heat]["outputs"] if o.get("output_type") == "stream" and o.get("name") == "stdout")
    stdout["text"] = stdout["text"].replace("5.0%", "5.1%")
    problems = compare_run_to_notebook(nb, run)
    assert any(f"[{sweep}] code-sweep-plot: различаются массивы фигуры: 1 из " in p and "max|Δ| = 0.25" in p
               for p in problems), problems
    assert any(f"[{heat}] code-heatmap: stdout различается" in p for p in problems), problems
