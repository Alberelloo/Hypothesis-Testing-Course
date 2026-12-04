"""Тесты Q13: лекция 17 — две пары (3 ч), часы Курса I 42 → 43.5 ч (specs/Q13.md, INV-1…INV-7;
ревизии 1 и 2 спеки).

Конвенции tests/README.md (регрессионные тесты задачи Qxx):
- объекты задачи — коммиты с темой «Q13:»; BASE = родитель первого из них (1128f22^ = bb6243b);
- REV = последний коммит «Q13:», меняющий *.ipynb (1128f22); env Q13_REV переопределяет REV
  (Q13_REV=1128f22^ — состояние до задачи; INV-1…INV-6 на нём обязаны падать, INV-7 — нет);
- файлы читаются через git show REV:…, ноутбуки — через json; сети нет;
- отступление от соглашения: модуль tests/test_B07c.py для детектора INV-6 берётся из последнего
  коммита «Q13:», который его меняет (c3a5c44). В REV (1128f22) у модуля ещё нет check_head_prefix:
  её вводит ревизия 2 спеки и коммит c3a5c44;
- сверх спеки тестов нет. Пометка slow стоит на подпроцессных проверках INV-7 (пять поимённых тестов и
  suite-проверка): вложенные прогоны корпуса (test_B17site запускает `tests/ -m "not slow"`) иначе входят
  сюда же и зацикливаются. Быстрые INV-1…INV-6 и сборка сайта в них не рекурсивны.
"""
import ast
import copy
import difflib
import importlib.util
import json
import os
import re
import subprocess
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
C1 = "1. Дизайн и анализ экспериментов"
L17 = f"{C1}/17. AB тесты в компаниях"
LEC = f"{L17}/lecture.ipynb"
LEC_README = f"{L17}/README.md"
COURSE_README = f"{C1}/README.md"
PLAN = "PLAN.md"
ADR7 = "docs/decisions/0007-prerequisites-and-hours.md"
ADR19 = "docs/decisions/0019-b15-sessions-fast.md"
BREAK = "b15-session-break"
X17 = "Надёжность платформы"
PARENT_B07C = "5a1bf4b^"
B64 = re.compile(r"""data:[^)\s"']*;base64,[A-Za-z0-9+/=]+""")
LINK_RE = re.compile(r"\[([^\]]*)\]\([^)]*\)")

# Литералы R1 (specs/Q13.md), дословно.
OBJEM_LIT = ("**Объём:** 22 занятия · 43.5 ч (17 лекций · 31.5 ч, 5 семинаров · 12 ч); "
             "с двумя планируемыми семинарами — 24 занятия · 46.5 ч.")
NORM_LIT = ("Время — аудиторная норма: пара = 1.5 ч, занятие длится 1 или 2 пары (всего 29 пар; "
            "с планируемыми семинарами — 31). Критерий — ADR 0007, ревизии B29 и Q13. "
            "Самостоятельная практика сверх этого не учтена.")
PLAN_RULE_LIT = ("Правило объёма: **одна пара = 1,5 ч**; занятие — 1 пара, 2 пары (3 ч) — только по критерию "
                 "ADR 0007 (ревизии B29 и Q13). Больше 2 пар занятие не занимает.")
