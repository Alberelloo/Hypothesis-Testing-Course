"""Пайплайны voice-defence V0: имена, payload'ы, ensure, осиротевшие, статусы.

P1-02, 5A-1 (T5A.2, T5A.4; D5A-5…D5A-11). Библиотека без встраивания в CLI.
Чистые функции + тонкий слой над ``VoiceClient`` (сеть — только через клиент).
Имена полей запросов сверены с ``openapi.json`` сервиса V0 (smoke шага 0):
DialogModelIn, VerifierModelIn, PipelineIn, LinkGenerateRequest, Criterion.

Важно (см. отчёт 5A-1): ``PipelineIn`` сервиса V0 **не содержит**
``processing_text``/``assignment_text`` — эти два поля D5A-6/F5A-I8 кладутся
в тело запроса как есть (Pydantic V0 молча игнорирует лишние, как
``external_ref``); ``student_texts`` не передаём. Это зафиксировано в
``tests/fixtures/voice_v0/contract.json``.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import tomllib
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

_SITE_DIR = Path(__file__).resolve().parent
_added_site_path = str(_SITE_DIR) not in sys.path
if _added_site_path:
    sys.path.insert(0, str(_SITE_DIR))

from voice_client import VoiceError  # noqa: E402

if _added_site_path:
    try:
        sys.path.remove(str(_SITE_DIR))
    except ValueError:
        pass

PIPELINES_REL = Path("docs") / "design" / "voice-defense" / "pipelines"
SKELETONS_REL = Path("practice-kit") / "skeletons"
CASES_REL = Path("practice-kit") / "cases"
CASE_CRITERIA_IDS: tuple[str, ...] = ("approach", "conditions", "artifact", "decision")
TICKET_ANSWER_ID = "answer"

_CARD_KEYS = ("id", "question", "hints", "criteria")
_META_KEYS = frozenset({"source", "status"})


@dataclass(frozen=True)
class Pipelines:
    """Результат ``ensure_pipelines``: id пайплайнов по билетам / кейсу."""

    course: str
    slug: str
    ticket: dict[str, str] = field(default_factory=dict)
    case: str | None = None
    names: dict[str, str] = field(default_factory=dict)

    def pipeline_for(self, kind: str, ticket_id: str | None = None) -> str | None:
        if kind == "ticket":
            return self.ticket.get(ticket_id or "")
        if kind == "case":
            return self.case
        return None


# ---------------------------------------------------------------------------
# D5A-7: каталог пайплайна по полю practice == skeleton id
# ---------------------------------------------------------------------------


def find_pipeline_dir(root: str | Path, skeleton_id: str) -> Path:
    """Каталог ``pipeline.json``, у которого ``practice == skeleton_id``.

    Ровно одно совпадение среди ``docs/design/voice-defense/pipelines/*/``;
    иначе ``VoiceError`` (D5A-7).
    """
    base = Path(root) / PIPELINES_REL
    matches: list[Path] = []
    for path in sorted(base.glob("*/pipeline.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise VoiceError(
                "voice_pipeline", f"не удалось прочитать {path}: {exc}"
            ) from None
        if isinstance(data, dict) and data.get("practice") == skeleton_id:
            matches.append(path.parent)
    if len(matches) != 1:
        found = ", ".join(str(path.name) for path in matches) or "нет"
        raise VoiceError(
            "voice_pipeline",
            f"каталог пайплайна для практики {skeleton_id!r}: найдено {len(matches)} "
            f"({found}), нужен ровно один",
        )
    return matches[0]


def load_pipeline_spec(root: str | Path, skeleton_id: str | None = None) -> dict:
    """Загрузить ``pipeline.json`` по ``practice`` (D5A-7).

    ``skeleton_id=None`` допустим, только если во всех каталогах ровно один
    ``pipeline.json`` (удобство тестов/смоука); иначе — ``VoiceError``.
    """
    if skeleton_id is None:
        base = Path(root) / PIPELINES_REL
        found: list[str] = []
        for path in sorted(base.glob("*/pipeline.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                raise VoiceError(
                    "voice_pipeline", f"не удалось прочитать {path}: {exc}"
                ) from None
            if isinstance(data, dict) and isinstance(data.get("practice"), str):
                found.append(data["practice"])
        if len(found) != 1:
            raise VoiceError(
                "voice_pipeline",
                f"не удалось однозначно выбрать pipeline.json: практик найдено {len(found)}",
            )
        skeleton_id = found[0]
    directory = find_pipeline_dir(root, skeleton_id)
    path = directory / "pipeline.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise VoiceError("voice_pipeline", f"не удалось прочитать {path}: {exc}") from None
    if not isinstance(data, dict):
        raise VoiceError("voice_pipeline", f"{path}: ожидался JSON-объект")
    return data


def skeleton_id_for_case(root: str | Path, case_id: str) -> str:
    """Skeleton id из ``practice-kit/cases/<case_id>/case.toml`` (``skeleton``)."""
    path = Path(root) / CASES_REL / case_id / "case.toml"
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, tomllib.TOMLDecodeError) as exc:
        raise VoiceError(
            "voice_pipeline", f"не удалось прочитать {path}: {exc}"
        ) from None
    skeleton = data.get("skeleton")
    if not isinstance(skeleton, str) or not skeleton.strip():
        raise VoiceError("voice_pipeline", f"в {path} не задано поле skeleton")
    return skeleton.strip()


