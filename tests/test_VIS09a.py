"""VIS-09a — тесты инвариантов VIS-25 (спека 09a полна) и VIS-26 (границы 09a: коммиты задачи — только спека/ADR/учёт).

Постановка — specs/VIS-09.md (VIS-25, VIS-26, «Критерии приёмки 09a», «План изменений (09a)»). Задача 09a — продуктовая
спека режима «Слайды» (решение заказчика 2026-12-18: «Вести» отменены, пилот 02 и 16) и правка ADR 0047 D6; реализации
в 09a нет.

VIS-25 (структурный + контентный): specs/VIS-09.md существует; разделы «Зачем», «Решения заказчика (2026-12-18)»,
«Границы», «Факты разведки», «Требуемый результат» (Т.1–Т.7), «Критерии приёмки 09a», «Инварианты», «Математическая
корректность», «План изменений (09a)», «Риски», «Что НЕ делается», «Открытые вопросы»; перечислены инварианты
VIS-25…VIS-37; пилоты PILOTS = {'02', '16'} названы; в Т.1 у 09b–09c указана зависимость от VIS-02; таблица Т.1
заполнена по колонкам «Результат/Файлы/Трудоёмкость/Зависимости/Инварианты» у 09a–09c; «Решения заказчика» перечисляют
пересмотр (в т.ч. «без второго текста», «перевыгонка фигур принимается»); «Вести»-функции не входят в продукт (только в
отрицаниях/«Не входит»); спека согласована с ADR 0047 D6. Детекторы: мутанты в памяти (снять раздел / пилот /
зависимость / пустая трудоёмкость в Т.1 / снятые пункты «Решений» / вернуть «Вести» в «Входит» / испортить ADR D6) →
красный.

VIS-26 (структурный): коммиты задачи 09a — с темой «VIS-09:» / «VIS-09a:», достижимые из замороженного конца
(первый коммит, добавивший tests/test_VIS09a.py; до его появления — последний коммит с темой задачи; переопределение
VIS09A_END), — меняют только разрешённые спекой 09a пути. Формулировка VIS-26 в спеке (`git diff --name-only <база
09a> HEAD` ⊆ …) буквально неприменима: после 09a прошли VIS-02, VIS-02b, VIS-05, VIS-06, VIS-03, VIS-04, VIS-07 и
ADR-ревизии, их env/, figures/, design/ — чужие коммиты; поэтому VIS-26 считает пути по коммитам задачи (каждый коммит
против родителя), а не по диапазону base..HEAD. Расхождение зафиксировано в reports/coder-VIS-09a.md и tests/README.md.

Расхождение с перечнем VIS-26 спеки: в нём нет tests/test_ENV01.py, но этот файл меняет коммит 7fb642d (регистрация
спеки в белом списке ENV-01E) и закрывающий коммит 09a (белый список ENV-01E) — он включён в ALLOWED_RX как учётный
для 09a (то же — в reports/coder-VIS-09a.md и tests/README.md).
"""
import os
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / 'specs' / 'VIS-09.md'
ADR = ROOT / 'docs' / 'decisions' / '0047-visual-language.md'
PILOTS = {'02', '16'}                       # именованный набор пилотов (зеркало спеки; расширение — добавление в набор)
INVARIANT_IDS = [f'VIS-{n}' for n in range(25, 38)]


# ---------------------------------------------------------------- разбор markdown спеки

def _heading_level(line):
    m = re.match(r'^(#{1,6})\s', line)
    return len(m.group(1)) if m else 0


def _section(text, heading_rx, level=2):
    """Текст раздела: от строки, подходящей под heading_rx (уровень <= level), до следующего заголовка уровня <= level;
    None — раздела нет."""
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


def _paragraphs_with_context(text):
    """[(заголовок раздела, абзац)] — абзацы (разделитель — пустая строка); к абзацу добавлен ближайший заголовок
    (для «Что НЕ делается» отрицание задаётся заголовком)."""
    heading, out, buf = '', [], []
    for line in text.splitlines():
        if re.match(r'^#{1,6}\s', line):
            if buf:
                out.append((heading, '\n'.join(buf)))
                buf = []
            heading = line
        elif not line.strip():
            if buf:
                out.append((heading, '\n'.join(buf)))
                buf = []
        else:
            buf.append(line)
    if buf:
        out.append((heading, '\n'.join(buf)))
    return out


