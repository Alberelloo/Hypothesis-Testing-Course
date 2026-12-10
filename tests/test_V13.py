"""Тесты V13: GIF рекурсии лекции 10 — «под H0» и «под H1» не смешаны.

Спека: specs/V13.md, раздел «Инварианты для тестов». BASE — родитель первого коммита «V13:»
(по make_figures.py), REV — HEAD (или env V13_REV). Модуль грузится из git-ревизии во временный каталог.
`Figure.savefig` подменяется обёрткой: до вызова оригинала она рисует канвас и фиксирует заголовок оси,
тексты `ax.texts` и window-extent осей и текстов. Так проверяется кадр, а не исходник.

Детекторы: те же проверки запущены на модуле BASE (должны падать) и на REV с подменой `cum_a` (должны падать).
"""
import ast
import fnmatch
import importlib.util
import io
import os
import re
import subprocess
import sys
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

import numpy as np
import pytest
from matplotlib.figure import Figure
from PIL import Image, ImageSequence

ROOT = Path(__file__).resolve().parents[1]
FIG_DIR = "1. Дизайн и анализ экспериментов/10. Futility-анализ/assets"
SCRIPT = f"{FIG_DIR}/make_figures.py"
GIF = f"{FIG_DIR}/l10_recursion.gif"
PNGS = [f"{FIG_DIR}/{n}" for n in ("l10_init.png", "l10_trunc.png", "l10_conv.png")]
# белый список файлов коммитов «V13:» (specs/V13.md, «Границы»)
# ENV-13: в assets добавилась пара тем того же GIF (`-light` байт-в-байт равен l10_recursion.gif,
# `-dark` — перекраска по ролям); сам GIF и PNG не менялись — это по-прежнему проверяют INV-3/INV-4.
WHITELIST = [SCRIPT, GIF, f"{FIG_DIR}/l10_recursion-*.gif", "tests/test_V13.py", "tests/README.md",
             "specs/V13.md", "reports/*V13*", "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md"]

N_FRAMES = 9
N_CUTOFF = 5
EPS_PX = 0.5   # допуск на округление float при сравнении window-extent (пиксели)

COUNTER_RE = re.compile(
    r"потрачено к этому моменту: \$\\alpha\$=0\.\d{3} \(под \$H_0\$\), \$\\beta\$=0\.\d{3} \(под \$H_1\$\)")
ALPHA_RE = re.compile(r"\\alpha\$=(0\.\d{3})")
BETA_RE = re.compile(r"\\beta\$=(0\.\d{3})")
EFF_NUM_RE = re.compile(r"efficacy\n([\d.]+)%")
_ORIG_SAVEFIG = Figure.savefig


# ---------------------------------------------------------------- git и загрузка модуля
def _git(*args, text=False):
    r = subprocess.run(["git", "-C", str(ROOT), "-c", "core.quotepath=off", *args],
                       capture_output=True, check=True, stdin=subprocess.DEVNULL)
    return r.stdout.decode("utf-8") if text else r.stdout


def _rev():
    return _git("rev-parse", os.environ.get("V13_REV", "HEAD"), text=True).strip()


def _base():
    first = _git("log", "--reverse", "--format=%H", "--grep=^V13:", "HEAD", "--", SCRIPT,
                 text=True).split()[0]
    return _git("rev-parse", f"{first}^", text=True).strip()


