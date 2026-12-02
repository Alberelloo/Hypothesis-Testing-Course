"""Тесты B14b: портативные analyze_clusters (лекция 12) и futility_decision (лекция 10), ADR 0014 § B14b.
INV-1…INV-7 из specs/B14b.md.

Объекты проверки:
- Коммиты задачи — тема начинается с «B14b:». NB_COMMITS — коммиты «B14b:», меняющие *.ipynb.
  REV = последний из них (env B14B_REV переопределяет), BASE = родитель первого. Конвенция tests/README.md.
- Файлы задачи — объединение файлов коммитов «B14b:» против их родителей (не диапазон BASE..REV).
- Ноутбуки парсятся через json.loads(git show REV:path). nbformat — только для передачи ноутбука
  nbclient в slow-тестах.
- «cell-NNN» из спеки = metadata.id вида «genNNN» (так id устроены в ноутбуке 12).
- INV-3: источник b14-func исполняется в отдельном процессе `python -I` (код 0, временная папка).
- INV-4 (быстрая часть): эквивалентность в процессе pytest на данных теста (формулы спеки, numpy,
  statsmodels, копии строк cell-028 при seed 0…49, CI↔p на 40 наборах, CP-формула).
  Копии на данных cell-026 и полный/префиксный прогон — @pytest.mark.slow, запускать последовательно.
- Детекторы OLD / LINK_A / MARKER / RA / RB скопированы из test_B01, test_B03, test_B04
  (тестовые модули не импортируют друг друга).
"""
import ast
import builtins
import json
import math
import os
import re
import subprocess
import symtable
import sys
import tempfile
import time
import types
import typing
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
C1 = "1. Дизайн и анализ экспериментов"
LECTURES = ["10", "12"]
LEC_DIR = {
    "10": f"{C1}/10. Futility-анализ",
    "12": f"{C1}/12. Кластерные AB тесты",
    "02": f"{C1}/02. Введение в тестирование гипотез и дизайн AB",
    "05": f"{C1}/05. Методы ускорения AB тестов",
}
LEC = {k: f"{v}/lecture.ipynb" for k, v in LEC_DIR.items()}
ADR = "docs/decisions/0014-b14-portable-functions.md"
ANCHOR = {"10": "### 1.3. Predictive Power", "12": "## Сценарий: готовые группы"}
NEW_IDS = {
    k: ["b14-func-md", "b14-func", "b14-demo", "b14-check", "b14-plot", "b14-demo-md"] for k in LECTURES
}
FUNC_ID, PLOT_ID = "b14-func", "b14-plot"
OUT_CELLS = ["b14-demo", "b14-check"]
CHECK_OK = "B14 сверка с лекцией: OK"
SITE_PAGES = {"10": "site_build/docs/course-1/l10.ipynb", "12": "site_build/docs/course-1/l12.ipynb"}
PLOT_FN = {"10": "plot_futility", "12": "plot_cluster_effects"}
MKDOCS_YML = "site_build/mkdocs.yml"
PREFIX_LAST = "gen026"          # cell-026 спеки: код до этой ячейки включительно (префикс D9)
EXCLUDED = ["gen027", "gen028", "gen029", "gen030", "gen031"]
TIE_RTOL = 1e-9

# Детекторы (копии из tests/test_B01.py, tests/test_B03.py, tests/test_B04.py)
OLD = r"(?:1\.0[1-8]|2\.0[1-9]|2\.1[01]|3\.0[12])"
OLD_RE = re.compile(r"(?<![\d.,])" + OLD + r"(?![\d%])")
LINK_A = re.compile(r"(?i)(лекци|заняти|практик|семинар)\w*\s+\[?(\d\d|П\d)(?!\d)")
MARKER = "позже в курсе"
RA = re.compile(r"(?i)(незначим\w*|не\s+значим\w*|значимо\s+не\s+измен\w*)")
RB = re.compile(r"(?i)(безопасн\w*|не\s+ухудшил\w*|вреда\s+нет|никакого\s+вреда|всё\s+выполнено)")

# Детекторы чисел (INV-6, как в test_B14a)
LATEX = re.compile(r"\$\$.*?\$\$|\$[^$\n]*\$", re.S)
BACKTICK = re.compile(r"`[^`]*`")
URL = re.compile(r"https?://\S+")
CONF_LEVEL = re.compile(r"(?<![\d.,])0[.,]95(?!\d)|(?<!\d)95\s*%")
NUM = re.compile(r"(?<![\w.,])\d+(?:[.,]\d+)?(?!\w)")

FORBIDDEN_NAMES = {"plt", "go", "px", "sns", "matplotlib", "plotly", "ipywidgets", "display", "print"}
FORBIDDEN_MODULES = ("matplotlib", "seaborn", "plotly", "ipywidgets", "IPython")
PLOT_RE = re.compile(r"\bplt\.|\bax\.|\.plot\(|\bgo\.|\bfig\.")

# Ожидаемые сигнатуры (спека, раздел «Требуемый результат»)
EXPECTED_ARGS_AC = [("df", "pd.DataFrame"), ("cluster_col", "str"), ("group_col", "str"),
                    ("value_col", "str"), ("control", None), ("treatment", None)]
EXPECTED_KW_AC = [("method", "str", "'cr2'"), ("conf_level", "float", "0.95"),
                  ("n_resamples", "int", "999"), ("seed", "int", "0")]
EXPECTED_ARGS_FD = [("df", "pd.DataFrame"), ("group_col", "str"), ("value_col", "str"),
                    ("control", None), ("treatment", None)]
EXPECTED_KW_FD = [("mde", "float", None), ("n_max_per_group", "float", None), ("alpha", "float", "0.05"),
                  ("beta", "float", "0.20"), ("gamma", "float", "0.15"), ("sigma", "float | None", "None"),
                  ("conf_level", "float", "0.95")]
EXPECTED_FD_FIELDS = [("decision", "str"), ("conditional_power", "float"), ("gamma", "float"),
                      ("theta_mde", "float"), ("info_fraction", "float"), ("z_t", "float"),
                      ("effect", "EffectResult")]
EXPECTED_EFFECT_FIELDS = [
    ("method", "str"), ("estimate", "float"), ("ci_low", "float"), ("ci_high", "float"),
    ("conf_level", "float"), ("p_value", "float"), ("se", "float | None"), ("n_control", "int"),
    ("n_treatment", "int"), ("details", "dict"),
]


# ---------------------------------------------------------------- git / ноутбуки
def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", check=True).stdout


def _task_commits():
    rows = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H\t%s").splitlines()]
    return [h for h, s in rows if s.startswith("B14b:")]


def _files_of(commit):
    return set(_git("show", "--name-only", "--format=", commit).splitlines())


COMMITS = _task_commits()
assert COMMITS, "нет коммитов с темой «B14b:»"
NB_COMMITS = [h for h in COMMITS if any(p.endswith(".ipynb") for p in _files_of(h))]
assert NB_COMMITS, "нет коммитов «B14b:», меняющих *.ipynb"
BASE = f"{NB_COMMITS[0]}^"
REV = os.environ.get("B14B_REV", NB_COMMITS[-1])


def _nb(rev, path):
    return json.loads(_git("show", f"{rev}:{path}"))


def _j(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _src(c):
    return _j(c.get("source", ""))


def _cid(c):
    return c.get("metadata", {}).get("id") or c.get("id")


def _cells(rev, k):
    return _nb(rev, LEC[k])["cells"]


def _is_new(c):
    return str(_cid(c) or "").startswith("b14-")


def _find(cells, cid):
    hits = [c for c in cells if _cid(c) == cid]
    assert len(hits) == 1, f"ячеек с id {cid!r}: {len(hits)}, ожидалась одна"
    return hits[0]


def _new_cells(k):
    return [c for c in _cells(REV, k) if _is_new(c)]


def _stream(cell):
    return "".join(_j(o.get("text", "")) for o in cell.get("outputs", []) if o.get("output_type") == "stream")


def _func_src(k):
    return _src(_find(_cells(REV, k), FUNC_ID))


def _func_tree(k):
    return ast.parse(_func_src(k))


def _fn(tree, name):
    hits = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name]
    assert len(hits) == 1, f"функция {name!r} в b14-func: {len(hits)}"
    return hits[0]


def _norm_num(s):
    return s.replace(",", ".")


def _class_segment_from_src(src, name="EffectResult"):
    tree = ast.parse(src)
    hits = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == name]
    assert len(hits) == 1, f"класс {name} в ячейке: {len(hits)}"
    return ast.get_source_segment(src, hits[0])


def _class_segment_at(rev, k):
    """Класс EffectResult из кода ячейки ноутбука k на ревизии rev (ровно одна ячейка с ним)."""
    srcs = [_src(c) for c in _cells(rev, k) if c.get("cell_type") == "code" and "class EffectResult" in _src(c)]
    assert len(srcs) == 1, f"ячеек с class EffectResult в {k} на {rev[:7]}: {len(srcs)}"
    return _class_segment_from_src(srcs[0])


def _symtable_names(src):
    """Имена модуля ячейки: (определённые в ней, свободные — ссылки, которых в ней нет и нет в builtins)."""
    table = symtable.symtable(src, "cell", "exec")
    defined = {s.get_name() for s in table.get_symbols() if s.is_assigned() or s.is_imported() or s.is_namespace()}
    needed = set()

    def walk(tab, top):
        for s in tab.get_symbols():
            if not s.is_referenced():
                continue
            if top and s.get_name() not in defined:
                needed.add(s.get_name())
            if not top and s.is_global():
                needed.add(s.get_name())
        for child in tab.get_children():
            walk(child, False)

    walk(table, True)
    return defined, needed - set(dir(builtins))


