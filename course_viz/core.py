"""course_viz.core — стиль, типоразмеры D3, роли темы и сохранение пары light/dark.

Источник значений — design/tokens.json (палитра данных и роли тем) и figures/fonts/*.ttf;
формула кегля — из D3 (13 pt на 900 px ширины колонки). Объекты статистики не считаются:
только стиль, подписи, оси, легенда и сохранение.
"""
import re
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.colors import to_rgb
from matplotlib.text import Text

from ._tokens import FONTS_DIR, PALETTE_DATA, ROLES, THEMES, token_path

DATA_ROLES = ("h0", "h1", "target", "neutral")
THEME_ROLES = ("text", "muted", "border", "bg", "plate")
THEMES_ALLOWED = ("light", "dark")
FIG_SIZES = {
    "wide3": (9.0, 3.0),
    "wide2": (9.0, 4.5),
    "single": (9.0, 5.0),
    "square": (5.0, 5.0),
}
FONT_SIZE_KEYS = (
    "font.size", "axes.titlesize", "axes.labelsize", "xtick.labelsize",
    "ytick.labelsize", "legend.fontsize", "legend.title_fontsize", "figure.titlesize",
)
MIN_FONT_RATIO = 13.0
COLUMN_PX = 900.0
TOL = 0.005
_SVG_HASHSALT = "course-viz"
_STATE = {"theme": None}

# Роль темы -> точечный путь в tokens.json. Для светлой темы берём те же роли, что у mplstyle.light
# (текст, сетка, фон), а muted/plate — из палитры светлой темы; тёмные роли заданы картой roles.figure.dark.
_LIGHT_ROLE_PATH = {
    "text": "figure.light.text",
    "muted": "themes.light.muted",
    "border": "figure.light.grid",
    "bg": "figure.light.face",
    "plate": "themes.light.bg-soft",
}


def theme_color(theme, role):
    """Hex роли темы ('text'|'muted'|'border'|'bg'|'plate') по токенам; KeyError на чужую роль/тему."""
    if theme not in THEMES_ALLOWED:
        raise KeyError(theme)
    if role not in THEME_ROLES:
        raise KeyError(role)
    if theme == "light":
        return token_path(_LIGHT_ROLE_PATH[role])
    key = ROLES["figure.dark"][role]
    return THEMES["dark"][key]


def _mpl_theme_value(theme, key):
    """Значение mplstyle-ключа из roles['mplstyle.<тема>'] ('none' остаётся строкой)."""
    path = ROLES[f"mplstyle.{theme}"][key]
    if path == "none":
        return "none"
    if "." in path:
        return token_path(path)
    return THEMES[theme][path]


def _apply_font_size(width):
    """Кегль по правилу D3: pt = 13 * (width_in * 72) / 900."""
    size = MIN_FONT_RATIO * float(width) * 72.0 / COLUMN_PX
    for key in FONT_SIZE_KEYS:
        mpl.rcParams[key] = size
    return size


def setup(theme="light"):
    """Применяет глобальный стиль: Inter/JetBrains Mono, роли темы, D3-типоразмеры, цикл ролей данных.

    Идемпотентна; статистику не считает. Неизвестная тема — ValueError.
    """
    if theme not in THEMES_ALLOWED:
        raise ValueError(f"неизвестная тема {theme!r}: ожидается одна из {THEMES_ALLOWED}")
    for font_path in sorted(FONTS_DIR.glob("*.ttf")):
        font_manager.fontManager.addfont(str(font_path))
    mpl.rcParams["font.family"] = "Inter"
    mpl.rcParams["font.sans-serif"] = ["Inter", "DejaVu Sans"]
    mpl.rcParams["font.monospace"] = ["JetBrains Mono", "DejaVu Sans Mono"]
    mpl.rcParams["mathtext.fontset"] = "custom"
    mpl.rcParams["mathtext.rm"] = "Inter"
    mpl.rcParams["mathtext.it"] = "Inter"
    mpl.rcParams["mathtext.bf"] = "Inter:bold"
    mpl.rcParams["mathtext.sf"] = "Inter"
    mpl.rcParams["mathtext.tt"] = "JetBrains Mono"
    mpl.rcParams["mathtext.cal"] = "Inter"
    mpl.rcParams["mathtext.fallback"] = "None"
    for key in ROLES[f"mplstyle.{theme}"]:
        mpl.rcParams[key] = _mpl_theme_value(theme, key)
    mpl.rcParams["legend.edgecolor"] = theme_color(theme, "border")
    mpl.rcParams["axes.prop_cycle"] = mpl.cycler(
        color=[PALETTE_DATA[role] for role in DATA_ROLES]
    )
    mpl.rcParams["svg.fonttype"] = "none"
    mpl.rcParams["svg.hashsalt"] = _SVG_HASHSALT
    mpl.rcParams["figure.figsize"] = list(FIG_SIZES["single"])
    _apply_font_size(FIG_SIZES["single"][0])
    _STATE["theme"] = theme
    return theme


