# Тест-отчёт B13-P5

## Сводка

- Инвариантов в спеке: 6 (INV-1…INV-6, `specs/B13-P5.md`, раздел «Инварианты для тестов»)
- Покрыто тестами: 6 (каждый INV — от 2 до 10 тестов; плюс 2 теста ADR 0031/0004 из брифа формана)
- Всего тестов: 27 (не-slow: 22; slow: 5)
- Прошло / упало: 27 / 0 (финальный прогон: не-slow — 22 passed; slow — 5 passed)
- Вердикт тестера: ALL_PASS (с оговорками из раздела «Отступления» и «Непокрытые инварианты»)

Прогоны: `.venv-tests/bin/pytest tests/test_B13_P5.py -m "not slow" -v` и `-m slow -v`, `< /dev/null`, окружение `.venv-tests` (numpy 2.5.5, pandas 3.1.1, scipy, statsmodels 0.15.0, nbclient 0.11.0, pytest 9.2.0).
Полный корпус `pytest tests/` НЕ гонялся (поручение формана).

## Общие помощники (полный код)

Код ниже — верхняя часть файла (импорты, константы) и helper-функции; в каждом тесте ниже приведены и используемые им helper-ы.

```python
"""Тесты задачи B13-P5 (семинар П5 «Кластерные A/B тесты на практике»).

Спека: specs/B13-P5.md, раздел «Инварианты для тестов» (INV-1…INV-6). С учётом «Решения формана 2»:
- опора П5 — только «12» (паспорт, cells[0], README курса, PLAN.md, hours_canon);
- полоса C5 для кластерной и агрегатной долей — пересечение [0.025; 0.0838] (п. 4 решения формана 2);
- ключ `placebo_seed` в truth.csv допустим сверх обязательного списка (п. 4 решения формана 2).
Дополнительно: проверка механизма заданий (заглушка падает на «Проверке»), ADR 0031 и ADR 0004 (ревизия).

Не-slow: INV-1, INV-2, INV-5, INV-6, ADR. Slow (запуск генератора, 20 seed, исполнение ноутбука): INV-3, INV-4.
Исполнение ноутбука — в подпроцессе с `stdin=DEVNULL` и таймаутом 300 с, во временной копии папки П5.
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
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
import hours_canon  # noqa: E402
import numcheck  # noqa: E402

P5 = ROOT / "1. Дизайн и анализ экспериментов" / "П5. Кластерные AB тесты на практике"
README = P5 / "README.md"
NB = P5 / "practice.ipynb"
DATA = P5 / "data"
GEN = DATA / "generate_data.py"
COURSE_README = ROOT / "1. Дизайн и анализ экспериментов" / "README.md"
PLAN = ROOT / "PLAN.md"
ADR31 = ROOT / "docs" / "decisions" / "0031-p5-p6-seminar-generators.md"
ADR4 = ROOT / "docs" / "decisions" / "0004-learning-order.md"
META = TESTS / "test_meta_structure.py"

PASSPORT = ("> **Курс:** Дизайн и анализ экспериментов · **Тип:** семинар · **Время:** 1.5 ч · "
            "**Опирается на:** 12 · **Статус:** ✅ готово")
ALPHA = 0.05
ICC = 0.05
TRUTH_REQUIRED = ["seed", "k", "m_mean_realized", "cv_realized", "icc", "sigma_e", "sigma_u", "theta",
                  "de_equal", "de_unequal", "icc_se", "icc_tol", "naive_p", "cluster_p", "agg_p",
                  "placebo_reps", "placebo_naive_rate", "placebo_cluster_rate", "placebo_agg_rate"]
TRUTH_EXTRA = ["placebo_seed"]  # решение формана 2, п. 4
OLD = r"(?:1\.0[1-8]|2\.0[1-9]|2\.1[01]|3\.0[12])"  # регэксп OLD из test_B01 (INV-5 спеки)
ALLOWED_IMPORTS = {"numpy", "pandas", "scipy", "statsmodels", "pathlib", "urllib", "math", "io", "matplotlib"}
# параметры постановки, которые спека разрешает не сверять (INV-5)
EXEMPT_DEC = {"0.05", "0.8", "0.6"}
EXEMPT_INT = {"40", "20", "500", "1000", "90", "1", "5", "10", "15"}
DERIVS = ("id", "pct", "neg", "abs")


# ---------------------------------------------------------------- общие помощники
def _src(cell):
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def _cells():
    return json.loads(NB.read_text(encoding="utf-8"))["cells"]


def _gen():
    spec = importlib.util.spec_from_file_location("gen_p5_test", GEN)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _truth():
    t = pd.read_csv(DATA / "truth.csv", dtype=str).set_index("key")["value"]
    return t


def _tf(t, key):
    return float(t[key])


def _wilson_low(p, n, z=stats.norm.ppf(0.995)):
    return ((p + z * z / (2 * n)) - z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / (1 + z * z / n)


# ================================================================ INV-1: структура и паспорт
```

### INV-1: структура, паспорт, блоки, «Проверьте себя», рубрика, эталон, механизм заданий

Формулировка: Файлы; H1 и паспорт README равны строке спеки и есть в cells[0]; markdown-заголовки блоков 0–6 с минутами, сумма 90; «Проверьте себя» с ≥ 4 <details>; рубрика — 5 строк, ровно одна с «ключевой»; <details> «Эталон» после рубрики; cov_type="cluster"; ссылки на лекцию 12 («Цена кластеризации», «Как анализировать»); импорты code-ячеек из белого списка (ast).

#### test_inv_1_files_exist

- Тест: `tests/test_B13_P5.py::test_inv_1_files_exist`
- Статус: PASS
- Код теста:
```python
ROOT = Path(__file__).resolve().parents[1]


P5 = ROOT / "1. Дизайн и анализ экспериментов" / "П5. Кластерные AB тесты на практике"


README = P5 / "README.md"


NB = P5 / "practice.ipynb"


DATA = P5 / "data"


GEN = DATA / "generate_data.py"


def test_inv_1_files_exist():
    """INV-1: существуют README, practice.ipynb, data/generate_data.py и три CSV."""
    for p in [README, NB, GEN, DATA / "assignments.csv", DATA / "orders.csv", DATA / "truth.csv"]:
        assert p.is_file(), f"нет файла: {p.relative_to(ROOT)}"

```
- Лог:
```
tests/test_B13_P5.py::test_inv_1_files_exist PASSED                      [  4%]
```

#### test_inv_1_h1_and_passport_line

- Тест: `tests/test_B13_P5.py::test_inv_1_h1_and_passport_line`
- Статус: PASS
- Код теста:
```python
ROOT = Path(__file__).resolve().parents[1]


P5 = ROOT / "1. Дизайн и анализ экспериментов" / "П5. Кластерные AB тесты на практике"


README = P5 / "README.md"


NB = P5 / "practice.ipynb"


PASSPORT = ("> **Курс:** Дизайн и анализ экспериментов · **Тип:** семинар · **Время:** 1.5 ч · "
            "**Опирается на:** 12 · **Статус:** ✅ готово")


def _src(cell):
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def _cells():
    return json.loads(NB.read_text(encoding="utf-8"))["cells"]


def test_inv_1_h1_and_passport_line():
    """INV-1: H1 README и cells[0] начинаются с «# П5. »; паспорт README равен строке спеки и есть в cells[0]."""
    lines = README.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "# П5. Кластерные AB тесты на практике", lines[0]
    assert PASSPORT in lines, "паспорт README отличается от строки спеки"
    c0 = _src(_cells()[0])
    assert c0.startswith("# П5. "), c0[:60]
    assert PASSPORT in c0.splitlines(), "в cells[0] нет той же строки паспорта"

```
- Лог:
```
tests/test_B13_P5.py::test_inv_1_h1_and_passport_line PASSED             [  9%]
```

#### test_inv_1_block_headings_minutes_sum_90

- Тест: `tests/test_B13_P5.py::test_inv_1_block_headings_minutes_sum_90`
- Статус: PASS
- Код теста:
```python
ROOT = Path(__file__).resolve().parents[1]


P5 = ROOT / "1. Дизайн и анализ экспериментов" / "П5. Кластерные AB тесты на практике"


NB = P5 / "practice.ipynb"


def _src(cell):
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def _cells():
    return json.loads(NB.read_text(encoding="utf-8"))["cells"]


BLOCK_RE = re.compile(r"^## (\d)\. .+\((\d+) мин\)\s*$", re.M)


def test_inv_1_block_headings_minutes_sum_90():
    """INV-1: markdown-заголовки блоков 0–6, у каждого «(N мин)», сумма = 90."""
    heads = []
    for c in _cells():
        if c["cell_type"] == "markdown":
            heads += [(int(m.group(1)), int(m.group(2))) for m in BLOCK_RE.finditer(_src(c))]
    assert [n for n, _ in heads] == list(range(7)), heads
    assert sum(m for _, m in heads) == 90, heads

```
- Лог:
```
tests/test_B13_P5.py::test_inv_1_block_headings_minutes_sum_90 PASSED    [ 13%]
```

#### test_inv_1_proverte_sebya_heading_has_4plus_details

- Тест: `tests/test_B13_P5.py::test_inv_1_proverte_sebya_heading_has_4plus_details`
- Статус: PASS
- Код теста:
```python
ROOT = Path(__file__).resolve().parents[1]


P5 = ROOT / "1. Дизайн и анализ экспериментов" / "П5. Кластерные AB тесты на практике"


NB = P5 / "practice.ipynb"


def _src(cell):
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def _cells():
    return json.loads(NB.read_text(encoding="utf-8"))["cells"]


def test_inv_1_proverte_sebya_heading_has_4plus_details():
    """INV-1: заголовок «Проверьте себя» и в его ячейке ≥ 4 <details>."""
    cells = _cells()
    idx = [i for i, c in enumerate(cells)
           if c["cell_type"] == "markdown" and re.search(r"^#+ .*Проверьте себя", _src(c), re.M)]
    assert len(idx) == 1, idx
    n = _src(cells[idx[0]]).count("<details>")
    assert n >= 4, f"<details> в «Проверьте себя»: {n}"

```
- Лог:
```
tests/test_B13_P5.py::test_inv_1_proverte_sebya_heading_has_4plus_details PASSED [ 18%]
```

#### test_inv_1_rubric_five_criteria_one_key

- Тест: `tests/test_B13_P5.py::test_inv_1_rubric_five_criteria_one_key`
- Статус: PASS
- Код теста:
```python
ROOT = Path(__file__).resolve().parents[1]


P5 = ROOT / "1. Дизайн и анализ экспериментов" / "П5. Кластерные AB тесты на практике"


NB = P5 / "practice.ipynb"


def _src(cell):
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def _cells():
    return json.loads(NB.read_text(encoding="utf-8"))["cells"]


def test_inv_1_rubric_five_criteria_one_key():
    """INV-1: рубрика — таблица из 5 строк критериев, ровно в одной стоит «ключевой» (Единица анализа)."""
    cells = _cells()
    idx = [i for i, c in enumerate(cells) if c["cell_type"] == "markdown" and "| Критерий |" in _src(c)]
    assert len(idx) == 1, idx
    rows = [ln for ln in _src(cells[idx[0]]).splitlines() if ln.startswith("|")]
    body = rows[2:]  # шапка и разделитель
    assert len(body) == 5, f"строк критериев: {len(body)}"
    key = [r for r in body if "ключевой" in r]
    assert len(key) == 1, key
    assert key[0].startswith("| Единица анализа"), key[0]

```
- Лог:
```
tests/test_B13_P5.py::test_inv_1_rubric_five_criteria_one_key PASSED     [ 22%]
```

#### test_inv_1_etalon_details_after_rubric

- Тест: `tests/test_B13_P5.py::test_inv_1_etalon_details_after_rubric`
- Статус: PASS
- Код теста:
```python
ROOT = Path(__file__).resolve().parents[1]


P5 = ROOT / "1. Дизайн и анализ экспериментов" / "П5. Кластерные AB тесты на практике"


NB = P5 / "practice.ipynb"


def _src(cell):
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def _cells():
    return json.loads(NB.read_text(encoding="utf-8"))["cells"]


def test_inv_1_etalon_details_after_rubric():
    """INV-1: после рубрики есть <details> с подстрокой «Эталон»."""
    cells = _cells()
    rub = [i for i, c in enumerate(cells) if c["cell_type"] == "markdown" and "| Критерий |" in _src(c)][0]
    et = [i for i, c in enumerate(cells) if c["cell_type"] == "markdown"
          and "<details>" in _src(c) and "Эталон" in _src(c)]
    assert et and et[0] > rub, (rub, et)

```
- Лог:
```
tests/test_B13_P5.py::test_inv_1_etalon_details_after_rubric PASSED      [ 27%]
```

#### test_inv_1_code_has_cov_type_cluster

- Тест: `tests/test_B13_P5.py::test_inv_1_code_has_cov_type_cluster`
- Статус: PASS
- Код теста:
```python
ROOT = Path(__file__).resolve().parents[1]


P5 = ROOT / "1. Дизайн и анализ экспериментов" / "П5. Кластерные AB тесты на практике"


NB = P5 / "practice.ipynb"


def _src(cell):
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def _cells():
    return json.loads(NB.read_text(encoding="utf-8"))["cells"]


def test_inv_1_code_has_cov_type_cluster():
    """INV-1: в коде ноутбука есть cov_type="cluster" или cov_type='cluster'."""
    code = "\n".join(_src(c) for c in _cells() if c["cell_type"] == "code")
    assert re.search(r"cov_type\s*=\s*[\"']cluster[\"']", code)

```
- Лог:
```
tests/test_B13_P5.py::test_inv_1_code_has_cov_type_cluster PASSED        [ 31%]
```

