"""Скрипт преподавателя: ``setup`` и ``generate`` (P1-02, фаза 2).

Запуск из корня клона Source::

    python site/generate_and_publish.py setup --teacher-repo <url|путь>
    python site/generate_and_publish.py generate [--practice П1] [--dry-run]

``publish``/``status``/``verify`` — заглушки фазы 2 (код возврата 2,
текст «реализуется в фазе N»). Рабочий клон Teacher лежит в
``.course-tools/work/teacher``, кэш — в ``.course-tools/teacher.json``;
временные сборки — в ``.course-tools/work/builds`` (git-ignored).

Коды возврата: 0 — успех (в т. ч. «нет изменений»); 1 — есть строки
«сбой» (остальные обработаны, коммит сделан); 2 — неверные входы либо
ошибка git/сборки: одна человеческая строка в stderr, без traceback.
"""
from __future__ import annotations

import argparse
import json
import os
import secrets
import shutil
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import course_config
import course_paths
import registry
import students_list
import teacher_repo
import variants

SOURCE_ROOT = Path(__file__).resolve().parents[1]
REVIEW_FILE = SOURCE_ROOT / "practice-kit" / "reviews" / "p1-clt-delta-ecom@1.json"
PRACTICE_DISPLAY = "П1"


def _one_line(value: object) -> str:
    return " ".join(str(value or "").split())[:500]


