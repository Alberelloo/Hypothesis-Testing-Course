"""P1-02, фаза 3: публикация материалов, preserve CI, verify, зеркало, retry.

Быстрые тесты на локальных bare-репозиториях (без сети): F3-I1…F3-I6,
TC3-5, retry-дополнения R2, идемпотентность, --dry-run, core.autocrlf.
Фейковый сборщик и World — общие с test_P1_02_generate.py
(tests/p1_02_fake_builder.py).
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p1_02_fake_builder as FB  # noqa: E402

CP = FB.CP
GP = FB.GP
PV = FB.load_site_module("publish_versions")
BV = FB.load_site_module("build_versions")
TR = FB.TR

TEACHER_URL = "https://github.com/Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027-Teacher-version.git"
STUDENT_URL = "https://github.com/Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027.git"


# ---------------------------------------------------------------------------
# Фикстуры: минимальный CI-экспорт и мира локальных bare-репозиториев
# ---------------------------------------------------------------------------


def make_ci_export(base: Path) -> Path:
    """Минимальное CI-дерево по образцу `_fake_versions_tree` (без импорта теста).

    p1 — /3 с каноническим student-ноутбуком (тот же sha, что пишет FakeBuilder),
    p2–p7 — /2. Этого достаточно `_check_outputs`/`_check_v3_practice`.
    """
    base = Path(base)
    if base.exists():
        shutil.rmtree(base, ignore_errors=True)
    build = base / "build"
    student = build / "student"
    teacher = build / "teacher"
    for root in (student, teacher):
        root.mkdir(parents=True)
        (root / "README.md").write_text("CI README\n", encoding="utf-8")
        lecture = root / "lectures" / "01. Тест"
        lecture.mkdir(parents=True)
        (lecture / "lecture.ipynb").write_text("{}", encoding="utf-8")
    for name in ("practices", "tickets", "voice", "assessment"):
        (teacher / name).mkdir()
    for name in ("voice", "assessment"):
        (teacher / name / "README.md").write_text(f"{name}\n", encoding="utf-8")
    for number in range(1, 8):
        part = teacher / "practices" / f"p{number}"
        (part / "student").mkdir(parents=True)
        (part / "teacher").mkdir()
        if number == 1:
            (part / "student" / "practice.ipynb").write_bytes(FB._NB_BYTES)
            cells = (
                [{"cell_type": "markdown", "metadata": {"practice": {"kind": "case"}}, "source": "case"}]
                * 5
                + [{"cell_type": "markdown", "metadata": {"practice": {"role": "solution"}}, "source": "sol"}]
                * 5
            )
            (part / "teacher" / "practice.ipynb").write_text(
                json.dumps({"cells": cells}), encoding="utf-8"
            )
            (part / "teacher" / "manifest.json").write_text(
                json.dumps({"skeleton": {"schema": "practice-skeleton/3"}}), encoding="utf-8"
            )
            (part / "teacher" / "tickets.md").write_text("ok\n", encoding="utf-8")
            (part / "teacher" / "assessment.md").write_text("ok\n", encoding="utf-8")
            (teacher / "tickets" / "p1.toml").write_text(
                "schema = 'practice-tickets/2'\n" + "[[ticket]]\n" * 30, encoding="utf-8"
            )
        else:
            (part / "student" / "practice.ipynb").write_text('{"cells": []}', encoding="utf-8")
            (part / "teacher" / "practice.ipynb").write_text('{"cells": []}', encoding="utf-8")
            (part / "teacher" / "manifest.json").write_text(
                json.dumps({"skeleton": {"schema": "practice-skeleton/2"}}), encoding="utf-8"
            )
    return build


def _head(repo: Path) -> str:
    return FB._git(repo, "rev-parse", "HEAD").stdout.strip()


def _commit_count(repo: Path) -> int:
    return int(FB._git(repo, "rev-list", "--count", "HEAD").stdout.strip())


def _top_names(repo: Path) -> set[str]:
    out = FB._git(repo, "ls-tree", "-z", "--name-only", "HEAD").stdout
    return {name for name in out.split("\0") if name}


def _blob_paths(repo: Path, prefix: str) -> list[str]:
    out = FB._git(repo, "ls-tree", "-r", "-z", "--name-only", "HEAD", "--", prefix).stdout
    return [name for name in out.split("\0") if name]


def _blob_bytes(repo: Path, path: str) -> bytes:
    proc = subprocess.run(
        ["git", "-C", str(repo), "cat-file", "blob", f"HEAD:{path}"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    assert proc.returncode == 0, proc.stderr.decode("utf-8", "replace")
    return proc.stdout


def _blob_hashes(repo: Path, prefix: str) -> dict[str, str]:
    """Независимая проверка F3-I1: через git cat-file, не через _check_personal."""
    return {
        path: hashlib.sha256(_blob_bytes(repo, path)).hexdigest()
        for path in _blob_paths(repo, prefix)
    }


def _commit_to_bare(bare: Path, files: dict[str, bytes], message: str) -> None:
    """Внешний коммит в bare (как другой пользователь/CI): клон → файлы → push."""
    bare = Path(bare)
    work = Path(tempfile.mkdtemp(prefix="p102-bare-", dir=str(bare.parent)))
    try:
        FB._run(["git", "clone", "--quiet", str(bare), str(work)])
        for rel, data in files.items():
            path = work / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        FB._git(work, "add", "-A")
        FB._git(
            work, "-c", "user.name=External", "-c", "user.email=ext@example.com",
            "commit", "-m", message,
        )
        FB._git(work, "push", "origin", "HEAD:refs/heads/main")
    finally:
        shutil.rmtree(work, ignore_errors=True)


class PublishWorld:
    """Teacher + Student bare; конфиг указывает [repositories] на локальные bare."""

    def __init__(self, base: Path, names: list[str] | None = None, *, with_ci: bool = False):
        self.base = Path(base)
        self.base.mkdir(parents=True, exist_ok=True)
        self.teacher_bare = self.base / "teacher.git"
        self.student_bare = self.base / "student.git"
        FB._run(["git", "init", "--bare", "-b", "main", str(self.student_bare)])
        config = FB._config_with_secret()
        assert TEACHER_URL in config and STUDENT_URL in config
        config = config.replace(TEACHER_URL, self.teacher_bare.as_uri())
        config = config.replace(STUDENT_URL, self.student_bare.as_uri())
        self.world = FB.World(self.base, names or FB.DEFAULT_NAMES, config_text=config)
        self.root = self.world.root
        self.tclone = self.world.clone
        self.sclone = self.root / ".course-tools" / "work" / "student"
        self.builder = FB.FakeBuilder()
        self.ci_export: Path | None = None
        if with_ci:
            self.ci_export = make_ci_export(self.base / "ci-export")
            assert self.ci_publish() == 0

    def generate(self) -> int:
        return GP.main(["generate"], root=self.root, builder=self.builder)

    def publish(self) -> int:
        return GP.main(
            ["publish", "--component", "materials"], root=self.root, builder=self.builder
        )

    def verify(self, *extra: str) -> int:
        return GP.main(["verify", *extra], root=self.root)

    def ci_publish(self, build: Path | None = None) -> int:
        return PV.main([
            "--build", str(build or self.ci_export),
            "--student-repo", str(self.student_bare),
            "--teacher-repo", str(self.teacher_bare),
            "--work-dir", str(self.base / "ci-work"),
        ])

    def rows(self) -> list[dict]:
        return FB.RG.read(self.tclone / "assignments.csv")


def _assert_mirror(world: PublishWorld) -> None:
    for row in world.rows():
        name = row["фио"]
        teacher = _blob_hashes(world.teacher_bare, f"students/{name}")
        student = _blob_hashes(world.student_bare, f"students/{name}")
        assert teacher, f"нет students/{name} в Teacher"
        assert teacher == student, name


# ---------------------------------------------------------------------------
# F3-I1: зеркало
# ---------------------------------------------------------------------------


def test_f3_i1_mirror_blob_equality_after_publish(tmp_path):
    """generate → publish --component materials → у каждого ФИО пути и sha256 blob равны."""
    world = PublishWorld(tmp_path / "w", with_ci=True)
    assert world.generate() == 0
    assert world.publish() == 0
    rows = world.rows()
    assert len(rows) == 3
    _assert_mirror(world)
    # Независимо от _check_personal: множества путей и sha256 blob'ов совпали.
    teacher_paths = sorted(_blob_hashes(world.teacher_bare, "students"))
    student_paths = sorted(_blob_hashes(world.student_bare, "students"))
    assert teacher_paths == student_paths
    assert set(teacher_paths) == {
        f"students/{row['фио']}/{rel}"
        for row in rows
        for rel in FB.STUDENT_TREE
    }
    assert world.verify() == 0


# ---------------------------------------------------------------------------
# F3-I2: сосуществование двух писателей
# ---------------------------------------------------------------------------


def test_f3_i2_script_and_ci_writers_coexist(tmp_path):
    """publish → CI → publish → CI: оба слоя целы, верхние уровни — allow-list."""
    world = PublishWorld(tmp_path / "w", with_ci=True)
    assert world.generate() == 0
    assert world.publish() == 0
    assert world.ci_publish() == 0
    assert world.publish() == 0
    assert world.ci_publish() == 0

    assert _top_names(world.student_bare) == {"README.md", "lectures", "students"}
    assert _top_names(world.teacher_bare) == CP.TEACHER_CI | CP.TEACHER_TEACHER
    # Общие материалы целы после скрипта, персональный слой — после CI.
    assert _blob_paths(world.student_bare, "lectures")
    assert _blob_paths(world.teacher_bare, "practices")
    assert _blob_hashes(world.student_bare, "lectures") == _blob_hashes(
        world.teacher_bare, "lectures"
    )
    for row in world.rows():
        name = row["фио"]
        assert _blob_paths(world.student_bare, f"students/{name}")
        assert _blob_paths(world.teacher_bare, f"solutions/{row['вариант']}")
    assert "assignments.csv" in _top_names(world.teacher_bare)
    _assert_mirror(world)
    assert world.verify() == 0


# ---------------------------------------------------------------------------
# F3-I3: неизвестный путь
# ---------------------------------------------------------------------------


def test_f3_i3_unknown_path_survives_ci_and_verify_warns(tmp_path, capsys):
    """NOTES.txt в корне Student переживает CI publish; verify — warning, rc 0."""
    world = PublishWorld(tmp_path / "w", with_ci=True)
    assert world.generate() == 0
    assert world.publish() == 0
    _commit_to_bare(world.student_bare, {"NOTES.txt": b"keep me\n"}, "посторонний файл")
    # CI реально что-то меняет, чтобы был новый коммит.
    (world.ci_export / "student" / "README.md").write_text("CI README v2\n", encoding="utf-8")
    assert world.ci_publish() == 0
    assert _blob_bytes(world.student_bare, "NOTES.txt") == b"keep me\n"
    capsys.readouterr()
    assert world.verify() == 0
    out = capsys.readouterr().out
    assert "не управляется: NOTES.txt" in out
    assert "warning" in out


# ---------------------------------------------------------------------------
# F3-I4: утечка/truth до записи в Student
# ---------------------------------------------------------------------------


def test_f3_i4_truth_json_fails_verify_and_publish_touches_no_student(tmp_path, capsys):
    """truth.json в students/<ФИО>/data Teacher → verify rc 1 с путём; publish rc 1, Student цел."""
    world = PublishWorld(tmp_path / "w", with_ci=True)
    assert world.generate() == 0
    assert world.publish() == 0
    name = world.rows()[0]["фио"]
    rel = f"students/{name}/data/truth.json"
    _commit_to_bare(world.teacher_bare, {rel: b'{"truth": true}\n'}, "утечка truth")
    student_head = _head(world.student_bare)
    student_count = _commit_count(world.student_bare)

    capsys.readouterr()
    assert world.verify() == 1
    out = capsys.readouterr().out
    assert rel in out

    assert world.publish() == 1
    out2 = capsys.readouterr().out
    assert rel in out2
    assert _head(world.student_bare) == student_head
    assert _commit_count(world.student_bare) == student_count


# ---------------------------------------------------------------------------
# F3-I5: CI publish сохраняет персональный слой; автор и diff — только CI
# ---------------------------------------------------------------------------


def test_f3_i5_publish_versions_commits_only_ci_paths_and_is_idempotent(tmp_path, capsys):
    """На репозиториях с персональным слоем CI-коммит — только CI-пути, автор bot."""
    world = PublishWorld(tmp_path / "w", with_ci=False)
    assert world.generate() == 0
    assert world.publish() == 0
    build = make_ci_export(tmp_path / "ci")

    assert world.ci_publish(build) == 0
    teacher_diff = FB._git(
        world.teacher_bare, "-c", "core.quotePath=false",
        "diff", "--name-only", "HEAD~1", "HEAD",
    ).stdout.splitlines()
    student_diff = FB._git(
        world.student_bare, "-c", "core.quotePath=false",
        "diff", "--name-only", "HEAD~1", "HEAD",
    ).stdout.splitlines()
    assert teacher_diff, "ожидался коммит CI в Teacher"
    assert student_diff, "ожидался коммит CI в Student"
    assert {p.split("/", 1)[0] for p in teacher_diff} <= CP.TEACHER_CI
    assert {p.split("/", 1)[0] for p in student_diff} <= CP.STUDENT_CI
    for bare in (world.teacher_bare, world.student_bare):
        author = FB._git(bare, "log", "-1", "--format=%an").stdout.strip()
        assert author == "github-actions[bot]"

    # Персональный слой цел после CI.
    assert _blob_paths(world.teacher_bare, "solutions")
    assert "assignments.csv" in _top_names(world.teacher_bare)
    _assert_mirror(world)

    teacher_before = _head(world.teacher_bare)
    student_before = _head(world.student_bare)
    teacher_count = _commit_count(world.teacher_bare)
    student_count = _commit_count(world.student_bare)
    capsys.readouterr()
    assert world.ci_publish(build) == 0
    assert "изменений нет" in capsys.readouterr().out
    assert _head(world.teacher_bare) == teacher_before
    assert _head(world.student_bare) == student_before
    assert _commit_count(world.teacher_bare) == teacher_count
    assert _commit_count(world.student_bare) == student_count


# ---------------------------------------------------------------------------
# F3-I6: _check_outputs и allow_personal
# ---------------------------------------------------------------------------


def test_f3_i6_check_outputs_ci_and_personal_layers(tmp_path):
    """CI-дерево зелёное; с allow_personal=True зелёное дерево с персональным слоем."""
    build = make_ci_export(tmp_path / "ci")
    student, teacher = build / "student", build / "teacher"
    BV._check_outputs(student, teacher)
    assert BV._check_outputs(student, teacher, allow_personal=True) is None

    # Тот же CI-экспорт + персональный слой (только top-level для allow-list).
    personal = tmp_path / "personal"
    shutil.copytree(build, personal)
    pstudent, pteacher = personal / "student", personal / "teacher"
    (pstudent / "students").mkdir()
    for name in ("students_list.csv", "course_config.toml", "assignments.csv"):
        (pteacher / name).write_text("x\n", encoding="utf-8")
    for name in ("students", "solutions"):
        (pteacher / name).mkdir()

    BV._check_outputs(pstudent, pteacher, allow_personal=True)
    with pytest.raises(SystemExit):
        BV._check_outputs(pstudent, pteacher)
    with pytest.raises(SystemExit):
        BV._check_outputs(pstudent, pteacher, allow_personal=False)


def test_publish_versions_creates_missing_managed_paths_and_empty_student(tmp_path):
    """В пустом Student и Teacher без lectures CI публикует pathspec'и из существующих."""
    world = PublishWorld(tmp_path / "w", with_ci=False)
    assert _top_names(world.teacher_bare) == {"students_list.csv", "course_config.toml"}
    assert FB._git(world.student_bare, "show-ref", check=False).returncode != 0
    assert world.ci_publish(make_ci_export(tmp_path / "ci")) == 0
    assert _top_names(world.teacher_bare) == CP.TEACHER_CI | {
        "students_list.csv", "course_config.toml",
    }
    assert _top_names(world.student_bare) == {"README.md", "lectures"}
    assert "lectures/" in "\n".join(_blob_paths(world.student_bare, "lectures"))