#### test_inv_1_markdown_refers_to_lecture12

- Тест: `tests/test_B13_P5.py::test_inv_1_markdown_refers_to_lecture12`
- Статус: PASS
- Код теста:
```python
ROOT = Path(__file__).resolve().parents[1]


P5 = ROOT / "1. Дизайн и анализ экспериментов" / "П5. Кластерные AB тесты на практике"


NB = P5 / "practice.ipynb"


def _src(cell):
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def _cells():
    return json.loads(NB.read_text(encoding="utf-8"))["cells"]


def test_inv_1_markdown_refers_to_lecture12():
    """INV-1: в markdown есть ссылка «лекция 12» и строки «Цена кластеризации», «Как анализировать»."""
    md = "\n".join(_src(c) for c in _cells() if c["cell_type"] == "markdown")
    assert re.search(r"лекци[яи]\s+12\b", md), "нет «лекция 12»"
    assert "Цена кластеризации" in md
    assert "Как анализировать" in md

```
- Лог:
```
tests/test_B13_P5.py::test_inv_1_markdown_refers_to_lecture12 PASSED     [ 36%]
```

#### test_inv_1_code_imports_whitelist

- Тест: `tests/test_B13_P5.py::test_inv_1_code_imports_whitelist`
- Статус: PASS
- Код теста:
```python
ROOT = Path(__file__).resolve().parents[1]


P5 = ROOT / "1. Дизайн и анализ экспериментов" / "П5. Кластерные AB тесты на практике"


NB = P5 / "practice.ipynb"


ALLOWED_IMPORTS = {"numpy", "pandas", "scipy", "statsmodels", "pathlib", "urllib", "math", "io", "matplotlib"}


def _src(cell):
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def _cells():
    return json.loads(NB.read_text(encoding="utf-8"))["cells"]


def test_inv_1_code_imports_whitelist():
    """INV-1: импорты code-ячеек только из {numpy, pandas, scipy, statsmodels, pathlib, urllib, math, io, matplotlib}."""
    bad = []
    for i, c in enumerate(_cells()):
        if c["cell_type"] != "code":
            continue
        for node in ast.walk(ast.parse(_src(c))):
            if isinstance(node, ast.Import):
                mods = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                mods = [node.module or ""]
            else:
                continue
            bad += [(i, m) for m in mods if m.split(".")[0] not in ALLOWED_IMPORTS]
    assert not bad, bad

```
- Лог:
```
tests/test_B13_P5.py::test_inv_1_code_imports_whitelist PASSED           [ 40%]
```

#### test_inv_1_assignment_mechanism_per_task

- Тест: `tests/test_B13_P5.py::test_inv_1_assignment_mechanism_per_task`
- Статус: PASS
- Код теста:
```python
ROOT = Path(__file__).resolve().parents[1]


P5 = ROOT / "1. Дизайн и анализ экспериментов" / "П5. Кластерные AB тесты на практике"


NB = P5 / "practice.ipynb"


def _src(cell):
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def _cells():
    return json.loads(NB.read_text(encoding="utf-8"))["cells"]


def test_inv_1_assignment_mechanism_per_task():
    """Требуемый результат: каждое задание — формулировка → ячейка решения (tags solution) → «Проверка» с assert →
    <details>Разбор</details>. Заглушка — 6 ячеек с raise NotImplementedError (блоки 0–5).
    Примечание: в блоке 3 между «Проверкой» и «Разбором» стоят текст и вычисление эмпирического DE (отступление)."""
    cells = _cells()
    stubs = [i for i, c in enumerate(cells) if c["cell_type"] == "code" and "raise NotImplementedError" in _src(c)]
    assert len(stubs) == 6, stubs
    for i in stubs:
        prev, sol, chk = cells[i - 1], cells[i + 1], cells[i + 2]
        assert prev["cell_type"] == "markdown" and "### Задание" in _src(prev), f"нет формулировки перед {i}"
        assert "solution" in sol.get("metadata", {}).get("tags", []), f"после заглушки {i} нет ячейки solution"
        assert chk["cell_type"] == "code" and _src(chk).lstrip().startswith("# Проверка")
        assert "assert" in _src(chk), f"в «Проверке» после {i} нет assert"
        nxt = next(j for j in range(i + 3, len(cells))
                   if cells[j]["cell_type"] == "markdown" and "<details>" in _src(cells[j]))
        assert "Разбор" in _src(cells[nxt]), f"после «Проверки» {i} нет Разбора"
        assert nxt - (i + 2) <= 3, f"между «Проверкой» и «Разбором» после {i} больше 2 ячеек: {nxt - (i + 2)}"

```
- Лог:
```
tests/test_B13_P5.py::test_inv_1_assignment_mechanism_per_task PASSED    [ 45%]
```

### INV-2: данные и генератор (воспроизводимость, truth.csv, структура CSV)

Формулировка: (а) два запуска с одним SEED побайтно равны и совпадают с data/; (б) ключи truth.csv, seed == SEED, производные пересчитаны из CSV (rtol 1e-9); (в) столбцы, уникальность order_id, 20/20.

#### test_inv_2a_generator_reproducible_bytes

- Тест: `tests/test_B13_P5.py::test_inv_2a_generator_reproducible_bytes`
- Статус: PASS
- Код теста:
```python
ROOT = Path(__file__).resolve().parents[1]


P5 = ROOT / "1. Дизайн и анализ экспериментов" / "П5. Кластерные AB тесты на практике"


DATA = P5 / "data"


GEN = DATA / "generate_data.py"


def test_inv_2a_generator_reproducible_bytes(tmp_path):
    """INV-2(а): два запуска с одним SEED (--out во временные папки) дают побайтно равные CSV и truth.csv;
    байты совпадают и с файлами в data/."""
    outs = []
    for name in ("run1", "run2"):
        d = tmp_path / name
        proc = subprocess.run([sys.executable, "-I", str(GEN), "--out", str(d)], capture_output=True,
                              text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=300)
        assert proc.returncode == 0, proc.stderr[-2000:]
        outs.append(d)
    for f in ["assignments.csv", "orders.csv", "truth.csv"]:
        a, b, repo = (outs[0] / f).read_bytes(), (outs[1] / f).read_bytes(), (DATA / f).read_bytes()
        assert a == b, f"{f}: два запуска различаются"
        assert a == repo, f"{f}: не совпадает с файлом в data/"

```
- Лог:
```
tests/test_B13_P5.py::test_inv_2a_generator_reproducible_bytes PASSED    [ 50%]
```

#### test_inv_2b_truth_keys_seed_and_recomputed_values

- Тест: `tests/test_B13_P5.py::test_inv_2b_truth_keys_seed_and_recomputed_values`
- Статус: PASS
- Код теста:
```python
ROOT = Path(__file__).resolve().parents[1]


P5 = ROOT / "1. Дизайн и анализ экспериментов" / "П5. Кластерные AB тесты на практике"


DATA = P5 / "data"


GEN = DATA / "generate_data.py"


ICC = 0.05


TRUTH_REQUIRED = ["seed", "k", "m_mean_realized", "cv_realized", "icc", "sigma_e", "sigma_u", "theta",
                  "de_equal", "de_unequal", "icc_se", "icc_tol", "naive_p", "cluster_p", "agg_p",
                  "placebo_reps", "placebo_naive_rate", "placebo_cluster_rate", "placebo_agg_rate"]


TRUTH_EXTRA = ["placebo_seed"]  # решение формана 2, п. 4


def _gen():
    spec = importlib.util.spec_from_file_location("gen_p5_test", GEN)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _truth():
    t = pd.read_csv(DATA / "truth.csv", dtype=str).set_index("key")["value"]
    return t


def _tf(t, key):
    return float(t[key])


def test_inv_2b_truth_keys_seed_and_recomputed_values():
    """INV-2(б): в truth.csv есть обязательные ключи (+ placebo_seed по решению формана 2); seed == SEED модуля;
    производные значения пересчитаны тестом из CSV по формулам спеки (rtol 1e-9)."""
    t = _truth()
    assert set(t.index) == set(TRUTH_REQUIRED) | set(TRUTH_EXTRA), sorted(set(t.index) ^ set(TRUTH_REQUIRED + TRUTH_EXTRA))
    gen = _gen()
    assert int(t["seed"]) == gen.SEED
    A = pd.read_csv(DATA / "assignments.csv")
    O = pd.read_csv(DATA / "orders.csv")
    df = O.merge(A, on="store_id", validate="many_to_one")
    sizes = O.groupby("store_id").size().astype(float)
    k = len(sizes)
    m_bar = sizes.mean()
    cv = sizes.std(ddof=0) / m_bar  # ddof = 0, как в лекции 12 (решение кодера, п. 6 отчёта)
    sigma_u = 8.0 * math.sqrt(ICC / (1 - ICC))
    icc_se = math.sqrt(2 * (1 - ICC) ** 2 * (1 + (m_bar - 1) * ICC) ** 2 / (m_bar * (m_bar - 1) * (k - 1)))
    de_eq = 1 + (m_bar - 1) * ICC
    de_un = 1 + ((1 + cv ** 2) * m_bar - 1) * ICC
    a = df.loc[df.group == "A", "delivery_min"]
    b = df.loc[df.group == "B", "delivery_min"]
    naive_p = stats.ttest_ind(b, a, equal_var=False).pvalue
    df["B"] = (df.group == "B").astype(float)
    fit = smf.ols("delivery_min ~ B", df).fit(cov_type="cluster", cov_kwds={"groups": df["store_id"]}, use_t=True)
    means = df.groupby("store_id")["delivery_min"].mean()
    grp = A.set_index("store_id")["group"]
    agg_p = stats.ttest_ind(means[grp[means.index] == "B"], means[grp[means.index] == "A"]).pvalue
    exp = {
        "k": k, "m_mean_realized": m_bar, "cv_realized": cv, "icc": ICC, "sigma_u": sigma_u,
        "theta": 0.0, "de_equal": de_eq, "de_unequal": de_un, "icc_se": icc_se, "icc_tol": 3 * icc_se,
        "naive_p": naive_p, "cluster_p": fit.pvalues["B"], "agg_p": agg_p,
    }
    for key, val in exp.items():
        assert np.isclose(_tf(t, key), val, rtol=1e-9, atol=0), f"{key}: truth={_tf(t, key)} пересчёт={val}"
    assert _tf(t, "sigma_e") == 8.0
    assert int(t["placebo_reps"]) == 1000

```
- Лог:
```
tests/test_B13_P5.py::test_inv_2b_truth_keys_seed_and_recomputed_values PASSED [ 54%]
Значения (truth.csv / пересчёт из CSV):
  k = 40; m̄ = 475.4 (truth 475.4); CV = 0.6106833386361339 (truth 0.6106833386361339, ddof=0)
  de_equal = 24.72 (truth 24.72); de_unequal = 33.58464450988642 (truth 33.58464450988642)
  icc_se = 0.011198319059839458 (truth 0.011198319059839458); icc_tol = 0.033594957179518374 (truth 0.033594957179518374)
  naive_p = 0.0003854391190679917 (truth 0.0003854391190679917); seed = 4 = SEED модуля; placebo_seed = 10004
```

#### test_inv_2c_csv_columns_unique_and_20_20

- Тест: `tests/test_B13_P5.py::test_inv_2c_csv_columns_unique_and_20_20`
- Статус: PASS
- Код теста:
```python
ROOT = Path(__file__).resolve().parents[1]


P5 = ROOT / "1. Дизайн и анализ экспериментов" / "П5. Кластерные AB тесты на практике"


DATA = P5 / "data"


def test_inv_2c_csv_columns_unique_and_20_20():
    """INV-2(в): только перечисленные столбцы; order_id уникален; ровно 20/20 дарксторов; delivery_min > 0."""
    A = pd.read_csv(DATA / "assignments.csv")
    O = pd.read_csv(DATA / "orders.csv")
    assert list(A.columns) == ["store_id", "group"], list(A.columns)
    assert list(O.columns) == ["order_id", "store_id", "delivery_min"], list(O.columns)
    assert O["order_id"].is_unique
    assert set(A["group"]) == {"A", "B"}
    assert A["store_id"].is_unique and len(A) == 40
    assert A["group"].value_counts().to_dict() == {"A": 20, "B": 20}
    assert set(O["store_id"]) <= set(A["store_id"])
    assert O["delivery_min"].min() > 0
    assert list((DATA / "truth.csv").read_text(encoding="utf-8").splitlines()[0].split(",")) == ["key", "value"]

```
- Лог:
```
tests/test_B13_P5.py::test_inv_2c_csv_columns_unique_and_20_20 PASSED    [ 59%]
```

### INV-3: генератор на многих повторах и устойчивость (slow)

Формулировка: Запуск генератора проходит C0–C5; placebo_*_rate в truth совпадают с независимым пересчётом (abs 1e-12); границы C5; 20 seed (reps = 300): медиана наивной ≥ 0.40, медиана кластерной ∈ [0.02, 0.10].

#### test_inv_3_generator_runs_c0_c5_without_exceptions

