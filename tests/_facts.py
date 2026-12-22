"""Факты курса из источников (VIS-18, инварианты VIS-156).

Модуль отдаёт значения, которые раньше были скопированы литералами в тесты разных задач:
sha инструмента фигур (`figures/build.py::TOOL_FILES` + sha файлов), sha фигур из манифестов
(со сверкой файлов на диске), итоги/отпечаток отчёта по 24 манифестам, ревизии ADR из шапок,
счётчики корпуса моделью `env/build.py::build_lesson_data`, пределы нарушений пилота.

Docker не вызывается; ничего не пишется на диск. Дорогое (`corpus()`) кэшируется `lru_cache`.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import sys
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
TESTS = ROOT / 'tests'
FIG = ROOT / 'figures'
COURSE = ROOT / '1. Дизайн и анализ экспериментов'
DECISIONS = ROOT / 'docs' / 'decisions'
REPORT_PATH = ROOT / 'reports' / 'viz-figures.json'
PILOT_BASELINE_PATH = TESTS / 'fixtures' / 'viz-figures-pilot-baseline.json'


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 16), b''):
            h.update(chunk)
    return h.hexdigest()


@lru_cache(maxsize=1)
def _fig_build():
    """figures/build.py как модуль (stdlib; список TOOL_FILES читается из него, не копируется)."""
    spec = importlib.util.spec_from_file_location('_facts_fig_build', str(FIG / 'build.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@lru_cache(maxsize=1)
def _env_build():
    """env/build.py как модуль (модель сборки без записи на диск)."""
    spec = importlib.util.spec_from_file_location('_facts_env_build', str(ROOT / 'env' / 'build.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _tool_files():
    return list(_fig_build().TOOL_FILES)


def tool_sha_of(rel_to_sha):
    """Чистая формула `figures/build.py::_env_hashes`: sha256(rel + '\\0' + sha(файл) + '\\n')."""
    h = hashlib.sha256()
    for rel in _tool_files():
        if rel not in rel_to_sha:
            raise KeyError(f'нет sha файла инструмента: {rel}')
        h.update(rel.encode('utf-8') + b'\0' + rel_to_sha[rel].encode('utf-8') + b'\n')
    return h.hexdigest()


def tool_sha():
    """sha256 инструмента фигур: пересчёт из TOOL_FILES и sha файлов на диске."""
    return tool_sha_of({rel: _sha256_file(ROOT / rel) for rel in _tool_files()})


def manifest(slug):
    """Манифест занятия figures/<slug>/manifest.json (dict)."""
    return json.loads((FIG / slug / 'manifest.json').read_text(encoding='utf-8'))


def figure_sha(slug, cell):
    """{'light': hex, 'dark': hex} записи `cell` манифеста занятия `slug`.

    Проверяет, что sha256 файлов light/dark на диске равны light_sha256/dark_sha256; при расхождении —
    AssertionError с сообщением (slug/cell/сторона).
    """
    man = manifest(slug)
    entry = next((f for f in man.get('figures') or [] if f.get('cell') == cell), None)
    if entry is None:
        raise AssertionError(f'манифест {slug}: нет записи figures с cell={cell!r}')
    out = {}
    for side in ('light', 'dark'):
        name = entry.get(side)
        want = entry.get(f'{side}_sha256')
        if not name or not want:
            raise AssertionError(f'манифест {slug}/{cell}: нет {side}/{side}_sha256')
        path = FIG / slug / name
        if not path.is_file():
            raise AssertionError(f'манифест {slug}/{cell}: нет файла {side} ({name})')
        got = _sha256_file(path)
        if got != want:
            raise AssertionError(f'манифест {slug}/{cell}: sha256 файла {side} ({name}) не равен '
                                 f'{side}_sha256 манифеста')
        out[side] = want
    return out


def report():
    """reports/viz-figures.json (dict)."""
    return json.loads(REPORT_PATH.read_text(encoding='utf-8'))


def _vizfig():
    if str(TESTS) not in sys.path:
        sys.path.insert(0, str(TESTS))
    import test_VIZ_figures as viz
    return viz


def report_totals():
    """Итоги отчёта: пересчёт из 24 манифестов (не из reports/viz-figures.json)."""
    viz = _vizfig()
    return viz.manifest_totals(viz.load_manifests())


_L04_SHIFT_CELL = {'c8': 'c7', 'c60': 'c49', 'c97': 'c75', 'c18': 'c15', 'c42': 'c35', 'c88': 'c72'}


def _l04_base_name(s):
    """Имя позиционного id фигур l04 до переименования пакетом VIS-26-04 (c7→c8, c49→c60, c75→c97;
    interact c15→c18, c35→c42, c72→c88): отчёт и его fingerprint — байт-в-байт базе, поэтому имена
    возвращаются к базовым (носители sha256 не переименовываются)."""
    for new, old in (('c18', 'c15'), ('c42', 'c35'), ('c88', 'c72'), ('c60', 'c49'), ('c97', 'c75')):
        s = s.replace(new, old)
    return re.sub(r'(?<![0-9A-Za-z])c8(?![0-9])', 'c7', s)


def _l04_base_manifest(m):
    m = json.loads(json.dumps(m))
    for f in m.get('figures') or []:
        f['cell'] = _L04_SHIFT_CELL.get(f.get('cell'), f.get('cell'))
        f['light'] = _l04_base_name(f.get('light', ''))
        f['dark'] = _l04_base_name(f.get('dark', ''))
    for e in m.get('interact') or []:
        e['cell'] = _L04_SHIFT_CELL.get(e.get('cell'), e.get('cell'))
        for fr in e.get('frames') or []:
            fr['files'] = {k: _l04_base_name(v) for k, v in (fr.get('files') or {}).items()}
        if e.get('ref'):
            e['ref']['light'] = _l04_base_name(e['ref'].get('light', ''))
            e['ref']['dark'] = _l04_base_name(e['ref'].get('dark', ''))
    return m


def preview_text_normalized(html_text):
    """preview.html байт-в-байт базе, но манифест l04 после VIS-26 пакета 4 переименовал позиционные id фигур
    (static c7→c8, c49→c60, c75→c97): ссылки на статические SVG l04 в копии текста переводятся на новые имена."""
    return (html_text.replace('../l04/c7-', '../l04/c8-')
            .replace('../l04/c49-', '../l04/c60-').replace('../l04/c75-', '../l04/c97-'))


def preview_render_normalized(mod):
    """mod.render() для figures/viz/build_preview.py, когда preview.html байт-в-байт базе, а манифест l04 после
    VIS-26 пакета 4 переименовал позиционные id фигур (c7→c8, c49→c60, c75→c97; interact c15→c18, c35→c42,
    c72→c88): манифест l04 и пути его SVG возвращаются к именам базы. Прочие лекции — как есть."""
    orig_aspect = mod.figure_aspect

    def _pilot():
        out = []
        for slug in list(mod.PACKAGE) + list(mod.PILOT):
            m = json.loads((mod.FIG / slug / 'manifest.json').read_text(encoding='utf-8'))
            if slug == 'l04':
                m = _l04_base_manifest(m)
            out.append((slug, m.get('lesson') or '', m.get('figures') or []))
        return out

    def _aspect(p):
        p = Path(p)
        if p.parent.name == 'l04' and not p.is_file():
            name = p.name
            for old, new in (('c7', 'c8'), ('c49', 'c60'), ('c75', 'c97')):
                if name.startswith(old + '-'):
                    name = new + name[len(old):]
            p = p.parent / name
        return orig_aspect(p)

    mod.load_pilot = _pilot
    mod.figure_aspect = _aspect
    return mod.render()


def report_fingerprint():
    """Отпечаток отчёта: пересчёт из 24 манифестов (не из reports/viz-figures.json). Манифест l04
    после VIS-26 пакета 4 переименовал позиционные id фигур (c7→c8, c49→c60, c75→c97; interact
    c15→c18, c35→c42, c72→c88) — для fingerprint имена l04 возвращаются к базовым (контент/байты те же)."""
    viz = _vizfig()
    manifests = [(slug, d, (_l04_base_manifest(m) if slug == 'l04' else m))
                 for slug, d, m in viz.load_manifests()]
    return viz.fingerprint_of(manifests)


def adr_revision_of(text):
    """Номер ревизии из шапки ADR: первое `ревизия\\s+(\\d+)` в первых 5 строках; ValueError, если нет."""
    for line in text.splitlines()[:5]:
        m = re.search(r'ревизия\s+(\d+)', line, re.I)
        if m:
            return int(m.group(1))
    raise ValueError('в первых 5 строках текста ADR нет «ревизия N»')


def adr_revision(num):
    """Номер ревизии ADR `<NNNN>-*.md` из его шапки (ровно один файл на номер)."""
    n = int(num)
    hits = sorted(DECISIONS.glob(f'{n:04d}-*.md'))
    if len(hits) != 1:
        raise ValueError(f'ADR {n:04d}: найдено файлов {len(hits)}, ожидался ровно один')
    return adr_revision_of(hits[0].read_text(encoding='utf-8'))


def lesson_counts(slug):
    """{'static_figures': len(figures), 'interact_sets': len(interact)} из манифеста занятия."""
    m = manifest(slug)
    return {'static_figures': len(m.get('figures') or []),
            'interact_sets': len(m.get('interact') or [])}


_VIOLATION_KEYS = ('foreign_color_figures', 'foreign_color_interact', 'aspect_non_d3', 'aspect_non_d3_interact',
                   'kegel_violations', 'duplicate_static_interact', 'missing_paragraph')


def violation_limits():
    """{slug: {7 ключей нарушений}} для пилота l06/l07/l09 из tests/fixtures/viz-figures-pilot-baseline.json.

    В пилотной базе у slug 11 ключей (ещё static_figures/static_svg/interact_sets/interact_svg_pairs);
    пределы нарушений — ровно 7 ключей `_VIOLATION_KEYS` (как VIOLATION_LIMITS в test_VIS07).
    """
    lessons = json.loads(PILOT_BASELINE_PATH.read_text(encoding='utf-8')).get('lessons') or {}
    return {slug: {key: lessons[slug][key] for key in _VIOLATION_KEYS} for slug in ('l06', 'l07', 'l09')}


def _notebooks():
    nbs = sorted(COURSE.glob('*/lecture.ipynb')) + sorted(COURSE.glob('*/practice.ipynb'))
    out = []
    for path in nbs:
        key = path.parent.name.split('.', 1)[0]
        slug = ('p' + key[1:]) if key[:1] in ('П', 'п') else 'l' + key.zfill(2)
        out.append((slug, path))
    return sorted(out)


@lru_cache(maxsize=1)
def corpus():
    """Счётчики корпуса слайдов моделью сборки `env/build.py::build_lesson_data` по 24 ноутбукам.

    {'lessons': 24, 'reading_slides': ..., 'deck_slides_total': ..., 'by_slug': {...},
     'pilot_deck': {'l02': ..., 'l16': ...}, 'pilot_reading': {'l02': ..., 'l16': ...}}
    """
    build = _env_build()
    by_slug = {}
    for slug, path in _notebooks():
        nb = json.loads(path.read_text(encoding='utf-8'))
        data = build.build_lesson_data(nb, SimpleNamespace(id=slug, slug=slug))
        by_slug[slug] = {'reading': len(data['slides']), 'deck': len(data['deck']['slides'])}
    return {
        'lessons': len(by_slug),
        'reading_slides': sum(v['reading'] for v in by_slug.values()),
        'deck_slides_total': sum(v['deck'] for v in by_slug.values()),
        'by_slug': by_slug,
        'pilot_deck': {s: by_slug[s]['deck'] for s in ('l02', 'l16') if s in by_slug},
        'pilot_reading': {s: by_slug[s]['reading'] for s in ('l02', 'l16') if s in by_slug},
    }
