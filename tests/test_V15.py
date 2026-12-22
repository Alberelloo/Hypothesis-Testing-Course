"""Тесты V15 (specs/V15.md, INV-1…INV-6): проверка законных правок тестов Q15/Q30/V6 и границ коммита реализации.

Что проверяется:
- INV-1, INV-2 (Q15): ячейки 02/05/16 ищутся по устойчивому ключу (id/якорь); индексы сверяются на Q15_REV;
  мутанты (удалён interact, дубль якоря, ячейка → markdown, сдвиг индекса) краснеют. Проверки — функции
  tests/test_Q15.py, загружаются по пути (модуль не редактируется); мутанты строятся на копиях ячеек.
- INV-3 (Q30): INV2_REV — последний коммит «Q30:», меняющий test_Q11/test_Q12; на нём минимальная правка
  (одна строка 3600 → 5400); на HEAD правка V6 видна как лишнее отличие (детектор не ослаблен).
- INV-4, INV-5 (V6): проверка цвета прямой probplot — по спецификации, не зависит от seaborn-кодов;
  синяя «b»/«C0» краснит основной тест (мутант через monkeypatch probplot); глобальные коды цвета
  после seaborn-варианта восстановлены.
- INV-6 (границы): коммит реализации 49dade8 (родитель 03e0d74) — diff по белому списку из спеки;
  подраздел Q15 в tests/README.md не менялся; строка «История правок: V15» одна.

Тесты не запускают вложенные наборы и не трогают рабочее дерево: git show/diff и чтение текста.
"""
import copy
import fnmatch
import importlib.util
import os
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
IMPL = "49dade8"      # коммит реализации V15 (тема «V15:»), спека specs/V15.md
PARENT = "03e0d74"    # его родитель (граница «до V15»)
README = "tests/README.md"
WHITELIST = [          # критерий приёмки 5 спеки; reports — по решению формана (specs/V15.md)
    "tests/test_Q15.py", "tests/test_Q30.py", "tests/test_V6.py", "tests/README.md",
    "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md", "specs/V15.md", "reports/*-V15.md",
]


def _git(*args):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                       stdin=subprocess.DEVNULL)
    assert r.returncode == 0, r.stderr
    return r.stdout


def _load(name, fname):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tests" / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


Q15M = _load("v15_probe_test_Q15", "test_Q15.py")
Q30M = _load("v15_probe_test_Q30", "test_Q30.py")
V6M = _load("v15_probe_test_V6", "test_V6.py")


def _interact_mutant_removed(cells, cell_id):
    cells = copy.deepcopy(cells)
    i = Q15M.resolve(cells, ("id", cell_id))
    cells[i]["source"] = Q15M._src(cells[i]).replace("interact", "xxx")
    return cells


# ---------------------------------------------------------------- INV-1 (Q15, устойчивый поиск на HEAD)

def test_inv_1_q15_keys_resolve_once_to_interact_code_cells_at_head():
    """INV-1: на HEAD каждая из шести пар находит ровно одну code-ячейку с interact (и id, если ключ id)."""
    Q15M.test_inv_4_corpus_cells_are_interact_code_cells_at_head()


def test_inv_1_head_hard_index_05_7_is_stale_so_key_is_needed():
    """INV-1 (обоснование): на HEAD cells[7] в 05 — не диагностированная ячейка (f4abfde3cf1b; пакет 5 VIS-26 добавил
    две ячейки до c8); ключ 7306ba9b0e17 → индекс 10."""
    cells = Q15M.lesson_cells("HEAD", "05")
    assert Q15M._cell_id(cells[7]) != "7306ba9b0e17" and Q15M._cell_id(cells[7]) == "f4abfde3cf1b"
    assert Q15M.resolve(cells, ("id", "7306ba9b0e17")) == 10
    print(f"\nHEAD 05: cells[7] id={Q15M._cell_id(cells[7])!r} type={cells[7]['cell_type']}; ключ → 10")


