"""VIS-05 — машинный контроль фигур корпуса: отчёт `reports/viz-figures.json` по манифестам и SVG.

Постановка — specs/VIS-05.md. Инварианты:

  VIS-15  структурный + воспроизводимость  отчёт строится одной командой и покрывает все 23 занятия с фигурами
                                             (p5 исключён); totals.static_figures / totals.svg_files — из манифестов.
  VIS-16  контентный (fast, два JSON)      нарушения не растут против tests/fixtures/viz-figures-baseline.json
                                             по всем пяти критериям; детектор — мутант (завышение → красный).
  VIS-46  структурный + исполняемость (slow) генератор чистый; два прогона → байт-равный JSON; fingerprint =
                                             sha256 канонической сериализации sha256 фигур/кадров 24 манифестов.
  VIS-47  структурный                      конфиг `tests/viz-figures-config.json` — единственный источник порогов
                                             и исключений; литерал порога в коде теста ловится детектором.
  VIS-48  структурный                      разбор всех SVG — только `@pytest.mark.slow`, по одному тесту на слаг;
                                             быстрый набор не читает SVG.
  VIS-49  структурный                      границы диффа задачи ⊆ «Разрешённые пути», «Не входит» нет.

Кегль переиспользует правило VIS-6 (`tests/test_VIS02b.py::vis6_problems`), второй красный тест не добавляется.
Числа в отчёте — только из разбора файлов; пороги/исключения — из `tests/viz-figures-config.json`.
"""
import ast
import copy
import hashlib
import json
import re
import subprocess
from functools import lru_cache
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / 'figures'
COURSE = ROOT / '1. Дизайн и анализ экспериментов'
TOKENS = ROOT / 'design' / 'tokens.json'
CONFIG_PATH = ROOT / 'tests' / 'viz-figures-config.json'
BASELINE_PATH = ROOT / 'tests' / 'fixtures' / 'viz-figures-baseline.json'
REPORT_PATH = ROOT / 'reports' / 'viz-figures.json'
MODULE_PATH = Path(__file__).resolve()

SLUG_RX = re.compile(r'^(l\d{2}|p\d)$')
REPORT_COMMAND = 'python -m pytest tests/test_VIZ_figures.py -m slow -q'
SCHEMA = 1
CRITERIA = ('kegel', 'foreign_color', 'aspect_non_d3', 'duplicate_static_interact', 'missing_paragraph')
REQUIRED_LESSON_KEYS = ('static_figures', 'static_svg', 'kegel_violations', 'foreign_color_figures',
                        'aspect_non_d3', 'interact_sets', 'duplicate_static_interact', 'missing_paragraph')

# ---------------------------------------------------------------- манифесты, fingerprint, totals

def manifest_paths():
    """24 манифеста `figures/<slug>/manifest.json` в детерминированном порядке."""
    return sorted(p for p in FIG.glob('*/manifest.json') if SLUG_RX.fullmatch(p.parent.name))


def load_manifests():
    out = []
    for path in manifest_paths():
        m = json.loads(path.read_text(encoding='utf-8'))
        out.append((path.parent.name, path.parent, m))
    return out


MANIFEST_SLUGS = [p.parent.name for p in manifest_paths()]


def _frame_files(entry):
    for frame in entry.get('frames') or []:
        files = frame.get('files')
        if not files:
            continue
        if isinstance(files, list):
            for item in files:
                yield item
        else:
            yield files


def _suffix(item, key='light'):
    return Path(item.get(key) or '').suffix.lower()


def manifest_totals(manifests):
    """Totals только из манифестов (без чтения SVG): 206 записей figures, 33 interact, 1240 SVG."""
    totals = {
        'lessons_with_figures': 0, 'static_figures': 0, 'static_svg': 0, 'static_png_heavy': 0,
        'interact_sets': 0, 'interact_frames_svg': 0, 'interact_ref_svg': 0, 'svg_files': 0,
    }
    for slug, d, m in manifests:
        figures = m.get('figures') or []
        interact = m.get('interact') or []
        if figures or interact:
            totals['lessons_with_figures'] += 1
        totals['static_figures'] += len(figures)
        for f in figures:
            if _suffix(f) == '.svg':
                totals['static_svg'] += 1
            else:
                totals['static_png_heavy'] += 1
        totals['interact_sets'] += len(interact)
        for e in interact:
            if _suffix(e.get('ref') or {}) == '.svg':
                totals['interact_ref_svg'] += 1
            for item in _frame_files(e):
                if _suffix(item) == '.svg':
                    totals['interact_frames_svg'] += 1
    totals['svg_files'] = 2 * (totals['static_svg'] + totals['interact_frames_svg'] + totals['interact_ref_svg'])
    return totals


def manifest_items(manifests):
    """Канонический список sha256 фигур/кадров из манифестов (для fingerprint)."""
    items = []
    for slug, d, m in manifests:
        for f in m.get('figures') or []:
            items.append({'slug': slug, 'kind': 'figure', 'cell': f.get('cell'),
                          'light': f.get('light'), 'light_sha256': f.get('light_sha256'),
                          'dark': f.get('dark'), 'dark_sha256': f.get('dark_sha256')})
        for e in m.get('interact') or []:
            for item in _frame_files(e):
                items.append({'slug': slug, 'kind': 'frame', 'cell': e.get('cell'),
                              'light': item.get('light'), 'dark': item.get('dark'),
                              'sha256': item.get('sha256')})
            ref = e.get('ref') or {}
            if ref:
                items.append({'slug': slug, 'kind': 'ref', 'cell': e.get('cell'),
                              'light': ref.get('light'), 'dark': ref.get('dark'),
                              'sha256': ref.get('sha256')})
    return items


def fingerprint_of(manifests):
    payload = json.dumps(manifest_items(manifests), sort_keys=True, ensure_ascii=False, separators=(',', ':'))
    return hashlib.sha256(payload.encode('utf-8')).hexdigest()


def load_config():
    return json.loads(CONFIG_PATH.read_text(encoding='utf-8'))


def load_baseline():
    return json.loads(BASELINE_PATH.read_text(encoding='utf-8'))


def load_report():
    assert REPORT_PATH.is_file(), 'нет reports/viz-figures.json (VIS-15): пересоберите slow-командой'
    return json.loads(REPORT_PATH.read_text(encoding='utf-8'))


# ---------------------------------------------------------------- цвета

HEX_RX = re.compile(r'#[0-9a-fA-F]{6}\b')
RGB_RX = re.compile(r'rgba?\(\s*(\d+)[,\s]+(\d+)[,\s]+(\d+)')


def token_colors():
    acc = set()

    def walk(obj):
        if isinstance(obj, dict):
            for value in obj.values():
                walk(value)
        elif isinstance(obj, list):
            for value in obj:
                walk(value)
        elif isinstance(obj, str):
            acc.update(m.group(0).lower() for m in HEX_RX.finditer(obj))

    walk(json.loads(TOKENS.read_text(encoding='utf-8')))
    return acc


def allowed_colors(cfg, tokens=None):
    base = token_colors() if tokens is None else tokens
    allowed = {c.lower() for c in base}
    allowed.update(str(c).lower() for c in cfg.get('allowed_extra_colors') or [])
    return allowed


def _colors_in_text(text):
    out = {m.group(0).lower() for m in HEX_RX.finditer(text)}
    for m in RGB_RX.finditer(text):
        out.add('#%02x%02x%02x' % (int(m.group(1)), int(m.group(2)), int(m.group(3))))
    return out


def _achromatic(hex_color):
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return r == g == b


def foreign_colors_in_text(text, cfg, tokens=None):
    """«Чужие» цвета: хроматические (не серые) и не из tokens.json ∪ allowed_extra_colors."""
    allowed = allowed_colors(cfg, tokens)
    return sorted(c for c in _colors_in_text(text)
                  if not _achromatic(c) and c not in allowed)


# ---------------------------------------------------------------- SVG-метрики

VIEWBOX_RX = re.compile(r'viewBox="([^"]+)"')
FONT_SIZE_RX = re.compile(r'font-size:\s*([0-9.]+)px')


