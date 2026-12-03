"""Тесты Q03: точечные ошибки формулировок в лекциях 02, 04, 07, 10 (specs/Q03.md, INV-1…INV-6;
общие инварианты Q1 Q-INV-A…D, применимые к Q03).

Конвенции tests/README.md (регрессионные тесты задачи Qxx):
- объекты задачи — коммиты с темой, начинающейся с «Q03:»; BASE = родитель первого из них;
- REV = последний коммит «Q03:», меняющий *.ipynb; env Q03_REV переопределяет REV
  (Q03_REV=31abd46^ — состояние до задачи; на нём INV-1…INV-5 обязаны падать);
- тексты ноутбуков читаются с BASE и REV через git show, а не из рабочего дерева; сети нет;
- белый список файлов задачи перечислен явно (INV-6), а не выводится из коммита;
- детекторы (`*_detector_*`) вычисляют предикаты на BASE или на мутанте независимо от Q03_REV;
- INV-2(в) исполняет первую code-ячейку 04 и ячейку β-поправки в подпроцессе
  (`sys.executable -I`, MPLBACKEND=Agg, таймаут 60 с);
- сверх спеки — только предупреждения (warnings), не падения.

Метки ячеек: id из `metadata.id` (02, 07) или из `id` (04, 10); код-ячейка β-поправки 04 без id
опознаётся по `sample_multiplier = ` и получает метку SM.
"""
import copy
import json
import os
import re
import subprocess
import sys
import warnings
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
C1 = "1. Дизайн и анализ экспериментов"
NB02 = f"{C1}/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb"
NB04 = f"{C1}/04. Множественное тестирование гипотез/lecture.ipynb"
NB07 = f"{C1}/07. Опасность малой мощности. Ошибки S и M типов/lecture.ipynb"
NB10 = f"{C1}/10. Futility-анализ/lecture.ipynb"
NOTEBOOKS = [NB02, NB04, NB07, NB10]
INDENT = {NB02: 1, NB04: 2, NB07: 2, NB10: 1}  # отступ JSON как в исходнике (спека, «Требуемый результат»)
TASK = "Q03:"
SM = "code-sm"  # метка код-ячейки β-поправки 04 (без id)

CPT_IDS = {"EZ_d373QgZyL", "pirTWcjvYxbI", "8Q3UXQ3dYxbI", "h9HGaM6VZ9IX"}  # спека, INV-1 (⊇)
CPT_WORDS = ("конечн", "дисперс", "независим")
OLD_METRIC_PHRASE = "успеха метрики 1"
B12A = "b12a-04-task-review"
B12A_NEED = ("хотя бы одна", "все $G$ guardrail")
BETA_OLD_LINE = "z_alpha = stats.norm.ppf(1 - 0.05 / 2)\n"
BETA_NEW_PREFIX = "z_alpha = stats.norm.ppf(1 - 0.05)  # односторонний"
BETA_STREAM_POWER = "Мощность решения при G = 10 без поправки: 8.6%"
BETA_EXPECTED_M = 2.26
S07_CELL = "b10d2-07-tau"
S07_OLD = r"$s^2$ и $\hat\mu$ завышены"
S07_PARA = "При отборе по значимости"
S07_NEED = ("завышен", "занижен", "вычитание шума это не исправляет")
EC = "ec4881ec"
MD031 = "md-031"
MD031_LINE = "FPR у вариантов с futility"
TABLE = "code-033"
EC_FORBIDDEN = ("очень консервативен", "близок к CP")
EC_NEED = ("агрессивен по futility", r"возрастает по $\theta_0$")
MD031_FORBIDDEN = ("в пределах шума около 5%",)
# (число в тексте, строка таблицы code-033, индекс столбца: 0 FPR, 1 мощность, 2 futility при H1)
EC_CLAIMS = [
    (40.8, "GST + PPoS-futility", 2),
    (19.1, "GST + CP-futility", 2),
    (58.5, "GST + PPoS-futility", 1),
    (2.7, "GST + PPoS-futility", 0),
    (5.0, "GST + CP-futility", 0),
]
MD031_CLAIMS = [
    (4.8, "GST + futility (non-binding)", 0),
    (5.0, "GST + CP-futility", 0),
    (2.7, "GST + PPoS-futility", 0),
]
ALLOWED_FILES = set(NOTEBOOKS) | {
    "specs/Q03.md", "reports/coder-Q03.md", "reports/tester-Q03.md", "reports/reviewer-Q03.md",
    "tests/test_Q03.py", "tests/README.md", "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md",
}
ADR_RE = re.compile(r"docs/decisions/0023-q03-[^/]+\.md")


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
assert COMMITS, "нет коммитов с темой «Q03:»"
NB_COMMITS = [h for h in COMMITS if any(f.endswith(".ipynb") for f in _files_of(h))]
assert NB_COMMITS, "нет коммитов «Q03:», меняющих *.ipynb"
BASE = f"{COMMITS[0]}^"
REV = os.environ.get("Q03_REV") or NB_COMMITS[-1]
TASK_FILES = set().union(*(_files_of(h) for h in COMMITS))
FINAL = NB_COMMITS[-1]  # итоговая ревизия задачи; детекторы строят мутанты от неё, не от Q03_REV


