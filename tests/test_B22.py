"""Тесты B22: единый порог SRM 0.001 по курсу I (specs/B22.md, ревизия 2: INV-1…INV-7).

Конвенции tests/README.md (регрессионные тесты задачи Bxx):
- объекты задачи — коммиты с темой «B22:»; BASE = родитель первого из них (5f5f119^ = a8cd78b);
- REV = последний коммит «B22:», меняющий *.ipynb (5f5f119); env B22_REV переопределяет REV
  (B22_REV=5f5f119^ — состояние до задачи; INV-1…INV-4 на нём обязаны падать);
- файлы читаются через git show REV:…, ноутбуки — через json; рабочее дерево не читается и не меняется;
- детекторы (test_inv_N_detector_…) проверяют на BASE (фиксированном), что проверка находит нарушение;
- INV-6 (исполнение и время) — slow: ноутбук из cell-002 + cell-056 собирается во временной папке pytest;
- test_info_… — сверх спеки, в вердикт INV не входят (печатаются в лог).
"""
import ast
import copy
import functools
import importlib.util
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
C1 = "1. Дизайн и анализ экспериментов"
L02 = f"{C1}/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb"
P2 = f"{C1}/П2. Тестирование новой страницы чекаута. AB тест на z тесте/practice.ipynb"
L17DIR = f"{C1}/17. AB тесты в компаниях"
L17 = f"{L17DIR}/lecture.ipynb"
RB = f"{L17DIR}/playbook/srm-runbook.md"
TPL = f"{L17DIR}/playbook/design-doc-template.md"
P7GEN = f"{C1}/П7. Финальный кейс/data/generate_data.py"
TASK = "B22:"
TOK = r"(?<![\d.])0\.0005(?!\d)"  # 0.0005 с границами: 0.00054 и 0.00050 не считаются
TOK_RE = re.compile(TOK)
MICRO = "Microsoft"
THR_PREFIX = "Вероятность заметить потерю 0.3% группы на 1 млн:"


# ---------------------------------------------------------------- git и объекты задачи
def _git_bytes(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=str(ROOT), capture_output=True,
                          stdin=subprocess.DEVNULL, check=True).stdout


def _git(*args):
    return _git_bytes(*args).decode("utf-8")


def _files_of(commit):
    out = _git_bytes("diff-tree", "--no-commit-id", "--name-only", "-r", "-z", commit).decode("utf-8")
    return [f for f in out.split("\0") if f]


_LOG = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H%x09%s").splitlines() if "\t" in ln]
TASK_COMMITS = [h for h, subj in _LOG if subj.startswith(TASK)]
NB_COMMITS = [c for c in TASK_COMMITS if any(f.endswith(".ipynb") for f in _files_of(c))]
assert TASK_COMMITS and NB_COMMITS, "нет коммитов «B22:» с *.ipynb"
BASE = _git("rev-parse", TASK_COMMITS[0] + "^").strip()
REV = _git("rev-parse", os.environ.get("B22_REV") or NB_COMMITS[-1]).strip()
CHANGED = sorted({f for c in TASK_COMMITS for f in _files_of(c)})
# Коммит задачи с ipynb: INV-5 проверяет то, что сделал коммит B22, а не диапазон до HEAD
# (правки других задач между ними не должны валить INV-5).
COMMIT_NB = NB_COMMITS[-1]


def _blob(rev, path):
    return _git_bytes("show", f"{rev}:{path}").decode("utf-8")


def _nb(rev, path):
    return json.loads(_blob(rev, path))


def _cid(c):
    return c.get("id") or c.get("metadata", {}).get("id")


def _text(v):
    return "".join(v) if isinstance(v, list) else (v or "")


def _src(c):
    return _text(c.get("source", ""))


def _cell(nb, cid):
    found = [c for c in nb["cells"] if _cid(c) == cid]
    assert len(found) == 1, f"ячейка {cid}: найдено {len(found)}"
    return found[0]


def _stream(cell):
    return "".join(_text(o.get("text", "")) for o in cell.get("outputs", []) if o.get("output_type") == "stream")


def _plain(cell):
    return "".join(_text(o["data"]["text/plain"]) for o in cell.get("outputs", [])
                   if o.get("output_type") == "execute_result")


def _units(rev):
    """(path, unit_id, kind, text): kind 'code' — код-ячейка и *.py; 'md' — markdown-ячейка и *.md."""
    names = _git_bytes("ls-tree", "-r", "--name-only", "-z", rev, "--", C1).decode("utf-8").split("\0")
    out = []
    for path in sorted(n for n in names if n):
        if path.endswith(".ipynb"):
            for i, c in enumerate(_nb(rev, path)["cells"]):
                if c.get("cell_type") in ("code", "markdown"):
                    kind = "code" if c["cell_type"] == "code" else "md"
                    out.append((path, _cid(c) or f"#{i}", kind, _src(c)))
        elif path.endswith(".py"):
            out.append((path, path, "code", _blob(rev, path)))
        elif path.endswith(".md"):
            out.append((path, path, "md", _blob(rev, path)))
    return out


