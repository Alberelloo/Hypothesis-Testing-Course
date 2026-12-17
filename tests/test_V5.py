"""Тесты V5 (specs/V5.md): пометки лог-шкал и неравномерных осей текстом. INV-1…INV-5.

Ревизии: BASE — родитель первого коммита «V5:»; REV — последний коммит «V5:», меняющий *.ipynb.
Переопределяются env V5_BASE / V5_REV. Все сравнения — через `git show <rev>:<path>`.
Ноутбуки читаются через json (без nbformat).
"""
import ast
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numcheck  # noqa: E402

COURSE = "1. Дизайн и анализ экспериментов/"
PREFIXES = ["01.", "02.", "05.", "06.", "07.", "09.", "12.", "13.", "15.", "17."]
NON17 = [p for p in PREFIXES if p != "17."]
SCAN = PREFIXES + ["11."]  # круг 2: 11 входит в сканирование INV-2 (исключение base=2)
LOG_PATTERNS = ("set_xscale('log'", "set_yscale('log'", "xscale='log", "loglog")


def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", check=True).stdout


def _v5_commits():
    return _git("log", "--reverse", "--format=%H", "--grep=^V5:").split()


def _commit_touches_ipynb(sha):
    return any(p.endswith(".ipynb") for p in _git("diff-tree", "--no-commit-id", "--name-only", "-r", sha).split())


BASE = os.environ.get("V5_BASE") or _git("rev-parse", f"{_v5_commits()[0]}^").strip()
REV = os.environ.get("V5_REV") or next(s for s in reversed(_v5_commits()) if _commit_touches_ipynb(s))


def _nb_path(prefix):
    names = _git("ls-tree", "-r", "--name-only", REV).splitlines()
    hits = [n for n in names if n.startswith(COURSE + prefix) and n.endswith("/lecture.ipynb")]
    assert len(hits) == 1, f"ноутбук {prefix}: {hits}"
    return hits[0]


def _nb(rev, path):
    return json.loads(_git("show", f"{rev}:{path}"))


def _cells(rev, prefix):
    return _nb(rev, _nb_path(prefix))["cells"]


def _src(c):
    s = c.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def _cid(c):
    return c.get("id") or (c.get("metadata") or {}).get("id")


def _is_v5(c):
    cid = _cid(c)
    return isinstance(cid, str) and cid.startswith("v5-")


def _has_png(c):
    return any("image/png" in (o.get("data") or {}) for o in (c.get("outputs") or []))


def _norm(s):
    return re.sub(r"\s+", " ", s).strip()


# ---------- ожидаемые тексты (specs/V5.md, таблица «Требуемый результат») ----------

