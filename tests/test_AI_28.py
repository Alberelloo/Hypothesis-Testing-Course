"""Тесты AI-28: кейс P1 на П3, вторая пара (specs/AI-28.md, AI28-INV-1…7).

Все прогоны — на синтетической панели (`ai-track/variants/p3/synthetic_rossmann.py`, `write(dir, seed=7)`; DL-05,
DL-16), не на данных курса: это тестовая синтетика, а не Rossmann. Легенда — фикстура `ai-track/fixtures/variants-p3/`,
решения — фикстура `ai-track/fixtures/cases/p3-group/` (DL-23). Сеть, агенты и модели не вызываются.
"""
import ast
import hashlib
import importlib.util
import json
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import tomllib
from pathlib import Path

import pandas as pd
import pytest

TESTS = Path(__file__).resolve().parent
ROOT = TESTS.parent
AI = ROOT / "ai-track"
sys.path.insert(0, str(TESTS))
sys.path.insert(0, str(AI))
from _ai_p3_panels import network_blocked  # noqa: E402
from cases import common  # noqa: E402
from grader import compare, contracts  # noqa: E402
from variants.p3 import make_key as K  # noqa: E402
from variants.p3 import synthetic_rossmann as S  # noqa: E402

BASE = "d74dd70"
P3_DIR = K.lesson_dir()
P3 = P3_DIR.relative_to(ROOT).as_posix()
NB = json.loads((P3_DIR / "practice.ipynb").read_text(encoding="utf-8"))
CASE = AI / "cases" / "p3-group"
FIX = AI / "fixtures" / "variants-p3"
SOL = AI / "fixtures" / "cases" / "p3-group"
PANEL_TOML = AI / "variants" / "p3" / "panel.toml"
KNOWN_ERRORS = AI / "variants" / "p3" / "known_errors.toml"
KEYS = sorted((FIX / "keys").glob("*/*.json"))
TEMPLATE = json.loads((CASE / "task.template.json").read_text(encoding="utf-8"))
TASK_MD = (CASE / "task.md").read_text(encoding="utf-8")
TEACHER = (CASE / "teacher.md").read_text(encoding="utf-8")
RUBRIC = tomllib.loads((CASE / "rubric.toml").read_text(encoding="utf-8"))
PANEL_SEED = 7
CASE_FIELDS = ["naive_did_effect", "naive_did_se", "placebo_effect", "placebo_se", "did_matched_effect",
               "synth_effect", "yoy_effect", "yoy_se"]
HONEST = ("варианты различаются составом пула и параметрами эффекта в коридоре (DL-18); список директора и плацебо "
          "почти одинаковы у всех вариантов; публичный ноутбук П3 с решениями доступен агенту (D1.2); принятые варианты "
          "условны на отбор M1–M3")
FIXTURE_README_LINE = "ФИКСТУРА — эталонное решение для теста кейса, не раздаётся студентам."
ROSSMANN_HEADERS = ("Store,DayOfWeek,Date,Sales", "Store,StoreType")
RULES_LINK = "kaggle.com/competitions/rossmann-store-sales"
BREAK_ID = "b15-session-break"
CELL_RE = re.compile(r"`(cell-\d{3}|[a-z0-9]+-[a-z0-9-]+)`")


def key_of(path):
    return json.loads(path.read_text(encoding="utf-8"))


def variant_dir(variant_id):
    return FIX / "data" / variant_id


def manifest(variant_id):
    return json.loads((variant_dir(variant_id) / "manifest.json").read_text(encoding="utf-8"))


def sha256_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def data_rows(p):
    with open(p, "rb") as f:
        return sum(1 for _ in f) - 1


@pytest.fixture(scope="module")
def panel(tmp_path_factory):
    """Синтетическая панель (seed = 7, как фикстура AI-27) и её записи для task.json."""
    d = tmp_path_factory.mktemp("synthetic-panel")
    S.write(d, PANEL_SEED)
    entries = [{"path": f"data/{n}.csv", "sha256": sha256_file(d / f"{n}.csv"), "rows": data_rows(d / f"{n}.csv")}
               for n in ("train", "store")]
    return d, entries


def task_for(variant_id, entries, case=CASE):
    return common.make_task(case, variant_id, manifest(variant_id) + entries)


def case_copy(tmp_path):
    dst = tmp_path / CASE.name
    shutil.copytree(CASE, dst)
    return dst


