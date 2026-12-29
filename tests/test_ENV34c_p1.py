"""P1-03: практика П1 на контракте `practice-skeleton/4` — минимальный студенческий ноутбук (ADR 0058).

Инварианты:
  I2  каркас П1: /4, brief → data → task → criteria → method×3 → tool×2 → case×5, без минут;
  I3  шаги и машинные проверки A1: small_n_undercovers + naive_below, MCSE построчно;
  I4  teacher-ноутбук: 35 ячеек; преамбула, справочник, эталоны, проверки, «Рубрика модуля» и разборы — здесь;
      85 чисел; сид 5100;
  I5  student-ноутбук: 8 ячеек; [0..3] = teacher[0..3] побайтно; «# Решение» + 3 пустые code-ячейки; без цифр
      вне `кода`, без ролей/тегов эталона и без процесса;
  I6  комплект: tickets.toml, tickets.md, assessment.md; I9 — две сборки побайтно равны;
  I10 math: колонка mcse = sqrt(cov·(1−cov)/R), R = 400 / 150; машинные проверки A1 зелёные;
  N1–N10 — негативные контроли (/3- и /2-схема, порядок, билеты, студент-проекция, числа, guard, детекторы).
"""
import json
import math
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))            # pytest не кладёт корень репозитория в sys.path

from practice_kit import build as B      # noqa: E402
from practice_kit import schema as S     # noqa: E402
from practice_kit import validate as V   # noqa: E402

CASE = "p1-clt-delta-ecom"
KIT = ROOT / "practice-kit"
SKEL = KIT / "skeletons" / "p1-clt-delta"
SEED = 5100
STEP_TYPES_F = ["data-prep", "design", "validate", "estimate", "present", "decide"]
P1_P10 = [f"P{i}" for i in range(1, 11)]
ALLOWED = [0.001, 0.05, 0.95, 1.0, 2.0]
T_V4 = ("brief", "data", "task", "criteria")


def _run(*args, cwd=ROOT):
    return subprocess.run([sys.executable, "-X", "utf8", "-m", *args], cwd=cwd, capture_output=True, text=True,
                          encoding="utf-8")


def _tree(out):
    """{относительный путь: sha256} всех файлов комплекта."""
    import hashlib
    return {p.relative_to(out).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(out.rglob("*")) if p.is_file()}


def _src(cell):
    return cell["source"] if isinstance(cell["source"], str) else "".join(cell["source"])


def _steps(skel):
    return [(b["id"], b["kind"], b["step"]) for b in skel["block"] if "step" in b]


def _copy_skeleton(tmp_path):
    copy = tmp_path / "p1-clt-delta"
    shutil.copytree(SKEL, copy)
    return copy


def _mcse(cov, repeats):
    return math.sqrt(cov * (1.0 - cov) / repeats)


# ---------------------------------------------------------------- каркас: валиден и /3

def test_skeleton_valid_strict():
    """Каркас проходит валидатор в режиме --strict: rc 0, ошибок и предупреждений нет."""
    proc = _run("practice_kit", "validate", SKEL.relative_to(ROOT).as_posix(), "--strict")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "ошибок — 0, предупреждений — 0" in proc.stdout


def test_p1_v4_layout():
    """I2: /4-раскладка П1; четыре студенческих открывателя, затем method×3 → tool×2 → case×5, без минут."""
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    assert skel["schema"] == "practice-skeleton/4" and skel["id"] == "p1-clt-delta" and skel["hours"] == 1.5
    assert skel["lectures"] == ["01", "02"] and skel["ticket_lecture"] == "01"
    assert skel["ticket_order"] == "ticket-first"
    assert skel["tickets"] == "tickets.toml" and skel["assessment"] == "assessment.md"
    assert skel["allowed_constants"] == ["0.001", "0.05", "0.95", "1", "2"]
    assert set(skel["needs"]) == {"unit", "session", "order", "metric_primary", "metric_secondary",
                                  "table_assign", "table_events", "table_orders"}
    blocks = skel["block"]
    by_id = {b["id"]: b for b in blocks}
    seq = [b.get("kind") or b.get("role") for b in blocks]
    assert seq == ["brief", "data", "task", "criteria", "method", "method", "method", "tool", "tool",
                   "case", "case", "case", "case", "case"]
    assert all("minutes" not in b and "bank" not in b for b in blocks)
    for b in blocks:
        assert ("step" in b) == (b.get("kind") == "case"), b["id"]
    case_ids = [b["id"] for b in blocks if b.get("kind") == "case"]
    assert case_ids == ["L1", "A1", "K1", "K2", "K3"]
    assert [b["id"] for b in blocks if b.get("kind") in T_V4] == ["I", "DATA", "TASK", "CRIT"]
    assert [b["id"] for b in blocks if b.get("role") == "method"] == ["M-clt", "M-delta", "M-bootstrap"]
    assert [b.get("tool") for b in blocks if b.get("role") == "tool"] == ["z_test_props", "z_test_means"]
    steps = _steps(skel)
    assert [(bid, st["type"]) for bid, _kind, st in steps] == [
        ("L1", "data-prep"), ("A1", "validate"), ("K1", "estimate"), ("K2", "present"), ("K3", "decide")]
    assert set(st["type"] for _i, _k, st in steps) <= set(STEP_TYPES_F)
    for bid, kind, st in steps:
        assert kind == "case"
        assert len(st["question"]) >= 40 and len(st["compute"]) >= 150, bid
        assert len(st["visualize"]) >= 90 and len(st["arrive"]) >= 200, bid
        assert len(st["student_decides"]) >= 3 and len(st["allowed_approaches"]) >= 2, bid
        assert len(st["machine_checks"]) >= 2 and len(st["forbidden"]) >= 3, bid
        assert st["inputs"] == [] or set(st["inputs"]) <= (set(by_id) | set(skel["needs"])), bid
        for key in ("rubric", "solution", "check"):
            assert (SKEL / st[key]).is_file(), (bid, key, st[key])
        rubric = (SKEL / st["rubric"]).read_text(encoding="utf-8")
        assert rubric.count("\n| **") == 4, (bid, "в рубрике не четыре обязательных аспекта")
        solution = (SKEL / st["solution"]).read_text(encoding="utf-8")
        assert "NUMBERS = (" in solution and "NotImplementedError" not in solution, (bid, "решение без NUMBERS")
        check = (SKEL / st["check"]).read_text(encoding="utf-8")
        for name in st["machine_checks"]:
            assert name in check, (bid, name, "имя проверки — не идентификатор в check")
    assert set(skel["context_blocks"]) == {"I"} | {f"{bid}.{part}" for bid, _k, _s in steps
                                                      for part in ("task", "discussion")}
    assert {r["id"] for r in skel["requires"]} == {"srm_ok", "base_rate"}
    for name in ("text/I.md", "text/DATA.md", "text/TASK.md", "text/CRIT.md", "tickets.toml", "assessment.md"):
        assert (SKEL / name).is_file(), name
    for name in ("text/T.md", "text/SUB.md", "text/W.md", "text/S.md"):
        assert not (SKEL / name).exists(), name


