"""Тесты Q18: таймаут вложенного не-slow набора в test_B17c INV-6 (1800 -> 5400 с). INV-1…INV-4 из specs/Q18.md.

- Коммиты задачи — тема начинается с «Q18:» (фильтр по %s, не --grep). Q18_BASE — родитель первого такого коммита,
  меняющего tests/test_B17c.py; REV = env Q18_REV или HEAD. Модули тестов друг друга не импортируют.
- Файлы читаются через git show REV:path.
"""
import ast
import fnmatch
import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
B17C = "tests/test_B17c.py"
FUNC = "test_inv_6_slow_full_not_slow_suite_green_without_this_file"
ALLOWED = {B17C, "tests/test_Q18.py", "tests/README.md", "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md", "specs/Q18.md"}
ALLOWED_GLOB = "reports/*Q18*"
REV = os.environ.get("Q18_REV", "HEAD")


def _git(*a):
    r = subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return r.stdout


def _show(rev, path):
    return _git("show", f"{rev}:{path}")


def _q18_commits():
    """[(hash, subject)] коммитов с темой, начинающейся с «Q18:», от старых к новым (достижимых из REV)."""
    out = _git("log", "--reverse", "--format=%H\t%s", REV)
    res = []
    for line in out.splitlines():
        h, _, s = line.partition("\t")
        if s.startswith("Q18:"):
            res.append((h, s))
    return res


def _q18_base():
    for h, _ in _q18_commits():
        files = _git("show", "--name-only", "--format=", h).split()
        if B17C in files:
            return _git("rev-parse", f"{h}^").strip()
    pytest.fail("нет коммита «Q18:», меняющего tests/test_B17c.py")


def _func_node():
    tree = ast.parse(_show(REV, B17C))
    nodes = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == FUNC]
    assert len(nodes) == 1
    return nodes[0]


def test_inv_1_timeout_5400_and_args_intact():
    fn = _func_node()
    calls = [n for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
             and n.func.attr == "run" and isinstance(n.func.value, ast.Name) and n.func.value.id == "subprocess"]
    assert len(calls) == 1
    kw = {k.arg: k.value for k in calls[0].keywords}
    assert isinstance(kw["timeout"], ast.Constant) and kw["timeout"].value == 5400
    consts = {n.value for n in ast.walk(calls[0].args[0]) if isinstance(n, ast.Constant)}
    for s in ("not slow", "--ignore=tests/test_B17c.py", "-p", "no:cacheprovider"):
        assert s in consts, s
    assert any("pytest.mark.slow" == ast.unparse(d) for d in fn.decorator_list)


def test_inv_2_only_one_line_changed():
    base = _show(_q18_base(), B17C).splitlines(keepends=True)
    rev = _show(REV, B17C).splitlines(keepends=True)
    assert len(base) == len(rev)
    diff = [i for i, (a, b) in enumerate(zip(base, rev)) if a != b]
    assert len(diff) == 1, diff
    i = diff[0]
    assert "timeout=1800" in base[i]
    assert base[i].replace("timeout=1800", "timeout=5400") == rev[i]


def test_inv_3_commit_boundaries():
    commits = _q18_commits()
    assert commits
    files = set()
    for h, s in commits:
        assert not s.startswith("B17c:")
        files |= set(_git("show", "--name-only", "--format=", h).split())
    bad = [f for f in files if f not in ALLOWED and not fnmatch.fnmatch(f, ALLOWED_GLOB)]
    assert not bad, bad


def test_inv_4_readme_entries():
    lines = (ROOT / "tests/README.md").read_text(encoding="utf-8").splitlines()
    assert any(all(k in l for k in ("История правок", "Q18", "5400", "test_B17c")) for l in lines)
    assert any("tests/test_Q18.py" in l for l in lines)
