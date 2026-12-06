"""Тесты Q27: П4 `q06-p4-aa-mcse` печатает доли k/R с 4 знаками, MCSE с тремя значащими цифрами (`{:#.3g}`,
решение формана по стопу кодера), зазор с 1 знаком; `to_string` с `formatters`; глобальный формат `cell-002` не меняется.

Спека: specs/Q27.md, разделы «Инварианты для тестов», «Критерии приёмки» и два «Решение формана» в конце
(формат `#.3g`; уточнённый INV-2: для всех 16 MCSE f"{round(MCSE_REV, 4):.3f}" == MCSE_BASE).

Обозначения (как в спеке): BASE = родитель первого коммита «Q27:» (f77846b^ — спека); REV = последний коммит
«Q27:», меняющий *.ipynb (be45bbc; env `Q27_REV` переопределяет). HEAD не используется: тесты проверяют коммит задачи.
Ноутбук читается через `git show` и json.loads (без nbformat). Числа текста сверяются по значению через tests/numcheck.py.

Маркер `slow`: только `test_inv_6_*` (исполнение префикса П4 до q06-p4-aa-mcse, ~80 с). Остальное — не slow.

Детекторы: каждый инвариант проверен на BASE (должен падать там, где спека это требует) и/или на мутации в памяти.
"""
import ast
import copy
import json
import math
import os
import re
import shutil
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

import numpy as np
import pytest

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
import numcheck  # noqa: E402  (Q11: сверка чисел по значению)
from exec_helpers import ROOT, execute_notebook  # noqa: E402

C1 = "1. Дизайн и анализ экспериментов"
P4_DIR = f"{C1}/П4. Последовательное тестирование"
NB = f"{P4_DIR}/practice.ipynb"
TASK = "Q27:"
CELL_FMT = "cell-002"      # глобальный формат display.float_format (не меняется)
CELL_TBL = "q06-p4-aa-mcse"
CELL_039 = "cell-039"      # A/A-таблица (text/plain, 3 знака)
CELL_041 = "cell-041"      # markdown «Что показывают столбцы»
R = 2000                   # A/A-повторов на строку
ALPHA = 0.025

OLD_LAST = 'print(mcse_table.round({"MCSE GST": 4, "Зазор GST, MCSE": 1, "MCSE mSPRT": 4, "Зазор mSPRT, MCSE": 1}).to_string())'
NEW_BLOCK = """q06_formats = {}
for q06_method in ("GST", "mSPRT"):
    q06_formats[q06_method] = "{:.4f}".format  # доля k/R при R = 2000 точна в 4 знаках
    q06_formats[f"MCSE {q06_method}"] = "{:#.3g}".format  # три значащие цифры
    q06_formats[f"Зазор {q06_method}, MCSE"] = "{:.1f}".format
print(mcse_table.to_string(formatters=q06_formats))"""
FMT_LINE = 'pd.set_option("display.float_format", lambda v: f"{v:,.3f}")'
HEADER_LINE = "A/A-повторов на строку: 2000; заявленный уровень 0.025\n"

# Строка таблицы REV (спека, «Инварианты», INV-1): доли 4 знака, MCSE/зазор — как напечатано.
ROW_STRICT = re.compile(
    r"^\s*(\d+)\s+(\d+)\s+(\d\.\d{3})\s+(Как есть|С порогом)\s+(\d\.\d{4})\s+(\d\.\d{4})\s+(\S+)\s+(-?\d+\.\d)\s+(\S+)\s+(-?\d+\.\d)\s*$",
    re.M)
# Строка любой версии (BASE: доли и MCSE с 3 знаками) — для INV-2 и детекторов.
ROW_ANY = re.compile(
    r"^\s*(\d+)\s+(\d+)\s+(\d\.\d+)\s+(Как есть|С порогом)\s+(\d\.\d+)\s+(\d\.\d+)\s+(\S+)\s+(-?\d+\.\d+)\s+(\S+)\s+(-?\d+\.\d+)\s*$",
    re.M)