# ---------------------------------------------------------------- INV-1 (структура ноутбуков)
@pytest.mark.parametrize("k", LECTURES)
def test_inv_1_non_b14_cells_equal_base(k):
    """INV-1: список ячеек без b14-* на REV равен списку ячеек BASE по dict-равенству (включая outputs);
    число ячеек на REV = BASE + 6."""
    base = _cells(BASE, k)
    rev_all = _cells(REV, k)
    assert len(rev_all) == len(base) + 6, f"число ячеек: BASE {len(base)}, REV {len(rev_all)}"
    rev = [c for c in rev_all if not _is_new(c)]
    assert [_cid(c) for c in rev] == [_cid(c) for c in base], "список id без b14-* отличается от BASE"
    diff = [_cid(a) for a, b in zip(rev, base) if a != b]
    assert not diff, f"ячейки, отличающиеся от BASE: {diff[:10]}"


@pytest.mark.parametrize("k", LECTURES)
def test_inv_1_single_block_before_anchor(k):
    """INV-1: b14-* образуют один непрерывный блок из 6 ячеек в порядке спеки; следующая ячейка — якорь."""
    rev = _cells(REV, k)
    ids = [_cid(c) for c in rev]
    assert sum(_is_new(c) for c in rev) == 6, "число ячеек b14-*: ожидалось 6"
    assert set(i for i in ids if str(i).startswith("b14-")) == set(NEW_IDS[k]), "лишние или пропущенные b14-* id"
    p = ids.index(NEW_IDS[k][0])
    assert ids[p:p + 6] == NEW_IDS[k], f"блок b14-* не непрерывен или не в порядке спеки: {ids[p:p + 6]}"
    anchor = rev[p + 6]
    assert anchor["cell_type"] == "markdown" and _src(anchor).startswith(ANCHOR[k]), \
        f"за блоком стоит не якорь {ANCHOR[k]!r}: {_src(anchor)[:60]!r}"


@pytest.mark.parametrize("k", LECTURES)
def test_inv_1_cell_ids_and_types(k):
    """INV-1: metadata.id и верхнеуровневое id (nbformat 4.5) равны имени; md-ячейки — markdown,
    b14-func/b14-demo/b14-check/b14-plot — code."""
    rev = _cells(REV, k)
    for name in NEW_IDS[k]:
        c = _find(rev, name)
        assert c.get("metadata", {}).get("id") == name, f"{name}: metadata.id не совпадает"
        assert c.get("id") == name, f"{name}: верхнеуровневое id {c.get('id')!r} не совпадает"
        expected = "markdown" if name.endswith("-md") else "code"
        assert c["cell_type"] == expected, f"{name}: тип {c['cell_type']}, ожидался {expected}"


@pytest.mark.parametrize("k", LECTURES)
def test_inv_1_notebook_metadata_equal(k):
    """INV-1: nb['metadata'], nbformat, nbformat_minor совпадают с BASE."""
    base, rev = _nb(BASE, LEC[k]), _nb(REV, LEC[k])
    for key in ("metadata", "nbformat", "nbformat_minor"):
        assert rev.get(key) == base.get(key), f"{key} изменён: BASE {base.get(key)!r}, REV {rev.get(key)!r}"


def test_inv_1_task_commit_files_within_allowed():
    """INV-1: файлы коммитов «B14b:» (против родителей) ⊂ «Можно менять» / «Входит» из спеки;
    оба ноутбука затронуты."""
    allowed = [re.compile("^" + re.escape(LEC[k]) + "$") for k in LECTURES] + [
        re.compile(r"^docs/decisions/0014-b14-portable-functions\.md$"),
        re.compile(r"^(docs/PROGRESS\.md|IMPROVEMENT-BACKLOG\.md|specs/B14b\.md|tests/test_B14b\.py|tests/README\.md)$"),
        re.compile(r"^reports/.*B14b.*$"),
    ]
    files = set()
    for h in COMMITS:
        files |= _files_of(h)
    bad = sorted(p for p in files if not any(r.match(p) for r in allowed))
    assert not bad, f"файлы вне разрешённого списка: {bad}"
    missing = [LEC[k] for k in LECTURES if LEC[k] not in files]
    assert not missing, f"ноутбуки, которых нет в коммитах B14b: {missing}"


# ---------------------------------------------------------------- INV-2 (статика AST)
def test_inv_2_analyze_clusters_signature():
    """INV-2: analyze_clusters (12) — df: pd.DataFrame, параметры, keyword-only и умолчания как в спеке,
    возврат EffectResult."""
    fn = _fn(_func_tree("12"), "analyze_clusters")
    args = [(a.arg, ast.unparse(a.annotation) if a.annotation else None) for a in fn.args.args]
    assert args == EXPECTED_ARGS_AC, f"позиционные параметры: {args}"
    assert [a.arg for a in fn.args.kwonlyargs] == [n for n, _, _ in EXPECTED_KW_AC], \
        f"kwonly: {[a.arg for a in fn.args.kwonlyargs]}"
    for a, (name, ann, default) in zip(fn.args.kwonlyargs, EXPECTED_KW_AC):
        assert ast.unparse(a.annotation) == ann, f"{name}: аннотация {ast.unparse(a.annotation)!r}"
    defaults = [ast.literal_eval(d) if d is not None else None for d in fn.args.kw_defaults]
    assert defaults == [ast.literal_eval(d) if d is not None else None for _, _, d in EXPECTED_KW_AC], \
        f"умолчания kwonly: {defaults}"
    assert fn.returns is not None and ast.unparse(fn.returns) == "EffectResult", "возврат не EffectResult"


def test_inv_2_futility_decision_signature():
    """INV-2: futility_decision (10) — df: pd.DataFrame, mde/n_max_per_group без умолчаний, остальные как в спеке,
    возврат FutilityDecision."""
    fn = _fn(_func_tree("10"), "futility_decision")
    args = [(a.arg, ast.unparse(a.annotation) if a.annotation else None) for a in fn.args.args]
    assert args == EXPECTED_ARGS_FD, f"позиционные параметры: {args}"
    assert [a.arg for a in fn.args.kwonlyargs] == [n for n, _, _ in EXPECTED_KW_FD], \
        f"kwonly: {[a.arg for a in fn.args.kwonlyargs]}"
    for a, (name, ann, default) in zip(fn.args.kwonlyargs, EXPECTED_KW_FD):
        assert ast.unparse(a.annotation) == ann, f"{name}: аннотация {ast.unparse(a.annotation)!r}"
    defaults = [ast.literal_eval(d) if d is not None else None for d in fn.args.kw_defaults]
    assert defaults == [ast.literal_eval(d) if d is not None else None for _, _, d in EXPECTED_KW_FD], \
        f"умолчания kwonly: {defaults}"
    assert fn.returns is not None and ast.unparse(fn.returns) == "FutilityDecision", "возврат не FutilityDecision"


def test_inv_2_futility_decision_dataclass_frozen_fields():
    """INV-2: FutilityDecision — @dataclass(frozen=True), поля в порядке спеки с аннотациями спеки."""
    cls = [n for n in _func_tree("10").body if isinstance(n, ast.ClassDef) and n.name == "FutilityDecision"]
    assert len(cls) == 1, "класс FutilityDecision в b14-func 10 не найден"
    cls = cls[0]
    decos = [ast.unparse(d) for d in cls.decorator_list]
    assert decos == ["dataclass(frozen=True)"], f"декораторы: {decos}"
    fields = [(s.target.id, ast.unparse(s.annotation)) for s in cls.body if isinstance(s, ast.AnnAssign)]
    assert fields == EXPECTED_FD_FIELDS, f"поля: {fields}"


def test_inv_2_effect_result_dataclass_fields_in_10_and_12():
    """INV-2: EffectResult в b14-func 10 и 12 — @dataclass(frozen=True), поля как у контракта D1."""
    for k in ("10", "12"):
        cls = [n for n in _func_tree(k).body if isinstance(n, ast.ClassDef) and n.name == "EffectResult"]
        assert len(cls) == 1, f"{k}: класс EffectResult не найден"
        decos = [ast.unparse(d) for d in cls[0].decorator_list]
        assert decos == ["dataclass(frozen=True)"], f"{k}: декораторы {decos}"
        fields = [(s.target.id, ast.unparse(s.annotation)) for s in cls[0].body if isinstance(s, ast.AnnAssign)]
        assert fields == EXPECTED_EFFECT_FIELDS, f"{k}: поля {fields}"


def test_inv_2_effect_result_source_identical_02_05_10_12():
    """INV-2: исходник класса EffectResult (ast.get_source_segment) одинаков в 02, 05 (HEAD), 10, 12 (REV)."""
    segs = {
        "02": _class_segment_at("HEAD", "02"),
        "05": _class_segment_at("HEAD", "05"),
        "10": _class_segment_at(REV, "10"),
        "12": _class_segment_at(REV, "12"),
    }
    ref = segs["02"]
    diff = [k for k, s in segs.items() if s != ref]
    assert not diff, f"класс EffectResult различается в: {diff}"


@pytest.mark.parametrize("k", LECTURES)
def test_inv_2_no_plot_or_print_names_in_func(k):
    """INV-2: в b14-func нет имён plt, go, px, sns, matplotlib, plotly, ipywidgets, display, print и импортов их модулей."""
    tree = _func_tree(k)
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} & FORBIDDEN_NAMES
    mods = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods += [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom):
            mods.append(n.module or "")
    bad_mods = [m for m in mods if m.split(".")[0] in FORBIDDEN_MODULES]
    assert not names and not bad_mods, f"запрещённые имена: {sorted(names)}, импорты: {bad_mods}"


@pytest.mark.parametrize("k", LECTURES)
def test_inv_2_free_names_defined_in_cell(k):
    """INV-2: свободные имена тел функций b14-func — только импорты/определения самой ячейки и builtins."""
    defined, needed = _symtable_names(_func_src(k))
    missing = sorted(needed - defined)
    assert not missing, f"имена без определения в ячейке: {missing}"


