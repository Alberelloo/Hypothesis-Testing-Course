"""Реестр назначений ``assignments.csv`` в корне Teacher (P1-02 §2.4, B.3).

Одна строка = ``(student_ref, практика, попытка)``. 22 колонки фиксированы
(``REGISTRY_COLUMNS``); новые — только в конец и только новой версией
схемы. CSV: UTF-8 с BOM, LF, запятая, пустые значения — пустая строка.
"""
from __future__ import annotations

import csv
import io
from pathlib import Path
from typing import Any

import course_paths

REGISTRY_COLUMNS: tuple[str, ...] = (
    "фио",
    "практика",
    "попытка",
    "вариант",
    "билет",
    "окно_билета_с",
    "окно_билета_по",
    "ссылка_билета",
    "id_ссылки_билета",
    "статус_билета",
    "оценка_билета_черновик",
    "оценка_билета",
    "дедлайн_кейса",
    "ссылка_защиты",
    "id_ссылки_защиты",
    "статус_защиты",
    "критерии_защиты_черновик",
    "критерии_защиты",
    "создано",
    "опубликовано_билет",
    "опубликовано_кейс",
    "примечание",
)


class RegistryError(Exception):
    """Ошибка реестра (чужой заголовок, лишние колонки и т. п.)."""

    def __init__(self, message: str, hint: str | None = None) -> None:
        self.message = message
        self.hint = hint
        super().__init__(message)

    def __str__(self) -> str:
        return self.message if not self.hint else f"{self.message} — {self.hint}"


def read(path: str | Path) -> list[dict[str, str]]:
    """Прочитать реестр; нет файла → ``[]``; чужой заголовок → RegistryError."""
    path = Path(path)
    if not path.is_file():
        return []
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as fh:
            reader = csv.reader(fh)
            header: list[str] | None = None
            rows: list[dict[str, str]] = []
            for cells in reader:
                if not cells or all(not c.strip() for c in cells):
                    continue
                if header is None:
                    header = [c.replace("\ufeff", "").strip() for c in cells]
                    if tuple(header) != REGISTRY_COLUMNS:
                        raise RegistryError(
                            "заголовок assignments.csv не совпадает с ожидаемым "
                            f"({len(REGISTRY_COLUMNS)} колонок, Приложение B.3)",
                            "восстановите строку заголовка; колонки не переименовывать",
                        )
                    continue
                if len(cells) > len(REGISTRY_COLUMNS):
                    raise RegistryError(
                        f"assignments.csv, строка {reader.line_num}: "
                        f"{len(cells)} колонок вместо {len(REGISTRY_COLUMNS)}",
                        "проверьте строку; новые колонки — только новой версией схемы",
                    )
                padded = list(cells) + [""] * (len(REGISTRY_COLUMNS) - len(cells))
                rows.append(dict(zip(REGISTRY_COLUMNS, padded)))
            if header is None:
                raise RegistryError(
                    "assignments.csv пуст — нет строки заголовка",
                    "восстановите заголовок из Приложения B.3",
                )
            return rows
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        raise RegistryError(f"не удалось прочитать assignments.csv: {exc}") from None


def write(path: str | Path, rows: list[dict[str, Any]]) -> None:
    """Записать реестр: BOM, LF, запятая, порядок ``REGISTRY_COLUMNS``."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    allowed = set(REGISTRY_COLUMNS)
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh, delimiter=",", lineterminator="\n")
        writer.writerow(REGISTRY_COLUMNS)
        for row in rows:
            extra = set(row) - allowed
            if extra:
                raise RegistryError(
                    "в строке реестра неизвестные колонки: "
                    + ", ".join(sorted(map(str, extra))),
                    "используйте только REGISTRY_COLUMNS",
                )
            writer.writerow(
                ["" if row.get(col) is None else str(row.get(col, "")) for col in REGISTRY_COLUMNS]
            )


def _norm_ref(value: str) -> str:
    return course_paths.student_ref(value or "")


def find(
    rows: list[dict[str, str]], student_ref: str, practice: str, attempt: int = 1
) -> dict[str, str] | None:
    """Найти строку по тройке ``(student_ref, практика, попытка)``.

    ``student_ref`` сравнивается после нормализации (в реестре лежит
    отображаемое ФИО). ``practice`` — отображаемая практика (``П1``).
    """
    wanted = _norm_ref(student_ref)
    wanted_attempt = str(attempt)
    for row in rows:
        if (
            _norm_ref(row.get("фио", "")) == wanted
            and (row.get("практика") or "").strip() == practice
            and (row.get("попытка") or "").strip() == wanted_attempt
        ):
            return row
    return None


def upsert(
    rows: list[dict[str, str]],
    fio: str,
    practice: str,
    attempt: int = 1,
    /,
    **fields: Any,
) -> dict[str, str]:
    """Найти строку по тройке или добавить новую; применить ``fields``.

    У существующей строки ``фио``/``практика``/``попытка`` не меняются;
    новые строки получают пустые значения во всех 22 колонках.
    Возвращает саму строку (изменённый словарь).
    """
    row = find(rows, fio, practice, attempt)
    if row is None:
        row = {col: "" for col in REGISTRY_COLUMNS}
        row["фио"] = fio
        row["практика"] = practice
        row["попытка"] = str(attempt)
        rows.append(row)
    allowed = set(REGISTRY_COLUMNS)
    for key, value in fields.items():
        if key not in allowed:
            raise RegistryError(
                f"неизвестная колонка реестра: {key}", "используйте REGISTRY_COLUMNS"
            )
        row[key] = "" if value is None else str(value)
    return row
