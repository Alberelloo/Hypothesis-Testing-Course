"""Тесты B18: справки DiD и синтетического контроля в П3 (specs/B18.md, INV-1…INV-6; ADR 0021).

Конвенции tests/README.md (регрессионные тесты задачи Bxx):
- объекты задачи — коммиты с темой, начинающейся с «B18:»; BASE = родитель первого из них;
- REV = последний коммит «B18:», меняющий *.ipynb; env B18_REV переопределяет REV (B18_REV=<BASE> —
  проверка детектирующей силы: на BASE INV-1 обязан падать);
- тексты ноутбука, README и спеки читаются с REV через git show, а не из рабочего дерева; сети нет;
- регэксп OLD (B01) и RB (B04) берутся из tests/test_B01.py и tests/test_B04.py разбором через ast;
- файлы задачи = объединение файлов коммитов «B18:» против родителей; белый список задачи — они.
"""
import ast
import json
import os
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath

import pytest

ROOT = Path(__file__).resolve().parents[1]
C1 = "1. Дизайн и анализ экспериментов"
C2 = "2. Causal Inference"
P3 = f"{C1}/П3. Тестирование в оффлайн"
P3_NB = f"{P3}/practice.ipynb"
P3_README = f"{P3}/README.md"
SPEC = "specs/B18.md"
ADR = "docs/decisions/0021-b18-did-synth-scaffold.md"
ADR04 = "docs/decisions/0004-learning-order.md"
TASK = "B18:"
NEW_IDS = ("b18-did", "b18-synth")
BREAK_ID = "b15-session-break"
H2_SECOND_PAIR_FIRST = "## 6. Вторая волна: магазины выбрал бизнес"
LINK_RE = re.compile(r"\[([^\]]*)\]\([^)]*\)")
LESSON_RE = re.compile(r"^(\d{2}|П\d+)\. ")

WAS = ("Две темы мы используем раньше, чем они разбираются в курсе. Кластерные эксперименты подробно идут в "
       "лекции 12, разность разностей (DiD) и синтетический контроль — в Курсе II (занятие 03). Здесь хватит "
       "краткого объяснения, которое дано по месту.")
NOW = ("Две темы подробно разбираются за пределами этой практики: кластерные эксперименты — в лекции 12, "
       "разность разностей (DiD) и синтетический контроль — в Курсе II (занятие 03). Здесь хватит краткого "
       "объяснения по месту: для DiD и синтетического контроля это справки на один экран перед первым применением.")


# ---------------------------------------------------------------- git
def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", check=True).stdout


def _bytes(rev, rel):
    r = subprocess.run(["git", "show", f"{rev}:{rel}"], cwd=ROOT, capture_output=True)
    assert r.returncode == 0, f"файла {rel} нет на ревизии {rev}: {r.stderr.decode('utf-8', 'replace').strip()}"
    return r.stdout


def _text(rev, rel):
    return _bytes(rev, rel).decode("utf-8")


def _files_of(commit):
    return {f for f in _git("show", "--name-only", "--format=", commit).splitlines() if f}


def _task_commits():
    rows = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H\t%s").splitlines()]
    return [h for h, s in rows if s.startswith(TASK)]


COMMITS = _task_commits()
assert COMMITS, "нет коммитов с темой «B18:»"
NB_COMMITS = [h for h in COMMITS if any(f.endswith(".ipynb") for f in _files_of(h))]
assert NB_COMMITS, "нет коммитов «B18:», меняющих *.ipynb"
BASE = f"{COMMITS[0]}^"
REV = os.environ.get("B18_REV") or NB_COMMITS[-1]
TASK_FILES = set().union(*(_files_of(h) for h in COMMITS))


# ---------------------------------------------------------------- разбор ноутбука
def _nb(rev, rel=P3_NB):
    return json.loads(_text(rev, rel))


def _src(cell):
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def _is_new(cell):
    return isinstance(cell.get("id"), str) and cell["id"].startswith("b18-")


def _index(nb, cid):
    idx = [i for i, c in enumerate(nb["cells"]) if c.get("id") == cid]
    assert len(idx) == 1, f"ячеек с id «{cid}» на REV={REV}: {len(idx)}, ожидалась 1"
    return idx[0]


