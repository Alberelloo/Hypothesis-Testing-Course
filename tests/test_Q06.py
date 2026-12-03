"""Тесты Q06: ядро П3/П4 — MCSE, одновременная гарантия, новизна когорт, минимум NI (specs/Q06.md, INV-1…INV-6;
общие инварианты Q1 Q-INV-A…D, применимые к Q06).

Конвенции tests/README.md (регрессионные тесты задачи Qxx):
- объекты задачи — коммиты с темой, начинающейся с «Q06:»; BASE = родитель первого из них (910c2f4^);
- REV = последний коммит «Q06:», меняющий *.ipynb; env Q06_REV переопределяет REV (Q06_REV=910c2f4^ — состояние
  до задачи; INV-1…INV-6 на нём обязаны падать);
- тексты ноутбуков читаются с BASE и REV через git show, разбор через json; сети нет;
- детекторы (`*_detector_*`) прогоняют те же предикаты на BASE независимо от Q06_REV и обязаны находить нарушения;
- печатный вывод П4 округлён до 3 знаков (display.float_format в cell-002): печатные MCSE и зазоры сверяются через
  интервал округления доли (`_print_consistent`), допуск 0.0005; фиксированный допуск ±0.0001 из спеки невыполним
  при печати 3 знаками (отступление кодера, reports/coder-Q06.md);
- INV-5 slow: префикс П4 (ячейки 0…q06-p4-ni-min) исполняется nbclient (MPLBACKEND=Agg, cwd — папка П4);
  при дрейфе stream cell-086 побайтная сверка пропускается (pytest.skip, Q05);
- сверх спеки — только предупреждения (warnings).
"""
import ast
import datetime
import functools
import json
import math
import os
import re
import subprocess
import sys
import warnings
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
C1 = "1. Дизайн и анализ экспериментов"
P3 = f"{C1}/П3. Тестирование в оффлайн/practice.ipynb"
P4 = f"{C1}/П4. Последовательное тестирование/practice.ipynb"
P4_DIR = ROOT / C1 / "П4. Последовательное тестирование"
ADR = "docs/decisions/0024-q06-p3-p4-mcse.md"
TASK = "Q06:"
ALPHA = 0.05
ALPHA_PRIMARY = 0.025
PRINT_TOL = 0.0005  # печатный MCSE/зазор/доля: 3 знака
NEW3 = "q06-p3-mcse"
AA_NEW = "q06-p4-aa-mcse"
COHORT_NEW = "q06-p4-cohort"
NI_NEW = "q06-p4-ni-min"
INSERTS = {
    P3: {NEW3: "cell-085"},
    P4: {AA_NEW: "cell-040", COHORT_NEW: "cell-077", NI_NEW: "cell-086"},
}
CHANGED = {P3: ["cell-086"], P4: ["cell-041", "cell-068", "cell-078"]}
ALLOWED_FILES = {P3, P4, ADR, "specs/Q06.md", "reports/coder-Q06.md", "reports/tester-Q06.md",
                 "reports/reviewer-Q06.md", "tests/test_Q06.py", "tests/README.md", "docs/PROGRESS.md",
                 "IMPROVEMENT-BACKLOG.md"}

# ---- тексты спеки R2, R4, R5, R7; плейсхолдеры подставляются из вывода REV (см. _fill)
R2_OLD = "Команда бы решила, что группы хорошие."
R2_NEW = (
    "Команда, которая смотрит только на порог 0.05, решила бы, что группы хорошие. Правда, p здесь посчитан по 100 "
    "случайным разбиениям, и в этом прогоне его стандартная ошибка Монте-Карло (MCSE) равна {M} (ячейка выше): "
    "p отстоит от 0.05 всего на {Z} MCSE, так что при другом сиде он может оказаться и ниже 0.05. Главный вывод "
    "раздела от этого не зависит: проверка, даже пройденная, ничего не говорит о признаках, которых в ней нет."
)
R4_PAIRS = [
    ("ошибка держится на заявленном уровне при обоих сплитах.",
     "ни одно значение в этом прогоне не превышает 2.5% больше чем на три MCSE, при обоих сплитах. Самое большое, "
     "{V} у GST при сплите 80/20 без порога, выше 2.5% на {Z1} MCSE (ячейка выше). Это совместимо с заявленным "
     "уровнем, но не доказывает, что ошибка ровно 2.5%."),
    ("mSPRT здесь заметно осторожнее GST, но и он при 300 пользователях и сплите 80/20 слегка выходит за 2.5%.",
     "mSPRT здесь заметно осторожнее GST. При 300 пользователях и сплите 80/20 он в этом прогоне даёт {P1} без порога "
     "и {P2} с порогом, то есть выше 2.5% на {Z2} и {Z3} MCSE: это сигнал, а не измеренное превышение."),
]
R5_OLD = ("Повторный интервал и последовательность mSPRT держат уровень при любом дне остановки, "
          "и в отчёте нужно показывать их.")
R5_NEW = (
    "У повторного интервала и последовательности mSPRT другая гарантия — одновременная: с вероятностью не ниже "
    "заявленной они накрывают эффект сразу на всех взглядах (при постоянном эффекте; для GST ещё и при расписании "
    "взглядов, не зависящем от данных). Поэтому покрытие в момент остановки сохраняется при любом правиле остановки, "
    "в том числе зависящем от данных, и в отчёте нужно показывать именно их. Покрытие среди тестов, остановленных в "
    "конкретный день, эта гарантия не обещает: в таблице выше при остановке до 7-го дня оно 97–100%, но это свойство "
    "нашего сценария, а не теорема."
)
R7_OLD = "* **Когорты дней 8–14** защищают от новизны, но не от отбора по значимости."
R7_NEW = (
    "* **Когорты дней 8–14** защищают от новизны лишь частично и не защищают от отбора по значимости. К 8-му дню "
    "затухание ещё не закончилось: даже без отбора ожидаемая оценка этих когорт в {K} раза выше долгосрочного эффекта "
    "(ячейка выше)."
)
NI_MARGIN_LINE = "NI_MARGIN = 0.002"
NI_MARGIN_PP = 0.2


# ---------------------------------------------------------------- git
def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", check=True).stdout


def _text(rev, rel):
    r = subprocess.run(["git", "show", f"{rev}:{rel}"], cwd=ROOT, capture_output=True)
    assert r.returncode == 0, f"файла {rel} нет на ревизии {rev}: {r.stderr.decode('utf-8', 'replace').strip()}"
    return r.stdout.decode("utf-8")


def _files_of(commit):
    return {f for f in _git("show", "--name-only", "--format=", commit).splitlines() if f}


def _task_commits():
    rows = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H\t%s").splitlines()]
    return [h for h, s in rows if s.startswith(TASK)]


COMMITS = _task_commits()
assert COMMITS, "нет коммитов с темой «Q06:»"
NB_COMMITS = [h for h in COMMITS if any(f.endswith(".ipynb") for f in _files_of(h))]
assert NB_COMMITS, "нет коммитов «Q06:», меняющих *.ipynb"
BASE = f"{COMMITS[0]}^"
REV = os.environ.get("Q06_REV") or NB_COMMITS[-1]
TASK_FILES = set().union(*(_files_of(h) for h in COMMITS))