ITOG_LIT = {
    "Теоретический блок": "17 занятий · 31.5 ч",
    "Практический блок": "7 занятий · 15 ч",
    "Итого": "24 занятия · 46.5 ч",
}
# Шаблон ячейки разреза (specs/Q09.md, «Ячейка разреза»), литерал как в test_Q09.py.
TEMPLATE = (
    "## Конец первой пары\n"
    "\n"
    "Вторая пара начинается с раздела «{X}». Состав пар — в README занятия, раздел «Две пары».\n"
    "\n"
    "Чтобы продолжить в новой сессии (Colab сбрасывает среду между сессиями), сначала выполните все ячейки выше: выделите эту ячейку и выберите\n"
    "в Colab «Runtime → Run before» (в русском интерфейсе — меню «Среда выполнения»), в JupyterLab «Run → Run All Above Selected Cell», в VS Code «Execute Above Cells».\n"
    "Если выше есть ячейки «Решение», они тоже выполнятся и заменят ваши функции эталонными."
)
# Метрика доли и пороги R4 (Q13).
SHARE_CANDIDATES = {  # имя: (id ячейки, с которой начинается правая часть, X)
    "A": ("cell-025", "Параллельность тестов"),
    "B": ("cell-031", "Пересечения тестов"),
    "C": ("cell-055", "Надёжность платформы"),
}
SHARE_SPEC = {"A": 0.269, "B": 0.342, "C": 0.663}
WHITELIST = {
    "tests/hours_canon.py", f"{C1}/README.md", "PLAN.md", f"{L17}/README.md", f"{L17}/lecture.ipynb",
    ADR7, ADR19, "tests/test_B29.py", "tests/test_B08.py", "tests/test_B07c.py", "tests/test_B07a.py",
    "tests/test_Q13.py", "tests/README.md", "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md", "specs/Q13.md",
    "reports/coder-Q13.md", "reports/tester-Q13.md", "reports/reviewer-Q13.md",
}
# Строки, которые разрешено удалять из тестов (список «Плана», шаг 5), точное совпадение после strip().
ALLOWED_REMOVED = {
    "tests/test_B29.py": {
        'TWO_PAIR = {"02", "05", "12", "П3", "П4", "П7"}',
        'return text.split("## Ревизия B29", 1)[1]',
        'assert expect == [(22, 42.0), (17, 30.0), (5, 12.0), (24, 45.0)], expect',
        'assert tot == (24, pytest.approx(45.0, abs=EPS))',
    },
    "tests/test_B08.py": {
        'assert th == (17, pytest.approx(30.0, abs=EPS))',
        'assert tot == (24, pytest.approx(45.0, abs=EPS))',
        'assert pairs == [("22", "42"), ("17", "30"), ("5", "12"), ("24", "45")], pairs',
        'assert got[3] == (24, pytest.approx(45.0, abs=EPS))',
    },
    "tests/test_B07a.py": {
        '7 занятий · 15 ч, итого 24 занятия · 45 ч."""',
        '"""INV-6: строка «Объём» равна суммам таблиц README курса (22 занятия, 42 ч; 17 лекций, 30 ч;',
        '5 семинаров, 12 ч; с планируемыми — 24 занятия, 45 ч)."""',
    },
    "tests/test_B07c.py": {
        '"""Тесты B07c: эксперимент-ревью дизайн-дока в конце лекции 17 и часы 17 (1.5 ч после B29).',
        'assert times == ["1.5"], f"[{REV}] **Время:** в README 17: {times}"',
        'assert rows["17"]["Время (ч)"] == "1.5", f"[{REV}] README курса, строка 17: {rows[\'17\']}"',
        'assert plan_rows["17"]["Время (ч)"] == "1.5", f"[{REV}] PLAN I.17: {plan_rows[\'17\']}"',
    },
}


# ---------------------------------------------------------------- git и ревизии
def git_bytes(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT,
                          capture_output=True, check=True).stdout


def git(*args):
    return git_bytes(*args).decode("utf-8")


def resolve(rev):
    return git("rev-parse", rev).strip()


def blob_bytes(rev, rel):
    return git_bytes("show", f"{rev}:{rel}")


def blob(rev, rel):
    return blob_bytes(rev, rel).decode("utf-8")


_Q13 = git("log", "--reverse", "--format=%H", "--grep=^Q13:").split()
FIRST_Q13 = _Q13[0]
LAST_Q13 = _Q13[-1]
BASE = resolve(f"{FIRST_Q13}^")
REV = resolve(os.environ["Q13_REV"]) if os.environ.get("Q13_REV") else \
    git("log", "-1", "--format=%H", "--grep=^Q13:", "--", "*.ipynb").strip()
B07C_LAST = git("log", "-1", "--format=%H", "--grep=^Q13:", "--", "tests/test_B07c.py").strip()


# ---------------------------------------------------------------- парсинг
def nb_of(rev, rel=LEC):
    return json.loads(blob(rev, rel))


def cells_of(rev, rel=LEC):
    return nb_of(rev, rel)["cells"]


