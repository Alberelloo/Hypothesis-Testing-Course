"""Тесты B14a: портативные функции compare_groups / cuped на DataFrame, контракт EffectResult (ADR 0014),
свёртка графика и сайт. INV-1…INV-7 из specs/B14a.md.

Объекты проверки:
- Коммиты задачи — тема начинается с «B14a:». NB_COMMITS — коммиты «B14a:», меняющие *.ipynb.
  BASE = родитель первого из них, REV = последний (env B14A_REV переопределяет). Конвенция tests/README.md.
- Файлы задачи — объединение файлов коммитов «B14a:» против их родителей (не диапазон BASE..REV).
- Ноутбуки парсятся через json.loads(git show REV:path), без nbformat. Сети в быстрых тестах нет.
- INV-3: источник ячейки b14-func исполняется в отдельном процессе `python -I` (код 0, временная папка).
- INV-4: эквивалентность в процессе pytest (exec источника b14-func в собственном модуле).
  Полное исполнение 02 и 05 через nbclient — @pytest.mark.slow, запускать последовательно, MPLBACKEND=Agg.
- Детекторы OLD / LINK_A / MARKER / RA / RB скопированы из test_B01, test_B03, test_B04
  (тестовые модули не импортируют друг друга).
"""
import ast
import copy
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import types
import typing
from functools import lru_cache
from pathlib import Path

import numpy as np
import pytest

from exec_helpers import execute_notebook
from exec_helpers import NOTEBOOK_BACKEND
import hours_canon  # noqa: E402  (ENV-25b: список занятий Курса I)
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
C1 = "1. Дизайн и анализ экспериментов"
LECTURES = ["02", "05"]
LEC_DIR = {
    "02": f"{C1}/02. Введение в тестирование гипотез и дизайн AB",
    "05": f"{C1}/05. Методы ускорения AB тестов",
}
LEC = {k: f"{v}/lecture.ipynb" for k, v in LEC_DIR.items()}
ADR = "docs/decisions/0014-b14-portable-functions.md"
ANCHOR = {"02": "### Проверка корректности критерия", "05": "### [Predictive CUPED]"}
NEW_IDS = {
    k: ["b14-func-md", "b14-func", "b14-demo", "b14-check", "b14-plot", "b14-demo-md"] for k in LECTURES
}
PLOT_ID = "b14-plot"
FUNC_ID = "b14-func"
OUT_CELLS = ["b14-demo", "b14-check"]
CHECK_OK = "B14 сверка с лекцией: OK"
PLAIN_NAMES = ["compare_groups", "cuped"]

SITE_PAGES = {"02": "docs/course-1/l02.ipynb", "05": "docs/course-1/l05.ipynb"}
MKDOCS_YML = "mkdocs.yml"  # относительно built_site.out

# Ожидаемые тексты сигнатур (спека, раздел «Сигнатуры»)
EXPECTED_ARGS_COMPARE = [
    ("df", "pd.DataFrame", None), ("group_col", "str", None), ("value_col", "str", None),
    ("control", None, None), ("treatment", None, None),
]
EXPECTED_KW_COMPARE = [
    ("method", "str", "welch"), ("conf_level", "float", 0.95),
    ("n_resamples", "int", 2000), ("seed", "int", 0),
]
EXPECTED_ARGS_CUPED = [
    ("df", "pd.DataFrame", None), ("group_col", "str", None), ("value_col", "str", None),
    ("covariate_col", "str", None), ("control", None, None), ("treatment", None, None),
]
EXPECTED_KW_CUPED = [("conf_level", "float", 0.95)]
EXPECTED_FIELDS = [
    ("method", "str"), ("estimate", "float"), ("ci_low", "float"), ("ci_high", "float"),
    ("conf_level", "float"), ("p_value", "float"), ("se", "float | None"), ("n_control", "int"),
    ("n_treatment", "int"), ("details", "dict"),
]
FORBIDDEN_NAMES = {"plt", "sns", "matplotlib", "ipywidgets", "display", "print"}
FORBIDDEN_MODULES = ("matplotlib", "seaborn", "ipywidgets", "IPython")

# Детекторы (копии из tests/test_B01.py, tests/test_B03.py, tests/test_B04.py)
OLD = r"(?:1\.0[1-8]|2\.0[1-9]|2\.1[01]|3\.0[12])"
OLD_RE = re.compile(r"(?<![\d.,])" + OLD + r"(?![\d%])")
LINK_A = re.compile(r"(?i)(лекци|заняти|практик|семинар)\w*\s+\[?(\d\d|П\d)(?!\d)")
MARKER = "позже в курсе"
RA = re.compile(r"(?i)(незначим\w*|не\s+значим\w*|значимо\s+не\s+измен\w*)")
RB = re.compile(r"(?i)(безопасн\w*|не\s+ухудшил\w*|вреда\s+нет|никакого\s+вреда|всё\s+выполнено)")

# Детекторы чисел (INV-6)
LATEX = re.compile(r"\$\$.*?\$\$|\$[^$\n]*\$", re.S)
BACKTICK = re.compile(r"`[^`]*`")
URL = re.compile(r"https?://\S+")
CONF_LEVEL = re.compile(r"(?<![\d.,])0[.,]95(?!\d)|(?<!\d)95\s*%")
NUM = re.compile(r"(?<![\w.,])\d+(?:[.,]\d+)?(?!\w)")


# ---------------------------------------------------------------- git / ноутбуки
def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", check=True).stdout


def _task_commits():
    rows = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H\t%s").splitlines()]
    return [h for h, s in rows if s.startswith("B14a:")]


def _files_of(commit):
    return set(_git("show", "--name-only", "--format=", commit).splitlines())


COMMITS = _task_commits()
assert COMMITS, "нет коммитов с темой «B14a:»"
NB_COMMITS = [h for h in COMMITS if any(p.endswith(".ipynb") for p in _files_of(h))]
assert NB_COMMITS, "нет коммитов «B14a:», меняющих *.ipynb"
BASE = f"{NB_COMMITS[0]}^"
REV = os.environ.get("B14A_REV", NB_COMMITS[-1])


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


