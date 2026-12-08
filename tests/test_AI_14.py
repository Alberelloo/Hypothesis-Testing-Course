"""Тесты AI-14: раздача, снимок, батч грейдера, транспорты manual и github на заглушках (specs/AI-14.md).

Сеть не используется: весь модуль идёт под подменённым `socket.socket`; github — фейковый `api` и `file://`-URL.
"""
import csv
import hashlib
import json
import re
import shutil
import socket
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
AI = ROOT / "ai-track"
FIX = AI / "fixtures"
DIST = AI / "distribute"
sys.path.insert(0, str(AI))
from distribute import batch_grade, distribute as dist, publish, snapshot, transport as tr  # noqa: E402

V1, V2 = "v-0f1c7e", "v-0a2b4c"
HEADER = "repo_id,sha,transport,archive_sha256,status"
SECRET_RES = [r"(?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{8,}", r"sk-ant-", r"AIza", r"ghp_", r"github_pat_",
              r"(?<![A-Za-z0-9])xox[abprs]-"]
BANNED = ("key", "truth", "answers")


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("сетевой вызов в тесте AI-14")
    monkeypatch.setattr(socket, "socket", boom)
    monkeypatch.setattr(socket, "create_connection", boom)


def git(*a, cwd=None):
    p = subprocess.run(["git", "-c", "commit.gpgsign=false", *map(str, a)], cwd=cwd, capture_output=True, text=True,
                       env={**__import__("os").environ, "GIT_AUTHOR_NAME": "s", "GIT_AUTHOR_EMAIL": "s@invalid",
                            "GIT_COMMITTER_NAME": "s", "GIT_COMMITTER_EMAIL": "s@invalid"})
    assert p.returncode == 0, p.stderr
    return p.stdout.strip()


def write_csv(path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header.split(","))
        w.writerows(rows)