SECTIONS = [
    ('Зачем', r'^##\s+Зачем\b'),
    ('Решения заказчика (2026-12-18)', r'^##\s+Решения заказчика \(2026-12-18\)\s*$'),
    ('Границы', r'^##\s+Границы\s*$'),
    ('Факты разведки', r'^##\s+Факты разведки\b'),
    ('Требуемый результат', r'^##\s+Требуемый результат\s*$'),
    ('Критерии приёмки 09a', r'^##\s+Критерии приёмки 09a\s*$'),
    ('Инварианты', r'^##\s+Инварианты\b'),
    ('Математическая корректность', r'^##\s+Математическая корректность\s*$'),
    ('План изменений (09a)', r'^##\s+План изменений \(09a\)\s*$'),
    ('Риски', r'^##\s+Риски\b'),
    ('Что НЕ делается', r'^##\s+Что НЕ делается\s*$'),
    ('Открытые вопросы', r'^##\s+Открытые вопросы\s*$'),
]


def vis25_sections_problems(text):
    """VIS-25 (структурный): все разделы спеки и подразделы Т.1–Т.7 на месте."""
    problems = [f'нет раздела «{name}»' for name, rx in SECTIONS if _section(text, rx) is None]
    for n in range(1, 8):
        if _section(text, rf'^###\s+Т\.{n}\.', level=3) is None:
            problems.append(f'нет подраздела Т.{n} в «Требуемый результат»')
    return problems


def vis25_invariants_problems(text):
    """VIS-25 (структурный): в разделе «Инварианты» перечислены VIS-25…VIS-37 (пункт `- **VIS-N**`)."""
    block = _section(text, r'^##\s+Инварианты\b')
    if block is None:
        return ['нет раздела «Инварианты»']
    return [f'в разделе «Инварианты» не перечислен {inv}'
            for inv in INVARIANT_IDS if not re.search(rf'^\s*-\s+\*\*{re.escape(inv)}\*\*', block, re.M)]


def _pilot_token(p):
    return rf'(?<![\d.]){re.escape(p)}(?![\d.])'


def _names_pilot(text, p):
    """Пилот p назван: в той же строке (до 80 знаков) перед ним — «пилот…/лекци…/ноутбук…»."""
    return re.search(rf'(?:пилот|лекци|ноутбук)\w*[^\n]{{0,80}}{_pilot_token(p)}', text, re.I) is not None


def _pilot_lines(block):
    return [line for line in block.splitlines() if re.search(r'\bпилот', line, re.I)]


def vis25_t1_problems(text):
    """VIS-25 (контентный): Т.1–Т.7; в Т.1 у 09b–09c указана зависимость от VIS-02 (и явный порядок «до VIS-02»);
    таблица Т.1 — колонки «Результат/Файлы/Трудоёмкость/Зависимости/Инварианты» заполнены у 09a–09c (критерий 1);
    пилоты PILOTS названы в Т.1 и в «Решениях заказчика»."""
    problems = []
    t1 = _section(text, r'^###\s+Т\.1\.', level=3)
    if t1 is None:
        return ['нет подраздела Т.1 в «Требуемый результат»']
    row_09b = next((l for l in t1.splitlines() if re.match(r'^\|\s*\*\*09b\*\*', l)), '')
    row_09c = next((l for l in t1.splitlines() if re.match(r'^\|\s*\*\*09c\*\*', l)), '')
    if not row_09b or not row_09c:
        problems.append('в Т.1 нет строк таблицы для 09b/09c')
    table = [l for l in t1.splitlines() if l.startswith('|')]
    columns = ('Результат', 'Файлы', 'Трудоёмкость', 'Зависимости', 'Инварианты')
    if not table:
        problems.append('в Т.1 нет таблицы декомпозиции')
    else:
        header = [c.strip() for c in table[0].strip('|').split('|')]
        for col in columns:
            if col not in header:
                problems.append(f'в таблице Т.1 нет колонки «{col}»')
        if all(col in header for col in columns):
            idx = {col: header.index(col) for col in columns}
            rows = {}
            for line in table[1:]:
                cells = [c.strip() for c in line.strip().strip('|').split('|')]
                m = re.match(r'^\*\*(09[abc])\*\*$', cells[0] if cells else '')
                if m:
                    rows[m.group(1)] = cells
            for part in ('09a', '09b', '09c'):
                cells = rows.get(part)
                if cells is None:
                    problems.append(f'в таблице Т.1 нет строки {part}')
                    continue
                for col in columns:
                    val = cells[idx[col]] if idx[col] < len(cells) else ''
                    if not val or val in ('—', '–', '-'):
                        problems.append(f'в Т.1 у {part} не заполнена колонка «{col}»')
    order = [l for l in t1.splitlines() if l.startswith('Порядок:')]
    order_vis02 = [l for l in order if 'VIS-02' in l and '09b' in l and '09c' in l]
    if 'VIS-02' not in row_09b:
        problems.append('в Т.1 у 09b не указана зависимость от VIS-02')
    if 'VIS-02' not in row_09c and not order_vis02:
        problems.append('в Т.1 у 09c не указана зависимость от VIS-02')
    if not order_vis02:
        problems.append('в Т.1 нет порядка «09a → (ADR 0047, VIS-02) → 09b → 09c»')
    for p in sorted(PILOTS):
        if not any(_names_pilot(line, p) for line in _pilot_lines(t1)):
            problems.append(f'в Т.1 не назван пилот {p}')
    decisions = _section(text, r'^##\s+Решения заказчика \(2026-12-18\)\s*$')
    if decisions is None:
        problems.append('нет раздела «Решения заказчика (2026-12-18)»')
    else:
        for p in sorted(PILOTS):
            if not any(_names_pilot(line, p) for line in _pilot_lines(decisions)):
                problems.append(f'в «Решениях заказчика» не назван пилот {p}')
    if not re.search(r'09b–09c\s+не начинаются до VIS-02', text):
        problems.append('не сказано явно: 09b–09c не начинаются до VIS-02')
    return problems