# ---------------------------------------------------------------- ноутбуки и вывод
def _nb(rev, rel):
    return json.loads(_text(rev, rel))


def _src(cell):
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def _join(t):
    return "".join(t) if isinstance(t, list) else (t or "")


def _ids(nb):
    return [c.get("id") for c in nb["cells"]]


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


def _md(nb):
    return [c for c in nb["cells"] if c.get("cell_type") == "markdown"]


def _dump(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False)


def _apply(src, pairs):
    """Пары old→new к source; каждая old обязана встречаться в нём ровно один раз."""
    out = src
    for old, new in pairs:
        n = out.count(old)
        assert n == 1, f"старая строка встречается {n} раз: {old[:70]!r}"
        out = out.replace(old, new)
    return out


def _fill(tpl, **vals):
    return tpl.format(**vals)


def _tokens(text):
    return re.findall(r"\d+(?:[.,]\d+)?%?", text)


def _tval(tok):
    return float(tok.rstrip("%").replace(",", "."))


def _new_tokens(new_text, old_text):
    """Числовые токены, которых не было в BASE-версии (по множеству: повтор уже известного числа — не новое)."""
    return sorted(set(_tokens(new_text)) - set(_tokens(old_text)))


def _numeric_literals(src):
    return {n.value for n in ast.walk(ast.parse(src))
            if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool)}


# ---------------------------------------------------------------- П3
STREAM3_MCSE = re.compile(r"MCSE (\d\.\d{3})")
STREAM3_Z = re.compile(r"зазор до 0\.05: (-?\d+\.\d) MCSE")
STREAM3_R = re.compile(r"разбиений: (\d+)")


def _p3_stream_values(nb):
    st = _stream(_by_id(nb, NEW3))
    m, z, r = STREAM3_MCSE.search(st), STREAM3_Z.search(st), STREAM3_R.search(st)
    if not (m and z and r):
        return None
    return float(m.group(1)), float(z.group(1)), int(r.group(1))


def _p3_saved_p(nb):
    """p (перестановки) «Список и мэтчинг, признаки предпериода» из сохранённого вывода cell-085."""
    m = re.search(r"^Список и мэтчинг, признаки предпериода\s+(\d\.\d{3})\s+(\d\.\d{3})\s*$",
                  _plain(_by_id(nb, "cell-085")), re.M)
    return float(m.group(2)) if m else None


def _p3_expected_086(base, rev):
    vals = _p3_stream_values(rev)
    mcse, z, _ = vals
    return _apply(_src(_by_id(base, "cell-086")), [(R2_OLD, _fill(R2_NEW, M=f"{mcse:.3f}", Z=f"{z:.1f}"))])


def p3_mcse_cell_violations(nb):
    """INV-2 (структура и stream): q06-p3-mcse одна, code, сразу после cell-085; литералы ⊆ {1}; stream содержит
    R, MCSE, зазор; значения согласованы с сохранённым выводом cell-085 (R = 100, |MCSE − расчёт| ≤ 0.001,
    |Z − расчёт| ≤ 0.15, 0 < Z < 3)."""
    ids = _ids(nb)
    if ids.count(NEW3) != 1:
        return [f"{NEW3}: ячеек {ids.count(NEW3)}, ожидалась 1"]
    errs = []
    cell = _by_id(nb, NEW3)
    if cell.get("cell_type") != "code":
        errs.append(f"{NEW3} не code")
    if ids.index(NEW3) != ids.index("cell-085") + 1:
        errs.append(f"{NEW3} не сразу после cell-085")
    src = _src(cell)
    for name in ("null_auc", "checks", "ALPHA"):
        if name not in src:
            errs.append(f"в source {NEW3} нет {name}")
    lits = _numeric_literals(src)
    if not lits <= {1}:
        errs.append(f"числовые литералы {sorted(lits)} не ⊆ {{1}}")
    vals = _p3_stream_values(nb)
    if vals is None:
        return errs + [f"stream {NEW3}: нет MCSE / «зазор до 0.05» / «разбиений»"]
    mcse, z, R = vals
    m = re.search(r"for _ in range\((\d+)\):", _src(_by_id(nb, "cell-085")))
    if not m or int(m.group(1)) != R:
        errs.append(f"R в stream ({R}) не совпадает с range в cell-085")
    p = _p3_saved_p(nb)
    if p is None:
        return errs + ["в сохранённом выводе cell-085 нет строки «Список и мэтчинг, признаки предпериода»"]
    mcse_t = math.sqrt(p * (1 - p) / R)
    z_t = (p - ALPHA) / mcse_t
    if abs(mcse - mcse_t) > 0.001:
        errs.append(f"|MCSE − √(p(1−p)/R)| = {abs(mcse - mcse_t):.4f} > 0.001 (MCSE {mcse}, расчёт {mcse_t:.4f})")
    if abs(z - z_t) > 0.15:
        errs.append(f"|Z − расчёт| = {abs(z - z_t):.3f} > 0.15 (Z {z}, расчёт {z_t:.3f})")
    if not 0 < z < 3:
        errs.append(f"зазор {z} не в (0, 3)")
    return errs


def p3_text_violations(nb, base):
    """INV-2 (крит. 1): cell-086 говорит «в этом прогоне», «MCSE», «Главный вывод раздела», без «Команда бы решила»;
    равна BASE + R2 с числами из stream q06-p3-mcse; новые числа — из stream или 0.05/100 (Q-INV-C)."""
    errs = []
    t = _src(_by_id(nb, "cell-086"))
    for need in ("в этом прогоне", "MCSE", "Главный вывод раздела"):
        if need not in t:
            errs.append(f"cell-086 не содержит «{need}»")
    if "Команда бы решила" in t:
        errs.append("cell-086 содержит «Команда бы решила»")
    if NEW3 not in _ids(nb):
        return errs + [f"нет {NEW3}: числа R2 не из вывода"]
    if _p3_stream_values(nb) is None:
        return errs + [f"stream {NEW3} не разобран"]
    if t != _p3_expected_086(base, nb):
        errs.append("cell-086 ≠ BASE + R2 (с числами из stream q06-p3-mcse)")
    stream_nums = [float(x) for x in re.findall(r"\d+\.\d+|\d+", _stream(_by_id(nb, NEW3)))]
    for tok in _new_tokens(t, _src(_by_id(base, "cell-086"))):
        if tok in ("0.05", "100") or any(abs(_tval(tok) - x) <= PRINT_TOL + 1e-9 for x in stream_nums):
            continue
        errs.append(f"новое число {tok} в cell-086 не из stream {NEW3} и не 0.05/100")
    return errs


# ---------------------------------------------------------------- П4: A/A (cell-039, q06-p4-aa-mcse)
AA_ROW = re.compile(
    r"^\s*(\d+)\s+(\d+)\s+(\d\.\d{3})\s+(Как есть|С порогом)\s+(\d\.\d{3})\s+(\d\.\d{3})\s+(\d\.\d{3})\s+"
    r"(-?\d+\.\d{3})\s+(\d\.\d{3})\s+(-?\d+\.\d{3})\s*$", re.M)
