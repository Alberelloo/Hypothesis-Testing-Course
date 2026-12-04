"""Тесты Q10 (тестер): изоляция сборки сайта (SITE_BUILD_DIR) и помощник исполнения ноутбуков.

Спека specs/Q10.md; при расхождении действуют ревизии 1 и 2 (ревизия 2 — бэкенды {"02": "Agg", "05": "Agg", "16": None}).
BASE = родитель первого коммита с темой «Q10:» (по умолчанию c94cfae), REV = HEAD.
Переопределение: env `Q10_BASE`, `Q10_REV` (конвенция tests/README.md). Рабочие деревья — `git worktree add --detach`
в `Q10_SCRATCH` (по умолчанию системный tmp), удаляются в finally.

Детекторы — на BASE (имя теста содержит `detector`). Тесты с `slow`: INV-1, INV-3 (динамика), INV-6.
"""
import ast
import contextlib
import hashlib
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = Path(os.environ.get("Q10_SCRATCH") or tempfile.gettempdir())

TABLE_REV2 = {"02": "Agg", "05": "Agg", "16": None}
LESSON_DIRS = {
    "02": "1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB",
    "05": "1. Дизайн и анализ экспериментов/05. Методы ускорения AB тестов",
    "16": "1. Дизайн и анализ экспериментов/16. Мета-анализ AB тестов",
}
# R-c (ревизия 1): 17 файлов с NotebookClient на BASE.
NB_BASE_FILES = sorted([
    "test_B04.py", "test_B05.py", "test_B06a.py", "test_B06c.py", "test_B07a.py", "test_B10b.py",
    "test_B10c.py", "test_B10d.py", "test_B11.py", "test_B14a.py", "test_B14b.py", "test_B15b.py",
    "test_B16.py", "test_B22.py", "test_Q02.py", "test_Q06.py", "test_Q08.py",
])
# INV-7: белый список путей из раздела «Границы» (+ ADR 0027, отчёты Q10).
ALLOWED_RX = [
    r"site/build_site\.py", r"tests/conftest\.py", r"tests/exec_helpers\.py", r"tests/test_[^/]+\.py",
    r"tests/README\.md", r"docs/PROGRESS\.md", r"IMPROVEMENT-BACKLOG\.md", r"docs/decisions/0027-[^/]+\.md",
    # решение формана: спека и отчёты коммитятся вместе с задачей (прецедент B22/Q13)
    r"specs/Q10\.md", r"reports/(Q10|coder-Q10|tester-Q10|reviewer-Q10)\.md",
]
FORBIDDEN_EXACT = {".github/workflows/pages.yml", ".gitignore", "site/extra.css", "PLAN.md", "tests/hours_canon.py"}
EXCLUDED_FROM_SCAN = {"exec_helpers.py", "test_Q10.py"}

RE_EXEC = re.compile(r"sys\.executable[^\]\n]*build_site")
RE_EXEC_MULTILINE = re.compile(r"sys\.executable[^\]]*build_site", re.S)  # строже: список аргументов на нескольких строках
RE_ROOT_SITE = re.compile(r"ROOT\s*/\s*[\"']site_build[\"']")


# ---------------------------------------------------------------- git и деревья

def _git(*args, cwd=ROOT):
    r = subprocess.run(["git", *args], cwd=str(cwd), stdin=subprocess.DEVNULL, capture_output=True,
                       text=True, encoding="utf-8")
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr}")
    return r.stdout.strip()


def _rev_base():
    env = os.environ.get("Q10_BASE")
    if env:
        return _git("rev-parse", "--verify", env + "^{commit}")
    for line in _git("log", "--reverse", "--format=%H%x1f%s").splitlines():
        h, subj = line.split("\x1f", 1)
        if subj.startswith("Q10:"):
            return _git("rev-parse", h + "^")
    pytest.skip("нет коммитов с темой «Q10:», BASE не определён")


