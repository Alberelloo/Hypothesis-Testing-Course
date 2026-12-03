"""Тесты Q01: лекция 16 — логика интервала у форест-плота и формулировки (specs/Q01.md, INV-1…INV-6;
общие инварианты Q1 Q-INV-A…D из IMPROVEMENT-BACKLOG.md, применимые к Q01).

Конвенции tests/README.md (регрессионные тесты задачи Qxx):
- объекты задачи — коммиты с темой, начинающейся с «Q01:»; BASE = родитель первого из них;
- REV = последний коммит «Q01:», меняющий *.ipynb; env Q01_REV переопределяет REV
  (Q01_REV=<BASE> — проверка детектирующей силы: на BASE INV-1…INV-4 обязаны падать);
- тексты ноутбука, README и банка читаются с REV через git show, а не из рабочего дерева; сети нет;
- файлы задачи = объединение файлов коммитов «Q01:» против родителей; белый список — они.
"""
import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
C1 = "1. Дизайн и анализ экспериментов"
L16 = f"{C1}/16. Мета-анализ AB тестов"
NB16 = f"{L16}/lecture.ipynb"
README16 = f"{L16}/README.md"
BANK6 = f"{C1}/bank/06-p7-decision.md"
SPEC = "specs/Q01.md"
TASK = "Q01:"

ID_ALMAZ = "Ru9T-SuGEa-I"
ID_FISHER = "Q_KhgE4I1D-Q"
ID_PRIOR = "b10d-prior-md"
CHANGED_IDS = {ID_ALMAZ, ID_FISHER, ID_PRIOR}
CHANGED_COUNTS = {ID_ALMAZ: 2, ID_FISHER: 1, ID_PRIOR: 1}

FORBIDDEN_SUBSTR = ("такой же или меньшей вероятност", "эффект препарата", "та же дисперсия, что в интервале предсказания")
BAD_ZERO_RE = re.compile(r"(?i)(эффекта нет|нет эффекта|нет общего эффекта|эффект отсутствует)")
NUM_RE = re.compile(r"\d+(?:\.\d+)?")
ALLOWED_PREFIXES = ("specs/", "reports/", "docs/", "tests/")
ALLOWED_FILES = {NB16, README16, "IMPROVEMENT-BACKLOG.md"}
REGRESSION_FILES = [
    "tests/test_B04.py", "tests/test_B01.py", "tests/test_B03.py", "tests/test_B06b.py",
    "tests/test_B10d.py", "tests/test_B10d2.py", "tests/test_B12bank.py", "tests/test_B29.py",
]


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
assert COMMITS, "нет коммитов с темой «Q01:»"
NB_COMMITS = [h for h in COMMITS if any(f.endswith(".ipynb") for f in _files_of(h))]
assert NB_COMMITS, "нет коммитов «Q01:», меняющих *.ipynb"
BASE = f"{COMMITS[0]}^"
REV = os.environ.get("Q01_REV") or NB_COMMITS[-1]
TASK_FILES = set().union(*(_files_of(h) for h in COMMITS))


# ---------------------------------------------------------------- ноутбук
def _nb(rev):
    return json.loads(_text(rev, NB16))


def _cid(cell):
    return cell.get("metadata", {}).get("id")


def _src(cell):
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def _lines(cell):
    return _src(cell).split("\n")


def _md_lines(nb):
    """Пары (id, строка) по всем строкам всех markdown-ячеек."""
    return [(_cid(c), ln) for c in nb["cells"] if c.get("cell_type") == "markdown" for ln in _lines(c)]


def _cell_by_id(nb, cid):
    found = [c for c in nb["cells"] if _cid(c) == cid]
    assert len(found) == 1, f"ячеек с id «{cid}» на REV={REV}: {len(found)}, ожидалась 1"
    return found[0]


def _violations(nb):
    return [(cid, ln) for cid, ln in _md_lines(nb) if "пересека" in ln.lower() and BAD_ZERO_RE.search(ln)]


# ---------------------------------------------------------------- спека: тексты new
def _spec_new_texts():
    """Строки «- new: `…`» из раздела «Требуемый результат» в декодированном виде (порядок П1…П4)."""
    raw = re.findall(r"^- new: `(.*)`$", (ROOT / SPEC).read_text(encoding="utf-8"), flags=re.M)
    assert len(raw) == 4, f"new-строк в спеке: {len(raw)}, ожидалось 4 (П1–П4)"
    out = []
    for s in raw:
        assert s.endswith("\\n"), "new-строка спеки должна завершаться литералом \\n"
        out.append(s[:-2])
    return out


