"""AI-18: сборка `package.json` для P4 (implementation.md §4.5). Пакет лежит в local/ преподавателя, не в git.

Пути в пакете — относительные к каталогу сдачи. Без согласия студента пакет не строится (ручной путь, AI-17).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import jsonschema

from .config import ConfigError, PACKAGE_SCHEMA, validate_config

PACKAGE_VERSION = 1
DECISIONS = "decisions.md"
AGENT_TRANSCRIPT = "agent-dialog.md"


def _rel(base: Path, path) -> str:
    try:
        return Path(path).resolve().relative_to(base.resolve()).as_posix()
    except ValueError as exc:
        raise ValueError(f"{path}: файл вне каталога сдачи {base}") from exc


def package_errors(pkg) -> list[str]:
    schema = json.loads(Path(PACKAGE_SCHEMA).read_text(encoding="utf-8"))
    v = jsonschema.Draft202012Validator(schema)
    return sorted(f"{'/'.join(map(str, e.path)) or '<корень>'}: {e.message}" for e in v.iter_errors(pkg))


def build_package(submission_dir, *, task_id: str, submission_id: str, sha: str, report_student_path,
                  defense_transcript_path, duration_s: float, consent: dict, config: dict) -> dict:
    if not consent.get("given"):
        raise ValueError("нет согласия студента: пакет не строится, ручной путь (AI-17)")
    base = Path(submission_dir)
    cfg = validate_config(config)
    code = sorted(p.relative_to(base).as_posix() for p in (base / "src").rglob("*.py"))
    for name in (DECISIONS, AGENT_TRANSCRIPT):
        if not (base / name).is_file():
            raise ValueError(f"нет файла {name} в {base}")
    pkg = {
        "package_version": PACKAGE_VERSION,
        "task_id": task_id,
        "submission_id": submission_id,
        "sha": sha,
        "grader_report_sha256": hashlib.sha256(Path(report_student_path).read_bytes()).hexdigest(),
        "files": {"code": code, "decisions": DECISIONS, "agent_transcript": AGENT_TRANSCRIPT},
        "defense": {"transcript_path": _rel(base, defense_transcript_path), "duration_s": duration_s,
                    "sha_link": sha},
        "consent": dict(consent),
        "config": cfg,
    }
    errs = package_errors(pkg)
    if errs:
        raise ValueError("пакет не проходит p4-package: " + "; ".join(errs))
    return pkg


__all__ = ["build_package", "package_errors", "ConfigError"]
