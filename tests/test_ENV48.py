"""ENV-48 — л10 §3.1: один график сравнения методов (интерактив), статичного дубля нет (бриф ведущего; спеки нет).

Постановка — заказчик: «В лекции futility в 3.1. Сквозной пример интерактив повторяется после графика, оставь
только интерактив (можешь в самом ноутбуке поменять код, чтобы статики там не было)».

До задачи: в §3.1 («3.1. Сквозной пример») ячейка `code-034` определяла `plot_methods` и сразу вызывала её
с таблицей `cmp_df` — статичный plotly-график «Сравнение методов: мощность и расход данных (слева), ошибка
I рода (справа)», а через две ячейки `code-035` — интерактив `plot_comparison` (K, α-/β-spending, γ), чей кадр
по умолчанию строится той же `plot_methods`: тот же набор следов (типы и имена). ENV-31 такую пару не видит:
его правило — байт в байт равные light/dark SVG, а здесь plotly-JSON с другим числом симуляций (20 000 против
8 000) и другим заголовком.

Решение — в ноутбуке, на уровне кода: вызов `plot_methods(cmp_df, …)` удалён из `code-034` вместе с его
сохранённым выводом (определение `plot_methods` остаётся — его вызывает `plot_comparison`); комментарий
`code-033` больше не обещает графики на `cmp_df`. Тексты раздела статичный график не упоминали — не менялись.

Дубль определяется машинно по данным (ноутбук или бандл): статичная plotly-фигура того же раздела, что и
показываемая карточка interact (`status == "ok"`), с тем же набором следов `[(type, name), …]`, что у кадра по
умолчанию (`axis.default_index`). Другие графики раздела (развёртка по θ, `code-sweep-plot`) не помечаются.
Правило ENV-31 (байты SVG) отдельное — здесь не заменяется и не меняется.

Инварианты:
- (а) код ноутбука: ни в одной ячейке нет вызова `plot_methods` вне определений функций; `code-034` — только
      определения и без выводов; `plot_methods` определена раньше карточки и нужна `plot_comparison`, которую
      показывает `interact` ячейки `code-035`;
- (б) данные ноутбука + манифест фигур: в §3.1 ровно одна карточка (`code-035`, status "ok") и ни одной
      статичной plotly-фигуры с набором следов кадра по умолчанию; единственный статичный график раздела —
      развёртка `code-sweep-plot`; таблица `code-033` (text/html) и печать `code-033-derived` — источники
      чисел текста — на месте;
- (в) бандл (собранный сайт): то же правило по `data/l10.json` и кадрам бандла; у `code-034` в данных нет
      выводов и interact, у `code-035` interact status "ok";
- (г) чтение (headless, slow): read.html#l10 — в ячейках §3.1 ровно два .plotly (карточка `code-035` и
      развёртка `code-sweep-plot`); у `code-034` нет ни .plotly, ни <figure>, ни пометки .dup-note; запросов
      к ядру нет.

Детекторы обязательны: вернуть статику в копию ноутбука (вывод с фигурой кадра по умолчанию — по данным;
вызов `plot_methods(cmp_df, …)` в коде — по коду), вернуть статичный вывод в копию данных бандла, убрать
карточку — красный.
"""
import ast
import copy
import json
import re

import pytest

from exec_helpers import ROOT

FIG = ROOT / "figures"
SLUG = "l10"
NOTEBOOK = ROOT / "1. Дизайн и анализ экспериментов" / "10. Futility-анализ" / "lecture.ipynb"
PLOTLY = "application/vnd.plotly.v1+json"
IMAGES = ("image/png", "image/svg+xml")
SECTION_START = re.compile(r"^#{4}\s+3\.1\.\s")     # «#### 3.1. Сквозной пример»
HEADING = re.compile(r"^(#{1,6})\s+\S")
CARD_CELL, DEF_CELL, SHOWN_FN, DRAW_FN = "code-035", "code-034", "plot_comparison", "plot_methods"
SECTION_HEAD, SECTION_TAIL = "a77370df", "code-sweep-plot"   # якорь содержания раздела
SECTION_ORDER = ("code-033", "code-033-derived", "code-034", "code-035")
REMOVED_TITLE = "Сравнение методов: мощность и расход данных (слева), ошибка I рода (справа)"