def _j(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _src(c):
    return _j(c.get("source", ""))


def _is_break(c):
    return c.get("id") == BREAK or c.get("metadata", {}).get("id") == BREAK


def _n(c):
    return len(B64.sub("", _src(c))) if c.get("cell_type") in ("markdown", "code") else 0


def canon(rev):
    ns = {}
    exec(compile(blob(rev, "tests/hours_canon.py"), "hours_canon", "exec"), ns)
    return ns


def table_rows(text):
    """Строки таблиц с шапкой «№» / «I.№»: список (номер, {заголовок: значение}). Вне таблицы шапка сбрасывается."""
    out, header = [], None
    for line in text.split("\n"):
        if not line.startswith("|"):
            header = None
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells and cells[0] in ("№", "I.№"):
            header = cells
            continue
        if header and cells and re.fullmatch(r"(I\.)?(\d\d|П\d)", cells[0]):
            out.append((cells[0], dict(zip(header, cells))))
    return out


def changes(a_text, b_text):
    """Не-равные блоки difflib по строкам: [(tag, старые строки, новые строки)]."""
    a, b = a_text.split("\n"), b_text.split("\n")
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    return [(tag, a[i1:i2], b[j1:j2]) for tag, i1, i2, j1, j2 in sm.get_opcodes() if tag != "equal"]


def num(s):
    return float(s.replace("*", "").strip())


def _h_titles(cells):
    """H (правило test_B15a / R5): все строки source markdown-ячеек с префиксом «## », [t](url) → t,
    strip(), исключение «Конец первой пары»; code не сканируется."""
    out = []
    for c in cells:
        if c.get("cell_type") != "markdown":
            continue
        for ln in _src(c).split("\n"):
            if ln.startswith("## "):
                title = LINK_RE.sub(r"\1", ln[3:]).strip()
                if title != "Конец первой пары":
                    out.append(title)
    return out


def shares(rev):
    """Доли A/B/C по метрике R4 (markdown + code, без base64, source): сумма до границы / сумма всего."""
    cells = cells_of(rev)
    tot = sum(_n(c) for c in cells)
    out = {}
    for name, (cell_id, x) in SHARE_CANDIDATES.items():
        pos = [i for i, c in enumerate(cells) if c.get("id") == cell_id]
        assert len(pos) == 1, f"[{rev}] ячеек {cell_id}: {len(pos)}"
        b = pos[0]
        assert _src(cells[b]).split("\n", 1)[0] == f"## {x}", f"[{rev}] первая строка {cell_id}"
        out[name] = sum(_n(c) for c in cells[:b]) / tot
    return out


def load_b07c_module():
    """tests/test_B07c.py из коммита B07C_LAST (c3a5c44), через importlib (см. шапку)."""
    src = blob(B07C_LAST, "tests/test_B07c.py")
    spec = importlib.util.spec_from_loader("test_B07c_q13_detector", loader=None)
    mod = importlib.util.module_from_spec(spec)
    mod.__file__ = str(ROOT / "tests" / "test_B07c.py")
    exec(compile(src, mod.__file__, "exec"), mod.__dict__)
    return mod


def _pytest_env():
    return {k: v for k, v in os.environ.items() if k != "Q13_REV"}


def _run_pytest(*args):
    return subprocess.run([sys.executable, "-m", "pytest", *args, "-q", "-p", "no:cacheprovider"],
                          cwd=ROOT, capture_output=True, text=True, encoding="utf-8", env=_pytest_env())


# ---------------------------------------------------------------- INV-1 (структурный, канон)
def test_inv_1_canon_pairs_17_is_2_others_unchanged():
    cr, cb = canon(REV), canon(BASE)
    assert cr["PAIRS"]["17"] == 2, cr["PAIRS"]["17"]
    assert cb["PAIRS"]["17"] == 1, cb["PAIRS"]["17"]
    assert set(cr["PAIRS"]) == set(cb["PAIRS"])
    assert {k: v for k, v in cr["PAIRS"].items() if k != "17"} == {k: v for k, v in cb["PAIRS"].items() if k != "17"}
    assert cr["PLANNED_PAIRS"] == cb["PLANNED_PAIRS"], (cr["PLANNED_PAIRS"], cb["PLANNED_PAIRS"])


def test_inv_1_canon_literal_lines_and_itog_equal_spec_r1():
    cr = canon(REV)
    assert cr["OBJEM_LINE"] == OBJEM_LIT, cr["OBJEM_LINE"]
    assert cr["NORM_LINE"] == NORM_LIT, cr["NORM_LINE"]
    assert cr["PLAN_RULE_LINE"] == PLAN_RULE_LIT, cr["PLAN_RULE_LINE"]
    assert cr["ITOG"] == ITOG_LIT, cr["ITOG"]


def test_inv_1_canon_sums_and_numbers_from_text():
    cr = canon(REV)
    H, PH = cr["HOURS"], cr["PLANNED_HOURS"]
    assert sum(H[k] for k in cr["LECTURES"]) == pytest.approx(31.5)
    assert sum(H[k] for k in cr["SEMINARS"]) == pytest.approx(12.0)
    assert sum(H.values()) == pytest.approx(43.5)
    assert sum(H.values()) + sum(PH.values()) == pytest.approx(46.5)
    assert sum(cr["PAIRS"].values()) == 29
    assert sum(cr["PAIRS"].values()) + sum(cr["PLANNED_PAIRS"].values()) == 31
    # числа из текста совпадают с суммами по значению
    objem = [(int(n), float(h)) for n, h in re.findall(r"(\d+) \w+ · ([\d.]+) ч", cr["OBJEM_LINE"])]
    assert objem == [(22, pytest.approx(43.5)), (17, pytest.approx(31.5)), (5, pytest.approx(12.0)),
                     (24, pytest.approx(46.5))], objem
    norm = [(int(a), int(b)) for a, b in re.findall(r"всего (\d+) пар; .*? — (\d+)\)", cr["NORM_LINE"])]
    assert norm == [(29, 31)], norm
    itog = {k: [(int(n), float(h)) for n, h in re.findall(r"(\d+) \w+ · ([\d.]+) ч", v)] for k, v in cr["ITOG"].items()}
    assert itog["Теоретический блок"] == [(len(cr["LECTURES"]), pytest.approx(31.5))]
    assert itog["Практический блок"] == [(len(cr["SEMINARS"]) + len(cr["PLANNED_PAIRS"]),
                                          pytest.approx(12.0 + sum(PH.values())))]
    assert itog["Итого"] == [(24, pytest.approx(46.5))]


# ---------------------------------------------------------------- INV-2 (структурный, копии)
def test_inv_2_passport_17_has_single_3h_and_rest_unchanged():
    base_lines = [l for l in blob(BASE, LEC_README).split("\n") if "**Время:**" in l]
    rev_lines = [l for l in blob(REV, LEC_README).split("\n") if "**Время:**" in l]
    assert len(rev_lines) == 1, rev_lines
    assert [num(x) for x in re.findall(r"\*\*Время:\*\*\s*([\d.]+)\s*ч", rev_lines[0])] == [3.0]
    assert rev_lines[0] == base_lines[0].replace("**Время:** 1.5 ч", "**Время:** 3 ч"), (base_lines, rev_lines)


def test_inv_2_course_readme_row_17_time_objem_and_norm_lines():
    text = blob(REV, COURSE_README)
    rows = dict(table_rows(text))
    assert num(rows["17"]["Время (ч)"]) == 3.0, rows["17"]
    lines = text.split("\n")
    idx = [i for i, l in enumerate(lines) if l.startswith("**Объём:**")]
    assert len(idx) == 1, idx
    cr = canon(REV)
    assert lines[idx[0]] == cr["OBJEM_LINE"]
    assert lines[idx[0] + 1] == cr["NORM_LINE"]


def test_inv_2_plan_rule_line_i17_and_itog_kurs1_equal_canon_kurs2_unchanged():
    cr = canon(REV)
    plan_rev, plan_base = blob(REV, PLAN), blob(BASE, PLAN)
    assert plan_rev.split("\n")[5] == cr["PLAN_RULE_LINE"], plan_rev.split("\n")[5]
    i17 = dict((n, r) for n, r in table_rows(plan_rev) if n == "I.17")["I.17"]
    assert num(i17["Время (ч)"]) == 3.0, i17

    def itog(text):
        sec = text.split("## Итог", 1)[1].split("\n## ", 1)[0]
        out = {}
        for line in sec.split("\n"):
            if not line.startswith("|"):
                continue
            cells = [c.strip().replace("*", "") for c in line.strip().strip("|").split("|")]
            if len(cells) == 3 and cells[0]:
                out[cells[0]] = cells
        return out

    ir, ib = itog(plan_rev), itog(plan_base)
    for label, value in cr["ITOG"].items():
        assert ir[label][1] == value, (label, ir[label])
        assert ir[label][2] == ib[label][2], f"Курс II «{label}» изменился: {ir[label]} vs {ib[label]}"


def test_inv_2_hour_sums_course_readme_and_plan_equal_canon():
    cr = canon(REV)
    course_rows = [(n, num(r["Время (ч)"])) for n, r in table_rows(blob(REV, COURSE_README))]
    assert len(course_rows) == 22, len(course_rows)
    assert sum(h for _, h in course_rows) == pytest.approx(sum(cr["HOURS"].values()))
    plan_rows = [(n, num(r["Время (ч)"])) for n, r in table_rows(blob(REV, PLAN)) if n.startswith("I.")]
    assert len(plan_rows) == 24, len(plan_rows)
    assert sum(h for _, h in plan_rows) == pytest.approx(sum(cr["HOURS"].values()) + sum(cr["PLANNED_HOURS"].values()))
    theory = [h for n, h in plan_rows if re.fullmatch(r"I\.\d\d", n)]
    assert sum(theory) == pytest.approx(31.5)


def test_inv_2_diff_course_readme_exactly_three_lines_plan_exactly_four():
    course_ops = changes(blob(BASE, COURSE_README), blob(REV, COURSE_README))
    assert all(tag == "replace" and len(o) == len(n) for tag, o, n in course_ops), course_ops
    new = [l for _, _, n in course_ops for l in n]
    assert len(new) == 3, new
    cr = canon(REV)
    assert cr["OBJEM_LINE"] in new and cr["NORM_LINE"] in new
    assert "| 17 | Культура тестирования | A/B тесты в компаниях | 3 | ✅ |" in new, new

    plan_ops = changes(blob(BASE, PLAN), blob(REV, PLAN))
    assert all(tag == "replace" and len(o) == len(n) for tag, o, n in plan_ops), plan_ops
    pnew = [l for _, _, n in plan_ops for l in n]
    assert len(pnew) == 4, pnew
    assert cr["PLAN_RULE_LINE"] in pnew
    assert any(l.startswith("| I.17 |") and l.endswith("| 3 | ✅ |") for l in pnew), pnew


def test_inv_2_diff_readme_17_passport_and_one_insert_only():
    base, rev = blob(BASE, LEC_README), blob(REV, LEC_README)
    ops = changes(base, rev)
    assert [t for t, _, _ in ops] == ["replace", "insert"], [t for t, _, _ in ops]
    assert len(ops[0][1]) == 1 and "**Время:**" in ops[0][1][0], ops[0]
    ins = [l for l in ops[1][2] if l.strip()]  # пустые строки-разделители difflib может отнести к вставке
    assert ins and ins[0] == "## Две пары", ins[:2]
    assert len(ins) == 3, ins
    assert ins[1].startswith("- **Пара 1:** ") and ins[2].startswith("- **Пара 2:** "), ins


# ---------------------------------------------------------------- INV-3 (контентный, ADR 0007)
def _adr_status_lines(text):
    return [l for l in text.split("\n") if l.startswith("**Статус:**")]


def test_inv_3_adr7_status_line_mentions_revision_q13():
    lines = _adr_status_lines(blob(REV, ADR7))
    assert len(lines) == 1, lines
    assert "ревизия Q13" in lines[0], lines[0]


def test_inv_3_adr7_heading_q13_once_and_after_b29():
    text = blob(REV, ADR7)
    assert text.count("## Ревизия Q13") == 1, text.count("## Ревизия Q13")
    assert text.index("## Ревизия B29") < text.index("## Ревизия Q13")


def _adr7_prefix_matches_base(rev_prefix, base_text):
    """Круг 2 (указание координатора): пустая строка-разделитель перед «## Ревизия Q13» — часть вставки
    (Markdown требует пустую строку перед заголовком), поэтому хвост prefix нормализуется до одного «\\n».
    Строка статуса фильтруется с обеих сторон. Любое другое отличие текста до заголовка — FAIL."""
    def drop(t):
        return "\n".join(l for l in t.split("\n") if not l.startswith("**Статус:**"))

    return drop(rev_prefix.rstrip("\n") + "\n") == drop(base_text)


def test_inv_3_adr7_text_before_q13_heading_equals_base_without_status():
    base, rev = blob(BASE, ADR7), blob(REV, ADR7)
    prefix = rev[:rev.index("## Ревизия Q13")]
    assert _adr7_prefix_matches_base(prefix, base), \
        "текст до «## Ревизия Q13» отличается от BASE (кроме строки статуса и разделителя перед заголовком)"


def test_inv_3_detector_changed_word_before_heading_fails():
    """Детектор (круг 2): изменённое слово в тексте до заголовка Q13 должно давать FAIL сравнения."""
    base, rev = blob(BASE, ADR7), blob(REV, ADR7)
    prefix = rev[:rev.index("## Ревизия Q13")]
    mutant = prefix.replace("## Контекст", "## Контекст2", 1)
    assert mutant != prefix, "мутант не изменил текст (нет «## Контекст» в префиксе)"
    assert not _adr7_prefix_matches_base(mutant, base)


def test_inv_3_adr7_q13_section_terms_and_row_17():
    text = blob(REV, ADR7)
    sec = text[text.index("## Ревизия Q13"):]
    assert "| 17 | 2 | 3 |" in sec
    for term in ["R2 (в)", "2026-12-03", "43.5 ч", "46.5 ч", "29 пар", "31 пара", "31.5 ч", "ADR 0019"]:
        assert term in sec, f"в разделе Q13 нет «{term}»"


def test_inv_3_adr7_b29_table_with_q13_row_17_equals_canon():
    text = blob(REV, ADR7)
    b29 = text[text.index("## Ревизия B29"):text.index("## Ревизия Q13")]
    q13 = text[text.index("## Ревизия Q13"):]
    rows_b29 = re.findall(r"^\| (\d\d|П\d) \| (\d) \| ([\d.]+) \|\s*$", b29, re.M)
    rows_q13 = re.findall(r"^\| (\d\d|П\d) \| (\d) \| ([\d.]+) \|\s*$", q13, re.M)
    assert len(rows_b29) == 24, f"строк таблицы B29: {len(rows_b29)}"
    assert len(rows_q13) == 1 and rows_q13[0][0] == "17", rows_q13
    got = {n: (int(p), float(h)) for n, p, h in rows_b29}
    got.update({n: (int(p), float(h)) for n, p, h in rows_q13})
    cr = canon(REV)
    pairs = {**cr["PAIRS"], **cr["PLANNED_PAIRS"]}
    hours = {**cr["HOURS"], **cr["PLANNED_HOURS"]}
    assert set(got) == set(pairs), (sorted(got), sorted(pairs))
    for k in pairs:
        assert got[k] == (pairs[k], pytest.approx(hours[k])), (k, got[k], pairs[k], hours[k])


# ---------------------------------------------------------------- INV-4 (структурный и контентный, разрез)
def test_inv_4_one_break_cell_in_17_fields_and_source():
    cells = cells_of(REV)
    idx = [i for i, c in enumerate(cells) if _is_break(c)]
    assert len(idx) == 1, f"ячеек разреза в 17 на REV: {len(idx)}"
    c = cells[idx[0]]
    assert set(c) == {"cell_type", "id", "metadata", "source"}, sorted(c)
    assert c["cell_type"] == "markdown"
    assert c["id"] == BREAK and c["metadata"] == {"id": BREAK}
    assert nb_of(REV)["nbformat_minor"] == 5
    src = _src(c)
    assert src == TEMPLATE.format(X=X17), "source ячейки разреза не равен шаблону Q09 с X"
    assert not src.endswith("\n")


def test_inv_4_break_cell_position_between_cell054_and_cell055():
    cells = cells_of(REV)
    i = [k for k, c in enumerate(cells) if _is_break(c)][0]
    assert cells[i - 1].get("id") == "cell-054", cells[i - 1].get("id")
    assert cells[i + 1].get("id") == "cell-055", cells[i + 1].get("id")
    assert _src(cells[i + 1]).split("\n", 1)[0] == f"## {X17}"


def test_inv_4_shares_on_base_match_adr_range_and_threshold():
    sh = shares(BASE)
    assert abs(sh["A"] - SHARE_SPEC["A"]) <= 0.01, sh
    assert abs(sh["B"] - SHARE_SPEC["B"]) <= 0.01, sh
    assert 0.40 <= sh["C"] <= 0.70, sh
    assert abs(sh["C"] - SHARE_SPEC["C"]) <= 0.01, sh


def test_inv_4_adr19_section_terms_and_three_shares_match_recomputed():
    text = blob(REV, ADR19)
    assert "## Решение (Q13)" in text, "нет раздела «## Решение (Q13)»"
    sec = text[text.index("## Решение (Q13)"):]
    for term in ["без встроенных base64-картинок", "[0.40; 0.70]", X17]:
        assert term in sec, f"в ADR 0019 нет «{term}»"
    assert re.search("эксперимент-ревью", sec, re.I), "нет «эксперимент-ревью»"
    rows = re.findall(r"^\| ([ABC]) \|.*\| ([\d.]+) \|\s*$", sec, re.M)
    assert sorted(n for n, _ in rows) == ["A", "B", "C"], rows
    sh = shares(BASE)
    for name, val in rows:
        assert abs(float(val) - sh[name]) <= 0.01, f"ADR {name}={val}, пересчёт {sh[name]:.4f}"


def test_inv_4_other_notebooks_break_count_equal_base():
    def paths(rev):
        return [p for p in git("ls-tree", "-r", "--name-only", "-z", rev).split("\0") if p.endswith(".ipynb")]

    def n_break(rev, p):
        return sum(1 for c in cells_of(rev, p) if _is_break(c))

    pr, pb = set(paths(REV)), set(paths(BASE))
    bad = []
    for p in sorted(pr | pb):
        if p == LEC:
            continue
        a = n_break(BASE, p) if p in pb else 0
        b = n_break(REV, p) if p in pr else 0
        if a != b:
            bad.append((p, a, b))
    assert not bad, f"число ячеек разреза в других ноутбуках изменилось: {bad}"


# ---------------------------------------------------------------- INV-5 (структурный, README 17)
def test_inv_5_section_two_pairs_follows_goals_and_has_two_lines():
    lines = blob(REV, LEC_README).split("\n")
    i = [k for k, l in enumerate(lines) if l.strip() == "## Цели занятия"]
    assert len(i) == 1, i
    j = next(k for k in range(i[0] + 1, len(lines)) if lines[k].startswith("## "))
    assert lines[j].strip() == "## Две пары", lines[j]
    end = next((k for k in range(j + 1, len(lines)) if lines[k].startswith("## ")), len(lines))
    nonempty = [l for l in lines[j + 1:end] if l.strip()]
    assert len(nonempty) == 2, nonempty
    assert nonempty[0].startswith("- **Пара 1:** "), nonempty[0]
    assert nonempty[1].startswith("- **Пара 2:** "), nonempty[1]


def test_inv_5_pairs_concatenate_to_H_and_pair2_starts_with_X():
    lines = blob(REV, LEC_README).split("\n")
    j = lines.index("## Две пары")
    nonempty = [l for l in lines[j + 1:] if l.strip()][:2]
    p1 = nonempty[0][len("- **Пара 1:** "):].split("; ")
    p2 = nonempty[1][len("- **Пара 2:** "):].split("; ")
    H = _h_titles(cells_of(REV))
    assert len(H) == 13, f"H на REV: {len(H)}"
    assert H == _h_titles(cells_of(BASE)), "H на REV отличается от H на BASE (кроме разреза)"
    assert p1 + p2 == H, (p1, p2, H)
    assert p2[0] == X17, p2[0]
    assert p1 and all(p1), p1


# ---------------------------------------------------------------- INV-6 (регрессия и границы)
def test_inv_6_nb17_without_break_and_b17task_back_to_base_bytes():
    rev_nb = nb_of(REV)
    raw_base = blob(BASE, LEC)
    cells = rev_nb["cells"]
    idx = [i for i, c in enumerate(cells) if _is_break(c)]
    assert len(idx) == 1, idx
    del cells[idx[0]]
    task = [c for c in cells if c.get("id") == "b17-task"]
    assert len(task) == 1, "ячейки b17-task нет или их несколько"
    old, new = "вне аудиторного времени занятия", "вне 1.5 ч занятия"
    src = task[0]["source"]
    hits = [k for k, ln in enumerate(src) if old in ln] if isinstance(src, list) else ([0] if old in src else [])
    assert len(hits) == 1, f"«{old}» встречается в b17-task строк: {len(hits)}"
    if isinstance(src, list):
        src[hits[0]] = src[hits[0]].replace(old, new)
    else:
        task[0]["source"] = src.replace(old, new)
    assert rev_nb == json.loads(raw_base), "17 на REV без разреза и с откатом b17-task не равен BASE"
    assert json.dumps(rev_nb, indent=1, ensure_ascii=False) + "\n" == raw_base, \
        "сериализация не побайтно равна BASE"


def test_inv_6_b17task_on_rev_has_new_phrase_without_1_5h():
    task = [c for c in cells_of(REV) if c.get("id") == "b17-task"]
    assert len(task) == 1
    s = _src(task[0])
    assert "вне аудиторного времени занятия" in s
    assert "1.5 ч" not in s


def test_inv_6_code_cell_count_equal_base():
    code_rev = sum(1 for c in cells_of(REV) if c.get("cell_type") == "code")
    code_base = sum(1 for c in cells_of(BASE) if c.get("cell_type") == "code")
    assert code_rev == code_base, (code_rev, code_base)
    assert len(cells_of(REV)) == len(cells_of(BASE)) + 1, "ожидалась одна вставленная ячейка разреза"


def test_inv_6_q13_commit_files_within_whitelist_and_no_b29_or_site():
    files = {f for f in git("log", "--grep=^Q13:", "--name-only", "--format=").split("\n") if f}
    assert files, "нет файлов коммитов Q13:"
    outside = sorted(f for f in files if f not in WHITELIST)
    assert not outside, f"файлы вне белого списка: {outside}"
    assert "specs/B29.md" not in files
    assert not any(f.startswith("site/") for f in files)


def _tests_removed_added(rel):
    return changes(blob(BASE, rel), blob(REV, rel))


@pytest.mark.parametrize("rel", sorted(ALLOWED_REMOVED))
def test_inv_6_test_files_changed_only_plan_literals_no_skip(rel):
    base, rev = blob(BASE, rel), blob(REV, rel)
    assert base != rev, f"{rel} не менялся Q13 (детектор)"
    ops = _tests_removed_added(rel)
    removed = [l.strip() for _, o, _ in ops for l in o if l.strip()]
    added = [l.strip() for _, _, n in ops for l in n if l.strip()]
    extra = [l for l in removed if l not in ALLOWED_REMOVED[rel]]
    assert not extra, f"удалены строки вне списка «Плана»: {extra}"
    assert not [l for l in added if re.search(r"skip|xfail", l, re.I)], f"новые skip/xfail в {rel}"
    cnt = lambda t: sum(1 for l in t.split("\n") if re.search(r"\bassert\b", l))  # noqa: E731
    assert cnt(rev) >= cnt(base), f"{rel}: assert {cnt(base)} → {cnt(rev)}"


def test_inv_6_b07c_commit_c3a5c44_removed_lines_only_in_inv1_body():
    """Удалённые строки коммита ревизии 2 — только тело test_inv_1 (вынесено в check_head_prefix)."""
    parent = git("rev-parse", f"{B07C_LAST}^").strip()
    text = git("diff", "-U0", parent, B07C_LAST, "--", "tests/test_B07c.py")
    removed = []
    for m in re.finditer(r"^@@ -(\d+)(?:,(\d+))? \+\d+(?:,\d+)? @@", text, re.M):
        start, cnt = int(m.group(1)), int(m.group(2) or 1)
        removed.extend(range(start, start + cnt))
    tree = ast.parse(blob(parent, "tests/test_B07c.py"))
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "test_inv_1_head_prefix_matches_parent_and_block_order")
    span = set(range(fn.lineno, fn.end_lineno + 1))
    outside = [l for l in removed if l not in span]
    assert not outside, f"удалены строки вне тела test_inv_1: {outside}"


