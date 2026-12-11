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


def _nb_json(lesson):
    return json.loads((ROOT / ne.NOTEBOOKS[lesson]).read_text(encoding="utf-8"))


def _cells(lesson):
    return _nb_json(lesson)["cells"]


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


def _consumer_b06c_rejects(monkeypatch, cells):
    """Настоящий потребитель test_B06c INV-4 на мутированных ячейках П4 (диск не трогается)."""
    nb = {"cells": cells}
    monkeypatch.setattr(test_B06c, "_nb", lambda rev=None: nb)
    monkeypatch.setattr(ne, "_load", lambda lesson: cells if lesson == "П4" else _cells(lesson))
    with pytest.raises(AssertionError) as ex:
        test_B06c.test_inv_4_signed_numbers_of_cell_087_are_in_cell_086_output()
    assert "П4 «+0.2»" in str(ex.value), str(ex.value)[:500]


def _consumer_b04_rejects(monkeypatch, cells):
    """Настоящий потребитель test_B04 INV-5 на мутированных ячейках 04 (диск не трогается)."""
    nb = {"cells": cells}
    orig = test_B04._nb
    monkeypatch.setattr(test_B04, "_nb",
                        lambda rel, rev=None: nb if rel == test_B04.NB04 else orig(rel, rev))
    monkeypatch.setattr(ne, "_load", lambda lesson: cells if lesson == "04" else _cells(lesson))
    with pytest.raises(AssertionError) as ex:
        test_B04.test_inv_5_numbers_in_new_markdown_appear_in_outputs()
    assert "04 «05»" in str(ex.value) or "04 «08»" in str(ex.value), str(ex.value)[:500]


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
    # регулярки продублированы в модуле точно (а не переписаны по смыслу)
    assert ne.CONSUMER_RE["04"].pattern == test_B04.NUM_RE.pattern
    assert r"[+-]\d+\.\d+" in inspect.getsource(test_B06c.test_inv_4_signed_numbers_of_cell_087_are_in_cell_086_output)
    assert ne.CONSUMER_RE["П4"].pattern == r"[+-]\d+\.\d+"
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
    errs = ne.verify(e, cs)
    assert errs
    assert any("значение в выводе 0.17" in m for m in errs), errs  # отказ именно по значению cell-072


# ---------------------------------------------------------------- INV-4
def test_inv_4_control_unmutated_is_clean():
    assert ne.errors("04", copy.deepcopy(_cells("04"))) == []
    assert ne.errors("П4", copy.deepcopy(_cells("П4"))) == []


def test_inv_4a_p4_text_changed(monkeypatch):
    cs = copy.deepcopy(_cells("П4"))
    _replace_in_md(cs, "около +0.2 п.п.", "около +0.3 п.п.")
    assert ne.errors("П4", cs)
    _consumer_b06c_rejects(monkeypatch, cs)  # потребитель ловит нарушение, не только errors


def _replace_in_streams(cell, old, new):
    """ENV-25b: замена old -> new в stream-выводах ячейки с сохранением формы хранения `text` (nbformat допускает
    и одну строку, и список строк; после перевыполнения ENV-09e-p4 (3ea4960) в П4 text — одна строка).
    Возвращает число выполненных замен."""
    n = 0
    for o in cell["outputs"]:
        if o.get("output_type") != "stream":
            continue
        t = o.get("text", "")
        if isinstance(t, str):
            n += t.count(old)
            o["text"] = t.replace(old, new)
        else:
            lines = list(t)
            n += sum(ln.count(old) for ln in lines)
            o["text"] = [ln.replace(old, new) for ln in lines]
    return n


def _p4_072_with_stream_form(form):
    """Копия ячеек П4, у cell-072 stream.text приведён к форме 'str' (одна строка) или 'list' (список строк)."""
    cs = copy.deepcopy(_cells("П4"))
    c = _by_id(cs, "cell-072")
    for o in c["outputs"]:
        if o.get("output_type") == "stream":
            text = o.get("text", "")
            if form == "str":
                o["text"] = "".join(text) if isinstance(text, list) else text
            else:
                o["text"] = (text if isinstance(text, list) else text.splitlines(keepends=True))
    return cs


