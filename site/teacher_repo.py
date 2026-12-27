"""Teacher-клон: clone, шаблоны, secret, коммит/пуш и кэш ``.course-tools/teacher.json``.

Только stdlib + ``git`` CLI. Коммиты создаются от имени
``Course tools <course-tools@users.noreply.github.com>``; имя преподавателя
из ``git config user.name`` попадает в тело коммита строкой
«Преподаватель: …». Retry-цикл push — фаза 3 (T3.4), здесь один push
с человеческой ошибкой.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

TEMPLATES_DIR = Path(__file__).resolve().parent / "teacher_setup"
TEMPLATE_NAMES = ("students_list.csv", "course_config.toml")
COMMIT_NAME = "Course tools"
COMMIT_EMAIL = "course-tools@users.noreply.github.com"


class TeacherRepoError(Exception):
    """Человеческая ошибка операций с Teacher-клоном."""


def _env() -> dict[str, str]:
    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"
    return env


def _tail(proc: subprocess.CompletedProcess[str]) -> str:
    text = (proc.stderr or "").strip() or (proc.stdout or "").strip()
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return lines[-1] if lines else f"код возврата {proc.returncode}"


def _run(command: list[str], cwd: str | Path | None = None) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            command,
            cwd=None if cwd is None else str(cwd),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=_env(),
        )
    except OSError as exc:
        raise TeacherRepoError(f"git недоступен: {exc}") from None


def _git(repo_root: str | Path, *args: str) -> subprocess.CompletedProcess[str]:
    return _run(["git", "-C", str(repo_root), *args])


def _same_repo(left: str, right: str) -> bool:
    a = (left or "").strip().rstrip("/")
    b = (right or "").strip().rstrip("/")
    if a == b:
        return True
    if a.startswith("file://"):
        a = a[len("file://"):]
    if b.startswith("file://"):
        b = b[len("file://"):]
    try:
        pa = Path(a).expanduser().resolve()
        pb = Path(b).expanduser().resolve()
    except OSError:
        return False
    return os.path.normcase(str(pa)) == os.path.normcase(str(pb))


def clone_teacher(url: str, dest: str | Path) -> Path:
    """``git clone --depth 1`` в ``dest``; существующий клон того же URL — использовать.

    Каталог с клоном другого репозитория (или не git-клон) → TeacherRepoError
    (rc 2): нельзя молча смешивать два Teacher.
    """
    dest = Path(dest)
    if dest.exists():
        if not (dest / ".git").exists():
            raise TeacherRepoError(
                f"каталог {dest} уже существует и не является git-клоном Teacher — "
                "удалите его или укажите --teacher-repo с тем же путём"
            )
        origin = _git(dest, "config", "--get", "remote.origin.url")
        origin_url = origin.stdout.strip()
        if origin.returncode != 0 or not _same_repo(origin_url, url):
            raise TeacherRepoError(
                f"каталог {dest} — клон другого репозитория ({origin_url or 'origin не задан'}); "
                f"укажите тот же --teacher-repo или удалите {dest}"
            )
        return dest

    dest.parent.mkdir(parents=True, exist_ok=True)
    proc = _run(["git", "clone", "--depth", "1", "--", str(url), str(dest)])
    if proc.returncode != 0:
        shutil.rmtree(dest, ignore_errors=True)
        raise TeacherRepoError(f"не удалось клонировать Teacher «{url}»: {_tail(proc)}")
    return dest


def install_templates(repo_root: str | Path) -> list[str]:
    """Положить недостающие шаблоны из ``site/teacher_setup/`` байт-в-байт.

    Существующие файлы преподавателя не перезаписываются. Возвращает имена
    скопированных файлов.
    """
    root = Path(repo_root)
    copied: list[str] = []
    for name in TEMPLATE_NAMES:
        src = TEMPLATES_DIR / name
        dst = root / name
        if not src.is_file():
            raise TeacherRepoError(f"нет шаблона {src} — повреждена установка курса")
        if not dst.exists():
            shutil.copyfile(src, dst)
            copied.append(name)
    return copied


_SECRET_LINE = re.compile(
    r'^(?P<prefix>\s*secret\s*=\s*)(?P<quote>["\'])(?P<value>.*?)(?P=quote)(?P<suffix>.*)$'
)


def set_secret(config_path: str | Path, secret: str) -> bool:
    """Точечно заменить ``secret = ""`` в секции ``[seeds]`` на ``"<secret>"``.

    Остальные байты файла (комментарии, окончания строк) не меняются.
    Возвращает ``True``, если значение было записано; ``False`` — если
    secret уже непустой. Пустой/некорректный secret или отсутствие строки — ошибка.
    """
    if not secret or '"' in secret or "\\" in secret or "\n" in secret or "\r" in secret:
        raise TeacherRepoError("secret должен быть непустой строкой без кавычек и переводов строк")
    path = Path(config_path)
    if not path.is_file():
        raise TeacherRepoError(f"не найден {path.name} в клоне Teacher")
    try:
        raw = path.read_bytes()
        text = raw.decode("utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise TeacherRepoError(f"не удалось прочитать {path.name}: {exc}") from None

    lines = text.splitlines(keepends=True)
    section: str | None = None
    found = False
    for index, line in enumerate(lines):
        body = line.rstrip("\r\n")
        ending = line[len(body):]
        stripped = body.strip()
        header = re.match(r"^\[\s*([^\[\]]+?)\s*\]", stripped)
        if header:
            section = header.group(1).strip()
            continue
        if section != "seeds":
            continue
        match = _SECRET_LINE.match(body)
        if not match:
            continue
        found = True
        if match.group("value") != "":
            return False
        new_body = match.group("prefix") + '"' + secret + '"' + match.group("suffix")
        lines[index] = new_body + ending
        path.write_bytes("".join(lines).encode("utf-8"))
        return True

    if not found:
        raise TeacherRepoError(
            'в секции [seeds] файла course_config.toml нет строки secret = "…"; '
            "восстановите файл по шаблону site/teacher_setup/course_config.toml"
        )
    return False


def commit_if_changed(
    repo_root: str | Path, message: str, body: str = ""
) -> str | None:
    """Закоммитить изменения Teacher-клона; нечего коммитить → ``None``.

    Проверка «есть ли изменения» — ``git status --porcelain -z``; добавление
    ``git add -A`` делается только внутри Teacher-клона. Автор и коммиттер —
    ``Course tools <course-tools@users.noreply.github.com>``.
    """
    root = Path(repo_root)
    status = _git(root, "status", "--porcelain", "-z")
    if status.returncode != 0:
        raise TeacherRepoError(f"git status не удался в {root}: {_tail(status)}")
    if not status.stdout.strip("\x00\r\n\t "):
        return None
    added = _git(root, "add", "-A")
    if added.returncode != 0:
        raise TeacherRepoError(f"git add не удался в {root}: {_tail(added)}")
    command = [
        "git",
        "-C",
        str(root),
        "-c",
        f"user.name={COMMIT_NAME}",
        "-c",
        f"user.email={COMMIT_EMAIL}",
        "commit",
        "-m",
        message,
    ]
    if body:
        command += ["-m", body]
    committed = _run(command)
    if committed.returncode != 0:
        raise TeacherRepoError(f"не удалось создать коммит в Teacher: {_tail(committed)}")
    head = _git(root, "rev-parse", "HEAD")
    if head.returncode != 0:
        raise TeacherRepoError(f"не удалось прочитать HEAD Teacher: {_tail(head)}")
    return head.stdout.strip()


def default_branch(repo_root: str | Path) -> str:
    """Ветка Teacher: ``refs/remotes/origin/HEAD``; у пустого клона — текущая."""
    root = Path(repo_root)
    origin_head = _git(root, "symbolic-ref", "--quiet", "refs/remotes/origin/HEAD")
    if origin_head.returncode == 0:
        full = origin_head.stdout.strip()
        prefix = "refs/remotes/origin/"
        if full.startswith(prefix) and full[len(prefix):]:
            return full[len(prefix):]
    current = _git(root, "symbolic-ref", "--quiet", "--short", "HEAD")
    if current.returncode == 0 and current.stdout.strip():
        return current.stdout.strip()
    raise TeacherRepoError(
        "не удалось определить ветку Teacher (нет origin/HEAD и текущей ветки)"
    )


def push(repo_root: str | Path, branch: str | None = None) -> None:
    """Один ``git push`` в origin (ветка по умолчанию — ``default_branch``)."""
    root = Path(repo_root)
    target = branch or default_branch(root)
    proc = _git(root, "push", "origin", f"HEAD:refs/heads/{target}")
    if proc.returncode != 0:
        raise TeacherRepoError(
            f"не удалось отправить изменения в Teacher (ветка {target}): {_tail(proc)}"
        )


def teacher_line(repo_root: str | Path) -> str:
    """Строка «Преподаватель: <git config user.name>» или ``""``, если имя не задано."""
    name = _git(repo_root, "config", "user.name")
    value = name.stdout.strip() if name.returncode == 0 else ""
    return f"Преподаватель: {value}" if value else ""


def read_cache(path: str | Path) -> dict[str, Any] | None:
    """Прочитать ``.course-tools/teacher.json``; нет/битый → ``None``."""
    file = Path(path)
    if not file.is_file():
        return None
    try:
        data = json.loads(file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def write_cache(path: str | Path, data: dict[str, Any]) -> None:
    """Записать ``.course-tools/teacher.json`` (UTF-8, без ASCII-экранирования)."""
    file = Path(path)
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
