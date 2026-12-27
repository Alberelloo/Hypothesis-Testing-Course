"""P1-02, фаза 6A: адаптер хоста (git_host) и проверки приватности (privacy).

F6A-I1, F6A-I2, F6A-I3, F6A-I5, F6A-I6; TC6A-1, TC6A-2, TC6A-3, TC6A-6,
TC6A-5, N7, N12, N14. Без сети: ``FakeGitHost`` — transport с настроенными
ответами; GitLab — только ``NotImplementedError`` (6B).
"""
from __future__ import annotations

import http.client
import importlib.util
import json
import sys
import urllib.error
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p1_02_fake_builder as FB  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"


def _load(module_name: str, filename: str):
    spec = importlib.util.spec_from_file_location(module_name, SITE / filename)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


GIT_HOST = _load("p102_git_host", "git_host.py")
PRIVACY = _load("p102_privacy", "privacy.py")

COMMANDS = ("setup", "generate", "publish", "status", "verify")
TOKEN = "ghp_SUPER_SECRET_TOKEN_0123456789"
REPO = "https://github.com/Alberelloo/Hypothesis-Testing-Course"
REPO_NAME = "Alberelloo/Hypothesis-Testing-Course"


class FakeGitHost:
    """Transport с настроенными ответами: callable(method, url, headers, timeout)."""

    def __init__(self, status: int = 200, body: bytes | str = b"", exc: BaseException | None = None):
        self.status = status
        self.body = body if isinstance(body, bytes) else body.encode("utf-8")
        self.exc = exc
        self.calls: list[dict] = []

    def __call__(self, method, url, headers, timeout):
        self.calls.append(
            {"method": method, "url": url, "headers": dict(headers), "timeout": timeout}
        )
        if self.exc is not None:
            raise self.exc
        return self.status, self.body


# ---------------------------------------------------------------------------
# check_repositories: F6A-I1 / F6A-I2 / F6A-I3, TC6A-1..3
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("command", COMMANDS)
@pytest.mark.parametrize("teacher_visibility", ["public", "internal", None])
def test_tc6a_1_teacher_not_private_refused_for_every_command(command, teacher_visibility):
    """TC6A-1 / F6A-I1: Teacher не private (в т. ч. None) → отказ на любой команде."""
    decision = PRIVACY.check_repositories(
        teacher_visibility,
        "private",
        allow_public_student_repo=True,
        command=command,
        student_count=70,
    )
    assert decision.allowed is False
    assert decision.reason
    assert "репозиторий преподавателя должен быть приватным" in decision.reason
    if teacher_visibility:
        assert teacher_visibility in decision.reason
    assert decision.warning is None


def test_tc6a_1_teacher_public_refused_even_when_student_public_allowed():
    """F6A-I1: публичный Teacher — отказ раньше любых послаблений для Student."""
    decision = PRIVACY.check_repositories(
        "public",
        "public",
        allow_public_student_repo=True,
        command="generate",
        student_count=3,
    )
    assert decision.allowed is False
    assert "сейчас: public" in decision.reason


def test_tc6a_2_student_public_without_flag_blocks_only_publish():
    """TC6A-2 / F6A-I2: Student public, флаг False → publish отказ, прочие команды можно."""
    for command in COMMANDS:
        decision = PRIVACY.check_repositories(
            "private",
            "public",
            allow_public_student_repo=False,
            command=command,
            student_count=3,
        )
        if command == "publish":
            assert decision.allowed is False
            assert "репозиторий студентов публичный" in decision.reason
            assert "allow_public_student_repo = true" in decision.reason
            assert "тестовый период" in decision.reason
        else:
            assert decision.allowed is True, command
            assert decision.reason is None
            assert decision.warning is None


@pytest.mark.parametrize("flag", [False, True])
def test_tc6a_2_internal_is_public(flag):
    """TC6A-2 / F6A-I2: Student internal трактуется как public."""
    decision = PRIVACY.check_repositories(
        "private",
        "internal",
        allow_public_student_repo=flag,
        command="publish",
        student_count=70,
    )
    if flag:
        assert decision.allowed is True
        assert "(70 человек)" in decision.warning
    else:
        assert decision.allowed is False
        assert "репозиторий студентов публичный" in decision.reason


@pytest.mark.parametrize("flag", [False, True])
def test_student_visibility_none_publish_refused(flag):
    """T6A.2: Student None не подтверждён → publish отказ с причиной «…не определена»."""
    decision = PRIVACY.check_repositories(
        "private",
        None,
        allow_public_student_repo=flag,
        command="publish",
        student_count=3,
    )
    assert decision.allowed is False
    assert "видимость репозитория студентов не определена" in decision.reason
    # Остальные команды пишут только в Teacher и не публикуют.
    for command in ("setup", "generate", "status", "verify"):
        allowed = PRIVACY.check_repositories(
            "private",
            None,
            allow_public_student_repo=flag,
            command=command,
            student_count=3,
        )
        assert allowed.allowed is True, command


