"""Тесты B15b: флаг FAST в лекции 10 (две тепловые карты), замер 10 и П4 (specs/B15.md, ревизия 2;
INV-3…INV-7 в части B15b; ADR 0019 раздел «Решение (B15b)»).

Конвенции tests/README.md (регрессионные тесты задачи Bxx):
- объекты задачи — коммиты с темой, начинающейся с «B15b:»; BASE = родитель первого из них (d4f50eb);
- REV_NB = последний коммит «B15b:», меняющий *.ipynb (сейчас 82d519f); REV_ALL = последний коммит «B15b:»;
  env B15B_REV переопределяет оба: B15B_REV=82d519f^ — состояние до задачи (детектирующая сила, тесты обязаны падать);
- тексты ноутбуков, README и ADR читаются с REV через git show, а не из рабочего дерева;
- белый список файлов задачи — файлы коммитов «B15b:» плюс заранее разрешённые reports/tester-B15b.md,
  reports/reviewer-B15b.md, tests/test_B15b.py, tests/README.md;
- ноутбук исполняется только в тестах с маркером slow: nbclient, COURSE_FAST=1, без MPLBACKEND, allow_errors=True,
  record_timing=True, последовательно. Сети нет.

Числа ADR сверяются с таблицей, а не с перезапуском полного режима: полный режим не гоняем (задача ТЗ).
Сохранённые выводы BASE с числами не сравниваются с новым прогоном: дрейф numpy в .venv-tests.
"""
import functools
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
C1 = "1. Дизайн и анализ экспериментов"
TASK = "B15b:"
NB10 = f"{C1}/10. Futility-анализ/lecture.ipynb"
NB10_DIR = f"{C1}/10. Futility-анализ"
NB_P4 = f"{C1}/П4. Последовательное тестирование/practice.ipynb"
README_P4 = f"{C1}/П4. Последовательное тестирование/README.md"
NB13 = f"{C1}/13. Байесовские AB тесты/lecture.ipynb"
ADR = "docs/decisions/0019-b15-sessions-fast.md"
ADR_SECTION = "## Решение (B15b)"
FAST_ID = "b15-fast"
NOTE_ID = "b15-fast-note"
PREFIX_B15 = "b15-"

# Точные source из спеки (ревизия 2: «(см. оговорку выше)»).
FAST_NOTE_SRC = (
    "**Режим вычислений.** Числа в тексте и сохранённые выводы получены в полном режиме (`FAST = False`, по умолчанию).\n"
    "При `FAST = True` тяжёлые симуляции используют меньше повторов: числа отличаются в пределах шума симуляции\n"
    "(карты и кривые грубее), качественные выводы и все ячейки «Проверка» — те же."
)
FAST_SRC = (
    "import os\n"
    "\n"
    "# FAST = True — быстрый режим: меньше повторов в тяжёлых симуляциях (см. оговорку выше).\n"
    "FAST = os.environ.get(\"COURSE_FAST\", \"0\") == \"1\""
)

# Подстановки спеки B15b для 10: (A, B) в порядке строк ячейки.
PATTERNS_10 = [("31", "71"), ("31", "70"), ("3000", "15000")]
HEAVY_10 = ["code-heatmap", "code-powerloss-heatmap"]   # решение FAST в ADR
NOT_TOUCH_10 = ["code-inflation"]                         # решение «не трогать» в ADR
SUB_RE = re.compile(r"([0-9][0-9_.]*) if FAST else ([0-9][0-9_.]*)")
EXCLUDE_DIRS = (".venv", "site_build", "site_out")


# ---------------------------------------------------------------- git
def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", check=True).stdout


def _exists(rev, rel):
    return subprocess.run(["git", "cat-file", "-e", f"{rev}:{rel}"], cwd=ROOT,
                          capture_output=True).returncode == 0


def _bytes(rev, rel):
    assert _exists(rev, rel), f"файла {rel} нет на ревизии {rev}"
    return subprocess.run(["git", "show", f"{rev}:{rel}"], cwd=ROOT, capture_output=True, check=True).stdout


def _text(rev, rel):
    return _bytes(rev, rel).decode("utf-8")