# ---------------------------------------------------------------- ноутбуки
def _nb(rev, rel):
    return json.loads(_text(rev, rel))


def _src(cell):
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def _join(t):
    return "".join(t) if isinstance(t, list) else (t or "")


def _cid(cell):
    return cell.get("id") or cell.get("metadata", {}).get("id")


def _label(cell):
    if cell.get("cell_type") == "code" and "sample_multiplier = " in _src(cell):
        return SM
    return _cid(cell)


def _paras(text):
    return [p for p in re.split(r"\n\s*\n", text) if p.strip()]


def _md_cells(nb):
    return [c for c in nb["cells"] if c.get("cell_type") == "markdown"]


def _by_label(nb, label):
    hits = [c for c in nb["cells"] if _label(c) == label]
    assert len(hits) == 1, f"метка {label}: найдено {len(hits)} ячеек, ожидалась 1"
    return hits[0]


def _stream(cell):
    return "".join(_join(o.get("text", "")) for o in cell.get("outputs", []) if o.get("output_type") == "stream")


def _cell_dump(cell):
    return json.dumps(cell, sort_keys=True, ensure_ascii=False)


def _changed_labels(base, rev):
    """Метки ячеек REV, отличающихся от BASE (пары по индексу; порядок уже проверен структурным тестом)."""
    return [_label(cr) for cb, cr in zip(base["cells"], rev["cells"]) if _cell_dump(cb) != _cell_dump(cr)]


def _structure_violations(base, rev):
    errs = []
    if len(base["cells"]) != len(rev["cells"]):
        errs.append(f"число ячеек {len(rev['cells'])} ≠ BASE {len(base['cells'])}")
        return errs
    if [_label(c) for c in base["cells"]] != [_label(c) for c in rev["cells"]]:
        errs.append("список меток/порядок ячеек отличается от BASE")
    if base.get("metadata") != rev.get("metadata"):
        errs.append("metadata ноутбука отличается от BASE")
    for k in ("nbformat", "nbformat_minor"):
        if base.get(k) != rev.get(k):
            errs.append(f"{k}: {rev.get(k)} ≠ BASE {base.get(k)}")
    return errs


# ---------------------------------------------------------------- INV-1 (02)
def _cpt_violations(nb):
    errs, seen = [], set()
    for c in _md_cells(nb):
        for p in _paras(_src(c)):
            if "ЦПТ" not in p:
                continue
            seen.add(_label(c))
            miss = [w for w in CPT_WORDS if w not in p]
            if miss:
                errs.append(f"{_label(c)}: абзац с ЦПТ без {miss}: {p[:80]!r}")
    for cid in sorted(CPT_IDS - seen):
        errs.append(f"ячейка {cid}: нет абзаца с ЦПТ (ожидалась по спеке)")
    return errs


