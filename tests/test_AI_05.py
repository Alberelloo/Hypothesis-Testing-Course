"""Тесты AI-05: контракты (JSON-схемы), пины окружения, pre_pilot.toml и загрузчик (specs/AI-05.md, AI05-INV-1…7)."""
import ast
import importlib.metadata as md
import importlib.util
import json
import re
import tomllib
import warnings
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

import ai_bank_helpers as H

ROOT = Path(__file__).resolve().parents[1]
AI = ROOT / "ai-track"
CONTRACTS = AI / "contracts"
EXAMPLES = CONTRACTS / "examples"
SCHEMAS = ["task", "results", "variant-key", "registry-row", "grader-report", "p4-package", "p4-summary",
           "p4-final", "appeal", "p2-question"]


def _load(name):
    return json.loads((CONTRACTS / f"{name}.schema.json").read_text(encoding="utf-8"))


def _examples(name):
    return sorted((EXAMPLES / name).glob("*.json"))


def _walk(node, path=()):
    """Все (путь, узел) схемы или примера, рекурсивно."""
    yield path, node
    if isinstance(node, dict):
        for k, v in node.items():
            yield from _walk(v, path + (k,))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _walk(v, path + (i,))


def _property_names(schema):
    """Имена свойств (ключи внутри «properties»), рекурсивно."""
    names = set()
    for path, node in _walk(schema):
        if path and path[-1] == "properties" and isinstance(node, dict):
            names |= set(node)
    return names


def _all_keys(doc):
    return {k for _, n in _walk(doc) if isinstance(n, dict) for k in n}


# ---------------------------------------------------------------- AI05-INV-1
def test_inv1_ten_schemas_valid_and_closed():
    files = sorted(p.name for p in CONTRACTS.glob("*.schema.json"))
    assert files == sorted(f"{n}.schema.json" for n in SCHEMAS), files
    for n in SCHEMAS:
        s = _load(n)
        Draft202012Validator.check_schema(s)
        assert s["$schema"] == "https://json-schema.org/draft/2020-12/schema"
        assert s["$id"] == f"urn:hyp-course:ai-track:{n}:v1"
        assert s.get("title") and s.get("description")
        for path, node in _walk(s):
            if isinstance(node, dict) and node.get("type") == "object":
                assert "additionalProperties" in node or "patternProperties" in node, f"{n}: {path}"
                if "properties" in node:
                    assert node.get("additionalProperties") is False, f"{n}: {path}"


def test_inv1_examples_behave_as_named():
    for n in SCHEMAS:
        v = Draft202012Validator(_load(n))
        ex = _examples(n)
        names = [p.name for p in ex]
        assert any(x.startswith("valid-") for x in names) and any(x.startswith("invalid-") for x in names), n
        assert "valid-minimal.json" in names, n
        for p in ex:
            doc = json.loads(p.read_text(encoding="utf-8"))
            assert v.is_valid(doc) == p.name.startswith("valid-"), f"{n}/{p.name}"
            for _, node in _walk(doc):
                if isinstance(node, str):
                    assert not node.startswith("/") and ":\\" not in node, f"{n}/{p.name}: путь {node!r}"
    required = {"task": ["invalid-seed-top", "invalid-truth-nested"],
                "grader-report": ["invalid-final-grade", "invalid-generated-at"],
                "p4-summary": ["invalid-status-final", "invalid-score", "invalid-no-grader-ref", "invalid-empty-model-id",
                               "invalid-summative-no-calibration", "valid-summative-calibrated"],
                "p4-final": ["invalid-no-finalized-by", "invalid-no-finalized-at"],
                "results": ["invalid-reps-without-seed"]}
    for n, lst in required.items():
        have = {p.stem for p in _examples(n)}
        assert set(lst) <= have, (n, set(lst) - have)


def test_inv1_readme_has_table_and_synthetic_note():
    t = (CONTRACTS / "README.md").read_text(encoding="utf-8")
    assert "все примеры синтетические, не ключи и не данные студентов" in t.lower()
    for n in SCHEMAS:
        assert f"| `{n}` |" in t, n
    assert "для полей с эталоном 0 задача обязана указать `abs`" in t


# ---------------------------------------------------------------- AI05-INV-2 (INV-2)
FORBIDDEN_TASK = {"seed", "truth", "reference", "expected"}


def test_inv2_task_has_no_secret_keys():
    assert not (_property_names(_load("task")) & FORBIDDEN_TASK)
    for p in _examples("task"):
        if p.name.startswith("valid-"):
            assert not (_all_keys(json.loads(p.read_text(encoding="utf-8"))) & FORBIDDEN_TASK), p.name