def _load_module(src: bytes, name: str, scratch: Path):
    path = scratch / f"make_figures_{name}.py"
    path.write_bytes(src)
    spec = importlib.util.spec_from_file_location(f"make_figures_{name}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _capture(mod, out_dir: Path):
    """Запускает fig_recursion_gif модуля в out_dir, перехватывая каждый кадр (savefig)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    records = []

    def wrapper(self, *args, **kwargs):
        self.canvas.draw()
        r = self.canvas.get_renderer()
        ax = self.axes[0]
        records.append({
            "title": ax.get_title(),
            "ax_bbox": ax.get_window_extent(renderer=r),
            "texts": [(t.get_text(), t.get_window_extent(renderer=r)) for t in ax.texts],
        })
        return _ORIG_SAVEFIG(self, *args, **kwargs)

    with mock.patch.object(Figure, "savefig", wrapper):
        grid, looks = mod.run_recursion()
        mod.fig_recursion_gif(grid, looks, out_dir)
    return records, out_dir / "l10_recursion.gif"


def _regen_gif_cli(src: bytes, scratch: Path) -> Path:
    """Перегенерация GIF «как в шаге 4 спеки»: отдельным процессом `make_figures.py <dir>` на REV.

    Отдельный процесс нужен, чтобы состояние matplotlib pytest-процесса (rcParams, кэши, другие тесты)
    не влияло на байты кадров. Скрипт пишется в собственный каталог scratch, запускается с -I.
    """
    d = scratch / "regen_cli"
    d.mkdir(parents=True, exist_ok=True)
    script = d / "make_figures_rev_cli.py"
    script.write_bytes(src)
    out = d / "out"
    r = subprocess.run([sys.executable, "-I", str(script), str(out)], cwd=str(d),
                       capture_output=True, stdin=subprocess.DEVNULL, timeout=900)
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")[-2000:]
    return out / "l10_recursion.gif"


def _inside(inner, outer):
    return (inner.x0 >= outer.x0 - EPS_PX and inner.x1 <= outer.x1 + EPS_PX
            and inner.y0 >= outer.y0 - EPS_PX and inner.y1 <= outer.y1 + EPS_PX)


def _spent_line(r):
    cands = [s for s in [r["title"], *(t for t, _ in r["texts"])] if "потрачено" in s]
    return cands[0] if len(cands) == 1 else None


# ---------------------------------------------------------------- проверки (возвращают нарушения)
def inv1_violations(records):
    v = []
    if len(records) != N_FRAMES:
        v.append(f"кадров {len(records)}, ожидалось {N_FRAMES}")
    cutoff = 0
    for i, r in enumerate(records, 1):
        for txt, _ in r["texts"]:
            if txt.startswith("потрачено"):
                v.append(f"кадр {i}: текст счётчика внутри осей: {txt!r}")
        if not COUNTER_RE.search(r["title"]):
            v.append(f"кадр {i}: заголовок без «потрачено ... (под $H_0$) ... (под $H_1$)»: {r['title']!r}")
        if r["title"].startswith("Взгляд"):
            cutoff += 1
            eff = [(t, bb) for t, bb in r["texts"] if t.startswith("efficacy")]
            if len(eff) != 1:
                v.append(f"кадр {i} (отсечение): efficacy-подписей {len(eff)}, ожидалась 1")
                continue
            t, bb = eff[0]
            if "(под $H_1$)" not in t:
                v.append(f"кадр {i}: efficacy без «(под $H_1$)»: {t!r}")
            if not _inside(bb, r["ax_bbox"]):
                v.append(f"кадр {i}: efficacy-подпись вне осей: bbox={bb.bounds}, axes={r['ax_bbox'].bounds}")
    if cutoff != N_CUTOFF:
        v.append(f"кадров отсечения {cutoff}, ожидалось {N_CUTOFF}")
    return v


def inv2_violations(rev_records, base_records):
    v = []
    if len(rev_records) != len(base_records):
        return [f"число кадров REV {len(rev_records)} != BASE {len(base_records)}"]
    for i, (a, b) in enumerate(zip(rev_records, base_records), 1):
        sa, sb = _spent_line(a), _spent_line(b)
        if sa is None or sb is None:
            v.append(f"кадр {i}: счётчик не найден (REV={sa is not None}, BASE={sb is not None})")
            continue
        na = (ALPHA_RE.search(sa).group(1), BETA_RE.search(sa).group(1))
        nb = (ALPHA_RE.search(sb).group(1), BETA_RE.search(sb).group(1))
        if na != nb:
            v.append(f"кадр {i}: (α, β) REV={na} != BASE={nb}")
        ea = EFF_NUM_RE.findall("\n".join(t for t, _ in a["texts"]))
        eb = EFF_NUM_RE.findall("\n".join(t for t, _ in b["texts"]))
        if ea != eb:
            v.append(f"кадр {i}: числа efficacy REV={ea} != BASE={eb}")
        if a["title"].split("\n")[0] != b["title"].split("\n")[0]:
            v.append(f"кадр {i}: первая строка заголовка различается")
        ta = [t.replace(" (под $H_1$)", "") for t, _ in a["texts"] if not t.startswith("потрачено")]
        tb = [t for t, _ in b["texts"] if not t.startswith("потрачено")]
        if ta != tb:
            v.append(f"кадр {i}: прочие подписи осей различаются")
    return v


def _module_diff(tree_a, tree_b, skip="fig_recursion_gif"):
    def keep(tree):
        return [n for n in tree.body if not (isinstance(n, ast.FunctionDef) and n.name == skip)]
    a, b = keep(tree_a), keep(tree_b)
    dumps_b = {ast.dump(n) for n in b}
    dumps_a = {ast.dump(n) for n in a}
    diff = [f"только в REV: {ast.unparse(n)[:60]!r}" for n in a if ast.dump(n) not in dumps_b]
    diff += [f"только в BASE: {ast.unparse(n)[:60]!r}" for n in b if ast.dump(n) not in dumps_a]
    return diff


# ---------------------------------------------------------------- фикстуры (один прогон на сессию)
@pytest.fixture(scope="session")
def scratch(tmp_path_factory):
    return tmp_path_factory.mktemp("v13")


@pytest.fixture(scope="session")
def rev_sha():
    return _rev()


@pytest.fixture(scope="session")
def base_sha():
    return _base()


@pytest.fixture(scope="session")
def rev_src(rev_sha):
    return _git("show", f"{rev_sha}:{SCRIPT}")


@pytest.fixture(scope="session")
def base_src(base_sha):
    return _git("show", f"{base_sha}:{SCRIPT}")


@pytest.fixture(scope="session")
def rev_mod(rev_src, scratch):
    return _load_module(rev_src, "rev", scratch)


@pytest.fixture(scope="session")
def base_mod(base_src, scratch):
    return _load_module(base_src, "base", scratch)


@pytest.fixture(scope="session")
def rev_cap(rev_mod, scratch):
    return _capture(rev_mod, scratch / "rev_out")


@pytest.fixture(scope="session")
def base_cap(base_mod, scratch):
    return _capture(base_mod, scratch / "base_out")


def _gif_frames(src):
    im = Image.open(io.BytesIO(src) if isinstance(src, bytes) else src)
    return im.n_frames, [np.asarray(f.convert("RGB")).copy() for f in ImageSequence.Iterator(im)]


# ---------------------------------------------------------------- INV-1 (крит. 1, 2, 3)
def test_inv_1_no_counter_inside_axes_title_has_spent_and_efficacy_label(rev_cap):
    """Счётчик вынесен из осей в заголовок с «под H0/H1»; efficacy-подпись на каждом отсечении помечена «под H1»."""
    records, _ = rev_cap
    assert inv1_violations(records) == []


def test_inv_1_detector_base_fails(base_cap):
    """Детектор: на BASE счётчик внутри осей и заголовок без пометок — проверка должна падать."""
    v = inv1_violations(base_cap[0])
    assert any("текст счётчика внутри осей" in m for m in v), v
    assert any("заголовок без" in m for m in v), v


# ---------------------------------------------------------------- INV-2 (крит. 5)
def test_inv_2_counter_numbers_equal_base(rev_cap, base_cap):
    """α, β в заголовках REV равны значениям счётчика BASE; числа efficacy и прочих подписей не меняются."""
    v = inv2_violations(rev_cap[0], base_cap[0])
    assert v == []


def test_inv_2_detector_doubled_alpha_fails(rev_src, scratch, base_cap):
    """Детектор: cum_a ×2 в памяти → сравнение с BASE должно найти расхождение α."""
    old = b'cum_a = np.cumsum([L["d_alpha"] for L in looks])'
    assert rev_src.count(old) == 1
    mut = _load_module(rev_src.replace(old, b'cum_a = 2 * np.cumsum([L["d_alpha"] for L in looks])'),
                       "mut_alpha", scratch)
    mut_records, _ = _capture(mut, scratch / "mut_out")
    v = inv2_violations(mut_records, base_cap[0])
    assert any("(α, β) REV=" in m for m in v), v


@pytest.mark.slow
def test_inv_2_main_stdout_equal_rev_base(rev_mod, base_mod, scratch):
    """Сводка main() на REV и BASE совпадает (оба запуска — в scratch-каталог)."""
    outs = []
    for name, mod in (("rev", rev_mod), ("base", base_mod)):
        out = scratch / f"main_{name}"
        out.mkdir(exist_ok=True)
        buf = io.StringIO()
        with mock.patch.object(sys, "argv", ["make_figures.py", str(out)]), redirect_stdout(buf):
            mod.main()
        outs.append(buf.getvalue())
    assert outs[0].strip(), "main() ничего не напечатал"
    assert "sum futility=" in outs[0]
    assert outs[0] == outs[1]


# ---------------------------------------------------------------- INV-3 (крит. 4)
def test_inv_3_repo_gif_has_9_frames_and_equals_regeneration_on_rev(rev_src, rev_sha, scratch):
    """GIF в репозитории: 9 кадров, попиксельно равен перегенерации скриптом на REV (отдельный процесс)."""
    regen_path = _regen_gif_cli(rev_src, scratch)
    repo = _git("show", f"{rev_sha}:{GIF}")
    n_repo, repo_frames = _gif_frames(repo)
    n_regen, regen_frames = _gif_frames(regen_path)
    assert n_repo == N_FRAMES, f"кадров в репозитории: {n_repo}"
    assert n_regen == N_FRAMES, f"кадров при перегенерации: {n_regen}"
    diff = [i + 1 for i, (a, b) in enumerate(zip(repo_frames, regen_frames))
            if a.shape != b.shape or not np.array_equal(a, b)]
    assert diff == [], f"кадры, не совпавшие с перегенерацией: {diff}"


def test_inv_3_repo_gif_differs_from_base(rev_sha, base_sha):
    """Кадры GIF в репозитории отличаются от GIF на BASE (иначе правки не было)."""
    _, rev_frames = _gif_frames(_git("show", f"{rev_sha}:{GIF}"))
    n_base, base_frames = _gif_frames(_git("show", f"{base_sha}:{GIF}"))
    assert n_base == N_FRAMES
    same = [i + 1 for i, (a, b) in enumerate(zip(rev_frames, base_frames))
            if a.shape == b.shape and np.array_equal(a, b)]
    assert len(same) < N_FRAMES, f"все кадры совпали с BASE: {same}"


# ---------------------------------------------------------------- INV-4 (крит. 6)
def test_inv_4_module_ast_equal_to_base_except_recursion_gif(rev_src, base_src):
    """Все top-level узлы модуля (функции, присваивания, импорты), кроме fig_recursion_gif, равны BASE."""
    diff = _module_diff(ast.parse(rev_src), ast.parse(base_src))
    assert diff == []


def test_inv_4_detector_fig_trunc_change_fails(rev_src, base_src):
    """Детектор: правка fig_trunc в памяти (лишний оператор) → сравнение AST должно падать."""
    tree = ast.parse(rev_src)
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "fig_trunc")
    fn.body.append(ast.Pass())
    diff = _module_diff(tree, ast.parse(base_src))
    assert any("fig_trunc" in d for d in diff), diff


def test_inv_4_three_pngs_bytes_equal_base(rev_sha, base_sha):
    """Три PNG в assets/ побайтно равны BASE."""
    bad = [p for p in PNGS if _git("show", f"{rev_sha}:{p}") != _git("show", f"{base_sha}:{p}")]
    assert bad == []


def test_inv_4_commits_v13_within_whitelist(rev_sha, base_sha):
    """Файлы коммитов «V13:» — внутри белого списка; в каталоге assets/ разница BASE..REV — тоже.

    Разница BASE..REV по всему репозиторию не берётся: на HEAD могут лежать коммиты других задач.
    """
    def ok(path):
        return any(fnmatch.fnmatchcase(path, pat) for pat in WHITELIST)

    in_commits = set(_git("log", "--format=", "--name-only", "--grep=^V13:", rev_sha,
                          text=True).splitlines()) - {""}
    in_assets = set(_git("diff", "--name-only", base_sha, rev_sha, "--", FIG_DIR,
                         text=True).splitlines()) - {""}
    assert [p for p in in_commits if not ok(p)] == []
    assert [p for p in in_assets if not ok(p)] == []