def _files_of(commit):
    return set(f for f in _git("show", "--name-only", "--format=", commit).splitlines() if f)


def _task_commits():
    rows = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H\t%s").splitlines()]
    return [h for h, s in rows if s.startswith(TASK)]


COMMITS = _task_commits()
assert COMMITS, "нет коммитов с темой «B15b:»"
NB_COMMITS = [h for h in COMMITS if any(f.endswith(".ipynb") for f in _files_of(h))]
assert NB_COMMITS, "нет коммитов «B15b:», меняющих *.ipynb"
BASE = f"{COMMITS[0]}^"
ENV_REV = os.environ.get("B15B_REV")
REV_NB = ENV_REV or NB_COMMITS[-1]
REV_ALL = ENV_REV or COMMITS[-1]
TASK_FILES = set().union(*(_files_of(h) for h in COMMITS))
WHITELIST = {
    NB10, ADR, "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md", "specs/B15.md", "reports/coder-B15b.md",
    "reports/tester-B15b.md", "reports/reviewer-B15b.md", "tests/test_B15b.py", "tests/README.md",
}


# ---------------------------------------------------------------- разбор
def _j(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _src(cell):
    return _j(cell.get("source", ""))


def _mid(cell):
    return (cell.get("metadata") or {}).get("id", "")


def _canon(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True)


@functools.lru_cache(maxsize=None)
def _nb(rev, rel):
    return json.loads(_bytes(rev, rel).decode("utf-8"))


def _b15(cell):
    return _mid(cell).startswith(PREFIX_B15)


def _find(cells, cid):
    hits = [c for c in cells if _mid(c) == cid]
    assert len(hits) == 1, f"ячеек с id «{cid}»: {len(hits)}"
    return hits[0]


def _notebooks_at(rev):
    names = _git("ls-tree", "-r", "--name-only", rev).splitlines()
    return [n for n in names if n.endswith(".ipynb") and not n.startswith(EXCLUDE_DIRS)]


def _is_fast_notebook(nb):
    """Ноутбук с FAST этой задачи: есть ячейка b15-fast* или код, читающий COURSE_FAST.
    Ячейки b15-session-break (B15a) сюда не относятся."""
    for c in nb["cells"]:
        if _mid(c).startswith(FAST_ID):
            return True
        if c.get("cell_type") == "code" and "COURSE_FAST" in _src(c):
            return True
    return False


@functools.lru_cache(maxsize=None)
def FAST_NBS_REV():
    return sorted(n for n in _notebooks_at(REV_NB) if _is_fast_notebook(_nb(REV_NB, n)))


def _subs(src):
    return SUB_RE.findall(src)


def _adr_section(rev=None):
    text = _text(rev or REV_ALL, ADR)
    assert ADR_SECTION in text, f"в ADR нет раздела «{ADR_SECTION}» (REV={rev or REV_ALL})"
    part = text.split(ADR_SECTION, 1)[1]
    m = re.search(r"\n## ", part)
    return part[: m.start()] if m else part


def _adr_rows():
    """Строки таблицы замеров 10: (cell_id, t_full, t_fast_list, param, decision)."""
    rows = []
    for ln in _adr_section().split("\n"):
        if not ln.startswith("| 10 ·"):
            continue
        cols = [c.strip() for c in ln.strip().strip("|").split("|")]
        cid = re.search(r"`([^`]+)`", cols[0]).group(1)
        t_full = float(re.match(r"([0-9.]+)", cols[1]).group(1))
        t_fast = [float(x) for x in re.findall(r"([0-9]+\.[0-9]+)", cols[2])]   # основной и контрольный
        decision = cols[-1].strip("`")
        rows.append((cid, t_full, t_fast, cols[3], decision))
    return rows


# ---------------------------------------------------------------- границы коммитов
def test_bnd_1_task_files_within_whitelist():
    extra = TASK_FILES - WHITELIST
    assert not extra, f"файлы вне белого списка B15b: {sorted(extra)}"


def test_bnd_2_only_lecture10_notebook_changed_p4_and_13_untouched():
    nbs = {f for f in TASK_FILES if f.endswith(".ipynb")}
    assert nbs == {NB10}, f"ноутбуки задачи: {sorted(nbs)}"
    for rel in (NB_P4, README_P4, NB13):
        assert rel not in TASK_FILES, f"файл вне задачи изменён: {rel}"


def test_bnd_3_adr_0019_section_on_rev():
    assert _exists(REV_ALL, ADR), f"{ADR} нет на REV_ALL={REV_ALL}"
    assert ADR_SECTION in _text(REV_ALL, ADR), f"на REV нет раздела «{ADR_SECTION}»"


# ---------------------------------------------------------------- INV-3
def test_inv_3_fast_notebooks_at_rev_are_exactly_lecture10():
    """INV-3: ноутбуки с ячейками b15-fast* или COURSE_FAST на REV — ровно лекция 10 (флаг FAST в 13 введён B10c, не B15)."""
    assert FAST_NBS_REV() == [NB10], f"ноутбуки с FAST на REV={REV_NB}: {FAST_NBS_REV()}"


@pytest.mark.parametrize("rel", FAST_NBS_REV() or [NB10])
def test_inv_3_fast_note_and_cell_exact_single_source(rel):
    cells = _nb(REV_NB, rel)["cells"]
    fasts = [c for c in cells if _mid(c) == FAST_ID]
    notes = [c for c in cells if _mid(c) == NOTE_ID]
    assert len(fasts) == 1, f"{rel}: ячеек b15-fast = {len(fasts)}"
    assert len(notes) == 1, f"{rel}: ячеек b15-fast-note = {len(notes)}"
    f, n = fasts[0], notes[0]
    assert f["cell_type"] == "code", f"{rel}: b15-fast не code"
    assert f.get("outputs") == [] and f.get("execution_count") is None, f"{rel}: b15-fast с выводами/счётчиком"
    assert n["cell_type"] == "markdown", f"{rel}: b15-fast-note не markdown"
    assert _src(f) == FAST_SRC, f"{rel}: source b15-fast не совпадает со спекой:\n{_src(f)!r}"
    assert _src(n) == FAST_NOTE_SRC, f"{rel}: source b15-fast-note не совпадает со спекой:\n{_src(n)!r}"


def test_inv_3_fast_position_after_imports_and_before_first_use():
    cells = _nb(REV_NB, NB10)["cells"]
    base_cells = _nb(BASE, NB10)["cells"]
    imp = next(i for i, c in enumerate(base_cells)
               if c.get("cell_type") == "code" and re.search(r"^(import |from \S+ import )", _src(c), re.M))
    fi = next(i for i, c in enumerate(cells) if _mid(c) == FAST_ID)
    ni = next(i for i, c in enumerate(cells) if _mid(c) == NOTE_ID)
    assert ni == fi - 1, f"b15-fast-note ({ni}) должна стоять непосредственно перед b15-fast ({fi})"
    assert fi == imp + 2, f"b15-fast ({fi}) — не сразу после первой import-ячейки (BASE {imp}) через оговорку"
    uses = [i for i, c in enumerate(cells)
            if c.get("cell_type") == "code" and _mid(c) != FAST_ID and re.search(r"\bFAST\b", _src(c))]
    assert uses and min(uses) > fi, f"первое использование FAST ({uses[:1]}) не после b15-fast ({fi})"


def test_inv_3_fast_default_is_false_and_env_switch_works():
    """INV-3 (поведение): ячейка b15-fast без COURSE_FAST даёт FAST=False; с COURSE_FAST=1 — True."""
    cell = _find(_nb(REV_NB, NB10)["cells"], FAST_ID)
    code = _src(cell) + "\nprint(FAST)\n"
    for env_val, want in ((None, "False"), ("1", "True")):
        env = {k: v for k, v in os.environ.items() if k != "COURSE_FAST"}
        if env_val is not None:
            env["COURSE_FAST"] = env_val
        out = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, env=env,
                             timeout=60, check=True).stdout.strip()
        assert out == want, f"COURSE_FAST={env_val!r}: FAST={out}, ожидалось {want}"


