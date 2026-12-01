"""Тесты B10b: лекция 08 — прикладной протокол в основном теле, приложение, часы 3.75 → 2.5.

Инварианты INV-1…INV-6 из specs/B10b.md (раздел «Инварианты для тестов»).
- «Что изменила задача» — по коммитам с темой «B10b:» относительно их родителей (tests/README.md, решение
  формана по B04). BASE = родитель первого коммита «B10b:» (ожидаемо 51036bc).
- Состояние корпуса — на коммите задачи TIP (по умолчанию 688c884; переопределяется B10B_TIP).
- Ноутбуки и файлы читаются через `git show <rev>:<path>`, парсинг через json (без nbformat в тестах
  состояния). nbformat/nbclient используются только в slow-тесте INV-4 (дочерний процесс .venv-tests).
"""
import json
import math
import os
import re
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TIP = os.environ.get("B10B_TIP", "688c884")
VENV_PY = ROOT / ".venv-tests" / "bin" / "python"
COURSE_DIR = "1. Дизайн и анализ экспериментов"
LEC08_DIR = f"{COURSE_DIR}/08. Графическое Тестирование"
NB_REL = f"{LEC08_DIR}/lecture.ipynb"
README08_REL = f"{LEC08_DIR}/README.md"
LEC02_DIR = f"{COURSE_DIR}/02. Введение в тестирование гипотез и дизайн AB"
NB02_REL = f"{LEC02_DIR}/lecture.ipynb"
COURSE_README_REL = f"{COURSE_DIR}/README.md"
PLAN_REL = "PLAN.md"
ADR_REL = "docs/decisions/0009-hours-recompute-b10.md"
APP_ID = "b10b-app0"
APP_HEAD = "## Приложение"

# Инвентарь BASE (спека, таблица «Инвентарь BASE»): границы блоков как индексы BASE.
BODY1 = range(0, 10)        # Основное тело-1 (0–9), code 1SJ03tGlgZvo
EX2 = 10                    # Пример 2 (дозы → онбординг), переписан
EX3 = 11                    # Пример 3 «K из N» — переезжает в приложение
BODY2 = range(12, 70)       # Основное тело-2 (12–69)
BLK_A = range(70, 87)       # A: k-FWER/FDP (70–86)
BLK_B = range(87, 95)       # B: методол. расширения (87–94)
BLK_C = range(95, 118)      # C: клинические кейсы (95–117)
BODY3 = range(118, 126)     # Основное тело-3 (118–125)
KNOWN = 126                 # Известные проблемы
ZAKL = 127                  # Заключение
BODY_LEN = 78               # порог основного тела: ровно 78 ячеек

# Правки из таблицы «Правки» спеки: ключ → id ячейки BASE (якорь).
C_IDS = {
    "C-PLAN": "I-eB2nBw2Xok", "C-REM": "ZifOVkygTLHg", "C-CLS": "b6vwXFIHwGoc", "C-EX2": "j7sDr3Jz-A8-",
    "C-MOT": "LVN8rbUz-P-P", "C-M6": "FwkcTbTMB6O4", "C-GATE": "iHJArZW1Chi1", "C-SUM": "X0N0z90kQrbG",
    "C-WHEN": "A5GsGsLbQVdz", "C-END": "iljR--8lQWFd", "C-HA": "F5ldzXtc2Xov", "C-HB": "Ani7xOFMyaTs",
    "C-HC": "yB7LYHH92Xow", "C-KN": "1j5UxWLMvj35", "C-PRB": "qjh_ks_MR8hq",
}
C_SET = set(C_IDS.values())
GEN118 = "gen118"
GEN119 = "gen119"

# INV-2: стоп-лист тела (спека, INV-2; U+2011 — неразрывный дефис в «k‑FWER»).
STOP_RE = re.compile(
    r"Pre-RELAX|ATMOSPHERE|фармакодинам|k[-‑]FWER|\bFDP\b|клиническ|препарат|плацебо|пациент"
    r"|регулятор|\bдоз|endpoint|конечн\w*\s+точк|лекарств",
    re.IGNORECASE,
)
ALLOWED_H2_APP = ("## Приложение", "## Приложение А.", "## Приложение Б.", "## Приложение В.")

