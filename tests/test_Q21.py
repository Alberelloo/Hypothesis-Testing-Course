"""Тесты Q21 (тестер): П4 `cell-087` — «вдвое ниже MDE» → «меньше половины MDE»; механизм LATER_EDITS в test_Q05.

Спека specs/Q21.md, INV-1…INV-5 (имена `test_inv_N_…`). Детекторы — в памяти (`…_detector_…`).

Обозначения: BASE = родитель первого коммита «Q21:» (env `Q21_BASE` переопределяет); REV = последний коммит
«Q21:», меняющий *.ipynb (env `Q21_REV` переопределяет). REV определяется по коммиту, а не по HEAD: параллельные
задачи (Q22 и др.) меняют другие ячейки П4 на HEAD. Ноутбуки — через `git show` и `json.loads`.

INV-4 проверяет `tests/test_Q05.py` на HEAD подпроцессом pytest (`sys.executable -m pytest`), детектор — подпроцессом с
`Q05_LATER_FROM=<BASE>`. INV-5 — белый список файлов всех коммитов «Q21:».
"""
import ast
import copy
import json
import os
import re
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

import num_explained
import numcheck

ROOT = Path(__file__).resolve().parents[1]
P4 = "1. Дизайн и анализ экспериментов/П4. Последовательное тестирование/practice.ipynb"
CELL = "cell-087"
CELL_TAU = "cell-030"    # печатает «tau по формуле: …, MDE: 0.005»
CELL_LATE = "cell-072"   # печатает «Дни 8–28: +0.17 п.п. …»
CELL_OTHER = "cell-086"  # для детектора INV-3
OLD = "в поздних когортах около +0.2 п.п., что вдвое ниже MDE."
NEW = "в поздних когортах около +0.2 п.п., что меньше половины MDE."
WHITELIST = [
    re.compile(r"^" + re.escape(P4) + r"$"),
    re.compile(r"^tests/test_Q21\.py$"),
    re.compile(r"^tests/test_Q05\.py$"),
    re.compile(r"^tests/README\.md$"),
    re.compile(r"^specs/Q21\.md$"),
    re.compile(r"^reports/[^/]*Q21[^/]*$"),
    re.compile(r"^docs/PROGRESS\.md$"),
    re.compile(r"^IMPROVEMENT-BACKLOG\.md$"),
]


def _git(*args):
    r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=str(ROOT), stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, f"git {' '.join(args)}: {r.stderr}"
    return r.stdout


def _q21_commits():
    """(hash, subject) коммитов «Q21:» на HEAD, от старого к новому."""
    lines = _git("log", "--reverse", "--format=%H%x09%s", "HEAD").splitlines()
    return [tuple(ln.split("\t", 1)) for ln in lines if ln.split("\t", 1)[1].startswith("Q21:")]


def _rev_and_base():
    if os.environ.get("Q21_REV"):
        rev = _git("rev-parse", os.environ["Q21_REV"]).strip()
    else:
        rev = None
        for ln in _git("log", "--format=%H%x09%s", "HEAD", "--", "*.ipynb").splitlines():
            h, subj = ln.split("\t", 1)
            if subj.startswith("Q21:"):
                rev = h
                break
        assert rev, "нет коммита «Q21:», меняющего *.ipynb"
    if os.environ.get("Q21_BASE"):
        base = _git("rev-parse", os.environ["Q21_BASE"]).strip()
    else:
        base = _git("rev-parse", f"{_q21_commits()[0][0]}^").strip()
    return rev, base


REV, BASE = _rev_and_base()


def _show(rev, path):
    r = subprocess.run(["git", "-c", "core.quotepath=off", "show", f"{rev}:{path}"], cwd=str(ROOT),
                       stdin=subprocess.DEVNULL, capture_output=True)
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")
    return r.stdout.decode("utf-8")


def _nb(rev):
    return json.loads(_show(rev, P4))


def _cid(c):
    return c.get("id") or (c.get("metadata") or {}).get("id")