def _new_cell(nb, cid):
    return nb["cells"][_index(nb, cid)]


def _markdown_cells(nb):
    return [_src(c) for c in nb["cells"] if c.get("cell_type") == "markdown"]


# ---------------------------------------------------------------- спека
def _spec_blocks(rev):
    """Fenced-блоки ```text из раздела «Требуемый результат» (ожидается 2: did, synth)."""
    blocks = re.findall(r"```text\n(.*?)```", _text(rev, SPEC), flags=re.S)
    out = []
    for b in blocks:
        assert b.endswith("\n"), "fenced-блок спеки без завершающего перевода строки перед ```"
        out.append(b[:-1])
    return out


# ---------------------------------------------------------------- детекторы B01 / B04 (по ast)
def _const_from_tests(rel, name):
    tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            v = node.value
            if isinstance(v, ast.Constant):
                return v.value
            if isinstance(v, ast.Call) and v.args and isinstance(v.args[0], ast.Constant):
                return v.args[0].value
    raise AssertionError(f"{name} не найден в {rel}")


OLD = _const_from_tests("tests/test_B01.py", "OLD")
OLD_RE = re.compile(r"(?<![\d.,])" + OLD + r"(?![\d%])")
RB = re.compile(_const_from_tests("tests/test_B04.py", "RB"))

# ---------------------------------------------------------------- детекторы INV-5
NUM_RE = re.compile(r"\d+[.,]\d+")
MATH_BLOCK = re.compile(r"\$\$.*?\$\$", re.S)
MATH_INLINE = re.compile(r"\$[^$\n]*\$")
ALLOWED_DIGITS = re.compile(r"занятие 03|раздел 3|раздел 8|лекции 12")
ANCHOR_RE = re.compile(r"Курс\w*\s+II\b")
C2_REF_RE = re.compile(r"Курс\w*\s+II\b[^\n]{0,40}?заняти\w*\s+(\d{2})(?!\d)")
C1_REF_RE = re.compile(r"(?:лекци|заняти|практик|семинар)\w*\s+\[?(\d{1,2}(?:\.\d{1,2})?|П\d+)(?!\d)")


def _ctx(text, m, w=30):
    return repr(text[max(0, m.start() - w):m.end() + w])


def digit_violations(text):
    """Цифры в тексте после удаления $$…$$ и $…$, не лежащие внутри разрешённых фрагментов."""
    t = MATH_INLINE.sub("", MATH_BLOCK.sub("", text))
    allowed = [m.span() for m in ALLOWED_DIGITS.finditer(t)]
    bad = []
    for m in re.finditer(r"\d+", t):
        if not any(a <= m.start() and m.end() <= b for a, b in allowed):
            bad.append(f"{m.group(0)!r}: {_ctx(t, m)}")
    return bad


def c2_refs(text):
    return [m.group(1) for m in C2_REF_RE.finditer(text)]


def c1_refs(text):
    """Ссылки «лекци…/заняти… NN» на Курс I, кроме окна 20 символов после «Курс… II»."""
    anchor_ends = [m.end() for m in ANCHOR_RE.finditer(text)]
    out = []
    for m in C1_REF_RE.finditer(text):
        if any(e <= m.start() <= e + 20 for e in anchor_ends):
            continue
        out.append((m.group(1), m.group(0)))
    return out


def _c1_folders(rev):
    names = set()
    for p in _git("ls-tree", "-r", "--name-only", rev).splitlines():
        parts = PurePosixPath(p).parts
        if len(parts) >= 2 and parts[0] == C1 and LESSON_RE.match(parts[1]):
            names.add(LESSON_RE.match(parts[1]).group(1))
    return names


def _c2_folders(rev):
    names = set()
    for p in _git("ls-tree", "-r", "--name-only", rev).splitlines():
        parts = PurePosixPath(p).parts
        if len(parts) >= 2 and parts[0] == C2 and LESSON_RE.match(parts[1]):
            names.add(LESSON_RE.match(parts[1]).group(1))
    return names


