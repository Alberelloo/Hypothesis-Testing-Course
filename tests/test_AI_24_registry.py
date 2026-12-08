"""Тесты AI-24b (specs/AI-24.md): реестр, ключи, CLI и фикстура вариантов П5 из движка.

INV-24-4 (критерий 6), INV-24-5 (критерии 7, 9), INV-24-6 (критерий 8), INV-24-7 (критерии 10, 11),
INV-24-8 (критерии 12, 13).
"""
import ast
import csv
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import tomllib
from pathlib import Path

import jsonschema
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ai-track"))
from variants.p5.build import REGISTRY_COLUMNS, make_variants  # noqa: E402
from variants.p5.make_key import KNOWN_ERRORS_PATH  # noqa: E402

BUILD = ROOT / "ai-track" / "variants" / "p5" / "build.py"
P5_DIR = ROOT / "ai-track" / "variants" / "p5"
FIXTURE = ROOT / "ai-track" / "fixtures" / "engine-p5"
CONTRACTS = ROOT / "ai-track" / "contracts"
KEY_SCHEMA = json.loads((CONTRACTS / "variant-key.schema.json").read_text(encoding="utf-8"))
ROW_SCHEMA = json.loads((CONTRACTS / "registry-row.schema.json").read_text(encoding="utf-8"))
COURSE = ROOT / "1. Дизайн и анализ экспериментов"
BANK = COURSE / "bank"
PACK_TOML = ROOT / "ai-track" / "engine" / "packs" / "ecom" / "pack.toml"
ENTROPY = 20261207
TASK_ID = "p5-group-clusters"
BASE = "d74dd70"
MC_RE = re.compile(r"\*ID:\* `(MC-[a-z]+-[1-5][a-d])`")


def _run(out, *extra, entropy=ENTROPY, n=2, hashseed="0"):
    env = {**os.environ, "PYTHONHASHSEED": hashseed}
    return subprocess.run([sys.executable, str(BUILD), "--out", str(out), "--n-accepted", str(n),
                           "--entropy", str(entropy), "--allow-dirty", *extra],
                          capture_output=True, text=True, env=env, cwd=str(out.parent))


