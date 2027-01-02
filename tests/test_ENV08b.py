"""ENV-08b — практики в режиме чтения: подсветка самостоятельной работы и скрытое решение.

Постановка — решение заказчика (2026-12-11), бриф ведущего: «Для практик должен быть тот же режим
просмотра, только визуально надо подсветить блоки, которые требуют самостоятельного решения, а также
скрыть предлагаемое решение (не только код, но и графики и объяснения, чтобы не было подсказок)».
Роли ячеек — specs/ENV-08.md §B (metadata.practice ноутбука); вырезаемое из student-версии — ENV-27.

Как это определено в чтении (env/js/read.js, env/js/render.js):
  * практика — lesson.practice манифеста (ноутбук с metadata.practice); точки — фазы kind=checkpoint
    его плана; у лекций и неразмеченных практик practice нет — рендер идёт прежним режимом;
  * решение — ячейка с ролью solution/check/discussion либо тегом `solution` (то, что вырезано из
    student-версии); подряд идущие ячейки решения — один скрытый блок;
  * самостоятельная работа — остальные ячейки фазы-точки (условие, заголовок точки, заготовка
    «ВАШ КОД»): полоса слева и метка «Решите сами».

Инварианты
  решение скрыто по умолчанию целиком — до раскрытия в странице нет ни кода, ни выводов (картинки,
      iframe, stream), ни текста решения; заголовки решения не попадают в оглавление;
  один контрол на группу («Показать решение» + подпись «решение скрыто — откройте, когда закончите»),
      раскрытие показывает сохранённые данные бандла и переживает смену темы; 0 запросов к ядру (ENV-104);
  у каждого блока самостоятельной работы — метка «Решите сами», цвет — акцент палитры в обеих темах;
  лекция и неразмеченная практика читаются как раньше: ни меток, ни скрытых блоков практики;
  детектор красный, если решение снова видно (режим практики выключен либо решение раскрыто и
      построено по умолчанию).

Нумерация инвариантов — ревизия 3 спеки (решение формана, «ENV-08 · Решения по ревизии 2 спеки»)
  ENV-113  блок самостоятельной работы определяется фазой-точкой (kind: checkpoint), а не ролью task;
           режим практики включается только по lesson.practice манифеста (metadata.practice ноутбука);
           phase и prole ячеек данных бандла равны cell_phase и cell_prole analyze_practice;
  ENV-114  решение скрыто целиком: код, выводы (включая изображения и HTML-вывод), markdown;
  ENV-115  тело решения строится при раскрытии, до этого пустое;
  ENV-116  один контрол на группу с предупреждающей подписью;
  ENV-117  0 обращений к ядру на странице практики;
  ENV-124  заголовки решения не попадают в оглавление;
  ENV-125  лекция и неразмеченная практика читаются прежним режимом;
  ENV-126  детектор сокрытия и подсветки: practice_problems / lecture_problems — чистые функции над
           снимком страницы — красный, если решение снова видно или раскрыто по умолчанию, заголовок
           решения попал в оглавление, у блока работы нет метки, у контрола нет подписи, на лекции
           есть метки практики.
  Имя теста перечисляет инварианты, чьи проверки есть внутри него; тесты детектора названы по ENV-126,
  а красный на мутации — отрицательный контроль того инварианта, который эта мутация ломает.

Исполняемая часть — headless-браузер по CDP (хелперы tests/test_ENV26.py, stdlib); без браузера — skip.
"""
import base64
import functools
import http.server
import importlib.util
import json
import os
import re
import socket
import threading
import urllib.parse
from contextlib import contextmanager
from pathlib import Path

import pytest

from exec_helpers import ROOT
from test_ENV26 import THEME_TO, _evaluate, _headless, _settle, _wait, kernel_requests

ENV = ROOT / "env"
PRACTICE = "p6"        # PLAN-REG: кластерная практика — П6 (p6); p5 — Байесовские (/3)
SOLUTION_ROLES = ("solution", "check", "discussion")
LABEL = "Решите сами"
TOGGLE_CLOSED = "Показать решение"
TOGGLE_OPEN = "Скрыть решение"
NOTE = "решение скрыто — откройте, когда закончите"
BUILT_KINDS = ("code", "img", "iframe", "stream", "markdown")


def _load(name, relpath):
    spec = importlib.util.spec_from_file_location(name, str(ROOT / relpath))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


practice = _load("env_practice_08b", "env/practice.py")


# ---------------------------------------------------------------- ожидания из данных (один источник правды)

def _hidden(cell):
    """Ячейка скрытого решения практики — тот же признак, что practiceSolutionCell в env/js/render.js."""
    return cell.get("prole") in SOLUTION_ROLES or bool(cell.get("solution"))