# ---------------------------------------------------------------- INV-2 (04)
def _metric_rule_violations(nb):
    errs = []
    for c in nb["cells"]:
        if OLD_METRIC_PHRASE in _src(c):
            errs.append(f"{_label(c)}: есть «{OLD_METRIC_PHRASE}»")
    b = _by_label(nb, B12A)
    for need in B12A_NEED:
        if need not in _src(b):
            errs.append(f"{B12A}: нет «{need}»")
    return errs


def _beta_static_violations(nb):
    errs = []
    sm = [c for c in nb["cells"] if c.get("cell_type") == "code" and "sample_multiplier = " in _src(c)]
    if len(sm) != 1:
        return [f"код-ячеек с «sample_multiplier = »: {len(sm)}, ожидалась 1"]
    s = _src(sm[0])
    if "ppf(1 - 0.05 / 2)" in s:
        errs.append("β-ячейка содержит ppf(1 - 0.05 / 2) (двусторонний z)")
    if "ppf(1 - 0.05)" not in s:
        errs.append("β-ячейка не содержит ppf(1 - 0.05) (односторонний z)")
    return errs


def _m_analytic(G=10, alpha=0.05, beta=0.2):
    from scipy import stats
    z = stats.norm.ppf
    return ((z(1 - alpha) + z(1 - beta / (G + 1))) / (z(1 - alpha) + z(1 - beta))) ** 2


RE_M = re.compile(r"с поправкой: в ([\d.]+) раза")


def _m_out(stream):
    m = RE_M.search(stream)
    return float(m.group(1)) if m else None


FIRST_CODE_DROP = re.compile(r"^\s*(from|import)\s+(ipywidgets|tqdm|statsmodels)\b")


def _run_beta_cell(tmp_path, nb, beta_src=None):
    """Исполняет первую code-ячейку 04 (без импортов ipywidgets/tqdm/statsmodels) и β-ячейку в подпроцессе."""
    first = next(c for c in nb["cells"] if c.get("cell_type") == "code")
    setup = "\n".join(ln for ln in _src(first).splitlines() if not FIRST_CODE_DROP.match(ln))
    beta = beta_src if beta_src is not None else _src(_by_label(nb, SM))
    script = tmp_path / "nb04_beta.py"
    script.write_text(setup + "\n\n" + beta + "\n", encoding="utf-8")
    env = {**os.environ, "MPLBACKEND": "Agg"}
    return subprocess.run([sys.executable, "-I", "-X", "utf8", str(script)], cwd=tmp_path,
                          capture_output=True, text=True, encoding="utf-8", env=env, timeout=60)


# ---------------------------------------------------------------- INV-3 (07)
def _tau_violations(rev):
    errs = []
    s = _src(_by_label(rev, S07_CELL))
    if S07_OLD in s:
        errs.append(f"{S07_CELL}: есть одностороннее «{S07_OLD}»")
    paras = [p for p in _paras(s) if S07_PARA in p]
    if len(paras) != 1:
        errs.append(f"абзацев с «{S07_PARA}»: {len(paras)}, ожидался 1")
    else:
        for need in S07_NEED:
            if need not in paras[0]:
                errs.append(f"{S07_CELL}: в абзаце нет «{need}»")
    return errs


def _s07_violations(base, rev):
    return _tau_violations(rev) + _other_cells_violations(base, rev, {S07_CELL})


def _other_cells_violations(base, rev, changeable):
    errs = []
    for cb, cr in zip(base["cells"], rev["cells"]):
        lab = _label(cr)
        if lab in changeable:
            continue
        if _cell_dump(cb) != _cell_dump(cr):
            errs.append(f"{lab}: ячейка вне списка изменяемых отличается от BASE")
    return errs


