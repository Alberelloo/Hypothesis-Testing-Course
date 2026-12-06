"""Тесты V6 (тестер): 7 markdown-ключей к рисункам в 04, 05, 13, П1, П2 (specs/V6.md, INV-1…INV-5).

BASE = родитель первого коммита «V6:», трогающего *.ipynb; REV = последний такой коммит.
Env `V6_BASE` / `V6_REV` переопределяют. Ноутбуки читаются через `git show` и json.loads,
рабочее дерево ноутбуков не используется. Тексты ключей сверяются с таблицей specs/V6.md дословно.

Детекторы (`test_inv_*_detector_*`, `test_detector_base_is_red`) доказывают, что проверки не пустые:
на BASE (ключей нет) и на мутантах (ключ не на месте, подменён тип интервала, нарушен порядок) проверки красные.

Числа ключей: токены `\\d+(?:[.,]\\d+)?%?` сверяются с разрешённым набором; литералы-источники (0.94,
method='wilson', 1.96 и т. п.) — с исходниками названных ячеек; вывод П2 (N = A + B) — с выводом ячейки.

Маркер `slow`: `test_inv_5_build_site_exit_zero` (сборка сайта через фикстуру conftest.built_site).
"""
import ast
import copy
import inspect
import json
import os
import re
import subprocess
from pathlib import Path

os.environ.setdefault("MPLBACKEND", "Agg")

import pytest  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
D = "1. Дизайн и анализ экспериментов/"
NB = {
    "04": D + "04. Множественное тестирование гипотез/lecture.ipynb",
    "05": D + "05. Методы ускорения AB тестов/lecture.ipynb",
    "13": D + "13. Байесовские AB тесты/lecture.ipynb",
    "P1": D + "П1. ЦПТ. Дельта метод. Построение оценок и доверительных интервалов/practice.ipynb",
    "P2": D + "П2. Тестирование новой страницы чекаута. AB тест на z тесте/practice.ipynb",
}
MINOR = {"04": 0, "05": 0, "13": 0, "P1": 5, "P2": 5}  # nbformat_minor: 0 — metadata.id, 5 — top-level id
SPEC_REL = "specs/V6.md"
# (id новой ячейки, ноутбук, id ячейки-якоря; новая ячейка — сразу после якоря)
INSERTS = [
    ("v6-13-uplift-key", "13", "gen068"),
    ("v6-05-plot-rates-key", "05", "ca58aa370a30"),
    ("v6-05-outliers-key", "05", "cc9b9c245a5f"),
    ("v6-05-ml-key", "05", "q02-ml-mcse"),
    ("v6-04-scenarios-key", "04", "fkMuB3p9uGz-"),
    ("v6-p1-qq-axes", "P1", "6138f219"),
    ("v6-p2-sample-size-key", "P2", "491c830f"),
]
NEW_IDS = [i for i, _, _ in INSERTS]
ANCHOR_OF = {i: a for i, _, a in INSERTS}
NB_OF = {i: k for i, k, _ in INSERTS}
EXPECTED_PER_NB = {"04": 1, "05": 3, "13": 1, "P1": 1, "P2": 1}
# INV-5: допустимые токены чисел в новых ячейках и их происхождение
ALLOWED_TOKENS = {"0.05", "5%", "94%", "95%", "1.96", "0.01", "1", "10", "0"}
# Файлы коммитов «V6:» — Границы спеки + согласование старых тестов (test_B04/test_Q11, см. отчёт) + учётные файлы
WHITELIST = [re.compile(p) for p in [
    r"1\. Дизайн и анализ экспериментов/(04|05|13)\. [^/]+/lecture\.ipynb",
    r"1\. Дизайн и анализ экспериментов/П(1|2)\. [^/]+/practice\.ipynb",
    r"tests/test_B04\.py",
    r"tests/test_Q11\.py",
    r"tests/test_V6\.py",
    r"docs/PROGRESS\.md",
    r"IMPROVEMENT-BACKLOG\.md",
    r"reports/[^/]*V6[^/]*",
    r"specs/V6\.md",
]]


# ---------------------------------------------------------------- git и разбор ноутбуков

def _git(*args):
    r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=str(ROOT), stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, f"git {' '.join(args)}: {r.stderr}"
    return r.stdout


_V6_NB_COMMITS = _git("log", "--reverse", "--format=%H", "--grep=^V6:", "--", "*.ipynb").split()
REV = os.environ.get("V6_REV") or (_V6_NB_COMMITS[-1] if _V6_NB_COMMITS else "HEAD")
BASE = os.environ.get("V6_BASE") or _git("rev-parse", f"{_V6_NB_COMMITS[0]}^").strip()


