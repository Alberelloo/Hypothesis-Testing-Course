"""Общие фикстуры быстрых тестов P1-02: фейковый сборщик, World, bare-репозитории.

Вынесено из tests/test_P1_02_generate.py (бриф волны 3): используют и
test_P1_02_generate.py, и test_P1_02_publish.py. Константа SOLUTION_FILES
живёт в site/build_versions.py (один источник правды состава solutions/).
"""
from __future__ import annotations

import base64
import hashlib
import importlib.util
import json
import subprocess
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
if str(SITE) not in sys.path:
    sys.path.insert(0, str(SITE))

import p1_02_baseline as BASE  # noqa: E402


def load_site_module(name: str):
    """Загрузить site/<name>.py по пути (site — не пакет; кэшируем в sys.modules)."""
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, SITE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


CP = load_site_module("course_paths")
SL = load_site_module("students_list")
CC = load_site_module("course_config")
RG = load_site_module("registry")
VR = load_site_module("variants")
TR = load_site_module("teacher_repo")
GP = load_site_module("generate_and_publish")


TEST_SECRET = "0123456789abcdef" * 4  # 64 hex, как token_hex(32)
DEFAULT_NAMES = ["Иванов Иван Иванович", "Петров Пётр Петрович", "Сидорова Анна Сергеевна"]
STUDENT_TREE = frozenset({
    "practice.ipynb",
    "data/assignments.csv",
    "data/orders.csv",
    "data/plan.json",
    "data/sessions.csv",
})

# Канонический student-ноутбук (10748 байт, sha256 = CANONICAL_STUDENT_NB_SHA256, /4, P1-03):
# одинаков при любом seed (F2-I6). Сжат zlib+base64, чтобы фейковый сборщик
# писал настоящий канонический ноутбук без реальной сборки.
_NB_B64 = (
    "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"
    "Lt279F8W9EVb"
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