@pytest.mark.parametrize("student_visibility", ["public", "internal"])
@pytest.mark.parametrize("command", ["setup", "generate", "publish", "status", "verify"])
def test_tc6a_3_public_student_with_flag_warns(student_visibility, command):
    """TC6A-3 / F6A-I3: public + флаг True → warning с числом имён и словом «ссылки»."""
    decision = PRIVACY.check_repositories(
        "private",
        student_visibility,
        allow_public_student_repo=True,
        command=command,
        student_count=70,
    )
    assert decision.allowed is True
    assert decision.reason is None
    assert "(70 человек)" in decision.warning
    assert "ссылки" in decision.warning
    assert "ФИО" in decision.warning


@pytest.mark.parametrize("flag", [False, True])
def test_teacher_private_student_private_no_warnings(flag):
    """TC6A-3: Teacher private, Student private → без предупреждений."""
    decision = PRIVACY.check_repositories(
        "private",
        "private",
        allow_public_student_repo=flag,
        command="publish",
        student_count=70,
    )
    assert decision.allowed is True
    assert decision.reason is None
    assert decision.warning is None


# ---------------------------------------------------------------------------
# detect / visibility: T6A.1, T6A.4; F6A-I6
# ---------------------------------------------------------------------------

GITHUB_VARIANTS = [
    "https://github.com/Alberelloo/Hypothesis-Testing-Course",
    "https://github.com/Alberelloo/Hypothesis-Testing-Course.git",
    "https://github.com/Alberelloo/Hypothesis-Testing-Course/",
    "git@github.com:Alberelloo/Hypothesis-Testing-Course.git",
    "git@github.com:Alberelloo/Hypothesis-Testing-Course",
    "ssh://git@github.com/Alberelloo/Hypothesis-Testing-Course.git",
]


@pytest.mark.parametrize("url", GITHUB_VARIANTS)
def test_detect_github_variants(url):
    """T6A.1: https/ssh/scp-форма и суффикс .git → github с owner/repo/api_base."""
    host = GIT_HOST.detect(url)
    assert host.kind == "github"
    assert host.host == "github.com"
    assert host.owner == "Alberelloo"
    assert host.repo == "Hypothesis-Testing-Course"
    assert host.api_base == "https://api.github.com"


@pytest.mark.parametrize(
    "url, owner, repo",
    [
        ("https://gitlab.com/group/project", "group", "project"),
        ("https://gitlab.com/group/project.git", "group", "project"),
        ("git@gitlab.com:group/project.git", "group", "project"),
        ("ssh://git@gitlab.com/group/project", "group", "project"),
        ("https://gitlab.com/group/subgroup/project.git", "group/subgroup", "project"),
    ],
)
def test_detect_gitlab_variants(url, owner, repo):
    """T6A.1: аналоги gitlab.com, включая подгруппы (owner — путь группы)."""
    host = GIT_HOST.detect(url)
    assert host.kind == "gitlab"
    assert host.host == "gitlab.com"
    assert host.owner == owner
    assert host.repo == repo
    assert host.api_base == "https://gitlab.com/api/v4"


@pytest.mark.parametrize(
    "url",
    [
        "C:\\Users\\Ivano\\Desktop\\teacher",
        "C:/Users/Ivano/Desktop/teacher",
        "/tmp/teacher",
        "../teacher",
        "teacher-repo",
        "file:///C:/Users/Ivano/Desktop/teacher",
        "file://server/share/teacher",
        "\\\\server\\share\\teacher",
    ],
)
def test_detect_local_variants(url):
    """T6A.1: локальный путь и file:// → kind=local, owner/repo/api_base = None."""
    host = GIT_HOST.detect(url)
    assert host.kind == "local"
    assert host.host is None
    assert host.owner is None
    assert host.repo is None
    assert host.api_base is None


@pytest.mark.parametrize(
    "url, hostname",
    [
        ("https://github.example.com/owner/repo", "github.example.com"),
        ("git@github.example.com:owner/repo.git", "github.example.com"),
        ("https://bitbucket.org/owner/repo", "bitbucket.org"),
        ("https://gitlab.example.com/group/project.git", "gitlab.example.com"),
    ],
)
def test_detect_unsupported_host(url, hostname):
    """T6A.1: GHE и прочие хосты, кроме github.com/gitlab.com, → unsupported_host."""
    with pytest.raises(GIT_HOST.HostError) as excinfo:
        GIT_HOST.detect(url)
    assert excinfo.value.code == "unsupported_host"
    assert str(excinfo.value) == f"хост не поддерживается: {hostname}"


@pytest.mark.parametrize("url", ["", "   ", "https://github.com/owner", "https://github.com/"])
def test_detect_invalid_url(url):
    """T6A.1: пустой адрес и URL без owner/repo — HostError(invalid_url), не traceback."""
    with pytest.raises(GIT_HOST.HostError) as excinfo:
        GIT_HOST.detect(url)
    assert excinfo.value.code == "invalid_url"


def test_visibility_local_returns_none_without_request():
    """T6A.1: локальный путь → None (видимость неизвестна), транспорт не зовётся."""
    fake = FakeGitHost(exc=AssertionError("transport must not be called for local path"))
    assert GIT_HOST.visibility("C:\\Users\\Ivano\\teacher", token=TOKEN, transport=fake) is None
    assert fake.calls == []