def _show(rev, path):
    return _git("show", f"{rev}:{path}")


def _nb(rev, key):
    return json.loads(_show(rev, NB[key]))


def _j(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _src(cell):
    return _j(cell.get("source", ""))


def _cid(cell):
    return cell.get("id") or (cell.get("metadata") or {}).get("id")


def _is_v6(cell):
    cid = _cid(cell)
    return isinstance(cid, str) and cid.startswith("v6-")


def _by(cells, cid):
    hits = [c for c in cells if _cid(c) == cid]
    assert len(hits) == 1, f"id {cid!r}: найдено {len(hits)}"
    return hits[0]


def _idx(cells, cid):
    ids = [_cid(c) for c in cells]
    assert ids.count(cid) == 1, f"id {cid!r}: найдено {ids.count(cid)}"
    return ids.index(cid)


def _out_text(cell):
    parts = []
    for o in cell.get("outputs", []) or []:
        t = o.get("output_type")
        if t == "stream":
            parts.append(_j(o.get("text", "")))
        elif t in ("execute_result", "display_data"):
            parts.append(_j((o.get("data") or {}).get("text/plain", "")))
    return "\n".join(parts)


def _spec_rows():
    rows = {}
    for line in (ROOT / SPEC_REL).read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\| `(v6-[\w-]+)` \| (.*?) \| (.*) \|$", line)
        if m:
            rows[m.group(1)] = (m.group(2), m.group(3).strip())
    return rows


SPEC = _spec_rows()
BASE_NB = {k: _nb(BASE, k) for k in NB}
REV_NB = {k: _nb(REV, k) for k in NB}


# ---------------------------------------------------------------- проверяемые предикаты (assert-based)

def _assert_anchor(cells, nid, anchor):
    """INV-1: новая ячейка сразу после якоря."""
    assert _idx(cells, nid) == _idx(cells, anchor) + 1, f"{nid} не сразу после {anchor}"


def _assert_rest_equal(cells, base_cells):
    """INV-1: после удаления v6-ячеек список равен BASE (json-равенство и побайтное сравнение JSON-текста)."""
    rest = [c for c in cells if not _is_v6(c)]
    assert len(rest) == len(base_cells), f"число ячеек вне v6: {len(rest)} != {len(base_cells)}"
    for i, (a, b) in enumerate(zip(rest, base_cells)):
        assert a == b, f"ячейка {i} ({_cid(b)}) отличается от BASE"
        assert json.dumps(a, ensure_ascii=False, indent=1, sort_keys=True) == \
            json.dumps(b, ensure_ascii=False, indent=1, sort_keys=True), f"ячейка {i}: текст JSON отличается"


def _assert_format(cell, minor):
    """INV-1: формат новой ячейки по nbformat_minor."""
    if minor == 0:
        assert set(cell) == {"cell_type", "metadata", "source"}, f"ключи: {sorted(cell)}"
        assert cell["metadata"] == {"id": _cid(cell)}, f"metadata: {cell['metadata']}"
    else:
        assert set(cell) == {"cell_type", "id", "metadata", "source"}, f"ключи: {sorted(cell)}"
        assert cell["id"] == _cid(cell) and cell["metadata"] == {}, f"id/metadata: {cell.get('id')}, {cell['metadata']}"
    assert cell["cell_type"] == "markdown"
    assert isinstance(cell["source"], list), "source должен быть списком строк"


def _assert_inv2(cells):
    """INV-2 (05): тип интервала в ключах совпадает с кодом (Уилсон, ±1.96 SD, √R, пунктир)."""
    ca = _src(_by(cells, "ca58aa370a30"))
    assert "method='wilson'" in ca, "ca58aa370a30: нет method='wilson'"
    k_rates = _src(_by(cells, "v6-05-plot-rates-key"))
    assert "Уилсон" in k_rates and "95%" in k_rates, "v6-05-plot-rates-key: нет «Уилсон» или «95%»"
    assert "на панели A/B (мощность) её нет" in k_rates, "v6-05-plot-rates-key: пунктир α не ограничен панелями A/A"
    assert "reference: float | None = ALPHA" in ca and "if reference is not None:" in ca, "ca58aa370a30: нет условной линии α"
    assert "'A/B: мощность даёт CUPED, а не линеаризация', None)" in _src(_by(cells, "c4411ef6d009")), \
        "c4411ef6d009: A/B-панель без reference=None"
    k_ml = _src(_by(cells, "v6-05-ml-key"))
    assert "1.96 SD" in k_ml and "Уилсон" in k_ml, "v6-05-ml-key: нет «1.96 SD» или «Уилсон»"
    ml = _src(_by(cells, "9aaf00dc248c"))
    assert "xerr=1.96 *" in ml and "plot_rates(axes[1" in ml, "9aaf00dc248c: нет xerr=1.96 * или plot_rates(axes[1"
    k_out = _src(_by(cells, "v6-05-outliers-key"))
    assert "√R" in k_out, "v6-05-outliers-key: нет «√R»"
    cc = _src(_by(cells, "cc9b9c245a5f"))
    assert "np.sqrt(OUTLIER_CONFIG" in cc, "cc9b9c245a5f: нет np.sqrt(OUTLIER_CONFIG"
    assert "plot_rates(axes[0]" in cc and "axes[1].errorbar(" in cc, "cc9b9c245a5f: нет левой plot_rates / правого errorbar"
    assert "linestyle='--'" in cc and "OUTLIER_TRUE_EFFECT" in cc, "cc9b9c245a5f: пунктир истинного эффекта не найден"
    assert "reference=ALPHA" in _src(_by(cells, "ca58aa370a30")) or "axvline(reference" in _src(_by(cells, "ca58aa370a30")), \
        "ca58aa370a30: нет axvline(reference (пунктир α)"


def _assert_inv3(cells):
    """INV-3 (13): ключ к uplift_panel — после gen068 и раньше первого вызова uplift_panel(."""
    key = _src(_by(cells, "v6-13-uplift-key"))
    for s in ("94% HDI", "Красная", "Зелёная", "в долях"):
        assert s in key, f"v6-13-uplift-key: нет «{s}»"
    g = _src(_by(cells, "gen068"))
    for s in ("hdi_prob: float = 0.94", "axvline(0, color=RED", "axvspan(", "color=GREEN"):
        assert s in g, f"gen068: нет «{s}»"
    assert _idx(cells, "v6-13-uplift-key") == _idx(cells, "gen068") + 1, "ключ не сразу после gen068"
    calls = [i for i, c in enumerate(cells)
             if c.get("cell_type") == "code" and re.search(r"(?<!def )\buplift_panel\(", _src(c))]
    assert calls, "нет ни одной code-ячейки с вызовом uplift_panel("
    assert _idx(cells, "v6-13-uplift-key") < calls[0], \
        f"ключ (индекс {_idx(cells, 'v6-13-uplift-key')}) стоит не раньше первого вызова (индекс {calls[0]})"
    assert _cid(cells[calls[0]]) == "gen071", f"первый вызов — {_cid(cells[calls[0]])}, ожидался gen071"


def _assert_inv4(p1_cells, p2_cells):
    """INV-4 (П1, П2): ключи совпадают с кодом."""
    k1 = _src(_by(p1_cells, "v6-p1-qq-axes"))
    assert "квантили $N(0, 1)$" in k1 and "стандартизованные" in k1, "v6-p1-qq-axes: нет «квантили $N(0, 1)$» / «стандартизованные»"
    qq = _src(_by(p1_cells, "6138f219"))
    assert "(m - m.mean()) / m.std()" in qq, "6138f219: нет (m - m.mean()) / m.std()"
    k2 = _src(_by(p2_cells, "v6-p2-sample-size-key"))
    for s in ("логарифмическ", "шестой", "0.01 = 1 п.п."):
        assert s in k2, f"v6-p2-sample-size-key: нет «{s}»"
    src = _src(_by(p2_cells, "491c830f"))
    assert src.count('set_yscale("log")') == 1, "491c830f: set_yscale(\"log\") должен быть ровно один"
    tree = ast.parse(src)
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "attr", None) == "set_yscale"]
    assert len(calls) == 1, "491c830f: вызовов set_yscale не один"
    enclosing = [n for n in ast.walk(tree) if isinstance(n, ast.If) and any(x is calls[0] for x in ast.walk(n))]
    assert enclosing and any("p_a_rel" in ast.unparse(n.test) for n in enclosing), \
        "491c830f: set_yscale не внутри ветки p_a_rel (шестая панель)"
    panels = [n for n in ast.walk(tree) if isinstance(n, ast.Assign) and any(
        getattr(t, "id", None) == "panels" for t in n.targets)][0].value
    assert len(panels.elts) == 6 and panels.elts[5].elts[0].value == "p_a_rel", "491c830f: шестая панель — не p_a_rel"


