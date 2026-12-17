"""Тесты B07c: эксперимент-ревью дизайн-дока в конце лекции 17 и часы 17 (3 ч после Q13).

Инварианты INV-1…INV-5 из specs/B07c.md («Инварианты для тестов»).
Правило tests/README.md («Регрессионные тесты задачи Bxx»):
  (а) что изменила задача — по коммиту TIP = 5a1bf4b против родителя PARENT = 5a1bf4b^ (INV-1, побайтно);
  (б) состояние корпуса — по ревизии REV (по умолчанию HEAD; переопределяется env B07C_REV,
      например B07C_REV=5a1bf4b^ — демонстрация падения на родителе). Точное число ячеек
      на HEAD не проверяется (его законно меняют последующие задачи); точное число новых ячеек
      проверяется только на TIP.
"""
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import hours_canon  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
COURSE_DIR_NAME = "1. Дизайн и анализ экспериментов"
COURSE_README_REL = f"{COURSE_DIR_NAME}/README.md"
LEC_DIR_NAME = "17. AB тесты в компаниях"
LEC_REL = f"{COURSE_DIR_NAME}/{LEC_DIR_NAME}/lecture.ipynb"
LEC_README_REL = f"{COURSE_DIR_NAME}/{LEC_DIR_NAME}/README.md"
PLAN_REL = "PLAN.md"

# Коммиты «B07c:» задачи и число ячеек, которое каждый добавляет (круг 1: +4; круг 2: правка текста, 0).
COMMIT_DELTA = {"5a1bf4b": 4, "796dfd3": 0}
TIP = "5a1bf4b"            # круг 1
PARENT = "5a1bf4b^"        # его родитель
CELLS_BEFORE = 62          # ячейки 0–61 — состояние до B07c, не меняются ни одним коммитом задачи
REV = os.environ.get("B07C_REV", "HEAD")  # ревизия состояния корпуса (INV-1…INV-5, кроме побайтного)

SUBHEADINGS = ["**Гипотеза**", "**Метрики**", "**Рандомизация**",
               "**Размер выборки и длительность**", "**Анализ**", "**Решение**"]
LINK_PREFIX = "https://github.com/Alberelloo/Hypothesis-Testing-Course/tree/main/"  # ADR 0002 D3
LINK_RE = re.compile(r"\[([^\]]+)\]\((https://[^)\s]+)\)")
TIME_RE = re.compile(r"\*\*Время:\*\*\s*([\d.]+)\s*ч")
# Тема ошибки -> папка занятия, на которую должна вести ссылка (ADR 0002 D3); E6 — «этот раздел выше».
EXPECT_FOLDER = {"E1": ("П1.",), "E2": ("04.",), "E3": ("05.",), "E4": ("07.",), "E5": ("09.",)}


# ---------- общий парсинг ----------

def git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", check=True).stdout


def blob(rev, rel):
    return git("show", f"{rev}:{rel}")


def nb_cells(rev, rel=LEC_REL):
    return json.loads(blob(rev, rel))["cells"]


def csrc(cell):
    src = cell.get("source", "")
    return "".join(src) if isinstance(src, list) else src


def split_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def block_start(cells):
    """Индекс первой ячейки раздела «## Эксперимент-ревью» (в конце лекции)."""
    idx = [i for i, c in enumerate(cells) if c["cell_type"] == "markdown"
           and re.search(r"(?m)^## Эксперимент-ревью: найдите шесть ошибок\s*$", csrc(c))]
    assert len(idx) == 1, f"ячеек с заголовком раздела ревью: {len(idx)}"
    return idx[0]


def design_and_details(cells):
    doc = [c for c in cells if c["cell_type"] == "markdown" and "### Дизайн-документ" in csrc(c)]
    det = [c for c in cells if c["cell_type"] == "markdown" and "<details>" in csrc(c)]
    assert len(doc) == 1, f"ячеек дизайн-дока: {len(doc)}"
    assert len(det) == 1, f"ячеек с <details>: {len(det)}"
    return csrc(doc[0]), csrc(det[0])


