"""P1-05 / P1-07-3: Teacher-версия П1 — теория не пересказана, рубрики в языке студента.

I1/I2 (макет «аналитик в ноутбуке», ссылки на разделы лекции, фигуры) — в tests/test_P1_07_teacher.py.
Здесь осталось то, что туда не перенесено: в markdown teacher нет пересказа теории; M-delta — проза
со ссылками на все разделы лекции 02, а не таблица-навигатор; рубрики — четыре критерия × три уровня
в шапке заказчика (В-7), третий критерий — «Объяснение и подача (артефакты: …)», числа рубрик —
только allowed_constants ∪ ORG; в шаблонах кейса маркеров теории нет.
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


@pytest.fixture(scope="module")
def kit(tmp_path_factory):
    out = tmp_path_factory.mktemp("p1_05_teacher") / "kit"
    B.build(CASE, out=out, reviewer="tests/test_P1_05_teacher.py")
    return {"nb": json.loads((out / "practice.ipynb").read_text(encoding="utf-8"))}


def _src(cell):
    return cell["source"] if isinstance(cell["source"], str) else "".join(cell["source"])


def _markdown(kit):
    return "\n".join(_src(c) for c in kit["nb"]["cells"] if c["cell_type"] == "markdown")


def test_no_theory_restatement_in_teacher_markdown(kit):
    md = _markdown(kit)
    for marker in THEORY_MARKERS:
        assert marker not in md, marker
    # нет и характерных формул/определений из лекции
    for needle in ("\\nabla g", "\\Sigma", "O_p", "теорема Слуцкого"):
        assert needle not in md, needle


def test_m_delta_is_prose_with_section_links(kit):
    """M-delta — абзац прозы со ссылками на разделы лекции 02 (относительные href), а не таблица-навигатор."""
    nav = next(c for c in kit["nb"]["cells"]
               if ((c.get("metadata") or {}).get("practice") or {}).get("id") == "M-delta")
    text = _src(nav)
    hrefs = re.findall(r"\]\(((?:[^()\s]|\([^()\s]*\))+)\)", text)
    assert set(hrefs) == {R.resolve(ref_id) for ref_id in R.load_refs()}, hrefs
    assert len(hrefs) == 7
    assert "https://" not in text and "http://" not in text
    assert "{{" not in text and "}}" not in text
    assert not any(line.lstrip().startswith("|") for line in text.splitlines()), "таблица ссылок запрещена"
    assert "Когда какой метод" in text
    assert "X_i" in text and "Y_i" in text
    assert len(text) < 3500


def test_rubrics_four_aspects_and_numbers(kit):
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    allowed = {float(x) for x in skel["allowed_constants"]}
    crit = (SKEL / "text" / "CRIT.md").read_text(encoding="utf-8")
    assert "базовое требование" in crit.lower()
    assert "**Объяснение и подача (артефакты: таблицы, график, записка)**" in (
        SKEL / "rubrics" / "data-prep.md").read_text(encoding="utf-8")
    steps = [b for b in skel["block"] if "step" in b]
    assert len(steps) == 5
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


def test_theory_markers_not_in_any_teacher_template_block():
    """templates.toml — источник текстов разбора; маркеров теории нет и в нём."""
    tpl = (KIT / "cases" / CASE / "llm" / "templates.toml").read_text(encoding="utf-8")
    for marker in THEORY_MARKERS:
        assert marker not in tpl, marker