- Тест: `tests/test_B13_P5.py::test_inv_3_generator_runs_c0_c5_without_exceptions`
- Статус: PASS
- Код теста:
```python
ROOT = Path(__file__).resolve().parents[1]


P5 = ROOT / "1. Дизайн и анализ экспериментов" / "П5. Кластерные AB тесты на практике"


DATA = P5 / "data"


GEN = DATA / "generate_data.py"


@pytest.mark.slow
def test_inv_3_generator_runs_c0_c5_without_exceptions(tmp_path):
    """INV-3: запуск генератора проходит C0–C5 без исключений (код 0, строка «C0–C5 выполнены»)."""
    proc = subprocess.run([sys.executable, "-I", str(GEN), "--out", str(tmp_path)], capture_output=True,
                          text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=300)
    assert proc.returncode == 0, proc.stderr[-2000:]
    assert "C0–C5 выполнены" in proc.stdout, proc.stdout[-1000:]
    assert "Traceback" not in proc.stderr

```
- Лог:
```
tests/test_B13_P5.py::test_inv_3_generator_runs_c0_c5_without_exceptions PASSED [ 20%]
```

#### test_inv_3_placebo_rates_recomputed_and_c5_bounds

- Тест: `tests/test_B13_P5.py::test_inv_3_placebo_rates_recomputed_and_c5_bounds`
- Статус: PASS
- Код теста:
```python
ROOT = Path(__file__).resolve().parents[1]


P5 = ROOT / "1. Дизайн и анализ экспериментов" / "П5. Кластерные AB тесты на практике"


DATA = P5 / "data"


ALPHA = 0.05


def _truth():
    t = pd.read_csv(DATA / "truth.csv", dtype=str).set_index("key")["value"]
    return t


def _tf(t, key):
    return float(t[key])


def _wilson_low(p, n, z=stats.norm.ppf(0.995)):
    return ((p + z * z / (2 * n)) - z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / (1 + z * z / n)


def _placebo_independent(A, O, reps, pseed):
    """Независимый пересчёт долей p < α: Welch по заказам (scipy), CR1 — statsmodels (cov_type='cluster',
    use_t=True), Стьюдент по средним дарксторов (scipy). Перестановки — то же правило, что в ключе."""
    stores = sorted(A["store_id"])
    codes = pd.Categorical(O["store_id"], categories=stores).codes
    y = O["delivery_min"].to_numpy(float)
    k = len(stores)
    cnt = np.zeros(3)
    sums = np.bincount(codes, weights=y, minlength=k)
    means = sums / np.bincount(codes, minlength=k)
    rng = np.random.default_rng(pseed)
    treated = np.argsort(rng.random((reps, k)), axis=1) < k // 2
    X = np.ones((len(y), 2))
    for r in range(reps):
        tr = treated[r]
        B = tr[codes]
        p_naive = stats.ttest_ind(y[B], y[~B], equal_var=False).pvalue
        X[:, 1] = B
        fit = sm.OLS(y, X).fit(cov_type="cluster", cov_kwds={"groups": codes}, use_t=True)
        p_cl = fit.pvalues[1]
        p_agg = stats.ttest_ind(means[tr], means[~tr]).pvalue
        cnt += [p_naive < ALPHA, p_cl < ALPHA, p_agg < ALPHA]
    return cnt / reps


@pytest.mark.slow
def test_inv_3_placebo_rates_recomputed_and_c5_bounds():
    """INV-3: placebo_*_rate в truth совпадают с независимым пересчётом (abs 1e-12) на том же seed;
    C5: наивная ≥ 0.40, нижняя граница Уилсона 99% > 0.20, кластерная и агрегатная ∈ [0.025; 0.0838]."""
    t = _truth()
    A = pd.read_csv(DATA / "assignments.csv")
    O = pd.read_csv(DATA / "orders.csv")
    reps = int(t["placebo_reps"])
    rates = _placebo_independent(A, O, reps, int(t["placebo_seed"]))
    for name, key in [(0, "placebo_naive_rate"), (1, "placebo_cluster_rate"), (2, "placebo_agg_rate")]:
        assert abs(rates[name] - _tf(t, key)) <= 1e-12, f"{key}: truth={_tf(t, key)} пересчёт={rates[name]}"
    naive, cl, agg = rates
    mcse = math.sqrt(ALPHA * (1 - ALPHA) / reps)
    lo, hi = max(0.025, ALPHA - (0.02 + 2 * mcse)), min(0.085, ALPHA + (0.02 + 2 * mcse))
    assert round(hi, 4) == 0.0838 and lo == 0.025, (lo, hi)  # полоса решения формана 2
    assert naive >= 0.40, f"наивная доля {naive}"
    assert _wilson_low(naive, reps) > 0.20, _wilson_low(naive, reps)
    assert lo <= cl <= hi, f"кластерная доля {cl} вне [{lo}; {hi}]"
    assert lo <= agg <= hi, f"агрегатная доля {agg} вне [{lo}; {hi}]"

```
- Лог:
```
tests/test_B13_P5.py::test_inv_3_placebo_rates_recomputed_and_c5_bounds PASSED [ 40%]
Значения (независимый пересчёт, reps = 1000, placebo_seed = 10004):
  пересчёт: naive = 0.69, cluster = 0.075, agg = 0.055
  truth:    naive = 0.69, cluster = 0.075, agg = 0.055 (|разница| ≤ 1e-12)
  Уилсон 99%, нижняя граница для naive = 0.6512 (> 0.20); полоса C5 (решение формана 2) = [0.025; 0.0838]
```

#### test_inv_3_stability_20_seeds

- Тест: `tests/test_B13_P5.py::test_inv_3_stability_20_seeds`
- Статус: PASS
- Код теста:
```python
ROOT = Path(__file__).resolve().parents[1]


P5 = ROOT / "1. Дизайн и анализ экспериментов" / "П5. Кластерные AB тесты на практике"


DATA = P5 / "data"


GEN = DATA / "generate_data.py"


def _gen():
    spec = importlib.util.spec_from_file_location("gen_p5_test", GEN)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.slow
def test_inv_3_stability_20_seeds():
    """INV-3: на 20 seed (SEED+1…SEED+20, reps = 300) медиана наивной доли ≥ 0.40, медиана кластерной ∈ [0.02, 0.10]."""
    gen = _gen()
    naive, cl = [], []
    for s in range(gen.SEED + 1, gen.SEED + 21):
        A, O = gen.generate(s)
        r = gen.placebo(A, O, reps=300, seed=s)
        naive.append(r["naive"])
        cl.append(r["cluster"])
    med_n, med_c = float(np.median(naive)), float(np.median(cl))
    assert med_n >= 0.40, f"медиана наивной {med_n}, значения {naive}"
    assert 0.02 <= med_c <= 0.10, f"медиана кластерной {med_c}, значения {cl}"

```
- Лог:
```
tests/test_B13_P5.py::test_inv_3_stability_20_seeds PASSED               [ 60%]
Значения (SEED+1…SEED+20, reps = 300):
  naive: медиана 0.745, мин 0.62, макс 0.8733
  cluster: медиана 0.065, мин 0.03, макс 0.1067 (один seed выше 0.10; условие спеки — по медиане)
```

### INV-4: исполняемость ноутбука (slow)

Формулировка: Исполнение без ошибок во временной копии (stdin=DEVNULL, таймаут 300 с); ячейка ≤ 60 с; весь ноутбук < 180 с; в assert-ячейках нет AssertionError. Плюс: задания падают на заглушках.

#### test_inv_4_notebook_executes_without_errors

- Тест: `tests/test_B13_P5.py::test_inv_4_notebook_executes_without_errors`
- Статус: PASS
- Код теста:
```python
ROOT = Path(__file__).resolve().parents[1]


P5 = ROOT / "1. Дизайн и анализ экспериментов" / "П5. Кластерные AB тесты на практике"


RUNNER = r"""
import json, shutil, sys, tempfile, pathlib
from datetime import datetime
import nbformat
from nbclient import NotebookClient
src, out = sys.argv[1], sys.argv[2]
work = pathlib.Path(tempfile.mkdtemp())
dst = work / "P5"
shutil.copytree(src, dst)
def run(nb, tag):
    client = NotebookClient(nb, timeout=60, kernel_name="python3", allow_errors=True,
                            resources={"metadata": {"path": str(dst)}})
    client.execute()
    rows = []
    for c in nb.cells:
        if c.cell_type != "code":
            continue
        ex = c.get("metadata", {}).get("execution", {})
        t0, t1 = ex.get("iopub.execute_input"), ex.get("shell.execute_reply")
        dur = None
        if t0 and t1:
            dur = (datetime.fromisoformat(t1.replace("Z", "+00:00")) - datetime.fromisoformat(t0.replace("Z", "+00:00"))).total_seconds()
        errs = [{"ename": o.get("ename"), "evalue": o.get("evalue")} for o in c.get("outputs", [])
                if o.get("output_type") == "error"]
        rows.append({"id": c.get("id"), "dur": dur, "errors": errs})
    return rows
nb = nbformat.read(str(dst / "practice.ipynb"), as_version=4)
full = run(nb, "full")
stub = nbformat.read(str(dst / "practice.ipynb"), as_version=4)
stub.cells = [c for c in stub.cells if "solution" not in c.get("metadata", {}).get("tags", [])]
stubres = run(stub, "stub")
json.dump({"full": full, "stub": stubres}, open(out, "w", encoding="utf-8"), ensure_ascii=False)
shutil.rmtree(work, ignore_errors=True)
"""


@pytest.fixture(scope="module")
def nb_runs(tmp_path_factory):
    """Исполняет ноутбук (полный) и его копию без решений (заглушки) в подпроцессе: stdin=DEVNULL, таймаут 300 с."""
    out = tmp_path_factory.mktemp("nbrun") / "runs.json"
    proc = subprocess.run([sys.executable, "-I", "-c", RUNNER, str(P5), str(out)], capture_output=True,
                          text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=300)
    assert proc.returncode == 0, proc.stderr[-3000:]
    return json.loads(out.read_text(encoding="utf-8"))


@pytest.mark.slow
def test_inv_4_notebook_executes_without_errors(nb_runs):
    """INV-4: ноутбук исполняется без ошибок; ни одна ячейка > 60 с; весь ноутбук < 180 с; в assert-ячейках нет ошибок."""
    rows = nb_runs["full"]
    errs = [(r["id"], r["errors"]) for r in rows if r["errors"]]
    assert not errs, errs
    durs = [(r["id"], r["dur"]) for r in rows if r["dur"] is not None]
    assert durs, "нет времени исполнения в метаданных ячеек"
    long = [d for d in durs if d[1] > 60]
    assert not long, f"ячейки дольше 60 с: {long}"
    total = sum(d for _, d in durs)
    assert total < 180, f"весь ноутбук {total:.1f} с"
    for r in rows:
        if "AssertionError" in json.dumps(r["errors"], ensure_ascii=False):
            pytest.fail(f"AssertionError в ячейке {r['id']}")

```
- Лог:
```
tests/test_B13_P5.py::test_inv_4_notebook_executes_without_errors PASSED [ 80%]
Значения (отдельный прогон nbclient во временной копии, stdin=DEVNULL):
  ячеек с таймингом: 23; самая долгая ячейка 1.43 с; сумма по ячейкам 1.67 с (лимиты: 60 с и 180 с)
  ячеек с ошибкой: нет
```

#### test_inv_4_assignment_checks_fail_on_stubs

- Тест: `tests/test_B13_P5.py::test_inv_4_assignment_checks_fail_on_stubs`
- Статус: PASS
- Код теста:
```python
ROOT = Path(__file__).resolve().parents[1]


P5 = ROOT / "1. Дизайн и анализ экспериментов" / "П5. Кластерные AB тесты на практике"


RUNNER = r"""
import json, shutil, sys, tempfile, pathlib
from datetime import datetime
import nbformat
from nbclient import NotebookClient
src, out = sys.argv[1], sys.argv[2]
work = pathlib.Path(tempfile.mkdtemp())
dst = work / "P5"
shutil.copytree(src, dst)
def run(nb, tag):
    client = NotebookClient(nb, timeout=60, kernel_name="python3", allow_errors=True,
                            resources={"metadata": {"path": str(dst)}})
    client.execute()
    rows = []
    for c in nb.cells:
        if c.cell_type != "code":
            continue
        ex = c.get("metadata", {}).get("execution", {})
        t0, t1 = ex.get("iopub.execute_input"), ex.get("shell.execute_reply")
        dur = None
        if t0 and t1:
            dur = (datetime.fromisoformat(t1.replace("Z", "+00:00")) - datetime.fromisoformat(t0.replace("Z", "+00:00"))).total_seconds()
        errs = [{"ename": o.get("ename"), "evalue": o.get("evalue")} for o in c.get("outputs", [])
                if o.get("output_type") == "error"]
        rows.append({"id": c.get("id"), "dur": dur, "errors": errs})
    return rows
nb = nbformat.read(str(dst / "practice.ipynb"), as_version=4)
full = run(nb, "full")
stub = nbformat.read(str(dst / "practice.ipynb"), as_version=4)
stub.cells = [c for c in stub.cells if "solution" not in c.get("metadata", {}).get("tags", [])]
stubres = run(stub, "stub")
json.dump({"full": full, "stub": stubres}, open(out, "w", encoding="utf-8"), ensure_ascii=False)
shutil.rmtree(work, ignore_errors=True)
"""


@pytest.fixture(scope="module")
def nb_runs(tmp_path_factory):
    """Исполняет ноутбук (полный) и его копию без решений (заглушки) в подпроцессе: stdin=DEVNULL, таймаут 300 с."""
    out = tmp_path_factory.mktemp("nbrun") / "runs.json"
    proc = subprocess.run([sys.executable, "-I", "-c", RUNNER, str(P5), str(out)], capture_output=True,
                          text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=300)
    assert proc.returncode == 0, proc.stderr[-3000:]
    return json.loads(out.read_text(encoding="utf-8"))


@pytest.mark.slow
def test_inv_4_assignment_checks_fail_on_stubs(nb_runs):
    """Задания падают на заглушках: в копии без решений каждая ячейка «Проверка» (cell-007/012/017/022/031/036)
    завершается ошибкой, а не проходит. Пять «Проверок» падают с NotImplementedError на своей заглушке.
    «Проверка» блока 5 (cell-036) падает раньше: она берёт m_bar из ячейки блока 2 (cell-017), которая
    в копии без решений упала на заглушке, поэтому ошибка — NameError из-за зависимости, а не сам assert."""
    rows = {r["id"]: r for r in nb_runs["stub"]}
    for cid in ["cell-007", "cell-012", "cell-017", "cell-022", "cell-031"]:
        assert cid in rows, cid
        names = [e["ename"] for e in rows[cid]["errors"]]
        assert names == ["NotImplementedError"], (cid, rows[cid]["errors"])
    names = [e["ename"] for e in rows["cell-036"]["errors"]]
    assert names == ["NameError"] and "m_bar" in rows["cell-036"]["errors"][0]["evalue"], rows["cell-036"]["errors"]

```
- Лог:
```
tests/test_B13_P5.py::test_inv_4_assignment_checks_fail_on_stubs PASSED  [100%]
Значения (копия без ячеек solution; ошибки по ячейкам):
  cell-007, cell-012, cell-017, cell-022, cell-031: NotImplementedError (своя заглушка)
  cell-036: NameError «m_bar is not defined» (зависит от cell-017, которая упала на заглушке)
  прочие ячейки-зависимости: NameError (cell-024, cell-027, cell-039) — не входят в проверку теста
```