def test_visibility_gitlab_not_implemented():
    """T6A.1 / 6B: GitLab → NotImplementedError «…фаза 6B», без сетевых вызовов."""
    fake = FakeGitHost(200, b'{"visibility": "private"}')
    with pytest.raises(NotImplementedError) as excinfo:
        GIT_HOST.visibility(
            "https://gitlab.com/group/project.git", token="glpat-secret", transport=fake
        )
    assert "фаза 6B" in str(excinfo.value)
    assert fake.calls == []


@pytest.mark.parametrize("value", ["private", "internal", "public"])
def test_visibility_github_reads_visibility_field(value):
    """T6A.1: GitHub GET /repos/{owner}/{repo}, токен только в Authorization-заголовке."""
    fake = FakeGitHost(200, json.dumps({"visibility": value}).encode("utf-8"))
    got = GIT_HOST.visibility(REPO, token=TOKEN, transport=fake, timeout=7)
    assert got == value
    assert len(fake.calls) == 1
    call = fake.calls[0]
    assert call["method"] == "GET"
    assert call["url"] == "https://api.github.com/repos/Alberelloo/Hypothesis-Testing-Course"
    assert call["timeout"] == 7
    assert call["headers"]["Authorization"] == f"Bearer {TOKEN}"
    assert call["headers"]["Accept"] == "application/vnd.github+json"
    assert call["headers"]["X-GitHub-Api-Version"] == "2022-11-28"
    # Токен не попадает в URL запроса — только в заголовок.
    assert TOKEN not in call["url"]


def test_visibility_without_token_sends_no_authorization_header():
    """T6A.1: без токена запрос уходит без Authorization; ответ 200 разбирается."""
    fake = FakeGitHost(200, b'{"visibility": "public"}')
    assert GIT_HOST.visibility(REPO, transport=fake) == "public"
    assert "Authorization" not in fake.calls[0]["headers"]
    assert "token" not in fake.calls[0]["url"].lower()


def test_visibility_default_timeout_is_10():
    """T6A.1: timeout по умолчанию — 10 секунд, передаётся транспорту."""
    fake = FakeGitHost(200, b'{"visibility": "private"}')
    assert GIT_HOST.visibility(REPO, token=TOKEN, transport=fake) == "private"
    assert fake.calls[0]["timeout"] == 10


@pytest.mark.parametrize(
    "status, expected",
    [
        (401, "токен не задан или истёк: задайте COURSE_GITHUB_TOKEN"),
        (403, f"нет прав на запись в {REPO_NAME}"),
        (404, "репозиторий не найден или нет доступа"),
    ],
)
def test_tc6a_6_http_error_messages(status, expected):
    """TC6A-6 / N12 / T6A.4: 401/403/404 → дословная одна строка, без токена и Traceback."""
    body = ("body with token " + TOKEN).encode("utf-8")
    fake = FakeGitHost(status, body)
    with pytest.raises(GIT_HOST.HostError) as excinfo:
        GIT_HOST.visibility(REPO, token=TOKEN, transport=fake)
    text = str(excinfo.value)
    assert text == expected
    assert TOKEN not in text
    assert "Traceback" not in text


@pytest.mark.parametrize(
    "exc",
    [
        ConnectionError("connection refused " + TOKEN),
        TimeoutError("timed out " + TOKEN),
        urllib.error.URLError("name resolution failed " + TOKEN),
        http.client.IncompleteRead(b"partial", 100),
    ],
)
def test_tc6a_6_network_error_message(exc):
    """TC6A-6 / N7 / T6A.4: сеть/таймаут → «нет связи с github.com», без токена/трейсбека."""
    fake = FakeGitHost(exc=exc)
    with pytest.raises(GIT_HOST.HostError) as excinfo:
        GIT_HOST.visibility(REPO, token=TOKEN, transport=fake)
    text = str(excinfo.value)
    assert text == "нет связи с github.com"
    assert TOKEN not in text
    assert "Traceback" not in text


@pytest.mark.parametrize(
    "body",
    [
        b"",
        b"not a json",
        b"[1, 2, 3]",
        b'{"message": "no visibility here"}',
        b'{"visibility": "secret"}',
        b"\xff\xfe\x00",
    ],
)
def test_tc6a_6_bad_response_message(body):
    """TC6A-6 / T6A.4: некорректный JSON/нет поля visibility → «неизвестный ответ github.com»."""
    fake = FakeGitHost(200, body)
    with pytest.raises(GIT_HOST.HostError) as excinfo:
        GIT_HOST.visibility(REPO, token=TOKEN, transport=fake)
    text = str(excinfo.value)
    assert text == "неизвестный ответ github.com"
    assert TOKEN not in text
    assert "Traceback" not in text


def test_redact_multiple_and_overlapping_tokens():
    """F6A-I6: redact заменяет все вхождения токенов, длинные — раньше коротких."""
    text = "a TOKEN-LONG b TOKEN c TOKEN-LONG"
    assert GIT_HOST.redact(text, "TOKEN", "TOKEN-LONG") == "a *** b *** c ***"
    assert GIT_HOST.redact("nothing here", TOKEN) == "nothing here"


