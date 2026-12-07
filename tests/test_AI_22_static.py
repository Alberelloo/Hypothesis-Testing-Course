"""Тесты AI-22 (specs/AI-22.md): INV-22-5 (без хардкода и assert) и INV-22-6 (границы правок)."""
import ast
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "ai-track" / "engine"
BASE = "d74dd70"
ALLOWED_NUMBERS = {0, 1, 2, 4}
FORBIDDEN = ("1. Дизайн", "learning_mindset", "importlib")


def _core_files():
    files = sorted(ENGINE.glob("*.py"))
    assert files, "нет модулей ядра"
    return files


def _seed_bits_constant(tree):
    """Узел литерала 63 в присваивании `SEED_BITS = 63` (единственное исключение)."""
    for node in tree.body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name) and node.targets[0].id == "SEED_BITS"):
            return node.value
    return None


def test_inv_22_5_no_assert_no_hardcode():
    problems = []
    for path in _core_files():
        src = path.read_text(encoding="utf-8")
        tree = ast.parse(src)
        allowed_node = _seed_bits_constant(tree) if path.name == "seeds.py" else None
        for node in ast.walk(tree):
            if isinstance(node, ast.Assert):
                problems.append(f"{path.name}:{node.lineno}: assert")
            if (isinstance(node, ast.Constant) and type(node.value) in (int, float)
                    and node.value not in ALLOWED_NUMBERS and node is not allowed_node):
                problems.append(f"{path.name}:{node.lineno}: литерал {node.value!r}")
        for s in FORBIDDEN:
            if s in src:
                problems.append(f"{path.name}: строка {s!r}")
    seeds_tree = ast.parse((ENGINE / "seeds.py").read_text(encoding="utf-8"))
    node = _seed_bits_constant(seeds_tree)
    assert node is not None and isinstance(node, ast.Constant) and node.value == 63
    assert not problems, "\n".join(problems)


def _git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], check=True, capture_output=True,
                          text=True).stdout


def _allowed(path):
    # specs/AI-22…24.md включены в коммит AI-22a по указанию формана (спеки ещё не были закоммичены).
    # Отчёты тестера и ревьюера AI-22 закоммичены с префиксом AI-22 (решение формана 2, specs/AI-22.md).
    return (path.startswith("ai-track/engine/") or path.startswith("tests/test_AI_22")
            or path == "docs/PROGRESS.md" or path in {"specs/AI-22.md", "specs/AI-23.md", "specs/AI-24.md"}
            or re.fullmatch(r"reports/(tester|reviewer)-AI-22[a-z]?\.md", path) is not None)


def test_inv_22_6_scope():
    problems = []
    for line in _git("diff", "--name-status", f"{BASE}..HEAD", "--", "tests/").splitlines():
        status, path = line.split("\t", 1)
        if path.startswith("tests/test_AI_22") and status != "A":
            problems.append(f"{status} {path}")
    commits = _git("log", "--format=%H", "-E", "--grep=^AI-22[a-z]?:", f"{BASE}..HEAD").split()
    for sha in commits:
        for line in _git("show", "--name-status", "--format=", sha).splitlines():
            status, path = line.split("\t")[0], line.split("\t")[-1]
            if not _allowed(path):
                problems.append(f"{sha[:7]}: {status} {path}")
    assert not problems, "\n".join(problems)
