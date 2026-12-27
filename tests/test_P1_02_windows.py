"""P1-02, фаза 4: чистые функции окон/дедлайнов и рендер README (TC4-6).

F4-I1 (README без секретов/вопроса), F4-I2/регistry→README значения,
F4-I3 (deadline = min(23:59:59 дня, issue_at + hours), включая DST),
F4-I10 (детерминизм, LF, без BOM). Плюс NoVoiceClient фазы 4.
"""
from __future__ import annotations

import re
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
if str(SITE) not in sys.path:
    sys.path.insert(0, str(SITE))

import course_config as CC  # noqa: E402
import student_readme as SR  # noqa: E402
import windows as W  # noqa: E402
from voice_client import NoVoiceClient  # noqa: E402

MSK = ZoneInfo("Europe/Moscow")
BERLIN = ZoneInfo("Europe/Berlin")


def _practice(
    *,
    issue: datetime | None = None,
    hours: int = 8,
    start: datetime | None = None,
    minutes: int = 10,
) -> CC.PracticeConfig:
    start = start or datetime(2027, 1, 16, 10, 0, tzinfo=MSK)
    issue = issue or datetime(2027, 1, 16, 10, 0, tzinfo=MSK)
    return CC.PracticeConfig(
        id="П1",
        case_id="p1-clt-delta-ecom",
        version=1,
        tickets=30,
        ticket_window_start=start,
        ticket_window_minutes=minutes,
        case_issue_at=issue,
        case_deadline_hours=hours,
    )


# ---------------------------------------------------------------------------
# F4-I3: deadline
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("hour", "minute", "second"),
    [(10, 0, 0), (15, 59, 59), (16, 0, 0), (18, 0, 0), (23, 30, 0)],
)
def test_f4_i3_deadline_min_end_of_day_and_hours(hour, minute, second):
    """F4-I3: при hours=8 дедлайн = min(23:59:59 того же дня, issue+8ч)."""
    issue = datetime(2027, 1, 16, hour, minute, second, tzinfo=MSK)
    p = _practice(issue=issue, hours=8)
    deadline = W.case_deadline(p, MSK)
    end_of_day = datetime(2027, 1, 16, 23, 59, 59, tzinfo=MSK)
    expected = min(end_of_day, issue + timedelta(hours=8))
    assert deadline == expected
    assert deadline.utcoffset() == timedelta(hours=3)


def test_f4_i3_hours_one_and_24_never_cross_midnight():
    """F4-I3: hours=1 при 23:30 и hours=24 при 10:00 — всё равно 23:59:59 того же дня."""
    late = _practice(issue=datetime(2027, 1, 16, 23, 30, tzinfo=MSK), hours=1)
    assert W.case_deadline(late, MSK) == datetime(2027, 1, 16, 23, 59, 59, tzinfo=MSK)
    long_day = _practice(issue=datetime(2027, 1, 16, 10, 0, tzinfo=MSK), hours=24)
    assert W.case_deadline(long_day, MSK) == datetime(2027, 1, 16, 23, 59, 59, tzinfo=MSK)
    assert W.case_deadline(long_day, MSK).date() == datetime(2027, 1, 16).date()


def test_f4_i3_dst_berlin_uses_zoneinfo_offset():
    """F4-I3/DST: Europe/Berlin 2027-03-28 — смещение из zoneinfo (+02:00 после перехода)."""
    issue = datetime(2027, 3, 28, 1, 30, tzinfo=BERLIN)
    assert issue.utcoffset() == timedelta(hours=1)
    deadline = W.case_deadline(_practice(issue=issue, hours=8), BERLIN)
    assert deadline.tzinfo is BERLIN
    assert deadline.utcoffset() == timedelta(hours=2)
    assert (deadline.year, deadline.month, deadline.day, deadline.hour, deadline.minute) == (
        2027, 3, 28, 9, 30,
    )
    # Никакого ручного +03:00: локальное смещение — из зоны (переход на летнее время).
    assert deadline.utcoffset() != timedelta(hours=3)
    # Конец дня тоже в летнем смещении, не хардкожен.
    end_of_day = W.case_deadline(
        _practice(issue=datetime(2027, 3, 28, 23, 30, tzinfo=BERLIN), hours=8), BERLIN
    )
    assert end_of_day == datetime(2027, 3, 28, 23, 59, 59, tzinfo=BERLIN)
    assert end_of_day.utcoffset() == timedelta(hours=2)


# ---------------------------------------------------------------------------
# F4-I2: окно билета, форматирование, check_practice
# ---------------------------------------------------------------------------


def test_ticket_window_and_formatters():
    p = _practice(minutes=15)
    start, end = W.ticket_window(p, MSK)
    assert (start, end) == (
        datetime(2027, 1, 16, 10, 0, tzinfo=MSK),
        datetime(2027, 1, 16, 10, 15, tzinfo=MSK),
    )
    assert W.fmt_readme(start) == "16.01.2027 10:00"
    assert W.fmt_csv(start) == "2027-01-16T10:00:00+03:00"
    # наивное местное время получает tzinfo=tz (не руками)
    naive = p.__class__(**{**p.__dict__, "ticket_window_start": datetime(2027, 1, 16, 10, 0)})
    assert W.ticket_window(naive, MSK)[0].utcoffset() == timedelta(hours=3)


