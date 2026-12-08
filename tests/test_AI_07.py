"""Тесты AI-07: грейдер — validate и report (specs/AI-07.md, AI07-INV-1…5)."""
import copy
import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ai-track"))
import grader  # noqa: E402
from grader import GraderInputError, pipeline, report as rep, validate as val  # noqa: E402

FIX = ROOT / "ai-track" / "fixtures"
VARIANT = FIX / "variant"
KEY = FIX / "key" / "variant-key.json"
MANIFEST = json.loads((FIX / "manifest.json").read_text(encoding="utf-8"))
TASK = json.loads((VARIANT / "task.json").read_text(encoding="utf-8"))
SUBS = ["correct", "wrong-number", "wrong-method", "nondeterministic", "bad-format"]
CFG = grader.config.load()
FORBIDDEN_KEYS = {"grade", "final_grade", "score", "points", "mark"}


def sub(name):
    return FIX / "submissions" / name


def meta_of(name):
    return MANIFEST["submissions"][name]["meta"]


def mutated(tmp_path, mutate, raw=None):
    d = tmp_path / "s"
    shutil.copytree(sub("correct"), d)
    p = d / "results.json"
    if raw is not None:
        p.write_text(raw, encoding="utf-8")
    elif mutate is None:
        p.unlink()
    else:
        data = json.loads(p.read_text(encoding="utf-8"))
        mutate(data)
        p.write_text(json.dumps(data), encoding="utf-8")
    return d


def _pop_perm(d):
    del d["values"]["perm_p"]


def _no_seed(d):
    del d["values"]["perm_p"]["seed"]


CASES = {
    "нет файла": (None, "results.json: нет файла"),
    "contract_version=2": (lambda d: d.update(contract_version=2), "results.json: contract_version: unsupported"),
    "чужой task_id": (lambda d: d.update(task_id="other"), "results.json: task_id: не совпадает с задачей"),
    "чужой variant_id": (lambda d: d.update(variant_id="v-abcdef"), "results.json: variant_id: не совпадает с задачей"),
    "нет perm_p": (_pop_perm, "results.json: values: нет поля perm_p"),
    "лишнее x": (lambda d: d["values"].update(x={"value": 1.0, "method": "m"}), "results.json: values: лишнее поле x"),
    "нет seed": (_no_seed, "results.json: values.perm_p: reps ≠ mc.reps"),
    "reps=1999": (lambda d: d["values"]["perm_p"].update(reps=1999), "results.json: values.perm_p: reps ≠ mc.reps"),
}


def raw_nan():
    text = (sub("correct") / "results.json").read_text(encoding="utf-8")
    return text.replace("0.1595", "NaN")


# --- AI07-INV-1 ---
@pytest.mark.parametrize("name", ["correct", "wrong-number", "wrong-method", "nondeterministic"])
def test_inv1_fixtures_ok(name):
    r = val.validate(sub(name), TASK)
    print(name, r.errors)
    assert r.status == "ok" and r.errors == ()


def test_inv1_bad_format():
    r = val.validate(sub("bad-format"), TASK)
    print("bad-format", r.errors)
    assert r.status == "invalid"
    assert r.errors == ("results.json: $.values.diff_mean.value: type",)


@pytest.mark.parametrize("case", list(CASES))
def test_inv1_planted(tmp_path, case):
    mutate, expected = CASES[case]
    r = val.validate(mutated(tmp_path, mutate), TASK)
    print(case, r.errors)
    assert r.status == "invalid" and expected in r.errors
    assert list(r.errors) == sorted(r.errors)


def test_inv1_nan(tmp_path):
    r = val.validate(mutated(tmp_path, None, raw=raw_nan()), TASK)
    print("NaN", r.errors)
    assert r.errors == ("results.json: не JSON (ValueError)",)