def _class_segment(k):
    src = _func_src(k)
    tree = ast.parse(src)
    hits = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "EffectResult"]
    assert len(hits) == 1, "класс EffectResult в b14-func не найден"
    return ast.get_source_segment(src, hits[0])


def _norm_num(s):
    return s.replace(",", ".")


# ---------------------------------------------------------------- INV-1
@pytest.mark.parametrize("k", LECTURES)
def test_inv_1_non_b14_cells_equal_base(k):
    """INV-1: список ячеек без b14-* равен списку ячеек BASE по dict-равенству (включая outputs)."""
    base = _cells(BASE, k)
    rev = [c for c in _cells(REV, k) if not _is_new(c)]
    assert [_cid(c) for c in rev] == [_cid(c) for c in base], "список id без b14-* отличается от BASE"
    diff = [i for i, (a, b) in enumerate(zip(rev, base)) if a != b]
    assert not diff, f"ячейки, отличающиеся от BASE (позиции без b14-*): {diff[:10]}"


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
    """INV-1: metadata.id равен имени; поле верхнего уровня id (если есть) — тому же значению;
    md-ячейки — markdown, b14-func/b14-demo/b14-check/b14-plot — code."""
    rev = _cells(REV, k)
    for name in NEW_IDS[k]:
        c = _find(rev, name)
        assert c.get("metadata", {}).get("id") == name, f"{name}: metadata.id не совпадает"
        if "id" in c:
            assert c["id"] == name, f"{name}: top-level id {c['id']!r} отличается"
        expected = "markdown" if name.endswith("-md") else "code"
        assert c["cell_type"] == expected, f"{name}: тип {c['cell_type']}, ожидался {expected}"


@pytest.mark.parametrize("k", LECTURES)
def test_inv_1_notebook_metadata_nbformat_equal(k):
    """INV-1: nb['metadata'], nbformat, nbformat_minor совпадают с BASE."""
    base, rev = _nb(BASE, LEC[k]), _nb(REV, LEC[k])
    for key in ("metadata", "nbformat", "nbformat_minor"):
        assert rev.get(key) == base.get(key), f"{key} изменён: BASE {base.get(key)!r}, REV {rev.get(key)!r}"


def test_inv_1_task_commit_files_within_allowed():
    """INV-1: файлы коммитов «B14a:» (против родителей) ⊂ «Можно менять» / «Входит» из спеки;
    оба ноутбука затронуты."""
    allowed = [re.compile("^" + re.escape(LEC[k]) + "$") for k in LECTURES] + [
        re.compile(r"^site/build_site\.py$"),
        re.compile(r"^docs/decisions/0014-b14-portable-functions\.md$"),
        re.compile(r"^(docs/PROGRESS\.md|IMPROVEMENT-BACKLOG\.md|specs/B14a\.md|tests/test_B14a\.py|tests/README\.md)$"),
        re.compile(r"^reports/.*B14a.*$"),
    ]
    files = set()
    for h in COMMITS:
        files |= _files_of(h)
    bad = sorted(p for p in files if not any(r.match(p) for r in allowed))
    assert not bad, f"файлы вне разрешённого списка: {bad}"
    missing = [LEC[k] for k in LECTURES if LEC[k] not in files]
    assert not missing, f"ноутбуки, которых нет в коммитах B14a: {missing}"


# ---------------------------------------------------------------- INV-2 (статика AST)
@pytest.mark.parametrize("k", LECTURES)
def test_inv_2_compare_groups_signature(k):
    """INV-2: compare_groups — df: pd.DataFrame, параметры и умолчания как в спеке, возврат EffectResult."""
    fn = _fn(_func_tree(k), "compare_groups")
    args = [(a.arg, ast.unparse(a.annotation) if a.annotation else None, None) for a in fn.args.args]
    assert args == EXPECTED_ARGS_COMPARE, f"позиционные параметры: {args}"
    assert [a.arg for a in fn.args.kwonlyargs] == [n for n, _, _ in EXPECTED_KW_COMPARE], \
        f"kwonly: {[a.arg for a in fn.args.kwonlyargs]}"
    for a, (name, ann, default) in zip(fn.args.kwonlyargs, EXPECTED_KW_COMPARE):
        assert ast.unparse(a.annotation) == ann, f"{name}: аннотация {ast.unparse(a.annotation)!r}"
    defaults = [ast.literal_eval(d) if d is not None else None for d in fn.args.kw_defaults]
    assert defaults == [d for _, _, d in EXPECTED_KW_COMPARE], f"умолчания kwonly: {defaults}"
    assert fn.returns is not None and ast.unparse(fn.returns) == "EffectResult", "возврат не EffectResult"


@pytest.mark.parametrize("k", LECTURES)
def test_inv_2_cuped_signature(k):
    """INV-2: cuped — df: pd.DataFrame, covariate_col: str, conf_level=0.95, возврат EffectResult.
    Только в 05 (в 02 cuped нет по спеке)."""
    tree = _func_tree(k)
    names = [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]
    if k == "02":
        assert "cuped" not in names, "cuped не должен быть в 02 (спека: cuped — в 05)"
        return
    fn = _fn(tree, "cuped")
    args = [(a.arg, ast.unparse(a.annotation) if a.annotation else None, None) for a in fn.args.args]
    assert args == EXPECTED_ARGS_CUPED, f"позиционные параметры: {args}"
    assert [a.arg for a in fn.args.kwonlyargs] == [n for n, _, _ in EXPECTED_KW_CUPED]
    assert ast.unparse(fn.args.kwonlyargs[0].annotation) == "float"
    assert ast.literal_eval(fn.args.kw_defaults[0]) == 0.95
    assert ast.unparse(fn.returns) == "EffectResult"


@pytest.mark.parametrize("k", LECTURES)
def test_inv_2_effect_result_dataclass_fields(k):
    """INV-2: EffectResult — @dataclass(frozen=True), поля в порядке спеки с аннотациями спеки."""
    src = _func_src(k)
    cls = [n for n in ast.parse(src).body if isinstance(n, ast.ClassDef) and n.name == "EffectResult"]
    assert len(cls) == 1, "класс EffectResult не найден"
    cls = cls[0]
    decos = [ast.unparse(d) for d in cls.decorator_list]
    assert decos == ["dataclass(frozen=True)"], f"декораторы: {decos}"
    fields = [(s.target.id, ast.unparse(s.annotation)) for s in cls.body if isinstance(s, ast.AnnAssign)]
    assert fields == EXPECTED_FIELDS, f"поля: {fields}"


