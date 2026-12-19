"""Тесты ENV-21a (пилот предрасчитанной интерактивности, specs/ENV-21.md): лекция 06.

Инварианты:
- ENV-93 (структура): `figures/interact.json` — закрытая схема; ключ `interact` манифеста — записи с
  `cell`, `call`, `status` из закрытого множества; у `ok` — ось, сетка (индексы 0..n-1, без дублей,
  содержит `default`), `fixed`, кадры; у `static` — причина из закрытого множества и без кадров;
  файлы существуют, sha256 совпадает, лимиты файла/вызова/занятия/курса.
- ENV-94 (контент): число кадров = число значений сетки; кадр `default == true` ровно один и совпадает
  с эталоном живого вызова `__ref` (sha256 light и dark); `text == first_text`; значения `value=`
  в repr сохранённого widget-view равны `axis.default`/`fixed[].value`.
- ENV-96 (покрытие, часть 21a): независимый AST-пересчёт теста по 24 ноутбукам → 35 вызовов
  `interact(` с распределением из спеки; кандидаты л06 = записи манифеста, у каждого один статус;
  `numcheck.py`/`num_explained.py` не читают `figures/*/interact/`.
- ENV-32 (кадры не меняют ноутбук, synthetic slow-тест): выводы ячеек с кадрами и без равны;
  RNG восстанавливается; служебные ячейки пусты и не «зависают»; обёртка ловит все формы (H1–H4).

Детекторы обязательны: убрать кадр, поменять sha256, `len(frames) != len(grid)`, подменить кадр по
умолчанию — красный.

ENV-21b (слайдер предрасчитанных кадров в чтении, specs/ENV-21.md §F, §G):
- ENV-95 (= ENV-88 бэклога, контентный): чтение не обращается к ядру ни при загрузке, ни при работе
  слайдера — карточка кадров в render.js стоит раньше заглушек ENV-13/14 и не ссылается на ядро (модуль
  слайдера не импортирует kernel.js/widgets.js, в его коде нет WebSocket/server.json//api/); read.js
  не запускает ячейки с кадрами сам (запуск — только ▶ и ?autorun=1, ENV-98); в бандле у ячеек l06
  запись `interact.status == "ok"`, `len(frames) == len(grid)`, файлы пары light/dark и эталон лежат
  в `figures/l06/interact/` с sha256 манифеста; нет кадра или иной sha256 — BuildError.
  Процедурная часть (headless Chrome по стенду: 0 запросов к /api, 0 ws при загрузке и перетаскивании)
  — отчёт reports/coder-ENV-21b.md, в pytest воспроизводится статически (импорт-граф read.html).

ENV-22 (anywidget для FigureWidget л10, ADR 0040):
- ENV-22a (покрытие, л10): три вызова л10, чьи функции возвращают `go.FigureWidget`, сняты как
  plotly-кадры — `ok`, кадры одного файла `…__<k>.plotly.json` с sha256, в л10 нет `static`;
  эталон живого вызова — `…__ref.plotly.json`, кадр по умолчанию записан из него (`default_from_ref`,
  байты равны); `anywidget` закреплён в `tests/requirements-tests.txt` (без него FigureWidget в ядре падает).
- ENV-22b (контент, synthetic slow-тест): FigureWidget не показывается в кадровом вызове, кадр —
  JSON той же фигуры; эталон байт в байт равен JSON живого виджета interact, кадр по умолчанию — эталону
  (в том числе для функции с `np.random.Generator`); печать вызова — в кадре; кадры не меняют ноутбук
  (выводы, ГСЧ); `go.Figure` и matplotlib в том же прогоне — прежними путями (SVG с эталоном `__ref`).
"""
import ast
import copy
import hashlib
import importlib.util
import json
import posixpath
import re
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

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
# specs/ENV-21.md «Зачем»: вызовы `interact(` по лекциям на 5ba0598 (сумма 33); VIS-07 добавил по +1 в л07 и л09 (сумма 35)
AST_DISTRIBUTION = {"01": 1, "02": 2, "04": 3, "05": 4, "06": 2, "07": 3, "08": 2, "09": 3, "10": 3,
                    "11": 1, "12": 5, "13": 1, "14": 1, "15": 2, "16": 2}
# Расширение файла кадра по типу (runner: `_frame21`, `_interact_entry`); svg/png — пара `-light`/`-dark`.
FRAME_EXT = {"svg": "svg", "png": "png", "plotly": "plotly.json", "html": "html", "txt": "txt"}
# ENV-22 (ADR 0040): лекция 10 — единственное занятие, где функции interact возвращают `go.FigureWidget`.
L10 = "l10"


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


def _tool_stale(slug):
    """ENV-47: манифест собран прежним инструментом (tool_sha256 ≠ текущему) — ждёт перевыполнения."""
    build = _load("figures_build_stale", ROOT / "figures" / "build.py")
    return _manifest(slug).get("tool_sha256") != build._env_hashes(_lesson_dir(slug))[2]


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
    out.extend((ref[k], (ref.get("sha256") or {}).get(k)) for k in ("plotly",) if ref.get(k))   # ENV-22
    for extra in ref.get("more") or []:
        pairs(extra, extra.get("sha256"))
    return out


# ---------------------------------------------------------------- ENV-93: структура

