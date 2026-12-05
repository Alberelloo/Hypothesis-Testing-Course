"""Тесты B15c: замер П3, 05, 12, 13 и решения по FAST в ADR 0019 (specs/B15.md, ревизия 3; INV-3…INV-7 в части
B15c; критерий 7 — итоговая таблица ADR; ADR 0019 разделы «Решение (B15c)» и «Итоговая таблица замеров B15»).

Конвенции tests/README.md (регрессионные тесты задачи Bxx):
- объекты задачи — коммиты с темой, начинающейся с «B15c:»; BASE = родитель первого из них (3da551b);
- REV = последний коммит «B15c:» (сейчас 275827a); env B15C_REV переопределяет: B15C_REV=275827a^ — состояние до
  задачи, тесты по ADR обязаны падать (детектирующая сила);
- тексты ноутбуков, README, ADR и PROGRESS читаются с REV через git show, а не из рабочего дерева;
  исключение — строка tests/README.md (файл самой задачи, до коммита читается из рабочего дерева);
- белый список файлов задачи — файлы коммитов «B15c:» плюс заранее разрешённые reports/tester-B15c.md,
  reports/reviewer-B15c.md, tests/test_B15c.py, tests/README.md.

Исполнение (slow) не требуется: ноутбуки П3, 05, 12, 13 и их README побайтно равны BASE, ячеек b15-fast* и
подстановок «A if FAST else B» в них нет, поэтому исполнения с COURSE_FAST=1 у задачи нет (INV-6 не применяется).
Замеры времени ячеек (ADR) тестами не перепроверяются: они зависят от машины; тест проверяет согласованность
таблиц ADR между собой, с ноутбуками (id, индексы, литералы, числа из выводов) и с правилом отбора спеки.
"""
import copy
import functools
import json
import os
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
C1 = "1. Дизайн и анализ экспериментов"
TASK = "B15c:"
ADR = "docs/decisions/0019-b15-sessions-fast.md"
PROGRESS = "docs/PROGRESS.md"
BACKLOG = "IMPROVEMENT-BACKLOG.md"
SEC_C = "## Решение (B15c)"
SEC_TOTAL = "## Итоговая таблица замеров B15"
PREFIX_B15 = "b15-"
FAST_ID_PREFIX = "b15-fast"
SUB_RE = re.compile(r"([0-9][0-9_.]*) if FAST else ([0-9][0-9_.]*)")
EXCLUDE_DIRS = (".venv", "site_build", "site_out")

# занятие -> (ноутбук, README) по путям на REV
LESSONS = {
    "П3": (f"{C1}/П3. Тестирование в оффлайн/practice.ipynb", f"{C1}/П3. Тестирование в оффлайн/README.md"),
    "05": (f"{C1}/05. Методы ускорения AB тестов/lecture.ipynb", f"{C1}/05. Методы ускорения AB тестов/README.md"),
    "12": (f"{C1}/12. Кластерные AB тесты/lecture.ipynb", f"{C1}/12. Кластерные AB тесты/README.md"),
    "13": (f"{C1}/13. Байесовские AB тесты/lecture.ipynb", f"{C1}/13. Байесовские AB тесты/README.md"),
}
NB_13 = LESSONS["13"][0]
# все занятия B15 с ADR 0019 (итоговая таблица): занятие -> (пар, README)
B15_TOTAL = {
    "10": (1, f"{C1}/10. Futility-анализ/README.md"),
    "П4": (2, f"{C1}/П4. Последовательное тестирование/README.md"),
    "П3": (2, LESSONS["П3"][1]),
    "05": (2, LESSONS["05"][1]),
    "12": (2, LESSONS["12"][1]),
    "13": (1, LESSONS["13"][1]),
}
TASK_NOTEBOOK_FILES = {p for nb, rd in LESSONS.values() for p in (nb, rd)}

