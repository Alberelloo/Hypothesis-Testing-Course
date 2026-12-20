"""figures/runner.py — исполняет ноутбук занятия в закреплённом окружении и сохраняет SVG-фигуры.

Работает **внутри** Docker-образа `course-tests` (Python 3.12, пины tests/requirements-tests.txt).
Запускается оркестратором `figures/build.py`; сам по себе тоже годен для ручного прогона.

Контракт (ADR 0036):
- ноутбук исполняется в **копии** папки занятия во временном каталоге: в репозиторий при исполнении
  ничего не пишется, сеть не используется, `MPLCONFIGDIR` — закреплённый `figures/rc/matplotlibrc`;
- цикл исполнения — только `tests/exec_helpers.execute_notebook` (вторая реализация запрещена);
- фигуры захватываются перехватом inline-бэкенда: светлая версия снимается до отрисовки PNG ячейки
  (выходной PNG не меняется), тёмная — из той же фигуры через `figures/restyle.restyle_dark`;
  фигура, показанная без `plt.show()` (по хуку `post_execute` inline-бэкенда `flush_figures`),
  снимается после показа хуком `post_run_cell` — без повторного `show` (иначе в ячейке была бы
  вторая картинка) и без «протекания» фигуры в следующий `plt.show` чужой ячейки;
- результат: `<cell>-light.svg`, `<cell>-dark.svg` и `manifest.json` (sha256 ноутбука/пинов/инструмента,
  id образа, список фигур с sha256 обоих файлов). Ячейки из `figures/heavy.json` (ADR 0036 D4)
  сохраняются как PNG-карточка: `<cell>-light.png`/`-dark.png` (растеризация той же фигуры через
  `savefig(dpi=100)`), SVG-пара не создаётся; в манифесте такой фигуры — `"format": "png"`.

Маппинг фигур к ячейкам — по **фактическим выводам** ячейки, а не по позиции (ENV-09b):
1. каждая захваченная фигура помечается индексом ячейки, в которой сработал `plt.show()`
   (`figures/…/captures.json`, пишет сам кернел);
2. фигура привязывается к ячейке только если у той в `outputs` есть `image/png`/`image/svg+xml`;
   захват из `interact`-ячейки без изображения (виджет) — «фантом», не сдвигает маппинг и в манифест
   не попадает;
3. несколько фигур в одной ячейке именуются `<cell>-1.svg`, `<cell>-2.svg` (порядок — порядок захвата);
   одна фигура — `<cell>-light.svg` (без суффикса, как в пилоте л06);
4. лимит ячейки — конфигурируемый: `--cell-timeout` (не-интерактивные, по умолчанию 300 с),
   `--interact-timeout` (ячейки с `interact(`, по умолчанию 30 с, ADR 0036; отступление от ADR 0027).
   Индивидуальный лимит ячейки — запись `by_cell` конфига `figures/timeouts.json` (ENV-18, ADR 0036 D9):
   действует в любом запуске (руками — тоже), перекрывает оба флага для названной ячейки
   (устойчивый `id`, лимит 300…3600 с, обоснование `reason`, задача `task`); ячейки без записи —
   как раньше. Запись, чьей ячейки нет в ноутбуке, — отказ до старта ядра. Сам конфиг читает и `build.py`
   (та же проверка до запуска Docker), файл входит в `tool_sha256`.

Семинары П1…П7 (ENV-09e): ноутбук занятия — `practice.ipynb`, если нет `lecture.ipynb`; слаг `p1`…`p7`.
Занятие с `kagglehub.dataset_download(` исполняется только офлайн: kagglehub 1.0.3 резолвит версию
через сеть, поэтому `dataset_download` подменяется на каталог версии кеша `KAGGLEHUB_CACHE`
(`sitecustomize` во временном каталоге прогона — приём `tests/test_Q24.py`; ноутбук и репозиторий
не меняются). Без кеша — отказ. Контейнер запускается без сети (`--network none` в `build.py`).

Предрасчитанная интерактивность (ENV-21a, specs/ENV-21.md B–D) — кадры `interact` того же прогона:
- `INTERACT_TEMPLATE` дописывается в конец setup-ячейки (сам `SETUP_TEMPLATE` не меняется — его же
  исполняет `tests/test_ENV09.py::_run_with_capture`): `ipywidgets.interact`/`interact_manual` заменяются
  обёрткой, которая вызывает оригинал (виджет, вывод ячейки и ожидание ADR 0027 не меняются) и регистрирует
  вызов — параметры (`kwargs_widgets`: имя → виджет после разбора аббревиатур), `t_first`, состояния ГСЧ
  до/после первого вызова, захваты-«фантомы» живого вызова (эталон `__ref`);
- кадры снимает служебная ячейка `_figures_frames_<i>` сразу после code-ячейки с кандидатом по AST
  (`interact`/`interact_manual`/`interactive`): функция вызывается напрямую с заменой оси на значения сетки,
  ГСЧ восстанавливается на S0 перед каждым кадром и на S1 после (S0/S1 — глобальные `random`/`np.random` и все
  объекты `np.random.Generator`/`RandomState` в пространстве имён ноутбука, ENV-50); `plt.show()` в кадровом
  вызове не показывает;
  вывод служебной ячейки пуст, в `run-outputs.json` она не попадает (префикс `_figures_`). Служебные ячейки
  вставляются только в копию ноутбука для прогона — `.ipynb` в репозитории не меняется;
- результат: `figures/<slug>/interact/<cell>__<ось>__<k>-light.svg` (+ `-dark`), `…__ref-light.svg`, ключ
  `interact` манифеста (`ok` | `static` с причиной закрытого множества); конфиг — `figures/interact.json`.

Кадры FigureWidget (ENV-22, ADR 0040): функция вызова может вернуть `plotly…FigureWidget` (виджет anywidget;
показывается `widget-view+json`, а не plotly-mime — без правки такой вызов был бы `static/unsupported_output`).
В кадровом вызове такой виджет не показывается: кадр — JSON той же фигуры (`to_json()`, сериализация как у
plotly-mime у `go.Figure`; numpy-массивы — списками), файл `…__<k>.plotly.json`, `kind` кадра — `plotly`,
в двух темах рендерит «Лекторий». Прочие типы результата (matplotlib-фигуры, текст, HTML, `go.Figure`) идут
прежними путями. Эталон живого вызова — JSON FigureWidget, который показал `interact` (`…__ref.plotly.json`);
кадр по умолчанию не пересчитывается, а пишется из эталона (`default_from_ref: true`; `default_matches_ref`:
байты кадра == эталону) — ровно то, что показал живой вызов.

Состояние ГСЧ вокруг съёмки кадров (ENV-50, инвариант ENV-151: выводы ячеек не зависят от того, снимались ли
кадры). Помимо глобальных `random`/`np.random`, в S0/S1 входят все объекты-генераторы в пространстве имён
ноутбука (`np.random.Generator` — как `rng = np.random.default_rng(SEED)` в первой code-ячейке занятия, и
`np.random.RandomState`), на верхнем уровне и вложенные в список/кортеж/словарь/множество на один уровень:
`bit_generator.state` / `get_state()` снимается, перед каждым кадром возвращается S0, после кадров — S1.
До ENV-50 объекты не восстанавливались: кадры расходовали общий `rng` занятия, и ячейки после интерактива
получали другие числа (л10: `code-sweep-plot`, `code-heatmap`; reports/coder-ENV-48.md §6).
"""
import argparse
import ast
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # /work внутри контейнера
COURSE = "1. Дизайн и анализ экспериментов"

# Растеризация тяжёлых ячеек (ADR 0036 D4): PNG-карточка в том же прогоне, тот же dpi,
# что и у инлайн-вывода image/png ячейки (значение по умолчанию matplotlibrc).
PNG_DPI = 100