### INV-5: числа markdown против выводов ячеек (numcheck), запрещённые регэкспы и П6

Формулировка: Каждое десятичное число в markdown блоков 1–6 и эталона находится по значению в выводах ячеек-источников (tests/numcheck.py); исключения — параметры постановки; OLD-регэксп из test_B01 не встречается; «П6» не упоминается до появления папки П6. Дополнение: целые ≥ 10 тоже сверяются (информационно).

#### test_inv_5_decimal_numbers_confirmed_by_named_cells

- Тест: `tests/test_B13_P5.py::test_inv_5_decimal_numbers_confirmed_by_named_cells`
- Статус: PASS
- Код теста:
```python
ROOT = Path(__file__).resolve().parents[1]


P5 = ROOT / "1. Дизайн и анализ экспериментов" / "П5. Кластерные AB тесты на практике"


NB = P5 / "practice.ipynb"


EXEMPT_DEC = {"0.05", "0.8", "0.6"}


DERIVS = ("id", "pct", "neg", "abs")


def _src(cell):
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def _cells():
    return json.loads(NB.read_text(encoding="utf-8"))["cells"]


def _clean_md(src):
    s = re.sub(r"\$\$.*?\$\$", " ", src, flags=re.S)
    s = re.sub(r"\$[^$\n]*\$", " ", s)
    s = re.sub(r"\]\(https?://[^)]*\)", "]", s)
    s = re.sub(r"<[^>]+>", " ", s)
    return s


DEC_RE = re.compile(r"(?<![\w.])\d+\.\d+(?![\w]|\.\d)")


def _checked_md_cells(cells):
    """Markdown блоков 1–6 и эталона: от заголовка блока 1 (cells[9]) до «Итогов» (cells[44])."""
    return [(i, c) for i, c in enumerate(cells) if c["cell_type"] == "markdown" and 9 <= i <= 44]


def _block_of(cells, i):
    """Номер блока (1–6) по последнему заголовку «## N.» не позже ячейки i."""
    n = 0
    for j in range(i + 1):
        m = re.match(r"## (\d)\.", _src(cells[j]).lstrip()) if cells[j]["cell_type"] == "markdown" else None
        if m:
            n = int(m.group(1))
    return n


def _sources(cells, i):
    """Ячейки-источники для markdown i: все code-ячейки до i и code-ячейки того же блока после i
    (вывод, который текст описывает прямо перед ним, например квантили в блоке 3)."""
    blk = _block_of(cells, i)
    after = [x for j, x in enumerate(cells) if j > i and x["cell_type"] == "code" and _block_of(cells, j) == blk]
    return [x for x in cells[:i] if x["cell_type"] == "code"] + after


def test_inv_5_decimal_numbers_confirmed_by_named_cells():
    """INV-5: каждое десятичное число в markdown блоков 1–6 и эталона находится по значению в выводах
    ячеек-источников (tests/numcheck.py; источники — _sources: code-ячейки до и внутри того же блока);
    исключения — параметры постановки (0.05, 0.8, 0.6)."""
    cells = _cells()
    bad, total = [], 0
    for i, c in _checked_md_cells(cells):
        srcs = _sources(cells, i)
        for m in DEC_RE.finditer(_clean_md(_src(c))):
            tok = m.group(0)
            if tok in EXEMPT_DEC:
                continue
            total += 1
            if not numcheck.confirm(tok, srcs, DERIVS):
                bad.append((i, tok))
    assert total > 0
    assert not bad, f"непроверенные десятичные числа (ячейка, число): {bad}"

```
- Лог:
```
tests/test_B13_P5.py::test_inv_5_decimal_numbers_confirmed_by_named_cells PASSED [ 63%]
Значения: проверено десятичных чисел в markdown блоков 1–6 и эталона (без параметров 0.05, 0.8, 0.6): 58; не подтверждено: 0.
  Контроль детектора (ad hoc, не тест): numcheck.confirm('0.0004') = True, confirm('0.0005') = False (подменённое);
  confirm('69.0', ячейка 31, pct) = True, confirm('68.0') = False.
```

#### test_inv_5_integers_at_least_10_confirmed_by_named_cells

- Тест: `tests/test_B13_P5.py::test_inv_5_integers_at_least_10_confirmed_by_named_cells`
- Статус: PASS
- Код теста:
```python
ROOT = Path(__file__).resolve().parents[1]


P5 = ROOT / "1. Дизайн и анализ экспериментов" / "П5. Кластерные AB тесты на практике"


NB = P5 / "practice.ipynb"


EXEMPT_INT = {"40", "20", "500", "1000", "90", "1", "5", "10", "15"}


DERIVS = ("id", "pct", "neg", "abs")


def _src(cell):
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def _cells():
    return json.loads(NB.read_text(encoding="utf-8"))["cells"]


def _clean_md(src):
    s = re.sub(r"\$\$.*?\$\$", " ", src, flags=re.S)
    s = re.sub(r"\$[^$\n]*\$", " ", s)
    s = re.sub(r"\]\(https?://[^)]*\)", "]", s)
    s = re.sub(r"<[^>]+>", " ", s)
    return s


DEC_RE = re.compile(r"(?<![\w.])\d+\.\d+(?![\w]|\.\d)")


INT_RE = re.compile(r"(?<![\w.,])\d+(?![\w.,])")


def _checked_md_cells(cells):
    """Markdown блоков 1–6 и эталона: от заголовка блока 1 (cells[9]) до «Итогов» (cells[44])."""
    return [(i, c) for i, c in enumerate(cells) if c["cell_type"] == "markdown" and 9 <= i <= 44]


def _block_of(cells, i):
    """Номер блока (1–6) по последнему заголовку «## N.» не позже ячейки i."""
    n = 0
    for j in range(i + 1):
        m = re.match(r"## (\d)\.", _src(cells[j]).lstrip()) if cells[j]["cell_type"] == "markdown" else None
        if m:
            n = int(m.group(1))
    return n


def _sources(cells, i):
    """Ячейки-источники для markdown i: все code-ячейки до i и code-ячейки того же блока после i
    (вывод, который текст описывает прямо перед ним, например квантили в блоке 3)."""
    blk = _block_of(cells, i)
    after = [x for j, x in enumerate(cells) if j > i and x["cell_type"] == "code" and _block_of(cells, j) == blk]
    return [x for x in cells[:i] if x["cell_type"] == "code"] + after


def test_inv_5_integers_at_least_10_confirmed_by_named_cells():
    """INV-5 (дополнение, не из буквы спеки): целые ≥ 10 в тех же ячейках (не параметры, не минуты блоков,
    не номера вопросов и заданий) тоже находятся в выводах. Результаты — в отчёте."""
    cells = _cells()
    bad, total = [], 0
    for i, c in _checked_md_cells(cells):
        srcs = _sources(cells, i)
        txt = DEC_RE.sub(" ", _clean_md(_src(c)))
        txt = re.sub(r"\(\d+ мин\)", " ", txt)
        txt = re.sub(r"\*\*\d\.", " ", txt)
        txt = re.sub(r"Задание \d", " ", txt)
        txt = re.sub(r"\(\d{4}\)", " ", txt)  # годы в ссылках на литературу
        for m in INT_RE.finditer(txt):
            tok = m.group(0)
            if int(tok) < 10 or tok in EXEMPT_INT:
                continue
            total += 1
            if not numcheck.confirm(tok, srcs, DERIVS):
                bad.append((i, tok))
    assert not bad, f"целые без подтверждения (ячейка, число): {bad}"

```
- Лог:
```
tests/test_B13_P5.py::test_inv_5_integers_at_least_10_confirmed_by_named_cells PASSED [ 68%]
Значения: проверено целых ≥ 10 (без параметров, минут блоков, номеров вопросов, годов в скобках): 24; не подтверждено: 0.
```

#### test_inv_5_no_old_regex_in_markdown_and_no_p6

- Тест: `tests/test_B13_P5.py::test_inv_5_no_old_regex_in_markdown_and_no_p6`
- Статус: PASS
- Код теста:
```python
ROOT = Path(__file__).resolve().parents[1]


P5 = ROOT / "1. Дизайн и анализ экспериментов" / "П5. Кластерные AB тесты на практике"


README = P5 / "README.md"


NB = P5 / "practice.ipynb"


DATA = P5 / "data"


GEN = DATA / "generate_data.py"


OLD = r"(?:1\.0[1-8]|2\.0[1-9]|2\.1[01]|3\.0[12])"  # регэксп OLD из test_B01 (INV-5 спеки)


def _src(cell):
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def _cells():
    return json.loads(NB.read_text(encoding="utf-8"))["cells"]


def test_inv_5_no_old_regex_in_markdown_and_no_p6():
    """INV-5: в markdown П5 (README и ноутбук) нет совпадений с OLD из test_B01; нет «П6», пока папки П6 нет."""
    md = README.read_text(encoding="utf-8") + "\n" + "\n".join(_src(c) for c in _cells() if c["cell_type"] == "markdown")
    assert not re.search(r"(?<![\d.])" + OLD + r"(?!\d)", md), re.search(r"(?<![\d.])" + OLD + r"(?!\d)", md)
    p6 = list((ROOT / "1. Дизайн и анализ экспериментов").glob("П6*"))
    if not p6:
        folder_text = (README.read_text(encoding="utf-8") + NB.read_text(encoding="utf-8")
                       + GEN.read_text(encoding="utf-8"))
        assert "П6" not in folder_text, "упоминание П6 в П5 до появления папки П6"

```
- Лог:
```
tests/test_B13_P5.py::test_inv_5_no_old_regex_in_markdown_and_no_p6 PASSED [ 72%]
```

### INV-6: переходный учёт (R1, hours_canon, README курса, PLAN.md, RESERVED_SEMINARS)

Формулировка: hours_canon.PAIRS[П5] == 1, П5 не в PLANNED_PAIRS, П5 в SEMINARS; строка «| П5 | … | 1.5 | 12 | ✅ |» и M5 = «11 → 12 → П3 → П5» в README курса; строка «| I.П5 |» в PLAN.md (1.5, I.12, ✅); RESERVED_SEMINARS == {П6}. Опора — только 12 (решение формана 1).

#### test_inv_6_hours_canon_transitional_state

- Тест: `tests/test_B13_P5.py::test_inv_6_hours_canon_transitional_state`
- Статус: PASS
- Код теста:
```python
def test_inv_6_hours_canon_transitional_state():
    """INV-6: hours_canon.PAIRS['П5'] == 1; 'П5' не в PLANNED_PAIRS; 'П5' в SEMINARS; PLANNED_PAIRS == {'П6'}."""
    assert hours_canon.PAIRS["П5"] == 1
    assert "П5" not in hours_canon.PLANNED_PAIRS
    assert "П5" in hours_canon.SEMINARS
    assert set(hours_canon.PLANNED_PAIRS) == {"П6"}, hours_canon.PLANNED_PAIRS

```
- Лог:
```
tests/test_B13_P5.py::test_inv_6_hours_canon_transitional_state PASSED   [ 77%]
```

#### test_inv_6_course_readme_row_m5_and_objem

- Тест: `tests/test_B13_P5.py::test_inv_6_course_readme_row_m5_and_objem`
- Статус: PASS
- Код теста:
```python
ROOT = Path(__file__).resolve().parents[1]


COURSE_README = ROOT / "1. Дизайн и анализ экспериментов" / "README.md"


def test_inv_6_course_readme_row_m5_and_objem():
    """INV-6: в README курса строка «| П5 | Кластерные A/B тесты на практике | 1.5 | 12 | ✅ |» (опора 12 по
    решению формана 1), M5 = «11 → 12 → П3 → П5»; строка «Объём» равна канону."""
    lines = COURSE_README.read_text(encoding="utf-8").splitlines()
    assert "| П5 | Кластерные A/B тесты на практике | 1.5 | 12 | ✅ |" in lines
    assert "11 → 12 → П3 → П5" in lines
    objem = [ln for ln in lines if ln.startswith("**Объём:**")]
    assert objem == [hours_canon.OBJEM_LINE], objem

```
- Лог:
```
tests/test_B13_P5.py::test_inv_6_course_readme_row_m5_and_objem PASSED   [ 81%]
```

