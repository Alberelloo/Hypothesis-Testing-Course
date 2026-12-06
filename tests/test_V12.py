"""Тесты V12: политики бандитов лекции 14 различимы без цвета.

Спека: specs/V12.md, раздел «Инварианты для тестов». BASE — родитель первого коммита «V12:»
(в нём ноутбук 14 ещё не менялся), REV — последний коммит «V12:», меняющий ноутбук 14 (env V12_REV
переопределяет). Ноутбук читается из git-ревизий, рабочее дерево не используется.

INV-1, INV-2 — контентные: код-ячейки 14 от первой до gen023 (включительно, REV) исполняются через exec в
одном namespace с Agg и `plt.show` -> no-op; `run_bandit` подменяется заглушкой (k-я политика -> линейная
кривая с наклоном 10*(k+1)); вызывается `compare_policies([0.1, 0.2], 500, 't')`; проверяется фигура.
INV-3 — структурный: сравнение ячеек REV с BASE как JSON; эталон gen023 строится из BASE по правкам спеки.
INV-4 — slow: полное исполнение REV в .venv-tests (протокол V7), сравнение текстов выводов с REV.

Детекторы: те же проверки на BASE (INV-1, INV-2 обязаны падать), мутация таблицы gen025 в памяти (INV-3
обязан падать).
"""
import copy
import fnmatch
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from unittest import mock

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

NB = "1. Дизайн и анализ экспериментов/14. Многорукие бандиты (MAB)/lecture.ipynb"
# белый список файлов коммитов «V12:» (specs/V12.md, «Границы»)
WHITELIST = [NB, "tests/test_V12.py", "tests/README.md", "specs/V12.md", "reports/*V12*",
             "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md"]
CHANGED = {"gen023", "gen025", "gen028"}          # изменённые ячейки (INV-3)
TABLE_CELLS = ("gen025", "gen028")                 # ячейки с таблицами и PNG (INV-3)
# INV-4: расхождения, принятые решением формана (specs/V12.md, «Решение формана»): виджет interact и дрейф gen033
EXPECTED_RERUN_MISMATCH = {"gen031", "gen033"}
RECT_RE = re.compile(r"plt\.tight_layout\(rect=\(0, ([0-9.]+), 1, 1\)\)")
FIG_SIZE_RE = re.compile(r"^<Figure size \d+x\d+ with \d+ Axes>$")

# Блок POLICY_STYLES: текст из спеки (п. 1). Ключи сверяются с POLICIES в test_inv_3_policy_styles_keys.
POLICY_STYLES_BLOCK = """POLICY_STYLES = {  # стиль линии и маркер: политики различимы без цвета
    'ε-greedy, ε = 0.1': dict(linestyle='-', marker='o'),
    'ε-greedy, ε = 0.01': dict(linestyle='--', marker='s'),
    'Softmax, τ = 0.05': dict(linestyle=':', marker='^'),
    'UCB1': dict(linestyle='-.', marker='v'),
    'Bayesian UCB, c = 3': dict(linestyle='--', marker='D'),
    'Thompson Sampling': dict(linestyle='-', marker='X'),
}


"""


# ---------------------------------------------------------------- git и загрузка ноутбука
def _git(*args):
    r = subprocess.run(["git", "-C", str(ROOT), "-c", "core.quotepath=off", *args],
                       capture_output=True, check=True, stdin=subprocess.DEVNULL)
    return r.stdout.decode("utf-8")


def _rev():
    if os.environ.get("V12_REV"):
        return _git("rev-parse", os.environ["V12_REV"]).strip()
    return _git("log", "-n1", "--format=%H", "--grep=^V12:", "HEAD", "--", NB).strip()


def _base():
    first = _git("log", "--reverse", "--format=%H", "--grep=^V12:", "HEAD").split()[0]
    return _git("rev-parse", f"{first}^").strip()


def _raw(rev):
    return _git("show", f"{rev}:{NB}")


def _cell_id(cell):
    return cell["metadata"]["id"]


def _code_cells_upto(nb, upto="gen023"):
    out = []
    for c in nb["cells"]:
        if c["cell_type"] != "code":
            continue
        out.append((_cell_id(c), "".join(c["source"])))
        if _cell_id(c) == upto:
            return out
    raise AssertionError(f"ячейка {upto} не найдена среди code-ячеек")