def _j(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _cell(nb, cid):
    found = [c for c in nb["cells"] if _cid(c) == cid]
    assert len(found) == 1, f"{cid}: найдено {len(found)}"
    return found[0]


def _src(nb, cid):
    return _j(_cell(nb, cid).get("source"))


# ---------------------------------------------------------------- INV-1: единственная замена в cell-087

def _inv1_pred(src):
    """Предикат спеки: «вдвое» нет и «меньше половины MDE» есть."""
    return "вдвое" not in src and NEW in src


def test_inv_1_cell_087_single_replacement():
    """INV-1 (крит. 1–2): cell-087 на REV = cell-087 на BASE с одной заменой OLD → NEW; «вдвое» нет, NEW есть."""
    base_src, rev_src = _src(_nb(BASE), CELL), _src(_nb(REV), CELL)
    assert base_src.count(OLD) == 1, f"OLD в BASE встречается {base_src.count(OLD)} раз"
    assert rev_src == base_src.replace(OLD, NEW), "cell-087 на REV отличается от BASE не единственной заменой"
    assert "вдвое" not in rev_src
    assert rev_src.count(NEW) == 1
    assert _inv1_pred(rev_src)


def test_inv_1_detector_base_fails_in_memory():
    """INV-1, детектор: предикат «нет вдвое и есть NEW» на BASE (с «вдвое») ложен."""
    base_src = _src(_nb(BASE), CELL)
    assert "вдвое" in base_src, "на BASE ожидалось «вдвое» в cell-087"
    assert not _inv1_pred(base_src)


# ---------------------------------------------------------------- INV-2: согласование с числами

def _outputs_matching(nb, pattern):
    """(cid, совпадения) для code-ячеек, в выводе которых есть pattern (regex)."""
    out = []
    for c in nb["cells"]:
        if c.get("cell_type") != "code":
            continue
        t = numcheck._output_text(c)
        ms = re.findall(pattern, t)
        if ms:
            out.append((_cid(c), ms))
    return out


def _inv2_values(nb):
    """L — поздняя оценка (п.п.) из cell-072; M — MDE в п.п. из единственной ячейки с «tau по формуле: … MDE: »; A — «+0.2» из cell-087."""
    late = _outputs_matching(nb, r"Дни 8–28: ([+-]\d+\.\d+) п\.п\.")
    assert [cid for cid, _ in late] == [CELL_LATE] and len(late[0][1]) == 1, late
    mde = [(cid, ms) for cid, ms in _outputs_matching(nb, r"tau по формуле: .*?MDE: (\d\.\d+)")]
    assert [cid for cid, _ in mde] == [CELL_TAU] and len(mde[0][1]) == 1, mde
    a = re.findall(r"около \+(\d\.\d+) п\.п\.", _src(nb, CELL))
    assert len(a) == 1, a
    L = Decimal(late[0][1][0])
    M = Decimal(mde[0][1][0]) * 100
    A = Decimal(a[0])
    return L, M, A


def _inv2_pred(L, M, A):
    """Предикат спеки: 2·L < M и 2·A < M (в п.п.)."""
    return 2 * L < M and 2 * A < M


def test_inv_2_late_effect_and_anchor_below_half_mde():
    """INV-2 (крит. 3): 2·(поздняя оценка cell-072) < MDE cell-030 и 2·0.2 < MDE (в п.п.) на REV;
    якорь «+0.2» сохранён, num_explained.errors("П4") на cells REV пуст."""
    nb = _nb(REV)
    L, M, A = _inv2_values(nb)
    print(f"\nL={L} п.п., MDE={M} п.п., A={A} п.п.; 2L={2 * L}, 2A={2 * A}")
    assert _inv2_pred(L, M, A), f"2·L={2 * L} или 2·A={2 * A} не меньше MDE={M} (п.п.)"
    assert "в поздних когортах около +0.2 п.п." in _src(nb, CELL)
    errs = num_explained.errors("П4", cells=nb["cells"])
    assert errs == [], errs


def test_inv_2_detector_late_026_fails_in_memory():
    """INV-2, детектор: подстановка L = 0.26 (2·0.26 = 0.52 > 0.5) делает предикат ложным."""
    nb = _nb(REV)
    _, M, A = _inv2_values(nb)
    assert not _inv2_pred(Decimal("0.26"), M, A)


# ---------------------------------------------------------------- INV-3: побайтно прочие ячейки (Q-INV-D)

def _inv3_errors(b, r):
    """Ошибки: порядок id, верхнеуровневые ключи кроме cells, ячейки вне CELL как json, у CELL — только source."""
    errs = []
    ids_b = [_cid(c) for c in b["cells"]]
    ids_r = [_cid(c) for c in r["cells"]]
    if ids_b != ids_r:
        errs.append("порядок или набор id различается")
        return errs
    for k in (set(b) | set(r)) - {"cells"}:
        if b.get(k) != r.get(k):
            errs.append(f"верхнеуровневое {k} различается")
    for cb, cr in zip(b["cells"], r["cells"]):
        cid = _cid(cb)
        if cid == CELL:
            strip = lambda c: {k: v for k, v in c.items() if k != "source"}
            if strip(cb) != strip(cr):
                errs.append(f"{cid}: различается не только source")
        elif json.dumps(cb, sort_keys=True, ensure_ascii=False) != json.dumps(cr, sort_keys=True, ensure_ascii=False):
            errs.append(f"{cid}: отличается от BASE")
    return errs


def test_inv_3_only_cell_087_source_differs_from_base():
    """INV-3 (крит. 4; Q-INV-D): все ячейки, кроме cell-087, и верхнеуровневые metadata/nbformat* равны BASE как json;
    у cell-087 различается только source."""
    errs = _inv3_errors(_nb(BASE), _nb(REV))
    assert errs == [], errs


def test_inv_3_detector_mutated_cell_086_fails_in_memory():
    """INV-3, детектор: мутация source cell-086 в памяти (хвост «x») даёт ошибку."""
    b, r = _nb(BASE), _nb(REV)
    m = copy.deepcopy(r)
    cell = _cell(m, CELL_OTHER)
    cell["source"] = _j(cell["source"]) + "x"
    errs = _inv3_errors(b, m)
    assert errs and any(CELL_OTHER in e for e in errs), errs


# ---------------------------------------------------------------- INV-4: согласование test_Q05 (LATER_EDITS)

def _later_edits_from_file(text):
    """Значение присваивания LATER_EDITS верхнего уровня в исходнике (ast)."""
    for node in ast.parse(text).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "LATER_EDITS" for t in node.targets):
            return ast.literal_eval(node.value)
    return None