# Захват фигур внутри ядра (исполняется как первая code-ячейка копии ноутбука).
SETUP_TEMPLATE = r'''
import sys as _sys
_sys.path.insert(0, r"__FIGURES_DIR__")
import glob as _glob
import re as _re
import matplotlib
import matplotlib.pyplot as plt
from matplotlib import font_manager as _font_manager
from matplotlib.text import Text as _Text21
from matplotlib_inline.backend_inline import InlineBackend
import restyle

# VIS-02b (ADR 0047 D2/D3): шрифт A в фигурах — Inter + JetBrains Mono из figures/fonts/*.ttf.
# Регистрация через addfont, затем font.family = Inter; fallback для глифов, которых нет в Inter.
for _font_path in sorted(_glob.glob(r"__FIGURES_DIR__/fonts/*.ttf")):
    _font_manager.fontManager.addfont(_font_path)

plt.rcParams['font.family'] = 'Inter'
plt.rcParams['font.sans-serif'] = ['Inter', 'DejaVu Sans']
plt.rcParams['font.monospace'] = ['JetBrains Mono', 'DejaVu Sans Mono']
# mathtext: тот же Inter (svg.fonttype: none пишет font-family и у математических подписей).
plt.rcParams['mathtext.fontset'] = 'custom'
plt.rcParams['mathtext.rm'] = 'Inter'
plt.rcParams['mathtext.it'] = 'Inter'
plt.rcParams['mathtext.bf'] = 'Inter:bold'
plt.rcParams['mathtext.sf'] = 'Inter'
plt.rcParams['mathtext.tt'] = 'JetBrains Mono'
plt.rcParams['mathtext.cal'] = 'Inter'
# Без fallback на cmex10/STIX: иначе расширяемые символы пишут font-family: 'cmex10' (VIS-6: font-family — Inter).
plt.rcParams['mathtext.fallback'] = 'None'

# VIS-02b, Т.2 (типоразмеры D3): дефолт для фигур без явного figsize — одиночный (1,8) 9,5 pt;
# правило кегля pt >= 13 * width_pt / 900 (рендер в колонку 900 px даёт >= 13 px).
_DEFAULT_FIGSIZE21 = (9.0, 5.0)
_DEFAULT_FONT_SIZE21 = 9.5
# VIS-16 (ADR 0047 D3, ревизия 11): порог минимального кегля сохранённой светлой SVG (единицы viewBox)
# в дополнение к VIS-6 (max font-size × 900 / viewBox_width >= 13).
_MIN_FONT_PX21 = 13.0
_FONT_SIZE_KEYS21 = ('font.size', 'axes.titlesize', 'axes.labelsize', 'xtick.labelsize',
                     'ytick.labelsize', 'legend.fontsize', 'legend.title_fontsize', 'figure.titlesize')
plt.rcParams['figure.figsize'] = list(_DEFAULT_FIGSIZE21)
for _k in _FONT_SIZE_KEYS21:
    plt.rcParams[_k] = _DEFAULT_FONT_SIZE21


def _apply_font_style21():
    """Возвращает шрифт A после sns.set_theme (seaborn сбрасывает font.family в sans-serif/Arial)."""
    plt.rcParams['font.family'] = 'Inter'
    plt.rcParams['font.sans-serif'] = ['Inter', 'DejaVu Sans']
    plt.rcParams['font.monospace'] = ['JetBrains Mono', 'DejaVu Sans Mono']


def _apply_font_size21(figsize):
    """Кегль по фактической ширине фигуры: pt = 13 * (figsize[0] * 72) / 900 (Т.2, правило D3)."""
    if figsize is None:
        width = float(plt.rcParams['figure.figsize'][0])
        size = max(_DEFAULT_FONT_SIZE21, 13.0 * width * 72.0 / 900.0)
    else:
        size = 13.0 * float(figsize[0]) * 72.0 / 900.0
    for _k in _FONT_SIZE_KEYS21:
        plt.rcParams[_k] = size
    return size


_orig_figure21 = plt.figure


def _figure_font21(*args, **kwargs):
    # Перехват создания фигуры (plt.figure / plt.subplots и всё, что идёт через них): выставляем кегль
    # по figsize[0] ДО создания осей; геометрия (figsize) не меняется.
    _apply_font_style21()
    _apply_font_size21(kwargs.get('figsize'))
    return _orig_figure21(*args, **kwargs)


plt.figure = _figure_font21

matplotlib.rcParams['svg.hashsalt'] = 'env09-pilot'

# Фигуры не закрываются при show(): PNG ячейки остаётся светлым, тёмную SVG снимаем
# из той же фигуры после show (ADR 0036 D2: один прогон, restyle той же фигуры).
InlineBackend.instance().close_figures = False

_capture_dir = r"__CAPTURE_DIR__"
_orig_show = plt.show
_seq = [0]
_captures = []   # список {"source", "fig", "kind"} (kind: "svg"|"png"), в порядке захвата
_cur_source = [None]
_png_copy = [False]  # ENV-47: при True рядом с SVG той же фигуры пишется PNG-пара (живой вызов interact — эталон PNG-кадров)
_heavy_sources = set(__HEAVY_SOURCES__)  # id-источники тяжёлых ячеек занятия (heavy.json)

_ip = get_ipython()


def _on_pre_run(info):
    # Привязываем фигуру к ячейке по её исходнику (raw_cell): счётчик ячеек ненадёжен —
    # interact-ячейка порождает лишний pre_execute (виджет), и маппинг «съезжает».
    _cur_source[0] = info.raw_cell


_ip.events.register('pre_run_cell', _on_pre_run)


def _flush_captures():
    import json as _json
    with open(_capture_dir + "/captures.json", "w", encoding="utf-8") as _f:
        _json.dump(_captures, _f, ensure_ascii=False)


def _svg_font_ratio21(path):
    """Кегль в колонке 900 px по фактическому SVG: max font-size × 900 / viewBox_width (VIS-6)."""
    with open(path, encoding='utf-8') as _f:
        _text = _f.read()
    _m = _re.search(r'viewBox="([^"]+)"', _text)
    if not _m:
        return None
    try:
        _width = float(_m.group(1).replace(',', ' ').split()[2])
    except Exception:
        return None
    _sizes = [float(_x) for _x in _re.findall(r'font-size:\s*([0-9.]+)px', _text)]
    if not _sizes or _width <= 0:
        return None
    return max(_sizes) * 900.0 / _width


def _svg_min_font21(path):
    """VIS-16: min font-size (единицы viewBox) сохранённой светлой фигуры; None — текста нет.

    Те же два regex, что env/build.py::_svg_min_font (источник метрики figure_min_fonts курса)."""
    with open(path, encoding='utf-8') as _f:
        _text = _f.read()
    _sizes = [float(_x) for _x in _re.findall(r'font-size:\s*([0-9.]+)px', _text)]
    _sizes += [float(_x) for _x in _re.findall(r'font-size="([0-9.]+)"', _text)]
    return min(_sizes) if _sizes else None


def _save_light21(fig, lp, is_heavy):
    if is_heavy:
        fig.savefig(lp, format='png', dpi=__PNG_DPI__, bbox_inches='tight')
    else:
        fig.savefig(lp, format='svg', bbox_inches='tight', metadata={"Date": None})
        if _png_copy[0]:   # ENV-47: та же процедура, что у PNG-кадра (dpi, tight) — для сверки с кадром
            fig.savefig(lp[:-4] + '.png', format='png', dpi=__PNG_DPI__, bbox_inches='tight')


def _enforce_min_font21(fig, lp):
    """VIS-6: max ratio ≥ 13 и VIS-16: min font-size ≥ 13,0 (обе темы, т.к. dark — restyle той же
    фигуры; `figure_min_fonts` = min light-SVG).

    VIS-6: max font-size × 900 / viewBox_width ≥ 13; VIS-16: min font-size ≥ 13,0 (единицы viewBox).
    Правило D3 pt ≥ 13 × width_pt / 900 считается от фактического viewBox (bbox_inches='tight' может быть
    шире figsize и/или текст задан явным fontsize в ноутбуке). Если после сохранения нарушено любое из
    условий, все тексты фигуры масштабируются одним множителем (иерархия кеглей сохраняется) и снимок
    пересохраняется; figsize не меняется.
    """
    min_raw = _svg_min_font21(lp)
    ratio = _svg_font_ratio21(lp)
    for _ in range(8):
        if min_raw is None or ratio is None:
            return ratio
        if min_raw >= _MIN_FONT_PX21 and ratio >= _MIN_FONT_PX21:
            return ratio
        factor = max(_MIN_FONT_PX21 / min_raw, _MIN_FONT_PX21 / ratio) * 1.002
        for _t in fig.findobj(_Text21):
            try:
                _size = _t.get_fontsize()
            except Exception:
                continue
            if _size and _size > 0:
                _t.set_fontsize(_size * factor)
        # Пересохраняем только SVG: PNG-копия живого interact-вызова (ENV-47, `_png_copy`) — эталон
        # PNG-кадров, а PNG-кадры не масштабируются (VIS-16); перезапись сделала бы эталон другим.
        fig.savefig(lp, format='svg', bbox_inches='tight', metadata={"Date": None})
        min_raw = _svg_min_font21(lp)
        ratio = _svg_font_ratio21(lp)
    return ratio


def _text_sizes21(fig):
    """Снимок кеглей всех Text фигуры: возвращает PNG-эталону живого вызова исходный кегль (VIS-16)."""
    _out = []
    for _t in fig.findobj(_Text21):
        try:
            _out.append((_t, _t.get_fontsize()))
        except Exception:
            continue
    return _out


def _capture_open(after_light):
    """Снимает все открытые фигуры: light → after_light() → dark; закрывает и регистрирует захват."""
    fignums = sorted(plt.get_fignums())
    shots = []
    is_heavy = (_cur_source[0] in _heavy_sources) or ((_cur_source[0] or '').rstrip() in _heavy_sources)
    fmt = 'png' if is_heavy else 'svg'
    orig_sizes = {}
    for num in fignums:
        fig = plt.figure(num)
        idx = _seq[0]
        _seq[0] += 1
        if is_heavy:
            lp = _capture_dir + "/fig_%03d_light.png" % idx
            _save_light21(fig, lp, True)
        else:
            lp = _capture_dir + "/fig_%03d_light.svg" % idx
            _save_light21(fig, lp, False)
            if _png_copy[0]:
                orig_sizes[idx] = _text_sizes21(fig)   # PNG-эталон — в исходном кегле (VIS-16)
            _enforce_min_font21(fig, lp)
        shots.append((num, idx))
    after_light()
    for num, idx in shots:
        fig = plt.figure(num)
        restyle.restyle_dark(fig)          # та же фигура → тёмная
        if is_heavy:
            dp = _capture_dir + "/fig_%03d_dark.png" % idx
            fig.savefig(dp, format='png', dpi=__PNG_DPI__, bbox_inches='tight', transparent=True)
        else:
            dp = _capture_dir + "/fig_%03d_dark.svg" % idx
            fig.savefig(dp, format='svg', bbox_inches='tight', transparent=True,
                        metadata={"Date": None})
            if _png_copy[0]:
                for _t, _s in orig_sizes.get(idx) or []:
                    try:
                        _t.set_fontsize(_s)   # эталон PNG-кадров не масштабируется (VIS-16)
                    except Exception:
                        pass
                fig.savefig(dp[:-4] + '.png', format='png', dpi=__PNG_DPI__, bbox_inches='tight',
                            transparent=True)
        plt.close(fig)
        _captures.append({"source": _cur_source[0], "fig": idx, "kind": fmt})
    _flush_captures()


def _capture_show(*args, **kwargs):
    # PNG ячейки — светлый (close_figures=False: фигура жива до тёмного снимка)
    _capture_open(lambda: _orig_show(*args, **kwargs))


plt.show = _capture_show


def _on_post_run_cell(_result):
    # Фигура без plt.show(): её показывает flush_figures inline-бэкенда (хук post_execute;
    # IPython срабатывает post_execute раньше post_run_cell), а close_figures=False оставляет
    # открытой — без этого захвата она «протекла» бы в следующий plt.show чужой ячейки. Снимаем
    # той же процедурой, но БЕЗ plt.show: PNG ячейки уже показан, второй display дал бы вторую
    # картинку. Снятые через plt.show фигуры закрыты (plt.close) — двойного захвата нет.
    if plt.get_fignums():
        _capture_open(lambda: None)


_ip.events.register('post_run_cell', _on_post_run_cell)
'''


def _sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 16), b''):
            h.update(chunk)
    return h.hexdigest()


# Подмена kagglehub.dataset_download → каталог версии офлайн-кеша (формат кеша kagglehub:
# <KAGGLEHUB_CACHE>/datasets/<owner>/<dataset>/versions/<N>). Исполняется в ядре через
# sitecustomize временного каталога прогона; другой handle — отказ, не сетевой вызов.
KAGGLE_SRC = r'''
import os
from pathlib import Path as _P
_CACHE = _P(os.environ["KAGGLEHUB_CACHE"]) / "datasets"
try:
    import kagglehub as _kh
except ImportError:
    _kh = None
if _kh is not None:
    def _dataset_download(handle, *a, **k):
        parts = str(handle).split("/")
        if len(parts) < 2:
            raise RuntimeError(f"figures/runner.py: подмена kagglehub только для <owner>/<dataset>, запрошено {handle!r}")
        versions = _CACHE / parts[0] / parts[1] / "versions"
        if len(parts) >= 4 and parts[2] == "versions":
            path = versions / parts[3]
        else:
            nums = sorted(int(p.name) for p in versions.iterdir() if p.name.isdigit()) if versions.is_dir() else []
            if not nums:
                raise RuntimeError(f"figures/runner.py: в кеше kagglehub нет версий {handle!r}: {versions}")
            path = versions / str(nums[-1])
        if not path.is_dir():
            raise RuntimeError(f"figures/runner.py: в кеше kagglehub нет версии для {handle!r}: {path}")
        return str(path)
    _kh.dataset_download = _dataset_download
'''

