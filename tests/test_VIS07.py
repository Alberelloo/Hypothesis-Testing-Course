"""VIS-07 — объясняющие ячейки лекций 06/07/09 (specs/VIS-07.md): новые ячейки на course_viz, перевыгонка трёх
занятий, слой PINNED_EDITS_VIS07, ре-бейзлайн пилотной базы и превью.

Инварианты:
  VIS-19  структурный + детектор       новые ячейки 06/07/09 с устойчивыми id l0N-*; существующие ячейки (source,
                                       outputs, cell_type, metadata, id) байт-в-байт равны базе 027243d (VIS-04).
                                       VIS-26 (пакет 6, specs/VIS-26-06.md §7.6): у 06 существующие равны базе, кроме
                                       аддитивного metadata.slideshow у 18 зарегистрированных меток; новые id 06 =
                                       5 VIS-07 + 25 vis26-06-* (слой PINNED_EDITS_VIS26); 07/09 — без изм.
  VIS-20  контентный (fast) + детектор числа в markdown «Что показывает вывод» == выводу названной code-ячейки по
                                       значению (numcheck/Q11, допуск по последнему знаку); источник — run-outputs.json
                                       (и/или сохранённые выводы ячейки); подмена числа — красная.
  VIS-21  структурный + исполняемость  interact-кадры в бюджетах: --verify --lesson 6/7/9 (без docker — skip);
                                       новых overrides в interact.json нет; статус/сетка новых interact[] — ok/static, <= grid.
  VIS-64  структурный + детектор       граница инструмента: дифф задачи не трогает TOOL_FILES, figures/build.py,
                                       restyle_gif/fix_dark_svg/build_preview, course_viz); tool_sha256 24 манифестов =
                                       _env_hashes(занятие)[2].
  VIS-65  структурный + исполняемость  свежесть 3 пилотных манифестов: tool/notebook/requirements sha256 = источникам,
                                       notebook_sha256 = sha256 ноутбука, cache_key сходится; --verify OK (без docker — skip).
  VIS-66  контентный (fast) + детекторы ядро 06/07: критерий 1 test_AI_core_untouched зелёный, слой PINNED_EDITS_VIS07
                                       регистрирует ровно новые ячейки 06/07 (якорь, sha256, exec), «## Источники»
                                       последняя и на якоре ENV-67.
  VIS-67  структурный (fast, JSON+HTML) отчёт/базы/превью согласованы: fingerprint == пересчёту, viz-figures-baseline.json
                                       байт-равен базе, пилотная база == отчёту и нарушения не выросли, preview.html
                                       содержит пары всех фигур пилота; детекторы подмен.
  VIS-68  структурный + детекторы      границы диффа START..<закрывающий VIS-07 круг 2> ⊆ «Разрешённые пути», путей
                                       из «Не входит» нет; детекторы списков и синтетической истории.
  VIS-69  статический + поведенческий  круг 2: ENV67-4 читает `after` из коммита ENV-67 (git), а не с диска;
                                       проверки «ровно +1», префикс ячеек и `sources_cell(before) is None` сохранены;
                                       варианты с `after = nb(path)` и без проверки +1 — красные.
"""
import ast
import copy
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import types
from pathlib import Path

import pytest

from exec_helpers import ROOT

import numcheck  # noqa: E402  (Q11: сверка чисел по значению)

COURSE = ROOT / '1. Дизайн и анализ экспериментов'
FIG = ROOT / 'figures'
TESTS = ROOT / 'tests'
REPORT_PATH = ROOT / 'reports' / 'viz-figures.json'
PILOT_BASELINE_PATH = TESTS / 'fixtures' / 'viz-figures-pilot-baseline.json'
VIZ_BASELINE_PATH = TESTS / 'fixtures' / 'viz-figures-baseline.json'
PREVIEW_HTML = FIG / 'viz' / 'preview.html'

PILOT_KEYS = ('06', '07', '09')
PILOT_SLUGS = ('l06', 'l07', 'l09')
SLUG = {'06': 'l06', '07': 'l07', '09': 'l09'}
BASE = '027243d'          # закрывающий коммит VIS-04 (specs/VIS-07.md, §Статус)
BASE_AI04 = 'd74dd70'     # база test_AI_core_untouched (content-accepted)
MANIFEST_SLUGS = 24
# Круг 2 VIS-07 (specs/VIS-07.md §Круг 2): ре-бейзлайн ENV-67 (`tests/test_ENV67.py`). Закрывающий коммит VIS-07
# заморожен на последнем коммите круга 2: дифф START..ROUND2_CLOSING включает tests/test_ENV67.py и ⊆ разрешённых путей.
ROUND2_CLOSING = 'e5747a8'
NEW_INSERT_BEFORE = {'06': 'b11-appendix', '07': '57f7a9f9f0ed', '09': 'b16-conclusion'}
ENV67_TEST_PATH = TESTS / 'test_ENV67.py'
ENV67_FUNC = 'test_env67_commit_adds_only_sources_cell'

NEW_CELLS = {
    '06': ['l06-design-plane-intro', 'l06-design-plane', 'l06-design-plane-result', 'l06-roi', 'l06-roi-result'],
    '07': ['l07-s-cloud-intro', 'l07-s-cloud', 'l07-s-cloud-result'],
    '09': ['l09-boundary-intro', 'l09-boundary', 'l09-boundary-result'],
}
RESULT_MD = {
    '06': {'l06-design-plane-result': 'l06-design-plane', 'l06-roi-result': 'l06-roi'},
    '07': {'l07-s-cloud-result': 'l07-s-cloud'},
    '09': {'l09-boundary-result': 'l09-boundary'},
}
# VIS-20: явный список производных Q11 (все числа наших markdown напечатаны в том же масштабе — "id").
VIS20_DERIVATIONS = ('id',)

TOOL_FILES = [
    'figures/runner.py', 'figures/restyle.py', 'figures/palette.py', 'figures/rc/matplotlibrc',
    'figures/style/dark.mplstyle', 'figures/heavy.json', 'figures/interact.json', 'figures/timeouts.json',
    'tests/exec_helpers.py',
]
TOOL_FORBIDDEN_RX = [
    r'^figures/(runner|restyle|palette|build|restyle_gif|fix_dark_svg)\.py$',
    r'^figures/rc/', r'^figures/style/',
    r'^figures/(heavy|interact|timeouts)\.json$',
    r'^figures/viz/build_preview\.py$',
    r'^course_viz/',
]


# ---------------------------------------------------------------- общие помощники

def _git(*args, cwd=ROOT):
    try:
        r = subprocess.run(['git', '-c', 'core.quotepath=off', *args], cwd=cwd, capture_output=True)
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


def _show(rev, rel):
    out = _git('show', f'{rev}:{rel}')
    return out


def _load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def _sha256_path(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 16), b''):
            h.update(chunk)
    return h.hexdigest()


def _cell_id(cell):
    return (cell.get('metadata') or {}).get('id') or cell.get('id')


def _src(cell):
    s = cell.get('source', '')
    return ''.join(s) if isinstance(s, list) else (s or '')


def _nb_path(key):
    return next(COURSE.glob(key + '*/lecture.ipynb'))