NEW_P1, NEW_P2, NEW_P3, NEW_P4 = _spec_new_texts()


# ---------------------------------------------------------------- README
README_HEAD = "### Дополнительные материалы"
ITEM_RE = re.compile(r"^(\d+)\. ")


def _readme_split(text):
    """(строки до раздела, строки раздела, строки после раздела)."""
    lines = text.split("\n")
    start = lines.index(README_HEAD)
    end = next((i for i in range(start + 1, len(lines)) if re.match(r"^#{1,6} ", lines[i])), len(lines))
    return lines[:start + 1], lines[start + 1:end], lines[end:]


def _items(section):
    return [int(m.group(1)) for ln in section if (m := ITEM_RE.match(ln))]


def _urls(section):
    return [u for ln in section for u in re.findall(r"\]\((https?://[^)]+)\)", ln)]


# ---------------------------------------------------------------- INV-1
def test_inv_1_no_zero_effect_claim_from_crossing():
    """INV-1 (крит. 1–2): ни одна markdown-строка 16 на REV не содержит «пересека» и «эффекта нет» вместе."""
    bad = _violations(_nb(REV))
    assert bad == [], f"строки с выводом «эффекта нет» по пересечению на REV={REV}: {bad}"


def test_inv_1_single_almaz_line_equals_new_p1():
    """INV-1 (крит. 1–2): ровно одна строка «Если алмаз пересекает линию отсутствия эффекта»; в Ru9T-SuGEa-I;
    равна new из П1 и содержит ключевые понятия варианта C банка."""
    nb = _nb(REV)
    hits = [(_cid(c), ln) for c in nb["cells"] for ln in _lines(c) if "Если алмаз пересекает линию отсутствия эффекта" in ln]
    assert len(hits) == 1, f"строк с подстрокой алмаза на REV: {len(hits)} {hits}"
    cid, ln = hits[0]
    assert cid == ID_ALMAZ, f"строка в ячейке «{cid}», ожидалась {ID_ALMAZ}"
    assert ln == NEW_P1, f"строка не равна new из П1:\n{ln!r}\n!=\n{NEW_P1!r}"
    for sub in ("совместим", "не доказ", "обоих знаков", "в пределах интервала", "практической значимости"):
        assert sub in ln, f"в строке нет подстроки «{sub}»"


def test_inv_1_detector_power_on_base():
    """INV-1 самопроверка: на BASE детектор находит ровно 1 нарушение в Ru9T-SuGEa-I."""
    bad = _violations(_nb(BASE))
    assert len(bad) == 1 and bad[0][0] == ID_ALMAZ, f"на BASE={BASE} нарушений: {bad}, ожидалось 1 в {ID_ALMAZ}"


# ---------------------------------------------------------------- INV-2
def test_inv_2_forbidden_substrings_absent_on_rev():
    """INV-2 (крит. 3): в markdown 16 на REV нет трёх запрещённых подстрок."""
    lines = [ln for _, ln in _md_lines(_nb(REV))]
    found = {sub: [ln[:80] for ln in lines if sub in ln] for sub in FORBIDDEN_SUBSTR}
    found = {k: v for k, v in found.items() if v}
    assert not found, f"запрещённые подстроки на REV={REV}: {found}"


def test_inv_2_new_lines_present_for_p2_p3_p4():
    """INV-2 (крит. 3): строки new из П2 (Ru9T), П3 (Q_KhgE4I1D-Q), П4 (b10d-prior-md) присутствуют дословно."""
    nb = _nb(REV)
    for cid, new in ((ID_ALMAZ, NEW_P2), (ID_FISHER, NEW_P3), (ID_PRIOR, NEW_P4)):
        cell = _cell_by_id(nb, cid)
        assert new in _lines(cell), f"в ячейке {cid} нет строки new:\n{new!r}"


def test_inv_2_numeric_tokens_preserved_in_changed_lines():
    """INV-2 (Q-INV-C): в каждой изменённой строке мультимножество числовых токенов new равно old (новых чисел нет)."""
    base, rev = _nb(BASE), _nb(REV)
    pairs = []
    for cid in CHANGED_IDS:
        old_l, new_l = _lines(_cell_by_id(base, cid)), _lines(_cell_by_id(rev, cid))
        assert len(old_l) == len(new_l), f"{cid}: число строк изменилось"
        pairs += [(o, n) for o, n in zip(old_l, new_l) if o != n]
    assert len(pairs) == 4, f"изменённых строк: {len(pairs)}, ожидалось 4"
    for old, new in pairs:
        assert Counter(NUM_RE.findall(old)) == Counter(NUM_RE.findall(new)), f"числа различаются:\n{old}\n{new}"


