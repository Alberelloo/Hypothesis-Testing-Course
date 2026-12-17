"""ENV-65: глобальные опции pandas из AI-трека не утекают в процесс; сборка кита не зависит от состояния процесса.

Диагноз (reports/coder-ENV-65.md): `test_AI_30` исполняет ячейки П4 через `nbexec.run_cells`, cell-002 ноутбука
вызывает `pd.set_option("display.float_format", …)`, опция оставалась в процессе pytest — и сборка кита
in-process (`test_ENV34b::test_env136…`, fixtures `kit` в test_ENV34c_p1…p7) печатала таблицы иначе, чем
CLI-сборка (sha256 practice.ipynb 991552… вместо записи ревью 7b1ffa…).

Инварианты:
  ENV-65-INV-1 — `run_cells` возвращает процессу его состояние (все опции pandas, печать numpy, фильтры warnings,
                 rcParams matplotlib) — и штатно, и при `CellError`; сами ячейки при этом видят опции, которые
                 выставили предыдущие ячейки (изоляция — вокруг `run_cells`, а не между ячейками);
  ENV-65-INV-2 — реальная cell-002 П4 не оставляет опцию в процессе, а сборка кита после неё — с sha256 записи
                 ревью (та самая последовательность «AI-30, затем ENV-34»);
  ENV-65-INV-3 — сборка in-process не зависит от опций вызывающего процесса (float_format pandas, precision numpy):
                 sha256 practice.ipynb равен записи ревью (= CLI-сборка во свежем процессе); состояние вызывающего
                 процесса после сборки — как до, в том числе когда ячейка упала (BuildError);
  ENV-65-INV-4 — таблица канонических опций numpy в kit/build.py равна умолчаниям свежего интерпретатора.
"""
import copy
import hashlib
import json
import subprocess
import sys
import textwrap
import warnings
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))                    # pytest не кладёт корень репозитория в sys.path
sys.path.insert(0, str(ROOT / "ai-track"))

from practice_kit import build as B             # noqa: E402
from variants.common import nbexec              # noqa: E402

CASE = "p2-checkout-ecom"
REVIEW = json.loads((ROOT / "practice-kit" / "reviews" / f"{CASE}@1.json").read_text(encoding="utf-8"))
LEAK_FMT = lambda v: f"{v:,.3f}"                 # noqa: E731 — формат cell-002 П4 / diag формана


def _nb(*sources):
    """Ноутбук из code-ячеек c0…cn (формат dict — как load_notebook)."""
    return {"cells": [{"cell_type": "code", "id": f"c{i}", "metadata": {}, "execution_count": None, "outputs": [],
                       "source": src.splitlines(True)} for i, src in enumerate(sources)]}


POLLUTE = textwrap.dedent('''
    import warnings
    import numpy as np
    import pandas as pd
    import matplotlib
    pd.set_option("display.float_format", lambda v: f"{v:,.3f}")
    pd.set_option("display.precision", 2)
    np.set_printoptions(precision=2, suppress=True)
    warnings.simplefilter("ignore")
    matplotlib.rcParams["axes.grid"] = not matplotlib.rcParams["axes.grid"]
''')
OBSERVE = "seen = (pd.get_option('display.float_format') is not None, np.get_printoptions()['precision'])"


def _snapshot():
    """Состояние процесса, которое обязаны вернуть run_cells и build."""
    return {"pd": copy.deepcopy(pd._config.config._global_config), "np": np.get_printoptions(),
            "filters": list(warnings.filters), "grid": matplotlib.rcParams["axes.grid"]}


def _p4_notebook():
    found = sorted(ROOT.glob("*/П4. */practice.ipynb"))
    assert len(found) == 1, found
    return nbexec.load_notebook(found[0])


def _sha(out):
    return hashlib.sha256((out / "practice.ipynb").read_bytes()).hexdigest()


# ---------------------------------------------------------------- ENV-65-INV-1: run_cells возвращает состояние
def test_env65_inv_1_run_cells_returns_process_state(tmp_path):
    before = _snapshot()
    ns = nbexec.run_cells(_nb(POLLUTE, OBSERVE), ["c0", "c1"], tmp_path)
    assert ns["seen"] == (True, 2), "ячейки должны видеть опции, выставленные предыдущими ячейками"
    assert _snapshot() == before


def test_env65_inv_1_run_cells_returns_state_after_cell_error(tmp_path):
    before = _snapshot()
    with pytest.raises(nbexec.CellError) as exc:
        nbexec.run_cells(_nb(POLLUTE, "raise RuntimeError('boom')"), ["c0", "c1"], tmp_path)
    assert exc.value.cell_id == "c1"
    assert _snapshot() == before


# ---------------------------------------------------------------- ENV-65-INV-2: реальная утечка AI-30 → ENV-34
def test_env65_inv_2_p4_cell_002_does_not_leak_and_kit_builds_canonically(tmp_path):
    nb = _p4_notebook()
    assert 'pd.set_option("display.float_format"' in "".join(nbexec.code_cells(nb)["cell-002"])
    before = _snapshot()
    nbexec.run_cells(nb, ["cell-002"], tmp_path)
    assert _snapshot() == before
    assert pd.get_option("display.float_format") is None, \
        "в процессе остался display.float_format: его выставил чужой тест (утечка класса ENV-65)"
    summary = B.build(CASE, out=tmp_path / "kit", reviewer="tests/test_ENV65.py")
    assert summary["manifest"]["notebook_sha256"] == _sha(tmp_path / "kit") == REVIEW["notebook_sha256"]
    assert _snapshot() == before


# ---------------------------------------------------------------- ENV-65-INV-3: сборка кита — каноническая
def test_env65_inv_3_build_ignores_caller_options(tmp_path):
    """Опции вызывающего процесса на сборку не влияют и переживают её (как pytest с чужим display.float_format)."""
    with pd.option_context("display.float_format", LEAK_FMT), np.printoptions(precision=3, suppress=True):
        out = tmp_path / "kit"
        B.build(CASE, out=out, reviewer="tests/test_ENV65.py")
        assert pd.get_option("display.float_format") is LEAK_FMT, "сборка не вернула опцию вызывающего процесса"
        assert np.get_printoptions()["precision"] == 3 and np.get_printoptions()["suppress"] is True
        assert _sha(out) == REVIEW["notebook_sha256"], "вывод ноутбука зависит от опций вызывающего процесса"


def test_env65_inv_3_build_returns_state_when_cell_fails(tmp_path, monkeypatch):
    real, calls = B.exec_cell, []

    def failing(ns, source, cell_id):
        calls.append(cell_id)
        if len(calls) == 2:
            raise RuntimeError("ячейка упала")
        return real(ns, source, cell_id)

    monkeypatch.setattr(B, "exec_cell", failing)
    with pd.option_context("display.float_format", LEAK_FMT), np.printoptions(precision=3):
        with pytest.raises(B.BuildError, match="ячейка упала"):
            B.build(CASE, out=tmp_path / "kit", reviewer="tests/test_ENV65.py")
        assert pd.get_option("display.float_format") is LEAK_FMT and np.get_printoptions()["precision"] == 3
    assert not (tmp_path / "kit" / "practice.ipynb").exists()


# ---------------------------------------------------------------- ENV-65-INV-4: канонические опции numpy
def test_env65_inv_4_numpy_canonical_defaults_match_fresh_interpreter():
    code = "import json, numpy as np; print(json.dumps(np.get_printoptions()))"
    proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert dict(B._NUMPY_PRINT_DEFAULTS) == json.loads(proc.stdout)