def _rev_head():
    """REV Q10. По умолчанию — последний коммит с темой «Q10:», а не HEAD: поверх Q10 могут лечь коммиты других
    задач (например Q11), и диапазон BASE..HEAD включит их файлы. Переопределение: env Q10_REV."""
    env = os.environ.get("Q10_REV")
    if env:
        return _git("rev-parse", "--verify", env + "^{commit}")
    for line in _git("log", "--format=%H%x1f%s").splitlines():  # от новых к старым
        h, subj = line.split("\x1f", 1)
        if subj.startswith("Q10:"):
            return h
    return _git("rev-parse", "--verify", "HEAD^{commit}")


@contextlib.contextmanager
def _worktree(rev, label):
    SCRATCH.mkdir(parents=True, exist_ok=True)
    holder = Path(tempfile.mkdtemp(prefix=f"q10-{label}-", dir=str(SCRATCH)))
    wt = holder / "wt"
    try:
        _git("worktree", "add", "--detach", str(wt), rev)
        yield wt
    finally:
        subprocess.run(["git", "worktree", "remove", "--force", str(wt)], cwd=str(ROOT), capture_output=True,
                       text=True, stdin=subprocess.DEVNULL)
        subprocess.run(["git", "worktree", "prune"], cwd=str(ROOT), capture_output=True, text=True,
                       stdin=subprocess.DEVNULL)
        shutil.rmtree(holder, ignore_errors=True)


def _build(root, dest=None, timeout=900):
    """Запуск site/build_site.py дерева root. dest задан -> SITE_BUILD_DIR=dest; иначе переменная удалена."""
    env = dict(os.environ)
    env.pop("SITE_BUILD_DIR", None)
    if dest is not None:
        env["SITE_BUILD_DIR"] = str(dest)
    return subprocess.run([sys.executable, "-I", str(Path(root) / "site" / "build_site.py")], cwd=str(root),
                          env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8",
                          timeout=timeout)


def _tree(d):
    d = Path(d)
    return {p.relative_to(d).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(d.rglob("*")) if p.is_file()}


def _rm(p):
    p = Path(p)
    if p.is_dir():
        shutil.rmtree(p)
    elif p.exists():
        p.unlink()


def _tail(s, n=1500):
    return (s or "")[-n:]