RATE_ROW = re.compile(
    r"^\s*(\d+)\s+(\d+)\s+(\d\.\d{3})\s+(Как есть|С порогом)\s+(\d\.\d{3})\s+(\d\.\d{3})\s*$", re.M)


def _aa_stream_rows(nb):
    rows = []
    for m in AA_ROW.finditer(_stream(_by_id(nb, AA_NEW))):
        rows.append({"traffic": int(m.group(2)), "share": float(m.group(3)), "cap": m.group(4),
                     "gst": float(m.group(5)), "msprt": float(m.group(6)),
                     "mcse_gst": float(m.group(7)), "z_gst": float(m.group(8)),
                     "mcse_msprt": float(m.group(9)), "z_msprt": float(m.group(10))})
    return rows


def _aa_row(rows, traffic, share, cap):
    hits = [r for r in rows if r["traffic"] == traffic and r["share"] == share and r["cap"] == cap]
    assert len(hits) == 1, f"строка {traffic}/{share}/{cap}: найдено {len(hits)}"
    return hits[0]


def _cell039_rates(nb):
    return {(int(m.group(2)), float(m.group(3)), m.group(4)): (float(m.group(5)), float(m.group(6)))
            for m in RATE_ROW.finditer(_plain(_by_id(nb, "cell-039")))}


def _mcse_of(r, n=2000):
    return math.sqrt(r * (1 - r) / n)


def _z_of(r, n=2000):
    return (r - ALPHA_PRIMARY) / _mcse_of(r, n)


def _print_consistent(fn, printed, rate, steps=10000):
    """Печатное значение (3 знака) = округление fn(r') при некотором r' из интервала округления доли
    [rate − 0.0005, rate + 0.0005]: существует r', при котором |fn(r') − printed| ≤ 0.0005."""
    for k in range(steps + 1):
        r = rate - 0.0005 + 0.001 * k / steps
        if abs(fn(r) - printed) <= PRINT_TOL + 1e-9:
            return True
    return False


def _p4_placeholders(nb):
    rows = _aa_stream_rows(nb)
    V = _aa_row(rows, 6000, 0.2, "Как есть")
    P1 = _aa_row(rows, 300, 0.2, "Как есть")
    P2 = _aa_row(rows, 300, 0.2, "С порогом")
    vals = {"V": f"{100 * V['gst']:.1f}%", "Z1": f"{V['z_gst']:.1f}",
            "P1": f"{100 * P1['msprt']:.1f}%", "Z2": f"{P1['z_msprt']:.1f}",
            "P2": f"{100 * P2['msprt']:.1f}%", "Z3": f"{P2['z_msprt']:.1f}"}
    return vals, rows


def _p4_expected_041(base, rev):
    vals, _ = _p4_placeholders(rev)
    return _apply(_src(_by_id(base, "cell-041")), [(old, _fill(new, **vals)) for old, new in R4_PAIRS])


def aa_cell_violations(nb):
    """INV-3 (крит. 3, структура и значения): q06-p4-aa-mcse сразу после cell-040; литералы ⊆ {1, 4}; в stream
    «повторов на строку: 2000» (= R по умолчанию в revenue_paths), 8 строк; GST/mSPRT совпадают с cell-039 ±0.0005;
    печатные MCSE и зазоры совместимы с округлением до 3 знаков; стоп-условия спеки (R4) выполнены."""
    ids = _ids(nb)
    if AA_NEW not in ids:
        return [f"нет ячейки {AA_NEW}"]
    errs = []
    cell = _by_id(nb, AA_NEW)
    if cell.get("cell_type") != "code":
        errs.append(f"{AA_NEW} не code")
    if ids.index(AA_NEW) != ids.index("cell-040") + 1:
        errs.append(f"{AA_NEW} не сразу после cell-040")
    src = _src(cell)
    for name in ("revenue_paths", "aa_revenue", "ALPHA_PRIMARY"):
        if name not in src:
            errs.append(f"в source {AA_NEW} нет {name}")
    lits = _numeric_literals(src)
    if not lits <= {1, 4}:
        errs.append(f"числовые литералы {sorted(lits)} не ⊆ {{1, 4}}")
    m_r = re.search(r"def revenue_paths\(.*?R: int = (\d+)", _src(_by_id(nb, "cell-039")), re.S)
    R = int(m_r.group(1)) if m_r else None
    if R != 2000 or "повторов на строку: 2000" not in _stream(cell):
        errs.append(f"R: в revenue_paths {R}, в stream не «повторов на строку: 2000»")
    rows = _aa_stream_rows(nb)
    if len(rows) != 8:
        errs.append(f"строк в таблице A/A: {len(rows)}, ожидалось 8")
        return errs
    ref = _cell039_rates(nb)
    for row in rows:
        key = (row["traffic"], row["share"], row["cap"])
        if key not in ref:
            errs.append(f"строка {key} нет в cell-039")
            continue
        g_ref, m_ref = ref[key]
        for name, rate, ref_rate, mc, zz in (("GST", row["gst"], g_ref, row["mcse_gst"], row["z_gst"]),
                                            ("mSPRT", row["msprt"], m_ref, row["mcse_msprt"], row["z_msprt"])):
            if abs(rate - ref_rate) > PRINT_TOL:
                errs.append(f"{key} {name}: stream {rate} ≠ cell-039 {ref_rate}")
            if not _print_consistent(_mcse_of, mc, rate):
                errs.append(f"{key} {name}: MCSE {mc} не совпадает с округлением √(r(1−r)/2000), r≈{rate}")
            if not _print_consistent(_z_of, zz, rate):
                errs.append(f"{key} {name}: зазор {zz} не совпадает с (r−0.025)/MCSE, r≈{rate}")
    at6000 = [r for r in rows if r["traffic"] == 6000]
    if any(r["z_gst"] > 3 or r["z_msprt"] > 3 for r in at6000):
        errs.append("при 6000 есть значение выше 2.5% более чем на 3 MCSE (стоп-условие R4)")
    vmax = max(max(r["gst"], r["msprt"]) for r in at6000)
    if _aa_row(rows, 6000, 0.2, "Как есть")["gst"] != vmax:
        errs.append("GST 6000/0.2/«Как есть» не максимум среди 8 значений при 6000 (стоп-условие R4)")
    return errs