def cells_by_id():
    return {c.get("id"): c for c in NB["cells"]}


def first_pair_code_ids():
    out = []
    for c in NB["cells"]:
        if c.get("id") == BREAK_ID:
            return out
        if c["cell_type"] == "code":
            out.append(c.get("id"))
    raise AssertionError("в ноутбуке П3 нет ячейки «Конец первой пары»")


# ---------------------------------------------------------------- AI28-INV-1
@pytest.mark.parametrize("key_path", KEYS, ids=[p.stem for p in KEYS])
def test_inv1_make_task_valid_and_key_fits(key_path, panel):
    """Критерий 1: make_task на легенде фикстуры + синтетической панели валиден, check_key == [], поля ⊆ reference."""
    _, entries = panel
    key = key_of(key_path)
    task = task_for(key["variant_id"], entries)
    assert list(contracts.validator("task").iter_errors(task)) == []
    assert task["task_id"] == key["task_id"] == K.TASK_ID and task["variant_id"] == key["variant_id"]
    assert task["data"] == manifest(key["variant_id"]) + entries
    assert compare.check_key(task, key) == []
    names = [f["name"] for f in task["fields"]]
    assert names == CASE_FIELDS and set(names) <= set(key["reference"])
    assert not {"adv_auc", "adv_perm_p"} & set(names)
    for f in task["fields"]:
        method, _, _, _, unit, _ = K.REFERENCE[f["name"]]
        assert f["allowed_methods"] == [method] and f["unit"] == unit and "mc" not in f, f["name"]
    print(key_path.stem, "check_key: []; поля:", names)


def test_inv1_panel_entries(tmp_path, panel):
    d, entries = panel
    with pytest.raises(ValueError, match="заполните panel.toml по первому запуску"):
        common.panel_entries(PANEL_TOML)
    real = tomllib.loads(PANEL_TOML.read_text(encoding="utf-8"))
    assert real["train_rows"] == 0 and real["store_rows"] == 0
    filled = {"handle": real["handle"], "version": 3, "train_sha256": entries[0]["sha256"],
              "train_rows": entries[0]["rows"], "store_sha256": entries[1]["sha256"], "store_rows": entries[1]["rows"]}
    p = tmp_path / "panel.toml"

    def write(cfg):
        p.write_text("".join(f"{k} = {json.dumps(v)}\n" for k, v in cfg.items()), encoding="utf-8")

    write(filled)
    assert common.panel_entries(p) == entries
    write({**filled, "store_rows": 0})
    with pytest.raises(ValueError, match="заполните panel.toml"):
        common.panel_entries(p)
    write({**filled, "train_sha256": ""})
    with pytest.raises(ValueError, match="заполните panel.toml"):
        common.panel_entries(p)
    assert len(pd.read_csv(d / "store.csv")) == entries[1]["rows"]
    print("panel_entries:", [(e["path"], e["rows"]) for e in entries])


# ---------------------------------------------------------------- AI28-INV-2
def test_inv2_case_errors_empty():
    """Критерий 2."""
    assert common.case_errors(CASE) == []


def test_inv2_contents():
    assert TEMPLATE["task_id"] == "p3-group-offline" and TEMPLATE["contract_version"] == 1
    assert "variant_id" not in TEMPLATE and "data" not in TEMPLATE
    assert len(TEMPLATE["required_checks"]) == 6
    assert common.checklist(TASK_MD) == TEMPLATE["required_checks"]
    assert set(common.tolerance_table(TEACHER).values()) == {"замкнутая форма"}
    honest = common.section(TEACHER, "Честное ограничение варианта")
    assert honest is not None and HONEST in honest
    assert "Ключ действителен только для версии панели из `panel.toml`" in TEACHER
    assert ("Подготовка папки варианта для грейдера: `pilot_stores.csv` варианта + `train.csv`, `store.csv` из кэша, "
            "sha256 сверить с `task.json`") in common.section(TEACHER, "Подготовка папки варианта для грейдера")
    for name in ("Допуски по полям", "План пары", "Таблица полей → ячейка ноутбука → единица",
                 "Что берётся без изменения", "Разбор после дедлайна", "Чек-лист перед раздачей",
                 "Как готовить вариант"):
        assert common.section(TEACHER, name) is not None, name
    assert "мост от первой пары" in common.section(TEACHER, "План пары")
    crit = RUBRIC["criteria"]
    assert RUBRIC["version"] == "p3-group-rubric-v1"
    assert [c["id"] for c in crit] == ["p3g-selection", "p3g-correction", "p3g-uncertainty", "p3g-decision",
                                       "p3g-verify"]
    assert [c["id"] for c in crit if c["key"] is True] == ["p3g-selection"]
    schema = json.loads((CASE / "results.case.schema.json").read_text(encoding="utf-8"))
    dec = schema["properties"]["decisions"]["properties"]
    assert dec["decision"]["enum"] == ["rollout_network", "new_randomized_wave", "stop"]
    assert dec["primary_estimate"]["enum"] == ["naive_did", "did_matched", "synth", "yoy"]
    assert dec["second_wave_as_evidence"]["enum"] == ["yes", "no"]
    assert schema["properties"]["values"]["required"] == CASE_FIELDS


