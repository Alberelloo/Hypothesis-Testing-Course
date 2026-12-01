# Тест-отчёт B10a

Коммит задачи: `01e9d55` (родитель BASE = `ac7bd54`). Тесты: `tests/test_B10a.py` (не закоммичен).

## Сводка
- Инвариантов в спеке: 6 (INV-1…INV-6)
- Покрыто тестами: 6 из 6 (каждый INV — минимум один тест). Всего 36 тестов: 19 привязаны к INV-1…INV-6, 17 сверх INV (литеральные замены из таблиц спеки, требования C-HIER, граница коммита, самопроверки детекторов).
- Файл `tests/test_B10a.py`: прошло / упало: **36 / 0**
- Регресс `pytest tests/ -q -m "not slow"`: **904 прошло / 1 упал / 2 пропущено / 9 не выбрано** (≈108 с)
- Упавший тест: `tests/test_B06a.py::test_inv_4_code_cells_untouched_except_01a` (старый тест, см. «Падения»)
- Вердикт тестера: **SOME_FAIL** по регрессу. Все 6 инвариантов B10a подтверждены тестами (PASS); общий прогон красный из-за одного старого теста, который фиксирует число ячеек 02 = 96. Причина очевидна: B10a законно добавляет одну ячейку (C-HIER), 96 → 97. Правка тестов не делалась (по указанию: не чинить курс; тесты B06a не трогались).

## Соответствие INV → тест

| INV | Формулировка (кратко) | Тесты | Статус |
|---|---|---|---|
| INV-1 | ячеек HEAD = BASE + 1; без C-HIER попарно совпадает с BASE по cell_type; code побайтно; markdown различаются ровно у 5 якорных; C-HIER сразу после C-RCT | `test_inv_1_commit_parent_is_base_and_cell_count_plus_one`, `test_inv_1_cells_equal_base_except_five_markdown_and_c_hier` | PASS |
| INV-2 | C-HIER = `<details><summary>Справка: иерархия доказательности…`, конец `</details>`, содержит Guyatt, Oxford/Оксфорд, GRADE, строку рисунка; строка рисунка байт в байт с BASE; `иерархия.png` только в C-HIER | `test_inv_2_c_hier_is_details_block_with_required_parts`, `test_inv_2_figure_line_byte_equal_to_base_c_rct_and_unique_in_notebook` | PASS |
| INV-3 | вне details в markdown нет стоп-листа, кроме одного `ослеплени` в C-RCT; `медицин` ≤ 2 и только в ячейке «Ошибку первого рода» | `test_inv_3_stop_list_absent_outside_details_except_one_ослеплени_in_c_rct`, `test_inv_3_medicine_word_at_most_twice_only_in_first_error_cell`, `test_inv_3_stop_list_detector_finds_hits_on_base` (самопроверка) | PASS |
| INV-4 | C-GOAL: `0.5 п.п.`, `±1%`, нет вакцин/дженерик/Фарма; C-DIR: `среднюю выручку на пользователя`; C-LIM: нет терапевтическ и «производителями лекарств», есть «Внутри компании»; C-RCT: «Аналитики при этом», «до запуска», нет GRADE/Guyatt/Оксфорд; C-STRAT: «основная метрика», нет пациент/выживаемост | 5 тестов `test_inv_4_c_*` | PASS |
| INV-5 | ADR 0009 раздел B10a с V_before, V_after, h'; V пересчитан по определению на BASE и TIP (допуск 0); h' по формуле; паспорт 02, строка курса, I.02 = h'; «Объём» и «Итог» = суммы таблиц | `test_inv_5_adr_numbers_equal_recomputed_v_on_base_and_tip`, `test_inv_5_h_prime_equals_rule_and_base_hours`, `test_inv_5_passport_course_readme_plan_equal_h_prime`, `test_inv_5_objem_and_itog_equal_table_sums`, `test_inv_5_adr_created_by_task_not_in_base` | PASS |
| INV-6 | README 02: «почему рандомизация даёт причинный вывод»; в «Цели занятия» нет «иерархии доказательности» | `test_inv_6_readme_02_goal_rationale_and_no_hierarchy_in_goals`, `test_inv_6_detector_selfcheck_on_base` | PASS |

Сверх INV (границы спеки и требования раздела «Требуемый результат»): `test_inv_2_c_hier_layout_blank_lines_and_disclaimer`, `test_inv_2_c_hier_contains_base_text_verbatim`, 13 параметризованных `test_inv_4_table_literal_replacements_present[...]`, `test_inv_4_c_lim_clauses_1_3_applied_and_4_6_unchanged`, `test_boundary_commit_files_allowed_and_notebook_not_reserialized`.

