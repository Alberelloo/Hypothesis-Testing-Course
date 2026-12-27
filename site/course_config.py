"""``course_config.toml`` — конфиг запуска курса (P1-02 §2.5, Приложение B.2).

``load(path)`` читает TOML (stdlib ``tomllib``), проверяет схему, часовой
пояс, окна и наличие практики П1. Проверки «окно в прошлом» здесь нет —
это фаза 4 (T4.2). ``load(path, require_secret=False)`` нужен только
``setup``: он ещё не заполнил ``[seeds].secret``.
"""
from __future__ import annotations

import tomllib
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

SCHEMA = "course-config/1"
SUPPORTED_PRACTICE = "П1"


class ConfigError(Exception):
    """Ошибка конфига: сообщение и короткая подсказка, что сделать."""

    def __init__(self, message: str, hint: str | None = None) -> None:
        self.message = message
        self.hint = hint
        super().__init__(message)

    def __str__(self) -> str:
        return self.message if not self.hint else f"{self.message} — {self.hint}"


@dataclass(frozen=True)
class PracticeConfig:
    id: str
    case_id: str
    version: int
    tickets: int
    ticket_window_start: datetime
    ticket_window_minutes: int
    case_issue_at: datetime
    case_deadline_hours: int


@dataclass(frozen=True)
class CourseConfig:
    course: str
    timezone: str
    teacher_repo: str
    student_repo: str
    allow_public_student_repo: bool
    secret: str
    max_start_tries: int = 40
    practices: tuple[PracticeConfig, ...] = ()

    def practice(self, practice_id: str = SUPPORTED_PRACTICE) -> PracticeConfig:
        for item in self.practices:
            if item.id == practice_id:
                return item
        raise ConfigError(
            f'в course_config.toml нет [[practice]] id = "{practice_id}"',
            "добавьте практику П1 по шаблону site/teacher_setup/course_config.toml",
        )

    def zone(self) -> ZoneInfo:
        return ZoneInfo(self.timezone)


def _need_str(table: dict, key: str, where: str) -> str:
    value = table.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(
            f"в course_config.toml не задано [{where}] {key}",
            "проверьте шаблон site/teacher_setup/course_config.toml",
        )
    return value


def _need_int(table: dict, key: str, where: str, default: int) -> int:
    value = table.get(key, default)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ConfigError(
            f"в course_config.toml [{where}] {key} должно быть целым числом",
            "проверьте шаблон site/teacher_setup/course_config.toml",
        )
    return value


def _parse_local(value: object, tz: ZoneInfo, key: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(
            f"в course_config.toml не задано время {key}",
            "укажите ISO 8601, например \"2027-01-16T10:00:00\"",
        )
    try:
        parsed = datetime.fromisoformat(value.strip())
    except ValueError:
        raise ConfigError(
            f"не удалось разобрать время {key} = {value!r}",
            "ожидается ISO 8601, например \"2027-01-16T10:00:00\"",
        ) from None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=tz)
    return parsed.astimezone(tz)