# Предрасчитанная интерактивность (ENV-21a, specs/ENV-21.md B–D). Дописывается в конец setup-ячейки;
# все имена с суффиксом 21, чтобы не пересечься с именами ноутбука.
INTERACT_TEMPLATE = r'''

# ---- ENV-21a: предрасчитанная интерактивность — кадры того же прогона (specs/ENV-21.md B–D) ----
import json as _json21
import os as _os21
import time as _time21
import random as _random21
import traceback as _tb21
import numpy as _np21
import ipywidgets as _iw21
from IPython.display import display as _display21
from IPython.utils.capture import capture_output as _capture21

_cfg21 = _json21.loads(__INTERACT_CFG__)
_lesson21 = "__LESSON_SLUG__"
_cand21 = _json21.loads(__CAND_CELLS__)
_heavy21 = set(__HEAVY_CELLS__)
_FRAME_SRC21 = '\x00figures-frame'     # источник захватов кадров: в маппинг фигур не попадает
_PNG_SRC21 = '\x00figures-frame-png'   # кадр PNG-парой (dpi 100, ADR 0036 D4) — тот же _capture_open
_heavy_sources.add(_PNG_SRC21)
_supported21 = ('FloatSlider', 'IntSlider', 'FloatLogSlider', 'SelectionSlider', 'Dropdown', 'Checkbox')
_PLOTLY21 = 'application/vnd.plotly.v1+json'
_WIDGET21 = 'application/vnd.jupyter.widget-view+json'
_shoot21 = [False]   # идёт кадровый вызов: plt.show() не показывает
_png21 = [False]     # кадры снимаются PNG-парой
_reg21 = []          # перехваченные вызовы в порядке исполнения
_res21 = []          # результаты служебных ячеек (→ frames.json)
_err21 = []          # ошибки регистрации вызова: виджет не пострадал, в отчёт попадает текст


def _safe21(fn):
    try:
        fn()
    except Exception:
        _err21.append(_tb21.format_exc()[-2000:])


def _gens21():
    """ENV-50: объекты-генераторы в пространстве имён ноутбука (та же таблица глобалей, что у его code-ячеек):
    `np.random.Generator` и `np.random.RandomState` на верхнем уровне и вложенные в список/кортеж/словарь/
    множество на один уровень → [(holder, key, obj, is_gen, state)]. holder/key — где лежит объект (связь имени
    возвращается после кадров, если кадровый вызов её переприсвоил); state — срез состояния: numpy отдаёт
    независимую копию (`bit_generator.state` — новый словарь, `get_state()` — новый кортеж с копией ключа)."""
    ns = globals()
    out, seen = [], set()

    def _add(holder, key, v):
        if id(v) in seen:
            return
        if isinstance(v, _np21.random.Generator):
            out.append((holder, key, v, True, v.bit_generator.state))
        elif isinstance(v, _np21.random.RandomState):
            out.append((holder, key, v, False, v.get_state()))
        else:
            return
        seen.add(id(v))

    for k, v in list(ns.items()):
        _add(ns, k, v)
        if isinstance(v, (list, tuple, dict, set, frozenset)):
            for kk, vv in (v.items() if isinstance(v, dict) else enumerate(v)):
                _add(v, kk, vv)
    return out


def _rng21():
    """Состояние ГСЧ: глобальные `random`, `np.random` и (ENV-50) все объекты-генераторы в пространстве имён."""
    return (_random21.getstate(), _np21.random.get_state(), _gens21())


def _rng_restore21(st):
    _random21.setstate(st[0])
    _np21.random.set_state(st[1])
    _gens_restore21(st[2])


def _gens_restore21(items):
    """ENV-50: вернуть объектам-генераторам срезанное состояние; имя, переприсвоенное в кадровом вызове
    (`global rng; rng = …`), — прежнему объекту. Кортеж/множество неизменяемы — только состояние.
    Не восстановилось — в `_err21` (попадает в `register_errors` отчёта), тихо проглотить нельзя."""
    for holder, key, obj, is_gen, state in items:
        try:
            if is_gen:
                obj.bit_generator.state = state
            else:
                obj.set_state(state)
        except Exception:
            _err21.append(_tb21.format_exc()[-2000:])
            continue
        if isinstance(holder, (dict, list)):
            try:
                if holder[key] is not obj:
                    holder[key] = obj
            except Exception:
                pass


def _txt21(v):
    return ''.join(v) if isinstance(v, (list, tuple)) else ('' if v is None else str(v))


def _plain21(v):
    """Скаляр для JSON (numpy → Python); не сериализуется — repr."""
    if isinstance(v, _np21.generic):
        v = v.item()
    try:
        _json21.dumps(v)
    except (TypeError, ValueError):
        return repr(v)
    return v


def _value21(wg):
    try:
        return _plain21(wg.get_interact_value())
    except Exception:
        return _plain21(getattr(wg, 'value', None))


def _outs21(items):
    """Выводы → простые dict без данных изображений. Выходы Output-виджета — dict; IPython ≥ 9 в
    `capture_output.outputs` отдаёт объекты RichOutput (data, metadata) — читаются атрибутами."""
    res = []
    for o in items or []:
        try:
            d = dict(o)
        except (TypeError, ValueError):
            d = None
        if d is None:
            try:
                d = {'output_type': getattr(o, 'output_type', None) or 'display_data',
                     'data': o.data, 'metadata': o.metadata}
            except Exception:
                continue
        data = d.get('data')
        if hasattr(data, 'keys'):
            d['data'] = dict((k, v if k == _PLOTLY21 else _txt21(v)) for k, v in data.items()
                             if not k.startswith('image/'))
        res.append(d)
    return res


def _cap_text21(cap, nm):
    """Текст потока `nm` из контекста capture: IPython 9 — атрибут-строка после выхода, IPython 8 — io_<nm>."""
    for attr in (nm, 'io_' + nm, '_' + nm):
        v = getattr(cap, attr, None)
        if isinstance(v, str):
            return v
        if hasattr(v, 'getvalue'):
            return v.getvalue()
    return ''


def _streams21(outs):
    """Только печать вызова: stream (stdout+stderr по порядку), без text/plain-представлений объектов
    (у вызова с фигурой text/plain — это `<Figure size …>` показанного объекта, а не текст)."""
    return ''.join(_txt21(o.get('text')) for o in outs if o.get('output_type') == 'stream') or None


def _text21(outs):
    """Текст вызова: печать (stream); иначе text/plain первого текстового результата."""
    s = _streams21(outs)
    if s:
        return s
    for o in outs:
        if o.get('output_type') not in ('display_data', 'execute_result'):
            continue
        data = o.get('data') or {}
        if any(k.startswith('image/') or k in ('text/html', _PLOTLY21, _WIDGET21) for k in data):
            continue
        if 'text/plain' in data:
            return _txt21(data['text/plain'])
    return None


def _outputs_of21(w):
    """Выводы Output-виджета живого вызова (список dict)."""
    try:
        return list(w.out.outputs)
    except Exception:
        return []


def _add21(res, s0, s1, t_first, lo, lineno, where, manual, decorator):
    w = res if isinstance(res, _iw21.interactive) else getattr(res, 'widget', None)
    if w is None:
        return
    src = _cur_source[0]
    try:   # ENV-22: эталон живого вызова — JSON FigureWidget, который показал interact (без пересчёта)
        ref_fw = _fw_json21(getattr(w, 'result', None))
    except Exception:
        ref_fw = None
    _reg21.append({
        'source': src, 'call': sum(1 for r in _reg21 if r['source'] == src) + 1, 'f': w.f,
        'params': [(getattr(wg, '_kwarg', None), wg) for wg in getattr(w, 'kwargs_widgets', [])],
        'manual': bool(manual or getattr(w, 'manual', False)), 'decorator': bool(decorator),
        't_first': t_first, 's0': s0, 's1': s1, 'lo': lo, 'end': lo, 'ref_fw': ref_fw,
        'out': _outs21(_outputs_of21(w)), 'w': w, 'lineno': lineno, 'where': where, 'done': False})


def _live_png21(lo):
    """ENV-47: PNG-копия живого вызова гаснет после вызова, если он сам показал фигуру (plt.show внутри f).
    Фигура, которую покажет flush в конце ячейки (без plt.show), снимается с копией — флаг гаснет
    в служебной ячейке кадров (`_shoot21_call`)."""
    if len(_captures) > lo:
        _png_copy[0] = False


class _Interact21(object):
    """Обёртка ipywidgets.interact / interact_manual (ENV-21 B.1): вызывает оригинал — виджет живёт как в
    ноутбуке, вывод и ожидание ADR 0027 те же, — и регистрирует вызов: параметры (kwargs_widgets после
    разбора аббревиатур), t_first, состояния ГСЧ S0/S1, захваты живого вызова (эталон __ref)."""

    def __init__(self, orig):
        self._orig = orig

    def options(self, **kwds):
        return _Interact21(self._orig.options(**kwds))

    def __call__(self, *args, **kwargs):
        f = args[0] if args else None
        try:
            fr = _sys._getframe(1)
            lineno, where = fr.f_lineno, fr.f_code.co_name
        except Exception:
            lineno, where = None, None
        lo = len(_captures)
        s0 = _rng21()
        t0 = _time21.perf_counter()
        _png_copy[0] = True   # ENV-47: фигуры живого вызова — SVG + PNG-копия (эталон, если кадры уйдут в PNG)
        try:
            res = self._orig(*args, **kwargs)
        finally:
            _live_png21(lo)
        t_first = _time21.perf_counter() - t0
        s1 = _rng21()
        if f is None:
            # @interact(параметр=…): оригинал вернул фабрику, виджет появится при вызове с функцией
            def _decorated(fn):
                lo = len(_captures)
                _png_copy[0] = True
                try:
                    out = res(fn)
                finally:
                    _live_png21(lo)
                _safe21(lambda: _add21(out, _rng21(), None, None, lo, lineno, where, False, True))
                return out
            return _decorated
        _safe21(lambda: _add21(res, s0, s1, t_first, lo, lineno, where,
                              self._orig.opts.get('manual', False), False))
        return res


_iw21.interact = _Interact21(_iw21.interact)
_iw21.interact_manual = _Interact21(_iw21.interact_manual)

_show_cell21 = plt.show  # _capture_show из SETUP_TEMPLATE: светлая SVG → show → тёмная


def _show21(*args, **kwargs):
    if _shoot21[0]:
        _capture_open(lambda: None)  # кадр: без show — вывод служебной ячейки пуст
        return
    _show_cell21(*args, **kwargs)


plt.show = _show21


def _dedupe21(vals):
    return [v for i, v in enumerate(vals) if not any(v == u for u in vals[:i])]


def _options21(wg):
    """Варианты Dropdown/SelectionSlider → [(label, value)] (ipywidgets нормирует к парам)."""
    out = []
    for o in wg.options:
        if isinstance(o, (tuple, list)) and len(o) == 2:
            out.append((str(o[0]), _plain21(o[1])))
        else:
            out.append((str(o), _plain21(o)))
    return out


def _ends21(lo, hi, step, n, cast):
    """ENV-47c: n точек непрерывной оси — концы диапазона точные (`grid[0] == min`, `grid[-1] == max`),
    между ними n−2 равномерных точек со снапом к step; дубликаты убираются. Значения — `cast` (int для
    IntSlider, иначе float с округлением до 12 знаков)."""
    if n <= 1:
        return [cast(lo)]
    if n == 2:
        return sorted(_dedupe21([cast(lo), cast(hi)]))
    mid = []
    for v in _np21.linspace(lo, hi, n)[1:-1]:
        v = float(v)
        if step:
            v = min(hi, max(lo, lo + round((v - lo) / step) * step))
        mid.append(int(round(v)) if cast is int else float(round(v, 12)))
    return sorted(_dedupe21([cast(lo)] + mid + [cast(hi)]))


def _grid21(wg, n):
    """Сетка оси (ENV-21 C, ENV-47c): (grid, truncated), grid — [{index, value, label}]; None — тип не
    поддерживается. Непрерывная ось: концы диапазона точные (`min`/`max` — ползунок доходит до краёв),
    между ними n−2 равномерных точек со снапом к step; если весь диапазон сводится к ≤ n значениям шага —
    все эти значения (сетка короче n). `FloatLog` — n точек, равномерных по показателю log10. Дубликаты
    убираются; значение по умолчанию всегда в сетке — заменяет ближайшую внутреннюю точку (концы не
    трогаются). Dropdown/SelectionSlider: все варианты (≤ n), иначе value + первые n−1 прочих в порядке
    источника. Checkbox: [False, True]."""
    t = type(wg).__name__
    if t not in _supported21:
        return None
    val = _value21(wg)
    labels, truncated = {}, False
    if t == 'Checkbox':
        vals, val = [False, True], bool(val)
    elif t in ('Dropdown', 'SelectionSlider'):
        pairs = _options21(wg)
        labels = dict((repr(v), lab) for lab, v in pairs)
        vals = [v for _lab, v in pairs]
        if not any(v == val for v in vals):
            vals.insert(0, val)
        if len(vals) > n:
            vals, truncated = [val] + [v for v in vals if v != val][:n - 1], True
    else:
        lo, hi, step = _plain21(wg.min), _plain21(wg.max), _plain21(wg.step)
        if t == 'FloatLogSlider':
            vals = [float('%.6g' % v) for v in _np21.logspace(_np21.log10(lo), _np21.log10(hi), n)]
        elif t == 'IntSlider':
            count = int((hi - lo) // step) + 1 if step else 1
            vals = ([int(lo + k * step) for k in range(count)] if count <= n
                    else _ends21(lo, hi, step, n, int))
        else:
            n_steps = int(round((hi - lo) / step)) if step else 0
            vals = ([float(round(lo + k * step, 12)) for k in range(n_steps + 1)]
                    if step and n_steps + 1 <= n
                    else _ends21(lo, hi, step, n, float))
        if not any(v == val for v in vals):   # ENV-47c: умолчание обязано быть в сетке
            # Ближайшая внутренняя точка уступает место умолчанию; концы диапазона не трогаются.
            cand = range(1, len(vals) - 1) if len(vals) > 2 else range(len(vals))
            pos = min(cand, key=lambda i: abs(vals[i] - val))
            vals = sorted(_dedupe21([val if i == pos else v for i, v in enumerate(vals)]))
    grid = [{'index': i, 'value': v, 'label': labels.get(repr(v), str(v))} for i, v in enumerate(vals)]
    return grid, truncated


def _fw_json21(ret):
    """ENV-22: результат вызова — plotly FigureWidget (виджет ipywidgets/anywidget с `to_plotly_json`) →
    JSON фигуры (`to_json()`: та же сериализация, что plotly-mime у go.Figure, numpy — списками); иначе None."""
    if isinstance(ret, _iw21.Widget) and callable(getattr(ret, 'to_plotly_json', None)):
        try:
            return ret.to_json()
        except Exception:
            return None
    return None


def _kind21(caps, outs):
    if caps:
        return 'png' if _captures[caps[0]].get('kind') == 'png' else 'svg'
    mimes = set()
    for o in outs:
        if o.get('output_type') in ('display_data', 'execute_result'):
            mimes |= set((o.get('data') or {}).keys())
    if _PLOTLY21 in mimes:
        return 'plotly'
    if 'text/html' in mimes:
        return 'html'
    if any(m.startswith('image/') or m == _WIDGET21 for m in mimes):
        return 'unsupported'
    return 'text' if _text21(outs) else 'none'


def _write21(name, text):
    d = _os21.path.join(_capture_dir, 'frames')
    _os21.makedirs(d, exist_ok=True)
    with open(_os21.path.join(d, name), 'w', encoding='utf-8') as fh:
        fh.write(text)
    return _os21.path.getsize(_os21.path.join(d, name))


def _frame21(g, stem, default, caps, outs):
    kind = _kind21(caps, outs)
    fr = {'index': g['index'], 'value': g['value'], 'default': g['index'] == default, 'kind': kind,
          'caps': caps, 'text': None, 'txt': None, 'html': None, 'plotly': None, 'sizes': [], 'bytes': 0,
          'detail': None}
    if caps:
        ext = 'png' if _captures[caps[0]].get('kind') == 'png' else 'svg'
        for i in caps:
            for side in ('light', 'dark'):
                p = _os21.path.join(_capture_dir, 'fig_%03d_%s.%s' % (i, side, ext))
                fr['sizes'].append(_os21.path.getsize(p) if _os21.path.isfile(p) else 0)
        fr['text'] = _streams21(outs)   # печать beside фигуры — в кадре (ENV-94: text == first_text)
    elif kind == 'plotly':
        fr['text'] = _streams21(outs)   # печать beside фигуры — в кадре (ENV-94), как у SVG
        for o in outs:
            payload = (o.get('data') or {}).get(_PLOTLY21)
            if payload is not None:
                text = payload if isinstance(payload, str) else _json21.dumps(payload, ensure_ascii=False)
                fr['sizes'].append(_write21(stem + '.plotly.json', text))
                fr['plotly'] = stem + '.plotly.json'
                break
    elif kind == 'html':
        for o in outs:
            html = (o.get('data') or {}).get('text/html')
            if html is not None:
                fr['sizes'].append(_write21(stem + '.html', _txt21(html)))
                fr['html'] = stem + '.html'
                break
    elif kind == 'text':
        txt = _text21(outs) or ''
        if len(txt.encode('utf-8')) > 4096:   # длинный текст — файлом (ENV-21 D)
            fr['sizes'].append(_write21(stem + '.txt', txt))
            fr['txt'] = stem + '.txt'
        else:
            fr['text'] = txt
    elif kind == 'unsupported':
        mimes = sorted({k for o in outs if o.get('output_type') in ('display_data', 'execute_result')
                        for k in (o.get('data') or {})})
        fr['detail'] = 'mimes: ' + ', '.join(mimes)
    fr['bytes'] = sum(fr['sizes'])
    return fr


def _shoot21_frames(r, base, name, grid, default, budget, t0, stem):
    """Кадры вызова по сетке: (frames, None) либо (frames, (reason, detail)) — error / timeout.
    Частичных сеток нет: при error/timeout вызов статичен, его файлы не попадают в манифест."""
    frames = []
    for g in grid:
        kw = dict(base)
        kw[name] = g['value']
        _rng_restore21(r['s0'])       # каждый кадр — из состояния ГСЧ до первого вызова виджета
        prev = _cur_source[0]
        _cur_source[0] = _PNG_SRC21 if _png21[0] else _FRAME_SRC21
        lo = len(_captures)
        from_ref = g['index'] == default and r.get('ref_fw') is not None
        cap, outs, fw = None, [], None
        if from_ref:
            # ENV-22: кадр по умолчанию — ровно то, что показал живой вызов (эталон), без пересчёта
            # (с ENV-50 перед кадром восстанавливается и состояние объектов-генераторов — пересчёт из S0
            # дал бы тот же шум; эталон остаётся источником кадра по умолчанию)
            fw = r['ref_fw']
            outs = [{'output_type': 'display_data', 'data': {_PLOTLY21: fw}, 'metadata': {}}]
            live_txt = (_streams21(r['out']) if r['end'] > r['lo'] else _text21(r['out'])) or ''
            if live_txt:   # печать живого вызова — в кадре, как у SVG (text == first_text)
                outs.append({'output_type': 'stream', 'name': 'stdout', 'text': live_txt})
        else:
            _shoot21[0] = True
            _cur_source[0] = _PNG_SRC21 if _png21[0] else _FRAME_SRC21
            try:
                with _capture21(display=True, stdout=True, stderr=True) as cap:
                    ret = r['f'](**kw)
                    if ret is not None:
                        fw = _fw_json21(ret)   # ENV-22: FigureWidget — JSON фигуры; сам виджет не показываем
                        if fw is None:
                            _display21(ret)
                    if plt.get_fignums():   # фигура без plt.show(): та же процедура, без показа
                        _capture_open(lambda: None)
            except Exception:
                return frames, ('error', _tb21.format_exc()[-4000:])
            finally:
                _shoot21[0] = False
                _cur_source[0] = prev
                plt.close('all')
            if cap is not None:   # display_data/execute_result — из capture; потоки print — из буферов
                outs = _outs21(getattr(cap, 'outputs', None))
                if fw is not None:   # ENV-22: FigureWidget снимается как plotly-фигура (кадр kind=plotly)
                    outs = [o for o in outs if _WIDGET21 not in (o.get('data') or {})]
                    outs.append({'output_type': 'display_data', 'data': {_PLOTLY21: fw}, 'metadata': {}})
                for nm in ('stdout', 'stderr'):
                    txt = _cap_text21(cap, nm)
                    if txt:
                        outs.append({'output_type': 'stream', 'name': nm, 'text': txt})
        frames.append(_frame21(g, '%s__%d' % (stem, g['index']), default,
                               list(range(lo, len(_captures))), outs))
        if _time21.perf_counter() - t0 > budget:
            return frames, ('timeout', 'бюджет %.0f с исчерпан на кадре %d из %d'
                            % (budget, g['index'] + 1, len(grid)))
    return frames, None


def _shoot21_call(r, cid):
    """Кадры одного перехваченного вызова (ENV-21 D/E) → запись манифеста: `ok` либо `static` с причиной."""
    _png_copy[0] = False   # ENV-47: захваты живого вызова ячейки закончились — дальше снимаются кадры
    budget = float(_cfg21.get('frame_budget_s', 120))
    limits = _cfg21.get('limits') or {}
    file_b = int(float(limits.get('file_mb', 3)) * 1048576)
    call_b = int(float(limits.get('call_mb', 18)) * 1048576)
    svg_b = int(float(limits.get('svg_call_mb', 1.5)) * 1048576)   # ENV-47: порог SVG-вызова → PNG-пары
    # Выводы живого вызова: Output-виджет наполняется с отложенным сбросом — на момент возврата
    # interact() он ещё пуст, поэтому перечитываем здесь (служебная ячейка идёт следом). Если живой
    # вызов показал фигуры — его text/plain (`<Figure size …>`) не текст: как в кадрах, только печать.
    r['out'] = _outs21(_outputs_of21(r.get('w'))) or r['out']
    first_text = ((_streams21(r['out']) if r['end'] > r['lo'] else _text21(r['out'])) or '')
    res = {'cell': cid, 'call': r['call'], 'lineno': r['lineno'], 'status': 'static', 'reason': None,
           'detail': None, 'axis': None, 'grid': [], 'truncated': False, 'fixed': [], 'frames': [],
           'ref': None, 'stem': None, 'first_text': first_text, 't_first': r['t_first'],
           't_frames': 0.0}

    def static(reason, detail=None):
        res['reason'], res['detail'] = reason, detail
        return res

    res['fixed'] = [{'name': n, 'type': type(wg).__name__, 'value': _value21(wg)} for n, wg in r['params']]
    if r['decorator']:
        return static('decorator', 'вызов через декоратор @interact(…)')
    if r['manual']:
        return static('manual', 'interact_manual: функция выполняется только по кнопке')
    for o in r['out']:
        if o.get('output_type') == 'error':
            return static('error', ('%s: %s' % (o.get('ename', ''), _txt21(o.get('evalue'))))[:2000])
    free = [(n, wg) for n, wg in r['params'] if n and not isinstance(wg, _iw21.fixed)]
    if not free:
        return static('no_parameter', 'все аргументы — fixed(..)')
    n = int(_cfg21.get('grid', 20))
    axis = None
    for ov in _cfg21.get('overrides') or []:
        if ov.get('lesson') == _lesson21 and ov.get('cell') == cid:
            n = int(ov.get('grid', n))
            if ov.get('axis'):
                axis = next((p for p in free if p[0] == ov['axis']), None)
                if axis is None:
                    return static('unsupported_widget',
                                  'interact.json: ось %r не найдена среди параметров' % (ov['axis'],))
            break
    if axis is None:
        axis = next((p for p in free if type(p[1]).__name__ in _supported21), None)
        if axis is None:
            return static('unsupported_widget', '%s: %s' % (free[0][0], type(free[0][1]).__name__))
    name, awg = axis
    grid = _grid21(awg, n)
    if not grid:
        return static('unsupported_widget', '%s: %s' % (name, type(awg).__name__))
    grid, res['truncated'] = grid
    val = _value21(awg)
    default = next((g['index'] for g in grid if g['value'] == val), None)
    if default is None:
        return static('unsupported_widget', 'значение по умолчанию вне сетки: %s=%r' % (name, val))
    if 10.0 * float(r['t_first'] or 0.0) > budget:
        return static('slow', '10 × t_first %.1f с > бюджета %.0f с' % (r['t_first'], budget))
    stem = '%s__%s' % (cid, name) if r['call'] < 2 else '%s__c%d__%s' % (cid, r['call'], name)
    res['stem'] = stem
    base = dict((nm, _value21(wg)) for nm, wg in r['params'])
    png = cid in _heavy21
    t0 = _time21.perf_counter()
    try:
        for attempt in (1, 2):
            _png21[0] = png
            frames, problem = _shoot21_frames(r, base, name, grid, default, budget, t0, stem)
            if problem is not None:
                return static(problem[0], problem[1])
            kinds = sorted(set(fr['kind'] for fr in frames))
            if kinds == ['none']:
                return static('no_output', 'вызов функции с параметрами виджета не даёт вывода')
            if len(kinds) > 1:
                return static('mixed_output', 'типы кадров: ' + ', '.join(kinds))
            if kinds == ['unsupported']:
                return static('unsupported_output', frames[0]['detail'])
            total, over = 0, None
            for fr in frames:
                total += fr['bytes']
                if any(b > file_b for b in fr['sizes']):
                    over = 'файл кадра > %d байт' % file_b
            if over is None and total > call_b:
                over = 'сумма файлов вызова %d > %d байт' % (total, call_b)
            if over is None and kinds == ['svg'] and not png and total > svg_b:
                # ENV-47: SVG-вызов сверх порога → PNG-пары light/dark (кадры 20 точек в SVG не влезают в лимит курса)
                over = 'сумма SVG-файлов вызова %d > порога PNG %d байт' % (total, svg_b)
            if over is None:
                break
            if attempt == 1 and kinds == ['svg'] and not png:
                png = True       # первое превышение лимита → PNG-пары; повторное — static: too_heavy
                continue
            return static('too_heavy', over)
    finally:
        _rng_restore21(r['s1'])   # после кадров ГСЧ — как после живого вызова: ячейки дальше не меняются
        plt.close('all')
    axis_d = {'name': name, 'type': type(awg).__name__, 'default': val, 'default_index': default}
    if type(awg).__name__ in ('Dropdown', 'SelectionSlider'):
        axis_d['options'] = [[lab, v] for lab, v in _options21(awg)]
    elif type(awg).__name__ != 'Checkbox':
        axis_d.update(min=_plain21(awg.min), max=_plain21(awg.max), step=_plain21(awg.step))
    res.update(status='ok', axis=axis_d, grid=grid, frames=frames,
               params=[{'name': nm, 'type': type(wg).__name__, 'value': _value21(wg), 'axis': nm == name}
                       for nm, wg in r['params']],
               fixed=[{'name': nm, 'type': type(wg).__name__, 'value': _value21(wg)}
                      for nm, wg in r['params'] if nm != name])
    res['t_frames'] = _time21.perf_counter() - t0
    caps = list(range(r['lo'], r['end']))   # захваты живого вызова: plt.show() внутри f / фигура в конце ячейки
    if caps and kinds[0] in ('svg', 'png'):
        live = 'png' if _captures[caps[0]].get('kind') == 'png' else 'svg'
        copy_ok = kinds[0] == 'png' and all(
            _os21.path.isfile('%s/fig_%03d_%s.png' % (_capture_dir, i, side))
            for i in caps for side in ('light', 'dark'))
        if live == kinds[0] or copy_ok:
            # ENV-94: эталон — захват живого вызова в формате кадров; для PNG, выбранных по порогу, —
            # PNG-копия живой фигуры, снятая той же процедурой _capture_open (dpi, tight, transparent)
            res['ref'] = {'caps': caps, 'ext': kinds[0]}
    elif r.get('ref_fw') is not None and kinds[0] == 'plotly' and any(fr['default'] for fr in frames):
        # ENV-22: эталон — JSON FigureWidget живого вызова; кадр по умолчанию записан из него же
        res['ref'] = {'plotly': stem + '__ref.plotly.json'}
        _write21(res['ref']['plotly'], r['ref_fw'])
        res['default_from_ref'] = True
    return res


def _flush21():
    with open(_capture_dir + "/frames.json", "w", encoding="utf-8") as fh:
        _json21.dump({'lesson': _lesson21, 'calls': _res21, 'register_errors': _err21}, fh,
                     ensure_ascii=False, default=repr)


def _untick21():
    """Служебная ячейка не сдвигает счётчик ядра: у следующей ячейки ноутбука тот же In[n], что в прогоне
    без кадров (выводы ячеек равны побайтно, критерий 2 ENV-21)."""
    try:
        get_ipython().execution_count -= 1
    except Exception:
        pass


def _lectorium_frames(idx):
    """Служебная ячейка `_figures_frames_<i>`: кадры вызовов, перехваченных в ячейке <i> исходного ноутбука.
    Ошибок наружу не отдаёт — вывод служебной ячейки обязан быть пустым (ENV-21 B.2)."""
    try:
        info = _cand21.get(str(idx))
        if info:
            cid, src = info
            end = len(_captures)
            for r in _reg21:
                if r['done'] or (r['source'] or '').rstrip() != (src or '').rstrip():
                    continue
                r['done'] = True
                r['end'] = end
                res = _shoot21_call(r, cid)
                res['cell_index'] = idx
                _res21.append(res)
    except Exception:
        _res21.append({'cell_index': idx, 'cell': None, 'call': 0, 'lineno': None, 'status': 'static',
                       'reason': 'error', 'detail': 'служебная ячейка: ' + _tb21.format_exc()[-2000:],
                       'axis': None, 'grid': [], 'fixed': [], 'frames': [], 'ref': None,
                       'first_text': None, 't_first': None, 't_frames': None})
    _flush21()
    _untick21()


def _lectorium_flush():
    """Последняя служебная ячейка: перехваченные вызовы без ячейки-кандидата (псевдоним импорта) — static."""
    try:
        for r in _reg21:
            if not r['done']:
                r['done'] = True
                _res21.append({'cell_index': None, 'cell': None, 'call': r['call'], 'lineno': r['lineno'],
                               'status': 'static', 'reason': 'not_executed',
                               'detail': 'вызов не привязан к code-ячейке с кандидатом AST', 'axis': None,
                               'grid': [], 'fixed': [], 'frames': [], 'ref': None, 'first_text': None,
                               't_first': r['t_first'], 't_frames': None})
    except Exception:
        pass
    _flush21()
    _untick21()
'''