# Строка text/plain cell-039 (3 знака): трафик, доля B, выручка, GST, mSPRT.
RATE_ROW = re.compile(
    r"^\s*(\d+)\s+(\d+)\s+(\d\.\d{3})\s+(Как есть|С порогом)\s+(\d\.\d{3})\s+(\d\.\d{3})\s*$", re.M)
TOKEN_RE = re.compile(r"\d+(?:[.,]\d+)?%?")  # токены текста (как в test_Q06 / test_Q23)


# ---------------------------------------------------------------- git и ревизии

def _git(*args):
    r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=str(ROOT), stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, f"git {' '.join(args)}: {r.stderr}"
    return r.stdout


def _text(rev, rel):
    r = subprocess.run(["git", "show", f"{rev}:{rel}"], cwd=str(ROOT), stdin=subprocess.DEVNULL, capture_output=True)
    assert r.returncode == 0, f"файла {rel} нет на {rev}: {r.stderr.decode('utf-8', 'replace').strip()}"
    return r.stdout.decode("utf-8")


def _files_of(commit):
    return {f for f in _git("show", "--name-only", "--format=", commit).splitlines() if f}


def _task_commits():
    rows = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H\t%s").splitlines()]
    return [h for h, s in rows if s.startswith(TASK)]


COMMITS = _task_commits()
assert COMMITS, "нет коммитов с темой «Q27:»"
BASE = f"{COMMITS[0]}^"
NB_COMMITS = [h for h in COMMITS if any(f.endswith(".ipynb") for f in _files_of(h))]
assert NB_COMMITS, "нет коммитов «Q27:», меняющих *.ipynb"
REV = os.environ.get("Q27_REV") or NB_COMMITS[-1]


# ---------------------------------------------------------------- ноутбук

def _nb(rev):
    return json.loads(_text(rev, NB))


def _join(t):
    return "".join(t) if isinstance(t, list) else (t or "")


def _src(cell):
    return _join(cell.get("source", ""))


def _by_id(nb, cid):
    hits = [c for c in nb["cells"] if c.get("id") == cid]
    assert len(hits) == 1, f"ячейка {cid}: найдено {len(hits)}, ожидалась 1"
    return hits[0]


def _stream(cell):
    return "".join(_join(o.get("text", "")) for o in cell.get("outputs", []) if o.get("output_type") == "stream")


def _plain(cell):
    for o in cell.get("outputs", []):
        if o.get("output_type") in ("execute_result", "display_data") and "text/plain" in o.get("data", {}):
            return _join(o["data"]["text/plain"])
    return ""


def _sig_digits(s):
    """Число значащих цифр мантиссы: цифры `Decimal` без ведущих нулей (нули на конце считаются)."""
    digits = list(Decimal(s).as_tuple().digits)
    while digits and digits[0] == 0:
        digits.pop(0)
    return len(digits)


# ---------------------------------------------------------------- INV-1: строки таблицы, значащие цифры, зазор

def _inv1_violations(stream, rows_re=ROW_STRICT):
    """Критерии 2 и 3 спеки по строкам stream. Пустой список = выполнено."""
    errs = []
    rows = list(rows_re.finditer(stream))
    if len(rows) != 8:
        errs.append(f"строк таблицы {len(rows)} ≠ 8")
    for m in rows:
        traffic, share, cap = m.group(2), m.group(3), m.group(4)
        tag = f"{traffic}/{share}/{cap}"
        for name, rate_s, mcse_s, z_s in (("GST", m.group(5), m.group(7), m.group(8)),
                                          ("mSPRT", m.group(6), m.group(9), m.group(10))):
            r = Decimal(rate_s)
            if r * R != (r * R).to_integral_value():
                errs.append(f"{tag} {name}: r·{R} = {r * R} не целое")
            if r <= 0:
                errs.append(f"{tag} {name}: r = 0 (MCSE = 0, зазор не определён)")
                continue
            if _sig_digits(mcse_s) != 3:
                errs.append(f"{tag} {name}: MCSE «{mcse_s}» — значащих цифр {_sig_digits(mcse_s)}, нужно 3")
            rf = float(r)
            mcse_true = math.sqrt(rf * (1 - rf) / R)
            half_unit = 0.5 * 10.0 ** Decimal(mcse_s).as_tuple().exponent
            if abs(float(mcse_s) - mcse_true) > half_unit + 1e-15:
                errs.append(f"{tag} {name}: |MCSE «{mcse_s}» − {mcse_true:.7f}| > 0.5 ед. 3-й знач. ({half_unit:.1e})")
            z_true = round((rf - ALPHA) / mcse_true, 1)
            if abs(float(z_s) - z_true) > 1e-9:
                errs.append(f"{tag} {name}: зазор «{z_s}» ≠ round((r−α)/MCSE, 1) = {z_true}")
            # крит. 3: зазор пересчитывается из напечатанного MCSE
            z_back = (rf - ALPHA) / float(mcse_s)
            if abs(z_back - float(z_s)) > 0.05 + 0.006 * abs(float(z_s)):
                errs.append(f"{tag} {name}: пересчёт (r−α)/MCSE_печ = {z_back:.3f} ≠ зазор «{z_s}» (допуск "
                            f"{0.05 + 0.006 * abs(float(z_s)):.3f})")
    return errs