# ---------------------------------------------------------------- данные: раздел, графики, карточки

def _src(cell):
    s = cell.get("source") or ""
    return "".join(s) if isinstance(s, list) else s


def _cid(cell, i=None):
    """Id ячейки как в env/build.py::_cell_id (зеркало figures/runner.py::_cell_id)."""
    cid = (cell.get("metadata") or {}).get("id") or cell.get("id")
    return cid if cid else (f"c{i}" if i is not None else None)


def _heading(cell):
    """(уровень, текст) заголовка markdown-ячейки — вся первая непустая строка; не заголовок → None."""
    if cell.get("cell_type", cell.get("type")) != "markdown":
        return None
    first = next((ln for ln in _src(cell).splitlines() if ln.strip()), "")
    m = HEADING.match(first)
    return (len(m.group(1)), first.strip()) if m else None


def section(cells):
    """Ячейки раздела 3.1: от заголовка `#### 3.1.` до следующего заголовка уровня не глубже (до `### 3.2.`)."""
    i0 = next(i for i, c in enumerate(cells) if (h := _heading(c)) and SECTION_START.match(h[1]))
    level = _heading(cells[i0])[0]
    out = [cells[i0]]
    for c in cells[i0 + 1:]:
        h = _heading(c)
        if h and h[0] <= level:
            break
        out.append(c)
    return out


def static_figures(cell):
    """Статичные графики ячейки, которые чтение показывает само: [('plotly', фигура), …] — выводы с plotly-mime,
    [('image', None), …] — image/*; пары `figures` манифеста, кроме скрытых дублей (twin_of)."""
    out = []
    for o in cell.get("outputs") or []:
        data = o.get("data") or {}
        if o.get("output_type") not in ("display_data", "execute_result"):
            continue
        if isinstance(data.get(PLOTLY), dict):
            out.append(("plotly", data[PLOTLY]))
        out += [("image", None) for mime in IMAGES if mime in data]
    pairs = cell.get("figures") or []
    out += [("figure", None) for p in (pairs if isinstance(pairs, list) else [pairs]) if "twin_of" not in p]
    return out


def signature(fig):
    """Набор следов фигуры plotly: [(type, name), …] — «тот же график» = тот же набор следов."""
    return [(t.get("type"), t.get("name")) for t in (fig or {}).get("data") or []]


def shown_cards(sec):
    """[id ячеек] показываемых карточек interact (status "ok") среди `sec`."""
    return [c["id"] for c in sec if (c.get("interact") or {}).get("status") == "ok"]


def default_frame_fig(entry, root):
    """Plotly-фигура кадра по умолчанию карточки (`root` — каталог, от которого отсчитан путь кадра)."""
    fr = entry["frames"][entry["axis"]["default_index"]]
    return json.loads((root / fr["plotly"]).read_text(encoding="utf-8")) if fr.get("kind") == "plotly" else None


def section_problems(cells, frame_fig):
    """(б)/(в): список проблем раздела 3.1 (пустой — инвариант держится) по данным ячеек (вид данных бандла:
    id, type, source, outputs, interact). `frame_fig` — фигура кадра по умолчанию карточки `code-035`."""
    sec = section(cells)
    problems = []
    shown = shown_cards(sec)
    if shown != [CARD_CELL]:
        problems.append(f"показываемые карточки interact в разделе 3.1: {shown}, ожидалась ровно {CARD_CELL}")
    sig = signature(frame_fig)
    if not sig:
        return problems + ["у кадра по умолчанию карточки нет plotly-следов — сравнивать не с чем"]
    for c in sec:
        for kind, fig in static_figures(c):
            if kind == "plotly" and signature(fig) == sig:
                problems.append(f"статичный график ячейки {c['id']} повторяет кадр интерактива {CARD_CELL}: {sig}")
    return problems