def _runs(indices, pred):
    """Блоки подряд идущих индексов, удовлетворяющих pred."""
    out, cur = [], []
    for i in indices:
        if pred(i):
            cur.append(i)
        else:
            if cur:
                out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def _expectations(data, plan):
    """Ожидаемая раскладка практики из данных бандла: скрытые блоки решения и блоки самостоятельной работы."""
    cells = data["cells"]
    checkpoints = [p["id"] for p in plan if p["kind"] == "checkpoint"]
    shown = [i for i, c in enumerate(cells) if c.get("role") not in ("notes", "skip")]

    def is_self(i):
        return not _hidden(cells[i]) and cells[i].get("phase") in checkpoints

    return {
        "checkpoints": checkpoints,
        "hidden": [i for i in shown if _hidden(cells[i])],
        "solutions": _runs(shown, lambda i: _hidden(cells[i])),
        "self": _runs(shown, is_self),
        "visibleCode": sum(1 for i in shown if not _hidden(cells[i]) and cells[i]["type"] == "code"),
    }


def _clean_md(line):
    s = re.sub(r"^\s{0,3}#{1,6}\s+", "", line.strip())
    s = re.sub(r"^(?:[-*+]\s+|•\s+)", "", s)
    return re.sub(r"[*`]", "", s).strip()


def _markers(data, hidden):
    """По одной приметной строке на ячейку решения — из её вывода, кода или текста.

    Берётся та строка, что видна после раскрытия (позитивный контроль — в тесте), поэтому до раскрытия
    её нет в видимом тексте страницы.
    """
    out = {}
    for i in hidden:
        c = data["cells"][i]
        cands = []
        for o in c.get("outputs", []):
            for ln in (o.get("text") or "").splitlines():
                if len(ln.strip()) >= 15:
                    cands.append(ln.strip())
        for ln in (c.get("source") or "").splitlines():
            s = ln.strip()
            if c["type"] == "code" and len(s) >= 20:
                cands.append(s)
            if (c["type"] == "markdown" and "$" not in s and not s.startswith(("|", "<", "!["))
                    and len(_clean_md(s)) >= 30):
                md = _clean_md(s)
                if s.startswith("**") and ". " in md:
                    md = md.split(". ", 1)[1].strip()      # innerText ставит перевод строки после <strong>
                if len(md) >= 30:
                    cands.append(md)
        if cands:
            out[i] = cands[0]
    return out


def _practice_pages(site):
    """({slug: (lesson, data, ожидания, приметы)}, manifest) по бандлу — только занятия с lesson.practice."""
    env_dir = site.out / "env"
    manifest = json.loads((env_dir / "manifest.json").read_text(encoding="utf-8"))
    pages = {}
    for lesson in manifest["lessons"]:
        if not lesson.get("practice"):
            continue
        data = json.loads((env_dir / "data" / f"{lesson['slug']}.json").read_text(encoding="utf-8"))
        exp = _expectations(data, lesson["practice"]["plan"])
        pages[lesson["slug"]] = (lesson, data, exp, _markers(data, exp["hidden"]))
    return pages, manifest


# ---------------------------------------------------------------- детектор (чистая функция над снимком страницы)

def _ids(cells):
    return [int(c["id"][5:]) for c in cells if c.get("id", "").startswith("cell-")]


def practice_problems(facts, exp=None, markers=()):
    """Что выдаёт решение практики до раскрытия или не подсвечивает самостоятельную работу.

    facts — снимок FACTS страницы по умолчанию; exp и markers — ожидания из данных бандла. Пусто — инвариант.
    """
    p = []
    if not facts["practiceClass"]:
        p.append("режим практики не включён: #app без класса practice")
    if not facts["solutions"]:
        p.append("нет скрытых блоков решения")
    if not facts["selfBlocks"]:
        p.append("нет подсвеченных блоков самостоятельной работы")
    for s in facts["solutions"]:
        what = f"блок решения [{s['cells']}]"
        if s["open"]:
            p.append(f"{what} раскрыт по умолчанию")
        built = {k: s[k] for k in BUILT_KINDS if s[k]}
        if built:
            p.append(f"{what} построен до раскрытия: {built}")
        if s["toggle"] != TOGGLE_CLOSED:
            p.append(f"{what}: контрол {s['toggle']!r} вместо «{TOGGLE_CLOSED}»")
        if s["note"] != NOTE or not s["noteShown"]:
            p.append(f"{what}: подпись-предупреждение {s['note']!r} (видна: {s['noteShown']})")
    for t in facts["selfLabels"]:
        if t != LABEL:
            p.append(f"метка самостоятельной работы {t!r} вместо «{LABEL}»")
    for b in facts["selfBlocks"]:
        if len(b["labels"]) != 1:
            p.append(f"блок работы в фазе {b['phase']}: меток {len(b['labels'])}")
    for m in markers:
        if m in facts["text"]:
            p.append(f"текст решения виден до раскрытия: {m!r}")
    if exp is not None:
        hidden = set(exp["hidden"])
        got = [[int(i) for i in s["cells"].split(",")] for s in facts["solutions"]]
        if got != exp["solutions"]:
            p.append(f"скрытые блоки {got} != ожидаемым {exp['solutions']}")
        got_self = [_ids(b["cells"]) for b in facts["selfBlocks"]]
        if got_self != exp["self"]:
            p.append(f"блоки самостоятельной работы {got_self} != ожидаемым {exp['self']}")
        if facts["codeBlocks"] != exp["visibleCode"]:
            p.append(f"видимых блоков кода {facts['codeBlocks']} != {exp['visibleCode']} (без решений)")
        leaks = sorted(hidden & set(_ids(facts["cells"])))
        if leaks:
            p.append(f"ячейки решения отрисованы как обычные: {leaks}")
        in_self = sorted(hidden & {i for run in got_self for i in run})
        if in_self:
            p.append(f"ячейки решения попали в блоки самостоятельной работы: {in_self}")
        toc_ids = {int(t.split(" ", 1)[0][5:]) for t in facts["toc"] if t.startswith("cell-")}
        if toc_ids & hidden:
            p.append(f"заголовки решения в оглавлении: {sorted(toc_ids & hidden)}")
        for m in exp.get("keepMarkers", ()):
            if m not in facts["text"]:
                p.append(f"условие задачи пропало из страницы: {m!r}")
    return p


