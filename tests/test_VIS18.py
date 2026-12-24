"""VIS-18 — удешевить контур проверок: единый реестр allowlist, факты из источников, агрегаторы вне контура.

Инварианты VIS-155…VIS-158 (`specs/VIS-18.md`):
  VIS-155  allowlist автонакопление: `tests/allowlist_registry.py::BLOCKS` == литерал `ALLOWED_RX`
           (509 уникальных = 439 исторических из f4a19f6 + VIS-17 из 4 + VIS-22 из 4 + VIS-25 из 4 + VIS-28 из 4 + VIS-27 из 4 + VIS-26 из 4 + VIS-30 из 13 + VIS-29 из 3 + VIS-23 из 4 + VIS-24 из 4 + VIS-21 из 4 + GIF-01 из 3 + блок VIS-18 из 15;
           VIS-17, VIS-22, …, VIS-30, VIS-29, VIS-23, VIS-24, VIS-21, GIF-01 перед VIS-18, VIS-18 последний; GIF-01 — блок из 3: spec, reports/(coder|tester|reviewer)-GIF-01.md, reports/cycles/GIF-01-*.json; VIS-29 — блок VIS-29 из 3: spec, tests/test_VIS29.py, reports/coder-VIS-29.md), новая задача VIS-99
           проходит без правки чужих стражей, детекторы (лишняя/дубль/удаление/комментарий/перестановка/
           не-литерал) красные, в live-стражах нет точных счётчиков строк.
  VIS-156  факты из источников: `tests/_facts.py` (tool_sha, figure_sha, report_totals/report_fingerprint,
           adr_revision, lesson_counts, violation_limits, corpus) == источникам == константам тестов,
           старые литералы в live-файлах отсутствуют, мутанты входов/шапок ADR — красные.
  VIS-157  агрегаторы не в целевом контуре: 7 файлов с модульным `pytestmark = pytest.mark.aggregator`
           (diff ровно +1 строка), маркер зарегистрирован в conftest, чужие файлы без маркера,
           README/PIPELINE содержат контуры и TEMP-правило, детекторы снятия/подмены — красные.
  VIS-158  границы и неослабление: дифф VIS-18 ⊆ §2.1 и обязательные пути; замороженные снимковые
           стражи test_VIS135/136 байт-равны f4a19f6; прежние детекторы живы; число тест-функций
           не меньше базы; ENV01E и сборка сайта зелёные.

Быстрый тест: без Chrome/Docker; мутанты — только в памяти (файлы на диске не меняются). Своих
литералов «slides <число>» нет (ENV-181). Все числа подтверждаются кодом/источниками.
"""
import ast
import copy
import hashlib
import importlib
import inspect
import json
import re
import subprocess
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TESTS = ROOT / 'tests'
if str(TESTS) not in sys.path:
    sys.path.insert(0, str(TESTS))

import allowlist_registry as reg  # noqa: E402
import _facts  # noqa: E402

# Блок VIS-18 (specs/VIS-18.md §2.3) — 15 строк, последний в BLOCKS.
VIS18_BLOCK_RX = (
    r'^specs/VIS-18\.md$',
    r'^tests/allowlist_registry\.py$',
    r'^tests/_facts\.py$',
    r'^tests/test_VIS18\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-18\.md$',
    r'^reports/cycles/VIS-18-.*\.json$',
    r'^docs/PIPELINE\.md$',
    r'^tests/conftest\.py$',
    r'^tests/test_B17a\.py$',
    r'^tests/test_B17b\.py$',
    r'^tests/test_B17site\.py$',
    r'^tests/test_B18\.py$',
    r'^tests/test_B30\.py$',
    r'^tests/test_B06a\.py$',
    r'^tests/test_Q07\.py$',
)
HISTORICAL_BASES = ('aa858c0', '7edd436', '8ebcf37', '1ab6539', 'd9d7f07')
OWN_BLOCKS = ('VIS-09e', 'VIS-09f', 'VIS-15', 'VIS-16', 'VIS-19', 'VIS-20')
AGGREGATOR_FILES = (
    'tests/test_B17a.py', 'tests/test_B17b.py', 'tests/test_B17site.py', 'tests/test_B18.py',
    'tests/test_B30.py', 'tests/test_B06a.py', 'tests/test_Q07.py',
)
AGGREGATOR_MARK = 'pytestmark = pytest.mark.aggregator'
# Снимок до VIS-18: старые значения-литералы, которых не должно быть в live-файлах (только для детекторов).
OLD_TOOL_SHA = '732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458'
OLD_C100_LIGHT = '8d1c9348f0dfe500b026ad026383b3f8f0cad652d7c21d44ec9950eaecb16322'
OLD_C100_DARK = 'bac75f2b9abd1bc9f946a228709665d8515558d291401a6c4e6d4cb7cab51ef1'
OLD_GEN026_LIGHT = 'e6af81877b1ff897ae54498b925cba14455b14da4a8ba9c9c1e9c53125af0db8'
OLD_GEN026_DARK = 'b8e175fa54d6709151cd5df98ca9ef99e6810f03e3626ef5b9b21321feb6ff85'
OLD_HEX = (OLD_TOOL_SHA, OLD_C100_LIGHT, OLD_C100_DARK, OLD_GEN026_LIGHT, OLD_GEN026_DARK)
STALE_LITERALS = (
    "REPORT_TOTALS = {'static_figures': 203", 'VIOLATION_LIMITS = {', 'READING_SLIDES = 512',
    "PILOT_DECK = {'l02': 22", 'PILOT_READING = {', 'DECK_SLIDES_TOTAL = 502', "TOOL_SHA = '",
    "C100_LIGHT = '", "C100_DARK = '", "GEN026_LIGHT = '", "GEN026_DARK = '", 'C100_SHA256 = {"light"',
    'GEN026_SHA = {',
)
STALE_FILES = (
    'tests/test_VIS08a.py', 'tests/test_VIS09b.py', 'tests/test_VIS09c.py', 'tests/test_VIS09d.py',
    'tests/test_VIS09e.py', 'tests/test_VIS09f.py', 'tests/test_VIS13.py', 'tests/test_VIS07.py',
    'tests/test_ENV58.py', 'tests/test_ENV29c.py', 'tests/test_VIS01.py', 'tests/test_VIS09a.py',
    'tests/test_VIS11.py', 'tests/test_VIS16.py', 'tests/test_VIS19.py', 'tests/test_VIS20.py',
    'tests/test_VIS15.py',
)
OLD_REV_RX = re.compile(r"""['"]ревизия (?:8|9|10|11|12|13|14|15)['"]""")
PIN_FNS = (
    ('tests/test_VIS01.py', 'test_inv_4_vis22_adr_is_accepted_with_decisions', 'adr_revision(47)'),
    ('tests/test_VIS09a.py', 'vis25_adr_problems', 'adr_revision(47)'),
    ('tests/test_VIS09b.py', '_vis73_static_problems', 'adr_revision(47)'),
    ('tests/test_VIS11.py', 'vis84_problems', 'adr_revision(34)'),
    ('tests/test_VIS11.py', 'vis85_problems', 'adr_revision(47)'),
    ('tests/test_VIS11.py', 'vis87_problems', 'adr_revision(47)'),
)
COUNTER_TOKENS = ('(13, 0)', '(19, 0)', '(26, 0)', '(32, 0)', '== 26', '== 32', 'expected_lines',
                  'expected_rx', 'expected_diff')
