"""Сборщик СИНТЕТИЧЕСКОЙ ФИКСТУРЫ ГРЕЙДЕРА (спека AI-06). Не ключ варианта, не данные студентов.

Пишет: variant/task.json, variant/data/groups.csv, key/variant-key.json, registry.csv, manifest.json,
submissions/<имя>/results.json. Решения submissions/<имя>/src/solution.py пишутся руками и здесь только
импортируются (correct, wrong-number, wrong-method); код nondeterministic и bad-format не запускается.

Зерно данных s — первое s ≥ SEED_BASE, на котором все самопроверки ключа True (перебор ≤ SEED_TRIES зёрен).
Зерно эталона перестановок — s + 1; зерно «студента» — значение по умолчанию параметра seed решения.

Запуск:
    python ai-track/fixtures/build_fixtures.py               # пересобрать в папку фикстуры
    python ai-track/fixtures/build_fixtures.py --out DIR     # собрать в DIR
    python ai-track/fixtures/build_fixtures.py --check       # собрать во временную папку и сравнить побайтно
"""
import argparse
import csv
import hashlib
import importlib.util
import io
import json
import math
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent

PARAMS = {"n_a": 200, "n_b": 60, "mu_a": 10.0, "sd_a": 1.0, "sd_b": 2.0, "theta": 0.25, "reps": 2000}
SEED_BASE = 990001
SEED_TRIES = 1000

TASK_ID = "fixture-two-groups"
CONTRACT_VERSION = 1
VARIANT_ID = "v-0f1c7e"
KEY_VERSION = 1
GENERATOR_NAME = "ai-track/fixtures/build_fixtures.py"
GENERATOR_COMMIT = "0" * 40  # синтетическая фикстура, коммита генератора нет
MC_ID = "MC-fixture-2b"
MC_LABEL = "t Стьюдента с объединённой дисперсией при неравных дисперсиях и неравных размерах групп"

SUBMISSIONS = ["correct", "wrong-number", "wrong-method", "nondeterministic", "bad-format"]
FIELDS = ["diff_mean", "t_stat", "perm_p"]

GENERATED = [
    "variant/task.json",
    "variant/data/groups.csv",
    "key/variant-key.json",
    "registry.csv",
    "manifest.json",
] + [f"submissions/{name}/results.json" for name in SUBMISSIONS]