def _adr04_order(rev):
    """Порядок занятий Курса I по таблице ADR 0004 (M1…M7), строки «| M<n> | … | 01 → 02 → П1 |»."""
    seq = []
    for ln in _text(rev, ADR04).split("\n"):
        if re.match(r"\| M\d+ \|", ln):
            cells = [c.strip() for c in ln.split("|")]
            seq += [t.strip() for t in cells[3].split("→")]
    return seq


def course1_problems(text, c1_prefixes, order):
    probs = []
    for nn, frag in c1_refs(text):
        if nn not in c1_prefixes:
            probs.append(f"{frag!r}: занятия {nn} нет в Курсе I")
        elif nn not in order or order.index(nn) >= order.index("П3"):
            probs.append(f"{frag!r}: занятие {nn} не раньше П3 по ADR 0004")
    return probs


def course2_problems(text, c2_prefixes):
    return [f"{m.group(0)!r}: папки «2. Causal Inference/{m.group(1)}.*» нет"
            for m in C2_REF_RE.finditer(text) if m.group(1) not in c2_prefixes]


def _k_texts(nb, readme):
    return _markdown_cells(nb) + [readme]


# ---------------------------------------------------------------- INV-1
@pytest.mark.parametrize("cid", NEW_IDS)
def test_inv_1_new_cell_unique_markdown_exact_keys(cid):
    nb = _nb(REV)
    c = _new_cell(nb, cid)
    assert c["cell_type"] == "markdown", f"{cid}: cell_type = {c['cell_type']!r}"
    assert set(c) == {"cell_type", "id", "metadata", "source"}, f"{cid}: ключи {sorted(c)}"
    assert c["metadata"] == {}, f"{cid}: metadata = {c['metadata']!r}"


def test_inv_1_did_between_cell019_and_cell020():
    nb = _nb(REV)
    i = _index(nb, "b18-did")
    assert _index(nb, "cell-019") == i - 1, f"перед b18-did не cell-019 (индекс b18-did {i})"
    assert _index(nb, "cell-020") == i + 1, f"после b18-did не cell-020 (индекс b18-did {i})"


def test_inv_1_synth_between_cell073_and_cell074():
    nb = _nb(REV)
    i = _index(nb, "b18-synth")
    assert _index(nb, "cell-073") == i - 1, f"перед b18-synth не cell-073 (индекс {i})"
    assert _index(nb, "cell-074") == i + 1, f"после b18-synth не cell-074 (индекс {i})"


def _hits(nb, pred):
    out = []
    for i, c in enumerate(nb["cells"]):
        if c.get("id") == "cell-000" or _is_new(c):
            continue
        if pred(_src(c)):
            out.append((i, c.get("id")))
    return out


def test_inv_1_did_before_first_application():
    nb = _nb(REV)
    hits = _hits(nb, lambda s: "DiD" in s or "did_" in s)
    assert hits, "ни одной ячейки с DiD/did_ вне cell-000 и b18-* (проверка пуста)"
    i = _index(nb, "b18-did")
    before = [h for h in hits if h[0] < i]
    assert not before, f"ячейки с DiD/did_ раньше b18-did (индекс {i}): {before}"
    assert hits[0][1] == "cell-020", f"первое применение DiD — {hits[0][1]}, ожидалась cell-020"


def test_inv_1_synth_before_first_application():
    """Шаблон спеки INV-1 буквально: «synth_effect» или «интетическ» (основа слова «синтетическ», без «с»)."""
    nb = _nb(REV)
    hits = _hits(nb, lambda s: "synth_effect" in s or "интетическ" in s)
    assert hits, "ни одной ячейки с SC вне cell-000 и b18-* (проверка пуста)"
    i = _index(nb, "b18-synth")
    before = [h for h in hits if h[0] < i]
    assert not before, f"ячейки с SC раньше b18-synth (индекс {i}): {before}"
    assert hits[0][1] == "cell-074", f"первое применение SC — {hits[0][1]}, ожидалась cell-074"