def read_csv(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


@pytest.fixture
def env(tmp_path):
    """Каталог кейса, каталог вариантов (два варианта), шаблон, ключи, ростер."""
    case = tmp_path / "case"
    case.mkdir()
    for n in ("rubric.toml", "results.case.schema.json"):
        shutil.copy(FIX / "distribute" / "case" / n, case / n)
    task = json.loads((FIX / "variant" / "task.json").read_text(encoding="utf-8"))
    template = {k: v for k, v in task.items() if k not in ("variant_id", "data")}
    (case / "task.template.json").write_text(json.dumps(template), encoding="utf-8")
    variants = tmp_path / "data"
    (variants / V1).mkdir(parents=True)
    shutil.copy(FIX / "variant" / "data" / "groups.csv", variants / V1 / "groups.csv")
    (variants / V1 / "manifest.json").write_text(json.dumps(task["data"]), encoding="utf-8")
    (variants / V2).mkdir()
    text = (FIX / "variant" / "data" / "groups.csv").read_text(encoding="utf-8").splitlines()[:41]
    body = ("\n".join(text) + "\n").encode()
    (variants / V2 / "groups.csv").write_bytes(body)
    entry = [{"path": "data/groups.csv", "rows": 40, "sha256": hashlib.sha256(body).hexdigest()}]
    (variants / V2 / "manifest.json").write_text(json.dumps(entry), encoding="utf-8")
    (variants / V2 / "extra_unlisted.csv").write_text("x\n", encoding="utf-8")   # не из manifest — раздаваться не должен
    tpl = tmp_path / "template.git"
    publish.publish(tpl)
    keys = tmp_path / "keys"
    keys.mkdir()
    shutil.copy(FIX / "key" / "variant-key.json", keys / f"{V1}.json")
    return {"tmp": tmp_path, "case": case, "variants": variants, "tpl": tpl, "keys": keys, "task": task}


def roster(tmp, rows, name="roster.csv"):
    p = tmp / name
    write_csv(p, "repo_id,variant_id,group_id,transport", rows)
    return p


def ls_tree_all(bare):
    """Пути файлов по всем коммитам `rev-list --all` bare-репозитория."""
    paths = set()
    for c in git("rev-list", "--all", cwd=bare).split():
        paths.update(git("ls-tree", "-r", "--name-only", c, cwd=bare).splitlines())
    return paths


def keys_deep(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from keys_deep(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from keys_deep(v)


def student_work(env, repo_id, sub, name):
    """«Студент»: клон bundle, фикстурная сдача поверх, коммит; возвращает рабочий каталог."""
    work = env["tmp"] / "students" / name
    git("clone", "-q", env["store"] / "outgoing" / f"{repo_id}.bundle", work)
    ign = shutil.ignore_patterns("__pycache__")
    shutil.copy(FIX / "submissions" / sub / "results.json", work / "results.json")
    shutil.copytree(FIX / "submissions" / sub / "src", work / "src", dirs_exist_ok=True, ignore=ign)
    git("add", "-A", cwd=work)
    git("commit", "-q", "-m", "solution", cwd=work)
    return work


def make_zip(path, sub, extra=()):
    with zipfile.ZipFile(path, "w") as zf:
        zf.write(FIX / "submissions" / sub / "results.json", "results.json")
        zf.write(FIX / "submissions" / sub / "src" / "solution.py", "src/solution.py")
        for name, data in extra:
            zf.writestr(name, data)


def distribute_manual(env, rows):
    env["store"] = env["tmp"] / "store"
    env["roster"] = roster(env["tmp"], rows)
    t = tr.ManualTransport(env["store"])
    dist.distribute(env["roster"], env["case"], env["variants"], env["tpl"], t, env["store"])
    return env


# ---------------------------------------------------------------- AI14-INV-1
def test_inv1_distribution_tree_and_history(env):
    distribute_manual(env, [["r-aaaa", V1, "g-1", "manual"], ["r-bbbb", V2, "g-2", "manual"]])
    tpl_files = {p for p in ls_tree_all(env["tpl"])}
    assert tpl_files and "task.json" not in tpl_files
    schema = Draft202012Validator(json.loads((AI / "contracts" / "task.schema.json").read_text(encoding="utf-8")))
    for rid, vid in (("r-aaaa", V1), ("r-bbbb", V2)):
        base = env["store"] / "bases" / f"{rid}.git"
        head = git("rev-parse", "main", cwd=base)
        tree = set(git("ls-tree", "-r", "--name-only", head, cwd=base).splitlines())
        manifest = json.loads((env["variants"] / vid / "manifest.json").read_text(encoding="utf-8"))
        assert tree == tpl_files | {"task.json"} | {m["path"] for m in manifest}, rid
        task = json.loads(git("show", f"{head}:task.json", cwd=base))
        assert not list(schema.iter_errors(task))
        assert task["variant_id"] == vid
        assert not {"seed", "truth", "reference", "expected"} & set(keys_deep(task))
        for p in ls_tree_all(base):
            assert not Path(p).name.lower().startswith(BANNED), p
        assert "extra_unlisted.csv" not in ls_tree_all(base)
        # история шаблона сохранена: коммит шаблона — предок коммита раздачи
        assert git("merge-base", "--is-ancestor", git("rev-parse", "main", cwd=env["tpl"]), head, cwd=base) == ""
    assert (env["store"] / "variants" / V2 / "task.json").is_file()
    assert (env["store"] / "variants" / V2 / "data" / "groups.csv").is_file()
    assert not (env["store"] / "variants" / V2 / "data" / "extra_unlisted.csv").exists()


def test_inv1_task_equals_fixture_and_panel_file_never(env):
    (env["case"] / "case.toml").write_text('panel_mode = "local"\n[gitignore]\nlocal = ["data/train.csv"]\n',
                                           encoding="utf-8")
    distribute_manual(env, [["r-aaaa", V1, "g-1", "manual"]])
    base = env["store"] / "bases" / "r-aaaa.git"
    assert json.loads(git("show", "main:task.json", cwd=base)) == env["task"]
    assert "case.toml" not in ls_tree_all(base)
    assert "data/train.csv" in git("show", "main:.gitignore", cwd=base)


def test_inv1_publish_history_and_idempotence(tmp_path):
    out = tmp_path / "t.git"
    sha1, changed1 = publish.publish(out)
    sha2, changed2 = publish.publish(out)
    assert changed1 and not changed2 and sha1 == sha2
    extra = tmp_path / "EXTRA.md"
    extra.write_text("x\n", encoding="utf-8")
    sha3, changed3 = publish.publish(out, extras=("EXTRA.md",), extra_root=tmp_path)
    assert changed3 and sha3 != sha1
    assert git("merge-base", "--is-ancestor", sha1, sha3, cwd=out) == ""
    assert "EXTRA.md" in git("ls-tree", "-r", "--name-only", "main", cwd=out)
    assert publish.EXTRA_TEMPLATE_FILES == ()


# ---------------------------------------------------------------- AI14-INV-2
def _e2e_prepare(env):
    distribute_manual(env, [["r-aaaa", V1, "g-1", "manual"], ["r-bbbb", V1, "g-1", "manual"],
                            ["r-cccc", V1, "g-1", "manual"]])
    inbox = env["tmp"] / "inbox"
    inbox.mkdir()
    for rid, sub in (("r-aaaa", "correct"), ("r-bbbb", "wrong-number")):
        work = student_work(env, rid, sub, rid)
        git("bundle", "create", inbox / f"{rid}.bundle", "main", cwd=work)
    make_zip(inbox / "r-cccc.zip", "correct")
    env["inbox"] = inbox
    return env


def test_inv2_manual_cycle(env):
    _e2e_prepare(env)
    out = env["tmp"] / "out"
    csv_path = snapshot.snapshot(env["roster"], "fixture-two-groups", "2026-01-31", env["store"], out, env["inbox"])
    assert csv_path.read_text(encoding="utf-8").splitlines()[0] == HEADER
    rows = read_csv(csv_path)
    assert [r["repo_id"] for r in rows] == ["r-aaaa", "r-bbbb", "r-cccc"]
    arch = out / "archives" / "fixture-two-groups" / "2026-01-31"
    for r in rows:
        assert r["status"] == "ok" and re.fullmatch(r"[0-9a-f]{40}", r["sha"]) and r["transport"] == "manual"
        f = next(arch.glob(r["repo_id"] + ".*"))
        assert r["archive_sha256"] == hashlib.sha256(f.read_bytes()).hexdigest()
    # SHA сдачи-bundle = HEAD main студента на момент снимка
    assert rows[0]["sha"] == git("rev-parse", "main", cwd=env["tmp"] / "students" / "r-aaaa")
    log = csv_path.with_suffix(".log").read_text(encoding="utf-8")
    assert "snapshot started" in log and rows[0]["sha"] in log and "момент запуска" in log
    res = subprocess.run([sys.executable, str(DIST / "batch_grade.py"), "--snapshot", str(csv_path), "--store",
                          str(env["store"]), "--archives", str(arch), "--keys", str(env["keys"]), "--out",
                          str(env["tmp"] / "batch")], capture_output=True, text=True)
    assert res.returncode == 0, res.stderr + res.stdout
    verdict = dict(line.split(": ") for line in res.stdout.strip().splitlines())
    assert verdict == {"r-aaaa": "all_passed", "r-bbbb": "some_failed", "r-cccc": "all_passed"}
    assert (env["tmp"] / "batch" / "r-aaaa" / "report.full.json").is_file()
    assert (env["tmp"] / "batch" / "batch.log").read_text(encoding="utf-8") == ""
    assert not re.search(r"\d\.\d", res.stdout)


def test_inv2_same_zip_same_sha(env):
    _e2e_prepare(env)
    shas = []
    for i in (1, 2):
        out = env["tmp"] / f"out{i}"
        shas.append(read_csv(snapshot.snapshot(env["roster"], "fixture-two-groups", "2026-01-31", env["store"], out,
                                               env["inbox"]))[2]["sha"])
    assert shas[0] == shas[1]
    other = read_csv(snapshot.snapshot(env["roster"], "fixture-two-groups", "2026-02-01", env["store"],
                                       env["tmp"] / "out3", env["inbox"]))[2]["sha"]
    assert other != shas[0]   # дата коммита входит в SHA — дедлайн задаёт команда снимка


def test_inv2_cli_snapshot_and_roster_one_row_per_repo(env):
    _e2e_prepare(env)
    res = subprocess.run([sys.executable, str(DIST / "snapshot.py"), "--roster", str(env["roster"]), "--task-id",
                          "fixture-two-groups", "--deadline", "2026-01-31", "--store", str(env["store"]), "--inbox",
                          str(env["inbox"]), "--out", str(env["tmp"] / "o")], capture_output=True, text=True)
    assert res.returncode == 0, res.stderr
    rows = read_csv(env["tmp"] / "o" / "snapshots" / "fixture-two-groups" / "2026-01-31.csv")
    assert len(rows) == 3 and len({r["repo_id"] for r in rows}) == 3


# ---------------------------------------------------------------- AI14-INV-3
def test_inv3_negatives(env):
    _e2e_prepare(env)
    inbox = env["inbox"]
    # чужой репозиторий (не потомок раздачи): bundle из независимого репозитория
    alien = env["tmp"] / "alien"
    alien.mkdir()
    git("init", "-q", "-b", "main", cwd=alien)
    (alien / "f.txt").write_text("1", encoding="utf-8")
    git("add", "-A", cwd=alien)
    git("commit", "-q", "-m", "x", cwd=alien)
    git("bundle", "create", inbox / "r-bbbb.bundle", "main", cwd=alien)
    # zip с ../x
    (inbox / "r-cccc.zip").unlink()
    make_zip(inbox / "r-cccc.zip", "correct", extra=[("../x", "evil")])
    # r-aaaa остаётся годным; добавляем отсутствующий и подменённый
    rows = [["r-aaaa", V1, "g-1", "manual"], ["r-bbbb", V1, "g-1", "manual"], ["r-cccc", V1, "g-1", "manual"],
            ["r-dddd", V1, "g-1", "manual"]]
    env["roster"] = roster(env["tmp"], rows, "roster2.csv")
    only_d = roster(env["tmp"], [rows[3]], "roster_d.csv")   # r-aaaa…r-cccc уже розданы
    dist.distribute(only_d, env["case"], env["variants"], env["tpl"], tr.ManualTransport(env["store"]), env["store"])
    out = env["tmp"] / "out"
    csv_path = snapshot.snapshot(env["roster"], "fixture-two-groups", "2026-01-31", env["store"], out, inbox)
    rows = {r["repo_id"]: r for r in read_csv(csv_path)}
    assert [rows[k]["status"] for k in ("r-aaaa", "r-bbbb", "r-cccc", "r-dddd")] == ["ok", "invalid", "invalid", "missing"]
    for k in ("r-bbbb", "r-cccc", "r-dddd"):
        assert rows[k]["sha"] == "" and rows[k]["archive_sha256"] == ""
    # подменённый архив → код 1 и строка в batch.log
    arch = out / "archives" / "fixture-two-groups" / "2026-01-31"
    with open(arch / "r-aaaa.bundle", "ab") as f:
        f.write(b"tamper")
    code = batch_grade.main(["--snapshot", str(csv_path), "--store", str(env["store"]), "--archives", str(arch),
                             "--keys", str(env["keys"]), "--out", str(env["tmp"] / "batch")])
    assert code == 1
    log = (env["tmp"] / "batch" / "batch.log").read_text(encoding="utf-8")
    assert "r-aaaa" in log and "sha256" in log
    assert not (env["tmp"] / "batch" / "r-aaaa").exists()


@pytest.mark.parametrize("entry", [("abs", "/etc/x"), ("git", ".git/config"), ("git2", "sub/.GIT/hook")])
def test_inv3_unsafe_zip_entries(env, entry):
    distribute_manual(env, [["r-aaaa", V1, "g-1", "manual"]])
    z = env["tmp"] / "z.zip"
    make_zip(z, "correct", extra=[(entry[1], "x")])
    with pytest.raises(tr.SubmissionInvalid):
        tr.commit_from_zip(env["store"] / "bases" / "r-aaaa.git", z, "2026-01-31", env["tmp"] / "d.git")


def test_inv3_symlink_zip_entry(env):
    distribute_manual(env, [["r-aaaa", V1, "g-1", "manual"]])
    z = env["tmp"] / "z.zip"
    with zipfile.ZipFile(z, "w") as zf:
        info = zipfile.ZipInfo("link")
        info.external_attr = (0o120777) << 16
        zf.writestr(info, "/etc/passwd")
    with pytest.raises(tr.SubmissionInvalid):
        tr.commit_from_zip(env["store"] / "bases" / "r-aaaa.git", z, "2026-01-31", env["tmp"] / "d.git")


def test_inv3_zip_respects_template_gitignore(env):
    distribute_manual(env, [["r-aaaa", V1, "g-1", "manual"]])
    z = env["tmp"] / "z.zip"
    make_zip(z, "correct", extra=[("recordings/a.txt", "x"), ("talk.wav", "x")])
    dest = env["tmp"] / "d.git"
    tr.commit_from_zip(env["store"] / "bases" / "r-aaaa.git", z, "2026-01-31", dest)
    files = git("ls-tree", "-r", "--name-only", "main", cwd=dest).splitlines()
    assert "talk.wav" not in files and "recordings/a.txt" not in files and "results.json" in files


def _zip_refused(env, monkeypatch, make, exc=tr.ZipLimitError, **limits):
    distribute_manual(env, [["r-aaaa", V1, "g-1", "manual"]])
    for k, v in limits.items():
        monkeypatch.setattr(tr, k, v)
    z = env["tmp"] / "lim.zip"
    make(z)
    dest = env["tmp"] / "d.git"
    with pytest.raises(exc):
        tr.commit_from_zip(env["store"] / "bases" / "r-aaaa.git", z, "2026-01-31", dest)
    assert not dest.exists()
    return z


def test_inv3_zip_too_many_entries(env, monkeypatch):
    def make(z):
        with zipfile.ZipFile(z, "w") as zf:
            for i in range(4):
                zf.writestr(f"f{i}.txt", "x")
    _zip_refused(env, monkeypatch, make, ZIP_MAX_ENTRIES=3)


def test_inv3_zip_too_large(env, monkeypatch):
    def make(z):
        with zipfile.ZipFile(z, "w") as zf:
            zf.writestr("big.bin", b"0" * 1000)
    _zip_refused(env, monkeypatch, make, ZIP_MAX_BYTES=999)


def test_inv3_zip_false_declared_size(env, monkeypatch):
    def make(z):
        with zipfile.ZipFile(z, "w") as zf:
            zf.writestr("big.bin", b"0" * 5000)
        raw = bytearray(z.read_bytes())
        # file_size в центральном каталоге (смещение 24 от сигнатуры PK\x01\x02) — занижаем до 10
        i = raw.index(b"PK\x01\x02")
        raw[i + 24:i + 28] = (10).to_bytes(4, "little")
        z.write_bytes(raw)
    # zipfile сам не читает больше заявленного и падает на CRC (invalid); счётчик — вторая линия защиты
    _zip_refused(env, monkeypatch, make, exc=(tr.ZipLimitError, tr.SubmissionInvalid), ZIP_MAX_BYTES=1000,
                 ZIP_CHUNK=256)


def test_inv3_zip_limit_is_invalid_for_one_repo_only(env):
    _e2e_prepare(env)
    z = env["inbox"] / "r-cccc.zip"
    z.unlink()
    with zipfile.ZipFile(z, "w") as zf:
        for i in range(tr.ZIP_MAX_ENTRIES + 1):
            zf.writestr(f"f{i}.txt", "")
    res = subprocess.run([sys.executable, str(DIST / "snapshot.py"), "--roster", str(env["roster"]), "--task-id",
                          "fixture-two-groups", "--deadline", "2026-01-31", "--store", str(env["store"]), "--inbox",
                          str(env["inbox"]), "--out", str(env["tmp"] / "o")], capture_output=True, text=True)
    assert res.returncode == 0, res.stderr   # как и для прочих invalid: снимок записан, код 0
    csv_path = env["tmp"] / "o" / "snapshots" / "fixture-two-groups" / "2026-01-31.csv"
    rows = {r["repo_id"]: r for r in read_csv(csv_path)}
    assert [rows[k]["status"] for k in ("r-aaaa", "r-bbbb", "r-cccc")] == ["ok", "ok", "invalid"]
    assert rows["r-cccc"]["sha"] == "" and rows["r-cccc"]["archive_sha256"] == ""
    assert "r-cccc invalid sha=- reason=zip_limit" in csv_path.with_suffix(".log").read_text(encoding="utf-8")


# ---------------------------------------------------------------- AI14-INV-4
class FakeApi:
    def __init__(self, base):
        self.base, self.calls = Path(base), []

    def create_repo(self, name):
        self.calls.append(("create", name))
        git("init", "-q", "--bare", "-b", "main", self.base / f"{name}.git")

    def add_collaborator(self, name, login):
        self.calls.append(("collab", name, login))


def test_inv4_github_cycle_on_stub(env):
    remotes = env["tmp"] / "remotes"
    remotes.mkdir()
    api = FakeApi(remotes)
    url = f"file://{remotes}/{{name}}.git"
    store = env["tmp"] / "store"
    env["store"] = store
    rost = roster(env["tmp"], [["r-aaaa", V1, "g-1", "github"], ["r-bbbb", V1, "g-1", "git"]])
    t = tr.get_transport("github", org="org1", task_id="fixture-two-groups", api=api, url_template=url,
                         accounts={"r-aaaa": "login-a", "r-bbbb": "login-b"}, store="ignored")
    dist.distribute(rost, env["case"], env["variants"], env["tpl"], t, store)
    assert api.calls == [("create", "fixture-two-groups-r-aaaa"), ("collab", "fixture-two-groups-r-aaaa", "login-a"),
                         ("create", "fixture-two-groups-r-bbbb"), ("collab", "fixture-two-groups-r-bbbb", "login-b")]
    assert json.loads((store / "transport.json").read_text(encoding="utf-8")) == {
        "git": {"org": "org1", "url_template": url}}
    for rid, sub in (("r-aaaa", "correct"), ("r-bbbb", "wrong-number")):   # студент клонирует и пушит
        work = env["tmp"] / "st" / rid
        git("clone", "-q", url.format(name=f"fixture-two-groups-{rid}"), work)
        shutil.copy(FIX / "submissions" / sub / "results.json", work / "results.json")
        shutil.copytree(FIX / "submissions" / sub / "src", work / "src", dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__"))
        git("add", "-A", cwd=work)
        git("commit", "-q", "-m", "s", cwd=work)
        git("push", "-q", "origin", "main", cwd=work)
    out = env["tmp"] / "out"
    csv_path = snapshot.snapshot(rost, "fixture-two-groups", "2026-01-31", store, out)
    rows = read_csv(csv_path)
    assert [(r["status"], r["transport"]) for r in rows] == [("ok", "git")] * 2
    assert rows[0]["sha"] == git("rev-parse", "main", cwd=env["tmp"] / "st" / "r-aaaa")
    arch = out / "archives" / "fixture-two-groups" / "2026-01-31"
    res = subprocess.run([sys.executable, str(DIST / "batch_grade.py"), "--snapshot", str(csv_path), "--store",
                          str(store), "--archives", str(arch), "--keys", str(env["keys"]), "--out",
                          str(env["tmp"] / "batch")], capture_output=True, text=True)
    assert res.returncode == 0, res.stderr
    assert dict(l.split(": ") for l in res.stdout.strip().splitlines()) == {"r-aaaa": "all_passed",
                                                                            "r-bbbb": "some_failed"}
    # force-push после снимка не меняет сохранённый архив: батч берёт состояние из архива
    work = env["tmp"] / "st" / "r-aaaa"
    git("reset", "-q", "--hard", "HEAD~1", cwd=work)
    git("push", "-q", "-f", "origin", "main", cwd=work)
    assert git("rev-parse", "main", cwd=remotes / "fixture-two-groups-r-aaaa.git") != rows[0]["sha"]
    assert next(arch.glob("r-aaaa.bundle")).is_file()
    res2 = subprocess.run([sys.executable, str(DIST / "batch_grade.py"), "--snapshot", str(csv_path), "--store",
                           str(store), "--archives", str(arch), "--keys", str(env["keys"]), "--out",
                           str(env["tmp"] / "batch2")], capture_output=True, text=True)
    assert res2.returncode == 0 and "r-aaaa: all_passed" in res2.stdout


def test_inv4_github_missing_repo_is_missing(env):
    store = env["tmp"] / "store"
    rost = roster(env["tmp"], [["r-aaaa", V1, "g-1", "github"]])
    t = tr.get_transport("github", org="o", task_id="fixture-two-groups", api=FakeApi(env["tmp"]),
                         url_template=f"file://{env['tmp']}/nowhere/{{name}}.git")
    store.mkdir()
    tr.write_csv(store / "assignments.csv", ("repo_id", "variant_id", "base_sha"),
                 [{"repo_id": "r-aaaa", "variant_id": V1, "base_sha": "0" * 40}])
    csv_path = snapshot.snapshot(rost, "fixture-two-groups", "2026-01-31", store, env["tmp"] / "o",
                                 transports={"git": t})
    assert read_csv(csv_path)[0]["status"] == "missing"


class Resp:
    status = 201

    def close(self):
        pass


class Opener:
    def __init__(self):
        self.requests = []

    def open(self, req):
        self.requests.append(req)
        return Resp()


def test_inv4_http_api_requests():
    op = Opener()
    api = tr.HttpGitHubApi(token="TESTTOKEN", org="org1", opener=op)
    api.create_repo("task-r-aaaa")
    api.add_collaborator("task-r-aaaa", "login-a")
    first, second = op.requests
    expect_headers = {"authorization": "Bearer TESTTOKEN", "accept": "application/vnd.github+json",
                      "x-github-api-version": "2022-11-28", "content-type": "application/json"}
    assert (first.get_method(), first.full_url) == ("POST", "https://api.github.com/orgs/org1/repos")
    assert json.loads(first.data) == {"name": "task-r-aaaa", "private": True}
    assert (second.get_method(), second.full_url) == (
        "PUT", "https://api.github.com/repos/org1/task-r-aaaa/collaborators/login-a")
    assert json.loads(second.data) == {"permission": "push"}
    for req in op.requests:
        assert {k.lower(): v for k, v in req.header_items()} == expect_headers


def test_inv4_no_token_external_dependency(monkeypatch):
    monkeypatch.delenv("HYP_GITHUB_TOKEN", raising=False)
    with pytest.raises(tr.ExternalDependencyError, match="чек-лист"):
        tr.HttpGitHubApi(org="o")
    t = tr.get_transport("github", org="o", task_id="t")
    with pytest.raises(tr.ExternalDependencyError, match="чек-лист"):
        t.api
    monkeypatch.setenv("HYP_GITHUB_TOKEN", "TESTTOKEN")
    assert tr.HttpGitHubApi(org="o", opener=Opener()).token == "TESTTOKEN"


def test_inv4_unknown_transport():
    with pytest.raises(ValueError):
        tr.get_transport("ftp")


# ---------------------------------------------------------------- AI14-INV-5
@pytest.mark.parametrize("script", ["publish.py", "distribute.py", "snapshot.py", "batch_grade.py"])
def test_inv5_inside_repo_exit_2(script, tmp_path):
    inside = ROOT / "ai-track" / "_ai14_must_not_exist"
    args = {"publish.py": ["--out", str(inside)],
            "distribute.py": ["--roster", "r", "--case", "c", "--variants", "v", "--template", "t",
                              "--transport", "manual", "--store", str(inside)],
            "snapshot.py": ["--roster", "r", "--task-id", "t", "--deadline", "2026-01-01", "--store", str(inside),
                            "--out", str(tmp_path)],
            "batch_grade.py": ["--snapshot", "s", "--store", str(tmp_path), "--archives", "a", "--keys", "k",
                               "--out", str(inside)]}[script]
    res = subprocess.run([sys.executable, str(DIST / script), *args], capture_output=True, text=True)
    assert res.returncode == 2, res.stderr
    assert not inside.exists()


def test_inv5_snapshot_out_inside_repo(tmp_path):
    inside = ROOT / "ai-track" / "_ai14_must_not_exist"
    res = subprocess.run([sys.executable, str(DIST / "snapshot.py"), "--roster", "r", "--task-id", "t", "--deadline",
                          "2026-01-01", "--store", str(tmp_path), "--out", str(inside)], capture_output=True, text=True)
    assert res.returncode == 2 and not inside.exists()


def test_inv5_readme_sections():
    text = (DIST / "README.md").read_text(encoding="utf-8")
    for h in ("## Процесс", "## Ручной путь", "## Честные ограничения", "## Чек-лист заказчику"):
        assert h in text, h
    checklist = text.split("## Чек-лист заказчику", 1)[1]
    for frag in ("организацию GitHub", "приватные репозитории", "квот", "fine-grained", "Administration",
                 "Contents", "HYP_GITHUB_TOKEN", "credential helper", "accounts.csv", "local/", "пробный прогон",
                 "force-push", "manual"):
        assert frag.lower() in checklist.lower(), frag
    honest = text.split("## Честные ограничения", 1)[1].split("\n## ", 1)[0]
    assert "момент запуска снимка" in honest and "не время её создания" in honest


def test_inv5_no_secrets_and_token_literal():
    for s in ("sk-abcdefgh1234", "ghp_x", "github_pat_x"):
        assert any(re.search(r, s) for r in SECRET_RES), s
    for p in DIST.glob("*.py"):
        text = p.read_text(encoding="utf-8")
        assert not any(re.search(r, text) for r in SECRET_RES), p.name
        assert ("HYP_GITHUB_TOKEN" in text) == (p.name == "transport.py"), p.name
    for p in DIST.rglob("*"):
        assert not p.name.lower().startswith(BANNED), p
    assert (DIST / "__init__.py").is_file()
