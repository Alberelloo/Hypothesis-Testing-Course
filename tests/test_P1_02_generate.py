"""P1-02, фаза 2: ``setup``/``generate`` — варианты, реестр, раскладка Teacher.

Быстрые тесты (фейковый сборщик, локальные bare-репозитории, без сети):
F2-I1…F2-I7, N1–N4, N6, N13, ``setup``, заглушки, ``--dry-run``.
Медленные (``@pytest.mark.slow``, реальные сборки кита — их запускает тестер):
TC2-1 (3 ФИО, пустой Teacher) и TC2-5 (70 студентов, замер ≤ 30 мин).

Инъекция сборщика: ``generate_and_publish.main(argv, root=..., builder=...)``;
``root`` — каталог с ``.course-tools`` (в тестах — ``tmp_path``; клон Source
для ``cwd`` сборки остаётся настоящим корнем репозитория).
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import importlib.util
import json
import re
import socket
import subprocess
import sys
import time
import zlib
from datetime import datetime, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import p1_02_baseline as BASE  # noqa: E402


def _load(name: str):
    """Загрузка модуля site/ по пути (site — не пакет, конфликт со stdlib)."""
    spec = importlib.util.spec_from_file_location(name, SITE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


CP = _load("course_paths")
SL = _load("students_list")
CC = _load("course_config")
RG = _load("registry")
VR = _load("variants")
TR = _load("teacher_repo")
GP = _load("generate_and_publish")

TEST_SECRET = "0123456789abcdef" * 4  # 64 hex, как token_hex(32)
DEFAULT_NAMES = ["Иванов Иван Иванович", "Петров Пётр Петрович", "Сидорова Анна Сергеевна"]
SOLUTION_TREE = frozenset({
    "build-info.json",
    "numbers.json",
    "numbers.md",
    "report.md",
    "rubrics.md",
    "teacher-solution.ipynb",
    "data/assignments.csv",
    "data/orders.csv",
    "data/plan.json",
    "data/sessions.csv",
    "data/truth.json",
})
STUDENT_TREE = frozenset({
    "practice.ipynb",
    "data/assignments.csv",
    "data/orders.csv",
    "data/plan.json",
    "data/sessions.csv",
})

# Канонический student-ноутбук (60369 байт, sha256 = CANONICAL_STUDENT_NB_SHA256):
# одинаков при любом seed (F2-I6). Сжат zlib+base64, чтобы фейковый сборщик
# писал настоящий канонический ноутбук без реальной сборки.
_NB_B64 = (
    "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"
    "135w8wf/H344sy0="
)

_NB_BYTES = zlib.decompress(base64.b64decode(_NB_B64))
assert hashlib.sha256(_NB_BYTES).hexdigest() == BASE.CANONICAL_STUDENT_NB_SHA256


def _sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if check and proc.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {proc.stderr}")
    return proc


def _head(repo: Path) -> str:
    return _git(repo, "rev-parse", "HEAD").stdout.strip()


def _run(argv: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    proc = subprocess.run(
        argv,
        cwd=None if cwd is None else str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        raise AssertionError(f"{argv} failed: {proc.stderr}")
    return proc


def _tree_bytes(root: Path) -> dict[str, bytes]:
    """{относительный путь: bytes} без .git."""
    result: dict[str, bytes] = {}
    for path in sorted(Path(root).rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        if rel == ".git" or rel.startswith(".git/"):
            continue
        result[rel] = path.read_bytes()
    return result


def _write_list(path: Path, names: list[str], *, newline: str = "\n", bom: bool = True) -> None:
    lines = ["ФИО,группа,примечание"] + [f"{name},АИТ-271," for name in names]
    blob = (newline.join(lines) + newline).encode("utf-8")
    path.write_bytes((b"\xef\xbb\xbf" if bom else b"") + blob)


def _config_with_secret(secret: str = TEST_SECRET) -> str:
    text = (SITE / "teacher_setup" / "course_config.toml").read_text(encoding="utf-8")
    return text.replace('secret = ""', f'secret = "{secret}"', 1)


def _seed_bare_teacher(
    base: Path,
    names: list[str],
    *,
    secret: str = TEST_SECRET,
    config_text: str | None = None,
    list_bytes: bytes | None = None,
) -> Path:
    """Bare Teacher с одним начальным коммитом: конфиг (secret) + список."""
    base = Path(base)
    base.mkdir(parents=True, exist_ok=True)
    bare = base / "teacher.git"
    _run(["git", "init", "--bare", "-b", "main", str(bare)])
    seed = base / "seed-work"
    _run(["git", "init", "-b", "main", str(seed)])
    (seed / "course_config.toml").write_text(
        _config_with_secret(secret) if config_text is None else config_text,
        encoding="utf-8",
    )
    if list_bytes is None:
        _write_list(seed / "students_list.csv", names)
    else:
        (seed / "students_list.csv").write_bytes(list_bytes)
    _git(seed, "add", "-A")
    _git(seed, "-c", "user.name=Test", "-c", "user.email=t@example.com", "commit", "-m", "seed")
    _git(seed, "remote", "add", "origin", str(bare))
    _git(seed, "push", "-u", "origin", "main")
    return bare


class World:
    """Изолированный Teacher: bare-репозиторий + клон в ``<root>/.course-tools/work/teacher``."""

    def __init__(
        self,
        base: Path,
        names: list[str] | None = None,
        *,
        secret: str = TEST_SECRET,
        config_text: str | None = None,
        list_bytes: bytes | None = None,
    ) -> None:
        self.base = Path(base)
        self.bare = _seed_bare_teacher(
            self.base,
            DEFAULT_NAMES if names is None else names,
            secret=secret,
            config_text=config_text,
            list_bytes=list_bytes,
        )
        self.root = self.base / "src"
        self.clone = self.root / ".course-tools" / "work" / "teacher"
        TR.clone_teacher(str(self.bare), self.clone)

    def generate(self, builder=None, *extra: str) -> int:
        argv = ["generate", *extra]
        if builder is None:
            return GP.main(argv, root=self.root)
        return GP.main(argv, root=self.root, builder=builder)

    def rows(self) -> list[dict]:
        return RG.read(self.clone / "assignments.csv")


class FakeBuilder:
    """Фейковый сборщик: детерминированное дерево комплекта и manifest.seed.

    ``shift`` — таблица ``start → manifest.seed`` (по умолчанию seed == start).
    ``fail_starts``/``fail_all`` — настроенные отказы. ``calls`` — старты,
    переданные сборщику.
    """

    def __init__(
        self,
        *,
        shift: dict[int, int] | None = None,
        fail_starts=(),
        fail_all: bool = False,
        source_commit: str | None = None,
    ) -> None:
        self.shift = dict(shift or {})
        self.fail_starts = set(fail_starts)
        self.fail_all = fail_all
        self.source_commit = HEAD_COMMIT if source_commit is None else source_commit
        self.calls: list[int] = []

    def __call__(self, case_id: str, start: int, out_dir, reviewer: str):
        self.calls.append(start)
        if self.fail_all or start in self.fail_starts:
            return VR.BuildResult(False, None, f"фейковая ошибка сборки (start {start})")
        accepted = self.shift.get(start, start)
        out = Path(out_dir)
        _write_fake_build(out, case_id, accepted, start, reviewer, self.source_commit)
        manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
        return VR.BuildResult(True, manifest, None)


def _git_head_of_source() -> str:
    proc = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return proc.stdout.strip() if proc.returncode == 0 else "0" * 40


HEAD_COMMIT = _git_head_of_source()


def _write_fake_build(
    out: Path, case_id: str, accepted: int, start: int, reviewer: str, source_commit: str
) -> None:
    """Детерминированное дерево, повторяющее фактическое дерево кита (§2.4)."""
    out = Path(out)
    (out / "student" / "data").mkdir(parents=True, exist_ok=True)
    (out / "data").mkdir(exist_ok=True)
    for name in ("assignments.csv", "sessions.csv", "orders.csv"):
        blob = f"student,seed\n{name},{accepted}\n".encode("utf-8")
        (out / "data" / name).write_bytes(blob)
        (out / "student" / "data" / name).write_bytes(blob)
    plan = json.dumps({"seed": accepted, "plan": "same"}, ensure_ascii=False).encode("utf-8")
    (out / "data" / "plan.json").write_bytes(plan)
    (out / "student" / "data" / "plan.json").write_bytes(plan)
    (out / "data" / "truth.json").write_text(
        json.dumps({"seed": accepted, "truth": True}, ensure_ascii=False), encoding="utf-8"
    )
    (out / "student" / "practice.ipynb").write_bytes(_NB_BYTES)
    teacher_nb = (
        json.dumps({"cells": [{"cell_type": "markdown", "source": f"seed {accepted}"}]})
    ).encode("utf-8")
    (out / "practice.ipynb").write_bytes(teacher_nb)
    (out / "numbers.json").write_text(
        json.dumps([{"key": "seed", "value": accepted}], ensure_ascii=False), encoding="utf-8"
    )
    (out / "numbers.md").write_text(f"# Числа\n\nseed = {accepted}\n", encoding="utf-8")
    (out / "rubrics.md").write_text(f"# Рубрики\n\nseed = {accepted}\n", encoding="utf-8")
    (out / "report.md").write_text(f"# Отчёт\n\nseed = {accepted}\n", encoding="utf-8")
    for name in ("tickets.toml", "tickets.md", "assessment.md"):
        (out / name).write_text(f"practice-level {name} {accepted}\n", encoding="utf-8")
    manifest = {
        "schema": "practice-manifest/1",
        "case": {"id": case_id},
        "seed": accepted,
        "seed_override": start,
        "source": {"commit": source_commit, "dirty": False},
        "review": {"reviewer": reviewer},
        "notebook_sha256": hashlib.sha256(teacher_nb).hexdigest(),
        "student_sha256": hashlib.sha256(_NB_BYTES).hexdigest(),
    }
    (out / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


# ---------------------------------------------------------------------------
# F2-I1: детерминизм
# ---------------------------------------------------------------------------


def test_f2_i1_determinism_two_empty_teachers(tmp_path):
    """F2-I1: два generate на двух пустых Teacher → assignments (без «создано») и solutions/** равны."""
    names = ["Иван Иванов", "Пётр Петров", "Анна Сидорова"]
    first = World(tmp_path / "a", names)
    second = World(tmp_path / "b", names)
    assert first.generate(FakeBuilder()) == 0
    assert second.generate(FakeBuilder()) == 0

    def registry_without_created(world: World) -> list[dict]:
        rows = world.rows()
        for row in rows:
            assert row["создано"], "создано должно быть заполнено"
            row["создано"] = ""
        return rows

    assert registry_without_created(first) == registry_without_created(second)
    assert registry_without_created(first), "реестр не должен быть пустым"

    sol_a = _tree_bytes(first.clone / "solutions")
    sol_b = _tree_bytes(second.clone / "solutions")
    assert sol_a and sol_a == sol_b

    students_a = _tree_bytes(first.clone / "students")
    students_b = _tree_bytes(second.clone / "students")
    assert students_a == students_b


# ---------------------------------------------------------------------------
# F2-I2: уникальность seed, резерв 5100, variant ↔ каталог
# ---------------------------------------------------------------------------


def test_f2_i2_reserved_and_occupied_seeds_are_skipped(tmp_path, monkeypatch):
    """F2-I2: start=5100 занят; accepted в used_seeds → следующий старт; вариант ↔ каталог 1:1."""
    names = ["Студент Альфа", "Студент Бета", "Студент Гамма"]
    world = World(tmp_path / "w", names)
    starts = {
        CP.student_ref("Студент Альфа"): 5100,  # резервный старт → пропуск без сборки
        CP.student_ref("Студент Бета"): 2_000_000,
        CP.student_ref("Студент Гамма"): 2_000_001,  # занят seed Беты → поиск дальше
    }
    monkeypatch.setattr(
        VR, "seed_start", lambda secret, student_ref, attempt: starts[student_ref]
    )
    fake = FakeBuilder(shift={2_000_000: 2_000_001, 2_000_002: 2_000_001})
    assert world.generate(fake) == 0

    rows = world.rows()
    got = {row["фио"]: row["вариант"] for row in rows}
    assert got == {
        "Студент Альфа": "p1-5101",
        "Студент Бета": "p1-2000001",
        "Студент Гамма": "p1-2000003",
    }
    # Альфа: 5100 пропущен без сборки; Бета: start 2_000_000; Гамма: 2_000_001 занят,
    # 2_000_002 вернул занятый accepted, принят 2_000_003.
    assert fake.calls == [5101, 2_000_000, 2_000_002, 2_000_003]

    seeds: dict[int, list[str]] = {}
    for sol in sorted((world.clone / "solutions").iterdir()):
        manifest = json.loads((sol / "build-info.json").read_text(encoding="utf-8"))
        seed = manifest["seed"]
        seeds.setdefault(seed, []).append(sol.name)
        assert sol.name == f"p1-{seed}"
    assert all(len(dirs) == 1 for dirs in seeds.values()), "seed не должен повторяться"
    assert 5100 not in seeds
    assert {row["вариант"] for row in rows} == {
        sol.name for sol in (world.clone / "solutions").iterdir() if sol.is_dir()
    }


# ---------------------------------------------------------------------------
# F2-I3: независимость от состава группы
# ---------------------------------------------------------------------------


def test_f2_i3_group_independence_3_vs_70(tmp_path):
    """F2-I3: у общих студентов в списках 3 и 70 одинаковые вариант и билет."""
    common = ["Общий Студент Один", "Общий Студент Два", "Общий Студент Три"]
    names70 = common + [f"Прочий Студент {i:02d}" for i in range(1, 68)]
    assert len(names70) == 70
    small = World(tmp_path / "small", common)
    big = World(tmp_path / "big", names70)
    assert small.generate(FakeBuilder()) == 0
    assert big.generate(FakeBuilder()) == 0
    rows_small = {row["фио"]: row for row in small.rows()}
    rows_big = {row["фио"]: row for row in big.rows()}
    for name in common:
        assert rows_small[name]["вариант"] == rows_big[name]["вариант"]
        assert rows_small[name]["билет"] == rows_big[name]["билет"]
    assert len(rows_big) == 70


# ---------------------------------------------------------------------------
# F2-I4: идемпотентность
# ---------------------------------------------------------------------------


def test_f2_i4_second_generate_is_noop(tmp_path, capsys):
    """F2-I4: повторный generate → «нет изменений», commit_if_changed → None, «создано» то же."""
    world = World(tmp_path / "w", DEFAULT_NAMES)
    fake = FakeBuilder()
    assert world.generate(fake) == 0
    head_before = _head(world.bare)
    rows_before = world.rows()
    capsys.readouterr()

    assert world.generate(fake) == 0
    out = capsys.readouterr().out
    assert "нет изменений" in out
    assert len(fake.calls) == 3
    assert world.rows() == rows_before
    assert _head(world.bare) == head_before
    assert TR.commit_if_changed(world.clone, "проверочное сообщение", "") is None


# ---------------------------------------------------------------------------
# F2-I5: билет 0..30, HMAC-формула, независимость
# ---------------------------------------------------------------------------


def test_f2_i5_tickets_range_formula_independent_of_seed(tmp_path):
    """F2-I5: 70 студентов → билет p1-01…p1-30 по HMAC(ticket|p1|ref|attempt), повторы допустимы."""
    names = [f"Студент Номер {i:02d}" for i in range(1, 71)]
    world = World(tmp_path / "w", names)
    assert world.generate(FakeBuilder()) == 0
    rows = world.rows()
    assert len(rows) == 70
    for row in rows:
        ticket = row["билет"]
        assert re.fullmatch(r"p1-(0[1-9]|[12][0-9]|30)", ticket), ticket
        ref = CP.student_ref(row["фио"])
        digest = hmac.new(
            TEST_SECRET.encode("utf-8"),
            f"ticket|p1|{ref}|1".encode("utf-8"),
            hashlib.sha256,
        ).digest()
        expected = f"p1-{int.from_bytes(digest[:8], 'big') % 30 + 1:02d}"
        assert ticket == expected
        assert ticket == VR.ticket_for(TEST_SECRET, ref, 1)
        # тот же студент после generate: билет не зависит ни от used_seeds, ни от списка
        assert VR.ticket_for(TEST_SECRET, ref, 1, n_tickets=30) == ticket
        # билет — отдельная HMAC-строка, не производное от seed
        assert ticket != f"p1-{VR.seed_start(TEST_SECRET, ref, 1)}"
    assert len({row["билет"] for row in rows}) <= 30, "повторы билетов допустимы"


# ---------------------------------------------------------------------------
# F2-I6: папка студента, канонический ноутбук, состав solutions
# ---------------------------------------------------------------------------


def test_f2_i6_student_folder_exact_and_canonical_notebook(tmp_path):
    """F2-I6: students/<ФИО>/ = practice.ipynb (канонический SHA) + data×4, без README/truth."""
    names = ["Первый Студент", "Второй Студент"]
    world = World(tmp_path / "w", names)
    assert world.generate(FakeBuilder()) == 0
    for name in names:
        folder = world.clone / "students" / name
        files = sorted(p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file())
        assert set(files) == STUDENT_TREE
        assert "README.md" not in files
        assert not (folder / "data" / "truth.json").exists()
        assert _sha(folder / "practice.ipynb") == BASE.CANONICAL_STUDENT_NB_SHA256


def test_solution_tree_is_exact_constant(tmp_path):
    """§2.4: solutions/<variant>/ = 11 файлов (переименования practice.ipynb/manifest.json)."""
    world = World(tmp_path / "w", ["Один Студент"])
    assert world.generate(FakeBuilder()) == 0
    dirs = [p for p in (world.clone / "solutions").iterdir() if p.is_dir()]
    assert len(dirs) == 1
    got = {p.relative_to(dirs[0]).as_posix() for p in dirs[0].rglob("*") if p.is_file()}
    assert got == set(SOLUTION_TREE)
    assert (dirs[0] / "build-info.json").is_file()
    assert (dirs[0] / "teacher-solution.ipynb").is_file()
    assert not (dirs[0] / "manifest.json").exists()
    assert not (dirs[0] / "tickets.toml").exists()
    assert not (dirs[0] / "assessment.md").exists()
    assert not (dirs[0] / "student").exists()


# ---------------------------------------------------------------------------
# F2-I7: сеть — только git push в Teacher
# ---------------------------------------------------------------------------


def test_f2_i7_generate_no_network_with_socket_blocked(tmp_path, monkeypatch):
    """F2-I7: socket.socket → исключение; generate с локальным bare Teacher проходит."""
    world = World(tmp_path / "w", ["Первый Студент", "Второй Студент"])

    def boom(*args, **kwargs):
        raise AssertionError("generate не должен открывать сетевые сокеты")

    monkeypatch.setattr(socket, "socket", boom)
    monkeypatch.setattr(socket, "create_connection", boom)
    assert world.generate(FakeBuilder()) == 0
    assert len(world.rows()) == 2
    assert _head(world.bare) == _head(world.clone)


# ---------------------------------------------------------------------------
# N1–N4, N6, N13
# ---------------------------------------------------------------------------


def test_n1_added_student_only_new(tmp_path):
    """N1 (TC2-3): добавили 4-го → новая строка/папка только у него; чужие байты равны."""
    names = ["Иван Иванов", "Пётр Петров", "Анна Сидорова"]
    world = World(tmp_path / "w", names)
    assert world.generate(FakeBuilder()) == 0
    old_rows = {row["фио"]: dict(row) for row in world.rows()}
    old_students = _tree_bytes(world.clone / "students")
    old_solutions = _tree_bytes(world.clone / "solutions")

    new_name = "Новый Четвёртый"
    _write_list(world.clone / "students_list.csv", names + [new_name])
    assert world.generate(FakeBuilder()) == 0

    rows = world.rows()
    assert len(rows) == 4
    for row in rows[:3]:
        assert row == old_rows[row["фио"]]
    assert [row["фио"] for row in rows] == names + [new_name]
    assert rows[3]["вариант"].startswith("p1-") and rows[3]["билет"]

    new_students = _tree_bytes(world.clone / "students")
    for rel, blob in old_students.items():
        assert new_students[rel] == blob
    assert f"{new_name}/practice.ipynb" in new_students
    for rel, blob in old_solutions.items():
        assert _tree_bytes(world.clone / "solutions")[rel] == blob
    assert len([p for p in (world.clone / "solutions").iterdir() if p.is_dir()]) == 4


def test_n2_removed_student_is_kept_and_warned(tmp_path, capsys):
    """N2 (В-10): удалённый из списка студент не удаляется; предупреждение; rc 0."""
    names = ["Иван Иванов", "Пётр Петров", "Анна Сидорова"]
    world = World(tmp_path / "w", names)
    assert world.generate(FakeBuilder()) == 0
    capsys.readouterr()
    _write_list(world.clone / "students_list.csv", names[:2])
    assert world.generate(FakeBuilder()) == 0
    out = capsys.readouterr().out
    assert f"в реестре есть, в списке нет: {names[2]}" in out
    assert len(world.rows()) == 3
    assert (world.clone / "students" / names[2] / "practice.ipynb").is_file()
    assert any(
        d.is_dir() and d.name == next(r["вариант"] for r in world.rows() if r["фио"] == names[2])
        for d in (world.clone / "solutions").iterdir()
    )


def test_n3_empty_list_rc2_no_commit(tmp_path, capsys):
    """N3: пустой список (только заголовок) → rc 2, «список студентов пуст», 0 коммитов."""
    world = World(tmp_path / "w", [])
    head_before = _head(world.bare)
    fake = FakeBuilder()
    assert world.generate(fake) == 2
    captured = capsys.readouterr()
    assert "список студентов пуст" in captured.err + captured.out
    assert fake.calls == []
    assert _head(world.bare) == head_before
    assert not (world.clone / "assignments.csv").exists()


@pytest.mark.parametrize(
    "pair",
    [
        ("Иванов Иван", "Иванов  Иван"),
        ("Иванов-Иван", "Иванов Иван"),
        ("Иванов Иван", "Иванов Иван"),
    ],
)
def test_n4_duplicates_rc2_both_lines(tmp_path, capsys, pair):
    """N4 (T6A.3): дубликат по student_ref или student_slug → rc 2, обе строки, 0 коммитов."""
    world = World(tmp_path / "w", list(pair))
    head_before = _head(world.bare)
    fake = FakeBuilder()
    assert world.generate(fake) == 2
    captured = capsys.readouterr()
    text = captured.err + captured.out
    assert "дубликат" in text
    assert "2" in text and "3" in text
    assert fake.calls == []
    assert _head(world.bare) == head_before
    assert not (world.clone / "assignments.csv").exists()
    with pytest.raises(SL.StudentListError) as excinfo:
        SL.read(world.clone / "students_list.csv")
    assert set(excinfo.value.lines) == {2, 3}


def test_n6_all_builds_fail_then_retry(tmp_path, capsys):
    """N6 (TC2-4): все старты падают → «сбой» + причина, rc 1, коммит; следующий запуск перепробует."""
    names = ["Первый Студент", "Второй Студент"]
    world = World(tmp_path / "w", names)
    head_before = _head(world.bare)
    failing = FakeBuilder(fail_all=True)
    assert world.generate(failing) == 1
    out = capsys.readouterr().out
    assert "сбой" in out
    assert "фейковая ошибка сборки" in out
    rows = world.rows()
    assert len(rows) == 2
    for row in rows:
        assert row["вариант"] == ""
        assert re.fullmatch(r"p1-(0[1-9]|[12][0-9]|30)", row["билет"])
        assert row["примечание"].startswith("сбой: ")
        assert row["создано"]
    assert len(failing.calls) == 2 * 40
    assert _head(world.bare) != head_before, "коммит со строками сбоя должен быть"

    tickets_before = [row["билет"] for row in rows]
    created_before = [row["создано"] for row in rows]
    working = FakeBuilder()
    assert world.generate(working) == 0
    rows_after = world.rows()
    assert [row["билет"] for row in rows_after] == tickets_before
    assert [row["создано"] for row in rows_after] == created_before
    for row in rows_after:
        assert row["вариант"].startswith("p1-")
        assert row["примечание"] == ""
    assert len(working.calls) >= 2


@pytest.mark.parametrize("bad", ["a/b", "CON", "имя.", "я" * 81])
def test_n13_invalid_folder_name_rc2_with_line_number(tmp_path, capsys, bad):
    """N13: недопустимое имя папки (a/b, CON, имя., 81 символ) → rc 2 и номер строки."""
    world = World(tmp_path / "w", ["Хороший Студент", bad])
    head_before = _head(world.bare)
    fake = FakeBuilder()
    assert world.generate(fake) == 2
    captured = capsys.readouterr()
    text = captured.err + captured.out
    assert "строка 3" in text
    assert "недопустимое имя папки" in text
    assert fake.calls == []
    assert _head(world.bare) == head_before
    assert not (world.clone / "assignments.csv").exists()


# ---------------------------------------------------------------------------
# Входные ошибки: practice, заголовок реестра, конфиг
# ---------------------------------------------------------------------------


def test_unknown_practice_rc2(tmp_path, capsys):
    """--practice пока только П1; иное → rc 2."""
    world = World(tmp_path / "w", DEFAULT_NAMES)
    head_before = _head(world.bare)
    fake = FakeBuilder()
    assert GP.main(["generate", "--practice", "П2"], root=world.root, builder=fake) == 2
    captured = capsys.readouterr()
    assert "П1" in captured.err + captured.out
    assert fake.calls == []
    assert _head(world.bare) == head_before


def test_foreign_registry_header_rc2(tmp_path, capsys):
    """Чужой заголовок assignments.csv → rc 2 с объяснением, ничего не записано."""
    world = World(tmp_path / "w", DEFAULT_NAMES)
    (world.clone / "assignments.csv").write_text("чужой,заголовок\n1,2\n", encoding="utf-8-sig")
    head_before = _head(world.bare)
    fake = FakeBuilder()
    assert world.generate(fake) == 2
    captured = capsys.readouterr()
    assert "assignments.csv" in captured.err
    assert "заголовок" in captured.err
    assert fake.calls == []
    assert _head(world.bare) == head_before
    assert not (world.clone / "solutions").exists()


def test_course_config_errors(tmp_path):
    """course_config.load: нет файла, не TOML, схема, пустой secret, нет П1, плохое окно."""
    template = (SITE / "teacher_setup" / "course_config.toml").read_text(encoding="utf-8")
    path = tmp_path / "course_config.toml"

    with pytest.raises(CC.ConfigError):
        CC.load(tmp_path / "missing.toml")

    path.write_text(template, encoding="utf-8")
    with pytest.raises(CC.ConfigError) as excinfo:
        CC.load(path)
    assert "запустите setup" in str(excinfo.value)

    path.write_text("schema = [", encoding="utf-8")
    with pytest.raises(CC.ConfigError):
        CC.load(path)

    path.write_text(
        template.replace('schema = "course-config/1"', 'schema = "course-config/2"'),
        encoding="utf-8",
    )
    with pytest.raises(CC.ConfigError):
        CC.load(path)

    path.write_text(
        template.replace('id = "П1"', 'id = "П2"').replace(
            'secret = ""', f'secret = "{TEST_SECRET}"'
        ),
        encoding="utf-8",
    )
    with pytest.raises(CC.ConfigError):
        CC.load(path)

    path.write_text(
        template.replace(
            'window_start = "2027-01-16T10:00:00"', 'window_start = "вчера"'
        ).replace('secret = ""', f'secret = "{TEST_SECRET}"'),
        encoding="utf-8",
    )
    with pytest.raises(CC.ConfigError) as excinfo:
        CC.load(path)
    assert "window_start" in str(excinfo.value)


def test_course_config_load_ok(tmp_path):
    """course_config.load: поля датакласса, aware-времена в timezone конфига, значения по умолчанию."""
    path = tmp_path / "course_config.toml"
    path.write_text(_config_with_secret(), encoding="utf-8")
    cfg = CC.load(path)
    assert cfg.course == "aith2027"
    assert cfg.timezone == "Europe/Moscow"
    assert cfg.teacher_repo.endswith("Teacher-version.git")
    assert cfg.student_repo
    assert cfg.allow_public_student_repo is True
    assert cfg.secret == TEST_SECRET
    assert cfg.max_start_tries == 40
    practice = cfg.practice()
    assert (practice.id, practice.case_id, practice.version, practice.tickets) == (
        "П1", "p1-clt-delta-ecom", 1, 30,
    )
    assert practice.ticket_window_start.utcoffset() == timedelta(hours=3)
    assert practice.ticket_window_minutes == 10
    assert practice.case_issue_at.utcoffset() == timedelta(hours=3)
    assert practice.case_deadline_hours == 8

    empty = CC.load(path, require_secret=False)
    assert empty.secret == TEST_SECRET
    template = tmp_path / "tpl.toml"
    template.write_text(
        (SITE / "teacher_setup" / "course_config.toml").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    assert CC.load(template, require_secret=False).secret == ""


# ---------------------------------------------------------------------------
# students_list / registry unit
# ---------------------------------------------------------------------------


def test_students_list_bom_crlf_comments_and_line_numbers(tmp_path):
    """BOM/CRLF, # комментарии, пустые строки; номера строк — физические строки файла."""
    path = tmp_path / "students_list.csv"
    body = (
        "# комментарий\n"
        "ФИО,группа,примечание\n"
        "\n"
        "# ещё комментарий\n"
        "Иванов Иван,Г-1,\n"
        "Петров Пётр,,\n"
    )
    path.write_bytes(b"\xef\xbb\xbf" + body.replace("\n", "\r\n").encode("utf-8"))
    rows = SL.read(path)
    assert [(r.name, r.group, r.note) for r in rows] == [
        ("Иванов Иван", "Г-1", ""),
        ("Петров Пётр", "", ""),
    ]
    assert [r.line_no for r in rows] == [5, 6]
    assert rows[0].student_ref == "иванов иван"
    assert rows[0].slug == "иванов-иван"


def test_students_list_only_fio_column_is_enough(tmp_path):
    """Обязательна только колонка ФИО; группа/примечание необязательны."""
    path = tmp_path / "students_list.csv"
    path.write_text("ФИО\nЁлкина Анна\n", encoding="utf-8")
    rows = SL.read(path)
    assert [(r.name, r.group, r.note, r.student_ref) for r in rows] == [
        ("Ёлкина Анна", "", "", "елкина анна")
    ]


def test_registry_columns_and_roundtrip(tmp_path):
    """B.3: 22 колонки в фиксированном порядке; запись — BOM, LF; чтение — обратно."""
    assert len(RG.REGISTRY_COLUMNS) == 22
    assert RG.REGISTRY_COLUMNS[0] == "фио"
    assert RG.REGISTRY_COLUMNS[-1] == "примечание"
    path = tmp_path / "assignments.csv"
    assert RG.read(path) == []
    rows = [
        {"фио": "Иванов Иван", "практика": "П1", "попытка": "1", "вариант": "p1-5103",
         "билет": "p1-17", "создано": "2026-12-27T17:00:00+03:00"},
    ]
    RG.write(path, rows)
    blob = path.read_bytes()
    assert blob.startswith(b"\xef\xbb\xbf")
    assert b"\r\n" not in blob
    assert blob.count(b"\n") == 2
    got = RG.read(path)
    assert got[0]["фио"] == "Иванов Иван"
    assert got[0]["билет"] == "p1-17"
    assert set(got[0]) == set(RG.REGISTRY_COLUMNS)
    assert got[0]["примечание"] == ""

    found = RG.find(got, "иванов  иван", "П1", 1)
    assert found is got[0]
    assert RG.find(got, "Иванов Иван", "П1", 2) is None
    new_row = RG.upsert(got, "Петров Пётр", "П1", 1, вариант="p1-7", билет="p1-01")
    assert new_row is got[1]
    assert RG.upsert(got, "Петров Пётр", "П1", 1, примечание="x") is new_row
    assert new_row["примечание"] == "x"
    assert new_row["вариант"] == "p1-7"


# ---------------------------------------------------------------------------
# setup
# ---------------------------------------------------------------------------


def test_setup_templates_secret_cache_and_commit(tmp_path, capsys):
    """setup: шаблоны байт-в-байт, secret 64 hex (не печатается), коммит+push, кэш; повтор → без коммита."""
    base = tmp_path / "w"
    base.mkdir(parents=True)
    bare = base / "teacher.git"
    _run(["git", "init", "--bare", "-b", "main", str(bare)])
    root = base / "src"
    assert GP.main(["setup", "--teacher-repo", str(bare)], root=root) == 0
    out = capsys.readouterr()
    assert "заполните students_list.csv, проверьте course_config.toml" in out.out

    clone = root / ".course-tools" / "work" / "teacher"
    assert (clone / "students_list.csv").read_bytes() == (
        SITE / "teacher_setup" / "students_list.csv"
    ).read_bytes()
    template_bytes = (SITE / "teacher_setup" / "course_config.toml").read_bytes()
    got_bytes = (clone / "course_config.toml").read_bytes()
    assert got_bytes != template_bytes
    cfg = CC.load(clone / "course_config.toml")
    assert len(cfg.secret) == 64 and re.fullmatch(r"[0-9a-f]{64}", cfg.secret)
    assert cfg.secret not in out.out and cfg.secret not in out.err

    # Изменилась только строка secret (значение), комментарии и остальные байты — те же.
    tpl_lines = template_bytes.splitlines(keepends=True)
    got_lines = got_bytes.splitlines(keepends=True)
    assert len(tpl_lines) == len(got_lines)
    changed = [(a, b) for a, b in zip(tpl_lines, got_lines) if a != b]
    assert len(changed) == 1
    old_line, new_line = changed[0]
    assert old_line.startswith(b'secret = ""')
    assert new_line.startswith(f'secret = "{cfg.secret}"'.encode("utf-8"))
    assert new_line.split(b"#", 1)[1] == old_line.split(b"#", 1)[1]

    cache = json.loads((root / ".course-tools" / "teacher.json").read_text(encoding="utf-8"))
    assert cache["teacher_repo"] == str(bare)
    parsed = datetime.fromisoformat(cache["setup_at"])
    assert parsed.tzinfo is not None
    assert parsed.utcoffset() == timedelta(hours=3)

    # Коммит: автор Course tools, сообщение по брифу, имя преподавателя в теле.
    author = _git(clone, "log", "-1", "--format=%an|%ae").stdout.strip()
    assert author == "Course tools|course-tools@users.noreply.github.com"
    subject = _git(clone, "log", "-1", "--format=%s").stdout.strip()
    assert subject.startswith("Выдача П1: инициализация курса (")
    assert subject.endswith(")")
    body = _git(clone, "log", "-1", "--format=%B").stdout
    teacher_name = _git(clone, "config", "user.name", check=False).stdout.strip()
    if teacher_name:
        assert f"Преподаватель: {teacher_name}" in body
    assert _head(bare) == _head(clone)

    # Повторный setup: коммита нет, secret и push-состояние те же.
    head_before = _head(bare)
    assert GP.main(["setup", "--teacher-repo", str(bare)], root=root) == 0
    out2 = capsys.readouterr()
    assert "нет изменений" in out2.out
    assert CC.load(clone / "course_config.toml").secret == cfg.secret
    assert _head(bare) == head_before
    assert (root / ".course-tools" / "teacher.json").is_file()


def test_setup_existing_clone_of_other_repo_is_rejected(tmp_path, capsys):
    """setup: каталог .course-tools/work/teacher — клон другого URL → rc 2, ничего не портим."""
    world = World(tmp_path / "a", DEFAULT_NAMES)
    other_bare = _seed_bare_teacher(tmp_path / "b", ["Другой Студент"])
    head_before = _head(world.bare)
    tree_before = _tree_bytes(world.clone)
    assert GP.main(["setup", "--teacher-repo", str(other_bare)], root=world.root) == 2
    captured = capsys.readouterr()
    assert "другого репозитория" in captured.err
    assert _head(world.bare) == head_before
    assert _tree_bytes(world.clone) == tree_before


# ---------------------------------------------------------------------------
# --dry-run и заглушки
# ---------------------------------------------------------------------------


def test_dry_run_prints_plan_and_writes_nothing(tmp_path, capsys):
    """--dry-run: план и старты seed на экране; ни файлов, ни коммитов, ни вызовов сборщика."""
    world = World(tmp_path / "w", DEFAULT_NAMES)
    snapshot = _tree_bytes(world.clone)
    head_before = _head(world.bare)
    fake = FakeBuilder()
    assert GP.main(["generate", "--dry-run"], root=world.root, builder=fake) == 0
    out = capsys.readouterr().out
    assert "старт seed" in out
    assert "→" in out
    for name in DEFAULT_NAMES:
        assert name in out
    assert fake.calls == []
    assert _head(world.bare) == head_before
    assert _tree_bytes(world.clone) == snapshot
    assert not (world.clone / "assignments.csv").exists()
    assert not (world.root / ".course-tools" / "work" / "builds").exists()


def test_dry_run_after_generate_shows_existing(tmp_path, capsys):
    """--dry-run после generate: существующие варианты, без «старт seed»."""
    world = World(tmp_path / "w", DEFAULT_NAMES)
    assert world.generate(FakeBuilder()) == 0
    capsys.readouterr()
    assert GP.main(["generate", "--dry-run"], root=world.root, builder=FakeBuilder()) == 0
    out = capsys.readouterr().out
    assert "старт seed" not in out
    for name in DEFAULT_NAMES:
        assert name in out


@pytest.mark.parametrize(
    ("argv", "phase"),
    [
        (["publish"], "фазе 4"),
        (["publish", "--component", "ticket"], "фазе 4"),
        (["status"], "фазе 5A"),
        (["verify"], "фазе 3+6"),
    ],
)
def test_stubs_return_rc2_and_phase_text(argv, phase, capsys):
    """Заглушки publish/status/verify: rc 2 и текст «реализуется в фазе N»."""
    assert GP.main(argv) == 2
    out = capsys.readouterr().out
    assert "реализуется в фазе" in out
    assert phase in out


# ---------------------------------------------------------------------------
# Пересборка с тем же seed (P-Inv 14) и «кит изменился»
# ---------------------------------------------------------------------------


def test_existing_variant_rebuilt_with_same_seed_and_kit_changed_note(tmp_path, capsys):
    """§2.5.1: manifest с другим seed → пересборка с тем же seed; source.commit сменился → примечание."""
    world = World(tmp_path / "w", ["Один Студент", "Второй Студент"])
    old_fake = FakeBuilder(source_commit="0" * 40)
    assert world.generate(old_fake) == 0
    rows = world.rows()
    variant = rows[0]["вариант"]
    seed = VR.variant_seed(variant)
    info = world.clone / "solutions" / variant / "build-info.json"
    manifest = json.loads(info.read_text(encoding="utf-8"))
    manifest["seed"] = seed + 1  # «не тот seed» → ветка пересборки с прежним variant
    info.write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    capsys.readouterr()

    new_fake = FakeBuilder()
    assert world.generate(new_fake) == 0
    out = capsys.readouterr().out
    assert "кит изменился" in out
    assert new_fake.calls == [seed], "пересобрать с тем же seed, без поиска нового"

    rows_after = world.rows()
    assert rows_after[0]["вариант"] == variant
    assert rows_after[0]["примечание"] == "кит изменён при пересборке"
    assert rows_after[1]["примечание"] == ""
    rebuilt = json.loads(info.read_text(encoding="utf-8"))
    assert rebuilt["seed"] == seed
    assert _sha(world.clone / "solutions" / variant / "teacher-solution.ipynb") == rebuilt[
        "notebook_sha256"
    ]


def test_existing_variant_is_reused_as_is(tmp_path):
    """§2.5.1: manifest с тем же seed → использовать как есть (сборщик не вызывается)."""
    world = World(tmp_path / "w", DEFAULT_NAMES)
    assert world.generate(FakeBuilder()) == 0
    again = FakeBuilder()
    assert world.generate(again) == 0
    assert again.calls == []


# ---------------------------------------------------------------------------
# R2 M1 (P-Inv 1): used_seeds из реестра и запрет перезаписи solutions/<variant>
# ---------------------------------------------------------------------------


def test_r2_m1_registry_seed_blocks_new_student_and_same_row_rebuilds(
    tmp_path, monkeypatch
):
    """R2 M1 (P-Inv 1): строка A с p1-X без build-info + новый B, фейк принимает X.

    X из колонки «вариант» реестра входит в used_seeds → B пропускает X
    (старт X не собирается) и получает другой seed; A пересобирается в свой X
    (ветка пересборки той же строки — перезапись разрешена).
    """
    world = World(tmp_path / "w", ["Строка А"])
    assert world.generate(FakeBuilder()) == 0
    rows = world.rows()
    variant_a = rows[0]["вариант"]
    x = VR.variant_seed(variant_a)
    info_a = world.clone / "solutions" / variant_a / "build-info.json"
    info_a.unlink()  # A: p1-X в реестре есть, build-info.json нет

    _write_list(world.clone / "students_list.csv", ["Строка А", "Новый Б"])
    original_seed_start = VR.seed_start

    def patched_seed_start(secret, student_ref, attempt):
        if student_ref == CP.student_ref("Новый Б"):
            return x  # B стартует с занятого X (как «фейк принимает X»)
        return original_seed_start(secret, student_ref, attempt)

    monkeypatch.setattr(VR, "seed_start", patched_seed_start)

    fake = FakeBuilder()
    assert world.generate(fake) == 0
    by_name = {row["фио"]: row for row in world.rows()}
    assert by_name["Строка А"]["вариант"] == variant_a == f"p1-{x}"
    assert by_name["Новый Б"]["вариант"] == f"p1-{x + 1}"
    assert by_name["Новый Б"]["вариант"] != f"p1-{x}"

    # A пересобран в X: build-info восстановлен; B получил X+1.
    assert json.loads(info_a.read_text(encoding="utf-8"))["seed"] == x
    info_b = world.clone / "solutions" / f"p1-{x + 1}" / "build-info.json"
    assert json.loads(info_b.read_text(encoding="utf-8"))["seed"] == x + 1
    # X собирался только для пересборки A; для B старт X пропущен (в used_seeds)
    assert fake.calls == [x, x + 1]


def test_r2_m1_partial_solution_dir_is_not_overwritten(tmp_path, monkeypatch, capsys):
    """R2 M1 (P-Inv 1): чужой частичный solutions/p1-X без build-info и строки → B на X → сбой rc 1.

    Каталог не тронут побайтно (нет перезаписи/удаления), в реестре строка
    «сбой: solutions/p1-X уже существует», вариант пуст, билет присвоен.
    """
    x = 2_500_000
    world = World(tmp_path / "w", ["Студент Б"])
    partial = world.clone / "solutions" / f"p1-{x}"
    (partial / "data").mkdir(parents=True)
    (partial / "notes.txt").write_bytes(b"chuzhoy partial solution")
    (partial / "data" / "truth.json").write_bytes(b'{"seed": 1}')
    snapshot = _tree_bytes(world.clone / "solutions")
    head_before = _head(world.bare)

    monkeypatch.setattr(VR, "seed_start", lambda secret, student_ref, attempt: x)
    fake = FakeBuilder()
    assert world.generate(fake) == 1
    out = capsys.readouterr().out
    assert f"сбой: solutions/p1-{x} уже существует" in out
    assert fake.calls == [x]

    rows = world.rows()
    assert len(rows) == 1
    assert rows[0]["вариант"] == ""
    assert rows[0]["билет"], "билет присваивается и при сбое"
    assert rows[0]["примечание"] == f"сбой: solutions/p1-{x} уже существует"
    assert _head(world.bare) != head_before, "коммит со строкой сбоя должен быть"
    assert _tree_bytes(world.clone / "solutions") == snapshot, "каталог не должен измениться"


# ---------------------------------------------------------------------------
# Медленные тесты — реальные сборки кита (запускает тестер)
# ---------------------------------------------------------------------------


@pytest.mark.slow
def test_tc2_1_real_generate_three_and_repeat(tmp_path, capsys):
    """TC2-1/TC2-2: 3 ФИО, пустой Teacher → реальные сборки, дерево, коммит, повтор без коммита."""
    base = tmp_path / "w"
    base.mkdir(parents=True)
    bare = base / "teacher.git"
    _run(["git", "init", "--bare", "-b", "main", str(bare)])
    root = base / "src"
    assert GP.main(["setup", "--teacher-repo", str(bare)], root=root) == 0
    capsys.readouterr()

    started = time.perf_counter()
    rc = GP.main(["generate"], root=root)  # настоящий variants.run_build
    elapsed = time.perf_counter() - started
    captured = capsys.readouterr()
    assert rc == 0, captured.out[-3000:] + captured.err[-3000:]
    timing_lines = [f"TC2-1: generate 3 студентов реальными сборками — {elapsed:.1f} c"]

    clone = root / ".course-tools" / "work" / "teacher"
    rows = RG.read(clone / "assignments.csv")
    assert len(rows) == 3
    variants = [row["вариант"] for row in rows]
    assert all(re.fullmatch(r"p1-\d+", v) for v in variants), variants
    assert len(set(variants)) == 3
    for row in rows:
        assert re.fullmatch(r"p1-(0[1-9]|[12][0-9]|30)", row["билет"])
        created = datetime.fromisoformat(row["создано"])
        assert created.utcoffset() == timedelta(hours=3)

    assert sorted(p.name for p in (clone / "solutions").iterdir()) == sorted(variants)
    for variant in variants:
        sol = clone / "solutions" / variant
        got = {p.relative_to(sol).as_posix() for p in sol.rglob("*") if p.is_file()}
        assert got == set(SOLUTION_TREE), (variant, got ^ set(SOLUTION_TREE))
        manifest = json.loads((sol / "build-info.json").read_text(encoding="utf-8"))
        assert manifest["seed"] == VR.variant_seed(variant)
        assert manifest["seed"] != BASE.CANONICAL_SEED
        teacher_sha = _sha(sol / "teacher-solution.ipynb")
        assert teacher_sha == manifest["notebook_sha256"]
        cells = json.loads((sol / "teacher-solution.ipynb").read_text(encoding="utf-8"))["cells"]
        assert len(cells) == 34
        # ВНИМАНИЕ: teacher-solution зависит от seed (F1-I9), поэтому НЕ равен
        # CANONICAL_TEACHER_NB_SHA256 (тот — для seed 5100, который не назначается).
        assert teacher_sha != BASE.CANONICAL_TEACHER_NB_SHA256
        timing_lines.append(f"TC2-1: {variant} teacher-solution sha256={teacher_sha}")

    for row in rows:
        folder = clone / "students" / row["фио"]
        files = {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()}
        assert files == set(STUDENT_TREE)
        assert _sha(folder / "practice.ipynb") == BASE.CANONICAL_STUDENT_NB_SHA256
        assert not (folder / "data" / "truth.json").exists()

    author = _git(clone, "log", "-1", "--format=%an|%ae").stdout.strip()
    assert author == "Course tools|course-tools@users.noreply.github.com"
    subject = _git(clone, "log", "-1", "--format=%s").stdout.strip()
    assert subject.startswith("Выдача П1: подготовлено 3 вариантов (")
    assert _head(bare) == _head(clone)

    # TC2-2: повторный generate — без сборок и коммита.
    head_before = _head(bare)
    started = time.perf_counter()
    assert GP.main(["generate"], root=root) == 0
    repeat_elapsed = time.perf_counter() - started
    out = capsys.readouterr().out
    assert "нет изменений" in out
    assert _head(bare) == head_before
    timing_lines.append(f"TC2-2: повторный generate — {repeat_elapsed:.2f} c, коммита нет")
    for line in timing_lines:
        print(line)


@pytest.mark.slow
def test_tc2_5_seventy_students_real_builds_under_threshold(tmp_path, capsys):
    """TC2-5: 70 студентов, реальные сборки → ≤ 30 мин; среднее число сборок/студента в лог."""
    names = [f"Студент Потока {i:02d}" for i in range(1, 71)]
    world = World(tmp_path / "w", names)
    calls: list[int] = []

    def counting_builder(case_id, start, out_dir, reviewer):
        calls.append(start)
        return VR.run_build(case_id, start, out_dir, reviewer)

    started = time.perf_counter()
    rc = world.generate(counting_builder)
    elapsed = time.perf_counter() - started
    captured = capsys.readouterr()
    average = len(calls) / 70
    print(
        f"TC2-5: 70 студентов — {elapsed:.1f} c ({elapsed / 60:.1f} мин), "
        f"сборок {len(calls)}, в среднем {average:.2f} на студента"
    )
    assert rc == 0, captured.out[-3000:] + captured.err[-3000:]
    assert elapsed <= 1800, f"TC2-5: {elapsed:.1f} c > 30 мин"
    rows = RG.read(world.clone / "assignments.csv")
    assert len(rows) == 70
    assert all(row["вариант"].startswith("p1-") for row in rows)
    assert all(row["примечание"] == "" for row in rows)
    seeds = set()
    for sol in (world.clone / "solutions").iterdir():
        manifest = json.loads((sol / "build-info.json").read_text(encoding="utf-8"))
        seeds.add(manifest["seed"])
    assert len(seeds) == 70 and BASE.CANONICAL_SEED not in seeds