DECISIONS_RX = r'^##\s+Решения заказчика \(2026-12-18\)\s*$'
DECISION_CHECKS = [
    ('«Вести» отменены', r'«Вести»\s*\**\s*отменены'),
    ('два вида занятия', r'Два вида'),
    ('переключение «Слайды ↔ Чтение»', r'Слайды\s*↔\s*Чтение'),
    ('переключение без перезагрузки', r'без перезагрузки'),
    ('переход «со слайда → в чтение»', r'со слайда\s*(?:»\s*)?→\s*в чтение'),
    ('обратный переход «из чтения → на тот же слайд»', r'из чтения\s*(?:»\s*)?→\s*на тот же слайд'),
    ('переход к ячейке слайда', r'ячейке этого слайда'),
    ('без второго текста', r'без второго текста'),
    ('код на слайдах не показывается', r'код на слайдах не показывается'),
    ('заметок ведущего нет', r'заметок ведущего нет'),
    ('печать/PDF не нужна', r'[Пп]ечать/PDF[^\n]*(?:не надо|не нужн|вне продукта)'),
    ('N = 24 px', r'\bN\s*=\s*24\s*px'),
    ('холст 16:9', r'16:9'),
    ('перевыгонка фигур принимается', r'[Пп]еревыгонк\w*[^\n]*принимает'),
    ('presenter/audience не возвращаются', r'presenter/audience\s+не возвращаются'),
]


def vis25_decisions_problems(text):
    """VIS-25 (контентный): «Решения заказчика (2026-12-18)» перечисляют весь пересмотр продукта."""
    block = _section(text, DECISIONS_RX)
    if block is None:
        return ['нет раздела «Решения заказчика (2026-12-18)»']
    return [f'в «Решениях заказчика» нет пункта «{name}»'
            for name, rx in DECISION_CHECKS if not re.search(rx, block)]


PRODUCT_RX = re.compile(
    r'«Вести»|окн[ао]\s+ведущ|таймер|заметк\w*\s+ведущ|печат|PDF|второй\s+экран|синхронизац', re.I)
NEGATION_RX = re.compile(
    r'отменен|не нужн|не надо|вне продукта|не входит|не делается|\bнет\b|не возвращ|не используется|не появл|'
    r'не трогать|запрещ|не показывается', re.I)


def vis25_product_problems(text):
    """VIS-25 (контентный): «Вести»-функции (окна ведущего, таймер, заметки ведущего, печать/PDF, синхронизация,
    второй экран) не входят в продукт — каждый абзац с ними содержит отрицание (или заголовок «Что НЕ делается»);
    список «Входит» в «Границах» их не упоминает; «Что НЕ делается» их перечисляет."""
    problems = []
    for heading, para in _paragraphs_with_context(text):
        if PRODUCT_RX.search(para) and not NEGATION_RX.search(heading + '\n' + para):
            problems.append(f'«Вести»-функция без отрицания: {para.strip()[:80]}')
    borders = _section(text, r'^##\s+Границы\s*$')
    if borders is None:
        problems.append('нет раздела «Границы»')
    else:
        inc = borders.split('**Входит:**', 1)[1].split('**Не входит', 1)[0] if '**Входит:**' in borders else ''
        if not inc:
            problems.append('в «Границах» нет списка «Входит»')
        hits = PRODUCT_RX.findall(inc)
        if hits:
            problems.append(f'«Вести»-функция в списке «Входит»: {hits}')
    excl = _section(text, r'^##\s+Что НЕ делается\s*$') or ''
    if '«Вести»' not in excl or not all(t in excl for t in ('таймер', 'заметк', 'печат')):
        problems.append('«Что НЕ делается» не перечисляет «Вести»/таймер/заметки ведущего/печать')
    return problems