def load_ticket_cards(root: str | Path, skeleton_id: str) -> list[dict]:
    """Карточки билетов из ``practice-kit/skeletons/<id>/tickets.toml``."""
    path = Path(root) / SKELETONS_REL / skeleton_id / "tickets.toml"
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, tomllib.TOMLDecodeError) as exc:
        raise VoiceError("voice_pipeline", f"не удалось прочитать {path}: {exc}") from None
    cards = data.get("ticket")
    if not isinstance(cards, list) or not cards:
        raise VoiceError("voice_pipeline", f"в {path} нет карточек [[ticket]]")
    return [dict(card) for card in cards if isinstance(card, dict)]


def practice_slug(skeleton_id: str) -> str:
    """Слаг практики — часть skeleton id до первого дефиса (D5A-5)."""
    slug = str(skeleton_id).split("-", 1)[0].strip()
    if not slug:
        raise VoiceError("voice_pipeline", f"пустой слаг практики из {skeleton_id!r}")
    return slug


# ---------------------------------------------------------------------------
# D5A-5: имена и hash8
# ---------------------------------------------------------------------------


def strip_meta(value: Any) -> Any:
    """Копия JSON-значения без метаданных ``source``/``status`` (рекурсивно)."""
    if isinstance(value, dict):
        return {
            key: strip_meta(child)
            for key, child in value.items()
            if key not in _META_KEYS
        }
    if isinstance(value, list):
        return [strip_meta(child) for child in value]
    if isinstance(value, tuple):
        return [strip_meta(child) for child in value]
    return value


def _canonical_json(value: Any) -> str:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )


def hash8(value: Any) -> str:
    """Первые 8 hex sha256 канонического JSON без ``source``/``status``."""
    return hashlib.sha256(_canonical_json(strip_meta(value)).encode("utf-8")).hexdigest()[:8]


def pipeline_name(
    course: str,
    slug: str,
    kind: str,
    ticket_id: str | None,
    hash8_value: str,
) -> str:
    """Имя пайплайна (D5A-5): билет — с ``ticket_id``, кейс — без него."""
    if kind == "ticket":
        if not ticket_id:
            raise VoiceError("voice_pipeline", "для имени билета нужен ticket_id")
        return f"{course}-{slug}-ticket-{ticket_id}-{hash8_value}"
    if kind == "case":
        return f"{course}-{slug}-case-{hash8_value}"
    raise VoiceError("voice_usage", f"неизвестный вид пайплайна: {kind!r}")


def ticket_hash_input(section: Mapping[str, Any], card: Mapping[str, Any]) -> dict:
    """``{секция ticket, карточка {id, question, hints, criteria}}`` для hash8."""
    brief = {key: card.get(key) for key in _CARD_KEYS}
    return {"ticket": strip_meta(dict(section)), "card": brief}


def _pick(source: Mapping[str, Any], keys: Sequence[str]) -> dict:
    return {key: source[key] for key in keys if key in source}


# ---------------------------------------------------------------------------
# D5A-6: payload'ы моделей и пайплайна (JSON без переформулирования)
# ---------------------------------------------------------------------------


def probing_instructions(section: Mapping[str, Any], card: Mapping[str, Any]) -> str:
    """``probing_static`` + hints + якоря 0/5/10 карточки + «уточнения сами»."""
    dialog_model = section["dialog_model"]
    parts: list[str] = []
    static = dialog_model.get("probing_static")
    if isinstance(static, str) and static:
        parts.append(static)
    hints = [str(hint) for hint in (card.get("hints") or []) if str(hint)]
    if hints:
        parts.append("Подсказки для уточняющих вопросов (не зачитывать студенту):")
        parts.extend(f"- {hint}" for hint in hints)
    anchors = [
        f"{item['level']}: {item['text']}"
        for item in sorted(card.get("criteria") or [], key=lambda item: item["level"])
    ]
    if anchors:
        parts.append("Якоря ответа (не зачитывать): " + " / ".join(anchors))
    parts.append("Уточнения формулируйте сами — по ответу студента.")
    return "\n".join(parts)


