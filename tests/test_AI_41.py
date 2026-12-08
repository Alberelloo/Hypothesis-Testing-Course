"""Тесты AI-41: вопрос 5 разминки П3 (MC-trust-5b) и known_errors ключа П3 (specs/AI-41.md, AI41-INV-1…4).
AI41-INV-5 — существующий slow-тест tests/test_AI_28.py::test_inv4_end_to_end (ожидание берётся из known_errors.toml)."""
import json
import subprocess
import sys
from pathlib import Path

from jsonschema import Draft202012Validator

import ai_bank_helpers as H
import test_AI_05 as T5

ROOT = H.ROOT
sys.path.insert(0, str(ROOT / "ai-track"))
from variants.p3 import make_key as K  # noqa: E402

NAME = "05-p3-trust-clusters.md"
SET = H.set_path(NAME)
SET_REL = str(SET.relative_to(ROOT))
KEYS = sorted((ROOT / "ai-track" / "fixtures" / "variants-p3" / "keys").glob("*/*.json"))
ENTRY = {"field": "yoy_effect", "value_from": "naive_did_effect", "misconception_id": "MC-trust-5b",
         "label": "наивный DiD вместо коррекции на прошлый год"}


def _git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                          check=True).stdout


def _before():
    """Родитель первого коммита «^AI-41:»; до коммита задачи — HEAD."""
    shas = _git("log", "--format=%H", "--grep=^AI-41:", "HEAD").split()
    return f"{shas[-1]}^" if shas else "HEAD"


def _q5():
    S = H.parse_set(SET)
    return S, next(q for q in S["questions"] if q["k"] == 5)


def _prefix_ok(old_lines, new_lines):
    return new_lines[:len(old_lines)] == old_lines


def test_AI41_INV1_structure():
    S, q = _q5()
    assert [x["k"] for x in S["questions"]] == [1, 2, 3, 4, 5]
    assert 3 <= len(S["questions"]) <= 5
    assert q["opt_letters"] == list(H.LETTERS) and q["n_details"] == 1
    assert q["correct"] == "A"
    assert {k: w["id"] for k, w in q["wrong"].items()} == {"B": "MC-trust-5b", "C": "MC-trust-5c", "D": "MC-trust-5d"}
    assert all(w["misconception"] and w["source"] for w in q["wrong"].values())
    assert [H.d3_folder(u) for u in q["where_urls"]] == [H.d3_folder(H.D3_LINK.findall(S["sem_line"])[0])]
    ids = [i for _, i in H.all_ids()]
    assert all(ids.count(f"MC-trust-5{x}") == 1 for x in "bcd")
    v = Draft202012Validator(T5._load("p2-question"))
    doc = next(d for d in T5.question_docs(S) if d["number"] == 5)
    assert not list(v.iter_errors(doc))
    # первые L строк файла (L — на родителе первого коммита AI-41) не изменены; самопроверка — подмена ловится
    old = _git("show", f"{_before()}:{SET_REL}").splitlines()
    new = SET.read_text(encoding="utf-8").splitlines()
    assert len(old) < len(new) and _prefix_ok(old, new)
    assert not _prefix_ok(old, new[:4] + [new[4] + " x"] + new[5:])


def test_AI41_INV2_content():
    _, q = _q5()
    block = q["block"]
    for s in ("параллельност", "год назад", "базовый год", "возврат к среднему", "При случайном выборе"):
        assert s in block, s
    assert "при отборе" in q["wrong"]["B"]["misconception"]
    assert H._number_violations(block) == []
    for rx in (H.R1, H.RB, H.OLD_RE):
        assert not rx.findall(block), rx.pattern
    assert not [s for s in H.FORBIDDEN_SUBSTR if s in block]


def test_AI41_INV3_known_errors_and_fixture_key():
    assert K.load_known_errors() == {"naive_did_as_yoy": ENTRY}
    bank_ids = {i for _, i in H.all_ids()}
    assert ENTRY["misconception_id"] in bank_ids
    assert KEYS
    base = _before()
    for p in KEYS:
        key = json.loads(p.read_text(encoding="utf-8"))
        ref = key["reference"]["naive_did_effect"]
        assert len(ref) == 1
        value = next(iter(ref.values()))["value"]
        assert key["known_errors"] == [{"field": "yoy_effect", "value": value, "misconception_id": "MC-trust-5b",
                                        "label": ENTRY["label"]}]
        old = json.loads(_git("show", f"{base}:{p.relative_to(ROOT)}"))
        assert {k: v for k, v in key.items() if k != "known_errors"} == \
               {k: v for k, v in old.items() if k != "known_errors"}, p.name