## Независимая проверка чисел ADR 0009
Тестер пересчитал V по определению ADR (сначала вырезать `<details>…</details>`, затем `data:image/…;base64,…)`): V_before (ac7bd54) = **670083**, V_after (01e9d55) = **668211**; h' = round_{0.25}(3.75·668211/670083) = 3.75. Совпадает с ADR 0009 и кодером. Самопроверка: подсчёт без вычитания details дал бы двойное вычитание рисунка в C-HIER (582176), поэтому порядок «сначала details, потом картинки» в тесте зафиксирован.

## Код тестов

Полный файл `tests/test_B10a.py` (код тестов; перечень см. выше):

```python
"""Тесты B10a: лекция 02 — медицинская треть в продуктовый текст, иерархия доказательности в <details>.

Инварианты INV-1…INV-6 из specs/B10a.md (раздел «Инварианты для тестов»).
- «Что изменила задача» — по коммитам с темой «B10a:» относительно их родителей (tests/README.md, решение
  формана по B04). База BASE = родитель первого коммита «B10a:» (ожидаемо ac7bd54).
- Состояние корпуса — на коммите задачи TIP (по умолчанию 01e9d55; переопределяется переменной B10A_TIP).
- Ноутбуки и файлы читаются через `git show <rev>:<path>`, парсинг через json (без nbformat).
"""
import json
import os
import re
import subprocess
from fractions import Fraction
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TIP = os.environ.get("B10A_TIP", "01e9d55")
COURSE_DIR = "1. Дизайн и анализ экспериментов"
LEC02_DIR = f"{COURSE_DIR}/02. Введение в тестирование гипотез и дизайн AB"
NB_REL = f"{LEC02_DIR}/lecture.ipynb"
README02_REL = f"{LEC02_DIR}/README.md"
COURSE_README_REL = f"{COURSE_DIR}/README.md"
PLAN_REL = "PLAN.md"
ADR_REL = "docs/decisions/0009-hours-recompute-b10.md"

# Якоря из таблицы «Требуемый результат» (подстроки исходного source в BASE).
ANCHORS = {
    "C-RCT": "Концепция тестирования и уровни доказательности РКИ",
    "C-LIM": "**Ограничения на практике**",
    "C-GOAL": "Superiority Tests (тест на превосходство)",
    "C-DIR": "Односторонние тесты (One-sided)",
    "C-STRAT": "Фиксированный План (Fixed-Horizon Design)",
}
RCT_NEW_TITLE = "**Рандомизированный эксперимент и почему ему можно верить**"
HIER_MARK = "<summary>Справка: иерархия доказательности"
HIER_FIG_PREFIX = "![иерархия.png](data:image/png;base64,"
ERR1_ANCHOR = "**Ошибку первого рода**"
STOP_RE = re.compile(
    r"пациент|препарат|вакцин|плацебо|лекарств|дженерик|клиническ|клинически|фарма|терапевтическ"
    r"|антител|мм рт|выживаемост|регулятор|\bдоз[аыуе]?\b|ослеплени",
    re.IGNORECASE,
)
DETAILS_RE = re.compile(r"<details>.*?</details>", re.S)
IMG_RE = re.compile(r"data:image/[^)]*?;base64,[^)]*\)")


# ---------- общий доступ к git и ноутбуку ----------

def git(*args):
    r = subprocess.run(
        ["git", "-c", "core.quotepath=off", *args],
        cwd=str(ROOT), capture_output=True, encoding="utf-8", check=True,
    )
    return r.stdout


def git_show(rev, relpath):
    return git("show", f"{rev}:{relpath}")


def cell_src(cell):
    src = cell.get("source", "")
    return "".join(src) if isinstance(src, list) else src


def nb_cells(rev):
    return json.loads(git_show(rev, NB_REL))["cells"]


def b10a_commits():
    """Коммиты с темой «B10a:» достижимые из TIP, от старого к новому: [(sha, subject)]."""
    out = []
    for line in git("log", "--reverse", "--format=%H%x09%s", TIP).splitlines():
        sha, subject = line.split("\t", 1)
        if subject.startswith("B10a:"):
            out.append((sha, subject))
    return out


def base_rev():
    commits = b10a_commits()
    assert commits, "нет коммитов с темой «B10a:»"
    parent = git("rev-parse", f"{commits[0][0]}^").strip()
    return parent


BASE = base_rev()
BASE_CELLS = nb_cells(BASE)
TIP_CELLS = nb_cells(TIP)


def find_one(cells, anchor):
    """Индекс единственной markdown-ячейки, содержащей якорь."""
    idx = [i for i, c in enumerate(cells) if c.get("cell_type") == "markdown" and anchor in cell_src(c)]
    assert len(idx) == 1, f"якорь {anchor!r}: найдено ячеек {idx}"
    return idx[0]


def strip_details(text):
    return DETAILS_RE.sub("", text)


def lecture_volume(cells):
    """V по ADR 0009: сумма длин source; сначала вырезаем <details>…</details>, затем data:image/…;base64,…)."""
    total = 0
    for c in cells:
        t = strip_details(cell_src(c))
        total += len(IMG_RE.sub("", t))
    return total


def hier_cell_index(cells):
    idx = [i for i, c in enumerate(cells) if HIER_MARK in cell_src(c)]
    assert len(idx) == 1, f"ячеек со справкой-иерархией: {idx}"
    return idx[0]


# ---------- INV-1: структура и неизменность кода и прочих ячеек ----------

def test_inv_1_commit_parent_is_base_and_cell_count_plus_one():
    commits = b10a_commits()
    assert len(commits) == 1, f"коммитов «B10a:»: {len(commits)} — тест рассчитан на один коммит задачи"
    assert BASE == "ac7bd540ecdb792f5c0b76fed18acb1679431b39", BASE
    assert len(TIP_CELLS) == len(BASE_CELLS) + 1, (len(TIP_CELLS), len(BASE_CELLS))


def test_inv_1_cells_equal_base_except_five_markdown_and_c_hier():
    rct_base = find_one(BASE_CELLS, ANCHORS["C-RCT"])
    h = hier_cell_index(TIP_CELLS)
    # C-HIER сразу после C-RCT (в HEAD C-RCT стоит на индексе rct_base)
    assert h == rct_base + 1, f"C-HIER на {h}, C-RCT на {rct_base}"
    assert TIP_CELLS[rct_base]["cell_type"] == "markdown"
    assert RCT_NEW_TITLE in cell_src(TIP_CELLS[rct_base]), "на месте C-RCT нет нового заголовка"

    rest = TIP_CELLS[:h] + TIP_CELLS[h + 1:]
    assert len(rest) == len(BASE_CELLS)
    expected_changed = {find_one(BASE_CELLS, a) for a in ANCHORS.values()}
    assert len(expected_changed) == 5

    changed = set()
    for i, (b, t) in enumerate(zip(BASE_CELLS, rest)):
        assert b["cell_type"] == t["cell_type"], f"ячейка {i}: тип {b['cell_type']} → {t['cell_type']}"
        if b["cell_type"] == "code":
            # code-ячейки: побайтно как у родителя (source, outputs, execution_count, metadata)
            assert json.dumps(b, ensure_ascii=False, sort_keys=True) == json.dumps(
                t, ensure_ascii=False, sort_keys=True
            ), f"code-ячейка {i} изменена"
            assert cell_src(b) == cell_src(t)
            assert b.get("outputs") == t.get("outputs"), f"outputs code-ячейки {i} изменены"
        elif cell_src(b) != cell_src(t):
            changed.add(i)
    assert changed == expected_changed, (
        f"изменённые markdown (base idx): {sorted(changed)}, ожидались {sorted(expected_changed)}"
    )



# ---------- INV-2: справка в одной ячейке, структура <details>, рисунок байт в байт ----------

def test_inv_2_c_hier_is_details_block_with_required_parts():
    hier = cell_src(TIP_CELLS[hier_cell_index(TIP_CELLS)])
    assert hier.startswith("<details><summary>Справка: иерархия доказательности"), hier[:120]
    assert hier.rstrip().endswith("</details>"), hier[-80:]
    assert "Guyatt" in hier
    assert ("Oxford" in hier) or ("Оксфорд" in hier)
    assert "GRADE" in hier
    assert HIER_FIG_PREFIX in hier


def test_inv_2_figure_line_byte_equal_to_base_c_rct_and_unique_in_notebook():
    rct_base = cell_src(BASE_CELLS[find_one(BASE_CELLS, ANCHORS["C-RCT"])])
    base_fig = [ln for ln in rct_base.splitlines() if ln.startswith(HIER_FIG_PREFIX)]
    assert len(base_fig) == 1, f"в BASE C-RCT строк рисунка: {len(base_fig)}"
    hier = cell_src(TIP_CELLS[hier_cell_index(TIP_CELLS)])
    hier_fig = [ln for ln in hier.splitlines() if ln.startswith(HIER_FIG_PREFIX)]
    assert hier_fig == base_fig, "строка рисунка в C-HIER не совпадает байт в байт с BASE"
    cells_with_fig = [i for i, c in enumerate(TIP_CELLS) if "иерархия.png" in cell_src(c)]
    assert cells_with_fig == [hier_cell_index(TIP_CELLS)], cells_with_fig


def test_inv_2_c_hier_layout_blank_lines_and_disclaimer():
    """Требование C-HIER (раздел «Требуемый результат»): пустая строка после </summary>, пометка о непроверенности."""
    hier = cell_src(TIP_CELLS[hier_cell_index(TIP_CELLS)])
    assert "</summary>\n\n" in hier
    assert "\n\n</details>" in hier
    assert "Внешние классификации приведены по источникам из README; в курсе не проверяются." in hier


def test_inv_2_c_hier_contains_base_text_verbatim():
    """Сверх INV-2: «перенесённые без изменения текста» — абзац об иерархии, фраза об ослеплении, список."""
    base_rct = cell_src(BASE_CELLS[find_one(BASE_CELLS, ANCHORS["C-RCT"])])
    hier = cell_src(TIP_CELLS[hier_cell_index(TIP_CELLS)])
    must = [
        "В основе любого научного исследования, особенно в медицине, лежит понятие **иерархии доказательности**",
        "В клинических исследованиях к этому добавляется **ослепление (blinding)**, когда участники, исследователи и аналитики не знают, к какой группе отнесены те или иные испытуемые, что снижает другие формы предвзятости.",
        "В различных иерархиях доказательности РКИ и их систематические обзоры занимают наивысшие позиции:",
        "*   Согласно **Guyatt и Sackett (1995)**",
        "*   **Оксфордский центр доказательной медицины (2009, 2011)**",
        "*   Подход **GRADE (Grading of Recommendations Assessment, Development and Evaluation)**",
    ]
    for frag in must:
        assert frag in base_rct, f"фрагмент не найден в BASE C-RCT (проверка теста): {frag[:60]}"
        assert frag in hier, f"фрагмент не перенесён в C-HIER: {frag[:60]}"
    assert "В A/B-тестировании это также реализуется" not in hier


# ---------- INV-3: стоп-лист вне details ----------

def markdown_outside_details(cells):
    for i, c in enumerate(cells):
        if c.get("cell_type") == "markdown":
            yield i, strip_details(cell_src(c))


def test_inv_3_stop_list_absent_outside_details_except_one_ослеплени_in_c_rct():
    hits = []
    for i, text in markdown_outside_details(TIP_CELLS):
        for m in STOP_RE.finditer(text):
            hits.append((i, m.group(0).lower()))
    rct_idx = find_one(TIP_CELLS, RCT_NEW_TITLE)
    assert hits == [(rct_idx, "ослеплени")], f"совпадения стоп-листа вне details: {hits}"


def test_inv_3_medicine_word_at_most_twice_only_in_first_error_cell():
    err_idx = find_one(TIP_CELLS, ERR1_ANCHOR)
    hits = []
    for i, text in markdown_outside_details(TIP_CELLS):
        for _ in re.finditer(r"медицин", text, re.IGNORECASE):
            hits.append(i)
    assert len(hits) <= 2, f"«медицин» вне details: {hits}"
    assert all(i == err_idx for i in hits), f"«медицин» вне ячейки ошибок I рода: {hits}, ожидалось {err_idx}"


def test_inv_3_stop_list_detector_finds_hits_on_base():
    """Самопроверка детектора: на BASE стоп-лист срабатывает (иначе тест выше ничего не доказывает)."""
    hits = 0
    for _, text in markdown_outside_details(BASE_CELLS):
        hits += len(STOP_RE.findall(text))
    assert hits > 10, hits


# ---------- INV-4: конкретные замены ----------

def _tip(anchor_key):
    if anchor_key == "C-RCT":
        return cell_src(TIP_CELLS[find_one(TIP_CELLS, RCT_NEW_TITLE)])
    return cell_src(TIP_CELLS[find_one(TIP_CELLS, ANCHORS[anchor_key])])


def test_inv_4_c_goal_numbers_and_removed_examples():
    t = _tip("C-GOAL")
    assert "0.5 п.п." in t
    assert "±1%" in t
    for bad in ["вакцин", "дженерик", "Фарма"]:
        assert not re.search(bad, t, re.IGNORECASE), bad


def test_inv_4_c_dir_mean_revenue_per_user():
    assert "среднюю выручку на пользователя" in _tip("C-DIR")


def test_inv_4_c_lim_no_therapeutic_and_internal_company_note():
    t = _tip("C-LIM")
    assert not re.search("терапевтическ", t, re.IGNORECASE)
    assert "производителями лекарств" not in t
    assert "Внутри компании" in t


def test_inv_4_c_rct_product_wording_and_no_external_classifications():
    t = _tip("C-RCT")
    assert "Аналитики при этом" in t
    assert "до запуска" in t
    for bad in ["GRADE", "Guyatt", "Оксфорд"]:
        assert not re.search(bad, t, re.IGNORECASE), bad


def test_inv_4_c_strat_main_metric_and_no_patients_or_survival():
    t = _tip("C-STRAT")
    assert "основная метрика" in t
    assert not re.search("пациент", t, re.IGNORECASE)
    assert not re.search("выживаемост", t, re.IGNORECASE)


# Сверх INV-4: литеральные замены из таблиц спеки (критерий приёмки 2: «все замены из таблиц выполнены»).
LITERAL_REPLACEMENTS = [
    ("C-GOAL", "(алгоритм, дизайн, цена)"),
    ("C-GOAL", "* Новый платёжный провайдер: конверсия в успешную оплату не хуже текущей более чем на $\\delta$ = 0.5 п.п. (абсолютная разность долей)."),
    ("C-GOAL", "* Два способа подсчёта заказов (по клиентским и по серверным событиям): дневные значения должны совпадать в пределах ±1% (относительная разность)."),
    ("C-GOAL", "практически (бизнес-) значимого"),
    ("C-DIR", "1. Проверка, что новая версия выдачи повышает среднюю выручку на пользователя по сравнению с текущей (стандартной)"),
    ("C-LIM", "Продуктовый A/B-тест обычно длится недели, но и это немало:"),
    ("C-LIM", "(в том числе компаниями, чьи продукты тестируются)"),
    ("C-LIM", "В A/B-тестах пользователи обычно вообще не знают об эксперименте, поэтому ответственность целиком лежит на команде."),
    ("C-STRAT", "после набора каждых 50, 100, 150 пользователей"),
    ("C-STRAT", "основная метрика"),
    ("C-STRAT", "**Экономия и защита пользователей:** остановить тест, если изменение явно вредит метрикам или пользователям, и быстрее раскатить явно полезное."),
    ("C-STRAT", "метрики, ухудшение которых недопустимо (guardrail)"),
    ("C-STRAT", "долгосрочной метрикой (например, удержанием за 90 дней)"),
]


@pytest.mark.parametrize("key,frag", LITERAL_REPLACEMENTS, ids=[f"{k}-{i}" for i, (k, _) in enumerate(LITERAL_REPLACEMENTS)])
def test_inv_4_table_literal_replacements_present(key, frag):
    t = _tip(key)
    assert frag in t, f"в {key} нет: {frag[:90]}"


def test_inv_4_c_lim_clauses_1_3_applied_and_4_6_unchanged():
    """Сверх INV-4: пп. 4–6 C-LIM байт в байт как в BASE (спека, C-LIM «остальной текст — байт в байт»)."""
    b = cell_src(BASE_CELLS[find_one(BASE_CELLS, ANCHORS["C-LIM"])])
    t = _tip("C-LIM")
    mark = "4.  **Проблемы с генерализуемостью"
    assert mark in b and mark in t
    assert b[b.index(mark):] == t[t.index(mark):], "хвост C-LIM (пп. 4–6, итог) изменён"
    assert "В медицине испытания занимают годы" not in t
    assert "терапевтическ" not in t.lower()


# ---------- INV-5: часы (ADR 0009) ----------

def adr_text():
    return git_show(TIP, ADR_REL)


def adr_b10a_numbers():
    text = adr_text()
    assert re.search(r"^## B10a", text, re.M), "в ADR 0009 нет раздела «B10a»"
    sec = text[text.index("## B10a"):]
    v_b = re.search(r"`V_before`\s*\|\s*(\d+)", sec)
    v_a = re.search(r"`V_after`\s*\|\s*(\d+)", sec)
    h2 = re.search(r"`h'`\s*\|\s*([\d.]+)\s*ч", sec)
    assert v_b and v_a and h2, "в разделе B10a нет V_before/V_after/h'"
    return int(v_b.group(1)), int(v_a.group(1)), float(h2.group(1))


