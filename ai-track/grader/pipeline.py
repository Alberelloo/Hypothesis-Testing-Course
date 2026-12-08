"""Конвейер грейдера: validate (AI-07) -> execute (AI-08) -> compare (AI-09) -> report (AI-07)."""
import json
from pathlib import Path

from . import GraderInputError, compare, config, contracts, execute, report, validate


def _load_json(path, what):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise GraderInputError(f"{what}: не читается ({type(exc).__name__})") from None


def load_task(variant_dir) -> dict:
    task = _load_json(Path(variant_dir) / "task.json", "task.json")
    if any(contracts.validator("task").iter_errors(task)):
        raise GraderInputError("task.json не проходит схему task")
    return task


def load_key(key_path, task) -> dict:
    key = _load_json(key_path, "ключ")
    if any(contracts.validator("variant-key").iter_errors(key)):
        raise GraderInputError("ключ не проходит схему variant-key")
    for name in ("task_id", "variant_id", "contract_version"):
        if key[name] != task[name]:
            raise GraderInputError(f"ключ: {name} не совпадает с задачей")
    return key


def check_key(task, key) -> None:
    errors = compare.check_key(task, key)
    if errors:
        raise GraderInputError("; ".join(errors))


def grade(submission_dir, variant_dir, key_path, meta, cfg) -> dict:
    task = load_task(variant_dir)
    vres = validate.validate(submission_dir, task)
    if vres.status == "ok":
        tol = config.tolerances(cfg)
        xres = execute.execute(submission_dir, variant_dir, tol.timeout_s)
        key = load_key(key_path, task)
        check_key(task, key)
        fields = []
        if xres.status == "ok":
            results = _load_json(Path(submission_dir) / validate.RESULTS, validate.RESULTS)
            fields = compare.compare_fields(task, results, xres.output, key, tol)
        return report.build_report(task=task, key_version=key["key_version"], meta=meta, validate=vres,
                                   execute={"status": xres.status, "runs": xres.runs}, fields=fields)
    key = load_key(key_path, task)
    check_key(task, key)
    return report.build_report(task=task, key_version=key["key_version"], meta=meta, validate=vres,
                               execute={"status": "skipped", "runs": 0}, fields=[])