#### test_inv_6_plan_row_hours_dependency_status

- Тест: `tests/test_B13_P5.py::test_inv_6_plan_row_hours_dependency_status`
- Статус: PASS
- Код теста:
```python
ROOT = Path(__file__).resolve().parents[1]


PLAN = ROOT / "PLAN.md"


def test_inv_6_plan_row_hours_dependency_status():
    """INV-6: в PLAN.md одна строка «| I.П5 |»: время 1.5, «Опирается на» I.12 (решение формана 1), статус ✅."""
    rows = [ln for ln in PLAN.read_text(encoding="utf-8").splitlines() if ln.startswith("| I.П5 |")]
    assert len(rows) == 1, rows
    cols = [c.strip() for c in rows[0].strip().strip("|").split("|")]
    assert cols[3] == "1.5", cols
    assert cols[4] == "I.12", cols
    assert cols[-1] == "✅", cols
    assert "11 → 12 → П3 → П5" in PLAN.read_text(encoding="utf-8").splitlines()

```
- Лог:
```
tests/test_B13_P5.py::test_inv_6_plan_row_hours_dependency_status PASSED [ 86%]
```

#### test_inv_6_reserved_seminars_is_p6

- Тест: `tests/test_B13_P5.py::test_inv_6_reserved_seminars_is_p6`
- Статус: PASS
- Код теста:
```python
TESTS = Path(__file__).resolve().parent


META = TESTS / "test_meta_structure.py"


def test_inv_6_reserved_seminars_is_p6():
    """INV-6: RESERVED_SEMINARS в test_meta_structure.py == {'П6'} (смена ожидаемого состояния, R1)."""
    tree = ast.parse(META.read_text(encoding="utf-8"))
    vals = [ast.literal_eval(n.value) for n in tree.body
            if isinstance(n, ast.Assign) and any(getattr(t, "id", None) == "RESERVED_SEMINARS" for t in n.targets)]
    assert vals == [{"П6"}], vals

```
- Лог:
```
tests/test_B13_P5.py::test_inv_6_reserved_seminars_is_p6 PASSED          [ 90%]
```

### ADR 0031 и ADR 0004 (бриф формана; в INV-списке спеки отдельно не перечислены)

Формулировка: ADR 0031: принято, D1–D5, опора 12, hours_canon. ADR 0004: M5 = «11 → 12 → П3 → П5», раздел «Ревизия «B13-P5»», в «Планируемых местах» только П6.

#### test_adr_0031_exists_with_decisions_d1_d5

- Тест: `tests/test_B13_P5.py::test_adr_0031_exists_with_decisions_d1_d5`
- Статус: PASS
- Код теста:
```python
ROOT = Path(__file__).resolve().parents[1]


ADR31 = ROOT / "docs" / "decisions" / "0031-p5-p6-seminar-generators.md"


def test_adr_0031_exists_with_decisions_d1_d5():
    """ADR 0031: файл есть, статус «принято», решения D1–D5, опора 12 по мандату, переходный учёт (D4)."""
    text = ADR31.read_text(encoding="utf-8")
    assert "**Статус:** принято" in text
    for d in ["D1.", "D2.", "D3.", "D4.", "D5."]:
        assert f"**{d}" in text, d
    assert "опора 12" in text or "Опора 12" in text
    assert "hours_canon" in text

```
- Лог:
```
tests/test_B13_P5.py::test_adr_0031_exists_with_decisions_d1_d5 PASSED   [ 95%]
```

#### test_adr_0004_revision_and_m5_order

- Тест: `tests/test_B13_P5.py::test_adr_0004_revision_and_m5_order`
- Статус: PASS
- Код теста:
```python
ROOT = Path(__file__).resolve().parents[1]


ADR4 = ROOT / "docs" / "decisions" / "0004-learning-order.md"


def test_adr_0004_revision_and_m5_order():
    """ADR 0004: таблица M5 = «11 → 12 → П3 → П5»; раздел «Ревизия «B13-P5»» с новым правилом порядка;
    в «Планируемых местах» нет П5 (только П6)."""
    lines = ADR4.read_text(encoding="utf-8").splitlines()
    assert "| M5 | Сложные единицы рандомизации | 11 → 12 → П3 → П5 |" in lines
    assert any(ln.startswith("### Ревизия «B13-P5»") for ln in lines)
    start = lines.index("### Планируемые места будущих семинаров")
    end = next(i for i in range(start + 1, len(lines)) if lines[i].startswith("#"))
    planned = [ln for ln in lines[start:end] if ln.startswith("- ")]
    assert any(ln.startswith("- П6 — в M6") for ln in planned), planned
    assert not any(ln.startswith("- П5") for ln in planned), planned

```
- Лог:
```
tests/test_B13_P5.py::test_adr_0004_revision_and_m5_order PASSED         [100%]
```

## Отступления от спеки и выбранные трактовки

1. **Опора «12», не «02, 06, 12».** Решение формана 1 (`specs/B13-P5.md`, раздел «Решения формана»): паспорт, cells[0], README курса, PLAN.md, hours_canon — «Опирается на: 12». Тесты INV-1/INV-6 проверяют «12». Упоминания 02 и 06 в тексте — как контекст, не как опора.
2. **Полоса C5 — [0.025; 0.0838]** (пересечение, п. 4 решения формана 2), а не буквальные [0.025; 0.085] из INV-3. В тесте — `round(hi, 4) == 0.0838`.
3. **Ключ `placebo_seed`** в truth.csv допускается сверх обязательного списка (п. 4 решения формана 2). Тест требует ровно обязательные ключи плюс `placebo_seed`.
4. **`jupyter nbconvert --execute` не использован.** В `.venv-tests` нет nbconvert (ADR 0028 фиксирует список зависимостей). Исполнение — через nbclient 0.11.0 в подпроцессе `python -I -c` с `stdin=DEVNULL`, таймаут 300 с, per-cell 60 с, во временной копии папки П5. Эквивалентно по смыслу INV-4, но команда в спеке другая.
5. **Механизм заданий.** Блок 3: между «Проверкой» (cell-022) и «Разбором» (cell-025) стоят текст и вычисление эмпирического DE (cell-023/024). Тест допускает до 2 ячеек между ними и фиксирует это как отступление; в остальных блоках «Проверка» → «Разбор» подряд.
6. **Пересчёт cell-036 в копии без решений** падает с NameError (m_bar из cell-017), а не с NotImplementedError: зависимость от заглушки блока 2. Тест проверяет, что ячейка падает, и что причина — m_bar; это не проходит «по заглушке» в буквальном смысле, но не проходит и не выдаёт «зелёного».
7. **Целые числа** проверяются тестом дополнительно (≥ 10). Спека требует только десятичные; целые малые (счётчики «5 критериев», «0/1/2») не сверяются — это структурные числа, а не результаты.
8. **Группа numcheck-производных** `id, pct, neg, abs` (как допускает tests/numcheck.py): число считается подтверждённым, если совпадает с выводом до знака, в процентах или по модулю; допуск — половина последнего знака текста.
9. **CR1 при k = 40 слегка либерален** (7.5% на SEED — проверено тестом по truth; 6.3% безусловно — число из отчёта кодера, я его не воспроизводил), текст П5 это говорит явно (решение формана 2, п. 4). В тексте П5 слово «уровень» встречается в блоке 3, пункт (а), о агрегации: «как он держит уровень в этом генераторе, проверим в блоке 4» (grep по ноутбуку); формулировки «CR1 держит уровень» нет.
10. **Устойчивость** (INV-3): один seed из 20 даёт кластерную долю 0.1067 (> 0.10). Условие спеки — по медиане, поэтому тест проходит; для отчёта это наблюдение, не нарушение.

## История прогонов (прозрачность)

Бриф формана просит «прогнать один раз». Фактически было три прогона: два исправления тестового кода и финальные прогоны. Логи сохранены.
- Прогон 1 (не-slow): 21 passed, 1 failed — `test_inv_5_decimal_numbers_confirmed_by_named_cells`: тест брал источники только из ячеек до markdown; квантили 0.5% и 99.5% из блока 3 напечатаны в ячейке, идущей ПОСЛЕ описания. Исправлено в тесте (источники — code-ячейки того же блока после markdown). Код ноутбука не менялся.
- Прогон 1 (slow): 3 passed, 2 failed — (а) `statsmodels.formula.api` не имеет `OLS` (ошибка теста: нужен `statsmodels.api`); (б) ожидание «все пять «Проверок» и cell-036 падают с NotImplementedError» было слишком строгим: cell-036 падает раньше с NameError из-за зависимости от заглушки блока 2. Исправлено в тесте, с объяснением в docstring.
- Финальные прогоны: не-slow — 22 passed, 5 deselected (log: final_fast.log); slow — 5 passed, 22 deselected (log: final_slow.log). Логи прогонов до исправлений приложены ниже в сокращённом виде (раздел «Полный лог»).

## Детекторы на BASE (родитель e9af4f7 = b3cb9b0)

Файл `tests/test_B13_P5.py` (финальная версия) запущен на дереве `git archive b3cb9b0` (без изменения репозитория). Ожидалось: красные на BASE. Результат: 25 failed + 2 errors, то есть все 27 тестов красные.
- Большинство — `FileNotFoundError`/AssertionError «нет файла» (папки П5 нет на BASE).
- Детекторы учёта (не только отсутствие папки): `test_inv_6_hours_canon_transitional_state` — `KeyError` на `hours_canon.PAIRS['П5']`; `test_inv_6_course_readme_row_m5_and_objem` — нет строки П5 и «11 → 12 → П3 → П5» в README курса; `test_inv_6_plan_row_hours_dependency_status` — нет строки `| I.П5 |`; `test_inv_6_reserved_seminars_is_p6` — на BASE RESERVED_SEMINARS = {"П5", "П6"} (test_meta_structure.py:17 в b3cb9b0), то есть не равно {П6}; `test_adr_0004_revision_and_m5_order` — нет раздела «Ревизия «B13-P5»» и строки M5.
- Вывод: тесты не являются «зелёными по умолчанию» — на BASE они все красные.

## Непокрытые инварианты и границы проверки

- **Содержание Разборов, рубрики и ответов «Проверьте себя»** — машинно не проверяется: тест видит структуру (≥ 4 details, 5 строк, один «ключевой»), но не правильность ответов B/B/C/B и не качество рубрики. Нужна ручная рецензия ревьюера.
- **Формулировки математической корректности** (например, «примерно в sqrt(DE)», «DE — нижняя оценка при неравных размерах», «CR1 слегка либерален, а не теорема») — текстовый смысл не проверяется машинно. Проверены только числа.
- **Исполняемость в буквальном виде** (`jupyter nbconvert --execute`) — не выполнена, см. отступление 4.
- **Устойчивость на 20 seed** — проверена только медианами, как написано в спеке; разброс (до 0.1067) тестом не ограничен.
- **Полный корпус `pytest tests/`** не гонялся (поручение формана); структурные тесты соседних задач (B01, B02, B03, B07a, B08, B29, B30, meta) зелёные по прогонам коммита e9af4f7 (отчёт кодера), в этом отчёте не переподтверждались.
- **Целые < 10** и числа в именах ячеек/кодах (например, `1.0`) не сверяются.

## Полный лог прогона

### Не-slow (`-m "not slow" -v`), финальный прогон

```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 27 items / 5 deselected / 22 selected

tests/test_B13_P5.py::test_inv_1_files_exist PASSED                      [  4%]
tests/test_B13_P5.py::test_inv_1_h1_and_passport_line PASSED             [  9%]
tests/test_B13_P5.py::test_inv_1_block_headings_minutes_sum_90 PASSED    [ 13%]
tests/test_B13_P5.py::test_inv_1_proverte_sebya_heading_has_4plus_details PASSED [ 18%]
tests/test_B13_P5.py::test_inv_1_rubric_five_criteria_one_key PASSED     [ 22%]
tests/test_B13_P5.py::test_inv_1_etalon_details_after_rubric PASSED      [ 27%]
tests/test_B13_P5.py::test_inv_1_code_has_cov_type_cluster PASSED        [ 31%]
tests/test_B13_P5.py::test_inv_1_markdown_refers_to_lecture12 PASSED     [ 36%]
tests/test_B13_P5.py::test_inv_1_code_imports_whitelist PASSED           [ 40%]
tests/test_B13_P5.py::test_inv_1_assignment_mechanism_per_task PASSED    [ 45%]
tests/test_B13_P5.py::test_inv_2a_generator_reproducible_bytes PASSED    [ 50%]
tests/test_B13_P5.py::test_inv_2b_truth_keys_seed_and_recomputed_values PASSED [ 54%]
tests/test_B13_P5.py::test_inv_2c_csv_columns_unique_and_20_20 PASSED    [ 59%]
tests/test_B13_P5.py::test_inv_5_decimal_numbers_confirmed_by_named_cells PASSED [ 63%]
tests/test_B13_P5.py::test_inv_5_integers_at_least_10_confirmed_by_named_cells PASSED [ 68%]
tests/test_B13_P5.py::test_inv_5_no_old_regex_in_markdown_and_no_p6 PASSED [ 72%]
tests/test_B13_P5.py::test_inv_6_hours_canon_transitional_state PASSED   [ 77%]
tests/test_B13_P5.py::test_inv_6_course_readme_row_m5_and_objem PASSED   [ 81%]
tests/test_B13_P5.py::test_inv_6_plan_row_hours_dependency_status PASSED [ 86%]
tests/test_B13_P5.py::test_inv_6_reserved_seminars_is_p6 PASSED          [ 90%]
tests/test_B13_P5.py::test_adr_0031_exists_with_decisions_d1_d5 PASSED   [ 95%]
tests/test_B13_P5.py::test_adr_0004_revision_and_m5_order PASSED         [100%]

======================= 22 passed, 5 deselected in 6.60s =======================
```

