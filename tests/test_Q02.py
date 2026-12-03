"""Тесты Q02: лекция 05 — MCSE для «леса на контроле» и коэффициент CUPED κ (specs/Q02.md, INV-1…INV-6;
общие инварианты Q1 Q-INV-A…D из IMPROVEMENT-BACKLOG.md, применимые к Q02).

Конвенции tests/README.md (регрессионные тесты задачи Qxx):
- объекты задачи — коммиты с темой, начинающейся с «Q02:»; BASE = родитель первого из них;
- REV = последний коммит «Q02:», меняющий *.ipynb; env Q02_REV переопределяет REV
  (Q02_REV=e314cd5^ — состояние до задачи; на нём INV-1, INV-2, INV-4 обязаны падать);
- тексты ноутбука, банка и ADR читаются с REV через git show, а не из рабочего дерева; сети нет;
- файлы задачи = объединение файлов коммитов «Q02:» против родителей; белый список — они;
- детекторы (`*_detector_*`) вычисляют предикаты на BASE/мутанте независимо от Q02_REV;
- INV-5 (slow): полное исполнение 05 через nbclient, MPLBACKEND=Agg, последовательно.
- Сверх спеки: информационные проверки выводят предупреждения (warnings), не падают.
"""
import ast
import copy
import difflib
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
C5 = f"{C1}/05. Методы ускорения AB тестов"
NB = f"{C5}/lecture.ipynb"
README5 = f"{C5}/README.md"
BANK = f"{C1}/bank/05-p3-trust-clusters.md"
ADR = "docs/decisions/0022-q02-cuped-kappa-mcse.md"
P3_DIR = f"{C1}/П3. Тестирование в оффлайн"
P7_DIR = f"{C1}/П7. Финальный кейс"
P3 = f"{P3_DIR}/practice.ipynb"
P7 = f"{P7_DIR}/practice.ipynb"
TASK = "Q02:"

KAPPA = "κ"  # κ (U+03BA)
THETA = "θ"  # θ (U+03B8)

NEW_ID = "q02-ml-mcse"
ML_ID = "9aaf00dc248c"
R2_ID = "1c0e85bfa1b6"
HEADER_ID = "31764c596b11"
R3_MD = ["543487322d1f", "da6da4371dc1", "44ae51ca7a8b", "87180cf6e401", "c312a7f75562",
         "a9037d2c619a", "507d947efa5a", "efdccde945d7", "b14-func-md", "b14-demo-md"]
R3_CODE = ["d9e3bedaffed", "885ff11f31ac", "dced6d5acd33"]
SET_OUT = {R2_ID, ML_ID, *R3_MD, *R3_CODE}  # «вне множества {R2, R3-таблица}» из спеки
B14_CODE = ["b14-func", "b14-demo", "b14-check", "b14-plot"]
DENG_CELL = "543487322d1f"
DENG_PARA = ("В статье Deng et al. и во многих разборах этот коэффициент обозначают $\\theta$. "
             "В курсе $\\theta$ — параметр эффекта, поэтому коэффициент CUPED здесь обозначен $\\kappa$.")
FOREST = "Predictive CUPED, лес на контроле"
ALLOWED_FILES = {NB, BANK, ADR, "IMPROVEMENT-BACKLOG.md", P3, P7}  # Ревизия 1: П3 и П7 входят в задачу
ALLOWED_PREFIXES = ("specs/", "reports/", "docs/", "tests/")


# ---------------------------------------------------------------- git
def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", check=True).stdout


def _bytes(rev, rel):
    r = subprocess.run(["git", "show", f"{rev}:{rel}"], cwd=ROOT, capture_output=True)
    assert r.returncode == 0, f"файла {rel} нет на ревизии {rev}: {r.stderr.decode('utf-8', 'replace').strip()}"
    return r.stdout


def _text(rev, rel):
    return _bytes(rev, rel).decode("utf-8")


def _files_of(commit):
    return {f for f in _git("show", "--name-only", "--format=", commit).splitlines() if f}


def _task_commits():
    rows = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H\t%s").splitlines()]
    return [h for h, s in rows if s.startswith(TASK)]


COMMITS = _task_commits()
assert COMMITS, "нет коммитов с темой «Q02:»"
NB_COMMITS = [h for h in COMMITS if any(f.endswith(".ipynb") for f in _files_of(h))]
assert NB_COMMITS, "нет коммитов «Q02:», меняющих *.ipynb"
BASE = f"{COMMITS[0]}^"
REV = os.environ.get("Q02_REV") or NB_COMMITS[-1]
TASK_FILES = set().union(*(_files_of(h) for h in COMMITS))


# ---------------------------------------------------------------- ноутбук
def _nb(rev):
    return json.loads(_text(rev, NB))


def _nb_at(rev, rel):
    return json.loads(_text(rev, rel))


def _cid(cell):
    return cell.get("metadata", {}).get("id")


def _src(cell):
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def _join(t):
    return "".join(t) if isinstance(t, list) else (t or "")


def _stream(cell):
    """Сумма stream-выводов (stdout/stderr) ячейки."""
    return "".join(_join(o.get("text", "")) for o in cell.get("outputs", []) if o.get("output_type") == "stream")


def _all_output_text(cell):
    """Текстовые выводы: stream и text/plain у execute_result/display_data (image/png не текст)."""
    parts = []
    for o in cell.get("outputs", []):
        if o.get("output_type") == "stream":
            parts.append(_join(o.get("text", "")))
        elif o.get("output_type") in ("execute_result", "display_data"):
            parts.append(_join(o.get("data", {}).get("text/plain", "")))
    return "\n".join(parts)


def _ids(nb):
    return [_cid(c) for c in nb["cells"]]


def _by_id(nb, cid):
    found = [c for c in nb["cells"] if _cid(c) == cid]
    assert len(found) == 1, f"ячеек с id «{cid}»: {len(found)}, ожидалась 1"
    return found[0]


def _dump(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False)


# ---------------------------------------------------------------- INV-1: ячейка q02-ml-mcse и её числа
MCSE_RE = re.compile(r"MCSE (\d\.\d{3})")
ZFPR_RE = re.compile(r"зазор до 0\.05: (-?\d+\.\d) MCSE")
SESD_RE = re.compile(r"SE\(SD\) (\d\.\d{4})")
ZSD_RE = re.compile(r"зазор: (-?\d+\.\d) SE\(SD\)")
FPR_RE = re.compile(r"Ошибка I рода (\d\.\d{3})")
SD_RE = re.compile(r"SD оценки (\d\.\d{3}), средняя SE")
SE_RE = re.compile(r"средняя SE (\d\.\d{3}), SE\(SD\)")
R_RE = re.compile(r"симуляций: (\d+)")


