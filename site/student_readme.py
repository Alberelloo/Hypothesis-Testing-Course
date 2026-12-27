"""README студента: рендер из строки реестра по шаблону B.5 (P1-02 T4.1/T4.8).

Чистая детерминированная функция: никакого «сейчас», сети и git. Файл пишет
caller (UTF-8 без BOM, LF, один завершающий перевод строки).
"""
from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from windows import fmt_readme

TEMPLATE_PATH = Path(__file__).resolve().parent / "teacher_setup" / "student_README_template.md"

PLACEHOLDER_TICKET_URL = "ссылку выдаст преподаватель"
PLACEHOLDER_TICKET_WINDOW = "будет объявлен при выдаче билета"
PLACEHOLDER_CASE_URL = "ссылка на защиту появится после публикации преподавателем"
PLACEHOLDER_DEADLINE = "дедлайн будет объявлен при публикации"


def _parse_dt(value: object) -> datetime | None:
    text = str(value or "").strip()
    if not text:
        return None
    return datetime.fromisoformat(text)


def render(row, *, practice, tz: ZoneInfo, template_text: str | None = None) -> str:
    """Отрендерить README из одной строки реестра (обычно последней попытки).

    Ключи шаблона: ``fio``, ``ticket_url``, ``ticket_window``, ``case_url``,
    ``deadline``. Пустые ссылки/времена заменяются заглушками §2.7.
    """
    if template_text is None:
        template_text = TEMPLATE_PATH.read_text(encoding="utf-8")
    if template_text.startswith("\ufeff"):
        template_text = template_text.lstrip("\ufeff")
    # Комментарий-инструкция в шапке шаблона — не часть README студента:
    # убираем его до format, чтобы он не зависел от опубликованности полей.
    template_text = re.sub(r"\A\s*<!--.*?-->\s*", "", template_text, count=1, flags=re.S)

    ticket_url = str(row.get("ссылка_билета") or "").strip() or PLACEHOLDER_TICKET_URL
    start = _parse_dt(row.get("окно_билета_с"))
    end = _parse_dt(row.get("окно_билета_по"))
    if start is not None and end is not None:
        ticket_window = (
            f"с {fmt_readme(start.astimezone(tz))} по {fmt_readme(end.astimezone(tz))} "
            f"(≈{int(practice.ticket_window_minutes)} мин)"
        )
    else:
        ticket_window = PLACEHOLDER_TICKET_WINDOW

    case_url = str(row.get("ссылка_защиты") or "").strip() or PLACEHOLDER_CASE_URL
    deadline_dt = _parse_dt(row.get("дедлайн_кейса"))
    deadline = (
        fmt_readme(deadline_dt.astimezone(tz))
        if deadline_dt is not None
        else PLACEHOLDER_DEADLINE
    )

    text = template_text.format(
        fio=str(row.get("фио") or ""),
        ticket_url=ticket_url,
        ticket_window=ticket_window,
        case_url=case_url,
        deadline=deadline,
    )
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return text.rstrip("\n") + "\n"
