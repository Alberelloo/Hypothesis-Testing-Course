"""ENV-26 — чтение без запуска ячеек (решение заказчика, 2026-12-11).

Постановка — IMPROVEMENT-BACKLOG.md, ENV-26 (спеки нет; бриф ведущего). Заказчик: «Мне не нужна
возможность запускать заново ячейки с визуализацией (код нельзя поменять и новые визуализации я не
поменяю), поэтому убери вообще это. Но мне нужно, чтобы интерактивные графики (с ползунками) были
интерактивными и при смене ползунка менялись сразу».

Это не ослабление ENV-98 (ENV-20: «▶ на всех code-ячейках чтения») — замена инварианта по решению
заказчика: проверка становится строже по запрету сети. Прежде чтение «не обращалось к ядру, пока ничего
не запускали»; теперь у чтения нет пути к ядру вообще — ни кнопок, ни клиента, ни адреса в бандле.

  ENV-103  структурный  в `read.html`/`read.js` (исходник и бандл) нет ссылок на `kernel`, `server.json`,
                         `▶` и run-кнопок: нет полосы ядра, кнопок запуска/прерывания/перезапуска,
                         индикации «расчёт идёт», «исполнено сейчас» и подсказок о запуске; импорт-граф
                         чтения не доходит до kernel.js/widgets.js; рендер ставит кнопку запуска только
                         при `runControls`, а чтение передаёт `readStatic` и не передаёт `runControls`.
  ENV-104  исполняемый  при загрузке `read.html` — 0 запросов к ядру; слайдер предрасчитанных кадров
                         меняет кадр. Структурная часть: ни один модуль графа чтения не содержит
                         WebSocket/XHR/EventSource/`/api/`/адреса ядра, все `fetch` чтения — статические
                         файлы бандла. Исполняемая часть (headless-браузер по CDP, stdlib; без браузера —
                         skip): в `read.html#l06` нет узлов запуска и подсказок, все запросы идут
                         к раздающему бандл источнику (нет `/api/`, `server.json`, `:8765`, `ws://`,
                         бандла виджетов), движение ползунка меняет кадр (новый файл кадра — GET статики,
                         кадр готов сразу), темы light/dark переключаются, исключений в странице нет.

Детекторы обязательны: на прежнем чтении (edfc847: импорты клиента ядра, `runControls: true`,
`fetch('server.json')`, кнопка `▶`) ENV-103 красный.
"""
import base64
import functools
import http.server
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import tempfile
import threading
import time
import urllib.parse
import urllib.request
from contextlib import contextmanager
from pathlib import Path

import pytest

from exec_helpers import ROOT

ENV = ROOT / "env"
SLUG = "l06"
KERNEL_MODULES = {"js/kernel.js", "js/widgets.js"}
# Ссылки на ядро и запуск, которых в чтении быть не должно.
FORBIDDEN = ("kernel", "server.json", "\u25b6", "run-button", "run-bar", "runControls", "onRun",
             "onRestart", "autorun", "WebSocket", "XMLHttpRequest", "/api/", "\u25a0 \u043f\u0440\u0435\u0440\u0432\u0430\u0442\u044c",
             "\u27f3", "\u0438\u0441\u043f\u043e\u043b\u043d\u0435\u043d\u043e \u0441\u0435\u0439\u0447\u0430\u0441",
             "\u0440\u0430\u0441\u0447\u0451\u0442 \u0438\u0434\u0451\u0442", "\u042f\u0434\u0440\u043e \u043d\u0435 \u0437\u0430\u043f\u0443\u0449\u0435\u043d\u043e")
# Сетевые сигналы ядра в модуле графа чтения (fetch разобран отдельно: render.js читает файлы кадров).
NETWORK = ("WebSocket", "XMLHttpRequest", "EventSource", "sendBeacon", "/api/", "server.json", "ws://", "127.0.0.1")
KERNEL_URL_PARTS = ("/api/", "server.json", ":8765", "kernel.js", "widgets.js", "jupyter-widgets")