def _ticket_verifier_criteria(
    section: Mapping[str, Any], card: Mapping[str, Any]
) -> list[dict]:
    reference = section["verifier_model"]["criteria"][0]
    levels = [
        {"level": int(item["level"]), "description": item["text"]}
        for item in sorted(card.get("criteria") or [], key=lambda item: item["level"])
    ]
    return [
        {
            "id": reference["id"],
            "label": reference["label"],
            "levels": levels,
        }
    ]


def _case_verifier_criteria(section: Mapping[str, Any]) -> list[dict]:
    criteria: list[dict] = []
    for criterion in section["verifier_model"]["criteria"]:
        descriptions = criterion.get("descriptions") or {}
        levels = [
            {
                "level": int(level),
                "description": str(descriptions.get(str(level), "")),
            }
            for level in criterion["levels"]
        ]
        criteria.append(
            {"id": criterion["id"], "label": criterion["label"], "levels": levels}
        )
    return criteria


def build_model_payloads(
    kind: str, section: Mapping[str, Any], card: Mapping[str, Any] | None = None
) -> tuple[dict, dict]:
    """POST-payload'ы моделей ``(dialog, verifier)`` без поля ``name``.

    ``kind`` — ``"ticket"`` | ``"case"``; ``section`` — секция ``pipeline.json``.
    Имена полей — по ``DialogModelIn``/``VerifierModelIn`` V0; ``name``
    добавляет ``ensure_pipelines``.
    """
    if kind not in ("ticket", "case"):
        raise VoiceError("voice_usage", f"неизвестный вид пайплайна: {kind!r}")
    dialog_source = section.get("dialog_model")
    verifier_source = section.get("verifier_model")
    if not isinstance(dialog_source, Mapping) or not isinstance(verifier_source, Mapping):
        raise VoiceError("voice_pipeline", f"{kind}: нет dialog_model/verifier_model")

    dialog = _pick(
        dialog_source,
        (
            "provider",
            "model_id",
            "voice",
            "language",
            "role_prompt",
            "max_turns",
            "max_duration_s",
        ),
    )
    verifier = _pick(verifier_source, ("provider", "model_id", "role_prompt"))

    if kind == "ticket":
        if not isinstance(card, Mapping):
            raise VoiceError("voice_payload", "для билетного пайплайна нужна карточка")
        for key in ("id", "question"):
            if not card.get(key):
                raise VoiceError("voice_payload", f"в карточке билета нет {key}")
        dialog["question_bank"] = [
            {"id": card["id"], "text": card["question"]}
        ]
        dialog["probing_instructions"] = probing_instructions(section, card)
        verifier["criteria"] = _ticket_verifier_criteria(section, card)
        return dialog, verifier

    verifier["criteria"] = _case_verifier_criteria(section)
    return dialog, verifier


STUDENT_TEXT_KEYS: tuple[str, ...] = (
    "intro_eyebrow",
    "intro_title",
    "intro_greeting",
    "intro_description",
    "intro_steps",
    "step1_label",
    "step2_label",
    "step3_label",
    "materials_title",
    "materials_description",
    "materials_upload_title",
    "materials_upload_text",
    "voice_eyebrow",
    "voice_ready_title",
    "voice_ready_text",
    "voice_title",
    "voice_mic_hint",
    "voice_paused_hint",
    "consent_heading",
    "consent_label",
    "consent_button",
    "completion_eyebrow",
    "completion_title",
    "completion_text",
    "completion_note",
)

_PROCESSING_SECTIONS: dict[str, dict[str, str | None]] = {
    "Знакомство": {
        "Надзаголовок": "intro_eyebrow",
        "Заголовок": "intro_title",
        "Приветствие": "intro_greeting",
        "Описание": None,  # V0: intro_description берётся из assignment_text
    },
    "Материалы": {
        "Заголовок": "materials_title",
        "Описание": "materials_description",
        "Заголовок загрузки": "materials_upload_title",
        "Подпись загрузки": "materials_upload_text",
    },
    "Голосовая защита": {
        "Надзаголовок": "voice_eyebrow",
        "Заголовок экрана старта": "voice_ready_title",
        "Текст экрана старта": "voice_ready_text",
        "Заголовок в диалоге": "voice_title",
        "Подсказка в диалоге": "voice_mic_hint",
        "Подсказка на паузе": "voice_paused_hint",
    },
    "Завершение": {
        "Надзаголовок": "completion_eyebrow",
        "Заголовок": "completion_title",
        "Текст": "completion_text",
        "Примечание": "completion_note",
    },
}
_CONSENT_SECTIONS: dict[str, str] = {
    "Заголовок": "consent_heading",
    "Текст чекбокса": "consent_label",
    "Кнопка": "consent_button",
}
_CONSENT_BODY_SECTION = "Текст согласия"


