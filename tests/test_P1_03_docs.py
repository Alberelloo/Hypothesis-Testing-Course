"""P1-03: документы нового контракта `practice-skeleton/4` (P3-I12, ADR 0058)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADR = ROOT / "docs" / "decisions" / "0058-minimal-student-notebook-v4.md"
ADR_0056 = ROOT / "docs" / "decisions" / "0056-practice-skeleton-v3.md"
BACKLOG = ROOT / "IMPROVEMENT-BACKLOG.md"
FORMAT = ROOT / "specs" / "P1-01-format.md"
ASSESSMENT = ROOT / "practice-kit" / "skeletons" / "p1-clt-delta" / "assessment.md"


def test_i12_adr_0058_sections_and_phrases():
    """P3-I12: ADR 0058 — разделы и обязательные фразы контракта /4."""
    text = ADR.read_text(encoding="utf-8")
    for heading in ("## Контекст", "## Решение", "## Следствия", "## Триггер пересмотра"):
        assert heading in text, heading
    for phrase in ("practice-skeleton/4", "Автопроверка кода студента не вводится",
                   "пункт задания № i ↔ модуль i", "`/3` заморожен без носителя"):
        assert phrase in text, phrase
    for d in ("D1", "D2", "D3", "D4", "D5", "D6", "D7", "D8", "D9", "D10"):
        assert f"**{d}." in text, d


def test_i12_adr_0056_marked_and_backlog_entry():
    """P3-I12: в ADR 0056 — строка «Дополнено ADR 0058»; запись P1-03 есть в бэклоге."""
    assert "**Дополнено ADR 0058 (2026-12-29):**" in ADR_0056.read_text(encoding="utf-8")
    backlog = BACKLOG.read_text(encoding="utf-8")
    assert "P1-03" in backlog
    assert "Минимальный студенческий ноутбук П1" in backlog
    assert "specs/P1-03.md" in backlog and "0058-minimal-student-notebook-v4.md" in backlog


def test_i12_one_pager_new_structure():
    """P3-I12: one-pager — новая структура, без старых «заглуш», «Ваш ответ», «пять шагов»; ссылка на ADR 0058."""
    text = FORMAT.read_text(encoding="utf-8")
    low = text.lower()
    assert "заглуш" not in low
    assert "ваш ответ" not in low
    assert "пять шагов" not in low
    assert "ADR 0058" in text
    assert "/4" in text


def test_i12_assessment_two_phrases():
    """P3-I12/D10: assessment.md — «пять пунктов задания», без «шаг» в блоке C; блок V не тронут."""
    text = ASSESSMENT.read_text(encoding="utf-8")
    low = text.lower()
    assert "пять пунктов задания" in low
    assert "пять шагов" not in low and "в одном шаге" not in low
    c_block = text.split("## V — голос")[0]
    assert "шаг" not in c_block.lower()
    v_block = text.split("## V — голос")[1]
    assert "решение и следующий шаг" in v_block
    assert "| 2 | нет нулей и не более одной единицы |" in v_block
