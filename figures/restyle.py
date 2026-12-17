"""restyle — перекраска темы matplotlib-фигуры в тёмную палитру «Лектория» (ADR 0036 D2).

Одна палитра на всё: тёмные значения равны переменным `env/css/app.css`
(`:root[data-theme="dark"]`). Заменяются *роли темы* — фон фигуры и осей, оси,
деления, подписи, заголовок, сетка, рамка легенды. Цвета данных (линии, заливки,
цветовые карты) остаются авторскими: у данных перекрашивается только «чёрный»
цвет ролей (текст по умолчанию, контуры, края маркеров), белый фон делается
прозрачным.

Подписи и легенды (ENV-28): цвет текста «роли темы» — чёрный или равный
текущему `rcParams['text.color']` (стиль seaborn даёт #262626), с точностью до округления канала
(`_TOL`, ENV-28c) — становится --text; заданный автором цвет (тёмно-серые #222222/#333333 на светлых
схемах, белый на вершине графа, GRAY, красный) не трогается. Подложка
подписи (`bbox` у `ax.text`/`annotate`/`fig.text`) вместо авторской белой — --bg-soft
без рамки: светлая плашка на тёмной странице пропадает, а подпись по-прежнему
изолирована от линий данных. Кадр легенды (осей и фигуры) прозрачный, подписи — --text.

Роли и значения — как в тёмной теме plotly (ENV-06 G.1): заголовок/подписи/легенда
— --text, деления и оси — --muted, сетка — --border, подложка подписи — --bg-soft.
"""

import importlib.util
from pathlib import Path

import numpy as np
import matplotlib as mpl


