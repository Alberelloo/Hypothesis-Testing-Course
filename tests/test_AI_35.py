"""AI-35: согласия и регламент хранения P4 (specs/AI-35.md, AI35-INV-1…5)."""
import copy
import csv
import datetime as dt
import importlib.util
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
AI = REPO / "ai-track"
P4 = AI / "p4"
FIX = AI / "fixtures" / "p4-retention"
TERM_RE = re.compile(r"\d+\s*(дн|день|дня|дней|сут)")

_spec = importlib.util.spec_from_file_location("retention_under_test", P4 / "retention.py")
R = importlib.util.module_from_spec(_spec)
sys.modules["retention_under_test"] = R
_spec.loader.exec_module(R)

CFG = R.load_config()
D = dt.date(2026, 1, 1)


def days(key):
    return dt.timedelta(days=CFG[key]["value"])


def row(**kw):
    base = dict(repo_id="r-x", defense_date=D, finalized_at=D + dt.timedelta(days=2), appeal_opened_at=None,
                appeal_closed_at=None, consent_recording="yes", consent_research="no", consent_form_version="F1-v1",
                withdrawn_recording_at=None, withdrawn_research_at=None)
    base.update(kw)
    return base


def test_inv1_consent_content():
    text = (P4 / "consent.md").read_text(encoding="utf-8")
    parts = re.split(r"(?m)^(?=## Форма \d+, версия \d+)", text)
    forms = [p for p in parts if re.match(r"## Форма \d+, версия \d+", p)]
    assert len(forms) >= 2
    for f in forms:
        assert "не снижает оценку" in f and "PPA-0" in f
    assert "не является условием" in forms[1]
    both = text + (P4 / "retention.md").read_text(encoding="utf-8")
    assert TERM_RE.findall(both) == []
    for ppa in ("PPA-05", "PPA-06", "PPA-07"):
        assert ppa in text
    assert "EXT-09" in (P4 / "retention.md").read_text(encoding="utf-8")


fin = D + dt.timedelta(days=2)
CASES = [
    ("без апелляции", row(), [("delete_audio", fin + max(days("ppa_05"), days("ppa_08")), "future"),
                              ("delete_transcript", D + days("ppa_06"), "future")], D),
    ("апелляция открыта", row(appeal_opened_at=D + dt.timedelta(days=5)),
     [("delete_audio", None, "hold"), ("delete_transcript", None, "hold")], D),
    ("апелляция закрыта позже срока",
     row(appeal_opened_at=D + dt.timedelta(days=5), appeal_closed_at=fin + days("ppa_05") + days("ppa_08") + dt.timedelta(days=3)),
     [("delete_audio", fin + days("ppa_05") + days("ppa_08") + dt.timedelta(days=3), "future"),
      ("delete_transcript", D + days("ppa_06"), "future")], D),
    ("форма 2 yes", row(consent_research="yes"),
     [("delete_audio", fin + max(days("ppa_05"), days("ppa_08")), "future"),
      ("anonymize_transcript", D + days("ppa_06"), "future")], D),
    ("форма 2 yes, срок прошёл", row(consent_research="yes"),
     [("delete_audio", fin + max(days("ppa_05"), days("ppa_08")), "due"),
      ("anonymize_transcript", D + days("ppa_06"), "due")], D + days("ppa_06")),
    ("отзыв записи (апелляция не продлевает)",
     row(withdrawn_recording_at=D + dt.timedelta(days=10), appeal_opened_at=D + dt.timedelta(days=5)),
     [("delete_audio", D + dt.timedelta(days=10), "due"), ("delete_transcript", D + dt.timedelta(days=10), "due")],
     D + dt.timedelta(days=10)),
    ("отзыв формы 2 до обезличивания",
     row(consent_research="yes", withdrawn_research_at=D + dt.timedelta(days=3)),
     [("delete_audio", fin + max(days("ppa_05"), days("ppa_08")), "future"),
      ("delete_transcript", D + days("ppa_06"), "future")], D),
    ("нет finalized_at", row(finalized_at=None),
     [("delete_audio", None, "hold"), ("delete_transcript", D + days("ppa_06"), "future")], D),
    ("отказ от записи", row(consent_recording="no"), [], D),
]


@pytest.mark.parametrize("name,r,expected,as_of", CASES, ids=[c[0] for c in CASES])
def test_inv2_due_actions(name, r, expected, as_of):
    got = [(a.kind, a.due, a.state) for a in R.due_actions([r], CFG, as_of)]
    assert got == expected


def test_inv2_ppa05_below_ppa08_covers_appeal_window():
    cfg = copy.deepcopy(CFG)
    cfg["ppa_05"]["value"] = 1
    cfg["ppa_08"]["value"] = 9
    (a,) = [x for x in R.due_actions([row()], cfg, D) if x.kind == "delete_audio"]
    assert a.due == fin + dt.timedelta(days=9)


