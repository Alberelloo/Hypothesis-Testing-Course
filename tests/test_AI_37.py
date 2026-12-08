"""AI-37: скрипт и протокол замера транскрипции (WER, term recall). Только добавленный тест."""
import ast
import importlib.util
import json
import re
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
AI = ROOT / "ai-track"
FX = AI / "fixtures" / "asr"
SRC = AI / "p4" / "asr_eval.py"
spec = importlib.util.spec_from_file_location("asr_eval", SRC)
ae = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ae)


@pytest.mark.parametrize("ref,hyp,sdi,n", [
    ("а б в г", "а б в г", (0, 0, 0), 4),
    ("а б в г", "а х в г", (1, 0, 0), 4),
    ("а б в г", "а в г", (0, 1, 0), 4),
    ("а б в г", "а б х в г", (0, 0, 1), 4),
    ("а б в г", "", (0, 4, 0), 4),
    ("а б", "а х б у ц", (0, 0, 3), 2),
    ("а б в г", "а б х у", (2, 0, 0), 4),
])
def test_inv1_wer(ref, hyp, sdi, n):
    r = ae.wer(ref, hyp)
    assert (r["S"], r["D"], r["I"], r["N"]) == (*sdi, n)
    assert Fraction(sum(sdi), n) == Fraction(r["S"] + r["D"] + r["I"], r["N"])
    assert r["wer"] == sum(sdi) / n


def test_inv1_edges():
    assert ae.wer("а б", "")["wer"] == 1
    assert ae.wer("а", "б в г")["wer"] > 1
    with pytest.raises(ValueError):
        ae.wer("", "а")
    with pytest.raises(ValueError):
        ae.wer("# только комментарий", "а")
    # перестановка двух слов: 2/N, не 0
    r = ae.wer("а б в г", "а в б г")
    assert r["wer"] == 2 / 4 and r["wer"] != 0


@pytest.mark.parametrize("raw,tokens", [
    ("Кластер, ДАННЫХ!", ["кластер", "данных"]),
    ("Ёлка", ["елка"]),
    ("p = 0,05", ["p", "0.05"]),
    ("рост на 5% — быстро", ["рост", "на", "5", "быстро"]),
    ("«да», p-value", ["да", "p", "value"]),
    ("# комментарий\nтекст", ["текст"]),
    ("версия 3.", ["версия", "3"]),
])
def test_inv2_normalize(raw, tokens):
    assert ae.normalize(raw) == tokens


@pytest.mark.parametrize("a,b", [
    ("Кластер данных", "кластер данных"), ("Ёжик", "ежик"), ("да, нет", "да нет"),
    ("p = 0,05", "p = 0.05"), ("«а» — б", "а б"),
])
def test_inv2_wer_zero(a, b):
    assert ae.wer(a, b)["wer"] == 0


def test_inv2_numbers_words():
    assert ae.wer("5 процентов", "пять процентов")["wer"] > 0


@pytest.fixture(scope="module")
def report(tmp_path_factory):
    out = tmp_path_factory.mktemp("asr") / "report.json"
    subprocess.run([sys.executable, str(SRC), "--manifest", str(FX / "manifest.toml"),
                    "--glossary", str(FX / "glossary.toml"), "--out", str(out)], check=True)
    return json.loads(out.read_text(encoding="utf-8"))


def test_inv3_cli(report):
    A, B = "large-v3+glossary", "large-v3-turbo+glossary"
    rows = report["per_recording"]
    for cfg, pooled, recall in ((A, Fraction(1, 37), 1), (B, Fraction(4, 37), Fraction(5, 6))):
        rs = [r for r in rows if r["config"] == cfg]
        assert sum(r["N"] for r in rs) == 37
        errs = sum(r["S"] + r["D"] + r["I"] for r in rs)
        c = report["per_config"][cfg]
        assert c["wer"] == pytest.approx(errs / 37, abs=1e-15) == pytest.approx(float(pooled), abs=1e-15)
        assert c["wer"] != pytest.approx(sum(r["wer"] for r in rs) / len(rs), abs=1e-6)
        assert c["term_recall"] == pytest.approx(float(recall), abs=1e-15)
        assert c["N"] == 37
    by = {(r["recording"], r["config"]): r for r in rows}
    assert by[("rec1", B)]["wer"] == pytest.approx(2 / 11) and by[("rec2", B)]["wer"] == pytest.approx(2 / 26)
    assert by[("rec2", B)]["term_recall"] == pytest.approx(3 / 4)
    assert by[("rec1", A)]["rtf"] == 0.5 and by[("rec1", B)]["rtf"] == 0.25
    d = {p["recording"]: p["wer_delta_b_minus_a"] for p in report["paired"]}
    assert set(d) == {"rec1", "rec2"}
    assert d["rec1"] == pytest.approx(2 / 11) and d["rec2"] == pytest.approx(1 / 26)
    assert all(r["faster_whisper_version"] and r["model_version"] for r in rows)
    assert "verdict" not in json.dumps(report).lower()


def test_term_recall_edge():
    g = [{"id": "t", "forms": ["доверительный интервал"]}]
    assert ae.term_counts("доверительный интервал и доверительный интервал", "доверительный интервал", g)["term_hit"] == 1
    r = ae.term_counts("ничего", "ничего", g)
    assert r["term_recall"] is None and "term_note" in r


def test_inv4_protocol_and_code():
    t = (AI / "p4" / "asr-protocol.md").read_text(encoding="utf-8")
    for w in ("PPA-16", "PPA-17", "AI-35", "PPA-21", "DL-35", "DL-31", "faster_whisper_version", "model_version"):
        assert w in t
    assert "предлагаем" not in t and "действующ" in t
    tree = ast.parse(SRC.read_text(encoding="utf-8"))
    mods = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            mods.add((n.module or "").split(".")[0])
    assert not mods & {"socket", "urllib", "requests", "http"}
    nums = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant)
            and isinstance(n.value, float)}
    assert nums == set()


def test_inv5_fixtures():
    files = [p for p in FX.rglob("*") if p.is_file()]
    assert files
    for p in files:
        assert p.suffix in {".txt", ".toml"}, p
        first = p.read_text(encoding="utf-8").splitlines()[0]
        assert first.startswith("#") and "СИНТЕТИКА" in first, p
