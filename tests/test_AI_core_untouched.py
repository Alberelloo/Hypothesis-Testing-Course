"""AI-04: охранные тесты AI-трека — ручное ядро, ядро расчётов П3/П4, часы (specs/AI-04.md).

Каждая проверка — чистая функция-предикат `*_errors(base, head) -> list[str]` (пустой список = норма).
`base` — ревизия git (база), `head` — корень рабочего дерева (`Path`). Для настоящей проверки head = корень
репозитория (файлы на диске: `git ls-files` ∪ `git ls-files --others --exclude-standard`); для негативных
тестов head = временная копия в `tmp_path` с подложенным нарушением.

Инварианты: AI04-INV-1 (INV-5, ядро 01–08, П1, П2), AI04-INV-2 (счётчики solution/assert),
AI04-INV-3 (INV-13 (1), ячейки П3/П4), AI04-INV-4 (INV-13 (3)–(4), CSV/README/генераторы),
AI04-INV-5 (INV-8, hours_canon.py), AI04-INV-7 (негативные проверки). INV-9 (медиа) — test_AI_no_pii_media.py.
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import io
import textwrap
from collections import Counter
from functools import lru_cache
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
BASE = "d74dd70"                      # тег content-accepted (спека AI-04)

C1 = "1. Дизайн и анализ экспериментов"
CORE_KEYS = ["01", "02", "03", "04", "05", "06", "07", "08", "П1", "П2"]   # INV-5, ADR 0033 §7
CALC_KEYS = ["П3", "П4"]                                                   # INV-13
STOP_WORDS = ["агент", "Claude", "Cursor", "Copilot", "ChatGPT"]           # INV-5, закреплено спекой AI-04
GENERATORS = {"П3": "data/generate_pilots.py", "П4": "data/generate_data.py"}
COUNT_KEYS = ["П1", "П2", "П3", "П4"]
HOURS_CANON = "tests/hours_canon.py"
NOTEBOOKS = ("lecture.ipynb", "practice.ipynb")


# ---------------------------------------------------------------- git и файлы

def _git(*args: str, cwd: Path = REPO, check: bool = True) -> bytes:
    p = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=cwd, capture_output=True)
    if check and p.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {p.stderr.decode('utf-8', 'replace')}")
    return p.stdout


def resolve_base(base: str = BASE) -> str:
    p = subprocess.run(["git", "rev-parse", "--verify", f"{base}^{{commit}}"], cwd=REPO, capture_output=True)
    if p.returncode != 0:
        pytest.fail(f"нет базы {base} (тег content-accepted): выполните `git fetch --tags`")
    return p.stdout.decode().strip()


@lru_cache(maxsize=None)
def _show_bytes(rev: str, path: str) -> bytes:
    return _git("show", f"{rev}:{path}")


@lru_cache(maxsize=None)
def _ls_tree(rev: str, prefix: str) -> dict:
    """{путь: blob-oid} всех файлов ревизии под prefix."""
    out = _git("ls-tree", "-r", "-z", rev, "--", prefix)
    res = {}
    for rec in out.split(b"\0"):
        if not rec:
            continue
        meta, path = rec.split(b"\t", 1)
        res[path.decode("utf-8")] = meta.split()[2].decode()
    return res


@lru_cache(maxsize=None)
def _folder(rev: str, key: str) -> str:
    """Папка занятия по ключу: единственная `C1/<key>. *` на базе."""
    out = _git("ls-tree", "-d", "--name-only", "-z", rev, f"{C1}/")
    names = [n.decode("utf-8").split("/", 1)[1] for n in out.split(b"\0") if n]
    found = [n for n in names if n.startswith(f"{key}. ")]
    if len(found) != 1:
        raise AssertionError(f"папка занятия {key!r} на базе {rev}: найдено {found}")
    return f"{C1}/{found[0]}"


def _blob_oid(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def worktree_files(head: Path) -> list[str]:
    """Файлы рабочего дерева (относительные posix-пути)."""
    head = Path(head)
    if head.resolve() == REPO:
        tracked = _git("ls-files", "-z").split(b"\0")
        others = _git("ls-files", "-z", "--others", "--exclude-standard").split(b"\0")
        names = {n.decode("utf-8") for n in tracked + others if n}
        return sorted(n for n in names if (head / n).is_file())
    res = []
    for dp, _dn, fn in os.walk(head):
        for f in fn:
            res.append((Path(dp) / f).relative_to(head).as_posix())
    return sorted(res)


def _head_bytes(head: Path, rel: str) -> bytes:
    return (Path(head) / rel).read_bytes()


def _src(cell: dict) -> str:
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


@lru_cache(maxsize=None)
def _base_nb(rev: str, path: str) -> dict:
    return json.loads(_show_bytes(rev, path).decode("utf-8"))


def _head_nb(head: Path, rel: str) -> dict:
    return json.loads(_head_bytes(head, rel).decode("utf-8"))


# ---------------------------------------------------------------- предикаты

def core_files_errors(base: str, head: Path, keys=CORE_KEYS) -> list[str]:
    """Критерий 1: папки занятий `keys` побайтно равны базе, новых файлов нет."""
    errors = []
    files = worktree_files(head)
    for key in keys:
        folder = _folder(base, key)
        base_files = _ls_tree(base, folder + "/")
        head_files = [f for f in files if f.startswith(folder + "/")]
        for path, oid in base_files.items():
            if path not in head_files:
                errors.append(f"{key}: файл удалён: {path}")
            elif _blob_oid(_head_bytes(head, path)) != oid:
                errors.append(f"{key}: файл изменён: {path}")
        for path in head_files:
            if path not in base_files:
                errors.append(f"{key}: новый файл: {path}")
    return errors


def _count_solution_assert(nb: dict) -> tuple[int, int]:
    sol = sum("solution" in c.get("metadata", {}).get("tags", []) for c in nb["cells"])
    asr = sum(len(re.findall(r"\bassert\b", _src(c))) for c in nb["cells"] if c["cell_type"] == "code")
    return sol, asr


def counts_errors(base: str, head: Path, keys=COUNT_KEYS, log: list | None = None) -> list[str]:
    """Критерий 2: число solution-ячеек и `assert` в practice.ipynb не меньше, чем на базе."""
    errors = []
    for key in keys:
        rel = f"{_folder(base, key)}/practice.ipynb"
        b_sol, b_asr = _count_solution_assert(_base_nb(base, rel))
        h_sol, h_asr = _count_solution_assert(_head_nb(head, rel))
        if log is not None:
            log.append(f"{key}: solution {b_sol} -> {h_sol}; assert {b_asr} -> {h_asr}")
        if h_sol < b_sol:
            errors.append(f"{key}: solution-ячеек стало меньше: {b_sol} -> {h_sol}")
        if h_asr < b_asr:
            errors.append(f"{key}: assert стало меньше: {b_asr} -> {h_asr}")
    return errors


def _hits(text: str) -> list[str]:
    low = text.lower()
    return [w for w in STOP_WORDS if w.lower() in low]


def stopword_errors(base: str, head: Path, keys=CORE_KEYS) -> list[str]:
    """Критерий 3: стоп-слова не встречаются в ячейках ноутбуков и README ядра — ни на базе, ни в дереве."""
    errors = []
    files = set(worktree_files(head))
    for key in keys:
        folder = _folder(base, key)
        for name in NOTEBOOKS:
            rel = f"{folder}/{name}"
            if rel in _ls_tree(base, folder + "/"):
                for i, c in enumerate(_base_nb(base, rel)["cells"]):
                    for w in _hits(_src(c)):
                        errors.append(f"{key}: база, {name}, ячейка {c.get('id', i)}: «{w}»")
            if rel in files:
                for i, c in enumerate(_head_nb(head, rel)["cells"]):
                    for w in _hits(_src(c)):
                        errors.append(f"{key}: дерево, {name}, ячейка {c.get('id', i)}: «{w}»")
        rel = f"{folder}/README.md"
        if rel in _ls_tree(base, folder + "/"):
            for w in _hits(_show_bytes(base, rel).decode("utf-8")):
                errors.append(f"{key}: база, README.md: «{w}»")
        if rel in files:
            for w in _hits(_head_bytes(head, rel).decode("utf-8")):
                errors.append(f"{key}: дерево, README.md: «{w}»")
    return errors


def _code_cells(nb: dict) -> list[dict]:
    return [c for c in nb["cells"] if c["cell_type"] == "code"]


def calc_cells_errors(base: str, head: Path, keys=CALC_KEYS) -> list[str]:
    """Критерий 4 (INV-13 (1)): базовые code-ячейки П3/П4 сохранены по `id`: source, outputs, тег, порядок."""
    errors = []
    for key in keys:
        rel = f"{_folder(base, key)}/practice.ipynb"
        b_nb, h_nb = _base_nb(base, rel), _head_nb(head, rel)
        for side, nb in (("база", b_nb), ("дерево", h_nb)):
            ids = [c.get("id") for c in nb["cells"]]
            dup = [i for i, n in Counter(ids).items() if n > 1 or i is None]
            if dup:
                errors.append(f"{key}: id не уникальны/отсутствуют ({side}): {dup}")
        h_by_id = {c.get("id"): c for c in h_nb["cells"]}
        present = []
        for c in _code_cells(b_nb):
            cid = c.get("id")
            h = h_by_id.get(cid)
            if h is None:
                errors.append(f"{key}: ячейка {cid}: missing")
                continue
            if h["cell_type"] != "code":
                errors.append(f"{key}: ячейка {cid}: missing (тип {h['cell_type']})")
                continue
            present.append(cid)
            if _src(h) != _src(c):
                errors.append(f"{key}: ячейка {cid}: source изменён")
            if h.get("outputs", []) != c.get("outputs", []):
                errors.append(f"{key}: ячейка {cid}: outputs изменены")
            if ("solution" in h.get("metadata", {}).get("tags", [])) != ("solution" in c.get("metadata", {}).get("tags", [])):
                errors.append(f"{key}: ячейка {cid}: tag solution изменён")
        base_order = [c.get("id") for c in _code_cells(b_nb) if c.get("id") in present]
        head_order = [c.get("id") for c in h_nb["cells"] if c.get("id") in set(present) and c["cell_type"] == "code"]
        if base_order != head_order:
            errors.append(f"{key}: order: порядок базовых code-ячеек изменён")
    return errors


def csv_readme_errors(base: str, head: Path, keys=CALC_KEYS) -> list[str]:
    """Критерий 5а: *.csv в data/ и README П3/П4 равны базе (множество и содержимое)."""
    errors = []
    files = worktree_files(head)
    for key in keys:
        folder = _folder(base, key)
        b_csv = {p: o for p, o in _ls_tree(base, f"{folder}/data/").items() if p.lower().endswith(".csv")}
        h_csv = [f for f in files if f.startswith(f"{folder}/data/") and f.lower().endswith(".csv")]
        for p, oid in b_csv.items():
            if p not in h_csv:
                errors.append(f"{key}: csv удалён: {p}")
            elif _blob_oid(_head_bytes(head, p)) != oid:
                errors.append(f"{key}: csv изменён: {p}")
        for p in h_csv:
            if p not in b_csv:
                errors.append(f"{key}: новый csv: {p}")
        readme = f"{folder}/README.md"
        if readme not in files:
            errors.append(f"{key}: README удалён")
        elif _blob_oid(_head_bytes(head, readme)) != _ls_tree(base, readme)[readme]:
            errors.append(f"{key}: README изменён")
    return errors


def _is_main(node: ast.stmt) -> bool:
    return (isinstance(node, ast.If) and isinstance(node.test, ast.Compare)
            and isinstance(node.test.left, ast.Name) and node.test.left.id == "__name__"
            and len(node.test.comparators) == 1 and isinstance(node.test.comparators[0], ast.Constant)
            and node.test.comparators[0].value == "__main__")


def _dump(node: ast.AST) -> str:
    return ast.dump(node, include_attributes=False)


def _target_names(t: ast.AST) -> list[str]:
    if isinstance(t, ast.Name):
        return [t.id]
    if isinstance(t, (ast.Tuple, ast.List)):
        return [n for e in t.elts for n in _target_names(e)]
    if isinstance(t, ast.Starred):
        return _target_names(t.value)
    return []


def _bound_names(node: ast.stmt) -> list[str]:
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return [node.name]
    if isinstance(node, ast.Assign):
        return [n for t in node.targets for n in _target_names(t)]
    if isinstance(node, (ast.AnnAssign, ast.AugAssign)):
        return _target_names(node.target)
    if isinstance(node, ast.For):
        return _target_names(node.target)
    if isinstance(node, ast.Import):
        return [(a.asname or a.name.split(".")[0]) for a in node.names]
    if isinstance(node, ast.ImportFrom):
        return [(a.asname or a.name) for a in node.names]
    return []


def _split_module(src: str):
    tree = ast.parse(src)
    body = list(tree.body)
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
            and isinstance(body[0].value.value, str):
        body = body[1:]                                   # docstring модуля игнорируется
    mains = [n for n in body if _is_main(n)]
    others = [n for n in body if not _is_main(n)]
    return others, mains


def generator_ast_errors_src(base_src: str, head_src: str, label: str = "") -> list[str]:
    """Правило AST (критерий 5б) на двух исходниках."""
    errors = []
    b_others, b_mains = _split_module(base_src)
    h_others, h_mains = _split_module(head_src)
    h_count = Counter(_dump(n) for n in h_others)
    for n, cnt in Counter(_dump(n) for n in b_others).items():
        if h_count[n] < cnt:
            errors.append(f"{label}: узел базы изменён или удалён: {n[:90]}")
    b_names = Counter(nm for n in b_others for nm in _bound_names(n))
    h_names = Counter(nm for n in h_others for nm in _bound_names(n))
    for nm, cnt in b_names.items():
        if h_names[nm] != cnt:
            errors.append(f"{label}: имя {nm!r} связано {h_names[nm]} раз(а) вместо {cnt}")
    if len(b_mains) != 1:
        errors.append(f"{label}: на базе блоков __main__: {len(b_mains)} (ожидался 1)")
    elif len(h_mains) != 1:
        errors.append(f"{label}: в дереве блоков __main__: {len(h_mains)} (ожидался 1)")
    else:
        bm, hm = b_mains[0], h_mains[0]
        if hm.orelse or bm.orelse:
            errors.append(f"{label}: __main__ имеет else")
        b_body = [_dump(s) for s in bm.body]
        h_body = [_dump(s) for s in hm.body]
        if h_body[:len(b_body)] != b_body:
            errors.append(f"{label}: тело __main__ не начинается с тела базы")
    return errors


def generator_ast_errors(base: str, head: Path, keys=CALC_KEYS) -> list[str]:
    errors = []
    for key in keys:
        rel = f"{_folder(base, key)}/{GENERATORS[key]}"
        errors += generator_ast_errors_src(_show_bytes(base, rel).decode("utf-8"),
                                           _head_bytes(head, rel).decode("utf-8"), key)
    return errors


def generator_run_errors_p4(base: str, head: Path, work: Path, timeout: int = 300) -> list[str]:
    """Критерий 5в, П4: оба генератора в своих папках дают одинаковый CSV, равный закоммиченному на базе."""
    folder = _folder(base, "П4")
    rel = f"{folder}/{GENERATORS['П4']}"
    csv_rel = f"{folder}/data/hotdeals_ab.csv"
    dirs = {"base": work / "base", "head": work / "head"}
    for d in dirs.values():
        d.mkdir(parents=True, exist_ok=True)
    (dirs["base"] / "generate_data.py").write_bytes(_show_bytes(base, rel))
    (dirs["head"] / "generate_data.py").write_bytes(_head_bytes(head, rel))
    errors, out = [], {}
    for side, d in dirs.items():
        p = subprocess.run([sys.executable, "-I", "generate_data.py"], cwd=d, capture_output=True, timeout=timeout)
        if p.returncode != 0:
            errors.append(f"П4: генератор ({side}) упал: {p.stderr.decode('utf-8', 'replace')[-300:]}")
            continue
        out[side] = (d / "hotdeals_ab.csv").read_bytes()
    committed = _show_bytes(base, csv_rel)
    if "base" in out and out["base"] != committed:
        errors.append("П4: STOP: базовый генератор не воспроизводит закоммиченный CSV (окружение)")
    if "base" in out and "head" in out and out["base"] != out["head"]:
        errors.append("П4: CSV генератора рабочего дерева отличается от CSV базового генератора")
    if "head" in out and out["head"] != committed:
        errors.append("П4: CSV генератора рабочего дерева отличается от закоммиченного на базе")
    return errors


_P3_GUARD = textwrap.dedent('''
    import sys, types, socket
    sys.dont_write_bytecode = True

    # DL-05 (1): сеть запрещена: socket.socket подменён, kagglehub — заглушка, обращение к которой падает.
    class _NoSocket:
        def __init__(self, *a, **k):
            raise RuntimeError("socket.socket: сетевой вызов запрещён")
    socket.socket = _NoSocket
    stub = types.ModuleType("kagglehub")
    def _no_network(*a, **k):
        raise RuntimeError("kagglehub.dataset_download вызван: сетевой вызов запрещён")
    stub.dataset_download = _no_network
    sys.modules["kagglehub"] = stub
    try:                                   # проверка, что подмена реально стоит
        socket.socket()
    except RuntimeError:
        pass
    else:
        raise SystemExit("подмена socket.socket не действует")
    assert sys.modules["kagglehub"] is stub
''')

_P3_RUNNER = _P3_GUARD + textwrap.dedent('''
    import importlib.util
    import numpy as np, pandas as pd

    def synthetic_panel():
        weeks = pd.date_range("2013-01-07", "2015-07-20", freq="7D", name="week")
        stores = np.arange(1, 301)
        rng = np.random.default_rng(12345)
        revenue = pd.DataFrame(np.exp(rng.normal(10, 0.3, (len(weeks), len(stores)))),
                               index=weeks, columns=pd.Index(stores, name="Store"))
        kinds = ["a", "a", "b", "c", "d"]
        info = pd.DataFrame({"StoreType": [kinds[i % 5] for i in range(len(stores))]},
                            index=pd.Index(stores, name="Store"))
        return revenue, info

    for name, path, out in (("gen_base", sys.argv[1], sys.argv[3]), ("gen_head", sys.argv[2], sys.argv[4])):
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.weekly_panel = synthetic_panel
        table = mod.generate()
        # DL-05 (2): панель покрывает все ветки generate (явный перечень случаев)
        assert table["in_pool"].sum() == mod.POOL_FORMAT_A + mod.POOL_OTHER, "пул: оба формата заполнены"
        assert table["business_list"].sum() == mod.BUSINESS_SIZE, "список директора полон"
        assert table["stockout_if_treated"].sum() == int((mod.POOL_FORMAT_A + mod.POOL_OTHER) * mod.STOCKOUT_SHARE)
        assert ((table["in_pool"] == 1) & (table["business_list"] == 1)).sum() == 0, "пул и список не пересекаются"
        assert table["traffic_uplift"].nunique() > 1 and table["check_uplift"].nunique() > 1
        weeks = synthetic_panel()[0].index
        wave = pd.Timestamp(mod.WAVE1_START)
        for label, lo, hi in (("summer", "2013-07-01", "2013-09-02"), ("spring", "2013-03-04", "2013-05-06"),
                              ("pre", wave - pd.Timedelta(weeks=mod.PRE_WEEKS), wave)):
            assert ((weeks >= lo) & (weeks < hi)).sum() > 0, "окно " + label + " пусто"
        fmt = synthetic_panel()[1]["StoreType"].reindex(table["store"]).to_numpy() == "a"
        assert fmt.any() and (~fmt).any(), "нужны магазины формата a и остальных"
        assert table.loc[fmt, "check_uplift"].mean() > table.loc[~fmt, "check_uplift"].mean(), "обе группы check_uplift"
        table.to_csv(out, index=False)
''')


_BRANCH_NODES = (ast.If, ast.IfExp, ast.For, ast.While, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)


def p3_branching_errors_src(src: str, label: str) -> list[str]:
    """DL-05 (2): синтетическая панель покрывает `generate` П3, пока в ней нет ветвлений и циклов.

    Появление If/IfExp/For/While/comprehension в `generate` делает вывод «панель покрывает все ветки» недействительным."""
    errors = []
    for node in ast.parse(src).body:
        if isinstance(node, ast.FunctionDef) and node.name == "generate":
            for sub in ast.walk(node):
                if isinstance(sub, _BRANCH_NODES):
                    errors.append(f"{label}: в generate П3 появилось {type(sub).__name__} (строка {sub.lineno}): "
                                  "расширьте перечень покрытия синтетической панели")
    return errors


def generator_run_errors_p3(base: str, head: Path, work: Path, timeout: int = 300) -> list[str]:
    """Критерий 5в, П3 (DL-05): эквивалентность базы и HEAD на синтетической панели.

    Это НЕ проверка воспроизводимости П3 (реальные данные Rossmann недоступны без сети): `weekly_panel` обоих
    модулей подменён одной детерминированной панелью, `kagglehub` — заглушка без сети; `to_csv` равны побайтно.
    Панель покрывает все ветки `generate`: 300 магазинов, форматы a/b/c/d (a — 120), в `rest` хватает форматов
    a (>= 60) и не-a (>= 20) для пула, 40 магазинов списка директора, 1/3 пула в stockout (проверяется в запуске)."""
    rel = f"{_folder(base, 'П3')}/{GENERATORS['П3']}"
    br = (p3_branching_errors_src(_show_bytes(base, rel).decode("utf-8"), "база")
          + p3_branching_errors_src(_head_bytes(head, rel).decode("utf-8"), "дерево"))
    if br:
        return br
    work.mkdir(parents=True, exist_ok=True)
    (work / "gen_base_src.py").write_bytes(_show_bytes(base, rel))
    (work / "gen_head_src.py").write_bytes(_head_bytes(head, rel))
    (work / "runner.py").write_text(_P3_RUNNER, encoding="utf-8")
    args = [str(work / "gen_base_src.py"), str(work / "gen_head_src.py"), str(work / "base.csv"), str(work / "head.csv")]
    p = subprocess.run([sys.executable, "-I", str(work / "runner.py"), *args], cwd=work, capture_output=True, timeout=timeout)
    if p.returncode != 0:
        return [f"П3: запуск с синтетической панелью упал: {p.stderr.decode('utf-8', 'replace')[-400:]}"]
    if (work / "base.csv").read_bytes() != (work / "head.csv").read_bytes():
        return ["П3: нет эквивалентности базы и HEAD на синтетической панели: generate() даёт другой CSV"]
    return []


def hours_errors(base: str, head: Path) -> list[str]:
    """Критерий 6 (INV-8): blob tests/hours_canon.py в дереве = blob на базе."""
    want = _git("rev-parse", f"{base}:{HOURS_CANON}").decode().strip()
    f = Path(head) / HOURS_CANON
    if not f.is_file():
        return [f"{HOURS_CANON} отсутствует"]
    if _blob_oid(f.read_bytes()) != want:
        return [f"{HOURS_CANON} изменён относительно базы"]
    return []


# ---------------------------------------------------------------- тесты на рабочем дереве

@pytest.fixture(scope="module")
def base():
    return resolve_base()


def _fmt(errors):
    return "\n".join(errors)


def test_inv_1_core_bytes_equal_base(base):
    """AI04-INV-1: 01–08, П1, П2 побайтно равны базе, новых файлов нет."""
    errs = core_files_errors(base, REPO)
    assert not errs, _fmt(errs)


def test_inv_1_stopwords_absent(base):
    """AI04-INV-1: стоп-слова отсутствуют в ядре на базе и в дереве."""
    errs = stopword_errors(base, REPO)
    assert not errs, _fmt(errs)


def test_inv_2_solution_assert_not_decreased(base):
    """AI04-INV-2: solution/assert в П1–П4 не уменьшились (пары база -> сейчас печатаются)."""
    log: list[str] = []
    errs = counts_errors(base, REPO, log=log)
    print("\n".join(log))
    assert not errs, _fmt(errs)


def test_inv_3_calc_cells_preserved(base):
    """AI04-INV-3: базовые code-ячейки П3/П4 сохранены."""
    errs = calc_cells_errors(base, REPO)
    assert not errs, _fmt(errs)


def test_inv_4_csv_and_readme_equal_base(base):
    """AI04-INV-4 (а): CSV и README П3/П4 равны базе."""
    errs = csv_readme_errors(base, REPO)
    assert not errs, _fmt(errs)


def test_inv_4_generators_ast(base):
    """AI04-INV-4 (б): правило AST для генераторов П3/П4."""
    errs = generator_ast_errors(base, REPO)
    assert not errs, _fmt(errs)


def test_inv_4_generator_run_p4(base, tmp_path):
    """AI04-INV-4 (в): П4 — CSV генератора дерева = CSV базового = закоммиченный."""
    errs = generator_run_errors_p4(base, REPO, tmp_path)
    assert not errs, _fmt(errs)


def test_inv_4_generator_run_p3(base, tmp_path):
    """AI04-INV-4 (в): П3 — эквивалентность базы и HEAD на синтетической панели (не воспроизводимость)."""
    errs = generator_run_errors_p3(base, REPO, tmp_path)
    print("П3: эквивалентность базы и HEAD на синтетической панели (не воспроизводимость на Rossmann):",
          "подтверждена" if not errs else "НЕ подтверждена")
    assert not errs, _fmt(errs)


def test_inv_5_hours_canon_blob(base):
    """AI04-INV-5: blob tests/hours_canon.py = blob на базе."""
    errs = hours_errors(base, REPO)
    assert not errs, _fmt(errs)


def test_inv_5_base_is_tag_content_accepted(base):
    """Разрешённая база — коммит d74dd70 (не подменена)."""
    assert base.startswith("d74dd70")


# ---------------------------------------------------------------- негативные проверки (AI04-INV-7)

@pytest.fixture(scope="module")
def base_snapshot(tmp_path_factory, base):
    """Копия файлов базы (П1–П4, hours_canon) — источник для подложенных нарушений."""
    root = tmp_path_factory.mktemp("snapshot")
    paths = [_folder(base, k) for k in ("П1", "П2", "П3", "П4")] + [HOURS_CANON]
    tar = _git("archive", "--format=tar", base, "--", *paths)
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        t.extractall(root, filter="data")
    return root


@pytest.fixture
def head(base_snapshot, tmp_path):
    dst = tmp_path / "head"
    shutil.copytree(base_snapshot, dst)
    return dst


def _nb_path(base, head, key):
    return Path(head) / _folder(base, key) / "practice.ipynb"


def _load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def _save(p, nb):
    p.write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")


def _first_str_leaf(obj, skip=("output_type", "name", "execution_count", "metadata")):
    """Ссылка (контейнер, ключ) на первую текстовую строку в outputs."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in skip:
                continue
            if isinstance(v, str) and len(v) > 2:
                return obj, k
            r = _first_str_leaf(v, skip)
            if r:
                return r
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            if isinstance(v, str) and len(v) > 2:
                return obj, i
            r = _first_str_leaf(v, skip)
            if r:
                return r
    return None