def _load_nb(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def _load_build():
    spec = importlib.util.spec_from_file_location('figures_build_vis07', str(FIG / 'build.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_test_module(name):
    spec = importlib.util.spec_from_file_location(name, str(TESTS / f'{name}.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------- VIS-19: новые ячейки и база

def vis19_problems(cur_nb, base_nb, key):
    """VIS-19: новые ячейки — ровно перечисленный список с устойчивыми id, непрерывным блоком в конце основного
    тела (перед «## Приложение…» в 06 — «## Заключения» там нет; перед «## 8. Выводы» 07; перед «## Заключение» 09),
    «## Источники» последняя; существующие ячейки (все JSON-ключи, включая outputs и metadata) равны базе 027243d;
    порядок существующих сохранён. VIS-26, пакет 6 (specs/VIS-26-06.md §7.6): для 06 существующие равны базе, кроме
    аддитивного metadata.slideshow ровно у 18 зарегистрированных меток VIS-26 (все slide); новые id 06 = 5 VIS-07 +
    25 vis26-06-* (запись слоя VIS-26); 5 VIS-07 по-прежнему непрерывным блоком в проекции без VIS-26-новых перед
    b11-appendix, metadata == {"id": cid}, top-level id. VIS-26, пакет 7 (specs/VIS-26-07.md §7): то же для 07 —
    существующие равны базе, кроме аддитивного metadata.slideshow ровно у 14 зарегистрированных меток VIS-26
    (все slide); новые id 07 = 3 VIS-07 + 19 vis26-07-* (без top-level id); 3 VIS-07 непрерывным блоком в проекции
    без VIS-26-новых перед 57f7a9f9f0ed, metadata == {"id": cid}. VIS-26, пакет 9 (specs/VIS-26-09.md §7): то же для 09 —
    существующие равны базе, кроме аддитивного metadata.slideshow ровно у 9 зарегистрированных меток VIS-26 (все slide);
    новые id 09 = 3 VIS-07 + 9 vis26-09-* (без top-level id); 3 VIS-07 непрерывным блоком в проекции без
    VIS-26-новых перед b16-conclusion, metadata == {"id": cid}."""
    problems = []
    base_ids = [_cell_id(c) for c in base_nb['cells']]
    cur_ids = [_cell_id(c) for c in cur_nb['cells']]
    new_ids = [cid for cid in cur_ids if cid not in base_ids]
    vis26_marks, vis26_new = ({}, {})
    if key in ('06', '07', '09'):
        # VIS-26, пакеты 6/7/9 (specs/VIS-26-06.md §5, specs/VIS-26-07.md §5, specs/VIS-26-09.md §5): метки существующих ячеек и новые md
        # vis26-<key>-* (без top-level id); слой VIS-26 имеет приоритет над базой 027243d (§7.6).
        ai = _load_test_module('test_AI_core_untouched')
        vis26_marks = {cid: rec for (k, cid), rec in ai.PINNED_EDITS_VIS26['marks'].items() if k == key}
        vis26_new = {cid: rec for (k, cid), rec in ai.PINNED_EDITS_VIS26['new'].items() if k == key}
        if len(cur_ids) != len(set(cur_ids)):
            problems.append(f'{key}: повторяющиеся id ячеек')
        unknown = sorted(set(new_ids) - set(NEW_CELLS[key]) - set(vis26_new))
        if unknown:
            problems.append(f'{key}: лишние новые id {unknown}')
        if set(new_ids) == set(NEW_CELLS[key]) | set(vis26_new):
            proj_cur = [cid for cid in cur_ids if cid not in vis26_new]
            proj_ids = [cid for cid in proj_cur if cid not in base_ids]
            if proj_ids != NEW_CELLS[key]:
                problems.append(f'{key}: новые ячейки VIS-07 {proj_ids} != {NEW_CELLS[key]}')
            else:
                idxs = [proj_cur.index(cid) for cid in proj_ids]
                if idxs != list(range(idxs[0], idxs[0] + len(idxs))):
                    problems.append(f'{key}: новые ячейки VIS-07 не непрерывным блоком ({idxs})')
                elif idxs[-1] + 1 >= len(proj_cur) or proj_cur[idxs[-1] + 1] != NEW_INSERT_BEFORE[key]:
                    after = proj_cur[idxs[-1] + 1] if idxs[-1] + 1 < len(proj_cur) else None
                    problems.append(f'{key}: блок новых VIS-07 не перед {NEW_INSERT_BEFORE[key]} (после блока {after!r})')
        else:
            problems.append(f'{key}: новые ячейки {new_ids} != {len(NEW_CELLS[key])} VIS-07 + {len(vis26_new)} VIS-26')
    else:
        if new_ids != NEW_CELLS[key]:
            problems.append(f'{key}: новые ячейки {new_ids} != {NEW_CELLS[key]}')
        else:
            idxs = [cur_ids.index(cid) for cid in new_ids]
            if idxs != list(range(idxs[0], idxs[0] + len(idxs))):
                problems.append(f'{key}: новые ячейки не непрерывным блоком ({idxs})')
            elif idxs[-1] + 1 >= len(cur_ids) or cur_ids[idxs[-1] + 1] != NEW_INSERT_BEFORE[key]:
                after = cur_ids[idxs[-1] + 1] if idxs[-1] + 1 < len(cur_ids) else None
                problems.append(f'{key}: блок новых ячеек не перед {NEW_INSERT_BEFORE[key]} (после блока {after!r})')
    if not cur_ids or cur_ids[-1] != f'l{key}-sources':
        problems.append(f'{key}: последняя ячейка {(cur_ids[-1] if cur_ids else None)!r} — не l{key}-sources')
    rest = [c for c in cur_nb['cells'] if _cell_id(c) in base_ids]
    if [ _cell_id(c) for c in rest] != base_ids:
        problems.append(f'{key}: состав/порядок существующих ячеек изменён')
    else:
        for b, c in zip(base_nb['cells'], rest):
            if key in ('06', '07', '09'):
                # VIS-26, пакеты 6/7/9: база + ровно зарегистрированный слайдшоу (06 — 18, 07 — 14, 09 — 9), прочее байт-в-байт
                b2 = copy.deepcopy(b)
                c2 = copy.deepcopy(c)
                bsw = (b2.get('metadata') or {}).pop('slideshow', None)
                csw = (c2.get('metadata') or {}).pop('slideshow', None)
                cid = _cell_id(b)
                want = vis26_marks[cid]['slideshow'] if cid in vis26_marks else bsw
                if csw != want:
                    problems.append(f'{key}: существующая ячейка {cid} slideshow {csw!r} != {want!r}')
                if b2 != c2:
                    diff = sorted(k for k in set(b2) | set(c2) if b2.get(k) != c2.get(k))
                    problems.append(f'{key}: существующая ячейка {cid} изменена ({diff})')
            elif b != c:
                diff = sorted(k for k in set(b) | set(c) if b.get(k) != c.get(k))
                problems.append(f'{key}: существующая ячейка {_cell_id(b)} изменена ({diff})')
    for c in cur_nb['cells']:
        cid = _cell_id(c)
        if cid in NEW_CELLS[key]:
            if not str(cid).startswith(f'l{key}-'):
                problems.append(f'{key}: id новой ячейки {cid!r} без префикса l{key}-')
            if c.get('metadata', {}).get('id') != cid:
                problems.append(f'{key}: metadata.id новой ячейки {cid!r} не совпадает с id')
            if key in ('06', '07', '09'):
                want_meta = {'id': cid}
                if key == '09' and cid in vis26_marks and vis26_marks[cid].get('slideshow'):
                    want_meta['slideshow'] = vis26_marks[cid]['slideshow']   # пакет 9: l09-boundary-intro помечен slide
                if c.get('metadata') != want_meta:
                    problems.append(f'{key}: metadata новой ячейки VIS-07 {cid!r} != {want_meta}')
                if key == '06' and c.get('id') != cid:
                    problems.append(f'{key}: top-level id новой ячейки {cid!r} не совпадает с metadata.id')
                if key in ('07', '09') and 'id' in c:
                    problems.append(f'{key}: top-level id у новой ячейки VIS-07 {cid!r}')
        if key in ('06', '07', '09') and cid in vis26_new:
            rec = vis26_new[cid]
            if c.get('metadata') != rec.get('metadata') or c.get('cell_type') != rec.get('cell_type'):
                problems.append(f'{key}: metadata/cell_type новой ячейки VIS-26 {cid!r} != слою')
            if 'id' in c:
                problems.append(f'{key}: top-level id у новой ячейки VIS-26 {cid!r}')
            if set(c) != {'cell_type', 'metadata', 'source'}:
                problems.append(f'{key}: ключи новой ячейки VIS-26 {cid!r}: {sorted(set(c))}')
            src = c.get('source') or ''
            src = ''.join(src) if isinstance(src, list) else src
            if hashlib.sha256(src.encode('utf-8')).hexdigest() != rec.get('sha256'):
                problems.append(f'{key}: source новой ячейки VIS-26 {cid!r} != sha слоя')
    return problems


def test_inv_vis19_new_cells_stable_and_existing_equal_base():
    """VIS-19: в 06/07/09 добавлены только перечисленные новые ячейки; существующие равны базе 027243d."""
    for key in PILOT_KEYS:
        rel = _nb_path(key).relative_to(ROOT).as_posix()
        base_bytes = _show(BASE, rel)
        assert base_bytes is not None, f'нет базы {BASE}:{rel}'
        base_nb = json.loads(base_bytes.decode('utf-8'))
        cur_nb = _load_nb(ROOT / rel)
        problems = vis19_problems(cur_nb, base_nb, key)
        assert problems == [], problems


def test_inv_vis19_detector_existing_cell_or_new_id_mutation_caught():
    """VIS-19, детектор: правка существующей ячейки (source/outputs/metadata), лишняя/пропавшая/переименованная
    новая ячейка — красные."""
    for key in PILOT_KEYS:
        rel = _nb_path(key).relative_to(ROOT).as_posix()
        base_nb = json.loads(_show(BASE, rel).decode('utf-8'))
        cur_nb = _load_nb(ROOT / rel)
        assert vis19_problems(cur_nb, base_nb, key) == []
        base_ids = {_cell_id(c) for c in base_nb['cells']}
        existing = next(c for c in cur_nb['cells'] if _cell_id(c) in base_ids and c.get('cell_type') == 'code')
        bad = copy.deepcopy(cur_nb)
        _pinned = next(c for c in bad['cells'] if _cell_id(c) == _cell_id(existing))
        _pinned['source'] = list(_pinned['source']) + ['# правка']
        assert vis19_problems(bad, base_nb, key), key
        bad = copy.deepcopy(cur_nb)
        _pinned = next(c for c in bad['cells'] if _cell_id(c) == _cell_id(existing))
        _pinned['outputs'] = [{'output_type': 'stream', 'name': 'stdout', 'text': ['x']}]
        assert vis19_problems(bad, base_nb, key), key
        bad = copy.deepcopy(cur_nb)
        new_cell = next(c for c in bad['cells'] if _cell_id(c) == NEW_CELLS[key][0])
        new_cell['metadata']['id'] = 'l0x-переименовано'
        assert vis19_problems(bad, base_nb, key), key
        bad = copy.deepcopy(cur_nb)
        bad['cells'].append({'cell_type': 'markdown', 'metadata': {'id': 'l06-лишняя'}, 'source': ['x']})
        assert vis19_problems(bad, base_nb, key), key
        bad = copy.deepcopy(cur_nb)
        bad['cells'] = [c for c in bad['cells'] if _cell_id(c) != NEW_CELLS[key][-1]]
        assert vis19_problems(bad, base_nb, key), key
        # metadata существующей ячейки — часть байт-равенства
        bad = copy.deepcopy(cur_nb)
        _pinned = next(c for c in bad['cells'] if _cell_id(c) == _cell_id(existing))
        _pinned.setdefault('metadata', {})['vis07-mutation'] = True
        assert vis19_problems(bad, base_nb, key), key
        # блок новых ячеек перенесён в конец (после «Источники») — не на своём месте
        bad = copy.deepcopy(cur_nb)
        moved = [c for c in bad['cells'] if _cell_id(c) in NEW_CELLS[key]]
        bad['cells'] = [c for c in bad['cells'] if _cell_id(c) not in NEW_CELLS[key]] + moved
        assert vis19_problems(bad, base_nb, key), key
        # блок новых ячеек разорван: существующая ячейка-якорь вставлена внутрь блока (порядок новых id сохранён)
        bad = copy.deepcopy(cur_nb)
        ids = [_cell_id(c) for c in bad['cells']]
        anchor = bad['cells'].pop(ids.index(NEW_INSERT_BEFORE[key]))
        bad['cells'].insert(ids.index(NEW_CELLS[key][0]) + 1, anchor)
        assert vis19_problems(bad, base_nb, key), key


# ---------------------------------------------------------------- VIS-20: числа markdown == вывод

def _code_cell_outputs(key, code_id):
    """Выводы code-ячейки для numcheck — сохранённые в ноутбуке (в git; надёжный путь). `run-outputs.json`
    перевыгонки лежит в `.gitignore` и используется только для сверки согласованности (`_run_outputs_entry`)."""
    nb = _load_nb(_nb_path(key))
    cell = next((c for c in nb['cells'] if _cell_id(c) == code_id), None)
    assert cell is not None, f'{key}: нет code-ячейки {code_id}'
    return {'cell_type': 'code', 'outputs': cell.get('outputs') or []}


def _run_outputs_entry(slug, code_id):
    """Запись `run-outputs.json` для code-ячейки (или None: файла нет — чистый клон; это допустимо)."""
    ro_path = FIG / slug / 'run-outputs.json'
    if not ro_path.is_file():
        return None
    ro = _load_json(ro_path)
    return next((c for c in ro if c.get('cell_id') == code_id), None)


def vis20_problems(md_text, code_cell):
    """VIS-20: числа markdown, не подтверждённые по значению выводом названной code-ячейки (Q11/numcheck)."""
    tokens = [m.group(0) for m in numcheck.NUM_RE.finditer(md_text)]
    return numcheck.unconfirmed(tokens, [code_cell], VIS20_DERIVATIONS)


def vis20_tokens(md_text):
    return [m.group(0) for m in numcheck.NUM_RE.finditer(md_text)]


def test_inv_vis20_markdown_numbers_confirmed_by_code_output():
    """VIS-20: каждое число в новых markdown «Что показывает вывод» подтверждено выводом названной code-ячейки."""
    for key in PILOT_KEYS:
        nb = _load_nb(_nb_path(key))
        by_id = {_cell_id(c): c for c in nb['cells']}
        for md_id, code_id in RESULT_MD[key].items():
            md_text = _src(by_id[md_id])
            assert 'Что показывает вывод' in md_text, md_id
            assert vis20_tokens(md_text), md_id
            problems = vis20_problems(md_text, _code_cell_outputs(key, code_id))
            assert problems == [], f'{key}/{md_id} -> {code_id}: {problems}'


def test_inv_vis20_run_outputs_agree_with_notebook_outputs():
    """VIS-20: run-outputs.json перевыгонки (в .gitignore) не противоречит сохранённым выводам ноутбука; если файла
    нет (чистый клон), источником остаются сохранённые выводы — тест от файла не зависит."""
    for key in PILOT_KEYS:
        for code_id in RESULT_MD[key].values():
            cell = _code_cell_outputs(key, code_id)
            entry = _run_outputs_entry(SLUG[key], code_id)
            if entry is None:
                continue
            assert numcheck._output_text(entry) == numcheck._output_text(cell), (key, code_id)


def test_inv_vis20_detector_substituted_number_caught():
    """VIS-20, детектор: подмена числа в markdown «Что показывает вывод» на число вне вывода — красная."""
    for key in PILOT_KEYS:
        nb = _load_nb(_nb_path(key))
        by_id = {_cell_id(c): c for c in nb['cells']}
        for md_id, code_id in RESULT_MD[key].items():
            md_text = _src(by_id[md_id])
            code_cell = _code_cell_outputs(key, code_id)
            assert vis20_problems(md_text, code_cell) == []
            mutated = re.sub(numcheck.NUM_RE, '999', md_text, count=1)
            assert mutated != md_text
            assert vis20_problems(mutated, code_cell), (key, md_id)


# ---------------------------------------------------------------- VIS-21: interact-кадры и бюджеты

def interact_problems(manifests, grid):
    """VIS-21: новые interact[] (l07-s-cloud, l09-boundary) имеют статус ok/static закрытого множества и сетку ≤ grid."""
    problems = []
    statuses = {'ok', 'static'}
    for slug, cell in (('l07', 'l07-s-cloud'), ('l09', 'l09-boundary')):
        manifest = manifests.get(slug)
        if manifest is None:
            problems.append(f'{slug}: нет манифеста')
            continue
        entries = [e for e in (manifest.get('interact') or []) if e.get('cell') == cell]
        if len(entries) != 1:
            problems.append(f'{slug}/{cell}: записей interact {len(entries)} (ожидалась 1)')
            continue
        e = entries[0]
        if e.get('status') not in statuses:
            problems.append(f'{slug}/{cell}: статус {e.get("status")!r} вне {sorted(statuses)}')
        if e.get('status') == 'ok':
            grid_values = e.get('grid') or []
            if len(grid_values) > grid:
                problems.append(f'{slug}/{cell}: сетка {len(grid_values)} > grid {grid}')
            frames = e.get('frames') or []
            if len(frames) != len(grid_values):
                problems.append(f'{slug}/{cell}: кадров {len(frames)} != сетке {len(grid_values)}')
    return problems


def override_problems(cfg_text, base_text):
    """VIS-21: `figures/interact.json` не изменён против базы (новых overrides нет); сравнение по JSON-структуре."""
    problems = []
    cfg = json.loads(cfg_text)
    if cfg != json.loads(base_text):
        problems.append('figures/interact.json изменён относительно базы (новые overrides запрещены)')
    if cfg.get('overrides'):
        problems.append(f'figures/interact.json: overrides не пуст: {cfg.get("overrides")!r}')
    return problems


def test_inv_vis21_interact_budgets_and_no_overrides():
    """VIS-21: interact.json не тронут (overrides пуст), новые interact[] в закрытом множестве статусов и сетке ≤ grid."""
    cfg_path = FIG / 'interact.json'
    base_text = _show(BASE, 'figures/interact.json')
    assert base_text is not None
    assert override_problems(cfg_path.read_text(encoding='utf-8'), base_text.decode('utf-8')) == []
    cfg = _load_json(cfg_path)
    grid = int(cfg.get('grid', 20))
    manifests = {slug: _load_json(FIG / slug / 'manifest.json') for slug in ('l06', 'l07', 'l09')}
    assert interact_problems(manifests, grid) == []


def test_inv_vis21_detector_bad_status_or_override_caught():
    """VIS-21, детектор: статус вне закрытого множества, сетка больше grid, лишний override — красные."""
    cfg = _load_json(FIG / 'interact.json')
    grid = int(cfg.get('grid', 20))
    manifests = {slug: _load_json(FIG / slug / 'manifest.json') for slug in ('l07', 'l09')}
    assert interact_problems(manifests, grid) == []
    bad = copy.deepcopy(manifests)
    entry = next(e for e in bad['l07']['interact'] if e['cell'] == 'l07-s-cloud')
    entry['status'] = 'weird'
    assert interact_problems(bad, grid)
    bad = copy.deepcopy(manifests)
    entry = next(e for e in bad['l09']['interact'] if e['cell'] == 'l09-boundary')
    entry['grid'] = list(entry['grid']) + [{'index': len(entry['grid']), 'value': 'x'}]
    assert interact_problems(bad, grid)
    base_text = _show(BASE, 'figures/interact.json').decode('utf-8')
    cfg_base = json.loads(base_text)
    cfg_bad = copy.deepcopy(cfg_base)
    cfg_bad['overrides'] = [{'lesson': 'l07', 'cell': 'l07-s-cloud', 'grid': 5}]
    assert override_problems(json.dumps(cfg_bad), base_text)


def test_inv_vis21_new_interact_frames_shape_and_budgets_native():
    """VIS-21: реальная форма новых interact-наборов (l07-s-cloud — 20 PNG-кадров + ref = 42 файла; l09-boundary —
    4 SVG-кадра + ref = 10 файлов) и бюджеты `interact.json` через ту же `_verify_interact`, что в `--verify`
    (без docker: не зависит от id образа; проверяет call/lesson/course/svg_call, sha256 и сетку)."""
    build = _load_build()
    for slug in PILOT_SLUGS:
        out = FIG / slug
        manifest = _load_json(out / 'manifest.json')
        assert build._verify_interact(out, manifest) == [], slug
    expected = {'l07': ('l07-s-cloud', 20, 'png', 42), 'l09': ('l09-boundary', 4, 'svg', 10)}
    for slug, (cell, n_frames, kind, n_files) in expected.items():
        manifest = _load_json(FIG / slug / 'manifest.json')
        entry = next(e for e in manifest['interact'] if e.get('cell') == cell)
        assert len(entry['grid']) == n_frames, (slug, cell)
        assert len(entry['frames']) == n_frames, (slug, cell)
        assert {f['kind'] for f in entry['frames']} == {kind}, (slug, cell)
        files = [p for p in (FIG / slug / 'interact').iterdir() if p.is_file() and p.name.startswith(cell + '__')]
        assert len(files) == n_files, (slug, cell, len(files))
        assert {p.suffix for p in files} == {'.' + kind}, (slug, cell)
        assert entry.get('ref'), (slug, cell)


def test_inv_vis21_detector_budget_overrun_caught(monkeypatch):
    """VIS-21, детектор: превышение бюджетов call/svg_call/lesson — проблема `_verify_interact` (та же проверка,
    что в `--verify`); лимиты подменяются в памяти, `interact.json` не правится."""
    build = _load_build()
    orig = build._load_interact_cfg

    def tight():
        cfg = orig()
        limits = dict(cfg.get('limits') or {})
        limits.update(call_mb=0.001, svg_call_mb=0.001, lesson_mb=0.001)
        cfg['limits'] = limits
        return cfg

    monkeypatch.setattr(build, '_load_interact_cfg', tight)
    for slug in ('l07', 'l09'):
        out = FIG / slug
        manifest = _load_json(out / 'manifest.json')
        problems = build._verify_interact(out, manifest)
        assert any('файлы вызова' in p for p in problems), (slug, problems)
        assert any('файлы занятия' in p for p in problems), (slug, problems)
        if slug == 'l09':
            assert any('SVG-кадры' in p for p in problems), (slug, problems)


@pytest.mark.parametrize('key', PILOT_KEYS)
def test_inv_vis21_verify_interact_budgets(key):
    """VIS-21 (исполняемость): `figures/build.py --verify --lesson 6/7/9` OK (нужен docker; без docker — skip)."""
    if not shutil.which('docker'):
        pytest.skip('build.py --verify сверяет id docker-образа (нужен docker)')
    r = subprocess.run([sys.executable, str(FIG / 'build.py'), '--lesson', key, '--verify'],
                       cwd=str(ROOT), capture_output=True, timeout=300)
    out = (r.stdout + r.stderr).decode('utf-8', errors='replace')
    assert r.returncode == 0, f'{key}: {out}'


# ---------------------------------------------------------------- границы задачи (VIS-64/VIS-68)

def _first_commit_adding(rel, after, cwd=ROOT):
    out = _git('log', '--format=%H', '--reverse', f'{after}..HEAD', '--', rel, cwd=cwd)
    if out is None:
        return None
    lines = [ln.strip() for ln in out.decode('utf-8').splitlines() if ln.strip()]
    return lines[0] if lines else None


def _start_commit(cwd=ROOT, after=BASE):
    return _first_commit_adding('specs/VIS-07.md', after, cwd=cwd)


def _closing_commit(cwd=ROOT, start=None):
    """Закрывающий коммит VIS-07. Для рабочего репозитория — замороженный коммит круга 2 (ROUND2_CLOSING):
    дифф START..ROUND2_CLOSING включает tests/test_ENV67.py (ре-бейзлайн ENV-67) и не зависит от последующих
    коммитов (ревьюер, закрытие, другие задачи). Для синтетической истории — первый коммит после START,
    добавивший tests/test_VIS07.py; до коммита — None."""
    start = start or _start_commit(cwd=cwd)
    if start is None:
        return None
    if Path(cwd).resolve() == ROOT.resolve():
        return ROUND2_CLOSING
    out = _git('log', '--format=%H', '--reverse', f'{start}..HEAD', '--', 'tests/test_VIS07.py', cwd=cwd)
    if out is None:
        return None
    lines = [ln.strip() for ln in out.decode('utf-8').splitlines() if ln.strip()]
    return lines[0] if lines else None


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


def _task_paths(cwd=ROOT, start=None):
    start = start or _start_commit(cwd=cwd)
    if start is None:
        return None
    end = _closing_commit(cwd=cwd, start=start)
    return _paths(start, end, cwd=cwd) if end else _paths(start, cwd=cwd)


ALLOWED_RX = [
    r'^specs/VIS-07\.md$',
    r'^tests/test_VIS07\.py$',
    r'^tests/test_AI_core_untouched\.py$',
    r'^tests/test_VIS06\.py$',
    r'^tests/test_ENV01\.py$',
    r'^tests/test_ENV67\.py$',
    r'^tests/README\.md$',
    r'^1\. Дизайн и анализ экспериментов/(06|07|09)[^/]*/lecture\.ipynb$',
    r'^figures/(l06|l07|l09)/',
    r'^figures/viz/preview\.html$',
    r'^reports/viz-figures\.json$',
    r'^tests/fixtures/viz-figures-pilot-baseline\.json$',
    r'^reports/(coder|tester|reviewer)-VIS-07\.md$',
    r'^reports/cycles/VIS-07-.*\.json$',
]
FORBIDDEN_RX = [
    r'^figures/(runner|restyle|restyle_gif|fix_dark_svg|build|palette)\.py$',
    r'^figures/rc/', r'^figures/style/', r'^figures/fonts/',
    r'^figures/(heavy|interact|timeouts)\.json$',
    r'^figures/viz/(?!preview\.html$)',
    r'^course_viz/',
    r'^tests/exec_helpers\.py$',
    r'^tests/test_VIZ_figures\.py$', r'^tests/viz-figures-config\.json$',
    r'^tests/fixtures/viz-figures-baseline\.json$',
    r'^tests/test_VIS01\.py$', r'^tests/test_VIS02b\.py$', r'^tests/test_VIS03\.py$',
    r'^env/', r'^design/', r'^site/', r'^docs/decisions/',
    r'^IMPROVEMENT-BACKLOG\.md$', r'^docs/PROGRESS\.md$', r'^README\.md$',
    r'^1\. Дизайн и анализ экспериментов/(?!(?:06|07|09)[^/]*/lecture\.ipynb$)[^/]+/(?:lecture|practice)\.ipynb$',
]


def outside_allowed(paths):
    return [p for p in paths if not any(re.match(rx, p) for rx in ALLOWED_RX)]


def in_forbidden(paths):
    return [p for p in paths if any(re.search(rx, p) for rx in FORBIDDEN_RX)]


def tool_sha_problems(manifests, build):
    """VIS-64: tool_sha256 каждого манифеста = _env_hashes(занятие)[2]."""
    problems = []
    for path, manifest in manifests:
        lesson = build._find_lesson(manifest['slug'])
        tool_sha = build._env_hashes(lesson)[2]
        if manifest.get('tool_sha256') != tool_sha:
            problems.append(f'{path.parent.name}: tool_sha256 != _env_hashes(занятие)[2]')
    return problems


def _manifests():
    paths = sorted(p for p in FIG.glob('*/manifest.json') if re.fullmatch(r'(l\d{2}|p\d)', p.parent.name))
    return [(p, _load_json(p)) for p in paths]


def test_inv_vis64_tool_boundary_and_tool_sha():
    """VIS-64: дифф задачи не трогает TOOL_FILES/build.py/restyle_gif/fix_dark_svg/build_preview/course_viz;
    tool_sha256 всех 24 манифестов = _env_hashes(занятие)[2]."""
    build = _load_build()
    assert TOOL_FILES == build.TOOL_FILES, (TOOL_FILES, build.TOOL_FILES)
    task = _task_paths()
    if task is None:
        pytest.skip('нет git-объектов для диффа VIS-07')
    assert task, 'дифф VIS-07 пуст — граничный тест не проверил бы ничего'
    hits = [p for p in task if any(re.search(rx, p) for rx in TOOL_FORBIDDEN_RX)]
    assert hits == [], f'затронут инструмент: {hits}'
    manifests = _manifests()
    assert len(manifests) == MANIFEST_SLUGS, [p.as_posix() for p, _ in manifests]
    assert tool_sha_problems(manifests, build) == []


def test_inv_vis64_detector_tool_paths_and_bad_tool_sha_caught():
    """VIS-64, детектор: путь TOOL_FILES/build.py/course_viz — forbidden; подменённый tool_sha256 — проблема."""
    for path in ('figures/runner.py', 'figures/interact.json', 'figures/build.py', 'figures/restyle_gif.py',
                 'figures/fix_dark_svg.py', 'figures/viz/build_preview.py', 'course_viz/archetypes.py'):
        assert in_forbidden([path]), path
        assert outside_allowed([path]), path
    build = _load_build()
    manifests = _manifests()
    assert tool_sha_problems(manifests, build) == []
    bad = [(path, dict(m, tool_sha256='0' * 64)) for path, m in manifests]
    problems = tool_sha_problems(bad, build)
    assert len(problems) == len(manifests)


# ---------------------------------------------------------------- VIS-65: свежесть пилотных манифестов

def manifest_freshness_problems(slug, manifest, build, req_path):
    """VIS-65: свежесть одного пилотного манифеста (пустой список = норма)."""
    problems = []
    lesson = build._find_lesson(slug)
    nb_sha, req_sha, tool_sha = build._env_hashes(lesson)
    nb_path = build._nb_path(lesson)
    if manifest.get('slug') != slug:
        problems.append(f'{slug}: slug в манифесте {manifest.get("slug")!r}')
    if manifest.get('tool_sha256') != tool_sha:
        problems.append(f'{slug}: tool_sha256 != _env_hashes(занятие)[2]')
    if manifest.get('notebook_sha256') != nb_sha:
        problems.append(f'{slug}: notebook_sha256 != _env_hashes(занятие)[0]')
    if manifest.get('notebook_sha256') != _sha256_path(nb_path):
        problems.append(f'{slug}: notebook_sha256 != sha256(ноутбука) (ENV-1)')
    if manifest.get('requirements_sha256') != req_sha:
        problems.append(f'{slug}: requirements_sha256 != sha256(requirements-tests.txt)')
    if manifest.get('requirements_sha256') != _sha256_path(req_path):
        problems.append(f'{slug}: requirements_sha256 != sha256(requirements-tests.txt)')
    docker_id = manifest.get('docker_image_id') or ''
    if manifest.get('cache_key') != build._cache_key(nb_sha, req_sha, tool_sha, docker_id):
        problems.append(f'{slug}: cache_key не сходится с хешами манифеста')
    if not build._manifest_ok(FIG / slug / 'manifest.json', manifest.get('cache_key')):
        problems.append(f'{slug}: _manifest_ok — файлы фигур/кадров манифеста не на месте')
    return problems


def test_inv_vis65_pilot_manifests_are_fresh():
    """VIS-65: 3 пилотных манифеста свежие; 24 манифеста, 24 ноутбука, 23 слага — как прежде."""
    build = _load_build()
    req_path = TESTS / 'requirements-tests.txt'
    manifests = _manifests()
    assert len(manifests) == MANIFEST_SLUGS
    notebooks = [p for p in COURSE.iterdir() if p.is_dir()
                 and ((p / 'lecture.ipynb').is_file() or (p / 'practice.ipynb').is_file())]
    assert len(notebooks) == 24, len(notebooks)
    problems = []
    for slug in PILOT_SLUGS:
        path = FIG / slug / 'manifest.json'
        assert path.is_file(), f'нет {path}'
        problems += manifest_freshness_problems(slug, _load_json(path), build, req_path)
    assert problems == [], problems
    report = _load_json(REPORT_PATH)
    assert report['totals']['lessons_with_figures'] == 23
    assert report['totals']['interact_sets'] == sum(len(m.get('interact') or []) for _, m in manifests)
    assert report['totals']['static_figures'] == sum(len(m.get('figures') or []) for _, m in manifests)


def test_inv_vis65_detector_stale_manifest_caught():
    """VIS-65, детектор: подмена tool/notebook/requirements sha256 или cache_key — проблема."""
    build = _load_build()
    req_path = TESTS / 'requirements-tests.txt'
    base = _load_json(FIG / 'l06' / 'manifest.json')
    assert manifest_freshness_problems('l06', base, build, req_path) == []
    for key in ('tool_sha256', 'notebook_sha256', 'requirements_sha256'):
        bad = dict(base, **{key: '0' * 64})
        assert manifest_freshness_problems('l06', bad, build, req_path), key
    assert manifest_freshness_problems('l06', dict(base, cache_key='0' * 64), build, req_path)


@pytest.mark.parametrize('key', PILOT_KEYS)
def test_inv_vis65_verify_manifest_ok(key):
    """VIS-65 (исполняемость): `figures/build.py --verify --lesson 6/7/9` OK (без docker — skip)."""
    if not shutil.which('docker'):
        pytest.skip('build.py --verify сверяет id docker-образа (нужен docker)')
    r = subprocess.run([sys.executable, str(FIG / 'build.py'), '--lesson', key, '--verify'],
                       cwd=str(ROOT), capture_output=True, timeout=300)
    out = (r.stdout + r.stderr).decode('utf-8', errors='replace')
    assert r.returncode == 0, f'{key}: {out}'


# ---------------------------------------------------------------- VIS-66: ядро 06/07 и сторожа

def test_inv_vis66_core_layer_and_sources_anchor():
    """VIS-66: критерий 1 по 06/07 зелёный; PINNED_EDITS_VIS07 регистрирует ровно новые ячейки 06/07; «## Источники»
    последняя и на якоре ENV-67; test_ENV67 для 06/07 зелёный."""
    ai = _load_test_module('test_AI_core_untouched')
    assert ai.VIS07_TASK == 'VIS-07' and ai.VIS07_KEYS == ['06', '07']
    for key in ('06', '07'):
        new = ai._pinned_vis07_new_cells(key)
        assert list(new) == NEW_CELLS[key], (key, list(new))
        nb = _load_nb(_nb_path(key))
        assert ai._pinned_vis07_new_cell_errors(f'{key}: lecture.ipynb', key, nb, new) == []
        ids = [_cell_id(c) for c in nb['cells']]
        assert ids[-1] == f'l{key}-sources'
        assert ai._at_anchor(ids, f'l{key}-sources', 'gen056' if key == '06' else '57f7a9f9f0ed')
    assert ai._pinned_vis07_new_cells('09') == {}
    assert ai._pinned_vis07_layer_errors(ai.BASE, keys=['06', '07']) == []
    assert ai.core_files_errors(ai.BASE, ROOT, keys=['06', '07']) == []
    env67 = _load_test_module('test_ENV67')
    for key in ('06', '07'):
        folder = next(COURSE.glob(key + '*/'))
        assert env67.sources_errors(folder, _load_nb(folder / 'lecture.ipynb'),
                                    (folder / 'README.md').read_text(encoding='utf-8')) == [], key


def test_inv_vis66_detector_shifted_or_deleted_new_cell_caught(tmp_path):
    """VIS-66, детектор: сдвинутая новая ячейка — красная критерию 1 (слой); удалённая — защите записи."""
    ai = _load_test_module('test_AI_core_untouched')
    for key in ('06', '07'):
        nb = _load_nb(_nb_path(key))
        new = ai._pinned_vis07_new_cells(key)
        ids = [_cell_id(c) for c in nb['cells']]
        cid = NEW_CELLS[key][0]
        rec = new[cid]
        bad = copy.deepcopy(nb)
        bad['cells'].insert(ids.index(rec['after']), bad['cells'].pop(ids.index(cid)))
        errs = ai._pinned_vis07_new_cell_errors(f'{key}: lecture.ipynb', key, bad, new)
        assert any(cid in e and 'не после' in e for e in errs), (key, errs)
        # удалённая новая ячейка: критерий 1 её не видит, защита слоя — видит
        folder = next(COURSE.glob(key + '*/'))
        root = tmp_path / f'repo-{key}'
        dest = root / ai._folder(ai.BASE, key)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(folder, dest)
        nb_path = dest / 'lecture.ipynb'
        gone = _load_nb(nb_path)
        gone['cells'] = [c for c in gone['cells'] if _cell_id(c) != cid]
        nb_path.write_text(json.dumps(gone, ensure_ascii=False), encoding='utf-8')
        layer = ai._pinned_vis07_layer_errors(ai.BASE, head=root, keys=[key])
        assert f'запись {cid}: новой ячейки нет на дереве' in layer, (key, layer)
        # слой не ослабляет критерий 1: правка существующей ячейки (вне записи) — по-прежнему красная
        root2 = tmp_path / f'existing-{key}'
        dest2 = root2 / ai._folder(ai.BASE, key)
        dest2.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(folder, dest2)
        nb2 = _load_nb(dest2 / 'lecture.ipynb')
        existing = next(c for c in nb2['cells'] if _cell_id(c) and _cell_id(c) not in new
                        and c.get('cell_type') == 'markdown')
        src = existing.get('source')
        existing['source'] = (list(src) + ['# правка вне записи']) if isinstance(src, list) \
            else (src or '') + '# правка вне записи'
        (dest2 / 'lecture.ipynb').write_text(json.dumps(nb2, ensure_ascii=False), encoding='utf-8')
        errs = ai.core_files_errors(ai.BASE, root2, keys=[key])
        assert any('source изменён' in e for e in errs), (key, errs)


# ---------------------------------------------------------------- VIS-67: отчёт, базы, превью

def vis67_counter_problems(report, pilot_baseline):
    """VIS-67: счётчики пилотной базы == разделам отчёта (все 11 ключей)."""
    problems = []
    for slug in PILOT_SLUGS:
        cur = (report.get('lessons') or {}).get(slug) or {}
        base = (pilot_baseline.get('lessons') or {}).get(slug) or {}
        if not base:
            problems.append(f'{slug}: нет раздела в пилотной базе')
            continue
        for key, value in base.items():
            if cur.get(key) != value:
                problems.append(f'{slug}.{key}: отчёт {cur.get(key)!r} != базе {value!r}')
    return problems


VIOLATION_LIMITS = __import__('_facts').violation_limits()   # VIS-18: пилотная база, 7 ключей на slug


def vis67_report_problems(report, pilot_baseline, preview_text, preview_dir, manifests_dict):
    """VIS-67: отчёт пересобран (fingerprint/суммы), пилотная база == отчёту и нарушения ≤ прежних, preview.html
    содержит пары всех фигур пилота."""
    problems = []
    import test_VIZ_figures as viz
    manifests = viz.load_manifests()
    if report.get('fingerprint') != viz.fingerprint_of(manifests):
        problems.append('reports/viz-figures.json: fingerprint != пересчёту по 24 манифестам')
    problems += [f'отчёт: {p}' for p in viz.report_problems(report, manifests)]
    problems += vis67_counter_problems(report, pilot_baseline)
    for slug in PILOT_SLUGS:
        cur = (report.get('lessons') or {}).get(slug) or {}
        for key, limit in VIOLATION_LIMITS[slug].items():
            if cur.get(key, limit + 1) > limit:
                problems.append(f'{slug}.{key}: {cur.get(key)} > предела {limit}')
    pilot = {s: manifests_dict.get(s) for s in PILOT_SLUGS}
    import test_VIS06 as vis06
    problems += [f'превью: {p}' for p in vis06.preview_problems(preview_text, preview_dir, pilot)]
    for slug in PILOT_SLUGS:
        manifest = manifests_dict.get(slug) or {}
        for fig in manifest.get('figures') or []:
            if Path(fig['light']).suffix.lower() == '.svg':
                for side in ('light', 'dark'):
                    if fig[side] not in preview_text:
                        problems.append(f'превью: нет {slug}/{fig[side]}')
    return problems


def test_inv_vis67_report_baselines_preview_consistent():
    """VIS-67: отчёт пересобран, база нарушений — схема/ключи, храповик отчёта ≤ базы (after ∈ VIS-02b/VIS-16/VIS-17),
    пилотная база == отчёту, превью — пары всех фигур пилота, test_VIS06 логически зелёный."""
    report = _load_json(REPORT_PATH)
    pilot_baseline = _load_json(PILOT_BASELINE_PATH)
    baseline = _load_json(VIZ_BASELINE_PATH)
    assert baseline.get('schema') == 1
    assert set(baseline.get('violations') or {}) == {
        'kegel', 'foreign_color', 'aspect_non_d3', 'duplicate_static_interact', 'missing_paragraph'}
    # VIS-26, пакет 4 (уточнение формана №3): после VIS-25/VIS-26 baseline['after'] фактически равен VIS-26
    # (в истории — VIS-02b/VIS-16/VIS-17/VIS-22/VIS-25/VIS-26); набор расширен только фактическими значениями
    assert baseline.get('after') in {'VIS-02b', 'VIS-16', 'VIS-17', 'VIS-22', 'VIS-25', 'VIS-26', 'VIS-23', 'VIS-24', 'VIS-21'}, \
        baseline.get('after')
    import test_VIZ_figures as vizbase
    assert vizbase.ratchet_problems(report['violations'], baseline['violations']) == [], \
        'нарушения выросли против tests/fixtures/viz-figures-baseline.json (VIS-17)'
    assert pilot_baseline['pilot_slugs'] == list(PILOT_SLUGS)
    assert len(pilot_baseline['foreign_color_exceptions']) == 4
    manifests_dict = {p.parent.name: _load_json(p) for p in FIG.glob('*/manifest.json')
                      if re.fullmatch(r'(l\d{2}|p\d)', p.parent.name)}
    preview_text = PREVIEW_HTML.read_text(encoding='utf-8')
    problems = vis67_report_problems(report, pilot_baseline, preview_text, PREVIEW_HTML.parent, manifests_dict)
    assert problems == [], problems
    import test_VIS06 as vis06
    assert vis06.pilot_ratchet_problems(report, pilot_baseline) == []
    assert vis06.foreign_color_problems(report, pilot_baseline) == []
    svg_pairs = sum(1 for s in PILOT_SLUGS for f in (manifests_dict[s].get('figures') or [])
                    if Path(f['light']).suffix.lower() == '.svg')
    assert svg_pairs == 19, svg_pairs


def test_inv_vis67_detector_stale_report_baseline_preview_caught():
    """VIS-67, детектор: подмена fingerprint/счётчика отчёта, счётчика базы, пропавшая пара превью — красные."""
    report = _load_json(REPORT_PATH)
    pilot_baseline = _load_json(PILOT_BASELINE_PATH)
    manifests_dict = {p.parent.name: _load_json(p) for p in FIG.glob('*/manifest.json')
                      if re.fullmatch(r'(l\d{2}|p\d)', p.parent.name)}
    preview_text = PREVIEW_HTML.read_text(encoding='utf-8')
    assert vis67_report_problems(report, pilot_baseline, preview_text, PREVIEW_HTML.parent, manifests_dict) == []
    bad = copy.deepcopy(report)
    bad['lessons']['l06']['static_figures'] += 1
    assert vis67_counter_problems(bad, pilot_baseline)
    assert vis67_report_problems(bad, pilot_baseline, preview_text, PREVIEW_HTML.parent, manifests_dict)
    bad = copy.deepcopy(report)
    bad['lessons']['l06']['foreign_color_figures'] = 3
    assert vis67_report_problems(bad, pilot_baseline, preview_text, PREVIEW_HTML.parent, manifests_dict)
    bad = copy.deepcopy(report)
    bad['fingerprint'] = '0' * 64
    assert vis67_report_problems(bad, pilot_baseline, preview_text, PREVIEW_HTML.parent, manifests_dict)
    bad_base = copy.deepcopy(pilot_baseline)
    bad_base['lessons']['l07']['interact_sets'] += 1
    assert vis67_counter_problems(report, bad_base)
    dark = next(f['dark'] for f in manifests_dict['l06']['figures'] if Path(f['dark']).suffix == '.svg')
    broken = '\n'.join(ln for ln in preview_text.splitlines() if f'src="../l06/{dark}"' not in ln)
    assert vis67_report_problems(report, pilot_baseline, broken, PREVIEW_HTML.parent, manifests_dict)


# ---------------------------------------------------------------- VIS-68: границы диффа

def test_inv_vis68_boundary_task_diff_within_allowed():
    """VIS-68: дифф START..<закрывающий VIS-07 круг 2> ⊆ «Разрешённые пути»; путей из «Не входит» нет; круг 2
    (`tests/test_ENV67.py`) входит в дифф (закрывающий коммит заморожен на ROUND2_CLOSING)."""
    start = _start_commit()
    if start is None:
        pytest.skip('нет коммита спеки VIS-07')
    closing = _closing_commit(start=start)
    assert closing == ROUND2_CLOSING, closing
    subject = _git('log', '-1', '--format=%s', closing)
    assert subject and subject.decode('utf-8').startswith('VIS-07:'), subject
    task = _task_paths(start=start)
    if task is None:
        pytest.skip('нет git-объектов для диффа VIS-07')
    assert task, 'дифф VIS-07 пуст — граничный тест не проверил бы ничего'
    assert 'tests/test_ENV67.py' in task, 'круг 2 (tests/test_ENV67.py) не вошёл в дифф VIS-68'
    outside = outside_allowed(task)
    assert outside == [], f'вне разрешённых путей: {outside}'
    forbidden = in_forbidden(task)
    assert forbidden == [], f'пути из «Не входит»: {forbidden}'


def test_inv_vis68_detector_lists():
    """VIS-68, детектор списков: разрешённые пути проходят; TOOL_FILES, build.py/course_viz, env/design/site,
    docs/decisions, чужие ноутбуки, baseline/test_VIZ/VIS01-03, backlog/PROGRESS — forbidden."""
    allowed = [
        'specs/VIS-07.md', 'tests/test_VIS07.py', 'tests/test_AI_core_untouched.py', 'tests/test_VIS06.py',
        'tests/test_ENV01.py', 'tests/test_ENV67.py', 'tests/README.md',
        '1. Дизайн и анализ экспериментов/06. X/lecture.ipynb',
        '1. Дизайн и анализ экспериментов/07. X/lecture.ipynb',
        '1. Дизайн и анализ экспериментов/09. X/lecture.ipynb',
        'figures/l06/manifest.json', 'figures/l07/interact/l07-s-cloud__n__0-light.png',
        'figures/l09/manifest.json', 'figures/viz/preview.html', 'reports/viz-figures.json',
        'tests/fixtures/viz-figures-pilot-baseline.json', 'reports/coder-VIS-07.md',
        'reports/tester-VIS-07.md', 'reports/reviewer-VIS-07.md', 'reports/cycles/VIS-07-round-1.json',
    ]
    assert outside_allowed(allowed) == []
    assert in_forbidden(allowed) == []
    banned = [
        'figures/runner.py', 'figures/restyle.py', 'figures/palette.py', 'figures/rc/matplotlibrc',
        'figures/style/dark.mplstyle', 'figures/heavy.json', 'figures/interact.json',
        'figures/timeouts.json', 'figures/build.py', 'figures/restyle_gif.py', 'figures/fix_dark_svg.py',
        'figures/viz/build_preview.py', 'course_viz/archetypes.py', 'tests/exec_helpers.py',
        'tests/test_VIZ_figures.py', 'tests/viz-figures-config.json',
        'tests/fixtures/viz-figures-baseline.json', 'tests/test_VIS01.py', 'tests/test_VIS02b.py',
        'tests/test_VIS03.py', 'env/css/app.css', 'design/tokens.json', 'site/build_site.py',
        'docs/decisions/0047-visual-language.md', 'IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md',
        '1. Дизайн и анализ экспериментов/03. X/lecture.ipynb',
        '1. Дизайн и анализ экспериментов/12. X/lecture.ipynb',
        '1. Дизайн и анализ экспериментов/15. X/lecture.ipynb',
        '1. Дизайн и анализ экспериментов/П1. X/practice.ipynb',
        '1. Дизайн и анализ экспериментов/П2. X/practice.ipynb',
        'README.md',
    ]
    for path in banned:
        assert in_forbidden([path]), path
        assert outside_allowed([path]), path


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
        ok = ok and _git('-c', 'user.name=vis07', '-c', 'user.email=vis07@example.com',
                         'commit', '-q', '-m', msg, cwd=repo) is not None
        head = _git('rev-parse', 'HEAD', cwd=repo) if ok else None
        sha = head.decode('ascii').strip() if head else None
        assert sha and sha not in shas, f'синтетический коммит «{msg}» не создан'
        shas.append(sha)
    return repo, shas


def test_inv_vis68_detector_synthetic_history(tmp_path):
    """VIS-68, детектор на синтетической истории: правка после закрывающего коммита не входит в дифф задачи;
    запрещённый путь внутри задачи ловится; путь вне списка — outside_allowed; закрывающий коммит заморожен."""
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / 'later', [
        ('base', ['README.md']), ('spec', ['specs/VIS-07.md']),
        ('task', ['tests/test_VIS07.py', 'figures/l06/manifest.json']),
        ('later', ['figures/palette.py'])])
    paths = _paths(start, task, cwd=repo)
    assert paths == ['figures/l06/manifest.json', 'tests/test_VIS07.py'], paths
    assert outside_allowed(paths) == [] and in_forbidden(paths) == []
    assert 'figures/palette.py' in _paths(start, 'HEAD', cwd=repo)
    assert in_forbidden(_paths(start, 'HEAD', cwd=repo)) == ['figures/palette.py']
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / 'mutant', [
        ('base', ['README.md']), ('spec', ['specs/VIS-07.md']),
        ('task', ['tests/test_VIS07.py', 'figures/runner.py']),
        ('later', ['tests/test_B05.py'])])
    mutant = _paths(start, task, cwd=repo)
    assert in_forbidden(mutant) == ['figures/runner.py']
    assert outside_allowed(mutant) == ['figures/runner.py']
    repo, (base, start, task, _) = _synthetic_repo(tmp_path / 'frozen', [
        ('base', ['README.md']), ('spec', ['specs/VIS-07.md']),
        ('task', ['tests/test_VIS07.py', 'tests/test_ENV67.py', 'tests/README.md']),
        ('later', ['tests/test_VIS07.py', 'tests/test_ENV67.py', 'figures/palette.py'])])
    assert _start_commit(cwd=repo, after=base) == start
    assert _closing_commit(cwd=repo, start=start) == task
    assert _task_paths(cwd=repo, start=start) == ['tests/README.md', 'tests/test_ENV67.py', 'tests/test_VIS07.py']
    assert outside_allowed(_task_paths(cwd=repo, start=start)) == []
    assert in_forbidden(_task_paths(cwd=repo, start=start)) == []


# ---------------------------------------------------------------- VIS-69: круг 2 — ENV-67 читает after из git

def env67_static_problems(src_text):
    """VIS-69 (1): статически — тело `test_env67_commit_adds_only_sources_cell` не читает `after` с диска
    (`after = nb(path)`), читает `before`/`after` из git (`_git_nb`/`git show`) и сохраняет проверки «ровно +1»,
    префикс ячеек и `sources_cell(before) is None`."""
    problems = []
    try:
        tree = ast.parse(src_text)
    except SyntaxError as exc:
        return [f'test_ENV67.py не парсится: {exc}']
    fn = next((n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == ENV67_FUNC), None)
    if fn is None:
        return [f'нет функции {ENV67_FUNC}']
    fn_src = ast.get_source_segment(src_text, fn) or ''
    compact = re.sub(r'\s+', ' ', fn_src)
    for var in ('before', 'after'):
        assigns = [n for n in ast.walk(fn)
                   if isinstance(n, ast.Assign)
                   and any(isinstance(t, ast.Name) and t.id == var for t in n.targets)]
        if not assigns:
            problems.append(f'{var}: присваивания нет')
            continue
        segs = [ast.get_source_segment(src_text, a) or '' for a in assigns]
        if any(re.search(r'\bnb\s*\(', s) for s in segs):
            problems.append(f'{var} читается с диска (nb(...)), а не из git')
        elif not any(re.search(r'\b_git_nb\s*\(', s) or ('git' in s and 'show' in s) for s in segs):
            problems.append(f'{var} не читается из git (git show/_git_nb)')
    for needle in ('len(after["cells"]) == len(before["cells"]) + 1',
                   'after["cells"][:-1] == before["cells"]',
                   'sources_cell(before) is None'):
        if needle not in compact:
            problems.append(f'убрана проверка: {needle}')
    return problems


def _env67_variant_module(src_text, name):
    """Модуль из (мутированного) исходника tests/test_ENV67.py с сохранённым `__file__` (REPO указывает на репо)."""
    mod = types.ModuleType(name)
    mod.__file__ = str(ENV67_TEST_PATH)
    exec(compile(src_text, str(ENV67_TEST_PATH), 'exec'), mod.__dict__)
    return mod


def _env67_src_mutant(src_text, old, new):
    assert old in src_text, f'нет строки для мутанта: {old!r}'
    mutated = src_text.replace(old, new, 1)
    assert mutated != src_text
    return mutated


def _assert_texts(src_text):
    """Нормализованные исходники всех assert-инструкций файла (для сверки «проверки сохранены»)."""
    tree = ast.parse(src_text)
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assert):
            seg = ast.get_source_segment(src_text, node) or ''
            if seg:
                out.append(re.sub(r'\s+', ' ', seg).strip())
    return sorted(out)


def test_inv_vis69_env67_reads_after_from_git_static():
    """VIS-69 (1): статически — ENV67-4 не присваивает `after = nb(path)` (после круга 2 после — из git) и
    содержит проверку «ровно +1»; на 06/07/09 диск длиннее коммита ENV-67, git-вариант теста зелёный."""
    src = ENV67_TEST_PATH.read_text(encoding='utf-8')
    assert env67_static_problems(src) == []
    env67 = _load_test_module('test_ENV67')
    for key in ('06', '07', '09'):
        path = _nb_path(key)
        sha = env67._task_commit(path)
        assert sha is not None, key
        before = env67._git_nb(f'{sha}^', path)
        after = env67._git_nb(sha, path)
        disk = _load_nb(path)
        assert len(after['cells']) == len(before['cells']) + 1, key
        assert len(disk['cells']) > len(after['cells']), (key, len(disk['cells']), len(after['cells']))
        env67.test_env67_commit_adds_only_sources_cell(key)   # git-вариант зелёный на текущем дереве


def test_inv_vis69_env67_detector_disk_after_variant_is_red():
    """VIS-69 (2): поведенчески — вариант ENV67-4 с `after = nb(path)` (чтение с диска) на 06/07/09 красный:
    на диске ячеек больше, чем в коммите ENV-67."""
    src = ENV67_TEST_PATH.read_text(encoding='utf-8')
    mutated = _env67_src_mutant(src, '    after = _git_nb(sha, path)', '    after = nb(path)')
    mod = _env67_variant_module(mutated, 'env67_disk_variant')
    for key in ('06', '07', '09'):
        with pytest.raises(AssertionError):
            mod.test_env67_commit_adds_only_sources_cell(key)


def test_inv_vis69_detector_weakened_checks_caught():
    """VIS-69 (3): мутанты теста ENV67-4 — убрана проверка «ровно +1», убрана `sources_cell(before) is None`,
    `after = nb(path)` — статический детектор краснеет."""
    src = ENV67_TEST_PATH.read_text(encoding='utf-8')
    assert env67_static_problems(src) == []
    plus_one = '    assert len(after["cells"]) == len(before["cells"]) + 1 and after["cells"][:-1] == before["cells"]'
    mut = _env67_src_mutant(src, plus_one, '    assert after["cells"][:-1] == before["cells"]')
    assert any('+ 1' in p for p in env67_static_problems(mut)), env67_static_problems(mut)
    sources = '    assert sources_cell(before) is None, "раздел «Источники» уже был до задачи"'
    mut = _env67_src_mutant(src, sources, '    pass')
    assert any('sources_cell(before) is None' in p for p in env67_static_problems(mut))
    mut = _env67_src_mutant(src, '    after = _git_nb(sha, path)', '    after = nb(path)')
    assert any('after' in p and 'с диска' in p for p in env67_static_problems(mut))


def test_inv_vis69_round2_preserved_env67_assertions():
    """VIS-69: правка круга 2 не ослабила ENV67-4 — все assert'ы версии 11c6176 (круг 1) сохранены дословно
    (нормализованно), добавлен только новый assert `merge-base --is-ancestor`."""
    old_src = _show('11c6176', 'tests/test_ENV67.py')
    assert old_src is not None
    old_asserts = _assert_texts(old_src.decode('utf-8'))
    new_asserts = _assert_texts(ENV67_TEST_PATH.read_text(encoding='utf-8'))
    missing = [a for a in old_asserts if a not in new_asserts]
    assert missing == [], f'ослаблены проверки ENV67-4: {missing}'
    assert any('merge-base' in a and '--is-ancestor' in a for a in new_asserts)
    assert len(new_asserts) == len(old_asserts) + 1, (len(old_asserts), len(new_asserts))
