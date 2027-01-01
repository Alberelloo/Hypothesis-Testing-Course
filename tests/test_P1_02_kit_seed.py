"""P1-02, фаза 1A: кит `--seed` (F1-I1 — изоляция override, F1-I2, F1-I9; baseline v2 из `tests/p1_02_baseline.py`).

Регрессия против T0 (F1-I1) в pytest не зашита: её запускает тестер T1 через помощника
`tests/p1_02_build_compare.py` с baseline `reports-local/p1-02-baseline/`. Здесь — постоянные проверки:
канонические SHA после P1-10-1 (51 ячейка teacher, 79 чисел), изоляция `--seed 5100` (побайтное равенство канонической сборке, манифесты
различаются только `seed_override`), сборка `--seed SEED_FREE_START` через CLI, реальное изменение данных.

Маркеры: как в `tests/test_ENV34c_p1.py` — сборки (~5 с) там не помечены `slow`; здесь так же.
"""
import hashlib
import json
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from practice_kit import build as B      # noqa: E402
import p1_02_baseline as BASE            # noqa: E402

CASE = "p1-clt-delta-ecom"
SKEL = ROOT / "practice-kit" / "skeletons" / "p1-clt-delta"
REVIEWER = "tests/test_P1_02_kit_seed.py"


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _tree(out):
    """{относительный путь: sha256} всех файлов комплекта."""
    return {p.relative_to(out).as_posix(): _sha(p) for p in sorted(Path(out).rglob("*")) if p.is_file()}