# ---------------------------------------------------------------- AI05-INV-3 (INV-7, INV-10, INV-11, INV-1)
BAD_NAME = re.compile(r"^(grade|final_grade|score|points)$|_at$|(^|_)(time|timestamp|date|path)(_|$)")


def test_inv3_grader_report_has_no_grade_time_path():
    bad = sorted(n for n in _property_names(_load("grader-report")) if BAD_NAME.search(n))
    assert not bad, bad


def _validate(name, doc):
    return Draft202012Validator(_load(name)).is_valid(doc)


def test_inv3_p4_summary_rules():
    base = json.loads((EXAMPLES / "p4-summary" / "valid-minimal.json").read_text(encoding="utf-8"))
    assert _validate("p4-summary", base)
    s = _load("p4-summary")
    assert {"final_grade", "score"}.isdisjoint(_property_names(s))
    assert set(s["required"]) >= {"status", "model_id", "prompt_sha256", "rubric_version", "mode"}
    for key, val in [("status", "final"), ("model_id", ""), ("prompt_sha256", ""), ("rubric_version", ""), ("mode", "x")]:
        assert not _validate("p4-summary", {**base, key: val}), key
    assert not _validate("p4-summary", {**base, "final_grade": 1})
    c = {"quote": "q", "grader_ref": "fields[0].claimed"}
    assert _validate("p4-summary", {**base, "numeric_claims": [c]})
    for ref in ["0.047", "fields[0]", "fields[x].claimed", "fields[0].score"]:
        assert not _validate("p4-summary", {**base, "numeric_claims": [{**c, "grader_ref": ref}]}), ref
    assert not _validate("p4-summary", {**base, "numeric_claims": [{"quote": "q"}]})
    assert not _validate("p4-summary", {**base, "numeric_claims": [{"grader_ref": "fields[0].claimed"}]})
    assert not _validate("p4-summary", {**base, "mode": "summative"})
    cal = {"record_sha256": "c" * 64, "passed": True}
    assert _validate("p4-summary", {**base, "mode": "summative", "calibration": cal})
    assert not _validate("p4-summary", {**base, "mode": "summative", "calibration": {**cal, "passed": False}})


def test_inv3_p4_final_rules():
    base = json.loads((EXAMPLES / "p4-final" / "valid-minimal.json").read_text(encoding="utf-8"))
    s = _load("p4-final")
    assert set(s["required"]) == {"summary_ref", "path", "levels", "overrides", "finalized_by", "finalized_at", "supersedes"}
    for k in s["required"]:
        assert not _validate("p4-final", {x: v for x, v in base.items() if x != k}), k
    assert not _validate("p4-final", {**base, "finalized_by": "Иванов"})
    assert not _validate("p4-final", {**base, "finalized_at": "20.01.2027"})
    assert _validate("p4-final", {**base, "summary_ref": "d" * 64, "supersedes": "e" * 64})


# ---------------------------------------------------------------- AI05-INV-4 (пины)
SPEC_PINS = ["jsonschema", "jsonschema-specifications", "referencing", "rpds-py", "attrs", "numpy", "pandas",
             "python-dateutil", "tzdata", "scipy", "statsmodels", "patsy", "packaging"]


def _pins(path):
    out = {}
    for ln in path.read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if ln and not ln.startswith("#"):
            assert re.fullmatch(r"[A-Za-z0-9._-]+==[^=\s]+", ln), ln
            n, v = ln.split("==")
            out[canonicalize_name(n)] = v
    return out


def _closure(names):
    """Транзитивные зависимости (без extra, маркеры для Python 3.12 / linux) установленных пакетов."""
    env = {"extra": "", "python_version": "3.12", "python_full_version": "3.12.0", "sys_platform": "linux",
           "platform_system": "Linux", "os_name": "posix", "implementation_name": "cpython"}
    seen, todo = {canonicalize_name(n) for n in names}, list(names)
    while todo:
        for r in md.requires(todo.pop()) or []:
            q = Requirement(r)
            if q.marker and not q.marker.evaluate(env):
                continue
            c = canonicalize_name(q.name)
            if c not in seen:
                seen.add(c)
                todo.append(q.name)
    return seen


def test_inv4_requirements_pinned_as_tests_env():
    text = (AI / "requirements.txt").read_text(encoding="utf-8")
    assert text.splitlines()[0] == ("# Окружение грейдера AI-трека: Python 3.12; "
                                    "версии = tests/requirements-tests.txt (ADR 0028)")
    pins, ref = _pins(AI / "requirements.txt"), _pins(ROOT / "tests" / "requirements-tests.txt")
    for n, v in pins.items():
        assert ref.get(n) == v, f"{n}: {v} != {ref.get(n)}"
    spec = {canonicalize_name(n) for n in SPEC_PINS}
    assert spec <= set(pins), spec - set(pins)
    # лишние пакеты — только транзитивные зависимости пакетов спеки, и все они закреплены
    clo = _closure(SPEC_PINS)
    assert clo <= set(pins), clo - set(pins)
    assert set(pins) <= clo, set(pins) - clo


