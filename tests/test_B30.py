"""Тесты B30: внутренние ссылки сайта, схема R1–R3 (ADR 0016). INV-1…INV-6 из specs/B30.md.

Объекты проверки:
- Коммиты задачи — тема начинается с «B30:». BASE = родитель первого из них, REV = последний
  (env B30_REV переопределяет). Файлы задачи — объединение файлов коммитов против их родителей (B11).
- INV-1 и INV-3 (slow): сборки BASE и REV в git worktree во временной папке tempfile; worktree
  удаляются в finally. INV-1 дополнительно запускает `mkdocs build` и обходит HTML (`html.parser`).
- mkdocs (INV-1): env B30_MKDOCS → ROOT/.venv-site/bin/mkdocs → создание .venv-site и установка
  site/requirements.txt (таймаут 900 с). Если ничего не вышло — pytest.skip с причиной, это не pass.
- INV-2 (быстрый): сборка сайта в ROOT, проверка md-ячеек страниц-ноутбуков по правилу R1.
- Относительная ссылка: `[текст](X)` без `!` перед `[`, X не начинается со схемы, `#` или `<`.
"""
import fnmatch
import json
import os
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
import warnings
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

import pytest

from exec_helpers import build_site
pytestmark = pytest.mark.aggregator

ROOT = Path(__file__).resolve().parents[1]
TASK = "B30:"
PREFIX = "/Hypothesis-Testing-Course/"          # префикс site_url для абсолютных href
SKIP_SCHEMES = ("http:", "https:", "mailto:", "data:", "javascript:")
SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
D3 = "https://github.com/Alberelloo/Hypothesis-Testing-Course/tree/main/"
BLOB = "https://github.com/Alberelloo/Hypothesis-Testing-Course/blob/main/"
CTRL_PAGE = "course-1/l17/index.html"                    # контрольная страница из критериев приёмки
CTRL_TARGETS = ("course-1/l04", "course-1/l17-playbook/lifecycle-and-roles")
CTRL_BASE_HREFS = ("l04.ipynb", "l17-playbook/lifecycle-and-roles.md")  # до B30 — файловая форма
MD_LINK = re.compile(r"(!?)\[[^\]]*\]\(([^)\s]+)\)")
ANY_LINK = re.compile(r"\]\([^)]*\)")
ALLOWED = [  # «Входит» из specs/B30.md
    "site/build_site.py", ".gitignore", "docs/decisions/0015-*.md", "docs/decisions/0016-*.md",
    "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md", "specs/B30.md", "tests/test_B30.py",
    "tests/test_B17site.py", "tests/README.md", "reports/*-B30*.md",
]


# ---------------------------------------------------------------- git
def _git(*args, cwd=ROOT):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=cwd, capture_output=True,
                          text=True, encoding="utf-8", check=True).stdout


def _task_commits():
    rows = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H\t%s").splitlines()]
    return [h for h, s in rows if s.startswith(TASK)]


def _files_of(commit):
    return {f for f in _git("show", "--name-only", "--format=", commit).splitlines() if f}


COMMITS = _task_commits()
assert COMMITS, "нет коммитов с темой «B30:»"
BASE = f"{COMMITS[0]}^"
REV = os.environ.get("B30_REV", COMMITS[-1])
TASK_FILES = set().union(*(_files_of(c) for c in COMMITS))


# ---------------------------------------------------------------- корпус (рабочее дерево)
def _lessons():
    """Занятия обоих курсов: страница сайта, папка и файл ноутбука относительно ROOT."""
    out = []
    for cdir in sorted(p for p in ROOT.iterdir() if p.is_dir() and re.match(r"^[12]\. ", p.name)):
        n = int(cdir.name[0])
        for folder in sorted(p for p in cdir.iterdir() if p.is_dir()):
            m = re.match(r"^(\d+|П\d+)\. ", folder.name)
            if not m:
                continue
            raw = m.group(1)
            if raw.startswith("П"):
                slug, nb = f"p{int(raw[1:])}", "practice.ipynb"
            else:
                slug, nb = f"l{int(raw):02d}", "lecture.ipynb"
            out.append({"page": f"course-{n}/{slug}.ipynb", "folder": f"{cdir.name}/{folder.name}",
                        "nb": f"{cdir.name}/{folder.name}/{nb}"})
    return out


