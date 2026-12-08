"""Тесты AI-09: грейдер — compare, допуски из pre_pilot.toml, check_key, CLI (specs/AI-09.md, AI09-INV-1…6)."""
import ast
import copy
import json
import math
import re
import shutil
import socket
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
AI = ROOT / "ai-track"
sys.path.insert(0, str(AI))
import grader  # noqa: E402
from grader import GraderInputError, compare, config, execute as ex, pipeline, report as rep  # noqa: E402

FIX = AI / "fixtures"
VARIANT = FIX / "variant"
KEY = FIX / "key" / "variant-key.json"
KEY_DATA = json.loads(KEY.read_text(encoding="utf-8"))
TASK = json.loads((VARIANT / "task.json").read_text(encoding="utf-8"))
MANIFEST = json.loads((FIX / "manifest.json").read_text(encoding="utf-8"))
TOML = AI / "config" / "pre_pilot.toml"
CFG = config.load()
SUBS = ["correct", "wrong-number", "wrong-method", "nondeterministic", "bad-format"]
EXEC_OK = ["correct", "wrong-number", "wrong-method"]
FORBIDDEN_KEYS = {"grade", "final_grade", "score", "points", "mark"}


def sub(name):
    return FIX / "submissions" / name


def meta_of(name):
    return MANIFEST["submissions"][name]["meta"]


def results_of(name):
    return json.loads((sub(name) / "results.json").read_text(encoding="utf-8"))


def by_field(report_or_fields):
    fields = report_or_fields["fields"] if isinstance(report_or_fields, dict) else report_or_fields
    return {f["field"]: f for f in fields}


@pytest.fixture(scope="module")
def outputs():
    """Закешированные выводы execute для сдач, у которых execute = ok."""
    out = {}
    for name in EXEC_OK:
        res = ex.execute(sub(name), VARIANT, CFG["ppa_11"]["value"])
        assert res.status == "ok", (name, res.detail)
        out[name] = res.output
    return out


@pytest.fixture(scope="module")
def reports():
    return {name: pipeline.grade(sub(name), VARIANT, KEY, meta_of(name), CFG) for name in SUBS}


def cfg_with(tmp_path, old, new):
    text = TOML.read_text(encoding="utf-8")
    assert text.count(old) == 1, old
    p = tmp_path / "pre_pilot.toml"
    p.write_text(text.replace(old, new), encoding="utf-8")
    return config.load(p)


# --- копии предикатов AI07-INV-3/4 (tests/test_AI_07.py) ---
def _strings(o):
    if isinstance(o, dict):
        for v in o.values():
            yield from _strings(v)
    elif isinstance(o, list):
        for v in o:
            yield from _strings(v)
    elif isinstance(o, str):
        yield o


def leak_errors(report_bytes, forbidden):
    errs = []
    for line in _strings(json.loads(report_bytes.decode("utf-8"))):
        if line.startswith("/") or ":\\" in line:
            errs.append(f"путь: {line}")
        for s in forbidden:
            if s in line:
                errs.append(f"запрещено {s!r}: {line}")
    return errs


def keys(o):
    if isinstance(o, dict):
        for k, v in o.items():
            yield k
            yield from keys(v)
    elif isinstance(o, list):
        for v in o:
            yield from keys(v)


def grade_errors(report):
    errs = sorted(FORBIDDEN_KEYS & set(keys(report)))
    if len(report["summary"]) != 3:
        errs.append("summary: не 3 ключа")
    return errs


def cli(args, cwd=AI):
    return subprocess.run([sys.executable, "-m", "grader", *args], cwd=cwd, capture_output=True, text=True,
                          stdin=subprocess.DEVNULL)


def cli_args(name, out, key=KEY):
    m = meta_of(name)
    return ["--submission", str(sub(name)), "--variant", str(VARIANT), "--key", str(key),
            "--repo-id", m["repo_id"], "--sha", m["sha"], "--transport", m["transport"], "--out", str(out)]


