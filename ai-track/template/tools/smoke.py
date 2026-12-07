"""Smoke сдачи (шаги С9): запуск из корня репозитория `python tools/smoke.py`. Не оценка. stdlib + jsonschema."""
import hashlib
import importlib.util
import json
import math
import subprocess
import sys
import tomllib
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = Path(__file__).resolve().parent
CFG = tomllib.loads((TOOLS / "smoke_config.toml").read_text(encoding="utf-8"))
FAILED = False


def say(step, status, detail=""):
    global FAILED
    FAILED = FAILED or status == "fail"
    print(f"smoke: {step}: {status}" + (f": {detail}" if detail else ""))


def _load(name):
    try:
        return json.loads((ROOT / name).read_text(encoding="utf-8")), None
    except FileNotFoundError:
        return None, "not found"
    except (ValueError, OSError):
        return None, "unreadable"


def _plain(o):
    return o.item() if hasattr(o, "item") else str(o)


def child():
    """Режим ребёнка: печатает канонический JSON результата run("data"); вывод решения уходит в stderr."""
    spec = importlib.util.spec_from_file_location("solution", ROOT / "src" / "solution.py")
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(ROOT / "src"))
    try:
        with redirect_stdout(sys.stderr):
            spec.loader.exec_module(mod)
            out = mod.run("data")
        text = json.dumps({"values": out["values"], "decisions": out.get("decisions", {})},
                          sort_keys=True, default=_plain)
    except BaseException as e:  # noqa: BLE001
        sys.stderr.write(f"child error {type(e).__name__}\n")
        print(f"ERROR {type(e).__name__}")
        return 3
    print(text)
    return 0


def step_contract(task):
    if task is None:
        say("contract", "fail", "task.json not found")
        return False
    if task.get("contract_version") not in CFG["contract_versions"]:
        say("contract", "fail", "unsupported")
        return False
    say("contract", "ok")
    return True


def step_data(task):
    bad = False
    for item in task.get("data", []):
        p = ROOT / item["path"]
        digest = hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
        if digest != item["sha256"]:
            say("data", "warn", f"modified {item['path']}")
            bad = True
    if not bad:
        say("data", "ok")


def step_results(task):
    from jsonschema import Draft202012Validator
    res, err = _load("results.json")
    if res is None:
        say("results", "fail", f"results.json {err}")
        return None
    schema = json.loads((TOOLS / "results.schema.json").read_text(encoding="utf-8"))
    errs = sorted(Draft202012Validator(schema).iter_errors(res), key=lambda e: e.json_path)
    n_bad = len(errs)
    for e in errs:
        say("results", "fail", f"{e.json_path}: {e.validator}")
    if not isinstance(res, dict):
        return None
    for key in ("task_id", "variant_id"):
        if res.get(key) != task.get(key):
            say("results", "fail", f"{key} differs from task.json")
            n_bad += 1
    values = res.get("values")
    if isinstance(values, dict):
        fields = {f["name"]: f for f in task.get("fields", [])}
        for name in sorted(set(fields) ^ set(values)):
            say("results", "fail", f"field {name}: " + ("missing" if name in fields else "unknown"))
            n_bad += 1
        for name, f in fields.items():
            v = values.get(name)
            if not isinstance(v, dict):
                continue
            if v.get("method") not in f["allowed_methods"]:
                say("results", "fail", f"field {name}: method not allowed")
                n_bad += 1
            if "mc" in f:
                if v.get("reps") != f["mc"]["reps"]:
                    say("results", "fail", f"field {name}: reps differs from task.json")
                    n_bad += 1
                if "seed" not in v:
                    say("results", "fail", f"field {name}: seed missing")
                    n_bad += 1
    if n_bad:
        return None
    say("results", "ok")
    return res


def step_execute():
    try:
        p = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--child"], cwd=ROOT,
                           capture_output=True, text=True, timeout=CFG["timeout_s"])
    except subprocess.TimeoutExpired:
        say("execute", "fail", "timeout")
        return None
    lines = p.stdout.strip().splitlines()
    if p.returncode != 0 or not lines:
        cls = lines[-1].split(" ", 1)[1] if lines and lines[-1].startswith("ERROR ") else "ChildCrash"
        say("execute", "fail", f"error {cls}")
        return None
    try:
        got = json.loads(lines[-1])
    except ValueError:
        say("execute", "fail", "error BadOutput")
        return None
    say("execute", "ok")
    return got


def step_consistency(task, res, got):
    tol = CFG["rel_tol"]
    for f in task["fields"]:
        name = f["name"]
        claimed, calc = res["values"][name], (got["values"].get(name) if isinstance(got.get("values"), dict) else None)
        if not isinstance(calc, dict) or "value" not in calc:
            say("consistency", "fail", f"{name} отсутствует в выводе run")
        elif "mc" in f:
            if claimed.get("reps") == calc.get("reps") and claimed.get("seed") == calc.get("seed"):
                say("consistency", "ok", f"{name} значение не сверяется (допуск зависит от MCSE эталона, "
                                         "он только у преподавателя)")
            else:
                say("consistency", "fail", f"{name} reps/seed заявлены не те, что в выводе run")
        else:
            c, x = claimed["value"], calc["value"]
            if isinstance(x, (int, float)) and math.isfinite(x) and abs(c - x) <= tol * max(abs(c), abs(x)):
                say("consistency", "ok", name)
            else:
                say("consistency", "fail", f"{name} заявлено {c} получено {x}")


def main():
    task, _ = _load("task.json")
    if not step_contract(task):
        return 1
    step_data(task)
    res = step_results(task)
    got = step_execute()
    if res is not None and got is not None:
        step_consistency(task, res, got)
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(child() if "--child" in sys.argv[1:] else main())