V5_TEXTS = {
    "v5-01-se-loglog": ("01.", "Ось X левого графика и обе оси правого — логарифмические: каждое деление — умножение в 10 раз. На такой шкале убывание как $1/\\sqrt{n}$ — прямая с наклоном −1/2 (пунктир), поэтому точки вдоль пунктира и означают такое убывание."),
    "v5-02-peeks-axis": ("02.", "Ось X логарифмическая: отрезок от 1 до 10 взглядов такой же длины, как от 10 до 100. На обычной оси кривая круто росла бы в начале и выполаживалась к концу."),
    "v5-05-trim-axis": ("05.", "Ось X логарифмическая: доли обрезки от 0.1% до 10% отложены так, что каждое деление — умножение в 10 раз; подписаны не все точки."),
    "v5-05-buckets-axis": ("05.", "Ось X правого графика (число бакетов) логарифмическая: от 10 до 5000 бакетов, каждое деление — умножение в 10 раз."),
    "v5-06-alpha-grid": ("06.", "**Как читать карту.** Сетка α неравномерна, но строки нарисованы одинаковой высоты: соседние строки — не равные шаги по α. Цветовая шкала несимметрична относительно нуля: одинаковая насыщенность красного и синего не означает одинаковую величину, значения сверяйте по шкале справа. Ось n (X) логарифмическая: каждое подписанное деление — умножение в 10 раз."),
    "v5-07-log-axis": ("07.", "Ось X логарифмическая: каждое деление — умножение в 10 раз."),
    "v5-09-log-axis": ("09.", "Ось X правого графика логарифмическая: каждое деление — умножение в 10 раз."),
    "v5-07-typesm-log": ("07.", "Ось Y на правом графике логарифмическая: каждое подписанное деление — умножение в 10 раз."),
    "v5-12-mde-loglog": ("12.", "Обе оси логарифмические: равные расстояния по оси означают равные отношения величин, а не равные разности. По X каждое подписанное деление — умножение в 10 раз; по Y подписи стоят чаще, сверяйте значения по ним."),
    "v5-12-fpr-loglog": ("12.", "Обе оси логарифмические. Поэтому превышение над заявленными 5% у верхних кривых на глаз сжато: точные доли — в таблице под графиком."),
    "v5-12-network-axis": ("12.", "Ось X логарифмическая: каждое деление — умножение в 10 раз."),
    "v5-12-mde-above-100": ("12.", "Ось Y логарифмическая, подписи доходят только до 100%. Значения выше — в таблице под графиком: например, у «Случайно, разница сумм» 801.1% в первой строке и 140.1% в последней."),
    "v5-13-peeks-axis": ("13.", "Ось X логарифмическая: каждое деление — умножение числа взглядов в 10 раз."),
    "v5-15-log-axis-1": ("15.", "Ось X логарифмическая: каждое деление — умножение в 10 раз."),
    "v5-15-log-axis-2": ("15.", "Ось X логарифмическая: каждое деление — умножение в 10 раз."),
}
# дописывания в 17: id ячейки -> (текст абзаца, из таблицы)
V5_APPEND = {
    "cell-043": "Ось X логарифмическая: каждое деление — умножение числа пользователей в 10 раз.",
    "cell-054": "**Как читать ось X.** Доли пар отложены как равноотстоящие категории, хотя шаги между ними разные: от 1 п.п. в начале до 30 п.п. в конце. Поэтому излом линий справа — артефакт оси, а не ускорение; значения читайте по точкам и по таблице под графиком.",
    "cell-057": "Ось X правого графика логарифмическая: каждое деление — умножение в 10 раз.",
}
# Круг 3 («Решение формана 3»): 12_04 (Y недекадная), панели в 05_04 и 17_19 названы.
# Круг 2 («Решение формана 2»): «столбцы»→«строки» и «ширины»→«высоты» в 06_06 приняты; тексты сверяются дословно.

# Якорь каждой пометки: (ноутбук, предикат на code-ячейке, которая стоит ПЕРЕД пометкой)
ANCHORS = {
    "v5-01-se-loglog": ("01.", lambda c: "axes[1].set_yscale('log')" in _src(c)),
    "v5-02-peeks-axis": ("02.", lambda c: "n_peeks = np.array(" in _src(c)),
    "v5-05-trim-axis": ("05.", lambda c: _cid(c) == "8809b7f37779"),
    "v5-05-buckets-axis": ("05.", lambda c: _cid(c) == "316a0caaa516"),
    "v5-06-alpha-grid": ("06.", lambda c: _cid(c) == "Gc_niXtqCy2M"),
    "v5-07-log-axis": ("07.", lambda c: _cid(c) == "588eb637ee34"),
    "v5-09-log-axis": ("09.", lambda c: _cid(c) == "gen005"),
    "v5-12-mde-loglog": ("12.", lambda c: _cid(c) == "cell-017"),
    "v5-12-fpr-loglog": ("12.", lambda c: _cid(c) == "cell-028"),
    "v5-12-network-axis": ("12.", lambda c: _cid(c) == "cell-044"),
    "v5-12-mde-above-100": ("12.", lambda c: _cid(c) == "cell-050"),
    "v5-13-peeks-axis": ("13.", lambda c: _cid(c) == "gen081"),
    "v5-15-log-axis-1": ("15.", lambda c: _cid(c) == "gen024"),
    "v5-15-log-axis-2": ("15.", lambda c: _cid(c) == "gen031"),
    "v5-07-typesm-log": ("07.", lambda c: _cid(c) == "17614bc78f00"),
}
# Исключения INV-2 (круг 2, «Решение формана 2»): только 11, base=2 (вне аудита). 06_06 и 07_03 — не исключения.
EXCEPT = {("11.", "gen028")}


def _first_diff(a, b):
    for k, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return k
    return min(len(a), len(b))


# ---------- INV-1 (структурный) ----------

