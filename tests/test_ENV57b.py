"""Тесты ENV-57b: в чтении кодовые ячейки свёрнуты по умолчанию нативным <details>.

Правило (specs/ENV-57.md §2.3): в чтении (read.html → renderOpts().foldCode = true) весь код ячеек закрыт
по умолчанию — одиночная ячейка и `collapse` дают `<details class="code-block"><summary class="code-toggle">
Код · N строк</summary><pre class="code">…</pre></details>`, группа — один <details> на все ячейки внутри
обёртки `.code-group` (подпись «Функции · 3 ячейки · 48 строк»); вывод каждой ячейки и пометки интерактива
стоят за <details> и видны всегда. Код остаётся в DOM (Ctrl+F находит и раскрывает), скрыт закрытым details,
а не display: none. Исключения — код виден: заготовки самостоятельной работы (.self-block, «ВАШ КОД») и
открытые решения. Состояние раскрытия — как раньше (ENV-06 H): reveal[key] в localStorage чтения
(lectorium.reveal.v1), переживает перезагрузку. У ведущего/аудитории дефолт прежний: свёрнут код длиннее
LONG_CODE_LINES (15) и явный `collapse`. Кнопок «Показать код»/«Скрыть код» и класса code-collapsed больше нет.

Инварианты:
  ENV-176   test_env176_sources_structure       — статически: read.js передаёт foldCode: true; render.js строит
            <details class="code-block"> со сводкой summary.code-toggle для show/collapse и групп, вывод за
            details; заготовки не сворачиваются; presenter.js/audience.js foldCode не задают.
            test_env176_detectors_are_red_sources — испорченные источники (foldCode убран / появился у ведущего,
            кнопка вместо сводки, код спрятан display: none, вывод внутри details, заготовка сворачивается) —
            детектор красный ровно по коду инварианта.
            test_env176_reading_code_folded       — headless: 24 занятия × тема — детектор страницы пуст,
            число details.code-block == числу кодовых блоков по данным (одиночные + группы), подписи сходятся
            со строками данных, код в DOM (символы есть), но не видим; заготовки видимы; выводы видимы;
            решение открытием показывается, вложенных code-details в нём нет (без браузера — skip).
            test_env176_detectors_are_red_in_page — подсадки в страницу l06: всё раскрыто по умолчанию / нет
            сводки / вывод за details / display: none на pre.code / старая кнопка — детектор страницы красный.
            test_env176_toggle_persists          — клик по сводке → lectorium.reveal.v1 → после перезагрузки блок
            раскрыт; повторный клик → закрыт и после перезагрузки закрыт; дефолт в reveal не пишется.
            test_env176_presenter_default_kept   — presenter.html без ядра (l10): короткий код (≤ 15 строк)
            раскрыт, длинный, группы и `collapse` закрыты — дефолт ведущего прежний; кнопок нет.
  ENV-176.1 test_env176_1_keyboard_and_no_display_none — headless: сводка в порядке Tab (tabIndex 0, display
            list-item, контур фокуса 2px), настоящие Enter/Space переключают details и пишутся в reveal;
            у кода нет display: none (детектор страницы).

Детекторы: `source_problems(...)` — по исходникам env/js и env/css; `FOLD_DETECTOR` — по DOM чтения
(`window.__env176()`), один и тот же для проверки и для подсадок. Браузер, статика бандла и сборка — стенд
test_ENV26 (headless Chrome; без браузера — skip).
"""
import json
import re
import time

import pytest

from exec_helpers import ROOT

SLUGS = [f"l{n:02d}" for n in range(1, 18)] + [f"p{n}" for n in range(1, 8)]
LONG_CODE_LINES = 15
TEMPLATE_MARK = "ВАШ КОД"
ENV = ROOT / "env"
REVEAL_KEY = "lectorium.reveal.v1"
SUMMARY_RE = (r"^(Код · \d+ (строка|строки|строк)"
              r"|(Библиотеки|Функции|Функции визуализации|Код) · \d+ (ячейка|ячейки|ячеек) · \d+ (строка|строки|строк))$")


def _fn(src, sig):
    """Тело объявления `sig` (от строки объявления до закрывающей `}` верхнего уровня)."""
    start = src.index(sig)
    return src[start:src.index("\n}\n", start)]


# ---------------------------------------------------------------- детектор источников

