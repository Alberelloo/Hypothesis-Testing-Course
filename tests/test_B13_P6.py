"""Тесты задачи B13-P6 (семинар П6 «Байесовские AB тесты»).

Спека: specs/B13-P6.md, раздел «Инварианты для тестов» (INV-1…INV-6). Решения формана 1–2 (спека, конец файла):
- файл тестов — tests/test_B13_P6.py (не B13P6), отчёт — reports/tester-B13-P6.md;
- опора П6 — «13» (не «02, 13»); статус ✅ (принят форманом);
- учёт 24 занятия · 46.5 ч, 7 семинаров · 15 ч — через tests/hours_canon.py;
- белый список коммитов: папка П6, README курса, PLAN.md, hours_canon, NUMBERING, ADR 0004 и 0032,
  tests/README.md и не более 8 тестовых файлов часов/структуры (INV-6).
Отступления кодера (отчёт reports/coder-B13-P6.md), которые тест фиксирует как факт, а не как дефект:
- EARLY_DAYS = 1 (спека: 2; правило «Рисков» допускает 1–3; ADR 0032 D6);
- SEED = 3 (первое зерно, на котором C1–C6 выполняются при EARLY_DAYS = 1).

Не-slow: INV-1, INV-2, INV-3, INV-4, INV-6, ADR, учёт, детекторы test_B03.
Slow (запускаются один раз): INV-5 (исполнение копии ноутбука через nbclient, timeout 60 с на ячейку;
задания на заглушках) и подбор SEED (перебор зёрен 1…SEED).
Исполнение — во временной копии папки П6, без записи в репозиторий.
"""
import ast
import importlib.util
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import integrate, stats
from scipy.special import betaln

sys.dont_write_bytecode = True  # импорт генератора не пишет __pycache__ в репозиторий

ROOT = Path(__file__).resolve().parents[1]
TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
import hours_canon  # noqa: E402
import numcheck  # noqa: E402

P6 = ROOT / "1. Дизайн и анализ экспериментов" / "П6. Байесовские AB тесты"
README = P6 / "README.md"
NB = P6 / "practice.ipynb"
DATA = P6 / "data"
GEN = DATA / "generate_data.py"
CSV_NAMES = ["users.csv", "plan.csv", "second_run.csv", "truth.csv"]
COURSE_README = ROOT / "1. Дизайн и анализ экспериментов" / "README.md"
PLAN = ROOT / "PLAN.md"
ADR32 = ROOT / "docs" / "decisions" / "0032-b13-p6-bayes-seminar.md"
ADR4 = ROOT / "docs" / "decisions" / "0004-learning-order.md"
ADR31 = ROOT / "docs" / "decisions" / "0031-p5-p6-seminar-generators.md"
TESTS_README = TESTS / "README.md"
TEST_B03 = TESTS / "test_B03.py"
COMMIT_P6 = "4eb333f"       # коммит семинара (спека: «коммит B13-P6»)
COMMIT_REPORT = "1b5f629"   # коммит отчёта кодера (тоже «B13-P6:»)

PASSPORT_PREFIX = "> **Курс:** Дизайн и анализ экспериментов · **Тип:** семинар · **Время:** 1.5 ч · **Опирается на:** 13 · **Статус:** "
HEADINGS = [
    "## Подготовка", "## 1. План до данных", "## 2. Апостериорная конверсия",
    "## 3. P(B > A): точно и Монте-Карло", "## 4. Чувствительность к априору", "## 5. P(B > A) и p-value",
    "## 6. Ожидаемые потери в рублях", "## Проверьте себя", "## 7. Письменный вывод", "## Итоги",
    "## Дополнительные задания (вне 90 минут)",
]
PLAN_TABLE = {"Подготовка": 5, "1. План до данных": 7, "2. Апостериорная конверсия": 12,
              "3. P(B > A): точно и Монте-Карло": 15, "4. Чувствительность к априору": 15,
              "5. P(B > A) и p-value": 13, "6. Ожидаемые потери в рублях": 12,
              "Проверьте себя": 5, "7. Письменный вывод": 6}
CHECK_CELLS_EXPECTED = 7       # «# Проверка»: 6 заданий с assert + доп. задание
SEED_CHECKED_MAX = 3           # SEED генератора (ADR 0032 D6)
EXEMPT_PLAN = {5000.0, 1500.0, 200000.0, 1.0, 4.0, 96.0, 75.0, 2925.0}  # plan.csv и параметры приоров (INV-2)
NOT_CHECKED_SECTIONS = {"Проверьте себя"}  # дистракторы: «2.551%», «0.02551% конверсии» — намеренно неверны


# ---------------------------------------------------------------- общие помощники
def _git(*args):
    proc = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                          stdin=subprocess.DEVNULL, timeout=120)
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


def _base():
    """Родитель первого коммита «B13-P6:» (4eb333f^)."""
    return _git("rev-parse", f"{COMMIT_P6}^").strip()


def _src(cell):
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def _out_text(cell):
    parts = []
    for o in cell.get("outputs", []) or []:
        t = o.get("output_type")
        if t == "stream":
            parts.append("".join(o.get("text", "")) if isinstance(o.get("text"), list) else o.get("text", ""))
        elif t in ("execute_result", "display_data"):
            tp = (o.get("data") or {}).get("text/plain", "")
            parts.append("".join(tp) if isinstance(tp, list) else tp)
    return "\n".join(parts)


def _cells(path=NB):
    return json.loads(path.read_text(encoding="utf-8"))["cells"]


def _sections(cells):
    """Имя раздела (текст после «## ») -> список индексов ячеек; ячейка относится к последнему заголовку «## »."""
    cur, out = "Преамбула", {}
    for i, c in enumerate(cells):
        if c["cell_type"] == "markdown":
            for line in _src(c).splitlines():
                if line.startswith("## ") and not line.startswith("### "):
                    cur = line[3:].strip()
                    break
        out.setdefault(cur, []).append(i)
    return out


def _code_in(cells, names):
    sec = _sections(cells)
    return [cells[i] for n in names for i in sec.get(n, []) if cells[i]["cell_type"] == "code"]


def _gen():
    spec = importlib.util.spec_from_file_location("gen_p6_test", GEN)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _plan():
    return pd.read_csv(DATA / "plan.csv")


def _pv():
    return _plan().set_index("parameter")["value"]


def _users():
    return pd.read_csv(DATA / "users.csv")


def _counts(users, max_day):
    """Независимый подсчёт: {группа: (x, n)} по первым max_day дням (ENV-37: дата вместо day)."""
    last = (pd.Timestamp(users["date"].min()) + pd.Timedelta(days=max_day - 1)).strftime("%Y-%m-%d")
    u = users[users["date"] <= last]
    return {v: (int(u.loc[u.group == v, "converted"].sum()), int((u.group == v).sum())) for v in ["A", "B"]}


def _post(x, n, a, b):
    return a + x, b + n - x


def _p_quad(pa, pb):
    """P(θ_B > θ_A) = ∫ f_B F_A на окне ±12 sd вокруг среднего B (вне окна плотность B неотличима от 0)."""
    A, B = stats.beta(*pa), stats.beta(*pb)
    m, s = B.mean(), B.std()
    lo, hi = max(0.0, m - 12 * s), min(1.0, m + 12 * s)
    pts = [p for p in (m - 3 * s, m, m + 3 * s) if lo < p < hi]
    v, _ = integrate.quad(lambda y: B.pdf(y) * A.cdf(y), lo, hi, points=pts or None, limit=500)
    return v


