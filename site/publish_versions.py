"""Опубликовать student/teacher экспорты CI в два репозитория курса.

Скрипт вызывается из GitHub Actions (или вручную) после `site/build_versions.py`.
Токен берётся из переменной окружения `VERSIONS_TOKEN` (github secret) и никогда не печатается.

Публикация — обычный commit поверх текущей ветки целевого репозитория. Скрипт
управляет только своими путями CI (`STUDENT_CI`/`TEACHER_CI` из
`site/course_paths.py`): удаляет и копирует только их, `git add` — только по ним.
Персональный слой второго писателя и неизвестные верхнеуровневые пути не
трогаются; неизвестные печатаются строкой «не управляется: <путь>». Решение о
коммите — по индексу (`git diff --cached --quiet`), а не по `git status`.
История не переписывается.
"""
from __future__ import annotations

import argparse
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# `site` — не пакет; при загрузке модуля по пути (тесты) его каталога может
# не быть в sys.path. Единый источник managed-путей — site/course_paths.py.
_SITE_DIR = Path(__file__).resolve().parent
if str(_SITE_DIR) not in sys.path:
    sys.path.insert(0, str(_SITE_DIR))

import course_paths  # noqa: E402

STUDENT_REPO = "Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027"
TEACHER_REPO = "Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027-Teacher-version"


def _remove_tree(path: str | Path) -> None:
    """Удалить каталог, снимая read-only (Windows: .git/objects после clone)."""
    root = Path(path)
    if not root.exists():
        return

    def _on_error(func, failed, _exc_info):
        try:
            os.chmod(failed, stat.S_IWRITE)
        except OSError:
            pass
        try:
            func(failed)
        except OSError:
            pass

    shutil.rmtree(root, onerror=_on_error)