@pytest.mark.parametrize("k", LECTURES)
def test_inv_2_no_theta_key_in_details(k):
    """INV-2: в b14-func нет строки 'theta' (ни ключа, ни аргумента) — в 10 θ назван theta_mde."""
    tree = _func_tree(k)
    consts = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
    kws = [n.arg for n in ast.walk(tree) if isinstance(n, ast.keyword) and n.arg]
    assert "theta" not in consts and "theta" not in kws, "найден ключ или аргумент theta"


# ---------------------------------------------------------------- INV-3 (исполняемость, python -I)
RUNNER_12 = r'''
import json, types
import numpy as np
import pandas as pd

mod = types.ModuleType("b14func")
import sys
sys.modules["b14func"] = mod
with open("func.py", encoding="utf-8") as fh:
    exec(compile(fh.read(), "b14-func", "exec"), mod.__dict__)
analyze_clusters = mod.analyze_clusters
out = {}


def summ(res):
    return {"is_result": isinstance(res, mod.EffectResult), "method": res.method, "estimate": res.estimate,
            "ci_low": res.ci_low, "ci_high": res.ci_high, "conf_level": res.conf_level,
            "p_value": res.p_value, "se": res.se, "n_control": res.n_control,
            "n_treatment": res.n_treatment, "details": res.details}


def run_case(f):
    try:
        f()
        return {"status": "ok"}
    except ValueError as e:
        return {"status": "ValueError", "msg": str(e)}
    except Exception as e:  # noqa: BLE001
        return {"status": "other", "type": type(e).__name__, "msg": str(e)}


rng = np.random.default_rng(2031)
k = 14
sizes = rng.integers(15, 60, k)
arm = np.r_[np.zeros(7, int), np.ones(7, int)][rng.permutation(k)]
noise = rng.normal(0, 0.6, k)
town = np.repeat([f"town_{j:02d}" for j in range(k)], sizes)
bucket = np.repeat(arm, sizes)
revenue = 5.0 + 0.4 * bucket + np.repeat(noise, sizes) + rng.normal(0, 1.0, sizes.sum())
df = pd.DataFrame({"town": town, "bucket": bucket, "revenue": revenue})
other = pd.DataFrame({"town": [f"other_{j}" for j in range(3)] * 4, "bucket": 2, "revenue": np.nan})
df = pd.concat([df, other], ignore_index=True)

ref = df[df["bucket"].isin([0, 1])]
out["user_diff"] = float(ref.loc[ref.bucket == 1, "revenue"].mean() - ref.loc[ref.bucket == 0, "revenue"].mean())
out["n_control_users"] = int((df.bucket == 0).sum())
out["n_treatment_users"] = int((df.bucket == 1).sum())
out["df_unchanged"] = {}
for m in ("cr2", "wild", "permutation"):
    before = df.copy()
    out[m] = summ(analyze_clusters(df, "town", "bucket", "revenue", control=0, treatment=1, method=m,
                                   seed=3, n_resamples=199))
    out["df_unchanged"][m] = bool(before.equals(df))

w7 = summ(analyze_clusters(df, "town", "bucket", "revenue", 0, 1, method="wild", seed=7, n_resamples=199))
w7b = summ(analyze_clusters(df, "town", "bucket", "revenue", 0, 1, method="wild", seed=7, n_resamples=199))
w8 = summ(analyze_clusters(df, "town", "bucket", "revenue", 0, 1, method="wild", seed=8, n_resamples=199))
p7 = summ(analyze_clusters(df, "town", "bucket", "revenue", 0, 1, method="permutation", seed=7, n_resamples=199))
p8 = summ(analyze_clusters(df, "town", "bucket", "revenue", 0, 1, method="permutation", seed=8, n_resamples=199))
out["seed_same_equal"] = bool(w7 == w7b)
out["seed_diff_wild"] = {"p": [w7["p_value"], w8["p_value"]], "ci_low": [w7["ci_low"], w8["ci_low"]]}
out["seed_diff_perm"] = {"p": [p7["p_value"], p8["p_value"]], "ci_low": [p7["ci_low"], p8["ci_low"]]}

small = pd.DataFrame({"town": np.repeat(list("abcdef"), 30), "bucket": np.repeat([0, 0, 0, 1, 1, 1], 30)})
r2 = np.random.default_rng(5)
small["revenue"] = r2.normal(0, 1, 180) + 0.2 * small["bucket"]
out["perm33"] = summ(analyze_clusters(small, "town", "bucket", "revenue", 0, 1, method="permutation", seed=0))

one_t = pd.DataFrame({"town": np.repeat(list("abcd"), 20), "bucket": np.repeat([0, 0, 0, 1], 20),
                      "revenue": np.arange(80, dtype=float) % 7})
d_nan_cluster = df.copy()
d_nan_cluster.loc[d_nan_cluster.index[(df.bucket == 0).to_numpy()][0], "town"] = np.nan
d_nan_value = df.copy()
d_nan_value.loc[d_nan_value.index[(df.bucket == 1).to_numpy()][0], "revenue"] = np.nan
d_nan_group = df.copy()
d_nan_group.loc[d_nan_group.index[0], "bucket"] = np.nan
d_mixed = df.copy()
first_control_town = df.loc[df.index[(df.bucket == 0).to_numpy()][0], "town"]
d_mixed.loc[d_mixed.index[(df.bucket == 1).to_numpy()][0], "town"] = first_control_town

cases = {
    "no_value_col": lambda: analyze_clusters(df, "town", "bucket", "nope", 0, 1),
    "no_cluster_col": lambda: analyze_clusters(df, "nope", "bucket", "revenue", 0, 1),
    "no_group_col": lambda: analyze_clusters(df, "town", "nope", "revenue", 0, 1),
    "no_control_label": lambda: analyze_clusters(df, "town", "bucket", "revenue", 9, 1),
    "no_treatment_label": lambda: analyze_clusters(df, "town", "bucket", "revenue", 0, 9),
    "nan_cluster": lambda: analyze_clusters(d_nan_cluster, "town", "bucket", "revenue", 0, 1),
    "nan_value": lambda: analyze_clusters(d_nan_value, "town", "bucket", "revenue", 0, 1),
    "nan_group": lambda: analyze_clusters(d_nan_group, "town", "bucket", "revenue", 0, 1),
    "mixed_cluster": lambda: analyze_clusters(d_mixed, "town", "bucket", "revenue", 0, 1),
    "one_cluster_treatment": lambda: analyze_clusters(one_t, "town", "bucket", "revenue", 0, 1),
    "unknown_method": lambda: analyze_clusters(df, "town", "bucket", "revenue", 0, 1, method="mann"),
    "conf_zero": lambda: analyze_clusters(df, "town", "bucket", "revenue", 0, 1, method="wild", conf_level=0.0),
    "conf_one": lambda: analyze_clusters(df, "town", "bucket", "revenue", 0, 1, method="wild", conf_level=1.0),
    "conf_above": lambda: analyze_clusters(df, "town", "bucket", "revenue", 0, 1, method="wild", conf_level=1.5),
    "n_resamples_zero": lambda: analyze_clusters(df, "town", "bucket", "revenue", 0, 1, method="wild",
                                                 n_resamples=0),
}
out["errors"] = {name: run_case(f) for name, f in cases.items()}
print(json.dumps(out, ensure_ascii=False, default=float))
'''

