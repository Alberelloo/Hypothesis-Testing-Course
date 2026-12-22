"""ENV-40 — оглавление режима чтения соответствует реальной структуре занятия.

Дефекты (IMPROVEMENT-BACKLOG.md, блок «ENV-40/41 · Оглавление: структура и ширина»): (1) `headingOf` в
env/js/read.js смотрел только первую строку markdown-ячейки — заголовок после пустой строки или абзаца терялся
из оглавления (л01, ячейка 80 «Бутстреп в A/B-тесте» на базе ENV-40; после VIS-26 — 106); (2) глубина пункта считалась по абсолютному уровню
заголовка (`min(level, 4) - 1`) — без h1 всё оглавление уходило на уровень вправо, а h4 под h3 стоял глубже
независимо от структуры.

Инварианты:
 A. `headingOf` — первый ATX-заголовок ячейки на любой строке; строки внутри блока кода (``` … ```, ~~~ … ~~~)
    и внутри блочной формулы ($$ … $$) заголовками не считаются.
 B. Глубина пунктов — относительно структуры занятия: заголовок без предка — 0; заголовок глубже родителя —
    ровно на один уровень ниже, даже если уровень разметки пропущен (h2 → h4: 0 → 1); показ — не глубже
    третьего уровня (0..2), глубже — на уровне 2 с пометкой.
 C. л01 после правки ячейки 62 (`####` → `###`; после VIS-26 — ячейка 80): «Бутстреп в бутстрепе» и «Бутстреп t-статистики» — один
    уровень в данных занятия и в оглавлении страницы.
  D. Правка ENV-40 в ноутбуке л01 — ровно одна: ячейка 62 (база ENV-40; после VIS-26 — 80), `#### Бутстреп в бутстрепе` → `### …`. В том же ноутбуке
     правится соседняя задача ENV-42a, поэтому коммит ENV-40 собран скриптом (HEAD + одна строка) и после коммита
     проверяется сам коммит: он меняет ноутбук относительно родителя только в source ячейки 62. Манифест figures/l01
     согласован с ноутбуком и в рабочем дереве, и в коммите; ключ кэша — по функциям figures/build.py.
  E. Ссылка пункта ведёт на сам заголовок: заголовок не в первой строке ячейки получает id `head-<i>` после каждого
     рендера, до построения оглавления; заголовок в начале — на обёртку `cell-<i>`; мёртвых ссылок нет — пункт
     занятия (титульная ячейка из одного заголовка не показывается в теле, ENV-07) ведёт на заголовок страницы.
  F. Пункт глубже третьего уровня визуально отличим: правило `.toc-deep` в app.css задаёт размер и вес.

Два рода проверок: по данным бандла и исходнику (без браузера — зелёные и в контейнере без node) и headless-браузер
по CDP (хелперы tests/test_ENV26.py; без браузера — skip): реальная страница read.html всех 24 занятий и синтетический бандл.
`heading_of` / `relative_depths` — зеркало JS-логики на Python; при наличии node сверяется с самим read.js.
Ноутбуки читаются через json.loads (без nbformat).
"""
import importlib.util
import json
import re
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from exec_helpers import ROOT
from test_ENV26 import _evaluate, _headless, _settle, _static_server, _wait

L01_REL = "1. Дизайн и анализ экспериментов/01. Статистика в Python. Бутстрап/lecture.ipynb"
L01_NB = ROOT / L01_REL
L01_MANIFEST = ROOT / "figures" / "l01" / "manifest.json"
L01_CELL = 80           # текущий индекс ячейки «Бутстреп в бутстрепе» после вставок VIS-26 (на базе ENV-40 — 62)
ENV40_CELL = 62         # индекс той же ячейки в историческом коммите ENV-40
SOLUTION_ROLES = ("solution", "check", "discussion")  # PRACTICE_SOLUTION_ROLES в render.js
MAX_DEPTH = 2

ATX_LINE = re.compile(r"^ {0,3}(#{1,6})\s+(.+?)\s*$")
FENCE_LINE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
MATH_LINE = re.compile(r"^ {0,3}\$\$")