def vis25_adr_problems(spec_text, adr_text):
    """VIS-25 (контентный): спека ссылается на ADR 0047 D6 и не противоречит ему — ADR 0047 «принято … ревизия 13»,
    D6: «Вести» не возвращаются, режим «Слайды», переключение «Слайды ↔ Чтение», переходы слайд ↔ ячейка,
    presenter/audience скрыты (ENV-20 п. 4, ENV-84, ENV-97); в «Истории ревизий» — строка 6 (2026-12-18, VIS-09)."""
    problems = []
    if not re.search(r'ADR\s*0047', spec_text):
        problems.append('в спеке нет ссылки на ADR 0047')
    if not re.search(r'\bD6\b', spec_text):
        problems.append('в спеке нет ссылки на ADR 0047 D6')
    if not re.search(r'«Вести»\s*\**\s*отменены', spec_text):
        problems.append('в спеке не сказано «Вести» отменены')
    head = '\n'.join(adr_text.splitlines()[:5])
    if 'принято' not in head.lower() or 'ревизия 13' not in head.lower():
        problems.append('ADR 0047 не «принято … ревизия 13» в шапке')
    d6 = _section(adr_text, r'^###\s+D6\b', level=3)
    if d6 is None:
        problems.append('в ADR 0047 нет раздела D6')
    else:
        for term in ('«Вести»', 'не возвращаются', 'Слайды', 'Слайды ↔ Чтение', 'слайд ↔ ячейка',
                     'presenter.html', 'audience.html', 'ENV-20 п. 4', 'ENV-84', 'ENV-97'):
            if term not in d6:
                problems.append(f'в ADR 0047 D6 нет «{term}»')
    hist = _section(adr_text, r'^##\s+История ревизий\s*$')
    if hist is None:
        problems.append('в ADR 0047 нет «Истории ревизий»')
    elif not re.search(r'^\|\s*6\s*\|\s*2026-12-18\s*\|[^\n]*VIS-09', hist, re.M):
        problems.append('в «Истории ревизий» ADR 0047 нет строки 6 (2026-12-18, VIS-09)')
    return problems


def _all_vis25_problems(text):
    return (vis25_sections_problems(text) + vis25_invariants_problems(text) + vis25_t1_problems(text)
            + vis25_decisions_problems(text) + vis25_product_problems(text))


# ---------------------------------------------------------------- VIS-25: тесты и детекторы

def test_vis25_spec_exists_and_sections_complete():
    """VIS-25 (структурный): specs/VIS-09.md существует; есть все разделы и подразделы Т.1–Т.7."""
    assert SPEC.is_file(), f'нет спеки {SPEC.relative_to(ROOT).as_posix()}'
    text = SPEC.read_text(encoding='utf-8')
    problems = vis25_sections_problems(text)
    assert problems == [], problems


def test_vis25_invariants_vis25_to_vis37_listed():
    """VIS-25 (структурный): в разделе «Инварианты» перечислены VIS-25…VIS-37."""
    problems = vis25_invariants_problems(SPEC.read_text(encoding='utf-8'))
    assert problems == [], problems


def test_vis25_t1_t7_decomposition_pilots_and_vis02_dependency():
    """VIS-25 (контентный): Т.1–Т.7; в Т.1 у 09b–09c указана зависимость от VIS-02; таблица Т.1 заполнена по
    колонкам «Результат/Файлы/Трудоёмкость/Зависимости/Инварианты» у 09a–09c; пилоты PILOTS названы в Т.1 и
    «Решениях заказчика»; явно сказано: 09b–09c не начинаются до VIS-02."""
    problems = vis25_t1_problems(SPEC.read_text(encoding='utf-8'))
    assert problems == [], problems


def test_vis25_customer_decisions_listed():
    """VIS-25 (контентный): «Решения заказчика (2026-12-18)» перечисляют весь пересмотр продукта, в т.ч. «без второго
    текста» и «перевыгонка фигур после разметки принимается»."""
    problems = vis25_decisions_problems(SPEC.read_text(encoding='utf-8'))
    assert problems == [], problems


def test_vis25_no_vesti_product_features_are_negated():
    """VIS-25 (контентный): «Вести»-функции не входят в продукт — каждое упоминание отрицается, список «Входит» их не
    содержит, «Что НЕ делается» их перечисляет."""
    problems = vis25_product_problems(SPEC.read_text(encoding='utf-8'))
    assert problems == [], problems


def test_vis25_spec_consistent_with_adr0047_d6():
    """VIS-25 (контентный): спека ссылается на ADR 0047 D6 и согласована с ним (ревизия 13, «Вести» не возвращаются,
    «Слайды» и переключение с чтением, строка 6 истории ревизий)."""
    problems = vis25_adr_problems(SPEC.read_text(encoding='utf-8'), ADR.read_text(encoding='utf-8'))
    assert problems == [], problems


