"""VIS-02b — перевыгонка фигур под шрифт A (Inter + JetBrains Mono), типоразмеры D3, restyle* на palette.py.

Постановка — specs/VIS-02b.md (база границ `fcf9046` — закрывающий коммит VIS-02, коммит спеки `d8f829e`).

Инварианты (specs/VIS-02b.md, раздел «Инварианты для тестов»):

  VIS-6   контентный (корпус 24)        для каждого `figures/<slug>/*-light.svg`: max font-size × 900 / viewBox_width ≥ 13,
                                        и font-family в SVG — Inter (все объявления содержат Inter).
  VIS-38  структурный + исполняемость    SETUP_TEMPLATE регистрирует `font_manager.addfont` для `figures/fonts/*.ttf`,
                                        `font.family`/`font.sans-serif` = Inter, `font.monospace` = JetBrains Mono;
                                        `figures/rc/matplotlibrc` сохраняет ровно `svg.hashsalt: env09-pilot` и
                                        `svg.fonttype: none`; подпроцесс исполняет SETUP_TEMPLATE (addfont + family) и
                                        `findfont` находит Inter и JetBrains Mono в `figures/fonts/`; перехват создания
                                        фигуры выставляет font.size по figsize[0] (13 × width_pt / 900).
  VIS-39  структурный + контентный      `figures/restyle.py`/`restyle_gif.py` не содержат литералов палитры темы;
                                        `DARK_TEXT/DARK_MUTED/DARK_BORDER/DARK_PLATE/DARK_BG` — атрибуты palette.py,
                                        равные токенам (`themes.dark.text/muted/border/bg-soft/bg`); детектор:
                                        подмена константы в palette.py или возврат литерала в restyle* — красный.
  VIS-40  структурный                   `figures/palette.py` в `figures/build.py::TOOL_FILES`; `_env_hashes(занятие)[2]`
                                        меняется при изменении байта любого файла TOOL_FILES (включая palette.py).
  VIS-41  структурный + исполняемость    ровно 24 `figures/<slug>/manifest.json`; у каждого tool_sha256 ==
                                        `_env_hashes(занятие)[2]`, notebook_sha256 == sha256(ноутбука),
                                        requirements_sha256 == sha256(tests/requirements-tests.txt),
                                        cache_key == `_cache_key(хеши, docker_image_id)`, `_manifest_ok`;
                                        без docker исполняется тело `--verify` (`_verify_lesson`), сам `--verify`
                                        OK для всех 24 (нужен docker — skip, как test_ENV28); детектор подмены
                                        манифеста.
  VIS-42  контентный + детектор         `tests/test_ENV46.py` читает DARK_BG/DARK_TEXT атрибутами модуля (не
                                        `ast.literal_eval`); функция ENV-94 сохранена и не ослаблена (не skip,
                                        утверждения на месте); ENV-94: `restyle_gif(исходник)` == `-dark.gif`
                                        для 6 GIF и DARK_BG/DARK_TEXT == --bg/--text тёмной темы app.css.
  VIS-43  структурный                   ENV-1: ни один `.ipynb` не изменён (дифф задачи и полный дифф
                                        `fcf9046..<закрывающий>` без `*.ipynb`), notebook_sha256 24 манифестов
                                        равны sha256 источников.
  VIS-44  структурный                   границы: дифф `d8f829e..<закрывающий VIS-02b>` ⊆ «Разрешённые пути»,
                                        путей из «Не входит» нет; полный дифф `fcf9046..<закрывающий>` =
                                        унаследованные BASE..START (коммит спеки, INHERITED_PATHS) ∪ задача;
                                        детекторы на списках и синтетической истории.
  VIS-45  структурный + детектор        (круг 2) `env/js/render.js`: `TALL_ASPECT = 1.65` (решение заказчика
                                        2026-12-18, ADR 0047 рев. 8; ровно 2 знака после точки), классификация
                                        `aspect < TALL_ASPECT ? 'tall' : 'wide'`, CSS-предел 62vh для tall не изменился
                                        (`_tall_problems` ENV-45); детектор: порог 1.6/1.66/1.650 или снятый 62vh →
                                        красный; значение порога читается из render.js, а не литералом текста.

`VIS-7` (aspect) в VIS-02b не проверяется — обоснование в specs/VIS-02b.md «Что НЕ делается».
"""
import ast
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from exec_helpers import ROOT

BASE = 'fcf9046'          # база границ VIS-02b (закрывающий коммит VIS-02)
START = 'd8f829e'         # коммит спеки VIS-02b: до него в BASE..START — только коммит спеки
# Унаследованные пути BASE..START (коммит спеки d8f829e, форман): спека, учётные файлы формана, белый список
# ENV01E. Заморожены историей; в дифф задачи (START..<закрывающий>) не входят и «Не входит» для кодера не считаются.
INHERITED_PATHS = frozenset({
    'IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md', 'specs/VIS-02b.md', 'tests/test_ENV01.py',
})
COURSE = ROOT / '1. Дизайн и анализ экспериментов'
TOKENS = ROOT / 'design' / 'tokens.json'
FIG = ROOT / 'figures'
APP_CSS = ROOT / 'env' / 'css' / 'app.css'
RENDER = ROOT / 'env' / 'js' / 'render.js'
SLUGS = [f'l{n:02d}' for n in range(1, 18)] + [f'p{n}' for n in range(1, 8)]
SLUG_RX = re.compile(r'^(l\d{2}|p\d)$')
MANIFEST_SLUGS = 24
PALETTE_ATTRS = {'DARK_TEXT': 'text', 'DARK_MUTED': 'muted', 'DARK_BORDER': 'border',
                 'DARK_PLATE': 'bg-soft', 'DARK_BG': 'bg'}
RESTYLE_ATTRS = {'DARK_TEXT': 'text', 'DARK_MUTED': 'muted', 'DARK_BORDER': 'border', 'DARK_PLATE': 'bg-soft'}
GIF_ATTRS = {'DARK_TEXT': 'text', 'DARK_BG': 'bg'}
GIFS = [('01', 'l01_bootstrap'), ('02', 'l02_power_n'), ('02', 'l02_peeking'), ('04', 'l04_bh'),
        ('06', 'l06_rollout'), ('14', 'l14_thompson')]   # 6 GIF без l10 (генератор, ENV-13)

# «Разрешённые пути изменений» specs/VIS-02b.md (§Границы) — тело граничного теста VIS-44.
ALLOWED_RX = [
    r'^figures/runner\.py$', r'^figures/rc/matplotlibrc$',
    r'^figures/style/(dark|light)\.mplstyle$',
    r'^figures/restyle\.py$', r'^figures/restyle_gif\.py$', r'^figures/build\.py$',
    r'^figures/(l\d\d|p\d)/manifest\.json$',
    r'^figures/(l\d\d|p\d)/.*\.(svg|png)$',
    r'^figures/(l\d\d|p\d)/interact/',
    r'^figures/(l\d\d|p\d)/run-outputs\.json$',
    r'^tests/test_VIS01\.py$', r'^tests/test_ENV46\.py$', r'^tests/test_VIS02b\.py$',
    r'^tests/README\.md$', r'^tests/test_ENV01\.py$',
    r'^specs/VIS-02b\.md$',
    r'^reports/(coder|tester|reviewer)-VIS-02b\.md$',
    r'^reports/cycles/VIS-02b-.*\.json$',
]
# «Не входит» specs/VIS-02b.md (§Границы): любой путь из изменений VIS-02b здесь — нарушение.
FORBIDDEN_RX = [
    r'\.ipynb$',                                                              # ноутбуки (ENV-1; ядра 03/07/12/15, П1–П2)
    r'^figures/palette\.py$', r'^figures/fix_dark_svg\.py$',
    r'^figures/fonts/', r'^figures/rc/(?!matplotlibrc$)',
    r'^figures/(heavy|interact|timeouts)\.json$', r'^tests/exec_helpers\.py$',
    r'^figures/[^/]+/numbers\.md$',
    r'^figures/style/(?!dark\.mplstyle$|light\.mplstyle$)',
    r'^env/', r'^design/', r'^site/', r'^docs/decisions/',
    r'^tests/test_ENV28\.py$', r'^tests/test_V8\.py$', r'^tests/test_ENV34e_b\.py$', r'^tests/test_ENV56b\.py$',
    r'^IMPROVEMENT-BACKLOG\.md$', r'^docs/PROGRESS\.md$',                      # только форман
]