def parse_md_spec(text: str) -> dict[str, dict[str, Any]]:
    """Разобрать markdown-документ V0 (``processing_text``/``consent_text``).

    Первая строка ``# …`` (заголовок документа) и строка штампа
    ``**Пайплайн:** …`` — метаданные и в результат не попадают.
    ``## Раздел`` → раздел; ``- **Метка:** значение`` → метка/значение;
    ``### Карточки этапов`` (внутри «Знакомство») → ``steps``:
    ``[{"title": …, "text": …}]``. Секции-абзацы без меток (документ
    согласия) дают ``{"text": "<абзац>"}``. Значения не переформулируются.
    """
    if not isinstance(text, str):
        raise VoiceError("voice_pipeline", "ожидался markdown-документ строкой")
    sections: dict[str, dict[str, Any]] = {}
    current: str | None = None
    in_steps = False
    steps: list[dict[str, str]] = []
    step_numbers: list[int] = []
    seen_content = False
    steps_owner: str | None = None

    for line in text.splitlines():
        if not line.strip():
            continue
        if not seen_content and line.startswith("# "):
            seen_content = True
            continue
        seen_content = True
        if line.startswith("**Пайплайн:**"):
            continue
        if line.startswith("### "):
            title = line[4:].strip()
            if title != "Карточки этапов" or current is None:
                raise VoiceError(
                    "voice_pipeline",
                    f"в pipeline.json неизвестный подраздел md: {line!r}",
                )
            if "steps" in sections[current]:
                raise VoiceError(
                    "voice_pipeline",
                    f"в pipeline.json повторный подраздел «{title}»",
                )
            steps = []
            sections[current]["steps"] = steps
            steps_owner = current
            in_steps = True
            step_numbers.clear()
            continue
        if line.startswith("## "):
            current = line[3:].strip()
            if not current:
                raise VoiceError("voice_pipeline", "в pipeline.json пустое имя раздела md")
            if current in sections:
                raise VoiceError(
                    "voice_pipeline",
                    f"в pipeline.json повторный раздел «{current}»",
                )
            sections[current] = {}
            in_steps = False
            continue
        if in_steps:
            match = re.match(r"^(\d+)\. \*\*(.+?)\*\* — (.+)$", line)
            if not match or current != steps_owner:
                raise VoiceError(
                    "voice_pipeline",
                    f"в pipeline.json не удалось разобрать шаг md: {line!r}",
                )
            step_numbers.append(int(match.group(1)))
            steps.append({"title": match.group(2), "text": match.group(3)})
            continue
        if line.startswith("- **"):
            match = re.match(r"^- \*\*(.+?):\*\*[ \t]?(.*)$", line)
            if not match or current is None:
                raise VoiceError(
                    "voice_pipeline",
                    f"в pipeline.json не удалось разобрать метку md: {line!r}",
                )
            label, value = match.group(1), match.group(2)
            if label in sections[current]:
                raise VoiceError(
                    "voice_pipeline",
                    f"в pipeline.json повторная метка «{label}»",
                )
            sections[current][label] = value
            continue
        if current is None:
            raise VoiceError(
                "voice_pipeline",
                f"в pipeline.json текст вне раздела md: {line!r}",
            )
        previous = sections[current].get("text")
        sections[current]["text"] = (
            previous + "\n" + line if isinstance(previous, str) else line
        )

    if step_numbers and step_numbers != list(range(1, len(step_numbers) + 1)):
        raise VoiceError(
            "voice_pipeline", "в pipeline.json нарушена нумерация шагов md"
        )
    return sections


def strip_document_meta(text: str) -> str:
    """Текст документа без H1-заголовка и строки штампа ``**Пайплайн:**``."""
    if not isinstance(text, str):
        raise VoiceError("voice_pipeline", "ожидался markdown-документ строкой")
    kept: list[str] = []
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


def _spec_fail(message: str) -> None:
    raise VoiceError("voice_pipeline", "в pipeline.json " + message)


def _check_sections(
    parsed: Mapping[str, Any],
    expected: Sequence[str],
    where: str,
    *,
    labels: Mapping[str, Sequence[str]] | None = None,
) -> None:
    for name in expected:
        if name not in parsed:
            _spec_fail(f"({where}) нет раздела «{name}»")
    for name in parsed:
        if name not in expected:
            _spec_fail(f"({where}) лишний раздел «{name}»")
    if labels is not None:
        for name, expected_labels in labels.items():
            data = parsed.get(name)
            if not isinstance(data, Mapping):
                _spec_fail(f"({where}) раздел «{name}» не таблица меток")
            for label in expected_labels:
                if label not in data:
                    _spec_fail(f"({where}) в разделе «{name}» нет метки «{label}»")
            for label in data:
                if label not in expected_labels:
                    _spec_fail(f"({where}) в разделе «{name}» лишняя метка «{label}»")


