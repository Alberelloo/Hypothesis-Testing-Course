"""AI-17: CLI финализации P4 человеком (INV-7). Без сети. Запуск: python ai-track/p4/finalize.py --help

Итог пишет человек: роль и дата обязательны; всё, что отличается от предложения сводки, — запись `overrides`
с причиной. Баллов, суммы и вердикта «продолжай» в файле нет. Выход — вне репозитория (INV-9).
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import re
import sys
import tomllib
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = ROOT / "ai-track" / "contracts"


class FinalizeError(Exception):
    """Отказ: сообщение печатается, код выхода 2."""


def _schema(name: str) -> dict:
    return json.loads((CONTRACTS / f"{name}.schema.json").read_text(encoding="utf-8"))


def _sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _pairs(spec: str, what: str) -> list[tuple[str, str]]:
    out = []
    for part in spec.split(","):
        k, sep, v = part.partition("=")
        if not sep or not k.strip():
            raise FinalizeError(f"{what}: ожидалось id=значение, получено {part!r}")
        out.append((k.strip(), v.strip()))
    return out


def parse_levels(spec: str) -> dict[str, int]:
    levels: dict[str, int] = {}
    for k, v in _pairs(spec, "--levels"):
        if v not in {"0", "1", "2"}:
            raise FinalizeError(f"--levels: уровень {k} = {v!r}, допустимы 0, 1, 2")
        if k in levels:
            raise FinalizeError(f"--levels: критерий {k} повторяется")
        levels[k] = int(v)
    return levels


def build_final(rubric: dict, levels: dict, finalized_by: str, date: str, summary=None, summary_path=None,
                reasons=None, supersedes_path=None) -> dict:
    ids = [c["id"] for c in rubric["criteria"]]
    if set(levels) != set(ids):
        raise FinalizeError(f"--levels: ключи {sorted(levels)} != критерии рубрики {sorted(ids)}")
    try:
        datetime.date.fromisoformat(date)
    except ValueError as exc:
        raise FinalizeError(f"--date: ожидалось YYYY-MM-DD ({exc})") from exc
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        raise FinalizeError("--date: ожидалось YYYY-MM-DD")
    reasons = reasons or {}
    proposed: dict[str, int] = {}
    if summary is not None:
        errs = sorted(e.message for e in jsonschema.Draft202012Validator(_schema("p4-summary")).iter_errors(summary))
        if errs:
            raise FinalizeError("сводка не проходит p4-summary (нужен status = draft, без итоговой оценки): "
                                + "; ".join(errs))
        if summary["rubric_version"] != rubric.get("version"):
            raise FinalizeError("rubric_version сводки != version рубрики")
        proposed = {c["criterion_id"]: c["proposed_level"] for c in summary["criteria"]}
        if set(proposed) != set(ids):
            raise FinalizeError("критерии сводки не совпадают с критериями рубрики")
    overrides = []
    for cid in ids:
        if cid in proposed and proposed[cid] != levels[cid]:
            if not reasons.get(cid, "").strip():
                raise FinalizeError(f"переопределение {cid}: {proposed[cid]} -> {levels[cid]} без причины (--reason {cid}=текст)")
            overrides.append({"criterion_id": cid, "from": proposed[cid], "to": levels[cid], "reason": reasons[cid]})
    extra = set(reasons) - {o["criterion_id"] for o in overrides}
    if extra:
        raise FinalizeError(f"--reason для критериев без переопределения: {sorted(extra)}")
    return {
        "summary_ref": _sha256(summary_path) if summary is not None else None,
        "path": "ai_assisted" if summary is not None else "manual",
        "levels": {cid: levels[cid] for cid in ids},
        "overrides": overrides,
        "finalized_by": finalized_by,
        "finalized_at": date,
        "supersedes": _sha256(supersedes_path) if supersedes_path else None,
    }


def _inside_repo(path: Path) -> bool:
    return path.resolve().is_relative_to(ROOT)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Финализация P4 человеком: итог по рубрике без баллов и вердикта.")
    ap.add_argument("--rubric", required=True, help="rubric.toml кейса")
    ap.add_argument("--levels", required=True, help="id=N,id=N,... (N = 0, 1, 2) по всем критериям")
    ap.add_argument("--finalized-by", required=True, choices=["teacher", "assistant"])
    ap.add_argument("--date", required=True, help="YYYY-MM-DD")
    ap.add_argument("--out", required=True, help="выходной файл вне репозитория (INV-9)")
    ap.add_argument("--summary", help="черновая сводка модели (status = draft); без неё — ручной путь")
    ap.add_argument("--reason", action="append", default=[], metavar="id=текст", help="причина переопределения")
    ap.add_argument("--supersedes", help="предыдущий итог (ссылка по sha256)")
    args = ap.parse_args(argv)
    try:
        out = Path(args.out)
        if _inside_repo(out):
            raise FinalizeError("--out внутри репозитория: итоги и записи хранятся только в local/ преподавателя (INV-9)")
        rubric = tomllib.loads(Path(args.rubric).read_text(encoding="utf-8"))
        levels = parse_levels(args.levels)
        reasons = {}
        for r in args.reason:
            k, sep, v = r.partition("=")
            if not sep or not k.strip():
                raise FinalizeError(f"--reason: ожидалось id=текст, получено {r!r}")
            reasons[k.strip()] = v.strip()
        summary = json.loads(Path(args.summary).read_text(encoding="utf-8")) if args.summary else None
        final = build_final(rubric, levels, args.finalized_by, args.date, summary, args.summary, reasons,
                            args.supersedes)
        errs = sorted(e.message for e in jsonschema.Draft202012Validator(_schema("p4-final")).iter_errors(final))
        if errs:
            raise FinalizeError("итог не проходит p4-final: " + "; ".join(errs))
    except (FinalizeError, OSError, ValueError) as exc:
        print(f"отказ: {exc}", file=sys.stderr)
        return 2
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(final, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"итог записан: {out} ({final['path']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