def _cli(*args):
    return subprocess.run([sys.executable, "-X", "utf8", "-m", "practice_kit", *args], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8")


@pytest.fixture(scope="module")
def canonical(tmp_path_factory):
    """Каноническая сборка без `--seed` (seed из case.toml — 5100)."""
    out = tmp_path_factory.mktemp("p102_canonical") / "kit"
    summary = B.build(CASE, out=out, reviewer=REVIEWER)
    assert summary["seed"] == BASE.CANONICAL_SEED
    return out


@pytest.fixture(scope="module")
def canonical_as_override(tmp_path_factory):
    """`build --seed 5100`: тот же старт, что и канонический, но как явный override."""
    out = tmp_path_factory.mktemp("p102_seed5100") / "kit"
    summary = B.build(CASE, out=out, reviewer=REVIEWER, seed=BASE.CANONICAL_START)
    assert summary["seed"] == BASE.CANONICAL_SEED
    return out


@pytest.fixture(scope="module")
def seed_free(tmp_path_factory):
    """`python -m practice_kit build … --seed SEED_FREE_START … --out … --reviewer …` через CLI."""
    out = tmp_path_factory.mktemp("p102_seed_free") / "kit"
    proc = _cli("build", CASE, "--seed", str(BASE.SEED_FREE_START), "--out", out.as_posix(),
                "--reviewer", REVIEWER)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return out


def test_canonical_matches_phase_1a_baseline(canonical):
    """Каноническая сборка после A1–A3 совпадает с константами `tests/p1_02_baseline.py` (TC1-6)."""
    mf = _json(canonical / "manifest.json")
    assert _sha(canonical / "practice.ipynb") == BASE.CANONICAL_TEACHER_NB_SHA256
    assert _sha(canonical / "student" / "practice.ipynb") == BASE.CANONICAL_STUDENT_NB_SHA256
    assert _sha(canonical / "numbers.json") == BASE.CANONICAL_NUMBERS_SHA256
    assert mf["notebook_sha256"] == BASE.CANONICAL_TEACHER_NB_SHA256
    assert mf["student_sha256"] == BASE.CANONICAL_STUDENT_NB_SHA256
    assert mf["numbers_sha256"] == BASE.CANONICAL_NUMBERS_SHA256
    assert mf["seed"] == BASE.CANONICAL_SEED
    assert mf["seed_override"] is None
    assert mf["seed_search"]["from"] == BASE.CANONICAL_START
    assert len(_json(canonical / "numbers.json")) == 79


def test_seed_5100_override_is_byte_identical_to_canonical(canonical, canonical_as_override):
    """F1-I1 (изоляция A1): `--seed 5100` == сборка без `--seed`; манифесты различаются только `seed_override`."""
    a, b = _tree(canonical), _tree(canonical_as_override)
    assert set(a) == set(b)
    assert [rel for rel in sorted(a) if a[rel] != b[rel]] == ["manifest.json"]
    ma, mb = _json(canonical / "manifest.json"), _json(canonical_as_override / "manifest.json")
    assert ma["seed_override"] is None and mb["seed_override"] == BASE.CANONICAL_START
    diff = sorted(k for k in set(ma) | set(mb) if ma.get(k) != mb.get(k))
    assert diff == ["seed_override"], diff
    assert ma["seed"] == mb["seed"] == BASE.CANONICAL_SEED


def test_seed_override_free_start_cli(seed_free):
    """F1-I2: CLI `--seed SEED_FREE_START` rc 0; from/seed_override = старт, принятый seed в диапазоне; truth; student."""
    mf = _json(seed_free / "manifest.json")
    assert mf["seed_search"]["from"] == BASE.SEED_FREE_START
    assert mf["seed_override"] == BASE.SEED_FREE_START
    top = BASE.SEED_FREE_START + mf["seed_search"]["max_tries"]
    assert BASE.SEED_FREE_START <= mf["seed"] < top
    assert mf["seed_search"]["tries"][0]["seed"] == BASE.SEED_FREE_START
    truth = _json(seed_free / "data" / "truth.json")
    assert truth["seed"] == mf["seed"]
    assert _sha(seed_free / "student" / "practice.ipynb") == BASE.CANONICAL_STUDENT_NB_SHA256
    # case.toml / blocks.json на диске не тронуты: seed подменялся только в памяти
    assert tomllib.loads((ROOT / "practice-kit" / "cases" / CASE / "case.toml").read_text(encoding="utf-8"))["seed"] == 5100
    status = subprocess.run(["git", "status", "--porcelain", "--", "practice-kit/cases"], cwd=ROOT,
                            capture_output=True, text=True, encoding="utf-8")
    assert status.returncode == 0 and status.stdout.strip() == "", status.stdout


def test_seed_override_really_changes_data(canonical, seed_free):
    """F1-I9: override не no-op — numbers.json, truth.json и data-таблицы отличаются от канонических."""
    assert _sha(seed_free / "numbers.json") != BASE.CANONICAL_NUMBERS_SHA256
    assert _sha(seed_free / "numbers.json") != _sha(canonical / "numbers.json")
    assert _sha(seed_free / "data" / "truth.json") != _sha(canonical / "data" / "truth.json")
    for name in ("visitors.csv", "users.csv", "orders.csv"):
        assert _sha(seed_free / "data" / name) != _sha(canonical / "data" / name), name
    # F1-I9 (решение архитектора): plan.json от seed не зависит — побайтно равен каноническому.
    assert _sha(seed_free / "data" / "plan.json") == _sha(canonical / "data" / "plan.json")
    mf = _json(seed_free / "manifest.json")
    mf0 = _json(canonical / "manifest.json")
    assert mf["numbers_sha256"] != mf0["numbers_sha256"]
    assert mf["truth_sha256"] != mf0["truth_sha256"]


def test_seed_5100_override_keeps_data(canonical, canonical_as_override):
    """F1-I9 (вторая половина): при `--seed 5100` numbers.json, truth.json, data/* равны каноническим."""
    for rel in ("numbers.json", "data/truth.json", "data/plan.json", "data/visitors.csv",
                "data/users.csv", "data/orders.csv"):
        assert _sha(canonical_as_override / rel) == _sha(canonical / rel), rel