def p4_text41_violations(nb, base):
    """INV-3 (крит. 3): cell-041 равна BASE + две пары R4 с числами из stream q06-p4-aa-mcse; «в этом прогоне»
    дважды; старые формулировки отсутствуют; новые проценты — доли из stream ±0.0005, новые зазоры — с 1 знаком
    из stream; все Z в (0, 3)."""
    if AA_NEW not in _ids(nb):
        return [f"нет {AA_NEW}: числа R4 не из вывода"]
    errs = []
    vals, rows = _p4_placeholders(nb)
    for name in ("Z1", "Z2", "Z3"):
        if not 0 < float(vals[name]) < 3:
            errs.append(f"{name} = {vals[name]} не в (0, 3)")
    t = _src(_by_id(nb, "cell-041"))
    if t != _p4_expected_041(base, nb):
        errs.append("cell-041 ≠ BASE + R4 (с числами из stream q06-p4-aa-mcse)")
    if t.count("в этом прогоне") != 2:
        errs.append(f"«в этом прогоне» в cell-041: {t.count('в этом прогоне')}, ожидалось 2")
    for bad in ("держится на заявленном уровне", "слегка выходит"):
        if bad in t:
            errs.append(f"cell-041 содержит «{bad}»")
    shares = [r["gst"] for r in rows] + [r["msprt"] for r in rows]
    zs = [r["z_gst"] for r in rows] + [r["z_msprt"] for r in rows]
    for tok in _new_tokens(t, _src(_by_id(base, "cell-041"))):
        if tok.endswith("%"):
            if not any(abs(x - _tval(tok) / 100) <= PRINT_TOL + 1e-9 for x in shares):
                errs.append(f"новый процент {tok} не совпадает ни с одной долей A/A")
        elif not any(abs(abs(z) - _tval(tok)) <= 0.05 + 1e-9 for z in zs):
            errs.append(f"новое число {tok} не совпадает ни с одним зазором A/A (с 1 знаком)")
    return errs


# ---------------------------------------------------------------- П4: cell-068 (INV-1)
def p4_text68_violations(nb, base):
    """INV-1 (крит. 2): в П4 на REV нет «при любом дне остановки» (markdown); cell-068 равна BASE + R5 и содержит
    «одновременн», «конкретный день»."""
    errs = []
    for c in _md(nb):
        if "при любом дне остановки" in _src(c):
            errs.append(f"markdown {c.get('id')}: осталась фраза «при любом дне остановки»")
    t = _src(_by_id(nb, "cell-068"))
    if R5_NEW not in t:
        errs.append("cell-068 не содержит строку R5 дословно")
    if t != _apply(_src(_by_id(base, "cell-068")), [(R5_OLD, R5_NEW)]):
        errs.append("cell-068 ≠ BASE + R5")
    for w in ("одновременн", "конкретный день"):
        if w not in t:
            errs.append(f"cell-068 не содержит «{w}»")
    return errs


def p4_text68_numbers_violations(nb, base):
    """INV-1 (Q-INV-C): новые числа cell-068 (97, 100%) совпадают по значению с выводом cell-067 (допуск 0.5 п.п.);
    «97–100%» = минимум и максимум двух правых столбцов строк «до дня 7» cell-067."""
    pl = _plain(_by_id(nb, "cell-067"))
    fracs = [float(x) for x in re.findall(r"(?<![\d.])\d\.\d{3}(?!\d)", pl)]
    errs = []
    t = _src(_by_id(nb, "cell-068"))
    for tok in _new_tokens(t, _src(_by_id(base, "cell-068"))):
        v = _tval(tok)
        pct = tok.endswith("%") or ("." not in tok and "," not in tok)  # «97–100%»: 97 — процент
        ok = any(abs(100 * x - v) <= 0.5 for x in fracs) if pct else any(abs(x - v) <= PRINT_TOL for x in fracs)
        if not ok:
            errs.append(f"новое число {tok} в cell-068 не совпадает с выводом cell-067")
    b1, b2 = pl.split("\n\n")[0], pl.split("\n\n")[1]
    gst = [float(re.findall(r"\d\.\d{3}", ln)[1]) for ln in b1.splitlines() if "до дня 7" in ln]
    msp = [float(re.findall(r"\d\.\d{3}", ln)[0]) for ln in b2.splitlines() if "до дня 7" in ln]
    if len(gst) != 3 or len(msp) != 3:
        return errs + [f"в cell-067 не найдены по 3 строки «до дня 7»: {len(gst)}, {len(msp)}"]
    lo, hi = round(100 * min(gst + msp)), round(100 * max(gst + msp))
    if f"{lo}–{hi}%" not in t:
        errs.append(f"в cell-068 нет «{lo}–{hi}%» (минимум/максимум строк «до дня 7» cell-067)")
    return errs


# ---------------------------------------------------------------- П4: cell-078, когорты (INV-4)
def _cohort_params(nb):
    m = re.search(r"TRUE_EARLY, TRUE_LATE, TRUE_DECAY = ([\d.]+), ([\d.]+), ([\d.]+)", _src(_by_id(nb, "cell-072")))
    assert m, "в cell-072 нет TRUE_EARLY, TRUE_LATE, TRUE_DECAY"
    return float(m.group(1)), float(m.group(2)), float(m.group(3))


def _cohort_expected(E, L, T):
    """E[оценка когорт 8–14 без отбора] = Σ w_d τ(d) / Σ w_d, τ(d) = L + (E − L)·e^{−(d−1)/T}; w = 3500 сб/вс, иначе
    2800; календарь с 2026-09-07 (понедельник), как в simulate_rules."""
    start = datetime.date(2026, 9, 7)
    num = den = 0.0
    for d in range(8, 15):
        w = 3500 if (start + datetime.timedelta(days=d - 1)).weekday() >= 5 else 2800
        num += w * (L + (E - L) * math.exp(-(d - 1) / T))
        den += w
    return num / den


def _k_ratio(nb):
    m = re.search(r"отношение (\d\.\d\d)", _stream(_by_id(nb, COHORT_NEW)))
    return m.group(1) if m else None


def cohort_cell_violations(nb):
    """INV-4 (крит. 4): q06-p4-cohort после cell-077; литералы календаря совпадают с cell-076; stream — ожидаемая
    оценка, долгосрочный эффект и отношение, сверенные с независимым пересчётом (отношение ±0.005)."""
    ids = _ids(nb)
    if COHORT_NEW not in ids:
        return [f"нет ячейки {COHORT_NEW}"]
    errs = []
    if ids.index(COHORT_NEW) != ids.index("cell-077") + 1:
        errs.append(f"{COHORT_NEW} не сразу после cell-077")
    cell = _by_id(nb, COHORT_NEW)
    if cell.get("cell_type") != "code":
        errs.append(f"{COHORT_NEW} не code")
    src76 = _src(_by_id(nb, "cell-076"))
    for lit in ("3_500", "2_800", '"2026-09-07"'):
        if lit not in src76:
            errs.append(f"в cell-076 нет литерала {lit}")
    E, L, T = _cohort_params(nb)
    st = _stream(cell)
    m_exp = re.search(r"без отбора: (\d\.\d{3}) п\.п\.", st)
    m_long = re.search(r"долгосрочный эффект (\d\.\d{3}) п\.п\.", st)
    m_rat = re.search(r"отношение (\d\.\d\d)", st)
    if not (m_exp and m_long and m_rat):
        return errs + [f"в stream {COHORT_NEW} нет «без отбора», «долгосрочный эффект» или «отношение»"]
    exp = _cohort_expected(E, L, T)
    if abs(float(m_exp.group(1)) - 100 * exp) > PRINT_TOL + 1e-9:
        errs.append(f"ожидаемая оценка {m_exp.group(1)} п.п. ≠ пересчёт {100 * exp:.4f}")
    if abs(float(m_long.group(1)) - 100 * L) > PRINT_TOL + 1e-9:
        errs.append(f"долгосрочный эффект {m_long.group(1)} ≠ {100 * L:.3f}")
    ratio = exp / L
    if abs(float(m_rat.group(1)) - ratio) > 0.005:
        errs.append(f"отношение {m_rat.group(1)} ≠ пересчёт {ratio:.4f} (допуск 0.005)")
    if not 1.30 <= ratio <= 1.42:
        errs.append(f"пересчётное отношение {ratio:.3f} вне [1.30, 1.42] (стоп-условие спеки)")
    return errs