DETAILS_RE = re.compile(r"<details>.*?</details>", re.S)
IMG_RE = re.compile(r"data:image/[^)]*?;base64,[^)]*\)")
TIME_RE = re.compile(r"\*\*Время:\*\*\s*([\d.]+)\s*ч")


# ---------- общий доступ к git и ноутбуку ----------

def git(*args):
    r = subprocess.run(
        ["git", "-c", "core.quotepath=off", *args],
        cwd=str(ROOT), capture_output=True, encoding="utf-8", check=True,
    )
    return r.stdout


def git_show(rev, relpath):
    return git("show", f"{rev}:{relpath}")


def src(cell):
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def first_line(cell):
    return src(cell).split("\n")[0]


def nb_cells(rev):
    return json.loads(git_show(rev, NB_REL))["cells"]


def b10b_commits():
    """Коммиты с темой «B10b:» достижимые из TIP, от старого к новому: [(sha, subject)]."""
    out = []
    for line in git("log", "--reverse", "--format=%H%x09%s", TIP).splitlines():
        sha, subject = line.split("\t", 1)
        if subject.startswith("B10b:"):
            out.append((sha, subject))
    return out


def base_rev():
    commits = b10b_commits()
    assert commits, "нет коммитов с темой «B10b:»"
    return git("rev-parse", f"{commits[0][0]}^").strip()


BASE = base_rev()
BASE_CELLS = nb_cells(BASE)
HEAD_CELLS = nb_cells(TIP)
BASE_BY_ID = {c["id"]: c for c in BASE_CELLS}
HEAD_BY_ID = {c["id"]: c for c in HEAD_CELLS}


def app_index(cells):
    idx = [i for i, c in enumerate(cells) if first_line(c) == APP_HEAD]
    assert len(idx) == 1, f"ячеек с первой строкой «{APP_HEAD}»: {idx}"
    return idx[0]


def base_id(i):
    return BASE_CELLS[i]["id"]


def expected_head_ids():
    """Порядок HEAD по спеке («Порядок ячеек HEAD»), построенный из списка id BASE по индексам блоков."""
    b = [base_id(i) for i in range(len(BASE_CELLS))]
    body = (b[0:10] + [b[EX2]] + b[12:70] + b[118:126] + [b[ZAKL]])
    app = ([APP_ID] + b[70:87] + [b[KNOWN]] + [b[87], b[88]] + [b[EX3]] + b[89:95] + b[95:118])
    return body + app


def strip_details(text):
    return DETAILS_RE.sub("", text)


def volume(cells, exclude_app):
    """V по ADR 0009 с уточнением (3): сумма длин source без <details>…</details>, без data:image/…;base64,…),
    при exclude_app — без ячеек от «## Приложение» до конца."""
    cut = app_index(cells) if exclude_app and any(first_line(c) == APP_HEAD for c in cells) else len(cells)
    total = 0
    for c in cells[:cut]:
        total += len(IMG_RE.sub("", strip_details(src(c))))
    return total


def round_quarter_half_up(x):
    """round_{0.25}(x), половина вверх, точная арифметика."""
    k = math.floor(4 * x + Fraction(1, 2))
    return Fraction(k, 4)


# ---------- INV-1: перестановка ячеек, побайтная неизменность code и прочих ячеек ----------

def test_inv_1_head_has_one_app_cell_at_78_and_129_cells():
    """INV-1: ровно одна ячейка с первой строкой «## Приложение», её id — b10b-app0, APP == 78, всего 129."""
    assert len(BASE_CELLS) == 128, len(BASE_CELLS)
    assert len(HEAD_CELLS) == 129, len(HEAD_CELLS)
    assert app_index(HEAD_CELLS) == BODY_LEN == 78
    assert HEAD_CELLS[78]["id"] == APP_ID
    assert src(HEAD_CELLS[78]).split("\n")[0] == APP_HEAD
    assert HEAD_CELLS[78]["cell_type"] == "markdown"


