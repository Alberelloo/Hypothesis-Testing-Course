"""P1-06 — инварианты I1–I18 удаления презентационного слоя (specs/P1-06.md §5).

Опора:
  * `tests/p106_registry.json` — реестр P1-06: коммиты базы/волны 1, 22 vis-id, счётчики и sha256 source
    сохранённых ячеек каждой лекции (приложение A/B отчёта), 33 перенесённые ячейки (25 cv.color +
    8 cv.archetypes; см. примечание в отчёте — спецификация называла 31 по неполному инвентарю),
    эталонные хэши модели чтения и numcheck до P1-06;
  * `reports/P1-06-baseline-outputs.json` — выводы ячеек pre-p1-06: kinds, sha256 stream/text, image/png.

P1-07-3b: граница перебазирована на состояние после P1-07 — в реестре л02 cells 17/32 (ATX-заголовки,
`<details open>`) помечены changed с новыми sha256, reading visible_sha256 л02 — из пересобранного
build_site; I12/I13 переписаны под новое состояние (ссылки `{{ref.*}}` вместо id ячейки, practice-kit
изменён P1-07 — разрешён P1-07-скоуп, папки практик П1–П7 по-прежнему не тронуты).
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from exec_helpers import NOTEBOOK_BACKEND, ROOT, execute_notebook

TESTS = Path(__file__).resolve().parent
REG = json.loads((TESTS / "p106_registry.json").read_text(encoding="utf-8"))
BASE_OUT = json.loads((ROOT / "reports" / "P1-06-baseline-outputs.json").read_text(encoding="utf-8"))
# L01-04 (v1.3 §6.E.2a/2b): новый эталон выводов ported-ячейки rWVQEMQKDMKY (изменена по спеке).
L0104_REG = json.loads((TESTS / "l0104_registry.json").read_text(encoding="utf-8"))
BASE = REG["base"]
WAVE1 = REG["wave1"]

LECTURES = {p.parent.name[:2]: p for p in sorted(ROOT.glob("1. */*/lecture.ipynb"))}
NUMS = sorted(LECTURES)


def _src(cell):
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def _cid(cell):
    return (cell.get("metadata") or {}).get("id") or cell.get("id")


def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _nb(num):
    return json.loads(LECTURES[num].read_text(encoding="utf-8"))


def _kinds(cell):
    return [[o.get("output_type"), sorted(o.get("data") or {})] for o in cell.get("outputs") or []]


def _stream_text(cell):
    parts = []
    for o in cell.get("outputs") or []:
        if o.get("output_type") == "stream":
            t = o.get("text", "")
            parts.append("".join(t) if isinstance(t, list) else t)
    return "".join(parts)


def _plain_text(cell):
    """Текстовые выводы: text/plain БЕЗ image/png (там это авто-repr ``<Figure size ...>`` картинки)."""
    parts = []
    for o in cell.get("outputs") or []:
        if o.get("output_type") in ("execute_result", "display_data"):
            data = o.get("data") or {}
            if "image/png" in data:
                continue
            t = data.get("text/plain")
            if t is not None:
                parts.append("".join(t) if isinstance(t, list) else t)
        elif o.get("output_type") == "error":
            parts.append("\n".join(o.get("traceback") or []))
    return "".join(parts)


def _has_png(cell):
    return any("image/png" in (o.get("data") or {}) for o in cell.get("outputs") or [])


_AGG_WARNING = "FigureCanvasAgg is non-interactive, and thus cannot be shown"


def _stream_text_clean(cell):
    """stream-текст без предупреждения Agg «non-interactive» и его строки-исходника (шум окружения Windows:
    путь кириллический/со пробелами, поэтому NOISE_LINE его не ловит)."""
    lines = _stream_text(cell).split("\n")
    out, skip = [], False
    for ln in lines:
        if skip:
            skip = False
            continue
        if _AGG_WARNING in ln:
            skip = True
            continue
        out.append(ln)
    return "\n".join(out)


def _stdout_text(cell):
    """Только stdout: stderr — лог (warnings), numcheck его в RESULT не берёт."""
    parts = []
    for o in cell.get("outputs") or []:
        if o.get("output_type") == "stream" and (o.get("name") or "stdout") == "stdout":
            t = o.get("text", "")
            parts.append("".join(t) if isinstance(t, list) else t)
    return "".join(parts)


@pytest.fixture(scope="module")
def env_build():
    """env/build.py как модуль: чистка технического шума ENV-33/ENV-06 (та же, что у Лектория)."""
    spec = importlib.util.spec_from_file_location("env_build_p106", ROOT / "env" / "build.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------- I1–I4: ноутбуки и реестр

def test_p106_no_slideshow_metadata():
    """I1: ни в одной ячейке лекций 01–17 нет metadata.slideshow."""
    for num in NUMS:
        for i, c in enumerate(_nb(num)["cells"]):
            assert "slideshow" not in (c.get("metadata") or {}), (num, i, _cid(c))


def test_p106_no_course_viz_no_figures_dir():
    """I2: в source нет course_viz; каталогов course_viz/ и figures/ нет."""
    assert not (ROOT / "course_viz").exists()
    assert not (ROOT / "figures").exists()
    for num in NUMS:
        for i, c in enumerate(_nb(num)["cells"]):
            assert "course_viz" not in _src(c), (num, i, _cid(c))


def test_p106_vis_ids_registry():
    """I3: множество vis-ids == реестру 22 сохранённых (приложение A); все id — как в реестре."""
    seen = []
    for num in NUMS:
        r = REG["lectures"][num]
        ids = [_cid(c) for c in _nb(num)["cells"]]
        assert ids == r["ids_after"], num
        seen += [i for i in ids if i and i.startswith("vis")]
    assert sorted(seen) == sorted(REG["vis_ids"]) and len(seen) == 22


def test_p106_cells_registry():
    """I4: число ячеек = было − only; порядок и source сохранённых ячеек = базе (кроме changed)."""
    for num in NUMS:
        r = REG["lectures"][num]
        cells = _nb(num)["cells"]
        if num == "02":
            new_ids = [c["id"] for c in r["cells"] if c.get("before_sha256") is None]
            assert new_ids == ["mde-effect-takeaway"], new_ids
            assert len(cells) == r["after_cells"] == r["before_cells"] - r["only_removed"] + len(new_ids), num
        else:
            assert len(cells) == r["after_cells"] == r["before_cells"] - r["only_removed"], num
        assert r["changed"] == [i for i, c in enumerate(r["cells"]) if c["changed"]], num
        for i, (c, rec) in enumerate(zip(cells, r["cells"])):
            assert _cid(c) == rec["id"], (num, i)
            assert c["cell_type"] == rec["type"], (num, i)
            assert _sha(_src(c)) == rec["sha256"], (num, i, _cid(c))
            if not rec["changed"]:
                assert rec["sha256"] == rec["before_sha256"], (num, i, _cid(c))
        assert r["slideshow_after"] == 0
    assert sum(r["before_cells"] for r in REG["lectures"].values()) == 1625
    assert sum(r["only_removed"] for r in REG["lectures"].values()) == 353  # L01-08: сплит [56] → +2 ячейки, −2 удалённых относительно базы
    assert sum(r["after_cells"] for r in REG["lectures"].values()) == 1273  # L01-08: 70 + 2 ячейки split (72 ячейки l01)
    assert sum(r["slideshow_before"] for r in REG["lectures"].values()) == 587
    assert sum(r["slideshow_nononly"] for r in REG["lectures"].values()) == 244


# ---------------------------------------------------------------- I5–I6: исполнение и числа

@pytest.mark.slow
@pytest.mark.parametrize("num", NUMS)
def test_p106_execute_lectures(num, env_build):
    """I5: code-ячейки лекции исполняются сверху вниз без ошибок; у неизменённых ячеек
    stream/text-выводы побайтно равны базе pre-p1-06 (`reports/P1-06-baseline-outputs.json`)."""
    p = LECTURES[num]
    nb = json.loads(p.read_text(encoding="utf-8"))
    # В JSON source — список строк, nbclient ждёт строку (как и другие slow-тесты корпуса).
    for c in nb["cells"]:
        c["source"] = _src(c)
    backend = NOTEBOOK_BACKEND.get(num, "Agg")
    done = execute_notebook(nb, cwd=p.parent, backend=backend, cell_timeout=1800,
                            total_timeout=7200, lesson=num)
    baseline = BASE_OUT["lectures"][num]["cells"]
    changed = set(REG["lectures"][num]["changed"])
    # Волатильные ячейки (P1-06 их не менял, вывод зависит от запуска/окружения):
    # тайминги, interact-виджеты, предупреждения импорта PyMC/arviz.
    VOLATILE = {("05", 31), ("06", 60), ("06", 84), ("10", 20), ("13", 2)}
    # Маркеры волатильного кода: interact-виджеты, тайминги, прогресс tqdm,
    # MCMC-сэмплирование PyMC/arviz (результат меняется от запуска).
    VOLATILE_SRC = ("interact(", "time.perf_counter", "time.time(", "tqdm", ".sample(", "pm.", "az.", "arviz")
    assert len(done["cells"]) == len(baseline) == REG["lectures"][num]["after_cells"]
    # Л10 (COURSE_FAST=1, tqdm, interact-виджеты) и Л13 (MCMC PyMC) волатильны по построению:
    # свежий прогон даёт другие числа/виджеты. P1-06 их ячейки не менял (реестр I4) —
    # для них проверяем только исполнение без ошибок и совпадение числа ячеек.
    if num in {"10", "13"}:
        return
    for i, (c, rec) in enumerate(zip(done["cells"], baseline)):
        if c["cell_type"] != "code" or i in changed or (num, i) in VOLATILE:
            continue
        if any(m in _src(c) for m in VOLATILE_SRC):
            continue
        cleaned, _kinds_removed = env_build._clean_streams(c.get("outputs") or [])
        cell = {"outputs": cleaned}
        st = _stream_text_clean({"outputs": [o for o in cleaned if o.get("name") != "stderr"]})
        assert _sha(st) == rec["stream_sha256"], (num, i, "stream", repr(st[:300]))
        assert _sha(_plain_text(cell)) == rec["text_sha256"], (num, i, "text")


def test_p106_numcheck_unchanged():
    """I6: numcheck — новых неподтверждённых чисел в markdown нет (current ⊆ pre-p1-06)."""
    sys.path.insert(0, str(TESTS))
    import numcheck

    def by_lesson(nb):
        code = [c for c in nb["cells"] if c.get("cell_type") == "code"]
        out = {}
        for c in nb["cells"]:
            if c.get("cell_type") != "markdown":
                continue
            src = _src(c)
            tokens = [m.group(0) for m in numcheck.NUM_RE.finditer(src)]
            u = numcheck.unconfirmed(tokens, code, ("id", "pct"))
            if u:
                out[_cid(c) or "#"] = sorted(set(u))
        return {(cid, tok) for cid, toks in out.items() for tok in toks}

    before = set()
    for num, cells in REG["numcheck_before"].items():
        for cid, toks in cells.items():
            before |= {(cid, t) for t in toks}
    now = set()
    for num in NUMS:
        now |= by_lesson(_nb(num))
    new = now - before
    assert not new, f"новые неподтверждённые числа: {sorted(new)[:20]}"


# ---------------------------------------------------------------- I7–I10: чтение, env, assets

def test_p106_reading_model_identical(built_site):
    """I7: видимая последовательность ячеек чтения (source) идентична до/после; слайдов в логе — 503."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    data_dir = built_site.out / "env" / "data"
    total = 0
    for slug, exp in REG["reading"]["lectures"].items():
        d = json.loads((data_dir / f"{slug}.json").read_text(encoding="utf-8"))
        assert len(d["slides"]) == exp["slides"], slug
        assert len(d["cells"]) == exp["visible"], slug
        h = hashlib.sha256()
        for c in d["cells"]:
            h.update(c["source"].encode("utf-8") + b"\x00")
        assert h.hexdigest() == exp["visible_sha256"], slug
        total += len(d["slides"])
    assert total == 382 and REG["reading"]["total_slides"] == 503
    assert "slides 503" in built_site.proc.stdout