def _p_miller(pa, pb):
    """Формула Эвана Миллера для целого первого параметра b-апостериора (целые a_B = pb[0])."""
    (a_a, b_a), (a_b, b_b) = pa, pb
    assert float(a_b).is_integer(), "формула Миллера требует целого первого параметра B"
    i = np.arange(int(a_b))
    t = betaln(a_a + i, b_a + b_b) - np.log(b_b + i) - betaln(1 + i, b_b) - betaln(a_a, b_a)
    return float(np.exp(t).sum())


def _loss_quad(pa, pb):
    """L(B) = E[(θ_A − θ_B)^+] = ∫ f_A(t) [t F_B(t) − m_B F_{Beta(a_B+1, b_B)}(t)] dt — иная форма, чем в ноутбуке."""
    A, B = stats.beta(*pa), stats.beta(*pb)
    B1 = stats.beta(pb[0] + 1, pb[1])
    m_b = pb[0] / (pb[0] + pb[1])
    m, s = A.mean(), A.std()
    lo, hi = max(0.0, m - 12 * s), min(1.0, m + 12 * s)
    pts = [p for p in (m - 3 * s, m, m + 3 * s) if lo < p < hi]
    v, _ = integrate.quad(lambda t: A.pdf(t) * (t * B.cdf(t) - m_b * B1.cdf(t)), lo, hi, points=pts or None,
                          limit=500)
    return v


def _welch(a, b, level=0.95):
    """Интервал Уэлча для mean(b) − mean(a) по формулам Уэлча–Саттертуэйта (без scipy.ttest_ind)."""
    na, nb = len(a), len(b)
    va, vb = a.var(ddof=1) / na, b.var(ddof=1) / nb
    df = (va + vb) ** 2 / (va ** 2 / (na - 1) + vb ** 2 / (nb - 1))
    d = b.mean() - a.mean()
    t = stats.t.ppf(0.5 + level / 2, df)
    se = math.sqrt(va + vb)
    return d, d - t * se, d + t * se


def _z_pooled(xa, na, xb, nb):
    p = (xa + xb) / (na + nb)
    z = (xb / nb - xa / na) / math.sqrt(p * (1 - p) * (1 / na + 1 / nb))
    return z, stats.norm.sf(z), 2 * stats.norm.sf(abs(z))


def _md_tokens(text):
    """Числа из markdown: десятичные (с e-показателем), денежные суммы и целые ≥ 4 знаков.
    Возвращает список строк-токенов (пробелы в тысячах удалены)."""
    out = []
    for m in re.finditer(r"(?<![\w.])-?\d+\.\d+(?:e-?\d+)?(?![\w])", text):
        out.append(m.group(0))
    for m in re.finditer(r"(?<![\w.])(\d{1,3}(?:[   ]\d{3})+|\d+)\s?₽", text):
        out.append(re.sub(r"[   ]", "", m.group(1)))
    for m in re.finditer(r"(?<![\w.])\d{4,}(?![\w.])", text):
        out.append(m.group(0))
    return out


def _md_text(cell):
    return _src(cell)


def _is_exempt(tok):
    try:
        v = float(tok)
    except ValueError:
        return False
    return v in EXEMPT_PLAN


# ================================================================ INV-1: структура и паспорт
def test_inv_1_folder_contains_exactly_expected_files():
    """INV-1: папка П6 существует; в ней ровно README.md, practice.ipynb и data/ с 5 файлами (без кэша Python)."""
    assert P6.is_dir(), P6
    names = {p.name for p in P6.iterdir() if p.name != "__pycache__"}
    assert names == {"README.md", "practice.ipynb", "data"}, names
    data = {p.name for p in DATA.iterdir() if p.name != "__pycache__"}
    assert data == {"generate_data.py", "manifest.json", *CSV_NAMES}, data


def test_inv_1_readme_h1_and_passport_equals_notebook_cell0():
    """INV-1: H1 README «# П6. Байесовские AB тесты»; паспорт — та же строка, что в cells[0] ноутбука:
    «Тип: семинар», «Время: 1.5 ч», «Опирается на: 13» (решение формана 2), «Статус: ✅».
    ENV-60: из README паспорт убран (канон — PLAN.md I.П6); строка шапки ноутбука сверяется с PLAN.md
    здесь. Детектор возврата паспорта в README — красный."""
    lines = README.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "# П6. Байесовские AB тесты", lines[0]
    passports = [ln for ln in lines if ln.startswith("> **Курс:**")]
    assert passports == [], f"паспорт вернулся в README П6 (ENV-60): {passports}"
    for mark in ("**Курс:**", "**Время:**", "**Опирается на:**", "**Статус:**"):
        assert mark not in "\n".join(lines), f"в README П6 осталось «{mark}»"
    c0 = _src(_cells()[0]).splitlines()
    assert c0[0] == "# П6. Байесовские AB тесты", c0[0]
    pl = [ln for ln in c0 if ln.startswith("> **Курс:**")]
    assert len(pl) == 1, pl
    pl = pl[0]
    assert pl.startswith(PASSPORT_PREFIX) and pl.endswith("✅ готово"), pl
    rows = [ln for ln in PLAN.read_text(encoding="utf-8").splitlines() if ln.startswith("| I.П6 |")]
    assert len(rows) == 1, rows
    cells = [c.strip() for c in rows[0].strip().strip("|").split("|")]
    deps = ", ".join(x.strip()[2:] for x in cells[4].split(","))
    assert f"**Время:** {cells[3]} ч · **Опирается на:** {deps} · " in pl, (cells, pl)
    assert cells[-1] == "✅" and "**Статус:** ✅" in pl, (cells[-1], pl)


def test_inv_1_readme_sections_present():
    """INV-1: README содержит разделы Обзор, Цели занятия, Пререквизиты, Материалы, Источники; ссылок на папки
    лекций нет (ADR 0002: «см. занятие 13» текстом); названы три источника спеки."""
    text = README.read_text(encoding="utf-8")
    for h in ["## Обзор", "## Цели занятия", "## Пререквизиты", "## Материалы", "## Источники"]:
        assert h in text, h
    # ADR 0002: ссылка на лекцию — текстом, без ссылки на папку; буквальная фраза «см. занятие 13» в README не нужна
    assert re.search(r"занятие 13", text, re.I), "нет текстовой ссылки на занятие 13"
    assert not re.search(r"\]\(\.\./", text), "ссылка на папку лекции (ADR 0002)"
    for src in ["Miller", "Gelman", "Stucchio"]:
        assert src in text, src


def test_inv_1_notebook_headings_in_order_with_prefix_compare():
    """INV-1: заголовки «## » markdown-ячеек в порядке спеки (сравнение префиксом строки)."""
    heads = [ln for c in _cells() if c["cell_type"] == "markdown" for ln in _src(c).splitlines()
             if ln.startswith("## ") and not ln.startswith("### ")]
    assert len(heads) == len(HEADINGS), heads
    for got, want in zip(heads, HEADINGS):
        assert got.startswith(want), (got, want)


