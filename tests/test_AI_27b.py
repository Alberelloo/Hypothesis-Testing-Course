"""AI-27b (specs/AI-27.md): build.py П3 — офлайн-сборка, детерминизм, реестр, фикстура, доля принятых, паритет.

AI27-INV-1 (критерии 1–2), AI27-INV-3 (критерии 3, 6 на фикстуре и свежей сборке), AI27-INV-5 (критерий 5),
AI27-INV-6 (критерий 7, реальная панель), AI27-INV-7 (критерий 8, фикстура, коридор).
Офлайн-сборки идут на ТЕСТОВОЙ синтетической панели (`--synthetic-panel`), не на Rossmann: они доказывают
работоспособность кода и отбора; доля принятых на синтетике не оценивает долю на Rossmann.
"""
import ast
import csv
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import textwrap
import time
import tomllib
from pathlib import Path

import jsonschema
import pandas as pd
import pytest

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
from _ai_p3_panels import network_blocked  # noqa: E402

ROOT = TESTS.parent
sys.path.insert(0, str(ROOT / "ai-track"))
from engine.rates import proportion_ci  # noqa: E402
from grader.compare import check_key  # noqa: E402
from variants.p3 import build as B  # noqa: E402
from variants.p3 import make_key as K  # noqa: E402
from variants.p3 import synthetic_rossmann as S  # noqa: E402

P3 = ROOT / "ai-track" / "variants" / "p3"
BUILD = P3 / "build.py"
FIXTURE = ROOT / "ai-track" / "fixtures" / "variants-p3"
CONTRACTS = ROOT / "ai-track" / "contracts"
KEY_SCHEMA = json.loads((CONTRACTS / "variant-key.schema.json").read_text(encoding="utf-8"))
TASK_SCHEMA = json.loads((CONTRACTS / "task.schema.json").read_text(encoding="utf-8"))
ROW_SCHEMA = json.loads((CONTRACTS / "registry-row.schema.json").read_text(encoding="utf-8"))
FIXTURE_ENTROPY = 20261209
PANEL_SEED = 7
FIXTURE_FIRST_LINE = "ФИКСТУРА — не рабочий вариант: синтетическая панель вместо Rossmann, entropy публична."
# ENV-37d-fix2: build.py/make_key.py построены на старом генераторе `generate_pilots.py` (weekly_panel →
# generate(seed, params) → pilot_stores.csv, scenario_truth) и панели Rossmann; 2429754 (ENV-37d) удалил генератор и
# легенду, cell-006 читает sales.csv/stores.csv. Сборки вариантов (fresh) и доля принятых ждут редизайна — отдельная
# задача; отказы до панели, фикстура, коридор и «артефакты не в git» проверяются как прежде.
VARIANT_REDESIGN = ("ENV-37d-fix2: вариант П3 AI-трека построен на удалённых в 2429754 generate_pilots.py/pilot_stores.csv "
                    "и kagglehub-панели; нужен редизайн под data/generate_data.py — отдельная задача")
CORRIDOR_LITERALS = {0.035, 0.065, 0.015, 0.020, 0.005}

# Подпроцесс `python -I`: сеть закрыта (socket.socket подменён, kagglehub — падающая заглушка, как _P3_GUARD AI-04).
_RUNNER = textwrap.dedent('''
    import runpy, socket, sys
    sys.dont_write_bytecode = True
    tests, ai_track, build, hide, reject_all = sys.argv[1:6]
    sys.path.insert(0, tests)
    sys.path.insert(0, ai_track)
    if hide == "1":
        sys.modules["sklearn"] = None            # подмена импорта: scikit-learn недоступен
    if reject_all == "1":
        import variants.p3.make_key as K
        K.accept = lambda ns: (False, "M1: observed=0.0")
    from _ai_p3_panels import network_blocked
    code = 0
    with network_blocked():
        sys.argv = [build] + sys.argv[6:]
        try:
            runpy.run_path(build, run_name="__main__")
        except SystemExit as e:
            code = e.code
        try:
            socket.socket()
        except RuntimeError:
            print("SOCKET_BLOCKED")
    sys.exit(code)
''')


