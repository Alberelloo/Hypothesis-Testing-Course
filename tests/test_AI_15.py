"""AI-15: офлайн-репетиция полного цикла (specs/AI-15.md, AI15-INV-1…5).

Сквозной прогон `ai-track/rehearsal/run.py` на трёх кейсах × двух решениях (correct, неверное) без сети: транспорт
`manual`, локальные bare-репозитории, фикстуры (DL-23), П3 — только синтетическая панель. Прогоны делаются один раз
на модуль (scope = module) в процессе pytest с подсчётом вызовов `socket.socket.connect`; всё пишется в tmp_path.
Времена шагов — машинное время, не оценка PPA-13.
"""
import hashlib
import json
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parent
ROOT = TESTS.parent
AI = ROOT / "ai-track"
sys.path.insert(0, str(AI))
from rehearsal import run as RUN  # noqa: E402

PYTHON = sys.executable
CASES = {"p5-group": ("naive-cluster", "p5g"), "p3-group": ("naive-yoy", "p3g"), "p4-group": ("naive-ni", "p4g")}
COMBOS = [(c, s) for c, (naive, _) in CASES.items() for s in ("correct", naive)]
IDS = [f"{c}-{s}" for c, s in COMBOS]
FORBIDDEN_JSON_KEYS = {"seed", "reference", "dgp_truth", "known_errors"}


