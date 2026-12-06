"""Тесты Q26: лекция 07, ячейка 3b9de2059c82 — направление смещения разброса при отборе (specs/Q26.md, INV-1…INV-4).

BASE = родитель первого коммита «Q26:»; REV = последний «Q26:» с *.ipynb (env Q26_REV переопределяет;
на состоянии до задачи INV-1 обязан падать). Тексты читаются через git show, сети нет.
"""
import json
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NB07 = "1. Дизайн и анализ экспериментов/07. Опасность малой мощности. Ошибки S и M типов/lecture.ipynb"
CELL = "3b9de2059c82"
TAU = "b10d2-07-tau"
OLD = "а если в истории только значимые тесты, он завышен отбором."
NEW = ("а если в истории только значимые тесты, он ещё и смещён отбором, причём не обязательно вверх: "
       "отбор «победителей» одного знака его сужает, а двусторонний отбор при среднем эффекте около нуля "
       "расширяет (подробнее — ниже в этом разделе).")
ALLOWED = {NB07, "tests/test_Q26.py", "tests/README.md", "specs/Q26.md", "docs/PROGRESS.md",
           "IMPROVEMENT-BACKLOG.md"}


def _git(*a):
    return subprocess.run(["git", "-c", "core.quotepath=off", *a], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", check=True).stdout


def _files(c):
    return {f for f in _git("show", "--name-only", "--format=", c).splitlines() if f}


_rows = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H\t%s").splitlines()]
COMMITS = [h for h, s in _rows if s.startswith("Q26:")]
assert COMMITS, "нет коммитов «Q26:»"
NB_COMMITS = [h for h in COMMITS if any(f.endswith(".ipynb") for f in _files(h))]
BASE = f"{COMMITS[0]}^"
REV = os.environ.get("Q26_REV") or NB_COMMITS[-1]


def _nb(rev):
    r = subprocess.run(["git", "show", f"{rev}:{NB07}"], cwd=ROOT, capture_output=True, check=True)
    return json.loads(r.stdout.decode("utf-8"))


def _id(c):
    return c.get("id") or c.get("metadata", {}).get("id")


def _src(c):
    s = c.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def _cell(nb, cid):
    m = [c for c in nb["cells"] if _id(c) == cid]
    assert len(m) == 1
    return m[0]


def _inv1(nb):
    t = _src(_cell(nb, CELL))
    if "завышен отбором" in t or NEW not in t:
        return False
    s = t.index("сужает")
    r = t.index("расширяет")
    ok = t.rfind("одного знака", 0, s) != -1 and t.rfind("двусторонний отбор", 0, r) != -1
    ok = ok and "." not in t[t.index("одного знака"):s].replace("т.е.", "")
    ids = [_id(c) for c in nb["cells"]]
    return ok and ids.index(CELL) < ids.index(TAU)


def test_inv1_content():
    assert _inv1(_nb(REV))


def test_inv1_detector_base():
    assert not _inv1(_nb(BASE))


def test_inv2_consistency():
    nb, base = _nb(REV), _nb(BASE)
    assert _cell(nb, TAU) == _cell(base, TAU)
    tau = _src(_cell(nb, TAU))
    assert "завышенным" in tau and "заниженным" in tau
    joined = _src(_cell(nb, CELL)) + "\n" + tau
    assert not re.search(r"(разброс|s\^2|он)\s+(завышен|занижен)\s+отбором", joined)


def test_inv3_only_replacement():
    nb, base = _nb(REV), _nb(BASE)
    assert _src(_cell(nb, CELL)) == _src(_cell(base, CELL)).replace(OLD, NEW)
    assert _src(_cell(base, CELL)).count(OLD) == 1
    assert len(nb["cells"]) == len(base["cells"])
    for a, b in zip(nb["cells"], base["cells"]):
        if _id(a) != CELL:
            assert a == b
    assert {k: v for k, v in nb.items() if k != "cells"} == {k: v for k, v in base.items() if k != "cells"}
    num = lambda c: re.findall(r"\d+(?:[.,]\d+)?", _src(c))
    assert num(_cell(nb, CELL)) == num(_cell(base, CELL))


def test_inv4_files():
    for c in COMMITS:
        fs = _files(c)
        bad = {f for f in fs if f not in ALLOWED and not re.fullmatch(r"reports/[a-z]+-Q26\.md", f)}
        assert not bad, bad
        assert {f for f in fs if f.endswith(".ipynb")} <= {NB07}


def test_inv3_raw_file_one_line_diff():
    # Сырой файл 07: ровно одна изменённая строка, и это строка ячейки 3b9de2059c82 (git diff --stat = 1 строка).
    # Побайтное равенство b10d2-07-tau (INV-2) следует из того, что диф не задевает её строки.
    def raw(rev):
        return subprocess.run(["git", "show", f"{rev}:{NB07}"], cwd=ROOT, capture_output=True,
                              check=True).stdout.decode("utf-8").splitlines()
    base, rev = raw(BASE), raw(REV)
    assert len(base) == len(rev)
    diff = [i for i, (a, b) in enumerate(zip(base, rev)) if a != b]
    assert len(diff) == 1, diff
    assert OLD in base[diff[0]] and NEW in rev[diff[0]]
    assert base[diff[0]].replace(OLD, NEW) == rev[diff[0]]