def test_redact_ignores_empty_and_none_tokens():
    """F6A-I6: пустой/None-токен не превращает весь текст в «***»."""
    assert GIT_HOST.redact("abc", "", None, "abc") == "***"
    assert GIT_HOST.redact("abc", "", None) == "abc"


def test_token_from_env():
    """T6A.1: COURSE_GITHUB_TOKEN / COURSE_GITLAB_TOKEN; пусто/нет → None."""
    env = {"COURSE_GITHUB_TOKEN": "gh-token", "COURSE_GITLAB_TOKEN": "gl-token"}
    assert GIT_HOST.token_from_env("github", env) == "gh-token"
    assert GIT_HOST.token_from_env("gitlab", env) == "gl-token"
    assert GIT_HOST.token_from_env("local", env) is None
    assert GIT_HOST.token_from_env("github", {}) is None
    assert GIT_HOST.token_from_env("github", {"COURSE_GITHUB_TOKEN": ""}) is None
    assert GIT_HOST.token_from_env("github", {"COURSE_GITHUB_TOKEN": "   "}) is None


# ---------------------------------------------------------------------------
# privacy scans: T6A.5, F6A-I5, TC6A-5
# ---------------------------------------------------------------------------


def test_scan_student_tree_brief_case(tmp_path):
    """TC6A-5 / T6A.5: своя папка — норма, ФИО в lectures — утечка, бинарник пропущен."""
    own = tmp_path / "students" / "Иванов Иван" / "README.md"
    own.parent.mkdir(parents=True)
    own.write_text("Иванов Иван — ваша папка\n", encoding="utf-8")
    lecture = tmp_path / "lectures" / "x.md"
    lecture.parent.mkdir(parents=True)
    lecture.write_text("список: Иванов Иван\n", encoding="utf-8")
    blob = tmp_path / "lectures" / "image.bin"
    blob.write_bytes(b"\x89PNG\r\n\x1a\n\x00" + "Иванов Иван".encode("utf-8"))
    # Бинарность по расширению — даже если байты случайно валидный UTF-8.
    png = tmp_path / "lectures" / "picture.png"
    png.write_bytes("Иванов Иван".encode("utf-8"))

    findings = PRIVACY.scan_student_tree(tmp_path, ["Иванов Иван", "иванов иван"])

    assert any(f.startswith("lectures/x.md:") and "Иванов Иван" in f for f in findings)
    assert not any("students/Иванов Иван/README.md" in f for f in findings)
    assert not any("image.bin" in f for f in findings)
    assert not any("picture.png" in f for f in findings)
    assert all(": " in f for f in findings)


def test_scan_student_tree_finds_name_in_path_component(tmp_path):
    """T6A.5: ФИО в компоненте пути вне students/<ФИО>/ — находка «путь: …»."""
    leak = tmp_path / "lectures" / "Иванов Иван" / "notes.md"
    leak.parent.mkdir(parents=True)
    leak.write_text("чистый текст\n", encoding="utf-8")

    findings = PRIVACY.scan_student_tree(tmp_path, ["Иванов Иван"])

    assert len(findings) == 1
    assert findings[0].startswith("lectures/Иванов Иван/notes.md: ")
    assert "в пути" in findings[0]


def test_scan_student_tree_other_students_name_in_own_folder_is_leak(tmp_path):
    """T6A.5: в папке Иванова его имя — норма, имя Петрова — утечка."""
    own = tmp_path / "students" / "Иванов Иван" / "README.md"
    own.parent.mkdir(parents=True)
    own.write_text("Иванов Иван\nПетров Пётр\n", encoding="utf-8")

    findings = PRIVACY.scan_student_tree(tmp_path, ["Иванов Иван", "Петров Пётр", "иванов иван"])

    # В описании находки путь содержит «Иванов Иван» (это его папка),
    # поэтому проверяем именно найденное имя, а не подстроку всего описания.
    assert len(findings) == 1, findings
    assert "Петров Пётр" in findings[0] and "README.md" in findings[0]
    assert "«Иванов Иван»" not in findings[0]


def test_scan_student_tree_case_yo_and_whitespace_insensitive(tmp_path):
    """T6A.5: поиск не зависит от регистра, ё/е и пробелов (строки/переносы)."""
    leak = tmp_path / "lectures" / "list.md"
    leak.parent.mkdir(parents=True)
    leak.write_text("ПЕТРОВ\nПЕТР\n", encoding="utf-8")

    findings = PRIVACY.scan_student_tree(tmp_path, ["Петров Пётр"])

    assert any(f.startswith("lectures/list.md:") for f in findings)


def test_scan_student_tree_empty_names_and_missing_root(tmp_path):
    """T6A.5: без имён или без каталога — пустой список, без исключений."""
    assert PRIVACY.scan_student_tree(tmp_path, []) == []
    assert PRIVACY.scan_student_tree(tmp_path / "missing", ["Иванов Иван"]) == []
    (tmp_path / "x.md").write_text("Иванов Иван", encoding="utf-8")
    assert PRIVACY.scan_student_tree(tmp_path, ["", "   "]) == []