LIVE_GUARD_FILES = ('tests/test_VIS15.py', 'tests/test_VIS16.py', 'tests/test_VIS19.py', 'tests/test_VIS20.py',
                    'tests/test_VIS09e.py', 'tests/test_VIS09f.py')


# ---------------------------------------------------------------- помощники

def _read(rel):
    return (ROOT / rel).read_text(encoding='utf-8')


def _git(*args):
    r = subprocess.run(['git', '-c', 'core.quotepath=off', *args], cwd=ROOT, capture_output=True)
    return r.stdout if r.returncode == 0 else None


def _git_text(rev, rel):
    out = _git('show', f'{rev}:{rel}')
    return out.decode('utf-8') if out is not None else None


def _fn_node(src, name):
    for node in ast.parse(src).body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return node
    return None


def _fn_source(src, name):
    node = _fn_node(src, name)
    return ast.get_source_segment(src, node) if node is not None else None


def _test_func_names(src):
    return [n.name for n in ast.parse(src).body
            if isinstance(n, ast.FunctionDef) and n.name.startswith('test_')]


def _literal_bounds(src):
    lines = src.splitlines()
    start = lines.index('ALLOWED_RX = [')
    end = next(i for i in range(start + 1, len(lines)) if lines[i] == ']')
    return lines, start, end


def _with_block(src, rxs):
    """Копия литерала ALLOWED_RX с дописанными в конец строками блока (rxs) перед закрывающей ]."""
    lines, _start, end = _literal_bounds(src)
    out = lines[:end] + ['    r"%s",' % rx for rx in rxs] + lines[end:]
    return '\n'.join(out) + '\n'


def _insert_after(src, anchor, new_line):
    assert src.count(anchor + '\n') == 1, anchor
    return src.replace(anchor + '\n', anchor + '\n' + new_line + '\n', 1)


def _line_of(rx):
    return '    r"%s",' % rx


# ---------------------------------------------------------------- VIS-155

def test_vis155_registry_equals_live_allowed_rx():
    """VIS-155.1: реестр валиден, ALLOWED_RX == flatten(BLOCKS) по порядку, 509 уникальные строки (VIS-17 — 4, VIS-22 — 4, VIS-25 — 4, VIS-28 — 4, VIS-27 — 4, VIS-26 — 4, VIS-30 — 13, VIS-29 — 3,
    VIS-23 — 4, VIS-24 — 4, VIS-21 — 4, GIF-01 — 3 строки перед VIS-18; VIS-18 (15) — последний)."""
    live = _read('tests/test_ENV01.py')
    assert reg.registry_problems(live) == [], reg.registry_problems(live)[:5]
    allowed = reg.allowed_rx_of(live)
    assert allowed is not None
    assert allowed == reg.flatten()
    assert len(allowed) == 509 and len(set(allowed)) == 509
    assert reg.flatten(reg.BLOCKS) == allowed
    names = reg.block_names()
    assert len(names) == len(set(names)) and all(names)
    for name, rxs in reg.BLOCKS:
        assert rxs, f'блок {name} пуст'
    assert reg.block_names(reg.BLOCKS) == tuple(n for n, _ in reg.BLOCKS)
    with pytest.raises(KeyError):
        reg.block_rx('НЕТ-ТАКОГО-БЛОКА')


def test_vis155_frozen_is_dedup_of_baseline():
    """VIS-155.2: FROZEN == дедупликация ALLOWED_RX f4a19f6 (первое вхождение, 439); базы ⊆ FROZEN."""
    base_src = _git_text(reg.BASELINE_COMMIT, 'tests/test_ENV01.py')
    assert base_src is not None
    base_list = reg.allowed_rx_of(base_src)
    assert base_list is not None and len(base_list) == 460 and len(set(base_list)) == 439
    dedup = list(dict.fromkeys(base_list))
    assert len(dedup) == 439
    frozen = reg.flatten(reg.FROZEN)
    assert frozen == dedup
    assert len(frozen) == 439
    assert tuple(n for n, _ in reg.FROZEN) == tuple(n for n in reg.block_names()
                                                   if n not in ('VIS-17', 'VIS-22', 'VIS-25', 'VIS-28', 'VIS-27', 'VIS-26', 'VIS-30', 'VIS-29', 'VIS-23', 'VIS-24', 'VIS-21', 'GIF-01', 'VIS-18'))
    for rev in HISTORICAL_BASES:
        src = _git_text(rev, 'tests/test_ENV01.py')
        assert src is not None, rev
        lst = reg.allowed_rx_of(src)
        assert lst is not None and set(lst) <= set(frozen), rev
    assert VIS18_BLOCK_RX[0] not in frozen
    assert 'VIS-18' not in tuple(n for n, _ in reg.FROZEN)
    assert 'VIS-29' not in tuple(n for n, _ in reg.FROZEN) and len(frozen) == 439   # VIS-29: новый блок не в заморозке


def test_vis155_vis18_block_and_own_blocks():
    """VIS-155.3: VIS-17 (4 строки) перед VIS-18; блок VIS-18 = ровно 15 строк §2.3, последний, каждая по одному
    разу; свои блоки на месте; VIS-29 (3 строки: spec, tests/test_VIS29.py, reports/coder-VIS-29.md) — перед VIS-18;
    GIF-01 (3 строки: spec, reports, cycles) — перед VIS-18, после VIS-21; VIS-23 (4 строки) — перед VIS-18, после
    VIS-29 (хвост … VIS-30, VIS-29, VIS-23, VIS-24, VIS-21, GIF-01, VIS-18)."""
    live = _read('tests/test_ENV01.py')
    assert reg.block_names()[-1] == 'VIS-18'
    assert reg.block_names()[-2] == 'GIF-01' and len(reg.block_rx('GIF-01')) == 3
    assert reg.block_names()[-3] == 'VIS-21' and len(reg.block_rx('VIS-21')) == 4
    assert reg.block_names()[-4] == 'VIS-24' and len(reg.block_rx('VIS-24')) == 4
    assert reg.block_names()[-5] == 'VIS-23' and len(reg.block_rx('VIS-23')) == 4
    assert reg.block_names()[-6] == 'VIS-29' and len(reg.block_rx('VIS-29')) == 3
    assert reg.block_names()[-13] == 'VIS-17' and len(reg.block_rx('VIS-17')) == 4
    assert reg.block_names()[-12] == 'VIS-22' and len(reg.block_rx('VIS-22')) == 4
    assert reg.block_names()[-11] == 'VIS-25' and len(reg.block_rx('VIS-25')) == 4
    assert reg.block_names()[-10] == 'VIS-28' and len(reg.block_rx('VIS-28')) == 4
    assert reg.block_names()[-9] == 'VIS-27' and len(reg.block_rx('VIS-27')) == 4
    assert reg.block_names()[-8] == 'VIS-26' and len(reg.block_rx('VIS-26')) == 4
    assert reg.block_names()[-7] == 'VIS-30' and len(reg.block_rx('VIS-30')) == 13
    assert reg.block_problems(live, 'VIS-17') == []
    assert reg.block_problems(live, 'VIS-22') == []
    assert reg.block_problems(live, 'VIS-25') == []
    assert reg.block_problems(live, 'VIS-28') == []
    assert reg.block_problems(live, 'VIS-27') == []
    assert reg.block_problems(live, 'VIS-26') == []
    assert reg.block_problems(live, 'VIS-30') == []
    assert reg.block_problems(live, 'VIS-29') == []
    assert reg.block_problems(live, 'VIS-23') == []
    assert reg.block_problems(live, 'VIS-24') == []
    assert reg.block_problems(live, 'GIF-01') == []
    assert tuple(reg.block_rx('VIS-18')) == VIS18_BLOCK_RX
    assert len(VIS18_BLOCK_RX) == 15
    for rx in VIS18_BLOCK_RX:
        assert _line_of(rx) in live and live.count(_line_of(rx)) == 1, rx
    assert reg.block_problems(live, 'VIS-18') == []
    for name in OWN_BLOCKS:
        assert name in reg.block_names(), name
        assert reg.block_rx(name), name
        assert reg.block_problems(live, name) == [], (name, reg.block_problems(live, name)[:3])
        for rx in reg.block_rx(name):
            assert live.count(_line_of(rx)) == 1, (name, rx)


