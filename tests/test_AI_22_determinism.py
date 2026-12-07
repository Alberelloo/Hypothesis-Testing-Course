"""Тесты AI-22 (specs/AI-22.md): INV-22-1 — детерминизм по зерну (ENG-1, INV-3) и критерий 3.

Межпроцессный тест: `build_variant(_toy, …, seed)` + `write_tables` + `canonical_json(truth)`.
"""
import hashlib
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ai-track"))
import engine  # noqa: E402
from engine.params import ParamSpec, resolve  # noqa: E402
from engine.seeds import stream  # noqa: E402

SEED = 2 ** 62 + 7

SCRIPT = r"""
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from engine.core import build_variant
from engine.io import canonical_json, write_tables
from engine.packs._toy import PACK
seed, out = int(sys.argv[2]), Path(sys.argv[3])
v = build_variant(PACK, "clusters", seed)
write_tables(v.tables, out)
(out / "truth.json").write_text(canonical_json(v.truth), encoding="utf-8")
"""


def _run(tmp_path, seed, hashseed, tag):
    out = tmp_path / tag
    script = tmp_path / "make.py"
    script.write_text(SCRIPT, encoding="utf-8")
    env = dict(os.environ, PYTHONHASHSEED=str(hashseed))
    subprocess.run([sys.executable, str(script), str(ROOT / "ai-track"), str(seed), str(out)],
                   check=True, env=env, cwd=tmp_path)
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.iterdir())}


def test_inv_22_1_two_processes_bytewise_equal(tmp_path):
    a = _run(tmp_path, SEED, 0, "a")
    b = _run(tmp_path, SEED, 1, "b")
    print(a)
    assert set(a) == {"units.csv", "events.csv", "truth.json"}
    assert a == b


def test_inv_22_1_different_seeds_differ(tmp_path):
    a = _run(tmp_path, SEED, 0, "a")
    c = _run(tmp_path, SEED + 1, 0, "c")
    assert a["events.csv"] != c["events.csv"]


def test_engine_version():
    assert engine.ENGINE_VERSION == "1"


def test_criterion_3_new_stream_does_not_change_old():
    alone = stream(SEED, "old").random(50)
    new = stream(SEED, "new")
    new.random(1000)
    old = stream(SEED, "old")
    stream(SEED, "new").normal(size=7)
    assert np.array_equal(old.random(50), alone)
    assert not np.array_equal(stream(SEED, "new").random(50), alone)


SPECS = [ParamSpec("icc", "доля", 0.05, (0.0, 0.5), (0.04, 0.06), "float"),
         ParamSpec("k", "кластеров", 40, (2, 1000), (40, 40), "int"),
         ParamSpec("pre_period", "", False, None, None, "bool")]


def test_criterion_3_resolve():
    assert resolve(SPECS) == {"icc": 0.05, "k": 40, "pre_period": False}
    with pytest.raises(KeyError):
        resolve(SPECS, {"unknown": 1})
    with pytest.raises(ValueError):
        resolve(SPECS, {"icc": 0.9})
    with pytest.raises(ValueError):
        resolve(SPECS, {"icc": 0.9}, strict=False)
    with pytest.raises(ValueError):
        resolve(SPECS, {"icc": 0.1}, strict=True)
    assert resolve(SPECS, {"icc": 0.1}, strict=False)["icc"] == 0.1