def p4_text78_violations(nb, base):
    """INV-4 (крит. 4): cell-078 равна BASE + R7 с {K} = отношению из stream q06-p4-cohort; старой формулировки нет."""
    if COHORT_NEW not in _ids(nb):
        return [f"нет {COHORT_NEW}: {{K}} не из вывода"]
    K = _k_ratio(nb)
    errs = []
    t = _src(_by_id(nb, "cell-078"))
    if t != _apply(_src(_by_id(base, "cell-078")), [(R7_OLD, _fill(R7_NEW, K=K))]):
        errs.append("cell-078 ≠ BASE + R7 (с {K} из stream q06-p4-cohort)")
    if "защищают от новизны, но не от отбора" in t:
        errs.append("cell-078 содержит «защищают от новизны, но не от отбора»")
    return errs


# ---------------------------------------------------------------- П4: минимум NI (INV-5)
def _ni_stream(nb):
    st = _stream(_by_id(nb, NI_NEW))
    m = re.search(r"([+-]\d\.\d{3}) п\.п\. на день (\d+)", st)
    below = re.search(r"ниже границы NI: (\d+)", st)
    if not (m and below):
        return None
    return float(m.group(1)), int(m.group(2)), int(below.group(1))  # п.п., день, дней ниже границы


def _cancel_upper_pp(nb):
    """Верхние границы строки «Отмены, п.п.» из text/plain cell-086 (по всем блокам таблицы), п.п."""
    out = []
    for line in _plain(_by_id(nb, "cell-086")).splitlines():
        if line.startswith("Отмены, п.п."):
            out += [float(b) for _, b in re.findall(r"\[([+-]\d\.\d{2}); ([+-]\d\.\d{2})\]", line)]
    return out


def ni_cell_violations(nb):
    """INV-5 (крит. 5): q06-p4-ni-min между cell-086 и cell-087; NI_MARGIN = 0.002 (0.2 п.п.); минимум верхней
    границы m: 0.2 < m ≤ min верхних границ «Отмены» cell-086 + 0.005; дней ниже границы NI: 0."""
    ids = _ids(nb)
    if NI_NEW not in ids:
        return [f"нет ячейки {NI_NEW}"]
    errs = []
    if ids.index(NI_NEW) != ids.index("cell-086") + 1 or ids.index("cell-087") != ids.index(NI_NEW) + 1:
        errs.append(f"{NI_NEW} не между cell-086 и cell-087")
    src = _src(_by_id(nb, NI_NEW))
    for name in (NI_MARGIN_LINE, "upper_cancel", "full_cancel"):
        if name not in src:
            errs.append(f"в source {NI_NEW} нет «{name}»")
    val = _ni_stream(nb)
    if val is None:
        return errs + [f"stream {NI_NEW}: нет минимума «на день» или «ниже границы NI»"]
    m, day, below = val
    upper = _cancel_upper_pp(nb)
    if len(upper) != 3:
        errs.append(f"границ «Отмены» в cell-086: {len(upper)}, ожидалось 3")
    if below != 0:
        errs.append(f"дней ниже границы NI: {below} (стоп-условие: текст cell-087 неверен)")
    if not m > NI_MARGIN_PP:
        errs.append(f"минимум верхней границы {m:+.3f} п.п. не больше {NI_MARGIN_PP} (стоп-условие)")
    if upper and not m <= min(upper) + 0.005:
        errs.append(f"минимум {m:+.3f} п.п. больше min верхних границ {min(upper):+.2f} + 0.005")
    return errs


def cell087_violations(nb, base):
    if _dump(_by_id(nb, "cell-087")) != _dump(_by_id(base, "cell-087")):
        return ["cell-087 отличается от BASE (Q06 её не трогает; Q07)"]
    return []


# ---------------------------------------------------------------- INV-6: структура, формат, файлы
def structure_violations(nb, base, rel):
    """INV-6 (крит. 6; Q-INV-D): список id = BASE с вставками R1/R3/R6/R8; nbformat и metadata прежние; ячейки вне
    {изменённые} равны BASE по json; изменённые равны BASE + пары (source) и прочим полям BASE; новые — code,
    metadata {}, execution_count null, только stream."""
    errs = []
    if nb.get("nbformat") != base.get("nbformat") or nb.get("nbformat_minor") != base.get("nbformat_minor"):
        errs.append("nbformat/nbformat_minor изменены")
    if nb.get("metadata") != base.get("metadata"):
        errs.append("metadata ноутбука изменена")
    exp_ids = list(_ids(base))
    for new, anchor in INSERTS[rel].items():
        exp_ids.insert(exp_ids.index(anchor) + 1, new)
    if _ids(nb) != exp_ids:
        added = sorted(set(_ids(nb)) - set(_ids(base)))
        return errs + [f"список id ≠ BASE + вставки {sorted(INSERTS[rel])}; новые на REV: {added}"]
    by_rev = {c["id"]: c for c in nb["cells"]}
    expected = {}
    if rel == P3:
        expected["cell-086"] = _p3_expected_086(base, nb)
    else:
        expected["cell-041"] = _p4_expected_041(base, nb)
        expected["cell-068"] = _apply(_src(_by_id(base, "cell-068")), [(R5_OLD, R5_NEW)])
        expected["cell-078"] = _apply(_src(_by_id(base, "cell-078")),
                                      [(R7_OLD, _fill(R7_NEW, K=_k_ratio(nb)))])
    for cb in base["cells"]:
        cid = cb["id"]
        cr = by_rev[cid]
        if cid in CHANGED[rel]:
            want = dict(cb)
            want["source"] = expected[cid]
            got = dict(cr)
            got["source"] = _src(cr)
            if _dump(got) != _dump(want):
                errs.append(f"{cid}: ≠ BASE + пары (source {'совпадает' if got['source'] == want['source'] else 'не совпадает'})")
        elif _dump(cb) != _dump(cr):
            errs.append(f"{cid}: вне набора изменённых ячеек, но отличается от BASE")
    for new in INSERTS[rel]:
        c = by_rev[new]
        if c.get("cell_type") != "code" or c.get("metadata") != {} or c.get("execution_count") is not None:
            errs.append(f"{new}: нарушен формат (code, metadata {{}}, execution_count null)")
        outs = c.get("outputs", [])
        if not outs or any(o.get("output_type") != "stream" for o in outs):
            errs.append(f"{new}: выводы должны быть только stream из прогона")
    return errs


def _roundtrip_ok(raw, nb):
    return json.dumps(nb, ensure_ascii=False, indent=1) + "\n" == raw


def _whitelist_violations(files):
    return sorted(f for f in files if f not in ALLOWED_FILES)