def round_quarter_half_up(x):
    """round_{0.25}: к ближайшему кратному 0.25, половина вверх (точно, через Fraction)."""
    q = x * 4 + Fraction(1, 2)
    fl = q.numerator // q.denominator
    return Fraction(fl, 4)


def passport_time(rev):
    text = git_show(rev, README02_REL)
    line = next(ln for ln in text.splitlines() if ln.startswith("> **") and "**Время:**" in ln)
    m = re.search(r"\*\*Время:\*\*\s*([\d.]+)\s*ч", line)
    assert m, line
    return float(m.group(1))


def table_rows(text, first_col_re, header_marker):
    rows, header = {}, None
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells and header_marker(cells):
            header = cells
            continue
        if header and cells and first_col_re(cells[0]):
            rows[cells[0]] = dict(zip(header, cells))
    return rows


def course_readme_rows(rev):
    return table_rows(
        git_show(rev, COURSE_README_REL),
        lambda c: bool(re.fullmatch(r"\d\d|П\d", c)),
        lambda cells: cells[0] == "№",
    )


def plan_course1_rows(rev):
    text = git_show(rev, PLAN_REL)
    section = text[text.index("# Курс I ·"):text.index("# Курс II ·")]
    rows, header = [], None
    for line in section.splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells and cells[0] == "№":
            header = cells
            continue
        m = re.fullmatch(r"I\.(\d\d|П\d)", cells[0]) if cells else None
        if m and header:
            rows.append((m.group(1), dict(zip(header, cells)), "Мини-блок" in header))
    return rows


