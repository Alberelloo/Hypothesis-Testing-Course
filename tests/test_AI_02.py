"""Тесты AI-02: разминка П5 (бывшая П6, байес) — набор bank/05b-p6-bayes.md (specs/AI-02.md, AI02-INV-1…7).

Читают рабочее дерево (новый файл набора); детекторы и разбор — tests/ai_bank_helpers.py (AI-01, без правки).
INV-6 собирает сайт во временную папку (exec_helpers.build_site, dest=tmp); сборка занимает секунды,
поэтому маркера slow нет (спека: slow только при сборке > 60 с).
"""
import re

import pytest

import ai_bank_helpers as H
from exec_helpers import build_site

NAME = "05b-p6-bayes.md"
PATH = H.set_path(NAME)
EXPECTED_CORRECT = ["B", "D", "A", "C"]
H1 = "# Разминка к П5: что даёт байесовский A/B-тест"
SEM_FOLDER = f"{H.C1}/П5. Байесовские AB тесты"
L13_FOLDER = f"{H.C1}/13. Байесовские AB тесты"
ALLOWED_L13_HEADINGS = {
    "Сравнение байесовского и частотного A/B-тестирования", "Байесовский A/B на конверсиях",
    "Байесовский A/B на выручке", "Байесовская статистика", "Байесовский и частотный подходы",
}
SET_NAME_RE = re.compile(r"0\d[a-z]?-.+\.md")


@pytest.fixture(scope="module")
def S():
    assert PATH.is_file(), f"нет файла {PATH}"
    return H.parse_set(PATH)


# ---------------------------------------------------------------- AI02-INV-1 (критерии 1–2)
def test_inv1_four_questions_four_options_one_correct_fixed_letters(S):
    qs = S["questions"]
    assert [q["k"] for q in qs] == [1, 2, 3, 4], [q["k"] for q in qs]
    for q in qs:
        assert q["opt_letters"] == list(H.LETTERS), f"вопрос {q['k']}: варианты {q['opt_letters']}"
        assert q["n_details"] == 1 and "<summary>Ответ и разбор</summary>" in q["details"]
        assert "**Условия:**" in q["details"], f"вопрос {q['k']}: нет «**Условия:**»"
    assert [q["correct"] for q in qs] == EXPECTED_CORRECT


def test_inv1_header_lines(S):
    lines = S["text"].splitlines()
    assert lines[0] == H1
    assert S["seminar"] == "П5"
    assert lines[2] == S["sem_line"]
    assert re.fullmatch(r"> \*\*Семинар:\*\* \[П5\]\([^)]+\) · \*\*Занятия:\*\* 13 · \*\*Время:\*\* 10–12 минут",
                        lines[2]), lines[2]
    assert lines[4] == "[← Банк разминок](index.md)"
    url = H.D3_LINK.findall(lines[2])
    assert len(url) == 1 and H.d3_folder(url[0]) == SEM_FOLDER, url


def test_inv1_wrong_options_fields_and_ids(S):
    for q in S["questions"]:
        want = sorted(set(H.LETTERS) - {q["correct"]})
        assert sorted(q["wrong"]) == want, f"вопрос {q['k']}: «неверно» {sorted(q['wrong'])}, нужно {want}"
        for letter, w in q["wrong"].items():
            assert w["misconception"], f"вопрос {q['k']} {letter}: нет *Заблуждение:*"
            parts = [s.strip() for s in re.split(r";", w["source"])]
            assert parts and all(H.SOURCE_STRICT.fullmatch(s) for s in parts), \
                f"вопрос {q['k']} {letter}: источник {w['source']!r}"
            assert w["id"] and re.fullmatch(r"MC-bayes-[1-5][a-d]", w["id"]), w["id"]
            assert w["id"] == f"MC-bayes-{q['k']}{letter.lower()}", w["id"]
        assert "**Где разобрано:**" in q["details"]


def test_inv1_ids_unique_in_bank():
    ids = H.all_ids()
    seen = [i for _, i in ids]
    dup = sorted({i for i in seen if seen.count(i) > 1})
    assert not dup, f"повторяющиеся ID: {dup}"
    assert sum(1 for n, _ in ids if n == NAME) == 12


# ---------------------------------------------------------------- AI02-INV-2 (критерий 3)
def test_inv2_numbers_rule(S):
    bad = {q["k"]: H._number_violations(q["block"]) for q in S["questions"]}
    bad = {k: v for k, v in bad.items() if v}
    assert not bad, f"числа без опоры в условии: {bad}"


def test_inv2_detectors_zero(S):
    t = S["text"]
    hits = [m.group(0) for rx in (H.R1, H.RB, H.OLD_RE) for m in rx.finditer(t)]
    hits += [s for s in H.FORBIDDEN_SUBSTR if s in t]
    assert not hits, hits


def test_inv2_product_of_probabilities_not_written(S):
    """В4: 0.9 и 0.2 — только в условии и дистракторе вопроса 4; произведение не печатается."""
    assert "0.18" not in S["text"] and "0,18" not in S["text"]


