"""P1-02, фаза 7: документация закрытия (ADR 0057, README Teacher, §1A, бэклог, справка CLI).

TC7-1…TC7-7: F7-I1 (ADR 0057), F7-I3 (нет жаргона в README Teacher), согласованность
README с CLI и путями Teacher, отсутствие операций преподавателя в Student-README,
согласованность источников правды и справка CLI без внутренних номеров.
"""
from __future__ import annotations

import argparse
import importlib.util
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
ADR = ROOT / "docs" / "decisions" / "0057-personal-variants-one-script.md"
TEACHER_README = SITE / "version_export" / "teacher" / "README.md"
STUDENT_README = SITE / "version_export" / "student" / "README.md"
ARCHITECTURE = ROOT / "docs" / "design" / "product-architecture.md"
BACKLOG = ROOT / "IMPROVEMENT-BACKLOG.md"
FORMAT_ONE_PAGER = ROOT / "specs" / "P1-01-format.md"

ISSUE_HEADING = "## Как выдать практику"


def _load_site_module(name: str):
    """Загрузить site/<name>.py по пути (site — не пакет)."""
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, SITE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _issue_section(readme_text: str) -> str:
    """Текст раздела «Как выдать практику» без следующего заголовка второго уровня."""
    start = readme_text.index(ISSUE_HEADING)
    rest = readme_text[start + len(ISSUE_HEADING):]
    next_heading = re.search(r"(?m)^## ", rest)
    assert next_heading is not None, "у раздела «Как выдать практику» нет конца"
    return rest[: next_heading.start()]


def test_tc7_1_adr_0057_exists_and_links():
    """F7-I1: ADR 0057 есть, ссылается на спеку и ADR 0051–0053, фиксирует R1–R15, В-1/2/5/14/15 и .gitattributes."""
    assert ADR.is_file()
    text = ADR.read_text(encoding="utf-8")

    assert "ADR 0057" in text
    assert "Персональные варианты: один скрипт, реестр в Teacher, два писателя, голос V0" in text
    assert "specs/P1-02.md" in text
    for adr_number in ("0051", "0052", "0053"):
        assert adr_number in text, f"ADR 0057 не ссылается на ADR {adr_number}"

    for issue in ("В-1", "В-2", "В-5", "В-14", "В-15"):
        contexts = []
        for match in re.finditer(re.escape(issue), text):
            contexts.append(text[max(0, match.start() - 250): match.end() + 250].lower())
        assert any(
            ("принято" in context or "решено" in context) for context in contexts
        ), f"{issue} не упомянут в контексте «принято/решено»"

    assert re.search(r"(?m)^#{2,3} .*\.gitattributes", text), "нет подраздела о .gitattributes"
    assert "-c core.autocrlf=false" in text
    assert "test_autocrlf_true_blob_mirror_still_green" in text
    for n in range(1, 16):
        assert re.search(rf"(?m)^### R{n}\b", text), f"в ADR нет подраздела R{n}"
    assert "пункта R14" not in text
    r14 = text.split("### R14.", 1)[1].split("### R15.", 1)[0]
    assert "expires_at" in r14 and "--attempt" in r14


def test_tc7_2_teacher_readme_section_and_no_jargon():
    """F7-I3: раздел «Как выдать практику» на месте; жаргона и внутренних номеров в нём нет."""
    text = TEACHER_README.read_text(encoding="utf-8")
    assert ISSUE_HEADING in text
    assert re.search(r"(?i)\b(?:roster|passport|cohort)\b", text) is None

    section = _issue_section(text)
    assert not re.search(r"\b\d{1,2}[AB]\b", section)
    assert not re.search(r"F\d+[A-Z]?-I", section)

    ticket_process = text.index("### Процесс сдачи кейса")
    issue_start = text.index(ISSUE_HEADING)
    grading_start = text.index("## Система оценивания")
    assert ticket_process < issue_start < grading_start