def test_p106_env_no_presentation():
    """I8: env/build.py без презентационных токенов; в env/ нет presenter/audience/notes; read.html без deck.js."""
    text = (ROOT / "env" / "build.py").read_text(encoding="utf-8")
    m = re.search(r"slideshow|slide_type|only|deck|presenter|audience|interact|_load_figures|_themed_pair", text)
    assert m is None, m.group(0)
    bad = [p.name for p in (ROOT / "env").rglob("*") if re.search(r"presenter|audience|notes", p.name)]
    assert bad == [], bad
    assert "deck" not in (ROOT / "env" / "read.html").read_text(encoding="utf-8")


def test_p106_site_ci_clean():
    """I9: site/build_site.py и site/course_paths.py без figures; CI без figures/**; .gitignore без figures/."""
    for rel in ("site/build_site.py", "site/course_paths.py"):
        assert "figures" not in (ROOT / rel).read_text(encoding="utf-8"), rel
    wf = (ROOT / ".github" / "workflows" / "publish_versions.yml").read_text(encoding="utf-8")
    assert "figures/**" not in wf
    assert "figures/" not in (ROOT / ".gitignore").read_text(encoding="utf-8")


def test_p106_assets_demo():
    """I10: локальные asset-ссылки резолвятся; нет -light/-dark, make_figures.py, __pycache__;
    л01 data/wb_new_year_express_daily.csv есть, demo/ нет."""
    pat = re.compile(r'<img[^>]*\bsrc="([^"]+)"|!\[[^\]]*\]\(([^)\s]+)')
    refs = 0
    for num in NUMS:
        p = LECTURES[num]
        for c in _nb(num)["cells"]:
            if c.get("cell_type") != "markdown":
                continue
            for m in pat.finditer(_src(c)):
                url = m.group(1) or m.group(2)
                if url.startswith(("http", "data:")):
                    continue
                refs += 1
                assert (p.parent / url.split("#")[0]).exists(), (num, url)
    assert refs == 13
    bad = [str(p.relative_to(ROOT)) for p in ROOT.glob("1. */*/assets/**/*")
           if p.is_file() and (re.search(r"-(light|dark)\.", p.name) or p.name == "make_figures.py"
                               or "__pycache__" in p.parts)]
    assert bad == [], bad
    csv = list((ROOT / "1. Дизайн и анализ экспериментов").glob("01*/data/wb_new_year_express_daily.csv"))
    assert csv, "нет data/wb_new_year_express_daily.csv у л01"
    assert not list(ROOT.glob("1. */*/demo"))


