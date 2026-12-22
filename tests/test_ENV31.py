"""ENV-31 — один интерактивный график вместо пары «статичный + интерактивный» (бриф ведущего; спеки нет).

Постановка — заказчик: «Давай убрать дублирование графиков (статичных для нужного расчёта и интерактивные) —
сделать просто один интерактивный с сразу выставленным значением ползунков в нужный (и явно на линии ползунка
пометить где оно, чтобы можно было вернуть)».

Дубль определяется машинно и консервативно (env/build.py::_mark_twin_figures): статичная фигура ячейки не
дальше TWIN_WINDOW ячеек от ячейки с показываемой записью interact (status "ok"), у которой sha256 светлой И
тёмной версии (figures/<slug>/manifest.json) равны sha256 кадра по умолчанию (`axis.default_index`) этой
записи. Такой паре ставятся `twin_of` и `twin_dir` ("above"/"below"), и в чтении (readStatic, ENV-26) render.js
её не показывает — интерактивная карточка рядом даёт тот же график; прочие выводы ячейки (печать, таблицы)
остаются, на месте пары одна пометка .dup-note с направлением. Похожие, но не равные байт в байт фигуры не
помечаются; далёкие — тоже. Эталон метки — то же предусмотренное лекцией значение `axis.default` (кадр по
умолчанию, на нём ползунок стоит при открытии).

Инварианты:
- (а) в бандле помечены ровно пары независимого пересчёта по манифестам и ровно известные три (л12, л15 ×2;
      после VIS-08a дубли л02/л04 сняты, l04 — interact, дублей 0); в чтении у помеченной ячейки нет <figure>,
      есть пометка с направлением, печать на месте;
- (б) у карточки есть метка «эталон»: кнопка .precalc-ref с data-ref-index == axis.default_index и риска
      .precalc-ref-tick на дорожке в том же положении (центр ползунка при k0 из n-1);
- (в) клик по метке и Enter на ней возвращают кадр по умолчанию (пара тем, подпись и сам ползунок); риска не
      перекрывает ползунок в положении эталона (elementFromPoint — сам input);
- (г) при открытии чтения, движении ползунка и возврате — 0 запросов к ядру (всё — статика бандла);
- (д) занятия без interact не изменились: в данных нет twin_of, у пар фигур только {light, dark[, format]},
      в чтении ровно по одному <figure> на вывод image/png у каждой ячейки (у занятий с interact — минус
      помеченные дубли).

Детекторы обязательны: на бандле до задачи (нет `twin_of`, нет .precalc-ref) пункты (а)–(в) красные.
Исполняемая часть — headless-браузер по стенду test_ENV26 (CDP, stdlib); без браузера — skip.
"""
import copy
import importlib.util
import json
import re

import pytest

from exec_helpers import ROOT

ENV = ROOT / "env"
FIG = ROOT / "figures"

# Известные пары «статичный дубль → ячейка interact» (л12, л15) — якорь содержания: пересобранные
# фигуры или новый дубль меняют множество, и тест требует пересмотреть его глазами.
KNOWN_TWINS = {
    ("l12", "gen017"): ("gen015", "above"),
    ("l15", "gen013"): ("gen012", "above"),
    ("l15", "gen031"): ("gen030", "above"),
}
# Похожие, но НЕ равные байт в байт пары: остаются на экране.
NEAR_MISSES = [("l01", "c60"), ("l02", "E2tV7JY0ibGs"), ("l12", "gen011"),
               ("l12", "gen024"), ("l13", "gen011")]