# ---------------------------------------------------------------- INV-1: пороги SRM
SRM_NUM = re.compile(r"(?i)\bsrm\w*\s*[<>]=?\s*([0-9][0-9.e-]*)")
CHI_ISF = re.compile(r"chi2\.isf\(\s*([0-9.e-]+)")
SRM_WORD = re.compile(r"(?i)srm")
CODE_TOK = [
    re.compile(r"(?:isf|ppf)\(\s*" + TOK),
    re.compile(r"[<>]=?\s*" + TOK),
    re.compile(r"(?i)(?:alpha|threshold|порог)\w*\s*=\s*" + TOK),
]
TXT_SRM = re.compile(r"(?i)srm|sample ratio")
TXT_POROG = re.compile(r"(?i)порог")


def _is_0_001(raw):
    try:
        return float(raw.rstrip(".")) == 0.001  # «0.001.» в конце предложения — то же число
    except ValueError:
        return False


def _paras(path, kind, text):
    if kind == "code" or path.endswith(".md"):
        return text.splitlines()  # *.md — строка файла
    return re.split(r"\n\s*\n", text)  # markdown-ячейка — абзац


def _is_thr_text(p):
    if not TOK_RE.search(p):
        return False
    if TXT_SRM.search(p):
        return True
    return any(TXT_POROG.search(p[max(0, m.start() - 60):m.start()]) for m in TOK_RE.finditer(p))


@functools.lru_cache(maxsize=None)
def _inv1_scan(rev):
    """Возвращает (нарушения, абзацы-пороги, исключения (а), игнорируемые вхождения TOK)."""
    viol, thr, exc, ignored = [], [], [], []
    for path, uid, kind, text in _units(rev):
        # (а) правило решения SRM: число в сравнении/isf должно быть 0.001
        for pat in ([SRM_NUM] + ([CHI_ISF] if SRM_WORD.search(text) else [])):
            for m in pat.finditer(text):
                raw = m.group(1)
                if path == P7GEN and raw.rstrip(".") == "0.05" and "srm_itt > 0.05" in text:
                    exc.append((path, m.group(0)))
                    continue
                if not _is_0_001(raw):
                    viol.append(("а", path, uid, m.group(0)))
        # (б-код): строки кода с порогом 0.0005
        if kind == "code":
            for line in text.splitlines():
                if TOK_RE.search(line):
                    if any(p.search(line) for p in CODE_TOK):
                        viol.append(("б-код", path, uid, line.strip()))
                    else:
                        ignored.append((path, uid, "код", line.strip()[:110]))
        # (б-текст): абзацы-пороги 0.0005 обязаны называть Microsoft как пример
        if kind == "md":
            for p in _paras(path, kind, text):
                if not TOK_RE.search(p):
                    continue
                if _is_thr_text(p):
                    thr.append((path, uid, p[:110]))
                    if MICRO not in p:
                        viol.append(("б-текст", path, uid, p[:110]))
                else:
                    ignored.append((path, uid, "текст", p.strip()[:110]))
    return viol, thr, exc, ignored


def _print_scan(rev):
    viol, thr, exc, ignored = _inv1_scan(rev)
    print(f"\nREV={rev[:7]} исключения (а): {exc}")
    print(f"абзацы/строки-пороги 0.0005 (б-текст), с Microsoft: {len(thr)}")
    for t in thr:
        print("  THR", t)
    print(f"игнорируемые вхождения 0.0005 (не порог SRM), {len(ignored)} шт.:")
    for t in ignored:
        print("  IGN", t)


def test_inv_1_a_srm_thresholds_are_0_001_on_rev():
    """INV-1(а): все пороги SRM в сравнениях и isf() по корпусу на REV равны 0.001; единственное
    исключение — srm_itt > 0.05 в П7/data/generate_data.py (страховка «SRM явно нет» для ITT)."""
    _print_scan(REV)
    viol, _, exc, _ = _inv1_scan(REV)
    a = [v for v in viol if v[0] == "а"]
    assert not a, f"пороги SRM не равны 0.001: {a}"
    assert [e[0] for e in exc] == [P7GEN], f"исключения (а) должны быть ровно одно (П7 generate_data): {exc}"


def test_inv_1_b_code_no_0_0005_threshold_on_rev():
    """INV-1(б-код): ни одна строка кода (код-ячейки и *.py) на REV не задаёт порог SRM 0.0005
    (isf/ppf, сравнение, присваивание alpha/threshold/порог). Перечисления и losses не подпадают."""
    viol, _, _, _ = _inv1_scan(REV)
    code = [v for v in viol if v[0] == "б-код"]
    assert not code, f"строки кода с порогом 0.0005: {code}"


def test_inv_1_b_text_0_0005_only_as_microsoft_example_on_rev():
    """INV-1(б-текст): абзацы с порогом 0.0005 на REV содержат Microsoft; их ровно два —
    последний абзац cell-057 (L17) и строка RB «Порог: …» (спека, INV-1)."""
    viol, thr, _, _ = _inv1_scan(REV)
    txt = [v for v in viol if v[0] == "б-текст"]
    assert not txt, f"абзацы с порогом 0.0005 без Microsoft: {txt}"
    assert len(thr) == 2, f"абзацев-порогов с 0.0005 должно быть 2, найдено {len(thr)}: {thr}"
    assert sorted((p, u) for p, u, _ in thr) == sorted([(L17, "cell-057"), (RB, RB)]), thr


