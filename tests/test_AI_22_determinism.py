"""Тесты AI-22 (specs/AI-22.md): INV-22-1 — детерминизм по зерну (ENG-1, INV-3) и критерий 3.

AI-22a: `build_variant` и пак `_toy` появятся в AI-22b; до этого межпроцессный тест строит таблицы
и истину из именованных потоков ядра (`stream`) и пишет их `write_tables` + `canonical_json`.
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
import pandas as pd
sys.path.insert(0, sys.argv[1])
from engine.io import canonical_json, write_tables
from engine.seeds import stream, offset_stream
seed, out = int(sys.argv[2]), Path(sys.argv[3])
rng_u, rng_e, rng_o = stream(seed, "units"), stream(seed, "events"), offset_stream(seed, 10_000)
units = pd.DataFrame({"unit_id": [f"u{i:03d}" for i in range(30)],
                      "group": rng_u.integers(0, 2, 30)})
events = pd.DataFrame({"event_id": [f"e{i:04d}" for i in range(200)],
                       "unit_id": rng_e.choice(units["unit_id"].to_numpy(), 200),
                       "value": rng_e.normal(30.0, 8.0, 200).round(1),
                       "noise": rng_o.random(200)})
write_tables({"units": units, "events": events}, out)
truth = {"mean_value": float(events["value"].mean()), "n_events": int(len(events)), "breakages": "",
         "label": "истина"}
(out / "truth.json").write_text(canonical_json(truth), encoding="utf-8")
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