# ---------------------------------------------------------------- зеркало read.js (Python)

def heading_of(source):
    """Первый ATX-заголовок вне блоков кода и блочных формул → {text, level, line}, иначе None."""
    lines = source.split("\n")
    fence = None
    k = 0
    while k < len(lines):
        line = lines[k]
        f = FENCE_LINE.match(line)
        if f:
            fence = f.group(1)[0] if fence is None else (None if fence == f.group(1)[0] else fence)
        elif fence is not None:
            pass
        elif MATH_LINE.match(line):
            if line.count("$$") % 2 == 1:  # блок открыт: закрыт первой следующей строкой с `$$`
                for j in range(k + 1, len(lines)):
                    if "$$" in lines[j]:
                        k = j
                        break
        else:
            m = ATX_LINE.match(line)
            if m:
                return {"text": re.sub(r"#+\s*$", "", m.group(2)).strip(), "level": len(m.group(1)), "line": k}
        k += 1
    return None


def heading_first_line(source):
    """Прежнее правило: заголовок только в первой строке ячейки."""
    m = ATX_LINE.match(source.split("\n", 1)[0])
    return {"text": re.sub(r"#+\s*$", "", m.group(2)).strip(), "level": len(m.group(1)), "line": 0} if m else None


def relative_depths(levels):
    """Глубина по стеку открытых предков: пока верх стека не ниже уровня — pop; глубина = длина стека."""
    stack, out = [], []
    for level in levels:
        while stack and stack[-1] >= level:
            stack.pop()
        out.append(len(stack))
        stack.append(level)
    return out


def toc_entries(data, practice):
    """Пункты оглавления, как buildToc: не notes/skip, только markdown, у практики — без скрытого решения."""
    out = []
    for cell in data["cells"]:
        if cell.get("role") in ("notes", "skip") or cell.get("type") != "markdown":
            continue
        if practice and (cell.get("prole") in SOLUTION_ROLES or cell.get("solution")):
            continue
        h = heading_of(cell.get("source") or "")
        if h:
            out.append(dict(h, i=cell["i"]))
    return out


def _lessons(built_site):
    """[(занятие из манифеста, данные занятия)] всех занятий собранного сайта."""
    env_dir = built_site.out / "env"
    manifest = json.loads((env_dir / "manifest.json").read_text(encoding="utf-8"))
    return [(item, json.loads((env_dir / item["data"]["path"]).read_text(encoding="utf-8")))
            for item in manifest["lessons"]]


