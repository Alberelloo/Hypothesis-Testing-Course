"""Клиент админского API voice-defence V0 (P1-02, 5A-1: T5A.1, T5A.5, T5A.6).

Библиотека без встраивания в CLI (встраивание — 5A-2). Только stdlib:
``urllib``, ``json``. Токен JWT живёт в памяти клиента; пароль читается из
окружения только на время ``login()``. ``repr``/``str`` клиента и тексты
``VoiceError`` не содержат токен/JWT/пароль (F5A-I3).

V0 (smoke шага 0):
- ``POST /api/v1/admin/login`` (email/password) -> ``{"token": ...}``;
- admin-GET возвращают ``{"items": [...], "total": N}`` (пагинация <= 100);
- ``POST .../pipelines/{id}/links`` -> 201 ``{"links": [{id, url, status, expires_at}]}``,
  ``url`` относительный ``/i/<token>`` и только в этом ответе;
- ``POST .../links/{id}/revoke``; 409 — отозвать нельзя;
- ``GET /api/v1/admin/sessions?pipeline_id=...`` (фильтра link_id нет);
- ``GET /openapi.json`` — проба: есть ли ``external_ref`` (V1).

Повторы: только ``login`` и GET, до 3 повторов (всего 4 попытки) с паузами
1/2/4 с на сетевые ошибки и 5xx; 4xx не повторяются никогда.
``POST .../links`` — ровно одна попытка: сетевой сбой/таймаут = исход
неизвестен, ``VoiceError(kind="unknown")`` (D5A-4).
"""
from __future__ import annotations

import http.client
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from typing import Any, Callable, Mapping, Protocol

VOICE_NOT_CONFIGURED = "voice не настроен — ссылки не создаются"
V1_NOT_IMPLEMENTED_WARNING = (
    "сервис поддерживает V1, клиент V1 в этой версии не реализован"
)
USER_AGENT = "hypothesis-course/p1-02"
DEFAULT_TIMEOUT = 30
RETRY_DELAYS: tuple[float, ...] = (1.0, 2.0, 4.0)


class VoiceError(Exception):
    """Ошибка голосового сервиса: человеческий текст без секретов.

    ``code`` — машинный код; ``kind`` — псевдоним ``code`` (в спеке
    встречаются оба имени, напр. ``VoiceError(kind="unknown")``).
    """

    def __init__(
        self, code: str = "voice_error", message: str | None = None, *, kind: str | None = None
    ) -> None:
        if kind is not None:
            code = kind
        self.code = code
        self.kind = code
        self.message = message or code
        super().__init__(self.message)


class VoiceClient(Protocol):
    """Новый интерфейс 5A (Protocol; структурная типизация)."""

    def login(self) -> None: ...

    def list_models(self, kind: str) -> list[dict]: ...

    def create_model(self, kind: str, payload: dict) -> dict: ...

    def list_pipelines(self) -> list[dict]: ...

    def create_pipeline(self, payload: dict) -> dict: ...

    def create_link(
        self, pipeline_id: str, *, student_label: str, expires_at: datetime
    ) -> dict: ...

    def list_links(self, pipeline_id: str) -> list[dict]: ...

    def revoke_link(self, link_id: str) -> None: ...

    def list_sessions(self, pipeline_id: str) -> list[dict]: ...

    def get_session(self, session_id: str) -> dict: ...

    def probe_api_level(self) -> str: ...


_TOKEN_IN_LINK_RE = re.compile(r"/i/[A-Za-z0-9_\-.]{6,}")
_JWT_LIKE_RE = re.compile(
    "e" + r"yJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{4,}\.[A-Za-z0-9_\-]{4,}"
)


def _safe(text: object) -> str:
    """Убрать из текста ссылки-токены и JWT-подобные строки (F5A-I3)."""
    value = str(text)
    value = _TOKEN_IN_LINK_RE.sub("/i/***", value)
    value = _JWT_LIKE_RE.sub("***", value)
    return value