def test_inv_3_other_notebooks_and_p4_readme_byte_equal_base():
    for rel in (NB13, NB_P4, README_P4):
        assert _bytes(REV_NB, rel) == _bytes(BASE, rel), f"{rel} изменён относительно BASE={BASE[:7]}"


# ---------------------------------------------------------------- INV-4
@pytest.mark.parametrize("rel", FAST_NBS_REV() or [NB10])
def test_inv_4_only_substitutions_vs_base(rel):
    """INV-4: после удаления ячеек b15-* и обратной подстановки B каждая ячейка = BASE (source, outputs,
    execution_count, metadata, id, cell_type)."""
    rev_cells = [c for c in _nb(REV_NB, rel)["cells"] if not _b15(c)]
    base_cells = _nb(BASE, rel)["cells"]
    assert len(rev_cells) == len(base_cells), f"{rel}: ячеек без b15 {len(rev_cells)} ≠ BASE {len(base_cells)}"
    for k, (r, b) in enumerate(zip(rev_cells, base_cells)):
        assert r.get("cell_type") == b.get("cell_type") and r.get("id") == b.get("id"), f"{rel}[{k}]: тип/id"
        r_src = SUB_RE.sub(r"\2", _src(r))
        assert r_src == _src(b), f"{rel}[{k}] id={_mid(b)}: source после обратной подстановки ≠ BASE\n{r_src!r}\n{_src(b)!r}"
        r_rest = {x: y for x, y in r.items() if x != "source"}
        b_rest = {x: y for x, y in b.items() if x != "source"}
        assert _canon(r_rest) == _canon(b_rest), f"{rel}[{k}] id={_mid(b)}: outputs/execution_count/metadata отличаются"