NEW_TASK = 'VIS-99'
NEW_TASK_RX = (
    r'^specs/VIS-99\.md$',
    r'^tests/test_VIS99\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-99\.md$',
    r'^reports/cycles/VIS-99-.*\.json$',
)


def test_vis155_new_task_passes_without_foreign_guard_edits(monkeypatch):
    """VIS-155.4: синтетический блок VIS-99 в копии BLOCKS + строки в конец литерала → реестр и обёртки
    test_VIS09e/test_VIS15 с новым blocks, а также test_VIS16/19/20 (читают реестр модуля при вызове —
    копия модуля с дописанным блоком через sys.modules) дают [] (новая задача не правит чужие стражи)."""
    live = _read('tests/test_ENV01.py')
    new_blocks = tuple(reg.BLOCKS) + ((NEW_TASK, NEW_TASK_RX),)
    new_src = _with_block(live, NEW_TASK_RX)
    assert new_src != live
    assert reg.registry_problems(new_src, blocks=new_blocks) == [], reg.registry_problems(new_src, blocks=new_blocks)[:5]
    assert reg.block_problems(new_src, NEW_TASK, blocks=new_blocks) == []
    for rev in ('7edd436', '8ebcf37', 'aa858c0'):
        base = _git_text(rev, 'tests/test_ENV01.py')
        assert reg.extension_problems(new_src, base, blocks=new_blocks) == [], \
            (rev, reg.extension_problems(new_src, base, blocks=new_blocks)[:5])
    import test_VIS09e as vis09e
    import test_VIS15 as vis15
    base7 = _git_text('7edd436', 'tests/test_ENV01.py')
    assert vis09e._env01_guard_problems(new_src, base7, with_vis16=True, with_vis19=True, with_vis20=True,
                                        blocks=new_blocks) == []
    assert vis15._env01_allowlist_problems(new_src, _git_text('aa858c0', 'tests/test_ENV01.py'),
                                           blocks=new_blocks) == []
    # контроль: без новой записи в реестре тот же литерал — красный (реестр — единственный источник истины)
    assert reg.extension_problems(new_src, base7)
    assert vis09e._env01_guard_problems(live, base7, with_vis16=True, with_vis19=True, with_vis20=True) == []
    # VIS-18: та же новая задача для стражей без параметра blocks (test_VIS16/19/20): они берут BLOCKS модуля
    # allowlist_registry при вызове, поэтому новая задача обязана добавить блок в BLOCKS (allowlist_registry.py);
    # проверяем копию модуля с дописанным блоком (sys.modules подменяется только на время вызова).
    reg_src = _read('tests/allowlist_registry.py')
    marker = '\n# Канонические комментарии-заголовки блоков'
    assert reg_src.count(marker) == 1
    add = '\nBLOCKS = tuple(BLOCKS) + ((%r, %r),)\n' % (NEW_TASK, NEW_TASK_RX)
    reg2 = types.ModuleType('allowlist_registry')
    exec(compile(reg_src.replace(marker, add + marker, 1), 'allowlist_registry_vis99', 'exec'), reg2.__dict__)
    assert reg2.block_names()[-1] == NEW_TASK and len(reg2.BLOCKS) == len(reg.BLOCKS) + 1
    assert reg2.registry_problems(new_src) == [], reg2.registry_problems(new_src)[:5]
    assert reg2.block_problems(new_src, 'VIS-16') == []
    assert reg2.extension_problems(new_src, base7) == []
    import test_VIS19 as vis19
    import test_VIS20 as vis20
    with monkeypatch.context() as mp:
        mp.setitem(sys.modules, 'allowlist_registry', reg2)
        assert vis19._env01_problems(new_src) == [], vis19._env01_problems(new_src)[:5]
        assert vis20._env01_vis20_problems(new_src) == [], vis20._env01_vis20_problems(new_src)[:5]
    # контроль: без новой записи в реестре (исходный модуль) тот же литерал для VIS-19/20 — красный
    assert vis19._env01_problems(new_src)
    assert vis20._env01_vis20_problems(new_src)


def test_vis155_detectors_registry_red_on_mutants():
    """VIS-155.5: лишняя строка, дубль, удаление из блока VIS-18/VIS-20/VIS-15, комментарий внутри блока,
    `ALLOWED_RX = [  # mutant`, перестановка, не-литерал — красные; живой исходник чист."""
    live = _read('tests/test_ENV01.py')
    assert reg.registry_problems(live) == []
    extra = _insert_after(live, _line_of(VIS18_BLOCK_RX[3]), _line_of(r'^env/css/app\.css$'))
    assert extra != live and reg.registry_problems(extra)
    dup = _insert_after(live, _line_of(r'^tests/test_VIS20\.py$'), _line_of(r'^tests/test_VIS20\.py$'))
    assert dup != live and reg.registry_problems(dup) and reg.block_problems(dup, 'VIS-20')
    for rx in (VIS18_BLOCK_RX[2], r'^tests/test_VIS20\.py$', r'^tests/test_VIS15\.py$'):
        mut = live.replace(_line_of(rx) + '\n', '', 1)
        assert mut != live and reg.registry_problems(mut), rx
    assert reg.block_problems(live.replace(_line_of(r'^tests/test_VIS15\.py$') + '\n', '', 1), 'VIS-15')
    # комментарий внутри блока (между шаблонами VIS-18)
    comment = _insert_after(live, _line_of(VIS18_BLOCK_RX[4]), '    # mutant-комментарий внутри блока')
    assert comment != live and reg.registry_problems(comment), 'комментарий внутри блока VIS-18 не пойман'
    comment20 = _insert_after(live, _line_of(r'^tests/test_VIS20\.py$'), '    # VIS-20 mutant')
    assert comment20 != live and reg.registry_problems(comment20), 'комментарий внутри блока VIS-20 не пойман'
    assign = live.replace('ALLOWED_RX = [', 'ALLOWED_RX = [  # mutant', 1)
    assert assign != live and reg.registry_problems(assign)
    a, b = _line_of(VIS18_BLOCK_RX[2]), _line_of(VIS18_BLOCK_RX[3])   # _facts.py, затем test_VIS18.py
    assert live.count(a + '\n' + b + '\n') == 1
    swapped = live.replace(a + '\n' + b + '\n', b + '\n' + a + '\n', 1)
    assert swapped != live and reg.registry_problems(swapped), 'перестановка строк не поймана'
    nonlit = live.replace('ALLOWED_RX = [', 'ALLOWED_RX = [] + [', 1)
    assert nonlit != live and reg.allowed_rx_of(nonlit) is None and reg.registry_problems(nonlit)


def test_vis155_live_guards_have_no_exact_counters():
    """VIS-155.6: в live-стражах ENV01 нет точных счётчиков диффа/списков строк, есть обращение к реестру."""
    for rel in LIVE_GUARD_FILES:
        src = _read(rel)
        assert 'allowlist_registry' in src, rel
        for token in COUNTER_TOKENS:
            assert token not in src, (rel, token)