@pytest.mark.parametrize("prefix", NON17)
def test_inv_1_non17_cells_equal_base_after_removing_v5(prefix):
    """INV-1: без ячеек v5-* список ячеек REV json-равен BASE (ноутбуки кроме 17)."""
    path = _nb_path(prefix)
    base = _nb(BASE, path)
    rev = _nb(REV, path)
    rev_wo = [c for c in rev["cells"] if not _is_v5(c)]
    assert len(rev_wo) == len(base["cells"]), f"[{prefix}] ячеек без v5: {len(rev_wo)}, BASE: {len(base['cells'])}"
    k = _first_diff(rev_wo, base["cells"])
    assert k == len(base["cells"]) or rev_wo[k] == base["cells"][k], f"[{prefix}] первая разница в ячейке {k}"


@pytest.mark.parametrize("prefix", PREFIXES)
def test_inv_1_top_level_metadata_and_nbformat_equal(prefix):
    """INV-1: метаданные ноутбука и nbformat равны BASE (все 10 ноутбуков)."""
    path = _nb_path(prefix)
    top_b = {k: v for k, v in _nb(BASE, path).items() if k != "cells"}
    top_r = {k: v for k, v in _nb(REV, path).items() if k != "cells"}
    assert top_b == top_r, f"[{prefix}] верхний уровень ноутбука изменён"


def test_inv_1_v5_cells_follow_their_anchor_and_set_matches_table():
    """INV-1: набор v5-* — ровно 15 id из таблицы, каждый один раз; индекс v5-* = индекс якоря + 1."""
    found = {}
    for prefix in NON17:
        cells = _cells(REV, prefix)
        for i, c in enumerate(cells):
            if _is_v5(c):
                assert _cid(c) not in found, f"[{REV[:7]}] повтор {_cid(c)}"
                found[_cid(c)] = (prefix, i)
                assert i >= 1, f"{_cid(c)} стоит первой ячейкой"
                assert c["cell_type"] == "markdown", f"{_cid(c)} не markdown"
                anchor_prefix, pred = ANCHORS[_cid(c)]
                assert anchor_prefix == prefix, f"{_cid(c)} в ноутбуке {prefix}, якорь в {anchor_prefix}"
                assert pred(cells[i - 1]), f"{_cid(c)}: ячейка {i - 1} не якорь (тип {cells[i - 1]['cell_type']})"
    assert set(found) == set(ANCHORS) == set(V5_TEXTS), f"набор v5-*: лишние {set(found) - set(ANCHORS)}, нет {set(ANCHORS) - set(found)}"
    assert len(found) == 15


def test_inv_1_17_only_three_cells_changed_and_only_by_appended_paragraph():
    """INV-1: в 17 число и порядок ячеек равны BASE; отличаются ровно cell-043/054/057;
    у каждой BASE-source — префикс REV-source, добавлен абзац через пустую строку; метаданные ячеек равны."""
    b = _cells(BASE, "17.")
    r = _cells(REV, "17.")
    assert len(b) == len(r), f"ячеек в 17: REV {len(r)}, BASE {len(b)}"
    changed = []
    for i, (x, y) in enumerate(zip(b, r)):
        if x == y:
            continue
        changed.append(_cid(x))
        assert _cid(x) == _cid(y), f"id ячейки {i}"
        assert x["cell_type"] == y["cell_type"] == "markdown", f"тип ячейки {i}"
        xs, ys = _src(x), _src(y)
        assert ys.startswith(xs), f"source {_cid(x)} не начинается с BASE-source"
        assert ys[len(xs):].startswith("\n\n"), f"{_cid(x)}: абзац не отделён пустой строкой"
        assert {k: v for k, v in x.items() if k != "source"} == {k: v for k, v in y.items() if k != "source"}, \
            f"{_cid(x)}: метаданные ячейки изменены"
    assert sorted(changed) == sorted(V5_APPEND), f"изменённые ячейки 17: {sorted(changed)}"
    assert not any(_is_v5(c) for c in r), "в 17 не должно быть ячеек v5-*"


# ---------- INV-2 (контентный, весь корпус) ----------

def _near_log(cells, i):
    return any(cells[j]["cell_type"] == "markdown" and "логарифмическ" in _src(cells[j])
               for j in range(i + 1, min(i + 3, len(cells))))