def test_p1_v3_a1_checks_split_and_mcse_per_row():
    """I3: A1.machine_checks — small_n_undercovers и naive_below; допуск строк — по mcse строки."""
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    a1 = next(b for b in skel["block"] if b["id"] == "A1")
    checks = a1["step"]["machine_checks"]
    assert "small_n_undercovers" in checks and "naive_below" in checks and "coverage_correct" in checks
    assert checks.index("small_n_undercovers") < checks.index("naive_below")
    check = (SKEL / "check" / "A1.py").read_text(encoding="utf-8")
    assert "3.0 * coverage_mcse" not in check and "3.0 * coverage_mcse_q" not in check
    assert 'row["mcse"]' in check and "small_n_undercovers" in check
    sol = (SKEL / "solution" / "A1.py").read_text(encoding="utf-8")
    assert '"mcse": math.sqrt(' in sol and "coverage_mcse_q" in sol
    # смысл новой проверки: ниже уровня на малом n — и value, и ratio delta; naive_below — только naive
    assert '_row("value", "normal", n_small)' in check and '_row("ratio", "delta_cluster", n_small)' in check
    assert '_row("ratio", "naive_sessions", n_small)' in check


def test_p1_v3_org_constants_and_numeric_org_texts():
    """ENV-135 для /4: тексты brief/data/task/criteria и assessment.md — только allowed ∪ ORG_CONSTANTS."""
    assert S.SCHEMA_V3 == "practice-skeleton/3"
    assert S.KINDS_V3 == tuple(S.env_practice().KINDS_V3)
    assert S.ROLES_V3 == ("method", "tool")
    assert S.TICKETS_SCHEMA == "practice-tickets/2" and S.TICKET_COUNT == 30
    assert S.TICKET_ANCHORS == (0, 5, 10)
    assert S.TICKET_ORDERS == ("ticket-first", "review-then-ticket", "ticket-then-review")
    org = set(S.ORG_CONSTANTS)
    for name in ("I", "DATA", "TASK", "CRIT"):
        text = (SKEL / "text" / f"{name}.md").read_text(encoding="utf-8")
        for tok, value, _line in S.number_tokens(text):
            assert value in ALLOWED or tok in org, (name, tok)
    assess = (SKEL / "assessment.md").read_text(encoding="utf-8")
    for tok, value, _line in S.number_tokens(assess):
        assert value in ALLOWED or tok in org, ("assessment", tok)
    assert "22.5" in assess and "0053" in assess


@pytest.mark.parametrize("mutation, needle", [
    ("rubric", "файла нет — rubrics/present.md"),
    ("number", "вне allowed_constants"),
])
def test_broken_skeleton_turns_red(tmp_path, mutation, needle):
    """Детектор: удалённая рубрика или число в тексте каркаса — валидатор красный (rc 1)."""
    copy = _copy_skeleton(tmp_path)
    assert _run("practice_kit", "validate", copy.as_posix(), "--strict").returncode == 0
    if mutation == "rubric":
        (copy / "rubrics" / "present.md").unlink()
    else:
        text = copy / "text" / "K2.md"
        text.write_text(text.read_text(encoding="utf-8") + "\nЭффект 2.20 п.п. набран руками.\n", encoding="utf-8")
    proc = _run("practice_kit", "validate", copy.as_posix(), "--strict")
    assert proc.returncode == 1 and needle in proc.stdout, proc.stdout


# ---------------------------------------------------------------- N1–N3: негативные контроли валидатора

def test_n1_v4_skeleton_on_v3_schema_is_red(tmp_path):
    """N1: каркас П1 /4 с schema=/3 — kind data/task/criteria недопустимы, порядок /4 не проходит."""
    copy = _copy_skeleton(tmp_path)
    p = copy / "skeleton.toml"
    p.write_text(p.read_text(encoding="utf-8").replace(
        'schema = "practice-skeleton/4"', 'schema = "practice-skeleton/3"', 1), encoding="utf-8")
    proc = _run("practice_kit", "validate", copy.as_posix(), "--strict")
    out = proc.stdout
    assert proc.returncode == 1
    assert "kind = 'data'; допустимы brief, ticket, case, submission" in out
    assert "порядок /3" in out


def test_n2_v4_skeleton_on_v2_schema_is_red(tmp_path):
    """N2: каркас П1 /4 с schema=/2 — неизвестные kind и посторонние поля ticket_lecture/tickets."""
    copy = _copy_skeleton(tmp_path)
    p = copy / "skeleton.toml"
    p.write_text(p.read_text(encoding="utf-8").replace(
        'schema = "practice-skeleton/4"', 'schema = "practice-skeleton/2"', 1), encoding="utf-8")
    proc = _run("practice_kit", "validate", copy.as_posix(), "--strict")
    out = proc.stdout
    assert proc.returncode == 1
    assert "kind = 'brief'; допустимы self, warmup, intro, checkpoint, wrapup" in out
    assert "неизвестное поле 'ticket_lecture'" in out


def _swap_blocks(text, first, second):
    """Поменять местами два блока [[block]] по их id в тексте skeleton.toml."""
    parts = text.split("[[block]]")
    ia = next(i for i, p in enumerate(parts) if f'id = "{first}"' in p)
    ib = next(i for i, p in enumerate(parts) if f'id = "{second}"' in p)
    parts[ia], parts[ib] = parts[ib], parts[ia]
    return "[[block]]".join(parts)