def test_inv_2_effect_result_source_identical_in_02_and_05():
    """INV-2: исходник класса EffectResult (ast.get_source_segment) одинаков в 02 и 05."""
    s02, s05 = _class_segment("02"), _class_segment("05")
    assert s02 == s05, "класс EffectResult различается между 02 и 05"


@pytest.mark.parametrize("k", LECTURES)
def test_inv_2_no_plot_or_print_names_in_func(k):
    """INV-2: в b14-func нет имён plt, sns, matplotlib, ipywidgets, display, print и импортов их модулей."""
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
def test_inv_2_no_theta_key_in_details(k):
    """INV-2: в b14-func нет строки 'theta' (ни ключа, ни аргумента); cuped.details — ровно cuped_coef и
    variance_reduction."""
    tree = _func_tree(k)
    consts = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
    kws = [n.arg for n in ast.walk(tree) if isinstance(n, ast.keyword) and n.arg]
    assert "theta" not in consts and "theta" not in kws, "найден ключ или аргумент theta"
    if k == "05":
        fn = _fn(tree, "cuped")
        keys = set()
        for n in ast.walk(fn):
            if isinstance(n, ast.Dict):
                keys |= {ast.literal_eval(key) for key in n.keys if isinstance(key, ast.Constant)}
        assert {"cuped_coef", "variance_reduction"} <= keys, f"ключи details cuped: {keys}"
        assert "theta" not in keys


# ---------------------------------------------------------------- INV-3 (исполняемость, python -I)
RUNNER = r'''
import json, sys, types
import numpy as np
import pandas as pd

LECTURE = sys.argv[1]
mod = types.ModuleType("b14func")
sys.modules["b14func"] = mod
with open("func.py", encoding="utf-8") as fh:
    exec(compile(fh.read(), "b14-func", "exec"), mod.__dict__)
compare_groups = mod.compare_groups
EffectResult = mod.EffectResult
out = {}


def fin(x):
    return x is None or (isinstance(x, float) and np.isfinite(x)) or isinstance(x, (int, np.integer))


def summarize(res):
    d = {f: getattr(res, f) for f in ("method", "estimate", "ci_low", "ci_high", "conf_level", "p_value",
                                       "se", "n_control", "n_treatment")}
    d["details"] = res.details
    d["is_result"] = isinstance(res, EffectResult)
    return d


def run_case(f):
    try:
        f()
        return {"status": "ok"}
    except ValueError as e:
        return {"status": "ValueError", "msg": str(e)}
    except Exception as e:  # noqa: BLE001
        return {"status": "other", "type": type(e).__name__, "msg": str(e)}


if LECTURE == "02":
    rng = np.random.default_rng(2026)
    n_c, n_t, n_o = 150, 170, 60
    df = pd.DataFrame({
        "uid": np.arange(n_c + n_t + n_o),
        "arm": np.r_[np.zeros(n_c, int), np.ones(n_t, int), np.full(n_o, 2)],
        "metric": np.r_[rng.lognormal(6.0, 0.8, n_c), rng.lognormal(6.1, 0.9, n_t), rng.normal(1e4, 5, n_o)],
    })
    df.loc[df.index[-1], "metric"] = np.nan  # пропуск в строке третьей группы: должен игнорироваться
    c = df.loc[df["arm"] == 0, "metric"].to_numpy(float)
    t = df.loc[df["arm"] == 1, "metric"].to_numpy(float)
    out["true_diff"] = float(t.mean() - c.mean())
    out["n"] = [len(c), len(t)]
    for m in ("welch", "z", "bootstrap"):
        before = df.copy()
        res = compare_groups(df, "arm", "metric", control=0, treatment=1, method=m, seed=5)
        out[m] = summarize(res)
        out[m]["df_unchanged"] = bool(before.equals(df))
    r1 = compare_groups(df, "arm", "metric", 0, 1, method="bootstrap", seed=7)
    r2 = compare_groups(df, "arm", "metric", 0, 1, method="bootstrap", seed=7)
    r3 = compare_groups(df, "arm", "metric", 0, 1, method="bootstrap", seed=8)
    out["boot_same_seed_equal"] = bool(r1 == r2)
    out["boot_ci_1"] = [r1.ci_low, r1.ci_high]
    out["boot_ci_3"] = [r3.ci_low, r3.ci_high]
    base = df[df["arm"].isin([0, 1])]
    one = pd.concat([base[base["arm"] == 0], base[base["arm"] == 1].head(1)])
    nan_m = df.copy(); nan_m.loc[nan_m.index[0], "metric"] = np.nan
    nan_g = df.copy(); nan_g.loc[nan_g.index[0], "arm"] = np.nan
    cases = {
        "no_value_col": lambda: compare_groups(df, "arm", "nope", 0, 1),
        "no_group_col": lambda: compare_groups(df, "nope", "metric", 0, 1),
        "no_control_label": lambda: compare_groups(df, "arm", "metric", 9, 1),
        "no_treatment_label": lambda: compare_groups(df, "arm", "metric", 0, 9),
        "one_obs_treatment": lambda: compare_groups(one, "arm", "metric", 0, 1),
        "nan_metric_control": lambda: compare_groups(nan_m, "arm", "metric", 0, 1),
        "nan_group_col": lambda: compare_groups(nan_g, "arm", "metric", 0, 1),
        "unknown_method": lambda: compare_groups(df, "arm", "metric", 0, 1, method="mann"),
        "conf_zero": lambda: compare_groups(df, "arm", "metric", 0, 1, conf_level=0.0),
        "conf_one": lambda: compare_groups(df, "arm", "metric", 0, 1, conf_level=1.0),
        "conf_above": lambda: compare_groups(df, "arm", "metric", 0, 1, conf_level=1.5),
    }
else:
    rng = np.random.default_rng(2027)
    n_c, n_t, n_o = 200, 200, 50
    x = rng.normal(100, 15, n_c + n_t + n_o)
    grp = np.r_[np.zeros(n_c, int), np.ones(n_t, int), np.full(n_o, 2)]
    y = 0.7 * x + 5.0 * (grp == 1) + rng.normal(0, 10, n_c + n_t + n_o)
    df = pd.DataFrame({"user": np.arange(len(x)), "variant": grp, "spend": y, "spend_before": x})
    df.loc[df.index[-1], "spend"] = np.nan
    for m_name, fn in (("welch", lambda d: compare_groups(d, "variant", "spend", 0, 1)),
                       ("cuped", lambda d: mod.cuped(d, "variant", "spend", "spend_before", 0, 1))):
        before = df.copy()
        res = fn(df)
        out[m_name] = summarize(res)
        out[m_name]["df_unchanged"] = bool(before.equals(df))
    base = df[df["variant"].isin([0, 1])]
    one = pd.concat([base[base["variant"] == 0], base[base["variant"] == 1].head(1)])
    const = df.copy(); const["spend_before"] = 42.0
    nan_x = df.copy(); nan_x.loc[nan_x.index[0], "spend_before"] = np.nan
    nan_m = df.copy(); nan_m.loc[nan_m.index[0], "spend"] = np.nan
    nan_g = df.copy(); nan_g.loc[nan_g.index[0], "variant"] = np.nan
    cases = {
        "no_value_col": lambda: compare_groups(df, "variant", "nope", 0, 1),
        "no_group_col": lambda: compare_groups(df, "nope", "spend", 0, 1),
        "no_control_label": lambda: compare_groups(df, "variant", "spend", 9, 1),
        "no_treatment_label": lambda: compare_groups(df, "variant", "spend", 0, 9),
        "one_obs_treatment": lambda: compare_groups(one, "variant", "spend", 0, 1),
        "nan_metric_control": lambda: compare_groups(nan_m, "variant", "spend", 0, 1),
        "nan_group_col": lambda: compare_groups(nan_g, "variant", "spend", 0, 1),
        "unknown_method": lambda: compare_groups(df, "variant", "spend", 0, 1, method="mann"),
        "conf_zero": lambda: compare_groups(df, "variant", "spend", 0, 1, conf_level=0.0),
        "conf_one": lambda: compare_groups(df, "variant", "spend", 0, 1, conf_level=1.0),
        "conf_above": lambda: compare_groups(df, "variant", "spend", 0, 1, conf_level=1.5),
        "cuped_no_covariate": lambda: mod.cuped(df, "variant", "spend", "nope", 0, 1),
        "cuped_const_covariate": lambda: mod.cuped(const, "variant", "spend", "spend_before", 0, 1),
        "cuped_nan_covariate_control": lambda: mod.cuped(nan_x, "variant", "spend", "spend_before", 0, 1),
        "cuped_conf_zero": lambda: mod.cuped(df, "variant", "spend", "spend_before", 0, 1, conf_level=0.0),
    }

out["errors"] = {name: run_case(f) for name, f in cases.items()}
print(json.dumps(out, ensure_ascii=False, default=float))
'''