def test_inv_1_mutant_interact_removed_from_05_is_red():
    """INV-1 детектор (а): в копии ячеек HEAD 05 у 7306ba9b0e17 удалён interact → проверка краснеет."""
    cells = {l: Q15M.lesson_cells("HEAD", l) for l in Q15M.LESSON_DIR}
    cells["05"] = _interact_mutant_removed(cells["05"], "7306ba9b0e17")
    with pytest.raises(AssertionError) as exc:
        Q15M.check_interact_cells(cells, Q15M.PAIRS)
    print(f"\nмутант (а) → {exc.value}")


def test_inv_1_mutant_duplicated_anchor_in_02_is_red():
    """INV-1 детектор (б): дубль anchor-ячейки пары 02 → resolve бросает (≥ 2 кандидатов)."""
    cells = copy.deepcopy(Q15M.lesson_cells("HEAD", "02"))
    key = Q15M.PAIRS[0][2]
    i = Q15M.resolve(cells, key)
    cells.append(copy.deepcopy(cells[i]))
    with pytest.raises(AssertionError, match="кандидатов 2"):
        Q15M.resolve(cells, key)


def test_inv_1_mutant_gen046_turned_markdown_is_red():
    """INV-1 детектор (в): ячейка gen046 в 16 превращена в markdown → проверка краснеет."""
    cells = {l: Q15M.lesson_cells("HEAD", l) for l in Q15M.LESSON_DIR}
    cells["16"] = copy.deepcopy(cells["16"])
    i = Q15M.resolve(cells["16"], ("id", "gen046"))
    cells["16"][i]["cell_type"] = "markdown"
    with pytest.raises(AssertionError):
        Q15M.check_interact_cells(cells, Q15M.PAIRS)


# ---------------------------------------------------------------- INV-2 (Q15, ключ = диагностированная ячейка)

def test_inv_2_q15_rev_is_latest_q15_commit_and_keys_match_indices():
    """INV-2: на Q15_REV (последний «Q15:») resolve(cells, key) == idx_q15 для всех шести пар."""
    subject = _git("log", "-1", "--format=%s", Q15M.Q15_REV).strip()
    assert subject.startswith("Q15:"), subject
    Q15M.test_inv_4_keys_match_q15_indices()


def test_inv_2_mutant_shifted_index_7_to_8_is_red():
    """INV-2 детектор: пара (05, 7) с подменённым idx 7 → 8 на Q15_REV → сверка краснеет."""
    bad = [(l, 8 if (l, i) == ("05", 7) else i, k) for l, i, k in Q15M.PAIRS]
    red = []
    for lesson, idx, key in bad:
        got = Q15M.resolve(Q15M.lesson_cells(Q15M.Q15_REV, lesson), key)
        if got != idx:
            red.append((lesson, key, got, idx))
    print(f"\nмутант 7→8: расхождения {red}")
    assert red == [("05", ("id", "7306ba9b0e17"), 7, 8)]


# ---------------------------------------------------------------- INV-3 (Q30, ревизия INV-2)

def test_inv_3_inv2_rev_is_last_q30_commit_touching_q11_q12():
    """INV-3: INV2_REV — коммит с темой «Q30:», меняющий test_Q11/test_Q12 (без env — проверяются тема и пути)."""
    rev = Q30M._inv2_rev()
    if not os.environ.get("Q30_INV2_REV"):
        assert _git("log", "-1", "--format=%s", rev).strip().startswith("Q30:")
    touched = _git("show", "--name-only", "--format=", rev).split()
    assert {"tests/test_Q11.py", "tests/test_Q12.py"} & set(touched), touched
    print(f"\nINV2_REV={rev[:12]} touched={touched}")


def test_inv_3_minimal_diff_on_inv2_rev_is_one_line_per_file():
    """INV-3: на INV2_REV в test_Q11/test_Q12 ровно одна строка 3600 → 5400 относительно BASE."""
    Q30M.test_inv_2_minimal_diff_q11_q12()


def test_inv_3_detector_head_drift_is_red():
    """INV-3 детектор: BASE ↔ HEAD непусто (правка V6 в test_Q11 видна как лишнее отличие)."""
    probs = Q30M._inv2_problems(Q30M._test_sources(Q30M._base()), Q30M._test_sources("HEAD"), Q30M.Q11)
    print(f"\nBASE ↔ HEAD: {probs}")
    assert probs