INTERACT_NAMES = ('interact', 'interact_manual', 'interactive')
FRAME_SOURCE = '\x00figures-frame'       # источник захватов кадров (зеркало _FRAME_SRC21)
FRAME_PNG_SOURCE = '\x00figures-frame-png'
INTERACT_STATUSES = ('ok', 'static')
INTERACT_REASONS = ('no_output', 'slow', 'too_heavy', 'timeout', 'unsupported', 'manual', 'decorator',
                    'in_function', 'unsupported_widget', 'no_parameter', 'unsupported_output',
                    'mixed_output', 'error', 'not_executed')


def _load_interact_cfg():
    """`figures/interact.json` (ENV-21 A): сетка по умолчанию, бюджеты, исключения с задачей."""
    p = ROOT / 'figures' / 'interact.json'
    if not p.is_file():
        raise SystemExit('figures/interact.json не найден')
    cfg = json.loads(p.read_text(encoding='utf-8'))
    if cfg.get('version') != 1:
        raise SystemExit(f'figures/interact.json: версия {cfg.get("version")!r}, ожидается 1')
    return cfg


# Индивидуальные лимиты ячеек (ENV-18, ADR 0036 D9): `figures/timeouts.json`, формат записи — тот же,
# что у heavy.json/interact.json (ключ `lesson` + `cell`, обоснование, задача). Значения D9 — константы.
# Границы записи: не ниже 300 с (иначе запись ужесточала бы лимит занятия мимо ADR) и не выше 3600 с
# (ячейка дольше часа — повод разбирать её задачей, а не поднимать лимит).
CELL_TIMEOUT = 300
INTERACT_TIMEOUT = 30
CELL_TIMEOUT_MIN = 300
CELL_TIMEOUT_MAX = 3600
TIMEOUT_FIELDS = {'lesson', 'cell', 'cell_timeout', 'reason', 'task'}