def _rev_stream():
    return _stream(_by_id(_nb(REV), CELL_TBL))


def _base_stream():
    return _stream(_by_id(_nb(BASE), CELL_TBL))


def test_inv_1_rev_table_rows_significant_digits_and_gap_recompute():
    """INV-1 (крит. 2, 3): 8 строк × 2 метода на REV: доли 4 знака и r·2000 целое; MCSE ровно 3 значащие цифры и
    |MCSE − √(r(1−r)/2000)| ≤ 0.5 ед. 3-й знач. цифры; зазор 1 знак = round((r−0.025)/MCSE, 1); зазор пересчитывается
    из напечатанного MCSE с допуском 0.05 + 0.006·|зазор|."""
    stream = _rev_stream()
    print("\n" + stream)
    errs = _inv1_violations(stream)
    print(f"нарушения на REV: {errs}")
    assert not errs, "\n".join(errs)


def test_inv_1_detector_base_and_mutated_fail():
    """INV-1, детектор: на BASE регулярка не находит 8 строк (доли 3 знака); пересчёт 6000/0.2/«Как есть» на BASE
    (0.029 − 0.025)/0.004 = 1.0 ≠ 1.2 — падает. В памяти MCSE 0.00378 → 0.004 (одна значащая цифра) — падает."""
    base_errs = _inv1_violations(_base_stream(), rows_re=ROW_ANY)
    print(f"\nBASE: {base_errs}")
    assert any("строк таблицы 0 ≠ 8" in e for e in _inv1_violations(_base_stream())), "BASE: строки не должны совпадать со строгой регуляркой"
    assert any("6000/0.200/Как есть GST" in e for e in base_errs), f"пересчёт BASE не сработал: {base_errs}"
    mutated = _rev_stream().replace("0.00378", "0.004")
    mut_errs = _inv1_violations(mutated)
    print(f"мутация MCSE 0.00378 → 0.004: {mut_errs}")
    assert any("6000/0.200/Как есть GST" in e and "значащих" in e for e in mut_errs), mut_errs


# ---------------------------------------------------------------- INV-2: значения равны BASE в пределах округления

def _rows_by_key(stream, rows_re):
    out = {}
    for m in rows_re.finditer(stream):
        out[(int(m.group(2)), m.group(3), m.group(4))] = m
    return out


def _cell039_shares(nb):
    return {(int(m.group(2)), m.group(3), m.group(4)): (Decimal(m.group(5)), Decimal(m.group(6)))
            for m in RATE_ROW.finditer(_plain(_by_id(nb, CELL_039)))}