def test_n2b_v4_order_and_student_texts_are_guarded(tmp_path):
    """P3-I3: /4 — перестановка data/task, лишний ticket, {{n.*}} в TASK, маркер в CRIT, сирота text/X.md — red."""
    copy = _copy_skeleton(tmp_path / "swap")
    p = copy / "skeleton.toml"
    p.write_text(_swap_blocks(p.read_text(encoding="utf-8"), "DATA", "TASK"), encoding="utf-8")
    r = V.validate(copy)
    assert any("порядок /4" in i.reason for i in r.errors), [i.reason for i in r.errors]

    copy = _copy_skeleton(tmp_path / "ticket-block")
    p = copy / "skeleton.toml"
    p.write_text(p.read_text(encoding="utf-8")
                 + '\n[[block]]\nid = "T"\nkind = "ticket"\ntitle = "Устный билет"\ntext = "text/I.md"\n',
                 encoding="utf-8")
    r = V.validate(copy)
    assert any("kind = 'ticket'" in i.reason for i in r.errors), [i.reason for i in r.errors]

    copy = _copy_skeleton(tmp_path / "n-placeholder")
    p = copy / "text" / "TASK.md"
    p.write_text(p.read_text(encoding="utf-8") + "\n{{n.rows_raw}}\n", encoding="utf-8")
    r = V.validate(copy)
    assert any("rows_raw" in i.reason and "запрещён" in i.reason for i in r.errors), [i.reason for i in r.errors]

    copy = _copy_skeleton(tmp_path / "marker")
    p = copy / "text" / "CRIT.md"
    p.write_text(p.read_text(encoding="utf-8") + "\nДедлайн — конец недели.\n", encoding="utf-8")
    r = V.validate(copy)
    assert any("процесс/структура шагов" in i.reason for i in r.errors), [i.reason for i in r.errors]

    copy = _copy_skeleton(tmp_path / "orphan")
    (copy / "text" / "X.md").write_text("# Сирота\n", encoding="utf-8")
    r = V.validate(copy)
    assert any("text/X.md" in i.path for i in r.errors), [(i.path, i.reason) for i in r.errors]


def _drop_last_ticket(text):
    parts = text.split("[[ticket]]")
    assert len(parts) == 31
    return "[[ticket]]".join(parts[:-1]).rstrip() + "\n"


def test_n3_bad_tickets_turn_red(tmp_path):
    """N3: нет tickets.toml / 29 записей / topic вне topics / lecture ≠ ticket_lecture — ошибки валидатора."""
    copy = _copy_skeleton(tmp_path / "missing")
    (copy / "tickets.toml").unlink()
    r = V.validate(copy)
    assert any("tickets.toml" in i.reason or "ticket" in i.reason for i in r.errors), r.errors

    copy = _copy_skeleton(tmp_path / "count29")
    p = copy / "tickets.toml"
    p.write_text(_drop_last_ticket(p.read_text(encoding="utf-8")), encoding="utf-8")
    r = V.validate(copy)
    assert any("записей 29" in i.reason for i in r.errors), [i.reason for i in r.errors]

    copy = _copy_skeleton(tmp_path / "topic")
    p = copy / "tickets.toml"
    p.write_text(p.read_text(encoding="utf-8").replace(
        "topic = 'Эмпирическая функция распределения'",
        "topic = 'Тема, которой нет в topics'", 1), encoding="utf-8")
    r = V.validate(copy)
    assert any("не входит в topics" in i.reason for i in r.errors), [i.reason for i in r.errors]

    copy = _copy_skeleton(tmp_path / "lecture")
    p = copy / "tickets.toml"
    p.write_text(p.read_text(encoding="utf-8").replace("lecture = '01'", "lecture = '02'", 1), encoding="utf-8")
    r = V.validate(copy)
    assert any("lecture = '02'" in i.reason for i in r.errors), [i.reason for i in r.errors]


# ---------------------------------------------------------------- комплект: сборка, студент, числа

@pytest.fixture(scope="module")
def kit(tmp_path_factory):
    """Одна сборка кейса на модуль: каталог комплекта, манифест, реестр чисел, оба ноутбука."""
    out = tmp_path_factory.mktemp("env34c_p1") / "kit"
    summary = B.build(CASE, out=out, reviewer="tests/test_ENV34c_p1.py")
    load = lambda name: json.loads((out / name).read_text(encoding="utf-8"))   # noqa: E731
    return {"out": out, "summary": summary, "manifest": load("manifest.json"), "numbers": load("numbers.json"),
            "truth": load("data/truth.json"), "nb": load("practice.ipynb"), "student": load("student/practice.ipynb")}


def test_env136_build_reproducible_and_cli(kit, tmp_path):
    """I9: вторая сборка через CLI rc 0 и все байты комплекта совпадают с первой; сид — 5100."""
    out = tmp_path / "again"
    proc = _run("practice_kit", "build", "--case", CASE, "--out", out.as_posix(), "--reviewer",
                "tests/test_ENV34c_p1.py")
    assert proc.returncode == 0, proc.stderr
    files = _tree(out)
    assert files and files == _tree(kit["out"])
    assert {"practice.ipynb", "manifest.json", "numbers.json", "data/truth.json", "data/plan.json",
            "student/practice.ipynb", "tickets.toml", "tickets.md", "assessment.md"} <= set(files)
    assert kit["summary"]["seed"] == kit["manifest"]["seed"] == SEED
    assert kit["summary"]["numbers"] == len(kit["numbers"]) == 85


def test_env146_plausibility_and_scenario_green(kit):
    """P1–P10 зелёные; кейс — в коридорах requires каркаса; устойчивость к сидам не ниже нормы."""
    rows = kit["manifest"]["plausibility"]
    assert sorted({r.get("id", r.get("check")) for r in rows}, key=lambda s: int(s[1:])) == P1_P10
    assert all(r["ok"] for r in rows), [r for r in rows if not r["ok"]]
    assert {r["id"] for r in kit["manifest"]["scenario"]} == {"srm_ok", "base_rate"}
    assert all(r["ok"] for r in kit["manifest"]["scenario"])
    stab = kit["manifest"]["seed_stability"]
    assert stab["accepted"] >= stab["min_accept"] * stab["total"] and stab["failed"]


def _coverage_rows(kit):
    """Таблица покрытия из execute_result эталона A1: список словарей с float-колонками."""
    for cell in kit["nb"]["cells"]:
        for out in cell.get("outputs") or []:
            data = out.get("data") or {}
            txt = data.get("text/plain", "")
            if isinstance(txt, list):
                txt = "".join(txt)
            head = txt.split("\n", 1)[0].split() if txt else []
            if "coverage" in head and "mcse" in head and "metric" in head:
                lines = txt.strip().splitlines()
                rows = []
                for line in lines[1:]:
                    parts = line.split()
                    assert len(parts) == len(head) + 1, (parts, head)
                    rows.append(dict(zip(head, parts[1:])))
                for row in rows:
                    for col in ("n", "coverage", "mcse", "width"):
                        row[col] = float(row[col])
                    row["n"] = int(row["n"])
                return rows
    raise AssertionError("в выводе эталона A1 нет таблицы покрытия")


