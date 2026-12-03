"""Тесты B17-site: публикация плейбука занятия на сайте (ADR 0015 D1, дополнение B17-site).
INV-1…INV-6 из specs/B17-site.md.

Объекты проверки:
- Коммиты задачи — тема начинается с «B17-site:». BASE = родитель первого из них, REV = последний
  (env B17SITE_REV переопределяет). Файлы задачи — объединение файлов коммитов против их родителей.
- Корпус плейбуков — рабочее дерево ROOT: все `[12]. */<занятие>/playbook/*.md` (без подпапок).
  INV-1…INV-3: источники корпуса — рабочее дерево (B17b), как и сборка сайта; из REV — ADR, PROGRESS, INV-4.
  Непустота и наличие 1.17 проверяются на корпусе, а не по захардкоженному занятию.
- Сайт: фикстура `site` один раз запускает `python -I site/build_site.py` в ROOT (код 0) и читает
  `site_build/`. Env B17SITE_BUILT=<папка> — читать уже собранный сайт вместо сборки; нужно только
  для проверки детектирующей силы (сборка BASE в временной worktree), в обычном прогоне не задаётся.
- Ссылки: regex из спеки (скобки в markdown-ссылке, без пробелов в цели); относительная — не начинается
  с http, #, mailto:.
- INV-4: две сборки сайта в git worktree (BASE и REV) во временной папке tempfile; worktree
  удаляются в finally. Тест помечен slow.
- INV-5: вложенные прогоны pytest. Полный not-slow набор запускается без этого файла (иначе рекурсия).
  Полный набор — slow; быстрая часть — test_B14a -k inv_5 и test_B01.
- Текст ссылок в детекторе D3 процент-кодирован в исходниках (`%20`), поэтому сравнение путей — после unquote.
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
from pathlib import Path
from urllib.parse import unquote

import pytest

ROOT = Path(__file__).resolve().parents[1]
TASK = "B17-site:"
C1 = "1. Дизайн и анализ экспериментов"
ADR = "docs/decisions/0015-b17-experiment-process.md"
PROGRESS = "docs/PROGRESS.md"
D3 = "https://github.com/Alberelloo/Hypothesis-Testing-Course/tree/main/"
LINK = re.compile(r"\]\(([^)\s]+)\)")
ANY_LINK = re.compile(r"\]\([^)]*\)")
ALLOWED = [  # «Можно менять» из specs/B17-site.md
    "site/build_site.py", ADR, PROGRESS, "IMPROVEMENT-BACKLOG.md", "specs/B17-site.md", "specs/B17a.md",
    "tests/test_B17site.py", "tests/README.md", "reports/*-B17-site.md",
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
assert COMMITS, "нет коммитов с темой «B17-site:»"
BASE = f"{COMMITS[0]}^"
REV = os.environ.get("B17SITE_REV", COMMITS[-1])
TASK_FILES = set().union(*(_files_of(c) for c in COMMITS))


def _rev_text(path, rev=None):
    return _git("show", f"{rev or REV}:{path}").replace("\r\n", "\n")


def _read(path):
    return Path(path).read_text(encoding="utf-8").replace("\r\n", "\n")


def _j(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _md_cells(nb_text):
    nb = json.loads(nb_text)
    return [_j(c.get("source", "")) for c in nb["cells"] if c.get("cell_type") == "markdown"]


# ---------------------------------------------------------------- корпус плейбуков
def _corpus(root):
    """Все файлы `playbook/*.md` (без подпапок) во всех занятиях обоих курсов."""
    out = []
    for cdir in sorted(p for p in root.iterdir() if p.is_dir() and re.match(r"^[12]\. ", p.name)):
        n = int(cdir.name[0])
        for folder in sorted(p for p in cdir.iterdir() if p.is_dir()):
            m = re.match(r"^(\d+|П\d+)\. ", folder.name)
            if not m:
                continue
            raw = m.group(1)
            if raw.startswith("П"):
                kind, num = "practice", int(raw[1:])
                slug, lid = f"p{num}", f"{n}.П{num}"
                nb = "practice.ipynb"
            else:
                kind, num = "theory", int(raw)
                slug, lid = f"l{num:02d}", f"{n}.{num:02d}"
                nb = "lecture.ipynb"
            pb = folder / "playbook"
            files = sorted(p.name for p in pb.glob("*.md") if p.is_file()) if pb.is_dir() else []
            folder_rel = folder.relative_to(root).as_posix()
            for f in files:
                out.append({
                    "course": n, "lid": lid, "slug": slug, "kind": kind, "file": f,
                    "folder": folder_rel, "src": f"{folder_rel}/playbook/{f}",
                    "nb": f"{folder_rel}/{nb}", "readme": f"{folder_rel}/README.md",
                    "page": f"course-{n}/{slug}-playbook/{f}", "lesson_page": f"course-{n}/{slug}.ipynb",
                })
    return out


CORPUS = _corpus(ROOT)
LESSON_IDS = sorted({e["lid"] for e in CORPUS})
LESSON_ENTRIES = {lid: [e for e in CORPUS if e["lid"] == lid] for lid in LESSON_IDS}
PAGE_IDS = [e["page"] for e in CORPUS]


def _h1(text):
    return text.split("\n")[0].removeprefix("# ").replace('"', "'")


@pytest.fixture(scope="module")
def site():
    """Сборка сайта один раз (код 0). Возвращает папку site_build."""
    override = os.environ.get("B17SITE_BUILT")
    if override:
        return Path(override)
    r = subprocess.run([sys.executable, str(ROOT / "site" / "build_site.py")], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, f"build_site.py: код {r.returncode}\n{r.stderr}"
    return ROOT / "site_build"


# ---------------------------------------------------------------- структура корпуса
def test_inv_1_corpus_nonempty_and_contains_1_17():
    """Корпус по рабочему дереву: непустой, содержит 1.17 (не захардкожено на одно занятие)."""
    assert CORPUS, "нет ни одного playbook/*.md в корпусе"
    assert "1.17" in LESSON_IDS, f"1.17 нет в корпусе: {LESSON_IDS}"


# ---------------------------------------------------------------- INV-1
@pytest.mark.parametrize("e", CORPUS, ids=PAGE_IDS)
def test_inv_1_page_exists(site, e):
    """INV-1: для каждого L и f существует site_build/docs/PB_PAGE(L, f)."""
    p = site / "docs" / e["page"]
    assert p.is_file(), f"нет страницы {p}"


@pytest.mark.parametrize("e", CORPUS, ids=PAGE_IDS)
def test_inv_1_text_equals_source_except_links(site, e):
    """INV-1: после замены всех `](…)` на `]()` текст страницы равен тексту источника (REV)."""
    src = ANY_LINK.sub("]()", _read(ROOT / e["src"]))
    page = ANY_LINK.sub("]()", _read(site / "docs" / e["page"]))
    assert src == page, "тексты различаются вне ссылок"


@pytest.mark.parametrize("lid", LESSON_IDS)
def test_inv_1_nav_block_directly_after_lesson(site, lid):
    """INV-1: в mkdocs.yml строки плейбука сразу после строки занятия, по одной на файл, sorted()."""
    lines = _read(site / "mkdocs.yml").split("\n")
    entries = LESSON_ENTRIES[lid]
    page = entries[0]["lesson_page"]
    idx = [i for i, ln in enumerate(lines) if ln.rstrip().endswith(": " + page)]
    assert len(idx) == 1, f"строк занятия {page}: {len(idx)}"
    i = idx[0]
    expected = [f'    - "{lid} · {_h1(_read(ROOT / e["src"]))}": {e["page"]}' for e in entries]
    assert lines[i + 1:i + 1 + len(expected)] == expected, "блок nav после занятия не совпадает"
    nxt = lines[i + 1 + len(expected)] if i + 1 + len(expected) < len(lines) else ""
    assert "-playbook/" not in nxt, f"строка после блока — тоже плейбук: {nxt!r}"
    assert nxt == "" or nxt.startswith(('    - "', '  - ')), f"после блока не строка занятия/курса: {nxt!r}"


def test_inv_1_nav_playbook_line_count_equals_corpus(site):
    """INV-1: число строк nav с `-playbook/` равно числу файлов плейбука в корпусе."""
    lines = _read(site / "mkdocs.yml").split("\n")
    n = sum("-playbook/" in ln for ln in lines)
    assert n == len(CORPUS), f"строк nav с -playbook/: {n}, файлов в корпусе: {len(CORPUS)}"


# ---------------------------------------------------------------- INV-2
def _page_md(site, page):
    return "\n".join(_md_cells(_read(site / "docs" / page)))


def _resolve(page, target):
    return posixpath.normpath(posixpath.dirname(page) + "/" + unquote(target.split("#")[0]))


def _page_url(page):
    """R1 (ADR 0016): URL каталога страницы-ноутбука: course-1/l17.ipynb -> course-1/l17/."""
    return re.sub(r"\.ipynb$", "", page) + "/"


def _resolve_url(site, page, target):
    """R1 (ADR 0016): ссылка со страницы-ноутбука разрешается от page_url(page), а не от папки файла.
    Возвращает путь существующего файла в docs (<t>.md, <t>.ipynb или <t>/index.md; корень — index.md)
    или None, если ни один не существует. Форма `l17-playbook/x.md` от страницы `course-1/l17/` не разрешается."""
    t = posixpath.normpath(posixpath.join(_page_url(page), unquote(target.split("#")[0])))
    if t.startswith(".."):
        return None
    for cand in (f"{t}.md", f"{t}.ipynb", posixpath.join(t, "index.md")):
        cand = posixpath.normpath(cand)
        if (site / "docs" / cand).is_file():
            return cand
    return None


def _is_rel(t):
    return not t.startswith(("http", "#", "mailto:"))


@pytest.mark.parametrize("lid", LESSON_IDS)
def test_inv_2_no_bare_playbook_links_on_lesson_page(site, lid):
    """INV-2: в markdown-ячейках страницы занятия 0 вхождений `](playbook/`."""
    page = LESSON_ENTRIES[lid][0]["lesson_page"]
    assert "](playbook/" not in _page_md(site, page)


@pytest.mark.parametrize("lid", LESSON_IDS)
def test_inv_2_relative_playbook_links_resolve(site, lid):
    """INV-2: каждая относительная ссылка с `-playbook/` на странице занятия ведёт в существующий файл."""
    page = LESSON_ENTRIES[lid][0]["lesson_page"]
    targets = [t for t in LINK.findall(_page_md(site, page)) if _is_rel(t) and "-playbook/" in t]
    bad = [t for t in targets if _resolve_url(site, page, t) is None]
    assert not bad, f"не разрешаются по R1: {bad}"


@pytest.mark.parametrize("lid", LESSON_IDS)
def test_inv_2_links_cover_referenced_playbook_pages(site, lid):
    """INV-2: множество целей ⊇ PB_PAGE(L, f) для всех f, на которые есть ссылка в источнике.
    Для 1.17 — оба файла плейбука."""
    entries = LESSON_ENTRIES[lid]
    page = entries[0]["lesson_page"]
    src_md = "\n".join(_md_cells(_read(ROOT / entries[0]["nb"])))
    refs = set(re.findall(r"\]\(playbook/([^)\s#]+)", src_md))
    targets = {_resolve_url(site, page, t) for t in LINK.findall(_page_md(site, page)) if _is_rel(t)} - {None}
    need = {f"course-{entries[0]['course']}/{entries[0]['slug']}-playbook/{f}" for f in refs}
    missing = need - targets
    assert not missing, f"не покрыты ссылками: {sorted(missing)}"
    if lid == "1.17":
        all_pages = {e["page"] for e in entries}
        assert all_pages <= targets, f"1.17: оба файла должны быть достижимы; нет {sorted(all_pages - targets)}"


@pytest.mark.parametrize("lid", LESSON_IDS)
def test_inv_2_count_equals_source_notebook(site, lid):
    """INV-2: число ссылок на плейбук на странице равно числу `](playbook/` в md-ячейках ноутбука.
    README занятия тоже проверяется: INV-2 считает только ноутбук, поэтому в README ссылок быть не должно."""
    entries = LESSON_ENTRIES[lid]
    page = entries[0]["lesson_page"]
    nb_refs = len(re.findall(r"\]\(playbook/", "\n".join(_md_cells(_read(ROOT / entries[0]["nb"])))))
    readme_refs = len(re.findall(r"\]\(playbook/", _read(ROOT / entries[0]["readme"])))
    page_refs = sum("-playbook/" in t for t in LINK.findall(_page_md(site, page)))
    assert readme_refs == 0, "в README появились ссылки на playbook/: счёт INV-2 нужно пересмотреть"
    assert page_refs == nb_refs, f"на странице {page_refs}, в ноутбуке {nb_refs}"


# ---------------------------------------------------------------- INV-3
@pytest.mark.parametrize("e", CORPUS, ids=PAGE_IDS)
def test_inv_3_no_github_tree_links_in_playbook_page(site, e):
    """INV-3: в странице плейбука 0 вхождений D3-ссылок на tree/main/."""
    assert D3 not in _read(site / "docs" / e["page"])


@pytest.mark.parametrize("e", CORPUS, ids=PAGE_IDS)
def test_inv_3_relative_links_resolve(site, e):
    """INV-3: каждая относительная ссылка страницы плейбука разрешается в существующий файл docs/."""
    page = e["page"]
    rel = [t for t in LINK.findall(_read(site / "docs" / page)) if _is_rel(t) and t.split("#")[0]]
    bad = [t for t in rel if not (site / "docs" / _resolve(page, t)).is_file()]
    assert not bad, f"не разрешаются: {bad}"


@pytest.mark.parametrize("e", CORPUS, ids=PAGE_IDS)
def test_inv_3_ipynb_and_index_links_not_lost(site, e):
    """INV-3: число ссылок на *.ipynb и index.md на странице равно числу D3-ссылок в источнике."""
    src = _read(ROOT / e["src"])
    d3_src = len(re.findall(r"\]\(" + re.escape(D3) + r"[^)\s]*\)", src))
    page = _read(site / "docs" / e["page"])
    to_site = sum(1 for t in LINK.findall(page) if _is_rel(t) and re.search(r"(\.ipynb|index\.md)$", t.split("#")[0]))
    assert d3_src > 0, "в источнике нет D3-ссылок: тест бессодержателен"
    assert to_site == d3_src, f"на странице {to_site} ссылок на ipynb/index.md, в источнике D3: {d3_src}"


# ---------------------------------------------------------------- INV-4 (slow)
def _files(d):
    return {p.relative_to(d).as_posix() for p in d.rglob("*") if p.is_file()}


def _build_in_worktree(wt):
    r = subprocess.run([sys.executable, "-I", str(wt / "site" / "build_site.py")], cwd=wt,
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, f"сборка в {wt}: код {r.returncode}\n{r.stderr}"
    return r.stdout


@pytest.mark.slow
def test_inv_4_site_unchanged_except_playbook():
    """INV-4: сборка до задачи (BASE) и после (REV) отличается только страницами плейбука,
    ссылками R2 на странице занятия и строками nav R3; прочие файлы побайтно равны."""
    tmp = Path(tempfile.mkdtemp(prefix="b17site-"))
    wts = {"base": tmp / "base", "rev": tmp / "rev"}
    try:
        _git("worktree", "add", "--detach", str(wts["base"]), BASE)
        _git("worktree", "add", "--detach", str(wts["rev"]), REV)
        out_base = _build_in_worktree(wts["base"])
        out_rev = _build_in_worktree(wts["rev"])
        assert [ln for ln in out_base.split("\n") if ln.startswith("lessons:")] == \
               [ln for ln in out_rev.split("\n") if ln.startswith("lessons:")], "строка lessons: изменилась"
        B = _files(wts["base"] / "site_build")
        R = _files(wts["rev"] / "site_build")
        corpus_rev = _corpus(wts["rev"])
        expected_new = {f"docs/{e['page']}" for e in corpus_rev}
        assert expected_new, "в REV нет плейбуков"
        assert R - B == expected_new, f"лишние/недостающие новые файлы: {sorted((R - B) ^ expected_new)}"
        assert B - R == set(), f"пропали файлы: {sorted(B - R)}"
        pages_done = set()
        for rel in sorted(B & R):
            bt = (wts["base"] / "site_build" / rel).read_bytes()
            rt = (wts["rev"] / "site_build" / rel).read_bytes()
            if rel == "mkdocs.yml":
                bl = bt.decode("utf-8").split("\n")
                rl = [ln for ln in rt.decode("utf-8").split("\n") if "-playbook/" not in ln]
                assert bl == rl, f"mkdocs.yml: различия вне строк -playbook/: {rel}"
                assert not any("-playbook/" in ln for ln in bl), "в BASE уже есть строки плейбука"
            elif re.match(r"docs/course-\d/[lp]\d+\.ipynb$", rel):
                stem = Path(rel).stem
                rt2 = rt.decode("utf-8").replace(f"]({stem}-playbook/", "](playbook/")
                assert rt2 == bt.decode("utf-8"), f"страница занятия отличается вне ссылок R2: {rel}"
                pages_done.add(rel)
            else:
                assert bt == rt, f"файл отличается побайтно: {rel}"
        assert "docs/course-1/l17.ipynb" in pages_done
    finally:
        for wt in wts.values():
            subprocess.run(["git", "worktree", "remove", "--force", str(wt)], cwd=ROOT,
                           capture_output=True, text=True, encoding="utf-8")
        shutil.rmtree(tmp, ignore_errors=True)
    assert str(tmp) not in _git("worktree", "list"), "worktree не удалены"


# ---------------------------------------------------------------- INV-5
def _pytest(*args):
    return subprocess.run([sys.executable, "-m", "pytest", *args, "-q", "-p", "no:cacheprovider"],
                          cwd=ROOT, capture_output=True, text=True, encoding="utf-8")


def test_inv_5_b14a_inv5_and_b01_green():
    """INV-5: pytest tests/test_B14a.py -k inv_5 и tests/test_B01.py зелёные (подпроцесс)."""
    for args in (["tests/test_B14a.py", "-k", "inv_5"], ["tests/test_B01.py"]):
        r = _pytest(*args)
        assert r.returncode == 0, f"{args}: код {r.returncode}\n{r.stdout[-3000:]}"


@pytest.mark.slow
def test_inv_5_not_slow_suite_green():
    """INV-5: pytest -m "not slow" tests/ зелёный. Этот файл исключён (иначе вложенный прогон
    снова запустит этот тест)."""
    r = _pytest("tests/", "-m", "not slow", "--ignore=tests/test_B17site.py")
    assert r.returncode == 0, f"код {r.returncode}\n{r.stdout[-3000:]}"


# ---------------------------------------------------------------- INV-6
def test_inv_6_task_files_within_allowed_list():
    """INV-6: файлы коммитов «B17-site:» входят в список «Можно менять»."""
    bad = sorted(f for f in TASK_FILES if not any(fnmatch.fnmatch(f, pat) for pat in ALLOWED))
    assert not bad, f"файлы вне списка: {bad}"


def test_inv_6_no_notebooks_or_course_paths_in_task_files():
    """INV-6: в файлах задачи нет *.ipynb и путей под `1. ` / `2. `."""
    bad = sorted(f for f in TASK_FILES if f.endswith(".ipynb") or f.startswith(("1. ", "2. ")))
    assert not bad, f"запрещённые файлы: {bad}"


def test_inv_6_adr_at_rev_has_addendum_markers():
    """INV-6: в ADR 0015 на REV есть B17-site, Colab, -playbook/; фраза «Плейбук не попадает на сайт…»
    заменена ссылкой на дополнение (R5)."""
    adr = _rev_text(ADR)
    for s in ("B17-site", "Colab", "-playbook/"):
        assert s in adr, f"в ADR нет подстроки {s!r}"
    assert "Плейбук не попадает на сайт" not in adr, "устаревшая фраза «Плейбук не попадает на сайт» осталась"


def test_inv_6_progress_at_rev_mentions_b17_site():
    """INV-6: в docs/PROGRESS.md на REV есть B17-site. Подстроки недостаточно: до задачи PROGRESS уже
    содержит «B17-site», поэтому дополнительно требуем, чтобы коммиты задачи добавили в PROGRESS
    строку с B17-site (запись о задаче, Definition of Done п. 4)."""
    assert "B17-site" in _rev_text(PROGRESS)
    added = []
    for c in COMMITS:
        diff = _git("show", "--format=", "-p", c, "--", PROGRESS)
        added += [ln for ln in diff.split("\n") if ln.startswith("+") and not ln.startswith("+++") and "B17-site" in ln]
    assert added, "коммиты задачи не добавили в PROGRESS строку с B17-site"