# Прежнее чтение (edfc847, env/js/read.js): клиент ядра и живых виджетов, панель запуска, адрес ядра.
OLD_READ = r"""import { Kernel, RunQueue, executeWithLimit, isAutoCell, pendingAutoCells } from './kernel.js';
import { WidgetRuntime } from './widgets.js';

function kernelOff() { return PARAMS.get('kernel') === 'off'; }

function renderOpts() {
  return {
    reveal: revealMap(),
    idFor: (i) => 'cell-' + i,
    runControls: true,
    onRun: runCell,
    onRestart: restartKernel,
  };
}
async function serverFor() {
  return await (await fetch('server.json')).json();
}
function makeRunBar(i) {
  btn.textContent = '▶';
}
"""
OLD_HTML = ('<div class="kernel-strip" id="kernel-strip" hidden>\n'
            '<button class="kernel-btn" id="btn-restart">\u27f3</button>\n</div>')

# Статичное чтение после ENV-26: только рендер и тема, пометка readStatic, запросы — статика бандла.
CLEAN_READ = r"""import { renderCellList } from './render.js';
import { initTheme, subscribe } from './theme.js';

function renderOpts() {
  return { idFor: (i) => 'cell-' + i, readStatic: true };
}
async function main() {
  const manifest = await (await fetch('manifest.json')).json();
}
"""

CSP_META = re.compile(r'<meta\s+http-equiv="Content-Security-Policy"[^>]*>')