def _assert_numbers(new_cells_with_text):
    """INV-5: токены чисел в новых ячейках ⊂ ALLOWED_TOKENS."""
    for nid, text in new_cells_with_text:
        tokens = set(re.findall(r"\d+(?:[.,]\d+)?%?", text))
        unknown = tokens - ALLOWED_TOKENS
        assert not unknown, f"{nid}: числа вне разрешённого набора {sorted(unknown)}"


# ---------------------------------------------------------------- INV-1 (структура)

def test_inv_1_new_cells_present_once_and_anchored():
    """INV-1: в 5 ноутбуках ровно 7 новых v6-ячеек (по одной на INSERTS, по числу на ноутбук);
    каждая стоит сразу после своего якоря (индекс якоря + 1)."""
    for nid, nbk, anchor in INSERTS:
        cells = REV_NB[nbk]["cells"]
        _assert_anchor(cells, nid, anchor)
    for k in NB:
        found = [i for i, c in enumerate(REV_NB[k]["cells"]) if _is_v6(c)]
        assert len(found) == EXPECTED_PER_NB[k], f"{k}: v6-ячеек {len(found)}, ожидалось {EXPECTED_PER_NB[k]}"
    all_v6 = [_cid(c) for k in NB for c in REV_NB[k]["cells"] if _is_v6(c)]
    assert sorted(all_v6) == sorted(NEW_IDS), f"v6-ячейки: {sorted(all_v6)}"


