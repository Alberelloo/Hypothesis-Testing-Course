"""P1-02, фаза 1A: билеты `practice-tickets/2` — механическая конверсия `/1` (F1-I3) и N-контроль валидатора (F1-I4).

Фикстура `/1` — `tests/fixtures/p1-clt-delta-ecom-tickets-v1.toml` (копия `practice-kit/skeletons/p1-clt-delta/tickets.toml`
с HEAD `14bf7585`, sha256 `4cbbd13c…286f`). На каждый: `question` и три дескриптора дословно равны `/1`; hints —
прежний followup, обёрнутый префиксом; поле `followup` отсутствует.
"""
import re
import shutil
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from practice_kit import build as B      # noqa: E402
from practice_kit import schema as S     # noqa: E402
from practice_kit import validate as V   # noqa: E402

SKEL = ROOT / "practice-kit" / "skeletons" / "p1-clt-delta"
TICKETS = SKEL / "tickets.toml"
FIXTURE = ROOT / "tests" / "fixtures" / "p1-clt-delta-ecom-tickets-v1.toml"
HINT_PREFIX = "Если ответ неполный, выясните: "


def _doc(path=TICKETS):
    return tomllib.loads(Path(path).read_text(encoding="utf-8"))


def _themes_from_t_md():
    """Темы билетов — нумерованный список `**Темы` из text/T.md (как в test_P1_01_tickets.py)."""
    lines = (SKEL / "text" / "T.md").read_text(encoding="utf-8").splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("**Темы"))
    topics = []
    for line in lines[start + 1:]:
        m = re.match(r"^\d+\.\s+(.+?)\s*$", line)
        if not m:
            if topics:
                break
            continue
        topics.append(m.group(1).rstrip("."))
    return topics


def test_f1_i3_tickets_schema_and_header():
    """F1-I3: schema `/2`, 30 записей p1-01…p1-30, 8 тем из text/T.md, каждая ≥ 3 билетов."""
    doc = _doc()
    old = _doc(FIXTURE)
    assert old["schema"] == "practice-tickets/1"
    assert doc["schema"] == S.TICKETS_SCHEMA == "practice-tickets/2"
    assert S.TICKET_ANCHORS == (0, 5, 10)
    assert doc["lecture"] == old["lecture"] == "01"
    assert doc["practice"] == old["practice"] == "p1-clt-delta"
    cards = doc["ticket"]
    assert len(cards) == S.TICKET_COUNT == 30
    ids = [c["id"] for c in cards]
    assert ids == [f"p1-{i:02d}" for i in range(1, 31)]
    assert len(set(ids)) == 30
    themes = _themes_from_t_md()
    assert len(themes) == 8
    assert doc["topics"] == old["topics"] == themes
    counts = {t: sum(1 for c in cards if c["topic"] == t) for t in themes}
    assert all(n >= 3 for n in counts.values()), counts
    assert all(c["topic"] in themes for c in cards)


def test_f1_i3_all_30_cards_are_verbatim_v1_with_hints():
    """F1-I3: `question`, topic, три `text` дословно = `/1`; `hints[0]` = префикс + бывший followup; нет `followup`."""
    doc, old = _doc(), _doc(FIXTURE)
    for new, prev in zip(doc["ticket"], old["ticket"]):
        assert new["id"] == prev["id"]
        assert new["topic"] == prev["topic"]
        assert new["question"] == prev["question"], new["id"]
        assert set(new) == {"id", "topic", "question", "hints", "criteria"}, new["id"]
        assert "followup" not in new and "followup" not in new["criteria"], new["id"]
        assert isinstance(new["hints"], list) and len(new["hints"]) >= 1, new["id"]
        assert all(isinstance(h, str) and h.strip() for h in new["hints"]), new["id"]
        assert new["hints"][0] == HINT_PREFIX + prev["followup"], new["id"]
        anchors = new["criteria"]
        assert isinstance(anchors, list) and len(anchors) == 3, new["id"]
        assert all(set(a) == {"level", "text"} for a in anchors), new["id"]
        assert [a["level"] for a in anchors] == [0, 5, 10], new["id"]
        by_level = {a["level"]: a["text"] for a in anchors}
        assert by_level[0] == prev["criteria"]["not_reached"], new["id"]
        assert by_level[5] == prev["criteria"]["partial"], new["id"]
        assert by_level[10] == prev["criteria"]["reached"], new["id"]


def test_f1_i3_tickets_md_has_anchor_table_and_examiner_hints():
    """Рендер `/2`: таблица «| Балл | Критерий |» 0/5/10 и «Подсказки экзаменатору»; итог — 30 × «| 10 |» и 30 разделов."""
    doc = _doc()
    md = B.render_tickets_md(doc)
    assert md.count("| 10 |") == 30
    assert md.count("Подсказки экзаменатору") == 30
    assert md.count("| Балл | Критерий |") == 30
    heads = [line for line in md.splitlines() if line.startswith("## p1-")]
    assert len(heads) == 30
    for i, card in enumerate(doc["ticket"]):
        assert heads[i] == f"## {card['id']} · {card['topic']}"
        assert card["question"] in md
        for anchor in card["criteria"]:
            assert f"| {anchor['level']} | {anchor['text']} |" in md
        for hint in card["hints"]:
            assert hint in md


