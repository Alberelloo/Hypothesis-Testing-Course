"""P1-02, фаза 1B: контракты managed-путей, шаблоны преподавателя, pipeline.json.

F1-I5 (student_ref, validate_folder_name), F1-I6 (непересечение managed-путей),
F1-I7 (шаблоны и pipeline.json). Только stdlib: json, tomllib, csv.
"""
from __future__ import annotations

import csv
import importlib.util
import io
import json
import re
import tomllib
from datetime import datetime, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
SETUP = SITE / "teacher_setup"
PIPELINE_DIR = ROOT / "docs" / "design" / "voice-defense" / "pipelines" / "voice-p1-cpt-delta"
PIPELINE = PIPELINE_DIR / "pipeline.json"


def _load_course_paths():
    spec = importlib.util.spec_from_file_location("course_paths_p102", SITE / "course_paths.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CP = _load_course_paths()


# ---------------------------------------------------------------------------
# F1-I5: student_ref и validate_folder_name
# ---------------------------------------------------------------------------

def test_f1_i5_student_ref_examples():
    """F1-I5: NFKC → trim → схлопывание пробелов → нижний регистр → ё→е."""
    assert CP.student_ref("Иванов  Иван\tИванович") == "иванов иван иванович"
    assert CP.student_ref("Ёлкина") == "елкина"
    assert CP.student_ref("  \tИванов\u00a0Иван \n Иванович  ") == "иванов иван иванович"
    assert CP.student_ref("Иванов  Иван\tИванович") == CP.student_ref("иванов иван иванович")


@pytest.mark.parametrize(
    "bad",
    ["a/b", "x:", "CON", "имя.", "", "я" * 81, "имя ", "a<b", "a>b", 'a"b', "a|b",
     "a?b", "a*b", "a\\b", "имя\x01", "имя\x7f", "con", "COM1", "lpt9", "NUL.txt"],
)
def test_f1_i5_validate_folder_name_rejects(bad):
    """F1-I5: validate_folder_name отклоняет недопустимые имена с причиной (ValueError)."""
    with pytest.raises(ValueError) as excinfo:
        CP.validate_folder_name(bad)
    assert str(excinfo.value).strip(), bad


def test_f1_i5_validate_folder_name_accepts():
    """F1-I5: обычное ФИО и граничная длина 80 проходят; функция возвращает None."""
    assert CP.validate_folder_name("Иванов Иван Иванович") is None
    assert CP.validate_folder_name("я" * 80) is None
    assert CP.validate_folder_name("Ёлкина Анна") is None


def test_f1_i5_ids():
    """F1-I5: форматы variant_id, student_slug и assignment_id из §2.2."""
    assert CP.variant_id("p1", 5103) == "p1-5103"
    assert CP.student_slug("иванов  иван иванович") == "иванов-иван-иванович"
    assert CP.student_slug("иванов-иван-иванович") == "иванов-иван-иванович"
    assert len(CP.student_slug("я" * 80)) <= 128
    assert CP.assignment_id("aith2027", "p1", "иванов-иван-иванович", 1) == \
        "aith2027-p1-иванов-иван-иванович-1"
    assert CP.assignment_id("aith2027", "p1", "иванов иван иванович", 1) == \
        "aith2027-p1-иванов-иван-иванович-1"
    assert CP.assignment_id("aith2027", "p1", "Иванов  Иван Иванович", 2) == \
        "aith2027-p1-иванов-иван-иванович-2"


def test_f1_i5_is_teacher_only_path():
    """F1-I5/§2.10: запретный список имён (для будущей проверки утечек)."""
    teacher_only = [
        "solutions/p1-5103/build-info.json",
        "assignments.csv",
        "students_list.csv",
        "course_config.toml",
        "tickets/p1.toml",
        "students/Иванов/tickets.md",
        "tickets.toml",
        "truth.json",
        "rubrics.md",
        "numbers.json",
        "numbers.md",
        "report.md",
        "manifest.json",
        "solutions/p1-1/manifest.json",
        "practices/p1/teacher/manifest.json",
        "students/Иванов/data/manifest.json",
        "lectures/x/truth.json",
        "build-info.json",
        "check/state.json",
        "solution/answer.py",
        "assessment.md",
        "students/Иванов/check/answer.txt",
        "students/Иванов\\tickets.md",
        "TICKETS.TOML",
    ]
    for path in teacher_only:
        assert CP.is_teacher_only_path(path) is True, path
    allowed = [
        "README.md",
        "lectures/01/lecture.ipynb",
        "students/Иванов Иван Иванович/README.md",
        "students/Иванов Иван Иванович/practice.ipynb",
        "students/Иванов Иван Иванович/data/assignments.csv",
        "students/Иванов Иван Иванович/data/sessions.csv",
        "practices/p1/student/practice.ipynb",
        "voice/pipelines/voice-p1-cpt-delta/role-voice.md",
        "lectures/03. A-B/figures/manifest.json",
    ]
    for path in allowed:
        assert CP.is_teacher_only_path(path) is False, path


# ---------------------------------------------------------------------------
# F1-I6: managed-пути
# ---------------------------------------------------------------------------

def test_f1_i6_managed_paths_disjoint_and_complete():
    """F1-I6: пересечения пусты, объединения равны TOP_ALLOWED_* (§2.8, P-Inv 9)."""
    assert CP.STUDENT_CI == {"README.md", "lectures"}
    assert CP.STUDENT_TEACHER == {"students"}
    assert CP.TEACHER_CI == {"README.md", "lectures", "practices", "tickets", "voice", "assessment"}
    assert CP.TEACHER_TEACHER == {"students_list.csv", "course_config.toml", "assignments.csv",
                                  "students", "solutions"}
    assert CP.STUDENT_CI & CP.STUDENT_TEACHER == set()
    assert CP.TEACHER_CI & CP.TEACHER_TEACHER == set()
    assert CP.TOP_ALLOWED_STUDENT == CP.STUDENT_CI | CP.STUDENT_TEACHER
    assert CP.TOP_ALLOWED_TEACHER == CP.TEACHER_CI | CP.TEACHER_TEACHER
    assert CP.TOP_ALLOWED_STUDENT == {"README.md", "lectures", "students"}
    assert CP.TOP_ALLOWED_TEACHER == {
        "README.md", "lectures", "practices", "tickets", "voice", "assessment",
        "students_list.csv", "course_config.toml", "assignments.csv", "students", "solutions",
    }


# ---------------------------------------------------------------------------
# F1-I7: шаблоны преподавателя
# ---------------------------------------------------------------------------

def test_f1_i7_students_list_csv_template():
    """F1-I7: students_list.csv — UTF-8 с BOM, запятая, обязательная колонка ФИО, 3 строки-примера."""
    raw = (SETUP / "students_list.csv").read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf"), "нет UTF-8 BOM"
    text = raw.decode("utf-8-sig")
    assert "\r\n" not in text, "ожидается LF"
    rows = list(csv.DictReader(io.StringIO(text)))
    assert list(rows[0].keys())[0] == "ФИО"
    assert {"ФИО", "группа", "примечание"} <= set(rows[0].keys())
    assert len(rows) == 3, len(rows)
    assert [r["ФИО"] for r in rows] == ["Иванов Иван Иванович", "Петров Пётр Петрович",
                                        "Сидорова Анна Сергеевна"]
    for row in rows:
        assert row["ФИО"].strip(), row
        assert CP.student_ref(row["ФИО"]) == row["ФИО"].lower().replace("ё", "е")


def test_f1_i7_course_config_template():
    """F1-I7: course_config.toml парсится tomllib, обязательные ключи, secret = \"\", окна валидны."""
    text = (SETUP / "course_config.toml").read_text(encoding="utf-8")
    cfg = tomllib.loads(text)
    assert cfg["schema"] == "course-config/1"
    assert cfg["course"] == "aith2027"
    assert cfg["timezone"] == "Europe/Moscow"
    assert set(cfg["repositories"]) == {"teacher", "student"}
    assert all(isinstance(v, str) and v.startswith("https://github.com/")
               for v in cfg["repositories"].values())
    assert cfg["privacy"]["allow_public_student_repo"] is True
    assert "тестовый период" in text and "allow_public_student_repo" in text
    assert cfg["seeds"]["secret"] == ""
    assert cfg["seeds"]["max_start_tries"] == 40

    practices = cfg["practice"]
    assert len(practices) >= 1
    p1 = practices[0]
    assert p1["id"] == "П1"
    assert p1["case_id"] == "p1-clt-delta-ecom"
    assert p1["version"] == 1 and p1["tickets"] == 30

    ticket = p1["ticket"]
    window_start = datetime.fromisoformat(ticket["window_start"])
    window_minutes = ticket["window_minutes"]
    window_end = window_start + timedelta(minutes=window_minutes)
    assert window_start < window_end, "window_start < window_end по §2.7"
    assert window_minutes == 10

    case = p1["case"]
    issue_at = datetime.fromisoformat(case["issue_at"])
    assert issue_at.tzinfo is None, "местное время timezone — без смещения"
    assert 1 <= case["deadline_hours"] <= 24
    assert case["deadline_hours"] == 8

    voice = cfg["voice"]
    assert voice["base_url"] and voice["api_level"] == "auto"
    assert voice["admin_user_env"] and voice["admin_password_env"]


def test_f1_i7_pipeline_json_structure():
    """F1-I7: pipeline.json — схема voice-pipeline/1, 4 критерия кейса 0/1/2, билет 0/5/10."""
    doc = json.loads(PIPELINE.read_text(encoding="utf-8"))
    assert doc["schema"] == "voice-pipeline/1"
    assert doc["practice"] == "p1-clt-delta"
    assert set(doc) == {"schema", "practice", "ticket", "case"}

    case = doc["case"]
    case_criteria = case["verifier_model"]["criteria"]
    assert len(case_criteria) == 4
    assert [c["id"] for c in case_criteria] == ["approach", "conditions", "artifact", "decision"]
    for criterion in case_criteria:
        assert criterion["levels"] == [0, 1, 2], criterion["id"]
        assert set(criterion["descriptions"]) == {"0", "1", "2"}
        md = (PIPELINE_DIR / "criteria-verifier.md").read_text(encoding="utf-8")
        assert criterion["label"] in md
        for text in criterion["descriptions"].values():
            assert text in md

    ticket_model = doc["ticket"]["verifier_model"]
    assert ticket_model["criteria"] == [
        {"id": "answer", "label": "Ответ на билет", "levels": [0, 5, 10]}
    ]
    assert "question_bank" not in json.dumps(doc, ensure_ascii=False)

    assert doc["ticket"]["dialog_model"]["max_turns"] == 8
    assert doc["ticket"]["dialog_model"]["max_duration_s"] == 420
    assert doc["ticket"]["pipeline"]["allowed_file_types"] == ["txt"]
    assert doc["case"]["dialog_model"]["max_turns"] == 40
    assert doc["case"]["dialog_model"]["max_duration_s"] == 1800
    assert doc["case"]["pipeline"]["allowed_file_types"] == ["ipynb", "md", "txt", "csv"]

    for kind in ("ticket", "case"):
        for model_kind in ("dialog_model", "verifier_model", "pipeline"):
            for key, value in doc[kind][model_kind].items():
                if key == "criteria" or key == "allowed_file_types":
                    continue
                if isinstance(value, str):
                    assert value.strip(), (kind, model_kind, key)
        dm = doc[kind]["dialog_model"]
        vm = doc[kind]["verifier_model"]
        assert dm["provider"] and dm["model_id"] and dm["voice"] and dm["language"] == "ru-RU"
        assert vm["provider"] and vm["model_id"]
        assert dm["role_prompt"].strip() and vm["role_prompt"].strip()


def test_f1_i7_pipeline_texts_verbatim_from_md():
    """F1-I7: тексты кейса (role, consent, processing, assignment) дословно из *.md той же папки."""
    doc = json.loads(PIPELINE.read_text(encoding="utf-8"))

    def md(name: str) -> str:
        return (PIPELINE_DIR / name).read_text(encoding="utf-8").rstrip("\n")

    assert doc["case"]["dialog_model"]["role_prompt"] == md("role-voice.md")
    assert doc["case"]["verifier_model"]["role_prompt"] == md("role-verifier.md")
    assert doc["case"]["pipeline"]["consent_text"] == md("texts-consent.md")
    assert doc["case"]["pipeline"]["processing_text"] == md("texts-processing.md")
    assert doc["case"]["pipeline"]["assignment_text"] == md("texts-assignment.md")
    # Части, общие для билета и кейса, — те же дословные тексты.
    assert doc["ticket"]["pipeline"]["consent_text"] == md("texts-consent.md")
    assert doc["ticket"]["pipeline"]["processing_text"] == md("texts-processing.md")


def _md_body(path: Path) -> str:
    """Тело нового билетного md после H1 (без пустой строки и завершающего \\n)."""
    text = path.read_text(encoding="utf-8")
    head, sep, rest = text.partition("\n")
    assert sep and head.startswith("# "), path
    return rest.lstrip("\n").rstrip("\n")


def _spec_block_after(marker: str) -> str:
    """Первый блок кода ```…``` после строки с marker в specs/P1-02.md (§2.9.1)."""
    lines = (ROOT / "specs" / "P1-02.md").read_text(encoding="utf-8").splitlines()
    start = next(i for i, line in enumerate(lines) if marker in line)
    i = start + 1
    while i < len(lines) and not lines[i].startswith("```"):
        i += 1
    assert i < len(lines), marker
    j = i + 1
    buf = []
    while j < len(lines) and not lines[j].startswith("```"):
        buf.append(lines[j])
        j += 1
    return "\n".join(buf)


def test_f1_i7_ticket_draft_texts_and_status():
    """F1-I7/§2.9.1: билетные тексты — черновик (status: draft), тела md = промпты побайтно."""
    doc = json.loads(PIPELINE.read_text(encoding="utf-8"))
    ticket = doc["ticket"]
    assert ticket["status"] == "draft"

    role_path = PIPELINE_DIR / "role-voice-ticket.md"
    assign_path = PIPELINE_DIR / "texts-assignment-ticket.md"
    assert role_path.is_file() and assign_path.is_file()
    role_md = role_path.read_text(encoding="utf-8")
    assign_md = assign_path.read_text(encoding="utf-8")
    assert role_md.splitlines()[0] == (
        "# Роль агента-экзаменатора: устный билет "
        "(черновик P1-02 §2.9.1, статус: draft — согласовать с заказчиком, В-17)"
    )
    assert assign_md.splitlines()[0] == (
        "# Текст задания: устный билет "
        "(черновик P1-02 §2.9.1, статус: draft — согласовать с заказчиком, В-17)"
    )

    # Тела новых md побайтно равны текстам §2.9.1 (блоки кода).
    assert _md_body(role_path) == _spec_block_after("**`role-voice-ticket.md`**")
    assert _md_body(assign_path) == _spec_block_after("**`texts-assignment-ticket.md`**")

    # Промпты и assignment_text JSON — это ровно тела md; source указывает на файл.
    assert ticket["dialog_model"]["role_prompt"] == _md_body(role_path)
    assert ticket["pipeline"]["assignment_text"] == _md_body(assign_path)
    assert ticket["dialog_model"]["source"] == "role-voice-ticket.md"
    assert ticket["pipeline"]["source"] == "texts-assignment-ticket.md"
    assert ticket["verifier_model"]["source"] == "specs/P1-02.md#2.9.1"

    # probing_static и role_prompt билетного верификатора — дословно из §2.9.1.
    assert ticket["dialog_model"]["probing_static"] == \
        _spec_block_after("**`ticket.dialog_model.probing_static`**")
    assert ticket["verifier_model"]["role_prompt"] == \
        _spec_block_after("**`ticket.verifier_model.role_prompt`**")


def test_f1_i7_readme_template():
    """F1-I7 (волна 4): README-шаблон — 5 ключей str.format, заглушки §2.7, без запретных слов."""
    text = (SETUP / "student_README_template.md").read_text(encoding="utf-8")
    for key in ("fio", "ticket_url", "ticket_window", "case_url", "deadline"):
        assert "{" + key + "}" in text, key
    assert "{window_start}" not in text and "{window_end}" not in text
    low = text.lower()
    for bad in ("solution", "truth", "рубрика"):
        assert bad not in low, bad
    rendered = text.format(
        fio="Иванов Иван Иванович",
        ticket_url="ссылка-билет",
        ticket_window="с 16.01.2027 10:00 по 16.01.2027 10:10 (≈10 мин)",
        case_url="ссылка-кейс",
        deadline="16.01.2027 23:59",
    )
    for value in ("Иванов Иван Иванович", "ссылка-билет",
                  "с 16.01.2027 10:00 по 16.01.2027 10:10 (≈10 мин)",
                  "ссылка-кейс", "16.01.2027 23:59"):
        assert value in rendered
    # Правило замены пустых ссылок/времён текстами-заглушками — в комментарии шаблона.
    assert "ссылку выдаст преподаватель" in text
    assert "будет объявлен при выдаче билета" in text
    assert "ссылка на защиту появится после публикации преподавателем" in text
    assert "дедлайн будет объявлен при публикации" in text


def test_f1_i7_templates_not_in_ci_teacher_export():
    """F1-I7/§6: шаблоны teacher_setup лежат вне site/version_export/teacher и в CI-экспорт не попадают."""
    export = SITE / "version_export" / "teacher"
    names = {p.name for p in export.rglob("*") if p.is_file()}
    for name in ("students_list.csv", "course_config.toml", "student_README_template.md"):
        assert (SETUP / name).is_file()
        assert name not in names, name


def test_b4_course_tools_gitignored():
    """B4: `.course-tools/` (локальное состояние скрипта) добавлен в .gitignore."""
    lines = [line.strip() for line in
             (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()]
    assert ".course-tools/" in lines
