"""Тесты AI-31: кейс P1 на П4, вторая пара (specs/AI-31.md, AI31-INV-1…6).

Вариант — фикстура AI-30 `ai-track/fixtures/variants-p4/` (энтропия публична; CSV не хранится и восстанавливается
`generate(seed)` генератора П4 по зерну ключа со сверкой sha256 с `manifest.json`). Решения — фикстура
`ai-track/fixtures/cases/p4-group/` (DL-23). Сеть, агенты и модели не вызываются.
"""
import ast
import copy
import hashlib
import importlib.util
import json
import os
import re
import runpy
import shutil
import socket
import subprocess
import sys
import time
import tomllib
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parent
ROOT = TESTS.parent
AI = ROOT / "ai-track"
sys.path.insert(0, str(AI))
from cases import common  # noqa: E402
from grader import compare, contracts  # noqa: E402
from variants.p4 import build as B  # noqa: E402
from variants.p4 import make_key as K  # noqa: E402

import later_edits as le  # noqa: E402  (ENV-25b: записи поздних правок)

BASE = "d74dd70"
P4_DIR = B.course_dir()
P4 = P4_DIR.relative_to(ROOT).as_posix()
NB = json.loads((P4_DIR / "practice.ipynb").read_text(encoding="utf-8"))
GENERATOR = P4_DIR / "data" / "generate_data.py"
CASE = AI / "cases" / "p4-group"
FIX = AI / "fixtures" / "variants-p4"
SOL = AI / "fixtures" / "cases" / "p4-group"
KNOWN_ERRORS = AI / "variants" / "p4" / "known_errors.toml"
KEYS = sorted((FIX / "keys").glob("*/*.json"))
TEMPLATE = json.loads((CASE / "task.template.json").read_text(encoding="utf-8"))
TASK_MD = (CASE / "task.md").read_text(encoding="utf-8")
TEACHER = (CASE / "teacher.md").read_text(encoding="utf-8")
RUBRIC = tomllib.loads((CASE / "rubric.toml").read_text(encoding="utf-8"))
CASE_FIELDS = ["stop_day_gst", "msprt_conv_first_day", "conv_diff_stop", "conv_radius_stop", "rev_diff_d28",
               "rev_radius_d28", "cancel_diff_d28", "cancel_radius_d28", "harm_day", "ni_upper_min",
               "ni_upper_min_day", "cohort_w1_effect", "cohort_w4_effect"]
INT_FIELDS = {"stop_day_gst", "msprt_conv_first_day", "harm_day", "ni_upper_min_day"}
UNIT_DAY = "день теста (номер, как first_day ноутбука)"
UNIT_SHARE = "разность долей"            # как в ключе AI-30 (решение формана 2, п. 1)
UNIT_REV = "₽ на пользователя (выручка с порогом CAP)"
LEGEND_ID = "cell-003"                    # легенда П4 (markdown): источник δ и правила NI (решение формана 2, п. 4)
HONEST = "варианты различаются реализацией случайности; принятые варианты условны на отбор (DL-17, DL-19)"
FIXTURE_README_LINE = "ФИКСТУРА — эталонное решение для теста кейса, не раздаётся студентам."
BREAK_ID = "b15-session-break"
CELL_RE = re.compile(r"`(cell-\d{3}|[a-z0-9]+-[a-z0-9-]+)`")
NUM_RE = re.compile(r"(?<![\w.,])\d+(?:\.\d+)?(?![\w]|\.\d)")
THOUSANDS = re.compile(r"(?<=\d)[,_   ](?=\d{3}(?!\d))")


def key_of(path):
    return json.loads(path.read_text(encoding="utf-8"))


def manifest(variant_id):
    return json.loads((FIX / "data" / variant_id / "manifest.json").read_text(encoding="utf-8"))


def sha256_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def cells_by_id():
    return {c.get("id"): c for c in NB["cells"]}


def first_pair_code_ids():
    out = []
    for c in NB["cells"]:
        if c.get("id") == BREAK_ID:
            return out
        if c["cell_type"] == "code":
            out.append(c.get("id"))
    raise AssertionError("в ноутбуке П4 нет ячейки «Конец первой пары»")