def _log_violations(rev, cells_override=None):
    """Code-ячейки с лог-шкалой по паттернам спеки, у которых нет пометки (см. INV-2 и «Исключения»).

    Ячейка с PNG-выводом: пометка в пределах двух следующих ячеек или исключение.
    Ячейка без PNG (функция для вызова): пометка рядом, либо пометка у ближайшей code-ячейки с PNG в
    пределах четырёх следующих (функция, которую вызывает картинка)."""
    out = []
    for prefix in SCAN:
        cells = (cells_override or {}).get(prefix) or _cells(rev, prefix)
        for i, c in enumerate(cells):
            if c["cell_type"] != "code":
                continue
            s = _src(c)
            if not any(p in s for p in LOG_PATTERNS):
                continue
            if _has_png(c):
                ok = _near_log(cells, i) or (prefix, _cid(c)) in EXCEPT
            else:
                j = next((k for k in range(i + 1, min(i + 5, len(cells)))
                          if cells[k]["cell_type"] == "code" and _has_png(cells[k])), None)
                ok = _near_log(cells, i) or (j is not None and _near_log(cells, j))
            if not ok:
                out.append((prefix, _cid(c), i, s))
    return out


def test_inv_2_every_log_figure_marked_on_rev():
    """INV-2: на REV у каждого лог-графика корпуса (10 ноутбуков) есть пометка «логарифмическ» рядом
    или он в списке исключений EXCEPT."""
    assert _log_violations(REV) == []


def test_inv_2_detector_base_lists_01_07():
    """INV-2 детектор: на BASE список нарушений непуст и содержит 01_07 (axes[1].set_yscale('log'))."""
    v = _log_violations(BASE)
    assert v, "на BASE нарушений нет — детектор не работает"
    assert any(p == "01." and "axes[1].set_yscale('log')" in s for p, _, _, s in v), v


def test_inv_2_exceptions_only_11_base2():
    """INV-2 (круг 2): единственное исключение — 11, gen028 (`set_xscale('log', base=2)`, вне аудита); 06_06 и 07_03 не исключены."""
    assert EXCEPT == {("11.", "gen028")}
    cells = _cells(REV, "11.")
    c = next(x for x in cells if _cid(x) == "gen028")
    assert "base=2" in _src(c)


def test_inv_2_detector_without_06_07_marks_is_red():
    """INV-2 детектор (круг 2): без пометок 06_06 (v5-06-alpha-grid) и 07_03 (v5-07-typesm-log) INV-2 краснеет
    на этих графиках. Пометки удаляются из REV-копии ноутбуков, остальное не меняется."""
    fails = []
    for prefix, cid in (("06.", "v5-06-alpha-grid"), ("07.", "v5-07-typesm-log")):
        cells = [c for c in _cells(REV, prefix) if _cid(c) != cid]
        viol = _log_violations(REV, cells_override={prefix: cells})
        fails.append((prefix, [v[1] for v in viol if v[0] == prefix]))
    assert fails == [("06.", ["Gc_niXtqCy2M"]), ("07.", ["17614bc78f00"])], fails


# ---------- INV-3 (контентный): тексты пометок ----------

def _expected_variants(cid, text):
    return {_norm(text)}


def test_inv_3_v5_texts_equal_table_with_declared_substitutions():
    """INV-3: нормализованный текст каждой пометки (14) равен таблице с разрешёнными заменами 06_06."""
    for cid, (prefix, text) in V5_TEXTS.items():
        cells = _cells(REV, prefix)
        c = next(x for x in cells if _cid(x) == cid)
        assert _norm(_src(c)) in _expected_variants(cid, text), f"{cid}: {_norm(_src(c))!r}"


def test_inv_3_appended_paragraphs_in_17_equal_table():
    """INV-3: три дописанных абзаца в 17 (cell-043/054/057) равны таблице."""
    b = {_cid(c): c for c in _cells(BASE, "17.")}
    r = {_cid(c): c for c in _cells(REV, "17.")}
    for cid, text in V5_APPEND.items():
        para = _src(r[cid])[len(_src(b[cid])) + 2:]
        assert _norm(para) == _norm(text), f"{cid}: {_norm(para)!r}"