# ---------------------------------------------------------------- INV-4 (10)
def _table033(nb):
    """Таблица code-033 из text/plain: строка → [FPR, мощность, futility при H1, доля данных] (в %)."""
    cell = _by_label(nb, TABLE)
    text = None
    for o in cell.get("outputs", []):
        if o.get("output_type") == "execute_result" and "text/plain" in o.get("data", {}):
            text = _join(o["data"]["text/plain"])
    assert text, "у code-033 нет text/plain-вывода"
    names, vals = {}, {}
    for ln in text.splitlines():
        m = re.match(r"^\s*(\d+)\s+(.*)$", ln)
        if not m:
            continue
        idx, rest = int(m.group(1)), m.group(2)
        head = re.split(r"\s*\d+(?:\.\d+)?%", rest)[0].strip()
        if head:
            names[idx] = head
        vals.setdefault(idx, []).extend(float(x) for x in re.findall(r"(\d+(?:\.\d+)?)%", rest))
    assert sorted(names) == list(range(6)), f"ожидалось 6 строк таблицы, найдено {sorted(names)}"
    assert all(len(vals[i]) == 4 for i in range(6)), {i: len(vals[i]) for i in range(6)}
    return {names[i]: vals[i] for i in range(6)}


def _pct(s):
    return float(s.replace(",", "."))


def _ten_violations(base, rev):
    errs = []
    for c in _md_cells(rev):
        s = _src(c)
        for f in EC_FORBIDDEN:
            if f in s:
                errs.append(f"{_label(c)}: есть «{f}»")
    for f in MD031_FORBIDDEN:
        if f in _src(_by_label(rev, MD031)):
            errs.append(f"{MD031}: есть «{f}»")
    ec = _src(_by_label(rev, EC))
    for f in ("консерватив",):
        if f in ec:
            errs.append(f"{EC}: есть «{f}»")
    for f in EC_NEED:
        if f not in ec:
            errs.append(f"{EC}: нет «{f}»")
    return errs


def _numbers_violations(rev):
    """Числа §3.1 (ec4881ec) и пункта md-031 — по значению с ячейкой code-033 (допуск 0.05 п.п.)."""
    errs = []
    table = _table033(rev)
    ec_vals = [_pct(x) for x in re.findall(r"(\d+(?:[.,]\d+)?)%", _src(_by_label(rev, EC)))]
    if ec_vals != [v for v, _, _ in EC_CLAIMS]:
        errs.append(f"{EC}: проценты {ec_vals} ≠ ожидаемые {[v for v, _, _ in EC_CLAIMS]}")
    for (v, row, col), got in zip(EC_CLAIMS, ec_vals):
        if abs(table[row][col] - got) > 0.05:
            errs.append(f"{EC} {got}%: в code-033 «{row}», столбец {col} = {table[row][col]}%")
    alpha = re.search(r"alpha=([\d.]+)", _src(_by_label(rev, TABLE)))
    nominal = float(alpha.group(1)) * 100 if alpha else None
    md_line = [ln for ln in _src(_by_label(rev, MD031)).split("\n") if MD031_LINE in ln]
    if len(md_line) != 1:
        return errs + [f"{MD031}: строк с «{MD031_LINE}»: {len(md_line)}"]
    raw = re.findall(r"(\d+(?:[.,]\d+)?)%", md_line[0])
    # первое число — номинальный α (5%) из code-033 (alpha=0.05), а не выход таблицы
    if not raw or nominal is None or abs(_pct(raw[0]) - nominal) > 0.05:
        errs.append(f"{MD031}: номинальный α в строке {raw[:1]} ≠ alpha из code-033 {nominal}")
    md_vals = [_pct(x) for x in raw[1:]]
    if md_vals != [v for v, _, _ in MD031_CLAIMS]:
        errs.append(f"{MD031}: проценты {md_vals} ≠ ожидаемые {[v for v, _, _ in MD031_CLAIMS]}")
    for (v, row, col), got in zip(MD031_CLAIMS, md_vals):
        if abs(table[row][col] - got) > 0.05:
            errs.append(f"{MD031} {got}%: в code-033 «{row}», столбец {col} = {table[row][col]}%")
    return errs


# ---------------------------------------------------------------- INV-5 / INV-6 / Q-INV-A…D
EXPECTED_CHANGED = {
    NB02: {"EZ_d373QgZyL", "pirTWcjvYxbI", "8Q3UXQ3dYxbI", "h9HGaM6VZ9IX"},
    NB04: {B12A, SM},
    NB07: {S07_CELL},
    NB10: {EC, MD031},
}