def _load_helpers(wt):
    spec = importlib.util.spec_from_file_location("q10_rev_exec_helpers", wt / "tests" / "exec_helpers.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------- фикстуры

@pytest.fixture(scope="session")
def base_sha():
    return _rev_base()


@pytest.fixture(scope="session")
def rev_sha():
    return _rev_head()


@pytest.fixture(scope="session")
def wt_rev():
    with _worktree(_rev_head(), "rev") as wt:
        yield wt


@pytest.fixture(scope="session")
def wt_base():
    with _worktree(_rev_base(), "base") as wt:
        yield wt


@pytest.fixture(scope="session")
def rev_builds(wt_rev):
    """INV-1 (а)+(б): сборка в REV без переменной, затем с SITE_BUILD_DIR (wt/site_build перед (б) удалён)."""
    default_dir = wt_rev / "site_build"
    _rm(default_dir)
    a = _build(wt_rev)
    res = {"a": a, "a_exists": default_dir.is_dir(),
           "a_tree": _tree(default_dir) if default_dir.is_dir() else None}
    _rm(default_dir)
    x = wt_rev.parent / "x"
    b = _build(wt_rev, dest=x)
    res.update(b=b, x=x, x_mkdocs=(x / "mkdocs.yml").is_file(),
               x_tree=_tree(x) if x.is_dir() else None, wt_after_b=default_dir.exists())
    return res


@pytest.fixture(scope="session")
def base_default(wt_base):
    """BASE без переменной (старый скрипт переменную не знает) — дерево для сравнения INV-1 (г)."""
    d = wt_base / "site_build"
    _rm(d)
    p = _build(wt_base)
    return {"proc": p, "exists": d.is_dir(), "tree": _tree(d) if d.is_dir() else None}


@pytest.fixture(scope="session")
def rev_helpers(wt_rev):
    return _load_helpers(wt_rev)


# ---------------------------------------------------------------- INV-1

@pytest.mark.slow
def test_inv_1_a_default_build_creates_site_build(rev_builds):
    """INV-1 (а): без SITE_BUILD_DIR сборка REV создаёт wt/site_build с mkdocs.yml."""
    assert rev_builds["a"].returncode == 0, _tail(rev_builds["a"].stderr)
    assert rev_builds["a_exists"], "wt/site_build не создан без SITE_BUILD_DIR"
    assert "mkdocs.yml" in rev_builds["a_tree"]


@pytest.mark.slow
def test_inv_1_b_env_build_writes_only_dest(rev_builds):
    """INV-1 (б): с SITE_BUILD_DIR=x пишется x/mkdocs.yml, wt/site_build не появляется."""
    assert rev_builds["b"].returncode == 0, _tail(rev_builds["b"].stderr)
    assert rev_builds["x_mkdocs"], "x/mkdocs.yml не создан"
    assert not rev_builds["wt_after_b"], "при SITE_BUILD_DIR появился wt/site_build"


@pytest.mark.slow
def test_inv_1_c_default_and_env_trees_equal(rev_builds):
    """INV-1 (в): дерево (а) и дерево (б) совпадают по путям и побайтно (sha256)."""
    a, x = rev_builds["a_tree"], rev_builds["x_tree"]
    assert a is not None and x is not None
    assert set(a) == set(x), f"состав путей различается: только в (а) {sorted(set(a) - set(x))[:5]}, только в (б) {sorted(set(x) - set(a))[:5]}"
    diff = sorted(k for k in a if a[k] != x[k])
    assert not diff, f"содержимое различается: {diff[:5]}"


@pytest.mark.slow
def test_inv_1_d_rev_default_tree_equals_base_default(rev_builds, base_default, base_sha, rev_sha):
    """INV-1 (г): дерево (а) на REV побайтно равно дереву (а) на BASE, если нет изменений в 1./2./README.md/site/extra.css."""
    changed = _git("diff", "--name-only", base_sha, rev_sha).splitlines()
    relevant = [p for p in changed
                if p.startswith(("1. ", "2. ")) or p in ("README.md", "site/extra.css")]
    if relevant:
        pytest.skip(f"в BASE..REV есть изменения, влияющие на сайт: {relevant[:5]}")
    assert base_default["proc"].returncode == 0, _tail(base_default["proc"].stderr)
    assert base_default["exists"], "на BASE wt/site_build не создан"
    assert rev_builds["a_tree"] == base_default["tree"], "дерево REV (а) отличается от BASE (а)"


@pytest.mark.slow
def test_inv_1_e_three_parallel_builds_on_rev(wt_rev):
    """INV-1 (д): три параллельные сборки REV в x1, x2, x3 — коды 0, 22 notebook'а course-1, «lessons: 29»."""
    jobs = []
    for i in (1, 2, 3):
        dest = wt_rev.parent / f"x{i}"
        env = dict(os.environ)
        env.pop("SITE_BUILD_DIR", None)
        env["SITE_BUILD_DIR"] = str(dest)
        pr = subprocess.Popen([sys.executable, "-I", str(wt_rev / "site" / "build_site.py")], cwd=str(wt_rev),
                              env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True, encoding="utf-8")
        jobs.append((i, dest, pr))
    problems = []
    for i, dest, pr in jobs:
        out, err = pr.communicate(timeout=1200)
        n = len(list((dest / "docs" / "course-1").glob("*.ipynb")))
        print(f"[Q10] parallel x{i}: code={pr.returncode} course-1/*.ipynb={n} lessons_line={'lessons: 29' in out}")
        if pr.returncode != 0:
            problems.append(f"x{i}: код {pr.returncode}: {_tail(err, 600)}")
        if n != 22:
            problems.append(f"x{i}: course-1/*.ipynb = {n}, ожидалось 22")
        if "lessons: 29" not in out:
            problems.append(f"x{i}: в stdout нет «lessons: 29»: {_tail(out, 300)}")
    assert not problems, "\n".join(problems)


@pytest.mark.slow
def test_inv_1_detector_base_ignores_env_and_writes_site_build(wt_base):
    """Детектор INV-1 на BASE: (б) — x не создан, а wt/site_build создан (изоляции на BASE нет)."""
    x = wt_base.parent / "x_detector"
    _rm(wt_base / "site_build")
    p = _build(wt_base, dest=x)
    print(f"[Q10] BASE с SITE_BUILD_DIR: code={p.returncode}")
    assert not x.exists(), "на BASE каталог x создан: детектор не сработал"
    assert (wt_base / "site_build").is_dir(), "на BASE wt/site_build не создан"


@pytest.mark.slow
def test_inv_1_info_base_parallel_builds_log(wt_base):
    """Информация (не assert): три параллельные сборки BASE без переменной в одном wt/site_build — коды и stderr."""
    _rm(wt_base / "site_build")
    procs = [subprocess.Popen([sys.executable, "-I", str(wt_base / "site" / "build_site.py")], cwd=str(wt_base),
                              env={k: v for k, v in os.environ.items() if k != "SITE_BUILD_DIR"},
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              text=True, encoding="utf-8") for _ in range(3)]
    for k, pr in enumerate(procs, 1):
        out, err = pr.communicate(timeout=1200)
        pages = out.count("\n")
        print(f"[Q10] BASE parallel #{k}: code={pr.returncode} stdout_lines={pages} stderr_tail={_tail(err, 300)!r}")


# ---------------------------------------------------------------- INV-2

def test_inv_2_guard_refuses_foreign_nonempty_dir(wt_rev):
    """INV-2 (крит. 4): SITE_BUILD_DIR = непустой чужой каталог -> код 2, keep.txt цел."""
    foreign = wt_rev.parent / "foreign"
    foreign.mkdir(parents=True, exist_ok=True)
    keep = foreign / "keep.txt"
    keep.write_text("keep", encoding="utf-8")
    p = _build(wt_rev, dest=foreign)
    assert p.returncode == 2, f"код {p.returncode}, ожидался 2: {_tail(p.stderr)}"
    assert keep.is_file() and keep.read_text(encoding="utf-8") == "keep", "keep.txt удалён или изменён"
    assert sorted(os.listdir(foreign)) == ["keep.txt"], "в чужом каталоге что-то изменилось"


def test_inv_2_guard_refuses_repo_root(wt_rev):
    """INV-2 (крит. 4): SITE_BUILD_DIR = корень дерева -> код 2, README.md на месте, site_build не создан."""
    readme = wt_rev / "README.md"
    assert readme.is_file(), "нет README.md в корне REV"
    before = readme.read_bytes()
    p = _build(wt_rev, dest=wt_rev)
    assert p.returncode == 2, f"код {p.returncode}, ожидался 2: {_tail(p.stderr)}"
    assert readme.read_bytes() == before, "README.md изменён"
    assert not (wt_rev / "site_build").exists()


def test_inv_2_guard_refuses_existing_file(wt_rev):
    """INV-2 (R-i, в): SITE_BUILD_DIR = существующий файл -> код 2, файл на месте, содержимое не изменено."""
    f = wt_rev.parent / "out.txt"
    f.write_text("data", encoding="utf-8")
    p = _build(wt_rev, dest=f)
    assert p.returncode == 2, f"код {p.returncode}, ожидался 2: {_tail(p.stderr)}"
    assert f.is_file() and f.read_text(encoding="utf-8") == "data", "файл удалён или изменён"


def test_inv_2_guard_refuses_worktree_parent(wt_rev):
    """INV-2 (R-i, г): SITE_BUILD_DIR = wt.parent (предок корня worktree) -> код 2; wt/README.md и все записи
    wt.parent (снимок os.listdir до и после) на месте."""
    parent = wt_rev.parent
    listing_before = sorted(os.listdir(parent))
    readme = wt_rev / "README.md"
    readme_before = readme.read_bytes()
    p = _build(wt_rev, dest=parent)
    assert p.returncode == 2, f"код {p.returncode}, ожидался 2: {_tail(p.stderr)}"
    assert sorted(os.listdir(parent)) == listing_before, "записи wt.parent изменились"
    assert readme.read_bytes() == readme_before, "README.md изменён"


def test_inv_2_detector_base_no_guard(wt_base, base_sha):
    """Детектор INV-2 на BASE (R-g): предохранителя нет. (а) SITE_BUILD_DIR=<wt> -> код 0, создан wt/site_build
    (переменная игнорируется); (б) в BASE-версии site/build_site.py нет подстроки SITE_BUILD_DIR."""
    _rm(wt_base / "site_build")
    p = _build(wt_base, dest=wt_base)
    print(f"[Q10] BASE SITE_BUILD_DIR=<wt>: code={p.returncode} site_build_created={(wt_base / 'site_build').is_dir()}")
    assert p.returncode == 0, f"на BASE код {p.returncode}: {_tail(p.stderr)}"
    assert (wt_base / "site_build").is_dir(), "на BASE wt/site_build не создан"
    base_src = _git("show", f"{base_sha}:site/build_site.py")
    print(f"[Q10] BASE build_site.py содержит SITE_BUILD_DIR: {'SITE_BUILD_DIR' in base_src}")
    assert "SITE_BUILD_DIR" not in base_src, "в BASE-версии build_site.py есть SITE_BUILD_DIR"


# ---------------------------------------------------------------- INV-3

def _test_files(tree):
    return sorted(p for p in (tree / "tests").glob("*.py") if p.name not in EXCLUDED_FROM_SCAN)


def _inv3_hits(tree):
    hits = {"exec": [], "exec_multiline": [], "root_site": [], "literal": []}
    for p in _test_files(tree):
        text = p.read_text(encoding="utf-8")
        for name, rx in (("exec", RE_EXEC), ("exec_multiline", RE_EXEC_MULTILINE), ("root_site", RE_ROOT_SITE)):
            for m in rx.finditer(text):
                line = text[:m.start()].count("\n") + 1
                hits[name].append(f"{p.name}:{line}: {m.group(0)[:100]!r}")
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.startswith("site_build/"):
                hits["literal"].append(f"{p.name}:{node.lineno}: {node.value[:80]!r}")
    return hits


def test_inv_3_no_build_subprocess_in_tests_rev(wt_rev):
    """INV-3 (крит. 5): в tests/*.py (кроме exec_helpers и test_Q10) нет `sys.executable ... build_site`."""
    hits = _inv3_hits(wt_rev)
    print(f"[Q10] REV exec={len(hits['exec'])} exec_multiline={len(hits['exec_multiline'])}")
    assert hits["exec"] == [], "\n".join(hits["exec"])
    assert hits["exec_multiline"] == [], "\n".join(hits["exec_multiline"])


def test_inv_3_no_root_site_build_path_rev(wt_rev):
    """INV-3 (крит. 5): нет `ROOT / 'site_build'` в tests/*.py."""
    hits = _inv3_hits(wt_rev)
    assert hits["root_site"] == [], "\n".join(hits["root_site"])


def test_inv_3_no_site_build_string_literal_rev(wt_rev):
    """INV-3 (крит. 5): нет строковых литералов, начинающихся с `site_build/`."""
    hits = _inv3_hits(wt_rev)
    assert hits["literal"] == [], "\n".join(hits["literal"])


def test_inv_3_detector_base_each_regex_matches(wt_base):
    """Детектор INV-3 на BASE: каждый из трёх признаков находит ≥ 1 совпадение."""
    hits = _inv3_hits(wt_base)
    print(f"[Q10] BASE counts: exec={len(hits['exec'])} exec_multiline={len(hits['exec_multiline'])} "
          f"root_site={len(hits['root_site'])} literal={len(hits['literal'])}")
    assert len(hits["exec"]) >= 1, "на BASE нет sys.executable ... build_site"
    assert len(hits["root_site"]) >= 1, "на BASE нет ROOT / 'site_build'"
    assert len(hits["literal"]) >= 1, "на BASE нет литералов 'site_build/...'"


@pytest.mark.slow
def test_inv_3_dynamic_nested_run_leaves_root_site_build_untouched():
    """INV-3 (динамика): вложенный pytest (B01, B14a, B17b, B30) не меняет ROOT/site_build/mkdocs.yml и зелёный."""
    target = ROOT / "site_build" / "mkdocs.yml"

    def sig():
        if not target.exists():
            return None
        st = target.stat()
        return (st.st_ino, st.st_mtime_ns)

    before = sig()
    print(f"[Q10] ROOT/site_build/mkdocs.yml до: {'отсутствует' if before is None else before}")
    r = subprocess.run([sys.executable, "-m", "pytest", "-m", "not slow", "-q",
                        "tests/test_B01.py", "tests/test_B14a.py", "tests/test_B17b.py", "tests/test_B30.py"],
                       cwd=str(ROOT), stdin=subprocess.DEVNULL, capture_output=True, text=True,
                       encoding="utf-8", timeout=3600)
    after = sig()
    print(f"[Q10] ROOT/site_build/mkdocs.yml после: {'отсутствует' if after is None else after}; "
          f"вложенный pytest code={r.returncode}")
    print(_tail(r.stdout, 2000))
    assert after == before, "вложенный прогон изменил ROOT/site_build/mkdocs.yml"
    assert r.returncode == 0, "вложенный прогон не зелёный"


# ---------------------------------------------------------------- INV-4

def _notebookclient_hits(path):
    text = path.read_text(encoding="utf-8")
    tree = ast.parse(text)
    doc_ids = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                doc_ids.add(id(first.value))
    hits = []
    for node in ast.walk(tree):
        names = []
        if isinstance(node, ast.Name):
            names = [node.id]
        elif isinstance(node, ast.Attribute):
            names = [node.attr]
        elif isinstance(node, ast.alias):
            names = [node.name, node.asname or ""]
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names = [node.name]
        elif isinstance(node, ast.arg):
            names = [node.arg]
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in doc_ids:
            names = [node.value]
        for n in names:
            if "NotebookClient" in n:
                hits.append(f"line {getattr(node, 'lineno', '?')}: {n[:80]!r}")
    return hits


def _imports_execute_notebook(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and any(a.name == "execute_notebook" for a in node.names):
            return True
        if (isinstance(node, ast.Constant) and isinstance(node.value, str)
                and "from exec_helpers import" in node.value and "execute_notebook" in node.value):
            return True  # код дочернего процесса (test_B07a, test_B10b, test_Q08)
    return False


def test_inv_4_notebookclient_only_in_helper_rev(wt_rev):
    """INV-4 (крит. 5): NotebookClient в коде и строковых константах (не docstring/комментарий) — только exec_helpers."""
    problems = {}
    for p in sorted((wt_rev / "tests").glob("*.py")):
        if p.name in EXCLUDED_FROM_SCAN:
            continue
        h = _notebookclient_hits(p)
        if h:
            problems[p.name] = h
    assert not problems, "\n".join(f"{k}: {v[:3]}" for k, v in problems.items())


def test_inv_4_base_notebook_files_import_execute_notebook_rev(wt_rev):
    """INV-4 (крит. 5): все 17 файлов, где на BASE был NotebookClient, на REV импортируют execute_notebook."""
    missing = [n for n in NB_BASE_FILES if not _imports_execute_notebook(wt_rev / "tests" / n)]
    assert missing == [], f"не импортируют execute_notebook: {missing}"


def test_inv_4_detector_base_17_files_with_notebookclient(wt_base):
    """Детектор INV-4 на BASE: NotebookClient в 17 файлах (список R-c ревизии 1)."""
    found = sorted(p.name for p in (wt_base / "tests").glob("*.py")
                   if "NotebookClient" in p.read_text(encoding="utf-8"))
    print(f"[Q10] BASE файлов с NotebookClient (подстрока): {len(found)}")
    assert len(found) == 17, f"на BASE {len(found)} файлов, ожидалось 17: {found}"
    assert found == NB_BASE_FILES, f"состав отличается: {set(found) ^ set(NB_BASE_FILES)}"


# ---------------------------------------------------------------- INV-5 (исполняемость, не slow)

def _nb(cells):
    return {
        "nbformat": 4, "nbformat_minor": 5,
        "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
                     "language_info": {"name": "python"}},
        "cells": [{"cell_type": "code", "id": cid, "metadata": {}, "execution_count": None, "outputs": [],
                   "source": src} for cid, src in cells],
    }


def test_inv_5_a_cell_timeout_names_cell(rev_helpers, tmp_path):
    """INV-5 (а): sleep(30) в ячейке 1 при cell_timeout=3 -> NotebookTimeout, index=1, kind=cell."""
    nb = _nb([("c-ok", "x = 1"), ("c-sleep", "import time\ntime.sleep(30)")])
    t0 = time.monotonic()
    with pytest.raises(rev_helpers.NotebookTimeout) as ei:
        rev_helpers.execute_notebook(nb, cwd=tmp_path, backend="Agg", cell_timeout=3)
    dt = time.monotonic() - t0
    e = ei.value
    print(f"[Q10] INV-5a: {e} ; {dt:.1f} с")
    assert e.index == 1 and e.kind == "cell", (e.index, e.kind)
    assert "ячейка 1" in str(e) and "id=c-sleep" in str(e), str(e)
    assert dt < 30, f"{dt:.1f} с"


def test_inv_5_b_notebook_timeout_names_cell(rev_helpers, tmp_path):
    """INV-5 (б): 3 ячейки по sleep(2), total_timeout=3, cell_timeout=60 -> NotebookTimeout kind=notebook, index in {1,2}."""
    nb = _nb([("s0", "import time\ntime.sleep(2)"), ("s1", "import time\ntime.sleep(2)"),
              ("s2", "import time\ntime.sleep(2)")])
    t0 = time.monotonic()
    with pytest.raises(rev_helpers.NotebookTimeout) as ei:
        rev_helpers.execute_notebook(nb, cwd=tmp_path, backend="Agg", cell_timeout=60, total_timeout=3)
    dt = time.monotonic() - t0
    e = ei.value
    print(f"[Q10] INV-5b: {e} ; {dt:.1f} с")
    assert e.kind == "notebook", e.kind
    assert e.index in (1, 2), e.index
    assert "ячейка" in str(e) and "id=" in str(e), str(e)
    assert dt < 30, f"{dt:.1f} с"


def test_inv_5_c_backend_mismatch_valueerror(rev_helpers, tmp_path):
    """INV-5 (в): backend, не совпадающий с NOTEBOOK_BACKEND (02 -> Agg, 16 -> None), -> ValueError."""
    nb = _nb([("c0", "x = 1")])
    with pytest.raises(ValueError):
        rev_helpers.execute_notebook(nb, cwd=tmp_path, backend=None, lesson="02", cell_timeout=10)
    with pytest.raises(ValueError):
        rev_helpers.execute_notebook(nb, cwd=tmp_path, backend="Agg", lesson="16", cell_timeout=10)


# ---------------------------------------------------------------- INV-6

def test_inv_6_backend_table_rev2(wt_rev):
    """INV-6 (крит. 7, ревизия 2): NOTEBOOK_BACKEND в exec_helpers REV == {"02": "Agg", "05": "Agg", "16": None}."""
    tree = ast.parse((wt_rev / "tests" / "exec_helpers.py").read_text(encoding="utf-8"))
    value = None
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "NOTEBOOK_BACKEND"
                                                for t in node.targets):
            value = ast.literal_eval(node.value)
    assert value == TABLE_REV2, value