def _load_timeouts():
    """`figures/timeouts.json` (ENV-18): `{"version": 1, "by_cell": [{"lesson", "cell", "cell_timeout",
    "reason", "task"}]}`. Файл обязан быть на месте — он входит в ключ кэша (`figures/build.py::TOOL_FILES`)."""
    p = ROOT / 'figures' / 'timeouts.json'
    if not p.is_file():
        raise SystemExit('figures/timeouts.json не найден')
    try:
        return json.loads(p.read_text(encoding='utf-8'))
    except json.JSONDecodeError as e:
        raise SystemExit(f'figures/timeouts.json: не JSON ({e})') from None


def _timeouts_problems(slug, cells, data):
    """Проблемы `figures/timeouts.json` (ENV-18): схема всего файла + ячейки занятия `slug`.
    Список строк; пустой — конфиг действителен. `cells` — ячейки ноутбука занятия."""
    name = 'figures/timeouts.json'
    if not isinstance(data, dict) or set(data) != {'version', 'by_cell'}:
        return [f'{name}: ожидались ровно ключи version и by_cell, получено '
                f'{sorted(data) if isinstance(data, dict) else type(data).__name__}']
    problems = [] if data['version'] == 1 else [f"{name}: версия {data['version']!r}, ожидается 1"]
    if not isinstance(data['by_cell'], list):
        return problems + [f'{name}: by_cell — не список']
    seen = set()
    for e in data['by_cell']:
        if not isinstance(e, dict):
            problems.append(f'{name}: запись by_cell — не объект')
            continue
        where = f'{name} [{e.get("lesson")}/{e.get("cell")}]'
        if set(e) != TIMEOUT_FIELDS:
            problems.append(f'{where}: поля {sorted(e)}, ожидаются ровно {sorted(TIMEOUT_FIELDS)}')
            continue
        if (e['lesson'], e['cell']) in seen:
            problems.append(f'{where}: дубль ключа lesson/cell')
        seen.add((e['lesson'], e['cell']))
        if not (isinstance(e['lesson'], str) and re.fullmatch(r'l\d{2}|p\d', e['lesson'])):
            problems.append(f'{where}: lesson {e["lesson"]!r} — не слаг занятия (l01…l17, p1…p7)')
        if (not isinstance(e['cell'], str) or not e['cell'].strip()) or re.fullmatch(r'c\d+', e['cell']):
            problems.append(f'{where}: cell {e["cell"]!r} — нужен устойчивый id ячейки (не c<индекс>)')
        t = e['cell_timeout']
        if isinstance(t, bool) or not isinstance(t, int) or not CELL_TIMEOUT_MIN <= t <= CELL_TIMEOUT_MAX:
            problems.append(f'{where}: cell_timeout {t!r} — нужно целое {CELL_TIMEOUT_MIN}…{CELL_TIMEOUT_MAX}')
        for f in ('reason', 'task'):
            if not (isinstance(e[f], str) and e[f].strip()):
                problems.append(f'{where}: {f} пуст — исключение без обоснования/задачи')
    code_ids = {_cell_id(c) for c in cells if c.get('cell_type') == 'code'}
    for e in data['by_cell']:
        if isinstance(e, dict) and e.get('lesson') == slug and e.get('cell') not in code_ids:
            problems.append(f"{name}: ячейки {e.get('cell')!r} нет среди code-ячеек ноутбука {slug}")
    return problems


