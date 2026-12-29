"""P1-02, фаза 1A: билеты `practice-tickets/2` — новая авторская редакция (11 тем, 30 вопросов) и N-контроль валидатора (F1-I4).

Банк П1 переписан по новому списку заказчика: 11 тем, 30 вопросов, критерии-якоря 0/5/10 —
про понимание своими словами. Прежний инвариант «question и дескрипторы дословно равны `/1`»
отменён: старая `/1`-фикстура удалена, а списки тем и вопросов новой редакции закреплены ниже.
Структура карточки та же: 30 записей, id p1-01…p1-30, ровно один hint, три якоря, нет followup.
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

EXPECTED_TOPICS = [
    "Эмпирическая функция распределения",
    "Наивный бутстреп",
    "Доверительные интервалы бутстрепа",
    "Бутстреп t-статистики",
    "Бутстреп в бутстрепе (двойной)",
    "Парный бутстреп",
    "Дикий бутстреп",
    "Пуассоновский бутстреп",
    "Кластерный бутстреп",
    "Блочный бутстреп",
    "Применение бутстрепа",
]
TOPIC_COUNTS = [2, 4, 3, 2, 3, 2, 2, 3, 2, 3, 4]
EXPECTED_QUESTIONS = [
    "Что такое эмпирическая функция распределения и зачем она нужна для бутстрепа?",
    "Что утверждает теорема Гливенко–Кантелли?",
    "Опишите алгоритм бутстрепа",
    "Что происходит со стандартной ошибкой оценки при росте числа бутстреп-выборок и при росте размера бутстреп-выборок?",
    "Чему должен быть равен размер бутстреп-выборок? С чем это связано?",
    "Когда наивный бутстреп даёт плохие результаты?",
    "Расскажите о перцентильном доверительном интервале: 1. какой его алгоритм построения 2. когда его хорошо применять",
    "Расскажите о центральном доверительном интервале: 1. какой его алгоритм построения 2. когда его хорошо применять",
    "Расскажите о нормальном доверительном интервале: 1. какой его алгоритм построения 2. когда его хорошо применять",
    "Опишите алгоритм бутстрепа t-статистики",
    "Зачем нужен бутстреп t-статистики?",
    "Опишите алгоритм двойного бутстрепа",
    "Зачем нужен двойной бутстреп?",
    "В чём плюсы и минусы двойного бутстрепа?",
    "Опишите алгоритм парного бутстрепа",
    "Для каких задач и статистик применяют парный бутстреп?",
    "Опишите алгоритм дикого бутстрепа",
    "Для каких задач и статистик применяют дикий бутстреп?",
    "Опишите алгоритм пуассоновского бутстрепа",
    "В чём плюсы пуассоновского бутстрепа при работе с большими данными?",
    "Когда пуассоновский бутстреп может быть плохим выбором и чем его лучше заменить?",
    "Опишите алгоритм кластерного бутстрепа",
    "Когда нужен кластерный бутстреп и что именно в нём ресемплируется?",
    "Опишите алгоритм блочного бутстрепа",
    "Когда нужен блочный бутстреп и почему наивный бутстреп не подходит для временного ряда?",
    "Как в блочном бутстрепе выбирают длину блока и собирают бутстреп-ряд?",
    "Зачем нужен бутстреп при тестировании гипотез?",
    "Какой бутстреп нужно применять, если мы работаем с временными рядами?",
    "Почему мы не можем всегда использовать бутстреп для оценки эффекта в тестах?",
    "Какие плюсы и минусы бутстрепа как метода?",
]


def _doc(path=TICKETS):
    return tomllib.loads(Path(path).read_text(encoding="utf-8"))


def test_f1_i3_tickets_schema_and_header():
    """F1-I3: schema `/2`, 30 записей p1-01…p1-30, 11 тем заказчика в его порядке, счётчики 2/4/3/2/3/2/2/3/2/3/4."""
    doc = _doc()
    assert doc["schema"] == S.TICKETS_SCHEMA == "practice-tickets/2"
    assert S.TICKET_ANCHORS == (0, 5, 10)
    assert doc["lecture"] == "01"
    assert doc["practice"] == "p1-clt-delta"
    cards = doc["ticket"]
    assert len(cards) == S.TICKET_COUNT == 30
    ids = [c["id"] for c in cards]
    assert ids == [f"p1-{i:02d}" for i in range(1, 31)]
    assert len(set(ids)) == 30
    assert doc["topics"] == EXPECTED_TOPICS
    assert len(doc["topics"]) == len(EXPECTED_TOPICS) == S.TICKET_TOPICS_COUNT == 11
    counts = [sum(1 for c in cards if c["topic"] == t) for t in EXPECTED_TOPICS]
    assert counts == TOPIC_COUNTS
    assert all(n >= 1 for n in counts), counts
    assert all(c["topic"] in EXPECTED_TOPICS for c in cards)
    seen_topics = []
    for card in cards:
        if not seen_topics or seen_topics[-1] != card["topic"]:
            seen_topics.append(card["topic"])
    assert seen_topics == EXPECTED_TOPICS


def test_f1_i3_all_30_cards_follow_new_authorship():
    """F1-I3: вопросы — новый список заказчика; у карточки ровно один hint, три разных якоря 0/5/10, нет `followup`."""
    doc = _doc()
    cards = doc["ticket"]
    assert [c["question"] for c in cards] == EXPECTED_QUESTIONS
    assert len(set(EXPECTED_QUESTIONS)) == 30
    expected_topic_by_card = [t for t, n in zip(EXPECTED_TOPICS, TOPIC_COUNTS) for _ in range(n)]
    assert [c["topic"] for c in cards] == expected_topic_by_card
    for new in cards:
        assert set(new) == {"id", "topic", "question", "hints", "criteria"}, new["id"]
        assert "followup" not in new and "followup" not in new["criteria"], new["id"]
        assert isinstance(new["hints"], list) and len(new["hints"]) == 1, new["id"]
        assert all(isinstance(h, str) and h.strip() for h in new["hints"]), new["id"]
        anchors = new["criteria"]
        assert isinstance(anchors, list) and len(anchors) == 3, new["id"]
        assert all(set(a) == {"level", "text"} for a in anchors), new["id"]
        assert [a["level"] for a in anchors] == [0, 5, 10], new["id"]
        texts = [a["text"] for a in anchors]
        assert all(isinstance(t, str) and t.strip() for t in texts), new["id"]
        assert len(set(texts)) == 3, new["id"]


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
