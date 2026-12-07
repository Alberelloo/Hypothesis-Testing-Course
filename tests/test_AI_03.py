"""Тесты AI-03: указатель банка (8 наборов), время 10–12 минут, две отметки уверенности (specs/AI-03.md, AI03-INV-1…6)."""
import difflib
import re
import subprocess

import pytest

import ai_bank_helpers as H

BASE = "d74dd70"
BANK = H.BANK_DIR
INDEX = BANK / "index.md"
OLD_SETS = ["01-p1-inference.md", "02-p2-multiplicity-guardrail.md", "03-p2-power.md",
            "04-p4-sequential.md", "05-p3-trust-clusters.md", "06-p7-decision.md"]
LINE7 = ("Разминка занимает 10–12 минут в начале семинара. Сначала каждый отвечает сам, без конспекта и без обсуждения, "
         "и записывает букву и одну отметку: «уверен» или «не уверен». Потом группа сверяется и раскрывает «Ответ и разбор»: "
         "в нём правильный ответ с условиями, при которых он верен, и для каждого неверного варианта — какое заблуждение "
         "за ним стоит и где оно задокументировано. Для разбора ответы делят на четыре группы: верно или неверно и "
         "«уверен» или «не уверен»; первыми разбирают ответы «уверен и ошибся» — это заблуждения, а не пробелы. Отметки "
         "нужны только для разбора: в оценивание они не входят и никуда не собираются. В оценивание курса банк не входит: "
         "это тренировка вспоминания и повод для обсуждения, а не контрольная.")
LINE20 = ("Наборы пронумерованы в порядке прохождения курса: П3 идёт после П4 (модуль M5 следует за M4), П5 — сразу после П3, "
          "П6 — после лекции 13 (номера 05a и 05b, чтобы не переименовывать существующие файлы).")
ID_SUFFIX = re.compile(r" \*ID:\* `MC-[a-z]+-[1-5][a-d]`$")


def _git_show(rel):
    rel_path = str(rel.relative_to(H.ROOT))
    return subprocess.run(["git", "show", f"{BASE}:{rel_path}"], cwd=H.ROOT, capture_output=True,
                          text=True, encoding="utf-8", check=True).stdout


def _rows():
    rows = [l for l in INDEX.read_text(encoding="utf-8").splitlines() if l.startswith("| [")]
    out = []
    for l in rows:
        cells = [c.strip() for c in l.strip().strip("|").split("|")]
        assert len(cells) == 4, l
        out.append(cells)
    return out


def test_inv1_index_table():
    rows = _rows()
    assert len(rows) == 8
    links = [re.fullmatch(r"\[(.+)\]\(([^)]+)\)", r[0]) for r in rows]
    assert all(links)
    files = [m.group(2) for m in links]
    assert set(files) == {p.name for p in BANK.glob("0*.md")}
    for m, r in zip(links, rows):
        f = BANK / m.group(2)
        assert f.is_file()
        S = H.parse_set(f)
        assert m.group(1) == S["h1"][2:]
        sem = re.fullmatch(r"\[(П\d)\]\(([^)]+)\)", r[1])
        assert sem and sem.group(1) == S["seminar"]
        assert H.d3_folder(sem.group(2)) == H.d3_folder(H.D3_LINK.findall(S["sem_line"])[0])
        assert {x.strip() for x in r[2].split(",")} == S["header_lessons"]
        assert int(r[3]) == len(re.findall(r"(?m)^## Вопрос \d+\.", S["text"]))
    assert {re.fullmatch(r"\[(П\d)\].*", r[1]).group(1) for r in rows} == {f"П{i}" for i in range(1, 8)}


def test_inv2_time():
    for p in BANK.glob("*.md"):
        assert not re.search(r"10[–-]15", p.read_text(encoding="utf-8")), p.name
    n = {p.name: p.read_text(encoding="utf-8").count("10–12 минут") for p in BANK.glob("*.md")}
    assert sum(n.values()) == 9, n
    assert n["index.md"] == 1
    for p in BANK.glob("0*.md"):
        assert "**Время:** 10–12 минут" in p.read_text(encoding="utf-8").splitlines()[2], p.name


@pytest.mark.parametrize("name", OLD_SETS)
def test_inv3_old_sets_minimal(name):
    old = _git_show(BANK / name).splitlines()
    new = [ID_SUFFIX.sub("", l) for l in (BANK / name).read_text(encoding="utf-8").splitlines()]
    assert len(old) == len(new)
    diff = [i for i, (a, b) in enumerate(zip(old, new)) if a != b]
    assert diff == [2], diff
    assert old[2].replace("10–15", "10–12") == new[2]


def test_inv4_index_minimal():
    old = _git_show(INDEX).splitlines()
    new = INDEX.read_text(encoding="utf-8").splitlines()
    assert old[6].startswith("Разминка занимает 10–15") and old[19].startswith("Наборы пронумерованы")
    assert new[6] == LINE7
    i05 = next(i for i, l in enumerate(new) if "(05-p3-trust-clusters.md)" in l)
    assert "(05a-p5-clusters.md)" in new[i05 + 1] and "(05b-p6-bayes.md)" in new[i05 + 2]
    assert "(06-p7-decision.md)" in new[i05 + 3]
    assert new[21] == LINE20
    ops = [op for op in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes() if op[0] != "equal"]
    kinds = sorted((op[0], op[2] - op[1], op[4] - op[3]) for op in ops)
    assert kinds == [("insert", 0, 2), ("replace", 1, 1), ("replace", 1, 1)], ops
    assert sorted((op[1] for op in ops if op[0] == "replace")) == [6, 19]


def test_inv5_format_all_sets():
    sets = sorted(BANK.glob("0*.md"))
    assert len(sets) == 8
    for p in sets:
        S = H.parse_set(p)
        assert 3 <= len(S["questions"]) <= 5, p.name
        for q in S["questions"]:
            assert q["opt_letters"] == list(H.LETTERS) and q["n_details"] == 1, (p.name, q["k"])
            assert q["correct"] in H.LETTERS
            assert sorted(q["wrong"]) == sorted(set(H.LETTERS) - {q["correct"]}), (p.name, q["k"])
            for w in q["wrong"].values():
                assert w["misconception"] and w["source"], (p.name, q["k"])


def _ai_hits(text):
    text = re.sub(r"`[^`]*\.claude/[^`]*`", "", text)
    return H.AI_RE.findall(text)


def _scale_ok(text):
    return not re.search(r"(?i)скорее да|угадываю", text)


def test_inv6_ai_words_and_scale():
    for p in BANK.glob("*.md"):
        t = p.read_text(encoding="utf-8")
        assert not _ai_hits(t), (p.name, _ai_hits(t))
        assert _scale_ok(t), p.name
    t = INDEX.read_text(encoding="utf-8")
    for s in ("«уверен» или «не уверен»", "уверен и ошибся", "в оценивание они не входят и никуда не собираются"):
        assert s in t, s


def test_inv6_selfcheck_predicate(tmp_path):
    bad = tmp_path / "index.md"
    bad.write_text(INDEX.read_text(encoding="utf-8") + "\nуровень: скорее да\n", encoding="utf-8")
    assert not _scale_ok(bad.read_text(encoding="utf-8"))
    bad.write_text(INDEX.read_text(encoding="utf-8") + "\nнейросеть\n", encoding="utf-8")
    assert _ai_hits(bad.read_text(encoding="utf-8"))