def _whitelist_violations(files):
    return sorted(f for f in files if f not in ALLOWED_FILES and not ADR_RE.fullmatch(f))


# ================================================================ тесты

# ---- INV-1 (02): ЦПТ с условиями
def test_inv_1_cpt_paragraphs_name_independence_and_finite_variance_on_rev():
    """INV-1: в 02 на REV каждый абзац markdown с «ЦПТ» содержит «конечн», «дисперс», «независим»;
    множество таких ячеек включает четыре ячейки спеки."""
    errs = _cpt_violations(_nb(REV, NB02))
    assert not errs, "\n".join(errs)


def test_inv_1_detector_power_on_base():
    """INV-1 (детектор): на BASE (до задачи) абзацы с ЦПТ без условий — проверка обязана падать."""
    errs = _cpt_violations(_nb(BASE, NB02))
    assert errs, "детектор не сработал на BASE"


# ---- INV-2 (04): метрики, β-поправка
def test_inv_2_a_no_old_metric_rule_and_new_rule_in_b12a_on_rev():
    """INV-2(а): ни одна ячейка 04 на REV не содержит «успеха метрики 1»; b12a — «хотя бы одна» и «все $G$ guardrail»."""
    errs = _metric_rule_violations(_nb(REV, NB04))
    assert not errs, "\n".join(errs)


def test_inv_2_a_detector_power_on_base():
    """INV-2(а, детектор): на BASE в разборе 04 есть «успеха метрики 1» — проверка обязана падать."""
    errs = _metric_rule_violations(_nb(BASE, NB04))
    assert errs, "детектор не сработал на BASE"


def test_inv_2_b_beta_cell_one_sided_z_and_printed_m_equals_analytic():
    """INV-2(б): ровно одна β-ячейка; на REV в ней ppf(1 - 0.05), без ppf(1 - 0.05 / 2); напечатанное
    число = 2.26 и совпадает с аналитикой |m_out − m| ≤ 0.005; строка 8.6% сохранена."""
    nb = _nb(REV, NB04)
    errs = _beta_static_violations(nb)
    stream = _stream(_by_label(nb, SM))
    m_out = _m_out(stream)
    assert not errs, "\n".join(errs)
    assert m_out is not None, f"в stream β-ячейки нет «с поправкой: в …»: {stream!r}"
    m = _m_analytic()
    assert m_out == BETA_EXPECTED_M, f"напечатано {m_out}, ожидалось {BETA_EXPECTED_M}"
    assert abs(m_out - m) <= 0.005, f"напечатано {m_out}, аналитика {m:.4f}"
    assert BETA_STREAM_POWER in stream, f"строка {BETA_STREAM_POWER!r} отсутствует в stream: {stream!r}"


def test_inv_2_b_detector_power_on_base():
    """INV-2(б, детектор): на BASE β-ячейка использует ppf(1 - 0.05 / 2) и печатает 2.09 — проверка обязана падать."""
    nb = _nb(BASE, NB04)
    errs = _beta_static_violations(nb)
    m_out = _m_out(_stream(_by_label(nb, SM)))
    assert errs and m_out != BETA_EXPECTED_M, f"детектор не сработал на BASE: errs={errs}, m_out={m_out}"


def test_inv_2_c_beta_cell_executes_and_stdout_equals_saved_stream(tmp_path):
    """INV-2(в): первая code-ячейка 04 (без ipywidgets/tqdm/statsmodels) и β-ячейка исполняются
    sys.executable -I в пустой временной папке, MPLBACKEND=Agg, 60 с; stdout построчно равен stream."""
    nb = _nb(REV, NB04)
    r = _run_beta_cell(tmp_path, nb)
    assert r.returncode == 0, f"код {r.returncode}\nstderr:\n{r.stderr[-2000:]}"
    saved = _stream(_by_label(nb, SM))
    assert r.stdout.splitlines() == saved.splitlines(), f"stdout:\n{r.stdout}\nсохранено:\n{saved}"