CASES = {
    "02": ["no_value_col", "no_group_col", "no_control_label", "no_treatment_label", "one_obs_treatment",
           "nan_metric_control", "nan_group_col", "unknown_method", "conf_zero", "conf_one", "conf_above"],
    "05": ["no_value_col", "no_group_col", "no_control_label", "no_treatment_label", "one_obs_treatment",
           "nan_metric_control", "nan_group_col", "unknown_method", "conf_zero", "conf_one", "conf_above",
           "cuped_no_covariate", "cuped_const_covariate", "cuped_nan_covariate_control", "cuped_conf_zero"],
}


def _run_in_tmp(code_text, args, timeout=120):
    with tempfile.TemporaryDirectory(prefix="b14a_") as tmp:
        tmp_path = Path(tmp)
        (tmp_path / "func.py").write_text(code_text, encoding="utf-8")
        (tmp_path / "run.py").write_text(RUNNER, encoding="utf-8")
        env = {**os.environ, "MPLBACKEND": "Agg"}
        p = subprocess.run([sys.executable, "-I", "run.py", *args], cwd=tmp, capture_output=True, text=True,
                           encoding="utf-8", timeout=timeout, env=env)
        return p


@lru_cache(maxsize=None)
def _runner_result(k):
    p = _run_in_tmp(_func_src(k), [k])
    assert p.returncode == 0, f"runner завершился с кодом {p.returncode}: {p.stderr[-1500:]}"
    return json.loads(p.stdout.strip().splitlines()[-1])


@pytest.mark.parametrize("k", LECTURES)
def test_inv_3_a_func_alone_exit_zero(k):
    """INV-3(а): источник b14-func сам по себе исполняется `python -I` с кодом 0 (без других ячеек)."""
    with tempfile.TemporaryDirectory(prefix="b14a_alone_") as tmp:
        Path(tmp, "func.py").write_text(_func_src(k), encoding="utf-8")
        p = subprocess.run([sys.executable, "-I", "func.py"], cwd=tmp, capture_output=True, text=True,
                           encoding="utf-8", timeout=120, env={**os.environ, "MPLBACKEND": "Agg"})
    assert p.returncode == 0, f"код {p.returncode}\nstderr:\n{p.stderr[-1500:]}"