def test_inv_2_detector_power_on_base():
    """INV-2 самопроверка: на BASE все три запрещённые подстроки находятся."""
    lines = [ln for _, ln in _md_lines(_nb(BASE))]
    missing = [sub for sub in FORBIDDEN_SUBSTR if not any(sub in ln for ln in lines)]
    assert not missing, f"на BASE={BASE} не найдены: {missing}"


# ---------------------------------------------------------------- INV-3
def test_inv_3_readme_numbering_is_1_to_6():
    """INV-3 (крит. 3, П5): нумерация «Дополнительных материалов» README 16 на REV — 1…6."""
    _, section, _ = _readme_split(_text(REV, README16))
    assert _items(section) == [1, 2, 3, 4, 5, 6], f"нумерация на REV: {_items(section)}"


def test_inv_3_readme_urls_same_order_as_base():
    """INV-3: список URL раздела совпадает с BASE по составу и порядку."""
    _, sec_rev, _ = _readme_split(_text(REV, README16))
    _, sec_base, _ = _readme_split(_text(BASE, README16))
    assert _urls(sec_rev) == _urls(sec_base) and len(_urls(sec_rev)) == 6


def test_inv_3_readme_rest_unchanged_except_numbers():
    """INV-3: вне раздела README 16 побайтно равен BASE; внутри раздела после снятия номера строки равны BASE."""
    head_r, sec_r, tail_r = _readme_split(_text(REV, README16))
    head_b, sec_b, tail_b = _readme_split(_text(BASE, README16))
    assert head_r == head_b, "часть README до раздела изменилась"
    assert tail_r == tail_b, "часть README после раздела изменилась"
    strip = lambda ln: ITEM_RE.sub("", ln, count=1)
    assert [strip(x) for x in sec_r] == [strip(x) for x in sec_b], "тексты пунктов раздела изменились"


def test_inv_3_detector_power_on_base():
    """INV-3 самопроверка: на BASE нумерация не равна 1…6."""
    _, section, _ = _readme_split(_text(BASE, README16))
    assert _items(section) != [1, 2, 3, 4, 5, 6], f"на BASE нумерация уже 1…6: {_items(section)}"


# ---------------------------------------------------------------- INV-4
def test_inv_4_ids_and_cell_order_same_as_base():
    """INV-4 (крит. 4): последовательность metadata.id и типов ячеек равна BASE."""
    base, rev = _nb(BASE), _nb(REV)
    assert [_cid(c) for c in rev["cells"]] == [_cid(c) for c in base["cells"]]
    assert [c.get("cell_type") for c in rev["cells"]] == [c.get("cell_type") for c in base["cells"]]


def test_inv_4_code_cells_equal_base_as_dict():
    """INV-4 (Q-INV-D): каждая code-ячейка равна BASE как dict (source, outputs, execution_count, metadata)."""
    base, rev = _nb(BASE), _nb(REV)
    diffs = [_cid(b) for b, r in zip(base["cells"], rev["cells"])
             if b.get("cell_type") == "code" and b != r]
    assert diffs == [], f"code-ячейки, отличные от BASE: {diffs}"


def test_inv_4_changed_markdown_cells_are_exactly_three_with_expected_line_counts():
    """INV-4: отличные от BASE markdown-ячейки — ровно {Q_KhgE4I1D-Q, Ru9T-SuGEa-I, b10d-prior-md}; число строк
    прежнее; отличаются 2 / 1 / 1 строки."""
    base, rev = _nb(BASE), _nb(REV)
    changed = {}
    for b, r in zip(base["cells"], rev["cells"]):
        if b.get("cell_type") == "markdown" and b != r:
            ob, orr = _lines(b), _lines(r)
            assert len(ob) == len(orr), f"{_cid(b)}: число строк изменилось {len(ob)} → {len(orr)}"
            changed[_cid(b)] = sum(1 for x, y in zip(ob, orr) if x != y)
    assert set(changed) == CHANGED_IDS, f"изменённые markdown-ячейки: {sorted(changed)}"
    assert changed == CHANGED_COUNTS, f"строк отличается: {changed}, ожидалось {CHANGED_COUNTS}"


def test_inv_4_notebook_metadata_equal_base():
    """INV-4: nb['metadata'] и nbformat прежние."""
    base, rev = _nb(BASE), _nb(REV)
    assert rev["metadata"] == base["metadata"]
    assert (rev.get("nbformat"), rev.get("nbformat_minor")) == (base.get("nbformat"), base.get("nbformat_minor"))