def _run(
    args: list[str],
    *,
    cwd: Path | None = None,
    secret: str | None = None,
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(
        args,
        cwd=str(cwd) if cwd else None,
        text=True,
        encoding="utf-8",
        errors="replace",
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    out = proc.stdout or ""
    if secret:
        out = out.replace(secret, "***")
    proc.stdout = out
    if proc.returncode and check:
        if out.strip():
            print(out.strip(), file=sys.stderr)
        raise SystemExit(f"команда не удалась ({proc.returncode}): {args[0]} …")
    if out.strip():
        print(out.strip())
    return proc


def _is_local_repo(repo: str) -> bool:
    """URL локального git-репозитория (путь, абсолютный или существующий)."""
    text = str(repo).strip()
    if text.startswith("file://"):
        return True
    path = Path(text)
    try:
        return path.is_absolute() or path.exists()
    except OSError:
        return False


def _repo_url(repo: str, token: str) -> str:
    """URL для git: локальный путь — как есть, GitHub — с токеном (не в логах)."""
    if _is_local_repo(repo):
        return str(repo)
    if not token:
        raise SystemExit(
            "не задан секрет VERSIONS_TOKEN — нужен для GitHub-репозитория "
            "(или укажите локальный путь --student-repo/--teacher-repo)"
        )
    return f"https://x-access-token:{token}@github.com/{repo}.git"


def _clone(url: str, branch: str, clone: Path, token: str) -> None:
    """Shallow-клон; пустой bare (нет ветки branch) — клон без --branch."""
    args = [
        "git", "-c", "core.autocrlf=false", "clone", "--depth", "1",
        "--branch", branch, "--", url, str(clone),
    ]
    proc = _run(args, secret=token, check=False)
    if proc.returncode == 0:
        return
    _remove_tree(clone)
    fallback = ["git", "-c", "core.autocrlf=false", "clone", "--depth", "1", "--", url, str(clone)]
    again = _run(fallback, secret=token, check=False)
    if again.returncode != 0:
        raise SystemExit(
            f"не удалось клонировать репозиторий (ветка {branch}, код {again.returncode})"
        )


def _git(clone: Path, *args: str) -> list[str]:
    """Команда git в клоне с отключённым EOL-преобразованием checkout."""
    return ["git", "-C", str(clone), "-c", "core.autocrlf=false", *args]


def _publish(
    repo: str,
    export: Path,
    branch: str,
    token: str,
    commit_message: str,
    *,
    managed: frozenset[str],
    work_dir: Path,
) -> None:
    """Опубликовать управляемые пути экспорта, не трогая чужие.

    `repo` — URL GitHub (owner/name) или локальный путь; `managed` — множество
    путей верхнего уровня этого писателя (STUDENT_CI/TEACHER_CI).
    """
    export = Path(export)
    if not (export / "README.md").is_file():
        raise SystemExit(f"{export}: нет README.md — это не экспорт")
    url = _repo_url(repo, token)

    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    slot = "student" if set(managed) == set(course_paths.STUDENT_CI) else "teacher"
    clone = work_dir / slot
    if clone.exists():
        _remove_tree(clone)
    _clone(url, branch, clone, token)

    # Удаляем только свои managed-пути; персональный слой и неизвестные — не трогаем.
    for name in sorted(managed):
        target = clone / name
        if target.is_dir():
            shutil.rmtree(target)
        elif target.exists() or target.is_symlink():
            target.unlink()
    shutil.copytree(export, clone, dirs_exist_ok=True)

    allowed = (
        course_paths.TOP_ALLOWED_STUDENT
        if slot == "student"
        else course_paths.TOP_ALLOWED_TEACHER
    )
    for child in sorted(clone.iterdir(), key=lambda p: p.name):
        if child.name == ".git" or child.name in allowed:
            continue
        print(f"не управляется: {child.name}")

    pathspecs = [name for name in sorted(managed) if (clone / name).exists()]
    if pathspecs:
        _run(_git(clone, "add", "-A", "--", *pathspecs), secret=token)

    staged = subprocess.run(
        _git(clone, "diff", "--cached", "--quiet"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if staged.returncode == 0:
        print(f"{repo}: изменений нет — push не нужен")
        return
    if staged.returncode != 1:
        err = staged.stderr.decode("utf-8", "replace").strip()
        if err:
            print(err, file=sys.stderr)
        raise SystemExit("не удалось проверить индекс (git diff --cached --quiet)")

    _run(
        _git(
            clone,
            "-c", "user.name=github-actions[bot]",
            "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com",
            "commit", "-m", commit_message,
        ),
        secret=token,
    )
    _run(_git(clone, "push", url, f"HEAD:{branch}"), secret=token)
    print(f"{repo}: опубликовано")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", required=True, help="каталог сборки: внутри student/ и teacher/")
    parser.add_argument("--token-env", default="VERSIONS_TOKEN")
    parser.add_argument("--branch", default="main")
    parser.add_argument("--source-commit", default=os.environ.get("GITHUB_SHA", ""))
    parser.add_argument("--student-repo", default=STUDENT_REPO,
                        help="URL GitHub (owner/name) или локальный путь Student")
    parser.add_argument("--teacher-repo", default=TEACHER_REPO,
                        help="URL GitHub (owner/name) или локальный путь Teacher")
    parser.add_argument("--work-dir", default=None,
                        help="каталог клонов (по умолчанию временный)")
    args = parser.parse_args(argv)

    token = os.environ.get(args.token_env, "")

    build = Path(args.build).resolve()
    student = build / "student"
    teacher = build / "teacher"
    for path in (student, teacher):
        if not path.is_dir():
            raise SystemExit(f"нет каталога сборки: {path}")

    # Ошибку токена — до любого клона/записи.
    _repo_url(args.teacher_repo, token)
    _repo_url(args.student_repo, token)

    commit = args.source_commit.strip()[:12] or "manual"
    message = f"Build versions from Hypothesis-Testing-Course {commit}"

    created = args.work_dir is None
    if created:
        work_dir = Path(tempfile.mkdtemp(prefix="publish-versions-"))
    else:
        work_dir = Path(args.work_dir).resolve()
        work_dir.mkdir(parents=True, exist_ok=True)
    try:
        _publish(
            args.teacher_repo, teacher, args.branch, token, message + " [teacher]",
            managed=frozenset(course_paths.TEACHER_CI), work_dir=work_dir,
        )
        _publish(
            args.student_repo, student, args.branch, token, message + " [student]",
            managed=frozenset(course_paths.STUDENT_CI), work_dir=work_dir,
        )
    finally:
        if created:
            _remove_tree(work_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