@pytest.mark.parametrize("k", LECTURES)
def test_inv_3_b_results_are_valid_effect_results(k):
    """INV-3(б): на DataFrame теста (другие колонки, метки 0/1, третья группа с пропуском) результат —
    EffectResult, поля конечны, ci_low ≤ estimate ≤ ci_high, 0 ≤ p ≤ 1, df не изменён."""
    r = _runner_result(k)
    methods = ["welch", "z", "bootstrap"] if k == "02" else ["welch", "cuped"]
    for m in methods:
        s = r[m]
        assert s["is_result"], f"{m}: результат не EffectResult"
        assert s["method"] == m, f"{m}: method={s['method']!r}"
        for f in ("estimate", "ci_low", "ci_high", "p_value", "conf_level"):
            assert isinstance(s[f], (int, float)) and math.isfinite(s[f]), f"{m}: {f}={s[f]!r} не конечно"
        assert s["se"] is None or (isinstance(s["se"], (int, float)) and math.isfinite(s["se"])), \
            f"{m}: se={s['se']!r}"
        assert s["ci_low"] <= s["estimate"] <= s["ci_high"], f"{m}: интервал не содержит оценку {s}"
        assert 0 <= s["p_value"] <= 1, f"{m}: p={s['p_value']}"
        assert s["df_unchanged"] is True, f"{m}: df изменён"
    if k == "02":
        assert r["welch"]["se"] is not None and r["bootstrap"]["se"] is None, "se у bootstrap должен быть None"
        assert r["n"] == [150, 170], f"n: {r['n']}"
    else:
        assert r["cuped"]["details"].keys() == {"cuped_coef", "variance_reduction"}, r["cuped"]["details"]
        assert all(math.isfinite(v) for v in r["cuped"]["details"].values()), r["cuped"]["details"]


@pytest.mark.parametrize("k", LECTURES)
def test_inv_3_b_other_group_rows_ignored(k):
    """INV-3(б): строки третьей группы не влияют на оценку (estimate = mean(treatment) − mean(control))."""
    r = _runner_result(k)
    if k == "02":
        # эталон в RUNNER: t.mean() − c.mean() по двум группам; строка третьей группы имеет NaN и 1e4
        expected = r["true_diff"]
        assert math.isclose(r["welch"]["estimate"], expected, rel_tol=1e-12), (r["welch"]["estimate"], expected)
        assert math.isclose(r["z"]["estimate"], expected, rel_tol=1e-12), (r["z"]["estimate"], expected)
    else:
        # в 05 третья группа с NaN в spend и средним 0; при её учёте оценка сместилась бы к нулю
        assert math.isfinite(r["welch"]["estimate"]) and math.isfinite(r["cuped"]["estimate"])
        assert r["welch"]["n_control"] == 200 and r["welch"]["n_treatment"] == 200, r["welch"]


@pytest.mark.parametrize("k", LECTURES)
def test_inv_3_c_value_error_cases(k):
    """INV-3(в): каждый случай ValueError из спеки поднимает ValueError с русским сообщением."""
    errs = _runner_result(k)["errors"]
    for name in CASES[k]:
        assert name in errs, f"нет результата случая {name}"
        e = errs[name]
        assert e["status"] == "ValueError", f"{name}: {e}"
        assert re.search(r"[А-Яа-яЁё]", e["msg"]), f"{name}: сообщение не на русском: {e['msg']!r}"


@pytest.mark.parametrize("k", ["02"])
def test_inv_3_d_bootstrap_seed_reproducible(k):
    """INV-3(г): bootstrap с одинаковым seed даёт равные результаты; с другим seed — другой CI."""
    r = _runner_result(k)
    assert r["boot_same_seed_equal"] is True, "одинаковый seed дал разный результат"
    assert r["boot_ci_1"] != r["boot_ci_3"], f"разные seed дали одинаковый CI: {r['boot_ci_1']}"


# ---------------------------------------------------------------- INV-4 (эквивалентность, в процессе pytest)
def _exec_func(k):
    name = f"b14func_inv4_{k}"
    mod = types.ModuleType(name)
    sys.modules[name] = mod
    exec(compile(_func_src(k), "b14-func", "exec"), mod.__dict__)
    return mod


def _welch_ref(c, t, conf_level=0.95):
    nc, nt = len(c), len(t)
    vc, vt = c.var(ddof=1) / nc, t.var(ddof=1) / nt
    d = t.mean() - c.mean()
    se = math.sqrt(vc + vt)
    nu = (vc + vt) ** 2 / (vc ** 2 / (nc - 1) + vt ** 2 / (nt - 1))
    q = stats.t.ppf(1 - (1 - conf_level) / 2, nu)
    return d, se, nu, stats.ttest_ind(t, c, equal_var=False).pvalue, d - q * se, d + q * se


def _data_02(seed=12345):
    rng = np.random.default_rng(seed)
    c = rng.lognormal(6.0, 1.0, 180)
    t = rng.lognormal(6.05, 1.0, 220)
    import pandas as pd
    df = pd.concat([
        pd.DataFrame({"arm": "control", "metric": c}),
        pd.DataFrame({"arm": "other", "metric": rng.normal(0, 1, 40)}),
        pd.DataFrame({"arm": "treatment", "metric": t}),
    ], ignore_index=True)
    return df, c, t


@pytest.mark.parametrize("k", ["02"])
def test_inv_4_welch_and_z_match_scipy_formulas(k):
    """INV-4: welch — оценка, p (ttest_ind equal_var=False), CI с ν Уэлча–Саттертуэйта (rtol 1e-10);
    z — p = 2·norm.sf(|d/SE|), SE с ddof=1, CI с нормальным квантилем (rtol 1e-10)."""
    mod = _exec_func(k)
    df, c, t = _data_02()
    w = mod.compare_groups(df, "arm", "metric", control="control", treatment="treatment", method="welch")
    d, se, nu, p, lo, hi = _welch_ref(c, t)
    assert math.isclose(w.estimate, d, rel_tol=1e-10), (w.estimate, d)
    assert math.isclose(w.p_value, p, rel_tol=1e-10), (w.p_value, p)
    assert math.isclose(w.ci_low, lo, rel_tol=1e-10), (w.ci_low, lo)
    assert math.isclose(w.ci_high, hi, rel_tol=1e-10), (w.ci_high, hi)
    assert math.isclose(w.se, se, rel_tol=1e-10), (w.se, se)
    assert math.isclose(w.details["df"], nu, rel_tol=1e-10), (w.details["df"], nu)

    z = mod.compare_groups(df, "arm", "metric", control="control", treatment="treatment", method="z")
    se_z = math.sqrt(c.var(ddof=1) / len(c) + t.var(ddof=1) / len(t))
    dz = t.mean() - c.mean()
    p_z = 2 * stats.norm.sf(abs(dz / se_z))
    assert math.isclose(z.estimate, dz, rel_tol=1e-10), (z.estimate, dz)
    assert math.isclose(z.se, se_z, rel_tol=1e-10), (z.se, se_z)
    assert math.isclose(z.p_value, p_z, rel_tol=1e-10), (z.p_value, p_z)
    q = stats.norm.ppf(0.975)
    assert math.isclose(z.ci_low, dz - q * se_z, rel_tol=1e-10)
    assert math.isclose(z.ci_high, dz + q * se_z, rel_tol=1e-10)