def test_i10_coverage_mcse_per_row(kit):
    """I10: mcse строки = sqrt(cov·(1−cov)/R), R = 400 (value/ratio) или 150 (перцентиль); 18 строк."""
    rows = _coverage_rows(kit)
    assert len(rows) == 18
    for row in rows:
        R = 150 if row["metric"] == "percentile" else 400
        assert abs(row["mcse"] - math.sqrt(row["coverage"] * (1 - row["coverage"]) / R)) < 5e-6, row
    nums = {r["key"]: r["value"] for r in kit["numbers"]}
    pairs = [("cov_value_small", "value", "normal", 30, 400),
             ("cov_value_large", "value", "normal", 1000, 400),
             ("cov_ratio_delta_small", "ratio", "delta_cluster", 30, 400),
             ("cov_ratio_delta_large", "ratio", "delta_cluster", 1000, 400),
             ("cov_ratio_naive_small", "ratio", "naive_sessions", 30, 400),
             ("cov_q_cluster_large", "percentile", "bootstrap_cluster", 1000, 150),
             ("cov_q_naive_small", "percentile", "bootstrap_naive", 100, 150)]
    for key, metric, method, n, R in pairs:
        row = next(r for r in rows if r["metric"] == metric and r["method"] == method and r["n"] == n)
        assert abs(row["coverage"] - nums[key]) < 5e-6, key
        assert abs(row["mcse"] - _mcse(nums[key], R)) < 5e-6, key
    # не одна величина на все строки: у малой строки MCSE заметно больше уровня 0.95
    row_small = next(r for r in rows if r["metric"] == "value" and r["n"] == 30)
    assert abs(row_small["mcse"] - nums["coverage_mcse"]) > 1e-3
    assert abs(nums["coverage_mcse"] - math.sqrt(0.95 * 0.05 / 400)) < 1e-12
    assert abs(nums["coverage_mcse_q"] - math.sqrt(0.95 * 0.05 / 150)) < 1e-12


def test_i6_teacher_notebook_structure(kit):
    """I4: teacher 35 ячеек; [0..3] — общие открыватели /4, затем преамбула, 5 справочных, 5×(case+4)."""
    cells = kit["nb"]["cells"]
    assert len(cells) == 35
    assert [cells[i]["metadata"]["practice"]["kind"] for i in range(4)] == ["brief", "data", "task", "criteria"]
    assert [cells[i]["metadata"]["practice"]["id"] for i in range(4)] == ["I", "DATA", "TASK", "CRIT"]
    for i in range(4):
        assert cells[i]["cell_type"] == "markdown"
        assert "role" not in cells[i]["metadata"]["practice"]
        assert "minutes" not in cells[i]["metadata"]["practice"]
    assert cells[4]["cell_type"] == "code" and cells[4]["metadata"]["tags"] == ["tool"]
    assert cells[4]["metadata"]["practice"]["role"] == "tool"
    refs = cells[5:10]
    assert len(refs) == 5
    assert all(c["cell_type"] == "markdown" for c in refs)
    assert [c["metadata"]["practice"]["role"] for c in refs] == [
        "method", "method", "method", "tool", "tool"]
    assert [c["metadata"]["practice"]["id"] for c in refs] == [
        "M-clt", "M-delta", "M-bootstrap", "T-props", "T-means"]
    assert [c["metadata"]["tags"] for c in refs] == [
        ["method"], ["method"], ["method"], ["tool"], ["tool"]]
    starts = [10, 15, 20, 25, 30]
    assert [cells[i]["metadata"]["practice"]["id"] for i in starts] == ["L1", "A1", "K1", "K2", "K3"]
    for i, cid in zip(starts, ["L1", "A1", "K1", "K2", "K3"]):
        assert cells[i]["metadata"]["practice"]["kind"] == "case"
        sol, chk, rub, disc = cells[i + 1:i + 5]
        assert sol["metadata"]["practice"]["role"] == "solution" and "solution" in sol["metadata"]["tags"]
        assert chk["metadata"]["practice"]["role"] == "check" and "check" in chk["metadata"]["tags"]
        assert rub["metadata"]["practice"]["role"] == "discussion" and "<details>" in _src(rub)
        assert "Рубрика модуля" in _src(rub) and "Достигнут" in _src(rub)
        assert disc["metadata"]["practice"]["role"] == "discussion" and "<details>" in _src(disc)
        assert "Разбор" in _src(disc)
    sols = [c for c in cells if c.get("metadata", {}).get("practice", {}).get("role") == "solution"]
    assert len(sols) == 5
    assert kit["manifest"]["skeleton"]["schema"] == "practice-skeleton/4"
    src = kit["manifest"]["sources"]
    assert any(k.endswith("p1-clt-delta/tickets.toml") for k in src)
    assert any(k.endswith("p1-clt-delta/assessment.md") for k in src)
    assert kit["manifest"]["seed"] == SEED and len(kit["numbers"]) == 85