def test_inv_1_plan_table_minutes_are_integers_and_sum_90():
    """INV-1: таблица «План занятия» в «Подготовке» — `| Блок | Минуты |`, целые минуты, строки совпадают со спекой,
    сумма 90."""
    cells = _cells()
    prep = _src(cells[1])
    rows = [ln for ln in prep.splitlines() if ln.startswith("|") and "---" not in ln][1:]
    parsed = {}
    for r in rows:
        cols = [c.strip() for c in r.strip("|").split("|")]
        parsed[cols[0]] = cols[1]
    assert set(parsed) == set(PLAN_TABLE), sorted(parsed)
    for k, v in parsed.items():
        assert re.fullmatch(r"\d+", v), (k, v)
    assert {k: int(v) for k, v in parsed.items()} == PLAN_TABLE
    assert sum(int(v) for v in parsed.values()) == 90


def test_inv_1_solution_cells_form_hidden_followed_by_check_with_assert():
    """INV-1: ячеек «# @title Решение» ≥ 6; у каждой cellView == form и source_hidden True; сразу за ней ячейка
    «# Проверка» с assert."""
    cells = _cells()
    sol = [i for i, c in enumerate(cells) if c["cell_type"] == "code" and _src(c).startswith("# @title Решение")]
    assert len(sol) >= 6, len(sol)
    for i in sol:
        md = cells[i]["metadata"]
        assert md.get("cellView") == "form", (i, md.get("cellView"))
        assert md.get("jupyter", {}).get("source_hidden") is True, (i, md.get("jupyter"))
        nxt = cells[i + 1]
        assert nxt["cell_type"] == "code" and _src(nxt).startswith("# Проверка"), i
        assert "assert " in _src(nxt), f"в «Проверке» после решения {i} нет assert"
    checks = [i for i, c in enumerate(cells) if c["cell_type"] == "code" and _src(c).startswith("# Проверка")]
    assert len(checks) == CHECK_CELLS_EXPECTED, checks


def test_inv_1_details_after_check_cells_is_strict():
    """INV-1 (строго, как в спеке: «После каждой `# Проверка` — markdown `<details><summary>Разбор</summary>`»):
    сразу за каждой «# Проверка» стоит markdown-ячейка с «Разбор» в <details>."""
    cells = _cells()
    checks = [i for i, c in enumerate(cells) if c["cell_type"] == "code" and _src(c).startswith("# Проверка")]
    bad = []
    for i in checks:
        nxt = cells[i + 1]
        ok = nxt["cell_type"] == "markdown" and "<details>" in _src(nxt) and "Разбор" in _src(nxt)
        if not ok:
            bad.append((i, nxt["cell_type"], _src(nxt)[:40].replace("\n", " ")))
    assert not bad, f"после «# Проверка» не сразу «Разбор»: {bad}"


def test_inv_1_details_after_check_cells_before_next_task_lenient():
    """INV-1 (мягко, для сравнения): за каждой «# Проверка» до следующего «### Задание» или «## » есть «Разбор»."""
    cells = _cells()
    checks = [i for i, c in enumerate(cells) if c["cell_type"] == "code" and _src(c).startswith("# Проверка")]
    for i in checks:
        found = False
        for j in range(i + 1, len(cells)):
            c = cells[j]
            if c["cell_type"] == "markdown":
                s = _src(c)
                if "<details>" in s and "Разбор" in s:
                    found = True
                    break
                if s.startswith("### Задание") or s.startswith("## "):
                    break
        assert found, f"нет «Разбор» после проверки {i}"


def test_inv_1_proverte_sebya_has_4plus_details():
    """INV-1: раздел «Проверьте себя» — ≥ 4 <details> (фактически 5 вопросов A–D с ответом)."""
    cells = _cells()
    idx = _sections(cells)["Проверьте себя"]
    n = sum(_src(cells[i]).count("<details>") for i in idx)
    assert n >= 4, n


def test_inv_1_rubric_five_criteria_one_key_scale_0_1_2_and_etalon():
    """INV-1: «## 7» содержит «### Рубрика» — таблица 5 критериев, столбцы «0», «1», «2», ровно один «(ключевой)»
    (первый критерий); «### Эталон» с <details>; «Как эталон набирает 10 из 10» есть."""
    cells = _cells()
    sec = _sections(cells)["7. Письменный вывод"]
    text = "\n".join(_src(cells[i]) for i in sec if cells[i]["cell_type"] == "markdown")
    assert "### Рубрика" in text and "### Эталон" in text and "Как эталон набирает 10 из 10" in text
    tab = [ln for ln in text.splitlines() if ln.startswith("|")]
    head = [c.strip() for c in tab[0].strip("|").split("|")]
    assert head[0] == "Критерий" and head[1:] == ["0 — не достигнут", "1 — частично", "2 — достигнут"], head
    body = tab[2:]
    assert len(body) == 5, f"строк критериев: {len(body)}"
    keys = [r for r in body if "(ключевой)" in r]
    assert len(keys) == 1 and body[0] == keys[0], keys
    etalon = [i for i in sec if "### Эталон" in _src(cells[i])]
    assert etalon and "<details>" in _src(cells[etalon[0]]), "эталон не в <details>"


def test_inv_1_no_pymc_arviz_alpha_beta_parametrization():
    """INV-1: нет pymc/arviz (ни в коде, ни в тексте ноутбука), нет α/β как параметров приора (Beta(α / Beta(\\alpha)."""
    cells = _cells()
    text = "\n".join(_src(c) for c in cells) + "\n" + README.read_text(encoding="utf-8")
    low = text.lower()
    assert "pymc" not in low and "arviz" not in low
    assert not re.search(r"Beta\(\s*(α|\\alpha)", text), "параметр приора назван α"
    for c in cells:
        if c["cell_type"] == "code":
            assert not re.search(r"^\s*(import|from)\s+(pymc|arviz)", _src(c), re.M)


def test_inv_1_code_imports_whitelist():
    """INV-1: импорты кода ноутбука и генератора — только numpy, pandas, scipy, matplotlib и стандартная библиотека."""
    allowed = {"numpy", "pandas", "scipy", "matplotlib", "pathlib", "urllib", "argparse", "math", "io", "json",
               "sys", "datetime", "schema", "schema_convert"}   # ENV-37 §E: манифест через env/schema, дата дня
    sources = [_src(c) for c in _cells() if c["cell_type"] == "code"] + [GEN.read_text(encoding="utf-8")]
    for s in sources:
        for m in re.finditer(r"^\s*(?:from|import)\s+([\w.]+)", s, re.M):
            assert m.group(1).split(".")[0] in allowed, m.group(0)


def test_inv_1_readme_goals_equal_notebook_goals():
    """INV-1: цели README (≤ 2) совпадают с целями шапки ноутбука (после нормализации пробелов и маркеров)."""
    def norm(s):
        return re.sub(r"\s+", " ", re.sub(r"^\s*(?:[-*]|\d+\.)\s*", "", s)).strip()
    r_lines = README.read_text(encoding="utf-8").splitlines()
    i = r_lines.index("## Цели занятия")
    goals_r = []
    for ln in r_lines[i + 1:]:
        if ln.startswith("## "):
            break
        if ln.strip():
            goals_r.append(norm(ln))
    c0 = _src(_cells()[0]).splitlines()
    j = next(k for k, ln in enumerate(c0) if ln.startswith("**Цели**"))
    goals_nb = []
    for ln in c0[j + 1:]:
        if re.match(r"^\d+\.", ln):
            goals_nb.append(norm(ln))
        elif ln.strip() == "" and goals_nb:
            break
    assert 1 <= len(goals_r) <= 2, goals_r
    assert set(goals_r) == set(goals_nb), (goals_r, goals_nb)


