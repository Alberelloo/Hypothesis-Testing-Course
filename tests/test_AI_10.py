"""Тесты AI-10: шаблон репозитория сдачи и smoke без секретов (specs/AI-10.md, AI10-INV-1…5)."""
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest
import yaml

import later_edits as le  # noqa: E402  (ENV-63c: запись поздней правки pages.yml задачей курса)

ROOT = Path(__file__).resolve().parents[1]
AI = ROOT / "ai-track"
TPL = AI / "template"
FIX = AI / "fixtures"
BASE = "d74dd70"
COMPOSITION = {"README.md", "src/solution.py", "decisions.md", ".github/workflows/smoke.yml", ".gitignore",
               "requirements.txt", "tools/smoke.py", "tools/results.schema.json", "tools/smoke_config.toml"}
SECRET_RES = [r"(?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{8,}", r"sk-ant-", r"AIza", r"ghp_", r"github_pat_",
              r"(?<![A-Za-z0-9])xox[abprs]-"]
BANNED_NAMES = ("truth", "key", "answers")


def _files(root):
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and "__pycache__" not in p.parts)


def _secret_hits(text):
    return [r for r in SECRET_RES if re.search(r, text)]


def _git(*a, cwd=ROOT, check=True):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, check=check)


# ---------------------------------------------------------------- AI10-INV-1
def test_inv1_composition_and_names():
    assert set(_files(TPL)) == COMPOSITION
    assert not list(AI.rglob("*.ipynb"))
    for p in AI.rglob("*"):
        if p.is_file():
            assert not p.name.lower().startswith(BANNED_NAMES), p
    assert not (TPL / "task.json").exists() and not (TPL / "data").exists()


def test_inv1_no_secrets_and_selfcheck():
    for s in ("sk-abcdefgh1234", "xoxb-1", "ghp_x"):
        assert _secret_hits(s), s
    assert not _secret_hits("task-id")
    for rel in _files(TPL):
        assert _secret_hits((TPL / rel).read_text(encoding="utf-8")) == [], rel


def test_inv1_workflow():
    text = (TPL / ".github/workflows/smoke.yml").read_text(encoding="utf-8")
    assert set(re.findall(r"secrets\.(\w+)", text)) <= {"GITHUB_TOKEN"}
    data = yaml.safe_load(text)
    triggers = data.get("on", data.get(True))
    assert "pull_request_target" not in triggers
    assert data["permissions"] == {"contents": "read"}
    steps = [s for j in data["jobs"].values() for s in j["steps"]]
    assert {s["uses"] for s in steps if "uses" in s} <= {"actions/checkout@v4", "actions/setup-python@v5"}
    assert steps[-1] == {"run": "python tools/smoke.py"}


# ---------------------------------------------------------------- AI10-INV-3
def test_inv3_gitignore_by_git(tmp_path):
    _git("init", "-q", cwd=tmp_path)
    shutil.copy(TPL / ".gitignore", tmp_path / ".gitignore")

    def ignored(p):
        return _git("check-ignore", "-q", "--no-index", p, cwd=tmp_path, check=False).returncode == 0
    for p in ["recordings/a.txt", "x.wav", "x.WAV", "x.mp3", "x.m4a", "x.ogg", "x.webm"]:
        assert ignored(p), p
    for p in ["src/solution.py", "results.json", "decisions.md", "submission/agent_transcript.md"]:
        assert not ignored(p), p


# ---------------------------------------------------------------- сборки «репозитория студента»
def build_repo(tmp_path, sub=None, name="repo"):
    repo = tmp_path / name
    shutil.copytree(TPL, repo)
    shutil.copy(FIX / "variant" / "task.json", repo / "task.json")
    shutil.copytree(FIX / "variant" / "data", repo / "data")
    if sub:
        shutil.copy(FIX / "submissions" / sub / "results.json", repo / "results.json")
        shutil.copytree(FIX / "submissions" / sub / "src", repo / "src", dirs_exist_ok=True)
    return repo


def smoke(repo):
    p = subprocess.run([sys.executable, str(repo / "tools" / "smoke.py")], cwd=repo, capture_output=True, text=True,
                       timeout=300)
    return p.returncode, p.stdout + p.stderr


@pytest.fixture(scope="module")
def correct_run(tmp_path_factory):
    return smoke(build_repo(tmp_path_factory.mktemp("c"), "correct"))


def test_inv4_correct(correct_run):
    code, out = correct_run
    print(out)
    assert code == 0
    lines = out.strip().splitlines()
    assert all(re.fullmatch(r"smoke: \w+: ok(: .*)?", l) for l in lines), out
    assert [l.split(":")[1].strip() for l in lines][:4] == ["contract", "data", "results", "execute"]
    assert sum("consistency" in l for l in lines) == 3
    assert "значение не сверяется" in out


def test_inv4_wrong_number_exit0(tmp_path):
    code, out = smoke(build_repo(tmp_path, "wrong-number"))
    assert code == 0, out


def test_inv4_bad_format(tmp_path):
    code, out = smoke(build_repo(tmp_path, "bad-format"))
    assert code == 1
    assert "smoke: results: fail: $.values.diff_mean.value: type" in out


def test_inv4_empty_template(tmp_path):
    code, out = smoke(build_repo(tmp_path))
    assert code == 1 and not (tmp_path / "repo" / "results.json").exists()
    assert "smoke: execute: fail: error NotImplementedError" in out


