"""Окна билета и дедлайны кейса (P1-02 T4.2/T4.8, §2.7).

Чистые функции без git/сети/записи. Все времена — aware через ``zoneinfo``:
наивные местные значения конфига получают ``tzinfo=tz``, ручных смещений нет.
"""
from __future__ import annotations

from datetime import datetime, timedelta

from zoneinfo import ZoneInfo


def _as_aware(dt: datetime, tz: ZoneInfo) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=tz)
    return dt.astimezone(tz)


def ticket_window(p, tz: ZoneInfo) -> tuple[datetime, datetime]:
    """(window_start, window_end) по ``[practice.ticket]``; оба aware в ``tz``."""
    start = _as_aware(p.ticket_window_start, tz)
    end = start + timedelta(minutes=int(p.ticket_window_minutes))
    return start, end


def case_deadline(p, tz: ZoneInfo) -> datetime:
    """``min(23:59:59 дня issue_at, issue_at + deadline_hours)`` — aware.

    Дедлайн никогда не переходит через полночь: ``23:59:59`` того же
    локального дня ограничивает сверху (ADR 0051 D3).
    """
    issue = _as_aware(p.case_issue_at, tz)
    end_of_day = issue.replace(hour=23, minute=59, second=59, microsecond=0)
    candidate = issue + timedelta(hours=int(p.case_deadline_hours))
    return min(end_of_day, candidate)


def check_practice(p, tz: ZoneInfo, *, now: datetime | None = None) -> tuple[list[str], list[str]]:
    """Проверить окно/дедлайн практики: ``(errors, warnings)``.

    errors: ``window_start >= window_end``; ``deadline_hours`` вне [1, 24].
    warnings: ``issue_at`` в прошлом (сейчас = ``now`` или ``datetime.now(tz)``).
    """
    errors: list[str] = []
    warnings: list[str] = []

    start, end = ticket_window(p, tz)
    if start >= end:
        errors.append(
            "окно билета: window_start "
            f"{fmt_readme(start)} >= window_end {fmt_readme(end)}"
        )
    hours = int(p.case_deadline_hours)
    if hours < 1 or hours > 24:
        errors.append(
            f"deadline_hours должен быть в [1, 24] (сейчас {hours})"
        )

    issue = _as_aware(p.case_issue_at, tz)
    current = datetime.now(tz) if now is None else _as_aware(now, tz)
    if issue < current:
        warnings.append(
            f"issue_at кейса в прошлом: {fmt_readme(issue)} (сейчас {fmt_readme(current)})"
        )
    return errors, warnings


def fmt_readme(dt) -> str:
    """Время для README: ``DD.MM.YYYY HH:MM`` (в часовом поясе самого dt)."""
    if dt is None:
        return ""
    return dt.strftime("%d.%m.%Y %H:%M")


def fmt_csv(dt) -> str:
    """Время для CSV: ISO 8601 с секундами и смещением, ``+03:00``-подобно."""
    if dt is None:
        return ""
    return dt.isoformat(timespec="seconds")