def lecture_problems(facts, slug, with_solutions):
    """Лекция и неразмеченная практика читаются как раньше: ни меток, ни скрытых блоков практики."""
    p = []
    if facts["practiceClass"]:
        p.append(f"{slug}: режим практики включён без metadata.practice")
    if facts["solutions"]:
        p.append(f"{slug}: есть скрытые блоки решения практики")
    if facts["selfBlocks"] or facts["selfLabels"]:
        p.append(f"{slug}: есть метки самостоятельной работы")
    if with_solutions and not facts["lectureSolutions"]:
        p.append(f"{slug}: пропали свёрнутые решения (<details class=solution>)")
    if any(facts["lectureSolutions"]):
        p.append(f"{slug}: решения раскрыты по умолчанию")
    return p


# ---------------------------------------------------------------- снимок страницы (headless, CDP)

FACTS = r"""(() => {
  const app = document.getElementById('app');
  const q = (root, sel) => Array.from(root.querySelectorAll(sel));
  const txt = (el) => (el ? el.textContent.replace(/\s+/g, ' ').trim() : null);
  const cssVar = (name) => {
    const d = document.createElement('div');
    d.style.color = 'var(' + name + ')';
    document.body.appendChild(d);
    const v = getComputedStyle(d).color;
    d.remove();
    return v;
  };
  const cs = (el, prop) => (el ? getComputedStyle(el)[prop] : null);
  const label = document.querySelector('.self-label');
  const block = document.querySelector('.self-block');
  const sols = q(app, 'details.practice-solution');
  const rect = (el) => {
    if (!el) return null;
    const r = el.getBoundingClientRect();
    return [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)];
  };
  return {
    practiceClass: app.classList.contains('practice'),
    solutions: q(app, 'details.practice-solution').map((d) => {
      const note = d.querySelector('.solution-note');
      return {
        cells: d.getAttribute('data-cells'), open: d.open,
        toggle: txt(d.querySelector('.solution-toggle')), note: txt(note),
        noteShown: !!note && getComputedStyle(note).display !== 'none',
        code: d.querySelectorAll('.solution-body > pre.code').length, img: d.querySelectorAll('img').length,
        iframe: d.querySelectorAll('iframe').length,
        stream: d.querySelectorAll('pre.stream, pre.output').length,
        markdown: d.querySelectorAll('.solution-body > .markdown').length,
      };
    }),
    selfBlocks: q(app, '.self-block').map((b) => ({
      phase: b.getAttribute('data-phase'),
      labels: q(b, '.self-label').map(txt),
      cells: q(b, ':scope > .cell').map((c) => ({ id: c.id, type: c.className })),
      bar: cs(b, 'borderLeftWidth') + ' ' + cs(b, 'borderLeftStyle') + ' ' + cs(b, 'borderLeftColor'),
    })),
    selfLabels: q(app, '.self-label').map(txt),
    cells: q(app, '.cell').map((c) => ({ id: c.id })),
    lectureSolutions: q(app, 'details.solution:not(.practice-solution)').map((d) => d.open),
    toc: q(document, '#toc a').map((a) => a.getAttribute('href').slice(1) + ' ' + txt(a)),
    colors: {
      accent: cssVar('--accent'), accentSoft: cssVar('--accent-soft'),
      labelColor: cs(label, 'color'), labelBg: cs(label, 'backgroundColor'),
    },
    theme: document.documentElement.getAttribute('data-theme'),
    // Геометрия первого блока работы и первого контрола: [left, top, width, height] — метка внутри блока.
    geom: {
      block: block ? [block, document.querySelector('.self-block .self-label')].map(rect) : null,
      control: sols.length ? rect(sols[0].querySelector('summary')) : null,
      overflowX: document.documentElement.scrollWidth > document.documentElement.clientWidth,
    },
    text: document.body.innerText,
    images: q(app, 'img').length,
    iframes: q(app, 'iframe').length,
    codeBlocks: q(app, 'pre.code').filter((p) => !p.closest('.practice-solution')).length,
  };
})()"""

