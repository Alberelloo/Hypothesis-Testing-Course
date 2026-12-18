"""VIS-03 — библиотека архетипов course_viz и демо-ноутбук (specs/VIS-03.md).

Инварианты:
  VIS-8   структурный + исполняемость   import course_viz в pytest-процессе и в Docker course-tests
                                        (без docker — skip); корни импортов course_viz/*.py ⊆ stdlib+numpy+
                                        matplotlib+seaborn; детектор: чужой корень импорта ловится.
  VIS-9   контентный (fast)             16 demo-*-{light,dark}.svg: foreign_colors_in_text == [] при
                                        allowed_extra_colors == [] (канонический детектор VIS-05).
  VIS-10  исполняемость (Agg)           8 архетипов × save=<tmp>/<имя> → <имя>-light.svg и -dark.svg (16);
                                        геометрия (path d / текст) равна, цвета данных совпадают, роли тем
                                        различаются; детектор подмены геометрии/данных/роли.
  VIS-11  структурный + детектор        AST course_viz/*.py: импорты только разрешённые, нет scipy/statsmodels/
                                        pandas и numpy.random; numpy-арифметика разрешена; мутант
                                        scipy.stats.ttest_ind / np.random.normal → красный.
  VIS-55  структурный + детектор        TOOL_FILES и figures/<slug>/ не в диффе задачи; 24 манифеста свежие
                                        (tool_sha256 = _env_hashes, notebook_sha256 = sha256 ноутбука);
                                        изменённый байт TOOL_FILES меняет хеш.
  VIS-56  структурный (fast)            демо вне корпуса: MANIFESTS VIS-01 == 24, ноутбуков корпуса 24,
                                        слагов в reports/viz-figures.json 23; demo.ipynb/16 SVG не добавляют
                                        ни манифеста, ни слага.
  VIS-57  структурный (fast)            figures/viz/ без manifest.json и interact/; глоб манифестов == 24.
  VIS-58  контентный (fast)             demo-*-light.svg: vis6_problems == [] (кегль >= 13 px, Inter);
                                        demo-*-dark.svg: font-family содержит Inter.
  VIS-59  структурный (fast)            дифф START..<закрывающий> ⊆ разрешённых путей, «Не входит» нет;
                                        унаследованные BASE..START учтены; детекторы списков и синтетической
                                        истории; закрывающий коммит замораживает конец.

Числа — только из файлов/кода; канонический детектор VIS-05 и правило VIS-6 переиспользуются.
"""
import ast
import base64
import hashlib
import importlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402
import numpy as np  # noqa: E402
import pytest  # noqa: E402

from exec_helpers import ROOT  # noqa: E402

FIG = ROOT / "figures"
VIZ = FIG / "viz"
COURSE = ROOT / "1. Дизайн и анализ экспериментов"
PKG = ROOT / "course_viz"
REPORT = ROOT / "reports" / "viz-figures.json"
MANIFESTS = 24
REPORT_SLUGS = 23
BUILD_PY = FIG / "build.py"

ARCHETYPES = (
    "two_bells", "power_curve", "design_plane", "aa_barometer",
    "trajectory_boundary", "forest", "effect_ci", "funnel",
)
THEMES = ("light", "dark")
SLUG_RX = re.compile(r"^(l\d{2}|p\d)$")
TOOL_FILES = [
    "figures/runner.py",
    "figures/restyle.py",
    "figures/palette.py",
    "figures/rc/matplotlibrc",
    "figures/style/dark.mplstyle",
    "figures/heavy.json",
    "figures/interact.json",
    "figures/timeouts.json",
    "tests/exec_helpers.py",
]
ALLOWED_ROOTS = set(sys.stdlib_module_names) | {"numpy", "matplotlib", "seaborn"}
FORBIDDEN_DEP_ROOTS = {"scipy", "statsmodels", "pandas"}
HEX_LITERAL_RX = re.compile(r"#[0-9a-fA-F]{6}\b")
VIEWBOX_RX = re.compile(r'viewBox="([^"]+)"')
PATH_TAG_RX = re.compile(r"<path\b[^>]*>", re.S)
PATH_D_RX = re.compile(r'\bd="([^"]+)"')
TEXT_BODY_RX = re.compile(r"<text\b[^>]*>(.*?)</text>", re.S)
CSS_FONT_FAMILY_RX = re.compile(r'font-family:\s*([^;"]+)')


# ---------------------------------------------------------------- общие помощники

def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _git(*args, cwd=ROOT):
    try:
        r = subprocess.run(["git", *args], cwd=cwd, capture_output=True)
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


def _paths(base, end=None, cwd=ROOT):
    if end is not None:
        out = _git("diff", "--name-only", base, end, cwd=cwd)
        if out is None:
            return None
        return [ln for ln in out.decode("utf-8").splitlines() if ln]
    diff = _git("diff", "--name-only", base, cwd=cwd)
    untracked = _git("ls-files", "--others", "--exclude-standard", cwd=cwd)
    if diff is None or untracked is None:
        return None
    return sorted({ln for ln in diff.decode("utf-8").splitlines()
                   + untracked.decode("utf-8").splitlines() if ln})


def _pkg_sources():
    return sorted(PKG.glob("*.py"))


def _demo_svg_paths():
    return sorted(VIZ.glob("demo-*-*.svg"))


def _viz():
    import course_viz
    return course_viz


def _svg_colors(text):
    from test_VIZ_figures import _colors_in_text
    return {c.lower() for c in _colors_in_text(text)}


def _achromatic(hex_color):
    from test_VIZ_figures import _achromatic as achromatic
    return achromatic(hex_color)


def _norm_path_d(d):
    """d пути без дублирующего закрывающего сегмента.

    При прозрачном фоне (тёмная пара `save_pair`) matplotlib перед `z` дописывает явную линию
    возврата в начальную точку — та же геометрия. Нормализуем, чтобы сравнивать сами пути, а не
    только их число; прочие отличия d остаются нарушением.
    """
    s = re.sub(r"\s+", " ", d).strip()
    m = re.match(r"^M ([-0-9.eE]+) ([-0-9.eE]+) L (.*) L ([-0-9.eE]+) ([-0-9.eE]+) z$", s)
    if m and m.group(4) == m.group(1) and m.group(5) == m.group(2):
        s = f"M {m.group(1)} {m.group(2)} L {m.group(3)} z"
    return s


def _svg_geometry(text):
    """Геометрия пары по ENV-62: viewBox, мультимножество путей (d) и наборы текстов <text>
    (не стили и не цвета)."""
    match = VIEWBOX_RX.search(text)
    viewbox = match.group(1) if match else None
    paths = []
    for tag in PATH_TAG_RX.findall(text):
        d = PATH_D_RX.search(tag)
        paths.append(_norm_path_d(d.group(1)) if d else "")
    texts = sorted(re.sub(r"<[^>]+>", "", body).strip() for body in TEXT_BODY_RX.findall(text))
    return viewbox, sorted(paths), texts


