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
    "data/orders.csv",
    "data/plan.json",
    "data/users.csv",
    "data/visitors.csv",
})

# Канонический student-ноутбук (sha256 = CANONICAL_STUDENT_NB_SHA256, /4, P1-05-3):
# одинаков при любом seed (F2-I6). Сжат zlib+base64, чтобы фейковый сборщик
# писал настоящий канонический ноутбук без реальной сборки.
_NB_B64 = (
    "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"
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
    for name in ("visitors.csv", "users.csv", "orders.csv"):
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