# --- AI09-INV-1: вердикты = манифест, побайтность, нет оценки ---
@pytest.mark.parametrize("name", SUBS)
def test_inv1_manifest(reports, name):
    r = reports[name]
    exp = MANIFEST["submissions"][name]["expected"]
    print(name, json.dumps(r["summary"]), json.dumps({f["field"]: [f["consistency"], f["correctness"],
                                                                    f["misconception_id"]] for f in r["fields"]}))
    assert list(rep.contracts.validator("grader-report").iter_errors(r)) == []
    assert list(rep.contracts.validator("grader-report").iter_errors(rep.student_view(r))) == []
    assert r["stages"]["validate"]["status"] == exp["validate"]
    assert r["stages"]["execute"]["status"] == exp["execute"]
    assert r["summary"]["status"] == exp["summary"]
    assert [r["summary"]["checks_total"], r["summary"]["checks_passed"]] == exp["checks"]
    got = {f["field"]: {"consistency": f["consistency"], "correctness": f["correctness"],
                        "misconception_id": f["misconception_id"]} for f in r["fields"]}
    assert got == exp["fields"]
    assert [f["field"] for f in r["fields"]] == ([f["name"] for f in TASK["fields"]] if got else [])


class _NoSocket:
    def __init__(self, *a, **k):
        raise RuntimeError("сеть в процессе pytest запрещена тестом AI-09")


def test_inv1_bytes_repeat_without_network(reports, monkeypatch):
    monkeypatch.setattr(socket, "socket", _NoSocket)
    for name in SUBS:
        again = pipeline.grade(sub(name), VARIANT, KEY, meta_of(name), CFG)
        assert rep.dumps(again) == rep.dumps(reports[name]), name
        assert rep.dumps(rep.student_view(again)) == rep.dumps(rep.student_view(reports[name])), name


def test_inv1_cli_twice(tmp_path):
    outs = [tmp_path / "o1", tmp_path / "o2"]
    for out in outs:
        p = cli(cli_args("correct", out))
        print("stdout:", repr(p.stdout), "stderr:", p.stderr[-500:])
        assert p.returncode == 0
        assert p.stdout == "report: all_passed\n"
        assert not re.search(r"\d", p.stdout)
    for fname in ("report.full.json", "report.student.json"):
        assert (outs[0] / fname).read_bytes() == (outs[1] / fname).read_bytes()
    full = json.loads((outs[0] / "report.full.json").read_text(encoding="utf-8"))
    ref = pipeline.grade(sub("correct"), VARIANT, KEY, meta_of("correct"), CFG)
    assert (outs[0] / "report.full.json").read_bytes() == rep.dumps(ref)
    assert full["summary"]["status"] == "all_passed"


def test_inv1_cli_bad_args(tmp_path):
    out = tmp_path / "o"
    args = cli_args("correct", out)
    args[args.index("--sha") + 1] = "XYZ"
    p = cli(args)
    assert p.returncode == 2 and p.stdout == "" and p.stderr
    assert not out.exists()
    p = cli(["--submission", str(sub("correct"))])
    assert p.returncode == 2 and not out.exists()


def test_inv1_no_leaks_no_grade(reports, tmp_path):
    forbidden = [str(tmp_path), str(Path.home()), str(ROOT)]
    for name, r in reports.items():
        st = rep.student_view(r)
        for view in (r, st):
            assert leak_errors(rep.dumps(view), forbidden) == [], name
            assert grade_errors(view) == [], name
        assert "reference" not in set(keys(st)), name


# --- AI09-INV-2: эталон — оценка на данных, не параметр DGP ---
def test_inv2_reference_is_estimate(reports):
    f = by_field(reports["correct"])["diff_mean"]
    ref = KEY_DATA["reference"]["diff_mean"]["mean_diff"]["value"]
    theta = KEY_DATA["dgp_truth"]["theta"]
    print("reference", ref, "theta", theta, "tolerance", f["tolerance"])
    assert f["reference"] == ref
    assert f["reference"] != theta
    assert abs(theta - f["reference"]) > f["tolerance"]["value"] * abs(f["reference"])
    assert f["correctness"] == "ok"


# --- AI09-INV-3: допуски только из pre_pilot.toml ---
def test_inv3a_k_changes_verdict(outputs, tmp_path):
    x = outputs["correct"]["values"]["perm_p"]["value"]
    ref = KEY_DATA["reference"]["perm_p"]["permutation"]
    k = 0.5 * abs(x - ref["value"]) / (math.sqrt(2) * ref["mcse"])
    tol0 = config.tolerances(CFG)
    base = by_field(compare.compare_fields(TASK, results_of("correct"), outputs["correct"], KEY_DATA, tol0))
    assert base["perm_p"]["correctness"] == "ok"
    tol = config.tolerances(cfg_with(tmp_path, "[ppa_10]\nk = 4\n", f"[ppa_10]\nk = {k!r}\n"))
    assert tol.k == k
    got = by_field(compare.compare_fields(TASK, results_of("correct"), outputs["correct"], KEY_DATA, tol))
    print("k =", k, got["perm_p"])
    assert got["perm_p"]["correctness"] == "fail"


