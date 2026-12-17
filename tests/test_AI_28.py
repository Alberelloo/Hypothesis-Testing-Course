"""Тесты AI-28: кейс P1 на П3, вторая пара (specs/AI-28.md, AI28-INV-1…7).

Все прогоны — на синтетической панели (`ai-track/variants/p3/synthetic_rossmann.py`, `write(dir, seed=7)`; DL-05,
DL-16), не на данных курса: это тестовая синтетика, а не Rossmann. Легенда — фикстура `ai-track/fixtures/variants-p3/`,
решения — фикстура `ai-track/fixtures/cases/p3-group/` (DL-23). Сеть, агенты и модели не вызываются.
"""
import ast
import copy
import hashlib
import importlib.util
import json
import os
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

import later_edits as le  # noqa: E402  (ENV-25b: записи поздних правок)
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
# ENV-37d-fix2: сборка вариантов П3 (ai-track/variants/p3/make_key.py, build.py, cells.toml) построена на старом
# генераторе `generate_pilots.py` (weekly_panel → generate(seed, params) → pilot_stores.csv, scenario_truth) и на
# панели Rossmann через kagglehub-ячейку cell-006. Коммит 2429754 (ENV-37d) удалил генератор и легенду, cell-006 читает
# sales.csv/stores.csv; вариант `p3-group-offline` ждёт редизайна под data/generate_data.py — отдельная задача.
VARIANT_REDESIGN = ("ENV-37d-fix2: вариант П3 AI-трека построен на удалённых в 2429754 generate_pilots.py/pilot_stores.csv "
                    "и kagglehub-панели; нужен редизайн под data/generate_data.py — отдельная задача")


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
    # генератор П3 — по реестру AI-трека (ENV-37d-fix2: generate_pilots.py удалён в 2429754, K.generator_path() устарел)
    reg = tomllib.loads((AI / "generators.toml").read_text(encoding="utf-8"))["p3"]
    (gen_path,) = sorted(ROOT.glob(reg["path_glob"]))
    gen = ast.parse(gen_path.read_text(encoding="utf-8"))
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
    numbers, _ = _constant_values()
    (breakeven,) = [n for n in numbers if "." in n]        # порог окупаемости из cell-057 (ENV-37d: 2.00, было 1.83)
    for bad in ("PRE_WEEKS = 12 недель", "старт 2015-05-04", f"порог {breakeven}%"):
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
@pytest.mark.skip(reason=VARIANT_REDESIGN)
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


# ENV-25b: П3 перевыполнена блоком ENV-09e-p3 (ad28436, ADR 0036 D7/D8) в закреплённом окружении — practice.ipynb
# отличается от базы только outputs/execution_count code-ячеек. Запись «файл -> задача» (tests/later_edits.py):
# ноутбук строго равен версии самого позднего коммита записи.
# ENV-37d-fix2: после ENV-09e папку П3 меняли ещё две санкционированные задачи — ENV-36 (cda1293: истина пилота
# вынесена в truth_pilot.csv) и ENV-37d (2429754: синтетика generate_data.py, текст и числа по выводам; README
# переписан). Обе в записи; что именно им разрешено менять относительно родителя — держит слой PINNED_EDITS_37D["П3"]
# в test_AI_core_untouched.py (test_env37d_p3_layer_guards). Файлы без записи (data/**) — test_ENV37d/сторож.
# ENV-60: паспорт `> **Курс:** …` убран из README.md П3 (8a5bc40; канон часов/статуса/опор — PLAN.md) — запись README
# стала цепочкой («ENV-37d», «ENV-60»): файл строго равен версии коммита ENV-60, возврат к версии ENV-37d — красный
# (test_inv5_p3_detector_mutations_are_red); sha256 состояния ENV-60 держит слой PINNED_EDITS_60 в стороже.
# Что коммит ENV-09e вправе менять относительно родителя и живость записи — test_inv5_p3_env09_layer_is_outputs_only_and_live;
# подмены в памяти — test_inv5_p3_detector_mutations_are_red.
P3_FILES = (f"{P3}/practice.ipynb", f"{P3}/README.md")
P3_LATER_EDITS = {f"{P3}/practice.ipynb": ("ENV-09e", "ENV-36", "ENV-37d"), f"{P3}/README.md": ("ENV-37d", "ENV-60")}
LATER_FROM = os.environ.get("AI28_LATER_FROM", "HEAD")


def test_inv5_p3_untouched():
    errs = le.untouched_errors(BASE, P3_FILES, P3_LATER_EDITS, LATER_FROM)
    assert not errs, "\n".join(errs)