def test_tc7_3_readme_commands_match_cli():
    """Согласованность: пять команд README == подпарсеры CLI; флаги компонентов и проверки названы."""
    gp = _load_site_module("generate_and_publish")
    parser = gp.build_parser()

    sub_actions = [
        action for action in parser._actions
        if isinstance(action, argparse._SubParsersAction)
    ]
    assert len(sub_actions) == 1
    cli_commands = set(sub_actions[0].choices)

    section = _issue_section(TEACHER_README.read_text(encoding="utf-8"))
    part = section.split("### Пять команд", 1)[1]
    block = re.split(r"(?m)^### ", part, maxsplit=1)[0]
    readme_commands = re.findall(r"(?m)^\d+\.\s+`([a-z]+)", block)
    assert len(readme_commands) == len(set(readme_commands)) == 5
    assert set(readme_commands) == cli_commands

    publish = sub_actions[0].choices["publish"]
    component_action = next(
        action for action in publish._actions
        if "--component" in action.option_strings
    )
    assert set(component_action.choices) == {"materials", "ticket", "case", "all"}
    component_lines = "\n".join(
        line for line in section.splitlines() if "--component" in line
    )
    for value in component_action.choices:
        assert re.search(rf"\b{re.escape(value)}\b", component_lines)

    for flag in ("--recreate-links", "--draft-texts", "--privacy", "--offline"):
        assert flag in section, f"в README Teacher не назван {flag}"


def test_tc7_4_readme_names_teacher_root_files():
    """Согласованность: README называет все персональные пути корня Teacher и правило правки списка."""
    cp = _load_site_module("course_paths")
    section = _issue_section(TEACHER_README.read_text(encoding="utf-8"))

    missing = sorted(name for name in cp.TEACHER_TEACHER if name not in section)
    assert not missing, f"README Teacher не называет пути: {missing}"
    assert "веб-интерфейс" in section
    assert "core.autocrlf=false" in section


def test_tc7_5_student_readme_has_no_teacher_operations():
    """Фаза 7: в Student-README ничего не добавлено об операциях преподавателя."""
    text = STUDENT_README.read_text(encoding="utf-8")
    for token in (
        "generate_and_publish",
        "students_list",
        "course_config",
        "assignments.csv",
        "solutions/",
    ):
        assert token not in text, f"в Student-README есть операция преподавателя: {token}"


def test_tc7_6_docs_updated():
    """CLAUDE.md §3.3: §1A ссылается на ADR 0057, бэклог — на спеку, one-pager знает шкалу 0–10."""
    architecture = ARCHITECTURE.read_text(encoding="utf-8")
    assert "ADR 0057" in architecture
    assert "0057-personal-variants-one-script.md" in architecture
    assert "specs/P1-02.md" in architecture
    part = architecture.split("### 1A.5.", 1)[1].split("### 1A.6.", 1)[0]
    assert "ADR 0057" in part
    assert "Выдача" in part

    backlog = BACKLOG.read_text(encoding="utf-8")
    assert "P1-02" in backlog
    assert "specs/P1-02.md" in backlog
    assert "## Персональные варианты (P1-02, мандат заказчика 2026-12-27)" in backlog
    assert "docs/decisions/0057-personal-variants-one-script.md" in backlog

    lines = FORMAT_ONE_PAGER.read_text(encoding="utf-8").splitlines()
    ticket_line = next(i for i, line in enumerate(lines) if "Банк билетов" in line)
    nearby = "\n".join(lines[ticket_line: ticket_line + 4])
    assert "0–10" in nearby
    assert "practice-tickets/2" in nearby


def _help_texts(parser: argparse.ArgumentParser) -> list[str]:
    """Все явные help/description парсера, его аргументов и подпарсеров."""
    texts = [parser.description or ""]
    for action in parser._actions:
        texts.append(action.help or "")
        if isinstance(action, argparse._SubParsersAction):
            texts.extend(choice.help or "" for choice in action._choices_actions)
            for subparser in action.choices.values():
                texts.extend(_help_texts(subparser))
    return texts


def test_tc7_7_cli_help_has_no_phase_numbers():
    """R7: в help/description парсера, аргументов и подпарсеров нет номеров фаз, инвариантов и кодов В-N."""
    gp = _load_site_module("generate_and_publish")
    parser = gp.build_parser()
    texts = _help_texts(parser)
    assert texts
    for text in texts:
        assert not re.search(r"(?i)\bфаз", text), text
        assert not re.search(r"\b\d{1,2}[AB]\b", text), text
        assert not re.search(r"\bВ-\d+\b", text), text

    for rendered in [
        parser.format_help(),
        *(sub.format_help() for sub in _subparsers(parser)),
    ]:
        assert not re.search(r"(?i)\bфаз", rendered)
        assert not re.search(r"\b\d{1,2}[AB]\b", rendered)
        assert not re.search(r"\bВ-\d+\b", rendered)


def _subparsers(parser: argparse.ArgumentParser) -> list[argparse.ArgumentParser]:
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            return list(action.choices.values())
    return []
