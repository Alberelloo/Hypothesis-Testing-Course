"""Тесты B11: блок «MDE и длительность на своих данных» (часть 1) в лекции 06. INV-1…INV-6 из specs/B11.md.

Объекты проверки:
- Коммиты задачи — тема начинается с «B11:». BASE = родитель первого коммита «B11:».
  REV = последний коммит «B11:» (env B11_REV переопределяет; по конвенции tests/README.md).
- INV-1, INV-2, INV-3, INV-5 — состояние REV. INV-4 (исполнение и функции) и INV-6 — состояние HEAD.
- Ноутбуки парсятся через json.loads(git show ...). nbformat нужен только для nbclient в INV-4(a).
- id ячейки: metadata.id, а если его нет — top-level id (у gen054…gen056 metadata пустая).
- INV-4(a) — полное исполнение ноутбука через nbclient, помечено @pytest.mark.slow.
- INV-4(b) — функции из ячейки b11-func: exec «imports + ячейки B11_CODE» в namespace, быстрые тесты.
- INV-5(а): URL вырезаются из markdown перед поиском чисел (в %-кодировке пути встречается «0%»).
  Остальные правила INV-5 — как в спеке.
"""
import ast
import json
import os
import re
import subprocess
import sys
import urllib.parse
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from exec_helpers import execute_notebook

sys.path.insert(0, str(Path(__file__).parent))
import numcheck  # noqa: E402  (Q11: сверка чисел по значению)

ROOT = Path(__file__).resolve().parents[1]
C1 = "1. Дизайн и анализ экспериментов"
DIR06 = f"{C1}/06. Подбор уровня значимости и размера выборки теста"
NB06 = f"{DIR06}/lecture.ipynb"
README06 = f"{DIR06}/README.md"
ADR = "docs/decisions/0012-b11-mde-duration.md"
GH_TREE = "https://github.com/Alberelloo/Hypothesis-Testing-Course/tree/main/"
MARKER = ", позже в курсе"
URL_RE = re.compile(r"\]\([^)]*\)")
NUM_RE = re.compile(r"-?\d+[.,]\d+%?|\d+%")
B11_LINE_RE = re.compile(r"^B11-[A-Z]+: .*$", re.M)

# Порядок и состав (спека, раздел «Порядок ячеек на HEAD»)
PART1 = ["b11-intro", "b11-gen", "b11-weekly-md", "b11-weekly", "b11-returning-md", "b11-returning",
         "b11-ratio-md", "b11-ratio", "b11-cuped-md", "b11-cuped", "b11-func-md", "b11-func",
         "b11-summary", "b11-check"]
PART2 = "b11-part2"
APPENDIX = "b11-appendix"
B11_CODE = ["b11-gen", "b11-weekly", "b11-returning", "b11-ratio", "b11-cuped", "b11-func"]
MOVED = ["alpha_half", "9H4avXL1IlTQ", "5tEXR087UVwn", "sZkaUkXFI9HZ", "WHFL-ClHJW9a", "o_aMUlYEUDto",
         "wpsZo1j_QLyq", "gen054", "gen055", "gen056"]
EDITED = ["0", "b10d2-06-corpus", "Mm4jFhn1RXHT"]
NEW_IDS = PART1 + [PART2, APPENDIX]
ALLOWED_NUMBERS = {"5%", "80%", "2.5%", "0.05", "0.5", "0.8", "0.9", "0.95", "0.6", "1.1", "1.2", "1.3"}
ALLOWED_IMPORT_ROOTS = {"numpy", "pandas", "scipy", "matplotlib"}
ALLOWED_FILE_RES = [
    re.compile(r"^" + re.escape(DIR06) + r"/(lecture\.ipynb|README\.md)$"),
    re.compile(r"^docs/decisions/0012-b11-mde-duration\.md$"),
    re.compile(r"^(docs/PROGRESS\.md|IMPROVEMENT-BACKLOG\.md|tests/test_B11\.py|tests/README\.md|specs/B11\.md)$"),
    re.compile(r"^reports/.*B11.*$"),
]


# ---------------------------------------------------------------- хелперы git / ноутбук
def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", check=True).stdout


def _task_commits():
    rows = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H\t%s").splitlines()]
    return [h for h, s in rows if s.startswith("B11:")]