def _ml_row(nb, name):
    """Строка «name» из сохранённого вывода 9aaf00dc248c: [ошибка I рода, мощность, оценка, SD, средняя SE]."""
    for ln in _stream(_by_id(nb, ML_ID)).splitlines():
        if ln.startswith(name):
            return [float(x) for x in ln[len(name):].split()]
    raise AssertionError(f"строки «{name}» нет в сохранённом выводе {ML_ID}")


def inv1_violations(nb):
    """Структура ячейки q02-ml-mcse и наличие регулярок в stream-выводе (INV-1, структурная часть)."""
    ids = _ids(nb)
    if ids.count(NEW_ID) != 1:
        return [f"ячеек с metadata.id «{NEW_ID}»: {ids.count(NEW_ID)}, ожидалась 1"]
    errs = []
    i = ids.index(NEW_ID)
    c = nb["cells"][i]
    if c.get("cell_type") != "code":
        errs.append(f"{NEW_ID}: cell_type = {c.get('cell_type')!r}, ожидался code")
    if ML_ID not in ids or R2_ID not in ids:
        return errs + [f"нет ячеек {ML_ID} или {R2_ID}"]
    if i != ids.index(ML_ID) + 1:
        errs.append(f"{NEW_ID} на индексе {i}, ожидался сразу после {ML_ID} (индекс {ids.index(ML_ID) + 1})")
    if ids.index(R2_ID) != i + 1:
        errs.append(f"{NEW_ID} должна стоять перед {R2_ID}")
    src = _src(c)
    for token in ("ml_table", "ML_CONFIG['n_simulations']", "ALPHA"):
        if token not in src:
            errs.append(f"в исходнике нет «{token}»")
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        return errs + [f"синтаксис исходника: {e}"]
    lits = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and type(n.value) in (int, float)}
    if lits - {1, 2}:
        errs.append(f"числовые литералы вне {{1, 2}}: {sorted(lits - {1, 2})}")
    st = _stream(c)
    for name, rx in (("MCSE", MCSE_RE), ("зазор до 0.05", ZFPR_RE), ("SE(SD)", SESD_RE), ("зазор SE(SD)", ZSD_RE)):
        if not rx.search(st):
            errs.append(f"в stream-выводе нет «{name}» по регулярке {rx.pattern!r}")
    return errs


def inv1_value_violations(nb):
    """Сверка чисел q02-ml-mcse с сохранённым выводом 9aaf00dc248c (INV-1, допуски спеки)."""
    c = _by_id(nb, NEW_ID)
    st = _stream(c)
    errs = []
    try:
        R = int(R_RE.search(st).group(1))
        fpr_q = float(FPR_RE.search(st).group(1))
        mcse_q = float(MCSE_RE.search(st).group(1))
        z1_q = float(ZFPR_RE.search(st).group(1))
        sd_q = float(SD_RE.search(st).group(1))
        se_q = float(SE_RE.search(st).group(1))
        sesd_q = float(SESD_RE.search(st).group(1))
        z2_q = float(ZSD_RE.search(st).group(1))
    except AttributeError:
        return [f"не разобран stream-вывод {NEW_ID}: {st!r}"]
    m = re.search(r'"n_simulations": (\d+)', _src(_by_id(nb, ML_ID)))
    if not m or int(m.group(1)) != R:
        errs.append(f"R в выводе ({R}) не равен n_simulations в {ML_ID} ({m and m.group(1)})")
    p, _power, _delta, sd, se = _ml_row(nb, FOREST)
    if abs(fpr_q - p) > 0.0005 or abs(sd_q - sd) > 0.0005 or abs(se_q - se) > 0.0005:
        errs.append(f"входы q02 (fpr {fpr_q}, SD {sd_q}, SE {se_q}) не совпадают с {ML_ID} ({p}, {sd}, {se})")
    mcse_t = math.sqrt(p * (1 - p) / R)
    z1_t = (p - 0.05) / mcse_t
    sesd_t = sd / math.sqrt(2 * (R - 1))
    z2_t = (sd - se) / sesd_t
    checks = [
        ("|MCSE − √(p(1−p)/R)| ≤ 0.001", abs(mcse_q - mcse_t) <= 0.001, (mcse_q, mcse_t)),
        ("|Z1 − (p−0.05)/MCSE| ≤ 0.15", abs(z1_q - z1_t) <= 0.15, (z1_q, z1_t)),
        ("|SE(SD) − SD/√(2(R−1))| ≤ 0.0002", abs(sesd_q - sesd_t) <= 0.0002, (sesd_q, sesd_t)),
        ("|Z2 − (SD−SE)/SE(SD)| ≤ 0.35", abs(z2_q - z2_t) <= 0.35, (z2_q, z2_t)),
        ("Z1 < 3", z1_q < 3, z1_q),
        ("Z2 < 3", z2_q < 3, z2_q),
    ]
    for name, ok, vals in checks:
        if not ok:
            errs.append(f"не выполнено: {name}; значения {vals}")
    return errs


# ---------------------------------------------------------------- INV-2: текст 1c0e85bfa1b6
R2_REQUIRED = ("в этом прогоне", "MCSE", "меньше трёх стандартных ошибок")
R2_FORBIDDEN = ("поэтому ошибка I рода завышена", "надёжнее смотреть", "±3.5", "завышения нет",
                "ошибка I рода корректна")
NUM_TOK = re.compile(r"(\d+(?:[.,]\d+)?)(%?)")


def _tok_value(raw, pct):
    v = float(raw.replace(",", "."))
    return v / 100 if pct else v