def viewbox(text):
    m = VIEWBOX_RX.search(text)
    if not m:
        return None
    parts = m.group(1).replace(',', ' ').split()
    if len(parts) != 4:
        return None
    try:
        return float(parts[2]), float(parts[3])
    except ValueError:
        return None


def _vis6_problems(rel, text):
    """VIS-6 (tests/test_VIS02b.py::vis6_problems) — правило кегля/шрифта переиспользуется, не дублируется."""
    from test_VIS02b import vis6_problems
    return vis6_problems(rel, text)


def kegel_violation(rel, text, cfg=None):
    """Кегль по правилу VIS-6: нарушения font-size/viewBox; пороги конфига сверяются с VIS-6 (kegel_config_problems)."""
    problems = _vis6_problems(rel, text)
    return any('font-size' in p or 'viewBox' in p for p in problems)


def kegel_config_problems(cfg):
    """Конфиг kegel_min_px/kegel_column_px согласован с действующим правилом VIS-6 (проба на синтетике)."""
    problems = []
    width = cfg['kegel_column_px']
    size = cfg['kegel_min_px']
    ok_svg = (f'<svg viewBox="0 0 {width} {width}">'
              f'<text style="font-size: {size}px; font-family: \'Inter\'">x</text></svg>')
    bad_svg = (f'<svg viewBox="0 0 {width} {width}">'
               f'<text style="font-size: {size - 0.01}px; font-family: \'Inter\'">x</text></svg>')
    if _vis6_problems('probe-ok-light.svg', ok_svg):
        problems.append(f'порог {size}px при колонке {width}px не проходит VIS-6: {_vis6_problems("probe", ok_svg)}')
    if not any('font-size' in p for p in _vis6_problems('probe-bad-light.svg', bad_svg)):
        problems.append(f'кегль чуть ниже {size}px при колонке {width}px не нарушает VIS-6')
    return problems


def aspect_of(text):
    wh = viewbox(text)
    if not wh or wh[1] <= 0:
        return None
    return wh[0] / wh[1]


def aspect_non_d3(aspect, cfg):
    """Нарушение D3: aspect вне допуска всех целей из конфига (None — нет/битый viewBox)."""
    if aspect is None:
        return True
    return all(abs(aspect - target) > cfg['aspect_tolerance'] for target in cfg['aspect_targets'])


# ---------------------------------------------------------------- токены <text> и дубли

TEXT_RX = re.compile(r'<text[^>]*>(.*?)</text>', re.S)
TAG_RX = re.compile(r'<[^>]+>')
TOKEN_RX = re.compile(r'[A-Za-zА-Яа-яЁё]{3,}')


def svg_tokens(text):
    toks = set()
    for m in TEXT_RX.finditer(text):
        inner = TAG_RX.sub(' ', m.group(1))
        toks.update(x.lower() for x in TOKEN_RX.findall(inner))
    return toks


