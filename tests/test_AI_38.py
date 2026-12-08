"""AI-38: провайдер транскрипции offline/manual (specs/AI-38.md). Без сети, без моделей, без faster_whisper."""
from __future__ import annotations

import ast
import inspect
import json
import socket
import subprocess
import sys
import warnings
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
AI = REPO / "ai-track"
P4 = AI / "p4"
FIX = AI / "fixtures" / "p4"
sys.path.insert(0, str(AI))
sys.path.insert(0, str(REPO / "tests"))

from p4 import interfaces as itf  # noqa: E402
from p4 import providers as prov  # noqa: E402
from p4 import transcribe as tr  # noqa: E402

SHA = "0123456789abcdef0123456789abcdef01234567"
SID = "group-fixture-01"
CASE = AI / "cases" / "p5-group"


class FakeBackend:
    def __init__(self):
        self.calls = []

    def segments(self, audio_path, *, model, language, initial_prompt, hotwords):
        self.calls.append({"path": audio_path, "model": model, "language": language,
                           "initial_prompt": initial_prompt, "hotwords": hotwords})
        if audio_path.endswith("interviewer.wav"):
            return [(10.2, 12.0, " Вопрос один "), (65.5, 70.0, "Вопрос два"), (30.0, 31.0, "   ")]
        return [(10.9, 11.0, "Ответ раньше"), (10.2, 11.0, "Равное начало"), (125.0, 130.0, "Поздний ответ")]

    def versions(self):
        return {"faster_whisper": "fake-1"}


AUDIO = {"interviewer": "/x/interviewer.wav", "student": "/x/student.wav"}