def test_inv_3_detector_two_lines_changed_is_red():
    """INV-3 детектор: кроме замены 3600 → 5400 изменена вторая строка (число строк то же) → проверка краснеет."""
    base = Q30M._test_sources(Q30M._base())
    lines = base[Q30M.Q11].splitlines()
    t = next(i for i, ln in enumerate(lines) if "timeout=3600" in ln)
    other = next(i for i, ln in enumerate(lines) if i != t and ln.strip())
    lines[t] = lines[t].replace("timeout=3600", "timeout=5400", 1)
    lines[other] = lines[other] + "  # мутант"
    rev = dict(base)
    rev[Q30M.Q11] = "\n".join(lines) + "\n"
    probs = Q30M._inv2_problems(base, rev, Q30M.Q11)
    print(f"\nдве строки: {probs}")
    assert probs, "две изменённые строки не обнаружены"


def test_inv_3_detector_timeout_5000_instead_of_5400_is_red():
    """INV-3 детектор: замена 3600 → 5000 (не 5400) → проверка краснеет."""
    base = Q30M._test_sources(Q30M._base())
    rev = dict(base)
    rev[Q30M.Q12] = base[Q30M.Q12].replace("timeout=3600", "timeout=5000", 1)
    if rev[Q30M.Q12] == base[Q30M.Q12]:
        pytest.skip("в BASE test_Q12.py нет timeout=3600 для мутанта")
    assert Q30M._inv2_problems(base, rev, Q30M.Q12), "замена на 5000 не обнаружена"


# ---------------------------------------------------------------- INV-4, INV-5 (V6, цвет не зависит от порядка)

def _patch_probplot_color(monkeypatch, color):
    from scipy import stats
    orig = stats.probplot

    def painted(*args, **kwargs):
        res = orig(*args, **kwargs)
        kwargs["plot"].get_lines()[-1].set_color(color)
        return res

    monkeypatch.setattr(stats, "probplot", painted)


def test_inv_4_p1_fit_line_is_red_executed():
    """INV-4: основной тест V6 зелёный при умолчательных кодах matplotlib."""
    V6M.test_inv_4_p1_fit_line_is_red_executed()


def _seaborn_deep_check():
    """Эмуляция состояния полного набора (решение формана 2): после set_color_codes("deep") код 'r' равен
    красному палитры deep (seaborn.color_palette("deep")[3]); затем проверка цвета прямой. Коды восстанавливаются."""
    import matplotlib.colors as mc
    import seaborn
    conv = mc.colorConverter
    codes = "bgrcmyk"
    colors_before = {c: conv.colors[c] for c in codes}
    cache_before = dict(conv.cache)
    try:
        seaborn.set_color_codes("deep")
        deep_red = tuple(float(v) for v in seaborn.color_palette("deep")[3])
        assert tuple(float(v) for v in conv.colors["r"][:3]) == deep_red, "после set_color_codes код 'r' не красный deep"
        V6M._p1_probplot_fit_line_checks()
    finally:
        for c in codes:
            conv.colors[c] = colors_before[c]
        conv.cache.clear()
        conv.cache.update(cache_before)
    assert {c: conv.colors[c] for c in codes} == colors_before
    assert dict(conv.cache) == cache_before


def test_inv_4_p1_fit_line_red_under_seaborn_color_codes_and_state_restored():
    """INV-4: зелёный при seaborn.set_color_codes("deep"); после теста коды и кэш цвета совпадают со снимком."""
    _seaborn_deep_check()


@pytest.mark.parametrize("color", ["b", "C0"])
def test_inv_4_mutant_blue_fit_line_turns_main_test_red(monkeypatch, color):
    """INV-4/INV-5 детектор: прямая, перекрашенная в «b» или «C0», краснит основной тест."""
    _patch_probplot_color(monkeypatch, color)
    with pytest.raises(AssertionError):
        V6M.test_inv_4_p1_fit_line_is_red_executed()


