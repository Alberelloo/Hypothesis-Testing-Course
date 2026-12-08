"""Транспорт сдачи (specs/AI-14.md): интерфейс `Transport`, реализации `manual` и `github`, общие git-помощники.

Правило сдачи (DL-29): сдача — последнее состояние ветки `main` на момент запуска снимка. Транспорт только
доставляет репозиторий студента (`create` — отдать, `fetch` — забрать, `archive` — сохранить копию для батча).

- `manual`: «удалённый» репозиторий — локальный bare `<store>/<repo_id>.git`; студенту уходит
  `<store>/outgoing/<repo_id>.bundle`; сдача приходит файлом `<inbox>/<repo_id>.bundle` или `.zip`.
- `github`: git по `url_template` + HTTP-клиент API (внедряется параметром `api`); токен — только из окружения.

Только stdlib. В тестах сеть не используется: `api` и `opener` подменяются заглушками.
"""
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import urllib.error
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath
from typing import Protocol

AI = Path(__file__).resolve().parents[1]
REPO = AI.parent

MAIN = "main"
TOKEN_ENV = "HYP_GITHUB_TOKEN"
DEFAULT_URL_TEMPLATE = "https://github.com/{org}/{name}.git"
API_ROOT = "https://api.github.com"
API_VERSION = "2022-11-28"
ZIP_AUTHOR = ("submission", "submission@invalid")
ZIP_MAX_BYTES = 200_000_000     # инженерный предел суммарного размера распакованного zip (не калибровка)
ZIP_MAX_ENTRIES = 2000          # инженерный предел числа записей zip (не калибровка)
ZIP_CHUNK = 1 << 16
ZIP_TIME = "T23:59:59+00:00"
EXTERNAL_MSG = ("внешняя зависимость: организация GitHub и токен — чек-лист в ai-track/distribute/README.md; "
                "ручной путь — manual")
GRADER_NAME = {"manual": "manual", "github": "git", "git": "git"}   # слово транспорта → значение в отчёте грейдера


class ExternalDependencyError(RuntimeError):
    """Нет внешней зависимости (организация, токен) — работает только ручной путь."""


class GitError(RuntimeError):
    """git завершился с ошибкой."""


class SubmissionMissing(Exception):
    """Сдачи нет (нет файла, репозитория)."""


class SubmissionInvalid(Exception):
    """Сдача получена, но не годится (битый архив, небезопасный zip, нет main)."""


class ZipLimitError(ValueError):
    """Zip превышает пределы распаковки: отказ без записи на диск (CLI → код 2)."""


class InsideRepoError(ValueError):
    """Каталог выхода лежит внутри репозитория курса."""


# ---------------------------------------------------------------- общие помощники

def git(*args, cwd=None, env=None, check=True) -> str:
    """Запуск git; stdout без хвостового перевода строки. Ошибка → `GitError` (без вывода переменных окружения)."""
    full_env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", **(env or {})}
    cmd = ["git", "-c", "init.defaultBranch=" + MAIN, "-c", "commit.gpgsign=false", *map(str, args)]
    p = subprocess.run(cmd, cwd=cwd, env=full_env, capture_output=True, text=True)
    if check and p.returncode != 0:
        tail = (p.stderr.strip().splitlines() or [""])[-1]
        raise GitError(f"git {args[0]}: код {p.returncode}: {tail}")
    return p.stdout.rstrip("\n") if check else str(p.returncode)


def identity_env(name, email, date=None) -> dict:
    env = {"GIT_AUTHOR_NAME": name, "GIT_AUTHOR_EMAIL": email, "GIT_COMMITTER_NAME": name, "GIT_COMMITTER_EMAIL": email}
    if date:
        env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = date
    return env


def main_sha(bare) -> str:
    """SHA `refs/heads/main` репозитория; нет ветки → `SubmissionInvalid`."""
    try:
        return git("rev-parse", "--verify", f"refs/heads/{MAIN}^{{commit}}", cwd=bare)
    except GitError:
        raise SubmissionInvalid(f"в репозитории нет ветки {MAIN}") from None