def test_inv_1_no_warmup_bank_and_no_extra_folder_bank():
    """INV-1: блока «Разминка» нет (заменён «Проверьте себя»), папки bank/ в П6 нет."""
    cells = _cells()
    assert not any(_src(c).startswith("## Разминка") for c in cells if c["cell_type"] == "markdown")
    assert not (P6 / "bank").exists()


def test_inv_1_seven_tasks_six_with_assert_plus_written():
    """INV-1: «### Задание» 1–7 (шесть с assert-проверкой, седьмое письменное), доп. задание отдельно."""
    cells = _cells()
    tasks = [ln for c in cells if c["cell_type"] == "markdown" for ln in _src(c).splitlines()
             if re.match(r"^### Задание \d\.", ln)]
    assert len(tasks) == 7, tasks


# ================================================================ INV-2: числа markdown против выводов (по значению)
def _pool_and_tokens():
    cells = _cells()
    sec = _sections(cells)
    pool_names = ["Подготовка"] + [n for n in sec if re.match(r"^[1-7]\. ", n)] + ["Проверьте себя"]
    pool_names = [n for n in pool_names if n not in NOT_CHECKED_SECTIONS]
    pool = _code_in(cells, pool_names)
    md_names = [n for n in sec if re.match(r"^[2-7]\. ", n) or n == "Итоги"]
    items = []
    for n in md_names:
        for i in sec[n]:
            if cells[i]["cell_type"] == "markdown":
                for t in _md_tokens(_md_text(cells[i])):
                    items.append((n, i, t))
    return cells, sec, pool, items


def test_inv_2_markdown_numbers_confirmed_by_outputs_by_value():
    """INV-2: десятичные числа, денежные суммы и целые ≥ 4 знаков из markdown разделов 2–7 и «Итоги» подтверждаются
    выводами ячеек разделов 1–7 по значению (tests/numcheck.py, допуск половины последнего знака); значения
    из plan.csv и параметров приоров не сверяются (кроме как знаки в тексте)."""
    cells, sec, pool, items = _pool_and_tokens()
    assert pool, "нет code-ячеек разделов 1–7 для сверки"
    assert items, "в markdown разделов 2–7 не найдено ни одного числа"
    unconf = sorted({t for _, _, t in items
                     if not _is_exempt(t.replace(" ", "")) and not numcheck.confirm(t, pool, ("id", "neg"))})
    assert not unconf, f"числа markdown без подтверждения в выводах: {unconf}"


def test_inv_2_code_cells_sections_1_to_7_have_outputs():
    """INV-2: у code-ячеек разделов 1–7 есть вывод (пустых outputs нет)."""
    cells = _cells()
    sec = _sections(cells)
    empty = []
    for n in sec:
        if not re.match(r"^[1-7]\. ", n):
            continue
        for i in sec[n]:
            c = cells[i]
            if c["cell_type"] == "code" and not c.get("outputs"):
                empty.append(i)
    assert not empty, f"code-ячейки без вывода: {empty}"


def test_inv_2_numcheck_detects_a_wrong_number():
    """INV-2 (защита детектора): неверное число не проходит сверку (например, 0.9147 против 0.9148)."""
    cells, sec, pool, _ = _pool_and_tokens()
    assert numcheck.confirm("0.9147", pool, ("id",))
    assert not numcheck.confirm("0.9148", pool, ("id",))
    assert not numcheck.confirm("1169", pool, ("id",))


# ================================================================ INV-3: данные и генератор (быстрый)
@pytest.fixture(scope="module")
def gen_mod():
    return _gen()


@pytest.fixture(scope="module")
def gen_run(gen_mod):
    return gen_mod.generate()


def test_inv_3_generate_twice_equal(gen_mod):
    """INV-3: generate() дважды даёт равные DataFrame (users, plan, second_run, truth)."""
    a = gen_mod.generate()
    b = gen_mod.generate()
    for x, y in zip(a, b):
        pd.testing.assert_frame_equal(x, y)


def test_inv_3_generate_equals_committed_csv(gen_run):
    """INV-3: DataFrame из generate() равны закоммиченным csv (assert_frame_equal)."""
    users, plan, second_run, truth = gen_run
    for df, name in zip([users, plan, second_run, truth], CSV_NAMES):
        ref = pd.read_csv(DATA / name)
        pd.testing.assert_frame_equal(df.reset_index(drop=True), ref, check_dtype=True)


def test_inv_3_check_scenario_passes_and_scenario_constants(gen_mod, gen_run):
    """INV-3: check_scenario (C1–C6) не падает; константы сценария: θ_A = 0.040, θ_B = 0.046, 2000/день, 14 дней,
    V = 1500, N_h = 200 000, ε₽ = 5000; SEED = 3, EARLY_DAYS = 1 (отступления кодера, ADR 0032 D6)."""
    assert gen_mod.THETA_A == 0.040 and gen_mod.THETA_B == 0.046
    assert gen_mod.USERS_PER_DAY == 2000 and gen_mod.DAYS == 14
    assert gen_mod.V_RUB == 1500 and gen_mod.N_H == 200_000 and gen_mod.EPS_RUB == 5_000
    assert gen_mod.SEED == SEED_CHECKED_MAX and gen_mod.EARLY_DAYS == 1
    res = gen_mod.check_scenario(*gen_run)
    assert res["p_final_flat"] > 0.99 and res["loss_rub_final_flat"] < 5000


def test_inv_3_truth_has_seven_parameters_and_matches_constants(gen_mod):
    """INV-3: truth.csv полон (theta_A, theta_B, theta2_A, theta2_B, V2_A, V2_B, V_rub); theta_A/theta_B = константы."""
    truth = pd.read_csv(DATA / "truth.csv").set_index("key")["value"]
    assert list(truth.index) == ["theta_A", "theta_B", "theta2_A", "theta2_B", "V2_A", "V2_B", "V_rub", "start_date"]
    assert float(truth["theta_A"]) == gen_mod.THETA_A and float(truth["theta_B"]) == gen_mod.THETA_B
    assert truth["V2_A"] != truth["V2_B"], "в ключе V второго запуска различаются (P6-T4)"


def test_inv_3_plan_fixed_before_day_one():
    """INV-3: plan.csv.fixed_on раньше даты дня 1 (START_DATE генератора); в plan.csv ровно 9 параметров спеки."""
    gen = _gen()
    plan = _plan()
    assert set(plan["parameter"]) == {"eps_rub", "V_rub", "N_h", "prior_flat_a", "prior_flat_b",
                                      "prior_weak_a", "prior_weak_b", "prior_strong_a", "prior_strong_b"}
    fixed = pd.to_datetime(plan["fixed_on"]).max()
    assert fixed < pd.Timestamp(gen.START_DATE), (fixed, gen.START_DATE)


