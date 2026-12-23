"""VIS-11 — ADR: D3.1 «Колода презентации» (ADR 0034, ревизия 4) и D8 «Типографика слайда» (ADR 0047, ревизия 9);
ре-бейзлайн пинов «ревизия 8» → «ревизия 9» (VIS-22/25/73) без ослабления.

Постановка — specs/VIS-11.md (Т.1–Т.6, инварианты VIS-84…VIS-87). Правки текстовые: кода, токенов и фигур задача
не меняет. Тест — страж «ADR ↔ код/токены»: числа D8 читаются из design/tokens.json и сверяются с текстом ADR;
D3.1 сверяется с env/build.py; пины тестов-стражей — с исходниками tests/test_VIS01.py, test_VIS09a.py,
test_VIS09b.py. Импорт site/build_site.py не используется; литерала числа слайдов в коде нет (ENV-181).

Инварианты:
  VIS-84 (структурный+контентный)  ADR 0034: D3.1 на месте (сразу после D3, перед D4; D1–D8 не перенумерованы);
                                    шапка «черновик … ревизия 4»; в «Контексте» пометка «что меняется относительно
                                    ревизии 3»; D3.1 упоминает split auto|marked, draft, deck_slides, _strip_slideshow,
                                    513, 500, «02/16 marked», «22 auto», «Вести» + ADR 0047 D6; env/build.py содержит
                                    _strip_slideshow, deck_slides, draft: mode == 'auto', SLIDE_FIG_VB = 900.
  VIS-85 (структурный+контентный)  ADR 0047: D8 после D7 (до «Альтернатив»); шапка «принято … утверждён … ревизия 9»;
                                    в «Истории ревизий» строка 9 (2026-12-19) с D8 и VIS-09b/09c/11; термины VIS-22
                                    (Inter, JetBrains Mono, OFL) сохранены; строка VIS-22 — «ревизия 9, D1–D8».
  VIS-86 (структурный+контентный)  D8 согласован с design/tokens.json: N = slide.font.min, canvas, pad, шрифты,
                                    hero, layout читаются из токенов и названы в D8; --slide-* в app.css — реальные
                                    объявления (не комментарии) со значениями токенов, все до `:root,`; deck.js
                                    содержит k = min(vw/w, vh/h), transform: scale(k); D8 — «код … не показывается»,
                                    «печать/PDF — нет»; детекторы мутантов.
  VIS-87 (структурный)              пины не ослаблены: test_VIS01.py — «ревизия 9», D1–D8, range(1, 9) (VIS-22);
                                    test_VIS09a.py VIS-25 и test_VIS09b.py VIS-73 — «ревизия 9»; функции VIS-1/2/3
                                    и прочие на месте; дифф test_VIS01.py от коммита спеки — только замены
                                    «ревизия 8»→«ревизия 9», D1–D7→D1–D8, range(1, 8)→range(1, 9).
"""
import ast
import json
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
ADR47 = ROOT / 'docs' / 'decisions' / '0047-visual-language.md'
ADR34 = ROOT / 'docs' / 'decisions' / '0034-lecture-environment.md'
TOKENS_PATH = ROOT / 'design' / 'tokens.json'
BUILD = ROOT / 'env' / 'build.py'
CSS = ROOT / 'env' / 'css' / 'app.css'
DECK_JS = ROOT / 'env' / 'js' / 'deck.js'
VIS01 = ROOT / 'tests' / 'test_VIS01.py'
VIS09A = ROOT / 'tests' / 'test_VIS09a.py'
VIS09B = ROOT / 'tests' / 'test_VIS09b.py'

# База ре-бейзлайна: коммит спеки VIS-11 (до правок кодера); show недоступен — git-часть пропускается.
SPEC_BASE = 'c3d9f03'

VIS22_FN = 'test_inv_4_vis22_adr_is_accepted_with_decisions'

# Все тестовые функции tests/test_VIS01.py на базе VIS-11: «VIS-1/2/3 и прочие функции на месте».
VIS01_FNS = (
    'test_inv_1_vis1_generated_parts_equal_generator_output',
    'test_inv_1_vis1_check_subprocess_rc0',
    'test_inv_1_vis1_rerun_is_idempotent_in_copy',
    'test_inv_1_vis1_detector_changed_light_bg_fails_check',
    'test_inv_1_vis1_detector_drift_in_each_file_fails_check',
    'test_inv_2_vis2_files_with_literals_are_empty_after_restyle_to_palette',
    'test_inv_2_vis2_detector_reports_file_line_literal',
    'test_inv_2_vis2_detector_new_file_in_corpus_copy_is_caught',
    'test_inv_3_vis3_fixture_equals_base_parse',
    'test_inv_3_vis3_app_css_palette_unchanged',
    'test_inv_3_vis3_detector_mutated_font_and_color_pairs_are_caught',
    'test_inv_3_vis3_tokens_equal_fixture',
    'test_inv_3_vis3_transfer_is_byte_exact_vs_base',
    'test_inv_3_vis3_light_mplstyle_is_seaborn_whitegrid',
    'test_inv_3_vis3_palette_data_in_notebooks',
    'test_inv_4_vis22_adr_is_accepted_with_decisions',
    'test_inv_4_vis22_numbers_with_units_have_source',
    'test_inv_5_vis23a_manifests_fresh_hashes',
    'test_inv_5_vis23a_detector_changed_tool_byte_changes_hash',
    'test_inv_5_vis23b_palette_in_tool_files',
    'test_inv_5_vis23b_detector_missing_palette_is_violation',
    'test_inv_5_vis23c_fix_dark_svg_constants_equal_tokens',
    'test_inv_5_vis23g_diff_touches_no_figure_pipeline_files',
    'test_inv_5_vis23g_detector_path_after_end_ignored_mutant_in_range_caught',
    'test_inv_5_vis23d_report_status_is_deferred_to_vis02b',
    'test_inv_6_vis24_diff_within_allowed_paths',
    'test_inv_6_vis24_detector_path_after_end_ignored_mutant_in_range_caught',
    'test_inv_6_vis24_detector_path_outside_list_is_violation',
)
VIS01_KEEP = (
    'test_inv_1_vis1_generated_parts_equal_generator_output',
    'test_inv_2_vis2_files_with_literals_are_empty_after_restyle_to_palette',
    'test_inv_3_vis3_app_css_palette_unchanged',
    'test_inv_3_vis3_tokens_equal_fixture',
    'test_inv_4_vis22_adr_is_accepted_with_decisions',
)

# VIS-87: разрешённые замены ре-бейзлайна (не ослабление — только номера ревизии и D8).
# VIS-09f: цепочка 8 → 9 → 10 (ADR 0047 ревизия 10, D8: hero/stream/KaTeX).
REBASE_REPLACEMENTS = (
    ('ревизия 8', 'ревизия 9'),
    ('ревизия 9', 'ревизия 10'),
    ('ревизия 10', 'ревизия 11'),
    ('ревизия 11', 'ревизия 12'),
    ('ревизия 12', 'ревизия 13'),
    ('ревизия 13', 'ревизия 14'),
    ('ревизия 14', 'ревизия 15'),
    # VIS-18: пин ревизии ADR 0047 в VIS-22 читается из _facts.adr_revision(47), а не литералом (VIS-17/22: 14/15)
    ("'ревизия 14' in head.lower()", "f'ревизия {__import__(\"_facts\").adr_revision(47)}' in head.lower()"),
    ("'ревизия 15' in head.lower()", "f'ревизия {__import__(\"_facts\").adr_revision(47)}' in head.lower()"),
    ('2026-12-18, ревизия 14)', '2026-12-18, ревизия ADR: _facts.adr_revision(47))'),
    ('2026-12-18, ревизия 15)', '2026-12-18, ревизия ADR: _facts.adr_revision(47))'),
    ('D1–D7', 'D1–D8'),
    ('range(1, 8)', 'range(1, 9)'),
)


# ---------------------------------------------------------------- помощники

def _heading_level(line):
    m = re.match(r'^(#{1,6})\s', line)
    return len(m.group(1)) if m else 0


def _section(text, heading_rx, level=2):
    """Раздел markdown: от строки heading_rx (уровень <= level) до следующего заголовка уровня <= level."""
    lines = text.splitlines()
    start = None
    for i, line in enumerate(lines):
        lvl = _heading_level(line)
        if lvl and lvl <= level and re.match(heading_rx, line):
            start = i
            break
    if start is None:
        return None
    end = len(lines)
    for j in range(start + 1, len(lines)):
        lvl = _heading_level(lines[j])
        if lvl and lvl <= level:
            end = j
            break
    return '\n'.join(lines[start:end])


def _head(text, n=5):
    return '\n'.join(text.splitlines()[:n])


def _decision_ids(text):
    """Идентификаторы разделов «### D...» в порядке файла."""
    return [m.group(1) for m in re.finditer(r'^#{1,6}\s+(D\d+(?:\.\d+)?)\b', text, re.M)]


def _tokens():
    return json.loads(TOKENS_PATH.read_text(encoding='utf-8'))