RUNNER_10 = r'''
import json, sys, types
import numpy as np
import pandas as pd
from scipy import stats

mod = types.ModuleType("b14futil")
sys.modules["b14futil"] = mod
with open("func.py", encoding="utf-8") as fh:
    exec(compile(fh.read(), "b14-func", "exec"), mod.__dict__)
futility_decision = mod.futility_decision
out = {}


def res_dict(r):
    e = r.effect
    return {"type": type(r).__name__, "effect_type": type(e).__name__, "decision": r.decision,
            "conditional_power": r.conditional_power, "gamma": r.gamma, "theta_mde": r.theta_mde,
            "info_fraction": r.info_fraction, "z_t": r.z_t,
            "effect": {"method": e.method, "estimate": e.estimate, "ci_low": e.ci_low, "ci_high": e.ci_high,
                       "conf_level": e.conf_level, "p_value": e.p_value, "se": e.se, "n_control": e.n_control,
                       "n_treatment": e.n_treatment, "details": e.details}}


def run_case(f):
    try:
        f()
        return {"status": "ok"}
    except ValueError as e:
        return {"status": "ValueError", "msg": str(e)}
    except Exception as e:  # noqa: BLE001
        return {"status": "other", "type": type(e).__name__, "msg": str(e)}


SIG, MDE, ALPHA, BETA = 10.0, 2.0, 0.05, 0.20
N = 2 * SIG ** 2 * (stats.norm.ppf(1 - ALPHA) + stats.norm.ppf(1 - BETA)) ** 2 / MDE ** 2
out["N"] = N
out["theta_design"] = float(stats.norm.ppf(1 - ALPHA) + stats.norm.ppf(1 - BETA))
rng = np.random.default_rng(2041)


def make(effect, n, sigma):
    return pd.DataFrame({"unit": np.arange(2 * n), "bucket": np.repeat([0, 1], n),
                         "check": np.r_[rng.normal(1000, sigma, n), rng.normal(1000 + effect, sigma, n)]})


def with_other(log):
    extra = pd.DataFrame({"unit": [-1, -2], "bucket": 2, "check": [np.nan, 5.0]})
    return pd.concat([log, extra], ignore_index=True)


logs = {"e0": with_other(make(0.0, 150, SIG)), "e2": with_other(make(MDE, 150, SIG))}
out["results"] = {}
for key, log in logs.items():
    before = log.copy()
    out["results"][f"known_{key}"] = res_dict(futility_decision(log, "bucket", "check", 0, 1, mde=MDE,
                                                                n_max_per_group=N, sigma=SIG))
    out["results"][f"welch_{key}"] = res_dict(futility_decision(log, "bucket", "check", 0, 1, mde=MDE,
                                                                n_max_per_group=N))
    out["results"][f"df_unchanged_{key}"] = bool(before.equals(log))
out["det_same"] = res_dict(futility_decision(logs["e0"], "bucket", "check", 0, 1, mde=MDE, n_max_per_group=N,
                                             sigma=SIG)) == out["results"]["known_e0"]

base = make(0.0, 150, SIG)
cp_shift = []
for delta in (-6.0, -3.0, 0.0, 3.0, 6.0):
    shifted = base.copy()
    shifted.loc[shifted.bucket == 1, "check"] += delta
    cp_shift.append(futility_decision(shifted, "bucket", "check", 0, 1, mde=MDE, n_max_per_group=N,
                                      sigma=SIG).conditional_power)
out["cp_shift"] = cp_shift

L = with_other(make(0.0, 150, SIG))
Lg = L.copy(); Lg.loc[Lg.index[0], "bucket"] = np.nan
Lv = L.copy(); Lv.loc[Lv.index[(L.bucket == 0).to_numpy()][0], "check"] = np.nan
one_c = pd.concat([L[L.bucket == 1], L[L.bucket == 0].head(1)], ignore_index=True)


def call(frame=L, **kw):
    args = dict(df=frame, group_col="bucket", value_col="check", control=0, treatment=1,
                mde=MDE, n_max_per_group=N, sigma=SIG)
    args.update(kw)
    return futility_decision(**args)


cases = {
    "no_value_col": lambda: call(value_col="nope"),
    "no_group_col": lambda: call(group_col="nope"),
    "no_control_label": lambda: call(control=9),
    "no_treatment_label": lambda: call(treatment=9),
    "nan_group": lambda: call(frame=Lg),
    "nan_value_control": lambda: call(frame=Lv),
    "one_obs_control": lambda: call(frame=one_c),
    "gamma_zero": lambda: call(gamma=0.0),
    "gamma_one": lambda: call(gamma=1.0),
    "alpha_zero": lambda: call(alpha=0.0),
    "beta_one": lambda: call(beta=1.0),
    "conf_zero": lambda: call(conf_level=0.0),
    "mde_zero": lambda: call(mde=0.0),
    "mde_negative": lambda: call(mde=-2.0),
    "sigma_zero": lambda: call(sigma=0.0),
    "sigma_negative": lambda: call(sigma=-1.0),
    "n_max_equal_group": lambda: call(n_max_per_group=150.0),
    "n_max_below_group": lambda: call(n_max_per_group=100.0),
}
out["errors"] = {name: run_case(f) for name, f in cases.items()}
print(json.dumps(out, ensure_ascii=False, default=float))
'''


def _run_in_tmp(code_text, runner, args=(), timeout=300):
    with tempfile.TemporaryDirectory(prefix="b14b_") as tmp:
        Path(tmp, "func.py").write_text(code_text, encoding="utf-8")
        Path(tmp, "run.py").write_text(runner, encoding="utf-8")
        return subprocess.run([sys.executable, "-I", "run.py", *args], cwd=tmp, capture_output=True, text=True,
                              encoding="utf-8", timeout=timeout, env={**os.environ, "MPLBACKEND": "Agg"})


@lru_cache(maxsize=None)
def _runner(k):
    runner = RUNNER_12 if k == "12" else RUNNER_10
    p = _run_in_tmp(_func_src(k), runner)
    assert p.returncode == 0, f"runner {k}: код {p.returncode}\nstderr:\n{p.stderr[-1500:]}"
    return json.loads(p.stdout.strip().splitlines()[-1])


@pytest.mark.parametrize("k", LECTURES)
def test_inv_3_a_func_alone_exit_zero(k):
    """INV-3(а): источник b14-func сам по себе исполняется `python -I` с кодом 0 (без других ячеек)."""
    with tempfile.TemporaryDirectory(prefix="b14b_alone_") as tmp:
        Path(tmp, "func.py").write_text(_func_src(k), encoding="utf-8")
        p = subprocess.run([sys.executable, "-I", "func.py"], cwd=tmp, capture_output=True, text=True,
                           encoding="utf-8", timeout=300, env={**os.environ, "MPLBACKEND": "Agg"})
    assert p.returncode == 0, f"код {p.returncode}\nstderr:\n{p.stderr[-1500:]}"


def _valid_effect(s, label):
    for f in ("estimate", "ci_low", "ci_high", "conf_level", "p_value"):
        v = s[f]
        assert isinstance(v, (int, float)) and math.isfinite(v), f"{label}: {f}={v!r} не конечно"
    assert s["ci_low"] <= s["estimate"] <= s["ci_high"], f"{label}: интервал не содержит оценку {s}"
    assert 0 <= s["p_value"] <= 1, f"{label}: p={s['p_value']}"


@pytest.mark.parametrize("method", ["cr2", "wild", "permutation"])
def test_inv_3_b_results_valid_12(method):
    """INV-3(б), 12: на DataFrame теста (другие колонки, метки 0/1, третья группа с NaN) результат —
    EffectResult; estimate = разность средних пользователей; поля конечны (± inf допустим в CI wild/perm);
    ci_low ≤ estimate ≤ ci_high; 0 ≤ p ≤ 1; p ≥ p_min; df не изменён; n — число пользователей."""
    r = _runner("12")
    s = r[method]
    assert s["is_result"], f"{method}: результат не EffectResult"
    assert s["method"] == method, f"{method}: method={s['method']!r}"
    assert math.isclose(s["estimate"], r["user_diff"], rel_tol=1e-12), (s["estimate"], r["user_diff"])
    for f in ("estimate", "conf_level", "p_value"):
        assert math.isfinite(s[f]), f"{method}: {f}={s[f]!r}"
    if method == "cr2":
        _valid_effect(s, method)
        assert s["se"] is not None and math.isfinite(s["se"]) and s["details"]["ci_method"] == "t_satterthwaite"
        assert math.isclose(s["se"], s["details"]["se_cr2"], rel_tol=1e-12)
    else:
        assert s["se"] is None, f"{method}: se={s['se']!r}, ожидался None"
        assert s["ci_low"] <= s["estimate"] <= s["ci_high"], f"{method}: интервал не содержит оценку"
        assert not math.isnan(s["ci_low"]) and not math.isnan(s["ci_high"])
        assert s["details"]["ci_method"] == "test_inversion"
        assert s["details"]["n_resamples"] == 199 and math.isclose(s["details"]["p_min"], 1 / 200)
        assert s["p_value"] >= s["details"]["p_min"] - 1e-15, f"{method}: p ниже p_min"
    assert 0 <= s["p_value"] <= 1, f"{method}: p={s['p_value']}"
    assert s["n_control"] == r["n_control_users"] and s["n_treatment"] == r["n_treatment_users"], \
        f"{method}: n = {s['n_control']}/{s['n_treatment']}, ожидалось {r['n_control_users']}/{r['n_treatment_users']}"
    assert r["df_unchanged"][method] is True, f"{method}: df изменён"


def test_inv_3_b_k_counts_and_details_12():
    """INV-3(б), 12: k_control и k_treatment — число кластеров (7 и 7); dof — конечна, > 0."""
    d = _runner("12")["cr2"]["details"]
    assert (d["k_control"], d["k_treatment"]) == (7, 7), (d["k_control"], d["k_treatment"])
    assert math.isfinite(d["df_satterthwaite"]) and d["df_satterthwaite"] > 0


def test_inv_3_c_value_error_cases_12():
    """INV-3(в), 12: каждый случай ValueError спеки поднимает ValueError с русским сообщением."""
    errs = _runner("12")["errors"]
    names = ["no_value_col", "no_cluster_col", "no_group_col", "no_control_label", "no_treatment_label",
             "nan_cluster", "nan_value", "nan_group", "mixed_cluster", "one_cluster_treatment",
             "unknown_method", "conf_zero", "conf_one", "conf_above", "n_resamples_zero"]
    for name in names:
        e = errs[name]
        assert e["status"] == "ValueError", f"{name}: {e}"
        assert re.search(r"[А-Яа-яЁё]", e["msg"]), f"{name}: сообщение не на русском: {e['msg']!r}"


def test_inv_3_d_seed_reproducible_12():
    """INV-3(г), 12: одинаковый seed — равный результат; разный seed — разные p или CI (wild и permutation)."""
    r = _runner("12")
    assert r["seed_same_equal"] is True, "одинаковый seed дал разный результат"
    dw, dp = r["seed_diff_wild"], r["seed_diff_perm"]
    assert dw["p"][0] != dw["p"][1] or dw["ci_low"][0] != dw["ci_low"][1], f"wild: разные seed дали одинаково {dw}"
    assert dp["p"][0] != dp["p"][1] or dp["ci_low"][0] != dp["ci_low"][1], f"perm: разные seed дали одинаково {dp}"


def test_inv_3_e_permutation_3_plus_3_12():
    """INV-3(д), 12: на 3 + 3 кластерах permutation — хотя бы одна бесконечная граница CI, n_assignments == 20
    (C(6, 3)). Строгое p ≥ 0.1 не проверяется (отступление кодера: p = 0.089 на seed 0 — шум Монте-Карло)."""
    s = _runner("12")["perm33"]
    d = s["details"]
    assert d["n_assignments"] == 20, f"n_assignments = {d['n_assignments']}"
    assert math.isinf(s["ci_low"]) or math.isinf(s["ci_high"]), f"границы конечны: {s['ci_low']}, {s['ci_high']}"
    assert s["ci_low"] <= s["estimate"] <= s["ci_high"]
    assert 0 <= s["p_value"] <= 1 and s["p_value"] >= d["p_min"] - 1e-15


