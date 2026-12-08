"""Раздача репозиториев студентам (specs/AI-14.md).

`python ai-track/distribute/distribute.py --roster CSV --case DIR --variants DIR --template BARE
--transport {manual,github} --store DIR [--accounts CSV] [--org ORG]`

На каждый `repo_id` ростера (`repo_id,variant_id,group_id,transport`; строки другого транспорта пропускаются):
клон шаблона с историей → коммит раздачи (`task.json` + файлы `data/…` из `manifest.json` варианта) →
`transport.create`. Побочно: `<store>/bases/<repo_id>.git` (репозиторий на коммите раздачи),
`<store>/assignments.csv` (`repo_id,variant_id,base_sha`), `<store>/variants/<variant_id>/{task.json,data/}`
(для батча), `<store>/transport.json` (для github: организация и шаблон URL; без токена).
Коды: 0 — ок; 2 — ошибка входа (в т. ч. `--store` внутри репозитория курса).
"""
import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import common  # noqa: E402
from distribute import transport as tr  # noqa: E402

BANNED_KEYS = ("seed", "truth", "reference", "expected")
BANNED_PREFIXES = ("key", "truth", "answers")
COURSE = ("course", "course@invalid")
ASSIGN_HEADER = ("repo_id", "variant_id", "base_sha")
ROSTER_HEADER = ("repo_id", "variant_id", "group_id", "transport")


