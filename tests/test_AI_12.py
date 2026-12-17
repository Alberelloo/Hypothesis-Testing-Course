"""Тесты AI-12: кейс P1 на П5 и общий модуль кейсов (specs/AI-12.md, AI12-INV-1…7).

Варианты и ключи — только фикстура `ai-track/fixtures/engine-p5/` (публичная энтропия); решения — фикстура
`ai-track/fixtures/cases/p5-group/` (DL-23). Агенты, модели и сеть не вызываются.
"""
import importlib.util
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import tomllib
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parents[1]
AI = ROOT / "ai-track"
sys.path.insert(0, str(AI))
from cases import common  # noqa: E402
from grader import compare, contracts  # noqa: E402

import later_edits as le  # noqa: E402  (ENV-25b: записи поздних правок)

BASE = "d74dd70"
P5 = "1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике"
CASE = AI / "cases" / "p5-group"
FIX = AI / "fixtures" / "engine-p5"
SOL = AI / "fixtures" / "cases" / "p5-group"
KEYS = sorted((FIX / "keys").glob("*/*.json"))
TEMPLATE = json.loads((CASE / "task.template.json").read_text(encoding="utf-8"))
TEACHER = (CASE / "teacher.md").read_text(encoding="utf-8")
TASK_MD = (CASE / "task.md").read_text(encoding="utf-8")
RUBRIC = tomllib.loads((CASE / "rubric.toml").read_text(encoding="utf-8"))
PPA = tomllib.loads((AI / "config" / "pre_pilot.toml").read_text(encoding="utf-8"))
HONEST = ("варианты различаются реализацией случайности, не параметрами — защита от копирования чисел, не метода "
          "(ADR 0033 D1.2, DL-09)")
KEY_FIELDS = ["icc_hat", "se_naive", "naive_p", "se_cluster", "cluster_p", "agg_p", "de_emp",
              "placebo_naive_rate", "placebo_cluster_rate", "placebo_agg_rate"]
FORBIDDEN = {"seed", "truth", "reference", "expected"}
FIXTURE_README_LINE = "ФИКСТУРА — эталонное решение для теста кейса, не раздаётся студентам."


def key_of(path):
    return json.loads(path.read_text(encoding="utf-8"))


def manifest(variant_id):
    return json.loads((FIX / "data" / variant_id / "manifest.json").read_text(encoding="utf-8"))


def task_for(variant_id):
    return common.make_task(CASE, variant_id, manifest(variant_id))


def keys_deep(o):
    if isinstance(o, dict):
        for k, v in o.items():
            yield k
            yield from keys_deep(v)
    elif isinstance(o, list):
        for v in o:
            yield from keys_deep(v)


def case_copy(tmp_path):
    """Копия каталога кейса с тем же именем (фикстурные решения ищутся по имени кейса)."""
    dst = tmp_path / CASE.name
    shutil.copytree(CASE, dst)
    return dst


# ---------------------------------------------------------------- AI12-INV-1
@pytest.mark.parametrize("key_path", KEYS, ids=[p.stem for p in KEYS])
def test_inv1_make_task_valid_and_key_fits(key_path):
    assert len(KEYS) >= 2
    key = key_of(key_path)
    task = task_for(key["variant_id"])
    assert list(contracts.validator("task").iter_errors(task)) == []
    assert task["variant_id"] == key["variant_id"] and task["task_id"] == key["task_id"]
    assert task["contract_version"] == key["contract_version"]
    assert task["data"] == manifest(key["variant_id"])
    assert compare.check_key(task, key) == []
    print(key_path.stem, "check_key: []")