def test_vis25_detector_mutants_section_pilot_dependency_vesti_are_caught():
    """VIS-25, детекторы (мутанты в памяти): снят раздел → красный; удалён пункт 10 «Решения заказчика» (пилот) →
    пилоты не названы; из Т.1 убрана зависимость VIS-02 → красный; в Т.1 у 09a пустая трудоёмкость → красный; из
    «Решений заказчика» сняты «без второго текста»/«перевыгонка принимается» → красный; «Вести»-функция возвращена в
    «Входит» и абзац без отрицания → красный; исходная спека чиста."""
    text = SPEC.read_text(encoding='utf-8')
    assert _all_vis25_problems(text) == []
    # (1) снят раздел «Математическая корректность»
    mutant = re.sub(r'^##\s+Математическая корректность\s*\n', '', text, flags=re.M)
    assert mutant != text
    problems = vis25_sections_problems(mutant)
    assert any('Математическая корректность' in p for p in problems), problems
    # (2) удалён пункт 10 «Решения заказчика» (пилот 02/16)
    decisions = _section(text, DECISIONS_RX)
    mutant_dec = re.sub(r'^10\.\s.*(?:\n(?!(?:\d+\.\s|\s*$)).*)*\n?', '', decisions, flags=re.M)
    assert mutant_dec != decisions and 'Пилот' not in mutant_dec
    problems = vis25_t1_problems(text.replace(decisions, mutant_dec))
    assert any('не назван пилот' in p for p in problems), problems
    # (3) из Т.1 убрана зависимость VIS-02 (строка 09b и порядок)
    t1 = _section(text, r'^###\s+Т\.1\.', level=3)
    mutant_t1 = re.sub(r'^Порядок:.*$', '', t1, flags=re.M).replace('VIS-02', 'VIS-99')
    assert mutant_t1 != t1
    problems = vis25_t1_problems(text.replace(t1, mutant_t1))
    assert any('VIS-02' in p for p in problems), problems
    # (3a) в таблице Т.1 у 09a пустая трудоёмкость (колонки критерия 1)
    mutant_t1 = t1.replace('| S |', '| — |', 1)
    assert mutant_t1 != t1
    problems = vis25_t1_problems(text.replace(t1, mutant_t1))
    assert any('Трудоёмкость' in p for p in problems), problems
    # (3b) из «Решений заказчика» сняты «без второго текста» и «перевыгонка фигур принимается»
    decisions = _section(text, DECISIONS_RX)
    mutant_dec = decisions.replace('без второго текста; ', '').replace('принимается', 'отклоняется')
    assert mutant_dec != decisions and 'без второго текста' not in mutant_dec
    problems = vis25_decisions_problems(text.replace(decisions, mutant_dec))
    assert any('без второго текста' in p for p in problems), problems
    assert any('перевыгонка' in p for p in problems), problems
    # (4) «Вести»-функция возвращена в список «Входит»
    borders = _section(text, r'^##\s+Границы\s*$')
    mutant_borders = borders.replace('**Входит:**\n', '**Входит:**\n- таймер ведущего (вернуть «Вести»);\n', 1)
    assert mutant_borders != borders
    problems = vis25_product_problems(text.replace(borders, mutant_borders))
    assert any('Входит' in p for p in problems), problems
    # (5) абзац с «Вести»-функцией без отрицания
    mutant = text.replace('## Открытые вопросы\n', '## Открытые вопросы\n\nТаймер ведущего входит в продукт.\n')
    problems = vis25_product_problems(mutant)
    assert any('без отрицания' in p for p in problems), problems


def test_vis25_detector_mutants_adr_d6_are_caught():
    """VIS-25, детектор ADR: D6 без «не возвращаются» → красный; удалена строка 6 истории ревизий → красный;
    спека без ссылки на ADR 0047 → красный; исходные файлы чисты."""
    text, adr = SPEC.read_text(encoding='utf-8'), ADR.read_text(encoding='utf-8')
    assert vis25_adr_problems(text, adr) == []
    mutant = adr.replace('не возвращаются', 'возвращаются')
    assert mutant != adr
    problems = vis25_adr_problems(text, mutant)
    assert any('не возвращаются' in p for p in problems), problems
    mutant = re.sub(r'^\|\s*6\s*\|[^\n]*\n', '', adr, flags=re.M)
    assert mutant != adr
    problems = vis25_adr_problems(text, mutant)
    assert any('строки 6' in p for p in problems), problems
    problems = vis25_adr_problems(text.replace('ADR 0047', 'ADR 9999'), adr)
    assert any('ADR 0047' in p for p in problems), problems


