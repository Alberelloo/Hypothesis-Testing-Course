"""P1-02, волна 5A-1: voice_client / voice_pipelines / [voice]-конфиг (без CLI).

Инварианты: F5A-I1, F5A-I3, F5A-I5, F5A-I8, F5A-I9; D5A-5, D5A-6, D5A-7,
D5A-9, D5A-11, D5A-12. Без внешней сети: FakeVoiceClient (in-memory) и
StubVoiceServer (http.server в потоке на 127.0.0.1:0).
"""
from __future__ import annotations

import io
import json
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
TESTS = ROOT / "tests"
for path in (str(SITE), str(TESTS)):
    if path not in sys.path:
        sys.path.insert(0, path)

import p1_02_fake_voice as FV  # noqa: E402

VC = FV.VC
VP = FV.VP

SPEC = VP.load_pipeline_spec(ROOT, "p1-clt-delta")
CARDS = VP.load_ticket_cards(ROOT, "p1-clt-delta")
CONTRACT = json.loads(
    (TESTS / "fixtures" / "voice_v0" / "contract.json").read_text(encoding="utf-8")
)
MSK = timezone(timedelta(hours=3))
ENV = {"VOICE_ADMIN_USER": "admin@example.com", "VOICE_ADMIN_PASSWORD": "TESTPASSWORD"}


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


class _FakeResponse:
    def __init__(self, payload: object, status: int = 200) -> None:
        self.status = status
        self._data = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False

    def read(self) -> bytes:
        return self._data

    def getcode(self) -> int:
        return self.status


def _http_error(url: str, status: int, body: object) -> urllib.error.HTTPError:
    return urllib.error.HTTPError(
        url,
        int(status),
        "stub",
        None,
        io.BytesIO(json.dumps(body, ensure_ascii=False).encode("utf-8")),
    )


def _client_for(server: FV.StubVoiceServer, **kwargs) -> VC.VoiceServiceClient:
    return VC.VoiceServiceClient(
        server.base_url,
        student_base_url=server.base_url,
        env=ENV,
        sleep=lambda _: None,
        **kwargs,
    )


def _row() -> dict:
    return {
        "фио": "Иванов Иван Иванович",
        "практика": "П1",
        "попытка": "1",
        "статус_билета": "",
        "оценка_билета_черновик": "",
        "оценка_билета": "",
        "статус_защиты": "",
        "критерии_защиты_черновик": "",
        "критерии_защиты": "",
    }


def _assessment(status: str, levels: dict[str, int]) -> dict:
    return {
        "status": status,
        "criteria_results": [
            {"id": key, "level": value, "evidence": [], "justification": ""}
            for key, value in levels.items()
        ],
    }


# ---------------------------------------------------------------------------
# F5A-I1: ensure_pipelines идемпотентен
# ---------------------------------------------------------------------------


def test_f5a_i1_ensure_pipelines_idempotent(tmp_path):
    """F5A-I1/D5A-5/D5A-9: пустой FakeVoice → 31 пайплайн, второй вызов → 0 POST."""
    fake = FV.FakeVoiceClient()
    cache = tmp_path / "teacher.json"
    first = VP.ensure_pipelines(
        fake, course="aith2027", spec=SPEC, cards=CARDS, cache_path=cache
    )
    assert len(fake.pipelines) == 31
    assert len(fake.dialog_models) == 31
    assert len(fake.verifier_models) == 31
    names = {item["name"] for item in fake.pipelines.values()}
    assert len(names) == 31
    expected_ticket = {
        "aith2027-p1-ticket-%s-%s"
        % (
            card["id"],
            VP.hash8(VP.ticket_hash_input(SPEC["ticket"], card)),
        )
        for card in CARDS
    }
    expected_case = "aith2027-p1-case-" + VP.hash8(SPEC["case"])
    assert names == expected_ticket | {expected_case}
    assert set(first.ticket) == {card["id"] for card in CARDS}
    assert first.case is not None
    assert len(first.names) == 31
    # модели названы <имя>-dialog / <имя>-verifier
    dialog_names = {item["name"] for item in fake.dialog_models.values()}
    verifier_names = {item["name"] for item in fake.verifier_models.values()}
    assert dialog_names == {name + "-dialog" for name in names}
    assert verifier_names == {name + "-verifier" for name in names}
    cache_data = json.loads(cache.read_text(encoding="utf-8"))
    assert cache_data["voice_pipelines"] == first.names

    posts_after_first = fake.posts
    second = VP.ensure_pipelines(
        fake, course="aith2027", spec=SPEC, cards=CARDS, cache_path=cache
    )
    assert fake.posts == posts_after_first, "второй вызов не должен делать POST"
    assert second.names == first.names
    assert len(fake.pipelines) == 31
    assert len(fake.dialog_models) == 31
    assert len(fake.verifier_models) == 31


def test_f5a_i1_ensure_pipelines_continues_after_failure(tmp_path):
    """F5A-I1/D5A-9: падение после 7 пайплайнов → следующий вызов дозаводит 24, дублей нет."""
    fake = FV.FakeVoiceClient()
    original_create = fake.create_pipeline
    created = {"n": 0}

    def create_then_fail(payload: dict) -> dict:
        if created["n"] >= 7:
            raise VC.VoiceError("voice_network", "тест: обрыв после 7 пайплайнов")
        result = original_create(payload)
        created["n"] += 1
        return result

    fake.create_pipeline = create_then_fail  # type: ignore[method-assign]
    with pytest.raises(VC.VoiceError):
        VP.ensure_pipelines(fake, course="aith2027", spec=SPEC, cards=CARDS)
    assert len(fake.pipelines) == 7

    fake.create_pipeline = original_create  # type: ignore[method-assign]
    result = VP.ensure_pipelines(fake, course="aith2027", spec=SPEC, cards=CARDS)
    assert len(fake.pipelines) == 31
    assert len({item["name"] for item in fake.pipelines.values()}) == 31
    assert len({item["name"] for item in fake.dialog_models.values()}) == 31
    assert len({item["name"] for item in fake.verifier_models.values()}) == 31
    assert len(result.ticket) == 30 and result.case is not None