def test_inv_3_06_alpha_grid_declared_words():
    """INV-3: в v5-06-alpha-grid есть «неравномерн» и «насыщенност»."""
    c = next(x for x in _cells(REV, "06.") if _cid(x) == "v5-06-alpha-grid")
    assert "неравномерн" in _src(c) and "насыщенност" in _src(c)


def test_inv_3_06_wording_and_axis_facts_match_code():
    """INV-3 (круг 2): в 06 — «строки» и «высоты» (принято формааном); «Ось n (X)» — по коду Gc_niXtqCy2M:
    n — первый аргумент pcolormesh по X и set_xscale('log'). В 07 и 09 — панель axes[1] с лог-осью."""
    cells = _cells(REV, "06.")
    c = next(x for x in cells if _cid(x) == "v5-06-alpha-grid")
    txt = _norm(_src(c))
    assert "нарисованы одинаковой высоты" in txt and "строки" in txt and "столбцы" not in txt
    g = _src(next(x for x in cells if _cid(x) == "Gc_niXtqCy2M"))
    assert "pcolormesh(n_grid, np.arange(alpha_grid.size)" in g and "ax.set_xscale('log')" in g
    assert "Ось n (X) логарифмическая" in txt
    code07 = _src(next(x for x in _cells(REV, "07.") if _cid(x) == "17614bc78f00"))
    assert "axes[1].set_yscale('log')" in code07
    code09 = _src(next(x for x in _cells(REV, "09.") if "axes[1].set_xscale('log')" in _src(x)))
    assert "axes[1].set_xscale('log')" in code09


def test_inv_3_cell_054_has_artefakt_phrase():
    """INV-3: в cell-054 есть «артефакт оси»."""
    c = next(x for x in _cells(REV, "17.") if _cid(x) == "cell-054")
    assert "артефакт оси" in _src(c)


def test_inv_3_no_lower_bound_phrase_in_changed_17_cells():
    """INV-3: ни одна новая/изменённая ячейка 17 не содержит «нижн… границ»."""
    r = _cells(REV, "17.")
    for c in r:
        if _cid(c) in V5_APPEND:
            assert not re.search(r"нижн\w* границ", _src(c)), _cid(c)


# ---------- INV-4 (числа) ----------

NUM_RE = re.compile(r"\d+(?:[.,]\d+)?")


def _ctx():
    """Значения из source и вывода ячеек REV, на которые опираются числа пометок (спека, «Источники чисел»)."""
    cells = {p: _cells(REV, p) for p in PREFIXES}

    def find(prefix, pat):
        hits = [c for c in cells[prefix] if re.search(pat, _src(c))]
        assert len(hits) == 1, f"{prefix} {pat}: {len(hits)} ячеек"
        return hits[0]

    def lit(src, name):
        m = (re.search(name + r"\s*=\s*(?:np\.array\()?(\[[^\]]*\])", src)
             or re.search(r'"' + name + r'":\s*(\[[^\]]*\])', src))
        assert m, f"нет {name}"
        return ast.literal_eval(m.group(1))

    n_peeks_c = find("02.", r"n_peeks = np\.array\(")
    trim_c = next(c for c in cells["05."] if _cid(c) == "8809b7f37779")
    bucket_c = next(c for c in cells["05."] if _cid(c) == "316a0caaa516")
    fpr_c = next(c for c in cells["12."] if _cid(c) == "cell-028")
    mde_c = next(c for c in cells["12."] if _cid(c) == "cell-050")
    rates_c = next(c for c in cells["17."] if _cid(c) == "cell-052")
    return {
        "n_peeks": lit(_src(n_peeks_c), "n_peeks"),
        "tail_shares": lit(_src(trim_c), "tail_shares"),
        "bucket_counts": lit(_src(bucket_c), "bucket_counts"),
        "axhline_alpha": re.search(r"axhline\(0\.05", _src(fpr_c)) is not None,
        "mde_cell": mde_c,
        "rates": lit(_src(rates_c), "rates"),
    }