def _text(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def _import_graph(entry):
    """Транзитивное замыкание статических импортов модуля (пути относительно env/)."""
    seen, stack = set(), [entry]
    while stack:
        rel = stack.pop()
        if rel in seen:
            continue
        seen.add(rel)
        for m in re.finditer(r"import\s+[^;]*?\sfrom\s*'(\.{1,2}/[^']+)'", _text("env", rel)):
            stack.append(os.path.normpath(os.path.join(os.path.dirname(rel), m.group(1))).replace("\\", "/"))
    return seen


def read_problems(html, js):
    """ENV-103: что в чтении ещё ведёт к запуску (пусто — инвариант выполнен)."""
    problems = []
    body = CSP_META.sub("", html)  # CSP один на все страницы (ENV-101): директива лишь разрешает источники
    for name, src in (("read.html", body), ("read.js", js)):
        for token in FORBIDDEN:
            if token in src:
                problems.append(f"{name}: есть {token!r}")
    for token in ("kernel-strip", "kernel-btn", 'id="kernel-notice"', 'id="btn-interrupt"', 'id="btn-restart"'):
        if token in html:
            problems.append(f"read.html: есть {token}")
    if "127.0.0.1" in body:
        problems.append("read.html: адрес локального сервера")
    if not re.search(r"readStatic:\s*true", js):
        problems.append("read.js: нет readStatic: true — пометки интерактива говорят о запуске")
    return problems


# ---------------------------------------------------------------- ENV-103 (структура)

def test_env103_read_has_no_run_controls_in_sources_and_bundle(built_site):
    """ENV-103: в исходнике и бандле чтение без кнопок запуска, клиента ядра и подсказок о запуске."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    env_dir = built_site.out / "env"
    html, js = _text("env", "read.html"), _text("env", "js", "read.js")
    assert read_problems(html, js) == [], read_problems(html, js)
    # Бандл несёт те же файлы (отличие только в ?v=<12 hex> у статики) — правка доезжает до стенда.
    from test_L01_03 import _versioning_problems
    for rel in ("read.html", "js/read.js", "js/render.js", "css/app.css"):
        bundle = (env_dir / rel).read_text(encoding="utf-8")
        source = (ENV / rel).read_text(encoding="utf-8")
        assert _versioning_problems(rel, bundle, source) == [], rel
    assert read_problems((env_dir / "read.html").read_text(encoding="utf-8"),
                         (env_dir / "js" / "read.js").read_text(encoding="utf-8")) == []

    # Чтение импортирует только рендер и тему: в графе нет клиента ядра и живых виджетов.
    graph = _import_graph("js/read.js")
    assert {"js/read.js", "js/render.js", "js/theme.js", "js/plotly-theme.js"} <= graph
    assert not graph & KERNEL_MODULES
    assert sorted(re.findall(r"from '([^']+)'", js)) == ["./render.js", "./theme.js"]

    # Рендер: кнопка запуска ставится только при runControls (окно ведущего); чтение не передаёт
    # runControls и передаёт readStatic — пометки интерактива без подсказок о запуске.
    r = _text("env", "js", "render.js")
    assert "if (opts.runControls) el.appendChild(runToolbar(cell, opts));" in r
    card = r[r.index("function interactiveCard(cell, opts)"):]
    card = card[:card.index("\n}\n")]
    assert card.index("if ((opts || {}).runControls) {") < card.index("createElement('button')")
    assert "readStatic: opts.readStatic," in r
    for token in ("opts.readStatic ? 'Интерактив доступен в ноутбуке занятия' : 'Виджет доступен при исполнении'",
                  "? 'Интерактив · доступен в ноутбуке занятия'",
                  "? 'Интерактив: доступен в ноутбуке занятия'",
                  "const inNotebook = (opts || {}).readStatic ? ' · интерактив доступен в ноутбуке' : '';",
                  "? 'Тип ' + mime + ' в чтении не отображается'"):
        assert token in r, token
    # Пометка статичного чтения — без подсказок о запуске (▶ и подсказка про ведущего остались служебным страницам).
    for token in ("'Интерактив доступен в ноутбуке занятия'", "'Интерактив · доступен в ноутбуке занятия'",
                  "'Интерактив: доступен в ноутбуке занятия'", "' · интерактив доступен в ноутбуке'",
                  "'Тип ' + mime + ' в чтении не отображается'"):
        line = next(ln for ln in r.splitlines() if token in ln)
        assert "\u25b6" not in line and "запустит" not in line, line
    assert "'▶ запустить'" in r and "'Интерактив · нажмите ▶, чтобы получить виджет'" in r  # ведущему не трогали

    # Стили чтения с запуском убраны (полоса ядра была только в чтении); правила ведущего на месте.
    css = _text("env", "css", "app.css")
    for gone in (".kernel-strip", ".kernel-btn", ".read.kernel-busy"):
        assert gone not in css, gone
    for kept in (".kernel-notice {", ".run-button {", ".outputs.precalc {", ".precalc-range {", "@keyframes lectorium-spin"):
        assert kept in css, kept
    for page in ("presenter.html", "audience.html"):
        assert (env_dir / page).is_file() and (env_dir / "js" / page.replace(".html", ".js")).is_file(), page


def test_env103_detector_is_red_on_old_read_mode():
    """ENV-103: детектор красный на прежнем чтении (ENV-20) — клиент ядра, панель запуска, адрес ядра, ▶."""
    problems = read_problems(OLD_HTML, OLD_READ)
    found = "\n".join(problems)
    for token in ("read.js: есть 'kernel'", "read.js: есть 'server.json'", "read.js: есть '▶'",
                  "read.js: есть 'runControls'", "read.html: есть 'kernel'", "read.html: есть '⟳'",
                  "read.html: есть kernel-strip", "read.html: есть kernel-btn", 'read.html: есть id="btn-restart"',
                  "нет readStatic: true"):
        assert token in found, (token, problems)
    # Детектор ловит именно ссылки на ядро и запуск, а не любое чтение: статичное чтение без них
    # (клиента ядра нет, вместо runControls — readStatic, запросы — статика бандла) он пропускает.
    assert read_problems("<html></html>", CLEAN_READ) == []


# ---------------------------------------------------------------- ENV-104 (0 запросов к ядру)

def test_env104_no_kernel_path_in_read_modules(built_site):
    """ENV-104 (структурная часть): модули графа чтения не знают о ядре; fetch чтения — только статика."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    env_dir = built_site.out / "env"
    graph = _import_graph("js/read.js")
    assert graph == {"js/read.js", "js/render.js", "js/theme.js", "js/plotly-theme.js"}, graph
    for rel in graph:
        src = (env_dir / rel).read_text(encoding="utf-8")
        for bad in NETWORK:
            assert bad not in src, (rel, bad)
    # Все запросы чтения — статические файлы бандла с буквальными путями (манифест и данные занятия);
    # кадры и графики читает render.js по путям из данных занятия — тоже файлы бандла (ENV-95).
    js = (env_dir / "js" / "read.js").read_text(encoding="utf-8")
    assert sorted(re.findall(r"fetch\(([^)]*)\)", js)) == ["'data/' + s + '.json'", "'manifest.json'"]
    # Заголовок read.html: из скриптов — только статические файлы бандла (клиента ядра и виджетов нет).
    from test_L01_03 import _normalize_versioned
    html = _normalize_versioned((env_dir / "read.html").read_text(encoding="utf-8"))
    scripts = re.findall(r'<script[^>]*src="([^"]+)"', html)
    assert "vendor/jupyter/require.js" in scripts and scripts[-1] == "js/read.js", scripts
    for src in scripts:
        assert src.startswith(("vendor/", "js/")) and (env_dir / src).is_file(), src
    assert not [s for s in scripts if s.endswith(("kernel.js", "widgets.js"))], scripts


# ---- headless-браузер по CDP (stdlib): без браузера тест пропускается ----

def _find_browser():
    for name in ("ENV26_BROWSER", "CHROME_BIN"):
        if os.environ.get(name) and os.path.isfile(os.environ[name]):
            return os.environ[name]
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "msedge"):
        found = shutil.which(name)
        if found:
            return found
    tails = (os.path.join("Google", "Chrome", "Application", "chrome.exe"),
             os.path.join("Microsoft", "Edge", "Application", "msedge.exe"))
    for root in (os.environ.get(k) for k in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")):
        for tail in tails:
            if root and os.path.isfile(os.path.join(root, tail)):
                return os.path.join(root, tail)
    for fixed in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                  "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"):
        if os.path.isfile(fixed):
            return fixed
    return None