# ---------------------------------------------------------------------------
# D5A-5: имена и hash8
# ---------------------------------------------------------------------------


def test_f5a_names_and_hash8():
    """D5A-5: формат имён, hash8 стабилен, не зависит от source/status, меняется от текста."""
    assert VP.practice_slug("p1-clt-delta") == "p1"
    assert VP.pipeline_name("aith2027", "p1", "ticket", "p1-01", "abcd1234") == (
        "aith2027-p1-ticket-p1-01-abcd1234"
    )
    assert VP.pipeline_name("aith2027", "p1", "case", None, "abcd1234") == (
        "aith2027-p1-case-abcd1234"
    )
    with pytest.raises(VC.VoiceError):
        VP.pipeline_name("aith2027", "p1", "ticket", None, "abcd1234")

    section = json.loads(json.dumps(SPEC["ticket"], ensure_ascii=False))
    digest = VP.hash8(section)
    assert len(digest) == 8 and all(ch in "0123456789abcdef" for ch in digest)
    assert digest == VP.hash8(json.loads(json.dumps(section)))

    changed = json.loads(json.dumps(section, ensure_ascii=False))
    changed["status"] = "approved"
    changed["dialog_model"]["source"] = "other.md"
    changed["verifier_model"]["source"] = "other.md"
    assert VP.hash8(changed) == digest, "source/status — метаданные, hash8 не меняется"

    edited = json.loads(json.dumps(section, ensure_ascii=False))
    edited["dialog_model"]["role_prompt"] = edited["dialog_model"]["role_prompt"] + "!"
    assert VP.hash8(edited) != digest

    hashes = [
        VP.hash8(VP.ticket_hash_input(SPEC["ticket"], card)) for card in CARDS
    ]
    assert len(CARDS) == 30
    assert len(set(hashes)) == 30
    # hash8 карточки меняется при правке текста вопроса
    first = json.loads(json.dumps(CARDS[0], ensure_ascii=False))
    first["question"] += "?"
    assert VP.hash8(VP.ticket_hash_input(SPEC["ticket"], first)) != hashes[0]
    # исходный объект strip_meta не мутирует
    original = {"status": "draft", "a": {"source": "x", "b": 1}, "c": ["y"]}
    stripped = VP.strip_meta(original)
    assert stripped == {"a": {"b": 1}, "c": ["y"]}
    assert original["status"] == "draft" and original["a"]["source"] == "x"


# ---------------------------------------------------------------------------
# D5A-7: каталог пайплайна по practice
# ---------------------------------------------------------------------------


def test_f5a_find_pipeline_dir(tmp_path):
    """D5A-7: ровно одно совпадение practice → путь; 0 или 2 → VoiceError."""
    found = VP.find_pipeline_dir(ROOT, "p1-clt-delta")
    assert found.is_dir() and found.name == "voice-p1-cpt-delta"
    loaded = VP.load_pipeline_spec(ROOT, "p1-clt-delta")
    assert loaded["practice"] == "p1-clt-delta"
    assert loaded["schema"] == "voice-pipeline/1"

    base = tmp_path / "docs" / "design" / "voice-defense" / "pipelines"
    one = base / "one"
    one.mkdir(parents=True)
    (one / "pipeline.json").write_text(
        json.dumps({"practice": "s1", "schema": "voice-pipeline/1"}), encoding="utf-8"
    )
    assert VP.find_pipeline_dir(tmp_path, "s1") == one

    with pytest.raises(VC.VoiceError):
        VP.find_pipeline_dir(tmp_path, "нет-такого")
    two = base / "two"
    two.mkdir()
    (two / "pipeline.json").write_text(
        json.dumps({"practice": "s1"}), encoding="utf-8"
    )
    with pytest.raises(VC.VoiceError):
        VP.find_pipeline_dir(tmp_path, "s1")


# ---------------------------------------------------------------------------
# D5A-12: [voice]-конфиг
# ---------------------------------------------------------------------------


def test_f5a_config_voice_section(tmp_path):
    """D5A-12: шаблон → voice.base_url/api_level/student_base_url; без секции → None; v1 → ConfigError."""
    CC = FV.load_site_module("course_config")
    template = (SITE / "teacher_setup" / "course_config.toml").read_text(encoding="utf-8")
    cfg = CC.load(SITE / "teacher_setup" / "course_config.toml", require_secret=False)
    assert cfg.voice is not None
    assert cfg.voice.base_url == "http://hypothesis_testing_voice_defence"
    assert cfg.voice.api_level == "auto"
    assert cfg.voice.student_base_url == cfg.voice.base_url
    assert cfg.voice.admin_user_env == "VOICE_ADMIN_USER"
    assert cfg.voice.admin_password_env == "VOICE_ADMIN_PASSWORD"

    no_voice = tmp_path / "no_voice.toml"
    no_voice.write_text(template[: template.index("\n[voice]")] + "\n", encoding="utf-8")
    cfg_none = CC.load(no_voice, require_secret=False)
    assert cfg_none.voice is None

    with_v1 = tmp_path / "with_v1.toml"
    with_v1.write_text(
        template.replace('api_level = "auto"', 'api_level = "v1"', 1),
        encoding="utf-8",
    )
    with pytest.raises(CC.ConfigError):
        CC.load(with_v1, require_secret=False)

    bad_level = tmp_path / "bad_level.toml"
    bad_level.write_text(
        template.replace('api_level = "auto"', 'api_level = "v2"', 1),
        encoding="utf-8",
    )
    with pytest.raises(CC.ConfigError):
        CC.load(bad_level, require_secret=False)

    custom = tmp_path / "custom.toml"
    custom.write_text(
        template.replace('api_level = "auto"', 'api_level = "v0"', 1).replace(
            'admin_user_env = "VOICE_ADMIN_USER"', 'admin_user_env = "MY_USER"', 1
        ),
        encoding="utf-8",
    )
    cfg_custom = CC.load(custom, require_secret=False)
    assert cfg_custom.voice.api_level == "v0"
    assert cfg_custom.voice.admin_user_env == "MY_USER"
    assert cfg_custom.voice.student_base_url == cfg_custom.voice.base_url

    # build_voice_client: нет секции → NoVoiceClient; есть → VoiceServiceClient
    no_voice_client = VC.build_voice_client(cfg_none)
    assert isinstance(no_voice_client, VC.NoVoiceClient)
    real_client = VC.build_voice_client(cfg)
    assert isinstance(real_client, VC.VoiceServiceClient)
    assert real_client.base_url == "http://hypothesis_testing_voice_defence"
    assert real_client.student_base_url == "http://hypothesis_testing_voice_defence"
    assert real_client.timeout == 30
    # секретов в repr нет
    assert "TESTPASSWORD" not in repr(real_client) and "Bearer" not in repr(real_client)


