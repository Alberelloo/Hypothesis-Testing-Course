"""AI-18: модель-аналитик P4 за протоколом AnalystProvider (DL-28, DL-30, DL-32; ADR 0033 D5, INV-10, INV-11).

Здесь нет сети и нет вызовов моделей: `manual` (обмен файлами) и `replay` (записанный ответ-фикстура); облако —
заглушка. Базовый реестр interfaces.py не меняется (DL-30): аналитик выбирается в `get_analyst`.
Сводка модели — наблюдение с ошибкой, не оценка (D5.5); детерминизм replay — свойство фикстуры, не модели.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Protocol, runtime_checkable

from . import interfaces  # атрибуты берутся при вызове: test_AI_17 делает importlib.reload(interfaces)

ANALYST_INTERFACE_VERSION = 1
PLACEHOLDERS = ("rubric", "question_bank", "grader_report", "code", "decisions", "agent_transcript",
                "defense_transcript", "output_schema")
REQUIRED = ("rubric", "grader_report", "output_schema")
STUB_LINE = "ЗАГЛУШКА: рабочий промпт — в приватном репозитории преподавателя (ADR 0033 §4.1)."
MODEL_KEYS = ("criteria", "numeric_claims", "inconsistencies")
_PH_RE = re.compile(r"\{\{([a-z_]+)\}\}")
_FENCE_RE = re.compile(r"\A```(?:json)?\s*\n(.*?)\n?```\s*\Z", re.DOTALL)


class PromptError(ValueError):
    """Шаблон промпта не содержит обязательного плейсхолдера или содержит неизвестный."""


class ReplayStale(RuntimeError):
    """Фикстура replay устарела: промпт, рубрика или отчёт изменились."""


class AwaitingManualResponse(RuntimeError):
    """Ручной путь: запрос записан, ответа преподавателя ещё нет."""


class InvalidOutput(ValueError):
    """Ответ модели не разобран или нарушает проверки сводки; повторного вызова нет."""


@runtime_checkable
class AnalystProvider(Protocol):
    model_id: str

    def count_tokens(self, request: dict) -> int: ...

    def complete(self, request: dict) -> dict: ...


def canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def prompt_sha256(template_path) -> str:
    """sha256 байтов файла шаблона: один для всех работ (нужен AI-19 для сопоставления с калибровкой)."""
    return hashlib.sha256(Path(template_path).read_bytes()).hexdigest()


def request_sha256(request: dict) -> str:
    return sha256_text(canonical(request))


def render_prompt(template: str, values: dict) -> str:
    """Подставить {{имя}} за один проход (значения не пере-подставляются). Нет обязательного → PromptError."""
    found = set(_PH_RE.findall(template))
    missing = [n for n in REQUIRED if n not in found]
    if missing:
        raise PromptError(f"в шаблоне нет обязательных плейсхолдеров: {missing} (INV-10)")
    unknown = sorted(found - set(PLACEHOLDERS))
    if unknown:
        raise PromptError(f"в шаблоне неизвестные плейсхолдеры: {unknown}")
    absent = sorted(n for n in found if n not in values)
    if absent:
        raise PromptError(f"нет значений для плейсхолдеров: {absent}")
    return _PH_RE.sub(lambda m: str(values[m.group(1)]), template)


def build_request(*, submission_id: str, prompt: str, template_sha: str, max_output_tokens: int) -> dict:
    return {"submission_id": submission_id, "prompt": prompt, "prompt_sha256": template_sha,
            "max_output_tokens": max_output_tokens}


def _read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


class ReplayAnalyst:
    """Записанный ответ `<dir>/<submission_id>.json`; устаревшая фикстура — ReplayStale."""

    model_id = "replay"

    def __init__(self, dir):
        self._dir = Path(dir)

    def _load(self, request: dict) -> dict:
        path = self._dir / f"{request['submission_id']}.json"
        if not path.exists():
            raise ReplayStale(f"нет фикстуры {path.name}")
        obj = _read_json(path)
        if obj.get("request_sha256") != request_sha256(request):
            raise ReplayStale("фикстура устарела: промпт/рубрика/отчёт изменились")
        return obj

    def count_tokens(self, request: dict) -> int:
        return int(self._load(request)["input_tokens"])

    def complete(self, request: dict) -> dict:
        obj = self._load(request)
        return {k: obj[k] for k in ("model_id", "text", "input_tokens", "output_tokens")}


class ManualAnalyst:
    """Преподаватель сам отправляет запрос в свою модель; стоимость вне учёта (README)."""

    model_id = "manual"
    billable = False

    def __init__(self, exchange_dir):
        self._dir = Path(exchange_dir)

    def count_tokens(self, request: dict) -> int:
        return 0

    def complete(self, request: dict) -> dict:
        sid = request["submission_id"]
        self._dir.mkdir(parents=True, exist_ok=True)
        (self._dir / f"{sid}.request.json").write_text(
            json.dumps(request, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        resp = self._dir / f"{sid}.response.json"
        if not resp.exists():
            raise AwaitingManualResponse(f"запрос записан в {sid}.request.json; ответ — {sid}.response.json")
        obj = _read_json(resp)
        return {"model_id": obj["model_id"], "text": obj["text"], "input_tokens": 0, "output_tokens": 0}


ANALYST_REGISTRY = {"manual": ManualAnalyst, "replay": ReplayAnalyst}


def get_analyst(name: str, **kw) -> AnalystProvider:
    if name.startswith("cloud"):
        raise interfaces.ExternalDependencyError(interfaces.CLOUD_MESSAGE)
    if name not in ANALYST_REGISTRY:
        raise ValueError(f"неизвестный провайдер аналитика {name!r}; доступны: {sorted(ANALYST_REGISTRY)}")
    return ANALYST_REGISTRY[name](**kw)


def parse_model_text(text: str) -> dict:
    """JSON-объект с ровно тремя ключами MODEL_KEYS; допускается одна обёртка ```json … ```."""
    body = text.strip()
    m = _FENCE_RE.match(body)
    if m:
        body = m.group(1)
    try:
        obj = json.loads(body)
    except ValueError as exc:
        raise InvalidOutput(f"ответ не JSON: {exc}") from exc
    if not isinstance(obj, dict) or set(obj) != set(MODEL_KEYS):
        raise InvalidOutput(f"ответ должен быть объектом с ключами {sorted(MODEL_KEYS)} (служебные поля пишет батч)")
    return obj


def resolve_ref(ref: str, report_student: dict) -> bool:
    """`fields[i].key` разрешается в report.student.json: индекс существует и ключ есть."""
    m = re.fullmatch(r"fields\[(\d+)\]\.([a-z_]+)", ref)
    if not m:
        return False
    fields = report_student.get("fields", [])
    i = int(m.group(1))
    return i < len(fields) and m.group(2) in fields[i]


def content_errors(model_obj: dict, rubric: dict, report_student: dict) -> list[str]:
    """Проверки сводки (решение 4): критерии рубрики ровно по разу, grader_ref разрешается, цифр в тексте нет."""
    errs: list[str] = []
    ids = [c.get("criterion_id") for c in model_obj["criteria"]] if isinstance(model_obj["criteria"], list) else []
    want = [c["id"] for c in rubric["criteria"]]
    if sorted(map(str, ids)) != sorted(want):
        errs.append(f"критерии {sorted(map(str, ids))} != критерии рубрики {sorted(want)} (каждый ровно один раз)")
    for c in model_obj["criteria"] if isinstance(model_obj["criteria"], list) else []:
        if isinstance(c, dict) and re.search(r"\d", str(c.get("rationale", ""))):
            errs.append(f"цифры в rationale критерия {c.get('criterion_id')} (числа — только в numeric_claims, INV-10)")
    for n in model_obj["numeric_claims"] if isinstance(model_obj["numeric_claims"], list) else []:
        ref = n.get("grader_ref") if isinstance(n, dict) else None
        if not isinstance(ref, str) or not resolve_ref(ref, report_student):
            errs.append(f"grader_ref {ref!r} не разрешается в report.student.json (эталонов в нём нет, DL-14)")
    for k in model_obj["inconsistencies"] if isinstance(model_obj["inconsistencies"], list) else []:
        if isinstance(k, dict) and re.search(r"\d", str(k.get("what", ""))):
            errs.append("цифры в inconsistencies[].what (INV-10)")
    return errs
