"""Тесты V4 (тестер): 8 markdown-ячеек в 08, 09, 12, 13 (specs/V4.md, reports/coder-V4.md).

BASE = родитель первого коммита «V4:», трогающего ноутбуки занятий 08/09/12/13 (b52e460);
REV = последний такой коммит (f4f4de0). Env `V4_REV` / `V4_BASE` переопределяют. Ноутбуки читаются
через `git show` и `json.loads`, рабочее дерево ноутбуков не используется.

Числа текста сверяются с выводами названных ячеек по значению через tests/numcheck.py; числа из
литералов source — синтетической ячейкой, где source читается как вывод. Детекторы (мутанты и BASE)
доказывают, что проверки не пустые.

Маркер `slow`: `test_inv_5_build_site_exit_zero` (сборка сайта).
"""
import json
import os
import re
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numcheck  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
D = "1. Дизайн и анализ экспериментов/"
NB = {
    "08": D + "08. Графическое Тестирование/lecture.ipynb",
    "09": D + "09. Последовательное тестирование/lecture.ipynb",
    "12": D + "12. Кластерные AB тесты/lecture.ipynb",
    "13": D + "13. Байесовские AB тесты/lecture.ipynb",
}
NB_PATHS = list(NB.values())
SPEC_REL = "specs/V4.md"
EXPECTED_MINOR = {"08": 5, "09": 0, "12": 5, "13": 0}
# (занятие, id новой ячейки, id ячейки-якоря; новая ячейка — сразу после якоря)
INSERTS = [
    ("08", "v4-08-bonf-result", "1LG56Kw_mIZq"),
    ("08", "v4-08-holm-result", "f3H3PL65mlmG"),
    ("08", "v4-08-seq-result", "gen058"),
    ("08", "v4-08-gate-result", "IVjyDivJnJeg"),
    ("09", "v4-09-msprt", "-wL1R8qQluQs"),
    ("12", "v4-12-schools-key", "cell-033"),
    ("13", "v4-13-rpv-equal", "gen090"),
    ("13", "v4-13-components", "gen094"),
]
PER_NB = {"08": 4, "09": 1, "12": 1, "13": 2}
NB_OF = {cid: nkey for nkey, cid, _ in INSERTS}
ANCHOR_OF = {cid: anchor for _, cid, anchor in INSERTS}
ALL_IDS = [cid for _, cid, _ in INSERTS]
# 08: id -> признак «строка-итог»; holm — прямое сравнение со спекой (INV-2), у остальных — префикс
ITOG_PREFIX = "**Итог:**"
# INV-5: допустимые файлы коммитов «V4:» (Границы спеки + учётные файлы тестера)
WHITELIST = [re.compile(p) for p in [
    r"1\. Дизайн и анализ экспериментов/(08|09|12|13)\. [^/]+/lecture\.ipynb",
    r"tests/test_V4\.py",
    r"docs/PROGRESS\.md",
    r"IMPROVEMENT-BACKLOG\.md",
    r"reports/[^/]*V4[^/]*",
    r"specs/V4\.md",
]]


# ---------------------------------------------------------------- git и разбор ноутбуков

def _git(*args):
    r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=str(ROOT), stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, f"git {' '.join(args)}: {r.stderr}"
    return r.stdout


_V4_NB_COMMITS = _git("log", "--reverse", "--format=%H", "--grep=^V4:", "--", *NB_PATHS).split()
REV = os.environ.get("V4_REV") or (_V4_NB_COMMITS[-1] if _V4_NB_COMMITS else "HEAD")
BASE = os.environ.get("V4_BASE") or _git("rev-parse", f"{_V4_NB_COMMITS[0]}^").strip()


def _show(rev, path):
    return _git("show", f"{rev}:{path}")


def _nb(rev, key):
    return json.loads(_show(rev, NB[key]))