def test_f5a_probe_api_level_on_stub():
    """D5A-12: probe_api_level на stub без/с external_ref → v0/v1 (без login)."""
    with FV.StubVoiceServer(v1_supported=False) as server:
        client = _client_for(server)
        assert client.probe_api_level() == "v0"
        assert client.probe_api_level() == "v0"
        assert all("login" not in req["path"] for req in server.requests)
        assert all("authorization" not in req["headers"] for req in server.requests)
    with FV.StubVoiceServer(v1_supported=True) as server:
        client = _client_for(server)
        assert client.probe_api_level() == "v1"


# ---------------------------------------------------------------------------
# F5A-I8 / D5A-6: payload'ы verbatim
# ---------------------------------------------------------------------------


def _requests_by_path(server: FV.StubVoiceServer, method: str, suffix: str) -> list[dict]:
    return [
        req
        for req in server.requests
        if req["method"] == method and req["path"].endswith(suffix)
    ]


def _md_doc_sections(text: str) -> dict:
    """Независимый (от VP.parse_md_spec) разбор markdown-документа V0 для теста."""
    sections: dict = {}
    current = None
    in_steps = False
    for line in text.splitlines():
        if not line.strip() or line.startswith("# ") or line.startswith("**Пайплайн:**"):
            continue
        if line.startswith("## "):
            current = line[3:].strip()
            sections[current] = {}
            in_steps = False
            continue
        if line.startswith("### "):
            assert line == "### Карточки этапов", line
            sections[current]["steps"] = []
            in_steps = True
            continue
        if in_steps:
            match = re.match(r"^\d+\. \*\*(.+?)\*\* — (.+)$", line)
            assert match, line
            sections[current]["steps"].append(
                {"title": match.group(1), "text": match.group(2)}
            )
            continue
        if line.startswith("- **"):
            match = re.match(r"^- \*\*(.+?):\*\* (.*)$", line)
            assert match, line
            sections[current][match.group(1)] = match.group(2)
            continue
        sections[current]["text"] = line
    return sections


def _md_strip_document(text: str) -> str:
    """Как ``voice_pipelines.strip_document_meta``: убрать первый H1 и штамп «Пайплайн».

    Вложенный `# Задание` из TASK.md (P1-07) — уже тело документа, а не метаданные.
    """
    kept = []
    title_removed = False
    for line in text.splitlines():
        if not title_removed and line.startswith("# "):
            title_removed = True
            continue
        if line.startswith("**Пайплайн:**"):
            continue
        kept.append(line)
    while kept and not kept[0].strip():
        kept.pop(0)
    while kept and not kept[-1].strip():
        kept.pop()
    return "\n".join(kept)


def _md_expected_student_texts(section: dict) -> dict:
    proc = _md_doc_sections(section["pipeline"]["processing_text"])
    cons = _md_doc_sections(section["pipeline"]["consent_text"])
    intro = proc["Знакомство"]
    steps = intro["steps"]
    assert len(steps) == 3
    expected = {
        "intro_eyebrow": intro["Надзаголовок"],
        "intro_title": intro["Заголовок"],
        "intro_greeting": intro["Приветствие"],
        "intro_description": _md_strip_document(section["pipeline"]["assignment_text"]),
        "intro_steps": steps,
        "step1_label": steps[0]["title"],
        "step2_label": steps[1]["title"],
        "step3_label": steps[2]["title"],
        "materials_title": proc["Материалы"]["Заголовок"],
        "materials_description": proc["Материалы"]["Описание"],
        "materials_upload_title": proc["Материалы"]["Заголовок загрузки"],
        "materials_upload_text": proc["Материалы"]["Подпись загрузки"],
        "voice_eyebrow": proc["Голосовая защита"]["Надзаголовок"],
        "voice_ready_title": proc["Голосовая защита"]["Заголовок экрана старта"],
        "voice_ready_text": proc["Голосовая защита"]["Текст экрана старта"],
        "voice_title": proc["Голосовая защита"]["Заголовок в диалоге"],
        "voice_mic_hint": proc["Голосовая защита"]["Подсказка в диалоге"],
        "voice_paused_hint": proc["Голосовая защита"]["Подсказка на паузе"],
        "consent_heading": cons["Заголовок"]["text"],
        "consent_label": cons["Текст чекбокса"]["text"],
        "consent_button": cons["Кнопка"]["text"],
        "completion_eyebrow": proc["Завершение"]["Надзаголовок"],
        "completion_title": proc["Завершение"]["Заголовок"],
        "completion_text": proc["Завершение"]["Текст"],
        "completion_note": proc["Завершение"]["Примечание"],
    }
    assert len(expected) == 25
    return expected


