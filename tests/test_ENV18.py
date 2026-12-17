"""Тесты ENV-18 (поячеечный профиль лимитов, ADR 0036 D9): `figures/timeouts.json`.

Спеки `specs/ENV-18.md` нет — задача задана записью IMPROVEMENT-BACKLOG.md ENV-18 и брифом ведущего
(отчёт reports/coder-ENV-18.md). Инварианты:

- ENV-82 (структура): у каждой ячейки с индивидуальным лимитом есть запись в `figures/timeouts.json`
  с обоснованием (`reason`) и задачей (`task`); ячейки без записи используют значения D9 — 300 с на
  ячейку, 30 с на interact-ячейку, 2400 с на ноутбук. Запись: закрытый набор полей, ключ
  `lesson`/`cell` уникален, `cell` — устойчивый id существующей code-ячейки (не `c<индекс>`),
  `cell_timeout` — целое 300…3600; конфиг входит в `tool_sha256` (правка профиля делает кэш STALE).
  Записей две, обе л10 по 900 с: `code-heatmap` (задача ENV-18) и `code-powerloss-heatmap` (та же сетка;
  выявлена первым официальным прогоном ENV-18 — таймаут D9 300 с, раньше маскировался ручным
  `--cell-timeout 900`; лимит 900 согласован ведущим, ENV-83).
- ENV-83 (исполняемость): официальный прогон л10 — `python figures/build.py --lesson 10 --force` без
  ручных флагов — даёт `code-heatmap` лимит 900 с. Сам прогон в Docker — процедура (отчёт кодера);
  здесь проверяется проводка: команда `build.py` для л10 не передаёт лимитов, а `runner.py` с
  аргументами по умолчанию читает профиль сам и отдаёт `execute_notebook` политику, где
  `code-heatmap` = 900, `code-powerloss-heatmap` = 900, interact-ячейки = 30, прочие = 300,
  служебные — `frame_budget_s + 60`. Подменённый исполнитель заменяет сохранённые выводы, как nbclient
  (с ENV-58c в ноутбуке л10 хранятся выводы-изображения); детектор — вывод-изображение без захваченной
  фигуры останавливает `runner.py` до манифеста.

Детекторы обязательны: неизвестная ячейка, лимит вне 300…3600 (в том числе вещественный и строка),
пустое обоснование/задача, дубль ключа, лишнее/отсутствующее поле, `c<индекс>`, неверный слаг,
версия, ключ `by_lesson` — красный у `build.py` (`BuildError` до запуска Docker) и у `runner.py`
(`SystemExit` до старта ядра), с одинаковым приговором.
"""
import copy
import importlib.util
import inspect
import json
import re
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
C1 = "1. Дизайн и анализ экспериментов"
FIG = ROOT / "figures"
TIMEOUTS_JSON = FIG / "timeouts.json"
INTERACT_JSON = FIG / "interact.json"
FIELDS = {"lesson", "cell", "cell_timeout", "reason", "task"}
LO, HI = 300, 3600                                   # границы индивидуального лимита (ENV-18)
D9_CELL, D9_INTERACT, D9_TOTAL = 300, 30, 2400       # ADR 0036 D9 — лимиты по умолчанию
L10, HEAVY_CELL, HEAVY_LIMIT = "l10", "code-heatmap", 900
HEAVY2_CELL = "code-powerloss-heatmap"              # вторая тяжёлая ячейка той же сетки — тот же лимит
L10_PROFILE = {HEAVY_CELL: HEAVY_LIMIT, HEAVY2_CELL: HEAVY_LIMIT}
SLUGS = [f"l{n:02d}" for n in range(1, 18)] + [f"p{n}" for n in range(1, 8)]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def build():
    return _load("figures_build_env18", FIG / "build.py")


@pytest.fixture(scope="module")
def runner():
    return _load("figures_runner_env18", FIG / "runner.py")


# ---- помощники, независимые от инструмента (ноутбуки — через json, CLAUDE.md §8)