def test_inv_3_csv_structure_and_repro_bytes(tmp_path):
    """INV-3: csv — заявленные столбцы; повторный main() во временную папку даёт побайтно те же csv."""
    users, plan, second, truth = _users(), _plan(), pd.read_csv(DATA / "second_run.csv"), pd.read_csv(DATA / "truth.csv")
    assert list(users.columns) == ["user_id", "group", "date", "converted"]
    assert list(plan.columns) == ["parameter", "value", "unit", "fixed_on"]
    assert list(second.columns) == ["user_id", "group", "converted", "revenue_rub", "date"]
    assert list(truth.columns) == ["scope", "key", "value", "kind", "unit"]
    assert set(users["group"]) == {"A", "B"}
    dates = pd.to_datetime(users["date"])
    assert dates.min() == pd.Timestamp(_gen().START_DATE) and (dates.max() - dates.min()).days == 13
    assert (second.loc[second["converted"] == 0, "revenue_rub"] == 0).all()
    gen = _gen()
    gen.main(tmp_path)
    for name in CSV_NAMES:
        assert (tmp_path / name).read_bytes() == (DATA / name).read_bytes(), name


@pytest.mark.slow
def test_inv_3_seed_selection_claim_slow():
    """INV-3 (slow, один раз): при EARLY_DAYS = 1 зёрна 1…SEED − 1 не проходят C1–C6, SEED — проходит (ADR 0032 D6)."""
    gen = _gen()
    failed = []
    for s in range(1, SEED_CHECKED_MAX + 1):
        u, p, sec, t = gen.generate(seed=s)
        try:
            gen.check_scenario(u, p, sec, t)
            ok = True
        except AssertionError:
            ok = False
        failed.append((s, ok))
    assert failed[-1] == (SEED_CHECKED_MAX, True), failed
    assert all(not ok for s, ok in failed[:-1]), failed


# ================================================================ INV-4: независимая сверка чисел
def _sec_code_outputs(cells, sec_prefix):
    sec = _sections(cells)
    name = next(n for n in sec if n.startswith(sec_prefix))
    return [cells[i] for i in sec[name] if cells[i]["cell_type"] == "code"]


def _has(cell, token):
    return numcheck.confirm(token, [cell], ("id", "neg"))


def test_inv_4_posteriors_and_intervals_match_outputs_section2():
    """INV-4: апостериоры Beta(a + x, b + n − x) на раннем и итоговом срезах (приор flat), среднее, sd, 95% интервал
    (stats.beta.ppf) — совпадают с выводами ячеек раздела 2 по значению (2 знака после запятой по форматам ноутбука)."""
    cells = _cells()
    cells2 = _sec_code_outputs(cells, "2. ")
    users = _users()
    gen_early, gen_final = 1, 14
    for max_day in [gen_early, gen_final]:
        c = _counts(users, max_day)
        for v in ["A", "B"]:
            a, b = _post(*c[v], 1, 1)
            d = stats.beta(a, b)
            mean, sd = d.mean(), d.std()
            lo, hi = d.ppf([0.025, 0.975])
            assert a + b == 2 + c[v][1]
            assert any(_has(cell, f"{mean:.5f}") for cell in cells2), (max_day, v, mean)
            assert any(_has(cell, f"{sd:.5f}") for cell in cells2), (max_day, v, sd)
            assert any(_has(cell, f"{lo:.5f}") for cell in cells2), (max_day, v, lo)
            assert any(_has(cell, f"{hi:.5f}") for cell in cells2), (max_day, v, hi)


def test_inv_4_p_b_gt_a_quad_and_miller_against_outputs_section3():
    """INV-4: P(B > A) — квадратура (окно ±12 sd вокруг среднего B) и формула Миллера совпадают до 1e-6;
    значения 0.9147 (ранний) и 0.9931 (итоговый) есть в выводах раздела 3 по значению."""
    cells3 = _sec_code_outputs(_cells(), "3. ")
    users = _users()
    res = {}
    for name, max_day in [("ранний", 1), ("итоговый", 14)]:
        c = _counts(users, max_day)
        pa, pb = _post(*c["A"], 1, 1), _post(*c["B"], 1, 1)
        q, mil = _p_quad(pa, pb), _p_miller(pa, pb)
        assert abs(q - mil) <= 1e-6, (name, q, mil)
        res[name] = q
        assert any(_has(cell, f"{q:.4f}") for cell in cells3), (name, q)
    assert res["ранний"] < res["итоговый"]


def test_inv_4_mc_within_four_mcse_against_outputs_section3():
    """INV-4: печатаемые в разделе 3 «МК» и MCSE согласуются с точным P(B > A): |МК − точно| ≤ 4·MCSE + 1/S."""
    cells3 = _sec_code_outputs(_cells(), "3. ")
    text = "\n".join(_out_text(c) for c in cells3)
    users = _users()
    for name, max_day in [("ранний", 1), ("итоговый", 14)]:
        c = _counts(users, max_day)
        pa, pb = _post(*c["A"], 1, 1), _post(*c["B"], 1, 1)
        exact = _p_quad(pa, pb)
        m = re.search(rf"{name}: P\(B > A\) точно = ([\d.]+).*?МК = ([\d.]+) \(MCSE ([\d.e-]+)", text, re.S)
        assert m, name
        mc, mcse = float(m.group(2)), float(m.group(3))
        assert abs(mc - exact) <= 4 * mcse + 1 / 200_000, (name, mc, exact, mcse)


def test_inv_4_expected_loss_exact_and_rubles_and_decision_against_outputs_section6():
    """INV-4: L(B) точно (иная форма интеграла) совпадает с выводами раздела 6 по значению (3 знака мантиссы);
    L₽ = L·V·N_h; решение L₽ < ε₽ на раннем срезе — «не запускаем», на итоговом — «запускаем B»."""
    cells6 = _sec_code_outputs(_cells(), "6. ")
    pv = _pv()
    eps, V, N_H = float(pv["eps_rub"]), float(pv["V_rub"]), float(pv["N_h"])
    users = _users()
    text = "\n".join(_out_text(c) for c in cells6)
    for name, max_day in [("ранний", 1), ("итоговый", 14)]:
        c = _counts(users, max_day)
        pa, pb = _post(*c["A"], 1, 1), _post(*c["B"], 1, 1)
        L = _loss_quad(pa, pb)
        assert L >= 0
        assert any(_has(cell, f"{L:.3e}") for cell in cells6), (name, L)
        rub = L * V * N_H
        assert any(_has(cell, f"{rub:.0f}") for cell in cells6), (name, rub)
        line = next(ln for ln in text.splitlines() if ln.startswith(name + ":"))
        if L * V * N_H < eps:
            assert "-> запускаем B" in line, line
        else:
            assert "-> B не запускаем" in line, line


def test_inv_4_sensitivity_table_against_outputs_section4():
    """INV-4: P(B > A) при трёх приорах плана (flat, weak, strong) и обоих срезах — точно и по значению совпадает
    с выводами раздела 4; решение по L₽ одно и то же на каждом срезе (как в тексте ноутбука)."""
    cells4 = _sec_code_outputs(_cells(), "4. ")
    cells6 = _sec_code_outputs(_cells(), "6. ")
    users = _users()
    priors = {"flat": (1, 1), "weak": (4, 96), "strong": (75, 2925)}
    pv = _pv()
    eps, V, N_H = float(pv["eps_rub"]), float(pv["V_rub"]), float(pv["N_h"])
    decisions = {}
    for name, max_day in [("ранний", 1), ("итоговый", 14)]:
        c = _counts(users, max_day)
        dec = []
        for prior, (a, b) in priors.items():
            pa, pb = _post(*c["A"], a, b), _post(*c["B"], a, b)
            p = _p_quad(pa, pb)
            assert any(_has(cell, f"{p:.4f}") for cell in cells4), (name, prior, p)
            L = _loss_quad(pa, pb) * V * N_H
            dec.append(L < eps)
        decisions[name] = dec
    for name in decisions:
        assert len(set(decisions[name])) == 1, (name, decisions[name])
    assert decisions["ранний"] == [False, False, False]
    assert decisions["итоговый"] == [True, True, True]
    assert any(_has(cell, "76531") for cell in cells6)


