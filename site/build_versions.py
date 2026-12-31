"""Собрать две готовые версии курса из исходников Hypothesis-Testing-Course.

Выход:
  <out>/student/   публичная студенческая версия: README.md + lectures/
  <out>/teacher/   приватная версия преподавателя: README.md, lectures/, practices/ (student + teacher),
                   tickets/, voice/, assessment/

`student` и `teacher` — самодостаточные каталоги для публикации в соответствующие репозитории.
Никакие docs/, specs/, reports/, tests/, skills/, backlog, env/, site/ и practice-kit/ в них не попадают.

Практики пересобираются из исходников `practice-kit` командами `python -m practice_kit build`.
Лекции берутся из свежего `python -m practice_kit export`: его очищенные lectures/ и README-курс.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "site" / "version_export"
EXPORT_TEMPLATE = TEMPLATES / "student"

# `site` — не пакет; при загрузке модуля по пути (тесты) его каталога может
# не быть в sys.path. Импорты из site/ — единый источник managed-путей и схем.
_SITE_DIR = Path(__file__).resolve().parent
if str(_SITE_DIR) not in sys.path:
    sys.path.insert(0, str(_SITE_DIR))

import course_paths  # noqa: E402
import course_config  # noqa: E402
import registry as _registry  # noqa: E402
import student_readme  # noqa: E402
import students_list  # noqa: E402
import variants  # noqa: E402
import windows  # noqa: E402

# Полный состав solutions/<variant>/ (P1-02 §2.4): 11 файлов, включая
# переименования practice.ipynb → teacher-solution.ipynb и
# manifest.json → build-info.json. Общая константа для проверок и тестов.
SOLUTION_FILES = frozenset({
    "build-info.json",
    "numbers.json",
    "numbers.md",
    "report.md",
    "rubrics.md",
    "teacher-solution.ipynb",
    "data/visitors.csv",
    "data/users.csv",
    "data/orders.csv",
    "data/plan.json",
    "data/truth.json",
})


def _run(args: list[str], cwd: Path = ROOT) -> None:
    print("+", " ".join(args), flush=True)
    subprocess.run(args, cwd=str(cwd), check=True)


def _replace_dir(dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True)


def _practice_rows() -> list[dict]:
    cfg = tomllib.loads((ROOT / "practice-kit" / "export.toml").read_text(encoding="utf-8"))
    rows = cfg.get("practice", [])
    if not rows:
        raise SystemExit("practice-kit/export.toml: нет [[practice]]")
    return rows


def _reviewer(case: str, version: int) -> str:
    path = ROOT / "practice-kit" / "reviews" / f"{case}@{version}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    reviewer = data.get("reviewer")
    if not isinstance(reviewer, str) or not reviewer.strip():
        raise SystemExit(f"{path}: пустой reviewer")
    return reviewer


def _assemble_student(reader: Path, student: Path) -> None:
    _replace_dir(student)
    shutil.copytree(reader / "lectures", student / "lectures")
    shutil.copy2(EXPORT_TEMPLATE / "README.md", student / "README.md")
    shutil.copy2(TEMPLATES / "student" / "lectures_README.md", student / "lectures" / "README.md")


def _copy_practice(build: Path, dst: Path) -> None:
    if not (build / "student" / "practice.ipynb").is_file():
        raise SystemExit(f"нет студенческой сборки: {build}")
    _replace_dir(dst)
    shutil.copytree(build / "student", dst / "student")
    teacher = dst / "teacher"
    teacher.mkdir(parents=True)
    for item in build.iterdir():
        if item.name == "student":
            continue
        if item.is_dir():
            shutil.copytree(item, teacher / item.name)
        else:
            shutil.copy2(item, teacher / item.name)


def _assemble_teacher(reader: Path, builds: dict[str, Path], teacher: Path) -> None:
    _replace_dir(teacher)
    shutil.copytree(reader / "lectures", teacher / "lectures")
    shutil.copy2(TEMPLATES / "teacher" / "README.md", teacher / "README.md")
    shutil.copy2(TEMPLATES / "teacher" / "lectures_README.md", teacher / "lectures" / "README.md")

    practices = teacher / "practices"
    practices.mkdir()
    for row in _practice_rows():
        lesson = str(row["lesson"])  # П1 ... П7
        case = str(row["case"])
        version = int(row["version"])
        slug = "p" + lesson.removeprefix("П").lower()
        _copy_practice(builds[f"{case}@{version}"], practices / slug)

    # Только человекочитаемые роли/критерии/тексты; README'шки пилотного черновика сюда не входят.
    pipelines_src = ROOT / "docs" / "design" / "voice-defense" / "pipelines"
    voice_dst = teacher / "voice"
    for pipeline in sorted(pipelines_src.iterdir()):
        if not pipeline.is_dir():
            continue
        dst = voice_dst / "pipelines" / pipeline.name
        dst.mkdir(parents=True)
        for src in sorted(pipeline.glob("*.md")):
            if src.name == "README.md":
                continue
            shutil.copy2(src, dst / src.name)
    shutil.copy2(TEMPLATES / "teacher" / "voice" / "README.md", voice_dst / "README.md")

    for name in ("assessment", "tickets"):
        shutil.copytree(TEMPLATES / "teacher" / name, teacher / name)

    # Банк билетов /3 — в teacher/tickets/<slug>.toml: копия из сборки (та же, что в комплекте).
    for row in _practice_rows():
        lesson = str(row["lesson"])
        case = str(row["case"])
        version = int(row["version"])
        slug = "p" + lesson.removeprefix("П").lower()
        build = builds[f"{case}@{version}"]
        manifest = json.loads((build / "manifest.json").read_text(encoding="utf-8"))
        if manifest.get("skeleton", {}).get("schema") in ("practice-skeleton/3", "practice-skeleton/4"):
            shutil.copy2(build / "tickets.toml", teacher / "tickets" / f"{slug}.toml")


def _check_outputs(
    student: Path,
    teacher: Path,
    *,
    allow_personal: bool = False,
    allow_unknown: bool = False,
) -> None:
    """Проверить экспорт CI (и, при allow_personal=True, персональный слой).

    Обязательная часть — пути CI (README.md, lectures; teacher — ещё
    practices/tickets/voice/assessment); персональные пути TEACHER_TEACHER /
    STUDENT_TEACHER допустимы только при allow_personal=True и не обязательны.
    CI-экспорт персонального слоя не содержит (F3-I6).
    ``allow_unknown`` (только verify живых репозиториев): чужие верхние пути
    не ошибка — их отдельно печатает warning'ом `_check_personal` (F3-I3).
    """
    for p in (student, teacher):
        if not (p / "README.md").is_file() or not (p / "lectures").is_dir():
            raise SystemExit(f"{p}: неполный экспорт")
        if not list((p / "lectures").glob("[0-9][0-9].*")):
            raise SystemExit(f"{p}: нет лекций")

    required_student = set(course_paths.STUDENT_CI)
    allowed_student = set(required_student)
    if allow_personal:
        allowed_student |= set(course_paths.STUDENT_TEACHER)
    actual_student = {p.name for p in student.iterdir() if p.name != ".git"}
    missing_student = required_student - actual_student
    if missing_student:
        raise SystemExit(f"student: недостающие обязательные файлы: {sorted(missing_student)}")
    extra_student = actual_student - allowed_student
    if extra_student and not allow_unknown:
        # Персональный слой при allow_personal=False — тоже «лишний» (F3-I6).
        raise SystemExit(f"student: лишние файлы: {sorted(extra_student)}")

    required_teacher = set(course_paths.TEACHER_CI)
    allowed_teacher = set(required_teacher)
    if allow_personal:
        allowed_teacher |= set(course_paths.TEACHER_TEACHER)
    actual_teacher = {p.name for p in teacher.iterdir() if p.name != ".git"}
    missing_teacher = required_teacher - actual_teacher
    if missing_teacher:
        raise SystemExit(f"teacher: недостающие обязательные файлы: {sorted(missing_teacher)}")
    extra_teacher = actual_teacher - allowed_teacher
    if extra_teacher and not allow_unknown:
        raise SystemExit(f"teacher: лишние файлы: {sorted(extra_teacher)}")

    for name in ("p1", "p2", "p3", "p4", "p5", "p6", "p7"):
        base = teacher / "practices" / name
        if not (base / "student" / "practice.ipynb").is_file() or not (base / "teacher" / "practice.ipynb").is_file():
            raise SystemExit(f"{base}: нет student/teacher practice.ipynb")
        manifest = json.loads((base / "teacher" / "manifest.json").read_text(encoding="utf-8"))
        schema = manifest.get("skeleton", {}).get("schema")
        if schema == "practice-skeleton/3":
            _check_v3_practice(name, base, student, teacher)
        elif schema == "practice-skeleton/4":
            _check_v4_practice(name, base, student, teacher)

    for p in teacher.rglob("student"):
        if p.is_dir() and any(p.rglob("truth*")):
            raise SystemExit(f"{p}: student-версия содержит truth")
    for bad in ("docs", "specs", "reports", "tests", ".dsh", "dsh", "practice-kit", "practice_kit", "IMPROVEMENT-BACKLOG.md", "MIGRATION.md"):
        if (teacher / bad).exists() or (student / bad).exists():
            raise SystemExit(f"в экспорт попал технический путь: {bad}")


def _check_v3_practice(name: str, base: Path, student: Path, teacher: Path) -> None:
    """Предохранители /3: student без эталонов/рубрик; teacher — solution по числу case-открывателей; банк на месте."""
    sp = json.loads((base / "student" / "practice.ipynb").read_text(encoding="utf-8"))
    needles = ("Разбор эталона", "Рубрика шага", "РАБОТА ГРУППЫ", "Ответ группы", "Достигнут")
    for cell in sp["cells"]:
        md = cell.get("metadata") or {}
        practice = md.get("practice") or {}
        tags = md.get("tags") or []
        if practice.get("role") in ("solution", "check", "discussion") \
                or any(t in ("solution", "check", "discussion") for t in tags):
            raise SystemExit(f"{base}/student: ячейка с ролью/тегом эталона {cell.get('id')}")
        src = cell.get("source") or ""
        text = src if isinstance(src, str) else "".join(src)
        for needle in needles:
            if needle in text:
                raise SystemExit(f"{base}/student: в student-ноутбуке строка «{needle}»")

    tp = json.loads((base / "teacher" / "practice.ipynb").read_text(encoding="utf-8"))
    # Для распространения /3 на другие практики: не жёсткая пятёрка, а число case-открывателей.
    cases = sum(1 for cell in tp["cells"]
                if (cell.get("metadata", {}).get("practice", {}) or {}).get("kind") == "case")
    if cases < 1:
        raise SystemExit(f"{base}/teacher: нет ни одного case-открывателя")
    solutions = sum(1 for cell in tp["cells"]
                    if (cell.get("metadata", {}).get("practice", {}) or {}).get("role") == "solution"
                    or "solution" in (cell.get("metadata", {}).get("tags") or []))
    if solutions != cases:
        raise SystemExit(f"{base}/teacher: solution-ячеек {solutions}, а case-открывателей {cases}")
    stubs = sum(1 for cell in sp["cells"] if "placeholder" in (cell.get("metadata", {}).get("tags") or []))
    if stubs != 2 * cases:
        raise SystemExit(f"{base}/student: заглушек {stubs}, а нужно {2 * cases} (2 на case)")
    tfile = teacher / "tickets" / f"{name}.toml"
    if not tfile.is_file():
        raise SystemExit(f"{tfile}: нет банка билетов /3")
    bank = tomllib.loads(tfile.read_text(encoding="utf-8"))
    if not isinstance(bank.get("ticket"), list) or len(bank["ticket"]) != 30:
        raise SystemExit(f"{tfile}: записей {len(bank.get('ticket') or [])}, а нужно 30")
    for fname in ("tickets.md", "assessment.md"):
        if not (base / "teacher" / fname).is_file():
            raise SystemExit(f"{base}/teacher/{fname}: нет файла комплекта /3")


def _cell_src(cell: dict) -> str:
    src = cell.get("source") or ""
    return src if isinstance(src, str) else "".join(src)


def _check_v4_practice(name: str, base: Path, student: Path, teacher: Path) -> None:
    """Предохранители /4 (ADR 0058): минимальный студент — 8 ячеек без кода и процесса.

    Teacher: открыватели [0..3] побайтно равны студенту. Формат P1-07 «аналитик в ноутбуке» (case-открывателей
    нет): шаги — ``metadata.practice.id``, внутри шага discussion + solution с ``part = 1..n``, role=check в
    тетрадь не попадает (проверки — на сборке, ``manifest.checks``). Исторический /4 с case-открывателями:
    solution-ячеек столько же, сколько case-открывателей. Банк билетов 30 записей; tickets.md и
    assessment.md на месте.
    """
    import re

    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from practice_kit import schema as S

    sp = json.loads((base / "student" / "practice.ipynb").read_text(encoding="utf-8"))
    cells = sp.get("cells", [])
    if len(cells) != 8:
        raise SystemExit(f"{base}/student: в /4 студенте ячеек {len(cells)}, а нужно ровно 8")
    for i, kind in enumerate(S.STUDENT_KINDS_V4):
        cell = cells[i]
        practice = (cell.get("metadata") or {}).get("practice") or {}
        if cell.get("cell_type") != "markdown" or practice.get("kind") != kind or "role" in practice:
            raise SystemExit(f"{base}/student: ячейка {i} — не открыватель {kind} /4")
    title = cells[4]
    title_practice = (title.get("metadata") or {}).get("practice") or {}
    if (title.get("cell_type") != "markdown" or _cell_src(title) != S.SOLUTION_FIELD_TITLE + "\n"
            or title_practice.get("role") != "task" or title_practice.get("field") != "solution"
            or (title.get("metadata") or {}).get("tags") != ["placeholder"]):
        raise SystemExit(f"{base}/student: ячейка 4 — не заголовок поля решения «{S.SOLUTION_FIELD_TITLE}»")
    for i in range(5, 8):
        cell = cells[i]
        practice = (cell.get("metadata") or {}).get("practice") or {}
        if (cell.get("cell_type") != "code" or _cell_src(cell) != ""
                or practice.get("role") != "task" or practice.get("field") != "solution"
                or (cell.get("metadata") or {}).get("tags") != ["placeholder"]):
            raise SystemExit(f"{base}/student: ячейка {i} — не пустая code-заготовка поля решения /4")

    needles = ("Разбор эталона", "Рубрика шага", "РАБОТА ГРУППЫ", "Ответ группы", "Достигнут",
               "Устный билет", "Сдача и оценивание", "truth")
    for cell in cells:
        practice = (cell.get("metadata") or {}).get("practice") or {}
        tags = (cell.get("metadata") or {}).get("tags") or []
        if practice.get("role") in ("solution", "check", "discussion") \
                or any(t in ("solution", "check", "discussion") for t in tags):
            raise SystemExit(f"{base}/student: ячейка с ролью/тегом эталона {cell.get('id')}")
        text = _cell_src(cell)
        for needle in needles:
            if needle in text:
                raise SystemExit(f"{base}/student: в student-ноутбуке строка «{needle}»")
        low = text.lower()
        for marker in S.PROCESS_MARKERS_V4:
            if marker in low:
                raise SystemExit(f"{base}/student: в student-ноутбуке маркер процесса «{marker}»")
        if re.search(S.STEP_STRUCTURE_RX_V4, text):
            raise SystemExit(f"{base}/student: в student-ноутбуке структура шагов")
        if cell.get("cell_type") == "markdown":
            stripped = re.sub(r"`[^`]*`", "", text)
            stripped = re.sub(r"\{\{[^{}]*\}\}", "", stripped)
            # P1-07: нумерация списка «1. … 4.» в CRIT — не число-утверждение
            stripped = re.sub(r"(?m)^\s*\d+[.)]\s+", "", stripped)
            if re.search(r"\d", stripped):
                raise SystemExit(f"{base}/student: в markdown-ячейке {cell.get('id')} цифра вне кода")

    tp = json.loads((base / "teacher" / "practice.ipynb").read_text(encoding="utf-8"))
    tcells = tp.get("cells", [])
    if len(tcells) < 4:
        raise SystemExit(f"{base}/teacher: в ноутбуке /4 меньше четырёх открывателей")
    for i in range(4):
        if _cell_src(tcells[i]) != _cell_src(cells[i]):
            raise SystemExit(f"{base}/teacher: ячейка {i} не совпадает с student[0..3] побайтно")
    cases = sum(1 for cell in tcells
                if ((cell.get("metadata") or {}).get("practice") or {}).get("kind") == "case")
    solutions = sum(1 for cell in tcells
                    if ((cell.get("metadata") or {}).get("practice") or {}).get("role") == "solution"
                    or "solution" in ((cell.get("metadata") or {}).get("tags") or []))
    if cases:
        # исторический контракт /4: по solution-ячейке на case-открыватель
        if solutions != cases:
            raise SystemExit(f"{base}/teacher: solution-ячеек {solutions}, а case-открывателей {cases}")
    else:
        # P1-07, «аналитик в ноутбуке»: case-открывателей нет; шаги — metadata.practice.id
        # (L1, A1, K1, K2, K3), внутри шага discussion → solution с part = 1..n; ячейки check
        # в тетрадь не попадают (проверки исполняются на сборке — manifest.checks).
        steps: list[str] = []
        by_step: dict[str, list[dict]] = {}
        for cell in tcells[4:]:
            practice = (cell.get("metadata") or {}).get("practice") or {}
            if practice.get("role") not in ("discussion", "solution"):
                continue
            step = str(practice.get("id") or "")
            if not step:
                raise SystemExit(f"{base}/teacher: ячейка {cell.get('id')} шага без practice.id")
            if step not in by_step:
                by_step[step] = []
                steps.append(step)
            by_step[step].append(cell)
        if solutions < 1 or not steps:
            raise SystemExit(f"{base}/teacher: нет ни одного solution-шага «аналитика в ноутбуке»")
        for step in steps:
            step_cells = by_step[step]
            roles = [((c.get("metadata") or {}).get("practice") or {}).get("role") for c in step_cells]
            if "discussion" not in roles:
                raise SystemExit(f"{base}/teacher: в шаге {step} нет discussion-ячейки")
            parts = [((c.get("metadata") or {}).get("practice") or {}).get("part")
                     for c in step_cells if ((c.get("metadata") or {}).get("practice") or {}).get("role") == "solution"]
            if parts != list(range(1, len(parts) + 1)):
                raise SystemExit(f"{base}/teacher: шаг {step} — части решения не 1..{len(parts)}: {parts}")
        if any(((c.get("metadata") or {}).get("practice") or {}).get("role") == "check" for c in tcells):
            raise SystemExit(f"{base}/teacher: role=check в тетради /4 (проверки — на сборке)")
    tfile = teacher / "tickets" / f"{name}.toml"
    if not tfile.is_file():
        raise SystemExit(f"{tfile}: нет банка билетов /4")
    bank = tomllib.loads(tfile.read_text(encoding="utf-8"))
    if not isinstance(bank.get("ticket"), list) or len(bank["ticket"]) != 30:
        raise SystemExit(f"{tfile}: записей {len(bank.get('ticket') or [])}, а нужно 30")
    for fname in ("tickets.md", "assessment.md"):
        if not (base / "teacher" / fname).is_file():
            raise SystemExit(f"{base}/teacher/{fname}: нет файла комплекта /4")


class PersonalReport(NamedTuple):
    """Результат `_check_personal`: не бросает исключений, копит строки."""

    problems: list[str]
    warnings: list[str]


_STUDENT_FOLDER_ALLOWED = frozenset({
    "practice.ipynb",
    "README.md",
    "data",
    "data/visitors.csv",
    "data/users.csv",
    "data/orders.csv",
    "data/plan.json",
})
_STUDENT_FOLDER_REQUIRED = frozenset({
    "practice.ipynb",
    "data",
    "data/visitors.csv",
    "data/users.csv",
    "data/orders.csv",
    "data/plan.json",
})
_STUDENT_FORBIDDEN_ROLES = ("solution", "check", "discussion")
_STUDENT_NEEDLES = ("Разбор эталона", "Рубрика шага", "РАБОТА ГРУППЫ", "Ответ группы", "Достигнут")
_STUDENT_DATA_FILES = ("visitors.csv", "users.csv", "orders.csv", "plan.json")


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    return _sha256_bytes(path.read_bytes())


def _git_bytes(repo: Path, *args: str) -> subprocess.CompletedProcess[bytes]:
    """git-вызов без EOL-преобразований рабочего дерева (P1-02 T3.4)."""
    return subprocess.run(
        ["git", "-C", str(repo), "-c", "core.autocrlf=false",
         "-c", "core.quotePath=false", *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def _split_z(data: bytes) -> list[str]:
    return [part.decode("utf-8", "surrogateescape") for part in data.split(b"\0") if part]


def _git_tracked(repo: Path, *args: str) -> list[str] | None:
    proc = _git_bytes(repo, "ls-files", "-z", *args)
    if proc.returncode != 0:
        return None
    return _split_z(proc.stdout)


def _git_blob(repo: Path, path: str) -> bytes | None:
    """Содержимое blob'а из HEAD (не из рабочего дерева — core.autocrlf)."""
    proc = _git_bytes(repo, "cat-file", "blob", f"HEAD:{path}")
    if proc.returncode != 0:
        return None
    return proc.stdout