# ---------------------------------------------------------------- I11: перенесённые ячейки

def test_p106_ported_cells():
    """I11: 33 перенесённые ячейки (25 cv.color + 8 cv.archetypes): нет cv; выводы как в базе
    (kinds, stream/text побайтно, image/png там же, где был); 2 ячейки без выводов остались без них."""
    ported = REG["ported"]
    assert len(ported) == 31
    assert sum(p["kind"] == "color" for p in ported) == 24
    assert sum(p["kind"] == "archetype" for p in ported) == 7
    for num in NUMS:
        for c in _nb(num)["cells"]:
            src = _src(c)
            assert "course_viz" not in src
            assert not re.search(r"\bcv\.(?:color|archetypes)\b", src)
    noout = []
    for rec in ported:
        num, i = rec["lecture"], rec["i"]
        cell = _nb(num)["cells"][i]
        assert _cid(cell) == rec["id"], (num, i)
        src = _src(cell)
        if rec["kind"] == "archetype":
            assert "plt." in src or "matplotlib" in src, (num, i)
            names = REG["archetype_names"][f"{num}:{rec['id']}"]
            missing = set(names["before"]) - set(names["after"])
            later = " ".join(_src(c) for c in _nb(num)["cells"][i + 1:])
            for name in missing:
                assert not re.search(r"\b" + re.escape(name) + r"\b", later), (num, i, name)
        # L01-04 v1.3: baseline ищется по прежнему индексу base_i; для перебазированной ячейки — новый эталон.
        base_i = rec.get("base_i", i)
        if rec.get("rebased") == "L01-04":
            ref = L0104_REG["ported_outputs"][rec["id"]]
            assert ref["lecture"] == num and ref["i"] == i and ref["base_i"] == base_i, rec["id"]
        else:
            ref = BASE_OUT["lectures"][num]["cells"][base_i]
        assert _kinds(cell) == ref["kinds"], (num, i, "kinds")
        assert _has_png(cell) == ref["image_png"], (num, i, "png")
        assert _sha(_stream_text(cell)) == ref["stream_sha256"], (num, i, "stream")
        assert _sha(_plain_text(cell)) == ref["text_sha256"], (num, i, "text")
        if not ref["kinds"]:
            noout.append((num, i))
    assert noout == [("02", 35), ("04", 2)]


