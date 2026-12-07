"""AI-17: абстракции провайдеров P4 — диалог и транскрипция (DL-28, ADR 0033 D5.1).

Интерфейс заморожен на INTERFACE_VERSION = 1. AI-18 (модельный диалог) и AI-38 (офлайн-транскрипция) добавляют
реализации, не меняя его. Расширение — только новой записью DL и INTERFACE_VERSION + 1.
Здесь нет сети: облачные имена честно падают с инструкцией (ExternalDependencyError).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Protocol, runtime_checkable

import jsonschema

from .bank import PLACEHOLDER_RE, PROCESS

INTERFACE_VERSION = 1
SCHEMA_PATH = Path(__file__).resolve().parent / "schemas" / "defense-transcript.schema.json"
CLOUD_MESSAGE = ("внешняя зависимость: чек-лист заказчику в пакете апробации (AI-36); ручной путь — `manual`")


class ExternalDependencyError(RuntimeError):
    """Запрошен провайдер, требующий внешнего сервиса (облако)."""


@runtime_checkable
class DialogProvider(Protocol):
    def next_question(self, state: dict) -> dict | None: ...


@runtime_checkable
class TranscriptSource(Protocol):
    def transcript(self, submission_id: str, sha: str) -> dict: ...


def transcript_errors(obj) -> list[str]:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema)
    return sorted(f"{'/'.join(map(str, e.path)) or '<корень>'}: {e.message}" for e in validator.iter_errors(obj))


def protocol_order(bank: dict, rubric: dict) -> list[str]:
    """Детерминированный порядок id вопросов (README «Протокол»): все вопросы ключевого критерия, затем первый
    вопрос каждого из остальных критериев в порядке рубрики, затем все вопросы `process`."""
    questions = bank.get("questions", [])
    order: list[str] = []
    for crit in sorted(rubric["criteria"], key=lambda c: not c.get("key")):
        ids = [q["id"] for q in questions if q["criterion_id"] == crit["id"]]
        order.extend(ids if crit.get("key") else ids[:1])
    order.extend(q["id"] for q in questions if q["criterion_id"] == PROCESS)
    return order


def fill_placeholders(text: str, report_student: dict) -> str:
    """Подставить {claimed:поле} заявленным значением из report.student.json (D0.1, INV-10)."""
    claimed = {f["field"]: f["claimed"] for f in report_student.get("fields", [])}

    def sub(m):
        name = m.group(1)
        if name not in claimed:
            raise ValueError(f"поля {name!r} нет в отчёте грейдера")
        return str(claimed[name])

    return PLACEHOLDER_RE.sub(sub, text)


class ManualDialog:
    """Вопросы преподавателя в порядке protocol_order; число берётся из отчёта грейдера."""

    def __init__(self, bank: dict, rubric: dict, report_student: dict):
        self._by_id = {q["id"]: q for q in bank["questions"]}
        self._order = protocol_order(bank, rubric)
        self._report = report_student

    def next_question(self, state: dict) -> dict | None:
        asked = set(state.get("asked", []))
        for qid in self._order:
            if qid not in asked:
                q = self._by_id[qid]
                return {"question_id": qid, "criterion_id": q["criterion_id"],
                        "text": fill_placeholders(q["text"], self._report), "listen_for": q["listen_for"]}
        return None


class ReplayDialog:
    """Реплики interviewer из записанного транскрипта-фикстуры, по порядку."""

    def __init__(self, path):
        obj = json.loads(Path(path).read_text(encoding="utf-8"))
        errs = transcript_errors(obj)
        if errs:
            raise ValueError("транскрипт не проходит схему: " + "; ".join(errs))
        self._turns = [t for t in obj["turns"] if t["speaker"] == "interviewer"]

    def next_question(self, state: dict) -> dict | None:
        i = len(state.get("asked", []))
        if i >= len(self._turns):
            return None
        t = self._turns[i]
        return {"question_id": t.get("question_id"), "t": t["t"], "text": t["text"]}


class _FileTranscript:
    _SOURCE = ""

    def __init__(self, path):
        self._path = Path(path)

    def transcript(self, submission_id: str, sha: str) -> dict:
        obj = json.loads(self._path.read_text(encoding="utf-8"))
        errs = transcript_errors(obj)
        if errs:
            raise ValueError("транскрипт не проходит схему: " + "; ".join(errs))
        if obj["source"] != self._SOURCE:
            raise ValueError(f"source {obj['source']!r} != {self._SOURCE!r}")
        if obj["submission_id"] != submission_id or obj["sha"] != sha:
            raise ValueError("транскрипт относится к другой сдаче или другому SHA")
        return obj


class ManualTranscript(_FileTranscript):
    """Заметки преподавателя в формате транскрипта (source = manual)."""
    _SOURCE = "manual"

    def __init__(self, notes_path):
        super().__init__(notes_path)


class ReplayTranscript(_FileTranscript):
    """Записанный транскрипт-фикстура (source = replay)."""
    _SOURCE = "replay"

    def __init__(self, path):
        super().__init__(path)


DIALOG_REGISTRY = {"manual": ManualDialog, "replay": ReplayDialog}
TRANSCRIPT_REGISTRY = {"manual": ManualTranscript, "replay": ReplayTranscript}


def _get(registry: dict, kind: str, name: str, kw: dict):
    if name.startswith("cloud"):
        raise ExternalDependencyError(CLOUD_MESSAGE)
    if name not in registry:
        raise ValueError(f"неизвестный провайдер {kind} {name!r}; доступны: {sorted(registry)}")
    return registry[name](**kw)


def get_dialog(name: str, **kw) -> DialogProvider:
    return _get(DIALOG_REGISTRY, "диалога", name, kw)


def get_transcript(name: str, **kw) -> TranscriptSource:
    return _get(TRANSCRIPT_REGISTRY, "транскрипции", name, kw)
