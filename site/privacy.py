"""Проверки приватности персонального слоя (P1-02, фаза 6A).

Чистые функции без сети: T6A.2, T6A.5; F6A-I1, F6A-I2, F6A-I3, F6A-I5.
Модуль — библиотека: встраивание в ``verify --privacy`` и вызовы перед
``setup``/``generate``/``publish`` — волна 4.
"""
from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

_SITE_DIR = Path(__file__).resolve().parent
_added_site_path = str(_SITE_DIR) not in sys.path
if _added_site_path:
    sys.path.insert(0, str(_SITE_DIR))

from course_paths import (  # noqa: E402
    STUDENT_TEACHER,
    is_teacher_only_path,
    student_ref,
)

if _added_site_path:
    try:
        sys.path.remove(str(_SITE_DIR))
    except ValueError:
        pass

__all__ = [
    "Decision",
    "PrivacyReport",
    "check_repositories",
    "scan_student_tree",
    "scan_source",
    "verify_privacy",
    "teacher_only_leaks",
]

_TEACHER_MUST_BE_PRIVATE = (
    "репозиторий преподавателя должен быть приватным (сейчас: {visibility})"
)
_PUBLIC_STUDENT_REFUSAL = (
    "репозиторий студентов публичный; сделайте его приватным или установите "
    "allow_public_student_repo = true на тестовый период"
)
_STUDENT_VISIBILITY_UNDEFINED = "видимость репозитория студентов не определена"
_PUBLIC_WARNING = (
    "публично станут: ФИО ({student_count} человек), ссылки-токены, данные вариантов"
)

_WHITESPACE_RE = re.compile(r"\s+")

# Известные бинарные расширения: содержимое не сканируем (путь — сканируем).
# Дополнительно бинарность определяется NUL-байтом.
_BINARY_SUFFIXES = frozenset({
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".ico", ".tif", ".tiff",
    ".pdf", ".zip", ".gz", ".tgz", ".bz2", ".xz", ".7z", ".rar",
    ".exe", ".dll", ".so", ".dylib", ".pyc", ".pyo", ".class", ".jar",
    ".woff", ".woff2", ".ttf", ".otf", ".eot",
    ".mp3", ".mp4", ".mov", ".avi", ".mkv", ".wav", ".ogg",
    ".bin", ".dat", ".sqlite", ".db", ".parquet", ".pkl", ".pickle", ".npy", ".npz",
    ".xlsx", ".docx", ".pptx",
})


@dataclass
class Decision:
    """Решение ``check_repositories``: можно ли выполнять команду."""

    allowed: bool
    reason: str | None = None
    warning: str | None = None


@dataclass
class PrivacyReport:
    """Итог ``verify_privacy``: проблемы (красное) и предупреждения."""

    problems: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def check_repositories(
    teacher_visibility: str | None,
    student_visibility: str | None,
    *,
    allow_public_student_repo: bool,
    command: str,
    student_count: int,
) -> Decision:
    """Проверить видимости репозиториев для команды (T6A.2, F6A-I1..I3, P-Inv 10).

    Teacher не ``private`` (в т. ч. ``None``) → отказ для любой команды.
    Student ``internal`` трактуется как ``public``. Публичный Student без флага
    блокирует только ``publish`` (остальные команды пишут лишь в Teacher).
    С флагом — разрешено с предупреждением о том, что станет публичным.
    ``None`` для Student — как ``public`` без флага: ``publish`` не выполняем.
    """
    if teacher_visibility != "private":
        shown = teacher_visibility if teacher_visibility is not None else "не определена"
        return Decision(
            allowed=False,
            reason=_TEACHER_MUST_BE_PRIVATE.format(visibility=shown),
        )

    if student_visibility == "private":
        return Decision(allowed=True)

    is_public = student_visibility in ("public", "internal")
    if is_public:
        if allow_public_student_repo:
            return Decision(
                allowed=True,
                warning=_PUBLIC_WARNING.format(student_count=student_count),
            )
        if command == "publish":
            return Decision(allowed=False, reason=_PUBLIC_STUDENT_REFUSAL)
        return Decision(allowed=True)

    # None или нераспознанное значение: видимость не подтверждена.
    if command == "publish":
        return Decision(allowed=False, reason=_STUDENT_VISIBILITY_UNDEFINED)
    return Decision(allowed=True)


def _fold_name(text: str) -> str:
    """Свёртка для поиска ФИО: регистр, ё→е, серии пробелов (в т. ч. переводы строк) → один пробел."""
    return _WHITESPACE_RE.sub(" ", text.casefold().replace("ё", "е")).strip()


def _name_tokens(names: Iterable[str]) -> list[tuple[str, str]]:
    """(исходное имя, свёрнутая форма) без дублей по свёрнутой форме."""
    seen: set[str] = set()
    tokens: list[tuple[str, str]] = []
    for name in names:
        if not isinstance(name, str) or not name.strip():
            continue
        folded = _fold_name(name)
        if folded and folded not in seen:
            seen.add(folded)
            tokens.append((name.strip(), folded))
    return tokens