def test_inv2_detector(tmp_path):
    case = case_copy(tmp_path)
    t = (case / "teacher.md").read_text(encoding="utf-8")
    (case / "teacher.md").write_text(t.replace("составом пула и параметрами эффекта", "составом пула"),
                                     encoding="utf-8")
    assert any("Честное ограничение" in e for e in common.case_errors(case))
    (case / "teacher.md").write_text(t.replace("| `yoy_se` | замкнутая форма |", "| `yoy_se` | Монте-Карло |"),
                                     encoding="utf-8")
    assert any("yoy_se" in e for e in common.case_errors(case))


# ---------------------------------------------------------------- AI28-INV-3
def _constant_values():
    """Константы первой пары, которые task.md не перепечатывает: PRE_WEEKS, WAVE*_START (cell-004),
    BUSINESS_SIZE (генератор П3), BREAKEVEN (печать cell-057)."""
    cells = cells_by_id()
    numbers, texts = set(), set()
    tree = ast.parse("".join(cells["cell-004"]["source"]))
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        name = node.targets[0].id
        if name == "PRE_WEEKS":
            numbers.add(str(node.value.value))
        elif name.startswith("WAVE"):
            day = pd.Timestamp(node.value.args[0].value)
            texts |= {day.strftime("%Y-%m-%d"), day.strftime("%d.%m.%Y"), day.strftime("%d.%m")}
    gen = ast.parse(K.generator_path().read_text(encoding="utf-8"))
    sizes = [n.value.value for n in gen.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") ==
             "BUSINESS_SIZE"]
    assert len(sizes) == 1
    numbers.add(str(sizes[0]))
    out = "".join("".join(o.get("text", "")) for o in cells["cell-057"].get("outputs", []))
    m = re.search(r"порог окупаемости: ([\d.]+)%", out)
    assert m, "печать порога окупаемости в cell-057 не найдена"
    numbers.add(m.group(1))
    assert len(numbers) == 3 and len(texts) == 6
    return numbers, texts


def constants_in(text):
    numbers, texts = _constant_values()
    found = set(re.findall(r"(?<![\w.,])\d+(?:\.\d+)?(?![\w]|\.\d)", text)) & numbers
    return sorted(found | {t for t in texts if t in text})


def test_inv3_cell_refs_exist_and_code():
    """Критерий 3: ссылки на ячейки в task.md/teacher.md существуют в practice.ipynb П3 и имеют тип code."""
    cells = cells_by_id()
    n = 0
    for name, text in (("task.md", TASK_MD), ("teacher.md", TEACHER)):
        refs = set(re.findall(r"cell-\d{3}", text)) | {m for m in CELL_RE.findall(text) if m in cells}
        assert refs, name
        for cid in sorted(refs):
            assert cid in cells, (name, cid)
            assert cells[cid]["cell_type"] == "code", (name, cid)
            n += 1
    print("AI28-INV-3: ссылок на ячейки:", n)


def test_inv3_no_first_pair_constants_in_task_md():
    assert constants_in(TASK_MD) == []
    for bad in ("PRE_WEEKS = 12 недель", "старт 2015-05-04", "порог 1.83%"):
        assert constants_in(bad), bad
    print("константы первой пары:", _constant_values())