# ---------------------------------------------------------------- VIS-26: границы коммитов задачи 09a
def _git(*args, cwd=ROOT):
    """stdout команды git (байты) или None, если git/объект недоступны; cwd — каталог репозитория (синтетические
    истории детекторов — во временном каталоге)."""
    try:
        r = subprocess.run(['git', '-c', 'core.quotepath=off', *args], cwd=cwd, capture_output=True,
                           stdin=subprocess.DEVNULL)
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


TOPIC_RX = re.compile(r'^VIS-09a?:')      # тема коммитов задачи 09a: «VIS-09:» / «VIS-09a:»
CLOSING_PATH = 'tests/test_VIS09a.py'     # файл закрывающего коммита 09a (по нему определяется замороженный конец)
# «Разрешённые пути» 09a (specs/VIS-09.md, VIS-26; «План изменений (09a)»). tests/test_ENV01.py — белый список ENV-01E:
# его меняет и коммит 7fb642d, и закрывающий коммит 09a (в перечне VIS-26 спеки его нет — расхождение в отчёте).
ALLOWED_RX = [
    r'^specs/VIS-09\.md$',
    r'^docs/decisions/0047-visual-language\.md$',
    r'^docs/decisions/0034-.*\.md$',
    r'^tests/test_VIS09a\.py$',
    r'^tests/test_ENV01\.py$',
    r'^tests/README\.md$',
    r'^docs/PROGRESS\.md$',
    r'^IMPROVEMENT-BACKLOG\.md$',
    r'^reports/(coder|tester|reviewer)-VIS-09a\.md$',
    r'^reports/cycles/VIS-09a-.*\.json$',
]
# «Не входит» (specs/VIS-09.md, «Границы»): реализация (ноутбуки, env/, figures/, design/, site/, course_viz/),
# посторонние тесты и ADR — любой такой путь в коммитах 09a — нарушение.
FORBIDDEN_RX = [
    r'\.ipynb$',
    r'^1\. Дизайн и анализ экспериментов/',
    r'^env/',
    r'^figures/',
    r'^design/',
    r'^site/',
    r'^course_viz/',
    r'^tests/(?!test_VIS09a\.py$|test_ENV01\.py$|README\.md$)',
    r'^docs/decisions/(?!0047-visual-language\.md$|0034-)',
]


def outside_allowed(paths):
    """Пути вне «Разрешённых путей» 09a (ALLOWED_RX) — тело VIS-26."""
    return [p for p in paths if not any(re.match(rx, p) for rx in ALLOWED_RX)]


def in_forbidden(paths):
    """Пути, совпавшие с «Не входит» (FORBIDDEN_RX), — вторая половина тела VIS-26."""
    return [p for p in paths if any(re.search(rx, p) for rx in FORBIDDEN_RX)]


def _closing_commit(cwd=ROOT):
    """Первый коммит, добавивший tests/test_VIS09a.py (закрывающий коммит 09a), по хешу; None — ещё не закоммичен."""
    out = _git('log', '--format=%H', '--diff-filter=A', '--reverse', '--', CLOSING_PATH, cwd=cwd)
    if out is None:
        return None
    shas = [s.strip() for s in out.decode('ascii', 'replace').splitlines() if s.strip()]
    return shas[0] if shas else None


def vis09a_end(cwd=ROOT, environ=None):
    """Полный хеш замороженного конца 09a (не HEAD: HEAD двигается задачами 09b–09c): env VIS09A_END (через
    rev-parse; объекта нет — None); иначе первый коммит, добавивший tests/test_VIS09a.py; до его появления — последний
    коммит с темой «VIS-09:»/«VIS-09a:» (fff3bae). Коммитов задачи нет — None."""
    environ = os.environ if environ is None else environ
    override = environ.get('VIS09A_END')
    if override:
        out = _git('rev-parse', '--verify', '--end-of-options', f'{override}^{{commit}}', cwd=cwd)
        return out.decode('ascii').strip() if out else None
    closing = _closing_commit(cwd)
    if closing:
        return closing
    out = _git('log', '--format=%H', '-1', '--extended-regexp', f'--grep={TOPIC_RX.pattern}', cwd=cwd)
    if out is None:
        return None
    shas = [s.strip() for s in out.decode('ascii', 'replace').splitlines() if s.strip()]
    return shas[0] if shas else None


def vis09a_commits(end, cwd=ROOT):
    """[(sha, subject)] — коммиты задачи 09a, достижимые из end (не из HEAD): тема ^VIS-09: / ^VIS-09a:; замороженный
    конец входит в проверку всегда. Посторонние коммиты (VIS-02, VIS-05, VIS-07, VIS-09b …) не входят."""
    out = _git('log', '--format=%H%x1f%s', end, cwd=cwd)
    if out is None:
        return None
    items = []
    for line in out.decode('utf-8', 'replace').splitlines():
        if '\x1f' not in line:
            continue
        sha, subject = line.split('\x1f', 1)
        if TOPIC_RX.match(subject):
            items.append((sha, subject))
    if not any(sha == end for sha, _ in items):
        subject = _git('log', '-1', '--format=%s', end, cwd=cwd)
        if subject is not None:
            items.append((end, subject.decode('utf-8', 'replace').strip()))
    return items