def _lesson_dir(slug):
    """Каталог занятия по слагу: `lNN` → `NN. …`, `pN` → `ПN. …`."""
    prefix = f"{int(slug[1:]):02d}. " if slug[0] == "l" else f"П{int(slug[1:])}. "
    found = sorted(d for d in (ROOT / C1).iterdir() if d.is_dir() and d.name.startswith(prefix))
    assert len(found) == 1, (slug, [d.name for d in found])
    return found[0]


def _cells(slug):
    """Ячейки ноутбука занятия: `lecture.ipynb`, если его нет — `practice.ipynb`."""
    d = _lesson_dir(slug)
    names = [d / name for name in ("lecture.ipynb", "practice.ipynb") if (d / name).is_file()]
    assert names, slug
    return json.loads(names[0].read_text(encoding="utf-8"))["cells"]


def _cid(cell):
    """Устойчивый id ячейки — `metadata.id`, затем `id` (тот же порядок, что в именах фигур)."""
    return (cell.get("metadata") or {}).get("id") or cell.get("id") or None


def _src(cell):
    src = cell.get("source", "")
    return "".join(src) if isinstance(src, list) else src


def _profile():
    return json.loads(TIMEOUTS_JSON.read_text(encoding="utf-8"))


def _config_problems(data):
    """Проверка профиля по формату задачи ENV-18 — своя, без функций `figures/`."""
    if not isinstance(data, dict) or set(data) != {"version", "by_cell"}:
        return ["корень: ровно ключи version и by_cell"]
    problems = [] if data["version"] == 1 else ["version != 1"]
    if not isinstance(data["by_cell"], list):
        return problems + ["by_cell — не список"]
    keys = set()
    for e in data["by_cell"]:
        if not isinstance(e, dict) or set(e) != FIELDS:
            problems.append(f"поля записи: {sorted(e) if isinstance(e, dict) else type(e).__name__}")
            continue
        tag = f"[{e['lesson']}/{e['cell']}]"
        if (e["lesson"], e["cell"]) in keys:
            problems.append(f"{tag}: дубль ключа lesson/cell")
        keys.add((e["lesson"], e["cell"]))
        if not (isinstance(e["lesson"], str) and re.fullmatch(r"l\d{2}|p\d", e["lesson"])):
            problems.append(f"{tag}: lesson — не слаг занятия")
            continue
        try:
            code_ids = [_cid(c) for c in _cells(e["lesson"]) if c.get("cell_type") == "code"]
        except AssertionError:
            problems.append(f"{tag}: занятия нет в курсе")
            continue
        if e["cell"] not in code_ids or re.fullmatch(r"c\d+", str(e["cell"])):
            problems.append(f"{tag}: cell — не устойчивый id code-ячейки ноутбука")
        if type(e["cell_timeout"]) is not int or not LO <= e["cell_timeout"] <= HI:
            problems.append(f"{tag}: cell_timeout — не целое {LO}…{HI}")
        for f in ("reason", "task"):
            if not (isinstance(e[f], str) and e[f].strip()):
                problems.append(f"{tag}: {f} пуст")
    return problems


def _bad_profiles():
    """Испорченный профиль на основе настоящего: имя дефекта → данные."""
    def make(fn):
        data = copy.deepcopy(_profile())
        fn(data)
        return data

    def entry(d):
        return d["by_cell"][0]

    return {
        "unknown_cell": make(lambda d: entry(d).update(cell="no-such-cell")),
        "over_3600": make(lambda d: entry(d).update(cell_timeout=HI + 1)),
        "under_300": make(lambda d: entry(d).update(cell_timeout=LO - 1)),
        "float_limit": make(lambda d: entry(d).update(cell_timeout=900.0)),
        "str_limit": make(lambda d: entry(d).update(cell_timeout="900")),
        "bool_limit": make(lambda d: entry(d).update(cell_timeout=True)),
        "empty_reason": make(lambda d: entry(d).update(reason="  ")),
        "empty_task": make(lambda d: entry(d).update(task="")),
        "duplicate_key": make(lambda d: d["by_cell"].append(copy.deepcopy(entry(d)))),
        "extra_field": make(lambda d: entry(d).update(note="лишнее поле")),
        "missing_field": make(lambda d: entry(d).pop("reason")),
        "positional_id": make(lambda d: entry(d).update(cell="c60")),
        "bad_slug": make(lambda d: entry(d).update(lesson="l1")),
        "unknown_lesson": make(lambda d: entry(d).update(lesson="l99")),
        "version_2": make(lambda d: d.update(version=2)),
        "by_lesson_key": make(lambda d: d.update(by_lesson=[])),
        "by_cell_not_list": make(lambda d: d.update(by_cell={})),
    }