def test_f6a_i5_scan_source_finds_three_leaks():
    """F6A-I5: .course-tools/ в пути, ФИО в README.md, токен в assignments.csv — три находки."""
    token = "ghp_" + "a" * 36
    tracked = [
        (".course-tools/x", None),
        ("README.md", "Иванов Иван — пример\n"),
        ("assignments.csv", f"ссылка,{token}\n"),
        ("lectures/clean.md", "ничего секретного\n"),
    ]
    findings = PRIVACY.scan_source(tracked, ["Иванов Иван"], [token])

    assert len(findings) == 3, findings
    assert any(".course-tools/x" in f for f in findings)
    assert any(f.startswith("README.md:") and "Иванов Иван" in f for f in findings)
    assert any(f.startswith("assignments.csv:") and "токен" in f for f in findings)
    assert not any("lectures/clean.md" in f for f in findings)


def test_f6a_i5_scan_source_clean_is_empty():
    """F6A-I5: чистый список `git ls-files` → находок нет."""
    tracked = [
        ("README.md", "# Курс\n"),
        ("lectures/01/lecture.ipynb", '{"cells": []}'),
        ("site/privacy.py", "код проверок"),
    ]
    assert PRIVACY.scan_source(tracked, ["Иванов Иван", "иванов иван"], ["ghp_x", "glpat-y"]) == []


def test_scan_source_finds_name_and_token_in_paths():
    """F6A-I5: ФИО и токен в самом пути тоже находки (содержимое None)."""
    token = "glpat-TOKEN-0123456789"
    tracked = [
        ("docs/Иванов Иван/notes.md", None),
        (f"logs/{token}.txt", None),
    ]
    findings = PRIVACY.scan_source(tracked, ["Иванов Иван"], [token])
    assert any(f.startswith("docs/Иванов Иван/notes.md:") and "ФИО" in f and "в пути" in f
               for f in findings)
    assert any(f.startswith(f"logs/{token}.txt:") and "токен" in f and "в пути" in f
               for f in findings)


def test_scan_source_ignores_empty_names_and_tokens():
    """F6A-I5: пустые имена/токены не дают находок на каждом файле."""
    tracked = [("README.md", "любой текст")]
    assert PRIVACY.scan_source(tracked, ["", "  "], ["", None]) == []


# ---------------------------------------------------------------------------
# verify_privacy / teacher_only_leaks
# ---------------------------------------------------------------------------


def test_verify_privacy_composes_checks_and_tree_scan(tmp_path):
    """T6A.5: verify_privacy = check_repositories(verify) + scan_student_tree + warning."""
    leak = tmp_path / "lectures" / "x.md"
    leak.parent.mkdir(parents=True)
    leak.write_text("Иванов Иван\n", encoding="utf-8")
    own = tmp_path / "students" / "Иванов Иван" / "README.md"
    own.parent.mkdir(parents=True)
    own.write_text("Иванов Иван — ваша папка\n", encoding="utf-8")

    report = PRIVACY.verify_privacy(
        "private",
        "public",
        allow_public_student_repo=True,
        student_root=tmp_path,
        student_names=["Иванов Иван"],
        student_refs=["иванов иван"],
    )

    assert any("lectures/x.md" in problem for problem in report.problems)
    assert any("(1 человек)" in warning and "ссылки" in warning for warning in report.warnings)
    assert not any("students/Иванов Иван/README.md" in p for p in report.problems)


def test_verify_privacy_teacher_public_is_a_problem(tmp_path):
    """T6A.5 / F6A-I1: публичный Teacher — проблема verify; warning о публичном Student остаётся."""
    report = PRIVACY.verify_privacy(
        "public",
        "public",
        allow_public_student_repo=True,
        student_root=tmp_path,
        student_names=["Иванов Иван"],
        student_refs=["иванов иван"],
    )
    assert any("репозиторий преподавателя должен быть приватным" in p for p in report.problems)
    assert any("ссылки" in warning for warning in report.warnings)


def test_verify_privacy_private_clean_has_no_warnings(tmp_path):
    """T6A.5 / TC6A-3: private/private, чистое дерево → ни проблем, ни предупреждений."""
    for flag in (False, True):
        report = PRIVACY.verify_privacy(
            "private",
            "private",
            allow_public_student_repo=flag,
            student_root=tmp_path,
            student_names=["Иванов Иван"],
            student_refs=["иванов иван"],
        )
        assert report.problems == []
        assert report.warnings == []


def test_verify_privacy_public_without_flag_verify_allows(tmp_path):
    """F6A-I2/T6A.2: public Student без флага не блокирует verify (пишет только Teacher)."""
    report = PRIVACY.verify_privacy(
        "private",
        "public",
        allow_public_student_repo=False,
        student_root=tmp_path,
        student_names=["Иванов Иван"],
        student_refs=["иванов иван"],
    )
    assert report.problems == []
    assert report.warnings == []