# ---------------------------------------------------------------------------
# TC3-5: push-конфликт → retry со свежим клоном, история не переписана
# ---------------------------------------------------------------------------


def test_tc3_5_push_conflict_on_student_retries_and_keeps_foreign_commit(
    tmp_path, monkeypatch
):
    """Чужой коммит между коммитом и push → 2 цикла, чужой коммит в истории, F3-I1."""
    world = PublishWorld(tmp_path / "w", with_ci=True)
    assert world.generate() == 0
    base_head = _head(world.student_bare)
    state = {"retried": False, "cycles": None}
    original = TR.push_with_retry

    def hooked(url, branch, clone, mutate, **kwargs):
        if os.path.basename(str(clone)) == "student" and not state["retried"]:
            def before_push(_clone: Path) -> None:
                if state["retried"]:
                    return
                state["retried"] = True
                _commit_to_bare(
                    world.student_bare, {"NOTES.txt": "чужой\n".encode("utf-8")},
                    "чужой коммит",
                )
            kwargs["before_push"] = before_push
        result = original(url, branch, clone, mutate, **kwargs)
        if os.path.basename(str(clone)) == "student":
            state["cycles"] = result.cycles
        return result

    monkeypatch.setattr(TR, "push_with_retry", hooked)
    assert world.publish() == 0
    assert state["retried"] is True
    assert state["cycles"] == 2
    log = FB._git(world.student_bare, "log", "--format=%s").stdout
    assert "чужой коммит" in log
    assert _blob_bytes(world.student_bare, "NOTES.txt") == "чужой\n".encode("utf-8")
    # История не переписана: прежний HEAD Student — предок нового.
    assert FB._git(
        world.student_bare, "merge-base", "--is-ancestor", base_head, "HEAD"
    ).returncode == 0
    _assert_mirror(world)
    assert world.verify() == 0