def _slide_pairs(tokens):
    """[(путь токена, значение)] для всех листьев tokens['slide'] в порядке обхода."""
    slide = tokens.get('slide')
    out = []
    if not isinstance(slide, dict):
        return out
    for section, node in slide.items():
        if isinstance(node, dict):
            for key, value in node.items():
                out.append((f'{section}.{key}', value))
    return out


_CSS_PX_SECTIONS = ('canvas', 'font', 'footer')


def _css_slide_decls(css):
    """Реальные объявления `--slide-*` в app.css (комментарии вырезаны) и текст без комментариев:
    (clean_css, [(позиция, имя, значение), …]). Комментарий, где упомянуто имя переменной, объявлением не считается."""
    clean = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    decls = [(m.start(), m.group(1), m.group(2).strip())
             for m in re.finditer(r'(?m)^[ \t]*(--slide-[a-z0-9-]+)\s*:\s*([^;]*);', clean)]
    return clean, decls


def _function_source(src, name):
    tree = ast.parse(src)
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return '\n'.join(src.splitlines()[node.lineno - 1:node.end_lineno])
    return None


def _git(*args):
    try:
        r = subprocess.run(['git', '-c', 'core.quotepath=off', *args], cwd=ROOT,
                           capture_output=True, stdin=subprocess.DEVNULL)
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


def _show(rel, rev=SPEC_BASE):
    out = _git('show', f'{rev}:{rel}')
    return out.decode('utf-8') if out is not None else None


# ---------------------------------------------------------------- VIS-84: ADR 0034, D3.1

def vis84_problems(adr34, build_src):
    """VIS-84 (VIS-19/22/25/26): ADR 0034 — D3.1 «Колода презентации» на месте (после D3, до D4; D1–D8 не перенумерованы),
    шапка «черновик … ревизия 16» (= _facts.adr_revision(34)), пометка «что меняется относительно ревизии 3», состав
    D3.1 (VIS-26, пакет 6: 02/16/03/04/05/06 marked, 06 — 27 слайдов 2/25/0/0, 111 ячеек, 43 метки, 25 новых md;
    layouts 161/297/32/19, hero в корпусе 19 (без изм.), колода 509, чтение 512, 11 секций, слот 1824/body_h 860,8,
    футер = строка навигации; старые факты — хронология ниже) и согласие с env/build.py."""
    import _facts
    rev34 = _facts.adr_revision(34)
    problems = []
    head = _head(adr34).lower()
    if 'черновик' not in head or 'утверждение' not in head:
        problems.append('шапка ADR 0034 не «черновик на утверждение заказчиком»')
    if f'ревизия {rev34}' not in head:
        problems.append(f'шапка ADR 0034 не «ревизия {rev34}» (ADR: _facts.adr_revision(34))')
    ids = _decision_ids(adr34)
    for n in range(1, 9):
        if ids.count(f'D{n}') != 1:
            problems.append(f'раздел D{n} отсутствует/перенумерован: {ids}')
    if 'D3.1' not in ids:
        problems.append('в ADR 0034 нет раздела D3.1')
    else:
        i = ids.index('D3.1')
        if i == 0 or ids[i - 1] != 'D3':
            problems.append('D3.1 не сразу после D3')
        if i + 1 >= len(ids) or ids[i + 1] != 'D4':
            problems.append('D3.1 не перед D4 (подраздел D3)')
    ctx = _section(adr34, r'^##\s+Контекст\s*$', 2) or ''
    if not re.search(r'Что меняется относительно ревизии 3', ctx):
        problems.append('в «Контексте» нет пометки «Что меняется относительно ревизии 3»')
    if not re.search(r'D3\.1[^\n]*Колода презентации', ctx):
        problems.append('пометка «что меняется» не называет D3.1 «Колода презентации»')
    d31 = _section(adr34, r'^###\s+D3\.1\b', level=3)
    if d31 is None:
        return problems + ['нет текста D3.1']
    if not re.search(r"'auto'\s*\|\s*'marked'|auto\s*\|\s*marked", d31):
        problems.append('D3.1 не называет split auto|marked')
    for term in ('draft', 'deck_slides', '_strip_slideshow', 'schema_version', 'layout_error'):
        if term not in d31:
            problems.append(f'в D3.1 нет «{term}»')
    for num in ('512', '509', '514'):
        if num not in d31:
            problems.append(f'в D3.1 нет числа корпуса «{num}»')
    # текущие факты — блок «Факты корпуса» до первой пометки «Исторический факт …» (исторические абзацы не в счёте)
    cur_facts = d31.split('Исторический факт', 1)[0]
    if '500' in cur_facts or '22/17' in cur_facts or '44/23' in cur_facts or '259/4' in cur_facts:
        problems.append('в текущих фактах D3.1 остались устаревшие числа VIS-19')
    if '851,6' in cur_facts or '194/38/266/4' in cur_facts or 'hero в корпусе 4' in cur_facts:
        problems.append('в текущих фактах D3.1 остались устаревшие числа VIS-20')
    if ('194/38/266/10' in cur_facts or 'hero в корпусе 10' in cur_facts
            or '`deck_slides` — 508' in cur_facts):
        problems.append('в текущих фактах D3.1 остались устаревшие числа VIS-25')
    if ('`deck_slides` — 504' in cur_facts or '181/36/274/13' in cur_facts or '149/85' in cur_facts
            or '28/16' in cur_facts):
        problems.append('в текущих фактах D3.1 остались устаревшие числа VIS-26 (пакет 1)')
    if ('`deck_slides` — 506' in cur_facts or '181/36/276/13' in cur_facts or 'hero в корпусе 13' in cur_facts):
        problems.append('в текущих фактах D3.1 остались устаревшие числа VIS-26 (пакет 2)')
    if ('`deck_slides` — 521' in cur_facts or '185/36/282/18' in cur_facts or 'прочие 20 auto' in cur_facts):
        problems.append('в текущих фактах D3.1 остались устаревшие числа VIS-26 (пакет 3)')
    if ('`deck_slides` — 515' in cur_facts or '176/286/35/18' in cur_facts or 'hero в корпусе 18' in cur_facts):
        problems.append('в текущих фактах D3.1 остались устаревшие числа VIS-26 (пакет 4)')
    if ('`deck_slides` — 514' in cur_facts or '173/289/33/19' in cur_facts or 'VIS-26, пакет 5' in cur_facts):
        problems.append('в текущих фактах D3.1 остались устаревшие числа VIS-26 (пакет 5)')
    if ('`deck_slides` — 509' in cur_facts or '161/297/32/19' in cur_facts or 'VIS-26, пакет 6' in cur_facts):
        problems.append('в текущих фактах D3.1 остались устаревшие числа VIS-26 (пакет 6)')
    if ('`deck_slides` — 508' in cur_facts or '151/308/30/19' in cur_facts or 'VIS-26, пакет 7' in cur_facts):
        problems.append('в текущих фактах D3.1 остались устаревшие числа VIS-26 (пакет 7)')
    if ('`deck_slides` — 502' in cur_facts or '149/306/28/19' in cur_facts or 'VIS-26, пакет 9' in cur_facts):
        problems.append('в текущих фактах D3.1 остались устаревшие числа VIS-26 (пакет 9)')
    if ('`deck_slides` — 493' in cur_facts or '142/306/26/19' in cur_facts or 'VIS-26, пакет 10' in cur_facts):
        problems.append('в текущих фактах D3.1 остались устаревшие числа VIS-26 (пакет 10)')
    if ('`deck_slides` — 492' in cur_facts or '135/321/17/19' in cur_facts or 'VIS-26, пакет 13' in cur_facts):
        problems.append('в текущих фактах D3.1 остались устаревшие числа VIS-26 (пакет 13)')
    if ('`deck_slides` — 496' in cur_facts or '132/329/16/19' in cur_facts or 'VIS-26, пакет 14' in cur_facts):
        problems.append('в текущих фактах D3.1 остались устаревшие числа VIS-26 (пакет 14)')
    if ('`deck_slides` — 491' in cur_facts or '122/342/8/19' in cur_facts or 'VIS-26, пакет 08' in cur_facts):
        problems.append('в текущих фактах D3.1 остались устаревшие числа VIS-26 (пакет 08)')
    for phrase in ('VIS-26, пакет 11', '02/16/03/04/05/06/07/08/09/10/11/12/13/14/15', '01 marked (26', '03 marked (40',
                   '04 marked (23', '05 marked (26', '06 marked (27', '07 marked (21 слайд: 2 title + 19 text + 0 hero)',
                   '08 marked (32 слайда: 2 title + 30 text + 0 hero)',
                   '09 marked (11 слайдов: 2 title + 9 text + 0 hero)',
                   '10 marked (16 слайдов: 2 title + 14 text + 0 hero)',
                   '11 marked (16 слайдов: 1 title + 15 text + 0 hero)',
                   '12 marked (14 слайдов: 5 title + 9 text + 0 hero)',
                   '13 marked (19 слайдов: 2 title + 17 text + 0 hero)',
                   '14 marked (19 слайдов: 1 title + 18 text + 0 hero)',
                   '15 marked (19 слайдов: 2 title + 17 text + 0 hero)', '86 ячеек', '25 меток',
                   '14 новых md', '81 ячейка', '17 меток', '9 новых md', '97 ячеек', '27 меток', '17 новых md',
                   '57 ячеек', '29 меток', '18 новых md', '164 ячеек', '39 меток', '30 новых md', '52 ячейки',
                   '20 меток', '15 новых md',
                   '119/355/6/19', 'hero в корпусе 19',
                   '499', '512', '1824', '860,8', '119', '52', '87', '38', '96', '46', '107 ячеек', '35 меток',
                   '103 ячейки', '40 меток', 'PINNED_EDITS_VIS26', 'section', '5 секций', '9 секций', '180 меток',
                   '271 новых ячеек', '73 ячейки', '25 меток', '17 новых md', 'CORE_KEY'):
        if phrase not in cur_facts:
            problems.append(f'в D3.1 нет «{phrase}»')
    if 'футер = строка навигации' not in d31.lower():
        problems.append('D3.1 не называет футер = строка навигации (VIS-22)')
    if not re.search(r'l08\[18\][^\n]*text', d31):
        problems.append('в D3.1 нет факта l08[18] → text')
    if 'Вести' not in d31:
        problems.append('в D3.1 не сказано про «Вести»')
    if not re.search(r'ADR\s*0047\b[^\n]*\bD6\b', d31):
        problems.append('D3.1 не ссылается на ADR 0047 D6')
    # согласованность с env/build.py
    for needle in ('_strip_slideshow', 'deck_slides'):
        if needle not in build_src:
            problems.append(f'в env/build.py нет «{needle}»')
    if not re.search(r"'draft'\s*:\s*mode\s*==\s*'auto'", build_src):
        problems.append("в env/build.py нет draft: mode == 'auto'")
    if not re.search(r'SLIDE_FIG_VB\s*=\s*900(?:\.0)?\b', build_src):
        problems.append('в env/build.py нет SLIDE_FIG_VB = 900')
    if '_deck_layout' not in build_src or '_deck_marked_slides' not in build_src:
        problems.append('в env/build.py нет _deck_layout/_deck_marked_slides')
    if 'data_split' not in build_src or "return 'marked'" not in build_src:
        problems.append('в env/build.py нет data_split → marked')
    if '_deck_section' not in build_src:
        problems.append('в env/build.py нет _deck_section')
    if not re.search(r'SLIDE_HERO_BODY_H\s*=\s*860\.8\b', build_src):
        problems.append('в env/build.py нет SLIDE_HERO_BODY_H = 860.8')
    return problems