def test_inv_1_synth_before_first_application_case_insensitive_stem():
    """Та же проверка с регистронезависимым «синтетическ» (защита от будущей правки шаблона спеки)."""
    nb = _nb(REV)
    hits = _hits(nb, lambda s: re.search("синтетическ", s, re.I) is not None or "synth_effect" in s)
    assert hits, "ни одной ячейки с SC вне cell-000 и b18-* (проверка пуста)"
    i = _index(nb, "b18-synth")
    assert all(h[0] > i for h in hits), f"ячейки с SC раньше b18-synth (индекс {i}): {hits}"
    assert hits[0][1] == "cell-074", f"первое применение SC — {hits[0][1]}, ожидалась cell-074"


def test_inv_1_no_b18_ids_in_other_notebooks():
    others = []
    for p in _git("ls-tree", "-r", "--name-only", REV).splitlines():
        parts = PurePosixPath(p).parts
        if not p.endswith(".ipynb") or p == P3_NB:
            continue
        if any(x.startswith(".venv") or x in ("site_build", "site_out") for x in parts):
            continue
        others.append(p)
    assert others, "не найдено ни одного другого ноутбука (проверка была бы пустой)"
    bad = []
    for p in others:
        for c in _nb(REV, p)["cells"]:
            ids = [c.get("id"), c.get("metadata", {}).get("id")]
            if any(isinstance(x, str) and x.startswith("b18-") for x in ids):
                bad.append((p, ids))
    assert not bad, f"id с префиксом b18- в других ноутбуках: {bad}"


# ---------------------------------------------------------------- INV-2
def test_inv_2_spec_has_two_text_blocks():
    assert len(_spec_blocks(REV)) == 2, f"fenced-блоков ```text в спеке на REV: {len(_spec_blocks(REV))}"


@pytest.mark.parametrize("cid,block_no", [("b18-did", 0), ("b18-synth", 1)])
def test_inv_2_source_equals_spec_block(cid, block_no):
    nb = _nb(REV)
    expected = _spec_blocks(REV)[block_no]
    got = _src(_new_cell(nb, cid))
    assert got == expected, f"{cid}: source ≠ блок спеки №{block_no + 1}\nполучено: {got!r}\nожидалось: {expected!r}"


@pytest.mark.parametrize("cid,needles", [
    ("b18-did", ["Параллельные тренды", "Нет предвосхищения", "Стабильный состав", "Контроль не задет",
                 "Подробно — Курс II, занятие 03"]),
    ("b18-synth", ["выпуклой оболочки", "подгонка на длинном предпериоде", "Доноры не задеты",
                   "Нет предвосхищения", "Подробно — Курс II, занятие 03"]),
])
def test_inv_2_required_substrings(cid, needles):
    s = _src(_new_cell(_nb(REV), cid))
    missing = [n for n in needles if n not in s]
    assert not missing, f"{cid}: нет подстрок {missing}"


@pytest.mark.parametrize("cid", NEW_IDS)
def test_inv_2_no_markdown_links_in_new_cells(cid):
    s = _src(_new_cell(_nb(REV), cid))
    assert "](" not in s, f"{cid}: найдено «](»"


@pytest.mark.parametrize("cid", NEW_IDS)
def test_inv_2_source_list_format(cid):
    """Формат из «Требуемый результат»: source — список строк, у каждой кроме последней «\\n» на конце."""
    s = _new_cell(_nb(REV), cid)["source"]
    assert isinstance(s, list), f"{cid}: source не список"
    for x in s[:-1]:
        assert x.endswith("\n") and "\n" not in x[:-1], f"{cid}: элемент {x!r} без «\\n» на конце или с лишним «\\n»"
    assert not s[-1].endswith("\n") and "\n" not in s[-1], f"{cid}: последний элемент {s[-1]!r} с «\\n»"


# ---------------------------------------------------------------- INV-3
def test_inv_3_cell_count_grows_by_two():
    base, rev = _nb(BASE), _nb(REV)
    assert len(rev["cells"]) - len(base["cells"]) == 2, \
        f"число ячеек {len(base['cells'])} → {len(rev['cells'])}, ожидался рост на 2"


