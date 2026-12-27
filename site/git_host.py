"""Адаптер хоста git-репозиториев курса (P1-02, фаза 6A).

T6A.1, T6A.4; F6A-I6. Только stdlib. Сеть — один GET видимости GitHub;
токен передаётся только в заголовке ``Authorization`` и не попадает ни в URL,
ни в сообщения об ошибках (``redact``).

Модуль — библиотека: встраивание вызовов в CLI — волна 4.
"""
from __future__ import annotations

import http.client
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Callable, Mapping

__all__ = ["Host", "HostError", "detect", "visibility", "token_from_env", "redact"]


@dataclass(frozen=True)
class Host:
    """Разобранный адрес репозитория.

    ``kind`` — ``"github"`` | ``"gitlab"`` | ``"local"``. Для локального пути
    (в т. ч. ``file://``) ``host``/``owner``/``repo``/``api_base`` — ``None``:
    видимость неизвестна. Для GitHub/GitLab ``api_base`` — база REST API.
    """

    kind: str
    host: str | None = None
    owner: str | None = None
    repo: str | None = None
    api_base: str | None = None


class HostError(Exception):
    """Ошибка адаптера хоста — одна человеческая строка (T6A.4).

    ``code`` — машинный код (``unsupported_host``, ``invalid_url``,
    ``unauthorized``, ``forbidden``, ``not_found``, ``network``,
    ``bad_response``), ``message`` — текст для консоли без traceback.
    """

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


# Хост → (kind, api_base). Только github.com и gitlab.com (6A; 6B — отдельно).
_KNOWN_HOSTS: dict[str, tuple[str, str]] = {
    "github.com": ("github", "https://api.github.com"),
    "gitlab.com": ("gitlab", "https://gitlab.com/api/v4"),
}

# scp-подобная форма: [user@]host:path. Путь Windows ("C:\\...") не матчится:
# без user требуется точка в хосте (см. detect).
_SCP_RE = re.compile(
    r"^(?:(?P<user>[^@\s/:]+)@)?(?P<host>[A-Za-z0-9][A-Za-z0-9.-]*):(?P<path>.+)$"
)

_INVALID_URL = "не удалось разобрать URL репозитория"


def _parse_owner_repo(path: str, kind: str) -> tuple[str, str]:
    """``owner/repo`` из пути URL; у GitHub ровно два сегмента, у GitLab — ≥ 2."""
    parts = [part for part in path.split("/") if part]
    if len(parts) < 2 or (kind == "github" and len(parts) != 2):
        raise HostError("invalid_url", _INVALID_URL)
    repo = parts[-1]
    if repo.endswith(".git"):
        repo = repo[:-4]
    owner = "/".join(parts[:-1])
    if not repo or not owner:
        raise HostError("invalid_url", _INVALID_URL)
    return owner, repo


def _host_for(hostname: str) -> Host:
    """Host для известного хоста; иначе ``HostError("unsupported_host")``."""
    hostname = hostname.lower()
    known = _KNOWN_HOSTS.get(hostname)
    if known is None:
        raise HostError("unsupported_host", f"хост не поддерживается: {hostname}")
    kind, api_base = known
    return Host(kind=kind, host=hostname, api_base=api_base)


def detect(url: str) -> Host:
    """Разобрать адрес репозитория (T6A.1).

    Понимает ``https://github.com/<owner>/<repo>[.git]``,
    ``git@github.com:<owner>/<repo>[.git]`` (и ssh://), аналоги gitlab.com,
    локальный путь (в т. ч. ``file://``). Неизвестный хост, включая GitHub
    Enterprise, — ``HostError("unsupported_host", "хост не поддерживается: <host>")``.
    """
    if not isinstance(url, str) or not url.strip():
        raise HostError("invalid_url", _INVALID_URL)
    raw = url.strip()

    # Явная схема. file:// — локальный путь, не хост.
    if "://" in raw:
        parsed = urllib.parse.urlsplit(raw)
        if parsed.scheme.lower() == "file":
            return Host(kind="local")
        hostname = (parsed.hostname or "").lower()
        if not hostname:
            raise HostError("invalid_url", _INVALID_URL)
        host = _host_for(hostname)
        owner, repo = _parse_owner_repo(parsed.path, host.kind)
        return Host(
            kind=host.kind,
            host=host.host,
            owner=owner,
            repo=repo,
            api_base=host.api_base,
        )

    match = _SCP_RE.match(raw)
    if match:
        hostname = match.group("host").lower()
        # "C:\..." / "C:/..." — буква диска, а не scp-хост.
        is_drive_letter = len(hostname) == 1 and not match.group("user")
        if not is_drive_letter and (match.group("user") or "." in hostname):
            host = _host_for(hostname)
            owner, repo = _parse_owner_repo(match.group("path"), host.kind)
            return Host(
                kind=host.kind,
                host=host.host,
                owner=owner,
                repo=repo,
                api_base=host.api_base,
            )

    # Всё остальное — локальный путь (относительный, абсолютный, UNC).
    return Host(kind="local")


