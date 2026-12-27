"""Клоны Teacher/Student: clone, шаблоны, secret, коммит и push.

Только stdlib + ``git`` CLI. Коммиты создаются от имени
``Course tools <course-tools@users.noreply.github.com>``; имя преподавателя
из ``git config user.name`` попадает в тело коммита строкой
«Преподаватель: …». Фаза 3 (T3.4): fetch + pull --ff-only, push_with_retry
до 3 циклов, unpushed_commits; все git-вызовы без EOL-преобразований
(``-c core.autocrlf=false``). Кэш — ``.course-tools/teacher.json``.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import stat
import subprocess
from collections.abc import Callable, Sequence
from dataclasses import dataclass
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


def remove_tree(path: str | Path) -> None:
    """Удалить каталог, снимая read-only с файлов (Windows: .git/objects)."""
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


def _git(repo_root: str | Path, *args: str) -> subprocess.CompletedProcess[str]:
    # Все git-вызовы без EOL-преобразований checkout (P1-02 T3.4): Git for
    # Windows с core.autocrlf=true иначе меняет байты при checkout.
    return _run(["git", "-C", str(repo_root), "-c", "core.autocrlf=false", *args])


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
    return clone_repo(url, dest, label="Teacher")


def clone_student(url: str, dest: str | Path) -> Path:
    """То же, что clone_teacher, для Student-клона (`.course-tools/work/student`)."""
    return clone_repo(url, dest, label="Student")


def clone_repo(url: str, dest: str | Path, *, label: str = "репозиторий") -> Path:
    """``git clone --depth 1`` в ``dest``; существующий клон того же URL — использовать."""
    dest = Path(dest)
    if dest.exists():
        if not (dest / ".git").exists():
            raise TeacherRepoError(
                f"каталог {dest} уже существует и не является git-клоном {label} — "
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
    proc = _run([
        "git", "-c", "core.autocrlf=false", "clone", "--depth", "1", "--",
        str(url), str(dest),
    ])
    if proc.returncode != 0:
        remove_tree(dest)
        raise TeacherRepoError(f"не удалось клонировать {label} «{url}»: {_tail(proc)}")
    return dest


def origin_url(repo_root: str | Path) -> str:
    """URL origin клона (пустая строка, если не задан)."""
    proc = _git(repo_root, "config", "--get", "remote.origin.url")
    return proc.stdout.strip() if proc.returncode == 0 else ""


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
    repo_root: str | Path,
    message: str,
    body: str = "",
    *,
    pathspecs: Sequence[str] | None = None,
) -> str | None:
    """Закоммитить изменения Teacher-клона; нечего коммитить → ``None``.

    Без ``pathspecs``: проверка «есть ли изменения» — ``git status --porcelain
    -z``, добавление ``git add -A``. С ``pathspecs``: ``git add -A -- <пути>``
    только своего managed-множества и решение о коммите по индексу
    (``git diff --cached --quiet``) — чужие пути не попадают в коммит.
    Автор и коммиттер — ``Course tools <course-tools@users.noreply.github.com>``.
    """
    root = Path(repo_root)
    if pathspecs is None:
        status = _git(root, "status", "--porcelain", "-z")
        if status.returncode != 0:
            raise TeacherRepoError(f"git status не удался в {root}: {_tail(status)}")
        if not status.stdout.strip("\x00\r\n\t "):
            return None
        added = _git(root, "add", "-A")
    else:
        existing = [name for name in pathspecs if (root / name).exists()]
        added = _git(root, "add", "-A", "--", *existing) if existing else None
    if added is not None and added.returncode != 0:
        raise TeacherRepoError(f"git add не удался в {root}: {_tail(added)}")
    if pathspecs is not None:
        staged = _git(root, "diff", "--cached", "--quiet")
        if staged.returncode == 0:
            return None
        if staged.returncode != 1:
            raise TeacherRepoError(
                f"git diff --cached --quiet не удался в {root}: {_tail(staged)}"
            )
    command = [
        "git",
        "-C",
        str(root),
        "-c",
        "core.autocrlf=false",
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


def fetch_ff_only(repo_root: str | Path, branch: str | None = None) -> bool:
    """``git fetch origin`` + ``git pull --ff-only``.

    Возвращает ``True``, если клон синхронизирован (или remote-ветки ещё нет);
    ``False`` — расхождение, которое fast-forward не разрешить (нужен свежий клон).
    Иные ошибки (сеть, грязное дерево) -> TeacherRepoError.
    """
    root = Path(repo_root)
    target = branch or default_branch(root)
    # Явный refspec: клон пустого репозитория (git clone без refspec) иначе
    # не создаёт refs/remotes/origin/* и `git fetch origin` обновляет только
    # FETCH_HEAD — unpushed_commits не увидел бы remote-ветку.
    fetch = _git(root, "fetch", "origin", "+refs/heads/*:refs/remotes/origin/*")
    if fetch.returncode != 0:
        raise TeacherRepoError(f"git fetch не удался в {root}: {_tail(fetch)}")
    probe = _git(
        root, "rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{target}"
    )
    if probe.returncode != 0:
        # Пустой (новый) репозиторий: remote-ветки ещё нет — тянуть нечего.
        return True
    pull = _git(root, "pull", "--ff-only", "origin", target)
    if pull.returncode == 0:
        return True
    text = ((pull.stdout or "") + "\n" + (pull.stderr or "")).lower()
    if "fast-forward" in text or "divergent branches" in text:
        return False
    raise TeacherRepoError(
        f"git pull --ff-only не удался в {root} (ветка {target}): {_tail(pull)}"
    )


def unpushed_commits(repo_root: str | Path, branch: str | None = None) -> int:
    """Сколько локальных коммитов HEAD опережают ``origin/<branch>``."""
    root = Path(repo_root)
    target = branch or default_branch(root)
    proc = _git(root, "rev-list", "--count", f"origin/{target}..HEAD")
    if proc.returncode == 0:
        try:
            return int(proc.stdout.strip() or "0")
        except ValueError:
            pass
    # Remote-tracking ветки может ещё не быть (пустой/новый клон) — вся история.
    alt = _git(root, "rev-list", "--count", "HEAD")
    if alt.returncode != 0:
        return 0
    try:
        return int(alt.stdout.strip() or "0")
    except ValueError:
        return 0


@dataclass
class PushRetryResult:
    """Итог `push_with_retry`; `cycles` доступен тестам (TC3-5)."""

    cycles: int
    pushed: bool
    head: str | None = None


def _clone_label(clone: Path) -> str:
    return {"teacher": "Teacher", "student": "Student"}.get(clone.name, clone.name or "репозиторий")


def ensure_clone(
    url: str,
    work_clone: str | Path,
    *,
    branch: str | None = None,
    fetch: bool = True,
) -> Path:
    """Клон на месте и синхронизирован с origin (иначе — свежий клон)."""
    clone = Path(work_clone)
    label = _clone_label(clone)
    if (clone / ".git").exists():
        origin = origin_url(clone)
        if origin and url and not _same_repo(origin, url):
            raise TeacherRepoError(
                f"каталог {clone} — клон другого репозитория ({origin}); "
                "укажите тот же URL или удалите его"
            )
        if fetch:
            target = branch or default_branch(clone)
            if not fetch_ff_only(clone, target):
                print(f"{label}: не fast-forward — свежий клон")
                remove_tree(clone)
                clone_repo(url, clone, label=label)
        return clone
    clone_repo(url, clone, label=label)
    return clone


def _is_non_fast_forward(text: str) -> bool:
    low = text.lower()
    return any(
        marker in low
        for marker in ("non-fast-forward", "fetch first", "rejected", "failed to push some refs")
    )


def push_with_retry(
    url: str,
    branch: str,
    work_clone: str | Path,
    mutate: Callable[[Path], str | None],
    *,
    max_cycles: int = 3,
    commit_pathspecs: Sequence[str] | None = None,
    commit_body: Callable[[Path], str] | str | None = None,
    before_push: Callable[[Path], None] | None = None,
) -> PushRetryResult:
    """Цикл «клон/синхронизация → mutate → коммит → push», до ``max_cycles``.

    ``mutate(clone)`` возвращает сообщение коммита (или ``None`` — без
    коммита). Коммит — только при изменениях в индексе; если изменений нет,
    но есть локальные коммиты впереди ``origin/<branch>`` (после сбоя push) —
    push всё равно делается. Non-fast-forward → следующий цикл (свежий клон),
    исчерпаны циклы → TeacherRepoError (main печатает rc 2).
    """
    clone = Path(work_clone)
    label = _clone_label(clone)
    last = ""
    for cycle in range(1, max_cycles + 1):
        ensure_clone(url, clone, branch=branch, fetch=True)
        message = mutate(clone)
        body = commit_body(clone) if callable(commit_body) else (commit_body or "")
        sha = (
            commit_if_changed(clone, message, body, pathspecs=commit_pathspecs)
            if message else None
        )
        ahead = unpushed_commits(clone, branch)
        if sha is None and ahead == 0:
            print(f"{label}: нет изменений — коммит не создан")
            return PushRetryResult(cycles=cycle, pushed=False)
        if before_push is not None:
            before_push(clone)
        pushed = _git(clone, "push", "origin", f"HEAD:refs/heads/{branch}")
        if pushed.returncode == 0:
            head = _git(clone, "rev-parse", "HEAD").stdout.strip()
            print(f"{label}: опубликовано (коммит {head[:10]})")
            return PushRetryResult(cycles=cycle, pushed=True, head=head)
        text = (pushed.stdout or "") + "\n" + (pushed.stderr or "")
        if _is_non_fast_forward(text):
            last = _tail(pushed)
            print(f"{label}: push отклонён, цикл {cycle}")
            continue
        raise TeacherRepoError(
            f"не удалось отправить изменения в {label} (ветка {branch}): {_tail(pushed)}"
        )
    raise TeacherRepoError(
        f"не удалось отправить изменения в {label}: push отклонён {max_cycles} раз ({last})"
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