def _sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 16), b''):
            h.update(chunk)
    return h.hexdigest()


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _build():
    return _load('figures_build_vis02b', FIG / 'build.py')


def _runner():
    return _load('figures_runner_vis02b', FIG / 'runner.py')


def _palette():
    return _load('figures_palette_vis02b', FIG / 'palette.py')


def _restyle():
    return _load('figures_restyle_vis02b', FIG / 'restyle.py')


def _restyle_gif():
    return _load('figures_restyle_gif_vis02b', FIG / 'restyle_gif.py')


def _git(*args, cwd=ROOT):
    try:
        r = subprocess.run(['git', *args], cwd=cwd, capture_output=True)
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


def _changed_paths(base, end, cwd=ROOT):
    out = _git('diff', '--name-only', base, end, cwd=cwd)
    if out is None:
        pytest.skip(f'нет git-объектов {base}..{end} (границы диффа задачи)')
    return [n for n in out.decode('utf-8').splitlines() if n]


def _paths(base, end=None, cwd=ROOT):
    if end is not None:
        out = _git('diff', '--name-only', base, end, cwd=cwd)
        if out is None:
            return None
        return [ln for ln in out.decode('utf-8').splitlines() if ln]
    diff = _git('diff', '--name-only', base, cwd=cwd)
    untracked = _git('ls-files', '--others', '--exclude-standard', cwd=cwd)
    if diff is None or untracked is None:
        return None
    return sorted({ln for ln in diff.decode('utf-8').splitlines() + untracked.decode('utf-8').splitlines() if ln})


def _closing_commit(cwd=ROOT, base=BASE):
    """Закрывающий коммит VIS-02b — первый коммит после базы, добавивший `tests/test_VIS02b.py`; до коммита — None."""
    out = _git('log', '--format=%H', '--reverse', f'{base}..HEAD', '--', 'tests/test_VIS02b.py', cwd=cwd)
    if out is None:
        return None
    lines = [ln.strip() for ln in out.decode('utf-8').splitlines() if ln.strip()]
    return lines[0] if lines else None


def _task_paths(cwd=ROOT, base=BASE, start=START):
    end = _closing_commit(cwd=cwd, base=base)
    return _paths(start, end, cwd=cwd) if end else _paths(start, cwd=cwd)


def _manifests():
    paths = sorted(FIG.glob('*/manifest.json'))
    paths = [p for p in paths if SLUG_RX.fullmatch(p.parent.name)]
    assert len(paths) == MANIFEST_SLUGS, [p.as_posix() for p in paths]
    return [(p, json.loads(p.read_text(encoding='utf-8'))) for p in paths]


# ---------------------------------------------------------------- VIS-6: кегль и шрифт light-SVG

TEXT_STYLE_RX = re.compile(r'<text\b[^>]*\bstyle="([^"]*)"', re.S)
FONT_SIZE_RX = re.compile(r'font-size:\s*([0-9.]+)(?:px)?')
FONT_FAMILY_RX = re.compile(r"font-family:\s*([^;\"']+(?:'[^']*'[^;\"']*)*)")


def vis6_problems(rel, text):
    """Нарушения VIS-6 в одном light-SVG: кегль в колонке 900 px < 13 или font-family без Inter."""
    problems = []
    m = re.search(r'viewBox="([^"]+)"', text)
    if not m:
        return [f'{rel}: нет viewBox']
    parts = m.group(1).replace(',', ' ').split()
    if len(parts) != 4:
        return [f'{rel}: странный viewBox {m.group(1)!r}']
    width = float(parts[2])
    if width <= 0:
        return [f'{rel}: ширина viewBox {width}']
    sizes = [float(x) for x in re.findall(r'font-size:\s*([0-9.]+)px', text)]
    if not sizes:
        return [f'{rel}: нет font-size в тексте SVG']
    ratio = max(sizes) * 900.0 / width
    if ratio < 13:
        problems.append(f'{rel}: max font-size {max(sizes)} × 900 / viewBox {width} = {ratio:.4f} < 13')
    families = re.findall(r'font-family:\s*([^;"]+)', text)
    if not families:
        problems.append(f'{rel}: нет font-family')
    for fam in families:
        if 'Inter' not in fam:
            problems.append(f'{rel}: font-family без Inter: {fam.strip()!r}')
    return problems


def test_inv_vis6_light_svgs_font_size_and_family():
    """VIS-6: каждый light-SVG 24 занятий — max font-size × 900 / viewBox_width ≥ 13 и font-family — Inter."""
    files = sorted(p for p in FIG.glob('*/*-light.svg') if SLUG_RX.fullmatch(p.parent.name))
    assert files, 'нет light-SVG в figures/<slug>/'
    problems = []
    for p in files:
        problems += vis6_problems(p.relative_to(ROOT).as_posix(), p.read_text(encoding='utf-8'))
    assert problems == [], '\n'.join(problems[:40]) + (f'\n... ещё {len(problems) - 40}' if len(problems) > 40 else '')


def test_inv_vis6_detector_small_font_and_foreign_family_are_caught():
    """VIS-6, детектор: кегль ниже порога (13.2 × 900 / 921.946 = 12.89) и чужой font-family ловятся; Inter и
    достаточный кегль — нет."""
    svg = ('<svg viewBox="0 0 921.94625 272.950819">'
           '<text style="font-size: 13.2px; font-family: \'Inter\'">x</text></svg>')
    assert vis6_problems('figures/l06/b11-weekly-light.svg', svg)
    ok = ('<svg viewBox="0 0 921.94625 272.950819">'
          '<text style="font-size: 13.52px; font-family: \'Inter\'">x</text></svg>')
    assert vis6_problems('figures/l06/b11-weekly-light.svg', ok) == []
    foreign = ('<svg viewBox="0 0 900 300">'
               '<text style="font-size: 14px; font-family: \'DejaVu Sans\'">x</text></svg>')
    assert any('font-family' in p for p in vis6_problems('figures/l06/x-light.svg', foreign))
    # маттекст: второе семейство (cmex10) при Inter в первом тексте — тоже нарушение (ловится любое объявление)
    mathtext = ('<svg viewBox="0 0 900 300">'
                '<text style="font-size: 14px; font-family: \'Inter\'">x</text>'
                '<text style="font-size: 12px; font-family: \'cmex10\'">∫</text></svg>')
    problems = vis6_problems('figures/l06/math-light.svg', mathtext)
    assert any('font-family' in p and 'cmex10' in p for p in problems), problems


# ---------------------------------------------------------------- VIS-38: регистрация шрифта и механизм кегля

