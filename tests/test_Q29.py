"""Тесты Q29 (specs/Q29.md): карты Q29_SOURCES в пяти файлах сверки чисел текста. INV-1…INV-5.

- Модули B05, B06b, B07a, B10c, B10d загружаются importlib из tests/ (рабочее дерево); данные берутся так же,
  как их берёт сам модуль (B05/B07a — рабочее дерево, B06b — q29_notebooks, B10c/B10d — REV модуля).
- Детекторы INV-2 и INV-3 работают с копиями данных в памяти; файлы на диске не меняются.
- INV-4: сравнение AST и счёт skip/xfail — BASE = родитель первого коммита «Q29:» (в git show); collect-only
  по одному файлу на BASE — во временном git worktree, который удаляется. Полный набор не запускается.
- INV-5: белый список файлов коммитов «Q29:».
- Слова вида «skip» и «xfail» в тексте этого файла — только в строках счёта INV-4 (не в маркерах pytest).
"""
import ast
import importlib.util
import re
import shutil
import subprocess
import sys
import tempfile
from functools import lru_cache
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parent
ROOT = TESTS.parent
if str(TESTS) not in sys.path:
    sys.path.insert(0, str(TESTS))

FILES = ("B05", "B06b", "B07a", "B10c", "B10d")
PROGRESS = ROOT / "docs" / "PROGRESS.md"


def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", check=True, stdin=subprocess.DEVNULL).stdout


def _q29_commits():
    rows = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H\t%s").splitlines()]
    return [h for h, s in rows if s.startswith("Q29:")]


Q29_COMMITS = _q29_commits()
assert Q29_COMMITS, "нет коммитов с темой «Q29:»"
Q29_BASE = f"{Q29_COMMITS[0]}^"
REV = "HEAD"