def _tree(d):
    return {str(p.relative_to(d)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(d.rglob("*")) if p.is_file()}


def _registry(d):
    with open(d / "registry.csv", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames, list(reader)


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("p5build") / "out"
    r = _run(out)
    assert r.returncode == 0, r.stderr
    assert str(ENTROPY) not in r.stdout + r.stderr, "entropy напечатана"
    return out


# ---------------------------------------------------------------- INV-24-4, критерий 6
def test_inv_24_4_deterministic_across_processes(tmp_path, built):
    out = tmp_path / "second"
    r = _run(out, hashseed="1")
    assert r.returncode == 0, r.stderr
    a, b = _tree(built), _tree(out)
    assert a and a == b


# ---------------------------------------------------------------- INV-24-5, критерии 7, 9
def _keys(d):
    return sorted((d / "keys" / TASK_ID).glob("*.json"))


def test_inv_24_5_key_fields_not_in_student_tables(built):
    for kp in _keys(built):
        key = json.loads(kp.read_text(encoding="utf-8"))
        hidden = set(key["dgp_truth"]) | set(key["reference"])
        vdir = built / "data" / kp.stem
        csvs = sorted(vdir.glob("*.csv"))
        assert [p.name for p in csvs] == ["assignments.csv", "orders.csv"]
        for p in csvs:
            header = p.read_text(encoding="utf-8").splitlines()[0].split(",")
            assert not set(header) & hidden, (p, set(header) & hidden)
        for p in [*csvs, vdir / "manifest.json"]:
            text = p.read_text(encoding="utf-8")
            for word in ("seed", "truth", "reference"):
                assert word not in text, (p.name, word)


def test_inv_24_5_manifest_matches_files(built):
    for kp in _keys(built):
        vdir = built / "data" / kp.stem
        manifest = json.loads((vdir / "manifest.json").read_text(encoding="utf-8"))
        assert [m["path"] for m in manifest] == ["data/assignments.csv", "data/orders.csv"]
        for m in manifest:
            p = vdir / Path(m["path"]).name
            assert m["sha256"] == hashlib.sha256(p.read_bytes()).hexdigest()
            assert m["rows"] == len(p.read_text(encoding="utf-8").splitlines()) - 1


def _check_schemas(d):
    fields, rows = _registry(d)
    assert tuple(fields) == REGISTRY_COLUMNS == tuple(ROW_SCHEMA["required"])
    for row in rows:
        jsonschema.validate(row, ROW_SCHEMA)
        assert 0 <= int(row["seed"]) < 2 ** 63
    ids = [r["variant_id"] for r in rows]
    assert len(ids) == len(set(ids))
    keys = _keys(d)
    assert len(keys) == sum(r["status"] == "accepted" for r in rows)
    for kp in keys:
        key = json.loads(kp.read_text(encoding="utf-8"))
        jsonschema.validate(key, KEY_SCHEMA)
        assert 0 <= key["generator"]["seed"] < 2 ** 63
        assert key["variant_id"] == kp.stem
        # проверки движка ∪ {mc_normal_approx} (specs/AI-24c.md, решение формана 2)
        assert key["self_checks"] == {n: True for n in ("C0", "C1", "C2", "C3", "C4", "closed_form", "C5",
                                                         "mc_normal_approx")}
        assert key["generator"]["name"].startswith("engine:ecom/p5_clusters@")
        for field in ("placebo_naive_rate", "placebo_cluster_rate", "placebo_agg_rate"):
            ref = key["reference"][field]["permutation"]
            assert math.isclose(ref["mcse"], math.sqrt(ref["value"] * (1 - ref["value"]) / 1000), rel_tol=1e-12)
        ke = key["known_errors"]
        assert ke == [{"field": "cluster_p", "value": key["reference"]["naive_p"]["welch_orders"]["value"],
                       "misconception_id": "MC-trust-4a",
                       "label": "p-value Welch по заказам вместо кластерного вывода"}]


def test_inv_24_5_schemas_and_seeds(built):
    _check_schemas(built)


def test_inv_24_5_fixture_schemas():
    _check_schemas(FIXTURE)


# ---------------------------------------------------------------- INV-24-6, критерий 8
def test_inv_24_6_rejected_have_no_key_or_data(built):
    _, rows = _registry(built)
    assert any(r["status"] == "rejected" for r in rows)
    for r in rows:
        has_key = (built / "keys" / TASK_ID / f"{r['variant_id']}.json").exists()
        has_data = (built / "data" / r["variant_id"]).exists()
        if r["status"] == "rejected":
            assert not has_key and not has_data and r["reason"]
        else:
            assert has_key and has_data and r["reason"] == ""


def test_inv_24_6_negative_selection_theta5():
    rows, accepted = make_variants(entropy=ENTROPY, n_accepted=1, max_candidates=20, overrides={"theta": 5.0},
                                   strict=False)
    assert accepted == []
    assert len(rows) == 20 and all(r["status"] == "rejected" for r in rows)
    assert all(r["reason"].startswith("C2:") for r in rows), [r["reason"] for r in rows]


def test_inv_24_6_cli_does_not_call_strict_false():
    tree = ast.parse(BUILD.read_text(encoding="utf-8"))
    main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
    for node in ast.walk(main):
        if isinstance(node, ast.keyword):
            assert node.arg != "strict", "CLI передаёт strict"
    calls = [n for n in ast.walk(main) if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "make_variants"]
    assert calls and all(len(c.args) == 3 and not c.keywords for c in calls)


# ---------------------------------------------------------------- INV-24-7, критерии 10, 11
def test_inv_24_7_out_inside_repo_refused():
    target = P5_DIR / "_out_inside_repo_test"
    assert not target.exists()
    r = subprocess.run([sys.executable, str(BUILD), "--out", str(target), "--n-accepted", "1",
                        "--entropy", str(ENTROPY), "--allow-dirty"], capture_output=True, text=True)
    assert r.returncode == 2, r.stderr
    assert not target.exists()


def _git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], check=True, capture_output=True, text=True).stdout


def _is_key(path):
    try:
        jsonschema.validate(json.loads(path.read_text(encoding="utf-8")), KEY_SCHEMA)
    except (json.JSONDecodeError, UnicodeDecodeError, jsonschema.ValidationError):
        return False
    return True


def _fixture_readme_first_line(path):
    """Первая строка README ближайшего каталога-фикстуры (вверх до `ai-track/fixtures/`)."""
    fixtures = ROOT / "ai-track" / "fixtures"
    d = path.parent
    while d != fixtures.parent:
        readme = d / "README.md"
        if readme.exists():
            return d, readme.read_text(encoding="utf-8").splitlines()[0]
        d = d.parent
    return None, None


def test_inv_24_7_no_working_keys_or_registries_in_git():
    examples = "ai-track/contracts/examples/"
    fixtures = "ai-track/fixtures/"
    problems, fixture_files = [], []
    for rel in _git("ls-files", "-z").split("\0"):
        if not rel:
            continue
        path = ROOT / rel
        is_registry = path.name == "registry.csv"
        is_key = rel.endswith(".json") and path.exists() and _is_key(path)
        if not (is_registry or is_key):
            continue
        if rel.startswith(examples):
            continue
        if not rel.startswith(fixtures):
            problems.append(f"вне фикстур: {rel}")
            continue
        fixture_files.append(rel)
        d, first = _fixture_readme_first_line(path)
        if d is None:
            problems.append(f"нет README фикстуры: {rel}")
        elif d == ROOT / "ai-track" / "fixtures":
            # единственное исключение (решение формана, specs/AI-24.md, п. 2): README корня `ai-track/fixtures/`
            # — фикстура грейдера AI-06, первая строка «# СИНТЕТИЧЕСКАЯ ФИКСТУРА …», в AI-24 не меняется
            if "ФИКСТУРА" not in first:
                problems.append(f"{d.relative_to(ROOT)}/README.md: первая строка {first!r}")
        elif not first.startswith("ФИКСТУРА"):
            # каталоги `ai-track/fixtures/<имя>/` — строгое правило критерия 11
            problems.append(f"{d.relative_to(ROOT)}/README.md: первая строка {first!r}")
    assert "ai-track/fixtures/engine-p5/registry.csv" in fixture_files
    assert not problems, "\n".join(problems)