def _banned_keys(obj, path="$"):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in BANNED_KEYS:
                yield f"{path}.{k}"
            yield from _banned_keys(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _banned_keys(v, f"{path}[{i}]")


def read_roster(path) -> list[dict]:
    rows = tr.read_csv(path)
    if not rows or set(ROSTER_HEADER) - set(rows[0]):
        raise ValueError(f"ростер: нужны столбцы {','.join(ROSTER_HEADER)}")
    ids = [r["repo_id"] for r in rows]
    if len(set(ids)) != len(ids):
        raise ValueError("ростер: повторяющийся repo_id")
    for r in rows:
        if r["transport"] not in tr.GRADER_NAME:
            raise ValueError(f"ростер: неизвестный transport {r['transport']!r}")
        r["transport"] = tr.GRADER_NAME[r["transport"]]
    return rows


def read_manifest(variants_dir, variant_id) -> list[dict]:
    vdir = Path(variants_dir) / variant_id
    manifest = json.loads((vdir / "manifest.json").read_text(encoding="utf-8"))
    if isinstance(manifest, dict):
        manifest = manifest.get("data", [])
    return manifest


def _data_sources(variants_dir, variant_id, manifest) -> list[tuple]:
    """[(путь в репозитории, исходный файл)] строго по manifest; sha256 исходника должен совпасть."""
    vdir = (Path(variants_dir) / variant_id).resolve()
    out = []
    for entry in manifest:
        rel = entry["path"]
        if not rel.startswith("data/") or ".." in Path(rel).parts:
            raise ValueError(f"{variant_id}: недопустимый путь {rel!r} в manifest")
        src = (vdir / rel[len("data/"):]).resolve()
        if not src.is_relative_to(vdir) or not src.is_file():
            raise ValueError(f"{variant_id}: нет файла {rel} в каталоге варианта")
        if tr.sha256_file(src) != entry["sha256"]:
            raise ValueError(f"{variant_id}: sha256 файла {rel} не совпадает с manifest")
        out.append((rel, src))
    return out


def build_base(template_bare, case_dir, variant_id, manifest, sources, dest_bare) -> tuple:
    """Репозиторий студента на коммите раздачи → bare `dest_bare`; возвращает `(sha, task)`."""
    task = common.make_task(case_dir, variant_id, manifest)
    leaks = list(_banned_keys(task))
    if leaks:
        raise ValueError("task.json содержит запрещённые ключи: " + ", ".join(leaks))
    dest_bare = tr.fresh(dest_bare)
    with tempfile.TemporaryDirectory(prefix="distribute-") as tmp:
        work = Path(tmp) / "work"
        tr.git("clone", "-q", template_bare, work)
        (work / "task.json").write_text(json.dumps(task, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        for rel, src in sources:
            (work / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, work / rel)
        fragment = common.gitignore_fragment(case_dir) if (Path(case_dir) / common.CASE_TOML).is_file() else []
        if fragment:
            gi = work / ".gitignore"
            text = gi.read_text(encoding="utf-8") if gi.exists() else ""
            gi.write_text(text.rstrip("\n") + "\n# локальные данные кейса (case.toml)\n" + "\n".join(fragment) + "\n",
                          encoding="utf-8")
        tr.git("add", "-A", cwd=work)
        tr.git("commit", "-q", "-m", f"distribution {variant_id}", cwd=work, env=tr.identity_env(*COURSE))
        bad = [p for p in tr.git("ls-files", cwd=work).splitlines()
               if Path(p).name.lower().startswith(BANNED_PREFIXES)]
        if bad:
            raise ValueError("в репозитории раздачи файлы с запрещёнными именами: " + ", ".join(bad))
        tr.git("clone", "-q", "--bare", work, dest_bare)
    tr.git("remote", "remove", "origin", cwd=dest_bare, check=False)
    return tr.main_sha(dest_bare), task


def distribute(roster, case_dir, variants_dir, template_bare, transport, store, transport_name=None) -> list[dict]:
    """Раздача; `transport` — объект `Transport`; строки ростера других транспортов пропускаются.
    Возвращает записи `assignments.csv`."""
    store = Path(store)
    want = transport_name or transport.name
    rows = [r for r in read_roster(roster) if r["transport"] == want]
    assign = {r["repo_id"]: r for r in (tr.read_csv(store / "assignments.csv") if (store / "assignments.csv").is_file() else [])}
    for r in rows:
        vid, rid = r["variant_id"], r["repo_id"]
        manifest = read_manifest(variants_dir, vid)
        sources = _data_sources(variants_dir, vid, manifest)
        base = store / "bases" / f"{rid}.git"
        sha, task = build_base(template_bare, case_dir, vid, manifest, sources, base)
        vout = store / "variants" / vid
        if vout.exists():
            shutil.rmtree(vout)
        (vout / "data").mkdir(parents=True)
        (vout / "task.json").write_text(json.dumps(task, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        for rel, src in sources:
            (vout / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, vout / rel)
        transport.create(rid, base)
        assign[rid] = {"repo_id": rid, "variant_id": vid, "base_sha": sha}
    tr.write_csv(store / "assignments.csv", ASSIGN_HEADER, list(assign.values()))
    if hasattr(transport, "describe"):
        (store / "transport.json").write_text(json.dumps({transport.name: transport.describe()}, indent=2) + "\n",
                                              encoding="utf-8")
    return list(assign.values())


def read_accounts(path) -> dict:
    return {r["repo_id"]: r["login"] for r in tr.read_csv(path)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Раздача репозиториев студентам (AI-14)")
    ap.add_argument("--roster", required=True, metavar="CSV")
    ap.add_argument("--case", required=True, metavar="DIR")
    ap.add_argument("--variants", required=True, metavar="DIR")
    ap.add_argument("--template", required=True, metavar="BARE")
    ap.add_argument("--transport", required=True, choices=("manual", "github"))
    ap.add_argument("--store", required=True, metavar="DIR")
    ap.add_argument("--accounts", metavar="CSV", default=None, help="repo_id,login (приватный файл, вне git)")
    ap.add_argument("--org", default=None)
    args = ap.parse_args(argv)
    try:
        tr.check_outside(args.store)
        task_id = common.load_case(args.case)["template"]["task_id"]
        accounts = read_accounts(args.accounts) if args.accounts else None
        if args.transport == "github" and not args.org:
            raise ValueError("для github нужен --org")
        transport = tr.get_transport(args.transport, store=args.store, org=args.org, task_id=task_id,
                                     accounts=accounts)
        done = distribute(args.roster, args.case, args.variants, args.template, transport, args.store)
    except (tr.InsideRepoError, tr.GitError, tr.ExternalDependencyError, ValueError, OSError, KeyError,
            tr.GitHubApiError) as exc:
        print(f"ошибка: {exc}", file=sys.stderr)
        return 2
    print(f"раздано репозиториев: {len(done)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