def _secret_tokens(tokens: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for token in tokens:
        if isinstance(token, str) and token and token not in seen:
            seen.add(token)
            result.append(token)
    return result


def _inside_own_folder(rel_path: str, token: str) -> bool:
    """True, если путь — внутри ``students/<папка этого же студента>/…``.

    Исключение адресное: в папке Иванова его имя нормально, но имя другого
    студента там — находка. Папка сравнивается по ``student_ref``.
    """
    parts = rel_path.replace("\\", "/").split("/")
    if len(parts) < 3 or parts[0] not in STUDENT_TEACHER:
        return False
    try:
        return student_ref(parts[1]) == student_ref(token)
    except (TypeError, ValueError):
        return False


def scan_student_tree(student_root: str | os.PathLike[str], names: Iterable[str]) -> list[str]:
    """Найти ФИО вне ``students/<ФИО>/…`` (T6A.5, P-Inv 3).

    Ищет отображаемые имена и ``student_ref`` в компонентах путей и в
    содержимом текстовых файлов (UTF-8, ошибки декодирования игнорируются).
    Бинарные файлы (известное бинарное расширение или NUL-байт) и служебный
    каталог ``.git`` пропускаются (путь бинарного файла всё равно проверяется).
    Возвращает описания ``«<путь>: что»``; путь — относительно ``student_root``,
    через ``/``. Своя папка студента для его собственного имени — не находка.
    """
    root = Path(student_root)
    tokens = _name_tokens(names)
    if not tokens or not root.is_dir():
        return []

    findings: list[str] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(name for name in dirnames if name != ".git")
        for filename in sorted(filenames):
            if filename == ".git":
                continue
            path = Path(dirpath) / filename
            rel = path.relative_to(root).as_posix()
            try:
                data = path.read_bytes()
            except OSError:
                continue
            text: str | None = None
            is_binary = (
                b"\x00" in data or path.suffix.lower() in _BINARY_SUFFIXES
            )
            if not is_binary:
                text = data.decode("utf-8", errors="ignore")
            folded_path = _fold_name(rel)
            folded_text = _fold_name(text) if text is not None else None
            for token, folded_token in tokens:
                if _inside_own_folder(rel, token):
                    continue
                if folded_token in folded_path:
                    findings.append(f"{rel}: ФИО «{token}» в пути")
                if folded_text is not None and folded_token in folded_text:
                    findings.append(f"{rel}: ФИО «{token}» в содержимом")
    return findings


def scan_source(
    tracked: Iterable[tuple[str, str | None]],
    names: Iterable[str],
    tokens: Iterable[str],
) -> list[str]:
    """Найти в Source (``git ls-files``: путь + содержимое или ``None``) ФИО/токены (F6A-I5).

    Находки: путь в ``.course-tools/``; ФИО или токен в пути/содержимом.
    ``content is None`` — бинарный/недоступный файл: проверяется только путь.
    Возвращает описания ``«<путь>: что»``.
    """
    name_tokens = _name_tokens(names)
    secret_tokens = _secret_tokens(tokens)
    findings: list[str] = []
    for path, content in tracked:
        rel = str(path).replace("\\", "/")
        parts = [part for part in rel.split("/") if part not in ("", ".")]
        if ".course-tools" in parts:
            findings.append(f"{rel}: служебный путь .course-tools/")
        folded_path = _fold_name(rel)
        for token, folded_token in name_tokens:
            if folded_token in folded_path:
                findings.append(f"{rel}: ФИО «{token}» в пути")
        for token in secret_tokens:
            if token in rel:
                findings.append(f"{rel}: токен в пути")
        if content is None:
            continue
        if isinstance(content, bytes):
            content = content.decode("utf-8", errors="ignore")
        elif not isinstance(content, str):
            continue
        folded_content = _fold_name(content)
        for token, folded_token in name_tokens:
            if folded_token in folded_content:
                findings.append(f"{rel}: ФИО «{token}» в содержимом")
        for token in secret_tokens:
            if token in content:
                findings.append(f"{rel}: токен в содержимом")
    return findings


def verify_privacy(
    teacher_visibility: str | None,
    student_visibility: str | None,
    *,
    allow_public_student_repo: bool,
    student_root: str | os.PathLike[str],
    student_names: Iterable[str],
    student_refs: Iterable[str],
) -> PrivacyReport:
    """Композиция ``check_repositories`` (команда ``verify``) и ``scan_student_tree``.

    Предупреждение — при публичном Student и ``allow_public_student_repo = True``
    (в т. ч. когда отказ по Teacher уже случился: сами публичные имена от этого
    не перестают быть публичными). ``scan_source`` не вызывается: у неё нет
    входа в этом контракте и она относится к Source, а не к Student-дереву.
    """
    names = list(student_names)
    refs = list(student_refs)
    report = PrivacyReport()

    decision = check_repositories(
        teacher_visibility,
        student_visibility,
        allow_public_student_repo=allow_public_student_repo,
        command="verify",
        student_count=len(names),
    )
    if not decision.allowed and decision.reason:
        report.problems.append(decision.reason)
    if decision.warning:
        report.warnings.append(decision.warning)
    elif allow_public_student_repo and student_visibility in ("public", "internal"):
        report.warnings.append(_PUBLIC_WARNING.format(student_count=len(names)))

    report.problems.extend(scan_student_tree(student_root, [*names, *refs]))
    return report


def teacher_only_leaks(paths: Iterable[str]) -> list[str]:
    """Пути Student-дерева, запрещённые по имени (обёртка над ``is_teacher_only_path``)."""
    return [path for path in paths if is_teacher_only_path(path)]