def test_neg_baseline_clean_copy(base, head):
    """Контроль: нетронутая копия базы проходит все предикаты (иначе негативные тесты ничего не доказывают)."""
    assert core_files_errors(base, head, keys=["П1", "П2"]) == []
    assert counts_errors(base, head) == []
    assert stopword_errors(base, head, keys=["П1", "П2"]) == []
    assert calc_cells_errors(base, head) == []
    assert csv_readme_errors(base, head) == []
    assert generator_ast_errors(base, head) == []
    assert hours_errors(base, head) == []


def test_neg_1_p3_source_changed(base, head):
    p = _nb_path(base, head, "П3")
    nb = _load(p)
    cell = _code_cells(nb)[0]
    cid = cell["id"]
    cell["source"] = (cell["source"] if isinstance(cell["source"], list) else [cell["source"]]) + ["x"]
    _save(p, nb)
    errs = calc_cells_errors(base, head)
    assert any(cid in e and "source" in e for e in errs), errs


def test_neg_2_p3_outputs_changed(base, head):
    p = _nb_path(base, head, "П3")
    nb = _load(p)
    cell = next(c for c in _code_cells(nb) if c.get("outputs"))
    cid = cell["id"]
    container, k = _first_str_leaf(cell["outputs"])
    container[k] = container[k][:-1] + ("0" if container[k][-1] != "0" else "1")
    _save(p, nb)
    errs = calc_cells_errors(base, head)
    assert any(cid in e and "outputs" in e for e in errs), errs


