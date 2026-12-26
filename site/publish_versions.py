"""Опубликовать student/teacher экспорты в два репозитория курса.

Скрипт вызывается из GitHub Actions (или вручную) после `site/build_versions.py`.
Токен берётся из переменной окружения `VERSIONS_TOKEN` (github secret) и никогда не печатается.

Публикация — обычный commit поверх текущей ветки main целевого репозитория. Старые файлы,
которых нет в экспорте, удаляются; история не переписывается.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

STUDENT_REPO = "Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027"
TEACHER_REPO = "Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027-Teacher-version"
ROOT = Path(__file__).resolve().parents[1]


def _run(args: list[str], *, cwd: Path | None = None, secret: str | None = None) -> str:
    proc = subprocess.run(args, cwd=str(cwd) if cwd else None, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    out = proc.stdout or ""
    if secret:
        out = out.replace(secret, "***")
    if proc.returncode:
        print(out, file=sys.stderr)
        raise SystemExit(f"команда не удалась ({proc.returncode}): {args[0]} …")
    if out.strip():
        print(out.strip())
    return out


def _publish(repo: str, export: Path, branch: str, token: str, commit_message: str) -> None:
    if not (export / "README.md").is_file():
        raise SystemExit(f"{export}: нет README.md — это не экспорт")
    url = f"https://x-access-token:{token}@github.com/{repo}.git"
    with tempfile.TemporaryDirectory(prefix="publish-version-") as tmp:
        clone = Path(tmp) / "repo"
        _run(["git", "clone", "--depth", "1", "--branch", branch, url, str(clone)], secret=token)
        # Удаляем старое дерево целиком: публикуемый репозиторий = ровно содержимое экспорта.
        for child in clone.iterdir():
            if child.name == ".git":
                continue
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()
        shutil.copytree(export, clone, dirs_exist_ok=True)

        status = _run(["git", "-C", str(clone), "status", "--porcelain"])
        if not status.strip():
            print(f"{repo}: изменений нет — push не нужен")
            return

        _run(["git", "-C", str(clone), "add", "-A"])
        _run(["git", "-C", str(clone), "-c", "user.name=github-actions[bot]",
              "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com",
              "commit", "-m", commit_message])
        _run(["git", "-C", str(clone), "push", url, f"HEAD:{branch}"], secret=token)
        print(f"{repo}: опубликовано")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", required=True, help="каталог сборки: внутри student/ и teacher/")
    parser.add_argument("--token-env", default="VERSIONS_TOKEN")
    parser.add_argument("--branch", default="main")
    parser.add_argument("--source-commit", default=os.environ.get("GITHUB_SHA", ""))
    args = parser.parse_args(argv)

    token = os.environ.get(args.token_env, "")
    if not token:
        raise SystemExit(f"не задан секрет {args.token_env}")

    build = Path(args.build).resolve()
    student = build / "student"
    teacher = build / "teacher"
    for path in (student, teacher):
        if not path.is_dir():
            raise SystemExit(f"нет каталога сборки: {path}")

    commit = args.source_commit.strip()[:12] or "manual"
    message = f"Build versions from Hypothesis-Testing-Course {commit}"
    _publish(TEACHER_REPO, teacher, args.branch, token, message + " [teacher]")
    _publish(STUDENT_REPO, student, args.branch, token, message + " [student]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