def _cur_nb():
    return cells_of(REV)


def test_inv_6_detector_b07c_check_head_prefix_passes_on_rev():
    mod = load_b07c_module()
    old = cells_of(PARENT_B07C)
    mod.check_head_prefix(old, _cur_nb(), REV)


def _mutant(name, cur, mod):
    m = copy.deepcopy(cur)
    non_break = [i for i, c in enumerate(m) if not mod.is_session_break(c)]
    if name in ("a0", "a30", "a_last"):
        k = {"a0": 0, "a30": 30, "a_last": 61}[name]  # n-1 при n = 62 (ячейки 0–61 до B07c)
        i = non_break[k]
        m[i]["source"] = mod_csrc(m[i]) + "x"
    elif name == "b10":
        i = non_break[10]
        m.insert(i, {"cell_type": "markdown", "metadata": {}, "source": "x"})
    elif name in ("c_other_id", "d_dup"):
        brk = [i for i, c in enumerate(m) if mod.is_session_break(c)]
        assert len(brk) == 1, f"ячеек разреза на REV: {len(brk)}"
        b = brk[0]
        if name == "c_other_id":
            m[b]["id"] = "other"
            m[b]["metadata"] = dict(m[b].get("metadata", {}), id="other")
        else:
            m.insert(b + 1, copy.deepcopy(m[b]))
    return m


