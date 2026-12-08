"""Тесты AI-32: инструкция студента WORKFLOW.md (specs/AI-32.md). Команды документа исполняются на локальных bare."""
import os
import re
import shutil
import socket
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
AI = ROOT / "ai-track"
DOC = AI / "student" / "WORKFLOW.md"
FIX = AI / "fixtures"
sys.path.insert(0, str(AI))
from distribute import publish  # noqa: E402

HEADINGS = ["## 1. Получить репозиторий", "## 2. Работать и сохранять", "## 3. Проверить локально (smoke)",
            "## 4. Сдать", "## 5. Обновить шаблон", "## 6. Прочитать отчёт проверки", "## 7. Что не коммитить"]
SECRET_RES = [r"(?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{8,}", r"sk-ant-", r"AIza", r"ghp_", r"github_pat_",
              r"(?<![A-Za-z0-9])xox[abprs]-"]
PLACEHOLDERS = {"<URL-репозитория>", "<URL-шаблона>", "<repo_id>"}
ENV = {**os.environ, "GIT_AUTHOR_NAME": "s", "GIT_AUTHOR_EMAIL": "s@invalid", "GIT_COMMITTER_NAME": "s",
       "GIT_COMMITTER_EMAIL": "s@invalid", "GIT_TERMINAL_PROMPT": "0"}


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("сетевой вызов в тесте AI-32")
    monkeypatch.setattr(socket, "socket", boom)
    monkeypatch.setattr(socket, "create_connection", boom)


def text():
    return DOC.read_text(encoding="utf-8")


def sections():
    """{номер раздела: [(info, код)]} по блокам ``` документа."""
    out, cur = {}, 0
    for part in re.split(r"(?m)^(## \d+\. .*)$", text())[1:]:
        m = re.match(r"## (\d+)\. ", part)
        if m:
            cur = int(m.group(1))
            out[cur] = []
        else:
            out[cur] = [(i.strip(), c) for i, c in re.findall(r"(?ms)^```([^\n]*)\n(.*?)^```", part)]
    return out


def blocks(num, manual):
    return [c for i, c in sections()[num] if (i == "bash manual") == manual and i.startswith("bash")]


def git(*a, cwd=None):
    p = subprocess.run(["git", "-c", "commit.gpgsign=false", *map(str, a)], cwd=cwd, capture_output=True, text=True,
                       env=ENV)
    assert p.returncode == 0, p.stderr
    return p.stdout.strip()


def subst(code, **kw):
    for k, v in kw.items():
        code = code.replace(f"<{k}>", str(v))
    return code


def test_inv1_headings():
    assert re.findall(r"(?m)^## .*$", text()) == HEADINGS


def test_inv3_no_secrets_no_terms():
    t = text()
    assert not [r for r in SECRET_RES if re.search(r, t)]
    assert "secrets." not in t
    assert not re.search(r"\d+\s*(дн|час)", t)
    assert "PPA-08" in t


def test_inv3_placeholders():
    for secs in sections().values():
        for info, code in secs:
            if info.startswith("bash"):
                assert set(re.findall(r"<[^>\s]+>", code)) <= PLACEHOLDERS, code


def test_inv4_publish_puts_workflow(tmp_path):
    bare = tmp_path / "tpl.git"
    publish.publish(bare)
    got = subprocess.run(["git", "show", "main:WORKFLOW.md"], cwd=bare, capture_output=True, check=True).stdout
    assert got == DOC.read_bytes()
    assert "AI-32:" not in (AI / "template" / "README.md").read_text(encoding="utf-8")
    assert "Полная инструкция — `WORKFLOW.md` в корне репозитория." in (AI / "template" / "README.md").read_text(
        encoding="utf-8")