### Slow (`-m slow -v`), финальный прогон

```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 27 items / 22 deselected / 5 selected

tests/test_B13_P5.py::test_inv_3_generator_runs_c0_c5_without_exceptions PASSED [ 20%]
tests/test_B13_P5.py::test_inv_3_placebo_rates_recomputed_and_c5_bounds PASSED [ 40%]
tests/test_B13_P5.py::test_inv_3_stability_20_seeds PASSED               [ 60%]
tests/test_B13_P5.py::test_inv_4_notebook_executes_without_errors PASSED [ 80%]
tests/test_B13_P5.py::test_inv_4_assignment_checks_fail_on_stubs PASSED  [100%]

====================== 5 passed, 22 deselected in 17.04s =======================
```

### Прогон 1 (до исправлений тестов), не-slow — сокращённо

```
tests/test_B13_P5.py::test_inv_1_files_exist PASSED                      [  4%]
tests/test_B13_P5.py::test_inv_1_h1_and_passport_line PASSED             [  9%]
tests/test_B13_P5.py::test_inv_1_block_headings_minutes_sum_90 PASSED    [ 13%]
tests/test_B13_P5.py::test_inv_1_proverte_sebya_heading_has_4plus_details PASSED [ 18%]
tests/test_B13_P5.py::test_inv_1_rubric_five_criteria_one_key PASSED     [ 22%]
tests/test_B13_P5.py::test_inv_1_etalon_details_after_rubric PASSED      [ 27%]
tests/test_B13_P5.py::test_inv_1_code_has_cov_type_cluster PASSED        [ 31%]
tests/test_B13_P5.py::test_inv_1_markdown_refers_to_lecture12 PASSED     [ 36%]
tests/test_B13_P5.py::test_inv_1_code_imports_whitelist PASSED           [ 40%]
tests/test_B13_P5.py::test_inv_1_assignment_mechanism_per_task PASSED    [ 45%]
tests/test_B13_P5.py::test_inv_2a_generator_reproducible_bytes PASSED    [ 50%]
tests/test_B13_P5.py::test_inv_2b_truth_keys_seed_and_recomputed_values PASSED [ 54%]
tests/test_B13_P5.py::test_inv_2c_csv_columns_unique_and_20_20 PASSED    [ 59%]
tests/test_B13_P5.py::test_inv_5_decimal_numbers_confirmed_by_named_cells FAILED [ 63%]
tests/test_B13_P5.py::test_inv_5_integers_at_least_10_confirmed_by_named_cells PASSED [ 68%]
tests/test_B13_P5.py::test_inv_5_no_old_regex_in_markdown_and_no_p6 PASSED [ 72%]
tests/test_B13_P5.py::test_inv_6_hours_canon_transitional_state PASSED   [ 77%]
tests/test_B13_P5.py::test_inv_6_course_readme_row_m5_and_objem PASSED   [ 81%]
tests/test_B13_P5.py::test_inv_6_plan_row_hours_dependency_status PASSED [ 86%]
tests/test_B13_P5.py::test_inv_6_reserved_seminars_is_p6 PASSED          [ 90%]
tests/test_B13_P5.py::test_adr_0031_exists_with_decisions_d1_d5 PASSED   [ 95%]
tests/test_B13_P5.py::test_adr_0004_revision_and_m5_order PASSED         [100%]
E       AssertionError: непроверенные десятичные числа (ячейка, число): [(23, '99.5')]
tests/test_B13_P5.py:453: AssertionError
FAILED tests/test_B13_P5.py::test_inv_5_decimal_numbers_confirmed_by_named_cells
================== 1 failed, 21 passed, 5 deselected in 5.82s ==================
```

### Детекторы на BASE, полный вывод

```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /tmp/claude-0/s/784499173140/scratchpad/base
plugins: platformdirs-4.14.8
collecting ... collected 27 items

tests/test_B13_P5.py::test_inv_1_files_exist FAILED                      [  3%]
tests/test_B13_P5.py::test_inv_1_h1_and_passport_line FAILED             [  7%]
tests/test_B13_P5.py::test_inv_1_block_headings_minutes_sum_90 FAILED    [ 11%]
tests/test_B13_P5.py::test_inv_1_proverte_sebya_heading_has_4plus_details FAILED [ 14%]
tests/test_B13_P5.py::test_inv_1_rubric_five_criteria_one_key FAILED     [ 18%]
tests/test_B13_P5.py::test_inv_1_etalon_details_after_rubric FAILED      [ 22%]
tests/test_B13_P5.py::test_inv_1_code_has_cov_type_cluster FAILED        [ 25%]
tests/test_B13_P5.py::test_inv_1_markdown_refers_to_lecture12 FAILED     [ 29%]
tests/test_B13_P5.py::test_inv_1_code_imports_whitelist FAILED           [ 33%]
tests/test_B13_P5.py::test_inv_1_assignment_mechanism_per_task FAILED    [ 37%]
tests/test_B13_P5.py::test_inv_2a_generator_reproducible_bytes FAILED    [ 40%]
tests/test_B13_P5.py::test_inv_2b_truth_keys_seed_and_recomputed_values FAILED [ 44%]
tests/test_B13_P5.py::test_inv_2c_csv_columns_unique_and_20_20 FAILED    [ 48%]
tests/test_B13_P5.py::test_inv_3_generator_runs_c0_c5_without_exceptions FAILED [ 51%]
tests/test_B13_P5.py::test_inv_3_placebo_rates_recomputed_and_c5_bounds FAILED [ 55%]
tests/test_B13_P5.py::test_inv_3_stability_20_seeds FAILED               [ 59%]
tests/test_B13_P5.py::test_inv_4_notebook_executes_without_errors ERROR  [ 62%]
tests/test_B13_P5.py::test_inv_4_assignment_checks_fail_on_stubs ERROR   [ 66%]
tests/test_B13_P5.py::test_inv_5_decimal_numbers_confirmed_by_named_cells FAILED [ 70%]
tests/test_B13_P5.py::test_inv_5_integers_at_least_10_confirmed_by_named_cells FAILED [ 74%]
tests/test_B13_P5.py::test_inv_5_no_old_regex_in_markdown_and_no_p6 FAILED [ 77%]
tests/test_B13_P5.py::test_inv_6_hours_canon_transitional_state FAILED   [ 81%]
tests/test_B13_P5.py::test_inv_6_course_readme_row_m5_and_objem FAILED   [ 85%]
tests/test_B13_P5.py::test_inv_6_plan_row_hours_dependency_status FAILED [ 88%]
tests/test_B13_P5.py::test_inv_6_reserved_seminars_is_p6 FAILED          [ 92%]
tests/test_B13_P5.py::test_adr_0031_exists_with_decisions_d1_d5 FAILED   [ 96%]
tests/test_B13_P5.py::test_adr_0004_revision_and_m5_order FAILED         [100%]

==================================== ERRORS ====================================
________ ERROR at setup of test_inv_4_notebook_executes_without_errors _________
E   AssertionError: Traceback (most recent call last):
        File "<string>", line 9, in <module>
        File "/usr/lib/python3.12/shutil.py", line 598, in copytree
          with os.scandir(src) as itr:
               ^^^^^^^^^^^^^^^
      FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике'
      
    assert 1 == 0
     +  where 1 = CompletedProcess(args=['/root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12', '-I', '-c', '\nimport json, shutil, sys, tempfile, pathlib\nfrom datetime import datetime\nimport nbformat\nfrom nbclient import NotebookClient\nsrc, out = sys.argv[1], sys.argv[2]\nwork = pathlib.Path(tempfile.mkdtemp())\ndst = work / "P5"\nshutil.copytree(src, dst)\ndef run(nb, tag):\n    client = NotebookClient(nb, timeout=60, kernel_name="python3", allow_errors=True,\n                            resources={"metadata": {"path": str(dst)}})\n    client.execute()\n    rows = []\n    for c in nb.cells:\n        if c.cell_type != "code":\n            continue\n        ex = c.get("metadata", {}).get("execution", {})\n        t0, t1 = ex.get("iopub.execute_input"), ex.get("shell.execute_reply")\n        dur = None\n        if t0 and t1:\n            dur = (datetime.fromisoformat(t1.replace("Z", "+00:00")) - datetime.fromisoformat(t0.replace("Z", "+00:00"))).total_seconds()\n        errs = [{"ename": o.get("ename"), "evalue": o.get("evalue")} for o in c.get("outputs", [])\n                if o.get("output_type") == "error"]\n        rows.append({"id": c.get("id"), "dur": dur, "errors": errs})\n    return rows\nnb = nbformat.read(str(dst / "practice.ipynb"), as_version=4)\nfull = run(nb, "full")\nstub = nbformat.read(str(dst / "practice.ipynb"), as_version=4)\nstub.cells = [c for c in stub.cells if "solution" not in c.get("metadata", {}).get("tags", [])]\nstubres = run(stub, "stub")\njson.dump({"full": full, "stub": stubres}, open(out, "w", encoding="utf-8"), ensure_ascii=False)\nshutil.rmtree(work, ignore_errors=True)\n', '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике', '/tmp/pytest-of-root/pytest-7215/nbrun0/runs.json'], returncode=1, stdout='', stderr='Traceback (most recent call last):\n  File "<string>", line 9, in <module>\n  File "/usr/lib/python3.12/shutil.py", line 598, in copytree\n    with os.scandir(src) as itr:\n         ^^^^^^^^^^^^^^^\nFileNotFoundError: [Errno 2] No such file or directory: \'/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике\'\n').returncode
_________ ERROR at setup of test_inv_4_assignment_checks_fail_on_stubs _________
E   AssertionError: Traceback (most recent call last):
        File "<string>", line 9, in <module>
        File "/usr/lib/python3.12/shutil.py", line 598, in copytree
          with os.scandir(src) as itr:
               ^^^^^^^^^^^^^^^
      FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике'
      
    assert 1 == 0
     +  where 1 = CompletedProcess(args=['/root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12', '-I', '-c', '\nimport json, shutil, sys, tempfile, pathlib\nfrom datetime import datetime\nimport nbformat\nfrom nbclient import NotebookClient\nsrc, out = sys.argv[1], sys.argv[2]\nwork = pathlib.Path(tempfile.mkdtemp())\ndst = work / "P5"\nshutil.copytree(src, dst)\ndef run(nb, tag):\n    client = NotebookClient(nb, timeout=60, kernel_name="python3", allow_errors=True,\n                            resources={"metadata": {"path": str(dst)}})\n    client.execute()\n    rows = []\n    for c in nb.cells:\n        if c.cell_type != "code":\n            continue\n        ex = c.get("metadata", {}).get("execution", {})\n        t0, t1 = ex.get("iopub.execute_input"), ex.get("shell.execute_reply")\n        dur = None\n        if t0 and t1:\n            dur = (datetime.fromisoformat(t1.replace("Z", "+00:00")) - datetime.fromisoformat(t0.replace("Z", "+00:00"))).total_seconds()\n        errs = [{"ename": o.get("ename"), "evalue": o.get("evalue")} for o in c.get("outputs", [])\n                if o.get("output_type") == "error"]\n        rows.append({"id": c.get("id"), "dur": dur, "errors": errs})\n    return rows\nnb = nbformat.read(str(dst / "practice.ipynb"), as_version=4)\nfull = run(nb, "full")\nstub = nbformat.read(str(dst / "practice.ipynb"), as_version=4)\nstub.cells = [c for c in stub.cells if "solution" not in c.get("metadata", {}).get("tags", [])]\nstubres = run(stub, "stub")\njson.dump({"full": full, "stub": stubres}, open(out, "w", encoding="utf-8"), ensure_ascii=False)\nshutil.rmtree(work, ignore_errors=True)\n', '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике', '/tmp/pytest-of-root/pytest-7215/nbrun0/runs.json'], returncode=1, stdout='', stderr='Traceback (most recent call last):\n  File "<string>", line 9, in <module>\n  File "/usr/lib/python3.12/shutil.py", line 598, in copytree\n    with os.scandir(src) as itr:\n         ^^^^^^^^^^^^^^^\nFileNotFoundError: [Errno 2] No such file or directory: \'/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике\'\n').returncode
=================================== FAILURES ===================================
E   AssertionError: нет файла: 1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/README.md
    assert False
     +  where False = is_file()
     +    where is_file = PosixPath('/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/README.md').is_file
/tmp/claude-0/s/784499173140/scratchpad/base/tests/test_B13_P5.py:96: AssertionError: нет файла: 1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/README.md
E   FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/README.md'
/usr/lib/python3.12/pathlib.py:1015: FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/README.md'
E   FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/practice.ipynb'
/usr/lib/python3.12/pathlib.py:1015: FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/practice.ipynb'
E   FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/practice.ipynb'
/usr/lib/python3.12/pathlib.py:1015: FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/practice.ipynb'
E   FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/practice.ipynb'
/usr/lib/python3.12/pathlib.py:1015: FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/practice.ipynb'
E   FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/practice.ipynb'
/usr/lib/python3.12/pathlib.py:1015: FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/practice.ipynb'
E   FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/practice.ipynb'
/usr/lib/python3.12/pathlib.py:1015: FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/practice.ipynb'
E   FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/practice.ipynb'
/usr/lib/python3.12/pathlib.py:1015: FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/practice.ipynb'
E   FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/practice.ipynb'
/usr/lib/python3.12/pathlib.py:1015: FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/practice.ipynb'
E   FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/practice.ipynb'
/usr/lib/python3.12/pathlib.py:1015: FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/practice.ipynb'
E   AssertionError: /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12: can't open file '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/data/generate_data.py': [Errno 2] No such file or directory
      
    assert 2 == 0
     +  where 2 = CompletedProcess(args=['/root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12', '-I', '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/data/generate_data.py', '--out', '/tmp/pytest-of-root/pytest-7215/test_inv_2a_generator_reproduc0/run1'], returncode=2, stdout='', stderr="/root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12: can't open file '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/data/generate_data.py': [Errno 2] No such file or directory\n").returncode
/tmp/claude-0/s/784499173140/scratchpad/base/tests/test_B13_P5.py:213: AssertionError: /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12: can't open file '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/data/generate_data.py': [Errno 2] No such file or directory
E   FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/data/truth.csv'
/root/Hypothesis-Testing-Course/.venv-tests/lib/python3.12/site-packages/pandas/io/common.py:954: FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/data/truth.csv'
E   FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/data/assignments.csv'
/root/Hypothesis-Testing-Course/.venv-tests/lib/python3.12/site-packages/pandas/io/common.py:954: FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/data/assignments.csv'
E   AssertionError: /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12: can't open file '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/data/generate_data.py': [Errno 2] No such file or directory
      
    assert 2 == 0
     +  where 2 = CompletedProcess(args=['/root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12', '-I', '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/data/generate_data.py', '--out', '/tmp/pytest-of-root/pytest-7215/test_inv_3_generator_runs_c0_c0'], returncode=2, stdout='', stderr="/root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12: can't open file '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/data/generate_data.py': [Errno 2] No such file or directory\n").returncode
/tmp/claude-0/s/784499173140/scratchpad/base/tests/test_B13_P5.py:279: AssertionError: /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12: can't open file '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/data/generate_data.py': [Errno 2] No such file or directory
E   FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/data/truth.csv'
/root/Hypothesis-Testing-Course/.venv-tests/lib/python3.12/site-packages/pandas/io/common.py:954: FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/data/truth.csv'
E   FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/data/generate_data.py'
<frozen importlib._bootstrap_external>:1186: FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/data/generate_data.py'
E   FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/practice.ipynb'
/usr/lib/python3.12/pathlib.py:1015: FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/practice.ipynb'
E   FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/practice.ipynb'
/usr/lib/python3.12/pathlib.py:1015: FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/practice.ipynb'
E   FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/README.md'
/usr/lib/python3.12/pathlib.py:1015: FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/1. Дизайн и анализ экспериментов/П5. Кластерные AB тесты на практике/README.md'
E   KeyError: 'П5'
/tmp/claude-0/s/784499173140/scratchpad/base/tests/test_B13_P5.py:515: KeyError: 'П5'
E   AssertionError: assert '| П5 | Кластерные A/B тесты на практике | 1.5 | 12 | ✅ |' in ['# 1. Дизайн и анализ экспериментов', '', 'Курс I: A/B-тестирование от основ до продвинутых дизайнов, плюс культура экспериментов.', '', 'Статусы: ✅ готово · 🛠 есть, но требует доработки · 🚧 в разработке.', '', ...]
/tmp/claude-0/s/784499173140/scratchpad/base/tests/test_B13_P5.py:525: AssertionError: assert '| П5 | Кластерные A/B тесты на практике | 1.5 | 12 | ✅ |' in ['# 1. Дизайн и анализ экспериментов', '', 'Курс I: A/B-тестирование от основ до продвинутых дизайнов, плюс культура экспериментов.', '', 'Статусы: ✅ готово · 🛠 есть, но требует доработки · 🚧 в разработке.', '', ...]
E   AssertionError: ['I.П5', 'Кластерные A/B', 'кластерная рандомизация, дизайн-эффект', '1.5', 'I.12', '`learning_mindset.csv`', ...]
    assert '🚧' == '✅'
      
      - ✅
      + 🚧
/tmp/claude-0/s/784499173140/scratchpad/base/tests/test_B13_P5.py:538: AssertionError: ['I.П5', 'Кластерные A/B', 'кластерная рандомизация, дизайн-эффект', '1.5', 'I.12', '`learning_mindset.csv`', ...]
E   AssertionError: [{'П5', 'П6'}]
    assert [{'П5', 'П6'}] == [{'П6'}]
      
      At index 0 diff: {'П6', 'П5'} != {'П6'}
      
      Full diff: (-: missing in left side, +: extra in left side)
        [
            {
      +         'П5',...
      
      ...Full output truncated, use '-vv' to show
/tmp/claude-0/s/784499173140/scratchpad/base/tests/test_B13_P5.py:547: AssertionError: [{'П5', 'П6'}]
E   FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/docs/decisions/0031-p5-p6-seminar-generators.md'
/usr/lib/python3.12/pathlib.py:1015: FileNotFoundError: [Errno 2] No such file or directory: '/tmp/claude-0/s/784499173140/scratchpad/base/docs/decisions/0031-p5-p6-seminar-generators.md'
E   AssertionError: assert '| M5 | Сложные единицы рандомизации | 11 → 12 → П3 → П5 |' in ['# ADR 0004 · Порядок прохождения Курса I: модули M1…M7 с семинарами внутри', '', '**Дата:** 2026-11-27', '**Статус:** принято', '', '## Контекст', ...]
/tmp/claude-0/s/784499173140/scratchpad/base/tests/test_B13_P5.py:565: AssertionError: assert '| M5 | Сложные единицы рандомизации | 11 → 12 → П3 → П5 |' in ['# ADR 0004 · Порядок прохождения Курса I: модули M1…M7 с семинарами внутри', '', '**Дата:** 2026-11-27', '**Статус:** принято', '', '## Контекст', ...]
=========================== short test summary info ============================
FAILED tests/test_B13_P5.py::test_inv_1_files_exist - AssertionError: нет фай...
FAILED tests/test_B13_P5.py::test_inv_1_h1_and_passport_line - FileNotFoundEr...
FAILED tests/test_B13_P5.py::test_inv_1_block_headings_minutes_sum_90 - FileN...
FAILED tests/test_B13_P5.py::test_inv_1_proverte_sebya_heading_has_4plus_details
FAILED tests/test_B13_P5.py::test_inv_1_rubric_five_criteria_one_key - FileNo...
FAILED tests/test_B13_P5.py::test_inv_1_etalon_details_after_rubric - FileNot...
FAILED tests/test_B13_P5.py::test_inv_1_code_has_cov_type_cluster - FileNotFo...
FAILED tests/test_B13_P5.py::test_inv_1_markdown_refers_to_lecture12 - FileNo...
FAILED tests/test_B13_P5.py::test_inv_1_code_imports_whitelist - FileNotFound...
FAILED tests/test_B13_P5.py::test_inv_1_assignment_mechanism_per_task - FileN...
FAILED tests/test_B13_P5.py::test_inv_2a_generator_reproducible_bytes - Asser...
FAILED tests/test_B13_P5.py::test_inv_2b_truth_keys_seed_and_recomputed_values
FAILED tests/test_B13_P5.py::test_inv_2c_csv_columns_unique_and_20_20 - FileN...
FAILED tests/test_B13_P5.py::test_inv_3_generator_runs_c0_c5_without_exceptions
FAILED tests/test_B13_P5.py::test_inv_3_placebo_rates_recomputed_and_c5_bounds
FAILED tests/test_B13_P5.py::test_inv_3_stability_20_seeds - FileNotFoundErro...
FAILED tests/test_B13_P5.py::test_inv_5_decimal_numbers_confirmed_by_named_cells
FAILED tests/test_B13_P5.py::test_inv_5_integers_at_least_10_confirmed_by_named_cells
FAILED tests/test_B13_P5.py::test_inv_5_no_old_regex_in_markdown_and_no_p6 - ...
FAILED tests/test_B13_P5.py::test_inv_6_hours_canon_transitional_state - KeyE...
FAILED tests/test_B13_P5.py::test_inv_6_course_readme_row_m5_and_objem - Asse...
FAILED tests/test_B13_P5.py::test_inv_6_plan_row_hours_dependency_status - As...
FAILED tests/test_B13_P5.py::test_inv_6_reserved_seminars_is_p6 - AssertionEr...
FAILED tests/test_B13_P5.py::test_adr_0031_exists_with_decisions_d1_d5 - File...
FAILED tests/test_B13_P5.py::test_adr_0004_revision_and_m5_order - AssertionE...
ERROR tests/test_B13_P5.py::test_inv_4_notebook_executes_without_errors - Ass...
ERROR tests/test_B13_P5.py::test_inv_4_assignment_checks_fail_on_stubs - Asse...
========================= 25 failed, 2 errors in 2.48s =========================
```