def _check_personal(teacher_root: Path | str, student_root: Path | str | None = None) -> PersonalReport:
    """Проверки персонального слоя Teacher и (если дан) зеркала Student.

    Не бросает исключений: полный список problems/warnings строками
    «<путь>: <что>». Зеркало сравнивается по sha256 blob'ов HEAD, а не по
    рабочим файлам (Git for Windows с core.autocrlf=true их меняет).
    """
    try:
        return _check_personal_impl(
            Path(teacher_root),
            None if student_root is None else Path(student_root),
        )
    except Exception as exc:  # noqa: BLE001 — по контракту не бросает
        return PersonalReport(
            problems=[f"проверка персонального слоя прервана: {type(exc).__name__}: {exc}"],
            warnings=[],
        )


def _check_personal_impl(teacher: Path, student: Path | None) -> PersonalReport:
    report = PersonalReport(problems=[], warnings=[])
    problems = report.problems
    warnings = report.warnings

    if not teacher.is_dir():
        problems.append(f"{teacher}: нет каталога Teacher")
        return report

    top = {p.name for p in teacher.iterdir() if p.name != ".git"}
    for name in sorted(top - course_paths.TOP_ALLOWED_TEACHER):
        problems.append(f"не управляется: {name}")
    if not (top & course_paths.TEACHER_TEACHER):
        warnings.append("персонального слоя ещё нет — проверки персональных путей пропущены")
        return report

    cfg = None
    try:
        cfg = course_config.load(teacher / "course_config.toml")
    except course_config.ConfigError as exc:
        problems.append(f"course_config.toml: {exc}")

    rows: list[dict[str, str]] | None = None
    reg_path = teacher / "assignments.csv"
    if not reg_path.is_file():
        problems.append("assignments.csv: нет файла реестра")
    else:
        try:
            rows = _registry.read(reg_path)
        except _registry.RegistryError as exc:
            problems.append(f"assignments.csv: {exc}")
        except Exception as exc:  # noqa: BLE001
            problems.append(f"assignments.csv: не прочитан: {exc}")

    reg_by_ref: dict[str, list[dict[str, str]]] = {}
    registry_variants: set[str] = set()
    if rows is not None:
        seen: dict[tuple[str, str, str], int] = {}
        for number, row in enumerate(rows, start=2):
            ref = course_paths.student_ref(row.get("фио", ""))
            practice = (row.get("практика") or "").strip()
            attempt = (row.get("попытка") or "").strip()
            key = (ref, practice, attempt)
            if key in seen:
                problems.append(
                    f"assignments.csv: строка {number} — дубликат "
                    f"({row.get('фио', '')!r}, {practice!r}, {attempt!r}) со строкой {seen[key]}"
                )
            else:
                seen[key] = number
            if ref:
                reg_by_ref.setdefault(ref, []).append(row)
            variant = (row.get("вариант") or "").strip()
            if variant:
                registry_variants.add(variant)

    practice_display = next(iter(variants.PRACTICE_KEYS), "П1")
    attempts_by_ref: dict[str, dict[int, dict[str, str]]] = {}
    if rows is not None:
        for row in rows:
            if (row.get("практика") or "").strip() != practice_display:
                continue
            ref = course_paths.student_ref(row.get("фио", ""))
            raw_attempt = (row.get("попытка") or "").strip()
            try:
                attempt = int(raw_attempt)
            except ValueError:
                problems.append(
                    f"assignments.csv: у «{(row.get('фио') or '').strip()}» "
                    f"попытка не число: {raw_attempt!r}"
                )
                continue
            attempts_by_ref.setdefault(ref, {})[attempt] = row
    latest_by_ref = {
        ref: attempts[max(attempts)]
        for ref, attempts in attempts_by_ref.items() if attempts
    }

    # --- students/<ФИО>/ -----------------------------------------------------
    students_dir = teacher / "students"
    folder_by_ref: dict[str, Path] = {}
    folder_names: set[str] = set()
    if students_dir.is_dir():
        for entry in sorted(students_dir.iterdir(), key=lambda p: p.name):
            if entry.is_dir():
                folder_names.add(entry.name)
                folder_by_ref.setdefault(course_paths.student_ref(entry.name), entry)
            else:
                rel = f"students/{entry.name}"
                if course_paths.is_teacher_only_path(rel):
                    problems.append(f"{rel}: teacher-only путь (утечка)")
                else:
                    problems.append(f"{rel}: лишний путь в students/")
    elif students_dir.exists():
        problems.append("students: не каталог")

    canonical = teacher / "practices" / "p1" / "student" / "practice.ipynb"
    canonical_sha = _sha256_file(canonical) if canonical.is_file() else None
    if canonical_sha is None:
        warnings.append(
            "practices/p1/student/practice.ipynb: нет канонического student-ноутбука — "
            "sha256 студентов не сравнен"
        )

    for name in sorted(folder_names):
        folder = students_dir / name
        actual = {p.relative_to(folder).as_posix() for p in folder.rglob("*")}
        for rel in sorted(_STUDENT_FOLDER_REQUIRED - actual):
            problems.append(f"students/{name}/{rel}: отсутствует")
        for rel in sorted(actual - _STUDENT_FOLDER_ALLOWED):
            full_rel = f"students/{name}/{rel}"
            if course_paths.is_teacher_only_path(full_rel):
                problems.append(f"{full_rel}: teacher-only путь (утечка)")
            else:
                problems.append(f"{full_rel}: лишний путь")
        if (folder / "data").exists() and not (folder / "data").is_dir():
            problems.append(f"students/{name}/data: не каталог")
        for fname in ("practice.ipynb", "README.md"):
            path = folder / fname
            if path.exists() and not path.is_file():
                problems.append(f"students/{name}/{fname}: не файл")

        nb_path = folder / "practice.ipynb"
        if nb_path.is_file():
            sha = _sha256_file(nb_path)
            if canonical_sha is not None and sha != canonical_sha:
                problems.append(
                    f"students/{name}/practice.ipynb: sha256 не совпадает с "
                    "practices/p1/student/practice.ipynb"
                )
            try:
                nb = json.loads(nb_path.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                problems.append(f"students/{name}/practice.ipynb: не JSON: {exc}")
            else:
                cells = nb.get("cells") if isinstance(nb, dict) else None
                if not isinstance(cells, list):
                    problems.append(f"students/{name}/practice.ipynb: нет списка cells")
                else:
                    for index, cell in enumerate(cells):
                        if not isinstance(cell, dict):
                            continue
                        md = cell.get("metadata")
                        md = md if isinstance(md, dict) else {}
                        practice_md = md.get("practice")
                        practice_md = practice_md if isinstance(practice_md, dict) else {}
                        tags = md.get("tags")
                        tags = tags if isinstance(tags, list) else []
                        if practice_md.get("role") in _STUDENT_FORBIDDEN_ROLES or any(
                            tag in _STUDENT_FORBIDDEN_ROLES for tag in tags
                        ):
                            problems.append(
                                f"students/{name}/practice.ipynb: ячейка "
                                f"{cell.get('id', index)} с ролью/тегом эталона"
                            )
                        source = cell.get("source") or ""
                        if isinstance(source, str):
                            text = source
                        elif isinstance(source, list):
                            text = "".join(str(part) for part in source)
                        else:
                            text = ""
                        for needle in _STUDENT_NEEDLES:
                            if needle in text:
                                problems.append(
                                    f"students/{name}/practice.ipynb: в student-ноутбуке "
                                    f"строка «{needle}»"
                                )
                                break

    if rows is not None:
        for ref, folder in folder_by_ref.items():
            if ref not in reg_by_ref:
                problems.append(f"students/{folder.name}: нет строки реестра")
        reported: set[str] = set()
        for ref, items in reg_by_ref.items():
            if ref in folder_by_ref:
                continue
            name = (items[0].get("фио") or "").strip()
            if name in reported:
                continue
            reported.add(name)
            problems.append(f"assignments.csv: «{name}» — нет папки students/{name}")

    # --- solutions/<variant>/ ------------------------------------------------
    sol_root = teacher / "solutions"
    if sol_root.is_dir():
        for entry in sorted(sol_root.iterdir(), key=lambda p: p.name):
            if not entry.is_dir():
                problems.append(f"solutions/{entry.name}: лишний путь (не каталог варианта)")
                continue
            name = entry.name
            actual = {p.relative_to(entry).as_posix() for p in entry.rglob("*")}
            missing = SOLUTION_FILES - actual
            if missing:
                problems.append(f"solutions/{name}: нет файлов: {', '.join(sorted(missing))}")
            for rel in sorted(actual - (SOLUTION_FILES | {"data"})):
                problems.append(f"solutions/{name}/{rel}: лишний путь")
            info = entry / "build-info.json"
            if info.is_file():
                try:
                    manifest = json.loads(info.read_text(encoding="utf-8"))
                except (OSError, ValueError) as exc:
                    problems.append(f"solutions/{name}/build-info.json: не JSON: {exc}")
                else:
                    if not isinstance(manifest, dict):
                        problems.append(f"solutions/{name}/build-info.json: не объект")
                    else:
                        seed = manifest.get("seed")
                        try:
                            expected_seed = variants.variant_seed(name)
                        except variants.VariantError as exc:
                            problems.append(f"solutions/{name}: {exc}")
                        else:
                            if isinstance(seed, bool) or seed != expected_seed:
                                problems.append(
                                    f"solutions/{name}/build-info.json: seed {seed!r} ≠ "
                                    f"{expected_seed} (seed из имени варианта)"
                                )
            if name not in registry_variants:
                warnings.append(
                    f"solutions/{name}: осиротевший — нет строки реестра с таким вариантом"
                )
    elif sol_root.exists():
        problems.append("solutions: не каталог")
    if rows is not None:
        for variant in sorted(registry_variants):
            if not (sol_root / variant).is_dir():
                warnings.append(
                    f"assignments.csv: вариант {variant} — нет solutions/{variant} (пересборка)"
                )

    # --- данные варианта: students/<ФИО>/data == solutions/<variant последней> ---
    if rows is not None:
        for ref, latest in latest_by_ref.items():
            variant = (latest.get("вариант") or "").strip()
            if not variant:
                continue
            folder = folder_by_ref.get(ref)
            if folder is None:
                continue
            for fname in _STUDENT_DATA_FILES:
                student_file = folder / "data" / fname
                solution_file = sol_root / variant / "data" / fname
                if not student_file.is_file() or not solution_file.is_file():
                    continue
                try:
                    same = student_file.read_bytes() == solution_file.read_bytes()
                except OSError as exc:
                    problems.append(f"students/{folder.name}/data/{fname}: не прочитан: {exc}")
                    continue
                if not same:
                    problems.append(
                        f"students/{folder.name}/data/{fname}: не совпадает с "
                        f"solutions/{variant}/data/{fname}"
                    )

    # --- students_list.csv ↔ реестр -----------------------------------------
    list_rows: list = []
    try:
        list_rows = students_list.read(teacher / "students_list.csv")
    except students_list.StudentListError as exc:
        problems.append(f"students_list.csv: {exc}")
    else:
        list_refs = {item.student_ref for item in list_rows}
        if rows is not None:
            for item in list_rows:
                if item.student_ref not in reg_by_ref:
                    warnings.append(f"students_list.csv: {item.name} — в реестре нет")
            reported = set()
            for ref in reg_by_ref:
                if ref in list_refs:
                    continue
                name = (reg_by_ref[ref][0].get("фио") or "").strip()
                if name in reported:
                    continue
                reported.add(name)
                warnings.append(f"в реестре есть, в списке нет: {name}")

    # --- F4-I8: попытки 1..N, README последней попытки ---------------------
    if rows is not None and cfg is not None and list_rows:
        try:
            practice_cfg = cfg.practice(practice_display)
        except course_config.ConfigError as exc:
            problems.append(f"course_config.toml: {exc}")
            practice_cfg = None
        if practice_cfg is not None:
            tz = cfg.zone()
            for item in list_rows:
                ref = item.student_ref
                attempts = attempts_by_ref.get(ref, {})
                if attempts:
                    numbers = sorted(attempts)
                    missing = sorted(set(range(1, max(numbers) + 1)) - set(numbers))
                    if missing:
                        problems.append(
                            "попытки "
                            + ", ".join(str(n) for n in numbers)
                            + ": пропуск "
                            + ", ".join(str(n) for n in missing)
                            + f" — {item.name}"
                        )
                latest = latest_by_ref.get(ref)
                if latest is None:
                    continue
                folder = folder_by_ref.get(ref)
                if folder is None:
                    continue  # «нет папки» уже problem выше
                published_ticket = bool((latest.get("опубликовано_билет") or "").strip())
                published_case = bool((latest.get("опубликовано_кейс") or "").strip())
                published = published_ticket or published_case
                readme = folder / "README.md"
                if published:
                    try:
                        expected = student_readme.render(
                            latest, practice=practice_cfg, tz=tz
                        )
                    except Exception as exc:  # noqa: BLE001
                        problems.append(
                            f"students/{folder.name}/README.md: рендер не удался: {exc}"
                        )
                    else:
                        if not readme.is_file():
                            if published_ticket and published_case:
                                what = "билет и кейс опубликованы"
                            elif published_ticket:
                                what = "билет опубликован"
                            else:
                                what = "кейс опубликован"
                            problems.append(
                                f"students/{folder.name}: README нет, хотя {what}"
                            )
                        elif readme.read_bytes() != expected.encode("utf-8"):
                            problems.append(f"README отличается от реестра: {item.name}")
                elif readme.exists():
                    problems.append(
                        f"students/{folder.name}: README есть, но ни один компонент "
                        "не опубликован"
                    )

    # --- зеркало Student ------------------------------------------------------
    if student is not None:
        if not student.is_dir():
            problems.append(f"{student}: нет каталога Student")
            return report
        s_top = {p.name for p in student.iterdir() if p.name != ".git"}
        for name in sorted(s_top - course_paths.TOP_ALLOWED_STUDENT):
            if course_paths.is_teacher_only_path(name):
                problems.append(f"Student: teacher-only путь: {name}")
            else:
                warnings.append(f"не управляется: {name}")

        s_all = _git_tracked(student)
        t_all = _git_tracked(teacher)
        if s_all is None or t_all is None:
            problems.append("Student/Teacher: git ls-files не удался — зеркало не проверено")
            return report
        for p in s_all:
            if course_paths.is_teacher_only_path(p):
                problems.append(f"Student: teacher-only путь: {p}")

        t_paths = [p for p in t_all if p.startswith("students/")]
        s_paths = [p for p in s_all if p.startswith("students/")]
        t_students = teacher / "students"
        t_folders = (
            sorted(p.name for p in t_students.iterdir() if p.is_dir())
            if t_students.is_dir() else []
        )
        s_folders: set[str] = set()
        for p in s_paths:
            rest = p[len("students/"):]
            if rest:
                s_folders.add(rest.split("/", 1)[0])

        for folder_name in t_folders:
            prefix = f"students/{folder_name}/"
            t_set = {p for p in t_paths if p.startswith(prefix)}
            s_set = {p for p in s_paths if p.startswith(prefix)}
            missing = sorted(t_set - s_set)
            extra = sorted(s_set - t_set)
            if missing:
                problems.append(f"students/{folder_name}: в Student нет: {', '.join(missing)}")
            if extra:
                problems.append(f"students/{folder_name}: в Student лишние: {', '.join(extra)}")
            for p in sorted(t_set & s_set):
                teacher_blob = _git_blob(teacher, p)
                student_blob = _git_blob(student, p)
                if teacher_blob is None or student_blob is None:
                    problems.append(f"{p}: blob HEAD недоступен")
                elif _sha256_bytes(teacher_blob) != _sha256_bytes(student_blob):
                    if p == f"students/{folder_name}/README.md":
                        problems.append(
                            f"README отличается от реестра: {folder_name}"
                        )
                    else:
                        problems.append(
                            f"{p}: зеркало — sha256 blob в Student не совпадает с Teacher"
                        )
        for folder_name in sorted(s_folders - set(t_folders)):
            problems.append(f"students/{folder_name}: лишняя папка в Student (нет в Teacher)")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, help="каталог для student/ и teacher/ (может не существовать)")
    parser.add_argument("--keep-work", action="store_true", help="оставить .work (reader-export, сборки) для отладки")
    args = parser.parse_args(argv)

    out = Path(args.out).resolve()
    _replace_dir(out)
    work = out / ".work"
    reader = work / "reader-export"
    work.mkdir(parents=True)

    _run([sys.executable, "-m", "practice_kit", "export", "--out", str(reader),
          "--work-root", str(work / "export-tmp")])

    builds: dict[str, Path] = {}
    for row in _practice_rows():
        case, version = str(row["case"]), int(row["version"])
        target = work / "builds" / f"{case}@{version}"
        _run([sys.executable, "-m", "practice_kit", "build", case, "--out", str(target),
              "--reviewer", _reviewer(case, version)])
        builds[f"{case}@{version}"] = target

    student = out / "student"
    teacher = out / "teacher"
    _assemble_student(reader, student)
    _assemble_teacher(reader, builds, teacher)
    _check_outputs(student, teacher)

    if not args.keep_work:
        shutil.rmtree(work)
    print(f"OK: student={student} teacher={teacher}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
