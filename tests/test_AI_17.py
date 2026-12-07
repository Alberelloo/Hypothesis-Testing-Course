"""AI-17: P4 офлайн — банк вопросов, конфигурация, провайдеры, транскрипт, финализация (specs/AI-17.md)."""
from __future__ import annotations

import copy
import hashlib
import importlib
import inspect
import json
import re
import socket
import subprocess
import sys
import tomllib
import types
from pathlib import Path

import jsonschema
import pytest

REPO = Path(__file__).resolve().parents[1]
AI = REPO / "ai-track"
P4 = AI / "p4"
FIX = AI / "fixtures" / "p4"
sys.path.insert(0, str(AI))

from p4 import bank as bank_mod  # noqa: E402
from p4 import config as config_mod  # noqa: E402
from p4 import interfaces as itf  # noqa: E402

FINALIZE = P4 / "finalize.py"
PY = sys.executable
CRITERIA = ["p5g-unit", "p5g-icc-de", "p5g-placebo", "p5g-verify", "p5g-conclusion"]
SHA = "0123456789abcdef0123456789abcdef01234567"
SID = "group-fixture-01"


def jload(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def validator(name):
    return jsonschema.Draft202012Validator(jload(AI / "contracts" / f"{name}.schema.json"))


def toy_case(tmp_path, template_fields=("cluster_p", "se_naive")):
    """Синтетическая рубрика + шаблон для проверок bank_errors, не зависящих от кейса AI-12."""
    d = tmp_path / "case"
    d.mkdir()
    s = 'version = "toy-v1"\n'
    for cid, key in [("toy-a", True), ("toy-b", False)]:
        s += f'\n[[criteria]]\nid = "{cid}"\ntitle = "t"\nkey = {str(key).lower()}\nlevel_0 = "a"\nlevel_1 = "b"\nlevel_2 = "c"\n'
    (d / "rubric.toml").write_text(s, encoding="utf-8")
    fields = [{"name": n, "kind": "number", "unit": "u", "description": "d"} for n in template_fields]
    (d / "task.template.json").write_text(json.dumps({"fields": fields}), encoding="utf-8")
    return d / "rubric.toml"


def toy_bank(tmp_path, questions, version="toy-v1"):
    lines = [f'rubric_version = "{version}"']
    for q in questions:
        lines += ["", "[[questions]]"] + [f"{k} = {json.dumps(v, ensure_ascii=False)}" for k, v in q.items()]
    p = tmp_path / "bank.toml"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


def good_questions():
    qs, n = [], 0
    for cid, cnt in [("toy-a", 3), ("toy-b", 2), ("process", 3)]:
        for _ in range(cnt):
            n += 1
            qs.append({"id": f"toy-q-{n:02d}", "criterion_id": cid, "text": "Объясните, как вы это проверили.",
                       "listen_for": "Названа проверка.", "uses_fields": []})
    return qs


# --- AI17-INV-1: банк ↔ рубрика ---------------------------------------------------------------------------

def test_inv1_all_banks_valid():
    banks = sorted((P4 / "question_bank").glob("*.toml"))
    assert banks, "нет банков в ai-track/p4/question_bank"
    for path in banks:
        rubric = REPO / tomllib.loads(path.read_text(encoding="utf-8"))["rubric"]
        if not rubric.exists():
            pytest.skip(f"рубрика {rubric.relative_to(REPO)} ещё не создана (зависимость AI-12)")
        assert bank_mod.bank_errors(path, rubric) == [], path.name


def test_inv1_p5_bank_structure():
    bank = bank_mod.load_bank(P4 / "question_bank" / "p5-group.toml")
    ids = [q["id"] for q in bank["questions"]]
    assert len(ids) == len(set(ids))
    by = {}
    for q in bank["questions"]:
        by[q["criterion_id"]] = by.get(q["criterion_id"], 0) + 1
    assert set(by) == set(CRITERIA) | {"process"}
    assert by["p5g-unit"] >= 3 and by["process"] >= 3 and all(v >= 2 for v in by.values())


def test_inv1_positive_control(tmp_path):
    rub = toy_case(tmp_path)
    assert bank_mod.bank_errors(toy_bank(tmp_path, good_questions()), rub) == []


def test_inv1_negative_cases(tmp_path):
    rub = toy_case(tmp_path)
    qs = good_questions()
    qs[0]["criterion_id"] = "no-such"           # несуществующий критерий
    qs[1]["text"] = "Почему p меньше 0.05?"      # цифра в тексте
    qs[2]["text"] = "Какое {claimed:cluster_p}?"  # плейсхолдер не объявлен
    errs = bank_mod.bank_errors(toy_bank(tmp_path, qs), rub)
    joined = "\n".join(errs)
    assert "no-such" in joined and "цифры" in joined and "не объявлен" in joined, joined
    assert any("toy-a" in e and "< 3" in e for e in errs)  # недобор по ключевому критерию
    errs = bank_mod.bank_errors(toy_bank(tmp_path, good_questions(), version="other"), rub)
    assert any("rubric_version" in e for e in errs)
    qs = good_questions()
    qs[0]["uses_fields"] = ["ghost"]
    assert any("ghost" in e for e in bank_mod.bank_errors(toy_bank(tmp_path, qs), rub))
    qs = good_questions()
    qs[1]["id"] = qs[0]["id"]
    assert any("повторяется" in e for e in bank_mod.bank_errors(toy_bank(tmp_path, qs), rub))


def test_inv1_placeholder_ok_when_declared(tmp_path):
    rub = toy_case(tmp_path)
    qs = good_questions()
    qs[0]["text"] = "Вы заявили {claimed:cluster_p}. Откуда оно?"
    qs[0]["uses_fields"] = ["cluster_p"]
    assert bank_mod.bank_errors(toy_bank(tmp_path, qs), rub) == []


# --- AI17-INV-2: конфигурация -----------------------------------------------------------------------------

def _config_validator():
    schema = jload(AI / "contracts" / "p4-package.schema.json")["properties"]["config"]
    return jsonschema.Draft202012Validator(schema)


def test_inv2_config_valid_and_default():
    v = _config_validator()
    example = jload(P4 / "config.example.json")
    assert not list(v.iter_errors(example)) and not list(v.iter_errors(config_mod.default_config()))
    assert config_mod.default_config()["mode"] == "formative"
    assert example["p4"] == "on"
    assert config_mod.load_config() == config_mod.default_config()
    assert config_mod.load_config(P4 / "config.example.json") == example


def test_inv2_summative_rejected(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps({"p4": "on", "mode": "summative", "finalizer_role": "teacher"}), encoding="utf-8")
    with pytest.raises(config_mod.ConfigError, match="AI-19"):
        config_mod.load_config(p)
    p.write_text(json.dumps({"p4": "maybe", "mode": "formative", "finalizer_role": "teacher"}), encoding="utf-8")
    with pytest.raises(config_mod.ConfigError):
        config_mod.load_config(p)


# --- AI17-INV-3: CLI финализации --------------------------------------------------------------------------

def _rubric_path():
    p = AI / "cases" / "p5-group" / "rubric.toml"
    if not p.exists():
        pytest.skip("рубрика кейса П5 ещё не создана (зависимость AI-12)")
    return p


def run_cli(*args):
    return subprocess.run([PY, str(FINALIZE), *args], capture_output=True, text=True, encoding="utf-8")


LEVELS = ",".join(f"{c}=2" for c in CRITERIA)
SUMMARY = FIX / "summary-draft.fixture.json"


def base_args(out, rubric, levels=LEVELS):
    return ["--rubric", str(rubric), "--levels", levels, "--finalized-by", "teacher", "--date", "2027-01-20",
            "--out", str(out)]


def test_inv3_manual_path(tmp_path):
    rub = _rubric_path()
    out = tmp_path / "final-out.json"
    r = run_cli(*base_args(out, rub))
    assert r.returncode == 0, r.stderr
    final = jload(out)
    assert not list(validator("p4-final").iter_errors(final))
    assert final["path"] == "manual" and final["summary_ref"] is None and final["overrides"] == []
    ids = [c["id"] for c in tomllib.loads(rub.read_text(encoding="utf-8"))["criteria"]]
    assert list(final["levels"]) == ids
    assert not (set(final) & {"score", "total", "verdict", "final_grade", "continue"})


def test_inv3_ai_assisted_and_overrides(tmp_path):
    rub = _rubric_path()
    # без причины — код 2
    r = run_cli(*base_args(tmp_path / "a.json", rub), "--summary", str(SUMMARY))
    assert r.returncode == 2 and "причин" in r.stderr and not (tmp_path / "a.json").exists()
    r = run_cli(*base_args(tmp_path / "a.json", rub), "--summary", str(SUMMARY),
                "--reason", "p5g-icc-de=сверил с кодом", "--reason", "p5g-verify=сверил с записью")
    assert r.returncode == 0, r.stderr
    final = jload(tmp_path / "a.json")
    assert not list(validator("p4-final").iter_errors(final))
    assert final["path"] == "ai_assisted"
    assert final["summary_ref"] == hashlib.sha256(SUMMARY.read_bytes()).hexdigest()
    summ = {c["criterion_id"]: c["proposed_level"] for c in jload(SUMMARY)["criteria"]}
    expect = {c for c in CRITERIA if summ[c] != 2}
    assert {o["criterion_id"] for o in final["overrides"]} == expect
    assert all(o["reason"] and o["to"] == 2 for o in final["overrides"])
    # supersedes — sha256 файла
    r = run_cli(*base_args(tmp_path / "b.json", rub), "--summary", str(SUMMARY),
                "--reason", "p5g-icc-de=x", "--reason", "p5g-verify=y", "--supersedes", str(tmp_path / "a.json"))
    assert r.returncode == 0, r.stderr
    assert jload(tmp_path / "b.json")["supersedes"] == hashlib.sha256((tmp_path / "a.json").read_bytes()).hexdigest()


def test_inv3_refusals(tmp_path):
    rub = _rubric_path()
    # без --finalized-by / --date — отказ
    r = run_cli("--rubric", str(rub), "--levels", LEVELS, "--date", "2027-01-20", "--out", str(tmp_path / "x.json"))
    assert r.returncode == 2 and not (tmp_path / "x.json").exists()
    r = run_cli("--rubric", str(rub), "--levels", LEVELS, "--finalized-by", "teacher", "--out", str(tmp_path / "x.json"))
    assert r.returncode == 2 and not (tmp_path / "x.json").exists()
    # неверная роль, дата, ключи и уровни
    bad = base_args(tmp_path / "x.json", rub)
    assert run_cli(*bad[:4], "--finalized-by", "model", *bad[6:]).returncode == 2
    assert run_cli(*bad[:6], "--date", "2027-13-40", *bad[8:]).returncode == 2
    assert run_cli(*base_args(tmp_path / "x.json", rub, levels="p5g-unit=2")).returncode == 2
    assert run_cli(*base_args(tmp_path / "x.json", rub, levels=LEVELS.replace("p5g-unit=2", "p5g-unit=3"))).returncode == 2
    # сводка не draft / с итоговой оценкой
    for mutate in (lambda s: s.update(status="final"), lambda s: s.update(final_grade=5)):
        s = jload(SUMMARY)
        mutate(s)
        p = tmp_path / "s.json"
        p.write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
        r = run_cli(*base_args(tmp_path / "x.json", rub), "--summary", str(p), "--reason", "p5g-icc-de=x")
        assert r.returncode == 2 and not (tmp_path / "x.json").exists()
    # другая версия рубрики
    s = jload(SUMMARY)
    s["rubric_version"] = "other"
    p = tmp_path / "s.json"
    p.write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
    assert run_cli(*base_args(tmp_path / "x.json", rub), "--summary", str(p)).returncode == 2


def test_inv3_out_inside_repo_refused():
    rub = _rubric_path()
    target = REPO / "ai-track" / "p4" / "_must_not_exist.json"
    r = run_cli(*base_args(target, rub))
    assert r.returncode == 2 and not target.exists() and "INV-9" in r.stderr


def test_inv3_finalized_by_only_in_finalize():
    holders = [p.name for p in P4.glob("*.py") if "finalized_by" in p.read_text(encoding="utf-8")]
    assert holders == ["finalize.py"], holders


def test_inv3_fixture_finals_valid():
    v = validator("p4-final")
    for name, path in [("manual", None), ("ai_assisted", SUMMARY)]:
        final = jload(FIX / f"final-{name.replace('_', '-')}.fixture.json")
        assert not list(v.iter_errors(final)) and final["path"] == name
    assert jload(FIX / "final-ai-assisted.fixture.json")["summary_ref"] == hashlib.sha256(SUMMARY.read_bytes()).hexdigest()
    assert not list(validator("p4-summary").iter_errors(jload(SUMMARY)))


# --- AI17-INV-4: провайдеры, сеть -------------------------------------------------------------------------

def _p5_ctx():
    rubric = bank_mod.load_rubric(_rubric_path())
    bank = bank_mod.load_bank(P4 / "question_bank" / "p5-group.toml")
    report = jload(FIX / "report.student.json")
    return bank, rubric, report


def test_inv4_manual_dialog_deterministic():
    bank, rubric, report = _p5_ctx()

    def run():
        d = itf.ManualDialog(bank, rubric, report)
        asked, texts = [], []
        while (q := d.next_question({"asked": asked})) is not None:
            asked.append(q["question_id"])
            texts.append(q["text"])
        return asked, texts

    a, b = run(), run()
    assert a == b and a[0] == itf.protocol_order(bank, rubric)
    assert not any("{" in t for t in a[1])
    order = a[0]
    crit = {q["id"]: q["criterion_id"] for q in bank["questions"]}
    assert crit[order[0]] == "p5g-unit" and crit[order[-1]] == "process"
    assert sorted(order, key=order.index) == order and len(set(order)) == len(order)
    assert [crit[i] for i in order][:3] == ["p5g-unit"] * 3
    claimed = {f["field"]: f["claimed"] for f in report["fields"]}
    q2 = next(q for q in bank["questions"] if q["id"] == "p5g-q-02")
    d = itf.ManualDialog(bank, rubric, report)
    text = d.next_question({"asked": [i for i in order if i != "p5g-q-02"][:0] or ["p5g-q-01"]})["text"]
    assert str(claimed["se_cluster"]) in text and q2["id"] == "p5g-q-02"


def test_inv4_replay_dialog_order():
    obj = jload(FIX / "transcript.replay.json")
    want = [t["question_id"] for t in obj["turns"] if t["speaker"] == "interviewer"]
    d = itf.get_dialog("replay", path=FIX / "transcript.replay.json")
    got, asked = [], []
    while (q := d.next_question({"asked": asked})) is not None:
        got.append(q["question_id"])
        asked.append(q["question_id"])
    assert got == want and len(want) >= 2


def test_inv4_transcript_sources():
    tm = itf.get_transcript("manual", notes_path=FIX / "notes.manual.json").transcript(SID, SHA)
    tr = itf.get_transcript("replay", path=FIX / "transcript.replay.json").transcript(SID, SHA)
    assert tm["source"] == "manual" and tr["source"] == "replay"
    with pytest.raises(ValueError):
        itf.get_transcript("replay", path=FIX / "transcript.replay.json").transcript(SID, "f" * 40)
    with pytest.raises(ValueError):  # replay-источник не принимает заметки manual
        itf.get_transcript("replay", path=FIX / "notes.manual.json").transcript(SID, SHA)


@pytest.mark.parametrize("name", ["cloud", "cloud-whisper", "cloudX"])
def test_inv4_cloud_stub(name):
    for getter in (itf.get_dialog, itf.get_transcript):
        with pytest.raises(itf.ExternalDependencyError, match="AI-36"):
            getter(name)


def test_inv4_unknown_name():
    for getter in (itf.get_dialog, itf.get_transcript):
        with pytest.raises(ValueError):
            getter("nope")


def test_inv4_default_provider_is_manual():
    cfg = tomllib.loads((AI / "config" / "pre_pilot.toml").read_text(encoding="utf-8"))
    assert cfg["ppa_18"]["provider"] == "manual" and "manual" in itf.DIALOG_REGISTRY


def test_inv4_works_without_sockets(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("сетевой вызов в ai-track/p4")
    monkeypatch.setattr(socket, "socket", boom)
    monkeypatch.setattr(socket, "create_connection", boom)
    bank, rubric, report = _p5_ctx()
    assert itf.ManualDialog(bank, rubric, report).next_question({"asked": []})
    assert itf.get_transcript("manual", notes_path=FIX / "notes.manual.json").transcript(SID, SHA)
    assert config_mod.load_config(P4 / "config.example.json")
    importlib.reload(itf)


def test_inv4_no_network_imports():
    banned = {"socket", "http", "urllib", "requests", "httpx", "ssl", "ftplib", "smtplib", "aiohttp"}
    import ast
    for p in P4.glob("*.py"):
        for node in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                names = [node.module]
            for n in names:
                assert n.split(".")[0] not in banned, f"{p.name}: import {n}"


# --- AI17-INV-5: транскрипт, документ ---------------------------------------------------------------------

def _transcript_validator():
    return jsonschema.Draft202012Validator(jload(P4 / "schemas" / "defense-transcript.schema.json"))


def test_inv5_transcript_fixtures_valid_and_invalid_rejected():
    v = _transcript_validator()
    for name in ("transcript.replay.json", "notes.manual.json"):
        assert not list(v.iter_errors(jload(FIX / name))), name
    base = jload(FIX / "transcript.replay.json")

    def bad(fn):
        o = copy.deepcopy(base)
        fn(o)
        return list(v.iter_errors(o))

    assert bad(lambda o: o.update(name="Иван"))
    assert bad(lambda o: o["turns"][0].update(name="Иван"))
    assert bad(lambda o: o["turns"][0].update(t="5:7"))
    assert bad(lambda o: o["turns"][0].update(t="00:75"))
    assert bad(lambda o: o["turns"][0].update(speaker="teacher"))
    assert bad(lambda o: o.update(sha="abc"))
    assert bad(lambda o: o.update(source="cloudy"))
    assert bad(lambda o: o.update(interviewer="model"))
    assert bad(lambda o: o.update(channels=["student"]))
    assert not bad(lambda o: None)


def test_inv5_no_audio_and_fixture_header():
    audio = {".wav", ".mp3", ".m4a", ".ogg", ".webm"}
    assert not [p for p in (AI).rglob("*") if p.suffix.lower() in audio]
    assert (FIX / "README.md").read_text(encoding="utf-8").splitlines()[0] == \
        "ФИКСТУРА — синтетический текст, не запись студента."
    report = jload(FIX / "report.student.json")
    assert not list(validator("grader-report").iter_errors(report))
    assert all("reference" not in f for f in report["fields"])


def test_inv5_readme_content():
    text = (P4 / "README.md").read_text(encoding="utf-8")
    for n in ("05", "06", "07", "08", "16", "17", "18"):
        assert f"PPA-{n}" in text, n
    assert not re.search(r"\b(30|180|365)\b", text)
    assert not re.search(r"\b(30|180|365)\s*(дн|сут)", text)
    for section in ("Роли", "Конфигурация", "Протокол", "Ручной путь", "Финализация", "Хранение",
                    "Что требует внешних сервисов", "Пилот", "Расширение интерфейса"):
        assert re.search(rf"^## {section}$", text, re.M), section
    manual = text.split("## Ручной путь")[1].split("\n## ")[0]
    assert "rubric.toml" in manual and "p5-group.toml" in manual and "без записи" in manual
    assert "внешняя проверка после финализации" in text.split("## Пилот")[1]


# --- AI17-INV-6: контракт интерфейса (DL-28) --------------------------------------------------------------

SNAPSHOT = {
    1: {
        "DialogProvider": {"next_question": "(self, state: 'dict') -> 'dict | None'"},
        "TranscriptSource": {"transcript": "(self, submission_id: 'str', sha: 'str') -> 'dict'"},
    }
}


def interface_snapshot(module):
    out = {}
    for cls in ("DialogProvider", "TranscriptSource"):
        proto = getattr(module, cls)
        out[cls] = {n: str(inspect.signature(getattr(proto, n)))
                    for n, m in vars(proto).items() if inspect.isfunction(m) and not n.startswith("_")}
    return out


def interface_errors(module) -> list[str]:
    """Пусто, если интерфейс совпадает со снимком своей версии."""
    version = module.INTERFACE_VERSION
    if version not in SNAPSHOT:
        return [f"нет снимка для INTERFACE_VERSION = {version}"]
    got = interface_snapshot(module)
    return [] if got == SNAPSHOT[version] else [f"интерфейс изменён без смены INTERFACE_VERSION: {got}"]


def test_inv6_version_and_snapshot():
    assert itf.INTERFACE_VERSION == 1
    assert interface_errors(itf) == []


def test_inv6_implementations_satisfy_protocol():
    bank, rubric, report = _p5_ctx()
    dialogs = {
        "manual": itf.get_dialog("manual", bank=bank, rubric=rubric, report_student=report),
        "replay": itf.get_dialog("replay", path=FIX / "transcript.replay.json"),
    }
    sources = {
        "manual": itf.get_transcript("manual", notes_path=FIX / "notes.manual.json"),
        "replay": itf.get_transcript("replay", path=FIX / "transcript.replay.json"),
    }
    assert set(dialogs) == set(itf.DIALOG_REGISTRY) and set(sources) == set(itf.TRANSCRIPT_REGISTRY)
    for name, obj in dialogs.items():
        assert isinstance(obj, itf.DialogProvider), name
        assert str(inspect.signature(obj.next_question)) == f"(state: 'dict') -> 'dict | None'", name
    for name, obj in sources.items():
        assert isinstance(obj, itf.TranscriptSource), name
        assert str(inspect.signature(obj.transcript)) == "(submission_id: 'str', sha: 'str') -> 'dict'", name


def test_inv6_negative_changed_signature():
    src = ("from __future__ import annotations\nfrom typing import Protocol, runtime_checkable\n"
           "INTERFACE_VERSION = 1\n"
           "@runtime_checkable\nclass DialogProvider(Protocol):\n    def next_question(self, state: dict, extra: int) -> dict | None: ...\n"
           "@runtime_checkable\nclass TranscriptSource(Protocol):\n    def transcript(self, submission_id: str, sha: str) -> dict: ...\n")
    mod = types.ModuleType("fake_itf")
    exec(compile(src, "fake_itf", "exec"), mod.__dict__)
    assert interface_errors(mod), "изменённая сигнатура должна ловиться"
    mod.INTERFACE_VERSION = 2
    assert any("нет снимка" in e for e in interface_errors(mod))


def test_inv6_readme_extension_rule():
    text = (P4 / "README.md").read_text(encoding="utf-8")
    sec = text.split("## Расширение интерфейса")[1]
    assert "только записью DL и сменой `INTERFACE_VERSION`" in sec
