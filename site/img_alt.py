"""Осмысленный alt у растровых выводов ноутбуков на сайте (задача V1, ADR 0030).

nbconvert/mkdocs-jupyter ставит у `<img>` внутри `div.jp-RenderedImage` заглушку
«No description has been provided for this image». Хук `on_post_page` заменяет её
alt-текстом из абзаца после ячейки (иначе из ближайшего заголовка).

На верхнем уровне только stdlib: модуль импортируется в окружении без mkdocs.
"""
import html
import json
import re

STUB = 'No description has been provided for this image'

_PRIORITY = ['application/vnd.jupyter.widget-view+json', 'application/javascript', 'text/html',
             'text/markdown', 'image/svg+xml', 'text/vnd.mermaid', 'text/latex',
             'image/png', 'image/jpeg', 'text/plain']

_SYMBOLS = {
    'alpha': 'α', 'beta': 'β', 'gamma': 'γ', 'delta': 'δ', 'Delta': 'Δ', 'epsilon': 'ε',
    'varepsilon': 'ε', 'theta': 'θ', 'lambda': 'λ', 'mu': 'μ', 'pi': 'π', 'rho': 'ρ',
    'sigma': 'σ', 'Sigma': 'Σ', 'tau': 'τ', 'phi': 'φ', 'varphi': 'φ', 'chi': 'χ', 'omega': 'ω',
    'le': '≤', 'leq': '≤', 'ge': '≥', 'geq': '≥', 'ne': '≠', 'neq': '≠', 'approx': '≈',
    'sim': '~', 'cdot': '·', 'times': '×', 'pm': '±', 'infty': '∞', 'to': '→',
    'rightarrow': '→', 'in': '∈', 'sqrt': '√', 'sum': 'Σ', 'ldots': '…', 'dots': '…',
}
_WRAP = re.compile(r'\\(?:text|mathrm|operatorname|mathbb|hat|bar|widehat|tilde)\s*\{([^{}]*)\}')
_SENT = re.compile(r'(?<=[.!?…])\s+(?=[«"(A-ZА-ЯЁ])')
_HEAD = re.compile(r'^#{1,6}\s+(.*)$', re.M)
_SKIP_START = ('#', '|', '<', '$$', '```', '![')


def _math(m):
    s = _WRAP.sub(r'\1', m.group(1))
    s = re.sub(r'\\[,;! ]', ' ', s)
    s = re.sub(r'\\([A-Za-z]+)', lambda c: _SYMBOLS.get(c.group(1), ''), s)
    s = s.replace('\\', '')
    return re.sub(r'[{}^_$]', '', s)


def clean_text(md: str) -> str:
    """Markdown/LaTeX -> простой текст для alt."""
    t = re.sub(r'\$\$.*?\$\$', ' ', md, flags=re.S)
    t = re.sub(r'\$([^$]*)\$', _math, t)
    t = re.sub(r'!\[([^\]]*)\]\([^)]*\)', r'\1', t)
    t = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', t)
    t = re.sub(r'<[^>]*>', '', t)
    t = re.sub(r'\*\*|__|\*|`|~~', '', t)
    t = re.sub(r'^[ \t]*>+', '', t, flags=re.M)
    t = re.sub(r'^[ \t]*(?:[-*]|\d+\.)[ \t]+', '', t, flags=re.M)
    t = t.replace('\\', '').replace('>', 'больше').replace('<', 'меньше')
    return re.sub(r'\s+', ' ', t).strip()


def _src(cell):
    s = cell.get('source', '')
    return ''.join(s) if isinstance(s, list) else s


def _raster_count(cell):
    n = 0
    for o in cell.get('outputs', []):
        if o.get('output_type') not in ('display_data', 'execute_result'):
            continue
        data = o.get('data', {})
        first = next((k for k in _PRIORITY if k in data), None)
        if first in ('image/png', 'image/jpeg'):
            n += 1
    return n


def _paragraph_alt(cells, i):
    for c in cells[i + 1:]:
        if c.get('cell_type') == 'markdown':
            s = _src(c).strip()
            if not s or s.startswith('<details'):
                continue
            para = re.split(r'\n\s*\n', s, maxsplit=1)[0]
            if para.startswith(_SKIP_START) or re.fullmatch(r'\s*([-_*])\1{2,}\s*', para):
                return None
            t = clean_text(para)
            parts = _SENT.split(t)
            first = parts[0]
            if len(first) < 20:
                first = ' '.join(parts[:2])
            if len(re.findall(r'[A-Za-zА-Яа-яЁё]', first)) < 3:
                return None
            return first
        return None
    return None


def _heading_alt(cells, i):
    h = ''
    for c in cells[:i]:
        if c.get('cell_type') == 'markdown':
            found = _HEAD.findall(_src(c))
            if found:
                h = found[-1]
    h = re.sub(r'\{[^{}]*\}', '', h)
    return 'Рисунок: ' + clean_text(h)


def _shorten(alt):
    if len(alt) <= 150:
        return alt
    cut = alt[:149]
    if ' ' in cut:
        cut = cut.rsplit(' ', 1)[0]
    return cut.rstrip(',;:—- ') + '…'


def figure_alts(cells):
    """alt для каждого растрового вывода по порядку (ячейки, затем outputs)."""
    res = []
    for i, c in enumerate(cells):
        if c.get('cell_type') != 'code':
            continue
        n = _raster_count(c)
        if n == 0:
            continue
        alt = _shorten(_paragraph_alt(cells, i) or _heading_alt(cells, i))
        for k in range(1, n + 1):
            res.append(alt + (f' (рисунок {k} из {n})' if n > 1 else ''))
    return res


_OUT = re.compile(r'<div\b[^>]*\bclass="jp-RenderedImage\b[^"]*"[^>]*>\s*(<img\b[^>]*>)')
_ALT = re.compile(r'\salt="([^"]*)"')


def add_alts(html_text: str, alts):
    """Ставит alt выводам jp-RenderedImage; число выводов должно совпасть с len(alts)."""
    found = list(_OUT.finditer(html_text))
    if len(found) != len(alts):
        raise ValueError(f'img_alt: выводов в HTML {len(found)}, alt в ноутбуке {len(alts)}')
    out, pos = [], 0
    for m, alt in zip(found, alts):
        s, e = m.span(1)
        tag = m.group(1)
        esc = html.escape(alt, quote=True)
        a = _ALT.search(tag)
        if a is None:
            tag = '<img' + f' alt="{esc}"' + tag[4:]
        else:
            cur = html.unescape(a.group(1)).strip()
            if cur == '' or cur == STUB:
                tag = tag[:a.start(1)] + esc + tag[a.end(1):]
        out.append(html_text[pos:s])
        out.append(tag)
        pos = e
    out.append(html_text[pos:])
    return ''.join(out)


def on_post_page(output, page, config):
    path = str(page.file.abs_src_path or '')
    if not path.endswith('.ipynb'):
        return output
    with open(path, encoding='utf-8') as f:
        nb = json.load(f)
    try:
        return add_alts(output, figure_alts(nb['cells']))
    except ValueError as e:
        from mkdocs.exceptions import PluginError
        raise PluginError(f'{path}: {e}') from e