# Тяжёлые ячейки (>= 30 с) по ADR B15c: занятие -> (id, индекс, решение-префикс)
HEAVY_EXPECTED = {
    ("П3", "cell-085", 86),
    ("05", "9aaf00dc248c", 70),
    ("12", "gen024", 24),
    ("12", "gen028", 28),
}
# Пара 1 (ADR): занятие -> (число code-ячеек до разреза, время пары 1, весь ноутбук)
PAIR1_EXPECTED = {"П3": (35, 25.2, 86.2), "05": (12, 42.8, 157.4), "12": (18, 94.8, 146.1)}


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
assert COMMITS, "нет коммитов с темой «B15c:»"
BASE = f"{COMMITS[0]}^"
ENV_REV = os.environ.get("B15C_REV")
REV = ENV_REV or COMMITS[-1]
TASK_FILES = set().union(*(_files_of(h) for h in COMMITS))
WHITELIST = {
    ADR, PROGRESS, BACKLOG, "specs/B15.md", "reports/coder-B15c.md", "reports/tester-B15c.md",
    "reports/reviewer-B15c.md", "tests/test_B15c.py", "tests/README.md",
}


# ---------------------------------------------------------------- разбор
def _j(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _src(cell):
    return _j(cell.get("source", ""))


def _cid(cell):
    return (cell.get("metadata") or {}).get("id") or cell.get("id") or ""


def _outputs_text(cell):
    out = ""
    for o in cell.get("outputs", []):
        out += "".join(o.get("text", []))
        d = o.get("data", {})
        out += "".join(d.get("text/plain", [])) + "".join(d.get("text/html", []))
    return out


def _canon(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True)


@functools.lru_cache(maxsize=None)
def _nb(rev, rel):
    return json.loads(_bytes(rev, rel).decode("utf-8"))


def _index(cells, cid):
    hits = [i for i, c in enumerate(cells) if _cid(c) == cid]
    assert len(hits) == 1, f"ячеек с id «{cid}»: {len(hits)}"
    return hits[0]


def _sub_ids(nb):
    return {_cid(c) for c in nb["cells"] if c.get("cell_type") == "code" and SUB_RE.search(_src(c))}


def _b15c_violations(nb, base_nb):
    """Нарушения B15c в ноутбуке относительно BASE: ячейки b15-fast*, чтение COURSE_FAST и новые подстановки
    «A if FAST else B» (по id ячеек). Подстановки, которые уже были в BASE (13: ADR 0010 D4), не нарушение."""
    out = []
    for i, c in enumerate(nb["cells"]):
        if _cid(c).startswith(FAST_ID_PREFIX):
            out.append(f"ячейка {i} id={_cid(c)} (b15-fast*)")
        if c.get("cell_type") == "code" and "COURSE_FAST" in _src(c):
            out.append(f"ячейка {i} id={_cid(c)} читает COURSE_FAST")
    new_subs = _sub_ids(nb) - _sub_ids(base_nb)
    for cid in sorted(new_subs):
        out.append(f"новая подстановка «A if FAST else B» в ячейке id={cid}")
    return out


def _adr_section(rev, head):
    text = _text(rev, ADR)
    assert head in text, f"в ADR нет раздела «{head}» (REV={rev})"
    part = text.split(head, 1)[1]
    m = re.search(r"\n## ", part)
    return part[: m.start()] if m else part


def _adr_c(rev=None):
    return _adr_section(rev or REV, SEC_C)


def _adr_total(rev=None):
    return _adr_section(rev or REV, SEC_TOTAL)


def _cols(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


HEAVY_ROW = re.compile(r"^\| (П3|05|12|13|10|П4) · `([^`]+)`(?: \(индекс (\d+)\))? \|")


def _heavy_rows(rev=None):
    rows = []
    for ln in _adr_c(rev).split("\n"):
        m = HEAVY_ROW.match(ln)
        if not m:
            continue
        cols = _cols(ln)
        rows.append({"lesson": m.group(1), "cid": m.group(2),
                     "idx": int(m.group(3)) if m.group(3) else None,
                     "t_full": float(re.match(r"[0-9.]+", cols[1]).group(0)),
                     "t_fast": cols[2], "param": cols[3], "decision": cols[4].strip("`")})
    return rows


PAIR1_ROW = re.compile(r"^\| (П3|05|12) \| (.+?) \| (\d+) \| ([0-9.]+) \| ([0-9.]+) \|$")


def _pair1_rows(rev=None):
    out = {}
    for ln in _adr_c(rev).split("\n"):
        m = PAIR1_ROW.match(ln)
        if m:
            out[m.group(1)] = {"count": int(m.group(3)), "t_pair1": float(m.group(4)),
                               "t_total": float(m.group(5))}
    return out


def _total_rows(rev=None):
    rows = {}
    for ln in _adr_total(rev).split("\n"):
        if not ln.startswith("| ") or ln.startswith("| Занятие") or ln.startswith("|---"):
            continue
        cols = _cols(ln)
        if len(cols) != 7:
            continue
        p1 = cols[6]
        rows[cols[0]] = {
            "pairs": int(cols[1]),
            "total": float(re.match(r"[0-9.]+", cols[2]).group(0)),
            "max": float(re.match(r"[0-9.]+", cols[3]).group(0)),
            "max_text": cols[3],
            "heavy": cols[4],
            "fast": cols[5],
            "pair1": float(re.match(r"[0-9.]+", p1).group(0)) if re.match(r"[0-9.]+", p1) else None,
        }
    return rows


def _norm_ws(s):
    return re.sub(r"\s+", " ", s)


# ---------------------------------------------------------------- границы коммитов
def test_bnd_1_task_files_within_whitelist():
    """Файлы задачи = объединение файлов коммитов «B15c:» против родителей; ничего вне белого списка."""
    assert COMMITS, "нет коммитов B15c"
    extra = TASK_FILES - WHITELIST
    assert not extra, f"файлы вне белого списка B15c: {sorted(extra)}"


def test_bnd_2_no_notebook_and_no_lesson_readme_in_task():
    """Ни одного *.ipynb и ни одного README занятия среди файлов задачи (спека: ноутбуки не меняются)."""
    nbs = {f for f in TASK_FILES if f.endswith(".ipynb")}
    assert not nbs, f"ноутбуки в коммитах B15c: {sorted(nbs)}"
    readmes = {f for f in TASK_FILES if f.endswith("README.md") and f != "tests/README.md"}
    assert not readmes, f"README занятий в коммитах B15c: {sorted(readmes)}"


def test_bnd_3_adr_section_and_progress_on_rev():
    """На REV есть раздел «Решение (B15c)», итоговая таблица и строка B15c в PROGRESS и бэклоге."""
    assert SEC_C in _text(REV, ADR) and SEC_TOTAL in _text(REV, ADR), f"ADR на REV={REV[:7]} без разделов B15c"
    assert "| B15c |" in _text(REV, PROGRESS), "в PROGRESS на REV нет строки B15c"
    assert "B15c" in _text(REV, BACKLOG), "в бэклоге на REV нет B15c"


# ---------------------------------------------------------------- INV-3 / INV-4: ноутбуки не менялись
@pytest.mark.parametrize("rel", sorted(TASK_NOTEBOOK_FILES))
def test_inv_3_notebooks_and_readmes_byte_equal_base(rel):
    """П3, 05, 12, 13 и их README на REV побайтно равны BASE (спека: замер без правок ноутбуков)."""
    assert _bytes(REV, rel) == _bytes(BASE, rel), f"{rel} на REV={REV[:7]} отличается от BASE={BASE[:7]}"


@pytest.mark.parametrize("lesson", sorted(LESSONS))
def test_inv_3_no_b15_fast_cells_in_b15c_notebooks(lesson):
    """Опознание по id b15-fast* (не по подстроке FAST: в 13 FAST есть по ADR 0010 D4)."""
    nb_rel, _ = LESSONS[lesson]
    nb = _nb(REV, nb_rel)
    fast = [_cid(c) for c in nb["cells"] if _cid(c).startswith(FAST_ID_PREFIX)]
    assert not fast, f"{lesson}: ячейки b15-fast*: {fast}"
    assert _b15c_violations(nb, _nb(BASE, nb_rel)) == [], f"{lesson}: нарушения B15c"


def test_inv_4_no_new_substitution_in_b15c_notebooks():
    """Ни в одном из четырёх ноутбуков на REV нет новых подстановок «A if FAST else B» относительно BASE;
    в П3, 05, 12 их нет вовсе."""
    for lesson, (nb_rel, _) in LESSONS.items():
        rev_ids = _sub_ids(_nb(REV, nb_rel))
        base_ids = _sub_ids(_nb(BASE, nb_rel))
        assert rev_ids == base_ids, f"{lesson}: подстановки на REV {sorted(rev_ids)} ≠ BASE {sorted(base_ids)}"
        if lesson != "13":
            assert not rev_ids, f"{lesson}: подстановки «A if FAST else B»: {sorted(rev_ids)}"


def test_inv_3_selfcheck_detector_flags_inserted_fast_cell_and_substitution():
    """Детектор нарушений ловит синтетику: вставленная ячейка b15-fast и новая подстановка в 05."""
    nb_rel = LESSONS["П3"][0]
    base = _nb(BASE, nb_rel)
    assert _b15c_violations(base, base) == [], "на BASE детектор должен молчать"
    mutated = copy.deepcopy(base)
    mutated["cells"].insert(0, {"cell_type": "code", "metadata": {"id": "b15-fast"}, "source": "FAST = True",
                                "outputs": [], "execution_count": None})
    v = _b15c_violations(mutated, base)
    assert any("b15-fast" in x for x in v), f"вставка b15-fast не замечена: {v}"

    nb05 = LESSONS["05"][0]
    base05 = _nb(BASE, nb05)
    mut05 = copy.deepcopy(base05)
    cell = _find_by_id(mut05["cells"], "9aaf00dc248c")
    cell["source"] = _src(cell).replace('"n_simulations": 150', '"n_simulations": 30 if FAST else 150', 1)
    v05 = _b15c_violations(mut05, base05)
    assert any("9aaf00dc248c" in x and "подстановка" in x for x in v05), f"подстановка не замечена: {v05}"


def _find_by_id(cells, cid):
    return cells[_index(cells, cid)]


# ---------------------------------------------------------------- INV-5: решения ADR ↔ ноутбуки
def test_inv_5_heavy_rows_are_exactly_the_cells_ge_30s_and_timings_consistent():
    """Строки «ячейка · время» ADR (П3, 05, 12): ровно четыре ячейки ≥ 30 с; каждая существует в ноутбуке
    с указанным индексом; время ≥ 30 с; решение — «не трогать: <причина>»; 13 — без строк ≥ 30 с."""
    rows = _heavy_rows()
    got = {(r["lesson"], r["cid"], r["idx"]) for r in rows}
    assert got == HEAVY_EXPECTED, f"строки ADR ≠ ожидаемые: {sorted(got ^ HEAVY_EXPECTED)}"
    for r in rows:
        assert r["t_full"] >= 30, f"{r['cid']}: {r['t_full']} с < 30"
        assert re.match(r"^не трогать: .+", r["decision"]), f"{r['cid']}: решение «{r['decision']}»"
        nb_rel = LESSONS[r["lesson"]][0]
        cells = _nb(REV, nb_rel)["cells"]
        i = _index(cells, r["cid"])
        assert i == r["idx"], f"{r['cid']}: в ноутбуке индекс {i}, в ADR {r['idx']}"
    assert not any(r["lesson"] == "13" for r in rows), "в 13 строки ≥ 30 с не ожидаются (тяжёлых нет)"


def test_inv_5_heavy_cells_listed_in_total_table_match_rows():
    """Колонка «Ячейки ≥ 30 с» итоговой таблицы для П3, 05, 12, 13 совпадает со строками ADR."""
    tot = _total_rows()
    assert "не трогать" in tot["П3"]["heavy"] and "cell-085" in tot["П3"]["heavy"], tot["П3"]["heavy"]
    assert "9aaf00dc248c" in tot["05"]["heavy"], tot["05"]["heavy"]
    assert "gen024" in tot["12"]["heavy"] and "gen028" in tot["12"]["heavy"], tot["12"]["heavy"]
    assert tot["13"]["heavy"] == "нет", tot["13"]["heavy"]
    assert tot["П4"]["heavy"] == "нет", "П4 (B15b): тяжёлых ячеек ≥ 30 с в ADR быть не должно"


@pytest.mark.parametrize("lesson", ["П3", "05", "12", "13"])
def test_inv_5_fast_not_added_and_fast_decisions_absent(lesson):
    """FAST не добавлен, если нет решения FAST: в таблице B15c нет строк «FAST» для П3, 05, 12, 13; в 13
    FAST — по ADR 0010 D4 (не меняется)."""
    for r in _heavy_rows():
        if r["lesson"] == lesson:
            assert r["decision"] != "FAST", f"{r['cid']}: решение FAST без подстановки"
    tot = _total_rows()[lesson]
    if lesson == "13":
        assert "ADR 0010" in tot["fast"], tot["fast"]
    else:
        assert tot["fast"] == "нет", f"{lesson}: колонка FAST = «{tot['fast']}»"


def test_inv_5_not_touch_cells_byte_equal_base():
    """Ячейки «не трогать» на REV побайтно (source, outputs, metadata, execution_count) равны BASE."""
    for r in _heavy_rows():
        nb_rel = LESSONS[r["lesson"]][0]
        rev_c = _find_by_id(_nb(REV, nb_rel)["cells"], r["cid"])
        base_c = _find_by_id(_nb(BASE, nb_rel)["cells"], r["cid"])
        assert _canon(rev_c) == _canon(base_c), f"{r['cid']}: ячейка «не трогать» отличается от BASE"


@pytest.mark.parametrize(("lesson", "cid", "literals_in"), [
    ("П3", "cell-085", ["range(100)", "/ 101"]),
    ("05", "9aaf00dc248c", ['"n_simulations": 150']),
    ("12", "gen028", ["reps=1500"]),
])
def test_inv_5_parameter_literals_in_adr_exist_in_cell(lesson, cid, literals_in):
    """Литералы «параметр B→A» из ADR встречаются в самой ячейке (а не выдуманы)."""
    cells = _nb(REV, LESSONS[lesson][0])["cells"]
    src = _src(_find_by_id(cells, cid))
    for lit in literals_in:
        assert lit in src, f"{lesson} {cid}: литерала «{lit}» нет в ячейке"


def test_inv_5_gen024_repetitions_come_from_defining_cell():
    """12 gen024: литерала повторов в ячейке нет; умолчание reps=3000 берётся из compare_designs (gen022)."""
    cells = _nb(REV, LESSONS["12"][0])["cells"]
    assert "reps" not in _src(_find_by_id(cells, "gen024")), "gen024 содержит литерал reps — ADR неверен"
    assert "reps=3000" in _src(_find_by_id(cells, "gen022")), "gen022: умолчание reps=3000 не найдено"
    assert "compare_designs(r)" in _src(_find_by_id(cells, "gen024")), "gen024 не вызывает compare_designs(r)"


# Правило отбора спеки: A ∈ [B/10, B/5] (уменьшение в 5–10 раз); допуск ≥ 3·SE при R = A. Наиболее щадящее
# A = B/5 (больше повторов — меньше SE): если при R = B/5 допуск не выполнен, ни одно A ≤ B/5 не работает.
# Числа — из ADR (пункты 1, 2, 4) и выводов ячеек; формулы спеки: доля SE = √(p(1−p)/R), SD: SE = σ/√(2(R−1)).
ADMISSIBILITY = [
    ("П3", "cell-085", 100, [("share", 0.079, 0.029)]),          # p̂ = 8/101, допуск p̂ − 0.05
    ("05", "9aaf00dc248c", 150, [("sd", 0.075, 0.009),           # SD оценки, допуск SD − средняя SE
                                 ("share", 0.107, 0.057)]),      # ошибка I рода, допуск 0.107 − 0.05
    ("12", "gen028", 1500, [("share", 0.083, 0.033)]),           # CR1 на 100 кластерах, допуск p̂ − 0.05
]


def _r_min(kind, x, delta):
    """Наименьшее R, при котором 3·SE ≤ допуск (формулы спеки)."""
    if kind == "share":
        return 9 * x * (1 - x) / delta ** 2
    if kind == "sd":
        return 1 + (3 * x / delta) ** 2 / 2
    raise ValueError(kind)


@pytest.mark.parametrize(("lesson", "cid", "b", "checks"), ADMISSIBILITY)
def test_inv_5_no_admissible_reduction_by_se_rule(lesson, cid, b, checks):
    """«Не трогать» обосновано: при самом щадящем A = B/5 хотя бы один допуск не ≥ 3·SE (ни одно A в [B/10, B/5]
    не проходит). Пункт ADR должен содержать «3·SE»."""
    b_over_5 = b / 5
    fails = [(k, round(_r_min(k, x, d), 1)) for k, x, d in checks if _r_min(k, x, d) > b_over_5]
    assert fails, f"{cid}: все допуски выполнимы при A = B/5 = {b_over_5} — ячейку надо было уменьшать"
    cells = _nb(REV, LESSONS[lesson][0])["cells"]
    assert B_FROM_LITERAL_OK[cid](_src(_find_by_id(cells, cid)), b), f"{cid}: B={b} не совпадает с ячейкой"
    paragraph = _item_paragraph(cid)
    assert "3·SE" in paragraph, f"{cid}: в ADR нет оценки «3·SE» по ячейке"


def _b_check_p3(src, b):
    return f"range({b})" in src


def _b_check_05(src, b):
    return f'"n_simulations": {b}' in src


def _b_check_12(src, b):
    return f"reps={b}" in src


B_FROM_LITERAL_OK = {"cell-085": _b_check_p3, "9aaf00dc248c": _b_check_05, "gen028": _b_check_12}


def _item_paragraph(cid):
    """Нумерованный пункт ADR (1. *…*, 2. *…* …) с обратным апострофом-id ячейки."""
    sec = _adr_c()
    items = re.split(r"\n(?=\d\. \*)", sec)
    hits = [it.split("\n\n")[0] for it in items if re.match(r"^\d\. \*", it) and f"`{cid}`" in it]
    assert len(hits) == 1, f"пунктов ADR с ячейкой {cid}: {len(hits)}"
    return _norm_ws(hits[0])


@pytest.mark.parametrize(("lesson", "cid", "outs"), [
    ("П3", "cell-085", [("0.079", "0.079")]),    # p̂ по таблице «p (перестановки)»
    ("05", "9aaf00dc248c", [("0.075", "0.075"), ("0.107", "10.7 %"), ("0.066", "0.066")]),
    ("12", "gen028", [("0.083", "0.083")]),
])
def test_inv_7_numbers_of_admissibility_come_from_cell_outputs(lesson, cid, outs):
    """Числа, на которых строится допуск, — из вывода ячейки (CLAUDE.md §3.2), а не набраны руками:
    (а) они есть в выводе ячейки; (б) пункт ADR с этой ячейкой цитирует то же число (в виде «10.7 %» для доли 0.107)."""
    cells = _nb(REV, LESSONS[lesson][0])["cells"]
    text = _outputs_text(_find_by_id(cells, cid))
    para = _item_paragraph(cid)
    for out_x, adr_x in outs:
        assert out_x in text, f"{cid}: числа «{out_x}» нет в выводе ячейки"
        assert adr_x in para, f"{cid}: пункт ADR не цитирует число «{adr_x}» из вывода ({out_x})"


@pytest.mark.parametrize(("lesson", "cid"), [("П3", "cell-085"), ("05", "9aaf00dc248c"), ("12", "gen024"),
                                             ("12", "gen028")])
def test_inv_7_each_heavy_cell_has_tolerance_line_in_adr(lesson, cid):
    """INV-7 (B15c): по одной строке на каждую тяжёлую ячейку — вывод, который она поддерживает, и допуск (3·SE)."""
    p = _item_paragraph(cid)
    assert "допуск" in p, f"{cid}: в пункте ADR нет слова «допуск»: {p[:120]}"
    assert "3·SE" in p, f"{cid}: в пункте ADR нет «3·SE»"


def test_inv_7_gen024_tolerance_numbers_present_not_rederived():
    """gen024: формула SE для разности двух стратифицированных оценок в спеке не задана — тестер проверяет только,
    что числа допуска (0.019) и 3·SE (0.025 при A = 600) записаны в ADR (пересчёт — в отчёте как непокрытое)."""
    p = _item_paragraph("gen024")
    assert "0.019" in p and "0.025" in p and "600" in p, p[:200]


# ---------------------------------------------------------------- INV-5 / criterion: пара 1 и B15d
def test_inv_adr_pair1_counts_and_break_consistent_with_notebook():
    """Для П3, 05, 12: число code-ячеек до b15-session-break совпадает с ADR; тяжёлые ячейки пары 1 учтены
    в времени пары 1 (время ≥ сумма их времён)."""
    pair1 = _pair1_rows()
    assert set(pair1) == set(PAIR1_EXPECTED), f"строки пары 1 в ADR: {sorted(pair1)}"
    heavy = _heavy_rows()
    for lesson, (count, t1, total) in PAIR1_EXPECTED.items():
        assert pair1[lesson]["count"] == count and pair1[lesson]["t_pair1"] == t1 and pair1[lesson]["t_total"] == total
        cells = _nb(REV, LESSONS[lesson][0])["cells"]
        brk = _index(cells, "b15-session-break")
        n_code = sum(1 for c in cells[:brk] if c.get("cell_type") == "code")
        assert n_code == count, f"{lesson}: code-ячеек до разреза {n_code}, в ADR {count}"
        heavy_in_p1 = [r for r in heavy if r["lesson"] == lesson and r["idx"] < brk]
        s = sum(r["t_full"] for r in heavy_in_p1)
        assert t1 >= s, f"{lesson}: время пары 1 {t1} < суммы её тяжёлых ячеек {s}"
        assert all(r["idx"] > brk for r in heavy if r["lesson"] == lesson and r not in heavy_in_p1)


def test_inv_adr_pair1_under_5min_and_b15d_not_required_statement():
    """Время пары 1 < 5 мин для всех занятий → в ADR записано, что B15d (кеш на Drive) не требуется."""
    pair1 = _pair1_rows()
    for lesson, row in pair1.items():
        assert row["t_pair1"] < 300, f"{lesson}: пара 1 {row['t_pair1']} с ≥ 5 мин — нужна B15d"
    sec = _norm_ws(_adr_c())
    assert re.search(r"B15d[^.]*не (нужна|требуется|срабатывает)", sec), "в ADR нет вывода «B15d не требуется»"


def test_inv_adr_pair1_totals_within_whole_notebook_and_total_table():
    """Пара 1 ≤ весь ноутбук в ADR; весь ноутбук в разделе B15c = значение итоговой таблицы (П3, 05, 12)."""
    pair1 = _pair1_rows()
    tot = _total_rows()
    for lesson in PAIR1_EXPECTED:
        assert pair1[lesson]["t_pair1"] <= pair1[lesson]["t_total"]
        assert tot[lesson]["total"] == pair1[lesson]["t_total"], f"{lesson}: итог {tot[lesson]['total']} ≠ {pair1[lesson]['t_total']}"
        assert tot[lesson]["pair1"] == pair1[lesson]["t_pair1"], f"{lesson}: пара 1 в итоге ≠ в разделе"


# ---------------------------------------------------------------- итоговая таблица ADR (критерий 7)
def test_crit_7_total_table_has_all_b15_lessons():
    """Итоговая таблица замеров ADR содержит все занятия B15: 10, П4, П3, 05, 12, 13 (ровно они)."""
    tot = _total_rows()
    assert set(tot) == set(B15_TOTAL), f"занятия в итоговой таблице: {sorted(tot)}"


def test_crit_7_total_table_pairs_match_readme_and_spec():
    """Колонка «Пар» совпадает с README: в двух парах — раздел «## Две пары» (B15a), в одной — нет;
    10 и 13 — одна пара (спека, «Вопросы заказчику» п. 3)."""
    tot = _total_rows()
    for lesson, (pairs, readme) in B15_TOTAL.items():
        assert tot[lesson]["pairs"] == pairs, f"{lesson}: пар в таблице {tot[lesson]['pairs']}, ожидалось {pairs}"
        has = "## Две пары" in _text(REV, readme)
        assert has == (pairs == 2), f"{lesson}: «## Две пары» в README {has}, пар {pairs}"


def test_crit_7_total_values_match_sections_and_notebooks():
    """Значения итоговой таблицы для П3, 05, 12, 13 совпадают с разделом B15c и с ячейками ноутбука."""
    tot = _total_rows()
    assert tot["П3"]["max"] == 58.0 and "cell-085" in tot["П3"]["max_text"]
    assert tot["05"]["max"] == 107.9 and "9aaf00dc248c" in tot["05"]["max_text"]
    assert tot["12"]["max"] == 37.5 and "gen024" in tot["12"]["max_text"]
    assert tot["13"]["max"] == 11.9 and "gen081" in tot["13"]["max_text"]
    m13 = re.search(r"весь ноутбук ([0-9.]+) с, максимум ([0-9.]+) с \(`([^`]+)`, индекс (\d+)\)", _norm_ws(_adr_c()))
    assert m13, "в ADR нет строки замера 13"
    assert float(m13.group(1)) == tot["13"]["total"] and float(m13.group(2)) == tot["13"]["max"]
    cells13 = _nb(REV, NB_13)["cells"]
    assert _index(cells13, m13.group(3)) == int(m13.group(4)), "индекс gen081 в 13 не совпадает с ADR"
    for lesson in ("П3", "05", "12"):
        assert tot[lesson]["total"] == _pair1_rows()[lesson]["t_total"]
    # максимум ячейки ≥ 30 с (если есть) и максимум всего ноутбука согласованы с ADR-строками
    for lesson in ("П3", "05", "12"):
        rows = [r for r in _heavy_rows() if r["lesson"] == lesson]
        assert tot[lesson]["max"] == max(r["t_full"] for r in rows), f"{lesson}: максимум ≠ тяжёлые строки"


def test_crit_7_13_no_heavy_and_pm_sample_cells_exist_and_sum_to_44():
    """13: тяжёлых нет (ADR); старые pm.sample-ячейки из ADR существуют, сумма 44.0 с; 13 без новых ячеек b15-*."""
    sec = _norm_ws(_adr_c())
    assert "тяжёлых нет" in sec.split("**13", 1)[1][:300], "в ADR для 13 нет «тяжёлых нет»"
    m = re.search(r"Старые `pm\.sample`[^:]*: (.*?) — всего ([0-9.]+) с", sec)
    assert m, "в ADR нет списка старых pm.sample в 13"
    pairs = re.findall(r"`?(gen\d{3})`? ([0-9.]+)", m.group(1))
    assert len(pairs) == 8, f"в списке pm.sample {len(pairs)} ячеек, ожидалось 8"
    cells = _nb(REV, NB_13)["cells"]
    for cid, _t in pairs:
        _index(cells, cid)
    assert abs(sum(float(t) for _c, t in pairs) - float(m.group(2))) < 1e-6, "сумма pm.sample ≠ заявленной"
    assert float(m.group(2)) == 44.0
    assert not any(_cid(c).startswith(PREFIX_B15) for c in cells), "в 13 появились ячейки b15-*"


def test_crit_7_adr_has_cache_decision_and_b15c_section():
    """Критерий 7: ADR содержит раздел B15c, итоговую таблицу и решение по кешу (не делается)."""
    text = _text(REV, ADR)
    assert SEC_C in text and SEC_TOTAL in text
    assert "**Кеш не делается.**" in text, "в ADR нет решения «Кеш не делается»"


def test_inv_adr_declares_05_measured_with_agg_deviation():
    """Отклонение от спеки (замер 05 с MPLBACKEND=Agg) записано в ADR, а не скрыто."""
    sec = _norm_ws(_adr_c())
    assert "Отклонение для 05" in sec, "в ADR нет пункта «Отклонение для 05»"
    assert "измерен с `MPLBACKEND=Agg`" in sec, "в ADR не записано, что 05 замерено с MPLBACKEND=Agg"


def test_inv_adr_task_status_text_for_b15c_present():
    """Пункт ADR: «FAST не добавлен» для П3, 05, 12 явно записан в разделе B15c (решение, а не умолчание)."""
    sec = _norm_ws(_adr_c())
    assert "`FAST` не добавлен" in sec or "FAST не добавлен" in sec, "в ADR нет записи «FAST не добавлен»"


# ---------------------------------------------------------------- регистрация в tests/README.md
def test_readme_tests_lists_test_b15c():
    """Строка про tests/test_B15c.py в разделе «Что уже есть» tests/README.md (читается из рабочего дерева:
    файл README — часть этой задачи и до коммита на REV ещё не записан)."""
    text = (ROOT / "tests" / "README.md").read_text(encoding="utf-8")
    part = text.split("## Что уже есть", 1)[1].split("\n## ", 1)[0]
    assert "tests/test_B15c.py" in part, "в tests/README.md «Что уже есть» нет строки test_B15c.py"
