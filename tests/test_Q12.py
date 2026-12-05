"""Тесты Q12 (тестер): ссылка «Исходник на GitHub» в шапке и копирование картинок `assets/` (спека specs/Q12.md).

BASE = родитель первого коммита с темой «Q12:» (6577a51^ = d078de7), REV = последний коммит с темой «Q12:» (6577a51).
Не HEAD: закрывающий коммит добавляет спеку и отчёты, поэтому REV — последний коммит «Q12:».
Переопределение: env `Q12_BASE`, `Q12_REV`. Рабочие деревья — `git worktree add --detach` в `Q12_SCRATCH`
(по умолчанию системный tmp), удаляются в finally.

Сборка сайта — только через tests/exec_helpers.build_site (dest=None для worktree). Прямой запуск сборки
и `ROOT / "site_build"` в этом файле запрещены (test_Q10 INV-3).

Детекторы — на BASE (имя теста содержит `detector`). Slow: INV-2(б), INV-3 (mkdocs), INV-5 (подпроцессы pytest).
INV-5 полного набора (`pytest -m "not slow" tests/`) выполняется только при env `Q12_FULL=1`; иначе skip с причиной.

Белый список файлов коммитов Q12 (Q-INV-B) включает `specs/Q12.md` и `reports/*Q12*`:
решение формана — спека и отчёты коммитятся вместе с задачей.
"""
import ast
import contextlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import unquote

import pytest

TESTS = Path(__file__).resolve().parent
ROOT = TESTS.parent
sys.path.insert(0, str(TESTS))
from exec_helpers import build_site  # noqa: E402

SCRATCH = Path(os.environ.get("Q12_SCRATCH") or tempfile.gettempdir())

REPO = "Alberelloo/Hypothesis-Testing-Course"
GITHUB_TREE = f"https://github.com/{REPO}/tree/main/"
MARKER = "@@SOURCE_LINK@@"
RE_SRC_LINK = re.compile(r"\[Исходник на GitHub\]\(([^)]+)\)")
COURSE1 = "1. Дизайн и анализ экспериментов"
L10_DIR = "10. Futility-анализ"
LECTURE10_REL = f"{COURSE1}/{L10_DIR}/lecture.ipynb"
ADR16_REL = "docs/decisions/0016-site-link-scheme.md"
CELL10_ID = "6_EN73xFVmBi"
EXPECTED_PAGES = 29

# Абзац раздела C спеки, дословно (одна обратная косая черта перед пробелом — как в JSON-строке ячейки).
PARA = ("Анимация построена для отдельного учебного дизайна — 5 взглядов при долях информации "
        "$t = 0{,}30;\\ 0{,}50;\\ 0{,}70;\\ 0{,}85;\\ 1{,}00$ (кадры строит скрипт `assets/make_figures.py`), "
        "а не для сетки взглядов из расчётов этой лекции.")
ANCHOR = "![Анимация рекурсии: отсечение и свёртка по взглядам](assets/l10_recursion.gif)\n\n"
FOUR_IMAGES_L10 = {"assets/l10_init.png", "assets/l10_trunc.png", "assets/l10_conv.png",
                   "assets/l10_recursion.gif"}

IMG_MD = re.compile(r'!\[[^\]]*\]\(([^)\s]+)(?:\s+"[^"]*")?\)')
IMG_HTML = re.compile(r'<img\b[^>]*\bsrc="([^"]+)"')
RE_HTML_IMG = re.compile(r'<img\b[^>]*\bsrc="([^"]+)"')
SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")

# Белый список Q-INV-B: объединение файлов коммитов «Q12:».
ALLOWED_EXACT = {
    "site/build_site.py",
    LECTURE10_REL,
    ADR16_REL,
    "tests/test_Q12.py",
    "tests/README.md",
    "specs/Q12.md",  # решение формана: спека и отчёты коммитятся с задачей
    "docs/PROGRESS.md",
    "IMPROVEMENT-BACKLOG.md",
}
ALLOWED_RX = [re.compile(r"reports/[^/]*Q12[^/]*\.md")]  # решение формана: отчёты коммитятся с задачей