def test_teacher_only_leaks_is_wrapper_over_course_paths():
    """T6A.5 / P-Inv 3: teacher-only пути Student-дерева опознаются, data/assignments.csv — нет."""
    paths = [
        "students/Иванов Иван/practice.ipynb",
        "students/Иванов Иван/data/assignments.csv",
        "students/Иванов Иван/README.md",
        "solutions/p1-5103/build-info.json",
        "assignments.csv",
        "students/Иванов Иван/truth.json",
        "students/Иванов Иван/tickets.md",
        "students/Иванов Иван/check/answer.txt",
    ]
    assert PRIVACY.teacher_only_leaks(paths) == [
        "solutions/p1-5103/build-info.json",
        "assignments.csv",
        "students/Иванов Иван/truth.json",
        "students/Иванов Иван/tickets.md",
        "students/Иванов Иван/check/answer.txt",
    ]
    assert PRIVACY.teacher_only_leaks([]) == []


# ---------------------------------------------------------------------------
# Встраивание 6A в CLI (волна 3): F6A-I1…I6 на уровне команд, без сети
# ---------------------------------------------------------------------------

CLI_GP = FB.GP
CLI_GH = FB.load_site_module("git_host")

PRIV_TEACHER_URL = (
    "https://github.com/Alberelloo/"
    "Design_and_Analysis_of_Experiments-AITH-2027-Teacher-version.git"
)
PRIV_STUDENT_URL = (
    "https://github.com/Alberelloo/"
    "Design_and_Analysis_of_Experiments-AITH-2027.git"
)


def _head_or_none(repo: Path) -> str | None:
    proc = FB._git(repo, "rev-parse", "--verify", "HEAD", check=False)
    return proc.stdout.strip() if proc.returncode == 0 else None


def _fake_github_visibility(monkeypatch, *, teacher: str, student: str) -> list[dict]:
    """Локальные пути → github-хост, visibility → заданные значения (без сети)."""

    def fake_detect(url):
        return CLI_GH.Host(
            kind="github",
            host="github.com",
            owner="owner",
            repo="repo",
            api_base="https://api.github.com",
        )

    calls: list[dict] = []

    def fake_visibility(url, *, token=None, transport=None, timeout=10):
        calls.append({"url": str(url), "token": token})
        low = str(url).lower()
        if "student" in low and "teacher" not in low:
            return student
        return teacher

    monkeypatch.setattr(CLI_GH, "detect", fake_detect)
    monkeypatch.setattr(CLI_GH, "visibility", fake_visibility)
    return calls


class PrivacyWorld:
    """Teacher + Student bare с локальными URL; конфиг из шаблона (флаг настраивается)."""

    def __init__(self, base: Path, *, flag: bool = True, names: list[str] | None = None):
        self.base = Path(base)
        self.base.mkdir(parents=True, exist_ok=True)
        self.teacher_bare = self.base / "teacher.git"
        self.student_bare = self.base / "student.git"
        FB._run(["git", "init", "--bare", "-b", "main", str(self.student_bare)])
        config = FB._config_with_secret()
        config = config.replace(PRIV_TEACHER_URL, self.teacher_bare.as_uri())
        config = config.replace(PRIV_STUDENT_URL, self.student_bare.as_uri())
        if not flag:
            config = config.replace(
                "allow_public_student_repo = true",
                "allow_public_student_repo = false",
            )
        self.world = FB.World(
            self.base, names or FB.DEFAULT_NAMES, config_text=config
        )
        self.root = self.world.root
        self.clone = self.world.clone
        self.sclone = self.root / ".course-tools" / "work" / "student"
        self.builder = FB.FakeBuilder()

    def generate(self) -> int:
        return CLI_GP.main(["generate"], root=self.root, builder=self.builder)

    def publish(self, component: str = "materials") -> int:
        return CLI_GP.main(
            ["publish", "--component", component],
            root=self.root,
            builder=self.builder,
        )