def test_inv_4_z_test_and_p_value_against_outputs_section5():
    """INV-4: z-тест с объединённой дисперсией (p_one, p_two) и |P(B > A) − (1 − p_one)| на итоговом срезе < 0.01 (C4),
    значения 0.0069 и 0.0138 есть в выводах (раздел 5 / «Сводка»)."""
    users = _users()
    c = _counts(users, 14)
    z, p_one, p_two = _z_pooled(*c["A"], *c["B"])
    pa, pb = _post(*c["A"], 1, 1), _post(*c["B"], 1, 1)
    p_bga = _p_quad(pa, pb)
    assert abs(p_bga - (1 - p_one)) < 0.01, (p_bga, p_one)
    cells_all = _code_in(_cells(), [n for n in _sections(_cells()) if re.match(r"^[5-7]\. ", n)])
    assert any(_has(cell, f"{p_one:.4f}") for cell in cells_all)
    assert any(_has(cell, f"{p_two:.4f}") for cell in cells_all)


def test_inv_4_c1_to_c3_scenario_conditions_recomputed():
    """INV-4: условия C1–C3 пересчитаны независимо: ранний срез flat — 0.90 ≤ P < 0.99 и L₽ > ε₽; итоговый flat —
    L₽ < ε₽ и P > 0.99; ранний: P(flat) − P(strong) ≥ 0.05; итоговый: |разность| < 0.02."""
    users = _users()
    pv = _pv()
    eps, V, N_H = float(pv["eps_rub"]), float(pv["V_rub"]), float(pv["N_h"])
    early, final = _counts(users, 1), _counts(users, 14)
    pe = _p_quad(_post(*early["A"], 1, 1), _post(*early["B"], 1, 1))
    pf = _p_quad(_post(*final["A"], 1, 1), _post(*final["B"], 1, 1))
    le = _loss_quad(_post(*early["A"], 1, 1), _post(*early["B"], 1, 1)) * V * N_H
    lf = _loss_quad(_post(*final["A"], 1, 1), _post(*final["B"], 1, 1)) * V * N_H
    assert 0.90 <= pe < 0.99 and le > eps, (pe, le)                       # C1
    assert lf < eps and pf > 0.99, (pf, lf)                               # C2
    se = _p_quad(_post(*early["A"], 75, 2925), _post(*early["B"], 75, 2925))
    sf = _p_quad(_post(*final["A"], 75, 2925), _post(*final["B"], 75, 2925))
    assert pe - se >= 0.05 and abs(pf - sf) < 0.02, (pe - se, pf - sf)     # C3


def test_inv_4_c4_c5_c6_recomputed():
    """INV-4: C4 (|P − (1 − p_one)| < 0.01, итоговый flat); C5 (интервал Уэлча для B − A по сумме оплаты не содержит 0);
    C6 (апостериорные средние в пределах 4 sd от θ_A, θ_B на итоговом срезе)."""
    users = _users()
    final = _counts(users, 14)
    _, p_one, _ = _z_pooled(*final["A"], *final["B"])
    pf = _p_quad(_post(*final["A"], 1, 1), _post(*final["B"], 1, 1))
    assert abs(pf - (1 - p_one)) < 0.01                                   # C4
    sr = pd.read_csv(DATA / "second_run.csv")
    paid = sr[sr["converted"] == 1]
    d, lo, hi = _welch(paid.loc[paid.group == "A", "revenue_rub"].to_numpy(float),
                       paid.loc[paid.group == "B", "revenue_rub"].to_numpy(float))
    assert not (lo <= 0 <= hi), (lo, hi)                                   # C5
    tv = pd.read_csv(DATA / "truth.csv").set_index("key")["value"].drop("start_date").astype(float)
    for v in ["A", "B"]:
        a, b = _post(*final[v], 1, 1)
        mean, sd = a / (a + b), math.sqrt(a * b / ((a + b) ** 2 * (a + b + 1)))
        assert abs(mean - tv[f"theta_{v}"]) <= 4 * sd, (v, mean, sd)      # C6


def test_inv_4_welch_interval_against_outputs_and_truth_direction():
    """INV-4: интервал Уэлча для B − A (доп. задание) совпадает с выводом ноутбука по значению (0.1 ₽),
    разность исключает 0, V2_A ≠ V2_B по ключу."""
    cells = _cells()
    cells_extra = _code_in(cells, [n for n in _sections(cells) if n.startswith("Дополнительные")])
    sr = pd.read_csv(DATA / "second_run.csv")
    paid = sr[sr["converted"] == 1]
    d, lo, hi = _welch(paid.loc[paid.group == "A", "revenue_rub"].to_numpy(float),
                       paid.loc[paid.group == "B", "revenue_rub"].to_numpy(float))
    assert any(_has(cell, f"{d:.1f}") for cell in cells_extra), d
    assert any(_has(cell, f"{lo:.1f}") for cell in cells_extra), lo
    assert any(_has(cell, f"{hi:.1f}") for cell in cells_extra), hi
    assert not (lo <= 0 <= hi)


# ================================================================ INV-5: исполняемость (slow, один раз)
def _copy_p6(dst):
    shutil.copytree(P6, dst, ignore=shutil.ignore_patterns("__pycache__"))
    return dst / "practice.ipynb"


RUNNER = r"""
import json, sys, time
from datetime import datetime
from pathlib import Path
import nbformat
from nbclient import NotebookClient

folder, out, mode = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
nb = nbformat.read(str(folder / "practice.ipynb"), as_version=4)
if mode == "stub":
    nb.cells = [c for c in nb.cells if "solution" not in c.get("metadata", {}).get("tags", [])]
t0 = time.time()
client = NotebookClient(nb, timeout=60, kernel_name="python3", allow_errors=True,
                        resources={"metadata": {"path": str(folder)}})
client.execute()
total = time.time() - t0
rows = []
for c in nb.cells:
    if c.cell_type != "code":
        continue
    ex = c.get("metadata", {}).get("execution", {}) or {}
    t_in, t_rep = ex.get("iopub.execute_input"), ex.get("shell.execute_reply")
    dur = None
    if t_in and t_rep:
        dur = (datetime.fromisoformat(t_rep.replace("Z", "+00:00")) - datetime.fromisoformat(t_in.replace("Z", "+00:00"))).total_seconds()
    outs = []
    for o in c.get("outputs", []):
        if o.get("output_type") == "stream":
            outs.append({"t": "stream", "text": "".join(o["text"]) if isinstance(o["text"], list) else o["text"]})
        elif o.get("output_type") in ("execute_result", "display_data"):
            tp = o.get("data", {}).get("text/plain", "")
            outs.append({"t": "text", "text": "".join(tp) if isinstance(tp, list) else tp})
        elif o.get("output_type") == "error":
            outs.append({"t": "error", "ename": o.get("ename"), "evalue": o.get("evalue")})
    rows.append({"src": "".join(c.source) if isinstance(c.source, list) else c.source, "dur": dur, "outs": outs})
out.write_text(json.dumps({"total": total, "cells": rows}, ensure_ascii=False), encoding="utf-8")
"""