def _src(cell):
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def _load(rel):
    spec = importlib.util.spec_from_file_location(Path(rel).stem.replace("-", "_"), ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------- A: заголовок ищется по всей ячейке

def test_a_heading_beyond_first_line_is_in_toc(built_site):
    """(а) Заголовок не в первой строке ячейки попадает в оглавление (синтетика + реальная л01; ячейка 106
    после вставок VIS-26, на базе ENV-40 — 80)."""
    assert heading_of("\n\n### Второй строкой\n\nТекст.")["text"] == "Второй строкой"
    assert heading_of("Абзац.\n\n## После абзаца")["level"] == 2
    assert heading_first_line("\n\n### Второй строкой") is None  # прежнее правило его теряло
    item, data = next((it, d) for it, d in _lessons(built_site) if it["slug"] == "l01")
    entry = [e for e in toc_entries(data, item.get("practice")) if e["text"] == "Бутстреп в A/B-тесте"]
    assert len(entry) == 1 and entry[0]["i"] == 106 and entry[0]["line"] > 0


def test_a_headings_inside_code_and_math_are_skipped():
    """(б) Заголовок внутри блока кода или блочной формулы в оглавление не попадает."""
    for src in ("```python\n# не заголовок\nx = 1\n```", "~~~\n# тоже код\n~~~", "$$\n# внутри формулы\n$$",
                "$$ a^2 + b^2 = c^2 $$", "    # четыре пробела: код с отступом", "##Без пробела",
                "####### Семь решёток"):
        assert heading_of(src) is None, src
    assert heading_of("```\n# код\n```\n\n### После кода")["text"] == "После кода"
    assert heading_of("$$\n# формула\n$$\n\n### После формулы")["text"] == "После формулы"
    assert heading_of("$$\n# Незакрытая формула — обычный текст")["text"] == "Незакрытая формула — обычный текст"
    assert heading_of("## Хвост решёток ##  ")["text"] == "Хвост решёток"


# ---------------------------------------------------------------- B: глубина относительно структуры

def test_b_depth_follows_structure_without_gaps(built_site):
    """(в) Глубина не прыгает: h2 → h4 — это 0 → 1. На всех 24 занятиях: прежнее оглавление — подмножество нового
    в том же порядке (ничего не потеряно), корень — 0, шаг вниз ровно один; прежняя формула прыжки давала."""
    assert relative_depths([2, 4, 3]) == [0, 1, 1]
    assert relative_depths([2, 4, 4, 5, 3]) == [0, 1, 1, 2, 1]
    assert relative_depths([3, 2, 3]) == [0, 0, 1]
    assert relative_depths([1, 2, 3, 4, 5, 6]) == [0, 1, 2, 3, 4, 5]
    assert relative_depths([]) == []
    lessons = _lessons(built_site)
    assert len(lessons) == 24
    old_gaps = 0
    for item, data in lessons:
        practice = item.get("practice")
        visible = [c for c in data["cells"] if c.get("role") not in ("notes", "skip") and c.get("type") == "markdown"
                   and not (practice and (c.get("prole") in SOLUTION_ROLES or c.get("solution")))]
        new = toc_entries(data, practice)
        old_toc = [c["i"] for c in visible if heading_first_line(c.get("source") or "")]
        assert [e["i"] for e in new if e["line"] == 0] == old_toc, item["slug"]
        depths = relative_depths([e["level"] for e in new])
        assert depths and min(depths) == 0, item["slug"]
        assert all(b <= a + 1 for a, b in zip(depths, depths[1:])), item["slug"]
        old_depths = [min(e["level"], 4) - 1 for e in new if e["line"] == 0]  # прежнее оглавление
        old_gaps += sum(1 for a, b in zip(old_depths, old_depths[1:]) if b > a + 1)
        old_gaps += int(min(old_depths) != 0)
    assert old_gaps > 0  # прежняя формула давала прыжки — проверка не пустая


# ---------------------------------------------------------------- C: л01 — один уровень

def test_c_l01_bootstrap_sections_same_level(built_site):
    """(г) л01: «Бутстреп в бутстрепе» и «Бутстреп t-статистики» — один уровень в данных и оглавлении."""
    nb = json.loads(L01_NB.read_text(encoding="utf-8"))
    assert _src(nb["cells"][L01_CELL]) == "### Бутстреп в бутстрепе"
    item, data = next((it, d) for it, d in _lessons(built_site) if it["slug"] == "l01")
    entries = toc_entries(data, item.get("practice"))
    depths = relative_depths([e["level"] for e in entries])
    at = {e["text"]: k for k, e in enumerate(entries)}
    assert list(at).count("Бутстреп в бутстрепе") == 1 and list(at).count("Бутстреп t-статистики") == 1
    a, b = at["Бутстреп в бутстрепе"], at["Бутстреп t-статистики"]
    assert entries[a]["i"] == L01_CELL and (entries[a]["level"], entries[b]["level"]) == (3, 3)
    assert depths[a] == depths[b] == 2  # раздел «Основная часть» (h2, глубина 1) → его разделы (h3)


# ---------------------------------------------------------------- D: ноутбук л01 и манифест фигур

def _nb_at(rev):
    """Ноутбук л01 в ревизии `rev` ('HEAD', '<sha>^') — git show, без checkout."""
    out = subprocess.run(["git", "show", f"{rev}:{L01_REL}"], cwd=ROOT, capture_output=True, check=True).stdout
    return json.loads(out.decode("utf-8"))


def _changed_cells(was, now):
    """[(индекс ячейки или None, ключ)]: чем отличаются два ноутбука по ключам JSON."""
    out = [(None, k) for k in sorted(set(was) | set(now)) if k != "cells" and was.get(k) != now.get(k)]
    if len(was["cells"]) != len(now["cells"]):
        return out + [("cells", "count")]
    for i, (a, b) in enumerate(zip(was["cells"], now["cells"])):
        out += [(i, k) for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)]
    return out