def test_inv_4_substitution_counts():
    cells = _nb(REV_NB, NB10)["cells"]
    counts = {_mid(c): len(_subs(_src(c))) for c in cells if c.get("cell_type") == "code"}
    total = sum(counts.values())
    assert total >= 3, f"в 10 подстановок {total}, ожидалось ≥ 3"
    for rel in FAST_NBS_REV():
        n = sum(len(_subs(_src(c))) for c in _nb(REV_NB, rel)["cells"] if c.get("cell_type") == "code")
        assert n >= 1, f"{rel}: подстановок {n}, ожидалось ≥ 1"


# ---------------------------------------------------------------- INV-5
def test_inv_5_substitution_values_and_bounds():
    """INV-5: 0 < A < B, B/A ≥ 2; в 10 ровно три пары (31/71, 31/70, 3000/15000) в двух тепловых картах, других нет."""
    cells = _nb(REV_NB, NB10)["cells"]
    per_cell = {}
    for c in cells:
        if c.get("cell_type") != "code":
            continue
        subs = SUB_RE.findall(_src(c))
        if subs:
            per_cell[_mid(c)] = subs
    for cid, subs in per_cell.items():
        for a, b in subs:
            a_i, b_i = int(a), int(b)
            assert 0 < a_i < b_i and b_i / a_i >= 2, f"{cid}: подстановка {a} if FAST else {b} нарушает INV-5"
    assert sorted(per_cell) == sorted(HEAVY_10), f"ячейки с подстановкой в 10: {sorted(per_cell)}"
    for cid in HEAVY_10:
        assert per_cell[cid] == PATTERNS_10, f"{cid}: подстановки {per_cell[cid]} ≠ {PATTERNS_10}"


def test_inv_5_adr_fast_rows_equal_substitution_cells_and_not_touch_byte_equal():
    rows = _adr_rows()
    decisions = {cid: d for cid, _, _, _, d in rows}
    for cid, d in decisions.items():
        assert d == "FAST" or d.startswith("не трогать: "), f"{cid}: решение «{d}» не из {{FAST | не трогать: …}}"
    fast_rows = {cid for cid, d in decisions.items() if d == "FAST"}
    subs_cells = set(per_cell_subs_ids())
    assert fast_rows == subs_cells == set(HEAVY_10), \
        f"ADR FAST={sorted(fast_rows)}, подстановки={sorted(subs_cells)}, ожидалось {sorted(HEAVY_10)}"
    for cid in NOT_TOUCH_10:
        assert decisions.get(cid, "").startswith("не трогать: "), f"{cid}: в ADR нет строки «не трогать»"
        r = _find([c for c in _nb(REV_NB, NB10)["cells"]], cid)
        b = _find(_nb(BASE, NB10)["cells"], cid)
        assert _canon(r) == _canon(b), f"{cid}: ячейка «не трогать» отличается от BASE"