def _inv2_violations(rev_stream, base_stream, cell039_rates):
    """Критерий 4 + уточнение форманом (INV-2): доли REV ≈ cell-039 и BASE (±0.0005); MCSE — для всех 16
    f"{round(MCSE_REV, 4):.3f}" == MCSE_BASE (истинный MCSE по доле REV, np.round как у pandas); зазоры REV == BASE."""
    errs = []
    rev = _rows_by_key(rev_stream, ROW_STRICT)
    base = _rows_by_key(base_stream, ROW_ANY)
    if len(rev) != 8 or len(base) != 8:
        return [f"строк REV {len(rev)} / BASE {len(base)}, нужно 8/8"]
    tol_share = Decimal("0.0005")
    for key, mr in rev.items():
        mb = base[key]
        tag = "/".join(map(str, key))
        for name, gi, mcse_gi, z_gi, idx in (("GST", 5, 7, 8, 0), ("mSPRT", 6, 9, 10, 1)):
            rate = Decimal(mr.group(gi))
            base_rate = Decimal(mb.group(gi))
            c39 = cell039_rates[key][idx]
            if abs(rate - base_rate) > tol_share or abs(rate - c39) > tol_share:
                errs.append(f"{tag} {name}: доля REV {rate} vs BASE {base_rate} / cell-039 {c39}")
            rf = float(rate)
            mcse_true = float(np.sqrt(rf * (1 - rf) / R))
            expect = f"{float(np.round(mcse_true, 4)):.3f}"
            if mb.group(mcse_gi) != expect:
                errs.append(f"{tag} {name}: MCSE BASE «{mb.group(mcse_gi)}» ≠ f\"{{round(MCSE_REV,4):.3f}}\" = «{expect}»")
            if abs(float(mr.group(z_gi)) - float(mb.group(z_gi))) > 0.0005:
                errs.append(f"{tag} {name}: зазор REV {mr.group(z_gi)} ≠ BASE {mb.group(z_gi)}")
    return errs


def test_inv_2_rev_values_equal_base_within_rounding():
    """INV-2 (крит. 4, с уточнением форманом): доли REV = доли BASE и cell-039 (±0.0005); для всех 16 MCSE
    f"{round(MCSE_REV, 4):.3f}" == MCSE_BASE; зазоры REV == BASE."""
    nb_rev = _nb(REV)
    errs = _inv2_violations(_stream(_by_id(nb_rev, CELL_TBL)), _base_stream(), _cell039_shares(nb_rev))
    print(f"\nнарушения INV-2 на REV: {errs}")
    assert not errs, "\n".join(errs)


def test_inv_2_detector_share_mutation_fails():
    """INV-2, детектор: в памяти доля 0.0295 (6000/0.2/«Как есть» GST) → 0.0315 — проверка обязана упасть."""
    nb_rev = _nb(REV)
    mutated = _rev_stream().replace("0.0295", "0.0315", 1)
    assert mutated != _rev_stream(), "мутация не применилась: 0.0295 не найдено"
    errs = _inv2_violations(mutated, _base_stream(), _cell039_shares(nb_rev))
    print(f"\nмутация 0.0295 → 0.0315: {errs}")
    assert any("6000/0.200/Как есть GST" in e for e in errs), errs


# ---------------------------------------------------------------- INV-3: source, прочие ячейки, cell-002

def _expected_source(base_src):
    assert base_src.endswith(OLD_LAST), "BASE: последняя строка q06-p4-aa-mcse не OLD_LAST"
    return base_src[: -len(OLD_LAST)] + NEW_BLOCK


def _p4_structure_violations(rev_nb, base_nb):
    errs = []
    top_r = {k: v for k, v in rev_nb.items() if k != "cells"}
    top_b = {k: v for k, v in base_nb.items() if k != "cells"}
    if top_r != top_b:
        errs.append("метаданные/версия ноутбука отличаются от BASE")
    ids_r = [c.get("id") for c in rev_nb["cells"]]
    ids_b = [c.get("id") for c in base_nb["cells"]]
    if ids_r != ids_b:
        errs.append("список ячеек (id, порядок) отличается от BASE")
        return errs
    for cr, cb in zip(rev_nb["cells"], base_nb["cells"]):
        cid = cr.get("id")
        if cid != CELL_TBL:
            if cr != cb:
                errs.append(f"{cid}: отличается от BASE (Q-INV-D)")
            continue
        for k in set(cr) | set(cb):
            if k not in ("source", "outputs") and cr.get(k) != cb.get(k):
                errs.append(f"{cid}: поле {k} отличается от BASE")
        if _src(cr) != _expected_source(_src(cb)):
            errs.append(f"{cid}: source ≠ BASE с заменённой последней строкой (эталон спеки)")
        outs = cr.get("outputs", [])
        if len(outs) != 1 or outs[0].get("output_type") != "stream":
            errs.append(f"{cid}: outputs — не ровно один stream ({[o.get('output_type') for o in outs]})")
        elif not _join(outs[0].get("text", "")).startswith(HEADER_LINE):
            errs.append(f"{cid}: первая строка stream не прежняя («{HEADER_LINE.strip()}»)")
    return errs