FRAGMENTS = r"""(() => {
  const cut = (el, n) => (el ? el.outerHTML.replace(/\s+/g, ' ').slice(0, n) : null);
  const first = document.querySelector('details.practice-solution');
  return {
    self: cut(document.querySelector('.self-block'), 1800),
    solution_closed: first && !first.open ? cut(first, 700) : null,
    solution_open: first && first.open ? cut(first, 2600) : null,
  };
})()"""

CLICK_SUMMARY = ("(() => { const d = document.querySelectorAll('details.practice-solution')[%d];"
                 " d.querySelector('summary').click(); return d.open; })()")
OPEN_NESTED = ("(() => { document.querySelectorAll('.practice-solution details').forEach((d) => { d.open = true; });"
               " return document.querySelectorAll('.practice-solution details[open]').length; })()")
SRCDOC = "(() => { const f = document.querySelector('.practice-solution iframe'); return f ? f.getAttribute('srcdoc') : null; })()"
SCROLL_TO = "(() => { document.getElementById(%s).scrollIntoView({ block: 'start' }); window.scrollBy(0, -24); })()"


@contextmanager
def _static_server(directory, overrides=None):
    """Статика каталога бандла; пути из overrides ({url-путь: файл}) отдаются из указанных файлов."""
    files = {k: str(Path(v)) for k, v in (overrides or {}).items()}

    class Handler(http.server.SimpleHTTPRequestHandler):
        def translate_path(self, path):
            rel = urllib.parse.urlsplit(path).path.lstrip("/")
            if rel in files:
                return files[rel]
            return super().translate_path(path)

        def log_message(self, *args):
            pass

    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Handler, directory=str(directory)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        httpd.shutdown()
        httpd.server_close()


@pytest.fixture(scope="module")
def browser():
    """Один headless-браузер на модуль; без браузера использующие его тесты пропускаются."""
    with _headless() as cdp:
        yield cdp


def _open(cdp, origin, slug):
    """Загружает read.html#<slug> отдельной навигацией (новый источник — чистое состояние раскрытий)."""
    cdp.call("Page.navigate", {"url": "about:blank"})
    assert _wait(cdp, "location.href === 'about:blank'"), "страница не освободилась"
    cdp.call("Page.navigate", {"url": f"{origin}/read.html#{slug}"})
    assert _wait(cdp, "document.readyState === 'complete' && document.querySelectorAll('#app .cell').length > 0"), \
        "страница чтения не отрисовалась"
    _settle(cdp)


def _dump(cdp, name, anchor=None, **extra):
    """DOM-фрагменты и скриншот (с элемента anchor вверху экрана) в ENV08B_SHOTS_DIR — для отчёта;
    без переменной ничего не пишет и не листает."""
    out = os.environ.get("ENV08B_SHOTS_DIR")
    if not out:
        return
    Path(out).mkdir(parents=True, exist_ok=True)
    if anchor:
        _evaluate(cdp, SCROLL_TO % json.dumps(anchor))
    frags = _evaluate(cdp, FRAGMENTS)
    frags.update(extra)
    (Path(out) / (name + ".json")).write_text(json.dumps(frags, ensure_ascii=False, indent=1), encoding="utf-8")
    shot = cdp.call("Page.captureScreenshot", {"format": "png"}, timeout=60)
    (Path(out) / (name + ".png")).write_bytes(base64.b64decode(shot["data"]))


# ---------------------------------------------------------------- структура и данные