def _tokens():
    return json.loads((ROOT / "design" / "tokens.json").read_text(encoding="utf-8"))


# ---------------------------------------------------------------- VIS-8: импорт пакета

def import_roots(source):
    """Корни абсолютных импортов (Import / ImportFrom уровня 0) в исходнике."""
    roots = set()
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                roots.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            roots.add(node.module.split(".")[0])
    return roots


def test_inv_vis8_import_in_process_and_docker():
    """VIS-8: import course_viz работает в pytest-процессе (host) и в Docker course-tests; API на месте."""
    pkg = _viz()
    for name in ("setup", "fig", "color", "title_takeaway", "stamp_assumption", "log_axis",
                 "legend_outside", "save_pair") + ARCHETYPES:
        assert hasattr(pkg, name), f'нет {name}'
    assert pkg.__version__
    if not shutil.which("docker"):
        pytest.skip("docker недоступен: импорт в образе course-tests не проверить")
    cmd = [
        "docker", "run", "--rm", "--network", "none",
        "-v", f"{ROOT.as_posix()}:/work", "-w", "/work", "course-tests:latest",
        "python", "-c",
        "import course_viz; print('VIS8-OK', course_viz.__version__); "
        "print(len(course_viz.__all__))",
    ]
    r = subprocess.run(cmd, capture_output=True, timeout=600)
    out = (r.stdout + r.stderr).decode("utf-8", errors="replace")
    assert r.returncode == 0, out
    assert "VIS8-OK" in out, out


def test_inv_vis8_import_roots_within_allowed():
    """VIS-8: корни импортов course_viz/*.py ⊆ {stdlib, numpy, matplotlib, seaborn}."""
    files = _pkg_sources()
    assert [p.name for p in files] == ["__init__.py", "_tokens.py", "archetypes.py", "core.py"]
    bad = []
    for path in files:
        roots = import_roots(path.read_text(encoding="utf-8"))
        bad += [(path.name, root) for root in sorted(roots - ALLOWED_ROOTS)]
    assert bad == [], f"импорты вне разрешённых: {bad}"


def test_inv_vis8_detector_foreign_import_caught():
    """VIS-8, детектор: scipy/pandas/figures в импортах — вне разрешённых; numpy/matplotlib — норма."""
    assert import_roots("import numpy as np\nimport matplotlib.pyplot as plt\nimport json\n") <= ALLOWED_ROOTS
    for src in ("import scipy.stats\n", "from pandas import DataFrame\n", "import figures.runner\n"):
        assert import_roots(src) - ALLOWED_ROOTS, src
    assert import_roots("from .core import color\n") <= ALLOWED_ROOTS


# ---------------------------------------------------------------- VIS-9: цвета SVG демо

def test_inv_vis9_demo_svgs_foreign_colors_empty():
    """VIS-9: 16 demo-*.svg — foreign_colors_in_text == [] при allowed_extra_colors == []."""
    from test_VIZ_figures import foreign_colors_in_text, load_config, token_colors
    paths = _demo_svg_paths()
    expected = {f"demo-{name}-{theme}.svg" for name in ARCHETYPES for theme in THEMES}
    assert {p.name for p in paths} == expected, sorted({p.name for p in paths} ^ expected)
    cfg = load_config()
    assert cfg.get("allowed_extra_colors") == []
    tokens = token_colors()
    problems = []
    for path in paths:
        text = path.read_text(encoding="utf-8")
        foreign = foreign_colors_in_text(text, cfg, tokens)
        if foreign:
            problems.append(f"{path.name}: {foreign}")
    assert problems == [], problems


def test_inv_vis9_detector_foreign_color_caught():
    """VIS-9, детектор: хроматический hex вне токенов ловится, ахроматика и токены — нет."""
    from test_VIZ_figures import foreign_colors_in_text, load_config, token_colors
    cfg = load_config()
    tokens = token_colors()
    foreign = '<svg viewBox="0 0 900 300"><path style="fill: #123456" d="M0 0"/></svg>'
    assert foreign_colors_in_text(foreign, cfg, tokens) == ["#123456"]
    gray = '<svg viewBox="0 0 900 300"><path style="fill: #808080" d="M0 0"/></svg>'
    assert foreign_colors_in_text(gray, cfg, tokens) == []
    token = next(iter(sorted(tokens)))
    ok = f'<svg viewBox="0 0 900 300"><path style="fill: {token}" d="M0 0"/></svg>'
    assert foreign_colors_in_text(ok, cfg, tokens) == []


# ---------------------------------------------------------------- VIS-10: 8 архетипов × пара light/dark

def _sample_kwargs(name):
    if name == "two_bells":
        x = np.linspace(-3.0, 5.0, 120)
        d0 = np.exp(-0.5 * x ** 2)
        d1 = np.exp(-0.5 * (x - 2.0) ** 2)
        return {"dist0": (x, d0), "dist1": (x, d1), "threshold": 1.2, "labels": ("H0", "H1")}
    if name == "power_curve":
        return {"n": np.array([20.0, 40.0, 80.0, 160.0]),
                "power": np.array([0.2, 0.45, 0.7, 0.9]), "mde": 100.0, "target": 0.8}
    if name == "design_plane":
        n_axis = np.linspace(20.0, 200.0, 12)
        mde_axis = np.linspace(0.1, 0.6, 10)
        n_grid, mde_grid = np.meshgrid(n_axis, mde_axis)
        power_grid = np.clip(mde_grid * np.sqrt(n_grid) / 10.0, 0.0, 1.0)
        return {"n_grid": n_grid, "mde_grid": mde_grid, "power_grid": power_grid,
                "point": (80.0, 0.3)}
    if name == "aa_barometer":
        return {"labels": ["A/A", "A/B"], "fpr": np.array([0.04, 0.07]), "nominal": 0.05}
    if name == "trajectory_boundary":
        t = np.linspace(0.1, 1.0, 20)
        return {"t": t, "stat": np.linspace(0.5, 3.0, 20), "boundary": 2.5 / np.sqrt(t)}
    if name == "forest":
        return {"estimates": np.array([0.1, 0.3]), "ci_low": np.array([0.0, 0.15]),
                "ci_high": np.array([0.2, 0.45]), "labels": ["A", "B"],
                "pooled": (0.2, 0.1, 0.3)}
    if name == "effect_ci":
        return {"estimates": np.array([0.1, -0.05]), "ci_low": np.array([0.0, -0.1]),
                "ci_high": np.array([0.2, 0.0]), "labels": ["A", "B"], "threshold": 0.05}
    if name == "funnel":
        se = np.linspace(0.02, 0.1, 10)
        effect = 0.1 + 0.05 * np.sin(np.arange(10, dtype=float))
        grid = np.linspace(0.02, 0.1, 20)
        return {"effect": effect, "se": se,
                "contour": {"center": 0.1,
                            "curves": [(0.1 - 1.96 * grid, grid), (0.1 + 1.96 * grid, grid)]}}
    raise KeyError(name)