def _qina_bad(files):
    return sorted(f for f in files
                  if (f.endswith("README.md") and not f.startswith("tests/")) or f in {"PLAN.md", "tests/hours_canon.py"})


def _qind_bad(files):
    return sorted(f for f in files if f.endswith(".ipynb") and f not in {P3, P4})


# ---------------------------------------------------------------- slow: nbclient префикса П4
@functools.lru_cache(maxsize=1)
def _slow_run():
    import nbformat
    from nbclient import NotebookClient
    raw = _nb(REV, P4)
    cut = _ids(raw).index(NI_NEW)
    raw["cells"] = raw["cells"][:cut + 1]
    for c in raw["cells"]:
        c["source"] = _src(c)
    nb = nbformat.from_dict(raw)
    old = os.environ.get("MPLBACKEND")
    os.environ["MPLBACKEND"] = "Agg"
    try:
        client = NotebookClient(nb, timeout=900, kernel_name="python3", allow_errors=False,
                                resources={"metadata": {"path": str(P4_DIR)}})
        client.execute()  # CellExecutionError при ошибке ячейки
    finally:
        if old is None:
            os.environ.pop("MPLBACKEND", None)
        else:
            os.environ["MPLBACKEND"] = old
    return nb


# ================================================================ тесты INV-1
def test_inv_1_cell068_text_and_no_phrase_on_rev():
    """INV-1 (крит. 2): в П4 на REV нет «при любом дне остановки»; cell-068 равна BASE + R5 (дословно)
    и содержит «одновременн», «конкретный день»."""
    nb, base = _nb(REV, P4), _nb(BASE, P4)
    errs = p4_text68_violations(nb, base)
    assert not errs, "\n".join(errs)


def test_inv_1_cell068_numbers_match_cell067_on_rev():
    """INV-1 (Q-INV-C, допуск 0.5 п.п.): новые числа cell-068 (97, 100%) — по значению из вывода cell-067;
    «97–100%» = минимум и максимум двух правых столбцов строк «до дня 7»."""
    nb, base = _nb(REV, P4), _nb(BASE, P4)
    errs = p4_text68_numbers_violations(nb, base)
    assert not errs, "\n".join(errs)


def test_inv_1_detector_power_on_base():
    """INV-1 (детектор): на BASE фраза «при любом дне остановки» есть, R5 нет, «97–100%» нет — предикаты падают."""
    base = _nb(BASE, P4)
    text_errs = p4_text68_violations(base, base)
    num_errs = p4_text68_numbers_violations(base, base)
    assert any("при любом дне остановки" in e for e in text_errs), f"текст-детектор не сработал: {text_errs}"
    assert any("97–100%" in e or "–" in e for e in num_errs), f"числовой детектор не сработал: {num_errs}"


# ================================================================ тесты INV-2
def test_inv_2_cell_structure_and_values_on_rev():
    """INV-2 (крит. 1): ячейка q06-p3-mcse одна, code, сразу после cell-085; литералы ⊆ {1}; stream содержит
    R, MCSE и зазор до 0.05; значения согласованы с сохранённым выводом cell-085 (p = 0.079, R = 100)."""
    nb = _nb(REV, P3)
    errs = p3_mcse_cell_violations(nb)
    assert not errs, "\n".join(errs)


def test_inv_2_cell086_text_on_rev():
    """INV-2 (крит. 1, Q-INV-C): cell-086 — «в этом прогоне», «MCSE», «Главный вывод раздела», без «Команда бы
    решила»; равна BASE + R2 с MCSE и зазором из stream q06-p3-mcse; новые числа — из вывода или 0.05/100."""
    nb, base = _nb(REV, P3), _nb(BASE, P3)
    errs = p3_text_violations(nb, base)
    assert not errs, "\n".join(errs)


def test_inv_2_detector_power_on_base():
    """INV-2 (детектор): на BASE нет ячейки q06-p3-mcse, в cell-086 есть «Команда бы решила» — предикаты падают."""
    base = _nb(BASE, P3)
    cell_errs = p3_mcse_cell_violations(base)
    text_errs = p3_text_violations(base, base)
    assert any(NEW3 in e for e in cell_errs), f"детектор ячейки не сработал: {cell_errs}"
    assert any("Команда бы решила" in e for e in text_errs), f"детектор текста не сработал: {text_errs}"


# ================================================================ тесты INV-3
def test_inv_3_aa_cell_structure_stream_and_stop_conditions_on_rev():
    """INV-3 (крит. 3): q06-p4-aa-mcse сразу после cell-040; литералы ⊆ {1, 4}; «повторов на строку: 2000»; 8 строк;
    GST/mSPRT совпадают с cell-039 (±0.0005); печатные MCSE и зазоры совместимы с округлением до 3 знаков;
    стоп-условия R4 (6000: зазоры ≤ 3; GST 6000/0.2/«Как есть» — максимум)."""
    nb = _nb(REV, P4)
    errs = aa_cell_violations(nb)
    assert not errs, "\n".join(errs)


def test_inv_3_cell041_text_on_rev():
    """INV-3 (крит. 3): cell-041 равна BASE + две пары R4 с числами из stream q06-p4-aa-mcse; «в этом прогоне» дважды;
    «держится на заявленном уровне» и «слегка выходит» отсутствуют; Z в (0, 3); новые числа — из вывода."""
    nb, base = _nb(REV, P4), _nb(BASE, P4)
    errs = p4_text41_violations(nb, base)
    assert not errs, "\n".join(errs)


def test_inv_3_detector_power_on_base():
    """INV-3 (детектор): на BASE ячейки q06-p4-aa-mcse нет, cell-041 содержит «держится на заявленном уровне» —
    предикаты падают."""
    base = _nb(BASE, P4)
    assert any(AA_NEW in e for e in aa_cell_violations(base)), "детектор ячейки не сработал"
    assert p4_text41_violations(base, base), "детектор текста cell-041 не сработал"


# ================================================================ тесты INV-4
def test_inv_4_cohort_cell_matches_independent_recompute_on_rev():
    """INV-4 (крит. 4): q06-p4-cohort после cell-077; ожидаемая оценка и отношение из stream совпадают с независимым
    пересчётом (веса 2800/3500, τ(d) из cell-072), отношение ∈ [1.30, 1.42]."""
    nb = _nb(REV, P4)
    errs = cohort_cell_violations(nb)
    assert not errs, "\n".join(errs)


def test_inv_4_cell078_text_on_rev():
    """INV-4 (крит. 4): cell-078 равна BASE + R7 с {K} из stream q06-p4-cohort; старой формулировки нет."""
    nb, base = _nb(REV, P4), _nb(BASE, P4)
    errs = p4_text78_violations(nb, base)
    assert not errs, "\n".join(errs)


def test_inv_4_detector_power_on_base():
    """INV-4 (детектор): на BASE нет ячейки q06-p4-cohort, в cell-078 старая формулировка — предикаты падают."""
    base = _nb(BASE, P4)
    assert any(COHORT_NEW in e for e in cohort_cell_violations(base)), "детектор ячейки не сработал"
    assert p4_text78_violations(base, base), "детектор текста cell-078 не сработал"