def test_env113_practice_mode_follows_metadata_practice(built_site):
    """Режим практики включается только там, где есть metadata.practice: lesson.practice манифеста
    есть ровно у ноутбуков с такой разметкой; скрытое решение = вырезанное из student-версии (ENV-27)."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    pages, manifest = _practice_pages(built_site)
    assert pages, "в бандле нет ни одной размеченной практики"
    for lesson in manifest["lessons"]:
        nb = json.loads((ROOT / lesson["folder"] / lesson["notebook"]["name"]).read_text(encoding="utf-8"))
        marked = any(isinstance(c.get("metadata", {}).get("practice"), dict) for c in nb["cells"])
        assert bool(lesson.get("practice")) == marked, lesson["slug"]
        if not marked:
            continue
        _, data, exp, _ = pages[lesson["slug"]]
        analysis = practice.analyze_practice(nb)
        assert exp["hidden"] == analysis["removed"], "скрытое в чтении расходится с вырезанным из student-версии"
        # ENV-113 (данные): фаза и роль каждой ячейки бандла — из analyze_practice (у открывателей роли нет).
        assert [c.get("phase") for c in data["cells"]] == analysis["cell_phase"]
        assert [c.get("prole") for c in data["cells"]] == analysis["cell_prole"], \
            "prole ячеек данных бандла расходится с cell_prole analyze_practice"
        assert [p["id"] for p in lesson["practice"]["plan"] if p["kind"] == "checkpoint"] == exp["checkpoints"]
        assert set(exp["hidden"]) <= {i for i, c in enumerate(data["cells"]) if c.get("phase") in exp["checkpoints"]}
        assert exp["solutions"] and exp["self"], "нет ни решений, ни самостоятельной работы"


def test_env113_env114_env115_env116_env124_sources_gate_practice_mode_in_render(built_site):
    """Структура (исходники): чтение включает режим практики по lesson.practice, точки — фазы плана,
    блок работы — не-решение фазы-точки (ENV-113); скрыто — ячейки solution/check/discussion или с тегом
    solution (ENV-114); тело решения строится при раскрытии (ENV-115); один контрол с подписью (ENV-116);
    buildToc пропускает ячейки решения — заголовков решения нет в оглавлении (ENV-124); бандл несёт те же
    файлы; стили — из палитры темы."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    env_dir = built_site.out / "env"
    rjs = (ENV / "js" / "read.js").read_text(encoding="utf-8")
    render = (ENV / "js" / "render.js").read_text(encoding="utf-8")
    css = (ENV / "css" / "app.css").read_text(encoding="utf-8")
    from test_L01_03 import _versioning_problems
    for rel in ("js/read.js", "js/render.js", "css/app.css"):
        bundle = (env_dir / rel).read_text(encoding="utf-8")
        assert _versioning_problems(rel, bundle, (ENV / rel).read_text(encoding="utf-8")) == [], rel

    def fn(src, head):
        body = src[src.index(head):]
        return body[:body.index("\n}\n")]

    # Чтение: практика = lesson.practice манифеста; точки — фазы kind=checkpoint; лекции — прежний режим.
    assert "practice = practiceOpt(lesson);" in rjs
    opt = fn(rjs, "function practiceOpt(item)")
    assert "item.practice && item.practice.plan" in opt and "p.kind === 'checkpoint'" in opt
    assert "return checkpoints.length ? { checkpoints } : null;" in opt
    assert "practice, // ENV-08b: null у лекции" in fn(rjs, "function renderOpts()")
    assert "if (practice && practiceSolutionCell(cell)) continue;" in fn(rjs, "function buildToc(data)")

    # Рендер: режим практики — только по opts.practice, прежде цикла лекции в renderCellList.
    lst = render[render.index("export function renderCellList("):]
    gate = lst.index("if (opts.practice) {")
    assert gate < lst.index("if (cell.solution) {") and "renderPracticeList(container, data, indices," in lst[gate:gate + 300]
    assert "PRACTICE_SOLUTION_ROLES = ['solution', 'check', 'discussion'];" in render
    assert "PRACTICE_SOLUTION_ROLES.indexOf(cell.prole) >= 0 || !!cell.solution" in fn(render, "export function practiceSolutionCell(cell)")
    self_cell = fn(render, "function practiceSelfCell(cell, practice)")
    assert "!practiceSolutionCell(cell) && practice.checkpoints.indexOf(cell.phase) >= 0" in self_cell
    # Содержимое решения строится при раскрытии; состояние — общий reveal.
    sol = fn(render, "function renderPracticeSolution(el, data, cells, opts)")
    assert "sum.addEventListener('click', build);" in sol and "if (det.open) build();" in sol
    assert "if (opts.reveal && opts.reveal[key] !== undefined) det.open = !!opts.reveal[key];" in sol
    assert "if (opts.onToggle) opts.onToggle(key, det.open);" in sol
    assert "'решение скрыто — откройте, когда закончите'" in sol
    assert "'Решите сами'" in fn(render, "function renderPracticeList(container, data, indices, opts)")
    # Группа кода не пересекает вид блока: заготовка и проверка одной группы сборки расходятся по видам.
    assert "while (j < cells.length && data.cells[cells[j]].group === cell.group)" in fn(render, "function renderPlainRun(el, data, cells, opts)")

    # Стили: полоса и метка — акцент палитры темы.
    block = css[css.index(".self-block {"):]
    assert "border-left: 3px solid var(--accent);" in block[:block.index("}\n")]
    lab = css[css.index(".self-label {"):]
    lab = lab[:lab.index("}\n")]
    assert "background: var(--accent-soft);" in lab and "color: var(--accent);" in lab
    assert ".practice-solution[open] .solution-note { display: none; }" in css


