"""Тесты B16: лекция 09 — запас выборки (inflation factor) и отчёт после ранней остановки
(specs/B16.md, INV-1…INV-7; ADR 0020).

Объекты проверки:
- Коммиты задачи — тема начинается с «B16:». NB_COMMITS — коммиты «B16:», меняющие *.ipynb.
  BASE = родитель первого из них, REV = последний (env B16_REV переопределяет REV; B16_REV=667983e^ —
  состояние до задачи, тесты по содержимому обязаны падать).
- Ноутбук 09, README 09 и ADR читаются через git show REV / BASE, а не из рабочего дерева.
  Ноутбук парсится через json.loads, без nbformat.
- INV-6 (slow): nbclient, MPLBACKEND=Agg, заглушка ipywidgets через PYTHONPATH (interact — no-op),
  ячейки 09 до gen039 включительно и две новые code-ячейки; последовательно; сети нет.
  Числа не сравниваются с сохранёнными точно (дрейф numpy в .venv-tests): проверяются
  направления и assert'ы ячеек.
- Детекторы R1/RA/RB (test_B04), OLD (test_B01) и маркер «позже в курсе» (test_B03) скопированы сюда;
  тестовые модули не импортируют друг друга.
- Регрессия INV-7 (slow) запускает наборы test_B01, B02, B03, B04, B08, B12bank в подпроцессе.
"""
import functools
import json
import math
import os
import re
import subprocess
import sys
from datetime import datetime
from difflib import SequenceMatcher
from pathlib import Path
from urllib.parse import quote

import pytest

from exec_helpers import execute_notebook

sys.path.insert(0, str(Path(__file__).parent))
import numcheck  # noqa: E402  (Q11: сверка чисел по значению)

ROOT = Path(__file__).resolve().parents[1]
C1 = "1. Дизайн и анализ экспериментов"
L09_DIR = f"{C1}/09. Последовательное тестирование"
NB09 = f"{L09_DIR}/lecture.ipynb"
README09 = f"{L09_DIR}/README.md"
TASK = "B16:"
TEST_FILE_NAMES = ("tests/test_B01.py", "tests/test_B02.py", "tests/test_B03.py", "tests/test_B04.py",
                   "tests/test_B08.py", "tests/test_B12bank.py")

PLAN_ID = "OlgXEQP1rjhC"
CMP_ID = "qgGVBSLFD-vb"
RESERVE_MD, RESERVE_CODE, RESERVE_RES = "b16-reserve-md", "b16-reserve-code", "b16-reserve-result-md"
AFTER_MD, AFTER_CODE, AFTER_RES = "b16-after-stop-md", "b16-after-stop-code", "b16-after-stop-result-md"
CONCL = "b16-conclusion"
NEW_IDS = [RESERVE_MD, RESERVE_CODE, RESERVE_RES, AFTER_MD, AFTER_CODE, AFTER_RES, CONCL]
NEW_MD = [RESERVE_MD, RESERVE_RES, AFTER_MD, AFTER_RES, CONCL]
NEW_CODE = [RESERVE_CODE, AFTER_CODE]
GEN039 = "gen039"

D3 = "https://github.com/Alberelloo/Hypothesis-Testing-Course/tree/main/"
FOLDER_10 = f"{C1}/10. Futility-анализ"
FOLDER_P4 = f"{C1}/П4. Последовательное тестирование"
MARKER = "позже в курсе"
BONF_ROW = "| Взглядов мало, и их число зафиксировано заранее | Бонферрони |"
CONCL_BLOCK_HEAD = "## Заключение"
CONCL_ADDED = ("* Точечная оценка на момент ранней остановки завышена: в отчёт идёт повторный интервал или "
               "доверительная последовательность, а $N_{\\max}$ планируют с запасом $R$.")

# Детекторы (копии из tests/test_B04.py, tests/test_B01.py, tests/test_B03.py)
R1 = re.compile(r"(?i)значимо\s+не\s+(ухудш\w*|хуже|вырос\w*)")
RA = re.compile(r"(?i)(незначим\w*|не\s+значим\w*|значимо\s+не\s+измен\w*)")
RB = re.compile(r"(?i)(безопасн\w*|не\s+ухудшил\w*|вреда\s+нет|никакого\s+вреда|всё\s+выполнено)")
OLD = r"(?:1\.0[1-8]|2\.0[1-9]|2\.1[01]|3\.0[12])"
OLD_RE = re.compile(r"(?<![\d.,])" + OLD + r"(?![\d%])")
LINK_D3 = re.compile(r"\]\((https://github\.com/Alberelloo/Hypothesis-Testing-Course/tree/main/[^)\s]+)\)")