def test_inv_1_rest_of_notebooks_equal_base():
    """INV-1: без v6-ячеек список ячеек, metadata, nbformat и nbformat_minor равны BASE; П1/П2 — code-ячейки побайтно."""
    for k in NB:
        rev, base = REV_NB[k], BASE_NB[k]
        assert rev.get("metadata") == base.get("metadata"), f"{k}: metadata"
        assert rev.get("nbformat") == base.get("nbformat"), f"{k}: nbformat"
        assert rev.get("nbformat_minor") == base.get("nbformat_minor") == MINOR[k], \
            f"{k}: nbformat_minor {rev.get('nbformat_minor')} / BASE {base.get('nbformat_minor')}, ожидалось {MINOR[k]}"
        _assert_rest_equal(rev["cells"], base["cells"])
    for k in ("P1", "P2"):
        code_rev = [json.dumps(c, ensure_ascii=False, sort_keys=True) for c in REV_NB[k]["cells"] if c.get("cell_type") == "code"]
        code_base = [json.dumps(c, ensure_ascii=False, sort_keys=True) for c in BASE_NB[k]["cells"] if c.get("cell_type") == "code"]
        assert code_rev == code_base, f"{k}: code-ячейки отличаются от BASE"


def test_inv_1_format_by_nbformat_minor():
    """INV-1: формат новых ячеек — metadata.id при minor 0 (04, 05, 13), top-level id при minor 5 (П1, П2)."""
    for nid, nbk, _ in INSERTS:
        cell = _by(REV_NB[nbk]["cells"], nid)
        _assert_format(cell, MINOR[NB_OF[nid]])


# «Решение формана» (круг 2) в specs/V6.md: три замены относительно текста таблицы
DECISION_EDITS = {
    "v6-05-plot-rates-key": ("Пунктирная линия — заявленный уровень α.",
                             "Пунктирная линия — заявленный уровень α; она есть на панелях A/A, на панели A/B (мощность) её нет."),
    "v6-p2-sample-size-key": ("каждое деление — умножение N в 10 раз.", "подписанные деления отличаются в 10 раз."),
    "v6-p1-qq-axes": ("Красная прямая — где лежали бы точки при точной нормальности;",
                      "Красная прямая — линия, подогнанная по точкам графика (метод наименьших квадратов, `probplot`); "
                      "при точной нормальности точки лежали бы вдоль неё;"),
}


def test_inv_1_spec_text_verbatim():
    """INV-1 / критерий 2: текст каждой новой ячейки дословно совпадает с таблицей specs/V6.md."""
    for nid, nbk, _ in INSERTS:
        assert nid in SPEC, f"{nid} нет в таблице specs/V6.md"
        want = SPEC[nid][1]
        if nid in DECISION_EDITS:
            old, new = DECISION_EDITS[nid]
            assert old in want, f"{nid}: в таблице спеки нет заменяемой фразы"
            want = want.replace(old, new)
        assert _src(_by(REV_NB[nbk]["cells"], nid)) == want, f"{nid}: текст отличается от спеки (с учётом решения формана)"


def test_inv_1_spec_anchor_column_matches():
    """INV-1: колонка «после ячейки» в спеке называет тот же якорь, что и тест."""
    for nid, _, anchor in INSERTS:
        col = SPEC[nid][0]
        assert f"`{anchor}`" in col or (anchor == "fkMuB3p9uGz-" and "cells[67]" in col), \
            f"{nid}: в спеке якорь «{col}», тест ждёт {anchor}"