def _ensure_setup():
    if _STATE["theme"] is None:
        setup("light")


def fig(kind="single"):
    """Фигура типоразмера D3: 'wide3' 9x3, 'wide2' 9x4.5, 'single' 9x5, 'square' 5x5. Возвращает (Figure, Axes)."""
    _ensure_setup()
    if kind not in FIG_SIZES:
        raise KeyError(kind)
    width, height = FIG_SIZES[kind]
    _apply_font_size(width)
    figure, ax = plt.subplots(figsize=(width, height))
    return figure, ax


def color(role):
    """Семантический hex из токенов: h0/h1/target/neutral или роль темы text/muted/border/bg/plate.

    Неизвестная роль — KeyError.
    """
    _ensure_setup()
    if role in PALETTE_DATA:
        return PALETTE_DATA[role]
    if role in THEME_ROLES:
        return theme_color(_STATE["theme"], role)
    raise KeyError(role)


def title_takeaway(ax, text, **kw):
    """Заголовок-вывод (вывод, а не описание) через ax.set_title."""
    kw.setdefault("loc", "left")
    kw.setdefault("color", color("text"))
    kw.setdefault("fontweight", "semibold")
    ax.set_title(text, **kw)
    return ax.title


def stamp_assumption(ax, text, **kw):
    """Печать допущения: сдержанная подпись мелким текстом вне данных (низ, слева)."""
    size = kw.pop("fontsize", mpl.rcParams["font.size"] * 0.85)
    y = kw.pop("y", -0.18)
    kw.setdefault("transform", ax.transAxes)
    kw.setdefault("ha", "left")
    kw.setdefault("va", "top")
    kw.setdefault("color", color("muted"))
    return ax.text(0.0, y, text, fontsize=size, **kw)


def log_axis(ax, which="x", ticks=None):
    """Лог-шкала с пометкой '(лог. шкала)' в подписи оси и отключёнными минорными делениями."""
    which = str(which).lower()
    if which not in ("x", "y", "both"):
        raise ValueError(f"which должно быть x/y/both, получено {which!r}")
    suffix = " (лог. шкала)"
    if which in ("x", "both"):
        ax.set_xscale("log")
        label = ax.get_xlabel() or ""
        if "лог. шкала" not in label:
            ax.set_xlabel((label + suffix).strip())
        if ticks is not None:
            ax.set_xticks(ticks)
    if which in ("y", "both"):
        ax.set_yscale("log")
        label = ax.get_ylabel() or ""
        if "лог. шкала" not in label:
            ax.set_ylabel((label + suffix).strip())
        if ticks is not None:
            ax.set_yticks(ticks)
    ax.minorticks_off()
    return ax


def legend_outside(ax_or_fig, **kw):
    """Легенда вне области данных (bbox_to_anchor справа от осей/фигуры)."""
    kw.setdefault("loc", "upper left")
    kw.setdefault("bbox_to_anchor", (1.01, 1.0))
    kw.setdefault("frameon", False)
    kw.setdefault("borderaxespad", 0.0)
    return ax_or_fig.legend(**kw)


def _svg_viewbox_width(text):
    match = re.search(r'viewBox="([^"]+)"', text)
    if not match:
        return None
    parts = match.group(1).replace(",", " ").split()
    if len(parts) != 4:
        return None
    try:
        return float(parts[2])
    except ValueError:
        return None


def _svg_font_ratio(path):
    """Максимальный кегль в колонке 900 px: max font-size * 900 / viewBox_width."""
    text = Path(path).read_text(encoding="utf-8")
    width = _svg_viewbox_width(text)
    sizes = [float(x) for x in re.findall(r"font-size:\s*([0-9.]+)px", text)]
    if not sizes or not width or width <= 0:
        return None
    return max(sizes) * COLUMN_PX / width