# INV-5: токены чисел, исключения по спеке
NUM_TOKEN = re.compile(r"\d+[.,]\d+|\d{2,}")
PCT_WHITELIST = {"07", "10", "2000", "95"}
# Q11: ячейки-источники по ячейке-тексту (единственное сужение набора: «25%» в CMP_ID — только gen039)
Q11_SOURCES = {
    CMP_ID: (GEN039,),
    RESERVE_MD: (RESERVE_CODE,), RESERVE_RES: (RESERVE_CODE, GEN039),
    AFTER_MD: (AFTER_CODE,), AFTER_RES: (AFTER_CODE,),
    PLAN_ID: (GEN039, RESERVE_CODE, AFTER_CODE), CONCL: (GEN039, RESERVE_CODE, AFTER_CODE),
}
# Q11: неподтверждённые токены {(ячейка, токен): "(н) номер/параметр, не вычисленное значение" или
# "(в) вычисленное значение без подтверждения"}
Q11_UNCONFIRMED = {
    (PLAN_ID, "09"): "(н) номер занятия в заголовке, не вычисленное значение",
}


# ---------------------------------------------------------------- git
def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", check=True).stdout


def _bytes(rev, rel):
    r = subprocess.run(["git", "show", f"{rev}:{rel}"], cwd=ROOT, capture_output=True)
    assert r.returncode == 0, f"файла {rel} нет на ревизии {rev}"
    return r.stdout


def _text(rev, rel):
    return _bytes(rev, rel).decode("utf-8")


def _files_of(commit):
    return set(f for f in _git("show", "--name-only", "--format=", commit).splitlines() if f)


def _task_commits():
    rows = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H\t%s").splitlines()]
    return [h for h, s in rows if s.startswith(TASK)]


COMMITS = _task_commits()
assert COMMITS, "нет коммитов с темой «B16:»"
NB_COMMITS = [h for h in COMMITS if any(f.endswith(".ipynb") for f in _files_of(h))]
assert NB_COMMITS, "нет коммитов «B16:», меняющих *.ipynb"
BASE = f"{COMMITS[0]}^"
REV = os.environ.get("B16_REV") or NB_COMMITS[-1]
TASK_FILES = set().union(*(_files_of(h) for h in COMMITS))


# ---------------------------------------------------------------- разбор ноутбука
@functools.lru_cache(maxsize=None)
def _nb(rev, rel):
    return json.loads(_text(rev, rel))