class _CDP:
    """Минимальный клиент DevTools: один текстовый канал, события складываются в self.events."""

    def __init__(self, ws_url):
        u = urllib.parse.urlsplit(ws_url)
        self.sock = socket.create_connection((u.hostname, u.port), timeout=30)
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall((f"GET {u.path} HTTP/1.1\r\nHost: {u.hostname}:{u.port}\r\nUpgrade: websocket\r\n"
                           "Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\n"
                           "Sec-WebSocket-Version: 13\r\n\r\n").encode())
        head = b""
        while b"\r\n\r\n" not in head:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ConnectionError("браузер закрыл канал DevTools")
            head += chunk
        status, _, self.buf = head.partition(b"\r\n\r\n")
        assert b" 101 " in status.split(b"\r\n")[0], status
        self.events, self.next_id = [], 0

    def _read(self, n):
        while len(self.buf) < n:
            chunk = self.sock.recv(max(65536, n - len(self.buf)))
            if not chunk:
                raise ConnectionError("канал DevTools закрыт")
            self.buf += chunk
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def _send(self, opcode, payload):
        n = len(payload)
        head = bytes([0x80 | opcode])
        if n < 126:
            head += bytes([0x80 | n])
        elif n < 65536:
            head += bytes([0x80 | 126]) + struct.pack("!H", n)
        else:
            head += bytes([0x80 | 127]) + struct.pack("!Q", n)
        mask = os.urandom(4)
        self.sock.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))

    def _recv(self):
        data = b""
        while True:
            b1, b2 = self._read(2)
            n = b2 & 0x7F
            if n == 126:
                n = struct.unpack("!H", self._read(2))[0]
            elif n == 127:
                n = struct.unpack("!Q", self._read(8))[0]
            mask = self._read(4) if b2 & 0x80 else None
            payload = self._read(n)
            if mask:
                payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
            kind = b1 & 0x0F
            if kind == 9:  # ping → pong
                self._send(10, payload)
            elif kind == 8:
                raise ConnectionError("браузер закрыл канал DevTools")
            elif kind in (0, 1):
                data += payload
                if b1 & 0x80:
                    return json.loads(data)

    def call(self, method, params=None, timeout=30):
        self.next_id += 1
        self.sock.settimeout(timeout)
        self._send(1, json.dumps({"id": self.next_id, "method": method, "params": params or {}}).encode())
        while True:
            msg = self._recv()
            if msg.get("id") == self.next_id:
                if "error" in msg:
                    raise RuntimeError(f"{method}: {msg['error']}")
                return msg.get("result", {})
            self.events.append(msg)

    def urls(self):
        out = []
        for ev in self.events:
            if ev.get("method") == "Network.requestWillBeSent":
                out.append(ev["params"]["request"]["url"])
            elif ev.get("method") in ("Network.webSocketCreated", "Network.webSocketWillSendHandshakeRequest"):
                out.append(ev["params"]["url"])
        return out

    def http_failures(self):
        return [(ev["params"]["response"]["status"], ev["params"]["response"]["url"])
                for ev in self.events if ev.get("method") == "Network.responseReceived"
                and ev["params"]["response"]["status"] >= 400]

    def exceptions(self):
        return [ev["params"]["exceptionDetails"].get("text", "") for ev in self.events
                if ev.get("method") == "Runtime.exceptionThrown"]


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@contextmanager
def _static_server(directory):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    handler = functools.partial(_Quiet, directory=str(directory))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        httpd.shutdown()
        httpd.server_close()