def test_inv_1_detector_on_base_finds_0_0005_threshold():
    """INV-1 детектор: на BASE (5f5f119^) правила (а) и (б-код) находят cell-056 (isf(0.0005, 1) и
    'Порог p < 0.0005: …'); без этого детектора тест на REV ничего не доказывает."""
    viol, _, _, _ = _inv1_scan(BASE)
    kinds = {(v[0], v[1], v[2]) for v in viol}
    assert ("б-код", L17, "cell-056") in kinds, f"BASE: б-код не нашёл cell-056: {sorted(kinds)}"
    assert ("а", L17, "cell-056") in kinds, f"BASE: (а) не нашёл chi2.isf(0.0005) в cell-056: {sorted(kinds)}"


# ---------------------------------------------------------------- INV-2: runbook
def _inv2_viol(rev):
    text = _blob(rev, RB)
    lines = text.splitlines()
    v = []
    thr = [ln for ln in lines if ln.startswith("Порог:")]
    if len(thr) != 1:
        v.append(f"строк, начинающихся с «Порог:», {len(thr)}")
    else:
        if "0.001" not in thr[0]:
            v.append("в строке «Порог:» нет 0.001")
        if "единый" not in thr[0]:
            v.append("в строке «Порог:» нет «единый»")
    for bad in ("не выбран", "Известное расхождение"):
        if bad in text:
            v.append(f"найдено «{bad}»")
    n = text.count("0.0005")
    if n != 1:
        v.append(f"0.0005 встречается {n} раз (ожидается 1)")
    else:
        line = next(ln for ln in lines if "0.0005" in ln)
        if MICRO not in line:
            v.append("строка с 0.0005 не содержит Microsoft")
    return v


def test_inv_2_runbook_names_single_course_threshold_on_rev():
    """INV-2 (крит. 2): runbook на REV называет порог курса 0.001 единым; «не выбран» и «Известное
    расхождение» отсутствуют; 0.0005 — ровно одно вхождение, в строке с Microsoft."""
    v = _inv2_viol(REV)
    assert not v, v


def test_inv_2_detector_base_has_not_chosen_threshold():
    """INV-2 детектор: на BASE падает (фраза «не выбран», строки «Порог:» нет)."""
    v = _inv2_viol(BASE)
    assert v, "на BASE проверка должна падать"
    assert any("не выбран" in x for x in v), v


# ---------------------------------------------------------------- INV-3: ссылки на runbook
def _url17(rev):
    line3 = _blob(rev, RB).splitlines()[2]  # строка 3: «Плейбук к занятию [17](…)»
    found = re.findall(r"\[17\]\(([^)]+)\)", line3)
    assert found, "в строке 3 RB нет ссылки [17](…)"
    return found[0]


def _inv3_viol(rev):
    url = _url17(rev)
    v = []
    # L02, ячейка «Проверка повторяется каждый день» (id oXITCJx9DuiD)
    s = _src(_cell(_nb(rev, L02), "oXITCJx9DuiD"))
    if "0.001" not in s or "`playbook/srm-runbook.md`" not in s or f"]({url})" not in s:
        v.append("L02 oXITCJx9DuiD: нет 0.001 / `playbook/srm-runbook.md` / ](URL17)")
    if "как правило p-value" in s:
        v.append("L02 oXITCJx9DuiD: осталась формулировка «как правило p-value»")
    # P2, ячейка 46d030c9 (ядро П2 — только текст)
    s = _src(_cell(_nb(rev, P2), "46d030c9"))
    if "0.001" not in s or "`playbook/srm-runbook.md`" not in s or f"]({url})" not in s:
        v.append("P2 46d030c9: нет 0.001 / `playbook/srm-runbook.md` / ](URL17)")
    if "например $0.001$" in s:
        v.append("P2 46d030c9: осталась формулировка «например $0.001$»")
    # L17, ячейка cell-057
    s = _src(_cell(_nb(rev, L17), "cell-057"))
    if "](playbook/srm-runbook.md)" not in s or "0.001" not in s:
        v.append("L17 cell-057: нет ](playbook/srm-runbook.md) или 0.001")
    # TPL, строка, начинающаяся с «**Заполнить:** SRM»
    tpl = [ln for ln in _blob(rev, TPL).splitlines() if ln.startswith("**Заполнить:** SRM")]
    if len(tpl) != 1:
        v.append(f"TPL: строк «**Заполнить:** SRM» {len(tpl)}")
    elif "0.001" not in tpl[0] or "](srm-runbook.md)" not in tpl[0]:
        v.append("TPL: строка «**Заполнить:** SRM» без 0.001 или ](srm-runbook.md)")
    return v


def test_inv_3_pointers_to_runbook_and_threshold_on_rev():
    """INV-3 (крит. 3): L02, P2, L17 cell-057 и TPL ссылаются на runbook и называют 0.001;
    старые формулировки «как правило p-value» и «например $0.001$» удалены."""
    v = _inv3_viol(REV)
    assert not v, v