def test_neg_3_p3_missing_tag_order(base, head):
    p = _nb_path(base, head, "П3")
    orig = _load(p)
    # удалена одна базовая code-ячейка -> missing
    nb = json.loads(json.dumps(orig))
    victim = _code_cells(nb)[5]["id"]
    nb["cells"] = [c for c in nb["cells"] if c.get("id") != victim]
    _save(p, nb)
    errs = calc_cells_errors(base, head)
    assert any(victim in e and "missing" in e for e in errs), errs
    # снят тег solution
    nb = json.loads(json.dumps(orig))
    sol = next(c for c in _code_cells(nb) if "solution" in c.get("metadata", {}).get("tags", []))
    sol["metadata"]["tags"] = [t for t in sol["metadata"]["tags"] if t != "solution"]
    _save(p, nb)
    errs = calc_cells_errors(base, head)
    assert any(sol["id"] in e and "tag" in e for e in errs), errs
    # переставлены две базовые code-ячейки
    nb = json.loads(json.dumps(orig))
    idx = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"]
    i, j = idx[2], idx[3]
    nb["cells"][i], nb["cells"][j] = nb["cells"][j], nb["cells"][i]
    _save(p, nb)
    errs = calc_cells_errors(base, head)
    assert any("order" in e for e in errs), errs
    assert not any("missing" in e for e in errs), errs