def inv2_violations(base_text, rev_text, q_stream):
    """Текст R2 на REV относительно BASE и stream-вывода q02-ml-mcse (INV-2)."""
    errs = []
    low = rev_text.lower()
    for s in R2_REQUIRED:
        if s.lower() not in low:
            errs.append(f"нет обязательной фразы «{s}»")
    for s in R2_FORBIDDEN:
        if s.lower() in low:
            errs.append(f"есть запрещённая фраза «{s}»")
    base_raw = {m.group(1) for m in NUM_TOK.finditer(base_text)}
    out_vals = [float(x.replace(",", ".")) for x in re.findall(r"\d+(?:[.,]\d+)?", q_stream)]
    new_tokens = [(m.group(1), m.group(2) == "%") for m in NUM_TOK.finditer(rev_text) if m.group(1) not in base_raw]
    for raw, pct in new_tokens:
        v = _tok_value(raw, pct)
        if not any(abs(v - o) <= 0.0005 for o in out_vals):
            errs.append(f"новое число «{raw}{'%' if pct else ''}» (= {v}) не совпадает ни с одним числом вывода")
    mM = re.search(r"MCSE ошибки I рода равна (\d\.\d{3})", rev_text)
    mZ1 = re.search(r"на (\d\.\d) MCSE", rev_text)
    mZ2 = re.search(r"равна (\d\.\d) своей стандартной ошибки", rev_text)
    qM, qZ1, qZ2 = MCSE_RE.search(q_stream), ZFPR_RE.search(q_stream), ZSD_RE.search(q_stream)
    if not (mM and mZ1 and mZ2 and qM and qZ1 and qZ2):
        errs.append("в тексте R2 не найдены MCSE / зазоры в ожидаемой форме")
    else:
        if mM.group(1) != qM.group(1):
            errs.append(f"MCSE в тексте {mM.group(1)} ≠ вывод {qM.group(1)}")
        if mZ1.group(1) != qZ1.group(1):
            errs.append(f"Z1 в тексте {mZ1.group(1)} ≠ вывод {qZ1.group(1)}")
        if mZ2.group(1) != qZ2.group(1):
            errs.append(f"Z2 в тексте {mZ2.group(1)} ≠ вывод {qZ2.group(1)}")
    return errs


# ---------------------------------------------------------------- INV-3: структура ячеек
def inv3_violations(base, rev):
    errs = []
    bids = _ids(base)
    rids = [i for i in _ids(rev) if i != NEW_ID]
    if _ids(rev).count(NEW_ID) > 1:
        errs.append(f"{NEW_ID} встречается больше одного раза")
    if rids != bids:
        errs.append("список id (без новой ячейки) отличается от BASE")
    bm = {_cid(c): c for c in base["cells"]}
    rm = {_cid(c): c for c in rev["cells"] if _cid(c) != NEW_ID}
    for cid in rids:
        if cid in SET_OUT:
            continue
        if cid not in bm or cid not in rm:
            errs.append(f"{cid}: нет в одной из версий")
            continue
        if _dump(bm[cid]) != _dump(rm[cid]):
            errs.append(f"{cid}: отличается от BASE, а не входит в {{R2, R3-таблица}}")
    if ML_ID in bm and ML_ID in rm:
        b9, r9 = bm[ML_ID], rm[ML_ID]
        if _dump(b9.get("outputs")) != _dump(r9.get("outputs")):
            errs.append(f"{ML_ID}: outputs отличаются от BASE")
        ops = [op for op in difflib.SequenceMatcher(None, _src(b9).split("\n"), _src(r9).split("\n"),
                                                    autojunk=False).get_opcodes() if op[0] != "equal"]
        if len(ops) != 1 or ops[0][0] != "replace" or ops[0][2] - ops[0][1] != 1 or ops[0][4] - ops[0][3] != 1:
            errs.append(f"{ML_ID}: source отличается не ровно одной строкой ({ops})")
        else:
            line = _src(r9).split("\n")[ops[0][3]]
            if "коэффициентом CUPED" not in line or '"""' not in line:
                errs.append(f"{ML_ID}: изменённая строка не докстринг с «коэффициентом CUPED»: {line!r}")
    for cid in B14_CODE:
        if cid in bm and cid in rm and _dump(bm[cid]) != _dump(rm[cid]):
            errs.append(f"{cid}: отличается от BASE (запрещено трогать)")
    return errs


# ---------------------------------------------------------------- INV-4: θ → κ
def theta_code_violations(nb):
    errs = []
    for c in nb["cells"]:
        if c.get("cell_type") != "code":
            continue
        if THETA in _src(c):
            errs.append(f"code {_cid(c)}: θ в source")
        if THETA in _all_output_text(c):
            errs.append(f"code {_cid(c)}: θ в текстовом выводе")
    return errs


def theta_md_paragraphs(nb):
    """Абзацы markdown-ячеек, где есть θ или \\theta (абзац = блок между пустыми строками)."""
    out = []
    for c in nb["cells"]:
        if c.get("cell_type") != "markdown":
            continue
        for p in _src(c).split("\n\n"):
            if THETA in p or "\\theta" in p:
                out.append((_cid(c), p))
    return out


def theta_md_violations(nb):
    """Все вхождения θ/\\theta в markdown 05 — в одном абзаце оговорки в 543487322d1f (решение формана)."""
    paras = theta_md_paragraphs(nb)
    if len(paras) != 1:
        return [f"абзацев с θ/\\theta в markdown: {len(paras)} ({[cid for cid, _ in paras]}), ожидался 1"]
    cid, p = paras[0]
    errs = []
    if cid != DENG_CELL:
        errs.append(f"абзац с θ в {cid}, ожидалась {DENG_CELL}")
    if p.strip() != DENG_PARA:
        errs.append(f"абзац оговорки не совпадает со спекой: {p.strip()!r}")
    parts = _src(_by_id(nb, DENG_CELL)).split("\n\n")
    if p.strip() in [x.strip() for x in parts]:
        k = [x.strip() for x in parts].index(p.strip())
        if not (k >= 1 and "$$" in parts[k - 1] and "Y_{cuped}" in parts[k - 1]):
            errs.append("абзац оговорки не стоит сразу после первой выносной формулы Y_{cuped}")
    return errs


def kappa_md_violations(nb):
    errs = []
    for cid in R3_MD:
        if "\\kappa" not in _src(_by_id(nb, cid)):
            errs.append(f"{cid}: нет \\kappa")
    for cid in ("b14-func-md", "b14-demo-md"):
        if "$k$" in _src(_by_id(nb, cid)):
            errs.append(f"{cid}: есть $k$")
    return errs


BANK_Q3_BEG, BANK_Q3_END = "## Вопрос 3", "## Вопрос 4"


def bank_q3_violations(text):
    if BANK_Q3_BEG not in text or BANK_Q3_END not in text:
        return ["нет блока «## Вопрос 3» или «## Вопрос 4»"]
    block = text[text.index(BANK_Q3_BEG):text.index(BANK_Q3_END)]
    errs = []
    if THETA in block:
        errs.append("в блоке «## Вопрос 3» банка есть θ")
    if KAPPA not in block:
        errs.append("в блоке «## Вопрос 3» банка нет κ")
    if "обозначение лекции 05" not in block:
        errs.append("в блоке «## Вопрос 3» банка нет «обозначение лекции 05»")
    return errs