def _mutated_copy(tmp_path, name, text):
    copy = tmp_path / name / "p1-clt-delta"
    shutil.copytree(SKEL, copy)
    (copy / "tickets.toml").write_text(text, encoding="utf-8")
    return copy


def test_f1_i4_validator_red_on_broken_tickets(tmp_path):
    """F1-I4: N-контроль `/2` — 29 карточек, followup, level = 1, пустой hints, дубль id → ошибка с путём и причиной."""
    assert V.validate(SKEL).errors == []          # контроль: целый банк зелёный
    text = TICKETS.read_text(encoding="utf-8")
    parts = text.split("[[ticket]]")
    assert len(parts) == 31
    twenty_nine = "[[ticket]]".join(parts[:-1]).rstrip() + "\n"
    followup = text.replace("hints = [\n", "followup = 'Старый follow-up?'\nhints = [\n", 1)
    level_one = text.replace("  level = 0\n", "  level = 1\n", 1)
    empty_hints = re.sub(r"hints = \[\n(?:    .*\n)+\]\n", "hints = []\n", text, count=1)
    duplicate_id = text.replace("id = 'p1-02'", "id = 'p1-01'", 1)
    cases = (
        ("count29", twenty_nine, "записей 29"),
        ("followup", followup, "followup"),
        ("level1", level_one, "level = 1"),
        ("empty-hints", empty_hints, "hints"),
        ("dup-id", duplicate_id, "повторяется"),
    )
    for name, mutated, needle in cases:
        assert mutated != text, name
        copy = _mutated_copy(tmp_path, name, mutated)
        report = V.validate(copy)
        hits = [i for i in report.errors if "tickets.toml" in i.path and needle in i.reason]
        assert hits, (name, needle, [(i.path, i.reason) for i in report.errors])
        assert hits[0].path.endswith("tickets.toml"), (name, hits[0].path)


# ---------------------------------------------------------------- A3: тексты П1 о шкале билета
TEXT_FILES = {name: SKEL / "text" / f"{name}.md" for name in ("T", "I", "SUB")}
ASSESSMENT = SKEL / "assessment.md"
TEMPLATES = ROOT / "site" / "version_export" / "teacher"
ARCHITECTURE = ROOT / "docs" / "design" / "product-architecture.md"
NOTE = ("Билет: сырой балл 0–10 хранится в реестре; переход к `T ∈ {0,1,2}` для формулы — отдельная задача "
        "(до её решения `T` автоматически не вычисляется)")


def test_a3_texts_ticket_scale_is_zero_to_ten_and_old_scale_gone():
    """A3/P1: в T/I/SUB шкала билета — от нуля до десяти; «0/1/2»/«0–2»/«0-2» про билет не осталось."""
    for name, path in TEXT_FILES.items():
        text = path.read_text(encoding="utf-8")
        assert "от нуля до десяти" in text, name
        assert "каждый по шкале «не достигнут / частично / достигнут»" not in text, name
        for bad in ("0/1/2", "0–2", "0-2"):
            assert bad not in text, (name, bad)
        for tok, value, _line in S.number_tokens(text):
            assert value in (0.001, 0.05, 0.95, 1.0, 2.0) or tok in S.ORG_CONSTANTS, (name, tok)
    # шкалы кейса и голоса не тронуты: «не достигнут / частично / достигнут» осталась там, где про кейс/голос
    assert "не достигнут / частично / достигнут" in TEXT_FILES["I"].read_text(encoding="utf-8")
    assert "не достигнут / частично / достигнут" in TEXT_FILES["SUB"].read_text(encoding="utf-8")


def test_a3_assessment_templates_and_architecture_note():
    """A3: примечание о сыром балле 0–10 — в assessment.md, обоих шаблонах Teacher и §1A.2; формула не изменена."""
    assess = ASSESSMENT.read_text(encoding="utf-8")
    assert NOTE in assess
    assert "0–10 (от нуля до десяти)" in assess
    assert "S = 5·T + 22.5·C + 22.5·V" in assess and "T, C, V ∈ {0, 1, 2}" in assess
    assert "0/1/2" not in assess
    for rel in ("tickets/README.md", "assessment/README.md"):
        text = (TEMPLATES / rel).read_text(encoding="utf-8")
        assert NOTE in text, rel
        assert "0–10 (от нуля до десяти)" in text, rel
    tickets_readme = (TEMPLATES / "tickets" / "README.md").read_text(encoding="utf-8")
    assert "practice-tickets/2" in tickets_readme and "practice-tickets/1" not in tickets_readme
    assert "hints" in tickets_readme and "0 / 5 / 10" in tickets_readme
    arch = ARCHITECTURE.read_text(encoding="utf-8")
    section = arch.split("### 1A.2.", 1)[1].split("\n### ", 1)[0]
    assert "0–10" in section and "от нуля до десяти" in section
    assert "specs/P1-02.md" in section and "§2.6" in section
    assert "сырой балл 0–10 хранится в реестре" in section