# ---------------------------------------------------------------- ENV-82 (структура)

def test_env_82_profile_is_valid_and_names_its_cell():
    """Настоящий профиль действителен; записи ровно две, обе л10 с задачей ENV-18 и лимитом 900 с:
    `code-heatmap` (задача ENV-18) и `code-powerloss-heatmap` (найдена первым официальным прогоном)."""
    data = _profile()
    assert _config_problems(data) == []
    assert [(e["lesson"], e["cell"], e["cell_timeout"]) for e in data["by_cell"]] == [
        (L10, cid, limit) for cid, limit in L10_PROFILE.items()]
    for e in data["by_cell"]:
        assert e["reason"].strip() and e["task"] == "ENV-18"
        assert LO <= e["cell_timeout"] <= HI


def test_env_82_every_defect_is_caught_by_independent_check():
    """Детекторы: каждый дефект профиля замечается независимой проверкой."""
    for name, data in _bad_profiles().items():
        assert _config_problems(data), name


def test_env_82_profile_enters_cache_key(build, tmp_path, monkeypatch):
    """Конфиг — часть `tool_sha256` (ADR 0036 D3): изменение лимита меняет ключ кэша, старый манифест STALE."""
    assert "figures/timeouts.json" in build.TOOL_FILES
    root = tmp_path / "repo"
    (root / "tests").mkdir(parents=True)
    (root / "tests" / "requirements-tests.txt").write_bytes((ROOT / "tests" / "requirements-tests.txt").read_bytes())
    for rel in build.TOOL_FILES:
        dst = root / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes((ROOT / rel).read_bytes())
    monkeypatch.setattr(build, "ROOT", root)
    lesson = _lesson_dir(L10)
    before = build._env_hashes(lesson)[2]
    p = root / "figures" / "timeouts.json"
    data = json.loads(p.read_text(encoding="utf-8"))
    data["by_cell"][0]["cell_timeout"] += 1
    p.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    assert build._env_hashes(lesson)[2] != before


def test_env_82_tools_agree_for_all_lessons(build, runner):
    """24 занятия: вердикт `build.py` и `runner.py` совпадает; записи только у л10 (обе ячейки существуют
    в ноутбуке как code-ячейки); границы 300 и 3600 приняты, остальные занятия получают пустой профиль
    (их лимиты — значения D9)."""
    base = _profile()
    code10 = {_cid(c) for c in _cells(L10) if c.get("cell_type") == "code"}
    assert set(L10_PROFILE) <= code10
    for slug in SLUGS:
        cells = _cells(slug)
        expected = dict(L10_PROFILE) if slug == L10 else {}
        assert build._cell_timeouts(slug, cells) == runner._cell_timeouts(slug, cells) == expected, slug
        assert build._timeouts_problems(slug, cells, base) == [], slug
    cells10 = _cells(L10)
    for i, cid in enumerate(L10_PROFILE):
        for t in (LO, HEAVY_LIMIT, HI):
            data = copy.deepcopy(base)
            data["by_cell"][i]["cell_timeout"] = t
            want = dict(L10_PROFILE)
            want[cid] = t
            assert build._cell_timeouts(L10, cells10, data) == runner._cell_timeouts(L10, cells10, data) == want