def test_inv1_method_outside_allowed_is_ok(tmp_path):
    r = val.validate(mutated(tmp_path, lambda d: d["values"]["t_stat"].update(method="student_pooled")), TASK)
    print("student_pooled", r.errors)
    assert r.status == "ok"


def test_inv1_teacher_input_errors(tmp_path):
    bad = copy.deepcopy(TASK)
    bad["fields"][0]["kind"] = "category"
    with pytest.raises(GraderInputError):
        val.validate(sub("correct"), bad)
    with pytest.raises(GraderInputError):
        val.validate(sub("correct"), {"task_id": "x"})


# --- AI07-INV-2 ---
def grade_bad(name="bad-format"):
    return pipeline.grade(sub(name), VARIANT, KEY, meta_of(name), CFG)


def test_inv2_bad_format_report():
    r1, r2 = grade_bad(), grade_bad()
    assert rep.dumps(r1) == rep.dumps(r2)
    assert list(rep.contracts.validator("grader-report").iter_errors(r1)) == []
    assert r1["stages"]["execute"] == {"status": "skipped", "runs": 0}
    assert r1["fields"] == []
    assert r1["summary"] == {"checks_total": 0, "checks_passed": 0, "status": "invalid"}


def test_valid_submission_graded():
    """После AI-09 валидная сдача доходит до отчёта (заглушка NotImplementedError снята)."""
    r = grade_bad("correct")
    assert r["stages"]["validate"]["status"] == "ok" and r["fields"]


def obs(field, cons="ok", corr="ok", tol=None, ref=1.0, claimed=1.0):
    f = {"field": field, "method": "m", "claimed": claimed, "recomputed": 1.0, "consistency": cons,
         "reference": ref, "correctness": corr, "misconception_id": None}
    if tol:
        f["tolerance"] = tol
    return f


def synthetic():
    fields = [obs("a", tol={"kind": "rel", "value": 0.01}),
              obs("b", tol={"kind": "mc", "value": 0.02}),
              obs("c", corr="fail", ref=2.0)]
    return rep.build_report(task=TASK, key_version=1, meta=meta_of("correct"),
                            validate=val.ValidateResult("ok", ()), execute={"status": "ok", "runs": 2}, fields=fields)


def test_inv2_dumps_idempotent_sorted():
    r = synthetic()
    b = rep.dumps(r)
    assert rep.dumps(json.loads(b)) == b

    def walk(o):
        if isinstance(o, dict):
            assert list(o) == sorted(o)
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(json.loads(b))


def test_summary_counting_rule():
    r = synthetic()
    # total = 1 + 3*2 = 7; passed = execute 1 + (3 consistency ok) + (2 correctness ok) = 6
    assert r["summary"] == {"checks_total": 7, "checks_passed": 6, "status": "some_failed"}
    f = [obs("a", corr="not_checked")]
    r2 = rep.build_report(task=TASK, key_version=1, meta=meta_of("correct"), validate=val.ValidateResult("ok", ()),
                          execute={"status": "ok", "runs": 2}, fields=f)
    assert r2["summary"] == {"checks_total": 2, "checks_passed": 2, "status": "all_passed"}


def test_float_serialization_and_nan():
    f = [obs("a", claimed=np.float64(0.1) + 0.2)]
    r = rep.build_report(task=TASK, key_version=1, meta=meta_of("correct"), validate=val.ValidateResult("ok", ()),
                         execute={"status": "ok", "runs": 2}, fields=f)
    assert b"0.30000000000000004" in rep.dumps(r)
    with pytest.raises(ValueError):
        rep.build_report(task=TASK, key_version=1, meta=meta_of("correct"), validate=val.ValidateResult("ok", ()),
                         execute={"status": "ok", "runs": 2}, fields=[obs("a", claimed=float("nan"))])


# --- AI07-INV-3 ---
def leak_errors(report_bytes, forbidden):
    text = report_bytes.decode("utf-8")
    errs = []
    for line in _strings(json.loads(text)):
        if line.startswith("/") or ":\\" in line:
            errs.append(f"путь: {line}")
        for s in forbidden:
            if s in line:
                errs.append(f"запрещено {s!r}: {line}")
    return errs