def test_d_l01_edit_is_only_cell62_heading():
    """(д) Правка ENV-40 в ноутбуке л01 — ровно одна: ячейка 62, `#### Бутстреп в бутстрепе` → `### …`; код,
    выводы, метаданные и остальные ячейки задача не трогает. Ноутбук общий для двух задач (соседняя ENV-42a правит
    свои ячейки в рабочем дереве), поэтому после коммита («ENV-40…» в теме) проверяется сам коммит, а не рабочее
    дерево; до коммита — что в ячейке 62 меняется только уровень заголовка."""
    cur = json.loads(L01_NB.read_text(encoding="utf-8"))
    now = _src(cur["cells"][L01_CELL])
    assert now == "### Бутстреп в бутстрепе"
    log = subprocess.run(["git", "log", "--format=%H%x09%s", "-n", "300", "--", L01_REL], cwd=ROOT,
                         capture_output=True, check=True).stdout.decode("utf-8")
    mine = [line.split("\t", 1)[0] for line in log.splitlines()
            if line.split("\t", 1)[1].startswith("ENV-40")]
    was_nb = _nb_at(mine[0] + "^" if mine else "HEAD")
    commit_nb = _nb_at(mine[0]) if mine else cur
    assert _src(commit_nb["cells"][ENV40_CELL]) == now, "в коммите ENV-40 ячейка 62 — `### Бутстреп в бутстрепе`"
    assert _src(was_nb["cells"][ENV40_CELL]) == "#### " + now[4:], "в ячейке 62 меняется только уровень заголовка"
    if mine:
        assert _changed_cells(was_nb, commit_nb) == [(ENV40_CELL, "source")], "коммит ENV-40 меняет и другое"


def test_d_l01_manifest_matches_notebook(tmp_path):
    """Манифест фигур л01 называет sha256 ноутбука; ключ кэша — _cache_key из figures/build.py по окружению,
    записанному в том же манифесте (без пересборки фигур ключ считается от sha ноутбука). Пары «ноутбук — манифест»
    согласованы и в рабочем дереве (его правит соседняя задача), и в коммите ENV-40, если он уже есть."""
    log = subprocess.run(["git", "log", "--format=%H%x09%s", "-n", "300", "--", L01_REL], cwd=ROOT,
                         capture_output=True, check=True).stdout.decode("utf-8")
    pairs = [(L01_NB, json.loads(L01_MANIFEST.read_text(encoding="utf-8")))]
    mine = [line.split("\t", 1)[0] for line in log.splitlines() if line.split("\t", 1)[1].startswith("ENV-40")]
    if mine:
        def show(rel):
            return subprocess.run(["git", "show", f"{mine[0]}:{rel}"], cwd=ROOT, capture_output=True, check=True).stdout
        nb_file = tmp_path / "lecture.ipynb"
        nb_file.write_bytes(show(L01_REL))
        pairs.append((nb_file, json.loads(show("figures/l01/manifest.json").decode("utf-8"))))
    fb = _load("figures/build.py")
    for nb, manifest in pairs:
        nb_sha = fb._sha256(nb)
        assert manifest["notebook_sha256"] == nb_sha
        assert manifest["cache_key"] == fb._cache_key(nb_sha, manifest["requirements_sha256"], manifest["tool_sha256"],
                                                      manifest["docker_image_id"])
        assert re.fullmatch(r"[0-9a-f]{64}", nb_sha)


# ---------------------------------------------------------------- исходник read.js и сверка с JS

def _fn_body(js, head):
    """Текст функции от строки `head` до первой строки `}` с нулевым отступом."""
    start = js.index(head)
    return js[start:js.index("\n}\n", start) + 3]