# ---------------------------------------------------------------- git и деревья

def _git(*args, cwd=ROOT):
    r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=str(cwd), stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr}")
    return r.stdout.strip()


def _q12_commits():
    """Коммиты с темой «Q12:», от старых к новым."""
    out = []
    for line in _git("log", "--reverse", "--format=%H%x1f%s").splitlines():
        h, subj = line.split("\x1f", 1)
        if subj.startswith("Q12:"):
            out.append(h)
    return out


def _rev_base():
    env = os.environ.get("Q12_BASE")
    if env:
        return _git("rev-parse", "--verify", env + "^{commit}")
    commits = _q12_commits()
    if not commits:
        pytest.skip("нет коммитов с темой «Q12:», BASE не определён")
    return _git("rev-parse", commits[0] + "^")


def _rev_head():
    env = os.environ.get("Q12_REV")
    if env:
        return _git("rev-parse", "--verify", env + "^{commit}")
    commits = _q12_commits()
    if not commits:
        pytest.skip("нет коммитов с темой «Q12:», REV не определён")
    return commits[-1]


@contextlib.contextmanager
def _worktree(rev, label):
    SCRATCH.mkdir(parents=True, exist_ok=True)
    holder = Path(tempfile.mkdtemp(prefix=f"q12-{label}-", dir=str(SCRATCH)))
    wt = holder / "wt"
    try:
        _git("worktree", "add", "--detach", str(wt), rev)
        yield wt
    finally:
        subprocess.run(["git", "worktree", "remove", "--force", str(wt)], cwd=str(ROOT), capture_output=True,
                       text=True, stdin=subprocess.DEVNULL)
        subprocess.run(["git", "worktree", "prune"], cwd=str(ROOT), capture_output=True, text=True,
                       stdin=subprocess.DEVNULL)
        shutil.rmtree(holder, ignore_errors=True)


@pytest.fixture(scope="module")
def rev_wt():
    with _worktree(_rev_head(), "rev") as wt:
        yield wt


@pytest.fixture(scope="module")
def base_wt():
    with _worktree(_rev_base(), "base") as wt:
        yield wt


@pytest.fixture(scope="module")
def rev_build(rev_wt):
    """Сборка REV в worktree (dest=None: результат в worktree/site_build, код возврата — в proc)."""
    return build_site(rev_wt)


@pytest.fixture(scope="module")
def base_build(base_wt):
    """Сборка BASE в worktree (для детекторов)."""
    return build_site(base_wt)


# ---------------------------------------------------------------- общие помощники