def _j(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _src(c):
    return _j(c.get("source", ""))


def _mid(c):
    return (c.get("metadata") or {}).get("id", "") or c.get("id", "")


def _cells(rev):
    return _nb(rev, NB09)["cells"]


def _find(cells, cid):
    hits = [c for c in cells if _mid(c) == cid]
    assert len(hits) == 1, f"ячеек с id «{cid}»: {len(hits)}, ожидалась одна"
    return hits[0]


def _md_cells(rev):
    return [c for c in _cells(rev) if c.get("cell_type") == "markdown"]


def _out_text(cell):
    """text/plain и stream-вывод ячейки (как в спеке INV-5: подстрока text/plain-вывода)."""
    parts = []
    for o in cell.get("outputs", []):
        t = o.get("output_type")
        if t == "stream":
            parts.append(_j(o.get("text", "")))
        elif t in ("execute_result", "display_data"):
            parts.append(_j(o.get("data", {}).get("text/plain", "")))
    return "\n".join(parts)


def _stream(cell):
    return "".join(_j(o.get("text", "")) for o in cell.get("outputs", []) if o.get("output_type") == "stream")


def _clean_md(text):
    """INV-5: удалить URL в скобках после ] и LaTeX $…$."""
    text = re.sub(r"\]\([^)]*\)", "]", text)
    return re.sub(r"\$\$.*?\$\$|\$[^$\n]*\$", " ", text, flags=re.S)


def _d3_links(text):
    return [(m.group(1), m.end()) for m in LINK_D3.finditer(text)]


# ---------------------------------------------------------------- INV-1
def test_inv_1_no_bonferroni_row_in_choice_table():
    """INV-1: ни одна строка markdown 09, начинающаяся с «|», не содержит «Бонферрони»; строки
    «| Взглядов мало, … | Бонферрони |» и подстроки «(рекомендации Spotify)» нет."""
    md = "\n".join(_src(c) for c in _md_cells(REV))
    rows = [ln for ln in md.splitlines() if ln.lstrip().startswith("|") and "Бонферрони" in ln]
    assert not rows, f"строки таблицы с «Бонферрони»: {rows}"
    assert BONF_ROW not in md, "строка «Взглядов мало … Бонферрони» всё ещё в markdown 09"
    assert "(рекомендации Spotify)" not in md, "остался заголовок «(рекомендации Spotify)»"


def test_inv_1_every_bonferroni_sentence_mentions_power():
    """INV-1: каждое предложение markdown 09 (разбиение по «.» и «\\n») с «Бонферрони» содержит «мощн»."""
    bad = []
    for c in _md_cells(REV):
        for sent in re.split(r"[.\n]", _src(c)):
            if "Бонферрони" in sent and "мощн" not in sent:
                bad.append(sent.strip()[:120])
    assert not bad, f"предложения с «Бонферрони» без «мощн»: {bad}"


def test_inv_1_detector_finds_row_on_base():
    """INV-1 (контроль детектора): на родительском коммите (BASE) строка таблицы находится через git show."""
    md = "\n".join(_src(c) for c in _md_cells(BASE))
    found = [ln for ln in md.splitlines() if ln.lstrip().startswith("|") and "Бонферрони" in ln]
    assert found == [BONF_ROW], f"на BASE ожидалась одна строка таблицы с Бонферрони, найдено: {found}"


# ---------------------------------------------------------------- INV-2
def test_inv_2_tail_order_and_types():
    """INV-2 (структурный): id идут подряд в порядке спеки и являются последними в ноутбуке;
    типы ячеек соответствуют спеке (markdown/code)."""
    cells = _cells(REV)
    ids = [_mid(c) for c in cells]
    assert ids[-8:] == [CMP_ID, *NEW_IDS], f"хвост ноутбука: {ids[-8:]}"
    assert sum(i.startswith("b16-") for i in ids) == 7, "число ячеек b16-*: ожидалось 7"
    want = {RESERVE_MD: "markdown", RESERVE_CODE: "code", RESERVE_RES: "markdown", AFTER_MD: "markdown",
            AFTER_CODE: "code", AFTER_RES: "markdown", CONCL: "markdown"}
    got = {i: _find(cells, i).get("cell_type") for i in want}
    assert got == want, f"типы ячеек: {got}"


def test_inv_2_single_headers_in_their_cells():
    """INV-2: «### Что отчитывать после остановки» ровно одна (в b16-after-stop-md);
    «## Заключение» ровно одна (в b16-conclusion)."""
    cells = _cells(REV)
    hits3 = [_mid(c) for c in cells if re.search(r"(?m)^### Что отчитывать после остановки\s*$", _src(c))]
    assert hits3 == [AFTER_MD], f"«### Что отчитывать…» в ячейках: {hits3}"
    hits2 = [_mid(c) for c in cells if re.search(r"(?m)^## Заключение\s*$", _src(c))]
    assert hits2 == [CONCL], f"«## Заключение» в ячейках: {hits2}"


def test_inv_2_after_stop_result_contents_and_links():
    """INV-2: в b16-after-stop-result-md (без учёта регистра) — повторный интервал, доверительная
    последовательность, «одновременн», «не обещает покрытие», «медианно-несмещ», «Jennison»;
    D3-ссылка на папку П4 с маркером в 40 символах после «)»."""
    t = _src(_find(_cells(REV), AFTER_RES))
    needles = {
        "повторн\\w* доверительн\\w* интервал": r"(?i)повторн\w* доверительн\w* интервал",
        "доверительн\\w* последовательност": r"(?i)доверительн\w* последовательност",
        "одновременн": r"(?i)одновременн",
        "не обещает покрытие": r"(?i)не обещает покрытие",
        "медианно-несмещ": r"(?i)медианно-несмещ",
        "Jennison": r"(?i)Jennison",
    }
    missing = [k for k, rx in needles.items() if not re.search(rx, t)]
    assert not missing, f"нет формулировок: {missing}"
    links = [(u, e) for u, e in _d3_links(t) if u == D3 + quote(FOLDER_P4)]
    assert links, "нет D3-ссылки на папку П4 в b16-after-stop-result-md"
    assert all(MARKER in t[e:e + 40] for _, e in links), "у ссылки на П4 нет маркера «позже в курсе» после «)»"


def test_inv_2_after_stop_md_contents():
    """INV-2: в b16-after-stop-md есть «завыш» и «07» (ссылка назад на лекцию 07)."""
    t = _src(_find(_cells(REV), AFTER_MD))
    assert "завыш" in t, "нет «завыш» в b16-after-stop-md"
    assert "07" in t, "нет «07» (лекция 07) в b16-after-stop-md"


def test_inv_2_conclusion_verbatim_plus_one_bullet():
    """INV-2: b16-conclusion = прежнее «## Заключение» из BASE побайтно + одна добавленная строка."""
    base_cmp = _src(_find(_cells(BASE), CMP_ID))
    assert CONCL_BLOCK_HEAD in base_cmp, "на BASE нет блока «## Заключение» в qgGVBSLFD-vb"
    old_block = base_cmp[base_cmp.index(CONCL_BLOCK_HEAD):].rstrip()
    new = _src(_find(_cells(REV), CONCL)).rstrip()
    assert new == old_block + "\n" + CONCL_ADDED, "b16-conclusion отличается от BASE-блока + добавленный пункт"
    for bullet in [ln for ln in old_block.splitlines() if ln.startswith("* ")]:
        assert bullet in new, f"пункт прежнего Заключения не найден дословно: {bullet[:60]}"
    assert "## Заключение" not in _src(_find(_cells(REV), CMP_ID)), "блок Заключение остался в qgGVBSLFD-vb"


def test_inv_2_forward_links_form_and_no_bare_p4_or_10():
    """INV-2 (форма ссылок вперёд, ADR 0002 D3): каждое упоминание П4 и занятия 10 в новом тексте —
    ссылка D3 с маркером «(позже в курсе)» сразу после «)»; голых «П4» и «занятии 10» нет."""
    valid = re.compile(r"\[(?:П4|занятии 10)\]\(" + re.escape(D3) + r"[^)\s]+\) \(позже в курсе\)")
    bare = []
    for cid in NEW_MD:
        t = _src(_find(_cells(REV), cid))
        rest = valid.sub("", t)
        if "П4" in rest or re.search(r"(?i)занятии 10|занятие 10|занятию 10", rest):
            bare.append(cid)
    assert not bare, f"голые упоминания П4/10 или ссылки без формы D3+маркер в: {bare}"
    assert valid.search(_src(_find(_cells(REV), AFTER_RES))), "нет ссылки П4 в формате D3+маркер"
    assert valid.search(_src(_find(_cells(REV), RESERVE_RES))), "нет ссылки на 10/П4 в формате D3+маркер"


# ---------------------------------------------------------------- INV-3
def test_inv_3_inflation_factor_defined_with_formula():
    """INV-3: в b16-reserve-md — «inflation factor» и определение R = N_max / n_fixed."""
    t = _src(_find(_cells(REV), RESERVE_MD))
    assert "inflation factor" in t, "нет «inflation factor» в b16-reserve-md"
    assert re.search(r"R\s*=\s*N_\{?\\max\}?\s*/\s*n_", t), "нет определения R = N_{max} / n_fixed"
    assert "про выборку" in t, "нет фразы-разведения «про выборку» в b16-reserve-md"


def test_inv_3_inflation_only_in_allowed_cells():
    """INV-3: подстроки inflation/инфляц (без учёта регистра) в markdown 09 — только в
    b16-reserve-md, b16-reserve-result-md, OlgXEQP1rjhC."""
    allowed = {RESERVE_MD, RESERVE_RES, PLAN_ID}
    bad = [_mid(c) for c in _md_cells(REV) if re.search(r"(?i)inflation|инфляц", _src(c)) and _mid(c) not in allowed]
    assert not bad, f"inflation/инфляц вне разрешённых ячеек: {bad}"


def test_inv_3_no_sentence_mixes_inflation_with_estimate_effect():
    """INV-3: ни в одном предложении (разбиение по «.» и «\\n») inflation|инфляц не стоит вместе с оценк\\w* эффект."""
    bad = []
    for c in _md_cells(REV):
        for sent in re.split(r"[.\n]", _src(c)):
            if re.search(r"(?i)inflation|инфляц", sent) and re.search(r"(?i)оценк\w* эффект", sent):
                bad.append((_mid(c), sent.strip()[:100]))
    assert not bad, f"предложения, смешивающие инфляцию и оценку эффекта: {bad}"


def test_inv_3_reserve_result_links_to_10_with_marker():
    """INV-3: в b16-reserve-result-md D3-ссылка на папку занятия 10 с маркером «позже в курсе»."""
    t = _src(_find(_cells(REV), RESERVE_RES))
    links = [(u, e) for u, e in _d3_links(t) if u == D3 + quote(FOLDER_10)]
    assert links, "нет D3-ссылки на папку 10 в b16-reserve-result-md"
    assert all(MARKER in t[e:e + 40] for _, e in links), "у ссылки на 10 нет маркера после «)»"


# ---------------------------------------------------------------- INV-4
def test_inv_4_gst_plus_condition_in_one_bullet():
    """INV-4: qgGVBSLFD-vb содержит «моменты взглядов не зависят от наблюдаемого эффекта» и
    «больше не гарантирована» в одном пункте «Group Sequential Testing → Плюсы»."""
    t = _src(_find(_cells(REV), CMP_ID))
    start = t.index("**Group Sequential Testing**")
    end = t.index("* Минусы", start)
    plus = t[start:end]
    phrases = ["моменты взглядов не зависят от наблюдаемого эффекта", "больше не гарантирована"]
    for p in phrases:
        assert p in plus, f"нет фразы «{p}» в разделе GST → Плюсы"
    lines = plus.splitlines()
    assert any(all(p in ln for p in phrases) for ln in lines), "обе фразы не в одном пункте списка"


# ---------------------------------------------------------------- INV-5
def _inv5_raw(cells):
    """Список (id ячейки, токен, строка нарушения) без учёта Q11_UNCONFIRMED."""
    bad = []
    for cid in [PLAN_ID, CMP_ID, *NEW_MD]:
        src = [_find(cells, s) for s in Q11_SOURCES[cid]]
        cleaned = _clean_md(_src(_find(cells, cid)))
        for m in NUM_TOKEN.finditer(cleaned):
            tok = m.group(0).replace(",", ".")
            if tok in PCT_WHITELIST:
                continue
            deriv = ("id",)
            if cleaned[m.end():m.end() + 1] == "%":
                deriv = ("id", "pct", "complement100") if cid == CMP_ID else ("id", "pct")
            if numcheck.confirm(tok, src, deriv):
                continue
            ctx = cleaned[max(0, m.start() - 40):m.end() + 20].replace("\n", " ")
            bad.append((cid, tok, f"{cid}: «{tok}» — «…{ctx}…»"))
    return bad


def _inv5_violations(cells):
    """INV-5 (Q11): строки-нарушения — токены чисел в PLAN_ID, CMP_ID и NEW_MD (после удаления URL и $…$),
    не подтверждённые по значению выводами ячеек из `Q11_SOURCES` (tests/numcheck.py), не из PCT_WHITELIST
    и не записанные в Q11_UNCONFIRMED. Производные: у токена с «%» ("id", "pct"), без «%» ("id",);
    у CMP_ID токены с «%» ещё "complement100" («экономит 25%» при выводе «75.487%»)."""
    return [msg for cid, tok, msg in _inv5_raw(cells) if (cid, tok) not in Q11_UNCONFIRMED]


def test_inv_5_numbers_confirmed_by_09_outputs():
    """INV-5 (Q11): каждый токен чисел в OlgXEQP1rjhC, qgGVBSLFD-vb и b16-* (после удаления URL и $…$)
    подтверждён по значению (допуск по последнему знаку) выводом ячеек из карты Q11_SOURCES либо в
    whitelist {07, 10, 2000, 95}; записи Q11_UNCONFIRMED точны (устаревшая запись роняет тест)."""
    cells = _cells(REV)
    bad = _inv5_violations(cells)
    assert not bad, "числа без подтверждения выводом 09:\n" + "\n".join(bad)
    actual = {(cid, tok) for cid, tok, _ in _inv5_raw(cells)}
    assert actual == set(Q11_UNCONFIRMED), f"Q11_UNCONFIRMED неточен: {sorted(actual ^ set(Q11_UNCONFIRMED))}"


def test_inv_5_no_old_numbering_in_new_or_changed_text():
    """INV-5 (детектор test_B01 INV-1b): ни токен markdown, ни вывод b16-* не совпадает с OLD."""
    cells = _cells(REV)
    hits = []
    for cid in [PLAN_ID, CMP_ID, *NEW_MD]:
        for m in OLD_RE.finditer(_clean_md(_src(_find(cells, cid)))):
            hits.append((cid, m.group(0)))
    for cid in NEW_CODE:
        for m in OLD_RE.finditer(_out_text(_find(cells, cid))):
            hits.append((cid, m.group(0)))
    assert not hits, f"совпадения с OLD-нумерацией: {hits}"


def test_inv_5_quiet_detectors_r1_ra_rb_on_new_text():
    """INV-5 (детекторы test_B04 R1/RA/RB): в новом и изменённом markdown 09 нет совпадений."""
    cells = _cells(REV)
    hits = []
    for cid in [PLAN_ID, CMP_ID, *NEW_MD]:
        t = _src(_find(cells, cid))
        for name, rx in (("R1", R1), ("RA", RA), ("RB", RB)):
            for m in rx.finditer(t):
                hits.append((cid, name, m.group(0)))
    assert not hits, f"детекторы R1/RA/RB сработали: {hits}"


# ---------------------------------------------------------------- INV-6 (статика и slow)
def test_inv_6_new_code_cells_have_saved_outputs():
    """INV-6 (статический вариант): у новых code-ячеек outputs не пусты, stream-вывод есть."""
    cells = _cells(REV)
    for cid in NEW_CODE:
        c = _find(cells, cid)
        assert c.get("outputs"), f"у {cid} пустые outputs"
        assert _stream(c).strip(), f"у {cid} нет stream-вывода"
        assert not any(o.get("output_type") == "error" for o in c["outputs"]), f"error-вывод в {cid}"


STUB_IPYWIDGETS = (
    "def interact(f, *args, **kwargs):\n    return None\n\n\n"
    "def Dropdown(*args, **kwargs):\n    return None\n\n\n"
    "def IntSlider(*args, **kwargs):\n    return None\n"
)


def _selected_code_cells():
    """Code-ячейки 09 до gen039 включительно, затем две новые code-ячейки (порядок ноутбука)."""
    cells = _cells(REV)
    last = [i for i, c in enumerate(cells) if _mid(c) == GEN039]
    assert len(last) == 1, "gen039 не найдена однозначно"
    sel = []
    for i, c in enumerate(cells):
        if c.get("cell_type") != "code":
            continue
        if i <= last[0] or _mid(c) in NEW_CODE:
            sel.append(c)
    return sel


@pytest.fixture(scope="module")
def executed09(tmp_path_factory):
    """Исполнение выбранных ячеек 09 через nbclient: MPLBACKEND=Agg, заглушка ipywidgets, record_timing."""
    import nbformat

    stub_dir = tmp_path_factory.mktemp("ipywidgets_stub")
    (stub_dir / "ipywidgets").mkdir()
    (stub_dir / "ipywidgets" / "__init__.py").write_text(STUB_IPYWIDGETS, encoding="utf-8")
    raw = {
        "cells": [{"cell_type": "code", "metadata": {"id": _mid(c)}, "source": _src(c), "outputs": [],
                   "execution_count": None} for c in _selected_code_cells()],
        "metadata": _nb(REV, NB09)["metadata"],
        "nbformat": 4,
        "nbformat_minor": 4,
    }
    nb = nbformat.from_dict(raw)
    return execute_notebook(nb, cwd=ROOT / L09_DIR, backend="Agg", cell_timeout=900, allow_errors=True,
                            record_timing=True,
                            extra_env={"PYTHONPATH": str(stub_dir) + os.pathsep + os.environ.get("PYTHONPATH", "")})


def _seconds(cell):
    ex = cell.get("metadata", {}).get("execution", {})
    t0, t1 = ex.get("iopub.execute_input"), ex.get("iopub.status.idle")
    assert t0 and t1, f"нет таймингов record_timing в ячейке {_mid(cell)}"
    f = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))
    return (f(t1) - f(t0)).total_seconds()