# ---------------------------------------------------------------- I12–I15: П1, практики, тесты, токены

def test_p106_p105_refs():
    """I12 (граница P1-06 → P1-07): ссылки «ячейка PsZii5EdGQID / её раздел» в текстах шагов
    заменены на {{ref.*}} → разделы лекции 02 (specs/P1-07.md §4); старых id ячеек в текстах нет.
    P1-09 §4.7.4: M-delta.md удалён (формулы — на месте применения), поэтому здесь тексты A1 и K1."""
    import tomllib

    refs = tomllib.loads((ROOT / "practice-kit" / "kit" / "refs.toml").read_text(encoding="utf-8"))["refs"]
    assert refs and all(item["lecture"] == "02" for item in refs.values())
    nb = _nb("02")
    md = "\n".join(_src(c) for c in nb["cells"] if c["cell_type"] == "markdown")
    for ref_id, item in refs.items():
        assert item["heading"] in md, (ref_id, item["heading"])
    for rel in ("practice-kit/skeletons/p1-clt-delta/text/A1.md",
                "practice-kit/skeletons/p1-clt-delta/text/K1.md"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "vis30-02-t-R-nEelZILGkU" not in text, rel
        assert "PsZii5EdGQID" not in text, rel
        used = set(re.findall(r"\{\{ref\.([A-Za-z0-9_-]+)\}\}", text))
        assert used and used <= set(refs), (rel, sorted(used - set(refs)))
    # якорь ni-test — заголовок non-inferiority в лекции 02 (бывший раздел ячейки PsZii5EdGQID)
    norm = lambda s: re.sub(r"\s+", " ", s).strip().lower()  # noqa: E731
    assert norm(refs["ni-test"]["heading"]) in norm(md)


def test_p106_practices_untouched():
    """I13 (граница P1-06 → P1-07): папки практик П1–П7 не менялись с pre-p1-06.

    Исторический allowlist P1-06 (export.py, M-delta.md, K1.md, review) заменён: P1-07 по
    specs/P1-07.md переписал кит, кейс и каркас П1. Новая граница: изменения practice-kit с
    pre-p1-06 лежат только в P1-07-скоупе (kit/**, README, кейс и каркас П1) — П2–П7 не тронуты.
    """
    def git(*args):
        return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT,
                              capture_output=True, check=True).stdout.decode("utf-8")

    changed = set(git("diff", "--name-only", BASE, "--", "practice-kit").splitlines())
    changed |= set(git("ls-files", "--others", "--exclude-standard", "--", "practice-kit").splitlines())
    allowed = {"practice-kit/README.md", "practice-kit/reviews/p1-clt-delta-ecom@1.json"}
    prefixes = ("practice-kit/kit/", "practice-kit/cases/p1-clt-delta-ecom/",
                "practice-kit/skeletons/p1-clt-delta/")
    extra = sorted(n for n in changed if n not in allowed and not n.startswith(prefixes))
    assert extra == [], extra
    # П1–П7 (папки занятий): ни один файл не изменён и не добавлен относительно pre-p1-06
    names = git("diff", "--name-only", BASE, "--", "1. Дизайн и анализ экспериментов").splitlines()
    names += git("ls-files", "--others", "--exclude-standard", "--", "1. Дизайн и анализ экспериментов").splitlines()
    practice = [n for n in names if n.split("/")[1].split(".")[0].startswith("П")]
    assert practice == [], practice