def test_inv_4_test_q05_has_later_edit_entry_on_rev():
    """INV-4 (крит. 5), часть 1: tests/test_Q05.py на REV содержит LATER_EDITS == {"cell-087": "Q21"}."""
    assert _later_edits_from_file(_show(REV, "tests/test_Q05.py")) == {CELL: "Q21"}


def _run_pytest(args, env_extra):
    env = {k: v for k, v in os.environ.items() if k not in ("Q05_LATER_FROM", "Q05_REV", "Q05A_BASE")}
    env.update(env_extra)
    return subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *args],
                          cwd=str(ROOT), env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                          encoding="utf-8", timeout=900)


def test_inv_4_head_nb_boundary_no_violations():
    """INV-4 (крит. 5), часть 2: A-INV-3 в test_Q05 на HEAD зелёный (поздняя правка cell-087 учтена)."""
    r = _run_pytest(["tests/test_Q05.py::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source"], {})
    print("\n" + r.stdout[-1500:])
    assert r.returncode == 0, r.stdout[-3000:]


def test_inv_4_detector_later_from_base_names_cell_087():
    """INV-4, детектор: Q05_LATER_FROM=<BASE> отключает поздний коммит Q21 — A-INV-3 красный и называет cell-087."""
    r = _run_pytest(["tests/test_Q05.py::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source"],
                    {"Q05_LATER_FROM": BASE})
    print("\n" + r.stdout[-1500:])
    assert r.returncode != 0, "A-INV-3 должен быть красным при Q05_LATER_FROM=BASE"
    assert "failed" in r.stdout
    assert CELL in r.stdout, r.stdout[-3000:]


# ---------------------------------------------------------------- INV-5: белый список коммитов «Q21:»

def test_inv_5_q21_commits_touch_only_whitelisted_files():
    """INV-5 (крит. 6; Q-INV-B): объединение файлов всех коммитов «Q21:» ⊆ белый список спеки."""
    commits = _q21_commits()
    assert commits, "нет коммитов «Q21:»"
    files = set()
    for h, _ in commits:
        files |= set(filter(None, _git("show", "--name-only", "--format=", h).splitlines()))
    bad = sorted(f for f in files if not any(rx.match(f) for rx in WHITELIST))
    print(f"\nкоммиты Q21: {[h[:9] for h, _ in commits]}; файлы: {sorted(files)}")
    assert bad == [], f"вне белого списка: {bad}"