def test_f6a_i1_cli_teacher_public_refused_for_every_command(
    tmp_path, monkeypatch, capsys
):
    """F6A-I1 (CLI): Teacher public → setup/generate/publish/status/verify rc 2, без записи."""
    base = tmp_path / "setup-world"
    base.mkdir()
    empty_teacher = base / "teacher.git"
    FB._run(["git", "init", "--bare", "-b", "main", str(empty_teacher)])
    _fake_github_visibility(monkeypatch, teacher="public", student="private")
    root = base / "src"
    assert (
        CLI_GP.main(["setup", "--teacher-repo", str(empty_teacher)], root=root) == 2
    )
    captured = capsys.readouterr()
    assert (
        "репозиторий преподавателя должен быть приватным (сейчас: public)"
        in captured.out + captured.err
    )
    assert not (root / ".course-tools" / "work" / "teacher").exists()
    assert _head_or_none(empty_teacher) is None

    world = PrivacyWorld(tmp_path / "w")
    _fake_github_visibility(monkeypatch, teacher="public", student="private")
    teacher_head = _head_or_none(world.teacher_bare)
    student_head = _head_or_none(world.student_bare)
    assert teacher_head is not None and student_head is None

    assert world.generate() == 2
    captured = capsys.readouterr()
    assert "репозиторий преподавателя должен быть приватным (сейчас: public)" in (
        captured.out + captured.err
    )
    assert world.builder.calls == []
    assert _head_or_none(world.teacher_bare) == teacher_head

    assert world.publish() == 2
    captured = capsys.readouterr()
    assert "репозиторий преподавателя должен быть приватным (сейчас: public)" in (
        captured.out + captured.err
    )
    assert world.builder.calls == []
    assert _head_or_none(world.teacher_bare) == teacher_head
    assert _head_or_none(world.student_bare) == student_head
    assert not world.sclone.exists()

    assert CLI_GP.main(["status"], root=world.root) == 2
    captured = capsys.readouterr()
    assert "репозиторий преподавателя должен быть приватным" in (
        captured.out + captured.err
    )
    assert _head_or_none(world.teacher_bare) == teacher_head

    assert CLI_GP.main(["verify"], root=world.root) == 2
    captured = capsys.readouterr()
    assert "репозиторий преподавателя должен быть приватным (сейчас: public)" in (
        captured.out + captured.err
    )
    assert _head_or_none(world.teacher_bare) == teacher_head
    assert not world.sclone.exists()

    assert CLI_GP.main(["verify", "--privacy"], root=world.root) == 2
    captured = capsys.readouterr()
    assert "репозиторий преподавателя должен быть приватным (сейчас: public)" in (
        captured.out + captured.err
    )
    assert _head_or_none(world.teacher_bare) == teacher_head
    assert _head_or_none(world.student_bare) == student_head
    assert not world.sclone.exists()


@pytest.mark.parametrize("student_visibility", ["public", "internal"])
@pytest.mark.parametrize("component", ["materials", "ticket", "case", "all"])
def test_f6a_i2_cli_public_student_blocks_only_publish(
    tmp_path, monkeypatch, capsys, student_visibility, component
):
    """F6A-I2 (CLI): Student public/internal + флаг false — publish rc 2 до записи, generate rc 0."""
    world = PrivacyWorld(tmp_path / "w", flag=False)
    _fake_github_visibility(
        monkeypatch, teacher="private", student=student_visibility
    )
    teacher_head = _head_or_none(world.teacher_bare)

    # publish без предварительного generate тоже отказывает до записи Teacher
    assert world.publish(component) == 2
    captured = capsys.readouterr()
    assert "репозиторий студентов публичный" in captured.out + captured.err
    assert _head_or_none(world.teacher_bare) == teacher_head
    assert world.builder.calls == []
    assert not world.sclone.exists()

    # generate разрешён: пишет только Teacher, Student не трогает
    assert world.generate() == 0
    teacher_after_generate = _head_or_none(world.teacher_bare)
    assert teacher_after_generate != teacher_head
    assert world.builder.calls
    assert not world.sclone.exists()
    assert _head_or_none(world.student_bare) is None

    # publish отказывает: Teacher без нового коммита, клона Student нет
    assert world.publish(component) == 2
    captured = capsys.readouterr()
    assert "репозиторий студентов публичный" in captured.out + captured.err
    assert _head_or_none(world.teacher_bare) == teacher_after_generate
    assert _head_or_none(world.student_bare) is None
    assert not world.sclone.exists()


def test_f6a_i3_cli_public_student_with_flag_warns_and_publishes(
    tmp_path, monkeypatch, capsys
):
    """F6A-I3 (CLI): флаг true → warning «(3 человек)» и «ссылки», publish rc 0."""
    world = PrivacyWorld(tmp_path / "w", flag=True)
    _fake_github_visibility(monkeypatch, teacher="private", student="public")
    assert world.generate() == 0
    capsys.readouterr()
    assert world.publish() == 0
    captured = capsys.readouterr()
    text = captured.out + captured.err
    assert "публично станут: ФИО (3 человек), ссылки-токены, данные вариантов" in text
    assert "ссылки" in text
    assert "(3 человек" in text
    # публикация действительно состоялась
    assert world.sclone.is_dir()
    assert _head_or_none(world.student_bare) is not None


def test_f6a_i4_cli_duplicate_student_names_rc2(tmp_path, monkeypatch, capsys):
    """F6A-I4 (CLI): дубликат ФИО → generate rc 2, обе строки, 0 коммитов."""
    names = ["Иванов Иван", "Иванов  Иван"]
    world = PrivacyWorld(tmp_path / "w", names=names)
    _fake_github_visibility(monkeypatch, teacher="private", student="private")
    teacher_head = _head_or_none(world.teacher_bare)
    assert world.generate() == 2
    text = "".join(capsys.readouterr())
    assert "дубликат" in text
    assert "2" in text and "3" in text
    assert world.builder.calls == []
    assert _head_or_none(world.teacher_bare) == teacher_head