def test_inv_3_source_and_structure_equal_expected():
    """INV-3 (крит. 1, 5; Q-INV-D): source q06-p4-aa-mcse = BASE с заменой последней строки на эталон (формат
    `{:#.3g}`, решение формана); остальные ячейки и метаданные = BASE как json; outputs — один stream с прежней
    первой строкой; cell-002 содержит прежний `display.float_format` (`{v:,.3f}`)."""
    rev_nb, base_nb = _nb(REV), _nb(BASE)
    errs = _p4_structure_violations(rev_nb, base_nb)
    fmt_src = _src(_by_id(rev_nb, CELL_FMT))
    if FMT_LINE not in fmt_src:
        errs.append(f"{CELL_FMT}: нет прежней строки «{FMT_LINE}»")
    print(f"\nнарушения INV-3 на REV: {errs}")
    assert not errs, "\n".join(errs)


def test_inv_3_detector_cell_002_mutation_fails():
    """INV-3, детектор: в памяти source cell-002 с `{v:,.3f}` → `{v:,.4f}` (глобальный формат) — проверка падает;
    мутация source q06-p4-aa-mcse (старый `.round`-вывод) — падает."""
    rev_nb, base_nb = _nb(REV), _nb(BASE)
    m1 = copy.deepcopy(rev_nb)
    c2 = _by_id(m1, CELL_FMT)
    c2["source"] = _src(c2).replace("{v:,.3f}", "{v:,.4f}")
    e1 = [e for e in _p4_structure_violations(m1, base_nb) if CELL_FMT in e] + \
         ([] if FMT_LINE in _src(c2) else [f"{CELL_FMT}: формат изменён"])
    m2 = copy.deepcopy(rev_nb)
    c3 = _by_id(m2, CELL_TBL)
    c3["source"] = _src(c3).replace(NEW_BLOCK, OLD_LAST)
    e2 = _p4_structure_violations(m2, base_nb)
    print(f"\nмутация cell-002: {e1}\nмутация source q06: {e2}")
    assert e1, "детектор cell-002 не сработал"
    assert any(CELL_TBL in e and "source" in e for e in e2), f"детектор source не сработал: {e2}"


def test_inv_3_commit_whitelist():
    """INV-3 (Q-INV-B, белый список «Q27:»): коммиты задачи меняют только файлы из спеки и учётные файлы."""
    allowed = {NB, "tests/test_Q27.py", "tests/test_Q05.py", "tests/README.md", "specs/Q27.md",
               "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md"}
    bad = {}
    for c in COMMITS:
        extra = {f for f in _files_of(c) if f not in allowed and not (f.startswith("reports/") and "Q27" in f)}
        if extra:
            bad[c[:7]] = sorted(extra)
    print(f"\nкоммиты «Q27:»: {[c[:7] for c in COMMITS]}; вне белого списка: {bad}")
    assert not bad, bad


# ---------------------------------------------------------------- INV-4: markdown-числа подтверждены выводами

def _unconfirmed_by_md(nb):
    code = [c for c in nb["cells"] if c.get("cell_type") == "code"]
    out = {}
    for c in nb["cells"]:
        if c.get("cell_type") != "markdown":
            continue
        toks = TOKEN_RE.findall(_src(c))
        out[c["id"]] = set(numcheck.unconfirmed(toks, code, ("id", "pct")))
    return out