def mod_csrc(c):
    s = c.get("source", "")
    return "".join(s) if isinstance(s, list) else s


@pytest.mark.parametrize("name", ["a0", "a30", "a_last", "b10", "c_other_id", "d_dup"])
def test_inv_6_detector_b07c_mutants_raise_assertion(name):
    mod = load_b07c_module()
    old = cells_of(PARENT_B07C)
    mut = _mutant(name, _cur_nb(), mod)
    with pytest.raises(AssertionError):
        mod.check_head_prefix(old, mut, REV)


def test_inv_6_detector_b07c_is_session_break_true_for_exactly_one_cell():
    mod = load_b07c_module()
    n = sum(1 for c in _cur_nb() if mod.is_session_break(c))
    assert n == 1, f"is_session_break на REV: {n} ячеек, ожидалась 1"


# ---------------------------------------------------------------- INV-7 (исполняемость suite)
@pytest.mark.slow
def test_inv_7_named_b07c_inv1_green_on_head():
    r = _run_pytest("tests/test_B07c.py::test_inv_1_head_prefix_matches_parent_and_block_order")
    assert r.returncode == 0, r.stdout[-3000:]


@pytest.mark.slow
def test_inv_7_named_b17a_inv3_b07c_green_on_head():
    r = _run_pytest("tests/test_B17a.py::test_inv_3_b07c_green_on_head")
    assert r.returncode == 0, r.stdout[-3000:]