def test_i7_student_notebook_structure(kit):
    """I5: student 8 ячеек; [0..3] побайтно = teacher; «# Решение» + 3 пустые code-ячейки; без кода и процесса."""
    st = kit["student"]["cells"]
    assert len(st) == 8
    for i in range(4):
        assert st[i]["cell_type"] == "markdown"
        assert st[i]["source"] == kit["nb"]["cells"][i]["source"]
        assert st[i]["metadata"]["practice"]["kind"] == T_V4[i]
        assert "role" not in st[i]["metadata"]["practice"]
    assert st[4]["cell_type"] == "markdown" and _src(st[4]) == "# Решение\n"
    for i in range(4, 8):
        assert st[i]["metadata"]["practice"] == {"role": "task", "field": "solution"}
        assert st[i]["metadata"]["tags"] == ["placeholder"]
    for i in range(5, 8):
        assert st[i]["cell_type"] == "code" and _src(st[i]) == ""
    needles = ("Разбор эталона", "Рубрика шага", "РАБОТА ГРУППЫ", "Ответ группы", "Достигнут",
               "Устный билет", "Сдача и оценивание", "truth")
    for cell in st:
        meta = cell.get("metadata", {})
        p = meta.get("practice", {})
        tags = meta.get("tags") or []
        assert p.get("role") not in ("solution", "check", "discussion"), cell.get("id")
        assert not ({"solution", "check", "discussion"} & set(tags)), cell.get("id")
        text = _src(cell)
        for needle in needles:
            assert needle not in text, (needle, cell.get("id"))
        low = text.lower()
        for marker in S.PROCESS_MARKERS_V4:
            assert marker not in low, (marker, cell.get("id"))
        assert not re.search(S.STEP_STRUCTURE_RX_V4, text), cell.get("id")
        if cell["cell_type"] == "markdown":
            stripped = re.sub(r"`[^`]*`", "", text)
            stripped = re.sub(r"\{\{[^{}]*\}\}", "", stripped)
            assert not re.search(r"\d", stripped), cell.get("id")
    # student/data: ровно четыре файла и ни одного truth.json
    data_names = sorted(p.name for p in (kit["out"] / "student" / "data").iterdir())
    assert data_names == ["assignments.csv", "orders.csv", "plan.json", "sessions.csv"]
    assert not (kit["out"] / "student" / "data" / "truth.json").exists()
    # маркеры кода решений: есть в teacher-коде и отсутствуют в коде student
    markers = ("rev_sess_se_delta", "picture_table", "library_table")
    tcode = [c for c in kit["nb"]["cells"] if c["cell_type"] == "code"]
    for marker in markers:
        assert any(marker in _src(c) for c in tcode), marker
    assert not any(marker in _src(c) for c in st if c["cell_type"] == "code" for marker in markers)
    # C.1/C.2: student принимается теми же детекторами (сборка уже прошла; повторяем явно)
    env = S.env_practice()
    analysis = env.analyze_practice(kit["nb"])
    assert analysis["schema"] == "practice-skeleton/4" and "total" not in analysis and "stages" not in analysis
    assert analysis["removed"] == list(range(4, 35))
    env.check_student(kit["nb"], analysis, key_dir=kit["out"] / "data")
    s_analysis = env.analyze_practice(kit["student"])
    assert s_analysis["schema"] == "practice-skeleton/4" and s_analysis["removed"] == []
    env.check_student(kit["student"], s_analysis, key_dir=kit["out"] / "data")


def test_i8_package_tickets_assessment(kit):
    """I8: tickets.toml и assessment.md комплекта байт-в-байт равны каркасу; tickets.md — 30 карточек."""
    out = kit["out"]
    assert (out / "tickets.toml").read_bytes() == (SKEL / "tickets.toml").read_bytes()
    assert (out / "assessment.md").read_bytes() == (SKEL / "assessment.md").read_bytes()
    md = (out / "tickets.md").read_text(encoding="utf-8")
    heads = [l for l in md.splitlines() if l.startswith("## p1-")]
    assert len(heads) == 30
    assert [re.match(r"## (p1-\d\d) · ", h).group(1) for h in heads] == [f"p1-{i:02d}" for i in range(1, 31)]
    for name in ("rubrics.md", "report.md", "numbers.json", "data/truth.json"):
        assert (out / name).is_file(), name


def test_scenario_matches_practice_story(kit):
    """Сюжет П1: оценки сходятся с ключом; наивные/корректные интервалы — по построчной MCSE; n_min — из сетки."""
    nums = {row["key"]: row["value"] for row in kit["numbers"]}
    truth = kit["truth"]
    assert kit["manifest"]["seed_search"]["tries"][0]["seed"] == SEED
    assert nums["dup_rows"] > 0 and nums["users_excluded"] > 0 and nums["rows_raw"] > nums["rows_clean"]
    assert nums["n_users"] == nums["n_a"] + nums["n_b"]
    counts = truth["counts"]
    assert (nums["rows_raw"], nums["rows_clean"], nums["dup_rows"], nums["users_excluded"]) == (
        counts["rows_raw"], counts["rows_clean"], counts["dup_rows"], counts["users_excluded"])
    assert (nums["n_a"], nums["n_b"]) == (counts["n_a"], counts["n_b"])
    obs = truth["observed"]
    assert nums["n_orders"] == obs["x_a"] + obs["x_b"]
    assert nums["conv_effect"] == pytest.approx(obs["effect_primary"], abs=1e-8)
    assert nums["conv_ci"] == pytest.approx(obs["ci_primary"], abs=1e-8)
    assert nums["aov_a"] == pytest.approx(obs["aov_a"], abs=1e-6)
    assert nums["aov_b"] == pytest.approx(obs["aov_b"], abs=1e-6)
    assert nums["aov_effect"] == pytest.approx(obs["effect_secondary"], abs=1e-6)
    assert nums["aov_ci"] == pytest.approx(obs["ci_secondary"], abs=1e-6)
    assert nums["rev_sess_se_delta"] > 0 and nums["rev_sess_se_naive"] > 0
    assert nums["q95_ci_a"][0] <= nums["q95_a"] <= nums["q95_ci_a"][1]
    assert nums["q95_ci_b"][0] <= nums["q95_b"] <= nums["q95_ci_b"][1]
    # карта покрытия: построчная MCSE; малые строки ниже, большие — в допуске
    assert nums["n_small"] < nums["n_large"] and nums["q_n_small"] < nums["q_n_large"]
    assert nums["cov_value_small"] < 0.95 - 3 * _mcse(nums["cov_value_small"], 400)
    assert abs(nums["cov_value_large"] - 0.95) <= 3 * _mcse(nums["cov_value_large"], 400)
    assert nums["cov_ratio_delta_small"] < 0.95 - 3 * _mcse(nums["cov_ratio_delta_small"], 400)
    assert abs(nums["cov_ratio_delta_large"] - 0.95) <= 3 * _mcse(nums["cov_ratio_delta_large"], 400)
    assert nums["cov_ratio_naive_small"] < 0.95 - 3 * _mcse(nums["cov_ratio_naive_small"], 400)
    assert abs(nums["cov_q_cluster_large"] - 0.95) <= 3 * _mcse(nums["cov_q_cluster_large"], 150)
    assert abs(nums["cov_q_cluster_small"] - 0.95) <= 3 * _mcse(nums["cov_q_cluster_small"], 150)
    # картина и решение: кривых не меньше трёх, ширина убывает, порог — первая точка сетки
    assert nums["curves"] >= 3 and 0 < nums["width_shrink"] < 1
    assert nums["n_min_value"] == 300 and nums["n_min_ratio"] == 300 and nums["n_min_q"] == 100
    assert nums["n_min_all"] == max(nums["n_min_value"], nums["n_min_ratio"], nums["n_min_q"])
    assert nums["decision_sections"] == 4
    verdict = truth["verdict"]
    case = tomllib.loads((KIT / "cases" / CASE / "case.toml").read_text(encoding="utf-8"))
    assert (verdict["primary_significant"], verdict["guard_harm_detected"], verdict["ni_proven"]) == (
        case["expect"]["primary_significant"], case["expect"]["guard_harm_detected"], case["expect"]["ni_proven"])