@pytest.mark.slow
@pytest.mark.parametrize("lesson", ["02", "05", "16"])
def test_inv_6_full_run_backend_table_slow(rev_helpers, wt_rev, lesson):
    """INV-6 (крит. 7, slow): занятие исполняется через помощник с бэкендом из таблицы, укладывается в total_timeout."""
    import nbformat

    path = wt_rev / LESSON_DIRS[lesson] / "lecture.ipynb"
    nb = nbformat.read(str(path), as_version=4)
    backend = rev_helpers.NOTEBOOK_BACKEND[lesson]
    t0 = time.monotonic()
    rev_helpers.execute_notebook(nb, cwd=path.parent, backend=backend, lesson=lesson, cell_timeout=900,
                                 total_timeout=2400)
    T = time.monotonic() - t0
    print(f"[Q10] {lesson} {backend} {T:.0f} с")
    assert T <= 2400, f"{T:.0f} с > total_timeout"


# ---------------------------------------------------------------- INV-8 (исполняемость, не slow, без реальной сборки)

class _FakeRun:
    """Заглушка subprocess.run: запоминает аргументы и env, возвращает код 0."""

    def __init__(self):
        self.calls = []

    def __call__(self, args, **kw):
        self.calls.append((list(args), kw))
        return subprocess.CompletedProcess(args, 0, "", "")