def dced_rows(stream):
    rows = {}
    for ln in stream.splitlines():
        m = re.match(r"^(.*\S)\s+(\d\.\d{3})$", ln)
        if m:
            rows[m.group(1)] = float(m.group(2))
    return rows


OWN_KEY = f"Свой {KAPPA} в группе, X без центрирования"


def dced_qualitative_violations(stream):
    rows = dced_rows(stream)
    errs = []
    if len(rows) != 7:
        errs.append(f"строк таблицы {len(rows)}, ожидалось 7")
    if OWN_KEY not in rows:
        errs.append(f"нет строки «{OWN_KEY}»")
    elif rows[OWN_KEY] <= 0.5:
        errs.append(f"«{OWN_KEY}» = {rows.get(OWN_KEY)}, ожидалось > 0.5")
    for k, v in rows.items():
        if k != OWN_KEY and not (0.03 <= v <= 0.07):
            errs.append(f"«{k}» = {v} вне [0.03, 0.07]")
    return errs


# ---------------------------------------------------------------- INV-6: файлы, ADR, Q-INV-A
def whitelist_violations(files):
    bad = [f for f in files if f not in ALLOWED_FILES and not f.startswith(ALLOWED_PREFIXES)]
    if "tests/hours_canon.py" in files:
        bad.append("tests/hours_canon.py (запрещено менять)")
    bad += [f for f in files if f.endswith("README.md") and not f.startswith("tests/")]
    return bad


# ================================================================ Ревизия 1 (R1, R4): помощники
# Таблица R4 спеки (после разбора JSON): файл → id ячейки → поле → пары old→new.
# Для П3/П7 (nbformat 4.5) id — top-level, см. _cid2.
R4 = {
    P3: {
        "b18-did": {"source": [
            (r"как CUPED с $\theta = 1$ (раздел 3)", r"как CUPED с $\kappa = 1$ (раздел 3)")]},
        "cell-022": {"source": [
            (r"вычитаем $\theta \bar y_i^{\text{до}}$. При $\theta = 1$ это ровно DiD.",
             r"вычитаем $\kappa \bar y_i^{\text{до}}$. При $\kappa = 1$ это ровно DiD.")]},
    },
    P7: {
        "cell-039": {"source": [
            (r"$Y_{cuped} = Y - \theta (X - \bar X)$", r"$Y_{cuped} = Y - \kappa (X - \bar X)$"),
            (r"$\theta = \mathrm{cov}(Y, X) / \mathrm{var}(X)$", r"$\kappa = \mathrm{cov}(Y, X) / \mathrm{var}(X)$"),
            (r"Оценка $\theta$ и её применение", r"Оценка $\kappa$ и её применение")]},
        "cell-042": {
            "source": [
                ("₽, θ = {np.cov(", "₽, κ = {np.cov("),
                ('"снижение дисперсии с оптимальным θ равно ρ²"', '"снижение дисперсии с оптимальным κ равно ρ²"')],
            "stream": [("-63.1 ₽, θ = 0.237", "-63.1 ₽, κ = 0.237")],
        },
        "cell-043": {"source": [(r"CUPED с $\theta$ = 0.237", r"CUPED с $\kappa$ = 0.237")]},
    },
}
P7_CELL042_LAST = "разница групп по выручке до теста (B − A): -63.1 ₽, κ = 0.237"
EXP_CUPED_THETA = {("05", DENG_CELL), ("06", "b11-intro"), ("06", "b11-summary"), ("10", "b14-func")}
DETECT_P3_P7 = {("П3", "b18-did"), ("П3", "cell-022"), ("П7", "cell-039"), ("П7", "cell-042"), ("П7", "cell-043")}


def _cid2(cell):
    """Id ячейки: top-level id (nbformat 4.5), иначе metadata.id (как в спеке, «Id ячейки»)."""
    return cell.get("id", cell.get("metadata", {}).get("id"))


def _ids2(nb):
    return [_cid2(c) for c in nb["cells"]]


def _by_id2(nb, cid):
    found = [c for c in nb["cells"] if _cid2(c) == cid]
    assert len(found) == 1, f"ячеек с id «{cid}»: {len(found)}, ожидалась 1"
    return found[0]


def _apply_pairs(value, pairs):
    """Пары old→new к str или к list-of-str построчно (разбиение на строки как в BASE).
    Возвращает (новое значение, ошибки): каждая old встречается в объединённом тексте ровно один раз."""
    joined = _join(value)
    errs = [f"«{old[:50]}» встречается {joined.count(old)} раз, ожидался 1" for old, _ in pairs
            if joined.count(old) != 1]
    if isinstance(value, list):
        out = []
        for el in value:
            for old, new in pairs:
                el = el.replace(old, new)
            out.append(el)
    else:
        out = value
        for old, new in pairs:
            out = out.replace(old, new)
    return out, errs


def _expected_cell(base_cell, fields):
    """BASE-ячейка после применения пар R4 (поля source и/или stream-выводы)."""
    exp = copy.deepcopy(base_cell)
    errs = []
    if "source" in fields:
        exp["source"], e = _apply_pairs(base_cell.get("source", ""), fields["source"])
        errs += e
    if "stream" in fields:
        st_outs = [o for o in exp.get("outputs", []) if o.get("output_type") == "stream"]
        if len(st_outs) != 1:
            return exp, [f"stream-выводов {len(st_outs)}, ожидался 1"]
        st_outs[0]["text"], e = _apply_pairs(st_outs[0].get("text", ""), fields["stream"])
        errs += e
    return exp, errs


def r4_violations(base, rev, path):
    """INV-3 (ревизия 1): структура П3/П7 на REV относительно BASE; ячейки R4 = BASE после пар old→new."""
    errs = []
    if _ids2(base) != _ids2(rev):
        errs.append("список id отличается от BASE")
    for k in ("nbformat", "nbformat_minor"):
        if base.get(k) != rev.get(k):
            errs.append(f"{k}: {rev.get(k)} ≠ BASE {base.get(k)}")
    if _dump(base.get("metadata")) != _dump(rev.get("metadata")):
        errs.append("metadata ноутбука отличается от BASE")
    bm = {_cid2(c): c for c in base["cells"]}
    rm = {_cid2(c): c for c in rev["cells"]}
    for cid in _ids2(rev):
        if cid in R4[path]:
            continue
        if cid not in bm or _dump(bm[cid]) != _dump(rm[cid]):
            errs.append(f"{cid}: вне R4 отличается от BASE (побайтно по json sort_keys)")
    for cid, fields in R4[path].items():
        if cid not in bm or cid not in rm:
            errs.append(f"{cid}: нет в одной из версий")
            continue
        exp, e = _expected_cell(bm[cid], fields)
        errs += [f"{cid}: {x}" for x in e]
        if _dump(exp) != _dump(rm[cid]):
            errs.append(f"{cid}: не равна BASE после пар old→new (поля {sorted(fields)})")
    return errs


