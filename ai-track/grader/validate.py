"""Стадия 1: формат results.json (ошибка формата не путается с неверным ответом)."""
import json
from dataclasses import dataclass
from pathlib import Path

from . import GraderInputError, SUPPORTED_CONTRACT_VERSIONS, contracts

RESULTS = "results.json"


@dataclass(frozen=True)
class ValidateResult:
    status: str
    errors: tuple


def _bad_constant(name):
    raise ValueError(f"константа {name} запрещена")


def _result(errors):
    errs = tuple(sorted(set(errors)))
    return ValidateResult("invalid" if errs else "ok", errs)


def validate(submission_dir, task) -> ValidateResult:
    bad = sorted(e.json_path for e in contracts.validator("task").iter_errors(task))
    if bad:
        raise GraderInputError("task.json не проходит схему task")
    fields = {f["name"]: f for f in task["fields"]}
    for name, f in fields.items():
        if f["kind"] == "category":
            raise GraderInputError(
                f"поле {name}: kind=category не поддерживается в contract_version=1 (категории — в decisions)")

    path = Path(submission_dir) / RESULTS
    if not path.is_file():
        return _result([f"{RESULTS}: нет файла"])
    try:
        data = json.loads(path.read_text(encoding="utf-8"), parse_constant=_bad_constant)
    except (ValueError, UnicodeDecodeError) as exc:  # JSONDecodeError и UnicodeDecodeError — подклассы ValueError
        return _result([f"{RESULTS}: не JSON ({type(exc).__name__})"])

    errors = [f"{RESULTS}: {e.json_path}: {e.validator}" for e in contracts.validator("results").iter_errors(data)]
    if not isinstance(data, dict):
        return _result(errors)

    cv = data.get("contract_version")
    if isinstance(cv, int) and not isinstance(cv, bool):
        if cv not in SUPPORTED_CONTRACT_VERSIONS or cv != task["contract_version"]:
            errors.append(f"{RESULTS}: contract_version: unsupported")
    for key in ("task_id", "variant_id"):
        if key in data and data[key] != task[key]:
            errors.append(f"{RESULTS}: {key}: не совпадает с задачей")

    values = data.get("values")
    if isinstance(values, dict):
        for name in fields:
            if name not in values:
                errors.append(f"{RESULTS}: values: нет поля {name}")
        for name in values:
            if name not in fields:
                errors.append(f"{RESULTS}: values: лишнее поле {name}")
        for name, f in fields.items():
            v = values.get(name)
            if "mc" not in f or not isinstance(v, dict):
                continue
            reps = v.get("reps")
            ok = (isinstance(reps, int) and not isinstance(reps, bool) and "seed" in v
                  and reps == f["mc"]["reps"])
            if not ok:
                errors.append(f"{RESULTS}: values.{name}: reps ≠ mc.reps")
    return _result(errors)