@contextmanager
def _headless():
    exe = _find_browser()
    if not exe:
        pytest.skip("нет headless-браузера (Chrome/Edge/Chromium): ENV-104 проверен структурно")
    with tempfile.TemporaryDirectory(prefix="env26-", ignore_cleanup_errors=True) as profile:
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        # --no-sandbox: страница грузит только локальную статику бандла, а в ограниченном Job-объекте
        # (CI, агентские песочницы Windows) брокер песочницы Chrome падает на старте (0x80000003).
        proc = subprocess.Popen(
            [exe, "--headless=new", "--no-sandbox", f"--remote-debugging-port={port}", f"--user-data-dir={profile}",
             "--no-first-run", "--no-default-browser-check", "--disable-gpu", "--disable-extensions",
             "--window-size=1280,900", "about:blank"],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            base = f"http://127.0.0.1:{port}"
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # локальный порт — мимо прокси
            deadline = time.monotonic() + 30
            while True:
                try:
                    opener.open(base + "/json/version", timeout=2).read()
                    break
                except OSError:
                    if time.monotonic() > deadline:
                        pytest.skip(f"браузер не поднялся: {exe}")
                    time.sleep(0.2)
            target = json.loads(opener.open(
                urllib.request.Request(base + "/json/new?about:blank", method="PUT"), timeout=10).read())
            cdp = _CDP(target["webSocketDebuggerUrl"])
            for domain in ("Network", "Page", "Runtime"):
                cdp.call(f"{domain}.enable")
            yield cdp
        finally:
            try:
                proc.terminate()  # браузер закрывает своих детей сам
                proc.wait(timeout=10)
            except (OSError, subprocess.SubprocessError):
                pass
            if os.name == "nt":  # контрольное снятие дерева, если браузер ещё жив
                subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], timeout=15,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
            if proc.poll() is None:
                proc.kill()


def _evaluate(cdp, expression, timeout=60):
    res = cdp.call("Runtime.evaluate", {"expression": expression, "returnByValue": True}, timeout=timeout)
    if "exceptionDetails" in res:
        detail = res["exceptionDetails"]
        raise AssertionError(f"ошибка в странице: {detail.get('text')} "
                             f"{(detail.get('exception') or {}).get('description', '')}")
    return res["result"].get("value")


def _wait(cdp, expression, timeout=60):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            if _evaluate(cdp, expression, timeout=10):
                return True
        except (AssertionError, RuntimeError, ConnectionError, OSError, socket.timeout):
            pass  # страница ещё грузится или меняет контекст
        time.sleep(0.05)
    return False


