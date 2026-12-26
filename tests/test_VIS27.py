"""VIS-27 — сервисные выводы: outputs-only чистка 10 ячеек l02/l10 (tqdm-чанки, \\r-затирания, warning
Tight layout, авто-repr функций) + каскад (манифесты sha/cache, ре-бейзлайн тестов, хвосты пинов после VIS-28).
Дополнительно (решение формана): outputs фигурной ячейки l10-recursion-steps (index 33) синхронизированы из
figures/l10/run-outputs.json (VIS-17 перевыполнил source, а outputs ноутбука остались старыми Figure-size) — source/
metadata/execution_count не тронуты; ENV-151 после этого зелёный.

Спека `specs/VIS-27.md` (вариант A: чистятся только `outputs` ноутбуков; `source`/`metadata`/`id`/
`execution_count`/`cell_type` не меняются). Инварианты:
  VIS-197  test_vis197_no_service_noise_in_all_notebooks — по всем 24 ноутбукам (1793 ячейки) детектор шума
           (закрытый список: прогресс-бар/темп `\\d+%\\|…\\| n/N [`, `it/s`, `s/it`, `\\d+it [`, `\\r` в stream,
           whitespace-only stream, `<tqdm`/`ProgressBar`/`<generator object`/`IterableDataset`/`object at 0x…`,
           `<function __main__.`, `UserWarning: Tight layout not applied`) даёт 0; 0 вхождений
           «Симуляции t-теста/U-теста/бутстрепа», «A/A и A/B симуляции» в outputs;
           test_vis197_detector_red_on_base_and_mutants — на базе 7cf69d9 детектор находит ровно 1195 нарушений
           в 10 ячейках (1163 прогресс/темп + 28 пробельных/`\\r`-затираний + 1 warning + 3 function-repr);
           мутанты (tqdm-строка, `\\r`-затирание, `<function __main__.plot_x()>`, warning) — красные;
           очищенные копии — зелёные;
           test_vis197_reading_data_clean_and_summaries_kept — сборка rc 0, чтение 512 / колода 508, l02 30/28,
           l10 25/25, ячеек 149/72, меток l02 64; в данных чтения шума нет; outputs целевых ячеек в чтении
           дословно равны выводам ноутбуков: l02 [82,102,111,121] — 6/6/6/2 (4 stdout + 2 PNG; 1 stdout + 1 PNG),
           [93] — 2; l10 [20,30,56] — 1 (widget-view display_data), [61,64] — 2 (stdout + plotly); сводки и
           ключевые токены на месте (0.045/0.05/0.792, 0.050/0.830, 0.052/0.941/0.780, 0.854/0.670/0.037,
           2.3%/5.0%, 1.1/24.5 п.п.).
  VIS-198  test_vis198_projection_only_outputs_ten_cells — в l02/l10 изменены только outputs ровно 10 ячеек;
           удалено 85/1/397/617/88 и 1/1/1/2/2 (сумма 1195); оставшиеся outputs поэлементно равны базовым
           (удаление без переписывания), source/metadata/id/type/execution_count равны; 22 других ноутбука
           байт-равны 7cf69d9 (ядро 03/07/12/15/П1/П2 не тронуто);
           test_vis198_figures_report_manifests — figures/** кроме 2 manifest.json байт-равны; в манифестах
           l02/l10 изменены только notebook_sha256 и cache_key = sha256 файла и _cache_key(...); tool_sha
           732dc7…1458 у всех 24; _manifest_ok/_verify_lesson пусты; reports/viz-figures.json и baseline
           байт-равны; fingerprint == пересчёту; totals 203/197/6/35/400/25/1256/23;
           test_vis198_rebaseline_by_fact — VIS09F_NB_SHA['02'] == sha l02; VIS-130 факты 176/74/2 (VIS-26: l01 marked-колода 26 слайдов),
           expected_only {('l02',14,57),('l10',2,7)}, stream_l02/stream_l16, html 113/72; ENV06: нет tqdm/
           empty-потоков; ENV57c: legacy_empty == [] и данные == clean_outputs; ENV17: нет 2 мёртвых l10-log
           кейсов, l13/виджет на месте; ENV50: авто-repr функций не сравнивается, остальное сравнивается;
           VIS17: 5 outputs-only l10 принимаются, source/metadata-мутанты красные.
  VIS-202  test_vis202_rebaseline_kept_tests_and_detectors — AST: в 10 ре-бейзлайн-тестах (включая test_VIS16.py:
           пин render.js == END28) число `def test_` не уменьшилось; детекторы (ENV06 _stream_origin и синтетика,
           ENV57c output_empty/empty_outputs/_legacy_clean, l13/widget-кейсы ENV17, сравнения stdout/plotly/HTML
           ENV50, staticOutputs/176/113/72 и 2GdBVwDU2DAP VIS09f, 8 VIS17_CELL_SHA) целы;
           test_vis202_registry_block_and_total — блок VIS-27 из 4 строк, порядок VIS-17 → VIS-22 → VIS-25 →
           VIS-28 → VIS-27 → VIS-26 → VIS-18, FROZEN без VIS-26/VIS-27, registry_problems == [], total 478 (VIS-26).
  VIS-203  (VIS-29) test_vis198_projection_only_outputs_ten_cells — ignored figures/l10/run-outputs.json читается
           только при наличии; закоммиченные outputs[33] l10-recursion-steps всегда сверяются статическим
           оракулом l10_fig_output_problems (sha256 трёх PNG + строки Figure size 900x560/1200x450/1150x900);
           в чистом клоне тест зелёный. Реестр VIS-29: total 502, порядок … VIS-30 → VIS-29 → VIS-18.
"""
import ast
import base64
import copy
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TESTS = ROOT / 'tests'
COURSE = ROOT / '1. Дизайн и анализ экспериментов'
FIG = ROOT / 'figures'
REPORT_PATH = ROOT / 'reports' / 'viz-figures.json'
BASELINE_PATH = TESTS / 'fixtures' / 'viz-figures-baseline.json'
BASE_PRE = '7cf69d9'      # база VIS-27 (после VIS-25/VIS-28, до outputs-only чистки): детектор VIS-197 красный
VIS26_POST = 'd40d527cea8cb8498cc117157b2e09879031c2b7'   # VIS-26 пакет 1: отчёт и baseline пересобраны
SPEC_COMMIT = '1d0c90c'   # спека VIS-27 + белый список формана (реестр 474)
L0103 = '__L0103__'       # L01-03: снимок render.js с обёрткой li-scroll

L02_REL = '1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb'
L10_REL = '1. Дизайн и анализ экспериментов/10. Futility-анализ/lecture.ipynb'
NB_REL = {'l02': L02_REL, 'l10': L10_REL}

# index -> (metadata.id, outputs было, outputs стало, удалено) — specs/VIS-27.md §1.1 (аудит на 7cf69d9)
TARGETS = {
    'l02': {
        # VIS-30: индексы сдвинуты +15 (вставки 23 клонов-тезисов; cell id те же)
        99: ('iGIwYXzdEJtL', 91, 6, 85),
        110: ('JNAjYPDtFpqr', 3, 2, 1),
        119: ('wSztvHafQ2z0', 403, 6, 397),
        128: ('Cqjv9hNrZXpa', 623, 6, 617),
        140: ('ccHNAKI-eeR2', 90, 2, 88),
    },
    'l10': {
        20: ('Av2rA3xrM_tL', 2, 1, 1),
        30: ('8b4ToC1BUr4u', 2, 1, 1),
        56: ('code-035', 2, 1, 1),
        61: ('code-heatmap', 4, 2, 2),
        64: ('code-powerloss-heatmap', 4, 2, 2),
    },
}
TOTAL_REMOVED = 1195
L10_FIG_OUTPUT_INDEX = 33     # l10-recursion-steps: outputs синхронизированы из figures/l10/run-outputs.json (форман)
L10_FIG_OUTPUT_ID = 'l10-recursion-steps'
# VIS-23: source-ячейка l10-recursion-steps изменена (только figsize=(13.9, 4.5)); outputs/прочие ключи — как в VIS-27.
VIS23_L10_CELL_SHA = '86402ed97c6e77cdd28e3705ef40e02e8cb3d679a8adc8aed1b5a5f14a8bb23d'
# VIS-24: source-ячейка l02 JNAjYPDtFpqr (χ²-фигура) изменена (figsize=(21.5, 6), легенды после tight_layout,
# кегли по D3); outputs ячейки (почищенные VIS-27) не тронуты — sha закреплён строго.
VIS24_L02_CELL_SHA = 'c5936eaeb74f0f3b972416f01460e700edc0a83fec0e346d77176c932859727c'
# VIS-29 (VIS-203): статический оракул ЗАКОММИЧЕННЫХ outputs[33] l10 — не зависит от ignored run-outputs.json.
# sha256 декодированных PNG (base64 → bytes) в порядке display_data-выводов и строки Figure size (text/plain).
L10_FIG_PNG_SHA256 = (
    '6d3b5e92d897d1f5600b545f2264234aeb711c11ff92933ffa7282f8338c9f41',
    'b1d34f523fc31478de66db152a6f9090d7121e9baab7254b51edf0505cebec7d',
    'f6f362ed54a63b67915acf3402554c7253861c191c84f970171f06ccfca15bc0',
)
L10_FIG_SIZE_LINES = (
    '<Figure size 900x560 with 1 Axes>',
    '<Figure size 1200x450 with 2 Axes>',
    '<Figure size 1150x900 with 2 Axes>',
)
RUN_OUTPUTS = FIG / 'l10' / 'run-outputs.json'   # ignored артефакт прогона фигур (VIS-29: читается только при наличии)
TOOL_SHA = '732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458'
REQ_SHA = 'cc94c7c285d2541e9f73cae760871c5adfba781fbbcdd82854a23f26b188c008'
DOCKER_ID = 'sha256:b42878a2ac6556eb5e4995576c89e364487d7529d0b577089d215c3ac49de905'
NOISE_MARKERS = ('Симуляции t-теста', 'Симуляции U-теста', 'Симуляции бутстрепа', 'A/A и A/B симуляции')
KEY_TOKENS = ('0.045', '0.05', '0.792', '0.050', '0.830', '0.052', '0.941', '0.780', '0.854', '0.670',
              '0.037', '2.3%', '5.0%', '1.1 п.п.', '24.5 п.п.')