def _host_of(url: str) -> str:
    try:
        return urllib.parse.urlsplit(url).netloc or url
    except ValueError:
        return url


def _parse_json(raw: bytes) -> object:
    return json.loads(raw.decode("utf-8"))


def _service_error_detail(raw: bytes) -> str:
    """Только машинный код ошибки сервиса (без произвольного message).

    Текст ``message`` от сервера не эхо-выдаём: он может содержать чужие
    секреты (F5A-I3). Код — короткий идентификатор вида ``conflict``.
    """
    try:
        data = _parse_json(raw)
    except (UnicodeDecodeError, ValueError, TypeError):
        return ""
    if not isinstance(data, dict):
        return ""
    err = data.get("error")
    if isinstance(err, dict):
        code = err.get("code")
        if isinstance(code, str) and re.fullmatch(r"[A-Za-z0-9_.\-]{1,64}", code):
            return code
        return ""
    detail = data.get("detail")
    if isinstance(detail, str) and re.fullmatch(r"[A-Za-z0-9_.\- ]{1,64}", detail):
        return _safe(detail)[:400]
    return ""


class VoiceServiceClient:
    """REST-клиент voice-defence V0 (stdlib ``urllib``)."""

    def __init__(
        self,
        base_url: str,
        *,
        student_base_url: str | None = None,
        api_level: str = "auto",
        admin_user_env: str = "VOICE_ADMIN_USER",
        admin_password_env: str = "VOICE_ADMIN_PASSWORD",
        timeout: float = DEFAULT_TIMEOUT,
        sleep: Callable[[float], None] | None = None,
        env: Mapping[str, str] | None = None,
    ) -> None:
        if not isinstance(base_url, str) or not base_url.strip():
            raise VoiceError("voice_config", "не задан base_url голосового сервиса")
        self.base_url = base_url.strip().rstrip("/")
        self.student_base_url = (student_base_url or base_url).strip().rstrip("/")
        self.api_level = api_level
        self.admin_user_env = admin_user_env
        self.admin_password_env = admin_password_env
        self.timeout = float(timeout)
        self._sleep = sleep
        self._env = env
        self._token: str | None = None
        self._logged_in = False

    # --- безопасное представление -----------------------------------------
    def __repr__(self) -> str:
        return f"VoiceServiceClient(base_url={self.base_url!r})"

    def __str__(self) -> str:
        return self.__repr__()

    # --- окружение / логин --------------------------------------------------
    def _env_value(self, name: str) -> str | None:
        source: Mapping[str, str] = os.environ if self._env is None else self._env
        value = source.get(name)
        if isinstance(value, str) and value.strip():
            return value
        return None

    def _pause(self, delay: float) -> None:
        if self._sleep is not None:
            self._sleep(delay)
        else:
            time.sleep(delay)

    def login(self) -> None:
        """Ленивый вход: ``POST /api/v1/admin/login`` -> Bearer-токен в памяти."""
        if self._token:
            return
        user = self._env_value(self.admin_user_env)
        password = self._env_value(self.admin_password_env)
        if not user or password is None:
            raise VoiceError(
                "voice_auth",
                f"не заданы переменные {self.admin_user_env} и {self.admin_password_env} "
                "для входа в голосовой сервис",
            )
        data = self._call(
            "POST",
            "/api/v1/admin/login",
            payload={"email": user, "password": password},
            auth=False,
            retry=True,
            login=True,
        )
        if not isinstance(data, dict):
            raise VoiceError("voice_auth", "голосовой сервис вернул неожиданный ответ на login")
        token = data.get("token") or data.get("access_token")
        if not isinstance(token, str) or not token:
            raise VoiceError("voice_auth", "голосовой сервис не вернул токен на login")
        self._token = token
        self._logged_in = True

    # --- низкий уровень ------------------------------------------------------
    def _call(
        self,
        method: str,
        path: str,
        *,
        payload: dict | None = None,
        query: Mapping[str, Any] | None = None,
        auth: bool = True,
        retry: bool = False,
        login: bool = False,
    ) -> Any:
        """Запрос JSON; повторы — только когда ``retry=True`` (login и GET)."""
        if auth and not self._token:
            self.login()

        url = self.base_url + path
        if query:
            encoded = urllib.parse.urlencode(
                {key: value for key, value in query.items() if value is not None}
            )
            if encoded:
                url += "?" + encoded
        body = None
        if payload is not None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")

        headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
        if body is not None:
            headers["Content-Type"] = "application/json"
        if auth and self._token:
            headers["Authorization"] = f"Bearer {self._token}"

        attempts = 1 + len(RETRY_DELAYS) if retry else 1
        host = _host_of(self.base_url)
        for attempt in range(attempts):
            try:
                request = urllib.request.Request(
                    url, data=body, headers=headers, method=method
                )
                try:
                    with urllib.request.urlopen(request, timeout=self.timeout) as response:
                        status = getattr(response, "status", None)
                        if not isinstance(status, int):
                            status = response.getcode()
                        raw = response.read()
                except urllib.error.HTTPError as exc:
                    status = int(exc.code)
                    try:
                        raw = exc.read()
                    finally:
                        exc.close()
            except (
                urllib.error.URLError,
                TimeoutError,
                ConnectionError,
                OSError,
                http.client.HTTPException,
            ):
                if attempt + 1 < attempts:
                    self._pause(RETRY_DELAYS[attempt])
                    continue
                if login:
                    raise VoiceError(
                        "voice_auth",
                        _safe(
                            "не удалось войти в голосовой сервис: "
                            f"нет связи с {host}"
                        ),
                    ) from None
                if method == "GET":
                    raise VoiceError(
                        "voice_network",
                        _safe(f"сервис голосовой защиты недоступен ({host})"),
                    ) from None
                raise VoiceError(
                    "unknown",
                    _safe(
                        f"исход неизвестен: {method} {path} не получил ответа "
                        f"от сервиса ({host})"
                    ),
                ) from None

            if 200 <= int(status) < 300:
                if body is None and not raw:
                    return None
                try:
                    return _parse_json(raw)
                except (UnicodeDecodeError, ValueError):
                    raise VoiceError(
                        "voice_response",
                        f"голосовой сервис вернул не JSON на {method} {path}",
                    ) from None

            if 500 <= int(status) < 600 and attempt + 1 < attempts:
                self._pause(RETRY_DELAYS[attempt])
                continue

            detail = _service_error_detail(raw)
            suffix = f": {detail}" if detail else ""
            if login:
                raise VoiceError(
                    "voice_auth",
                    _safe(
                        "не удалось войти в голосовой сервис: "
                        f"HTTP {status}{suffix}; проверьте {self.admin_user_env} и "
                        f"{self.admin_password_env}"
                    ),
                )
            if int(status) == 409 and path.endswith("/revoke"):
                raise VoiceError(
                    "voice_revoke_conflict",
                    _safe(f"ссылку нельзя отозвать (HTTP 409){suffix}"),
                )
            if int(status) == 401:
                self._token = None
                raise VoiceError(
                    "voice_auth",
                    _safe(f"токен голосового сервиса не принят (HTTP 401){suffix}"),
                )
            raise VoiceError(
                "voice_http",
                _safe(f"голосовой сервис ответил HTTP {status} на {method} {path}{suffix}"),
           )

        raise VoiceError("voice_error", "недостижимо")  # pragma: no cover

    def _paginate(
        self, path: str, *, extra_query: Mapping[str, Any] | None = None
    ) -> list[dict]:
        """GET-список ``{items, total}`` страницами по 100 (V0 лимит 100)."""
        items: list[dict] = []
        offset = 0
        for _ in range(10_000):
            query: dict[str, Any] = {"limit": 100, "offset": offset}
            if extra_query:
                query.update(extra_query)
            data = self._call("GET", path, query=query, retry=True)
            page: Any = None
            total: Any = None
            if isinstance(data, dict):
                page = data.get("items")
                total = data.get("total")
            if not isinstance(page, list):
                raise VoiceError(
                    "voice_response", f"голосовой сервис вернул не список на GET {path}"
                )
            items.extend(item for item in page if isinstance(item, dict))
            offset += len(page)
            if not page:
                break
            if isinstance(total, int):
                if offset >= total:
                    break
            elif len(page) < 100:
                break
        return items

    # --- модели / пайплайны ------------------------------------------------
    @staticmethod
    def _models_path(kind: str) -> str:
        if kind == "dialog":
            return "/api/v1/admin/dialog-models"
        if kind == "verifier":
            return "/api/v1/admin/verifier-models"
        raise VoiceError("voice_usage", f"неизвестный вид модели: {kind!r}")

    def list_models(self, kind: str) -> list[dict]:
        items = self._paginate(self._models_path(kind))
        return [
            {"id": item.get("id"), "name": item.get("name")}
            for item in items
            if item.get("id") is not None and item.get("name") is not None
        ]

    def create_model(self, kind: str, payload: dict) -> dict:
        data = self._call("POST", self._models_path(kind), payload=payload)
        if not isinstance(data, dict) or not data.get("id"):
            raise VoiceError("voice_response", "сервис не вернул id созданной модели")
        return {"id": data["id"], "name": data.get("name", payload.get("name"))}

    def list_pipelines(self) -> list[dict]:
        items = self._paginate("/api/v1/admin/pipelines")
        return [
            {"id": item.get("id"), "name": item.get("name")}
            for item in items
            if item.get("id") is not None and item.get("name") is not None
        ]

    def create_pipeline(self, payload: dict) -> dict:
        data = self._call("POST", "/api/v1/admin/pipelines", payload=payload)
        if not isinstance(data, dict) or not data.get("id"):
            raise VoiceError("voice_response", "сервис не вернул id созданного пайплайна")
        return {"id": data["id"], "name": data.get("name", payload.get("name"))}

    # --- ссылки --------------------------------------------------------------
    def create_link(
        self, pipeline_id: str, *, student_label: str, expires_at: datetime
    ) -> dict:
        """Создать одну ссылку. Ровно одна попытка (V0 не идемпотентен)."""
        if isinstance(expires_at, datetime):
            expires = expires_at.isoformat()
        else:
            expires = str(expires_at)
        body = {
            "count": 1,
            "student_labels": [student_label],
            "expires_at": expires,
        }
        data = self._call(
            "POST",
            f"/api/v1/admin/pipelines/{pipeline_id}/links",
            payload=body,
            retry=False,
        )
        links = data.get("links") if isinstance(data, dict) else None
        if not isinstance(links, list) or not links or not isinstance(links[0], dict):
            raise VoiceError("voice_response", "сервис не вернул ссылку")
        item = links[0]
        url = item.get("url")
        if not isinstance(url, str) or not url:
            raise VoiceError("voice_response", "сервис не вернул url ссылки")
        if url.startswith("/"):
            url = self.student_base_url + url
        return {
            "id": item.get("id"),
            "url": url,
            "status": item.get("status"),
            "expires_at": item.get("expires_at"),
        }

    def list_links(self, pipeline_id: str) -> list[dict]:
        return self._paginate(f"/api/v1/admin/pipelines/{pipeline_id}/links")

    def revoke_link(self, link_id: str) -> None:
        self._call("POST", f"/api/v1/admin/links/{link_id}/revoke", retry=False)
        return None

    def list_sessions(self, pipeline_id: str) -> list[dict]:
        return self._paginate(
            "/api/v1/admin/sessions", extra_query={"pipeline_id": pipeline_id}
        )

    def get_session(self, session_id: str) -> dict:
        data = self._call("GET", f"/api/v1/admin/sessions/{session_id}", retry=True)
        if not isinstance(data, dict):
            raise VoiceError("voice_response", "сервис не вернул сессию")
        return data

    # --- проба V1 -------------------------------------------------------------
    def probe_api_level(self) -> str:
        """``GET /openapi.json``: есть ли ``external_ref`` (V1) -> ``"v1"``/``"v0"``."""
        data = self._call("GET", "/openapi.json", auth=False, retry=True)

        def _has_external_ref(value: object) -> bool:
            if isinstance(value, dict):
                if "external_ref" in value:
                    return True
                return any(_has_external_ref(child) for child in value.values())
            if isinstance(value, list):
                return any(_has_external_ref(child) for child in value)
            return False

        return "v1" if _has_external_ref(data) else "v0"


