"""AI-19: сборка синтетических фикстур калибровки P4 (specs/AI-19.md, критерий приёмки 1).

СИНТЕТИКА: уровни «автора» и «модели» заданы правилом ниже, это не разметка и не вывод модели.
Перегенерация: `python ai-track/fixtures/p4-calibration/build.py`.

Уровень автора для работы w и критерия c (индексы) — (w + c) mod 3; расхождение — уровень модели (l + 1) mod 3.
- `exact4/`: 10 работ, в работе w расходится критерий с индексом w mod 5 → в каждой ровно 4 совпадения из 5.
- `all-match/`: 10 работ, все пары совпадают.
- `pass/`: 12 работ; работы 0–6 совпадают целиком, в 7–10 расходится один неключевой критерий,
  в 11 — ключевой; CI не вырожден.
"""
from __future__ import annotations

import csv
import json
import shutil
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUBRIC = tomllib.loads((HERE / "rubric.toml").read_text(encoding="utf-8"))
CRITERIA = [c["id"] for c in RUBRIC["criteria"]]
N_LEVELS = 3
MODEL_ID = "fixture-calibration-model"
PROMPT_SHA = "c" * 64


def mismatches(case: str, w: int) -> set[int]:
    if case == "exact4":
        return {w % len(CRITERIA)}
    if case == "all-match":
        return set()
    if w <= 6:
        return set()
    if w <= 10:
        return {1 + (w - 7) % (len(CRITERIA) - 1)}
    return {0}


CASES = {"exact4": 10, "all-match": 10, "pass": 12}


def summary(levels: list[int]) -> dict:
    return {"status": "draft", "model_id": MODEL_ID, "prompt_sha256": PROMPT_SHA,
            "rubric_version": RUBRIC["version"], "mode": "formative",
            "criteria": [{"criterion_id": c, "proposed_level": lv, "rationale": "синтетика AI-19",
                          "evidence": [{"kind": "defense", "ref": "fixture"}]} for c, lv in zip(CRITERIA, levels)],
            "numeric_claims": [], "inconsistencies": []}


def build() -> None:
    for case, n in CASES.items():
        d = HERE / case
        shutil.rmtree(d, ignore_errors=True)
        (d / "summaries").mkdir(parents=True)
        rows = []
        for w in range(n):
            wid = f"cal-fixture-{w:02d}"
            author = [(w + c) % N_LEVELS for c in range(len(CRITERIA))]
            bad = mismatches(case, w)
            model = [(lv + 1) % N_LEVELS if c in bad else lv for c, lv in enumerate(author)]
            rows += [(wid, cid, lv) for cid, lv in zip(CRITERIA, author)]
            (d / "summaries" / f"{wid}.summary.draft.json").write_text(
                json.dumps(summary(model), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        with (d / "labels.csv").open("w", encoding="utf-8", newline="") as f:
            wr = csv.writer(f, lineterminator="\n")
            wr.writerow(["work_id", "criterion_id", "level"])
            wr.writerows(rows)


if __name__ == "__main__":
    build()