@pytest.mark.parametrize("name", sorted(set(_bad_profiles()) - {"unknown_lesson"}))
def test_env_82_tools_refuse_bad_profile(build, runner, name):
    """Недействительный профиль — отказ у обоих инструментов с одинаковым приговором. Инструмент судит
    записи запускаемого занятия; запись про отсутствующее в курсе занятие ловит корпусная проверка выше."""
    cells, data = _cells(L10), _bad_profiles()[name]
    with pytest.raises(build.BuildError) as host:
        build._cell_timeouts(L10, cells, data)
    with pytest.raises(SystemExit) as in_container:
        runner._cell_timeouts(L10, cells, data)
    assert str(host.value) == str(in_container.value)
    assert str(host.value).startswith("figures/timeouts.json")


def test_env_82_missing_or_broken_config_is_an_error(build, runner, tmp_path, monkeypatch):
    """Без `figures/timeouts.json` (или с не-JSON в нём) инструмент не запускается: файл входит в ключ кэша."""
    for i, (mod, err) in enumerate(((build, build.BuildError), (runner, SystemExit))):
        root = tmp_path / f"tool{i}"                     # каждому инструменту — свой пустой «репозиторий»
        monkeypatch.setattr(mod, "ROOT", root)
        with pytest.raises(err, match="figures/timeouts.json не найден"):
            mod._load_timeouts()
        (root / "figures").mkdir(parents=True)
        (root / "figures" / "timeouts.json").write_text("{не json", encoding="utf-8")
        with pytest.raises(err, match="не JSON"):
            mod._load_timeouts()


# ---------------------------------------------------------------- ENV-83 (исполняемость)

class _Cell(dict):
    """Ячейка с доступом атрибутом, как `nbformat.NotebookNode` (политика читает `cell.cell_type`)."""

    def __getattr__(self, name):
        return self.get(name)


def test_env_83_policy_precedence(runner):
    """Политика лимитов: запись `by_cell` сильнее флагов (и 300 с, и 30 с interact), interact-ячейка — 30 с,
    прочие — 300 с, служебная — `frame_budget_s + 60`; старая сигнатура с тремя аргументами
    (tests/test_ENV21.py) работает как раньше."""
    cfg = json.loads(INTERACT_JSON.read_text(encoding="utf-8"))
    cells = [_Cell(c) for c in _cells(L10) if c.get("cell_type") == "code"]
    ids = [_cid(c) for c in cells]
    interact = [i for i, c in enumerate(cells) if "interact(" in _src(c)]
    assert interact and HEAVY_CELL in ids and HEAVY_CELL not in {ids[i] for i in interact}
    plain = next(i for i in range(len(cells)) if ids[i] not in L10_PROFILE and i not in interact)
    pol = runner._timeout_policy(cfg, D9_INTERACT, D9_CELL, {HEAVY_CELL: HEAVY_LIMIT})
    assert pol(0, cells[ids.index(HEAVY_CELL)]) == HEAVY_LIMIT
    assert {pol(0, cells[i]) for i in interact} == {D9_INTERACT}
    assert pol(0, cells[plain]) == D9_CELL
    for svc in ("_figures_frames_7", "_figures_flush"):
        assert pol(0, _Cell({"cell_type": "code", "id": svc})) == cfg["frame_budget_s"] + 60
    # ручной флаг не отменяет запись; запись сильнее лимита interact; без записи — значения флагов
    manual = runner._timeout_policy(cfg, 20, 60, {HEAVY_CELL: HEAVY_LIMIT, ids[interact[0]]: HEAVY_LIMIT})
    assert manual(0, cells[ids.index(HEAVY_CELL)]) == HEAVY_LIMIT
    assert manual(0, cells[interact[0]]) == HEAVY_LIMIT
    assert all(manual(0, cells[i]) == 20 for i in interact[1:])
    assert manual(0, cells[plain]) == 60
    legacy = runner._timeout_policy(cfg, 5, 60)      # три позиционных аргумента — как в test_ENV21
    assert legacy(0, cells[plain]) == 60 and legacy(0, cells[interact[0]]) == 5