class NoVoiceClient:
    """Ничего не создаёт; печатает строку-заглушку один раз за экземпляр (запуск).

    Методы фазы 4 (``create_ticket_link``/``create_case_link``) сохранены
    без изменений: их вызывает ``generate_and_publish.py`` до встраивания 5A-2.
    Методы нового Protocol есть, но при отсутствии ``[voice]`` не вызываются;
    на случай вызова — ``VoiceError("voice_not_configured")``.
    """

    def __init__(self) -> None:
        self._printed = False

    def _notify(self) -> None:
        if not self._printed:
            print(VOICE_NOT_CONFIGURED)
            self._printed = True

    def create_ticket_link(
        self, *, student_label: str, expires_at: datetime
    ) -> tuple[str, str] | None:
        self._notify()
        return None

    def create_case_link(
        self, *, student_label: str, expires_at: datetime
    ) -> tuple[str, str] | None:
        self._notify()
        return None

    # --- новый Protocol (5A) ------------------------------------------------
    def _not_configured(self) -> None:
        raise VoiceError("voice_not_configured", VOICE_NOT_CONFIGURED)

    def login(self) -> None:
        self._not_configured()

    def list_models(self, kind: str) -> list[dict]:
        self._not_configured()
        return []

    def create_model(self, kind: str, payload: dict) -> dict:
        self._not_configured()
        return {}

    def list_pipelines(self) -> list[dict]:
        self._not_configured()
        return []

    def create_pipeline(self, payload: dict) -> dict:
        self._not_configured()
        return {}

    def create_link(
        self, pipeline_id: str, *, student_label: str, expires_at: datetime
    ) -> dict:
        self._not_configured()
        return {}

    def list_links(self, pipeline_id: str) -> list[dict]:
        self._not_configured()
        return []

    def revoke_link(self, link_id: str) -> None:
        self._not_configured()

    def list_sessions(self, pipeline_id: str) -> list[dict]:
        self._not_configured()
        return []

    def get_session(self, session_id: str) -> dict:
        self._not_configured()
        return {}

    def probe_api_level(self) -> str:
        self._not_configured()
        return "v0"


def build_voice_client(config) -> VoiceClient:
    """Клиент по конфигу курса: нет ``[voice]`` -> ``NoVoiceClient`` (D5A-12).

    Принимает ``CourseConfig`` (с полем ``voice``) или ``VoiceConfig``.
    Секреты не читаются здесь: только имена переменных окружения.
    """
    voice = getattr(config, "voice", None)
    if voice is None and hasattr(config, "base_url"):
        voice = config
    if voice is None:
        return NoVoiceClient()
    return VoiceServiceClient(
        voice.base_url,
        student_base_url=voice.student_base_url,
        api_level=voice.api_level,
        admin_user_env=voice.admin_user_env,
        admin_password_env=voice.admin_password_env,
    )


__all__ = [
    "DEFAULT_TIMEOUT",
    "NoVoiceClient",
    "RETRY_DELAYS",
    "USER_AGENT",
    "V1_NOT_IMPLEMENTED_WARNING",
    "VOICE_NOT_CONFIGURED",
    "VoiceClient",
    "VoiceError",
    "VoiceServiceClient",
    "build_voice_client",
]
