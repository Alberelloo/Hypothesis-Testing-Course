# Тест-отчёт V13

## Сводка
- Инвариантов в спеке: 4 (INV-1…INV-4; критерии приёмки 1–6 покрыты ими)
- Покрыто тестами: 4 из 4 (11 тестов в `tests/test_V13.py`, включая 3 детектора)
- Прошло / упало (`tests/test_V13.py`, прогон без изменений после правки теста): 11 / 0
- Быстрый набор `pytest tests/ -m "not slow"`: 2669 passed, 2 skipped, 97 deselected, 8 failed. Все 8 падений вне tests/test_V13.py (test_B01, B03, B17b, B17site, B18, B30, Q07: сверки рабочего дерева с выводами, на котором работают параллельные задачи; HEAD сдвинулся во время прогона). В первом прогоне (2648 passed, 2 failed) падали два теста V13, исправлено, см. ниже
- Вердикт тестера: ALL_PASS

Что изменено в тесте по сравнению с первым прогоном (для аудита):
- В первом быстром наборе два теста V13 упали: `test_inv_3_…` (все 9 кадров не совпали с перегенерацией в pytest-процессе, хотя в изолированном прогоне совпадали) и `test_inv_4_commits_…` (проверка разницы BASE..HEAD захватывала коммиты других задач, которые легли на HEAD во время прогона). Исправлено: перегенерация вынесена в отдельный процесс `make_figures.py <dir>` (как шаг 4 спеки, `-I`), разница BASE..REV ограничена каталогом `assets/`. Причина расхождения in-process не установлена; проверено, что импорт типичных библиотек rcParams не меняет (зонд на arviz, seaborn, pymc, statsmodels, nbclient, IPython).
- Строка в `tests/README.md` (план V13, п. 3) тестером не добавлялась: роль тестера пишет только `tests/test_V13.py` и отчёт. Остаётся кодеру/форману.

## По инвариантам

### INV-1: счётчик не внутри осей; заголовок с «потрачено … (под $H_0$) … (под $H_1$)»; efficacy «(под $H_1$)» и внутри осей (крит. 1, 2, 3)
- Тест: `tests/test_V13.py::test_inv_1_no_counter_inside_axes_title_has_spent_and_efficacy_label`
- Статус: PASS
- Тест: `tests/test_V13.py::test_inv_1_detector_base_fails`
- Статус: детектор на BASE: PASS = падение проверок на BASE (ожидаемо)

#### `test_inv_1_no_counter_inside_axes_title_has_spent_and_efficacy_label`
Код теста:
```python
def test_inv_1_no_counter_inside_axes_title_has_spent_and_efficacy_label(rev_cap):
    """Счётчик вынесен из осей в заголовок с «под H0/H1»; efficacy-подпись на каждом отсечении помечена «под H1»."""
    records, _ = rev_cap
    assert inv1_violations(records) == []
```
Лог:
```
tests/test_V13.py::test_inv_1_no_counter_inside_axes_title_has_spent_and_efficacy_label PASSED [  9%]
```

#### `test_inv_1_detector_base_fails`
Код теста:
```python
def test_inv_1_detector_base_fails(base_cap):
    """Детектор: на BASE счётчик внутри осей и заголовок без пометок — проверка должна падать."""
    v = inv1_violations(base_cap[0])
    assert any("текст счётчика внутри осей" in m for m in v), v
    assert any("заголовок без" in m for m in v), v
```
Лог:
```
tests/test_V13.py::test_inv_1_detector_base_fails PASSED                 [ 18%]
```

