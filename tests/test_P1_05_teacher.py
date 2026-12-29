"""P1-05: Teacher-версия П1 — ссылки вместо теории, рубрики в языке студента (specs/P1-05.md §4.3, I5).

В текстовых ячейках teacher-сборки нет пересказа теории (маркеры `\\nabla`, `\\Sigma`, `O_p`, «Слуцкого»).
Каждая ссылка «лекция 02, ячейка `<id>`, раздел «<название>»» разрешается: id есть в ноутбуке лекции 02/03,
заголовок раздела совпадает с текстом ячейки. Рубрики: четыре обязательных аспекта, без чисел вне
allowed_constants; названия аспектов совпадают с CRIT.md.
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
from practice_kit import schema as S     # noqa: E402

KIT = ROOT / "practice-kit"
SKEL = KIT / "skeletons" / "p1-clt-delta"
CASE = "p1-clt-delta-ecom"
COURSE = ROOT / "1. Дизайн и анализ экспериментов"
THEORY_MARKERS = ("\\nabla", "\\Sigma", "O_p", "Слуцкого")
ASPECTS = ["Выбор подхода и основание", "Условия применимости", "Артефакт", "Решение и следующий шаг"]


@pytest.fixture(scope="module")
def kit(tmp_path_factory):
    out = tmp_path_factory.mktemp("p1_05_teacher") / "kit"
    B.build(CASE, out=out, reviewer="tests/test_P1_05_teacher.py")
    return {"nb": json.loads((out / "practice.ipynb").read_text(encoding="utf-8"))}


def _src(cell):
    return cell["source"] if isinstance(cell["source"], str) else "".join(cell["source"])


def _markdown(kit):
    return "\n".join(_src(c) for c in kit["nb"]["cells"] if c["cell_type"] == "markdown")


def _norm(text):
    return re.sub(r"\s+", " ", text).strip().lower()


def _lecture(number):
    path = next(COURSE.glob(f"{int(number):02d}. */lecture.ipynb"))
    return json.loads(path.read_text(encoding="utf-8"))


def _cells_by_id(nb):
    out = {}
    for cell in nb["cells"]:
        cid = cell.get("id") or (cell.get("metadata") or {}).get("id")
        if cid:
            out[cid.lower()] = _norm(_src(cell))
    return out


QUOTED_RX = re.compile(r"«(?:[^«»]|«[^«»]*»)*»")
REF_RX = re.compile(r"лекц(?:ия|ию)\s+0?([23])\s*,\s*(?:ячейк[ау]\s+)?`([^`]+)`([^.;]*)")


def _references(md):
    text = _norm(md)
    refs = []
    for m in REF_RX.finditer(text):
        lecture, cid, tail = m.group(1), m.group(2), m.group(3)
        tail = tail.split("|")[0].split("лекция")[0].split("лекцию")[0]
        titles = [q[1:-1] for q in QUOTED_RX.findall(tail)]
        refs.append((lecture, cid, titles))
    return refs


def test_no_theory_restatement_in_teacher_markdown(kit):
    md = _markdown(kit)
    for marker in THEORY_MARKERS:
        assert marker not in md, marker
    # нет и характерных формул/определений из лекции
    for needle in ("\\nabla g", "\\Sigma", "O_p", "теорема Слуцкого"):
        assert needle not in md, needle


def test_references_resolve_to_lecture_cells_and_sections(kit):
    refs = _references(_markdown(kit))
    assert len(refs) >= 4, refs
    cache = {}
    for lecture, cid, titles in refs:
        if lecture not in cache:
            cache[lecture] = _cells_by_id(_lecture(int(lecture)))
        cells = cache[lecture]
        assert cid in cells, (lecture, cid)
        for title in titles:
            assert _norm(title) in cells[cid], (lecture, cid, title)


def test_m_delta_is_navigator_card(kit):
    nav = next(c for c in kit["nb"]["cells"] if c.get("metadata", {}).get("practice", {}).get("id") == "M-delta")
    text = _src(nav)
    assert "Value absolute" in text and "Ratio absolute" in text and "non-inferiority" in text
    assert "Таблица «Когда какой метод»" in text
    assert "l02-delta-method" in text and "vis30-02-t-R-nEelZILGkU" in text
    assert "X_i" in text and "Y_i" in text
    # это карточка (три строки), а не пересказ: нет вывода формул
    assert text.count("| ") >= 3 and len(text) < 3500


def test_rubrics_four_aspects_and_numbers(kit):
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    allowed = {float(x) for x in skel["allowed_constants"]}
    crit = (SKEL / "text" / "CRIT.md").read_text(encoding="utf-8")
    for aspect in ASPECTS:
        assert aspect in crit
        assert f"**{aspect}.**" in crit
    steps = [b for b in skel["block"] if "step" in b]
    assert len(steps) == 5
    for block in steps:
        rubric = (SKEL / block["step"]["rubric"]).read_text(encoding="utf-8")
        assert rubric.startswith("# Рубрика шага «")
        assert rubric.count("\n| **") == 4, block["id"]
        rows = [line for line in rubric.splitlines() if line.startswith("| **")]
        got_aspects = [line.split("**")[1] for line in rows]
        assert got_aspects == ASPECTS, (block["id"], got_aspects)
        for label in ("Не достигнут", "Частично", "Достигнут"):
            assert label in rubric
        for tok, value, _line in S.number_tokens(rubric):
            assert value in allowed or tok in S.ORG_CONSTANTS, (block["id"], tok)
        # язык «что видно в ноутбуке»
        assert "В ноутбуке" in rubric or "в ноутбуке" in rubric


def test_theory_markers_not_in_any_teacher_template_block(kit):
    """templates.toml — источник текстов разбора; маркеров теории нет и в нём."""
    tpl = (KIT / "cases" / CASE / "llm" / "templates.toml").read_text(encoding="utf-8")
    for marker in THEORY_MARKERS:
        assert marker not in tpl
    # каждая ссылка из шаблонов разрешается в ноутбуке лекции
    refs = _references(tpl)
    assert refs
    for lecture, cid, titles in refs:
        cells = _cells_by_id(_lecture(int(lecture)))
        assert cid in cells, cid
        for title in titles:
            assert _norm(title) in cells[cid], (cid, title)