@pytest.mark.slow
def test_inv_7_named_b17b_inv3_b07c_green_on_head():
    r = _run_pytest("tests/test_B17b.py::test_inv_3_b07c_green_on_head")
    assert r.returncode == 0, r.stdout[-3000:]


@pytest.mark.slow
def test_inv_7_named_b17b_inv5_regression_suites_green_b17a():
    r = _run_pytest("tests/test_B17b.py::test_inv_5_regression_suites_green[B17a]")
    assert r.returncode == 0, r.stdout[-3000:]


@pytest.mark.slow
def test_inv_7_named_q07_inv4_regression_files_not_slow_pass():
    r = _run_pytest("tests/test_Q07.py::test_inv_4_regression_files_not_slow_pass")
    assert r.returncode == 0, r.stdout[-3000:]


def test_inv_7_build_site_returns_zero():
    r = subprocess.run([sys.executable, "site/build_site.py"], cwd=ROOT, capture_output=True,
                       text=True, encoding="utf-8", env=_pytest_env())
    assert r.returncode == 0, r.stderr[-3000:]


@pytest.mark.slow
def test_inv_7_suite_not_slow_no_failures_on_head():
    """Множество падающих тестов на HEAD пусто, значит оно ⊆ множеству на BASE. Сравнение с BASE не
    автоматизировано (нужен отдельный прогон на BASE); здесь — прогон корпуса без test_Q13.py."""
    r = _run_pytest("tests/", "-m", "not slow", "--ignore=tests/test_Q13.py")
    assert r.returncode == 0, r.stdout[-3000:]