# ---------------------------------------------------------------- VIS-85: ADR 0047, D8

def vis85_problems(adr47):
    """VIS-85 (VIS-19) + VIS-18: ADR 0047 — D8 после D7 (до «Альтернатив»), шапка «принято … утверждён … ревизия»
    = _facts.adr_revision(47), в «Истории ревизий» строки 9 (2026-12-19, D8, VIS-09b/09c/11), 10 (2026-12-20, D8,
    VIS-09f), 11 (2026-12-20, D3, VIS-16), 12 (2026-12-21, D8, VIS-19) и 13 (2026-12-21, D8, VIS-20), термины
    VIS-22 сохранены, строка VIS-22 — «принято (ревизия {rev47}), D1–D8»; VIS-17: строка 14 (D3/D4, VIS-17)
    обязательна."""
    import _facts
    rev47 = _facts.adr_revision(47)
    problems = []
    head = _head(adr47).lower()
    if 'принято' not in head or not re.search(r'утвержд', head) or f'ревизия {rev47}' not in head:
        problems.append(f'шапка ADR 0047 не «принято … утверждён … ревизия {rev47}» (ADR: _facts.adr_revision(47))')
    ids = _decision_ids(adr47)
    for n in range(1, 9):
        if ids.count(f'D{n}') != 1:
            problems.append(f'раздел D{n} отсутствует/перенумерован: {ids}')
    if 'D8' not in ids:
        problems.append('в ADR 0047 нет раздела D8')
    else:
        m_d7 = re.search(r'^###\s+D7\b', adr47, re.M)
        m_d8 = re.search(r'^###\s+D8\b', adr47, re.M)
        m_alt = re.search(r'^##\s+Альтернативы\s*$', adr47, re.M)
        if not (m_d7 and m_alt):
            problems.append('нет D7/«Альтернатив» для проверки места D8')
        elif not (m_d7.start() < m_d8.start() < m_alt.start()):
            problems.append('D8 не после D7 и не перед «Альтернативами»')
    hist = _section(adr47, r'^##\s+История ревизий\s*$', 2) or ''
    if not re.search(r'^\|\s*15\s*\|\s*2026-12-21\s*\|[^\n]*D8[^\n]*\|[^\n]*VIS-22', hist, re.M):
        problems.append('в «Истории ревизий» ADR 0047 нет строки 15 (2026-12-21) с D8 и VIS-22')
    if not re.search(r'^\|\s*16\s*\|\s*2026-12-22\s*\|[^\n]*D8[^\n]*\|[^\n]*VIS-25', hist, re.M):
        problems.append('в «Истории ревизий» ADR 0047 нет строки 16 (2026-12-22) с D8 и VIS-25')
    if not re.search(r'^\|\s*18\s*\|\s*2026-12-22\s*\|[^\n]*D8[^\n]*\|[^\n]*VIS-26', hist, re.M):
        problems.append('в «Истории ревизий» ADR 0047 нет строки 18 (2026-12-22) с D8 и VIS-26 (пакет 2)')
    if not re.search(r'^\|\s*19\s*\|\s*2026-12-22\s*\|[^\n]*D8[^\n]*\|[^\n]*VIS-26', hist, re.M):
        problems.append('в «Истории ревизий» ADR 0047 нет строки 19 (2026-12-22) с D8 и VIS-26 (пакет 3)')
    if not re.search(r'^\|\s*20\s*\|\s*2026-12-22\s*\|[^\n]*D8[^\n]*\|[^\n]*VIS-26', hist, re.M):
        problems.append('в «Истории ревизий» ADR 0047 нет строки 20 (2026-12-22) с D8 и VIS-26 (пакет 4)')
    if not re.search(r'^\|\s*21\s*\|\s*2026-12-22\s*\|[^\n]*D8[^\n]*\|[^\n]*VIS-26', hist, re.M):
        problems.append('в «Истории ревизий» ADR 0047 нет строки 21 (2026-12-22) с D8 и VIS-26 (пакет 5)')
    if not re.search(r'^\|\s*22\s*\|\s*2026-12-22\s*\|[^\n]*D8[^\n]*\|[^\n]*VIS-26', hist, re.M):
        problems.append('в «Истории ревизий» ADR 0047 нет строки 22 (2026-12-22) с D8 и VIS-26 (пакет 6)')
    if not re.search(r'^\|\s*14\s*\|\s*2026-12-21\s*\|[^\n]*D3/D4[^\n]*\|[^\n]*VIS-17', hist, re.M):
        problems.append('в «Истории ревизий» ADR 0047 нет строки 14 (2026-12-21) с D3/D4 и VIS-17')
    if not re.search(r'^\|\s*9\s*\|\s*2026-12-19\s*\|[^\n]*D8[^\n]*\|[^\n]*(?:VIS-09b|VIS-09c|VIS-11)', hist, re.M):
        problems.append('в «Истории ревизий» ADR 0047 нет строки 9 (2026-12-19) с D8 и VIS-09b/09c/11')
    if not re.search(r'^\|\s*10\s*\|\s*2026-12-20\s*\|[^\n]*D8[^\n]*\|[^\n]*VIS-09f', hist, re.M):
        problems.append('в «Истории ревизий» ADR 0047 нет строки 10 (2026-12-20) с D8 и VIS-09f')
    if not re.search(r'^\|\s*11\s*\|\s*2026-12-20\s*\|[^\n]*D3[^\n]*\|[^\n]*VIS-16', hist, re.M):
        problems.append('в «Истории ревизий» ADR 0047 нет строки 11 (2026-12-20) с D3 и VIS-16')
    if not re.search(r'^\|\s*12\s*\|\s*2026-12-21\s*\|[^\n]*D8[^\n]*\|[^\n]*VIS-19', hist, re.M):
        problems.append('в «Истории ревизий» ADR 0047 нет строки 12 (2026-12-21) с D8 и VIS-19')
    if not re.search(r'^\|\s*13\s*\|\s*2026-12-21\s*\|[^\n]*D8[^\n]*\|[^\n]*VIS-20', hist, re.M):
        problems.append('в «Истории ревизий» ADR 0047 нет строки 13 (2026-12-21) с D8 и VIS-20')
    if not re.search(r'^\|\s*14\s*\|\s*2026-12-21\s*\|[^\n]*D3/D4[^\n]*\|[^\n]*VIS-17', hist, re.M):
        problems.append('в «Истории ревизий» ADR 0047 нет строки 14 (2026-12-21) с D3/D4 и VIS-17')
    for term in ('Inter', 'JetBrains Mono', 'OFL'):
        if term not in adr47:
            problems.append(f'в ADR 0047 потерян термин VIS-22 «{term}»')
    d8 = _section(adr47, r'^###\s+D8\b', level=3) or ''
    for term in ('l16[15]', '5 героев', 'c100', 'VIS-177', 'VIS-182'):
        if term not in d8:
            problems.append(f'в D8 нет факта VIS-22 «{term}»')
    for term in ('VIS-25', '2,9231', '13,0', 'легенд нет', '194/38/266/10'):
        if term not in d8:
            problems.append(f'в D8 нет факта VIS-25 «{term}»')
    for term in ('VIS-26, пакет 7', '21 слайд', '72 ячейки', '33 метки', '19 новых md-тезисов',
                 '151/308/30/19', 'героев 19', '508', 'VIS-26 marks 109 / new 142'):
        if term not in d8:
            problems.append(f'в D8 нет факта VIS-26 (пакет 7) «{term}»')
    for term in ('VIS-26, пакет 9', '11 слайдов', '63 ячейки', '18 меток', '9 новых md-тезисов',
                 '149/306/28/19', 'героев 19', '502', 'VIS-26 marks 118 / new 151'):
        if term not in d8:
            problems.append(f'в D8 нет факта VIS-26 (пакет 9) «{term}»')
    for term in ('VIS-26, пакет 10', '16 слайдов', '86 ячеек', '25 меток', '14 новых md-тезисов',
                 '142/306/26/19', 'героев 19', '493', 'VIS-26 marks 129 / new 165'):
        if term not in d8:
            problems.append(f'в D8 нет факта VIS-26 (пакет 10) «{term}»')
    if not re.search(r'^\|\s*25\s*\|\s*2026-12-23\s*\|[^\n]*D8[^\n]*VIS-26', hist, re.M):
        problems.append('в «Истории ревизий» ADR 0047 нет строки 25 (2026-12-23) с D8 и VIS-26 (пакет 7)')
    if not re.search(r'^\|\s*26\s*\|\s*2026-12-23\s*\|[^\n]*D8[^\n]*VIS-26', hist, re.M):
        problems.append('в «Истории ревизий» ADR 0047 нет строки 26 (2026-12-23) с D8 и VIS-26 (пакет 9)')
    if not re.search(r'^\|\s*27\s*\|\s*2026-12-23\s*\|[^\n]*D8[^\n]*VIS-26', hist, re.M):
        problems.append('в «Истории ревизий» ADR 0047 нет строки 27 (2026-12-23) с D8 и VIS-26 (пакет 10)')
    for term in ('VIS-26, пакет 2', '87 ячеек', '38 меток', '181/36/276/13', '506'):
        if term not in d8:
            problems.append(f'в D8 нет факта VIS-26 (пакет 2) «{term}»')
    for term in ('VIS-26, пакет 3', '40 слайдов', '15 title', '20 text', '5 hero', '96 ячеек', '46 меток',
                 '25 новых md', '185/36/282/18', '521', 'героев 18'):
        if term not in d8:
            problems.append(f'в D8 нет факта VIS-26 (пакет 3) «{term}»')
    for term in ('VIS-26, пакет 4', '23 слайда', '107 ячеек', '35 меток', '22 новых md', '176/286/35/18',
                 '515', 'героев 18'):
        if term not in d8:
            problems.append(f'в D8 нет факта VIS-26 (пакет 4) «{term}»')
    for term in ('VIS-26, пакет 5', '26 слайдов', '103 ячейки', '40 меток', '21 новый md', '173/289/33/19',
                 'героев 19', '514', 'l05[18]', 'b14-plot', 'VIS-26 marks 77 / new 98'):
        if term not in d8:
            problems.append(f'в D8 нет факта VIS-26 (пакет 5) «{term}»')
    for term in ('VIS-26, пакет 6', '27 слайдов', '2 title + 25 text', '111 ячеек', '43 метки', '25 новых md',
                 '161/297/32/19', 'героев 19', '509', 'VIS-26 marks 95 / new 123'):
        if term not in d8:
            problems.append(f'в D8 нет факта VIS-26 (пакет 6) «{term}»')
    inv = _section(adr47, r'^##\s+Инварианты\s*$', 2) or ''
    if not re.search(rf'VIS-22:[^\n]*принято \(ревизия {rev47}\), D1–D8', inv):
        problems.append(f'строка VIS-22 в «Инвариантах» не «принято (ревизия {rev47}), D1–D8»')
    if not re.search(rf'VIS-25:[^\n]*принято \(ревизия {rev47}\), D1–D8', inv):
        problems.append(f'строка VIS-25 в «Инвариантах» не «принято (ревизия {rev47}), D1–D8»')
    if not re.search(rf'VIS-26:[^\n]*принято \(ревизия {rev47}\), D1–D8', inv):
        problems.append(f'строка VIS-26 в «Инвариантах» не «принято (ревизия {rev47}), D1–D8»')
    return problems