def test_env_83_build_command_for_l10_has_no_manual_limits(build, monkeypatch, capsys):
    """Официальная команда л10 (`build.py --lesson 10 --force`): docker run … runner.py --lesson l10 … — без
    `--cell-timeout`/`--interact-timeout`; профиль напечатан до запуска. Прогон подменён (rc=1), манифест
    репозитория не трогается."""
    cmds = []

    def fake_run(cmd, *args, **kwargs):
        cmds.append(cmd)
        if "inspect" in cmd:
            return SimpleNamespace(returncode=0, stdout="sha256:" + "0" * 64, stderr="")
        return SimpleNamespace(returncode=1)

    monkeypatch.setattr(build.subprocess, "run", fake_run)
    monkeypatch.setattr(sys, "argv", ["build.py", "--lesson", "10", "--force"])
    with pytest.raises(SystemExit) as exc:
        build.main()
    assert exc.value.code == 1
    runs = [c for c in cmds if c[:2] == ["docker", "run"]]
    assert len(runs) == 1
    nb_sha, req_sha, tool_sha = build._env_hashes(build._find_lesson("10"))
    cmd = runs[0]
    assert cmd[cmd.index("/work/figures/runner.py"):] == [
        "/work/figures/runner.py", "--lesson", L10, "--nb-sha", nb_sha, "--req-sha", req_sha,
        "--tool-sha", tool_sha, "--docker-id", "sha256:" + "0" * 64, "--out", f"/work/figures/{L10}"]
    assert not {"--cell-timeout", "--interact-timeout"} & set(cmd)
    assert build._cell_timeouts(L10, _cells(L10)) == L10_PROFILE
    line = [ln for ln in capsys.readouterr().out.splitlines() if "индивидуальные лимиты" in ln]
    assert len(line) == 1
    for cid, limit in L10_PROFILE.items():
        assert f"{cid}={limit} с" in line[0]


def test_env_83_build_refuses_bad_profile_before_docker(build, monkeypatch):
    """Неизвестная ячейка и лимит > 3600 — `BuildError` до запуска Docker (ни одного docker run)."""
    for name, needle in (("unknown_cell", "нет среди code-ячеек"), ("over_3600", str(HI + 1))):
        cmds = []

        def fake_run(cmd, *args, **kwargs):
            cmds.append(cmd)
            return SimpleNamespace(returncode=0, stdout="sha256:" + "0" * 64, stderr="")

        monkeypatch.setattr(build.subprocess, "run", fake_run)
        monkeypatch.setattr(build, "_load_timeouts", lambda data=_bad_profiles()[name]: data)
        monkeypatch.setattr(sys, "argv", ["build.py", "--lesson", "10", "--force"])
        with pytest.raises(build.BuildError, match=needle) as exc:
            build.main()
        assert [c for c in cmds if c[:2] == ["docker", "run"]] == [], name
        assert str(exc.value).startswith("figures/timeouts.json"), name


def _fake_kernel_run(runner, tmp_path, monkeypatch, replace_outputs, inject_image=False):
    """`runner.main()` для л10 с аргументами по умолчанию и подменённым `exec_helpers` (ядро не стартует).
    Поддельный исполнитель запоминает политику лимитов; `replace_outputs=True` — ведёт себя как nbclient
    (`execute_cell` на `execute_input` заменяет сохранённые выводы ячейки выводами прогона): ядро ничего
    не посчитало — выводы пусты. `inject_image` — в копию прогона добавляется вывод-изображение ( ENV-83,
    детектор: без захвата фигур исполнитель обязан отказаться). Возвращает `seen`."""
    seen = {}

    def fake_execute(nb, **kwargs):
        policy = kwargs["cell_timeout"]
        seen["limits"] = {runner._cell_id(c) or f"#{i}": policy(i, c) for i, c in enumerate(nb.cells)}
        seen["kwargs"] = sorted(kwargs)
        seen["stored_images"] = sum(runner._n_images(c) for c in nb.cells)
        if replace_outputs:
            for c in nb.cells:
                c.outputs = []
        return nb

    fake = ModuleType("exec_helpers")
    fake.execute_notebook = fake_execute
    monkeypatch.setitem(sys.modules, "exec_helpers", fake)
    if inject_image:
        orig = runner._run_cells

        def run_cells(raw, cands, setup):
            cells, orig_of = orig(raw, cands, setup)
            cell = next(c for c in cells[1:] if c.get("cell_type") == "code")
            cell["outputs"] = list(cell.get("outputs") or []) + [
                {"output_type": "display_data", "metadata": {}, "data": {"image/png": "iVBORw0KGgo="}}]
            return cells, orig_of

        monkeypatch.setattr(runner, "_run_cells", run_cells)
    monkeypatch.setattr(sys, "argv", ["runner.py", "--lesson", "10", "--nb-sha", "x", "--req-sha", "x",
                                      "--tool-sha", "x", "--docker-id", "x", "--out", str(tmp_path / "out")])
    runner.main()
    return seen