DOM_SNAPSHOT = r"""(() => {
  const app = document.getElementById('app');
  const hints = ['▶', '■ прервать', '⟳', 'исполнено сейчас', 'расчёт идёт', 'Ядро не запущено',
                 'исполняется…', 'нажмите ▶'];
  return {
    cells: app.querySelectorAll('.cell').length,
    codeCells: app.querySelectorAll('.cell-code').length,
    buttons: Array.from(document.querySelectorAll('button')).map((b) => (b.className || b.id) + ': ' + b.textContent.trim().slice(0, 40)),
    runNodes: document.querySelectorAll('button.run-button, button.run-restart, button.widget-run, .run-bar, .run-mark, .outputs.live, .kernel-strip, .kernel-btn').length,
    kernelStrip: !!document.getElementById('kernel-strip'),
    hints: hints.filter((t) => document.body.innerText.includes(t)),
    interactiveMarks: Array.from(document.querySelectorAll('.interactive-mark')).map((m) => m.textContent),
    stubs: Array.from(document.querySelectorAll('.widget-stub')).map((d) => d.textContent),
    precards: document.querySelectorAll('.outputs.precalc').length,
    controls: Array.from(document.querySelectorAll('input.precalc-range, select.precalc-select, input.precalc-check')).map((c) => c.tagName.toLowerCase() + '.' + c.className),
    bg: getComputedStyle(document.body).backgroundColor,
  };
})()"""

FRAME_STATE = r"""(() => {
  const card = document.querySelector('.outputs.precalc');
  const media = card.querySelector('.precalc-media');
  const imgs = Array.from(media.querySelectorAll('img'));
  return {
    label: card.querySelector('output') ? card.querySelector('output').textContent : null,
    srcs: imgs.map((i) => i.getAttribute('src')),
    loaded: imgs.map((i) => i.complete && i.naturalWidth > 0),
  };
})()"""

# Двигает ось первой карточки на `delta` шагов (от края — в другую сторону) и возвращает состояние до.
MOVE_CONTROL = r"""(() => {
  const card = document.querySelector('.outputs.precalc');
  const ctl = card.querySelector('input.precalc-range, select.precalc-select, input.precalc-check');
  const k0 = parseInt(ctl.value, 10);
  const max = ctl.max === '' ? ctl.options.length - 1 : parseInt(ctl.max, 10);
  let k = k0 + %d;
  if (k > max || k < 0) k = k0 - %d;
  ctl.value = String(k);
  ctl.dispatchEvent(new Event(ctl.tagName === 'SELECT' ? 'change' : 'input', { bubbles: true }));
  return k;
})()"""

LIGHT_LOADED = "(() => { const i = document.querySelector('.outputs.precalc img.figure-svg-light'); return !!i && i.complete && i.naturalWidth > 0; })()"
DARK_LOADED = "(() => { const i = document.querySelector('.outputs.precalc img.figure-svg-dark'); return !!i && i.complete && i.naturalWidth > 0; })()"

THEME_TO = r"""(() => {
  const root = document.documentElement, btn = document.getElementById('btn-theme');
  for (let k = 0; k < 4 && root.getAttribute('data-theme') !== %s; k += 1) btn.click();
  return root.getAttribute('data-theme');
})()"""

THEME_FACTS = r"""(() => {
  const shown = (sel) => { const e = document.querySelector(sel); return e ? getComputedStyle(e).display : null; };
  return { theme: document.documentElement.getAttribute('data-theme'), bg: getComputedStyle(document.body).backgroundColor,
           light: shown('.outputs.precalc img.figure-svg-light'), dark: shown('.outputs.precalc img.figure-svg-dark') };
})()"""

CARD_HTML = r"""(() => {
  const card = document.querySelector('.outputs.precalc');
  return card ? card.outerHTML.slice(0, 2500) : null;
})()"""

CODE_CELL_HTML = r"""(() => {
  const cell = document.querySelector('.cell-code');
  if (!cell) return null;
  const clone = cell.cloneNode(true);
  clone.querySelectorAll('pre, code').forEach((n) => { n.textContent = '…'; });
  return clone.outerHTML.slice(0, 1500);
})()"""