---

## Круг 2 (ревьюер B13-P5: D1, D2; коммит 0bf2947)

Основание: `reports/reviewer-B13-P5.md` (FAIL круга 1: D1 — предел MDE при удлинении и «MDE сейчас» из разных формул; D2 — эталон и план «до данных» про оценку по заказам, а не про основной метод t-тест по средним дарксторов; D3 — √DE против эмпирического отношения). Тесты добавлены на D1 и D2; D3 — текст, проверяется ревьюером, не числом INV-5 (там значения совпадают).

### Сводка круга 2

- Новых тестов: 4 (`test_inv_5_d1_*`, `test_inv_5_d2_*`), два из них — детекторы (мутанты).
- Не-slow: 26 passed, 0 failed (финальный прогон `final_fast_r2.log`; было 22 + 4).
- Slow (INV-3, INV-4) в круге 2 не перегонялся (поручение формана: не-slow). Прогон круга 1 slow — 5 passed; кодер менял ячейку cell-036/037/043 (код блока 5 и эталон) — INV-4 (исполняемость и NameError-заглушка cell-036) стоит перепрогнать отдельно, если нужен slow-вердикт по круг 2.
- Пересчёт: из `data/orders.csv` (σ ddof=1 как в ячейке, CV ddof=0, ρ = 0.05, z = z₀.₉₇₅ + z₀.₈) и `data/truth.csv`; значения из вывода сверяются с точностью печати (0.005).

### Что проверяет D1 (`test_inv_5_d1_mde_limit_and_now_same_formula_family`)

- OLS по заказам: «MDE сейчас» = z·√(2σ²·DE_unequal/(20·m̄)) и предел при удлинении = z·√(2σ²·ρ·(1+CV²)/20) — одна формула семейства DE с поправкой (1+CV²); печать cell-036 должна совпадать с пересчётом: 1.93 при пересчёте 1.9271 и 1.90 при пересчёте 1.8996 (проверено по `_rec_mde`).
- Агрегат (t по средним дарксторов): MDE сейчас 1.67, предел 1.62 — пересчёт по дисперсии σ²(ρ + (1−ρ)·mean(1/m_j))/20 и пределу σ²ρ/20. Пересчёт: 1.6659 и 1.6212. Предел агрегата совпадает с формулой для равных размеров (σ²ρ/20), это ожидаемо: при m_j → ∞ оба метода дают ρ·σ²; поэтому D1-детектор проверяет именно OLS, где предел с (1+CV²) = 1.8996 ≠ 1.6212.
- Текст cell-037 называет предел OLS тем же (1.90) и предел агрегата (1.62) — сверяется по значению с пересчётом.
- Предел OLS не должен совпадать с пределом для равных размеров (1.62) — это именно D1-дефект.

### Что проверяет D2 (`test_inv_5_d2_plan_is_agg_method_values_by_value`)

- «План до данных» (cell-001) называет основным методом t-тест по средним дарксторов.
- Вывод cell-036: 56 дарксторов на группу для MDE 1 мин и MDE 1.67 мин — пересчёт из данных (var_store = σ²(ρ+(1−ρ)·mean(1/m_j)), n = ⌈z²·2·var/1⌉): совпадает.
- Эталон (cell-043) «только ускорение от 1.67 мин» и «нужно около 56 дарксторов» — пересчитанные значения.

### Детекторы (мутанты, тесты зелёные = детектор краснеет на подмене)

- D1: подмена предела OLS в тексте cell-037 с 1.90 на предел для равных размеров (1.62) — `_d1_problems` даёт расхождение (тест `test_inv_5_d1_detector_equal_size_limit_is_red`).
- D2: в плане «основной анализ» заменён на OLS по заказам; в эталоне 56 → 75 — `_d2_problems` даёт расхождения (тест `test_inv_5_d2_detector_mutants_are_red`).

### Красность на коммите до правки (37773a3)

- `_d1_problems` на ноутбуке 37773a3: «в выводе cell-036 нет строк OLS (MDE сейчас + предел с (1+CV²)) или агрегата» — красный, но по формату вывода, а не по значению (старый вывод не содержал строки с (1+CV²)). Значение-уровневый детектор — мутант выше.
- `_d2_problems` на 37773a3: «План до данных» не называет t-тест основным; эталон «около 75 дарксторов», «MDE 1.93» против пересчёта 56 и 1.67 — красный по значению.

### Код (новые тесты и helper-ы круга 2)