def jaccard(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


# ---------------------------------------------------------------- ноутбуки: ячейки, абзац

def slug_of_dir(dirname):
    if dirname.startswith('П'):
        return 'p' + re.match(r'П(\d+)', dirname).group(1)
    return 'l' + re.match(r'(\d+)', dirname).group(1).zfill(2)


@lru_cache(maxsize=1)
def load_notebooks():
    out = {}
    for path in sorted(COURSE.glob('*/*.ipynb')):
        out[slug_of_dir(path.parent.name)] = json.loads(path.read_text(encoding='utf-8'))
    return out


def _cell_source(cell):
    s = cell.get('source', '')
    return ''.join(s) if isinstance(s, list) else s


def _cell_id(cell, idx):
    return (cell.get('metadata') or {}).get('id') or cell.get('id') or f'#{idx}'


def cell_index_map(cells):
    """cell-id → индекс: metadata.id/id, иначе `c<idx>`/`#<idx>` (манифесты используют c<idx>, ENV-58 — #idx)."""
    index = {}
    for i, cell in enumerate(cells):
        cid = (cell.get('metadata') or {}).get('id') or cell.get('id')
        if cid:
            index[cid] = i
    for i in range(len(cells)):
        index.setdefault(f'c{i}', i)
        index.setdefault(f'#{i}', i)
    return index


HEADING_RX = re.compile(r'^#{1,6}\s', re.M)
MD_TAG_RX = re.compile(r'<[^>]+>')


def _paragraph_text(markdown):
    lines = [ln for ln in markdown.splitlines() if not HEADING_RX.match(ln)]
    return re.sub(r'\s+', ' ', MD_TAG_RX.sub(' ', '\n'.join(lines))).strip()


def paragraph_present(markdown, cfg):
    """Эвристика абзаца «что показывает вывод»: сигнал из конфига или проза не короче paragraph_min_chars."""
    text = _paragraph_text(markdown)
    if not text:
        return False
    low = text.lower()
    if any(re.search(pattern, low) for pattern in cfg['paragraph_signal']):
        return True
    return len(text) >= cfg['paragraph_min_chars']


def _has_graphical_output(cell):
    for o in cell.get('outputs') or []:
        data = o.get('data') or {}
        if 'image/png' in data or 'application/vnd.plotly.v1+json' in data:
            return True
    return False


def _has_png_output(cell):
    return any('image/png' in (o.get('data') or {}) for o in cell.get('outputs') or [])


def _is_interact_source(source):
    return bool(re.search(r'(?<![\w.])interact(_manual)?\s*\(', source)) and \
        not re.search(r'^\s*def\s+interact', source, re.M)


def _first_markdown_after(cells, idx):
    for k in range(idx + 1, len(cells)):
        if cells[k].get('cell_type') == 'markdown':
            return k
    return None


def missing_paragraph_cells(slug, manifest, notebook, cfg):
    """VIS-16 (абзац): code-ячейки с выводом/регистрацией без поясняющего абзаца после; исключения — из конфига."""
    cells = (notebook or {}).get('cells') or []
    if not cells:
        return []
    index = cell_index_map(cells)
    exceptions = {index[e['cell']] for e in cfg['paragraph_exceptions']
                  if e.get('slug') == slug and e.get('cell') in index}
    refs = [e.get('cell') for e in (manifest.get('figures') or [])] + \
           [e.get('cell') for e in (manifest.get('interact') or [])]
    registered = {index[r] for r in refs if r in index}
    graphical = {i for i, c in enumerate(cells)
                 if c.get('cell_type') == 'code' and _has_graphical_output(c)}
    missing = []
    for i in sorted(registered | graphical):
        if i in exceptions:
            continue
        cell = cells[i]
        if cell.get('cell_type') != 'code':
            continue
        md_idx = _first_markdown_after(cells, i)
        markdown = _cell_source(cells[md_idx]) if md_idx is not None else ''
        if not paragraph_present(markdown, cfg):
            missing.append(_cell_id(cell, i))
    return missing


# ---------------------------------------------------------------- дубли B2 (литералы исходника; только отчёт)

LITERAL_RX = re.compile(r"""(?:f|r|rf|fr)?(['"])(.*?)(?<!\\)\1""", re.S)
WORD_RX = re.compile(r'[A-Za-zА-Яа-яЁё]')
DEF_RX = re.compile(r'^\s*def\s+([A-Za-z_]\w*)\s*\(', re.M)
CALL_RX = re.compile(r'(?<![\w.])([A-Za-z_]\w*)\s*\(')


def _literals(source):
    out = set()
    for m in LITERAL_RX.finditer(source):
        text = m.group(2)
        if len(text) >= 5 and len(WORD_RX.findall(text)) >= 4:
            out.add(re.sub(r'\s+', ' ', text.strip()))
    return out


def _resolved_literals(source, defs):
    lit = _literals(source)
    for name in set(CALL_RX.findall(source)):
        if name in defs:
            lit |= _literals(defs[name])
    return lit


def duplicate_b2(slug, entry, cells, index, cfg):
    """Метод B2 (литералы исходника, окно ±b2_window_cells, порог из конфига) — только в отчёт."""
    ii = index.get(entry.get('cell'))
    if ii is None:
        return None
    defs = {}
    for cell in cells:
        if cell.get('cell_type') != 'code':
            continue
        src = _cell_source(cell)
        for name in DEF_RX.findall(src):
            defs.setdefault(name, src)
    li = _resolved_literals(_cell_source(cells[ii]), defs)
    window = cfg['dup_b2_window_cells']
    best_idx, best_j = None, 0.0
    for k in range(max(0, ii - window), min(len(cells), ii + window + 1)):
        cell = cells[k]
        if k == ii or cell.get('cell_type') != 'code' or _is_interact_source(_cell_source(cell)) \
                or not _has_png_output(cell):
            continue
        j = jaccard(li, _resolved_literals(_cell_source(cell), defs))
        if j > best_j:
            best_idx, best_j = k, j
    return {
        'slug': slug, 'cell': entry.get('cell'), 'jaccard': round(best_j, 6),
        'best_static_cell': _cell_id(cells[best_idx], best_idx) if best_idx is not None else None,
        'duplicate': best_j >= cfg['dup_b2_jaccard_threshold'],
    }


# ---------------------------------------------------------------- разбор одного занятия (slow)

_CACHE = {}


def analyze_lesson(slug, directory, manifest, notebook, cfg, tokens):
    """Полный разбор одного занятия (читает SVG: только из slow-тестов и build_report)."""
    key = (slug, json.dumps(cfg, sort_keys=True, ensure_ascii=False))
    cached = _CACHE.get(key)
    if cached is not None:
        return cached
    figures = manifest.get('figures') or []
    interact = manifest.get('interact') or []
    static_svg = kegel_static = foreign_static = aspect_static = 0
    foreign_hex = set()
    static_tokens = {}
    for f in figures:
        light = directory / f['light']
        dark = directory / f['dark']
        if light.suffix.lower() != '.svg':
            continue
        static_svg += 1
        light_text = light.read_text(encoding='utf-8', errors='replace')
        dark_text = dark.read_text(encoding='utf-8', errors='replace') if dark.is_file() else ''
        if kegel_violation(light.name, light_text, cfg):
            kegel_static += 1
        fl = foreign_colors_in_text(light_text, cfg, tokens)
        fd = foreign_colors_in_text(dark_text, cfg, tokens)
        if fl or fd:
            foreign_static += 1
            foreign_hex.update(fl)
            foreign_hex.update(fd)
        if aspect_non_d3(aspect_of(light_text), cfg):
            aspect_static += 1
        static_tokens[f['light']] = svg_tokens(light_text)
    interact_pairs = kegel_interact = foreign_interact = aspect_interact = duplicates = 0
    b2 = []
    cells = (notebook or {}).get('cells') or []
    index = cell_index_map(cells) if cells else {}
    for e in interact:
        ref = e.get('ref') or {}
        units = []
        if ref.get('light'):
            units.append({'light': ref['light'], 'dark': ref.get('dark')})
        units.extend(_frame_files(e))
        for item in units:
            light = directory / item['light']
            if light.suffix.lower() != '.svg' or not light.is_file():
                continue
            interact_pairs += 1
            light_text = light.read_text(encoding='utf-8', errors='replace')
            dark_path = directory / item['dark'] if item.get('dark') else None
            dark_text = dark_path.read_text(encoding='utf-8', errors='replace') \
                if dark_path is not None and dark_path.is_file() else ''
            if kegel_violation(light.name, light_text, cfg):
                kegel_interact += 1
            fl = foreign_colors_in_text(light_text, cfg, tokens)
            fd = foreign_colors_in_text(dark_text, cfg, tokens)
            if fl or fd:
                foreign_interact += 1
                foreign_hex.update(fl)
                foreign_hex.update(fd)
            if aspect_non_d3(aspect_of(light_text), cfg):
                aspect_interact += 1
        ref_light = ref.get('light')
        if ref_light and (directory / ref_light).suffix.lower() == '.svg' and (directory / ref_light).is_file():
            ref_tokens = svg_tokens((directory / ref_light).read_text(encoding='utf-8', errors='replace'))
            best_j = 0.0
            for name in sorted(static_tokens):
                j = jaccard(ref_tokens, static_tokens[name])
                if j > best_j:
                    best_j = j
            if best_j >= cfg['dup_jaccard_threshold']:
                duplicates += 1
        elif cells:
            entry = duplicate_b2(slug, e, cells, index, cfg)
            if entry is not None:
                b2.append(entry)
    missing = missing_paragraph_cells(slug, manifest, notebook, cfg) if notebook is not None else []
    lesson = {
        'static_figures': len(figures),
        'static_svg': static_svg,
        'kegel_violations': kegel_static + kegel_interact,
        'kegel_static': kegel_static,
        'kegel_interact': kegel_interact,
        'foreign_color_figures': foreign_static,
        'foreign_color_interact': foreign_interact,
        'aspect_non_d3': aspect_static,
        'aspect_non_d3_interact': aspect_interact,
        'interact_sets': len(interact),
        'interact_svg_pairs': interact_pairs,
        'duplicate_static_interact': duplicates,
        'missing_paragraph': len(missing),
        'missing_paragraph_cells': missing,
        'foreign_colors': sorted(foreign_hex),
    }
    result = {'lesson': lesson, 'b2': b2}
    _CACHE[key] = result
    return result


def build_report(cfg=None):
    cfg = load_config() if cfg is None else cfg
    tokens = token_colors()
    manifests = load_manifests()
    notebooks = load_notebooks()
    lessons = {}
    b2 = []
    for slug, directory, manifest in manifests:
        if not (manifest.get('figures') or manifest.get('interact')):
            continue
        result = analyze_lesson(slug, directory, manifest, notebooks.get(slug), cfg, tokens)
        lessons[slug] = result['lesson']
        b2.extend(result['b2'])
    totals = manifest_totals(manifests)

    def total(key):
        return sum(lesson[key] for lesson in lessons.values())

    violations = {
        'kegel': {'static': total('kegel_static'), 'interact': total('kegel_interact')},
        'foreign_color': {'static': total('foreign_color_figures'),
                          'interact': total('foreign_color_interact')},
        'aspect_non_d3': {'static': total('aspect_non_d3'),
                          'interact': total('aspect_non_d3_interact')},
        'duplicate_static_interact': total('duplicate_static_interact'),
        'missing_paragraph': total('missing_paragraph'),
    }
    return {
        'schema': SCHEMA,
        'command': REPORT_COMMAND,
        'fingerprint': fingerprint_of(manifests),
        'totals': totals,
        'violations': violations,
        'lessons': {slug: lessons[slug] for slug in sorted(lessons)},
        'diagnostics': {
            'duplicate_b2': sorted(b2, key=lambda x: (x['slug'], str(x['cell']))),
            'duplicate_b2_above_threshold': sum(1 for x in b2 if x['duplicate']),
        },
    }


def report_json(report):
    return json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + '\n'


def write_report(report, path=REPORT_PATH):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(report_json(report), encoding='utf-8', newline='\n')


# ---------------------------------------------------------------- проверяющие функции (детекторы)

def report_problems(report, manifests):
    """VIS-15: схема, команда, totals из манифестов, покрытие ровно занятий с фигурами."""
    problems = []
    if not isinstance(report, dict):
        return ['отчёт не JSON-объект']
    for key in ('schema', 'command', 'fingerprint', 'totals', 'violations', 'lessons'):
        if key not in report:
            problems.append(f'нет ключа {key}')
    if problems:
        return problems
    if report['schema'] != SCHEMA:
        problems.append(f'schema {report["schema"]!r} != {SCHEMA}')
    if report['command'] != REPORT_COMMAND:
        problems.append(f'command {report["command"]!r} != {REPORT_COMMAND!r}')
    expected_totals = manifest_totals(manifests)
    for key in sorted(expected_totals):
        got = (report.get('totals') or {}).get(key)
        if got != expected_totals[key]:
            problems.append(f'totals.{key} = {got!r} != {expected_totals[key]!r}')
    extra = sorted(set(report.get('totals') or {}) - set(expected_totals))
    if extra:
        problems.append(f'лишние ключи totals: {extra}')
    expected_lessons = sorted(slug for slug, d, m in manifests
                              if (m.get('figures') or m.get('interact')))
    got_lessons = sorted((report.get('lessons') or {}).keys())
    if got_lessons != expected_lessons:
        problems.append(f'lessons {got_lessons} != занятия с фигурами {expected_lessons}')
    for slug in got_lessons:
        lesson = report['lessons'][slug]
        for key in REQUIRED_LESSON_KEYS:
            if key not in lesson:
                problems.append(f'{slug}: нет ключа {key}')
    return problems


def lesson_sum_problems(report):
    """Суммы по занятиям равны агрегатам violations/totals."""
    problems = []
    lessons = report.get('lessons') or {}
    totals = report.get('totals') or {}
    v = report.get('violations') or {}

    def total(key):
        return sum(lesson.get(key, 0) for lesson in lessons.values())

    checks = [
        ('totals.lessons_with_figures', totals.get('lessons_with_figures'), len(lessons)),
        ('totals.static_figures', totals.get('static_figures'), total('static_figures')),
        ('totals.static_svg', totals.get('static_svg'), total('static_svg')),
        ('totals.interact_sets', totals.get('interact_sets'), total('interact_sets')),
        ('violations.kegel.static', (v.get('kegel') or {}).get('static'), total('kegel_static')),
        ('violations.kegel.interact', (v.get('kegel') or {}).get('interact'), total('kegel_interact')),
        ('violations.foreign_color.static', (v.get('foreign_color') or {}).get('static'),
         total('foreign_color_figures')),
        ('violations.foreign_color.interact', (v.get('foreign_color') or {}).get('interact'),
         total('foreign_color_interact')),
        ('violations.aspect_non_d3.static', (v.get('aspect_non_d3') or {}).get('static'),
         total('aspect_non_d3')),
        ('violations.aspect_non_d3.interact', (v.get('aspect_non_d3') or {}).get('interact'),
         total('aspect_non_d3_interact')),
        ('violations.duplicate_static_interact', v.get('duplicate_static_interact'),
         total('duplicate_static_interact')),
        ('violations.missing_paragraph', v.get('missing_paragraph'), total('missing_paragraph')),
        ('kegel_violations = static + interact',
         None, 0 if all(lesson.get('kegel_violations', 0) ==
                        lesson.get('kegel_static', 0) + lesson.get('kegel_interact', 0)
                        for lesson in lessons.values()) else 1),
    ]
    for name, got, expected in checks:
        if name == 'kegel_violations = static + interact':
            if expected:
                problems.append(name)
        elif got != expected:
            problems.append(f'{name}: {got!r} != {expected!r}')
    if totals.get('svg_files') != 2 * (total('static_svg') + total('interact_svg_pairs')):
        problems.append('totals.svg_files != 2 × (static_svg + interact svg pairs)')
    if totals.get('interact_frames_svg') + totals.get('interact_ref_svg') != total('interact_svg_pairs'):
        problems.append('totals interact frames+ref != сумма interact_svg_pairs по занятиям')
    if totals.get('static_figures') != totals.get('static_svg', 0) + totals.get('static_png_heavy', 0):
        problems.append('totals.static_figures != static_svg + static_png_heavy')
    return problems


def ratchet_problems(current, baseline):
    """VIS-16: для каждого из пяти критериев violations[текущий] ≤ baseline[критерий]."""
    problems = []
    for key in CRITERIA:
        cur = current.get(key)
        base = baseline.get(key)
        if cur is None or base is None:
            problems.append(f'{key}: нет в отчёте или базе')
            continue
        if isinstance(base, dict):
            for sub in sorted(base):
                if not isinstance(cur, dict) or sub not in cur:
                    problems.append(f'{key}.{sub}: нет в отчёте')
                elif cur[sub] > base[sub]:
                    problems.append(f'{key}.{sub}: {cur[sub]} > базы {base[sub]}')
        elif cur > base:
            problems.append(f'{key}: {cur} > базы {base}')
    return problems


def fingerprint_problems(report, expected):
    fp = report.get('fingerprint')
    if fp != expected:
        return [f'fingerprint {fp!r} != текущему {expected!r} — отчёт STALE, пересоберите slow-командой']
    if not re.fullmatch(r'[0-9a-f]{64}', str(fp)):
        return ['fingerprint не sha256 hex']
    return []


def config_problems(cfg):
    """VIS-47: все пороги/списки читаются из конфига; структура конфига валидна."""
    problems = []
    required = ('schema', 'aspect_targets', 'aspect_tolerance', 'dup_jaccard_threshold',
                'dup_b2_jaccard_threshold', 'dup_b2_window_cells', 'allowed_extra_colors',
                'kegel_min_px', 'kegel_column_px', 'paragraph_min_chars', 'paragraph_signal',
                'paragraph_exceptions')
    for key in required:
        if key not in cfg:
            problems.append(f'нет ключа {key}')
    if problems:
        return problems
    if cfg['schema'] != SCHEMA:
        problems.append('schema')
    targets = cfg['aspect_targets']
    if not isinstance(targets, list) or not targets or not all(isinstance(t, (int, float)) for t in targets):
        problems.append('aspect_targets должен быть непустым списком чисел')
    for key in ('aspect_tolerance', 'dup_jaccard_threshold', 'dup_b2_jaccard_threshold',
                'kegel_min_px', 'kegel_column_px', 'paragraph_min_chars'):
        if not isinstance(cfg[key], (int, float)) or cfg[key] <= 0:
            problems.append(f'{key} должен быть положительным числом')
    if not isinstance(cfg['dup_b2_window_cells'], int) or cfg['dup_b2_window_cells'] <= 0:
        problems.append('dup_b2_window_cells')
    extras = cfg['allowed_extra_colors']
    if not isinstance(extras, list) or not all(isinstance(c, str) and re.fullmatch(r'#[0-9a-f]{6}', c)
                                               for c in extras):
        problems.append('allowed_extra_colors должен быть списком #rrggbb в нижнем регистре')
    signals = cfg['paragraph_signal']
    if not isinstance(signals, list) or not signals:
        problems.append('paragraph_signal должен быть непустым списком')
    else:
        for pattern in signals:
            try:
                re.compile(pattern)
            except re.error as e:
                problems.append(f'paragraph_signal: {pattern!r} не regex: {e}')
        if not any(re.search(pattern, 'что показывает вывод') for pattern in signals):
            problems.append('paragraph_signal не содержит зачин «что показывает вывод»')
    exceptions = cfg['paragraph_exceptions']
    if not isinstance(exceptions, list):
        problems.append('paragraph_exceptions должен быть списком')
    else:
        seen = set()
        for entry in exceptions:
            if not isinstance(entry, dict) or not all(k in entry for k in ('slug', 'cell', 'reason')):
                problems.append(f'исключение без slug/cell/reason: {entry!r}')
                continue
            if not SLUG_RX.fullmatch(str(entry['slug'])):
                problems.append(f'исключение: странный slug {entry["slug"]!r}')
            if not str(entry['cell']).strip() or not str(entry['reason']).strip():
                problems.append(f'исключение {entry["slug"]}: пустой cell или reason')
            key = (entry['slug'], entry['cell'])
            if key in seen:
                problems.append(f'исключение-дубль {key}')
            seen.add(key)
    return problems


THRESHOLD_KEYS = ('aspect_targets', 'aspect_tolerance', 'dup_jaccard_threshold',
                  'dup_b2_jaccard_threshold', 'kegel_min_px', 'kegel_column_px', 'paragraph_min_chars')


def threshold_values(cfg):
    values = set()
    for key in THRESHOLD_KEYS:
        raw = cfg[key]
        items = raw if isinstance(raw, list) else [raw]
        for value in items:
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                values.add((type(value), value))
    return values


def threshold_literal_problems(source, cfg):
    """VIS-47: числовой литерал порога из конфига в исходнике теста — дефект."""
    values = threshold_values(cfg)
    problems = []
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) \
                and not isinstance(node.value, bool):
            if (type(node.value), node.value) in values:
                problems.append(f'строка {node.lineno}: литерал порога {node.value!r}')
    return problems