def _run_nb(tmp_path, mode):
    folder = tmp_path / f"p6_{mode}"
    _copy_p6(folder)
    out = tmp_path / f"runs_{mode}.json"
    proc = subprocess.run([sys.executable, "-I", "-c", RUNNER, str(folder), str(out), mode],
                          capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=400)
    assert proc.returncode == 0, proc.stderr[-3000:]
    return json.loads(out.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def nb_full(tmp_path_factory):
    return _run_nb(tmp_path_factory.mktemp("p6full"), "full")


@pytest.fixture(scope="module")
def nb_stub(tmp_path_factory):
    return _run_nb(tmp_path_factory.mktemp("p6stub"), "stub")


@pytest.mark.slow
def test_inv_5_notebook_runs_without_errors_within_limits(nb_full):
    """INV-5: «Run all» в копии: нет ошибок; ни одна ячейка > 60 с; весь ноутбук < 180 с; сводка совпадает."""
    errs = [r["outs"] for r in nb_full["cells"] if any(o["t"] == "error" for o in r["outs"])]
    assert not errs, errs
    durs = [r["dur"] for r in nb_full["cells"] if r["dur"] is not None]
    assert durs, "нет времени исполнения ячеек"
    assert max(durs) < 60, max(durs)
    assert nb_full["total"] < 180, nb_full["total"]


def _stored_text(c):
    """Текст сохранённых выводов ячейки: stream и text/plain (без картинок)."""
    parts = []
    for o in c.get("outputs", []):
        if o.get("output_type") == "stream":
            t = o.get("text", "")
            parts.append("".join(t) if isinstance(t, list) else t)
        elif o.get("output_type") in ("execute_result", "display_data"):
            tp = (o.get("data") or {}).get("text/plain", "")
            parts.append("".join(tp) if isinstance(tp, list) else tp)
    return "".join(parts)


@pytest.mark.slow
def test_inv_5_rerun_outputs_equal_committed_outputs(nb_full):
    """INV-5: текст выводов (stream/text/plain) перезапуска совпадает с выводами в файле по всем code-ячейкам;
    вывод «# Сводка для решения» совпадает с закоммиченным."""
    committed = [c for c in _cells() if c["cell_type"] == "code"]
    assert len(committed) == len(nb_full["cells"])
    mism = []
    for k, (c, r) in enumerate(zip(committed, nb_full["cells"])):
        got = "".join(o["text"] for o in r["outs"] if o["t"] in ("stream", "text"))
        if got != _stored_text(c):
            mism.append((k, got[:60], _stored_text(c)[:60]))
    assert not mism, f"ячейки с отличающимся выводом: {mism}"
    summary = [r for r in nb_full["cells"] if "# Сводка для решения" in r["src"]]
    assert len(summary) == 1
    want_sum = _stored_text(next(c for c in committed if "# Сводка для решения" in _src(c)))
    got_sum = "".join(o["text"] for o in summary[0]["outs"] if o["t"] == "stream")
    assert got_sum == want_sum, (got_sum[:80], want_sum[:80])


@pytest.mark.slow
def test_inv_5_assignment_checks_fail_on_stubs(nb_stub):
    """INV-5: без решений (заглушки) каждая «# Проверка» падает: первая ошибка — NotImplementedError (7 из 7)."""
    checks = [r for r in nb_stub["cells"] if r["src"].startswith("# Проверка")]
    assert len(checks) == CHECK_CELLS_EXPECTED, len(checks)
    for r in checks:
        errs = [o for o in r["outs"] if o["t"] == "error"]
        assert errs and errs[0]["ename"] == "NotImplementedError", (r["src"][:40], errs)


# ================================================================ INV-6: изоляция коммитов
ALLOWED_PREFIXES = ("1. Дизайн и анализ экспериментов/П6. Байесовские AB тесты/",)
ALLOWED_FILES = {
    "1. Дизайн и анализ экспериментов/README.md", "PLAN.md", "tests/hours_canon.py", "docs/NUMBERING.md",
    "docs/decisions/0004-learning-order.md", "docs/decisions/0032-b13-p6-bayes-seminar.md", "tests/README.md",
    "docs/PROGRESS.md", "specs/B13-P6.md", "tests/test_B13_P6.py", "reports/tester-B13-P6.md",
    "reports/coder-B13-P6.md",
    # тесты часов/структуры (решение формана 2, п. 2: ожидаемо meta_structure, B01, B02, B03, B08, B29, B30; B13_P5)
    "tests/test_meta_structure.py", "tests/test_B01.py", "tests/test_B02.py", "tests/test_B03.py",
    "tests/test_B08.py", "tests/test_B29.py", "tests/test_B30.py", "tests/test_B13_P5.py",
}
MAX_TEST_FILES = 8


def test_inv_6_changed_files_only_in_whitelist():
    """INV-6: git diff --name-only <родитель 4eb333f>..<коммит отчёта> — только файлы из белого списка спеки и решения формана 2."""
    base = _base()
    changed = [ln for ln in _git("-c", "core.quotePath=off", "diff", "--name-only", f"{base}..{COMMIT_REPORT}").splitlines() if ln.strip()]
    assert changed, "diff пуст — проверьте базу и коммиты"
    outside = [f for f in changed if f not in ALLOWED_FILES and not f.startswith(ALLOWED_PREFIXES)]
    assert not outside, outside
    # tests/hours_canon.py — канон часов, не тестовый файл; счётчик — по тестам часов/структуры
    tests_changed = [f for f in changed if f.startswith("tests/test_") and f != "tests/test_B13_P6.py"]
    assert len(tests_changed) <= MAX_TEST_FILES, tests_changed


def test_inv_6_lecture_13_and_other_lectures_untouched():
    """INV-6: лекция 13 и другие занятия (папки Курса I вне П6) не менялись коммитами семинара."""
    base = _base()
    changed = _git("-c", "core.quotePath=off", "diff", "--name-only", f"{base}..{COMMIT_REPORT}").splitlines()
    course = [f for f in changed if f.startswith("1. Дизайн и анализ экспериментов/")]
    assert all(f.startswith("1. Дизайн и анализ экспериментов/П6. Байесовские AB тесты/")
               or f == "1. Дизайн и анализ экспериментов/README.md" for f in course), course


# ================================================================ ADR, учёт, документы
def test_adr_0032_exists_with_decisions_d1_d8():
    """ADR 0032: принято; решения D1–D8; ссылка на ADR 0031 (общее решение по генераторам семинаров)."""
    text = ADR32.read_text(encoding="utf-8")
    assert "**Статус:** принято" in text
    for k in range(1, 9):
        assert re.search(rf"^- \*\*D{k}\.", text, re.M), f"нет D{k}"
    assert "0031-p5-p6-seminar-generators" in text
    assert ADR31.is_file()


def test_adr_0004_revision_b13_p6_and_m6_order():
    """ADR 0004: ревизия «B13-P6» есть; M6 = 13 → П6 → 14 → 15 (таблица); исключение именованное (только П6)."""
    text = ADR4.read_text(encoding="utf-8")
    assert "### Ревизия «B13-P6»" in text
    assert re.search(r"\| M6 \|[^\n]*\| 13 → П6 → 14 → 15 \|", text), "строка M6 не совпадает"
    rev = text.split("### Ревизия «B13-P6»", 1)[1]
    assert "П6" in rev and "только" in rev


def test_hours_canon_accounting_via_hours_canon():
    """Учёт через tests/hours_canon.py: 24 занятия · 46.5 ч; семинары 7 · 15 ч; П6 — 1 пара; планируемых нет."""
    assert hours_canon.PAIRS["П6"] == 1
    assert hours_canon.PLANNED_PAIRS == {}
    assert "П6" in hours_canon.SEMINARS and len(hours_canon.SEMINARS) == 7
    assert len(hours_canon.PAIRS) == 24
    total = sum(hours_canon.HOURS.values())
    seminars = sum(hours_canon.HOURS[s] for s in hours_canon.SEMINARS)
    assert math.isclose(total, 46.5) and math.isclose(seminars, 15.0), (total, seminars)
    assert "24 занятия · 46.5 ч" in hours_canon.OBJEM_LINE


def test_course_readme_and_plan_rows_for_p6():
    """README-PR: строка практики 6 в README курса — «| 6 | [Байесовские A/B тесты](<П6. …/>) | … |»
    (таблицы «Лекции»/«Практики» со стр. 2 презентации, без уровня/опор/часов); PLAN.md — канон (I.П6, опора 13,
    1.5 ч, ✅). Порядок темы «Байес и бандиты» — 13 → П6 → 14 → 15."""
    course = COURSE_README.read_text(encoding="utf-8")
    rows = [l.strip() for l in course.splitlines() if l.startswith("| 6 |")]
    assert len(rows) == 1, rows
    cells = [c.strip() for c in rows[0].strip("|").split("|")]
    assert len(cells) == 4, cells
    assert cells[1] == "[Байесовские A/B тесты](<П6. Байесовские AB тесты/>)", cells[1]
    rec = [l for l in course.splitlines() if l.startswith("Рекомендуемый порядок:")]
    assert len(rec) == 1 and "13 → П6 → 14 → 15" in rec[0], rec
    plan = PLAN.read_text(encoding="utf-8")
    assert "13 → П6 → 14 → 15" in plan
    assert "| I.П6 |" in plan


def test_test_readme_has_b13_p6_history_row():
    """tests/README.md: строка «История правок» про B13-P6 есть."""
    assert "B13-P6" in TESTS_README.read_text(encoding="utf-8")


def test_detectors_in_test_b03_inv2_exception_named_and_red_on_mutants():
    """test_B03 INV-2: исключение для П6 именованное (INSIDE_MODULE_EXCEPTIONS = {П6: (M6, 13)}); детекторы
    p6_not_after_13 и other_inside_module — красные на мутантах (функция берётся из коммита 4eb333f)."""
    src = _git("show", f"{COMMIT_P6}:tests/test_B03.py")
    mod = ast.parse(src)
    ns = {}
    for node in mod.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "INSIDE_MODULE_EXCEPTIONS" for t in node.targets):
            exec(compile(ast.Module([node], []), "b03", "exec"), ns)
        if isinstance(node, ast.FunctionDef) and node.name == "inv2_problems":
            exec(compile(ast.Module([node], []), "b03", "exec"), ns)
    assert ns["INSIDE_MODULE_EXCEPTIONS"] == {"П6": ("M6", "13")}
    inv2 = ns["inv2_problems"]
    ORDER = [("M4", "x", ["09", "10", "П4"]), ("M5", "y", ["11", "12", "П3"]),
             ("M6", "z", ["13", "14", "15"]), ("M7", "w", ["16", "17", "П7"])]
    # p6_not_after_13: П6 в M6 не сразу после 13
    o1 = [(m, n, ([x for x in ns_] if m != "M6" else ["13", "14", "П6", "15"])) for m, n, ns_ in ORDER]
    assert any("не подряд в конце модуля" in p for p in inv2(o1, {})), o1
    # other_inside_module: другой семинар внутри модуля сразу после лекции
    o2 = [(m, n, (["09", "П4", "10"] if m == "M4" else ns_)) for m, n, ns_ in ORDER]
    assert any("не подряд в конце модуля" in p for p in inv2(o2, {})), o2
    # исключение действует: П6 сразу после 13 — нарушения нет
    o3 = [(m, n, (["13", "П6", "14", "15"] if m == "M6" else ns_)) for m, n, ns_ in ORDER]
    assert not any("П6" in p for p in inv2(o3, {})), inv2(o3, {})