def test_env135_numbers_only_from_registry(kit):
    """ENV-135: в markdown обоих ноутбуков нет плейсхолдеров; числа — из реестра или allowed_constants."""
    allowed = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    known = {v for row in kit["numbers"] for _t, v, _s, _l in B._tokens(str(row["text"]))}
    known |= {float(c) for c in allowed["allowed_constants"]}
    for name, nb in (("practice.ipynb", kit["nb"]), ("student/practice.ipynb", kit["student"])):
        for cell in nb["cells"]:
            src = _src(cell)
            assert "{{" not in src and "}}" not in src, (name, cell.get("id"))
            if cell["cell_type"] == "markdown":
                for tok, value, sig, _line in B._tokens(src):
                    assert sig < 2 or any(B._same(value, k) for k in known), (name, cell.get("id"), tok)
    keys = {row["key"] for row in kit["numbers"]}
    assert keys >= {"rows_raw", "dup_rows", "users_excluded", "rows_clean", "n_a", "n_b", "srm_pvalue",
                    "n_small", "n_large", "q_n_small", "q_n_large", "cov_value_small", "cov_value_large",
                    "cov_ratio_delta_small", "cov_ratio_delta_large", "cov_ratio_naive_small", "cov_ratio_naive_large",
                    "cov_q_cluster_small", "cov_q_cluster_large", "cov_q_naive_small", "cov_q_naive_large",
                    "conv_effect", "conv_ci", "aov_effect", "aov_ci", "rev_user_effect", "rev_sess_effect",
                    "rev_sess_se_delta", "rev_sess_se_naive", "q95_a", "q95_ci_a", "curves", "table_rows",
                    "width_shrink", "n_min_value", "n_min_ratio", "n_min_q", "n_min_all", "decision_sections"}
    assert kit["summary"]["numbers"] == len(kit["numbers"])


def test_env135_replaced_number_turns_red(kit):
    """Подставленное в текст число (не из реестра) — BuildError; нетронутый ноутбук проходит ту же проверку."""
    cells = json.loads(json.dumps(kit["nb"]["cells"]))
    rows = {row["key"]: row for row in kit["numbers"]}
    B.check_markdown(cells, rows, ALLOWED)                         # контроль: исходный проходит
    needle = rows["pop_value"]["text"] + " ₽"
    target = [c for c in cells if c["cell_type"] == "markdown" and needle in _src(c)]
    assert target, "в ноутбуке нет текста с истиной популяции по средней выручке"
    cell = target[0]
    assert "17305 ₽" not in _src(cell)
    cell["source"] = _src(cell).replace(needle, "17305 ₽", 1)
    assert "17305 ₽" in _src(cell)
    with pytest.raises(B.BuildError, match="ENV-135"):
        B.check_markdown(cells, rows, ALLOWED)


def test_discussion_follows_declared_expectation(kit):
    """Вердикт ключа соответствует [expect]; ветвление A/B убрано из K3-разбора (R2-2) — его фраз нет в md."""
    case = tomllib.loads((KIT / "cases" / CASE / "case.toml").read_text(encoding="utf-8"))
    verdict = kit["truth"]["verdict"]
    assert (verdict["primary_significant"], verdict["guard_harm_detected"], verdict["ni_proven"]) == (
        case["expect"]["primary_significant"], case["expect"]["guard_harm_detected"], case["expect"]["ni_proven"])
    md = "\n".join(_src(c) for c in kit["nb"]["cells"] if c["cell_type"] == "markdown")
    for phrase in ("if_primary_significant", "if_harm_missed", "if_ni_proven", "next_step_rollout",
                   "if_primary_missed", "if_harm_detected", "if_ni_failed", "next_step_hold"):
        assert case["context"][phrase] not in md, phrase


# ---------------------------------------------------------------- N4–N5: проекция и числа

def test_n4_student_projection_removes_teacher_only(kit):
    """N4: в /4 teacher-only ячейка удаляется, студент = 8 ячеек; в /2 self-фаза solution оставила бы."""
    env = S.env_practice()
    nb = json.loads(json.dumps(kit["nb"]))
    k1 = next(i for i, c in enumerate(nb["cells"]) if c.get("metadata", {}).get("practice", {}).get("id") == "K1")
    nb["cells"].insert(k1 + 2, {"cell_type": "code", "id": "n4-solution", "execution_count": None,
                                "metadata": {"practice": {"role": "solution"}}, "outputs": [],
                                "source": "print(1)\n"})
    analysis = env.analyze_practice(nb)
    assert nb["cells"].index(next(c for c in nb["cells"] if c.get("id") == "n4-solution")) in analysis["removed"]
    student, report = env.student_notebook(nb)
    assert all(c.get("id") != "n4-solution" for c in student["cells"])
    assert len(student["cells"]) == 8
    assert report["schema"] == "practice-skeleton/4" and report["removed"] == analysis["removed"]

    # контроль разницы: в /2 роль solution в self-фазе не вырезается
    def opener(kind, i, minutes=None):
        p = {"id": f"O{i}", "title": f"Фаза {i}", "kind": kind}
        if minutes is not None:
            p["minutes"] = minutes
        return {"cell_type": "markdown", "id": f"open-{i}", "metadata": {"practice": p}, "source": "# Фаза\n"}

    cells = [opener("self", 0, 55), {"cell_type": "code", "id": "v2-self-solution", "execution_count": None,
                                     "metadata": {"practice": {"role": "task"}, "tags": ["solution"]},
                                     "outputs": [], "source": "x = 1\n"},
             opener("warmup", 1, 10), opener("intro", 2, 5),
             opener("checkpoint", 3, 14), opener("checkpoint", 4, 14), opener("checkpoint", 5, 14),
             opener("wrapup", 6, 3)]
    v2 = {"cells": cells, "metadata": {}, "nbformat": 4, "nbformat_minor": 5}
    a2 = env.analyze_practice(v2)
    assert "schema" not in a2 or a2.get("schema") not in ("practice-skeleton/3", "practice-skeleton/4")
    assert "v2-self-solution" not in [cells[i].get("id") for i in a2["removed"]]
    st2, _rep2 = env.student_notebook(v2)
    assert any(c.get("id") == "v2-self-solution" for c in st2["cells"])