def test_inv_1_base_has_no_app_cell_and_anchor_ids_match_inventory():
    """INV-1 (предусловие): в BASE приложения нет; границы блоков инвентаря совпадают с id BASE из спеки."""
    assert not any(first_line(c) == APP_HEAD for c in BASE_CELLS)
    anchors = {
        0: "I-eB2nBw2Xok", 9: "UlNq0PWP94QW", 10: "j7sDr3Jz-A8-", 11: "1j5UxWLMvj35",
        12: "LVN8rbUz-P-P", 69: "gen069", 70: "F5ldzXtc2Xov", 86: "ToYP6olvyYAX",
        87: "Ani7xOFMyaTs", 88: "OhbNieTANDhi", 94: "2O0YijCvyl3a", 95: "yB7LYHH92Xow",
        117: "24eLvp_KIFE5", 118: "gen118", 125: "HipaWKKV2Xox", 126: "qjh_ks_MR8hq", 127: "iljR--8lQWFd",
    }
    for i, want in anchors.items():
        assert base_id(i) == want, f"BASE[{i}] = {base_id(i)}, спека: {want}"
    assert len({c["id"] for c in BASE_CELLS}) == 128


def test_inv_1_head_id_order_equals_rule_from_base():
    """INV-1: список id HEAD равен списку, построенному из списка id BASE по правилу «Порядок ячеек HEAD»."""
    got = [c["id"] for c in HEAD_CELLS]
    assert len(set(got)) == 129, "id HEAD не уникальны"
    exp = expected_head_ids()
    assert len(exp) == 129, len(exp)
    assert got == exp, next(
        ((i, g, e) for i, (g, e) in enumerate(zip(got, exp)) if g != e), (len(got), len(exp))
    )


def test_inv_1_code_cells_source_and_outputs_equal_base():
    """INV-1: для каждой code-ячейки source и outputs равны BASE (ячейка переставлена, не изменена)."""
    base_code = [c for c in BASE_CELLS if c["cell_type"] == "code"]
    head_code = {c["id"]: c for c in HEAD_CELLS if c["cell_type"] == "code"}
    assert len(base_code) == len(head_code), (len(base_code), len(head_code))
    for b in base_code:
        h = head_code.get(b["id"])
        assert h is not None, f"code-ячейка {b['id']} пропала"
        assert src(h) == src(b), f"source code-ячейки {b['id']} изменён"
        assert json.dumps(h.get("outputs"), ensure_ascii=False, sort_keys=True) == json.dumps(
            b.get("outputs"), ensure_ascii=False, sort_keys=True), f"outputs code-ячейки {b['id']} изменены"


def test_inv_1_markdown_outside_edit_table_and_gen118_equal_base():
    """INV-1: markdown вне таблицы «Правки» — source равен BASE; ячейка gen118 — равна BASE целиком;
    ячейки из таблицы «Правки» — тип не меняется, каждая реально изменена (правка применена)."""
    head_by_id = HEAD_BY_ID
    for cid, bc in BASE_BY_ID.items():
        hc = head_by_id[cid]
        assert hc["cell_type"] == bc["cell_type"], f"{cid}: тип {bc['cell_type']} → {hc['cell_type']}"
        if bc["cell_type"] != "markdown":
            continue
        if cid in C_SET:
            assert src(hc) != src(bc), f"ячейка правки {cid} не изменена (правка не применена)"
        else:
            assert src(hc) == src(bc), f"markdown {cid} вне таблицы «Правки» изменён"
    gen = HEAD_BY_ID[GEN118]
    assert json.dumps(gen, ensure_ascii=False, sort_keys=True) == json.dumps(
        BASE_BY_ID[GEN118], ensure_ascii=False, sort_keys=True), "gen118 изменена"
    assert set(C_IDS.values()) <= set(BASE_BY_ID), "якоря таблицы «Правки» не найдены в BASE"


def test_inv_1_serialization_matches_base_format():
    """INV-1 (ADR 0002 D6): сырой JSON HEAD воспроизводится json.dumps(indent=2, ensure_ascii=False) —
    как BASE; пересериализация не использована для неизменяемых ячеек (проверка формата файла)."""
    for rev in (BASE, TIP):
        raw = git_show(rev, NB_REL)
        assert json.dumps(json.loads(raw), ensure_ascii=False, indent=2) + "\n" == raw, f"формат {rev}"