def _data_colors(text, theme, tokens):
    colors = {c for c in _svg_colors(text) if not _achromatic(c)}
    theme_roles = {tokens["themes"][theme][key].lower()
                   for key in ("text", "muted", "border", "bg", "bg-soft")}
    if theme == "light":
        theme_roles |= {"#" + value.lstrip("#").lower()
                        for value in (tokens["figure"]["light"]["text"],
                                      tokens["figure"]["light"]["grid"],
                                      tokens["figure"]["light"]["face"],
                                      tokens["figure"]["light"]["axes-edge"])}
    return colors - theme_roles


ARCHETYPE_KINDS = {
    "two_bells": "wide2", "power_curve": "wide2", "design_plane": "square",
    "aa_barometer": "wide2", "trajectory_boundary": "wide2",
    "forest": "single", "effect_ci": "single", "funnel": "single",
}
KIND_SIZES = {"wide3": (9.0, 3.0), "wide2": (9.0, 4.5), "single": (9.0, 5.0), "square": (5.0, 5.0)}


def test_inv_vis10_each_archetype_saves_light_dark_pair(tmp_path):
    """VIS-10: все 8 архетипов с save=<tmp>/<имя> пишут <имя>-light.svg и -dark.svg (16 файлов);
    геометрия (path d и текст) равна, цвета данных совпадают, роли тем различаются; D3-размер — по Т.3."""
    pkg = _viz()
    pkg.setup("light")
    tokens = _tokens()
    palette_chromatic = {v.lower() for v in tokens["palette"]["data"].values() if not _achromatic(v.lower())}
    saved = []
    for name in ARCHETYPES:
        stem = tmp_path / name
        figure = getattr(pkg, name)(**_sample_kwargs(name), save=stem)
        assert isinstance(figure, Figure), name
        size = tuple(float(v) for v in figure.get_size_inches())
        want = KIND_SIZES[ARCHETYPE_KINDS[name]]
        assert all(abs(size[i] - want[i]) < 1e-6 for i in (0, 1)), (name, size, want)
        light_path = tmp_path / f"{name}-light.svg"
        dark_path = tmp_path / f"{name}-dark.svg"
        assert light_path.is_file() and dark_path.is_file(), name
        saved += [light_path, dark_path]
        plt.close(figure)
    assert len(saved) == 16, len(saved)
    assert len(list(tmp_path.glob("*.svg"))) == 16
    problems = []
    light_text_color = tokens["figure"]["light"]["text"].lower()
    dark_text_color = tokens["themes"]["dark"]["text"].lower()
    assert light_text_color != dark_text_color
    for name in ARCHETYPES:
        light = (tmp_path / f"{name}-light.svg").read_text(encoding="utf-8")
        dark = (tmp_path / f"{name}-dark.svg").read_text(encoding="utf-8")
        if _svg_geometry(light) != _svg_geometry(dark):
            problems.append(f"{name}: геометрия light != dark")
        if _data_colors(light, "light", tokens) != _data_colors(dark, "dark", tokens):
            problems.append(f"{name}: цвета данных light {sorted(_data_colors(light, 'light', tokens))} "
                            f"!= dark {sorted(_data_colors(dark, 'dark', tokens))}")
        data_colors = _data_colors(light, "light", tokens)
        if not data_colors or not data_colors <= palette_chromatic:
            problems.append(f"{name}: цвета данных не из palette.data: {sorted(data_colors)}")
        if light_text_color not in _svg_colors(light):
            problems.append(f"{name}: в light нет роли text светлой темы")
        if dark_text_color not in _svg_colors(dark):
            problems.append(f"{name}: в dark нет роли text тёмной темы")
        if dark_text_color in _svg_colors(light):
            problems.append(f"{name}: в light есть текст тёмной темы (роли не различаются)")
    assert problems == [], problems


def test_inv_vis10_detector_geometry_data_and_role_changes_caught(tmp_path):
    """VIS-10, детектор: подмена текста/пути/координаты ломает равенство геометрии (в т.ч. при том же
    числе <path>); подмена цвета данных в dark ломает равенство данных; подмена роли text в dark ловится."""
    pkg = _viz()
    pkg.setup("light")
    tokens = _tokens()
    figure = pkg.forest(**_sample_kwargs("forest"), save=tmp_path / "forest")
    plt.close(figure)
    light = (tmp_path / "forest-light.svg").read_text(encoding="utf-8")
    dark = (tmp_path / "forest-dark.svg").read_text(encoding="utf-8")
    assert _svg_geometry(light) == _svg_geometry(dark)
    changed_text = light.replace(">эффект<", ">effect<", 1)
    assert changed_text != light
    assert _svg_geometry(changed_text) != _svg_geometry(dark)
    dropped_path = re.sub(r"<path\b[^>]*/>", "", light, count=1)
    if dropped_path == light:
        dropped_path = re.sub(r"</path>", "", light, count=1)
    assert _svg_geometry(dropped_path) != _svg_geometry(light)
    moved_path = re.sub(r'(\bd="M )([-0-9.]+)', lambda m: m.group(1) + "999", light, count=1)
    assert moved_path != light
    assert _svg_geometry(moved_path) != _svg_geometry(light)
    data_light = _data_colors(light, "light", tokens)
    data_dark = _data_colors(dark, "dark", tokens)
    assert data_light == data_dark
    h0 = tokens["palette"]["data"]["h0"].lower()
    assert h0 in data_light
    mutated_dark = dark.replace(h0, "#123456")
    assert mutated_dark != dark
    assert _data_colors(mutated_dark, "dark", tokens) != data_light
    dark_text_color = tokens["themes"]["dark"]["text"].lower()
    light_text_color = tokens["figure"]["light"]["text"].lower()
    assert dark_text_color in _svg_colors(dark)
    role_mutated = dark.replace(dark_text_color, light_text_color)
    assert role_mutated != dark
    assert _svg_colors(role_mutated) != _svg_colors(dark)


# ---------------------------------------------------------------- VIS-11: AST «не считает»

