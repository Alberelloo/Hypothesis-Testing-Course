"""Тесты B04: единая позиция курса по guardrail-метрикам. INV-1…INV-7 из specs/B04.md.

Корпус — все *.ipynb и README.md в «1. Дизайн и анализ экспериментов/».
Ноутбуки парсятся через json.loads(path.read_text(encoding='utf-8')); id ячейки — поле `id`
или `metadata.id` (в 02–05 и 08 идентификатор лежит в metadata).
Регрессия «что изменил коммит» — только через `git show <h>` против `git show <h>^`.
Медленные тесты (исполнение ячеек П2) помечены `@pytest.mark.slow` и не пропускаются.
"""
import copy
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

import pytest

from exec_helpers import execute_notebook

sys.path.insert(0, str(Path(__file__).parent))
import numcheck  # noqa: E402  (Q11: сверка чисел по значению)
import num_explained  # noqa: E402  (Q16: явный список объяснённых токенов)

ROOT = Path(__file__).resolve().parents[1]
C1_NAME = "1. Дизайн и анализ экспериментов"
C1 = ROOT / C1_NAME
ADR5 = ROOT / "docs" / "decisions" / "0005-guardrail-position.md"
B04_COMMIT = "d67f29a"
B04_PARENT = B04_COMMIT + "^"
URL04 = ("https://github.com/Alberelloo/Hypothesis-Testing-Course/tree/main/"
         + quote(f"{C1_NAME}/04. Множественное тестирование гипотез"))
HEAD_H = "## Позиция курса по guardrail-метрикам"

# Занятия, в которых лежат ноутбуки (папка -> имя файла вычисляется по наличию).
NB04 = f"{C1_NAME}/04. Множественное тестирование гипотез/lecture.ipynb"
NB02 = f"{C1_NAME}/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb"
NB05 = f"{C1_NAME}/05. Методы ускорения AB тестов/lecture.ipynb"
NB08 = f"{C1_NAME}/08. Графическое Тестирование/lecture.ipynb"
NBP2 = f"{C1_NAME}/П2. Тестирование новой страницы чекаута. AB тест на z тесте/practice.ipynb"
NBP4 = f"{C1_NAME}/П4. Последовательное тестирование/practice.ipynb"

# Регэкспы раздела «Позиция курса» (INV-2), буквально из спеки.
SECTION_PATTERNS = [
    r"H_0", r"-\s*\\delta", r"z_\{1\s*-\s*\\alpha\}", r"z_\{1\s*-\s*\\beta\}",
    r"1\s*-\s*2\s*\\alpha", r"(?i)intersection", r"гейткипинг", r"до (запуска|старта)",
    r"не доказывает", r"дельта-метод",
]

# INV-1: детектор «незначимо ⇒ безопасно» (спека, INV-1, R1 и R2).
R1 = re.compile(r"(?i)значимо\s+не\s+(ухудш\w*|хуже|вырос\w*)")
RA = re.compile(r"(?i)(незначим\w*|не\s+значим\w*|значимо\s+не\s+измен\w*)")
RB = re.compile(r"(?i)(безопасн\w*|не\s+ухудшил\w*|вреда\s+нет|никакого\s+вреда|всё\s+выполнено)")

# INV-5: числа из новых markdown-ячеек, которые не обязаны быть в outputs.
NUM_RE = re.compile(r"\d+[.,]\d+|\d{2,}")
# Q16: номера занятий в ссылках («05», «08») — не измерения; они в явном списке tests/num_explained.py
# (с причиной и проверкой причины), а не в исключении по строке токена.
# Q11: токены, не подтверждённые выводом названных ячеек: {(ноутбук, токен): "(н)|(в) причина"}
Q11_UNCONFIRMED = {}
# Q11: в тексте знак стоит вне токена («Δ₁/δ = -0.25»), в выводе число со знаком: для этих токенов "abs".
# Ячейки 04 без id, поэтому ключ — («04», индекс markdown-ячейки в ноутбуке, токен); токен в другой ячейке 04
# остаётся с ("id",). Тест проверяет опорную фразу в source ячейки: сдвиг индексов роняет тест.
T2_ABS_CELL04 = 78  # VIS-15: 81 − 3 после VIS-08a (сняты wpgH-4J28ndK #14, #35, TUvTnG90daBO #73); индекс раздела 04 — 76, code — 77, markdown — 78
Q11_T2_DERIVATIONS = {("04", T2_ABS_CELL04, t): ("id", "abs") for t in ("0.25", "0.50", "0.75")}

NEW_P2_IDS = {"b04a5b01", "b04a5b02", "b04a5b03", "b04a5b04", "b04a5b05"}
P2_OUTPUT_CHECKED = NEW_P2_IDS | {"516ba9a6"}

# ENV-25: слой ENV-09e-p2 (9d6b609, ADR 0036 D5/D8) — П2 перевыполнена в закреплённом окружении: в базовых code-ячейках
# изменились только outputs/execution_count и добавлена строка SEED в первую code-ячейку. Эталон outputs ячейки —
# эффективная версия: из самого позднего коммита цепочки (задача записи + ENV-09a…e), достижимого из B04_LATER_FROM
# (по умолчанию HEAD), если он новее родителя B04; без записи — родитель (механизм тот же, что LATER_EDITS в test_Q17).
# Что слой вправе менять относительно родителя и живость записи — test_inv_4_p2_later_edit_is_outputs_only_and_live.
# ENV-63a: в цепочку добавлен слой ENV-37c (a0d778a, ADR 0042 «Слой ENV-37c») — П2 перевыполнена после перехода на единую
# схему данных: в четырёх ячейках (P2_37C_RENAMED) source отличается от родителя ровно заменой revenue → revenue_rub, у
# code-ячеек изменились outputs/execution_count. Эталон — новейшее звено цепочки (ENV-37c); что оно вправе менять
# относительно своего родителя и его живость — test_inv_4_p2_37c_layer_is_rename_only_and_live.
P2_LATER_EDITS = {NBP2: ("ENV-09e-p2", "ENV-37c")}   # звенья цепочки эталона, от старого к новому
P2_37C = "ENV-37c"
P2_37C_RENAMED = {"ba835665", "e3594ca8", "88e689fc", "84aec01f"}   # ячейки, где слой менял source (markdown ×2, code ×2)
P2_37C_RENAME = ("revenue", "revenue_rub")                            # единственная разрешённая замена — имя столбца схемы
ENV09_FAMILY = ("ENV-09a", "ENV-09b", "ENV-09c", "ENV-09d", "ENV-09e")
B04_LATER_FROM = os.environ.get("B04_LATER_FROM", "HEAD")
SEED_LINE = re.compile(r"[ \t]*SEED[ \t]*=[ \t]*\d+[ \t]*(?:#.*)?")
P2_REEXEC_KEYS = {"outputs", "execution_count"}   # что меняет перевыполнение в базовой code-ячейке


