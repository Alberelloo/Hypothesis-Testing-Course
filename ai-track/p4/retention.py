"""AI-35: план и исполнение удаления записей защиты P4 по регламенту (DL-01). Stdlib, без сети.

Запуск: python ai-track/p4/retention.py plan --registry R --local-root L --as-of YYYY-MM-DD
        python ai-track/p4/retention.py apply --registry R --local-root L --as-of YYYY-MM-DD --confirm

Сроки читаются только из ai-track/config/pre_pilot.py (PPA-05…PPA-08). Реестр и хранилище — приватные,
вне git (INV-9). `plan` ничего не удаляет; `apply` удаляет только действия в состоянии `due` и только
внутри явно переданного `--local-root`.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import importlib.util
import json
import os
import re
import secrets
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[2]
_PRE_PILOT = ROOT / "ai-track" / "config" / "pre_pilot.py"

COLUMNS = ["repo_id", "defense_date", "finalized_at", "appeal_opened_at", "appeal_closed_at", "consent_recording",
           "consent_research", "consent_form_version", "withdrawn_recording_at", "withdrawn_research_at"]
DATE_COLUMNS = ["defense_date", "finalized_at", "appeal_opened_at", "appeal_closed_at", "withdrawn_recording_at",
                "withdrawn_research_at"]
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


class RetentionError(Exception):
    """Отказ: сообщение печатается, код выхода 2."""


class Action(NamedTuple):
    repo_id: str      # для delete_research — research_id
    kind: str         # delete_audio | delete_transcript | anonymize_transcript | delete_research
    due: dt.date | None
    state: str        # due | hold | future


def load_config(path=None) -> dict:
    spec = importlib.util.spec_from_file_location("_ai_pre_pilot", _PRE_PILOT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.load(path)


def _days(cfg, key) -> dt.timedelta:
    # PPA-05 … PPA-08: предпилотное допущение — см. ai-track/config/pre_pilot.toml (значения объявляет преподаватель)
    sec = cfg[key]
    if sec.get("unit") != "days":
        raise RetentionError(f"{key}: поддержана только unit = \"days\"")
    return dt.timedelta(days=sec["value"])


def _state(due, as_of) -> str:
    return "due" if due <= as_of else "future"


def due_actions(rows, cfg, as_of) -> list[Action]:
    """Чистая функция. rows — словари со столбцами реестра, даты — date или None; as_of — date."""
    ppa05, ppa06, ppa08 = _days(cfg, "ppa_05"), _days(cfg, "ppa_06"), _days(cfg, "ppa_08")
    extend = bool(cfg["ppa_05"].get("extend_to_appeal_close"))
    out: list[Action] = []
    for r in rows:
        rid = r["repo_id"]
        if r["consent_recording"] != "yes":
            continue                                    # ручной путь без записи — удалять нечего
        opened, closed = r.get("appeal_opened_at"), r.get("appeal_closed_at")
        appeal_open = opened is not None and closed is None
        wd = r.get("withdrawn_recording_at")
        fin, defense = r.get("finalized_at"), r.get("defense_date")
        if wd is not None:                              # правило 4: отзыв, апелляция не продлевает
            out.append(Action(rid, "delete_audio", wd, _state(wd, as_of)))
            out.append(Action(rid, "delete_transcript", wd, _state(wd, as_of)))
            continue
        # правило 1: аудио
        if fin is None or (extend and appeal_open):
            out.append(Action(rid, "delete_audio", None, "hold"))
        else:
            due = max(fin + ppa05, fin + ppa08)
            if extend and closed is not None:
                due = max(due, closed)
            out.append(Action(rid, "delete_audio", due, _state(due, as_of)))
        # правила 2–3: транскрипт
        research = r["consent_research"] == "yes" and r.get("withdrawn_research_at") is None
        kind = "anonymize_transcript" if research else "delete_transcript"
        if defense is None or appeal_open:
            out.append(Action(rid, kind, None, "hold"))
        else:
            due = defense + ppa06
            out.append(Action(rid, kind, due, _state(due, as_of)))
    return out


def research_actions(metas: dict, cfg, as_of) -> list[Action]:
    """delete_research по датам защиты из research/<id>/meta.json: {research_id: date}."""
    ppa07 = _days(cfg, "ppa_07")
    return [Action(rid, "delete_research", d + ppa07, _state(d + ppa07, as_of)) for rid, d in sorted(metas.items())]


def _date(value, col, line):
    if value == "":
        return None
    try:
        return dt.date.fromisoformat(value)
    except ValueError:
        raise RetentionError(f"реестр, строка {line}: неразбираемая дата в {col}: {value!r}")


def load_registry(path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as f:
        lines = [ln for ln in f if ln.strip() and not ln.lstrip().startswith("#")]
    reader = csv.DictReader(lines)
    names = reader.fieldnames or []
    unknown = [c for c in names if c not in COLUMNS]
    missing = [c for c in COLUMNS if c not in names]
    if unknown or missing:
        raise RetentionError(f"реестр: неизвестные столбцы {unknown}, нет столбцов {missing}")
    rows = []
    for i, raw in enumerate(reader, start=2):
        row = {c: (raw[c] or "").strip() for c in COLUMNS}
        if not ID_RE.match(row["repo_id"]):
            raise RetentionError(f"реестр, строка {i}: недопустимый repo_id {row['repo_id']!r}")
        for c in ("consent_recording", "consent_research"):
            if row[c] not in ("yes", "no"):
                raise RetentionError(f"реестр, строка {i}: {c} должен быть yes или no")
        for c in DATE_COLUMNS:
            row[c] = _date(row[c], c, i)
        rows.append(row)
    return rows


def _files(d: Path) -> list[Path]:
    return sorted(p for p in d.iterdir() if p.is_file() or p.is_symlink()) if d.is_dir() else []


def _targets(action: Action, local: Path) -> list[Path]:
    if action.kind == "delete_audio":
        return _files(local / action.repo_id / "audio")
    if action.kind in ("delete_transcript", "anonymize_transcript"):
        return _files(local / action.repo_id / "transcript")
    return _files(local / "research" / action.repo_id)


def _research_metas(local: Path) -> dict:
    metas = {}
    base = local / "research"
    for d in sorted(base.iterdir()) if base.is_dir() else []:
        meta = d / "meta.json"
        if d.is_dir() and meta.is_file():
            metas[d.name] = dt.date.fromisoformat(json.loads(meta.read_text(encoding="utf-8"))["defense_date"])
    return metas


def build_plan(rows, local: Path, cfg, as_of) -> list[Action]:
    """Действия реестра и каталога research/; действия без файлов (уже исполнены) отбрасываются."""
    actions = due_actions(rows, cfg, as_of) + research_actions(_research_metas(local), cfg, as_of)
    return [a for a in actions if _targets(a, local)]


def _tracked(path: Path) -> bool:
    r = subprocess.run(["git", "-C", str(path.parent), "ls-files", "--error-unmatch", path.name],
                       capture_output=True, text=True)
    return r.returncode == 0


def _inside(path: Path, root: Path) -> bool:
    return path.parent.resolve().is_relative_to(root)


def _check_apply(local: Path, targets: list[Path], confirm: bool) -> Path:
    if not confirm:
        raise RetentionError("apply без --confirm отклонён: сначала посмотрите plan")
    root = local.resolve()
    if root.is_relative_to(ROOT):
        raise RetentionError(f"--local-root внутри репозитория курса: {root}")
    for p in targets:
        if not _inside(p, root):
            raise RetentionError(f"файл вне --local-root: {p}")
        if _tracked(p):
            raise RetentionError(f"файл отслеживается git, удаление отклонено: {p}")
    return root


def _anonymize(action: Action, row: dict, local: Path) -> tuple[str, int]:
    research_id = secrets.token_hex(8)
    out = local / "research" / research_id
    out.mkdir(parents=True)
    files = _targets(action, local)
    n = 0
    for p in files:
        if p.suffix != ".json":
            continue
        doc = json.loads(p.read_text(encoding="utf-8"))
        doc["submission_id"] = research_id
        doc.pop("sha", None)
        n += 1
        name = "transcript.json" if n == 1 else f"transcript-{n}.json"
        (out / name).write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "meta.json").write_text(json.dumps({"defense_date": row["defense_date"].isoformat()}), encoding="utf-8")
    for p in files:
        _remove(p)
    return research_id, len(files)


def _remove(p: Path) -> None:
    p.unlink()


def _journal(path: Path, line: tuple) -> None:
    """Дописывает строку журнала и сбрасывает на диск (write-ahead: запись до действия)."""
    new = not path.exists()
    with open(path, "a", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["date", "id", "kind", "n_files", "status"])
        w.writerow(line)
        f.flush()
        os.fsync(f.fileno())


def apply_plan(rows, local: Path, cfg, as_of, confirm: bool) -> list[tuple]:
    """Журнал write-ahead: строка `started` до действия, `done` после; сбой оставляет `started` без `done`."""
    plan = [a for a in build_plan(rows, local, cfg, as_of) if a.state == "due"]
    _check_apply(local, [p for a in plan for p in _targets(a, local)], confirm)
    by_id = {r["repo_id"]: r for r in rows}
    jpath = local / "deletion-log.csv"
    log = []
    for a in plan:
        files = _targets(a, local)
        _journal(jpath, (as_of.isoformat(), a.repo_id, a.kind, len(files), "started"))
        if a.kind == "anonymize_transcript":
            _, n = _anonymize(a, by_id[a.repo_id], local)
        else:
            for p in files:
                _remove(p)
            n = len(files)
            for d in {p.parent for p in files}:
                if not any(d.iterdir()):
                    d.rmdir()
        _journal(jpath, (as_of.isoformat(), a.repo_id, a.kind, n, "done"))
        log.append((as_of.isoformat(), a.repo_id, a.kind, n))
    return log


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("command", choices=["plan", "apply"])
    ap.add_argument("--registry", required=True)
    ap.add_argument("--local-root", required=True)
    ap.add_argument("--as-of", required=True)
    ap.add_argument("--config", default=None, help="копия pre_pilot.toml (по умолчанию — штатный)")
    ap.add_argument("--confirm", action="store_true")
    a = ap.parse_args(argv)
    try:
        try:
            as_of = dt.date.fromisoformat(a.as_of)
        except ValueError:
            raise RetentionError(f"--as-of: неразбираемая дата {a.as_of!r}")
        cfg = load_config(a.config)
        rows = load_registry(a.registry)
        local = Path(a.local_root)
        if a.command == "plan":
            print("id\tkind\tdue\tstate")
            for x in build_plan(rows, local, cfg, as_of):
                print(f"{x.repo_id}\t{x.kind}\t{x.due or '-'}\t{x.state}")
        else:
            for line in apply_plan(rows, local, cfg, as_of, a.confirm):
                print("\t".join(map(str, line)))
    except RetentionError as e:
        print(f"ОТКАЗ: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