def test_f5a_i8_pipeline_json_verbatim_in_payloads():
    """F5A-I8/R5A: 25 ключей student_texts и consent_text — побайтно из md; H1/штампа нет."""
    for kind, kinds in (("ticket", ("ticket",)), ("case", ("case",))):
        with FV.StubVoiceServer() as server:
            client = _client_for(server)
            result = VP.ensure_pipelines(
                client, course="aith2027", spec=SPEC, cards=CARDS[:1], kinds=kinds
            )
            section = SPEC[kind]
            expected_texts = _md_expected_student_texts(section)
            expected_consent = _md_doc_sections(
                section["pipeline"]["consent_text"]
            )["Текст согласия"]["text"]
            dialog = _requests_by_path(server, "POST", "/dialog-models")[0]["json"]
            verifier = _requests_by_path(server, "POST", "/verifier-models")[0]["json"]
            pipeline_posts = _requests_by_path(server, "POST", "/pipelines")
            assert len(pipeline_posts) == 1
            pipeline = pipeline_posts[0]["json"]
            card = CARDS[0]
            assert dialog["role_prompt"] == section["dialog_model"]["role_prompt"]
            assert dialog["max_turns"] == section["dialog_model"]["max_turns"]
            assert dialog["max_duration_s"] == section["dialog_model"]["max_duration_s"]
            assert dialog["provider"] == section["dialog_model"]["provider"]
            assert dialog["voice"] == section["dialog_model"]["voice"]
            assert dialog["language"] == section["dialog_model"]["language"]
            assert verifier["role_prompt"] == section["verifier_model"]["role_prompt"]
            assert verifier["provider"] == section["verifier_model"]["provider"]
            assert verifier["model_id"] == section["verifier_model"]["model_id"]
            if kind == "ticket":
                assert dialog["question_bank"] == [
                    {"id": card["id"], "text": card["question"]}
                ]
                probing = dialog["probing_instructions"]
                for hint in card["hints"]:
                    assert hint in probing
                for item in card["criteria"]:
                    assert f"{item['level']}: {item['text']}" in probing
                assert "не зачитывать" in probing
                assert "Уточнения формулируйте сами" in probing
                assert verifier["criteria"][0]["id"] == "answer"
                assert verifier["criteria"][0]["label"] == (
                    section["verifier_model"]["criteria"][0]["label"]
                )
                assert verifier["criteria"][0]["levels"] == [
                    {"level": item["level"], "description": item["text"]}
                    for item in sorted(card["criteria"], key=lambda item: item["level"])
                ]
            else:
                assert "question_bank" not in dialog
                assert "probing_instructions" not in dialog
                assert [item["id"] for item in verifier["criteria"]] == [
                    "approach",
                    "decision",
                    "explanation",
                    "process",
                ]
                for built, source in zip(
                    verifier["criteria"], section["verifier_model"]["criteria"]
                ):
                    assert built["label"] == source["label"]
                    assert built["levels"] == [
                        {
                            "level": level,
                            "description": source["descriptions"][str(level)],
                        }
                        for level in source["levels"]
                    ]

            assert pipeline["name"] in result.names
            assert pipeline["allowed_file_types"] == (
                section["pipeline"]["allowed_file_types"]
            )
            assert pipeline["status"] == "active"
            assert pipeline["consent_text"] == expected_consent
            assert len(pipeline["student_texts"]) == 25
            assert pipeline["student_texts"] == expected_texts
            assert "processing_text" not in pipeline
            assert "assignment_text" not in pipeline
            assert all(
                "**Пайплайн:**" not in value
                for value in pipeline["student_texts"].values()
                if isinstance(value, str)
            )
            dumped = json.dumps(pipeline, ensure_ascii=False)
            assert "**Пайплайн:**" not in dumped
            assert "# Тексты этапов" not in dumped
            assert "# Текст согласия" not in dumped
            if kind == "case":
                assert "# Задание для сдачи" not in dumped
            if kind == "ticket":
                assert pipeline["student_texts"]["intro_description"] == (
                    section["pipeline"]["assignment_text"]
                )
            else:
                assert pipeline["student_texts"]["intro_description"].startswith(
                    "**Формат сдачи:**"
                )

# ---------------------------------------------------------------------------
# F5A-I5: тело create_link и отсутствие лишнего
# ---------------------------------------------------------------------------


def test_f5a_i5_link_request_body():
    """F5A-I5: тело create_link — ровно {count, student_labels, expires_at}; лишнего нет."""
    with FV.StubVoiceServer() as server:
        client = _client_for(server)
        result = VP.ensure_pipelines(
            client, course="aith2027", spec=SPEC, cards=CARDS[:1], kinds=("ticket", "case")
        )
        pipeline_id = result.ticket["p1-01"]
        expires = datetime(2027, 1, 16, 10, 10, tzinfo=MSK)
        created = client.create_link(
            pipeline_id,
            student_label="Иванов Иван Иванович",
            expires_at=expires,
        )
        assert created["url"].startswith(server.base_url + "/i/TESTTOKEN")
        link_posts = [
            req
            for req in server.requests
            if req["method"] == "POST" and req["path"].endswith("/links")
        ]
        assert len(link_posts) == 1
        body = link_posts[0]["json"]
        assert body == {
            "count": 1,
            "student_labels": ["Иванов Иван Иванович"],
            "expires_at": expires.isoformat(),
        }
        assert set(body) == {"count", "student_labels", "expires_at"}

        # Ни в одном теле запроса нет полей варианта/seed/student_ref/контекста.
        def all_keys(value: object) -> set[str]:
            keys: set[str] = set()
            if isinstance(value, dict):
                for key, child in value.items():
                    keys.add(str(key))
                    keys |= all_keys(child)
            elif isinstance(value, list):
                for child in value:
                    keys |= all_keys(child)
            return keys

        forbidden_keys = {
            "вариант",
            "variant",
            "variant_id",
            "seed",
            "student_ref",
            "context",
            "external_ref",
            "idempotency_key",
        }
        for req in server.requests:
            if req["json"] is not None:
                assert not (all_keys(req["json"]) & forbidden_keys), req["path"]
        # question_bank есть только у билетной dialog-модели (вопрос билета из карточки).
        dialog_posts = _requests_by_path(server, "POST", "/dialog-models")
        question_banks = [req["json"].get("question_bank") for req in dialog_posts]
        assert sum(1 for qb in question_banks if qb) == 1
        assert all(
            qb is None for req in _requests_by_path(server, "POST", "/pipelines")
            for qb in [req["json"].get("question_bank")]
        )


