"""restyle_gif — тёмная пара для растровой анимации (GIF): те же кадры, другая палитра (ENV-46).

Дополнение `figures/restyle.py` (векторные фигуры) для анимаций, у которых нет исходной фигуры
matplotlib: кадры уже нарисованы (в ноутбуке они были вставлены base64 в markdown-ячейку, генератора
в репозитории нет). Поэтому перекрашиваются не художники, а **таблицы цветов GIF**: данные кадров
(LZW), размеры, задержки, число повторов и прозрачность остаются байт-в-байт, меняются только RGB
в глобальной и локальных таблицах — «те же кадры, тот же сценарий».

Правила перекраски — те же роли, что в `restyle.py` (палитра тёмной темы `env/css/app.css`):
* белый холст → --bg (`#111418`);
* нейтральные «чернила» (текст, оси, деления, сетка, чёрные линии данных) — чёрное с плотностью
  a → --text (`#e8eaed`) с той же плотностью a на фоне --bg: new = (1 - a)·bg + a·text;
* цветные «чернила» (цвета данных) остаются авторскими: пиксель кадра — это цвет K с плотностью a
  на белом; в тёмной версии тот же K с той же плотностью a кладётся на --bg.

Плотность a цветного пикселя оценивается по направлению «чернил» d = white - pixel: ядро K семейства
(цвет данных с тем же оттенком и наибольшей силой) даёт a = <d, k> / <k, k>, k = white - K.
Семейства и ядра берутся из палитры самого файла, ничего не захардкожено.

Прозрачность и фон: у GIF 1-битная прозрачность, полупрозрачных заливок нет; тёмная версия —
непрозрачный холст --bg (как `l10_recursion-dark.gif`, reports/coder-ENV-13.md).

Запуск (только stdlib, без зависимостей):
    python figures/restyle_gif.py <file.gif> [<file.gif> ...]
Рядом с каждым файлом пишет `<stem>-light.gif` (копия исходного) и `<stem>-dark.gif`.
"""
import importlib.util
import math
import sys
from pathlib import Path