def test_inv_1_q02_order_in_05_kept():
    """INV-1: в 05 порядок 9aaf00dc248c → q02-ml-mcse → 1c0e85bfa1b6 сохранён (ключ встаёт между q02 и 1c0e)."""
    cells = REV_NB["05"]["cells"]
    i9, iq, i1c = _idx(cells, "9aaf00dc248c"), _idx(cells, "q02-ml-mcse"), _idx(cells, "1c0e85bfa1b6")
    assert iq == i9 + 1, "q02-ml-mcse не сразу после 9aaf00dc248c"
    assert _idx(cells, "v6-05-ml-key") == iq + 1 and i1c == iq + 2, "ключ не между q02-ml-mcse и 1c0e85bfa1b6"


def test_inv_1_detector_insert_before_anchor_is_red():
    """INV-1 детектор: ключ перед q02-ml-mcse (а не после) и ключ на BASE — проверка красная."""
    cells = copy.deepcopy(REV_NB["05"]["cells"])
    key = _by(cells, "v6-05-ml-key")
    cells.remove(key)
    cells.insert(_idx(cells, "q02-ml-mcse"), key)
    with pytest.raises(AssertionError):
        _assert_anchor(cells, "v6-05-ml-key", "q02-ml-mcse")
    with pytest.raises(AssertionError):
        _assert_anchor(BASE_NB["05"]["cells"], "v6-05-ml-key", "q02-ml-mcse")


def test_inv_1_detector_rest_mutation_is_red():
    """INV-1 детектор: правка code-ячейки П1 (не вставка) ломает сравнение с BASE."""
    cells = copy.deepcopy(REV_NB["P1"]["cells"])
    code = [c for c in cells if c.get("cell_type") == "code"][0]
    code["source"] = ["# мутант\n"] + (code["source"] if isinstance(code["source"], list) else [code["source"]])
    with pytest.raises(AssertionError):
        _assert_rest_equal(cells, BASE_NB["P1"]["cells"])


# ---------------------------------------------------------------- INV-2 (05 ↔ код)

def test_inv_2_05_keys_match_code():
    """INV-2: «Уилсон», «95%», «1.96 SD», «√R» в ключах ↔ method='wilson', xerr=1.96 *, np.sqrt(OUTLIER_CONFIG в коде."""
    _assert_inv2(REV_NB["05"]["cells"])


def test_inv_2_wilson_is_95_percent_default():
    """INV-2 (исполняемо): proportion_confint, которым считается rate_with_ci, по умолчанию даёт 95% (alpha=0.05)."""
    from statsmodels.stats.proportion import proportion_confint
    assert inspect.signature(proportion_confint).parameters["alpha"].default == 0.05
    src = _src(_by(REV_NB["05"]["cells"], "ca58aa370a30"))
    assert "proportion_confint(rejected.sum(), rejected.size, method='wilson')" in src, "rate_with_ci не вызывает proportion_confint без alpha"


def test_inv_2_04_scenarios_key_matches_code():
    """INV-2 (04): «размер группы» ↔ sample_size = размер выборки для каждой группы; вид ошибки ↔ заголовок панели."""
    cells = REV_NB["04"]["cells"]
    k = _src(_by(cells, "v6-04-scenarios-key"))
    assert "размер группы" in k and "в заголовке панели" in k and "доля ошибок" in k
    sim = _src(_by(cells, "QB2JO3zq57B1"))
    assert "размер выборки для каждой группы" in sim, "simulate_design: sample_size не описан как размер группы"
    fig = _src(_by(cells, "fkMuB3p9uGz-"))
    assert 'f"{name}\\n{size:,}"' in fig, "fkMuB3p9uGz-: число под сценарием не f\"{name}\\n{size:,}\""
    assert "ax.set_title(f'{metric}, пунктир: цель {target}'" in fig, "fkMuB3p9uGz-: вид ошибки не в заголовке панели"


def test_inv_2_detector_wilson_to_normal_is_red():
    """INV-2 детектор: подмена method='wilson' на 'normal' в копии ca58aa370a30 — проверка красная; на BASE — тоже."""
    cells = copy.deepcopy(REV_NB["05"]["cells"])
    cell = _by(cells, "ca58aa370a30")
    text = _src(cell).replace("method='wilson'", "method='normal'")
    cell["source"] = text
    with pytest.raises(AssertionError):
        _assert_inv2(cells)
    with pytest.raises(AssertionError):
        _assert_inv2(BASE_NB["05"]["cells"])


# ---------------------------------------------------------------- INV-3 (13 ↔ код)

def test_inv_3_13_key_matches_code_and_position():
    """INV-3: «94% HDI», «Красная», «Зелёная», «в долях» ↔ hdi_prob=0.94, axvline(0, color=RED, axvspan, GREEN;
    ключ сразу после gen068 и раньше первого вызова uplift_panel( (gen071)."""
    _assert_inv3(REV_NB["13"]["cells"])