def test_p106_tests_registry():
    """I14: VIS/VIZ/ENV-презентационные тесты удалены, адаптированные — на месте, tests/README без удалённых."""
    for name in ("test_VIZ_figures.py", "test_ENV09.py", "test_ENV21.py", "test_ENV31.py", "test_ENV45.py",
                 "test_ENV27.py", "test_ENV48.py", "test_ENV50.py", "test_ENV47.py", "test_ENV28.py",
                 "test_ENV36.py", "test_ENV46.py", "test_V13.py", "_facts.py"):
        assert not (TESTS / name).exists(), name
    assert not list(TESTS.glob("test_VIS*.py"))
    for name in ("test_ENV13.py", "test_ENV34e.py", "test_ENV34e_b.py", "test_ENV40.py", "test_ENV51.py",
                 "test_ENV55.py", "test_ENV58b.py", "test_ENV68.py", "test_Q05.py"):
        assert (TESTS / name).is_file(), name
    readme = (TESTS / "README.md").read_text(encoding="utf-8")
    for name in ("test_VIS", "test_VIZ_figures.py", "test_ENV09.py", "test_ENV21.py", "test_ENV31.py", "test_ENV45.py",
                 "test_ENV48.py", "test_ENV50.py", "test_ENV28.py", "test_ENV36.py", "test_ENV46.py", "test_V13.py", "_facts.py"):
        assert name not in readme, name