def sha256_file(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def fresh(path) -> Path:
    path = Path(path)
    if path.exists():
        shutil.rmtree(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def check_outside(*paths) -> None:
    """Каталоги, куда пишут скрипты, лежат вне репозитория курса; иначе `InsideRepoError` (CLI → код 2)."""
    for p in paths:
        if p is not None and Path(p).resolve().is_relative_to(REPO.resolve()):
            raise InsideRepoError(f"{p}: внутри репозитория курса; укажите каталог снаружи")


def read_csv(path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, header, rows) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows([[r[h] for h in header] for r in rows])


# ---------------------------------------------------------------- zip-сдача

def _zip_name_ok(name) -> bool:
    if "\\" in name or name.startswith("/") or re.match(r"^[A-Za-z]:", name):
        return False
    parts = PurePosixPath(name).parts
    return ".." not in parts and ".git" not in [p.lower() for p in parts]


def commit_from_zip(base_bare, zip_path, deadline, dest_bare) -> str:
    """Содержимое zip кладётся поверх коммита раздачи; коммит с фиксированными автором и датой `<deadline>T23:59:59Z`
    (один и тот же zip → один и тот же SHA). Результат — bare `dest_bare`, возвращается SHA `main`.

    Небезопасные записи (путь с `..` или абсолютный, симлинк, каталог `.git/`) и битый архив → `SubmissionInvalid`.
    """
    dest_bare = fresh(dest_bare)
    try:
        zf = zipfile.ZipFile(zip_path)
    except (zipfile.BadZipFile, OSError):
        raise SubmissionInvalid("zip не читается") from None
    with zf, tempfile.TemporaryDirectory(prefix="zip-work-") as tmp:
        infos = zf.infolist()
        for info in infos:
            if not _zip_name_ok(info.filename) or ((info.external_attr >> 16) & 0o170000) == 0o120000:
                raise SubmissionInvalid("zip: небезопасная запись")
        if len(infos) > ZIP_MAX_ENTRIES or sum(i.file_size for i in infos) > ZIP_MAX_BYTES:
            raise ZipLimitError(f"zip превышает пределы: записей не более {ZIP_MAX_ENTRIES}, "
                                f"размер не более {ZIP_MAX_BYTES} байт")
        work = Path(tmp) / "work"
        git("clone", "-q", base_bare, work)
        written = 0
        root = work.resolve()
        try:
            for info in infos:
                if info.is_dir():
                    continue
                target = work / info.filename
                if not target.resolve().is_relative_to(root):
                    raise SubmissionInvalid("zip: небезопасная запись")
                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info) as src, open(target, "wb") as dst:
                    while chunk := src.read(ZIP_CHUNK):
                        written += len(chunk)       # считаем реально записанное, а не заявленный file_size
                        if written > ZIP_MAX_BYTES:
                            raise ZipLimitError("zip превышает предел размера (фактически записано больше заявленного)")
                        dst.write(chunk)
        except (zipfile.BadZipFile, RuntimeError, NotImplementedError, OSError, EOFError):
            raise SubmissionInvalid("zip не распаковывается") from None
        git("add", "-A", cwd=work)
        env = identity_env(*ZIP_AUTHOR, date=f"{deadline}{ZIP_TIME}")
        git("commit", "-q", "--allow-empty", "-m", "submission", cwd=work, env=env)
        git("clone", "-q", "--bare", work, dest_bare)
    git("remote", "remove", "origin", cwd=dest_bare, check=False)
    return main_sha(dest_bare)


# ---------------------------------------------------------------- интерфейс

class Transport(Protocol):
    name: str   # слово транспорта в отчёте грейдера: `git` | `manual`

    def create(self, repo_id: str, source_bare) -> None:
        """Отдать студенту репозиторий `repo_id` с содержимым `source_bare` (bare, ветка main)."""

    def fetch(self, repo_id: str, dest_bare) -> str:
        """Забрать сдачу в новый bare `dest_bare`; вернуть SHA `main`. Нет сдачи → `SubmissionMissing`,
        негодная → `SubmissionInvalid`."""

    def archive(self, repo_id: str, sha: str, dest_bare, out_dir) -> Path:
        """Сохранить в `out_dir` файл-архив сдачи (`.bundle` или `.zip`); вернуть путь."""


# ---------------------------------------------------------------- manual

class ManualTransport:
    name = "manual"

    def __init__(self, store, inbox=None, deadline=None):
        self.store, self.inbox, self.deadline = Path(store), (Path(inbox) if inbox else None), deadline
        self._received = {}

    def create(self, repo_id, source_bare):
        remote = self.store / f"{repo_id}.git"
        if remote.exists():
            raise FileExistsError(f"{remote}: уже есть")
        remote.parent.mkdir(parents=True, exist_ok=True)
        git("clone", "-q", "--bare", source_bare, remote)
        git("remote", "remove", "origin", cwd=remote, check=False)
        out = self.store / "outgoing"
        out.mkdir(parents=True, exist_ok=True)
        git("bundle", "create", out / f"{repo_id}.bundle", "HEAD", MAIN, cwd=source_bare)   # HEAD: чтобы clone вышел на main

    def _find(self, repo_id) -> Path:
        if self.inbox is None:
            raise SubmissionMissing("inbox не задан")
        found = [p for p in (self.inbox / f"{repo_id}.bundle", self.inbox / f"{repo_id}.zip") if p.is_file()]
        if not found:
            raise SubmissionMissing("файла сдачи нет")
        if len(found) > 1:
            raise SubmissionInvalid("в inbox и .bundle, и .zip — неоднозначно")
        return found[0]

    def fetch(self, repo_id, dest_bare):
        src = self._find(repo_id)
        dest_bare = fresh(dest_bare)
        if src.suffix == ".zip":
            if not self.deadline:
                raise ValueError("для zip-сдачи нужен deadline")
            sha = commit_from_zip(self.store / "bases" / f"{repo_id}.git", src, self.deadline, dest_bare)
        else:
            try:
                git("clone", "-q", "--bare", src, dest_bare)
            except GitError:
                raise SubmissionInvalid("bundle не читается") from None
            sha = main_sha(dest_bare)
        self._received[repo_id] = src
        return sha

    def archive(self, repo_id, sha, dest_bare, out_dir):
        src = self._received[repo_id]
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        dst = out_dir / f"{repo_id}{src.suffix}"
        shutil.copyfile(src, dst)
        return dst


# ---------------------------------------------------------------- github

def token_from_env() -> str:
    token = os.environ.get(TOKEN_ENV)
    if not token:
        raise ExternalDependencyError(EXTERNAL_MSG)
    return token


class GitHubApiError(RuntimeError):
    pass


class HttpGitHubApi:
    """Клиент API GitHub на `urllib`. `opener` (объект с `.open(request)`) внедряется; по умолчанию — настоящий."""

    def __init__(self, token=None, org=None, opener=None):
        self.token = token if token is not None else token_from_env()
        self.org = org
        self.opener = opener if opener is not None else urllib.request.build_opener()

    def _call(self, method, path, payload):
        req = urllib.request.Request(
            API_ROOT + path, data=json.dumps(payload).encode("utf-8"), method=method,
            headers={"Authorization": f"Bearer {self.token}", "Accept": "application/vnd.github+json",
                     "X-GitHub-Api-Version": API_VERSION, "Content-Type": "application/json"})
        try:
            resp = self.opener.open(req)
            try:
                return resp.status
            finally:
                getattr(resp, "close", lambda: None)()
        except urllib.error.HTTPError as exc:
            raise GitHubApiError(f"{method} {path}: HTTP {exc.code}") from None

    def create_repo(self, name):
        self._call("POST", f"/orgs/{self.org}/repos", {"name": name, "private": True})

    def add_collaborator(self, name, login):
        self._call("PUT", f"/repos/{self.org}/{name}/collaborators/{login}", {"permission": "push"})


class GitHubTransport:
    name = "git"

    def __init__(self, org, task_id=None, api=None, url_template=DEFAULT_URL_TEMPLATE, accounts=None):
        self.org, self.task_id, self.url_template = org, task_id, url_template
        self.accounts = dict(accounts) if accounts is not None else None
        self._api = api

    @property
    def api(self):
        """Клиент API создаётся лениво: для `fetch` токен не нужен (git авторизуется средствами git)."""
        if self._api is None:
            self._api = HttpGitHubApi(org=self.org)
        return self._api

    def describe(self) -> dict:
        return {"org": self.org, "url_template": self.url_template}

    def repo_name(self, repo_id):
        return f"{self.task_id}-{repo_id}"

    def _url(self, repo_id):
        return self.url_template.format(org=self.org, name=self.repo_name(repo_id))

    def create(self, repo_id, source_bare):
        if not self.task_id:
            raise ValueError("для github нужен task_id (имя репозитория <task_id>-<repo_id>)")
        name = self.repo_name(repo_id)
        self.api.create_repo(name)
        git("push", "-q", self._url(repo_id), f"refs/heads/{MAIN}:refs/heads/{MAIN}", cwd=source_bare)
        if self.accounts is not None:
            if repo_id not in self.accounts:
                raise ValueError(f"accounts.csv: нет строки для {repo_id}")
            self.api.add_collaborator(name, self.accounts[repo_id])

    def fetch(self, repo_id, dest_bare):
        dest_bare = fresh(dest_bare)
        try:
            git("clone", "-q", "--bare", self._url(repo_id), dest_bare)
        except GitError:
            raise SubmissionMissing("репозиторий не получен") from None
        return main_sha(dest_bare)

    def archive(self, repo_id, sha, dest_bare, out_dir):
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        dst = out_dir / f"{repo_id}.bundle"
        git("bundle", "create", dst, f"refs/heads/{MAIN}", cwd=dest_bare)
        return dst


_TRANSPORTS = {"manual": ManualTransport, "github": GitHubTransport}


def get_transport(name, **kw):
    """`manual` | `github`; лишние параметры отбрасываются; неизвестное имя → `ValueError`."""
    if name not in _TRANSPORTS:
        raise ValueError(f"неизвестный транспорт {name!r}; доступны {sorted(_TRANSPORTS)}")
    cls = _TRANSPORTS[name]
    names = cls.__init__.__code__.co_varnames[1:cls.__init__.__code__.co_argcount]
    return cls(**{k: v for k, v in kw.items() if k in names})