@pytest.fixture
def fake_run(rev_helpers, monkeypatch):
    """Подменяет модуль subprocess внутри exec_helpers (REV) на объект с заглушкой run."""
    fake = _FakeRun()
    monkeypatch.setattr(rev_helpers, "subprocess", types.SimpleNamespace(run=fake, DEVNULL=subprocess.DEVNULL))
    return fake


def test_inv_8_build_site_root_without_dest_refused(rev_helpers, fake_run):
    """INV-8 (а): build_site(ROOT, dest=None) -> ValueError, subprocess.run не вызывался."""
    with pytest.raises(ValueError):
        rev_helpers.build_site(rev_helpers.ROOT, dest=None)
    assert fake_run.calls == []


def test_inv_8_build_site_dest_sets_env_and_keeps_os_environ(rev_helpers, fake_run, tmp_path):
    """INV-8 (б): dest задан -> в env SITE_BUILD_DIR == dest; os.environ до и после равен."""
    dest = tmp_path / "x"
    before = dict(os.environ)
    sb = rev_helpers.build_site(tmp_path, dest=dest)
    assert dict(os.environ) == before, "build_site изменил os.environ"
    assert len(fake_run.calls) == 1
    kw = fake_run.calls[0][1]
    assert kw["env"]["SITE_BUILD_DIR"] == str(dest), kw["env"].get("SITE_BUILD_DIR")
    assert sb.out == dest and sb.proc.returncode == 0