def _exec_cell(nb, cid):
    hits = [c for c in nb["cells"] if _mid(c) == cid]
    assert len(hits) == 1, f"в исполненном ноутбуке ячеек «{cid}»: {len(hits)}"
    return hits[0]


@pytest.mark.slow
def test_inv_6_slow_executes_without_errors(executed09):
    """INV-6 (slow): выбранные ячейки 09 (до gen039 и две новые) исполняются без error-выводов."""
    errs = [_mid(c) for c in executed09["cells"]
            if any(o.get("output_type") == "error" for o in c.get("outputs", []))]
    assert not errs, f"ячейки с error: {errs}"


@pytest.mark.slow
def test_inv_6_slow_new_cells_within_60s(executed09):
    """INV-6 (slow): каждая новая code-ячейка ≤ 60 с (цель ≤ 30 с — замер печатается)."""
    for cid in NEW_CODE:
        sec = _seconds(_exec_cell(executed09, cid))
        print(f"\n[timing] {cid}: {sec:.1f} с")
        assert sec <= 60, f"{cid}: {sec:.1f} с > 60 с"


_RES_LINE = re.compile(r"^(O'Brien-Fleming|Pocock): R = (\d\.\d{3}); мощность при N_max = n_fixed (\d\.\d{3}), "
                       r"при N_max = R·n_fixed (\d\.\d{3}); N_max = (\d+) на группу$", re.M)