def _sources(cells):
    """Источники чисел текста раздела: (число table-выводов с text/html в `code-033`, число потоков печати
    в `code-033-derived`) — по id ячейки (ноутбук) или id данных бандла."""
    by_id = {c["id"]: c for c in cells}
    table = [o for o in by_id["code-033"].get("outputs") or []
             if o.get("output_type") in ("display_data", "execute_result") and "text/html" in (o.get("data") or {})]
    printed = [o for o in by_id["code-033-derived"].get("outputs") or [] if o.get("output_type") == "stream"]
    return len(table), len(printed)


# ---------------------------------------------------------------- код: вызовы вне определений

def _call_name(call):
    f = call.func
    if isinstance(f, ast.Name):
        return f.id
    return f.attr if isinstance(f, ast.Attribute) else None


def _toplevel_calls(src, name):
    """Узлы вызовов `name(...)` на верхнем уровне ячейки — вне определений функций и классов."""
    tree = ast.parse(src)
    found = []

    def visit(node):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
                continue
            if isinstance(child, ast.Call) and _call_name(child) == name:
                found.append(child)
            visit(child)

    visit(tree)
    return found


def _calls_in(node, name):
    return [n for n in ast.walk(node) if isinstance(n, ast.Call) and _call_name(n) == name]


def code_problems(cells):
    """(а): список проблем по коду ноутбука (пустой — инвариант держится)."""
    problems = []
    code = [(i, c) for i, c in enumerate(cells) if c.get("cell_type") == "code"]
    by_id = {_cid(c, i): (i, c) for i, c in code}
    for i, c in code:
        lines = [n.lineno for n in _toplevel_calls(_src(c), DRAW_FN)]
        if lines:
            problems.append(f"ячейка {_cid(c, i)} вызывает {DRAW_FN} вне определений (строки {lines}) — статичный график")
    if any(need not in by_id for need in (DEF_CELL, CARD_CELL)):
        return problems + [f"в ноутбуке нет code-ячейки {DEF_CELL!r} или {CARD_CELL!r}"]
    i_def, c_def = by_id[DEF_CELL]
    i_card, c_card = by_id[CARD_CELL]
    body = ast.parse(_src(c_def)).body
    if any(isinstance(n, ast.Expr) for n in body) or not any(
            isinstance(n, ast.FunctionDef) and n.name == DRAW_FN for n in body):
        problems.append(f"ячейка {DEF_CELL}: ожидались только определения, а на верхнем уровне есть выражение")
    if c_def.get("outputs"):
        problems.append(f"ячейка {DEF_CELL}: сохранённый вывод не пуст ({len(c_def['outputs'])})")
    if i_def >= i_card:
        problems.append(f"определение {DRAW_FN} (ячейка {DEF_CELL}) идёт не раньше карточки {CARD_CELL}")
    card_src = _src(c_card)
    shown = [n for n in _toplevel_calls(card_src, "interact")
             if n.args and isinstance(n.args[0], ast.Name) and n.args[0].id == SHOWN_FN]
    fns = [n for n in ast.parse(card_src).body if isinstance(n, ast.FunctionDef) and n.name == SHOWN_FN]
    if not shown:
        problems.append(f"ячейка {CARD_CELL} не показывает {SHOWN_FN} через interact на верхнем уровне")
    if not fns or not _calls_in(fns[0], DRAW_FN) or not _calls_in(fns[0], "FigureWidget"):
        problems.append(f"{SHOWN_FN} больше не строит FigureWidget через {DRAW_FN}")
    return problems


# ---------------------------------------------------------------- загрузка

def _notebook():
    return json.loads(NOTEBOOK.read_text(encoding="utf-8"))


def _manifest():
    return json.loads((FIG / SLUG / "manifest.json").read_text(encoding="utf-8"))


def _notebook_view(nb, manifest):
    """Ячейки ноутбука в форме данных бандла: id, type, source (строка), outputs; карточки interact — записи
    манифеста фигур с путями кадров от `figures/l10/`."""
    cards = {e["cell"]: e for e in manifest.get("interact") or [] if e.get("status") == "ok"}
    out = []
    for i, c in enumerate(nb["cells"]):
        d = {"id": _cid(c, i), "cell_type": c["cell_type"], "source": _src(c), "outputs": c.get("outputs") or []}
        if d["id"] in cards:
            d["interact"] = copy.deepcopy(cards[d["id"]])
        out.append(d)
    return out