def review_rows(details):
    """Строки таблицы разбора: список списков из 5 колонок (без шапки и разделителя)."""
    header_ok = "| № | Цитата из дизайн-дока | Что не так | Как правильно | Где в курсе |"
    lines = details.splitlines()
    assert header_ok in lines, "нет шапки таблицы разбора"
    rows = []
    for line in lines[lines.index(header_ok) + 1:]:
        if not line.startswith("|"):
            if rows:
                break
            continue
        if re.fullmatch(r"\|[\s:\-|]+\|", line.strip()):
            continue
        rows.append(split_row(line))
    return rows


def hours_tables(text):
    """Строки таблиц README курса/PLAN: [(num, {заголовок: значение})] по заголовкам с «№»."""
    rows, header = [], None
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cells = split_row(line)
        if cells and cells[0] in ("№", "I.№"):
            header = cells
            continue
        if cells and header and re.fullmatch(r"(I\.)?(\d\d|П\d)", cells[0]):
            rows.append((cells[0].replace("I.", ""), dict(zip(header, cells))))
    return rows


def b04_detector_module():
    spec = importlib.util.spec_from_file_location("test_B04_mod", ROOT / "tests" / "test_B04.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------- INV-1 (структурный): существующие ячейки 17 не изменены, блок ревью — в конце ----------

@pytest.mark.parametrize("commit", list(COMMIT_DELTA))
def test_inv_1_commit_keeps_existing_cells_byte_identical(commit):
    """INV-1 (каждый коммит «B07c:» против своего родителя): ячейки 0–61 побайтно равны родителю,
    число ячеек меняется на ожидаемую дельту (круг 1: +4; круг 2: 0), метаданные не меняются."""
    old = nb_cells(f"{commit}^")
    new = nb_cells(commit)
    assert len(old) >= CELLS_BEFORE, f"ячеек на {commit}^: {len(old)}"
    for i in range(CELLS_BEFORE):
        a = json.dumps(old[i], ensure_ascii=False, indent=1)
        b = json.dumps(new[i], ensure_ascii=False, indent=1)
        assert a == b, f"ячейка {i} изменена коммитом {commit}"
    assert len(new) == len(old) + COMMIT_DELTA[commit], (
        f"ячеек на {commit}: {len(new)}, у родителя {len(old)}, ожидалось дельта {COMMIT_DELTA[commit]}")
    top_old = {k: v for k, v in json.loads(blob(f"{commit}^", LEC_REL)).items() if k != "cells"}
    top_new = {k: v for k, v in json.loads(blob(commit, LEC_REL)).items() if k != "cells"}
    assert top_old == top_new, f"метаданные ноутбука изменены коммитом {commit}"


BREAK_ID = "b15-session-break"  # Q13: смена ожидаемого состояния (ADR 0007, ревизия Q13)


def is_session_break(c):  # Q13: смена ожидаемого состояния (ADR 0007, ревизия Q13)
    return c.get("id") == BREAK_ID or c.get("metadata", {}).get("id") == BREAK_ID


# B22: поздние правки, задокументированные задачей (спека B22, ревизия 2)
LATER_EDITS = {"cell-043": "V5", "cell-054": "V5", "cell-056": "ENV-42d", "cell-057": "ENV-42d",  # B22: поздние правки, задокументированные задачей (спека B22, ревизия 2); V5: пометка оси (спека V5)
                "cell-012": "ENV-42d", "cell-015": "ENV-42d",  # ENV-42d: единое преобразование «хеш → число» (md5_int) в bucket_steps и hash_ids
                "cell-002": "ENV-09d-17"}  # ENV-09d-fix: cell-002 изменён задачей ENV-09d-17 — добавлена только строка SEED (ADR 0036 D5), остальной исходник как у родителя B07c (защита: test_env09d_later_edit_cell_002_is_only_seed_line)
# ENV-42d: cell-056 — srm_p принимает запланированные доли (f_exp) и демо сплита 10/90; cell-057 — дописан абзац
# о запланированных долях. Эталон этих ячеек сдвинут с B22/V5 на коммит ENV-42d; сохранность правок B22 (cell-056)
# и V5 (cell-057) защищает test_env42d_later_edits_keep_b22_v5_text.


def later_cells(rev):  # B22: поздние правки, задокументированные задачей (спека B22, ревизия 2)
    """Эталоны ячеек из LATER_EDITS: версия ячейки в последнем коммите «<задача>:», достижимом из rev
    и меняющем лекцию 17. Коммит не найден (rev старше задачи) — ячейки в словаре нет."""  # B22: поздние правки, задокументированные задачей (спека B22, ревизия 2)
    out = {}  # B22: поздние правки, задокументированные задачей (спека B22, ревизия 2)
    for cell_id, task in LATER_EDITS.items():  # B22: поздние правки, задокументированные задачей (спека B22, ревизия 2)
        sha = git("log", "-1", "--format=%H", f"--grep=^{task}:", rev, "--", LEC_REL).strip()  # B22: поздние правки, задокументированные задачей (спека B22, ревизия 2)
        if not sha:  # B22: поздние правки, задокументированные задачей (спека B22, ревизия 2)
            continue  # B22: поздние правки, задокументированные задачей (спека B22, ревизия 2)
        found = [c for c in nb_cells(sha) if c.get("id") == cell_id]  # B22: поздние правки, задокументированные задачей (спека B22, ревизия 2)
        assert len(found) == 1, f"ячейка {cell_id} не найдена в коммите {task} {sha[:7]}"  # B22: поздние правки, задокументированные задачей (спека B22, ревизия 2)
        out[cell_id] = found[0]  # B22: поздние правки, задокументированные задачей (спека B22, ревизия 2)
    return out  # B22: поздние правки, задокументированные задачей (спека B22, ревизия 2)


def check_head_prefix(old, cur, rev, later=None):  # Q13: смена ожидаемого состояния (ADR 0007, ревизия Q13); B22: later (ревизия 2)
    """Тело INV-1 состояния: ячейка разреза (не больше одной, markdown) исключается из cur до сравнения."""
    later = {} if later is None else later  # B22: поздние правки, задокументированные задачей (спека B22, ревизия 2)
    breaks = [c for c in cur if is_session_break(c)]  # Q13: смена ожидаемого состояния (ADR 0007, ревизия Q13)
    assert len(breaks) <= 1, f"[{rev}] ячеек разреза: {len(breaks)}"  # Q13: смена ожидаемого состояния (ADR 0007, ревизия Q13)
    assert all(c["cell_type"] == "markdown" for c in breaks), f"[{rev}] ячейка разреза не markdown"  # Q13: смена ожидаемого состояния (ADR 0007, ревизия Q13)
    cur = [c for c in cur if not is_session_break(c)]  # Q13: смена ожидаемого состояния (ADR 0007, ревизия Q13)
    n = len(old)
    assert len(cur) >= n, f"[{rev}] ячеек {len(cur)} < {n}"
    for i in range(n):
        ref = later.get(old[i].get("id"), old[i])  # B22: поздние правки, задокументированные задачей (спека B22, ревизия 2)
        what = "родитель B07c" if ref is old[i] else "коммит " + LATER_EDITS[old[i].get("id")]  # B22: поздние правки, задокументированные задачей (спека B22, ревизия 2)
        assert cur[i]["cell_type"] == ref["cell_type"], f"[{rev}] тип ячейки {i} (сравнение: {what})"  # B22: поздние правки, задокументированные задачей (спека B22, ревизия 2)
        assert csrc(cur[i]) == csrc(ref), f"[{rev}] источник ячейки {i} изменён (сравнение: {what})"  # B22: поздние правки, задокументированные задачей (спека B22, ревизия 2)
        if ref is not old[i]:  # B22: поздние правки, задокументированные задачей (спека B22, ревизия 2)
            assert cur[i].get("id") == old[i].get("id"), f"[{rev}] id ячейки {i} (сравнение: {what})"  # B22: поздние правки, задокументированные задачей (спека B22, ревизия 2)
    s = block_start(cur)
    assert s == n, f"[{rev}] блок ревью начинается с ячейки {s}, ожидалось {n} (сразу после существующих)"
    assert cur[s]["cell_type"] == "markdown"
    assert "### Дизайн-документ" in csrc(cur[s + 1]), "ячейка n+1 — не дизайн-док"
    assert "<details>" in csrc(cur[s + 2]), "ячейка n+2 — не разбор в <details>"
    assert "### Итог ревью" in csrc(cur[s + 3]), "ячейка n+3 — не итог ревью"


def test_inv_1_head_prefix_matches_parent_and_block_order():
    """INV-1 (состояние REV): первые N ячеек совпадают с родителем по cell_type и source; сразу за
    ними — вводная (## Эксперимент-ревью), дизайн-док, разбор в <details>, итог ревью.
    Ячейка разреза b15-session-break (Q13) исключается из сравнения. Ячейки из LATER_EDITS (B22) сравниваются
    с их версией в коммите задачи, а не с родителем B07c."""
    check_head_prefix(nb_cells(PARENT), nb_cells(REV), REV, later=later_cells(REV))  # B22: поздние правки, задокументированные задачей (спека B22, ревизия 2)


def test_env09d_later_edit_cell_002_is_only_seed_line():  # ENV-09d-fix
    """ENV-09d-fix (защита белого списка): поздняя правка cell-002 — задача ENV-09d-17, ровно одна
    добавленная первая строка SEED (ADR 0036 D5); остальной исходник ячейки равен родителю B07c.
    Если коммит задачи не достижим из REV, записи нет и ячейка сверяется с родителем (INV-1)."""
    sha = git("log", "-1", "--format=%H", "--grep=^ENV-09d-17:", REV, "--", LEC_REL).strip()  # ENV-09d-fix
    if not sha:  # ENV-09d-fix: REV старше задачи — поздняя правка не применима
        assert "cell-002" not in later_cells(REV)  # ENV-09d-fix
        return  # ENV-09d-fix
    later = next(c for c in nb_cells(sha) if c.get("id") == "cell-002")  # ENV-09d-fix
    parent = next(c for c in nb_cells(PARENT) if c.get("id") == "cell-002")  # ENV-09d-fix
    seed_line = "SEED = 2026  # сид занятия (константа курса, ADR 0036 D5)"  # ENV-09d-fix
    assert csrc(later).startswith(seed_line + "\n"), "cell-002: строка SEED не первая"  # ENV-09d-fix
    assert csrc(later)[len(seed_line) + 1:] == csrc(parent), "cell-002: кроме строки SEED есть другие правки"  # ENV-09d-fix


def test_env42d_later_edits_keep_b22_v5_text():  # ENV-42d
    """ENV-42d (защита белого списка): поздние правки cell-012/015/056/057 — задача ENV-42d. В её коммите:
    cell-057 — версия родительского коммита плюс ровно один вставленный абзац о запланированных долях (правки
    V5 и B22 на месте); cell-056 сохраняет правки B22 (порог 0.001, заголовок мощности, строка losses) и меняет
    только ожидание SRM (запланированная доля теста через f_exp); cell-012/015 — таблица бакетов и hash_ids
    используют одно преобразование «хеш → число». Если коммит задачи не достижим из REV — поздняя правка не применима."""
    sha = git("log", "-1", "--format=%H", "--grep=^ENV-42d:", REV, "--", LEC_REL).strip()  # ENV-42d
    if not sha:  # ENV-42d: REV старше задачи — поздняя правка не применима
        assert not {"cell-012", "cell-015", "cell-056", "cell-057"} & set(later_cells(REV))  # ENV-42d
        return  # ENV-42d
    cur = {c.get("id"): csrc(c) for c in nb_cells(sha)}  # ENV-42d
    prev = {c.get("id"): csrc(c) for c in nb_cells(sha + "^")}  # ENV-42d: родительский коммит задачи
    blocks = cur["cell-057"].split("\n\n")  # ENV-42d
    added = [b for b in blocks if "запланированными" in b]  # ENV-42d
    assert len(added) == 1 and "10/90" in added[0], "cell-057: нет абзаца о запланированных долях сплита"  # ENV-42d
    assert "\n\n".join(b for b in blocks if b not in added) == prev["cell-057"], "cell-057: кроме вставленного абзаца есть другие правки"  # ENV-42d
    s56 = cur["cell-056"]  # ENV-42d
    for need in ("stats.chi2.isf(0.001, 1)", "'Порог p < 0.001: мощность проверки сплита'",  # ENV-42d
                 "losses = np.array([0.0005, 0.001, 0.002, 0.005, 0.01])"):  # ENV-42d
        assert need in s56, f"cell-056: нет «{need}»"  # ENV-42d
    assert "isf(0.0005" not in s56 and "p < 0.0005" not in s56, "cell-056: вернулся порог 0.0005"  # ENV-42d
    assert "def srm_p(n_test: int, n_control: int, share_test: float = 0.5)" in s56 and "f_exp=expected" in s56, \
        "cell-056: srm_p не принимает запланированные доли"  # ENV-42d
    assert "number = md5_int(key)" in cur["cell-012"] and "demo_number = md5_int('exp_7:1000123')" in cur["cell-012"], \
        "cell-012: таблица бакетов или число на схеме считаются не через md5_int"  # ENV-42d
    assert "hash_ids(sample_ids, salt) % 100" in cur["cell-015"], "cell-015: таблица не сверяется с hash_ids"  # ENV-42d


# ---------- INV-2 (структурный): подзаголовки дока и таблица разбора из 6 строк ----------

def test_inv_2_design_doc_has_six_subheadings():
    doc, _ = design_and_details(nb_cells(REV))
    missing = [h for h in SUBHEADINGS if h not in doc]
    assert not missing, f"[{REV}] в дизайн-доке нет подзаголовков: {missing}"


def test_inv_2_details_table_has_six_rows_e1_e6_in_order():
    _, det = design_and_details(nb_cells(REV))
    assert det.startswith("<details><summary>Разбор"), det[:60]
    assert "<summary>Разбор" in det and "</details>" in det
    rows = review_rows(det)
    ids = [r[0] for r in rows]
    assert ids == ["E1", "E2", "E3", "E4", "E5", "E6"], f"[{REV}] номера строк разбора: {ids}"
    assert all(len(r) == 5 for r in rows), f"[{REV}] строки не из 5 колонок: {[len(r) for r in rows]}"


# ---------- INV-3 (контентный): цитаты дословны, в доке нет служебных пометок ----------

def test_inv_3_each_quote_is_verbatim_substring_of_doc():
    doc, det = design_and_details(nb_cells(REV))
    rows = review_rows(det)
    bad = []
    for r in rows:
        quote = r[1].replace("*", "").strip().strip("«»\"").strip()
        if not quote or quote not in doc:
            bad.append((r[0], quote[:80]))
    assert not bad, f"[{REV}] цитаты, не найденные дословно в доке: {bad}"


def test_inv_3_doc_has_no_markers_or_tips():
    doc, _ = design_and_details(nb_cells(REV))
    assert "ошиб" not in doc.casefold(), "в доке есть слово «ошиб…» (ошибки должны быть не помечены)"
    assert "<details" not in doc, "в доке есть <details>"
    found = re.findall(r"\bE[1-6]\b", doc)
    assert not found, f"в доке есть метки: {found}"


def _para_after(doc, heading):
    """Абзац после подзаголовка «**heading**» до пустой строки."""
    m = re.search(re.escape(heading) + r"\n\n(.*?)(?=\n\n|\Z)", doc, re.S)
    assert m, f"[{REV}] нет абзаца после {heading}"
    return m.group(1)


def test_inv_3_no_razy_in_new_cells_and_randomization_is_user_level():
    """INV-3 (круг 2, K2-1/K2-5): в новых ячейках нет «в разы»; абзац «Рандомизация» — по user_id
    без слова «сессия»; абзац «Анализ» несёт формулировку ошибки E1 («как для независимых наблюдений»)."""
    cells = nb_cells(REV)
    new_text = "\n".join(csrc(c) for c in cells[CELLS_BEFORE:])
    assert "в разы" not in new_text, f"[{REV}] «в разы» в новых ячейках"
    doc, _ = design_and_details(cells)
    rnd = _para_after(doc, "**Рандомизация**")
    assert "user_id" in rnd, f"[{REV}] в «Рандомизация» нет user_id: {rnd!r}"
    assert "session_id" not in rnd, f"[{REV}] в «Рандомизация» session_id: {rnd!r}"
    assert "сесси" not in rnd.casefold(), f"[{REV}] в «Рандомизация» слово «сессия»: {rnd!r}"
    ana = _para_after(doc, "**Анализ**")
    assert "как для независимых наблюдений" in ana, f"[{REV}] в «Анализ» нет формулировки E1"


def test_inv_3_detector_b04_inv1_green_on_lecture_17():
    """INV-3 (детектор B04 INV-1 по лекции 17): R1/R2 в ячейках 17 — нет. Детектор — тот же, что в
    tests/test_B04.py (_violations); здесь — фильтр по занятию 17."""
    mod = b04_detector_module()
    v = mod._violations(None if REV == "HEAD" else REV)
    lec17 = [item for item in v if item[0] == "17"]
    assert not lec17, f"[{REV}] нарушения детектора B04 INV-1 в лекции 17: {lec17}"


# ---------- INV-4 (контентный): ссылки ADR 0002 D3 на существующие папки, темы = {П1,04,05,07,09,17} ----------

def test_inv_4_where_in_course_links_point_to_existing_folders_and_topics():
    _, det = design_and_details(nb_cells(REV))
    rows = {r[0]: r for r in review_rows(det)}
    topics = set()
    for eid in ("E1", "E2", "E3", "E4", "E5", "E6"):
        col = rows[eid][4]
        links = LINK_RE.findall(col)
        for text, url in links:
            assert url.startswith(LINK_PREFIX), f"{eid}: ссылка не по ADR 0002 D3: {url}"
            rel = unquote(url[len(LINK_PREFIX):])
            folder = ROOT / rel
            assert folder.is_dir(), f"{eid}: папки нет: {rel}"
        if eid in EXPECT_FOLDER:
            names = [unquote(u[len(LINK_PREFIX):]).split("/")[-1] for _, u in links]
            ok = [n for n in names if n.startswith(EXPECT_FOLDER[eid])]
            assert ok, f"{eid}: нет ссылки на {EXPECT_FOLDER[eid]} в «Где в курсе»: {col!r}"
            if eid == "E1":
                assert len(links) == 1, f"E1: ожидалась одна ссылка (П1), найдено {len(links)}"
                assert not any(n.startswith("03.") for n in names), f"E1: есть ссылка на 03: {names}"
            topics.add(ok[0][:2])
        else:
            assert "17" in col or "выше" in col, f"{eid}: «Где в курсе» без «17»/«выше»: {col!r}"
            topics.add("17")
    # Круг 2 (спека B07c «Изменения: круг 2»): E1 ведёт на П1 (вариант A), 03 из разбора убрана.
    assert topics == {"П1", "04", "05", "07", "09", "17"}, f"[{REV}] темы разбора: {sorted(topics)}"


# ---------- INV-5 (структурный): часы 17 синхронны во всех местах ----------

def test_inv_5_hours_17_passport_course_plan_and_sums():
    """Часы проверяются для REV (по умолчанию HEAD) против канона hours_canon (B29): при REV старше B29 тест
    ожидаемо падает. ENV-60: на HEAD паспорта в README 17 нет (записей **Время:** ровно 0 — детектор возврата);
    на ревизиях с паспортом запись ровно одна и равна канону."""
    EXP17 = "%g" % hours_canon.HOURS["17"]  # Q13: смена ожидаемого состояния (ADR 0007, ревизия Q13)
    lec_readme = blob(REV, LEC_README_REL)
    times = TIME_RE.findall(lec_readme)
    has_passport = any(l.startswith("> **Курс:**") for l in lec_readme.splitlines())
    assert times == ([EXP17] if has_passport else []), f"[{REV}] **Время:** в README 17: {times}"
    course = blob(REV, COURSE_README_REL)
    rows = dict(hours_tables(course))
    assert rows["17"]["Время (ч)"] == EXP17, f"[{REV}] README курса, строка 17: {rows['17']}"
    plan = blob(REV, PLAN_REL)
    plan_rows = {n: r for n, r in hours_tables(plan)}
    assert plan_rows["17"]["Время (ч)"] == EXP17, f"[{REV}] PLAN I.17: {plan_rows['17']}"
    objem = [l for l in course.splitlines() if l.startswith("**Объём:**")]
    # B29: смена ожидаемого состояния (ADR 0007, ревизия B29)
    assert objem == [hours_canon.OBJEM_LINE], f"[{REV}] «Объём»: {objem}"
    theory = [float(r["Время (ч)"]) for n, r in rows.items() if n.isdigit()]
    assert len(theory) == 17 and abs(sum(theory) - sum(hours_canon.HOURS[n] for n in hours_canon.LECTURES)) < 1e-9, sum(theory)
    all_course = [float(r["Время (ч)"]) for r in rows.values()]
    assert abs(sum(all_course) - sum(hours_canon.HOURS.values())) < 1e-9, sum(all_course)
    assert f"| Теоретический блок | {hours_canon.ITOG['Теоретический блок']} |" in plan, f"[{REV}] PLAN «Итог» теория"
    assert f"**{hours_canon.ITOG['Итого']}**" in plan, f"[{REV}] PLAN «Итог» итого"