def test_inv_3_detector_base_has_old_wording():
    """INV-3 детектор: на BASE падает (старые формулировки, нет ссылок на runbook)."""
    v = _inv3_viol(BASE)
    assert v, "на BASE проверка должна падать"


# ---------------------------------------------------------------- INV-4: перевыполнение cell-056
def _expected_power():
    from scipy import stats  # scipy из .venv-tests
    thr = stats.chi2.isf(0.001, 1)
    return float(stats.ncx2.sf(thr, 1, 1e6 * 0.003 ** 2 / 4))


def _inv4_viol(rev):
    v = []
    nb = _nb(rev, L17)
    base_nb = _nb(BASE, L17)
    c56, c57 = _cell(nb, "cell-056"), _cell(nb, "cell-057")
    s56, s57 = _src(c56), _src(c57)
    # stream: ровно одна строка с мощностью, X = напечатанное значение
    lines = [ln for ln in _stream(c56).splitlines() if ln.startswith(THR_PREFIX)]
    if len(lines) != 1:
        v.append(f"строк «{THR_PREFIX} X» в stream: {len(lines)} (ожидается 1)")
        x = None
    else:
        m = re.fullmatch(re.escape(THR_PREFIX) + r" ([0-9]+(?:\.[0-9]+)?)", lines[0])
        x = float(m.group(1)) if m else None
        if x is None:
            v.append(f"не разобрано значение X: {lines[0]!r}")
    if x is not None:
        exp = _expected_power()
        if abs(x - exp) > 0.0005:
            v.append(f"|X - ncx2.sf| = {abs(x - exp):.5f} > 0.0005 (X={x}, ожидание {exp:.5f})")
        if f"{x * 100:.1f}%" not in s57:
            v.append(f"cell-057 не содержит {x * 100:.1f}% (из вывода cell-056)")
    if "2.4%" in s57:
        v.append("cell-057 содержит 2.4%")
    # source: порог и заголовок; losses не меняется
    if "isf(0.0005" in s56 or "p < 0.0005" in s56:
        v.append("cell-056 source: остался порог 0.0005 (isf(0.0005 или p < 0.0005)")
    for need in ("stats.chi2.isf(0.001, 1)", "'Порог p < 0.001: мощность проверки сплита'",
                 "losses = np.array([0.0005, 0.001, 0.002, 0.005, 0.01])"):
        if need not in s56:
            v.append(f"cell-056 source: нет «{need}»")
    base_c56 = _cell(base_nb, "cell-056")
    base_losses = [ln for ln in _src(base_c56).splitlines() if ln.startswith("losses = ")]
    if not base_losses or base_losses[0] not in s56.splitlines():
        v.append("losses в cell-056 изменена относительно BASE")
    # outputs: execute_result как у BASE, ровно один PNG, execution_count 30
    base_ex = [o for o in base_c56.get("outputs", []) if o.get("output_type") == "execute_result"]
    rev_ex = [o for o in c56.get("outputs", []) if o.get("output_type") == "execute_result"]
    if len(rev_ex) != 1 or len(base_ex) != 1:
        v.append(f"execute_result: REV {len(rev_ex)}, BASE {len(base_ex)} (ожидается 1)")
    else:
        for k in ("text/plain", "text/html"):
            if rev_ex[0]["data"].get(k) != base_ex[0]["data"].get(k):
                v.append(f"execute_result[{k}] отличается от BASE")
        if rev_ex[0].get("execution_count") != 30:
            v.append("execute_result.execution_count != 30")
    png = sum(1 for o in c56.get("outputs", [])
              if o.get("output_type") == "display_data" and "image/png" in o.get("data", {}))
    if png != 1:
        v.append(f"display_data с image/png: {png} (ожидается 1)")
    if c56.get("execution_count") != 30:
        v.append("cell-056 execution_count != 30")
    return v


def test_inv_4_cell056_power_matches_formula_on_rev():
    """INV-4 (крит. 4): X в stream cell-056 на REV совпадает с ncx2.sf(chi2.isf(0.001,1),1,1e6·0.003²/4)
    с допуском 0.0005; cell-057 печатает X·100 с одним знаком; вывод перевыполнен (execution_count 30)."""
    v = _inv4_viol(REV)
    assert not v, v


def test_inv_4_detector_base_power_0_024_fails():
    """INV-4 детектор: на BASE X = 0.024 (порог 0.0005), проверка падает."""
    v = _inv4_viol(BASE)
    assert v, "на BASE проверка должна падать"
    assert any("ncx2.sf" in x for x in v), v


# ---------------------------------------------------------------- INV-5: границы коммита и правок
# Ревизия 2 спеки: tests/test_B07c.py — только правка R7 (проверяется INV-7(в) по коммиту «B22:»).
# Решение формана: specs/B22.md разрешён в коммитах задачи — спека с ревизией коммитится вместе с кодом
# (прецедент Q13).
WHITE_EXACT = {L02, P2, L17, RB, TPL, "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md",
               "tests/test_B22.py", "tests/README.md", "tests/test_B07c.py", "specs/B22.md"}