def ast_problems(source, filename="<src>"):
    """Нарушения VIS-11 в исходнике: импорты вне разрешённых, scipy/statsmodels/pandas,
    обращения numpy.random / np.random.*, Name-алиас random на numpy."""
    problems = []
    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        return [f"{filename}: SyntaxError: {e}"]
    numpy_aliases = set()
    numpy_random_aliases = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root not in ALLOWED_ROOTS:
                    problems.append(f"{filename}: импорт вне разрешённых: {alias.name}")
                if alias.name == "numpy" or alias.name.startswith("numpy."):
                    numpy_aliases.add(alias.asname or "numpy")
                if alias.name == "numpy.random" or alias.name.startswith("numpy.random."):
                    problems.append(f"{filename}: импорт numpy.random запрещён: {alias.name}")
                    if alias.asname or alias.name == "numpy.random":
                        numpy_random_aliases.add(alias.asname or "numpy.random")
                if alias.asname == "random" and root == "numpy":
                    problems.append(f"{filename}: Name-алиас random на numpy запрещён")
        elif isinstance(node, ast.ImportFrom):
            if node.level != 0:
                continue
            module = node.module or ""
            root = module.split(".")[0]
            if root not in ALLOWED_ROOTS:
                problems.append(f"{filename}: импорт вне разрешённых: {module}")
            if module == "numpy" and any(a.name == "random" or a.asname == "random" for a in node.names):
                problems.append(f"{filename}: from numpy import random запрещён")
                numpy_random_aliases.add("random")
            if module == "numpy.random" or module.startswith("numpy.random."):
                problems.append(f"{filename}: from numpy.random запрещён")
            if module == "numpy":
                for a in node.names:
                    if a.name == "numpy":
                        numpy_aliases.add(a.asname or "numpy")
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr == "random":
            value = node.value
            if isinstance(value, ast.Name) and value.id in numpy_aliases | numpy_random_aliases:
                problems.append(f"{filename}: обращение {value.id}.random запрещено")
            elif isinstance(value, ast.Attribute):
                chain = []
                cur = value
                while isinstance(cur, ast.Attribute):
                    chain.append(cur.attr)
                    cur = cur.value
                if isinstance(cur, ast.Name):
                    chain.append(cur.id)
                if chain and chain[-1] in numpy_aliases and chain[-2:] == ["numpy", "random"]:
                    problems.append(f"{filename}: обращение numpy.random запрещено")
        elif isinstance(node, ast.Name) and node.id == "random" and node.id in numpy_random_aliases:
            problems.append(f"{filename}: Name-алиас random на numpy запрещён")
    return problems


def test_inv_vis11_package_ast_does_not_compute():
    """VIS-11: AST course_viz/*.py — импорты ⊆ разрешённых, нет scipy/statsmodels/pandas и numpy.random."""
    problems = []
    for path in _pkg_sources():
        source = path.read_text(encoding="utf-8")
        problems += ast_problems(source, path.name)
    assert problems == [], problems
    allowed = "import numpy as np\nfrom .core import color\n\ndef f(x):\n    return np.mean(np.asarray(x))\n"
    assert ast_problems(allowed) == []


def test_inv_vis11_detector_scipy_and_numpy_random_caught():
    """VIS-11, детектор: scipy.stats.ttest_ind, np.random.normal, from numpy import random, pandas —
    красный; numpy-арифметика (np.mean/np.linspace/np.exp) — зелёный."""
    ok = ("import numpy as np\n"
          "x = np.linspace(0.0, 1.0, 10)\n"
          "y = np.exp(x)\n"
          "z = np.mean(y)\n")
    assert ast_problems(ok) == []
    assert ast_problems("from scipy import stats\n")
    assert ast_problems("import scipy.stats\n")
    assert ast_problems(ok + "from scipy import stats\nres = stats.ttest_ind(x, y)\n")
    assert ast_problems(ok + "r = np.random.normal(0.0, 1.0, 10)\n")
    assert ast_problems(ok + "rng = np.random.default_rng(1)\n")
    assert ast_problems(ok + "from numpy import random\n")
    assert ast_problems(ok + "import numpy.random as rnd\n")
    assert ast_problems(ok + "import numpy as rnd\nr = rnd.random.normal(0, 1)\n")
    assert ast_problems(ok + "import pandas as pd\n")
    assert ast_problems(ok + "import statsmodels.api as sm\n")


# ---------------------------------------------------------------- T.1/T.2: ядро — токены, размеры, роли

def test_core_no_hex_literals_and_reads_tokens():
    """T.1: в course_viz/*.py нет литералов #rrggbb; значения читаются из design/tokens.json."""
    for path in _pkg_sources():
        text = path.read_text(encoding="utf-8")
        assert not HEX_LITERAL_RX.findall(text), (path.name, HEX_LITERAL_RX.findall(text))
    pkg = _viz()
    tokens = _tokens()
    pkg.setup("light")
    for role in ("h0", "h1", "target", "neutral"):
        assert pkg.color(role) == tokens["palette"]["data"][role]
    assert pkg.color("text") == tokens["figure"]["light"]["text"]
    assert pkg.color("border") == tokens["figure"]["light"]["grid"]
    assert pkg.color("bg") == tokens["figure"]["light"]["face"]
    assert pkg.color("muted") == tokens["themes"]["light"]["muted"]
    assert pkg.color("plate") == tokens["themes"]["light"]["bg-soft"]
    with pytest.raises(KeyError):
        pkg.color("no-such-role")
    pkg.setup("dark")
    assert pkg.color("text") == tokens["themes"]["dark"]["text"]
    assert pkg.color("muted") == tokens["themes"]["dark"]["muted"]
    pkg.setup("light")
    pkg.setup("light")


def test_core_fig_sizes_and_font_rule():
    """T.2: fig(kind) — размеры D3 (9x3, 9x4.5, 9x5, 5x5) и кегль 13 × width_pt / 900."""
    pkg = _viz()
    pkg.setup("light")
    expected = {"wide3": (9.0, 3.0), "wide2": (9.0, 4.5), "single": (9.0, 5.0), "square": (5.0, 5.0)}
    for kind, size in expected.items():
        figure, ax = pkg.fig(kind)
        got = tuple(float(v) for v in figure.get_size_inches())
        assert all(abs(got[i] - size[i]) < 1e-6 for i in (0, 1)), (kind, got)
        assert abs(float(plt.rcParams["font.size"]) - 13.0 * size[0] * 72.0 / 900.0) < 1e-6, kind
        plt.close(figure)
    with pytest.raises(KeyError):
        pkg.fig("no-such-kind")


def test_core_labels_log_axis_and_legend_outside():
    """T.2: title_takeaway, stamp_assumption (мелко, вне данных, цвет muted), log_axis (пометка в подписи,
    минорные деления выключены), legend_outside; в тёмной теме роли читаемы (text/muted из токенов)."""
    pkg = _viz()
    pkg.setup("light")
    figure, ax = pkg.fig("single")
    title = pkg.title_takeaway(ax, "вывод")
    stamp = pkg.stamp_assumption(ax, "допущение")
    ax.plot([0, 1], [0, 1], label="кривая")
    ax.set_xlabel("n")
    pkg.log_axis(ax, "x", ticks=[0.1, 1, 10])
    assert ax.get_xscale() == "log"
    assert "лог. шкала" in ax.get_xlabel()
    legend = pkg.legend_outside(ax)
    assert legend is not None
    figure.canvas.draw()
    assert legend.get_window_extent().x0 >= ax.bbox.x1 - 1e-6, (legend.get_window_extent(), ax.bbox)
    assert stamp.get_fontsize() < matplotlib.rcParams["font.size"]
    assert stamp.get_position()[1] < 0
    assert stamp.get_color() == pkg.color("muted")
    assert title.get_color() == pkg.color("text")
    assert len(ax.get_xticks(minor=True)) == 0
    texts = [t.get_text() for t in ax.texts]
    assert "допущение" in texts
    assert ax.get_title(loc="left") == "вывод"
    plt.close(figure)
    pkg.setup("dark")
    figure, ax = pkg.fig("single")
    title = pkg.title_takeaway(ax, "вывод")
    stamp = pkg.stamp_assumption(ax, "допущение")
    tokens = _tokens()
    assert title.get_color() == pkg.color("text") == tokens["themes"]["dark"]["text"]
    assert stamp.get_color() == pkg.color("muted") == tokens["themes"]["dark"]["muted"]
    plt.close(figure)
    pkg.setup("light")