def test_inv_3_13_extra_claims_about_plot():
    """INV-3 (доп.): гистограмма (ax.hist), HDI через az.hdi, P(> 0) в заголовке — в коде uplift_panel."""
    g = _src(_by(REV_NB["13"]["cells"], "gen068"))
    assert "ax.hist(" in g and "az.hdi(values, hdi_prob=hdi_prob)" in g and "P(> 0) = " in g


def test_inv_3_detector_key_after_gen071_is_red():
    """INV-3 детектор: ключ перенесён после gen071 — проверка красная; на BASE (ключа нет) — тоже."""
    cells = copy.deepcopy(REV_NB["13"]["cells"])
    key = _by(cells, "v6-13-uplift-key")
    cells.remove(key)
    cells.insert(_idx(cells, "gen071") + 1, key)
    with pytest.raises(AssertionError):
        _assert_inv3(cells)
    with pytest.raises(AssertionError):
        _assert_inv3(BASE_NB["13"]["cells"])


# ---------------------------------------------------------------- INV-4 (П1, П2 ↔ код)

def test_inv_4_p1_p2_keys_match_code():
    """INV-4: «квантили N(0, 1)», «стандартизованные» ↔ (m - m.mean()) / m.std(); «логарифмическ», «шестой»,
    «0.01 = 1 п.п.» ↔ ровно один set_yscale("log") на шестой панели."""
    _assert_inv4(REV_NB["P1"]["cells"], REV_NB["P2"]["cells"])


RED_SPECS = {"r", "red", "#ff0000", "#FF0000"}


def _is_red_spec(color):
    """Спецификация цвета «красный» (V15): строка из RED_SPECS или кортеж (1, 0, 0[, 1]); без to_hex от кода цвета."""
    if isinstance(color, str):
        return color in RED_SPECS
    try:
        return tuple(float(v) for v in color) in {(1.0, 0.0, 0.0), (1.0, 0.0, 0.0, 1.0)}
    except (TypeError, ValueError):
        return False


def _p1_probplot_fit_line_checks():
    """Ключ П1 + исполнение probplot: прямая красная (по спецификации), подписи осей; возвращает fit-линию закрытой фигуры."""
    k1 = _src(_by(REV_NB["P1"]["cells"], "v6-p1-qq-axes"))
    assert "подогнанная по точкам" in k1 and "y = x" not in k1, "v6-p1-qq-axes: формулировка про подгонку"
    import matplotlib.pyplot as plt
    import numpy as np
    from scipy import stats
    fig, ax = plt.subplots()
    try:
        x = np.random.default_rng(0).standard_normal(200)
        stats.probplot((x - x.mean()) / x.std(), dist="norm", plot=ax)
        fit = ax.get_lines()[-1]
        assert _is_red_spec(fit.get_color()), fit.get_color()
        assert ax.get_xlabel() == "Theoretical quantiles" and ax.get_ylabel() == "Ordered Values"
    finally:
        plt.close(fig)


def test_inv_4_p1_fit_line_is_red_executed():
    """INV-4 (исполняемо): у probplot прямая сравнения — красная (спецификация 'r'), подогнанная по точкам (ключ П1)."""
    _p1_probplot_fit_line_checks()


def test_inv_4_p1_fit_line_red_under_seaborn_color_codes():
    """INV-4: то же при seaborn.set_color_codes("deep") (состояние полного набора); коды цвета восстанавливаются."""
    import matplotlib.colors as mc
    import seaborn
    conv = mc.colorConverter
    codes = "bgrcmyk"
    saved_colors = {c: conv.colors[c] for c in codes}
    cache_keys_before = set(conv.cache)
    saved_cache_all = dict(conv.cache)
    try:
        seaborn.set_color_codes("deep")
        deep_red = tuple(float(v) for v in seaborn.color_palette("deep")[3])
        assert tuple(float(v) for v in conv.colors["r"][:3]) == deep_red, "после set_color_codes код 'r' не красный deep"
        _p1_probplot_fit_line_checks()
    finally:
        for c in codes:
            conv.colors[c] = saved_colors[c]
        conv.cache.clear()
        conv.cache.update(saved_cache_all)
    assert {c: conv.colors[c] for c in codes} == saved_colors
    assert set(conv.cache) == cache_keys_before and dict(conv.cache) == saved_cache_all