def test_read_js_builds_toc_by_scan_and_relative_depth():
    """В read.js: buildToc берёт заголовок сканом ячейки, глубину — relativeDepths, показ — до TOC_MAX_DEPTH;
    титульная ячейка (ENV-07) по-прежнему ищется по ведущей строке — рендер убирает только её."""
    rjs = (ROOT / "env" / "js" / "read.js").read_text(encoding="utf-8")
    heading = _fn_body(rjs, "function headingOf(source) {")
    build = _fn_body(rjs, "function buildToc(data) {")
    assert "for (let k = 0; k < lines.length; k += 1)" in heading
    assert "FENCE_LINE.exec(line)" in heading and "MATH_LINE.test(line)" in heading
    assert "if (practice && practiceSolutionCell(cell)) continue;" in build
    assert "if (h) entries.push({ i, level: h.level, text: h.text, line: h.line });" in build
    assert "const depths = relativeDepths(entries.map((e) => e.level));" in build
    assert "a.className = 'toc-l' + Math.min(depth, TOC_MAX_DEPTH);" in build
    assert "const TOC_MAX_DEPTH = 2;" in rjs
    assert "leadingHeadingOf(c.source)" in _fn_body(rjs, "function titleCellIndex(data, h1) {")
    assert "Math.min(h.level, 4) - 1" not in rjs


def _css_rule(css, selector):
    """Тело последнего правила app.css с таким селектором (блок в фигурных скобках), иначе None."""
    found = re.findall(re.escape(selector) + r"\s*\{([^}]*)\}", css)
    return found[-1] if found else None


def test_e_links_lead_to_headings_and_page_title():
    """(е) По исходнику: id `head-<i>` ставится после каждого рендера и до построения оглавления (ссылки оглавления
    строятся один раз и переживают смену темы); заголовок страницы имеет id lesson-title; цель ссылки — tocTarget
    (`head-N` → `cell-N` → заголовок страницы), клик идёт по href ссылки; пункт глубже третьего уровня отличим —
    правило .toc-deep задаёт размер и вес."""
    rjs = (ROOT / "env" / "js" / "read.js").read_text(encoding="utf-8")
    render_all = _fn_body(rjs, "function renderAll() {")
    assert (render_all.index("renderCellList(container, data, indices, renderOpts())")
            < render_all.index("anchorHeadings()") < render_all.index("buildToc(data)"))
    assert "h1.id = PAGE_TITLE_ID;" in render_all and "const PAGE_TITLE_ID = 'lesson-title';" in rjs
    anchors = _fn_body(rjs, "function anchorHeadings() {")
    assert "if (!h || h.line === 0) continue;" in anchors and "if (el) el.id = 'head-' + i;" in anchors
    assert "if (practice && practiceSolutionCell(cell)) continue;" in anchors  # скрытые решения — вне оглавления и без id
    target = _fn_body(rjs, "function tocTarget(i, line) {")
    assert "document.getElementById('head-' + i)" in target and "'cell-' + i : PAGE_TITLE_ID" in target
    build = _fn_body(rjs, "function buildToc(data) {")
    assert "a.href = '#' + tocTarget(i, entry.line);" in build
    assert "document.getElementById(a.getAttribute('href').slice(1))" in build[build.index("a.addEventListener('click'"):]
    rule = _css_rule((ROOT / "env" / "css" / "app.css").read_text(encoding="utf-8"), ".toc-sidebar .toc-deep")
    assert rule and re.search(r"font-size:\s*[\d.]+em;", rule) and re.search(r"font-weight:\s*\d+;", rule), rule


NODE_CHECK = r"""
const fs = require('fs');
const src = fs.readFileSync(process.argv[2], 'utf8');
const part = (re) => { const m = re.exec(src); if (!m) throw new Error('нет ' + re); return m[0]; };
const consts = ['ATX_LINE', 'FENCE_LINE', 'MATH_LINE'].map((n) => part(new RegExp('^const ' + n + ' = .*;$', 'm'))).join('\n');
const heading = part(/^function headingOf\(source\) \{[\s\S]*?^\}/m);
const depths = part(/^function relativeDepths\(levels\) \{[\s\S]*?^\}/m);
const api = new Function(consts + '\n' + heading + '\n' + depths + '\nreturn { headingOf, relativeDepths };')();
const input = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
process.stdout.write(JSON.stringify({
  heads: input.sources.map((s) => { const h = api.headingOf(s); return h ? [h.level, h.text] : null; }),
  depths: api.relativeDepths(input.levels),
}));
"""