def test_core_save_pair_from_one_figure(tmp_path):
    """T.2: save_pair из одной светлой фигуры — light (белый фон) и dark (прозрачный фон, роли темы
    перекрашены, данные не тронуты), геометрия равна."""
    pkg = _viz()
    tokens = _tokens()
    pkg.setup("light")
    figure, ax = pkg.fig("single")
    ax.plot([0.0, 1.0], [0.0, 2.0], color=pkg.color("h0"), label="данные")
    pkg.title_takeaway(ax, "заголовок")
    pkg.stamp_assumption(ax, "печать")
    paths = pkg.save_pair(figure, tmp_path / "pair")
    plt.close(figure)
    names = [p.name for p in paths]
    assert names == ["pair-light.svg", "pair-dark.svg"], names
    light = (tmp_path / "pair-light.svg").read_text(encoding="utf-8")
    dark = (tmp_path / "pair-dark.svg").read_text(encoding="utf-8")
    assert _svg_geometry(light) == _svg_geometry(dark)
    assert tokens["palette"]["data"]["h0"].lower() in _svg_colors(light)
    assert tokens["palette"]["data"]["h0"].lower() in _svg_colors(dark)
    assert tokens["figure"]["light"]["face"].lower() in _svg_colors(light)
    dark_markers = {m.group(0).lower() for m in re.finditer(r"fill:\s*(#[0-9a-fA-F]{6})", dark)}
    assert tokens["figure"]["light"]["face"].lower() not in dark_markers
    assert tokens["themes"]["dark"]["text"].lower() in _svg_colors(dark)
    assert tokens["figure"]["light"]["text"].lower() in _svg_colors(light)
    assert pkg.color("h0") == tokens["palette"]["data"]["h0"]


def test_archetype_two_bells_accepts_samples():
    """T.3: two_bells принимает и выборки (готовые массивы), рисует без вычисления статистики."""
    pkg = _viz()
    pkg.setup("light")
    figure = pkg.two_bells(np.linspace(-3, 3, 60), np.linspace(-2, 4, 60), threshold=0.5)
    assert figure.axes
    plt.close(figure)


def test_build_demo_is_deterministic(tmp_path):
    """T.4: генератор демо детерминирован — два прогона в разные каталоги байт-равны (16 файлов); набор
    имён совпадает с закоммиченными figures/viz/demo-*-{light,dark}.svg. Побайтовая сверка с коммитом
    зависит от ОС (CRLF на хосте, `-0` в маркере forest между Python 3.13 хоста и 3.12 образа) и
    проверяется нативно, а не в образе."""
    if str(VIZ) not in sys.path:
        sys.path.insert(0, str(VIZ))
    build_demo = importlib.import_module("build_demo")
    pkg = _viz()
    pkg.setup("light")
    first, second = tmp_path / "a", tmp_path / "b"
    for target in (first, second):
        for name in ARCHETYPES:
            figure = build_demo.render(name, getattr(build_demo, f"data_{name}"),
                                       save=target / f"demo-{name}")
            plt.close(figure)
    names = sorted(p.name for p in first.glob("*.svg"))
    assert len(names) == 16, names
    assert names == sorted(p.name for p in second.glob("*.svg"))
    assert names == sorted(p.name for p in VIZ.glob("demo-*-*.svg"))
    for name in names:
        assert (first / name).read_bytes() == (second / name).read_bytes(), name


def test_demo_notebook_executed_inline_with_8_png():
    """T.4: figures/viz/demo.ipynb вне корпуса и исполнен: execution_count у всех code-ячеек, есть
    %matplotlib inline (без него kernel берёт Agg и plt.show() не даёт outputs), 8 image/png с сигнатурой
    PNG, вызовы всех 8 архетипов, ошибок в outputs нет."""
    nb_path = VIZ / "demo.ipynb"
    assert nb_path.is_file()
    assert COURSE not in nb_path.parents
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    code_cells = [c for c in nb["cells"] if c["cell_type"] == "code"]
    assert code_cells
    sources = ["".join(c.get("source", [])) for c in code_cells]
    assert any("%matplotlib inline" in s for s in sources), "нет %matplotlib inline"
    assert all(c.get("execution_count") is not None for c in code_cells), "ноутбук не исполнен"
    pngs = 0
    for cell in code_cells:
        for out in cell.get("outputs", []):
            assert out.get("output_type") != "error", out
            png_b64 = (out.get("data") or {}).get("image/png")
            if png_b64:
                assert base64.b64decode(png_b64).startswith(b"\x89PNG\r\n\x1a\n"), "image/png не PNG"
                pngs += 1
    assert pngs == len(ARCHETYPES), pngs
    joined = "\n".join(sources)
    for name in ARCHETYPES:
        assert f'render("{name}"' in joined, name


# ---------------------------------------------------------------- VIS-55: граница инструмента

def _load_build():
    return _load("figures_build_vis03", BUILD_PY)


def tool_hits(paths):
    return [p for p in paths if p in TOOL_FILES or re.match(r"^figures/(l\d{2}|p\d)/", p)]


def test_inv_vis55_tool_files_and_figures_untouched():
    """VIS-55: дифф задачи не трогает TOOL_FILES и figures/<slug>/; 24 манифеста свежие (tool_sha256 и
    notebook_sha256 равны источникам)."""
    build = _load_build()
    assert build.TOOL_FILES == TOOL_FILES
    task = _task_paths()
    if task is None:
        pytest.skip("нет git-объектов для диффа VIS-03")
    assert task, "дифф VIS-03 пуст — граничный тест не проверил бы ничего"
    assert tool_hits(task) == [], tool_hits(task)
    manifests = sorted(p for p in FIG.glob("*/manifest.json") if SLUG_RX.fullmatch(p.parent.name))
    assert len(manifests) == MANIFESTS, [p.as_posix() for p in manifests]
    problems = []
    for path in manifests:
        manifest = json.loads(path.read_text(encoding="utf-8"))
        slug = path.parent.name
        lesson = build._find_lesson(slug)
        nb_sha, _req_sha, tool_sha = build._env_hashes(lesson)
        if manifest.get("tool_sha256") != tool_sha:
            problems.append(f"{slug}: tool_sha256 != _env_hashes(занятие)[2]")
        if manifest.get("notebook_sha256") != nb_sha:
            problems.append(f"{slug}: notebook_sha256 != sha256(ноутбука)")
        if manifest.get("notebook_sha256") != _sha256(build._nb_path(lesson)):
            problems.append(f"{slug}: notebook_sha256 != sha256(источника)")
    assert problems == [], problems


