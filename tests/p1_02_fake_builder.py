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

# Канонический student-ноутбук (sha256 = CANONICAL_STUDENT_NB_SHA256, /4, P1-07-3):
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
