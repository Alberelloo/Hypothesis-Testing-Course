"""Тесты ENV-57c: пустые выводы не попадают в чтение — ни в данные, ни в DOM.

Правило (specs/ENV-57.md §2.4): вывод пуст, если после чистки ENV-33 `stream.text.strip() == ''`; у
`display_data`/`execute_result` `data` пуста или каждое её значение (строка или список строк nbformat)
пробельное; у `error` пусты `ename`, `evalue`, `traceback`. Источник правды — сборка: `env/build.py::
_clean_streams` отбрасывает пробельный поток (перевод строки после tqdm), `_drop_empty_outputs` убирает
пустые выводы любого типа после чистки. Защита рендера (живые выводы ведущего, старые бандлы):
`renderOutputs`/`renderRich` не создают `pre`/`iframe` с пустым телом — у них есть рамка.

Инварианты:
  ENV-177   test_env177_no_empty_outputs_in_data      — в 24 data/*.json 0 пустых выводов; предусловие: в ноутбуках
            после прежней чистки (tqdm + шум, без отбраковки пробельных) остаётся ≥ 1 пустой поток, и все они
            в данных отсутствуют; данные == clean_outputs(ноутбука) (ENV-01 B на корпусе); ячейки с такими
            потоками опознаются по данным (пробельный stream в ячейке со строкой tqdm), а не по индексам —
            сдвиг нумерации занятия (ENV-58c: новая ячейка в л10) тест не роняет;
            test_env177_build_drops_empty_outputs      — unit чистки и сборки данных на синтетике;
            test_env177_detector_is_red                — подсадка `stream '\\n'`, пустой display_data и пустой error
            в копию данных (ячейка — по факту, первая с пустым после прежней чистки) → детектор находит
            ровно их, непустые не находит;
            test_env177_render_skips_empty_stream_js   — статически: в ветках stream/error/text рендера пропуск
            пустого текста стоит до создания `pre`/`iframe`.
  ENV-177.1 test_env177_no_empty_output_dom            — headless Chrome: emptyOutputBlocks(document) == 0 на 24
            занятиях × 2 темы; подсадка пустого `pre` в страницу → детектор красный (без браузера — skip).

Детектор данных `empty_outputs(outputs)` — то же правило, что `env/build.py::_output_empty`, написано здесь
независимо (не импортирует build.py). Ноутбук — json.loads, env/build.py — importlib, браузер — стенд test_ENV26.
"""
import copy
import importlib.util
import json
import re
from types import SimpleNamespace

import pytest

from exec_helpers import ROOT

SLUGS = [f"l{n:02d}" for n in range(1, 18)] + [f"p{n}" for n in range(1, 8)]


