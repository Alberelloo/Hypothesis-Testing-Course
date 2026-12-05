"""Q16 (specs/Q16.md): «+0.2», «05», «08» в явном списке объяснённых токенов tests/num_explained.py."""
import copy
import inspect
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import num_explained as ne  # noqa: E402
import numcheck  # noqa: E402
import test_B04  # noqa: E402
import test_B06c  # noqa: E402

ROOT = ne.ROOT
TESTS = ROOT / "tests"


def _cells(lesson):
    return json.loads((ROOT / ne.NOTEBOOKS[lesson]).read_text(encoding="utf-8"))["cells"]


def _cid(c):
    return c.get("id") or (c.get("metadata") or {}).get("id")


def _by_id(cells, cid):
    return next(c for c in cells if _cid(c) == cid)


def _set_src(c, text):
    c["source"] = [text]


def _entry(token):
    return next(e for e in ne.EXPLAINED if e["token"] == token)


def _replace_in_md(cells, old, new, count=1):
    n = 0
    for c in cells:
        if c.get("cell_type") == "markdown":
            s = ne._j(c["source"])
            if old in s:
                _set_src(c, s.replace(old, new))
                n += 1
    assert n == count, (old, n)


# ---------------------------------------------------------------- INV-1
def test_inv_1_explained_list_structure():
    assert {(e["lesson"], e["token"]) for e in ne.EXPLAINED} == {("П4", "+0.2"), ("04", "05"), ("04", "08")}
    assert len(ne.EXPLAINED) == 3
    req = {"value": ("src_cell", "src_pattern"), "lesson_ref": ("ref_lesson", "ref_marker")}
    for e in ne.EXPLAINED:
        assert len(e["reason"]) >= 30
        assert e["kind"] in req
        assert all(e.get(f) for f in req[e["kind"]])
        assert e["token"] in ne.CONSUMER_RE[e["lesson"]].findall(e["anchor"])
    assert "NUM_EXCLUDED" not in (TESTS / "test_B04.py").read_text(encoding="utf-8")
    funcs = [test_B04._nums, test_B04._t2_unconfirmed, test_B04._t2_actual,
             test_B06c.test_inv_4_signed_numbers_of_cell_087_are_in_cell_086_output]
    bad = ["'05'", '"05"', "'08'", '"08"', "'+0.2'", '"+0.2"']
    for f in funcs:
        src = inspect.getsource(f)
        assert not [b for b in bad if b in src], f.__name__


# ---------------------------------------------------------------- INV-2
def test_inv_2_head_errors_empty_and_reason_of_plus_02():
    assert ne.errors("04") == []
    assert ne.errors("П4") == []
    e = _entry("+0.2")
    out = numcheck._output_text(_by_id(_cells("П4"), e["src_cell"]))
    ms = re.findall(r"Дни 8–28: ([+-]\d+\.\d+) п\.п\.", out)
    assert len(ms) == 1
    v = float(ms[0])
    print(f"\nДни 8–28: {v}")
    assert abs(v - 0.2) <= 0.05


# ---------------------------------------------------------------- INV-3
def test_inv_3_old_check_accepts_plus_03_by_coincidence_new_reason_rejects():
    cells = _cells("П4")
    assert numcheck.confirm("+0.3", [_by_id(cells, "cell-086")]) is True  # ловушка общей сверки
    e = dict(_entry("+0.2"), token="+0.3", anchor=_entry("+0.2")["anchor"].replace("+0.2", "+0.3"))
    cs = copy.deepcopy(cells)
    _replace_in_md(cs, "около +0.2 п.п.", "около +0.3 п.п.")
    assert ne.verify(e, cs)


# ---------------------------------------------------------------- INV-4
def test_inv_4_control_unmutated_is_clean():
    assert ne.errors("04", copy.deepcopy(_cells("04"))) == []
    assert ne.errors("П4", copy.deepcopy(_cells("П4"))) == []


def test_inv_4a_p4_text_changed():
    cs = copy.deepcopy(_cells("П4"))
    _replace_in_md(cs, "около +0.2 п.п.", "около +0.3 п.п.")
    assert ne.errors("П4", cs)  # то же вызывает test_B06c INV-4


def test_inv_4b_p4_output_changed():
    cs = copy.deepcopy(_cells("П4"))
    c = _by_id(cs, "cell-072")
    n = 0
    for o in c["outputs"]:
        if o.get("output_type") == "stream":
            o["text"] = [t.replace("+0.17", "+0.47") for t in o["text"]]
            n += 1
    assert n and "+0.47" in numcheck._output_text(c)
    assert ne.errors("П4", cs)


def test_inv_4c_04_lesson_05_changed():
    cs = copy.deepcopy(_cells("04"))
    _replace_in_md(cs, "занятие 05", "занятие 06")
    assert ne.errors("04", cs)
    with pytest.raises(AssertionError):
        assert not ne.errors("04", cs)  # то же утверждение стоит первой строкой test_B04 INV-5


def test_inv_4d_04_lesson_08_changed():
    cs = copy.deepcopy(_cells("04"))
    _replace_in_md(cs, "занятие 08", "занятие 09")
    assert ne.errors("04", cs)


def test_inv_4e_missing_folder():
    assert ne.verify(dict(_entry("05"), ref_lesson="99"), _cells("04"))


def test_inv_4f_missing_marker():
    assert ne.verify(dict(_entry("05"), ref_marker="НЕТ_ТАКОГО_МАРКЕРА"), _cells("04"))


def test_inv_4g_anchor_duplicated():
    cs = copy.deepcopy(_cells("04"))
    cs.append({"cell_type": "markdown", "metadata": {}, "source": [_entry("05")["anchor"]]})
    errs = ne.errors("04", cs)
    assert any("«05»" in m and "один" in m for m in errs), errs


# ---------------------------------------------------------------- INV-5
def test_inv_5_strip_and_signed_set():
    cells = _cells("П4")
    src = ne._j(_by_id(cells, "cell-087")["source"])
    signed = set(re.findall(r"[+-]\d+\.\d+", ne.strip(src, "П4")))
    assert "+0.2" not in signed
    assert {"+0.94", "+0.47"} <= signed
    assert "+0.2" in set(re.findall(r"[+-]\d+\.\d+", src))


def test_inv_5_consumer_tests_pass():
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-m", "not slow", "-p", "no:cacheprovider",
                        "tests/test_B04.py", "tests/test_B06c.py", "tests/test_Q11.py"],
                       cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=1500)
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-1000:]


# ---------------------------------------------------------------- INV-6
def test_inv_6_commit_files_whitelist():
    log = subprocess.run(["git", "log", "--format=%H%x09%s"], cwd=ROOT, capture_output=True, text=True,
                         stdin=subprocess.DEVNULL).stdout.splitlines()
    shas = [l.split("\t")[0] for l in log if re.match(r"^[0-9a-f]+\tQ16:", l)]
    allowed = {"tests/num_explained.py", "tests/test_B04.py", "tests/test_B06c.py", "tests/test_Q16.py",
               "tests/README.md", "specs/Q16.md", "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md"}
    files = set()
    for sha in shas:
        files |= set(subprocess.run(["git", "show", "--name-only", "--format=", sha], cwd=ROOT,
                                    capture_output=True, text=True,
                                    stdin=subprocess.DEVNULL).stdout.splitlines())
    extra = {f for f in files if f not in allowed and not re.fullmatch(r"reports/[^/]*Q16[^/]*", f)}
    assert not extra, extra
