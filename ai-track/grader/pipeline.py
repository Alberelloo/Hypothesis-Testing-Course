"""Конвейер грейдера: validate (AI-07) -> execute (AI-08) -> compare (AI-09) -> report (AI-07)."""
import json
from pathlib import Path

from . import GraderInputError, contracts, execute, report, validate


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


def timeout_s(cfg):
    """Таймаут одного прогона execute из конфига (PPA-11, DL-15: на каждый из двух прогонов)."""
    try:
        sec = cfg["ppa_11"]
        value, unit = sec["value"], sec["unit"]
    except (KeyError, TypeError):
        raise GraderInputError("конфиг: нет ppa_11.value/ppa_11.unit") from None
    if unit != "s":
        raise GraderInputError("конфиг: ppa_11.unit должен быть \"s\"")
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not value > 0:
        raise GraderInputError("конфиг: ppa_11.value должен быть положительным числом")
    return value


def grade(submission_dir, variant_dir, key_path, meta, cfg) -> dict:
    task = load_task(variant_dir)
    vres = validate.validate(submission_dir, task)
    if vres.status == "ok":
        xres = execute.execute(submission_dir, variant_dir, timeout_s(cfg))
        key = load_key(key_path, task)
        if xres.status == "ok":
            raise NotImplementedError("compare — AI-09")
        return report.build_report(task=task, key_version=key["key_version"], meta=meta, validate=vres,
                                   execute={"status": xres.status, "runs": xres.runs}, fields=[])
    key = load_key(key_path, task)
    return report.build_report(task=task, key_version=key["key_version"], meta=meta, validate=vres,
                               execute={"status": "skipped", "runs": 0}, fields=[])