# ---------------------------------------------------------------- VIS-46: чистота генератора

BANNED_CALL_ATTRS = ('urandom', 'listdir', 'walk')
BANNED_TIME_ATTRS = ('time', 'monotonic', 'gmtime')
BANNED_IMPORTS = ('datetime', 'time', 'random', 'secrets', 'uuid')


def generator_purity_problems(source):
    """VIS-46: генератор чистый (без времени/случайности/неотсортированного обхода каталога)."""
    problems = []
    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        return [f'исходник не парсится: {e}']
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split('.')[0] in BANNED_IMPORTS:
                    problems.append(f'импорт {alias.name}')
        if isinstance(node, ast.ImportFrom) and (node.module or '').split('.')[0] in BANNED_IMPORTS:
            problems.append(f'импорт из {node.module}')
        if isinstance(node, ast.Name) and node.id == 'datetime':
            problems.append(f'строка {node.lineno}: использование datetime')
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            attr = node.func.attr
            owner = node.func.value
            if attr in BANNED_CALL_ATTRS and isinstance(owner, ast.Name) and owner.id == 'os':
                problems.append(f'строка {node.lineno}: вызов os.{attr}() (неотсортированный обход/случайность)')
            if isinstance(owner, ast.Name) and owner.id == 'time' and attr in BANNED_TIME_ATTRS:
                problems.append(f'строка {node.lineno}: вызов time.{attr}()')
    funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    for name in ('manifest_paths', 'fingerprint_of', 'report_json'):
        if name not in funcs:
            problems.append(f'нет функции {name}')
    if 'manifest_paths' in funcs:
        seg = ast.get_source_segment(source, funcs['manifest_paths']) or ''
        if 'sorted(' not in seg:
            problems.append('manifest_paths не сортирует обход манифестов')
    for name in ('fingerprint_of', 'report_json'):
        if name in funcs:
            seg = ast.get_source_segment(source, funcs[name]) or ''
            if 'sort_keys=True' not in seg:
                problems.append(f'{name} не использует sort_keys=True')
    # каждый glob/iterdir оборачивается в sorted(...) (прямо или через генератор)
    parents = {}
    for parent in ast.walk(tree):
        for child in ast.iter_child_nodes(parent):
            parents[child] = parent
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                and node.func.attr in ('glob', 'iterdir', 'rglob'):
            cur = parents.get(node)
            while cur is not None and not isinstance(cur, ast.Call):
                cur = parents.get(cur)
            if not (isinstance(cur, ast.Call) and isinstance(cur.func, ast.Name) and cur.func.id == 'sorted'):
                problems.append(f'строка {node.lineno}: обход каталога {node.func.attr} без sorted()')
    return problems