def load(path: str | Path, *, require_secret: bool = True) -> CourseConfig:
    """Прочитать и провалидировать ``course_config.toml``."""
    path = Path(path)
    if not path.is_file():
        raise ConfigError(f"не найден конфиг курса: {path.name}", "запустите setup")
    try:
        raw = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise ConfigError(f"не удалось прочитать {path.name}: {exc}", "проверьте файл") from None
    try:
        data = tomllib.loads(raw)
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(
            f"{path.name} — некорректный TOML: {exc}", "проверьте синтаксис файла"
        ) from None

    if data.get("schema") != SCHEMA:
        raise ConfigError(
            f'{path.name}: schema должна быть "{SCHEMA}" (сейчас: {data.get("schema")!r})',
            "проверьте course_config.toml",
        )

    course = _need_str(data, "course", "корень")
    tz_name = _need_str(data, "timezone", "корень")
    try:
        tz = ZoneInfo(tz_name)
    except (ZoneInfoNotFoundError, ValueError):
        raise ConfigError(
            f"неизвестный часовой пояс timezone = {tz_name!r}",
            "например Europe/Moscow",
        ) from None

    repositories = data.get("repositories")
    if not isinstance(repositories, dict):
        raise ConfigError(
            "в course_config.toml нет таблицы [repositories]",
            "проверьте шаблон site/teacher_setup/course_config.toml",
        )
    teacher_repo = _need_str(repositories, "teacher", "repositories")
    student_repo = _need_str(repositories, "student", "repositories")

    privacy = data.get("privacy", {})
    if not isinstance(privacy, dict):
        raise ConfigError(
            "в course_config.toml [privacy] должна быть таблицей",
            "проверьте шаблон",
        )
    allow_public = privacy.get("allow_public_student_repo", False)
    if not isinstance(allow_public, bool):
        raise ConfigError(
            "в course_config.toml [privacy] allow_public_student_repo должно быть true/false",
            "проверьте шаблон",
        )

    seeds = data.get("seeds")
    if not isinstance(seeds, dict):
        raise ConfigError(
            "в course_config.toml нет таблицы [seeds]",
            "проверьте шаблон site/teacher_setup/course_config.toml",
        )
    secret = seeds.get("secret", "")
    if not isinstance(secret, str):
        raise ConfigError(
            "в course_config.toml [seeds] secret должен быть строкой",
            "запустите setup",
        )
    if require_secret and not secret.strip():
        raise ConfigError("secret не заполнен — запустите setup", "запустите setup")
    max_start_tries = _need_int(seeds, "max_start_tries", "seeds", 40)
    if max_start_tries < 1:
        raise ConfigError(
            "в course_config.toml [seeds] max_start_tries должен быть ≥ 1",
            "по умолчанию 40",
        )

    practice_list = data.get("practice")
    if not isinstance(practice_list, list) or not practice_list:
        raise ConfigError(
            "в course_config.toml нет ни одной [[practice]]",
            'добавьте [[practice]] id = "П1"',
        )
    practices: list[PracticeConfig] = []
    for number, item in enumerate(practice_list, start=1):
        if not isinstance(item, dict):
            raise ConfigError(
                f"в course_config.toml [[practice]] №{number} должна быть таблицей",
                "проверьте шаблон",
            )
        pid = _need_str(item, "id", f"practice №{number}")
        where = f"practice id={pid}"
        case_id = _need_str(item, "case_id", where)
        version = _need_int(item, "version", where, 1)
        tickets = _need_int(item, "tickets", where, 30)
        ticket = item.get("ticket")
        if not isinstance(ticket, dict):
            raise ConfigError(
                f"в course_config.toml нет [practice.ticket] для {pid}",
                "проверьте шаблон",
            )
        window_start = _parse_local(
            ticket.get("window_start"), tz, f"practice id={pid} [practice.ticket].window_start"
        )
        window_minutes = _need_int(ticket, "window_minutes", f"{where} [practice.ticket]", 10)
        if window_minutes < 1:
            raise ConfigError(
                f"в course_config.toml [{where}] window_minutes должен быть ≥ 1",
                "по умолчанию 10",
            )
        case = item.get("case")
        if not isinstance(case, dict):
            raise ConfigError(
                f"в course_config.toml нет [practice.case] для {pid}",
                "проверьте шаблон",
            )
        issue_at = _parse_local(
            case.get("issue_at"), tz, f"practice id={pid} [practice.case].issue_at"
        )
        deadline_hours = _need_int(case, "deadline_hours", f"{where} [practice.case]", 8)
        if deadline_hours < 1:
            raise ConfigError(
                f"в course_config.toml [{where}] deadline_hours должен быть ≥ 1",
                "по умолчанию 8",
            )
        practices.append(
            PracticeConfig(
                id=pid,
                case_id=case_id,
                version=version,
                tickets=tickets,
                ticket_window_start=window_start,
                ticket_window_minutes=window_minutes,
                case_issue_at=issue_at,
                case_deadline_hours=deadline_hours,
            )
        )

    if not any(p.id == SUPPORTED_PRACTICE for p in practices):
        raise ConfigError(
            f'в course_config.toml нет [[practice]] id = "{SUPPORTED_PRACTICE}"',
            "добавьте практику П1 по шаблону",
        )

    return CourseConfig(
        course=course,
        timezone=tz_name,
        teacher_repo=teacher_repo,
        student_repo=student_repo,
        allow_public_student_repo=allow_public,
        secret=secret,
        max_start_tries=max_start_tries,
        practices=tuple(practices),
    )