Дополнительный лог (значения по кадрам, `/tmp`-прогон скрипта `v13_evidence.py`):
```
REV baa2a7a875f432b49deda31558d47636aae3f58d BASE 4ab8e34dbc15faa26cee776468912757d74bd242
1 Взгляд 1  ($t=0.30$): отсекаем хвосты от плотности выживших || потрачено к этому моменту: $\alpha$=0.000 (под $H_0$), $\beta$=0.005 (под $H_
   eff: [('efficacy | 2.1% (под $H_1$)', (724, 402, 129, 42))] axes: (75, 67, 989, 472)
2 Свёртка: выжившие из взгляда 1 переместились к взгляду 2  ($t=0.50$) || потрачено к этому моменту: $\alpha$=0.000 (под $H_0$), $\beta$=0.005
3 Взгляд 2  ($t=0.50$): отсекаем хвосты от плотности выживших || потрачено к этому моменту: $\alpha$=0.006 (под $H_0$), $\beta$=0.025 (под $H_
   eff: [('efficacy | 19.7% (под $H_1$)', (716, 402, 139, 42))] axes: (75, 67, 989, 472)
4 Свёртка: выжившие из взгляда 2 переместились к взгляду 3  ($t=0.70$) || потрачено к этому моменту: $\alpha$=0.006 (под $H_0$), $\beta$=0.025
5 Взгляд 3  ($t=0.70$): отсекаем хвосты от плотности выживших || потрачено к этому моменту: $\alpha$=0.019 (под $H_0$), $\beta$=0.069 (под $H_
   eff: [('efficacy | 27.8% (под $H_1$)', (713, 402, 140, 42))] axes: (75, 67, 989, 472)
6 Свёртка: выжившие из взгляда 3 переместились к взгляду 4  ($t=0.85$) || потрачено к этому моменту: $\alpha$=0.019 (под $H_0$), $\beta$=0.069
7 Взгляд 4  ($t=0.85$): отсекаем хвосты от плотности выживших || потрачено к этому моменту: $\alpha$=0.034 (под $H_0$), $\beta$=0.123 (под $H_
   eff: [('efficacy | 16.8% (под $H_1$)', (713, 402, 140, 42))] axes: (75, 67, 989, 472)
8 Свёртка: выжившие из взгляда 4 переместились к взгляду 5  ($t=1.00$) || потрачено к этому моменту: $\alpha$=0.034 (под $H_0$), $\beta$=0.123
9 Взгляд 5  ($t=1.00$): отсекаем хвосты от плотности выживших || потрачено к этому моменту: $\alpha$=0.050 (под $H_0$), $\beta$=0.200 (под $H_
   eff: [('efficacy | 11.0% (под $H_1$)', (713, 402, 140, 42))] axes: (75, 67, 989, 472)
violations: []
```

### INV-2: α, β в заголовках = значения счётчика BASE; числа efficacy и прочих подписей равны BASE (крит. 5)
- Тест: `tests/test_V13.py::test_inv_2_counter_numbers_equal_base`
- Статус: PASS
- Тест: `tests/test_V13.py::test_inv_2_detector_doubled_alpha_fails`
- Статус: детектор: cum_a ×2 → расхождение найдено
- Тест: `tests/test_V13.py::test_inv_2_main_stdout_equal_rev_base`
- Статус: PASS (slow)

#### `test_inv_2_counter_numbers_equal_base`
Код теста:
```python
def test_inv_2_counter_numbers_equal_base(rev_cap, base_cap):
    """α, β в заголовках REV равны значениям счётчика BASE; числа efficacy и прочих подписей не меняются."""
    v = inv2_violations(rev_cap[0], base_cap[0])
    assert v == []
```
Лог:
```
tests/test_V13.py::test_inv_2_counter_numbers_equal_base PASSED          [ 27%]
```

#### `test_inv_2_detector_doubled_alpha_fails`
Код теста:
```python
def test_inv_2_detector_doubled_alpha_fails(rev_src, scratch, base_cap):
    """Детектор: cum_a ×2 в памяти → сравнение с BASE должно найти расхождение α."""
    old = b'cum_a = np.cumsum([L["d_alpha"] for L in looks])'
    assert rev_src.count(old) == 1
    mut = _load_module(rev_src.replace(old, b'cum_a = 2 * np.cumsum([L["d_alpha"] for L in looks])'),
                       "mut_alpha", scratch)
    mut_records, _ = _capture(mut, scratch / "mut_out")
    v = inv2_violations(mut_records, base_cap[0])
    assert any("(α, β) REV=" in m for m in v), v
```
Лог:
```
tests/test_V13.py::test_inv_2_detector_doubled_alpha_fails PASSED        [ 36%]
```

#### `test_inv_2_main_stdout_equal_rev_base`
Код теста:
```python
def test_inv_2_main_stdout_equal_rev_base(rev_mod, base_mod, scratch):
    """Сводка main() на REV и BASE совпадает (оба запуска — в scratch-каталог)."""
    outs = []
    for name, mod in (("rev", rev_mod), ("base", base_mod)):
        out = scratch / f"main_{name}"
        out.mkdir(exist_ok=True)
        buf = io.StringIO()
        with mock.patch.object(sys, "argv", ["make_figures.py", str(out)]), redirect_stdout(buf):
            mod.main()
        outs.append(buf.getvalue())
    assert outs[0].strip(), "main() ничего не напечатал"
    assert "sum futility=" in outs[0]
    assert outs[0] == outs[1]
```
Лог:
```
tests/test_V13.py::test_inv_2_main_stdout_equal_rev_base PASSED          [ 45%]
```