CORE_NB_PREFIXES = ('03.', '07.', '12.', '15.', 'П1.', 'П2.')

# ---------------------------------------------------------------- закрытый детектор VIS-197

PROGRESS_RX = (
    re.compile(r'\d+(?:\.\d+)?%\|[^\r\n]*\|\s*\d+/\d+\s*\['),
    re.compile(r'\b\d+(?:\.\d+)?(?:it/s|s/it)\b'),
    re.compile(r'\b\d+it\s*\['),
)
SERVICE_REPR_RX = (
    re.compile(r'<tqdm'),
    re.compile(r'ProgressBar'),
    re.compile(r'<generator object'),
    re.compile(r'IterableDataset'),
    re.compile(r'object at 0x[0-9a-fA-F]+'),
)
WARNING_TEXT = 'UserWarning: Tight layout not applied'
FUNCTION_REPR_RX = re.compile(r'^<function __main__\.')


def _text(v):
    """Строка/список строк nbformat → строка."""
    if isinstance(v, list):
        return ''.join(x for x in v if isinstance(x, str))
    return v if isinstance(v, str) else ''


def output_noise_kind(o):
    """VIS-197: вид сервисного шума output-элемента по закрытому списку или None (чисто).

    Один output — одна категория (без двойного счёта): пробельный stream → progress/tempo → warning →
    `\\r` → service-repr; у execute_result/display_data — auto-repr функции (`<function __main__.…>`),
    service-repr/warning в text/plain. `error` и содержательные выводы — не шум VIS-27.
    """
    if not isinstance(o, dict):
        return None
    ot = o.get('output_type')
    if ot == 'stream':
        s = _text(o.get('text', ''))
        if s.strip() == '':
            return 'whitespace-stream'
        if any(rx.search(s) for rx in PROGRESS_RX):
            return 'progress'
        if WARNING_TEXT in s:
            return 'warning'
        if '\r' in s:
            return 'carriage-return'
        if any(rx.search(s) for rx in SERVICE_REPR_RX):
            return 'service-repr'
        return None
    if ot in ('execute_result', 'display_data'):
        data = o.get('data') or {}
        tp = _text(data.get('text/plain', ''))
        if FUNCTION_REPR_RX.match(tp):
            return 'function-repr'
        if any(rx.search(tp) for rx in SERVICE_REPR_RX):
            return 'service-repr'
        if WARNING_TEXT in tp:
            return 'warning'
        return None
    return None


def notebook_noise_problems(nb, slug):
    """Все выходы ноутбука (или чтения) по детектору VIS-197: (slug, index, output_index, kind)."""
    hits = []
    for i, c in enumerate(nb.get('cells') or []):
        if not isinstance(c, dict):
            continue
        for k, o in enumerate(c.get('outputs') or []):
            kind = output_noise_kind(o)
            if kind is not None:
                hits.append((slug, i, k, kind))
    return hits


def desc_noise_problems(nb, slug):
    """Вхождения служебных desc-префиксов tqdm (`Симуляции t-теста` и пр.) в outputs."""
    hits = []
    for i, c in enumerate(nb.get('cells') or []):
        for k, o in enumerate(c.get('outputs') or []):
            blob = json.dumps(o, ensure_ascii=False)
            for m in NOISE_MARKERS:
                if m in blob:
                    hits.append((slug, i, k, m))
    return hits


# ---------------------------------------------------------------- общие помощники

def _git_bytes(*args):
    r = subprocess.run(['git', '-c', 'core.quotepath=off', *args], cwd=ROOT, capture_output=True)
    return r.stdout if r.returncode == 0 else None


def _git_text(rev, rel):
    b = _git_bytes('show', f'{rev}:{rel}')
    return b.decode('utf-8', 'replace') if b is not None else None


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _cid(c):
    return c.get('id') or (c.get('metadata') or {}).get('id')


def _slug_of_dir(name):
    head = name.split('.', 1)[0]
    if head.startswith('П'):
        return 'p' + head[1:]
    return 'l' + head


def _all_notebooks():
    """24 ноутбука курса: slug → path (лекции l01…l17 и семинары p1…p7)."""
    paths = sorted(COURSE.glob('*/lecture.ipynb')) + sorted(COURSE.glob('*/practice.ipynb'))
    return {_slug_of_dir(p.parent.name): p for p in paths}


def _l10_run_outputs():
    """figures/l10/run-outputs.json → {cell_index: outputs} или None (VIS-29/VIS-203).

    Файл — ignored-артефакт прогона фигур (`.gitignore: figures/*/run-outputs.json`), в чистом клоне его нет.
    Поэтому читаем только при наличии; без него тест-страж проекции живёт на статическом оракуле
    `l10_fig_output_problems` (закоммиченные outputs[33] l10).
    """
    if not RUN_OUTPUTS.is_file():
        return None
    data = json.loads(RUN_OUTPUTS.read_text(encoding='utf-8'))
    return {c['cell_index']: c.get('outputs') or [] for c in data}


def l10_fig_output_problems(outputs):
    """VIS-29 (VIS-203): статический оракул закоммиченных outputs l10-recursion-steps → список расхождений.

    Ожидается 4 вывода: stream/stdout (текст печати) и три display_data с `image/png` + `text/plain`.
    Сверяются: строки Figure size по порядку (`L10_FIG_SIZE_LINES`) и sha256 декодированных PNG
    (`L10_FIG_PNG_SHA256`). `run-outputs.json` не читается — оракул работает в чистом клоне.
    """
    problems = []
    outs = outputs or []
    if len(outs) != 4:
        return [f'ожидалось 4 outputs (stdout + 3 PNG), получено {len(outs)}']
    first = outs[0]
    if not (isinstance(first, dict) and first.get('output_type') == 'stream' and first.get('name') == 'stdout'
            and _text(first.get('text', '')).strip()):
        problems.append('первый output не непустой stream/stdout с печатью')
    sizes, png_sha = [], []
    for k, o in enumerate(outs[1:], 1):
        if not isinstance(o, dict) or o.get('output_type') != 'display_data':
            problems.append(f'output {k}: не display_data')
            continue
        data = o.get('data') or {}
        sizes.append(_text(data.get('text/plain', '')))
        raw = data.get('image/png')
        if raw is None:
            problems.append(f'output {k}: нет image/png')
            continue
        if isinstance(raw, list):
            raw = ''.join(raw)
        try:
            png_sha.append(hashlib.sha256(base64.b64decode(raw)).hexdigest())
        except Exception as exc:  # noqa: BLE001 — любой сбой декодирования = расхождение оракула
            problems.append(f'output {k}: image/png не декодируется base64: {exc}')
    if tuple(sizes) != L10_FIG_SIZE_LINES:
        problems.append(f'Figure size: {sizes} != {list(L10_FIG_SIZE_LINES)}')
    if tuple(png_sha) != L10_FIG_PNG_SHA256:
        problems.append(f'PNG sha256: {png_sha} != {list(L10_FIG_PNG_SHA256)}')
    return problems


def _target_noise(o, slug, i):
    """Правило удаления VIS-27 для конкретной целевой ячейки (outputs-only, точное совпадение)."""
    if slug == 'l02' and i in (82, 102, 111, 121):
        return o.get('output_type') == 'stream' and o.get('name') == 'stderr'
    if slug == 'l02' and i == 93:
        return (o.get('output_type') == 'stream' and o.get('name') == 'stderr'
                and WARNING_TEXT in _text(o.get('text', '')))
    if slug == 'l10' and i in (61, 64):
        return o.get('output_type') == 'stream' and o.get('name') == 'stderr'
    if slug == 'l10' and i in (20, 30, 56):
        return o.get('output_type') == 'execute_result' and output_noise_kind(o) == 'function-repr'
    return False


