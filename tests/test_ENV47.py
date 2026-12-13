"""ENV-47 — сетка интерактива в 20 равномерных точках вместо 9, в пределах бюджета курса (бриф ведущего; спеки нет).

Постановка — заказчик: «Пересчитывать интерактив на равномерных 20 точках, а не 9.»
Решение: `figures/interact.json` — `grid: 20` и `limits.svg_call_mb: 1.5`: вызов, чьи SVG-кадры весят больше
порога, переснимается PNG-парами light/dark тем же механизмом выбора типа кадра, что и лимиты файла/вызова
(`runner.py::_shoot21_call`: первое превышение → PNG, повторное → `static: too_heavy`). Эталон такого вызова —
PNG-копия фигуры живого вызова, снятая той же процедурой `_capture_open` (ENV-94: кадр по умолчанию == эталон).
Исключения — только записями `overrides` с `reason` и `task`.

Инварианты:
- (а) конфиг: `grid == 20`, `svg_call_mb == 1.5` < `call_mb`, лимит курса — 60 МиБ (решение заказчика под сетку
      20; ENV-48 убрал устаревший пин «≤ 30»); исключения — ровно известные, каждое с `grid < 20` и ячейкой
      в ноутбуке занятия;
- (б) сетка: в каждом вызове актуального манифеста статус `ok` (при 9 точках ok были все 33 вызова —
      потеря кадров из-за бюджета или веса на сетке 20 считается регрессией);
      `len(frames) == len(grid) == min(20, значений оси)`
      (или `grid` исключения); концы диапазона — **точные** `min`/`max` (ENV-47c: ползунок доходит до краёв),
      между ними значения на решётке шага (кроме, возможно, значения по умолчанию), промежутки вне окрестности
      умолчания различаются не больше чем на шаг; значение по умолчанию в сетке, кадр по умолчанию один;
- (в) тип кадра: SVG-вызов не выше порога PNG; у PNG-вызова кадры и эталон — файлы `.png`;
      кадр по умолчанию == эталон живого вызова (ENV-94 не сломан: sha256 по файлам на диске);
- (г) курс: сумма `figures/*/interact` ≤ лимита курса из конфига (60 МиБ);
- (д) раскатка: все манифесты собраны текущим инструментом и ноутбуками; пока нет — xfail с точным списком
      ждущих (частичное не выдаётся за полное).
«Актуальный» манифест — `tool_sha256` и `notebook_sha256` в нём равны текущим (`figures/build.py::_env_hashes`):
манифест прежнего инструмента (сетка 9) ничего не утверждает о пунктах (б)–(в) и виден в пункте (д).

Детекторы обязательны: убрать кадр, сгустить сетку, сдвинуть умолчание, подменить PNG-эталон — красный.
"""
import copy
import hashlib
import importlib.util
import json
import shutil
from pathlib import Path

import pytest

from exec_helpers import ROOT

FIG = ROOT / "figures"
COURSE = ROOT / "1. Дизайн и анализ экспериментов"
MIB = 1048576
# Известные исключения из сетки 20 (якорь содержания: новое исключение требует пересмотреть список глазами).
# ENV-48: исключения л10 сняты — бюджет кадров поднят до 240 с (сетка 20 по времени), лимит курса — 60 МиБ (по весу).
KNOWN_OVERRIDES = []


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _cfg():
    return json.loads((FIG / "interact.json").read_text(encoding="utf-8"))


def _grid_budget(cfg, slug, cell):
    """Число точек вызова: сетка конфига или первая подходящая запись overrides (как в исполнителе)."""
    n = int(cfg["grid"])
    for ov in cfg.get("overrides") or []:
        if ov.get("lesson") == slug and ov.get("cell") == cell:
            return int(ov.get("grid", n))
    return n