# ---------------------------------------------------------------- VIS-86: D8 ↔ токены и код

def vis86_problems(adr47, tokens, css, deck_js, build_src):
    """VIS-86 (VIS-19/22): D8 согласован с design/tokens.json (числа читаются из токенов, не литералом теста) и
    кодом: 15 объявлений --slide-* (значения = токенам) до `:root,`, k = min(vw/w, vh/h), transform: scale(k),
    отрицания «код не показывается», «печать/PDF — нет», hero-слот min(1824, 0,65·body_h·aspect) / body_h 860,8 /
    кегль ≥ N, «математика = текст»: .katex = var(--slide-font-body), KaTeX-пол 2N/hasKatex удалены. (VIS-22: 15 переменных --slide-*)."""
    problems = []
    d8 = _section(adr47, r'^###\s+D8\b', level=3)
    if d8 is None:
        return ['в ADR 0047 нет раздела D8']
    slide = tokens.get('slide')
    if not isinstance(slide, dict):
        return ['в design/tokens.json нет секции slide']
    pairs = _slide_pairs(tokens)
    if not pairs:
        return ['в design/tokens.json нет листьев slide.*']
    # каждое число D8 — из токена: ключ и значение рядом
    for path, value in pairs:
        if not re.search(re.escape(path) + r'`?\s+' + re.escape(str(value)) + r'\b', d8):
            problems.append(f'D8 не называет {path} = {value} (design/tokens.json)')
    n = slide['font']['min']
    if not re.search(r'font\.min`?\s+' + re.escape(str(n)) + r'\b[^\n]{0,20}N\b', d8):
        problems.append(f'D8 не связывает N с slide.font.min = {n}')
    # CSS: реальные объявления --slide-* из токенов (значения тоже сверяются), все до `:root,`
    expected = {}
    for path, value in pairs:
        section, key = path.split('.')
        name = f'--slide-{section}-{key.replace("_", "-")}'
        unit = 'px' if section in _CSS_PX_SECTIONS else ''
        expected[name] = f'{value}{unit}'
    clean_css, defs = _css_slide_decls(css)
    counts = {}
    for _, name, _value in defs:
        counts[name] = counts.get(name, 0) + 1
    names = set(counts)
    missing = sorted(set(expected) - names)
    extra = sorted(names - set(expected))
    if missing:
        problems.append(f'в app.css нет --slide-* из токенов: {missing}')
    if extra:
        problems.append(f'в app.css лишние --slide-* вне токенов: {extra}')
    dup = sorted(name for name, count in counts.items() if count != 1)
    if dup:
        problems.append(f'в app.css --slide-* объявлены не по одному разу: {dup}')
    for _pos, name, value in defs:
        if name in expected and value != expected[name]:
            problems.append(f'в app.css {name}: {value!r}, ожидается {expected[name]!r} (design/tokens.json)')
    root_pos = clean_css.find(':root,')
    if root_pos == -1:
        problems.append('в app.css нет строки `:root,`')
    else:
        late = sorted({name for pos, name, _value in defs if pos > root_pos})
        if late:
            problems.append(f'--slide-* объявлены после `:root,` (VIS-3): {late}')
    # D8 упоминает число переменных — из токенов
    if not re.search(rf'\b{len(expected)}\b[^\n]{{0,40}}--slide-\*', d8):
        problems.append(f'D8 не называет {len(expected)} переменных --slide-*')
    # deck.js: k = min(vw/w, vh/h) и transform: scale(k)
    if not re.search(r'Math\.min\s*\(\s*vw\s*/\s*\w+\s*,\s*vh\s*/\s*\w+\s*\)', deck_js):
        problems.append('deck.js: нет k = min(vw/w, vh/h)')
    if not re.search(r'\.transform\s*=\s*[\'"]scale\(', deck_js):
        problems.append('deck.js: нет transform: scale(k)')
    if 'transformOrigin' not in deck_js and 'transform-origin' not in deck_js:
        problems.append('deck.js: нет transform-origin: 0 0')
    if '--slide-canvas-w' not in deck_js or '--slide-canvas-h' not in deck_js:
        problems.append('deck.js: размеры холста не из --slide-canvas-*')
    if not re.search(r'k\s*=\s*min\(vw/w,\s*vh/h\)', d8):
        problems.append('D8 не называет k = min(vw/w, vh/h)')
    # отрицания
    if not re.search(r'код[^\n]{0,60}не показывается', d8, re.I):
        problems.append('D8 не говорит «код … не показывается»')
    if not re.search(r'печать/PDF\s*[—–-]\s*нет', d8, re.I):
        problems.append('D8 не говорит «печать/PDF — нет»')
    # hero-кегль (VIS-19): слот min(1824, 0,65·body_h·aspect), body_h = 851,6, одно изображение;
    # 900 — SLIDE_FIG_VB (build.py); константы и _cell_figure_count — в build.py
    slot_w = slide['canvas']['w'] - 2 * slide['canvas']['pad']
    m_vb = re.search(r'SLIDE_FIG_VB\s*=\s*(\d+(?:\.0)?)\b', build_src)
    if m_vb is None:
        problems.append('в env/build.py нет SLIDE_FIG_VB')
    else:
        fig_vb = str(int(float(m_vb.group(1))))
        if str(slot_w) not in d8:
            problems.append(f'D8 не называет slot_w = {slot_w} (canvas.w − 2·pad)')
        if fig_vb not in d8:
            problems.append(f'D8 не называет SLIDE_FIG_VB = {fig_vb}')
        if not re.search(r'кегль[^\n]{0,80}≥\s*' + re.escape(str(n)) + r'\b', d8):
            problems.append(f'D8 не называет hero-кегль ≥ N = {n}')
    if 'slot_w = min(1824, 0,65·body_h·aspect)' not in d8:
        problems.append('D8 не называет формулу hero-слота slot_w = min(1824, 0,65·body_h·aspect)')
    if 'body_h = 860,8' not in d8:
        problems.append('D8 не называет body_h = 860,8')
    if 'ровно одно изображение' not in d8:
        problems.append('D8 не требует ровно одно изображение')
    if not re.search(r'SLIDE_HERO_HEIGHT_FRAC\s*=\s*0\.65\b', build_src):
        problems.append('в env/build.py нет SLIDE_HERO_HEIGHT_FRAC = 0.65')
    if not re.search(r'SLIDE_HERO_BODY_H\s*=\s*860\.8\b', build_src):
        problems.append('в env/build.py нет SLIDE_HERO_BODY_H = 860.8')
    if 'def _cell_figure_count(' not in build_src:
        problems.append('в env/build.py нет _cell_figure_count')
    if '_cell_figure_count' not in d8:
        problems.append('D8 не ссылается на _cell_figure_count')
    # stream-политика (VIS-130/VIS-09f): D8 ↔ deck.js
    for token in ('stream', 'execute_result', 'text/plain', 'в чтении остаются', 'display_data', 'error',
                  'text/html', 'staticOutputs'):
        if token not in d8:
            problems.append(f'D8 не называет stream-политику: {token}')
    if not re.search(r"out\.output_type === 'stream'", deck_js):
        problems.append('deck.js: нет фильтра stream в staticOutputs')
    if not re.search(r"out\.output_type === 'execute_result'", deck_js) or "own(data, 'text/plain')" not in deck_js:
        problems.append('deck.js: нет фильтра execute_result только с text/plain')
    if 'function staticOutputs(' not in deck_js:
        problems.append('deck.js: нет staticOutputs')
    # KaTeX (VIS-19, VIS-132): математика = текст — .katex = var(--slide-font-body) + scoped-правила под
    # окружающий текст (круг 3); KaTeX-пол 2N/hasKatex удалены; скрипты .mtight — в вендорном katex.min.css
    # правила .mtight нет, замер min = 0,7·base; правило .mtight в app.css не добавляется
    for token in ('.katex', 'var(--slide-font-body)', '.mtight', '0,7·base', '0,5·base', 'VIS-28', 'hasKatex'):
        if token not in d8:
            problems.append(f'D8 не называет математику = текст: {token}')
    if 'KaTeX-пол' not in d8 or '2N' not in d8:
        problems.append('D8 не фиксирует удаление KaTeX-пола 2N')
    if 'hasKatex' in deck_js or re.search(r'\bmin \* 2\b', deck_js):
        problems.append('deck.js: остался KaTeX-пол (hasKatex/min * 2)')
    if '.deck-canvas .katex { font-size: var(--slide-font-body); }' not in css:
        problems.append('app.css: нет .deck-canvas .katex с font-size: var(--slide-font-body)')
    if '.deck-canvas .katex { font-size: var(--slide-font-title); }' in css:
        problems.append('app.css: .katex снова на кегле заголовка')
    if '.mtight' in re.sub(r'/\*.*?\*/', '', css, flags=re.S):
        problems.append('app.css: появилось правило для .mtight')
    return problems