def test_inv_5_adr_numbers_equal_recomputed_v_on_base_and_tip():
    v_b, v_a, _ = adr_b10a_numbers()
    assert lecture_volume(nb_cells(BASE)) == v_b
    assert lecture_volume(nb_cells(TIP)) == v_a


def test_inv_5_h_prime_equals_rule_and_base_hours():
    v_b, v_a, h_prime = adr_b10a_numbers()
    h = passport_time(BASE)
    assert h == 3.75, h
    expected = round_quarter_half_up(Fraction(375, 100) * Fraction(v_a, v_b))
    assert h_prime == float(expected), (h_prime, float(expected))


def test_inv_5_passport_course_readme_plan_equal_h_prime():
    _, _, h_prime = adr_b10a_numbers()
    assert passport_time(TIP) == h_prime
    row = course_readme_rows(TIP)["02"]
    assert float(row["Время (ч)"]) == h_prime, row
    plan = {n: r for n, r, _ in plan_course1_rows(TIP)}
    assert float(plan["02"]["Время (ч)"]) == h_prime, plan["02"]


def test_inv_5_objem_and_itog_equal_table_sums():
    """Та же проверка, что B08 INV-3, по состоянию TIP (читается через git show)."""
    rows = course_readme_rows(TIP)
    nums = list(rows)
    all_nums = [f"{i:02d}" for i in range(1, 18)] + ["П1", "П2", "П3", "П4", "П7"]
    assert sorted(nums) == sorted(all_nums), nums
    hours = {n: float(r["Время (ч)"]) for n, r in rows.items()}

    text = git_show(TIP, COURSE_README_REL)
    lines = [ln for ln in text.splitlines() if ln.startswith("**Объём:**")]
    assert len(lines) == 1
    pairs = re.findall(r"(\d+)\s+[А-Яа-яЁё]+\s+·\s+([\d.]+)\s*ч", lines[0])
    lec = [f"{i:02d}" for i in range(1, 18)]
    sem = ["П1", "П2", "П3", "П4", "П7"]

    def agg(keys):
        return len(keys), sum(hours[k] for k in keys)

    plan = plan_course1_rows(TIP)
    plan_theory = [r for _, r, t in plan if t]
    plan_pract = [r for _, r, t in plan if not t]
    plan_all = [r for _, r, _ in plan]
    expect = [
        agg(all_nums),
        agg(lec),
        agg(sem),
        (len(plan_all), sum(float(r["Время (ч)"]) for r in plan_all)),
    ]
    got = [(int(a), float(b)) for a, b in pairs]
    assert len(got) == 4, got
    for i, (g, e) in enumerate(zip(got, expect)):
        assert g[0] == e[0] and abs(g[1] - e[1]) < 1e-9, f"пара {i}: строка {g}, таблицы {e}"

    itog = git_show(TIP, PLAN_REL)
    itog = itog[itog.index("## Итог"):itog.index("# Курс I ·")]
    cells = {}
    for line in itog.splitlines():
        if line.startswith("|"):
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            cells[c[0].replace("*", "")] = c[1].replace("*", "")
    th = (len(plan_theory), sum(float(r["Время (ч)"]) for r in plan_theory))
    pr = (len(plan_pract), sum(float(r["Время (ч)"]) for r in plan_pract))
    assert th[0] == 17 and abs(th[1] - 47.25) < 1e-9, th
    assert pr[0] == 7 and abs(pr[1] - 19.0) < 1e-9, pr
    assert cells["Теоретический блок"] == "17 занятий · 47.25 ч", cells
    assert cells["Практический блок"] == "7 занятий · 19 ч", cells
    assert cells["Итого"] == "24 занятия · 66.25 ч", cells