def kernel_requests(urls, origin):
    """ENV-104: запросы не к раздающему бандл источнику и запросы к ядру (пусто — инвариант выполнен)."""
    netloc = urllib.parse.urlsplit(origin).netloc
    return [u for u in urls
            if urllib.parse.urlsplit(u).scheme not in ("data", "blob", "about")
            and (urllib.parse.urlsplit(u).netloc != netloc or urllib.parse.urlsplit(u).scheme != "http"
                 or any(t in u for t in KERNEL_URL_PARTS))]


def _settle(cdp, seconds=1.0, limit=10):
    """Ждёт, пока поток запросов не затихнет на `seconds` (графики, кадры соседей)."""
    seen, quiet, t0 = len(cdp.urls()), 0.0, time.monotonic()
    while time.monotonic() - t0 < limit:
        n = len(cdp.urls())
        if n == seen:
            quiet += 0.2
            if quiet >= seconds:
                return
        else:
            quiet = 0.0
        seen = n
        time.sleep(0.2)


def _move(cdp, delta):
    """Двигает ползунок и ждёт готовности нового кадра: {from, to, ms, state} (ms — от подстановки до готовности)."""
    before = _evaluate(cdp, FRAME_STATE)
    t0 = time.monotonic()
    k = _evaluate(cdp, MOVE_CONTROL % (delta, delta))
    ok = _wait(cdp, LIGHT_LOADED, 10)
    ms = round((time.monotonic() - t0) * 1000)
    assert ok, "новый кадр не загрузился"
    time.sleep(0.15)  # подстановка синхронна, src уже новый — добираем завершение пары dark
    return {"from": before, "to": k, "ms": ms, "state": _evaluate(cdp, FRAME_STATE)}


def headless_report(env_dir, slug=SLUG, shots_dir=None):
    """Загружает read.html#<slug> из каталога бандла в headless-браузер: запросы, DOM, смена кадра, темы."""
    with _static_server(env_dir) as origin, _headless() as cdp:
        cdp.call("Page.navigate", {"url": f"{origin}/read.html#{slug}"})
        assert _wait(cdp, "document.readyState === 'complete' && document.querySelectorAll('#app .cell').length > 0"), \
            "страница чтения не отрисовалась"
        _settle(cdp)
        report = {"url": f"read.html#{slug}", "dom": _evaluate(cdp, DOM_SNAPSHOT)}
        report["card_html"] = _evaluate(cdp, CARD_HTML)
        report["code_cell_html"] = _evaluate(cdp, CODE_CELL_HTML)

        # Тема при открытии — системная (в headless может быть тёмной): фиксируем светлую явно, чтобы
        # проверить обе темы по переключателю, а не по случаю.
        report["themes"] = {"start": _evaluate(cdp, THEME_FACTS)}
        _evaluate(cdp, THEME_TO % "'light'")
        _settle(cdp, seconds=0.6)
        report["themes"]["light"] = _evaluate(cdp, THEME_FACTS)

        # Шаг 1 — соседний кадр (предзагружен при сборке карточки): подстановка мгновенная.
        report["move_near"] = _move(cdp, 1)
        # Шаг 2 — дальний кадр (соседи предзагружаются на ±1, +3 не предзагружался): после движения
        # страница сама запрашивает новый файл.
        seen = cdp.urls()
        report["move_far"] = _move(cdp, 3)
        _settle(cdp)
        report["far_new_requests"] = [u for u in cdp.urls() if u not in seen]
        if shots_dir:
            Path(shots_dir).mkdir(parents=True, exist_ok=True)
            _evaluate(cdp, "document.querySelector('.outputs.precalc').scrollIntoView({ block: 'center' })")
            shot = cdp.call("Page.captureScreenshot", {"format": "png"}, timeout=60)
            (Path(shots_dir) / f"env26-read-{slug}-slider.png").write_bytes(base64.b64decode(shot["data"]))

        dark_pref = _evaluate(cdp, THEME_TO % "'dark'")
        _settle(cdp, seconds=0.6)
        dark_ok = _wait(cdp, DARK_LOADED, 10)
        report["themes"]["dark"] = _evaluate(cdp, THEME_FACTS)
        report["themes"]["dark_loaded"] = dark_ok
        if shots_dir:
            shot = cdp.call("Page.captureScreenshot", {"format": "png"}, timeout=60)
            (Path(shots_dir) / f"env26-read-{slug}-dark.png").write_bytes(base64.b64decode(shot["data"]))
        report["themes"]["back"] = _evaluate(cdp, THEME_TO % "'light'")
        _settle(cdp)

        urls = cdp.urls()
        report["requests"] = urls
        report["kernel_requests"] = kernel_requests(urls, origin)
        report["http_failures"] = [f for f in cdp.http_failures() if not f[1].endswith("/favicon.ico")]
        report["js_exceptions"] = cdp.exceptions()
    return report