def test_env_93_interact_json_closed_schema():
    """ENV-93: `figures/interact.json` — закрытая схема (A): version 1, сетка (ENV-47: 20), бюджет кадров
    (ENV-48: 240 с — 20 кадров самого медленного вызова л10 под нагрузкой не влезали в 120 с), лимиты
    файла/вызова/занятия/курса (D; лимит курса 60 МиБ — решение заказчика под сетку 20) и порог SVG-вызова → PNG
    (ENV-47), исключения — только с `reason` и `task`."""
    cfg = json.loads(INTERACT_JSON.read_text(encoding="utf-8"))
    assert set(cfg) == {"version", "grid", "frame_budget_s", "limits", "overrides"}
    assert cfg["version"] == 1 and cfg["grid"] == 20 and cfg["frame_budget_s"] == 240
    assert set(cfg["limits"]) == {"file_mb", "call_mb", "lesson_mb", "course_mb", "svg_call_mb"}
    assert cfg["limits"]["file_mb"] == 3 and cfg["limits"]["call_mb"] == 18
    assert cfg["limits"]["lesson_mb"] == 40 and cfg["limits"]["course_mb"] == 60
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
    лимиты файла (3 МБ), вызова (18 МБ), занятия (40 МБ), курса — из конфига (ENV-48)."""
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
        kind = frames[0]["kind"]
        for f in frames:
            if kind in ("svg", "png"):   # пара тем: отдельные файлы light/dark
                assert f["files"]["light"] == f"interact/{stem}__{f['index']}-light.{kind}"
                assert f["files"]["dark"] == f"interact/{stem}__{f['index']}-dark.{kind}"
            else:   # ENV-22: кадр одного файла (plotly JSON рендерит «Лекторий» в обеих темах; html/txt — так же)
                assert f["files"] is None, f"у кадра {kind} нет пары тем"
                assert set(f["sha256"]) == ({kind} if f.get(kind) else set()), f
                if f.get(kind):
                    assert f[kind] == f"interact/{stem}__{f['index']}.{FRAME_EXT[kind]}"
        if e["ref"] and kind in ("svg", "png"):
            assert e["ref"]["light"] == f"interact/{stem}__ref-light.{kind}"
            assert e["ref"]["dark"] == f"interact/{stem}__ref-dark.{kind}"
        elif e["ref"] and kind == "plotly":   # ENV-22: эталон FigureWidget — JSON живого вызова
            assert e["ref"]["plotly"] == f"interact/{stem}__ref.plotly.json"
            assert e.get("default_from_ref") is True and e["default_matches_ref"] is True, e["cell"]
            assert (out / e["ref"]["plotly"]).read_bytes() == (out / frames[di]["plotly"]).read_bytes(), \
                "кадр по умолчанию не равен эталону живого вызова"
        elif kind in ("svg", "png"):
            raise AssertionError(f"у ok-записи с кадрами {kind} нет эталона __ref: {e['cell']}#{e['call']}")
    if (out / "interact").is_dir():
        lesson_bytes = sum(p.stat().st_size for p in (out / "interact").rglob("*") if p.is_file())
        referenced = {n for e in entries for n, _ in _entry_files(e)}
        for p in (out / "interact").rglob("*"):
            if p.is_file():
                assert p.relative_to(out).as_posix() in referenced, f"файл без записи: {p.name}"
    assert lesson_bytes <= 40 * MB
    course = sum(p.stat().st_size for d in FIG.glob("*/interact") for p in d.rglob("*") if p.is_file())
    # ENV-48: лимит курса читаем из конфига (60 МиБ с ENV-47 — решение заказчика под сетку 20; пин «30» устарел)
    assert course <= cfg["limits"]["course_mb"] * MB, course


def test_env_93_detector(tmp_path_factory):
    """ENV-93/94 (детекторы, валидатор `figures/build.py --verify`): настоящий артефакт л06 — без
    проблем; убрать кадр, поменять sha256, `len(frames) != len(grid)`, подменить кадр по умолчанию — красный."""
    build = _load("figures_build", ROOT / "figures" / "build.py")
    src = FIG / SLUG
    manifest = _manifest(SLUG)
    assert manifest["interact"], "пилот л06: ключ interact пуст"
    assert build._verify_interact(src, manifest) == []

    def check(mutate, drop=None):
        # ENV-48: каталог копии обязан называться слагом занятия — `--verify` берёт занятие из имени каталога
        # (исключения overrides, tool_sha256); во временном каталоге pytest `mktemp('l06')` даёт «l060».
        tmp = tmp_path_factory.mktemp(SLUG + "-copy") / SLUG
        tmp.mkdir()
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
    """ENV-96 (часть 21a): независимый AST-пересчёт по 24 ноутбукам — 35 вызовов с распределением из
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
    assert total == 35 and per_lesson == AST_DISTRIBUTION, per_lesson

    manifest = _manifest(SLUG)
    entries = manifest["interact"]
    nb = json.loads((_lesson_dir(SLUG) / "lecture.ipynb").read_text(encoding="utf-8"))
    cands = runner._interact_candidates(nb["cells"])
    assert len(cands) == 2 and {cid for cid, _ in cands.values()} == {e["cell"] for e in entries}
    assert len(entries) == sum(len(runner._ast_interact(src)) for _cid, src in cands.values())
    assert len({(e["cell"], e["call"]) for e in entries}) == len(entries), "статус не один на кандидата"
    assert all(e["status"] in STATUSES for e in entries)
    assert [e["status"] for e in entries] == ["ok", "ok"], entries
    # ENV-47: сетка 20; prior_mean (−2…2, шаг 0,25) помещается целиком — 17 значений, alpha — 20. Манифест
    # прежнего инструмента ждёт перевыполнения (test_ENV47::test_env47_rollout_complete): у него проверяем
    # только «кадры ↔ своя сетка» — 9 у инструмента до ENV-47, 17/20 у инструмента ENV-47 до ENV-48 (правка
    # interact.json в ENV-48 сменила tool_sha256, и перевыполненные им манифесты снова ждут очереди).
    sizes = [len(e["frames"]) for e in entries]
    assert sizes == [len(e["grid"]) for e in entries], entries
    if not _tool_stale(SLUG):
        assert sizes == [17, 20], entries

    for rel in ("tests/numcheck.py", "tests/num_explained.py"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "interact" not in text, f"{rel} читает figures/*/interact/"


def _l10_grid(cell):
    """Число точек вызова л10: первая подходящая запись overrides, иначе сетка конфига (как в исполнителе)."""
    cfg = json.loads(INTERACT_JSON.read_text(encoding="utf-8"))
    return next((int(ov["grid"]) for ov in cfg["overrides"] if ov.get("lesson") == L10 and ov.get("cell") == cell),
                int(cfg["grid"]))


def test_env_22_l10_figure_widget_calls_shot_as_plotly_frames():
    """ENV-22a (ADR 0040): л10 — единственное занятие, где функции interact возвращают `go.FigureWidget`
    (до ENV-22 все три вызова были `static`/`error`: «Please install anywidget»). Теперь записи ↔ ячейки
    с `interact(` и `FigureWidget(` взаимно однозначны; каждая — `ok`, кадры по сетке конфига (ENV-47: 20 точек)
    одного типа `plotly`, кадр — один файл `<cell>__<ось>__<k>.plotly.json` (пары тем нет: тему применяет
    «Лекторий»), sha256 совпадает, кадр по умолчанию один и стоит на `default_index`. Эталон живого вызова —
    `<cell>__<ось>__ref.plotly.json` (JSON FigureWidget, который показал `interact`); кадр по умолчанию
    не пересчитывался (`default_from_ref`), его байты равны эталону (`default_matches_ref`); `anywidget`
    закреплён в пинах."""
    manifest = _manifest(L10)
    entries = manifest["interact"]
    nb = json.loads((_lesson_dir(L10) / "lecture.ipynb").read_text(encoding="utf-8"))
    runner = _load("figures_runner", ROOT / "figures" / "runner.py")
    cands = runner._interact_candidates(nb["cells"])
    widget_cells = {runner._cell_id(c) for c in nb["cells"] if c.get("cell_type") == "code"
                    and "FigureWidget(" in runner._source(c)}
    assert len(cands) == len(widget_cells) == len(entries) == 3
    assert {cid for cid, _ in cands.values()} == widget_cells == {e["cell"] for e in entries}
    assert len({(e["cell"], e["call"]) for e in entries}) == 3, "статус не один на кандидата"
    out = FIG / L10
    for e in entries:
        assert e["status"] == "ok" and e["reason"] is None, (e["cell"], e["status"], e.get("reason"))
        axis, grid, frames = e["axis"], e["grid"], e["frames"]
        # ENV-48: л10 перевыполнен текущим инструментом — у каждого вызова столько кадров, сколько задаёт конфиг
        # (сетка 20; исключение — только записью overrides с reason/task, за ними следят тесты ENV-47).
        n = _l10_grid(e["cell"])
        assert len(frames) == len(grid) == n and [f["index"] for f in frames] == list(range(n)), e["cell"]
        assert {f["kind"] for f in frames} == {"plotly"}, e["cell"]
        di = axis["default_index"]
        assert [f["default"] for f in frames].count(True) == 1 and frames[di]["default"] is True
        for f in frames:
            p = out / f["plotly"]
            assert p.parent == out / "interact", p
            assert p.name == f"{e['cell']}__{axis['name']}__{f['index']}.plotly.json", p.name
            assert p.stat().st_size <= 3 * MB and f["bytes"] == p.stat().st_size, p.name
            assert _sha256(p) == f["sha256"]["plotly"], f"sha256 не совпадает: {p.name}"
            assert json.loads(p.read_text(encoding="utf-8")).get("data"), f"кадр без данных фигуры: {p.name}"
        # эталон живого вызова; кадр по умолчанию записан из него — байты равны
        ref = e["ref"]
        assert isinstance(ref, dict) and set(ref) == {"plotly", "sha256"}, (e["cell"], ref)
        assert ref["plotly"] == f"interact/{e['cell']}__{axis['name']}__ref.plotly.json", ref["plotly"]
        assert set(ref["sha256"]) == {"plotly"}
        rp = out / ref["plotly"]
        assert rp.is_file() and _sha256(rp) == ref["sha256"]["plotly"], rp
        assert json.loads(rp.read_text(encoding="utf-8")).get("data"), "эталон без данных фигуры"
        assert e.get("default_from_ref") is True, e["cell"]
        assert e["default_matches_ref"] is True, e["cell"]
        assert (out / frames[di]["plotly"]).read_bytes() == rp.read_bytes(), \
            "кадр по умолчанию побайтно не равен эталону живого вызова"
    pins = (ROOT / "tests" / "requirements-tests.txt").read_text(encoding="utf-8")
    assert re.search(r"^anywidget==\d+\.\d+\.\d+$", pins, re.M), "anywidget не закреплён в пинах"


def test_env_22_verify_checks_plotly_ref(tmp_path):
    """ENV-22 (решение ведущего: отдельный файл эталона + узкая правка верификатора `figures/build.py`):
    `--verify` знает эталон plotly-кадров `<cell>__<ось>__ref.plotly.json` — файл есть, sha256 сходится,
    лимит файла — и сверяет кадр по умолчанию с эталоном. Настоящий артефакт л10 — без проблем; подменить
    байты эталона, убрать файл эталона, раздуть эталон за 3 МиБ, подменить кадр по умолчанию другим кадром,
    подменить sha256 кадра в манифесте — красный; plotly-кадры без эталона (`go.Figure`) по-прежнему
    проходят. До правки эталон считался «файлом без записи в манифесте», а его sha256 не проверялся."""
    build = _load("figures_build", ROOT / "figures" / "build.py")
    manifest = _manifest(L10)
    entries = manifest["interact"]
    assert entries and all(isinstance(e.get("ref"), dict) and e["ref"].get("plotly") for e in entries)
    src, out = FIG / L10, tmp_path / "l10"
    shutil.copytree(src / "interact", out / "interact")
    e0 = entries[0]
    tag = f"interact {e0['cell']}#{e0['call']}"
    ref, di = out / e0["ref"]["plotly"], e0["axis"]["default_index"]
    frame, other = out / e0["frames"][di]["plotly"], out / e0["frames"][di - 1]["plotly"]
    ref_bytes, frame_bytes = ref.read_bytes(), frame.read_bytes()

    def check(mutate=None):
        m = copy.deepcopy(manifest)
        res = build._verify_interact(out, m if mutate is None else mutate(m))
        ref.write_bytes(ref_bytes)
        frame.write_bytes(frame_bytes)
        return res

    assert check() == []
    # эталон подменен / удален / раздут за лимит файла
    ref.write_bytes(ref_bytes + b" ")
    assert f"{e0['ref']['plotly']}: sha256 не совпадает с манифестом" in check(), "эталон не сверяется по sha256"
    ref.unlink()
    assert f"{tag} ref: нет файла {e0['ref']['plotly']}" in check(), "отсутствие эталона не замечено"
    big = b" " * (3 * MB + 1)
    ref.write_bytes(big)

    def big_sha(m):
        m["interact"][0]["ref"]["sha256"]["plotly"] = _sha256(ref)
        return m
    assert any(p == f"{e0['ref']['plotly']}: {len(big)} байт > {build.LIMIT_FILE} (3 МБ)" for p in check(big_sha)), \
        "лимит файла не проверяется на эталоне"
    # кадр по умолчанию не равен эталону: байты файла либо sha256 в манифесте
    frame.write_bytes(other.read_bytes())
    assert f"{e0['frames'][di]['plotly']}: sha256 не совпадает с манифестом" in check(), "подмена кадра не замечена"

    def other_sha(m):
        m["interact"][0]["frames"][di]["sha256"]["plotly"] = m["interact"][0]["frames"][di - 1]["sha256"]["plotly"]
        return m
    assert f"{tag}: кадр по умолчанию отличается от эталона живого вызова __ref" in check(other_sha), \
        "расхождение кадра по умолчанию с эталоном не замечено"

    def no_ref(m):   # plotly-кадры без эталона (go.Figure) — прежняя форма
        m["interact"][0]["ref"] = None
        m["interact"][0].pop("default_from_ref", None)
        m["interact"][0]["default_matches_ref"] = None
        ref.unlink()
        return m
    assert check(no_ref) == [], "запись с plotly-кадрами без эталона перестала проходить"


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


def _run_synthetic(runner, work, with_frames, raw=None):
    """Прогон синтетического ноутбука производственным путём (setup-ячейка, служебные ячейки, лимиты).
    `raw` — ноутбук вместо `_synthetic_nb()` (ENV-22b)."""
    import nbformat
    sys.path.insert(0, str(ROOT / "tests"))
    from exec_helpers import execute_notebook

    raw = raw or _synthetic_nb()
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


def _stdout(cell):
    """Только stdout ячейки (без stderr-предупреждений ядра)."""
    return "".join("".join(o["text"]) if isinstance(o["text"], list) else o["text"]
                   for o in cell.get("outputs", []) if o.get("output_type") == "stream" and o.get("name") == "stdout")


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
    assert demo1["axis"]["default"] == 0.0 and demo1["axis"]["default_index"] == 8
    assert [(p["name"], p["type"], p["value"]) for p in demo1["fixed"]] == [
        ("n", "IntSlider", 5), ("label", "Dropdown", 0), ("flag", "Checkbox", True)]
    # ENV-47: сетка 20, весь диапазон (шаг 0,25 → 17 значений) помещается — все значения шага
    assert [p["value"] for p in demo1["grid"]] == [round(-2.0 + 0.25 * k, 2) for k in range(17)]
    assert len(demo1["frames"]) == len(demo1["grid"]) == 17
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


FW_NB = {"cells": [
    _cell("imports", "import random\nimport json as _json\nimport numpy as np\nimport matplotlib.pyplot as plt\n"
                     "import plotly.graph_objects as go\nfrom ipywidgets import FloatSlider, interact\n"
                     "SEED = 2026\nrandom.seed(SEED)\nnp.random.seed(SEED)\n"),
    # как в л10: функция interact возвращает FigureWidget с numpy-данными и печатает текст
    _cell("fw", '''def fw(k=1.0):
    x = np.linspace(0, 6, 20)
    print("k", k)
    return go.FigureWidget(go.Scatter(x=x, y=k * np.sin(x)))

interact(fw, k=FloatSlider(value=1.0, min=0.0, max=2.0, step=0.25))
'''),
    _cell("go", '''def plain(k=1.0):
    return go.Figure(go.Scatter(x=[0, 1, 2], y=[0, k, 0]))

interact(plain, k=FloatSlider(value=1.0, min=0.0, max=2.0, step=0.25))
'''),
    _cell("mpl", '''def mpl(k=1.0):
    print("rand", round(random.random(), 6))
    plt.figure(figsize=(3, 2))
    plt.plot([0, 1, 2], [0, k, 0])
    plt.show()

interact(mpl, k=FloatSlider(value=1.0, min=0.0, max=2.0, step=0.25))
'''),
    # как в code-035 л10: фигура зависит от глобального np.random.Generator — состояние объекта runner
    # не восстанавливает, повторный вызов с теми же аргументами даёт другой шум
    _cell("gen", '''_rng = np.random.default_rng(11)
def noisy(k=1.0):
    return go.FigureWidget(go.Scatter(y=k + _rng.random(12)))

interact(noisy, k=FloatSlider(value=1.0, min=0.0, max=2.0, step=0.25))
'''),
    # строки to_json() всех FigureWidget ядра на этот момент в порядке создания:
    # [живой из interact, виджеты кадров] — для fw, затем для noisy (кадр по умолчанию не пересчитывается)
    _cell("live", 'import warnings as _warnings\nimport ipywidgets as _iw\n'
                  '_warnings.simplefilter("ignore")   # Widget.widgets — deprecated API, реестр здесь удобнее всех\n'
                  '_fws = [w for w in _iw.Widget.widgets.values() '
                  'if callable(getattr(w, "to_plotly_json", None))]\n'
                  'print(_json.dumps([w.to_json() for w in _fws]))\n'),
    _cell("tail", "print('tail', round(random.random(), 6))\n"),
], "metadata": {}, "nbformat": 4, "nbformat_minor": 5}


def _no_uid(obj):
    """JSON фигуры без случайных `uid` (plotly присваивает uuid каждому новому trace и layout)."""
    if isinstance(obj, dict):
        return {k: _no_uid(v) for k, v in obj.items() if k != "uid"}
    if isinstance(obj, list):
        return [_no_uid(v) for v in obj]
    return obj


@pytest.mark.slow
def test_env_22_figure_widget_frames_match_live_widget(tmp_path):
    """ENV-22b (synthetic): вызов, чья функция возвращает `go.FigureWidget`, снимается как plotly-кадры
    (`ok`, 9 кадров по сетке, файлы `.plotly.json` с sha256); виджет в кадровом вызове не показывается
    (служебные ячейки пусты); эталон `__ref.plotly.json` байт в байт равен JSON живого виджета interact,
    кадр по умолчанию не пересчитывается, а записан из эталона (`default_from_ref`, байты равны,
    `default_matches_ref`) — в том числе для функции с `np.random.Generator`, где повторный вызов с теми же
    аргументами даёт другой шум; прочие значения сетки дают другие фигуры; печать вызова — в кадре
    (`text == first_text`); кадры не меняют ноутбук: выводы ячеек и ГСЧ равны прогону без кадров;
    `go.Figure` (plotly без эталона) и matplotlib (SVG с эталоном `__ref`) в том же прогоне — прежними
    путями."""
    pytest.importorskip("ipywidgets")
    pytest.importorskip("anywidget")
    pytest.importorskip("plotly")
    pytest.importorskip("nbclient")
    runner = _load("figures_runner", ROOT / "figures" / "runner.py")
    a_dir, b_dir = tmp_path / "a", tmp_path / "b"
    a_dir.mkdir()
    b_dir.mkdir()
    nb_a, orig_of, cands, calls, capture = _run_synthetic(runner, a_dir, with_frames=True, raw=FW_NB)
    nb_b = _run_synthetic(runner, b_dir, with_frames=False, raw=FW_NB)[0]

    svc = [c for c in nb_a.cells if (c.get("id") or "").startswith("_figures_")]
    assert len(svc) == 6, [c.get("id") for c in svc]   # setup + 4 служебные + flush
    assert all(c.get("outputs") in (None, []) for c in svc[1:]), "FigureWidget показан в кадровом вызове"
    assert all(c.get("execution_count") is not None for c in svc), "служебная ячейка не завершилась"
    by_id_b = {c.get("id"): c for c in nb_b.cells}
    for c in nb_a.cells:
        if (c.get("id") or "").startswith("_figures_") or c.get("id") == "live":
            continue   # `live` перечисляет FigureWidget ядра — её вывод по определению зависит от кадров
        assert _texts(c) == _texts(by_id_b[c.get("id")]), f"выводы изменились: {c.get('id')}"
        assert not any(o.get("output_type") == "error" for o in c.get("outputs", [])), c.get("id")

    out = tmp_path / "inter"   # как в runner: `<out>/interact/<имя>`, в записи — путь `interact/<имя>`
    (out / "interact").mkdir(parents=True)
    entries = runner._interact_entries(calls.get("calls", []), cands, {}, capture, out / "interact")
    by_cell = {(e["cell"], e["call"]): e for e in entries}
    assert not calls.get("register_errors"), calls.get("register_errors")
    assert sorted(by_cell) == [("fw", 1), ("gen", 1), ("go", 1), ("mpl", 1)]
    assert all(e["status"] == "ok" and e["reason"] is None for e in entries), [
        (e["cell"], e["status"], e.get("reason"), e.get("detail")) for e in entries]
    for e in entries:
        assert e["axis"]["name"] == "k" and e["axis"]["default_index"] == 4
        assert [f["index"] for f in e["frames"]] == list(range(9))
        assert sum(1 for f in e["frames"] if f["default"]) == 1 and e["frames"][4]["default"] is True
    fw, go_, mpl = by_cell[("fw", 1)], by_cell[("go", 1)], by_cell[("mpl", 1)]
    gen = by_cell[("gen", 1)]
    for e in (fw, go_, gen):   # plotly-кадры: один файл на кадр, пары тем нет
        assert {f["kind"] for f in e["frames"]} == {"plotly"}
        for f in e["frames"]:
            assert f["files"] is None and set(f["sha256"]) == {"plotly"}
            assert f["plotly"] == f"interact/{e['cell']}__k__{f['index']}.plotly.json"
            assert _sha256(out / f["plotly"]) == f["sha256"]["plotly"] and f["bytes"] == (out / f["plotly"]).stat().st_size
    assert go_["ref"] is None and "default_from_ref" not in go_, "у go.Figure эталона-виджета нет"
    assert fw["first_text"] == "k 1.0\n" and {f["text"] for f in fw["frames"]} == {
        f"k {g['value']}\n" for g in fw["grid"]}, "печать вызова не попала в кадр"
    default = fw["frames"][4]
    assert default["text"] == fw["first_text"]
    # matplotlib в том же прогоне — прежним путём: SVG, пара тем, эталон живого вызова
    assert {f["kind"] for f in mpl["frames"]} == {"svg"} and mpl["default_matches_ref"] is True
    mpl_default = next(f for f in mpl["frames"] if f["default"])
    assert mpl_default["sha256"] == mpl["ref"]["sha256"]
    assert mpl_default["text"] == mpl["first_text"] and mpl["first_text"].startswith("rand "), \
        "печать matplotlib-вызова не попала в кадр"
    # строки to_json() всех FigureWidget ядра (прогон без кадров: 2 живых; с кадрами: живой + 8 кадров на вызов —
    # кадр по умолчанию не пересчитывается)
    raw_b = json.loads(_stdout(by_id_b["live"]))
    raw_a = json.loads(_stdout(next(c for c in nb_a.cells if c.get("id") == "live")))
    assert len(raw_b) == 2 and len(raw_a) == 18, (len(raw_b), len(raw_a))
    assert [round(g["value"], 2) for g in fw["grid"]] == [i * 0.25 for i in range(9)]
    for e, live_raw, k0 in ((fw, raw_b[0], raw_a[:9]), (gen, raw_b[1], raw_a[9:])):
        # эталон __ref — байт в байт JSON живого виджета interact; кадр по умолчанию — байт в байт эталон
        assert e["ref"]["plotly"] == f"interact/{e['cell']}__k__ref.plotly.json"
        assert e.get("default_from_ref") is True and e["default_matches_ref"] is True, e["cell"]
        ref_bytes = (out / e["ref"]["plotly"]).read_bytes()
        assert ref_bytes == live_raw.encode("utf-8"), f"эталон не равен живому выводу: {e['cell']}"
        assert _sha256(out / e["ref"]["plotly"]) == e["ref"]["sha256"]["plotly"]
        assert (out / e["frames"][4]["plotly"]).read_bytes() == ref_bytes, "кадр по умолчанию != эталон"
        assert [i for i, s in enumerate(k0) if _no_uid(json.loads(s)) == _no_uid(json.loads(live_raw))] == [0], \
            f"дефолтный кадр пересчитывался: {e['cell']}"
        assert len({json.dumps(_no_uid(json.loads(s)), sort_keys=True) for s in k0[1:]}) == 8, \
            "кадры разных k совпали"
    # Generator: повторный вызов с теми же аргументами даёт другой шум — поэтому кадр по умолчанию берётся
    # из эталона; без пересчёта шумы кадров сетки с k != 1.0 от эталона отличаются данными
    gen_fig = _no_uid(json.loads(raw_b[1]))
    assert all(_no_uid(json.loads(s)) != gen_fig for s in raw_a[10:])
    assert gen["first_text"] == "" and {f["text"] for f in gen["frames"]} == {""}, "noisy не печатает"
    assert "".join(_texts(next(c for c in nb_a.cells if c.get("id") == "tail"))) == "".join(_texts(by_id_b["tail"]))


# ---------------------------------------------------------------- ENV-21b: ENV-95 (= ENV-88 бэклога)

ENV = ROOT / "env"
COLOR_LITERAL = re.compile(r"#(?:fff(?:fff)?|000(?:000)?)(?![\da-f])|(?:white|black)(?![-a-z0-9])")


def _text(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def _fn_body(src, signature):
    """Текст функции от строки-заголовка до парной закрывающей скобки (скобки в строках не считаются)."""
    at = src.find(signature)
    assert at >= 0, signature
    i = src.index("{", at)
    depth, quote = 0, None
    while i < len(src):
        ch = src[i]
        if quote:
            if ch == "\\":
                i += 2
                continue
            if ch == quote:
                quote = None
        elif ch in "'\"`":
            quote = ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return src[at:i + 1]
        i += 1
    raise AssertionError(f"нет парной скобки: {signature}")


def _import_graph(entry):
    """Транзитивное замыкание статических импортов модуля (пути относительно env/)."""
    seen, stack = set(), [entry]
    while stack:
        rel = stack.pop()
        if rel in seen:
            continue
        seen.add(rel)
        src = _text("env", rel)
        for m in re.finditer(r"(?:import\s+[^;]*?\sfrom\s*|import\s*\(\s*)'(\.{1,2}/[^']+)'", src):
            stack.append(posixpath.normpath(posixpath.join(posixpath.dirname(rel), m.group(1))))
    return seen


def test_env95_slider_replaces_stubs_and_never_touches_kernel():
    """ENV-95 (= ENV-88 бэклога): карточка кадров раньше заглушек; её код и импорт-граф без ядра;
    запуск — только ▶ в окне ведущего (чтение статично с ENV-26); смена темы — кадр по умолчанию; слайдер —
    нативный range."""
    r = _text("env", "js", "render.js")
    rd = _text("env", "js", "read.js")
    css = _text("env", "css", "app.css")

    # Карточка предрасчитанного интерактива — раньше заглушек ENV-13/14 и вместо сохранённых выводов;
    # после ▶ (runState done/error/running выше) — живые выводы, как раньше.
    outputs = _fn_body(r, "function outputsFor(cell, opts)")
    pre = outputs.index("if (precomputedInteract(cell)) return cellOut(precalcBox(cell), cell.i);")
    assert pre < outputs.index("if (isInteractive(cell) && !(cell.outputs && cell.outputs.length)) return cellOut(interactiveCard(cell, opts), cell.i);")
    assert pre < outputs.index("return outputsDiv(cell, Object.assign({}, opts, { cellIndex: cell.i }));")
    assert outputs.index("st.status === 'done' || st.status === 'error'") < pre
    assert outputs.index("st.status === 'running'") < pre
    assert "if (isInteractive(cell) || cell.interact) {" in _fn_body(r, "function renderCode(el, cell, opts)")

    # Запись с кадрами — только `ok` с сеткой и кадрами 1:1 и именованной осью; иначе карточки нет.
    pred = _fn_body(r, "export function precomputedInteract(cell)")
    for token in ("it.status !== 'ok'", "it.frames.length !== it.grid.length", "!it.grid.length", "!it.axis.name", "return null"):
        assert token in pred, token

    section = r[r.index("// ---- ENV-21b: предрасчитанные кадры"):r.index("function solutionDetails(")]
    # Код слайдера не знает о ядре: только статика бандла (кадры, txt/html/plotly кадра и его соседей).
    for bad in ("WebSocket", "/api/", "server.json", "kernel", "executeWithLimit", "interactiveCard(", "widget-stub"):
        assert bad not in section, bad
    for token in ("frameText(fr.html)", "frameText(fr.plotly)", "frameText(fr.txt)"):
        assert token in section, token
    # Модуль слайдера не тянет ядро даже транзитивно: render.js импортирует только тему и палитру plotly,
    # в его графе нет kernel.js/widgets.js и ни один модуль графа не упоминает server.json/WebSocket//api/.
    # С ENV-26 (решение заказчика, 2026-12-11) чтение статично: импорт-граф read.js совпадает с графом
    # слайдера, адрес ядра не читает никто (0 запросов при открытии — ENV-103/104, tests/test_ENV26.py).
    assert sorted(re.findall(r"from '(\./[^']+)'", r)) == ["./plotly-theme.js", "./theme.js"]
    slider_graph = _import_graph("js/render.js")
    assert {"js/render.js", "js/theme.js", "js/plotly-theme.js"} <= slider_graph
    assert not slider_graph & {"js/kernel.js", "js/widgets.js"}
    graph = _import_graph("js/read.js")
    assert slider_graph <= graph and not graph & {"js/kernel.js", "js/widgets.js"}
    for rel in slider_graph:
        src = _text("env", rel)
        for bad in ("WebSocket", "/api/", "server.json", "XMLHttpRequest", "fetch("):
            assert bad not in src or (rel == "js/render.js" and bad == "fetch("), (rel, bad)
    assert "server.json" not in rd

    # Нативный range по индексам сетки: min 0, max n-1, step 1; событие `input` — без дебаунса;
    # <output> связан с ползунком; aria-label = «параметр = значение»; прочие параметры — одна строка
    # «зафиксировано при сборке: a = 1.0 · b = 1000» (подпись — repr как в repr виджета, из build.py).
    box = _fn_body(r, "function precalcBox(cell, it)")
    ctl = _fn_body(r, "function axisControl(box, it, cell, k0)")
    for token in ("box.className = 'outputs precalc';", "box.setAttribute('data-precalc', it.axis.name);",
                  "renderFrameMedia(media, fr0);", "document.createElement('output')", "value.htmlFor = input.id;",
                  "fixed.textContent = 'зафиксировано при сборке: '",
                  "it.fixed.map((p) => p.name + ' = ' + (p.label || fmtValue(p.value))).join(' · ');"):
        assert token in box, token
    for token in ("input.type = 'range';", "input.min = '0';", "input.max = String(it.grid.length - 1);",
                  "input.step = '1';", "input.addEventListener('input', () => set(parseInt(input.value, 10)));",
                  "input.type = 'checkbox';", "input.className = 'precalc-select';"):
        assert token in ctl, token
    assert "setTimeout" not in ctl and "debounce" not in section
    upd = _fn_body(r, "function updateControl(box, it, k)")
    assert "box.input.setAttribute('aria-label', it.axis.name + ' = ' + g.label);" in upd
    assert "box.value.textContent = g.label;" in upd
    # Подстановка кадра мгновенная: у единственной пары <img> меняется только src; соседи k±1 предзагружены.
    show = _fn_body(r, "function showFrame(box, it, k)")
    for token in ("imgs[2 * j].src = p.light;", "imgs[2 * j + 1].src = p.dark;", "preloadFrame(it, k - 1);", "preloadFrame(it, k + 1);"):
        assert token in show, token
    assert "const img = new Image();" in _fn_body(r, "function preloadFrame(it, k)")
    # Тема — та же пара <img>, что у фигур ENV-09 (светлая/тёмная выбирается CSS темы).
    media = _fn_body(r, "function renderFrameMedia(el, fr)")
    assert "renderFigurePair(el, p);" in media and "renderHtml(el, html)" in media and "renderPlotly(el, spec, false)" in media

    # Пометки: «предрасчитан при сборке (N значений)» / «не предрасчитан (причина)»; где есть ▶ — подсказка
    # о живом расчёте; прежние тексты ENV-13/14 на месте.
    mark = _fn_body(r, "function interactiveMark(cell, opts)")
    for token in ("'Интерактив · предрасчитан при сборке ('", "'Интерактив не предрасчитан ('", "'; ▶ — живой расчёт'",
                  "'Интерактив · нажмите ▶, чтобы получить виджет'", "if (!isInteractive(cell) && !it) return null;",
                  "pre.grid.length + ' ' + pluralRu(pre.grid.length, ['значение', 'значения', 'значений']) + ')'",
                  "'Интерактив не предрасчитан (' + it.reason + (why ? '): ' + why : ')') + run"):
        assert token in mark, token

    # Чтение: ячейки с кадрами никто не запускает. С ENV-26 в чтении нет запуска вовсе — ни ▶, ни догона,
    # ни ?autorun=1 (tests/test_ENV26.py); смена темы перерисовывает урок (кадр по умолчанию, положение
    # ползунка не хранится).
    assert "precalc" not in rd and ".interact" not in rd and "interact_more" not in rd
    assert "requestRun" not in rd and "runControls" not in rd and "\u25b6" not in rd
    assert "subscribe(() => { const y = window.scrollY; renderAll(); window.scrollTo(0, y); });" in rd

    # Слайдер в обеих темах из палитры (без системного серого): дорожка var(--border), заполнение и ползунок
    # var(--accent); без цветовых литералов и без filter (ENV-38, ENV-89).
    block = css[css.index("/* ---- ENV-21b:"):]
    for token in (".outputs.precalc {", ".precalc-control {", ".precalc-range {", ".precalc-range::-webkit-slider-thumb {",
                  ".precalc-range::-moz-range-thumb {", "background: var(--accent);", "var(--precalc-fill, 0%)"):
        assert token in block, token
    assert not COLOR_LITERAL.search(block) and "filter" not in block.lower()
    assert "pre.precalc-text[hidden] { display: none; }" in block


def test_env95_bundle_carries_precomputed_frames(built_site):
    """ENV-95 (= ENV-88 бэклога): в бандле у ячеек l06 `interact.status == "ok"`, кадров столько же,
    сколько значений сетки, пара light/dark и эталон лежат в figures/l06/interact/ с sha256 манифеста."""
    env_dir = built_site.out / "env"
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]

    data = json.loads((env_dir / "data" / f"{SLUG}.json").read_text(encoding="utf-8"))
    by_id = {c["id"]: c for c in data["cells"]}
    manifest = json.loads((FIG / SLUG / "manifest.json").read_text(encoding="utf-8"))
    entries = [e for e in manifest["interact"] if e.get("status") == "ok" and e.get("cell")]
    assert len(entries) >= 2
    referenced = set()
    for e in entries:
        c = by_id[e["cell"]]
        it = c["interact"]
        assert it["status"] == "ok" and c["type"] == "code"
        assert c["interactive"] is False            # запись кадров не подменяет ENV-89 (виджет не сохранён)
        assert len(it["frames"]) == len(it["grid"]) == len(e["grid"])
        assert [f["index"] for f in it["frames"]] == [g["index"] for g in it["grid"]]
        assert it["axis"]["name"] == e["axis"]["name"] and it["axis"]["default_index"] == e["axis"]["default_index"]
        assert [p["label"] for p in it["fixed"]] == [repr(p["value"]) for p in e["fixed"]]   # «3.0», не «3»
        assert it["ref"]["light"].startswith(f"figures/{SLUG}/interact/") and it["ref"]["dark"].startswith(f"figures/{SLUG}/interact/")
        for fr, src in zip(it["frames"], e["frames"]):
            for side in ("light", "dark"):
                rel = fr["files"][side]
                assert rel == f"figures/{SLUG}/" + src["files"][side]
                assert (env_dir / rel).is_file(), rel
                assert _sha256(env_dir / rel) == src["sha256"][side] == fr["sha256"][side], rel
                referenced.add(rel)
        for side in ("light", "dark"):
            rel = it["ref"][side]
            assert (env_dir / rel).is_file() and _sha256(env_dir / rel) == it["ref"]["sha256"][side], rel
            referenced.add(rel)
    for cid in ("gen043", "gen056"):
        assert by_id[cid]["interact"]["status"] == "ok", cid
    # остальные занятия — как раньше (без записей interact), пока фигуры не пересобраны с кадрами
    for entry in json.loads((env_dir / "manifest.json").read_text(encoding="utf-8"))["lessons"]:
        lesson = json.loads((env_dir / "data" / f'{entry["slug"]}.json').read_text(encoding="utf-8"))
        hits = [c for c in lesson["cells"] if c.get("interact")]
        src = FIG / entry["slug"] / "manifest.json"
        expect = {e["cell"] for e in (json.loads(src.read_text(encoding="utf-8")).get("interact") or []) if e.get("cell")}
        assert {c["id"] for c in hits} == expect, entry["slug"]
        for c in hits:
            assert c["interact"]["status"] in ("ok", "static")
    # в данных не осталось «сырых» путей манифеста (относительно figures/<slug>/) — только от корня бандла
    text = (env_dir / "data" / f"{SLUG}.json").read_text(encoding="utf-8")
    assert '"interact/' not in text
    # в бандле ровно файлы, на которые ссылается манифест
    bundled = {str(p.relative_to(env_dir)).replace("\\", "/") for p in (env_dir / "figures" / SLUG / "interact").iterdir()}
    assert bundled == {f"figures/{SLUG}/{rel}" for rel in _manifest_interact_files(manifest)}


def _manifest_interact_files(manifest):
    out = set()
    for e in manifest.get("interact") or []:
        for fr in e.get("frames") or []:
            files = fr.get("files") or []
            for pair in (files if isinstance(files, list) else [files]):
                for side in ("light", "dark"):
                    if pair.get(side):
                        out.add(pair[side])
            for key in ("txt", "html", "plotly"):
                if fr.get(key):
                    out.add(fr[key])
        ref = e.get("ref") or {}
        for r in [ref] + list(ref.get("more") or []):
            for side in ("light", "dark"):
                if r.get(side):
                    out.add(r[side])
    return out


def _mini_interact_figures(root, slug="l06"):
    """Минимальный `figures/<slug>/` с одним ok-вызовом (кадр-пара + эталон) — как после figures/build.py."""
    d = root / slug / "interact"
    d.mkdir(parents=True)
    files = {}
    for name, body in (("c1__mu__0-light.svg", b"<svg/>"), ("c1__mu__0-dark.svg", b"<svg/>"),
                       ("c1__mu__ref-light.svg", b"<svg/>"), ("c1__mu__ref-dark.svg", b"<svg/>")):
        (d / name).write_bytes(body)
        files[name] = hashlib.sha256(body).hexdigest()
    entry = {
        "cell": "c1", "call": 1, "status": "ok",
        "axis": {"name": "mu", "type": "FloatSlider", "default": 0.0, "default_index": 0, "min": 0.0, "max": 0.0, "step": 1.0},
        "grid": [{"index": 0, "value": 0.0, "label": "0.0"}],
        "fixed": [{"name": "sigma", "type": "FloatSlider", "value": 3.0}, {"name": "n", "type": "IntSlider", "value": 1000}],
        "frames": [{"index": 0, "value": 0.0, "default": True, "kind": "svg", "text": "",
                    "files": {"light": "interact/c1__mu__0-light.svg", "dark": "interact/c1__mu__0-dark.svg"},
                    "sha256": {"light": files["c1__mu__0-light.svg"], "dark": files["c1__mu__0-dark.svg"]}}],
        "ref": {"light": "interact/c1__mu__ref-light.svg", "dark": "interact/c1__mu__ref-dark.svg",
                "sha256": {"light": files["c1__mu__ref-light.svg"], "dark": files["c1__mu__ref-dark.svg"]}},
        "first_text": "", "default_matches_ref": True,
    }
    (root / slug / "manifest.json").write_text(json.dumps({"interact": [entry]}), encoding="utf-8")
    return entry


def test_env95_build_copies_frames_and_fails_on_missing_or_changed_frame(tmp_path):
    """ENV-95: pass-through манифеста — пути от корня бандла, файлы скопированы; нет кадра или иной sha256 —
    BuildError (детекторы); без манифеста/ключа данные не меняются (None); `static` сжимается до причины."""
    env = _load("env_build_env21b", ROOT / "env" / "build.py")
    lesson = SimpleNamespace(id="1.06", slug="l06", number=6)

    fig = tmp_path / "figures"
    assert env._load_interact(lesson, tmp_path / "env", figures_root=fig) is None     # нет манифеста
    (fig / "l06").mkdir(parents=True)
    (fig / "l06" / "manifest.json").write_text("{}", encoding="utf-8")
    assert env._load_interact(lesson, tmp_path / "env", figures_root=fig) is None     # нет ключа interact
    assert not (tmp_path / "env").exists()

    entry = _mini_interact_figures(fig)
    out = tmp_path / "bundle"
    got = env._load_interact(lesson, out, figures_root=fig)
    it = got["c1"][0]
    assert it["status"] == "ok" and it["axis"]["name"] == "mu"
    assert it["frames"][0]["files"] == {"light": "figures/l06/interact/c1__mu__0-light.svg", "dark": "figures/l06/interact/c1__mu__0-dark.svg"}
    assert it["ref"]["light"] == "figures/l06/interact/c1__mu__ref-light.svg"
    assert it["fixed"] == [{"name": "sigma", "type": "FloatSlider", "value": 3.0, "label": "3.0"},
                           {"name": "n", "type": "IntSlider", "value": 1000, "label": "1000"}]
    for name in ("c1__mu__0-light.svg", "c1__mu__0-dark.svg", "c1__mu__ref-light.svg", "c1__mu__ref-dark.svg"):
        assert (out / "figures" / "l06" / "interact" / name).is_file(), name

    # `static` — только причина (и расшифровка), без кадров и сетки; запись без ячейки пропускается.
    manifest = json.loads((fig / "l06" / "manifest.json").read_text(encoding="utf-8"))
    manifest["interact"] += [
        {"cell": "c2", "call": 1, "status": "static", "reason": "manual", "detail": "кнопка"},
        {"cell": None, "call": 1, "status": "static", "reason": "not_executed", "detail": "псевдоним"}]
    (fig / "l06" / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    got = env._load_interact(lesson, tmp_path / "bundle2", figures_root=fig)
    assert sorted(got) == ["c1", "c2"]
    assert got["c2"] == [{"cell": "c2", "call": 1, "status": "static", "reason": "manual", "detail": "кнопка"}]
    manifest["interact"][1]["status"] = "broken"
    (fig / "l06" / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(env.BuildError, match="статусом 'broken'"):
        env._load_interact(lesson, tmp_path / "bundle3", figures_root=fig)
    manifest["interact"].pop(1)
    (fig / "l06" / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    # Детекторы: испорченный байт кадра → расхождение sha256; убранный файл → «нет файла кадра».
    frame = fig / "l06" / "interact" / "c1__mu__0-dark.svg"
    frame.write_bytes(b"<svg>changed</svg>")
    with pytest.raises(env.BuildError, match="sha256 кадра .* расходится"):
        env._load_interact(lesson, tmp_path / "bundle4", figures_root=fig)
    frame.unlink()
    with pytest.raises(env.BuildError, match="нет файла кадра interact/c1__mu__0-dark.svg"):
        env._load_interact(lesson, tmp_path / "bundle5", figures_root=fig)
    assert entry["frames"][0]["default"] is True