def test_n5_org_numbers_and_build_stage(kit, tmp_path):
    """N5: 8 в CRIT.md (/4-оргтекст) проходит, в M-clt.md — ошибка; {{n.*}} в CRIT.md — ошибка валидатора;
    число вне реестра в brief — ошибка стадии ENV-135 сборки."""
    copy = _copy_skeleton(tmp_path / "ok8")
    (copy / "text" / "CRIT.md").write_text((copy / "text" / "CRIT.md").read_text(encoding="utf-8") + "\n8\n",
                                           encoding="utf-8")
    assert V.validate(copy).errors == []

    copy = _copy_skeleton(tmp_path / "a1-8")
    (copy / "text" / "M-clt.md").write_text((copy / "text" / "M-clt.md").read_text(encoding="utf-8") + "\n8\n",
                                            encoding="utf-8")
    r = V.validate(copy)
    assert any("число «8» вне allowed_constants" in i.reason for i in r.errors), [i.reason for i in r.errors]

    copy = _copy_skeleton(tmp_path / "sub-placeholder")
    (copy / "text" / "CRIT.md").write_text((copy / "text" / "CRIT.md").read_text(encoding="utf-8")
                                           + "\n{{n.rows_raw}}\n", encoding="utf-8")
    r = V.validate(copy)
    assert any("rows_raw" in i.reason and "запрещён" in i.reason for i in r.errors), [i.reason for i in r.errors]

    # число 45 допустимо валидатором (ORG_CONSTANTS), но в реестре его нет → сборка красная (ENV-135)
    copy = _copy_skeleton(tmp_path / "brief-45")
    (copy / "text" / "I.md").write_text((copy / "text" / "I.md").read_text(encoding="utf-8") + "\n45\n",
                                        encoding="utf-8")
    assert V.validate(copy).errors == []
    cells = json.loads(json.dumps(kit["nb"]["cells"]))
    cells[0]["source"] = _src(cells[0]) + "\n\n45\n"
    rows = {row["key"]: row for row in kit["numbers"]}
    with pytest.raises(B.BuildError, match="ENV-135"):
        B.check_markdown(cells, rows, ALLOWED)


