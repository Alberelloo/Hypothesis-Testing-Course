"""Общие тестовые двойники voice-defence V0 (P1-02, 5A-1).

- ``FakeVoiceClient`` — in-memory клиент того же Protocol (для 5A-1 и 5A-2).
- ``StubVoiceServer`` — локальный ``http.server`` в потоке на ``127.0.0.1:0``:
  stateful-заглушка V0 API по фикстурам контракта, пишет тела запросов.

Без сети за пределами loopback. Токены-заглушки вида ``TESTTOKEN…``.
"""
from __future__ import annotations

import importlib.util
import json
import sys
import threading
import urllib.parse
from collections import Counter
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
if str(SITE) not in sys.path:
    sys.path.insert(0, str(SITE))


def load_site_module(name: str):
    """Загрузить ``site/<name>.py`` как модуль с каноническим именем."""
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, SITE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


VC = load_site_module("voice_client")
VP = load_site_module("voice_pipelines")


def _iso(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.isoformat()
    return str(value)


class FakeVoiceClient:
    """In-memory ``VoiceClient`` V0: те же методы, счётчики, режимы отказа.

    Поля для тестов:
    - ``calls`` — список имён методов; ``counts`` — Counter по именам;
      ``posts`` (и ``post_calls``) — счётчик/список POST-вызовов
      (create_model/create_pipeline/create_link/revoke_link);
    - ``dialog_models``, ``verifier_models``, ``pipelines``, ``links`` —
      состояние (id → dict); ``sessions`` — список сессий;
    - ``fail_connection`` (``True`` → каждый вызов бросает ``ConnectionError``);
    - ``link_errors`` — {номер вызова create_link (1-based): "timeout" | "500"};
      ``timeout`` → ``VoiceError(kind="unknown")`` после одного вызова,
      ``500`` → ``VoiceError(kind="voice_http")``;
    - ``revoke_conflict`` — True → revoke отвечает 409;
    - ``v1_supported`` — probe_api_level() → "v1".
    """

    def __init__(self, *, student_base_url: str = "https://voice.example") -> None:
        self.student_base_url = student_base_url.rstrip("/")
        self.calls: list[str] = []
        self.counts: Counter[str] = Counter()
        self.posts = 0
        self.post_calls: list[str] = []
        self.dialog_models: dict[str, dict] = {}
        self.verifier_models: dict[str, dict] = {}
        self.pipelines: dict[str, dict] = {}
        self.links: dict[str, dict] = {}
        self.sessions: list[dict] = []
        self.fail_connection = False
        self.link_errors: dict[int, str] = {}
        self.revoke_conflict = False
        self.v1_supported = False
        self.login_error: BaseException | None = None
        self._seq = 0
        self._link_call_seq = 0
        self._link_create_seq = 0
        self._logged_in = False

    # --- служебное ----------------------------------------------------------
    def _next_id(self, prefix: str) -> str:
        self._seq += 1
        return f"{prefix}-{self._seq:04d}"

    def _record(self, method: str, *, post: bool = False) -> None:
        self.calls.append(method)
        self.counts[method] += 1
        if post:
            self.posts += 1
            self.post_calls.append(method)
        if self.fail_connection:
            raise ConnectionError("fake voice: нет связи")

    def _models(self, kind: str) -> dict[str, dict]:
        if kind == "dialog":
            return self.dialog_models
        if kind == "verifier":
            return self.verifier_models
        raise VC.VoiceError("voice_usage", f"неизвестный вид модели: {kind!r}")

    # --- Protocol ------------------------------------------------------------
    def login(self) -> None:
        self._record("login")
        if self.login_error is not None:
            raise self.login_error
        self._logged_in = True

    def list_models(self, kind: str) -> list[dict]:
        self._record("list_models")
        return [
            {"id": item["id"], "name": item["name"]}
            for item in self._models(kind).values()
        ]

    def create_model(self, kind: str, payload: dict) -> dict:
        self._record("create_model", post=True)
        store = self._models(kind)
        name = str(payload.get("name") or "")
        if not name:
            raise VC.VoiceError("voice_payload", "create_model: нет name")
        existing = next(
            (item for item in store.values() if item.get("name") == name), None
        )
        if existing is not None:
            return {"id": existing["id"], "name": existing["name"]}
        item_id = self._next_id(kind + "-model")
        store[item_id] = {"id": item_id, **dict(payload)}
        return {"id": item_id, "name": name}

    def list_pipelines(self) -> list[dict]:
        self._record("list_pipelines")
        return [
            {"id": item["id"], "name": item["name"]}
            for item in self.pipelines.values()
        ]

    def create_pipeline(self, payload: dict) -> dict:
        self._record("create_pipeline", post=True)
        name = str(payload.get("name") or "")
        if not name:
            raise VC.VoiceError("voice_payload", "create_pipeline: нет name")
        existing = next(
            (item for item in self.pipelines.values() if item.get("name") == name),
            None,
        )
        if existing is not None:
            return {"id": existing["id"], "name": existing["name"]}
        item_id = self._next_id("pipeline")
        stored = dict(payload)
        stored.setdefault("status", "draft")
        self.pipelines[item_id] = {"id": item_id, **stored}
        return {"id": item_id, "name": name}

    def create_link(
        self, pipeline_id: str, *, student_label: str, expires_at: datetime
    ) -> dict:
        self._link_call_seq += 1
        self._record("create_link", post=True)
        if pipeline_id not in self.pipelines:
            raise VC.VoiceError("voice_http", "fake voice: pipeline not found")
        error = self.link_errors.get(self._link_call_seq)
        if error == "timeout":
            raise VC.VoiceError(
                "unknown", "fake voice: таймаут ответа на создание ссылки"
            )
        if error == "500":
            raise VC.VoiceError("voice_http", "fake voice: HTTP 500 на создании ссылки")
        self._link_create_seq += 1
        item_id = self._next_id("link")
        token = f"TESTTOKENLINK{self._link_create_seq:04d}"
        expires = _iso(expires_at)
        item = {
            "id": item_id,
            "pipeline_id": pipeline_id,
            "student_label": student_label,
            "status": "created",
            "expires_at": expires,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "url": f"{self.student_base_url}/i/{token}",
        }
        self.links[item_id] = item
        return {
            "id": item_id,
            "url": item["url"],
            "status": item["status"],
            "expires_at": item["expires_at"],
        }

    def list_links(self, pipeline_id: str) -> list[dict]:
        self._record("list_links")
        return [
            {key: value for key, value in item.items() if key != "url"}
            for item in self.links.values()
            if item.get("pipeline_id") == pipeline_id
        ]

    def revoke_link(self, link_id: str) -> None:
        self._record("revoke_link", post=True)
        if self.revoke_conflict:
            raise VC.VoiceError(
                "voice_revoke_conflict", "fake voice: HTTP 409 — отзыв невозможен"
            )
        link = self.links.get(link_id)
        if link is None:
            raise VC.VoiceError("voice_http", "fake voice: link not found")
        if link.get("status") not in ("created", "opened"):
            raise VC.VoiceError(
                "voice_revoke_conflict",
                f"fake voice: HTTP 409 — статус {link.get('status')}",
            )
        link["status"] = "revoked"
        return None

    def list_sessions(self, pipeline_id: str) -> list[dict]:
        self._record("list_sessions")
        return [
            item for item in self.sessions if item.get("pipeline_id") == pipeline_id
        ]

    def get_session(self, session_id: str) -> dict:
        self._record("get_session")
        for item in self.sessions:
            if item.get("id") == session_id:
                return item
        raise VC.VoiceError("voice_http", "fake voice: session not found")

    def probe_api_level(self) -> str:
        self._record("probe_api_level")
        return "v1" if self.v1_supported else "v0"

    # --- удобства для тестов -------------------------------------------------
    def add_session(
        self,
        pipeline_id: str,
        link_id: str,
        *,
        status: str = "completed",
        assessment: dict | None = None,
        session_id: str | None = None,
    ) -> dict:
        item = {
            "id": session_id or self._next_id("session"),
            "pipeline_id": pipeline_id,
            "link_id": link_id,
            "status": status,
            "assessment": assessment,
        }
        self.sessions.append(item)
        return item

    def set_link_status(self, link_id: str, status: str) -> None:
        self.links[link_id]["status"] = status

    def link_by_label(self, label: str) -> list[dict]:
        return [item for item in self.links.values() if item.get("student_label") == label]


# ---------------------------------------------------------------------------
# StubVoiceServer
# ---------------------------------------------------------------------------


def _error_envelope(code: str, message: str) -> dict:
    return {"error": {"code": code, "message": message}}


class StubVoiceServer:
    """Stateful HTTP-заглушка V0 на ``127.0.0.1:0`` (поток, без внешней сети).

    Атрибуты:
    - ``requests`` — список записанных запросов:
      ``{method, path, query, headers (lower-case keys), body (bytes), json}``;
    - ``dialog_models``/``verifier_models``/``pipelines``/``links``/``sessions`` —
      состояние; ``ui``-заглушки для сессий добавляются через ``add_session``;
    - ``v1_supported`` — ``GET /openapi.json`` содержит ``external_ref``;
    - ``fail_next(method, path_contains, status=500)`` — следующий подходящий
      запрос вернёт ошибку ``status`` (очередь расходуется по одному);
    - ``link_failures`` — {номер create_link: status} (напр. {2: 500});
    - ``revoke_conflict`` — True → любой revoke отвечает 409.
    """

    def __init__(
        self,
        *,
        v1_supported: bool = False,
        token: str = "TESTTOKENSTUBADMIN",
        student_base_url: str | None = None,
    ) -> None:
        self.v1_supported = v1_supported
        self.token = token
        self.requests: list[dict] = []
        self.dialog_models: dict[str, dict] = {}
        self.verifier_models: dict[str, dict] = {}
        self.pipelines: dict[str, dict] = {}
        self.links: dict[str, dict] = {}
        self.sessions: list[dict] = []
        self.revoke_conflict = False
        self.link_failures: dict[int, int] = {}
        self._failures: list[tuple[str, str, int]] = []
        self._seq = 0
        self._link_call_seq = 0
        self._link_create_seq = 0
        self.student_base_url = (student_base_url or "").rstrip("/")
        self._server: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None
        self._started_port: int | None = None

    # --- состояние -----------------------------------------------------------
    def _next_id(self, prefix: str) -> str:
        self._seq += 1
        return f"00000000-0000-4000-8000-{self._seq:012d}"

    def add_session(
        self,
        pipeline_id: str,
        link_id: str,
        *,
        status: str = "completed",
        assessment: dict | None = None,
        session_id: str | None = None,
    ) -> dict:
        item = {
            "id": session_id or self._next_id("session"),
            "pipeline_id": pipeline_id,
            "link_id": link_id,
            "student_label": "",
            "status": status,
            "assessment": assessment,
        }
        self.sessions.append(item)
        return item

    def fail_next(self, method: str, path_contains: str, status: int = 500) -> None:
        self._failures.append((method.upper(), path_contains, int(status)))

    def _pop_failure(self, method: str, path: str) -> int | None:
        for index, (wanted_method, contains, status) in enumerate(self._failures):
            if wanted_method == method.upper() and contains in path:
                self._failures.pop(index)
                return status
        return None

    # --- жизненный цикл -------------------------------------------------------
    @property
    def base_url(self) -> str:
        if self._server is None or self._started_port is None:
            raise RuntimeError("StubVoiceServer не запущен")
        host, port = self._server.server_address[:2]
        return f"http://{host}:{port}"

    def start(self) -> "StubVoiceServer":
        if self._server is not None:
            return self
        owner = self

        class Handler(BaseHTTPRequestHandler):
            server_version = "StubVoiceV0/1.0"

            def log_message(self, format, *args):  # noqa: A002 - API http.server
                return

            # --- helpers ---------------------------------------------------
            def _send(self, status: int, payload: object | None) -> None:
                data = (
                    b""
                    if payload is None
                    else json.dumps(payload, ensure_ascii=False).encode("utf-8")
                )
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                if data:
                    self.wfile.write(data)

            def _read_body(self) -> tuple[bytes, Any]:
                length = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(length) if length else b""
                parsed: Any = None
                if raw:
                    try:
                        parsed = json.loads(raw.decode("utf-8"))
                    except (UnicodeDecodeError, ValueError):
                        parsed = None
                return raw, parsed

            def _record(self, method: str, raw: bytes, parsed: Any) -> dict:
                parsed_url = urllib.parse.urlsplit(self.path)
                entry = {
                    "method": method,
                    "path": parsed_url.path,
                    "query": urllib.parse.parse_qs(parsed_url.query),
                    "headers": {key.lower(): value for key, value in self.headers.items()},
                    "body": raw,
                    "json": parsed,
                }
                owner.requests.append(entry)
                return entry

            def _authorized(self) -> bool:
                return self.headers.get("Authorization") == f"Bearer {owner.token}"

            def _unauthorized(self) -> None:
                self._send(
                    401,
                    _error_envelope(
                        "unauthorized", "Missing or invalid Authorization header"
                    ),
                )

            def _paginate(self, items: list[dict]) -> dict:
                parsed_url = urllib.parse.urlsplit(self.path)
                query = urllib.parse.parse_qs(parsed_url.query)
                try:
                    limit = int((query.get("limit") or ["20"])[0])
                except ValueError:
                    limit = 20
                try:
                    offset = int((query.get("offset") or ["0"])[0])
                except ValueError:
                    offset = 0
                limit = max(1, min(limit, 100))
                offset = max(0, offset)
                return {
                    "items": items[offset : offset + limit],
                    "total": len(items),
                }

            # --- routes ------------------------------------------------------
            def do_GET(self):  # noqa: N802
                self._dispatch("GET")

            def do_POST(self):  # noqa: N802
                self._dispatch("POST")

            def _dispatch(self, method: str) -> None:
                parsed_url = urllib.parse.urlsplit(self.path)
                path = parsed_url.path
                raw, parsed = self._read_body() if method == "POST" else (b"", None)
                self._record(method, raw, parsed)
                failure = owner._pop_failure(method, path)
                if failure is not None:
                    self._send(
                        failure,
                        _error_envelope("stub_failure", f"stub failure {failure}"),
                    )
                    return

                if method == "POST" and path == "/api/v1/admin/login":
                    if isinstance(parsed, dict) and parsed.get("email") and parsed.get("password"):
                        self._send(200, {"token": owner.token})
                    else:
                        self._send(
                            401, _error_envelope("unauthorized", "Invalid credentials")
                        )
                    return

                if method == "GET" and path == "/openapi.json":
                    self._send(200, owner._openapi())
                    return

                if not self._authorized():
                    self._unauthorized()
                    return

                segments = [part for part in path.split("/") if part]
                # /api/v1/admin/<collection>[/<id>[/<sub>]]
                if not (
                    len(segments) >= 4
                    and segments[:3] == ["api", "v1", "admin"]
                ):
                    self._send(404, {"detail": "Not Found"})
                    return
                collection = segments[3]
                rest = segments[4:]

                if collection in ("dialog-models", "verifier-models"):
                    store = (
                        owner.dialog_models
                        if collection == "dialog-models"
                        else owner.verifier_models
                    )
                    self._models(method, rest, store)
                    return
                if collection == "pipelines":
                    self._pipelines(method, rest, parsed)
                    return
                if collection == "links":
                    self._links(method, rest)
                    return
                if collection == "sessions":
                    self._sessions(method, rest)
                    return
                self._send(404, {"detail": "Not Found"})

            # --- models ------------------------------------------------------
            def _models(self, method: str, rest: list[str], store: dict[str, dict]) -> None:
                if method == "GET" and not rest:
                    self._send(200, self._paginate(list(store.values())))
                    return
                if method == "POST" and not rest:
                    # тело уже прочитано в _dispatch — берём из последней записи
                    payload = owner.requests[-1]["json"]
                    if not isinstance(payload, dict) or not payload.get("name"):
                        self._send(
                            422,
                            _error_envelope("validation_error", "Invalid request payload"),
                        )
                        return
                    item_id = owner._next_id("model")
                    item = {"id": item_id, **dict(payload)}
                    store[item_id] = item
                    self._send(201, item)
                    return
                self._send(404, {"detail": "Not Found"})

            # --- pipelines ---------------------------------------------------
            def _pipelines(self, method: str, rest: list[str], parsed: Any) -> None:
                store = owner.pipelines
                if method == "GET" and not rest:
                    self._send(200, self._paginate(list(store.values())))
                    return
                if method == "POST" and not rest:
                    payload = owner.requests[-1]["json"]
                    if not isinstance(payload, dict) or not payload.get("name"):
                        self._send(
                            422,
                            _error_envelope("validation_error", "Invalid request payload"),
                        )
                        return
                    if payload.get("dialog_model_id") not in owner.dialog_models or payload.get(
                        "verifier_model_id"
                    ) not in owner.verifier_models:
                        self._send(
                            422,
                            _error_envelope("validation_error", "model not found"),
                        )
                        return
                    item_id = owner._next_id("pipeline")
                    item = {"id": item_id, **dict(payload)}
                    item.setdefault("status", "draft")
                    store[item_id] = item
                    self._send(201, item)
                    return
                if not rest:
                    self._send(404, {"detail": "Not Found"})
                    return
                pipeline_id = rest[0]
                pipeline = store.get(pipeline_id)
                if pipeline is None:
                    self._send(404, _error_envelope("not_found", "Pipeline not found"))
                    return
                if len(rest) == 1:
                    self._send(200, pipeline)
                    return
                if rest[1] == "links":
                    self._pipeline_links(method, rest, pipeline)
                    return
                self._send(404, {"detail": "Not Found"})

            def _pipeline_links(self, method: str, rest: list[str], pipeline: dict) -> None:
                pipeline_id = pipeline["id"]
                if method == "GET":
                    items = [
                        owner._serialize_link(item)
                        for item in owner.links.values()
                        if item.get("pipeline_id") == pipeline_id
                    ]
                    self._send(200, self._paginate(items))
                    return
                if method == "POST":
                    owner._link_call_seq += 1
                    if pipeline.get("status") != "active":
                        self._send(
                            409,
                            _error_envelope("conflict", "Pipeline is not active"),
                        )
                        return
                    failure = owner.link_failures.get(owner._link_call_seq)
                    if failure is not None:
                        self._send(
                            int(failure),
                            _error_envelope("stub_failure", f"stub failure {failure}"),
                        )
                        return
                    payload = owner.requests[-1]["json"]
                    if not isinstance(payload, dict):
                        payload = {}
                    count = payload.get("count")
                    labels = payload.get("student_labels")
                    if not isinstance(count, int) or count < 1 or count > 100:
                        self._send(
                            422,
                            _error_envelope("validation_error", "Invalid request payload"),
                        )
                        return
                    if labels is not None and (
                        not isinstance(labels, list) or len(labels) != count
                    ):
                        self._send(
                            422,
                            _error_envelope("validation_error", "Invalid request payload"),
                        )
                        return
                    created = []
                    expires_at = payload.get("expires_at")
                    for index in range(count):
                        owner._link_create_seq += 1
                        token = f"TESTTOKENSTUBLINK{owner._link_create_seq:04d}"
                        item_id = owner._next_id("link")
                        label = labels[index] if isinstance(labels, list) else ""
                        item = {
                            "id": item_id,
                            "pipeline_id": pipeline_id,
                            "student_label": label,
                            "status": "created",
                            "expires_at": expires_at,
                            "created_at": datetime.now(timezone.utc).isoformat(),
                            "url": f"/i/{token}",
                        }
                        owner.links[item_id] = item
                        created.append(dict(item))
                    self._send(201, {"links": created})
                    return
                self._send(404, {"detail": "Not Found"})

            def _links(self, method: str, rest: list[str]) -> None:
                if len(rest) == 2 and rest[1] == "revoke" and method == "POST":
                    link = owner.links.get(rest[0])
                    if link is None:
                        self._send(404, _error_envelope("not_found", "Link not found"))
                        return
                    if owner.revoke_conflict or link.get("status") not in (
                        "created",
                        "opened",
                    ):
                        self._send(
                            409,
                            _error_envelope(
                                "conflict",
                                f"Cannot revoke link in status {link.get('status')}",
                            ),
                        )
                        return
                    link["status"] = "revoked"
                    self._send(200, owner._serialize_link(link))
                    return
                self._send(404, {"detail": "Not Found"})

            def _sessions(self, method: str, rest: list[str]) -> None:
                if method == "GET" and not rest:
                    parsed_url = urllib.parse.urlsplit(self.path)
                    query = urllib.parse.parse_qs(parsed_url.query)
                    pipeline_id = (query.get("pipeline_id") or [None])[0]
                    items = [
                        item
                        for item in owner.sessions
                        if pipeline_id is None or item.get("pipeline_id") == pipeline_id
                    ]
                    self._send(200, self._paginate(items))
                    return
                if method == "GET" and len(rest) == 1:
                    for item in owner.sessions:
                        if item.get("id") == rest[0]:
                            self._send(200, item)
                            return
                    self._send(404, _error_envelope("not_found", "Session not found"))
                    return
                self._send(404, {"detail": "Not Found"})

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._server.daemon_threads = True
        self._started_port = self._server.server_address[1]
        self._thread = threading.Thread(
            target=self._server.serve_forever, name="stub-voice-v0", daemon=True
        )
        self._thread.start()
        return self

    def stop(self) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._server = None
        if self._thread is not None:
            self._thread.join(timeout=10)
            self._thread = None
        self._started_port = None

    def __enter__(self) -> "StubVoiceServer":
        return self.start()

    def __exit__(self, *exc_info) -> None:
        self.stop()

    # --- ответы ---------------------------------------------------------------
    def _serialize_link(self, link: dict) -> dict:
        return {
            key: value
            for key, value in link.items()
            if key not in ("url", "token")
        }

    def _openapi(self) -> dict:
        link_schema: dict[str, Any] = {
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "status": {"type": "string"},
            },
        }
        if self.v1_supported:
            link_schema["properties"]["external_ref"] = {"type": "string"}
        return {
            "openapi": "3.1.0",
            "info": {"title": "Stub voice-defence V0", "version": "0.0.0"},
            "paths": {
                "/api/v1/admin/pipelines/{pipeline_id}/links": {"post": {}},
            },
            "components": {"schemas": {"Link": link_schema}},
        }


__all__ = [
    "FakeVoiceClient",
    "StubVoiceServer",
    "VC",
    "VP",
    "load_site_module",
]