VIS38_SCRIPT = r'''
import glob, json, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

FIGURES_DIR = Path(sys.argv[1])
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location("runner_vis38", Path(sys.argv[2]))
_runner = _ilu.module_from_spec(_spec)
_spec.loader.exec_module(_runner)
src = _runner.SETUP_TEMPLATE
ns = {"__name__": "__vis38__"}


class _Events:
    def register(self, *a, **k):
        pass


class _IP:
    events = _Events()


ns["get_ipython"] = lambda: _IP()
src = (src.replace("__FIGURES_DIR__", str(FIGURES_DIR).replace("\\", "/"))
          .replace("__CAPTURE_DIR__", str(Path(sys.argv[3])).replace("\\", "/"))
          .replace("__HEAVY_SOURCES__", "[]")
          .replace("__PNG_DPI__", "100"))
exec(compile(src, "SETUP_TEMPLATE", "exec"), ns)

from matplotlib import font_manager as fm
out = {}
for fam in ("Inter", "JetBrains Mono"):
    try:
        out[fam] = fm.findfont(fm.FontProperties(family=fam), fallback_to_default=False)
    except Exception:
        out[fam] = "NOT FOUND"
out["font.family"] = list(plt.rcParams["font.family"])
out["font.sans-serif"] = list(plt.rcParams["font.sans-serif"])
out["font.monospace"] = list(plt.rcParams["font.monospace"])
fig, ax = plt.subplots(figsize=(15, 4.5))
out["font.size_15"] = plt.rcParams["font.size"]
out["axes.titlesize_15"] = plt.rcParams["axes.titlesize"]
out["xtick.labelsize_15"] = plt.rcParams["xtick.labelsize"]
out["figure.figsize"] = list(plt.rcParams["figure.figsize"])
plt.close(fig)

# Перехват кегля: фигура без осей, весь текст задан явным fontsize=11 (случай l08) — после захвата
# max font-size × 900 / viewBox_width обязан быть >= 13 (правило D3 доводит кегль).
plt.rcParams["svg.fonttype"] = "none"
fig2, ax2 = plt.subplots(figsize=(13.8, 3.9))
ax2.axis("off")
ax2.text(0.5, 0.5, "H1", ha="center", va="center", fontsize=11)
ax2.set_title("Шаг 1: H1, p = 0.02", fontsize=11)
plt.show()
import re as _re
_svg = (Path(sys.argv[3]) / "fig_000_light.svg").read_text(encoding="utf-8")
_m = _re.search(r'viewBox="([^"]+)"', _svg)
_w = float(_m.group(1).split()[2])
_sizes = [float(x) for x in _re.findall(r'font-size:\s*([0-9.]+)px', _svg)]
out["forced_ratio"] = max(_sizes) * 900.0 / _w if _sizes else None
out["forced_max_fs"] = max(_sizes) if _sizes else None
out["forced_viewbox_w"] = _w
print("RESULT=" + json.dumps(out))
'''


def _run_vis38(tmp_path):
    import matplotlib  # noqa: F401  (если matplotlib нет — тест упадёт осмысленно, как VIS-5)
    script = tmp_path / 'vis38_setup.py'
    script.write_text(VIS38_SCRIPT, encoding='utf-8')
    r = subprocess.run([sys.executable, str(script), str(FIG), str(FIG / 'runner.py'), str(tmp_path)],
                       cwd=ROOT, capture_output=True, text=True, encoding='utf-8',
                       env={**os.environ, 'PYTHONUTF8': '1', 'MPLBACKEND': 'Agg'})
    assert r.returncode == 0, r.stdout + r.stderr
    lines = [ln for ln in r.stdout.splitlines() if ln.startswith('RESULT=')]
    assert lines, r.stdout + r.stderr
    return json.loads(lines[-1][len('RESULT='):])


def vis38_template_problems(tpl, rc_lines):
    """Нарушения VIS-38 в SETUP_TEMPLATE и некомментарных строках matplotlibrc: нет addfont для
    `figures/fonts/*.ttf`, font.family/font.sans-serif != Inter, нет font.monospace JetBrains Mono, mathtext не
    на Inter/с fallback; строки rc не равны ровно двум исходным (svg.hashsalt / svg.fonttype: none)."""
    problems = []
    if 'addfont' not in tpl or 'fonts/*.ttf' not in tpl:
        problems.append('нет addfont для figures/fonts/*.ttf')
    if "plt.rcParams['font.family'] = 'Inter'" not in tpl:
        problems.append("font.family != 'Inter'")
    if "plt.rcParams['font.sans-serif'] = ['Inter'" not in tpl:
        problems.append("font.sans-serif != ['Inter', ...]")
    if "'JetBrains Mono'" not in tpl or 'font.monospace' not in tpl:
        problems.append('нет font.monospace с JetBrains Mono')
    if 'mathtext.fontset' not in tpl or "mathtext.rm'] = 'Inter'" not in tpl:
        problems.append('mathtext не настроен на Inter')
    if "mathtext.fallback'] = 'None'" not in tpl:
        problems.append('mathtext.fallback не None (расширяемые символы уйдут в cmex10)')
    expected_rc = ['svg.hashsalt: env09-pilot', 'svg.fonttype: none']
    if rc_lines != expected_rc:
        problems.append(f'matplotlibrc: {rc_lines} != {expected_rc}')
    return problems


def test_inv_vis38_setup_template_registers_fonts_and_family():
    """VIS-38 (структурный): SETUP_TEMPLATE регистрирует `font_manager.addfont` для `figures/fonts/*.ttf`,
    задаёт font.family/font.sans-serif = Inter и font.monospace = JetBrains Mono; matplotlibrc сохраняет ровно
    `svg.hashsalt: env09-pilot` и `svg.fonttype: none`."""
    runner = _runner()
    rc_lines = [ln.strip() for ln in (FIG / 'rc' / 'matplotlibrc').read_text(encoding='utf-8').splitlines()
                if ln.strip() and not ln.strip().startswith('#')]
    problems = vis38_template_problems(runner.SETUP_TEMPLATE, rc_lines)
    assert problems == [], problems


def test_inv_vis38_setup_template_executes_addfont_and_finds_families(tmp_path):
    """VIS-38 (исполняемость): исполненный SETUP_TEMPLATE (addfont + family) находит Inter и JetBrains Mono в
    `figures/fonts/`, mathtext — Inter; перехват создания фигуры выставляет font.size/производные по figsize[0]
    (13 × 15 × 72 / 900 = 15.6), дефолт — figsize (9, 5), 9.5 pt (одиночный 1.8 → 9.5 pt); font-family после
    sns.set_theme (сброса shрифта) возвращается перехватом."""
    res = _run_vis38(tmp_path)
    for fam in ('Inter', 'JetBrains Mono'):
        assert res.get(fam) != 'NOT FOUND', res
        p = Path(res[fam]).resolve()
        assert p.is_file() and p.parent == (FIG / 'fonts').resolve(), (fam, p)
    assert res['font.family'] == ['Inter'], res
    assert res['font.sans-serif'][0] == 'Inter', res
    assert res['font.monospace'][0] == 'JetBrains Mono', res
    assert res['figure.figsize'] == [9.0, 5.0], res
    assert res['font.size_15'] == pytest.approx(15.6), res
    assert res['axes.titlesize_15'] == pytest.approx(15.6), res
    assert res['xtick.labelsize_15'] == pytest.approx(15.6), res
    assert 'mathtext.fontset' in _runner().SETUP_TEMPLATE and "'Inter'" in _runner().SETUP_TEMPLATE
    assert "mathtext.fallback'] = 'None'" in _runner().SETUP_TEMPLATE, 'fallback на cmex10 даёт font-family без Inter'
    assert '_enforce_min_font21' in _runner().SETUP_TEMPLATE and '_svg_font_ratio21' in _runner().SETUP_TEMPLATE
    assert res['forced_ratio'] is not None and res['forced_ratio'] >= 13.0, res
    assert res['forced_max_fs'] > 11.0, res