def test_inv5_p3_env09_layer_is_outputs_only_and_live():
    """ENV-25b (защита записи P3_LATER_EDITS): коммит ENV-09e-p3 меняет П3 относительно своего родителя только
    outputs/execution_count code-ячеек (SEED в П3 уже был — новая строка SEED, слово в markdown, metadata, состав и
    порядок ячеек — красные); после базы ноутбук не трогали задачи вне записи; запись живая: outputs реально перенесены,
    а на родителе коммита слоя INV-5 красная."""
    nb_rel = P3_FILES[0]
    named = le.named_commits(nb_rel, BASE, "ENV-09e", LATER_FROM)
    assert named, "нет коммита ENV-09e, меняющего practice.ipynb П3 позже базы (достижимого из AI28_LATER_FROM)"
    assert le.foreign_commits(nb_rel, BASE, P3_LATER_EDITS[nb_rel], LATER_FROM) == []
    sha = named[0][0]
    before, after = (json.loads(le.rev_text(r, nb_rel)) for r in (f"{sha}^", sha))
    assert le.layer_violations(before, after) == []
    moved = le.moved_outputs(before, after)
    print(f"\nENV-09e-p3 {sha[:9]}: outputs перенесены в {len(moved)} code-ячейках из "
          f"{sum(c.get('cell_type') == 'code' for c in after['cells'])}")
    assert len(moved) >= 10, f"запись мертва: outputs перенесены лишь в {moved}"
    code = [c.get("id") for c in after["cells"] if c["cell_type"] == "code"]
    other, md = code[1], next(c.get("id") for c in after["cells"] if c["cell_type"] == "markdown")

    def run(fn):
        bad = copy.deepcopy(after)
        fn(bad)
        return le.layer_violations(before, bad)

    def add(nb, cid, line):
        le.by_id(nb, cid)["source"] = le.src(le.by_id(nb, cid)) + line

    cases = [
        (lambda nb: add(nb, code[0], "\nx = 1\n"), code[0]),
        (lambda nb: add(nb, other, "\nx = 1\n"), other),
        (lambda nb: add(nb, md, "\nновое слово\n"), md),
        (lambda nb: le.by_id(nb, other).setdefault("metadata", {}).__setitem__("env25b", True), other),
    ]
    for fn, cid in cases:
        errs = run(fn)
        assert len(errs) == 1 and errs[0].startswith(f"{cid}:"), (cid, errs)
    # строка SEED: в П3 она уже была (ad28436, «SEED = 2027 предсуществующий») — вторая запрещена; не было — одна разрешена
    has_seed = any(le.SEED_LINE.fullmatch(ln) for c in before["cells"] if c.get("cell_type") == "code"
                   for ln in le.src(c).splitlines())
    seed_errs = run(lambda nb: add(nb, code[0], "\nSEED = 2027\n"))
    assert has_seed and seed_errs == [f"{code[0]}: слой меняет ['source']"], (has_seed, seed_errs)
    assert run(lambda nb: nb["cells"].pop()) and run(lambda nb: nb.__setitem__("metadata", {}))
    # на родителе коммита слоя ни одной записи нет в истории: каждый файл записи (ноутбук и README, оба позже
    # менялись санкционированными задачами) обязан быть равен базе — красный ровно по ним, с этой формулировкой
    parent = le.git("rev-parse", f"{sha}^").decode().strip()
    errs = le.untouched_errors(BASE, P3_FILES, P3_LATER_EDITS, parent)
    assert [e.split(":")[0] for e in errs] == list(P3_FILES), errs
    assert all("санкционированной записи нет" in e for e in errs), errs


def test_inv5_p3_detector_mutations_are_red():
    """ENV-25b (детекторы INV-5): без подмены — норма; слово в source markdown-ячейки ноутбука, правка README.md и
    подмена ноутбука версией базы — красные и называют ровно этот файл."""
    assert le.untouched_errors(BASE, P3_FILES, P3_LATER_EDITS, LATER_FROM) == []
    nb_rel, rd_rel = P3_FILES
    nb = json.loads(le.tree_text(nb_rel))
    md = next(c for c in nb["cells"] if c["cell_type"] == "markdown")
    md["source"] = le.src(md) + "\nновое слово\n"
    e1 = le.untouched_errors(BASE, P3_FILES, P3_LATER_EDITS, LATER_FROM,
                              {nb_rel: json.dumps(nb, ensure_ascii=False)})
    e2 = le.untouched_errors(BASE, P3_FILES, P3_LATER_EDITS, LATER_FROM,
                              {rd_rel: le.rev_text(BASE, rd_rel) + "\nправка\n"})
    e3 = le.untouched_errors(BASE, P3_FILES, P3_LATER_EDITS, LATER_FROM, {nb_rel: le.rev_text(BASE, nb_rel)})
    assert len(e1) == 1 and e1[0].startswith(f"{nb_rel}: ≠ версии коммита"), e1
    # README с записью ENV-37d: правка сверх версии коммита записи (не базы) — красная и называет README
    assert len(e2) == 1 and e2[0].startswith(f"{rd_rel}: ≠ версии коммита"), e2
    assert len(e3) == 1 and e3[0].startswith(f"{nb_rel}: ≠ версии коммита"), e3
    # ENV-60: README возвращён к предыдущему звену цепочки (версия ENV-37d, с паспортом) — красный, называет README
    # и коммит ENV-60; посторонняя правка сверх версии ENV-60 — то же (e2)
    (p3_37d,) = [h for h, _ in le.named_commits(rd_rel, BASE, "ENV-37d", LATER_FROM)]
    e4 = le.untouched_errors(BASE, P3_FILES, P3_LATER_EDITS, LATER_FROM, {rd_rel: le.rev_text(p3_37d, rd_rel)})
    assert len(e4) == 1 and e4[0].startswith(f"{rd_rel}: ≠ версии коммита"), e4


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