LESSONS = _lessons()
PAGES = [e["page"] for e in LESSONS]
LESSON_BY_PAGE = {e["page"]: e for e in LESSONS}
COURSE_DIRS = {p.name for p in ROOT.iterdir() if p.is_dir() and re.match(r"^[12]\. ", p.name)}
LESSON_FOLDERS = {e["folder"] for e in LESSONS}


def _j(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _md_cells_of_nb(path):
    nb = json.loads(Path(path).read_text(encoding="utf-8"))
    return [_j(c.get("source", "")) for c in nb["cells"] if c.get("cell_type") == "markdown"]


def _page_url(page):
    """R1: URL каталога страницы-ноутбука: course-1/l17.ipynb -> course-1/l17/."""
    return re.sub(r"\.ipynb$", "", page) + "/"


def _docs_file(docs, t):
    """Файл страницы сайта для пути t (без завершающего /): <t>.ipynb, <t>.md, <t>/index.md или файл."""
    if t.startswith(".."):
        return None
    for cand in (f"{t}.ipynb", f"{t}.md", posixpath.join(t, "index.md"), t):
        cand = posixpath.normpath(cand)
        if (docs / cand).is_file():
            return cand
    return None


def _site_file(docs, base, href):
    """Разрешить относительную ссылку от базы base (URL-каталог) и вернуть файл в docs или None."""
    path = unquote(href.split("#", 1)[0])
    return _docs_file(docs, posixpath.normpath(posixpath.join(base, path)))


def _is_relative(t):
    return not (t.startswith(SKIP_SCHEMES) or t.startswith(("#", "<")) or SCHEME.match(t))


def _rel_links(md_cells):
    """Относительные не-картиночные ссылки в markdown-ячейках (без `!` перед `[`)."""
    out = []
    for cell in md_cells:
        for m in MD_LINK.finditer(cell):
            if m.group(1) == "" and _is_relative(m.group(2)):
                out.append(m.group(2))
    return out


def _source_site_links(md_cells):
    """Ссылки исходного ноутбука, которые должны стать ссылками на страницы сайта:
    D3 на папку занятия или курса и `playbook/<файл>` (ADR 0002 D3, ADR 0015 D1)."""
    n = 0
    for cell in md_cells:
        for m in re.finditer(r"\]\(" + re.escape(D3) + r"([^)\s#]+)", cell):
            if unquote(m.group(1)).strip("/") in LESSON_FOLDERS | COURSE_DIRS:
                n += 1
        n += len(re.findall(r"\]\(playbook/[^)\s#]+", cell))
    return n


# ---------------------------------------------------------------- HTML-обход (INV-1)
class _Html(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hrefs, self.ids = [], set()

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == "a" and d.get("href") is not None:
            self.hrefs.append(d["href"])
        for key in ("id", "name"):
            if d.get(key):
                self.ids.add(d[key])


def _crawl(site):
    """Обход всех *.html (кроме 404.html). Возвращает ok=(страница, href, цель-каталог/файл),
    broken=(страница, href, причина), число якорей и число якорей без id на целевой странице."""
    pages = {}
    for p in sorted(site.rglob("*.html")):
        rel = p.relative_to(site).as_posix()
        if rel != "404.html":
            h = _Html()
            h.feed(p.read_text(encoding="utf-8"))
            pages[rel] = h
    ok, broken, internal, anchored, anchor_missing = [], [], 0, 0, 0
    for page in sorted(pages):
        for href in pages[page].hrefs:
            if href.startswith(SKIP_SCHEMES) or href.startswith("#"):
                continue
            internal += 1
            path, _, frag = href.partition("#")
            path = unquote(path.split("?", 1)[0])
            if path.startswith("/"):
                if not path.startswith(PREFIX):
                    broken.append((page, href, "абсолютный путь без префикса"))
                    continue
                joined = posixpath.normpath(path[len(PREFIX):] or ".")
            else:
                joined = posixpath.normpath(posixpath.join(posixpath.dirname(page), path) if path
                                            else posixpath.dirname(page) or ".")
            if joined == ".." or joined.startswith("../"):
                broken.append((page, href, "выход за пределы сайта"))
                continue
            if (site / joined).is_file():
                tgt = joined
            elif (site / joined / "index.html").is_file():
                tgt = "index.html" if joined == "." else f"{joined}/index.html"
            else:
                broken.append((page, href, f"нет {joined} ни файлом, ни каталогом с index.html"))
                continue
            ok.append((page, href, joined))
            if frag:
                anchored += 1
                tp = pages.get(tgt)
                if tp is not None and frag not in tp.ids:
                    anchor_missing += 1
    return {"pages": len(pages), "internal": internal, "ok": ok, "broken": broken,
            "anchored": anchored, "anchor_missing": anchor_missing}


def _fmt(items, limit=30):
    lines = [f"  {p} → {h} ({why})" for p, h, why in items[:limit]]
    return "\n".join(lines) + (f"\n  … ещё {len(items) - limit}" if len(items) > limit else "")


# ---------------------------------------------------------------- mkdocs и worktree
def _mkdocs_exe():
    env = os.environ.get("B30_MKDOCS")
    if env:
        if Path(env).is_file():
            return env
        pytest.skip(f"B30_MKDOCS не указывает на файл: {env}")
    venv = ROOT / ".venv-site"
    exe = venv / "bin" / "mkdocs"
    if exe.is_file():
        return str(exe)
    try:
        r = subprocess.run([sys.executable, "-m", "venv", str(venv)], capture_output=True, text=True,
                           encoding="utf-8", timeout=300)
        if r.returncode:
            pytest.skip(f"не создан .venv-site: {r.stderr[-800:]}")
        r = subprocess.run([str(venv / "bin" / "pip"), "install", "-q", "-r",
                            str(ROOT / "site" / "requirements.txt")],
                           capture_output=True, text=True, encoding="utf-8", timeout=900)
    except subprocess.TimeoutExpired:
        pytest.skip("установка mkdocs не уложилась в 900 с")
    if r.returncode or not exe.is_file():
        pytest.skip(f"установка mkdocs не удалась (код {r.returncode}): {r.stderr[-800:]}")
    return str(exe)


@pytest.fixture(scope="module")
def mk():
    return _mkdocs_exe()


@pytest.fixture(scope="module")
def pair():
    """BASE и REV: worktree во временной папке, build_site.py в каждом (код 0). Удаление в finally."""
    tmp = Path(tempfile.mkdtemp(prefix="b30-"))
    wts = {"base": tmp / "base", "rev": tmp / "rev"}
    added = []
    try:
        for name, rev in (("base", BASE), ("rev", REV)):
            _git("worktree", "add", "--detach", str(wts[name]), rev)
            added.append(wts[name])
            r = build_site(wts[name]).proc  # BASE до Q10 не знает SITE_BUILD_DIR: dest=None
            assert r.returncode == 0, f"сборка {name}: код {r.returncode}\n{r.stderr[-2000:]}"
        yield {"tmp": tmp, **wts}
    finally:
        for wt in added:
            subprocess.run(["git", "worktree", "remove", "--force", str(wt)], cwd=ROOT,
                           capture_output=True, text=True, encoding="utf-8")
        shutil.rmtree(tmp, ignore_errors=True)


@pytest.fixture(scope="module")
def html(mk, pair):
    """mkdocs build для BASE и REV из их site_build (абсолютный путь вывода во временной папке)."""
    out = {}
    for name in ("base", "rev"):
        wt = pair[name]
        dest = pair["tmp"] / f"site_out_{name}"
        r = subprocess.run([mk, "build", "-f", str(wt / "site_build" / "mkdocs.yml"), "-d", str(dest)],
                           cwd=str(wt), capture_output=True, text=True, encoding="utf-8", timeout=900)
        out[name] = {"code": r.returncode, "log": r.stdout + r.stderr, "dir": dest}
    return out


# ---------------------------------------------------------------- INV-1 (slow)
@pytest.mark.slow
def test_inv_1_rev_mkdocs_build_exit_0_without_link_warnings(html):
    """INV-1: mkdocs build на REV — код 0; нет строк с WARNING и «contains a link»."""
    r = html["rev"]
    assert r["code"] == 0, f"mkdocs build REV: код {r['code']}\n{r['log'][-3000:]}"
    lines = r["log"].split("\n")
    bad = [ln for ln in lines if "WARNING" in ln and "contains a link" in ln]
    assert not bad, f"строки «contains a link»: {bad[:10]}"
    warnings.warn(f"INV-1 REV: mkdocs код 0; строк WARNING: {sum('WARNING' in ln for ln in lines)}; "
                  f"со «contains a link»: 0")


@pytest.mark.slow
def test_inv_1_rev_zero_broken_internal_links(html):
    """INV-1 (критерий 2): обход HTML REV — 0 битых внутренних href."""
    res = _crawl(html["rev"]["dir"])
    assert res["pages"] > 0, "в сборке REV нет HTML-страниц"
    assert not res["broken"], f"битых внутренних href на REV: {len(res['broken'])}\n{_fmt(res['broken'])}"
    warnings.warn(f"INV-1 REV: страниц {res['pages']}, внутренних href {res['internal']}, "
                  f"разрешено {len(res['ok'])}, битых 0; якорей с #: {res['anchored']}, "
                  f"без id на целевой странице: {res['anchor_missing']} (информация, не assert)")


@pytest.mark.slow
def test_inv_1_rev_control_links_resolve(html):
    """INV-1 (критерий 1): на course-1/l17/ есть href в course-1/l04 и в course-1/l17-playbook/lifecycle-and-roles."""
    res = _crawl(html["rev"]["dir"])
    targets = {joined for page, _, joined in res["ok"] if page == CTRL_PAGE}
    missing = [t for t in CTRL_TARGETS if t not in targets]
    assert not missing, f"с {CTRL_PAGE} не разрешаются: {missing}"


@pytest.mark.slow
def test_inv_1_detector_base_build_finds_control_links_broken(html):
    """INV-1 (детектирующая сила): тот же обход на сборке BASE находит контрольные href битыми."""
    assert html["base"]["code"] == 0, f"mkdocs build BASE: код {html['base']['code']}"
    res = _crawl(html["base"]["dir"])
    bad_hrefs = {h for p, h, _ in res["broken"] if p == CTRL_PAGE}
    missing = [h for h in CTRL_BASE_HREFS if h not in bad_hrefs]
    assert not missing, f"на BASE контрольные href не найдены среди битых: {missing}; битых на {CTRL_PAGE}: {sorted(bad_hrefs)}"
    assert res["broken"], "на BASE нет битых ссылок: обход не детектирует дефект"
    warnings.warn(f"BASE: битых внутренних href {len(res['broken'])}; на {CTRL_PAGE} битые: {sorted(bad_hrefs)}")


# ---------------------------------------------------------------- INV-2 (быстрый)
@pytest.fixture(scope="module")
def site_root(built_site):
    """Сборка сайта в ROOT (код 0) — site_build в рабочем дереве."""
    r = built_site.proc
    assert r.returncode == 0, f"build_site.py: код {r.returncode}\n{r.stderr[-2000:]}"
    return built_site.out


def _page_md(site, page):
    return _md_cells_of_nb(site / "docs" / page)


@pytest.mark.parametrize("page", PAGES)
def test_inv_2_no_ipynb_or_md_paths_in_md_cells(site_root, page):
    """INV-2 (а): ни одна относительная ссылка в md-ячейке страницы-ноутбука не ведёт на .ipynb/.md."""
    bad = [t for t in _rel_links(_page_md(site_root, page)) if re.search(r"\.(ipynb|md)$", t.split("#", 1)[0])]
    assert not bad, f"ссылки с .ipynb/.md: {bad}"


@pytest.mark.parametrize("page", PAGES)
def test_inv_2_relative_links_resolve_by_r1(site_root, page):
    """INV-2 (б): каждая относительная ссылка разрешается от page_url(страница) в существующую страницу
    или файл docs; форма — URL каталога (завершающий /)."""
    docs, base = site_root / "docs", _page_url(page)
    bad = []
    for t in _rel_links(_page_md(site_root, page)):
        path = t.split("#", 1)[0]
        if path == "":
            continue
        if _site_file(docs, base, path) is None:
            bad.append(f"{t} → не разрешается")
        elif not path.endswith("/"):
            bad.append(f"{t} → не форма R1 (нет завершающего /)")
    assert not bad, f"{page}: {bad}"


@pytest.mark.parametrize("page", PAGES)
def test_inv_2_r1_count_equals_source_site_links(site_root, page):
    """INV-2 (в): число ссылок R1 на странице равно числу D3-ссылок на папки занятий/курсов и
    `playbook/` в md-ячейках исходного ноутбука (вариант: счёт по источнику, без сборки BASE)."""
    src = _md_cells_of_nb(ROOT / LESSON_BY_PAGE[page]["nb"])
    src_n = _source_site_links(src)
    docs, base = site_root / "docs", _page_url(page)
    # Ссылка `./` на саму страницу («Исходник на GitHub» в шапке ноутбука) не из D3/playbook и не R1:
    # она исключается из счёта страницы (см. отчёт тестера B30, дефект вне B30).
    page_n = sum(1 for t in _rel_links(_page_md(site_root, page))
                 if t.split("#", 1)[0].endswith("/") and _site_file(docs, base, t) not in (None, page))
    assert page_n == src_n, f"на странице R1: {page_n}, в источнике: {src_n}"


# ---------------------------------------------------------------- INV-3 (slow)
def _files(d):
    return {p.relative_to(d).as_posix() for p in d.rglob("*") if p.is_file()}


def _nb_cells(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


@pytest.mark.slow
def test_inv_3_site_file_set_equal(pair):
    """INV-3 (критерий 4): состав файлов site_build BASE и REV совпадает."""
    B, R = _files(pair["base"] / "site_build"), _files(pair["rev"] / "site_build")
    assert B == R, f"только в BASE: {sorted(B - R)[:10]}; только в REV: {sorted(R - B)[:10]}"


@pytest.mark.slow
def test_inv_3_mkdocs_yml_and_other_files_bytes_equal(pair):
    """INV-3: mkdocs.yml побайтно равен; прочие файлы (не md/ipynb страниц) тоже побайтно равны."""
    B, R = pair["base"] / "site_build", pair["rev"] / "site_build"
    assert (B / "mkdocs.yml").read_bytes() == (R / "mkdocs.yml").read_bytes(), "mkdocs.yml отличается"
    other = [f for f in _files(B) if f != "mkdocs.yml" and not f.endswith((".md", ".ipynb"))]
    diff = [f for f in other if (B / f).read_bytes() != (R / f).read_bytes()]
    assert not diff, f"побайтно отличаются: {diff[:10]}"


@pytest.mark.slow
def test_inv_3_md_pages_equal_or_only_blob_lines_differ(pair):
    """INV-3: docs/**/*.md равны, либо каждая отличающаяся строка REV содержит ссылку на blob (R3)."""
    B, R = pair["base"] / "site_build", pair["rev"] / "site_build"
    bad = []
    for rel in sorted(f for f in _files(B) if f.startswith("docs/") and f.endswith(".md")):
        b = (B / rel).read_text(encoding="utf-8").split("\n")
        r = (R / rel).read_text(encoding="utf-8").split("\n")
        if b == r:
            continue
        if len(b) != len(r):
            bad.append(f"{rel}: число строк {len(b)} → {len(r)}")
            continue
        for x, y in zip(b, r):
            if x != y and (BLOB not in y or BLOB in x):
                bad.append(f"{rel}: строка вне R3: {y[:120]!r}")
                break
    assert not bad, "\n".join(bad[:20])


@pytest.mark.slow
def test_inv_3_notebook_pages_differ_only_in_link_targets(pair):
    """INV-3: docs/course-*/*.ipynb — те же метаданные, число и типы ячеек, code-ячейки равны,
    md-ячейки равны после замены `](…)` на `]()`."""
    B, R = pair["base"] / "site_build", pair["rev"] / "site_build"
    nbs = sorted(f for f in _files(B) if re.match(r"docs/course-\d/[^/]+\.ipynb$", f))
    assert nbs, "в BASE нет страниц-ноутбуков"
    assert nbs == sorted(f for f in _files(R) if re.match(r"docs/course-\d/[^/]+\.ipynb$", f))
    bad = []
    for rel in nbs:
        bn, rn = _nb_cells(B / rel), _nb_cells(R / rel)
        if {k: v for k, v in bn.items() if k != "cells"} != {k: v for k, v in rn.items() if k != "cells"}:
            bad.append(f"{rel}: метаданные ноутбука")
        bc, rc = bn["cells"], rn["cells"]
        if len(bc) != len(rc) or [c["cell_type"] for c in bc] != [c["cell_type"] for c in rc]:
            bad.append(f"{rel}: число или типы ячеек")
            continue
        for i, (b, r) in enumerate(zip(bc, rc)):
            if b["cell_type"] == "markdown":
                if ANY_LINK.sub("]()", _j(b.get("source", ""))) != ANY_LINK.sub("]()", _j(r.get("source", ""))):
                    bad.append(f"{rel}: md-ячейка {i} различается вне ссылок")
            elif json.dumps(b, sort_keys=True) != json.dumps(r, sort_keys=True):
                bad.append(f"{rel}: {b['cell_type']}-ячейка {i} различается")
    assert not bad, "\n".join(bad[:20])


# B13-P6 (спека B13-P6, «Решение формана 4»): PAGES строится по текущему корпусу, а сборки BASE/REV задачи B30 старше
# П5/П6. INV-3 сравнивает страницы, которые есть в обеих сборках; страница, которой нет хотя бы в одной сборке, допустима
# только для занятия, папки которого нет на BASE (множество «новых» страниц = страницы таких занятий), иначе — красный.
def inv3_common_pages(base_root, rev_root, pages):
    """(страницы в обеих сборках, нарушения). base_root/rev_root — корни worktree со сборкой в site_build/."""
    B, R = Path(base_root) / "site_build", Path(rev_root) / "site_build"
    common, new = [], set()
    for page in pages:
        if (B / "docs" / page).is_file() and (R / "docs" / page).is_file():
            common.append(page)
        else:
            new.add(page)
    absent_on_base = {page for page in pages if not (Path(base_root) / LESSON_BY_PAGE[page]["folder"]).is_dir()}
    problems = [f"{page}: занятие есть на BASE, а страницы нет в одной из сборок" for page in sorted(new - absent_on_base)]
    problems += [f"{page}: занятия нет на BASE, а страница есть в обеих сборках" for page in sorted(absent_on_base - new)]
    return common, problems


def test_inv_3_common_pages_detector(tmp_path):
    """B13-P6 детектор: страница занятия, существующего на BASE, удалена из REV -> нарушение; страница занятия,
    которого нет на BASE и нет в сборках, -> допустима."""
    old, new = LESSONS[0], LESSONS[-1]
    base, rev = tmp_path / "base", tmp_path / "rev"
    (base / old["folder"]).mkdir(parents=True)
    for root in (base, rev):
        (root / "site_build" / "docs" / old["page"]).parent.mkdir(parents=True, exist_ok=True)
        (root / "site_build" / "docs" / old["page"]).write_text("{}", encoding="utf-8")
    common, problems = inv3_common_pages(base, rev, [old["page"], new["page"]])
    assert common == [old["page"]] and problems == [], (common, problems)
    (rev / "site_build" / "docs" / old["page"]).unlink()
    _, problems = inv3_common_pages(base, rev, [old["page"], new["page"]])
    assert any(old["page"] in x for x in problems), problems


@pytest.mark.slow
def test_inv_3_changed_pages_equal_expected_set(pair):
    """INV-3: множество страниц-ноутбуков, где md-ячейки различаются, равно множеству страниц с
    относительными ссылками .ipynb/.md в BASE или ссылками R3 (файл репозитория вне публикации).
    B13-P6: сравниваются страницы, которые есть в обеих сборках (inv3_common_pages)."""
    B, R = pair["base"] / "site_build", pair["rev"] / "site_build"
    pages, problems = inv3_common_pages(pair["base"], pair["rev"], PAGES)
    assert not problems, "\n".join(problems)
    changed, expected = set(), set()
    for page in pages:
        rel = f"docs/{page}"
        bmd, rmd = _page_md(B, page), _page_md(R, page)
        if bmd != rmd:
            changed.add(page)
        base_dir = pair["base"] / LESSON_BY_PAGE[page]["folder"]
        for t in _rel_links(bmd):
            path = unquote(t.split("#", 1)[0])
            if path.endswith((".ipynb", ".md")):
                expected.add(page)
            elif path and (base_dir / path).is_file():
                expected.add(page)
    assert changed == expected, f"лишние изменения: {sorted(changed - expected)}; не изменились: {sorted(expected - changed)}"
    warnings.warn(f"INV-3: страниц с изменёнными md-ячейками: {len(changed)} из {len(pages)}")


# ---------------------------------------------------------------- INV-4 (быстрый)
def test_inv_4_task_files_within_allowed_list():
    """INV-4 (критерий 5): файлы коммитов «B30:» входят в список «Входит» из спеки."""
    bad = sorted(f for f in TASK_FILES if not any(fnmatch.fnmatch(f, pat) for pat in ALLOWED))
    assert not bad, f"файлы вне списка: {bad}"


def test_inv_4_no_course_paths_or_notebooks_in_task_files():
    """INV-4: в файлах задачи нет *.ipynb и путей под `1. ` / `2. `."""
    bad = sorted(f for f in TASK_FILES if f.endswith(".ipynb") or f.startswith(("1. ", "2. ")))
    assert not bad, f"запрещённые файлы: {bad}"


# ---------------------------------------------------------------- INV-5 (быстрый, регрессия)
def test_inv_5_build_site_exit_0_and_lessons_29(built_site):
    """INV-5 (критерий 6): python3 site/build_site.py — код 0, в выводе «lessons: 24»
    (ADR 0029: Курс II вынесен в отдельный репозиторий, было 29; B13-P5: смена ожидаемого состояния 22 → 23, П5 создан;
    B13-P6: 23 → 24, П6 создан)."""
    r = built_site.proc
    assert r.returncode == 0, f"код {r.returncode}\n{r.stderr[-2000:]}"
    assert "lessons: 24" in r.stdout, f"нет строки «lessons: 24»: {r.stdout[-500:]}"


def test_inv_5_regression_nested_runs_green():
    """INV-5: test_B01, test_B14a -k inv_5 и test_B17site -m «not slow» зелёные (подпроцессы)."""
    for args in (["tests/test_B01.py"], ["tests/test_B14a.py", "-k", "inv_5"],
                 ["tests/test_B17site.py", "-m", "not slow"]):
        r = subprocess.run([sys.executable, "-m", "pytest", *args, "-q", "-p", "no:cacheprovider"],
                           cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
        assert r.returncode == 0, f"{args}: код {r.returncode}\n{r.stdout[-3000:]}"


# ---------------------------------------------------------------- INV-6 (быстрый, контентный)
def _rev_ls(pattern):
    return [f for f in _git("ls-tree", "-r", "--name-only", REV, "docs/decisions").splitlines()
            if re.match(pattern, f)]


def test_inv_6_adr_0016_on_rev_describes_r1_r2_r3_and_choice():
    """INV-6 (критерий 7): docs/decisions/0016-*.md на REV содержит R1, R2, R3, use_directory_urls,
    mkdocs-jupyter и «хук» (выбор «сборщик, а не хук»)."""
    names = _rev_ls(r"docs/decisions/0016-.*\.md$")
    assert len(names) == 1, f"ADR 0016 на REV: {names}"
    text = _git("show", f"{REV}:{names[0]}")
    for s in ("R1", "R2", "R3", "use_directory_urls", "mkdocs-jupyter", "хук"):
        assert s in text, f"в ADR 0016 нет «{s}»"


def test_inv_6_adr_0015_on_rev_refers_to_b30_and_0016():
    """INV-6: в ADR 0015 на REV есть фраза-ссылка на B30 и ADR 0016 (дополнение B17-site)."""
    names = _rev_ls(r"docs/decisions/0015-.*\.md$")
    assert len(names) == 1, f"ADR 0015 на REV: {names}"
    text = _git("show", f"{REV}:{names[0]}")
    assert "B30" in text and "0016" in text, "в ADR 0015 нет B30 и 0016"