# ---------------------------------------------------------------- VIS-48: slow не в быстром наборе

def _has_slow_marker(fn):
    for dec in fn.decorator_list:
        if isinstance(dec, ast.Attribute) and dec.attr == 'slow':
            return True
    return False


def _is_parametrize_slugs(dec):
    return isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute) \
        and dec.func.attr == 'parametrize' and len(dec.args) >= 2 \
        and isinstance(dec.args[1], ast.Name) and dec.args[1].id == 'MANIFEST_SLUGS'


def _called_names(node):
    names = set()
    for child in ast.walk(node):
        if isinstance(child, ast.Call):
            if isinstance(child.func, ast.Name):
                names.add(child.func.id)
            elif isinstance(child.func, ast.Attribute):
                names.add(child.func.attr)
    return names


def vis48_problems(source):
    """VIS-48: разбор SVG только в slow-тестах (по одному на слаг); быстрый набор не читает SVG."""
    problems = []
    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        return [f'исходник не парсится: {e}']
    funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    tests = {n.name: n for n in funcs.values() if n.name.startswith('test_')}
    slow = {name for name, n in tests.items() if _has_slow_marker(n)}
    fast = {name for name, n in tests.items() if name not in slow}
    svg_readers = set()
    for name, fn in funcs.items():
        has_read_text = any(isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                            and n.func.attr == 'read_text' for n in ast.walk(fn))
        has_svg_literal = any(isinstance(n, ast.Constant) and n.value == '.svg' for n in ast.walk(fn))
        if has_read_text and has_svg_literal:
            svg_readers.add(name)
    if not svg_readers:
        problems.append('не найдена функция, читающая SVG (разбор всех SVG обязан быть в slow)')
    graph = {name: {c for c in _called_names(fn) if c in funcs} for name, fn in funcs.items()}

    def reachable(start):
        seen, stack = set(), [start]
        while stack:
            cur = stack.pop()
            if cur in seen:
                continue
            seen.add(cur)
            stack.extend(graph.get(cur, set()))
        return seen

    for name in sorted(fast):
        leaked = reachable(name) & svg_readers
        if leaked:
            problems.append(f'быстрый тест {name} читает SVG через {sorted(leaked)}')
    for stmt in tree.body:
        if not isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Import,
                                 ast.ImportFrom)):
            leaked = _called_names(stmt) & (svg_readers | {'build_report'})
            if leaked:
                problems.append(f'код на уровне модуля вызывает {sorted(leaked)}')
    param_slow = [n for n in tests.values() if n.name in slow
                  and any(_is_parametrize_slugs(d) for d in n.decorator_list)]
    if len(param_slow) != 1:
        problems.append(f'slow-тест по одному на слаг: найдено параметризованных {len(param_slow)}')
    if not any('build_report' in _called_names(fn) for name in slow for fn in [tests[name]]):
        problems.append('нет slow-теста, пересобирающего отчёт (build_report)')
    return problems


# ---------------------------------------------------------------- VIS-49: границы

BASE = '7f33c07'          # закрывающий коммит VIS-02b (ревью PASS)
START = '08c8f59'         # коммит спеки VIS-05 (первый после BASE, добавивший specs/VIS-05.md)
INHERITED_PATHS = frozenset({
    'IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md', 'reviews/visual-style/env45-retint.md',
    'specs/VIS-05.md', 'tests/test_ENV01.py', 'tests/test_VIS02b.py',
})
ALLOWED_RX = [
    r'^specs/VIS-05\.md$',
    r'^tests/test_VIZ_figures\.py$',
    r'^tests/viz-figures-config\.json$',
    r'^tests/fixtures/viz-figures-baseline\.json$',
    r'^reports/viz-figures\.json$',
    r'^tests/README\.md$',
    r'^tests/test_ENV01\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-05\.md$',
    r'^reports/cycles/VIS-05-.*\.json$',
]
FORBIDDEN_RX = [
    r'\.ipynb$',
    r'^figures/',
    r'^env/', r'^design/', r'^site/', r'^docs/decisions/',
    r'^tests/exec_helpers\.py$',
    r'^tests/test_VIS01\.py$', r'^tests/test_VIS02b\.py$',
    r'^IMPROVEMENT-BACKLOG\.md$', r'^docs/PROGRESS\.md$',
]


def _git(*args, cwd=ROOT):
    try:
        r = subprocess.run(['git', *args], cwd=cwd, capture_output=True)
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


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
    return sorted({ln for ln in diff.decode('utf-8').splitlines()
                   + untracked.decode('utf-8').splitlines() if ln})


def _closing_commit(cwd=ROOT, start=START):
    """Первый коммит после START, добавивший tests/test_VIZ_figures.py; до коммита — None."""
    out = _git('log', '--format=%H', '--reverse', f'{start}..HEAD', '--', 'tests/test_VIZ_figures.py', cwd=cwd)
    if out is None:
        return None
    lines = [ln.strip() for ln in out.decode('utf-8').splitlines() if ln.strip()]
    return lines[0] if lines else None


def _task_paths(cwd=ROOT, start=START):
    end = _closing_commit(cwd=cwd, start=start)
    return _paths(start, end, cwd=cwd) if end else _paths(start, cwd=cwd)


def outside_allowed(paths):
    return [p for p in paths if not any(re.match(rx, p) for rx in ALLOWED_RX)]