def _bootstrap_lecture_fn():
    """Тело bootstrap_compare_means извлекается из ячейки 02 (REV) через ast и исполняется как есть."""
    cells = _cells(REV, "02")
    hits = [c for c in cells if "def bootstrap_compare_means(" in _src(c)]
    assert len(hits) == 1, f"ячеек с bootstrap_compare_means: {len(hits)}"
    src = _src(hits[0])
    node = [n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "bootstrap_compare_means"]
    assert len(node) == 1
    seg = ast.get_source_segment(src, node[0])
    ns = {"np": np, "Optional": typing.Optional, "FloatArray": np.ndarray, "BootstrapResult": dict}
    exec(compile(seg, "bootstrap_compare_means", "exec"), ns)
    return ns["bootstrap_compare_means"]


@pytest.mark.parametrize("k", ["02"])
def test_inv_4_bootstrap_equals_lecture_copy(k):
    """INV-4: bootstrap compare_groups = bootstrap_compare_means из ячейки 02 при том же seed
    (оценка, CI и p — atol 1e-12)."""
    mod = _exec_func(k)
    lec_boot = _bootstrap_lecture_fn()
    df, c, t = _data_02(seed=999)
    for seed in (14, 2):
        ours = mod.compare_groups(df, "arm", "metric", control="control", treatment="treatment",
                                  method="bootstrap", seed=seed)
        ref = lec_boot(c, t, n_resamples=2_000, confidence_level=0.95, seed=seed)
        assert abs(ours.estimate - ref["difference"]) <= 1e-12, (ours.estimate, ref["difference"])
        assert abs(ours.ci_low - ref["ci_lower"]) <= 1e-12, (ours.ci_low, ref["ci_lower"])
        assert abs(ours.ci_high - ref["ci_upper"]) <= 1e-12, (ours.ci_high, ref["ci_upper"])
        assert abs(ours.p_value - ref["p_value"]) <= 1e-12, (ours.p_value, ref["p_value"])


@pytest.mark.parametrize("k", ["05"])
def test_inv_4_cuped_matches_numpy_pooled_reference(k):
    """INV-4: cuped — оценка = независимая numpy-реализация пулового коэффициента (rtol 1e-9);
    p и CI = welch на Y′ (rtol 1e-10); variance_reduction = 1 − Var(Y′)/Var(Y) по пулу (rtol 1e-9)."""
    import pandas as pd
    mod = _exec_func(k)
    rng = np.random.default_rng(777)
    xc = rng.normal(100, 15, 300)
    xt = rng.normal(100, 15, 300)
    yc = 0.6 * xc + rng.normal(0, 12, 300)
    yt = 0.6 * xt + 4.0 + rng.normal(0, 12, 300)
    df = pd.concat([
        pd.DataFrame({"variant": 0, "spend": yc, "pre": xc}),
        pd.DataFrame({"variant": 2, "spend": rng.normal(0, 1, 30), "pre": rng.normal(0, 1, 30)}),
        pd.DataFrame({"variant": 1, "spend": yt, "pre": xt}),
    ], ignore_index=True)
    res = mod.cuped(df, "variant", "spend", "pre", control=0, treatment=1)
    x = np.r_[xc, xt]
    y = np.r_[yc, yt]
    xbar = x.mean()
    k_ref = np.sum((x - xbar) * (y - y.mean())) / np.sum((x - xbar) ** 2)
    assert math.isclose(res.details["cuped_coef"], k_ref, rel_tol=1e-9), (res.details["cuped_coef"], k_ref)
    yadj = y - k_ref * (x - xbar)
    ac, at = yadj[:300], yadj[300:]
    d, se, nu, p, lo, hi = _welch_ref(ac, at)
    assert math.isclose(res.estimate, d, rel_tol=1e-9), (res.estimate, d)
    assert math.isclose(res.p_value, p, rel_tol=1e-10), (res.p_value, p)
    assert math.isclose(res.ci_low, lo, rel_tol=1e-10), (res.ci_low, lo)
    assert math.isclose(res.ci_high, hi, rel_tol=1e-10), (res.ci_high, hi)
    vr = 1 - yadj.var() / y.var()
    assert math.isclose(res.details["variance_reduction"], vr, rel_tol=1e-9), (res.details["variance_reduction"], vr)


@pytest.mark.parametrize("k", LECTURES)
def test_inv_4_saved_check_output_ok_and_no_errors(k):
    """INV-4 (REV): сохранённый вывод b14-check содержит «B14 сверка с лекцией: OK»; в b14-* нет error-выводов."""
    cells = _cells(REV, k)
    check = _find(cells, "b14-check")
    assert CHECK_OK in _stream(check), "в сохранённом выводе b14-check нет строки OK"
    errs = [cid for cid in NEW_IDS[k] for c in [_find(cells, cid)]
            if any(o.get("output_type") == "error" for o in c.get("outputs", []))]
    assert not errs, f"error-выводы в ячейках: {errs}"


def _run_nb_slow(k, monkeypatch):
    """Исполнение через nbclient. Парсинг — json; nbformat нужен только чтобы передать nbclient
    NotebookNode из уже разобранного json (nbclient не принимает dict)."""
    import nbformat
    raw = _nb(REV, LEC[k])
    for c in raw["cells"]:  # nbformat.reads склеивает source-список в строку; nbclient ожидает строку
        c["source"] = _src(c)
    nb = nbformat.from_dict(raw)
    return execute_notebook(nb, cwd=ROOT / LEC_DIR[k], backend=NOTEBOOK_BACKEND[k], cell_timeout=900, lesson=k)