def _cell_timeouts(slug, cells, data=None):
    """`{id ячейки: секунд}` — индивидуальные лимиты ячеек занятия (ENV-18); недействительный конфиг
    или запись без ячейки в ноутбуке — отказ. Ячейки без записи в словарь не попадают (лимит — флаги D9)."""
    data = _load_timeouts() if data is None else data
    problems = _timeouts_problems(slug, cells, data)
    if problems:
        raise SystemExit('\n'.join(problems))
    return {e['cell']: e['cell_timeout'] for e in data['by_cell'] if e['lesson'] == slug}


def _ast_interact(source):
    """Кандидаты AST (ENV-21 B.3): [(lineno, name, in_function, is_decorator)] — вызовы с именем
    interact/interact_manual/interactive в любом месте code-ячейки, включая вложенные и декораторы."""
    cleaned = '\n'.join(ln for ln in source.split('\n')
                        if not re.match(r'\s*[%!]{1,2}\w', ln))   # магии и shell-строки — не Python
    try:
        tree = ast.parse(cleaned)
    except SyntaxError:
        return []
    parents = {}
    for p in ast.walk(tree):
        for ch in ast.iter_child_nodes(p):
            parents[ch] = p
    out = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        fn = node.func
        name = fn.id if isinstance(fn, ast.Name) else (fn.attr if isinstance(fn, ast.Attribute) else None)
        if name not in INTERACT_NAMES:
            continue
        in_function, is_decorator, p = False, False, parents.get(node)
        while p is not None:
            if isinstance(p, (ast.FunctionDef, ast.AsyncFunctionDef)):
                in_function = in_function or p.name != '<module>'
                is_decorator = is_decorator or node in p.decorator_list
            if isinstance(p, ast.Lambda):
                in_function = True
            p = parents.get(p)
        out.append((node.lineno, name, in_function, is_decorator))
    return sorted(out)


def _svc_cell(idx):
    return {'cell_type': 'code', 'id': f'_figures_frames_{idx}', 'metadata': {}, 'execution_count': None,
            'outputs': [], 'source': f'_ = _lectorium_frames({idx})'}


FLUSH_CELL = {'cell_type': 'code', 'id': '_figures_flush', 'metadata': {}, 'execution_count': None,
              'outputs': [], 'source': '_lectorium_flush()'}


def _interact_candidates(raw_cells):
    """ENV-21 B.3: индекс code-ячейки исходного ноутбука → [id, source] для ячеек с кандидатом AST."""
    cands = {}
    for i, c in enumerate(raw_cells):
        if c.get('cell_type') == 'code' and _ast_interact(_source(c)):
            cands[i] = [_cell_id(c) or f'c{i}', _source(c)]
    return cands


def _setup_source(capture_dir, heavy_sources, cfg, slug, cands, heavy_cells):
    """Источник setup-ячейки: `SETUP_TEMPLATE` (байт-в-байт как был) + `INTERACT_TEMPLATE`."""
    return (SETUP_TEMPLATE
            .replace('__FIGURES_DIR__', str(Path(__file__).resolve().parent))
            .replace('__CAPTURE_DIR__', capture_dir)
            .replace('__HEAVY_SOURCES__', json.dumps(sorted(heavy_sources)))
            .replace('__PNG_DPI__', str(PNG_DPI))) + (
        INTERACT_TEMPLATE
        .replace('__INTERACT_CFG__', repr(json.dumps(cfg)))
        .replace('__LESSON_SLUG__', slug)
        .replace('__CAND_CELLS__', repr(json.dumps(cands)))
        .replace('__HEAVY_CELLS__', repr(json.dumps(sorted(heavy_cells)))))


def _run_cells(raw, cands, setup):
    """Ячейки копии для прогона: setup, ячейки ноутбука и служебная ячейка кадров после каждой
    code-ячейки с кандидатом (ENV-21 B.2); последняя выгружает результаты. Возвращает (cells, orig_of):
    orig_of — индекс в cells → индекс ячейки исходного ноутбука (None — служебная)."""
    cells = [setup]
    orig_of = {0: None}
    for i, c in enumerate(raw['cells']):
        cells.append(c)
        orig_of[len(cells) - 1] = i
        if i in cands:
            cells.append(_svc_cell(i))
            orig_of[len(cells) - 1] = None
    if cands:
        cells.append(dict(FLUSH_CELL))
        orig_of[len(cells) - 1] = None
    for c in cells:
        if isinstance(c.get('source'), list):
            c['source'] = ''.join(c['source'])
    return cells, orig_of


def _timeout_policy(cfg, interact_timeout, cell_timeout, by_cell=None):
    """Лимит ячейки: служебная — frame_budget_s + 60 (ENV-21 E), ячейка из `by_cell` — её индивидуальный
    лимит (ENV-18), interact-ячейка — её лимит (ADR 0027), прочие — cell_timeout (D9)."""
    by_cell = {str(k): int(v) for k, v in (by_cell or {}).items()}

    def _cell_timeout(index, cell):
        cid = _cell_id(cell) or ''
        if cid.startswith('_figures_frames_') or cid == '_figures_flush':
            return int(cfg.get('frame_budget_s', 120)) + 60
        if cid in by_cell:
            return by_cell[cid]
        if cell.cell_type == 'code' and 'interact(' in _source(cell):
            return interact_timeout
        return cell_timeout
    return _cell_timeout