def test_inv_3_rest_equals_base_except_cell000():
    base, rev = _nb(BASE), _nb(REV)
    rest = [c for c in rev["cells"] if not _is_new(c)]
    assert len(rest) == len(base["cells"]), f"без b18-* ячеек {len(rest)}, в BASE {len(base['cells'])}"
    for b, r in zip(base["cells"], rest):
        if b.get("id") == "cell-000":
            assert r.get("id") == "cell-000", f"порядок: на месте cell-000 стоит {r.get('id')}"
            assert {k: v for k, v in b.items() if k != "source"} == {k: v for k, v in r.items() if k != "source"}, \
                "cell-000: отличаются ключи кроме source"
            bs, rs = b["source"], r["source"]
            assert isinstance(bs, list) and isinstance(rs, list), "cell-000: source не список"
            assert len(bs) == len(rs), f"cell-000: число строк source {len(bs)} → {len(rs)}"
            assert bs[:-1] == rs[:-1], "cell-000: отличаются строки source кроме последней"
            assert bs[-1] == WAS, f"cell-000: последняя строка BASE ≠ «было» из спеки\n{bs[-1]!r}"
            assert rs[-1] == NOW, f"cell-000: последняя строка REV ≠ «стало» из спеки\n{rs[-1]!r}"
            assert bs[-1] != rs[-1], "cell-000: правка не внесена"
        else:
            assert r == b, f"ячейка {b.get('id')} отличается от BASE"


def test_inv_3_top_level_keys_equal():
    base, rev = _nb(BASE), _nb(REV)
    assert {k: v for k, v in base.items() if k != "cells"} == {k: v for k, v in rev.items() if k != "cells"}, \
        "ключи верхнего уровня (кроме cells) отличаются"


def test_inv_3_serialization_reproduces_base_then_rev():
    def ser(nb):
        return (json.dumps(nb, indent=1, ensure_ascii=False) + "\n").encode("utf-8")
    base_raw, rev_raw = _bytes(BASE, P3_NB), _bytes(REV, P3_NB)
    assert ser(json.loads(base_raw.decode("utf-8"))) == base_raw, "правило сериализации не воспроизводит BASE"
    assert ser(json.loads(rev_raw.decode("utf-8"))) == rev_raw, "REV не равен json.dumps(indent=1) побайтно"


# ---------------------------------------------------------------- INV-4
def _h2_titles(nb):
    """H по правилу test_B15a: все строки markdown-ячеек с префиксом «## », без ссылок, без «Конец первой пары»."""
    out = []
    for c in nb["cells"]:
        if c.get("cell_type") != "markdown":
            continue
        for ln in _src(c).split("\n"):
            if ln.startswith("## "):
                t = LINK_RE.sub(r"\1", ln[3:]).strip()
                if t != "Конец первой пары":
                    out.append(t)
    return out


def _pairs_from_readme(readme):
    lines = readme.split("\n")
    k = [i for i, ln in enumerate(lines) if ln == "## Две пары"]
    assert len(k) == 1, f"«## Две пары» встречается {len(k)} раз"
    end = next((j for j in range(k[0] + 1, len(lines)) if lines[j].startswith("## ")), len(lines))
    sec = [ln for ln in lines[k[0] + 1:end] if ln.strip()]
    assert len(sec) == 2, f"непустых строк в «Две пары»: {len(sec)}"
    assert sec[0].startswith("- **Пара 1:** ") and sec[1].startswith("- **Пара 2:** "), sec
    return (sec[0][len("- **Пара 1:** "):].split("; "), sec[1][len("- **Пара 2:** "):].split("; "))


def test_inv_4_new_cells_have_no_h1_h2_lines():
    nb = _nb(REV)
    bad = [(cid, ln) for cid in NEW_IDS for ln in _src(_new_cell(nb, cid)).split("\n")
           if ln.startswith("# ") or ln.startswith("## ")]
    assert not bad, f"строки уровней # и ## в новых ячейках: {bad}"


def test_inv_4_h2_titles_equal_readme_pairs():
    nb = _nb(REV)
    H = _h2_titles(nb)
    assert H, "список H пуст (проверка была бы пустой)"
    p1, p2 = _pairs_from_readme(_text(REV, P3_README))
    assert H == p1 + p2, f"H ≠ «Пара 1» + «Пара 2»\nH:     {H}\nREADME: {p1 + p2}"