def _is_ancestor(a, b):
    return subprocess.run(["git", "merge-base", "--is-ancestor", a, b], cwd=ROOT, stdin=subprocess.DEVNULL,
                          capture_output=True).returncode == 0


def _is_task(subj, task):
    """Тема коммита относится к задаче: «<task>: …» или «<task>-<блок>: …» (у ENV-09 темы вида «ENV-09e-p2: …»)."""
    return subj == task or subj.startswith((task + ":", task + "-"))


def _chain_commit(rel, tasks, later_from=B04_LATER_FROM):
    """Самый поздний из коммитов цепочки (задача записи или кортеж задач-звеньев + семейство ENV-09a…e), достижимый из
    later_from и меняющий rel; None, если таких нет."""
    tasks = (tasks,) if isinstance(tasks, str) else tasks
    best = None
    for t in dict.fromkeys((*tasks, *ENV09_FAMILY)):
        for ln in _git("log", later_from, "--format=%H%x09%s", "--", rel).splitlines():
            h, subj = ln.split("\t", 1)
            if _is_task(subj, t):
                if best is None or _is_ancestor(best, h):
                    best = h
                break
    return best


def _p2_layer(later_from=B04_LATER_FROM):
    """(sha, ячейки) эффективной версии П2 (новейшее звено цепочки P2_LATER_EDITS), если оно новее родителя B04;
    иначе (None, ячейки родителя)."""
    old = _nb(NBP2, B04_PARENT)["cells"]
    sha = _chain_commit(NBP2, P2_LATER_EDITS[NBP2], later_from)
    if sha is not None and _is_ancestor(B04_PARENT, sha):
        return sha, _nb(NBP2, sha)["cells"]
    return None, old


def _p2_outputs_violations(cur=None, later_from=B04_LATER_FROM):
    """INV-4: id ячеек П2 вне списка новых (b04a5b01…05, 516ba9a6), чьи outputs отличны от эффективной версии
    (родитель B04 + цепочка слоёв ENV-09e-p2, ENV-37c по записи P2_LATER_EDITS)."""
    cur = _nb(NBP2)["cells"] if cur is None else cur
    old = _nb(NBP2, B04_PARENT)["cells"]
    ref = {_cid(c): c for c in _p2_layer(later_from)[1]}
    old_ids = {_cid(c) for c in old}
    return [_cid(c) for c in cur
            if _cid(c) not in P2_OUTPUT_CHECKED and _cid(c) in old_ids
            and c.get("outputs") != ref[_cid(c)].get("outputs")]


def _src_lines(cell):
    s = cell.get("source", "")
    return list(s) if isinstance(s, list) else s.splitlines(keepends=True)


# ---------------------------------------------------------------- общие хелперы
def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", check=True).stdout


def _blob(rev, rel):
    return (ROOT / rel).read_text(encoding="utf-8") if rev is None else _git("show", f"{rev}:{rel}")


def _nb(rel, rev=None):
    return json.loads(_blob(rev, rel))