# ------------------------------------------------------------------ вычисления на данных
def params_sha256(params=PARAMS):
    return hashlib.sha256(json.dumps(params, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def make_data(seed, params=PARAMS) -> pd.DataFrame:
    """Данные варианта: сначала группа A (N(mu_a, sd_a)), затем B (N(mu_a + theta, sd_b))."""
    rng = np.random.default_rng(seed)
    x_a = rng.normal(params["mu_a"], params["sd_a"], params["n_a"])
    x_b = rng.normal(params["mu_a"] + params["theta"], params["sd_b"], params["n_b"])
    n = params["n_a"] + params["n_b"]
    return pd.DataFrame({
        "user_id": np.arange(1, n + 1),
        "group": ["A"] * params["n_a"] + ["B"] * params["n_b"],
        "metric": np.concatenate([x_a, x_b]),
    })


def split(df: pd.DataFrame):
    x_a = df.loc[df["group"] == "A", "metric"].to_numpy()
    x_b = df.loc[df["group"] == "B", "metric"].to_numpy()
    return x_a, x_b


def mean_diff(df: pd.DataFrame) -> float:
    x_a, x_b = split(df)
    return float(x_b.mean() - x_a.mean())


def t_welch(df: pd.DataFrame) -> float:
    x_a, x_b = split(df)
    se = np.sqrt(x_a.var(ddof=1) / len(x_a) + x_b.var(ddof=1) / len(x_b))
    return float((x_b.mean() - x_a.mean()) / se)


def t_pooled(df: pd.DataFrame) -> float:
    x_a, x_b = split(df)
    n_a, n_b = len(x_a), len(x_b)
    s2 = ((n_a - 1) * x_a.var(ddof=1) + (n_b - 1) * x_b.var(ddof=1)) / (n_a + n_b - 2)
    return float((x_b.mean() - x_a.mean()) / np.sqrt(s2 * (1 / n_a + 1 / n_b)))


def perm_p(df: pd.DataFrame, seed, reps) -> float:
    """Алгоритм P спеки AI-06 (тот же, что в решениях)."""
    x_a, x_b = split(df)
    x = np.concatenate([x_a, x_b])
    n, n_b = len(x), len(x_b)
    obs = abs(x_b.mean() - x_a.mean())
    rng = np.random.default_rng(seed)
    count = 0
    for _ in range(reps):
        idx = rng.permutation(n)
        d = abs(x[idx[:n_b]].mean() - x[idx[n_b:]].mean())
        count += d >= obs
    return int(count) / reps


def mcse(p, reps) -> float:
    return math.sqrt(p * (1 - p) / reps)


def load_solution(name):
    path = HERE / "submissions" / name / "src" / "solution.py"
    spec = importlib.util.spec_from_file_location(f"fixture_solution_{name.replace('-', '_')}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _num_strings(values):
    return {s for v in values for s in (repr(v), format(v, ".6g"))}


def self_checks(theta, ref, t_pool, reps, stud, wrong, truth) -> dict:
    """Самопроверки ключа (спека AI-06); пороги не зависят от pre_pilot.toml."""
    d_ref, t_ref, p_ref, p_mcse = ref["diff_mean"], ref["t_stat"], ref["perm_p"], ref["perm_p_mcse"]
    p_stud = stud["perm_p"]["value"]
    ref_values = [d_ref, t_ref, p_ref]
    truth_values = [v for v in truth.values() if isinstance(v, (int, float)) and not isinstance(v, bool)]
    wrong_values = [wrong[f]["value"] for f in FIELDS]
    return {
        "estimate_differs_from_theta": abs(d_ref - theta) >= 0.001,
        "welch_pooled_distinct": abs(t_ref - t_pool) >= 0.05 * abs(t_ref),
        "perm_normal_approx": reps * p_ref >= 10 and reps * (1 - p_ref) >= 10,
        "correct_mc_differs": p_stud != p_ref,
        "correct_mc_close": abs(p_stud - p_ref) <= 2 * math.sqrt(2) * p_mcse,
        "wrong_number_far": all(abs(wrong[f]["value"] - ref[f]) >= 0.001 * abs(ref[f])
                                for f in ("diff_mean", "t_stat")),
        "wrong_not_known_error": abs(wrong["t_stat"]["value"] - t_pool) >= 0.001 * abs(t_pool),
        "no_reference_collision": not (_num_strings(wrong_values) & _num_strings(ref_values + truth_values)),
    }


# ------------------------------------------------------------------ запись
def dump_json(obj) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False, float_format="%.6f", lineterminator="\n").encode("utf-8")


def task_json(data_sha, rows, reps) -> dict:
    return {
        "task_id": TASK_ID,
        "contract_version": CONTRACT_VERSION,
        "variant_id": VARIANT_ID,
        "data": [{"path": "data/groups.csv", "sha256": data_sha, "rows": rows}],
        "entrypoint": {"module": "src/solution.py", "function": "run", "args": ["data_dir"]},
        "results_schema": {"id": "results", "version": 1},
        "fields": [
            {"name": "diff_mean", "kind": "number", "unit": "у.е. на пользователя",
             "description": "Разность средних metric: mean(B) − mean(A)", "allowed_methods": ["mean_diff"]},
            {"name": "t_stat", "kind": "number", "unit": "безразмерная",
             "description": "t-статистика Уэлча для разности B − A (выборочные дисперсии с ddof=1)",
             "allowed_methods": ["welch"]},
            {"name": "perm_p", "kind": "number", "unit": "доля",
             "description": "Перестановочный p-value для |mean(B) − mean(A)|, доля перестановок с d ≥ obs",
             "allowed_methods": ["permutation"], "mc": {"reps": reps, "seed_param": "seed"}},
        ],
        "required_checks": ["Проверить размеры групп A и B", "Разность считать как B − A"],
    }


def results_json(run_out) -> dict:
    return {"task_id": TASK_ID, "contract_version": CONTRACT_VERSION, "variant_id": VARIANT_ID,
            "values": run_out["values"], "decisions": run_out["decisions"]}


def _ok_fields(overrides=None):
    fields = {f: {"consistency": "ok", "correctness": "ok", "misconception_id": None} for f in FIELDS}
    for f, upd in (overrides or {}).items():
        fields[f] = {**fields[f], **upd}
    return fields


def manifest_json(seed) -> dict:
    expected = {
        "correct": {"validate": "ok", "execute": "ok", "summary": "all_passed", "checks": [7, 7],
                    "fields": _ok_fields()},
        "wrong-number": {"validate": "ok", "execute": "ok", "summary": "some_failed", "checks": [7, 5],
                         "fields": _ok_fields({"diff_mean": {"correctness": "fail"},
                                               "t_stat": {"correctness": "fail"}})},
        "wrong-method": {"validate": "ok", "execute": "ok", "summary": "some_failed", "checks": [7, 6],
                         "fields": _ok_fields({"t_stat": {"correctness": "fail", "misconception_id": MC_ID}})},
        "nondeterministic": {"validate": "ok", "execute": "nondeterministic", "summary": "some_failed",
                             "checks": [1, 0], "fields": {}},
        "bad-format": {"validate": "invalid", "execute": "skipped", "summary": "invalid", "checks": [0, 0],
                       "fields": {}},
    }
    subs = {}
    for name in SUBMISSIONS:
        subs[name] = {
            "meta": {"repo_id": "r-fixture" + name.replace("-", ""),
                     "sha": hashlib.sha1(name.encode()).hexdigest(), "transport": "manual"},
            "expected": expected[name],
        }
    return {"fixture_version": 1, "seed": seed, "submissions": subs}


def registry_bytes(seed, p_sha) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["variant_id", "task_id", "generator", "generator_commit", "seed", "params_sha256", "status",
                "reason"])
    w.writerow([VARIANT_ID, TASK_ID, GENERATOR_NAME, GENERATOR_COMMIT, str(seed), p_sha, "accepted", ""])
    return buf.getvalue().encode("utf-8")


# ------------------------------------------------------------------ сборка
def try_seed(seed, data_path: Path, sols):
    """Пишет CSV для зерна, перечитывает его и считает эталоны и самопроверки по перечитанным данным."""
    data_path.parent.mkdir(parents=True, exist_ok=True)
    data_path.write_bytes(csv_bytes(make_data(seed)))
    df = pd.read_csv(data_path)
    reps = PARAMS["reps"]
    p_ref = perm_p(df, seed + 1, reps)
    ref = {"diff_mean": mean_diff(df), "t_stat": t_welch(df), "perm_p": p_ref, "perm_p_mcse": mcse(p_ref, reps)}
    t_pool = t_pooled(df)
    outs = {name: mod.run(data_path.parent) for name, mod in sols.items()}
    checks = self_checks(PARAMS["theta"], ref, t_pool, reps, outs["correct"]["values"],
                         outs["wrong-number"]["values"], PARAMS)
    return df, ref, t_pool, outs, checks


def build(out: Path) -> int:
    out = Path(out)
    sols = {name: load_solution(name) for name in ("correct", "wrong-number", "wrong-method")}
    data_path = out / "variant" / "data" / "groups.csv"
    for seed in range(SEED_BASE, SEED_BASE + SEED_TRIES):
        df, ref, t_pool, outs, checks = try_seed(seed, data_path, sols)
        if all(checks.values()):
            break
    else:
        raise RuntimeError(f"нет зерна в [{SEED_BASE}, {SEED_BASE + SEED_TRIES}) со всеми самопроверками")

    data = data_path.read_bytes()
    reps = PARAMS["reps"]
    p_sha = params_sha256()
    files = {
        "variant/task.json": dump_json(task_json(hashlib.sha256(data).hexdigest(), len(df), reps)),
        "key/variant-key.json": dump_json({
            "task_id": TASK_ID, "contract_version": CONTRACT_VERSION, "variant_id": VARIANT_ID,
            "key_version": KEY_VERSION,
            "generator": {"name": GENERATOR_NAME, "commit": GENERATOR_COMMIT, "seed": seed, "params_sha256": p_sha},
            "dgp_truth": PARAMS,
            "reference": {
                "diff_mean": {"mean_diff": {"value": ref["diff_mean"]}},
                "t_stat": {"welch": {"value": ref["t_stat"]}},
                "perm_p": {"permutation": {"value": ref["perm_p"], "mcse": ref["perm_p_mcse"]}},
            },
            "known_errors": [{"field": "t_stat", "value": t_pool, "misconception_id": MC_ID, "label": MC_LABEL}],
            "self_checks": checks,
        }),
        "registry.csv": registry_bytes(seed, p_sha),
        "manifest.json": dump_json(manifest_json(seed)),
    }
    correct = results_json(outs["correct"])
    bad = json.loads(json.dumps(correct))
    bad["values"]["diff_mean"]["value"] = repr(correct["values"]["diff_mean"]["value"])
    nondet = {**json.loads(json.dumps(correct)), "decisions": {"primary_method": "welch", "sample_id": "0"}}
    files["submissions/correct/results.json"] = dump_json(correct)
    files["submissions/wrong-number/results.json"] = dump_json(results_json(outs["wrong-number"]))
    files["submissions/wrong-method/results.json"] = dump_json(results_json(outs["wrong-method"]))
    files["submissions/bad-format/results.json"] = dump_json(bad)
    files["submissions/nondeterministic/results.json"] = dump_json(nondet)

    for rel, content in files.items():
        p = out / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(content)
    return seed


def check() -> list[str]:
    """Собирает во временную папку и сравнивает побайтно с файлами фикстуры; возвращает расхождения."""
    diffs = []
    with tempfile.TemporaryDirectory() as tmp:
        build(Path(tmp))
        for rel in GENERATED:
            new, old = Path(tmp) / rel, HERE / rel
            if not old.exists():
                diffs.append(f"нет файла: {rel}")
            elif old.read_bytes() != new.read_bytes():
                diffs.append(f"отличается: {rel}")
    return diffs


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=HERE, help="куда писать (по умолчанию — папка фикстуры)")
    ap.add_argument("--check", action="store_true", help="сравнить пересборку с закоммиченными файлами")
    args = ap.parse_args(argv)
    if args.check:
        diffs = check()
        for d in diffs:
            print(d)
        if diffs:
            return 1
        print("фикстура совпадает с пересборкой")
        return 0
    seed = build(args.out)
    print(f"s = {seed}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
