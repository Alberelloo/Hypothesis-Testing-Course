"""Батч грейдера по снимку (specs/AI-14.md).

`python ai-track/distribute/batch_grade.py --snapshot CSV --store DIR --archives DIR --keys DIR --out DIR`

Для строк снимка со статусом `ok`: сверка sha256 архива → восстановление дерева SHA (`git archive`) во временный
каталог → `python -m grader` (cwd `ai-track`) → отчёты в `<out>/<repo_id>/`. Ключи — `<keys>/<variant_id>.json`.
stdout — по строке `<repo_id>: <summary.status>`, без чисел. Проблемы — строки `<out>/batch.log`, код 1.
Коды: 0 — все `ok`-строки оценены; 1 — были проблемы (см. batch.log); 2 — ошибка входа.
"""
import argparse
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from distribute import transport as tr  # noqa: E402


class BatchProblem(Exception):
    pass


def _restore_bare(archive, repo_id, sha, store, deadline, dest) -> None:
    """Bare с коммитом SHA из архива (`.bundle` — клон; `.zip` — детерминированная пересборка)."""
    try:
        if archive.suffix == ".zip":
            got = tr.commit_from_zip(Path(store) / "bases" / f"{repo_id}.git", archive, deadline, dest)
        else:
            tr.git("clone", "-q", "--bare", archive, dest)
            got = tr.main_sha(dest)
    except (tr.GitError, tr.SubmissionInvalid) as exc:
        raise BatchProblem(f"архив не восстанавливается ({exc})") from None
    if got != sha:
        raise BatchProblem("SHA восстановленного репозитория не совпадает со снимком")


def _extract_tree(bare, sha, dest) -> None:
    tarball = Path(dest).with_suffix(".tar")
    tr.git("archive", "--format=tar", "-o", tarball, sha, cwd=bare)
    dest.mkdir()
    with tarfile.open(tarball) as tf:
        try:
            tf.extractall(dest, filter="data")
        except (tarfile.TarError, OSError) as exc:
            raise BatchProblem(f"дерево не извлекается ({type(exc).__name__})") from None


def _grade_one(row, variant_id, store, keys, tree, out) -> str:
    key = Path(keys) / f"{variant_id}.json"
    if not key.is_file():
        raise BatchProblem(f"нет ключа {key.name}")
    cmd = [sys.executable, "-m", "grader", "--submission", str(tree), "--variant", str(Path(store) / "variants" / variant_id),
           "--key", str(key), "--repo-id", row["repo_id"], "--sha", row["sha"], "--transport", row["transport"],
           "--out", str(Path(out) / row["repo_id"])]
    p = subprocess.run(cmd, cwd=tr.AI, capture_output=True, text=True)
    if p.returncode != 0:
        tail = (p.stderr.strip().splitlines() or [""])[-1]
        raise BatchProblem(f"грейдер: код {p.returncode}: {tail}")
    return p.stdout.strip().rsplit(":", 1)[-1].strip()


def batch(snapshot_csv, store, archives, keys, out) -> int:
    snapshot_csv, store, archives, out = Path(snapshot_csv), Path(store), Path(archives), Path(out)
    deadline = snapshot_csv.stem
    assign = {r["repo_id"]: r["variant_id"] for r in tr.read_csv(store / "assignments.csv")}
    out.mkdir(parents=True, exist_ok=True)
    problems = []
    with tempfile.TemporaryDirectory(prefix="batch-") as tmp:
        for row in tr.read_csv(snapshot_csv):
            if row["status"] != "ok":
                continue
            rid = row["repo_id"]
            try:
                files = [p for p in (archives / f"{rid}.bundle", archives / f"{rid}.zip") if p.is_file()]
                if len(files) != 1:
                    raise BatchProblem("архив не найден" if not files else "архив неоднозначен")
                if tr.sha256_file(files[0]) != row["archive_sha256"]:
                    raise BatchProblem("sha256 архива не совпадает со снимком")
                if rid not in assign:
                    raise BatchProblem("нет в assignments.csv")
                bare, tree = Path(tmp) / f"{rid}.git", Path(tmp) / f"{rid}-tree"
                _restore_bare(files[0], rid, row["sha"], store, deadline, bare)
                _extract_tree(bare, row["sha"], tree)
                print(f"{rid}: {_grade_one(row, assign[rid], store, keys, tree, out)}")
            except BatchProblem as exc:
                problems.append(f"{rid}: {exc}")
    (out / "batch.log").write_text("".join(p + "\n" for p in problems), encoding="utf-8")
    return 1 if problems else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Батч грейдера по снимку (AI-14)")
    ap.add_argument("--snapshot", required=True, metavar="CSV")
    ap.add_argument("--store", required=True, metavar="DIR")
    ap.add_argument("--archives", required=True, metavar="DIR")
    ap.add_argument("--keys", required=True, metavar="DIR")
    ap.add_argument("--out", required=True, metavar="DIR")
    args = ap.parse_args(argv)
    try:
        tr.check_outside(args.out, args.store)
        return batch(args.snapshot, args.store, args.archives, args.keys, args.out)
    except (tr.InsideRepoError, OSError, KeyError) as exc:
        print(f"ошибка: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