def test_inv2_research_deletion_date():
    (a,) = R.research_actions({"rs-1": D}, CFG, D + days("ppa_07"))
    assert (a.kind, a.due, a.state) == ("delete_research", D + days("ppa_07"), "due")


def test_inv3_config_shift(tmp_path):
    toml = (AI / "config" / "pre_pilot.toml").read_text(encoding="utf-8")
    base = CFG["ppa_06"]["value"]
    shifted = re.sub(r"(\[ppa_06\]\s*value = )\d+", lambda m: f"{m.group(1)}{base + 1}", toml)
    assert shifted != toml
    p = tmp_path / "pp.toml"
    p.write_text(shifted, encoding="utf-8")
    cfg2 = R.load_config(p)
    d1 = [a for a in R.due_actions([row()], CFG, D) if a.kind == "delete_transcript"][0].due
    d2 = [a for a in R.due_actions([row()], cfg2, D) if a.kind == "delete_transcript"][0].due
    assert d2 - d1 == dt.timedelta(days=1)


def test_inv3_no_hardcoded_calibration():
    import ast
    calib = {0.7, 1e-6, 10000, 120, 160, 1.3, 180, 365, 20261208}
    tree = ast.parse((P4 / "retention.py").read_text(encoding="utf-8"))
    bad = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant)
           and isinstance(n.value, (int, float)) and not isinstance(n.value, bool) and n.value in calib]
    assert bad == []


# ---- apply ----
AS_OF = "2026-12-31"
EXPECT_DUE = {("r-test01", "delete_audio"), ("r-test01", "delete_transcript"), ("r-test03", "delete_audio"),
              ("r-test03", "anonymize_transcript"), ("r-test05", "delete_audio"), ("r-test05", "delete_transcript"),
              ("rs-test01", "delete_research")}


def run(*args):
    return subprocess.run([sys.executable, str(P4 / "retention.py"), *args], capture_output=True, text=True)


@pytest.fixture
def stage(tmp_path):
    shutil.copytree(FIX / "local", tmp_path / "local")
    return tmp_path / "local"


def test_inv4_plan_table_and_no_deletion(stage):
    before = sorted(str(p) for p in stage.rglob("*"))
    r = run("plan", "--registry", str(FIX / "registry.csv"), "--local-root", str(stage), "--as-of", AS_OF)
    assert r.returncode == 0, r.stderr
    got = {tuple(l.split("\t")[:2]) for l in r.stdout.splitlines()[1:] if l.endswith("\tdue")}
    assert got == EXPECT_DUE
    assert "hold" in r.stdout and "future" in r.stdout
    assert before == sorted(str(p) for p in stage.rglob("*"))


def test_inv4_apply(stage):
    reg = str(FIX / "registry.csv")
    # отказ без --confirm
    n0 = len(list(stage.rglob("*")))
    r = run("apply", "--registry", reg, "--local-root", str(stage), "--as-of", AS_OF)
    assert r.returncode == 2 and len(list(stage.rglob("*"))) == n0
    r = run("apply", "--registry", reg, "--local-root", str(stage), "--as-of", AS_OF, "--confirm")
    assert r.returncode == 0, r.stderr
    # удалено ровно due
    assert not (stage / "r-test01" / "audio").exists() and not any((stage / "r-test01").rglob("*.json"))
    assert not any((stage / "r-test03").rglob("*.json")) and not (stage / "r-test03" / "audio").exists()
    assert not any((stage / "r-test05").rglob("*.*")) and not (stage / "research" / "rs-test01").exists()
    # hold и future не тронуты
    assert (stage / "r-test02" / "audio" / "a.bin").exists() and (stage / "r-test02" / "transcript" / "t.json").exists()
    assert (stage / "r-test04" / "audio" / "a.bin").exists() and (stage / "r-test04" / "transcript" / "t.json").exists()
    # обезличенная копия
    made = [d for d in (stage / "research").iterdir() if d.is_dir()]
    assert len(made) == 1
    import json
    doc = json.loads((made[0] / "transcript.json").read_text(encoding="utf-8"))
    assert doc["submission_id"] == made[0].name and "sha" not in doc
    assert json.loads((made[0] / "meta.json").read_text(encoding="utf-8"))["defense_date"] == "2026-01-10"
    with open(FIX / "registry.csv", encoding="utf-8") as f:
        ids = [l.split(",")[0] for l in f if l.startswith("r-")]
    for p in (stage / "research").rglob("*"):
        if p.is_file():
            t = p.read_text(encoding="utf-8")
            assert not any(i in t for i in ids)
    # журнал
    with open(stage / "deletion-log.csv", encoding="utf-8", newline="") as f:
        log = list(csv.DictReader(f))
    done = [x for x in log if x["status"] == "done"]
    assert {(x["id"], x["kind"]) for x in done} == EXPECT_DUE
    assert len(log) == 2 * len(EXPECT_DUE) == 2 * len(done) and all(x["n_files"] in ("1", "2") for x in log)
    # повторный запуск — ничего нового (идемпотентно)
    r = run("apply", "--registry", reg, "--local-root", str(stage), "--as-of", AS_OF, "--confirm")
    assert r.returncode == 0 and r.stdout.strip() == ""