def numstat(rev_a, rev_b, path):
    for ln in _git("diff", "--numstat", rev_a, rev_b, "--", path).splitlines():
        a, d, f = ln.split("\t", 2)
        if f == path:
            return int(a), int(d)
    return None


def _corpus(rev, ext):
    """Файлы Курса I на ревизии (git ls-tree; рабочее дерево не читаем)."""
    return sorted(p for p in _git("ls-tree", "-r", "--name-only", rev, "--", C1).splitlines() if p.endswith(ext))


def _course_key(p):
    """«05», «06», «П3», … — префикс имени папки занятия; для bank и README — имя без расширения."""
    return p[len(C1) + 1:].split("/")[0].split(".")[0]


def cuped_theta_cells(rev):
    """INV-4 (расширение): ячейки *.ipynb Курса I, где текст (source + outputs) содержит cuped и θ/\\theta."""
    out = set()
    for p in _corpus(rev, ".ipynb"):
        for c in _nb_at(rev, p)["cells"]:
            T = _src(c) + json.dumps(c.get("outputs", []), ensure_ascii=False)
            if "cuped" in T.lower() and (THETA in T or "\\theta" in T):
                out.add((_course_key(p), _cid2(c)))
    return out


def _cell_at(rev, key, cid):
    hits = [c for p in _corpus(rev, ".ipynb") if _course_key(p) == key
            for c in _nb_at(rev, p)["cells"] if _cid2(c) == cid]
    assert len(hits) == 1, f"ячеек {key}/{cid}: {len(hits)}, ожидалась 1"
    return hits[0]


# ================================================================ Ревизия 2: INV-4 (единица — markdown-блок)
LIST_ITEM_SPLIT = re.compile(r"\n(?=[ \t]*(?:\d+\.|[*+-])[ \t])")
B11_ITEM2_OLD = "2. **CUPED** или другая ковариата до теста."
B11_ITEM2_NEW = r"2. **CUPED** с коэффициентом $\theta$."


def md_units(src):
    """Markdown-блоки ячейки: режем по пустым строкам, затем каждый блок по началам пунктов списка."""
    return [u for block in src.split("\n\n") for u in LIST_ITEM_SPLIT.split(block)]


def cuped_theta_unit_violations(src):
    """INV-4 (ревизия 2, а)+(б) для b11-intro / b11-summary: ни один блок не содержит cuped (без регистра) и
    θ/\\theta одновременно; каждый блок с θ/\\theta содержит подстроку «эффект»."""
    errs = []
    for u in md_units(src):
        has_theta = THETA in u or "\\theta" in u
        if "cuped" in u.lower() and has_theta:
            errs.append(f"блок с CUPED и θ: {u[:60]!r}")
        if has_theta and "эффект" not in u:
            errs.append(f"блок с θ без «эффект»: {u[:60]!r}")
    return errs


# ================================================================ тесты

# ---------------------------------------------------------------- INV-1
def test_inv_1_cell_exists_once_in_place_and_structure():
    """INV-1 (крит. 1): ячейка q02-ml-mcse одна, code, между 9aaf00dc248c и 1c0e85bfa1b6; литералы {1,2};
    stream-вывод совпадает с регулярками спеки (MCSE, зазор до 0.05, SE(SD), зазор SE(SD))."""
    errs = inv1_violations(_nb(REV))
    assert not errs, "\n".join(errs)


def test_inv_1_values_consistent_with_saved_ml_output():
    """INV-1 (крит. 1): значения q02-ml-mcse согласованы с сохранённым выводом 9aaf00dc248c;
    оба зазора < 3 (допуски спеки: MCSE 0.001, Z1 0.15, SE(SD) 0.0002, Z2 0.35)."""
    errs = inv1_value_violations(_nb(REV))
    assert not errs, "\n".join(errs)


def test_inv_1_detector_power_on_base():
    """INV-1 (детектор): на BASE (до задачи) ячейки q02-ml-mcse нет — структурная проверка обязана падать."""
    errs = inv1_violations(_nb(BASE))
    assert errs, "детектор не сработал на BASE"


def test_inv_1_saved_outputs_have_mcse_and_se_sd_labels():
    """INV-1 (сохранённый вывод, информативно в INV-5): в сохранённом выводе q02 есть «MCSE» и «SE(SD)»."""
    st = _stream(_by_id(_nb(REV), NEW_ID))
    assert "MCSE" in st and "SE(SD)" in st, f"в выводе нет меток: {st!r}"


# ---------------------------------------------------------------- INV-2
def test_inv_2_r2_text_required_and_forbidden_phrases():
    """INV-2 (крит. 2): в 1c0e85bfa1b6 есть «в этом прогоне», «MCSE», «меньше трёх стандартных ошибок»;
    нет «поэтому ошибка I рода завышена», «Надёжнее смотреть», «±3.5», «завышения нет», «ошибка I рода корректна»."""
    txt = _src(_by_id(_nb(REV), R2_ID))
    low = txt.lower()
    for s in R2_REQUIRED:
        assert s.lower() in low, f"нет фразы «{s}»"
    for s in R2_FORBIDDEN:
        assert s.lower() not in low, f"есть запрещённая фраза «{s}»"


def test_inv_2_new_numbers_match_q02_output_and_gaps_present():
    """INV-2 (Q-INV-C): новые числа R2 (N% как N/100) совпадают по значению с выводом q02-ml-mcse;
    в тексте есть MCSE и оба зазора из вывода (2.2 MCSE, 2.1 своей стандартной ошибки)."""
    nb_r, nb_b = _nb(REV), _nb(BASE)
    errs = inv2_violations(_src(_by_id(nb_b, R2_ID)), _src(_by_id(nb_r, R2_ID)),
                           _stream(_by_id(nb_r, NEW_ID)))
    assert not errs, "\n".join(errs)


def test_inv_2_detector_power_on_base():
    """INV-2 (детектор): на BASE текст 1c0e85bfa1b6 обязан не проходить проверку."""
    nb_b = _nb(BASE)
    errs = inv2_violations(_src(_by_id(nb_b, R2_ID)), _src(_by_id(nb_b, R2_ID)), "")
    assert errs, "детектор не сработал на BASE"