# ---------------------------------------------------------------------------
# Retry-дополнения R2
# ---------------------------------------------------------------------------


def test_retry_a_failed_push_then_repeat_publish_pushes_ahead_commit(
    tmp_path, monkeypatch
):
    """Сбой push Student → rc 2, локальный коммит остался; повторный publish дотолкал его."""
    world = PublishWorld(tmp_path / "w", with_ci=True)
    assert world.generate() == 0
    student_before = _commit_count(world.student_bare)
    state = {"failed": False}
    original = TR.push_with_retry

    def hooked(url, branch, clone, mutate, **kwargs):
        if os.path.basename(str(clone)) == "student" and not state["failed"]:
            def before_push(_clone: Path) -> None:
                raise TR.TeacherRepoError("симулированный сбой push")
            kwargs["before_push"] = before_push
            state["failed"] = True
        return original(url, branch, clone, mutate, **kwargs)

    monkeypatch.setattr(TR, "push_with_retry", hooked)
    assert world.publish() == 2
    assert state["failed"] is True
    assert _commit_count(world.student_bare) == student_before
    # Локальный клон опережает origin на непушнутый коммит.
    assert int(FB._git(world.sclone, "rev-list", "--count", "origin/main..HEAD").stdout.strip()) == 1

    monkeypatch.setattr(TR, "push_with_retry", original)
    assert world.publish() == 0
    assert _commit_count(world.student_bare) == student_before + 1
    _assert_mirror(world)
    assert world.verify() == 0


