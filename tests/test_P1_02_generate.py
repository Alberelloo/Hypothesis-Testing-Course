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


import p1_02_fake_builder as FB  # noqa: E402
from p1_02_fake_builder import (  # noqa: E402
    DEFAULT_NAMES,
    HEAD_COMMIT,
    STUDENT_TREE,
    TEST_SECRET,
    FakeBuilder,
    World,
    _config_with_secret,
    _git,
    _head,
    _run,
    _seed_bare_teacher,
    _sha,
    _tree_bytes,
    _write_list,
)


def _load(name: str):
    """Загрузка модуля site/ по пути (site — не пакет), общий кэш с publish-тестами."""
    return FB.load_site_module(name)


CP = _load("course_paths")
SL = _load("students_list")
CC = _load("course_config")
RG = _load("registry")
VR = _load("variants")
TR = _load("teacher_repo")
BV = _load("build_versions")
GP = _load("generate_and_publish")

SOLUTION_TREE = frozenset(BV.SOLUTION_FILES)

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


def test_status_without_clone_and_publish_requires_component(tmp_path, capsys):
    """5A: status без клона Teacher → rc 2; publish без --component → rc 2 и подсказка."""
    assert GP.main(["status"], root=tmp_path / "root") == 2
    captured = capsys.readouterr()
    assert "нет клона Teacher" in captured.out + captured.err
    assert "реализуется в фазе" not in captured.out + captured.err

    assert GP.main(["publish"]) == 2
    out = capsys.readouterr().out
    assert "укажите --component: ticket | case | all | materials" in out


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
        # P1-07: число ячеек — не инвариант; teacher — «аналитик в ноутбуке» с solution-ячейками
        assert len(cells) > 8 and any(
            ((c.get("metadata") or {}).get("practice") or {}).get("role") == "solution" for c in cells)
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