# ---------- INV-2: стоп-лист тела (контентный) ----------

def body_markdown(cells, n):
    return [(i, src(c)) for i, c in enumerate(cells[:n]) if c["cell_type"] == "markdown"]


def test_inv_2_body_markdown_has_no_stoplist_terms():
    """INV-2: ни одна markdown-ячейка основного тела (индексы 0–77 HEAD) не содержит стоп-слов."""
    app = app_index(HEAD_CELLS)
    hits = [(i, m.group(0)) for i, text in body_markdown(HEAD_CELLS, app)
            for m in [STOP_RE.search(text)] if m]
    assert not hits, f"стоп-слова в теле HEAD: {hits}"


def test_inv_2_selfcheck_base_has_stoplist_terms_in_moved_cells():
    """INV-2 (самопроверка детектора): на BASE в ячейках с индексами < 70 и 118–127 совпадения есть —
    значит детектор не пустой; без этого тест выше ничего не доказывает."""
    idxs = list(range(0, 70)) + list(range(118, 128))
    hits = [i for i in idxs if BASE_CELLS[i]["cell_type"] == "markdown" and STOP_RE.search(src(BASE_CELLS[i]))]
    assert hits, "детектор не находит стоп-слов на BASE — тест выше бессодержателен"


# ---------- INV-3: правки, приложение, заголовки ----------

def test_inv_3_edited_example_motivation_and_rem_cells_contain_required_phrases():
    """INV-3: C-EX2 содержит «онбординг» и «$H_{ij}$»; C-MOT — «полной версии» или «полная версия»;
    C-REM — «Центральных метрики две» и «Приложении А»."""
    ex2 = src(HEAD_BY_ID[C_IDS["C-EX2"]])
    assert "онбординг" in ex2 and "$H_{ij}$" in ex2, "C-EX2"
    mot = src(HEAD_BY_ID[C_IDS["C-MOT"]])
    assert ("полной версии" in mot) or ("полная версия" in mot), "C-MOT"
    rem = src(HEAD_BY_ID[C_IDS["C-REM"]])
    assert "Центральных метрики две" in rem and "Приложении А" in rem, "C-REM"


def test_inv_3_gate_cell_drops_clinic_keeps_guardrail_reference_and_gen118_untouched():
    """INV-3: iHJArZW1Chi1 не содержит «клиническ», но по-прежнему содержит «Позиция курса по guardrail-метрикам»
    (ссылка на 04 сохранена); gen118 — без изменений (защищена тестом B04)."""
    gate = src(HEAD_BY_ID[C_IDS["C-GATE"]])
    assert "клиническ" not in gate.lower(), "в C-GATE остался «клиническ»"
    assert "Позиция курса по guardrail-метрикам" in gate, "в C-GATE пропала ссылка на 04"
    assert json.dumps(HEAD_BY_ID[GEN118], sort_keys=True) == json.dumps(BASE_BY_ID[GEN118], sort_keys=True)


def test_inv_3_appendix_section_first_lines_and_b10b_app0_terms():
    """INV-3: первые строки F5ldzXtc2Xov, Ani7xOFMyaTs, yB7LYHH92Xow — «## Приложение А./Б./В.»;
    b10b-app0 содержит «k-FWER», «Pre-RELAX-AHF», «ATMOSPHERE»."""
    assert first_line(HEAD_BY_ID["F5ldzXtc2Xov"]).startswith("## Приложение А."), first_line(HEAD_BY_ID["F5ldzXtc2Xov"])
    assert first_line(HEAD_BY_ID["Ani7xOFMyaTs"]).startswith("## Приложение Б."), first_line(HEAD_BY_ID["Ani7xOFMyaTs"])
    assert first_line(HEAD_BY_ID["yB7LYHH92Xow"]).startswith("## Приложение В."), first_line(HEAD_BY_ID["yB7LYHH92Xow"])
    app0 = src(HEAD_BY_ID[APP_ID])
    for term in ("k-FWER", "Pre-RELAX-AHF", "ATMOSPHERE"):
        assert term in app0, f"в b10b-app0 нет «{term}»"