def test_env104_headless_read_makes_no_kernel_requests_slider_changes_frame(built_site):
    """ENV-104 (исполняемая часть): read.html#l06 — нет узлов запуска и подсказок, 0 запросов к ядру,
    ползунок предрасчитанных кадров меняет кадр (дальний кадр — GET статики, готов сразу), темы работают."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    env_dir = built_site.out / "env"
    rep = headless_report(env_dir, shots_dir=os.environ.get("ENV26_SHOTS_DIR"))
    dom = rep["dom"]
    assert dom["cells"] > 0 and dom["codeCells"] > 0
    assert dom["runNodes"] == 0 and not dom["kernelStrip"]
    assert dom["hints"] == [], dom["hints"]
    for button in dom["buttons"]:
        assert "run" not in button and "\u25b6" not in button, button

    assert rep["kernel_requests"] == [], rep["kernel_requests"]
    assert rep["http_failures"] == [], rep["http_failures"]
    assert rep["js_exceptions"] == [], rep["js_exceptions"]
    assert all(u.startswith(("http://", "data:", "blob:")) for u in rep["requests"])
    assert any(u.endswith("/manifest.json") for u in rep["requests"])  # журнал не пуст: чтение грузит статику

    # Слайдер: кадр по умолчанию на месте; движение ползунка меняет кадр сразу (файл соседа предзагружен),
    # дальний кадр страница запрашивает сама — у раздающего бандл источника, и это файл бандла.
    near, far = rep["move_near"], rep["move_far"]
    assert near and far, "в занятии нет слайдера предрасчитанного интерактива"
    assert dom["precards"] >= 1 and dom["controls"], dom
    assert near["ms"] < 2000, near  # «меняются сразу»: сосед предзагружен, кадр подставляется без запроса к ядру
    for step in (near, far):
        before, after = step["from"], step["state"]
        assert before["label"] != after["label"] or before["srcs"] != after["srcs"], step
    new = [s for s in far["state"]["srcs"] if s not in near["state"]["srcs"]]
    assert len(new) == 2, (near["state"], far["state"])  # пара light/dark дальнего кадра
    for src in new:
        path = urllib.parse.urlsplit(src).path.lstrip("/")
        assert (env_dir / path).is_file(), src  # кадр лежит в бандле — это статика
    asked = [u for u in rep["far_new_requests"] if any(urllib.parse.urlsplit(u).path.endswith("/" + s.lstrip("./")) for s in new)]
    assert asked, (new, rep["far_new_requests"])

    # Темы: переключатель ставит data-theme light/dark и меняет палитру; пара кадров light/dark
    # выбирается темой, тёмный кадр загружен.
    themes = rep["themes"]
    assert themes["light"]["theme"] == "light" and themes["dark"]["theme"] == "dark", themes
    assert themes["light"]["bg"] != themes["dark"]["bg"], themes
    assert themes["dark_loaded"], "тёмный кадр не загрузился"
    assert themes["light"]["light"] != "none" and themes["light"]["dark"] == "none", themes["light"]
    assert themes["dark"]["light"] == "none" and themes["dark"]["dark"] != "none", themes["dark"]
    assert themes["back"] == "light", themes