@pytest.mark.slow
@pytest.mark.parametrize("k", LECTURES)
def test_inv_4_slow_full_execution_stream_matches_saved(k, monkeypatch):
    """INV-4 (slow): полное исполнение 02 и 05 через nbclient (MPLBACKEND=Agg) без исключений;
    stream-вывод b14-demo и b14-check совпадает с сохранённым. Запуск последовательный (не параллельно)."""
    nb = _run_nb_slow(k, monkeypatch)  # nbclient бросит CellExecutionError при ошибке ячейки
    saved = {cid: _find(_cells(REV, k), cid) for cid in OUT_CELLS}
    for cid in OUT_CELLS:
        fresh = _find(nb["cells"], cid)
        assert _stream(fresh) == _stream(saved[cid]), f"{cid}: stream отличается от сохранённого"
    assert CHECK_OK in _stream(_find(nb["cells"], "b14-check")), "при полном прогоне нет строки OK"


# ---------------------------------------------------------------- INV-5 (свёртка и сайт)
@pytest.mark.parametrize("k", LECTURES)
def test_inv_5_plot_cell_folded_with_output(k):
    """INV-5: b14-plot — source_hidden=true, tags содержит hide-input, первая строка «# @title Код графика»,
    сохранён вывод image/png."""
    c = _find(_cells(REV, k), PLOT_ID)
    assert c.get("metadata", {}).get("jupyter", {}).get("source_hidden") is True, "source_hidden не true"
    assert "hide-input" in c.get("metadata", {}).get("tags", []), "нет тега hide-input"
    assert _src(c).split("\n")[0] == "# @title Код графика", f"первая строка: {_src(c).split(chr(10))[0]!r}"
    png = [o for o in c.get("outputs", []) if "image/png" in o.get("data", {})]
    assert png, "нет сохранённого вывода image/png"


@pytest.mark.parametrize("k", LECTURES)
def test_inv_5_no_plotting_outside_plot_cell(k):
    """INV-5: вне b14-plot в блоке b14-* нет вызовов plt., ax. и .plot(."""
    bad = []
    for c in _new_cells(k):
        if _cid(c) == PLOT_ID:
            continue
        for m in re.finditer(r"\bplt\.|\bax\.|\.plot\(", _src(c)):
            bad.append((_cid(c), m.group(0)))
    assert not bad, f"графические вызовы вне b14-plot: {bad}"


@pytest.fixture(scope="module")
def site_build_proc(built_site):
    p = built_site.proc
    return p


def test_inv_7_build_site_exit_zero(site_build_proc):
    """INV-7: python3 site/build_site.py — код 0 и печатает «lessons:»."""
    assert site_build_proc.returncode == 0, site_build_proc.stderr[-1500:]
    assert "lessons:" in site_build_proc.stdout, site_build_proc.stdout[-500:]


@pytest.mark.parametrize("k", LECTURES)
def test_inv_5_site_details_before_hide_input(k, site_build_proc, built_site):
    """INV-5 (сайт): перед каждой code-ячейкой с тегом hide-input стоит md-ячейка, начинающаяся с <details>;
    копия кода в details = source code-ячейки, из которого удалена только ведущая строка `# @title`
    (директива Colab, если она первая); `# @title` в другой позиции — обычный комментарий и сохраняется
    (VIS-15, вариант (б)); plot_effects на месте."""
    def _details_code(text):
        m = re.search(r"```python\n(.*?)\n```", text, re.S)
        assert m, f"в details нет блока python: {text[:80]!r}"
        return m.group(1)

    def _expected_copy(src):
        lines = src.split("\n")
        if lines and lines[0].lstrip().startswith("# @title"):
            lines = lines[1:]
        return "\n".join(lines)

    assert site_build_proc.returncode == 0, "build_site.py не отработал"
    page = built_site.out / SITE_PAGES[k]
    nb = json.loads(page.read_text(encoding="utf-8"))
    cells = nb["cells"]
    hidden = [i for i, c in enumerate(cells) if "hide-input" in c.get("metadata", {}).get("tags", [])]
    assert len(hidden) == 1, f"ячеек hide-input на странице {k}: {len(hidden)}"
    i = hidden[0]
    prev = cells[i - 1]
    assert prev["cell_type"] == "markdown", "перед hide-input не markdown-ячейка"
    text = _src(prev)
    assert text.startswith("<details>"), f"перед hide-input: {text[:40]!r}"
    assert "plot_effects" in text, "в details нет plot_effects"
    assert _details_code(text).strip("\n") == _expected_copy(_src(cells[i])).strip("\n"), \
        "details — не копия source code-ячейки (минус только ведущая строка # @title)"


def test_inv_5_mkdocs_remove_input_tags(site_build_proc, built_site):
    """INV-5 (сайт): site_build/mkdocs.yml содержит remove_input_tags с hide-input."""
    assert site_build_proc.returncode == 0, "build_site.py не отработал"
    text = (built_site.out / MKDOCS_YML).read_text(encoding="utf-8")
    pat = re.compile(r"remove_tag_config:\s*\n\s*remove_input_tags:\s*\n\s*-\s*hide-input")
    assert pat.search(text), "в mkdocs.yml нет remove_tag_config/remove_input_tags/hide-input"


COURSE_DIR = ROOT / C1  # ENV-25b: корпус — ноутбуки Курса I, как их перебирает site/build_site.py


def _course_notebooks():
    """ENV-25b: ноутбуки корпуса — `*.ipynb` занятий Курса I (по одному на занятие, ровно hours_canon.PAIRS), а не все
    `*.ipynb` репозитория: сборки и офлайн-бандлы (site_build/, dist/, env/notebooks, временные каталоги pytest) несут
    копии practice.ipynb с теми же тегами solution и завышали счётчик в 10 раз ((55, 550) в Docker)."""
    folders = {p.name.split(". ", 1)[0]: p for p in COURSE_DIR.iterdir() if p.is_dir()}
    nbs = []
    for k in hours_canon.PAIRS:
        found = sorted(folders[k].glob("*.ipynb"))
        assert len(found) == 1, (k, found)
        nbs += found
    return nbs


def _solution_count(paths):
    return sum(1 for p in paths for c in json.loads(p.read_text(encoding="utf-8")).get("cells", [])
               if c.get("cell_type") == "code" and "solution" in c.get("metadata", {}).get("tags", []))