def test_js_implementation_matches_python_mirror(built_site, tmp_path):
    """Сам read.js (его headingOf и relativeDepths, исполненные в node) даёт то же, что зеркало Python:
    все markdown-ячейки 24 занятий и набор уровней с пропусками. Без node — skip (тогда JS проверяют headless-тесты)."""
    node = shutil.which("node")
    if not node:
        pytest.skip("нет node: JS сверяется headless-тестами страницы")
    lessons = _lessons(built_site)
    sources = [c.get("source") or "" for _, data in lessons for c in data["cells"] if c.get("type") == "markdown"]
    sources += ["\n\n### Второй строкой", "```python\n# не заголовок\n```", "$$\n# формула\n$$", "~~~\n# код\n~~~"]
    levels = [e["level"] for _, data in lessons for e in toc_entries(data, None)] + [2, 4, 3, 4, 5, 2, 6, 1]
    payload = tmp_path / "in.json"
    payload.write_text(json.dumps({"sources": sources, "levels": levels}, ensure_ascii=False), encoding="utf-8")
    script = tmp_path / "check.js"
    script.write_text(NODE_CHECK, encoding="utf-8")
    out = subprocess.run([node, str(script), str(ROOT / "env" / "js" / "read.js"), str(payload)],
                         capture_output=True, check=True).stdout.decode("utf-8")
    got = json.loads(out)
    assert got["heads"] == [[h["level"], h["text"]] if (h := heading_of(s)) else None for s in sources]
    assert got["depths"] == relative_depths(levels)


# ---------------------------------------------------------------- headless-браузер (без него — skip)

@pytest.fixture(scope="module")
def browser():
    """Один headless-браузер на модуль; без браузера использующие его тесты пропускаются."""
    with _headless() as cdp:
        yield cdp


def _open(cdp, origin, slug):
    """read.html#<slug> отдельной навигацией; ждём оглавление."""
    cdp.call("Page.navigate", {"url": "about:blank"})
    assert _wait(cdp, "location.href === 'about:blank'"), "страница не освободилась"
    cdp.call("Page.navigate", {"url": f"{origin}/read.html#{slug}"})
    assert _wait(cdp, "document.readyState === 'complete' && document.querySelectorAll('#toc a').length > 0"), \
        "оглавление не построено"
    _settle(cdp)


# пункты оглавления — прямые потомки #toc; в тексте заголовка может быть ссылка (заголовок со ссылкой на
# статью), она даёт вложенный <a>, который в подсчёт пунктов не входит.
# Пункт: [href, классы, текст, data-toc-depth, цель есть в странице].
TOC_FACTS = ("(() => Array.from(document.querySelectorAll('#toc > a')).map((a) => [a.getAttribute('href'), a.className,"
             " a.textContent.replace(/\\s+/g, ' ').trim(), a.dataset.tocDepth || null,"
             " !!document.getElementById(a.getAttribute('href').slice(1))]))()")

# цель каждой ссылки: [href, тег цели или null, номер ячейки, внутри которой цель (-1 — вне ячеек: заголовок страницы),
# текст цели]. Ячейка — ближайший к цели элемент с id `cell-N` (обёртка ячейки или её свёртка).
TOC_TARGETS = ("(() => Array.from(document.querySelectorAll('#toc > a')).map((a) => {"
               " const t = document.getElementById(a.getAttribute('href').slice(1));"
               " if (!t) return [a.getAttribute('href'), null, -1, ''];"
               " const owner = t.closest('[id^=\"cell-\"]');"
               " return [a.getAttribute('href'), t.tagName, owner ? Number(owner.id.slice(5)) : -1,"
               " t.textContent.replace(/\\s+/g, ' ').trim()]; }))()")