@pytest.mark.slow
def test_inv_6_slow_reserve_qualitative_and_asserts(executed09):
    """INV-6 (slow): b16-reserve-code — assert'ы прошли; качественно: R > 1, мощность без запаса ниже
    плана 0.8, с запасом близка к 0.8, у Pocock R больше, чем у OBF; N_max ≈ R·n_fixed."""
    out = _stream(_exec_cell(executed09, RESERVE_CODE))
    print("\n[fresh b16-reserve-code]\n" + out)
    m = re.search(r"n_fixed = (\d+) на группу", out)
    assert m, "нет строки с n_fixed"
    n_fixed = int(m.group(1))
    rows = {g[0]: g for g in _RES_LINE.findall(out)}
    assert set(rows) == {"O'Brien-Fleming", "Pocock"}, f"строки OBF/Pocock не найдены: {list(rows)}"
    tol = 3 * math.sqrt(0.8 * 0.2 / 200_000)
    r = {k: float(v[1]) for k, v in rows.items()}
    for name, v in rows.items():
        p_before, p_after, n_max = float(v[2]), float(v[3]), int(v[4])
        assert 1 < r[name] < 2, f"{name}: R = {r[name]} вне (1, 2)"
        assert p_before < 0.8, f"{name}: мощность без запаса {p_before} не ниже 0.8"
        assert abs(p_after - 0.8) <= tol, f"{name}: мощность с запасом {p_after} далеко от 0.8 (tol {tol:.4f})"
        assert abs(n_max - r[name] * n_fixed) <= 2, f"{name}: N_max={n_max} не ≈ R·n_fixed"
    assert r["Pocock"] > r["O'Brien-Fleming"], "у Pocock R не больше, чем у OBF"


