"""Стадия 4: отчёт — наблюдения без оценки, побайтно воспроизводимый (INV-1, INV-7)."""
import copy
import hashlib
import json
import numbers
from pathlib import Path

from . import GRADER_VERSION, REPORT_VERSION, contracts

ENV_LOCK = Path(__file__).resolve().parents[1] / "requirements.txt"


def _num(x):
    if isinstance(x, bool) or not isinstance(x, numbers.Real):
        return x
    return float(x)


def _field(f):
    f = copy.deepcopy(f)
    for k in ("claimed", "recomputed", "reference"):
        if k in f:
            f[k] = _num(f[k])
    if "value" in f.get("tolerance", {}):
        f["tolerance"]["value"] = _num(f["tolerance"]["value"])
    return f


def _summary(validate, execute, fields):
    if validate.status == "invalid":
        return {"checks_total": 0, "checks_passed": 0, "status": "invalid"}
    total = 1
    passed = 1 if execute["status"] == "ok" else 0
    for f in fields:
        total += 1 + (f["correctness"] != "not_checked")
        passed += (f["consistency"] == "ok") + (f["correctness"] == "ok")
    return {"checks_total": total, "checks_passed": passed,
            "status": "all_passed" if passed == total else "some_failed"}


def build_report(*, task, key_version, meta, validate, execute, fields) -> dict:
    fields = [_field(f) for f in fields]
    report = {
        "report_version": REPORT_VERSION,
        "grader_version": GRADER_VERSION,
        "env_lock_sha256": hashlib.sha256(ENV_LOCK.read_bytes()).hexdigest(),
        "task_id": task["task_id"],
        "contract_version": task["contract_version"],
        "variant_id": task["variant_id"],
        "key_version": key_version,
        "submission": {k: meta[k] for k in ("repo_id", "sha", "transport")},
        "stages": {"validate": {"status": validate.status, "errors": list(validate.errors)},
                   "execute": {"status": execute["status"], "runs": execute["runs"]}},
        "fields": fields,
        "summary": _summary(validate, execute, fields),
    }
    errs = sorted(e.json_path + ": " + e.validator for e in contracts.validator("grader-report").iter_errors(report))
    if errs:
        raise ValueError("отчёт не проходит схему grader-report: " + "; ".join(errs))
    dumps(report)  # NaN/inf -> ValueError
    return report


def dumps(report) -> bytes:
    return (json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("utf-8")


def student_view(report) -> dict:
    view = copy.deepcopy(report)
    for f in view["fields"]:
        f.pop("reference", None)
        tol = f.get("tolerance")
        if tol is not None and tol.get("kind") == "mc":
            tol.pop("value", None)
    return view


def write(report, out_dir) -> None:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.full.json").write_bytes(dumps(report))
    (out / "report.student.json").write_bytes(dumps(student_view(report)))