def _save_figure(figure, path, fmt, light_face=None):
    kwargs = {"format": fmt, "bbox_inches": "tight"}
    if light_face is None:
        kwargs["transparent"] = True
    else:
        kwargs["facecolor"] = light_face
        kwargs["edgecolor"] = "none"
    if fmt == "svg":
        kwargs["metadata"] = {"Date": None}
    figure.savefig(path, **kwargs)


def _enforce_min_font(figure, path):
    """VIS-6: max font-size * 900 / viewBox_width >= 13; иначе масштабирует тексты и пересохраняет."""
    ratio = _svg_font_ratio(path)
    for _ in range(8):
        if ratio is None or ratio >= MIN_FONT_RATIO:
            return ratio
        factor = MIN_FONT_RATIO / ratio * 1.002
        for text in figure.findobj(Text):
            try:
                size = text.get_fontsize()
            except Exception:
                continue
            if size and size > 0:
                text.set_fontsize(size * factor)
        _save_figure(figure, Path(path), "svg", light_face=theme_color("light", "bg"))
        ratio = _svg_font_ratio(path)
    return ratio


def _rgb_tuple(value):
    try:
        return tuple(float(v) for v in to_rgb(value))
    except (ValueError, TypeError):
        return None


def _role_map(src_theme, dst_theme):
    pairs = []
    for role in THEME_ROLES:
        src = _rgb_tuple(theme_color(src_theme, role))
        if src is not None:
            pairs.append((src, theme_color(dst_theme, role)))
    return pairs


def _map_color(value, mapping):
    rgb = _rgb_tuple(value)
    if rgb is None:
        return value
    for src, dst in mapping:
        if all(abs(rgb[i] - src[i]) <= TOL for i in range(3)):
            return dst
    return value


def _map_array(values, mapping):
    arr = np.asarray(values, dtype=float)
    if arr.size == 0:
        return values
    shape = arr.shape
    flat = arr.reshape(-1, arr.shape[-1]) if arr.ndim > 1 else arr.reshape(1, -1)
    out = flat.copy()
    for row in out:
        if row.size < 3:
            continue
        rgb = _rgb_tuple(_map_color(tuple(row[:3]), mapping))
        if rgb is not None:
            row[:3] = rgb
    return out.reshape(shape)


def _recolor_collection(coll, mapping):
    try:
        face = coll.get_facecolor()
    except (AttributeError, TypeError):
        face = None
    if face is not None and np.asarray(face, dtype=object).size:
        new_face = _map_array(face, mapping)
        if not np.allclose(np.asarray(new_face, dtype=float), np.asarray(face, dtype=float)):
            try:
                coll.set_facecolor(new_face)
            except (AttributeError, TypeError):
                pass
    try:
        edge = coll.get_edgecolor()
    except (AttributeError, TypeError):
        edge = None
    if edge is not None and np.asarray(edge, dtype=object).size:
        new_edge = _map_array(edge, mapping)
        if not np.allclose(np.asarray(new_edge, dtype=float), np.asarray(edge, dtype=float)):
            try:
                coll.set_edgecolor(new_edge)
            except (AttributeError, TypeError):
                pass


def _recolor_legend(legend, mapping, text_color, border_color):
    frame = legend.get_frame()
    frame.set_facecolor("none")
    frame.set_edgecolor(border_color)
    for text in [legend.get_title()] + list(legend.get_texts()):
        text.set_color(text_color)
    handles = getattr(legend, "legend_handles", None) or getattr(legend, "legendHandles", [])
    for handle in handles:
        if isinstance(handle, mpl.lines.Line2D):
            handle.set_color(_map_color(handle.get_color(), mapping))
            mfc = handle.get_markerfacecolor()
            if mfc not in ("auto", "none", None):
                handle.set_markerfacecolor(_map_color(mfc, mapping))
            mec = handle.get_markeredgecolor()
            if mec not in ("auto", "none", None):
                handle.set_markeredgecolor(_map_color(mec, mapping))
        elif isinstance(handle, mpl.patches.Patch):
            handle.set_facecolor(_map_color(handle.get_facecolor(), mapping))
            handle.set_edgecolor(_map_color(handle.get_edgecolor(), mapping))
        elif isinstance(handle, mpl.collections.Collection):
            _recolor_collection(handle, mapping)