def _table_rows(out):
    labels = ["Все тесты", "Значимые", "Остановка на взглядах 1–5"]
    lines = out.splitlines()
    rows = {}
    for lab in labels:
        hit = [ln for ln in lines if ln.startswith(lab)]
        assert len(hit) == 1, f"строка «{lab}» в выводе: {len(hit)}"
        nums = [float(x) for x in re.findall(r"\d+\.\d{3}", hit[0][len(lab):])]
        assert len(nums) == 4, f"в строке «{lab}» не 4 числа: {nums}"
        rows[lab] = nums
    return rows


@pytest.mark.slow
def test_inv_6_slow_after_stop_qualitative_and_asserts(executed09):
    """INV-6 (slow): b16-after-stop-code — assert'ы прошли; направления: отношение оценки/истины у
    «Остановка на взглядах 1–5» > «Значимые» > «Все тесты»; повторный интервал у «Все тесты» ≥ 0.95 − 3·SE;
    обычный интервал у ранних остановок < 0.95. Точные числа не сравниваются с сохранёнными."""
    cell = _exec_cell(executed09, AFTER_CODE)
    out = _stream(cell)
    print("\n[fresh b16-after-stop-code]\n" + out)
    rows = _table_rows(out)
    all_, sig, stop = rows["Все тесты"], rows["Значимые"], rows["Остановка на взглядах 1–5"]
    share_all, share_sig, share_stop = all_[0], sig[0], stop[0]
    ratio_all, ratio_sig, ratio_stop = all_[1], sig[1], stop[1]
    cov_usual_stop, cov_rep_all = stop[2], all_[3]
    assert share_all == 1.0, f"доля всех тестов {share_all} != 1"
    assert 0 < share_stop < share_sig < 1, f"доли: stop {share_stop}, sig {share_sig}"
    assert ratio_stop > ratio_sig > ratio_all, f"направления отношения: {ratio_stop} > {ratio_sig} > {ratio_all}"
    assert cov_rep_all >= 0.95 - 3 * math.sqrt(0.95 * 0.05 / 300_000), f"повторный интервал у всех: {cov_rep_all}"
    assert cov_usual_stop < 0.95, f"обычный интервал у ранних остановок {cov_usual_stop} не ниже 0.95"
    assert "Что показывает прогон" in out and "Чего не доказывает" in out, "нет строки-вывода «Что показывает…»"
    saved = _stream(_find(_cells(REV), AFTER_CODE))
    print(f"\n[info] совпадение свежего вывода с сохранённым после strip(): {out.strip() == saved.strip()} "
          f"(информационно: по указанию к задаче точные числа не сравниваются)")