def test_inv1_fields_and_methods_match_key_builder():
    spec = importlib.util.spec_from_file_location("_p5_key", AI / "variants" / "p5" / "make_key.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    fields = {f["name"]: f for f in TEMPLATE["fields"]}
    assert list(fields) == KEY_FIELDS
    for name, (method, _src) in mod.REFERENCE_METHODS.items():
        assert fields[name]["allowed_methods"] == [method] and "mc" not in fields[name]
    for name in mod.PLACEBO_FIELDS:
        assert fields[name]["allowed_methods"] == [mod.PLACEBO_METHOD]
        assert fields[name]["mc"] == {"reps": 1000, "seed_param": "seed"}
        assert fields[name]["unit"] == "доля"
    assert TEMPLATE["task_id"] == mod.TASK_ID and TEMPLATE["contract_version"] == 1
    assert TEMPLATE["results_schema"] == {"id": "results", "version": 1}
    assert "variant_id" not in TEMPLATE and "data" not in TEMPLATE


def test_inv1_make_task_rejects_bad_data():
    bad = [dict(e, path=e["path"].removeprefix("data/")) for e in manifest(KEYS[0].stem)]
    with pytest.raises(ValueError):
        common.make_task(CASE, KEYS[0].stem, bad)
    with pytest.raises(ValueError):
        common.make_task(CASE, "variant-1", manifest(KEYS[0].stem))


# ---------------------------------------------------------------- AI12-INV-2
def test_inv2_tolerance_table_matches_fields():
    table = common.tolerance_table(TEACHER)
    fields = {f["name"]: f for f in TEMPLATE["fields"]}
    assert set(table) == set(fields)
    for name, kind in table.items():
        assert kind == ("Монте-Карло" if "mc" in fields[name] else "замкнутая форма"), name
    rows = [r for r in common.table_rows(common.section(TEACHER, "Допуски по полям"))]
    for r in rows:
        assert r[3] == ("PPA-10" if r[1] == "Монте-Карло" else "PPA-09"), r[0]
    assert "ai-track/grader/README.md" in common.section(TEACHER, "Допуски по полям")
    print("допуски:", table)


def test_inv2_detector(tmp_path):
    case = case_copy(tmp_path)
    t = (case / "teacher.md").read_text(encoding="utf-8")
    line = next(x for x in t.splitlines() if x.startswith("| `de_emp` |"))
    (case / "teacher.md").write_text(t.replace(line + "\n", ""), encoding="utf-8")
    assert any("Допуски по полям" in e for e in common.case_errors(case))
    (case / "teacher.md").write_text(t.replace("| `agg_p` | замкнутая форма |", "| `agg_p` | Монте-Карло |"),
                                     encoding="utf-8")
    assert any("agg_p" in e for e in common.case_errors(case))


# ---------------------------------------------------------------- AI12-INV-3
def test_inv3_plan_matches_ppa13():
    ppa = PPA["ppa_13"]
    stages = {k: v for k, v in ppa.items() if isinstance(v, list)}
    plan = common.plan_table(TEACHER)
    assert plan == stages
    assert list(plan) == ["warmup", "setup", "groups", "defense", "submit"]
    assert sum(v[1] for v in plan.values()) <= ppa["total_max"]
    body = common.section(TEACHER, "План пары")
    assert "PPA-13" in body and "PPA-14" in body and "PPA-19" in body and "bank/05a-p5-clusters.md" in body
    assert "*Предпилотное допущение PPA-13*" in body
    print("план:", plan, "сумма максимумов:", sum(v[1] for v in plan.values()), "≤", ppa["total_max"])


def test_inv3_detector(tmp_path):
    case = case_copy(tmp_path)
    t = (case / "teacher.md").read_text(encoding="utf-8")
    (case / "teacher.md").write_text(t.replace("| `setup` | 5–8 |", "| `setup` | 5–9 |"), encoding="utf-8")
    assert any("setup" in e for e in common.case_errors(case))


# ---------------------------------------------------------------- AI12-INV-4
def results_of(variant_id, kind="correct"):
    spec = importlib.util.spec_from_file_location(f"_sol_{kind}", SOL / kind / "src" / "solution.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    out = mod.run(FIX / "data" / variant_id)
    return {"task_id": TEMPLATE["task_id"], "contract_version": TEMPLATE["contract_version"],
            "variant_id": variant_id, **out}


def case_validator():
    schema = json.loads((CASE / "results.case.schema.json").read_text(encoding="utf-8"))
    base = contracts.validator("results").schema
    Draft202012Validator.check_schema(schema)
    registry = Registry().with_resource(base["$id"], Resource.from_contents(base))
    return Draft202012Validator(schema, registry=registry)


def test_inv4_case_errors_empty():
    assert common.case_errors(CASE) == []


def test_inv4_checklist_ids_honest():
    assert len(TEMPLATE["required_checks"]) == 6
    assert common.checklist(TASK_MD) == TEMPLATE["required_checks"]
    ids = set()
    for p in CASE.iterdir():
        ids |= set(common.MC_ID.findall(p.read_text(encoding="utf-8")))
    assert "MC-trust-4a" in ids and ids <= common.bank_ids(), sorted(ids - common.bank_ids())
    honest = common.section(TEACHER, "Честное ограничение варианта")
    assert honest is not None and HONEST in honest
    assert "C0–C5" in honest and "ноутбук П5" in honest
    assert TEACHER.count("эффекта нет") == TEACHER.count("а не «эффекта нет»")
    for name in ("Допуски по полям", "План пары", "Разбор после дедлайна", "Как готовить вариант"):
        assert common.section(TEACHER, name) is not None, name
    print("ID кейса:", sorted(ids))


def test_inv4_rubric():
    crit = RUBRIC["criteria"]
    assert RUBRIC["version"] == "p5-group-rubric-v1"
    assert 4 <= len(crit) <= 6
    assert [c["id"] for c in crit if c["key"] is True] == ["p5g-unit"]
    assert {"p5g-unit", "p5g-icc-de", "p5g-placebo", "p5g-verify", "p5g-conclusion"} == {c["id"] for c in crit}
    for c in crit:
        assert all(str(c[lv]).strip() for lv in ("level_0", "level_1", "level_2")), c["id"]


def test_inv4_rubric_levels_verbatim_from_notebook():
    nb = json.loads((ROOT / P5 / "practice.ipynb").read_text(encoding="utf-8"))
    cell = next("".join(c["source"]) for c in nb["cells"]
                if c["cell_type"] == "markdown" and "### Рубрика" in "".join(c["source"]))
    rows = {r[0]: r[1:4] for r in common.table_rows(cell.split("### Рубрика", 1)[1])}
    by_id = {c["id"]: c for c in RUBRIC["criteria"]}
    src = {"p5g-unit": "Единица анализа (ключевой)", "p5g-icc-de": "ICC и DE",
           "p5g-placebo": "Проверка метода на многих повторах", "p5g-conclusion": "Письменный вывод"}
    for cid, title in src.items():
        c = by_id[cid]
        assert [c["level_0"], c["level_1"], c["level_2"]] == rows[title], cid
    assert "Число кластеров" in rows and all("кластеров" not in by_id[c]["title"] for c in by_id)


def test_inv4_rubric_detector(tmp_path):
    case = case_copy(tmp_path)
    t = (case / "rubric.toml").read_text(encoding="utf-8")
    (case / "rubric.toml").write_text(t.replace('id = "p5g-icc-de"\ntitle = "ICC и DE"\nkey = false',
                                                'id = "p5g-icc-de"\ntitle = "ICC и DE"\nkey = true'), encoding="utf-8")
    assert any("ключевой" in e for e in common.case_errors(case))


def test_inv4_template_has_no_forbidden_keys():
    assert not (FORBIDDEN & set(keys_deep(TEMPLATE)))
    for kid in (p.stem for p in KEYS):
        assert not (FORBIDDEN & set(keys_deep(task_for(kid))))


def test_inv4_case_schema_accepts_correct_rejects_bad():
    v = case_validator()
    doc = results_of(KEYS[0].stem)
    assert list(v.iter_errors(doc)) == []
    assert list(contracts.validator("results").iter_errors(doc)) == []
    bad = json.loads(json.dumps(doc))
    bad["values"]["placebo_agg_rate"]["reps"] = 999
    assert list(v.iter_errors(bad))
    bad = json.loads(json.dumps(doc))
    bad["decisions"]["ship"] = "maybe"
    assert list(v.iter_errors(bad))
    bad = json.loads(json.dumps(doc))
    del bad["values"]["de_emp"]
    assert list(v.iter_errors(bad))
    bad = json.loads(json.dumps(doc))
    bad["values"]["cluster_p"]["method"] = "welch_orders"
    assert list(v.iter_errors(bad))


# ---------------------------------------------------------------- AI12-INV-5
CHILD = (
    "import runpy, socket, sys\n"
    "class _NoSocket:\n"
    "    def __init__(self, *a, **k):\n"
    "        raise RuntimeError('сеть в процессе грейдера запрещена тестом AI-12')\n"
    "socket.socket = _NoSocket\n"
    "sys.argv = ['grader'] + sys.argv[1:]\n"
    "runpy.run_module('grader', run_name='__main__', alter_sys=True)\n"
)


class _NoSocket:
    def __init__(self, *a, **k):
        raise RuntimeError("сеть в процессе pytest запрещена тестом AI-12")


def build(tmp, variant_id, kind):
    """Папка варианта (task.json + data/) и папка сдачи (task.json, data/, src/, results.json от `python src/solution.py`)."""
    task = task_for(variant_id)
    var, sub = tmp / f"var-{kind}-{variant_id}", tmp / f"sub-{kind}-{variant_id}"
    for d in (var, sub):
        shutil.copytree(FIX / "data" / variant_id, d / "data", ignore=shutil.ignore_patterns("manifest.json"))
        (d / "task.json").write_text(json.dumps(task, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    shutil.copytree(SOL / kind / "src", sub / "src", ignore=shutil.ignore_patterns("__pycache__"))
    p = subprocess.run([sys.executable, "src/solution.py"], cwd=sub, capture_output=True, text=True,
                       stdin=subprocess.DEVNULL)
    assert p.returncode == 0, p.stderr[-2000:]
    return var, sub


def grade(tmp, variant_id, kind):
    var, sub = build(tmp, variant_id, kind)
    out = tmp / f"out-{kind}-{variant_id}"
    args = ["--submission", str(sub), "--variant", str(var), "--key", str(FIX / "keys" / "p5-group-clusters" /
            f"{variant_id}.json"), "--repo-id", f"r-ai12{kind.replace('-', '')}", "--sha", "0" * 40,
            "--transport", "manual", "--out", str(out)]
    p = subprocess.run([sys.executable, "-c", CHILD, *args], cwd=AI, capture_output=True, text=True,
                       stdin=subprocess.DEVNULL)
    assert p.returncode == 0, p.stderr[-2000:]
    return p.stdout, json.loads((out / "report.full.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("variant_id", [p.stem for p in KEYS])
def test_inv5_end_to_end(tmp_path, monkeypatch, variant_id):
    monkeypatch.setattr(socket, "socket", _NoSocket)
    t0 = time.monotonic()
    stdout, rep = grade(tmp_path, variant_id, "correct")
    assert stdout == "report: all_passed\n"
    assert rep["summary"]["status"] == "all_passed"
    t1 = time.monotonic()
    stdout, rep = grade(tmp_path, variant_id, "naive-cluster")
    f = {x["field"]: x for x in rep["fields"]}
    assert f["cluster_p"]["correctness"] == "fail"
    assert f["cluster_p"]["misconception_id"] == "MC-trust-4a"
    assert [n for n, x in f.items() if x["correctness"] != "ok"] == ["cluster_p"]
    assert rep["summary"]["status"] != "all_passed"
    t2 = time.monotonic()
    print(f"AI12-INV-5 {variant_id}: correct {t1 - t0:.1f} с, naive-cluster {t2 - t1:.1f} с")


# ---------------------------------------------------------------- AI12-INV-6
# ENV-25b: П5 после базы меняли три задачи, каждая — поимённо: ENV-08a (a59e254) и ENV-08a-fix (f18ec5a) — practice.ipynb
# (разметка практик и handout, specs/ENV-08 §C.7; содержательные инварианты — test_ENV08), ENV-08a-fix — data/truth.csv
# (пересчёт в закреплённом окружении), ENV-09e-p5 (9a34318) — practice.ipynb (перевыполнение). Записи «файл -> задачи»
# (tests/later_edits.py): записанный файл строго равен версии самого позднего коммита названных задач, остальные файлы
# П5 — базе; задачи вне записи файлы после базы не трогали. Защита записей — test_inv6_p5_later_edits_are_named_and_live.
# ENV-63c: позже базу П5 меняли ENV-37b (3545771: data/truth.csv — длинный ключ practice-data/1, data/generate_data.py,
# новый data/manifest.json; что именно разрешено — test_ENV37b: ключ, числа, воспроизводимость генератором) и ENV-60
# (8a5bc40: README.md). Файл, добавленный после базы, — только manifest.json; notebooks/CSV без записи — базе.
P5_NB, P5_TRUTH, P5_GEN, P5_MANIFEST, P5_README = (
    f"{P5}/{f}" for f in ("practice.ipynb", "data/truth.csv", "data/generate_data.py", "data/manifest.json", "README.md"))
P5_ADDED = {P5_MANIFEST}
P5_LATER_EDITS = {P5_NB: ("ENV-08a", "ENV-08a-fix", "ENV-09e"), P5_TRUTH: ("ENV-08a-fix", "ENV-37b"),
                  P5_GEN: "ENV-37b", P5_MANIFEST: "ENV-37b", P5_README: "ENV-60"}
LATER_FROM = os.environ.get("AI12_LATER_FROM", "HEAD")


def test_inv6_p5_untouched():
    files, base_files = le.tracked(P5 + "/"), le.tracked(P5 + "/", BASE)
    assert set(base_files) <= set(files) and set(files) - set(base_files) == P5_ADDED, "состав файлов П5 изменился"
    errs = le.untouched_errors(BASE, files, P5_LATER_EDITS, LATER_FROM)
    assert not errs, "\n".join(errs)


def test_inv6_p5_later_edits_are_named_and_live():
    """ENV-25b (защита записей P5_LATER_EDITS): (1) каждая названная задача меняла свой файл после базы, а задачи вне
    записи файлы после базы не трогали; (2) слой ENV-09e-p5 меняет ноутбук относительно родителя только
    outputs/execution_count и строкой SEED (tests/later_edits.layer_violations); (3) запись живая и детекторы: правка
    truth.csv или ноутбука в памяти — красная и называет файл, со снятым слоем (родитель ENV-08a-fix) INV-6 красная по
    каждому файлу записи, что был на базе (ENV-63c: плюс generate_data.py и README.md), и без записи manifest.json
    проверка падает, а не молчит."""
    assert le.untouched_errors(BASE, le.tracked(P5 + "/"), P5_LATER_EDITS, LATER_FROM) == []
    for rel, tasks in P5_LATER_EDITS.items():
        named = le.named_commits(rel, BASE, tasks, LATER_FROM)
        subjects = [s.split(":")[0] for _, s in named]
        for t in le._tasks(tasks):
            assert any(le.is_task(s, t) for s in subjects), (rel, t, subjects)
        assert le.foreign_commits(rel, BASE, tasks, LATER_FROM) == [], rel
        print(f"\n{rel}: {[(h[:7], s) for h, s in named]}")
    sha = le.named_commits(P5_NB, BASE, "ENV-09e", LATER_FROM)[0][0]
    before, after = (json.loads(le.rev_text(r, P5_NB)) for r in (f"{sha}^", sha))
    assert le.layer_violations(before, after) == []
    assert len(le.moved_outputs(before, after)) >= 3, "запись ENV-09e мертва: outputs не перенесены"
    files = le.tracked(P5 + "/")
    truth = le.tree_text(P5_TRUTH)
    assert truth.splitlines()[0] == "scope,key,value,kind,unit"          # длинный ключ practice-data/1 (ENV-37b)
    lines = truth.splitlines()
    key_row = next(i for i, ln in enumerate(lines) if ln.split(",")[1] == "cluster_p")
    scope, key, value, kind, unit = lines[key_row].split(",")
    lines[key_row] = ",".join((scope, key, value[:-1] + ("8" if value.endswith("9") else "9"), kind, unit))
    e1 = le.untouched_errors(BASE, files, P5_LATER_EDITS, LATER_FROM, {P5_TRUTH: "\n".join(lines)})
    e2 = le.untouched_errors(BASE, files, P5_LATER_EDITS, LATER_FROM, {P5_NB: le.rev_text(BASE, P5_NB)})
    assert len(e1) == 1 and e1[0].startswith(f"{P5_TRUTH}: ≠ версии коммита"), e1
    assert len(e2) == 1 and e2[0].startswith(f"{P5_NB}: ≠ версии коммита"), e2
    # слой снят (родитель ENV-08a-fix): красна по truth.csv, generate_data.py и README.md (записи неприменимы) и по
    # ноутбуку (≠ ENV-08a; записи ENV-08a-fix и ENV-09e мертвы — их коммиты не достижимы)
    parent = le.git("rev-parse", f"{le.named_commits(P5_TRUTH, BASE, 'ENV-08a-fix', LATER_FROM)[0][0]}^").decode().strip()
    old = [f for f in files if le.has_file(BASE, f)]
    assert set(files) - set(old) == P5_ADDED
    errs = le.untouched_errors(BASE, old, P5_LATER_EDITS, parent)
    assert len(errs) == 5 and {e.split(":")[0] for e in errs} == {P5_NB, P5_TRUTH, P5_GEN, P5_README}, errs
    assert sum("мёртвая запись ['ENV-08a-fix', 'ENV-09e']" in e for e in errs) == 1, errs
    assert sum("санкционированной записи нет" in e for e in errs) == 3, errs
    assert le.named_commits(P5_MANIFEST, BASE, P5_LATER_EDITS[P5_MANIFEST], parent) == [] and not le.has_file(parent, P5_MANIFEST)
    with pytest.raises(AssertionError):                 # файла не было на базе: без записи проверка падает (git show базы)
        le.untouched_errors(BASE, [P5_MANIFEST], {}, parent)


def test_inv6_no_reference_values_in_case_files():
    texts = {p.name: p.read_text(encoding="utf-8") for p in sorted(CASE.iterdir()) if p.is_file()}
    n = 0
    for kp in KEYS:
        for field, methods in key_of(kp)["reference"].items():
            for method, ref in methods.items():
                for s in {repr(ref["value"]), f"{ref['value']:.4g}"}:
                    n += 1
                    for name, text in texts.items():
                        assert s not in text, (kp.stem, field, s, name)
    print(f"AI12-INV-6: проверено строк значений: {n}, файлов кейса: {len(texts)}")


# ---------------------------------------------------------------- AI12-INV-7
def test_inv7_distributed_set_clean():
    sols = common.fixture_solutions(CASE)
    assert {p.parent.parent.name for p in sols} == {"correct", "naive-cluster"}
    assert common.leak_errors(CASE) == []
    files = common.distributed_files(CASE)
    assert (CASE / "teacher.md") not in files and (CASE / "task.md") in files
    assert any(p.parent.name == "src" and p.name == "solution.py" for p in files)
    for kid in (p.stem for p in KEYS):
        text = json.dumps(task_for(kid), ensure_ascii=False)
        assert "reference" not in text and "fixtures/cases" not in text
    first = (SOL / "README.md").read_text(encoding="utf-8").splitlines()[0]
    assert first == FIXTURE_README_LINE
    print("раздаваемых файлов:", len(files), "фикстурных решений:", len(sols))


def test_inv7_detector(tmp_path):
    case = case_copy(tmp_path)
    src = (SOL / "correct" / "src" / "solution.py").read_text(encoding="utf-8")
    (case / "hint.md").write_text("# подсказка\n\n" + src.replace("\n", "\n\n") + "\nконец\n", encoding="utf-8")
    assert any("фикстурное решение" in e for e in common.case_errors(case))
    (case / "hint.md").write_text("см. reference в ключе\n", encoding="utf-8")
    assert any("reference" in e for e in common.case_errors(case))
    (case / "hint.md").write_text("см. ai-track/fixtures/cases/p5-group\n", encoding="utf-8")
    assert any("fixtures/cases" in e for e in common.case_errors(case))
    (case / "hint.md").unlink()
    assert common.case_errors(case) == []