# ---------------------------------------------------------------- INV-3
def test_inv_3_ids_and_cells_outside_set_equal_base():
    """INV-3 (крит. 4): список id (без новой ячейки) равен BASE; ячейки вне {R2, R3-таблица} побайтно
    по json(sort_keys) равны BASE; b14-func/demo/check/plot равны BASE целиком; 9aaf00dc248c — outputs
    равны BASE и source отличается ровно одной строкой (докстринг)."""
    errs = inv3_violations(_nb(BASE), _nb(REV))
    assert not errs, "\n".join(errs)


def test_inv_3_detector_power_on_mutated_outside_cell():
    """INV-3 (детектор): мутация ячейки b14-demo (вне множества) обязана ловиться."""
    base, rev = _nb(BASE), copy.deepcopy(_nb(REV))
    c = _by_id(rev, "b14-demo")
    c["source"] = _src(c) + "\n# мутация"
    assert inv3_violations(base, rev), "детектор не сработал на мутации b14-demo"


# ---------------------------------------------------------------- INV-4
def test_inv_4_no_theta_in_code_source_and_text_outputs():
    """INV-4 (крит. 3): ни в source code-ячеек 05, ни в text/plain- и stream-выводах нет θ."""
    errs = theta_code_violations(_nb(REV))
    assert not errs, "\n".join(errs)


def test_inv_4_theta_in_markdown_only_in_one_disclaimer_paragraph():
    """INV-4 (крит. 3, решение формана): все вхождения θ/\\theta в markdown 05 лежат в одном абзаце
    оговорки в 543487322d1f (после выносной формулы Y_{cuped}); не «ровно одно вхождение»."""
    errs = theta_md_violations(_nb(REV))
    assert not errs, "\n".join(errs)


def test_inv_4_r3_markdown_cells_contain_kappa_and_no_dollar_k():
    """INV-4 (крит. 3): каждая md-ячейка R3 содержит \\kappa; в b14-func-md и b14-demo-md нет $k$."""
    errs = kappa_md_violations(_nb(REV))
    assert not errs, "\n".join(errs)


def test_inv_4_saved_dced_stream_has_kappa_label():
    """INV-4 (крит. 3): stream-вывод dced6d5acd33 содержит «Общий κ на тесте и контроле»."""
    st = _stream(_by_id(_nb(REV), "dced6d5acd33"))
    assert f"Общий {KAPPA} на тесте и контроле" in st, f"нет подписи: {st!r}"


def test_inv_4_bank_question3_has_kappa_and_no_theta():
    """INV-4 (крит. 3): в блоке «## Вопрос 3» банка нет θ, есть κ и «обозначение лекции 05»;
    вне блока банк побайтно равен BASE."""
    rev_t, base_t = _text(REV, BANK), _text(BASE, BANK)
    errs = bank_q3_violations(rev_t)
    assert not errs, "\n".join(errs)

    def outside(t):
        return t[:t.index(BANK_Q3_BEG)] + t[t.index(BANK_Q3_END):]
    assert outside(rev_t) == outside(base_t), "банк изменён вне блока «## Вопрос 3»"


def test_inv_4_detector_power_on_base():
    """INV-4 (детектор): на BASE θ в коде и в markdown обязан ловиться, банк Q3 — тоже."""
    nb_b = _nb(BASE)
    assert theta_code_violations(nb_b), "детектор не нашёл θ в коде BASE"
    assert theta_md_violations(nb_b), "детектор не нашёл θ в markdown BASE"
    assert bank_q3_violations(_text(BASE, BANK)), "детектор не нашёл θ в банке BASE"


# ---------------------------------------------------------------- INV-5 (исполняемость)
def test_inv_5_saved_dced_qualitative_rows():
    """INV-5 (качественно, сохранённый вывод): «Свой κ в группе, X без центрирования» > 0.5, остальные в [0.03, 0.07]."""
    errs = dced_qualitative_violations(_stream(_by_id(_nb(REV), "dced6d5acd33")))
    assert not errs, "\n".join(errs)


def _run_nb_slow(monkeypatch):
    """Полное исполнение 05 через nbclient. Парсинг — json; nbformat нужен только чтобы передать nbclient
    NotebookNode из разобранного json (как в tests/test_B14a.py)."""
    import nbformat
    from nbclient import NotebookClient
    monkeypatch.setenv("MPLBACKEND", "Agg")
    raw = _nb(REV)
    for c in raw["cells"]:
        c["source"] = _src(c)
    nb = nbformat.from_dict(raw)
    client = NotebookClient(nb, timeout=900, kernel_name="python3", allow_errors=False,
                            resources={"metadata": {"path": str(ROOT / C5)}})
    client.execute()  # CellExecutionError при ошибке ячейки
    return nb


@pytest.mark.slow
def test_inv_5_slow_full_execution_no_errors_and_q02_output(monkeypatch):
    """INV-5 (slow, крит. 5): копия 05 (REV) исполняется целиком (MPLBACKEND=Agg, timeout 900 с на ячейку)
    без error-выводов; вывод q02-ml-mcse содержит «MCSE» и «SE(SD)»; качественные условия dced6d5acd33."""
    fresh = _run_nb_slow(monkeypatch)
    errs = [_cid(c) for c in fresh["cells"] for o in c.get("outputs", []) if o.get("output_type") == "error"]
    assert not errs, f"error-выводы в ячейках: {errs}"
    st = _stream(_by_id(fresh, NEW_ID))
    assert "MCSE" in st and "SE(SD)" in st, f"в прогоне вывод q02 без меток: {st!r}"
    qerrs = dced_qualitative_violations(_stream(_by_id(fresh, "dced6d5acd33")))
    assert not qerrs, "\n".join(qerrs)
    # информационно (не падает): дрейф и связь с BASE
    saved_ml, fresh_ml = _stream(_by_id(_nb(REV), ML_ID)), _stream(_by_id(fresh, ML_ID))
    if saved_ml != fresh_ml:
        diff = [ln for ln in difflib.unified_diff(saved_ml.splitlines(), fresh_ml.splitlines(), lineterm="", n=0)]
        warnings.warn("INFO: stream 9aaf00dc248c в прогоне отличается от сохранённого (дрейф): " + " | ".join(diff))
    base_dced = _stream(_by_id(_nb(BASE), "dced6d5acd33")).replace("θ", KAPPA)
    if base_dced != _stream(_by_id(fresh, "dced6d5acd33")):
        warnings.warn("INFO: stream dced6d5acd33 в прогоне отличается от BASE не только θ→κ")