def build_pipeline_texts(section: Mapping[str, Any]) -> tuple[str, dict[str, Any]]:
    """``(consent_text, student_texts)`` V0 из markdown-документов секции.

    ``consent_text`` — только раздел «## Текст согласия» (без H1/штампа);
    ``student_texts`` — все 25 ключей V0: 21 из ``processing_text`` (включая
    ``intro_steps`` и ``step1_label..step3_label``), 3 из ``consent_text``,
    ``intro_description`` — ``assignment_text`` без H1/штампа. Любое
    отсутствие/лишность раздела или метки → ``VoiceError("voice_pipeline")``.
    """
    pipeline = section.get("pipeline")
    if not isinstance(pipeline, Mapping):
        _spec_fail("нет секции pipeline")
    processing = pipeline.get("processing_text")
    consent = pipeline.get("consent_text")
    assignment = pipeline.get("assignment_text")
    for name, value in (
        ("processing_text", processing),
        ("consent_text", consent),
        ("assignment_text", assignment),
    ):
        if not isinstance(value, str) or not value.strip():
            _spec_fail(f"нет текста {name}")

    parsed_processing = parse_md_spec(processing)
    expected_processing = list(_PROCESSING_SECTIONS)
    labels: dict[str, list[str]] = {}
    for name, mapping in _PROCESSING_SECTIONS.items():
        items = list(mapping)
        if name == "Знакомство":
            items.append("steps")
        labels[name] = items
    _check_sections(
        parsed_processing, expected_processing, "processing_text", labels=labels
    )
    student_texts: dict[str, Any] = {}
    for name, mapping in _PROCESSING_SECTIONS.items():
        data = parsed_processing[name]
        for label, target in mapping.items():
            if target is None:
                continue
            value = data[label]
            if not isinstance(value, str):
                _spec_fail(f"(processing_text) метка «{label}» не строка")
            student_texts[target] = value
    steps = parsed_processing["Знакомство"].get("steps")
    if not isinstance(steps, list) or len(steps) != 3:
        _spec_fail("(processing_text) «Карточки этапов»: нужно ровно 3 шага")
    for index, step in enumerate(steps, start=1):
        if (
            not isinstance(step, Mapping)
            or not isinstance(step.get("title"), str)
            or not isinstance(step.get("text"), str)
        ):
            _spec_fail("(processing_text) шаг «Карточки этапов» без title/text")
        student_texts[f"step{index}_label"] = step["title"]
    student_texts["intro_steps"] = [
        {"title": step["title"], "text": step["text"]} for step in steps
    ]

    parsed_consent = parse_md_spec(consent)
    expected_consent = [*_CONSENT_SECTIONS, _CONSENT_BODY_SECTION]
    consent_labels = {
        name: ["text"] for name in [*_CONSENT_SECTIONS, _CONSENT_BODY_SECTION]
    }
    _check_sections(
        parsed_consent, expected_consent, "consent_text", labels=consent_labels
    )
    for name, target in _CONSENT_SECTIONS.items():
        value = parsed_consent[name].get("text")
        if not isinstance(value, str):
            _spec_fail(f"(consent_text) раздел «{name}» без текста")
        student_texts[target] = value
    consent_body = parsed_consent[_CONSENT_BODY_SECTION].get("text")
    if not isinstance(consent_body, str):
        _spec_fail("(consent_text) «Текст согласия» без текста")

    intro_description = strip_document_meta(assignment)
    if not intro_description.strip():
        _spec_fail("assignment_text пуст после удаления заголовка/штампа")
    student_texts["intro_description"] = intro_description

    missing_keys = [key for key in STUDENT_TEXT_KEYS if key not in student_texts]
    extra_keys = [key for key in student_texts if key not in STUDENT_TEXT_KEYS]
    if missing_keys or extra_keys:
        _spec_fail(
            "student_texts: состав ключей V0 не совпал"
            + (f"; нет: {', '.join(missing_keys)}" if missing_keys else "")
            + (f"; лишние: {', '.join(extra_keys)}" if extra_keys else "")
        )
    return consent_body, {key: student_texts[key] for key in STUDENT_TEXT_KEYS}


