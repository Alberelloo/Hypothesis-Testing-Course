"""Тесты ENV-09a (пилот): сид, два прогона, числа, фигуры из артефакта (specs/ENV-09.md, ADR 0036).

Пилот — только лекция 06. Инварианты: ENV-31 (сид явный), ENV-32 (два прогона равны + артефакт
совпадает с ноутбуком), ENV-33 (числа markdown = выводы), ENV-34 (сборка читает артефакт, при
расхождении sha256 — падает). slow-тест ENV-32 исполняет ноутбук дважды.
"""
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
C1 = "1. Дизайн и анализ экспериментов"
DIR06 = f"{C1}/06. Подбор уровня значимости и размера выборки теста"
NB06 = f"{DIR06}/lecture.ipynb"
SLUG = "l06"
FIG_DIR = ROOT / "figures" / SLUG
SEED_COURSE = 2026

sys.path.insert(0, str(ROOT / "tests"))
import numcheck  # noqa: E402
from exec_helpers import build_site  # noqa: E402


# ---------------------------------------------------------------- helpers
def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def _nb():
    return json.loads((ROOT / NB06).read_text(encoding="utf-8"))


def _cid(c):
    return (c.get("metadata") or {}).get("id") or c.get("id")


def _j(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _src(c):
    return _j(c.get("source", ""))


def _load_env_build():
    spec = importlib.util.spec_from_file_location("env_build", str(ROOT / "env" / "build.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# Нормализация санкционирована решением формана 2026-12-10 (ENV-09d3, лекция 13, `pymc`): строка
# «Sampling 2 chains for … took 65 seconds.» печатается библиотекой — число секунд измеряет время
# работы самого сэмплирования (65 ↔ 64 между прогонами), это не вывод курса. Маскируется только
# это число; строки «Sampling: […]», «Initializing NUTS…», «Sequential sampling…» сверяются буквально.
_PYMC_TOOK = re.compile(r"^(Sampling \d+ chains? for .* took )\d+( seconds\.)$", re.M)


def _norm(outputs):
    """stream/text после нормализации (соседние stream склеиваются; image/* и widget-заглушки не сверяются)."""
    seq = []
    for o in outputs:
        t = o.get("output_type")
        if t == "stream":
            txt = _PYMC_TOOK.sub(r"\g<1><s>\g<2>", _j(o.get("text", "")))
            if seq and seq[-1][0] == "stream":
                seq[-1] = (seq[-1][0], seq[-1][1] + txt)
            else:
                seq.append(("stream", txt))
        elif t in ("execute_result", "display_data"):
            data = o.get("data", {})
            if any(k.startswith("image/") for k in data):
                continue
            if "text/plain" in data:
                txt = _j(data["text/plain"])
                if not txt.startswith("interactive("):
                    seq.append(("text", txt))
        elif t == "error":
            seq.append(("error", o.get("ename", "")))
    return seq


# ---------------------------------------------------------------- ENV-31
def test_env_31_seed_explicit():
    """ENV-31: `SEED = <целое>` в первой code-ячейке л06, значение — константа курса, дубля нет."""
    nb = _nb()
    first = next(c for c in nb["cells"] if c["cell_type"] == "code")
    src = _src(first)
    matches = re.findall(r"^SEED\s*=\s*(\d+)\s*(?:#.*)?$", src, flags=re.M)
    assert len(matches) == 1, f"SEED = … в первой code-ячейке найдено {len(matches)} раз"
    assert int(matches[0]) == SEED_COURSE, f"SEED = {matches[0]}, ожидалась константа курса {SEED_COURSE}"


# ---------------------------------------------------------------- ENV-32
def test_env_32_artifact_matches_notebook():
    """ENV-32 (быстрый): sha256 ноутбука и файлов фигур совпадают с манифестом."""
    manifest = json.loads((FIG_DIR / "manifest.json").read_text(encoding="utf-8"))
    assert manifest.get("slug") == SLUG
    assert manifest.get("notebook_sha256") == _sha256(ROOT / NB06), "манифест не совпадает с ноутбуком"
    assert len(manifest.get("figures", [])) == 8
    for f in manifest["figures"]:
        for side in ("light", "dark"):
            name = f[side]
            assert (FIG_DIR / name).is_file(), name
            assert _sha256(FIG_DIR / name) == f[f"{side}_sha256"], f"sha256 не совпадает: {name}"


def _run_with_capture(tmp_path):
    """Исполняет копию л06 (как figures/runner.py) с захватом SVG; возвращает (nb, capture_dir)."""
    sys.path.insert(0, str(ROOT / "figures"))
    import runner  # noqa: E402
    import nbformat  # noqa: E402
    from exec_helpers import execute_notebook  # noqa: E402

    capture_dir = tmp_path / "capture"
    capture_dir.mkdir(parents=True, exist_ok=True)
    setup = {
        "cell_type": "code", "id": "_figures_setup", "metadata": {},
        "execution_count": None, "outputs": [],
        "source": (runner.SETUP_TEMPLATE
                   .replace("__FIGURES_DIR__", str(ROOT / "figures"))
                   .replace("__CAPTURE_DIR__", str(capture_dir))),
    }
    raw = _nb()
    cells = [setup] + [dict(c) for c in raw["cells"]]
    for c in cells:
        if isinstance(c.get("source"), list):
            c["source"] = "".join(c["source"])
    nb = nbformat.from_dict({"cells": cells, "metadata": raw.get("metadata", {}),
                             "nbformat": raw.get("nbformat", 4), "nbformat_minor": raw.get("nbformat_minor", 5)})
    nb = execute_notebook(
        nb, cwd=str(ROOT / DIR06), backend=None, cell_timeout=30, allow_errors=True,
        extra_env={"MPLBACKEND": "module://matplotlib_inline.backend_inline",
                   "MPLCONFIGDIR": str(ROOT / "figures" / "rc")})
    return nb, capture_dir


@pytest.mark.slow
def test_env_32_two_runs_equal(tmp_path):
    """ENV-32 (slow): два независимых прогона дают одинаковые stream/text и побайтно одинаковые SVG;
    сохранённые выводы HEAD равны прогону 1."""
    nb1, cap1 = _run_with_capture(tmp_path / "run1")
    nb2, cap2 = _run_with_capture(tmp_path / "run2")

    run1 = {_cid(c): c.get("outputs", []) for c in nb1.cells if c.cell_type == "code" and _cid(c) != "_figures_setup"}
    run2 = {_cid(c): c.get("outputs", []) for c in nb2.cells if c.cell_type == "code" and _cid(c) != "_figures_setup"}
    assert set(run1) == set(run2)
    for cid in run1:
        assert _norm(run1[cid]) == _norm(run2[cid]), f"прогоны разошлись в ячейке {cid}"

    files1 = sorted(p.name for p in cap1.glob("*.svg"))
    files2 = sorted(p.name for p in cap2.glob("*.svg"))
    assert files1 == files2, "набор SVG разошёлся"
    for name in files1:
        assert (cap1 / name).read_bytes() == (cap2 / name).read_bytes(), f"SVG разошёлся: {name}"

    head = {_cid(c): c.get("outputs", []) for c in _nb()["cells"] if c["cell_type"] == "code"}
    for cid in head:
        assert _norm(head[cid]) == _norm(run1[cid]), f"HEAD расходится с прогоном 1 в ячейке {cid}"


# ---------------------------------------------------------------- ENV-33
# Числа markdown л06, которые не подтверждаются выводами и объяснены (не измерения).
ALLOWED_06 = {
    # VIS-26, пакет 6 (уточнение формана b1e20cc): пробельные разделители тысяч — число подтверждено выводом
    # базовой ячейки (947755.530, 1081315.679, 707965.48, 331398); numcheck.NUM_RE пробелы не группирует
    "1000", "315.68", "331398", "755.53", "947", "965.48",
    # параметры сценария и иллюстративные значения (в выводах не печатаются)
    "0.01243", "0.02265", "0.025", "1.3", "180", "250", "400", "600", "3.3", "63.1", "98.6",
    # производные «млн ₽» из вывода, делённого на 1e6 (округление)
    "0.71", "1.08", "−0.5",
    # номера занятий, минуты, номера разделов
    "16", "18", "20", "31", "40", "80", "106", "120", "134", "147",
}

_URL_RE = re.compile(r"\]\([^)]*\)")
_IMG_RE = re.compile(r"<img[^>]*>")
_DATA_URI_RE = re.compile(r"data:[^\"'\s)]*")


def test_env_33_markdown_numbers_confirmed():
    """ENV-33: каждое число в markdown л06 подтверждается выводами (numcheck) либо объяснено в ALLOWED_06."""
    nb = _nb()
    code = [c for c in nb["cells"] if c["cell_type"] == "code"]
    md_text = "\n".join(_src(c) for c in nb["cells"] if c["cell_type"] == "markdown")
    prose = _URL_RE.sub("]()", md_text)
    prose = _IMG_RE.sub(" ", prose)
    prose = _DATA_URI_RE.sub(" ", prose)
    toks = {m.group(0) for m in numcheck.NUM_RE.finditer(prose)}
    bad = sorted(t for t in toks
                 if not numcheck.confirm(t, code, ("id", "pct") if t.endswith("%") else ("id",))
                 and t not in ALLOWED_06)
    assert not bad, f"числа без опоры в выводах и вне ALLOWED_06: {bad}"


# ---------------------------------------------------------------- ENV-34
def test_env_34_site_build_reads_artifact(built_site):
    """ENV-34: сборка читает готовые SVG (бандл побайтно равен figures/), у ячеек есть поле figures,
    а env/site не импортируют исполнителя."""
    env_dir = built_site.out / "env"
    src_dir = FIG_DIR
    bundle_dir = env_dir / "figures" / SLUG
    assert bundle_dir.is_dir(), "нет env/figures/l06 в бандле"
    bundle = {p.name: p.read_bytes() for p in bundle_dir.glob("*.svg")}
    src = {p.name: p.read_bytes() for p in src_dir.glob("*.svg")}
    assert set(bundle) == set(src), "набор SVG в бандле расходится с figures/"
    for name in bundle:
        assert bundle[name] == src[name], f"SVG в бандле отличается: {name}"

    data = json.loads((env_dir / "data" / f"{SLUG}.json").read_text(encoding="utf-8"))
    fig_cells = [c for c in data["cells"] if "figures" in c]
    assert len(fig_cells) == 8
    for c in fig_cells:
        assert c["figures"]["light"].endswith("-light.svg") and c["figures"]["dark"].endswith("-dark.svg")

    for rel in ("env/build.py", "site/build_site.py"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "import figures" not in text and "from figures" not in text, f"{rel} импортирует figures"


def test_env_34_stale_notebook_fails(tmp_path):
    """ENV-34: подмена ноутбука (иной sha256) → BuildError с именем занятия в сообщении."""
    env = _load_env_build()
    nb_copy = tmp_path / "lecture.ipynb"
    nb_copy.write_bytes((ROOT / NB06).read_bytes() + b"\n")
    lesson = SimpleNamespace(id="1.06", slug="l06", number=6, notebook=nb_copy)
    with pytest.raises(env.BuildError) as ei:
        env._load_figures(lesson, None, tmp_path / "env")
    msg = str(ei.value)
    assert "l06" in msg or "06" in msg, f"в сообщении нет имени занятия: {msg}"
    assert "manifest.json" in msg


# ---------------------------------------------------------------- ENV-74/75/76
HEAVY_JSON = ROOT / "figures" / "heavy.json"
LIMIT_FILE = 3 * 1024 * 1024


def _lesson_dir(slug):
    """Папка занятия по слагу figures/: `l06` → «06. …», `p1` → «П1. …» (семинары, ENV-09e; как build.py::_num)."""
    num = slug[1:] if slug.lower().startswith("l") else "П" + slug[1:]
    hits = [d for d in (ROOT / C1).iterdir() if d.is_dir() and d.name.split(". ", 1)[0] == num]
    assert len(hits) == 1, slug
    return hits[0]


def _lesson_nb(slug):
    """Ноутбук занятия: `lecture.ipynb`, у семинаров (`p<N>`) — `practice.ipynb`; как build.py::_nb_path (ENV-09e)."""
    return _lesson_dir(slug) / ("practice.ipynb" if slug.lower().startswith("p") else "lecture.ipynb")


def _positional_cell_id(cell_id):
    """Позиционный id `c<индекс>` (ADR 0036 D4) — запрещён; устойчивый id (`Gf7CoFW24qyR`, `cell-008`) проходит."""
    return re.fullmatch(r"c\d+", str(cell_id)) is not None


def _n_images(c):
    n = 0
    for o in c.get("outputs", []) or []:
        if o.get("output_type") in ("display_data", "execute_result"):
            d = o.get("data") or {}
            if "image/png" in d or "image/svg+xml" in d:
                n += 1
    return n


def _png_b64_len(c):
    n = 0
    for o in c.get("outputs", []) or []:
        if o.get("output_type") in ("display_data", "execute_result"):
            d = o.get("data") or {}
            if "image/png" in d:
                n += len(d["image/png"])
    return n


def _heavy_entries():
    return (json.loads(HEAVY_JSON.read_text(encoding="utf-8")) or {}).get("heavy", [])


def _slugs_in_heavy():
    return sorted({e["lesson"] for e in _heavy_entries()})


def test_env_76_heavy_json_valid():
    """ENV-76: heavy.json — версия, только известные поля, cause из закрытого множества,
    ключи (lesson, cell) уникальны, cell — устойчивый id (не позиционный c<индекс>)."""
    data = json.loads(HEAVY_JSON.read_text(encoding="utf-8"))
    assert set(data) == {"version", "heavy"}
    assert data["version"] == 1
    seen = set()
    for e in data["heavy"]:
        assert set(e) <= {"lesson", "cell", "cause", "max_mb", "task"}, e
        assert e["cause"] in ("file", "lesson"), e
        key = (e["lesson"], e["cell"])
        assert key not in seen, f"дубль ключа {key}"
        seen.add(key)
        # ENV-09e-fix: запрещён только позиционный `c<индекс>`; устойчивый id П3 `cell-008` (metadata.id ноутбука)
        # начинается с «c», но индексом не является.
        assert not _positional_cell_id(e["cell"]), f"устойчивый id запрещает c<индекс>: {e['cell']}"


def test_env_76_positional_cell_id_detected():
    """ENV-76 (ENV-09e-fix): предикат запрещает позиционные `c<индекс>` и пропускает устойчивые id; тяжёлая ячейка
    seminar-слага `p<N>` ищется в practice.ipynb, лекции `l<N>` — в lecture.ipynb."""
    assert [_positional_cell_id(x) for x in ("c0", "c1", "c07", "c12")] == [True] * 4
    assert not any(_positional_cell_id(x) for x in
                   ("cell-008", "gen038", "6138f219", "Gf7CoFW24qyR", "TwqqpRb125sI", "q06-p3-mcse", "c", "c-1"))
    assert _lesson_dir("p3").name.startswith("П3. ") and _lesson_dir("l09").name.startswith("09. ")
    assert _lesson_nb("p1").name == "practice.ipynb" and _lesson_nb("l12").name == "lecture.ipynb"
    for slug in _slugs_in_heavy():
        assert _lesson_nb(slug).is_file() and _lesson_dir(slug).is_dir()
    with pytest.raises(AssertionError):
        _lesson_dir("p8")


def test_env_76_heavy_cells_exist_in_notebooks():
    """ENV-76: каждая тяжёлая ячейка — устойчивый id code-ячейки с изображением в outputs."""
    for e in _heavy_entries():
        nb = json.loads(_lesson_nb(e["lesson"]).read_text(encoding="utf-8"))
        cell = next((c for c in nb["cells"]
                     if c.get("cell_type") == "code" and _cid(c) == e["cell"]), None)
        assert cell is not None, f"тяжёлой ячейки {e['cell']} нет в ноутбуке {e['lesson']}"
        assert _n_images(cell) > 0, f"тяжёлая ячейка {e['cell']} без изображения в outputs"


def test_env_76_heavy_cell_missing_detected():
    """ENV-76: тяжёлая ячейка, которой нет в ноутбуке, — ошибка (проверка build.py)."""
    spec = importlib.util.spec_from_file_location("figures_build", str(ROOT / "figures" / "build.py"))
    fb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fb)
    cells = [{"cell_type": "code", "metadata": {"id": "Gf7CoFW24qyR"}, "id": None}]
    assert fb._heavy_in_notebook("l01", [{"lesson": "l01", "cell": "NOPE"}], cells) == ["NOPE"]
    assert fb._heavy_in_notebook("l01", [{"lesson": "l01", "cell": "Gf7CoFW24qyR"}], cells) == []


def test_env_74_heavy_cells_png_only():
    """ENV-74: у тяжёлой ячейки — только PNG-карточки (обе темы), SVG-пары нет; файлы ≤ 3 МБ."""
    for e in _heavy_entries():
        fig_dir = ROOT / "figures" / e["lesson"]
        manifest = json.loads((fig_dir / "manifest.json").read_text(encoding="utf-8"))
        heavy_figs = [f for f in manifest["figures"] if f.get("cell") == e["cell"]]
        assert heavy_figs, f"у тяжёлой ячейки {e['cell']} нет фигур в манифесте"
        assert not list(fig_dir.glob(f"{e['cell']}*.svg")), f"у тяжёлой ячейки {e['cell']} остались SVG"
        for f in heavy_figs:
            assert f.get("format") == "png", f
            for side in ("light", "dark"):
                name = f[side]
                assert name.endswith(".png"), f
                p = fig_dir / name
                assert p.is_file(), name
                assert p.stat().st_size <= LIMIT_FILE, f"{name}: {p.stat().st_size} > {LIMIT_FILE}"


def test_env_75_d4_threshold_per_lesson():
    """ENV-75: в занятии с тяжёлой ячейкой Σ(light+dark SVG нетяжёлых) ≤ 3× PNG base64
    нетяжёлых фигурных ячеек; каждый SVG-файл ≤ 3 МБ."""
    for slug in sorted({e["lesson"] for e in _heavy_entries()}):
        fig_dir = ROOT / "figures" / slug
        heavy = {e["cell"] for e in _heavy_entries() if e["lesson"] == slug}
        nb = json.loads(_lesson_nb(slug).read_text(encoding="utf-8"))
        svg_bytes = 0
        for p in fig_dir.glob("*.svg"):
            assert p.stat().st_size <= LIMIT_FILE, f"{p.name}: {p.stat().st_size} > {LIMIT_FILE}"
            svg_bytes += p.stat().st_size
        png_b64 = 0
        for c in nb["cells"]:
            if c.get("cell_type") != "code" or _n_images(c) == 0:
                continue
            if _cid(c) in heavy:
                continue
            png_b64 += _png_b64_len(c)
        assert svg_bytes <= 3 * png_b64, f"{slug}: light+dark SVG {svg_bytes} > 3×PNG base64 {3 * png_b64}"