def test_inv_vis38_detector_foreign_family_and_no_font_settings():
    """VIS-38, детектор: подменённый font.family (Arial), удалённый addfont, снятый mathtext.fallback и
    matplotlibrc без `svg.fonttype: none` — нарушение (через vis38_template_problems, мутант ловится)."""
    runner = _runner()
    tpl = runner.SETUP_TEMPLATE
    rc_text = (FIG / 'rc' / 'matplotlibrc').read_text(encoding='utf-8')
    rc_lines = [ln.strip() for ln in rc_text.splitlines() if ln.strip() and not ln.strip().startswith('#')]
    assert vis38_template_problems(tpl, rc_lines) == []
    foreign = tpl.replace("plt.rcParams['font.family'] = 'Inter'", "plt.rcParams['font.family'] = 'Arial'")
    assert foreign != tpl
    assert any('font.family' in p for p in vis38_template_problems(foreign, rc_lines))
    no_addfont = tpl.replace('addfont', 'noop')
    assert any('addfont' in p for p in vis38_template_problems(no_addfont, rc_lines))
    no_fallback = tpl.replace("plt.rcParams['mathtext.fallback'] = 'None'", '')
    assert any('fallback' in p for p in vis38_template_problems(no_fallback, rc_lines))
    mutated_rc = [ln.strip() for ln in rc_text.replace('svg.fonttype: none', '# svg.fonttype: none').splitlines()
                  if ln.strip() and not ln.strip().startswith('#')]
    assert any('matplotlibrc' in p for p in vis38_template_problems(tpl, mutated_rc))


# ---------------------------------------------------------------- VIS-39: restyle* на palette.py

COLOR_HEX_RX = re.compile(r'#[0-9a-fA-F]{6}\b')


def palette_literal_problems(rel, text, palette_values):
    """Литералы палитры темы в исходнике restyle*: строковые константы (не docstring), равные hex-значению
    токена тёмной темы; «black» в детекторах ахроматики restyle.py — не литерал."""
    tree = ast.parse(text)
    docs = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) \
                    and isinstance(first.value.value, str):
                docs.add(id(first.value))
    values = {v.lower() for v in palette_values}
    hits, stack = [], []

    def visit(node):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            stack.append(node.name)
        if isinstance(node, ast.Constant) and id(node) not in docs and isinstance(node.value, str):
            fn = stack[-1] if stack else ''
            if node.value.lower() in values:
                hits.append((node.lineno, node.value))
            elif rel == 'figures/restyle.py' and node.value == 'black' \
                    and fn not in ('_is_black', '_recolor_black_edges'):
                hits.append((node.lineno, node.value))
            elif rel == 'figures/restyle_gif.py' and node.value in ('white', 'black'):
                hits.append((node.lineno, node.value))
        for child in ast.iter_child_nodes(node):
            visit(child)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            stack.pop()

    visit(tree)
    return hits


def vis39_problems(restyle_mod, gif_mod, palette_mod, tokens):
    """Нарушения VIS-39: константы restyle* равны palette.py и токенам themes.dark; литералов палитры в
    restyle* нет; классы restyle и gif берут значения из palette.py (не держат свои)."""
    problems = []
    dark = tokens['themes']['dark']
    for name, key in PALETTE_ATTRS.items():
        if getattr(palette_mod, name, None) != dark[key]:
            problems.append(f'palette.{name} = {getattr(palette_mod, name, None)!r} ≠ themes.dark.{key} = {dark[key]!r}')
    for name, key in RESTYLE_ATTRS.items():
        if getattr(restyle_mod, name, None) != dark[key]:
            problems.append(f'restyle.{name} = {getattr(restyle_mod, name, None)!r} ≠ themes.dark.{key}')
        if getattr(restyle_mod, name, None) != getattr(palette_mod, name, None):
            problems.append(f'restyle.{name} ≠ palette.{name}')
    for name, key in GIF_ATTRS.items():
        if getattr(gif_mod, name, None) != dark[key]:
            problems.append(f'restyle_gif.{name} = {getattr(gif_mod, name, None)!r} ≠ themes.dark.{key}')
        if getattr(gif_mod, name, None) != getattr(palette_mod, name, None):
            problems.append(f'restyle_gif.{name} ≠ palette.{name}')
    return problems


def _palette_values(tokens):
    dark = tokens['themes']['dark']
    return [dark[k] for k in ('text', 'muted', 'border', 'bg-soft', 'bg')]


def test_inv_vis39_restyle_constants_from_palette_and_no_literals():
    """VIS-39: DARK_* restyle.py/restyle_gif.py равны palette.py и токенам themes.dark.*; литералов палитры темы в
    исходниках restyle* нет (только атрибуты palette.py)."""
    tokens = json.loads(TOKENS.read_text(encoding='utf-8'))
    palette, restyle, gif = _palette(), _restyle(), _restyle_gif()
    assert vis39_problems(restyle, gif, palette, tokens) == []
    values = _palette_values(tokens)
    for rel in ('figures/restyle.py', 'figures/restyle_gif.py'):
        text = (ROOT / rel).read_text(encoding='utf-8')
        assert palette_literal_problems(rel, text, values) == [], rel
        assert 'palette' in text and '_load_palette' in text, rel
    # исходник не задаёт DARK_* hex-литералом
    for rel in ('figures/restyle.py', 'figures/restyle_gif.py'):
        text = (ROOT / rel).read_text(encoding='utf-8')
        for name in ('DARK_TEXT', 'DARK_MUTED', 'DARK_BORDER', 'DARK_PLATE', 'DARK_BG'):
            assert not re.search(rf'^{name}\s*=\s*["\']#', text, re.M), (rel, name)


def test_inv_vis39_detector_palette_mutation_and_literal_return_caught(tmp_path):
    """VIS-39, детектор: подмена константы в копии palette.py → константы restyle* расходятся с токенами; возврат
    hex-литерала в копию restyle*.py → литерал ловится с номером строки; «black» в детекторах — не литерал, в
    другой функции — литерал."""
    tokens = json.loads(TOKENS.read_text(encoding='utf-8'))
    values = _palette_values(tokens)
    tree = tmp_path / 'figures'
    tree.mkdir()
    for name in ('palette.py', 'restyle.py', 'restyle_gif.py'):
        shutil.copyfile(FIG / name, tree / name)
    pal = _palette()
    assert vis39_problems(_restyle(), _restyle_gif(), pal, tokens) == []

    mut_palette = tree / 'palette.py'
    src = mut_palette.read_text(encoding='utf-8')
    src = src.replace('DARK_TEXT = "#e8eaed"', 'DARK_TEXT = "#e8eaeb"')
    assert '#e8eaeb' in src
    mut_palette.write_text(src, encoding='utf-8')
    pal2 = _load('palette_mut_vis39', mut_palette)
    problems = vis39_problems(_restyle(), _restyle_gif(), pal2, tokens)
    assert problems and any('palette.DARK_TEXT' in p for p in problems), problems

    restyle_copy = tree / 'restyle.py'
    original = restyle_copy.read_text(encoding='utf-8')
    mutated = original + '\nLEGACY = "#e8eaed"\n'
    assert palette_literal_problems('figures/restyle.py', mutated, values)
    n = len(mutated.splitlines())
    hits = palette_literal_problems('figures/restyle.py', mutated, values)
    assert (n, '#e8eaed') in hits, hits
    ok = ('"""#e8eaed"""\ndef _is_black(c):\n    return _near(c, "black")\n'
          'def _recolor_black_edges(c):\n    return _rgb("black")\n')
    assert palette_literal_problems('figures/restyle.py', ok, values) == []
    bad = 'def paint(c):\n    return _near(c, "black")\n'
    assert palette_literal_problems('figures/restyle.py', bad, values) == [(2, 'black')]


# ---------------------------------------------------------------- VIS-40: palette.py в TOOL_FILES и хеше