def test_inv_vis55_detector_tool_byte_change_changes_hash(monkeypatch, tmp_path):
    """VIS-55, детектор: изменённый байт TOOL_FILES меняет `_env_hashes(занятие)[2]` (копия дерева)."""
    build = _load_build()
    for rel in TOOL_FILES:
        src = ROOT / rel
        dst = tmp_path / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(src.read_bytes())
    req = tmp_path / "tests" / "requirements-tests.txt"
    req.parent.mkdir(parents=True, exist_ok=True)
    req.write_bytes((ROOT / "tests" / "requirements-tests.txt").read_bytes())
    lesson = tmp_path / "lesson"
    lesson.mkdir()
    (lesson / "lecture.ipynb").write_bytes(b'{"cells": []}\n')
    real_tool_sha = build._env_hashes(build._find_lesson("l06"))[2]
    monkeypatch.setattr(build, "ROOT", tmp_path)
    _, _, before = build._env_hashes(lesson)
    assert before == real_tool_sha
    for rel in TOOL_FILES:
        target = tmp_path / rel
        original = target.read_bytes()
        target.write_bytes(original + b"\n")
        _, _, after = build._env_hashes(lesson)
        assert after != before, f"изменённый байт {rel} не изменил tool_sha256"
        target.write_bytes(original)


def test_inv_vis55_detector_tool_and_figure_paths_are_forbidden():
    """VIS-55, детектор списков: TOOL_FILES и файлы figures/<slug>/ — из «Не входит»."""
    hits = tool_hits(TOOL_FILES + ["figures/l06/manifest.json", "figures/p5/x-light.svg"])
    assert set(hits) == set(TOOL_FILES + ["figures/l06/manifest.json", "figures/p5/x-light.svg"])
    for path in TOOL_FILES + ["figures/l06/manifest.json"]:
        assert in_forbidden([path]), path
        assert outside_allowed([path]), path
    assert tool_hits(["course_viz/core.py", "figures/viz/build_demo.py"]) == []


# ---------------------------------------------------------------- VIS-56: демо вне корпуса

def test_inv_vis56_demo_outside_corpus_counters_unchanged():
    """VIS-56: MANIFESTS VIS-01 == 24, ноутбуков корпуса == 24, слагов в отчёте VIS-05 == 23; demo.ipynb и
    16 SVG не добавляют ни манифеста, ни слага."""
    from test_VIS01 import MANIFESTS as VIS01_MANIFESTS
    assert len(VIS01_MANIFESTS) == MANIFESTS, [p.as_posix() for p in VIS01_MANIFESTS]
    notebooks = sorted(COURSE.glob("*/*.ipynb"))
    assert len(notebooks) == MANIFESTS, [p.as_posix() for p in notebooks]
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    lessons = report.get("lessons") or {}
    assert len(lessons) == REPORT_SLUGS, sorted(lessons)
    assert "p5" not in lessons and "viz" not in lessons
    demo_nb = VIZ / "demo.ipynb"
    assert demo_nb.is_file()
    assert len(_demo_svg_paths()) == 16
    assert not any(p.parent.name == "viz" for p in VIS01_MANIFESTS)
    assert not any(p.parent.name == "viz" for p in sorted(FIG.glob("*/manifest.json")))


def test_inv_vis56_detector_extra_manifest_or_notebook_caught(tmp_path):
    """VIS-56, детектор: лишний манифест в figures/viz/ или лишний ноутбук корпуса ломает счётчики."""
    viz = tmp_path / "figures" / "viz"
    viz.mkdir(parents=True)
    (viz / "manifest.json").write_text("{}", encoding="utf-8")
    globbed = sorted(p.parent.name for p in (tmp_path / "figures").glob("*/manifest.json"))
    assert globbed == ["viz"]
    course = tmp_path / "course"
    (course / "d1").mkdir(parents=True)
    (course / "d1" / "lecture.ipynb").write_text("{}", encoding="utf-8")
    (course / "d1" / "extra.ipynb").write_text("{}", encoding="utf-8")
    assert len(sorted(course.glob("*/*.ipynb"))) == 2 != MANIFESTS


# ---------------------------------------------------------------- VIS-57: figures/viz/ и глоб манифестов

def test_inv_vis57_viz_dir_does_not_break_manifest_glob():
    """VIS-57: figures/viz/ без manifest.json и interact/; глоб figures/*/manifest.json == 24."""
    from test_VIS06 import viz_dir_problems
    assert viz_dir_problems(VIZ) == [], viz_dir_problems(VIZ)
    assert not (VIZ / "manifest.json").exists()
    assert not (VIZ / "interact").exists()
    assert not (VIZ / "demo.html").exists()
    manifests = sorted(ROOT.glob("figures/*/manifest.json"))
    assert len(manifests) == MANIFESTS, [p.as_posix() for p in manifests]
    assert not any(p.parent.name == "viz" for p in manifests)


def test_inv_vis57_detector_viz_manifest_or_interact_caught(tmp_path):
    """VIS-57, детектор: manifest.json или interact/ в figures/viz/ — нарушение (ср. VIS-52)."""
    from test_VIS06 import viz_dir_problems
    viz = tmp_path / "figures" / "viz"
    viz.mkdir(parents=True)
    assert viz_dir_problems(viz) == []
    (viz / "manifest.json").write_text("{}", encoding="utf-8")
    assert viz_dir_problems(viz)
    (viz / "manifest.json").unlink()
    (viz / "interact").mkdir()
    assert viz_dir_problems(viz)


# ---------------------------------------------------------------- VIS-58: шрифт и кегль демо

def dark_font_problems(rel, text):
    """VIS-58: дополнительная проверка font-family у тёмной демо-фигуры (кегль — vis6_problems для обеих тем)."""
    if "font-family" not in text:
        return [f"{rel}: нет font-family"]
    problems = []
    for fam in CSS_FONT_FAMILY_RX.findall(text):
        if "Inter" not in fam:
            problems.append(f"{rel}: font-family без Inter: {fam.strip()!r}")
    return problems


def test_inv_vis58_demo_svgs_inter_and_min_font_size():
    """VIS-58: demo-*-light.svg и demo-*-dark.svg — vis6_problems == [] (Inter, max font-size × 900 /
    viewBox >= 13) для обеих тем (критерий 6); у dark дополнительно font-family содержит Inter."""
    from test_VIS02b import vis6_problems
    light_files = sorted(VIZ.glob("demo-*-light.svg"))
    dark_files = sorted(VIZ.glob("demo-*-dark.svg"))
    assert len(light_files) == len(ARCHETYPES) == len(dark_files), (len(light_files), len(dark_files))
    problems = []
    for path in light_files + dark_files:
        problems += vis6_problems(path.relative_to(ROOT).as_posix(), path.read_text(encoding="utf-8"))
    for path in dark_files:
        problems += dark_font_problems(path.relative_to(ROOT).as_posix(), path.read_text(encoding="utf-8"))
    assert problems == [], problems


