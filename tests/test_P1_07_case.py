"""P1-07-2b (I3): student-версия П1 — открытая постановка и честные критерии.

I3 (specs/P1-07.md §8): student = 8 ячеек, 4 открывателя = teacher; в brief есть дата/длительность/пороги
словами, согласованные с `plan.json`; нет `{{n.`, нет HINTS; CRIT = 4 критерия + базовое требование,
без «условия применимости»; «артефакт» — только в связи с базовым требованием.
"""
import json
import re
import sys
import tomllib
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from practice_kit import build as B      # noqa: E402

CASE = "p1-clt-delta-ecom"
KIT = ROOT / "practice-kit"
SKEL = KIT / "skeletons" / "p1-clt-delta"
CASE_DIR = KIT / "cases" / CASE
HINTS = ["дубл", "обеих группах", "пересечени", "дельта-метод", "z-тест", "srm", "mde",
         "хи-квадрат", "non-inferiority"]


def _src(cell):
    return cell["source"] if isinstance(cell["source"], str) else "".join(cell["source"])


@pytest.fixture(scope="module")
def kit(tmp_path_factory):
    out = tmp_path_factory.mktemp("p1_07_case") / "kit"
    B.build(CASE, out=out, reviewer="tests/test_P1_07_case.py")
    load = lambda name: json.loads((out / name).read_text(encoding="utf-8"))   # noqa: E731
    return {"out": out, "nb": load("practice.ipynb"), "student": load("student/practice.ipynb"),
            "plan": load("data/plan.json"), "numbers": load("numbers.json")}


def _case():
    return tomllib.loads((CASE_DIR / "case.toml").read_text(encoding="utf-8"))


# ---------------------------------------------------------------- I3: student = 8 ячеек
def test_i3_student_eight_cells_and_four_openers_equal_teacher(kit):
    st, nb = kit["student"]["cells"], kit["nb"]["cells"]
    assert len(st) == 8
    for i in range(4):
        assert st[i]["cell_type"] == "markdown"
        assert _src(st[i]) == _src(nb[i])
    assert _src(st[4]) == "# Решение\n"
    for cell in st[5:]:
        assert cell["cell_type"] == "code" and _src(cell) == ""
        assert cell["metadata"]["practice"] == {"role": "task", "field": "solution"}
        assert cell["metadata"]["tags"] == ["placeholder"]


# ---------------------------------------------------------------- I3: brief ↔ plan.json
def test_i3_brief_conditions_words_agree_with_plan(kit):
    case = _case()
    brief, plan = case["brief"], kit["plan"]
    # дата — словами и с днём недели; plan.json хранит ISO-дату
    start = date.fromisoformat(plan["start_date"])
    assert (start.day, start.month, start.year, start.weekday()) == (7, 9, 2026, 0)
    assert "седьмого сентября две тысячи двадцать шестого года (понедельник)" in brief
    assert plan["days"] == 14 and "четырнадцать дней" in brief
    assert plan["threshold_a"] == 3000 and "от трёх тысяч рублей" in brief
    assert plan["threshold_b"] == 1500 and "от полутора тысяч рублей" in brief
    # B4 — легенда заказчика дословно; B6 — окно и пороги прозой; оплата ниже порога — выбор покупателя
    for sentence in (
        "На маркетплейсе есть механика предоплаты — на некоторые товары, начиная с какого-то лимита, "
        "пользователь обязан сначала оплатить товар, прежде чем совершить заказ.",
        "Механика привязана к сумме выкупа.",
        "Для новых пользователей по умолчанию одинаковые критерии этой суммы.",
        "Мы решаем проверить механику: снизить порог, чтобы пользователи легче и безболезненнее оформили "
        "первый заказ и начали путь покупателя. Вводим тест и проверяем метрики.",
        "по выбору покупателя",
        "в плане до старта",
    ):
        assert sentence in brief, sentence
    # student-тексты не используют числовые плейсхолдеры: условия названы словами
    for name in ("I", "DATA", "TASK", "CRIT"):
        text = (SKEL / "text" / f"{name}.md").read_text(encoding="utf-8")
        assert "{{n." not in text, name
    for cell in kit["student"]["cells"]:
        assert "{{" not in _src(cell) and "}}" not in _src(cell)


def test_i3_no_hints_in_student_texts(kit):
    case = _case()
    texts = {"brief": case["brief"], **case["context"]}
    for name in ("I", "DATA", "TASK", "CRIT"):
        texts[name] = (SKEL / "text" / f"{name}.md").read_text(encoding="utf-8")
    for name, text in texts.items():
        low = text.lower()
        for word in HINTS:
            # латинские аббревиатуры — целым словом: srm_threshold/mde_abs_plan — ключи плана
            pattern = rf"(?<![a-z_]){re.escape(word)}(?![a-z_])" if word.isascii() else re.escape(word)
            assert not re.search(pattern, low), (name, word)
    # задание — открытая постановка, без старой «сводки за минуту»
    task = (SKEL / "text" / "TASK.md").read_text(encoding="utf-8")
    assert "сводк" not in task.lower() and "за минуту" not in task.lower()
    assert "замерить эффект" in task
    assert "отчёт для бизнес-заказчика" in task.lower()
    assert "на месяц при текущем потоке" in task.lower()


def test_i3_crit_four_criteria_and_basic_requirement(kit):
    crit = _src(kit["student"]["cells"][3])
    low = crit.lower()
    assert "базовое требование" in low
    assert "не оценивается" in low and "сохранёнными выводами" in low
    numbered = re.findall(r"(?m)^\s*(\d)\.\s+", crit)
    assert numbered == ["1", "2", "3", "4"]
    for word in ("подход", "решение", "объяснение", "процесс"):
        assert word in low, word
    # намёков-условий в student-критериях нет (B8)
    assert "условия применимости" not in low
    # «артефакт» допустим только в связи с базовым требованием (или отсутствует)
    for line in crit.splitlines():
        if "артефакт" in line.lower():
            assert "базов" in line.lower(), line