def case_copy(tmp_path):
    dst = tmp_path / CASE.name
    shutil.copytree(CASE, dst)
    return dst


# ---------------------------------------------------------------- AI31-INV-1
@pytest.mark.parametrize("key_path", KEYS, ids=[p.stem for p in KEYS])
def test_inv1_make_task_valid_and_key_fits(key_path):
    """Критерий 1: make_task на варианте фикстуры AI-30 валиден, check_key == [], поля ⊆ reference."""
    key = key_of(key_path)
    vid = key["variant_id"]
    task = common.make_task(CASE, vid, manifest(vid))
    assert list(contracts.validator("task").iter_errors(task)) == []
    assert task["task_id"] == key["task_id"] == K.TASK_ID and task["variant_id"] == vid
    assert task["data"] == manifest(vid)
    assert compare.check_key(task, key) == []
    names = [f["name"] for f in task["fields"]]
    assert names == CASE_FIELDS and set(names) <= set(key["reference"])
    methods = {f["name"]: f["allowed_methods"] for f in K.task_fields()}
    for f in task["fields"]:
        assert f["allowed_methods"] == methods[f["name"]] == list(key["reference"][f["name"]]), f["name"]
        assert "mc" not in f, f["name"]
        unit = (UNIT_DAY if f["name"] in INT_FIELDS else UNIT_REV if f["name"].startswith("rev_") else UNIT_SHARE)
        assert f["unit"] == unit, f["name"]
        assert re.search(r"(cell-\d{3}|q06-p4-[a-z-]+)", f["description"]), f["name"]
    assert not any(n.startswith("cancel_p1_") for n in names)
    for f in task["fields"]:
        if f["name"].startswith("rev_"):
            assert "₽" in f["unit"] and "у.е." not in f["unit"], f["name"]
        key_unit = next(x["unit"] for x in K.task_fields() if x["name"] == f["name"])
        assert f["unit"].startswith(key_unit), (f["name"], key_unit)     # единица — по ключу AI-30
    print(key_path.stem, "check_key: []; полей:", len(names))


def test_inv1_descriptions_name_existing_cells():
    """`description` называет функцию ноутбука и id ячейки, где она определена: id существуют и это code-ячейки."""
    cells = cells_by_id()
    for f in TEMPLATE["fields"]:
        ids = set(re.findall(r"cell-\d{3}|q06-p4-[a-z-]+", f["description"]))
        assert ids, f["name"]
        for cid in ids:
            assert cells[cid]["cell_type"] == "code", (f["name"], cid)


# ---------------------------------------------------------------- AI31-INV-2
def test_inv2_case_errors_empty():
    """Критерий 2."""
    assert common.case_errors(CASE) == []


def test_inv2_contents():
    assert TEMPLATE["task_id"] == "p4-group-sequential" and TEMPLATE["contract_version"] == 1
    assert "variant_id" not in TEMPLATE and "data" not in TEMPLATE
    assert len(TEMPLATE["required_checks"]) == 6
    assert common.checklist(TASK_MD) == TEMPLATE["required_checks"]
    assert set(common.tolerance_table(TEACHER).values()) == {"замкнутая форма"}
    assert list(common.tolerance_table(TEACHER)) == CASE_FIELDS
    honest = common.section(TEACHER, "Честное ограничение варианта")
    assert honest is not None and HONEST in honest and "D1.2" in honest
    assert common.HONEST_PHRASES["p4-group"] == HONEST
    for name in ("Допуски по полям", "План пары", "Таблица полей → ячейка ноутбука", "Что берётся без изменения",
                 "Разбор после дедлайна", "Как готовить вариант"):
        assert common.section(TEACHER, name) is not None, name
    assert "мост от первой пары" in common.section(TEACHER, "План пары")
    assert "только для принятых вариантов" in TEACHER.replace("**", "") or "**для принятых вариантов**" in TEACHER
    assert "n_paths = 10⁶" in TASK_MD and "n_paths = 10⁶" in TEACHER
    crit = RUBRIC["criteria"]
    assert RUBRIC["version"] == "p4-group-rubric-v1"
    assert [c["id"] for c in crit] == ["p4g-peeking", "p4g-honest", "p4g-novelty", "p4g-guardrail", "p4g-verify"]
    assert [c["id"] for c in crit if c["key"] is True] == ["p4g-peeking"]
    schema = json.loads((CASE / "results.case.schema.json").read_text(encoding="utf-8"))
    dec = schema["properties"]["decisions"]["properties"]
    assert dec["rollout"]["enum"] == ["yes", "no", "extend"]
    assert dec["primary_metric_verdict"]["enum"] == ["effect_shown", "not_shown"]
    assert dec["cancel_ni"]["enum"] == ["shown", "not_shown"]
    assert schema["properties"]["values"]["required"] == CASE_FIELDS
    for f in TEMPLATE["fields"]:
        assert schema["properties"]["values"]["properties"][f["name"]]["properties"]["method"]["const"] == \
            f["allowed_methods"][0]
    known = tomllib.loads(KNOWN_ERRORS.read_text(encoding="utf-8"))
    debrief = common.section(TEACHER, "Разбор после дедлайна")
    for e in known.values():
        assert e["misconception_id"] in debrief and f"`{e['field']}`" in debrief