# ---------------------------------------------------------------- AI05-INV-5 (PPA, DL-07)
TOML = AI / "config" / "pre_pilot.toml"
EXPECTED = {
    "ppa_01": {"value": 0.70}, "ppa_02": {"value": 10}, "ppa_03": {"value": 0.70},
    "ppa_04": {"value": 10000, "seed": 20261208},
    "ppa_05": {"value": 30, "unit": "days", "extend_to_appeal_close": True},
    "ppa_06": {"value": 180, "unit": "days"}, "ppa_07": {"value": 365, "unit": "days"},
    "ppa_08": {"value": 7, "unit": "days"}, "ppa_09": {"value": 1e-6, "kind": "rel"}, "ppa_10": {"k": 4},
    "ppa_11": {"value": 120, "unit": "s"},
    "ppa_12": {"min": 10, "max": 12, "unit": "min", "where": "1. Дизайн и анализ экспериментов/bank/index.md"},
    "ppa_13": {"warmup": [10, 12], "setup": [5, 8], "groups": [40, 45], "defense": [18, 21], "submit": [3, 4],
               "total_max": 90, "unit": "min"},
    "ppa_14": {"value": 10, "unit": "min"}, "ppa_15": {"stream_usd": 160, "work_usd": 1.3},
    "ppa_16": {"model": "large-v3", "fallback": "large-v3-turbo", "glossary_path": "", "channels": 2},
    "ppa_17": {"value": 12, "min": 10, "max": 15, "unit": "min"},
    "ppa_18": {"provider": "manual", "dialog": "", "analyst": ""}, "ppa_19": {"value": 0},
    "ppa_20": {"value": 15, "min": 10, "unit": "min", "semantics": "planning_upper_bound"},
}
SECTIONS = {f"ppa_{i:02d}" for i in range(1, 21)}  # заморожены: значения PPA-01…20 (EXPECTED)
# Точечные проверки новых допущений (DL-35, AI-05b); значения PPA-01…20 выше не меняются.
EXPECTED_NEW = {
    "ppa_21": {"wer_delta_max": 0.02, "term_recall_min": 0.90},
    "ppa_22": {"value": 14, "unit": "days"},
    "ppa_23": {"value": 1200, "unit": "tokens", "task": "AI-18"},
}
HEADER = ("# Реестр: docs/design/pre-pilot-assumptions.md (ветка feat/ai-redesign). "
          "Правка значения = одна строка здесь + строка «История» в реестре.")


def ppa_errors(text):
    """Список нарушений конфига: секции, значения, маркеры, бюджет ppa_13.

    PPA-01…20 заморожены; новые секции (DL-35) — только номером подряд, с маркером и unit/task.
    """
    errs, cfg = [], tomllib.loads(text)
    nums = sorted(int(k.split("_")[1]) for k in cfg if re.fullmatch(r"ppa_\d\d", k))
    if nums != list(range(1, len(nums) + 1)) or len(nums) < 20 or set(cfg) != {f"ppa_{n:02d}" for n in nums}:
        errs.append(f"секции: нет {sorted(SECTIONS - set(cfg))}, номера {nums} не подряд или лишние ключи")
    allowed = {f"ppa_{n:02d}" for n in nums}
    for k, v in EXPECTED.items():
        if k in cfg and cfg[k] != v:
            errs.append(f"{k}: {cfg[k]} != {v}")
    for k, v in EXPECTED_NEW.items():
        if k in cfg and cfg[k] != v and not (set(v) <= set(cfg[k]) and all(cfg[k][a] == b for a, b in v.items())):
            errs.append(f"{k}: {cfg[k]} != {v}")
    for k in sorted(allowed - SECTIONS):
        if k in cfg and not ({"unit", "task"} & set(cfg[k])):
            errs.append(f"{k}: нет unit/task")
    lines = text.splitlines()
    if not lines or lines[0] != HEADER:
        errs.append("шапка")
    for k in sorted(allowed):
        n = k.split("_")[1]
        idx = [i for i, ln in enumerate(lines) if ln.strip() == f"[{k}]"]
        if len(idx) != 1 or idx[0] == 0 or not re.match(rf"# PPA-{n}: предпилотное допущение — \S", lines[idx[0] - 1]):
            errs.append(f"{k}: нет маркера PPA-{n} перед секцией")
    if "ppa_13" in cfg:
        c = cfg["ppa_13"]
        st = ["warmup", "setup", "groups", "defense", "submit"]
        if sum(c[s][0] for s in st) != 76 or sum(c[s][1] for s in st) != 90 or sum(c[s][1] for s in st) > c["total_max"]:
            errs.append("ppa_13: суммы этапов")
    return errs