def test_inv_4_markdown_unconfirmed_subset_of_base():
    """INV-4 (крит. 3 результата; Q-INV-C): для каждой markdown-ячейки П4 множество непроверенных выводом токенов
    на REV ⊆ такого же множества на BASE; «2.9%», «1.2», «2.8%», «3.3%», «0.8», «1.9» в cell-041 подтверждены."""
    unc_r = _unconfirmed_by_md(_nb(REV))
    unc_b = _unconfirmed_by_md(_nb(BASE))
    print(f"\nнепроверенные на BASE: { {k: sorted(v) for k, v in unc_b.items() if v} }")
    print(f"непроверенные на REV:  { {k: sorted(v) for k, v in unc_r.items() if v} }")
    assert set(unc_r) == set(unc_b), "состав markdown-ячеек отличается"
    new = {cid: sorted(unc_r[cid] - unc_b[cid]) for cid in unc_r if unc_r[cid] - unc_b[cid]}
    assert not new, f"новые непроверенные токены на REV: {new}"


def _mutate_row_300_02(nb):
    """Копия nb: из stream REV и cell-039 text/plain убрана строка 300/0.200/«Как есть» (доля 0.028)."""
    nb = copy.deepcopy(nb)
    c_tbl = _by_id(nb, CELL_TBL)
    kept = [ln for ln in _stream(c_tbl).splitlines(True) if not re.match(r"^\s*\d+\s+300\s+0\.200\s+Как есть", ln)]
    c_tbl["outputs"] = [{"output_type": "stream", "name": "stdout", "text": "".join(kept)}]
    c039 = _by_id(nb, CELL_039)
    lines = [ln for ln in _plain(c039).splitlines(True) if not re.match(r"^\d+\s+300\s+0\.200\s+Как есть", ln)]
    c039["outputs"] = [{"output_type": "execute_result", "execution_count": None, "metadata": {},
                        "data": {"text/plain": lines}}]
    return nb


def test_inv_4_detector_removed_row_flags_unconfirmed_token():
    """INV-4, детектор: в памяти из stream REV и cell-039 убрана строка 300/0.200/«Как есть» (GST 0.028 → mSPRT 2.8%)
    → «2.8%» в cell-041 становится непроверенным (падает проверку «подмножество BASE»).
    Отклонение от спеки (задокументировано в отчёте): литеральный детектор «2.9» (строка 6000/0.2) не срабатывает —
    cell-072 печатает 2.91, а допуск numcheck для одного знака (0.05) подтверждает «2.9%» этим числом. Литеральный
    вариант выводится в печать для протокола, но не утверждается."""
    nb0 = _nb(REV)
    base_nb = copy.deepcopy(nb0)
    c = _by_id(base_nb, CELL_TBL)
    kept = [ln for ln in _stream(c).splitlines(True) if not re.match(r"^\s*\d+\s+6000\s+0\.200\s+Как есть", ln)]
    c["outputs"] = [{"output_type": "stream", "name": "stdout", "text": "".join(kept)}]
    lit = _unconfirmed_by_md(base_nb)[CELL_041]
    print(f"\nлитеральный детектор (строка 6000/0.2 убрана): непроверенные в cell-041 = {sorted(lit)}; "
          f"2.9% подтверждён cell-072 (2.91 в пределах 0.05)")
    unc = _unconfirmed_by_md(_mutate_row_300_02(nb0))[CELL_041]
    print(f"детектор (строка 300/0.2 убрана): непроверенные в cell-041 = {sorted(unc)}")
    assert "2.8%" in unc, f"детектор не сработал: {sorted(unc)}"
    assert not _unconfirmed_by_md(nb0)[CELL_041], "на REV cell-041 должна быть полностью подтверждена"


# ---------------------------------------------------------------- INV-5: согласование tests/test_Q05.py