# ---------------------------------------------------------------------------
# F5A-I9: повторы
# ---------------------------------------------------------------------------


def test_f5a_i9_retry_policy(monkeypatch):
    """F5A-I9: GET/логин — до 3 повторов (1/2/4 с), 4xx — без повтора, create_link — 1 попытка."""
    # GET: 2 × ConnectionError → успех на 3-й
    calls = {"n": 0}
    sleeps: list[float] = []

    def fake_get_then_ok(request, timeout=None):
        calls["n"] += 1
        if calls["n"] <= 2:
            raise ConnectionError("boom")
        return _FakeResponse({"paths": {}})

    monkeypatch.setattr(VC.urllib.request, "urlopen", fake_get_then_ok)
    client = VC.VoiceServiceClient(
        "http://voice.invalid", env=ENV, sleep=sleeps.append
    )
    assert client.probe_api_level() == "v0"
    assert calls["n"] == 3
    assert sleeps == [1.0, 2.0]

    # GET: 4 × ConnectionError → VoiceError, паузы 1/2/4
    calls["n"] = 0
    sleeps.clear()

    def fake_always_fail(request, timeout=None):
        calls["n"] += 1
        raise ConnectionError("boom")

    monkeypatch.setattr(VC.urllib.request, "urlopen", fake_always_fail)
    with pytest.raises(VC.VoiceError):
        client.probe_api_level()
    assert calls["n"] == 4, "1 попытка + 3 повтора"
    assert sleeps == [1.0, 2.0, 4.0]

    # 401/404/422 — ровно один запрос, без повторов
    for status in (401, 404, 422):
        calls["n"] = 0
        sleeps.clear()

        def fail_status(request, timeout=None, _status=status):
            calls["n"] += 1
            raise _http_error(
                request.full_url, _status, {"error": {"code": "x", "message": "err"}}
            )

        monkeypatch.setattr(VC.urllib.request, "urlopen", fail_status)
        with pytest.raises(VC.VoiceError):
            client.probe_api_level()
        assert calls["n"] == 1, status
        assert sleeps == [], status

    # create_link: таймаут → ровно 1 запрос, VoiceError(kind="unknown")
    calls["n"] = 0
    sleeps.clear()

    def timeout_link(request, timeout=None):
        calls["n"] += 1
        raise TimeoutError("timed out")

    monkeypatch.setattr(VC.urllib.request, "urlopen", timeout_link)
    client._token = "TESTTOKEN"  # обходим login; проверяем именно POST ссылки
    with pytest.raises(VC.VoiceError) as excinfo:
        client.create_link(
            "pipeline-id",
            student_label="Иванов Иван Иванович",
            expires_at=datetime(2027, 1, 16, 10, 10, tzinfo=MSK),
        )
    assert excinfo.value.kind == "unknown"
    assert excinfo.value.code == "unknown"
    assert calls["n"] == 1, "POST ссылки не повторяется"
    assert sleeps == []


# ---------------------------------------------------------------------------
# F5A-I3: никаких секретов в ошибках и repr
# ---------------------------------------------------------------------------


def test_f5a_i3_no_secrets_in_errors_and_repr(monkeypatch, capsys):
    """F5A-I3: токен/JWT/пароль не в VoiceError, repr(client); stdout клиента пуст."""
    password = "TESTPASSWORD-SECRET-42"
    jwt = "TEST" + "JWT" + "-secret-value-0001"
    link_token = "TESTTOKENLINK" + "0001"
    client = VC.VoiceServiceClient(
        "http://voice.invalid",
        env={"VOICE_ADMIN_USER": "admin@example.com", "VOICE_ADMIN_PASSWORD": password},
        sleep=lambda _: None,
    )
    text = repr(client) + str(client)
    for secret in (password, jwt, link_token, "/i/" + link_token):
        assert secret not in text
    assert "Bearer" not in text

    # login 401: текст ошибки без пароля/JWT
    def unauth(request, timeout=None):
        raise _http_error(
            request.full_url,
            401,
            {"error": {"code": "unauthorized", "message": "Invalid credentials " + password}},
        )

    monkeypatch.setattr(VC.urllib.request, "urlopen", unauth)
    with pytest.raises(VC.VoiceError) as excinfo:
        client.login()
    error_text = str(excinfo.value) + repr(excinfo.value)
    assert password not in error_text
    assert jwt not in error_text

    # 500 на create_link: сообщение сервиса с токеном/JWT не протекает
    client._token = jwt

    def fail_500(request, timeout=None):
        raise _http_error(
            request.full_url,
            500,
            {
                "error": {
                    "code": "conflict",
                    "message": f"token {jwt} url /i/{link_token}",
                }
            },
        )

    monkeypatch.setattr(VC.urllib.request, "urlopen", fail_500)
    with pytest.raises(VC.VoiceError) as excinfo2:
        client.create_link(
            "pipeline-id",
            student_label="Иванов Иван Иванович",
            expires_at=datetime(2027, 1, 16, 10, 10, tzinfo=MSK),
        )
    text2 = str(excinfo2.value) + repr(excinfo2.value)
    assert jwt not in text2
    assert link_token not in text2
    assert "/i/" + link_token not in text2

    # таймаут: исход неизвестен, токена в тексте нет
    def fail_timeout(request, timeout=None):
        raise TimeoutError("timed out")

    monkeypatch.setattr(VC.urllib.request, "urlopen", fail_timeout)
    with pytest.raises(VC.VoiceError) as excinfo3:
        client.create_link(
            "pipeline-id",
            student_label="Иванов Иван Иванович",
            expires_at=datetime(2027, 1, 16, 10, 10, tzinfo=MSK),
        )
    assert excinfo3.value.kind == "unknown"
    assert jwt not in str(excinfo3.value)

    # Клиент не печатает в stdout ни токен, ни пароль.
    captured = capsys.readouterr()
    assert password not in captured.out + captured.err
    assert jwt not in captured.out + captured.err