def test_inv_3_appendix_has_only_allowed_h2_headings():
    """INV-3: в приложении (ячейки от APP до конца) заголовки «## » — только из списка
    {«## Приложение», «## Приложение А.», «## Приложение Б.», «## Приложение В.»}; «## Заключение» — в теле."""
    app = app_index(HEAD_CELLS)
    bad = []
    for i in range(app, len(HEAD_CELLS)):
        c = HEAD_CELLS[i]
        if c["cell_type"] != "markdown":
            continue
        for line in src(c).splitlines():
            if line.startswith("## ") and not (
                    line == APP_HEAD or any(line.startswith(a) for a in ALLOWED_H2_APP[1:])):
                bad.append((i, line[:60]))
    assert not bad, f"лишние «## » в приложении: {bad}"
    body_h2 = [i for i, c in enumerate(HEAD_CELLS[:app]) if c["cell_type"] == "markdown"
               and any(line.strip() == "## Заключение" for line in src(c).splitlines())]
    assert body_h2, "заголовка «## Заключение» нет в теле (до ## Приложение)"


# ---------- INV-4: исполняемость (slow) ----------

CHILD_EXEC = r"""
import json, sys
from nbformat import from_dict
from nbclient import NotebookClient
raw = json.load(open(sys.argv[1], encoding="utf-8"))
for c in raw["cells"]:  # в памяти: source-список → строка (nbclient ожидает строку); на диск не пишется
    if isinstance(c.get("source"), list):
        c["source"] = "".join(c["source"])
nb = from_dict(raw)
# allow_errors=False по умолчанию: CellExecutionError при любой ошибке ячейки
NotebookClient(nb, timeout=900, kernel_name="python3",
               resources={"metadata": {"path": sys.argv[2]}}).execute()
out = {c.get("id"): c.get("outputs", []) for c in nb.cells if c.cell_type == "code"}
json.dump(out, open(sys.argv[3], "w", encoding="utf-8"), ensure_ascii=False, default=str)
print("EXEC_OK cells=%d" % len(nb.cells))
"""


def _printed_numbers(outputs):
    """Числа с десятичной точкой из stream и text/plain выводов, по порядку."""
    text = []
    for o in outputs:
        if o.get("output_type") == "stream":
            t = o.get("text", "")
            text.append("".join(t) if isinstance(t, list) else t)
        elif o.get("output_type") in ("execute_result", "display_data"):
            t = o.get("data", {}).get("text/plain", "")
            text.append("".join(t) if isinstance(t, list) else t)
    return re.findall(r"\d+\.\d+", "\n".join(text))


@pytest.mark.slow
def test_inv_4_notebook_executes_without_cell_errors_and_gen119_shares_equal_base(tmp_path):
    """INV-4: все code-ячейки HEAD исполняются через nbclient сверху вниз в одном ядре (cwd = папка 08,
    MPLBACKEND=Agg, таймаут ячейки 900 с) без CellExecutionError; доли, которые печатает gen119, совпадают
    с outputs gen119 в BASE. Вывод не записывается в репозиторий (временная папка)."""
    assert VENV_PY.exists(), f"нет {VENV_PY}: создайте .venv-tests (CLAUDE.md §8)"
    nb_tmp = tmp_path / "lecture_head.ipynb"
    nb_tmp.write_text(git_show(TIP, NB_REL), encoding="utf-8")
    out_json = tmp_path / "outputs.json"
    script = tmp_path / "exec.py"
    script.write_text(CHILD_EXEC, encoding="utf-8")
    folder = ROOT / LEC08_DIR
    env = {k: v for k, v in os.environ.items()}
    env["MPLBACKEND"] = "Agg"
    r = subprocess.run([str(VENV_PY), str(script), str(nb_tmp), str(folder), str(out_json)],
                       cwd=str(folder), env=env, capture_output=True, encoding="utf-8", timeout=1500)
    assert r.returncode == 0 and "EXEC_OK" in r.stdout, (
        f"код {r.returncode}\nstdout: {r.stdout[-1500:]}\nstderr: {r.stderr[-3000:]}")
    executed = json.loads(out_json.read_text(encoding="utf-8"))
    errs = [cid for cid, outs in executed.items() for o in outs if o.get("output_type") == "error"]
    assert not errs, f"ячейки с ошибкой: {errs}"
    base_nums = _printed_numbers(BASE_BY_ID[GEN119]["outputs"])
    head_nums = _printed_numbers(executed[GEN119])
    assert base_nums, "в BASE у gen119 нет долей (тест бессодержателен)"
    assert head_nums == base_nums, f"доли gen119: HEAD {head_nums[:12]}… ≠ BASE {base_nums[:12]}…"