def _interact_entry(c, capture_dir, inter_dir):
    """Запись манифеста `interact` (ENV-21 D): файлы кадра копируются из каталога захвата в <out>/interact/."""
    e = {'cell': c.get('cell'), 'call': c.get('call'), 'status': c.get('status'), 'reason': c.get('reason'),
         'axis': c.get('axis'), 'grid': c.get('grid') or [], 'fixed': c.get('fixed') or [],
         'frames': [], 'ref': None, 'first_text': c.get('first_text'),
         't_first': c.get('t_first'), 't_frames': c.get('t_frames')}
    if c.get('detail'):
        e['detail'] = c['detail']
    if c.get('truncated'):
        e['truncated'] = True
    if c.get('params'):
        e['params'] = c['params']   # параметры в порядке сигнатуры (axis: true у оси) — ENV-94
    if e['status'] != 'ok':
        e['reason'] = e['reason'] or 'error'
        return e

    def copy(src, name):
        shutil.copyfile(src, inter_dir / name)
        return {'path': 'interact/' + name, 'sha256': _sha256(inter_dir / name),
                'bytes': (inter_dir / name).stat().st_size}

    def pairs(caps, stem, ext=None):
        out = []
        for j, i in enumerate(caps):
            s = stem if len(caps) == 1 else f'{stem}-{j + 1}'
            # ENV-47: формат задаёт запись (у живого вызова рядом с SVG лежит PNG-копия — эталон берётся
            # в формате кадров); без указания — по файлу на диске
            ext = ext or ('png' if (capture_dir / f'fig_{i:03d}_light.png').is_file() else 'svg')
            out.append({'light': copy(capture_dir / f'fig_{i:03d}_light.{ext}', f'{s}-light.{ext}'),
                        'dark': copy(capture_dir / f'fig_{i:03d}_dark.{ext}', f'{s}-dark.{ext}')})
        return out

    def squash(ps):
        if len(ps) == 1:
            return ({'light': ps[0]['light']['path'], 'dark': ps[0]['dark']['path']},
                    {'light': ps[0]['light']['sha256'], 'dark': ps[0]['dark']['sha256']})
        return ([{'light': p['light']['path'], 'dark': p['dark']['path']} for p in ps],
                [{'light': p['light']['sha256'], 'dark': p['dark']['sha256']} for p in ps])

    frames = []
    for fr in c.get('frames') or []:
        stem = '%s__%d' % (c['stem'], fr['index'])
        f = {'index': fr['index'], 'value': fr['value'], 'default': fr['default'], 'kind': fr['kind'],
             'text': fr.get('text') or '', 'bytes': 0, 'files': None, 'sha256': None}
        sizes = []
        if fr.get('caps'):
            ps = pairs(fr['caps'], stem)
            f['files'], f['sha256'] = squash(ps)
            sizes = [x['bytes'] for p in ps for x in (p['light'], p['dark'])]
        else:
            f['sha256'] = {}
            for key, ext in (('txt', '.txt'), ('html', '.html'), ('plotly', '.plotly.json')):
                if fr.get(key):
                    info = copy(capture_dir / 'frames' / fr[key], stem + ext)
                    f[key] = info['path']
                    f['sha256'][key] = info['sha256']
                    sizes.append(info['bytes'])
        f['bytes'] = sum(sizes)
        frames.append(f)
    e['frames'] = frames
    ref = c.get('ref') or {}
    if ref.get('plotly'):   # ENV-22: эталон вызова с FigureWidget — JSON фигуры живого вызова
        info = copy(capture_dir / 'frames' / ref['plotly'], c['stem'] + '__ref.plotly.json')
        e['ref'] = {'plotly': info['path'], 'sha256': {'plotly': info['sha256']}}
        if c.get('default_from_ref'):
            e['default_from_ref'] = True   # кадр по умолчанию не пересчитывался, а записан из эталона
    elif ref.get('caps'):
        ps = pairs(ref['caps'], c['stem'] + '__ref', ref.get('ext'))
        e['ref'] = {'light': ps[0]['light']['path'], 'dark': ps[0]['dark']['path'],
                    'sha256': {'light': ps[0]['light']['sha256'], 'dark': ps[0]['dark']['sha256']}}
        if len(ps) > 1:   # живой вызов показал несколько фигур — эталон каждой
            e['ref']['more'] = [{'light': p['light']['path'], 'dark': p['dark']['path'],
                                 'sha256': {'light': p['light']['sha256'], 'dark': p['dark']['sha256']}}
                                for p in ps[1:]]
    default = next((f for f in frames if f['default']), None)
    e['default_matches_ref'] = None   # кадр по умолчанию == эталон живого вызова (ENV-94)
    if default is not None and isinstance(default['sha256'], dict):
        same_text = (default.get('text') or '') == (e['first_text'] or '')
        if default['kind'] in ('svg', 'png') and e['ref']:
            e['default_matches_ref'] = default['sha256'] == e['ref']['sha256'] and same_text
        elif default['kind'] == 'plotly' and e['ref'] and e['ref']['sha256'].get('plotly'):
            e['default_matches_ref'] = (default['sha256'].get('plotly') == e['ref']['sha256']['plotly']
                                        and same_text)
        elif default['kind'] == 'text' and default.get('text') is not None:
            e['default_matches_ref'] = same_text
    return e


def _interact_entries(calls, cands, cell_status, capture_dir, inter_dir):
    """Записи ключа `interact` манифеста (ENV-21 B.3, D, E): по одной на перехваченный вызов (в порядке
    исполнения, `call` = 1, 2, …); кандидат AST без перехвата — `static: in_function` (в теле `def`) или
    `not_executed`; перехваченный вызов вне ячейки-кандидата (псевдоним импорта) — `static: not_executed`."""
    entries, by_cell = [], {}
    for c in calls:
        by_cell.setdefault(c.get('cell_index'), []).append(c)
    for idx in sorted(cands):
        cid, src = cands[idx]
        ast_c = _ast_interact(src)
        used = [False] * len(ast_c)
        recs = sorted(by_cell.pop(idx, []),
                      key=lambda c: (c.get('lineno') is None, c.get('lineno') or 0, c.get('call') or 0))
        num = 0
        for c in recs:
            k = next((i for i, cand in enumerate(ast_c) if not used[i] and cand[0] == c.get('lineno')), None)
            if k is None:
                k = next((i for i, u in enumerate(used) if not u), None)
            if k is not None:
                used[k] = True
            num += 1
            e = _interact_entry(c, capture_dir, inter_dir)
            e['call'] = num
            entries.append(e)
        for (lineno, _name, in_function, _decorator), u in zip(ast_c, used):
            if u:
                continue
            num += 1
            entries.append({'cell': cid, 'call': num, 'lineno': lineno, 'status': 'static',
                            'reason': 'in_function' if in_function else 'not_executed',
                            'detail': cell_status.get(idx), 'axis': None, 'grid': [], 'fixed': [],
                            'frames': [], 'ref': None, 'first_text': None, 't_first': None,
                            't_frames': None})
    for c in by_cell.get(None, []):
        entries.append(_interact_entry(c, capture_dir, inter_dir))
    return entries


def _cell_id(cell):
    return (cell.get('metadata') or {}).get('id') or cell.get('id') or None


def _load_heavy():
    """Записи `figures/heavy.json` (ADR 0036 D4): список `{"lesson", "cell", "cause", …}`."""
    p = ROOT / 'figures' / 'heavy.json'
    if not p.is_file():
        return []
    return (json.loads(p.read_text(encoding='utf-8')) or {}).get('heavy', [])


def _slug(lesson_name):
    token = lesson_name.split('. ', 1)[0]
    return ('p' + token[1:]) if token.startswith('П') else ('l' + token.zfill(2))


def _num(slug):
    """Номер занятия из слага: 'l06' → '06'; 'p1', 'П1' → 'П1' (семинары П1…П7, ENV-09e)."""
    s = slug.strip()
    if s[:1].lower() == 'l':
        return s[1:].zfill(2)
    if s[:1].lower() in ('p', 'п'):
        return 'П' + s[1:]
    return s.zfill(2)


def _find_lesson(slug):
    num = _num(slug)
    hits = [d for d in (ROOT / COURSE).iterdir()
            if d.is_dir() and d.name.split('. ', 1)[0] == num]
    if len(hits) != 1:
        raise SystemExit(f'занятие {slug!r}: найдено папок {len(hits)}')
    return hits[0]


def _nb_path(lesson):
    """Ноутбук занятия: `lecture.ipynb`, если его нет — `practice.ipynb` (семинары, ENV-09e)."""
    for name in ('lecture.ipynb', 'practice.ipynb'):
        p = lesson / name
        if p.is_file():
            return p
    raise SystemExit(f'нет ноутбука (lecture.ipynb / practice.ipynb): {lesson}')


def _n_images(cell):
    """Число выводов-изображений ячейки (`image/png`/`image/svg+xml`) — по ним фигура привязывается."""
    n = 0
    for o in cell.get('outputs', []) or []:
        if o.get('output_type') in ('display_data', 'execute_result'):
            d = o.get('data') or {}
            if 'image/png' in d or 'image/svg+xml' in d:
                n += 1
    return n