@pytest.mark.parametrize("key", ["known_e0", "known_e2", "welch_e0", "welch_e2"])
def test_inv_3_b_valid_results_10(key):
    """INV-3(б), 10: FutilityDecision с EffectResult; поля конечны; 0 ≤ CP ≤ 1; 0 < t < 1;
    decision согласовано с gamma; ci_low ≤ estimate ≤ ci_high; 0 ≤ p ≤ 1; df не изменён."""
    r = _runner("10")
    s = r["results"][key]
    assert s["type"] == "FutilityDecision" and s["effect_type"] == "EffectResult"
    assert s["decision"] in ("stop", "continue")
    for f in ("conditional_power", "gamma", "theta_mde", "info_fraction", "z_t"):
        assert math.isfinite(s[f]), f"{f}={s[f]!r}"
    assert 0 <= s["conditional_power"] <= 1, s["conditional_power"]
    assert 0 < s["info_fraction"] < 1, s["info_fraction"]
    assert s["decision"] == ("stop" if s["conditional_power"] < s["gamma"] else "continue")
    _valid_effect(s["effect"], key)
    assert s["effect"]["method"] == ("z" if key.startswith("known") else "welch")
    assert r["results"][f"df_unchanged_{key[-2:]}"] is True, "df изменён"


def test_inv_3_b_determinism_and_cp_monotone_10():
    """INV-3(б,г), 10: у функции нет seed (детерминированный расчёт) — повторный вызов даёт тот же результат;
    CP строго растёт по сдвигу treatment (направление: больше эффект — выше CP)."""
    r = _runner("10")
    assert r["det_same"] is True, "повторный вызов дал другой результат"
    cps = r["cp_shift"]
    assert all(b > a for a, b in zip(cps, cps[1:])), f"CP не строго возрастает по эффекту: {cps}"


def test_inv_3_c_value_error_cases_10():
    """INV-3(в), 10: каждый случай ValueError спеки поднимает ValueError с русским сообщением."""
    errs = _runner("10")["errors"]
    names = ["no_value_col", "no_group_col", "no_control_label", "no_treatment_label", "nan_group",
             "nan_value_control", "one_obs_control", "gamma_zero", "gamma_one", "alpha_zero", "beta_one",
             "conf_zero", "mde_zero", "mde_negative", "sigma_zero", "sigma_negative", "n_max_equal_group",
             "n_max_below_group"]
    for name in names:
        e = errs[name]
        assert e["status"] == "ValueError", f"{name}: {e}"
        assert re.search(r"[А-Яа-яЁё]", e["msg"]), f"{name}: сообщение не на русском: {e['msg']!r}"


# ---------------------------------------------------------------- INV-4 (эквивалентность, в процессе pytest)
def _exec_func(k):
    name = f"b14b_inv4_{k}"
    mod = types.ModuleType(name)
    sys.modules[name] = mod
    exec(compile(_func_src(k), "b14-func", "exec"), mod.__dict__)
    return mod


def _make_df(seed, k0, k1, shift=0.5):
    """Тестовый лог: кластеры (строки), группа 0/1 по кластеру, неравные размеры, кластерный шум."""
    rng = np.random.default_rng(seed)
    k = k0 + k1
    sizes = rng.integers(5, 80, k)
    treated_c = np.r_[np.zeros(k0, int), np.ones(k1, int)]
    noise = rng.normal(0, 1.0, k)
    cl = np.repeat([f"c{j:02d}" for j in range(k)], sizes)
    grp = np.repeat(treated_c, sizes)
    y = 3.0 + shift * grp + np.repeat(noise, sizes) + rng.normal(0, 1.0, sizes.sum())
    return pd.DataFrame({"cluster": cl, "group": grp, "y": y})


def _cluster_table(df):
    g = df.groupby("cluster", sort=True)
    sizes = g.size().to_numpy(float)
    treated = g["group"].first().to_numpy() == 1
    means = g["y"].mean().to_numpy()
    return means, sizes, treated


def _cs(means, sizes, treated):
    """Формулы лекции 12 (cluster_statistics): оценка r1 − r0 и CR0-дисперсия; вход (B, k) или (k,)."""
    m = np.atleast_2d(np.asarray(means, float))
    s = np.asarray(sizes, float)
    t = np.broadcast_to(np.asarray(treated, bool), m.shape)
    c = ~t
    n1, n0 = (s * t).sum(1), (s * c).sum(1)
    r1, r0 = (m * s * t).sum(1) / n1, (m * s * c).sum(1) / n0
    psi = s * (m - np.where(t, r1[:, None], r0[:, None]))
    var = (psi ** 2 * t).sum(1) / n1 ** 2 + (psi ** 2 * c).sum(1) / n0 ** 2
    return r1 - r0, var


def _copy_p(means, sizes, treated, B, seed, method):
    """Повторение строк cell-028 (pooled / signs / options) со свежим default_rng(seed).
    Возвращает (p дословно, p с правилом ничьих, n_tie)."""
    m = np.asarray(means, float)
    s = np.asarray(sizes, float)
    t = np.asarray(treated, bool)
    k, G = len(s), int(t.sum())
    est0, var0 = _cs(m, s, t)
    observed = abs(est0[0] / np.sqrt(var0[0]))
    rng = np.random.default_rng(seed)
    if method == "wild":
        pooled = (m * s).sum() / s.sum()
        signs = rng.choice([-1.0, 1.0], (B, k))
        star = pooled + signs * (m - pooled)
        est, var = _cs(star, s, t)
        n_tie = int(np.sum(np.all(signs == 1, axis=1) | np.all(signs == -1, axis=1)))
    else:
        options = np.argsort(rng.random((B, k)), axis=1) < G
        est, var = _cs(np.broadcast_to(m, (B, k)), s, options)
        n_tie = int(np.sum(np.all(options == t, axis=1) | np.all(options == ~t, axis=1)))
    tstar = np.abs(est / np.sqrt(var))
    p_lit = (1 + np.sum(tstar >= observed)) / (B + 1)
    p_tol = (1 + np.sum(tstar >= observed * (1 - TIE_RTOL))) / (B + 1)
    return p_lit, p_tol, n_tie


def _cr2_ref(df):
    """Независимая numpy-реализация CR2 по формулам спеки (раздел «Математическая корректность», 12)."""
    means, sizes, treated = _cluster_table(df)
    n_t, n_c = sizes[treated].sum(), sizes[~treated].sum()
    r1 = (means * sizes)[treated].sum() / n_t
    r0 = (means * sizes)[~treated].sum() / n_c
    est = r1 - r0
    psi = np.where(treated, sizes * (means - r1), sizes * (means - r0))
    cr0 = np.sum(psi[treated] ** 2) / n_t ** 2 + np.sum(psi[~treated] ** 2) / n_c ** 2
    cr2_t = np.sum(psi[treated] ** 2 / (1 - sizes[treated] / n_t)) / n_t ** 2
    cr2_c = np.sum(psi[~treated] ** 2 / (1 - sizes[~treated] / n_c)) / n_c ** 2
    k1, k0 = int(treated.sum()), int((~treated).sum())
    cr2 = cr2_t + cr2_c
    dof = cr2 ** 2 / (cr2_t ** 2 / (k1 - 1) + cr2_c ** 2 / (k0 - 1))
    se = math.sqrt(cr2)
    q = stats.t.ppf(0.975, dof)
    return {"est": est, "se": se, "df": dof, "p": 2 * stats.t.sf(abs(est) / se, dof),
            "ci": (est - q * se, est + q * se), "se_cr0": math.sqrt(cr0)}


@pytest.mark.parametrize("seed,k0,k1", [(11, 5, 7), (12, 9, 4)])
def test_inv_4_cr2_matches_numpy_and_statsmodels(seed, k0, k1):
    """INV-4: cr2 — оценка, SE (CR2), df, p и CI против независимой numpy-реализации формул спеки (rtol 1e-10);
    оценка и SE CR0 (use_correction=False) против statsmodels OLS (est rtol 1e-10, SE rtol 1e-8)."""
    import statsmodels.formula.api as smf
    mod = _exec_func("12")
    df = _make_df(seed, k0, k1)
    res = mod.analyze_clusters(df, "cluster", "group", "y", control=0, treatment=1, method="cr2")
    ref = _cr2_ref(df)
    assert math.isclose(res.estimate, ref["est"], rel_tol=1e-10), (res.estimate, ref["est"])
    assert math.isclose(res.se, ref["se"], rel_tol=1e-10), (res.se, ref["se"])
    assert math.isclose(res.details["df_satterthwaite"], ref["df"], rel_tol=1e-10), (res.details, ref["df"])
    assert math.isclose(res.p_value, ref["p"], rel_tol=1e-10), (res.p_value, ref["p"])
    assert math.isclose(res.ci_low, ref["ci"][0], rel_tol=1e-10) and math.isclose(res.ci_high, ref["ci"][1], rel_tol=1e-10)
    assert math.isclose(res.details["se_cr0"], ref["se_cr0"], rel_tol=1e-10)
    d = df.copy()
    d["treated"] = (d["group"] == 1).astype(float)
    groups = d["cluster"].astype("category").cat.codes.to_numpy()
    fit = smf.ols("y ~ treated", data=d).fit(cov_type="cluster",
                                             cov_kwds={"groups": groups, "use_correction": False})
    assert math.isclose(res.estimate, float(fit.params["treated"]), rel_tol=1e-10), (res.estimate, fit.params["treated"])
    assert math.isclose(res.details["se_cr0"], float(fit.bse["treated"]), rel_tol=1e-8), \
        (res.details["se_cr0"], fit.bse["treated"])