def _load_test_q05():
    import importlib.util
    spec = importlib.util.spec_from_file_location("test_Q05", TESTS / "test_Q05.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_inv_5_later_edits_and_aa_nb_wiring():
    """INV-5 (согласование): `LATER_EDITS["q06-p4-aa-mcse"] == "Q27"`; `_aa_nb()` при применимой поздней правке
    возвращает П4 последнего коммита «Q05:», меняющего П4; шесть тестов A-INV-4 вызывают `_aa_nb()`;
    A-INV-5 не переведены (читают REV)."""
    mod = _load_test_q05()
    assert mod.LATER_EDITS.get("q06-p4-aa-mcse") == "Q27", mod.LATER_EDITS
    assert "q06-p4-aa-mcse" in mod._later_cells(mod.REV), "поздняя правка Q27 не применима к REV"
    assert mod._aa_nb() == mod._nb(mod._NB_Q05[-1]), "_aa_nb() не возвращает П4 последнего коммита «Q05:»"
    src = (TESTS / "test_Q05.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    a4 = {"test_a_inv_4_aa_cell_structure_except_gap_branch", "test_a_inv_4_exact_gap_on_rev_all_16_gaps_reachable",
          "test_a_inv_4_detector_d1_swapped_gaps_flagged", "test_a_inv_4_detector_d2_each_gap_pm_0_1_flagged_iff_unreachable",
          "test_a_inv_4_cell_041_text_and_stream_values_on_rev", "test_a_inv_4_detector_cell_041_from_a_base_flagged"}
    calls = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_a_inv_4_"):
            calls[node.name] = any(isinstance(n, ast.Call) and getattr(n.func, "id", "") == "_aa_nb"
                                   for n in ast.walk(node))
    missing = sorted(n for n in a4 if not calls.get(n))
    print(f"\nA-INV-4 вызывают _aa_nb: {sorted(n for n, v in calls.items() if v)}; не вызывают: {missing}")
    assert not missing, f"тесты A-INV-4 не через _aa_nb(): {missing}"
    a5 = [n for n, v in calls.items() if v and "a_inv_5" in n]
    assert not a5, f"A-INV-5 не должны читать _aa_nb(): {a5}"


def test_inv_5_a_inv_3_red_on_later_from_base():
    """INV-5, детектор: при Q05_LATER_FROM=BASE поздняя правка Q27 не применяется, и A-INV-3 (test_Q05) обязан
    покраснеть, называя q06-p4-aa-mcse."""
    env = dict(os.environ, Q05_LATER_FROM=BASE)
    r = subprocess.run([sys.executable, "-m", "pytest", "tests/test_Q05.py", "-q", "-p", "no:cacheprovider",
                        "-k", "test_a_inv_3_notebook_changes_only_aa_outputs", "--tb=line"],
                       cwd=str(ROOT), env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                       encoding="utf-8", timeout=600)
    out = r.stdout + r.stderr
    print("\n" + out[-1500:])
    assert r.returncode != 0, "A-INV-3 не покраснел при Q05_LATER_FROM=BASE"
    assert "q06-p4-aa-mcse" in out, "красный A-INV-3 не называет q06-p4-aa-mcse"


# ---------------------------------------------------------------- INV-6 (slow): исполняемость префикса

@pytest.mark.slow
def test_inv_6_slow_prefix_to_q06_executes_and_stream_equals_saved(tmp_path):
    """INV-6 (slow, исполняемость): префикс П4 до `q06-p4-aa-mcse` включительно исполняется nbclient ядром из
    .venv-tests без ошибок; stream ячейки прогона равен сохранённому на REV."""
    assert ".venv-tests" in sys.executable, f"тест должен идти из .venv-tests: {sys.executable}"
    saved = _nb(REV)
    idx = next(i for i, c in enumerate(saved["cells"]) if c.get("id") == CELL_TBL)
    prefix = copy.deepcopy(saved)
    prefix["cells"] = prefix["cells"][: idx + 1]
    work = tmp_path / "p4"
    shutil.copytree(ROOT / P4_DIR, work, ignore=shutil.ignore_patterns("*.ipynb"))
    import nbformat
    prefix = nbformat.reads(json.dumps(prefix, ensure_ascii=False), as_version=4)
    run = execute_notebook(prefix, cwd=work, backend=None, cell_timeout=900, total_timeout=2400)
    errs = [c.get("id") for c in run.cells if c.get("cell_type") == "code"
            for o in c.get("outputs", []) if o.get("output_type") == "error"]
    got = _stream(_by_id(run, CELL_TBL))
    want = _stream(_by_id(saved, CELL_TBL))
    print(f"\nпрефикс: {len(prefix['cells'])} ячеек; ячейки с ошибками: {errs}\nstream прогона:\n{got}\nstream сохранённый:\n{want}")
    assert not errs, f"ячейки с ошибками: {errs}"
    assert got == want, "stream q06-p4-aa-mcse прогона ≠ сохранённому"
