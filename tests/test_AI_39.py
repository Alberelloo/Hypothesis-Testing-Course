"""Тесты AI-39: ID заблуждений в наборах банка П1–П4, П7 (specs/AI-39.md, AI39-INV-1…4)."""
import difflib
import re
import subprocess

import pytest

import ai_bank_helpers as H

BASE = "d74dd70"
THEMES = {"01-p1-inference.md": "inference", "02-p2-multiplicity-guardrail.md": "multiplicity",
          "03-p2-power.md": "power", "04-p4-sequential.md": "sequential", "05-p3-trust-clusters.md": "trust",
          "06-p7-decision.md": "decision", "05a-p5-clusters.md": "clusters", "05b-p6-bayes.md": "bayes"}
OLD_SETS = ["01-p1-inference.md", "02-p2-multiplicity-guardrail.md", "03-p2-power.md",
            "04-p4-sequential.md", "05-p3-trust-clusters.md", "06-p7-decision.md"]
ID_FULL = re.compile(r"^MC-[a-z]+-[1-5][a-d]$")
WRONG_LINE = re.compile(r"^- \*\*([A-D]) — неверno\.\*\*".replace("no", "но"))
SUFFIX = re.compile(r" \*ID:\* `([^`]*)`$")


def _names():
    return [p.name for p in H.BANK_DIR.glob("*.md") if re.fullmatch(r"0\d[a-z]?-.+\.md", p.name)]


def _ids_errors(name, text):
    """Ошибки критерия 1 для одного набора."""
    errs, theme = [], THEMES.get(name)
    for k, block in H._questions(text):
        wrong = [l for l in block.splitlines() if WRONG_LINE.match(l)]
        if len(wrong) != 3:
            errs.append(f"{name} в{k}: строк «неверно» {len(wrong)}")
        for l in wrong:
            letter = WRONG_LINE.match(l).group(1).lower()
            if l.count("*ID:*") != 1:
                errs.append(f"{name} в{k}{letter}: число *ID:* != 1")
                continue
            m = SUFFIX.search(l)
            if not m:
                errs.append(f"{name} в{k}{letter}: ID не в конце строки")
            elif not ID_FULL.match(m.group(1)):
                errs.append(f"{name} в{k}{letter}: формат {m.group(1)}")
            elif m.group(1) != f"MC-{theme}-{k}{letter}":
                errs.append(f"{name} в{k}{letter}: ожидался MC-{theme}-{k}{letter}, есть {m.group(1)}")
    return errs


def _uniq_errors(pairs):
    ids = [i for _, i in pairs]
    errs = [f"дубль {i}" for i in sorted(set(ids)) if ids.count(i) > 1]
    themes = {}
    for n, i in pairs:
        themes.setdefault(n, set()).add(i.split("-")[1])
    for n, ts in themes.items():
        if ts != {THEMES.get(n)}:
            errs.append(f"{n}: темы {ts}")
    return errs


def _git_show(name):
    rel = (H.BANK_DIR / name).relative_to(H.ROOT)
    return subprocess.run(["git", "show", f"{BASE}:{rel}"], cwd=H.ROOT, capture_output=True, text=True,
                          encoding="utf-8", check=True).stdout


# AI-41 (specs/AI-41.md, AI41-INV-4): в 05-p3 дописан в конец вопрос 5; база сравнивается по первым len(base) строкам.
APPENDED_Q5 = {"05-p3-trust-clusters.md"}


def _diff_errors(old, new, appended=False):
    errs = []
    a, b = old.splitlines(), new.splitlines()
    if appended:
        tail = b[len(a):]
        if len(tail) < 2 or tail[0] != "" or not tail[1].startswith("## Вопрос 5. "):
            return ["хвост: не начинается с пустой строки и «## Вопрос 5. »"]
        b = b[:len(a)]
    if len(a) != len(b):
        return [f"число строк {len(a)} -> {len(b)}"]
    for i, (x, y) in enumerate(zip(a, b), 1):
        if x == y:
            continue
        if i == 3:
            if x.replace("10–15", "10–12") != y:
                errs.append("строка 3: не по правилу AI-03")
        elif not (WRONG_LINE.match(x) and re.fullmatch(r" \*ID:\* `MC-[a-z]+-[1-5][a-d]`", y[len(x):]) and y.startswith(x)):
            errs.append(f"строка {i}: изменена не по правилу ID")
    return errs


def test_AI39_INV1_completeness_format():
    names = _names()
    assert sorted(names) == sorted(THEMES), names
    errs = []
    for n in names:
        errs += _ids_errors(n, (H.BANK_DIR / n).read_text(encoding="utf-8"))
    assert not errs, errs
    assert sum(1 for n in OLD_SETS for _ in H.ID_RE.findall((H.BANK_DIR / n).read_text(encoding="utf-8"))) == 66


def test_AI39_INV2_unique_and_themes():
    assert not _uniq_errors(H.all_ids())
    assert {i.split("-")[1] for _, i in H.all_ids()} == set(THEMES.values())
    # самопроверка: дубль ID ловится
    p = H.all_ids()
    assert _uniq_errors(p + [p[0]])


def test_AI39_INV3_minimal_edit():
    errs = []
    for n in OLD_SETS:
        errs += _diff_errors(_git_show(n), (H.BANK_DIR / n).read_text(encoding="utf-8"), n in APPENDED_Q5)
    assert not errs, errs
    # самопроверка AI-41: в дописанном наборе подмена слова в базовой части ловится; хвост без «## Вопрос 5. » — тоже
    n5 = next(iter(APPENDED_Q5))
    old5, new5 = _git_show(n5), (H.BANK_DIR / n5).read_text(encoding="utf-8")
    bad5 = new5.replace("город", "регион", 1)  # первое вхождение — в базовой части (вопрос 4)
    assert bad5 != new5 and _diff_errors(old5, bad5, True)
    assert _diff_errors(old5, old5 + "\nлишняя строка\n", True)
    # самопроверка: помимо ID изменено слово
    old = _git_show(OLD_SETS[0])
    new = (H.BANK_DIR / OLD_SETS[0]).read_text(encoding="utf-8")
    bad = new.replace("вычисляется", "считается", 1)
    assert bad != new and _diff_errors(old, bad)


def _viol(text):
    return {k: H._number_violations(b) for k, b in H._questions(text)}


@pytest.mark.parametrize("name", OLD_SETS)
def test_AI39_INV4_detectors(name):
    """D4 — не хуже базы d74dd70 (в 05-p3 вопрос 3 помощник даёт «05» из «обозначение лекции 05» уже в базе);
    R1/RB/OLD_RE и запрещённые подстроки — 0."""
    text = (H.BANK_DIR / name).read_text(encoding="utf-8")
    base, now = _viol(_git_show(name)), _viol(text)
    # AI-41: ключи базы сравниваются как раньше, у дописанных вопросов (новые ключи) нарушений нет
    assert {k: now.get(k) for k in base} == base
    assert all(now[k] == [] for k in set(now) - set(base)), now
    assert name in APPENDED_Q5 or set(now) == set(base)
    bad = []
    for k, block in H._questions(text):
        for rx in (H.R1, H.RB, H.OLD_RE):
            bad += rx.findall(block)
    bad += [s for s in H.FORBIDDEN_SUBSTR if s in text]
    assert not bad, bad