# ---------------------------------------------------------------- VIS-87: пины не ослаблены

def vis87_problems(vis01, vis09a, vis09b):
    """VIS-87 (VIS-19) + VIS-18: пины VIS-22/25/73 читают ревизию ADR 0047 через _facts.adr_revision(47) (без
    литералов-пинов ревизии в пин-функциях); VIS-1/2/3 и прочие функции tests/test_VIS01.py на месте; D6-термины и
    строка 6 истории VIS-25 не тронуты; VIS-73 требует вызов adr_revision(47) и условия VIS-3."""
    problems = []
    import _facts
    rev47 = _facts.adr_revision(47)
    adr47 = ADR47.read_text(encoding='utf-8')
    if f'ревизия {rev47}' not in _head(adr47).lower():
        problems.append('ADR 0047: шапка не совпадает с _facts.adr_revision(47)')
    old_literals = tuple(f'ревизия {n}' for n in range(8, 16))
    fn = _function_source(vis01, VIS22_FN)
    if fn is None:
        problems.append(f'в tests/test_VIS01.py нет {VIS22_FN}')
    else:
        if any(r in fn for r in old_literals):
            problems.append('VIS-22: литерал-пин ревизии в шапке (нужен _facts.adr_revision(47))')
        if 'adr_revision(47)' not in fn:
            problems.append('VIS-22 не читает ревизию через _facts.adr_revision(47)')
        if "'принято'" not in fn or "re.search(r'утвержд'" not in fn:
            problems.append('VIS-22 не проверяет статус «принято» + «утверждён»')
        if 'range(1, 9)' not in fn:
            problems.append('VIS-22 не проверяет заголовки D1–D8')
    if 'D1–D7' in vis01 or 'D1–D8' not in vis01:
        problems.append('в tests/test_VIS01.py заголовки не D1–D8')
    if 'range(1, 9)' not in vis01:
        problems.append('VIS-22 не проверяет D1–D8 (нет range(1, 9))')
    for name in VIS01_FNS:
        if f'def {name}(' not in vis01:
            problems.append(f'в tests/test_VIS01.py нет функции {name}')
    for name in VIS01_KEEP:
        if name not in VIS01_FNS:
            problems.append(f'внутренняя ошибка списка VIS01_KEEP: {name}')
    v25 = _function_source(vis09a, 'vis25_adr_problems')
    if v25 is None:
        problems.append('в tests/test_VIS09a.py нет vis25_adr_problems')
    else:
        if any(r in v25 for r in old_literals):
            problems.append('VIS-25: литерал-пин ревизии в шапке (нужен _facts.adr_revision(47))')
        if 'adr_revision(47)' not in v25:
            problems.append('VIS-25 не читает ревизию через _facts.adr_revision(47)')
        for term in ('«Вести»', 'не возвращаются', 'presenter.html', 'audience.html', 'ENV-20 п. 4',
                     'ENV-84', 'ENV-97', 'VIS-09'):
            if term not in v25:
                problems.append(f'VIS-25 потерял условие «{term}»')
        if '2026-12-18' not in v25 or 'VIS-09' not in v25:
            problems.append('VIS-25 не проверяет строку 6 истории ревизий (2026-12-18, VIS-09)')
    for old_rev in ('12', '11', '10', '9', '8'):
        if f"('ревизия {old_rev}', 'VIS-22 «ревизия {old_rev}» не найден')" in vis09b:
            problems.append(f'tests/test_VIS09b.py VIS-73 всё ещё требует «ревизия {old_rev}»')
    v73 = _function_source(vis09b, '_vis73_static_problems')
    if v73 is None:
        problems.append('в tests/test_VIS09b.py нет _vis73_static_problems')
    else:
        if 'adr_revision(47)' not in v73:
            problems.append('VIS-73 не требует вызов adr_revision(47) (VIS-22)')
        for needle in ("assert [list(kv) for kv in tokens['themes']['light'].items()] == fx['light']",
                       "assert [list(kv) for kv in tokens['themes']['dark'].items()] == fx['dark']",
                       "assert [list(kv) for kv in tokens['themes']['dark'].items()] == fx['system']",
                       "cur_css.index(':root,')", "old_css.index(':root,')"):
            if needle not in v73:
                problems.append(f'VIS-73 потерял условие VIS-3: {needle[:50]}')
    return problems