def commit_changed_paths(sha, cwd=ROOT):
    """Пути, изменённые коммитом sha (git diff --name-only sha^ sha); None — объекта нет."""
    out = _git('diff', '--name-only', f'{sha}^', sha, cwd=cwd)
    if out is None:
        return None
    return [p for p in out.decode('utf-8', 'replace').splitlines() if p]


def vis09a_changed_paths(end, cwd=ROOT):
    """(коммиты задачи 09a, объединение их путей) для коммитов, достижимых из end; None — нет git-объектов."""
    commits = vis09a_commits(end, cwd)
    if commits is None:
        return None, None
    paths = []
    for sha, _ in commits:
        changed = commit_changed_paths(sha, cwd)
        if changed is None:
            return commits, None
        paths += changed
    return commits, paths


def test_vis26_task_commits_within_allowed_paths():
    """VIS-26: коммиты задачи 09a (тема «VIS-09:»/«VIS-09a:», достижимые из замороженного конца — первый коммит с
    tests/test_VIS09a.py, а до него последний коммит задачи; не HEAD) меняют только разрешённые спекой 09a пути;
    путей из «Не входит» (ноутбуки, env/, figures/, design/ …) нет."""
    end = vis09a_end()
    override = bool(os.environ.get('VIS09A_END'))
    if end is None:
        if override:
            pytest.fail(f'VIS09A_END={os.environ["VIS09A_END"]!r}: нет такого коммита')
        pytest.skip('нет коммитов «VIS-09:»/«VIS-09a:» и закрывающего коммита 09a — границы 09a пусты')
    commits, paths = vis09a_changed_paths(end)
    if commits is None:
        pytest.skip(f'нет git-объектов до {end} (границы коммитов 09a)')
    if paths is None:
        pytest.fail(f'не удалось прочитать изменённые пути коммитов задачи 09a до {end}')
    shas = {sha[:7] for sha, _ in commits}
    assert {'7fb642d', 'fff3bae'} <= shas, f'в коммитах задачи 09a нет 7fb642d/fff3bae: {sorted(shas)}'
    subjects = [s for _, s in commits]
    assert any(s.startswith('VIS-09:') for s in subjects) and any(s.startswith('VIS-09a:') for s in subjects), subjects
    outside, forbidden = outside_allowed(paths), in_forbidden(paths)
    print(f'\n[info] VIS-26: конец {end[:7]}; коммитов 09a: {len(commits)}; путей: {len(set(paths))}; '
          f'вне списка {outside}; запрещено {forbidden}')
    assert outside == [], f'коммиты 09a меняют пути вне разрешённых спекой 09a: {outside}'
    assert forbidden == [], f'в коммитах 09a пути из «Не входит»: {forbidden}'