def _nb(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _text(cell):
    s = cell.get("source")
    return "".join(s) if isinstance(s, list) else (s or "")


def _lesson_folders(wt):
    """slug занятия Курса I -> папка занятия в дереве wt: l10 -> «10. Futility-анализ», p1 -> «П1. …»."""
    out = {}
    for d in sorted((wt / COURSE1).iterdir()):
        m = re.match(r"^(\d+|П\d+)\. ", d.name)
        if not (d.is_dir() and m):
            continue
        raw = m.group(1)
        slug = f"p{int(raw[1:])}" if raw.startswith("П") else f"l{int(raw):02d}"
        out[slug] = d
    return out


def _course1_pages(out):
    return sorted((out / "docs" / "course-1").glob("*.ipynb"))


def _all_pages(out):
    return sorted((out / "docs").glob("course-*/*.ipynb"))


def _local_srcs(nb):
    """Локальные src markdown-ячеек: без схемы, без `/` и `#` (раздел B спеки). Возвращает (индекс ячейки, src)."""
    out = []
    for i, c in enumerate(nb["cells"]):
        if c["cell_type"] != "markdown":
            continue
        for p in IMG_MD.findall(_text(c)) + IMG_HTML.findall(_text(c)):
            if SCHEME.match(p) or p.startswith(("/", "#")):
                continue
            out.append((i, p))
    return out


def _page_dir(docs, page):
    """URL каталога страницы-ноутбука относительно docs: course-1/l10.ipynb -> docs/course-1/l10/ (R1, ADR 0016)."""
    return docs / re.sub(r"\.ipynb$", "", page.relative_to(docs).as_posix())


def _mkdocs_exe():
    env = os.environ.get("Q12_MKDOCS") or os.environ.get("B30_MKDOCS")
    if env:
        if Path(env).is_file():
            return env
        pytest.skip(f"Q12_MKDOCS/B30_MKDOCS не указывает на файл: {env}")
    exe = ROOT / ".venv-site" / "bin" / "mkdocs"
    if exe.is_file():
        return str(exe)
    pytest.skip("mkdocs не найден: нет .venv-site/bin/mkdocs (задайте Q12_MKDOCS или создайте .venv-site по site/requirements.txt)")


@pytest.fixture(scope="module")
def mk_site(rev_build):
    """mkdocs build сборки REV в каталог во временной папке (slow-тесты)."""
    exe = _mkdocs_exe()
    out = Path(tempfile.mkdtemp(prefix="q12-mk-", dir=str(SCRATCH)))
    try:
        r = subprocess.run([exe, "build", "-f", str(rev_build.out / "mkdocs.yml"), "-d", str(out / "site_out")],
                           cwd=str(rev_build.out), stdin=subprocess.DEVNULL, capture_output=True, text=True,
                           encoding="utf-8", timeout=900)
        yield SimpleNamespace(proc=r, dir=out / "site_out")
    finally:
        shutil.rmtree(out, ignore_errors=True)


def _make_figures_T(wt):
    """Значения T = np.array([...]) на уровне модуля assets/make_figures.py (разбор ast)."""
    tree = ast.parse((wt / COURSE1 / L10_DIR / "assets" / "make_figures.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "T" for t in node.targets):
            call = node.value
            assert isinstance(call, ast.Call), "T задан не вызовом np.array"
            lst = call.args[0]
            assert isinstance(lst, ast.List), "T: первый аргумент np.array — не список"
            return [float(ast.literal_eval(e)) for e in lst.elts]
    raise AssertionError("нет присваивания T = np.array([...]) на уровне модуля make_figures.py")


def _t_values_from_paragraph(text):
    m = re.search(r"\$t = ([^$]+)\$", text)
    assert m, "в абзаце нет `$t = …$`"
    vals = []
    for part in m.group(1).split(";"):
        p = part.replace("\\", "").strip().replace("{,}", ".")
        vals.append(float(p))
    return vals


# ---------------------------------------------------------------- INV-1 (крит. 1): ссылка «Исходник на GitHub»

def test_inv_1_rev_source_link_in_cell0_points_to_lesson_folder(rev_wt, rev_build):
    """INV-1 (крит. 1): в сборке REV в ячейке 0 каждой страницы ровно одна ссылка «Исходник на GitHub»,
    цель — tree/main/<папка занятия>, папка существует и содержит lecture.ipynb или practice.ipynb.
    Для Курса I цель — именно папка этого занятия. Страниц-ноутбуков всего (Курс I и II) ровно 29."""
    out = rev_build.out
    assert rev_build.proc.returncode == 0, f"сборка REV: код {rev_build.proc.returncode}"
    course1 = _course1_pages(out)
    folders = _lesson_folders(rev_wt)
    print(f"[info] страниц Курса I: {len(course1)} (папок занятий Курса I: {len(folders)}); "
          f"всех страниц docs/course-*/: {len(_all_pages(out))}")
    assert len(course1) == len(folders), f"страниц Курса I {len(course1)} != папок занятий {len(folders)}"
    assert len(_all_pages(out)) == EXPECTED_PAGES, f"страниц всего {len(_all_pages(out))} != {EXPECTED_PAGES}"
    bad = []
    for p in _all_pages(out):
        cell0 = _nb(p)["cells"][0]
        src = _text(cell0)
        found = RE_SRC_LINK.findall(src)
        if cell0["cell_type"] != "markdown" or len(found) != 1:
            bad.append(f"{p.parent.name}/{p.name}: ссылок в ячейке 0 = {len(found)}")
            continue
        target = found[0]
        if not target.startswith(GITHUB_TREE):
            bad.append(f"{p.parent.name}/{p.name}: цель не tree/main: {target}")
            continue
        rel = unquote(target[len(GITHUB_TREE):])
        folder = rev_wt / rel
        if not folder.is_dir() or not ((folder / "lecture.ipynb").is_file() or (folder / "practice.ipynb").is_file()):
            bad.append(f"{p.name}: папка {rel!r} не существует или без ноутбука")
            continue
        if p.parent.name == "course-1":
            slug = p.stem
            if folder != folders.get(slug):
                bad.append(f"{p.name}: цель {rel!r} != папка занятия {folders.get(slug)}")
    assert not bad, "\n".join(bad)


def test_inv_1_rev_practice_order_colab_then_separator_then_source(rev_build):
    """INV-1 (спека A): для семинара в ячейке 0 порядок — бейдж Colab, « · », ссылка «Исходник на GitHub»."""
    pages = [p for p in _course1_pages(rev_build.out) if p.stem.startswith("p")]
    assert pages, "нет страниц семинаров Курса I"
    bad = []
    for p in pages:
        src = _text(_nb(p)["cells"][0])
        i_colab = src.find("Открыть в Colab")
        i_sep = src.find(" · [Исходник на GitHub]")
        if not (0 <= i_colab < i_sep):
            bad.append(f"{p.name}: порядок Colab / « · » / ссылка нарушен")
    print(f"[info] семинаров проверено: {len(pages)}")
    assert not bad, "\n".join(bad)


def test_inv_1_rev_no_marker_in_build(rev_build):
    """INV-1 (крит. 1): маркера `@@SOURCE_LINK@@` нет ни в одном текстовом файле сборки REV."""
    hits = []
    for f in rev_build.out.rglob("*"):
        if not f.is_file():
            continue
        try:
            text = f.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if MARKER in text:
            hits.append(str(f.relative_to(rev_build.out)))
    print(f"[info] файлов сборки проверено: {sum(1 for f in rev_build.out.rglob('*') if f.is_file())}")
    assert not hits, f"маркер остался в файлах: {hits}"


def test_inv_1_detector_base_every_page_points_to_self(base_build):
    """Детектор INV-1 на BASE: сборка до Q12 даёт в ячейке 0 цель `./` на 29 из 29 страниц (Курс I и II)."""
    pages = _all_pages(base_build.out)
    assert len(pages) == EXPECTED_PAGES, f"страниц BASE {len(pages)}"
    targets = []
    for p in pages:
        found = RE_SRC_LINK.findall(_text(_nb(p)["cells"][0]))
        targets.append(found[0] if len(found) == 1 else f"?{len(found)}")
    print(f"[info] цели ячейки 0 на BASE: {sorted(set(targets))}")
    n_self = sum(1 for t in targets if t == "./")
    assert n_self == EXPECTED_PAGES, f"на BASE «./» у {n_self} из {EXPECTED_PAGES} страниц: {targets}"


# ---------------------------------------------------------------- INV-2 (крит. 2): картинки

def test_inv_2a_rev_every_local_image_of_site_resolves_to_existing_file(rev_wt, rev_build):
    """INV-2а (крит. 2): для каждой страницы Курса I все локальные src из md-ячеек разрешаются от каталога
    страницы в существующий файл; их ≥ 4; файл побайтно равен `папка занятия / unquote(src)`."""
    out = rev_build.out
    docs = out / "docs"
    folders = _lesson_folders(rev_wt)
    found, bad = [], []
    for p in _course1_pages(out):
        for i, src in _local_srcs(_nb(p)):
            dst = (_page_dir(docs, p) / unquote(src))
            found.append((p.name, i, src))
            if not dst.is_file():
                bad.append(f"{p.name}[{i}] {src}: нет файла {dst.relative_to(out)}")
                continue
            origin = folders[p.stem] / unquote(src)
            if not origin.is_file() or origin.read_bytes() != dst.read_bytes():
                bad.append(f"{p.name}[{i}] {src}: байты не совпадают с исходным файлом")
    print(f"[info] локальных картинок проверено: {len(found)}: {found}")
    assert len(found) >= 4, f"проверено {len(found)} < 4"
    assert not bad, "\n".join(bad)


def test_inv_2a_rev_l10_has_exactly_four_images_and_no_make_figures(rev_build):
    """INV-2а (крит. 2, план п.2): docs/course-1/l10/assets содержит ровно 4 файла (все из лекции 10),
    make_figures.py в сборке отсутствует."""
    docs = rev_build.out / "docs"
    assets = docs / "course-1" / "l10" / "assets"
    names = {f"assets/{p.name}" for p in assets.iterdir() if p.is_file()} if assets.is_dir() else set()
    print(f"[info] docs/course-1/l10/assets: {sorted(names)}")
    assert names == FOUR_IMAGES_L10, f"содержимое assets: {sorted(names)}"
    leftovers = list(docs.rglob("make_figures.py"))
    assert not leftovers, f"make_figures.py в сборке: {leftovers}"


def test_inv_2a_rev_src_not_rewritten_in_built_notebook(rev_wt, rev_build):
    """INV-2а (спека B): в собранном ноутбуке src не переписан — те же пути, что в исходной лекции 10."""
    built = _nb(rev_build.out / "docs" / "course-1" / "l10.ipynb")
    built_srcs = sorted(s for _, s in _local_srcs(built))
    src_nb = _nb(rev_wt / COURSE1 / L10_DIR / "lecture.ipynb")
    src_srcs = sorted(s for _, s in _local_srcs(src_nb))
    print(f"[info] src в сборке: {built_srcs}")
    assert built_srcs == src_srcs, f"сборка {built_srcs} != исходник {src_srcs}"


def test_inv_2a_detector_base_four_images_unresolved(base_build):
    """Детектор INV-2а на BASE: локальные картинки md-ячеек не разрешаются (файлов в сборке нет)."""
    docs = base_build.out / "docs"
    total, unresolved = 0, 0
    for p in _course1_pages(base_build.out):
        for _, src in _local_srcs(_nb(p)):
            total += 1
            if not (_page_dir(docs, p) / unquote(src)).is_file():
                unresolved += 1
    print(f"[info] BASE: локальных картинок {total}, не разрешаются {unresolved}")
    assert total >= 4 and unresolved == total, f"на BASE разрешаются {total - unresolved} из {total}"


@pytest.mark.slow
def test_inv_2b_rev_rendered_img_src_resolve_in_mkdocs_output(mk_site):
    """INV-2б (крит. 2, slow): после mkdocs build каждый `<img src>` в site_out/course-1 (кроме data:/http(s):)
    разрешается от каталога HTML-файла в существующий файл; битых 0, проверено ≥ 4."""
    assert mk_site.proc.returncode == 0, f"mkdocs build: код {mk_site.proc.returncode}\n{mk_site.proc.stderr[-1500:]}"
    checked, bad = [], []
    for h in sorted((mk_site.dir / "course-1").rglob("*.html")):
        for src in RE_HTML_IMG.findall(h.read_text(encoding="utf-8")):
            if src.startswith(("data:", "http:", "https:")):
                continue
            target = (h.parent / unquote(src)).resolve()
            checked.append((h.relative_to(mk_site.dir).as_posix(), src))
            if not target.is_file():
                bad.append(f"{h.relative_to(mk_site.dir).as_posix()}: {src}")
    print(f"[info] <img src> проверено: {len(checked)}: {checked}")
    assert len(checked) >= 4, f"проверено {len(checked)} < 4"
    assert not bad, "битые картинки на собранном сайте:\n" + "\n".join(bad)


# ---------------------------------------------------------------- INV-3 (крит. 3): исполняемость сборки

def test_inv_3_rev_build_exit0_29_lessons_no_course1_image_warning(rev_build):
    """INV-3 (крит. 3): сборка REV — код 0, в выводе «lessons: 29», в stderr нет `WARNING: image not found`
    со страницей course-1/. Строки course-2/ печатаются для информации."""
    r = rev_build.proc
    out = r.stdout + r.stderr
    print(f"[info] stdout: {r.stdout.strip()[-300:]!r}")
    c2 = [l for l in r.stderr.splitlines() if "WARNING: image not found" in l and "course-2/" in l]
    print(f"[info] WARNING image not found для course-2 (информ.): {len(c2)}")
    for l in c2[:20]:
        print("  ", l)
    assert r.returncode == 0, f"код возврата {r.returncode}\n{out[-1500:]}"
    assert re.search(r"lessons:\s*29\b", r.stdout + r.stderr), "нет «lessons: 29» в выводе"
    c1 = [l for l in r.stderr.splitlines() if "WARNING: image not found: course-1/" in l]
    assert not c1, "битые картинки Курса I:\n" + "\n".join(c1)


@pytest.mark.slow
def test_inv_3_mkdocs_build_exit0_no_contains_a_link_warning(mk_site):
    """INV-3 (крит. 3, slow): mkdocs build — код 0; в логе нет строки, где одновременно `WARNING` и `contains a link`."""
    r = mk_site.proc
    log = r.stdout + r.stderr
    bad = [l for l in log.splitlines() if "WARNING" in l and "contains a link" in l]
    print(f"[info] строк mkdocs: {len(log.splitlines())}; «WARNING» + «contains a link»: {len(bad)}")
    assert r.returncode == 0, f"mkdocs build: код {r.returncode}\n{log[-1500:]}"
    assert not bad, "\n".join(bad)


# ---------------------------------------------------------------- INV-4 (крит. 4): подпись к gif

def test_inv_4_rev_paragraph_verbatim_in_cell_10(rev_wt):
    """INV-4 (крит. 4): в ячейке 6_EN73xFVmBi лекции 10 ровно одно вхождение абзаца раздела C дословно,
    после строки с gif и пустой строкой; текст вставлен сразу после якоря (ANCHOR)."""
    nb = _nb(rev_wt / LECTURE10_REL)
    cells = [c for c in nb["cells"] if c.get("id") == CELL10_ID]
    assert len(cells) == 1, f"ячеек с id {CELL10_ID}: {len(cells)}"
    text = _text(cells[0])
    print(f"[info] вхождений абзаца: {text.count(PARA)}")
    assert text.count(PARA) == 1, "абзац раздела C не найден ровно один раз (дословно)"
    assert text.count(ANCHOR) == 1, "якорь (строка gif + пустая строка) не найден ровно один раз"
    assert ANCHOR + PARA + "\n\n" in text, "абзац не стоит сразу после строки gif с пустой строкой и перед пустой строкой"


def test_inv_4_rev_t_in_paragraph_equal_make_figures_T(rev_wt):
    """INV-4 (крит. 4, Q-INV-C): числа t в `$t = …$` абзаца равны T из assets/make_figures.py (разбор ast),
    подстрока «5 взглядов», len(T) == 5."""
    T = _make_figures_T(rev_wt)
    t_para = _t_values_from_paragraph(PARA)
    print(f"[info] T из make_figures.py: {T}; t из абзаца: {t_para}; len(T) = {len(T)}")
    assert len(T) == 5, f"len(T) = {len(T)}"
    assert "5 взглядов" in PARA, "нет подстроки «5 взглядов»"
    assert len(t_para) == len(T) == 5
    assert all(abs(a - b) < 1e-9 for a, b in zip(t_para, T)), f"абзац {t_para} != T {T}"


def test_inv_4_rev_cell10_source_differs_from_base_only_by_paragraph(base_wt, rev_wt):
    """INV-4 (крит. 4): source ячейки 6_EN73xFVmBi на REV = source на BASE с вставленным абзацем и пустой строкой;
    других изменений нет."""
    def cell(wt):
        cs = [c for c in _nb(wt / LECTURE10_REL)["cells"] if c.get("id") == CELL10_ID]
        assert len(cs) == 1
        return _text(cs[0])
    base_t, rev_t = cell(base_wt), cell(rev_wt)
    assert base_t.count(ANCHOR) == 1
    expected = base_t.replace(ANCHOR, ANCHOR + PARA + "\n\n", 1)
    assert rev_t == expected, "source ячейки отличается от BASE не только вставкой абзаца"


def test_inv_4_rev_other_cells_and_outputs_identical_to_base(base_wt, rev_wt):
    """INV-4 (крит. 4): число ячеек и порядок id те же; все остальные ячейки лекции 10 (включая outputs,
    metadata) совпадают с BASE; верхний уровень notebook без cells совпадает."""
    b, r = _nb(base_wt / LECTURE10_REL), _nb(rev_wt / LECTURE10_REL)
    assert len(b["cells"]) == len(r["cells"]), f"число ячеек: BASE {len(b['cells'])}, REV {len(r['cells'])}"
    assert [c.get("id") for c in b["cells"]] == [c.get("id") for c in r["cells"]], "порядок id ячеек изменился"
    diff = []
    for cb, cr in zip(b["cells"], r["cells"]):
        if cb.get("id") == CELL10_ID:
            continue
        if json.dumps(cb, sort_keys=True, ensure_ascii=False) != json.dumps(cr, sort_keys=True, ensure_ascii=False):
            diff.append(cb.get("id"))
    print(f"[info] ячеек: {len(r['cells'])}; отличаются вне {CELL10_ID}: {diff}")
    assert not diff, f"ячейки отличаются от BASE: {diff}"
    top_b = {k: v for k, v in b.items() if k != "cells"}
    top_r = {k: v for k, v in r.items() if k != "cells"}
    assert top_b == top_r, "верхний уровень notebook (metadata/nbformat) изменился"


def test_inv_4_rev_lecture10_numstat_only_two_added_lines(base_wt):
    """INV-4 (план п.3): git diff BASE..REV по лекции 10 (только коммиты «Q12:») — ровно 2 добавленные строки, 0 удалённых."""
    commits = _q12_commits()
    assert commits, "нет коммитов Q12"
    base = _git("rev-parse", commits[0] + "^")
    head = _git("rev-parse", commits[-1])
    out = _git("diff", "--numstat", base, head, "--", LECTURE10_REL)
    print(f"[info] numstat: {out!r}")
    assert out.split("\t")[:2] == ["2", "0"], f"numstat лекции 10: {out!r}"


def test_inv_4_detector_base_paragraph_absent(base_wt):
    """Детектор INV-4 на BASE: абзаца раздела C в ячейке 6_EN73xFVmBi нет."""
    cs = [c for c in _nb(base_wt / LECTURE10_REL)["cells"] if c.get("id") == CELL10_ID]
    assert len(cs) == 1
    assert PARA not in _text(cs[0]), "абзац уже есть на BASE — детектор не различает"
    assert "5 взглядов при долях информации" not in _text(cs[0])


# ---------------------------------------------------------------- ADR 0016 (план п.4, документация)

def test_adr_0016_rev_has_r4_q12_section(rev_wt):
    """Доп. проверка по плану п.4 спеки: в ADR 0016 на REV есть раздел «R4 (Q12)» с маркером и copy_images."""
    text = (rev_wt / ADR16_REL).read_text(encoding="utf-8")
    m = re.search(r"^## R4 \(Q12\)", text, re.M)
    assert m, "нет раздела «## R4 (Q12)»"
    section = text[m.start():]
    print(f"[info] раздел R4 (Q12): {len(section.splitlines())} строк")
    assert MARKER in section and "copy_images" in section


# ---------------------------------------------------------------- Q-INV-B / Q-INV-D: границы коммитов

def _q12_changed_files():
    files = set()
    for h in _q12_commits():
        out = _git("show", "--name-only", "--format=", h)
        files.update(l for l in out.splitlines() if l.strip())
    return files


def test_qinvb_q12_commit_files_within_whitelist():
    """Q-INV-B (структурный): объединение файлов коммитов «Q12:» ⊂ белого списка (спека, раздел «Границы»)."""
    files = _q12_changed_files()
    print(f"[info] файлы коммитов Q12: {sorted(files)}")
    bad = sorted(f for f in files if f not in ALLOWED_EXACT and not any(rx.fullmatch(f) for rx in ALLOWED_RX))
    assert not bad, f"файлы вне белого списка: {bad}"


def test_qinvd_q12_only_lecture10_notebook_changed():
    """Q-INV-D (структурный): среди ноутбуков Q12 меняет только лекцию 10 — ядро 03/07/12/15 и П1–П4 не тронуто."""
    nbs = sorted(f for f in _q12_changed_files() if f.endswith(".ipynb"))
    print(f"[info] изменённые ноутбуки: {nbs}")
    assert nbs == [LECTURE10_REL], f"ноутбуки: {nbs}"


# ---------------------------------------------------------------- INV-5 (крит. 5): регрессия (slow)

def _pytest_sub(*args, timeout=1800):
    return subprocess.run([sys.executable, "-m", "pytest", *args], cwd=str(ROOT), stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, encoding="utf-8", timeout=timeout)


@pytest.mark.slow
def test_inv_5_b30_not_slow_green():
    """INV-5 (крит. 5, slow): test_B30.py -m «not slow» зелёный (подпроцесс)."""
    r = _pytest_sub("tests/test_B30.py", "-m", "not slow", "-q")
    print(r.stdout[-1500:])
    assert r.returncode == 0, f"test_B30: код {r.returncode}\n{r.stdout[-2000:]}"


@pytest.mark.slow
def test_inv_5_b01_inv9_green():
    """INV-5 (крит. 5, slow): test_B01.py -k inv_9 зелёный (подпроцесс)."""
    r = _pytest_sub("tests/test_B01.py", "-k", "inv_9", "-q")
    print(r.stdout[-1500:])
    assert r.returncode == 0, f"test_B01 inv_9: код {r.returncode}\n{r.stdout[-2000:]}"


@pytest.mark.slow
def test_inv_5_b05_not_slow_green():
    """INV-5 (крит. 5, slow): test_B05.py -m «not slow» зелёный (подпроцесс). Slow-часть B05 (исполнение ноутбука)
    этим тестом не проверяется."""
    r = _pytest_sub("tests/test_B05.py", "-m", "not slow", "-q")
    print(r.stdout[-1500:])
    assert r.returncode == 0, f"test_B05: код {r.returncode}\n{r.stdout[-2000:]}"


@pytest.mark.slow
def test_inv_5_full_not_slow_suite_green():
    """INV-5 (крит. 5, slow): pytest -m «not slow» tests/ зелёный. Не запускается без Q12_FULL=1 (решение формана:
    полный набор вне этого прогона); без флага — skip с причиной, а не pass."""
    if os.environ.get("Q12_FULL") != "1":
        pytest.skip("полный набор не запускается в этом прогоне (Q12_FULL=1 включает)")
    r = _pytest_sub("tests/", "-m", "not slow", "-q", "--ignore=tests/test_Q12.py", timeout=3600)
    print(r.stdout[-2000:])
    assert r.returncode == 0, f"полный набор: код {r.returncode}\n{r.stdout[-2000:]}"