WHITE_RE = [re.compile(r"docs/decisions/\d{4}-b22-srm-threshold\.md"), re.compile(r"reports/[^/]*B22[^/]*")]


def _whitelist_violations(files):
    return [f for f in files if f not in WHITE_EXACT and not any(r.fullmatch(f) for r in WHITE_RE)]


R1_NEW = (re.escape("во всём курсе SRM проверяем с порогом p-value < 0.001. Что делать, если SRM сработал, — "
                    "в runbook занятия [17](") + r"[^)]+" + re.escape("), позже в курсе (файл `playbook/srm-runbook.md`)."))
R1_OLD = "как правило p-value < 0.001."
R2_NEW = (re.escape("Порог для SRM строгий и единый во всём курсе: $0.001$. Это проверка исправности, и ложная "
                    "тревога на ней стоит дорого. Порядок действий при SRM — в runbook занятия [17](") + r"[^)]+"
          + re.escape("), позже в курсе (файл `playbook/srm-runbook.md`)."))
R2_OLD = "Порог для SRM обычно берут строгий, например $0.001$: это проверка исправности, и ложная тревога на ней стоит дорого."
R4_NEW1 = re.escape("порог курса 0.001 замечает потерю 0.3% группы лишь в ") + r"[0-9.]+" + re.escape("% случаев")
R4_OLD1 = "порог 0.0005 замечает потерю 0.3% группы лишь в 2.4% случаев"
R4_NEW2 = re.escape("Порог курса $p < 0.001$ строже обычного потому, что SRM проверяют в каждом тесте и каждый "
                    "день. Microsoft на своей платформе берёт ещё более строгий $p < 0.0005$; это пример практики "
                    "платформы, а не правило курса. Порядок действий при SRM — в [runbook SRM](playbook/srm-runbook.md).")
R4_OLD2 = "Порог Microsoft $p < 0.0005$ нужен потому, что платформа проверяет каждый тест."
NAMED = {L02: {"oXITCJx9DuiD"}, P2: {"46d030c9"}, L17: {"cell-056", "cell-057"}}


def _sub1(pattern, repl, s):
    out, n = re.subn(pattern, lambda m: repl, s, count=1)
    return out if n == 1 else s  # не нашли — текст не совпал, сравнение с BASE упадёт


def _sub_lit(s, old, new):
    return s.replace(old, new, 1) if s.count(old) == 1 else s


def _reverse_src(path, cid, src):
    """Обратные замены R1–R4 (new → old) для названных ячеек; несовпавший текст остаётся как есть."""
    if (path, cid) == (L02, "oXITCJx9DuiD"):
        return _sub1(R1_NEW, R1_OLD, src)
    if (path, cid) == (P2, "46d030c9"):
        return _sub1(R2_NEW, R2_OLD, src)
    if (path, cid) == (L17, "cell-056"):
        s = _sub_lit(src, "stats.chi2.isf(0.001, 1)", "stats.chi2.isf(0.0005, 1)")
        return _sub_lit(s, "'Порог p < 0.001: мощность проверки сплита'", "'Порог p < 0.0005: мощность проверки сплита'")
    if (path, cid) == (L17, "cell-057"):
        s = _sub1(R4_NEW1, R4_OLD1, src)
        return _sub1(R4_NEW2, R4_OLD2, s)
    return src


def _nb_violations(base_nb, rev_nb, path):
    v = []
    if {k: x for k, x in base_nb.items() if k != "cells"} != {k: x for k, x in rev_nb.items() if k != "cells"}:
        v.append(f"{path}: метаданные ноутбука/nbformat изменены")
    if [_cid(c) for c in base_nb["cells"]] != [_cid(c) for c in rev_nb["cells"]]:
        v.append(f"{path}: список id ячеек изменён")
        return v
    named = NAMED.get(path, set())
    for bc, rc in zip(base_nb["cells"], rev_nb["cells"]):
        cid = _cid(rc)
        if cid not in named:
            if json.dumps(bc, sort_keys=True, ensure_ascii=False) != json.dumps(rc, sort_keys=True, ensure_ascii=False):
                v.append(f"{path}: ячейка {cid} изменена вне R1–R4")
            continue
        if _reverse_src(path, cid, _src(rc)) != _src(bc):
            v.append(f"{cid}: source после обратных замен R1–R4 != BASE")
        rest_b = {k: x for k, x in bc.items() if k not in ("source", "outputs")}
        rest_r = {k: x for k, x in rc.items() if k not in ("source", "outputs")}
        if json.dumps(rest_b, sort_keys=True) != json.dumps(rest_r, sort_keys=True):
            v.append(f"{cid}: поля кроме source/outputs изменены")
        ob, orr = bc.get("outputs"), rc.get("outputs")
        if cid != "cell-056":
            if json.dumps(ob, sort_keys=True) != json.dumps(orr, sort_keys=True):
                v.append(f"{cid}: outputs изменены")
            continue
        # cell-056: различаются только display_data и stream
        if len(ob or []) != len(orr or []):
            v.append("cell-056: число outputs изменилось")
            continue
        for a, b in zip(ob or [], orr or []):
            if json.dumps(a, sort_keys=True) != json.dumps(b, sort_keys=True) and a.get("output_type") not in (
                    "display_data", "stream"):
                v.append(f"cell-056: output {a.get('output_type')} изменён (разрешены только display_data и stream)")
    return v