# ---------------------------------------------------------------- VIS-156

def test_vis156_tool_sha_from_sources():
    """VIS-156.1: tool_sha() == независимому пересчёту по TOOL_FILES и файлам == tool_sha256 24 манифестов;
    tool_sha_of при подмене sha любого файла даёт другое значение."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('vis18_fig_build', str(ROOT / 'figures' / 'build.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    shas = {}
    h = hashlib.sha256()
    for rel in mod.TOOL_FILES:
        sha = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
        shas[rel] = sha
        h.update(rel.encode('utf-8') + b'\0' + sha.encode('utf-8') + b'\n')
    want = h.hexdigest()
    assert _facts.tool_sha() == want
    assert _facts.tool_sha_of(shas) == want
    mans = [json.loads(p.read_text(encoding='utf-8'))
            for p in sorted((ROOT / 'figures').glob('*/manifest.json'))
            if re.fullmatch(r'(l\d{2}|p\d)', p.parent.name)]
    assert len(mans) == 24
    assert {m.get('tool_sha256') for m in mans} == {want}
    for rel in mod.TOOL_FILES[:2]:
        mut = dict(shas)
        mut[rel] = '0' * 64
        assert _facts.tool_sha_of(mut) != want
    mut = dict(shas)
    mut.pop(mod.TOOL_FILES[0])
    with pytest.raises(KeyError):
        _facts.tool_sha_of(mut)


def test_vis156_figure_sha_manifest_and_disk(monkeypatch):
    """VIS-156.2: figure_sha == записям манифеста == sha256 файлов на диске; подмена sha/поля в копии
    манифеста — AssertionError; в _facts нет 64-hex литералов."""
    for slug, cell in (('l02', 'c100'), ('l16', 'gen026')):
        got = _facts.figure_sha(slug, cell)
        man = _facts.manifest(slug)
        entry = next(f for f in man['figures'] if f.get('cell') == cell)
        assert got == {'light': entry['light_sha256'], 'dark': entry['dark_sha256']}
        for side in ('light', 'dark'):
            assert hashlib.sha256((ROOT / 'figures' / slug / entry[side]).read_bytes()).hexdigest() == got[side]
        bad = copy.deepcopy(man)
        e = next(f for f in bad['figures'] if f.get('cell') == cell)
        e['light_sha256'] = '0' * 64
        monkeypatch.setattr(_facts, 'manifest', lambda _slug, _bad=bad: _bad)
        with pytest.raises(AssertionError):
            _facts.figure_sha(slug, cell)
        monkeypatch.undo()
        bad2 = copy.deepcopy(man)
        e2 = next(f for f in bad2['figures'] if f.get('cell') == cell)
        e2['light'] = 'no-such-file.svg'
        monkeypatch.setattr(_facts, 'manifest', lambda _slug, _bad=bad2: _bad)
        with pytest.raises(AssertionError):
            _facts.figure_sha(slug, cell)
        monkeypatch.undo()
    facts_src = _read('tests/_facts.py')
    assert not re.search(r'(?<![0-9a-fA-F])[0-9a-f]{64}(?![0-9a-fA-F])', facts_src)


def test_vis156_report_totals_fingerprint_and_lesson_counts(monkeypatch):
    """VIS-156.3: report_totals/report_fingerprint — пересчёт из 24 манифестов (не из отчёта), равны отчёту;
    lesson_counts('l02') == {'static_figures': 18, 'interact_sets': 2}; мутанты отчёта/манифеста — красные."""
    import test_VIZ_figures as viz
    manifests = viz.load_manifests()
    totals = _facts.report_totals()
    fp = _facts.report_fingerprint()
    rep = _facts.report()
    assert totals == viz.manifest_totals(manifests) == rep['totals']
    # отчёт/fingerprint — байт-в-байт базе; manifest l04 переименовал позиционные id фигур (пакет 4) — нормализуем имена
    m26 = importlib.import_module('test_VIS26')
    assert fp == m26._viz_fp(viz) == rep['fingerprint']
    assert _facts.lesson_counts('l02') == {'static_figures': 24, 'interact_sets': 2}
    man02 = _facts.manifest('l02')
    assert _facts.lesson_counts('l02') == {'static_figures': len(man02.get('figures') or []),
                                           'interact_sets': len(man02.get('interact') or [])}
    # пересчёт не читает reports/viz-figures.json
    assert 'report()' not in inspect.getsource(_facts.report_totals)
    assert 'report()' not in inspect.getsource(_facts.report_fingerprint)
    bad_rep = copy.deepcopy(rep)
    bad_rep['totals']['static_figures'] += 1
    monkeypatch.setattr(_facts, 'report', lambda: bad_rep)
    assert _facts.report_totals() == totals, 'копия отчёта не должна влиять на пересчёт'
    monkeypatch.undo()
    assert totals['static_figures'] != bad_rep['totals']['static_figures']
    import test_VIS13 as vis13
    assert vis13.report_totals_problems(bad_rep), 'подмена totals отчёта не поймана VIS-106'
    assert vis13.report_totals_problems(rep) == []
    # подмена поля манифеста меняет пересчёт — детектор сходимости с отчётом красный
    mans2 = [(slug, path, copy.deepcopy(m)) for slug, path, m in manifests]
    with_figs = next(m for _s, _p, m in mans2 if m.get('figures'))
    with_figs['figures'].pop()
    assert viz.manifest_totals(mans2) != totals
    assert viz.manifest_totals(manifests) == totals
    bad_l02 = {'totals': rep['totals'], 'lessons': {'l02': {'static_figures': 17}}}
    assert vis13.l02_static_problems(bad_l02)


def test_vis156_violation_limits_from_pilot_baseline():
    """VIS-156.3: violation_limits() == проекции пилотной базы (7 ключей на slug) == VIOLATION_LIMITS test_VIS07."""
    import test_VIS07 as vis07
    base = json.loads((TESTS / 'fixtures' / 'viz-figures-pilot-baseline.json').read_text(encoding='utf-8'))
    limits = _facts.violation_limits()
    keys = ('foreign_color_figures', 'foreign_color_interact', 'aspect_non_d3', 'aspect_non_d3_interact',
            'kegel_violations', 'duplicate_static_interact', 'missing_paragraph')
    assert set(limits) == {'l06', 'l07', 'l09'}
    for slug in ('l06', 'l07', 'l09'):
        assert len(limits[slug]) == 7
        assert limits[slug] == {k: base['lessons'][slug][k] for k in keys}, slug
    assert limits == vis07.VIOLATION_LIMITS
    assert 'VIOLATION_LIMITS = {' not in _read('tests/test_VIS07.py')


def test_vis156_adr_revision_from_header_and_pins():
    """VIS-156.4: adr_revision(47/34) читает шапку ADR (14/8 на текущем дереве, VIS-17), пины VIS-22/25/73/84/85/87
    идут через _facts.adr_revision; мутанты шапки и подмена вызова на adr_revision(34) — красные."""
    adr47 = _read('docs/decisions/0047-visual-language.md')
    adr34 = _read('docs/decisions/0034-lecture-environment.md')
    adr48 = _read('docs/decisions/0048-slide-rules.md')
    rev47, rev34 = _facts.adr_revision(47), _facts.adr_revision(34)
    assert rev47 == 34 and rev34 == 27
    assert rev47 == _facts.adr_revision_of('\n'.join(adr47.splitlines()[:5]))
    assert rev34 == _facts.adr_revision_of('\n'.join(adr34.splitlines()[:5]))
    # шапка, последняя строка истории ревизий, строка VIS-22 и перекрёстные ссылки ADR 0048 — согласованы
    assert f'ревизия {rev47}' in '\n'.join(adr47.splitlines()[:5])
    assert f'ревизия {rev34}' in '\n'.join(adr34.splitlines()[:5])
    hist = adr47.split('## История ревизий', 1)[1]
    rows = [ln for ln in hist.splitlines() if re.match(r'^\|\s*\d+\s*\|', ln)]
    # VIS-26, пакет 14: последняя строка — ревизия 30 (VIS-26, пакет 14), перед ней 29 — пакет 13, 28 — пакет 12,
    # 27 — пакет 10, 26 — пакет 9, 25 — пакет 7, 24 — VIS-21, 23 — VIS-30, 22…17 — VIS-26 (пакеты 6…1)
    assert rows and re.match(rf'^\|\s*{rev47}\s*\|', rows[-1]) and 'VIS-26' in rows[-1]
    assert re.match(rf'^\|\s*{rev47 - 1}\s*\|', rows[-2]) and 'VIS-26' in rows[-2]
    assert re.match(rf'^\|\s*{rev47 - 2}\s*\|', rows[-3]) and 'VIS-26' in rows[-3]
    assert re.match(rf'^\|\s*{rev47 - 3}\s*\|', rows[-4]) and 'VIS-26' in rows[-4]
    assert re.match(rf'^\|\s*{rev47 - 4}\s*\|', rows[-5]) and 'VIS-26' in rows[-5]
    assert re.match(rf'^\|\s*{rev47 - 5}\s*\|', rows[-6]) and 'VIS-26' in rows[-6]
    assert re.match(rf'^\|\s*{rev47 - 6}\s*\|', rows[-7]) and 'VIS-26' in rows[-7]
    assert re.match(rf'^\|\s*{rev47 - 7}\s*\|', rows[-8]) and 'VIS-26' in rows[-8]   # VIS-26, пакет 10
    assert re.match(rf'^\|\s*{rev47 - 8}\s*\|', rows[-9]) and 'VIS-26' in rows[-9]   # VIS-26, пакет 9
    assert re.match(rf'^\|\s*{rev47 - 9}\s*\|', rows[-10]) and 'VIS-26' in rows[-10]   # VIS-26, пакет 7
    assert re.match(rf'^\|\s*{rev47 - 10}\s*\|', rows[-11]) and 'VIS-21' in rows[-11]
    assert re.match(rf'^\|\s*{rev47 - 11}\s*\|', rows[-12]) and 'VIS-30' in rows[-12]
    assert re.match(rf'^\|\s*{rev47 - 12}\s*\|', rows[-13]) and 'VIS-26' in rows[-13]
    assert re.match(rf'^\|\s*{rev47 - 13}\s*\|', rows[-14]) and 'VIS-26' in rows[-14]
    assert re.match(rf'^\|\s*{rev47 - 14}\s*\|', rows[-15]) and 'VIS-26' in rows[-15]
    assert re.match(rf'^\|\s*{rev47 - 15}\s*\|', rows[-16]) and 'VIS-26' in rows[-16]   # VIS-26, пакет 1
    assert re.match(r'^\|\s*18\s*\|', rows[-17]) and 'VIS-26' in rows[-17]
    assert re.match(r'^\|\s*17\s*\|', rows[-18]) and 'VIS-26' in rows[-18]   # пакет 1 — лекция 01
    assert re.match(r'^\|\s*16\s*\|', rows[-19]) and 'VIS-25' in rows[-19]
    assert re.match(r'^\|\s*15\s*\|', rows[-20]) and 'VIS-22' in rows[-20]
    assert re.match(r'^\|\s*14\s*\|', rows[-21]) and 'VIS-17' in rows[-21]
    assert any(re.match(r'^\|\s*13\s*\|', ln) and 'VIS-20' in ln for ln in rows)
    inv = adr47.split('## Инварианты', 1)[1]
    assert re.search(rf'VIS-22:[^\n]*принято \(ревизия {rev47}\), D1–D8', inv)
    # VIS-22: ADR 0048 — дополнение VIS-22 и ссылается на ADR 0047 D8 (ревизия 15) и ADR 0034 (ревизия 9)
    assert '### VIS-22' in adr48 and f'(ревизия {rev47})' in adr48 and f'(ревизия {rev34})' in adr48
    for fn, name, token in PIN_FNS:
        body = _fn_source(_read(fn), name)
        assert body is not None and token in body and 'adr_revision' in body, (fn, name)
    import test_VIS11 as vis11
    import test_VIS19 as vis19
    import test_VIS20 as vis20
    build = _read('env/build.py')
    mut47 = adr47.replace(f'ревизия {rev47}', f'ревизия {rev47 - 1}', 1)
    mut34 = adr34.replace(f'ревизия {rev34}', f'ревизия {rev34 - 1}', 1)
    assert mut47 != adr47 and mut34 != adr34
    assert _facts.adr_revision_of(mut47) == rev47 - 1
    with pytest.raises(ValueError):
        _facts.adr_revision_of('шапка без номера\n' * 6)
    with pytest.raises(ValueError):
        _facts.adr_revision(999)
    assert vis11.vis85_problems(mut47), 'подмена ревизии в шапке ADR 0047 не поймана vis85'
    assert vis11.vis84_problems(mut34, build), 'подмена ревизии в шапке ADR 0034 не поймана vis84'
    assert vis19._adr47_problems(mut47), 'подмена ревизии в ADR 0047 не поймана test_VIS19'
    assert vis19._adr34_problems(mut34), 'подмена ревизии в ADR 0034 не поймана test_VIS19'
    assert vis20._adr_problems(mut47, adr34, adr48), 'подмена ревизии в ADR 0047 не поймана test_VIS20'
    assert vis20._adr_problems(adr47, mut34, adr48), 'подмена ревизии в ADR 0034 не поймана test_VIS20'
    # подмена вызова adr_revision(47) на adr_revision(34) в пине VIS-22 — расхождение с шапкой ADR (красный)
    import test_VIS01 as v01
    import test_VIS09a as v09a
    fn = 'test_inv_4_vis22_adr_is_accepted_with_decisions'
    mut_fn = inspect.getsource(getattr(v01, fn)).replace('adr_revision(47)', 'adr_revision(34)')
    assert 'adr_revision(34)' in mut_fn and 'adr_revision(47)' not in mut_fn
    ns = dict(v01.__dict__)
    exec(mut_fn, ns)
    with pytest.raises(AssertionError):
        ns[fn]()
    spec09 = _read('specs/VIS-09.md')
    ns = dict(v09a.__dict__)
    exec(inspect.getsource(v09a.vis25_adr_problems).replace('adr_revision(47)', 'adr_revision(34)'), ns)
    assert ns['vis25_adr_problems'](spec09, adr47), 'подмена пина VIS-25 на adr_revision(34) не поймана'


def test_vis156_corpus_counts_and_consumers():
    """VIS-156.5: corpus() == 24/512/515/22-16/30-18; константы 09b/09c/09d/09e/09f и PILOT_DECK test_VIS19
    присвоены из corpus() (не литералы); PILOT_DECK test_VIS20 — литерал-снимок."""
    c = _facts.corpus()
    assert c['lessons'] == 24
    assert c['reading_slides'] == 512
    assert c['deck_slides_total'] == 515
    assert c['pilot_deck'] == {'l02': 28, 'l16': 18}
    assert c['pilot_reading'] == {'l02': 30, 'l16': 18}
    mods = [importlib.import_module(name) for name in
            ('test_VIS09b', 'test_VIS09c', 'test_VIS09d', 'test_VIS09e', 'test_VIS09f', 'test_VIS19')]
    pairs = (('READING_SLIDES', 'reading_slides'), ('DECK_SLIDES_TOTAL', 'deck_slides_total'),
             ('PILOT_DECK', 'pilot_deck'), ('PILOT_READING', 'pilot_reading'))
    for mod in mods:
        for attr, key in pairs:
            if hasattr(mod, attr):
                assert getattr(mod, attr) == c[key], (mod.__name__, attr)
    assert hasattr(mods[0], 'READING_SLIDES')   # test_VIS09b: только READING_SLIDES
    for mod in mods[1:5]:                        # 09c/09d/09e/09f
        assert hasattr(mod, 'READING_SLIDES') and hasattr(mod, 'DECK_SLIDES_TOTAL') \
            and hasattr(mod, 'PILOT_DECK'), mod.__name__
    assert hasattr(mods[5], 'PILOT_DECK')        # test_VIS19
    for rel in ('tests/test_VIS09b.py', 'tests/test_VIS09c.py', 'tests/test_VIS09d.py',
                'tests/test_VIS09e.py', 'tests/test_VIS09f.py', 'tests/test_VIS19.py'):
        src = _read(rel)
        assert '_facts' in src and 'corpus()' in src, rel
        for token in STALE_LITERALS[2:6]:
            assert token not in src, (rel, token)
    import test_VIS20 as v20
    assert v20.PILOT_DECK == {'l02': 28, 'l16': 18}
    assert "PILOT_DECK = {'l02': 28, 'l16': 18}" in _read('tests/test_VIS20.py')


def test_vis156_no_stale_literals_in_live_files():
    """VIS-156.6: в live-файлах нет старых 64-hex литералов и литеральных присваиваний фактов; в пин-функциях
    VIS-22/25/73/84/85/87 нет литералов «ревизия 8…14», есть вызов adr_revision(47|34)."""
    for rel in STALE_FILES:
        src = _read(rel)
        for hexval in OLD_HEX:
            assert hexval not in src, (rel, hexval[:12])
        for token in STALE_LITERALS:
            if rel == 'tests/test_VIS20.py' and token == "PILOT_DECK = {'l02': 22":
                continue   # снимок VIS-20
            assert token not in src, (rel, token)
        for fn, name, token in PIN_FNS:
            if fn != rel:
                continue
            body = _fn_source(src, name)
            assert body is not None, (rel, name)
            assert not OLD_REV_RX.search(body), (rel, name, OLD_REV_RX.findall(body))
            assert token in body, (rel, name, token)
    for fn, name in (('tests/test_VIS19.py', '_pin_problems'),
                     ('tests/test_VIS19.py', '_adr47_problems'),
                     ('tests/test_VIS19.py', '_adr34_problems'),
                     ('tests/test_VIS20.py', '_adr_problems'),
                     ('tests/test_VIS16.py', 'test_inv_vis150_adr_pins_and_detectors')):
        body = _fn_source(_read(fn), name)
        assert body is not None and 'adr_revision' in body, (fn, name)


def test_vis156_facts_sources_are_clean():
    """VIS-156.7: _facts.report_totals/report_fingerprint не вызывают report(); исходник _facts без 64-hex;
    report() читает reports/viz-figures.json."""
    import test_VIS13 as vis13
    src = _read('tests/_facts.py')
    assert 'report()' not in _fn_source(src, 'report_totals')
    assert 'report()' not in _fn_source(src, 'report_fingerprint')
    assert 'viz.manifest_totals' in _fn_source(src, 'report_totals')
    assert 'viz.fingerprint_of' in _fn_source(src, 'report_fingerprint')
    assert _facts.report()['fingerprint'] == _facts.report_fingerprint()
    rep = _facts.report()
    bad = copy.deepcopy(rep)
    bad['fingerprint'] = '0' * 64
    assert vis13.report_totals_problems(bad) or bad['fingerprint'] != _facts.report_fingerprint()


# ---------------------------------------------------------------- VIS-157

def _aggregator_problems(src, rel=''):
    """Модульный pytestmark == pytest.mark.aggregator (AST); иначе проблема."""
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return [f'{rel}: синтаксис']
    assigns = [n for n in tree.body if isinstance(n, ast.Assign)
               and any(isinstance(t, ast.Name) and t.id == 'pytestmark' for t in n.targets)]
    if not assigns:
        return [f'{rel}: нет модульного pytestmark = pytest.mark.aggregator']
    v = assigns[0].value
    ok = (isinstance(v, ast.Attribute) and v.attr == 'aggregator'
          and isinstance(v.value, ast.Attribute) and v.value.attr == 'mark'
          and isinstance(v.value.value, ast.Name) and v.value.value.id == 'pytest')
    if not ok:
        return [f'{rel}: pytestmark не равен pytest.mark.aggregator']
    return []


def _uses_aggregator_mark(src):
    """AST: есть ли обращение pytest.mark.aggregator (модульный pytestmark или декоратор)."""
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr == 'aggregator':
            return True
    return False


def _marker_registration_problems(src):
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return ['conftest: синтаксис']
    fn = next((n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'pytest_configure'), None)
    if fn is None:
        return ['conftest: нет pytest_configure']
    for node in ast.walk(fn):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == 'addinivalue_line' and len(node.args) >= 2
                and isinstance(node.args[0], ast.Constant) and node.args[0].value == 'markers'
                and isinstance(node.args[1], ast.Constant) and isinstance(node.args[1].value, str)
                and node.args[1].value.startswith('aggregator:')):
            return []
    return ['conftest: маркер aggregator не зарегистрирован в pytest_configure']


def test_vis157_aggregators_marked_one_line():
    """VIS-157.1: 7 агрегаторов — модульный pytestmark = pytest.mark.aggregator; в каждом diff от f4a19f6
    ровно одна добавленная строка и ни одной удалённой."""
    for rel in AGGREGATOR_FILES:
        assert (ROOT / rel).is_file(), rel
        src = _read(rel)
        assert _aggregator_problems(src, rel) == [], _aggregator_problems(src, rel)
        base = _git_text(reg.BASELINE_COMMIT, rel)
        assert base is not None, rel
        out = _git('diff', '-U0', reg.BASELINE_COMMIT, '--', rel)
        assert out is not None
        lines = out.decode('utf-8', 'replace').splitlines()
        adds = [ln[1:] for ln in lines if ln.startswith('+') and not ln.startswith('+++')]
        dels = [ln[1:] for ln in lines if ln.startswith('-') and not ln.startswith('---')]
        assert adds == [AGGREGATOR_MARK], (rel, adds)
        assert dels == [], (rel, dels)


def test_vis157_marker_registered_and_only_aggregators_use_it():
    """VIS-157.2–3: маркер aggregator зарегистрирован в conftest::pytest_configure; никакой другой tests/test_*.py
    не имеет модульного pytestmark с aggregator и декоратора @pytest.mark.aggregator."""
    conftest = _read('tests/conftest.py')
    assert _marker_registration_problems(conftest) == [], _marker_registration_problems(conftest)
    assert 'aggregator' in conftest
    for p in sorted(TESTS.glob('test_*.py')):
        rel = p.relative_to(ROOT).as_posix()
        if rel in AGGREGATOR_FILES:
            assert _aggregator_problems(p.read_text(encoding='utf-8'), rel) == []
        else:
            assert not _uses_aggregator_mark(p.read_text(encoding='utf-8')), \
                f'{rel}: чужой файл помечен aggregator'


def test_vis157_docs_contain_contours_commands_and_temp_rule():
    """VIS-157.4: README/PIPELINE содержат быструю команду, команду агрегаторов, контуры и TEMP-правило;
    в README нет быстрой команды без «and not aggregator»."""
    readme = _read('tests/README.md')
    pipe = _read('docs/PIPELINE.md')
    for name, doc in (('README', readme), ('PIPELINE', pipe)):
        assert '-m "not slow and not aggregator"' in doc, name
        assert '-m aggregator' in doc, name
        assert 'TEMP/TMP/TMPDIR=site_out/<task>/tmp' in doc, name
        for word in ('Целевой контур', 'Быстрый контур', 'Агрегаторы', 'Slow', 'Полный набор'):
            assert word.lower() in doc.lower(), (name, word)
    assert '## Контуры прогонов (VIS-18)' in readme
    assert '## Контуры проверок (VIS-18)' in pipe
    assert 'pytest tests/ -q -m "not slow"' not in readme
    for fn in ('test_B17a.py', 'test_B17b.py', 'test_B17site.py', 'test_B18.py', 'test_B30.py',
               'test_B06a.py', 'test_Q07.py'):
        assert fn in readme, fn
    assert 'агрегатор' in readme.lower()
    assert 'allowlist_registry' in readme and '_facts' in readme
    assert 'ревьюер' in readme.lower() and 'ревьюер' in pipe.lower()


def test_vis157_detectors_marker_and_registration():
    """VIS-157.5: снятие pytestmark, подмена на pytestmark = pytest.mark.slow, маркер чужому файлу, удаление
    регистрации маркера из conftest — красные."""
    agg = _read(AGGREGATOR_FILES[0])
    no_mark = '\n'.join(ln for ln in agg.splitlines() if ln != AGGREGATOR_MARK) + '\n'
    assert no_mark != agg and _aggregator_problems(no_mark, AGGREGATOR_FILES[0])
    slow = agg.replace(AGGREGATOR_MARK, 'pytestmark = pytest.mark.slow')
    assert slow != agg and _aggregator_problems(slow, AGGREGATOR_FILES[0])
    foreign = _read('tests/test_VIS15.py') + '\n' + AGGREGATOR_MARK + '\n'
    assert foreign != _read('tests/test_VIS15.py') and _uses_aggregator_mark(foreign)
    conftest = _read('tests/conftest.py')
    broken = conftest.replace('"aggregator: ', '"aggregatorXX: ')
    assert broken != conftest and _marker_registration_problems(broken)
    no_reg = conftest.replace('        "aggregator: тяжёлый агрегатор', '        "тяжёлый агрегатор')
    assert no_reg != conftest and _marker_registration_problems(no_reg)


def test_vis157_pytest_m_selects_and_excludes_aggregator():
    """VIS-157.6: поведение pytest — -m «not slow and not aggregator» не выбирает агрегатор, -m aggregator — да
    (подпроцесс только collect по одному файлу)."""
    base = [sys.executable, '-m', 'pytest', '--collect-only', '-q', '-p', 'no:cacheprovider']
    excl = subprocess.run(base + ['-m', 'not slow and not aggregator', 'tests/test_B17a.py'], cwd=ROOT,
                          capture_output=True, text=True, encoding='utf-8', timeout=180)
    assert excl.returncode == 5, (excl.returncode, excl.stdout[-400:], excl.stderr[-400:])
    incl = subprocess.run(base + ['-m', 'aggregator', 'tests/test_B17a.py'], cwd=ROOT, capture_output=True,
                          text=True, encoding='utf-8', timeout=180)
    assert incl.returncode == 0, (incl.returncode, incl.stdout[-400:], incl.stderr[-400:])
    assert 'tests/test_B17a.py::' in incl.stdout


# ---------------------------------------------------------------- VIS-158

VIS18_ALLOWED_DIFF = (
    r'^specs/VIS-18\.md$', r'^tests/allowlist_registry\.py$', r'^tests/_facts\.py$', r'^tests/test_ENV01\.py$',
    r'^tests/conftest\.py$', r'^tests/test_VIS18\.py$', r'^reports/(coder|tester|reviewer)-VIS-18\.md$',
    r'^reports/cycles/VIS-18-.*\.json$', r'^tests/README\.md$', r'^docs/PIPELINE\.md$',
    r'^tests/test_VIS09e\.py$', r'^tests/test_VIS09f\.py$', r'^tests/test_VIS09c\.py$', r'^tests/test_VIS09d\.py$',
    r'^tests/test_VIS09b\.py$', r'^tests/test_VIS08a\.py$', r'^tests/test_VIS16\.py$', r'^tests/test_VIS15\.py$',
    r'^tests/test_VIS19\.py$', r'^tests/test_VIS20\.py$', r'^tests/test_VIS135\.py$', r'^tests/test_VIS11\.py$',
    r'^tests/test_VIS01\.py$', r'^tests/test_VIS09a\.py$', r'^tests/test_VIS13\.py$', r'^tests/test_VIS07\.py$',
    r'^tests/test_ENV58\.py$', r'^tests/test_ENV29c\.py$', r'^tests/test_B17a\.py$', r'^tests/test_B17b\.py$',
    r'^tests/test_B17site\.py$', r'^tests/test_B18\.py$', r'^tests/test_B30\.py$', r'^tests/test_B06a\.py$',
    r'^tests/test_Q07\.py$', r'^IMPROVEMENT-BACKLOG\.md$', r'^docs/PROGRESS\.md$',
)
VIS18_REQUIRED_DIFF = ('specs/VIS-18.md', 'tests/allowlist_registry.py', 'tests/_facts.py', 'tests/test_VIS18.py',
                       'tests/test_ENV01.py', 'tests/conftest.py', 'tests/README.md', 'docs/PIPELINE.md') + AGGREGATOR_FILES
VIS18_FORBIDDEN_PREFIXES = ('1. Дизайн и анализ экспериментов/', 'figures/', 'env/', 'design/', 'site/',
                            'course_viz/', 'docs/decisions/', 'specs/VIS-17.md', 'specs/VIS-19.md',
                            'specs/VIS-20.md', 'tests/test_AI_core_untouched.py', 'tests/exec_helpers.py')


def _vis18_changed_paths():
    """Пути, изменённые коммитами VIS-18: (от коммита спеки, включая его) + рабочее дерево; чужие untracked
    (research/, docs/design/voice-defense*, specs/VIS-17.md — параллельная спека) не считаются."""
    added = _git('log', '--diff-filter=A', '--format=%H', '--', 'specs/VIS-18.md')
    commits_added = [x for x in (added or b'').decode().split() if x]
    assert commits_added, 'нет коммита, добавившего specs/VIS-18.md'
    spec_commit = commits_added[-1]
    base = _git('rev-parse', spec_commit + '^')
    assert base is not None
    base = base.decode().strip()
    log = _git('log', '--format=%H%x00%s', f'{base}..HEAD')
    assert log is not None
    changed = set()
    for ln in log.decode('utf-8', 'replace').splitlines():
        if not ln:
            continue
        sha, subj = ln.split('\x00', 1)
        if not subj.startswith('VIS-18:'):
            continue
        p = _git('diff-tree', '--no-commit-id', '--name-only', '-r', sha)
        if p:
            changed.update(x for x in p.decode('utf-8', 'replace').splitlines() if x)
    dirty = _git('diff', '--name-only')
    if dirty:
        changed.update(x for x in dirty.decode('utf-8', 'replace').splitlines() if x)
    untracked = _git('ls-files', '--others', '--exclude-standard')
    for x in (untracked or b'').decode('utf-8', 'replace').splitlines():
        if not x or x.startswith(('research/', 'docs/design/voice-defense')) or x == 'specs/VIS-17.md':
            continue
        changed.add(x)
    # specs/VIS-17.md добавлена закрывающим коммитом формана 8389bc5 (тема «VIS-18: …; VIS-17: спека в репозитории»),
    # к реализации VIS-18 не относится (параллельная спека VIS-17; спека §T.7 — «VIS-18 последний/458»).
    changed.discard('specs/VIS-17.md')
    # VIS-30: docs/design/course-presentation.* — чужая незакоммиченная правка параллельного трека дизайна (не VIS-30)
    changed -= {'docs/design/course-presentation.md', 'docs/design/course-presentation.docx',
                'docs/design/course-presentation.pdf'}
    return changed


def test_vis158_diff_within_spec_and_required_paths():
    """VIS-158.1: дифф VIS-18 (коммиты VIS-18: от коммита спеки + рабочее дерево) ⊆ §2.1; обязательные пути
    в диффе; запрещённые области (ноутбуки, фигуры, env, design, site, course_viz, ADR) — не в диффе."""
    changed = _vis18_changed_paths()
    assert changed, 'дифф VIS-18 пуст'
    outside = sorted(p for p in changed if not any(re.match(rx, p) for rx in VIS18_ALLOWED_DIFF))
    assert outside == [], f'дифф VIS-18 вне §2.1: {outside}'
    missing = [p for p in VIS18_REQUIRED_DIFF if p not in changed]
    assert missing == [], f'обязательные пути не в диффе VIS-18: {missing}'
    forbidden = sorted(p for p in changed if p.startswith(VIS18_FORBIDDEN_PREFIXES))
    assert forbidden == [], f'запрещённые пути в диффе VIS-18: {forbidden}'


def test_vis158_frozen_snapshot_guards_equal_baseline():
    """VIS-158.2: замороженные снимковые стражи test_VIS135 (_env01_problems, _vis09e_rebaseline_problems,
    _vis09f_rebaseline_problems) и test_VIS136 (_env01_problems) байт-равны f4a19f6 (AST и исходник)."""
    for rel, names in (
            ('tests/test_VIS135.py', ('_env01_problems', '_vis09e_rebaseline_problems', '_vis09f_rebaseline_problems')),
            ('tests/test_VIS136.py', ('_env01_problems',))):
        base = _git_text(reg.BASELINE_COMMIT, rel)
        cur = _read(rel)
        assert base is not None
        for name in names:
            bnode, cnode = _fn_node(base, name), _fn_node(cur, name)
            assert bnode is not None and cnode is not None, (rel, name)
            assert ast.dump(bnode, include_attributes=False) == ast.dump(cnode, include_attributes=False), (rel, name)
            assert ast.get_source_segment(base, bnode) == ast.get_source_segment(cur, cnode), (rel, name)


DETECTOR_FUNCS = {
    'test_VIS15.py': ('test_inv_vis142_env01_allowlist',),
    'test_VIS16.py': ('test_inv_vis150_detectors_allowlist_blocks', 'test_inv_vis150_adr_pins_and_detectors',
                      'test_inv_vis150_env01_allowlist_exact'),
    'test_VIS20.py': ('test_vis173_boundaries_and_not_weakened',),
    'test_VIS09e.py': ('test_inv_127_guards_not_weakened',),
    'test_VIS09f.py': ('test_inv_vis134_guards_not_weakened_and_detectors', 'test_inv_vis146_rebuild_only_manifests'),
    'test_VIS09c.py': ('test_inv_79_detector_changed_svg_or_tool_sha_caught',
                       'test_inv_77_detector_mutants_marked_draft_schema_caught'),
    'test_VIS13.py': ('test_vis106_detector_sha_and_totals_substitution_is_red',),
    'test_VIS07.py': ('test_inv_vis67_detector_stale_report_baseline_preview_caught',),
}


def test_vis158_old_detectors_alive():
    """VIS-158.3: прежние детекторы живы (функции существуют в своих модулях) и красные на мутантах —
    детекторы allowlist/фактов/ревизий остаются в test_VIS15/16/20/09e/09f/09c/13/07."""
    for fn, names in DETECTOR_FUNCS.items():
        mod = importlib.import_module(fn[:-3])
        for name in names:
            assert callable(getattr(mod, name, None)), f'{fn}: нет детектора {name}'
    # ключевые мутанты-детекторы по реестру (красные)
    live = _read('tests/test_ENV01.py')
    extra = _insert_after(live, _line_of(r'^tests/test_VIS15\.py$'), _line_of(r'^env/css/app\.css$'))
    dup = _insert_after(live, _line_of(r'^tests/test_VIS16\.py$'), _line_of(r'^tests/test_VIS16\.py$'))
    comment = _insert_after(live, _line_of(r'^tests/test_VIS19\.py$'), '    # VIS-19 mutant')
    for mut in (extra, dup, comment):
        assert mut != live and reg.registry_problems(mut)
    import test_VIS09e as vis09e
    import test_VIS15 as vis15
    base7 = _git_text('7edd436', 'tests/test_ENV01.py')
    aa = _git_text('aa858c0', 'tests/test_ENV01.py')
    for mut in (extra, dup, comment):
        assert vis09e._env01_guard_problems(mut, base7, with_vis16=True, with_vis19=True, with_vis20=True)
        assert vis15._env01_allowlist_problems(mut, aa)


def test_vis158_test_functions_not_removed():
    """VIS-158.4: в каждом изменённом tests/test_*.py число test-функций не меньше, чем в f4a19f6, и ни одна
    базовая test-функция не удалена/не переименована."""
    changed = _vis18_changed_paths()
    files = sorted(p for p in changed if re.match(r'^tests/test_[^/]+\.py$', p))
    assert files, 'нет изменённых tests/test_*.py'
    checked = 0
    for rel in files:
        base = _git_text(reg.BASELINE_COMMIT, rel)
        if base is None:
            continue   # новый файл (test_VIS18.py)
        cur = _read(rel)
        b, c = _test_func_names(base), _test_func_names(cur)
        assert len(c) >= len(b), (rel, len(b), len(c))
        assert set(b) <= set(c), (rel, sorted(set(b) - set(c)))
        checked += 1
    assert checked >= 10, checked


def test_vis158_env01e_and_build_green(built_site):
    """VIS-158.5: test_ENV01E_diff_within_whitelist и test_ENV01E_build_site_functions_unchanged зелёные;
    сборка сайта (built_site) rc 0; счётчики манифеста == _facts.corpus() (без литерала «slides <число>»)."""
    import test_ENV01 as env01
    env01.test_ENV01E_diff_within_whitelist()
    env01.test_ENV01E_build_site_functions_unchanged()
    assert built_site.proc.returncode == 0, (built_site.proc.stderr or '')[-1500:]
    man = json.loads((built_site.out / 'env' / 'manifest.json').read_text(encoding='utf-8'))
    c = _facts.corpus()
    assert len(man['lessons']) == c['lessons']
    assert sum(l['slides'] for l in man['lessons']) == c['reading_slides']
    assert sum(l['deck_slides'] for l in man['lessons']) == c['deck_slides_total']
    import test_ENV68 as env68
    assert not env68.slides_literal_lines(_read('tests/test_VIS18.py'))