def _vis01_line_change_problems(base_src, cur_src):
    """VIS-87: между базой (коммит спеки VIS-11) и текущим tests/test_VIS01.py допустимы только замены
    ре-бейзлайна «ревизия 8»→«ревизия 9», D1–D7→D1–D8, range(1, 8)→range(1, 9); прочие правки — нарушение."""
    problems = []
    old, new = base_src.splitlines(), cur_src.splitlines()
    if len(old) != len(new):
        problems.append(f'число строк tests/test_VIS01.py изменилось: {len(old)} → {len(new)}')
    for i, (o, n) in enumerate(zip(old, new), start=1):
        if o == n:
            continue
        allowed = [o]
        for a, b in REBASE_REPLACEMENTS:
            allowed = [x.replace(a, b) for x in allowed]
        if n not in allowed:
            problems.append(f'строка {i}: правка вне ре-бейзлайна VIS-22: {o.strip()[:80]}')
    return problems


# ---------------------------------------------------------------- тесты VIS-84…VIS-87

def test_vis84_adr0034_deck_section_and_revision4():
    """VIS-84: ADR 0034 — D3.1 на месте (после D3, до D4; D4–D8 не перенумерованы), шапка «ревизия 6» (VIS-16),
    пометка «что меняется относительно ревизии 3», состав D3.1 (503/22/17, 44/23, hero в корпусе 2) и согласие с env/build.py."""
    problems = vis84_problems(ADR34.read_text(encoding='utf-8'), BUILD.read_text(encoding='utf-8'))
    assert problems == [], problems


def test_vis85_adr0047_d8_section_and_revision9():
    """VIS-85: ADR 0047 — D8 после D7, шапка «принято … утверждён … ревизия 11» (VIS-16), строки 9/10/11
    в «Истории ревизий» (D8 + VIS-09b/09c/11; D8 + VIS-09f; D3 + VIS-16), термины VIS-22 сохранены."""
    problems = vis85_problems(ADR47.read_text(encoding='utf-8'))
    assert problems == [], problems


def test_vis86_d8_consistent_with_tokens_and_code():
    """VIS-86: D8 согласован с design/tokens.json (числа читаются из токенов) и кодом (--slide-* до `:root,`,
    k = min(vw/w, vh/h), transform: scale(k), «код … не показывается», «печать/PDF — нет», hero-кегль ≥ N)."""
    problems = vis86_problems(ADR47.read_text(encoding='utf-8'), _tokens(),
                              CSS.read_text(encoding='utf-8'), DECK_JS.read_text(encoding='utf-8'),
                              BUILD.read_text(encoding='utf-8'))
    assert problems == [], problems


def test_vis87_pins_rebased_not_weakened():
    """VIS-87 (VIS-18): пины VIS-22/25/73 читают ревизию через _facts.adr_revision(47), D1–D8 и range(1, 9) на
    месте, VIS-1/2/3 и прочие функции tests/test_VIS01.py на месте, условия VIS-25/73 не ослаблены."""
    problems = vis87_problems(VIS01.read_text(encoding='utf-8'), VIS09A.read_text(encoding='utf-8'),
                              VIS09B.read_text(encoding='utf-8'))
    assert problems == [], problems


def test_vis87_vis01_diff_limited_to_vis22_rebaseline():
    """VIS-87: дифф tests/test_VIS01.py от коммита спеки VIS-11 — только замены ре-бейзлайна VIS-22
    («ревизия 8»→«ревизия 9», D1–D7→D1–D8, range(1, 8)→range(1, 9)); VIS-1/2/3 и прочие функции не тронуты."""
    base = _show('tests/test_VIS01.py')
    if base is None:
        pytest.skip('нет git-объекта базы спеки VIS-11 (c3d9f03): дифф-проверка пропущена')
    problems = _vis01_line_change_problems(base, VIS01.read_text(encoding='utf-8'))
    assert problems == [], problems


# ---------------------------------------------------------------- детекторы мутантов

def test_vis84_detectors_mutants_are_caught():
    """VIS-84, детекторы (мутанты в памяти): убран D3.1 / D3.1 после D4 / убрано слово «marked» / нет ревизии 6 /
    нет пометки «что меняется» / нет числа 500 / нет ссылки на ADR 0047 D6 / нет _strip_slideshow в build.py /
    перенумерован D4 — красные; исходные файлы чисты."""
    adr34 = ADR34.read_text(encoding='utf-8')
    build = BUILD.read_text(encoding='utf-8')
    assert vis84_problems(adr34, build) == []
    d31 = _section(adr34, r'^###\s+D3\.1\b', level=3)
    assert d31 and 'Колода презентации' in d31
    # (1) снят заголовок D3.1
    mutant = adr34.replace('### D3.1. Колода презентации', '### Колода презентации', 1)
    assert mutant != adr34
    assert any('D3.1' in p for p in vis84_problems(mutant, build))
    # (2) D3.1 перенесён после D4
    without = adr34.replace(d31, '', 1)
    assert without != adr34
    d4 = _section(without, r'^###\s+D4\b', level=3)
    assert d4
    moved = without.replace(d4, d4 + '\n' + d31, 1)
    assert moved != without
    assert any('D3.1' in p for p in vis84_problems(moved, build))
    # (3) убрано слово «marked» из D3.1
    mutant = adr34.replace(d31, d31.replace('marked', 'M'), 1)
    assert mutant != adr34
    assert any('marked' in p or 'M' in p for p in vis84_problems(mutant, build))
    # (4) шапка не «ревизия {rev34}» (возврат к предыдущей ревизии); VIS-30: 17 → 16
    rev34 = __import__('_facts').adr_revision(34)
    mutant = adr34.replace(f'(ревизия {rev34} [product-architecture.md]',
                           f'(ревизия {rev34 - 1} [product-architecture.md]', 1)
    assert mutant != adr34
    assert any(f'ревизия {rev34}' in p for p in vis84_problems(mutant, build))
    # (5) нет пометки «что меняется относительно ревизии 3»
    mutant = adr34.replace('8. **Что меняется относительно ревизии 3:**', '8. **Без пометки:**', 1)
    assert mutant != adr34
    assert any('Что меняется' in p for p in vis84_problems(mutant, build))
    # (6) нет числа 502 / возврат устаревших 508/509/514 в текущие факты (VIS-26, пакет 9)
    mutant = adr34.replace(d31, d31.replace('`deck_slides` — **499**', '`deck_slides` — 500', 1), 1)
    assert mutant != adr34
    assert any('499' in p for p in vis84_problems(mutant, build))
    mutant = adr34.replace(d31, d31.replace('`deck_slides` — **499**', '`deck_slides` — 509', 1), 1)
    assert mutant != adr34
    assert any('устаревшие' in p for p in vis84_problems(mutant, build))
    mutant = adr34.replace(d31, d31.replace('`deck_slides` — **499**', '`deck_slides` — 514', 1), 1)
    assert mutant != adr34
    assert any('устаревшие' in p for p in vis84_problems(mutant, build))
    mutant = adr34.replace(d31, d31.replace('`deck_slides` — **499**', '`deck_slides` — 508', 1), 1)
    assert mutant != adr34
    assert any('устаревшие' in p or '508' in p for p in vis84_problems(mutant, build))
    # (6b) нет 107 ячеек/35 меток, hero в корпусе 18, раскладок и слота
    mutant = adr34.replace(d31, d31.replace('57 ячеек', '96 ячеек', 1), 1)
    assert mutant != adr34
    assert any('57 ячеек' in p or 'устаревшие' in p for p in vis84_problems(mutant, build))
    mutant = adr34.replace(d31, d31.replace('29 меток', '46 меток', 1), 1)
    assert mutant != adr34
    assert any('29 меток' in p or 'устаревшие' in p for p in vis84_problems(mutant, build))
    mutant = adr34.replace(d31, d31.replace('hero в корпусе 19', 'hero в корпусе 13', 1), 1)
    assert mutant != adr34
    assert any('hero в корпусе 19' in p or 'устаревшие' in p for p in vis84_problems(mutant, build))
    mutant = adr34.replace(d31, d31.replace('119/355/6/19', '151/308/30/19', 1), 1)
    assert mutant != adr34
    assert any('119/355/6/19' in p or 'устаревшие' in p for p in vis84_problems(mutant, build))
    mutant = adr34.replace(d31, d31.replace('860,8', '790,4', 1), 1)
    assert mutant != adr34
    assert any('860,8' in p or 'устаревшие' in p for p in vis84_problems(mutant, build))
    # (7) нет ссылки на ADR 0047 D6
    mutant = adr34.replace(d31, d31.replace('ADR 0047 D6', 'ADR 0047 D7'), 1)
    assert mutant != adr34
    assert any('D6' in p for p in vis84_problems(mutant, build))
    # (8) перенумерован D4
    mutant = adr34.replace('### D4. Два окна на одном ноутбуке', '### D9. Два окна на одном ноутбуке', 1)
    assert mutant != adr34
    assert any('D4' in p for p in vis84_problems(mutant, build))
    # (9) в build.py нет _strip_slideshow
    mutant = build.replace('_strip_slideshow', '_strip')
    assert mutant != build
    assert any('_strip_slideshow' in p for p in vis84_problems(adr34, mutant))
    # (10) в build.py нет draft: mode == 'auto'
    mutant = build.replace("'draft': mode == 'auto'", "'draft': False", 1)
    assert mutant != build
    assert any('draft' in p for p in vis84_problems(adr34, mutant))