def _fake_versions_tree(tmp_path):
    """Минимальное дерево для `build_versions._check_outputs`: p1 — /4 (8-ячеечный студент), p2–p7 — /2."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("build_versions_p101", ROOT / "site" / "build_versions.py")
    bv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bv)

    student, teacher = tmp_path / "student", tmp_path / "teacher"
    student.mkdir(parents=True)
    teacher.mkdir(parents=True)
    for root in (student, teacher):
        (root / "README.md").write_text("ok\n", encoding="utf-8")
        (root / "lectures" / "01. Тест").mkdir(parents=True)
    for name in ("practices", "tickets", "voice", "assessment"):
        (teacher / name).mkdir()
    for n in range(1, 8):
        base = teacher / "practices" / f"p{n}"
        (base / "student").mkdir(parents=True)
        (base / "teacher").mkdir()
        if n == 1:
            kinds, ids = ("brief", "data", "task", "criteria"), ("I", "DATA", "TASK", "CRIT")
            openers = [{"cell_type": "markdown", "id": f"open-{i}",
                        "metadata": {"practice": {"id": ids[i], "title": "Открыватель", "kind": kinds[i]}},
                        "source": f"# {ids[i]}\n"} for i in range(4)]
            student_cells = openers + [
                {"cell_type": "markdown", "id": "stub-solution-title",
                 "metadata": {"practice": {"role": "task", "field": "solution"}, "tags": ["placeholder"]},
                 "source": "# Решение\n"},
                *[{"cell_type": "code", "id": f"stub-solution-{k}", "execution_count": None,
                   "metadata": {"practice": {"role": "task", "field": "solution"}, "tags": ["placeholder"]},
                   "outputs": [], "source": ""} for k in (1, 2, 3)],
            ]
            teacher_cells = [json.loads(json.dumps(c)) for c in openers] + [
                {"cell_type": "markdown", "id": "case-1",
                 "metadata": {"practice": {"id": "L1", "title": "Модуль", "kind": "case"}},
                 "source": "# Модуль\n"},
                {"cell_type": "code", "id": "sol-1", "execution_count": None,
                 "metadata": {"practice": {"role": "solution"}, "tags": ["solution"]},
                 "outputs": [], "source": "x = 1\n"},
            ]
            (base / "student" / "practice.ipynb").write_text(
                json.dumps({"cells": student_cells}), encoding="utf-8")
            (base / "teacher" / "practice.ipynb").write_text(
                json.dumps({"cells": teacher_cells}), encoding="utf-8")
            (base / "teacher" / "manifest.json").write_text(
                json.dumps({"skeleton": {"schema": "practice-skeleton/4"}}), encoding="utf-8")
            (base / "teacher" / "tickets.md").write_text("ok\n", encoding="utf-8")
            (base / "teacher" / "assessment.md").write_text("ok\n", encoding="utf-8")
            (teacher / "tickets" / "p1.toml").write_text(
                "schema = 'practice-tickets/2'\n" + "[[ticket]]\n" * 30, encoding="utf-8")
        else:
            (base / "student" / "practice.ipynb").write_text('{"cells": []}', encoding="utf-8")
            (base / "teacher" / "practice.ipynb").write_text('{"cells": []}', encoding="utf-8")
            (base / "teacher" / "manifest.json").write_text(
                json.dumps({"skeleton": {"schema": "practice-skeleton/2"}}), encoding="utf-8")
    return bv, student, teacher


def test_n6_build_versions_outputs_guard(tmp_path):
    """I10/N6: `_check_outputs` зелёный на /4-дереве; role solution, placeholder≠3, «Шаг », teacher≠student, банк≠30 — red."""
    bv, student, teacher = _fake_versions_tree(tmp_path / "ok")
    bv._check_outputs(student, teacher)                          # контроль: согласованное дерево проходит

    def mutate_student(name, fn):
        _bv, st, th = _fake_versions_tree(tmp_path / name)
        path = th / "practices" / "p1" / "student" / "practice.ipynb"
        nb = json.loads(path.read_text(encoding="utf-8"))
        fn(nb["cells"])
        path.write_text(json.dumps(nb), encoding="utf-8")
        with pytest.raises(SystemExit):
            bv._check_outputs(st, th)

    mutate_student("role-solution", lambda cells: cells[5]["metadata"]["practice"].update(role="solution"))
    mutate_student("placeholder-count", lambda cells: cells[5]["metadata"].update(tags=[]))
    mutate_student("step-word", lambda cells: cells[0].update(source=cells[0]["source"] + "\nШаг L1\n"))
    mutate_student("student-number", lambda cells: cells[0].update(source=cells[0]["source"] + "\n12\n"))

    _bv, st, th = _fake_versions_tree(tmp_path / "teacher-mismatch")
    path = th / "practices" / "p1" / "teacher" / "practice.ipynb"
    nb = json.loads(path.read_text(encoding="utf-8"))
    nb["cells"][0]["source"] = "# Другой открыватель\n"
    path.write_text(json.dumps(nb), encoding="utf-8")
    with pytest.raises(SystemExit):
        bv._check_outputs(st, th)

    _bv, st, th = _fake_versions_tree(tmp_path / "bank-29")
    tfile = th / "tickets" / "p1.toml"
    tfile.write_text("schema = 'practice-tickets/2'\n" + "[[ticket]]\n" * 29, encoding="utf-8")
    with pytest.raises(SystemExit):
        bv._check_outputs(st, th)


@pytest.mark.parametrize("tag", ["solution", "check", "discussion"])
def test_n7_v4_tag_removes_cell_regardless_of_role(kit, tag):
    """N7: в /4 тег solution/check/discussion делает ячейку teacher-only и при role = starter."""
    env = S.env_practice()
    nb = json.loads(json.dumps(kit["nb"]))
    k1 = next(i for i, c in enumerate(nb["cells"])
              if c.get("metadata", {}).get("practice", {}).get("id") == "K1")
    nb["cells"].insert(k1 + 2, {"cell_type": "code", "id": "n7-tagged", "execution_count": None,
                                "metadata": {"practice": {"role": "starter"}, "tags": [tag]},
                                "outputs": [], "source": "print(1)\n"})
    analysis = env.analyze_practice(nb)
    idx = next(i for i, c in enumerate(nb["cells"]) if c.get("id") == "n7-tagged")
    assert idx in analysis["removed"], tag
    student, _report = env.student_notebook(nb)
    assert all(c.get("id") != "n7-tagged" for c in student["cells"])


def test_n8_v4_c1_and_c2_detectors(kit, tmp_path):
    """I6/N8: число из numbers.json в DATA.md — BuildError (C.1); z_test_props( в code-ячейке студента — BuildError (C.2)."""
    env = S.env_practice()
    rows = {row["key"]: row for row in kit["numbers"]}
    number = rows["rows_raw"]["text"]

    nb = json.loads(json.dumps(kit["nb"]))
    nb["cells"][1]["source"] = _src(nb["cells"][1]) + f"\n\n{number}\n"
    analysis = env.analyze_practice(nb)
    with pytest.raises(env.BuildError, match="утечка эталона"):
        env.check_student(nb, analysis, key_dir=kit["out"] / "data")
    copy = _copy_skeleton(tmp_path / "data-number")
    p = copy / "text" / "DATA.md"
    p.write_text(p.read_text(encoding="utf-8") + f"\n\n{number}\n", encoding="utf-8")
    r = V.validate(copy)
    assert any("вне allowed_constants ∪ ORG_CONSTANTS" in i.reason for i in r.errors), [i.reason for i in r.errors]

    student = json.loads(json.dumps(kit["student"]))
    student["cells"][5]["source"] = "z_test_props(1, 2, 3, 4)\n"
    s_analysis = env.analyze_practice(student)
    with pytest.raises(env.BuildError, match="имя в student не определено"):
        env.check_student(student, s_analysis, key_dir=kit["out"] / "data")


def test_r2_1_assessment_v_rule_unique_for_all_81_vectors():
    """R2-1: V-таблица assessment.md неоднозначна не бывает — для всех 3^4 векторов ровно один уровень."""
    from itertools import product
    text = (SKEL / "assessment.md").read_text(encoding="utf-8")
    vpart = text.split("## V — голос")[1]
    assert "| 2 | нет нулей и не более одной единицы |" in vpart
    assert "| 1 | иначе, если нулей не больше одного |" in vpart
    assert "| 0 | иначе |" in vpart

    def v_level(vec):
        zeros = vec.count(0)
        units = vec.count(1)
        if zeros == 0 and units <= 1:
            return 2
        if zeros <= 1:
            return 1
        return 0

    seen = set()
    for vec in product((0, 1, 2), repeat=4):
        level = v_level(vec)
        assert level in (0, 1, 2)
        seen.add(level)
    assert seen == {0, 1, 2}
    # спорный вектор: два нуля и две единицы даёт ровно 0
    assert v_level((0, 0, 1, 1)) == 0


def test_n10_k3_discussion_is_about_library_not_ab_verdict(kit):
    """N10: K3.discussion не содержит выводов A/B по case.expect и case.next_step; контекст-блоки прежние."""
    templates = tomllib.loads((KIT / "cases" / CASE / "llm" / "templates.toml").read_text(encoding="utf-8"))
    by_id = {b["id"]: b["text"] for b in templates["block"]}
    k3 = by_id["K3.discussion"]
    for placeholder in ("{{case.expect_primary}}", "{{case.expect_guard}}", "{{case.expect_ni}}",
                        "{{case.next_step}}"):
        assert placeholder not in k3, placeholder
    assert "{{case.expect" not in k3
    assert "пересчитать карту покрытия при смене метрики" in k3
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    assert set(by_id) == set(skel["context_blocks"])
    assert "{{case.next_step}}" not in k3 and "{{case.expect" not in k3
    # в собранной teacher-версии разбор K3 не содержит значений A/B-ветвления
    cells = kit["nb"]["cells"]
    k3_start = next(i for i, c in enumerate(cells)
                    if c.get("metadata", {}).get("practice", {}).get("id") == "K3")
    disc = _src(cells[k3_start + 4])
    case = tomllib.loads((KIT / "cases" / CASE / "case.toml").read_text(encoding="utf-8"))
    for key in ("if_primary_significant", "if_harm_missed", "if_ni_proven", "next_step_rollout"):
        assert case["context"][key] not in disc, key