TWIN_LESSON, TWIN_CELL, TWIN_SOURCE = "l12", 17, 15   # «Статичная версия при ICC 0.02» == кадр gen015
INTERACT_NO_TWINS = "l04"  # interact есть (в т.ч. c35 — interact, не фигура), дублей нет: контроль «ниже» не выдумывается
CONTROL = "l06"            # interact есть, дублей нет: число фигур не меняется
SELECT_LESSON = "l15"      # SelectionSlider — метка рядом с <select>
PLAIN = "l03"              # ядро курса без interact: ничего не изменилось
COLOR_LITERAL = re.compile(r"#(?:fff(?:fff)?|000(?:000)?)(?![\da-f])|(?:white|black)(?![-a-z0-9])")


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _text(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def _fn_body(src, signature):
    """Текст функции от строки-заголовка до парной закрывающей скобки (скобки в строках не считаются)."""
    at = src.index(signature)
    i = src.index("{", at)
    depth, quote = 0, None
    while i < len(src):
        ch = src[i]
        if quote:
            if ch == "\\":
                i += 2
                continue
            if ch == quote:
                quote = None
        elif ch in "'\"`":
            quote = ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return src[at:i + 1]
        i += 1
    raise AssertionError(f"нет парной скобки: {signature}")


def _pairs(item):
    return list(item) if isinstance(item, list) else ([item] if item else [])


def _lesson(env_dir, slug):
    return json.loads((env_dir / "data" / f"{slug}.json").read_text(encoding="utf-8"))


def _manifest(slug):
    return json.loads((FIG / slug / "manifest.json").read_text(encoding="utf-8"))


def _expected_twins(data, manifest, window=4):
    """Независимый пересчёт правила: {(ячейка-дубль, светлая версия): (ячейка interact, выше/ниже)}."""
    by_id = {c["id"]: c for c in data["cells"]}
    out = {}
    for c in data["cells"]:
        it = c.get("interact") or {}
        if it.get("status") != "ok":
            continue
        frame = it["frames"][it["axis"]["default_index"]]
        for sha in _pairs(frame.get("sha256")):
            for f in manifest.get("figures") or []:
                static = by_id.get(f["cell"])
                if static is None or not 0 < abs(static["i"] - c["i"]) <= window:
                    continue
                if f["light_sha256"] == sha.get("light") and f["dark_sha256"] == sha.get("dark"):
                    where = "above" if c["i"] < static["i"] else "below"
                    old = out.get((f["cell"], f["light"]))
                    if old is None or abs(static["i"] - c["i"]) <= abs(by_id[old[0]]["i"] - static["i"]):
                        out[(f["cell"], f["light"])] = (c["id"], where)
    return out


def _marked(data):
    """Пометки в данных занятия: {(ячейка, basename светлой версии): (twin_of, twin_dir)}."""
    out = {}
    for c in data["cells"]:
        for pair in _pairs(c.get("figures")):
            if "twin_of" in pair:
                out[(c["id"], pair["light"].rsplit("/", 1)[1])] = (pair["twin_of"], pair["twin_dir"])
    return out


def _twins_of(lesson):
    """{№ ячейки-дубля: (twin_of, twin_dir)}."""
    out = {}
    for c in lesson["cells"]:
        for pair in _pairs(c.get("figures")):
            if "twin_of" in pair:
                out[str(c["i"])] = (pair["twin_of"], pair["twin_dir"])
    return out


def _image_outputs(cell):
    return sum(1 for o in cell.get("outputs") or []
               if o.get("output_type") in ("display_data", "execute_result")
               and "image/png" in (o.get("data") or {}))


def _expected_figures(lesson):
    """{№ ячейки: сколько <figure> должно быть в её выводах}: по одному на вывод image/png минус дубли."""
    out = {}
    for c in lesson["cells"]:
        if c.get("type") != "code" or (c.get("interact") or {}).get("status") == "ok":
            continue  # карточка кадров — отдельная проверка (кадр по умолчанию, п. б)
        twins = sum(1 for pair in _pairs(c.get("figures")) if "twin_of" in pair)
        out[str(c["i"])] = _image_outputs(c) - twins
    return {k: v for k, v in out.items() if v}


# ---------------------------------------------------------------- (а), (д): данные бандла

def test_env31_bundle_marks_exactly_byte_equal_statics(built_site):
    """(а) В бандле `twin_of` стоит ровно у пар независимого пересчёта (обе темы по sha256, дубль не дальше
    окна) — и это в точности известные три (л12, л15 ×2); (д) в занятиях без interact данные не менялись."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    env_dir = built_site.out / "env"
    marked = {}
    for entry in json.loads((env_dir / "manifest.json").read_text(encoding="utf-8"))["lessons"]:
        slug = entry["slug"]
        raw = (env_dir / "data" / f"{slug}.json").read_text(encoding="utf-8")
        data = json.loads(raw)
        src = FIG / slug / "manifest.json"
        has_interact = src.is_file() and bool(json.loads(src.read_text(encoding="utf-8")).get("interact"))
        got = _marked(data)
        for (cell, _), value in got.items():
            marked[(slug, cell)] = value
        if has_interact:
            assert got == _expected_twins(data, _manifest(slug)), slug
        else:
            # (д) занятие без interact: ни пометки, ни лишних ключей у пар фигур, в тексте данных нет twin_of
            assert got == {} and "twin_of" not in raw, slug
            for c in data["cells"]:
                for pair in _pairs(c.get("figures")):
                    assert set(pair) <= {"light", "dark", "format"}, (slug, c["id"], pair)
    assert marked == KNOWN_TWINS, marked
    for slug, cell in NEAR_MISSES:
        assert (slug, cell) not in marked, (slug, cell)
    # Дубль — фигура, а не ячейка: печать дубля остаётся в данных (на неё ссылаются слова занятия).
    l12 = _lesson(env_dir, "l12")
    twin = next(c for c in l12["cells"] if c["id"] == "gen017")
    assert sum(1 for o in twin["outputs"] if o.get("output_type") == "stream") == 1, "печать ячейки-дубля пропала"
    assert _twins_of(l12) == {"17": ("gen015", "above")}   # twin_of только на паре gen017
    interact = next(c for c in l12["cells"] if c["id"] == "gen015")
    assert (interact.get("interact") or {}).get("status") == "ok"
    assert "twin_of" not in json.dumps(interact)           # метка не на карточке interact
    # l04 — контроль после VIS-08a: c35 стал interact (ось m), статичных дублей не осталось.
    l04 = _lesson(env_dir, "l04")
    c35 = next(c for c in l04["cells"] if c["id"] == "c35")
    assert (c35.get("interact") or {}).get("status") == "ok", "l04 c35 — interact"
    assert not any(f.get("cell") == "c35" for f in _manifest("l04").get("figures") or []), "l04 c35 — не фигура"
    assert _twins_of(l04) == {}


def test_env31_mark_twin_figures_rule_on_synthetic_data():
    """Правило пометки на синтетических данных: только фигура в окне от интерактива, равная по ОБЕИМ темам;
    статус static и мульти-фигура — по одной паре; без показываемого interact данные не меняются вовсе (д)."""
    env = _load("env_build_env31", ENV / "build.py")
    pair = lambda name: {"light": f"figures/l99/{name}-light.svg", "dark": f"figures/l99/{name}-dark.svg"}  # noqa: E731
    fig = lambda cell_id, name, l="L", d="D": {"cell": cell_id, "light": f"{name}-light.svg",  # noqa: E731
                                              "dark": f"{name}-dark.svg", "light_sha256": l, "dark_sha256": d}

    def cell(i, cid, figures=None, interact=None):
        c = {"i": i, "id": cid, "type": "code", "outputs": []}
        c.update({"figures": figures} if figures is not None else {})
        c.update({"interact": interact} if interact is not None else {})
        return c

    def ok(default_index=1):
        return {"status": "ok", "axis": {"default_index": default_index},
                "frames": [{"sha256": {"light": "L0", "dark": "D0"}},
                           {"sha256": [{"light": "L", "dark": "D"}, {"light": "L2", "dark": "D2"}]},  # мульти-фигура
                           {"sha256": {"light": "L3", "dark": "D3"}}]}

    data = {"cells": [cell(1, "before", pair("a")), cell(2, "w", interact=ok()), cell(3, "twin", pair("b")),
                      cell(4, "half", pair("c")), cell(5, "multi", [pair("e-1"), pair("e-2")]),
                      cell(7, "static", interact={"status": "static", "reason": "manual"}),
                      cell(8, "far", pair("f")), cell(12, "far_static", pair("g"))]}
    manifest = {"figures": [fig("before", "a"), fig("twin", "b"), fig("half", "c", "L", "X"),
                            fig("multi", "e-1", "L0", "D0"), fig("multi", "e-2", "L2", "D2"), fig("far", "f"),
                            fig("far_static", "g")]}
    assert env._mark_twin_figures(data, manifest, "l99") == [("w", "before"), ("w", "multi"), ("w", "twin")]
    assert _marked(data) == {("before", "a-light.svg"): ("w", "below"), ("twin", "b-light.svg"): ("w", "above"),
                             ("multi", "e-2-light.svg"): ("w", "above")}  # twin_dir — где карточка относительно дубля
    # far (6 ячеек от интерактива) и far_static (равная фигура у статуса static) не помечены; half — тема
    # расходится; у мульти-фигуры помечена одна равная пара, список остаётся списком.
    assert isinstance(data["cells"][4]["figures"], list) and len(data["cells"][4]["figures"]) == 2
    assert "twin_of" not in json.dumps(data["cells"][4]["figures"][0])
    assert "twin_of" not in json.dumps(data["cells"][6]) + json.dumps(data["cells"][7]) + json.dumps(data["cells"][3])
    # (д): без показываемого interact данные не меняются вовсе.
    plain = {"cells": [cell(1, "x", pair("a")), cell(2, "y", interact={"status": "static", "reason": "manual"})]}
    snapshot = copy.deepcopy(plain)
    assert env._mark_twin_figures(plain, {"figures": [fig("x", "a")]}, "l99") == [] and plain == snapshot


# ---------------------------------------------------------------- (а)–(в): рендер и стили

def test_env31_render_hides_twin_in_reading_and_marks_reference():
    """(а) Дубль пропускается только в чтении (readStatic) и только помеченная пара — остальной вывод ячейки
    идёт как раньше; на месте дубля одна пометка с направлением. (б) У карточки есть кнопка-метка «эталон»
    (data-ref-index = k0, aria-label «Вернуть эталон: параметр = значение») и риска на дорожке в той же доле;
    (в) клик возвращает кадр k0 и двигает сам ползунок. Стили метки и пометки — из палитры, без цветовых
    литералов и filter."""
    r = _text("env", "js", "render.js")
    css = _text("env", "css", "app.css")

    outs = _fn_body(r, "export function renderOutputs(el, outputs, opts)")
    skip = "if (fig && fig.twin_of && opts.readStatic) {"
    assert skip in outs
    block = outs[outs.index(skip):]
    block = block[:block.index("renderRich(el, data, hasWidget")]
    assert "twinOf = fig.twin_of;" in block and "i += 1;" in block and "continue;" in block
    assert "if (twinOf) el.appendChild(dupNote(twinWhere));" in outs
    note = _fn_body(r, "function dupNote(where)")
    assert "note.className = 'output dup-note';" in note and "' в положении «эталон»; здесь не повторяется'" in note
    assert "fig.twin_dir === 'below' ? 'ниже' : 'выше'" in outs

    box = _fn_body(r, "function precalcBox(cell, it)")
    assert "const k0 = defaultIndex(it);" in box
    assert "control.appendChild(refControl(parts, it, cell, k0, input));" in box
    ref = _fn_body(r, "function refControl(box, it, cell, k0, input)")
    for token in ("btn.type = 'button';", "btn.className = 'precalc-ref';",
                  "btn.setAttribute('data-ref-index', String(k0));",
                  "btn.setAttribute('aria-label', 'Вернуть эталон: ' + it.axis.name + ' = ' + it.grid[k0].label);",
                  "btn.addEventListener('click', () => box.set(box.k0));",
                  "tick.className = 'precalc-ref-tick';", "tick.setAttribute('aria-hidden', 'true');",
                  "tick.style.setProperty('--precalc-ref', frac);", "const frac = String(n > 1 ? k0 / (n - 1) : 1);",
                  "btn.textContent = 'эталон';"):
        assert token in ref, token
    ctl = _fn_body(r, "function axisControl(box, it, cell, k0)")
    assert "box.set = set;" in ctl and "box.k0 = k0;" in ctl
    assert "if (input.type !== 'checkbox' && input.value !== String(n)) input.value = String(n);" in ctl
    upd = _fn_body(r, "function updateControl(box, it, k)")
    assert "if (box.ref) box.ref.setAttribute('data-at-ref', String(k === box.k0));" in upd
    # Новый код чтения не знает о ядре и запуске (ENV-95/ENV-104).
    for body in (outs, note, ref, ctl):
        for bad in ("kernel", "WebSocket", "/api/", "server.json", "\u25b6", "runControls"):
            assert bad not in body, (bad, body[:60])

    block = css[css.index("/* ---- ENV-31:"):]
    for token in (".precalc-slider-range {", ".precalc-ref-tick {", ".precalc-ref {", ".output.dup-note {",
                  "pointer-events: none;", "calc(var(--precalc-ref, 0) * (100% - var(--precalc-thumb))",
                  '.precalc-ref[data-at-ref="true"]', ".precalc-ref:focus-visible {", "background: var(--accent);"):
        assert token in block, token
    assert not COLOR_LITERAL.search(block) and "filter" not in block.lower()


# ---- headless-браузер по стенду test_ENV26 (CDP, stdlib): без браузера тест пропускается ----

PAGE_FACTS = r"""(() => {
  const figByCell = {};
  for (const box of document.querySelectorAll('#app [data-cell-out]')) {
    if (box.classList.contains('precalc')) continue; // карточка кадров — кадр по умолчанию, п. (б)
    figByCell[box.getAttribute('data-cell-out')] = box.querySelectorAll('figure').length;
  }
  const cards = Array.from(document.querySelectorAll('.outputs.precalc')).map((card) => {
    const input = card.querySelector('input.precalc-range, select.precalc-select, input.precalc-check');
    const btn = card.querySelector('.precalc-ref'), tick = card.querySelector('.precalc-ref-tick');
    const o = { cell: card.getAttribute('data-cell-out'), axis: card.getAttribute('data-precalc'),
      type: input.type === 'range' ? 'range' : input.tagName.toLowerCase(), value: input.value,
      label: card.querySelector('output').textContent, max: input.max,
      refIndex: btn ? btn.getAttribute('data-ref-index') : null, atRef: btn ? btn.getAttribute('data-at-ref') : null,
      aria: btn ? btn.getAttribute('aria-label') : null, tick: !!tick, trackW: input.getBoundingClientRect().width,
      srcs: Array.from(card.querySelectorAll('.precalc-media img')).map((i) => i.getAttribute('src')) };
    if (btn && tick && input.type === 'range') {
      const rr = input.getBoundingClientRect(), t = tick.getBoundingClientRect(), b = btn.getBoundingClientRect();
      const tw = 18;
      o.frac = (t.left + t.width / 2 - rr.left - tw / 2) / (rr.width - tw);
      o.btnFrac = (b.left + b.width / 2 - rr.left - tw / 2) / (rr.width - tw);
      o.edge = btn.getAttribute('data-ref-edge');
      o.btnLeft = b.left - rr.left; o.btnRight = b.right - rr.right;
    }
    return o;
  });
  const notes = {};
  for (const d of document.querySelectorAll('.dup-note')) {
    const box = d.parentNode;
    notes[box.getAttribute('data-cell-out')] = {
      text: d.textContent, figures: box.querySelectorAll('figure').length,
      streams: Array.from(box.querySelectorAll('pre.stream')).map((p) => p.textContent.slice(0, 80)),
      outputs: box.querySelectorAll('.output, pre, figure, iframe').length };
  }
  return { figByCell, cards, notes };
})()"""

SEL = '.outputs.precalc[data-cell-out="%d"]'

CARD_STATE = r"""(() => {
  const card = document.querySelector('%s');
  const input = card.querySelector('input.precalc-range, select.precalc-select, input.precalc-check');
  return { value: input.value, label: card.querySelector('output').textContent,
           srcs: Array.from(card.querySelectorAll('.precalc-media img')).map((i) => i.getAttribute('src')),
           atRef: card.querySelector('.precalc-ref').getAttribute('data-at-ref') };
})()"""

MOVE = r"""(() => {
  const card = document.querySelector('%s');
  const ctl = card.querySelector('input.precalc-range, select.precalc-select, input.precalc-check');
  const k0 = parseInt(ctl.value, 10);
  const max = ctl.tagName === 'SELECT' ? ctl.options.length - 1 : parseInt(ctl.max, 10);
  let k = k0 + %d;
  if (k > max || k < 0) k = k0 - %d;
  ctl.value = String(k);
  ctl.dispatchEvent(new Event(ctl.tagName === 'SELECT' ? 'change' : 'input', { bubbles: true }));
  return k;
})()"""

HIT_TEST = r"""(() => {
  const card = document.querySelector('%s');
  const input = card.querySelector('input.precalc-range');
  const btn = card.querySelector('.precalc-ref');
  input.scrollIntoView({ block: 'center' });
  const rr = input.getBoundingClientRect(), br = btn.getBoundingClientRect();
  const tw = 18;
  const frac = parseInt(btn.getAttribute('data-ref-index'), 10) / parseInt(input.max, 10);
  const hit = (x, y) => { const el = document.elementFromPoint(x, y); return el ? el.tagName.toLowerCase() + '.' + el.className : null; };
  return { atThumb: hit(rr.left + tw / 2 + (rr.width - tw) * frac, rr.top + rr.height / 2),
           atLabel: hit(br.left + br.width / 2, br.top + br.height / 2),
           labelBelowTrack: br.top >= rr.bottom - 0.5, insideCard: br.left >= card.getBoundingClientRect().left
             && br.right <= card.getBoundingClientRect().right };
})()"""

REF_COLORS = r"""(() => {
  const tick = document.querySelector('%s .precalc-ref-tick'), btn = document.querySelector('%s .precalc-ref');
  const cs = getComputedStyle(document.documentElement);
  return { theme: document.documentElement.getAttribute('data-theme'),
           tick: getComputedStyle(tick).backgroundColor, tickH: tick.getBoundingClientRect().height,
           label: getComputedStyle(btn).color,
           tickIsAccent: getComputedStyle(tick).backgroundColor === getComputedStyle(btn).color
             || cs.getPropertyValue('--accent').trim() !== '' };
})()"""

LOADED = "(() => Array.from(document.querySelectorAll('.outputs.precalc img')).every((i) => i.complete))()"


def _enter(cdp):
    """Нажатие Enter на элементе в фокусе (клавиатурная активация кнопки)."""
    for kind in ("keyDown", "keyUp"):
        cdp.call("Input.dispatchKeyEvent", {"type": kind, "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13,
                                            **({"text": "\r"} if kind == "keyDown" else {})})


@pytest.mark.parametrize("slug", [TWIN_LESSON, INTERACT_NO_TWINS, SELECT_LESSON, CONTROL, PLAIN])
def test_env31_headless_reading_single_chart_reference_mark_and_reset(built_site, slug):
    """(а)–(д) в браузере: read.html#<slug> — у помеченных ячеек нет <figure> и есть пометка с направлением
    (печать на месте), у остальных ровно по <figure> на вывод image/png; метка «эталон» в положении k0 из n-1,
    не перекрывает ползунок; клик и Enter возвращают кадр по умолчанию (у <select> — метка рядом); 0 запросов
    к ядру; метка видна и окрашена палитрой в обеих темах."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    t26 = pytest.importorskip("test_ENV26")
    env_dir = built_site.out / "env"
    lesson = _lesson(env_dir, slug)
    expected = _expected_figures(lesson)
    twins = _twins_of(lesson)
    if slug == INTERACT_NO_TWINS:
        # l04: interact есть (3 карточки), дублей и .dup-note нет — контроль без «ниже»-направления.
        assert twins == {} and any((c.get("interact") or {}).get("status") == "ok" for c in lesson["cells"])
    with t26._static_server(env_dir) as origin, t26._headless() as cdp:
        cdp.call("Page.navigate", {"url": f"{origin}/read.html#{slug}"})
        assert t26._wait(cdp, "document.readyState === 'complete' && document.querySelectorAll('#app .cell').length > 0")
        t26._evaluate(cdp, t26.THEME_TO % "'light'")
        t26._settle(cdp, seconds=0.6)
        assert t26._wait(cdp, LOADED, 20), "кадры по умолчанию не загрузились"
        facts = t26._evaluate(cdp, PAGE_FACTS)

        # (а): помеченные ячейки — без figure, с пометкой нужного направления; остальной вывод на месте;
        # (д): у всех остальных ячеек ровно по одному <figure> на вывод image/png.
        assert set(facts["notes"]) == set(twins), (facts["notes"], twins)
        for i, note in facts["notes"].items():
            where = "выше" if twins[i][1] == "above" else "ниже"
            assert note["figures"] == 0 and f"в интерактиве {where}" in note["text"], note
            cell = lesson["cells"][int(i)]
            streams = sum(1 for o in cell["outputs"] if o.get("output_type") == "stream")
            tables = sum(1 for o in cell["outputs"] if "text/html" in (o.get("data") or {})
                         and o.get("output_type") in ("display_data", "execute_result"))
            # в выводах ячейки: печать и таблицы остались + сама пометка (она тоже .output), без figure
            assert note["outputs"] == streams + tables + 1 and len(note["streams"]) == streams, note
        assert {k: v for k, v in facts["figByCell"].items() if v} == expected, (facts["figByCell"], expected)

        # (б): метка у каждой карточки; data-ref-index == default_index; риска и подпись в положении k0/(n-1).
        cards = {int(c["cell"]): c for c in facts["cards"]}
        ok_cells = [c["i"] for c in lesson["cells"] if (c.get("interact") or {}).get("status") == "ok"]
        assert sorted(cards) == ok_cells, (sorted(cards), ok_cells)
        sel = None
        for i, c in cards.items():
            it = lesson["cells"][i]["interact"]
            k0, n = it["axis"]["default_index"], len(it["grid"])
            assert c["refIndex"] == str(k0) == c["value"] and c["atRef"] == "true", c
            assert c["aria"] == f"Вернуть эталон: {it['axis']['name']} = {it['grid'][k0]['label']}", c
            assert c["label"] == it["grid"][k0]["label"]
            if c["type"] == "range":
                assert c["tick"] and c["trackW"] > 150 and abs(c["frac"] - k0 / (n - 1)) < 0.01, c
                # Подпись стоит под риской по её центру; у края дорожки прижата к краю и не вылезает за дорожку.
                if c["edge"] == "none":
                    assert abs(c["btnFrac"] - c["frac"]) < 0.01, c
                else:
                    assert (c["edge"] == "start" and c["btnLeft"] >= -0.5 and c["btnFrac"] > c["frac"]) \
                        or (c["edge"] == "end" and c["btnRight"] <= 0.5 and c["btnFrac"] < c["frac"]), c
            else:
                assert not c["tick"], c   # у <select>/флажка дорожки нет — одна кнопка рядом
        if not cards:
            assert slug == PLAIN and not twins, "занятие без interact не должно менять чтение"
        else:
            sel = SEL % (TWIN_SOURCE if slug == TWIN_LESSON else next(iter(cards)))
            start = t26._evaluate(cdp, CARD_STATE % sel)
            if cards[int(re.search(r'"(\d+)"', sel).group(1))]["type"] == "range":
                hit = t26._evaluate(cdp, HIT_TEST % sel)
                assert hit["atThumb"] == "input.precalc-range", "метка перекрывает ползунок на эталоне"
                assert hit["atLabel"] == "button.precalc-ref" and hit["labelBelowTrack"] and hit["insideCard"], hit
            # (в): сдвиг → метка «не на эталоне», кадр другой; клик по метке → кадр по умолчанию; ещё сдвиг →
            # фокус на метке (Tab) и Enter → кадр по умолчанию.
            assert t26._evaluate(cdp, MOVE % (sel, 3, 3)) != int(start["value"])
            moved = t26._evaluate(cdp, CARD_STATE % sel)
            assert moved["atRef"] == "false" and (moved["srcs"] != start["srcs"] or moved["label"] != start["label"]), moved
            t26._evaluate(cdp, "document.querySelector('%s .precalc-ref').click()" % sel)
            t26._settle(cdp, seconds=0.4)
            assert t26._evaluate(cdp, CARD_STATE % sel) == start, "клик по метке не вернул кадр по умолчанию"
            t26._evaluate(cdp, MOVE % (sel, 2, 2))
            assert t26._evaluate(cdp, CARD_STATE % sel)["atRef"] == "false"
            assert t26._evaluate(cdp, "(() => { document.querySelector('%s .precalc-ref').focus(); return document.activeElement.className; })()" % sel) \
                == "precalc-ref"
            _enter(cdp)
            t26._settle(cdp, seconds=0.4)
            assert t26._evaluate(cdp, CARD_STATE % sel) == start, "Enter на метке не вернул кадр по умолчанию"
            # Метка в обеих темах окрашена палитрой (не прозрачна, риска видна); тема сменилась.
            light = t26._evaluate(cdp, REF_COLORS % (sel, sel))
            t26._evaluate(cdp, t26.THEME_TO % "'dark'")
            t26._settle(cdp, seconds=0.8)
            assert t26._wait(cdp, LOADED, 20)
            dark = t26._evaluate(cdp, REF_COLORS % (sel, sel))
            assert light["theme"] == "light" and dark["theme"] == "dark"
            for colors in (light, dark):
                assert colors["tick"] not in ("transparent", "rgba(0, 0, 0, 0)") and colors["tickH"] >= 8, colors
                assert colors["label"] not in ("transparent", "rgba(0, 0, 0, 0)"), colors
            assert (light["label"], light["tick"]) != (dark["label"], dark["tick"]), "метка не следует теме"
        # Дубль остаётся скрытым и после движений и смены темы.
        for cell_i in twins:
            assert t26._evaluate(cdp, "document.querySelector('[data-cell-out=\"%d\"]').querySelectorAll('figure').length" % int(cell_i)) == 0
        # (г): ни одного запроса к ядру; исключений и неудачных запросов в странице нет.
        urls = cdp.urls()
        assert t26.kernel_requests(urls, origin) == [], t26.kernel_requests(urls, origin)
        assert cdp.exceptions() == [] and [f for f in cdp.http_failures() if not f[1].endswith("/favicon.ico")] == []