def _text(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _src(cell):
    return _text(cell.get("source"))


def _cid(cell):
    return cell.get("id") or (cell.get("metadata") or {}).get("id")


def _out_text(cell):
    parts = []
    for o in cell.get("outputs", []) or []:
        if "text" in o:
            parts.append(_text(o["text"]))
        elif "data" in o and "text/plain" in o["data"]:
            parts.append(_text(o["data"]["text/plain"]))
    return "\n".join(parts)


def _corpus_rels(rev=None):
    """Корпус: *.ipynb и README.md Курса I (ноутбуки и README занятий)."""
    if rev is None:
        files = [p.relative_to(ROOT).as_posix() for p in C1.rglob("*") if p.is_file()]
    else:
        files = _git("ls-tree", "-r", "--name-only", rev, "--", C1_NAME).splitlines()
    out = [f for f in files if (f.endswith(".ipynb") or f.endswith("/README.md"))
           and ".ipynb_checkpoints" not in f]
    return sorted(out)


def _find_cell(cells, cid):
    hits = [c for c in cells if _cid(c) == cid]
    assert len(hits) == 1, f"ячейка {cid}: найдено {len(hits)}"
    return hits[0]


def _lesson(rel):
    return Path(rel).parts[1].split(".")[0]


def _units(rel, rev=None):
    """Единицы INV-1: абзац markdown, строка code, строка text/plain-вывода; абзац README."""
    if rel.endswith("README.md"):
        for p in re.split(r"\n\s*\n", _blob(rev, rel)):
            yield "README", p
        return
    for i, c in enumerate(_nb(rel, rev)["cells"]):
        cid = _cid(c) or f"#{i}"
        src = _src(c)
        if c.get("cell_type") == "markdown":
            for p in re.split(r"\n\s*\n", src):
                yield cid, p
        elif c.get("cell_type") == "code":
            for line in src.splitlines():
                yield cid, line
        for o in c.get("outputs", []) or []:
            if "text" in o:
                t = _text(o["text"])
            elif "data" in o and "text/plain" in o["data"]:
                t = _text(o["data"]["text/plain"])
            else:
                continue
            for line in t.splitlines():
                yield cid + " (output)", line


def _exceptions():
    """Исключения INV-1 — пункты «- …» в разделе «### Исключения INV-1» ADR 0005 (по умолчанию пусто)."""
    if not ADR5.exists():
        return []
    m = re.search(r"### Исключения INV-1\n(.*?)(?=\n## |\n### |\Z)", ADR5.read_text(encoding="utf-8"), re.S)
    if not m:
        return []
    return [line[2:].strip() for line in m.group(1).splitlines() if line.startswith("- ")]


def _violations(rev=None):
    exc = _exceptions()
    out = []
    for rel in _corpus_rels(rev):
        for cid, unit in _units(rel, rev):
            if any(e in unit for e in exc):
                continue
            if R1.search(unit):
                out.append((_lesson(rel), cid, "R1", unit.strip()[:140]))
            elif RA.search(unit) and RB.search(unit):
                out.append((_lesson(rel), cid, "R2", unit.strip()[:140]))
    return out


def _section_cells(cells):
    """Раздел «Позиция курса»: ячейки от заголовка до следующей ячейки, начинающейся с «## »."""
    idx = [i for i, c in enumerate(cells)
           if c.get("cell_type") == "markdown" and re.search(r"(?m)^## Позиция курса по guardrail-метрикам\s*$", _src(c))]
    assert len(idx) == 1, f"ячеек с заголовком раздела: {len(idx)}"
    h = idx[0]
    j = h + 1
    while j < len(cells) and not (cells[j].get("cell_type") == "markdown" and re.search(r"(?m)^## ", _src(cells[j]))):
        j += 1
    return h, cells[h:j]


# ---------------------------------------------------------------- INV-1
def test_inv_1_no_незначимо_безопасно_in_corpus():
    """INV-1: в корпусе Курса I (HEAD) нет R1 и R2 (кроме исключений из ADR 0005)."""
    v = _violations(None)
    print(f"\nнарушений на HEAD: {len(v)}")
    for item in v:
        print("  ", item)
    assert not v, f"нарушения INV-1 на HEAD: {len(v)}\n" + "\n".join(map(str, v))


def test_inv_1_detector_finds_violations_on_parent():
    """INV-1 (защита детектора): на родителе d67f29a детектор находит ≥4 нарушения,
    среди них 04 VHh68vhO3TiX, П2 e3594ca8, П4 cell-003, П4 cell-058."""
    v = _violations(B04_PARENT)
    print(f"\nнарушений на {B04_PARENT}: {len(v)}")
    for item in v:
        print("  ", item)
    assert len(v) >= 4, f"детектор на родителе нашёл {len(v)} < 4"
    found = {(lesson, cid) for lesson, cid, _, _ in v}
    for expect in [("04", "VHh68vhO3TiX"), ("П2", "e3594ca8"), ("П4", "cell-003"), ("П4", "cell-058")]:
        assert expect in found, f"детектор на родителе не нашёл {expect}; найдено: {sorted(found)}"


# ---------------------------------------------------------------- INV-2
def test_inv_2_single_section_heading_in_04():
    """INV-2: заголовок «## Позиция курса по guardrail-метрикам» — ровно в одной ячейке корпуса, в 04."""
    pat = re.compile(r"(?m)^## Позиция курса по guardrail-метрикам\s*$")
    hits = []
    for rel in _corpus_rels(None):
        if rel.endswith("README.md"):
            hits += [(rel, "README")] * len(pat.findall(_blob(None, rel)))
            continue
        for i, c in enumerate(_nb(rel)["cells"]):
            if pat.search(_src(c)):
                hits.append((rel, _cid(c) or i))
    print(f"\nячейки с заголовком: {hits}")
    assert len(hits) == 1, f"заголовок встречается {len(hits)} раз: {hits}"
    assert hits[0][0] == NB04, f"заголовок не в 04: {hits[0][0]}"


def test_inv_2_section_position_and_content():
    """INV-2: раздел стоит после «## На какую метрику смотреть?» и до «## Заключение»;
    в тексте раздела есть все регэкспы спеки; есть code-ячейка с def ni_n_per_group."""
    cells = _nb(NB04)["cells"]
    h, sec = _section_cells(cells)
    metric = [i for i, c in enumerate(cells) if re.search(r"(?m)^## На какую метрику смотреть\?", _src(c))]
    concl = [i for i, c in enumerate(cells) if re.search(r"(?m)^## Заключение", _src(c))]
    assert metric and concl, f"нет опорных заголовков: metric={metric} concl={concl}"
    assert metric[0] < h < concl[0], f"порядок: метрика {metric[0]}, раздел {h}, заключение {concl[0]}"
    text = "\n".join(_src(c) for c in sec)
    missing = [p for p in SECTION_PATTERNS if not re.search(p, text)]
    assert not missing, f"в разделе нет регэкспов: {missing}"
    code = [c for c in sec if c.get("cell_type") == "code"]
    assert any("def ni_n_per_group" in _src(c) for c in code), "в разделе нет code-ячейки с def ni_n_per_group"


# ---------------------------------------------------------------- INV-3
def test_inv_3_links_to_04_in_02_08_P2_P4():
    """INV-3: в 08, П2, П4, 02 есть markdown-ячейка со ссылкой на 04 и «Позиция курса по guardrail»
    в пределах 200 символов после ссылки; в 02 — ещё маркер «позже в курсе» в 40 символах после ')»."""
    problems = []
    for rel in (NB08, NBP2, NBP4, NB02):
        cells = _nb(rel)["cells"]
        link = f"]({URL04})"
        ok = False
        for c in cells:
            if c.get("cell_type") != "markdown":
                continue
            text = _src(c)
            pos = text.find(link)
            while pos != -1:
                after_end = pos + len(link)
                window = text[after_end:after_end + 200]
                if "Позиция курса по guardrail" in window:
                    if rel == NB02:
                        if "позже в курсе" in text[after_end:after_end + 40]:
                            ok = True
                    else:
                        ok = True
                pos = text.find(link, pos + 1)
        if not ok:
            problems.append(f"{Path(rel).parent.name}: нет ссылки с «Позиция курса по guardrail» в 200 символах"
                            + (" и маркером «позже в курсе» в 40" if rel == NB02 else ""))
    assert not problems, "\n".join(problems)


def test_inv_3_05_no_pm3_and_template_non_inferiority():
    """INV-3: в 05 нет «±3%»; ячейка шаблона (5f10f37ab490) содержит non-inferiority. Если ячейка перенесена
    (B17c) — раздел «## Метрики» design-doc-template.md содержит non-inferiority, а в 05 нет ячеек с
    «guardrail»/«Барьерн» без non-inferiority."""
    nb = _nb(NB05)
    all_text = "\n".join(_src(c) for c in nb["cells"])
    assert "±3%" not in all_text, "в 05 осталось «±3%»"
    cells = [c for c in nb["cells"] if _cid(c) == "5f10f37ab490"]
    if cells:
        assert "non-inferiority" in _src(cells[0]), "в ячейке шаблона 05 нет non-inferiority"
        return
    tpl = (C1 / "17. AB тесты в компаниях" / "playbook" / "design-doc-template.md").read_text(encoding="utf-8")
    m = re.search(r"(?ms)^## Метрики\s*$(.*?)(?=^## |\Z)", tpl)
    assert m and "non-inferiority" in m.group(1), "в разделе «Метрики» шаблона дизайн-документа нет non-inferiority"
    bad = [_cid(c) for c in nb["cells"]
           if re.search(r"(?i)guardrail|барьерн", _src(c)) and "non-inferiority" not in _src(c)]
    assert not bad, f"в 05 ячейки с guardrail/«Барьерн» без non-inferiority: {bad}"


def test_inv_3_02_guardrail_row_is_non_inferiority():
    """INV-3: в 02 строка таблицы Guardrail не содержит «| Увеличение |» и говорит про non-inferiority."""
    rows = [line for c in _nb(NB02)["cells"] for line in _src(c).splitlines() if line.startswith("| **Guardrail**")]
    assert len(rows) == 1, f"строк Guardrail в 02: {len(rows)}"
    assert "| Увеличение |" not in rows[0], f"строка осталась «Увеличение»: {rows[0]}"
    assert "non-inferiority" in rows[0] and "Не хуже" in rows[0], f"строка: {rows[0]}"


# ---------------------------------------------------------------- INV-4 (П2, структурно и контентно)
def test_inv_4_p2_task_5b_and_solution():
    """INV-4: между 5cdad773 и b8504eb6 есть «### Задание 5б» и code-ячейка с тегом solution,
    где определены def ni_test и def ni_sample_size_total."""
    cells = _nb(NBP2)["cells"]
    ids = [_cid(c) for c in cells]
    i0, i1 = ids.index("5cdad773"), ids.index("b8504eb6")
    between = cells[i0 + 1:i1]
    assert any(c.get("cell_type") == "markdown" and re.search(r"(?m)^### Задание 5б", _src(c)) for c in between), \
        "между 5cdad773 и b8504eb6 нет «### Задание 5б»"
    sol = [c for c in between if c.get("cell_type") == "code"
           and "solution" in (c.get("metadata", {}).get("tags") or [])]
    assert any("def ni_test" in _src(c) and "def ni_sample_size_total" in _src(c) for c in sol), \
        "нет code-ячейки с тегом solution и def ni_test / def ni_sample_size_total"


def test_inv_4_p2_text_changes():
    """INV-4: e3594ca8 содержит non-inferiority и «0.3 п.п.»; «не ухудшилась» нигде в П2 (source и outputs);
    в 2d422eba нет «Non-inferiority для ошибок оплаты»."""
    cells = _nb(NBP2)["cells"]
    e = _src(_find_cell(cells, "e3594ca8"))
    assert "non-inferiority" in e and "0.3 п.п." in e, "e3594ca8 без non-inferiority или 0.3 п.п."
    bad = [(_cid(c) or i) for i, c in enumerate(cells) if "не ухудшилась" in _src(c) or "не ухудшилась" in _out_text(c)]
    assert not bad, f"«не ухудшилась» в ячейках: {bad}"
    assert "Non-inferiority для ошибок оплаты" not in _src(_find_cell(cells, "2d422eba")), \
        "в 2d422eba остался пункт «Non-inferiority для ошибок оплаты»"


def test_inv_4_p2_outputs_match_parent_outside_new_cells():
    """INV-4: у всех ячеек П2, кроме новых (b04a5b01…05) и 516ba9a6, outputs совпадают с эффективной версией —
    родителем d67f29a, а после перевыполнений ENV-09e-p2 (ENV-25) и ENV-37c (ENV-63a): версией новейшего звена
    цепочки (запись P2_LATER_EDITS). Набор новых ячеек — ровно b04a5b01…05."""
    cur = _nb(NBP2)["cells"]
    old = _nb(NBP2, B04_PARENT)["cells"]
    cur_ids = {_cid(c) for c in cur}
    old_ids = {_cid(c) for c in old}
    later = {"v6-p2-sample-size-key"}  # V6: markdown-ключ к графикам; code-ячейки и outputs не затронуты
    assert cur_ids - old_ids - later == NEW_P2_IDS, f"новые ячейки: {cur_ids - old_ids - later}"
    diffs = _p2_outputs_violations(cur)
    assert not diffs, f"outputs изменены у ячеек вне списка новых: {diffs}"
    # ENV-25, детектор: подмена outputs ячейки вне списка новых в памяти — красная ровно с её id
    victim = next(_cid(c) for c in cur if _cid(c) not in P2_OUTPUT_CHECKED and _cid(c) in old_ids and c.get("outputs"))
    mutated = copy.deepcopy(cur)
    cell = next(c for c in mutated if _cid(c) == victim)
    cell["outputs"] = list(cell["outputs"]) + [{"output_type": "stream", "name": "stdout", "text": ["мутация ENV-25\n"]}]
    assert _p2_outputs_violations(mutated) == [victim]
    assert _p2_outputs_violations(cur) == []


def test_inv_4_p2_later_edit_is_outputs_only_and_live():
    """ENV-25 (защита записи P2_LATER_EDITS): коммит ENV-09e-p2 меняет П2 относительно своего родителя только
    outputs/execution_count code-ячеек и — одну строку SEED в первой code-ячейке; id, порядок, тип, metadata,
    markdown и source остальных ячеек — как у родителя (markdown-ключ V6 добавлен раньше слоя и проверен INV-4 выше).
    Запись живая: outputs слоя отличаются от родителя; слой, отключённый на родителе коммита ENV-09e-p2, делает INV-4
    красным (ENV-63a: звено ENV-37c новее и проверено отдельно — test_inv_4_p2_37c_layer_is_rename_only_and_live)."""
    sha = _chain_commit(NBP2, P2_LATER_EDITS[NBP2][0])
    assert sha is not None, "нет коммита ENV-09e-p2, меняющего П2 (достижимого из B04_LATER_FROM)"
    assert sha == _chain_commit(NBP2, "ENV-09e"), "последнее изменение П2 в семействе ENV-09 сделал не ENV-09e-p2"
    layer = _nb(NBP2, sha)["cells"]
    # слой сверяется со своим родителем: что именно коммит ENV-09e-p2 поменял в П2 (B04, V6 и другие правки
    # source сделаны раньше слоя и к нему не относятся)
    before = {_cid(c): c for c in _nb(NBP2, f"{sha}^")["cells"]}
    assert _p2_layer_violations(layer, before) == []
    assert any(c.get("outputs") != before[_cid(c)].get("outputs") for c in layer if _cid(c) in before), \
        "запись мертва: outputs слоя совпадают с его родителем"
    parent = _git("rev-parse", f"{sha}^").strip()
    assert _p2_outputs_violations(later_from=parent), "без слоя ENV-09e-p2 INV-4 обязан быть красным"
    # детекторы защиты (слой подменяется в памяти): строка кода, строка SEED вне первой code-ячейки, metadata,
    # markdown — ровно одна ошибка на мутацию
    base_code = [c for c in layer if _cid(c) in before and c["cell_type"] == "code"]
    first, last = _cid(base_code[0]), _cid(base_code[-1])
    md = next(_cid(c) for c in layer if _cid(c) in before and c["cell_type"] == "markdown")

    def run(fn):
        bad = copy.deepcopy(layer)
        fn({_cid(c): c for c in bad})
        return _p2_layer_violations(bad, before)

    def add(by, cid, line):
        by[cid]["source"] = list(_src_lines(by[cid])) + [line]

    for cid, line in ((first, "x = 1\n"), (first, "SEED = 2026\n"), (last, "x = 1\n"), (last, "SEED = 2026\n"),
                      (md, "новое слово\n")):
        errs = run(lambda by, cid=cid, line=line: add(by, cid, line))
        assert len(errs) == 1 and errs[0].startswith(f"{cid}:"), (cid, line, errs)
    errs = run(lambda by: by[first].setdefault("metadata", {}).__setitem__("env25", True))
    assert len(errs) == 1 and errs[0].startswith(f"{first}:"), errs


def _p2_layer_violations(layer, old_by):
    """ENV-25: чем ячейки слоя ENV-09e-p2 отличаются от родителя коммита слоя сверх разрешённого (пустой список =
    норма): code-ячейка — только outputs/execution_count и одна добавленная строка SEED в первой code-ячейке (строки
    родителя не тронуты); markdown — никак; ячейки родителя не удалены."""
    errs, seen_code = [], False
    for c in layer:
        cid = _cid(c)
        o = old_by.get(cid)
        if o is None:        # v6-p2-sample-size-key: markdown-ключ V6, добавлен раньше слоя (проверен INV-4)
            continue
        if c["cell_type"] != o["cell_type"]:
            errs.append(f"{cid}: тип ячейки изменён")
            continue
        diff = sorted(k for k in set(c) | set(o) if k not in P2_REEXEC_KEYS and c.get(k) != o.get(k))
        if c["cell_type"] != "code":
            if diff:
                errs.append(f"{cid}: слой меняет {diff}")
            continue
        if diff:
            bl, cl = _src_lines(o), _src_lines(c)
            seeds = [ln for ln in cl if SEED_LINE.fullmatch(ln.rstrip("\r\n"))]
            ok = (diff == ["source"] and not seen_code and len(cl) == len(bl) + 1 and len(seeds) == 1
                  and [ln for ln in cl if ln not in seeds] == bl)
            if not ok:
                errs.append(f"{cid}: слой меняет {diff} сверх outputs и строки SEED в первой code-ячейке")
        seen_code = True
    return errs


def _p2_37c_layer_violations(layer, old_by):
    """ENV-63a: чем ячейки слоя ENV-37c отличаются от родителя коммита сверх разрешённого (пустой список = норма):
    code-ячейка — только outputs/execution_count; source — только в записанных ячейках P2_37C_RENAMED и ровно заменой
    revenue → revenue_rub (P2_37C_RENAME); ячейки родителя не удалены и не добавлены."""
    errs = []
    for c in layer:
        cid = _cid(c)
        o = old_by.get(cid)
        if o is None:
            errs.append(f"{cid}: ячейка добавлена слоем")
            continue
        if c["cell_type"] != o["cell_type"]:
            errs.append(f"{cid}: тип ячейки изменён")
            continue
        diff = sorted(k for k in set(c) | set(o) if k not in P2_REEXEC_KEYS and c.get(k) != o.get(k))
        if not diff:
            continue
        if diff == ["source"] and cid in P2_37C_RENAMED and _src(c) == _src(o).replace(*P2_37C_RENAME):
            continue
        errs.append(f"{cid}: слой меняет {diff} сверх outputs/execution_count и замены {' → '.join(P2_37C_RENAME)} "
                    f"в записанных ячейках")
    if len(layer) != len(old_by):
        errs.append(f"число ячеек изменено: {len(old_by)} -> {len(layer)}")
    return errs


def test_inv_4_p2_37c_layer_is_rename_only_and_live():
    """ENV-63a (защита звена ENV-37c цепочки эталона outputs П2): коммит ENV-37c меняет П2 относительно своего родителя
    только outputs/execution_count code-ячеек и source четырёх записанных ячеек (P2_37C_RENAMED) — ровно заменой
    revenue → revenue_rub (имя столбца единой схемы данных); id, порядок, тип, metadata и прочие source — как у родителя.
    Звено новее ENV-09e-p2 и есть эффективный эталон (_p2_layer); запись живая: outputs слоя отличаются от родителя,
    и без слоя (B04_LATER_FROM=<родитель слоя>) INV-4 красный. Детекторы (слой подменяется в памяти): строка кода,
    слово в markdown, metadata, тип, источник записанной ячейки сверх замены, удаление ячейки — ровно одна ошибка;
    outputs и execution_count любой code-ячейки, точная замена в записанной ячейке — свободно."""
    sha = _chain_commit(NBP2, P2_37C)
    assert sha is not None, "нет коммита ENV-37c, меняющего П2 (достижимого из B04_LATER_FROM)"
    sha09 = _chain_commit(NBP2, P2_LATER_EDITS[NBP2][0])
    assert sha09 is not None and _is_ancestor(sha09, sha) and sha09 != sha, "звено ENV-37c новее ENV-09e-p2"
    assert _p2_layer()[:1] == (sha,), "эффективный эталон П2 — новейшее звено цепочки (ENV-37c)"
    layer = _nb(NBP2, sha)["cells"]
    before = {_cid(c): c for c in _nb(NBP2, f"{sha}^")["cells"]}
    assert _p2_37c_layer_violations(layer, before) == []
    assert sorted(_cid(c) for c in layer if _cid(c) in before and _src(c) != _src(before[_cid(c)])) == sorted(P2_37C_RENAMED)
    assert {(_cid(c), c["cell_type"]) for c in layer if _cid(c) in P2_37C_RENAMED} == {
        ("ba835665", "markdown"), ("e3594ca8", "markdown"), ("88e689fc", "code"), ("84aec01f", "code")}
    assert any(c.get("outputs") != before[_cid(c)].get("outputs") for c in layer if _cid(c) in before), \
        "запись мертва: outputs слоя совпадают с его родителем"
    parent = _git("rev-parse", f"{sha}^").strip()
    assert _p2_outputs_violations(later_from=parent), "без слоя ENV-37c INV-4 обязан быть красным"
    code = next(_cid(c) for c in layer if _cid(c) in before and c["cell_type"] == "code")
    other_code = next(_cid(c) for c in layer if _cid(c) in before and c["cell_type"] == "code" and _cid(c) not in P2_37C_RENAMED)
    md = next(_cid(c) for c in layer if _cid(c) in before and c["cell_type"] == "markdown" and _cid(c) not in P2_37C_RENAMED)

    def run(fn):
        bad = copy.deepcopy(layer)
        fn({_cid(c): c for c in bad}, bad)
        return _p2_37c_layer_violations(bad, before)

    def add(by, cid, line):
        by[cid]["source"] = list(_src_lines(by[cid])) + [line]

    for fn, cid in (
            (lambda by, nb: add(by, other_code, "x = 1\n"), other_code),
            (lambda by, nb: add(by, "88e689fc", "x = 1\n"), "88e689fc"),                         # записанная code-ячейка
            (lambda by, nb: add(by, md, "новое слово\n"), md),
            (lambda by, nb: add(by, "ba835665", "новое слово\n"), "ba835665"),                 # записанная markdown-ячейка
            (lambda by, nb: by[other_code].setdefault("metadata", {}).__setitem__("env63a", True), other_code),
            (lambda by, nb: by[md].__setitem__("cell_type", "raw"), md),
            (lambda by, nb: by["e3594ca8"].__setitem__("source", _src(by["e3594ca8"]).replace(
                "revenue_rub", "revenue_rub_rub")), "e3594ca8"),                                # замена сверх записанной
            (lambda by, nb: by[md].__setitem__("source", _src(before[md]).replace(*P2_37C_RENAME) + " слово\n"), md),
            (lambda by, nb: nb.pop(), None)):
        errs = run(fn)
        assert len(errs) == 1 and errs[0].startswith(f"{cid}:" if cid else "число ячеек изменено"), (cid, errs)
    for fn in (lambda by, nb: by[other_code].__setitem__("outputs", [
            {"output_type": "stream", "name": "stdout", "text": ["перевыполнение"]}]),
            lambda by, nb: by[code].__setitem__("execution_count", 999),
            lambda by, nb: by["ba835665"].__setitem__("source", list(_src_lines(by["ba835665"]))),
            lambda by, nb: by[md].__setitem__("source", copy.deepcopy(before[md]["source"]))):   # представление — как у родителя
        assert run(fn) == [], fn


# ---------------------------------------------------------------- INV-5 (П2 исполняемость, медленный)
PROBE = "print('PROBE', repr(SHARE_B), repr(P_ERR_PLAN), repr(MARGIN))"
NET_BLOCK = (
    "import socket as _s\n"
    "def _no_net(*a, **k):\n"
    "    raise RuntimeError('сеть запрещена в тесте B04')\n"
    "_s.socket = _no_net\n"
    "_s.create_connection = _no_net\n"
)


def _execute(sources, cwd):
    """Исполнение списка code-источников через nbclient в одном namespace ядра."""
    import nbformat

    nb = nbformat.v4.new_notebook()
    nb.cells = [nbformat.v4.new_code_cell(s) for s in sources]
    path = os.path.dirname(sys.executable) + os.pathsep + os.environ.get("PATH", "")
    return execute_notebook(nb, cwd=cwd, backend="Agg", cell_timeout=600, extra_env={"PATH": path})


def _stdout(nb):
    return "".join(o.get("text", "") for c in nb.cells for o in c.outputs
                   if o.get("output_type") == "stream" and o.get("name") == "stdout")


@pytest.mark.slow
def test_inv_5_p2_exec_prefix_and_516ba9a6():
    """INV-5: П2 исполняется от первой code-ячейки до b04a5b04 и затем 516ba9a6 (cwd = папка П2,
    MPLBACKEND=Agg, socket заблокирован, таймаут 600 с). Ошибок нет; в stdout 5 строк-префиксов;
    N для guardrail совпадает (±1) с независимым расчётом по формуле."""
    from scipy.stats import norm

    p2_dir = (ROOT / NBP2).parent
    cells = _nb(NBP2)["cells"]
    ids = [_cid(c) for c in cells]
    stop = ids.index("b04a5b04")
    sources = [NET_BLOCK]
    sources += [_src(c) for c in cells[:stop + 1] if c.get("cell_type") == "code"]
    sources += [_src(_find_cell(cells, "516ba9a6"))]
    sources += [PROBE]
    nb = _execute(sources, p2_dir)  # nbclient бросит CellExecutionError при ошибке ячейки
    out = _stdout(nb)
    prefixes = ["N для guardrail", "N по плану дизайна", "Мощность NI", "Относительная граница", "NI на данных"]
    lines = out.splitlines()
    missing = [p for p in prefixes if not any(line.startswith(p) for line in lines)]
    assert not missing, f"нет строк-префиксов в stdout: {missing}\n{out[-1500:]}"

    n_line = next(line for line in lines if line.startswith("N для guardrail"))
    n_printed = int(re.sub(r"[\s, _]", "", n_line.split(":", 1)[1]))
    probe = next(line for line in lines if line.startswith("PROBE")).split()
    share_b, p_err, margin = float(probe[1]), float(probe[2]), float(probe[3])
    alpha, power = 0.05, 0.8
    za, zb = norm.ppf(1 - alpha), norm.ppf(power)
    n_indep = math.ceil((za + zb) ** 2 * (p_err * (1 - p_err) / (1 - share_b) + p_err * (1 - p_err) / share_b)
                        / margin ** 2)
    print(f"\nN printed={n_printed}, N независимо={n_indep}; SHARE_B={share_b} P_ERR_PLAN={p_err} MARGIN={margin}")
    print("stdout:\n" + out)
    assert abs(n_printed - n_indep) <= 1, f"N для guardrail {n_printed} != независимый {n_indep}"


@pytest.mark.slow
def test_inv_5_nb04_new_code_cell_runs_in_clean_namespace():
    """INV-5: новая code-ячейка раздела 04 исполняется в чистом namespace (без сети)."""
    cells = _nb(NB04)["cells"]
    _, sec = _section_cells(cells)
    code = [_src(c) for c in sec if c.get("cell_type") == "code"]
    assert code, "в разделе 04 нет code-ячеек"
    _execute([NET_BLOCK] + code, (ROOT / NB04).parent)


def _nums(text):
    """Токены чисел markdown (опорные фразы num_explained вырезает вызывающий до `_nums`); у токена, за которым стоит «%», суффикс «%» сохраняется (Q11)."""
    text = re.sub(r"\]\([^)]*\)", "", text)
    return {m.group(0) + ("%" if text[m.end():m.end() + 1] == "%" else "")
            for m in NUM_RE.finditer(text)}


def _derivations(tok, name=None, idx=None):
    """Q11: производные по правилу спеки — у токена с «%» ("id", "pct"), без «%» ("id",);
    исключения — Q11_T2_DERIVATIONS по ключу (ноутбук, индекс ячейки, токен)."""
    return Q11_T2_DERIVATIONS.get((name, idx, tok)) or (("id", "pct") if tok.endswith("%") else ("id",))


def _t2_unconfirmed(md_cells, src_cells, name="04", indices=None):
    """Q11: множество (name, токен) чисел markdown-ячеек `md_cells`, не подтверждённых по значению выводами
    code-ячеек `src_cells` (numcheck). Токены берутся по каждой ячейке отдельно; `indices` — индексы ячеек
    в ноутбуке для ключа Q11_T2_DERIVATIONS (по умолчанию позиции в `md_cells`), поэтому исключение «abs»
    действует только в ячейке с индексом из карты."""
    indices = list(range(len(md_cells))) if indices is None else list(indices)
    assert len(indices) == len(md_cells)
    actual = set()
    for i, c in zip(indices, md_cells):
        for n in _nums(num_explained.strip(_src(c), name)):
            # сверка по значению с допуском по последнему знаку (tests/numcheck.py, Q11)
            if numcheck.unconfirmed([n], src_cells, _derivations(n, name, i)):
                actual.add((name, n))
    return actual


def _t2_actual():
    """Q11: T2 на реальных ячейках: раздел 04 (markdown по отдельности, индексы ноутбука) и новые ячейки П2
    (markdown b04a5b01, b04a5b05 против code b04a5b02..04). Проверяет опорные фразы Q11_T2_DERIVATIONS."""
    cells = _nb(NB04)["cells"]
    _, sec = _section_cells(cells)
    code04 = [c for c in sec if c.get("cell_type") == "code"]
    md_idx = [i for i, c in enumerate(cells) if c.get("cell_type") == "markdown" and any(c is x for x in sec)]
    # опорная фраза каждого исключения Q11_T2_DERIVATIONS: токен — на месте «Δ₁/δ = -токен» в названной ячейке
    for (name, idx, tok) in Q11_T2_DERIVATIONS:
        assert idx in md_idx, f"ячейка {idx} не markdown раздела 04"
        assert f"\\Delta_1/\\delta = -{tok}" in _src(cells[idx]), f"в ячейке {idx} нет опорной фразы «Δ₁/δ = -{tok}»"
    cp = _nb(NBP2)["cells"]
    code_p2 = [_find_cell(cp, i) for i in ("b04a5b02", "b04a5b03", "b04a5b04")]
    md_p2 = [_find_cell(cp, i) for i in ("b04a5b01", "b04a5b05")]
    return (_t2_unconfirmed([cells[i] for i in md_idx], code04, "04", md_idx)
            | _t2_unconfirmed(md_p2, code_p2, "П2"))


def test_inv_5_numbers_in_new_markdown_appear_in_outputs():
    """INV-5: каждое число в новых markdown-ячейках 04 и П2 есть в outputs новых code-ячеек того же
    ноутбука. Номера занятий в ссылках — в tests/num_explained.py (Q16)."""
    assert not num_explained.errors("04")
    # 04: раздел (markdown и code), outputs новых code-ячеек раздела
    actual = _t2_actual()
    missing = sorted(actual - set(Q11_UNCONFIRMED))
    assert not missing, "числа в markdown без вывода:\n" + "\n".join(f"{a}: «{b}»" for a, b in missing)
    stale = sorted(set(Q11_UNCONFIRMED) - actual)
    assert not stale, f"устаревшие записи Q11_UNCONFIRMED: {stale}"


def test_inv_7_forward_links_30_on_commit_d67f29a():
    """INV-7(b): на коммите B04 (d67f29a) ссылок вперёд ровно 30, все с маркером «позже в курсе»;
    относительно ece0f4b (счёт B03) новые пары — ровно {02→04, 04→05, 04→08, 04→П2, 04→П4}.
    Точный счёт — только на коммите задачи через git show (соглашение tests/README.md)."""
    from collections import Counter
    import test_B03 as b3  # детектор ссылок вперёд (тот же, что в B03 INV-3)

    forward, failures = b3.forward_report(B04_COMMIT)
    base, base_fail = b3.forward_report("ece0f4b")
    assert not base_fail, "на ece0f4b уже есть ссылки без маркера"
    print(f"\n{B04_COMMIT}: ссылок вперёд {len(forward)}; ece0f4b: {len(base)}")
    assert len(forward) == 30, f"на {B04_COMMIT} ссылок вперёд {len(forward)} != 30"
    assert not failures, "\n".join(failures)
    cf, cb = Counter(forward), Counter(base)
    assert not (cb - cf), f"пары, пропавшие относительно ece0f4b: {cb - cf}"
    new = cf - cb
    expected = Counter({("02", "04"), ("04", "05"), ("04", "08"), ("04", "П2"), ("04", "П4")})
    print("новые пары относительно ece0f4b:", sorted(new.elements()))
    assert new == expected, f"новые пары {sorted(new.elements())} != {sorted(expected.elements())}"


# ---------------------------------------------------------------- INV-6 (П4)
def test_inv_6_p4_cell_003_legend():
    """INV-6: cell-003 содержит «0.2 п.п.», «mSPRT», «14» и URL-04."""
    c = _src(_find_cell(_nb(NBP4)["cells"], "cell-003"))
    for term in ["0.2 п.п.", "mSPRT", "14", URL04]:
        assert term in c, f"в cell-003 нет «{term}»"


def test_inv_6_p4_cell_058_and_087():
    """INV-6: cell-058 не содержит «всё выполнено»; cell-087 содержит +0.43, +0.34, +0.36, 0.2 п.п.,
    а каждое из трёх чисел есть в выводе cell-086."""
    cells = _nb(NBP4)["cells"]
    assert "всё выполнено" not in _src(_find_cell(cells, "cell-058")), "в cell-058 осталось «всё выполнено»"
    c87 = _src(_find_cell(cells, "cell-087"))
    out86 = _out_text(_find_cell(cells, "cell-086"))
    for term in ["+0.43", "+0.34", "+0.36", "0.2 п.п."]:
        assert term in c87, f"в cell-087 нет «{term}»"
    for term in ["+0.43", "+0.34", "+0.36"]:
        assert term in out86, f"«{term}» нет в выводе cell-086: {out86[:300]!r}"


# ---------------------------------------------------------------- INV-7 (регрессия, ADR, сборка)
def test_inv_7_adr_0005_terms():
    """INV-7: ADR 0005 существует и содержит «позиция по умолчанию», «non-inferiority», «гейткипинг», «вопрос 5»."""
    assert ADR5.exists(), "нет docs/decisions/0005-guardrail-position.md"
    low = ADR5.read_text(encoding="utf-8").lower()
    for term in ["позиция по умолчанию", "non-inferiority", "гейткипинг", "вопрос 5"]:
        assert term in low, f"в ADR 0005 нет «{term}»"


def test_inv_7_build_site_exit_zero(built_site):
    """INV-7: python site/build_site.py возвращает 0."""
    r = built_site.proc
    assert r.returncode == 0, f"build_site код {r.returncode}\nstderr:{r.stderr[-1500:]}"