# ---------------------------------------------------------------- INV-6 (файлы, ADR, регрессия)
def test_inv_6_commit_files_within_whitelist():
    """INV-6 (Q-INV-B): файлы коммитов «Q02:» ⊆ {ноутбук 05, банк 05-p3, ADR 0022} ∪ учётные;
    tests/hours_canon.py и README занятий не меняются; diff BASE..REV совпадает с файлами коммитов."""
    bad = whitelist_violations(sorted(TASK_FILES))
    assert not bad, f"файлы вне белого списка: {bad}"
    diff_files = {f for f in _git("diff", "--name-only", BASE, REV).splitlines() if f}
    assert diff_files <= TASK_FILES, f"в diff BASE..REV есть файлы вне коммитов задачи: {diff_files - TASK_FILES}"


def test_inv_6_ipynb_changed_by_task_are_exactly_05_p3_p7():
    """INV-6 (Q-INV-D, ревизия 1): ноутбуки, которые меняют коммиты «Q02:», — ровно 05, П3, П7.
    Ядро 03/07/12/15 и П1, П2, П4 не затронуто; тест по ревизии 1 заменяет прежнее «только 05» (не ослаблен)."""
    changed = {f for f in TASK_FILES if f.endswith(".ipynb")}
    assert changed == {NB, P3, P7}, f"ipynb-файлы задачи: {sorted(changed)}, ожидались 05, П3, П7"


def test_inv_6_p3_code_cells_equal_base():
    """INV-6 (Q-INV-D, ревизия 1): code-ячейки П3 равны BASE (правки в П3 только markdown)."""
    bm = {_cid2(c): c for c in _nb_at(BASE, P3)["cells"]}
    bad = [_cid2(c) for c in _nb_at(REV, P3)["cells"]
           if c.get("cell_type") == "code" and _dump(c) != _dump(bm.get(_cid2(c)))]
    assert not bad, f"code-ячейки П3, отличные от BASE: {bad}"


def test_inv_6_adr_exists_and_has_required_terms():
    """INV-6 (крит. 5; ревизия 1): ADR 0022 содержит «κ», «θ», «параметр эффекта», «MCSE», «226», «П3», «П7»,
    «b18-did», «уведомл»."""
    txt = _text(REV, ADR)
    for term in (KAPPA, THETA, "параметр эффекта", "MCSE", "226", "П3", "П7", "b18-did", "уведомл"):
        assert term in txt, f"в ADR нет «{term}»"


def test_qinv_a_header_readme_and_hours_canon_unchanged():
    """Q-INV-A: шапка 05 (ячейка 31764c596b11), README 05 и tests/hours_canon.py байт-в-байт равны BASE;
    метаданные ноутбука равны BASE."""
    nb_b, nb_r = _nb(BASE), _nb(REV)
    assert _dump(_by_id(nb_b, HEADER_ID)) == _dump(_by_id(nb_r, HEADER_ID)), "шапка 05 изменена"
    assert _bytes(BASE, README5) == _bytes(REV, README5), "README 05 изменён"
    assert _bytes(BASE, "tests/hours_canon.py") == _bytes(REV, "tests/hours_canon.py"), "hours_canon изменён"
    assert _dump(nb_b.get("metadata")) == _dump(nb_r.get("metadata")), "метаданные ноутбука изменены"