def sha256_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def jload(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def git(*args, cwd=None):
    p = subprocess.run(["git", *map(str, args)], cwd=cwd, capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    return p.stdout.strip()


class Counter:
    n = 0


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    """(case, solution) → {workdir, summary, log}; во время всех прогонов `connect` считается и запрещён."""
    out = {}
    orig = socket.socket.connect

    def blocked(self, *a, **k):
        Counter.n += 1
        raise RuntimeError("сетевой вызов запрещён тестом AI-15")

    socket.socket.connect = blocked
    try:
        for case, sol in COMBOS:
            wd = tmp_path_factory.mktemp(f"rehearsal-{case}-{sol}") / "run"
            log = []
            summary = RUN.rehearse(case, wd, sol, date="2026-12-08", log=log.append)
            out[(case, sol)] = {"workdir": wd, "summary": summary, "log": log}
    finally:
        socket.socket.connect = orig
    return out


def key_files(wd):
    return sorted((wd / "private" / "keys").glob("*.json"))


# ---------------------------------------------------------------- AI15-INV-1
@pytest.mark.slow
@pytest.mark.parametrize("combo", COMBOS, ids=IDS)
def test_inv1_end_to_end(runs, combo):
    """6 прогонов case × solution: correct — all_ok; неверное — все шаги ok, ожидаемый fail в шаге 5 сверен с known_errors
    ключа фикстуры (поле и misconception_id не литералами), а не только с самим оркестратором."""
    case, sol = combo
    r = runs[combo]
    wd, summary = r["workdir"], r["summary"]
    assert summary == jload(wd / "rehearsal-summary.json")
    assert [s["step"] for s in summary["steps"]] == list(RUN.STEPS)
    assert all(s["ok"] for s in summary["steps"]), [x for x in r["log"] if not x["ok"]]
    assert summary["all_ok"] is True
    assert set(r["log"][0]) == {"step", "ok", "seconds", "detail"}
    assert "PPA-13" in summary["note"] and "не оценка" in summary["note"]
    reports = sorted((wd / "private" / "grades").glob("*/report.full.json"))
    assert len(reports) == 2
    keys = {k.stem: jload(k) for k in key_files(wd)}
    for rep_path in reports:
        rep = jload(rep_path)
        key = keys[rep["variant_id"]]
        bad = {f["field"]: f for f in rep["fields"] if f["correctness"] != "ok" or f["consistency"] != "ok"}
        if sol == "correct":
            assert bad == {} and rep["summary"]["status"] == "all_passed"
        else:
            (known,) = key["known_errors"]
            assert list(bad) == [known["field"]]
            assert bad[known["field"]]["correctness"] == "fail"
            assert bad[known["field"]]["misconception_id"] == known["misconception_id"]
            assert rep["summary"]["status"] == "some_failed"
    step5 = next(x for x in r["log"] if x["step"] == "5_grader")
    if sol == "correct":
        assert step5["detail"]["expected_fail"] is None
    else:
        (known,) = next(iter(keys.values()))["known_errors"]
        assert step5["detail"]["expected_fail"] == {"field": known["field"], "misconception_id": known["misconception_id"]}
    print(case, sol, {x["step"]: x["seconds"] for x in r["log"]})


# ---------------------------------------------------------------- AI15-INV-2
@pytest.mark.parametrize("combo", [c for c in COMBOS if c[1] == "correct"], ids=lambda c: c[0])
def test_inv2_distribution_has_no_key(runs, combo, tmp_path):
    """Состояние клона на коммите раздачи (`bases/<repo_id>.git`): нет key*/truth*/answers*, нет запрещённых ключей JSON,
    числа эталона не встречаются в текстах."""
    wd = runs[combo]["workdir"]
    keys = {k.stem: jload(k) for k in key_files(wd)}
    ref_numbers = set()

    def walk(o):
        if isinstance(o, float):
            ref_numbers.add(repr(o))
        elif isinstance(o, dict):
            [walk(v) for v in o.values()]
        elif isinstance(o, list):
            [walk(v) for v in o]

    for k in keys.values():
        walk(k["reference"])
    ref_numbers = {n for n in ref_numbers if len(n) >= 8}
    assert ref_numbers
    bases = sorted((wd / "remotes" / "bases").glob("*.git"))
    assert len(bases) == 2
    for base in bases:
        dst = tmp_path / base.stem
        dst.mkdir()
        tar = tmp_path / f"{base.stem}.tar"
        git("archive", "--format=tar", "-o", tar, "main", cwd=base)
        subprocess.run(["tar", "-xf", tar, "-C", dst], check=True)
        files = [p for p in dst.rglob("*") if p.is_file()]
        assert any(p.name == "task.json" for p in files)
        for p in files:
            assert not p.name.lower().startswith(("key", "truth", "answers")), p
            try:
                text = p.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            assert not [n for n in ref_numbers if n in text], p
            if p.suffix == ".json" and p.name != "results.schema.json":
                found = set()

                def keys_of(o):
                    if isinstance(o, dict):
                        found.update(o)
                        [keys_of(v) for v in o.values()]
                    elif isinstance(o, list):
                        [keys_of(v) for v in o]

                keys_of(json.loads(text))
                assert not found & FORBIDDEN_JSON_KEYS, (p, found & FORBIDDEN_JSON_KEYS)


def test_inv2_detector(tmp_path):
    """Детектор оркестратора ловит имя файла, запрещённый ключ JSON и число эталона."""
    key = {"reference": {"f": {"m": {"value": 0.123456789}}}}
    d = tmp_path / "clone"
    d.mkdir()
    assert RUN.leaks_in_clone(d, key) == []
    (d / "key.json").write_text("{}", encoding="utf-8")
    (d / "task.json").write_text(json.dumps({"mc": {"seed": 1}}), encoding="utf-8")
    (d / "notes.txt").write_text("значение 0.123456789", encoding="utf-8")
    found = " | ".join(RUN.leaks_in_clone(d, key))
    assert "файл key.json" in found and "ключ $.mc.seed" in found and "число эталона 0.123456789" in found


def test_inv2_only_results_schema_excluded(tmp_path):
    """Исключение — только `results.schema.json`; другая схема с полем seed/reference ловится."""
    key = {"reference": {}}
    (tmp_path / "results.schema.json").write_text(json.dumps({"properties": {"seed": {}}}), encoding="utf-8")
    assert RUN.leaks_in_clone(tmp_path, key) == []
    (tmp_path / "other.schema.json").write_text(json.dumps({"properties": {"reference": {}}}), encoding="utf-8")
    found = RUN.leaks_in_clone(tmp_path, key)
    assert len(found) == 1 and "other.schema.json" in found[0] and "reference" in found[0]


# ---------------------------------------------------------------- AI15-INV-3
def test_inv3_no_network(runs):
    """Ни одного `connect` в процессе оркестратора; клоны смотрят на локальные пути; подпроцессы — без прокси и токена."""
    assert Counter.n == 0
    for (case, sol), r in runs.items():
        wd = r["workdir"]
        clones = sorted((wd / "work").iterdir())
        assert len(clones) == 2
        for c in clones:
            remotes = git("remote", "-v", cwd=c)
            assert remotes
            for line in remotes.splitlines():
                url = line.split()[1]
                assert "://" not in url and "@" not in url and Path(url).is_absolute(), (case, line)
        for b in (wd / "remotes").glob("*.git"):
            assert git("remote", cwd=b) == "", b


def test_inv3_offline_env(monkeypatch):
    monkeypatch.setenv("HTTPS_PROXY", "http://proxy.invalid:3128")
    monkeypatch.setenv("HYP_GITHUB_TOKEN", "x")
    monkeypatch.setenv("GIT_ALLOW_PROTOCOL", "https")
    with RUN.offline_env():
        import os
        assert "HTTPS_PROXY" not in os.environ and "HYP_GITHUB_TOKEN" not in os.environ
        assert os.environ["GIT_ALLOW_PROTOCOL"] == "file"
    import os
    assert os.environ["HTTPS_PROXY"] == "http://proxy.invalid:3128" and os.environ["GIT_ALLOW_PROTOCOL"] == "https"


# ---------------------------------------------------------------- AI15-INV-4
@pytest.mark.parametrize("combo", COMBOS, ids=IDS)
def test_inv4_snapshot(runs, combo):
    """sha снимка = `git rev-parse main` группы и архива; archive_sha256 = sha256 файла архива, а bundle,
    пересобранный тестом из клона группы, совпадает с ним побайтно."""
    case, sol = combo
    wd = runs[combo]["workdir"]
    (csv_path,) = (wd / "snapshot" / "snapshots").glob("*/*.csv")
    task_id = csv_path.parent.name
    lines = csv_path.read_text(encoding="utf-8").strip().splitlines()
    assert lines[0] == "repo_id,sha,transport,archive_sha256,status" and len(lines) == 3
    for line in lines[1:]:
        rid, sha, transport, digest, status = line.split(",")
        assert (transport, status) == ("manual", "ok")
        clone = wd / "work" / rid
        assert sha == git("rev-parse", "main", cwd=clone)
        archive = wd / "snapshot" / "archives" / task_id / csv_path.stem / f"{rid}.bundle"
        assert digest == sha256_file(archive)
        rebuilt = clone.parent / f"{rid}.rebuilt.bundle"
        git("bundle", "create", rebuilt, "main", cwd=clone)
        assert sha256_file(rebuilt) == digest
        restored = clone.parent / f"{rid}.restored.git"
        git("clone", "-q", "--bare", archive, restored)
        assert git("rev-parse", "main", cwd=restored) == sha
        assert git("tag", "-l", cwd=clone) == ""          # DL-29: тегов нет


# ---------------------------------------------------------------- AI15-INV-5
def test_inv5_p4_final_and_retention(runs):
    sys.path.insert(0, str(AI))
    from grader import contracts
    from p4 import config as p4config
    wd = runs[("p5-group", "correct")]["workdir"]
    role = p4config.load_config(AI / "p4" / "config.example.json")["finalizer_role"]
    (final_path,) = (wd / "private" / "local").glob("*/final.json")
    assert final_path.resolve().is_relative_to((wd / "private" / "local").resolve())
    final = jload(final_path)
    assert list(contracts.validator("p4-final").iter_errors(final)) == []
    assert final["path"] == "manual" and final["finalized_by"] == role and final["summary_ref"] is None
    assert final["finalized_at"] == "2026-12-08"
    registry = wd / "private" / "local" / "retention.csv"
    p = subprocess.run([PYTHON, str(AI / "p4" / "retention.py"), "plan", "--registry", registry, "--local-root",
                        wd / "private" / "local", "--as-of", final["finalized_at"]], capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    rows = [ln.split("\t") for ln in p.stdout.strip().splitlines()[1:]]
    assert rows and not [r for r in rows if r[3] == "due"] and {r[3] for r in rows} == {"future"}
    step6 = next(x for x in runs[("p5-group", "correct")]["log"] if x["step"] == "6_p4")
    assert step6["detail"]["path"] == "manual" and step6["detail"]["finalized_by"] == role
    for case in ("p3-group", "p4-group"):
        s6 = next(x for x in runs[(case, "correct")]["log"] if x["step"] == "6_p4")
        assert "skipped" in s6["detail"]


# ---------------------------------------------------------------- отказы и границы
def test_refuses_workdir_inside_repo(capsys):
    inside = AI / "rehearsal-out-should-not-exist"
    assert RUN.main(["--case", "p5-group", "--workdir", str(inside)]) == 2
    assert not inside.exists()
    assert "внутри репозитория" in capsys.readouterr().err


def test_refuses_nonempty_workdir_and_bad_input(tmp_path, capsys):
    (tmp_path / "x").write_text("1", encoding="utf-8")
    assert RUN.main(["--case", "p5-group", "--workdir", str(tmp_path)]) == 2
    empty = tmp_path / "empty"
    assert RUN.main(["--case", "p5-group", "--workdir", str(empty), "--solution", "no-such"]) == 2
    assert RUN.main(["--case", "p5-group", "--workdir", str(empty), "--date", "08.12.2026"]) == 2
    assert not empty.exists()
    with pytest.raises(SystemExit) as e:
        RUN.main(["--case", "p9-group", "--workdir", str(empty)])
    assert e.value.code == 2


def test_wrong_solution_for_correct_expectation_fails(tmp_path):
    """Детектор: неверная фикстура, запущенная как `correct`-ожидание, не проходит шаг 5 (оркестратор не подгоняет)."""
    r = RUN.Rehearsal("p5-group", tmp_path / "w", "naive")
    r.solution = "correct"
    key = jload(next((RUN.FIX / "engine-p5" / "keys" / "p5-group-clusters").glob("*.json")))
    full = {"fields": [{"field": "cluster_p", "consistency": "ok", "correctness": "fail", "misconception_id": "MC-trust-4a"}],
            "summary": {"status": "some_failed"}}
    r.keys = {"v": key}
    with pytest.raises(RUN.StepFailed):
        r._check_outcome("r-x", "v", full)
    r.solution = "naive-cluster"
    full["fields"][0]["misconception_id"] = "MC-other-1a"
    with pytest.raises(RUN.StepFailed):
        r._check_outcome("r-x", "v", full)


def test_boundaries_no_keys_in_names_and_package():
    """Файлы рядом с `run.py` не называются key*/truth*/answers* (test_AI_10 INV-1); пакет с `__init__.py`."""
    d = AI / "rehearsal"
    assert (d / "__init__.py").is_file() and (d / "README.md").is_file()
    assert not [p for p in d.rglob("*") if p.is_file() and p.name.lower().startswith(("key", "truth", "answers"))]
