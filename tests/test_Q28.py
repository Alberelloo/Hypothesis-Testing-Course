"""Тесты Q28: переименование test_B10d2::test_inv_5a_numbers_are_substrings_of_16_outputs
в test_inv_5a_numbers_confirmed_by_16_outputs (specs/Q28.md, INV-1…INV-4).

BASE = родитель самого раннего коммита «Q28:» (поиск по теме через git log HEAD);
REV = HEAD (env Q28_REV переопределяет). Тексты читаются через git show, сети нет.
На состоянии до задачи (Q28_REV=<BASE>) INV-1 и INV-2 обязаны падать.
"""
import ast
import copy
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
F = "tests/test_B10d2.py"
OLD = "test_inv_5a_numbers_are_substrings_of_16_outputs"
NEW = "test_inv_5a_numbers_confirmed_by_16_outputs"
OLD_PAT = "numbers_are_substrings_of_16_outputs"
NEW_DOC = ("INV-5(а): каждое число (\\d+\\.\\d+%? или \\d+%) в новой ячейке подтверждается по значению "
           "(numcheck, Q11) выводами трёх code-ячеек 16 на HEAD.")
ALLOWED_PATHS = {
    "tests/test_B10d2.py", "tests/test_Q28.py", "tests/README.md",
    "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md", "specs/Q28.md",
}


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], check=True, capture_output=True,
                          text=True, encoding="utf-8", stdin=subprocess.DEVNULL).stdout


def q28_commits():
    """(hash, subject) коммитов «Q28:» из истории HEAD, от самого раннего к позднему."""
    out = []
    for line in git("log", "--format=%H%x09%s", "HEAD").splitlines():
        h, s = line.split("\t", 1)
        if s.startswith("Q28:"):
            out.append((h, s))
    return list(reversed(out))


REV = os.environ.get("Q28_REV", "HEAD")
_Q28 = q28_commits()
BASE = git("rev-parse", _Q28[0][0] + "^").strip() if _Q28 else None


def show(rev, path):
    return git("show", f"{rev}:{path}")


def _top_funcs(src, name):
    return [n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == name]


def _body_dump(fn):
    return [ast.dump(s) for s in fn.body[1:]]


# ---------------------------------------------------------------- INV-1: имя отражает инвариант
def test_inv_1_name_and_docstring_describe_invariant():
    src = show(REV, F)
    names = [n.name for n in ast.parse(src).body if isinstance(n, ast.FunctionDef)]
    assert names.count(NEW) == 1, f"имя {NEW} должно быть определено ровно один раз, найдено {names.count(NEW)}"
    assert OLD not in names, f"старое имя {OLD} всё ещё определено"
    fn = _top_funcs(src, NEW)[0]
    doc = ast.get_docstring(fn, clean=False) or ""
    assert "по значению" in doc, f"в докстринге нет «по значению»: {doc!r}"
    assert "подстрок" not in doc, f"в докстринге осталось «подстрок»: {doc!r}"
    assert doc == NEW_DOC, f"докстринг не совпадает со спекой:\n{doc!r}\n!=\n{NEW_DOC!r}"


def test_inv_1_old_name_absent_in_tests_and_readme():
    hits = []
    for p in git("ls-tree", "-r", "--name-only", REV, "tests/").splitlines():
        if p == "tests/test_Q28.py":
            continue
        if not (p.endswith(".py") or p == "tests/README.md"):
            continue
        if OLD_PAT in show(REV, p):
            hits.append(p)
    assert not hits, f"подстрока «{OLD_PAT}» остаётся в: {hits}"


# ---------------------------------------------------------------- INV-2: тело теста не изменилось
def test_inv_2_body_decorators_args_unchanged():
    old = _top_funcs(show(BASE, F), OLD)
    new = _top_funcs(show(REV, F), NEW)
    assert len(old) == 1, f"на BASE нет функции {OLD}"
    assert len(new) == 1, f"на REV нет функции {NEW}"
    o, n = old[0], new[0]
    assert _body_dump(o) == _body_dump(n), "тело (без докстринга) изменилось"
    assert [ast.dump(d) for d in o.decorator_list] == [ast.dump(d) for d in n.decorator_list], "декораторы изменились"
    assert ast.dump(o.args) == ast.dump(n.args), "аргументы изменились"