def _line_edit_violations(base_text, rev_text, idx, must_start=None):
    bl, rl = base_text.split("\n"), rev_text.split("\n")
    v = []
    if len(bl) != len(rl):
        v.append(f"число строк изменилось: {len(bl)} → {len(rl)}")
        return v
    diff = [i for i, (a, b) in enumerate(zip(bl, rl)) if a != b]
    if diff != [idx]:
        v.append(f"изменённые строки {[d + 1 for d in diff]}, ожидалась [{idx + 1}]")
    if must_start and idx < len(rl) and not rl[idx].startswith(must_start):
        v.append(f"строка {idx + 1} не начинается с {must_start!r}")
    rr = list(rl)
    rr[idx] = bl[idx]
    if "\n".join(rr) != base_text:
        v.append("обратная замена не даёт BASE байт в байт")
    return v


def test_inv_5_commit_files_within_whitelist():
    """INV-5 (крит. 5): файлы коммитов «B22:» ⊆ белый список спеки (включая specs/B22.md — решение формана,
    прецедент Q13; tests/test_B07c.py — правка R7 ревизии 2)."""
    bad = _whitelist_violations(CHANGED)
    print(f"\nфайлы коммитов B22: {CHANGED}")
    assert not bad, f"файлы вне белого списка спеки: {bad}"


def test_inv_5_notebooks_only_named_cells_changed():
    """INV-5: L02, P2, L17 — ids и метаданные как BASE; все ячейки кроме R1–R4 побайтно (sort_keys)
    как BASE; у названных ячеек обратные замены дают source BASE; у cell-056 различаются только
    display_data и stream."""
    v = []
    for p in (L02, P2, L17):
        v += _nb_violations(_nb(BASE, p), _nb(COMMIT_NB, p), p)
    assert not v, v


def test_inv_5_rb_tpl_only_target_lines_changed():
    """INV-5: в RB меняется только строка 11 (R5), в TPL только строка 37 (R6); обратная замена
    даёт BASE байт в байт."""
    v = []
    v += [f"RB: {x}" for x in _line_edit_violations(_blob(BASE, RB), _blob(COMMIT_NB, RB), 10, "Порог: SRM есть,")]
    v += [f"TPL: {x}" for x in _line_edit_violations(_blob(BASE, TPL), _blob(COMMIT_NB, TPL), 36,
                                                     "**Заполнить:** SRM проверяется")]
    assert not v, v


def test_inv_5_selfcheck_detects_corruption():
    """INV-5 самопроверка: порча чужой ячейки, порча названной ячейки, лишний файл в коммите,
    лишняя строка в RB — каждое падает."""
    base_nb = _nb(BASE, L17)
    rev_nb = json.loads(json.dumps(_nb(COMMIT_NB, L17)))
    _cell(rev_nb, "cell-000")["source"] = _src(_cell(rev_nb, "cell-000")) + "\n# порча"
    assert _nb_violations(base_nb, rev_nb, L17), "порча чужой ячейки не обнаружена"
    rev_nb2 = json.loads(json.dumps(_nb(COMMIT_NB, L17)))
    c57 = _cell(rev_nb2, "cell-057")
    c57["source"] = _src(c57) + " порча"
    assert _nb_violations(base_nb, rev_nb2, L17), "порча cell-057 сверх R4 не обнаружена"
    assert "README.md" in _whitelist_violations(CHANGED + ["README.md"]), "лишний файл не обнаружен"
    assert _whitelist_violations(["specs/Q04.md"]) == ["specs/Q04.md"]
    base_rb, rev_rb = _blob(BASE, RB), _blob(COMMIT_NB, RB)
    assert _line_edit_violations(base_rb, rev_rb + "\nлишняя строка", 10), "лишняя строка RB не обнаружена"
    assert _line_edit_violations(base_rb, rev_rb.replace("Плейбук", "Плейбук!", 1), 10), \
        "правка строки 3 RB не обнаружена"


# ---------------------------------------------------------------- INV-6: исполнение (slow)
def _run_pair(rev, workdir):
    import nbformat
    from nbclient import NotebookClient
    nb0 = _nb(rev, L17)
    cells = [{"cell_type": "code", "id": cid, "metadata": {}, "execution_count": None, "outputs": [],
              "source": _src(_cell(nb0, cid))} for cid in ("cell-002", "cell-056")]
    nb = nbformat.from_dict({"cells": cells, "metadata": nb0["metadata"], "nbformat": 4, "nbformat_minor": 5})
    workdir.mkdir(parents=True, exist_ok=True)
    client = NotebookClient(nb, timeout=600, kernel_name="python3", allow_errors=False,
                            resources={"metadata": {"path": str(workdir)}})
    t0 = time.perf_counter()
    client.execute()  # при ошибке ячейки бросит CellExecutionError
    dt = time.perf_counter() - t0
    return nb.cells[1], dt