def test_inv_5_adr_created_by_task_not_in_base():
    """Самопроверка: ADR 0009 отсутствует на BASE, поэтому раздел «B10a» — результат задачи, а не старое состояние."""
    assert subprocess.run(
        ["git", "cat-file", "-e", f"{BASE}:{ADR_REL}"], cwd=str(ROOT), capture_output=True
    ).returncode != 0


# ---------- INV-6: README 02 ----------

def goals_section(text):
    start = text.index("## Цели занятия")
    end = text.index("\n## ", start + 1)
    return text[start:end]


def test_inv_6_readme_02_goal_rationale_and_no_hierarchy_in_goals():
    tip = git_show(TIP, README02_REL)
    assert "почему рандомизация даёт причинный вывод" in goals_section(tip)
    assert "иерархии доказательности" not in goals_section(tip)


def test_inv_6_detector_selfcheck_on_base():
    """Самопроверка: на BASE цели содержат «иерархии доказательности» (детектор работает)."""
    base = git_show(BASE, README02_REL)
    assert "иерархии доказательности" in goals_section(base)
    assert "почему рандомизация даёт причинный вывод" not in goals_section(base)


# ---------- Сверх INV: граница коммита и сериализация ноутбука ----------

def test_boundary_commit_files_allowed_and_notebook_not_reserialized():
    """Граница спеки: коммит меняет только разрешённые файлы; ноутбук пересериализован не был (ADR 0002 D6)."""
    sha = b10a_commits()[0][0]
    files = set(git("diff", "--name-only", f"{BASE}", sha).splitlines())
    allowed = {
        NB_REL, README02_REL, COURSE_README_REL, PLAN_REL, ADR_REL,
        "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md", "specs/B10a.md", "reports/coder-B10a.md",
    }
    assert files <= allowed, files - allowed
    raw = git_show(TIP, NB_REL)
    nb = json.loads(raw)
    assert json.dumps(nb, indent=1, ensure_ascii=False) + "\n" == raw