# ---------- INV-5: часы (структурный) ----------

def adr_section(text):
    """Раздел «## B10b (лекция 08)» ADR 0009."""
    start = text.index("## B10b (лекция 08)")
    return text[start:]


def adr_table_values(section):
    vals = {}
    for line in section.splitlines():
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) == 2:
                vals[cells[0].replace("`", "")] = cells[1]
    return vals


def test_inv_5_adr_has_clarification_and_b10b_section_with_v_and_h():
    """INV-5: в ADR 0009 есть «Уточнение (B10b)» и раздел «B10b» с V_before, V_after, h'."""
    text = git_show(TIP, ADR_REL)
    assert "**Уточнение (B10b).**" in text, "нет «Уточнение (B10b)»"
    vals = adr_table_values(adr_section(text))
    for key in ("V_before", "V_after", "h'"):
        assert any(k.startswith(key) for k in vals), f"в разделе B10b нет строки {key}: {list(vals)}"


def test_inv_5_recomputed_v_and_h_prime_match_adr_and_rule_with_exclusion_3():
    """INV-5: V по правилу ADR 0009 с исключением (3) пересчитан на BASE и HEAD (допуск 0): V_before и V_after
    совпадают с ADR; h' = round_0.25(3.75 · V_after / V_before) совпадает с ADR и с паспортом (2.5)."""
    v_before = volume(BASE_CELLS, exclude_app=True)
    v_after = volume(HEAD_CELLS, exclude_app=True)
    text = git_show(TIP, ADR_REL)
    vals = adr_table_values(adr_section(text))

    def pick(prefix):
        hits = [v for k, v in vals.items() if k.startswith(prefix)]
        assert len(hits) == 1, f"строк с «{prefix}» в разделе B10b: {len(hits)} из {list(vals)}"
        return hits[0]

    assert int(pick("V_before")) == v_before == 112101, (v_before, vals)
    assert int(pick("V_after (основное тело")) == v_after == 72602, (v_after, vals)
    ratio = Fraction(v_after, v_before)
    assert f"{float(ratio):.4f}" == pick("V_after / V_before") == "0.6476", pick("V_after / V_before")
    x = Fraction(375, 100) * ratio  # h = 3.75
    assert f"{float(x):.4f}" == pick("h · V_after / V_before") == "2.4287", pick("h · V_after / V_before")
    h_prime = round_quarter_half_up(x)
    assert h_prime == Fraction(5, 2), h_prime
    assert pick("h'") == "2.5 ч", pick("h'")


def test_inv_5_exclusion_3_has_no_effect_on_course_02_on_head():
    """INV-5: для 02 на HEAD правило с (3) даёт то же V, что без (3) (в 02 нет «## Приложение»)."""
    nb02 = json.loads(git_show(TIP, NB02_REL))["cells"]
    assert not any(first_line(c) == APP_HEAD for c in nb02), "в 02 появилась ячейка «## Приложение»"
    assert volume(nb02, exclude_app=True) == volume(nb02, exclude_app=False)


def _course_hours_rows(text):
    """Строки таблиц README курса: {num: Время (ч)} по заголовку «Время (ч)»."""
    rows, header = {}, None
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells and cells[0] == "№":
            header = cells
        elif header and cells and re.fullmatch(r"\d\d|П\d", cells[0]) and "Время (ч)" in header:
            rows[cells[0]] = cells[header.index("Время (ч)")]
    return rows