# ================================================================ тесты INV-5
def test_inv_5_ni_cell_position_and_stream_on_rev():
    """INV-5 (крит. 5): q06-p4-ni-min между cell-086 и cell-087; минимум верхней границы > 0.2 п.п. и ≤ min верхних
    границ «Отмены» (+0.43, +0.34, +0.36) + 0.005; дней ниже границы NI: 0."""
    nb = _nb(REV, P4)
    errs = ni_cell_violations(nb)
    assert not errs, "\n".join(errs)


def test_inv_5_cell087_unchanged_on_rev():
    """INV-5 (крит. 5): cell-087 побайтно (json, sort_keys) равна BASE."""
    nb, base = _nb(REV, P4), _nb(BASE, P4)
    errs = cell087_violations(nb, base)
    assert not errs, "\n".join(errs)


@pytest.mark.slow
def test_inv_5_slow_p4_prefix_executes_and_qualitative_conditions():
    """INV-5 (slow, крит. 5): префикс П4 (0…q06-p4-ni-min) исполняется nbclient без error-выводов; в прогоне минимум
    верхней границы > 0.2 п.п., дней ниже границы 0, минимум ≤ min верхних границ cell-086 + 0.005
    (качественные стоп-условия спеки; дрейф чисел не падает)."""
    fresh = _slow_run()
    bad = [cid for cid in _ids(fresh)
           if any(o.get("output_type") == "error" for o in _by_id(fresh, cid).get("outputs", []))]
    assert not bad, f"error-выводы в ячейках: {bad}"
    val = _ni_stream(fresh)
    assert val is not None, f"в прогоне нет stream {NI_NEW}: {_stream(_by_id(fresh, NI_NEW))!r}"
    m, _, below = val
    assert below == 0, f"в прогоне дней ниже границы NI: {below}"
    assert m > NI_MARGIN_PP, f"в прогоне минимум {m:+.3f} п.п. не > 0.2"
    upper = _cancel_upper_pp(_nb(REV, P4))
    assert m <= min(upper) + 0.005, f"в прогоне минимум {m:+.3f} п.п. > min верхних границ {min(upper)} + 0.005"


@pytest.mark.slow
def test_inv_5_slow_stream_equals_saved_or_drift_skip():
    """INV-5 (slow, крит. 5): stream q06-p4-ni-min в прогоне равен сохранённому; если stream cell-086 в прогоне ≠
    сохранённому (дрейф окружения, Q05) — pytest.skip с причиной."""
    fresh, saved = _slow_run(), _nb(REV, P4)
    if _stream(_by_id(fresh, "cell-086")) != _stream(_by_id(saved, "cell-086")):
        pytest.skip("дрейф окружения, Q05: stream cell-086 в прогоне отличается от сохранённого")
    got, want = _stream(_by_id(fresh, NI_NEW)), _stream(_by_id(saved, NI_NEW))
    assert got == want, f"stream {NI_NEW} в прогоне {got!r} ≠ сохранённый {want!r}"


DRIFT_Z_LIMIT = 3.0
DRIFT_300_KEYS = ((300, 0.2, "Как есть"), (300, 0.2, "С порогом"))


def _z_one_sided(r, n=2000):
    """Z = (r − 0.025)/√(r(1−r)/n) с его знаком (одностороннее, не |Z|); при r = 0 — −∞."""
    return -math.inf if r <= 0 else _z_of(r, n)


def _drift_z_violations(rates):
    """Предикат качественного текста R4 по долям text/plain cell-039 (rates — _cell039_rates), используется в
    дрейф-ветке INV-3 (slow) и в детекторе: 8 строк таблицы; а) все 8 значений GST и mSPRT при трафике 6000:
    Z < 3 («не превышает 2.5% больше чем на три MCSE»); б) mSPRT в строках 300/0.2 (обе): Z < 3 («сигнал, а не
    измеренное превышение»). Конкретные 2.9%, Z1–Z3 этот предикат не проверяет."""
    errs = []
    if len(rates) != 8:
        errs.append(f"в text/plain cell-039 строк таблицы: {len(rates)}, ожидалось 8")
    at6000 = sorted(k for k in rates if k[0] == 6000)
    if len(at6000) != 4:
        errs.append(f"строк при трафике 6000: {len(at6000)}, ожидалось 4")
    for k in at6000:
        for name, r in zip(("GST", "mSPRT"), rates[k]):
            z = _z_one_sided(r)
            if not z < DRIFT_Z_LIMIT:
                errs.append(f"{k} {name} = {r}: Z = {z:.2f} ≥ 3 (утверждение «не превышает … на три MCSE» неверно)")
    for k in DRIFT_300_KEYS:
        if k not in rates:
            errs.append(f"строки {k} нет в cell-039 прогона")
            continue
        r = rates[k][1]
        z = _z_one_sided(r)
        if not z < DRIFT_Z_LIMIT:
            errs.append(f"{k} mSPRT = {r}: Z = {z:.2f} ≥ 3 (утверждение «сигнал, а не измеренное превышение» неверно)")
    return errs


@pytest.mark.slow
def test_inv_3_slow_p4_prefix_stop_conditions_on_fresh_run():
    """INV-3/INV-4/INV-5 (slow, качественно; стоп-условия спеки). Сначала сверяется text/plain cell-039 прогона с
    сохранённым на REV. Без дрейфа: Z1–Z3 ∈ (0, 3), Z2 и Z3 > 0, GST 6000/0.2/«Как есть» — максимум среди 8 значений
    при 6000. При дрейфе (Q05): warnings.warn и предикат _drift_z_violations по долям прогона (Z < 3 односторонне);
    конкретные 2.9%, Z1–Z3 в этой ветке не проверяются — они привязаны к сохранённому прогону (не-slow INV-3).
    Безусловно в обеих ветках: {K} ∈ [1.30, 1.42], минимум NI > 0.2 п.п., дней ниже границы 0. Побайтного равенства
    не требуется."""
    fresh, saved = _slow_run(), _nb(REV, P4)
    errs = []
    if _plain(_by_id(fresh, "cell-039")) != _plain(_by_id(saved, "cell-039")):
        rates = _cell039_rates(fresh)
        warnings.warn("INFO дрейф окружения: text/plain cell-039 в прогоне отличается от сохранённого "
                      f"(строки 6000 (GST, mSPRT): {[rates[k] for k in sorted(rates) if k[0] == 6000]}); "
                      "проверяется качественный текст R4 (Z < 3), точные числа — не-slow INV-3")
        errs += _drift_z_violations(rates)
    else:
        rows = _aa_stream_rows(fresh)
        if len(rows) != 8:
            errs.append(f"в прогоне строк A/A: {len(rows)}, ожидалось 8")
        else:
            vals, _ = _p4_placeholders(fresh)
            for name in ("Z1", "Z2", "Z3"):
                if not 0 < float(vals[name]) < 3:
                    errs.append(f"в прогоне {name} = {vals[name]} не в (0, 3): текст R4 про «выше 2.5%» неверен")
            at6000 = [r for r in rows if r["traffic"] == 6000]
            vmax = max(max(r["gst"], r["msprt"]) for r in at6000)
            if _aa_row(rows, 6000, 0.2, "Как есть")["gst"] != vmax:
                errs.append(f"в прогоне GST 6000/0.2/«Как есть» = {_aa_row(rows, 6000, 0.2, 'Как есть')['gst']} "
                            f"не максимум при 6000 ({vmax}) — стоп-условие R4")
    k = _k_ratio(fresh)
    if k is None or not 1.30 <= float(k) <= 1.42:
        errs.append(f"в прогоне {{K}} = {k} вне [1.30, 1.42]")
    ni = _ni_stream(fresh)
    if ni is None or not ni[0] > NI_MARGIN_PP or ni[2] != 0:
        errs.append(f"в прогоне NI: {ni} — стоп-условие R8 (минимум > 0.2 п.п., дней ниже 0)")
    assert not errs, "стоп-условия спеки в прогоне П4 нарушены:\n" + "\n".join(errs)


