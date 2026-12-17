"""Тесты задачи B13-P5 (семинар П5 «Кластерные A/B тесты на практике»).

Спека: specs/B13-P5.md, раздел «Инварианты для тестов» (INV-1…INV-6). С учётом «Решения формана 2»:
- опора П5 — только «12» (паспорт, cells[0], README курса, PLAN.md, hours_canon);
- полоса C5 для кластерной и агрегатной долей — пересечение [0.025; 0.0838] (п. 4 решения формана 2);
- ключ `placebo_seed` в truth.csv допустим сверх обязательного списка (п. 4 решения формана 2).
Дополнительно: проверка механизма заданий (заглушка падает на «Проверке»), ADR 0031 и ADR 0004 (ревизия).

Не-slow: INV-1, INV-2, INV-5, INV-6, ADR. Slow (запуск генератора, 20 seed, исполнение ноутбука): INV-3, INV-4.
Исполнение ноутбука — в подпроцессе с `stdin=DEVNULL` и таймаутом 300 с, во временной копии папки П5.
"""
import ast
import copy
import importlib.util
import json
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
import hours_canon  # noqa: E402
import numcheck  # noqa: E402
import later_edits as le  # noqa: E402  (ENV-25b: записи поздних правок)

P5 = ROOT / "1. Дизайн и анализ экспериментов" / "П5. Кластерные AB тесты на практике"
README = P5 / "README.md"
NB = P5 / "practice.ipynb"
DATA = P5 / "data"
GEN = DATA / "generate_data.py"
COURSE_README = ROOT / "1. Дизайн и анализ экспериментов" / "README.md"
PLAN = ROOT / "PLAN.md"
ADR31 = ROOT / "docs" / "decisions" / "0031-p5-p6-seminar-generators.md"
ADR4 = ROOT / "docs" / "decisions" / "0004-learning-order.md"
META = TESTS / "test_meta_structure.py"

PASSPORT = ("> **Курс:** Дизайн и анализ экспериментов · **Тип:** семинар · **Время:** 1.5 ч · "
            "**Опирается на:** 12 · **Статус:** ✅ готово")
ALPHA = 0.05
ICC = 0.05
TRUTH_REQUIRED = ["seed", "k", "m_mean_realized", "cv_realized", "icc", "sigma_e", "sigma_u", "theta",
                  "de_equal", "de_unequal", "icc_se", "icc_tol", "naive_p", "cluster_p", "agg_p",
                  "placebo_reps", "placebo_naive_rate", "placebo_cluster_rate", "placebo_agg_rate"]
TRUTH_EXTRA = ["placebo_seed"]  # решение формана 2, п. 4
OLD = r"(?:1\.0[1-8]|2\.0[1-9]|2\.1[01]|3\.0[12])"  # регэксп OLD из test_B01 (INV-5 спеки)
ALLOWED_IMPORTS = {"numpy", "pandas", "scipy", "statsmodels", "pathlib", "urllib", "math", "io", "matplotlib"}
# параметры постановки, которые спека разрешает не сверять (INV-5)
EXEMPT_DEC = {"0.05", "0.8", "0.6"}
EXEMPT_INT = {"40", "20", "500", "1000", "90", "1", "5", "10", "15"}
DERIVS = ("id", "pct", "neg", "abs")


# ---------------------------------------------------------------- общие помощники
def _src(cell):
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def _cells():
    return json.loads(NB.read_text(encoding="utf-8"))["cells"]


def _gen():
    spec = importlib.util.spec_from_file_location("gen_p5_test", GEN)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _truth():
    t = pd.read_csv(DATA / "truth.csv", dtype=str).set_index("key")["value"]
    return t


def _tf(t, key):
    return float(t[key])