def test_neg_3b_duplicate_id(base, head):
    p = _nb_path(base, head, "П3")
    nb = _load(p)
    dup = json.loads(json.dumps(nb["cells"][-1]))
    dup["cell_type"], dup["source"], dup["metadata"] = "markdown", ["новая"], {}
    dup.pop("outputs", None), dup.pop("execution_count", None)
    dup["id"] = nb["cells"][0]["id"]
    nb["cells"].append(dup)
    _save(p, nb)
    assert any("id не уникальны" in e for e in calc_cells_errors(base, head))


def test_neg_4_csv_byte_changed(base, head):
    csv = Path(head) / _folder(base, "П4") / "data" / "hotdeals_ab.csv"
    data = bytearray(csv.read_bytes())
    data[len(data) // 2] ^= 0x01
    csv.write_bytes(bytes(data))
    errs = csv_readme_errors(base, head)
    assert any("csv изменён" in e for e in errs), errs


def test_neg_4b_extra_csv_and_readme(base, head):
    d = Path(head) / _folder(base, "П3")
    (d / "data" / "extra.csv").write_text("a\n1\n", encoding="utf-8")
    with open(d / "README.md", "a", encoding="utf-8") as f:
        f.write("\nправка\n")
    errs = csv_readme_errors(base, head)
    assert any("новый csv" in e for e in errs) and any("README изменён" in e for e in errs), errs


def _gen_path(base, head):
    return Path(head) / _folder(base, "П4") / GENERATORS["П4"]


def test_neg_5_generator_ast(base, head):
    g = _gen_path(base, head)
    orig = g.read_text(encoding="utf-8")
    # SEED = 2028
    assert "SEED = 2027" in orig
    g.write_text(orig.replace("SEED = 2027", "SEED = 2028"), encoding="utf-8")
    assert generator_ast_errors(base, head), "SEED не пойман"
    # изменён литерал в теле generate
    assert "100_000" in orig
    g.write_text(orig.replace("100_000", "100_001"), encoding="utf-8")
    assert generator_ast_errors(base, head), "литерал в generate не пойман"
    # второе присваивание TRUE_PARAMS ниже
    g.write_text(orig.replace('\nif __name__ == "__main__":', '\nTRUE_PARAMS = {}\n\n\nif __name__ == "__main__":'),
                 encoding="utf-8")
    errs = generator_ast_errors(base, head)
    assert any("TRUE_PARAMS" in e and "связано" in e for e in errs), errs
    # изменён/удалён оператор в теле __main__
    g.write_text(orig.replace("df = generate()", "df = generate(seed=1)"), encoding="utf-8")
    assert generator_ast_errors(base, head), "изменение __main__ не поймано"
    g.write_text(orig.replace("    print(df.groupby", "    pass  # print(df.groupby").split("\n    pass")[0] + "\n",
                 encoding="utf-8")
    assert generator_ast_errors(base, head), "удаление из __main__ не поймано"
    # удалена функция-помощник
    g.write_text(re.sub(r"def effect_by_cohort.*?\n\n\n", "", orig, flags=re.S), encoding="utf-8")
    assert generator_ast_errors(base, head), "удаление effect_by_cohort не поймано"


def test_neg_5b_generator_p3_constant(base, head):
    g = Path(head) / _folder(base, "П3") / GENERATORS["П3"]
    orig = g.read_text(encoding="utf-8")
    g.write_text(orig.replace("PRE_WEEKS = 12", "PRE_WEEKS = 13"), encoding="utf-8")
    assert generator_ast_errors(base, head), "PRE_WEEKS не пойман"


def test_neg_5c_generator_run_p4_seed(base, head, tmp_path):
    g = _gen_path(base, head)
    g.write_text(g.read_text(encoding="utf-8").replace("SEED = 2027", "SEED = 2028"), encoding="utf-8")
    errs = generator_run_errors_p4(base, head, tmp_path / "w")
    assert any("отличается" in e for e in errs), errs


def test_neg_5d_generator_run_p3_constant(base, head, tmp_path):
    g = Path(head) / _folder(base, "П3") / GENERATORS["П3"]
    g.write_text(g.read_text(encoding="utf-8").replace("PRE_WEEKS = 12", "PRE_WEEKS = 20"), encoding="utf-8")
    errs = generator_run_errors_p3(base, head, tmp_path / "w")
    assert errs and "другой CSV" in errs[0], errs


def test_neg_6_hours_canon(base, head):
    f = Path(head) / HOURS_CANON
    with open(f, "a", encoding="utf-8") as fh:
        fh.write("\n# лишняя строка\n")
    assert hours_errors(base, head), "изменение hours_canon не поймано"


def test_neg_6_stopword_in_p1(base, head):
    p = _nb_path(base, head, "П1")
    nb = _load(p)
    nb["cells"].insert(1, {"cell_type": "markdown", "id": "neg-stop", "metadata": {}, "source": ["Попросите ChatGPT решить."]})
    _save(p, nb)
    errs = stopword_errors(base, head, keys=["П1"])
    assert any("ChatGPT" in e and "neg-stop" in e for e in errs), errs


def test_neg_6_core_p1_changed_and_added(base, head):
    d = Path(head) / _folder(base, "П1")
    with open(d / "README.md", "a", encoding="utf-8") as f:
        f.write("x")
    (d / "новый.txt").write_text("x", encoding="utf-8")
    errs = core_files_errors(base, head, keys=["П1"])
    assert any("изменён" in e for e in errs) and any("новый файл" in e for e in errs), errs
    (d / "README.md").unlink()
    assert any("удалён" in e for e in core_files_errors(base, head, keys=["П1"]))


def test_neg_6_counts_decreased(base, head):
    p = _nb_path(base, head, "П2")
    nb = _load(p)
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            c["source"] = [re.sub(r"\bassert\b", "pass  #", _src(c))]
    _save(p, nb)
    errs = counts_errors(base, head, keys=["П2"])
    assert any("assert" in e for e in errs), errs
    for c in nb["cells"]:
        c.get("metadata", {}).pop("tags", None)
    _save(p, nb)
    assert any("solution" in e for e in counts_errors(base, head, keys=["П2"]))


def test_neg_7_positive_control_additions(base, head):
    """Допустимые дополнения: новые ячейки с новыми id в П3 и новая функция + строка в __main__ в генераторе П4."""
    p = _nb_path(base, head, "П3")
    nb = _load(p)
    nb["cells"].append({"cell_type": "markdown", "id": "ai-new-md", "metadata": {}, "source": ["## Новый раздел"]})
    nb["cells"].append({"cell_type": "code", "id": "ai-new-code", "metadata": {}, "execution_count": None,
                        "outputs": [], "source": ["assert 1 + 1 == 2"]})
    _save(p, nb)
    assert calc_cells_errors(base, head) == []
    assert counts_errors(base, head) == []
    g = _gen_path(base, head)
    src = g.read_text(encoding="utf-8")
    src = src.replace('\n\nif __name__ == "__main__":', '\n\ndef check_scenario(df):\n    assert len(df) > 0\n\n\nif __name__ == "__main__":')
    src = src.rstrip("\n") + '\n    check_scenario(df)\n'
    g.write_text(src, encoding="utf-8")
    assert "check_scenario" in g.read_text(encoding="utf-8")
    assert generator_ast_errors(base, head) == []


def test_neg_8_p3_stub_and_socket_block_network(tmp_path):
    """AI04-INV-4 (в), DL-05 (1): заглушка kagglehub и подмена socket.socket бросают исключение."""
    for body, text in (("import kagglehub; kagglehub.dataset_download('x/y')", "kagglehub.dataset_download вызван"),
                       ("import socket; socket.socket()", "socket.socket")):
        p = subprocess.run([sys.executable, "-I", "-c", _P3_GUARD + body], cwd=tmp_path, capture_output=True)
        assert p.returncode != 0 and text in p.stderr.decode("utf-8", "replace"), (body, p.stderr[-300:])
    ok = subprocess.run([sys.executable, "-I", "-c", _P3_GUARD], cwd=tmp_path, capture_output=True)
    assert ok.returncode == 0, ok.stderr


def test_neg_9_p3_generate_branching_guard(base, head, tmp_path):
    """DL-05 (2): ветвление/цикл/comprehension в generate П3 ловится; на базе их нет."""
    g = Path(head) / _folder(base, "П3") / GENERATORS["П3"]
    orig = g.read_text(encoding="utf-8")
    assert p3_branching_errors_src(orig, "база") == []
    marker = "    rng = np.random.default_rng(seed)\n"
    assert marker in orig
    for extra in ("    if seed:\n        pass\n", "    x = 1 if seed else 2\n", "    for _ in range(1):\n        pass\n",
                  "    while False:\n        pass\n", "    y = [i for i in range(2)]\n"):
        g.write_text(orig.replace(marker, marker + extra, 1), encoding="utf-8")
        errs = generator_run_errors_p3(base, head, tmp_path / "w")
        assert errs and "появилось" in errs[0], (extra, errs)