def _heading_only(data, i):
    """Ячейка состоит из одного ведущего заголовка: рендер убирает заголовок и тела не показывает (ENV-07)."""
    return not "\n".join(_src(next(c for c in data["cells"] if c["i"] == i)).split("\n")[1:]).strip()


def _link(i, entry):
    """Ожидаемая ссылка пункта (tocTarget из read.js): заголовок не в первой строке — сам заголовок, иначе ячейка."""
    return "#head-%d" % i if entry["line"] > 0 else "#cell-%d" % i


def test_headless_l01_toc(browser, built_site):
    """Страница read.html#l01: в оглавлении есть «Бутстреп в A/B-тесте», и ссылка ведёт на сам заголовок (head-106);
    «Бутстреп в бутстрепе» и «Бутстреп t-статистики» — один уровень (toc-l2, без пометки «глубже»); весь список —
    как в данных занятия: заголовок не в начале ячейки ведёт на элемент заголовка в своей ячейке, в начале — на
    обёртку ячейки (титульная ячейка л01 содержит план занятия и показывается в теле); мёртвых ссылок нет."""
    item, data = next((it, d) for it, d in _lessons(built_site) if it["slug"] == "l01")
    entries = toc_entries(data, item.get("practice"))
    depths = relative_depths([e["level"] for e in entries])
    with _static_server(built_site.out / "env") as origin:
        _open(browser, origin, "l01")
        facts = _evaluate(browser, TOC_FACTS)
        targets = _evaluate(browser, TOC_TARGETS)
    by_text = {text: (href, cls, deep, alive) for href, cls, text, deep, alive in facts}
    assert by_text["Бутстреп в A/B-тесте"][0] == "#head-106" and by_text["Бутстреп в A/B-тесте"][3]
    a, b = by_text["Бутстреп в бутстрепе"], by_text["Бутстреп t-статистики"]
    assert a[0] == "#cell-80" and a[1] == b[1] == "toc-l2" and a[2] is None and b[2] is None
    assert [f[0] for f in facts] == [_link(e["i"], e) for e in entries]
    # каждая цель — в своей ячейке; заголовок не в начале ячейки — элемент H1–H6 с тем же текстом, что пункт
    assert [t[2] for t in targets] == [e["i"] for e in entries]
    assert all(t[1] == "H%d" % e["level"] and t[3] == f[2]
               for t, f, e in zip(targets, facts, entries) if e["line"] > 0)
    assert [f[1].split(" ")[0] for f in facts] == ["toc-l%d" % min(d, MAX_DEPTH) for d in depths]
    # пометка ровно у пунктов глубже третьего уровня: класс toc-deep и data-toc-depth = фактическая глубина
    assert ["toc-deep" in f[1] for f in facts] == [d > MAX_DEPTH for d in depths]
    assert [f[3] for f in facts] == [str(d) if d > MAX_DEPTH else None for d in depths]
    assert all(f[4] for f in facts)


def test_headless_all_lessons_links(browser, built_site):
    """Все 24 занятия: у каждого пункта оглавления цель существует в странице. Заголовок не в начале ячейки ведёт на
    элемент H1–H6 внутри своей ячейки с тем же текстом, что пункт; заголовок в начале — на обёртку ячейки; пункт
    занятия, у которого титульная ячейка состоит из одного заголовка (рендер убирает его из тела, ENV-07), ведёт на
    заголовок страницы — прежде такая ссылка вела в никуда. Число пунктов «на сам заголовок» и «на заголовок
    страницы» равно сосчитанному по данным занятий."""
    lessons = _lessons(built_site)
    mid = mid_expected = page = page_expected = 0
    with _static_server(built_site.out / "env") as origin:
        for item, data in lessons:
            slug = item["slug"]
            entries = toc_entries(data, item.get("practice"))
            title_only = _heading_only(data, entries[0]["i"])
            _open(browser, origin, slug)
            facts = _evaluate(browser, TOC_FACTS)
            targets = _evaluate(browser, TOC_TARGETS)
            assert len(facts) == len(entries) == len(targets), slug
            assert all(f[4] for f in facts), (slug, [f[0] for f in facts if not f[4]])
            for f, t, e in zip(facts, targets, entries):
                if e["line"] > 0:
                    mid += 1
                    assert f[0] == f"#head-{e['i']}" and t[1] == "H%d" % e["level"] and t[2] == e["i"] \
                        and t[3] == f[2], (slug, f, t)
                elif e is entries[0] and title_only:
                    page += 1
                    assert f[0] == "#lesson-title" and t[1] == "H1" and t[2] == -1, (slug, f, t)
                else:
                    assert f[0] == f"#cell-{e['i']}" and t[2] == e["i"], (slug, f, t)
            mid_expected += sum(1 for e in entries if e["line"] > 0)
            page_expected += int(title_only)
    assert len(lessons) == 24 and mid == mid_expected >= 30 and page == page_expected, (mid, page)