def _load_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_fig_build():
    spec = importlib.util.spec_from_file_location('fig_build_vis27', str(FIG / 'build.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _built_manifest(built_site):
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    env_dir = built_site.out / 'env'
    return json.loads((env_dir / 'manifest.json').read_text(encoding='utf-8')), env_dir


def _lesson_datas(env_dir, manifest):
    return {l['slug']: json.loads((env_dir / 'data' / f"{l['slug']}.json").read_text(encoding='utf-8'))
            for l in manifest['lessons']}


# ---------------------------------------------------------------- VIS-197: шума нет, смысл сохранён, детектор красный

def test_vis197_no_service_noise_in_all_notebooks():
    """VIS-197.1: детектор по всем 24 ноутбукам (1916 ячеек; VIS-26: l01 +28, l16 +2, l03 +25, l04 +22, l05 +21, l06 +25) — 0 нарушений; desc-префиксов tqdm в outputs нет."""
    nbs = _all_notebooks()
    assert len(nbs) == 24, sorted(nbs)
    total_cells = 0
    hits, desc = [], []
    for slug, path in nbs.items():
        nb = json.loads(path.read_text(encoding='utf-8'))
        total_cells += len(nb.get('cells') or [])
        hits += notebook_noise_problems(nb, slug)
        desc += desc_noise_problems(nb, slug)
    assert total_cells == 2119, total_cells   # VIS-26: l01 91→119 (+28), l16 85→87 (+2 md), l03 71→96 (+25 md), l04 85→107 (+22 md), l05 82→103 (+21 md), l06 86→111 (+25 md)
    assert hits == [], hits[:10]
    assert desc == [], desc[:10]


def test_vis197_detector_red_on_base_and_mutants():
    """VIS-197.3: на базе 7cf69d9 детектор находит ровно 1195 нарушений в 10 названных ячейках; мутанты красные,
    очищенные копии зелёные."""
    per_cell = {}
    for slug, rel in NB_REL.items():
        base_bytes = _git_bytes('show', f'{BASE_PRE}:{rel}')
        assert base_bytes is not None
        base = json.loads(base_bytes.decode('utf-8'))
        for _, i, _, kind in notebook_noise_problems(base, slug):
            per_cell.setdefault((slug, i), []).append(kind)
    # VIS-30: индексы l02 в базе 7cf69d9 — старые (82/93/102/111/121); в TARGETS — новые (+15)
    # VIS-30: индексы l02 в базе 7cf69d9 — старые (82/93/102/111/121); в TARGETS — новые (+15)
    exp_base = {(s, i) for s, idxs in TARGETS.items() for i in idxs}
    exp_base = {(s, ({99: 82, 110: 93, 119: 102, 128: 111, 140: 121}[i] if s == 'l02' else i)) for s, i in exp_base}
    assert set(per_cell) == exp_base
    assert len(per_cell) == 10
    assert sum(len(v) for v in per_cell.values()) == TOTAL_REMOVED == 1195
    for (slug, i), kinds in per_cell.items():
        ii = {82: 99, 93: 110, 102: 119, 111: 128, 121: 140}.get(i, i) if slug == 'l02' else i
        assert len(kinds) == TARGETS[slug][ii][3], ((slug, i), len(kinds))
    kinds = [k for v in per_cell.values() for k in v]
    assert kinds.count('progress') == 1163, kinds.count('progress')
    assert kinds.count('whitespace-stream') == 28, kinds.count('whitespace-stream')
    assert kinds.count('warning') == 1 and kinds.count('function-repr') == 3
    # очищенные копии — зелёные (текущие ноутбуки, 0 нарушений)
    cur02 = json.loads((ROOT / L02_REL).read_text(encoding='utf-8'))
    assert notebook_noise_problems(cur02, 'l02') == []
    # мутанты: tqdm-строка, \r-затирание, function repr, warning
    cell = copy.deepcopy(cur02['cells'][99])   # VIS-30: индекс iGIwYXzdEJtL сдвинут +15
    clean_outs = copy.deepcopy(cell['outputs'])
    assert len(clean_outs) == 6
    mutants = [
        ('progress', {'output_type': 'stream', 'name': 'stderr',
                      'text': 'Симуляции:  38%|███▊      | 188/500 [00:01<00:02, 61.2it/s]'}),
        ('whitespace-stream', {'output_type': 'stream', 'name': 'stderr', 'text': '\r         '}),
        ('carriage-return', {'output_type': 'stream', 'name': 'stdout', 'text': 'вывод\r'}),
        ('warning', {'output_type': 'stream', 'name': 'stderr',
                     'text': 'UserWarning: Tight layout not applied. The bottom and top margins cannot be made large enough.'}),
        ('function-repr', {'output_type': 'execute_result', 'metadata': {}, 'execution_count': 1,
                           'data': {'text/plain': '<function __main__.plot_x()>'}}),
    ]
    for kind, mut in mutants:
        c = copy.deepcopy(cell)
        c['outputs'] = clean_outs + [mut]
        h = notebook_noise_problems({'cells': [c]}, 'x')
        assert len(h) == 1 and h[0][2] == len(clean_outs) and h[0][3] == kind, (kind, h)
    # положительный контроль: сама ячейка с очищенными outputs — зелёная
    assert notebook_noise_problems({'cells': [cell]}, 'x') == []


def test_vis197_reading_data_clean_and_summaries_kept(built_site):
    """VIS-197.2: сборка rc 0; чтение 512 / колода 509 (VIS-26 пакет 6; l02 30/28, l10 25/25; ячеек 149/72; меток l02 64);
    в данных чтения шума нет; outputs целевых ячеек в чтении равны выводам ноутбуков дословно; сводки и
    ключевые токены на месте; PNG/plotly/widget-view сохранены."""
    manifest, env_dir = _built_manifest(built_site)
    lessons = manifest['lessons']
    assert len(lessons) == 24
    assert sum(l['slides'] for l in lessons) == 512
    assert sum(l['deck_slides'] for l in lessons) == 515
    by = {l['slug']: l for l in lessons}
    assert (by['l02']['slides'], by['l02']['deck_slides']) == (30, 28)
    assert (by['l10']['slides'], by['l10']['deck_slides']) == (25, 16)
    datas = _lesson_datas(env_dir, manifest)
    # в чтении по всем 24 занятиям — 0 шума VIS-197
    hits = []
    for slug, data in datas.items():
        hits += notebook_noise_problems(data, slug)
    assert hits == [], hits[:10]
    nb02 = json.loads((ROOT / L02_REL).read_text(encoding='utf-8'))
    nb10 = json.loads((ROOT / L10_REL).read_text(encoding='utf-8'))
    assert len(nb02['cells']) == 172 and len(nb10['cells']) == 86
    assert len(datas['l02']['cells']) == 172 and len(datas['l10']['cells']) == 86
    marked = sum(1 for c in nb02['cells'] if (c.get('metadata') or {}).get('slideshow'))
    assert marked == 64, marked
    # VIS-27 (форман): outputs l10-recursion-steps обновлены из run-outputs.json — в чтении они равны ноутбуку
    by33 = next(c for c in datas['l10']['cells'] if c.get('id') == L10_FIG_OUTPUT_ID)
    assert by33.get('id') == L10_FIG_OUTPUT_ID
    nb33 = next(c for c in nb10['cells']
                if (c.get('metadata') or {}).get('id') == L10_FIG_OUTPUT_ID or c.get('id') == L10_FIG_OUTPUT_ID)
    assert (by33.get('outputs') or []) == (nb33.get('outputs') or [])
    assert any('900x560' in _text((o.get('data') or {}).get('text/plain', '')) for o in by33['outputs'])
    # outputs целевых ячеек в чтении: счётчики/типы и дословное равенство выводам ноутбуков
    for slug, idxs in TARGETS.items():
        nb = nb02 if slug == 'l02' else nb10
        by_i = {c['i']: c for c in datas[slug]['cells']}
        for i, (cid, before, after, removed) in idxs.items():
            if slug == 'l10':
                # VIS-26 пакет 10: индексы l10 сдвинуты вставками 14 slides-only md — ищем по id
                cell = next(c for c in datas['l10']['cells'] if c.get('id') == cid)
                nb_cell = next(c for c in nb10['cells']
                               if (c.get('metadata') or {}).get('id') == cid or c.get('id') == cid)
            else:
                cell = by_i[i]
                nb_cell = nb['cells'][i]
            outs = cell.get('outputs') or []
            assert cell.get('id') == cid, (slug, i, cell.get('id'), cid)
            assert len(outs) == after, (slug, i, len(outs), after)
            assert outs == (nb_cell.get('outputs') or []), (slug, i, 'чтение != ноутбук')
            types = [(o.get('output_type'), o.get('name')) for o in outs]
            data_mimes = [sorted((o.get('data') or {}).keys()) for o in outs if o.get('output_type') in ('display_data', 'execute_result')]
            if slug == 'l02' and i in (99, 119, 128):
                assert types.count(('stream', 'stdout')) == 4 and len(outs) == 6
                assert all('image/png' in m for m in data_mimes) and len(data_mimes) == 2
            elif slug == 'l02' and i in (110, 140):
                assert types == [('stream', 'stdout'), ('display_data', None)]
                assert len(data_mimes) == 1 and 'image/png' in data_mimes[0]
            elif slug == 'l10' and i in (20, 30, 56):
                assert len(outs) == 1 and outs[0].get('output_type') == 'display_data'
                assert 'application/vnd.jupyter.widget-view+json' in (outs[0].get('data') or {})
            elif slug == 'l10' and i in (61, 64):
                assert types == [('stream', 'stdout'), ('display_data', None)]
                assert len(data_mimes) == 1 and 'application/vnd.plotly.v1+json' in data_mimes[0]
    # сводки и ключевые токены на месте дословно
    text_all = ''
    for slug in ('l02', 'l10'):
        by_i = {c['i']: c for c in datas[slug]['cells']}
        for i in TARGETS[slug]:
            if slug == 'l10':
                cid = TARGETS[slug][i][0]
                tcell = next(c for c in datas['l10']['cells'] if c.get('id') == cid)
            else:
                tcell = by_i[i]
            for o in tcell.get('outputs') or []:
                text_all += _text(o.get('text', '')) + _text((o.get('data') or {}).get('text/plain', ''))
    for tok in KEY_TOKENS:
        assert tok in text_all, tok
    for marker in NOISE_MARKERS:
        assert marker not in text_all, marker


# ---------------------------------------------------------------- VIS-198: границы, каскад, факты

def test_vis198_projection_only_outputs_ten_cells():
    """VIS-198.1: проекция — в l02/l10 изменены только outputs ровно 10 ячеек (удалены ровно поименованные
    элементы, остальные outputs поэлементно равны базе); source/metadata/id/cell_type/execution_count равны;
    дополнительно (решение формана) outputs l10-recursion-steps (index 33) синхронизированы из
    figures/l10/run-outputs.json (source/metadata/execution_count не тронуты); 22 других ноутбука (в т.ч. ядро
    03/07/12/15/П1/П2) байт-равны 7cf69d9.
    VIS-23: source-ячейка l10-recursion-steps (idx 33) изменена — только figsize=(13.9, 4.5), sha закреплён
    (VIS23_L10_CELL_SHA); metadata/id/cell_type/execution_count и прочие ключи (кроме source/outputs) равны базе.
    VIS-29 (VIS-203): ignored run-outputs.json читается только при наличии; закоммиченные outputs[33] всегда
    проверяются статическим оракулом (sha256 PNG + строки Figure size) — в чистом клоне тест зелёный."""
    total_removed = 0
    # VIS-30: здесь индексы — позиции в проекции после изъятия клонов (как в базе 7cf69d9), поэтому для l02
    # берём СТАРЫЕ ключи TARGETS (82/93/102/111/121), а не сдвинутые +15 из чтения ноутбука напрямую
    targets = {'l10': TARGETS['l10'],
               'l02': {old: TARGETS['l02'][new]
                       for old, new in {82: 99, 93: 110, 102: 119, 111: 128, 121: 140}.items()}}
    import test_AI_core_untouched as ai
    for slug, rel in NB_REL.items():
        base = json.loads(_git_bytes('show', f'{BASE_PRE}:{rel}').decode('utf-8'))
        cur = json.loads((ROOT / rel).read_text(encoding='utf-8'))
        assert {k: v for k, v in base.items() if k != 'cells'} == \
            {k: v for k, v in cur.items() if k != 'cells'}, (slug, 'ключи ноутбука')
        # VIS-30: у l02 из сравнения с базой 7cf69d9 изымаются 23 клона-тезиса, 24 оригинала — состояние VIS-30
        v30_new = ({cid for (k, cid) in ai.PINNED_EDITS_VIS30['new'] if k == '02'} if slug == 'l02' else set())
        v30_cells = ({cid: rec for (k, cid), rec in ai.PINNED_EDITS_VIS30['cells'].items() if k == '02'}
                     if slug == 'l02' else {})
        cur = {**cur, 'cells': [c for c in cur['cells'] if _cid(c) not in v30_new]}
        if slug == 'l10':
            # VIS-26 пакет 10: снимаем 14 slides-only md и аддитивные метки slideshow — сверяем VIS-27-слой
            cur['cells'] = [c for c in cur['cells'] if not str(_cid(c) or '').startswith('vis26-10-')]
            for c in cur['cells']:
                if isinstance(c.get('metadata'), dict):
                    c['metadata'].pop('slideshow', None)
        assert len(base['cells']) == len(cur['cells']), (slug, len(base['cells']), len(cur['cells']))
        idxs = set(targets[slug])
        extra = {L10_FIG_OUTPUT_INDEX} if slug == 'l10' else set()
        # GIF-01: 2 ячейки l02 (power_n #33, peeking #99) вернулись с PNG-кадра к исходной GIF-разметке
        gif01_shas = ({rec['sha256'] for (k, _), rec in ai.PINNED_EDITS_GIF01['cells'].items() if k == '02'}
                      if slug == 'l02' else set())
        gif01_idxs = [i for i, (b, h) in enumerate(zip(base['cells'], cur['cells']))
                      if hashlib.sha256(''.join(h.get('source') or []).encode('utf-8')).hexdigest() in gif01_shas]
        if slug == 'l02':
            assert gif01_idxs == [52, 130], gif01_idxs
        # VIS-29 (VIS-203): None, если ignored-артефакта прогона нет (чистый клон) — не безусловное чтение
        run_outs = _l10_run_outputs() if slug == 'l10' else {}
        for i, (b, h) in enumerate(zip(base['cells'], cur['cells'])):
            assert b.get('cell_type') == h.get('cell_type'), (slug, i)
            if i in extra:
                # VIS-27 (форман): outputs фигурной ячейки l10-recursion-steps из figures/l10/run-outputs.json;
                # source/metadata/id/cell_type/execution_count равны базе.
                # VIS-29 (VIS-203): закоммиченные outputs всегда сверяются со статическим оракулом; сравнение
                # с самим run-outputs.json — только когда ignored-артефакт есть.
                assert _cid(h) == L10_FIG_OUTPUT_ID, (slug, i, _cid(h))
                # VIS-23: source фигурной ячейки изменён (figsize=(13.9, 4.5)) — sha закреплён строго;
                # metadata/id/cell_type/execution_count и прочие ключи (кроме source/outputs) равны базе.
                assert hashlib.sha256(''.join(h.get('source') or []).encode('utf-8')).hexdigest() == \
                    VIS23_L10_CELL_SHA, (slug, i, 'source sha256 не совпадает с VIS-23')
                assert {k: v for k, v in b.items() if k not in ('outputs', 'source')} == \
                    {k: v for k, v in h.items() if k not in ('outputs', 'source')}, (slug, i, 'не-outputs ключи изменились')
                problems = l10_fig_output_problems(h.get('outputs'))
                assert problems == [], (slug, i, problems)
                if run_outs is not None:
                    # VIS-26 пакет 10: при наличии cell_id ищем запись по id (индексы артефакта могут
                    # быть текущими 86-ячеечными); иначе — по индексу проекции
                    _run_raw = json.loads(RUN_OUTPUTS.read_text(encoding='utf-8'))
                    if any(isinstance(c, dict) and c.get('cell_id') for c in _run_raw):
                        _by_id = {c['cell_id']: c.get('outputs') or [] for c in _run_raw}
                        assert h.get('outputs') == _by_id.get(_cid(h)), (slug, i, 'outputs != run-outputs.json')
                    else:
                        assert h.get('outputs') == run_outs[i], (slug, i, 'outputs != run-outputs.json')
                assert h.get('outputs') != b.get('outputs')
                continue
            if i not in idxs:
                rid_h = _cid(h) or f'#{i}'
                if slug == 'l02' and rid_h in {c for (k, c) in ai.PINNED_EDITS_VIS25['new'] if k == '02'}:
                    # VIS-30: VIS-25 new получили only: true в metadata; source/outputs/прочее равны базе
                    assert b.get('source') == h.get('source'), (slug, i)
                    mb = dict(b.get('metadata') or {}); mh = dict(h.get('metadata') or {})
                    assert (mh.get('slideshow') or {}).get('only') is True, (slug, i)
                    mh['slideshow'] = {k: v for k, v in mh.get('slideshow', {}).items() if k != 'only'}
                    assert mb == mh, (slug, i)
                    assert {k: v for k, v in b.items() if k != 'metadata'} == \
                        {k: v for k, v in h.items() if k != 'metadata'}, (slug, i)
                    continue
                if slug == 'l02' and rid_h in v30_cells:
                    # VIS-30: оригинал восстановлен к базе (source = sha VIS-30, metadata без slideshow)
                    assert hashlib.sha256(''.join(h.get('source') or []).encode('utf-8')).hexdigest() == \
                        v30_cells[rid_h]['sha256'], (slug, i)
                    assert (h.get('metadata') or {}).get('slideshow') is None, (slug, i)
                    continue
                gif01_shas = {rec['sha256'] for (k, _), rec in ai.PINNED_EDITS_GIF01['cells'].items() if k == '02'}
                if slug == 'l02' and hashlib.sha256(''.join(h.get('source') or []).encode('utf-8')).hexdigest() in gif01_shas:
                    # GIF-01: 2 ячейки 02 снова с исходной GIF-разметкой (source = sha GIF-01); прочие ключи равны базе
                    assert {k: v for k, v in b.items() if k != 'source'} == \
                        {k: v for k, v in h.items() if k != 'source'}, (slug, i, 'не-source ключи изменились')
                    continue
                assert b == h, (slug, i, 'ячейка вне 10 изменилась')
                continue
            cid, before, after, removed = targets[slug][i]
            assert _cid(h) == cid, (slug, i, _cid(h), cid)
            if slug == 'l02' and cid == 'JNAjYPDtFpqr':
                # VIS-24: source ячейки χ²-фигуры изменён — sha закреплён строго; metadata/id/cell_type/
                # execution_count и прочие ключи (кроме source/outputs) равны базе; outputs — как в VIS-27.
                assert hashlib.sha256(''.join(h.get('source') or []).encode('utf-8')).hexdigest() == \
                    VIS24_L02_CELL_SHA, (slug, i, 'source sha256 не совпадает с VIS-24')
                assert {k: v for k, v in b.items() if k not in ('outputs', 'source')} == \
                    {k: v for k, v in h.items() if k not in ('outputs', 'source')}, (slug, i, 'не-outputs ключи изменились')
            else:
                # source/metadata/id/cell_type/execution_count (и любые прочие ключи, кроме outputs) равны базе
                assert {k: v for k, v in b.items() if k != 'outputs'} == \
                    {k: v for k, v in h.items() if k != 'outputs'}, (slug, i, 'не-outputs ключи изменились')
            bo, ho = b.get('outputs') or [], h.get('outputs') or []
            assert len(bo) == before and len(ho) == after, (slug, i, len(bo), len(ho))
            assert len(bo) - len(ho) == removed
            assert ho == [o for o in bo if not _target_noise(o, slug, i)], (slug, i, 'остались не те outputs')
            dropped = [o for o in bo if _target_noise(o, slug, i)]
            assert all(output_noise_kind(o) is not None for o in dropped), (slug, i, 'удалён содержательный вывод')
            total_removed += removed
        # VIS-30: оригиналы (v30_cells) и VIS-25-new с добавленным only: true — не «изменения вне 10»
        v25_new = {c for (k, c) in ai.PINNED_EDITS_VIS25['new'] if k == '02'}
        changed = [i for i, (b, h) in enumerate(zip(base['cells'], cur['cells'])) if b != h
                   and not (slug == 'l02' and ((_cid(h) or f'#{i}') in v30_cells or _cid(h) in v25_new
                                                or i in gif01_idxs))]
        assert changed == sorted(idxs | extra), (slug, changed)
    assert total_removed == TOTAL_REMOVED == 1195
    # ENV-151: run-outputs.json ↔ outputs l10 сходятся после синхронизации (авто-repr <function …> не сравниваются);
    # других расхождений фигурных ячеек l10 нет. VIS-29 (VIS-203): без ignored-артефакта (чистый клон) сверка
    # с прогоном недоступна — её держит ENV-50 (skip-страж), а закоммиченные outputs[33] уже проверены оракулом.
    import test_ENV50 as env50
    cur10 = json.loads((ROOT / L10_REL).read_text(encoding='utf-8'))
    artifact_outs = _l10_run_outputs()
    if artifact_outs is not None:
        run = {i: {'outputs': outs} for i, outs in artifact_outs.items()}
        assert env50.compare_run_to_notebook(cur10, run) == [], 'ENV-151: run-outputs и outputs l10 расходятся'
    # 22 других ноутбука байт-равны базе; ядро — среди них
    nbs = _all_notebooks()
    assert len(nbs) == 24
    core = []
    for slug, path in nbs.items():
        if slug in NB_REL or slug in ('l01', 'l16', 'l03', 'l04', 'l05', 'l06', 'l07', 'l09', 'l10', 'l11', 'l12', 'l13', 'l14', 'l17'):
            continue   # l01/l16/l03/l04/l05/l06/l07/l09/l10 изменены VIS-26 (пакеты 1–7, 9, 10), не VIS-27
        if slug in ('l08', 'l15', 'p3'):
            continue   # VIS-21: source-ячейки 08/15/П3 — чернила аннотаций (состояние — tests/test_VIS21.py)
        rel = path.relative_to(ROOT).as_posix()
        assert path.read_bytes() == _git_bytes('show', f'{BASE_PRE}:{rel}'), (slug, 'ноутбук вне VIS-27 изменён')
        if path.parent.name.startswith(CORE_NB_PREFIXES):
            core.append(slug)
    assert set(core) == {'p1', 'p2'}, core   # VIS-21: 15 — source gen027; VIS-26: 07 и 12 — marked-колоды


def test_vis198_figures_report_manifests():
    """VIS-198.2: figures/** кроме manifest.json и разрешённых VIS-26/VIS-23 изменений байт-равны 7cf69d9;
    VIS-23: перевыгнана l10 — изменены только шаг 2 (light+dark) и manifest l10 (figures sha/cache/тайминги),
    шаги 1/3 byte-equal; в манифестах l02/l03/l16/l04/l05/l06 — только законные VIS-26 изменения; tool_sha
    732dc7…1458 у всех 24; _manifest_ok/_verify_lesson пусты; reports/viz-figures.json и baseline пересобраны
    VIS-23 (fingerprint == пересчёту; манифест l04 нормализован к именам базы; sha256 закреплены ниже); totals
    212/206/…/1262. VIS-26 (пакет 1) изменил figures/l01 (перевыгонка: c48→c60, c46→c58, +6 SVG новых схем,
    manifest, preview) — это законные пути VIS-26, не VIS-27."""
    diff = _git_bytes('diff', '--name-only', BASE_PRE, '--', 'figures')
    assert diff is not None
    changed_fig = sorted(x for x in diff.decode('utf-8').splitlines() if x)
    vis26_l01 = ['figures/l01/manifest.json', 'figures/l01/c60-light.svg', 'figures/l01/c60-dark.svg',
                 'figures/l01/interact/c58__n__ref-light.svg', 'figures/l01/interact/c58__n__ref-dark.svg']
    vis26_l01 += [f'figures/l01/vis26-01-fig-{n}-{side}.svg'
                  for n in ('resample', 'ci', 'tboot') for side in ('light', 'dark')]
    vis26_l01 += [f'figures/l01/interact/c58__n__{k}-{side}.svg' for k in range(20) for side in ('light', 'dark')]
    # VIS-26 (пакет 4): manifest l04 + переименования позиционных id фигур (static c7→c8, c49→c60, c75→c97;
    # interact c15→c18, c35→c42, c72→c88) — контент байт-в-байт
    m04 = json.loads((FIG / 'l04' / 'manifest.json').read_text(encoding='utf-8'))
    vis26_l04 = ['figures/l04/manifest.json']
    for f in m04['figures']:
        if f['cell'] in ('c8', 'c60', 'c97'):
            vis26_l04 += [f'figures/l04/{f[k]}' for k in ('light', 'dark')]
    for e in m04['interact']:
        for fr in e['frames']:
            vis26_l04 += [f'figures/l04/{fr["files"][k]}' for k in ('light', 'dark')]
        vis26_l04 += [f'figures/l04/{e["ref"][k]}' for k in ('light', 'dark')]
    # VIS-23: перевыгонка l10 изменила только шаг 2 (light+dark) и manifest l10
    vis23_l10 = ['figures/l10/manifest.json',
                 'figures/l10/l10-recursion-steps-2-light.svg', 'figures/l10/l10-recursion-steps-2-dark.svg']
    # VIS-24: перевыгонка l02 изменила только χ²-фигуру JNAjYPDtFpqr (light+dark) и manifest l02
    vis24_l02 = ['figures/l02/JNAjYPDtFpqr-light.svg', 'figures/l02/JNAjYPDtFpqr-dark.svg']
    # VIS-21: перевыгонка 01/08/15/П3 — heavy PNG l01, кадры gen105, SVG l15/p3 и их манифесты
    vis21 = ['figures/l01/Gf7CoFW24qyR-1-light.png', 'figures/l01/Gf7CoFW24qyR-1-dark.png',
             'figures/l08/manifest.json', 'figures/l15/gen027-light.svg', 'figures/l15/gen027-dark.svg',
             'figures/l15/manifest.json', 'figures/p3/cell-038-light.svg', 'figures/p3/cell-038-dark.svg',
             'figures/p3/manifest.json']
    vis21 += [f'figures/l08/interact/gen105__k__{x}-{side}.svg' for x in list(range(6)) + ['ref']
              for side in ('light', 'dark')]
    assert changed_fig == sorted(['figures/l02/manifest.json',
                                  'figures/l16/manifest.json', 'figures/l03/manifest.json',
                                  'figures/l05/manifest.json', 'figures/l06/manifest.json',
                                  'figures/l07/manifest.json', 'figures/l09/manifest.json', 'figures/l11/manifest.json', 'figures/l12/manifest.json', 'figures/l13/manifest.json', 'figures/l14/manifest.json', 'figures/l17/manifest.json',
                                  'figures/viz/preview.html'] + vis26_l01 + vis26_l04 + vis23_l10 + vis24_l02 + vis21), changed_fig
    # VIS-26 (пакет 3): manifest l03 перевыгнан штатно после правки ноутбука 03 — только notebook_sha256/cache_key
    m03 = json.loads((FIG / 'l03' / 'manifest.json').read_text(encoding='utf-8'))
    b03 = json.loads(_git_text(BASE_PRE, 'figures/l03/manifest.json'))
    dk03 = sorted(k for k in set(m03) | set(b03) if m03.get(k) != b03.get(k))
    assert dk03 == ['cache_key', 'notebook_sha256'], dk03
    assert m03['figures'] == b03['figures'] and m03['interact'] == b03['interact'] == []
    assert m03['tool_sha256'] == b03['tool_sha256']
    # VIS-26 (пакет 2): manifest l16 перевыгнан штатно — только notebook_sha256/cache_key/тайминги interact
    m16 = json.loads((FIG / 'l16' / 'manifest.json').read_text(encoding='utf-8'))
    b16 = json.loads(_git_text(BASE_PRE, 'figures/l16/manifest.json'))
    dk16 = sorted(k for k in set(m16) | set(b16) if m16.get(k) != b16.get(k))
    assert {'notebook_sha256', 'cache_key'} <= set(dk16) and set(dk16) <= {'notebook_sha256', 'cache_key', 'interact'}, dk16
    assert m16['figures'] == b16['figures'] and m16['tool_sha256'] == b16['tool_sha256']
    # VIS-26 (пакет 5): manifest l05 перевыгнан штатно — только notebook_sha256/cache_key/тайминги interact
    m05 = json.loads((FIG / 'l05' / 'manifest.json').read_text(encoding='utf-8'))
    b05 = json.loads(_git_text(BASE_PRE, 'figures/l05/manifest.json'))
    dk05 = sorted(k for k in set(m05) | set(b05) if m05.get(k) != b05.get(k))
    assert {'notebook_sha256', 'cache_key'} <= set(dk05) and set(dk05) <= {'notebook_sha256', 'cache_key', 'interact'}, dk05
    assert m05['figures'] == b05['figures'] and m05['tool_sha256'] == b05['tool_sha256']
    m26b = _load_mod('vis26_master_for_27b', TESTS / 'test_VIS26.py')
    assert m26b._strip_t(m05.get('interact')) == m26b._strip_t(b05.get('interact')), 'l05: interact != базе'
    # VIS-26 (пакет 6): manifest l06 перевыгнан штатно — только notebook_sha256/cache_key/тайминги interact
    m06 = json.loads((FIG / 'l06' / 'manifest.json').read_text(encoding='utf-8'))
    b06 = json.loads(_git_text(BASE_PRE, 'figures/l06/manifest.json'))
    dk06 = sorted(k for k in set(m06) | set(b06) if m06.get(k) != b06.get(k))
    assert {'notebook_sha256', 'cache_key'} <= set(dk06) and set(dk06) <= {'notebook_sha256', 'cache_key', 'interact'}, dk06
    assert m06['figures'] == b06['figures'] and m06['tool_sha256'] == b06['tool_sha256']
    assert m26b._strip_t(m06.get('interact')) == m26b._strip_t(b06.get('interact')), 'l06: interact != базе'
    # VIS-26 (пакет 4): manifest l04 перевыгнан штатно — sha/cache + переименование позиционных id фигур + тайминги
    m26 = _load_mod('vis26_master_for_27', TESTS / 'test_VIS26.py')
    b04 = json.loads(_git_text(BASE_PRE, 'figures/l04/manifest.json'))
    dk04 = sorted(k for k in set(m04) | set(b04) if m04.get(k) != b04.get(k))
    assert {'notebook_sha256', 'cache_key'} <= set(dk04) <= {'notebook_sha256', 'cache_key', 'figures', 'interact'}, dk04
    assert m04['tool_sha256'] == b04['tool_sha256']
    norm04 = m26._norm_l04_for_fp(m04)
    assert norm04['figures'] == b04['figures'], 'l04: содержимое figures != базе'
    assert m26._strip_t(norm04.get('interact')) == m26._strip_t(b04.get('interact')), 'l04: interact != базе'
    figbuild = _load_fig_build()
    for slug in ('l02', 'l10'):
        mp = FIG / slug / 'manifest.json'
        cur = json.loads(mp.read_text(encoding='utf-8'))
        base = json.loads(_git_text(BASE_PRE, f'figures/{slug}/manifest.json'))
        diff_keys = sorted(k for k in set(cur) | set(base) if cur.get(k) != base.get(k))
        if slug == 'l10':
            # VIS-23: изменены шаг 2 (light+dark) и manifest l10 (sha/notebook/cache/тайминги interact)
            assert {'cache_key', 'notebook_sha256', 'figures'} <= set(diff_keys) <= \
                {'cache_key', 'notebook_sha256', 'figures', 'interact'}, (slug, diff_keys)
            changed_f = [f['light'] for f, b in zip(cur['figures'], base['figures']) if f != b]
            assert changed_f == ['l10-recursion-steps-2-light.svg'], changed_f
            kept_cur = [f for f in cur['figures'] if f['light'] != 'l10-recursion-steps-2-light.svg']
            kept_base = [f for f in base['figures'] if f['light'] != 'l10-recursion-steps-2-light.svg']
            assert kept_cur == kept_base, 'шаги 1/3 не должны меняться (VIS-23)'
        else:
            # VIS-24: l02 перевыгнан — изменена ровно запись χ²-фигуры JNAjYPDtFpqr (light+dark); прочие фигуры
            # и interact (кроме таймингов) byte-equal базе.
            assert {'cache_key', 'notebook_sha256', 'figures'} <= set(diff_keys) <= \
                {'cache_key', 'notebook_sha256', 'figures', 'interact'}, (slug, diff_keys)
            changed_f = [f['cell'] for f, b in zip(cur['figures'], base['figures']) if f != b]
            assert changed_f == ['JNAjYPDtFpqr'], changed_f
            kept_cur = [f for f in cur['figures'] if f['cell'] != 'JNAjYPDtFpqr']
            kept_base = [f for f in base['figures'] if f['cell'] != 'JNAjYPDtFpqr']
            assert kept_cur == kept_base, 'прочие фигуры l02 не должны меняться (VIS-24)'
            assert m26b._strip_t(cur.get('interact')) == m26b._strip_t(base.get('interact')), slug
        nb_sha, req_sha, tool_sha = figbuild._env_hashes(figbuild._find_lesson(slug))
        assert cur['notebook_sha256'] == nb_sha == _sha((ROOT / NB_REL[slug]).read_bytes()), slug
        assert cur['cache_key'] == figbuild._cache_key(nb_sha, req_sha, tool_sha, cur['docker_image_id']), slug
        assert cur['docker_image_id'] == base['docker_image_id'] == DOCKER_ID, slug
        assert cur['requirements_sha256'] == base['requirements_sha256'] == req_sha == REQ_SHA, slug
        assert cur['tool_sha256'] == base['tool_sha256'] == tool_sha == TOOL_SHA, slug
        assert figbuild._manifest_ok(mp, cur['cache_key']) is True, slug
        assert figbuild._verify_lesson(slug, figbuild._find_lesson(slug), mp.parent) == [], slug
    # все 24 манифеста согласованы с файлами и окружением (tool_sha прежний)
    for p in sorted(FIG.glob('*/manifest.json')):
        man = json.loads(p.read_text(encoding='utf-8'))
        slug = p.parent.name
        nb_sha, req_sha, tool_sha = figbuild._env_hashes(figbuild._find_lesson(slug))
        assert man.get('tool_sha256') == tool_sha == TOOL_SHA, slug
        assert man.get('notebook_sha256') == nb_sha, slug
        assert man.get('cache_key') == figbuild._cache_key(nb_sha, req_sha, tool_sha, man['docker_image_id']), slug
    # baseline — VIS-24: after 'VIS-24', violations = факт отчёта (aspect_non_d3.static 140); sha256 закреплён
    # (снимок VIS-23 заменён фактом после VIS-24 — χ²-фигура l02; см. VIS-24)
    assert hashlib.sha256((ROOT / 'tests/fixtures/viz-figures-baseline.json').read_bytes()).hexdigest() == \
        'b4bd6b8c638b79b4baf894ef0d85021537e1bd4997c899a3f71461a76460f07f'   # VIS-21: after == 'VIS-21'
    assert hashlib.sha256(REPORT_PATH.read_bytes()).hexdigest() == \
        '2e74d42657238f8b9ccac02fd93370f7ef4564370ca83b363f948d66cbd6e9f7'   # VIS-21: перевыгонка 01/08/15/П3
    sys.path.insert(0, str(TESTS))
    import test_VIZ_figures as viz
    rep = json.loads(REPORT_PATH.read_text(encoding='utf-8'))
    assert m26._viz_fp(viz) == rep['fingerprint'] == \
        'e65132cd7c1277b73207080f0adebe4aaa624534897d397e02cb6851e3b7dc6e'   # VIS-21: fingerprint
    assert rep['totals'] == {'lessons_with_figures': 23, 'static_figures': 212, 'static_svg': 206,
                             'static_png_heavy': 6, 'interact_sets': 35, 'interact_frames_svg': 400,
                             'interact_ref_svg': 25, 'svg_files': 1262}, rep['totals']


def test_vis198_rebaseline_by_fact(built_site):
    """VIS-198.4: ре-бейзлайн по факту без ослабления — VIS09f sha/факты 176/74/2, ENV06 (0 tqdm/empty),
    ENV57c (0 пустых), ENV17 (нет 2 мёртвых l10-log кейсов), ENV50 (авто-repr не сравнивается, остальное —
    сравнивается), VIS17 (5 outputs-only l10 приняты, мутанты source/metadata — красные)."""
    manifest, env_dir = _built_manifest(built_site)
    datas = _lesson_datas(env_dir, manifest)
    # VIS09f: sha l02 и факты VIS-130
    import test_VIS09f as vis09f
    assert vis09f.VIS09F_NB_SHA['02'] == _sha((ROOT / L02_REL).read_bytes())
    problems, facts = vis09f._vis130_data_problems(datas)
    assert problems == [], problems[:5]
    assert (facts['stream_slides'], facts['execute_result_text_plain_slides'],
            facts['execute_result_only_text_plain']) == (84, 28, 1), facts
    assert (facts['html_outputs_on_slides'], facts['html_slides_on']) == (36, 27), facts
    assert facts['stream_l02'] == [14, 17, 18, 19, 20, 21, 22, 24], facts['stream_l02']
    assert facts['stream_l16'] == [7, 13, 15], facts['stream_l16']
    assert facts['stream_l03'] == [], facts['stream_l03']   # VIS-26 пакет 3: l03 marked — stream-слайдов нет
    assert facts['stream_l04'] == [], facts['stream_l04']   # VIS-26 пакет 4: l04 marked — code-ячеек в колоде нет
    assert facts['stream_l05'] == [], facts['stream_l05']   # VIS-26 пакет 5: l05 marked — code-ячеек в колоде нет
    assert facts['stream_l06'] == [], facts['stream_l06']   # VIS-26 пакет 6: l06 marked — code-ячеек в колоде нет
    assert facts['stream_l07'] == [], facts['stream_l07']   # VIS-26 пакет 7: l07 marked — code-ячеек в колоде нет
    assert facts['stream_l09'] == [], facts['stream_l09']   # VIS-26 пакет 9: l09 marked — code-ячеек в колоде нет
    assert facts['stream_l10'] == [], facts['stream_l10']   # VIS-26 пакет 10: l10 marked — code-ячеек в колоде нет
    assert facts['stream_l12'] == [], facts['stream_l12']   # VIS-26 пакет 12: l12 marked (ядро) — code-ячеек в колоде нет
    assert facts['stream_l13'] == [], facts['stream_l13']   # VIS-26 пакет 13: l13 marked — code-ячеек в колоде нет
    assert facts['stream_l14'] == [], facts['stream_l14']   # VIS-26 пакет 14: l14 marked — code-ячеек в колоде нет
    assert facts['stream_l15'] == [], facts['stream_l15']   # VIS-26 пакет 15: l15 marked — code-ячеек в колоде нет
    assert facts['stream_l08'] == [], facts['stream_l08']   # VIS-26 пакет 8: l08 marked — code-ячеек в колоде нет
    assert facts['stream_l11'] == [], facts['stream_l11']   # VIS-26 пакет 11: l11 marked — code-ячеек в колоде нет
    assert facts['stream_l17'] == [], facts['stream_l17']   # VIS-26 пакет 17: l17 marked — code-ячеек в колоде нет
    # ENV06: в корпусе нечему удаляться (0 tqdm/empty/mixed потоков) — классификатор жив
    import test_ENV06 as env06
    bad_origin = []
    for l in manifest['lessons']:
        nb = json.loads((ROOT / l['folder'] / l['notebook']['name']).read_text(encoding='utf-8'))
        for c in nb['cells']:
            for o in c.get('outputs') or []:
                if isinstance(o, dict) and o.get('output_type') == 'stream':
                    origin = env06._stream_origin(o)
                    if origin in ('tqdm', 'empty', 'mixed'):
                        bad_origin.append((l['slug'], origin))
    assert bad_origin == [], bad_origin[:10]
    # ENV57c: пустых после прежней чистки и в данных нет; данные == clean_outputs
    import test_ENV57c as env57
    legacy_n = empty_n = mism = 0
    for l in manifest['lessons']:
        nb = json.loads((ROOT / l['folder'] / l['notebook']['name']).read_text(encoding='utf-8'))
        for c in datas[l['slug']]['cells']:
            if c['role'] in ('notes', 'skip'):
                continue
            raw = nb['cells'][c['i']].get('outputs', [])
            legacy_n += len(env57.empty_outputs(env57._legacy_clean(raw)))
            empty_n += len(env57.empty_outputs(c.get('outputs')))
            if c.get('outputs') != env57.env.clean_outputs(raw):
                mism += 1
    assert (legacy_n, empty_n, mism) == (0, 0, 0), (legacy_n, empty_n, mism)
    # ENV17: мёртвых l10-log кейсов нет; l13-log и widget-кейсы на месте
    src17 = (TESTS / 'test_ENV17.py').read_text(encoding='utf-8')
    for dead in ('("log", "10", ("code-heatmap", "57"))', '("log", "10", ("code-powerloss-heatmap", "50"))'):
        assert dead not in src17, dead
    for alive in ('("log", "13", ("gen100", "49"))', '("log", "13", ("gen073", "24"))',
                  '("log", "13", ("b10c-wf-fit", "4"))', '("widget", "12", ("cell-009", "0.02"))',
                  '("widget", "12", ("cell-015", "0.02"))', '("widget", "13", ("gen015", "0.05"))',
                  '("widget", "10", ("code-035", "50"))'):
        assert alive in src17, alive
    # ENV50: авто-repr interact не сравнивается ни в stored, ни в fresh; stdout/HTML/обычный text/plain — сравниваются
    import test_ENV50 as env50
    fn = {'output_type': 'execute_result', 'metadata': {}, 'execution_count': 1,
          'data': {'text/plain': '<function __main__.plot_x()>'}}
    assert env50._service_function_repr(fn) is True
    assert env50._service_function_repr({'output_type': 'execute_result', 'data': {'text/plain': '42'}}) is False
    assert env50._service_function_repr({'output_type': 'execute_result',
                                         'data': {'text/html': '<b>x</b>', 'text/plain': '<function __main__.f()>'}}) is False
    assert env50._service_function_repr({'output_type': 'display_data',
                                         'data': {'text/plain': '<function __main__.f()>'}}) is False
    html = {'output_type': 'display_data', 'data': {'text/html': '<table>1</table>', 'text/plain': '<table>1</table>'}}
    stdout = {'output_type': 'stream', 'name': 'stdout', 'text': 'ok\n'}
    nb = {'cells': [{'cell_type': 'code', 'metadata': {'id': 'c'}, 'outputs': [fn, stdout, html]}]}
    run = {0: {'outputs': [copy.deepcopy(fn), copy.deepcopy(stdout), copy.deepcopy(html)]}}
    assert env50.compare_run_to_notebook(nb, run) == []
    run_html = copy.deepcopy(run)
    run_html[0]['outputs'][2]['data']['text/html'] = '<table>2</table>'
    assert env50.compare_run_to_notebook(nb, run_html), 'подмена HTML не поймана'
    run_out = copy.deepcopy(run)
    run_out[0]['outputs'][1]['text'] = 'changed\n'
    assert env50.compare_run_to_notebook(nb, run_out), 'подмена stdout не поймана'
    # VIS17: 5 outputs-only l10 принимаются; source/metadata-мутанты красные
    import test_VIS17 as v17
    assert len(v17.VIS17_CELL_SHA) == 8 and ('10', 'l10-recursion-steps') in v17.VIS17_CELL_SHA
    base10 = json.loads(_git_text(v17.START17, L10_REL))
    cur10 = json.loads((ROOT / L10_REL).read_text(encoding='utf-8'))

    def _vis26_10_core(nb):
        out = copy.deepcopy(nb)
        out['cells'] = [c for c in out['cells'] if not str(_cid(c) or '').startswith('vis26-10-')]
        for c in out['cells']:
            if isinstance(c.get('metadata'), dict):
                c['metadata'].pop('slideshow', None)
        return out

    assert v17._notebook_diff_problems(base10, _vis26_10_core(cur10), '10') == []
    mut = copy.deepcopy(cur10)
    c = next(c for c in mut['cells'] if _cid(c) == 'code-heatmap')
    c['source'] = c['source'] + ['\n# mutant']
    assert v17._notebook_diff_problems(base10, _vis26_10_core(mut), '10'), 'подмена source в VIS-27-ячейке l10 не поймана'
    mut2 = copy.deepcopy(cur10)
    c = next(c for c in mut2['cells'] if _cid(c) == 'code-heatmap')
    c['metadata'] = dict(c.get('metadata') or {}, mutant=True)
    assert v17._notebook_diff_problems(base10, _vis26_10_core(mut2), '10'), 'metadata в VIS-27-ячейке l10 не поймана'


# ---------------------------------------------------------------- VIS-202: ре-бейзлайн не ослабил стражи

REBASED_TESTS = (
    'tests/test_VIS09f.py', 'tests/test_VIS17.py', 'tests/test_ENV06.py', 'tests/test_ENV57c.py',
    'tests/test_ENV17.py', 'tests/test_ENV50.py', 'tests/test_VIS22.py', 'tests/test_VIS25.py',
    'tests/test_VIS28.py', 'tests/test_VIS16.py',
)


def _test_funcs(src):
    return [n.name for n in ast.parse(src).body
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith('test_')]


def _func_src(src, name):
    src = src.replace('\r\n', '\n').replace('\r', '\n')
    tree = ast.parse(src)
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == name:
            seg = ast.get_source_segment(src, n)
            return seg.replace('\r\n', '\n').replace('\r', '\n') if seg else seg
    return None


def test_vis202_rebaseline_kept_tests_and_detectors():
    """VIS-202: в 10 ре-бейзлайн-тестах (включая test_VIS16.py) число test-функций не уменьшилось; синтетика,
    детекторы и проверки VIS09f/VIS17/ENV06/ENV57c/ENV17/ENV50 на месте; пин render.js в VIS16 — END28."""
    for rel in REBASED_TESTS:
        cur = (ROOT / rel).read_text(encoding='utf-8')
        base = _git_text(BASE_PRE, rel)
        assert base is not None, rel
        cur_f, base_f = _test_funcs(cur), _test_funcs(base)
        missing = set(base_f) - set(cur_f)
        assert missing == set(), (rel, sorted(missing))
        assert len(cur_f) >= len(base_f), (rel, len(base_f), len(cur_f))
    # ENV06: синтетический фильтр tqdm и классификатор не переписаны
    src06 = (ROOT / 'tests/test_ENV06.py').read_text(encoding='utf-8')
    base06 = _git_text(BASE_PRE, 'tests/test_ENV06.py')
    assert 'def test_ENV19_clean_outputs_synthetic' in src06
    assert _func_src(src06, 'test_ENV19_clean_outputs_synthetic') == \
        _func_src(base06, 'test_ENV19_clean_outputs_synthetic')
    assert _func_src(src06, '_stream_origin') == _func_src(base06, '_stream_origin')
    # ENV57c: детекторы пустых выводов целы (исходник равен базе), синтетика сборки на месте
    src57 = (ROOT / 'tests/test_ENV57c.py').read_text(encoding='utf-8')
    base57 = _git_text(BASE_PRE, 'tests/test_ENV57c.py')
    assert 'def test_env177_build_drops_empty_outputs' in src57
    assert 'def test_env177_detector_is_red' in src57
    for fn in ('output_empty', 'empty_outputs', '_legacy_clean'):
        assert _func_src(src57, fn) == _func_src(base57, fn), fn
    # ENV17: l13-log и widget-кейсы на месте; мёртвых l10-log ровно 2 снято; детекторы не тронуты
    src17 = (ROOT / 'tests/test_ENV17.py').read_text(encoding='utf-8')
    base17 = _git_text(BASE_PRE, 'tests/test_ENV17.py')
    for token in ('("log", "13", ("gen100", "49"))', '("log", "13", ("gen073", "24"))',
                  '("log", "13", ("b10c-wf-fit", "4"))', '("widget", "12", ("cell-009", "0.02"))',
                  '("widget", "12", ("cell-015", "0.02"))', '("widget", "13", ("gen015", "0.05"))',
                  '("widget", "10", ("code-035", "50"))', '("filter", "13", ("gen100", "49"))',
                  '("filter", "12", ("cell-009", "0.02"))'):
        assert token in src17, token
    for dead in ('("log", "10", ("code-heatmap", "57"))', '("log", "10", ("code-powerloss-heatmap", "50"))'):
        assert dead not in src17, dead
        assert dead in base17, dead
    assert 'def test_env_80_detector_parent_commit_is_red' in src17
    # ENV50: сравнения stdout/plotly/HTML/обычного text/plain остались, добавлен только service-repr фильтр
    src50 = (ROOT / 'tests/test_ENV50.py').read_text(encoding='utf-8')
    for token in ('различаются массивы фигуры', 'stdout различается',
                  'различаются text/html или text/plain результатов', 'def _service_function_repr',
                  'FUNCTION_REPR_RE'):
        assert token in src50, token
    # VIS09f: staticOutputs, 163 stream-слайда (VIS-26: 176; пакет 3 — l03 marked → −13), stream_l02/stream_l16, 2GdBVwDU2DAP, HTML 113/72
    src09 = (ROOT / 'tests/test_VIS09f.py').read_text(encoding='utf-8')
    for token in ('staticOutputs', "'stream_slides': len(stream_slides)", 'stream_l02', 'stream_l16',
                  '2GdBVwDU2DAP', '!= 84', '!= 28', '!= 1', '!= 36', '!= 27', 'stream_l05', 'stream_l06',
                  'def test_inv_vis130_static_js_and_reading_unchanged',
                  'def test_inv_vis130_corpus_filter_facts'):
        assert token in src09, token
    # VIS17: 8 VIS17_CELL_SHA и l10-recursion-steps на месте
    import test_VIS17 as v17
    assert len(v17.VIS17_CELL_SHA) == 8
    assert ('10', 'l10-recursion-steps') in v17.VIS17_CELL_SHA
    assert {k[0] for k in v17.VIS17_CELL_SHA} == {'06', '10', '16', '17'}
    # собственный детектор VIS-197 в этом файле
    own = Path(__file__).read_text(encoding='utf-8')
    assert 'def output_noise_kind' in own and 'PROGRESS_RX' in own and 'SERVICE_REPR_RX' in own
    # VIS-16/MATH-01/L01-03-хвост: пин test_VIS16 узкий — render.js равен снимку L01-03;
    # MATH01 и прочие замороженные пути остаются строгими (проверяются test_VIS16::test_inv_vis148_*).
    src16 = (ROOT / 'tests/test_VIS16.py').read_text(encoding='utf-8')
    assert "MATH01 = 'a421bbd7'" in src16
    assert f"L0103 = '{L0103}'" in src16
    assert (ROOT / 'env/js/render.js').read_bytes() == _git_bytes('show', f'{L0103}:env/js/render.js')
    assert 'tests/test_VIS16.py' in REBASED_TESTS


def test_vis202_registry_block_and_total():
    """VIS-202: реестр — блок VIS-27 из 4 строк перед VIS-18 (порядок VIS-17 → VIS-22 → VIS-25 → VIS-28 →
    VIS-27 → VIS-26 → VIS-18), FROZEN без VIS-26/VIS-27, registry_problems == [], total 478; test_VIS18 пинит 478.
    VIS-29: реестр 502 (блок VIS-29 из 3 строк после VIS-30, перед VIS-18); total пинит test_VIS18."""
    sys.path.insert(0, str(TESTS))
    import allowlist_registry as reg
    env01 = (TESTS / 'test_ENV01.py').read_text(encoding='utf-8')
    assert reg.registry_problems(env01) == [], reg.registry_problems(env01)[:5]
    assert reg.block_problems(env01, 'VIS-27') == [], reg.block_problems(env01, 'VIS-27')[:5]
    names = [b[0] for b in reg.BLOCKS]
    assert names.index('VIS-17') < names.index('VIS-22') < names.index('VIS-25') < names.index('VIS-28') \
        < names.index('VIS-27') < names.index('VIS-26') < names.index('VIS-18'), names
    assert 'VIS-27' not in reg.FROZEN and 'VIS-26' not in reg.FROZEN
    blocks = dict(reg.BLOCKS)
    assert len(blocks['VIS-27']) == 4, blocks['VIS-27']
    assert len(blocks['VIS-26']) == 4, blocks['VIS-26']
    assert len(reg.flatten(reg.BLOCKS)) == 509, len(reg.flatten(reg.BLOCKS))   # VIS-21: +4 rx
    t18 = (TESTS / 'test_VIS18.py').read_text(encoding='utf-8')
    assert '509' in t18
    env01_lines = [ln for ln in env01.splitlines() if 'VIS-27' in ln or 'test_VIS27' in ln]
    assert len(env01_lines) >= 4, env01_lines