def test_f5a_i3_client_against_stub_prints_no_token(capsys):
    """F5A-I3: против stub клиент не печатает токен в stdout/stderr."""
    with FV.StubVoiceServer() as server:
        client = _client_for(server)
        client.login()
        client.list_pipelines()
        captured = capsys.readouterr()
        assert server.token not in captured.out + captured.err
        assert "TESTTOKEN" not in captured.out + captured.err


# ---------------------------------------------------------------------------
# Клиент end-to-end против stub
# ---------------------------------------------------------------------------


def test_f5a_client_against_stub(monkeypatch, capsys):
    """E2E: login → list → create → links → revoke → sessions по фикстурам; timeout=30."""
    real_urlopen = urllib.request.urlopen
    timeouts: list[float] = []

    def spy_urlopen(request, *args, **kwargs):
        timeouts.append(kwargs.get("timeout", args[0] if args else None))
        return real_urlopen(request, *args, **kwargs)

    with FV.StubVoiceServer() as server:
        monkeypatch.setattr(VC.urllib.request, "urlopen", spy_urlopen)
        client = _client_for(server)
        assert client.timeout == 30
        client.login()
        assert server.requests[0]["path"] == "/api/v1/admin/login"
        assert "authorization" not in server.requests[0]["headers"]
        assert client.list_models("dialog") == []

        dialog = client.create_model(
            "dialog",
            {"name": "aith2027-p1-case-test-dialog", "provider": "yandex_realtime", "voice": "denis"},
        )
        assert dialog["name"] == "aith2027-p1-case-test-dialog"
        assert [item["id"] for item in client.list_models("dialog")] == [dialog["id"]]

        verifier = client.create_model(
            "verifier",
            {
                "name": "aith2027-p1-case-test-verifier",
                "provider": "deepseek",
                "criteria": [{"id": "answer", "label": "Ответ", "levels": [{"level": 0, "description": ""}]}],
            },
        )
        assert client.list_models("verifier")[0]["name"].endswith("-verifier")

        pipeline = client.create_pipeline(
            {
                "name": "aith2027-p1-case-test",
                "dialog_model_id": dialog["id"],
                "verifier_model_id": verifier["id"],
                "allowed_file_types": ["txt"],
                "status": "active",
            }
        )
        assert [item["id"] for item in client.list_pipelines()] == [pipeline["id"]]

        expires = datetime(2027, 1, 16, 10, 10, tzinfo=MSK)
        link = client.create_link(
            pipeline["id"], student_label="Иванов Иван Иванович", expires_at=expires
        )
        assert link["status"] == "created"
        assert link["url"] == server.base_url + "/i/TESTTOKENSTUBLINK0001"
        assert link["expires_at"] == expires.isoformat()
        links = client.list_links(pipeline["id"])
        assert len(links) == 1
        assert links[0]["id"] == link["id"]
        assert "url" not in links[0]

        server.add_session(
            pipeline["id"],
            link["id"],
            assessment=_assessment("draft", {"answer": 5}),
        )
        sessions = client.list_sessions(pipeline["id"])
        assert len(sessions) == 1
        assert sessions[0]["status"] == "completed"
        assert sessions[0]["assessment"]["criteria_results"][0]["level"] == 5
        assert client.get_session(sessions[0]["id"])["id"] == sessions[0]["id"]

        client.revoke_link(link["id"])
        assert client.list_links(pipeline["id"])[0]["status"] == "revoked"

        # Authorization есть только после login
        paths = [(req["method"], req["path"]) for req in server.requests]
        assert paths[0] == ("POST", "/api/v1/admin/login")
        for req in server.requests[1:]:
            assert req["headers"].get("authorization") == "Bearer " + server.token
        # срок 30 с доходил до urlopen для каждого запроса
        assert timeouts and all(float(value) == 30.0 for value in timeouts)
        # токен не печатался
        assert server.token not in capsys.readouterr().out


def test_f5a_client_paginates_100(monkeypatch):
    """V0: список моделей/пайплайнов пагинируется (limit=100, offset 0/100)."""
    with FV.StubVoiceServer() as server:
        for index in range(150):
            pipeline_id = f"pipeline-{index:04d}"
            server.pipelines[pipeline_id] = {
                "id": pipeline_id,
                "name": f"aith2027-p1-ticket-p1-{index:02d}-deadbeef",
                "status": "active",
            }
        client = _client_for(server)
        items = client.list_pipelines()
        assert len(items) == 150
        requests = [
            req
            for req in server.requests
            if req["method"] == "GET" and req["path"] == "/api/v1/admin/pipelines"
        ]
        assert len(requests) == 2
        assert requests[0]["query"]["limit"] == ["100"]
        assert requests[0]["query"]["offset"] == ["0"]
        assert requests[1]["query"]["offset"] == ["100"]


# ---------------------------------------------------------------------------
# D5A-11: map_status
# ---------------------------------------------------------------------------