def build_pipeline_payload(
    name: str,
    section: Mapping[str, Any],
    dialog_model_id: str,
    verifier_model_id: str,
) -> dict:
    """POST-payload пайплайна V0: только поля ``PipelineIn`` (F5A-I12).

    ``consent_text`` — раздел «## Текст согласия»; ``student_texts`` — 25
    ключей V0 из ``processing_text``/``consent_text``/``assignment_text``
    (R5A, F5A-I8). ``status="active"`` — иначе links дадут 409.
    """
    pipeline = section.get("pipeline")
    if not isinstance(pipeline, Mapping):
        raise VoiceError("voice_pipeline", "в секции нет pipeline")
    consent_text, student_texts = build_pipeline_texts(section)
    return {
        "name": name,
        "dialog_model_id": dialog_model_id,
        "verifier_model_id": verifier_model_id,
        "allowed_file_types": list(pipeline.get("allowed_file_types") or []),
        "consent_text": consent_text,
        "student_texts": student_texts,
        "status": "active",
    }


# ---------------------------------------------------------------------------
# T5A.2: ensure_pipelines
# ---------------------------------------------------------------------------


def ensure_pipelines(
    client,
    *,
    course: str,
    spec: Mapping[str, Any],
    cards: Sequence[Mapping[str, Any]] | None = None,
    kinds: Iterable[str] = ("ticket", "case"),
    cache_path: str | Path | None = None,
) -> Pipelines:
    """Завести/сопоставить пайплайны по именам (идемпотентно, D5A-9).

    Каждый вызов листает ``list_models("dialog"|"verifier")`` и
    ``list_pipelines`` (пагинация — внутри клиента), недостающее создаёт
    в порядке диалог → верификатор → пайплайн. Никогда не PUT/DELETE.
    ``kinds`` — какие пайплайны нужны (``ticket``/``case``).
    """
    if isinstance(kinds, str):
        kinds = (kinds,)
    wanted = [kind for kind in ("ticket", "case") if kind in set(kinds)]
    if not wanted:
        raise VoiceError("voice_usage", "ensure_pipelines: не указан ни ticket, ни case")
    skeleton_id = spec.get("practice")
    if not isinstance(skeleton_id, str) or not skeleton_id:
        raise VoiceError("voice_pipeline", "в pipeline.json нет строкового practice")
    slug = practice_slug(skeleton_id)

    dialog_models = {
        item["name"]: item["id"] for item in client.list_models("dialog")
    }
    verifier_models = {
        item["name"]: item["id"] for item in client.list_models("verifier")
    }
    pipelines_existing = {
        item["name"]: item["id"] for item in client.list_pipelines()
    }

    def ensure_dialog(name: str, payload: Mapping[str, Any]) -> str:
        if name in dialog_models:
            return dialog_models[name]
        body = dict(payload)
        body["name"] = name
        created = client.create_model("dialog", body)
        dialog_models[name] = created["id"]
        return dialog_models[name]

    def ensure_verifier(name: str, payload: Mapping[str, Any]) -> str:
        if name in verifier_models:
            return verifier_models[name]
        body = dict(payload)
        body["name"] = name
        created = client.create_model("verifier", body)
        verifier_models[name] = created["id"]
        return verifier_models[name]

    def ensure_pipeline(name: str, payload: Mapping[str, Any]) -> str:
        if name in pipelines_existing:
            return pipelines_existing[name]
        created = client.create_pipeline(dict(payload))
        pipelines_existing[name] = created["id"]
        return pipelines_existing[name]

    ticket_ids: dict[str, str] = {}
    case_id: str | None = None
    names: dict[str, str] = {}

    for kind in wanted:
        section = spec.get(kind)
        if not isinstance(section, Mapping):
            raise VoiceError("voice_pipeline", f"в pipeline.json нет секции {kind}")
        if kind == "ticket":
            if not cards:
                raise VoiceError(
                    "voice_payload", "для билетных пайплайнов не переданы карточки"
                )
            for card in cards:
                if not isinstance(card, Mapping) or not card.get("id"):
                    raise VoiceError("voice_payload", "карточка билета без id")
                digest = hash8(ticket_hash_input(section, card))
                name = pipeline_name(course, slug, "ticket", str(card["id"]), digest)
                dialog_payload, verifier_payload = build_model_payloads(
                    "ticket", section, card
                )
                dialog_id = ensure_dialog(name + "-dialog", dialog_payload)
                verifier_id = ensure_verifier(name + "-verifier", verifier_payload)
                pipeline_id = ensure_pipeline(
                    name,
                    build_pipeline_payload(name, section, dialog_id, verifier_id),
                )
                ticket_ids[str(card["id"])] = pipeline_id
                names[name] = pipeline_id
        else:
            digest = hash8(section)
            name = pipeline_name(course, slug, "case", None, digest)
            dialog_payload, verifier_payload = build_model_payloads("case", section)
            dialog_id = ensure_dialog(name + "-dialog", dialog_payload)
            verifier_id = ensure_verifier(name + "-verifier", verifier_payload)
            pipeline_id = ensure_pipeline(
                name,
                build_pipeline_payload(name, section, dialog_id, verifier_id),
            )
            case_id = pipeline_id
            names[name] = pipeline_id

    if cache_path is not None:
        import teacher_repo

        cache = teacher_repo.read_cache(cache_path) or {}
        previous = cache.get("voice_pipelines")
        merged: dict[str, str] = {}
        if isinstance(previous, dict):
            merged.update(
                {str(key): str(value) for key, value in previous.items() if value}
            )
        merged.update(names)
        cache["voice_pipelines"] = merged
        teacher_repo.write_cache(cache_path, cache)

    return Pipelines(
        course=course,
        slug=slug,
        ticket=ticket_ids,
        case=case_id,
        names=names,
    )