def test_vis26_detector_path_after_end_ignored_mutant_in_task_commit_caught(tmp_path):
    """VIS-26, детектор на синтетической истории: конец — первый коммит с tests/test_VIS09a.py (не HEAD); путь,
    изменённый после конца (VIS-09b: env/js/deck.js; чужая задача VIS-05: figures/…), в проверку не попадает, хотя
    при диффе до HEAD он бы был (дефект «до HEAD» воспроизведён); мутант — реализация (env/js/deck.js, ноутбук)
    внутри коммита темы VIS-09a — ловится outside_allowed и in_forbidden; VIS09A_END переопределяет конец (короткий
    хеш → полный; несуществующий → None, не skip)."""
    nb = '1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb'
    repo, shas = _synthetic_repo(tmp_path / 'clean', [
        ('base', ['README.md']),
        ('VIS-09a: спека', ['specs/VIS-09.md', 'IMPROVEMENT-BACKLOG.md', 'tests/test_ENV01.py']),
        ('VIS-09: пересмотр', ['specs/VIS-09.md', 'docs/decisions/0047-visual-language.md', 'docs/PROGRESS.md']),
        ('VIS-09a: тесты и отчёт', ['tests/test_VIS09a.py', 'tests/README.md', 'tests/test_ENV01.py',
                                    'reports/coder-VIS-09a.md']),
        ('VIS-09b: реализация', ['env/js/deck.js', 'env/build.py']),
        ('VIS-05: чужая задача', ['figures/l02/manifest.json']),
    ])
    base, spec_c, closing = shas[0], shas[1], shas[3]
    assert vis09a_end(cwd=repo, environ={}) == closing, 'конец — не первый коммит с tests/test_VIS09a.py'
    commits, paths = vis09a_changed_paths(closing, cwd=repo)
    subjects = [s for _, s in commits]
    assert not any(s.startswith(('VIS-09b:', 'VIS-05:')) for s in subjects), subjects
    assert set(paths) == {'specs/VIS-09.md', 'IMPROVEMENT-BACKLOG.md', 'tests/test_ENV01.py', 'docs/PROGRESS.md',
                          'docs/decisions/0047-visual-language.md', 'tests/test_VIS09a.py', 'tests/README.md',
                          'reports/coder-VIS-09a.md'}, paths
    assert outside_allowed(paths) == [] and in_forbidden(paths) == []
    head = _git('diff', '--name-only', base, 'HEAD', cwd=repo).decode('utf-8').splitlines()
    assert 'env/js/deck.js' in head and 'figures/l02/manifest.json' in head, head     # дефект «до HEAD» воспроизведён
    assert 'env/js/deck.js' in outside_allowed(head) and 'env/js/deck.js' in in_forbidden(head)
    assert vis09a_end(cwd=repo, environ={'VIS09A_END': spec_c[:7]}) == spec_c, 'короткий VIS09A_END → полный хеш'
    assert vis09a_end(cwd=repo, environ={'VIS09A_END': '0' * 40}) is None
    # мутант: реализация в коммите задачи 09a (внутри замороженного конца)
    repo, shas = _synthetic_repo(tmp_path / 'mutant', [
        ('base', ['README.md']),
        ('VIS-09a: реализация в 09a', ['env/js/deck.js', 'env/build.py', nb, 'tests/test_VIS09a.py']),
        ('VIS-09b: позже', ['tests/conftest.py']),
    ])
    mutant = shas[1]
    end = vis09a_end(cwd=repo, environ={})
    assert end == mutant, 'конец не заморожен закрывающим коммитом'
    _, caught = vis09a_changed_paths(end, cwd=repo)
    assert 'env/js/deck.js' in caught and 'env/build.py' in caught and nb in caught, caught
    assert 'tests/conftest.py' not in caught                                    # после конца — игнорируется
    assert 'env/js/deck.js' in outside_allowed(caught) and 'env/js/deck.js' in in_forbidden(caught)
    assert nb in outside_allowed(caught) and nb in in_forbidden(caught)
    # пути «Не входит» — нарушение; пути «Разрешённых» — нет
    for rel in ('env/js/deck.js', 'env/build.py', 'figures/l02/manifest.json', 'figures/l02/c1-light.svg',
                'design/tokens.json', 'design/build_tokens.py', 'site/build_site.py', 'course_viz/charts.py',
                nb, 'tests/test_VIS01.py', 'docs/decisions/0046-reader-repository.md'):
        assert outside_allowed([rel]) == [rel] and in_forbidden([rel]) == [rel], rel
    for rel in ('specs/VIS-09.md', 'docs/decisions/0047-visual-language.md', 'docs/decisions/0034-lecture-environment.md',
                'tests/test_VIS09a.py', 'tests/test_ENV01.py', 'tests/README.md', 'docs/PROGRESS.md',
                'IMPROVEMENT-BACKLOG.md', 'reports/coder-VIS-09a.md', 'reports/tester-VIS-09a.md',
                'reports/reviewer-VIS-09a.md', 'reports/cycles/VIS-09a-round-1.json'):
        assert outside_allowed([rel]) == [] and in_forbidden([rel]) == [], rel


def _synthetic_repo(tmp_path, commits):
    """Синтетическая история для детектора границ (во временном каталоге): commits — [(сообщение, [пути])], каждый
    коммит пишет в каждый путь строку «сообщение». Возвращает (каталог, [sha] в порядке создания); без git — skip,
    коммит не создан — fail (детектор не должен молча проходить)."""
    repo = tmp_path / 'repo'
    repo.mkdir(parents=True)
    if _git('init', '-q', cwd=repo) is None:
        pytest.skip('в окружении нет git: синтетическая история для детектора невозможна')
    shas = []
    for msg, rels in commits:
        for rel in rels:
            p = repo / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(msg + '\n', encoding='utf-8')
        assert _git('add', '-A', cwd=repo) is not None, msg
        assert _git('-c', 'user.name=vis09a', '-c', 'user.email=vis09a@example.com', 'commit', '-q', '-m', msg,
                    cwd=repo) is not None, f'коммит «{msg}» не создан'
        sha = _git('rev-parse', 'HEAD', cwd=repo)
        assert sha is not None, msg
        shas.append(sha.decode('ascii').strip())
    assert len(set(shas)) == len(shas)
    return repo, shas
