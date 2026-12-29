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

# Канонический student-ноутбук (10437 байт, sha256 = CANONICAL_STUDENT_NB_SHA256, /4, P1-04):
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