def _rules(css):
    """[(селектор, {свойство: значение})] без комментариев (для инвариантов достаточно)."""
    body = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    return [(m.group(1).strip(), dict((k.strip(), v.strip()) for k, v in re.findall(r"([\w-]+)\s*:\s*([^;{}]+);", m.group(2))))
            for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", body)]


def source_problems(render_js, read_js, presenter_js, audience_js, css):
    """Нарушения ENV-176/176.1 в исходниках (пусто — всё выполнено)."""
    out = []
    # чтение сворачивает весь код; ведущий и аудитория — дефолт прежний
    if not re.search(r"foldCode:\s*true", _fn(read_js, "function renderOpts()")):
        out.append("ENV-176: renderOpts() чтения не передаёт foldCode: true — код не свёрнут по умолчанию")
    if "foldCode" in presenter_js or "foldCode" in audience_js:
        out.append("ENV-176: foldCode задан у ведущего/аудитории — дефолт слайдов должен остаться прежним")
    if "foldCode: opts.foldCode" not in _fn(render_js, "export function renderCellList("):
        out.append("ENV-176: renderCellList не передаёт foldCode в опции ячеек")
    practice = _fn(render_js, "function renderPracticeList(")
    if not re.search(r"renderPlainRun\([^;]*foldCode:\s*false[^;]*\);", practice):
        out.append("ENV-176: заготовки .self-block («Решите сами») сворачиваются — foldCode: false не передан")
    fold = _fn(render_js, "function codeFoldedDefault(")
    if "if (template) return false;" not in fold or "LONG_CODE_LINES" not in fold:
        out.append("ENV-176: правило свёртки (заготовка видна; вне чтения — длинный код) изменилось")
    # один механизм: details.code-block + summary.code-toggle, состояние reveal, toggle → onToggle
    det = _fn(render_js, "function codeDetails(")
    for needle, code in (
        ("det.className = 'code-block';", "ENV-176: details кода без класса code-block"),
        ("sum.className = 'code-toggle';", "ENV-176: у сводки кода нет класса code-toggle"),
        ("det.appendChild(sum);", "ENV-176: сводка не стоит первой в details кода"),
        ("det.open = reveal[key] !== undefined ? !!reveal[key] : !folded;", "ENV-176: open != reveal[key] ?? !folded"),
        ("opts.onToggle(key, det.open)", "ENV-176: переключение кода не пишется в reveal (onToggle)"),
        ("det.addEventListener('click'", "ENV-176: toggle кода не привязан к действию пользователя (click по сводке)"),
        ("if (!userToggle) return;", "ENV-176: первичный toggle раскрытого по умолчанию details пишет дефолт в reveal"),
    ):
        if needle not in det:
            out.append(code)
    if TEMPLATE_MARK not in render_js:
        out.append("ENV-176: в render.js нет пометки заготовки «ВАШ КОД»")
    code_fn = _fn(render_js, "function renderCode(")
    if "codeDetails(" not in code_fn or "det.appendChild(code);" not in code_fn:
        out.append("ENV-176: show/collapse не сведены в один <details> (код вне details)")
    if "isTemplate(" not in code_fn:
        out.append("ENV-176: заготовка («ВАШ КОД») одиночной ячейки не опознаётся — сворачивается")
    if "createElement('button')" in code_fn or "cell.code === 'collapse'" in code_fn:
        out.append("ENV-176: вернулась кнопка свёртки или отдельная ветка collapse — два механизма")
    group = _fn(render_js, "function renderGroupBlock(")
    if "codeDetails(" not in group:
        out.append("ENV-176: группа кода не построена через общий <details>")
    else:
        if "det.appendChild(outputsFor(" in group or "det.appendChild(mark" in group:
            out.append("ENV-176: вывод группы стоит внутри <details> — он должен быть виден всегда")
        if not (group.index("groupDiv.appendChild(det)") < group.index("groupDiv.appendChild(outputsFor(")):
            out.append("ENV-176: вывод группы строится до <details> — порядок ячеек нарушен")
        if "isTemplate(" not in group:
            out.append("ENV-176: заготовка в группе кода («ВАШ КОД») сворачивается")
    if "code-collapsed" in render_js or "'Показать код'" in render_js or "'Скрыть код'" in render_js:
        out.append("ENV-176: остались кнопки «Показать код»/класс code-collapsed — два механизма свёртки")
    # CSS: у кода нет display: none; сводка — не кнопка; кегль/цвет/фокус по спеке; старого класса нет в селекторах
    rules = _rules(css)
    for sel, decls in rules:
        if decls.get("display") == "none" and re.search(r"\.code\b", sel):
            out.append(f"ENV-176.1: display: none у кода ({sel}) — код выпадает из Ctrl+F")
        if ".code-toggle" in sel and ("border" in decls or "padding" in decls or "background" in decls):
            out.append(f"ENV-176.1: у .code-toggle остались кнопочные стили ({sel})")
        if "code-collapsed" in sel:
            out.append(f"ENV-176: в CSS остался класс code-collapsed ({sel})")
    base = next((d for s, d in rules if s == "summary.code-toggle"), None)
    if not base or base.get("font-size") != "0.82em" or base.get("color") != "var(--muted)":
        out.append("ENV-176.1: нет правила summary.code-toggle { font-size: 0.82em; color: var(--muted) }")
    hover = next((d for s, d in rules if s == "summary.code-toggle:hover"), None)
    if not hover or hover.get("color") != "var(--text)":
        out.append("ENV-176.1: нет summary.code-toggle:hover { color: var(--text) }")
    focus = next((d for s, d in rules if s == "summary.code-toggle:focus-visible"), None)
    if not focus or focus.get("outline") != "2px solid var(--accent)":
        out.append("ENV-176.1: фокус сводки кода не виден (summary.code-toggle:focus-visible)")
    return out


def _sources():
    return tuple((ENV / p).read_text(encoding="utf-8") for p in
                 ("js/render.js", "js/read.js", "js/presenter.js", "js/audience.js", "css/app.css"))


RENDER, READ, PRESENTER, AUDIENCE, CSS = range(5)


def test_env176_sources_structure():
    problems = source_problems(*_sources())
    assert problems == [], "\n".join(problems)


def test_env176_detectors_are_red_sources():
    """ENV-176/176.1, детекторы источников: каждая подсадка найдена ровно по коду инварианта."""
    assert source_problems(*_sources()) == []
    mutations = [
        ((READ, "foldCode: true,", ""), "ENV-176"),
        ((RENDER, "foldCode: opts.foldCode,", ""), "ENV-176"),
        ((RENDER, "renderPlainRun(box, data, block, Object.assign({}, opts, { foldCode: false }))", "renderPlainRun(box, data, block, opts)"), "ENV-176"),
        ((RENDER, "det.className = 'code-block';", "det.className = 'code-block-x';"), "ENV-176"),
        ((RENDER, "sum.className = 'code-toggle';", ""), "ENV-176"),
        ((RENDER, "det.open = reveal[key] !== undefined ? !!reveal[key] : !folded;", "det.open = !folded;"), "ENV-176"),
        ((RENDER, "opts.onToggle(key, det.open)", "0"), "ENV-176"),
        ((RENDER, "det.addEventListener('click'", "det.addEventListener('click-x'"), "ENV-176"),
        ((RENDER, "      if (!userToggle) return;\n", ""), "ENV-176"),
        ((RENDER, "if (template) return false;", ""), "ENV-176"),
        ((RENDER, "codeFoldedDefault(cell, lines, opts, isTemplate(cell))", "codeFoldedDefault(cell, lines, opts, false)"), "ENV-176"),
        ((RENDER, "  det.appendChild(code);\n  el.appendChild(det);", "  el.appendChild(code);\n  el.appendChild(det);"), "ENV-176"),
        ((RENDER, "for (const idx of cells) det.appendChild(codePre(data.cells[idx], opts));",
                  "for (const idx of cells) det.appendChild(codePre(data.cells[idx], opts)); det.appendChild(outputsFor(data.cells[first], opts));"), "ENV-176"),
        ((RENDER, "const template = cells.some((idx) => isTemplate(data.cells[idx]));", "const template = false;"), "ENV-176"),
        ((PRESENTER, "runControls: true,", "runControls: true, foldCode: true,"), "ENV-176"),
        ((CSS, "summary.code-toggle {", "button.code-toggle {"), "ENV-176.1"),
        ((CSS, "summary.code-toggle {\n  font-size: 0.82em;", "summary.code-toggle {\n  font-size: 0.82em;\n  padding: 0.25em 0.7em;\n  border: 1px solid var(--border);"), "ENV-176.1"),
        ((CSS, "summary.code-toggle:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }", ""), "ENV-176.1"),
        ((CSS, "summary.code-toggle {", "details.code-block:not([open]) .code { display: none; }\nsummary.code-toggle {"), "ENV-176.1"),
    ]
    for (idx, old, new), code in mutations:
        src = list(_sources())
        assert old in src[idx], (idx, old)
        src[idx] = src[idx].replace(old, new, 1)
        found = "\n".join(source_problems(*src))
        assert code in found, (code, old, found)


# ---------------------------------------------------------------- детектор страницы

FOLD_DETECTOR = r"""(() => {
  window.__env176 = () => {
    const app = document.getElementById('app');
    const P = [];
    const vis = (e) => (e.checkVisibility
      ? e.checkVisibility({ contentVisibilityAuto: true, visibilityProperty: true, opacityProperty: true })
      : e.getClientRects().length > 0);
    const inSolution = (e) => !!e.closest('details.solution, .practice-solution');
    const pres = Array.from(app.querySelectorAll('pre.code'));
    const singles = [], groups = [];
    let templates = 0, closedVisible = 0;
    pres.forEach((p, k) => {
      if (getComputedStyle(p).display === 'none' || p.closest('[hidden]')) P.push('DISPLAY_NONE:' + k);
      if (inSolution(p)) {
        if (p.closest('details.code-block')) P.push('CODE_DETAILS_IN_SOLUTION:' + k);
        return;
      }
      const d = p.closest('details');
      const hasMark = p.textContent.includes('ВАШ КОД');
      if (hasMark) templates += 1;
      // заготовка самостоятельной работы — в том же details, но блок открыт (группа с заготовкой — целиком)
      const tpl = hasMark || !!(d && d.textContent.includes('ВАШ КОД'));
      if (!d) {
        P.push(tpl ? 'TEMPLATE_NO_DETAILS:' + k : 'CODE_OUTSIDE_DETAILS:' + k);
        if (tpl && !vis(p)) P.push('TEMPLATE_HIDDEN:' + k);
        return;
      }
      if (!d.classList.contains('code-block')) P.push('DETAILS_NOT_CODE_BLOCK:' + k);
      const s = d.firstElementChild;
      if (!s || s.tagName !== 'SUMMARY' || !s.classList.contains('code-toggle')) { P.push('NO_SUMMARY:' + k); return; }
      if (tpl) {
        if (d.open !== true) P.push('TEMPLATE_FOLDED:' + k);  // заготовка видна всегда
        if (!vis(p)) P.push('TEMPLATE_HIDDEN:' + k);
      } else {
        if (d.open) P.push('OPEN_BY_DEFAULT:' + k);
        if (vis(p)) { P.push('CODE_VISIBLE:' + k); closedVisible += 1; }
      }
      if (!p.textContent.trim()) P.push('EMPTY_CODE:' + k);
      const t = s ? s.textContent : '';
      const single = /^Код · (\d+) (строка|строки|строк)$/.exec(t);
      const group = /^(Библиотеки|Функции|Функции визуализации|Код) · (\d+) (ячейка|ячейки|ячеек) · (\d+) (строка|строки|строк)$/.exec(t);
      if (!single && !group) P.push('SUMMARY_TEXT:' + k);
      const gd = d.parentElement.closest('.code-group');
      if (gd) {
        if (d.parentElement !== gd || !group || single) P.push('GROUP_STRUCTURE:' + k);
      } else {
        const cell = d.closest('.cell');
        if (!cell || !cell.hasAttribute('data-cell') || d.parentElement !== cell || !single) P.push('CELL_STRUCTURE:' + k);
        else singles.push({ i: Number(cell.getAttribute('data-cell')), n: Number(single[1]) });
      }
    });
    for (const gd of app.querySelectorAll('.code-group')) {
      const det = gd.querySelector(':scope > details.code-block');
      if (!det) { P.push('GROUP_WITHOUT_DETAILS'); continue; }
      const m = /^(.+) · (\d+) (ячейка|ячейки|ячеек) · (\d+) (строка|строки|строк)$/.exec(det.firstElementChild.textContent);
      if (!m) { P.push('GROUP_SUMMARY_TEXT'); continue; }
      const k = det.querySelectorAll(':scope > pre.code').length;
      if (Number(m[2]) !== k) P.push('GROUP_CELLS_COUNT:' + gd.getAttribute('data-group'));
      groups.push({ g: gd.getAttribute('data-group'), cells: k, n: Number(m[4]) });
      if (det.querySelectorAll(':scope > summary').length !== 1) P.push('GROUP_SUMMARY_COUNT');
    }
    for (const o of app.querySelectorAll('[data-cell-out]')) {
      const i = o.getAttribute('data-cell-out');
      if (o.closest('details.code-block')) P.push('OUTPUT_INSIDE_CODE_DETAILS:' + i);
      if (inSolution(o)) continue;  // вывод решения скрыт вместе с решением — не предмет свёртки кода
      if (!vis(o)) P.push('OUTPUT_HIDDEN:' + i);  // график .plotly дорисовывается позже (ENV-48) — высоту не проверяем
    }
    for (const m of app.querySelectorAll('.interactive-mark')) if (m.closest('details.code-block')) P.push('MARK_INSIDE_CODE_DETAILS');
    if (app.querySelector('button.code-toggle, .code-collapsed')) P.push('OLD_TOGGLE');
    return { problems: P, details: app.querySelectorAll('details.code-block').length, pres: pres.length,
             singles, groups, templates, closedVisible };
  };
  return true;
})()"""


# ---------------------------------------------------------------- ожидание по данным

def _manifest(built_site):
    return json.loads((built_site.out / "env" / "manifest.json").read_text(encoding="utf-8"))["lessons"]


def _lesson_data(built_site, lesson):
    return json.loads((built_site.out / "env" / lesson["data"]["path"]).read_text(encoding="utf-8"))


def _kinds(lesson, data):
    """Вид блока каждой ячейки чтения — как renderPracticeList/renderCellList: решение / самостоятельная / прочее."""
    plan = ((lesson.get("practice") or {}).get("plan")) or []
    checkpoints = {p["id"] for p in plan if p.get("kind") == "checkpoint"}

    def kind(c):
        if c.get("prole") in ("solution", "check", "discussion") or c.get("solution"):
            return "solution"
        if checkpoints and c.get("phase") in checkpoints:
            return "self"
        return "plain"
    return [kind(c) for c in data["cells"]]


def _lines(src):
    return len((src or "").split("\n"))


def _is_template(c):
    return c["type"] == "code" and TEMPLATE_MARK in (c.get("source") or "")


def _expected_blocks(lesson, data):
    """(число details.code-block, {i: lines} одиночных, {group: (cells, lines)}, число заготовок) по данным
    чтения: порядок делится на блоки по виду, внутри блока подряд идущие ячейки одной группы (> 1) — один
    блок, прочие code-ячейки (кроме hide и решения) — по одному. Заготовка «ВАШ КОД» (ячейка или группа
    с ней) даёт тот же блок, только открытый; решения — не блок кода."""
    kinds = _kinds(lesson, data)
    cells = data["cells"]
    idx = [i for i, c in enumerate(cells) if c.get("role") not in ("notes", "skip")]
    n, singles, groups, templates = 0, {}, {}, 0
    pos = 0
    while pos < len(idx):
        k = kinds[idx[pos]]
        j = pos
        while j < len(idx) and kinds[idx[j]] == k:
            j += 1
        run = idx[pos:j]
        pos = j
        if k == "solution":
            continue
        r = 0
        while r < len(run):
            c = cells[run[r]]
            g = c.get("group")
            if g and c["type"] == "code":
                s = r
                while s < len(run) and cells[run[s]].get("group") == g:
                    s += 1
                if s - r > 1:
                    block = [cells[run[q]] for q in range(r, s)]
                    n += 1
                    groups[g] = (len(block), sum(_lines(b["source"]) for b in block))
                    templates += sum(_is_template(b) for b in block)
                    r = s
                    continue
            if c["type"] == "code" and c.get("code") != "hide":
                n += 1
                singles[run[r]] = _lines(c["source"])
                templates += _is_template(c)
            r += 1
    return n, singles, groups, templates


# ---------------------------------------------------------------- стенд

@pytest.fixture(scope="module")
def browser():
    t26 = pytest.importorskip("test_ENV26")
    with t26._headless() as cdp:
        yield cdp


def _open(t26, cdp, origin, slug, theme, tag="env57b"):
    cdp.call("Emulation.setDeviceMetricsOverride",
             {"width": 1400, "height": 900, "deviceScaleFactor": 1, "mobile": False})
    # смена только #hash не перезагружает страницу, а read.js читает slug один раз — отдельный query за показ
    cdp.call("Page.navigate", {"url": f"{origin}/read.html?theme={theme}&{tag}={slug}#{slug}"})
    assert t26._wait(cdp, "document.readyState === 'complete' && document.querySelectorAll('#app .cell').length > 0"
                          " && !!document.querySelector('#app .read-progress')"
                          f" && performance.getEntriesByType('resource').some((e) => e.name.endsWith('/data/{slug}.json'))"
                          ), f"чтение {slug} не отрисовалось"
    t26._settle(cdp, seconds=0.3)
    assert t26._evaluate(cdp, FOLD_DETECTOR) is True


def _key(cdp, key, code, vk, text=""):
    base = {"key": key, "code": code, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk}
    cdp.call("Input.dispatchKeyEvent", dict(base, type="keyDown", text=text, unmodifiedText=text))
    cdp.call("Input.dispatchKeyEvent", dict(base, type="keyUp"))


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_env176_reading_code_folded(browser, built_site, theme):
    """24 занятия × тема: детектор страницы пуст; details.code-block столько, сколько кодовых блоков в данных;
    подписи сходятся со строками данных; код в DOM, но не видим; заготовки и выводы видимы; решение — после
    раскрытия, вложенных code-details в нём нет. Без браузера — skip."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    env_dir = built_site.out / "env"
    from test_L01_03 import _versioning_problems
    rel = "js/render.js"
    assert _versioning_problems(
        rel, (env_dir / rel).read_text(encoding="utf-8"), (ENV / rel).read_text(encoding="utf-8")) == []
    t26 = pytest.importorskip("test_ENV26")
    bad, facts = {}, {}
    with t26._static_server(env_dir) as origin:
        for lesson in _manifest(built_site):
            slug = lesson["slug"]
            if slug not in SLUGS:
                continue
            _open(t26, browser, origin, slug, theme)
            f = t26._evaluate(browser, "window.__env176()")
            data = _lesson_data(built_site, lesson)
            n, singles, groups, templates = _expected_blocks(lesson, data)
            problems = list(f["problems"])
            if f["details"] != n:
                problems.append(f"DETAILS_COUNT: в DOM {f['details']}, в данных {n}")
            got = {s["i"]: s["n"] for s in f["singles"]}
            if got != singles:
                problems.append(f"SINGLES: {got} != {singles}")
            got = {g["g"]: (g["cells"], g["n"]) for g in f["groups"]}
            if got != groups:
                problems.append(f"GROUPS: {got} != {groups}")
            if f["templates"] != templates:
                problems.append(f"TEMPLATES: в DOM {f['templates']}, в данных {templates}")
            if f["closedVisible"]:
                problems.append(f"CLOSED_CODE_VISIBLE: {f['closedVisible']}")
            if f["details"] == 0:
                problems.append("NO_CODE: в занятии нет кода — проверка пуста")
            facts[slug] = (f["details"], f["templates"], singles)
            if problems:
                bad[(slug, theme)] = problems[:6]
        assert bad == {}, bad
        # предусловие смысла: корпус большой, есть группы, заготовки и короткий код (≤ 3 строк)
        assert sum(v[0] for v in facts.values()) > 400, sum(v[0] for v in facts.values())
        assert sum(v[1] for v in facts.values()) > 20 and any(min(v[2].values()) <= 3 for v in facts.values())
        assert any(gs for _, _, gs, _ in (_expected_blocks(l, _lesson_data(built_site, l)) for l in _manifest(built_site) if l["slug"] in SLUGS))
        # решение практики (p7, без разметки ENV-08b — строится сразу): код появляется в открытом details.solution
        # и видим; вложенной code-details в решении нет; детектор по-прежнему пуст
        _open(t26, browser, origin, "p7", theme, tag="env57b-sol")
        assert t26._evaluate(browser, "document.querySelectorAll('#app details.solution').length") >= 1
        t26._evaluate(browser, "document.querySelector('#app details.solution > summary').click(); 0")
        assert t26._wait(browser, "document.querySelector('#app details.solution').open", 5)
        sol = t26._evaluate(browser, """(() => { const d = document.querySelector('#app details.solution'); const p = d.querySelector('pre.code');
          return { open: d.open, code: !!p, visible: p ? p.checkVisibility({contentVisibilityAuto: true}) : null,
                   nested: d.querySelectorAll('details.code-block').length }; })()""")
        assert sol["open"] and sol["code"] and sol["visible"] and sol["nested"] == 0, sol
        # заготовка «Решите сами» (p5, разметка ENV-08b): код с «ВАШ КОД» виден без клика
        _open(t26, browser, origin, "p5", theme, tag="env57b-self")
        self_vis = t26._evaluate(browser, """(() => Array.from(document.querySelectorAll('#app .self-block pre.code'))
          .map((p) => ({ tpl: p.textContent.includes('ВАШ КОД'), visible: p.checkVisibility({contentVisibilityAuto: true}) })))()""")
        assert self_vis and all(x["visible"] for x in self_vis if x["tpl"]), self_vis


def test_env176_detectors_are_red_in_page(browser, built_site):
    """Детектор страницы красный ровно на нарушение: всё раскрыто по умолчанию / нет сводки / вывод за details /
    display: none на pre.code / старая кнопка; сумма кодов == ожидаемой."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    t26 = pytest.importorskip("test_ENV26")
    env_dir = built_site.out / "env"
    with t26._static_server(env_dir) as origin:
        _open(t26, browser, origin, "l06", "light", tag="red")
        assert t26._evaluate(browser, "window.__env176().problems") == []
        codes = set()

        def plant(js, expected):
            t26._evaluate(browser, js)
            p = t26._evaluate(browser, "window.__env176().problems")
            assert any(x.startswith(expected) for x in p), (expected, p[:5])
            codes.update(x.split(":")[0] for x in p)
            return p

        p = plant("document.querySelectorAll('#app details.code-block').forEach((d) => { d.open = true; }); 0", "OPEN_BY_DEFAULT")
        assert all(x.startswith(("OPEN_BY_DEFAULT", "CODE_VISIBLE")) for x in p), p[:5]
        assert sum(x.startswith("OPEN_BY_DEFAULT") for x in p) >= 20
        plant("document.querySelector('#app details.code-block > summary').remove(); 0", "NO_SUMMARY")
        plant("(() => { const o = document.querySelector('#app [data-cell-out]'); document.querySelector('#app details.code-block').appendChild(o); return 0; })()",
              "OUTPUT_INSIDE_CODE_DETAILS")
        plant("(() => { const s = document.createElement('style'); s.id = '__env57b'; s.textContent = '#app details.code-block > pre.code { display: none; }'; document.head.appendChild(s); return 0; })()",
              "DISPLAY_NONE")
        plant("(() => { const b = document.createElement('button'); b.className = 'code-toggle'; document.querySelector('#app').appendChild(b); return 0; })()",
              "OLD_TOGGLE")
        assert codes == {"OPEN_BY_DEFAULT", "CODE_VISIBLE", "NO_SUMMARY", "OUTPUT_INSIDE_CODE_DETAILS", "DISPLAY_NONE", "OLD_TOGGLE"}, codes


def test_env176_toggle_persists(browser, built_site):
    """Клик по сводке кода l06 → lectorium.reveal.v1[l06][i] = true; после перезагрузки блок раскрыт; повторный
    клик → false и после перезагрузки закрыт. Дефолтное состояние в reveal не пишется."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    t26 = pytest.importorskip("test_ENV26")
    env_dir = built_site.out / "env"
    lesson = next(l for l in _manifest(built_site) if l["slug"] == "l06")
    data = _lesson_data(built_site, lesson)
    i = next(c["i"] for c in data["cells"] if c["type"] == "code" and not c.get("group") and c.get("code") == "show")
    sel = f"#cell-{i} > details.code-block"
    with t26._static_server(env_dir) as origin:
        _open(t26, browser, origin, "l06", "light", tag="a")
        assert t26._evaluate(browser, f"localStorage.getItem('{REVEAL_KEY}')") is None  # дефолт не пишется
        assert not t26._evaluate(browser, f"document.querySelector('{sel}').open")
        t26._evaluate(browser, f"document.querySelector('{sel} > summary.code-toggle').click(); 0")
        assert t26._wait(browser, f"document.querySelector('{sel}').open", 5)
        stored = t26._evaluate(browser, f"localStorage.getItem('{REVEAL_KEY}')")
        assert json.loads(stored)["l06"][str(i)] is True, stored
        _open(t26, browser, origin, "l06", "light", tag="b")
        assert t26._evaluate(browser, f"document.querySelector('{sel}').open"), "раскрытие не пережило перезагрузку"
        assert t26._evaluate(browser, f"document.querySelector('{sel} > pre.code').checkVisibility({{contentVisibilityAuto: true}})")
        t26._evaluate(browser, f"document.querySelector('{sel} > summary.code-toggle').click(); 0")
        assert t26._wait(browser, f"!document.querySelector('{sel}').open", 5)
        _open(t26, browser, origin, "l06", "light", tag="c")
        assert not t26._evaluate(browser, f"document.querySelector('{sel}').open"), "закрытие не пережило перезагрузку"
        assert json.loads(t26._evaluate(browser, f"localStorage.getItem('{REVEAL_KEY}')"))["l06"][str(i)] is False


def test_env176_presenter_default_kept(browser, built_site):
    """presenter.html#l10 без ядра: короткий код (≤ LONG_CODE_LINES) раскрыт, длинный, группы и `collapse`
    закрыты — дефолт ведущего прежний; сводки те же, кнопок нет."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    t26 = pytest.importorskip("test_ENV26")
    env_dir = built_site.out / "env"
    lesson = next(l for l in _manifest(built_site) if l["slug"] == "l10")
    data = _lesson_data(built_site, lesson)
    collapse = {c["i"] for c in data["cells"] if c["type"] == "code" and c.get("code") == "collapse"}
    assert len(collapse) == 2
    with t26._static_server(env_dir) as origin:
        browser.call("Page.navigate", {"url": f"{origin}/presenter.html?theme=light&env57b=1#l10"})
        assert t26._wait(browser, "/^\\d+ \\/ \\d+$/.test((document.getElementById('counter') || {}).textContent || '')"
                                   " && document.querySelectorAll('#stage .slide-title, #stage .cell').length > 0", 60), \
            "сцена ведущего не отрисовалась"
        total = t26._evaluate(browser, "document.getElementById('counter').textContent.split('/')[1].trim()")
        seen = {}
        for _ in range(120):
            for r in t26._evaluate(browser, """(() => Array.from(document.querySelectorAll('#stage details.code-block')).map((d) => ({
              open: d.open, sum: d.firstElementChild.textContent, button: !!d.querySelector('button'),
              cell: d.closest('.cell') ? Number(d.closest('.cell').getAttribute('data-cell')) : null })))()"""):
                seen[(r["cell"], r["sum"])] = r
            if t26._evaluate(browser, "document.getElementById('counter').textContent.split('/')[0].trim()") == total:
                break
            _key(browser, "ArrowRight", "ArrowRight", 39)
            time.sleep(0.12)
        assert seen, "на слайдах l10 нет кода — проверка пуста"
        assert any(r["open"] for r in seen.values()) and any(not r["open"] for r in seen.values()), seen
        for r in seen.values():
            n = int(re.search(r"· (\d+) строк", r["sum"]).group(1))
            assert re.search(SUMMARY_RE, r["sum"]), r["sum"]
            assert r["open"] == (n <= LONG_CODE_LINES and r["cell"] not in collapse), r  # дефолт ведущего
            assert not r["button"], r
        for i in collapse:
            r = next((x for x in seen.values() if x["cell"] == i), None)
            assert r is not None and not r["open"], (i, "collapse-ячейка на слайде не найдена или раскрыта")


def test_env176_1_keyboard_and_no_display_none(browser, built_site):
    """ENV-176.1: сводка в порядке Tab (tabIndex 0, display list-item), настоящие Enter/Space переключают
    details и пишутся в reveal; контур фокуса 2px; у кода нет display: none (детектор страницы)."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    t26 = pytest.importorskip("test_ENV26")
    env_dir = built_site.out / "env"
    with t26._static_server(env_dir) as origin:
        _open(t26, browser, origin, "l06", "light", tag="kb")
        assert t26._evaluate(browser, "window.__env176().problems") == []
        info = t26._evaluate(browser, """(() => { const s = document.querySelector('#app details.code-block > summary.code-toggle');
          const order = Array.from(document.querySelectorAll('a[href], button, input, select, textarea, summary, [tabindex]'));
          s.focus();
          return { active: document.activeElement === s, tabIndex: s.tabIndex, display: getComputedStyle(s).display,
                   inTabOrder: order.includes(s), fontSize: getComputedStyle(s).fontSize, color: getComputedStyle(s).color,
                   open: s.parentElement.open, i: s.parentElement.closest('.cell').getAttribute('data-cell') }; })()""")
        assert info["active"] and info["inTabOrder"] and info["tabIndex"] == 0 and info["display"] == "list-item", info
        assert abs(float(info["fontSize"][:-2]) - 0.82 * 16.8) < 0.3, info["fontSize"]  # 0.82em от кегля чтения 16.8 px
        i = info["i"]
        reveal_js = "(JSON.parse(localStorage.getItem('%s') || '{}').l06 || {})" % REVEAL_KEY
        # быстрое двойное переключение (Enter, Space подряд): Chrome сливает оба toggle-события в одно с
        # конечным состоянием == исходному; запись reveal обязана состояться (false), иначе состояние потеряно
        _key(browser, "Enter", "Enter", 13, "\r")
        _key(browser, " ", "Space", 32, " ")
        time.sleep(0.4)
        assert not t26._evaluate(browser, "document.querySelector('#app details.code-block').open")
        assert t26._wait(browser, f"({reveal_js})['{i}'] === false", 3), "быстрое двойное переключение потеряло состояние"
        # по одному: Enter раскрывает и пишет true, Space закрывает и пишет false
        _key(browser, "Enter", "Enter", 13, "\r")
        assert t26._wait(browser, "document.querySelector('#app details.code-block').open", 5), "Enter не раскрыл код"
        assert t26._wait(browser, f"({reveal_js})['{i}'] === true", 3), "Enter не сохранил раскрытие"
        _key(browser, " ", "Space", 32, " ")
        assert t26._wait(browser, "!document.querySelector('#app details.code-block').open", 5), "Space не закрыл код"
        assert t26._wait(browser, f"({reveal_js})['{i}'] === false", 5), \
            "переключение с клавиатуры не сохранено в reveal"
        focus = t26._evaluate(browser, """(() => { const a = document.activeElement; const s = getComputedStyle(a);
          return { tag: a.tagName, cls: a.className, outline: s.outlineStyle + ' ' + s.outlineWidth + ' ' + s.outlineColor,
                   open: a.parentElement.open }; })()""")
        # фокус остался на сводке после Space; фокус с клавиатуры виден (:focus-visible → 2px --accent)
        assert focus["tag"] == "SUMMARY" and focus["cls"] == "code-toggle" and focus["open"] is False, focus
        assert focus["outline"].startswith("solid 2px"), focus
        assert t26._evaluate(browser, "window.__env176().problems") == []