def test_f5a_map_status():
    """D5A-11: таблица статусов и оценок; finalized не перезаписывается."""
    now = datetime(2027, 1, 16, 12, 0, tzinfo=timezone.utc)
    future = (now + timedelta(hours=1)).isoformat()
    past = (now - timedelta(hours=1)).isoformat()

    # revoked
    row = _row()
    updates, warnings = VP.map_status(
        row, "ticket", {"id": "l1", "status": "revoked", "expires_at": future}, [], now=now
    )
    assert updates == {"статус_билета": "отозвано"}
    assert warnings == []

    # completed + draft → завершено, черновик
    row = _row()
    link = {"id": "l2", "status": "completed", "expires_at": future}
    sessions = [
        {
            "id": "s1",
            "link_id": "l2",
            "status": "completed",
            "assessment": _assessment("draft", {"answer": 7}),
        }
    ]
    updates, _ = VP.map_status(row, "ticket", link, sessions, now=now)
    assert updates == {"статус_билета": "завершено", "оценка_билета_черновик": "7"}
    assert "оценка_билета" not in updates

    # completed + finalized → завершено, финальная оценка; черновик не трогаем
    row = _row()
    sessions = [
        {
            "id": "s2",
            "link_id": "l3",
            "status": "completed",
            "assessment": _assessment("finalized", {"answer": 9}),
        }
    ]
    updates, _ = VP.map_status(
        row, "ticket", {"id": "l3", "status": "completed", "expires_at": future}, sessions, now=now
    )
    assert updates == {"статус_билета": "завершено", "оценка_билета": "9"}

    # assessment (любой статус) → завершено даже у created-ссылки
    row = _row()
    sessions = [
        {
            "id": "s3",
            "link_id": "l4",
            "status": "completed",
            "assessment": _assessment("draft", {"answer": 4}),
        }
    ]
    updates, _ = VP.map_status(
        row, "ticket", {"id": "l4", "status": "created", "expires_at": future}, sessions, now=now
    )
    assert updates["статус_билета"] == "завершено"
    assert updates["оценка_билета_черновик"] == "4"

    # expired → истекло; иначе — выдано
    row = _row()
    updates, _ = VP.map_status(
        row, "ticket", {"id": "l5", "status": "created", "expires_at": past}, [], now=now
    )
    assert updates == {"статус_билета": "истекло"}
    updates, _ = VP.map_status(
        row, "ticket", {"id": "l6", "status": "created", "expires_at": future}, [], now=now
    )
    assert updates == {"статус_билета": "выдано"}

    # failed без assessment → статус по времени + предупреждение
    row = _row()
    sessions = [{"id": "s6", "link_id": "l7", "status": "failed", "assessment": None}]
    updates, warnings = VP.map_status(
        row, "ticket", {"id": "l7", "status": "created", "expires_at": future}, sessions, now=now
    )
    assert updates == {"статус_билета": "выдано"}
    assert warnings and "failed" in warnings[0]

    # finalized окончателен: заполненная финальная колонка не перезаписывается
    row = _row()
    row["оценка_билета"] = "9"
    sessions = [
        {
            "id": "s8",
            "link_id": "l8",
            "status": "completed",
            "assessment": _assessment("finalized", {"answer": 10}),
        }
    ]
    updates, _ = VP.map_status(
        row, "ticket", {"id": "l8", "status": "completed", "expires_at": future}, sessions, now=now
    )
    assert "оценка_билета" not in updates
    assert updates.get("статус_билета") == "завершено"

    # case: критерии в порядке criteria_ids (approach/decision/explanation/process)
    row = _row()
    sessions = [
        {
            "id": "s9",
            "link_id": "l9",
            "status": "completed",
            "assessment": _assessment(
                "finalized",
                {"process": 0, "explanation": 2, "approach": 2, "decision": 1},
            ),
        }
    ]
    updates, _ = VP.map_status(
        row, "case", {"id": "l9", "status": "completed", "expires_at": future}, sessions, now=now
    )
    assert updates == {"статус_защиты": "завершено", "критерии_защиты": "2/1/2/0"}
    assert "критерии_защиты_черновик" not in updates

    # case draft → только черновик
    row = _row()
    sessions = [
        {
            "id": "s10",
            "link_id": "l10",
            "status": "completed",
            "assessment": _assessment(
                "draft", {"approach": 1, "decision": 0, "explanation": 2, "process": 1}
            ),
        }
    ]
    updates, _ = VP.map_status(
        row, "case", {"id": "l10", "status": "completed", "expires_at": future}, sessions, now=now
    )
    assert updates == {
        "статус_защиты": "завершено",
        "критерии_защиты_черновик": "1/0/2/1",
    }

    # finalized защита не перезаписывается
    row = _row()
    row["критерии_защиты"] = "2/2/2/2"
    updates, _ = VP.map_status(
        row, "case", {"id": "l9", "status": "completed", "expires_at": future}, sessions, now=now
    )
    assert "критерии_защиты" not in updates

    # чужие link_id отфильтровываются
    row = _row()
    sessions = [
        {"id": "foreign", "link_id": "other", "status": "completed",
         "assessment": _assessment("finalized", {"answer": 10})}
    ]
    updates, _ = VP.map_status(
        row, "ticket", {"id": "l11", "status": "created", "expires_at": future}, sessions, now=now
    )
    assert updates == {"статус_билета": "выдано"}


# ---------------------------------------------------------------------------
# D5A-10 (чистая часть): осиротевшие
# ---------------------------------------------------------------------------


def test_f5a_find_orphans():
    """D5A-10: ссылка сервиса без id в реестре и с ФИО из списка — осиротевшая."""
    fake = FV.FakeVoiceClient()
    result = VP.ensure_pipelines(
        fake, course="aith2027", spec=SPEC, cards=CARDS[:2], kinds=("ticket", "case")
    )
    ticket_pid = result.ticket["p1-01"]
    case_pid = result.case
    fake.create_link(
        ticket_pid,
        student_label="Иванов Иван Иванович",
        expires_at=datetime(2027, 1, 16, 10, 10, tzinfo=MSK),
    )
    fake.create_link(
        case_pid,
        student_label="Петров Пётр Петрович",
        expires_at=datetime(2027, 1, 16, 18, 20, tzinfo=MSK),
    )
    rows = [
        {"билет": "p1-01", "фио": "Иванов Иван Иванович", "id_ссылки_билета": "", "id_ссылки_защиты": ""},
        {"билет": "p1-02", "фио": "Петров Пётр Петрович", "id_ссылки_билета": "", "id_ссылки_защиты": ""},
    ]
    orphans = VP.find_orphans(
        fake, result, rows, ["Иванов Иван Иванович", "Петров Пётр Петрович"]
    )
    assert len(orphans) == 2
    assert {item["kind"] for item in orphans} == {"ticket", "case"}
    assert all(item["link_id"] == item["id"] for item in orphans)
    assert {item["student_label"] for item in orphans} == {
        "Иванов Иван Иванович",
        "Петров Пётр Петрович",
    }
    # тот, чей id уже в реестре, не осиротевший
    first = orphans[0]
    if first["kind"] == "ticket":
        rows[0]["id_ссылки_билета"] = first["id"]
    else:
        rows[1]["id_ссылки_защиты"] = first["id"]
    remaining = VP.find_orphans(
        fake, result, rows, ["Иванов Иван Иванович", "Петров Пётр Петрович"]
    )
    assert len(remaining) == 1
    # чужой student_label (не из списка) — не осиротевшая
    fake.create_link(
        ticket_pid,
        student_label="Чужой Человек",
        expires_at=datetime(2027, 1, 16, 10, 10, tzinfo=MSK),
    )
    assert len(
        VP.find_orphans(
            fake, result, rows, ["Иванов Иван Иванович", "Петров Пётр Петрович"]
        )
    ) == 1


