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
import re
import shutil
import socket
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p1_02_fake_builder as FB  # noqa: E402
import p1_02_fake_voice as FV  # noqa: E402

CP = FB.CP
GP = FB.GP
PV = FB.load_site_module("publish_versions")
BV = FB.load_site_module("build_versions")
TR = FB.TR
W = FB.load_site_module("windows")
SR = FB.load_site_module("student_readme")

TEACHER_URL = "https://github.com/Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027-Teacher-version.git"
STUDENT_URL = "https://github.com/Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027.git"


# ---------------------------------------------------------------------------
# Фикстуры: минимальный CI-экспорт и мира локальных bare-репозиториев
# ---------------------------------------------------------------------------


def make_ci_export(base: Path) -> Path:
    """Минимальное CI-дерево по образцу `_fake_versions_tree` (без импорта теста).

    p1 — /4 с каноническим student-ноутбуком (тот же sha, что пишет FakeBuilder),
    p2–p7 — /2. Этого достаточно `_check_outputs`/`_check_v4_practice`.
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
            student_cells = json.loads(FB._NB_BYTES)["cells"]
            cells = json.loads(json.dumps(student_cells[:4])) + [
                {"cell_type": "markdown", "metadata": {"practice": {"kind": "case"}}, "source": "case"},
                {"cell_type": "code", "metadata": {"practice": {"role": "solution"}, "tags": ["solution"]},
                 "source": "sol"},
            ]
            (part / "teacher" / "practice.ipynb").write_text(
                json.dumps({"cells": cells}), encoding="utf-8"
            )
            (part / "teacher" / "manifest.json").write_text(
                json.dumps({"skeleton": {"schema": "practice-skeleton/4"}}), encoding="utf-8"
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

    def __init__(
        self,
        base: Path,
        names: list[str] | None = None,
        *,
        with_ci: bool = False,
        voice_section: bool = True,
    ):
        self.base = Path(base)
        self.base.mkdir(parents=True, exist_ok=True)
        self.teacher_bare = self.base / "teacher.git"
        self.student_bare = self.base / "student.git"
        FB._run(["git", "init", "--bare", "-b", "main", str(self.student_bare)])
        config = FB._config_with_secret()
        assert TEACHER_URL in config and STUDENT_URL in config
        config = config.replace(TEACHER_URL, self.teacher_bare.as_uri())
        config = config.replace(STUDENT_URL, self.student_bare.as_uri())
        if not voice_section:
            config = config[: config.index("\n[voice]")] + "\n"
        self.world = FB.World(self.base, names or FB.DEFAULT_NAMES, config_text=config)
        self.root = self.world.root
        self.tclone = self.world.clone
        self.sclone = self.root / ".course-tools" / "work" / "student"
        self.builder = FB.FakeBuilder()
        # Легаси F2/F3/F4/F6A-тесты не говорят с голосовым сервисом: инъекция
        # NoVoiceClient даёт поведение фазы 4 без сети. 5A-тесты подменяют
        # voice_factory на FakeVoiceClient.
        self.voice_factory = lambda cfg: FV.VC.NoVoiceClient()
        self.ci_export: Path | None = None
        if with_ci:
            self.ci_export = make_ci_export(self.base / "ci-export")
            assert self.ci_publish() == 0

    def generate(self) -> int:
        return GP.main(["generate"], root=self.root, builder=self.builder)

    def publish(self) -> int:
        return GP.main(
            ["publish", "--component", "materials"],
            root=self.root,
            builder=self.builder,
            voice_factory=self.voice_factory,
        )

    def publish_component(self, component: str, *extra: str) -> int:
        return GP.main(
            ["publish", "--component", component, *extra],
            root=self.root,
            builder=self.builder,
            voice_factory=self.voice_factory,
        )

    def generate_args(self, *extra: str) -> int:
        return GP.main(["generate", *extra], root=self.root, builder=self.builder)

    def verify(self, *extra: str) -> int:
        return GP.main(
            ["verify", *extra], root=self.root, voice_factory=self.voice_factory
        )

    def status(self, *extra: str) -> int:
        return GP.main(
            ["status", *extra], root=self.root, voice_factory=self.voice_factory
        )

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


def test_verify_privacy_is_implemented_and_status_without_clone_is_rc2(tmp_path, capsys):
    """6A встроен: verify --privacy без клона Teacher → rc 2; status без клона → rc 2."""
    root = tmp_path / "root"
    assert GP.main(["verify", "--privacy"], root=root) == 2
    captured = capsys.readouterr()
    assert "фазе 3, шаг 2" not in captured.out + captured.err
    assert "нет клона Teacher" in captured.out + captured.err
    assert GP.main(["status"], root=root) == 2
    captured = capsys.readouterr()
    assert "нет клона Teacher" in captured.out + captured.err
    assert "фазе 5A" not in captured.out + captured.err

# ---------------------------------------------------------------------------
# Фаза 4: README, окна/дедлайны, компоненты, попытки
# ---------------------------------------------------------------------------


def _commit_registry_edit(world: PublishWorld, mutate, message: str = "правка реестра") -> None:
    rows = world.rows()
    mutate(rows)
    tmp = world.base / "_assignments_edit.csv"
    FB.RG.write(tmp, rows)
    payload = tmp.read_bytes()
    if payload == _blob_bytes(world.teacher_bare, "assignments.csv"):
        return
    _commit_to_bare(world.teacher_bare, {"assignments.csv": payload}, message)


def _change_config(world: PublishWorld, old: str, new: str) -> None:
    raw = _blob_bytes(world.teacher_bare, "course_config.toml").decode("utf-8")
    assert old in raw, old
    _commit_to_bare(
        world.teacher_bare,
        {"course_config.toml": raw.replace(old, new, 1).encode("utf-8")},
        "правка конфига",
    )


def _add_student_to_list(world: PublishWorld, name: str) -> None:
    raw = _blob_bytes(world.teacher_bare, "students_list.csv").decode("utf-8-sig")
    updated = raw.rstrip("\n") + f"\n{name},АИТ-271,\n"
    _commit_to_bare(
        world.teacher_bare,
        {"students_list.csv": updated.encode("utf-8-sig")},
        "добавлен студент",
    )


def test_tc4_1_publish_all_renders_readme_and_placeholders(tmp_path, capsys):
    """TC4-1/F4-I1/F4-I2: all → 3 README, окна из конфига, заглушки ссылок, verify 0."""
    world = PublishWorld(tmp_path / "w", with_ci=True)
    assert world.generate() == 0
    # generate README не пишет (F2-I6 / F4-I8)
    for name in FB.DEFAULT_NAMES:
        assert not (world.tclone / "students" / name / "README.md").exists()
        assert f"students/{name}/README.md" not in _blob_paths(world.teacher_bare, "students")
    capsys.readouterr()

    assert world.publish_component("all") == 0
    out = capsys.readouterr().out
    assert "voice не настроен — ссылки не создаются" in out
    assert "билеты и кейсы опубликованы: 3 студентов" in out
    rows = world.rows()
    assert len(rows) == 3
    for row in rows:
        name = row["фио"]
        text_bytes = _blob_bytes(world.student_bare, f"students/{name}/README.md")
        assert text_bytes == _blob_bytes(world.teacher_bare, f"students/{name}/README.md")
        text = text_bytes.decode("utf-8")
        assert SR.PLACEHOLDER_TICKET_URL in text
        assert SR.PLACEHOLDER_CASE_URL in text
        start = datetime.fromisoformat(row["окно_билета_с"])
        end = datetime.fromisoformat(row["окно_билета_по"])
        deadline = datetime.fromisoformat(row["дедлайн_кейса"])
        assert f"с {W.fmt_readme(start)} по {W.fmt_readme(end)} (≈10 мин)" in text
        assert W.fmt_readme(deadline) in text
        assert row["опубликовано_билет"] and row["опубликовано_кейс"]
        assert row["окно_билета_с"] == row["окно_билета_с"].strip()
        for bad in ("solution", "truth", "рубрика", "seed"):
            assert bad not in text.lower(), bad
        assert not re.search(r"p1-\d+", text)
    assert world.verify() == 0


def test_tc4_2_case_ignores_ticket_status(tmp_path):
    """TC4-2/F4-I5: case выполняется при 4 статусах билета; раздел 1 не меняется."""
    world = PublishWorld(tmp_path / "w", with_ci=True)
    assert world.generate() == 0
    first_readme = None
    for status in ("", "истекло", "завершено", "отозвано"):
        def set_status(rows, value=status):
            for row in rows:
                row["статус_билета"] = value
        _commit_registry_edit(world, set_status, f"статус билета {status or 'пусто'}")
        assert world.publish_component("case") == 0
        rows = world.rows()
        for row in rows:
            assert row["статус_билета"] == status
            assert row["окно_билета_с"] == "" and row["окно_билета_по"] == ""
            assert row["опубликовано_билет"] == ""
            assert row["дедлайн_кейса"] and row["опубликовано_кейс"]
        name = rows[0]["фио"]
        readme = _blob_bytes(world.student_bare, f"students/{name}/README.md")
        assert SR.PLACEHOLDER_TICKET_WINDOW.encode("utf-8") in readme
        assert SR.PLACEHOLDER_TICKET_URL.encode("utf-8") in readme
        if first_readme is None:
            first_readme = readme
        else:
            assert readme == first_readme, "status билета не должен влиять на README case"
    assert world.verify() == 0


def test_tc4_3_attempt_two_new_variant_ticket_folder_and_readme(tmp_path):
    """TC4-3/TC4-7/F4-I6: --attempt 2 — новый вариант/билет, строка 1 та же, папка = попытка 2."""
    world = PublishWorld(tmp_path / "w", with_ci=True)
    assert world.generate() == 0
    name = FB.DEFAULT_NAMES[0]
    old_rows = [dict(row) for row in world.rows()]
    old_row = next(row for row in old_rows if row["фио"] == name)
    assert world.publish_component(
        "all", "--student", name, "--attempt", "2"
    ) == 0
    rows = world.rows()
    assert len(rows) == len(old_rows) + 1
    assert [dict(row) for row in rows[: len(old_rows)]] == old_rows
    new_row = next(row for row in rows if row["фио"] == name and row["попытка"] == "2")
    assert new_row["вариант"] != old_row["вариант"]
    assert new_row["билет"] != old_row["билет"]
    old_variants = {row["вариант"] for row in old_rows}
    assert new_row["вариант"] not in old_variants
    assert len([d for d in (world.tclone / "solutions").iterdir() if d.is_dir()]) == 4
    # данные папки = variant2, а README — рендер строки попытки 2
    for fname in ("assignments.csv", "sessions.csv", "orders.csv", "plan.json"):
        folder_file = world.tclone / "students" / name / "data" / fname
        sol_file = world.tclone / "solutions" / new_row["вариант"] / "data" / fname
        assert folder_file.read_bytes() == sol_file.read_bytes(), fname
    cfg = FB.CC.load(world.tclone / "course_config.toml")
    expected = SR.render(new_row, practice=cfg.practice("П1"), tz=cfg.zone())
    assert _blob_bytes(world.student_bare, f"students/{name}/README.md") == expected.encode("utf-8")
    assert world.verify() == 0


def test_tc4_7_attempt_validation_is_before_writes(tmp_path, capsys):
    """TC4-7: --attempt 2 без --student и --attempt 3 при последней 1 → rc 2, ничего не записано."""
    world = PublishWorld(tmp_path / "w", with_ci=True)
    assert world.generate() == 0
    name = FB.DEFAULT_NAMES[0]
    teacher_head = _head(world.teacher_bare)
    student_head = _head(world.student_bare)
    teacher_count = _commit_count(world.teacher_bare)
    rows_before = [dict(row) for row in world.rows()]
    capsys.readouterr()

    assert world.publish_component("all", "--attempt", "2") == 2
    captured = capsys.readouterr()
    out = captured.out + captured.err
    assert "попытка 2 требует --student" in out
    assert world.publish_component(
        "all", "--student", name, "--attempt", "3"
    ) == 2
    captured = capsys.readouterr()
    out = captured.out + captured.err
    assert "попытка 3 невозможна: последняя попытка 1" in out
    assert "пересдача — --attempt 2" in out
    assert _head(world.teacher_bare) == teacher_head
    assert _head(world.student_bare) == student_head
    assert _commit_count(world.teacher_bare) == teacher_count
    assert [dict(row) for row in world.rows()] == rows_before


def test_tc4_7_ticket_collision_retry_and_failed_new_attempt(tmp_path, monkeypatch):
    """TC4-7: HMAC-совпадение билета → retry k; неудачная попытка 2 → строки нет, папка цела."""
    world = PublishWorld(tmp_path / "w", with_ci=True)
    assert world.generate() == 0
    name = FB.DEFAULT_NAMES[0]
    old_row = next(row for row in world.rows() if row["фио"] == name)
    old_ticket = old_row["билет"]
    original = FB.VR.ticket_for
    calls = []

    def forced_collision(secret, student_ref, attempt=1, n_tickets=30, *, retry=0):
        calls.append((attempt, retry))
        if attempt == 2 and retry == 0:
            return old_ticket
        return original(secret, student_ref, attempt, n_tickets, retry=retry)

    monkeypatch.setattr(FB.VR, "ticket_for", forced_collision)
    assert world.generate_args("--student", name, "--attempt", "2") == 0
    rows = world.rows()
    new_row = next(row for row in rows if row["фио"] == name and row["попытка"] == "2")
    assert new_row["билет"] != old_ticket
    assert (2, 2) in calls, "при совпадении должен быть retry k=2"
    assert world.publish_component("materials") == 0
    assert world.verify() == 0
    monkeypatch.setattr(FB.VR, "ticket_for", original)

    # Неудачная новая попытка: отдельный мир, строки нет, папка не тронута, rc 1.
    other = PublishWorld(tmp_path / "w2", with_ci=True)
    assert other.generate() == 0
    assert other.publish() == 0
    other_name = FB.DEFAULT_NAMES[0]
    folder_before = FB._tree_bytes(other.tclone / "students" / other_name)
    teacher_head = _head(other.teacher_bare)
    other.builder = FB.FakeBuilder(fail_all=True)
    assert other.publish_component(
        "all", "--student", other_name, "--attempt", "2"
    ) == 1
    assert [row["попытка"] for row in other.rows() if row["фио"] == other_name] == ["1"]
    assert FB._tree_bytes(other.tclone / "students" / other_name) == folder_before
    assert _head(other.teacher_bare) == teacher_head
    assert other.verify() == 0


def test_tc4_4_8_config_conflict_atomic_and_new_student_group(tmp_path, capsys):
    """TC4-4/TC4-8/F4-I4/I9: смена окна после выдачи → rc 2 без записи; новый --student — успех."""
    world = PublishWorld(tmp_path / "w", with_ci=True)
    assert world.generate() == 0
    assert world.publish_component("all") == 0
    old_rows = [dict(row) for row in world.rows()]

    _change_config(world, "window_start = \"2027-01-16T10:00:00\"", "window_start = \"2027-01-17T10:00:00\"")
    teacher_head = _head(world.teacher_bare)
    student_head = _head(world.student_bare)
    teacher_count = _commit_count(world.teacher_bare)
    student_count = _commit_count(world.student_bare)
    capsys.readouterr()
    assert world.publish_component("ticket") == 2
    out = capsys.readouterr().out
    assert "окно билета для" in out and "уже выдано" in out
    assert "16.01.2027 10:00" in out and "17.01.2027 10:00" in out
    assert _head(world.teacher_bare) == teacher_head
    assert _head(world.student_bare) == student_head
    assert _commit_count(world.teacher_bare) == teacher_count
    assert _commit_count(world.student_bare) == student_count
    assert [dict(row) for row in world.rows()] == old_rows

    # Новая группа с другим окном — через --student на нового студента.
    new_name = "Новый Студент Волна Четыре"
    _add_student_to_list(world, new_name)
    assert world.publish_component("ticket", "--student", new_name) == 0
    rows = world.rows()
    assert len(rows) == 4
    assert [dict(row) for row in rows[:3]] == old_rows
    new_row = next(row for row in rows if row["фио"] == new_name)
    assert new_row["окно_билета_с"].startswith("2027-01-17T10:00:00")
    assert new_row["опубликовано_билет"]
    assert world.verify() == 0

    # Дедлайн после публикации тоже не перезаписывается (отказ).
    _change_config(world, "issue_at = \"2027-01-16T10:20:00\"", "issue_at = \"2027-01-16T11:20:00\"")
    teacher_head = _head(world.teacher_bare)
    student_head = _head(world.student_bare)
    capsys.readouterr()
    assert world.publish_component("case") == 2
    out = capsys.readouterr().out
    assert "дедлайн кейса для" in out and "уже опубликован" in out
    assert _head(world.teacher_bare) == teacher_head
    assert _head(world.student_bare) == student_head


def test_tc4_5_verify_catches_readme_corruption_and_publish_restores(tmp_path, capsys):
    """TC4-5/F4-I7: правка README в Student → verify rc 1 «README отличается…» → publish → 0."""
    world = PublishWorld(tmp_path / "w", with_ci=True)
    assert world.generate() == 0
    assert world.publish_component("all") == 0
    name = FB.DEFAULT_NAMES[0]
    rel = f"students/{name}/README.md"
    _commit_to_bare(world.student_bare, {rel: b"hacked readme\n"}, "порча README")
    capsys.readouterr()
    assert world.verify() == 1
    out = capsys.readouterr().out
    assert "README отличается от реестра" in out
    assert world.publish() == 0
    restored = _blob_bytes(world.student_bare, rel)
    assert restored == _blob_bytes(world.teacher_bare, rel)
    assert restored != b"hacked readme\n"
    assert world.verify() == 0


def test_tc4_9_student_filter_and_generate_never_writes_readme(tmp_path, capsys):
    """TC4-9: --student по имени/ref/двум флагам, неизвестный → rc 2; README ⇔ опубликован."""
    world = PublishWorld(tmp_path / "w", with_ci=True)
    assert world.generate() == 0
    names = FB.DEFAULT_NAMES
    assert world.publish_component("ticket", "--student", names[0]) == 0
    rows = world.rows()
    by_name = {row["фио"]: row for row in rows}
    assert by_name[names[0]]["опубликовано_билет"]
    assert by_name[names[1]]["опубликовано_билет"] == ""
    assert by_name[names[2]]["опубликовано_билет"] == ""
    readmes = {
        n: _blob_paths(world.student_bare, f"students/{n}/README.md")
        for n in names
    }
    assert readmes[names[0]] and not readmes[names[1]] and not readmes[names[2]]

    # по student_ref (нормализованному) — второй студент
    assert world.publish_component("ticket", "--student", CP.student_ref(names[1])) == 0
    # два флага; у первого — без изменений (уже выдано), у третьего — фиксация
    assert world.publish_component(
        "ticket", "--student", names[0], "--student", names[2]
    ) == 0
    rows = world.rows()
    for row in rows:
        assert row["опубликовано_билет"], row["фио"]
    assert world.verify() == 0

    # неизвестный студент → rc 2, без изменений
    teacher_head = _head(world.teacher_bare)
    student_head = _head(world.student_bare)
    capsys.readouterr()
    assert world.publish_component("ticket", "--student", "Нет Такого Студента") == 2
    out = capsys.readouterr().err
    assert "неизвестный студент" in out and names[0] in out
    assert _head(world.teacher_bare) == teacher_head
    assert _head(world.student_bare) == student_head


def test_tc4_10_idempotent_all_and_case_keeps_ticket_section(tmp_path, capsys):
    """TC4-10: ticket → case (раздел 1 побайтно тот же) → all повторно без коммитов."""
    world = PublishWorld(tmp_path / "w", with_ci=True)
    assert world.generate() == 0
    name = FB.DEFAULT_NAMES[0]
    assert world.publish_component("ticket") == 0
    ticket_readme = _blob_bytes(world.student_bare, f"students/{name}/README.md")
    assert world.verify() == 0
    assert world.publish_component("case") == 0
    case_readme = _blob_bytes(world.student_bare, f"students/{name}/README.md")
    assert ticket_readme.split("## Этап 2.".encode("utf-8"))[0] == case_readme.split(
        "## Этап 2.".encode("utf-8")
    )[0]
    assert world.verify() == 0
    teacher_head = _head(world.teacher_bare)
    student_head = _head(world.student_bare)
    teacher_count = _commit_count(world.teacher_bare)
    student_count = _commit_count(world.student_bare)
    capsys.readouterr()
    assert world.publish_component("all") == 0
    out = capsys.readouterr().out
    assert out.count("нет изменений") >= 2
    assert _head(world.teacher_bare) == teacher_head
    assert _head(world.student_bare) == student_head
    assert _commit_count(world.teacher_bare) == teacher_count
    assert _commit_count(world.student_bare) == student_count

def test_f4_i8_check_personal_readme_and_attempt_gap(tmp_path):
    """F4-I8: _check_personal ловит порчу/отсутствие README, лишний README и пропуск попыток."""
    world = PublishWorld(tmp_path / "w", with_ci=True)
    assert world.generate() == 0
    assert world.publish_component("all") == 0
    clone = world.tclone
    name = FB.DEFAULT_NAMES[0]
    readme = clone / "students" / name / "README.md"
    original = readme.read_bytes()

    readme.write_bytes(b"corrupted\n")
    report = BV._check_personal(clone, None)
    assert any("README отличается от реестра" in item for item in report.problems)
    readme.unlink()
    report = BV._check_personal(clone, None)
    assert any("README нет" in item for item in report.problems)
    readme.write_bytes(original)

    rows = world.rows()
    for row in rows:
        row["попытка"] = "3"  # попытка 1, 2 пропущены
    FB.RG.write(clone / "assignments.csv", rows)
    report = BV._check_personal(clone, None)
    assert any("пропуск" in item and name in item for item in report.problems)

    rows = world.rows()
    for row in rows:
        if row["фио"] == name:
            row["попытка"] = "1"
            row["опубликовано_билет"] = ""
            row["опубликовано_кейс"] = ""
    FB.RG.write(clone / "assignments.csv", rows)
    report = BV._check_personal(clone, None)
    assert any("README есть, но ни один компонент не опубликован" in item for item in report.problems)


# ---------------------------------------------------------------------------
# 5A-2: голосовые ссылки, шаг 3/3a, status, осиротевшие
# ---------------------------------------------------------------------------


def _with_fake_voice(world: PublishWorld, fake=None):
    fake = fake or FV.FakeVoiceClient()
    world.voice_factory = lambda cfg: fake
    return fake


def test_tc5a_1_publish_ticket_creates_links_and_is_idempotent(tmp_path, capsys):
    """TC5A-1/F5A-I1/F5A-I2/F5A-I3: ticket → 31 пайплайн, 3 ссылки, 3 push, повторы без POST."""
    world = PublishWorld(tmp_path / "w", with_ci=True)
    fake = _with_fake_voice(world)
    assert world.generate() == 0
    capsys.readouterr()
    assert world.publish_component("ticket", "--draft-texts") == 0
    out = capsys.readouterr().out
    assert len(fake.pipelines) == 31
    assert len(fake.dialog_models) == 31 and len(fake.verifier_models) == 31
    assert len(fake.links) == 3
    assert fake.counts["create_link"] == 3
    assert "ссылка билета: создана" in out
    assert "TESTTOKEN" not in out, "токен ссылки не печатается (F5A-I3)"
    assert "…/i/****" in out

    rows = world.rows()
    assert len(rows) == 3
    for row in rows:
        link = fake.links[row["id_ссылки_билета"]]
        assert row["ссылка_билета"] == link["url"]
        assert row["ссылка_билета"].startswith("https://voice.example/i/TESTTOKEN")
        assert row["опубликовано_билет"]
        text = _blob_bytes(
            world.student_bare, f"students/{row['фио']}/README.md"
        ).decode("utf-8")
        assert text.count("/i/") == 1
        assert link["url"] in text
        assert text == _blob_bytes(
            world.teacher_bare, f"students/{row['фио']}/README.md"
        ).decode("utf-8")
    assert world.verify("--privacy") == 0
    capsys.readouterr()

    subjects = FB._git(world.teacher_bare, "log", "--format=%s").stdout.splitlines()
    link_subjects = [s for s in subjects if s.startswith("Выдача П1: ссылки (")]
    assert len(link_subjects) == 3, "push после каждой ссылки (D5A-3)"
    posts_before = fake.posts
    teacher_head = _head(world.teacher_bare)
    student_head = _head(world.student_bare)
    assert world.publish_component("ticket", "--draft-texts") == 0
    out2 = capsys.readouterr().out
    assert "нет изменений" in out2
    assert fake.posts == posts_before
    assert len(fake.links) == 3
    assert _head(world.teacher_bare) == teacher_head
    assert _head(world.student_bare) == student_head


def test_tc5a_2_orphan_refusal_and_recreate_links(tmp_path, monkeypatch, capsys):
    """TC5A-2/F5A-I2: сбой записи после POST → осиротевшая; отказ без флага, --recreate-links."""
    world = PublishWorld(tmp_path / "w", with_ci=True)
    fake = _with_fake_voice(world)
    assert world.generate() == 0

    original_write = GP.registry.write
    state = {"failed": False}

    def flaky_write(path, rows):
        if (
            not state["failed"]
            and str(path).endswith("assignments.csv")
            and fake.links
        ):
            state["failed"] = True
            raise OSError("симуляция сбоя записи реестра после POST")
        return original_write(path, rows)

    monkeypatch.setattr(GP.registry, "write", flaky_write)
    assert world.publish_component("ticket", "--draft-texts") == 2
    assert state["failed"] is True
    assert len(fake.links) == 1
    orphan_id = next(iter(fake.links))
    orphan = fake.links[orphan_id]
    assert orphan["status"] == "created"
    # В реестре (на диске) id осиротевшей ссылки нет — запись упала после POST.
    assert all(
        row.get("id_ссылки_билета") != orphan_id for row in world.rows()
    )
    capsys.readouterr()
    posts_before = fake.posts
    post_names = ("create_model", "create_pipeline", "create_link", "revoke_link")
    post_counts_before = {name: fake.counts[name] for name in post_names}

    assert world.publish_component("ticket", "--draft-texts") == 2
    out = capsys.readouterr().out + capsys.readouterr().err
    assert "осиротевшая ссылка" in out
    assert "publish --recreate-links" in out
    assert orphan["student_label"] in out and orphan_id in out
    assert fake.posts == posts_before, "без --recreate-links ни одного POST"
    assert {name: fake.counts[name] for name in post_names} == post_counts_before

    capsys.readouterr()
    assert (
        world.publish_component("ticket", "--draft-texts", "--recreate-links")
        == 0
    )
    out = capsys.readouterr().out
    assert "осиротевшая ссылка отозвана" in out
    assert fake.links[orphan_id]["status"] == "revoked"
    rows = world.rows()
    assert all(row["id_ссылки_билета"] for row in rows)
    assert all(row["id_ссылки_билета"] != orphan_id for row in rows)
    assert len(fake.links) == 4
    assert sum(1 for item in fake.links.values() if item["status"] != "revoked") == 3
    for row in rows:
        text = _blob_bytes(
            world.student_bare, f"students/{row['фио']}/README.md"
        ).decode("utf-8")
        assert row["ссылка_билета"] in text
    # повторный publish не считает отозванную ссылку осиротевшей
    posts_after = fake.posts
    assert world.publish_component("ticket", "--draft-texts") == 0
    assert "осиротевшая ссылка:" not in capsys.readouterr().out
    assert fake.posts == posts_after


def test_tc5a_3_status_maps_sessions_and_is_idempotent(tmp_path, capsys):
    """TC5A-3/F5A-I6: статусы ticket/case по сессиям; diff только статус/оценка/критерии."""
    world = PublishWorld(tmp_path / "w", with_ci=True)
    fake = _with_fake_voice(world)
    assert world.generate() == 0
    assert world.publish_component("ticket", "--draft-texts") == 0
    assert world.publish_component("case", "--draft-texts") == 0
    capsys.readouterr()
    rows_before = [dict(row) for row in world.rows()]
    by_name = {row["фио"]: row for row in rows_before}
    names = FB.DEFAULT_NAMES

    def _pid(link_id: str) -> str:
        return fake.links[link_id]["pipeline_id"]

    row0, row1, row2 = (by_name[name] for name in names)
    fake.add_session(
        _pid(row0["id_ссылки_билета"]),
        row0["id_ссылки_билета"],
        status="completed",
        assessment={
            "status": "draft",
            "criteria_results": [{"id": "answer", "level": 7}],
        },
    )
    fake.add_session(
        _pid(row1["id_ссылки_билета"]),
        row1["id_ссылки_билета"],
        status="completed",
        assessment={
            "status": "finalized",
            "criteria_results": [{"id": "answer", "level": 9}],
        },
    )
    fake.set_link_status(row2["id_ссылки_билета"], "revoked")
    fake.add_session(
        _pid(row0["id_ссылки_защиты"]),
        row0["id_ссылки_защиты"],
        status="completed",
        assessment={
            "status": "finalized",
            "criteria_results": [
                {"id": "approach", "level": 2},
                {"id": "conditions", "level": 1},
                {"id": "artifact", "level": 2},
                {"id": "decision", "level": 0},
            ],
        },
    )
    fake.add_session(
        _pid(row1["id_ссылки_защиты"]),
        row1["id_ссылки_защиты"],
        status="completed",
        assessment={
            "status": "draft",
            "criteria_results": [
                {"id": "approach", "level": 1},
                {"id": "conditions", "level": 0},
                {"id": "artifact", "level": 2},
                {"id": "decision", "level": 1},
            ],
        },
    )
    posts_before = fake.posts
    assert world.status() == 0
    table = capsys.readouterr().out
    rows_after = world.rows()
    after = {row["фио"]: row for row in rows_after}
    assert after[names[0]]["статус_билета"] == "завершено"
    assert after[names[0]]["оценка_билета_черновик"] == "7"
    assert after[names[0]]["оценка_билета"] == ""
    assert after[names[0]]["статус_защиты"] == "завершено"
    assert after[names[0]]["критерии_защиты"] == "2/1/2/0"
    assert after[names[1]]["статус_билета"] == "завершено"
    assert after[names[1]]["оценка_билета"] == "9"
    assert after[names[1]]["оценка_билета_черновик"] == ""
    assert after[names[1]]["критерии_защиты_черновик"] == "1/0/2/1"
    assert after[names[2]]["статус_билета"] == "отозвано"
    assert "ФИО | билет | статус | оценка | статус защиты | критерии" in table
    assert names[0] in table and "Статусы П1 (" in FB._git(
        world.teacher_bare, "log", "--format=%s"
    ).stdout.splitlines()[0]
    allowed = set(GP._STATUS_COLUMNS)
    for before, now_row in zip(rows_before, rows_after):
        assert {
            k: v for k, v in before.items() if k not in allowed
        } == {k: v for k, v in now_row.items() if k not in allowed}
    assert fake.posts == posts_before, "status не вызывает ensure/POST"
    commit_count = _commit_count(world.teacher_bare)
    capsys.readouterr()
    assert world.status() == 0
    assert "изменений нет" in capsys.readouterr().out
    assert _commit_count(world.teacher_bare) == commit_count
    assert world.rows() == rows_after


def test_tc5a_4_connection_error_on_login_refuses_publish(tmp_path, capsys):
    """TC5A-4/F5A-I7: свежий мир, ConnectionError на login → rc 2, ни одного коммита/ссылки."""
    world = PublishWorld(tmp_path / "w", with_ci=True)
    fake = _with_fake_voice(world)
    teacher_head = _head(world.teacher_bare)
    student_head = _head(world.student_bare)
    fake.fail_connection = True
    assert world.publish_component("ticket", "--draft-texts") == 2
    captured = capsys.readouterr()
    text = captured.out + captured.err
    assert "сервис голосовой защиты недоступен (" in text
    assert "http://hypothesis_testing_voice_defence" in text
    assert fake.links == {} and fake.pipelines == {}
    assert fake.posts == 0
    assert _head(world.teacher_bare) == teacher_head
    assert _head(world.student_bare) == student_head
    assert not (world.tclone / "assignments.csv").exists()


def test_tc5a_5_second_link_500_first_committed_retry_creates_rest(tmp_path, capsys):
    """TC5A-5/F5A-I7: 2-я из 3 ссылок → 500: 1-я запушена, rc 2; повтор создаёт 2-ю и 3-ю."""
    world = PublishWorld(tmp_path / "w", with_ci=True)
    fake = _with_fake_voice(world)
    assert world.generate() == 0
    fake.link_errors = {2: "500"}
    assert world.publish_component("ticket", "--draft-texts") == 2
    rows = world.rows()
    assert sum(1 for row in rows if row["id_ссылки_билета"]) == 1
    assert len(fake.links) == 1
    first_id = next(iter(fake.links))
    assert first_id in _blob_bytes(world.teacher_bare, "assignments.csv").decode(
        "utf-8-sig"
    )
    fake.link_errors = {}
    fake.counts.clear()
    fake.calls.clear()
    capsys.readouterr()
    assert world.publish_component("ticket", "--draft-texts") == 0
    out = capsys.readouterr().out
    assert fake.counts["create_link"] == 2
    assert len(fake.links) == 3
    assert all(row["id_ссылки_билета"] for row in world.rows())
    assert "билеты опубликованы: 3 студентов" in out


def test_tc5a_6_draft_ticket_texts_require_flag(tmp_path, capsys):
    """TC5A-6/F5A-I10: draft-тексты без --draft-texts → rc 2 до POST; approved → выдача; case не зависит."""
    world = PublishWorld(tmp_path / "w", with_ci=True)
    fake = _with_fake_voice(world)
    teacher_head = _head(world.teacher_bare)
    student_head = _head(world.student_bare)
    assert world.publish_component("ticket") == 2
    text = "".join(capsys.readouterr())
    assert "билетные тексты не согласованы" in text
    assert "draft" in text and "В-17" in text and "--draft-texts" in text
    assert fake.posts == 0 and fake.pipelines == {}
    assert _head(world.teacher_bare) == teacher_head
    assert _head(world.student_bare) == student_head
    assert world.publish_component("ticket", "--draft-texts") == 0
    assert len(fake.pipelines) == 31
    assert len(fake.links) == 3

    # case не зависит от ticket.status (draft) — без --draft-texts
    world_case = PublishWorld(tmp_path / "w_case", with_ci=True)
    fake_case = _with_fake_voice(world_case)
    assert world_case.generate() == 0
    assert world_case.publish_component("case") == 0
    assert len(fake_case.links) == 3
    assert len(fake_case.pipelines) == 1

    # approved (pipeline.json во временном Source-наборе) — без флага
    world_ok = PublishWorld(tmp_path / "w_ok", with_ci=True)
    fake_ok = _with_fake_voice(world_ok)
    assert world_ok.generate() == 0
    src_spec = (
        FB.ROOT
        / "docs"
        / "design"
        / "voice-defense"
        / "pipelines"
        / "voice-p1-cpt-delta"
        / "pipeline.json"
    )
    approved = json.loads(src_spec.read_text(encoding="utf-8"))
    approved["ticket"]["status"] = "approved"
    approved_path = (
        world_ok.root
        / "docs"
        / "design"
        / "voice-defense"
        / "pipelines"
        / "voice-p1-cpt-delta"
        / "pipeline.json"
    )
    approved_path.parent.mkdir(parents=True)
    approved_path.write_text(
        json.dumps(approved, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    assert world_ok.publish_component("ticket") == 0
    assert len(fake_ok.links) == 3


def test_tc5a_7_non_fast_forward_retry_does_not_duplicate_links(
    tmp_path, monkeypatch, capsys
):
    """TC5A-7/F5A-I11: non-ff при push ссылки → mutate на свежем клоне, create_link не повторяется."""
    world = PublishWorld(tmp_path / "w", with_ci=True)
    fake = _with_fake_voice(world)
    assert world.generate() == 0
    original = TR.push_with_retry
    state = {"fired": False, "cycles": []}

    def hooked(url, branch, clone, mutate, **kwargs):
        if os.path.basename(str(clone)) == "teacher" and not state["fired"]:

            def before_push(_clone: Path) -> None:
                if state["fired"]:
                    return
                state["fired"] = True
                config_bytes = _blob_bytes(world.teacher_bare, "course_config.toml")
                _commit_to_bare(
                    world.teacher_bare,
                    {"course_config.toml": config_bytes + b"\n# foreign edit\n"},
                    "чужой коммит в Teacher",
                )

            kwargs["before_push"] = before_push
        result = original(url, branch, clone, mutate, **kwargs)
        if os.path.basename(str(clone)) == "teacher":
            state["cycles"].append(result.cycles)
        return result

    monkeypatch.setattr(TR, "push_with_retry", hooked)
    assert world.publish_component("ticket", "--draft-texts") == 0
    assert state["fired"] is True
    assert 2 in state["cycles"], "non-ff должен был дать второй цикл"
    assert fake.counts["create_link"] == 3, "ни одного дубля create_link"
    assert len(fake.links) == 3
    log = FB._git(world.teacher_bare, "log", "--format=%s").stdout
    assert "чужой коммит в Teacher" in log
    assert all(row["id_ссылки_билета"] for row in world.rows())


def test_tc5a_8_v1_service_prints_warning(tmp_path, capsys):
    """TC5A-8/T5A.5: probe_api_level == v1 → warning про V1, rc 0, ссылки выданы."""
    world = PublishWorld(tmp_path / "w", with_ci=True)
    fake = FV.FakeVoiceClient()
    fake.v1_supported = True
    world.voice_factory = lambda cfg: fake
    assert world.generate() == 0
    capsys.readouterr()
    assert world.publish_component("ticket", "--draft-texts") == 0
    out = capsys.readouterr().out
    assert ("warning: " + FV.VC.V1_NOT_IMPLEMENTED_WARNING) in out
    assert "V1" in out and "не реализован" in out
    assert fake.counts["probe_api_level"] >= 1
    assert len(fake.links) == 3


def test_f5a_i4_expires_at_from_row(tmp_path):
    """F5A-I4: expires_at запроса == окно_билета_по (ticket) / дедлайн_кейса (case)."""
    calls: list[tuple[str, str, str]] = []

    class RecordingVoice(FV.FakeVoiceClient):
        def create_link(self, pipeline_id, *, student_label, expires_at):
            calls.append((pipeline_id, student_label, expires_at.isoformat()))
            return super().create_link(
                pipeline_id, student_label=student_label, expires_at=expires_at
            )

    world = PublishWorld(tmp_path / "w", with_ci=True)
    fake = _with_fake_voice(world, RecordingVoice())
    assert world.generate() == 0
    assert world.publish_component("ticket", "--draft-texts") == 0
    assert world.publish_component("case", "--draft-texts") == 0
    name_by_pipeline = {
        item["id"]: item["name"] for item in fake.pipelines.values()
    }
    rows = world.rows()
    for row in rows:
        for pipeline_id, student_label, expires in calls:
            if student_label != row["фио"]:
                continue
            pipeline_name = name_by_pipeline[pipeline_id]
            if "-ticket-" in pipeline_name:
                assert expires == row["окно_билета_по"]
            elif "-case-" in pipeline_name:
                assert expires == row["дедлайн_кейса"]
    assert len(calls) == 6


def test_tc5a_verify_warns_orphans_and_no_voice_line(tmp_path, capsys):
    """verify: осиротевшая ссылка — предупреждение (rc не меняется); без [voice] — строка."""
    world = PublishWorld(tmp_path / "w", with_ci=True)
    fake = _with_fake_voice(world)
    assert world.generate() == 0
    assert world.publish_component("ticket", "--draft-texts") == 0
    rows = world.rows()
    first = rows[0]
    pipeline_id = fake.links[first["id_ссылки_билета"]]["pipeline_id"]
    orphan = fake.create_link(
        pipeline_id,
        student_label=first["фио"],
        expires_at=datetime.fromisoformat(first["окно_билета_по"]),
    )
    capsys.readouterr()
    assert world.verify() == 0
    out = capsys.readouterr().out
    assert "ПРЕДУПРЕЖДЕНИЕ: осиротевшая ссылка" in out
    assert orphan["id"] in out

    world2 = PublishWorld(tmp_path / "w2", with_ci=True, voice_section=False)
    assert world2.generate() == 0
    assert world2.publish_component("all") == 0
    capsys.readouterr()
    assert world2.verify() == 0
    assert "voice не настроен — осиротевшие не проверяются" in capsys.readouterr().out
    assert world2.status() == 2
    assert "voice не настроен" in "".join(capsys.readouterr())


def test_tc5a_dry_run_reports_voice_plan_without_network(tmp_path, capsys, monkeypatch):
    """dry-run: «ссылки: будут созданы — N (kind)» и «пайплайны: …» только по кэшу, без сети."""
    world = PublishWorld(tmp_path / "w", with_ci=True)
    _with_fake_voice(world)
    assert world.generate() == 0
    capsys.readouterr()

    def boom(*args, **kwargs):
        raise AssertionError("dry-run не должен обращаться к сервису/сети")

    monkeypatch.setattr(socket, "socket", boom)
    monkeypatch.setattr(socket, "create_connection", boom)
    rc = GP.main(
        ["publish", "--component", "ticket", "--dry-run"],
        root=world.root,
        builder=world.builder,
        voice_factory=lambda cfg: boom(),
    )
    assert rc == 0
    out = capsys.readouterr().out
    assert "ссылки: будут созданы — 3 (ticket)" in out
    assert "пайплайны: найдено в кэше 0 из 31, будет создано 31" in out

    monkeypatch.setattr(socket, "socket", socket.socket)
    monkeypatch.setattr(socket, "create_connection", socket.create_connection)
    assert world.publish_component("ticket", "--draft-texts") == 0
    capsys.readouterr()
    monkeypatch.setattr(socket, "socket", boom)
    monkeypatch.setattr(socket, "create_connection", boom)
    rc = GP.main(
        ["publish", "--component", "ticket", "--dry-run"],
        root=world.root,
        builder=world.builder,
        voice_factory=lambda cfg: boom(),
    )
    assert rc == 0
    out = capsys.readouterr().out
    assert "ссылки: будут созданы — 0 (ticket)" in out
    assert "пайплайны: найдено в кэше 31 из 31, будет создано 0" in out