@pytest.fixture(scope="module")
def _exec_results(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("b22-exec")
    saved = os.environ.pop("MPLBACKEND", None)  # без Agg: иначе PNG не сохраняется (PROGRESS Q02)
    try:
        base_cell, base_dt = _run_pair(BASE, tmp / "base")
        rev_cell, rev_dt = _run_pair(REV, tmp / "rev")
    finally:
        if saved is not None:
            os.environ["MPLBACKEND"] = saved
    return {"base_cell": base_cell, "base_dt": base_dt, "rev_cell": rev_cell, "rev_dt": rev_dt}


@pytest.mark.slow
def test_inv_6_cell056_executes_and_matches_saved_output(_exec_results):
    """INV-6 (крит. 4): временный ноутбук cell-002 + cell-056 (REV) исполняется без ошибок; stream и
    text/plain execute_result совпадают с сохранёнными в REV байт в байт."""
    ex = _exec_results["rev_cell"]
    saved = _cell(_nb(REV, L17), "cell-056")
    assert all(o.get("output_type") != "error" for o in ex.outputs), "ошибка исполнения"
    assert _stream(ex) == _stream(saved), f"stream: {_stream(ex)!r} != {_stream(saved)!r}"
    assert _plain(ex) == _plain(saved), "text/plain execute_result отличается от сохранённого"


@pytest.mark.slow
def test_inv_6_time_le_1_2x_base(_exec_results):
    """INV-6: время исполнения пары на REV ≤ 1.2 × время той же пары на BASE (одно измерение каждой)."""
    b, r = _exec_results["base_dt"], _exec_results["rev_dt"]
    print(f"\nвремя пары: BASE {b:.2f} c, REV {r:.2f} c, отношение {r / b:.3f}")
    assert r <= 1.2 * b, f"REV {r:.2f} c > 1.2 × BASE {b:.2f} c"


# ---------------------------------------------------------------- INV-7 (ревизия 2): зелёный HEAD после B22 (R7)
# Пояснение: R3/R4 законно меняют source cell-056/057, из-за этого B07c INV-1 (префикс 17 с родителем) падает.
# R7 (отдельный коммит «B22:» поверх 5f5f119) сдвигает эталон этих двух ячеек на коммит B22.
NAMED_HEAD_RUNS = [
    ["tests/test_B07c.py"],
    ["tests/test_B17a.py::test_inv_3_b07c_green_on_head"],
    ["tests/test_B17b.py::test_inv_3_b07c_green_on_head"],
    ["tests/test_B17b.py::test_inv_5_regression_suites_green[B17a]"],
    ["tests/test_Q07.py::test_inv_4_regression_files_not_slow_pass"],
    ["tests/test_Q13.py", "-k", "test_inv_7_named", "-m", "slow"],
    ["tests/test_B12bank.py::test_inv_6_nested_not_slow_suite_without_this_file_exit_0"],
]


@pytest.mark.slow
def test_inv_7_a_named_tests_green_on_head():
    """INV-7(а) (крит. 5, ревизия 2): поимённые тесты зелёные на HEAD — каждый подпроцессом pytest тем же
    интерпретатором, код возврата 0. Тесты, которые B07c-тест ломает каскадом, включены."""
    results = []
    for args in NAMED_HEAD_RUNS:
        r = subprocess.run([sys.executable, "-m", "pytest", *args, "-q", "-p", "no:cacheprovider"], cwd=str(ROOT),
                           capture_output=True, text=True, stdin=subprocess.DEVNULL)
        results.append((" ".join(args), r.returncode, (r.stdout + r.stderr)[-500:]))
        print(f"\n[INV-7(а)] {' '.join(args)}: rc={r.returncode}")
    bad = [(a, rc, tail) for a, rc, tail in results if rc != 0]
    assert not bad, f"поимённые тесты на HEAD не зелёные: {[(a, rc) for a, rc, _ in bad]}; хвост: {bad[0][2] if bad else ''}"


def _load_b07c(rev, tmp_path):
    """Модуль tests/test_B07c.py из коммита rev (не из рабочего дерева). ROOT переназначается на репозиторий:
    git()-хелпер модуля читает ROOT в момент вызова; REV модуля — rev."""
    src = _git_bytes("show", f"{rev}:tests/test_B07c.py")
    f = tmp_path / f"test_B07c_{rev[:7]}.py"
    f.write_bytes(src)
    sys.path.insert(0, str(ROOT / "tests"))
    try:
        spec = importlib.util.spec_from_file_location(f"b07c_{rev[:7]}", f)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.path.pop(0)
    mod.ROOT = ROOT
    mod.REV = rev
    return mod


def test_inv_7_a_detector_b07c_inv1_fails_on_b22_commit(tmp_path):
    """INV-7(а) детектор: на коммите 5f5f119 (без R7) test_B07c.py::test_inv_1_head_prefix… падает.
    Файл берётся из коммита 5f5f119 (не из рабочего дерева, где R7 может уже лежать), REV = 5f5f119."""
    mod = _load_b07c(NB_COMMITS[-1], tmp_path)
    with pytest.raises(AssertionError):
        mod.test_inv_1_head_prefix_matches_parent_and_block_order()


def _load_b07c_head():
    head = _git("rev-parse", "HEAD").strip()
    src = _git_bytes("show", f"{head}:tests/test_B07c.py")
    return head, src


def test_inv_7_b_mutants_fail_and_head_passes(tmp_path):
    """INV-7(б) (ревизия 2): импорт tests/test_B07c.py с HEAD; check_head_prefix(…, later=later_cells(HEAD))
    проходит без мутаций и падает AssertionError на четырёх мутантах (M1 cell-056 + x; M2 cell-056 из BASE,
    т.е. «правки B22 нет»; M3 cell-057 + x; M4 ячейка индекса 30 префикса + x)."""
    head, _ = _load_b07c_head()
    mod = _load_b07c(head, tmp_path)
    assert hasattr(mod, "later_cells") and "later" in mod.check_head_prefix.__code__.co_varnames, \
        "R7 не в HEAD: нет later_cells / параметра later у check_head_prefix (ревизия 2)"
    old = mod.nb_cells(mod.PARENT)
    cur = mod.nb_cells(head)
    later = mod.later_cells(head)
    mod.check_head_prefix(old, copy.deepcopy(cur), head, later=later)  # без мутаций — проходит

    def mutant(fn):
        c = copy.deepcopy(cur)
        fn(c)
        return c

    def by_id(c, cid):
        return next(x for x in c if (x.get("id") or x.get("metadata", {}).get("id")) == cid)

    m1 = mutant(lambda c: by_id(c, "cell-056").__setitem__("source", mod.csrc(by_id(c, "cell-056")) + "x"))
    m2 = mutant(lambda c: by_id(c, "cell-056").__setitem__(
        "source", mod.csrc(next(x for x in mod.nb_cells(BASE) if (x.get("id") or x.get("metadata", {}).get("id")) == "cell-056"))))
    m3 = mutant(lambda c: by_id(c, "cell-057").__setitem__("source", mod.csrc(by_id(c, "cell-057")) + "x"))
    m4 = mutant(lambda c: c[30].__setitem__("source", mod.csrc(c[30]) + "x"))
    not_raised = []
    for name, m in (("M1", m1), ("M2", m2), ("M3", m3), ("M4", m4)):
        try:
            mod.check_head_prefix(old, m, head, later=later)
            not_raised.append(name)
        except AssertionError:
            pass
    assert not not_raised, f"мутанты прошли проверку (ожидался AssertionError): {not_raised}"


def test_inv_7_c_r7_commit_structure():
    """INV-7(в) (ревизия 2): коммит «B22:» с R7 меняет tests/test_B07c.py; удалённые строки лежат только внутри
    тел check_head_prefix и test_inv_1_head_prefix_matches_parent_and_block_order родителя; число строк с assert
    не уменьшилось; skip/xfail не добавлены. Сейчас такого коммита нет — тест падает."""
    commits = [h for h, s in _LOG if s.startswith(TASK) and "tests/test_B07c.py" in _files_of(h)]
    assert commits, "R7: нет коммита «B22:», меняющего tests/test_B07c.py (ревизия 2 не выполнена)"
    for h in commits:
        parent = _git("rev-parse", h + "^").strip()
        parent_src = _git("show", f"{parent}:tests/test_B07c.py")
        tree = ast.parse(parent_src)
        spans = [(n.lineno, n.end_lineno) for n in tree.body
                 if isinstance(n, ast.FunctionDef) and n.name in ("check_head_prefix",
                                                                  "test_inv_1_head_prefix_matches_parent_and_block_order")]
        diff = _git("diff", "-U0", parent, h, "--", "tests/test_B07c.py")
        removed, added = [], []
        old_no = None
        for ln in diff.splitlines():
            m = re.match(r"@@ -(\d+)(?:,(\d+))? \+", ln)
            if m:
                old_no = int(m.group(1))
                continue
            if old_no is None:
                continue
            if ln.startswith("-") and not ln.startswith("---"):
                removed.append((old_no, ln[1:]))
                old_no += 1
            elif ln.startswith("+") and not ln.startswith("+++"):
                added.append(ln[1:])
        outside = [(n, t) for n, t in removed if not any(a <= n <= b for a, b in spans)]
        assert not outside, f"{h[:7]}: удалены строки вне тел R7-функций: {outside[:3]}"
        n_old = parent_src.count("assert")
        n_new = _git("show", f"{h}:tests/test_B07c.py").count("assert")
        assert n_new >= n_old, f"{h[:7]}: число assert уменьшилось {n_old} → {n_new}"
        bad = [t for t in added if re.search(r"\b(skip|xfail)\b", t)]
        assert not bad, f"{h[:7]}: добавлены skip/xfail: {bad}"


# ---------------------------------------------------------------- тесты сверх спеки (информационные)
def test_info_rb_line3_unchanged_between_base_and_rev():
    """Сверх спеки (ревизия 1): строка 3 RB («Новых порогов и формул он не вводит») не меняется."""
    b = _blob(BASE, RB).splitlines()[2]
    r = _blob(REV, RB).splitlines()[2]
    print(f"\nRB строка 3 BASE == REV: {b == r}")
    assert b == r
