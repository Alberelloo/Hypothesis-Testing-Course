"""Тесты ENV-02a (M1b): локальное ядро jupyter_server и исполнение кода в «Лектории».

Спека specs/ENV-02.md §A/§G. Инварианты ENV-43…ENV-46, ENV-49…ENV-52 (ENV-47/48 — ENV-02b/02c).
Фикстура `server` (session, маркер slow) поднимает `env/serve.py` (jupyter_server + конфиг A) на
свободном порту; клиент — `websocket-client`. Браузер и Node не запускаются; `.ipynb` не меняются.
"""
import hashlib
import importlib.util
import json
import os
import re
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path
from uuid import uuid4

import pytest
import websocket

from exec_helpers import ROOT


def _load_env_build():
    spec = importlib.util.spec_from_file_location("env_build", str(ROOT / "env" / "build.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


env = _load_env_build()


# --------------------------------------------------------------------- helpers

def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def _http(url, path, token=None, method="GET", body=None):
    import urllib.error
    import urllib.request

    full = url.rstrip("/") + "/" + path.lstrip("/")
    if token:
        full += ("&" if "?" in full else "?") + "token=" + token
    data = None
    headers = {}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(full, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8")


def _create_kernel(server):
    status, body = _http(server["url"], "api/kernels", server["token"], method="POST",
                         body={"name": "python3"})
    assert status in (200, 201), (status, body)
    return json.loads(body)["id"]


class KernelClient:
    """Минимальный WS-клиент ядра (execute_request по shell, iopub → выводы, input() → пустой input_reply)."""

    def __init__(self, server, kernel_id, session=None):
        self.port = server["port"]
        self.token = server["token"]
        self.kernel_id = kernel_id
        self.session = session or ("s" + uuid4().hex[:16])
        self.ws = None
        self._seq = 0

    def connect(self):
        url = (f"ws://127.0.0.1:{self.port}/api/kernels/{self.kernel_id}/channels"
               f"?session_id={self.session}&token={self.token}")
        self.ws = websocket.create_connection(url, timeout=60)
        return self.ws

    def _header(self, msg_type):
        self._seq += 1
        return {
            "msg_id": f"{self.session}-{self._seq}",
            "username": "pytest",
            "session": self.session,
            "date": "2026-12-10T00:00:00Z",
            "msg_type": msg_type,
            "version": "5.3",
        }

    def send(self, channel, msg_type, content, parent_msg_id=None):
        if self.ws is None:
            self.connect()
        msg = {
            "channel": channel,
            "header": self._header(msg_type),
            "parent_header": {"msg_id": parent_msg_id} if parent_msg_id else {},
            "metadata": {},
            "content": content,
        }
        self.ws.send(json.dumps(msg))

    def send_execute(self, code):
        self.send("shell", "execute_request", {
            "code": code, "silent": False, "store_history": True,
            "user_expressions": {}, "allow_stdin": True, "stop_on_error": True,
        })

    def execute(self, code, timeout=180):
        self.send_execute(code)
        return self.recv_reply(timeout=timeout)

    def recv_reply(self, timeout=180):
        self.ws.settimeout(timeout)
        outputs = []
        while True:
            raw = self.ws.recv()
            if not raw:
                return outputs, None
            msg = json.loads(raw)
            ch = msg.get("channel")
            if ch == "iopub":
                outputs.append(msg)
            elif ch == "shell" and msg.get("msg_type") == "execute_reply":
                return outputs, msg
            elif ch == "stdin" and msg.get("msg_type") == "input_request":
                # ENV-49: input() в среде не поддерживается → пустой input_reply.
                self.send("stdin", "input_reply", {"value": ""}, parent_msg_id=msg["header"]["msg_id"])

    def close(self):
        if self.ws:
            try:
                self.ws.close()
            except Exception:
                pass
            self.ws = None


# --------------------------------------------------------------------- server fixture

@pytest.fixture(scope="session")
def server(built_site):
    """jupyter_server с конфигом A (env/serve.py) на свободном порту; токен — из stdout.

    Маркер `slow` ставится на тестах (ENV-43…52), а не на фикстуре — pytest 9 запрещает
    маркировать фикстуры. При `-m "not slow"` эти тесты отбираются, фикстура не поднимается.
    """
    bundle = built_site.out / "env"
    proc = subprocess.Popen(
        [sys.executable, str(ROOT / "env" / "serve.py"), "--root", str(bundle),
         "--port", "0", "--no-browser", "--no-static"],
        cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, encoding="utf-8", start_new_session=True,
    )
    info = None
    buf = []
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        line = proc.stdout.readline()
        if not line:
            if proc.poll() is not None:
                break
            time.sleep(0.1)
            continue
        buf.append(line)
        if line.startswith("LECTORIUM_READY "):
            info = json.loads(line[len("LECTORIUM_READY "):].strip())
            break
    if info is None:
        proc.terminate()
        raise RuntimeError("serve.py не поднял ядро:\n" + "".join(buf) + "\n" + (proc.stderr.read() or ""))
    try:
        yield {
            "url": f"http://127.0.0.1:{info['port']}",
            "port": info["port"],
            "token": info["token"],
            "root": str(bundle),
            "proc": proc,
        }
    finally:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        except (ProcessLookupError, OSError):
            pass
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            except OSError:
                pass


# --------------------------------------------------------------------- ENV-49 (static)

EXEC_BLOCKED_RX = re.compile(r"^\s*[%!]{1,2}\s*(pip|conda)\b")


def _exec_blocked_cells(root):
    """[(слаг, индекс)] code-ячеек с %pip/!pip/%%pip/%conda в lecture.ipynb/practice.ipynb курса под `root`.
    Каждая ячейка судится двумя независимыми способами — regex теста и `env.build._exec_blocked`;
    расхождение — ошибка."""
    found = []
    for course_dir in (p for p in root.iterdir() if p.is_dir() and re.match(r"^\d\. ", p.name)):
        for folder in course_dir.iterdir():
            if not folder.is_dir():
                continue
            for nb_path in folder.glob("*.ipynb"):
                if nb_path.name not in ("lecture.ipynb", "practice.ipynb"):
                    continue
                nb = json.loads(nb_path.read_text(encoding="utf-8"))
                for i, cell in enumerate(nb["cells"]):
                    src = "".join(cell.get("source", []))
                    if cell.get("cell_type") != "code":
                        continue
                    by_rx = any(EXEC_BLOCKED_RX.match(line) for line in src.split("\n"))
                    assert by_rx == bool(env._exec_blocked(src)), (nb_path, i, src[:40])
                    if by_rx:
                        slug = "p" + folder.name[1] if folder.name.startswith("П") else "l" + folder.name[:2]
                        found.append((slug, i))
    return sorted(found)


def test_ENV49_exec_blocked_exactly_pip_cells(tmp_path):
    """exec_blocked стоит ровно на ячейках с %pip/!pip/%conda. С ENV-37d (b382cd3 — П1, 2429754 — П3: данные
    синтетические, внешних установок нет) в ноутбуках курса таких ячеек нет: раньше П1: 4 и П3: 6, теперь
    пусто. Ожидание измерено, а не «пусто потому что пусто»: тот же обход на синтетическом дереве находит
    каждую форму (%pip, !pip, %%pip, %conda, !conda) в lecture и practice и пропускает «pip» внутри строки
    и посторонний .ipynb."""
    assert _exec_blocked_cells(ROOT) == []

    def nb(cells):
        return json.dumps({"cells": [{"cell_type": "code", "source": [s]} for s in cells]})

    lesson = tmp_path / "1. Курс" / "П1. Синтетика"
    lesson.mkdir(parents=True)
    (lesson / "practice.ipynb").write_text(nb(["print('pip')", "%pip install x", "x = '!pip'", "!pip install y",
                                               "%%pip install z", "%conda install w", "pip install v"]), encoding="utf-8")
    (lesson / "lecture.ipynb").write_text(nb(["pass", "x = 1", "!conda install q"]), encoding="utf-8")
    (lesson / "other.ipynb").write_text(nb(["%pip install t"]), encoding="utf-8")
    assert _exec_blocked_cells(tmp_path) == [("p1", 1), ("p1", 2), ("p1", 3), ("p1", 4), ("p1", 5)]

    # Синтетика: build.py `_exec_blocked` — ровно %pip/!pip/%conda, не «pip» внутри строки.
    assert env._exec_blocked("%pip install x") == "pip"
    assert env._exec_blocked("!pip install x") == "pip"
    assert env._exec_blocked("%%pip install x") == "pip"
    assert env._exec_blocked("%conda install x") == "pip"
    assert env._exec_blocked("print('pip')") is None
    assert env._exec_blocked("x = '!pip'") is None


def test_ENV51_csp_and_store_state():
    """CSP: connect-src 'self' ws://127.0.0.1:*; без инлайн-скриптов; env/js без import(; state.* в store.js."""
    for name in ("index.html", "read.html", "audience.html", "presenter.html"):
        text = (ROOT / "env" / name).read_text(encoding="utf-8")
        assert "connect-src 'self' ws://127.0.0.1:*" in text, name
        assert "http://127.0.0.1:*" in text, name
        assert not re.search(r"<script(?![^>]*\bsrc=)[^>]*>", text), name
        assert not re.search(r"\son\w+\s*=", text), name
    for p in (ROOT / "env" / "js").glob("*.js"):
        assert "import(" not in p.read_text(encoding="utf-8"), p.name
    store = (ROOT / "env" / "js" / "store.js").read_text(encoding="utf-8")
    for key in ("kernel", "queue", "edits"):
        assert key in store, key


# --------------------------------------------------------------------- ENV-43

@pytest.mark.slow
def test_ENV43_server_auth_ws_and_kernel_info(server):
    status, _ = _http(server["url"], "api/status", None)
    assert status in (401, 403), status
    status, _ = _http(server["url"], "api/status", server["token"])
    assert status == 200

    kernel_id = _create_kernel(server)
    c = KernelClient(server, kernel_id)
    c.connect()  # WS handshake 101 — create_connection падает при не-101
    c.send("shell", "kernel_info_request", {})
    while True:
        msg = json.loads(c.ws.recv())
        if msg.get("channel") == "shell" and msg.get("msg_type") == "kernel_info_reply":
            assert msg["content"]["status"] == "ok"
            break
    c.close()


# --------------------------------------------------------------------- ENV-44

@pytest.mark.slow
def test_ENV44_execute_print(server):
    kernel_id = _create_kernel(server)
    c = KernelClient(server, kernel_id)
    outputs, reply = c.execute("print(6*7)")
    streams = [m for m in outputs if m.get("msg_type") == "stream"]
    assert any(m["content"].get("name") == "stdout" and m["content"].get("text") == "42\n" for m in streams), streams
    statuses = [m["content"].get("execution_state") for m in outputs if m.get("msg_type") == "status"]
    assert "idle" in statuses, statuses
    assert reply["content"]["status"] == "ok"
    assert isinstance(reply["content"].get("execution_count"), int)
    c.close()


# --------------------------------------------------------------------- ENV-45

@pytest.mark.slow
def test_ENV45_notebooks_unchanged_and_contents_readonly(server):
    bundle = Path(server["root"])
    notebooks = sorted((bundle / "notebooks").rglob("*.ipynb"))
    assert len(notebooks) == 24
    before = {p.relative_to(bundle).as_posix(): _sha256(p) for p in notebooks}

    # PUT содержимого (перезапись существующего .ipynb) — отказ (read-only, pre_save_hook).
    target = next(p for p in notebooks if "l06" in p.parts)
    rel = target.relative_to(bundle).as_posix()
    nb = {"cells": [], "metadata": {}, "nbformat": 4, "nbformat_minor": 5}
    status, _ = _http(server["url"], "api/contents/" + rel, server["token"], method="PUT",
                      body={"type": "notebook", "format": "json", "content": nb})
    assert status >= 400, status

    after = {p.relative_to(bundle).as_posix(): _sha256(p) for p in sorted((bundle / "notebooks").rglob("*.ipynb"))}
    assert before == after


# --------------------------------------------------------------------- ENV-46

def _non_loopback_ip():
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if not ip.startswith("127."):
                return ip
    except OSError:
        pass
    return None


@pytest.mark.slow
def test_ENV46_loopback_only(server):
    # server.json: ip = 127.0.0.1 (конфиг A).
    srv_json = json.loads((Path(server["root"]) / "server.json").read_text(encoding="utf-8"))
    assert srv_json["ip"] == "127.0.0.1"

    # Привязка не на 0.0.0.0: 127.0.0.2 (тот же loopback, но не адрес привязки) — refused.
    with pytest.raises(ConnectionRefusedError):
        socket.create_connection(("127.0.0.2", server["port"]), timeout=2)

    ext = _non_loopback_ip()
    if ext:
        with pytest.raises(OSError):
            socket.create_connection((ext, server["port"]), timeout=2)

    # Конфиг с иным ip → serve.py rc != 0.
    r = subprocess.run(
        [sys.executable, str(ROOT / "env" / "serve.py"), "--ip", "0.0.0.0",
         "--root", server["root"], "--no-browser", "--no-static"],
        cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8",
    )
    assert r.returncode != 0


# --------------------------------------------------------------------- ENV-49 (input)

@pytest.mark.slow
def test_ENV49_input_empty_reply(server):
    kernel_id = _create_kernel(server)
    c = KernelClient(server, kernel_id)
    outputs, reply = c.execute("x = input()\nprint('got:', repr(x))")
    statuses = [m["content"].get("execution_state") for m in outputs if m.get("msg_type") == "status"]
    assert "idle" in statuses, statuses
    assert reply["content"]["status"] == "ok"
    streams = [m for m in outputs if m.get("msg_type") == "stream"]
    assert any(m["content"].get("text") == "got: ''\n" for m in streams), streams
    c.close()


# --------------------------------------------------------------------- ENV-50

@pytest.mark.slow
def test_ENV50_interrupt_and_next_cell(server):
    kernel_id = _create_kernel(server)
    c = KernelClient(server, kernel_id)
    c.send_execute("while True: pass")
    time.sleep(3)
    t0 = time.monotonic()
    c.send("control", "interrupt_request", {})
    outputs, reply = c.recv_reply(timeout=30)
    elapsed = time.monotonic() - t0
    assert elapsed <= 5, elapsed
    errors = [m for m in outputs if m.get("msg_type") == "error"]
    assert errors and errors[0]["content"].get("ename") == "KeyboardInterrupt", errors

    outputs2, reply2 = c.execute("print('after')")
    streams = [m for m in outputs2 if m.get("msg_type") == "stream"]
    assert any(m["content"].get("text") == "after\n" for m in streams), streams
    assert reply2["content"]["status"] == "ok"
    c.close()


# --------------------------------------------------------------------- ENV-52

@pytest.mark.slow
def test_ENV52_restart_clears_state(server):
    kernel_id = _create_kernel(server)
    c = KernelClient(server, kernel_id)
    c.execute("x = 1")

    # restart ядра → состояние очищено
    status, body = _http(server["url"], f"api/kernels/{kernel_id}/restart", server["token"], method="POST")
    assert status == 200, (status, body)

    c.close()
    time.sleep(2)  # ядро перезапускается
    c.connect()
    outputs, reply = c.execute("print(x)")
    errors = [m for m in outputs if m.get("msg_type") == "error"]
    assert errors and errors[0]["content"].get("ename") == "NameError", errors
    c.close()


# --------------------------------------------------------------------- ENV-02b (виджеты)

def _comm_open_state(msg):
    return (msg.get("content", {}).get("data", {}) or {}).get("state", {}) or {}


def test_ENV02b_vendor_amd_and_no_cdn():
    """ENV-02b: AMD-бандлы в vendor/jupyter/ перечислены в vendor.json (loader: amd, sha256);
    загрузчик requirejs — в vendor/; env/js без import( и без CDN."""
    vj = json.loads((ROOT / "env" / "vendor" / "vendor.json").read_text(encoding="utf-8"))
    amd = [e for e in vj if e.get("loader") == "amd"]
    files = {e["file"] for e in amd}
    assert "jupyter/require.js" in files
    assert "jupyter/jupyter-widgets.js" in files
    for e in amd:
        assert (ROOT / "env" / "vendor" / e["file"]).is_file(), e["file"]
        assert _sha256(ROOT / "env" / "vendor" / e["file"]) == e["sha256"], e["file"]
    # Загрузчик AMD — только vendor/ (require.js); env/js его не переопределяет и не import().
    assert (ROOT / "env" / "vendor" / "jupyter" / "require.js").is_file()
    for p in (ROOT / "env" / "js").glob("*.js"):
        text = p.read_text(encoding="utf-8")
        assert "import(" not in text, p.name
        assert "http://" not in text and "https://" not in text, p.name
    w = (ROOT / "env" / "js" / "widgets.js").read_text(encoding="utf-8")
    assert "window.requirejs" in w
    assert "define(" not in w  # AMD-бандлы (define) — только в vendor/, не в env/js


@pytest.mark.slow
def test_ENV47a_widget_comm_open_and_msg(server):
    """ENV-47a: IntSlider → comm_open (@jupyter-widgets/controls) + s.value=5 → comm_msg."""
    kernel_id = _create_kernel(server)
    c = KernelClient(server, kernel_id)
    code = ("import ipywidgets as widgets\n"
            "s = widgets.IntSlider(value=3, min=0, max=10, description='x')\n"
            "s")
    outputs, _ = c.execute(code)
    opens = [m for m in outputs if m.get("msg_type") == "comm_open"]
    assert opens, [m.get("msg_type") for m in outputs]
    slider = next((m for m in opens
                   if _comm_open_state(m).get("_model_name") == "IntSliderModel"), None)
    assert slider is not None, [_comm_open_state(m).get("_model_name") for m in opens]
    assert slider["content"]["target_name"] == "jupyter.widget", slider["content"]
    st = _comm_open_state(slider)
    assert st["_model_module"] == "@jupyter-widgets/controls", st
    assert st["_view_module"] == "@jupyter-widgets/controls", st

    # Смена значения → comm_msg (обновление модели) в логе iopub.
    outputs2, _ = c.execute("s.value = 7")
    msgs = [m for m in outputs2 if m.get("msg_type") == "comm_msg"]
    assert msgs, [m.get("msg_type") for m in outputs2]
    assert any(m["content"].get("data", {}).get("state", {}).get("value") == 7 for m in msgs), msgs
    c.close()


@pytest.mark.slow
def test_ENV47b_iopub_broadcast_second_client(server):
    """ENV-47b: второй WS-клиент того же ядра получает stream и comm_open (широковещание iopub)."""
    kernel_id = _create_kernel(server)
    c1 = KernelClient(server, kernel_id)
    c2 = KernelClient(server, kernel_id)
    c1.connect()
    c2.connect()
    code = ("import ipywidgets as widgets\n"
            "print('BROADCAST-42')\n"
            "w = widgets.IntSlider(value=5, min=0, max=10)\n"
            "w")
    c1.send_execute(code)
    c1.recv_reply(timeout=120)  # осушить c1 до execute_reply
    c2.ws.settimeout(120)
    got_stream = False
    got_comm_open = False
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline and not (got_stream and got_comm_open):
        raw = c2.ws.recv()
        if not raw:
            break
        msg = json.loads(raw)
        if msg.get("channel") != "iopub":
            continue
        if msg.get("msg_type") == "stream" and "BROADCAST-42" in msg["content"].get("text", ""):
            got_stream = True
        if msg.get("msg_type") == "comm_open":
            got_comm_open = True
    assert got_stream, "второй клиент не получил stream (широковещание iopub — ENV-47b)"
    assert got_comm_open, "второй клиент не получил comm_open (широковещание iopub — ENV-47b)"
    c1.close()
    c2.close()


@pytest.mark.slow
def test_ENV17_widget_recomputes_on_parameter_change(server):
    """ENV-17: виджет пересчитывается при изменении параметра (лог ядра, без браузера)."""
    kernel_id = _create_kernel(server)
    c = KernelClient(server, kernel_id)
    code = ("import ipywidgets as widgets\n"
            "out = widgets.Output()\n"
            "def f(x=5):\n"
            "    out.clear_output()\n"
            "    with out:\n"
            "        print('RESULT', x * x)\n"
            "s = widgets.IntSlider(value=5, min=0, max=10, description='x')\n"
            "widgets.interactive(f, x=s)\n"
            "display(s, out)\n")
    outputs, _ = c.execute(code)
    opens = [m for m in outputs if m.get("msg_type") == "comm_open"]
    assert opens, [m.get("msg_type") for m in outputs]

    # execute_request (s.value = 3) → comm_msg (value) + пересчёт → stream RESULT 9.
    outputs2, _ = c.execute("s.value = 3")
    msgs = [m for m in outputs2 if m.get("msg_type") == "comm_msg"]
    assert any(m["content"].get("data", {}).get("state", {}).get("value") == 3 for m in msgs), msgs
    streams = [m for m in outputs2 if m.get("msg_type") == "stream"]
    assert any("RESULT 9" in m["content"].get("text", "") for m in streams), streams
    c.close()
