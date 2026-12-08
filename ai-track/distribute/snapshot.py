"""Снимок сдач (specs/AI-14.md, DL-29).

`python ai-track/distribute/snapshot.py --roster CSV --task-id ID --deadline YYYY-MM-DD --store DIR [--inbox DIR]
--out DIR` → `<out>/snapshots/<task_id>/<deadline>.csv` (`repo_id,sha,transport,archive_sha256,status`),
журнал `<deadline>.log` (время запуска и SHA) и архивы `<out>/archives/<task_id>/<deadline>/<repo_id>.{bundle,zip}`.

Снимок фиксирует состояние на момент запуска, а не на дедлайн: сдача — последнее состояние `main` в момент
запуска (DL-29). SHA доказывает целостность сдачи, но не время её создания.
Коды: 0 — снимок записан; 2 — ошибка входа (в т. ч. `--out` внутри репозитория курса).
"""
import argparse
import json
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from distribute import transport as tr  # noqa: E402
from distribute.distribute import read_roster  # noqa: E402

HEADER = ("repo_id", "sha", "transport", "archive_sha256", "status")
STATUSES = ("ok", "missing", "invalid")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def make_transports(store, inbox, deadline, task_id, kinds) -> dict:
    """Транспорты по словам отчёта (`git`, `manual`); параметры github — из `<store>/transport.json`."""
    out = {}
    for kind in kinds:
        if kind == "manual":
            out[kind] = tr.get_transport("manual", store=store, inbox=inbox, deadline=deadline)
        else:
            cfg_path = Path(store) / "transport.json"
            if not cfg_path.is_file():
                raise ValueError("нет <store>/transport.json — сначала раздача по github")
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))["git"]
            out[kind] = tr.get_transport("github", task_id=task_id, **cfg)
    return out


def _is_descendant(dest_bare, base_sha, sha) -> bool:
    return tr.git("merge-base", "--is-ancestor", base_sha, sha, cwd=dest_bare, check=False) == "0"


def snapshot(roster, task_id, deadline, store, out, inbox=None, transports=None) -> Path:
    """Записывает снимок; возвращает путь CSV. `transports` — подмена `{слово: Transport}` (тесты)."""
    if not DATE.match(deadline):
        raise ValueError("deadline: формат YYYY-MM-DD")
    store, out = Path(store), Path(out)
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    rows = read_roster(roster)
    base = {r["repo_id"]: r["base_sha"] for r in tr.read_csv(store / "assignments.csv")}
    unknown = [r["repo_id"] for r in rows if r["repo_id"] not in base]
    if unknown:
        raise ValueError("нет в assignments.csv (не раздавались): " + ", ".join(unknown))
    transports = transports or make_transports(store, inbox, deadline, task_id, sorted({r["transport"] for r in rows}))
    arch_dir = out / "archives" / task_id / deadline
    result, reasons = [], {}
    with tempfile.TemporaryDirectory(prefix="snapshot-") as tmp:
        for r in rows:
            rid, kind = r["repo_id"], r["transport"]
            line = {"repo_id": rid, "sha": "", "transport": kind, "archive_sha256": "", "status": "ok"}
            dest = Path(tmp) / f"{rid}.git"
            try:
                sha = transports[kind].fetch(rid, dest)
                if not _is_descendant(dest, base[rid], sha):
                    raise tr.SubmissionInvalid("сдача не потомок коммита раздачи")
                archive = transports[kind].archive(rid, sha, dest, arch_dir)
                line.update(sha=sha, archive_sha256=tr.sha256_file(archive))
            except tr.SubmissionMissing:
                line["status"] = "missing"
            except tr.ZipLimitError:
                line["status"], reasons[rid] = "invalid", "zip_limit"
            except tr.SubmissionInvalid:
                line["status"] = "invalid"
            result.append(line)
    csv_path = out / "snapshots" / task_id / f"{deadline}.csv"
    tr.write_csv(csv_path, HEADER, result)
    log = [f"snapshot started {started} task_id={task_id} deadline={deadline}",
           "дедлайн = момент запуска снимка; дата коммита во внимание не принимается (DL-29)"]
    log += [f"{x['repo_id']} {x['status']} sha={x['sha'] or '-'}"
             + (f" reason={reasons[x['repo_id']]}" if x["repo_id"] in reasons else "") for x in result]
    csv_path.with_suffix(".log").write_text("\n".join(log) + "\n", encoding="utf-8")
    return csv_path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Снимок сдач на момент запуска (AI-14, DL-29)")
    ap.add_argument("--roster", required=True, metavar="CSV")
    ap.add_argument("--task-id", required=True)
    ap.add_argument("--deadline", required=True, metavar="YYYY-MM-DD")
    ap.add_argument("--store", required=True, metavar="DIR")
    ap.add_argument("--inbox", metavar="DIR", default=None, help="каталог с <repo_id>.bundle|.zip (manual)")
    ap.add_argument("--out", required=True, metavar="DIR")
    args = ap.parse_args(argv)
    try:
        tr.check_outside(args.out, args.store)
        path = snapshot(args.roster, args.task_id, args.deadline, args.store, args.out, args.inbox)
    except (tr.InsideRepoError, tr.GitError, ValueError, OSError, KeyError) as exc:
        print(f"ошибка: {exc}", file=sys.stderr)
        return 2
    print(f"snapshot: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