def test_inv_4_readme_bytes_equal_base():
    assert _bytes(REV, P3_README) == _bytes(BASE, P3_README), "README П3 на REV не побайтно равен BASE"


def test_inv_4_break_cell_equal_base_and_precedes_second_pair_header():
    base, rev = _nb(BASE), _nb(REV)
    b = [c for c in base["cells"] if c.get("id") == BREAK_ID]
    r = [c for c in rev["cells"] if c.get("id") == BREAK_ID]
    assert len(b) == 1 and len(r) == 1, f"ячеек {BREAK_ID}: BASE {len(b)}, REV {len(r)}"
    assert r[0] == b[0], f"{BREAK_ID} на REV отличается от BASE по dict"
    i = _index(rev, BREAK_ID)
    assert i + 1 < len(rev["cells"]), "ячейка разреза последняя"
    first = _src(rev["cells"][i + 1]).split("\n", 1)[0]
    assert first == H2_SECOND_PAIR_FIRST, f"после разреза первая строка {first!r}"


# ---------------------------------------------------------------- INV-5
def test_inv_5_a_numbers_in_new_texts():
    nb = _nb(REV)
    T = [_src(_new_cell(nb, "b18-did")), _src(_new_cell(nb, "b18-synth")),
         _nb(REV)["cells"][0]["source"][-1]]
    for t in T:
        assert not NUM_RE.search(t), f"число вида d.d в тексте: {NUM_RE.search(t).group(0)!r}"
        assert "%" not in t, "знак % в тексте"
    bad = [v for t in T for v in digit_violations(t)]
    assert not bad, f"цифры вне разрешённых фрагментов: {bad}"


def test_inv_5_a_detector_selfcheck():
    s = "сдвиг на 2.05 и 10%"
    assert NUM_RE.search(s) and "%" in s, "детектор чисел не срабатывает на «сдвиг на 2.05 и 10%»"
    assert digit_violations(s), "детектор цифр не срабатывает на «сдвиг на 2.05 и 10%»"


def test_inv_5_b_no_old_numbering_in_corpus():
    nb = _nb(REV)
    K = _k_texts(nb, _text(REV, P3_README))
    bad = [f"{m.group(0)!r}: {_ctx(t, m)}" for t in K for m in OLD_RE.finditer(t)]
    assert not bad, f"старая нумерация в П3/README П3: {bad}"


def test_inv_5_b_detector_selfcheck():
    assert OLD_RE.search("см. 2.05") and OLD_RE.search("см. 1.07"), "детектор OLD не ловит старую нумерацию"
    assert not OLD_RE.search("сдвиг на 2.3%"), "детектор OLD ловит лишнее"


def test_inv_5_c_course2_refs_in_corpus_and_T():
    nb = _nb(REV)
    c2 = _c2_folders(REV)
    K = _k_texts(nb, _text(REV, P3_README))
    probs = [p for t in K for p in course2_problems(t, c2)]
    assert not probs, f"ссылки на несуществующие занятия Курса II: {probs}"
    T = [_src(_new_cell(nb, "b18-did")), _src(_new_cell(nb, "b18-synth")), nb["cells"][0]["source"][-1]]
    nns = [nn for t in T for nn in c2_refs(t)]
    assert nns and all(nn == "03" for nn in nns), f"в T номера занятий Курса II: {nns}"


def test_inv_5_c_course1_refs_in_corpus_and_T():
    nb = _nb(REV)
    c1 = _c1_folders(REV)
    order = _adr04_order(REV)
    assert "П3" in order and "12" in order, f"порядок ADR 0004 не разобран: {order}"
    K = _k_texts(nb, _text(REV, P3_README))
    probs = [p for t in K for p in course1_problems(t, c1, order)]
    assert not probs, f"ссылки на Курс I не по порядку/несуществующие: {probs}"
    T = [_src(_new_cell(nb, "b18-did")), _src(_new_cell(nb, "b18-synth")), nb["cells"][0]["source"][-1]]
    refs_T = [nn for t in T for nn, _ in c1_refs(t)]
    assert refs_T == ["12"], f"ссылки Курса I в T: {refs_T}, ожидалась одна — лекция 12"