def test_detectors_on_base_without_exception_flag_p6_placement():
    """Детекторы на BASE (родитель 4eb333f): правило BASE без исключения П6 помечает П6 сразу после 13 как нарушение —
    т.е. исключение действительно нужно и именованно; текущий порядок README курса на BASE без П6 — без нарушений."""
    base = _base()
    src = _git("show", f"{base}:tests/test_B03.py")
    mod = ast.parse(src)
    ns = {}
    for node in mod.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "INSIDE_MODULE_EXCEPTIONS" for t in node.targets):
            exec(compile(ast.Module([node], []), "b03base", "exec"), ns)
        if isinstance(node, ast.FunctionDef) and node.name == "inv2_problems":
            exec(compile(ast.Module([node], []), "b03base", "exec"), ns)
    if "inv2_problems" not in ns:
        pytest.skip("на BASE нет inv2_problems")
    orderP6 = [("M6", "m", ["13", "П6", "14", "15"]), ("M7", "p", ["16", "17", "П7"])]
    probs = ns["inv2_problems"](orderP6, {})
    assert any("П6" in p for p in probs), probs


# ================================================================ INV-5 (быстрая часть): ссылки на паспорт в README курса
def test_inv_5_course_readme_row_p6_and_hours_pair():
    """README-PR: в README курса строка практики 6 — ссылка на папку П6 и тексты презентации, без статуса,
    часов и опор (они — в PLAN.md: I.П6, 1.5 ч, опора I.13, ✅; статус ✅ — и в шапке ноутбука)."""
    course = COURSE_README.read_text(encoding="utf-8")
    row = next(ln for ln in course.splitlines() if ln.startswith("| 6 |"))
    cells = [c.strip() for c in row.strip("|").split("|")]
    assert len(cells) == 4 and cells[1] == "[Байесовские A/B тесты](<П6. Байесовские AB тесты/>)", row
    assert not any(s in row for s in ("✅", "🛠", "🚧")), row
    readme_text = README.read_text(encoding="utf-8")
    assert "**Статус:**" not in readme_text and "✅" not in readme_text, "статус вернулся в README П6 (ENV-60)"
    assert "✅ готово" in _src(_cells()[0]), "копия статуса — шапка ноутбука (сверена с PLAN.md в INV-1)"
    plan = PLAN.read_text(encoding="utf-8")
    plan_row = next(ln for ln in plan.splitlines() if ln.startswith("| I.П6 |"))
    cols = [c.strip() for c in plan_row.strip("|").split("|")]
    assert cols[3] == "1.5" and cols[4] == "I.13" and cols[-1] == "✅", cols