```

## Лог прогона

### `.venv-tests/bin/pytest tests/test_B10a.py -v` (итог по каждому тесту)
```
tests/test_B10a.py::test_inv_1_commit_parent_is_base_and_cell_count_plus_one PASSED
tests/test_B10a.py::test_inv_1_cells_equal_base_except_five_markdown_and_c_hier PASSED
tests/test_B10a.py::test_inv_2_c_hier_is_details_block_with_required_parts PASSED
tests/test_B10a.py::test_inv_2_figure_line_byte_equal_to_base_c_rct_and_unique_in_notebook PASSED
tests/test_B10a.py::test_inv_2_c_hier_layout_blank_lines_and_disclaimer PASSED
tests/test_B10a.py::test_inv_2_c_hier_contains_base_text_verbatim PASSED
tests/test_B10a.py::test_inv_3_stop_list_absent_outside_details_except_one_ослеплени_in_c_rct PASSED
tests/test_B10a.py::test_inv_3_medicine_word_at_most_twice_only_in_first_error_cell PASSED
tests/test_B10a.py::test_inv_3_stop_list_detector_finds_hits_on_base PASSED
tests/test_B10a.py::test_inv_4_c_goal_numbers_and_removed_examples PASSED
tests/test_B10a.py::test_inv_4_c_dir_mean_revenue_per_user PASSED
tests/test_B10a.py::test_inv_4_c_lim_no_therapeutic_and_internal_company_note PASSED
tests/test_B10a.py::test_inv_4_c_rct_product_wording_and_no_external_classifications PASSED
tests/test_B10a.py::test_inv_4_c_strat_main_metric_and_no_patients_or_survival PASSED
tests/test_B10a.py::test_inv_4_table_literal_replacements_present[C-GOAL-0] PASSED
tests/test_B10a.py::test_inv_4_table_literal_replacements_present[C-GOAL-1] PASSED
tests/test_B10a.py::test_inv_4_table_literal_replacements_present[C-GOAL-2] PASSED
tests/test_B10a.py::test_inv_4_table_literal_replacements_present[C-GOAL-3] PASSED
tests/test_B10a.py::test_inv_4_table_literal_replacements_present[C-DIR-4] PASSED
tests/test_B10a.py::test_inv_4_table_literal_replacements_present[C-LIM-5] PASSED
tests/test_B10a.py::test_inv_4_table_literal_replacements_present[C-LIM-6] PASSED
tests/test_B10a.py::test_inv_4_table_literal_replacements_present[C-LIM-7] PASSED
tests/test_B10a.py::test_inv_4_table_literal_replacements_present[C-STRAT-8] PASSED
tests/test_B10a.py::test_inv_4_table_literal_replacements_present[C-STRAT-9] PASSED
tests/test_B10a.py::test_inv_4_table_literal_replacements_present[C-STRAT-10] PASSED
tests/test_B10a.py::test_inv_4_table_literal_replacements_present[C-STRAT-11] PASSED
tests/test_B10a.py::test_inv_4_table_literal_replacements_present[C-STRAT-12] PASSED
tests/test_B10a.py::test_inv_4_c_lim_clauses_1_3_applied_and_4_6_unchanged PASSED
tests/test_B10a.py::test_inv_5_adr_numbers_equal_recomputed_v_on_base_and_tip PASSED
tests/test_B10a.py::test_inv_5_h_prime_equals_rule_and_base_hours PASSED
tests/test_B10a.py::test_inv_5_passport_course_readme_plan_equal_h_prime PASSED
tests/test_B10a.py::test_inv_5_objem_and_itog_equal_table_sums PASSED
tests/test_B10a.py::test_inv_5_adr_created_by_task_not_in_base PASSED
tests/test_B10a.py::test_inv_6_readme_02_goal_rationale_and_no_hierarchy_in_goals PASSED
tests/test_B10a.py::test_inv_6_detector_selfcheck_on_base PASSED
tests/test_B10a.py::test_boundary_commit_files_allowed_and_notebook_not_reserialized PASSED