### INV-3: GIF в репозитории: 9 кадров, попиксельно равен перегенерации на REV; отличается от BASE (крит. 4)
- Тест: `tests/test_V13.py::test_inv_3_repo_gif_has_9_frames_and_equals_regeneration_on_rev`
- Статус: PASS
- Тест: `tests/test_V13.py::test_inv_3_repo_gif_differs_from_base`
- Статус: PASS

#### `test_inv_3_repo_gif_has_9_frames_and_equals_regeneration_on_rev`
Код теста:
```python
def test_inv_3_repo_gif_has_9_frames_and_equals_regeneration_on_rev(rev_src, rev_sha, scratch):
    """GIF в репозитории: 9 кадров, попиксельно равен перегенерации скриптом на REV (отдельный процесс)."""
    regen_path = _regen_gif_cli(rev_src, scratch)
    repo = _git("show", f"{rev_sha}:{GIF}")
    n_repo, repo_frames = _gif_frames(repo)
    n_regen, regen_frames = _gif_frames(regen_path)
    assert n_repo == N_FRAMES, f"кадров в репозитории: {n_repo}"
    assert n_regen == N_FRAMES, f"кадров при перегенерации: {n_regen}"
    diff = [i + 1 for i, (a, b) in enumerate(zip(repo_frames, regen_frames))
            if a.shape != b.shape or not np.array_equal(a, b)]
    assert diff == [], f"кадры, не совпавшие с перегенерацией: {diff}"
```
Лог:
```
tests/test_V13.py::test_inv_3_repo_gif_has_9_frames_and_equals_regeneration_on_rev PASSED [ 54%]
```

#### `test_inv_3_repo_gif_differs_from_base`
Код теста:
```python
def test_inv_3_repo_gif_differs_from_base(rev_sha, base_sha):
    """Кадры GIF в репозитории отличаются от GIF на BASE (иначе правки не было)."""
    _, rev_frames = _gif_frames(_git("show", f"{rev_sha}:{GIF}"))
    n_base, base_frames = _gif_frames(_git("show", f"{base_sha}:{GIF}"))
    assert n_base == N_FRAMES
    same = [i + 1 for i, (a, b) in enumerate(zip(rev_frames, base_frames))
            if a.shape == b.shape and np.array_equal(a, b)]
    assert len(same) < N_FRAMES, f"все кадры совпали с BASE: {same}"
```
Лог:
```
tests/test_V13.py::test_inv_3_repo_gif_differs_from_base PASSED          [ 63%]
```

### INV-4: AST вне fig_recursion_gif равен BASE; три PNG побайтно равны BASE; коммиты «V13:» в белом списке (крит. 6)
- Тест: `tests/test_V13.py::test_inv_4_module_ast_equal_to_base_except_recursion_gif`
- Статус: PASS
- Тест: `tests/test_V13.py::test_inv_4_detector_fig_trunc_change_fails`
- Статус: детектор: лишний оператор в fig_trunc → расхождение найдено
- Тест: `tests/test_V13.py::test_inv_4_three_pngs_bytes_equal_base`
- Статус: PASS
- Тест: `tests/test_V13.py::test_inv_4_commits_v13_within_whitelist`
- Статус: PASS

#### `test_inv_4_module_ast_equal_to_base_except_recursion_gif`
Код теста:
```python
def test_inv_4_module_ast_equal_to_base_except_recursion_gif(rev_src, base_src):
    """Все top-level узлы модуля (функции, присваивания, импорты), кроме fig_recursion_gif, равны BASE."""
    diff = _module_diff(ast.parse(rev_src), ast.parse(base_src))
    assert diff == []
```
Лог:
```
tests/test_V13.py::test_inv_4_module_ast_equal_to_base_except_recursion_gif PASSED [ 72%]
```

#### `test_inv_4_detector_fig_trunc_change_fails`
Код теста:
```python
def test_inv_4_detector_fig_trunc_change_fails(rev_src, base_src):
    """Детектор: правка fig_trunc в памяти (лишний оператор) → сравнение AST должно падать."""
    tree = ast.parse(rev_src)
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "fig_trunc")
    fn.body.append(ast.Pass())
    diff = _module_diff(tree, ast.parse(base_src))
    assert any("fig_trunc" in d for d in diff), diff
```
Лог:
```
tests/test_V13.py::test_inv_4_detector_fig_trunc_change_fails PASSED     [ 81%]
```