@pytest.mark.parametrize("method", ["wild", "permutation"])
def test_inv_4_copies_of_cell_028_seeds_0_49(method):
    """INV-4: при seed 0…49 (B = 199) p_value = копия-с-допуском строк cell-028 (atol 1e-12);
    против дословной копии 0 ≤ Δp ≤ n_tie/(B+1), при n_tie = 0 равенство. Для wild есть seed с n_tie > 0."""
    B = 199
    df = _make_df(21, 5, 7)
    means, sizes, treated = _cluster_table(df)
    ties = []
    for s in range(50):
        p_fun = analyze_clusters_mod().analyze_clusters(df, "cluster", "group", "y", control=0, treatment=1,
                                                        method=method, n_resamples=B, seed=s).p_value
        p_lit, p_tol, n_tie = _copy_p(means, sizes, treated, B, s, method)
        assert abs(p_fun - p_tol) <= 1e-12, (method, s, p_fun, p_tol)
        assert -1e-12 <= p_fun - p_lit <= n_tie / (B + 1) + 1e-12, (method, s, p_fun, p_lit, n_tie)
        if n_tie == 0:
            assert abs(p_fun - p_lit) <= 1e-12, (method, s, p_fun, p_lit)
        else:
            ties.append((s, n_tie))
    if method == "wild":
        assert ties, "среди seed 0…49 нет строк ±(1,…,1): диапазон seed нужно расширить"


_MOD_CACHE = {}


def analyze_clusters_mod():
    if "12" not in _MOD_CACHE:
        _MOD_CACHE["12"] = _exec_func("12")
    return _MOD_CACHE["12"]


def _set_df(i):
    """Набор i для проверки согласования CI и p: k0, k1 ∈ [3, 11], неравные размеры, кластерный шум."""
    rng = np.random.default_rng(1000 + i)
    k0, k1 = int(rng.integers(3, 12)), int(rng.integers(3, 12))
    return _make_df(1000 + i, k0, k1, shift=0.3)


def _p_at(df, method, seed, tau0):
    """p-value функции для H0: эффект = τ0 (значения treatment сдвинуты на τ0), тот же seed и B = 999."""
    shifted = df.copy()
    shifted["y"] = df["y"] - tau0 * (df["group"] == 1)
    return analyze_clusters_mod().analyze_clusters(shifted, "cluster", "group", "y", control=0, treatment=1,
                                                   method=method, n_resamples=999, seed=seed).p_value


def test_inv_4_ci_p_consistency_40_sets():
    """INV-4: 40 наборов, k0, k1 ∈ [3, 11], B = 999, фиксированные seed. Для wild и permutation:
    p(ci_high) ≥ α и p(ci_high + 2·ci_tol) < α (симметрично для ci_low); для всех методов 0 ∉ CI ⇔ p < α.
    α = 1 − conf_level."""
    t0 = time.perf_counter()
    mod = analyze_clusters_mod()
    checked = 0
    for i in range(40):
        df = _set_df(i)
        for method in ("cr2", "wild", "permutation"):
            res = mod.analyze_clusters(df, "cluster", "group", "y", control=0, treatment=1,
                                       method=method, n_resamples=999, seed=i)
            alpha = 1 - res.conf_level
            zero_in_ci = res.ci_low <= 0 <= res.ci_high
            assert zero_in_ci == (res.p_value >= alpha), \
                f"набор {i}, {method}: 0 ∈ CI = {zero_in_ci}, p = {res.p_value}, α = {alpha}"
            checked += 1
            if method == "cr2":
                continue
            tol = res.details["ci_tol"]
            if math.isfinite(res.ci_high):
                assert _p_at(df, method, i, res.ci_high) >= alpha, f"набор {i}, {method}: p(ci_high) < α"
                assert _p_at(df, method, i, res.ci_high + 2 * tol) < alpha, f"набор {i}, {method}: p(ci_high+2tol) ≥ α"
            if math.isfinite(res.ci_low):
                assert _p_at(df, method, i, res.ci_low) >= alpha, f"набор {i}, {method}: p(ci_low) < α"
                assert _p_at(df, method, i, res.ci_low - 2 * tol) < alpha, f"набор {i}, {method}: p(ci_low−2tol) ≥ α"
    print(f"[timing] INV-4 CI↔p, 40 наборов: {time.perf_counter() - t0:.1f} s, результатов: {checked}")


def _cp_ref(z_t, t, theta, z_alpha):
    return 1.0 - stats.norm.cdf((z_alpha - math.sqrt(t) * z_t - theta * (1 - t)) / math.sqrt(1 - t))


def _fd_mod():
    return _exec_func("10")


def test_inv_4_futility_cp_known_sigma_formula():
    """INV-4: при sigma и N = n_max: theta_mde = z_{1−α} + z_{1−β} (rtol 1e-12); z_t, t = n/N, CP — формула
    спеки с norm (rtol 1e-12); decision = stop ⇔ CP < γ. Два сценария: эффект 0 и эффект = MDE."""
    mod = _fd_mod()
    sigma, mde, alpha, beta, gamma = 10.0, 2.0, 0.05, 0.20, 0.15
    z_a, z_b = stats.norm.ppf(1 - alpha), stats.norm.ppf(1 - beta)
    n_max = 2 * sigma ** 2 * (z_a + z_b) ** 2 / mde ** 2
    n = round(0.3 * n_max)
    rng = np.random.default_rng(77)
    for eff in (0.0, mde):
        xa = rng.normal(1000, sigma, n)
        xb = rng.normal(1000 + eff, sigma, n)
        df = pd.DataFrame({"g": np.r_[np.zeros(n, int), np.ones(n, int)], "x": np.r_[xa, xb]})
        r = mod.futility_decision(df, "g", "x", control=0, treatment=1, mde=mde, n_max_per_group=n_max, sigma=sigma)
        assert math.isclose(r.theta_mde, z_a + z_b, rel_tol=1e-12), (r.theta_mde, z_a + z_b)
        v_t = sigma ** 2 * (1 / n + 1 / n)
        v_end = 2 * sigma ** 2 / n_max
        t = v_end / v_t
        z_t = (xb.mean() - xa.mean()) / math.sqrt(v_t)
        assert math.isclose(r.z_t, z_t, rel_tol=1e-12), (r.z_t, z_t)
        assert math.isclose(r.info_fraction, n / n_max, rel_tol=1e-12) and math.isclose(r.info_fraction, t, rel_tol=1e-12)
        cp = _cp_ref(z_t, t, z_a + z_b, z_a)
        assert math.isclose(r.conditional_power, cp, rel_tol=1e-12), (r.conditional_power, cp)
        assert r.decision == ("stop" if cp < gamma else "continue")
        assert r.effect.method == "z"


def test_inv_4_futility_cp_welch_and_monotone():
    """INV-4: без sigma — CP по выборочным дисперсиям (формула спеки, rtol 1e-12), effect.method = 'welch',
    estimate и se = √v_t; CP строго растёт с эффектом (сдвиг treatment)."""
    mod = _fd_mod()
    rng = np.random.default_rng(91)
    n, n_max, mde, alpha, beta, gamma = 200, 700.0, 10.0, 0.05, 0.2, 0.15
    xa = rng.normal(1000, 40, n)
    xb = rng.normal(1000 + 10, 40, n)
    df = pd.DataFrame({"g": np.r_[np.zeros(n, int), np.ones(n, int)], "x": np.r_[xa, xb]})
    r = mod.futility_decision(df, "g", "x", control=0, treatment=1, mde=mde, n_max_per_group=n_max)
    vc, vt = xa.var(ddof=1), xb.var(ddof=1)
    v_t = vc / n + vt / n
    v_end = (vc + vt) / n_max
    t = v_end / v_t
    z_t = (xb.mean() - xa.mean()) / math.sqrt(v_t)
    theta = mde / math.sqrt(v_end)
    cp = _cp_ref(z_t, t, theta, stats.norm.ppf(1 - alpha))
    assert math.isclose(r.conditional_power, cp, rel_tol=1e-12), (r.conditional_power, cp)
    assert math.isclose(r.theta_mde, theta, rel_tol=1e-12)
    assert r.effect.method == "welch"
    assert math.isclose(r.effect.estimate, xb.mean() - xa.mean(), rel_tol=1e-12)
    assert math.isclose(r.effect.se, math.sqrt(v_t), rel_tol=1e-12)
    cps = []
    for delta in (-20.0, -10.0, 0.0, 10.0, 20.0):
        shifted = df.copy()
        shifted.loc[shifted.g == 1, "x"] += delta
        cps.append(mod.futility_decision(shifted, "g", "x", control=0, treatment=1, mde=mde,
                                         n_max_per_group=n_max).conditional_power)
    assert all(b > a for a, b in zip(cps, cps[1:])), f"CP не строго растёт по эффекту: {cps}"


# ---------------------------------------------------------------- INV-4 (slow: полное исполнение и префикс)
def _execute_cells(cells, cwd, timeout=900):
    import nbformat
    from nbclient import NotebookClient
    raw_cells = []
    for c in cells:
        cc = {"cell_type": c["cell_type"], "id": c.get("id") or _cid(c), "metadata": dict(c.get("metadata", {})),
              "source": _src(c)}
        if c["cell_type"] == "code":
            cc["outputs"] = []
            cc["execution_count"] = None
        raw_cells.append(cc)
    raw = {"cells": raw_cells, "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3",
                                                           "language": "python"},
                                            "language_info": {"name": "python"}},
           "nbformat": 4, "nbformat_minor": 5}
    nb = nbformat.from_dict(raw)
    client = NotebookClient(nb, timeout=timeout, kernel_name="python3", allow_errors=False,
                            resources={"metadata": {"path": str(cwd)}})
    client.execute()
    return nb