def _static_output(fig):
    return {"output_type": "display_data", "metadata": {}, "data": {PLOTLY: copy.deepcopy(fig)}}


# ---------------------------------------------------------------- (а): код ноутбука

def test_env48_code_no_static_call_and_draw_function_kept():
    """(а) `plot_methods` не вызывается вне определений; `code-034` — только определения, без вывода;
    `plot_methods` определена раньше карточки и нужна `plot_comparison`, которую показывает interact;
    заголовок убранного статичного графика в ноутбуке больше не встречается."""
    nb = _notebook()
    cells = _notebook_view(nb, _manifest())
    assert code_problems(cells) == []
    by_id = {c["id"]: c for c in cells}
    assert by_id["code-034"]["outputs"] == [] and by_id["code-034"]["source"].rstrip().endswith("return fig")
    assert "def plot_methods" in by_id["code-034"]["source"] and "cmp_df" not in by_id["code-034"]["source"]
    assert REMOVED_TITLE not in json.dumps(nb, ensure_ascii=False)


# ---------------------------------------------------------------- (б): данные ноутбука + манифест

def test_env48_notebook_section31_single_chart():
    """(б) В §3.1 одна карточка (`code-035`) и нет статичной plotly-фигуры с набором следов её кадра по
    умолчанию; единственный статичный график раздела — развёртка `code-sweep-plot`; таблица и печать на месте."""
    cells = _notebook_view(_notebook(), _manifest())
    card = next(c for c in cells if c["id"] == CARD_CELL)["interact"]
    assert card["status"] == "ok"
    assert section_problems(cells, default_frame_fig(card, FIG / SLUG)) == []
    sec = section(cells)
    ids = [c["id"] for c in sec]
    assert ids[0] == SECTION_HEAD and ids[-1] == SECTION_TAIL, ids
    assert [x for x in ids if x in SECTION_ORDER] == list(SECTION_ORDER), ids
    statics = {c["id"]: [kind for kind, _ in static_figures(c)] for c in sec if static_figures(c)}
    assert statics == {SECTION_TAIL: ["plotly"]}, f"статичные графики §3.1: {statics}"
    assert _sources(cells) == (1, 1), "таблица code-033 или печать code-033-derived пропали"


# ---------------------------------------------------------------- (в): бандл