def test_inv_24_7_fixture_readme_first_line():
    first = (FIXTURE / "README.md").read_text(encoding="utf-8").splitlines()[0]
    assert first == "ФИКСТУРА — не рабочий вариант: entropy публична, ключ восстанавливается из кода."


def _strip_commit(d):
    out = {}
    for p in sorted(d.rglob("*")):
        if not p.is_file() or p.name == "README.md":
            continue
        rel = str(p.relative_to(d))
        if p.suffix == ".json" and "keys" in p.parts:
            obj = json.loads(p.read_text(encoding="utf-8"))
            obj["generator"].pop("commit")
            out[rel] = obj
        elif p.name == "registry.csv":
            fields, rows = _registry(d)
            out[rel] = (fields, [{k: v for k, v in r.items() if k != "generator_commit"} for r in rows])
        else:
            out[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def test_inv_24_7_fixture_rebuild_equal_except_commit(built):
    assert _strip_commit(FIXTURE) == _strip_commit(built)


def test_inv_24_7_fixture_entropy_not_a_seminar_seed():
    seeds = set()
    for gen in COURSE.glob("*/data/generate*.py"):
        for m in re.finditer(r"^SEED\s*=\s*(\d+)", gen.read_text(encoding="utf-8"), re.M):
            seeds.add(int(m.group(1)))
    assert seeds and ENTROPY not in seeds


# ---------------------------------------------------------------- INV-24-8, критерии 12, 13
def _bank_ids():
    found = {}
    for md in sorted(BANK.glob("*.md")):
        for line in md.read_text(encoding="utf-8").splitlines():
            for m in MC_RE.finditer(line):
                found.setdefault(m.group(1), []).append((md.name, line))
    return found


def test_inv_24_8_known_errors_toml_dl11():
    raw = KNOWN_ERRORS_PATH.read_text(encoding="utf-8")
    cfg = tomllib.loads(raw)
    assert cfg["naive_p"]["misconception_id"] == "MC-trust-4a"
    assert cfg["naive_p"]["field"] == "cluster_p"
    for spec in cfg.values():
        assert "approx" not in spec
    assert "approx" not in raw


def test_inv_24_8_misconception_ids_exist_in_bank_once():
    bank = _bank_ids()
    ids = {spec["misconception_id"] for spec in tomllib.loads(KNOWN_ERRORS_PATH.read_text(encoding="utf-8")).values()}
    for kp in _keys(FIXTURE):
        ids |= {e["misconception_id"] for e in json.loads(kp.read_text(encoding="utf-8"))["known_errors"]}
    assert ids == {"MC-trust-4a"}
    for mc in ids:
        assert len(bank.get(mc, [])) == 1, (mc, bank.get(mc))
    fname, line = bank["MC-trust-4a"][0]
    assert fname == "05-p3-trust-clusters.md"
    assert "*Заблуждение:*" in line and "кластерной рандомизации" in line


def test_inv_24_8_no_temporary_markers():
    texts = [p.read_text(encoding="utf-8") for p in _keys(FIXTURE)]
    texts.append((FIXTURE / "README.md").read_text(encoding="utf-8"))
    for t in texts:
        for s in ("ВРЕМЕННО", "приближ", "AI-40"):
            assert s not in t


def test_inv_24_8_ai24_commits_do_not_touch_bank():
    commits = _git("log", "--format=%H", "-E", "--grep=^AI-24[a-z]?:", f"{BASE}..HEAD").split()
    assert commits
    for sha in commits:
        names = _git("show", "--name-only", "--format=", sha).splitlines()
        assert not [n for n in names if "/bank/" in n or n.startswith("bank/")], sha


def test_inv_24_8_dl09_readme_and_point_corridors():
    readme = (P5_DIR / "README.md").read_text(encoding="utf-8")
    assert "варианты различаются реализацией случайности, не параметрами" in readme
    with open(PACK_TOML, "rb") as f:
        params = tomllib.load(f)["scenarios"]["p5_clusters"]["params"]
    assert params
    for name, spec in params.items():
        assert spec["corridor"][0] == spec["corridor"][1] == spec["default"], name