def test_inv_2_c_detector_mutated_formula_breaks_stream_match(tmp_path):
    """INV-2(в, детектор): мутант β-ячейки с двусторонним z печатает 2.09 — несовпадение со stream обязано проявиться."""
    nb = _nb(FINAL, NB04)
    mutant = _src(_by_label(nb, SM)).replace("ppf(1 - 0.05)", "ppf(1 - 0.05 / 2)")
    assert mutant != _src(_by_label(nb, SM)), "мутация не применилась"
    r = _run_beta_cell(tmp_path, nb, beta_src=mutant)
    assert r.returncode == 0, f"мутант не исполнился: {r.stderr[-1000:]}"
    saved = _stream(_by_label(nb, SM))
    assert r.stdout.splitlines() != saved.splitlines(), "детектор не сработал: мутант совпал с сохранённым stream"


# ---- INV-3 (07): направление смещения s²
def test_inv_3_tau_cell_names_both_directions_and_no_one_sided_claim_on_rev():
    """INV-3: в b10d2-07-tau на REV нет «$s^2$ и $\\hat\\mu$ завышены»; абзац с «При отборе по значимости»
    содержит «завышен», «занижен», «вычитание шума это не исправляет»."""
    errs = _tau_violations(_nb(REV, NB07))
    assert not errs, "\n".join(errs)


def test_inv_3_other_cells_of_07_and_metadata_equal_base():
    """INV-3: все прочие ячейки 07 (source, outputs, metadata), порядок id и metadata ноутбука равны BASE."""
    base, rev = _nb(BASE, NB07), _nb(REV, NB07)
    errs = _structure_violations(base, rev) + _other_cells_violations(base, rev, {S07_CELL})
    assert not errs, "\n".join(errs)


def test_inv_3_detector_power_on_base():
    """INV-3 (детектор): на BASE в b10d2-07-tau стоит «$s^2$ и $\\hat\\mu$ завышены» — проверка обязана падать."""
    errs = _s07_violations(_nb(BASE, NB07), _nb(BASE, NB07))
    assert any("завышены" in e for e in errs), f"детектор не сработал на BASE: {errs}"


# ---- INV-4 (10): PPoS и числа
def test_inv_4_forbidden_phrases_absent_and_required_phrases_present_on_rev():
    """INV-4: в 10 на REV нет «очень консервативен» и «близок к CP»; в ec4881ec нет «консерватив», есть
    «агрессивен по futility» и «возрастает по $\\theta_0$»; в md-031 нет «в пределах шума около 5%»."""
    errs = _ten_violations(_nb(BASE, NB10), _nb(REV, NB10))
    assert not errs, "\n".join(errs)


def test_inv_4_numbers_match_code_033_by_value_on_rev():
    """INV-4 (Q-INV-C): числа ec4881ec (40.8, 19.1, 58.5, 2.7, 5.0) и пункта md-031 (4,8 / 5,0 / 2,7)
    совпадают по значению (допуск 0.05 п.п.) со строками и столбцами таблицы code-033."""
    errs = _numbers_violations(_nb(REV, NB10))
    assert not errs, "\n".join(errs)


def test_inv_4_detector_power_on_base():
    """INV-4 (детектор): на BASE в ec4881ec «очень консервативен» и «близок к CP», в md-031 «в пределах шума около 5%»."""
    base = _nb(BASE, NB10)
    errs = _ten_violations(base, base)
    assert any("очень консервативен" in e for e in errs) and any("md-031" in e for e in errs), errs


def test_inv_4_numbers_detector_power_on_base():
    """INV-4 (детектор, числа): на BASE число 5.0 и 2.7 в пункте md-031 без 4,8 — числовой предикат обязан упасть."""
    errs = _numbers_violations(_nb(BASE, NB10))
    assert errs, "числовой детектор не сработал на BASE"


