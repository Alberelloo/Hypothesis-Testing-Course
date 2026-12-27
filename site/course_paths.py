"""Общие константы managed-путей и функции имён (P1-02 §2.2, §2.8, §2.10).

Один источник правды для двух писателей репозиториев курса: CI
(`site/publish_versions.py`) и скрипта преподавателя (`site/generate_and_publish.py`).
Множества путей верхнего уровня не пересекаются и покрывают allow-list каждого
репозитория (P-Inv 9, F1-I6).

Модуль — только stdlib, без I/O.
"""
from __future__ import annotations

import unicodedata

# --- Managed-пути верхнего уровня -------------------------------------------------
# CI кладёт общие материалы, скрипт преподавателя — персональный слой.
STUDENT_CI = {"README.md", "lectures"}
STUDENT_TEACHER = {"students"}
TEACHER_CI = {"README.md", "lectures", "practices", "tickets", "voice", "assessment"}
TEACHER_TEACHER = {
    "students_list.csv",
    "course_config.toml",
    "assignments.csv",
    "students",
    "solutions",
}
TOP_ALLOWED_STUDENT = STUDENT_CI | STUDENT_TEACHER
TOP_ALLOWED_TEACHER = TEACHER_CI | TEACHER_TEACHER

# --- Имена папок студента (P1-02 §2.4, §2.10) ------------------------------------
_FORBIDDEN_CHARS = frozenset('<>:"/\\|?*')
_WINDOWS_RESERVED = frozenset(
    {"CON", "PRN", "AUX", "NUL"}
    | {f"COM{i}" for i in range(1, 10)}
    | {f"LPT{i}" for i in range(1, 10)}
)
_NAME_MAX_LEN = 80

# --- Запретные (teacher-only) имена для проверки утечек (P1-02 §2.10) -------------
_TEACHER_ONLY_PREFIXES = ("tickets", "truth", "rubrics", "numbers")
_TEACHER_ONLY_DIRS = frozenset({"solutions", "check", "solution"})
_TEACHER_ONLY_FILES = frozenset({
    "students_list.csv",
    "course_config.toml",
    "report.md",
    "manifest.json",
    "build-info.json",
    "assessment.md",
})


def _normalize_student_ref(name: str) -> str:
    """NFKC → strip → схлопывание пробелов → нижний регистр → ё→е."""
    if not isinstance(name, str):
        raise TypeError("student_ref ожидает str")
    text = unicodedata.normalize("NFKC", name).strip()
    text = " ".join(text.split())
    return text.lower().replace("ё", "е")


def student_ref(name: str) -> str:
    """Нормализованное ФИО: ключ студента для реестра и HMAC (P1-02 §2.2).

    `"Иванов  Иван\\tИванович"` → `"иванов иван иванович"`; `"Ёлкина"` → `"елкина"`.
    """
    return _normalize_student_ref(name)


def validate_folder_name(name: str) -> None:
    """Проверить имя папки студента; при нарушении — `ValueError` с причиной.

    Длина 1–80, без `<>:"/\\|?*` и управляющих символов, без точки/пробела в конце,
    не зарезервировано Windows (`CON`, `PRN`, `AUX`, `NUL`, `COM1…9`, `LPT1…9`).
    """
    if not isinstance(name, str) or not name:
        raise ValueError("имя папки пустое")
    if len(name) > _NAME_MAX_LEN:
        raise ValueError(f"имя папки длиннее {_NAME_MAX_LEN} символов: {len(name)}")
    bad = sorted({ch for ch in name if ch in _FORBIDDEN_CHARS})
    if bad:
        raise ValueError("имя папки содержит запрещённые символы: " + " ".join(bad))
    if any(unicodedata.category(ch) == "Cc" for ch in name):
        raise ValueError("имя папки содержит управляющие символы")
    if name.endswith(".") or name.endswith(" "):
        raise ValueError("имя папки не может заканчиваться точкой или пробелом")
    stem = name.split(".", 1)[0].strip().upper()
    if stem in _WINDOWS_RESERVED:
        raise ValueError(f"имя папки зарезервировано Windows: {stem}")


def variant_id(practice: str, seed: int) -> str:
    """`variant_id = <practice>-<seed>` (для П1: `p1-5103`)."""
    return f"{practice}-{seed}"


_STUDENT_SLUG_MAX_LEN = 128


def student_slug(student_ref: str) -> str:
    """Слаг `student_ref` для `assignment_id`/`external_ref`: пробелы → `-`.

    Кириллица сохраняется; каждая серия пробелов даёт один дефис:
    `"иванов  иван иванович"` → `"иванов-иван-иванович"`. Длина ≤ 128
    (при допустимом имени папки ≤ 80 — выполняется с запасом).
    """
    text = _normalize_student_ref(student_ref)
    slug = "-".join(text.split())
    if len(slug) > _STUDENT_SLUG_MAX_LEN:
        raise ValueError(f"student_slug длиннее {_STUDENT_SLUG_MAX_LEN} символов: {len(slug)}")
    return slug


def assignment_id(course: str, practice: str, student_ref: str, attempt: int) -> str:
    """`assignment_id = <course>-<practice>-<student_ref>-<attempt>` (пример §2.2).

    `student_ref` проходит нормализацию и `student_slug` (пробелы → дефис):
    `aith2027-p1-иванов-иван-иванович-1`. Можно передать и слаг, и ФИО как в списке.
    """
    return f"{course}-{practice}-{student_slug(student_ref)}-{attempt}"


def is_teacher_only_path(path: str) -> bool:
    """True, если путь (относительно корня репозитория) — teacher-only по §2.10.

    Запрет по имени: `solutions/…`, корневой `assignments.csv`, `students_list.csv`,
    `course_config.toml`, имена `tickets*`, `truth*`, `rubrics*`, `numbers*`,
    `report.md`, `manifest.json`, `build-info.json`, `assessment.md` и каталоги
    `check`/`solution`. Учебный `data/assignments.csv` — не корневой, запретом не
    считается. `manifest.json` под `lectures/` — общий артефакт фигур лекций —
    не teacher-only; остальные запрещённые имена под `lectures/` запрещены.
    Регистр и разделитель пути (`/` или `\\`) не важны.
    """
    if not isinstance(path, str):
        raise TypeError("is_teacher_only_path ожидает str")
    norm = path.replace("\\", "/").strip()
    while norm.startswith("./"):
        norm = norm[2:]
    parts = [part for part in norm.split("/") if part not in ("", ".")]
    if not parts:
        return False
    low = [part.lower() for part in parts]
    if len(low) == 1 and low[0] == "assignments.csv":
        return True
    for name in low:
        if name in _TEACHER_ONLY_DIRS:
            return True
        if name == "manifest.json" and low[0] == "lectures":
            continue
        if name in _TEACHER_ONLY_FILES:
            return True
        if name.startswith(_TEACHER_ONLY_PREFIXES):
            return True
    return False