def test_inv_3_detector_drift_predicate_on_saved_table_and_substitution():
    """INV-3 (детектор дрейф-ветки, не slow): предикат _drift_z_violations на сохранённой таблице cell-039 (REV)
    проходит; после подмены GST 6000/0.2/«Как есть» 0.029 → 0.040 (Z = 0.015/√(0.04·0.96/2000) ≈ 3.42) — падает."""
    saved = _cell039_rates(_nb(REV, P4))
    assert not _drift_z_violations(saved), f"на сохранённой таблице предикат падает: {_drift_z_violations(saved)}"
    key = (6000, 0.2, "Как есть")
    assert saved[key][0] == 0.029, f"ожидалась доля 0.029 в {key}, в таблице {saved[key][0]}"
    sub = dict(saved)
    sub[key] = (0.040, saved[key][1])
    errs = _drift_z_violations(sub)
    assert any("0.04" in e and "Z = 3.42" in e for e in errs), f"детектор не сработал на подмене: {errs}"


def test_inv_5_detector_power_on_base():
    """INV-5 (детектор): на BASE ячейки q06-p4-ni-min нет — предикат обязан падать."""
    base = _nb(BASE, P4)
    errs = ni_cell_violations(base)
    assert any(NI_NEW in e for e in errs), f"детектор не сработал: {errs}"


# ================================================================ тесты INV-6
def test_inv_6_structure_p3_p4_on_rev():
    """INV-6 (крит. 6; Q-INV-D): список id = BASE с вставками R1/R3/R6/R8; nbformat и metadata прежние; ячейки вне
    набора изменённых равны BASE по json; изменённые — BASE + пары; новые — code, metadata {}, stream-выводы."""
    for rel in (P3, P4):
        errs = structure_violations(_nb(REV, rel), _nb(BASE, rel), rel)
        assert not errs, f"{rel}:\n" + "\n".join(errs)


def test_inv_6_json_format_roundtrip_on_rev_and_base():
    """INV-6 (формат): json.dumps(ensure_ascii=False, indent=1) + перевод строки воспроизводит П3/П4 на BASE и REV."""
    for rel in (P3, P4):
        for rev in (BASE, REV):
            raw = _text(rev, rel)
            assert _roundtrip_ok(raw, json.loads(raw)), f"{rel} на {rev}: формат JSON не воспроизводится"


def test_inv_6_commit_files_within_whitelist():
    """INV-6 (Q-INV-B): файлы коммитов «Q06:» входят в «Границы» (П3, П4, ADR 0024, учётные файлы, tests/README)."""
    bad = _whitelist_violations(TASK_FILES)
    assert not bad, f"файлы вне белого списка: {bad}"


def test_inv_6_adr_has_required_terms_on_rev():
    """INV-6 (крит. 5): ADR 0024 содержит «MCSE», «одновременн», «cell-087», «1.36», «вариант А»."""
    adr = _text(REV, ADR)
    missing = [t for t in ("MCSE", "одновременн", "cell-087", "1.36", "вариант А") if t not in adr]
    assert not missing, f"в ADR нет: {missing}"


def test_inv_6_build_site_exit_zero():
    """INV-6 (крит. 6): python site/build_site.py возвращает 0."""
    r = subprocess.run([sys.executable, "site/build_site.py"], cwd=ROOT, capture_output=True, text=True,
                       timeout=540)
    assert r.returncode == 0, f"build_site код {r.returncode}\nstderr:{r.stderr[-1500:]}"


def test_qinv_a_no_readme_hours_passports_touched():
    """Q-INV-A: в коммитах Q06 нет README занятий, PLAN.md, tests/hours_canon.py (часы, паспорта, шапки не меняются)."""
    bad = _qina_bad(TASK_FILES)
    assert not bad, f"затронуты учётные по Q-INV-A файлы: {bad}"


def test_qinv_d_only_p3_p4_notebooks_changed():
    """Q-INV-D: из ноутбуков коммиты Q06 меняют ровно П3 и П4; ядро 03/07/12/15 и прочие занятия не трогают."""
    assert not _qind_bad(TASK_FILES), f"посторонние ноутбуки: {_qind_bad(TASK_FILES)}"
    assert sorted(f for f in TASK_FILES if f.endswith(".ipynb")) == sorted([P3, P4])


def test_inv_6_detector_structure_flags_base():
    """INV-6 (детектор): на BASE список id не равен BASE + вставки (ячеек Q06 нет) — структурная проверка падает."""
    for rel in (P3, P4):
        base = _nb(BASE, rel)
        assert structure_violations(base, base, rel), f"детектор структуры не сработал на BASE {rel}"


def test_qinv_d_detector_foreign_notebook_is_flagged():
    """Q-INV-D (детектор): ноутбук ядра 03 в списке файлов задачи должен быть помечен."""
    fake = {f"{C1}/03. Фиктивное занятие/lecture.ipynb"}
    assert _qind_bad(TASK_FILES | fake) == sorted(fake), "детектор Q-INV-D не сработал"


def test_whitelist_detector_flags_foreign_files():
    """INV-6 (детектор белого списка): ядро 03, site/, PLAN.md и tests/hours_canon.py в списке — помечаются."""
    foreign = {"site/build_site.py", "PLAN.md", "tests/hours_canon.py", f"{C1}/03. Фиктивное занятие/lecture.ipynb"}
    assert set(_whitelist_violations(TASK_FILES | foreign)) == foreign, "детектор белого списка не сработал"


# ================================================================ сверх спеки (только информационно)
def test_info_beyond_spec_hints():
    """Сверх спеки (информационно, не падает): «держат уровень» в других занятиях Курса I (кандидаты в PROGRESS);
    Pandas4Warning в cell-077 П4 (вне спеки)."""
    notes = []
    for rel in _git("ls-tree", "-r", "--name-only", REV).splitlines():
        if rel.startswith(C1) and rel.endswith(".ipynb") and rel not in (P3, P4):
            for c in _md(_nb(REV, rel)):
                if "держат уровень" in _src(c):
                    notes.append(f"{rel} {c.get('id')}: «держат уровень» (вне Q06, кандидат)")
    if "Pandas4Warning" in _stream(_by_id(_nb(REV, P4), "cell-077")):
        notes.append("П4 cell-077: Pandas4Warning при dayofweek (вне Q06, кандидат)")
    for n in notes:
        warnings.warn(n)