def test_f6a_i5_cli_full_run_keeps_source_clean(tmp_path, capsys):
    """F6A-I5 (CLI): setup → generate → publish в клоне Source; Source чист, без ФИО/.course-tools."""
    base = tmp_path / "i5"
    base.mkdir()
    src = base / "src"
    src.mkdir()
    FB._run(["git", "init", "-b", "main", str(src)])
    (src / ".gitignore").write_text(".course-tools/\n", encoding="utf-8")
    (src / "README.md").write_text("Source\n", encoding="utf-8")
    FB._git(src, "add", ".gitignore", "README.md")
    FB._git(
        src, "-c", "user.name=Test", "-c", "user.email=t@example.com",
        "commit", "-m", "seed",
    )

    teacher_bare = base / "teacher.git"
    student_bare = base / "student.git"
    FB._run(["git", "init", "--bare", "-b", "main", str(teacher_bare)])
    FB._run(["git", "init", "--bare", "-b", "main", str(student_bare)])
    config = FB._config_with_secret()
    config = config.replace(PRIV_TEACHER_URL, teacher_bare.as_uri())
    config = config.replace(PRIV_STUDENT_URL, student_bare.as_uri())
    seed = base / "seed"
    FB._run(["git", "init", "-b", "main", str(seed)])
    (seed / "course_config.toml").write_text(config, encoding="utf-8")
    FB._git(seed, "add", "course_config.toml")
    FB._git(
        seed, "-c", "user.name=Test", "-c", "user.email=t@example.com",
        "commit", "-m", "seed",
    )
    FB._git(seed, "remote", "add", "origin", str(teacher_bare))
    FB._git(seed, "push", "-u", "origin", "main")

    assert CLI_GP.main(["setup", "--teacher-repo", str(teacher_bare)], root=src) == 0
    builder = FB.FakeBuilder()
    assert CLI_GP.main(["generate"], root=src, builder=builder) == 0
    assert (
        CLI_GP.main(
            ["publish", "--component", "materials"], root=src, builder=builder
        )
        == 0
    )
    capsys.readouterr()

    assert (src / ".course-tools").is_dir()
    assert FB._git(src, "status", "--porcelain").stdout == ""
    tracked = [
        p for p in FB._git(
            src, "-c", "core.quotePath=false", "ls-files"
        ).stdout.splitlines() if p
    ]
    assert tracked
    assert not any(p.startswith(".course-tools/") for p in tracked)
    names = list(FB.DEFAULT_NAMES)
    for rel in tracked:
        assert not any(name in rel for name in names), rel
        content = (src / rel).read_bytes().decode("utf-8", errors="ignore")
        assert not any(name in content for name in names), rel

    # verify --privacy на локальных bare: только warnings, rc 0
    assert CLI_GP.main(["verify", "--privacy"], root=src) == 0
    out = capsys.readouterr()
    assert "problems: 0" in out.out
    assert "видимость локального репозитория Teacher не проверяется" in out.out


def test_f6a_i6_cli_token_never_leaks(tmp_path, monkeypatch, capsys):
    """F6A-I6 (CLI): токен не в stdout/stderr, не в URL клонов и не в файлах .course-tools."""
    token = "ghp_SUPER_SECRET_TOKEN_0123456789"
    monkeypatch.setenv("COURSE_GITHUB_TOKEN", token)
    world = PrivacyWorld(tmp_path / "w", flag=True)
    calls = _fake_github_visibility(
        monkeypatch, teacher="private", student="public"
    )
    chunks: list[str] = []
    assert world.generate() == 0
    chunks.append("".join(capsys.readouterr()))
    assert world.publish() == 0
    chunks.append("".join(capsys.readouterr()))
    assert CLI_GP.main(["verify", "--privacy"], root=world.root) == 0
    chunks.append("".join(capsys.readouterr()))
    text = "".join(chunks)
    assert token not in text
    assert calls, "visibility должна была вызываться (github-хост)"
    for call in calls:
        assert token not in call["url"]
    assert any(call["token"] == token for call in calls)

    for clone in (world.clone, world.sclone):
        origin = FB._git(clone, "remote", "get-url", "origin").stdout
        assert token not in origin
        assert "x-access-token" not in origin
    secret_bytes = token.encode("utf-8")
    for path in world.root.rglob("*"):
        if path.is_file():
            try:
                data = path.read_bytes()
            except OSError:
                continue
            assert secret_bytes not in data, path


def test_verify_privacy_offline_skips_visibility_and_is_clean_locally(
    tmp_path, monkeypatch, capsys
):
    """verify --privacy --offline: без visibility-вызовов, warning «видимость не проверена», rc 0."""
    world = PrivacyWorld(tmp_path / "w", flag=True)
    assert world.generate() == 0
    assert world.publish() == 0
    capsys.readouterr()
    # online такой Teacher был бы отклонён (public), offline — должен пройти
    calls = _fake_github_visibility(
        monkeypatch, teacher="public", student="public"
    )
    assert CLI_GP.main(["verify", "--privacy", "--offline"], root=world.root) == 0
    out = capsys.readouterr()
    assert "видимость не проверена" in out.out
    assert "problems: 0" in out.out
    assert calls == []
    # а online — отказ rc 2 (Teacher public)
    assert CLI_GP.main(["verify", "--privacy"], root=world.root) == 2
    captured = capsys.readouterr()
    assert "репозиторий преподавателя должен быть приватным" in (
        captured.out + captured.err
    )