def test_vis85_detectors_mutants_are_caught():
    """VIS-85, детекторы (мутанты в памяти): убран ### D8 / убрана «ревизия 11» из шапки (возврат к 10) /
    убрана строка 9, 10 или 11 истории / потерян термин D2 / строка VIS-22 на ревизии 10 — красные;
    исходный ADR чист."""
    adr47 = ADR47.read_text(encoding='utf-8')
    assert vis85_problems(adr47) == []
    # (1) убран ### D8
    mutant = adr47.replace('### D8. Типографика слайда', '### Типографика слайда', 1)
    assert mutant != adr47
    assert any('D8' in p for p in vis85_problems(mutant))
    # (2) убрана текущая ревизия из шапки (возврат к предыдущей)
    rev = __import__('_facts').adr_revision(47)
    head = _head(adr47)
    mutant_head = head.replace(f'ревизия {rev}', f'ревизия {rev - 1}', 1)
    assert mutant_head != head
    mutant = adr47.replace(head, mutant_head, 1)
    assert any(f'ревизия {rev}' in p for p in vis85_problems(mutant))
    # (3) убрана строка 9 истории ревизий
    mutant = re.sub(r'^\|\s*9\s*\|\s*2026-12-19\s*\|.*\n', '', adr47, count=1, flags=re.M)
    assert mutant != adr47
    assert any('Истории ревизий' in p for p in vis85_problems(mutant))
    # (3б) убрана строка 10 истории ревизий (VIS-09f)
    mutant = re.sub(r'^\|\s*10\s*\|\s*2026-12-20\s*\|.*\n', '', adr47, count=1, flags=re.M)
    assert mutant != adr47
    assert any('Истории ревизий' in p for p in vis85_problems(mutant))
    # (3в) убрана строка 11 истории ревизий (VIS-16)
    mutant = re.sub(r'^\|\s*11\s*\|\s*2026-12-20\s*\|.*\n', '', adr47, count=1, flags=re.M)
    assert mutant != adr47
    assert any('Истории ревизий' in p for p in vis85_problems(mutant))
    # (3г) убрана строка 12 истории ревизий (VIS-19)
    mutant = re.sub(r'^\|\s*12\s*\|\s*2026-12-21\s*\|.*\n', '', adr47, count=1, flags=re.M)
    assert mutant != adr47
    assert any('Истории ревизий' in p for p in vis85_problems(mutant))
    # (3д) убрана строка 13 истории ревизий (VIS-20)
    mutant = re.sub(r'^\|\s*13\s*\|\s*2026-12-21\s*\|.*\n', '', adr47, count=1, flags=re.M)
    assert mutant != adr47
    assert any('Истории ревизий' in p for p in vis85_problems(mutant))
    # (3е) убрана строка 14 истории ревизий (VIS-17)
    mutant = re.sub(r'^\|\s*14\s*\|\s*2026-12-21\s*\|.*\n', '', adr47, count=1, flags=re.M)
    assert mutant != adr47
    assert any('Истории ревизий' in p for p in vis85_problems(mutant))
    # (3ж) убрана строка 15 истории ревизий (VIS-22)
    mutant = re.sub(r'^\|\s*15\s*\|\s*2026-12-21\s*\|.*\n', '', adr47, count=1, flags=re.M)
    assert mutant != adr47
    assert any('Истории ревизий' in p for p in vis85_problems(mutant))
    # (3з) убрана строка 18 истории ревизий (VIS-26 пакет 2)
    mutant = re.sub(r'^\|\s*18\s*\|\s*2026-12-22\s*\|.*\n', '', adr47, count=1, flags=re.M)
    assert mutant != adr47
    assert any('Истории ревизий' in p for p in vis85_problems(mutant))
    # (3и) убрана строка 19 истории ревизий (VIS-26 пакет 3)
    mutant = re.sub(r'^\|\s*19\s*\|\s*2026-12-22\s*\|.*\n', '', adr47, count=1, flags=re.M)
    assert mutant != adr47
    assert any('Истории ревизий' in p for p in vis85_problems(mutant))
    # (3к) убрана строка 20 истории ревизий (VIS-26 пакет 4)
    mutant = re.sub(r'^\|\s*20\s*\|\s*2026-12-22\s*\|.*\n', '', adr47, count=1, flags=re.M)
    assert mutant != adr47
    assert any('Истории ревизий' in p for p in vis85_problems(mutant))
    # (3л) убрана строка 21 истории ревизий (VIS-26 пакет 5)
    mutant = re.sub(r'^\|\s*21\s*\|\s*2026-12-22\s*\|.*\n', '', adr47, count=1, flags=re.M)
    assert mutant != adr47
    assert any('Истории ревизий' in p for p in vis85_problems(mutant))
    # (3м) убрана строка 22 истории ревизий (VIS-26 пакет 6)
    mutant = re.sub(r'^\|\s*22\s*\|\s*2026-12-22\s*\|.*\n', '', adr47, count=1, flags=re.M)
    assert mutant != adr47
    assert any('Истории ревизий' in p for p in vis85_problems(mutant))
    # (4) потерян термин D2
    mutant = adr47.replace('Inter', 'Another')
    assert mutant != adr47
    assert any('Inter' in p for p in vis85_problems(mutant))
    # (5) строка VIS-22 осталась на предыдущей ревизии
    mutant = adr47.replace(f'принято (ревизия {rev}), D1–D8', f'принято (ревизия {rev - 2}), D1–D8', 1)
    assert mutant != adr47
    assert any('VIS-22' in p for p in vis85_problems(mutant))