def test_check_practice_three_outcomes():
    """T4.8: зелёный; errors (окно/часы); warning issue_at в прошлом."""
    future = _practice(issue=datetime(2030, 1, 16, 10, 0, tzinfo=MSK))
    now = datetime(2027, 1, 1, 0, 0, tzinfo=MSK)
    errors, warnings = W.check_practice(future, MSK, now=now)
    assert errors == [] and warnings == []

    bad_window = _practice(start=datetime(2027, 1, 16, 10, 0, tzinfo=MSK), minutes=0)
    bad_hours = _practice(hours=0)
    e1, _ = W.check_practice(bad_window, MSK, now=now)
    e2, _ = W.check_practice(bad_hours, MSK, now=now)
    assert any("window_start" in item and "window_end" in item for item in e1)
    assert any("deadline_hours" in item for item in e2)
    e3, _ = W.check_practice(_practice(hours=25), MSK, now=future.case_issue_at)
    assert any("deadline_hours" in item for item in e3)

    past = _practice(issue=datetime(2026, 1, 16, 10, 0, tzinfo=MSK))
    errors, warnings = W.check_practice(past, MSK, now=now)
    assert errors == []
    assert any("в прошлом" in item for item in warnings)


# ---------------------------------------------------------------------------
# F4-I1/I2/I10: student_readme.render, четыре комбинации опубликованности
# ---------------------------------------------------------------------------


def _row(**overrides) -> dict:
    row = {
        "фио": "Иванов Иван Иванович",
        "вариант": "p1-1550998280",
        "билет": "p1-13",
        "ссылка_билета": "",
        "окно_билета_с": "",
        "окно_билета_по": "",
        "ссылка_защиты": "",
        "дедлайн_кейса": "",
        "опубликовано_билет": "",
        "опубликовано_кейс": "",
    }
    row.update(overrides)
    return row


def test_render_four_publication_combinations_and_placeholders():
    """TC4-6/F4-I1: 4 комбинации; заглушки §2.7; нет секретов и p1-NNNN."""
    p = _practice(minutes=10)
    start, end = W.ticket_window(p, MSK)
    deadline = W.case_deadline(p, MSK)
    ticket_cols = {
        "ссылка_билета": "https://example.test/t",
        "окно_билета_с": W.fmt_csv(start),
        "окно_билета_по": W.fmt_csv(end),
    }
    case_cols = {
        "ссылка_защиты": "https://example.test/c",
        "дедлайн_кейса": W.fmt_csv(deadline),
    }

    none = SR.render(_row(), practice=p, tz=MSK)
    ticket = SR.render(_row(**ticket_cols), practice=p, tz=MSK)
    case = SR.render(_row(**case_cols), practice=p, tz=MSK)
    both = SR.render(_row(**ticket_cols, **case_cols), practice=p, tz=MSK)

    assert SR.PLACEHOLDER_TICKET_URL in none
    assert SR.PLACEHOLDER_TICKET_WINDOW in none
    assert SR.PLACEHOLDER_CASE_URL in none
    assert SR.PLACEHOLDER_DEADLINE in none
    assert "https://example.test/t" in ticket
    assert "с 16.01.2027 10:00 по 16.01.2027 10:10 (≈10 мин)" in ticket
    assert SR.PLACEHOLDER_CASE_URL in ticket and SR.PLACEHOLDER_DEADLINE in ticket
    assert SR.PLACEHOLDER_TICKET_URL not in ticket
    assert SR.PLACEHOLDER_TICKET_WINDOW not in ticket
    assert "https://example.test/c" in case
    assert "16.01.2027 18:00" in case
    assert SR.PLACEHOLDER_TICKET_URL in case
    assert SR.PLACEHOLDER_CASE_URL not in case
    assert SR.PLACEHOLDER_DEADLINE not in case
    for placeholder in (
        SR.PLACEHOLDER_TICKET_URL,
        SR.PLACEHOLDER_TICKET_WINDOW,
        SR.PLACEHOLDER_CASE_URL,
        SR.PLACEHOLDER_DEADLINE,
    ):
        assert placeholder not in both
    for text in (none, ticket, case, both):
        assert "Иванов Иван Иванович" in text
        lowered = text.lower()
        for bad in ("solution", "truth", "рубрика", "seed"):
            assert bad not in lowered, bad
        assert not re.search(r"p1-\d+", text), "variant_id не должен попадать в README"
        assert "билет" in lowered and "кейс" in lowered


def test_render_deterministic_lf_no_bom_single_final_newline():
    """F4-I10: рендер детерминирован, LF, без BOM, ровно один завершающий \\n."""
    p = _practice(minutes=15)
    row = _row()
    first = SR.render(row, practice=p, tz=MSK)
    second = SR.render(dict(row), practice=p, tz=MSK)
    assert first == second
    assert "\r" not in first
    assert not first.startswith("\ufeff")
    assert first.endswith("\n") and not first.endswith("\n\n")
    assert "≈15 мин" not in first  # окно ещё не опубликовано — заглушка
    # разные моменты вызова не влияют (функция не читает «сейчас»)
    raw = first.encode("utf-8")
    assert raw == SR.render(row, practice=p, tz=MSK).encode("utf-8")


def test_voice_client_stub_prints_once_and_returns_none(capsys):
    """T4.4: NoVoiceClient ничего не создаёт; строка-заглушка — один раз за запуск."""
    client = NoVoiceClient()
    when = datetime(2027, 1, 16, 10, 10, tzinfo=MSK)
    assert client.create_ticket_link(student_label="Иванов Иван", expires_at=when) is None
    assert client.create_case_link(student_label="Иванов Иван", expires_at=when) is None
    assert client.create_ticket_link(student_label="Петров Пётр", expires_at=when) is None
    out = capsys.readouterr().out
    assert out.count("voice не настроен — ссылки не создаются") == 1