def test_env126_detector_is_red_without_browser():
    """ENV-126: детектор красный на снимке прежнего чтения практики (решения на виду, меток нет —
    отрицательный контроль ENV-113 и ENV-114) и на регрессии «решение построено и раскрыто по
    умолчанию» (ENV-115); блок работы без метки или с иной меткой — ENV-113, контрол без подписи —
    ENV-116; заголовок ячейки решения в оглавлении — ENV-124 (ровно одно сообщение, исходный стенд
    зелёный); метки практики на лекции — красный у lecture_problems (ENV-125). На верных снимках — зелёный."""
    exp = {"checkpoints": ["K1"], "hidden": [2, 3], "solutions": [[2, 3]], "self": [[0, 1]], "visibleCode": 1, "keepMarkers": []}
    text = "условие задачи\n# ВАШ КОД"

    def facts(**over):
        f = {"practiceClass": True, "text": text, "codeBlocks": 1,
             "solutions": [{"cells": "2,3", "open": False, "toggle": TOGGLE_CLOSED, "note": NOTE, "noteShown": True,
                            "code": 0, "img": 0, "iframe": 0, "stream": 0, "markdown": 0}],
             "selfBlocks": [{"phase": "K1", "labels": [LABEL], "cells": [{"id": "cell-0"}, {"id": "cell-1"}]}],
             "selfLabels": [LABEL], "cells": [{"id": "cell-0"}, {"id": "cell-1"}], "toc": ["cell-0 Условие"],
                 "lectureSolutions": [], "geom": None}
        f.update(over)
        return f

    assert practice_problems(facts(), exp, ["решение задачи"]) == []
    old = facts(practiceClass=False, text=text + "\nрешение задачи", solutions=[], selfBlocks=[], selfLabels=[],
                cells=[{"id": "cell-0"}, {"id": "cell-1"}, {"id": "cell-2"}, {"id": "cell-3"}], codeBlocks=3)
    found = "\n".join(practice_problems(old, exp, ["решение задачи"]))
    for token in ("режим практики не включён", "нет скрытых блоков решения", "нет подсвеченных блоков самостоятельной работы",
                  "текст решения виден до раскрытия", "ячейки решения отрисованы как обычные: [2, 3]"):
        assert token in found, (token, found)
    eager = facts(solutions=[{"cells": "2,3", "open": True, "toggle": TOGGLE_OPEN, "note": NOTE, "noteShown": False,
                              "code": 2, "img": 1, "iframe": 0, "stream": 1, "markdown": 1}])
    found = "\n".join(practice_problems(eager, exp))
    for token in ("раскрыт по умолчанию", "построен до раскрытия: {'code': 2, 'img': 1, 'stream': 1, 'markdown': 1}"):
        assert token in found, (token, found)
    unlabelled = facts(selfBlocks=[{"phase": "K1", "labels": [], "cells": [{"id": "cell-0"}, {"id": "cell-1"}]}], selfLabels=[])
    assert "блок работы в фазе K1: меток 0" in practice_problems(unlabelled, exp)
    wrong = facts(selfBlocks=[{"phase": "K1", "labels": ["Решение"], "cells": [{"id": "cell-0"}, {"id": "cell-1"}]}],
                  selfLabels=["Решение"])
    assert "метка самостоятельной работы 'Решение' вместо «Решите сами»" in practice_problems(wrong, exp)
    no_note = facts(solutions=[dict(facts()["solutions"][0], noteShown=False)])
    assert any("подпись-предупреждение" in x for x in practice_problems(no_note, exp))
    # ENV-124 (отрицательный контроль): в оглавление попал заголовок ячейки решения — детектор красен ровно
    # этим сообщением. Стенд — исходный снимок, оглавление в формате FACTS («cell-<i> <текст ссылки>»).
    # Зелёный контроль — тот же стенд без нарушений: в оглавлении только не-решения.
    markers = ["решение задачи"]
    toc = ["cell-0 Условие"]
    assert practice_problems(facts(toc=toc), exp, markers) == []
    assert practice_problems(facts(toc=toc + ["cell-1 Заготовка"]), exp, markers) == []
    leak = facts(toc=toc + ["cell-2 Наивный анализ — решение"])
    assert practice_problems(leak, exp, markers) == ["заголовки решения в оглавлении: [2]"]
    # Все заголовки решения (как без `continue` в buildToc), порядок ссылок любой — в сообщении список отсортирован.
    leak = facts(toc=["cell-3 Проверка", "cell-0 Условие", "cell-2 Наивный анализ — решение"])
    assert practice_problems(leak, exp, markers) == ["заголовки решения в оглавлении: [2, 3]"]
    assert lecture_problems(facts(), "l01", with_solutions=True)  # метки практики на лекции — красный
    lecture = facts(practiceClass=False, solutions=[], selfBlocks=[], selfLabels=[], lectureSolutions=[False, False])
    assert lecture_problems(lecture, "l01", with_solutions=True) == []
    assert lecture_problems(dict(lecture, lectureSolutions=[True]), "l01", with_solutions=True)


# ---------------------------------------------------------------- исполняемая часть (headless-браузер)

