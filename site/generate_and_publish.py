"""Скрипт преподавателя: ``setup``, ``generate``, ``publish``, ``verify`` (P1-02).

Запуск из корня клона Source::

    python site/generate_and_publish.py setup --teacher-repo <url|путь>
    python site/generate_and_publish.py generate [--practice П1] [--dry-run]
    python site/generate_and_publish.py publish --component materials [--dry-run]
    python site/generate_and_publish.py verify [--offline]

Фаза 3: ``publish --component materials`` доводит ``generate`` и зеркалит
``students/<ФИО>/`` в Student; ``verify`` проверяет список/конфиг,
персональный слой и зеркало без записи. 6A: гейт видимости перед
``setup``/``generate``/``publish`` и ``verify --privacy`` (ФИО/токены/утечки).
``status`` — заглушка фазы 5A. Рабочие клоны лежат в ``.course-tools/work/teacher``
и ``.course-tools/work/student``, кэш — в ``.course-tools/teacher.json``;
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
from typing import NamedTuple
from zoneinfo import ZoneInfo

_SITE_DIR = Path(__file__).resolve().parent
if str(_SITE_DIR) not in sys.path:
    sys.path.insert(0, str(_SITE_DIR))

import build_versions
import course_config
import course_paths
import registry
import students_list
import teacher_repo
import variants

SOURCE_ROOT = Path(__file__).resolve().parents[1]
REVIEW_FILE = SOURCE_ROOT / "practice-kit" / "reviews" / "p1-clt-delta-ecom@1.json"
PRACTICE_DISPLAY = "П1"


def teacher_clone_path(root: Path) -> Path:
    return root / ".course-tools" / "work" / "teacher"


def student_clone_path(root: Path) -> Path:
    return root / ".course-tools" / "work" / "student"


def load_config_for_command(root: Path | str | None = None) -> course_config.CourseConfig:
    """Конфиг курса из клона Teacher (общий разбор для команд и гейта 6A)."""
    root_path = Path(root) if root is not None else SOURCE_ROOT
    config_path = teacher_clone_path(root_path) / "course_config.toml"
    if not config_path.is_file():
        raise course_config.ConfigError(
            "в клоне Teacher нет course_config.toml", "запустите setup"
        )
    return course_config.load(config_path)


def teacher_url(root: Path | str | None = None) -> str | None:
    """URL Teacher: origin существующего клона, иначе — кэш teacher.json."""
    root_path = Path(root) if root is not None else SOURCE_ROOT
    clone = teacher_clone_path(root_path)
    if (clone / ".git").exists():
        origin = teacher_repo.origin_url(clone)
        if origin:
            return origin
    cache = teacher_repo.read_cache(root_path / ".course-tools" / "teacher.json")
    if cache:
        value = cache.get("teacher_repo")
        if isinstance(value, str) and value.strip():
            return value
    return None


def student_url(config: course_config.CourseConfig) -> str:
    """URL Student из [repositories] student конфига Teacher."""
    return config.student_repo


class GateError(NamedTuple):
    """Отказ гейта видимости 6A: код возврата и человеческая строка."""

    rc: int
    message: str


def _gate(config, *, command, teacher_url=None, student_url=None, root=None):
    """Гейт видимости 6A (T6A.2, T6A.4, F6A-I1…I3, P-Inv 10).

    Возвращает ``None``, если команду можно выполнять (предупреждения уже
    напечатаны), либо ``GateError(rc=2, message=...)`` — отказ до клона и
    до любой записи.

    Teacher: локальный путь проверяется только предупреждением; GitHub —
    ``git_host.visibility`` (не ``private`` → отказ для любой команды).
    Student: локальный путь/``None`` трактуется как ``public``, ``internal``
    тоже ``public``; решение — ``privacy.check_repositories``.
    """
    import git_host
    import privacy

    tokens = (
        git_host.token_from_env("github"),
        git_host.token_from_env("gitlab"),
    )

    def refuse(message: object) -> GateError:
        return GateError(2, git_host.redact(str(message), *tokens))

    def warn(message: object) -> None:
        print(git_host.redact(f"warning: {message}", *tokens))

    if not teacher_url:
        return refuse("не удалось определить URL Teacher — запустите setup")

    try:
        t_host = git_host.detect(teacher_url)
        if t_host.kind == "local":
            warn("видимость локального репозитория Teacher не проверяется")
        else:
            token = tokens[0] if t_host.kind == "github" else tokens[1]
            try:
                teacher_vis = git_host.visibility(teacher_url, token=token)
            except git_host.HostError as exc:
                # Без токена GitHub отдаёт 404 и для приватного репозитория —
                # подсказываем про токен (T6A.4, 401-текст).
                if t_host.kind == "github" and not token and exc.code == "not_found":
                    return refuse("токен не задан или истёк: задайте COURSE_GITHUB_TOKEN")
                return refuse(exc.message)
            except NotImplementedError as exc:
                return refuse(exc)
            if teacher_vis != "private":
                decision = privacy.check_repositories(
                    teacher_vis,
                    "private",
                    allow_public_student_repo=True,
                    command=command,
                    student_count=0,
                )
                return refuse(
                    decision.reason
                    or f"репозиторий преподавателя должен быть приватным "
                    f"(сейчас: {teacher_vis})"
                )
    except git_host.HostError as exc:
        return refuse(exc.message)
    except NotImplementedError as exc:
        return refuse(exc)

    # generate пишет только Teacher (T6A.2): видимость Student не запрашиваем.
    if command == "generate":
        return None

    # setup проверяет только Teacher: конфига (и Student-репозитория) ещё нет.
    if config is None or not student_url:
        return None

    try:
        s_host = git_host.detect(student_url)
        if s_host.kind == "local":
            student_vis = "public"
        else:
            token = tokens[0] if s_host.kind == "github" else tokens[1]
            student_vis = git_host.visibility(student_url, token=token)
            if student_vis is None:
                student_vis = "public"
    except git_host.HostError as exc:
        return refuse(exc.message)
    except NotImplementedError as exc:
        return refuse(exc)

    student_count = 0
    if root is not None:
        try:
            student_count = len(
                students_list.read(
                    teacher_clone_path(Path(root)) / "students_list.csv"
                )
            )
        except students_list.StudentListError:
            student_count = 0

    allow_public = bool(getattr(config, "allow_public_student_repo", False))
    decision = privacy.check_repositories(
        "private",
        student_vis,
        allow_public_student_repo=allow_public,
        command=command,
        student_count=student_count,
    )
    if not decision.allowed:
        return refuse(
            decision.reason or "публикация в публичный репозиторий запрещена"
        )
    if decision.warning:
        warn(decision.warning)

    if command == "verify":
        publish_decision = privacy.check_repositories(
            "private",
            student_vis,
            allow_public_student_repo=allow_public,
            command="publish",
            student_count=student_count,
        )
        if not publish_decision.allowed and publish_decision.reason:
            print(
                git_host.redact(
                    f"warning: публикация недоступна: {publish_decision.reason}",
                    *tokens,
                )
            )
    return None


def _one_line(value: object) -> str:
    return " ".join(str(value or "").split())[:500]


def _source_head() -> str | None:
    """HEAD клона Source (для сравнения ``manifest.source.commit``)."""
    import subprocess

    try:
        proc = subprocess.run(
            ["git", "-C", str(SOURCE_ROOT), "-c", "core.autocrlf=false", "rev-parse", "HEAD"],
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

    # --- 6A (кодер D): гейт видимости перед записью ---
    gate = _gate(
        None, command="setup", teacher_url=url, student_url=None, root=root
    )
    if gate is not None:
        rc, message = gate
        print(message)
        return rc

    teacher_repo.clone_teacher(url, clone)
    branch = teacher_repo.default_branch(clone)

    def mutate(c: Path) -> str:
        teacher_repo.install_templates(c)
        config_path = c / "course_config.toml"
        cfg = course_config.load(config_path, require_secret=False)
        if not cfg.secret.strip():
            secret = secrets.token_hex(32)
            teacher_repo.set_secret(config_path, secret)
            del secret
        tz = ZoneInfo(cfg.timezone)
        now = datetime.now(tz)
        return f"Выдача П1: инициализация курса ({now.date().isoformat()})"

    teacher_repo.push_with_retry(
        url, branch, clone, mutate,
        commit_pathspecs=sorted(course_paths.TEACHER_TEACHER),
        commit_body=teacher_repo.teacher_line,
    )

    cfg_after = course_config.load(clone / "course_config.toml")
    tz = ZoneInfo(cfg_after.timezone)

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


def _generate_in_clone(
    clone: Path,
    root: Path,
    args: argparse.Namespace,
    builder,
    practice_display: str,
    practice_key: str,
) -> tuple[int, str]:
    """Один прогон generate в клоне Teacher; возвращает (rc, сообщение коммита)."""
    tools = root / ".course-tools"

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

        print(
            f"Итого: подготовлено {new_count}, уже было {already_count}, "
            f"сбоев {fail_count}."
        )
        _print_missing(
            rows, practice_display, {s.student_ref for s in students}
        )
        return (1 if fail_count else 0), message
    finally:
        if run_dir_ready:
            shutil.rmtree(run_dir, ignore_errors=True)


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

    clone = teacher_clone_path(root)
    if not (clone / ".git").exists():
        print("ошибка: нет клона Teacher — запустите setup", file=sys.stderr)
        return 2

    if getattr(args, "dry_run", False):
        students = students_list.read(clone / "students_list.csv")
        cfg = course_config.load(clone / "course_config.toml")
        cfg.practice(practice_display)
        rows = registry.read(clone / "assignments.csv")
        return _dry_run(students, cfg, rows, practice_display)

    cfg = load_config_for_command(root)
    cfg.practice(practice_display)
    url = teacher_url(root)
    if not url:
        print("ошибка: не удалось определить URL Teacher — запустите setup", file=sys.stderr)
        return 2
    branch = teacher_repo.default_branch(clone)

    # --- 6A (кодер D): гейт видимости перед записью ---
    gate = _gate(
        cfg, command="generate", teacher_url=url, student_url=None, root=root
    )
    if gate is not None:
        rc, message = gate
        print(message)
        return rc

    outcome = {"rc": 0}

    def mutate(c: Path) -> str:
        rc, message = _generate_in_clone(
            c, root, args, builder, practice_display, practice_key
        )
        outcome["rc"] = rc
        return message

    teacher_repo.push_with_retry(
        url, branch, clone, mutate,
        commit_pathspecs=sorted(course_paths.TEACHER_TEACHER),
        commit_body=teacher_repo.teacher_line,
    )
    return outcome["rc"]


def _print_report(report: build_versions.PersonalReport) -> None:
    for warning in report.warnings:
        print(f"warning: {warning}")
    for problem in report.problems:
        print(f"problem: {problem}")


def _tree_files(root: Path) -> dict[str, bytes]:
    return {
        p.relative_to(root).as_posix(): p.read_bytes()
        for p in root.rglob("*") if p.is_file()
    }


def _mirror_students(teacher_clone: Path, student_clone: Path) -> None:
    """Скопировать students/<ФИО>/ Teacher в Student побайтно (каждая папка целиком)."""
    src_root = teacher_clone / "students"
    dst_root = student_clone / "students"
    if not src_root.is_dir():
        return
    for src in sorted(src_root.iterdir(), key=lambda p: p.name):
        if not src.is_dir():
            continue
        dst = dst_root / src.name
        if dst.exists():
            teacher_repo.remove_tree(dst)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(src, dst)


def _publish_dry_run(root: Path, practice_display: str) -> int:
    """План публикации материалов без git/сети/записи (только чтение кэша)."""
    clone = teacher_clone_path(root)
    student_clone = student_clone_path(root)
    students_dir = clone / "students"
    try:
        names = [item.name for item in students_list.read(clone / "students_list.csv")]
    except students_list.StudentListError:
        names = []
    if not names:
        names = (
            sorted(p.name for p in students_dir.iterdir() if p.is_dir())
            if students_dir.is_dir() else []
        )
    planned = same = 0
    for name in names:
        src = students_dir / name
        dst = student_clone / "students" / name
        if src.is_dir() and dst.is_dir() and _tree_files(src) == _tree_files(dst):
            print(f"{name} → уже равно")
            same += 1
        else:
            print(f"{name} → будет скопировано")
            planned += 1
    print(
        f"Итого (dry-run): будет скопировано {planned}, уже равно {same}. "
        "Ничего не записано."
    )
    return 0


def cmd_publish(
    args: argparse.Namespace, root: Path, builder=variants.run_build
) -> int:
    """Фаза 3: `publish --component materials` — зеркало students/<ФИО>/ в Student."""
    component = getattr(args, "component", None)
    if component != "materials":
        print(f"компонент {component if component else 'не указан'} — фаза 4")
        return 2
    practice_display = args.practice or PRACTICE_DISPLAY
    if practice_display not in variants.PRACTICE_KEYS:
        print(
            f"ошибка: неизвестная практика «{practice_display}» — "
            "поддерживается только П1",
            file=sys.stderr,
        )
        return 2
    clone = teacher_clone_path(root)
    if not (clone / ".git").exists():
        print("ошибка: нет клона Teacher — запустите setup", file=sys.stderr)
        return 2
    if getattr(args, "dry_run", False):
        return _publish_dry_run(root, practice_display)

    # 1. Синхронизировать клон Teacher (fetch + ff-only; расхождение → свежий клон)
    url = teacher_url(root)
    if not url:
        print("ошибка: не удалось определить URL Teacher — запустите setup", file=sys.stderr)
        return 2

    # --- 6A (кодер D): гейт видимости Teacher до синхронизации клона ---
    gate = _gate(
        None, command="publish", teacher_url=url, student_url=None, root=root
    )
    if gate is not None:
        rc, message = gate
        print(message)
        return rc

    branch = teacher_repo.default_branch(clone)
    teacher_repo.ensure_clone(url, clone, branch=branch, fetch=True)
    students_list.read(clone / "students_list.csv")
    cfg = course_config.load(clone / "course_config.toml")
    cfg.practice(practice_display)

    # --- 6A (кодер D): гейт видимости Teacher + Student до любой записи
    # (F6A-I2: publish при публичном Student без флага не должен успеть
    # записать Teacher через generate; поэтому гейт — до cmd_generate) ---
    gate = _gate(
        cfg, command="publish", teacher_url=url,
        student_url=student_url(cfg), root=root,
    )
    if gate is not None:
        rc, message = gate
        print(message)
        return rc

    # 2. Довести generate (та же логика, функцией; коммит/push — через retry)
    rc = cmd_generate(args, root, builder)
    if rc != 0:
        return rc
    cfg = course_config.load(clone / "course_config.toml")

    # 4. Проверки персонального слоя Teacher ДО записи в Student (F3-I4)
    report = build_versions._check_personal(clone, None)
    _print_report(report)
    if report.problems:
        print("ошибка: персональный слой Teacher не прошёл проверки — Student не тронут")
        return 1

    # 5. Зеркало students/<ФИО>/ в Student через retry-push
    s_url = student_url(cfg)
    s_clone = student_clone_path(root)
    s_branch = "main"
    if (s_clone / ".git").exists():
        try:
            s_branch = teacher_repo.default_branch(s_clone)
        except teacher_repo.TeacherRepoError:
            s_branch = "main"

    def mutate_student(c: Path) -> str:
        _mirror_students(clone, c)
        now = datetime.now(ZoneInfo(cfg.timezone))
        return f"Выдача {practice_display}: материалы ({now.date().isoformat()})"

    teacher_repo.push_with_retry(
        s_url, s_branch, s_clone, mutate_student,
        commit_pathspecs=("students",),
    )

    # 6. Проверка зеркала после push (это уже проверка результата, не «до записи»)
    report2 = build_versions._check_personal(clone, s_clone)
    _print_report(report2)
    if report2.problems:
        print("ошибка: зеркало Student не прошло проверки")
        return 1

    count = sum(1 for p in (clone / "students").iterdir() if p.is_dir())
    print(f"материалы опубликованы: {count} студентов")
    return 0


def _git_tracked_paths(repo: Path) -> list[str] | None:
    """Отслеживаемые пути репозитория (``git ls-files -z``) или ``None``."""
    import subprocess

    try:
        proc = subprocess.run(
            [
                "git", "-C", str(repo), "-c", "core.autocrlf=false",
                "-c", "core.quotePath=false", "ls-files", "-z",
            ],
            capture_output=True,
        )
    except OSError:
        return None
    if proc.returncode != 0:
        return None
    text = proc.stdout.decode("utf-8", errors="replace")
    return [item for item in text.split("\0") if item]


def _source_entries(root: Path, paths: list[str]) -> list[tuple[str, bytes | None]]:
    """(путь, содержимое|None) для ``privacy.scan_source``: бинарные — без содержимого."""
    entries: list[tuple[str, bytes | None]] = []
    for rel in paths:
        try:
            data = (root / rel).read_bytes()
        except OSError:
            entries.append((rel, None))
            continue
        entries.append((rel, None if b"\0" in data else data))
    return entries


def _verify_privacy(args: argparse.Namespace, root: Path) -> int:
    """``verify --privacy`` (T6A.5, T6A.2): видимость, ФИО, токены, утечки.

    Ничего не пишет. С ``--offline`` — только локальные проверки, видимость
    не запрашивается (в отчёте warning). Teacher не ``private`` — отказ rc 2.
    """
    import git_host
    import privacy

    offline = bool(getattr(args, "offline", False))
    clone = teacher_clone_path(root)
    s_clone = student_clone_path(root)
    if not (clone / ".git").exists():
        print("ошибка: нет клона Teacher — запустите setup", file=sys.stderr)
        return 2

    problems: list[str] = []
    warnings: list[str] = []
    cfg = None
    rows: list[students_list.StudentRow] = []
    try:
        cfg = course_config.load(clone / "course_config.toml")
    except course_config.ConfigError as exc:
        problems.append(f"course_config.toml: {exc}")
    try:
        rows = students_list.read(clone / "students_list.csv")
    except students_list.StudentListError as exc:
        problems.append(f"students_list.csv: {exc}")

    names = [row.name for row in rows]
    refs = [row.student_ref for row in rows]

    if offline:
        warnings.append("видимость не проверена (--offline)")
    else:
        t_url = teacher_url(root)
        if not t_url and cfg is not None:
            t_url = cfg.teacher_repo
        if t_url:
            gate = _gate(
                cfg, command="verify", teacher_url=t_url,
                student_url=student_url(cfg) if cfg is not None else None,
                root=root,
            )
            if gate is not None:
                rc, message = gate
                print(message)
                return rc
        else:
            warnings.append(
                "не удалось определить URL Teacher — видимость не проверена"
            )

    if s_clone.is_dir():
        problems.extend(privacy.scan_student_tree(s_clone, [*names, *refs]))
        s_paths = _git_tracked_paths(s_clone)
        if s_paths is None:
            problems.append(
                "Student: git ls-files не удался — teacher-only пути не проверены"
            )
        else:
            t_paths = _git_tracked_paths(clone) or []
            t_lectures = {p for p in t_paths if p.startswith("lectures/")}
            for path in privacy.teacher_only_leaks(s_paths):
                # Легитимный общий CI-артефакт lectures/**/figures/manifest.json
                # (та же оговорка, что в build_versions._check_personal).
                if path.startswith("lectures/") and path in t_lectures:
                    continue
                problems.append(f"Student: teacher-only путь: {path}")
    else:
        problems.append("нет клона Student — проверка Student пропущена")

    tokens = [
        token for token in (
            git_host.token_from_env("github"),
            git_host.token_from_env("gitlab"),
        ) if token
    ]
    tracked = _git_tracked_paths(root)
    if tracked is None:
        warnings.append("Source не git-репозиторий — проверка Source пропущена")
    else:
        problems.extend(
            privacy.scan_source(
                _source_entries(root, tracked), [*names, *refs], tokens
            )
        )

    for item in warnings:
        print(f"warning: {item}")
    for item in problems:
        print(f"problem: {item}")
    print(f"problems: {len(problems)}, warnings: {len(warnings)}")
    return 0 if not problems else 1


def cmd_verify(args: argparse.Namespace, root: Path) -> int:
    """`verify` фазы 3: список/конфиг, персональный слой, зеркало, экспорт — без записи."""
    if getattr(args, "privacy", False):
        # --- 6A (кодер D): тело verify --privacy ---
        return _verify_privacy(args, root)
    offline = bool(getattr(args, "offline", False))
    clone = teacher_clone_path(root)
    s_clone = student_clone_path(root)
    if not (clone / ".git").exists():
        print("ошибка: нет клона Teacher — запустите setup", file=sys.stderr)
        return 2

    if not offline:
        url = teacher_url(root)
        if url:
            # --- 6A (кодер D): Teacher не private → отказ и для verify
            # (F6A-I1); проверка — до fetch/клона и до локальных проверок ---
            cfg_gate = None
            try:
                cfg_gate = course_config.load(clone / "course_config.toml")
            except course_config.ConfigError:
                cfg_gate = None
            gate = _gate(
                cfg_gate, command="verify", teacher_url=url,
                student_url=student_url(cfg_gate) if cfg_gate is not None else None,
                root=root,
            )
            if gate is not None:
                rc, message = gate
                print(message)
                return rc
            branch = teacher_repo.default_branch(clone)
            teacher_repo.ensure_clone(url, clone, branch=branch, fetch=True)

    problems: list[str] = []
    warnings: list[str] = []

    cfg = None
    try:
        cfg = course_config.load(clone / "course_config.toml")
    except course_config.ConfigError as exc:
        problems.append(f"course_config.toml: {exc}")
    try:
        students_list.read(clone / "students_list.csv")
    except students_list.StudentListError as exc:
        problems.append(f"students_list.csv: {exc}")

    if cfg is not None and not offline:
        s_url = cfg.student_repo
        if (s_clone / ".git").exists():
            try:
                s_branch = teacher_repo.default_branch(s_clone)
            except teacher_repo.TeacherRepoError:
                s_branch = "main"
            teacher_repo.ensure_clone(s_url, s_clone, branch=s_branch, fetch=True)
        else:
            teacher_repo.ensure_clone(s_url, s_clone, branch="main", fetch=True)

    student_for_check = s_clone if s_clone.is_dir() else None
    if student_for_check is None:
        problems.append(
            "нет клона Student — опубликуйте материалы (publish --component materials)"
        )

    report = build_versions._check_personal(clone, student_for_check)
    problems.extend(report.problems)
    warnings.extend(report.warnings)

    try:
        build_versions._check_outputs(
            s_clone, clone, allow_personal=True, allow_unknown=True
        )
    except SystemExit as exc:
        message = str(exc.code) if getattr(exc, "code", None) is not None else str(exc)
        problems.append(message or "экспорт не прошёл _check_outputs")
    except Exception as exc:  # noqa: BLE001
        problems.append(f"_check_outputs: {exc}")

    for item in warnings:
        print(f"warning: {item}")
    for item in problems:
        print(f"problem: {item}")
    print(f"problems: {len(problems)}, warnings: {len(warnings)}")
    return 0 if not problems else 1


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

    publish = sub.add_parser("publish", help="публикация (фаза 3: materials; фаза 4: компоненты)")
    publish.add_argument(
        "--component", choices=("ticket", "case", "all", "materials"), default=None
    )
    publish.add_argument("--practice", default=PRACTICE_DISPLAY)
    publish.add_argument("--student", default=None)
    publish.add_argument("--attempt", type=int, default=1)
    publish.add_argument("--dry-run", action="store_true")

    status = sub.add_parser("status", help="заглушка фазы 5A")
    status.add_argument("--practice", default=PRACTICE_DISPLAY)

    verify = sub.add_parser("verify", help="проверки без записи (фаза 3; --privacy — фаза 6A)")
    verify.add_argument("--privacy", action="store_true")
    verify.add_argument("--offline", action="store_true",
                        help="не ходить в сеть: работать с кэшем клонов")
    return parser


STUB_MESSAGES = {
    "status": "status: реализуется в фазе 5A",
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
        if args.command == "publish":
            return cmd_publish(args, root_path, builder)
        if args.command == "verify":
            return cmd_verify(args, root_path)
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