@lru_cache(maxsize=None)
def _mod(name):
    spec = importlib.util.spec_from_file_location(f"q29_under_{name}", TESTS / f"test_{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------- общие хелперы данных
def _txt(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _cid(c):
    return c.get("id") or (c.get("metadata") or {}).get("id")


def _code_ids(nb):
    return [_cid(c) for c in nb["cells"] if c.get("cell_type") == "code"]


def _md_items(nb):
    return [(_cid(c), _txt(c.get("source"))) for c in nb["cells"] if c.get("cell_type") == "markdown"]


def _by_id(nb):
    return {_cid(c): c for c in nb["cells"]}


@lru_cache(maxsize=None)
def _base_nb(name):
    m = _mod(name)
    return m._nb(m.BASE)


def _real(name):
    """Реальные данные проверки — те же, что берёт сам модуль в своём тесте INV-1/INV-4/INV-5."""
    m = _mod(name)
    if name == "B05":
        return m._nb()
    if name == "B07a":
        return m.load_nb()
    if name == "B06b":
        return m.q29_notebooks()
    return m._nb(m.REV)  # B10c, B10d


def _check(name, data, sources, base=None):
    """q29_check модуля (для B10c/B10d база — BASE модуля, если не передана явно)."""
    m = _mod(name)
    if name in ("B10c", "B10d"):
        return m.q29_check(data, sources, base_nb=base if base is not None else _base_nb(name))
    return m.q29_check(data, sources)


def _T_E(name, data):
    """Независимо от карты: T — контролируемые токены экстрактором модуля; E — закрытые обходными путями."""
    m = _mod(name)
    T, E = set(), set()
    if name == "B05":
        for cid, md in _md_items(data):
            for raw, x, _d in m._controlled_tokens(md):
                T.add((cid, raw))
                if any(abs(x - v) < 1e-12 for v in m.ALLOWED):
                    E.add((cid, raw))
    elif name == "B06b":
        for nb_key, (old, new, _head) in data.items():
            for co, cn in zip(old["cells"], new["cells"]):
                if cn.get("cell_type") != "markdown":
                    continue
                ot, nt = _txt(co.get("source")), _txt(cn.get("source"))
                if ot == nt:
                    continue
                for n in m.NUM.findall(nt):
                    T.add((nb_key, _cid(cn), n))
                    if m._present(n, ot):
                        E.add((nb_key, _cid(cn), n))
    elif name == "B07a":
        for cid, md in _md_items(data):
            for tok in m.extract_md_numbers(md):
                T.add((cid, tok))
                if tok in m.PLAN_PARAMS:
                    E.add((cid, tok))
    else:  # B10c, B10d
        head, base = _by_id(data), _by_id(m._nb(m.BASE))
        for cid in m.Q29_TARGETS:
            old = _txt(base[cid].get("source")) if cid in base else ""
            for n in m.NUM.findall(_txt(head[cid].get("source"))):
                T.add((cid, n))
                if m._present(n, old):
                    E.add((cid, n))
    return T, E


def _value_ids(name, data, key):
    """Допустимые id значения карты для ключа: code-ячейки нужного ноутбука/ревизии (B10c/B10d — из NEW_CODE_IDS)."""
    m = _mod(name)
    if name == "B06b":
        return _code_ids(data[key[0]][2])
    if name in ("B10c", "B10d"):
        code = set(_code_ids(data))
        return [i for i in m.NEW_CODE_IDS if i in code]
    return _code_ids(data)


# ---------------------------------------------------------------- INV-1: полнота и точность карты
@pytest.mark.parametrize("name", FILES)
def test_inv_1_q29_keys_complete_precise_and_unconfirmed_match(name):
    """INV-1 (контентный): множество ключей карты == T − E; значения — 1–2 code-ячейки; отвергнутые ключи
    на реальных данных == Q29_UNCONFIRMED; каждый ключ Q29_UNCONFIRMED упомянут в docs/PROGRESS.md."""
    m = _mod(name)
    data = _real(name)
    sources, unconf = m.Q29_SOURCES, m.Q29_UNCONFIRMED
    T, E = _T_E(name, data)
    need = T - E
    have = set(sources)
    assert have == need, (f"{name}: нет ключей {sorted(need - have, key=str)}; "
                          f"лишние {sorted(have - need, key=str)}")
    for key, ids in sources.items():
        assert isinstance(ids, tuple) and 1 <= len(ids) <= 2, f"{name} {key}: значение {ids!r} — не кортеж длины 1–2"
        assert len(set(ids)) == len(ids), f"{name} {key}: повтор id {ids!r}"
        allowed = set(_value_ids(name, data, key))
        bad_ids = [i for i in ids if i not in allowed]
        assert not bad_ids, f"{name} {key}: id {bad_ids} не code-ячейки нужного ноутбука/ревизии"
    bad = set(_check(name, data, sources))
    assert bad == set(unconf), (f"{name}: отвергнуто, но не в Q29_UNCONFIRMED: {sorted(bad - set(unconf), key=str)}; "
                                f"в Q29_UNCONFIRMED, но подтверждены: {sorted(set(unconf) - bad, key=str)}")
    # спека п. 5: запись — «ожидает решения» с файлом, ячейкой и числом; строка должна содержать все четыре признака
    lines = [ln for ln in PROGRESS.read_text(encoding="utf-8").splitlines() if "ожидает решения" in ln.lower()]
    no_record = []
    for key in unconf:
        cid, tok = key[-2], key[-1]
        pat = re.compile(rf"(?<![\d.,]){re.escape(tok)}(?![\d.,])")
        if not any(f"test_{name}" in ln and cid in ln and pat.search(ln) for ln in lines):
            no_record.append(key)
    assert not no_record, (f"{name}: нет строки в docs/PROGRESS.md (ячейка и число) для Q29_UNCONFIRMED: "
                           f"{sorted(no_record, key=str)}")
    print(f"\n[info] Q29 INV-1 test_{name}.py: ключей {len(sources)}, T−E = {len(need)}, "
          f"отвергнуто = {len(bad)}, Q29_UNCONFIRMED = {len(unconf)}")


# ---------------------------------------------------------------- INV-2: детектор краснеет на подмене
def _map_cells(nb, fn):
    return {**nb, "cells": [fn(c) for c in nb["cells"]]}


def _cleared(name, data, ids, clear_source, nb_key=None):
    """Копия данных в памяти: у code-ячеек ids очищены outputs (и source, если clear_source)."""
    def fn(c):
        if c.get("cell_type") == "code" and _cid(c) in ids:
            c = {**c, "outputs": []}
            if clear_source:
                c["source"] = ""
        return c

    if name == "B06b":
        return {k: (o, n, _map_cells(h, fn) if k == nb_key else h) for k, (o, n, h) in data.items()}
    return _map_cells(data, fn)


@pytest.mark.parametrize("name", FILES)
def test_inv_2_detector_red_on_source_substitution_and_cleared_source(name):
    """INV-2 (контентный): на каждом ключе k (не в Q29_UNCONFIRMED): (а) карта, где k указывает на другую
    code-ячейку, не подтверждающую токен по компаратору модуля, → k отвергнут; (б) очистка выводов
    (и source для B10c/B10d) ячеек Q29_SOURCES[k] в памяти → k отвергнут. Нет такой ячейки — провал."""
    m = _mod(name)
    data = _real(name)
    sources = m.Q29_SOURCES
    keys = [k for k in sources if k not in set(m.Q29_UNCONFIRMED)]
    clear_src = name in ("B10c", "B10d")
    problems, n_a, n_b = [], 0, 0
    for k in keys:
        nb_key = k[0] if name == "B06b" else None
        sub = None
        for c in _value_ids(name, data, k):
            if c in sources[k]:
                continue
            if k in _check(name, data, {**sources, k: (c,)}):
                sub = c
                break
        if sub is None:
            problems.append(f"{k}: нет другой code-ячейки, подмена на которую делает ключ красным (провал, не пропуск)")
        else:
            n_a += 1
        cleared = _cleared(name, data, set(sources[k]), clear_src, nb_key)
        if k in _check(name, cleared, sources):
            n_b += 1
        else:
            problems.append(f"{k}: очистка выводов ячеек {sources[k]} не делает ключ красным")
    print(f"\n[info] Q29 INV-2 test_{name}.py: ключей {len(keys)}; подмена красная {n_a}; очистка красная {n_b}"
          + ("; корпус ключей пуст — проверка вырождена" if not keys else ""))
    assert not problems, f"{name}: " + "; ".join(problems)


# ---------------------------------------------------------------- INV-3: пул действительно сужен
def _code_cell(cid, out):
    return {"cell_type": "code", "id": cid, "source": "", "metadata": {}, "execution_count": 1,
            "outputs": [{"output_type": "stream", "name": "stdout", "text": out + "\n"}]}


def _md_cell(cid, text):
    return {"cell_type": "markdown", "id": cid, "source": text, "metadata": {}}


def _synthetic(name, token):
    """Синтетика INV-3: ячейка src печатает 0.5, ячейка other печатает 0.27 (для B05 — токен 0.3 при чужом 0.27;
    для остальных other печатает сам токен 0.27), md содержит токен. Возвращает (данные, ключ, src_id, other_id, base)."""
    m = _mod(name)
    if name == "B06b":
        base = {"cells": [_md_cell("m1", "старый текст")]}
        tip = {"cells": [_md_cell("m1", f"новый текст {token}")]}
        head = {"cells": [_md_cell("m1", f"новый текст {token}"), _code_cell("src", "0.5"), _code_cell("other", token)]}
        return {"13": (base, tip, head)}, ("13", "m1", token), "src", "other", None
    if name in ("B05", "B07a"):
        nb = {"cells": [_code_cell("src", "0.5"), _code_cell("other", "0.27"), _md_cell("md", f"Доля {token} в тесте.")]}
        return nb, ("md", token), "src", "other", None
    # B10c, B10d: все Q29_TARGETS присутствуют (иначе q29_keys падает), база пуста → все токены «новые»
    md_id, src_id, other_id = m.NEW_MD_IDS[0], m.NEW_CODE_IDS[0], m.NEW_CODE_IDS[1]
    cells = [_md_cell(c, f"Доля {token} в тесте." if c == md_id else "") for c in m.Q29_TARGETS]
    cells += [_code_cell(src_id, "0.5"), _code_cell(other_id, token)]
    return {"cells": cells}, (md_id, token), src_id, other_id, {"cells": []}


@pytest.mark.parametrize("name", FILES)
def test_inv_3_narrowed_pool_rejects_foreign_confirmation(name):
    """INV-3 (контентный): синтетика. Для B05 — токен 0.3 при чужом выводе 0.27 (прежний _matches(0.3, 1, [0.27])
    истинен, т.е. пул принял бы); карта на src → ключ отвергнут; на other → принят; на оба (прежний пул) → принят.
    Для остальных — токен 0.27 при выводе other = 0.27."""
    m = _mod(name)
    token = "0.3" if name == "B05" else "0.27"
    if name == "B05":
        assert m._matches(0.3, 1, [0.27]), "прежний компаратор должен принимать 0.3 при 0.27 (фиксация пула)"
    data, key, src, other, base = _synthetic(name, token)
    rej = _check(name, data, {key: (src,)}, base)
    assert key in rej, f"{name}: ключ {key} при карте на src принят — пул не сужен"
    acc = _check(name, data, {key: (other,)}, base)
    assert key not in acc, f"{name}: ключ {key} при карте на other отвергнут — синтетика или компаратор сломаны"
    pool = _check(name, data, {key: (src, other)}, base)
    assert key not in pool, f"{name}: ключ {key} при карте на оба — отвергнут; контроль пула нарушен"
    print(f"\n[info] Q29 INV-3 test_{name}.py: токен {token!r}: src → отвергнут, other → принят, оба → принят")


# ---------------------------------------------------------------- INV-4: проверки не ослаблены
COMPARATORS = {
    "B05": ["_matches", "_controlled_tokens", "ALLOWED", "PERMITTED_EXC"],
    "B06b": ["_present", "NUM"],
    "B07a": ["extract_md_numbers", "PLAN_PARAMS", "PCT_RE", "DEC_RE"],
    "B10c": ["_unsupported_numbers", "NUM"],
    "B10d": ["_unsupported_numbers", "NUM"],
}


def _rel(name):
    return f"tests/test_{name}.py"


def _rev_text(rev, name):
    return _git("show", f"{rev}:{_rel(name)}")


def _top_dump(text, names):
    tree = ast.parse(text)
    out = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in names:
            out[node.name] = ast.dump(node)
        elif isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id in names:
                    out[t.id] = ast.dump(node)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id in names:
            out[node.target.id] = ast.dump(node)
    return out


@pytest.mark.parametrize("name", FILES)
def test_inv_4_comparators_and_extractors_ast_equal_base_rev(name):
    """INV-4 (структурный): функции-компараторы и экстракторы (и константы) — ast.dump на BASE и REV равны."""
    names = COMPARATORS[name]
    assert names, f"{name}: список компараторов пуст"
    base = _top_dump(_rev_text(Q29_BASE, name), names)
    rev = _top_dump(_rev_text(REV, name), names)
    assert set(base) == set(names), f"{name}: на BASE нет {sorted(set(names) - set(base))}"
    assert set(rev) == set(names), f"{name}: на REV нет {sorted(set(names) - set(rev))}"
    changed = [n for n in names if base[n] != rev[n]]
    assert not changed, f"{name}: изменены компараторы/экстракторы: {changed}"


@pytest.fixture(scope="module")
def base_worktree():
    tmp = tempfile.mkdtemp(prefix="q29-base-")
    wt = Path(tmp) / "wt"
    _git("worktree", "add", "--detach", str(wt), Q29_BASE)
    try:
        yield wt
    finally:
        subprocess.run(["git", "worktree", "remove", "--force", str(wt)], cwd=ROOT, capture_output=True,
                       stdin=subprocess.DEVNULL)
        subprocess.run(["git", "worktree", "prune"], cwd=ROOT, capture_output=True, stdin=subprocess.DEVNULL)
        shutil.rmtree(tmp, ignore_errors=True)


def _collect_ids(cwd, name):
    r = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", _rel(name)],
                       cwd=cwd, capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=900)
    assert r.returncode == 0, f"collect-only {cwd}/{_rel(name)}: {r.stdout[-1500:]}{r.stderr[-1500:]}"
    return {ln.strip() for ln in r.stdout.splitlines() if "::" in ln}


@pytest.mark.parametrize("name", FILES)
def test_inv_4_collect_only_node_ids_superset_base_rev(name, base_worktree):
    """INV-4 (структурный): node-id файла на REV ⊇ node-id на BASE (имена тестов сохранены, ничего не потеряно)."""
    base_ids = _collect_ids(base_worktree, name)
    rev_ids = _collect_ids(ROOT, name)
    assert base_ids, f"{name}: на BASE collect-only пуст"
    missing = sorted(base_ids - rev_ids)
    assert not missing, f"{name}: на REV пропали node-id: {missing}"
    print(f"\n[info] Q29 INV-4 test_{name}.py: node-id BASE {len(base_ids)}, REV {len(rev_ids)}")


@pytest.mark.parametrize("name", FILES)
def test_inv_4_skip_xfail_count_not_grown(name):
    """INV-4 (структурный): число вхождений skip|xfail (re.I) в файле на REV не больше, чем на BASE."""
    pat = re.compile(r"skip|xfail", re.I)
    b = len(pat.findall(_rev_text(Q29_BASE, name)))
    r = len(pat.findall(_rev_text(REV, name)))
    assert r <= b, f"{name}: вхождений skip|xfail выросло: BASE {b} → REV {r}"


# ---------------------------------------------------------------- INV-5: границы коммитов
ALLOWED_FILES = {
    "tests/test_B05.py", "tests/test_B06b.py", "tests/test_B07a.py", "tests/test_B10c.py", "tests/test_B10d.py",
    "tests/test_Q29.py", "tests/README.md", "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md", "specs/Q29.md",
}
ALLOWED_REPORT = re.compile(r"reports/[^/]*Q29[^/]*\.md")


def test_inv_5_q29_commits_touch_only_allowed_files():
    """INV-5 (контентный, границы): объединение файлов коммитов «Q29:» ⊂ «Можно менять»; *.ipynb нет."""
    touched = set()
    for h in Q29_COMMITS:
        touched |= set(_git("diff-tree", "--no-commit-id", "--name-only", "-r", h).splitlines())
    print(f"\n[info] Q29 INV-5: коммитов {len(Q29_COMMITS)}, файлов {len(touched)}: {sorted(touched)}")
    outside = sorted(f for f in touched if f not in ALLOWED_FILES and not ALLOWED_REPORT.fullmatch(f))
    assert not outside, f"файлы вне белого списка Q29: {outside}"
    nb = sorted(f for f in touched if f.endswith(".ipynb"))
    assert not nb, f"коммиты Q29 трогают ноутбуки: {nb}"
    assert "tests/numcheck.py" not in touched