def test_inv_vis58_detector_small_font_and_foreign_family_caught():
    """VIS-58, детектор: кегль ниже порога VIS-6 и чужое семейство (в т.ч. в dark) ловятся."""
    from test_VIS02b import vis6_problems
    small = ('<svg viewBox="0 0 900 300">'
             '<text style="font-size: 12px; font-family: \'Inter\'">x</text></svg>')
    assert any("font-size" in p for p in vis6_problems("demo-x-light.svg", small))
    assert any("font-size" in p for p in vis6_problems("demo-x-dark.svg", small))
    foreign = ('<svg viewBox="0 0 900 300">'
               '<text style="font-size: 13px; font-family: \'DejaVu Sans\'">x</text></svg>')
    assert any("font-family" in p for p in vis6_problems("demo-x-light.svg", foreign))
    assert any("font-family" in p for p in vis6_problems("demo-x-dark.svg", foreign))
    assert dark_font_problems("demo-x-dark.svg", foreign)
    ok = ('<svg viewBox="0 0 900 300">'
          '<text style="font-size: 13.5px; font-family: \'Inter\'">x</text></svg>')
    assert vis6_problems("demo-x-light.svg", ok) == []
    assert vis6_problems("demo-x-dark.svg", ok) == []
    assert dark_font_problems("demo-x-dark.svg", ok) == []


# ---------------------------------------------------------------- VIS-59: границы диффа

BASE = "9554937"          # закрывающий коммит VIS-06 (specs/VIS-03.md, §Статус)
START = "4870fb7"         # коммит спеки VIS-03 (первый после BASE, добавивший specs/VIS-03.md)
INHERITED_PATHS = frozenset({
    "IMPROVEMENT-BACKLOG.md", "docs/PROGRESS.md", "specs/VIS-03.md", "tests/test_ENV01.py",
})
ALLOWED_RX = [
    r"^course_viz/",
    r"^specs/VIS-03\.md$",
    r"^tests/test_VIS03\.py$",
    r"^tests/test_ENV01\.py$",
    r"^tests/README\.md$",
    r"^figures/viz/demo\.ipynb$",
    r"^figures/viz/build_demo\.py$",
    r"^figures/viz/demo-[^/]+-(light|dark)\.svg$",
    r"^reports/(coder|tester|reviewer)-VIS-03\.md$",
    r"^reports/cycles/VIS-03-.*\.json$",
]
FORBIDDEN_RX = [
    r"^1\. Дизайн и анализ экспериментов/",
    r"^figures/(runner|restyle|restyle_gif|fix_dark_svg|build|palette)\.py$",
    r"^figures/rc/", r"^figures/style/", r"^figures/fonts/",
    r"^figures/(heavy|interact|timeouts)\.json$",
    r"^figures/(l\d{2}|p\d)/",
    r"^figures/viz/(?!build_demo\.py$|demo\.ipynb$|demo-[^/]+-(light|dark)\.svg$)",
    r"^tests/exec_helpers\.py$",
    r"^tests/test_VIS01\.py$", r"^tests/test_VIS02b\.py$",
    r"^tests/test_VIZ_figures\.py$", r"^tests/test_VIS06\.py$",
    r"^tests/viz-figures-config\.json$", r"^tests/fixtures/viz-figures-.*\.json$",
    r"^reports/viz-figures\.json$",
    r"^env/", r"^design/", r"^site/", r"^docs/decisions/", r"^README\.md$",
    r"^IMPROVEMENT-BACKLOG\.md$", r"^docs/PROGRESS\.md$",
]


def _closing_commit(cwd=ROOT, start=START):
    """Первый коммит после START, добавивший tests/test_VIS03.py; до коммита — None."""
    out = _git("log", "--format=%H", "--reverse", f"{start}..HEAD", "--", "tests/test_VIS03.py", cwd=cwd)
    if out is None:
        return None
    lines = [ln.strip() for ln in out.decode("utf-8").splitlines() if ln.strip()]
    return lines[0] if lines else None


def _task_paths(cwd=ROOT, start=START):
    end = _closing_commit(cwd=cwd, start=start)
    return _paths(start, end, cwd=cwd) if end else _paths(start, cwd=cwd)


def outside_allowed(paths):
    return [p for p in paths if not any(re.match(rx, p) for rx in ALLOWED_RX)]


def in_forbidden(paths):
    return [p for p in paths if any(re.search(rx, p) for rx in FORBIDDEN_RX)]


def test_inv_vis59_boundary_task_diff_within_allowed_and_no_forbidden():
    """VIS-59: дифф задачи START..<закрывающий> ⊆ разрешённых путей, «Не входит» нет; полный дифф
    BASE..<закрывающий> = унаследованные BASE..START ∪ задача."""
    task = _task_paths()
    if task is None:
        pytest.skip("нет git-объектов для диффа VIS-03")
    assert task, "дифф VIS-03 пуст — граничный тест не проверил бы ничего"
    assert outside_allowed(task) == [], f"вне разрешённых путей: {outside_allowed(task)}"
    assert in_forbidden(task) == [], f"пути из «Не входит»: {in_forbidden(task)}"
    end = _closing_commit()
    inherited = _paths(BASE, START)
    full = _paths(BASE, end) if end else _paths(BASE)
    if inherited is None or full is None:
        pytest.skip("нет git-объектов BASE..START (унаследованные пути)")
    assert set(inherited) == set(INHERITED_PATHS), sorted(set(inherited) ^ set(INHERITED_PATHS))
    assert set(full) == set(inherited) | set(task), sorted(set(full) ^ (set(inherited) | set(task)))
    beyond = [p for p in full if p not in set(inherited)]
    assert outside_allowed(beyond) == [], f"вне разрешённых путей: {outside_allowed(beyond)}"
    assert in_forbidden(beyond) == [], f"пути из «Не входит»: {in_forbidden(beyond)}"