def _copy_tool_tree(tmp_path):
    """Копия figures/build.py с деревом TOOL_FILES во временном каталоге (детектор VIS-40/VIS-41): ROOT копии —
    временный каталог; ноутбук занятия — пустой JSON (в хеш инструмента [2] не входит)."""
    real = _build()
    repo = tmp_path / 'repo'
    for rel in ('figures/build.py', *real.TOOL_FILES, 'tests/requirements-tests.txt'):
        dst = repo / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, dst)
    lesson = repo / real.COURSE / '06. Копия'
    lesson.mkdir(parents=True)
    (lesson / 'lecture.ipynb').write_bytes(b'{}')
    return _load('figures_build_vis02b_copy', repo / 'figures' / 'build.py'), lesson


def test_inv_vis40_palette_in_tool_files_and_changes_tool_hash(tmp_path):
    """VIS-40: `figures/palette.py` в build.TOOL_FILES; изменение байта любого файла TOOL_FILES (включая
    palette.py) меняет `_env_hashes(занятие)[2]` (детектор на копии дерева)."""
    build = _build()
    assert 'figures/palette.py' in build.TOOL_FILES, build.TOOL_FILES
    assert len(build.TOOL_FILES) == len(set(build.TOOL_FILES)), build.TOOL_FILES
    copy, lesson = _copy_tool_tree(tmp_path)
    assert copy.ROOT != build.ROOT and copy._find_lesson('l06') == lesson
    before = copy._env_hashes(lesson)[2]
    assert before == copy._env_hashes(lesson)[2], 'хеш инструмента недетерминирован'
    assert before == build._env_hashes(build._find_lesson('l06'))[2], 'копия дерева TOOL_FILES ≠ реальному инструменту'
    # изменённый байт ЛЮБОГО файла TOOL_FILES (включая palette.py) меняет хеш инструмента
    for rel in sorted(set(copy.TOOL_FILES)):
        victim = copy.ROOT / rel
        assert victim.is_file(), rel
        data = victim.read_bytes()
        victim.write_bytes(data[:-1] + bytes([data[-1] ^ 1]))
        assert copy._env_hashes(lesson)[2] != before, rel
        victim.write_bytes(data)
        assert copy._env_hashes(lesson)[2] == before, rel
    # без palette.py в списке хеш другой — детектор видит именно включение файла
    saved = list(copy.TOOL_FILES)
    copy.TOOL_FILES = [f for f in saved if f != 'figures/palette.py']
    assert copy._env_hashes(lesson)[2] != before
    copy.TOOL_FILES = saved
    assert copy._env_hashes(lesson)[2] == before


# ---------------------------------------------------------------- VIS-41: свежесть манифестов

def vis41_manifest_problems(slug, m, nb_sha, req_sha, tool_sha, build, manifest_path=None):
    """Нарушения VIS-41 у одного манифеста: slug, tool/notebook/requirements sha256 = текущим, cache_key =
    _cache_key(хеши, docker_image_id) (docker не нужен); при manifest_path — _manifest_ok (файлы фигур/кадров
    манифеста на месте). Пусто — свежий манифест."""
    problems = []
    if m.get('slug') != slug:
        problems.append(f'{slug}: slug {m.get("slug")!r}')
    if m.get('tool_sha256') != tool_sha:
        problems.append(f'{slug}: tool_sha256 ≠ _env_hashes[2]')
    if m.get('notebook_sha256') != nb_sha:
        problems.append(f'{slug}: notebook_sha256 ≠ sha256(ноутбука)')
    if m.get('requirements_sha256') != req_sha:
        problems.append(f'{slug}: requirements_sha256 ≠ sha256(requirements-tests.txt)')
    docker_id = m.get('docker_image_id')
    if not docker_id:
        problems.append(f'{slug}: нет docker_image_id')
    else:
        key = build._cache_key(nb_sha, req_sha, tool_sha, docker_id)
        if m.get('cache_key') != key:
            problems.append(f'{slug}: cache_key ≠ _cache_key(хеши, docker_image_id)')
        if manifest_path is not None and not build._manifest_ok(manifest_path, key):
            problems.append(f'{slug}: _manifest_ok — файлы фигур/кадров манифеста не на месте')
    return problems


def test_inv_vis41_manifests_fresh_hashes():
    """VIS-41: ровно 24 manifest.json; у каждого tool_sha256 == _env_hashes(занятие)[2] (с palette.py в
    TOOL_FILES), notebook_sha256 == sha256(ноутбука), requirements_sha256 == sha256(requirements-tests.txt),
    cache_key = _cache_key(хеши, docker_image_id), _manifest_ok (файлы на месте); без docker исполняется
    остальное тело `build.py --verify` — `_verify_lesson` (тяжёлые ячейки, D4, interact-сетка и sha кадров)."""
    build = _build()
    manifests = _manifests()
    assert {p.parent.name for p, _ in manifests} == set(SLUGS)
    req_sha = _sha256(ROOT / 'tests' / 'requirements-tests.txt')
    problems, verify_problems = [], []
    for p, m in manifests:
        lesson = build._find_lesson(m['slug'])
        nb_sha, req, tool_sha = build._env_hashes(lesson)
        problems += vis41_manifest_problems(p.parent.name, m, nb_sha, req_sha, tool_sha, build, p)
        verify_problems += [f'{p.parent.name}: {x}' for x in build._verify_lesson(m['slug'], lesson, p.parent)]
    assert problems == [], problems
    assert verify_problems == [], verify_problems


def test_inv_vis41_detector_tampered_manifest_is_caught():
    """VIS-41, детектор: подмена tool_sha256 / notebook_sha256 / requirements_sha256 / cache_key / slug в
    копии манифеста — нарушение; свежий манифест — норма."""
    build = _build()
    p, m = _manifests()[0]
    lesson = build._find_lesson(m['slug'])
    nb_sha, req_sha, tool_sha = build._env_hashes(lesson)
    assert vis41_manifest_problems(m['slug'], m, nb_sha, req_sha, tool_sha, build, p) == []
    for key in ('tool_sha256', 'notebook_sha256', 'requirements_sha256'):
        bad = dict(m, **{key: '0' * 64})
        hits = vis41_manifest_problems(m['slug'], bad, nb_sha, req_sha, tool_sha, build)
        assert any(key in x for x in hits), (key, hits)
    bad = dict(m, cache_key='0' * 64)
    assert any('cache_key' in x for x in
               vis41_manifest_problems(m['slug'], bad, nb_sha, req_sha, tool_sha, build))
    bad = dict(m, slug='l99')
    assert any('slug' in x for x in vis41_manifest_problems(m['slug'], bad, nb_sha, req_sha, tool_sha, build))


def test_inv_vis41_verify_ok_without_rerun():
    """VIS-41 (исполняемость): `build.py --verify` OK для всех 24 занятий (нужен docker; без docker — skip, как
    test_ENV28)."""
    if not shutil.which('docker'):
        pytest.skip('build.py --verify сверяет id docker-образа (нужен docker)')
    bad = []
    for slug in SLUGS:
        r = subprocess.run([sys.executable, str(FIG / 'build.py'), '--lesson', slug, '--verify'],
                           cwd=str(ROOT), capture_output=True, timeout=300)
        if r.returncode != 0:
            bad.append((slug, (r.stdout + r.stderr).decode('utf-8', errors='replace')))
    assert bad == [], bad


# ---------------------------------------------------------------- VIS-42: tests/test_ENV46.py — атрибуты модуля

ENV46_ENV94_TEST = 'test_env94_restyle_is_reproducible_and_uses_theme_palette'