# ---------------------------------------------------------------------------
# D5A-10: осиротевшие ссылки
# ---------------------------------------------------------------------------


def find_orphans(
    client,
    pipelines: Pipelines,
    rows: Sequence[Mapping[str, Any]],
    fios: Iterable[str],
) -> list[dict]:
    """Ссылки сервиса со ``student_label`` из списка, но без id в реестре.

    Сканируются только пайплайны билетов, присутствующих в реестре, + кейс.
    Возвращает список словарей ``{kind, ticket_id, pipeline_id, id, link_id,
    student_label, status, expires_at}`` (``link_id`` — псевдоним ``id``,
    удобно для текста «осиротевшая ссылка: ФИО, link_id, статус»).
    """
    names = {str(name) for name in fios if str(name).strip()}
    ticket_known = {
        str(row.get("id_ссылки_билета") or "").strip()
        for row in rows
        if str(row.get("id_ссылки_билета") or "").strip()
    }
    case_known = {
        str(row.get("id_ссылки_защиты") or "").strip()
        for row in rows
        if str(row.get("id_ссылки_защиты") or "").strip()
    }
    orphans: list[dict] = []

    def collect(
        kind: str,
        pipeline_id: str,
        known: set[str],
        ticket_id: str | None = None,
    ) -> None:
        for link in client.list_links(pipeline_id) or []:
            if not isinstance(link, Mapping):
                continue
            link_id = str(link.get("id") or "")
            label = str(link.get("student_label") or "")
            if label not in names:
                continue
            if link_id and link_id in known:
                continue
            orphans.append(
                {
                    "kind": kind,
                    "ticket_id": ticket_id,
                    "pipeline_id": pipeline_id,
                    "id": link_id,
                    "link_id": link_id,
                    "student_label": label,
                    "status": link.get("status"),
                    "expires_at": link.get("expires_at"),
                }
            )

    seen_tickets: set[str] = set()
    for row in rows:
        ticket_id = str(row.get("билет") or "").strip()
        if not ticket_id or ticket_id in seen_tickets:
            continue
        seen_tickets.add(ticket_id)
        pipeline_id = pipelines.ticket.get(ticket_id)
        if pipeline_id:
            collect("ticket", pipeline_id, ticket_known, ticket_id)
    if pipelines.case:
        collect("case", pipelines.case, case_known, None)
    return orphans


# ---------------------------------------------------------------------------
# D5A-11: отображение статусов и оценок (чистые функции)
# ---------------------------------------------------------------------------


_KIND_COLUMNS: dict[str, dict[str, str]] = {
    "ticket": {
        "status": "статус_билета",
        "draft": "оценка_билета_черновик",
        "final": "оценка_билета",
    },
    "case": {
        "status": "статус_защиты",
        "draft": "критерии_защиты_черновик",
        "final": "критерии_защиты",
    },
}

_KIND_ALIASES = {
    "ticket": "ticket",
    "билет": "ticket",
    "case": "case",
    "кейс": "case",
    "защита": "case",
}


def _normalize_kind(kind: str) -> str:
    normalized = _KIND_ALIASES.get(str(kind).strip().lower())
    if normalized is None:
        raise VoiceError("voice_usage", f"неизвестный вид ссылки: {kind!r}")
    return normalized


