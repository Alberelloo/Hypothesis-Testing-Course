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
import json
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "site" / "version_export"
EXPORT_TEMPLATE = TEMPLATES / "student"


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


def _check_outputs(student: Path, teacher: Path) -> None:
    for p in (student, teacher):
        if not (p / "README.md").is_file() or not (p / "lectures").is_dir():
            raise SystemExit(f"{p}: неполный экспорт")
        if not list((p / "lectures").glob("[0-9][0-9].*")):
            raise SystemExit(f"{p}: нет лекций")

    allowed_student = {"README.md", "lectures"}
    actual_student = {p.name for p in student.iterdir()}
    if actual_student != allowed_student:
        raise SystemExit(f"student: лишние/недостающие файлы: {sorted(actual_student ^ allowed_student)}")

    allowed_teacher = {"README.md", "lectures", "practices", "tickets", "voice", "assessment"}
    actual_teacher = {p.name for p in teacher.iterdir()}
    if actual_teacher != allowed_teacher:
        raise SystemExit(f"teacher: лишние/недостающие файлы: {sorted(actual_teacher ^ allowed_teacher)}")

    for name in ("p1", "p2", "p3", "p4", "p5", "p6", "p7"):
        base = teacher / "practices" / name
        if not (base / "student" / "practice.ipynb").is_file() or not (base / "teacher" / "practice.ipynb").is_file():
            raise SystemExit(f"{base}: нет student/teacher practice.ipynb")

    for p in teacher.rglob("student"):
        if p.is_dir() and any(p.rglob("truth*")):
            raise SystemExit(f"{p}: student-версия содержит truth")
    for bad in ("docs", "specs", "reports", "tests", ".dsh", "dsh", "practice-kit", "practice_kit", "IMPROVEMENT-BACKLOG.md", "MIGRATION.md"):
        if (teacher / bad).exists() or (student / bad).exists():
            raise SystemExit(f"в экспорт попал технический путь: {bad}")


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