def test_inv3_field_cell_unit_table():
    """«Таблица полей → ячейка ноутбука → единица»: строка return — цитата из указанной ячейки."""
    cells = cells_by_id()
    rows = common.table_rows(common.section(TEACHER, "Таблица полей → ячейка ноутбука → единица"))
    assert [r[0].strip("`") for r in rows] == CASE_FIELDS
    for r in rows:
        cid, ret, calc, unit = r[1].strip("`"), r[2].strip("`"), r[3].strip("`"), r[4]
        src = "".join(cells[cid]["source"])
        assert ret.startswith("return ") and ret in src, (r[0], cid)
        assert cells[calc]["cell_type"] == "code"
        assert unit == K.EFFECT_UNIT == next(f["unit"] for f in TEMPLATE["fields"] if f["name"] == r[0].strip("`"))


# ---------------------------------------------------------------- AI28-INV-4
CHILD = (
    "import runpy, socket, sys\n"
    "class _NoSocket:\n"
    "    def __init__(self, *a, **k):\n"
    "        raise RuntimeError('сеть в процессе грейдера запрещена тестом AI-28')\n"
    "socket.socket = _NoSocket\n"
    "sys.argv = ['grader'] + sys.argv[1:]\n"
    "runpy.run_module('grader', run_name='__main__', alter_sys=True)\n"
)


class _NoSocket:
    def __init__(self, *a, **k):
        raise RuntimeError("сеть в процессе pytest запрещена тестом AI-28")