def _recolor_figure(figure, src_theme, dst_theme):
    """Перекрашивает роли темы (данные не трогает); фон целевой темы — из токенов ('none' у тёмной)."""
    mapping = _role_map(src_theme, dst_theme)
    text_color = theme_color(dst_theme, "text")
    muted_color = theme_color(dst_theme, "muted")
    tick_color = _mpl_theme_value(dst_theme, "xtick.color")
    axis_color = _mpl_theme_value(dst_theme, "axes.edgecolor")
    grid_color = _mpl_theme_value(dst_theme, "grid.color")
    plate_color = theme_color(dst_theme, "plate")
    border_color = theme_color(dst_theme, "border")
    face = _mpl_theme_value(dst_theme, "axes.facecolor")
    figure.patch.set_facecolor(face)
    figure.patch.set_edgecolor("none")
    for ax in figure.axes:
        ax.patch.set_facecolor(face)
        ax.patch.set_edgecolor("none")
        for title in (ax.title, getattr(ax, "_left_title", None), getattr(ax, "_right_title", None)):
            if title is not None:
                title.set_color(text_color)
        if ax.xaxis.label is not None:
            ax.xaxis.label.set_color(text_color)
        if ax.yaxis.label is not None:
            ax.yaxis.label.set_color(text_color)
        ax.tick_params(colors=tick_color, labelcolor=tick_color, which="both")
        for spine in ax.spines.values():
            spine.set_color(axis_color)
        for gridline in list(ax.get_xgridlines()) + list(ax.get_ygridlines()):
            if gridline.get_visible():
                gridline.set_color(grid_color)
        for text in ax.texts:
            text.set_color(_map_color(text.get_color(), mapping))
            patch = text.get_bbox_patch()
            if patch is not None:
                patch.set_facecolor(plate_color)
                patch.set_edgecolor("none")
        for line in ax.lines:
            line.set_color(_map_color(line.get_color(), mapping))
            mfc = line.get_markerfacecolor()
            if mfc not in ("auto", "none", None):
                line.set_markerfacecolor(_map_color(mfc, mapping))
            mec = line.get_markeredgecolor()
            if mec not in ("auto", "none", None):
                line.set_markeredgecolor(_map_color(mec, mapping))
        for patch in ax.patches:
            patch.set_facecolor(_map_color(patch.get_facecolor(), mapping))
            patch.set_edgecolor(_map_color(patch.get_edgecolor(), mapping))
        for coll in ax.collections:
            _recolor_collection(coll, mapping)
        legend = ax.get_legend()
        if legend is not None:
            _recolor_legend(legend, mapping, text_color, border_color)
    for text in figure.texts:
        text.set_color(_map_color(text.get_color(), mapping))
        patch = text.get_bbox_patch()
        if patch is not None:
            patch.set_facecolor(plate_color)
            patch.set_edgecolor("none")
    for legend in figure.legends:
        _recolor_legend(legend, mapping, text_color, border_color)
    return figure


def save_pair(fig, stem, formats=("svg",)):
    """Сохраняет пару <stem>-light.<fmt> (светлая, белый фон) и <stem>-dark.<fmt> (тёмная, прозрачный фон).

    Одна и та же фигура: сначала светлая, затем перекрашиваются только роли темы (данные не трогаются).
    Пост-проход для SVG — кегль >= 13 px в колонке 900 px (правило VIS-6). Возвращает список путей.
    """
    _ensure_setup()
    stem = Path(stem)
    stem.parent.mkdir(parents=True, exist_ok=True)
    if _STATE["theme"] == "dark":
        _recolor_figure(fig, "dark", "light")
        _STATE["theme"] = "light"
    light_bg = theme_color("light", "bg")
    paths = []
    for fmt in formats:
        light_path = Path(f"{stem}-light.{fmt}")
        _save_figure(fig, light_path, fmt, light_face=light_bg)
        if fmt == "svg":
            _enforce_min_font(fig, light_path)
        paths.append(light_path)
    _recolor_figure(fig, "light", "dark")
    for fmt in formats:
        dark_path = Path(f"{stem}-dark.{fmt}")
        _save_figure(fig, dark_path, fmt, light_face=None)
        paths.append(dark_path)
    return paths