@pytest.mark.parametrize("color", ["b", "C0"])
def test_inv_4_mutant_blue_under_seaborn_codes_is_red_and_state_restored(monkeypatch, color):
    """INV-4 детектор при seaborn-кодах: мутант краснит тест; глобальные коды после него восстановлены."""
    import matplotlib.colors as mc
    conv = mc.colorConverter
    codes = "bgrcmyk"
    colors_before = {c: conv.colors[c] for c in codes}
    cache_before = dict(conv.cache)
    _patch_probplot_color(monkeypatch, color)
    with pytest.raises(AssertionError):
        _seaborn_deep_check()
    assert {c: conv.colors[c] for c in codes} == colors_before
    assert dict(conv.cache) == cache_before


def test_inv_5_is_red_spec_contract():
    """INV-5: _is_red_spec('b') и 'C0' и '#c44e52' — не красные; 'r' — красная."""
    assert V6M._is_red_spec("b") is False
    assert V6M._is_red_spec("C0") is False
    assert V6M._is_red_spec("#c44e52") is False
    assert V6M._is_red_spec("r") is True
    assert V6M._is_red_spec((1, 0, 0)) is True
    assert V6M._is_red_spec((0, 0, 1)) is False


def test_inv_5_detector_via_set_color_blue_and_c0_are_not_red():
    """INV-5 детектор через fit.set_color: после probplot перекраска в «b»/«C0» даёт «не красная»."""
    import matplotlib.pyplot as plt
    import numpy as np
    from scipy import stats
    fig, ax = plt.subplots()
    try:
        x = np.random.default_rng(0).standard_normal(50)
        stats.probplot(x, dist="norm", plot=ax)
        fit = ax.get_lines()[-1]
        for bad in ("b", "C0"):
            fit.set_color(bad)
            assert V6M._is_red_spec(fit.get_color()) is False, bad
    finally:
        plt.close(fig)


# ---------------------------------------------------------------- INV-6 (границы коммита реализации)

def test_inv_6_impl_commit_is_v15_and_child_of_parent():
    """INV-6: коммит реализации имеет тему «V15:» и родителя PARENT."""
    assert _git("log", "-1", "--format=%s", IMPL).strip().startswith("V15:")
    assert _git("rev-parse", f"{IMPL}^").strip().startswith(PARENT)


def test_inv_6_impl_diff_within_whitelist():
    """INV-6: diff PARENT..IMPL — только белый список (критерий приёмки 5 спеки, буквально)."""
    names = _git("diff", "--name-only", PARENT, IMPL).split()
    outside = [n for n in names if not any(fnmatch.fnmatchcase(n, p) for p in WHITELIST)]
    print(f"\nдиф {PARENT}..{IMPL}: {names}\nвне белого списка: {outside}")
    assert not outside, outside


def _q15_subsection(text):
    lines = text.splitlines()
    start = next(i for i, ln in enumerate(lines) if ln.startswith("### Известное поведение"))
    end = next(i for i in range(start + 1, len(lines)) if lines[i].startswith("#"))
    return "\n".join(lines[start:end])


def test_inv_6_q15_subsection_of_readme_unchanged():
    """INV-6: подраздел «Известное поведение» (Q15) в tests/README.md на IMPL байт-в-байт равен PARENT."""
    before = _q15_subsection(_git("show", f"{PARENT}:{README}"))
    after = _q15_subsection(_git("show", f"{IMPL}:{README}"))
    assert after == before


def test_inv_6_exactly_one_history_line_v15_naming_three_tests():
    """INV-6: в README на IMPL ровно одна строка «- История правок: V15», в ней три теста."""
    lines = [ln for ln in _git("show", f"{IMPL}:{README}").splitlines() if ln.startswith("- История правок: V15")]
    assert len(lines) == 1, lines
    for name in ("test_inv_4_corpus_cells_are_interact_code_cells_at_head",
                 "test_inv_2_minimal_diff_q11_q12",
                 "test_inv_4_p1_fit_line_is_red_executed"):
        assert name in lines[0], name