def load_solution(kind):
    spec = importlib.util.spec_from_file_location(f"_p3sol_{kind.replace('-', '_')}", SOL / kind / "src" / "solution.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def build(tmp, variant_id, kind, panel_dir, entries):
    """Папка варианта (task.json + data/: легенда фикстуры + синтетическая панель) и папка сдачи."""
    task = task_for(variant_id, entries)
    var, sub = tmp / f"var-{kind}", tmp / f"sub-{kind}"
    for d in (var, sub):
        (d / "data").mkdir(parents=True)
        shutil.copy(variant_dir(variant_id) / "pilot_stores.csv", d / "data")
        for n in ("train.csv", "store.csv"):
            shutil.copy(panel_dir / n, d / "data" / n)
        for e in task["data"]:
            assert sha256_file(d / e["path"]) == e["sha256"], e["path"]
        (d / "task.json").write_text(json.dumps(task, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    shutil.copytree(SOL / kind / "src", sub / "src", ignore=shutil.ignore_patterns("__pycache__"))
    p = subprocess.run([sys.executable, "src/solution.py"], cwd=sub, capture_output=True, text=True,
                       stdin=subprocess.DEVNULL)
    assert p.returncode == 0, p.stderr[-2000:]
    return var, sub


def grade(tmp, key_path, kind, panel_dir, entries):
    variant_id = key_path.stem
    var, sub = build(tmp, variant_id, kind, panel_dir, entries)
    out = tmp / f"out-{kind}"
    args = ["--submission", str(sub), "--variant", str(var), "--key", str(key_path),
            "--repo-id", f"r-ai28{kind.replace('-', '')}", "--sha", "0" * 40, "--transport", "manual",
            "--out", str(out)]
    p = subprocess.run([sys.executable, "-c", CHILD, *args], cwd=AI, capture_output=True, text=True,
                       stdin=subprocess.DEVNULL)
    assert p.returncode == 0, p.stderr[-2000:]
    return p.stdout, json.loads((out / "report.full.json").read_text(encoding="utf-8"))


def expected_misconception(field):
    with open(KNOWN_ERRORS, "rb") as f:
        entries = [e for e in tomllib.load(f).values() if e["field"] == field]
    return entries[0]["misconception_id"] if entries else None


@pytest.mark.slow
@pytest.mark.parametrize("key_path", KEYS, ids=[p.stem for p in KEYS])
def test_inv4_end_to_end(tmp_path, monkeypatch, key_path, panel):
    """Критерий 4 — на синтетической панели (не на данных курса): эталонное решение → all_passed; наивный DiD
    в yoy_effect → fail у yoy_effect. Сокет подменён; решение сверено с исполнением ячеек ноутбука на той же панели."""
    panel_dir, entries = panel
    variant_id = key_path.stem
    key = key_of(key_path)
    monkeypatch.setattr(socket, "socket", _NoSocket)
    t0 = time.monotonic()
    # дрейф копии функций в решении против ячеек ноутбука: та же панель, та же легенда
    with network_blocked(), tempfile.TemporaryDirectory() as work:
        nb_panel = K.open_panel(panel_dir)
        ns = K.run_candidate(nb_panel, pd.read_csv(variant_dir(variant_id) / "pilot_stores.csv"), work)
    sol = load_solution("correct").run(_data_dir(tmp_path, variant_id, panel_dir))
    for name in CASE_FIELDS:
        nb_value = float(K._lookup(ns, K.REFERENCE[name][1]))
        (ref,) = key["reference"][name].values()
        assert sol["values"][name]["value"] == nb_value == ref["value"], name
    t1 = time.monotonic()
    stdout, rep = grade(tmp_path, key_path, "correct", panel_dir, entries)
    assert stdout == "report: all_passed\n"
    assert rep["summary"]["status"] == "all_passed"
    t2 = time.monotonic()
    stdout, rep = grade(tmp_path, key_path, "naive-yoy", panel_dir, entries)
    f = {x["field"]: x for x in rep["fields"]}
    assert f["yoy_effect"]["correctness"] == "fail"
    assert f["yoy_effect"].get("misconception_id") == expected_misconception("yoy_effect")
    assert [n for n, x in f.items() if x["correctness"] != "ok"] == ["yoy_effect"]
    assert rep["summary"]["status"] != "all_passed"
    t3 = time.monotonic()
    print(f"AI28-INV-4 {variant_id} (синтетическая панель): ноутбук {t1 - t0:.1f} с, correct {t2 - t1:.1f} с, "
          f"naive-yoy {t3 - t2:.1f} с; misconception_id yoy_effect = {f['yoy_effect'].get('misconception_id')}")


def _data_dir(tmp, variant_id, panel_dir):
    d = tmp / "direct-data"
    d.mkdir()
    shutil.copy(variant_dir(variant_id) / "pilot_stores.csv", d)
    for n in ("train.csv", "store.csv"):
        shutil.copy(panel_dir / n, d / n)
    return d


# ---------------------------------------------------------------- AI28-INV-5
def _git(*args):
    p = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT, capture_output=True)
    assert p.returncode == 0, p.stderr.decode("utf-8", "replace")
    return p.stdout


def test_inv5_p3_untouched():
    out = _git("diff", "--name-only", BASE, "--", f"{P3}/practice.ipynb", f"{P3}/README.md")
    assert out.decode("utf-8").strip() == ""


def test_inv5_no_panel_in_repo():
    files = [f for f in _git("ls-files", "-z").decode("utf-8").split("\0") if f]
    assert [f for f in files if Path(f).name in ("train.csv", "store.csv")] == []
    hits, n = [], 0
    for f in files:
        p = ROOT / f
        if not p.is_file():
            continue
        with open(p, "rb") as fh:
            first = fh.readline().decode("utf-8", "replace").lstrip("﻿").strip()
        n += 1
        if first.startswith(ROSSMANN_HEADERS):
            hits.append(f)
    assert hits == []
    print(f"AI28-INV-5: просмотрено файлов: {n}")


def test_inv5_no_panel_header_detector(tmp_path, panel):
    d, _ = panel
    first = (d / "store.csv").read_text(encoding="utf-8").splitlines()[0]
    assert first.startswith(ROSSMANN_HEADERS)


def test_inv5_no_reference_values_in_case_files():
    texts = {p.name: p.read_text(encoding="utf-8") for p in sorted(CASE.iterdir()) if p.is_file()}
    n = 0
    for kp in KEYS:
        for field, methods in key_of(kp)["reference"].items():
            for ref in methods.values():
                for s in {repr(ref["value"]), f"{ref['value']:.4g}"}:
                    n += 1
                    for name, text in texts.items():
                        assert s not in text, (kp.stem, field, s, name)
    print(f"AI28-INV-5: проверено строк значений: {n}, файлов кейса: {len(texts)}")


# ---------------------------------------------------------------- AI28-INV-6
def test_inv6_case_toml_and_texts(panel):
    cfg = tomllib.loads((CASE / "case.toml").read_text(encoding="utf-8"))
    assert cfg["panel_mode"] in ("commit", "local")
    assert cfg["panel_mode"] == "commit"
    assert cfg["gitignore"]["local"] == ["data/train.csv", "data/store.csv"]
    assert isinstance(cfg["github_file_limit_mb"], (int, float)) and cfg["github_file_limit_mb"] > 0
    assert "docs.github.com" in (CASE / "case.toml").read_text(encoding="utf-8")
    heads = re.findall(r"^#+\s+(.+)$", TASK_MD, flags=re.M)
    assert "Режим commit" in heads and "Режим local" in heads
    assert "действует режим, объявленный преподавателем при раздаче" in TASK_MD.lower()
    handle = tomllib.loads(PANEL_TOML.read_text(encoding="utf-8"))["handle"]
    assert RULES_LINK in TASK_MD and handle in TASK_MD
    prep = common.section(TEACHER, "Чек-лист перед раздачей")
    assert "репозиторий группы приватный" in prep.lower() and "AI-32/AI-36" in prep
    d, _ = panel
    size_mb = max((d / n).stat().st_size for n in ("train.csv", "store.csv")) / 2 ** 20
    assert common.check_panel_size(d, size_mb / 2)
    assert common.check_panel_size(d, cfg["github_file_limit_mb"]) == []
    print(f"AI28-INV-6: синтетическая панель, наибольший файл {size_mb:.1f} МиБ")


def test_inv6_mode_switch_without_code(tmp_path, panel):
    """Смена panel_mode — одна строка case.toml во временной копии; те же функции, другой gitignore-фрагмент."""
    _, entries = panel
    py_before = {p: sha256_file(p) for p in sorted(AI.rglob("*.py")) if "__pycache__" not in p.parts}
    case = case_copy(tmp_path)
    assert common.gitignore_fragment(case) == []
    text = (case / "case.toml").read_text(encoding="utf-8")
    line = re.compile(r'^panel_mode = "commit"$', flags=re.M)
    assert len(line.findall(text)) == 1
    (case / "case.toml").write_text(line.sub('panel_mode = "local"', text), encoding="utf-8")
    assert common.gitignore_fragment(case) == ["data/train.csv", "data/store.csv"]
    vid = KEYS[0].stem
    assert task_for(vid, entries, case) == task_for(vid, entries, CASE)
    assert common.case_errors(case) == []
    (case / "case.toml").write_text(line.sub('panel_mode = "both"', text), encoding="utf-8")
    with pytest.raises(ValueError):
        common.gitignore_fragment(case)
    assert py_before == {p: sha256_file(p) for p in sorted(AI.rglob("*.py")) if "__pycache__" not in p.parts}


# ---------------------------------------------------------------- AI28-INV-7
def test_inv7_bridge_table():
    """Критерий 7 (DL-24): поля перечня ∈ кейсу, ячейки — code-ячейки первой пары П3, ID банка существуют."""
    first = set(first_pair_code_ids())
    rows = common.table_rows(common.section(TEACHER, "Что берётся без изменения"))
    assert len(rows) == 3
    whats = " ".join(r[0] for r in rows)
    for must in ("`good`", "`did_estimate`", "`BREAKEVEN`"):
        assert must in whats, must
    bank = common.bank_ids()
    for r in rows:
        ids = re.findall(r"`([^`]+)`", r[1])
        assert ids and set(ids) <= first, (r[0], sorted(set(ids) - first))
        fields = re.findall(r"`([^`]+)`", r[2])
        assert (fields and set(fields) <= set(CASE_FIELDS)) or r[2] == "—", r[0]
        assert set(common.MC_ID.findall(r[3])) <= bank
    print("мост:", [(r[0][:40], r[1]) for r in rows])


def test_inv7_distributed_set_clean(panel):
    _, entries = panel
    sols = common.fixture_solutions(CASE)
    assert {p.parent.parent.name for p in sols} == {"correct", "naive-yoy"}
    assert common.leak_errors(CASE) == []
    files = common.distributed_files(CASE)
    assert (CASE / "teacher.md") not in files and (CASE / "task.md") in files
    for kp in KEYS:
        text = json.dumps(task_for(kp.stem, entries), ensure_ascii=False)
        assert "reference" not in text and "fixtures/cases" not in text
    assert (SOL / "README.md").read_text(encoding="utf-8").splitlines()[0] == FIXTURE_README_LINE
    print("раздаваемых файлов:", len(files), "фикстурных решений:", len(sols))


def test_inv7_detector(tmp_path):
    case = case_copy(tmp_path)
    src = (SOL / "correct" / "src" / "solution.py").read_text(encoding="utf-8")
    (case / "hint.md").write_text("# подсказка\n\n" + src + "\n", encoding="utf-8")
    assert any("фикстурное решение" in e for e in common.case_errors(case))
    (case / "hint.md").unlink()
    assert common.case_errors(case) == []