#### `test_inv_4_three_pngs_bytes_equal_base`
Код теста:
```python
def test_inv_4_three_pngs_bytes_equal_base(rev_sha, base_sha):
    """Три PNG в assets/ побайтно равны BASE."""
    bad = [p for p in PNGS if _git("show", f"{rev_sha}:{p}") != _git("show", f"{base_sha}:{p}")]
    assert bad == []
```
Лог:
```
tests/test_V13.py::test_inv_4_three_pngs_bytes_equal_base PASSED         [ 90%]
```

#### `test_inv_4_commits_v13_within_whitelist`
Код теста:
```python
def test_inv_4_commits_v13_within_whitelist(rev_sha, base_sha):
    """Файлы коммитов «V13:» — внутри белого списка; в каталоге assets/ разница BASE..REV — тоже.

    Разница BASE..REV по всему репозиторию не берётся: на HEAD могут лежать коммиты других задач.
    """
    def ok(path):
        return any(fnmatch.fnmatchcase(path, pat) for pat in WHITELIST)

    in_commits = set(_git("log", "--format=", "--name-only", "--grep=^V13:", rev_sha,
                          text=True).splitlines()) - {""}
    in_assets = set(_git("diff", "--name-only", base_sha, rev_sha, "--", FIG_DIR,
                         text=True).splitlines()) - {""}
    assert [p for p in in_commits if not ok(p)] == []
    assert [p for p in in_assets if not ok(p)] == []
```
Лог:
```
tests/test_V13.py::test_inv_4_commits_v13_within_whitelist PASSED        [100%]
```

## Непокрытые инварианты
- Визуальная читаемость кадров (отсутствие перекрытия текста с кривыми и границами внутри осей, качество мат-текста) машинно проверяется только частично: тест сверяет window-extent подписи efficacy с осями и отсутствие счётчика внутри осей. Перекрытие подписей с кривыми и границами (`futility`, `f_k√t_k`) не проверяется. Нужен просмотр кадров человеком (кодер сообщил, что смотрел кадры 1 и 2).
- Критерий 6 «Не сломана сборка сайта» (`python site/build_site.py`) тестером не запускался: это проверка DoD форманом/ревьюером, не инвариант спеки.
- Тест `tests/README.md` (строка про V13) — не проверяется, документация вне инвариантов.

## Полный лог прогона

`tests/test_V13.py`, `pytest -v`:
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 11 items

tests/test_V13.py::test_inv_1_no_counter_inside_axes_title_has_spent_and_efficacy_label PASSED [  9%]
tests/test_V13.py::test_inv_1_detector_base_fails PASSED                 [ 18%]
tests/test_V13.py::test_inv_2_counter_numbers_equal_base PASSED          [ 27%]
tests/test_V13.py::test_inv_2_detector_doubled_alpha_fails PASSED        [ 36%]
tests/test_V13.py::test_inv_2_main_stdout_equal_rev_base PASSED          [ 45%]
tests/test_V13.py::test_inv_3_repo_gif_has_9_frames_and_equals_regeneration_on_rev PASSED [ 54%]
tests/test_V13.py::test_inv_3_repo_gif_differs_from_base PASSED          [ 63%]
tests/test_V13.py::test_inv_4_module_ast_equal_to_base_except_recursion_gif PASSED [ 72%]
tests/test_V13.py::test_inv_4_detector_fig_trunc_change_fails PASSED     [ 81%]
tests/test_V13.py::test_inv_4_three_pngs_bytes_equal_base PASSED         [ 90%]
tests/test_V13.py::test_inv_4_commits_v13_within_whitelist PASSED        [100%]

============================= 11 passed in 42.40s ==============================
```

Быстрый набор `pytest tests/ -q -m "not slow"` (хвост лога, полный файл — в scratchpad):
```
Q07)
    warnings.warn(n)

tests/test_Q07.py::test_info_beyond_spec_hints
  /root/Hypothesis-Testing-Course/tests/test_Q07.py:498: UserWarning: 1. Дизайн и анализ экспериментов/bank/02-p2-multiplicity-guardrail.md: «Бонферрони» (вне Q07)
    warnings.warn(n)