def test_inv3b_rel_changes_verdict(outputs, tmp_path):
    x = outputs["wrong-number"]["values"]["diff_mean"]["value"]
    r = KEY_DATA["reference"]["diff_mean"]["mean_diff"]["value"]
    rho = 2 * abs(x - r) / abs(r)
    tol0 = config.tolerances(CFG)
    base = by_field(compare.compare_fields(TASK, results_of("wrong-number"), outputs["wrong-number"], KEY_DATA, tol0))
    assert base["diff_mean"]["correctness"] == "fail"
    tol = config.tolerances(cfg_with(tmp_path, "[ppa_09]\nvalue = 1e-6\n", f"[ppa_09]\nvalue = {rho!r}\n"))
    assert tol.rel == rho
    got = by_field(compare.compare_fields(TASK, results_of("wrong-number"), outputs["wrong-number"], KEY_DATA, tol))
    print("rho =", rho, got["diff_mean"])
    assert got["diff_mean"]["correctness"] == "ok"


def test_inv3c_kind_abs_rejected(tmp_path):
    cfg = cfg_with(tmp_path, 'kind = "rel"\n', 'kind = "abs"\n')
    with pytest.raises(GraderInputError, match="PPA-09"):
        config.tolerances(cfg)


def test_inv3_no_numeric_literals_in_compare():
    tree = ast.parse((AI / "grader" / "compare.py").read_text(encoding="utf-8"))
    nums = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant)
            and isinstance(n.value, (int, float, complex)) and not isinstance(n.value, bool)}
    print("числовые константы compare.py:", nums)
    assert nums <= {0, 1, 2}


def test_inv3_ppa_names_only_in_config():
    """Код пакета (*.py): ppa_09/ppa_10 упоминаются только в config.py (README — документация, не код)."""
    hits = [p.name for p in sorted((AI / "grader").glob("*.py"))
            if p.name != "config.py" and re.search(r"ppa_09|ppa_10", p.read_text(encoding="utf-8"))]
    assert hits == []


# --- AI09-INV-4: check_key (С11) ---
def _key(mutate):
    k = copy.deepcopy(KEY_DATA)
    mutate(k)
    return k


def _perm(k):
    return k["reference"]["perm_p"]["permutation"]


def _task_unit(unit):
    t = copy.deepcopy(TASK)
    next(f for f in t["fields"] if f["name"] == "perm_p")["unit"] = unit
    return t


R_PERM = _perm(KEY_DATA)["value"]
BAD_KEYS = {
    "нет mcse": (TASK, lambda k: _perm(k).pop("mcse")),
    "mcse = 0": (TASK, lambda k: _perm(k).update(mcse=0.0)),
    "mcse × 10": (TASK, lambda k: _perm(k).update(mcse=_perm(k)["mcse"] * 10)),
    "mcse × 0.1": (TASK, lambda k: _perm(k).update(mcse=_perm(k)["mcse"] * 0.1)),
    "diff_mean = 0": (TASK, lambda k: k["reference"]["diff_mean"]["mean_diff"].update(value=0.0)),
    "нет welch": (TASK, lambda k: k["reference"]["t_stat"].pop("welch")),
    "у.е., mcse = 1.5|r|": (_task_unit("у.е."), lambda k: _perm(k).update(mcse=1.5 * abs(R_PERM))),
    "у.е., mcse = inf": (_task_unit("у.е."), lambda k: _perm(k).update(mcse=math.inf)),
    "known_errors чужое поле": (TASK, lambda k: k["known_errors"][0].update(field="nope")),
    "NaN в эталоне": (TASK, lambda k: k["reference"]["diff_mean"]["mean_diff"].update(value=math.nan)),
    "Infinity в known_errors": (TASK, lambda k: k["known_errors"][0].update(value=math.inf)),
    "1e999 в эталоне": (TASK, lambda k: k["reference"]["t_stat"]["welch"].update(value=json.loads("1e999"))),
}
GOOD_KEYS = {
    "фикстура": (TASK, lambda k: None),
    "mcse × 1.5 (доля)": (TASK, lambda k: _perm(k).update(mcse=_perm(k)["mcse"] * 1.5)),
    "у.е., исходный mcse": (_task_unit("у.е."), lambda k: None),
}