def test_env48_bundle_section31_single_chart(built_site):
    """(в) В собранном бандле то же правило по data/l10.json и кадрам бандла; у `code-034` нет выводов и
    interact, у `code-035` карточка status "ok"."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    env_dir = built_site.out / "env"
    raw = (env_dir / "data" / f"{SLUG}.json").read_text(encoding="utf-8")
    data = json.loads(raw)
    cells = data["cells"]
    by_id = {c["id"]: c for c in cells}
    card = by_id[CARD_CELL]["interact"]
    assert card["status"] == "ok" and by_id[CARD_CELL]["interactive"] is True
    assert by_id["code-034"]["outputs"] == [] and "interact" not in by_id["code-034"]
    assert section_problems(cells, default_frame_fig(card, env_dir)) == []
    sec = section(cells)
    assert [c["i"] for c in sec] == list(range(sec[0]["i"], sec[-1]["i"] + 1))   # ячейки раздела подряд
    statics = {c["id"]: [kind for kind, _ in static_figures(c)] for c in sec if static_figures(c)}
    assert statics == {SECTION_TAIL: ["plotly"]}, statics
    assert _sources(cells) == (1, 1)
    assert REMOVED_TITLE not in raw


# ---------------------------------------------------------------- детекторы

def test_env48_detectors_restored_static_is_red():
    """Детекторы на копиях: статичный вывод с фигурой кадра по умолчанию в `code-034` (данные ноутбука и данные
    бандла), вызов `plot_methods(cmp_df, …)` в коде, убранная карточка — проверщики это видят; текущие данные —
    эталон без проблем. Другой график раздела (развёртка) проверщик дублем не считает."""
    cells = _notebook_view(_notebook(), _manifest())
    card = next(c for c in cells if c["id"] == CARD_CELL)["interact"]
    fig = default_frame_fig(card, FIG / SLUG)
    assert signature(fig) == [("bar", "Мощность"), ("bar", "Использовано данных (меньше = экономия)"),
                              ("scatter", "номинальная α = 0.05 (правая ось)"),
                              ("scatter", "Ошибка I рода, FPR (правая ось)")], signature(fig)
    assert section_problems(cells, fig) == [] and code_problems(cells) == [], "эталон сам с проблемами"
    sweep = signature(next(c for c in cells if c["id"] == SECTION_TAIL)["outputs"][0]["data"][PLOTLY])
    assert len(sweep) == 4 and sweep != signature(fig), "развёртка — другой график, не дубль"

    # 1) статичный вывод вернули в копию ноутбука — тот же график, что у карточки (данные ноутбука)
    a = copy.deepcopy(cells)
    next(c for c in a if c["id"] == "code-034")["outputs"] = [_static_output(fig)]
    got = section_problems(a, fig)
    assert got == [f"статичный график ячейки code-034 повторяет кадр интерактива {CARD_CELL}: {signature(fig)}"], got
    assert any("сохранённый вывод не пуст" in p for p in code_problems(a))

    # 2) вызов вернули в код — детектор по коду
    b = copy.deepcopy(cells)
    next(c for c in b if c["id"] == "code-034")["source"] += f'\n\nplot_methods(cmp_df, "{REMOVED_TITLE}")\n'
    got = code_problems(b)
    assert any("вызывает plot_methods вне определений" in p for p in got), got
    assert any("есть выражение" in p for p in got), got

    # 3) данные бандла: карточка в ячейке, пути кадров от корня бандла — статичный вывод в копии данных
    bundle = copy.deepcopy(cells)
    for c in bundle:
        c["type"] = c.pop("cell_type")
        for fr in (c.get("interact") or {}).get("frames") or []:
            fr["plotly"] = f"figures/{SLUG}/" + fr["plotly"]
    bundled_card = next(c for c in bundle if c["id"] == CARD_CELL)["interact"]
    assert section_problems(bundle, default_frame_fig(bundled_card, FIG.parent)) == []
    e = copy.deepcopy(bundle)
    next(c for c in e if c["id"] == "code-034")["outputs"] = [_static_output(fig)]
    assert any("code-034" in p and "повторяет кадр" in p for p in section_problems(e, fig))

    # 4) карточка больше не показывается — «ровно одна карточка в разделе» нарушено
    f = copy.deepcopy(bundle)
    next(c for c in f if c["id"] == CARD_CELL)["interact"]["status"] = "static"
    assert section_problems(f, fig) == [f"показываемые карточки interact в разделе 3.1: [], ожидалась ровно {CARD_CELL}"]


# ---------------------------------------------------------------- (г): чтение (headless, slow)

def _dom_facts(cdp, t26, indices):
    """{номер ячейки: факты DOM чтения или null, если блока выводов ячейки в DOM нет}. Блок выводов ищем по
    `data-cell-out`: у code-ячеек группы (`group`, свёрнутый блок `div.code-group`) обёртки `.cell[data-cell]`
    в чтении нет — показываются только `pre.code` и блок выводов. График = внешний `.plotly` (вложенные `.plotly`
    самой библиотеки не считаем)."""
    js = """(() => {
  const out = {};
  for (const i of %s) {
    const o = document.querySelector('#app [data-cell-out="' + i + '"]');
    const plots = o ? Array.from(o.querySelectorAll('.plotly')).filter((p) => !p.parentElement.closest('.plotly')) : [];
    out[i] = !o ? null : {
      cls: o.className,
      plotly: plots.length,
      inCard: plots.filter((p) => p.closest('.outputs.precalc')).length,
      figure: o.querySelectorAll('figure').length,
      cards: (o.matches('.outputs.precalc') ? 1 : 0) + o.querySelectorAll('.outputs.precalc').length,
      dup: o.querySelectorAll('.dup-note').length,
      outputs: o.children.length,
    };
  }
  return out;
})()""" % json.dumps(indices)
    return {int(k): v for k, v in t26._evaluate(cdp, js).items()}     # ключи объекта JS приходят строками


def _dom_wrappers(cdp, t26):
    """{номер ячейки: 'класс|текст первого заголовка'} обёрток `.cell[data-cell]` чтения."""
    got = t26._evaluate(cdp, """Object.fromEntries(Array.from(document.querySelectorAll('#app .cell[data-cell]'))
      .map((e) => [e.getAttribute('data-cell'),
                   e.className + '|' + ((e.querySelector('h3, h4') || {}).textContent || '')]))""")
    return {int(k): v for k, v in got.items()}


@pytest.mark.slow
def test_env48_headless_reading_section31_one_chart(built_site):
    """(г) read.html#l10: в ячейках §3.1 ровно два .plotly — карточка `code-035` и развёртка `code-sweep-plot`;
    у `code-034` блок выводов на месте и пуст: нет .plotly, <figure> и пометки дубля; запросов к ядру и ошибок
    нет."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    t26 = pytest.importorskip("test_ENV26")
    env_dir = built_site.out / "env"
    data = json.loads((env_dir / "data" / f"{SLUG}.json").read_text(encoding="utf-8"))
    sec = section(data["cells"])
    idx = [c["i"] for c in sec]
    code_idx = [c["i"] for c in sec if c["type"] == "code"]
    grouped = {c["i"] for c in sec if c.get("group")}
    def_cell = next(c["i"] for c in sec if c["id"] == "code-034")
    card_cell = next(c["i"] for c in sec if c["id"] == CARD_CELL)
    sweep_cell = next(c["i"] for c in sec if c["id"] == SECTION_TAIL)
    with t26._static_server(env_dir) as origin, t26._headless() as cdp:
        cdp.call("Page.navigate", {"url": f"{origin}/read.html#{SLUG}"})
        assert t26._wait(cdp, "document.readyState === 'complete' && document.querySelectorAll('#app .cell').length > 0")
        t26._evaluate(cdp, t26.THEME_TO % "'light'")
        assert t26._wait(cdp, "document.querySelectorAll('#app .plotly').length >= 2", 60), "графики не отрисованы"
        t26._settle(cdp, seconds=1.0)
        facts = _dom_facts(cdp, t26, idx)
        assert all(facts[i] for i in code_idx), f"не у всех code-ячеек §3.1 есть блок выводов в чтении: {facts}"
        assert all(facts[i] is None for i in idx if i not in code_idx), facts
        wrap = _dom_wrappers(cdp, t26)
        assert set(idx) - set(wrap) == grouped, "обёртки .cell есть не у всех ячеек раздела, кроме ячеек группы"
        assert wrap[idx[0]].startswith("cell cell-markdown|3.1."), wrap[idx[0]]
        assert wrap[idx[-1]].startswith("cell cell-code|"), wrap[idx[-1]]
        plotly = {i: f["plotly"] for i, f in facts.items() if f and f["plotly"]}
        assert plotly == {card_cell: 1, sweep_cell: 1}, plotly
        assert facts[card_cell]["inCard"] == 1 and facts[card_cell]["cards"] == 1, facts[card_cell]
        assert facts[sweep_cell]["cards"] == 0 and facts[sweep_cell]["inCard"] == 0, facts[sweep_cell]
        d = facts[def_cell]
        assert (d["plotly"], d["figure"], d["outputs"], d["dup"], d["cards"]) == (0, 0, 0, 0, 0), d
        assert sum(f["dup"] for f in facts.values() if f) == 0, "в разделе появилась пометка скрытого дубля"
        urls = cdp.urls()
        assert t26.kernel_requests(urls, origin) == [], t26.kernel_requests(urls, origin)
        # favicon.ico страница не объявляет; его 404 — запрос самого браузера, не ресурс бандла (как в ENV-31/44).
        assert cdp.exceptions() == [] and [f for f in cdp.http_failures() if not f[1].endswith("/favicon.ico")] == []