def in_forbidden(paths):
    return [p for p in paths if any(re.search(rx, p) for rx in FORBIDDEN_RX)]


# ================================================================ FAST-тесты

def test_inv_vis15_report_schema_lessons_and_totals():
    """VIS-15: отчёт валиден, command = slow-команда, lessons = ровно занятия с фигурами, totals из манифестов."""
    manifests = load_manifests()
    report = load_report()
    problems = report_problems(report, manifests)
    assert problems == [], problems
    expected = manifest_totals(manifests)
    with_figures = sorted(slug for slug, d, m in manifests if (m.get('figures') or m.get('interact')))
    assert sorted(report['lessons']) == with_figures
    assert len(with_figures) == expected['lessons_with_figures']
    assert report['totals']['static_figures'] == expected['static_figures']
    assert report['totals']['svg_files'] == expected['svg_files']
    assert report['fingerprint'] == fingerprint_of(manifests)


def test_inv_vis15_lesson_sums_match_aggregates():
    """VIS-15: суммы по занятиям равны violations/totals; агрегаты покрывают пять критериев."""
    report = load_report()
    problems = lesson_sum_problems(report)
    assert problems == [], problems
    for key in CRITERIA:
        assert key in report['violations'], key
    # ровно пять критериев спеки: диагностика B2 (duplicate_b2) в violations/храповик не входит
    assert set(report['violations']) == set(CRITERIA), sorted(set(report['violations']) ^ set(CRITERIA))
    for key in ('kegel', 'foreign_color', 'aspect_non_d3'):
        assert set(report['violations'][key]) == {'static', 'interact'}, key


def test_inv_vis15_detector_report_mutations_caught():
    """VIS-15, детектор: пропущенное занятие, неверные totals/command/schema — нарушение."""
    manifests = load_manifests()
    report = load_report()
    assert report_problems(report, manifests) == []
    broken = copy.deepcopy(report)
    broken['lessons'].pop(sorted(broken['lessons'])[0])
    assert report_problems(broken, manifests)
    broken = copy.deepcopy(report)
    broken['totals']['static_figures'] += 1
    assert report_problems(broken, manifests)
    broken = copy.deepcopy(report)
    broken['totals']['svg_files'] += 1
    assert report_problems(broken, manifests)
    broken = copy.deepcopy(report)
    broken['command'] = 'pytest'
    assert report_problems(broken, manifests)
    broken = copy.deepcopy(report)
    broken['schema'] = 2
    assert report_problems(broken, manifests)
    broken = copy.deepcopy(report)
    broken['lessons']['p5'] = copy.deepcopy(next(iter(report['lessons'].values())))
    assert report_problems(broken, manifests)
    # пропущенная фигура в разделе занятия: totals сходится с манифестами, но сумма по занятиям — нет
    broken = copy.deepcopy(report)
    slug = sorted(broken['lessons'])[0]
    broken['lessons'][slug]['static_figures'] -= 1
    assert report_problems(broken, manifests) == []
    assert lesson_sum_problems(broken), 'пропущенная фигура в занятии не поймана суммой по занятиям'


def test_inv_vis16_violations_not_above_baseline():
    """VIS-16: violations отчёта ≤ базовой линии по всем пяти критериям (храповик)."""
    report = load_report()
    baseline = load_baseline()
    assert baseline['schema'] == SCHEMA
    for key in CRITERIA:
        assert key in baseline['violations'], key
    problems = ratchet_problems(report['violations'], baseline['violations'])
    assert problems == [], problems


def test_inv_vis16_detector_inflated_violation_and_lowered_baseline_caught():
    """VIS-16, детектор: рост нарушения в отчёте или заниженная база → красный; падение — допустимо."""
    report = load_report()
    baseline = load_baseline()
    assert ratchet_problems(report['violations'], baseline['violations']) == []
    # VIS-08a: нарушения пакета упали НИЖЕ базы (foreign/duplicate/aspect) — «рост» детектор проверяет как
    # превышение базы (max(cur, base) + 1), а заниженную базу — ниже текущего значения; смысл (рост/занижение → красный)
    # сохранён, точные равенства остальных тестов VIS-16 не тронуты
    for key in CRITERIA:
        cur = copy.deepcopy(report['violations'])
        base = copy.deepcopy(baseline['violations'])
        if isinstance(cur[key], dict):
            sub = sorted(cur[key])[0]
            cur[key][sub] = max(cur[key][sub], base[key][sub]) + 1
            assert ratchet_problems(cur, base), key
            base[key][sub] = report['violations'][key][sub] - 1
            assert ratchet_problems(report['violations'], base), key
            lowered = copy.deepcopy(report['violations'])
            lowered[key][sub] -= 1
            assert ratchet_problems(lowered, baseline['violations']) == [], key
        else:
            cur[key] = max(cur[key], base[key]) + 1
            assert ratchet_problems(cur, base), key
            base[key] = report['violations'][key] - 1
            assert ratchet_problems(report['violations'], base), key
            lowered = copy.deepcopy(report['violations'])
            lowered[key] -= 1
            assert ratchet_problems(lowered, baseline['violations']) == [], key


def test_inv_16_detector_paragraph_heuristic_and_exceptions():
    """VIS-16 (абзац), детектор: фигура перед заголовком без абзаца — нарушение; проза/сигнал/исключение — нет."""
    cfg = load_config()
    figure = {'cell_type': 'code', 'metadata': {}, 'source': 'plot()',
              'outputs': [{'data': {'image/png': 'x'}}]}
    manifest = {'figures': [{'cell': 'c0'}], 'interact': []}
    notebook = {'cells': [figure, {'cell_type': 'markdown', 'metadata': {}, 'source': '### Заголовок'}]}
    assert missing_paragraph_cells('lxx', manifest, notebook, cfg) == ['#0']
    prose = 'Строка без сигнальных слов, '
    while len(prose) < cfg['paragraph_min_chars']:
        prose += 'просто описание результата; '
    assert not any(re.search(p, prose.lower()) for p in cfg['paragraph_signal'])
    notebook['cells'][1]['source'] = prose
    assert missing_paragraph_cells('lxx', manifest, notebook, cfg) == []
    notebook['cells'][1]['source'] = 'Что показывает вывод.'
    assert missing_paragraph_cells('lxx', manifest, notebook, cfg) == []
    notebook['cells'][1]['source'] = '### Заголовок'
    excepted = copy.deepcopy(cfg)
    excepted['paragraph_exceptions'].append({'slug': 'lxx', 'cell': 'c0', 'reason': 'синтетика'})
    assert missing_paragraph_cells('lxx', manifest, notebook, excepted) == []
    notebook['cells'] = [figure]
    assert missing_paragraph_cells('lxx', manifest, notebook, cfg) == ['#0']


def test_inv_vis46_report_fingerprint_is_fresh():
    """VIS-46: fingerprint отчёта равен пересчёту по sha256 фигур/кадров 24 манифестов (STALE-детектор)."""
    report = load_report()
    manifests = load_manifests()
    expected = fingerprint_of(manifests)
    problems = fingerprint_problems(report, expected)
    assert problems == [], problems


def test_inv_vis46_detector_stale_fingerprint_and_manifest_change_caught():
    """VIS-46, детектор: подменённый fingerprint и изменение sha256 в манифесте ловятся."""
    manifests = load_manifests()
    report = load_report()
    expected = fingerprint_of(manifests)
    assert fingerprint_problems(report, expected) == []
    stale = copy.deepcopy(report)
    stale['fingerprint'] = '0' * len(expected)
    assert fingerprint_problems(stale, expected)
    fake = copy.deepcopy(manifests)
    slug, directory, manifest = fake[0]
    figures = manifest.get('figures') or []
    assert figures, 'у первого манифеста нет figures'
    figures[0]['light_sha256'] = '0' * len(expected)
    assert fingerprint_of(fake) != expected
    assert fingerprint_of(load_manifests()) == expected


def test_inv_vis46_generator_is_pure_and_deterministic():
    """VIS-46: генератор без времени/случайности, обход каталогов отсортирован, JSON с sort_keys=True."""
    source = MODULE_PATH.read_text(encoding='utf-8')
    assert generator_purity_problems(source) == []
    report = load_report()
    assert report_json(report) == report_json(load_report())
    assert json.loads(report_json(report)) == report