def _allowed_tokens(cid, ctx):
    """Токены, допустимые в пометке cid, с их происхождением (проверяется здесь)."""
    if cid == "v5-01-se-loglog":
        return {"1", "2", "10"}  # константы формулы 1/√n и наклона −1/2, декада
    if cid == "v5-02-peeks-axis":
        assert {1, 10, 100} <= set(ctx["n_peeks"]), "n_peeks не содержит 1, 10, 100"
        return {"1", "10", "100"}
    if cid == "v5-05-trim-axis":
        ts = ctx["tail_shares"]
        assert 0.001 in ts and 0.1 in ts, "tail_shares не содержит 0.001 и 0.1"
        return {"0.1", "10"}  # 0.001 → 0.1%, 0.1 → 10%; 10 — декада
    if cid == "v5-05-buckets-axis":
        bc = ctx["bucket_counts"]
        assert min(bc) == 10 and max(bc) == 5000, f"bucket_counts: {bc}"
        return {"10", "5000"}
    if cid == "v5-06-alpha-grid":
        return {"10"}  # декада в предложении «Ось n (X)…»
    if cid == "v5-12-fpr-loglog":
        assert ctx["axhline_alpha"], "axhline(0.05 не найден в cell-028"
        return {"5"}
    if cid == "v5-12-mde-above-100":
        return {"100", "801.1", "140.1"}  # 100 — верхняя подпись оси; 801.1/140.1 — проверяются numcheck
    if cid in ("v5-15-log-axis-1", "v5-15-log-axis-2", "v5-13-peeks-axis", "v5-07-log-axis", "v5-07-typesm-log",
               "v5-09-log-axis", "v5-12-mde-loglog", "v5-12-network-axis"):
        return {"10"}
    if cid in ("cell-043", "cell-057"):
        return {"10"}
    if cid == "cell-054":
        r = ctx["rates"]
        assert round((r[1] - r[0]) * 100) == 1 and round((r[-1] - r[-2]) * 100) == 30, f"rates {r}"
        return {"1", "30"}
    raise KeyError(cid)


def _token_ok(cid, tok, ctx):
    if cid == "v5-12-mde-above-100" and tok in ("801.1", "140.1"):
        return numcheck.confirm(tok, [ctx["mde_cell"]], ("id",))
    return tok in _allowed_tokens(cid, ctx)


def _all_texts():
    out = {}
    for cid, (prefix, text) in V5_TEXTS.items():
        out[cid] = _norm(text)
    for cid, text in V5_APPEND.items():
        out[cid] = _norm(text)
    return out


def test_inv_4_numbers_in_texts_have_sources():
    """INV-4: каждое число пометок (17 текстов, включая дописывания в 17) — из «Источников чисел»."""
    ctx = _ctx()
    texts = _all_texts()
    bad, total = [], 0
    for cid, text in texts.items():
        for tok in NUM_RE.findall(text):
            total += 1
            if not _token_ok(cid, tok, ctx):
                bad.append((cid, tok))
    assert total >= 20, f"слишком мало чисел в пометках: {total}"  # защита от пустой проверки
    assert not bad, f"числа без источника: {bad}"


def test_inv_4_801_1_and_140_1_confirmed_by_cell_050_output():
    """INV-4: 801.1 и 140.1 — в text/plain вывода cell-050 (numcheck.confirm)."""
    ctx = _ctx()
    assert numcheck.confirm("801.1", [ctx["mde_cell"]], ("id",))
    assert numcheck.confirm("140.1", [ctx["mde_cell"]], ("id",))


def test_inv_4_detector_800_1_is_red():
    """INV-4 детектор: «801.1» → «800.1» должно быть красным."""
    ctx = _ctx()
    assert not _token_ok("v5-12-mde-above-100", "800.1", ctx)
    mutated = _norm(V5_TEXTS["v5-12-mde-above-100"][1]).replace("801.1", "800.1")
    bad = [t for t in NUM_RE.findall(mutated) if not _token_ok("v5-12-mde-above-100", t, ctx)]
    assert bad == ["800.1"], bad


# ---------- INV-5 (регрессия и границы коммитов) ----------