def test_inv_8_build_site_no_dest_drops_var_from_child_env_only(rev_helpers, fake_run, tmp_path, monkeypatch):
    """INV-8 (б'): dest=None при SITE_BUILD_DIR в os.environ -> в env дочернего процесса ключа нет,
    os.environ его сохраняет; out == root/site_build."""
    monkeypatch.setenv("SITE_BUILD_DIR", "/keep/me")
    before = dict(os.environ)
    sb = rev_helpers.build_site(tmp_path, dest=None)
    assert dict(os.environ) == before, "build_site изменил os.environ"
    assert os.environ["SITE_BUILD_DIR"] == "/keep/me"
    kw = fake_run.calls[0][1]
    assert "SITE_BUILD_DIR" not in kw["env"], "переменная не удалена из env дочернего процесса"
    assert sb.out == tmp_path / "site_build"


# ---------------------------------------------------------------- INV-7

def _forbidden(p):
    return p in FORBIDDEN_EXACT or p.startswith(("1. ", "2. "))


def _q10_changed_files():
    """Объединение файлов по коммитам с темой «Q10:» (а не diff диапазона: между ними лежат коммиты других задач)."""
    shas = []
    for line in _git("log", "--format=%H%x1f%s").splitlines():
        h, subj = line.split("\x1f", 1)
        if subj.startswith("Q10:"):
            shas.append(h)
    files = set()
    for sha in shas:
        files.update(p for p in _git("show", "--name-only", "--format=", sha).splitlines() if p)
    return sorted(files), shas


def test_inv_7_diff_within_whitelist():
    """INV-7 (крит. 8): файлы коммитов «Q10:» ⊆ белому списку; pages.yml и 1./2. не затронуты.
    Диапазон BASE..REV не используется: в нём лежат коммиты Q11 (см. решение координатора)."""
    changed, shas = _q10_changed_files()
    print(f"[Q10] коммитов «Q10:»: {len(shas)}; объединение путей:")
    for p in changed:
        print("  ", p)
    bad = [p for p in changed if _forbidden(p) or not any(re.fullmatch(rx, p) for rx in ALLOWED_RX)]
    assert bad == [], f"вне белого списка: {bad}"
    assert ".github/workflows/pages.yml" not in changed
