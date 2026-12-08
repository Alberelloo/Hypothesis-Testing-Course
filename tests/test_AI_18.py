"""AI-18: модель-аналитик P4 за протоколом AnalystProvider (replay/manual), батч, учёт стоимости (PPA-15, PPA-23)."""
from __future__ import annotations

import ast
import hashlib
import inspect
import json
import re
import socket
import subprocess
import sys
import tomllib
from pathlib import Path

import jsonschema
import pytest

REPO = Path(__file__).resolve().parents[1]
AI = REPO / "ai-track"
P4 = AI / "p4"
FIX = AI / "fixtures" / "p4-analyst"
sys.path.insert(0, str(AI))
sys.path.insert(0, str(REPO / "tests"))

from p4 import analyst, batch, interfaces as itf, package, providers  # noqa: E402

RUBRIC = AI / "cases" / "p5-group" / "rubric.toml"
BANK = P4 / "question_bank" / "p5-group.toml"
TEMPLATE = P4 / "prompts" / "analyst.template.md"
PRE_PILOT = AI / "config" / "pre_pilot.toml"
SID1, SID2 = "group-fixture-01", "group-fixture-02"
STUB = "ЗАГЛУШКА: рабочий промпт — в приватном репозитории преподавателя (ADR 0033 §4.1)."


