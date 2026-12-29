"""P1-03: новый контракт `practice-skeleton/4` — минимальный студенческий ноутбук П1 (ADR 0058).

Инварианты (P3-I1, I7, I8):
  I1  константы /4 и паритет с env/practice.py; все прочие каркасы — /2;
  I7  словарь данных: каждая колонка student/data/*.csv и каждый ключ plan.json названы в data-ячейке;
      каждый `токен` вида [a-z_]+ — колонка, ключ, файл или `data/`; слова зерна из domain.toml есть;
  I8  задание — ровно 5 пунктов верхнего уровня в порядке модулей; пункт i содержит ключевое слово модуля i;
      вводная фраза — «Решение → основание → условия → следующий шаг».
"""
import csv
import json
import re
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from practice_kit import build as B      # noqa: E402
from practice_kit import schema as S     # noqa: E402

KIT = ROOT / "practice-kit"
SKEL = KIT / "skeletons" / "p1-clt-delta"
CASE = "p1-clt-delta-ecom"
DOMAIN = KIT / "domains" / "ecom-marketplace" / "domain.toml"
KEYWORDS = ["логи", "планом", "эффект", "график", "денег"]


def _src(cell):
    src = cell.get("source") or ""
    return src if isinstance(src, str) else "".join(src)


def _cell_kind(student, kind):
    return next(c for c in student["cells"]
                if ((c.get("metadata") or {}).get("practice") or {}).get("kind") == kind)


def test_i1_contract():
    """P3-I1: P1 — /4; константы /4 совпадают с env; /2 и /3 заморожены; все прочие каркасы — /2."""
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    assert skel["schema"] == "practice-skeleton/4"
    env = S.env_practice()
    assert S.SCHEMA_V4 == "practice-skeleton/4"
    assert S.KINDS_V4 == ("brief", "data", "task", "criteria", "case")
    assert S.KINDS_V4 == tuple(env.KINDS_V4)
    assert S.STUDENT_KINDS_V4 == ("brief", "data", "task", "criteria")
    assert S.STUDENT_KINDS_V4 == tuple(env.STUDENT_KINDS_V4)
    assert S.ROLES_V4 == S.ROLES_V3 == ("method", "tool")
    assert S.TOP_KEYS_V4 == S.TOP_KEYS_V3 and S.PHASE_KEYS_V4 == S.PHASE_KEYS_V3
    assert S.SOLUTION_FIELD_TITLE == "# Решение" and S.SOLUTION_FIELD_CELLS == 3
    assert S.PROCESS_MARKERS_V4 == (
        "билет", "дедлайн", "защит", "сдач", "пересдач", "апелляц", "лог сессии", "ваш ответ", "эталон",
        "рубрик", "не достигнут", "частично", "достигнут",
    )
    assert S.STEP_STRUCTURE_RX_V4 == r"(?m)^#{1,6}\s*Шаг\b|\bШаг\s+[A-ZА-Я]?\d+\b|\b[LAK]\d\b"
    # /2 и /3 — прежние значения
    assert S.SCHEMA == "practice-skeleton/2" and S.SCHEMA_V3 == "practice-skeleton/3"
    assert S.KINDS == ("self", "warmup", "intro", "checkpoint", "wrapup")
    assert S.KINDS_V3 == ("brief", "ticket", "case", "submission")
    assert tuple(env.KINDS) == S.KINDS and tuple(env.KINDS_V3) == S.KINDS_V3
    assert env.ROLES_V3 == ("task", "starter", "solution", "check", "discussion")
    for path in S.skeleton_paths():
        schema = tomllib.loads(path.read_text(encoding="utf-8")).get("schema")
        if path.parent == SKEL:
            assert schema == "practice-skeleton/4", path
        else:
            assert schema == "practice-skeleton/2", (path, schema)


@pytest.fixture(scope="module")
def kit(tmp_path_factory):
    out = tmp_path_factory.mktemp("p1_03") / "kit"
    summary = B.build(CASE, out=out, reviewer="tests/test_P1_03.py")
    load = lambda name: json.loads((out / name).read_text(encoding="utf-8"))   # noqa: E731
    return {"out": out, "summary": summary, "student": load("student/practice.ipynb")}


def _student_columns(kit):
    out = kit["out"] / "student" / "data"
    cols = set()
    for name in ("visitors", "users", "orders"):
        with (out / f"{name}.csv").open(encoding="utf-8", newline="") as f:
            cols.update(next(csv.reader(f)))
    return cols


def test_i7_data_dictionary(kit):
    """P3-I7: все колонки student/data/*.csv и ключи plan.json названы в data-ячейке студента."""
    text = _src(_cell_kind(kit["student"], "data"))
    cols = _student_columns(kit)
    plan = json.loads((kit["out"] / "student" / "data" / "plan.json").read_text(encoding="utf-8"))
    keys = set(plan)
    assert cols and keys
    for col in sorted(cols):
        assert f"`{col}`" in text, col
    for key in sorted(keys):
        assert f"`{key}`" in text, key
    for token in sorted(set(re.findall(r"`([^`]+)`", text))):
        if re.fullmatch(r"[a-z_]+", token):
            assert token in cols or token in keys or token == "data", token
    # слова зерна из domain.toml (секция генератора ecom-prepay/1): посетитель / пользователь / заказ
    domain = tomllib.loads(DOMAIN.read_text(encoding="utf-8"))
    grains = " ".join(t["grain"] for t in domain["dgp_prepay"]["tables"]).lower()
    for word, stem in (("посетитель", "посетител"), ("пользователь", "пользовател"), ("заказ", "заказ")):
        assert stem in grains, word
        assert stem in text.lower(), word


def test_i8_task_matches_rubrics(kit):
    """P3-I8: в TASK ровно 5 пунктов верхнего уровня; пункт i — ключевое слово модуля i; формат обоснования."""
    text = _src(_cell_kind(kit["student"], "task"))
    items = re.findall(r"(?m)^- (.+)$", text)
    assert len(items) == 5, items
    intro = text.split("\n- ", 1)[0]
    assert "Решение → основание → условия → следующий шаг" in intro
    for item, keyword in zip(items, KEYWORDS):
        assert keyword in item.lower(), (keyword, item)
    types = [b["step"]["type"] for b in tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))["block"]
             if "step" in b]
    assert types == ["data-prep", "validate", "estimate", "present", "decide"]