```python
D1_OLS_OUT = re.compile(r"OLS по заказам: MDE при 20 дарксторах на группу ([\d.]+) мин; "
                        r"предел при удлинении \(тот же CV\) ([\d.]+) мин")

D1_AGG_OUT = re.compile(r"t-тест по средним дарксторов \(основной\): дарксторов на группу для MDE 1 мин (\d+); "
                        r"MDE при 20 на группу ([\d.]+) мин; предел при удлинении ([\d.]+) мин")

D1_OLS_TXT = re.compile(r"среднего по заказам упирается в предел ([\d.]+) мин")

D1_AGG_TXT = re.compile(r"теста по средним — в ([\d.]+) мин")

D2_NEED_TXT = re.compile(r"нужно около (\d+) дарксторов на группу")

D2_MDE_TXT = re.compile(r"только ускорение от ([\d.]+) мин")

def _cell_text(cells, cid):
    for c in cells:
        if c.get("id") == cid:
            return _src(c)
    raise AssertionError(f"нет ячейки {cid}")

def _stream_of(cells, cid):
    for c in cells:
        if c.get("id") == cid:
            return "".join("".join(o["text"]) if isinstance(o["text"], list) else o["text"]
                           for o in c.get("outputs", []) if o.get("output_type") == "stream")
    raise AssertionError(f"нет ячейки {cid}")

def _rec_mde():
    """Пересчёт из data/orders.csv и truth.csv: σ (ddof=1, как в ячейке), CV (ddof=0), ρ = 0.05, z для α = 0.05, мощность 0.8."""
    O = pd.read_csv(DATA / "orders.csv")
    sizes = O.groupby("store_id").size().astype(float)
    m = sizes.mean()
    cv = sizes.std(ddof=0) / m
    sigma = O["delivery_min"].std()
    rho = ICC
    z = stats.norm.ppf(1 - ALPHA / 2) + stats.norm.ppf(0.8)
    de_un = 1 + ((1 + cv ** 2) * m - 1) * rho
    var_store = sigma ** 2 * (rho + (1 - rho) * (1 / sizes).mean())  # дисперсия среднего даркстора
    return {
        "ols_now": z * math.sqrt(2 * sigma ** 2 * de_un / (20 * m)),        # OLS по заказам, 20 на группу
        "ols_lim": z * math.sqrt(2 * sigma ** 2 * rho * (1 + cv ** 2) / 20),  # тот же метод, предел при удлинении
        "eq_lim": z * math.sqrt(2 * sigma ** 2 * rho / 20),                  # предел для РАВНЫХ размеров (неверен для OLS)
        "agg_now": z * math.sqrt(2 * var_store / 20),                        # t по средним дарксторов, 20 на группу
        "agg_lim": z * math.sqrt(2 * sigma ** 2 * rho / 20),                 # предел t по средним при удлинении
        "need_agg": math.ceil(z ** 2 * 2 * var_store / 1.0 ** 2),            # дарксторов на группу для MDE 1 мин
    }

def _d1_problems(cells):
    """Список расхождений D1 между выводом cell-036, текстом cell-037 и пересчётом. Пусто — всё сходится."""
    probs = []
    out = _stream_of(cells, "cell-036")
    txt = _cell_text(cells, "cell-037")
    rec = _rec_mde()
    m_o, m_a = D1_OLS_OUT.search(out), D1_AGG_OUT.search(out)
    if not m_o or not m_a:
        return ["в выводе cell-036 нет строк OLS (MDE сейчас + предел с (1+CV²)) или агрегата"]
    tol = 0.005 + 1e-9
    if abs(float(m_o.group(1)) - rec["ols_now"]) > tol:
        probs.append(f"OLS MDE сейчас: вывод {m_o.group(1)}, пересчёт {rec['ols_now']:.4f}")
    if abs(float(m_o.group(2)) - rec["ols_lim"]) > tol:
        probs.append(f"OLS предел при удлинении: вывод {m_o.group(2)}, пересчёт (1+CV²) {rec['ols_lim']:.4f}")
    if abs(float(m_o.group(2)) - rec["eq_lim"]) <= tol:
        probs.append("OLS предел совпал с пределом для равных размеров (без (1+CV²))")
    if abs(float(m_a.group(2)) - rec["agg_now"]) > tol:
        probs.append(f"агрегат MDE сейчас: вывод {m_a.group(2)}, пересчёт {rec['agg_now']:.4f}")
    if abs(float(m_a.group(3)) - rec["agg_lim"]) > tol:
        probs.append(f"агрегат предел: вывод {m_a.group(3)}, пересчёт {rec['agg_lim']:.4f}")
    t_o, t_a = D1_OLS_TXT.search(txt), D1_AGG_TXT.search(txt)
    if not t_o or abs(float(t_o.group(1)) - rec["ols_lim"]) > tol:
        probs.append(f"текст cell-037, предел OLS: {t_o.group(1) if t_o else None}, должен быть {rec['ols_lim']:.2f} (1+CV²)")
    if not t_a or abs(float(t_a.group(1)) - rec["agg_lim"]) > tol:
        probs.append(f"текст cell-037, предел агрегата: {t_a.group(1) if t_a else None}, должен быть {rec['agg_lim']:.2f}")
    return probs

def _d2_problems(cells):
    """Список расхождений D2: «План до данных» (cell-001) и эталон (cell-043) — про t-тест по средним дарксторов."""
    probs = []
    plan = next((p for p in _cell_text(cells, "cell-001").split("\n\n") if p.startswith("**План до данных.**")), "")
    if "t-тест по средним дарксторов" not in plan:
        probs.append("«План до данных» не называет t-тест по средним дарксторов основным методом")
    out = _stream_of(cells, "cell-036")
    m_a = D1_AGG_OUT.search(out)
    rec = _rec_mde()
    tol = 0.005 + 1e-9
    if not m_a:
        probs.append("в выводе cell-036 нет строки t-теста по средним")
    else:
        if int(m_a.group(1)) != rec["need_agg"]:
            probs.append(f"дарксторов на группу для t по средним: вывод {m_a.group(1)}, пересчёт {rec['need_agg']}")
        if abs(float(m_a.group(2)) - rec["agg_now"]) > tol:
            probs.append(f"MDE t по средним при 20 на группу: вывод {m_a.group(2)}, пересчёт {rec['agg_now']:.4f}")
    eth = _cell_text(cells, "cell-043")
    mn, mm = D2_NEED_TXT.search(eth), D2_MDE_TXT.search(eth)
    if not mn or not mm:
        probs.append("в эталоне нет фраз «только ускорение от X мин» и «нужно около N дарксторов на группу»")
    else:
        if int(mn.group(1)) != rec["need_agg"]:
            probs.append(f"эталон: около {mn.group(1)} дарксторов, пересчёт {rec['need_agg']}")
        if abs(float(mm.group(1)) - rec["agg_now"]) > tol:
            probs.append(f"эталон: MDE {mm.group(1)}, пересчёт {rec['agg_now']:.4f}")
    return probs

def _mutated(cells, cid, old, new):
    """Копия ячеек с заменой old -> new в ячейке cid (для детекторов)."""
    import copy
    cs = copy.deepcopy(cells)
    for c in cs:
        if c.get("id") == cid:
            s = _src(c)
            assert old in s, (cid, old)
            c["source"] = s.replace(old, new, 1)
    return cs
```

#### test_inv_5_d1_mde_limit_and_now_same_formula_family

- Тест: `tests/test_B13_P5.py::test_inv_5_d1_mde_limit_and_now_same_formula_family`
- Статус: PASS
- Код теста:
```python
def test_inv_5_d1_mde_limit_and_now_same_formula_family():
    """D1 (ревьюер): OLS по заказам — «MDE сейчас» 1.93 и предел при удлинении 1.90 одной формулой (с (1+CV²));
    агрегат — 1.67 и 1.62; текст cell-037 называет те же пределы. Пересчёт из orders.csv и truth.csv."""
    cells = _cells()
    assert _d1_problems(cells) == []
```
- Лог:
```
tests/test_B13_P5.py::test_inv_5_d1_mde_limit_and_now_same_formula_family PASSED [ 88%]
```

#### test_inv_5_d1_detector_equal_size_limit_is_red

- Тест: `tests/test_B13_P5.py::test_inv_5_d1_detector_equal_size_limit_is_red`
- Статус: PASS
- Код теста:
```python
def test_inv_5_d1_detector_equal_size_limit_is_red():
    """Детектор D1: подмена предела OLS на предел для равных размеров (1.62) в тексте cell-037 — красный."""
    cells = _cells()
    rec = _rec_mde()
    mut = _mutated(cells, "cell-037", "упирается в предел %.2f мин" % rec["ols_lim"],
                   "упирается в предел %.2f мин" % rec["eq_lim"])
    assert _d1_problems(mut), "детектор D1 не покраснел на подмене 1.90 → предел для равных размеров"
```
- Лог:
```
tests/test_B13_P5.py::test_inv_5_d1_detector_equal_size_limit_is_red PASSED [ 92%]
```

#### test_inv_5_d2_plan_is_agg_method_values_by_value

- Тест: `tests/test_B13_P5.py::test_inv_5_d2_plan_is_agg_method_values_by_value`
- Статус: PASS
- Код теста:
```python
def test_inv_5_d2_plan_is_agg_method_values_by_value():
    """D2 (ревьюер): «План до данных» относится к t-тесту по средним дарксторов; 56 дарксторов на группу и MDE 1.67 —
    по значению из вывода cell-036 (пересчёт из данных); эталон «нужно около 56 ... от 1.67 мин» сходится."""
    assert _d2_problems(_cells()) == []
```
- Лог:
```
tests/test_B13_P5.py::test_inv_5_d2_plan_is_agg_method_values_by_value PASSED [ 96%]
```

#### test_inv_5_d2_detector_mutants_are_red

- Тест: `tests/test_B13_P5.py::test_inv_5_d2_detector_mutants_are_red`
- Статус: PASS
- Код теста:
```python
def test_inv_5_d2_detector_mutants_are_red():
    """Детекторы D2: план, назвавший OLS основным методом, и эталон с 75 вместо 56 — красные."""
    cells = _cells()
    m1 = _mutated(cells, "cell-001", "t-тест по средним дарксторов: он оценивает",
                  "OLS по заказам: он оценивает")
    assert _d2_problems(m1), "детектор D2 не покраснел на плане с OLS основным методом"
    m2 = _mutated(cells, "cell-043", "нужно около 56 дарксторов", "нужно около 75 дарксторов")
    assert _d2_problems(m2), "детектор D2 не покраснел на эталоне с 75 вместо 56"
```
- Лог:
```
tests/test_B13_P5.py::test_inv_5_d2_detector_mutants_are_red PASSED      [100%]
```

### Полный лог круга 2 (`-m "not slow" -v`)

```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 31 items / 5 deselected / 26 selected

tests/test_B13_P5.py::test_inv_1_files_exist PASSED                      [  3%]
tests/test_B13_P5.py::test_inv_1_h1_and_passport_line PASSED             [  7%]
tests/test_B13_P5.py::test_inv_1_block_headings_minutes_sum_90 PASSED    [ 11%]
tests/test_B13_P5.py::test_inv_1_proverte_sebya_heading_has_4plus_details PASSED [ 15%]
tests/test_B13_P5.py::test_inv_1_rubric_five_criteria_one_key PASSED     [ 19%]
tests/test_B13_P5.py::test_inv_1_etalon_details_after_rubric PASSED      [ 23%]
tests/test_B13_P5.py::test_inv_1_code_has_cov_type_cluster PASSED        [ 26%]
tests/test_B13_P5.py::test_inv_1_markdown_refers_to_lecture12 PASSED     [ 30%]
tests/test_B13_P5.py::test_inv_1_code_imports_whitelist PASSED           [ 34%]
tests/test_B13_P5.py::test_inv_1_assignment_mechanism_per_task PASSED    [ 38%]
tests/test_B13_P5.py::test_inv_2a_generator_reproducible_bytes PASSED    [ 42%]
tests/test_B13_P5.py::test_inv_2b_truth_keys_seed_and_recomputed_values PASSED [ 46%]
tests/test_B13_P5.py::test_inv_2c_csv_columns_unique_and_20_20 PASSED    [ 50%]
tests/test_B13_P5.py::test_inv_5_decimal_numbers_confirmed_by_named_cells PASSED [ 53%]
tests/test_B13_P5.py::test_inv_5_integers_at_least_10_confirmed_by_named_cells PASSED [ 57%]
tests/test_B13_P5.py::test_inv_5_no_old_regex_in_markdown_and_no_p6 PASSED [ 61%]
tests/test_B13_P5.py::test_inv_6_hours_canon_transitional_state PASSED   [ 65%]
tests/test_B13_P5.py::test_inv_6_course_readme_row_m5_and_objem PASSED   [ 69%]
tests/test_B13_P5.py::test_inv_6_plan_row_hours_dependency_status PASSED [ 73%]
tests/test_B13_P5.py::test_inv_6_reserved_seminars_is_p6 PASSED          [ 76%]
tests/test_B13_P5.py::test_adr_0031_exists_with_decisions_d1_d5 PASSED   [ 80%]
tests/test_B13_P5.py::test_adr_0004_revision_and_m5_order PASSED         [ 84%]
tests/test_B13_P5.py::test_inv_5_d1_mde_limit_and_now_same_formula_family PASSED [ 88%]
tests/test_B13_P5.py::test_inv_5_d1_detector_equal_size_limit_is_red PASSED [ 92%]
tests/test_B13_P5.py::test_inv_5_d2_plan_is_agg_method_values_by_value PASSED [ 96%]
tests/test_B13_P5.py::test_inv_5_d2_detector_mutants_are_red PASSED      [100%]

======================= 26 passed, 5 deselected in 6.70s =======================
```

