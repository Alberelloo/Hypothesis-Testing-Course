"""Тесты AI-22 (specs/AI-22.md): критерий 1 (validate_seed), канонический вывод и отпечаток параметров."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ai-track"))
from engine.io import canonical_json, write_tables  # noqa: E402
from engine.params import params_sha256  # noqa: E402
from engine.seeds import SEED_BITS, validate_seed  # noqa: E402


@pytest.mark.parametrize("bad", [-1, 2 ** 63, True, 1.0, "1"])
def test_criterion_1_rejects(bad):
    with pytest.raises(ValueError):
        validate_seed(bad)


@pytest.mark.parametrize("good", [0, 2 ** 63 - 1])
def test_criterion_1_accepts(good):
    assert SEED_BITS == 63
    assert validate_seed(good) == good


def test_canonical_json_format():
    s = canonical_json({"b": 1, "a": "истина", "c": [1.5, None, True]})
    assert s.endswith("}\n") and s.index('"a"') < s.index('"b"') and "истина" in s
    assert s == canonical_json({"c": [1.5, None, True], "a": "истина", "b": 1})


@pytest.mark.parametrize("bad", [np.float64(1.0), np.int64(1), np.bool_(True)])
def test_canonical_json_rejects_numpy(bad):
    with pytest.raises(TypeError):
        canonical_json({"x": bad})


def test_canonical_json_rejects_nan():
    with pytest.raises(ValueError):
        canonical_json({"x": float("nan")})


def test_write_tables_format(tmp_path):
    df = pd.DataFrame({"b": [1, 2], "a": ["x", "я"]})
    paths = write_tables({"t": df}, tmp_path / "out")
    raw = paths["t"].read_bytes()
    assert raw == "b,a\n1,x\n2,я\n".encode("utf-8")


def test_params_sha256_depends_on_version():
    p = {"icc": 0.05, "k": 40}
    h1 = params_sha256("ecom", "p5", p, "1")
    assert h1 == params_sha256("ecom", "p5", dict(reversed(list(p.items()))), "1")
    assert h1 != params_sha256("ecom", "p5", p, "2")
    assert len(h1) == 64