def test_retry_b_remote_teacher_commit_is_pulled_fast_forward(tmp_path):
    """Новый коммит в bare Teacher (правка списка) перед publish → ff-only pull, без конфликтов."""
    world = PublishWorld(tmp_path / "w", with_ci=True)
    assert world.generate() == 0
    old_rows = world.rows()
    assert len(old_rows) == 3
    new_name = "Новый Четвёртый Студент"
    list_path = world.tclone / "students_list.csv"
    text = list_path.read_text(encoding="utf-8-sig")
    updated = text.rstrip("\n") + f"\n{new_name},АИТ-271,\n"
    _commit_to_bare(
        world.teacher_bare, {"students_list.csv": updated.encode("utf-8")},
        "правка списка через GitHub",
    )
    # Кэш Teacher отстал от remote; publish обязан сделать fetch + pull --ff-only.
    assert new_name not in (world.tclone / "students_list.csv").read_text(encoding="utf-8-sig")
    assert world.publish() == 0
    rows = world.rows()
    assert len(rows) == 4
    assert any(row["фио"] == new_name for row in rows)
    _assert_mirror(world)
    assert world.verify() == 0


# ---------------------------------------------------------------------------
# Идемпотентность и --dry-run
# ---------------------------------------------------------------------------


def test_publish_materials_idempotent_and_dry_run_no_network(tmp_path, capsys, monkeypatch):
    """Повторный publish — 0 коммитов, rc 0; --dry-run — без git/сети/новых клонов."""
    world = PublishWorld(tmp_path / "w", with_ci=True)
    assert world.generate() == 0
    capsys.readouterr()

    def boom(*args, **kwargs):
        raise AssertionError("--dry-run не должен открывать сетевые сокеты")

    monkeypatch.setattr(socket, "socket", boom)
    monkeypatch.setattr(socket, "create_connection", boom)
    rc = GP.main(
        ["publish", "--component", "materials", "--dry-run"],
        root=world.root, builder=world.builder,
    )
    assert rc == 0
    out = capsys.readouterr().out
    for name in FB.DEFAULT_NAMES:
        assert name in out
    assert out.count("будет скопировано") >= 3
    assert not world.sclone.exists(), "--dry-run не клонирует Student"
    teacher_head = _head(world.teacher_bare)
    student_head = _head(world.student_bare)
    teacher_count = _commit_count(world.teacher_bare)
    student_count = _commit_count(world.student_bare)
    assert _head(world.teacher_bare) == teacher_head
    assert _head(world.student_bare) == student_head

    assert world.publish() == 0
    teacher_head = _head(world.teacher_bare)
    student_head = _head(world.student_bare)
    teacher_count = _commit_count(world.teacher_bare)
    student_count = _commit_count(world.student_bare)
    capsys.readouterr()
    assert world.publish() == 0
    out2 = capsys.readouterr().out
    assert out2.count("нет изменений") >= 2
    assert _head(world.teacher_bare) == teacher_head
    assert _head(world.student_bare) == student_head
    assert _commit_count(world.teacher_bare) == teacher_count
    assert _commit_count(world.student_bare) == student_count

    # После публикации dry-run видит «уже равно» и тоже не ходит в сеть.
    rc = GP.main(
        ["publish", "--component", "materials", "--dry-run"],
        root=world.root, builder=world.builder,
    )
    assert rc == 0
    out3 = capsys.readouterr().out
    assert out3.count("уже равно") >= 3
    assert _commit_count(world.student_bare) == student_count