def test_inv2_detector(tmp_path):
    case = case_copy(tmp_path)
    t = (case / "teacher.md").read_text(encoding="utf-8")
    (case / "teacher.md").write_text(t.replace("принятые варианты условны на отбор (DL-17", "(DL-17"),
                                     encoding="utf-8")
    assert any("Честное ограничение" in e for e in common.case_errors(case))
    (case / "teacher.md").write_text(t.replace("| `harm_day` | замкнутая форма |", "| `harm_day` | Монте-Карло |"),
                                     encoding="utf-8")
    assert any("harm_day" in e for e in common.case_errors(case))


ONE_DAY = re.compile(r"(?:один|одном)\s+(?:выбранн\w+\s+)?дн?е?н?ь?\w*|выбранн\w+\s+(?:подглядыванием\s+)?д\w+")


def ni_wording_errors(texts):
    """Решение формана 2, п. 2: проверка NI «в один выбранный день» — ошибка только у обычного интервала/p;
    по доверительной последовательности она законна. Фраза о выбранном дне без «обычн» в той же строке — дефект."""
    return [t for t in texts if ONE_DAY.search(t) and "обычн" not in t]


def test_inv2_ni_wording():
    texts = list(TEMPLATE["required_checks"]) + common.checklist(TASK_MD)
    texts += [c[lv] for c in RUBRIC["criteria"] for lv in common.LEVELS]
    assert ni_wording_errors(texts) == []
    c5 = TEMPLATE["required_checks"][4]
    assert "доверительной последовательности" in c5 and "обычн" in c5 and "α = 0.10" in c5
    g = {c["id"]: c for c in RUBRIC["criteria"]}
    assert "обычн" in g["p4g-guardrail"]["level_1"] and "последовательност" in g["p4g-guardrail"]["level_2"]
    assert "повторный интервал GST" in g["p4g-honest"]["level_2"]
    debrief = common.section(TEACHER, "Разбор после дедлайна")
    assert "одновременное" in debrief and "«лучший день»" in debrief
    for bad in ("Отмены — non-inferiority по всем дням лога, а не в один выбранный день",
                "non-inferiority — по одному выбранному дню"):
        assert ni_wording_errors([bad]), bad
    assert not ni_wording_errors(["а не по обычному интервалу на дне, выбранном подглядыванием"])


# ---------------------------------------------------------------- AI31-INV-3
def _out_text(cell):
    parts = []
    for o in cell.get("outputs", []):
        t = o.get("text") if "text" in o else o.get("data", {}).get("text/plain", "")
        parts.append(t if isinstance(t, str) else "".join(t))
    return "".join(parts)


def _norm(text):
    return THOUSANDS.sub("", text)