def test_inv5_pre_pilot_toml():
    assert ppa_errors(TOML.read_text(encoding="utf-8")) == []
    cfg = tomllib.loads(TOML.read_text(encoding="utf-8"))
    assert cfg["ppa_20"]["semantics"] == "planning_upper_bound" and cfg["ppa_20"]["min"] < cfg["ppa_20"]["value"]
    reg = ROOT / "docs" / "design" / "pre-pilot-assumptions.md"
    if reg.is_file():
        ids = set(re.findall(r"(?m)^\| PPA-(\d\d) \|", reg.read_text(encoding="utf-8")))
        assert {f"ppa_{i}" for i in ids} == {k for k in cfg if re.fullmatch(r"ppa_\d\d", k)}


def test_inv5_selfcheck_missing_section_detected(tmp_path):
    text = TOML.read_text(encoding="utf-8")
    cut = text.split("# PPA-20:")[0]
    p = tmp_path / "pre_pilot.toml"
    p.write_text(cut, encoding="utf-8")
    assert any("ppa_20" in e for e in ppa_errors(p.read_text(encoding="utf-8")))
    bad = text.replace("# PPA-09: предпилотное допущение — ложные отказы на верных сдачах (разные ОС/версии)\n", "")
    assert any("PPA-09" in e for e in ppa_errors(bad))


def _loader():
    spec = importlib.util.spec_from_file_location("pre_pilot_under_test", AI / "config" / "pre_pilot.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_inv5_loader(tmp_path):
    m = _loader()
    cfg = m.load()
    assert SECTIONS <= set(cfg) and set(EXPECTED_NEW) <= set(cfg) and len(cfg) == 23
    with pytest.warns(UserWarning, match="глоссарий не задан") as rec:
        assert m.glossary_path(cfg) is None
    assert len(rec) == 1
    p = tmp_path / "pre_pilot.toml"
    p.write_text(TOML.read_text(encoding="utf-8").replace('glossary_path = ""', 'glossary_path = "g.txt"'),
                 encoding="utf-8")
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert m.glossary_path(m.load(p)) == "g.txt"


# ---------------------------------------------------------------- AI05-INV-6 (нет хардкода калибровки)
CALIB = {0.7, 1e-6, 10000, 120, 160, 1.3, 180, 365, 20261208}


def calib_literals(path):
    tree = ast.parse(Path(path).read_text(encoding="utf-8"))
    return [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant)
            and isinstance(n.value, (int, float)) and not isinstance(n.value, bool) and n.value in CALIB]


def _scan_files(root):
    cfg = Path(root) / "config"
    return [p for p in Path(root).rglob("*.py") if cfg not in p.parents]


def test_inv6_no_hardcoded_calibration(capsys):
    files = _scan_files(AI)
    for p in files:
        assert calib_literals(p) == [], f"{p}: {calib_literals(p)}"
    print(f"AI05-INV-6: просмотрено .py файлов: {len(files)}")


def test_inv6_selfcheck(tmp_path):
    f = tmp_path / "x.py"
    f.write_text("x = 0.7\n", encoding="utf-8")
    assert calib_literals(f) == [0.7]
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "c.py").write_text("y = 10000\n", encoding="utf-8")
    assert _scan_files(tmp_path) == [f]


# ---------------------------------------------------------------- AI05-INV-7 (P2-контракт)
def question_docs(S):
    out = []
    for q in S["questions"]:
        wrong = []
        for letter, w in sorted(q["wrong"].items()):
            d = {"letter": letter, "misconception": w["misconception"], "source": w["source"]}
            if w["id"]:
                d["misconception_id"] = w["id"]
            wrong.append(d)
        out.append({"set": S["name"], "seminar": S["seminar"], "number": q["k"], "options": q["opts"],
                    "correct": q["correct"], "wrong": wrong, "where": q["where_urls"]})
    return out


def test_inv7_bank_questions_valid_and_ids_unique():
    v = Draft202012Validator(_load("p2-question"))
    ids, sets = [], H.bank_sets()
    assert sets
    for name in sets:
        for doc in question_docs(H.parse_set(H.set_path(name))):
            errs = [e.message for e in v.iter_errors(doc)]
            assert not errs, f"{name} вопрос {doc['number']}: {errs[:2]}"
            if name.startswith(("05a", "05b")):
                assert all("misconception_id" in w for w in doc["wrong"]), f"{name} вопрос {doc['number']}"
            ids += [w["misconception_id"] for w in doc["wrong"] if "misconception_id" in w]
    assert len(ids) == len(set(ids)), sorted({i for i in ids if ids.count(i) > 1})