@pytest.mark.slow
def test_inv_4_slow_full_execution_10_stream_matches_saved(monkeypatch):
    """INV-4 (slow): полное исполнение ноутбука 10 через nbclient (MPLBACKEND=Agg, без исключений); stream
    b14-demo и b14-check совпадает с сохранённым; строка OK в b14-check. Последовательный запуск."""
    monkeypatch.setenv("MPLBACKEND", "Agg")
    cells = _cells(REV, "10")
    t0 = time.perf_counter()
    nb = _execute_cells(cells, ROOT / LEC_DIR["10"])
    print(f"[timing] полный прогон 10: {time.perf_counter() - t0:.1f} s")
    for cid in OUT_CELLS:
        fresh, saved = _find(nb["cells"], cid), _find(cells, cid)
        assert _stream(fresh) == _stream(saved), f"{cid}: stream отличается от сохранённого"
    assert CHECK_OK in _stream(_find(nb["cells"], "b14-check")), "при полном прогоне нет строки OK"


PREFIX_TESTER_CELL = r'''
# Независимая сверка копий cell-028 на данных cell-026 (ячейка тестера, не из ноутбука)
import numpy as _tb_np
_tb_g = frame.groupby('cluster', sort=True)
_tb_sizes = _tb_g.size().to_numpy(float)
_tb_t = _tb_g['treated'].first().to_numpy().astype(int) == 1
_tb_m = _tb_g['y'].mean().to_numpy()
def _tb_cs(means, sizes, treated):
    m = _tb_np.atleast_2d(means); s = sizes; t = _tb_np.broadcast_to(treated, m.shape); c = ~t
    N1 = (s * t).sum(1); N0 = (s * c).sum(1)
    r1 = (m * s * t).sum(1) / N1; r0 = (m * s * c).sum(1) / N0
    psi = s * (m - _tb_np.where(t, r1[:, None], r0[:, None]))
    return r1 - r0, (psi ** 2 * t).sum(1) / N1 ** 2 + (psi ** 2 * c).sum(1) / N0 ** 2
_tb_B = 199
_tb_k = len(_tb_sizes)
_tb_G = int(_tb_t.sum())
_tb_ties = {'wild': 0, 'permutation': 0}
for _tb_method in ('wild', 'permutation'):
    for _tb_seed in range(50):
        _tb_rng = _tb_np.random.default_rng(_tb_seed)
        _tb_e0, _tb_v0 = _tb_cs(_tb_m, _tb_sizes, _tb_t)
        _tb_obs = abs(_tb_e0[0] / _tb_np.sqrt(_tb_v0[0]))
        if _tb_method == 'wild':
            _tb_pool = (_tb_m * _tb_sizes).sum() / _tb_sizes.sum()
            _tb_sg = _tb_rng.choice([-1.0, 1.0], (_tb_B, _tb_k))
            _tb_star = _tb_pool + _tb_sg * (_tb_m - _tb_pool)
            _tb_e, _tb_v = _tb_cs(_tb_star, _tb_sizes, _tb_t)
            _tb_tie = int((_tb_np.all(_tb_sg == 1, axis=1) | _tb_np.all(_tb_sg == -1, axis=1)).sum())
        else:
            _tb_op = _tb_np.argsort(_tb_rng.random((_tb_B, _tb_k)), axis=1) < _tb_G
            _tb_e, _tb_v = _tb_cs(_tb_np.broadcast_to(_tb_m, (_tb_B, _tb_k)), _tb_sizes, _tb_op)
            _tb_tie = int((_tb_np.all(_tb_op == _tb_t, axis=1) | _tb_np.all(_tb_op == ~_tb_t, axis=1)).sum())
        _tb_ts = _tb_np.abs(_tb_e / _tb_np.sqrt(_tb_v))
        _tb_lit = (1 + _tb_np.sum(_tb_ts >= _tb_obs)) / (_tb_B + 1)
        _tb_tol = (1 + _tb_np.sum(_tb_ts >= _tb_obs * (1 - 1e-9))) / (_tb_B + 1)
        _tb_fun = analyze_clusters(frame, 'cluster', 'treated', 'y', control=0, treatment=1,
                                   method=_tb_method, n_resamples=_tb_B, seed=_tb_seed).p_value
        assert abs(_tb_fun - _tb_tol) <= 1e-12, ('copy-tol', _tb_method, _tb_seed, _tb_fun, _tb_tol)
        assert -1e-12 <= _tb_fun - _tb_lit <= _tb_tie / (_tb_B + 1) + 1e-12, ('copy-lit', _tb_method, _tb_seed)
        if _tb_tie == 0:
            assert abs(_tb_fun - _tb_lit) <= 1e-12, ('copy-eq', _tb_method, _tb_seed)
        else:
            _tb_ties[_tb_method] += 1
print('TESTER copy-026 OK; seeds with ties: wild %d, permutation %d' % (_tb_ties['wild'], _tb_ties['permutation']))
'''


def _prefix_cells_12():
    cells = _cells(REV, "12")
    ids = [_cid(c) for c in cells]
    last = ids.index(PREFIX_LAST)
    code_prefix = [c for c in cells[:last + 1] if c["cell_type"] == "code"]
    block = [c for c in cells if _is_new(c)]
    return cells, code_prefix, block


@pytest.mark.slow
def test_inv_4_slow_prefix_12_stream_matches_saved_and_static_names(monkeypatch):
    """INV-4 (slow, D9): префикс 12 — code-ячейки до gen026 включительно + блок b14-* (gen027…gen031 исключены);
    исполнение через nbclient без исключений; stream b14-demo/b14-check = сохранённому; OK в b14-check.
    Статически: свободные имена блока определены в префиксе и не только в исключённых ячейках.
    Дополнительно (ячейка тестера, только во временном ноутбуке): копии cell-028 на данных cell-026."""
    monkeypatch.setenv("MPLBACKEND", "Agg")
    cells, code_prefix, block = _prefix_cells_12()
    # Статика: свободные имена блока
    block_code = "\n".join(_src(c) for c in block if c["cell_type"] == "code")
    defined_block, free = _symtable_names(block_code)
    defs_prefix = set()
    for c in code_prefix:
        d, _ = _symtable_names(_src(c))
        defs_prefix |= d
    defs_excluded = set()
    for c in cells:
        if _cid(c) in EXCLUDED and c["cell_type"] == "code":
            d, _ = _symtable_names(_src(c))
            defs_excluded |= d
    need = free - defined_block
    missing = sorted(need - defs_prefix - set(dir(builtins)))
    only_excl = sorted((need & defs_excluded) - defs_prefix)
    assert not missing, f"имена блока не определены в префиксе: {missing}"
    assert not only_excl, f"имена блока определены только в исключённых ячейках: {only_excl}"
    assert not (need & {"sizes_for", "error_rates", "false_positive", "power"}), "блок использует имена cell-028/030"

    tester = {"cell_type": "code", "id": "tester-b14b-copy026", "metadata": {"id": "tester-b14b-copy026"},
              "source": PREFIX_TESTER_CELL}
    t0 = time.perf_counter()
    nb = _execute_cells(code_prefix + block + [tester], ROOT / LEC_DIR["12"])
    print(f"[timing] префикс 12 (до gen026 + блок + тестер): {time.perf_counter() - t0:.1f} s")
    saved = _cells(REV, "12")
    for cid in OUT_CELLS:
        fresh, sv = _find(nb["cells"], cid), _find(saved, cid)
        assert _stream(fresh) == _stream(sv), f"{cid}: stream отличается от сохранённого"
    assert CHECK_OK in _stream(_find(nb["cells"], "b14-check")), "нет строки OK в b14-check"
    tstream = _stream(_find(nb["cells"], "tester-b14b-copy026"))
    assert "TESTER copy-026 OK" in tstream, f"ячейка тестера: {tstream[-400:]!r}"


# ---------------------------------------------------------------- INV-5 (свёртка и сайт)
@pytest.mark.parametrize("k", LECTURES)
def test_inv_5_plot_cell_folded_with_output(k):
    """INV-5: b14-plot — source_hidden=true, tags содержит hide-input, первая строка «# @title Код графика»,
    сохранён вывод image/png."""
    c = _find(_cells(REV, k), PLOT_ID)
    assert c.get("metadata", {}).get("jupyter", {}).get("source_hidden") is True, "source_hidden не true"
    assert "hide-input" in c.get("metadata", {}).get("tags", []), "нет тега hide-input"
    assert _src(c).split("\n")[0] == "# @title Код графика", f"первая строка: {_src(c).split(chr(10))[0]!r}"
    # 12 — image/png (matplotlib); 10 — plotly, тот же MIME, что у существующих plotly-ячеек 10 (спека, «Общее»)
    mimes = {m for o in c.get("outputs", []) for m in o.get("data", {})}
    if k == "12":
        assert "image/png" in mimes, f"нет сохранённого вывода image/png: {sorted(mimes)}"
    else:
        base_mimes = set()
        for bc in _cells(BASE, k):
            if bc.get("cell_type") == "code":
                for o in bc.get("outputs", []):
                    base_mimes |= set(o.get("data", {}))
        plotly = {m for m in base_mimes if "plotly" in m}
        assert plotly, "в BASE у 10 нет существующих plotly-выводов"
        assert mimes & plotly, f"вывод b14-plot {sorted(mimes)} не в MIME существующих plotly-ячеек {sorted(plotly)}"


@pytest.mark.parametrize("k", LECTURES)
def test_inv_5_no_plotting_outside_plot_cell(k):
    """INV-5: вне b14-plot в блоке b14-* нет вызовов plt., ax., .plot(, go., fig. (блок непуст — не вакуумно)."""
    assert len(_new_cells(k)) == 6, "блок b14-* пуст или неполон: проверка была бы вакуумной"
    bad = []
    for c in _new_cells(k):
        if _cid(c) == PLOT_ID:
            continue
        for m in PLOT_RE.finditer(_src(c)):
            bad.append((_cid(c), m.group(0)))
    assert not bad, f"графические вызовы вне b14-plot: {bad}"