def plan_constant_values():
    """Значения констант плана в том виде, в каком их печатает ноутбук П4: литералы cell-004 (у ячейки нет
    вывода), τ (печать cell-030), N_MAX (cell-026), CAP (cell-037), ALPHA_PRIMARY (cell-016), NI_MARGIN
    (q06-p4-ni-min, в п.п. и долей из исходника)."""
    cells = cells_by_id()
    out = set()
    tree = ast.parse("".join(cells["cell-004"]["source"]))
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant):
            v = node.value.value
            out.add(str(v))
            seg = ast.get_source_segment("".join(cells["cell-004"]["source"]), node.value)
            out.add(seg.replace("_", ""))
    for line in "".join(cells["cell-004"]["source"]).splitlines():
        m = re.search(r"#\s*\+?([\d.]+)\s*п\.п\.", line)
        if m:
            out.add(m.group(1))
    patterns = [("cell-030", r"tau по формуле: ([\d.]+)"), ("cell-030", r"численный минимум ширины: ([\d.]+)"),
                ("cell-026", r"Nmax = ([\d,]+)"), ("cell-037", r"С порогом ([\d,]+) ₽"),
                ("cell-016", r"при цели ([\d.]+)"), ("q06-p4-ni-min", r"граница NI ([\d.]+) п\.п\.")]
    for cid, pat in patterns:
        m = re.search(pat, _out_text(cells[cid]))
        assert m, (cid, pat)
        out.add(_norm(m.group(1)))
    m = re.search(r"NI_MARGIN = ([\d.]+)", "".join(cells["q06-p4-ni-min"]["source"]))
    assert m
    out.add(m.group(1))
    return out


def constants_in(text):
    return sorted(set(NUM_RE.findall(_norm(text))) & plan_constant_values())


def test_inv3_cell_refs_exist_and_code():
    """Критерий 3: ссылки на ячейки в task.md/teacher.md существуют в practice.ipynb П4 и имеют тип code."""
    cells = cells_by_id()
    n = 0
    for name, text in (("task.md", TASK_MD), ("teacher.md", TEACHER)):
        refs = set(re.findall(r"cell-\d{3}", text)) | {m for m in CELL_RE.findall(text) if m in cells}
        refs |= set(re.findall(r"q06-p4-[a-z-]+[a-z]", text))
        assert refs, name
        for cid in sorted(refs):
            assert cid in cells, (name, cid)
            if name == "teacher.md" and cid == LEGEND_ID:
                continue                  # исключение решения формана 2, п. 4 — проверяется ниже
            assert cells[cid]["cell_type"] == "code", (name, cid)
            n += 1
    assert LEGEND_ID not in TASK_MD
    order = [c.get("id") for c in NB["cells"]]
    assert cells[LEGEND_ID]["cell_type"] == "markdown" and order.index(LEGEND_ID) < order.index(BREAK_ID)
    assert "Non-inferiority" in "".join(cells[LEGEND_ID]["source"])
    bridge_note = common.section(TEACHER, "Что берётся без изменения")
    assert LEGEND_ID in bridge_note and LEGEND_ID not in "".join(r[1] for r in common.table_rows(bridge_note))
    print("AI31-INV-3: ссылок на code-ячейки:", n)


def test_inv3_no_plan_constants_in_task_md():
    vals = plan_constant_values()
    assert {"0.05", "0.005", "3000", "14", "42000", "196000", "0.2", "0.002", "0.025"} <= vals, vals
    assert constants_in(TASK_MD) == []
    for bad in ("MDE = 0.005", "N_DAY = 3 000", "N_MAX 42,000", "CAP = 196 000 ₽", "NI_MARGIN = 0.2 п.п.",
                "PLAN_DAYS = 14", "τ = 0.00474"):
        assert constants_in(bad), bad
    print("константы плана:", sorted(vals))


# ---------------------------------------------------------------- AI31-INV-4
CHILD = (
    "import runpy, socket, sys\n"
    "class _NoSocket:\n"
    "    def __init__(self, *a, **k):\n"
    "        raise RuntimeError('сеть в процессе грейдера запрещена тестом AI-31')\n"
    "socket.socket = _NoSocket\n"
    "sys.argv = ['grader'] + sys.argv[1:]\n"
    "runpy.run_module('grader', run_name='__main__', alter_sys=True)\n"
)