# Палитра — figures/palette.py (генерируется из design/tokens.json, VIS-01): те же значения, что в env/css/app.css.
# Импорт по пути — как в figures/fix_dark_svg.py: надёжно и в figures/runner.py (Docker: /work), и в тестах.
def _load_palette():
    spec = importlib.util.spec_from_file_location("figures_palette", Path(__file__).with_name("palette.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_palette = _load_palette()
DARK_TEXT = _palette.DARK_TEXT    # --text
DARK_BG = _palette.DARK_BG        # --bg

NEUTRAL_CHROMA = 16      # max - min ≤ 16 (из 255) — пиксель нейтральный (текст, оси, сетка)
CORE_CHROMA = 40         # цвет с max - min ≥ 40 участвует в поиске ядра семейства
HUE_GAP_DEG = 20.0       # окно оттенка: ядра ближе друг к другу на эту величину — одно семейство
CORE_TIE = 4             # разница насыщенности до 4 (из 255) — «одинаково насыщенные» кандидаты
MIN_INK = 0.03           # «чернил» меньше 3 % — это белый холст (шум квантования, края сглаживания)


def _rgb(color):
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


# ---------------------------------------------------------------- разбор GIF
def parse_gif(data):
    """Таблицы цветов GIF: [(смещение первой записи RGB, число записей)]. Проверяет структуру файла."""
    if data[:6] not in (b"GIF87a", b"GIF89a"):
        raise ValueError("не GIF")
    tables = []
    pos = 13                                          # заголовок (6) + дескриптор экрана (7)

    def subblocks(p):
        while data[p]:
            p += 1 + data[p]
        return p + 1

    packed = data[10]
    if packed & 0x80:                                   # глобальная таблица
        n = 2 << (packed & 7)
        tables.append((pos, n))
        pos += 3 * n
    end = None
    while pos < len(data):
        b = data[pos]
        if b == 0x3B:                                   # трейлер
            end = pos + 1
            break
        if b == 0x21:                                   # расширение: метка + подблоки
            pos = subblocks(pos + 2)
        elif b == 0x2C:                                 # дескриптор изображения
            ipacked = data[pos + 9]
            pos += 10
            if ipacked & 0x80:                          # локальная таблица
                n = 2 << (ipacked & 7)
                tables.append((pos, n))
                pos += 3 * n
            pos = subblocks(pos + 1)                    # LZW min code size + данные
        else:
            raise ValueError(f"неизвестный блок {b:#x} по смещению {pos}")
    if end != len(data):
        raise ValueError("файл обрезан или есть данные после трейлера")
    return tables


def palette(data):
    """Все записи таблиц цветов файла (с повторами между таблицами)."""
    out = []
    for off, n in parse_gif(data):
        out.extend(tuple(data[off + 3 * i: off + 3 * i + 3]) for i in range(n))
    return out


def skeleton(data):
    """Байты файла без таблиц цветов — «кадры и сценарий» без палитры (для сверки пары)."""
    out = bytearray()
    pos = 0
    for off, n in sorted(parse_gif(data)):
        out += data[pos:off]
        pos = off + 3 * n
    out += data[pos:]
    return bytes(out)


# ---------------------------------------------------------------- перекраска
def _ink(pixel):
    """Вектор «чернил» пикселя относительно белого холста."""
    return tuple(255 - v for v in pixel)


def _hue(d):
    """Оттенок вектора «чернил» d (градусы 0…360): формула HSV, применённая к d."""
    r, g, b = d
    return math.degrees(math.atan2(math.sqrt(3) * (g - b), 2 * r - g - b)) % 360.0


def families(colors):
    """Ядра семейств оттенка: [K…] — самый сильный цвет данных среди одинаково насыщенных своего оттенка.

    Кандидаты — цвета с насыщенностью (max - min) ≥ CORE_CHROMA. Ядро — локальный максимум насыщенности:
    в окне ±HUE_GAP_DEG нет цвета насыщеннее более чем на CORE_TIE. Соседние максимумы (в пределах окна)
    — одно семейство, его ядро — кандидат с наибольшей силой чернил. Так author's-цвет не подменяется
    ни своим светлым оттенком, ни тёмной кромкой сглаживания (те менее насыщены).
    """
    cands = sorted(set((_hue(_ink(c)), max(c) - min(c), sum(x * x for x in _ink(c)), c)
                       for c in colors if max(c) - min(c) >= CORE_CHROMA))
    peaks = []
    for i, (hue, chroma, strength, c) in enumerate(cands):
        rival = 0
        for j in range(len(cands)):                     # окно по кругу оттенков
            dist = abs(cands[j][0] - hue)
            if j != i and min(dist, 360.0 - dist) <= HUE_GAP_DEG:
                rival = max(rival, cands[j][1])
        if rival - chroma <= CORE_TIE:
            peaks.append((hue, strength, c))
    groups = []
    for hue, strength, c in peaks:
        if groups and hue - groups[-1][-1][0] < HUE_GAP_DEG:
            groups[-1].append((hue, strength, c))
        else:
            groups.append([(hue, strength, c)])
    if len(groups) > 1 and groups[0][0][0] + 360.0 - groups[-1][-1][0] < HUE_GAP_DEG:
        groups[0] = groups.pop() + groups[0]            # круг оттенков замыкается через 0°/360°
    return [max(g, key=lambda t: t[1])[2] for g in groups]


def _mix(bg, ink, a):
    return tuple(int(round(b + (i - b) * a)) for b, i in zip(bg, ink))


def _hue_distance(h1, h2):
    return min(abs(h1 - h2), 360.0 - abs(h1 - h2))


def recolor(colors, bg=DARK_BG, text=DARK_TEXT):
    """{цвет таблицы: цвет тёмной версии} для цветов `colors` (RGB-кортежи)."""
    bg, text = _rgb(bg), _rgb(text)
    core_hues = [(_hue(_ink(k)), k) for k in families(colors)]
    out = {}
    for c in sorted(set(colors)):
        ink = 1 - sum(c) / (3 * 255)                    # доля чёрного в пикселе
        if min(c) >= 250 or ink < MIN_INK:
            out[c] = bg
        elif not core_hues or max(c) - min(c) <= NEUTRAL_CHROMA:
            out[c] = _mix(bg, text, ink)                 # нейтральные чернила
        else:
            d = _ink(c)
            hue = _hue(d)
            core = min(core_hues, key=lambda hk: _hue_distance(hue, hk[0]))[1]
            k = _ink(core)
            a = sum(x * y for x, y in zip(d, k)) / sum(x * x for x in k)
            if a < MIN_INK:
                out[c] = bg
            elif a <= 1.0:
                out[c] = _mix(bg, core, a)               # цвет данных с той же плотностью на --bg
            else:                                       # темнее ядра (наложение на текст): светлеет к --text
                out[c] = _mix(core, text, min(a - 1.0, 1.0))
    return out


def restyle_gif(data, bg=DARK_BG, text=DARK_TEXT):
    """Тёмная версия GIF: байты файла те же, кроме RGB в таблицах цветов."""
    mapping = recolor(palette(data), bg, text)
    out = bytearray(data)
    for off, n in parse_gif(data):
        for i in range(n):
            out[off + 3 * i: off + 3 * i + 3] = bytes(mapping[tuple(data[off + 3 * i: off + 3 * i + 3])])
    return bytes(out)


def main(argv):
    if not argv:
        raise SystemExit("использование: python figures/restyle_gif.py <file.gif> [...]")
    for name in argv:
        src = Path(name)
        data = src.read_bytes()
        dark = restyle_gif(data)
        assert skeleton(dark) == skeleton(data) and len(dark) == len(data)
        src.with_name(src.stem + "-light.gif").write_bytes(data)
        src.with_name(src.stem + "-dark.gif").write_bytes(dark)
        cores = ["#%02x%02x%02x" % k for k in families(palette(data))]
        print(f"{src.name}: {len(data)} байт, {len(set(palette(data)))} цветов, ядра: {', '.join(cores)}")


if __name__ == "__main__":
    main(sys.argv[1:])
