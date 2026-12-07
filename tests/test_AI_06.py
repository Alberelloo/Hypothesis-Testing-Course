"""Тесты AI-06: фикстуры грейдера — синтетический вариант, ключ, пять сдач, манифест (specs/AI-06.md, AI06-INV-1…5)."""
import ast
import csv
import hashlib
import importlib.util
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "ai-track" / "fixtures"
CONTRACTS = ROOT / "ai-track" / "contracts"
BUILDER = FIX / "build_fixtures.py"
COURSE = ROOT / "1. Дизайн и анализ экспериментов"
SUBS = ["correct", "wrong-number", "wrong-method", "nondeterministic", "bad-format"]
FIELDS = ["diff_mean", "t_stat", "perm_p"]
PARAMS = {"n_a": 200, "n_b": 60, "mu_a": 10.0, "sd_a": 1.0, "sd_b": 2.0, "theta": 0.25, "reps": 2000}
STUDENT_SEED = 11
SECRET_RES = [r"(?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{8,}", r"sk-ant-", r"AIza", r"ghp_", r"github_pat_",
              r"(?<![A-Za-z0-9])xox[abprs]-"]
COMPOSITION = ["README.md", "build_fixtures.py", "variant/task.json", "variant/data/groups.csv",
               "key/variant-key.json", "registry.csv", "manifest.json"] + \
              [f"submissions/{s}/src/solution.py" for s in SUBS] + [f"submissions/{s}/results.json" for s in SUBS]


def _json(rel):
    return json.loads((FIX / rel).read_text(encoding="utf-8"))


def _validator(name):
    return Draft202012Validator(json.loads((CONTRACTS / f"{name}.schema.json").read_text(encoding="utf-8")))


def _errors(name, doc):
    return sorted(e.json_path for e in _validator(name).iter_errors(doc))


def _keys(node):
    if isinstance(node, dict):
        for k, v in node.items():
            yield k
            yield from _keys(v)
    elif isinstance(node, list):
        for v in node:
            yield from _keys(v)


def _key():
    return _json("key/variant-key.json")


def _seed():
    return _key()["generator"]["seed"]


def _df():
    return pd.read_csv(FIX / "variant" / "data" / "groups.csv")


def _split(df):
    return (df.loc[df["group"] == "A", "metric"].to_numpy(), df.loc[df["group"] == "B", "metric"].to_numpy())


def _perm(x_a, x_b, seed, reps):
    """Независимая запись алгоритма P спеки."""
    x = np.concatenate([x_a, x_b])
    obs = abs(x_b.mean() - x_a.mean())
    rng = np.random.default_rng(seed)
    hits = 0
    for _ in range(reps):
        idx = rng.permutation(len(x))
        hits += abs(x[idx[:len(x_b)]].mean() - x[idx[len(x_b):]].mean()) >= obs
    return int(hits) / reps