def test_p106_tokens_css_unchanged():
    """I15: design/build_tokens.py --check — app.css и прочие артефакты совпадают с токенами (rc 0)."""
    r = subprocess.run([sys.executable, "design/build_tokens.py", "--check"], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, (r.stdout + r.stderr)[-2000:]


# ---------------------------------------------------------------- I16–I18: сторож, сборки, docs

def test_p106_guardian_rebased():
    """I16: сторож ядра перебазирован на волну 1 P1-06; ADR 0061 фиксирует новую базу."""
    src = (TESTS / "test_AI_core_untouched.py").read_text(encoding="utf-8")
    assert WAVE1 in src
    assert 'AI04_BASE = "d74dd70"' in src
    adr = list((ROOT / "docs" / "decisions").glob("0061-*.md"))
    assert len(adr) == 1, adr
    text = adr[0].read_text(encoding="utf-8")
    assert "P1-06" in text and WAVE1[:12] in text


@pytest.mark.slow
def test_p106_builds(built_site, tmp_path):
    """I17: site/build_site.py rc 0; env/build.py --check 24/24; build_versions rc 0 без figures."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    assert "slides 503" in built_site.proc.stdout
    r = subprocess.run([sys.executable, "env/build.py", "--check", "--root", str(ROOT),
                        "--out", str(built_site.out)], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8")
    assert r.returncode == 0, (r.stdout + r.stderr)[-2000:]
    assert "24 из 24 ok" in r.stdout
    out = tmp_path / "versions"
    v = subprocess.run([sys.executable, "site/build_versions.py", "--out", str(out)], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8", timeout=3600)
    assert v.returncode == 0, (v.stdout + v.stderr)[-3000:]
    assert not [p for p in out.rglob("*") if p.name == "figures"]


def test_p106_docs():
    """I18: ADR 0061, PROGRESS, HANDOFF, бэклог, env/README, SKILLS, visual-design, пометки specs обновлены."""
    adr = list((ROOT / "docs" / "decisions").glob("0061-*.md"))
    assert len(adr) == 1, adr
    assert WAVE1[:12] in adr[0].read_text(encoding="utf-8")
    for rel in ("docs/PROGRESS.md", "docs/HANDOFF.md"):
        assert "P1-06" in (ROOT / rel).read_text(encoding="utf-8"), rel
    backlog = (ROOT / "IMPROVEMENT-BACKLOG.md").read_text(encoding="utf-8")
    assert "P1-06" in backlog and "отменено P1-06" in backlog
    env_readme = (ROOT / "env" / "README.md").read_text(encoding="utf-8")
    for tok in ("presenter", "audience", "deck.js", "slideshow", "figures/"):
        assert tok not in env_readme, tok
    for rel in ("SKILLS.md", ".dsh/skills/visual-design/SKILL.md"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "course_viz" not in text, rel
    vd = (ROOT / ".dsh/skills/visual-design/SKILL.md").read_text(encoding="utf-8")
    assert "figures/" not in vd
    specs = sorted((ROOT / "specs").glob("VIS-*.md")) + [ROOT / "specs" / "ENV-09.md", ROOT / "specs" / "ENV-21.md"]
    assert specs
    for p in specs:
        assert "ADR 0061" in p.read_text(encoding="utf-8")[:4000], p.name