def env46_env94_problems(source):
    """Нарушения сохранности ENV-94 в tests/test_ENV46.py: функции `ENV46_ENV94_TEST` нет, она помечена
    skip/xfail/вызывает skip, или в ней пропало одно из утверждений: атрибуты DARK_BG/DARK_TEXT, сверка с
    --bg/--text тёмной темы app.css, воспроизводимость restyle_gif(исходник) == -dark.gif, assert."""
    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        return [f'tests/test_ENV46.py не парсится: {e}']
    fn = next((n for n in tree.body
               if isinstance(n, ast.FunctionDef) and n.name == ENV46_ENV94_TEST), None)
    if fn is None:
        return [f'нет {ENV46_ENV94_TEST} (ENV-94)']
    problems = []
    for dec in fn.decorator_list:
        text = ast.unparse(dec)
        if 'skip' in text or 'xfail' in text:
            problems.append(f'{ENV46_ENV94_TEST}: декоратор ослабляет тест: {text}')
    for node in ast.walk(fn):
        if isinstance(node, ast.Call):
            f = node.func
            name = f.attr if isinstance(f, ast.Attribute) else (f.id if isinstance(f, ast.Name) else '')
            if name in ('skip', 'xfail'):
                problems.append(f'{ENV46_ENV94_TEST}: вызов {name}() ослабляет тест')
    seg = ast.get_source_segment(source, fn) or ''
    for needle in ('DARK_BG', 'DARK_TEXT', '--bg', '--text', 'restyle_gif', '-dark.gif', 'assert'):
        if needle not in seg:
            problems.append(f'{ENV46_ENV94_TEST}: нет {needle!r}')
    return problems


def vis42_problems(source):
    """Нарушения VIS-42 в исходнике tests/test_ENV46.py: DARK_* читаются не через ast.literal_eval, а атрибутами
    модуля (`DARK_BG`/`DARK_TEXT`); функция ENV-94 сохранена и не ослаблена (skip/xfail/утверждения)."""
    problems = []
    if 'literal_eval' in source:
        problems.append('tests/test_ENV46.py использует ast.literal_eval')
    for attr in ('DARK_BG', 'DARK_TEXT'):
        if attr not in source:
            problems.append(f'tests/test_ENV46.py не упоминает {attr}')
    problems += env46_env94_problems(source)
    return problems


def _gi_folders():
    out = {}
    for d in COURSE.iterdir():
        if d.is_dir():
            out[d.name.split('. ', 1)[0]] = d
    return out


def test_inv_vis42_env46_reads_attributes_and_env94_preserved():
    """VIS-42: tests/test_ENV46.py — атрибуты DARK_BG/DARK_TEXT модуля (не ast.literal_eval); ENV-94 сохранён:
    DARK_BG/DARK_TEXT == --bg/--text тёмной темы app.css и restyle_gif(исходник) == -dark.gif для 6 GIF."""
    env46 = ROOT / 'tests' / 'test_ENV46.py'
    src = env46.read_text(encoding='utf-8')
    assert vis42_problems(src) == []
    # атрибуты модуля действительно читаются (getattr/DARK_BG)
    assert re.search(r'DARK_BG', src) and re.search(r'DARK_TEXT', src)
    assert '.DARK_BG' in src or "getattr(rg, 'DARK_BG')" in src or 'getattr(rg, name)' in src
    assert '.DARK_TEXT' in src or "getattr(rg, 'DARK_TEXT')" in src or 'getattr(rg, name)' in src
    gif = _restyle_gif()
    css = APP_CSS.read_text(encoding='utf-8')
    block = re.search(r':root\[data-theme="dark"\]\s*\{([^}]*)\}', css).group(1)
    dark_css = dict(re.findall(r'--([\w-]+)\s*:\s*([^;]+);', block))
    assert gif.DARK_BG == dark_css['bg'].strip() and gif.DARK_TEXT == dark_css['text'].strip()
    folders = _gi_folders()
    for num, name in GIFS:
        assets = folders[num] / 'assets'
        src_bytes = (assets / f'{name}.gif').read_bytes()
        dark_bytes = (assets / f'{name}-dark.gif').read_bytes()
        assert gif.restyle_gif(src_bytes) == dark_bytes, name


def test_inv_vis42_detector_literal_eval_in_source_is_caught():
    """VIS-42, детектор: исходник с ast.literal_eval, без DARK_* или без функции ENV-94, с skip-декоратором
    или ослабленным утверждением (нет -dark.gif) — нарушение; текущий tests/test_ENV46.py — норма."""
    assert vis42_problems("consts = {t.id: ast.literal_eval(n.value) for ...}")
    assert any('literal_eval' in p for p in vis42_problems("x = ast.literal_eval(y)"))
    assert any('DARK_BG' in p for p in vis42_problems("x = 1"))
    ok = (
        'def test_env94_restyle_is_reproducible_and_uses_theme_palette():\n'
        '    rg = _tool()\n'
        '    consts = {"DARK_BG": rg.DARK_BG, "DARK_TEXT": rg.DARK_TEXT}\n'
        '    dark_css = _dark_palette(ENV_CSS.read_text(encoding="utf-8"))\n'
        '    assert consts == {"DARK_BG": dark_css["--bg"], "DARK_TEXT": dark_css["--text"]}\n'
        '    assert rg.restyle_gif(src) == dark_bytes, "-dark.gif"\n')
    assert vis42_problems(ok) == [], vis42_problems(ok)
    src = (ROOT / 'tests' / 'test_ENV46.py').read_text(encoding='utf-8')
    assert vis42_problems(src) == []
    skipped = src.replace(f'def {ENV46_ENV94_TEST}',
                          f'@pytest.mark.skip(reason="x")\ndef {ENV46_ENV94_TEST}', 1)
    assert skipped != src
    assert any('skip' in p for p in vis42_problems(skipped)), vis42_problems(skipped)
    weakened = src.replace('-dark.gif', '-light.gif')
    assert weakened != src
    assert any('-dark.gif' in p for p in vis42_problems(weakened)), vis42_problems(weakened)
    removed = src.replace(f'def {ENV46_ENV94_TEST}', 'def removed_env94', 1)
    assert removed != src
    assert any('test_env94_restyle' in p for p in vis42_problems(removed)), vis42_problems(removed)


# ---------------------------------------------------------------- VIS-43: ENV-1 — ноутбуки не изменены

def test_inv_vis43_notebooks_untouched_and_manifest_nb_sha_equal_sources():
    """VIS-43 (ENV-1): в диффе задачи VIS-02b и в полном диффе `fcf9046..<закрывающий>` нет `*.ipynb`;
    notebook_sha256 всех 24 манифестов равны sha256 источников; `figures/<slug>/numbers.md` не менялись."""
    task = _task_paths()
    if task is None:
        pytest.skip('нет git-объектов для диффа VIS-02b')
    nb_changed = [p for p in task if p.endswith('.ipynb')]
    assert nb_changed == [], f'изменены ноутбуки: {nb_changed}'
    end = _closing_commit()
    full = _paths(BASE, end) if end else _paths(BASE)
    if full is None:
        pytest.skip(f'нет git-объектов для полного диффа от базы {BASE}')
    nb_full = [p for p in full if p.endswith('.ipynb')]
    assert nb_full == [], f'изменены ноутбуки в диффе {BASE}..<закрывающий>: {nb_full}'
    build = _build()
    manifests = _manifests()
    problems = []
    for p, m in manifests:
        lesson = build._find_lesson(m['slug'])
        nb_sha = build._env_hashes(lesson)[0]
        if m.get('notebook_sha256') != nb_sha:
            problems.append(f'{p.parent.name}: notebook_sha256 ≠ sha256({build._nb_path(lesson).name})')
    assert problems == [], problems
    assert [x for x in task if re.search(r'/numbers\.md$', x)] == []


# ---------------------------------------------------------------- VIS-44: границы задачи

def outside_allowed(paths):
    """Пути вне «Разрешённых путей» (ALLOWED_RX) — тело граничного теста VIS-44."""
    return [p for p in paths if not any(re.match(rx, p) for rx in ALLOWED_RX)]