def _load_solution(name):
    path = FIX / "submissions" / name / "src" / "solution.py"
    spec = importlib.util.spec_from_file_location(f"t_ai06_{name.replace('-', '_')}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------- AI06-INV-1
def test_inv1_composition_exists():
    missing = [r for r in COMPOSITION if not (FIX / r).is_file()]
    assert missing == []


def test_inv1_schemas_valid():
    assert _errors("task", _json("variant/task.json")) == []
    assert _errors("variant-key", _key()) == []
    with (FIX / "registry.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 1
    assert _errors("registry-row", rows[0]) == []
    for s in SUBS:
        errs = _errors("results", _json(f"submissions/{s}/results.json"))
        if s == "bad-format":
            assert errs == ["$.values.diff_mean.value"], errs
        else:
            assert errs == [], (s, errs)


def test_inv1_task_no_secret_keys_and_data_matches():
    task = _json("variant/task.json")
    forbidden = {"seed", "truth", "reference", "expected"}
    assert forbidden.isdisjoint(set(_keys(task)))
    (d,) = task["data"]
    raw = (FIX / "variant" / d["path"]).read_bytes()
    assert d["sha256"] == hashlib.sha256(raw).hexdigest()
    assert d["rows"] == len(_df()) == PARAMS["n_a"] + PARAMS["n_b"]
    assert [f["name"] for f in task["fields"]] == FIELDS
    assert task["fields"][2]["mc"] == {"reps": PARAMS["reps"], "seed_param": "seed"}
    assert "deadline" not in task


# ---------------------------------------------------------------- AI06-INV-2
def _course_seeds():
    seeds = {}
    for p in sorted(COURSE.glob("П[2-7]*/data/generate*.py")):
        for node in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "SEED" for t in node.targets):
                seeds[p.parent.parent.name.split(".")[0]] = ast.literal_eval(node.value)
    return seeds


def test_inv2_synthetic_markers_and_seeds(capsys):
    lines = (FIX / "README.md").read_text(encoding="utf-8").splitlines()
    assert lines[0] == "# СИНТЕТИЧЕСКАЯ ФИКСТУРА ГРЕЙДЕРА — не ключ варианта, не данные студентов"
    assert _json("variant/task.json")["task_id"].startswith("fixture-")
    man = _json("manifest.json")
    assert all(v["meta"]["repo_id"].startswith("r-fixture") for v in man["submissions"].values())
    s = _seed()
    seeds = _course_seeds()
    with capsys.disabled():
        print(f"\nSEED П2–П7: {seeds}; фикстура: s={s}, s+1={s + 1}, студент={STUDENT_SEED}")
    assert set(seeds) == {"П2", "П3", "П4", "П5", "П6", "П7"}
    assert {s, s + 1, STUDENT_SEED}.isdisjoint(set(seeds.values()))
    assert re.search(rf"(?<!\d){s}(?!\d)", "\n".join(lines))
    reg = (FIX / "registry.csv").read_text(encoding="utf-8")
    assert f",{s}," in reg and man["seed"] == s


def test_inv2_no_secrets():
    hits = []
    for p in sorted(FIX.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            text = p.read_text(encoding="utf-8")
            hits += [(str(p.relative_to(FIX)), r) for r in SECRET_RES if re.search(r, text)]
    assert hits == []


# ---------------------------------------------------------------- AI06-INV-3
def test_inv3_check_and_double_build(tmp_path):
    r = subprocess.run([sys.executable, str(BUILDER), "--check"], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stdout + r.stderr
    for d in ("a", "b"):
        r = subprocess.run([sys.executable, str(BUILDER), "--out", str(tmp_path / d)], capture_output=True,
                           text=True, cwd=ROOT)
        assert r.returncode == 0, r.stderr
    files_a = sorted(p.relative_to(tmp_path / "a") for p in (tmp_path / "a").rglob("*") if p.is_file())
    files_b = sorted(p.relative_to(tmp_path / "b") for p in (tmp_path / "b").rglob("*") if p.is_file())
    assert files_a == files_b and len(files_a) == 10
    for rel in files_a:
        assert (tmp_path / "a" / rel).read_bytes() == (tmp_path / "b" / rel).read_bytes(), rel


def test_inv3_check_detects_drift(tmp_path, monkeypatch):
    """Позитивный контроль: --check ловит расхождение (подменяем папку фикстуры копией с изменённым файлом)."""
    spec = importlib.util.spec_from_file_location("t_ai06_builder", BUILDER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.build(tmp_path)
    (tmp_path / "registry.csv").write_text("x\n", encoding="utf-8")
    monkeypatch.setattr(mod, "HERE", tmp_path)
    # решения берутся из HERE/submissions — копируем их
    for s in SUBS:
        src = FIX / "submissions" / s / "src" / "solution.py"
        (tmp_path / "submissions" / s / "src").mkdir(parents=True, exist_ok=True)
        (tmp_path / "submissions" / s / "src" / "solution.py").write_bytes(src.read_bytes())
    assert mod.check() == ["отличается: registry.csv"]


# ---------------------------------------------------------------- AI06-INV-4
def test_inv4_key_equals_estimates_on_data():
    key, df, s = _key(), _df(), _seed()
    x_a, x_b = _split(df)
    n_a, n_b = len(x_a), len(x_b)
    reps = PARAMS["reps"]
    diff = x_b.mean() - x_a.mean()
    t_w = diff / math.sqrt(x_a.var(ddof=1) / n_a + x_b.var(ddof=1) / n_b)
    sp2 = ((n_a - 1) * x_a.var(ddof=1) + (n_b - 1) * x_b.var(ddof=1)) / (n_a + n_b - 2)
    t_p = diff / math.sqrt(sp2 * (1 / n_a + 1 / n_b))
    p_ref = _perm(x_a, x_b, s + 1, reps)
    se_p = math.sqrt(p_ref * (1 - p_ref) / reps)
    ref = key["reference"]
    assert math.isclose(ref["diff_mean"]["mean_diff"]["value"], diff, rel_tol=1e-12)
    assert math.isclose(ref["t_stat"]["welch"]["value"], t_w, rel_tol=1e-12)
    assert ref["perm_p"]["permutation"]["value"] == p_ref
    assert math.isclose(ref["perm_p"]["permutation"]["mcse"], se_p, rel_tol=1e-12)
    assert key["dgp_truth"] == PARAMS
    assert ref["diff_mean"]["mean_diff"]["value"] != key["dgp_truth"]["theta"]
    (ke,) = key["known_errors"]
    assert ke["field"] == "t_stat" and ke["misconception_id"] == "MC-fixture-2b"
    assert math.isclose(ke["value"], t_p, rel_tol=1e-12)
    params_sha = hashlib.sha256(json.dumps(PARAMS, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    assert key["generator"] == {"name": "ai-track/fixtures/build_fixtures.py", "commit": "0" * 40, "seed": s,
                                "params_sha256": params_sha}

    # самопроверки — независимый пересчёт
    p_stud = _perm(x_a, x_b, STUDENT_SEED, reps)
    wrong = _json("submissions/wrong-number/results.json")["values"]
    w_d, w_t = wrong["diff_mean"]["value"], wrong["t_stat"]["value"]

    def strs(vals):
        return {x for v in vals for x in (repr(v), format(v, ".6g"))}

    truth_nums = [v for v in PARAMS.values()]
    checks = {
        "estimate_differs_from_theta": abs(diff - PARAMS["theta"]) >= 0.001,
        "welch_pooled_distinct": abs(t_w - t_p) >= 0.05 * abs(t_w),
        "perm_normal_approx": reps * p_ref >= 10 and reps * (1 - p_ref) >= 10,
        "correct_mc_differs": p_stud != p_ref,
        "correct_mc_close": abs(p_stud - p_ref) <= 2 * math.sqrt(2) * se_p,
        "wrong_number_far": abs(w_d - diff) >= 0.001 * abs(diff) and abs(w_t - t_w) >= 0.001 * abs(t_w),
        "wrong_not_known_error": abs(w_t - t_p) >= 0.001 * abs(t_p),
        "no_reference_collision": not (strs([w_d, w_t, wrong["perm_p"]["value"]])
                                       & strs([diff, t_w, p_ref] + truth_nums)),
    }
    assert checks == key["self_checks"]
    assert all(checks.values())


def test_inv4_seed_is_first_valid():
    """Правило зерна: s — первое ≥ 990001 со всеми самопроверками (при s = 990001 — тривиально первое)."""
    spec = importlib.util.spec_from_file_location("t_ai06_builder_seed", BUILDER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    s = _seed()
    assert s >= mod.SEED_BASE == 990001
    assert mod.SEED_TRIES == 1000 and s < mod.SEED_BASE + mod.SEED_TRIES


def test_inv4_expectation_conditions_hold_for_config():
    """Условия ожиданий манифеста (README): ppa_09 rel < 1e-3, ppa_10.k ≥ 2."""
    import tomllib
    cfg = tomllib.loads((ROOT / "ai-track" / "config" / "pre_pilot.toml").read_text(encoding="utf-8"))
    assert cfg["ppa_09"]["kind"] == "rel" and cfg["ppa_09"]["value"] < 1e-3 and cfg["ppa_10"]["k"] >= 2
    readme = (FIX / "README.md").read_text(encoding="utf-8")
    for frag in ('ppa_09.kind = "rel"', "ppa_09.value < 1e-3", "ppa_10.k ≥ 2", "R = mc.reps"):
        assert frag in readme, frag


# ---------------------------------------------------------------- AI06-INV-5
def test_inv5_solutions_reproduce_results():
    data_dir = FIX / "variant" / "data"
    for s in ("correct", "wrong-number", "wrong-method"):
        out = _load_solution(s).run(data_dir)
        res = _json(f"submissions/{s}/results.json")
        assert out["values"] == res["values"], s
        assert out["decisions"] == res["decisions"] == {"primary_method": "welch"}, s
        assert (res["task_id"], res["contract_version"], res["variant_id"]) == ("fixture-two-groups", 1, "v-0f1c7e")
    assert _load_solution("wrong-method").run(data_dir)["values"]["t_stat"]["method"] == "student_pooled"
    assert (FIX / "submissions/bad-format/src/solution.py").read_bytes() == \
           (FIX / "submissions/correct/src/solution.py").read_bytes()
    correct = _json("submissions/correct/results.json")
    bad = _json("submissions/bad-format/results.json")
    assert bad["values"]["diff_mean"]["value"] == repr(correct["values"]["diff_mean"]["value"])
    nd = _json("submissions/nondeterministic/results.json")
    assert nd["values"] == correct["values"]
    assert nd["decisions"] == {"primary_method": "welch", "sample_id": "0"}


def test_inv5_nondeterministic_differs():
    mod = _load_solution("nondeterministic")
    data_dir = FIX / "variant" / "data"
    a, b = mod.run(data_dir), mod.run(data_dir)
    assert a["decisions"]["sample_id"] != b["decisions"]["sample_id"]


def _ok(**over):
    f = {k: {"consistency": "ok", "correctness": "ok", "misconception_id": None} for k in FIELDS}
    for k, v in over.items():
        f[k] = {**f[k], **v}
    return f


def test_inv5_manifest_matches_table():
    man = _json("manifest.json")
    s = _seed()
    expected = {
        "correct": ("ok", "ok", "all_passed", [7, 7], _ok()),
        "wrong-number": ("ok", "ok", "some_failed", [7, 5],
                         _ok(diff_mean={"correctness": "fail"}, t_stat={"correctness": "fail"})),
        "wrong-method": ("ok", "ok", "some_failed", [7, 6],
                         _ok(t_stat={"correctness": "fail", "misconception_id": "MC-fixture-2b"})),
        "nondeterministic": ("ok", "nondeterministic", "some_failed", [1, 0], {}),
        "bad-format": ("invalid", "skipped", "invalid", [0, 0], {}),
    }
    assert man["fixture_version"] == 1 and man["seed"] == s
    assert set(man["submissions"]) == set(SUBS)
    for name, (val, exe, summ, checks, fields) in expected.items():
        sub = man["submissions"][name]
        assert sub["meta"] == {"repo_id": "r-fixture" + name.replace("-", ""),
                               "sha": hashlib.sha1(name.encode()).hexdigest(), "transport": "manual"}
        assert sub["expected"] == {"validate": val, "execute": exe, "summary": summ, "checks": checks,
                                   "fields": fields}, name
        # правило счёта: 1 + Σ(consistency + correctness≠not_checked); invalid → 0; execute≠ok → 1
        if val == "invalid":
            total = 0
        elif exe != "ok":
            total = 1
        else:
            total = 1 + sum(1 + (f["correctness"] != "not_checked") for f in fields.values())
        assert checks[0] == total, name