def test_inv2_selfcheck_number_detector():
    bad = ("## Вопрос 1. X\n\nУсловие с 0.95 и Beta(23, 77).\n\n- **A.** 0.05\n- **B.** 23\n"
           "- **C.** c\n- **D.** d\n*Источник:* занятие 13, «Байесовская статистика» 0.9\n")
    assert H._number_violations(bad) == ["0.05"]
    ok = bad.replace("- **A.** 0.05", "- **A.** 0.95")
    assert H._number_violations(ok) == []


# ---------------------------------------------------------------- AI02-INV-3 (критерии 4–5)
def test_inv3_section_refs_resolve(S):
    refs = H.section_refs(S["text"])
    assert refs, "ссылок «занятие NN, «Раздел»» нет"
    assert {k for _, k, _ in refs} == {"13"}, refs
    assert {n for _, _, n in refs} <= ALLOWED_L13_HEADINGS, {n for _, _, n in refs}
    errs = H.inv2_errors_worktree(S["text"])
    assert not errs, "\n".join(errs)


def test_inv3_d3_urls_existing_course1_folders(S):
    urls = H.D3_LINK.findall(S["text"])
    assert urls
    bad = [u for u in urls if not (H.d3_folder(u).startswith(H.C1 + "/") and (H.ROOT / H.d3_folder(u)).is_dir())]
    assert not bad, bad
    for q in S["questions"]:
        assert [H.d3_folder(u) for u in q["where_urls"]] == [L13_FOLDER], q["where_urls"]


def test_inv3_header_lessons_equal_where_and_precede_seminar(S):
    where = set().union(*(q["where_lessons"] for q in S["questions"]))
    assert S["header_lessons"] == {"13"} == where, (S["header_lessons"], where)
    order = H.course_order()
    assert "П5" in order and len(order) == len(set(order)), order
    mentioned = where | {k for _, k, _ in H.section_refs(S["text"])}
    mentioned |= set(re.findall(r"занятие (\d\d|П\d)\b", S["text"]))
    late = [n for n in mentioned if n not in order or order.index(n) >= order.index("П5")]
    assert not late, late


# ---------------------------------------------------------------- AI02-INV-4 (критерий 6, INV-4 ADR)
def test_inv4_no_ai_instructions(S):
    assert not H.AI_RE.findall(S["text"])


# ---------------------------------------------------------------- AI02-INV-5 (критерии 7–8)
def test_inv5_misconceptions_unique_vs_other_sets(S):
    mine = [w["misconception"] for q in S["questions"] for w in q["wrong"].values()]
    assert len(mine) == 12
    others = set()
    for n in H.bank_sets():
        if n != NAME:
            others |= {x.strip().casefold() for x in H.misconceptions(H.set_path(n).read_text(encoding="utf-8"))}
    assert "05a-p5-clusters.md" in H.bank_sets() and others, "в других наборах заблуждений не найдено"
    clash = [m for m in mine if m.strip().casefold() in others]
    assert not clash, clash
    assert len({m.casefold() for m in mine}) == len(mine)


def test_inv5_correct_not_longest_in_more_than_two(S):
    strict = []
    for q in S["questions"]:
        lens = {L: len(t) for L, t in q["opts"].items()}
        c = lens[q["correct"]]
        if all(c > v for L, v in lens.items() if L != q["correct"]):
            strict.append(q["k"])
    assert len(strict) <= 2, f"правильный строго самый длинный в вопросах {strict}"


# ---------------------------------------------------------------- AI02-INV-6 (критерий 9)
def test_inv6_site_has_page_and_nav_after_05a(tmp_path):
    sb = build_site(dest=tmp_path / "site_build")
    assert sb.proc.returncode == 0, sb.proc.stderr[-2000:]
    assert (sb.out / "docs/course-1/bank" / NAME).is_file()
    yml = (sb.out / "mkdocs.yml").read_text(encoding="utf-8").splitlines()
    want = f'    - "Разминки · {H1[2:]}": course-1/bank/{NAME}'
    assert want in yml, [ln for ln in yml if "bank" in ln]
    i05a = [i for i, ln in enumerate(yml) if ln.endswith("course-1/bank/05a-p5-clusters.md")]
    assert len(i05a) == 1 and i05a[0] < yml.index(want), [ln for ln in yml if "bank" in ln]


# ---------------------------------------------------------------- AI02-INV-7 (критерий 10, INV-12 покрытие)
def test_inv7_bank_covers_all_seminars():
    sems = set()
    files = [p for p in sorted(H.BANK_DIR.glob("*.md")) if SET_NAME_RE.fullmatch(p.name)]
    assert NAME in {p.name for p in files}
    for p in files:
        line = next((ln for ln in p.read_text(encoding="utf-8").splitlines() if ln.startswith("> **Семинар:**")), "")
        found = re.findall(r"\[(П\d)\]", line)
        assert found, f"{p.name}: нет семинара в строке «> **Семинар:**»"
        sems |= set(found)
    assert sems == {f"П{i}" for i in range(1, 8)}, sorted(sems)