# ---------------------------------------------------------------- INV-7
ALLOWED_PATTERNS = [
    re.compile(r"^1\. Дизайн и анализ экспериментов/09\. Последовательное тестирование/(lecture\.ipynb|README\.md)$"),
    re.compile(r"^docs/decisions/0020-.*\.md$"),
    re.compile(r"^(docs/PROGRESS\.md|IMPROVEMENT-BACKLOG\.md|specs/B16\.md|tests/test_B16\.py|tests/README\.md)$"),
    re.compile(r"^reports/[^/]*B16[^/]*$"),
]


def test_inv_7_non_target_cells_identical_to_base():
    """INV-7: ячейки 09 с id не из {OlgXEQP1rjhC, qgGVBSLFD-vb} и не b16-* совпадают с BASE по
    source, outputs, execution_count; число ячеек выросло ровно на 7."""
    base, rev = _cells(BASE), _cells(REV)
    assert len(rev) - len(base) == 7, f"рост числа ячеек: {len(rev) - len(base)} (ожидалось 7)"
    base_ids = [_mid(c) for c in base]
    rev_old = [c for c in rev if not _mid(c).startswith("b16-")]
    assert [_mid(c) for c in rev_old] == base_ids, "порядок ячеек без b16-* отличается от BASE"
    diffs = []
    for cb, cr in zip(base, rev_old):
        cid = _mid(cb)
        if cid in {PLAN_ID, CMP_ID}:
            continue
        for k in ("source", "outputs", "execution_count"):
            if json.dumps(cb.get(k), ensure_ascii=False, sort_keys=True) != json.dumps(cr.get(k), ensure_ascii=False,
                                                                                    sort_keys=True):
                diffs.append((cid, k))
    assert not diffs, f"отличия от BASE у прочих ячеек: {diffs}"