def _expected(axis, n):
    """(число значений, точные значения или None) — независимый расчёт сетки при бюджете `n` по правилу
    «20 равномерных точек»: непрерывная ось — все значения шага, если помещаются, иначе n точек; варианты —
    все (до n), умолчание вне вариантов — первым; Checkbox — [False, True]."""
    t = axis["type"]
    if t == "Checkbox":
        return 2, [False, True]
    if t in ("Dropdown", "SelectionSlider"):
        vals = [v for _lab, v in axis["options"]]
        if axis["default"] not in vals:
            vals = [axis["default"]] + vals
        if len(vals) > n:   # усечение: умолчание первым (runner._grid21)
            vals = [axis["default"]] + [v for v in vals if v != axis["default"]][:n - 1]
        return min(n, len(vals)), vals
    lo, hi, step = axis["min"], axis["max"], axis["step"]
    if t == "IntSlider":
        count = int((hi - lo) // step) + 1
        return (count, [lo + k * step for k in range(count)]) if count <= n else (n, None)
    if t == "FloatLogSlider" or not step:
        return n, None
    n_steps = int(round((hi - lo) / step))
    return (n_steps + 1, [round(lo + k * step, 12) for k in range(n_steps + 1)]) if n_steps + 1 <= n else (n, None)


def _on_lattice(v, lo, step):
    q = (v - lo) / step
    return abs(q - round(q)) < 1e-6


def grid_problems(e, n):
    """(б) для одного ok-вызова: список строк (пустой — инвариант держится)."""
    axis, grid, frames = e["axis"], e["grid"], e["frames"]
    vals = [g["value"] for g in grid]
    problems = []
    exp_n, exp_vals = _expected(axis, n)
    if len(grid) != exp_n:
        problems.append(f"в сетке {len(grid)} значений, ожидалось {exp_n}")
    if [g["index"] for g in grid] != list(range(len(grid))):
        problems.append("индексы сетки не 0..n-1")
    if len(frames) != len(grid) or [f["index"] for f in frames] != [g["index"] for g in grid]:
        problems.append(f"кадров {len(frames)} != значений сетки {len(grid)}")
    if [f["default"] for f in frames].count(True) != 1:
        problems.append("кадр по умолчанию не один")
    di = axis["default_index"]
    if not isinstance(di, int) or not 0 <= di < len(grid) or vals[di] != axis["default"]:
        return problems + ["значение по умолчанию не в сетке"]
    if axis["default"] not in vals:
        return problems + ["значение по умолчанию не в сетке"]
    if exp_vals is not None:
        if vals != exp_vals:
            problems.append(f"значения сетки {vals} != ожидаемых {exp_vals}")
        return problems
    if vals != sorted(vals) or len(set(vals)) != len(vals):
        return problems + ["сетка не упорядочена или с повторами"]
    lo, hi, step = axis["min"], axis["max"], axis["step"]
    # ENV-47c: концы диапазона точные — левый край ползунка достижим, правый тоже.
    if vals[0] != lo:
        problems.append(f"левый конец диапазона {vals[0]!r} != min {lo!r} — ползунок не доходит до края")
    if vals[-1] != hi:
        problems.append(f"правый конец диапазона {vals[-1]!r} != max {hi!r} — ползунок не доходит до края")
    if axis["type"] != "FloatLogSlider" and step:
        if any(not _on_lattice(v, lo, step) for i, v in enumerate(vals) if di not in (i, 0, len(vals) - 1)):
            problems.append("значение вне решётки шага (кроме концов и умолчания)")
        unit = step
    else:
        unit = (hi - lo) / (len(vals) - 1)
    gaps = [vals[i + 1] - vals[i] for i in range(len(vals) - 1)]
    far = [g for i, g in enumerate(gaps) if i not in (di - 1, di)]   # у умолчания точка уступает место
    if far and (max(far) - min(far) > unit * (1 + 1e-6) or min(far) <= 0):
        problems.append(f"сетка не равномерная: промежутки {min(far):.6g}…{max(far):.6g} при шаге решётки {unit:.6g}")
    return problems


def _pairs(files, sha):
    """[(пути пары тем, sha пары)] — одна пара или список (мульти-фигура)."""
    if isinstance(files, dict):
        return [(files, sha or {})]
    return list(zip(files or [], sha or []))


def _sides(pairs):
    return [p[side] for p, _s in pairs for side in ("light", "dark") if p.get(side)]


def _frame_bytes(root, e):
    return sum((root / x).stat().st_size for f in e["frames"] for x in _sides(_pairs(f["files"], f["sha256"])))


def type_problems(root, e, svg_b):
    """(в) правило типа кадра по файлам на диске (`root` — figures/<slug>/)."""
    problems = []
    kinds = {f["kind"] for f in e["frames"]}
    if kinds == {"svg"} and _frame_bytes(root, e) > svg_b:
        problems.append(f"SVG-вызов {_frame_bytes(root, e)} байт > порога PNG {svg_b} — обязан быть PNG")
    if kinds == {"png"}:
        names = [x for f in e["frames"] for x in _sides(_pairs(f["files"], f["sha256"]))]
        ref = e.get("ref") or {}
        names += _sides(_pairs(ref, ref.get("sha256"))) + [x for m in ref.get("more") or [] for x in _sides([(m, m)])]
        if not names or not all(x.endswith(".png") for x in names):
            problems.append("у PNG-вызова кадры или эталон — не .png")
    return problems


def ref_problems(root, e):
    """(в) ENV-94: кадр по умолчанию == эталон живого вызова — по байтам файлов, в обеих темах; sha256
    манифеста — по файлам."""
    default = next((f for f in e["frames"] if f.get("default")), None)
    ref = e.get("ref") or {}
    if default is None or default["kind"] not in ("svg", "png") or not ref.get("sha256"):
        return []
    if e.get("default_matches_ref") is not True:
        return [f"кадр по умолчанию != эталона живого вызова (default_matches_ref={e.get('default_matches_ref')!r})"]
    frames, refs = _pairs(default["files"], default["sha256"]), _pairs(ref, ref["sha256"])
    refs += [(m, m.get("sha256") or {}) for m in ref.get("more") or []]
    if len(frames) != len(refs):
        return ["число фигур кадра по умолчанию != числу фигур эталона"]
    problems = []
    for (pf, ps), (pr, rs) in zip(frames, refs):
        for side in ("light", "dark"):
            if _sha256(root / pf[side]) != _sha256(root / pr[side]):
                problems.append(f"кадр по умолчанию ({side}) отличается от эталона __ref")
            if rs.get(side) != _sha256(root / pr[side]) or ps.get(side) != _sha256(root / pf[side]):
                problems.append(f"sha256 {side} в манифесте расходится с файлом")
    return problems


def _slugs():
    """[слаг] занятий с манифестом фигур (24)."""
    return sorted(d.name for d in FIG.iterdir() if d.is_dir() and (d / "manifest.json").is_file()
                  and d.name[:1] in "lp" and d.name[1:].isdigit())


def _stale():
    """{слаг: причина} манифестов, собранных не текущим инструментом или не текущим ноутбуком."""
    build = _load("figures_build_env47", FIG / "build.py")
    out = {}
    for slug in _slugs():
        m = json.loads((FIG / slug / "manifest.json").read_text(encoding="utf-8"))
        nb_sha, _req, tool_sha = build._env_hashes(build._find_lesson(slug))
        why = [name for name, got, want in (("tool_sha256", m.get("tool_sha256"), tool_sha),
                                            ("notebook_sha256", m.get("notebook_sha256"), nb_sha)) if got != want]
        if why:
            out[slug] = ",".join(why)
    return out


def _fresh_interact():
    """[(слаг, манифест)] актуальных манифестов с ключом interact."""
    stale = _stale()
    return [(slug, json.loads((FIG / slug / "manifest.json").read_text(encoding="utf-8")))
            for slug in _slugs() if slug not in stale]


# ---------------------------------------------------------------- (а): конфиг и исключения

def test_env47_config_grid20_png_threshold_and_overrides():
    """(а) сетка 20; порог SVG-вызова → PNG 1,5 МиБ меньше лимита вызова; лимит курса — 60 МиБ (решение
    заказчика под сетку 20); исключения — ровно известные, с обоснованием/задачей, `grid < 20`, ячейка есть
    в ноутбуке занятия."""
    cfg = _cfg()
    assert cfg["grid"] == 20 and cfg["limits"]["svg_call_mb"] == 1.5
    assert 0 < cfg["limits"]["svg_call_mb"] < cfg["limits"]["call_mb"] and cfg["limits"]["course_mb"] == 60
    got = [(ov["lesson"], ov["cell"], ov["grid"]) for ov in cfg["overrides"]]
    assert got == KNOWN_OVERRIDES, got
    for ov in cfg["overrides"]:
        assert 0 < ov["grid"] < cfg["grid"] and ov["reason"].strip() and ov["task"].strip(), ov
        lesson = next(d for d in COURSE.iterdir() if d.is_dir() and d.name.split(". ", 1)[0] == ov["lesson"][1:])
        nb = json.loads((lesson / "lecture.ipynb").read_text(encoding="utf-8"))
        ids = {(c.get("metadata") or {}).get("id") or c.get("id") for c in nb["cells"] if c.get("cell_type") == "code"}
        assert ov["cell"] in ids, f"ячейки {ov['cell']!r} нет в ноутбуке {ov['lesson']}"


def test_env47_expected_grid_mirrors_rule():
    """(а) независимый расчёт сетки: весь диапазон в 20 точек — все значения шага; шире — ровно n с концами;
    варианты и Checkbox; умолчание вне вариантов — первым."""
    f = lambda lo, hi, step, default, t="FloatSlider": {"type": t, "min": lo, "max": hi, "step": step,  # noqa: E731
                                                        "default": default}
    assert _expected(f(-2, 2, 0.25, 0.0), 20) == (17, [round(-2 + 0.25 * k, 2) for k in range(17)])
    assert _expected(f(0, 1, 0.1, 0.3), 20) == (11, [round(0.1 * k, 12) for k in range(11)])
    assert _expected(f(0, 4, 0.1, 2.486), 20) == (20, None) and _expected(f(0, 4, 0.1, 2.486), 10) == (10, None)
    assert _expected(f(1, 50, 1, 5, "IntSlider"), 20) == (20, None)
    assert _expected(f(1, 20, 1, 5, "IntSlider"), 20) == (20, list(range(1, 21)))
    assert _expected({"type": "Dropdown", "default": "b", "options": [["a", "a"], ["b", "b"]]}, 20) == (2, ["a", "b"])
    assert _expected({"type": "Dropdown", "default": "x", "options": [["a", "a"], ["b", "b"]]}, 20) == (3, ["x", "a", "b"])
    assert _expected({"type": "Dropdown", "default": "b", "options": [["a", "a"], ["b", "b"]]}, 1) == (1, ["b"])
    assert _expected({"type": "Checkbox", "default": True}, 20) == (2, [False, True])
    assert _expected(f(0, 1, None, 0.5), 20) == (20, None)


# ---------------------------------------------------------------- (б), (в): сетка и тип кадра

def test_env47_fresh_manifests_grid20_frames_and_frame_type():
    """(б), (в) на каждом ok-вызове актуальных манифестов; есть хотя бы один PNG-вызов (порог сработал)."""
    cfg = _cfg()
    svg_b = int(cfg["limits"]["svg_call_mb"] * MIB)
    problems, kinds, fresh = [], {}, _fresh_interact()
    assert len(fresh) >= 3, f"актуальных манифестов с interact меньше трёх: {[s for s, _m in fresh]}"
    for slug, m in fresh:
        for e in m["interact"]:
            tag = f"{slug}/{e['cell']}#{e['call']}"
            if e["status"] != "ok":
                # при 9 точках все 33 вызова были ok: потеря кадров (бюджет, вес) на сетке 20 — регрессия,
                # а не новое состояние; лечится соло-перевыполнением или явным исключением в overrides
                problems.append(f"{tag}: статус {e['status']} ({e.get('reason')}: {e.get('detail')})")
                continue
            n = _grid_budget(cfg, slug, e["cell"])
            problems += [f"{tag}: {p}" for p in grid_problems(e, n) + type_problems(FIG / slug, e, svg_b)
                         + ref_problems(FIG / slug, e)]
            kinds[e["frames"][0]["kind"]] = kinds.get(e["frames"][0]["kind"], 0) + 1
    assert problems == [], "\n".join(problems)
    assert kinds.get("png", 0) >= 1, f"ни один вызов не переснят PNG-парами: {kinds}"


def test_env47_detectors(tmp_path):
    """Детекторы (б), (в) на копии актуального артефакта: убрать кадр, сгустить сетку, сдвинуть умолчание,
    увести конец диапазона, подменить PNG-эталон, объявить тяжёлый SVG-вызов лёгким — проверщики это видят."""
    cfg = _cfg()
    fresh = _fresh_interact()
    twenty = next(((copy.deepcopy(e), slug) for slug, m in fresh for e in m["interact"]
                   if e["status"] == "ok" and len(e["grid"]) == 20), None)
    assert twenty is not None, "нет актуального вызова с 20 значениями сетки"
    e, slug = twenty
    n = _grid_budget(cfg, slug, e["cell"])
    assert grid_problems(e, n) == [] and ref_problems(FIG / slug, e) == [], "эталон детекторов сам с проблемами"
    a = copy.deepcopy(e)
    a["frames"].pop(7)
    assert any("кадров" in p for p in grid_problems(a, n)), "убранный кадр не замечен"
    b = copy.deepcopy(e)
    b["grid"] = b["grid"][::2]
    assert any("в сетке" in p for p in grid_problems(b, n)), "сгустившаяся сетка не замечена"
    c = copy.deepcopy(e)
    c["axis"]["default"] = c["axis"]["default"] + 1e9
    assert any("умолчанию" in p for p in grid_problems(c, n)), "умолчание вне сетки не замечено"
    d = copy.deepcopy(e)
    d["grid"][-1]["value"] = d["grid"][-1]["value"] - (d["axis"]["step"] or 1)
    assert any("конец" in p for p in grid_problems(d, n)), "ускользнувший правый конец диапазона не замечен"
    d0 = copy.deepcopy(e)
    d0["grid"][0]["value"] = d0["grid"][0]["value"] + (d0["axis"]["step"] or 1)
    assert any("конец" in p for p in grid_problems(d0, n)), "ускользнувший левый конец диапазона не замечен"
    heavy = next(((copy.deepcopy(x), s) for s, m in fresh for x in m["interact"]
                  if x["status"] == "ok" and x["frames"][0]["kind"] == "png"), None)
    assert heavy is not None, "нет актуального PNG-вызова — детектор подмены эталона не на что навести"
    he, hslug = heavy
    assert type_problems(FIG / hslug, he, svg_b=1) == [] and ref_problems(FIG / hslug, he) == []
    copy_dir = tmp_path / hslug
    shutil.copytree(FIG / hslug / "interact", copy_dir / "interact")
    (copy_dir / he["ref"]["light"]).write_bytes(b"not the live figure")
    assert "кадр по умолчанию (light) отличается от эталона __ref" in ref_problems(copy_dir, he), "подменённый PNG-эталон не замечен"
    as_svg = copy.deepcopy(he)
    for f in as_svg["frames"]:
        f["kind"] = "svg"
    assert type_problems(FIG / hslug, as_svg, svg_b=1), "тяжёлый вызов, объявленный SVG-кадрами, не замечен"
    assert type_problems(FIG / hslug, dict(as_svg, frames=as_svg["frames"][:1]), svg_b=3 * MIB) == [], \
        "один маленький кадр ошибочно объявлен тяжелее порога"


# ---------------------------------------------------------------- (г), (д): бюджет и раскатка

def test_env47_course_fits_budget():
    """(г) сумма файлов figures/*/interact ≤ лимита курса (60 МиБ; был 30 — поднят заказчиком под сетку 20)."""
    cfg = _cfg()
    total = sum(p.stat().st_size for d in FIG.glob("*/interact") for p in d.rglob("*") if p.is_file())
    assert cfg["limits"]["course_mb"] == 60 and total <= cfg["limits"]["course_mb"] * MIB, total


def test_env47_rollout_complete():
    """(д) все манифесты собраны текущим инструментом и ноутбуками; иначе — xfail с точным списком ждущих
    (перевыполнение: python figures/build.py --lesson <номер>)."""
    stale = _stale()
    if stale:
        pytest.xfail(f"ждут перевыполнения ({len(stale)}): "
                     + ", ".join(f"{s} ({why})" for s, why in sorted(stale.items())))
    assert stale == {}


@pytest.mark.slow
@pytest.mark.xfail(strict=True, reason="ENV-47: не разобрано — в синтетическом прогоне нет PNG-файла кадра по "
                   "умолчанию (reports/coder-ENV-47.md, §6)")
def test_env47_svg_threshold_switches_frames_to_png(tmp_path, monkeypatch):
    """(в) механизм порога на синтетическом ноутбуке производственным путём: с порогом 1 КиБ вызов снят
    PNG-парами, эталон — PNG живого вызова (кадр по умолчанию == эталон по байтам); с настоящим порогом тот же
    вызов — SVG с SVG-эталоном; вывод ячейки в обоих прогонах один и тот же (PNG-копия его не меняет)."""
    pytest.importorskip("ipywidgets")
    pytest.importorskip("nbclient")
    import test_ENV21 as t21
    runner = t21._load("figures_runner_env47", FIG / "runner.py")
    cfg = json.loads((FIG / "interact.json").read_text(encoding="utf-8"))
    low = tmp_path / "low.json"
    low.write_text(json.dumps(dict(cfg, limits=dict(cfg["limits"], svg_call_mb=0.001))), encoding="utf-8")

    def run(config_path):
        monkeypatch.setattr(t21, "INTERACT_JSON", config_path)
        work = tmp_path / config_path.stem
        work.mkdir()
        nb, _orig, cands, calls, capture = t21._run_synthetic(runner, work, with_frames=True)
        out = work / "inter"
        out.mkdir()
        entries = runner._interact_entries(calls.get("calls", []), cands, {}, capture, out)
        texts = [t21._texts(c) for c in nb.cells if not (c.get("id") or "").startswith("_figures")]
        return next(e for e in entries if e["cell"] == "demo1"), out, texts   # пути записи — от out/

    png, out, texts_png = run(low)
    assert png["status"] == "ok" and {f["kind"] for f in png["frames"]} == {"png"} and len(png["frames"]) == 17
    assert png["ref"]["light"].endswith(".png") and png["ref"]["dark"].endswith(".png")
    assert png["default_matches_ref"] is True and ref_problems(out, png) == [] and type_problems(out, png, 1024) == []
    svg, out_svg, texts_svg = run(FIG / "interact.json")
    assert {f["kind"] for f in svg["frames"]} == {"svg"} and svg["ref"]["light"].endswith(".svg")
    assert svg["default_matches_ref"] is True and ref_problems(out_svg, svg) == []
    assert texts_png == texts_svg, "PNG-копия живого вызова изменила выводы ячеек"