def _wilson_low(p, n, z=stats.norm.ppf(0.995)):
    return ((p + z * z / (2 * n)) - z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / (1 + z * z / n)


# ================================================================ INV-1: структура и паспорт
def test_inv_1_files_exist():
    """INV-1: существуют README, practice.ipynb, data/generate_data.py и три CSV."""
    for p in [README, NB, GEN, DATA / "assignments.csv", DATA / "orders.csv", DATA / "truth.csv"]:
        assert p.is_file(), f"нет файла: {p.relative_to(ROOT)}"


def test_inv_1_h1_and_passport_line():
    """INV-1: H1 README и cells[0] начинаются с «# П5. »; паспорт — строка спеки — есть в cells[0] (ноутбук
    не меняется). ENV-60: из README паспорт убран (канон часов/опор — PLAN.md I.П5, test_inv_6_plan_row_p5);
    строка шапки ноутбука сверяется с PLAN.md здесь. Детектор возврата паспорта в README — красный."""
    lines = README.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "# П5. Кластерные AB тесты на практике", lines[0]
    assert not [l for l in lines if l.startswith("> **Курс:**")], "паспорт вернулся в README П5 (ENV-60)"
    for mark in ("**Время:**", "**Опирается на:**", "**Статус:**"):
        assert mark not in "\n".join(lines), f"в README П5 осталось «{mark}»"
    c0 = _src(_cells()[0])
    assert c0.startswith("# П5. "), c0[:60]
    assert PASSPORT in c0.splitlines(), "в cells[0] нет строки паспорта"
    rows = [l for l in PLAN.read_text(encoding="utf-8").splitlines() if l.startswith("| I.П5 |")]
    assert len(rows) == 1, rows
    cells = [c.strip() for c in rows[0].strip().strip("|").split("|")]
    deps = ", ".join(x.strip()[2:] for x in cells[4].split(","))
    assert f"**Время:** {cells[3]} ч · **Опирается на:** {deps} · " in PASSPORT, (cells, PASSPORT)
    assert cells[-1] == "✅" and "**Статус:** ✅" in PASSPORT, (cells[-1], PASSPORT)


BLOCK_RE = re.compile(r"^## (\d)\. (.+?)\s*$", re.M)   # заголовки блоков 0–6 (без минут)
MINUTES_RX = re.compile(r"\(\d+ мин\)")
PLAN_ROW_RE = re.compile(r"^\| (.+?) \| (.+?) \| (.+?) \|$", re.M)


def _practice():
    """`env/practice.py`: план фаз практики строится из `metadata.practice` ячеек ноутбука."""
    spec = importlib.util.spec_from_file_location("env_practice_b13p5", ROOT / "env" / "practice.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def inv1_time_errors(nb):
    """INV-1 «минуты практики» (ENV-08-fix3 — замена инварианта «(N мин) в заголовках 0–6, сумма 90»).

    Формат практики менялся решением заказчика 2026-12-11: три контрольные точки по 12 минут работы
    (specs/ENV-08 §G: 10 + 5 + 3 × (12 + 2 + 3 + 5) + 9 = 90), заголовки блоков показываются на карточке задания
    под таймером точки, поэтому минуты в них не пишутся. Ожидание: (1) заголовки блоков 0–6 на месте и без «(N мин)»;
    (2) в `cell-000` есть таблица фаз, построчно равная `analyze_practice` (точка — сумма подфаз `12 + 2 + 3 + 5`);
    (3) «Итого» = сумма строк = 90. Пустой список = норма.
    """
    cells = nb["cells"]
    errors = []
    heads = []
    for c in cells:
        if c["cell_type"] == "markdown":
            heads += [(int(m.group(1)), m.group(2)) for m in BLOCK_RE.finditer(_src(c))]
    if [n for n, _ in heads] != list(range(7)):
        errors.append(f"заголовки блоков 0–6: {[n for n, _ in heads]}")
    errors += [f"в заголовке блока {n} есть минуты: {t}" for n, t in heads if MINUTES_RX.search(t)]

    src0 = _src(cells[0])
    rows = [(a.strip("*"), c.strip("*")) for a, b, c in PLAN_ROW_RE.findall(src0) if not set(b) <= {"-"}]
    if not rows or rows[0][0] != "Фаза":
        errors.append("в cell-000 нет таблицы плана с заголовком «Фаза»")
        return errors
    rows = rows[1:]
    info = _practice().analyze_practice(nb)
    expected, n = [], 0
    for ph in info["plan"]:
        name, minutes = ph["title"], str(ph["minutes"])
        if ph["kind"] == "checkpoint":
            n += 1
            name = f"Контрольная точка {n}. {name}"
            stages = [ph["minutes"], *(s["minutes"] for s in info["stages"] if s["id"] in ("post", "explain", "review"))]
            minutes = " + ".join(str(m) for m in stages)
        expected.append((name, minutes))
    expected.append(("Итого", str(info["total"])))
    if rows != expected:
        errors.append(f"таблица плана cell-000 ≠ analyze_practice: {rows} ≠ {expected}")
        return errors
    total = sum(sum(int(x) for x in t.split(" + ")) for _, t in rows[:-1])
    if total != int(rows[-1][1]) or total != 90:
        errors.append(f"сумма минут таблицы {total} ≠ «Итого» {rows[-1][1]} / 90")
    return errors


def test_inv_1_time_plan_in_cell000_headings_without_minutes():
    """INV-1 (замена): минуты практики — только в таблице фаз `cell-000`, равной `analyze_practice`; в заголовках
    блоков 0–6 минут нет; сумма = 90."""
    assert inv1_time_errors(json.loads(NB.read_text(encoding="utf-8"))) == []


def test_inv_1_time_plan_detectors():
    """Детекторы замены INV-1 (мутации в памяти): «(20 мин)» в заголовке блока, убранная строка таблицы, «Итого» 85,
    строка с другими минутами — красные."""
    base = NB.read_text(encoding="utf-8")
    assert inv1_time_errors(json.loads(base)) == []

    m = json.loads(base)
    cell = next(c for c in m["cells"] if c["id"] == "cell-019")
    cell["source"] = [s.replace("## 3. Корректный вывод", "## 3. Корректный вывод (20 мин)") for s in cell["source"]]
    assert "".join(cell["source"]).count("(20 мин)") == 1
    errs = inv1_time_errors(m)
    assert [e for e in errs if e.startswith("в заголовке блока 3 есть минуты")], errs

    m = json.loads(base)
    src0 = m["cells"][0]["source"]
    del src0[next(i for i, s in enumerate(src0) if s.startswith("| Подготовка |"))]
    errs = inv1_time_errors(m)
    assert [e for e in errs if e.startswith("таблица плана cell-000 ≠ analyze_practice")], errs

    for old, new in (("| **Итого** | 0–6 | **90** |", "| **Итого** | 0–6 | **85** |"),
                     ("| Разминка | вопросы без ноутбука | 10 |", "| Разминка | вопросы без ноутбука | 5 |"),
                     ("| 1. Наивный анализ | 12 + 2 + 3 + 5 |", "| 1. Наивный анализ | 12 + 2 + 3 + 3 |")):
        m = json.loads(base)
        src0 = m["cells"][0]["source"]
        hits = sum(s.count(old) for s in src0)
        assert hits == 1, (old, hits)
        m["cells"][0]["source"] = [s.replace(old, new) for s in src0]
        errs = inv1_time_errors(m)
        assert [e for e in errs if e.startswith(("таблица плана", "сумма минут"))], (old, errs)


CHECK_RE = re.compile(r"^#{1,6} Проверьте себя\s*$", re.M)           # заголовок ровно «Проверьте себя»
ANSWER_RE = re.compile(r"^#{1,6} Ответы к .Проверьте себя.\s*$", re.M)  # «#### Ответы к „Проверьте себя“» (C.7)
QUESTION_RE = re.compile(r"^\*\*(\d+)\.\s", re.M)


def check_errors(cells):
    """INV-1 «Проверьте себя» (пустой список = норма). ENV-25b: ENV-08a-fix (f18ec5a) по specs/ENV-08.md (ревизия 1,
    §C.7) разделила блок на две ячейки — cell-041 с вопросами без <details> (ответы утекали в студенческую версию,
    вердикт reviewer-ENV-08a.md FAIL) и сразу за ней cell-041b (role=discussion) с ответами. Ожидание: ячейка с
    заголовком ровно одна, вопросы в ней — ряд 1..n, в ней нет <details>; в следующей markdown-ячейке ровно n ответов
    (≥ 4), её роль — discussion (вырезается у студента)."""
    errs = []
    idx = [i for i, c in enumerate(cells) if c["cell_type"] == "markdown" and CHECK_RE.search(_src(c))]
    if len(idx) != 1:
        return [f"ячейки с заголовком «Проверьте себя»: {idx}"]
    i = idx[0]
    qs = [int(n) for n in QUESTION_RE.findall(_src(cells[i]))]
    if "<details>" in _src(cells[i]):
        errs.append(f"{cells[i].get('id')}: в ячейке вопросов есть <details> (C.7: ответы выносятся)")
    nxt = cells[i + 1] if i + 1 < len(cells) else {}
    answers = _src(nxt).count("<details>") if nxt.get("cell_type") == "markdown" else 0
    if not qs or qs != list(range(1, len(qs) + 1)):
        errs.append(f"вопросы в {cells[i].get('id')} не образуют ряд 1..n: {qs}")
    if answers != len(qs) or answers < 4:
        errs.append(f"ответов {answers} в следующей ячейке ({nxt.get('id')}), вопросов {len(qs)}: C.7 — поровну, ≥ 4")
    if nxt.get("cell_type") != "markdown" or not ANSWER_RE.search(_src(nxt)):
        errs.append(f"следующая ячейка ({nxt.get('id')}) — не «Ответы к «Проверьте себя»» (C.7)")
    if nxt.get("metadata", {}).get("practice", {}).get("role") != "discussion":
        errs.append(f"{nxt.get('id')}: роль не discussion — ответы останутся у студента")
    return errs


def test_inv_1_proverte_sebya_heading_has_4plus_details():
    """INV-1: заголовок «Проверьте себя» и ≥ 4 <details> с ответами (ENV-25b: в следующей ячейке, §C.7 specs/ENV-08)."""
    errs = check_errors(_cells())
    assert not errs, "\n".join(errs)


def _rev_cells(rev):
    return json.loads(le.rev_text(rev, NB.relative_to(ROOT).as_posix()))["cells"]


def test_inv_1_answers_split_is_env08a_fix_and_live():
    """ENV-25b (защита записи о разделе «Проверьте себя»): (1) раздел сделан коммитом задачи ENV-08a-fix; (2) до него
    блок был одной ячейкой с тем же числом вопросов и ответов; (3) запись живая: на родителе коммита новая проверка
    красная — <details> в ячейке вопросов; (4) детекторы: потерянный ответ, второй заголовок, роль не discussion и
    ответы не в следующей ячейке — красные."""
    rel = NB.relative_to(ROOT).as_posix()
    split = [(h, s) for h, s in le._log(rel, "HEAD")
             if le.has_file(f"{h}^", rel) and "cell-041b" not in le.rev_text(f"{h}^", rel)
             and "cell-041b" in le.rev_text(h, rel)]
    assert len(split) == 1 and le.is_task(split[0][1], "ENV-08a-fix"), [(h[:7], s) for h, s in split[:3]]
    sha = split[0][0]
    before, after = _rev_cells(f"{sha}^"), _rev_cells(sha)
    old_idx = [i for i, c in enumerate(before) if c["cell_type"] == "markdown" and CHECK_RE.search(_src(c))]
    assert len(old_idx) == 1, old_idx
    b = before[old_idx[0]]
    j = next(k for k, c in enumerate(after) if c.get("id") == b.get("id"))   # индексы сдвинул cell-027b (C.6)
    print(f"\nENV-08a-fix {sha[:9]}: до — {b.get('id')} с {len(QUESTION_RE.findall(_src(b)))} вопросами и "
          f"{_src(b).count('<details>')} <details>; после — {check_errors(after)}")
    assert len(QUESTION_RE.findall(_src(b))) == len(QUESTION_RE.findall(_src(after[j]))) >= 4
    assert _src(b).count("<details>") == _src(after[j + 1]).count("<details>") >= 4
    assert not check_errors(after) and le.foreign_commits(rel, f"{sha}^", "ENV-08a-fix", sha) == []
    old = check_errors(before)
    assert old and any("<details>" in e for e in old), old
    cid = next(c.get("id") for c in after if c["cell_type"] == "markdown" and CHECK_RE.search(_src(c)))
    i = next(k for k, c in enumerate(after) if c.get("id") == cid)

    def run(fn):
        bad = copy.deepcopy(after)
        fn(bad)
        return check_errors(bad)

    assert any("ответов 4" in e for e in run(
        lambda cs: cs[i + 1].__setitem__("source", _src(cs[i + 1]).replace("<details>", "", 1))))
    assert run(lambda cs: cs[i + 1]["source"].append("\n### Проверьте себя\n"))[0].startswith("ячейки с заголовком")
    assert any("роль не discussion" in e for e in run(
        lambda cs: cs[i + 1]["metadata"]["practice"].__setitem__("role", "task")))
    assert any("ответов 0" in e for e in run(
        lambda cs: cs.insert(i + 1, {"cell_type": "markdown", "source": "слово"})))


def test_inv_1_rubric_five_criteria_one_key():
    """INV-1: рубрика — таблица из 5 строк критериев, ровно в одной стоит «ключевой» (Единица анализа)."""
    cells = _cells()
    idx = [i for i, c in enumerate(cells) if c["cell_type"] == "markdown" and "| Критерий |" in _src(c)]
    assert len(idx) == 1, idx
    rows = [ln for ln in _src(cells[idx[0]]).splitlines() if ln.startswith("|")]
    body = rows[2:]  # шапка и разделитель
    assert len(body) == 5, f"строк критериев: {len(body)}"
    key = [r for r in body if "ключевой" in r]
    assert len(key) == 1, key
    assert key[0].startswith("| Единица анализа"), key[0]


def test_inv_1_etalon_details_after_rubric():
    """INV-1: после рубрики есть <details> с подстрокой «Эталон»."""
    cells = _cells()
    rub = [i for i, c in enumerate(cells) if c["cell_type"] == "markdown" and "| Критерий |" in _src(c)][0]
    et = [i for i, c in enumerate(cells) if c["cell_type"] == "markdown"
          and "<details>" in _src(c) and "Эталон" in _src(c)]
    assert et and et[0] > rub, (rub, et)


def test_inv_1_code_has_cov_type_cluster():
    """INV-1: в коде ноутбука есть cov_type="cluster" или cov_type='cluster'."""
    code = "\n".join(_src(c) for c in _cells() if c["cell_type"] == "code")
    assert re.search(r"cov_type\s*=\s*[\"']cluster[\"']", code)


def test_inv_1_markdown_refers_to_lecture12():
    """INV-1: в markdown есть ссылка «лекция 12» и строки «Цена кластеризации», «Как анализировать»."""
    md = "\n".join(_src(c) for c in _cells() if c["cell_type"] == "markdown")
    assert re.search(r"лекци[яи]\s+12\b", md), "нет «лекция 12»"
    assert "Цена кластеризации" in md
    assert "Как анализировать" in md


def test_inv_1_code_imports_whitelist():
    """INV-1: импорты code-ячеек только из {numpy, pandas, scipy, statsmodels, pathlib, urllib, math, io, matplotlib}."""
    bad = []
    for i, c in enumerate(_cells()):
        if c["cell_type"] != "code":
            continue
        for node in ast.walk(ast.parse(_src(c))):
            if isinstance(node, ast.Import):
                mods = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                mods = [node.module or ""]
            else:
                continue
            bad += [(i, m) for m in mods if m.split(".")[0] not in ALLOWED_IMPORTS]
    assert not bad, bad


def test_inv_1_assignment_mechanism_per_task():
    """Требуемый результат: каждое задание — формулировка → ячейка решения (tags solution) → «Проверка» с assert →
    <details>Разбор</details>. Заглушка — 6 ячеек с raise NotImplementedError (блоки 0–5).
    Примечание: в блоке 3 между «Проверкой» и «Разбором» стоят текст и вычисление эмпирического DE (отступление)."""
    cells = _cells()
    stubs = [i for i, c in enumerate(cells) if c["cell_type"] == "code" and "raise NotImplementedError" in _src(c)]
    assert len(stubs) == 6, stubs
    for i in stubs:
        prev, sol, chk = cells[i - 1], cells[i + 1], cells[i + 2]
        assert prev["cell_type"] == "markdown" and "### Задание" in _src(prev), f"нет формулировки перед {i}"
        assert "solution" in sol.get("metadata", {}).get("tags", []), f"после заглушки {i} нет ячейки solution"
        assert chk["cell_type"] == "code" and _src(chk).lstrip().startswith("# Проверка")
        assert "assert" in _src(chk), f"в «Проверке» после {i} нет assert"
        nxt = next(j for j in range(i + 3, len(cells))
                   if cells[j]["cell_type"] == "markdown" and "<details>" in _src(cells[j]))
        assert "Разбор" in _src(cells[nxt]), f"после «Проверки» {i} нет Разбора"
        assert nxt - (i + 2) <= 3, f"между «Проверкой» и «Разбором» после {i} больше 2 ячеек: {nxt - (i + 2)}"


# ================================================================ INV-2: данные и генератор
def test_inv_2a_generator_reproducible_bytes(tmp_path):
    """INV-2(а): два запуска с одним SEED (--out во временные папки) дают побайтно равные CSV и truth.csv;
    байты совпадают и с файлами в data/."""
    outs = []
    for name in ("run1", "run2"):
        d = tmp_path / name
        proc = subprocess.run([sys.executable, "-I", str(GEN), "--out", str(d)], capture_output=True,
                              text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=300)
        assert proc.returncode == 0, proc.stderr[-2000:]
        outs.append(d)
    for f in ["assignments.csv", "orders.csv", "truth.csv"]:
        a, b, repo = (outs[0] / f).read_bytes(), (outs[1] / f).read_bytes(), (DATA / f).read_bytes()
        assert a == b, f"{f}: два запуска различаются"
        assert a == repo, f"{f}: не совпадает с файлом в data/"


def test_inv_2b_truth_keys_seed_and_recomputed_values():
    """INV-2(б): в truth.csv есть обязательные ключи (+ placebo_seed по решению формана 2); seed == SEED модуля;
    производные значения пересчитаны тестом из CSV по формулам спеки (rtol 1e-9)."""
    t = _truth()
    assert set(t.index) == set(TRUTH_REQUIRED) | set(TRUTH_EXTRA), sorted(set(t.index) ^ set(TRUTH_REQUIRED + TRUTH_EXTRA))
    gen = _gen()
    assert int(t["seed"]) == gen.SEED
    A = pd.read_csv(DATA / "assignments.csv")
    O = pd.read_csv(DATA / "orders.csv")
    df = O.merge(A, on="store_id", validate="many_to_one")
    sizes = O.groupby("store_id").size().astype(float)
    k = len(sizes)
    m_bar = sizes.mean()
    cv = sizes.std(ddof=0) / m_bar  # ddof = 0, как в лекции 12 (решение кодера, п. 6 отчёта)
    sigma_u = 8.0 * math.sqrt(ICC / (1 - ICC))
    icc_se = math.sqrt(2 * (1 - ICC) ** 2 * (1 + (m_bar - 1) * ICC) ** 2 / (m_bar * (m_bar - 1) * (k - 1)))
    de_eq = 1 + (m_bar - 1) * ICC
    de_un = 1 + ((1 + cv ** 2) * m_bar - 1) * ICC
    a = df.loc[df.group == "A", "delivery_min"]
    b = df.loc[df.group == "B", "delivery_min"]
    naive_p = stats.ttest_ind(b, a, equal_var=False).pvalue
    df["B"] = (df.group == "B").astype(float)
    fit = smf.ols("delivery_min ~ B", df).fit(cov_type="cluster", cov_kwds={"groups": df["store_id"]}, use_t=True)
    means = df.groupby("store_id")["delivery_min"].mean()
    grp = A.set_index("store_id")["group"]
    agg_p = stats.ttest_ind(means[grp[means.index] == "B"], means[grp[means.index] == "A"]).pvalue
    exp = {
        "k": k, "m_mean_realized": m_bar, "cv_realized": cv, "icc": ICC, "sigma_u": sigma_u,
        "theta": 0.0, "de_equal": de_eq, "de_unequal": de_un, "icc_se": icc_se, "icc_tol": 3 * icc_se,
        "naive_p": naive_p, "cluster_p": fit.pvalues["B"], "agg_p": agg_p,
    }
    for key, val in exp.items():
        assert np.isclose(_tf(t, key), val, rtol=1e-9, atol=0), f"{key}: truth={_tf(t, key)} пересчёт={val}"
    assert _tf(t, "sigma_e") == 8.0
    assert int(t["placebo_reps"]) == 1000


def test_inv_2c_csv_columns_unique_and_20_20():
    """INV-2(в): только перечисленные столбцы; order_id уникален; ровно 20/20 дарксторов; delivery_min > 0."""
    A = pd.read_csv(DATA / "assignments.csv")
    O = pd.read_csv(DATA / "orders.csv")
    assert list(A.columns) == ["store_id", "group"], list(A.columns)
    assert list(O.columns) == ["order_id", "store_id", "delivery_min"], list(O.columns)
    assert O["order_id"].is_unique
    assert set(A["group"]) == {"A", "B"}
    assert A["store_id"].is_unique and len(A) == 40
    assert A["group"].value_counts().to_dict() == {"A": 20, "B": 20}
    assert set(O["store_id"]) <= set(A["store_id"])
    assert O["delivery_min"].min() > 0
    assert list((DATA / "truth.csv").read_text(encoding="utf-8").splitlines()[0].split(",")) == ["scope", "key", "value", "kind", "unit"]


# ================================================================ INV-3: генератор на многих повторах (slow)
@pytest.mark.slow
def test_inv_3_generator_runs_c0_c5_without_exceptions(tmp_path):
    """INV-3: запуск генератора проходит C0–C5 без исключений (код 0, строка «C0–C5 выполнены»)."""
    proc = subprocess.run([sys.executable, "-I", str(GEN), "--out", str(tmp_path)], capture_output=True,
                          text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=300)
    assert proc.returncode == 0, proc.stderr[-2000:]
    assert "C0–C5 выполнены" in proc.stdout, proc.stdout[-1000:]
    assert "Traceback" not in proc.stderr


def _placebo_independent(A, O, reps, pseed):
    """Независимый пересчёт долей p < α: Welch по заказам (scipy), CR1 — statsmodels (cov_type='cluster',
    use_t=True), Стьюдент по средним дарксторов (scipy). Перестановки — то же правило, что в ключе."""
    stores = sorted(A["store_id"])
    codes = pd.Categorical(O["store_id"], categories=stores).codes
    y = O["delivery_min"].to_numpy(float)
    k = len(stores)
    cnt = np.zeros(3)
    sums = np.bincount(codes, weights=y, minlength=k)
    means = sums / np.bincount(codes, minlength=k)
    rng = np.random.default_rng(pseed)
    treated = np.argsort(rng.random((reps, k)), axis=1) < k // 2
    X = np.ones((len(y), 2))
    for r in range(reps):
        tr = treated[r]
        B = tr[codes]
        p_naive = stats.ttest_ind(y[B], y[~B], equal_var=False).pvalue
        X[:, 1] = B
        fit = sm.OLS(y, X).fit(cov_type="cluster", cov_kwds={"groups": codes}, use_t=True)
        p_cl = fit.pvalues[1]
        p_agg = stats.ttest_ind(means[tr], means[~tr]).pvalue
        cnt += [p_naive < ALPHA, p_cl < ALPHA, p_agg < ALPHA]
    return cnt / reps


@pytest.mark.slow
def test_inv_3_placebo_rates_recomputed_and_c5_bounds():
    """INV-3: placebo_*_rate в truth совпадают с независимым пересчётом (abs 1e-12) на том же seed;
    C5: наивная ≥ 0.40, нижняя граница Уилсона 99% > 0.20, кластерная и агрегатная ∈ [0.025; 0.0838]."""
    t = _truth()
    A = pd.read_csv(DATA / "assignments.csv")
    O = pd.read_csv(DATA / "orders.csv")
    reps = int(t["placebo_reps"])
    rates = _placebo_independent(A, O, reps, int(t["placebo_seed"]))
    for name, key in [(0, "placebo_naive_rate"), (1, "placebo_cluster_rate"), (2, "placebo_agg_rate")]:
        assert abs(rates[name] - _tf(t, key)) <= 1e-12, f"{key}: truth={_tf(t, key)} пересчёт={rates[name]}"
    naive, cl, agg = rates
    mcse = math.sqrt(ALPHA * (1 - ALPHA) / reps)
    lo, hi = max(0.025, ALPHA - (0.02 + 2 * mcse)), min(0.085, ALPHA + (0.02 + 2 * mcse))
    assert round(hi, 4) == 0.0838 and lo == 0.025, (lo, hi)  # полоса решения формана 2
    assert naive >= 0.40, f"наивная доля {naive}"
    assert _wilson_low(naive, reps) > 0.20, _wilson_low(naive, reps)
    assert lo <= cl <= hi, f"кластерная доля {cl} вне [{lo}; {hi}]"
    assert lo <= agg <= hi, f"агрегатная доля {agg} вне [{lo}; {hi}]"


@pytest.mark.slow
def test_inv_3_stability_20_seeds():
    """INV-3: на 20 seed (SEED+1…SEED+20, reps = 300) медиана наивной доли ≥ 0.40, медиана кластерной ∈ [0.02, 0.10]."""
    gen = _gen()
    naive, cl = [], []
    for s in range(gen.SEED + 1, gen.SEED + 21):
        A, O = gen.generate(s)
        r = gen.placebo(A, O, reps=300, seed=s)
        naive.append(r["naive"])
        cl.append(r["cluster"])
    med_n, med_c = float(np.median(naive)), float(np.median(cl))
    assert med_n >= 0.40, f"медиана наивной {med_n}, значения {naive}"
    assert 0.02 <= med_c <= 0.10, f"медиана кластерной {med_c}, значения {cl}"


# ================================================================ INV-4: исполняемость ноутбука (slow)
RUNNER = r"""
import json, shutil, sys, tempfile, pathlib
from datetime import datetime
import nbformat
from nbclient import NotebookClient
src, out = sys.argv[1], sys.argv[2]
work = pathlib.Path(tempfile.mkdtemp())
dst = work / "P5"
shutil.copytree(src, dst)
def run(nb, tag):
    client = NotebookClient(nb, timeout=60, kernel_name="python3", allow_errors=True,
                            resources={"metadata": {"path": str(dst)}})
    client.execute()
    rows = []
    for c in nb.cells:
        if c.cell_type != "code":
            continue
        ex = c.get("metadata", {}).get("execution", {})
        t0, t1 = ex.get("iopub.execute_input"), ex.get("shell.execute_reply")
        dur = None
        if t0 and t1:
            dur = (datetime.fromisoformat(t1.replace("Z", "+00:00")) - datetime.fromisoformat(t0.replace("Z", "+00:00"))).total_seconds()
        errs = [{"ename": o.get("ename"), "evalue": o.get("evalue")} for o in c.get("outputs", [])
                if o.get("output_type") == "error"]
        rows.append({"id": c.get("id"), "dur": dur, "errors": errs})
    return rows
nb = nbformat.read(str(dst / "practice.ipynb"), as_version=4)
full = run(nb, "full")
stub = nbformat.read(str(dst / "practice.ipynb"), as_version=4)
stub.cells = [c for c in stub.cells if "solution" not in c.get("metadata", {}).get("tags", [])]
stubres = run(stub, "stub")
json.dump({"full": full, "stub": stubres}, open(out, "w", encoding="utf-8"), ensure_ascii=False)
shutil.rmtree(work, ignore_errors=True)
"""


@pytest.fixture(scope="module")
def nb_runs(tmp_path_factory):
    """Исполняет ноутбук (полный) и его копию без решений (заглушки) в подпроцессе: stdin=DEVNULL, таймаут 300 с."""
    out = tmp_path_factory.mktemp("nbrun") / "runs.json"
    proc = subprocess.run([sys.executable, "-I", "-c", RUNNER, str(P5), str(out)], capture_output=True,
                          text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=300)
    assert proc.returncode == 0, proc.stderr[-3000:]
    return json.loads(out.read_text(encoding="utf-8"))


@pytest.mark.slow
def test_inv_4_notebook_executes_without_errors(nb_runs):
    """INV-4: ноутбук исполняется без ошибок; ни одна ячейка > 60 с; весь ноутбук < 180 с; в assert-ячейках нет ошибок."""
    rows = nb_runs["full"]
    errs = [(r["id"], r["errors"]) for r in rows if r["errors"]]
    assert not errs, errs
    durs = [(r["id"], r["dur"]) for r in rows if r["dur"] is not None]
    assert durs, "нет времени исполнения в метаданных ячеек"
    long = [d for d in durs if d[1] > 60]
    assert not long, f"ячейки дольше 60 с: {long}"
    total = sum(d for _, d in durs)
    assert total < 180, f"весь ноутбук {total:.1f} с"
    for r in rows:
        if "AssertionError" in json.dumps(r["errors"], ensure_ascii=False):
            pytest.fail(f"AssertionError в ячейке {r['id']}")


@pytest.mark.slow
def test_inv_4_assignment_checks_fail_on_stubs(nb_runs):
    """Задания падают на заглушках: в копии без решений каждая ячейка «Проверка» (cell-007/012/017/022/031/036)
    завершается ошибкой, а не проходит. Пять «Проверок» падают с NotImplementedError на своей заглушке.
    «Проверка» блока 5 (cell-036) падает раньше: она берёт m_bar из ячейки блока 2 (cell-017), которая
    в копии без решений упала на заглушке, поэтому ошибка — NameError из-за зависимости, а не сам assert."""
    rows = {r["id"]: r for r in nb_runs["stub"]}
    for cid in ["cell-007", "cell-012", "cell-017", "cell-022", "cell-031"]:
        assert cid in rows, cid
        names = [e["ename"] for e in rows[cid]["errors"]]
        assert names == ["NotImplementedError"], (cid, rows[cid]["errors"])
    names = [e["ename"] for e in rows["cell-036"]["errors"]]
    assert names == ["NameError"] and "m_bar" in rows["cell-036"]["errors"][0]["evalue"], rows["cell-036"]["errors"]


# ================================================================ INV-5: числа markdown против выводов
def _clean_md(src):
    s = re.sub(r"\$\$.*?\$\$", " ", src, flags=re.S)
    s = re.sub(r"\$[^$\n]*\$", " ", s)
    s = re.sub(r"\]\(https?://[^)]*\)", "]", s)
    s = re.sub(r"<[^>]+>", " ", s)
    return s


DEC_RE = re.compile(r"(?<![\w.])\d+\.\d+(?![\w]|\.\d)")
INT_RE = re.compile(r"(?<![\w.,])\d+(?![\w.,])")


def _checked_md_cells(cells):
    """Markdown блоков 1–6 и эталона: от заголовка блока 1 (cells[9]) до «Итогов» (cells[44])."""
    return [(i, c) for i, c in enumerate(cells) if c["cell_type"] == "markdown" and 9 <= i <= 44]


def _block_of(cells, i):
    """Номер блока (1–6) по последнему заголовку «## N.» не позже ячейки i."""
    n = 0
    for j in range(i + 1):
        m = re.match(r"## (\d)\.", _src(cells[j]).lstrip()) if cells[j]["cell_type"] == "markdown" else None
        if m:
            n = int(m.group(1))
    return n


def _sources(cells, i):
    """Ячейки-источники для markdown i: все code-ячейки до i и code-ячейки того же блока после i
    (вывод, который текст описывает прямо перед ним, например квантили в блоке 3)."""
    blk = _block_of(cells, i)
    after = [x for j, x in enumerate(cells) if j > i and x["cell_type"] == "code" and _block_of(cells, j) == blk]
    return [x for x in cells[:i] if x["cell_type"] == "code"] + after


def test_inv_5_decimal_numbers_confirmed_by_named_cells():
    """INV-5: каждое десятичное число в markdown блоков 1–6 и эталона находится по значению в выводах
    ячеек-источников (tests/numcheck.py; источники — _sources: code-ячейки до и внутри того же блока);
    исключения — параметры постановки (0.05, 0.8, 0.6)."""
    cells = _cells()
    bad, total = [], 0
    for i, c in _checked_md_cells(cells):
        srcs = _sources(cells, i)
        for m in DEC_RE.finditer(_clean_md(_src(c))):
            tok = m.group(0)
            if tok in EXEMPT_DEC:
                continue
            total += 1
            if not numcheck.confirm(tok, srcs, DERIVS):
                bad.append((i, tok))
    assert total > 0
    assert not bad, f"непроверенные десятичные числа (ячейка, число): {bad}"


def test_inv_5_integers_at_least_10_confirmed_by_named_cells():
    """INV-5 (дополнение, не из буквы спеки): целые ≥ 10 в тех же ячейках (не параметры, не минуты блоков,
    не номера вопросов и заданий) тоже находятся в выводах. Результаты — в отчёте."""
    cells = _cells()
    bad, total = [], 0
    for i, c in _checked_md_cells(cells):
        srcs = _sources(cells, i)
        txt = DEC_RE.sub(" ", _clean_md(_src(c)))
        txt = re.sub(r"\(\d+ мин\)", " ", txt)
        txt = re.sub(r"\*\*\d\.", " ", txt)
        txt = re.sub(r"Задание \d", " ", txt)
        txt = re.sub(r"\(\d{4}\)", " ", txt)  # годы в ссылках на литературу
        for m in INT_RE.finditer(txt):
            tok = m.group(0)
            if int(tok) < 10 or tok in EXEMPT_INT:
                continue
            total += 1
            if not numcheck.confirm(tok, srcs, DERIVS):
                bad.append((i, tok))
    assert not bad, f"целые без подтверждения (ячейка, число): {bad}"


def test_inv_5_no_old_regex_in_markdown_and_no_p6():
    """INV-5: в markdown П5 (README и ноутбук) нет совпадений с OLD из test_B01; нет «П6», пока папки П6 нет."""
    md = README.read_text(encoding="utf-8") + "\n" + "\n".join(_src(c) for c in _cells() if c["cell_type"] == "markdown")
    assert not re.search(r"(?<![\d.])" + OLD + r"(?!\d)", md), re.search(r"(?<![\d.])" + OLD + r"(?!\d)", md)
    p6 = list((ROOT / "1. Дизайн и анализ экспериментов").glob("П6*"))
    if not p6:
        folder_text = (README.read_text(encoding="utf-8") + NB.read_text(encoding="utf-8")
                       + GEN.read_text(encoding="utf-8"))
        assert "П6" not in folder_text, "упоминание П6 в П5 до появления папки П6"


# ================================================================ INV-6: переходный учёт (R1)
# B13-P6: переходное состояние B13-P5 (PLANNED_PAIRS == {П6}, RESERVED_SEMINARS == {П6}) законно ушло вперёд, когда
# создан П6. По прецеденту Q31/V2 оно проверяется на ревизии последнего коммита «B13-P5:», меняющего файл
# (env B13P5_REV переопределяет), а инварианты самого П5 — и на ревизии, и на HEAD. Ожидание не ослаблено.
def _b13p5_rev(path):
    env = os.environ.get("B13P5_REV")
    if env:
        return env
    out = subprocess.run(["git", "log", "-n", "1", "--format=%H", "--grep=^B13-P5:", "--", path],
                         cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    assert out, f"нет коммита «B13-P5:», меняющего {path}"
    return out


def _git_show(rev, path):
    return subprocess.run(["git", "show", f"{rev}:{path}"], cwd=ROOT, capture_output=True, text=True,
                          check=True).stdout


def test_inv_6_hours_canon_transitional_state():
    """INV-6: на ревизии B13-P5 hours_canon.PAIRS['П5'] == 1; 'П5' не в PLANNED_PAIRS; 'П5' в SEMINARS;
    PLANNED_PAIRS == {'П6'}. На HEAD П5 по-прежнему 1 пара, не планируемый и в SEMINARS (B13-P6: П6 создан)."""
    ns = {}
    exec(_git_show(_b13p5_rev("tests/hours_canon.py"), "tests/hours_canon.py"), ns)
    for canon in (ns, vars(hours_canon)):
        assert canon["PAIRS"]["П5"] == 1
        assert "П5" not in canon["PLANNED_PAIRS"]
        assert "П5" in canon["SEMINARS"]
    assert set(ns["PLANNED_PAIRS"]) == {"П6"}, ns["PLANNED_PAIRS"]


def test_inv_6_course_readme_row_m5_and_objem():
    """INV-6: в README курса строка П5 (ENV-56a: «| № | Материал | Уровень | Опирается на | Время (ч) |»):
    продвинутый, опора 12 по решению формана 1, 1.5 ч; тема «Сложные единицы рандомизации» в порядке —
    «11 → 12 → П3 → П5» (подстрока «Рекомендуемого порядка»); строка «Объём» равна канону."""
    lines = COURSE_README.read_text(encoding="utf-8").splitlines()
    rows = [l.strip() for l in lines if l.startswith("| П5 |")]
    assert len(rows) == 1, rows
    cells = [c.strip() for c in rows[0].strip("|").split("|")]
    assert len(cells) == 5, cells
    assert cells[1] == "[П5. Кластерные AB тесты на практике](<П5. Кластерные AB тесты на практике/>)", cells[1]
    assert cells[2] == "продвинутый" and cells[3] == "12" and cells[4] == "1.5", cells
    rec = [l for l in lines if l.startswith("Рекомендуемый порядок:")]
    assert len(rec) == 1 and "11 → 12 → П3 → П5" in rec[0], rec
    objem = [ln for ln in lines if ln.startswith("**Объём:**")]
    assert objem == [hours_canon.OBJEM_LINE], objem


def test_inv_6_plan_row_hours_dependency_status():
    """INV-6: в PLAN.md одна строка «| I.П5 |»: время 1.5, «Опирается на» I.12 (решение формана 1), статус ✅."""
    rows = [ln for ln in PLAN.read_text(encoding="utf-8").splitlines() if ln.startswith("| I.П5 |")]
    assert len(rows) == 1, rows
    cols = [c.strip() for c in rows[0].strip().strip("|").split("|")]
    assert cols[3] == "1.5", cols
    assert cols[4] == "I.12", cols
    assert cols[-1] == "✅", cols
    assert "11 → 12 → П3 → П5" in PLAN.read_text(encoding="utf-8").splitlines()


def _reserved(text):
    tree = ast.parse(text)
    return [n.value for n in tree.body
            if isinstance(n, ast.Assign) and any(getattr(t, "id", None) == "RESERVED_SEMINARS" for t in n.targets)]


def test_inv_6_reserved_seminars_is_p6():
    """INV-6: на ревизии B13-P5 RESERVED_SEMINARS в test_meta_structure.py == {'П6'} (смена ожидаемого состояния, R1);
    на HEAD П5 не зарезервирован (B13-P6: П6 создан, резерв пуст)."""
    rel = "tests/test_meta_structure.py"
    vals = [ast.literal_eval(v) for v in _reserved(_git_show(_b13p5_rev(rel), rel))]
    assert vals == [{"П6"}], vals
    head = _reserved(META.read_text(encoding="utf-8"))
    assert len(head) == 1, head
    head_val = set() if ast.unparse(head[0]) == "set()" else ast.literal_eval(head[0])
    assert "П5" not in head_val, head_val


# ================================================================ ADR 0031 и ADR 0004 (бриф формана; не INV спеки)
def test_adr_0031_exists_with_decisions_d1_d5():
    """ADR 0031: файл есть, статус «принято», решения D1–D5, опора 12 по мандату, переходный учёт (D4)."""
    text = ADR31.read_text(encoding="utf-8")
    assert "**Статус:** принято" in text
    for d in ["D1.", "D2.", "D3.", "D4.", "D5."]:
        assert f"**{d}" in text, d
    assert "опора 12" in text or "Опора 12" in text
    assert "hours_canon" in text


def test_adr_0004_revision_and_m5_order():
    """ADR 0004: таблица M5 = «11 → 12 → П3 → П5»; раздел «Ревизия «B13-P5»» с новым правилом порядка;
    в «Планируемых местах» нет П5. Смена ожидаемого состояния — B13h: «П6 — в M6 есть в списке» проверяется на
    ревизии B13-P5 (прецедент Q31/V2), на HEAD — «нет П6 в списке»."""
    lines = ADR4.read_text(encoding="utf-8").splitlines()
    assert "| M5 | Сложные единицы рандомизации | 11 → 12 → П3 → П5 |" in lines
    assert any(ln.startswith("### Ревизия «B13-P5»") for ln in lines)

    def planned_of(text):
        ls = text.splitlines()
        start = ls.index("### Планируемые места будущих семинаров")
        end = next(i for i in range(start + 1, len(ls)) if ls[i].startswith("#"))
        return [ln for ln in ls[start:end] if ln.startswith("- ")]

    rev_planned = planned_of(_git_show(_b13p5_rev("docs/decisions/0004-learning-order.md"),
                                       "docs/decisions/0004-learning-order.md"))
    assert any(ln.startswith("- П6 — в M6") for ln in rev_planned), rev_planned
    assert not any(ln.startswith("- П5") for ln in rev_planned), rev_planned
    planned = planned_of(ADR4.read_text(encoding="utf-8"))
    assert not any(ln.startswith("- П5") for ln in planned), planned
    assert not any(ln.startswith("- П6") for ln in planned), planned


# ================================================================ Круг 2 (ревьюер B13-P5, D1–D2; коммит 0bf2947)
# D1: предел MDE при удлинении и «MDE сейчас» для одного метода (OLS по заказам) — одна формула семейства DE_unequal
#     (поправка 1 + CV²). Подмена предела на предел для равных размеров (1.62) — красный.
# D2: план «До данных» и эталон относятся к основному методу — t-тесту по средним дарксторов; числа 56 и 1.67 — по значению.
D1_OLS_OUT = re.compile(r"OLS по заказам: MDE при 20 дарксторах на группу ([\d.]+) мин; "
                        r"предел при удлинении \(тот же CV\) ([\d.]+) мин")
D1_AGG_OUT = re.compile(r"t-тест по средним дарксторов \(основной\): дарксторов на группу для MDE 1 мин (\d+); "
                        r"MDE при 20 на группу ([\d.]+) мин; предел при удлинении ([\d.]+) мин")
D1_OLS_TXT = re.compile(r"среднего по заказам упирается в предел ([\d.]+) мин")
D1_AGG_TXT = re.compile(r"теста по средним — в ([\d.]+) мин")
D2_NEED_TXT = re.compile(r"нужно около (\d+) дарксторов на группу")
D2_MDE_TXT = re.compile(r"только ускорение от ([\d.]+) мин")


def _cell_text(cells, cid):
    for c in cells:
        if c.get("id") == cid:
            return _src(c)
    raise AssertionError(f"нет ячейки {cid}")


def _stream_of(cells, cid):
    for c in cells:
        if c.get("id") == cid:
            return "".join("".join(o["text"]) if isinstance(o["text"], list) else o["text"]
                           for o in c.get("outputs", []) if o.get("output_type") == "stream")
    raise AssertionError(f"нет ячейки {cid}")


def _rec_mde():
    """Пересчёт из data/orders.csv и truth.csv: σ (ddof=1, как в ячейке), CV (ddof=0), ρ = 0.05, z для α = 0.05, мощность 0.8."""
    O = pd.read_csv(DATA / "orders.csv")
    sizes = O.groupby("store_id").size().astype(float)
    m = sizes.mean()
    cv = sizes.std(ddof=0) / m
    sigma = O["delivery_min"].std()
    rho = ICC
    z = stats.norm.ppf(1 - ALPHA / 2) + stats.norm.ppf(0.8)
    de_un = 1 + ((1 + cv ** 2) * m - 1) * rho
    var_store = sigma ** 2 * (rho + (1 - rho) * (1 / sizes).mean())  # дисперсия среднего даркстора
    return {
        "ols_now": z * math.sqrt(2 * sigma ** 2 * de_un / (20 * m)),        # OLS по заказам, 20 на группу
        "ols_lim": z * math.sqrt(2 * sigma ** 2 * rho * (1 + cv ** 2) / 20),  # тот же метод, предел при удлинении
        "eq_lim": z * math.sqrt(2 * sigma ** 2 * rho / 20),                  # предел для РАВНЫХ размеров (неверен для OLS)
        "agg_now": z * math.sqrt(2 * var_store / 20),                        # t по средним дарксторов, 20 на группу
        "agg_lim": z * math.sqrt(2 * sigma ** 2 * rho / 20),                 # предел t по средним при удлинении
        "need_agg": math.ceil(z ** 2 * 2 * var_store / 1.0 ** 2),            # дарксторов на группу для MDE 1 мин
    }


def _d1_problems(cells):
    """Список расхождений D1 между выводом cell-036, текстом cell-037 и пересчётом. Пусто — всё сходится."""
    probs = []
    out = _stream_of(cells, "cell-036")
    txt = _cell_text(cells, "cell-037")
    rec = _rec_mde()
    m_o, m_a = D1_OLS_OUT.search(out), D1_AGG_OUT.search(out)
    if not m_o or not m_a:
        return ["в выводе cell-036 нет строк OLS (MDE сейчас + предел с (1+CV²)) или агрегата"]
    tol = 0.005 + 1e-9
    if abs(float(m_o.group(1)) - rec["ols_now"]) > tol:
        probs.append(f"OLS MDE сейчас: вывод {m_o.group(1)}, пересчёт {rec['ols_now']:.4f}")
    if abs(float(m_o.group(2)) - rec["ols_lim"]) > tol:
        probs.append(f"OLS предел при удлинении: вывод {m_o.group(2)}, пересчёт (1+CV²) {rec['ols_lim']:.4f}")
    if abs(float(m_o.group(2)) - rec["eq_lim"]) <= tol:
        probs.append("OLS предел совпал с пределом для равных размеров (без (1+CV²))")
    if abs(float(m_a.group(2)) - rec["agg_now"]) > tol:
        probs.append(f"агрегат MDE сейчас: вывод {m_a.group(2)}, пересчёт {rec['agg_now']:.4f}")
    if abs(float(m_a.group(3)) - rec["agg_lim"]) > tol:
        probs.append(f"агрегат предел: вывод {m_a.group(3)}, пересчёт {rec['agg_lim']:.4f}")
    t_o, t_a = D1_OLS_TXT.search(txt), D1_AGG_TXT.search(txt)
    if not t_o or abs(float(t_o.group(1)) - rec["ols_lim"]) > tol:
        probs.append(f"текст cell-037, предел OLS: {t_o.group(1) if t_o else None}, должен быть {rec['ols_lim']:.2f} (1+CV²)")
    if not t_a or abs(float(t_a.group(1)) - rec["agg_lim"]) > tol:
        probs.append(f"текст cell-037, предел агрегата: {t_a.group(1) if t_a else None}, должен быть {rec['agg_lim']:.2f}")
    return probs


def _d2_problems(cells):
    """Список расхождений D2: «План до данных» (cell-001) и эталон (cell-043) — про t-тест по средним дарксторов."""
    probs = []
    plan = next((p for p in _cell_text(cells, "cell-001").split("\n\n") if p.startswith("**План до данных.**")), "")
    if "t-тест по средним дарксторов" not in plan:
        probs.append("«План до данных» не называет t-тест по средним дарксторов основным методом")
    out = _stream_of(cells, "cell-036")
    m_a = D1_AGG_OUT.search(out)
    rec = _rec_mde()
    tol = 0.005 + 1e-9
    if not m_a:
        probs.append("в выводе cell-036 нет строки t-теста по средним")
    else:
        if int(m_a.group(1)) != rec["need_agg"]:
            probs.append(f"дарксторов на группу для t по средним: вывод {m_a.group(1)}, пересчёт {rec['need_agg']}")
        if abs(float(m_a.group(2)) - rec["agg_now"]) > tol:
            probs.append(f"MDE t по средним при 20 на группу: вывод {m_a.group(2)}, пересчёт {rec['agg_now']:.4f}")
    eth = _cell_text(cells, "cell-043")
    mn, mm = D2_NEED_TXT.search(eth), D2_MDE_TXT.search(eth)
    if not mn or not mm:
        probs.append("в эталоне нет фраз «только ускорение от X мин» и «нужно около N дарксторов на группу»")
    else:
        if int(mn.group(1)) != rec["need_agg"]:
            probs.append(f"эталон: около {mn.group(1)} дарксторов, пересчёт {rec['need_agg']}")
        if abs(float(mm.group(1)) - rec["agg_now"]) > tol:
            probs.append(f"эталон: MDE {mm.group(1)}, пересчёт {rec['agg_now']:.4f}")
    return probs


def _mutated(cells, cid, old, new):
    """Копия ячеек с заменой old -> new в ячейке cid (для детекторов)."""
    import copy
    cs = copy.deepcopy(cells)
    for c in cs:
        if c.get("id") == cid:
            s = _src(c)
            assert old in s, (cid, old)
            c["source"] = s.replace(old, new, 1)
    return cs


def test_inv_5_d1_mde_limit_and_now_same_formula_family():
    """D1 (ревьюер): OLS по заказам — «MDE сейчас» 1.93 и предел при удлинении 1.90 одной формулой (с (1+CV²));
    агрегат — 1.67 и 1.62; текст cell-037 называет те же пределы. Пересчёт из orders.csv и truth.csv."""
    cells = _cells()
    assert _d1_problems(cells) == []


def test_inv_5_d1_detector_equal_size_limit_is_red():
    """Детектор D1: подмена предела OLS на предел для равных размеров (1.62) в тексте cell-037 — красный."""
    cells = _cells()
    rec = _rec_mde()
    mut = _mutated(cells, "cell-037", "упирается в предел %.2f мин" % rec["ols_lim"],
                   "упирается в предел %.2f мин" % rec["eq_lim"])
    assert _d1_problems(mut), "детектор D1 не покраснел на подмене 1.90 → предел для равных размеров"


def test_inv_5_d2_plan_is_agg_method_values_by_value():
    """D2 (ревьюер): «План до данных» относится к t-тесту по средним дарксторов; 56 дарксторов на группу и MDE 1.67 —
    по значению из вывода cell-036 (пересчёт из данных); эталон «нужно около 56 ... от 1.67 мин» сходится."""
    assert _d2_problems(_cells()) == []


def test_inv_5_d2_detector_mutants_are_red():
    """Детекторы D2: план, назвавший OLS основным методом, и эталон с 75 вместо 56 — красные."""
    cells = _cells()
    m1 = _mutated(cells, "cell-001", "t-тест по средним дарксторов: он оценивает",
                  "OLS по заказам: он оценивает")
    assert _d2_problems(m1), "детектор D2 не покраснел на плане с OLS основным методом"
    m2 = _mutated(cells, "cell-043", "нужно около 56 дарксторов", "нужно около 75 дарксторов")
    assert _d2_problems(m2), "детектор D2 не покраснел на эталоне с 75 вместо 56"