def test_inv_5_c_detector_selfcheck_synthetic():
    """Синтетика в памяти: «лекция 2.09», ссылка вперёд «лекция 13», неверный Курс II «занятие 04»."""
    nb = _nb(REV)
    c1, c2, order = _c1_folders(REV), _c2_folders(REV), _adr04_order(REV)
    base_text = _markdown_cells(nb)[0]
    assert not course1_problems(base_text, c1, order), "базовый текст уже содержит проблему — самопроверка бессмысленна"
    probs1 = course1_problems(base_text + " см. лекция 2.09", c1, order)
    assert any("2.09" in p for p in probs1), f"«лекция 2.09» не поймана: {probs1}"
    probs1b = course1_problems(base_text + " см. лекция 13", c1, order)
    assert any("13" in p for p in probs1b), f"ссылка вперёд «лекция 13» не поймана: {probs1b}"
    probs2 = course2_problems("Подробно — Курс II, занятие 09.", c2)
    assert probs2, "ссылка на несуществующее занятие Курса II «занятие 09» не поймана"
    assert c2_refs("Подробно — Курс II, занятие 04.") == ["04"], "детектор Курса II не ловит «занятие 04»"


def test_inv_5_d_no_rb_words_in_new_texts():
    nb = _nb(REV)
    T = [_src(_new_cell(nb, "b18-did")), _src(_new_cell(nb, "b18-synth")), nb["cells"][0]["source"][-1]]
    bad = [f"{m.group(0)!r}: {_ctx(t, m)}" for t in T for m in RB.finditer(t)]
    assert not bad, f"слова RB из test_B04 в новых текстах: {bad}"
    assert RB.search("вреда нет") and RB.search("не ухудшил"), "самопроверка RB не срабатывает"


def test_inv_5_e_detectors_b01_b03_b04_pass_on_worktree():
    """Precondition: рабочее дерево содержит P3 на REV или его потомка, где обе ячейки B18 на месте
    (последующие задачи вправе менять П3, например Q02 — обозначение θ → κ). Затем B01, B03, B04 с -m «not slow»."""
    wt = json.loads((ROOT / P3_NB).read_text(encoding="utf-8"))
    if (ROOT / P3_NB).read_bytes() != _bytes(REV, P3_NB):
        ids = [c.get("id") for c in wt["cells"]]
        assert all(i in ids for i in NEW_IDS), "рабочее дерево: P3 ≠ REV и ячеек B18 нет (precondition INV-5e)"
    r = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
         "tests/test_B01.py", "tests/test_B03.py", "tests/test_B04.py", "-m", "not slow"],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, f"детекторы B01/B03/B04 упали:\n{r.stdout[-4000:]}\n{r.stderr[-1000:]}"


# ---------------------------------------------------------------- INV-6
WHITELIST = {P3_NB, ADR, "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md", SPEC,
             "tests/test_B18.py", "tests/README.md",
             "reports/coder-B18.md", "reports/tester-B18.md", "reports/reviewer-B18.md"}


def _forbidden(f):
    return ("/12. Кластерные AB тесты/" in "/" + f or f == P3_README or f.startswith(P3 + "/data/")
            or f.startswith(C2 + "/") or f.startswith("site/"))


def test_inv_6_task_files_within_whitelist():
    extra = TASK_FILES - WHITELIST
    assert not extra, f"файлы вне белого списка B18: {sorted(extra)}"


def test_inv_6_no_forbidden_path_in_any_task_commit():
    bad = [(c[:9], f) for c in COMMITS for f in _files_of(c) if _forbidden(f)]
    assert not bad, f"коммиты B18 меняют запрещённые пути: {bad}"


def test_inv_6_adr_0021_on_rev():
    t = _text(REV, ADR)
    missing = [n for n in ["D1", "D2", "D3", "D4", "ADR 0003", "## ", "cell-000"] if n not in t]
    assert not missing, f"в ADR 0021 нет: {missing}"


def test_inv_6_build_site_exit_zero():
    r = subprocess.run([sys.executable, "site/build_site.py"], cwd=ROOT, capture_output=True,
                       text=True, encoding="utf-8")
    assert r.returncode == 0, f"build_site.py код {r.returncode}:\n{r.stderr[-3000:]}"
