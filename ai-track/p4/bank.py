"""AI-17: банк вопросов защиты P4 — загрузка и проверка «вопрос ↔ критерий» (ADR 0033 D5.1, DL-27).

`bank_errors(path, rubric_path)` — единая проверка для публичного банка и приватных дополнений преподавателя
(тот же формат, тот же загрузчик). Пустой список = норма.
"""
from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

PROCESS = "process"
MIN_PER_CRITERION = 2
MIN_KEY = 3
MIN_PROCESS = 3
ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*-q-[0-9]{2}$")
PLACEHOLDER_RE = re.compile(r"\{claimed:([a-z][a-z0-9_]*)\}")


def load_bank(path) -> dict:
    return tomllib.loads(Path(path).read_text(encoding="utf-8"))


def load_rubric(path) -> dict:
    return tomllib.loads(Path(path).read_text(encoding="utf-8"))


def template_fields(rubric_path) -> list[str]:
    """Поля кейса — `task.template.json` рядом с рубрикой."""
    tpl = Path(rubric_path).parent / "task.template.json"
    return [f["name"] for f in json.loads(tpl.read_text(encoding="utf-8"))["fields"]]


def bank_errors(path, rubric_path) -> list[str]:
    errors: list[str] = []
    try:
        bank = load_bank(path)
        rubric = load_rubric(rubric_path)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        return [f"не читается банк или рубрика: {exc}"]
    criteria = [c["id"] for c in rubric.get("criteria", [])]
    keys = [c["id"] for c in rubric.get("criteria", []) if c.get("key")]
    try:
        fields = set(template_fields(rubric_path))
    except (OSError, ValueError, KeyError) as exc:
        fields = set()
        errors.append(f"нет полей кейса (task.template.json рядом с рубрикой): {exc}")

    if bank.get("rubric_version") != rubric.get("version"):
        errors.append(f"rubric_version банка {bank.get('rubric_version')!r} != version рубрики {rubric.get('version')!r}")
    questions = bank.get("questions", [])
    seen: set[str] = set()
    count: dict[str, int] = {}
    for i, q in enumerate(questions):
        qid = q.get("id", f"#{i}")
        if not isinstance(q.get("id"), str) or not ID_RE.match(q["id"]):
            errors.append(f"{qid}: id не вида <префикс>-q-NN")
        if qid in seen:
            errors.append(f"{qid}: id повторяется")
        seen.add(qid)
        cid = q.get("criterion_id")
        if cid != PROCESS and cid not in criteria:
            errors.append(f"{qid}: criterion_id {cid!r} нет в рубрике")
        count[cid] = count.get(cid, 0) + 1
        text = q.get("text", "")
        if not text.strip():
            errors.append(f"{qid}: пустой text")
        if re.search(r"[0-9]", text):
            errors.append(f"{qid}: в text есть цифры (числа — только плейсхолдером из отчёта грейдера)")
        if not str(q.get("listen_for", "")).strip():
            errors.append(f"{qid}: пустой listen_for")
        uses = q.get("uses_fields")
        if not isinstance(uses, list):
            errors.append(f"{qid}: uses_fields должен быть списком")
            uses = []
        for u in uses:
            if u not in fields:
                errors.append(f"{qid}: uses_fields {u!r} нет в полях кейса")
        for ph in PLACEHOLDER_RE.findall(text):
            if ph not in uses:
                errors.append(f"{qid}: плейсхолдер {{claimed:{ph}}} не объявлен в uses_fields")
        if re.search(r"[{}]", PLACEHOLDER_RE.sub("", text)):
            errors.append(f"{qid}: фигурные скобки вне плейсхолдера {{claimed:поле}}")
    for cid in criteria:
        need = MIN_KEY if cid in keys else MIN_PER_CRITERION
        if count.get(cid, 0) < need:
            errors.append(f"критерий {cid}: вопросов {count.get(cid, 0)} < {need}")
    if count.get(PROCESS, 0) < MIN_PROCESS:
        errors.append(f"process: вопросов {count.get(PROCESS, 0)} < {MIN_PROCESS}")
    return errors