def test_inv_4_numstat_is_4_4():
    """INV-4: git diff --numstat BASE REV для ноутбука 16 = 4 добавлено, 4 удалено."""
    out = _git("diff", "--numstat", BASE, REV, "--", NB16).strip()
    assert out.split("\t")[:2] == ["4", "4"], f"numstat: {out!r}"


# ---------------------------------------------------------------- INV-5
def test_inv_5_commit_files_within_whitelist():
    """INV-5 (Q-INV-B): файлы коммитов «Q01:» — ноутбук 16, README 16 и учётные файлы; банка нет."""
    assert BANK6 not in TASK_FILES, "банк П7 изменён, а спека его не меняет"
    bad = sorted(f for f in TASK_FILES
                 if f not in ALLOWED_FILES and not f.startswith(ALLOWED_PREFIXES))
    assert bad == [], f"файлы вне белого списка: {bad}"


def test_inv_5_bank_question2_first_link_is_16():
    """INV-5 (крит. 2): в блоке «## Вопрос 2» банка первая ссылка после «Где разобрано:» ведёт на 16;
    файл банка на REV побайтно равен BASE."""
    bank = _text(REV, BANK6)
    block = bank[bank.index("## Вопрос 2"):bank.index("## Вопрос 3")]
    tail = block[block.index("**Где разобрано:**"):]
    link = re.search(r"\]\((https?://[^)]+)\)", tail)
    assert link, "в «Где разобрано» нет ссылки"
    assert "/16.%20" in link.group(1), f"первая ссылка: {link.group(1)[:120]}"
    assert _bytes(REV, BANK6) == _bytes(BASE, BANK6), "файл банка изменился"


# ---------------------------------------------------------------- Q-INV-A / Q-INV-D (общие)
def test_qinv_a_hours_and_passports_untouched():
    """Q-INV-A: hours_canon, PLAN.md, README курсов и паспорт 16 (строки до раздела «Дополнительные материалы»)
    не меняются коммитами Q01."""
    untouched = ["tests/hours_canon.py", "PLAN.md"]
    touched = sorted(f for f in TASK_FILES if f in untouched
                     or f.endswith("/README.md") and f != README16 and not f.startswith("tests/"))
    assert touched == [], f"затронуты часы/паспорта: {touched}"
    head_r, _, _ = _readme_split(_text(REV, README16))
    head_b, _, _ = _readme_split(_text(BASE, README16))
    assert head_r == head_b, "паспорт README 16 изменился"


def test_qinv_d_other_core_notebooks_code_cells_unchanged():
    """Q-INV-D: код-ячейки 03/07/12/15 и П1–П4 (обоих курсов) побайтно как BASE; Q01 их не трогает."""
    paths = [p for p in _git("ls-tree", "-r", "--name-only", REV).splitlines() if p.endswith(".ipynb")]
    core = [p for p in paths if len(Path(p).parts) >= 3 and Path(p).parts[1][:2] in
            ("03", "07", "12", "15", "П1", "П2", "П3", "П4")]
    assert len(core) >= 8, f"слишком мало ядерных ноутбуков: {len(core)}"
    bad = []
    for p in core:
        base, rev = _nb_at(BASE, p), _nb_at(REV, p)
        cb = [c for c in base["cells"] if c.get("cell_type") == "code"]
        cr = [c for c in rev["cells"] if c.get("cell_type") == "code"]
        if cb != cr:
            bad.append(p)
    assert bad == [], f"ядерные ноутбуки с изменёнными code-ячейками: {bad}"


def _nb_at(rev, rel):
    return json.loads(_text(rev, rel))


# ---------------------------------------------------------------- INV-6 (регрессия и сборка)
def test_inv_6_build_site_exit_zero():
    """INV-6 (крит. 5): python site/build_site.py возвращает 0."""
    r = subprocess.run([sys.executable, str(ROOT / "site" / "build_site.py")], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, f"код {r.returncode}\n{r.stderr[-2000:]}"


@pytest.mark.slow
def test_inv_6_regression_files_not_slow_exit_zero():
    """INV-6 (крит. 5): pytest по файлам регрессии -m "not slow" возвращает 0. Долгий (≈15 мин): помечен slow."""
    r = subprocess.run([sys.executable, "-m", "pytest", *REGRESSION_FILES, "-m", "not slow", "-q"],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, f"код {r.returncode}\n{r.stdout[-3000:]}\n{r.stderr[-1000:]}"