def test_inv_vis59_boundary_detectors_lists():
    """VIS-59, детектор списков: разрешённые пути проходят, «Не входит» (корпус, TOOL_FILES, figures/<slug>/
    и figures/viz сверх демо, test_VIS*, env/design/site, docs/decisions, README, бэклог/PROGRESS) — нарушение."""
    assert outside_allowed(["README.md"]) == ["README.md"]
    allowed = [
        "course_viz/__init__.py", "course_viz/core.py", "course_viz/archetypes.py", "course_viz/_tokens.py",
        "specs/VIS-03.md", "tests/test_VIS03.py", "tests/test_ENV01.py", "tests/README.md",
        "figures/viz/demo.ipynb", "figures/viz/build_demo.py",
        "figures/viz/demo-two_bells-light.svg", "figures/viz/demo-funnel-dark.svg",
        "reports/coder-VIS-03.md", "reports/tester-VIS-03.md", "reports/reviewer-VIS-03.md",
        "reports/cycles/VIS-03-round-1.json",
    ]
    assert outside_allowed(allowed) == []
    assert in_forbidden(allowed) == []
    banned = [
        "1. Дизайн и анализ экспериментов/06. X/lecture.ipynb",
        "figures/runner.py", "figures/restyle.py", "figures/restyle_gif.py", "figures/palette.py",
        "figures/build.py", "figures/fix_dark_svg.py", "figures/rc/matplotlibrc",
        "figures/style/dark.mplstyle", "figures/style/light.mplstyle",
        "figures/heavy.json", "figures/interact.json", "figures/timeouts.json",
        "figures/fonts/Inter-Regular.ttf",
        "figures/l06/manifest.json", "figures/l06/b11-weekly-light.svg", "figures/p5/x.png",
        "figures/viz/manifest.json", "figures/viz/interact/frames.svg", "figures/viz/demo.html",
        "figures/viz/preview.html", "figures/viz/build_preview.py", "figures/viz/extra.txt",
        "tests/exec_helpers.py", "tests/test_VIS01.py", "tests/test_VIS02b.py",
        "tests/test_VIZ_figures.py", "tests/test_VIS06.py", "tests/viz-figures-config.json",
        "tests/fixtures/viz-figures-baseline.json", "tests/fixtures/viz-figures-pilot-baseline.json",
        "reports/viz-figures.json", "env/css/app.css", "design/tokens.json", "design/build_tokens.py",
        "site/build_site.py", "docs/decisions/0047-visual-language.md", "README.md",
        "IMPROVEMENT-BACKLOG.md", "docs/PROGRESS.md",
    ]
    for path in banned:
        assert in_forbidden([path]), path
        assert outside_allowed([path]), path


def _synthetic_repo(tmp_path, commits):
    repo = tmp_path / "repo"
    repo.mkdir(parents=True)
    if _git("init", "-q", cwd=repo) is None:
        pytest.skip("в окружении нет git: синтетическая история для детектора невозможна")
    shas = []
    for msg, rels in commits:
        for rel in rels:
            path = repo / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(msg + "\n", encoding="utf-8")
        ok = _git("add", "-A", cwd=repo) is not None
        ok = ok and _git("-c", "user.name=vis03", "-c", "user.email=vis03@example.com",
                         "commit", "-q", "-m", msg, cwd=repo) is not None
        head = _git("rev-parse", "HEAD", cwd=repo) if ok else None
        sha = head.decode("ascii").strip() if head else None
        assert sha and sha not in shas, f"синтетический коммит «{msg}» не создан"
        shas.append(sha)
    return repo, shas


def test_inv_vis59_boundary_detector_synthetic_history(tmp_path):
    """VIS-59, детектор на синтетической истории: правка после закрывающего коммита не входит в дифф задачи;
    запрещённый путь внутри задачи ловится; путь вне списка — outside_allowed."""
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / "later", [
        ("base", ["README.md"]), ("spec", ["specs/VIS-03.md"]),
        ("task", ["tests/test_VIS03.py", "course_viz/core.py"]),
        ("later", ["figures/palette.py"])])
    paths = _paths(start, task, cwd=repo)
    assert paths == ["course_viz/core.py", "tests/test_VIS03.py"], paths
    assert outside_allowed(paths) == [] and in_forbidden(paths) == []
    assert "figures/palette.py" in _paths(start, "HEAD", cwd=repo)
    assert in_forbidden(_paths(start, "HEAD", cwd=repo)) == ["figures/palette.py"]
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / "mutant", [
        ("base", ["README.md"]), ("spec", ["specs/VIS-03.md"]),
        ("task", ["tests/test_VIS03.py", "figures/runner.py"]),
        ("later", ["tests/test_B05.py"])])
    mutant = _paths(start, task, cwd=repo)
    assert in_forbidden(mutant) == ["figures/runner.py"]
    assert outside_allowed(["README.md"]) == ["README.md"]


def test_inv_vis59_boundary_closing_commit_freezes_end(tmp_path):
    """VIS-59, детектор заморозки: закрывающий коммит — первый, добавивший tests/test_VIS03.py; правки после
    него не входят в дифф задачи; мутант внутри диапазона ловится."""
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / "frozen", [
        ("base", ["README.md"]), ("spec", ["specs/VIS-03.md"]),
        ("task", ["tests/test_VIS03.py", "tests/README.md"]),
        ("later", ["tests/test_VIS03.py", "figures/palette.py"])])
    assert _closing_commit(cwd=repo, start=start) == task
    paths = _task_paths(cwd=repo, start=start)
    assert paths == ["tests/README.md", "tests/test_VIS03.py"], paths
    assert outside_allowed(paths) == [] and in_forbidden(paths) == []
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / "mutant", [
        ("base", ["README.md"]), ("spec", ["specs/VIS-03.md"]),
        ("task", ["tests/test_VIS03.py", "figures/l06/manifest.json"]),
        ("later", ["tests/test_B05.py"])])
    assert _closing_commit(cwd=repo, start=start) == task
    assert in_forbidden(_task_paths(cwd=repo, start=start)) == ["figures/l06/manifest.json"]


def test_inv_vis59_boundary_inherited_spec_commit_accounted(tmp_path):
    """VIS-59, детектор учёта унаследованных путей: BASE..START в дифф задачи не входит; полный дифф
    base..task = inherited ∪ task; мутант — запрещённый путь внутри задачи — ловится."""
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / "inherited", [
        ("base", ["README.md"]),
        ("spec", ["IMPROVEMENT-BACKLOG.md", "specs/VIS-03.md", "docs/PROGRESS.md", "tests/test_ENV01.py"]),
        ("task", ["tests/test_VIS03.py"]), ("later", ["figures/palette.py"])])
    inherited = _paths(base, start, cwd=repo)
    assert inherited == ["IMPROVEMENT-BACKLOG.md", "docs/PROGRESS.md", "specs/VIS-03.md",
                         "tests/test_ENV01.py"], inherited
    task_paths = _paths(start, task, cwd=repo)
    assert task_paths == ["tests/test_VIS03.py"], task_paths
    full = _paths(base, task, cwd=repo)
    assert set(full) == set(inherited) | set(task_paths)
    assert [p for p in full if p not in set(inherited)] == ["tests/test_VIS03.py"]
    assert in_forbidden(inherited) == ["IMPROVEMENT-BACKLOG.md", "docs/PROGRESS.md"]
    assert outside_allowed(task_paths) == [] and in_forbidden(task_paths) == []
    mutant = _paths(start, "HEAD", cwd=repo)
    assert in_forbidden(mutant) == ["figures/palette.py"]
    assert "figures/palette.py" not in full
