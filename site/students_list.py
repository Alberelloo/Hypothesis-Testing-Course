"""Список студентов Teacher — ``students_list.csv`` (P1-02 §2.5, T6A.3, Приложение B.1).

Формат: UTF-8 (BOM допустим), запятая, заголовок ``ФИО,группа,примечание``
(обязательна колонка ``ФИО``; ``группа`` и ``примечание`` необязательны и
никуда, кроме списка, не попадают). Строки, начинающиеся с ``#``, и пустые
строки игнорируются; CRLF и LF равноправны.

Отображаемое имя (= имя папки) — ФИО как в списке (внешние пробелы
обрезаются). ``student_ref`` и ``slug`` считаются по ``course_paths``.
Дубликаты по ``student_ref`` **или** по ``student_slug`` — отказ (T6A.3, N4).
"""
from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from pathlib import Path

import course_paths

HEADER_FIO = "ФИО"


class StudentListError(Exception):
    """Ошибка списка студентов: человеческая строка + номера строк файла."""

    def __init__(self, message: str, lines: list[int] | None = None) -> None:
        self.message = message
        self.lines = list(lines or [])
        super().__init__(message)


@dataclass(frozen=True)
class StudentRow:
    line_no: int
    name: str
    group: str
    note: str
    student_ref: str
    slug: str


def _filtered_lines(text: str) -> list[tuple[int, str]]:
    """Убрать пустые строки и комментарии; вернуть (номер строки, строка)."""
    kept: list[tuple[int, str]] = []
    for number, line in enumerate(text.splitlines(keepends=True), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        kept.append((number, line))
    return kept


def read(path: str | Path) -> list[StudentRow]:
    """Прочитать и провалидировать список студентов (N3, N4, N13)."""
    path = Path(path)
    if not path.is_file():
        raise StudentListError(
            f"не найден список студентов: {path.name} — запустите setup", []
        )
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        raise StudentListError(f"{path.name} не в UTF-8: {exc}", []) from None
    except OSError as exc:
        raise StudentListError(f"не удалось прочитать {path.name}: {exc}", []) from None

    kept = _filtered_lines(text)
    if not kept:
        raise StudentListError(
            f"{path.name}: пустой файл — нет заголовка «ФИО,группа,примечание»", []
        )
    original_numbers = [number for number, _ in kept]
    csv_text = "".join(line for _, line in kept)
    reader = csv.reader(io.StringIO(csv_text, newline=""))

    header: list[str] | None = None
    idx_fio = idx_group = idx_note = -1
    rows: list[StudentRow] = []
    try:
        for cells in reader:
            idx = reader.line_num - 1
            line_no = original_numbers[idx] if 0 <= idx < len(original_numbers) else idx + 1
            if header is None:
                header = [cell.replace("\ufeff", "").strip() for cell in cells]
                if HEADER_FIO not in header:
                    raise StudentListError(
                        f"в заголовке {path.name} нет колонки «ФИО» (строка {line_no})",
                        [line_no],
                    )
                idx_fio = header.index(HEADER_FIO)
                idx_group = header.index("группа") if "группа" in header else -1
                idx_note = header.index("примечание") if "примечание" in header else -1
                continue

            def cell(i: int) -> str:
                return cells[i].strip() if 0 <= i < len(cells) else ""

            name = cell(idx_fio)
            if not name:
                raise StudentListError(f"строка {line_no}: пустое ФИО", [line_no])
            try:
                course_paths.validate_folder_name(name)
            except ValueError as exc:
                raise StudentListError(
                    f"строка {line_no}: недопустимое имя папки «{name}»: {exc}",
                    [line_no],
                ) from None
            ref = course_paths.student_ref(name)
            try:
                slug = course_paths.student_slug(ref)
            except ValueError as exc:
                raise StudentListError(
                    f"строка {line_no}: недопустимый student_slug: {exc}", [line_no]
                ) from None
            rows.append(
                StudentRow(
                    line_no=line_no,
                    name=name,
                    group=cell(idx_group),
                    note=cell(idx_note),
                    student_ref=ref,
                    slug=slug,
                )
            )
    except csv.Error as exc:
        raise StudentListError(f"{path.name}: не удалось разобрать CSV: {exc}", []) from None

    if header is None:
        raise StudentListError(
            f"{path.name}: нет заголовка «ФИО,группа,примечание»", []
        )
    if not rows:
        raise StudentListError("список студентов пуст", [])

    duplicates: list[str] = []
    bad_lines: list[int] = []

    by_ref: dict[str, list[StudentRow]] = {}
    for row in rows:
        by_ref.setdefault(row.student_ref, []).append(row)
    for group_rows in by_ref.values():
        if len(group_rows) > 1:
            lines = [g.line_no for g in group_rows]
            duplicates.append(
                "дубликат ФИО после нормализации «"
                + group_rows[0].name
                + "»: строки "
                + ", ".join(str(n) for n in lines)
            )
            bad_lines.extend(lines)

    by_slug: dict[str, list[StudentRow]] = {}
    for row in rows:
        by_slug.setdefault(row.slug, []).append(row)
    for slug, group_rows in by_slug.items():
        if len({g.student_ref for g in group_rows}) > 1:
            lines = [g.line_no for g in group_rows]
            duplicates.append(
                f"дубликат student_slug «{slug}»: строки "
                + ", ".join(str(n) for n in lines)
            )
            bad_lines.extend(lines)

    if duplicates:
        raise StudentListError("; ".join(duplicates), sorted(set(bad_lines)))
    return rows
