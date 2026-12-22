"""Тесты ENV-06a (M1a-fix-2): группы кода, оглавление, прогресс-бары, подсветка,
таблицы/вывод, решения, тема графиков, reveal. Спека specs/ENV-06.md.

Только stdlib + pytest + фикстура built_site; браузер и Node не запускаются.
env/build.py загружается importlib из ROOT/env/build.py; ноутбук — json.loads.
"""
import importlib.util
import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from exec_helpers import ROOT, build_site


def _load_env_build():
    spec = importlib.util.spec_from_file_location("env_build", str(ROOT / "env" / "build.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


env = _load_env_build()


def _env_dir(site):
    return site.out / "env"


def _all_lessons(site):
    return json.loads((_env_dir(site) / "manifest.json").read_text(encoding="utf-8"))["lessons"]


def _nb(lesson):
    return json.loads((ROOT / lesson["folder"] / lesson["notebook"]["name"]).read_text(encoding="utf-8"))


def _sha256(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def _src(*parts):
    return (ROOT.joinpath(*parts)).read_text(encoding="utf-8")


def _md(src, **meta):
    return {"cell_type": "markdown", "source": src.splitlines(True) or [src], "metadata": meta, "id": "x"}


def _code(src, **meta):
    cell = {"cell_type": "code", "source": src.splitlines(True) or [src], "metadata": meta, "id": "c"}
    cell.setdefault("outputs", [])
    return cell


# ---------------------------------------------------------------- ENV-16 (группы)

def test_ENV16_groups_consistent(built_site):
    env_dir = _env_dir(built_site)
    manifest = json.loads((env_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["schema_version"] == 2
    total_groups = 0
    total_cells = 0
    for l in _all_lessons(built_site):
        data = json.loads((env_dir / l["data"]["path"]).read_text(encoding="utf-8"))
        assert data["schema_version"] == 2, l["id"]
        assert data["groups"] == l["groups"], l["id"]
        group_cells = {g["id"]: g["cells"] for g in data["groups"]}
        seen = set()
        for g in data["groups"]:
            assert len(g["cells"]) >= 2, (l["id"], g["id"])
            assert g["id"].startswith("g"), (l["id"], g["id"])
            assert g["kind"] in ("imports", "functions", "plotting", "code"), (l["id"], g["id"])
            slide = data["cells"][g["cells"][0]]["slide"]
            for k, idx in enumerate(g["cells"]):
                c = data["cells"][idx]
                assert c["type"] == "code", (l["id"], idx)
                assert c["role"] == "content", (l["id"], idx)
                assert c["code"] == "show", (l["id"], idx)
                assert c["solution"] is False, (l["id"], idx)
                assert c["group"] == g["id"], (l["id"], idx)
                assert c["slide"] == slide, (l["id"], idx)
                if k > 0:
                    assert g["cells"][k] == g["cells"][k - 1] + 1, (l["id"], g["id"])
                assert idx not in seen, (l["id"], idx)
                seen.add(idx)
        for c in data["cells"]:
            if c["type"] == "code":
                assert c["group"] is None or c["group"] in group_cells, (l["id"], c["i"])
                if c["group"] is not None:
                    assert c["i"] in group_cells[c["group"]], (l["id"], c["i"])
        total_groups += len(data["groups"])
        total_cells += sum(len(g["cells"]) for g in data["groups"])
    # История: 54/120 → 55/122 (ENV-09b-fix2: П5 cell-027 разбит на task `cell-027` + check `cell-027b`,
    # группа g2=[27, 28]); → 56/124 (ENV-37d: в П1 добавлена сверка истины с ключом data/truth.csv,
    # группа g=[46, 47]; на 3a83f0b (до ENV-57c) — те же 56 групп и 124 ячейки).
    # VIS-08a: снятие статичного дубля л02 #41 убрало группу [40, 41] (−1 группа, −2 ячейки);
    # снятия л04 (#14 wpgH-4J28ndK, #35, #73 TUvTnG90daBO) группу [64, 65] не задели;
    # VIS-09c/09f/135/136 состав групп не меняли → 55 групп и 122 ячейки.
    # Проверено по данным сборки: по корпусу 55 групп и 122 ячейки в группах.
    # VIS-25: в l02 две соседние code-схемы (fig-pyramid, fig-randomization) дали группу [11, 12] → 56/124.
    # VIS-26 (пакет 1): две новые code-схемы l01 стоят вплотную после code-ячеек — группы
    # g1 [65, 66] = [d2IvLSrQkmOM, vis26-01-fig-ci] и g2 [77, 78] = [JTHQL7SAxONi, vis26-01-fig-tboot]
    # (+2 группы, +4 ячейки) → 57 групп / 126 ячеек.
    # VIS-30: схемы fig-pyramid/fig-randomization 02 и 2 code-схемы 01 (vis26-01-fig-ci/tboot) стали slides-only
    # (role skip) и ушли из чтения — группы [11,12] (02) и g1/g2 (01) исчезли, бывшая g2 02 сдвинулась на +17
    # клонов → g1 [131,132,133]. Групп 54 / ячеек 120 (57−3 / 126−6).
    assert total_groups == 54
    assert total_cells == 120


def test_ENV16_groups_synthetic():
    lesson = SimpleNamespace(id="9.99", slug="x99")

    nb = {"cells": [_code("a = 1"), _code("b = 2"), _code("c = 3")]}
    data = env.build_lesson_data(nb, lesson)
    assert len(data["groups"]) == 1
    assert data["groups"][0]["cells"] == [0, 1, 2]
    assert [c["group"] for c in data["cells"]] == ["g1", "g1", "g1"]

    # markdown / solution / hide-input / fragment / slide между ячейками:
    # markdown-не-заголовок, solution и hide-input разрывают группу (групп нет).
    nb = {"cells": [_code("a = 1"), _md("текст"), _code("c = 3")]}
    assert env.build_lesson_data(nb, lesson)["groups"] == []

    nb = {"cells": [_code("a = 1"), _code("b = 2", tags=["solution"]), _code("c = 3")]}
    assert env.build_lesson_data(nb, lesson)["groups"] == []

    nb = {"cells": [_code("a = 1"), _code("b = 2", tags=["hide-input"]), _code("c = 3")]}
    assert env.build_lesson_data(nb, lesson)["groups"] == []

    # VIS-09c/VIS-83: чтение игнорирует metadata.slideshow — fragment и slide не режут ни слайд, ни группу.
    nb = {"cells": [_code("a = 1"), _code("b = 2", slideshow={"slide_type": "fragment"}), _code("c = 3")]}
    data = env.build_lesson_data(nb, lesson)
    assert len(data["groups"]) == 1
    assert data["groups"][0]["cells"] == [0, 1, 2]

    nb = {"cells": [_code("a = 1"), _code("b = 2", slideshow={"slide_type": "slide"}), _code("c = 3")]}
    data = env.build_lesson_data(nb, lesson)
    assert len(data["groups"]) == 1
    assert data["groups"][0]["cells"] == [0, 1, 2]

    # VIS-15: граница слайда auto-чтения — ATX-заголовок markdown; группа через слайд не идёт.
    nb = {"cells": [_code("a = 1"), _md("## Заголовок"), _code("c = 3")]}
    data = env.build_lesson_data(nb, lesson)
    assert data["groups"] == []
    assert data["cells"][0]["slide"] != data["cells"][2]["slide"]

    # неверная lecture.group → BuildError.
    with pytest.raises(env.BuildError):
        env.build_lesson_data({"cells": [_code("a = 1", lecture={"group": "bogus"}), _code("b = 2")]}, lesson)


# ---------------------------------------------------------------- ENV-18 (оглавление)

def _toc_depth_rule(js):
    """Правило уровней оглавления чтения (ENV-40): глубина пунктов — relativeDepths(...) от уровней заголовков
    (стек предков: пока верх стека не ниже уровня — pop; глубина = длина стека, поэтому пропущенный уровень
    даёт шаг на один), показ — min(глубина, TOC_MAX_DEPTH). → (выполнено, что не сошлось)."""
    fn = re.search(r"function relativeDepths\(levels\)\s*\{(.*?)\n\}", js, re.S)
    checks = {
        "стек предков закрывается при возврате уровня":
            bool(fn) and "while (stack.length && stack[stack.length - 1] >= level) stack.pop();" in fn.group(1),
        "глубина = число открытых предков":
            bool(fn) and "out.push(stack.length);" in fn.group(1) and "stack.push(level);" in fn.group(1),
        "buildToc считает глубину по структуре":
            "const depths = relativeDepths(entries.map((e) => e.level));" in js,
        "предел показа — три уровня": "const TOC_MAX_DEPTH = 2;" in js,
        "пункт глубже предела стоит на уровне 2":
            "a.className = 'toc-l' + Math.min(depth, TOC_MAX_DEPTH);" in js,
    }
    return all(checks.values()), [k for k, ok in checks.items() if not ok]


def test_ENV18_toc_levels():
    css = _src("env", "css", "app.css")
    pads = []
    sizes = []
    for i in range(4):
        m = re.search(r"\.toc-l%d\s*\{([^}]*)\}" % i, css)
        assert m, f"нет .toc-l{i}"
        body = m.group(1)
        pm = re.search(r"padding-left:\s*([0-9.]+)rem", body)
        sm = re.search(r"font-size:\s*([0-9.]+)em", body)
        assert pm and sm, f".toc-l{i}"
        pads.append(float(pm.group(1)))
        sizes.append(float(sm.group(1)))
    assert pads == sorted(pads) and len(set(pads)) == 4
    assert sizes == sorted(sizes, reverse=True) and len(set(sizes)) == 4

    m = re.search(r"\.toc-sidebar\s*\{([^}]*)\}", css)
    assert m and "padding: 3.6rem" in m.group(1), "нет padding-top 3.6rem"
    assert "@media (max-width: 60rem)" in css

    pjs = _src("env", "js", "presenter.js")
    rjs = _src("env", "js", "read.js")
    for js in (pjs, rjs):
        assert "toc-l" in js, js
        assert "aria-current" in js, js
    assert "Math.min(h.level, 4) - 1" in pjs
    # ENV-40 (литерал формулы min(h.level, 4) - 1) заменён по решению ведущего, 2026-12-12): в чтении глубина
    # пункта считается относительно структуры занятия, показ — не глубже третьего уровня. Инвариант тот же
    # («в чтении есть оглавление с уровнями и ограничением глубины»), проверяется новое правило.
    rule, why = _toc_depth_rule(rjs)
    assert rule, why
    # детекторы: старая формула (абсолютный уровень заголовка) или снятый предел глубины — красный
    old_formula = rjs.replace("relativeDepths(entries.map((e) => e.level))",
                              "entries.map((e) => Math.min(e.level, 4) - 1)")
    assert old_formula != rjs and "Math.min(e.level, 4) - 1" in old_formula and not _toc_depth_rule(old_formula)[0]
    no_cap = rjs.replace("Math.min(depth, TOC_MAX_DEPTH)", "depth")
    assert no_cap != rjs and not _toc_depth_rule(no_cap)[0]


# ---------------------------------------------------------------- ENV-19 (прогресс-бары)

def test_ENV19_no_progress_lines(built_site):
    env_dir = _env_dir(built_site)
    for l in _all_lessons(built_site):
        data = json.loads((env_dir / l["data"]["path"]).read_text(encoding="utf-8"))
        for c in data["cells"]:
            for o in c.get("outputs", []):
                if o.get("output_type") == "stream":
                    text = o.get("text", "")
                    assert "\r" not in text, (l["id"], c["i"])
                    for seg in re.split(r"[\r\n]", text):
                        assert not env.PROGRESS_LINE.match(seg), (l["id"], c["i"])


def test_ENV19_clean_outputs_synthetic():
    outputs = [
        {"output_type": "stream", "name": "stdout", "text": "hello\r71it [00:01, 1.00s/it]\nworld\n"},
        {"output_type": "stream", "name": "stderr", "text": "71it [00:01, 1.00s/it]\n"},
        {"output_type": "stream", "name": "stdout", "text": "keep me\n"},
        {"output_type": "display_data", "data": {"text/plain": "x"}},
    ]
    cleaned = env.clean_outputs(outputs)
    texts = [o.get("text") for o in cleaned if o.get("output_type") == "stream"]
    assert texts == ["hello\nworld\n", "keep me\n"]
    assert cleaned[-1]["output_type"] == "display_data"


def _stream_text(o):
    text = o.get("text", "")
    return "".join(text) if isinstance(text, list) else text


def _stream_origin(o):
    """Происхождение stream-вывода по его непустым строкам — без вызова чистки.

    `tqdm` — каждая непустая строка совпадает с PROGRESS_LINE (ENV-06); `warnings` — каждая совпадает
    с шаблоном NOISE_LINE или является строкой исходника непосредственно за ним (ENV-33); `meaningful` —
    есть строка вне шаблонов; `mixed` — tqdm и warnings в одном потоке; `empty` — непустых строк нет.
    """
    kinds = set()
    after_warning = False
    for s in re.split(r"[\r\n]", _stream_text(o)):
        if after_warning and env.WARNING_SOURCE_LINE.match(s):
            kinds.add("warnings")
            after_warning = False
            continue
        after_warning = False
        if not s.strip():
            continue
        if env.PROGRESS_LINE.match(s):
            kinds.add("tqdm")
            continue
        pattern = env.noise_line(s)
        if pattern is None:
            kinds.add("meaningful")
        else:
            kinds.add("warnings")
            after_warning = pattern.source_line
    if not kinds:
        return "empty"
    if "meaningful" in kinds:
        return "meaningful"
    return next(iter(kinds)) if len(kinds) == 1 else "mixed"


def test_vis204_desc_prefixed_progress_cleaned_and_classified():
    """VIS-29/VIS-204: tqdm с префиксом `desc` — тоже прогресс-бар. `_stream_origin` (видит
    `env.PROGRESS_LINE`) классифицирует desc-префиксный поток как `tqdm`; `env.clean_outputs`
    снимает его и сохраняет смысловые строки; голые бары ловятся по-прежнему. Синтетика: в корпусе
    tqdm нет (VIS-27), детектор проверяется здесь и в test_VIS29."""
    desc = [
        "Симуляции t-теста:  38%|███▊      | 188/500 [00:01<00:02, 61.2it/s]",
        "Симуляции U-теста: 100%|██████████| 1000/1000 [00:10<00:00, 99.9it/s]",
        "Симуляции бутстрепа: 3%|▎         | 15/500 [00:00<00:11, 42.1it/s]",
        "A/A и A/B симуляции: 100%|██████████| 500/500 [00:05<00:00, 95.00it/s]",
        "Epoch 1: 5%|#         | 5/100 [00:00<00:02, 2.00s/it]",
        "Симуляции: 500it [00:01, 61.2it/s]",
        "Симуляции: 10/20 [00:01<00:02, 5.00it/s]",
    ]
    # защита от «зелёного впустую»: синтетика — однострочные desc-префиксные бары, а не голые
    assert all("\r" not in s and "\n" not in s for s in desc)
    assert all(":" in s.split("%|")[0].rsplit("[", 1)[0] for s in desc)
    for s in desc:
        stream = {"output_type": "stream", "name": "stderr", "text": s + "\n"}
        assert env.PROGRESS_LINE.match(s), s
        assert _stream_origin(stream) == "tqdm", (s, _stream_origin(stream))
    bare = [" 38%|███▊      | 188/500 [00:01<00:02, 61.2it/s]", "71it [00:01, 1.00s/it]",
            "10/20 [00:01<00:02, 5.00it/s]"]
    for s in bare:
        assert _stream_origin({"output_type": "stream", "name": "stderr", "text": s + "\n"}) == "tqdm", s
    outputs = [
        {"output_type": "stream", "name": "stderr", "text": "\n".join(desc) + "\n"},
        {"output_type": "stream", "name": "stderr", "text": "\n".join(bare) + "\n"},
        {"output_type": "stream", "name": "stdout", "text": "итог: 0.05\n" + desc[0] + "\n"},
        {"output_type": "display_data", "data": {"text/plain": "x"}},
    ]
    cleaned = env.clean_outputs(outputs)
    texts = [o.get("text") for o in cleaned if o.get("output_type") == "stream"]
    assert texts == ["итог: 0.05\n"], texts
    assert cleaned[-1]["output_type"] == "display_data"
    # содержательные строки не классифицируются как tqdm
    for s in ("Симуляции t-теста завершены: 500/500 наблюдений", "скорость 61.2it/s", "500it прошло"):
        assert _stream_origin({"output_type": "stream", "name": "stdout", "text": s + "\n"}) == "meaningful", s


def _is_projection(dst, src):
    """`dst` — тот же поток, что `src` (то же имя), возможно с вырезанными строками: строки `dst` идут в порядке `src`."""
    if dst.get("name") != src.get("name"):
        return False
    lines = iter(re.split(r"[\r\n]", _stream_text(src)))
    return all(any(s == t for t in lines) for s in re.split(r"[\r\n]", _stream_text(dst)))


def test_ENV19_two_streams_removed(built_site):
    """Удалённые при сборке потоки считаются по происхождению, а не одним числом.

    Имя историческое: в ENV-06 счётчик был `removed == 2` (два tqdm-потока л10). ENV-33 добавил второй
    механизм — технический шум по закрытому списку `NOISE_LINE`, — и общее число 4 смешивало бы две разные
    причины. Теперь каждый класс считается отдельно; третий класс шума даст красный, пока не описан с задачей.
    Четвёртый класс — пустой (пробельный) поток — описан задачей ENV-57c: такие потоки отбрасываются при сборке.
    VIS-27: outputs l10[61,64] (tqdm-строка и `\\n`) и tqdm-чанки l02 вычищены из самих ноутбуков → в корпусе
    на входе сборки сырых tqdm/пустых потоков нет: `removed["tqdm"] == []`, `removed["empty"] == []`; классификатор
    и фильтр чистки проверяются синтетикой (`test_ENV19_clean_outputs_synthetic`) и остаются боевыми.
    """
    env_dir = _env_dir(built_site)
    removed = {"tqdm": [], "warnings": [], "meaningful": [], "mixed": [], "empty": []}
    source_of = {}
    hidden = 0
    for l in _all_lessons(built_site):
        nb = _nb(l)
        data = json.loads((env_dir / l["data"]["path"]).read_text(encoding="utf-8"))
        for c in data["cells"]:
            src = [o for o in nb["cells"][c["i"]].get("outputs", []) if o.get("output_type") == "stream"]
            if c["role"] in ("notes", "skip"):
                # ENV-06: потоки notes/skip не попадают в данные по ENV-4 (не из-за чистки); прежде входили
                # в общий счётчик — учитываем отдельно, чтобы охват не сузился.
                hidden += len(src)
                continue
            source_of[(l["slug"], c["i"])] = c.get("source", "")
            dst = [o for o in c.get("outputs", []) if o.get("output_type") == "stream"]
            j = 0
            for o in src:
                if j < len(dst) and _is_projection(dst[j], o):
                    j += 1
                else:
                    removed[_stream_origin(o)].append((l["slug"], c["i"]))
            assert j == len(dst), (l["slug"], c["i"])  # в данных нет потока, которого не было в ноутбуке
    # VIS-27: в корпусе нет сырых tqdm-строк (l02-чанки и l10 `71it [...]` вычищены из ноутбуков) — сборка не
    # удаляет ни одного tqdm-потока (было 2 в l10). Индексы/ячейки не закрепляются; фильтр жив (синтетика ENV-19).
    assert removed["tqdm"] == [], removed["tqdm"]
    # ENV-33: технический шум — ровно 2 потока (g++ и FutureWarning preliz), обе в одной ячейке импортов л13.
    assert len(removed["warnings"]) == 2, removed["warnings"]
    noise_cells = set(removed["warnings"])
    assert len(noise_cells) == 1, noise_cells
    (noise_cell,) = noise_cells
    assert noise_cell[0] == "l13" and "import pymc as pm" in source_of[noise_cell], noise_cell
    # Ни один смысловой поток не удалён; смешанных (tqdm и шум в одном потоке) — 0.
    assert removed["meaningful"] == [], removed["meaningful"]
    assert removed["mixed"] == [], removed
    # ENV-57c: пробельных потоков в ноутбуках тоже не осталось (VIS-27 убрал `\n` l10[61,64] и затирания l02):
    # сборка не отбрасывает ни одного пустого потока (было 2 в l10); правило ENV-57c живо — см. test_ENV57c.
    assert removed["empty"] == [], removed["empty"]
    assert hidden == 0, "stream-выводы в notes/skip-ячейках: чистка тут ни при чём (ENV-4)"


# ---------------------------------------------------------------- ENV-20 (тема plotly)

def test_ENV20_plotly_theme():
    theme = _src("env", "js", "plotly-theme.js")
    assert "PLOTLY_THEME_DARK" in theme
    assert "PLOTLY_THEME_LIGHT" in theme
    for lit in ("#111418", "#e8eaed", "#2b313a", "#9aa3af"):
        assert lit in theme
    assert "rgba(0,0,0,0)" in theme
    for key in ("paper_bgcolor", "plot_bgcolor", "gridcolor", "zerolinecolor", "linecolor", "tickfont", "legend"):
        assert key in theme

    r = _src("env", "js", "render.js")
    assert "applyPlotlyTheme" in r
    assert "staticPlot: true" in r
    assert r.index("applyPlotlyTheme") < r.index("newPlot")

    css = _src("env", "css", "app.css")
    m = re.search(r"figure\.figure\s*\{([^}]*)\}", css)
    assert m and "border:" in m.group(1)

    ho = _src("env", "css", "html-output.css")
    assert "#fff" not in ho
    assert "#ffffff" not in ho
    assert "white" not in ho.replace("white-space", "")


# ---------------------------------------------------------------- ENV-21 (highlight.js)

def test_ENV21_highlight_vendor(built_site):
    env_dir = _env_dir(built_site)
    vj = json.loads((env_dir / "vendor" / "vendor.json").read_text(encoding="utf-8"))
    hl = [e for e in vj if e["file"].startswith("highlight.js/")]
    assert len(hl) == 2
    for e in hl:
        assert e["license"] == "BSD-3-Clause", e["file"]
        f = env_dir / "vendor" / e["file"]
        assert f.is_file(), e["file"]
        assert _sha256(f) == e["sha256"], e["file"]
    assert (env_dir / "vendor" / "highlight.js" / "highlight.min.js").is_file()
    assert (env_dir / "vendor" / "highlight.js" / "LICENSE").is_file()

    for name in ("read.html", "audience.html", "presenter.html"):
        assert "vendor/highlight.js/highlight.min.js" in (env_dir / name).read_text(encoding="utf-8"), name

    r = _src("env", "js", "render.js")
    assert "language: 'python'" in r
    assert "ignoreIllegals: true" in r
    assert "window.hljs" in r

    css = _src("env", "css", "app.css")
    for cls in ("hljs-comment", "hljs-keyword", "hljs-string", "hljs-number",
                "hljs-title", "hljs-built_in", "hljs-meta", "hljs-literal"):
        assert "." + cls in css, cls
    assert css.count("var(--tok-") >= 8


# ---------------------------------------------------------------- ENV-22 (решения)

def test_ENV22_solution_synthetic():
    lesson = SimpleNamespace(id="9.99", slug="x99")
    nb = {"cells": [_md("##### Решение"), _code("x = 1"), _md("ответ"), _md("#### Следующее")]}
    data = env.build_lesson_data(nb, lesson)
    assert [c["solution"] for c in data["cells"]] == [True, True, True, False]

    nb = {"cells": [_md("## 9. Решение кейса"), _code("x = 1")]}
    data = env.build_lesson_data(nb, lesson)
    assert [c["solution"] for c in data["cells"]] == [False, False]

    nb = {"cells": [_md("текст", tags=["solution"])]}
    assert env.build_lesson_data(nb, lesson)["cells"][0]["solution"] is True


def test_ENV22_solution_head(built_site):
    env_dir = _env_dir(built_site)
    total_tagged = 0
    l01_solutions = 0
    p6_etalon = False
    for l in _all_lessons(built_site):
        nb = _nb(l)
        data = json.loads((env_dir / l["data"]["path"]).read_text(encoding="utf-8"))
        for i, c in enumerate(data["cells"]):
            if "solution" in ((nb["cells"][i].get("metadata") or {}).get("tags") or []):
                total_tagged += 1
            if c["solution"] and l["slug"] == "l01":
                l01_solutions += 1
            if (l["slug"] == "p6" and c["type"] == "markdown" and c["solution"]
                    and "Эталон" in (c.get("source", "") or "")):
                p6_etalon = True
    assert total_tagged == 55
    # Фактически в l01 пять разделов «##### Решение» (клетки 17, 21, 25, 29, 33) → 15 клеток;
    # в спеке (ENV-22) написано 3/9 — счётчик спеки расходится с данными ноутбука.
    assert l01_solutions == 15
    assert p6_etalon

    r = _src("env", "js", "render.js")
    rc = r[r.index("export function renderCell"):]
    assert rc.index("cell.solution") < rc.index("cell.type === 'markdown'")


# ---------------------------------------------------------------- ENV-23 (таблицы/вывод)

def test_ENV23_html_output_css(built_site):
    env_dir = _env_dir(built_site)
    assert (env_dir / "css" / "html-output.css").is_file()
    ho = _src("env", "css", "html-output.css")
    assert "table.dataframe" in ho
    assert "background: transparent" in ho
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", ho)
    assert "rgb(" not in ho

    css = _src("env", "css", "app.css")
    assert "pre.stream, pre.output, pre.error" in css
    assert "white-space: pre" in css

    for p in list((ROOT / "env" / "css").glob("*.css")) + list((ROOT / "env" / "js").glob("*.js")):
        text = p.read_text(encoding="utf-8")
        assert "pre-wrap" not in text, p.name
        assert "looksLikeTable" not in text, p.name

    r = _src("env", "js", "render.js")
    assert "HTML_OUT_VARS" in r
    assert "css/html-output.css" in r
    for v in ("--bg", "--bg-soft", "--panel", "--text", "--muted", "--border",
              "--accent", "--accent-soft", "--font", "--mono"):
        assert v in r, v


# ---------------------------------------------------------------- ENV-24 (reveal)

def test_ENV24_reveal_state():
    store = _src("env", "js", "store.js")
    assert "reveal" in store

    pjs = _src("env", "js", "presenter.js")
    assert "state.reveal" in pjs
    assert "reveal: {}" in pjs
    assert "setState({ reveal" in pjs

    ajs = _src("env", "js", "audience.js")
    assert "state.reveal" in ajs

    rjs = _src("env", "js", "read.js")
    assert "lectorium.reveal.v1" in rjs