def test_env_83_runner_default_args_apply_profile(runner, tmp_path, monkeypatch, capsys):
    """`runner.py --lesson 10` с аргументами по умолчанию (ровно то, что запускает `build.py`) читает профиль
    сам: политика, отданная `execute_notebook`, даёт `code-heatmap` 900 с, `code-powerloss-heatmap` 900 с,
    interact-ячейкам — 30, прочим ячейкам ноутбука — 300, служебным — `frame_budget_s + 60`; общий лимит
    ноутбука не переопределяется (по умолчанию 2400 с, D9). Ядро не стартует: `exec_helpers` подменён и,
    как nbclient, заменяет сохранённые выводы (с ENV-58c в л10 хранятся 3 вывода-изображения; подделка,
    возвращающая их нетронутыми, спотыкается о привязку фигур — см. детектор ниже)."""
    seen = _fake_kernel_run(runner, tmp_path, monkeypatch, replace_outputs=True)
    limits = seen["limits"]
    cfg = json.loads(INTERACT_JSON.read_text(encoding="utf-8"))
    code = [_cid(c) for c in _cells(L10) if c.get("cell_type") == "code"]
    interact_ids = {_cid(c) for c in _cells(L10)
                    if c.get("cell_type") == "code" and "interact(" in _src(c)}
    others = [cid for cid in code if cid and cid not in L10_PROFILE and cid not in interact_ids]
    assert interact_ids and others
    assert {cid: limits[cid] for cid in L10_PROFILE} == L10_PROFILE
    assert {limits[cid] for cid in interact_ids} == {D9_INTERACT}
    assert {limits[cid] for cid in others} == {D9_CELL}
    service = {k: v for k, v in limits.items() if k.startswith("_figures_frames_") or k == "_figures_flush"}
    assert service and set(service.values()) == {cfg["frame_budget_s"] + 60}
    assert "total_timeout" not in seen["kwargs"]
    helpers = _load("exec_helpers_env18", ROOT / "tests" / "exec_helpers.py")
    assert inspect.signature(helpers.execute_notebook).parameters["total_timeout"].default == D9_TOTAL
    err = capsys.readouterr().err
    assert f"TIMEOUTS cell={D9_CELL} interact={D9_INTERACT} by_cell=" in err
    assert f"by_cell={json.dumps(L10_PROFILE)}" in err
    manifest = json.loads((tmp_path / "out" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["figures"] == [] and manifest["slug"] == L10  # ядра не было — фигур не связано, манифест написан


def test_env_83_runner_refuses_images_without_capture(runner, tmp_path, monkeypatch, capsys):
    """Детектор ENV-83: вывод-изображение без захваченной фигуры — исполнитель останавливается (`runner.py`
    привязывает фигуры по выводам ячейки, а не по сохранённым в ноутбуке). Подделка, которая возвращает
    сохранённые выводы нетронутыми (как бывшая подделка теста выше до ENV-58c), снимает эту защиту;
    с явным выводом-изображением в копии прогона `main` падает ровно с этим приговором — до манифеста."""
    with pytest.raises(SystemExit, match=r"выводов-изображений \d+, захвачено фигур 0"):
        _fake_kernel_run(runner, tmp_path, monkeypatch, replace_outputs=False, inject_image=True)
    assert not (tmp_path / "out" / "manifest.json").exists()
    assert f"TIMEOUTS cell={D9_CELL} interact={D9_INTERACT}" in capsys.readouterr().err  # политика выдана до отказа
