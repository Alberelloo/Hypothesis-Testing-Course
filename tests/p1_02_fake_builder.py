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

# Канонический student-ноутбук (10744 байт, sha256 = CANONICAL_STUDENT_NB_SHA256, /4, P1-03):
# одинаков при любом seed (F2-I6). Сжат zlib+base64, чтобы фейковый сборщик
# писал настоящий канонический ноутбук без реальной сборки.
_NB_B64 = (
    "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"
    "+g=="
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