def test_env113_env114_env115_env116_env117_env124_env125_headless_practice_hides_solutions_and_marks_self_work(browser, built_site):
    """read.html#p6 (DOM): до раскрытия в странице нет ни кода, ни картинок, ни текста решений (ENV-114),
    у блоков самостоятельной работы метка «Решите сами» (ENV-113); «Показать решение» открывает
    сохранённые данные и переживает смену темы (ENV-115), один контрол с подписью (ENV-116); в
    оглавлении нет заголовков решения (ENV-124); запросов к ядру нет (ENV-117); лекция и неразмеченная
    практика — как раньше (ENV-125)."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    env_dir = built_site.out / "env"
    pages, manifest = _practice_pages(built_site)
    _, data, exp, marks = pages[PRACTICE]
    starters = [i for run in exp["self"] for i in run if "ВАШ КОД" in data["cells"][i].get("source", "")]
    exp = dict(exp, keepMarkers=[data["cells"][starters[0]]["source"].splitlines()[0].strip()] if starters else [])

    n0 = len(browser.urls())
    with _static_server(env_dir) as origin:
        _open(browser, origin, PRACTICE)
        before = _evaluate(browser, FACTS)
        _dump(browser, f"{PRACTICE}-closed", anchor=f"cell-{exp['self'][0][0]}", facts=before)
        problems = practice_problems(before, exp, marks.values())
        assert problems == [], problems
        assert (before["images"], before["iframes"]) == (0, 0)  # в П5 нет картинок ни в задачах, ни в решениях
        # Метка «Решите сами» лежит внутри своего блока (правее полосы), контрол решения — на странице.
        (bx, by, bw, bh), (lx, ly, lw, lh) = before["geom"]["block"]
        assert bx < lx < bx + bw and by <= ly <= by + bh and lw >= 60 and lh >= 14, before["geom"]
        assert before["geom"]["control"][3] >= 14 and not before["geom"]["overflowX"], before["geom"]
        # Примета есть у каждого скрытого блока (у большинства ячеек — своя), в том числе по строке
        # эталонного вывода ячеек-проверок.
        assert all(any(i in marks for i in run) for run in exp["solutions"]) and len(marks) >= len(exp["solutions"])
        checks = [i for i in exp["hidden"] if data["cells"][i].get("prole") == "check" and data["cells"][i]["outputs"]]
        assert checks and all(marks[i] in "".join(o.get("text") or "" for o in data["cells"][i]["outputs"]) for i in checks)

        # Раскрытие первой группы: один контрол, содержимое появляется, остальные группы остаются скрытыми.
        assert _evaluate(browser, CLICK_SUMMARY % 0) is True
        mid = _evaluate(browser, FACTS)
        first = mid["solutions"][0]
        assert first["open"] is True and first["toggle"] == TOGGLE_OPEN and not first["noteShown"]
        assert first["code"] == sum(1 for i in exp["solutions"][0] if data["cells"][i]["type"] == "code")
        assert first["markdown"] + first["stream"] > 0
        assert sum(1 for s in mid["solutions"] if s["open"]) == 1
        for s in mid["solutions"][1:]:
            assert not s["open"] and not any(s[k] for k in BUILT_KINDS), s
        _dump(browser, f"{PRACTICE}-opened-first", anchor=f"cell-{exp['self'][0][0]}")

        # Все решения и вложенные <details> открыты: приметы решения на месте (позитивный контроль примет).
        for k in range(1, len(exp["solutions"])):
            assert _evaluate(browser, CLICK_SUMMARY % k) is True
        _evaluate(browser, OPEN_NESTED)
        after = _evaluate(browser, FACTS)
        missing = [m for m in marks.values() if m not in after["text"]]
        assert missing == [], f"приметы решения не видны после раскрытия: {missing}"
        for s, run in zip(after["solutions"], exp["solutions"]):
            assert s["open"], run
            assert s["code"] == sum(1 for i in run if data["cells"][i]["type"] == "code"), run
            assert s["markdown"] == sum(1 for i in run if data["cells"][i]["type"] == "markdown"), run
        # Всего кода на странице после раскрытия = код задач + код решений (ни один не потерян и не задвоен).
        assert after["codeBlocks"] == exp["visibleCode"]
        assert sum(s["code"] for s in after["solutions"]) == sum(1 for i in exp["hidden"] if data["cells"][i]["type"] == "code")

        # Темы: полоса и метка — акцент палитры текущей темы (в обеих темах); раскрытие переживает перерисовку.
        hidden_code = sum(1 for i in exp["hidden"] if data["cells"][i]["type"] == "code")
        bars = {}
        for theme in ("light", "dark"):
            assert _evaluate(browser, THEME_TO % repr(theme)) == theme
            _settle(browser, seconds=0.6)
            facts = _evaluate(browser, FACTS)
            colors = facts["colors"]
            assert facts["selfBlocks"][0]["bar"] == "3px solid " + colors["accent"], (theme, facts["selfBlocks"][0]["bar"])
            assert colors["labelColor"] == colors["accent"] and colors["labelBg"] == colors["accentSoft"], theme
            assert sum(1 for s in facts["solutions"] if s["open"]) == len(exp["solutions"]), theme
            # Тело каждого раскрытого блока построено заново: код решений на месте, ни один блок не пуст.
            assert sum(s["code"] for s in facts["solutions"]) == hidden_code, theme
            assert all(any(s[k] for k in BUILT_KINDS) for s in facts["solutions"]), theme
            bars[theme] = colors["accent"]
            _dump(browser, f"{PRACTICE}-{theme}", anchor=f"cell-{exp['self'][0][0]}", colors=colors)
        assert bars["light"] != bars["dark"], "темы не меняют акцент"

        # Лекция с решениями и неразмеченная практика: тот же режим, что до задачи.
        for slug in ("l01", "p1"):
            _open(browser, origin, slug)
            facts = _evaluate(browser, FACTS)
            problems = lecture_problems(facts, slug, with_solutions=True)
            assert problems == [], problems
            assert facts["lectureSolutions"] and facts["codeBlocks"] > 0, slug

    assert kernel_requests(browser.urls()[n0:], origin) == []
    assert [f for f in browser.http_failures() if not f[1].endswith("/favicon.ico")] == []
    assert browser.exceptions() == []


def test_env126_headless_detector_is_red_on_regressed_stand(browser, built_site, tmp_path):
    """ENV-126: детектор красный на регрессии в самом стенде: режим практики выключен (решения видны
    как в лекции; так П5 читалась до задачи — отрицательный контроль ENV-113 и ENV-114) и решение
    построено и раскрыто по умолчанию (ENV-115)."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    env_dir = built_site.out / "env"
    pages, _ = _practice_pages(built_site)
    _, data, exp, marks = pages[PRACTICE]
    rjs = (ENV / "js" / "read.js").read_text(encoding="utf-8")
    render = (ENV / "js" / "render.js").read_text(encoding="utf-8")
    off = rjs.replace("practice = practiceOpt(lesson);", "practice = null;")
    eager = render.replace("if (det.open) build(); // было раскрыто раньше (reveal) — строим сразу",
                           "det.open = true; build();")
    assert off != rjs and eager != render
    (tmp_path / "read.js").write_text(off, encoding="utf-8")
    (tmp_path / "render.js").write_text(eager, encoding="utf-8")
    cases = [
        ("режим практики выключен", {"js/read.js": tmp_path / "read.js"},
         ("режим практики не включён", "нет скрытых блоков решения", "ячейки решения отрисованы как обычные")),
        ("решение раскрыто по умолчанию", {"js/render.js": tmp_path / "render.js"},
         ("раскрыт по умолчанию", "построен до раскрытия")),
    ]
    for name, overrides, wanted in cases:
        with _static_server(env_dir, overrides) as origin:
            _open(browser, origin, PRACTICE)
            problems = practice_problems(_evaluate(browser, FACTS), exp, marks.values())
            found = "\n".join(problems)
            assert problems, name
            for token in wanted + ("текст решения виден до раскрытия",):
                assert token in found, (name, token, problems)
    assert browser.exceptions() == []