def _plan_course1_hours(text):
    """Строки I.xx PLAN.md (Курс I): {num: (Время (ч), теория?)}."""
    part = text[text.index("# Курс I ·"):]
    part = part[:part.index("# Курс II")] if "# Курс II" in part else part
    out, header = {}, None
    for line in part.splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells and cells[0] == "№":
            header = cells
        m = re.fullmatch(r"I\.(\d\d|П\d)", cells[0]) if cells else None
        if m and header:
            out[m.group(1)] = (cells[header.index("Время (ч)")], "Мини-блок" in header)
    return out


def test_inv_5_passport_course_row_and_plan_row_show_h_prime_2_5():
    """INV-5: паспорт README 08 «**Время:** 2.5 ч»; строка 08 README курса и I.08 PLAN.md — 2.5."""
    passport = TIME_RE.search(git_show(TIP, README08_REL))
    assert passport and passport.group(1) == "2.5", passport and passport.group(0)
    course = _course_hours_rows(git_show(TIP, COURSE_README_REL))
    assert float(course["08"]) == 2.5, course.get("08")
    plan = _plan_course1_hours(git_show(TIP, PLAN_REL))
    assert float(plan["08"][0]) == 2.5, plan.get("08")


def test_inv_5_objem_and_itog_equal_table_sums_after_b10b():
    """INV-5: «Объём» README курса и «Итог» PLAN.md равны суммам таблиц (22 занятия · 62 ч; 17 лекций · 46 ч;
    5 семинаров · 16 ч; с планируемыми — 24 · 65 ч; «Итог» Курс I: теория 17 · 46 ч, итого 24 · 65 ч)."""
    course_text = git_show(TIP, COURSE_README_REL)
    objem = [l for l in course_text.splitlines() if l.startswith("**Объём:**")]
    assert objem == ["**Объём:** 22 занятия · 62 ч (17 лекций · 46 ч, 5 семинаров · 16 ч); "
                     "с двумя планируемыми семинарами — 24 занятия · 65 ч."], objem
    rows = _course_hours_rows(course_text)
    lec = [float(v) for k, v in rows.items() if k.isdigit()]
    sem = [float(v) for k, v in rows.items() if k.startswith("П")]
    assert len(rows) == 22 and len(lec) == 17 and len(sem) == 5, (len(rows), len(lec), len(sem))
    assert abs(sum(lec) + sum(sem) - 62) < 1e-9 and abs(sum(lec) - 46) < 1e-9 and abs(sum(sem) - 16) < 1e-9
    plan_text = git_show(TIP, PLAN_REL)
    itog = plan_text[plan_text.index("## Итог"):plan_text.index("# Курс I ·")]
    cells = {}
    for line in itog.splitlines():
        if line.startswith("|"):
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            cells[c[0].replace("*", "")] = c[1].replace("*", "")
    assert cells["Теоретический блок"] == "17 занятий · 46 ч", cells
    assert cells["Итого"] == "24 занятия · 65 ч", cells
    assert cells["Практический блок"] == "7 занятий · 19 ч", cells


# ---------- INV-6: README 08 и сборка сайта ----------

def _section(text, start_marker, end_marker):
    s = text.index(start_marker)
    e = text.index(end_marker, s + len(start_marker))
    return text[s:e]


def test_inv_6_readme08_obzor_goals_4_5_mention_appendix():
    """INV-6: README 08 «Обзор» содержит «Приложение (по желанию)»; цель 4 начинается с «(приложение, по желанию)»;
    цель 5 содержит «в приложении»."""
    text = git_show(TIP, README08_REL)
    obzor = _section(text, "## Обзор", "## Цели занятия")
    assert "Приложение (по желанию)" in obzor, obzor[-400:]
    goals = [l[2:] for l in _section(text, "## Цели занятия", "## Материалы").splitlines() if l.startswith("- ")]
    assert len(goals) >= 5, goals
    assert goals[3].startswith("(приложение, по желанию)"), goals[3][:80]
    assert "в приложении" in goals[4], goals[4][:160]


def test_inv_6_build_site_exit_zero():
    """INV-6: python site/build_site.py возвращает 0 (сборка сайта не сломана)."""
    r = subprocess.run([sys.executable, "site/build_site.py"], cwd=str(ROOT),
                       capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, f"код {r.returncode}\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}"