def _cell(nb, cid):
    found = [c for c in nb["cells"] if _cell_id(c) == cid]
    assert len(found) == 1, f"{cid}: найдено {len(found)}"
    return found[0]


# ---------------------------------------------------------------- фигура (INV-1, INV-2)
def _build(raw):
    """Исполняет код 14 до gen023 с заглушкой run_bandit и возвращает (ns, fig)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    nb = json.loads(raw)
    with matplotlib.rc_context():
        plt.close("all")
        ns = {"__name__": "__v12_lecture14__"}
        for cid, src in _code_cells_upto(nb):
            exec(compile(src, f"<{cid}>", "exec"), ns)
        calls = {"k": 0}

        def stub(policy, probabilities, horizon, n_runs=300, seed=42):
            k = calls["k"]
            calls["k"] += 1
            return {"regret": np.linspace(0, 10 * (k + 1), horizon), "optimal": np.full(horizon, 0.1 * (k + 1)),
                    "pulls": None, "wins": None}

        ns["run_bandit"] = stub
        with mock.patch("matplotlib.pyplot.show"):
            ns["compare_policies"]([0.1, 0.2], 500, "t")
        fig = plt.gcf()
        fig.canvas.draw()
    return ns, fig


def _data_lines(ax):
    return [ln for ln in ax.get_lines() if len(ln.get_xdata()) > 0]


def _check_inv1(ns, fig):
    """INV-1: шесть политик различимы парой (стиль, маркер); одинаковы на обеих панелях."""
    policies = ns["POLICIES"]
    styles = ns.get("POLICY_STYLES", {})
    names = list(policies)
    assert len(fig.axes) == 2, f"осей {len(fig.axes)}"
    per_axis = []
    for i, ax in enumerate(fig.axes):
        lines = _data_lines(ax)
        assert len(lines) == 6, f"ось {i}: линий с данными {len(lines)}, ожидалось 6"
        per_axis.append(lines)
    for k, name in enumerate(names):
        assert name in styles, f"нет стиля для политики {name!r} в POLICY_STYLES"
        st = styles[name]
        for i, lines in enumerate(per_axis):
            ln = lines[k]
            assert ln.get_color() == policies[name][1], f"ось {i}, {name!r}: цвет {ln.get_color()!r}"
            assert ln.get_linestyle() == st["linestyle"], f"ось {i}, {name!r}: стиль {ln.get_linestyle()!r}"
            assert ln.get_marker() == st["marker"] and ln.get_marker() != "None", \
                f"ось {i}, {name!r}: маркер {ln.get_marker()!r}"
    pairs = [(styles[n]["linestyle"], styles[n]["marker"]) for n in names]
    assert len(set(pairs)) == 6, f"пары (стиль, маркер) не попарно различны: {pairs}"
    u, b = styles["UCB1"], styles["Bayesian UCB, c = 3"]
    assert u["linestyle"] != b["linestyle"] and u["marker"] != b["marker"], f"UCB1 {u} и Bayesian UCB {b}"


def _check_inv2(ns, fig):
    """INV-2: одна легенда уровня фигуры, вне осей, 6 записей в порядке POLICIES, не пересекает оси."""
    assert len(fig.legends) == 1, f"легенд уровня фигуры: {len(fig.legends)}"
    for i, ax in enumerate(fig.axes):
        assert ax.get_legend() is None, f"ось {i}: есть легенда осей"
    leg = fig.legends[0]
    texts = [t.get_text() for t in leg.get_texts()]
    assert texts == list(ns["POLICIES"]), f"тексты легенды: {texts}"
    renderer = fig.canvas.get_renderer()
    bb = leg.get_window_extent(renderer)
    fb = fig.bbox
    assert bb.x0 >= fb.x0 and bb.y0 >= fb.y0 and bb.x1 <= fb.x1 and bb.y1 <= fb.y1, \
        f"легенда {bb.bounds} не внутри фигуры {fb.bounds}"
    for i, ax in enumerate(fig.axes):
        tb = ax.get_tightbbox(renderer)
        assert not bb.overlaps(tb), f"легенда {bb.bounds} пересекает tightbbox оси {i} {tb.bounds}"
        assert not bb.overlaps(ax.get_window_extent(renderer)), f"легенда пересекает оси {i}"


# ---------------------------------------------------------------- INV-3: структура ноутбука
def _expected_gen023(base_src, rect_bottom):
    """Эталон gen023 = BASE + вставка POLICY_STYLES + правки compare_policies (specs/V12.md, п. 1–2)."""
    s = base_src
    assert s.count("def compare_policies") == 1
    s = s.replace("def compare_policies", POLICY_STYLES_BLOCK + "def compare_policies", 1)
    edits = [
        ("        axes[0].plot(np.arange(1, horizon + 1), result['regret'], color=color, linewidth=2, label=name)\n",
         "        axes[0].plot(np.arange(1, horizon + 1), result['regret'], color=color, linewidth=2, label=name,\n"
         "                     **POLICY_STYLES[name], markevery=0.1, markersize=6)\n"),
        ("        axes[1].plot(np.arange(window, horizon + 1), smoothed, color=color, linewidth=2)\n",
         "        axes[1].plot(np.arange(window, horizon + 1), smoothed, color=color, linewidth=2,\n"
         "                     **POLICY_STYLES[name], markevery=0.1, markersize=6)\n"),
        ("    axes[0].legend(fontsize=10)\n", ""),
        ("    axes[1].set(xlabel='Шаг', ylabel='Доля выбора лучшей ручки', ylim=(0, 1.02), "
         "title='Как быстро стратегии находят лучшую ручку')\n",
         "    axes[1].set(xlabel='Шаг', ylabel='Доля выбора лучшей ручки', ylim=(0, 1.02), "
         "title='Как быстро стратегии находят лучшую ручку')\n"
         "    fig.legend(*axes[0].get_legend_handles_labels(), loc='lower center', ncol=3, fontsize=10, "
         "frameon=False)\n"),
        ("    plt.tight_layout()\n", f"    plt.tight_layout(rect=(0, {rect_bottom}, 1, 1))\n"),
    ]
    for old, new in edits:
        assert s.count(old) == 1, f"фрагмент BASE не найден однократно: {old[:60]!r}"
        s = s.replace(old, new)
    return s


def _policies_block(src):
    m = re.search(r"^POLICIES = \{\n.*?^\}\n", src, re.S | re.M)
    assert m, "блок POLICIES не найден"
    return m.group(0)


def _check_inv3(base_nb, rev_nb, base_raw, rev_raw):
    """INV-3: различия BASE->REV только в gen023 (source), gen025/gen028 (outputs), таблицы равны BASE."""
    ids_b = [_cell_id(c) for c in base_nb["cells"]]
    ids_r = [_cell_id(c) for c in rev_nb["cells"]]
    assert ids_b == ids_r, "состав и порядок ячеек различаются"
    for cb, cr in zip(base_nb["cells"], rev_nb["cells"]):
        cid = _cell_id(cb)
        if cid in CHANGED:
            continue
        assert cb == cr, f"ячейка {cid} вне изменённых различается с BASE"

    # gen023: только source; эталон строится из BASE
    cb, cr = _cell(base_nb, "gen023"), _cell(rev_nb, "gen023")
    assert {k: v for k, v in cb.items() if k != "source"} == {k: v for k, v in cr.items() if k != "source"}, \
        "gen023: различаются поля кроме source"
    m = RECT_RE.search("".join(cr["source"]))
    assert m, "в REV gen023 нет plt.tight_layout(rect=(0, x, 1, 1))"
    assert 0.08 <= float(m.group(1)) <= 0.22, f"нижняя граница rect {m.group(1)} вне [0.08, 0.22]"
    base_src = "".join(cb["source"])
    rev_src = "".join(cr["source"])
    assert _policies_block(base_src) in rev_src, "блок POLICIES изменён"
    expected = _expected_gen023(base_src, m.group(1))
    assert rev_src == expected, "gen023: source не равен эталону BASE + правки спеки"

    # ключи POLICY_STYLES совпадают с ключами POLICIES (строки скопированы из POLICIES)
    keys_pol = re.findall(r"^    '([^']+)': \(", _policies_block(base_src), re.M)
    keys_sty = re.findall(r"^    '([^']+)': dict\(", POLICY_STYLES_BLOCK, re.M)
    assert keys_sty == keys_pol, f"ключи POLICY_STYLES {keys_sty} != POLICIES {keys_pol}"

    # gen025, gen028: различается только outputs; таблицы (execute_result) и text/plain display равны BASE
    for cid in TABLE_CELLS:
        cb, cr = _cell(base_nb, cid), _cell(rev_nb, cid)
        assert {k: v for k, v in cb.items() if k != "outputs"} == {k: v for k, v in cr.items() if k != "outputs"}, \
            f"{cid}: различаются поля кроме outputs"
        ob, orr = cb["outputs"], cr["outputs"]
        assert [o["output_type"] for o in ob] == [o["output_type"] for o in orr], f"{cid}: типы выводов"
        exe_b = [o for o in ob if o["output_type"] == "execute_result"]
        exe_r = [o for o in orr if o["output_type"] == "execute_result"]
        assert len(exe_b) == len(exe_r) == 1, f"{cid}: execute_result"
        # сравнивается содержимое текста (nbformat допускает list строк и одну строку; см. отчёт, наблюдение о формате)
        for k in ("text/plain", "text/html"):
            assert "".join(exe_r[0]["data"][k]) == "".join(exe_b[0]["data"][k]), f"{cid}: {k} таблицы"
        disp_b = [o for o in ob if o["output_type"] == "display_data"]
        disp_r = [o for o in orr if o["output_type"] == "display_data"]
        assert ["".join(o["data"]["text/plain"]) for o in disp_r] == \
            ["".join(o["data"]["text/plain"]) for o in disp_b], f"{cid}: text/plain display_data"
        pngs_r = [o["data"]["image/png"] for o in disp_r if "image/png" in o["data"]]
        pngs_b = [o["data"]["image/png"] for o in disp_b if "image/png" in o["data"]]
        assert len(pngs_r) == 1, f"{cid}: PNG в REV {len(pngs_r)}, ожидался ровно 1"
        assert pngs_r[0] != pngs_b[0], f"{cid}: PNG не изменился относительно BASE (правка не перенесена)"

    # формат: round-trip indent 2 для BASE и REV
    for raw in (base_raw, rev_raw):
        assert json.dumps(json.loads(raw), indent=2, ensure_ascii=False) + "\n" == raw, "round-trip indent 2"


def _rev_commit_files():
    out = _git("log", "--grep=^V12:", "--name-only", "--format=COMMIT %H", "HEAD")
    commits, cur = {}, None
    for line in out.splitlines():
        if line.startswith("COMMIT "):
            cur = line.split()[1]
            commits[cur] = []
        elif line.strip():
            commits[cur].append(line.strip())
    return commits


# ---------------------------------------------------------------- тесты
@pytest.fixture(scope="module")
def rev_raw():
    return _raw(_rev())


@pytest.fixture(scope="module")
def base_raw():
    return _raw(_base())


def test_inv_1_policy_styles_distinct_and_same_on_both_axes(rev_raw):
    """INV-1 (крит. 1, 2): шесть политик различимы парой (стиль, маркер); одинаковы на обеих панелях."""
    ns, fig = _build(rev_raw)
    try:
        _check_inv1(ns, fig)
    finally:
        import matplotlib.pyplot as plt
        plt.close("all")


def test_inv_1_detector_base_fails(base_raw):
    """Детектор INV-1: на BASE все линии сплошные без маркера -> проверка обязана упасть."""
    ns, fig = _build(base_raw)
    try:
        with pytest.raises(AssertionError):
            _check_inv1(ns, fig)
    finally:
        import matplotlib.pyplot as plt
        plt.close("all")


def test_inv_2_single_figure_legend_outside_axes(rev_raw):
    """INV-2 (крит. 3): одна легенда уровня фигуры, у осей нет, 6 записей по POLICIES, не пересекает оси."""
    ns, fig = _build(rev_raw)
    try:
        _check_inv2(ns, fig)
    finally:
        import matplotlib.pyplot as plt
        plt.close("all")


def test_inv_2_detector_base_fails(base_raw):
    """Детектор INV-2: на BASE легенда у axes[0] -> проверка обязана упасть."""
    ns, fig = _build(base_raw)
    try:
        with pytest.raises(AssertionError):
            _check_inv2(ns, fig)
    finally:
        import matplotlib.pyplot as plt
        plt.close("all")


def test_inv_3_structure_vs_base(base_raw, rev_raw):
    """INV-3 (крит. 4; Q-INV-D): вне gen023/gen025/gen028 ячейки равны BASE; gen023 = эталон; таблицы = BASE."""
    _check_inv3(json.loads(base_raw), json.loads(rev_raw), base_raw, rev_raw)


def test_inv_3_detector_mutated_table_fails(base_raw, rev_raw):
    """Детектор INV-3: мутация таблицы gen025 (617.146 -> 617.147) в памяти -> проверка обязана упасть."""
    mutated = copy.deepcopy(json.loads(rev_raw))
    for o in _cell(mutated, "gen025")["outputs"]:
        if o["output_type"] == "execute_result":
            o["data"]["text/plain"] = "".join(o["data"]["text/plain"]).replace("617.146", "617.147")
    assert mutated != json.loads(rev_raw), "мутация не применилась"
    with pytest.raises(AssertionError):
        _check_inv3(json.loads(base_raw), mutated, base_raw, rev_raw)


def test_inv_3_commits_within_whitelist():
    """INV-3: коммиты «V12:» касаются только файлов белого списка."""
    bad = []
    for commit, files in _rev_commit_files().items():
        for f in files:
            if not any(fnmatch.fnmatch(f, p) for p in WHITELIST):
                bad.append((commit, f))
    assert not bad, f"файлы вне белого списка: {bad}"


@pytest.mark.slow
def test_inv_4_rerun_text_outputs_equal_rev(tmp_path, rev_raw):
    """INV-4 (slow): полное исполнение REV в .venv-tests; тексты выводов code-ячеек равны REV.

    Протокол specs/V7.md: backend=None (inline PNG), шрифт Arial -> Liberation Sans через IPYTHONDIR,
    cell_timeout=1800. Тексты: stream, text/plain, text/html; `<Figure size …>` не сравнивается.
    Расхождения: ровно EXPECTED_RERUN_MISMATCH (решение формана); любое другое — FAIL.
    """
    from exec_helpers import execute_notebook

    ipy = tmp_path / "ipython"
    startup = ipy / "profile_default" / "startup"
    startup.mkdir(parents=True)
    (startup / "00-arial-alias.py").write_text(
        "import dataclasses\n"
        "from matplotlib import font_manager as fm\n"
        "fm.fontManager.ttflist += [dataclasses.replace(e, name='Arial') for e in fm.fontManager.ttflist\n"
        "                          if e.name == 'Liberation Sans']\n", encoding="utf-8")
    cwd = tmp_path / "lesson"
    cwd.mkdir()

    rev_nb = json.loads(rev_raw)
    import nbformat
    # nbformat.reads приводит source/текст выводов к строкам (nbclient требует строку в source)
    run = execute_notebook(nbformat.reads(rev_raw, as_version=4), cwd=cwd, backend=None, cell_timeout=1800,
                           total_timeout=3600, extra_env={"IPYTHONDIR": str(ipy)})
    run_nb = json.loads(json.dumps(run))

    def texts(cell):
        out = []
        for o in cell.get("outputs", []):
            if o["output_type"] == "stream":
                out.append(("stream", o["name"], "".join(o["text"]).replace(str(cwd), "<DIR>")))
            elif o["output_type"] in ("display_data", "execute_result"):
                for k in ("text/plain", "text/html"):
                    if k in o.get("data", {}):
                        t = "".join(o["data"][k]).replace(str(cwd), "<DIR>")
                        if k == "text/plain" and o["output_type"] == "display_data" and FIG_SIZE_RE.match(t.strip()):
                            continue
                        out.append((o["output_type"], k, t))
        return out

    rev_codes = [c for c in rev_nb["cells"] if c["cell_type"] == "code"]
    run_codes = [c for c in run_nb["cells"] if c["cell_type"] == "code"]
    assert [_cell_id(c) for c in rev_codes] == [_cell_id(c) for c in run_codes], "состав code-ячеек"
    mismatch = {}
    for cr, cn in zip(rev_codes, run_codes):
        if texts(cr) != texts(cn):
            mismatch[_cell_id(cr)] = (texts(cr), texts(cn))
    print(f"\nINV-4: расхождения текстов выводов: {sorted(mismatch)}")
    for cid, (a, b) in mismatch.items():
        print(f"--- {cid}\nREV: {a!r}\nRE : {b!r}"[:1500])
    assert set(mismatch) == EXPECTED_RERUN_MISMATCH, \
        f"расхождения {sorted(mismatch)} != ожидаемых {sorted(EXPECTED_RERUN_MISMATCH)}"