def _course_solution_count():
    return _solution_count(_course_notebooks())


def test_inv_5_solution_details_count_matches_tags(site_build_proc, built_site):
    """INV-5 (сайт): число «<summary>Решение» в страницах сайта = числу code-ячеек с тегом solution в корпусе."""
    assert site_build_proc.returncode == 0, "build_site.py не отработал"
    site_count = 0
    for p in (built_site.out / "docs").rglob("*.ipynb"):
        site_count += p.read_text(encoding="utf-8").count("<summary>Решение")
    assert site_count == _course_solution_count(), (site_count, _course_solution_count())


def test_inv_5_solution_count_corpus_is_course_only_and_sees_tags(tmp_path):
    """ENV-25b (защита уточнения корпуса, детекторы): (1) корпус — ровно 24 ноутбука занятий Курса I, по одному в папке;
    копия ноутбука вне каталога курса (сборка, офлайн-бандл, временный каталог) в корпус не попадает; (2) детекторы:
    без тега solution в одной code-ячейке счётчик меньше ровно на 1, с лишним тегом — больше ровно на 1, пустой
    список путей — 0."""
    nbs = _course_notebooks()
    assert len(nbs) == len(hours_canon.PAIRS) == 24
    assert {p.name for p in nbs} == {"lecture.ipynb", "practice.ipynb"}
    assert all(p.parent.parent == COURSE_DIR for p in nbs) and len({p.parent for p in nbs}) == 24
    total = _solution_count(nbs)
    assert total >= 4 * len(hours_canon.SEMINARS), total
    copy_nb = tmp_path / "bundle" / "env" / "notebooks" / "p3" / "practice.ipynb"
    copy_nb.parent.mkdir(parents=True)
    copy_nb.write_bytes(next(p for p in nbs if p.name == "practice.ipynb").read_bytes())
    assert _solution_count([copy_nb]) >= 4 and _solution_count(_course_notebooks()) == total, "копия вне курса попала в корпус"
    src = next(p for p in nbs if p.name == "practice.ipynb")
    nb = json.loads(src.read_text(encoding="utf-8"))
    code = [i for i, c in enumerate(nb["cells"]) if c.get("cell_type") == "code"]
    tagged = [i for i in code if "solution" in nb["cells"][i].get("metadata", {}).get("tags", [])]
    untagged = [i for i in code if i not in tagged]
    assert tagged and untagged
    less, more = copy.deepcopy(nb), copy.deepcopy(nb)
    less["cells"][tagged[0]]["metadata"]["tags"].remove("solution")
    more["cells"][untagged[0]]["metadata"].setdefault("tags", []).append("solution")
    base = _solution_count([src])
    one = tmp_path / "one.ipynb"
    for mutated, delta in ((nb, 0), (less, -1), (more, 1)):
        one.write_text(json.dumps(mutated, ensure_ascii=False), encoding="utf-8")
        assert _solution_count([one]) == base + delta, delta
    assert _solution_count([]) == 0


# ---------------------------------------------------------------- INV-6 (текст)
def _md_text(k, cid):
    return _src(_find(_cells(REV, k), cid))


def _md_new_ids(k):
    return [cid for cid in NEW_IDS[k] if cid.endswith("-md")]


@pytest.mark.parametrize("k", LECTURES)
def test_inv_6_numbers_in_md_are_in_outputs(k):
    """INV-6: числа в b14-*-md (без LaTeX, кода в бэктиках, URL, номеров занятий в ссылках, 0.95/95%)
    встречаются в stream-выводах b14-demo/b14-check той же лекции."""
    cells = _cells(REV, k)
    stream_nums = set()
    for cid in OUT_CELLS:
        stream_nums |= {_norm_num(x) for x in NUM.findall(_stream(_find(cells, cid)))}
    bad = {}
    for cid in _md_new_ids(k):
        t = _md_text(k, cid)
        t = LATEX.sub(" ", t)
        t = BACKTICK.sub(" ", t)
        t = URL.sub(" ", t)
        t = LINK_A.sub(" ", t)
        t = CONF_LEVEL.sub(" ", t)
        found = {_norm_num(x) for x in NUM.findall(t)}
        extra = sorted(found - stream_nums)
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
    """INV-6: ссылка на занятие с большим номером, чем у текущей лекции, сопровождается «позже в курсе»
    (детектор test_B03: маркер в тексте после ссылки). Ссылки назад допустимы."""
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


def test_inv_6_required_phrases():
    """INV-6: в b14-func-md 05 — «до начала теста»; в b14-func-md 02 — «одна строка» и «единиц[аы] рандомизации»."""
    t05 = _md_text("05", "b14-func-md")
    assert "до начала теста" in t05, "в 05 нет «до начала теста»"
    t02 = _md_text("02", "b14-func-md")
    assert re.search(r"(?i)одна строка", t02), "в 02 нет «одна строка»"
    assert re.search(r"единиц[аы] рандомизации", t02), "в 02 нет «единиц[аы] рандомизации»"


def test_inv_6_adr_exists_with_d1_to_d5():
    """INV-6: docs/decisions/0014-b14-portable-functions.md на REV существует и содержит D1…D5."""
    try:
        text = _git("show", f"{REV}:{ADR}")
    except subprocess.CalledProcessError:
        pytest.fail(f"нет {ADR} на REV")
    missing = [f"D{i}" for i in range(1, 6) if f"D{i}" not in text]
    assert not missing, f"в ADR нет: {missing}"


# ---------------------------------------------------------------- INV-7 (регрессия)
def test_inv_7_task_commits_do_not_touch_frozen_files():
    """INV-7: коммиты «B14a:» не меняют README занятий и курса, PLAN.md, tests/hours_canon.py, данные."""
    files = set()
    for h in COMMITS:
        files |= _files_of(h)
    frozen = [p for p in files
              if p == "PLAN.md" or p == "tests/hours_canon.py" or "/data/" in p or p.startswith("data/")
              or (p.endswith("README.md") and p != "tests/README.md")]
    assert not frozen, f"задача меняет запрещённые файлы: {frozen}"