============================== 36 passed in 1.90s ==============================
```

### `.venv-tests/bin/pytest tests/ -q -m "not slow"` (хвост)
```
.........................................................................
..F.....................................................................
........................................................................
...........................................                              [100%]
=================================== FAILURES ===================================
__________________ test_inv_4_code_cells_untouched_except_01a __________________
tests/test_B06a.py:356: AssertionError
E       AssertionError: ['1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb: число ячеек 96 → 97']
E       assert not ['1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb: число ячеек 96 → 97']
FAILED tests/test_B06a.py::test_inv_4_code_cells_untouched_except_01a - Asser...
1 failed, 904 passed, 2 skipped, 9 deselected in 108.47s (0:01:48)
```

## Падения
1. **`tests/test_B06a.py::test_inv_4_code_cells_untouched_except_01a`** (регресс, не B10a).
   - Факт: `число ячеек 96 → 97` для лекции 02.
   - Причина (очевидная): тест B06a сравнивает число ячеек 02 с родителем «B06a:» (96). B10a законно добавляет одну markdown-ячейку C-HIER (спека B10a, раздел «Требуемый результат»). Code-ячейки 02 при этом не менялись (проверено INV-1 B10a).
   - Что нужно (решение не принималось тестером): обновить ожидание в B06a как смену состояния с исключением «02 — +1 ячейка по B10a» (прецедент B07c, `git show`-проверка на коммите B06a). Тесты B06a не менялись.

## Непокрытые / не проверено машинно
- Сборка сайта `python site/build_site.py` и рендер `<details>` с рисунком в MkDocs (план спеки, п. 4; критерий 5) — не запускалось (вне заданного прогона).
- «Других клинических текстов в C-HIER не добавлять» — машинно не проверяется полностью (стоп-лист INV-3 не применяется внутри details по определению).
- Смысловая точность замен (например, шкала п.п. против %, односторонняя H1 в C-DIR) — проверяется только наличием формулировок, не математикой; это ревьюер (stats-review).
- Пункты C-DIR, примеры 2–3 «методы лечения», «холестерин после диеты» — спека их не меняет, тест на них не нацелен (см. отклонения кодера).
- Стоп-лист проверяется без учёта регистра (строже буквы спеки для «Фарма»/«Оксфорд»); на результат это не повлияло.

## Дополнение: исправление теста B06a (по запросу координатора)
- Изменено: `tests/test_B06a.py::test_inv_4_code_cells_untouched_except_01a` — «после» теперь `_nb(commits[-1], nb_path)` (последний коммит «B06a:», переменная `commits` уже была), вместо `_nb("HEAD", ...)`. Ожидание не ослаблено: те же проверки числа ячеек, code-ячеек 02/05 и ровно одной изменённой ячейки в 01. Docstring дополнен причиной.
- Добавлена строка в `tests/README.md` (раздел «Что уже есть», пункт «История правок»).
- Прогон `.venv-tests/bin/pytest tests/test_B06a.py tests/test_B10a.py -q`: **60 passed, 0 failed** (57.67 с).
- Полный регресс `tests/ -q -m "not slow"` после этой правки не перезапускался (не запрашивался). Ожидается, что падение из раздела «Падения» снято; подтверждение — отдельным прогоном.