# ---------------------------------------------------------------------------
# core.autocrlf=true в global config: зеркало по blob'ам всё равно зелёное
# ---------------------------------------------------------------------------


def test_autocrlf_true_blob_mirror_still_green(tmp_path, monkeypatch):
    """GIT_CONFIG_GLOBAL с core.autocrlf=true → publish rc 0, blob-sha равны."""
    cfg = tmp_path / "gitconfig-autocrlf"
    cfg.write_text("[core]\n\tautocrlf = true\n\teol = crlf\n", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(cfg))
    world = PublishWorld(tmp_path / "w", with_ci=True)
    assert world.generate() == 0
    assert world.publish() == 0
    _assert_mirror(world)
    assert world.verify() == 0


# ---------------------------------------------------------------------------
# Заглушки фазы 3
# ---------------------------------------------------------------------------


def test_verify_privacy_is_implemented_and_status_is_still_stub(tmp_path, capsys):
    """6A встроен: verify --privacy без клона Teacher → rc 2; status — «фаза 5A»."""
    root = tmp_path / "root"
    assert GP.main(["verify", "--privacy"], root=root) == 2
    captured = capsys.readouterr()
    assert "фазе 3, шаг 2" not in captured.out + captured.err
    assert "нет клона Teacher" in captured.out + captured.err
    assert GP.main(["status"], root=root) == 2
    out = capsys.readouterr().out
    assert "фазе 5A" in out