tests/test_Q09.py::test_inv_6_info_adr_base64_figure_vs_spec_regex
  /root/Hypothesis-Testing-Course/tests/test_Q09.py:497: UserWarning: INFO: в ADR base64-символы 1 709 054, по регулярке спеки 1701521; доля 0.565 от этого не меняется
    warnings.warn(f"INFO: в ADR base64-символы {shown}, по регулярке спеки {b64}; доля 0.565 от этого не меняется")

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ============================
FAILED tests/test_B17b.py::test_inv_5_regression_suites_green[B17site] - Asse...
FAILED tests/test_B17b.py::test_inv_5_regression_suites_green[B30] - Assertio...
FAILED tests/test_B17b.py::test_inv_5_regression_suites_green[B01] - Assertio...
FAILED tests/test_B17b.py::test_inv_5_regression_suites_green[B03] - Assertio...
FAILED tests/test_B17site.py::test_inv_5_b14a_inv5_and_b01_green - AssertionE...
FAILED tests/test_B18.py::test_inv_5_e_detectors_b01_b03_b04_pass_on_worktree
FAILED tests/test_B30.py::test_inv_5_regression_nested_runs_green - Assertion...
FAILED tests/test_Q07.py::test_inv_4_regression_files_not_slow_pass - Asserti...
8 failed, 2669 passed, 2 skipped, 97 deselected, 55 warnings in 1592.30s (0:26:32)
exit=1
```

## Приложение: полный код `tests/test_V13.py`
```python
"""Тесты V13: GIF рекурсии лекции 10 — «под H0» и «под H1» не смешаны.

Спека: specs/V13.md, раздел «Инварианты для тестов». BASE — родитель первого коммита «V13:»
(по make_figures.py), REV — HEAD (или env V13_REV). Модуль грузится из git-ревизии во временный каталог.
`Figure.savefig` подменяется обёрткой: до вызова оригинала она рисует канвас и фиксирует заголовок оси,
тексты `ax.texts` и window-extent осей и текстов. Так проверяется кадр, а не исходник.

Детекторы: те же проверки запущены на модуле BASE (должны падать) и на REV с подменой `cum_a` (должны падать).
"""
import ast
import fnmatch
import importlib.util
import io
import os
import re
import subprocess
import sys
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

import numpy as np
import pytest
from matplotlib.figure import Figure
from PIL import Image, ImageSequence

ROOT = Path(__file__).resolve().parents[1]
FIG_DIR = "1. Дизайн и анализ экспериментов/10. Futility-анализ/assets"
SCRIPT = f"{FIG_DIR}/make_figures.py"
GIF = f"{FIG_DIR}/l10_recursion.gif"
PNGS = [f"{FIG_DIR}/{n}" for n in ("l10_init.png", "l10_trunc.png", "l10_conv.png")]
# белый список файлов коммитов «V13:» (specs/V13.md, «Границы»)
WHITELIST = [SCRIPT, GIF, "tests/test_V13.py", "tests/README.md", "specs/V13.md",
             "reports/*V13*", "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md"]

N_FRAMES = 9
N_CUTOFF = 5
EPS_PX = 0.5   # допуск на округление float при сравнении window-extent (пиксели)

COUNTER_RE = re.compile(
    r"потрачено к этому моменту: \$\\alpha\$=0\.\d{3} \(под \$H_0\$\), \$\\beta\$=0\.\d{3} \(под \$H_1\$\)")
ALPHA_RE = re.compile(r"\\alpha\$=(0\.\d{3})")
BETA_RE = re.compile(r"\\beta\$=(0\.\d{3})")
EFF_NUM_RE = re.compile(r"efficacy\n([\d.]+)%")
_ORIG_SAVEFIG = Figure.savefig


# ---------------------------------------------------------------- git и загрузка модуля
def _git(*args, text=False):
    r = subprocess.run(["git", "-C", str(ROOT), "-c", "core.quotepath=off", *args],
                       capture_output=True, check=True, stdin=subprocess.DEVNULL)
    return r.stdout.decode("utf-8") if text else r.stdout


def _rev():
    return _git("rev-parse", os.environ.get("V13_REV", "HEAD"), text=True).strip()


def _base():
    first = _git("log", "--reverse", "--format=%H", "--grep=^V13:", "HEAD", "--", SCRIPT,
                 text=True).split()[0]
    return _git("rev-parse", f"{first}^", text=True).strip()