def test_inv_4b_p4_output_changed():
    """INV-4б: подмена числа в выводе (cell-072: «+0.17» -> «+0.47») — красная. ENV-25b: подмена не зависит от формы
    хранения stream.text (дефект: замена «по списку строк» на text-строке разбивала текст на символы и не меняла вывод)."""
    for form in ("tree", "str", "list"):
        cs = _cells("П4") if form == "tree" else _p4_072_with_stream_form(form)
        cs = copy.deepcopy(cs)
        c = _by_id(cs, "cell-072")
        assert "+0.17" in numcheck._output_text(c), form
        n = _replace_in_streams(c, "+0.17", "+0.47")
        assert n >= 1, f"{form}: в stream-выводах cell-072 нет «+0.17»"
        out = numcheck._output_text(c)
        assert "+0.17" not in out and "+0.47" in out, (form, out[-300:])
        errs = ne.errors("П4", cs)
        assert errs and any("значение в выводе 0.47" in m for m in errs), (form, errs)


def test_inv_4b_detector_control_and_wrong_mutation():
    """INV-4б, детекторы: без подмены ошибок нет; подмена, не попавшая в вывод (n = 0), не считается — проверка
    обязана упасть на утверждении о числе замен, а не пройти случайно."""
    assert ne.errors("П4", copy.deepcopy(_cells("П4"))) == []
    for form in ("tree", "str", "list"):
        cs = copy.deepcopy(_p4_072_with_stream_form(form) if form != "tree" else _cells("П4"))
        c = _by_id(cs, "cell-072")
        assert _replace_in_streams(c, "+0.99", "+0.47") == 0, form
        assert not any("значение в выводе 0.47" in m for m in ne.errors("П4", cs)), form


def test_inv_4c_04_lesson_05_changed(monkeypatch):
    cs = copy.deepcopy(_cells("04"))
    _replace_in_md(cs, "занятие 05", "занятие 06")
    assert ne.errors("04", cs)
    _consumer_b04_rejects(monkeypatch, cs)  # первая строка test_B04 INV-5 падает на мутанте


def test_inv_4d_04_lesson_08_changed():
    cs = copy.deepcopy(_cells("04"))
    _replace_in_md(cs, "занятие 08", "занятие 09")
    assert ne.errors("04", cs)


def test_inv_4e_missing_folder():
    errs = ne.verify(dict(_entry("05"), ref_lesson="99"), _cells("04"))
    assert errs and "папок занятия 99: 0" in errs[0], errs


def test_inv_4f_missing_marker():
    errs = ne.verify(dict(_entry("05"), ref_marker="НЕТ_ТАКОГО_МАРКЕРА"), _cells("04"))
    assert errs and "НЕТ_ТАКОГО_МАРКЕРА" in errs[0], errs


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


def test_inv_5_strip_removes_only_anchor_in_well_formed_link():
    """strip не должен съедать числа рядом с корректной ссылкой: вырезается только опорная фраза и цель ссылки."""
    t = "Гейткипинг из ([занятие 08](https://x.example/a%20b), хвост. Итог: эффект 7.5 п.п., p = 0.031."
    kept = set(re.findall(r"\d+[.,]\d+|\d{2,}", ne.strip(t, "04")))
    assert kept == {"7.5", "0.031"}


def test_inv_5_strip_does_not_hide_tail_after_unclosed_link():
    t = "Гейткипинг из ([занятие 08](https://x.example/a%20b — хвост без скобки. Итог: эффект 7.5 п.п., p = 0.031."
    kept = set(re.findall(r"\d+[.,]\d+|\d{2,}", ne.strip(t, "04")))
    assert {"7.5", "0.031"} <= kept
    # errors() сообщает о незакрытой ссылке
    cs = copy.deepcopy(_cells("04"))
    cs.append({"cell_type": "markdown", "metadata": {}, "source": [t]})
    errs = ne.errors("04", cs)
    assert any("не закрыта" in m for m in errs), errs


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
    assert shas, "нет коммитов с темой Q16:"
    allowed = {"tests/num_explained.py", "tests/test_B04.py", "tests/test_B06c.py", "tests/test_Q16.py",
               "tests/README.md", "specs/Q16.md", "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md"}
    files = set()
    for sha in shas:
        files |= set(subprocess.run(["git", "show", "--name-only", "--format=", sha], cwd=ROOT,
                                    capture_output=True, text=True,
                                    stdin=subprocess.DEVNULL).stdout.splitlines())
    extra = {f for f in files if f not in allowed and not re.fullmatch(r"reports/[^/]*Q16[^/]*", f)}
    assert not extra, extra
    assert not [f for f in files if f.endswith(".ipynb") or f == "tests/numcheck.py" or f == "tests/test_Q11.py"]
