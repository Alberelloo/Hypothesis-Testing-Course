"""P1-05 / P1-07-3 / P1-09: Teacher-версия П1 — теория на месте, рубрики в языке студента.

I1/I2 (макет «аналитик в ноутбуке», ссылки на разделы лекции, фигуры) — в tests/test_P1_07_teacher.py.
Здесь: теория на месте — ровно шесть нарративов с формулами (A1.n1–n3, K1.n1–n3), в остальном markdown
доллара нет; формулы не выведены («Шаг 1», «выведем», «доказательств», align, cases — нельзя);
рубрики — четыре критерия × три уровня в шапке заказчика, третий критерий — «Объяснение и подача
(артефакты: …)», числа рубрик — только allowed_constants ∪ ORG; маркеров теории нет вне шести формул.
"""
import json
import re
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from practice_kit import build as B      # noqa: E402
from practice_kit import refs as R       # noqa: E402
from practice_kit import schema as S     # noqa: E402

KIT = ROOT / "practice-kit"
SKEL = KIT / "skeletons" / "p1-clt-delta"
CASE = "p1-clt-delta-ecom"
THEORY_MARKERS = ("\\nabla", "\\Sigma", "O_p", "Слуцкого")
ASPECTS = ["Выбор подхода и основание", "Условия применимости",
           "Объяснение и подача (артефакты: таблицы, график, записка)", "Решение и следующий шаг"]
RUBRIC_HEADER = "| Критерий | Что нужно было сделать | Что не нужно | Средне |"
FORMULA_HEADS = {
    "A1.n1": "### SRM: сплит против плана",
    "A1.n2": "### MDE основной доли",
    "A1.n3": "### Дисперсия отношения дельта-методом",
    "K1.n1": "### Основная метрика: конверсия в первый заказ",
    "K1.n2": "### Guardrail: доля регистраций против границы плана",
    "K1.n3": "### Средний чек первого заказа: дельта-метод и наивная SE",
}
FORMULA_REFS = {
    "A1.n1": {"srm-chi2"}, "A1.n2": {"mde"}, "A1.n3": {"delta-example"},
    "K1.n1": {"z-share"}, "K1.n2": {"ni-test", "alt-direction"}, "K1.n3": {"delta-example"},
}


@pytest.fixture(scope="module")
def kit(tmp_path_factory):
    out = tmp_path_factory.mktemp("p1_05_teacher") / "kit"
    B.build(CASE, out=out, reviewer="tests/test_P1_05_teacher.py")
    return {"nb": json.loads((out / "practice.ipynb").read_text(encoding="utf-8"))}


def _src(cell):
    return cell["source"] if isinstance(cell["source"], str) else "".join(cell["source"])


def _markdown(kit):
    return "\n".join(_src(c) for c in kit["nb"]["cells"] if c["cell_type"] == "markdown")


def _blocks():
    doc = json.loads((KIT / "cases" / CASE / "llm" / "blocks.json").read_text(encoding="utf-8"))
    return doc["blocks"]


def test_theory_on_place(kit):
    """P1-09 §4.1: шесть формул — в шести нарративах (A1.n1–n3, K1.n1–n3); в остальном markdown `$` нет."""
    md_cells = [_src(c) for c in kit["nb"]["cells"] if c["cell_type"] == "markdown"]
    formula_cells = [t for t in md_cells if "$" in t]
    assert len(formula_cells) == 6, len(formula_cells)
    refs = R.load_refs()
    for key, head in FORMULA_HEADS.items():
        cell = next((t for t in md_cells if t.startswith(head)), None)
        assert cell is not None, (key, "нет нарратива с заголовком")
        assert "$" in cell, key
        assert cell.count("$$") <= 2, (key, "больше одного $$…$$")
        links = re.findall(r"\[([^\]]+)\]\(((?:[^()\s]|\([^()\s]*\))+)\)", cell)
        got = {(text, href) for text, href in links}
        expected = {(refs[rid]["heading"], R.resolve(rid)) for rid in FORMULA_REFS[key]}
        assert got == expected, (key, got, expected)
    md = _markdown(kit)
    for word in ("Шаг 1", "выведем", "доказательств", "align", "cases"):
        assert word not in md, word


def test_other_markdown_has_no_dollar(kit):
    blocks = _blocks()
    others = [k for k, v in blocks.items() if "$" in str(v) and k not in FORMULA_HEADS]
    assert not others, others
    md_cells = [_src(c) for c in kit["nb"]["cells"] if c["cell_type"] == "markdown"]
    formula_cells = [t for t in md_cells if "$" in t]
    assert len(formula_cells) == 6


def test_rubrics_four_aspects_and_numbers(kit):
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    allowed = {float(x) for x in skel["allowed_constants"]}
    crit = (SKEL / "text" / "CRIT.md").read_text(encoding="utf-8")
    assert "базовое требование" in crit.lower()
    assert "**Объяснение и подача (артефакты: таблицы, график, записка)**" in (
        SKEL / "rubrics" / "data-prep.md").read_text(encoding="utf-8")
    steps = [b for b in skel["block"] if "step" in b]
    assert len(steps) == 4     # P1-10: шаг K3 удалён; rubric decide.md — extra_rubrics (не шаг)
    for block in steps:
        rubric = (SKEL / block["step"]["rubric"]).read_text(encoding="utf-8")
        assert rubric.startswith("# Рубрика шага «")
        assert RUBRIC_HEADER in rubric, block["id"]
        assert rubric.count("\n| **") == 4, block["id"]
        rows = [line for line in rubric.splitlines() if line.startswith("| **")]
        got_aspects = [line.split("**")[1] for line in rows]
        assert got_aspects == ASPECTS, (block["id"], got_aspects)
        for label in ("Что нужно было сделать", "Что не нужно", "Средне"):
            assert label in rubric, (block["id"], label)
        for tok, value, _line in S.number_tokens(rubric):
            assert value in allowed or tok in S.ORG_CONSTANTS, (block["id"], tok)
        # P1-08 §4.2: рубрика — действия «что нужно было сделать», а не язык «что видно в ноутбуке»
        assert "В ноутбуке" not in rubric and "в ноутбуке" not in rubric, block["id"]


def test_theory_markers_only_in_six_formula_blocks():
    r"""templates.toml — источник текстов; \nabla, \Sigma и т. п. — только в шести формульных блоках."""
    blocks = _blocks()
    for key, text in blocks.items():
        for marker in THEORY_MARKERS:
            if marker in str(text):
                assert key in FORMULA_HEADS, (key, marker)