def _files_of(commit):
    return set(_git("show", "--name-only", "--format=", commit).splitlines())


COMMITS = _task_commits()
assert COMMITS, "нет коммитов с темой «B11:»"
BASE = f"{COMMITS[0]}^"
REV = os.environ.get("B11_REV", COMMITS[-1])
HEAD = "HEAD"


def _nb(rev, path):
    return json.loads(_git("show", f"{rev}:{path}"))


def _j(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _src(c):
    return _j(c.get("source", ""))


def _cid(c):
    return c.get("metadata", {}).get("id") or c.get("id")


def _cells(rev, path=NB06):
    return _nb(rev, path)["cells"]


def _by_id(cells):
    ids = [_cid(c) for c in cells]
    assert len(set(ids)) == len(ids), "дублирующиеся id ячеек"
    return dict(zip(ids, cells))


def _outputs_text(cell):
    parts = []
    for o in cell.get("outputs", []):
        if o.get("output_type") == "stream":
            parts.append(_j(o.get("text", "")))
        elif "data" in o:
            parts.append(_j(o["data"].get("text/plain", "")))
    return "\n".join(parts)


def _code_ids_in(cells):
    return [_cid(c) for c in cells if c.get("cell_type") == "code"]


def _rev_b11_md():
    """Склейка source markdown-ячеек b11-* на REV (B11_MD = остальные b11-*, кроме кода)."""
    return "\n".join(_src(c) for c in _cells(REV)
                     if str(_cid(c) or "").startswith("b11-") and _cid(c) not in B11_CODE)


def _rev_b11_code_outputs():
    """Ячейки B11_CODE на REV (code-ячейки как источник чисел для numcheck, Q11)."""
    by = _by_id(_cells(REV))
    return [by[cid] for cid in B11_CODE]


# ---------------------------------------------------------------- INV-1
def expected_order(base_ids):
    """Порядок REV из спеки: BASE без MOVED; part1 после imports; part2 перед TjugF4mEWRAi;
    после Mm4jFhn1RXHT — b11-appendix и MOVED."""
    out = []
    for i in base_ids:
        if i in MOVED:
            continue
        if i == "TjugF4mEWRAi":
            out.append(PART2)
        out.append(i)
        if i == "imports":
            out += PART1
        if i == "Mm4jFhn1RXHT":
            out.append(APPENDIX)
            out += MOVED
    return out


def test_inv_1_order_matches_spec():
    """INV-1: список metadata.id (с top-level id) REV равен списку из раздела «Порядок ячеек на HEAD»."""
    base_ids = [_cid(c) for c in _cells(BASE)]
    rev_ids = [_cid(c) for c in _cells(REV)]
    exp = expected_order(base_ids)
    if rev_ids != exp:
        k = next((i for i, (a, b) in enumerate(zip(rev_ids, exp)) if a != b), min(len(rev_ids), len(exp)))
        pytest.fail(f"порядок REV отличается с позиции {k}: REV {rev_ids[k:k + 3]} ожидалось {exp[k:k + 3]}; "
                    f"длины REV {len(rev_ids)}, ожидалось {len(exp)}")


def test_inv_1_unchanged_cells_equal_base():
    """INV-1: для каждого id BASE, кроме 0, b10d2-06-corpus, Mm4jFhn1RXHT, ячейка REV == BASE как dict
    (включая перенесённые MOVED: их содержимое не менялось)."""
    base = _by_id(_cells(BASE))
    rev = _by_id(_cells(REV))
    changed = [cid for cid, bc in base.items() if cid not in EDITED and rev.get(cid) != bc]
    assert not changed, f"ячейки, отличающиеся от BASE: {changed}"


def test_inv_1_cell0_first_line_kept_and_georgiev_paragraph():
    """INV-1 / правка «0»: первая строка без изменений; абзац «Часть 2 опирается на 11-ю главу…» на месте."""
    base0 = _src(_by_id(_cells(BASE))["0"])
    rev0 = _src(_by_id(_cells(REV))["0"])
    assert rev0.split("\n")[0] == base0.split("\n")[0], "первая строка ячейки 0 изменена"
    assert "Часть 2 опирается на 11-ю главу книги Georgiev G.Z." in rev0, "нет абзаца про 11-ю главу"


def test_inv_1_b10d2_one_phrase_replaced():
    """INV-1: в b10d2-06-corpus заменена ровно одна фраза «Расчёт … не даётся» → «… в части 1 выше»."""
    old = "Расчёт $n$ и длительности здесь не даётся."
    new = "Расчёт $n$ и длительности — в части 1 выше."
    b = _src(_by_id(_cells(BASE))["b10d2-06-corpus"])
    r = _src(_by_id(_cells(REV))["b10d2-06-corpus"])
    assert b.count(old) == 1, f"во BASE фраза встречается {b.count(old)} раз"
    assert r == b.replace(old, new), "source b10d2-06-corpus отличается от BASE больше, чем одной фразой"


def test_inv_1_mm4j_one_line_and_prefix():
    """INV-1: source Mm4jFhn1RXHT = BASE + одна строка в «Заключение» + префикс «(Приложение.) »."""
    b = _src(_by_id(_cells(BASE))["Mm4jFhn1RXHT"])
    r = _src(_by_id(_cells(REV))["Mm4jFhn1RXHT"])
    line = ("* Длительность считается по своему логу: уникальные пользователи за полные недели, "
            "дисперсия на пользователя (для ratio — дельта-методом), CUPED в плане.")
    assert r.split("\n").count(line) == 1, "строка про длительность по своему логу не найдена ровно один раз"
    assert r.index(line) > r.index("Заключение"), "строка не в разделе «Заключение»"
    assert r.count("(Приложение.) Высокое $\\alpha$") == 1, "нет префикса у пункта про высокое α"
    restored = r.replace(line + "\n", "", 1).replace("* (Приложение.) Высокое", "* Высокое", 1)
    assert restored == b, "source Mm4jFhn1RXHT отличается от BASE больше, чем одной строкой и префиксом"


def test_inv_1_notebook_metadata_and_nbformat_equal():
    """INV-1: nb['metadata'], nbformat, nbformat_minor совпадают с BASE."""
    base, rev = _nb(BASE, NB06), _nb(REV, NB06)
    for key in ("metadata", "nbformat", "nbformat_minor"):
        assert rev[key] == base[key], f"{key} изменён"


def test_inv_1_new_cells_format_and_types():
    """INV-1: у новых ячеек top-level id == metadata.id; типы: -md и три markdown-ячейки — markdown,
    B11_CODE — code; у code есть execution_count (null) и outputs."""
    by = _by_id(_cells(REV))
    for cid in NEW_IDS:
        assert cid in by, f"нет новой ячейки {cid}"
        c = by[cid]
        assert c.get("id") == cid and c.get("metadata", {}).get("id") == cid, f"{cid}: id не совпадает"
        assert isinstance(c["source"], list), f"{cid}: source не список строк"
        if cid in B11_CODE:
            assert c["cell_type"] == "code", f"{cid}: тип {c['cell_type']}, ожидался code"
            assert c.get("execution_count") is None and isinstance(c.get("outputs"), list), f"{cid}: нет outputs"
        else:
            assert c["cell_type"] == "markdown", f"{cid}: тип {c['cell_type']}, ожидался markdown"
            assert "outputs" not in c and "execution_count" not in c, f"{cid}: лишние поля у markdown"


def test_inv_1_changed_files_within_allowed():
    """INV-1: файлы коммитов «B11:» ⊂ «Можно менять» (спека, раздел «Границы»)."""
    files = set()
    for h in COMMITS:
        files |= _files_of(h)
    bad = sorted(p for p in files if not any(r.match(p) for r in ALLOWED_FILE_RES))
    assert not bad, f"файлы вне разрешённого списка: {bad}"


# ---------------------------------------------------------------- INV-2
@pytest.mark.parametrize("tok", ["z_{1-\\alpha/2}", "z_{1-\\alpha}", "\\sigma^2_{lin}", "U(T)"])
def test_inv_2_required_tokens(tok):
    """INV-2: формулы и обозначения из b11-intro и блоков (z, σ²_lin, U(T))."""
    assert tok in _rev_b11_md(), f"в markdown b11-* нет {tok!r}"


def test_inv_2_cuped_rho_token():
    """INV-2: 1-ρ² (или 1 - ρ²) в markdown b11-*."""
    assert re.search(r"1 ?- ?\\rho\^2", _rev_b11_md()), "нет 1-\\rho^2"


@pytest.mark.parametrize("pat", [r"(?i)дельта-метод", r"(?i)двусторонн", r"(?i)односторонн",
                                 r"(?i)полн\w* недел", r"(?i)сезонн", r"(?i)возвращ", r"(?i)кластер",
                                 r"(?i)ratio", r"(?i)средний чек", r"(?i)не до нуля",
                                 r"(?i)трафика не хватает"])
def test_inv_2_required_terms(pat):
    """INV-2: термины части 1 — дельта-метод, одно-/двустороннее α, полные недели, сезонность,
    возвращающиеся, кластер, ratio, средний чек, «не до нуля», «трафика не хватает»."""
    assert re.search(pat, _rev_b11_md()), f"в markdown b11-* нет {pat}"


def test_inv_2_details_at_least_two():
    """INV-2: в markdown b11-* не меньше двух <details> (ответы «Проверьте себя»)."""
    n = _rev_b11_md().count("<details>")
    assert n >= 2, f"<details> в markdown b11-*: {n}"


@pytest.mark.parametrize("pat", [r"(?i)станет нул", r"(?i)обнуля", r"(?i)П7", r"\\theta\s*=\s*\\mathrm\{cov"])
def test_inv_2_forbidden_terms_absent(pat):
    """INV-2: нет «станет нулём», «обнуля», упоминаний П7, θ как коэффициента CUPED."""
    m = re.search(pat, _rev_b11_md())
    assert not m, f"в markdown b11-* найдено {pat!r}: {_rev_b11_md()[max(0, m.start() - 40):m.end() + 40]!r}"


def test_inv_2_headers_of_parts_and_appendix():
    """INV-2: заголовки частей; приложение содержит «Приложение» и «0.5»; ячейка 0 содержит части и приложение."""
    by = _by_id(_cells(REV))
    assert _src(by["b11-intro"]).split("\n")[0].startswith("## Часть 1. MDE и длительность на своих данных")
    assert _src(by[PART2]).split("\n")[0].startswith("## Часть 2. ROI-оптимальный дизайн")
    app = _src(by[APPENDIX])
    assert "Приложение" in app and "0.5" in app, "в b11-appendix нет «Приложение» или «0.5»"
    zero = _src(by["0"])
    for tok in ("Часть 1", "Часть 2", "Приложение"):
        assert tok in zero, f"в ячейке 0 нет {tok!r}"


# ---------------------------------------------------------------- INV-3
def _func_ast():
    code = _src(_by_id(_cells(REV))["b11-func"])
    return ast.parse(code)


def test_inv_3_func_cell_parses_and_defines_functions():
    """INV-3: ast.parse ячейки b11-func проходит; есть три FunctionDef с нужными именами."""
    tree = _func_ast()
    names = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    for name in ("ratio_linearized_var", "plan_by_weeks", "required_weeks"):
        assert name in names, f"нет def {name}"


@pytest.mark.parametrize("name", ["plan_by_weeks", "required_weeks"])
def test_inv_3_first_arg_log_is_dataframe(name):
    """INV-3: у plan_by_weeks и required_weeks первый аргумент — log с аннотацией pd.DataFrame."""
    fn = next(n for n in _func_ast().body if isinstance(n, ast.FunctionDef) and n.name == name)
    first = fn.args.args[0]
    assert first.arg == "log", f"первый аргумент {first.arg!r}"
    assert first.annotation is not None and ast.unparse(first.annotation) == "pd.DataFrame", \
        f"аннотация {ast.unparse(first.annotation) if first.annotation else None!r}"


def test_inv_3_signatures_fixed():
    """INV-3 (сигнатуры из спеки, «Требуемый результат», п. 6): имена и ключевые параметры фиксированы."""
    fns = {n.name: n for n in _func_ast().body if isinstance(n, ast.FunctionDef)}
    rlv = [a.arg for a in fns["ratio_linearized_var"].args.args]
    assert rlv == ["y", "x"], rlv
    pbw = fns["plan_by_weeks"].args
    assert [a.arg for a in pbw.args] == ["log", "metric", "mde_rel"]
    assert [a.arg for a in pbw.kwonlyargs] == ["alpha", "power", "two_sided", "cuped", "pre_weeks",
                                                 "max_weeks", "traffic_share"]
    rw = fns["required_weeks"].args
    assert [a.arg for a in rw.args] == ["log", "metric", "mde_rel"] and rw.kwarg is not None


def test_inv_3_calls_flags_and_seed():
    """INV-3: ≥ 4 вызова required_weeks(history …), есть cuped=True, SEED_B11 = 2026, default_rng(SEED_B11)."""
    code = "\n".join(_src(_by_id(_cells(REV))[c]) for c in B11_CODE)
    calls = len(re.findall(r"required_weeks\(history", code))
    assert calls >= 4, f"вызовов required_weeks(history …): {calls}"
    assert "cuped=True" in code, "нет cuped=True"
    assert "SEED_B11 = 2026" in code, "нет SEED_B11 = 2026"
    assert "default_rng(SEED_B11)" in code, "нет default_rng(SEED_B11)"


def test_inv_3_no_imports_outside_allowed():
    """INV-3: ячейки B11_CODE парсятся; импорты только из numpy, pandas, scipy, matplotlib."""
    by = _by_id(_cells(REV))
    bad = []
    for cid in B11_CODE:
        tree = ast.parse(_src(by[cid]))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                roots = [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                roots = [(node.module or "").split(".")[0]]
            else:
                continue
            bad += [(cid, r) for r in roots if r not in ALLOWED_IMPORT_ROOTS]
    assert not bad, f"импорты вне разрешённых: {bad}"


# ---------------------------------------------------------------- INV-4(b): функции, быстрые
@pytest.fixture(scope="module")
def ns():
    """exec склейки imports + B11_CODE (HEAD) в одном namespace. Генерация лога — в пределах секунд."""
    import matplotlib
    matplotlib.use("Agg")
    by = _by_id(_cells(HEAD))
    code = "\n".join([_src(by["imports"])] + [_src(by[c]) for c in B11_CODE])
    space = {"__name__": "b11_check"}
    exec(compile(code, "<b11>", "exec"), space)
    return space


INF = float("inf")


def _w(v):
    return INF if v is None else v


PLAN_METRICS = ["conversion", "arpu", "check"]


@pytest.mark.parametrize("metric", PLAN_METRICS)
@pytest.mark.parametrize("mde", [0.03, 0.05, 0.10])
def test_inv_4_b_required_weeks_int_or_none(ns, metric, mde):
    """INV-4(б): required_weeks возвращает int ≥ 1 или None."""
    r = ns["required_weeks"](ns["history"], metric, mde)
    assert r is None or (isinstance(r, int) and not isinstance(r, bool) and r >= 1), f"получено {r!r}"


def test_inv_4_b_plan_index_and_columns(ns):
    """INV-4(б): plan_by_weeks(history, 'arpu', 0.05): индекс == 1…6, колонки ровно пять из спеки."""
    plan = ns["plan_by_weeks"](ns["history"], "arpu", 0.05)
    assert list(plan.index) == list(range(1, 7)), list(plan.index)
    assert list(plan.columns) == ["users", "n_available", "n_needed", "mde_rel_achievable", "enough"], \
        list(plan.columns)


@pytest.mark.parametrize("metric", ["conversion", "arpu"])
@pytest.mark.parametrize("mde", [0.03, 0.05, 0.10])
def test_inv_4_b_cuped_not_slower(ns, metric, mde):
    """INV-4(б): weeks(cuped=True) ≤ weeks(cuped=False) (None = ∞)."""
    w_c = ns["required_weeks"](ns["history"], metric, mde, cuped=True)
    w_n = ns["required_weeks"](ns["history"], metric, mde)
    assert _w(w_c) <= _w(w_n), f"cuped={w_c}, без CUPED={w_n}"


@pytest.mark.parametrize("metric", PLAN_METRICS)
def test_inv_4_b_mde_monotone(ns, metric):
    """INV-4(б): weeks(mde=0.10) ≤ weeks(0.05) ≤ weeks(0.03) (None = ∞)."""
    w = {m: ns["required_weeks"](ns["history"], metric, m) for m in (0.03, 0.05, 0.10)}
    assert _w(w[0.10]) <= _w(w[0.05]) <= _w(w[0.03]), f"{metric}: {w}"


def test_inv_4_b_users_grow_sublinearly(ns):
    """INV-4(б): users строго растёт по T; users[T] < T·users[1] при T ≥ 2."""
    users = ns["plan_by_weeks"](ns["history"], "arpu", 0.05)["users"]
    vals = list(users)
    assert all(b > a for a, b in zip(vals, vals[1:])), f"не строго растёт: {vals}"
    for t in range(2, 7):
        assert users[t] < t * users[1], f"T={t}: {users[t]} ≥ {t}·{users[1]}"


def test_inv_4_b_ratio_var_ones_equals_var(ns):
    """INV-4(б): ratio_linearized_var(y, ones) == var(y, ddof=1) (rel 1e-9)."""
    rng = np.random.default_rng(1)
    y = rng.gamma(2.0, 3.0, 5000)
    got = ns["ratio_linearized_var"](y, np.ones_like(y))
    assert got == pytest.approx(np.var(y, ddof=1), rel=1e-9), f"{got} vs {np.var(y, ddof=1)}"


def test_inv_4_b_ratio_var_formula(ns):
    """INV-4(б): ratio_linearized_var = (s_Y² − 2R·s_XY + R²·s_X²)/x̄² (ddof=1, R = ȳ/x̄), rel 1e-9."""
    rng = np.random.default_rng(2)
    x = rng.poisson(1.5, 3000) + 0.5
    y = rng.gamma(2.0, 3.0, 3000) * x
    R = y.mean() / x.mean()
    s_y2, s_x2 = np.var(y, ddof=1), np.var(x, ddof=1)
    s_xy = np.cov(y, x, ddof=1)[0, 1]
    expected = (s_y2 - 2 * R * s_xy + R ** 2 * s_x2) / x.mean() ** 2
    got = ns["ratio_linearized_var"](y, x)
    assert got == pytest.approx(expected, rel=1e-9), f"{got} vs {expected}"


@pytest.mark.parametrize("case", ["no_orders_column", "cuped_for_check", "unknown_metric", "short_history"])
def test_inv_4_b_value_errors(ns, case):
    """INV-4(б): ValueError при логе без колонки orders, cuped=True для check, неизвестной метрике
    и истории короче 7·(pre_weeks+max_weeks) дней (семантика функций, спека «Требуемый результат», п. 6)."""
    h = ns["history"]
    kwargs = {}
    if case == "no_orders_column":
        log, metric = h.drop(columns=["orders"]), "arpu"
    elif case == "cuped_for_check":
        log, metric, kwargs = h, "check", {"cuped": True}
    elif case == "unknown_metric":
        log, metric = h, "median"
    else:
        start = ns["LOG_START"]
        log, metric = h[h["date"] < start + pd.Timedelta(days=69)], "arpu"
    with pytest.raises(ValueError):
        ns["plan_by_weeks"](log, metric, 0.05, **kwargs)


# ---------------------------------------------------------------- INV-4(a): исполнение целиком (slow)
@pytest.mark.slow
def test_inv_4_a_notebook_executes_and_b11_lines_match_saved(monkeypatch):
    """INV-4(а): ноутбук 06 (HEAD) исполняется nbclient целиком (MPLBACKEND=Agg, таймаут 600 с) без ошибок,
    включая assert-ы; строки ^B11-[A-Z]+: .*$ прогона == сохранённым в outputs B11_CODE и их ≥ 6."""
    import nbformat

    nb_dict = _nb(HEAD, NB06)
    for c in nb_dict["cells"]:  # nbclient ждёт source строкой; в json это список строк (та же запись)
        c["source"] = _src(c)
    nb = nbformat.from_dict(nb_dict)
    monkeypatch.setenv("PATH", os.path.dirname(sys.executable) + os.pathsep + os.environ.get("PATH", ""))
    execute_notebook(nb, cwd=ROOT / DIR06, backend="Agg", cell_timeout=600)

    errors = [c.get("cell_id") for c in nb.cells for o in c.get("outputs", []) if o.get("output_type") == "error"]
    assert not errors, f"ячейки с ошибкой: {errors}"
    run_lines = []
    for c in nb.cells:
        for o in c.get("outputs", []):
            text = _j(o.get("text", "")) if o.get("output_type") == "stream" else _j(
                o.get("data", {}).get("text/plain", ""))
            run_lines += B11_LINE_RE.findall(text)
    by = _by_id(_cells(HEAD))
    saved = B11_LINE_RE.findall("\n".join(_outputs_text(by[cid]) for cid in B11_CODE))
    assert len(saved) >= 6, f"сохранённых строк B11-: {len(saved)}"
    assert run_lines == saved, f"прогон: {run_lines}\nсохранено: {saved}"


# ---------------------------------------------------------------- INV-5 (числа и ссылки)
def unsupported_numbers(text, support):
    """Числа по NUM_RE (после вырезания URL), которые не подтверждены по значению выводами ячеек `support`
    (список code-ячеек, numcheck.confirm, Q11) и не входят в ALLOWED_NUMBERS (строковое равенство, до сверки).
    У токена с «%» производные ("id", "pct"), иначе ("id",)."""
    prose = URL_RE.sub("]()", text)
    toks = {m.group(0) for m in NUM_RE.finditer(prose)} - ALLOWED_NUMBERS
    bad = set()
    for t in toks:
        if numcheck.unconfirmed([t], support, ("id", "pct") if t.endswith("%") else ("id",)):
            bad.add(t)
    return sorted(bad)


def test_inv_5a_numbers_supported_by_outputs():
    """INV-5(а): каждое число в markdown b11-* — подстрока text-выводов B11_CODE (REV) либо из множества спеки."""
    bad = unsupported_numbers(_rev_b11_md(), _rev_b11_code_outputs())
    assert not bad, f"числа без опоры в выводах B11_CODE и вне списка спеки: {bad}"


def test_inv_5a_detector_selfcheck():
    """INV-5(а) самопроверка: 0.777 — нарушение; 0.9 из списка спеки — нет; число из вывода — нет."""
    sup = _rev_b11_code_outputs()
    assert unsupported_numbers("приор 0.777 здесь", sup) == ["0.777"]
    assert unsupported_numbers("доля 0.9 здесь", sup) == []
    dec = [str(n) for c in sup for n in numcheck.output_numbers(c) if n > 0 and "." in str(n) and "E" not in str(n)]
    assert dec, "в выводах B11_CODE нет десятичных чисел — опора детектора пуста"
    assert unsupported_numbers(f"число {dec[0]} здесь", sup) == []


def test_inv_5b_old_numbering_detector_silent():
    """INV-5(б): детектор test_B01.OLD (lookbehind/lookahead INV-1b) не находит совпадений в markdown b11-*."""
    sys.path.insert(0, str(ROOT / "tests"))
    import test_B01 as B01  # noqa: E402
    old_re = re.compile(r"(?<![\d.,])" + B01.OLD + r"(?![\d%])")
    hits = [m.group(0) for m in old_re.finditer(URL_RE.sub("]()", _rev_b11_md()))]
    assert not hits, f"совпадения OLD: {hits}"


def test_inv_5c_link_a_references_d3_with_marker():
    """INV-5(в): каждое упоминание LINK_A (test_B03) на 05, 09, 12 в markdown b11-* — D3-ссылка на папку
    с «, позже в курсе» в первых 40 символах после `)`; есть ≥ 1 ссылка на 05 и ≥ 1 упоминание П1 (назад)."""
    sys.path.insert(0, str(ROOT / "tests"))
    import test_B03 as B03  # noqa: E402
    text = _rev_b11_md()

    def folder_of(num):
        names = [d for d in os.listdir(ROOT / C1) if d.startswith(f"{num}. ")]
        assert len(names) == 1, f"папка для {num}: {names}"
        return f"{C1}/{names[0]}"

    problems, ok05, seen_p1 = [], 0, False
    for m in B03.LINK_A.finditer(text):
        num = m.group(2)
        if num == "П1":
            seen_p1 = True
            continue
        if num not in ("05", "09", "12"):
            continue
        url = GH_TREE + urllib.parse.quote(folder_of(num))
        tail = text[m.end():]
        if not tail.startswith(f"]({url})"):
            problems.append(f"{num}: нет D3-ссылки: {text[max(0, m.start() - 20):m.end() + 60]!r}")
            continue
        after = tail[len(f"]({url})"):][:40]
        if MARKER not in after:
            problems.append(f"{num}: нет маркера «, позже в курсе»: {after!r}")
        elif num == "05":
            ok05 += 1
    assert not problems, "; ".join(problems)
    assert ok05 >= 1, "нет ссылки на 05 (D3 с маркером)"
    assert seen_p1, "нет упоминания П1 (ссылка назад)"


# ---------------------------------------------------------------- INV-6 (регрессия и учёт, HEAD)
REGRESSION_FILES = ["tests/test_B01.py", "tests/test_B02.py", "tests/test_B03.py", "tests/test_B08.py",
                    "tests/test_B10d2.py", "tests/test_B29.py"]


def test_inv_6_regression_pytest_on_head():
    """INV-6: регрессионный набор на HEAD (-m «not slow») — 0 падений."""
    r = subprocess.run([sys.executable, "-m", "pytest", *REGRESSION_FILES, "-m", "not slow", "-q",
                        "-p", "no:cacheprovider"], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", timeout=1500)
    tail = "\n".join(r.stdout.splitlines()[-15:])
    assert r.returncode == 0, f"регрессия упала (код {r.returncode}):\n{tail}"


def test_inv_6_build_site_exit_zero(built_site):
    """INV-6: python site/build_site.py — код 0."""
    r = built_site.proc
    assert r.returncode == 0, f"build_site код {r.returncode}:\n{r.stderr[-1500:]}"


def _passport(text):
    return [ln for ln in text.splitlines() if ln.startswith("> **Курс:**")]


def test_inv_6_passport_head_equals_base():
    """INV-6 (исторически): строка паспорта README 06 на HEAD == BASE (часы и статус не изменены).
    ENV-60: на HEAD паспорта в README 06 нет (детектор возврата); часы и статус паспорта BASE сверены
    с PLAN.md на HEAD (I.06: 1.5 ч, ✅) — не изменены."""
    head = _passport(_git("show", f"{HEAD}:{README06}"))
    base = _passport(_git("show", f"{BASE}:{README06}"))
    assert len(base) == 1, f"в BASE строк паспорта: {len(base)}"
    assert head == [], f"HEAD: паспорт вернулся в README 06 (ENV-60): {head}"
    plan_row = next(ln for ln in _git("show", f"{HEAD}:PLAN.md").splitlines() if ln.startswith("| I.06 |"))
    cells = [c.strip() for c in plan_row.strip().strip("|").split("|")]
    base_time = re.search(r"\*\*Время:\*\*\s*([\d.]+)\s*ч", base[0]).group(1)
    base_status = re.search(r"\*\*Статус:\*\*\s*(\S+)", base[0]).group(1)
    assert cells[4] == base_time and cells[5] == base_status, (cells, base[0])


def test_inv_6_diff_only_allowed_files():
    """INV-6: файлы коммитов «B11:» (против родителей) ⊂ «Можно менять» (нет PLAN.md, tests/hours_canon.py, чужих занятий).

    Объединение файлов коммитов задачи, а не диапазон BASE..REV: между коммитами B11 лежит отдельный
    коммит «B10d-2:» (правка test_B10d2), он не часть B11 (конвенция tests/README.md).
    """
    names = sorted(set().union(*(_files_of(c) for c in COMMITS)))
    bad = [p for p in names if not any(r.match(p) for r in ALLOWED_FILE_RES)]
    assert not bad, f"файлы вне разрешённого списка: {bad}"


def test_inv_6_readme06_has_part1_phrase_and_first_goal():
    """INV-6: README 06 на REV содержит «в полных неделях»; первый пункт «Цели занятия» — текст спеки."""
    text = _git("show", f"{REV}:{README06}")
    assert "в полных неделях" in text, "в README 06 нет «в полных неделях»"
    goals = text.split("## Цели занятия", 1)[1].split("## ", 1)[0]
    first = next(ln for ln in goals.splitlines() if ln.startswith("- "))
    assert first == ("- Рассчитать размер выборки и длительность теста в полных неделях для конверсии, "
                     "выручки на пользователя и ratio-метрики по историческому логу, с CUPED и без."), first


def test_inv_6_adr_on_head_has_required_terms():
    """INV-6: docs/decisions/0012-b11-mde-duration.md на HEAD существует и содержит B11, «α = 0.5», «1.5 ч», SEED_B11."""
    txt = _git("show", f"{HEAD}:{ADR}")
    for tok in ("B11", "α = 0.5", "1.5 ч", "SEED_B11"):
        assert tok in txt, f"в ADR 0012 нет {tok!r}"