def per_cell_subs_ids():
    cells = _nb(REV_NB, NB10)["cells"]
    return [_mid(c) for c in cells if c.get("cell_type") == "code" and SUB_RE.search(_src(c))]


def test_inv_5_adr_p4_line_names_cell_and_timings():
    """INV-5/INV-7 для П4: ADR фиксирует «тяжёлых нет» и самую долгую ячейку; эта ячейка существует в П4 (BASE)."""
    sec = _adr_section()
    m = re.search(r"\*\*П4:\*\* тяжёлых нет; весь ноутбук ([0-9.]+) с, максимум ([0-9.]+) с \(`([^`]+)`, индекс (\d+)\)",
                  sec)
    assert m, "в ADR нет строки «П4: тяжёлых нет …»"
    total, mx, cid, idx = float(m.group(1)), float(m.group(2)), m.group(3), int(m.group(4))
    assert mx < 30 and total >= mx, f"П4 ADR: максимум {mx} с, весь {total} с"
    base_cells = _nb(BASE, NB_P4)["cells"]
    assert idx < len(base_cells) and base_cells[idx].get("id") == cid, \
        f"в П4 BASE ячейка {cid} не на индексе {idx}"
    assert not any(_mid(c) == FAST_ID for c in _nb(REV_NB, NB_P4)["cells"]), "в П4 появилась ячейка b15-fast"


def test_inv_5_adr_ratio_fast_vs_full_at_most_half():
    """INV-5 (критерий 5): для каждой карты t(FAST=True) ≤ 0.5 · t(FAST=False) — и по основному замеру, и по контрольному."""
    rows = {cid: (tf, tfa) for cid, tf, tfa, _, _ in _adr_rows()}
    for cid in HEAVY_10:
        full, fast = rows[cid][0], rows[cid][1]
        assert fast, f"{cid}: нет времени FAST в ADR"
        for t in fast:
            assert t <= 0.5 * full, f"{cid}: FAST {t} > 0.5·{full} = {0.5 * full}"
        assert full >= 30, f"{cid}: в ADR полный режим {full} с < 30 с — ячейка не тяжёлая"
    assert rows.get("code-inflation") and rows["code-inflation"][0] >= 30, "code-inflation: нет замера ≥ 30 с в ADR"


def test_inv_7_adr_qualitative_values_within_tolerance():
    """INV-7 (по ADR): экономия на диагонали FAST ∈ [0.5, 8] % от N_max с минимумом > 0; падение мощности
    у θ_MDE < 5 п.п. (значения из раздела «Качественные выводы» ADR, не сравниваются с BASE)."""
    sec = _adr_section()
    m = re.search(r"экономия на диагонали ([0-9.]+)–([0-9.]+) % от N_max \(полный режим [^)]*\)", sec)
    assert m, "в ADR нет строки «экономия на диагонали … % от N_max»"
    lo, hi = float(m.group(1)), float(m.group(2))
    assert 0.5 <= lo <= hi <= 8 and lo > 0, f"ADR экономия {lo}–{hi} % вне [0.5, 8]"
    d = re.search(r"падение мощности на диагонали у θ_MDE ([0-9.]+) п\.п\.", sec)
    assert d, "в ADR нет строки «падение мощности на диагонали у θ_MDE»"
    assert float(d.group(1)) < 5, f"ADR падение мощности {d.group(1)} п.п. ≥ 5"