def test_inv4_modified_csv(tmp_path):
    repo = build_repo(tmp_path, "correct")
    csv = repo / "data" / "groups.csv"
    b = bytearray(csv.read_bytes())
    b[-2] = ord("0") if b[-2] != ord("0") else ord("1")
    csv.write_bytes(bytes(b))
    code, out = smoke(repo)
    assert "smoke: data: warn: modified data/groups.csv" in out


def test_inv4_contract_v2(tmp_path):
    repo = build_repo(tmp_path, "correct")
    t = json.loads((repo / "task.json").read_text(encoding="utf-8"))
    t["contract_version"] = 2
    (repo / "task.json").write_text(json.dumps(t), encoding="utf-8")
    code, out = smoke(repo)
    assert code == 1 and "smoke: contract: fail: unsupported" in out


# ---------------------------------------------------------------- AI10-INV-2
def test_inv2_wrong_number_log_has_no_reference(tmp_path):
    code, out = smoke(build_repo(tmp_path, "wrong-number"))
    key = json.loads((FIX / "key" / "variant-key.json").read_text(encoding="utf-8"))
    nums = [m["value"] for f in key["reference"].values() for m in f.values()]
    nums += [v for v in key["dgp_truth"].values() if isinstance(v, (int, float))]
    for v in nums:
        for s in (repr(v), format(v, ".6g")):
            assert s not in out, s
    print(f"AI10-INV-2: проверено строк: {2 * len(nums)}")
    src = (TPL / "tools" / "smoke.py").read_text(encoding="utf-8")
    for bad in ("variant-key", "reference", "import grader"):
        assert bad not in src


# ---------------------------------------------------------------- AI10-INV-5
def test_inv5_single_source():
    ns = {}
    src = (AI / "grader" / "__init__.py").read_text(encoding="utf-8")
    m = re.search(r"SUPPORTED_CONTRACT_VERSIONS\s*=\s*frozenset\((\{.*?\})\)", src)
    sup = sorted(eval(m.group(1), {}, ns))
    assert (TPL / "tools/results.schema.json").read_bytes() == (AI / "contracts/results.schema.json").read_bytes()
    cfg = tomllib.loads((TPL / "tools/smoke_config.toml").read_text(encoding="utf-8"))
    pp = tomllib.loads((AI / "config/pre_pilot.toml").read_text(encoding="utf-8"))
    assert cfg["rel_tol"] == pp["ppa_09"]["value"]
    assert cfg["timeout_s"] == pp["ppa_11"]["value"]
    assert cfg["contract_versions"] == sup

    def pins(p):
        return {l.strip() for l in p.read_text(encoding="utf-8").splitlines() if "==" in l and not l.startswith("#")}
    assert pins(TPL / "requirements.txt") == pins(AI / "requirements.txt")
    first = (TPL / "requirements.txt").read_text(encoding="utf-8").splitlines()[0]
    assert first == "# Окружение smoke: Python 3.12; версии = ai-track/requirements.txt"


# AI10-INV-5 / критерий 8: множество файлов `.github/workflows/` корня = базе d74dd70; pages.yml побайтно = базе, кроме
# поимённых поздних правок задач курса — ENV-53 (5946f9b: CI и Pages собирают сайт из репозитория читки). Запись
# «файл -> задача» (tests/later_edits.py): файл строго равен версии коммита задачи, а задачи вне записи (в том числе
# любые AI-*) его после базы не трогали. Защита записи — test_inv5_course_record_detector_is_red.
WORKFLOWS = ".github/workflows/"
WORKFLOW_EDITS = {".github/workflows/pages.yml": "ENV-53"}
LATER_FROM = os.environ.get("AI10_LATER_FROM", "HEAD")


def test_inv5_course_untouched():
    def tree(rev):
        out = _git("ls-tree", "-r", rev, "--", WORKFLOWS).stdout
        return {l.split("\t")[1]: l.split()[2] for l in out.splitlines()}
    head = {k: v for k, v in tree("HEAD").items()}
    assert set(head) == set(tree(BASE))
    errs = le.untouched_errors(BASE, sorted(head), WORKFLOW_EDITS, LATER_FROM)
    assert not errs, "\n".join(errs)
    wt = sorted(p.as_posix() for p in (ROOT / WORKFLOWS).glob("*"))
    assert len(wt) == len(head)


def test_inv5_course_record_detector_is_red():
    """ENV-63c (защита записи WORKFLOW_EDITS): правка pages.yml сверх версии коммита ENV-53 — красная и называет файл;
    без записи (родитель коммита ENV-53) — «санкционированной записи нет», с пустой записью — «изменён относительно
    базы»."""
    rel = next(iter(WORKFLOW_EDITS))
    sha, subj = le.named_commits(rel, BASE, WORKFLOW_EDITS[rel], LATER_FROM)[0]
    assert subj.startswith("ENV-53:"), subj
    e1 = le.untouched_errors(BASE, [rel], WORKFLOW_EDITS, LATER_FROM, {rel: le.rev_text(sha, rel) + "\n# правка\n"})
    assert e1 == [f"{rel}: ≠ версии коммита {sha[:7]} (ENV-53)"], e1
    parent = le.git("rev-parse", f"{sha}^").decode().strip()
    assert le.untouched_errors(BASE, [rel], WORKFLOW_EDITS, parent) == [
        f"{rel}: изменён относительно базы {BASE}, санкционированной записи нет"]
    assert le.untouched_errors(BASE, [rel], {}, LATER_FROM) == [f"{rel}: изменён относительно базы {BASE}"]