def test_inv4_refuse_inside_repo():
    r = run("apply", "--registry", str(FIX / "registry.csv"), "--local-root", str(FIX / "local"), "--as-of", AS_OF,
            "--confirm")
    assert r.returncode == 2
    assert (FIX / "local" / "r-test01" / "audio" / "a.bin").exists()


def test_inv4_refuse_git_tracked(stage):
    subprocess.run(["git", "init", "-q"], cwd=stage, check=True)
    subprocess.run(["git", "add", "r-test01/audio/a.bin"], cwd=stage, check=True)
    r = run("apply", "--registry", str(FIX / "registry.csv"), "--local-root", str(stage), "--as-of", AS_OF, "--confirm")
    assert r.returncode == 2
    assert (stage / "r-test01" / "audio" / "a.bin").exists() and (stage / "r-test05" / "audio" / "a.bin").exists()


def test_inv4_no_delete_outside_root(tmp_path, stage):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "keep.txt").write_text("x", encoding="utf-8")
    shutil.rmtree(stage / "r-test01" / "audio")
    (stage / "r-test01" / "audio").symlink_to(outside, target_is_directory=True)
    r = run("apply", "--registry", str(FIX / "registry.csv"), "--local-root", str(stage), "--as-of", AS_OF, "--confirm")
    assert r.returncode == 2
    assert (outside / "keep.txt").exists()
    # repo_id с выходом из каталога — отказ реестра
    bad = tmp_path / "bad.csv"
    lines = (FIX / "registry.csv").read_text(encoding="utf-8").splitlines()
    bad.write_text("\n".join(lines[:2] + ["../outside,,,,,yes,no,F1-v1,,"]) + "\n", encoding="utf-8")
    r = run("apply", "--registry", str(bad), "--local-root", str(stage), "--as-of", AS_OF, "--confirm")
    assert r.returncode == 2 and (outside / "keep.txt").exists()


def test_inv4_registry_errors(tmp_path, stage):
    lines = (FIX / "registry.csv").read_text(encoding="utf-8").splitlines()
    cases = {"col": [lines[1] + ",extra"] + lines[2:],
             "date": [lines[1], lines[2].replace("2026-01-10", "10.01.2026", 1)]}
    for name, body in cases.items():
        p = tmp_path / f"{name}.csv"
        p.write_text("\n".join(body) + "\n", encoding="utf-8")
        r = run("plan", "--registry", str(p), "--local-root", str(stage), "--as-of", AS_OF)
        assert r.returncode == 2, name


def test_inv5_no_media_and_synthetic_marker():
    bad = [p for p in AI.rglob("*") if p.suffix.lower() in {".wav", ".mp3", ".m4a", ".ogg", ".webm", ".flac"}]
    assert bad == []
    files = [p for p in FIX.rglob("*") if p.is_file()]
    assert len(files) >= 10
    for p in files:
        text = p.read_text(encoding="utf-8")
        lines = text.splitlines()
        if p.suffix == ".json":
            ok = '"_note": "СИНТЕТИКА' in text
        else:
            ok = "СИНТЕТИКА" in lines[0]
        assert ok, p


def test_ai35_commit_boundaries():
    # границы правок: файлы коммитов AI-35 — только свои пути (разрешены отчёты и PROGRESS)
    out = subprocess.run(["git", "log", "--grep=^AI-35:", "--name-only", "--format="], cwd=REPO,
                         capture_output=True, text=True).stdout.split()
    allowed = ("ai-track/p4/", "ai-track/fixtures/p4-retention/", "tests/test_AI_35.py", "specs/AI-35", "reports/",
               "docs/PROGRESS.md")
    assert [p for p in out if not p.startswith(allowed)] == []
    assert not any(p.startswith(("ai-track/contracts/", "ai-track/config/", "ai-track/p4/interfaces.py")) for p in out)


def test_journal_write_ahead_on_failure(stage, monkeypatch):
    rows = R.load_registry(FIX / "registry.csv")
    real, calls = R._remove, []

    def flaky(p):
        calls.append(p)
        if len(calls) == 2:
            raise OSError("искусственный сбой")
        real(p)

    monkeypatch.setattr(R, "_remove", flaky)
    with pytest.raises(OSError):
        R.apply_plan(rows, stage, CFG, dt.date.fromisoformat(AS_OF), True)
    with open(stage / "deletion-log.csv", encoding="utf-8", newline="") as f:
        log = list(csv.DictReader(f))
    assert [x["status"] for x in log] == ["started", "done", "started"]
    assert log[0]["id"] == log[1]["id"] and log[0]["kind"] == log[1]["kind"]
    assert log[2]["id"] != "" and (log[2]["id"], log[2]["kind"]) != (log[0]["id"], log[0]["kind"])