def test_inv2_scenario(tmp_path):
    tpl, srv = tmp_path / "tpl.git", tmp_path / "srv.git"
    publish.publish(tpl)
    git("clone", "-q", "--bare", tpl, srv)
    # раздача: фикстурные task.json/data поверх клона шаблона
    seed = tmp_path / "seed"
    git("clone", "-q", srv, seed)
    shutil.copy(FIX / "variant" / "task.json", seed / "task.json")
    shutil.copytree(FIX / "variant" / "data", seed / "data")
    git("add", "-A", cwd=seed)
    git("commit", "-q", "-m", "раздача", cwd=seed)
    git("push", "-q", "origin", "HEAD:main", cwd=seed)

    sub = dict(**{"URL-репозитория": srv, "URL-шаблона": tpl, "repo_id": "r-test01"})
    secs = {n: [subst(b, **sub) for b in blocks(n, False)] for n in range(1, 8)}
    mark = "echo ===MARK==="
    work = tmp_path / "work"
    work.mkdir()
    sol = FIX / "submissions" / "correct" / "src" / "solution.py"
    new = tmp_path / "newtpl"
    # у фикстуры нет блока запуска, как в шаблоне: дописываем его из шаблона (как у студента, заполнившего run)
    tail = (AI / "template" / "src" / "solution.py").read_text(encoding="utf-8").split("\nif __name__")[1]
    full = tmp_path / "solution_full.py"
    full.write_text("import json\n" + sol.read_text(encoding="utf-8") + "\n\nif __name__" + tail, encoding="utf-8")
    parts = [*secs[1], f"cp '{full}' src/solution.py"]
    parts += [*secs[2], *secs[3], mark, *secs[4], mark]
    parts += [f"git clone -q '{tpl}' '{new}'",
              f"( cd '{new}' && echo '# update' >> tools/smoke_config.toml && git add -A && "
              f"git commit -q -m upd && git push -q origin HEAD:main )"]
    parts += [*secs[5], mark, *secs[4], mark, *secs[7]]
    r = subprocess.run(["bash", "-e", "-c", "\n".join(parts)], cwd=work, capture_output=True, text=True,
                       env={**ENV, "PATH": f"{Path(sys.executable).parent}:{os.environ['PATH']}"})
    assert r.returncode == 0, r.stdout + r.stderr
    chunks = r.stdout.split("===MARK===")
    for ch in (chunks[1], chunks[3]):
        h = [ln for ln in ch.strip().splitlines() if re.fullmatch(r"[0-9a-f]{40}", ln)]
        assert len(h) == 2 and h[0] == h[1], ch
    head = git("rev-parse", "main", cwd=srv)
    log = git("log", "--format=%s", "main", cwd=srv)
    assert "Решение: первая версия" in log and "upd" in log
    assert head == git("rev-parse", "HEAD", cwd=work / "r-test01")

    # ручной путь
    man = tmp_path / "man"
    man.mkdir()
    shutil.copytree(work / "r-test01", man / "r-test01")
    code = "\n".join(subst(b, repo_id="r-test01") for b in blocks(4, True))
    r = subprocess.run(["bash", "-e", "-c", code], cwd=man / "r-test01", capture_output=True, text=True, env=ENV)
    assert r.returncode == 0, r.stderr
    bundle = man / "r-test01" / "r-test01.bundle"
    git("bundle", "verify", bundle, cwd=man / "r-test01")
    cl = tmp_path / "cl"
    cl.mkdir()
    code = "\n".join(subst(b, repo_id="r-test01") for b in blocks(1, True))
    shutil.copy(bundle, cl / "r-test01.bundle")
    r = subprocess.run(["bash", "-e", "-c", code.replace("git clone ", "git clone -q ")], cwd=cl, capture_output=True,
                       text=True, env=ENV)
    assert r.returncode == 0, r.stderr
    assert git("rev-parse", "HEAD", cwd=cl / "r-test01") == git("rev-parse", "main", cwd=man / "r-test01")


def test_round2_manual_p3_report():
    t = text()
    secs = sections()
    n_main = sum(len(blocks(n, False)) for n in secs)
    n_man = sum(len(blocks(n, True)) for n in secs)
    assert (n_main, n_man) == (6, 2)
    assert "Ручной путь: `git push`, `git fetch` и раздел 5 вам не нужны" in t
    assert "присылает преподаватель" in t
    p3 = t.split("### Для П3")[1]
    assert "приватн" in p3 and "https://www.kaggle.com/competitions/rossmann-store-sales" in p3
    assert "видимость" in p3 and ".gitignore" in p3