def _load_palette():
    """Палитра фигур — `figures/palette.py` (генерируется из `design/tokens.json`, VIS-01): импорт по пути через
    importlib — так же надёжно в `figures/runner.py` (Docker монтирует репозиторий в /work) и в тестах,
    грузящих модуль по файлу."""
    spec = importlib.util.spec_from_file_location("figures_palette", Path(__file__).with_name("palette.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# Тёмная палитра — переменные env/css/app.css, :root[data-theme="dark"] (значения — в design/tokens.json).
_palette = _load_palette()
DARK_TEXT = _palette.DARK_TEXT     # --text
DARK_MUTED = _palette.DARK_MUTED   # --muted
DARK_BORDER = _palette.DARK_BORDER  # --border
DARK_PLATE = _palette.DARK_PLATE   # --bg-soft (подложка подписи)

# Допуск сравнения цветов — чуть больше одного шага квантования канала SVG (1/255 ≈ 0.0039): сильнее
# ролевой цвет от своего значения отличается только округлением float → hex, поэтому ±1 шаг — предел.
# ENV-28c: допуск 0.02 (±5 шагов) накрывал авторский #222222 (4 шага от #262626) — заголовки на
# пастельных схемах л03 становились светлым текстом на светлом; #333333 не накрывал и раньше.
# То же значение и тот же критерий — в figures/fix_dark_svg.py (сверяется tests/test_ENV28.py).
_TOL = 0.005


def _rgb(color):
    """(r, g, b) как numpy-массив; None, если цвет не распознан ('none' и т. п.)."""
    try:
        return np.asarray(mpl.colors.to_rgb(color), dtype=float)
    except (ValueError, TypeError):
        return None


def _near(color, target):
    c = _rgb(color)
    if c is None:
        return False
    t = _rgb(target)
    return bool(np.all(np.abs(c - t) <= _TOL))


def _is_black(color):
    return _near(color, "black")


def _is_theme_text(color):
    """Цвет подписи — роль темы, а не данных: чёрный или равный `rcParams['text.color']` (допуск `_TOL`).

    Второе условие ловит #262626 — цвет текста стиля seaborn, которым создаются подписи без
    явного цвета (легенды, аннотации, suptitle); от чёрного его допуск не отличает. Допуск узкий
    (ENV-28c): авторские тёмно-серые #222222 и #333333 (светлые схемы л03) ролевыми не считаются.
    """
    if _is_black(color):
        return True
    c, d = _rgb(color), _rgb(mpl.rcParams.get("text.color"))
    return c is not None and d is not None and bool(np.all(np.abs(c - d) <= _TOL))


def _restyle_text(t):
    """Подпись: подложка (bbox) — --bg-soft без рамки вместо авторской белой; цвет роли темы — --text."""
    patch = t.get_bbox_patch()
    if patch is not None:
        patch.set_facecolor(DARK_PLATE)
        patch.set_edgecolor("none")
    if _is_theme_text(t.get_color()):
        t.set_color(DARK_TEXT)


def _restyle_legend(leg):
    """Легенда: прозрачный кадр, подписи и заголовок роли темы — --text, чёрные края маркеров — muted."""
    frame = leg.get_frame()
    frame.set_facecolor("none")
    frame.set_edgecolor(DARK_BORDER)
    for t in [leg.get_title()] + list(leg.get_texts()):
        if _is_theme_text(t.get_color()):
            t.set_color(DARK_TEXT)
    for h in leg.legend_handles:
        if isinstance(h, mpl.collections.Collection):
            _recolor_black_edges(h)
        elif isinstance(h, mpl.lines.Line2D):
            if _is_black(h.get_color()):
                h.set_color(DARK_MUTED)
        elif isinstance(h, mpl.patches.Patch):
            if _is_black(h.get_edgecolor()):
                h.set_edgecolor(DARK_MUTED)
            if _is_black(h.get_facecolor()):
                h.set_facecolor(DARK_MUTED)


def _recolor_black_edges(coll):
    """Контур/разброс: чёрные края → --muted; остальные (цвета данных) не трогаем.

    В matplotlib 3.10 `set_edgecolor` обновляет буфер, но не colorizer, по которому рендерится
    SVG; для контура (QuadContourSet) работает `set_color`, для разброса — `set_edgecolor`.
    """
    try:
        ec = np.asarray(coll.get_edgecolor(), dtype=float)
    except (TypeError, ValueError):
        return
    if ec.size == 0:
        return
    flat = ec.reshape(-1, ec.shape[-1]) if ec.ndim > 1 else ec.reshape(1, -1)
    black = _rgb("black")
    n_black = sum(1 for row in flat if row.size >= 3 and np.all(np.abs(row[:3] - black) <= _TOL))
    if n_black == 0:
        return
    is_contour = coll.__class__.__name__ in ("QuadContourSet", "ContourSet")
    if n_black == flat.shape[0]:
        if is_contour:
            coll.set_color(DARK_MUTED)
        else:
            coll.set_edgecolor(DARK_MUTED)
        return
    new = flat.copy()
    muted = _rgb(DARK_MUTED)
    for row in new:
        if row.size >= 3 and np.all(np.abs(row[:3] - black) <= _TOL):
            row[:3] = muted
            row[3] = 1.0
    if is_contour:
        coll.set_color(DARK_MUTED)
    else:
        coll.set_edgecolor(new.reshape(ec.shape))


def restyle_dark(fig):
    """Перекрашивает фигуру на месте под тёмную тему; фон становится прозрачным."""
    fig.patch.set_facecolor("none")
    fig.patch.set_edgecolor("none")

    for ax in fig.axes:
        ax.patch.set_facecolor("none")
        # Заголовок (центральный, левый `loc='left'`, правый) и подписи осей — тема.
        for title in (ax.title, getattr(ax, "_left_title", None), getattr(ax, "_right_title", None)):
            if title is not None:
                title.set_color(DARK_TEXT)
        if ax.xaxis.label is not None:
            ax.xaxis.label.set_color(DARK_TEXT)
        if ax.yaxis.label is not None:
            ax.yaxis.label.set_color(DARK_TEXT)
        # Деления и метки делений — приглушённые (как tickfont plotly-темы).
        ax.tick_params(colors=DARK_MUTED)
        # Оси — тема.
        for spine in ax.spines.values():
            spine.set_color(DARK_MUTED)
        # Сетка — как gridcolor темы (видимость и прозрачность не меняются).
        for gl in list(ax.get_xgridlines()) + list(ax.get_ygridlines()):
            if gl.get_visible():
                gl.set_color(DARK_BORDER)
        # Подписи и аннотации (значения на графике): подложка — --bg-soft, цвет роли темы — --text;
        # цветные (данные) не трогаем.
        for t in ax.texts:
            _restyle_text(t)
        # Линии: чёрные (вертикали/контуры «black») — приглушённые, цвета данных не трогаем.
        for ln in ax.lines:
            if _is_black(ln.get_color()):
                ln.set_color(DARK_MUTED)
        # Коллекции (contour, scatter, colorbar outline).
        for coll in ax.collections:
            _recolor_black_edges(coll)
        # Легенда осей.
        leg = ax.get_legend()
        if leg is not None:
            _restyle_legend(leg)
    # Тексты фигуры (suptitle, fig.text) и легенды фигуры (fig.legend) — те же правила.
    for t in fig.texts:
        _restyle_text(t)
    for leg in fig.legends:
        _restyle_legend(leg)
    return fig