@pytest.fixture(autouse=True)
def no_sockets(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("сетевой вызов")
    monkeypatch.setattr(socket, "socket", boom)
    monkeypatch.setattr(socket, "create_connection", boom)


def _offline(glossary=None, backend=None):
    return tr.OfflineTranscript(AUDIO, backend=backend or FakeBackend(), model="m1", glossary=glossary, language="ru")


# --- AI38-INV-1 ---------------------------------------------------------------------------------------------
def test_inv1_merge_order_schema_and_args():
    b = FakeBackend()
    o = tr.OfflineTranscript(AUDIO, backend=b, model="m1", glossary=["даркстор", "ICC"], language="ru")
    obj = o.transcript(SID, SHA)
    assert itf.transcript_errors(obj) == []
    assert obj["source"] == "offline" and obj["interviewer"] == "teacher"
    assert [(t["t"], t["speaker"], t["text"]) for t in obj["turns"]] == [
        ("00:10", "interviewer", "Вопрос один"), ("00:10", "student", "Равное начало"),
        ("00:10", "student", "Ответ раньше"), ("01:05", "interviewer", "Вопрос два"),
        ("02:05", "student", "Поздний ответ")]
    assert obj == _offline(["даркстор", "ICC"]).transcript(SID, SHA)  # детерминизм
    assert [c["path"] for c in b.calls] == [AUDIO["interviewer"], AUDIO["student"]]
    assert all(c["model"] == "m1" and c["initial_prompt"] == "даркстор, ICC" == c["hotwords"] for c in b.calls)
    assert o.run_metadata["package_versions"] == {"faster_whisper": "fake-1"} and o.run_metadata["model"] == "m1"


def test_inv1_requires_exactly_two_channels():
    with pytest.raises(ValueError):
        tr.OfflineTranscript({"interviewer": "a.wav"}, backend=FakeBackend(), model="m", glossary=None, language="ru")


def test_inv1_manual_cloud_unknown():
    m = tr.get_transcription_provider("manual", notes_path=FIX / "notes.manual.json")
    assert m.transcript(SID, SHA) == json.loads((FIX / "notes.manual.json").read_text(encoding="utf-8"))
    with pytest.raises(itf.ExternalDependencyError, match="AI-36"):
        tr.get_transcription_provider("cloud-x")
    with pytest.raises(ValueError):
        tr.get_transcription_provider("nope")
    assert isinstance(tr.get_transcription_provider("replay", path=FIX / "transcript.replay.json"),
                      itf.ReplayTranscript)


def test_inv1_consistency_with_interfaces():
    a = tr.get_transcription_provider("manual", notes_path=FIX / "notes.manual.json")
    b = itf.get_transcript("manual", notes_path=FIX / "notes.manual.json")
    assert type(a) is type(b) is itf.ManualTranscript and a.transcript(SID, SHA) == b.transcript(SID, SHA)


# --- AI38-INV-2 ---------------------------------------------------------------------------------------------
def test_inv2_providers_toml(tmp_path):
    cfg = prov.load(P4 / "providers.example.toml")
    assert cfg["transcription"]["provider"] == "manual"
    p = tmp_path / "providers.toml"
    p.write_text((P4 / "providers.example.toml").read_text(encoding="utf-8").replace('"manual"', '"offline"'),
                 encoding="utf-8")
    name = prov.load(p)["transcription"]["provider"]
    kw = {"audio": AUDIO, "backend": FakeBackend(), "model": "m", "glossary": None, "language": "ru"}
    assert isinstance(tr.get_transcription_provider(name, **kw), tr.OfflineTranscript)
    p.write_text('[transcription]\nprovider = "manual"\nextra = "x"\n', encoding="utf-8")
    with pytest.raises(ValueError):
        prov.load(p)
    p.write_text('[unknown]\na = "b"\n', encoding="utf-8")
    with pytest.raises(ValueError):
        prov.load(p)


def test_inv2_glossary_resolution(tmp_path):
    pp = tr._pre_pilot()
    pre = pp.load()
    assert pre["ppa_16"]["glossary_path"] == ""  # значение заморожено (PPA-16)
    with pytest.warns(UserWarning, match="глоссарий не задан"):
        assert tr.resolve_glossary_path(None, {"transcription": {"glossary": ""}}, pre, pp) is None
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        got = tr.resolve_glossary_path(None, prov.load(P4 / "providers.example.toml"), pre, pp)
        assert got.endswith("glossary/p5-group.txt")
        assert tr.resolve_glossary_path("/z/g.txt", prov.load(P4 / "providers.example.toml"), pre, pp) == "/z/g.txt"


def test_inv2_without_faster_whisper(monkeypatch):
    monkeypatch.setitem(sys.modules, "faster_whisper", None)
    import importlib
    importlib.reload(tr)
    assert tr.OfflineTranscript(AUDIO, backend=FakeBackend(), model="m", glossary=None, language="ru"
                                ).transcript(SID, SHA)["turns"]
    with pytest.raises(tr.OptionalDependencyMissing, match="requirements-p4.txt"):
        tr.FasterWhisperBackend().segments("a.wav", model="m", language="ru", initial_prompt=None, hotwords=None)
    importlib.reload(tr)


# --- AI38-INV-3 ---------------------------------------------------------------------------------------------
def _cli(*args):
    return subprocess.run([sys.executable, str(P4 / "transcribe.py"), *args], capture_output=True, text=True)


def test_inv3_cli_refuses_inside_repo(tmp_path):
    base = ["--provider", "offline", "--submission-id", SID, "--sha", SHA]
    ok_audio = [f"--channel=interviewer={tmp_path}/i.wav", f"--channel=student={tmp_path}/s.wav"]
    r = _cli(*base, *ok_audio, "--out", str(REPO / "ai-track" / "tmp-out.json"))
    assert r.returncode == 2 and not (REPO / "ai-track" / "tmp-out.json").exists()
    r = _cli(*base, f"--channel=interviewer={REPO}/a.wav", f"--channel=student={tmp_path}/s.wav",
             "--out", str(tmp_path / "o.json"))
    assert r.returncode == 2
    r = _cli("--provider", "manual", "--submission-id", SID, "--sha", SHA, "--notes", str(FIX / "notes.manual.json"),
             "--out", str(tmp_path / "o.json"))
    assert r.returncode == 2  # заметки внутри репозитория


def test_inv3_cli_main_with_fake_backend(tmp_path, capsys):
    out = tmp_path / "t.json"
    rc = tr.main(["--provider", "offline", f"--channel=interviewer={tmp_path}/interviewer.wav",
                  f"--channel=student={tmp_path}/student.wav", "--submission-id", SID, "--sha", SHA,
                  "--out", str(out), "--use-fallback"], backend=FakeBackend())
    assert rc == 0
    assert capsys.readouterr().out.strip() == "interviewer=2, student=3"
    meta = json.loads((tmp_path / "t.json.meta.json").read_text(encoding="utf-8"))
    assert meta["model"] == "large-v3-turbo" and meta["package_versions"] == {"faster_whisper": "fake-1"}
    assert itf.transcript_errors(json.loads(out.read_text(encoding="utf-8"))) == []


def test_inv3_cli_missing_package_exit2(tmp_path):
    r = _cli("--provider", "offline", f"--channel=interviewer={tmp_path}/i.wav", f"--channel=student={tmp_path}/s.wav",
             "--submission-id", SID, "--sha", SHA, "--out", str(tmp_path / "o.json"))
    assert r.returncode == 2 and "requirements-p4.txt" in r.stderr


def test_inv3_contract_and_registry():
    o, m = _offline(), itf.ManualTranscript(FIX / "notes.manual.json")
    for obj in (o, m):
        assert isinstance(obj, itf.TranscriptSource)
        assert str(inspect.signature(obj.transcript)) == "(submission_id: 'str', sha: 'str') -> 'dict'"
    assert itf.INTERFACE_VERSION == 1
    assert set(itf.TRANSCRIPT_REGISTRY) == {"manual", "replay"} and set(itf.DIALOG_REGISTRY) == {"manual", "replay"}


def test_inv3_no_module_level_faster_whisper_and_no_calib():
    tree = ast.parse((P4 / "transcribe.py").read_text(encoding="utf-8"))
    for node in tree.body:
        for n in ast.walk(node) if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) else []:
            if isinstance(n, ast.Import):
                assert all(not a.name.startswith("faster_whisper") for a in n.names)
            if isinstance(n, ast.ImportFrom):
                assert not (n.module or "").startswith("faster_whisper")
    inner = [n for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module == "faster_whisper"]
    assert inner  # импорт есть, но только внутри функции
    from test_AI_05 import calib_literals
    for p in (P4 / "transcribe.py", P4 / "providers.py"):
        assert calib_literals(p) == [], p
    assert "finalized_by" not in (P4 / "transcribe.py").read_text(encoding="utf-8")


# --- AI38-INV-4 ---------------------------------------------------------------------------------------------
def test_inv4_glossary_from_case_materials():
    terms = tr.load_glossary(P4 / "glossary" / "p5-group.txt")
    assert terms and len(terms) == len(set(t.lower() for t in terms))
    corpus = "\n".join((p).read_text(encoding="utf-8") for p in
                       (CASE / "task.md", CASE / "rubric.toml", P4 / "question_bank" / "p5-group.toml")).lower()
    missing = [t for t in terms if t.lower() not in corpus]
    assert missing == []


def test_inv4_requirements_p4_no_pin():
    lines = (AI / "requirements-p4.txt").read_text(encoding="utf-8").splitlines()
    assert any("faster-whisper" in l and l.startswith("#") for l in lines)
    assert all("==" not in l for l in lines if not l.lstrip().startswith("#"))