# ---------------------------------------------------------------- INV-6 / INV-7 (исполнение)
@pytest.fixture(scope="module")
def executed_nb10():
    """Исполнение лекции 10 через nbclient с COURSE_FAST=1: один прогон на модуль, последовательно."""
    import nbformat
    from nbclient import NotebookClient
    raw = _nb(REV_NB, NB10)
    for c in raw["cells"]:
        c["source"] = _src(c)
    nb = nbformat.from_dict(raw)
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("COURSE_FAST", "1")
        mp.delenv("MPLBACKEND", raising=False)
        client = NotebookClient(nb, timeout=600, kernel_name="python3", allow_errors=True, record_timing=True,
                                resources={"metadata": {"path": str(ROOT / NB10_DIR)}})
        client.execute()
    return nb


def _seconds(cell):
    ex = cell.get("metadata", {}).get("execution", {})
    t0, t1 = ex.get("iopub.execute_input"), ex.get("iopub.status.idle")
    assert t0 and t1, f"нет таймингов record_timing в ячейке {_mid(cell)}"
    f = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))
    return (f(t1) - f(t0)).total_seconds()


def _error_ids(nb):
    return {_mid(c) or c.get("id") for c in nb["cells"]
            if any(o.get("output_type") == "error" for o in c.get("outputs", []))}


@pytest.mark.slow
def test_inv_6_slow_no_new_errors_and_asserts_pass(executed_nb10):
    """INV-6 (slow): множество ячеек с error ⊆ множество ячеек с error в BASE (на уровне ячеек — пусто:
    три ImportError BASE лежат в metadata.widgets и не привязаны к ячейкам); ячейки с assert / «# Проверка» без error."""
    base_err = _error_ids(_nb(BASE, NB10))
    fresh = _error_ids(executed_nb10)
    assert fresh <= base_err, f"новые ячейки с ошибкой: {sorted(fresh - base_err)}"
    for c in executed_nb10["cells"]:
        s = _src(c)
        if c.get("cell_type") == "code" and (re.search(r"\bassert\b", s) or s.lstrip().startswith("# Проверка")):
            assert not any(o.get("output_type") == "error" for o in c.get("outputs", [])), \
                f"ячейка проверки {_mid(c)} упала"


@pytest.mark.slow
def test_inv_6_slow_heatmaps_le_120s_and_other_substituted_le_30s(executed_nb10):
    """INV-6 (slow): каждая карта ≤ 120 с; прочие ячейки с подстановкой (в 10 их нет) ≤ 30 с."""
    times = {}
    for c in executed_nb10["cells"]:
        if c.get("cell_type") == "code" and SUB_RE.search(_src(c)):
            times[_mid(c)] = _seconds(c)
    assert sorted(times) == sorted(HEAVY_10), f"ячейки с подстановкой: {sorted(times)}"
    for cid in HEAVY_10:
        assert times[cid] <= 120, f"{cid}: {times[cid]:.1f} с > 120"


@pytest.mark.slow
def test_inv_7_slow_heatmap_lines_qualitative(executed_nb10):
    """INV-7 (slow): под COURSE_FAST=1 строки stdout карт сохраняют смысл текста: экономия на диагонали
    ⊂ [0.5, 8] % от N_max с минимумом > 0; падение мощности на диагонали у θ_MDE < 5 п.п."""
    by_id = {_mid(c): c for c in executed_nb10["cells"]}
    text_sav = "".join(o.get("text", "") for o in by_id["code-heatmap"]["outputs"] if o.get("name") == "stdout")
    m = re.search(r"экономия на диагонали: от ([0-9.]+)% до ([0-9.]+)% от N_max", text_sav)
    assert m, f"нет строки «экономия на диагонали…» в stdout карты: {text_sav[-300:]!r}"
    lo, hi = float(m.group(1)), float(m.group(2))
    assert 0.5 <= lo <= hi <= 8 and lo > 0, f"экономия {lo}–{hi} % вне [0.5, 8]"
    text_pow = "".join(o.get("text", "") for o in by_id["code-powerloss-heatmap"]["outputs"] if o.get("name") == "stdout")
    p = re.search(r"падение мощности на диагонали у θ_MDE: ([0-9.]+) п\.п\.", text_pow)
    assert p, f"нет строки «падение мощности…» в stdout карты: {text_pow[-300:]!r}"
    assert float(p.group(1)) < 5, f"падение мощности {p.group(1)} п.п. ≥ 5"
