"""figures/viz/build_preview.py — просмотровый макет фигур (только stdlib, без JS и сети).

Собирает `figures/viz/preview.html`: по паре `<img>` light/dark на каждую статичную фигуру пакета
01/02/04/05 (VIS-08a) и пилотных лекций 06/07/09 (по `figures/<slug>/manifest.json`; PNG-heavy
`TwqqpRb125sI` — пара PNG), с подписью `слаг · cell · aspect` (`aspect = viewBox_width /
viewBox_height` для SVG, ширина/высота IHDR для PNG).
Ссылки относительные (`../l06/<cell>-light.svg`), страница офлайн, без внешних URL и без скриптов.
Генератор детерминирован: порядок слагов и фигур — из манифестов, время/случайность не используются.
"""
import html
import json
import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIG = ROOT / 'figures'
OUT_DIR = FIG / 'viz'
OUT = OUT_DIR / 'preview.html'
PACKAGE = ('l01', 'l02', 'l04', 'l05')   # VIS-08a: пакет раскатки
PILOT = ('l06', 'l07', 'l09')

VIEWBOX_RX = re.compile(r'viewBox="([^"]+)"')
PNG_SIG = b'\x89PNG\r\n\x1a\n'


def figure_aspect(path):
    """aspect фигуры: viewBox width/height для SVG, IHDR width/height для PNG; None — не распознано."""
    if path.suffix.lower() == '.svg':
        match = VIEWBOX_RX.search(path.read_text(encoding='utf-8'))
        if not match:
            return None
        parts = match.group(1).replace(',', ' ').split()
        if len(parts) != 4:
            return None
        try:
            width, height = float(parts[2]), float(parts[3])
        except ValueError:
            return None
    else:
        head = path.read_bytes()[:24]
        if len(head) < 24 or head[:8] != PNG_SIG:
            return None
        width, height = struct.unpack('>II', head[16:24])
    return width / height if height else None


def load_pilot():
    """[(slug, lesson, figures)] по манифестам пакета (PACKAGE) и пилота (PILOT) в порядке слагов."""
    out = []
    for slug in PACKAGE + PILOT:
        manifest = json.loads((FIG / slug / 'manifest.json').read_text(encoding='utf-8'))
        out.append((slug, manifest.get('lesson') or '', manifest.get('figures') or []))
    return out


def render():
    """HTML-текст макета (детерминированный: без времени, случайности и абсолютных путей)."""
    sections = []
    pairs = 0
    svg_pairs = 0
    for slug, lesson, figures in load_pilot():
        cards = []
        for fig in figures:
            if Path(fig['light']).suffix.lower() == '.svg':
                svg_pairs += 1
            cell = fig['cell']
            light = f'../{slug}/{fig["light"]}'
            dark = f'../{slug}/{fig["dark"]}'
            aspect = figure_aspect(FIG / slug / fig['light'])
            aspect_text = f'{aspect:.2f}' if aspect is not None else '—'
            caption = html.escape(f'{slug} · {cell} · aspect {aspect_text}')
            alt_light = html.escape(f'{slug} · {cell} · light')
            alt_dark = html.escape(f'{slug} · {cell} · dark')
            cards.append(
                '<figure class="card">\n'
                '<div class="pair">\n'
                f'<img src="{html.escape(light)}" alt="{alt_light}" loading="lazy">\n'
                f'<img src="{html.escape(dark)}" alt="{alt_dark}" loading="lazy">\n'
                '</div>\n'
                f'<figcaption>{caption}</figcaption>\n'
                '</figure>'
            )
            pairs += 1
        sections.append(
            f'<section id="{html.escape(slug)}">\n'
            f'<h2>{html.escape(slug)} — {html.escape(lesson)}</h2>\n'
            + '\n'.join(cards)
            + '\n</section>'
        )
    body = '\n'.join(sections)
    return f'''<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<title>VIS-08a — фигуры 01/02/04/05 и пилота 06/07/09: пары light/dark</title>
<style>
body {{ font-family: system-ui, sans-serif; margin: 24px; background: #ffffff; color: #1f2328; }}
h1 {{ font-size: 20px; }}
h2 {{ font-size: 16px; margin-top: 32px; border-top: 1px solid #d0d7de; padding-top: 16px; }}
.card {{ margin: 16px 0 24px; }}
.pair {{ display: flex; gap: 12px; flex-wrap: wrap; align-items: flex-start; }}
.pair img {{ max-width: 480px; width: 100%; height: auto; border: 1px solid #d0d7de; }}
figcaption {{ font-size: 12px; color: #57606a; margin-top: 4px; font-family: ui-monospace, monospace; }}
.note {{ font-size: 13px; color: #57606a; }}
</style>
</head>
<body>
<h1>VIS-08a — фигуры 01/02/04/05 и пилота 06/07/09: пары light/dark</h1>
<p class="note">Статичные фигуры пакета 01/02/04/05 и пилотных лекций 06/07/09 по манифестам: {pairs} пар light/dark
({svg_pairs} SVG-пар + {pairs - svg_pairs} PNG-пар). Файлы открываются относительно figures/viz/; страница
офлайн, без внешних URL и без скриптов. Пересборка: <code>python figures/viz/build_preview.py</code>.</p>
{body}
</body>
</html>
'''


def main():
    text = render()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding='utf-8', newline='\n')
    pairs = sum(len(figures) for _, _, figures in load_pilot())
    print(f'{OUT.relative_to(ROOT).as_posix()}: {len(text.encode("utf-8"))} байт, {pairs} пар light/dark')


if __name__ == '__main__':
    main()