# ---------------------------------------------------------------------------
# Контрактный фикстур: обезличенность и форма
# ---------------------------------------------------------------------------


def test_f5a_i12_pipeline_body_within_pipeline_in():
    """F5A-I12/R5A: тело create_pipeline ⊆ PipelineIn V0 (ключи — из contract.json)."""
    allowed = set(CONTRACT["openapi_keys"]["PipelineIn"])
    assert "student_texts" in allowed
    assert "processing_text" not in allowed and "assignment_text" not in allowed
    for kind in ("ticket", "case"):
        payload = VP.build_pipeline_payload(
            "aith2027-p1-case-test", SPEC[kind], "dialog-id", "verifier-id"
        )
        assert set(payload) <= allowed
        assert "processing_text" not in payload
        assert "assignment_text" not in payload
        assert len(payload["student_texts"]) == 25
        assert payload["status"] == "active"
    with FV.StubVoiceServer() as server:
        client = _client_for(server)
        VP.ensure_pipelines(
            client, course="aith2027", spec=SPEC, cards=CARDS[:1], kinds=("ticket",)
        )
        body = _requests_by_path(server, "POST", "/pipelines")[0]["json"]
        assert set(body) <= allowed
        assert set(body["student_texts"]) == set(VP.STUDENT_TEXT_KEYS)
    example = next(
        item for item in CONTRACT["exchanges"] if item["name"] == "create_pipeline"
    )
    assert set(example["request"]["json"]) <= allowed


def test_f5a_parse_md_spec_missing_label_fails():
    """R5A: пропавшая/лишняя метка или раздел md → VoiceError, а не пустой student_texts."""
    def _copy(kind: str) -> dict:
        return json.loads(json.dumps(SPEC[kind], ensure_ascii=False))

    # (а) удалили метку из processing_text
    section = _copy("ticket")
    lines = section["pipeline"]["processing_text"].splitlines()
    kept = [line for line in lines if not line.startswith("- **Подсказка на паузе:**")]
    assert len(kept) == len(lines) - 1
    section["pipeline"]["processing_text"] = "\n".join(kept)
    with pytest.raises(VC.VoiceError) as excinfo:
        VP.build_pipeline_payload("name", section, "d", "v")
    assert excinfo.value.code == "voice_pipeline"
    assert "нет метки" in str(excinfo.value)

    # (б) удалили раздел из consent_text
    section = _copy("ticket")
    consent_text = section["pipeline"]["consent_text"]
    assert "## Кнопка" in consent_text
    section["pipeline"]["consent_text"] = consent_text.split("## Кнопка")[0].rstrip("\n")
    with pytest.raises(VC.VoiceError) as excinfo:
        VP.build_pipeline_payload("name", section, "d", "v")
    assert excinfo.value.code == "voice_pipeline"
    assert "нет раздела" in str(excinfo.value)

    # (в) лишняя метка в разделе
    section = _copy("ticket")
    section["pipeline"]["processing_text"] += "\n- **Чужая метка:** x"
    with pytest.raises(VC.VoiceError) as excinfo:
        VP.build_pipeline_payload("name", section, "d", "v")
    assert excinfo.value.code == "voice_pipeline"
    assert "лишняя метка" in str(excinfo.value)

    # parse_md_spec: шаги и метки на месте, H1/штампа в разделах нет
    parsed = VP.parse_md_spec(SPEC["ticket"]["pipeline"]["processing_text"])
    assert [item["title"] for item in parsed["Знакомство"]["steps"]] == [
        "Материалы",
        "Голосовая защита",
        "Проверка",
    ]
    assert "Надзаголовок" in parsed["Знакомство"]
    assert all("# " not in key for key in parsed)


def test_contract_fixture_is_redacted_and_complete():
    """Контракт: все вызовы есть, токены-заглушки, нет JWT-подстрок/служебных логов."""
    raw = (TESTS / "fixtures" / "voice_v0" / "contract.json").read_text(encoding="utf-8")
    assert "e" + "yJ" not in raw
    assert "access.log" not in raw
    assert "TESTTOKEN" in raw
    names = {item["name"] for item in CONTRACT["exchanges"]}
    assert {
        "login",
        "list_dialog_models",
        "create_dialog_model",
        "list_verifier_models",
        "create_verifier_model",
        "list_pipelines",
        "create_pipeline",
        "create_link",
        "list_links",
        "revoke_link",
        "list_sessions",
        "get_session",
    } <= names
    pipeline_example = next(
        item for item in CONTRACT["exchanges"] if item["name"] == "create_pipeline"
    )
    body = pipeline_example["request"]["json"]
    allowed = set(CONTRACT["openapi_keys"]["PipelineIn"])
    assert set(body) <= allowed
    assert len(body["student_texts"]) == 25
    assert "processing_text" not in body
    assert "assignment_text" not in body
    assert body["consent_text"].startswith("Я согласен(на)")
    assert "# " not in body["consent_text"][:10]
    assert "**Пайплайн:**" not in body["consent_text"]
    assert "intro_description" in body["student_texts"]
    assert body["status"] == "active"
    assert CONTRACT["field_map"]["service_gaps"] == []
    assert CONTRACT["field_map"]["student_texts_map"]["keys_count"] == 25
    assert set(CONTRACT["openapi_keys"]["PipelineIn"]) == {
        "name", "dialog_model_id", "verifier_model_id", "allowed_file_types",
        "max_file_size_bytes", "max_total_bytes", "max_files",
        "default_duration_s", "consent_text", "student_texts", "status",
    }