def test_env114_headless_solution_media_stay_hidden_until_revealed(browser, built_site, tmp_path):
    """График и HTML-вывод решения (в П5 их нет — подкладываем в данные бандла): до раскрытия в странице
    нет ни картинки, ни iframe решения; после «Показать решение» они на месте, запросы — статика бандла."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    env_dir = built_site.out / "env"
    data = json.loads((env_dir / "data" / f"{PRACTICE}.json").read_text(encoding="utf-8"))
    png = base64.b64encode(base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==")).decode()
    sol = next(i for i, c in enumerate(data["cells"]) if c.get("prole") == "solution")
    chk = next(i for i, c in enumerate(data["cells"]) if c.get("prole") == "check")
    data["cells"][sol]["outputs"] = [{"output_type": "display_data", "metadata": {},
                                      "data": {"image/png": png, "text/plain": "<Figure>"}}]
    data["cells"][chk]["outputs"].insert(0, {"output_type": "execute_result", "metadata": {},
                                             "data": {"text/html": "<table><tr><td>эталон-таблица</td></tr></table>",
                                                      "text/plain": "эталон-таблица"}})
    synthetic = tmp_path / f"{PRACTICE}.json"
    synthetic.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    n0 = len(browser.urls())
    with _static_server(env_dir, {"data/%s.json" % PRACTICE: synthetic}) as origin:
        _open(browser, origin, PRACTICE)
        before = _evaluate(browser, FACTS)
        assert (before["images"], before["iframes"]) == (0, 0)
        assert all(s["img"] == 0 and s["iframe"] == 0 for s in before["solutions"])
        assert "эталон-таблица" not in before["text"] and "эталон-таблица" not in _evaluate(browser, "document.documentElement.outerHTML")
        k = next(n for n, s in enumerate(before["solutions"]) if sol in [int(i) for i in s["cells"].split(",")])
        assert chk in [int(i) for i in before["solutions"][k]["cells"].split(",")]  # решение и проверка — одна группа
        assert _evaluate(browser, CLICK_SUMMARY % k) is True
        _settle(browser, seconds=0.5)
        after = _evaluate(browser, FACTS)
        assert (after["images"], after["iframes"]) == (1, 1)
        assert after["solutions"][k]["img"] == 1 and after["solutions"][k]["iframe"] == 1
        # HTML-вывод живёт в srcdoc iframe — вне innerText страницы, но внутри раскрытого блока решения.
        assert "эталон-таблица" in _evaluate(browser, SRCDOC)
        for n, s in enumerate(after["solutions"]):
            if n != k:
                assert not s["open"] and s["img"] == 0 and s["iframe"] == 0, s
        _dump(browser, f"{PRACTICE}-media-opened", anchor=f"cell-{sol}")
    assert kernel_requests(browser.urls()[n0:], origin) == []
    assert browser.exceptions() == []