@pytest.mark.parametrize("case", list(BAD_KEYS))
def test_inv4_bad_key(case):
    task, mutate = BAD_KEYS[case]
    errs = compare.check_key(task, _key(mutate))
    print(case, errs)
    assert errs


@pytest.mark.parametrize("case", list(GOOD_KEYS))
def test_inv4_good_key(case):
    task, mutate = GOOD_KEYS[case]
    assert compare.check_key(task, _key(mutate)) == []


def test_inv4_grade_and_cli_refuse_bad_key(tmp_path):
    kp = tmp_path / "key.json"
    kp.write_text(json.dumps(_key(lambda k: _perm(k).update(mcse=_perm(k)["mcse"] * 10))), encoding="utf-8")
    with pytest.raises(GraderInputError):
        pipeline.grade(sub("correct"), VARIANT, kp, meta_of("correct"), CFG)
    out = tmp_path / "out"
    p = cli(cli_args("correct", out, key=kp))
    print("stderr:", p.stderr)
    assert p.returncode == 2 and p.stdout == ""
    assert not out.exists()


def test_inv4_cli_nan_key(tmp_path):
    """Решение формана 4: NaN в ключе (JSON-литерал NaN) — код 2, файлов отчёта нет."""
    kp = tmp_path / "key.json"
    kp.write_text(json.dumps(_key(lambda k: k["reference"]["diff_mean"]["mean_diff"].update(value=math.nan))),
                  encoding="utf-8")
    assert "NaN" in kp.read_text(encoding="utf-8")
    with pytest.raises(GraderInputError):
        pipeline.grade(sub("correct"), VARIANT, kp, meta_of("correct"), CFG)
    out = tmp_path / "out"
    p = cli(cli_args("correct", out, key=kp))
    print("stderr:", p.stderr)
    assert p.returncode == 2 and p.stdout == ""
    assert not out.exists()


# --- AI09-INV-5: consistency ≠ correctness ---
def test_inv5_consistency_vs_correctness(tmp_path):
    d = tmp_path / "s"
    shutil.copytree(sub("correct"), d, ignore=shutil.ignore_patterns("__pycache__"))
    data = results_of("correct")
    data["values"]["diff_mean"]["value"] *= 1 + 1e-3
    (d / "results.json").write_text(json.dumps(data), encoding="utf-8")
    f = by_field(pipeline.grade(d, VARIANT, KEY, meta_of("correct"), CFG))["diff_mean"]
    print(f)
    assert f["consistency"] == "fail"
    assert f["correctness"] == "ok"


# --- AI09-INV-6: README «Допуски» ---
def cells(row):
    """Ячейки строки markdown-таблицы; `\\|` внутри ячейки — не разделитель."""
    return [c.strip() for c in re.split(r"(?<!\\)\|", row.strip().strip("|"))]


def test_inv6_readme_tolerances():
    text = (AI / "grader" / "README.md").read_text(encoding="utf-8")
    sec = text.split("## Допуски", 1)[1].split("\n## ", 1)[0]
    rows = [ln for ln in sec.splitlines() if ln.startswith("|")]
    header = cells(rows[0])
    assert header == ["Тип", "Сравнение", "Допуск", "Источник значения", "Условия применимости",
                      "Что ломается при нарушении"]
    first = [cells(r)[0] for r in rows[2:]]
    assert first == ["замкнутая форма", "Монте-Карло", "метод", "самосогласованность", "эталон 0"]
    assert all(len(cells(r)) == len(header) for r in rows)
    sources = [cells(r)[3] for r in rows[2:]]
    assert sources == ["`ppa_09.value`", "`ppa_10.k`", "точное совпадение", "как правильность", "ошибка ключа"]
    assert "Ожидания фикстур AI-06 верны при `ppa_09.value < 1e-3` и `ppa_10.k ≥ 2`" in sec
    assert "Решения (`decisions`) не сверяются автоматически; их читает преподаватель." in sec
    assert "только для долей (`unit = \"доля\"`)" in sec and "`0 < mcse ≤ |r|`" in sec