def _j(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _txt(cell):
    return _j(cell.get("source", ""))


def _cid(cell):
    return cell.get("id") or (cell.get("metadata") or {}).get("id")


def _is_v4(cell):
    cid = _cid(cell)
    return isinstance(cid, str) and cid.startswith("v4-")


def _by_id(cells, cid):
    hits = [c for c in cells if _cid(c) == cid]
    assert len(hits) == 1, f"id {cid!r}: найдено {len(hits)}"
    return hits[0]


def _find_code(cells, pattern):
    hits = [c for c in cells if c.get("cell_type") == "code" and pattern in _txt(c)]
    assert len(hits) == 1, f"код {pattern!r}: найдено {len(hits)}"
    return hits[0]


def _out_text(cell):
    parts = []
    for o in cell.get("outputs", []) or []:
        t = o.get("output_type")
        if t == "stream":
            parts.append(_j(o.get("text", "")))
        elif t in ("execute_result", "display_data"):
            parts.append(_j((o.get("data") or {}).get("text/plain", "")))
    return "\n".join(parts)


def _source_cell(cell):
    """Синтетическая code-ячейка: source читается как вывод, чтобы numcheck сверял литералы кода."""
    return {"cell_type": "code", "outputs": [{"output_type": "stream", "text": _txt(cell)}]}


def _spec_rows():
    rows = {}
    for line in (ROOT / SPEC_REL).read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\| `(v4-[\w-]+)` \| (.*?) \| (.*) \|$", line)
        if m:
            rows[m.group(1)] = m.group(3).strip()
    return rows


def _placement_problems(cells, nkey):
    problems = []
    ids = [_cid(c) for c in cells]
    n_v4 = sum(1 for c in cells if _is_v4(c))
    if n_v4 != PER_NB[nkey]:
        problems.append(f"занятие {nkey}: v4-ячеек {n_v4}, ожидалось {PER_NB[nkey]}")
    for k, new_id, anchor in INSERTS:
        if k != nkey:
            continue
        if ids.count(new_id) != 1:
            problems.append(f"{new_id}: найдено {ids.count(new_id)}")
            continue
        if ids.count(anchor) != 1:
            problems.append(f"якорь {anchor}: найдено {ids.count(anchor)}")
            continue
        if ids.index(new_id) != ids.index(anchor) + 1:
            problems.append(f"{new_id} на {ids.index(new_id)}, якорь {anchor} на {ids.index(anchor)}")
    return problems


def _format_problems(nb, cells):
    problems = []
    minor = nb["nbformat_minor"]
    for c in cells:
        if not _is_v4(c):
            continue
        cid = _cid(c)
        if c.get("cell_type") != "markdown":
            problems.append(f"{cid}: не markdown")
        if minor >= 5:
            if set(c) != {"cell_type", "id", "metadata", "source"} or c.get("id") != cid or c.get("metadata") != {}:
                problems.append(f"{cid}: формат minor {minor} (top-level id, metadata {{}}) нарушен: {sorted(c)}")
        else:
            if set(c) != {"cell_type", "metadata", "source"} or c.get("metadata") != {"id": cid}:
                problems.append(f"{cid}: формат minor {minor} (metadata.id, без top-level id) нарушен: {sorted(c)}")
    return problems


# ---------------------------------------------------------------- INV-1: структура и место

@pytest.mark.parametrize("nkey", list(NB))
def test_inv_1_cells_after_removal_equal_base(nkey):
    base, rev = _nb(BASE, nkey), _nb(REV, nkey)
    assert base["nbformat"] == rev["nbformat"]
    assert base["nbformat_minor"] == rev["nbformat_minor"] == EXPECTED_MINOR[nkey]
    assert base["metadata"] == rev["metadata"]
    rest = [c for c in rev["cells"] if not _is_v4(c)]
    assert rest == base["cells"], "после удаления v4-ячеек список ячеек REV отличается от BASE"


@pytest.mark.parametrize("nkey", list(NB))
def test_inv_1_v4_cells_right_after_anchor(nkey):
    rev = _nb(REV, nkey)
    assert _placement_problems(rev["cells"], nkey) == []


@pytest.mark.parametrize("nkey", list(NB))
def test_inv_1_v4_cell_format_by_minor(nkey):
    rev = _nb(REV, nkey)
    assert _format_problems(rev, rev["cells"]) == []


@pytest.mark.parametrize("nkey", list(NB))
def test_inv_1_detector_base_has_no_v4_cells_is_red(nkey):
    # детектор не пуст: на BASE новых ячеек нет, проверка размещения должна быть красной
    base = _nb(BASE, nkey)
    assert _placement_problems(base["cells"], nkey), "на BASE проверка размещения не нашла отсутствующие ячейки"


@pytest.mark.parametrize("nkey,new_id,anchor", INSERTS)
def test_inv_1_detector_insert_before_anchor_is_red(nkey, new_id, anchor):
    cells = list(_nb(REV, nkey)["cells"])
    assert _placement_problems(cells, nkey) == []
    i_new = [_cid(c) for c in cells].index(new_id)
    cell = cells.pop(i_new)
    i_anchor = [_cid(c) for c in cells].index(anchor)
    cells.insert(i_anchor, cell)  # мутант: новая ячейка перед якорем
    assert _placement_problems(cells, nkey), "мутант «перед якорем» не обнаружен"


# ---------------------------------------------------------------- INV-2: текст дословно

@pytest.mark.parametrize("cid", ALL_IDS)
def test_inv_2_text_equals_spec_table(cid):
    rows = _spec_rows()
    assert set(rows) == set(ALL_IDS), f"таблица спеки: ids {sorted(rows)}"
    rev = _nb(REV, NB_OF[cid])
    text = _txt(_by_id(rev["cells"], cid)).strip()
    assert text == rows[cid]


def test_inv_2_08_other_items_start_with_itog():
    cells = _nb(REV, "08")["cells"]
    for _, cid, _ in INSERTS:
        if NB_OF[cid] != "08" or cid == "v4-08-holm-result":
            continue
        text = _txt(_by_id(cells, cid))
        assert text.startswith(ITOG_PREFIX), f"{cid}: не начинается с «{ITOG_PREFIX}»"


def test_inv_2_detector_text_mutation_is_red():
    spec = _spec_rows()["v4-08-holm-result"]
    mutant = spec.replace("$H_1$", "$H_2$")
    assert mutant != spec, "мутант не изменил текст"
    assert mutant != _txt(_by_id(_nb(REV, "08")["cells"], "v4-08-holm-result")).strip()


def test_inv_2_09_code_supports_text():
    # текст 09_03 описывает код графика: линия log Λ, граница, первая остановка, маркер «Остановка на»
    cell = _by_id(_nb(REV, "09")["cells"], "-wL1R8qQluQs")
    src = _txt(cell)
    for fragment in ("np.nonzero(log_lambda >= np.log(1 / alpha))[0]", "crossed[0]",
                     "color=BLUE, linewidth=1.5, label='log Λ'",
                     "np.log(1 / ALPHA), color=RED, linestyle='--'",
                     "linestyle=':'", "Остановка на {msprt_result['stop']}",
                     "ax.plot(msprt_result['n'], msprt_result['log_lambda']"):
        assert fragment in src, f"в коде 09_03 нет: {fragment!r}"


# ---------------------------------------------------------------- INV-3: 08, решения и числа

ROW_RE = re.compile(r"^\s*(\d+)\s+(H\d)\s+(\d+\.\d+)\s+(\d+\.\d+)\s+(отвергаем|стоп)\s*$", re.M)
HYP_RE = re.compile(r"\$H_(\d)\$")
NUM_DOT_RE = re.compile(r"\d+\.\d+")


def _table(anchor):
    out = _out_text(anchor)
    rows = ROW_RE.findall(out)
    total = re.findall(r"^\s*\d+\s+H\d", out, re.M)
    assert rows and len(rows) == len(total), f"таблица show_procedure разобрана не полностью: {rows} / {total}"
    rejected = {h for _, h, _, _, d in rows if d == "отвергаем"}
    stop = {h for _, h, _, _, d in rows if d == "стоп"}
    return rejected, stop


def _text_sets(text):
    m = re.search(r"отвергнут", text)
    assert m, "в тексте нет «отвергнут…»"
    rest = text[m.start():]
    end = re.search(r";|\.(?=\s|$)", rest)
    seg = rest[: end.start()] if end else rest
    rejected = {f"H{d}" for d in HYP_RE.findall(seg)}
    stop_m = re.search(r"не отвергнута|остановил", text)
    assert stop_m, "в тексте нет «не отвергнута» / «остановил»"
    before = HYP_RE.findall(text[: stop_m.start()])
    assert before, "перед «не отвергнута»/«остановил» нет гипотезы"
    return rejected, {f"H{before[-1]}"}


ITEMS_08 = [cid for _, cid, _ in INSERTS if NB_OF[cid] == "08"]


@pytest.mark.parametrize("cid", ITEMS_08)
def test_inv_3_08_hypothesis_sets_equal_table(cid):
    rev = _nb(REV, "08")
    anchor = _by_id(rev["cells"], ANCHOR_OF[cid])
    rej_t, stop_t = _table(anchor)
    rej_x, stop_x = _text_sets(_txt(_by_id(rev["cells"], cid)))
    assert rej_x == rej_t, f"отвергнуты: текст {sorted(rej_x)}, таблица {sorted(rej_t)}"
    assert stop_x == stop_t, f"стоп: текст {sorted(stop_x)}, таблица {sorted(stop_t)}"


@pytest.mark.parametrize("cid", ITEMS_08)
def test_inv_3_08_numbers_confirmed_by_value(cid):
    rev = _nb(REV, "08")
    anchor = _by_id(rev["cells"], ANCHOR_OF[cid])
    src = _source_cell(anchor)
    text = _txt(_by_id(rev["cells"], cid))
    tokens = NUM_DOT_RE.findall(text)
    assert tokens, "в итоге нет десятичных чисел"
    bad = [t for t in tokens if not (numcheck.confirm(t, [anchor]) or numcheck.confirm(t, [src]))]
    assert bad == [], f"числа не подтверждены выводом или source ячейки {ANCHOR_OF[cid]}: {bad}"


def test_inv_3_detector_h1_to_h2_in_holm_is_red():
    rev = _nb(REV, "08")
    anchor = _by_id(rev["cells"], ANCHOR_OF["v4-08-holm-result"])
    rej_t, stop_t = _table(anchor)
    mutant = _txt(_by_id(rev["cells"], "v4-08-holm-result")).replace("$H_1$", "$H_2$")
    rej_x, stop_x = _text_sets(mutant)
    assert (rej_x, stop_x) != (rej_t, stop_t), "мутант H1→H2 не обнаружен"
    # числовой детектор: неверное значение не подтверждается выводом
    assert not numcheck.confirm("0.013", [anchor]), "ложное число 0.013 подтверждено выводом"


# ---------------------------------------------------------------- INV-4: 12 и 13

def test_inv_4_12_schools_numbers_from_cell_033():
    rev = _nb(REV, "12")
    cell = _by_id(rev["cells"], "cell-033")
    text = _txt(_by_id(rev["cells"], "v4-12-schools-key"))
    # число, за которым стоит точка конца предложения, — всё равно число (lookahead не режет «539.»)
    tokens = set(re.findall(r"(?<![\w.])\d+(?:\.\d+)?(?!\w|\.\d)", text))
    assert tokens == {"1.96", "0.088", "19.3", "10391", "539"}, tokens
    src = _source_cell(cell)
    assert numcheck.unconfirmed(["0.088", "19.3", "10391", "539"], [cell]) == []
    assert numcheck.unconfirmed(["1.96"], [src]) == []
    assert "1.96 * schools['achievement_score'].std()" in _txt(cell)
    # эффективный размер: N/DE при DE, напечатанном с одним знаком, лежит в [N/19.35, N/19.25]
    n, de = 10391, Fraction("19.3")
    assert Fraction(n) / Fraction("19.35") <= 539 <= Fraction(n) / Fraction("19.25")


def test_inv_4_12_text_describes_code():
    cell = _by_id(_nb(REV, "12")["cells"], "cell-033")
    src = _txt(cell)
    assert "s=order['n'] / 4" in src          # размер точки ~ числу учеников
    assert "ax.axhline(schools['achievement_score'].mean(), color=RED, ls='--'" in src  # красный пунктир — общее среднее
    assert "order = outcome_school.sort_values('y')" in src  # школы упорядочены по среднему


def test_inv_4_13_rpv_equal_numbers():
    rev = _nb(REV, "13")
    text = _txt(_by_id(rev["cells"], "v4-13-rpv-equal"))
    m = re.search(r"(\d+\.\d+) · (\d+) = (\d+\.\d+)", text)
    assert m, "в тексте нет «0.1 · 10 = 1.0»"
    assert Fraction(m.group(1)) * Fraction(m.group(2)) == Fraction(m.group(3)) == Fraction(1)
    gen090 = _by_id(rev["cells"], "gen090")
    # литералы gen090: конверсии и средние чеки обоих вариантов одинаковы -> RPV = 0.1 · 10 = 1.0
    assert "run_revenue_scenario([0.1, 0.1], [10, 10])" in _txt(gen090)
    # 94%: дефолт hdi_prob в uplift_panel (gen068)
    hdi = re.search(r"hdi_prob: float = (0\.\d+)", _txt(_by_id(rev["cells"], "gen068")))
    assert hdi and Fraction(hdi.group(1)) * 100 == 94
    assert "94% HDI" in text
    # аплифт каждого варианта против другого (лучший из остальных), а не сам с собой
    model_src = _txt(_find_code(rev["cells"], "class RevenueModel"))
    assert ("pm.Deterministic(f'reluplift_{i}', revenue_per_visitor[i] / "
            "best([revenue_per_visitor[j] for j in others]) - 1)") in model_src


def test_inv_4_13_components_numbers():
    rev = _nb(REV, "13")
    text = _txt(_by_id(rev["cells"], "v4-13-components"))
    gen094 = _txt(_by_id(rev["cells"], "gen094"))
    # литералы figure: 0.08 / 0.10 − 1 и 12.5 / 10 − 1, истинные значения из сценария
    assert "{0.08 / 0.10 - 1:.0%}" in gen094 and "{12.5 / 10 - 1:.0%}" in gen094
    assert "(0.08 / 0.10 − 1)" in text and "(12.5 / 10 − 1)" in text
    conv = Fraction("0.08") / Fraction("0.10") - 1
    chk = Fraction("12.5") / Fraction(10) - 1
    assert conv * 100 == -20 and chk * 100 == 25
    assert "истинный −20%" in text and "истинные +25%" in text
    # сценарий, на котором нарисован gen094: A = (0.10, 10), B = (0.08, 12.5)
    assert "scenario_value_2 = run_revenue_scenario([0.1, 0.08], [10, 12.5])" in _txt(
        _find_code(rev["cells"], "scenario_value_2 = run_revenue_scenario"))
    # 0.08 · 12.5 = 0.10 · 10 (равенство RPV)
    m = re.search(r"(\d+\.\d+) · (\d+\.\d+) = (\d+\.\d+) · (\d+)", text)
    assert m, "в тексте нет «0.08 · 12.5 = 0.10 · 10»"
    assert Fraction(m.group(1)) * Fraction(m.group(2)) == Fraction(m.group(3)) * Fraction(m.group(4))
    assert "94% HDI" in text
    assert Fraction("0.94") * 100 == 94


# ---------------------------------------------------------------- INV-5: регрессия и границы

def test_inv_5_code_cells_12_bytewise_equal_base():
    base, rev = _nb(BASE, "12"), _nb(REV, "12")
    dump = lambda c: json.dumps(c, ensure_ascii=False, sort_keys=True)  # noqa: E731
    b = [dump(c) for c in base["cells"] if c.get("cell_type") == "code"]
    r = [dump(c) for c in rev["cells"] if c.get("cell_type") == "code"]
    assert b and r == b


def test_inv_5_only_insertions_in_four_notebooks():
    out = _git("diff", "--numstat", BASE, REV, "--", *NB_PATHS)
    lines = [ln for ln in out.splitlines() if ln.strip()]
    assert len(lines) == 4, out
    for ln in lines:
        added, deleted, _ = ln.split("\t", 2)
        assert deleted == "0", f"удаления в ноутбуке: {ln}"
        assert int(added) > 0


def test_inv_5_v4_commits_touch_whitelist_only():
    commits = _git("log", "--format=%H", "--grep=^V4:").split()
    assert commits, "нет коммитов «V4:»"
    for c in commits:
        files = [f for f in _git("show", "--name-only", "--format=", c).splitlines() if f.strip()]
        bad = [f for f in files if not any(p.fullmatch(f) for p in WHITELIST)]
        assert bad == [], f"{c[:7]}: файлы вне белого списка: {bad}"


@pytest.mark.slow
def test_inv_5_build_site_exit_zero(built_site):
    assert built_site.proc.returncode == 0, (built_site.proc.stderr or "")[-2000:]
