"""Конвейер грейдера. В AI-07 реализованы стадии 1 (validate) и 4 (report); execute — AI-08."""
import json
from pathlib import Path

from . import GraderInputError, contracts, report, validate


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


def grade(submission_dir, variant_dir, key_path, meta, cfg) -> dict:
    task = load_task(variant_dir)
    vres = validate.validate(submission_dir, task)
    if vres.status == "ok":
        raise NotImplementedError("execute — AI-08")
    key = load_key(key_path, task)
    return report.build_report(task=task, key_version=key["key_version"], meta=meta, validate=vres,
                               execute={"status": "skipped", "runs": 0}, fields=[])