def test_inv_4_detector_p1_fit_line_blue_is_red():
    """INV-4/INV-5 детектор: синяя («b», «C0») и приглушённый красный сидборна — не красная спецификация."""
    import matplotlib.pyplot as plt
    import numpy as np
    from scipy import stats
    fig, ax = plt.subplots()
    try:
        x = np.random.default_rng(0).standard_normal(50)
        stats.probplot(x, dist="norm", plot=ax)
        fit = ax.get_lines()[-1]
        assert _is_red_spec(fit.get_color()) is True
        for bad in ("b", "C0"):
            fit.set_color(bad)
            assert _is_red_spec(fit.get_color()) is False, bad
    finally:
        plt.close(fig)
    assert _is_red_spec("#c44e52") is False and _is_red_spec("r") is True


def test_inv_4_p2_sample_size_is_total_and_executed_output_matches():
    """INV-4 (П2): N — общее число (обе группы): вывод adba2f96 «N = X (A: a, B: b)» с a + b ≈ X (±1)."""
    cells = REV_NB["P2"]["cells"]
    out = _out_text(_by(cells, "adba2f96"))
    m = re.search(r"N = ([\d,]+)\s+\(A: ([\d,]+), B: ([\d,]+)\)", out)
    assert m, f"в выводе adba2f96 нет строки «N = … (A: …, B: …)»: {out[:200]!r}"
    n, a, b = (int(x.replace(",", "")) for x in m.groups())
    assert abs(a + b - n) <= 1, f"A + B = {a + b} != N = {n}"
    src = _src(_by(cells, "491c830f"))
    assert "Зависимость общего размера выборки от параметров теста" in src and 'ax.set_ylabel("N")' in src
    assert '"Абсолютный MDE, доли"' in src, "491c830f: нет подписи «Абсолютный MDE, доли»"
    assert "MDE, SHARE_B = 0.70, 0.01, 0.20" in _src(_by(cells, "adba2f96")), "adba2f96: MDE = 0.01 не найден"


def test_inv_4_detector_p2_second_yscale_is_red():
    """INV-4 детектор: второй set_yscale("log") в 491c830f — проверка красная."""
    cells = copy.deepcopy(REV_NB["P2"]["cells"])
    cell = _by(cells, "491c830f")
    cell["source"] = _src(cell) + '\nax.set_yscale("log")\n'
    with pytest.raises(AssertionError):
        _assert_inv4(REV_NB["P1"]["cells"], cells)
    with pytest.raises(AssertionError):
        _assert_inv4(BASE_NB["P1"]["cells"], BASE_NB["P2"]["cells"])


# ---------------------------------------------------------------- INV-5 (числа, регрессия)

def _new_texts():
    out = []
    for nid, nbk, _ in INSERTS:
        out.append((nid, _src(_by(REV_NB[nbk]["cells"], nid))))
    return out


def test_inv_5_numbers_in_new_cells_are_allowed():
    """INV-5: токены чисел в 7 ключах ⊂ ALLOWED_TOKENS = {0.05, 5%, 94%, 95%, 1.96, 0.01, 1, 10, 0}."""
    _assert_numbers(_new_texts())


def test_inv_5_number_sources_exist():
    """INV-5: у литералов, на которые ссылаются ключи, есть источник в названных ячейках."""
    g68 = _src(_by(REV_NB["13"]["cells"], "gen068"))
    assert "hdi_prob: float = 0.94" in g68 and "94% HDI" in _src(_by(REV_NB["13"]["cells"], "v6-13-uplift-key"))  # 94%
    ca = _src(_by(REV_NB["05"]["cells"], "ca58aa370a30"))
    assert "95% ДИ Уилсона" in ca and "method='wilson'" in ca  # 95%
    assert "1.96 *" in _src(_by(REV_NB["05"]["cells"], "cc9b9c245a5f"))  # 1.96 (outliers)
    assert "xerr=1.96 *" in _src(_by(REV_NB["05"]["cells"], "9aaf00dc248c"))  # 1.96 (ML)
    p2 = REV_NB["P2"]["cells"]
    assert "MDE, SHARE_B = 0.70, 0.01, 0.20" in _src(_by(p2, "adba2f96"))  # 0.01
    k13 = _src(_by(REV_NB["13"]["cells"], "v6-13-uplift-key"))
    assert "0.05 = +5%" in k13  # пример перевода долей в процент (единица, не результат)
    earlier13 = "".join(_src(c) for c in REV_NB["13"]["cells"][:_idx(REV_NB["13"]["cells"], "v6-13-uplift-key")]
                        if c.get("cell_type") == "code")
    assert "0.05" in earlier13 or "0.05" in "".join(
        _out_text(c) for c in REV_NB["13"]["cells"][:_idx(REV_NB["13"]["cells"], "v6-13-uplift-key")]), \
        "в 13 выше ключа нет 0.05"