def _run(out, *args, hide_sklearn=True, reject_all=False, entropy=FIXTURE_ENTROPY, n=1, panel=True):
    argv = ["--out", str(out), "--n-accepted", str(n), "--entropy", str(entropy), "--allow-dirty", *args]
    if panel:
        argv += ["--synthetic-panel", str(PANEL_SEED)]
    cmd = [sys.executable, "-I", "-c", _RUNNER, str(TESTS), str(ROOT / "ai-track"), str(BUILD),
           "1" if hide_sklearn else "0", "1" if reject_all else "0", *argv]
    return subprocess.run(cmd, capture_output=True, text=True, cwd=str(Path(out).parent), timeout=1800)


def _tree(d):
    return {str(p.relative_to(d)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(Path(d).rglob("*")) if p.is_file()}


def _registry(d):
    with open(Path(d) / "registry.csv", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _keys(d):
    return sorted((Path(d) / "keys" / K.TASK_ID).glob("*.json"))


@pytest.fixture(scope="module")
def fresh(tmp_path_factory):
    """Свежая офлайн-сборка без scikit-learn (подмена импорта): 2 принятых варианта."""
    out = tmp_path_factory.mktemp("p3build") / "out"
    p = _run(out, n=2)
    assert p.returncode == 0, p.stderr[-1500:]
    assert "SOCKET_BLOCKED" in p.stdout, p.stdout
    return out


# --- AI27-INV-1 ---

@pytest.mark.skip(reason=VARIANT_REDESIGN)
def test_inv_1_offline_build_deterministic(fresh, tmp_path):
    """AI27-INV-1: офлайн-сборка при заблокированной сети; повтор с той же entropy — побайтно то же дерево."""
    again = tmp_path / "again"
    p = _run(again, n=2)
    assert p.returncode == 0, p.stderr[-1500:]
    assert _tree(fresh) == _tree(again)
    rows = _registry(fresh)
    assert sum(r["status"] == "accepted" for r in rows) == 2 and len(_keys(fresh)) == 2
    other = tmp_path / "other"
    assert _run(other, n=2, entropy=FIXTURE_ENTROPY + 1).returncode == 0
    assert _tree(other) != _tree(fresh)
    print(p.stdout.strip())


@pytest.mark.slow
@pytest.mark.skip(reason=VARIANT_REDESIGN)
def test_inv_1_deterministic_with_adv_matches_fixture(tmp_path):
    """AI27-INV-1 (slow): со scikit-learn две сборки равны побайтно и совпадают с фикстурой (кроме commit)."""
    t0 = time.time()
    a, b = tmp_path / "a", tmp_path / "b"
    for out in (a, b):
        p = _run(out, hide_sklearn=False)
        assert p.returncode == 0, p.stderr[-1500:]
        assert "SOCKET_BLOCKED" in p.stdout
    assert _tree(a) == _tree(b)
    print(f"две сборки по 1 принятому варианту со scikit-learn: {time.time() - t0:.0f} с")

    def strip_commit(d):
        out = {}
        for p in sorted(Path(d).rglob("*")):
            if p.is_file() and p.name not in ("README.md", "task.json"):
                text = p.read_text(encoding="utf-8")
                commit = _registry(d)[0]["generator_commit"]
                out[str(p.relative_to(d))] = text.replace(commit, "<commit>")
        return out
    assert strip_commit(a) == strip_commit(FIXTURE)


# --- AI27-INV-3 ---

def _columns(d):
    cols = set()
    for csv_path in (Path(d) / "data").rglob("*.csv"):
        cols |= set(pd.read_csv(csv_path, nrows=0).columns)
    return cols


@pytest.mark.parametrize("which", ["fixture", pytest.param("fresh", marks=pytest.mark.skip(reason=VARIANT_REDESIGN))])
def test_inv_3_key_fields_not_columns(which, request):
    """AI27-INV-3 (критерий 3): поля reference и known_errors — не столбцы pilot_stores.csv; нет key*/truth* в data/."""
    d = FIXTURE if which == "fixture" else request.getfixturevalue("fresh")
    cols = _columns(d)
    assert cols == {"store", "in_pool", "business_list", "traffic_uplift", "check_uplift", "stockout_if_treated"}
    for path in _keys(d):
        key = json.loads(path.read_text(encoding="utf-8"))
        assert not set(key["reference"]) & cols
        assert not {e["field"] for e in key["known_errors"]} & cols
        # dgp_truth = scenario_truth(params) (AI-26): имя параметра traffic_uplift совпадает со столбцом легенды
        # (столбец — эффект магазина, ключ — средний параметр); иных пересечений нет.
        assert set(key["dgp_truth"]) & cols == {"traffic_uplift"}
    bad = [p for p in (Path(d) / "data").rglob("*") if p.name.lower().startswith(("key", "truth"))]
    assert bad == []


def test_inv_3_keys_valid_and_check_key():
    """AI27-INV-3 (критерий 6): ключ фикстуры валиден по схеме; check_key с task.json фикстуры (true)."""
    fixture_task = json.loads((FIXTURE / "task.json").read_text(encoding="utf-8"))
    jsonschema.validate(fixture_task, TASK_SCHEMA)
    (fixture_key,) = _keys(FIXTURE)
    key = json.loads(fixture_key.read_text(encoding="utf-8"))
    jsonschema.validate(key, KEY_SCHEMA)
    assert key["self_checks"][K.ADV_FLAG] is True
    assert key["variant_id"] == fixture_task["variant_id"]
    assert check_key(fixture_task, key) == []
    manifest = json.loads((FIXTURE / "data" / key["variant_id"] / "manifest.json").read_text(encoding="utf-8"))
    assert fixture_task == K.task_fixture(key["variant_id"], manifest, adv=True)
    for r in _registry(FIXTURE):
        jsonschema.validate(r, ROW_SCHEMA)


@pytest.mark.skip(reason=VARIANT_REDESIGN)
def test_inv_3_fresh_keys_valid_and_check_key(fresh):
    """AI27-INV-3 (критерий 6): ключи свежей офлайн-сборки валидны по схеме; check_key без adv (false)."""
    for path in _keys(fresh):
        k = json.loads(path.read_text(encoding="utf-8"))
        jsonschema.validate(k, KEY_SCHEMA)
        assert k["self_checks"][K.ADV_FLAG] is False
        assert not any(f.startswith(("adv_", "psi_")) for f in k["reference"])
        m = json.loads((fresh / "data" / k["variant_id"] / "manifest.json").read_text(encoding="utf-8"))
        assert check_key(K.task_fixture(k["variant_id"], m, adv=False), k) == []
        assert all(v for name, v in k["self_checks"].items() if name != K.ADV_FLAG)
    for r in _registry(fresh):
        jsonschema.validate(r, ROW_SCHEMA)


# --- AI27-INV-5 ---

@pytest.mark.skip(reason=VARIANT_REDESIGN)
def test_inv_5_max_candidates_exhausted(tmp_path):
    """AI27-INV-5: лимит попыток — по умолчанию 20·N; исчерпание — код 2, реестр записан."""
    p = _run(tmp_path / "default", reject_all=True)
    assert p.returncode == 2, p.stderr[-800:]
    rows = _registry(tmp_path / "default")
    assert len(rows) == 20 and all(r["status"] == "rejected" and r["reason"].startswith("M1") for r in rows)
    p = _run(tmp_path / "limit", "--max-candidates", "3", reject_all=True)
    assert p.returncode == 2 and len(_registry(tmp_path / "limit")) == 3


@pytest.mark.slow
@pytest.mark.skip(reason=VARIANT_REDESIGN)
def test_inv_5_acceptance_rate(tmp_path):
    """AI27-INV-5 (slow): доля принятых на N = 100 кандидатах синтетики с 95 % CP-интервалом и отказы по условиям.

    Ячейки adv (≈ 1 мин на принятый вариант) не исполняются: условия M0–M3 от них не зависят; M4 проверяется
    на ключе без adv-полей. Время ячеек adv печатает test_inv_1_deterministic_with_adv_matches_fixture.
    """
    n = 100
    S.write(tmp_path / "panel", PANEL_SEED)
    with network_blocked():
        panel = K.open_panel(tmp_path / "panel")
        panel.adv = False
        meta = {"version": f"synthetic:{PANEL_SEED}", "train_sha256": "", "store_sha256": ""}
        t0 = time.time()
        rows, accepted = B.make_variants(panel, FIXTURE_ENTROPY, n, n, meta, True, "0" * 40)
        per = (time.time() - t0) / len(rows)
    assert len(rows) == n
    lo, hi = proportion_ci(len(accepted), n, 0.95, "clopper-pearson")
    print(f"принято {len(accepted)}/{n} = {len(accepted) / n:.2f}, 95 % CP [{lo:.3f}; {hi:.3f}]; "
          f"{per:.2f} с на кандидата (без adv)")
    for name, c in B.rejection_counts(rows).items():
        clo, chi = proportion_ci(c, n, 0.95, "clopper-pearson")
        print(f"  отклонено по {name}: {c}/{n}, 95 % CP [{clo:.3f}; {chi:.3f}]")
    print("Синтетическая панель: доля не оценивает долю на Rossmann (другая структура сезонности).")
    assert lo >= 0.02, "STOP: коридор отсекает почти всё — сузить границы в corridor.toml"


# --- AI27-INV-6 ---

@pytest.mark.slow
@pytest.mark.skip(reason=VARIANT_REDESIGN)
@pytest.mark.skipif(not os.environ.get("AI_P3_PANEL_DIR"), reason="AI_P3_PANEL_DIR не задан: реальная панель "
                    "Rossmann — ручной прогон преподавателя (DL-16, внешняя проверка)")
def test_inv_6_parity_real_panel(tmp_path):
    """AI27-INV-6: на реальной панели, seed = 2027, TRUE_PARAMS — печать проверки задания 9 как в ноутбуке."""
    import io
    panel = K.open_panel(os.environ["AI_P3_PANEL_DIR"])
    gen = panel.gen
    table = K.legend(panel, gen["SEED"], gen["TRUE_PARAMS"])
    default = K.lesson_dir() / "data" / "pilot_stores.csv"
    assert table.to_csv(index=False).encode("utf-8") == default.read_bytes(), "легенда по умолчанию не совпала"
    out = io.StringIO()
    K.run_candidate(panel, table, tmp_path, stdout=out)
    nb = json.loads(K.notebook_path().read_text(encoding="utf-8"))
    (cell,) = [c for c in nb["cells"] if c.get("id") == K.load_cells()["gate"]]
    expected = "".join(o["text"] for o in cell["outputs"] if o.get("output_type") == "stream").strip().splitlines()
    assert len(expected) == 2
    for line in expected:
        assert line in out.getvalue().splitlines(), (line, out.getvalue()[-800:])
    print("\n".join(expected))


# --- AI27-INV-7 ---

def test_inv_7_artifacts_not_in_git():
    """AI27-INV-7 (критерий 8): реестры и ключи — только в ai-track/fixtures/; в P3 нет файлов вариантов."""
    files = subprocess.run(["git", "-C", str(ROOT), "ls-files"], capture_output=True, text=True,
                           check=True).stdout.splitlines()
    fixtures = "ai-track/fixtures/"
    assert [f for f in files if f.endswith("registry.csv") and not f.startswith(fixtures)] == []
    assert [f for f in files if "/keys/" in f and f.endswith(".json") and not f.startswith(fixtures)] == []
    assert [f for f in files if f.startswith("ai-track/") and Path(f).name in ("train.csv", "store.csv")] == []


def test_inv_7_refusals(tmp_path):
    """AI27-INV-7 (критерий 8): --out и --panel-dir внутри репозитория, незаполненный panel.toml, чужой sha256."""
    p = _run(ROOT / "ai-track" / "_p3_out_must_not_exist")
    assert p.returncode == 2 and "--out внутри репозитория" in p.stderr
    assert not (ROOT / "ai-track" / "_p3_out_must_not_exist").exists()
    p = _run(tmp_path / "o1", "--panel-dir", str(ROOT / "ai-track"), panel=False)
    assert p.returncode == 2 and "--panel-dir внутри репозитория" in p.stderr
    panel = tmp_path / "panel"
    S.write(panel, PANEL_SEED)
    p = _run(tmp_path / "o2", "--panel-dir", str(panel), panel=False)
    assert p.returncode == 2 and "заполните panel.toml по первому запуску" in p.stderr, p.stderr
    assert not (tmp_path / "o2").exists()
    toml = tomllib.loads((P3 / "panel.toml").read_text(encoding="utf-8"))
    assert toml["version"] == 0 and toml["train_sha256"] == "" and toml["store_sha256"] == ""
    good = {"version": 3, "train_sha256": B.sha256_file(panel / "train.csv"),
            "store_sha256": B.sha256_file(panel / "store.csv")}
    assert B.panel_meta(panel, good) == good
    with pytest.raises(B.BuildRefused, match="не совпадает"):
        B.panel_meta(panel, {**good, "store_sha256": "0" * 64})


def test_inv_7_fixture_readme_and_entropy():
    """AI27-INV-7: первая строка README фикстуры; entropy фикстуры ≠ 2027; легенда ≈ 300 строк закоммичена."""
    text = (FIXTURE / "README.md").read_text(encoding="utf-8")
    assert text.splitlines()[0] == FIXTURE_FIRST_LINE
    assert f"--entropy {FIXTURE_ENTROPY}" in text and f"--synthetic-panel {PANEL_SEED}" in text
    assert FIXTURE_ENTROPY != 2027
    (csv_path,) = (FIXTURE / "data").rglob("pilot_stores.csv")
    rows = len(pd.read_csv(csv_path))
    assert 250 <= rows <= 300
    (row,) = _registry(FIXTURE)
    assert row["status"] == "accepted" and row["generator"].endswith(K.SYNTHETIC_SUFFIX)


def test_inv_7_corridor_config_and_params():
    """AI27-INV-7: corridor.toml с границами решения 3; в p3/*.py нет их литералов; параметры фикстуры в коридоре."""
    c = tomllib.loads((P3 / "corridor.toml").read_text(encoding="utf-8"))
    bounds = {k: (c[k]["lo"], c[k]["hi"]) for k in B.DRAWN}
    assert bounds == {"check_uplift_a": (0.035, 0.065), "check_uplift_other": (0.015, 0.035),
                      "traffic_uplift": (-0.020, -0.005)}
    assert all(lo < hi for lo, hi in bounds.values()) and c["store_noise"]["value"] == 0.010
    for path in sorted(P3.glob("*.py")):
        consts = {abs(n.value) for n in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
                  if isinstance(n, ast.Constant) and isinstance(n.value, float)}
        assert not consts & CORRIDOR_LITERALS, (path.name, consts & CORRIDOR_LITERALS)
    for path in _keys(FIXTURE):
        t = json.loads(path.read_text(encoding="utf-8"))["dgp_truth"]
        for name, (lo, hi) in bounds.items():
            assert lo <= t[name] <= hi, name
        assert t["check_uplift_other"] < t["check_uplift_a"] and t["store_noise"] == c["store_noise"]["value"]


def test_inv_7_draw_params_redraws():
    """AI27-INV-7: кандидат с check_uplift_other ≥ check_uplift_a перевыбирается; все параметры в коридоре."""
    c = tomllib.loads((P3 / "corridor.toml").read_text(encoding="utf-8"))
    rng = B.params_rng(FIXTURE_ENTROPY)
    for _ in range(2000):
        p = B.draw_params(rng, c)
        assert p["check_uplift_other"] < p["check_uplift_a"]
        for name in B.DRAWN:
            assert c[name]["lo"] <= p[name] <= c[name]["hi"]
    overlap = {**c, "check_uplift_other": {"lo": 0.07, "hi": 0.08}}
    with pytest.raises(B.BuildRefused):
        B.draw_params(B.params_rng(1), overlap)