# ---- INV-5 (структура всех четырёх ноутбуков)
@pytest.mark.parametrize("nb_rel", NOTEBOOKS, ids=["02", "04", "07", "10"])
def test_inv_5_changed_cells_equal_allowed_list(nb_rel):
    """INV-5: на REV отличаются ровно ячейки из списка «Можно менять» для этого ноутбука;
    число и порядок ячеек, metadata и nbformat равны BASE."""
    base, rev = _nb(BASE, nb_rel), _nb(REV, nb_rel)
    errs = _structure_violations(base, rev)
    changed = set(_changed_labels(base, rev))
    if changed != EXPECTED_CHANGED[nb_rel]:
        errs.append(f"изменённые ячейки {sorted(map(str, changed))} ≠ ожидаемые {sorted(EXPECTED_CHANGED[nb_rel])}")
    assert not errs, "\n".join(errs)


def test_inv_5_beta_cell_only_one_source_line_and_outputs_changed():
    """INV-5: в β-ячейке 04 отличается ровно одна строка source (z_alpha), outputs; execution_count
    и прочие поля равны BASE."""
    b, r = _by_label(_nb(BASE, NB04), SM), _by_label(_nb(REV, NB04), SM)
    bl, rl = _src(b).splitlines(keepends=True), _src(r).splitlines(keepends=True)
    assert len(bl) == len(rl), f"число строк source {len(rl)} ≠ BASE {len(bl)}"
    diff = [(x, y) for x, y in zip(bl, rl) if x != y]
    assert len(diff) == 1, f"отличающихся строк source: {len(diff)}"
    assert diff[0][0] == BETA_OLD_LINE, f"BASE-строка: {diff[0][0]!r}"
    assert diff[0][1].startswith(BETA_NEW_PREFIX), f"REV-строка: {diff[0][1]!r}"
    rest_b = {k: v for k, v in b.items() if k not in ("source", "outputs")}
    rest_r = {k: v for k, v in r.items() if k not in ("source", "outputs")}
    assert rest_b == rest_r, f"поля кроме source/outputs отличаются: {set(rest_b) ^ set(rest_r) or 'значения'}"
    assert r.get("execution_count") == 25, f"execution_count {r.get('execution_count')} ≠ 25"
    assert b.get("outputs") != r.get("outputs"), "outputs β-ячейки не пересчитаны"


def _format_violations(text, nb_rel):
    if json.dumps(json.loads(text), ensure_ascii=False, indent=INDENT[nb_rel]) + "\n" != text:
        return [f"{nb_rel[:2]}: формат JSON отличается от исходного (отступ {INDENT[nb_rel]}, ensure_ascii=False)"]
    return []


def test_inv_5_json_format_and_source_types_preserved():
    """INV-5 (требуемый результат спеки): JSON на REV round-trip'ится с отступом как в исходнике,
    ensure_ascii=False, хвостовым переводом строки; тип source у изменённых ячеек и 07 (str) равен BASE."""
    errs = []
    for nb_rel in NOTEBOOKS:
        errs += _format_violations(_text(REV, nb_rel), nb_rel)
        base, rev = _nb(BASE, nb_rel), _nb(REV, nb_rel)
        for cb, cr in zip(base["cells"], rev["cells"]):
            if _label(cr) in EXPECTED_CHANGED[nb_rel] and type(cb["source"]) is not type(cr["source"]):
                errs.append(f"{nb_rel[:2]} {_label(cr)}: тип source {type(cr['source']).__name__} ≠ BASE")
    tau = _by_label(_nb(REV, NB07), S07_CELL)
    if not isinstance(tau["source"], str):
        errs.append("07 b10d2-07-tau: source должен остаться строкой")
    assert not errs, "\n".join(errs)


def test_inv_5_format_detector_reindented_text_is_flagged():
    """INV-5 (детектор формата): файл, переписанный с отступом 4, должен быть помечен."""
    text = json.dumps(json.loads(_text(FINAL, NB02)), ensure_ascii=False, indent=4) + "\n"
    assert _format_violations(text, NB02), "детектор формата не сработал"


def test_inv_5_detector_unlisted_cell_mutation_is_flagged():
    """INV-5 (детектор): мутант REV с правкой ячейки вне списка даёт расхождение с ожидаемым набором."""
    base = _nb(FINAL, NB02)
    mutant = copy.deepcopy(base)
    mutant["cells"][0]["source"] = "x"  # первая ячейка 02 не входит в список
    changed = set(_changed_labels(base, mutant))
    assert changed == {_label(base["cells"][0])}, f"детектор: изменено {changed}, ожидалась одна ячейка"
    assert changed != EXPECTED_CHANGED[NB02], "детектор не сработал на мутанте"