# Транспорт: callable(method, url, headers, timeout) -> (status: int, body: bytes).
Transport = Callable[[str, str, Mapping[str, str], float], tuple[int, bytes]]


def _urllib_transport(
    method: str, url: str, headers: Mapping[str, str], timeout: float
) -> tuple[int, bytes]:
    """Транспорт по умолчанию: urllib.request; HTTP-статусы — без исключений."""
    request = urllib.request.Request(url, headers=dict(headers), method=method)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return int(response.status), response.read()
    except urllib.error.HTTPError as exc:  # 401/403/404 и прочие коды
        try:
            body = exc.read()
        except Exception:  # noqa: BLE001 - тело ошибки не обязательно
            body = b""
        return int(exc.code), body


def redact(text: str, *tokens: str | None) -> str:
    """Заменить каждое вхождение каждого токена на ``***`` (F6A-I6).

    Пустые/``None`` токены игнорируются; длинные заменяются раньше коротких,
    чтобы подстрока токена не оставила его хвост.
    """
    result = str(text)
    unique = {token for token in tokens if isinstance(token, str) and token}
    for token in sorted(unique, key=len, reverse=True):
        result = result.replace(token, "***")
    return result


def token_from_env(kind: str, env: Mapping[str, str] | None = None) -> str | None:
    """Токен хоста из окружения: github → ``COURSE_GITHUB_TOKEN``, gitlab → ``COURSE_GITLAB_TOKEN``."""
    name = {
        "github": "COURSE_GITHUB_TOKEN",
        "gitlab": "COURSE_GITLAB_TOKEN",
    }.get(kind)
    if name is None:
        return None
    source = os.environ if env is None else env
    value = source.get(name)
    if not isinstance(value, str):
        return None
    value = value.strip()
    return value or None


def visibility(
    url: str,
    *,
    token: str | None = None,
    transport: Transport | None = None,
    timeout: float = 10,
) -> str | None:
    """Видимость репозитория по URL: ``private`` | ``internal`` | ``public`` | ``None``.

    GitHub — ``GET https://api.github.com/repos/{owner}/{repo}`` с токеном
    только в заголовке ``Authorization: Bearer``; ответ — поле ``visibility``.
    GitLab — ``NotImplementedError`` (фаза 6B). Локальный путь — ``None``
    (видимость неизвестна, решает вызывающий). Ошибки — ``HostError`` с одной
    строкой из T6A.4, токен в тексте отредактирован.
    """
    host = detect(url)
    if host.kind == "local":
        return None
    if host.kind == "gitlab":
        raise NotImplementedError("GitLab-адаптер — фаза 6B (В-12)")

    headers: dict[str, str] = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "Hypothesis-Testing-Course-course-tools",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    api_url = (
        f"{host.api_base}/repos/"
        f"{urllib.parse.quote(host.owner or '', safe='')}/"
        f"{urllib.parse.quote(host.repo or '', safe='')}"
    )
    call = transport or _urllib_transport
    try:
        status, body = call("GET", api_url, headers, timeout)
    except HostError:
        raise
    except (OSError, http.client.HTTPException):
        # URLError, ConnectionError, TimeoutError, socket.timeout — всё OSError;
        # оборванный HTTP-ответ — HTTPException. Оба случая — «нет связи с хостом».
        raise HostError("network", redact(f"нет связи с {host.host}", token)) from None

    def _error(code: str, message: str) -> HostError:
        return HostError(code, redact(message, token))

    if status == 401:
        raise _error("unauthorized", "токен не задан или истёк: задайте COURSE_GITHUB_TOKEN")
    if status == 403:
        raise _error("forbidden", f"нет прав на запись в {host.owner}/{host.repo}")
    if status == 404:
        raise _error("not_found", "репозиторий не найден или нет доступа")
    if status != 200:
        raise _error("bad_response", f"неизвестный ответ {host.host}")

    try:
        if isinstance(body, str):
            body = body.encode("utf-8")
        payload = json.loads(bytes(body).decode("utf-8"))
    except (TypeError, ValueError):
        raise _error("bad_response", f"неизвестный ответ {host.host}") from None
    value = payload.get("visibility") if isinstance(payload, dict) else None
    if value not in ("private", "internal", "public"):
        raise _error("bad_response", f"неизвестный ответ {host.host}")
    return value