def _source_head() -> str | None:
    """HEAD клона Source (для сравнения ``manifest.source.commit``)."""
    import subprocess

    try:
        proc = subprocess.run(
            ["git", "-C", str(SOURCE_ROOT), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except OSError:
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout.strip() or None


def _read_reviewer() -> str:
    try:
        data = json.loads(REVIEW_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise variants.VariantError(
            f"не удалось прочитать reviewer из {REVIEW_FILE.name}: {exc}"
        ) from None
    reviewer = data.get("reviewer") if isinstance(data, dict) else None
    if not isinstance(reviewer, str) or not reviewer.strip():
        raise variants.VariantError(
            f"в {REVIEW_FILE.name} не задано строковое поле reviewer"
        )
    return reviewer


def _load_manifest(path: Path) -> dict | None:
    """Прочитать build-info.json; нет/битый → ``None`` (тогда — пересборка)."""
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _print_missing(rows: list[dict], practice_display: str, list_refs: set[str]) -> None:
    """«в реестре есть, в списке нет: ФИО» — ничего не удаляем (N2, В-10)."""
    reported: set[str] = set()
    for row in rows:
        if (row.get("практика") or "").strip() != practice_display:
            continue
        ref = course_paths.student_ref(row.get("фио", ""))
        if ref in list_refs:
            continue
        name = (row.get("фио") or "").strip()
        if not name or name in reported:
            continue
        reported.add(name)
        print(f"в реестре есть, в списке нет: {name}")


def _restore_student_without_build(clone: Path, student: students_list.StudentRow, variant: str) -> bool:
    """``students/<ФИО>/`` по ``solutions/<variant>/`` без сборки (F2-I6).

    Ноутбук канонический и от seed не зависит: если у студента его нет,
    берём у любого другого студента Teacher. ``False`` — ноутбука нет нигде.
    """
    solution_dir = clone / "solutions" / variant
    student_dir = clone / "students" / student.name
    if variants.install_student_from_solution(solution_dir, student_dir, None):
        return True
    for other in sorted((clone / "students").glob("*/practice.ipynb")):
        if other.parent == student_dir:
            continue
        if variants.install_student_from_solution(solution_dir, student_dir, other):
            return True
    return False


def cmd_setup(args: argparse.Namespace, root: Path) -> int:
    tools = root / ".course-tools"
    clone = tools / "work" / "teacher"
    url = args.teacher_repo

    teacher_repo.clone_teacher(url, clone)
    teacher_repo.install_templates(clone)
    config_path = clone / "course_config.toml"
    cfg = course_config.load(config_path, require_secret=False)

    if not cfg.secret.strip():
        secret = secrets.token_hex(32)
        teacher_repo.set_secret(config_path, secret)
        # Перечитать: secret 64 hex и конфиг валиден как обычный.
        cfg = course_config.load(config_path)
        del secret

    tz = ZoneInfo(cfg.timezone)
    now = datetime.now(tz)
    message = f"Выдача П1: инициализация курса ({now.date().isoformat()})"
    sha = teacher_repo.commit_if_changed(clone, message, teacher_repo.teacher_line(clone))
    if sha is not None:
        teacher_repo.push(clone)
        print(f"коммит {sha[:10]} — изменения отправлены в Teacher")
    else:
        print("нет изменений — коммит не создан")

    teacher_repo.write_cache(
        tools / "teacher.json",
        {
            "teacher_repo": url,
            "setup_at": datetime.now(tz).isoformat(timespec="seconds"),
        },
    )
    print("заполните students_list.csv, проверьте course_config.toml")
    return 0


def _dry_run(
    students: list[students_list.StudentRow],
    cfg: course_config.CourseConfig,
    rows: list[dict],
    practice_display: str,
) -> int:
    new_count = already_count = 0
    for student in students:
        row = registry.find(rows, student.student_ref, practice_display, 1)
        variant = ((row or {}).get("вариант") or "").strip()
        ticket = ((row or {}).get("билет") or "").strip()
        if not ticket:
            ticket = variants.ticket_for(cfg.secret, student.student_ref, 1)
        if variant:
            already_count += 1
            print(f"{student.name} → {variant} → {ticket}")
        else:
            new_count += 1
            start = variants.seed_start(cfg.secret, student.student_ref, 1)
            print(f"{student.name} → новый вариант → {ticket}")
            print(f"    новая строка: {student.name}; старт seed {start}")
    list_refs = {s.student_ref for s in students}
    _print_missing(rows, practice_display, list_refs)
    print(
        f"Итого (dry-run): подготовлено {new_count}, уже было {already_count}, "
        "сбоев 0. Ничего не записано."
    )
    return 0


def cmd_generate(
    args: argparse.Namespace, root: Path, builder=variants.run_build
) -> int:
    practice_display = args.practice or PRACTICE_DISPLAY
    if practice_display not in variants.PRACTICE_KEYS:
        print(
            f"ошибка: неизвестная практика «{practice_display}» — "
            "поддерживается только П1",
            file=sys.stderr,
        )
        return 2
    practice_key = variants.PRACTICE_KEYS[practice_display]

    tools = root / ".course-tools"
    clone = tools / "work" / "teacher"
    if not (clone / ".git").exists():
        print("ошибка: нет клона Teacher — запустите setup", file=sys.stderr)
        return 2

    students = students_list.read(clone / "students_list.csv")
    cfg = course_config.load(clone / "course_config.toml")
    practice_cfg = cfg.practice(practice_display)
    tz = ZoneInfo(cfg.timezone)
    rows = registry.read(clone / "assignments.csv")
    solutions = clone / "solutions"
    students_root = clone / "students"
    # used_seeds = {5100} ∪ seed из solutions/*/build-info.json ∪ seed из
    # колонки «вариант» ВСЕХ строк реестра (реестр — источник правды, R2);
    # неверный variant_id в реестре → VariantError до любой записи (rc 2).
    used_seeds = variants.collect_used_seeds(solutions, rows)

    if args.dry_run:
        return _dry_run(students, cfg, rows, practice_display)

    reviewer = _read_reviewer()
    head = _source_head()
    now = datetime.now(tz)
    today = now.date().isoformat()
    created_iso = now.isoformat(timespec="seconds")
    builds_root = tools / "work" / "builds"
    run_dir = builds_root / (
        f"generate-{now.strftime('%Y%m%d-%H%M%S')}-{os.getpid()}"
    )
    run_dir_ready = False

    def run_path() -> Path:
        nonlocal run_dir_ready
        if not run_dir_ready:
            run_dir.mkdir(parents=True, exist_ok=True)
            run_dir_ready = True
        return run_dir

    new_count = already_count = fail_count = 0
    try:
        for ordinal, student in enumerate(students):
            ref = student.student_ref
            row = registry.find(rows, ref, practice_display, 1)
            existing_variant = ((row or {}).get("вариант") or "").strip()
            ticket = ((row or {}).get("билет") or "").strip()
            if not ticket:
                ticket = variants.ticket_for(cfg.secret, ref, 1)
            note = ((row or {}).get("примечание") or "").strip()

            variant = existing_variant
            failed_reason: str | None = None

            if existing_variant:
                seed = variants.variant_seed(existing_variant)
                manifest = _load_manifest(solutions / existing_variant / "build-info.json")
                if manifest is not None and manifest.get("seed") == seed:
                    # Использовать как есть; только предупреждение о смене кита.
                    source = manifest.get("source")
                    prev = source.get("commit") if isinstance(source, dict) else None
                    if prev and head and prev != head:
                        print(
                            f"кит изменился: {existing_variant} собран на {str(prev)[:12]}, "
                            f"сейчас {head[:12]}"
                        )
                    if not _restore_student_without_build(clone, student, existing_variant):
                        # Ноутбука нет ни у кого — добыть сборкой с тем же seed.
                        out_dir = run_path() / f"student-missing-{ordinal:03d}"
                        built = builder(practice_cfg.case_id, seed, out_dir, reviewer)
                        if not built.ok or (built.manifest or {}).get("seed") != seed:
                            failed_reason = _one_line(
                                built.reason or f"сборка вернула seed {(built.manifest or {}).get('seed')}"
                            )
                        else:
                            variants.install_student(out_dir, students_root / student.name)
                            shutil.rmtree(out_dir, ignore_errors=True)
                    if failed_reason is None:
                        already_count += 1
                else:
                    # Пересобрать с тем же seed (P-Inv 14: вариант не переприсваивается).
                    prev_commit = None
                    if isinstance(manifest, dict):
                        source = manifest.get("source")
                        prev_commit = source.get("commit") if isinstance(source, dict) else None
                    out_dir = run_path() / f"rebuild-{existing_variant}-{ordinal:03d}"
                    built = builder(practice_cfg.case_id, seed, out_dir, reviewer)
                    if not built.ok:
                        failed_reason = _one_line(built.reason or "сборка не удалась")
                    elif (built.manifest or {}).get("seed") != seed:
                        failed_reason = (
                            f"сборка вернула seed {(built.manifest or {}).get('seed')} "
                            f"вместо {seed}"
                        )
                    else:
                        if prev_commit and head and prev_commit != head:
                            note = "кит изменён при пересборке"
                            print(
                                f"кит изменился: {existing_variant} собран на "
                                f"{str(prev_commit)[:12]}, сейчас {head[:12]}"
                            )
                        # Перезапись разрешена только здесь: та же строка реестра
                        # уже владеет вариантом, пересборка с тем же seed.
                        variants.install_solution(
                            out_dir, solutions, existing_variant, overwrite=True
                        )
                        variants.install_student(out_dir, students_root / student.name)
                        shutil.rmtree(out_dir, ignore_errors=True)
                        already_count += 1
            else:
                result = variants.ensure_variant(
                    secret=cfg.secret,
                    student_ref=ref,
                    attempt=1,
                    max_start_tries=cfg.max_start_tries,
                    used_seeds=used_seeds,
                    case_id=practice_cfg.case_id,
                    work_dir=run_path() / f"student-{ordinal:03d}",
                    reviewer=reviewer,
                    builder=builder,
                )
                for line in result.log:
                    print(line)
                if result.seed is None:
                    failed_reason = result.reason or "не удалось подобрать вариант"
                else:
                    candidate = course_paths.variant_id(practice_key, result.seed)
                    try:
                        variants.install_solution(result.out_dir, solutions, candidate)
                    except variants.SolutionExistsError as exc:
                        # Чужой/частичный solutions/<variant>/ не трогаем (P-Inv 1):
                        # строка — «сбой», вариант в реестре не присваивается.
                        failed_reason = _one_line(str(exc))
                    else:
                        variant = candidate
                        variants.install_student(
                            result.out_dir, students_root / student.name
                        )
                        new_count += 1
                    shutil.rmtree(result.out_dir, ignore_errors=True)

            if failed_reason is not None:
                fail_count += 1
                note = "сбой: " + _one_line(failed_reason)
                print(f"{student.name} → {variant or '—'} → {ticket} (сбой: {_one_line(failed_reason)})")
            else:
                if note.startswith("сбой"):
                    note = ""
                print(f"{student.name} → {variant} → {ticket}")

            fields: dict[str, str] = {
                "вариант": variant,
                "билет": ticket,
                "примечание": note,
            }
            if row is None or not (row.get("создано") or "").strip():
                fields["создано"] = created_iso
            registry.upsert(rows, student.name, practice_display, 1, **fields)

        registry.write(clone / "assignments.csv", rows)
        message = (
            f"Выдача {practice_display}: подготовлено {new_count + already_count} "
            f"вариантов ({today})"
        )
        sha = teacher_repo.commit_if_changed(
            clone, message, teacher_repo.teacher_line(clone)
        )
        if sha is None:
            print("нет изменений — коммит не создан")
        else:
            teacher_repo.push(clone)
            print(f"коммит {sha[:10]} — изменения отправлены в Teacher")

        print(
            f"Итого: подготовлено {new_count}, уже было {already_count}, "
            f"сбоев {fail_count}."
        )
        _print_missing(
            rows, practice_display, {s.student_ref for s in students}
        )
        return 1 if fail_count else 0
    finally:
        if run_dir_ready:
            shutil.rmtree(run_dir, ignore_errors=True)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="generate_and_publish.py",
        description="Персональные варианты и выдача практик (P1-02).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    setup = sub.add_parser("setup", help="клон Teacher, шаблоны, secret")
    setup.add_argument("--teacher-repo", required=True, metavar="URL|ПУТЬ")

    generate = sub.add_parser("generate", help="варианты, реестр, students/ (фаза 2)")
    generate.add_argument("--practice", default=PRACTICE_DISPLAY)
    generate.add_argument("--dry-run", action="store_true")

    publish = sub.add_parser("publish", help="заглушка фазы 4")
    publish.add_argument(
        "--component", choices=("ticket", "case", "all", "materials"), default=None
    )
    publish.add_argument("--practice", default=PRACTICE_DISPLAY)
    publish.add_argument("--student", default=None)
    publish.add_argument("--attempt", type=int, default=1)
    publish.add_argument("--dry-run", action="store_true")

    status = sub.add_parser("status", help="заглушка фазы 5A")
    status.add_argument("--practice", default=PRACTICE_DISPLAY)

    verify = sub.add_parser("verify", help="заглушка фазы 3+6")
    verify.add_argument("--privacy", action="store_true")
    return parser


STUB_MESSAGES = {
    "publish": "publish: реализуется в фазе 4",
    "status": "status: реализуется в фазе 5A",
    "verify": "verify: реализуется в фазе 3+6",
}


def main(
    argv: list[str] | None = None,
    *,
    root: str | Path | None = None,
    builder=variants.run_build,
) -> int:
    args = build_parser().parse_args(argv)
    root_path = Path(root) if root is not None else SOURCE_ROOT
    try:
        if args.command == "setup":
            return cmd_setup(args, root_path)
        if args.command == "generate":
            return cmd_generate(args, root_path, builder)
        print(STUB_MESSAGES[args.command])
        return 2
    except (
        course_config.ConfigError,
        students_list.StudentListError,
        registry.RegistryError,
        teacher_repo.TeacherRepoError,
        variants.VariantError,
        OSError,
    ) as exc:
        print(f"ошибка: {_one_line(exc)}", file=sys.stderr)
        return 2
    except Exception as exc:  # noqa: BLE001 — наружу одна строка, без traceback
        print(f"ошибка: {_one_line(exc) or exc.__class__.__name__}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