def _load_env_build():
    spec = importlib.util.spec_from_file_location("env_build", str(ROOT / "env" / "build.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


env = _load_env_build()


# ---------------------------------------------------------------- детектор данных (правило 2.4)

def _blank(v):
    if isinstance(v, str):
        return v.strip() == ""
    if isinstance(v, list):
        return all(_blank(x) for x in v)
    return False  # не-текст (json виджета, base64 картинки) — содержательный


def output_empty(o):
    kind = o.get("output_type")
    if kind == "stream":
        return _blank(o.get("text", ""))
    if kind in ("display_data", "execute_result"):
        data = o.get("data")
        return not data or all(_blank(v) for v in data.values())
    if kind == "error":
        return not (o.get("ename") or o.get("evalue") or o.get("traceback"))
    return False


def empty_outputs(outputs):
    """Индексы пустых выводов по правилу 2.4."""
    return [k for k, o in enumerate(outputs or []) if isinstance(o, dict) and output_empty(o)]


def _legacy_clean(outputs):
    """Прежняя чистка (ENV-06 + ENV-33 дословно): пустой поток отбрасывался только при `cleaned == ''`."""
    result = []
    for o in outputs:
        if not isinstance(o, dict) or o.get("output_type") != "stream":
            result.append(o)
            continue
        text = o.get("text", "")
        text = "".join(text) if isinstance(text, list) else text
        kept = [s for s in re.split(r"[\r\n]", text)
                if not env.PROGRESS_LINE.match(s) and env.noise_line(s) is None]
        cleaned = "\n".join(kept)
        if cleaned == "":
            continue
        result.append(dict(o, text=cleaned))
    return result


def _notebook(lesson):
    return json.loads((ROOT / lesson["folder"] / lesson["notebook"]["name"]).read_text(encoding="utf-8"))


def _manifest(built_site):
    return json.loads((built_site.out / "env" / "manifest.json").read_text(encoding="utf-8"))["lessons"]


def _data(built_site, lesson):
    return json.loads((built_site.out / "env" / lesson["data"]["path"]).read_text(encoding="utf-8"))


def _text(v):
    """Строка или список строк nbformat → строка."""
    return "".join(v) if isinstance(v, list) else (v if isinstance(v, str) else str(v))


def _has_progress_line(outputs):
    """ENV-06: в сырых stream-выводах ячейки есть строка прогресса tqdm (`PROGRESS_LINE`, любой `name`)."""
    return any(env.PROGRESS_LINE.match(s)
               for o in outputs or [] if isinstance(o, dict) and o.get("output_type") == "stream"
               for s in re.split(r"[\r\n]", _text(o.get("text", ""))))


def _scan_corpus(built_site):
    """Проход по всем ячейкам чтения 24 занятий (кроме notes/skip): `empty_in_data` — пустые выводы в данных
    (slug, i, k); `legacy_empty` — (slug, i, k) выводов, пустых после прежней чистки (предмет задачи), для этих
    ячеек `raw[(slug, i)]` — сырые выводы ноутбука; `mismatches` — ячейки, где данные != `clean_outputs`."""
    scan = SimpleNamespace(lessons=0, empty_in_data=[], legacy_empty=[], mismatches=[], raw={})
    for l in _manifest(built_site):
        if l["slug"] not in SLUGS:
            continue
        scan.lessons += 1
        nb = _notebook(l)
        data = _data(built_site, l)
        for c in data["cells"]:
            if c["role"] in ("notes", "skip"):
                continue
            raw = nb["cells"][c["i"]].get("outputs", [])
            scan.empty_in_data += [(l["slug"], c["i"], k) for k in empty_outputs(c.get("outputs"))]
            # что прежняя чистка оставила бы пустым (предмет задачи) и тождество ENV-01 B
            legacy = _legacy_clean(raw)
            ks = empty_outputs(legacy)
            scan.legacy_empty += [(l["slug"], c["i"], k) for k in ks]
            if ks:
                scan.raw[(l["slug"], c["i"])] = raw
            if c.get("outputs") != env.clean_outputs(raw):
                scan.mismatches.append((l["slug"], c["i"]))
    return scan


@pytest.fixture(scope="module")
def corpus_scan(built_site):
    return _scan_corpus(built_site)


def _stream(text, name="stderr"):
    return {"output_type": "stream", "name": name, "text": text.splitlines(True)}


def _code(src, outputs=()):
    return {"cell_type": "code", "source": src.splitlines(True) or [src], "metadata": {}, "id": "c",
            "outputs": list(outputs)}


def _md(src):
    return {"cell_type": "markdown", "source": src.splitlines(True) or [src], "metadata": {}, "id": "x"}


# ---------------------------------------------------------------- ENV-177: данные чтения

def test_env177_no_empty_outputs_in_data(corpus_scan):
    scan = corpus_scan
    assert scan.lessons == 24
    assert scan.empty_in_data == [], scan.empty_in_data
    assert scan.mismatches == [], scan.mismatches
    # Предусловие смысла: в ноутбуках есть пробельные потоки, которые прежняя чистка пропускала в данные,
    # и все они в данных отсутствуют (первый ассерт). Ячейки не закрепляются за индексами: сдвиг нумерации
    # занятия (ENV-58c добавил ячейку в л10 — было 60/63, стало 61/64) смысл не меняет, предмет опознаётся
    # по данным корпуса: пустой после прежней чистки — пробельный stream в ячейке со строкой прогресса tqdm
    # (перевод строки, который tqdm печатает после своей строки). Пропали такие потоки — тест потерял предмет,
    # пересмотреть.
    assert scan.legacy_empty, "в ноутбуках больше нет пустых после чистки потоков — тест потерял предмет"
    for slug, i, k in scan.legacy_empty:
        raw = scan.raw[(slug, i)]
        o = _legacy_clean(raw)[k]
        assert o["output_type"] == "stream" and _text(o["text"]).strip() == "", (slug, i, k, o)
        assert _has_progress_line(raw), (slug, i, k, "предмет ENV-57c — перевод строки после tqdm; в ячейке "
                                                           "нет строки прогресса — другой источник, пересмотреть")


def test_env177_build_drops_empty_outputs():
    lesson_src = [
        _md("# A"),
        _code("import x", [_stream("71it [00:01, 1.00s/it]\n"), _stream("\n")]),          # tqdm + его перевод строки
        _code("print(1)", [_stream("\n", "stdout"), _stream(" \t\n"), {"output_type": "display_data", "data": {}},
                          {"output_type": "display_data", "data": {"text/plain": ["\n", "  "]}},
                          {"output_type": "execute_result", "data": {"text/plain": "42"}},
                          {"output_type": "display_data", "data": {"text/plain": ["\n"], "image/png": "AAA"}},
                          {"output_type": "error", "ename": "", "evalue": "", "traceback": []},
                          {"output_type": "error", "ename": "ValueError", "evalue": "boom", "traceback": ["x"]},
                          _stream("окей\n", "stdout")]),
        _code("import pymc", [_stream("WARNING (pytensor.configdefaults): g++ not detected!\n"), _stream("\n")]),
    ]
    snapshot = copy.deepcopy(lesson_src)
    cells = env.build_lesson_data({"cells": lesson_src}, SimpleNamespace(id="9.99", slug="x99"))["cells"]
    assert cells[1]["outputs"] == [] and "outputs_filtered" not in cells[1]
    kinds = [o["output_type"] for o in cells[2]["outputs"]]
    assert kinds == ["execute_result", "display_data", "error", "stream"]  # json виджета/картинка и ошибка целы
    assert cells[2]["outputs"][2]["ename"] == "ValueError" and cells[2]["outputs"][3]["text"] == "окей\n"
    assert cells[3]["outputs"] == [] and cells[3]["outputs_filtered"] == ["warnings"]  # пометка ENV-33 — только о шуме
    assert lesson_src == snapshot  # вход не мутирован
    # чистка потока: пробельный отбрасывается, непустой текст не обрезается
    cleaned, kinds = env._clean_streams([_stream("\n"), _stream(" \t"), _stream("a\n\n"), _stream("\nb\n")])
    assert [o["text"] for o in cleaned] == ["a\n\n", "\nb\n"] and kinds == []
    assert env._drop_empty_outputs([{"output_type": "stream", "text": "\n"}, "не словарь", None]) == ["не словарь", None]


def test_env177_detector_is_red(built_site, corpus_scan):
    # ячейка — по факту, не по индексу: первая, чей реальный вывод прежняя чистка оставила пустым
    # (сдвиг нумерации занятия — ENV-58c — тест не затрагивает)
    assert corpus_scan.legacy_empty, "в корпусе нет пустого после прежней чистки потока — тест потерял предмет"
    slug, i, k = corpus_scan.legacy_empty[0]
    l = next(x for x in _manifest(built_site) if x["slug"] == slug)
    data = _data(built_site, l)
    cell = copy.deepcopy(next(c for c in data["cells"] if c["i"] == i))
    assert empty_outputs(cell["outputs"]) == []  # чисто
    planted = [
        {"output_type": "stream", "name": "stderr", "text": "\n"},
        {"output_type": "display_data", "data": {"text/plain": ["\n"]}},
        {"output_type": "error", "ename": "", "evalue": "", "traceback": []},
        {"output_type": "stream", "name": "stdout", "text": "не пусто\n"},  # контроль: не находится
        {"output_type": "display_data", "data": {"image/png": "AAA", "text/plain": ["\n"]}},  # не-текст — содержательный
    ]
    cell["outputs"] = planted
    assert empty_outputs(cell["outputs"]) == [0, 1, 2]
    # детектор находит и то, что прежняя чистка пропускала в данные: реальный вывод этой же ячейки из ноутбука
    legacy = _legacy_clean(corpus_scan.raw[(slug, i)])
    assert empty_outputs(legacy) == [k] and _text(legacy[k]["text"]).strip() == "", legacy


def test_env177_render_skips_empty_stream_js():
    """Защита рендера — структурно (без браузера): в каждой ветке вывода пропуск пустого текста до создания элемента."""
    r = (ROOT / "env" / "js" / "render.js").read_text(encoding="utf-8")
    body = r[r.index("export function renderOutputs(el, outputs, opts)"):r.index("function dupNote(where)")]
    stream = body[body.index("if (type === 'stream') {"):body.index("if (type === 'error') {")]
    assert stream.index("isBlank(text)") < stream.index("document.createElement('pre')") and "i = j; continue;" in stream
    error = body[body.index("if (type === 'error') {"):body.index("if (type === 'execute_result'")]
    assert error.index("isBlank(body)") < error.index("document.createElement('pre')")
    rich = r[r.index("function renderRich(el, data, suppressText, opts)"):r.index("export function renderOutputs")]
    for mime in ("text/html", "text/plain"):  # пропуск пустого — до createElement('pre')/renderHtml своей ветки
        branch = rich[rich.index("mime === '" + mime + "'"):]
        head = branch[:branch.index("createElement('pre')") if "createElement('pre')" in branch[:400]
                      else branch.index("renderHtml(el, data[mime])")]
        assert "isBlank(data[mime])) return;" in head, mime
    assert "function isBlank(value) {" in r and ".trim() === ''" in r


# ---------------------------------------------------------------- ENV-177.1: DOM чтения

EMPTY_OUTPUT_BLOCKS_JS = r"""(() => {
  const sel = '.outputs, .outputs > *, figure, iframe.html-output, .widget-card';
  const rich = 'img, svg, canvas, iframe, video, .katex';
  const hits = [];
  let unloaded = 0;  // iframe вывода без готового документа — детектор по нему слеп, проверяется отдельно
  for (const el of Array.from(document.querySelectorAll(sel))) {
    const r = el.getBoundingClientRect();
    if (!(r.height > 0)) continue;
    let text;
    if (el.tagName === 'IFRAME') {
      const doc = el.contentDocument;
      if (!(doc && doc.readyState === 'complete' && doc.body)) { unloaded += 1; continue; }
      if (doc.querySelector(rich)) continue;
      text = doc.body.textContent;
    } else {
      if (el.querySelector(rich)) continue;
      text = el.textContent;
    }
    if (text.trim() !== '') continue;
    const out = el.closest('[data-cell-out]');
    hits.push({tag: el.tagName, cls: String(el.className), cell: out ? out.getAttribute('data-cell-out') : null,
               h: Math.round(r.height * 10) / 10});
  }
  return {hits, unloaded};
})()"""

IFRAMES_READY_JS = ("Array.from(document.querySelectorAll('iframe.html-output')).every("
                    "(f) => f.contentDocument && f.contentDocument.readyState === 'complete' && f.contentDocument.body)")

PLANT_EMPTY_PRE_JS = r"""(() => {
  const pre = document.createElement('pre');
  pre.className = 'stream stderr';
  pre.id = '__env57c_planted';
  pre.textContent = '\n';
  document.querySelector('#app .outputs').appendChild(pre);
  const r = pre.getBoundingClientRect();
  return Math.round(r.height * 10) / 10;
})()"""

UNPLANT_JS = ("(() => { const p = document.getElementById('__env57c_planted'); const had = !!p; if (p) p.remove();"
              " return had; })()")


@pytest.fixture(scope="module")
def browser():
    t26 = pytest.importorskip("test_ENV26")
    with t26._headless() as cdp:
        yield cdp


def _open(t26, cdp, origin, slug, theme):
    cdp.call("Emulation.setDeviceMetricsOverride",
             {"width": 1400, "height": 900, "deviceScaleFactor": 1, "mobile": False})
    # distinct query per lesson: смена только #hash не перезагружает страницу, а read.js читает slug один раз;
    # данные именно этого занятия получены в текущем документе — иначе ждём
    cdp.call("Page.navigate", {"url": f"{origin}/read.html?theme={theme}&env57c={slug}#{slug}"})
    assert t26._wait(cdp, "document.readyState === 'complete' && document.querySelectorAll('#app .cell').length > 0"
                          " && !!document.querySelector('#app .read-progress')"
                          f" && performance.getEntriesByType('resource').some((e) => e.name.endsWith('/data/{slug}.json'))"
                          ), f"чтение {slug} не отрисовалось"
    t26._settle(cdp, seconds=0.3)
    assert t26._wait(cdp, IFRAMES_READY_JS, 30), f"iframe вывода {slug} не загрузился"


def _hits(t26, cdp):
    res = t26._evaluate(cdp, EMPTY_OUTPUT_BLOCKS_JS)
    assert res["unloaded"] == 0, res  # детектор не слеп ни по одному iframe
    return res["hits"]


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_env177_no_empty_output_dom(browser, built_site, theme):
    """24 занятия × тема: пустых блоков вывода 0; подсадка пустого `pre` с рамкой в l10 → детектор находит ровно его."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    env_dir = built_site.out / "env"
    assert (env_dir / "js" / "render.js").read_bytes() == (ROOT / "env" / "js" / "render.js").read_bytes()
    t26 = pytest.importorskip("test_ENV26")
    bad = {}
    pres = 0
    with t26._static_server(env_dir) as origin:
        for slug in SLUGS:
            _open(t26, browser, origin, slug, theme)
            hits = _hits(t26, browser)
            pres += t26._evaluate(browser, "document.querySelectorAll('.outputs pre').length")
            if hits:
                bad[(slug, theme)] = hits[:5]
        # отрицательный контроль детектора: пустой pre.stream.stderr с рамкой — как было на сайте до ENV-57c
        _open(t26, browser, origin, "l10", theme)
        h = t26._evaluate(browser, PLANT_EMPTY_PRE_JS)
        assert h > 0, "подсажденный пустой pre без рамки — детектор не проверяет то, что нужно"
        hits = _hits(t26, browser)
        assert [x["cls"] for x in hits if x["cls"] == "stream stderr"] == ["stream stderr"], hits
        assert t26._evaluate(browser, UNPLANT_JS) is True
        assert _hits(t26, browser) == []
    assert bad == {}, bad
    assert pres > 0  # в корпусе есть текстовые выводы — было что проверять