def test_inv_7_changed_files_within_scope():
    """INV-7: файлы коммитов «B16:» входят в разрешённый набор (спека, INV-7)."""
    bad = sorted(f for f in TASK_FILES if not any(p.match(f) for p in ALLOWED_PATTERNS))
    assert not bad, f"файлы вне разрешённого набора: {bad}"


def test_inv_7_readme_09_one_line_in_extra_materials_and_hours_unchanged():
    """INV-7: README 09 изменён только в «Дополнительные материалы» (+1 строка); строка паспорта
    «Время: 1.5 ч» не изменена."""
    old = _text(BASE, README09).splitlines()
    new = _text(REV, README09).splitlines()
    ops = [op for op in SequenceMatcher(None, old, new, autojunk=False).get_opcodes() if op[0] != "equal"]
    assert len(ops) == 1, f"отличающихся блоков: {len(ops)}"
    tag, i1, i2, j1, j2 = ops[0]
    assert tag == "insert" and (i2 - i1) == 0 and (j2 - j1) == 1, f"ожидалась вставка одной строки: {ops[0]}"
    heads = [i for i, ln in enumerate(new[:j1]) if ln.startswith("#")]
    assert heads and new[heads[-1]].startswith("### Дополнительные материалы"), \
        f"вставка не в разделе «Дополнительные материалы»: {new[heads[-1]] if heads else None}"
    assert re.match(r"^8\. Jennison C\., Turnbull B\. W\.", new[j1]), f"строка: {new[j1]}"
    passport = [ln for ln in old if "**Время:**" in ln]
    assert passport and passport[0] in new, "паспорт «Время» изменён"
    assert "**Время:** 1.5 ч" in passport[0], "в паспорте не 1.5 ч"


def test_inv_7_site_build_exit_zero(built_site):
    """INV-7: python site/build_site.py — код 0."""
    r = built_site.proc
    assert r.returncode == 0, f"build_site.py код {r.returncode}:\n{r.stderr[-2000:]}"


@pytest.mark.slow
def test_inv_7_slow_regression_suites_exit_zero():
    """INV-7 (slow): pytest test_B01, B02, B03, B04, B08, B12bank (not slow) — код 0."""
    r = subprocess.run([sys.executable, "-m", "pytest", *TEST_FILE_NAMES, "-q", "-m", "not slow"], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8", timeout=1500)
    assert r.returncode == 0, f"код {r.returncode}:\n{r.stdout[-3000:]}"