# ---- INV-6 и Q-INV-A…D
def test_inv_6_commit_files_within_whitelist():
    """INV-6 (Q-INV-B): файлы коммитов «Q03:» входят в явный белый список (четыре ноутбука, учётные файлы, ADR 0023)."""
    bad = _whitelist_violations(TASK_FILES)
    assert not bad, f"файлы вне белого списка: {bad}"


def test_inv_6_detector_whitelist_flags_foreign_files():
    """INV-6 (детектор): ядро 03, site/ и PLAN.md вне белого списка — проверка обязана их поймать."""
    foreign = {"site/build_site.py", "PLAN.md", "tests/hours_canon.py", f"{C1}/03. Фиктивное занятие/lecture.ipynb"}
    assert set(_whitelist_violations(TASK_FILES | foreign)) == foreign, "детектор не поймал чужие файлы"


def _qina_bad(files):
    return sorted(f for f in files
                  if (f.endswith("README.md") and not f.startswith("tests/")) or f in {"PLAN.md", "tests/hours_canon.py"})


def _qind_bad(files):
    return sorted(f for f in files if f.endswith(".ipynb") and f not in NOTEBOOKS)


def test_qinv_a_no_readme_hours_passports_touched():
    """Q-INV-A: в коммитах Q03 нет README занятий, PLAN.md, tests/hours_canon.py (часы, паспорта, шапки не меняются)."""
    bad = _qina_bad(TASK_FILES)
    assert not bad, f"затронуты учётные по Q-INV-A файлы: {bad}"


def test_qinv_a_detector_readme_of_lesson_is_flagged():
    """Q-INV-A (детектор): README занятия и PLAN.md в списке файлов должны быть помечены."""
    fake = {f"{NB02[:-len('lecture.ipynb')]}README.md", "PLAN.md"}
    assert set(_qina_bad(TASK_FILES | fake)) == fake, "детектор Q-INV-A не сработал"


def test_qinv_d_only_four_notebooks_changed_no_core_notebook_touched():
    """Q-INV-D: из ноутбуков коммиты Q03 меняют ровно 02, 04, 07, 10; ядро 03/12/15 и П1–П4 не трогают."""
    assert not _qind_bad(TASK_FILES), f"посторонние ноутбуки: {_qind_bad(TASK_FILES)}"
    assert sorted(f for f in TASK_FILES if f.endswith(".ipynb")) == sorted(NOTEBOOKS)


def test_qinv_d_detector_foreign_notebook_is_flagged():
    """Q-INV-D (детектор): ноутбук ядра (например, 03) в списке файлов задачи должен быть помечен."""
    fake = {f"{C1}/03. Фиктивное занятие/lecture.ipynb"}
    assert _qind_bad(TASK_FILES | fake) == sorted(fake), "детектор Q-INV-D не сработал"


def test_inv_6_build_site_exit_zero():
    """INV-6: python site/build_site.py возвращает 0."""
    r = subprocess.run([sys.executable, "site/build_site.py"], cwd=ROOT, capture_output=True, text=True,
                       timeout=540)
    assert r.returncode == 0, f"build_site код {r.returncode}\nstderr:{r.stderr[-1500:]}"


# ---- сверх спеки (только информационно)
def test_info_beyond_spec_consistency_hints():
    """Сверх спеки (информационно, не падает): «консерватив» в другой ячейке 10 (OBF-описание) и
    «2.09» в 04 (спека: не встречается)."""
    notes = [f"10 {_label(c)}: «консерватив» вне PPoS (OBF-описание), спеке не противоречит"
             for c in _md_cells(_nb(REV, NB10)) if "консерватив" in _src(c)]
    notes += [f"04 {_label(c)}: «2.09» в markdown (спека: не встречается)"
              for c in _md_cells(_nb(REV, NB04)) if "2.09" in _src(c)]
    for n in notes:
        warnings.warn(n)