def _parse_dt(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        return value
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        return datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None


def link_state(
    link: Mapping[str, Any] | None,
    sessions: Sequence[Mapping[str, Any]],
    *,
    now: datetime,
) -> tuple[str, list[str]]:
    """Статус ссылки по D5A-11: revoked → completed/assessment → expired → выдано.

    Возвращает ``(статус, warnings)``; ``статус`` — пустая строка, если
    ссылки нет. ``failed``-сессия без assessment — warning.
    """
    warnings: list[str] = []
    if not isinstance(link, Mapping):
        return "", warnings
    for session in sessions:
        if not isinstance(session, Mapping):
            continue
        if session.get("status") == "failed" and not isinstance(
            session.get("assessment"), Mapping
        ):
            warnings.append(
                "сессия "
                f"{session.get('id') or '?'}: статус failed без оценки — статус по времени"
            )

    link_status = str(link.get("status") or "")
    has_assessment = any(
        isinstance(session.get("assessment"), Mapping)
        for session in sessions
        if isinstance(session, Mapping)
    )
    if link_status == "revoked":
        return "отозвано", warnings
    if link_status == "completed" or has_assessment:
        return "завершено", warnings
    expires_at = _parse_dt(link.get("expires_at"))
    current = now if now.tzinfo is not None else now.replace(tzinfo=timezone.utc)
    if expires_at is not None:
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at < current:
            return "истекло", warnings
    return "выдано", warnings


def _ticket_level(assessment: Mapping[str, Any]) -> str | None:
    results = assessment.get("criteria_results")
    if not isinstance(results, list):
        return None
    for item in results:
        if (
            isinstance(item, Mapping)
            and item.get("id") == TICKET_ANSWER_ID
            and item.get("level") is not None
        ):
            return str(item["level"])
    return None


def _case_levels(
    assessment: Mapping[str, Any], criteria_ids: Sequence[str]
) -> str | None:
    results = assessment.get("criteria_results")
    if not isinstance(results, list):
        return None
    by_id = {
        str(item.get("id")): item.get("level")
        for item in results
        if isinstance(item, Mapping) and item.get("id") is not None
    }
    levels: list[str] = []
    for criterion_id in criteria_ids:
        level = by_id.get(criterion_id)
        if level is None:
            return None
        levels.append(str(level))
    return "/".join(levels)


def map_status(
    row: Mapping[str, str],
    kind: str,
    link: Mapping[str, Any] | None,
    sessions: Iterable[Mapping[str, Any]] = (),
    *,
    now: datetime,
    criteria_ids: Sequence[str] = CASE_CRITERIA_IDS,
) -> tuple[dict[str, str], list[str]]:
    """Обновления только колонок ``статус_*``/``оценка_*``/``критерии_*``.

    ``row`` — строка реестра (нужна, чтобы не перезаписать finalized).
    Возвращает ``(updates, warnings)``: ``updates`` — {колонка: значение},
    только непустые изменения; ``sessions`` — сессии этого пайплайна
    (чужие ``link_id`` отфильтровываются). ``finalized`` окончателен:
    заполненная финальная колонка не меняется никогда; при наличии
    finalized-оценки черновик не трогается.
    """
    normalized = _normalize_kind(kind)
    columns = _KIND_COLUMNS[normalized]
    updates: dict[str, str] = {}
    warnings: list[str] = []

    session_list = [item for item in sessions if isinstance(item, Mapping)]
    link_id = str(link.get("id") or "") if isinstance(link, Mapping) else ""
    if link_id:
        session_list = [
            item
            for item in session_list
            if not item.get("link_id") or str(item.get("link_id")) == link_id
        ]

    link_status, status_warnings = link_state(link, session_list, now=now)
    warnings.extend(status_warnings)
    if link_status:
        updates[columns["status"]] = link_status

    assessments: list[tuple[Mapping[str, Any], str]] = []
    for session in session_list:
        assessment = session.get("assessment")
        if isinstance(assessment, Mapping):
            assessments.append((assessment, str(assessment.get("status") or "")))

    final_column = columns["final"]
    draft_column = columns["draft"]
    existing_final = str(row.get(final_column) or "").strip()
    if existing_final:
        # finalized окончателен: позже не перезаписывается.
        return updates, warnings

    finalized = [item for item, state in assessments if state == "finalized"]
    drafts = [item for item, state in assessments if state == "draft"]
    if finalized:
        assessment = finalized[-1]
        value = (
            _ticket_level(assessment)
            if normalized == "ticket"
            else _case_levels(assessment, criteria_ids)
        )
        if value is not None:
            updates[final_column] = value
        return updates, warnings
    if drafts:
        assessment = drafts[-1]
        value = (
            _ticket_level(assessment)
            if normalized == "ticket"
            else _case_levels(assessment, criteria_ids)
        )
        if value is not None:
            updates[draft_column] = value
    return updates, warnings


__all__ = [
    "CASE_CRITERIA_IDS",
    "Pipelines",
    "build_model_payloads",
    "build_pipeline_payload",
    "build_pipeline_texts",
    "ensure_pipelines",
    "find_orphans",
    "find_pipeline_dir",
    "hash8",
    "link_state",
    "load_pipeline_spec",
    "load_ticket_cards",
    "map_status",
    "parse_md_spec",
    "pipeline_name",
    "practice_slug",
    "probing_instructions",
    "skeleton_id_for_case",
    "strip_meta",
    "strip_document_meta",
    "ticket_hash_input",
]