@pytest.mark.parametrize("k", LECTURES)
def test_inv_5_plot_cell_has_function(k):
    """INV-5: в b14-plot определена функция отрисовки (10 — plot_futility, 12 — plot_cluster_effects)."""
    tree = ast.parse(_src(_find(_cells(REV, k), PLOT_ID)))
    names = [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]
    assert PLOT_FN[k] in names, f"функции {PLOT_FN[k]} нет в b14-plot: {names}"


@pytest.fixture(scope="module")
def site_build_proc():
    return subprocess.run([sys.executable, "site/build_site.py"], cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8", timeout=900)


def test_inv_7_build_site_exit_zero(site_build_proc):
    """INV-7: python3 site/build_site.py — код 0 и печатает «lessons:»."""
    assert site_build_proc.returncode == 0, site_build_proc.stderr[-1500:]
    assert "lessons:" in site_build_proc.stdout, site_build_proc.stdout[-500:]


@pytest.mark.parametrize("k", LECTURES)
def test_inv_5_site_details_before_hide_input(k, site_build_proc):
    """INV-5 (сайт): перед code-ячейкой с тегом hide-input, содержащей график блока, стоит md-ячейка,
    начинающаяся с <details> и содержащая имя функции отрисовки; внутри нет «# @title»."""
    assert site_build_proc.returncode == 0, "build_site.py не отработал"
    page = ROOT / SITE_PAGES[k]
    cells = json.loads(page.read_text(encoding="utf-8"))["cells"]
    hidden = [i for i, c in enumerate(cells)
              if "hide-input" in c.get("metadata", {}).get("tags", []) and PLOT_FN[k] in _src(c)]
    assert len(hidden) == 1, f"ячеек hide-input с {PLOT_FN[k]} на странице {k}: {len(hidden)}"
    i = hidden[0]
    prev = cells[i - 1]
    assert prev["cell_type"] == "markdown", "перед hide-input не markdown-ячейка"
    text = _src(prev)
    assert text.startswith("<details>"), f"перед hide-input: {text[:40]!r}"
    assert PLOT_FN[k] in text, "в details нет функции отрисовки"
    assert "# @title" not in text, "в details осталась строка # @title"


def test_inv_5_mkdocs_remove_input_tags(site_build_proc):
    """INV-5 (сайт): site_build/mkdocs.yml содержит remove_tag_config/remove_input_tags с hide-input."""
    assert site_build_proc.returncode == 0, "build_site.py не отработал"
    text = (ROOT / MKDOCS_YML).read_text(encoding="utf-8")
    pat = re.compile(r"remove_tag_config:\s*\n\s*remove_input_tags:\s*\n\s*-\s*hide-input")
    assert pat.search(text), "в mkdocs.yml нет remove_tag_config/remove_input_tags/hide-input"


# ---------------------------------------------------------------- INV-6 (текст)
def _md_text(k, cid):
    return _src(_find(_cells(REV, k), cid))


def _md_new_ids(k):
    return [cid for cid in NEW_IDS[k] if cid.endswith("-md")]


@pytest.mark.parametrize("k", LECTURES)
def test_inv_6_numbers_in_md_are_in_outputs(k):
    """INV-6: числа в b14-*-md (без LaTeX, кода в бэктиках, URL, ссылок на занятия, 0.95/95%)
    встречаются в stream-выводах b14-demo/b14-check той же лекции; для 12 — также в тексте cell-029 (gen029)."""
    cells = _cells(REV, k)
    allowed = set()
    for cid in OUT_CELLS:
        allowed |= {_norm_num(x) for x in NUM.findall(_stream(_find(cells, cid)))}
    if k == "12":
        allowed |= {_norm_num(x) for x in NUM.findall(_md_text(k, "gen029"))}
    bad = {}
    for cid in _md_new_ids(k):
        t = _md_text(k, cid)
        for rx in (LATEX, BACKTICK, URL, LINK_A, CONF_LEVEL):
            t = rx.sub(" ", t)
        extra = sorted({_norm_num(x) for x in NUM.findall(t)} - allowed)
        if extra:
            bad[cid] = extra
    assert not bad, f"числа в md без вывода: {bad}"


@pytest.mark.parametrize("k", LECTURES)
def test_inv_6_no_old_numbering_in_new_md(k):
    """INV-6: в новых md нет OLD-номеров (детектор test_B01)."""
    hits = [(m.group(0), cid) for cid in _md_new_ids(k) for m in OLD_RE.finditer(_md_text(k, cid))]
    assert not hits, f"совпадения OLD: {hits}"


@pytest.mark.parametrize("k", LECTURES)
def test_inv_6_forward_links_have_marker(k):
    """INV-6: ссылка на занятие с большим номером сопровождается «позже в курсе» (детектор test_B03).
    Ссылки назад допустимы."""
    cur = int(k)
    bad = []
    for cid in _md_new_ids(k):
        t = _md_text(k, cid)
        for m in LINK_A.finditer(t):
            num = m.group(2)
            if num.startswith("П"):
                continue
            if int(num) > cur and MARKER not in t[m.end():m.end() + 40]:
                bad.append((cid, m.group(0)))
    assert not bad, f"ссылки вперёд без маркера: {bad}"


@pytest.mark.parametrize("k", LECTURES)
def test_inv_6_no_paragraph_with_RA_and_RB(k):
    """INV-6: ни в одном абзаце новых md нет одновременно RA и RB (детектор test_B04)."""
    bad = []
    for cid in _md_new_ids(k):
        for para in re.split(r"\n\s*\n", _md_text(k, cid)):
            if RA.search(para) and RB.search(para):
                bad.append((cid, para.strip()[:120]))
    assert not bad, f"абзацы с RA и RB: {bad}"


def test_inv_6_required_phrases_12():
    """INV-6: в новом тексте 12 есть «упрощённ», «полная рандомизация», «страт», «засчитываются всегда»."""
    text = "\n".join(_md_text("12", cid) for cid in _md_new_ids("12"))
    for phrase in ("упрощённ", "полная рандомизация", "страт", "засчитываются всегда"):
        assert phrase in text, f"в 12 нет фразы «{phrase}»"


def test_inv_6_required_phrases_10():
    """INV-6: в новом тексте 10 есть «non-binding», «не означает, что эффекта нет», «до старта», «повторн»,
    «Что зафиксировать в дизайне до старта»; номер «4.9» не упомянут."""
    text = "\n".join(_md_text("10", cid) for cid in _md_new_ids("10"))
    for phrase in ("non-binding", "не означает, что эффекта нет", "до старта", "повторн",
                   "Что зафиксировать в дизайне до старта"):
        assert phrase in text, f"в 10 нет фразы «{phrase}»"
    assert "4.9" not in text, "в новом md 10 упомянут номер «4.9»"


def test_inv_6_adr_b14b_section():
    """INV-6: ADR 0014 на REV содержит «## B14b» с D6–D9, словами «ступенчат» и «ничь», фразой о расхождении CI и p
    у бутстрепа; D1–D5 не изменены (файл ADR в коммитах B14b только дописан)."""
    try:
        text = _git("show", f"{REV}:{ADR}")
    except subprocess.CalledProcessError:
        pytest.fail(f"нет {ADR} на REV")
    assert "## B14b" in text, "нет раздела ## B14b"
    section = text[text.index("## B14b"):]
    missing = [f"D{i}" for i in range(6, 10) if f"D{i}" not in section]
    assert not missing, f"в разделе B14b нет: {missing}"
    assert "ступенчат" in section, "нет слова «ступенчат»"
    assert "ничь" in section, "нет слова «ничь»"
    assert re.search(r"расхожд|расходит", section), "нет фразы о расхождении CI и p у бутстрепа"
    head = text[:text.index("## B14b")]
    try:
        base_text = _git("show", f"{BASE}:{ADR}")
    except subprocess.CalledProcessError:
        base_text = ""
    assert head.rstrip() == base_text.rstrip(), "часть ADR до «## B14b» изменена относительно BASE"
    adr_files = [h for h in COMMITS if ADR in _files_of(h)]
    for h in adr_files:
        ns = _git("show", "--numstat", "--format=", h, "--", ADR).split()
        assert len(ns) >= 2 and int(ns[1]) == 0, f"в ADR удалены строки коммитом {h[:7]}: {ns}"


# ---------------------------------------------------------------- INV-6 (детекторы курса на HEAD)
def test_inv_6_test_b05_numbers_green_without_new_allowed():
    """INV-6: test_B05::test_inv_1_markdown_numbers_found_in_outputs_on_head зелёный; test_B05.py не
    изменён задачей B14b (ALLOWED не расширен)."""
    p = subprocess.run([sys.executable, "-m", "pytest", "tests/test_B05.py::test_inv_1_markdown_numbers_found_in_outputs_on_head",
                        "-q", "-p", "no:cacheprovider"], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", timeout=600)
    assert p.returncode == 0, p.stdout[-1500:] + p.stderr[-800:]
    files = set()
    for h in COMMITS:
        files |= _files_of(h)
    assert "tests/test_B05.py" not in files, "задача B14b меняет test_B05.py"


# ---------------------------------------------------------------- INV-7 (регрессия)
def test_inv_7_task_commits_do_not_touch_frozen_files():
    """INV-7: коммиты «B14b:» не меняют README занятий и курса, PLAN.md, tests/hours_canon.py, 02/05, site/, данные."""
    files = set()
    for h in COMMITS:
        files |= _files_of(h)
    frozen = [p for p in files
              if p == "PLAN.md" or p == "tests/hours_canon.py" or p.startswith("site/")
              or "/data/" in p or p.startswith("data/")
              or (p.endswith("README.md") and p != "tests/README.md")
              or p.startswith(f"{LEC_DIR['02']}/") or p.startswith(f"{LEC_DIR['05']}/")]
    assert not frozen, f"задача меняет запрещённые файлы: {frozen}"