def _load_b07c():
    spec = importlib.util.spec_from_file_location("test_B07c_mod", ROOT / "tests" / "test_B07c.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_inv_5_test_b07c_green_on_head():
    """INV-5: tests/test_B07c.py зелёный на HEAD с LATER_EDITS (только этот файл, не корпус).
    ENV-63b: прогон в закреплённом окружении ADR 0028 — `test_Q08.pinned_python()`: venv .venv-tests либо
    интерпретатор процесса тестов (Docker course-tests); версии дистрибутивов сверяются с файлом пинов."""
    import test_Q08 as q08  # ENV-63b: хелпер закреплённого окружения живёт в test_Q08 (его INV-1…3 исполняют в нём)
    py = q08.pinned_python()
    proc = subprocess.run([str(py), "-m", "pytest", "tests/test_B07c.py", "-q", "-p", "no:cacheprovider"],
                          cwd=ROOT, capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=600)
    assert proc.returncode == 0, proc.stdout[-3000:] + proc.stderr[-1000:]


def test_inv_5_later_edits_map_as_spec():
    """INV-5: LATER_EDITS = cell-043/054/057 → V5, cell-056 → B22 (спека V5, «Затронутые старые тесты»)."""
    m = _load_b07c()
    # ENV-09d-fix: cell-002 — поздняя правка ENV-09d-17 (блок ENV-09: строка SEED в лекции 17, ADR 0036 D5);
    # проверяется своим защитным тестом в test_B07c (test_env09d_later_edit_cell_002_is_only_seed_line).
    # Записи V5/B22 сравниваются точно — ожидание INV-5 не ослаблено.
    # ENV-42d: cell-056/057 — поздняя правка ENV-42d (srm_p с запланированными долями, абзац про ожидание сплита);
    # эталон этих ячеек сдвинут на коммит ENV-42d, сохранность правок B22 (cell-056) и V5 (cell-057) защищает
    # test_env42d_later_edits_keep_b22_v5_text в test_B07c; записи cell-043/054 сравниваются точно.
    env42d = {k: v for k, v in m.LATER_EDITS.items() if v == "ENV-42d"}  # ENV-42d
    assert env42d == {"cell-012": "ENV-42d", "cell-015": "ENV-42d", "cell-056": "ENV-42d", "cell-057": "ENV-42d"}  # ENV-42d
    assert {k: v for k, v in m.LATER_EDITS.items() if k != "cell-002" and v != "ENV-42d"} == \
        {"cell-043": "V5", "cell-054": "V5"}  # ENV-09d-fix: без задокументированной поздней правки; ENV-42d: без четырёх записей ENV-42d (свернуты выше)


def test_inv_5_detector_base_v5_in_later_is_red():
    """INV-5 детектор: если в later_cells подставить BASE-версии cell-043/054/057 (как до V5),
    check_head_prefix должен упасть."""
    m = _load_b07c()
    later = dict(m.later_cells(m.REV))
    base17 = {_cid(c): c for c in _cells(BASE, "17.")}
    for cid in ("cell-043", "cell-054", "cell-057"):
        later[cid] = base17[cid]
    with pytest.raises(AssertionError):
        m.check_head_prefix(m.nb_cells(m.PARENT), m.nb_cells(m.REV), m.REV, later=later)


def test_inv_5_test_b07c_not_weakened():
    """INV-5: изменение tests/test_B07c.py в коммитах V5 — только строка LATER_EDITS."""
    diff = _git("diff", "-U0", BASE, REV, "--", "tests/test_B07c.py").splitlines()
    changed = [ln for ln in diff if (ln.startswith("+") or ln.startswith("-")) and not ln.startswith(("+++", "---"))]
    assert changed, "diff tests/test_B07c.py пуст — проверка бессмысленна"
    assert all("LATER_EDITS" in ln for ln in changed), changed


def test_inv_5_v5_commits_touch_only_allowed_files():
    """INV-5: коммиты «V5:» меняют только файлы из «Границ» спеки."""
    allowed = {_nb_path(p) for p in PREFIXES}
    allowed |= {"tests/test_B07c.py", "tests/README.md", "tests/test_V5.py", "docs/PROGRESS.md",
                "IMPROVEMENT-BACKLOG.md", "specs/V5.md", "reports/coder-V5.md", "reports/tester-V5.md", "reports/reviewer-V5.md"}
    touched = set(_git("log", "--format=", "--name-only", "--grep=^V5:", BASE + ".." + REV).splitlines())
    touched.discard("")
    extra = touched - allowed
    assert not extra, f"файлы вне «Границ» V5: {sorted(extra)}"


def test_inv_5_site_build_exit_zero(built_site):
    """INV-5: сборка сайта отрабатывает с кодом 0 (фикстура conftest, без записи в ROOT/site_build)."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