class _NoSocket:
    def __init__(self, *a, **k):
        raise RuntimeError("сеть в процессе pytest запрещена тестом AI-31")


def load_solution(kind):
    spec = importlib.util.spec_from_file_location(f"_p4sol_{kind.replace('-', '_')}", SOL / kind / "src" / "solution.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def write_variant_csv(dest_dir, key):
    """CSV варианта фикстуры: generate(seed ключа) генератора П4 (как `Session.namespace` сборки AI-30)."""
    gen = runpy.run_path(str(GENERATOR))
    df = gen["generate"](key["generator"]["seed"])
    (dest_dir / "data").mkdir(parents=True, exist_ok=True)
    path = dest_dir / "data" / B.CSV_NAME
    df.to_csv(path, index=False)
    return df


def build(tmp, key, kind, csv_path):
    vid = key["variant_id"]
    task = common.make_task(CASE, vid, manifest(vid))
    var, sub = tmp / f"var-{kind}", tmp / f"sub-{kind}"
    for d in (var, sub):
        (d / "data").mkdir(parents=True)
        shutil.copy(csv_path, d / "data" / B.CSV_NAME)
        for e in task["data"]:
            assert sha256_file(d / e["path"]) == e["sha256"], e["path"]
        (d / "task.json").write_text(json.dumps(task, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    shutil.copytree(SOL / kind / "src", sub / "src", ignore=shutil.ignore_patterns("__pycache__"))
    p = subprocess.run([sys.executable, "src/solution.py"], cwd=sub, capture_output=True, text=True,
                       stdin=subprocess.DEVNULL)
    assert p.returncode == 0, p.stderr[-2000:]
    return var, sub


def grade(tmp, key_path, kind, csv_path):
    key = key_of(key_path)
    var, sub = build(tmp, key, kind, csv_path)
    out = tmp / f"out-{kind}"
    args = ["--submission", str(sub), "--variant", str(var), "--key", str(key_path),
            "--repo-id", f"r-ai31{kind.replace('-', '')}", "--sha", "0" * 40, "--transport", "manual",
            "--out", str(out)]
    p = subprocess.run([sys.executable, "-c", CHILD, *args], cwd=AI, capture_output=True, text=True,
                       stdin=subprocess.DEVNULL)
    assert p.returncode == 0, p.stderr[-2000:]
    return p.stdout, json.loads((out / "report.full.json").read_text(encoding="utf-8"))


def expected_misconception(field):
    with open(KNOWN_ERRORS, "rb") as f:
        entries = [e for e in tomllib.load(f).values() if e["field"] == field]
    return entries[0]["misconception_id"] if entries else None


@pytest.mark.slow
@pytest.mark.parametrize("key_path", KEYS, ids=[p.stem for p in KEYS])
def test_inv4_end_to_end(tmp_path, monkeypatch, key_path):
    """Критерий 4: CSV варианта восстановлен генератором и сверен по sha256; эталонное решение → all_passed;
    обычный ДИ на день остановки в ni_upper_min → fail с ID из known_errors.toml. Сокет подменён; решение сверено
    с ключом и с исполнением ячеек ноутбука на том же CSV (дрейф копии функций)."""
    key = key_of(key_path)
    vid = key["variant_id"]
    t0 = time.monotonic()
    df = write_variant_csv(tmp_path / "gen", key)
    csv_path = tmp_path / "gen" / "data" / B.CSV_NAME
    (entry,) = manifest(vid)
    assert sha256_file(csv_path) == entry["sha256"] and len(df) == entry["rows"]
    monkeypatch.setattr(socket, "socket", _NoSocket)
    # исполнение ячеек ноутбука (cells.toml AI-30) на том же CSV — против копии функций в решении
    session = B.Session(tmp_path / "nb")
    ns, _ = session.namespace(df)
    session.run_data(session.cells["data"], ns)
    nb_ref = K.reference_values(ns)
    t1 = time.monotonic()
    sol = load_solution("correct").run(csv_path.parent)
    for name in CASE_FIELDS:
        (ref,) = key["reference"][name].values()
        assert sol["values"][name]["value"] == nb_ref[name][1] == ref["value"], name
    t2 = time.monotonic()
    stdout, rep = grade(tmp_path, key_path, "correct", csv_path)
    assert stdout == "report: all_passed\n"
    assert rep["summary"]["status"] == "all_passed"
    t3 = time.monotonic()
    stdout, rep = grade(tmp_path, key_path, "naive-ni", csv_path)
    f = {x["field"]: x for x in rep["fields"]}
    assert f["ni_upper_min"]["correctness"] == "fail"
    expected = expected_misconception("ni_upper_min")
    assert expected == "MC-sequential-1a"
    assert f["ni_upper_min"].get("misconception_id") == expected
    assert [n for n, x in f.items() if x["correctness"] != "ok"] == ["ni_upper_min"]
    assert rep["summary"]["status"] != "all_passed"
    t4 = time.monotonic()
    print(f"AI31-INV-4 {vid}: CSV + ноутбук {t1 - t0:.1f} с, решение {t2 - t1:.1f} с, correct {t3 - t2:.1f} с, "
          f"naive-ni {t4 - t3:.1f} с; misconception_id ni_upper_min = {f['ni_upper_min'].get('misconception_id')}")


# ---------------------------------------------------------------- AI31-INV-5
def _git(*args):
    p = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT, capture_output=True)
    assert p.returncode == 0, p.stderr.decode("utf-8", "replace")
    return p.stdout


# ENV-25b: П4 перевыполнена блоком ENV-09e-p4 (3ea4960, ADR 0036 D7/D8) в закреплённом окружении — practice.ipynb
# отличается от базы только outputs/execution_count code-ячеек и строкой SEED в первой code-ячейке. Запись «файл -> задача»
# (tests/later_edits.py): ноутбук строго равен версии самого позднего коммита ENV-09e; README.md записи не имеет и строго
# равен базе. Защита записи — test_inv5_p4_env09_layer_is_outputs_seed_only_and_live; подмены в памяти —
# test_inv5_p4_detector_mutations_are_red.
# ENV-63c: позже базу П4 меняли ещё ENV-37c (practice.ipynb — единая схема данных practice-data/1, что именно — держит
# слой PINNED_EDITS_37C["П4"] в test_AI_core_untouched.py) и ENV-60 (README.md): цепочка записей, как для П3 в test_AI_28.
P4_FILES = (f"{P4}/practice.ipynb", f"{P4}/README.md")
P4_LATER_EDITS = {f"{P4}/practice.ipynb": ("ENV-09e", "ENV-37c"), f"{P4}/README.md": "ENV-60"}
LATER_FROM = os.environ.get("AI31_LATER_FROM", "HEAD")


def test_inv5_p4_untouched():
    errs = le.untouched_errors(BASE, P4_FILES, P4_LATER_EDITS, LATER_FROM)
    assert not errs, "\n".join(errs)


def test_inv5_p4_env09_layer_is_outputs_seed_only_and_live():
    """ENV-25b (защита записи P4_LATER_EDITS): коммит ENV-09e-p4 меняет П4 относительно своего родителя только
    outputs/execution_count code-ячеек и одной строкой SEED в первой code-ячейке (вторая строка SEED, SEED вне первой
    code-ячейки, слово в markdown, metadata, состав и порядок ячеек — красные); после базы ноутбук не трогали задачи вне
    записи; запись живая: outputs реально перенесены, а на родителе коммита слоя INV-5 красная."""
    nb_rel = P4_FILES[0]
    named = le.named_commits(nb_rel, BASE, "ENV-09e", LATER_FROM)
    assert named, "нет коммита ENV-09e, меняющего practice.ipynb П4 позже базы (достижимого из AI31_LATER_FROM)"
    assert le.foreign_commits(nb_rel, BASE, P4_LATER_EDITS[nb_rel], LATER_FROM) == []
    sha = named[0][0]
    before, after = (json.loads(le.rev_text(r, nb_rel)) for r in (f"{sha}^", sha))
    assert le.layer_violations(before, after) == []
    code_b = [c for c in before["cells"] if c.get("cell_type") == "code"]
    has_seed = any(le.SEED_LINE.fullmatch(ln) for c in code_b for ln in le.src(c).splitlines())
    assert not has_seed and le.seed_only_source(le.by_id(before, code_b[0]["id"]), le.by_id(after, code_b[0]["id"])), \
        "строка SEED не добавлена в первую code-ячейку (ожидалось по specs/ENV-09, блок e)"
    moved = le.moved_outputs(before, after)
    print(f"\nENV-09e-p4 {sha[:9]}: outputs перенесены в {len(moved)} code-ячейках из {len(code_b)}")
    assert len(moved) >= 10, f"запись мертва: outputs перенесены лишь в {moved}"
    code = [c.get("id") for c in after["cells"] if c["cell_type"] == "code"]
    other, md = code[1], next(c.get("id") for c in after["cells"] if c["cell_type"] == "markdown")

    def run(fn):
        bad = copy.deepcopy(after)
        fn(bad)
        return le.layer_violations(before, bad)

    def add(nb, cid, line):
        le.by_id(nb, cid)["source"] = le.src(le.by_id(nb, cid)) + line

    cases = [
        (lambda nb: add(nb, code[0], "\nx = 1\n"), code[0]),
        (lambda nb: add(nb, code[0], "\nSEED = 2027\n"), code[0]),      # вторая строка SEED
        (lambda nb: add(nb, other, "\nSEED = 2027\n"), other),          # SEED вне первой code-ячейки
        (lambda nb: add(nb, other, "\nx = 1\n"), other),
        (lambda nb: add(nb, md, "\nновое слово\n"), md),
        (lambda nb: le.by_id(nb, other).setdefault("metadata", {}).__setitem__("env25b", True), other),
    ]
    for fn, cid in cases:
        errs = run(fn)
        assert len(errs) == 1 and errs[0].startswith(f"{cid}:"), (cid, errs)
    assert run(lambda nb: nb["cells"].pop()) and run(lambda nb: nb.__setitem__("metadata", {}))
    parent = le.git("rev-parse", f"{sha}^").decode().strip()
    errs = le.untouched_errors(BASE, P4_FILES, P4_LATER_EDITS, parent)
    assert sorted(e.split(":")[0] for e in errs) == sorted(P4_FILES), errs
    assert all("санкционированной записи нет" in e for e in errs), errs


def test_inv5_p4_detector_mutations_are_red():
    """ENV-25b (детекторы INV-5): без подмены — норма; слово в source markdown-ячейки ноутбука, правка README.md и
    подмена ноутбука версией базы — красные и называют ровно этот файл. ENV-63c: README.md после базы менял ENV-60,
    поэтому правка README сверх версии коммита записи даёт «≠ версии коммита»."""
    assert le.untouched_errors(BASE, P4_FILES, P4_LATER_EDITS, LATER_FROM) == []
    nb_rel, rd_rel = P4_FILES
    nb = json.loads(le.tree_text(nb_rel))
    md = next(c for c in nb["cells"] if c["cell_type"] == "markdown")
    md["source"] = le.src(md) + "\nновое слово\n"
    e1 = le.untouched_errors(BASE, P4_FILES, P4_LATER_EDITS, LATER_FROM,
                              {nb_rel: json.dumps(nb, ensure_ascii=False)})
    e2 = le.untouched_errors(BASE, P4_FILES, P4_LATER_EDITS, LATER_FROM,
                              {rd_rel: le.rev_text(BASE, rd_rel) + "\nправка\n"})
    e3 = le.untouched_errors(BASE, P4_FILES, P4_LATER_EDITS, LATER_FROM, {nb_rel: le.rev_text(BASE, nb_rel)})
    assert len(e1) == 1 and e1[0].startswith(f"{nb_rel}: ≠ версии коммита"), e1
    sha60 = le.named_commits(rd_rel, BASE, "ENV-60", LATER_FROM)[0][0]
    assert e2 == [f"{rd_rel}: ≠ версии коммита {sha60[:7]} (ENV-60)"], e2
    assert len(e3) == 1 and e3[0].startswith(f"{nb_rel}: ≠ версии коммита"), e3


def int_leaks(field, value, texts):
    """Целое значение поля как отдельное число в строке, где названо поле (подстрока для целых бессмысленна)."""
    tok = re.compile(rf"(?<![\w.,-]){value}(?![\w]|\.\d)")
    return [(name, line) for name, text in texts.items() for line in text.splitlines()
            if field in line and tok.search(line)]


def test_inv5_no_reference_values_in_case_files():
    texts = {p.name: p.read_text(encoding="utf-8") for p in sorted(CASE.iterdir()) if p.is_file()}
    n = 0
    for kp in KEYS:
        for field, methods in key_of(kp)["reference"].items():
            for ref in methods.values():
                v = ref["value"]
                if isinstance(v, int):
                    n += 1
                    assert int_leaks(field, v, texts) == [], (kp.stem, field, v)
                    continue
                for s in {repr(v), f"{v:.4g}"}:
                    n += 1
                    for name, text in texts.items():
                        assert s not in text, (kp.stem, field, s, name)
    print(f"AI31-INV-5: проверено значений: {n}, файлов кейса: {len(texts)}")


def test_inv5_int_leak_detector():
    assert int_leaks("harm_day", 12, {"x": "| `harm_day` | 12 |"})
    assert not int_leaks("harm_day", 12, {"x": "| `harm_day` | `cell-012` |"})


# ---------------------------------------------------------------- AI31-INV-6
def test_inv6_bridge_table():
    """Критерий 6 (DL-24): поля перечня ∈ кейсу, ячейки — code-ячейки первой пары П4, ID банка существуют."""
    first = first_pair_code_ids()
    order = [c.get("id") for c in NB["cells"]]
    assert order.index(first[-1]) < order.index(BREAK_ID)
    rows = common.table_rows(common.section(TEACHER, "Что берётся без изменения"))
    assert len(rows) == 4
    whats = " ".join(r[0] for r in rows)
    for must in ("План GST", "τ и mSPRT", "`CAP`", "`TAU_REV`", "`TAU_CANCEL`", "α = 0.10", "`NI_MARGIN`"):
        assert must in whats, must
    bank = common.bank_ids()
    covered = set()
    for r in rows:
        ids = re.findall(r"`([^`]+)`", r[1])
        assert ids and set(ids) <= set(first), (r[0], sorted(set(ids) - set(first)))
        fields = re.findall(r"`([^`]+)`", r[2])
        assert fields and set(fields) <= set(CASE_FIELDS), r[0]
        covered |= set(fields)
        ids_bank = set(common.MC_ID.findall(r[3]))
        assert ids_bank <= bank and (ids_bank or "ID банка нет" in r[3]), r[0]
    assert covered == set(CASE_FIELDS) - {"cohort_w1_effect", "cohort_w4_effect"}
    print("мост:", [(r[0][:40], r[1]) for r in rows])


def test_inv6_distributed_set_clean():
    sols = common.fixture_solutions(CASE)
    assert {p.parent.parent.name for p in sols} == {"correct", "naive-ni"}
    assert common.leak_errors(CASE) == []
    files = common.distributed_files(CASE)
    assert (CASE / "teacher.md") not in files and (CASE / "task.md") in files
    for kp in KEYS:
        text = json.dumps(common.make_task(CASE, kp.stem, manifest(kp.stem)), ensure_ascii=False)
        assert "reference" not in text and "fixtures/cases" not in text
    assert (SOL / "README.md").read_text(encoding="utf-8").splitlines()[0] == FIXTURE_README_LINE
    print("раздаваемых файлов:", len(files), "фикстурных решений:", len(sols))


def test_inv6_detector(tmp_path):
    case = case_copy(tmp_path)
    src = (SOL / "correct" / "src" / "solution.py").read_text(encoding="utf-8")
    (case / "hint.md").write_text("# подсказка\n\n" + src + "\n", encoding="utf-8")
    assert any("фикстурное решение" in e for e in common.case_errors(case))
    (case / "hint.md").unlink()
    assert common.case_errors(case) == []