def test_inv_vis46_detector_impure_generator_is_caught():
    """VIS-46, детектор: время/случайность/неотсортированный обход/снятый sort_keys → нарушение."""
    source = MODULE_PATH.read_text(encoding='utf-8')
    assert generator_purity_problems(source) == []
    assert generator_purity_problems(source + '\nimport time\n')
    assert generator_purity_problems(source + '\nX = os.urandom(4)\n')
    assert generator_purity_problems(source + '\nimport datetime\n')
    unsorted = source.replace('return sorted(p for p in FIG.glob', 'return list(p for p in FIG.glob')
    assert unsorted != source
    assert generator_purity_problems(unsorted)
    no_sort = source.replace('sort_keys=True', 'sort_keys=False')
    assert generator_purity_problems(no_sort), 'sort_keys=False не пойман'


def test_inv_vis47_config_is_single_source_and_valid():
    """VIS-47: конфиг валиден, allowed_extra_colors пуст, литералов порогов в коде теста нет."""
    cfg = load_config()
    problems = config_problems(cfg)
    assert problems == [], problems
    assert cfg['allowed_extra_colors'] == []
    source = MODULE_PATH.read_text(encoding='utf-8')
    assert threshold_literal_problems(source, cfg) == []


def test_inv_vis47_config_drives_detectors():
    """VIS-47: подмена порога/списка в конфиге меняет вердикт детекторов (пороги не зашиты в код)."""
    cfg = load_config()
    aspect = 1.95
    assert not aspect_non_d3(aspect, cfg)
    strict = copy.deepcopy(cfg)
    strict['aspect_tolerance'] = 0.01
    assert aspect_non_d3(aspect, strict)
    moved = copy.deepcopy(cfg)
    moved['aspect_targets'] = [10.0]
    assert aspect_non_d3(aspect, moved)
    a = {'альфа', 'бета', 'гамма', 'дельта'}
    b = {'альфа', 'бета', 'гамма', 'омега'}
    assert jaccard(a, b) > cfg['dup_jaccard_threshold']
    harder = copy.deepcopy(cfg)
    harder['dup_jaccard_threshold'] = 0.9
    assert jaccard(a, b) < harder['dup_jaccard_threshold']
    text = '<svg><text style="fill:#123456">x</text></svg>'
    assert foreign_colors_in_text(text, cfg) == ['#123456']
    extra = copy.deepcopy(cfg)
    extra['allowed_extra_colors'] = ['#123456']
    assert foreign_colors_in_text(text, extra) == []
    rgb = '<svg><text style="fill:rgb(18, 52, 86)">x</text></svg>'
    assert foreign_colors_in_text(rgb, cfg) == ['#123456']
    assert foreign_colors_in_text('<svg><text style="fill:#808080">x</text></svg>', cfg) == []
    short = 'Просто строка без сигналов.'
    assert not paragraph_present(short, cfg)
    relaxed = copy.deepcopy(cfg)
    relaxed['paragraph_min_chars'] = 5
    assert paragraph_present(short, relaxed)
    signal = copy.deepcopy(cfg)
    signal['paragraph_signal'] = ['просто']
    assert paragraph_present(short, signal)
    assert kegel_config_problems(cfg) == []
    bumped = copy.deepcopy(cfg)
    bumped['kegel_min_px'] = cfg['kegel_min_px'] + 1
    assert kegel_config_problems(bumped), 'подмена kegel_min_px не поймана'
    wide = copy.deepcopy(cfg)
    wide['kegel_column_px'] = cfg['kegel_column_px'] * 2
    assert kegel_config_problems(wide), 'подмена kegel_column_px не поймана'


def test_inv_vis47_detector_threshold_literal_in_test_source_caught():
    """VIS-47, детектор: числовой литерал порога из конфига в исходнике теста — нарушение."""
    cfg = load_config()
    source = MODULE_PATH.read_text(encoding='utf-8')
    assert threshold_literal_problems(source, cfg) == []
    values = [cfg['aspect_tolerance'], cfg['dup_jaccard_threshold'], cfg['dup_b2_jaccard_threshold'],
              cfg['kegel_min_px'], cfg['kegel_column_px'], cfg['paragraph_min_chars']]
    values.extend(cfg['aspect_targets'])
    for value in values:
        mutated = source + f'\nLEAK = {value!r}\n'
        hits = threshold_literal_problems(mutated, cfg)
        assert hits, f'литерал {value!r} не пойман'


def test_inv_vis48_slow_markers_cover_svg_analysis_and_fast_set_does_not_read_svg():
    """VIS-48: разбор SVG — только slow (по одному тесту на слаг), быстрые тесты SVG не читают."""
    source = MODULE_PATH.read_text(encoding='utf-8')
    assert vis48_problems(source) == []
    tree = ast.parse(source)
    tests = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name.startswith('test_')]
    slow = [n for n in tests if _has_slow_marker(n)]
    fast = [n for n in tests if not _has_slow_marker(n)]
    assert slow and fast
    assert len(MANIFEST_SLUGS) == len(manifest_paths())
    assert len(MANIFEST_SLUGS) > 0
    param_slow = [n for n in slow if any(_is_parametrize_slugs(d) for d in n.decorator_list)]
    assert len(param_slow) == 1
    assert any('build_report' in _called_names(n) for n in slow)


def test_inv_vis48_detector_fast_test_calling_slow_analyzer_caught():
    """VIS-48, детектор: быстрый тест с вызовом build_report/analyze_lesson или снятый slow — нарушение."""
    source = MODULE_PATH.read_text(encoding='utf-8')
    assert vis48_problems(source) == []
    leaked = source + '\n\ndef test_leak_fast():\n    return build_report()\n'
    assert vis48_problems(leaked)
    marker = "@pytest.mark.slow\n@pytest.mark.parametrize('slug', MANIFEST_SLUGS)\ndef test_inv_vis15_slow"
    assert marker in source
    stripped = source.replace(marker, "@pytest.mark.parametrize('slug', MANIFEST_SLUGS)\ndef test_inv_vis15_slow")
    assert vis48_problems(stripped)


def test_inv_vis49_boundary_task_diff_within_allowed_and_no_forbidden():
    """VIS-49: дифф задачи START..<закрывающий> ⊆ разрешённых путей, «Не входит» нет; полный дифф BASE..<закрывающий>
    = унаследованные BASE..START ∪ задача."""
    task = _task_paths()
    if task is None:
        pytest.skip('нет git-объектов для диффа VIS-05')
    assert task, 'дифф VIS-05 пуст — граничный тест не проверил бы ничего'
    outside = outside_allowed(task)
    assert outside == [], f'вне разрешённых путей: {outside}'
    forbidden = in_forbidden(task)
    assert forbidden == [], f'пути из «Не входит»: {forbidden}'
    end = _closing_commit()
    inherited = _paths(BASE, START)
    full = _paths(BASE, end) if end else _paths(BASE)
    if inherited is None or full is None:
        pytest.skip('нет git-объектов BASE..START (унаследованные пути)')
    assert set(inherited) == set(INHERITED_PATHS), sorted(set(inherited) ^ set(INHERITED_PATHS))
    assert set(full) == set(inherited) | set(task), sorted(set(full) ^ (set(inherited) | set(task)))
    beyond = [p for p in full if p not in set(inherited)]
    assert outside_allowed(beyond) == [], f'вне разрешённых путей: {outside_allowed(beyond)}'
    assert in_forbidden(beyond) == [], f'пути из «Не входит»: {in_forbidden(beyond)}'