def _strings(o):
    if isinstance(o, dict):
        for v in o.values():
            yield from _strings(v)
    elif isinstance(o, list):
        for v in o:
            yield from _strings(v)
    elif isinstance(o, str):
        yield o


def test_inv3_no_paths(tmp_path):
    forbidden = [str(tmp_path), str(Path.home()), str(ROOT)]
    r = synthetic()
    assert leak_errors(rep.dumps(r), forbidden) == []
    assert leak_errors(rep.dumps(grade_bad()), forbidden) == []
    leaky = copy.deepcopy(r)
    leaky["stages"]["validate"]["errors"].append("/tmp/x")
    assert leak_errors(rep.dumps(leaky), forbidden)
    # студенческий отчёт и отчёты по всем плохим сдачам
    assert leak_errors(rep.dumps(rep.student_view(r)), forbidden) == []
    d = mutated(tmp_path, lambda x: x.update(task_id="other"))
    vr = val.validate(d, TASK)
    r3 = rep.build_report(task=TASK, key_version=1, meta=meta_of("correct"), validate=vr,
                          execute={"status": "skipped", "runs": 0}, fields=[])
    assert leak_errors(rep.dumps(r3), forbidden) == []


# --- AI07-INV-4 ---
def keys(o):
    if isinstance(o, dict):
        for k, v in o.items():
            yield k
            yield from keys(v)
    elif isinstance(o, list):
        for v in o:
            yield from keys(v)


def test_inv4_no_grade_keys():
    for r in (synthetic(), rep.student_view(synthetic()), grade_bad()):
        assert not FORBIDDEN_KEYS & set(keys(r))
        assert len(r["summary"]) == 3


def test_inv4_student_view():
    full = synthetic()
    st = rep.student_view(full)
    assert "reference" not in set(keys(st))
    assert "reference" in set(keys(full))
    assert list(rep.contracts.validator("grader-report").iter_errors(st)) == []
    for ff, sf in zip(full["fields"], st["fields"]):
        ff = copy.deepcopy(ff)
        ff.pop("reference")
        if ff.get("tolerance", {}).get("kind") == "mc":
            assert "value" not in sf["tolerance"]
            ff["tolerance"].pop("value")
        assert ff == sf
    assert st["fields"][0]["tolerance"]["value"] == 0.01
    assert {k: v for k, v in full.items() if k != "fields"} == {k: v for k, v in st.items() if k != "fields"}


def test_write(tmp_path):
    r = synthetic()
    rep.write(r, tmp_path / "out")
    assert (tmp_path / "out" / "report.full.json").read_bytes() == rep.dumps(r)
    assert (tmp_path / "out" / "report.student.json").read_bytes() == rep.dumps(rep.student_view(r))


# --- AI07-INV-5 ---
def test_inv5_key_after_validate(monkeypatch, tmp_path):
    order = []
    real_v, real_k = val.validate, pipeline.load_key
    monkeypatch.setattr(val, "validate", lambda *a, **k: (order.append("validate"), real_v(*a, **k))[1])
    monkeypatch.setattr(pipeline, "load_key", lambda *a, **k: (order.append("key"), real_k(*a, **k))[1])
    grade_bad()
    assert order == ["validate", "key"]

    key = json.loads(KEY.read_text(encoding="utf-8"))
    key["variant_id"] = "v-abcdef"
    kp = tmp_path / "key.json"
    kp.write_text(json.dumps(key), encoding="utf-8")
    out = tmp_path / "out"
    with pytest.raises(GraderInputError):
        rep.write(pipeline.grade(sub("bad-format"), VARIANT, kp, meta_of("bad-format"), CFG), out)
    assert not out.exists()  # ошибка ключа прерывает до записи: отчёт не пишется