def in_forbidden(paths):
    """Пути, совпавшие с «Не входит» (FORBIDDEN_RX)."""
    return [p for p in paths if any(re.search(rx, p) for rx in FORBIDDEN_RX)]


def test_inv_vis44_boundary_task_diff_within_allowed_and_no_forbidden():
    """VIS-44: дифф VIS-02b (от коммита спеки d8f829e до закрывающего коммита VIS-02b; до коммита — рабочее
    дерево) ⊆ «Разрешённые пути»; путей из «Не входит» нет. Полный дифф от базы fcf9046 = унаследованные пути
    BASE..START (коммит спеки, INHERITED_PATHS) ∪ дифф задачи; вне унаследованных — только разрешённые, из
    «Не входит» — ничего."""
    task = _task_paths()
    if task is None:
        pytest.skip('нет git-объектов d8f829e/закрывающего коммита (границы диффа задачи)')
    assert task, 'дифф VIS-02b пуст — граничный тест не проверил бы ничего'
    outside = outside_allowed(task)
    assert outside == [], f'вне разрешённых путей: {outside}'
    forbidden = in_forbidden(task)
    assert forbidden == [], f'пути из «Не входит»: {forbidden}'
    end = _closing_commit()
    inherited = _paths(BASE, START)
    full = _paths(BASE, end) if end else _paths(BASE)
    if inherited is None or full is None:
        pytest.skip(f'нет git-объектов {BASE}..{START} (унаследованные пути)')
    assert set(inherited) == set(INHERITED_PATHS), sorted(set(inherited) ^ set(INHERITED_PATHS))
    assert set(full) == set(inherited) | set(task), sorted(set(full) ^ (set(inherited) | set(task)))
    beyond = [p for p in full if p not in set(inherited)]
    assert outside_allowed(beyond) == [], f'вне разрешённых путей: {outside_allowed(beyond)}'
    assert in_forbidden(beyond) == [], f'пути из «Не входит»: {in_forbidden(beyond)}'


def test_inv_vis44_boundary_detectors_lists():
    """VIS-44, детектор списков: путь вне разрешённых → нарушение; запрещённые пути (ноутбуки, palette.py,
    fix_dark_svg, fonts, env/design/site, docs/decisions, test_ENV28/V8/ENV34e_b/ENV56b, numbers.md,
    PROGRESS/бэклог) → нарушение; разрешённые пути VIS-02b — нет и в «Не входит» не попадают."""
    assert outside_allowed(['README.md']) == ['README.md']
    allowed = [
        'figures/runner.py', 'figures/rc/matplotlibrc', 'figures/style/dark.mplstyle',
        'figures/style/light.mplstyle', 'figures/restyle.py', 'figures/restyle_gif.py', 'figures/build.py',
        'figures/l06/manifest.json', 'figures/l06/b11-weekly-light.svg', 'figures/l06/b11-weekly-dark.svg',
        'figures/l06/b11-weekly-light.png', 'figures/l06/interact/x__ref-light.svg',
        'figures/l06/run-outputs.json', 'figures/p1/manifest.json',
        'tests/test_VIS01.py', 'tests/test_ENV46.py', 'tests/test_VIS02b.py', 'tests/README.md',
        'tests/test_ENV01.py', 'specs/VIS-02b.md', 'reports/coder-VIS-02b.md',
        'reports/cycles/VIS-02b-round-1.json',
    ]
    assert outside_allowed(allowed) == []
    assert in_forbidden(allowed) == []
    banned = [
        '1. Дизайн и анализ экспериментов/06. X/lecture.ipynb', 'figures/palette.py', 'figures/fix_dark_svg.py',
        'figures/fonts/Inter-Regular.ttf', 'figures/rc/other', 'figures/heavy.json', 'figures/interact.json',
        'figures/timeouts.json', 'tests/exec_helpers.py', 'figures/l06/numbers.md', 'env/css/app.css',
        'design/tokens.json', 'site/build_site.py', 'docs/decisions/0047-visual-language.md',
        'tests/test_ENV28.py', 'tests/test_V8.py', 'tests/test_ENV34e_b.py', 'tests/test_ENV56b.py',
        'IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md',
    ]
    assert [p for p in banned if not any(re.search(rx, p) for rx in FORBIDDEN_RX)] == []


def _synthetic_repo(tmp_path, commits):
    """Синтетическая история: commits — [(сообщение, [пути])]; каждый коммит пишет в путь строку-сообщение.
    Возвращает (каталог, [sha коммитов]). Без git — skip с причиной."""
    repo = tmp_path / 'repo'
    repo.mkdir(parents=True)
    if _git('init', '-q', cwd=repo) is None:
        pytest.skip('в окружении нет git: синтетическая история для детектора невозможна')
    shas = []
    for msg, rels in commits:
        for rel in rels:
            p = repo / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(msg + '\n', encoding='utf-8')
        ok = _git('add', '-A', cwd=repo) is not None
        ok = ok and _git('-c', 'user.name=vis02b', '-c', 'user.email=vis02b@example.com',
                         'commit', '-q', '-m', msg, cwd=repo) is not None
        head = _git('rev-parse', 'HEAD', cwd=repo) if ok else None
        sha = head.decode('ascii').strip() if head else None
        assert sha and sha not in shas, f'синтетический коммит «{msg}» не создан'
        shas.append(sha)
    return repo, shas


def test_inv_vis44_boundary_detector_synthetic_history(tmp_path):
    """VIS-44, детектор на синтетической истории (base → спека=START → VIS-02b → позже): путь, изменённый ПОСЛЕ
    закрывающего коммита, в дифф задачи не попадает; запрещённый путь внутри задачи ловится in_forbidden; путь вне
    списка — outside_allowed; закрывающий коммит замораживает конец."""
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / 'later', [
        ('base', ['README.md']), ('spec', ['specs/VIS-02b.md']),
        ('task', ['figures/runner.py', 'figures/l06/manifest.json']),
        ('later', ['figures/palette.py'])])
    paths = _paths(start, task, cwd=repo)
    assert paths == ['figures/l06/manifest.json', 'figures/runner.py'], paths
    assert outside_allowed(paths) == [] and in_forbidden(paths) == []
    assert 'figures/palette.py' in _paths(start, 'HEAD', cwd=repo)   # дефект с HEAD воспроизведён
    assert in_forbidden(_paths(start, 'HEAD', cwd=repo)) == ['figures/palette.py']
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / 'mutant', [
        ('base', ['README.md']), ('spec', ['specs/VIS-02b.md']),
        ('task', ['figures/l06/manifest.json', 'figures/palette.py']), ('later', ['tests/test_B05.py'])])
    mutant = _paths(start, task, cwd=repo)
    assert in_forbidden(mutant) == ['figures/palette.py']
    assert outside_allowed(['README.md']) == ['README.md']


def test_inv_vis44_boundary_closing_commit_freezes_end(tmp_path):
    """VIS-44, детектор заморозки: закрывающий коммит — первый, добавивший `tests/test_VIS02b.py`; правки ПОСЛЕ
    него (в т.ч. запрещённые пути) в дифф задачи не входят; мутант внутри диапазона ловится."""
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / 'frozen', [
        ('base', ['README.md']), ('spec', ['specs/VIS-02b.md']),
        ('task', ['tests/test_VIS02b.py', 'figures/runner.py']),
        ('later', ['tests/test_VIS02b.py', 'figures/palette.py'])])
    assert _closing_commit(cwd=repo, base=base) == task
    paths = _task_paths(cwd=repo, base=base, start=start)
    assert paths == ['figures/runner.py', 'tests/test_VIS02b.py'], paths
    assert outside_allowed(paths) == [] and in_forbidden(paths) == []
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / 'mutant', [
        ('base', ['README.md']), ('spec', ['specs/VIS-02b.md']),
        ('task', ['tests/test_VIS02b.py', 'figures/palette.py']),
        ('later', ['tests/test_B05.py'])])
    assert _closing_commit(cwd=repo, base=base) == task
    paths = _task_paths(cwd=repo, base=base, start=start)
    assert in_forbidden(paths) == ['figures/palette.py']