def _load_module(src: bytes, name: str, scratch: Path):
    path = scratch / f"make_figures_{name}.py"
    path.write_bytes(src)
    spec = importlib.util.spec_from_file_location(f"make_figures_{name}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _capture(mod, out_dir: Path):
    """Запускает fig_recursion_gif модуля в out_dir, перехватывая каждый кадр (savefig)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    records = []

    def wrapper(self, *args, **kwargs):
        self.canvas.draw()
        r = self.canvas.get_renderer()
        ax = self.axes[0]
        records.append({
            "title": ax.get_title(),
            "ax_bbox": ax.get_window_extent(renderer=r),
            "texts": [(t.get_text(), t.get_window_extent(renderer=r)) for t in ax.texts],
        })
        return _ORIG_SAVEFIG(self, *args, **kwargs)

    with mock.patch.object(Figure, "savefig", wrapper):
        grid, looks = mod.run_recursion()
        mod.fig_recursion_gif(grid, looks, out_dir)
    return records, out_dir / "l10_recursion.gif"


def _regen_gif_cli(src: bytes, scratch: Path) -> Path:
    """Перегенерация GIF «как в шаге 4 спеки»: отдельным процессом `make_figures.py <dir>` на REV.

    Отдельный процесс нужен, чтобы состояние matplotlib pytest-процесса (rcParams, кэши, другие тесты)
    не влияло на байты кадров. Скрипт пишется в собственный каталог scratch, запускается с -I.
    """
    d = scratch / "regen_cli"
    d.mkdir(parents=True, exist_ok=True)
    script = d / "make_figures_rev_cli.py"
    script.write_bytes(src)
    out = d / "out"
    r = subprocess.run([sys.executable, "-I", str(script), str(out)], cwd=str(d),
                       capture_output=True, stdin=subprocess.DEVNULL, timeout=900)
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")[-2000:]
    return out / "l10_recursion.gif"


def _inside(inner, outer):
    return (inner.x0 >= outer.x0 - EPS_PX and inner.x1 <= outer.x1 + EPS_PX
            and inner.y0 >= outer.y0 - EPS_PX and inner.y1 <= outer.y1 + EPS_PX)


def _spent_line(r):
    cands = [s for s in [r["title"], *(t for t, _ in r["texts"])] if "потрачено" in s]
    return cands[0] if len(cands) == 1 else None


# ---------------------------------------------------------------- проверки (возвращают нарушения)
def inv1_violations(records):
    v = []
    if len(records) != N_FRAMES:
        v.append(f"кадров {len(records)}, ожидалось {N_FRAMES}")
    cutoff = 0
    for i, r in enumerate(records, 1):
        for txt, _ in r["texts"]:
            if txt.startswith("потрачено"):
                v.append(f"кадр {i}: текст счётчика внутри осей: {txt!r}")
        if not COUNTER_RE.search(r["title"]):
            v.append(f"кадр {i}: заголовок без «потрачено ... (под $H_0$) ... (под $H_1$)»: {r['title']!r}")
        if r["title"].startswith("Взгляд"):
            cutoff += 1
            eff = [(t, bb) for t, bb in r["texts"] if t.startswith("efficacy")]
            if len(eff) != 1:
                v.append(f"кадр {i} (отсечение): efficacy-подписей {len(eff)}, ожидалась 1")
                continue
            t, bb = eff[0]
            if "(под $H_1$)" not in t:
                v.append(f"кадр {i}: efficacy без «(под $H_1$)»: {t!r}")
            if not _inside(bb, r["ax_bbox"]):
                v.append(f"кадр {i}: efficacy-подпись вне осей: bbox={bb.bounds}, axes={r['ax_bbox'].bounds}")
    if cutoff != N_CUTOFF:
        v.append(f"кадров отсечения {cutoff}, ожидалось {N_CUTOFF}")
    return v


def inv2_violations(rev_records, base_records):
    v = []
    if len(rev_records) != len(base_records):
        return [f"число кадров REV {len(rev_records)} != BASE {len(base_records)}"]
    for i, (a, b) in enumerate(zip(rev_records, base_records), 1):
        sa, sb = _spent_line(a), _spent_line(b)
        if sa is None or sb is None:
            v.append(f"кадр {i}: счётчик не найден (REV={sa is not None}, BASE={sb is not None})")
            continue
        na = (ALPHA_RE.search(sa).group(1), BETA_RE.search(sa).group(1))
        nb = (ALPHA_RE.search(sb).group(1), BETA_RE.search(sb).group(1))
        if na != nb:
            v.append(f"кадр {i}: (α, β) REV={na} != BASE={nb}")
        ea = EFF_NUM_RE.findall("\n".join(t for t, _ in a["texts"]))
        eb = EFF_NUM_RE.findall("\n".join(t for t, _ in b["texts"]))
        if ea != eb:
            v.append(f"кадр {i}: числа efficacy REV={ea} != BASE={eb}")
        if a["title"].split("\n")[0] != b["title"].split("\n")[0]:
            v.append(f"кадр {i}: первая строка заголовка различается")
        ta = [t.replace(" (под $H_1$)", "") for t, _ in a["texts"] if not t.startswith("потрачено")]
        tb = [t for t, _ in b["texts"] if not t.startswith("потрачено")]
        if ta != tb:
            v.append(f"кадр {i}: прочие подписи осей различаются")
    return v


def _module_diff(tree_a, tree_b, skip="fig_recursion_gif"):
    def keep(tree):
        return [n for n in tree.body if not (isinstance(n, ast.FunctionDef) and n.name == skip)]
    a, b = keep(tree_a), keep(tree_b)
    dumps_b = {ast.dump(n) for n in b}
    dumps_a = {ast.dump(n) for n in a}
    diff = [f"только в REV: {ast.unparse(n)[:60]!r}" for n in a if ast.dump(n) not in dumps_b]
    diff += [f"только в BASE: {ast.unparse(n)[:60]!r}" for n in b if ast.dump(n) not in dumps_a]
    return diff


# ---------------------------------------------------------------- фикстуры (один прогон на сессию)
@pytest.fixture(scope="session")
def scratch(tmp_path_factory):
    return tmp_path_factory.mktemp("v13")


@pytest.fixture(scope="session")
def rev_sha():
    return _rev()


@pytest.fixture(scope="session")
def base_sha():
    return _base()


@pytest.fixture(scope="session")
def rev_src(rev_sha):
    return _git("show", f"{rev_sha}:{SCRIPT}")


@pytest.fixture(scope="session")
def base_src(base_sha):
    return _git("show", f"{base_sha}:{SCRIPT}")


@pytest.fixture(scope="session")
def rev_mod(rev_src, scratch):
    return _load_module(rev_src, "rev", scratch)


@pytest.fixture(scope="session")
def base_mod(base_src, scratch):
    return _load_module(base_src, "base", scratch)


@pytest.fixture(scope="session")
def rev_cap(rev_mod, scratch):
    return _capture(rev_mod, scratch / "rev_out")


@pytest.fixture(scope="session")
def base_cap(base_mod, scratch):
    return _capture(base_mod, scratch / "base_out")


def _gif_frames(src):
    im = Image.open(io.BytesIO(src) if isinstance(src, bytes) else src)
    return im.n_frames, [np.asarray(f.convert("RGB")).copy() for f in ImageSequence.Iterator(im)]


# ---------------------------------------------------------------- INV-1 (крит. 1, 2, 3)
def test_inv_1_no_counter_inside_axes_title_has_spent_and_efficacy_label(rev_cap):
    """Счётчик вынесен из осей в заголовок с «под H0/H1»; efficacy-подпись на каждом отсечении помечена «под H1»."""
    records, _ = rev_cap
    assert inv1_violations(records) == []


def test_inv_1_detector_base_fails(base_cap):
    """Детектор: на BASE счётчик внутри осей и заголовок без пометок — проверка должна падать."""
    v = inv1_violations(base_cap[0])
    assert any("текст счётчика внутри осей" in m for m in v), v
    assert any("заголовок без" in m for m in v), v


# ---------------------------------------------------------------- INV-2 (крит. 5)
def test_inv_2_counter_numbers_equal_base(rev_cap, base_cap):
    """α, β в заголовках REV равны значениям счётчика BASE; числа efficacy и прочих подписей не меняются."""
    v = inv2_violations(rev_cap[0], base_cap[0])
    assert v == []


def test_inv_2_detector_doubled_alpha_fails(rev_src, scratch, base_cap):
    """Детектор: cum_a ×2 в памяти → сравнение с BASE должно найти расхождение α."""
    old = b'cum_a = np.cumsum([L["d_alpha"] for L in looks])'
    assert rev_src.count(old) == 1
    mut = _load_module(rev_src.replace(old, b'cum_a = 2 * np.cumsum([L["d_alpha"] for L in looks])'),
                       "mut_alpha", scratch)
    mut_records, _ = _capture(mut, scratch / "mut_out")
    v = inv2_violations(mut_records, base_cap[0])
    assert any("(α, β) REV=" in m for m in v), v


@pytest.mark.slow
def test_inv_2_main_stdout_equal_rev_base(rev_mod, base_mod, scratch):
    """Сводка main() на REV и BASE совпадает (оба запуска — в scratch-каталог)."""
    outs = []
    for name, mod in (("rev", rev_mod), ("base", base_mod)):
        out = scratch / f"main_{name}"
        out.mkdir(exist_ok=True)
        buf = io.StringIO()
        with mock.patch.object(sys, "argv", ["make_figures.py", str(out)]), redirect_stdout(buf):
            mod.main()
        outs.append(buf.getvalue())
    assert outs[0].strip(), "main() ничего не напечатал"
    assert "sum futility=" in outs[0]
    assert outs[0] == outs[1]


# ---------------------------------------------------------------- INV-3 (крит. 4)
def test_inv_3_repo_gif_has_9_frames_and_equals_regeneration_on_rev(rev_src, rev_sha, scratch):
    """GIF в репозитории: 9 кадров, попиксельно равен перегенерации скриптом на REV (отдельный процесс)."""
    regen_path = _regen_gif_cli(rev_src, scratch)
    repo = _git("show", f"{rev_sha}:{GIF}")
    n_repo, repo_frames = _gif_frames(repo)
    n_regen, regen_frames = _gif_frames(regen_path)
    assert n_repo == N_FRAMES, f"кадров в репозитории: {n_repo}"
    assert n_regen == N_FRAMES, f"кадров при перегенерации: {n_regen}"
    diff = [i + 1 for i, (a, b) in enumerate(zip(repo_frames, regen_frames))
            if a.shape != b.shape or not np.array_equal(a, b)]
    assert diff == [], f"кадры, не совпавшие с перегенерацией: {diff}"


def test_inv_3_repo_gif_differs_from_base(rev_sha, base_sha):
    """Кадры GIF в репозитории отличаются от GIF на BASE (иначе правки не было)."""
    _, rev_frames = _gif_frames(_git("show", f"{rev_sha}:{GIF}"))
    n_base, base_frames = _gif_frames(_git("show", f"{base_sha}:{GIF}"))
    assert n_base == N_FRAMES
    same = [i + 1 for i, (a, b) in enumerate(zip(rev_frames, base_frames))
            if a.shape == b.shape and np.array_equal(a, b)]
    assert len(same) < N_FRAMES, f"все кадры совпали с BASE: {same}"


# ---------------------------------------------------------------- INV-4 (крит. 6)
def test_inv_4_module_ast_equal_to_base_except_recursion_gif(rev_src, base_src):
    """Все top-level узлы модуля (функции, присваивания, импорты), кроме fig_recursion_gif, равны BASE."""
    diff = _module_diff(ast.parse(rev_src), ast.parse(base_src))
    assert diff == []


def test_inv_4_detector_fig_trunc_change_fails(rev_src, base_src):
    """Детектор: правка fig_trunc в памяти (лишний оператор) → сравнение AST должно падать."""
    tree = ast.parse(rev_src)
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "fig_trunc")
    fn.body.append(ast.Pass())
    diff = _module_diff(tree, ast.parse(base_src))
    assert any("fig_trunc" in d for d in diff), diff


def test_inv_4_three_pngs_bytes_equal_base(rev_sha, base_sha):
    """Три PNG в assets/ побайтно равны BASE."""
    bad = [p for p in PNGS if _git("show", f"{rev_sha}:{p}") != _git("show", f"{base_sha}:{p}")]
    assert bad == []


def test_inv_4_commits_v13_within_whitelist(rev_sha, base_sha):
    """Файлы коммитов «V13:» — внутри белого списка; в каталоге assets/ разница BASE..REV — тоже.

    Разница BASE..REV по всему репозиторию не берётся: на HEAD могут лежать коммиты других задач.
    """
    def ok(path):
        return any(fnmatch.fnmatchcase(path, pat) for pat in WHITELIST)

    in_commits = set(_git("log", "--format=", "--name-only", "--grep=^V13:", rev_sha,
                          text=True).splitlines()) - {""}
    in_assets = set(_git("diff", "--name-only", base_sha, rev_sha, "--", FIG_DIR,
                         text=True).splitlines()) - {""}
    assert [p for p in in_commits if not ok(p)] == []
    assert [p for p in in_assets if not ok(p)] == []
```