def test_vis86_detectors_mutants_are_caught():
    """VIS-86, детекторы (мутанты в памяти): N в D8 ≠ токену / canvas ≠ токену / убран --slide-* из CSS /
    deck.js без min или без scale / нет «код … не показывается» / нет «печать/PDF — нет» / нет k = min /
    hero-кегль < N / неверное число переменных / значение --slide-* в CSS ≠ токену / объявление удалено при
    упоминании в комментарии — красные; исходные файлы чисты."""
    adr47 = ADR47.read_text(encoding='utf-8')
    tokens = _tokens()
    css = CSS.read_text(encoding='utf-8')
    deck_js = DECK_JS.read_text(encoding='utf-8')
    build = BUILD.read_text(encoding='utf-8')
    assert vis86_problems(adr47, tokens, css, deck_js, build) == []
    d8 = _section(adr47, r'^###\s+D8\b', level=3)
    assert d8
    n = tokens['slide']['font']['min']
    w = tokens['slide']['canvas']['w']
    # (1) N в D8 ≠ slide.font.min
    mutant_d8 = d8.replace(f'font.min` {n}', f'font.min` {n + 1}', 1)
    assert mutant_d8 != d8
    assert any('font.min' in p or 'N' in p for p in
               vis86_problems(adr47.replace(d8, mutant_d8, 1), tokens, css, deck_js, build))
    # (2) canvas.w в D8 ≠ токену
    mutant_d8 = d8.replace(f'canvas.w` {w}', f'canvas.w` {w + 1}', 1)
    assert mutant_d8 != d8
    assert any('canvas.w' in p for p in
               vis86_problems(adr47.replace(d8, mutant_d8, 1), tokens, css, deck_js, build))
    # (3) убрана переменная --slide-* из CSS
    mutant_css = css.replace('--slide-font-body:', '--slide-font-body-X:', 1)
    assert mutant_css != css
    assert vis86_problems(adr47, tokens, mutant_css, deck_js, build)
    # (4) deck.js без min
    mutant_js = deck_js.replace('Math.min(vw / width, vh / height)', 'vw / width', 1)
    assert mutant_js != deck_js
    assert any('min' in p for p in vis86_problems(adr47, tokens, css, mutant_js, build))
    # (5) deck.js без scale
    mutant_js = deck_js.replace("stage.style.transform = 'scale(' + k + ')';",
                                "stage.style.transform = 'translate(' + k + ')';", 1)
    assert mutant_js != deck_js
    assert any('scale' in p for p in vis86_problems(adr47, tokens, css, mutant_js, build))
    # (6) D8: убрано «не показывается»
    mutant_d8 = d8.replace('код на слайде не показывается', 'код на слайде показывается', 1)
    assert mutant_d8 != d8
    assert any('не показывается' in p for p in
               vis86_problems(adr47.replace(d8, mutant_d8, 1), tokens, css, deck_js, build))
    # (7) D8: убрано «печать/PDF — нет»
    mutant_d8 = d8.replace('печать/PDF — нет', 'печать/PDF есть', 1)
    assert mutant_d8 != d8
    assert any('печать/PDF' in p for p in
               vis86_problems(adr47.replace(d8, mutant_d8, 1), tokens, css, deck_js, build))
    # (8) D8: k = max вместо min
    mutant_d8 = d8.replace('k = min(vw/w, vh/h)', 'k = max(vw/w, vh/h)', 1)
    assert mutant_d8 != d8
    assert any('min' in p for p in
               vis86_problems(adr47.replace(d8, mutant_d8, 1), tokens, css, deck_js, build))
    # (9) D8: hero-кегль ниже N
    mutant_d8 = d8.replace(f'≥ {n}', f'≥ {n - 8}', 1)
    assert mutant_d8 != d8
    assert any('hero-кегль' in p for p in
               vis86_problems(adr47.replace(d8, mutant_d8, 1), tokens, css, deck_js, build))
    # (10) D8: неверное число переменных --slide-*
    nvars = len({f'--slide-{path.split(".")[0]}-{path.split(".")[1].replace("_", "-")}'
                 for path, _ in _slide_pairs(tokens)})
    mutant_d8 = d8.replace(f'{nvars} переменных', f'{nvars - 1} переменных')
    assert mutant_d8 != d8
    assert any('переменных' in p for p in
               vis86_problems(adr47.replace(d8, mutant_d8, 1), tokens, css, deck_js, build))
    # (11) значение --slide-* в CSS ≠ токену (N = slide.font.min)
    mutant_css = css.replace(f'--slide-font-min: {n}px;', f'--slide-font-min: {n + 1}px;', 1)
    assert mutant_css != css
    assert any('font-min' in p for p in vis86_problems(adr47, tokens, mutant_css, deck_js, build))
    # (12) объявление --slide-font-min удалено, хотя имя осталось в комментарии
    mutant_css = css.replace(f'  --slide-font-min: {n}px;\n', '', 1)
    assert mutant_css != css
    assert any('font-min' in p for p in
               vis86_problems(adr47, tokens, mutant_css, deck_js, build))
    # (13) D8: формула слота «1824 без min/body_h» (VIS-19)
    mutant_d8 = d8.replace('slot_w = min(1824, 0,65·body_h·aspect)', 'slot_w = 1824', 1)
    assert mutant_d8 != d8
    assert any('slot_w' in p or 'min(1824' in p for p in
               vis86_problems(adr47.replace(d8, mutant_d8, 1), tokens, css, deck_js, build))
    mutant_d8 = d8.replace('body_h = 860,8', 'b = 860,8')
    assert mutant_d8 != d8
    assert any('body_h' in p for p in
               vis86_problems(adr47.replace(d8, mutant_d8, 1), tokens, css, deck_js, build))
    # (14) D8 без stream-политики
    mutant_d8 = d8.replace('в чтении остаются', 'в чтении скрываются', 1)
    assert mutant_d8 != d8
    assert any('stream' in p or 'в чтении остаются' in p for p in
               vis86_problems(adr47.replace(d8, mutant_d8, 1), tokens, css, deck_js, build))
    # (15) D8 без «математика = текст» (.katex снова на кегле заголовка / потерян факт .mtight 0,7·base)
    mutant_d8 = d8.replace('var(--slide-font-body)', 'var(--slide-font-title)')
    assert mutant_d8 != d8
    assert any('математик' in p or 'var(--slide-font-body)' in p for p in
               vis86_problems(adr47.replace(d8, mutant_d8, 1), tokens, css, deck_js, build))
    # (15б) возврат KaTeX-пола в deck.js и .katex = title в CSS — красные
    mutant_js = deck_js.replace("const floor = name === '--slide-font-title' ? min + 2 * SHRINK_STEP",
                                "const hasKatex = !!canvas.querySelector('.katex');\n"
                                "    const floor = name === '--slide-font-title' && hasKatex ? min * 2 : min", 1)
    assert mutant_js != deck_js
    assert any('KaTeX-пол' in p or 'hasKatex' in p for p in
               vis86_problems(adr47, tokens, css, mutant_js, build))
    mutant_css = css.replace('.deck-canvas .katex { font-size: var(--slide-font-body); }',
                             '.deck-canvas .katex { font-size: var(--slide-font-title); }', 1)
    assert mutant_css != css
    assert vis86_problems(adr47, tokens, mutant_css, deck_js, build)
    # (16) deck.js без stream-фильтра
    mutant_js = deck_js.replace("    if (out.output_type === 'stream') return false;\n", '', 1)
    assert mutant_js != deck_js
    assert any('stream' in p for p in vis86_problems(adr47, tokens, css, mutant_js, build))
    # (17) deck.js без execute_result-фильтра text/plain
    mutant_js = deck_js.replace("    if (out.output_type === 'execute_result') {\n", '', 1)
    assert mutant_js != deck_js
    assert any('execute_result' in p for p in vis86_problems(adr47, tokens, css, mutant_js, build))


def test_vis87_detectors_weakening_is_caught():
    """VIS-87, детекторы (мутанты в памяти): возврат «ревизия 10» в VIS-22 / range(1, 8) / D1–D7 / «ревизия 10» в
    VIS-25 или VIS-73 / снятая проверка VIS-3 в VIS-73 / удалённая функция VIS-1 — красные; исходник чист."""
    vis01 = VIS01.read_text(encoding='utf-8')
    vis09a = VIS09A.read_text(encoding='utf-8')
    vis09b = VIS09B.read_text(encoding='utf-8')
    assert vis87_problems(vis01, vis09a, vis09b) == []
    # (1) подмена пина VIS-22 на чужую ревизию (adr_revision(34) вместо adr_revision(47))
    mutant = vis01.replace('adr_revision(47)', 'adr_revision(34)')
    assert mutant != vis01
    assert any('adr_revision(47)' in p or 'VIS-22' in p for p in vis87_problems(mutant, vis09a, vis09b))
    # (2) range(1, 8) вместо range(1, 9)
    mutant = vis01.replace('for n in range(1, 9):', 'for n in range(1, 8):', 1)
    assert mutant != vis01
    assert any('range(1, 9)' in p for p in vis87_problems(mutant, vis09a, vis09b))
    # (3) D1–D7 вместо D1–D8
    mutant = vis01.replace('D1–D8', 'D1–D7')
    assert mutant != vis01
    assert any('D1–D8' in p for p in vis87_problems(mutant, vis09a, vis09b))
    # (4) VIS-25: подмена пина на чужую ревизию (adr_revision(34) вместо adr_revision(47))
    mutant = vis09a.replace('adr_revision(47)', 'adr_revision(34)')
    assert mutant != vis09a
    assert any('adr_revision(47)' in p or 'VIS-25' in p for p in vis87_problems(vis01, mutant, vis09b))
    # (5) VIS-25: потеряно условие D6 («не возвращаются»)
    mutant = vis09a.replace('не возвращаются', 'возвращаются')
    assert mutant != vis09a
    assert any('не возвращаются' in p for p in vis87_problems(vis01, mutant, vis09b))
    # (6) VIS-73: откат needle на литерал «ревизия 12» вместо adr_revision(47)
    mutant = vis09b.replace("('adr_revision(47)', 'VIS-22 не читает ревизию через _facts.adr_revision(47)')",
                            "('ревизия 12', 'VIS-22 «ревизия 12» не найден')", 1)
    assert mutant != vis09b
    assert any('VIS-73' in p or 'adr_revision(47)' in p
               for p in vis87_problems(vis01, vis09a, mutant))
    # (7) VIS-73: снята проверка VIS-3 (палитра светлой темы)
    mutant = vis09b.replace("assert [list(kv) for kv in tokens['themes']['light'].items()] == fx['light']", "")
    assert mutant != vis09b
    assert any('VIS-3' in p for p in vis87_problems(vis01, vis09a, mutant))
    # (8) удалена функция VIS-1
    mutant = vis01.replace('def test_inv_1_vis1_generated_parts_equal_generator_output():',
                           'def test_inv_1_other():', 1)
    assert mutant != vis01
    assert any('test_inv_1_vis1_generated_parts_equal_generator_output' in p
               for p in vis87_problems(mutant, vis09a, vis09b))
    # (9) дифф VIS-01: ослабление VIS-3 вне разрешённых замен ловится
    base = _show('tests/test_VIS01.py')
    if base is not None:
        assert _vis01_line_change_problems(base, vis01) == []
        old_line = "    assert 'принято' in head.lower() and re.search(r'утвержд', head.lower()) and f'ревизия {__import__(\"_facts\").adr_revision(47)}' in head.lower(), head\n"
        weakened = vis01.replace(old_line, "    assert 'принято' in head.lower(), head\n", 1)
        assert weakened != vis01
        assert _vis01_line_change_problems(base, weakened)