def _source(cell):
    src = cell.get('source', '')
    return ''.join(src) if isinstance(src, list) else (src or '')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--lesson', required=True)
    ap.add_argument('--nb-sha', required=True)
    ap.add_argument('--req-sha', required=True)
    ap.add_argument('--tool-sha', required=True)
    ap.add_argument('--docker-id', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--cell-timeout', type=int, default=CELL_TIMEOUT,
                    help='лимит ячейки без записи в figures/timeouts.json, с (ADR 0036: отступление от ADR 0027)')
    ap.add_argument('--interact-timeout', type=int, default=INTERACT_TIMEOUT,
                    help='лимит interact-ячейки, с (ADR 0036)')
    args = ap.parse_args()

    lesson = _find_lesson(args.lesson)
    nb_path = _nb_path(lesson)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(out / 'interact', ignore_errors=True)   # кадры пересобираются целиком, старые не остаются

    # Офлайн-кеш kagglehub (ADR 0036 D8): kagglehub 1.0.3 всегда резолвит версию через сеть
    # (api.kaggle.com) и без сети падает, даже если файлы кеша на месте. Поэтому для занятия с
    # `kagglehub.dataset_download(` подмена ставится ТОЛЬКО во временном каталоге прогона
    # (`sitecustomize` в PYTHONPATH ядра, приём tests/test_Q24.py): handle → каталог версии кеша;
    # ноутбук и репозиторий не меняются. Без кеша исполнитель отказывается; контейнер запускается
    # без сети (`--network none` в build.py) — сетевой вызов невозможен.
    src_all = '\n'.join(_source(c) for c in json.loads(nb_path.read_text(encoding='utf-8'))['cells']
                        if c.get('cell_type') == 'code')
    extra_env = {'MPLBACKEND': 'module://matplotlib_inline.backend_inline',
                 'MPLCONFIGDIR': str(Path(__file__).resolve().parent / 'rc')}
    netdir = None
    use_kaggle = 'dataset_download(' in src_all or 'kagglehub' in src_all
    if use_kaggle:
        cache = os.environ.get('KAGGLEHUB_CACHE', '')
        if not cache or not Path(cache, 'datasets').is_dir():
            raise SystemExit(
                f'занятие {lesson.name}: нужен офлайн-кеш kagglehub (KAGGLEHUB_CACHE={cache!r}, '
                'каталог datasets/ не найден); в сеть исполнитель не ходит')

    with tempfile.TemporaryDirectory(prefix='figures-') as tmp:
        work = Path(tmp)
        lesson_copy = work / 'lesson'
        shutil.copytree(lesson, lesson_copy)
        capture_dir = work / 'capture'
        capture_dir.mkdir()

        raw = json.loads((lesson_copy / nb_path.name).read_text(encoding='utf-8'))
        slug = _slug(lesson.name)
        heavy_cells = {e.get('cell') for e in _load_heavy() if e.get('lesson') == slug}
        heavy_sources = set()
        for c in raw['cells']:
            if c.get('cell_type') == 'code' and _cell_id(c) in heavy_cells:
                heavy_sources.add(_source(c))
        missing = heavy_cells - {_cell_id(c) for c in raw['cells'] if c.get('cell_type') == 'code'}
        if missing:
            raise SystemExit(f'heavy.json: ячейки не найдены в ноутбуке {lesson.name}: {sorted(missing)}')
        by_cell = _cell_timeouts(slug, raw['cells'])   # ENV-18: индивидуальные лимиты ячеек занятия

        # Кандидаты interact по AST (ENV-21 B.3): индекс ячейки исходного ноутбука → [id, source]
        cfg = _load_interact_cfg()
        cands = _interact_candidates(raw['cells'])
        setup = {
            'cell_type': 'code', 'id': '_figures_setup', 'metadata': {},
            'execution_count': None, 'outputs': [],
            'source': _setup_source(str(capture_dir), heavy_sources, cfg, slug, cands, heavy_cells),
        }
        if use_kaggle:
            netdir = work / 'netblock'
            netdir.mkdir()
            (netdir / 'sitecustomize.py').write_text(KAGGLE_SRC, encoding='utf-8')
            extra_env['PYTHONPATH'] = str(netdir)
        # Служебные ячейки кадров — только в копии для прогона, после каждой code-ячейки с кандидатом
        # (ENV-21 B.2); последняя выгружает результаты. В репозиторный .ipynb они не попадают.
        cells, orig_of = _run_cells(raw, cands, setup)

        sys.path.insert(0, str(ROOT / 'tests'))
        import nbformat
        from exec_helpers import execute_notebook
        nb = nbformat.from_dict({'cells': cells, 'metadata': raw.get('metadata', {}),
                                 'nbformat': raw.get('nbformat', 4),
                                 'nbformat_minor': raw.get('nbformat_minor', 5)})

        _cell_timeout = _timeout_policy(cfg, args.interact_timeout, args.cell_timeout, by_cell)
        sys.stderr.write('TIMEOUTS cell=%d interact=%d by_cell=%s\n'
                         % (args.cell_timeout, args.interact_timeout, json.dumps(by_cell)))

        nb = execute_notebook(
            nb, cwd=str(lesson_copy), backend=None, cell_timeout=_cell_timeout,
            allow_errors=True,
            extra_env=extra_env,
        )

        for c in nb.cells:
            for o in c.get('outputs', []):
                if o.get('output_type') == 'error':
                    sys.stderr.write('CELL ERROR %s: %s: %s\n' % (
                        _cell_id(c) or '?', o.get('ename'), (o.get('evalue') or '')[:200]))

        captures_path = capture_dir / 'captures.json'
        captures = (json.loads(captures_path.read_text(encoding='utf-8'))
                    if captures_path.is_file() else [])
        by_source = {}
        kind_by_fig = {}
        frame_caps = {cap['fig'] for cap in captures if cap['source'] in (FRAME_SOURCE, FRAME_PNG_SOURCE)}
        for cap in captures:
            if cap['fig'] in frame_caps:
                continue  # кадры interact сняты служебной ячейкой — к фигурам урока не относятся
            by_source.setdefault(cap['source'], []).append(cap['fig'])
            kind_by_fig[cap['fig']] = cap.get('kind', 'svg')
        light_svg = sorted(capture_dir.glob('fig_*_light.svg'))
        light_png = sorted(capture_dir.glob('fig_*_light.png'))
        sys.stderr.write(f'DEBUG captured={len(captures)} (кадры interact: {len(frame_caps)}) '
                         f'light_svg={len(light_svg)} light_png={len(light_png)}\n')

        figures = []
        code_cells = [(i, c) for i, c in enumerate(nb.cells)
                      if c.cell_type == 'code' and not (_cell_id(c) or '').startswith('_figures')]
        for nb_idx, cell in code_cells:
            ni = _n_images(cell)
            if ni == 0:
                continue  # фантом: фигура захвачена из interact-ячейки, но вывода-изображения нет
            src = _source(cell)
            caps = sorted(by_source.get(src) or by_source.get(src.rstrip()) or [])
            if len(caps) < ni:
                raise SystemExit(
                    f'ячейка {_cell_id(cell)!r}: выводов-изображений {ni}, захвачено фигур {len(caps)}')
            cid = _cell_id(cell) or f'c{orig_of[nb_idx]}'  # индекс ячейки исходного ноутбука (setup — 0)
            expected_kind = 'png' if cid in heavy_cells else 'svg'
            for k in range(ni):
                fidx = caps[k]
                kind = kind_by_fig.get(fidx, 'svg')
                if kind != expected_kind:
                    raise SystemExit(f'ячейка {cid!r}: ожидался {expected_kind}, захвачено {kind}')
                ext = 'png' if kind == 'png' else 'svg'
                lp = capture_dir / ('fig_%03d_light.%s' % (fidx, ext))
                dp = capture_dir / ('fig_%03d_dark.%s' % (fidx, ext))
                if not lp.is_file() or not dp.is_file():
                    raise SystemExit(f'нет {ext} для ячейки {cid!r}')
                light_name = f'{cid}-light.{ext}' if ni == 1 else f'{cid}-{k + 1}-light.{ext}'
                dark_name = f'{cid}-dark.{ext}' if ni == 1 else f'{cid}-{k + 1}-dark.{ext}'
                shutil.copyfile(lp, out / light_name)
                shutil.copyfile(dp, out / dark_name)
                entry = {
                    'cell': cid,
                    'light': light_name,
                    'light_sha256': _sha256(out / light_name),
                    'dark': dark_name,
                    'dark_sha256': _sha256(out / dark_name),
                }
                if kind == 'png':
                    entry['format'] = 'png'
                figures.append(entry)

        # Прогон 1 целиком — источник для переноса outputs в ноутбук (ADR 0036 D6.4).
        # Ключ — индекс ячейки в nb.cells (setup=0), а не id: ячейки без id не склеиваются.
        def _plain(obj):
            if hasattr(obj, 'items'):
                return {k: _plain(v) for k, v in obj.items()}
            if isinstance(obj, list):
                return [_plain(v) for v in obj]
            return obj

        # Кадры interact (ENV-21 D/E): результаты служебных ячеек → файлы <out>/interact/ и ключ манифеста.
        frames_path = capture_dir / 'frames.json'
        frames_doc = (json.loads(frames_path.read_text(encoding='utf-8')) if frames_path.is_file() else {})
        calls = frames_doc.get('calls', [])
        for tb in frames_doc.get('register_errors') or []:
            sys.stderr.write('INTERACT REGISTER ERROR: %s\n' % tb.replace('\n', ' | ')[-600:])
        svc_dirty, cell_status = {}, {}
        for nb_idx, cell in enumerate(nb.cells):
            cid = _cell_id(cell) or ''
            if cid != '_figures_setup' and cid.startswith('_figures_') and cell.get('outputs'):
                svc_dirty[orig_of.get(nb_idx)] = _plain(cell.get('outputs'))
            i = orig_of.get(nb_idx)
            if i in cands:
                errs = [o for o in cell.get('outputs', []) if o.get('output_type') == 'error']
                cell_status[i] = ('ячейка исполнена с ошибкой: %s' % errs[0].get('ename')) if errs else \
                                 'ошибок исполнения ячейки нет; вызов не перехвачен'
        for c in calls:
            if c.get('cell_index') in svc_dirty and c.get('status') == 'ok':
                c['status'], c['reason'] = 'static', 'error'   # вывод служебной ячейки обязан быть пустым
                c['detail'] = 'служебная ячейка напечатала вывод: ' + json.dumps(
                    svc_dirty[c['cell_index']], ensure_ascii=False)[:500]
                c['frames'], c['ref'] = [], None
        interact = []
        if cands:
            (out / 'interact').mkdir(exist_ok=True)
            interact = _interact_entries(calls, cands, cell_status, capture_dir, out / 'interact')
        if not (out / 'interact').is_dir() or not any((out / 'interact').iterdir()):
            shutil.rmtree(out / 'interact', ignore_errors=True)

        manifest = {
            'slug': slug,
            'lesson': lesson.name,
            'notebook_sha256': args.nb_sha,
            'requirements_sha256': args.req_sha,
            'tool_sha256': args.tool_sha,
            'docker_image_id': args.docker_id,
            'figures': figures,
            'interact': interact,
        }
        (out / 'manifest.json').write_text(
            json.dumps(manifest, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')

        run_outputs = [
            {'cell_index': orig_of[i], 'cell_id': _cell_id(c), 'outputs': _plain(c.get('outputs', []))}
            for i, c in enumerate(nb.cells)
            if c.cell_type == 'code' and not (_cell_id(c) or '').startswith('_figures')
        ]
        (out / 'run-outputs.json').write_text(
            json.dumps(run_outputs, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')

    n_ok = sum(1 for e in interact if e.get('status') == 'ok')
    n_frames = sum(len(e.get('frames') or []) for e in interact)
    print(f'figures: {len(figures)} light + {len(figures)} dark -> {out}')
    if interact:
        print(f'interact: ok {n_ok} ({n_frames} кадров), static {len(interact) - n_ok} -> {out / "interact"}')


if __name__ == '__main__':
    main()