def test_inv_6_build_site_exit_zero():
    """INV-6 (крит. 5): python site/build_site.py возвращает 0."""
    r = subprocess.run([sys.executable, str(ROOT / "site" / "build_site.py")], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, f"код {r.returncode}\n{r.stderr[-2000:]}"


# ---------------------------------------------------------------- Ревизия 1: INV-1 (R1)
def test_inv_1_metadata_id_and_no_top_level_id():
    """INV-1 (ревизия 1, R1): metadata.id = q02-ml-mcse ровно у одной ячейки; ни у одной ячейки 05 на REV нет
    top-level поля id (схема nbformat 4.0 его не допускает)."""
    nb = _nb(REV)
    errs = []
    top = [i for i, c in enumerate(nb["cells"]) if "id" in c]
    if top:
        errs.append(f"у ячеек 05 есть top-level id (индексы {top[:10]}), схема 4.0 его не допускает")
    n = sum(1 for c in nb["cells"] if _cid(c) == NEW_ID)
    if n != 1:
        errs.append(f"ячеек с metadata.id «{NEW_ID}»: {n}, ожидалась 1")
    assert not errs, "\n".join(errs)


# ---------------------------------------------------------------- Ревизия 1: INV-3 (П3/П7, R4)
@pytest.mark.parametrize("path", [P3, P7], ids=["P3", "P7"])
def test_inv_3_p3_p7_cells_equal_base_after_pairs(path):
    """INV-3 (ревизия 1): П3/П7 на REV: список id, nbformat, nbformat_minor, metadata — как в BASE; ячейки вне R4
    побайтно (json sort_keys) как в BASE; ячейки R4 = BASE после пар old→new (разбиение на строки как в BASE)."""
    errs = r4_violations(_nb_at(BASE, path), _nb_at(REV, path), path)
    assert not errs, "\n".join(errs)


def test_inv_3_p3_p7_numstat_base_to_rev():
    """INV-3 (ревизия 1): git diff --numstat BASE REV: П3 «2 2», П7 «5 5»."""
    got3, got7 = numstat(BASE, REV, P3), numstat(BASE, REV, P7)
    assert got3 == (2, 2), f"П3 numstat {got3}, ожидалось (2, 2)"
    assert got7 == (5, 5), f"П7 numstat {got7}, ожидалось (5, 5)"


@pytest.mark.parametrize("path", [P3, P7], ids=["P3", "P7"])
def test_inv_3_detector_p3_p7_r4_on_base(path):
    """INV-3 (детектор, ревизия 1): на BASE пары R4 не применены — проверка обязана падать."""
    errs = r4_violations(_nb_at(BASE, path), _nb_at(BASE, path), path)
    assert errs, f"детектор R4 не сработал на BASE ({path})"


# ---------------------------------------------------------------- Ревизия 1: INV-4 (корпус Курса I)
def test_inv_4_corpus_cuped_theta_cells_equal_expected_set():
    """INV-4 (ревизия 1): множество ячеек *.ipynb Курса I на REV, где есть cuped и θ/\\theta одновременно, равно
    {05 543487322d1f, 06 b11-intro, 06 b11-summary, 10 b14-func}. В П3 и П7 θ нет."""
    got = cuped_theta_cells(REV)
    assert got == EXP_CUPED_THETA, f"лишние: {sorted(got - EXP_CUPED_THETA)}; отсутствуют: {sorted(EXP_CUPED_THETA - got)}"


def test_inv_4_corpus_theta_is_effect_in_06_and_10():
    """INV-4 (ревизия 2): единица — markdown-блок (пустые строки, затем начала пунктов списка). В b11-intro и
    b11-summary (а) ни один блок не содержит одновременно cuped и θ/\\theta; (б) каждый блок с θ/\\theta
    содержит «эффект». В b14-func каждая строка с θ содержит «эффект» и не содержит cuped (без изменений)."""
    errs = []
    for key, cid in (("06", "b11-intro"), ("06", "b11-summary")):
        errs += [f"{key}/{cid}: {e}" for e in cuped_theta_unit_violations(_src(_cell_at(REV, key, cid)))]
    for line in _src(_cell_at(REV, "10", "b14-func")).split("\n"):
        if (THETA in line or "\\theta" in line) and ("эффект" not in line or "cuped" in line.lower()):
            errs.append(f"10/b14-func: строка с θ не про эффект или с cuped: {line[:60]!r}")
    assert not errs, "\n".join(errs)


def test_inv_4_detector_mutated_item2_summary_fails():
    """INV-4 (детектор, ревизия 2): в копии b11-summary (BASE, только в памяти) пункт 2 заменён на
    «2. **CUPED** с коэффициентом $\\theta$.» — проверка блоков обязана упасть. Исходная копия проходит."""
    src = _src(_cell_at(BASE, "06", "b11-summary"))
    assert src.count(B11_ITEM2_OLD) == 1, f"пункт 2 в BASE встречается {src.count(B11_ITEM2_OLD)} раз, ожидался 1"
    assert not cuped_theta_unit_violations(src), "исходная b11-summary на BASE уже не проходит проверку"
    mutated = src.replace(B11_ITEM2_OLD, B11_ITEM2_NEW)
    assert cuped_theta_unit_violations(mutated), "детектор не сработал на мутации пункта 2 b11-summary"


def test_inv_4_corpus_md_paragraphs_with_cuped_have_no_theta():
    """INV-4 (ревизия 1): во всех *.md Курса I ни один абзац, где есть cuped, не содержит θ/\\theta."""
    errs = []
    for p in _corpus(REV, ".md"):
        for para in _text(REV, p).split("\n\n"):
            if "cuped" in para.lower() and (THETA in para or "\\theta" in para):
                errs.append(f"{p}: {para[:60]!r}")
    assert not errs, "\n".join(errs)


def test_inv_4_p3_p7_no_theta_and_r4_cells_have_kappa():
    """INV-4 (ревизия 1): в П3 и П7 нет θ и \\theta ни в source, ни в выводах; ячейки R4 содержат κ или \\kappa."""
    errs = []
    for p in (P3, P7):
        nb = _nb_at(REV, p)
        for c in nb["cells"]:
            T = _src(c) + json.dumps(c.get("outputs", []), ensure_ascii=False)
            if THETA in T or "\\theta" in T:
                errs.append(f"{_course_key(p)}: θ/\\theta в ячейке {_cid2(c)}")
        for cid, fields in R4[p].items():
            c = _by_id2(nb, cid)
            if "source" in fields and KAPPA not in _src(c) and "\\kappa" not in _src(c):
                errs.append(f"{_course_key(p)}/{cid}: нет κ/\\kappa в source")
            if "stream" in fields and KAPPA not in _stream(c):
                errs.append(f"{_course_key(p)}/{cid}: нет κ в stream-выводе")
    assert not errs, "\n".join(errs)


def test_inv_4_corpus_detector_on_base():
    """INV-4 (детектор, ревизия 1): на BASE множество cuped+θ включает П3 b18-did, cell-022, П7 cell-039,
    cell-042, cell-043; банк и 05 на BASE тоже ловятся прежними проверками."""
    got = cuped_theta_cells(BASE)
    assert DETECT_P3_P7 <= got, f"детектор не нашёл на BASE: {sorted(DETECT_P3_P7 - got)}"


# ---------------------------------------------------------------- Ревизия 1: INV-5 (П7 prefix, slow)
@pytest.mark.slow
def test_inv_5_slow_p7_prefix_to_cell_042_last_line(tmp_path, monkeypatch):
    """INV-5 (ревизия 1, slow): префикс П7 (ячейки 0…cell-042) исполняется nbclient-ом (MPLBACKEND=Agg, cwd —
    копия папки П7 с data/) без error-выводов; последняя строка stream-вывода cell-042 в прогоне совпадает
    с сохранённой на REV и равна «разница групп по выручке до теста (B − A): -63.1 ₽, κ = 0.237»."""
    import nbformat
    import shutil
    from nbclient import NotebookClient
    src = ROOT / P7_DIR
    assert list((src / "data").glob("*.csv")), "в П7/data нет *.csv — стоп (спека: в сеть не ходить)"
    work = tmp_path / "p7"
    shutil.copytree(src, work)
    raw = _nb_at(REV, P7)
    raw["cells"] = raw["cells"][:_ids2(raw).index("cell-042") + 1]
    for c in raw["cells"]:
        c["source"] = _src(c)
    monkeypatch.setenv("MPLBACKEND", "Agg")
    nb = nbformat.from_dict(raw)
    client = NotebookClient(nb, timeout=900, kernel_name="python3", allow_errors=False,
                            resources={"metadata": {"path": str(work)}})
    client.execute()  # CellExecutionError при ошибке ячейки
    errs = [_cid2(c) for c in nb["cells"] for o in c.get("outputs", []) if o.get("output_type") == "error"]
    assert not errs, f"error-выводы в ячейках: {errs}"
    fresh = _stream(_by_id2(nb, "cell-042"))
    saved = _stream(_by_id2(_nb_at(REV, P7), "cell-042"))
    last = lambda s: s.rstrip("\n").splitlines()[-1]
    assert last(fresh) == last(saved), f"последняя строка в прогоне {last(fresh)!r} ≠ сохранённой {last(saved)!r}"
    assert last(saved) == P7_CELL042_LAST, f"сохранённая строка {last(saved)!r} ≠ спеки {P7_CELL042_LAST!r}"
    # информационно: полный текст cell-042 относительно BASE с заменой θ = 0.237 → κ = 0.237
    base_txt = _stream(_by_id2(_nb_at(BASE, P7), "cell-042")).replace("θ = 0.237", "κ = 0.237")
    if base_txt != fresh:
        warnings.warn("INFO: stream cell-042 в прогоне отличается от BASE с заменой θ = 0.237 → κ = 0.237")