def jload(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def pre_copy(tmp_path, work, stream):
    text = PRE_PILOT.read_text(encoding="utf-8")
    text = re.sub(r"(?m)^work_usd = .*$", f"work_usd = {work}", text)
    text = re.sub(r"(?m)^stream_usd = .*$", f"stream_usd = {stream}", text)
    p = tmp_path / "pre_pilot.toml"
    p.write_text(text, encoding="utf-8")
    return p


def packages_only(tmp_path, *sids):
    d = tmp_path / "packages"
    d.mkdir(exist_ok=True)
    for sid in sids:
        (d / f"{sid}.package.json").write_text((FIX / "packages" / f"{sid}.package.json").read_text(encoding="utf-8"),
                                                encoding="utf-8")
    return d


def run_batch(tmp_path, *, pre, packages=None, replay="replay", provider=None, ledger=None, out=None, extra=()):
    argv = ["--packages", str(packages or FIX / "packages"), "--repos", str(FIX / "repos"),
            "--reports", str(FIX / "reports"), "--rubric", str(RUBRIC), "--bank", str(BANK),
            "--template", str(TEMPLATE), "--providers", str(FIX / "providers.toml"),
            "--replay-dir", str(FIX / replay), "--pre-pilot", str(pre),
            "--ledger", str(ledger or tmp_path / "ledger.jsonl"), "--out", str(out or tmp_path / "out"), *extra]
    return batch.main(argv, provider=provider)


def estimates():
    cfg = providers.load(FIX / "providers.toml")["analyst"]
    max_out = tomllib.loads(PRE_PILOT.read_text(encoding="utf-8"))["ppa_23"]["value"]
    return [batch.estimate_usd(jload(FIX / "replay" / f"{s}.json")["input_tokens"], max_out,
                               cfg["price_in_usd_per_mtok"], cfg["price_out_usd_per_mtok"]) for s in (SID1, SID2)]


# --- AI18-INV-1 --------------------------------------------------------------------------------------------
def test_inv1_summaries_valid_draft_and_deterministic(tmp_path, capsys):
    pre = pre_copy(tmp_path, 1000, 5000)
    schema = jload(AI / "contracts" / "p4-summary.schema.json")
    outs = []
    for i in (1, 2):
        out = tmp_path / f"out{i}"
        assert run_batch(tmp_path, pre=pre, out=out, ledger=tmp_path / f"l{i}.jsonl") == 0
        outs.append(out)
    stdout = capsys.readouterr().out
    assert f"{SID1}: ok" in stdout and f"{SID2}: ok" in stdout
    files = sorted(outs[0].glob("*.summary.draft.json"))
    assert [f.name for f in files] == [f"{SID1}.summary.draft.json", f"{SID2}.summary.draft.json"]
    tsha = hashlib.sha256(TEMPLATE.read_bytes()).hexdigest()
    for f in files:
        s = jload(f)
        assert not list(jsonschema.Draft202012Validator(schema).iter_errors(s))
        assert s["status"] == "draft" and s["mode"] == "formative" and s["prompt_sha256"] == tsha
        assert s["rubric_version"] == tomllib.loads(RUBRIC.read_text(encoding="utf-8"))["version"]
        assert s["model_id"] == "fixture-analyst"
        assert "final_grade" not in f.read_text(encoding="utf-8") and "score" not in f.read_text(encoding="utf-8")
        assert f.read_bytes() == (outs[1] / f.name).read_bytes()
    print(f"AI18-INV-1: сводок {len(files)}, байты равны при повторе")


# --- AI18-INV-2 --------------------------------------------------------------------------------------------
def test_inv2_refs_resolve_and_bad_answers_rejected(tmp_path, capsys):
    pre = pre_copy(tmp_path, 1000, 5000)
    assert run_batch(tmp_path, pre=pre) == 0
    for f in (tmp_path / "out").glob("*.summary.draft.json"):
        sid = f.name.split(".")[0]
        pkg = jload(FIX / "packages" / f"{sid}.package.json")
        rep = FIX / "reports" / f"{sid}.report.student.json"
        assert hashlib.sha256(rep.read_bytes()).hexdigest() == pkg["grader_report_sha256"]
        report = jload(rep)
        claims = jload(f)["numeric_claims"]
        assert claims
        for c in claims:
            assert analyst.resolve_ref(c["grader_ref"], report), c
            assert not c["grader_ref"].endswith(".reference")
    for kind in ("reference", "digit", "extra"):
        out = tmp_path / f"bad-{kind}"
        d = packages_only(tmp_path, SID1)
        assert run_batch(tmp_path, pre=pre, replay=f"replay-bad-{kind}", packages=d, out=out,
                         ledger=tmp_path / f"bl-{kind}.jsonl") == 0
        assert not list(out.glob("*.json")), kind
        assert json.loads((tmp_path / f"bl-{kind}.jsonl").read_text(encoding="utf-8").splitlines()[0])["status"] \
            == "invalid_output"
    assert capsys.readouterr().out.count("invalid_output") == 3
    report = jload(FIX / "reports" / f"{SID1}.report.student.json")
    assert not analyst.resolve_ref("fields[3].reference", report)
    assert not analyst.resolve_ref("fields[99].claimed", report)
    print("AI18-INV-2: grader_ref разрешены; reference, цифра, final_grade -> invalid_output")


# --- AI18-INV-3 --------------------------------------------------------------------------------------------
def test_inv3_render_and_templates():
    tpl = sorted((P4 / "prompts").glob("*.template.md"))
    assert {p.name for p in tpl} >= {"analyst.template.md", "dialog.template.md"}
    for p in tpl:
        assert p.read_text(encoding="utf-8").splitlines()[0] == STUB, p
    text = TEMPLATE.read_text(encoding="utf-8")
    values = {n: f"<{n}>" for n in analyst.PLACEHOLDERS}
    with pytest.raises(analyst.PromptError):
        analyst.render_prompt(text.replace("{{grader_report}}", ""), values)
    with pytest.raises(analyst.PromptError):
        analyst.render_prompt(text.replace("{{rubric}}", ""), values)
    with pytest.raises(analyst.PromptError):
        analyst.render_prompt(text + "{{unknown}}", values)
    pkg = jload(FIX / "packages" / f"{SID1}.package.json")
    report = jload(FIX / "reports" / f"{SID1}.report.student.json")
    from p4 import bank as bank_mod
    req = batch.make_request(pkg, FIX / "repos" / SID1, report, bank_mod.load_rubric(RUBRIC), bank_mod.load_bank(BANK),
                             TEMPLATE, 7)
    assert analyst.canonical(report) in req["prompt"]
    assert req["prompt_sha256"] == hashlib.sha256(TEMPLATE.read_bytes()).hexdigest() == analyst.prompt_sha256(TEMPLATE)
    # DL-32: эталонов в запросе нет — ни в ключах, ни в значениях студенческого отчёта
    low = req["prompt"].lower()
    assert "dgp_truth" not in low and '"reference"' not in low
    assert "{{" not in req["prompt"]


def test_inv3_package_without_reference_or_truth():
    for sid in (SID1, SID2):
        pkg_text = (FIX / "packages" / f"{sid}.package.json").read_text(encoding="utf-8")
        assert "reference" not in pkg_text and "dgp_truth" not in pkg_text
        assert "reference" not in (FIX / "reports" / f"{sid}.report.student.json").read_text(encoding="utf-8")


# --- AI18-INV-4 --------------------------------------------------------------------------------------------
class FakeAnalyst:
    model_id = "fake"

    def __init__(self, tokens_in, text):
        self.calls, self.counts, self.tokens_in, self.text = 0, 0, tokens_in, text

    def count_tokens(self, request):
        self.counts += 1
        return self.tokens_in[request["submission_id"]]

    def complete(self, request):
        self.calls += 1
        return {"model_id": "fake", "text": self.text, "input_tokens": self.tokens_in[request["submission_id"]],
                "output_tokens": 10}


def test_inv4_budget_stops_before_call(tmp_path, capfd):
    e1, e2 = estimates()
    assert e1 < e2
    text = jload(FIX / "replay" / f"{SID1}.json")["text"]
    tokens = {SID1: jload(FIX / "replay" / f"{SID1}.json")["input_tokens"],
              SID2: jload(FIX / "replay" / f"{SID2}.json")["input_tokens"]}
    # потолок на работу между оценками: первая проходит, вторая останавливается ДО вызова
    fake = FakeAnalyst(tokens, text)
    pre = pre_copy(tmp_path, (e1 + e2) / 2, e1 + e2 + 1)
    assert run_batch(tmp_path, pre=pre, provider=fake) == 3
    err = capfd.readouterr()
    assert fake.calls == 1 and fake.counts == 2 and "PPA-15" in err.err
    assert f"{SID2}: budget_stop" in err.out and not (tmp_path / "out" / f"{SID2}.summary.draft.json").exists()
    # то же без правки кода, другое значение в копии: обе работы проходят
    fake2 = FakeAnalyst(tokens, text)
    pre2 = pre_copy(tmp_path, e2 + 1, e1 + e2 + 1)
    assert run_batch(tmp_path, pre=pre2, provider=fake2, ledger=tmp_path / "l2.jsonl", out=tmp_path / "o2") == 0
    assert fake2.calls == 2
    # потолок на поток: журнал уже содержит расход, вторая работа не проходит
    ledger = tmp_path / "l3.jsonl"
    fake3 = FakeAnalyst(tokens, text)
    pre3 = pre_copy(tmp_path, e2 + 1, e2 - 0.0001)
    assert run_batch(tmp_path, pre=pre3, provider=fake3, ledger=ledger, out=tmp_path / "o3") == 3
    assert fake3.calls == 1  # первая работа: est1 + 0 <= stream; затем spent + est2 > stream
    rows = [json.loads(x) for x in ledger.read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 1 and set(rows[0]) == {"submission_id", "model_id", "prompt_sha256", "input_tokens",
                                                "output_tokens", "cost_usd", "status"}
    print(f"AI18-INV-4: est1={e1:.4f}, est2={e2:.4f}; вызовов до остановки {fake.calls}")


def test_inv4_stale_replay_and_refusals(tmp_path, capsys):
    pre = pre_copy(tmp_path, 1000, 5000)
    stale = tmp_path / "replay"
    stale.mkdir()
    obj = jload(FIX / "replay" / f"{SID1}.json")
    obj["request_sha256"] = "0" * 64
    (stale / f"{SID1}.json").write_text(json.dumps(obj), encoding="utf-8")
    d = packages_only(tmp_path, SID1)
    argv_replay = ["--replay-dir", str(stale)]
    rc = batch.main(["--packages", str(d), "--repos", str(FIX / "repos"), "--reports", str(FIX / "reports"),
                     "--rubric", str(RUBRIC), "--bank", str(BANK), "--template", str(TEMPLATE),
                     "--providers", str(FIX / "providers.toml"), "--pre-pilot", str(pre),
                     "--ledger", str(tmp_path / "l.jsonl"), "--out", str(tmp_path / "o"), *argv_replay])
    assert rc == 0 and f"{SID1}: stale_replay" in capsys.readouterr().out
    # --out и --ledger внутри репозитория — код 2 (INV-9)
    assert run_batch(tmp_path, pre=pre, out=REPO / "ai-track" / "_no_out") == 2
    assert run_batch(tmp_path, pre=pre, ledger=REPO / "ai-track" / "_no_ledger.jsonl") == 2
    assert not (REPO / "ai-track" / "_no_out").exists() and not (REPO / "ai-track" / "_no_ledger.jsonl").exists()
    # summative отвергается (AI-17)
    pkgd = tmp_path / "sum"
    pkgd.mkdir()
    p = jload(FIX / "packages" / f"{SID1}.package.json")
    p["config"]["mode"] = "summative"
    (pkgd / f"{SID1}.package.json").write_text(json.dumps(p), encoding="utf-8")
    assert run_batch(tmp_path, pre=pre, packages=pkgd) == 2


# --- AI18-INV-5 --------------------------------------------------------------------------------------------
def test_inv5_manual_path_and_consent(tmp_path, capsys):
    pre = pre_copy(tmp_path, 1000, 5000)
    ex = tmp_path / "exchange"
    prov = tmp_path / "providers.toml"
    prov.write_text('[analyst]\nprovider = "manual"\n', encoding="utf-8")
    d = packages_only(tmp_path, SID1)
    argv = ["--packages", str(d), "--repos", str(FIX / "repos"), "--reports", str(FIX / "reports"),
            "--rubric", str(RUBRIC), "--bank", str(BANK), "--template", str(TEMPLATE), "--providers", str(prov),
            "--exchange-dir", str(ex), "--pre-pilot", str(pre), "--ledger", str(tmp_path / "l.jsonl"),
            "--out", str(tmp_path / "o")]
    assert batch.main(argv) == 0
    assert f"{SID1}: awaiting_manual" in capsys.readouterr().out
    req = jload(ex / f"{SID1}.request.json")
    assert set(req) == {"submission_id", "prompt", "prompt_sha256", "max_output_tokens"}
    (ex / f"{SID1}.response.json").write_text(json.dumps(
        {"model_id": "teacher-model", "text": jload(FIX / "replay" / f"{SID1}.json")["text"]}), encoding="utf-8")
    assert batch.main(argv) == 0
    assert f"{SID1}: ok" in capsys.readouterr().out
    s = jload(tmp_path / "o" / f"{SID1}.summary.draft.json")
    assert s["model_id"] == "teacher-model" and s["status"] == "draft"
    # без согласия пакет не строится
    base = FIX / "repos" / SID1
    cfg = {"p4": "on", "mode": "formative", "finalizer_role": "teacher"}
    with pytest.raises(ValueError, match="AI-17"):
        package.build_package(base, task_id="t", submission_id=SID1, sha="0" * 40,
                              report_student_path=FIX / "reports" / f"{SID1}.report.student.json",
                              defense_transcript_path=base / "defense" / "transcript.json", duration_s=1,
                              consent={"given": False, "form_version": "x"}, config=cfg)
    built = package.build_package(base, task_id=jload(FIX / "packages" / f"{SID1}.package.json")["task_id"],
                                  submission_id=SID1, sha=jload(FIX / "packages" / f"{SID1}.package.json")["sha"],
                                  report_student_path=FIX / "reports" / f"{SID1}.report.student.json",
                                  defense_transcript_path=base / "defense" / "transcript.json", duration_s=300,
                                  consent={"given": True, "form_version": "fixture-consent-v1"}, config=cfg)
    assert built == jload(FIX / "packages" / f"{SID1}.package.json")
    assert built["files"]["code"] == sorted(built["files"]["code"])
    # finalize.py не зависит от этого модуля
    fin = (P4 / "finalize.py").read_text(encoding="utf-8")
    assert "analyst" not in fin and "batch" not in fin


def test_inv5_contract_and_no_network(monkeypatch, tmp_path):
    assert analyst.ANALYST_INTERFACE_VERSION == 1
    assert [n for n in ("model_id", "count_tokens", "complete") if n in analyst.AnalystProvider.__protocol_attrs__] \
        == ["model_id", "count_tokens", "complete"]
    assert str(inspect.signature(analyst.AnalystProvider.count_tokens)) == "(self, request: 'dict') -> 'int'"
    assert str(inspect.signature(analyst.AnalystProvider.complete)) == "(self, request: 'dict') -> 'dict'"
    for obj in (analyst.ReplayAnalyst(FIX / "replay"), analyst.ManualAnalyst(tmp_path)):
        assert isinstance(obj, analyst.AnalystProvider)
    with pytest.raises(itf.ExternalDependencyError):
        analyst.get_analyst("cloud-x")
    with pytest.raises(ValueError):
        analyst.get_analyst("nope")
    # DL-30: базовый реестр interfaces.py не менялся
    assert sorted(itf.DIALOG_REGISTRY) == sorted(itf.TRANSCRIPT_REGISTRY) == ["manual", "replay"]

    def boom(*a, **k):
        raise AssertionError("сетевой вызов")
    monkeypatch.setattr(socket, "socket", boom)
    monkeypatch.setattr(socket, "create_connection", boom)
    pre = pre_copy(tmp_path, 1000, 5000)
    assert run_batch(tmp_path, pre=pre) == 0


def test_inv5_sources_hygiene():
    from test_AI_05 import calib_literals
    new = [P4 / "analyst.py", P4 / "package.py", P4 / "batch.py", FIX / "build.py"]
    banned = {"socket", "http", "urllib", "requests", "httpx", "ssl", "ftplib", "smtplib", "aiohttp"}
    for p in new:
        text = p.read_text(encoding="utf-8")
        assert calib_literals(p) == [], p
        assert "finalized_by" not in text, p
        for node in ast.walk(ast.parse(text)):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                [node.module] if isinstance(node, ast.ImportFrom) and node.module and not node.level else []
            assert not {n.split(".")[0] for n in names} & banned, p
    own = [*FIX.rglob("*"), *P4.rglob("*")]
    assert not [p for p in own if p.name.split(".")[0] in {"key", "truth", "answers"}]


def test_inv5_providers_loader(tmp_path):
    cfg = providers.load(FIX / "providers.toml")["analyst"]
    assert cfg["provider"] == "replay" and cfg["price_in_usd_per_mtok"] > 0
    assert providers.load(P4 / "providers.example.toml")["analyst"]["provider"] == "manual"
    for bad in ('[analyst]\nprice_in_usd_per_mtok = "3"\n', '[analyst]\nextra = "x"\n',
                '[analyst]\nprice_out_usd_per_mtok = -1\n'):
        p = tmp_path / "p.toml"
        p.write_text(bad, encoding="utf-8")
        with pytest.raises(ValueError):
            providers.load(p)
    assert "ppa_23" in (P4 / "batch.py").read_text(encoding="utf-8")


def test_cli_script_help(tmp_path):
    r = subprocess.run([sys.executable, str(P4 / "batch.py"), "--help"], capture_output=True, text=True)
    assert r.returncode == 0 and "--ledger" in r.stdout


def test_full_report_refused_before_calls(tmp_path):
    pre = pre_copy(tmp_path, 1000, 5000)
    reports = tmp_path / "reports"
    reports.mkdir()
    rep = jload(FIX / "reports" / f"{SID1}.report.student.json")
    rep["fields"][0]["reference"] = 0.5
    rp = reports / f"{SID1}.report.student.json"
    rp.write_text(json.dumps(rep, ensure_ascii=False), encoding="utf-8")
    pkg = jload(FIX / "packages" / f"{SID1}.package.json")
    pkg["grader_report_sha256"] = hashlib.sha256(rp.read_bytes()).hexdigest()
    d = tmp_path / "pk"
    d.mkdir()
    (d / f"{SID1}.package.json").write_text(json.dumps(pkg), encoding="utf-8")
    fake = FakeAnalyst({SID1: 1}, "{}")
    argv = ["--packages", str(d), "--repos", str(FIX / "repos"), "--reports", str(reports), "--rubric", str(RUBRIC),
            "--bank", str(BANK), "--template", str(TEMPLATE), "--providers", str(FIX / "providers.toml"),
            "--pre-pilot", str(pre), "--ledger", str(tmp_path / "l.jsonl"), "--out", str(tmp_path / "o")]
    assert batch.main(argv, provider=fake) == 2
    assert fake.calls == 0 and fake.counts == 0
    rep["fields"][0].pop("reference")
    rep["dgp_truth"] = {"theta": 1}
    rp.write_text(json.dumps(rep, ensure_ascii=False), encoding="utf-8")
    pkg["grader_report_sha256"] = hashlib.sha256(rp.read_bytes()).hexdigest()
    (d / f"{SID1}.package.json").write_text(json.dumps(pkg), encoding="utf-8")
    assert batch.main(argv, provider=fake) == 2 and fake.calls == 0


def test_digit_in_inconsistency_what_rejected():
    report = jload(FIX / "reports" / f"{SID1}.report.student.json")
    obj = {"criteria": [{"criterion_id": c["id"]} for c in __import__("p4.bank", fromlist=["x"]).load_rubric(RUBRIC)["criteria"]],
           "numeric_claims": [], "inconsistencies": [{"what": "в 3 раза", "said_ref": "a", "did_ref": "b"}]}
    rubric = tomllib.loads(RUBRIC.read_text(encoding="utf-8"))
    assert any("inconsistencies" in e for e in analyst.content_errors(obj, rubric, report))
    obj["inconsistencies"][0]["what"] = "в несколько раз"
    assert not any("inconsistencies" in e for e in analyst.content_errors(obj, rubric, report))
