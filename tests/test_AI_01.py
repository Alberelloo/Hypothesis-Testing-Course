"""Тесты AI-01: разминка П5 (кластеры) — набор bank/05a-p5-clusters.md (specs/AI-01.md, AI01-INV-1…6).

Читают рабочее дерево (новый файл набора), детекторы — копии из tests/ai_bank_helpers.py.
INV-6 собирает сайт во временную папку (exec_helpers.build_site, dest=tmp); сборка занимает секунды,
поэтому маркера slow нет.
"""
import re
from pathlib import Path

import pytest

import ai_bank_helpers as H
from exec_helpers import build_site

NAME = "05a-p5-clusters.md"
PATH = H.set_path(NAME)
EXPECTED_CORRECT = ["C", "A", "D", "B"]
H1 = "# Разминка к П5: мощность и анализ кластерных тестов"
SEM_FOLDER = f"{H.C1}/П5. Кластерные AB тесты на практике"
L12_FOLDER = f"{H.C1}/12. Кластерные AB тесты"


@pytest.fixture(scope="module")
def S():
    assert PATH.is_file(), f"нет файла {PATH}"
    return H.parse_set(PATH)


# ---------------------------------------------------------------- AI01-INV-1 (критерии 1–2)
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
    assert lines[2] == S["sem_line"]
    assert re.fullmatch(r"> \*\*Семинар:\*\* \[П5\]\([^)]+\) · \*\*Занятия:\*\* 12 · \*\*Время:\*\* 10–12 минут",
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
            assert H.SOURCE_STRICT.fullmatch(w["source"]) or all(
                H.SOURCE_STRICT.fullmatch(s.strip()) for s in re.split(r";|/", w["source"])), \
                f"вопрос {q['k']} {letter}: источник {w['source']!r}"
            assert w["id"] and re.fullmatch(r"MC-clusters-[1-5][a-d]", w["id"]), w["id"]
            assert w["id"] == f"MC-clusters-{q['k']}{letter.lower()}", w["id"]
        assert "**Где разобрано:**" in q["details"]


def test_inv1_ids_unique_in_bank():
    ids = H.all_ids()
    seen = [i for _, i in ids]
    dup = sorted({i for i in seen if seen.count(i) > 1})
    assert not dup, f"повторяющиеся ID: {dup}"
    assert sum(1 for n, _ in ids if n == NAME) == 12


# ---------------------------------------------------------------- AI01-INV-2 (критерий 3)
def test_inv2_numbers_rule(S):
    bad = {q["k"]: H._number_violations(q["block"]) for q in S["questions"]}
    bad = {k: v for k, v in bad.items() if v}
    assert not bad, f"числа без опоры в условии: {bad}"


def test_inv2_detectors_zero(S):
    t = S["text"]
    hits = [m.group(0) for rx in (H.R1, H.RB, H.OLD_RE) for m in rx.finditer(t)]
    hits += [s for s in H.FORBIDDEN_SUBSTR if s in t]
    assert not hits, hits


def test_inv2_selfcheck_number_detector():
    bad = ("## Вопрос 1. X\n\nУсловие с 0.02 и 20 городами.\n\n- **A.** 0.05\n- **B.** 20\n"
           "- **C.** c\n- **D.** d\n*Источник:* занятие 12, «Типичные ошибки» 0.9\n")
    assert H._number_violations(bad) == ["0.05"]
    ok = bad.replace("- **A.** 0.05", "- **A.** 0.02")
    assert H._number_violations(ok) == []
    assert H.OLD_RE.search("см. 2.05") and H.RB.search("это безопасно")


# ---------------------------------------------------------------- AI01-INV-3 (критерии 4–5)
def test_inv3_section_refs_resolve(S):
    refs = H.section_refs(S["text"])
    assert refs, "ссылок «занятие NN, «Раздел»» нет"
    assert {k for _, k, _ in refs} == {"12"}, refs
    errs = H.inv2_errors_worktree(S["text"])
    assert not errs, "\n".join(errs)


def test_inv3_d3_urls_existing_course1_folders(S):
    urls = H.D3_LINK.findall(S["text"])
    assert urls
    bad = [u for u in urls if not (H.d3_folder(u).startswith(H.C1 + "/") and (H.ROOT / H.d3_folder(u)).is_dir())]
    assert not bad, bad
    for q in S["questions"]:
        assert [H.d3_folder(u) for u in q["where_urls"]] == [L12_FOLDER], q["where_urls"]


def test_inv3_header_lessons_equal_where_and_precede_seminar(S):
    where = set().union(*(q["where_lessons"] for q in S["questions"]))
    assert S["header_lessons"] == {"12"} == where, (S["header_lessons"], where)
    order = H.course_order()
    assert "П5" in order and len(order) == len(set(order)), order
    late = [n for n in where if n not in order or order.index(n) >= order.index("П5")]
    assert not late, late


def test_inv3_selfcheck_course_order():
    order = H.course_order()
    assert order[:3] == ["01", "02", "П1"] and order.index("12") < order.index("П5") < order.index("13")


# ---------------------------------------------------------------- AI01-INV-4 (критерий 6, INV-4 ADR)
def test_inv4_no_ai_instructions(S):
    assert not H.AI_RE.findall(S["text"])


def test_inv4_selfcheck_ai_re():
    assert H.AI_RE.search("Спросите ChatGPT")
    assert H.AI_RE.search("агентом")
    assert not H.AI_RE.search("stats-review §2")


# ---------------------------------------------------------------- AI01-INV-5 (критерии 7–8)
def test_inv5_misconceptions_unique_vs_other_sets(S):
    mine = [w["misconception"] for q in S["questions"] for w in q["wrong"].values()]
    assert len(mine) == 12
    others = set()
    for n in H.bank_sets():
        if n != NAME:
            others |= {x.strip().casefold() for x in H.misconceptions(H.set_path(n).read_text(encoding="utf-8"))}
    assert others, "в других наборах заблуждений не найдено"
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


# ---------------------------------------------------------------- AI01-INV-6 (критерий 9)
def test_inv6_site_has_page_and_nav(tmp_path):
    sb = build_site(dest=tmp_path / "site_build")
    assert sb.proc.returncode == 0, sb.proc.stderr[-2000:]
    assert (sb.out / "docs/course-1/bank" / NAME).is_file()
    yml = (sb.out / "mkdocs.yml").read_text(encoding="utf-8").splitlines()
    want = f'    - "Разминки · {H1[2:]}": course-1/bank/{NAME}'
    assert want in yml, [ln for ln in yml if "bank" in ln]