def test_inv_5_p2_log_decade_wording_matches_code():
    """INV-5 (числа): «подписанные деления отличаются в 10 раз» — основание log-шкалы 10 (set_yscale('log') по умолчанию base 10)."""
    k2 = _src(_by(REV_NB["P2"]["cells"], "v6-p2-sample-size-key"))
    assert "подписанные деления отличаются в 10 раз" in k2 and "умножение N" not in k2
    import matplotlib
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots()
    try:
        ax.set_yscale("log")
        assert ax.yaxis.get_transform().base == 10
    finally:
        plt.close(fig)


def test_inv_5_commits_only_allowed_files_and_pure_insertions():
    """INV-5: коммиты «V6:» меняют только файлы из Границ (+ согласование test_B04/test_Q11); ноутбуки — только вставка."""
    commits = _git("log", "--format=%H", "--grep=^V6:").split()
    assert commits, "нет коммитов «V6:»"
    for c in commits:
        files = [f for f in _git("show", "--name-only", "--format=", c).splitlines() if f.strip()]
        for f in files:
            assert any(p.search(f) for p in WHITELIST), f"коммит {c[:9]}: файл вне белого списка: {f}"
    for k, path in NB.items():
        stat = _git("diff", "--numstat", BASE, REV, "--", path).split()
        assert stat and stat[1] == "0", f"{k}: есть удалённые строки ({stat})"


def test_inv_5_test_b04_test_q11_changes_are_index_and_id_only():
    """INV-5 (согласование): правки test_B04/test_Q11 — только сдвиг индекса 80→81 и разрешённый id
    v6-p2-sample-size-key; после нормализации AST совпадает с BASE. Ослабления нет."""
    import ast as _ast

    def _strip_docs(tree):
        for node in _ast.walk(tree):
            if isinstance(node, (_ast.Module, _ast.FunctionDef, _ast.AsyncFunctionDef, _ast.ClassDef)) and node.body:
                first = node.body[0]
                if isinstance(first, _ast.Expr) and isinstance(getattr(first, "value", None), _ast.Constant) \
                        and isinstance(first.value.value, str):
                    node.body = node.body[1:] or [_ast.Pass()]
        return tree

    class Norm(_ast.NodeTransformer):
        def visit_Assign(self, node):
            if any(getattr(t, "id", None) == "later" for t in node.targets):
                return None
            return self.generic_visit(node)

        def visit_BinOp(self, node):
            self.generic_visit(node)
            if isinstance(node.op, _ast.Sub) and isinstance(node.right, _ast.Name) and node.right.id == "later":
                return node.left
            return node

        def visit_Constant(self, node):
            if node.value == 81 and isinstance(node.value, int):
                return _ast.copy_location(_ast.Constant(value=80), node)
            return node

    for path in ("tests/test_B04.py", "tests/test_Q11.py"):
        rev_src = _git("show", f"{REV}:{path}")
        base_src = _git("show", f"{BASE}:{path}")
        rev_tree = _strip_docs(_ast.parse(rev_src))
        base_tree = _strip_docs(_ast.parse(base_src))
        norm = _ast.fix_missing_locations(Norm().visit(rev_tree))
        assert _ast.dump(norm) == _ast.dump(base_tree), f"{path}: правка сверх сдвига индекса и разрешённого id"
    # разрешённый id: в test_B04 исключается ровно один id, без других послаблений
    b04 = _git("show", f"{REV}:tests/test_B04.py")
    assert b04.count('later = {"v6-p2-sample-size-key"}') == 1


# ---------------------------------------------------------------- детектор на BASE и общий

def test_detector_base_is_red():
    """Детектор: на BASE (до V6) все проверки INV-1…INV-4 красные — ключей нет, значит проверки не пустые."""
    with pytest.raises(AssertionError):
        _assert_inv2(BASE_NB["05"]["cells"])
    with pytest.raises(AssertionError):
        _assert_inv3(BASE_NB["13"]["cells"])
    with pytest.raises(AssertionError):
        _assert_inv4(BASE_NB["P1"]["cells"], BASE_NB["P2"]["cells"])
    for nid, nbk, anchor in INSERTS:
        with pytest.raises(AssertionError):
            _assert_anchor(BASE_NB[nbk]["cells"], nid, anchor)


# ---------------------------------------------------------------- сборка (slow)

@pytest.mark.slow
def test_inv_5_build_site_exit_zero(built_site):
    """INV-5: сборка сайта после V6 отрабатывает с кодом 0."""
    assert built_site.proc.returncode == 0, (built_site.proc.stderr or "")[-2000:]