def test_inv_vis49_boundary_detectors_lists():
    """VIS-49, детектор списков: разрешённые пути проходят, запрещённые (figures, ноутбуки, env/design/site,
    docs/decisions, test_VIS01/VIS02b, backlog/PROGRESS) — нарушение."""
    assert outside_allowed(['README.md']) == ['README.md']
    allowed = [
        'tests/test_VIZ_figures.py', 'tests/viz-figures-config.json',
        'tests/fixtures/viz-figures-baseline.json', 'reports/viz-figures.json',
        'tests/README.md', 'tests/test_ENV01.py', 'specs/VIS-05.md',
        'reports/coder-VIS-05.md', 'reports/tester-VIS-05.md', 'reports/reviewer-VIS-05.md',
        'reports/cycles/VIS-05-round-1.json',
    ]
    assert outside_allowed(allowed) == []
    assert in_forbidden(allowed) == []
    banned = [
        '1. Дизайн и анализ экспериментов/06. X/lecture.ipynb',
        'figures/l06/manifest.json', 'figures/palette.py', 'figures/build.py', 'figures/runner.py',
        'figures/restyle.py', 'figures/heavy.json', 'figures/interact.json', 'figures/timeouts.json',
        'figures/l06/numbers.md', 'tests/exec_helpers.py', 'tests/test_VIS01.py', 'tests/test_VIS02b.py',
        'env/css/app.css', 'design/tokens.json', 'site/build_site.py',
        'docs/decisions/0047-visual-language.md', 'IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md',
    ]
    assert [p for p in banned if not any(re.search(rx, p) for rx in FORBIDDEN_RX)] == []


def _synthetic_repo(tmp_path, commits):
    repo = tmp_path / 'repo'
    repo.mkdir(parents=True)
    if _git('init', '-q', cwd=repo) is None:
        pytest.skip('в окружении нет git: синтетическая история для детектора невозможна')
    shas = []
    for msg, rels in commits:
        for rel in rels:
            path = repo / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(msg + '\n', encoding='utf-8')
        ok = _git('add', '-A', cwd=repo) is not None
        ok = ok and _git('-c', 'user.name=vis05', '-c', 'user.email=vis05@example.com',
                         'commit', '-q', '-m', msg, cwd=repo) is not None
        head = _git('rev-parse', 'HEAD', cwd=repo) if ok else None
        sha = head.decode('ascii').strip() if head else None
        assert sha and sha not in shas, f'синтетический коммит «{msg}» не создан'
        shas.append(sha)
    return repo, shas


def test_inv_vis49_boundary_detector_synthetic_history(tmp_path):
    """VIS-49, детектор на синтетической истории: правка после закрывающего коммита не входит в дифф задачи;
    запрещённый путь внутри задачи ловится; путь вне списка — outside_allowed."""
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / 'later', [
        ('base', ['README.md']), ('spec', ['specs/VIS-05.md']),
        ('task', ['tests/test_VIZ_figures.py', 'tests/viz-figures-config.json']),
        ('later', ['figures/palette.py'])])
    paths = _paths(start, task, cwd=repo)
    assert paths == ['tests/test_VIZ_figures.py', 'tests/viz-figures-config.json'], paths
    assert outside_allowed(paths) == [] and in_forbidden(paths) == []
    assert 'figures/palette.py' in _paths(start, 'HEAD', cwd=repo)
    assert in_forbidden(_paths(start, 'HEAD', cwd=repo)) == ['figures/palette.py']
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / 'mutant', [
        ('base', ['README.md']), ('spec', ['specs/VIS-05.md']),
        ('task', ['tests/test_VIZ_figures.py', 'figures/palette.py']), ('later', ['tests/test_B05.py'])])
    mutant = _paths(start, task, cwd=repo)
    assert in_forbidden(mutant) == ['figures/palette.py']
    assert outside_allowed(['README.md']) == ['README.md']


def test_inv_vis49_boundary_closing_commit_freezes_end(tmp_path):
    """VIS-49, детектор заморозки: закрывающий коммит — первый, добавивший tests/test_VIZ_figures.py; правки после
    него не входят в дифф задачи; мутант внутри диапазона ловится."""
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / 'frozen', [
        ('base', ['README.md']), ('spec', ['specs/VIS-05.md']),
        ('task', ['tests/test_VIZ_figures.py', 'tests/README.md']),
        ('later', ['tests/test_VIZ_figures.py', 'figures/palette.py'])])
    assert _closing_commit(cwd=repo, start=start) == task
    paths = _task_paths(cwd=repo, start=start)
    assert paths == ['tests/README.md', 'tests/test_VIZ_figures.py'], paths
    assert outside_allowed(paths) == [] and in_forbidden(paths) == []
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / 'mutant', [
        ('base', ['README.md']), ('spec', ['specs/VIS-05.md']),
        ('task', ['tests/test_VIZ_figures.py', 'figures/palette.py']),
        ('later', ['tests/test_B05.py'])])
    assert _closing_commit(cwd=repo, start=start) == task
    assert in_forbidden(_task_paths(cwd=repo, start=start)) == ['figures/palette.py']


def test_inv_vis49_boundary_inherited_spec_commit_accounted(tmp_path):
    """VIS-49, детектор учёта унаследованных путей: BASE..START (коммит спеки + закрытие VIS-02b) в дифф задачи не
    входит; полный дифф base..task = inherited ∪ task; мутант — запрещённый путь внутри задачи — ловится."""
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / 'inherited', [
        ('base', ['README.md']),
        ('spec', ['IMPROVEMENT-BACKLOG.md', 'specs/VIS-05.md', 'tests/test_ENV01.py']),
        ('task', ['tests/test_VIZ_figures.py']), ('later', ['figures/palette.py'])])
    inherited = _paths(base, start, cwd=repo)
    assert inherited == ['IMPROVEMENT-BACKLOG.md', 'specs/VIS-05.md', 'tests/test_ENV01.py'], inherited
    task_paths = _paths(start, task, cwd=repo)
    assert task_paths == ['tests/test_VIZ_figures.py'], task_paths
    full = _paths(base, task, cwd=repo)
    assert set(full) == set(inherited) | set(task_paths)
    assert [p for p in full if p not in set(inherited)] == ['tests/test_VIZ_figures.py']
    assert in_forbidden(inherited) == ['IMPROVEMENT-BACKLOG.md']
    assert outside_allowed(task_paths) == [] and in_forbidden(task_paths) == []
    mutant = _paths(start, 'HEAD', cwd=repo)
    assert in_forbidden(mutant) == ['figures/palette.py']
    assert 'figures/palette.py' not in full


# ================================================================ SLOW-тесты (разбор SVG)

@pytest.mark.slow
@pytest.mark.parametrize('slug', MANIFEST_SLUGS)
def test_inv_vis15_slow_lesson_analysis_matches_report(slug):
    """VIS-15/16 (slow, по одному тесту на слаг): разбор SVG занятия равен разделу lessons отчёта."""
    report = load_report()
    cfg = load_config()
    manifests = {s: (d, m) for s, d, m in load_manifests()}
    directory, manifest = manifests[slug]
    if not (manifest.get('figures') or manifest.get('interact')):
        assert slug not in report['lessons'], slug
        return
    result = analyze_lesson(slug, directory, manifest, load_notebooks().get(slug), cfg, token_colors())
    assert slug in report['lessons'], slug
    assert result['lesson'] == report['lessons'][slug], slug


@pytest.mark.slow
def test_inv_vis15_vis46_slow_report_rebuild_is_byte_identical():
    """VIS-15/46 (slow): команда `python -m pytest tests/test_VIZ_figures.py -m slow -q` пересобирает отчёт;
    два независимых прогона генератора дают байт-равный JSON; артефакт записывается и совпадает с прогоном."""
    _CACHE.clear()
    first = build_report()
    text_first = report_json(first)
    _CACHE.clear()
    second = build_report()
    text_second = report_json(second)
    assert text_first == text_second, 'два прогона генератора дают разный JSON (VIS-46)'
    assert first['command'] == REPORT_COMMAND
    assert first['schema'] == SCHEMA
    manifests = load_manifests()
    assert first['fingerprint'] == fingerprint_of(manifests)
    assert report_problems(first, manifests) == [], report_problems(first, manifests)
    assert lesson_sum_problems(first) == [], lesson_sum_problems(first)
    write_report(first)
    assert REPORT_PATH.read_text(encoding='utf-8') == text_first