def test_inv_2_file_differs_from_base_only_in_def_and_docstring():
    base_lines = show(BASE, F).splitlines(keepends=True)
    rev_lines = show(REV, F).splitlines(keepends=True)
    i_base = next((i for i, l in enumerate(base_lines) if l.startswith(f"def {OLD}(")), None)
    i_rev = next((i for i, l in enumerate(rev_lines) if l.startswith(f"def {NEW}(")), None)
    assert i_base is not None, f"на BASE нет def {OLD}"
    assert i_rev is not None, f"на REV нет def {NEW}"
    assert len(base_lines) == len(rev_lines), "число строк файла изменилось"
    restored = list(rev_lines)
    restored[i_rev] = base_lines[i_base]
    restored[i_rev + 1] = base_lines[i_base + 1]
    assert restored == base_lines, "файл отличается от BASE не только в def и докстринге"


def test_inv_2_detector_catches_body_mutation():
    old = _top_funcs(show(BASE, F), OLD)[0]
    mut = copy.deepcopy(_top_funcs(show(REV, F), NEW)[0])
    idx = next(i for i, s in enumerate(mut.body) if isinstance(s, ast.Assert))
    mut.body.insert(idx, ast.parse("bad = []").body[0])
    assert _body_dump(mut) != _body_dump(old), "детектор не заметил вставку в тело"


# ---------------------------------------------------------------- INV-3: сбор тестов не изменился
def _collect(root):
    r = subprocess.run([sys.executable, "-m", "pytest", F, "--collect-only", "-q", "-p", "no:cacheprovider"],
                       cwd=str(root), stdin=subprocess.DEVNULL, capture_output=True, text=True,
                       encoding="utf-8", timeout=600)
    assert r.returncode == 0, (r.stdout + r.stderr)[-3000:]
    return [l.strip() for l in r.stdout.splitlines() if "::" in l]


def test_inv_3_collection_equals_base_except_name(tmp_path):
    wt = tmp_path / "base_wt"
    subprocess.run(["git", "-C", str(ROOT), "worktree", "add", "--detach", str(wt), BASE], check=True,
                   stdin=subprocess.DEVNULL, capture_output=True, text=True)
    try:
        base_ids = _collect(wt)
    finally:
        subprocess.run(["git", "-C", str(ROOT), "worktree", "remove", "--force", str(wt)],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True)
        subprocess.run(["git", "-C", str(ROOT), "worktree", "prune"], stdin=subprocess.DEVNULL,
                       capture_output=True, text=True)
    ids = _collect(ROOT)
    new_ids = sorted(x for x in ids if NEW in x)
    assert new_ids == sorted(f"{F}::{NEW}[{k}]" for k in ("06", "07", "13")), new_ids
    assert not [x for x in ids if OLD in x], "старое имя ещё собирается"
    assert len(ids) == len(base_ids), f"число тестов {len(ids)} != BASE {len(base_ids)}"
    assert {x.replace(NEW, OLD) for x in ids} == set(base_ids), "множество node-id отличается от BASE кроме имени"


# ---------------------------------------------------------------- INV-4: границы коммитов
def test_inv_4_q28_commits_touch_only_allowed_files():
    hashes = [h for h, _ in _Q28]
    assert hashes, "нет коммитов «Q28:»"
    files = set()
    for h in hashes:
        files |= set(git("show", "--name-only", "--format=", h).split())
    bad = sorted(f for f in files
                 if f not in ALLOWED_PATHS
                 and not re.fullmatch(r"reports/[^/]*Q28[^/]*\.md", f))
    assert not bad, f"коммиты «Q28:» трогают файлы вне списка «Можно менять»: {bad}"
    assert not [f for f in files if f.endswith(".ipynb")], "коммиты «Q28:» трогают ноутбуки"