def test_headless_synthetic_toc(browser, tmp_path):
    """Синтетический бандл: заголовок второй строкой — в оглавлении, и ссылка ведёт на сам заголовок (head-N); в блоке
    кода (``` и ~~~) и в $$ заголовка нет; h4 без h3 — на один уровень ниже h2; глубже третьего уровня — на уровне 2
    с пометкой; пункт занятия ведёт на заголовок страницы (титульная ячейка из одного заголовка в теле нет — прежде
    ссылка была мёртвой); заголовок в начале ячейки — на обёртку; в ячейке с двумя заголовками id получает первый —
    тот, что найден сканом; мёртвых ссылок нет."""
    srcs = ["# 99. Синтетика", "\n\n## Раздел второй строкой\n\nТекст раздела.",
            "```python\n# не заголовок\nx = 1\n```", "~~~\n# тоже код\n~~~", "$$\n# внутри формулы\n$$",
            "#### Подраздел h4 без h3", "##### Ещё глубже", "### Сосед h3",
            "Абзац.\n\n### Первый из двух\n\nТекст.\n\n#### Второй"]
    folder = tmp_path / "x"
    folder.mkdir()
    (folder / "lecture.ipynb").write_text(
        json.dumps({"cells": [{"cell_type": "markdown", "metadata": {}, "source": [s]} for s in srcs]},
                   ensure_ascii=False), encoding="utf-8")
    readme = folder / "README.md"
    readme.write_text("# X\n\n> **Курс:** Тест · **Время:** 1.5 ч\n", encoding="utf-8")
    lesson = SimpleNamespace(id="9.99", slug="x99", kind="theory", course_no=9, number=99,
                             title="X", rel="x", folder=folder, notebook=folder / "lecture.ipynb", readme=readme)
    out = tmp_path / "out"
    _load("env/build.py").build_bundle([(9, folder, [lesson])], out)
    with _static_server(out / "env") as origin:
        _open(browser, origin, "x99")
        facts = _evaluate(browser, TOC_FACTS)
        targets = _evaluate(browser, TOC_TARGETS)
        second_id = _evaluate(browser, "document.querySelector('#cell-8 h4').id")
    assert [(f[0], f[1], f[2]) for f in facts] == [
        ("#lesson-title", "toc-l0", "99. Синтетика"),
        ("#head-1", "toc-l1", "Раздел второй строкой"),
        ("#cell-5", "toc-l2", "Подраздел h4 без h3"),
        ("#cell-6", "toc-l2 toc-deep", "Ещё глубже"),
        ("#cell-7", "toc-l2", "Сосед h3"),
        ("#head-8", "toc-l2", "Первый из двух"),
    ]
    # пометка ровно у пункта глубже третьего уровня: data-toc-depth = фактическая глубина
    assert [f[3] for f in facts] == [None, None, None, "3", None, None]
    assert [(t[1], t[2]) for t in targets] == [("H1", -1), ("H2", 1), ("DIV", 5), ("DIV", 6), ("DIV", 7), ("H3", 8)]
    assert all(f[4] for f in facts)  # мёртвых ссылок нет: у каждой ссылки цель есть в странице
    assert all(t[3] == f[2] for t, f in zip(targets, facts) if t[1] in ("H2", "H3"))  # текст цели = текст пункта
    assert second_id == ""  # второй заголовок ячейки id не получает: пункт оглавления — про первый