def test_inv_vis44_boundary_inherited_spec_commit_accounted(tmp_path):
    """VIS-44, детектор учёта унаследованных путей (урок VIS-01): пути BASE..START (коммит спеки, в т.ч. учётные
    файлы формана из «Не входит») в дифф задачи не входят; полный дифф base..task = inherited ∪ task; мутант —
    тот же запрещённый путь, изменённый внутри задачи (после START), — ловится."""
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / 'inherited', [
        ('base', ['README.md']), ('spec', ['IMPROVEMENT-BACKLOG.md', 'specs/VIS-02b.md']),
        ('task', ['figures/runner.py']), ('later', ['figures/palette.py'])])
    inherited = _paths(base, start, cwd=repo)
    assert inherited == ['IMPROVEMENT-BACKLOG.md', 'specs/VIS-02b.md'], inherited
    task_paths = _paths(start, task, cwd=repo)
    assert task_paths == ['figures/runner.py'], task_paths
    full = _paths(base, task, cwd=repo)
    assert set(full) == set(inherited) | set(task_paths)
    assert [p for p in full if p not in set(inherited)] == ['figures/runner.py']
    assert in_forbidden(inherited) == ['IMPROVEMENT-BACKLOG.md']   # для кодера — «Не входит», но это путь спеки
    assert outside_allowed(task_paths) == [] and in_forbidden(task_paths) == []
    mutant = _paths(start, 'HEAD', cwd=repo)
    assert in_forbidden(mutant) == ['figures/palette.py']
    assert 'figures/palette.py' not in full


# ---------------------------------------------------------------- VIS-45: TALL_ASPECT 1,65 и предел 62vh (круг 2)

# Утверждённое значение порога — решение заказчика 2026-12-18 (ADR 0047 ревизия 8, D3; specs/VIS-02b.md,
# «Круг 2»): TALL_ASPECT поднят 1,6 → 1,65, чтобы пример заказчика l01:Gf7CoFW24qyR-1 (1,634 по tight-bbox)
# снова был «квадратным». Тест сверяет с этим значением число, ПРОЧИТАННОЕ из render.js (парсинг, как
# `_threshold()` ENV-45): именно прочитанное число классифицирует фигуры, поэтому мутант 1.6 в render.js ловится.
VIS45_TALL_ASPECT = 1.65
VIS45_TALL_ASPECT_RX = re.compile(r"^const TALL_ASPECT = ([\d.]+);", re.M)
VIS45_CLASSIFY_RX = re.compile(r"aspect < TALL_ASPECT \? 'tall' : 'wide'")


def _env45_module():
    """Модуль tests/test_ENV45.py: его `_tall_problems` — виртуальный каскад CSS ENV-45/ENV-27."""
    import test_ENV45
    return test_ENV45


def vis45_problems(js, css):
    """Нарушения VIS-45: в render.js ровно одна `const TALL_ASPECT = <число>;`, число = 1.65 (решение заказчика
    2026-12-18, ADR 0047 рев. 8) и ровно с двумя знаками после точки; классификация
    `aspect < TALL_ASPECT ? 'tall' : 'wide'` на месте; CSS-предел 62vh для tall не изменился (`_tall_problems`
    ENV-45: height/max-height 62vh, ширина auto, container-type; без tall — как ENV-27)."""
    problems = []
    hits = VIS45_TALL_ASPECT_RX.findall(js)
    if len(hits) != 1:
        problems.append(f'в render.js должна быть ровно одна `const TALL_ASPECT = <число>;`: найдено {len(hits)}')
    else:
        raw = hits[0]
        if not re.fullmatch(r'\d+\.\d{2}', raw):
            problems.append(f'TALL_ASPECT = {raw}: ожидается ровно 2 знака после точки')
        if float(raw) != VIS45_TALL_ASPECT:
            problems.append(
                f'TALL_ASPECT = {raw} ≠ {VIS45_TALL_ASPECT} — решение заказчика 2026-12-18 '
                f'(ADR 0047 ревизия 8, specs/VIS-02b.md «Круг 2»): порог поднят 1,6 → 1,65')
    if not VIS45_CLASSIFY_RX.search(js):
        problems.append("нет классификации `aspect < TALL_ASPECT ? 'tall' : 'wide'`")
    problems += [f'CSS ENV-45: {p}' for p in _env45_module()._tall_problems(css)]
    return problems


def test_inv_vis45_tall_aspect_is_1_65_and_css_cap_62vh_unchanged():
    """VIS-45 (структурный): `TALL_ASPECT` в `env/js/render.js` = 1.65 (ровно 2 знака после точки; решение
    заказчика 2026-12-18, ADR 0047 рев. 8), классификация `aspect < TALL_ASPECT ? 'tall' : 'wide'` на месте,
    CSS-предел 62vh для tall не изменился (каскад ENV-45). Значение читается из render.js, не из литерала."""
    js = RENDER.read_text(encoding='utf-8')
    css = APP_CSS.read_text(encoding='utf-8')
    problems = vis45_problems(js, css)
    assert problems == [], problems
    m = VIS45_TALL_ASPECT_RX.search(js)
    assert m, 'в render.js нет const TALL_ASPECT'
    value = float(m.group(1))
    assert value == VIS45_TALL_ASPECT, (value, 'решение заказчика 2026-12-18: TALL_ASPECT = 1,65')
    assert m.group(1) == f'{VIS45_TALL_ASPECT:.2f}', m.group(1)   # ровно 2 знака после точки


def test_inv_vis45_detector_threshold_and_css_cap_mutations_are_caught():
    """VIS-45, детектор: порог 1.6 / 1.66 / 1.650 (≠ 1.65 или не 2 знака) в render.js, снятая классификация
    `aspect < TALL_ASPECT ? 'tall' : 'wide'` и CSS-предел 62vh снят/изменён → нарушение; текущие render.js и
    app.css — норма (отрицательный контроль)."""
    js = RENDER.read_text(encoding='utf-8')
    css = APP_CSS.read_text(encoding='utf-8')
    assert vis45_problems(js, css) == []
    m = VIS45_TALL_ASPECT_RX.search(js)
    assert m, 'в render.js нет const TALL_ASPECT'
    for raw in ('1.6', '1.66', '1.650'):
        mutated = js[:m.start(1)] + raw + js[m.end(1):]
        assert mutated != js, raw
        problems = vis45_problems(mutated, css)
        assert problems, f'мутант TALL_ASPECT = {raw} не пойман'
        assert any('TALL_ASPECT' in p for p in problems), (raw, problems)
        if raw in ('1.6', '1.66'):
            assert any('решение заказчика 2026-12-18' in p and '1.65' in p for p in problems), (raw, problems)
        else:
            assert any('2 знака после точки' in p for p in problems), (raw, problems)
    condition = "aspect < TALL_ASPECT ? 'tall' : 'wide'"
    assert condition in js
    no_cond = js.replace(condition, "aspect < 1.6 ? 'tall' : 'wide'")
    assert no_cond != js
    assert any('классификации' in p for p in vis45_problems(no_cond, css)), vis45_problems(no_cond, css)
    assert '62vh' in css
    widened = css.replace('62vh', '80vh')
    assert widened != css
    assert vis45_problems(js, widened), 'изменённый предел 62vh → 80vh не пойман'
    env45 = _env45_module()
    stripped = env45._without_env45(css)
    assert stripped != css
    assert vis45_problems(js, stripped), 'снятый CSS-блок ENV-45 не пойман'
