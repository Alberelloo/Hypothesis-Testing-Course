"""Запуск ядра «Лектория» одной командой (specs/ENV-02.md §A, ADR 0037).

`python env/serve.py` поднимает `jupyter_server` на 127.0.0.1 (токен — `secrets.token_urlsafe(32)`),
раздаёт бандл статическим сервером и открывает «Лекторий» — главную страницу, а с `--slug l06`
сразу занятие в режиме чтения. `Ctrl+C` останавливает сервер и ядро.

Поверхность закрыта конфигом `env/jupyter_config.py`: только loopback, терминалы выключены,
содержимое read-only, cwd ядра — копия занятия в бандле.

Ядра получают inline-бэкенд matplotlib (`MPLBACKEND=module://matplotlib_inline.backend_inline`,
ENV-20): в образе тестов задан `MPLBACKEND=Agg`, и с ним `plt.show()` в ядре ничего не выводит.
Окружение самого контейнера/сервера не меняется — только env дочернего процесса `jupyter_server`,
который наследуют ядра.

Флаги (для тестов/CI): `--root DIR` (бандл), `--port N` (8765; 0 — свободный), `--token T`,
`--ip IP` (иное, чем loopback → rc != 0), `--no-browser`, `--no-static`.
"""
import argparse
import json
import os
import secrets
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

import jupyter_config

READY = "LECTORIUM_READY"
STATIC = "LECTORIUM_STATIC"
INLINE_BACKEND = "module://matplotlib_inline.backend_inline"


def kernel_env(base=None):
    """Окружение дочернего `jupyter_server` (его наследуют ядра): копия `base` с inline-бэкендом matplotlib.

    `base` — по умолчанию `os.environ`; сам словарь не меняется (ENV-20).
    """
    env = dict(os.environ if base is None else base)
    env["MPLBACKEND"] = INLINE_BACKEND
    return env


def _free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _status_ok(port, token, timeout=2.0):
    try:
        with urlopen(f"http://127.0.0.1:{port}/api/status?token={token}", timeout=timeout) as r:
            return r.status == 200
    except (URLError, OSError):
        return False


def _wait_ready(port, token, timeout=45.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if _status_ok(port, token):
            return True
        time.sleep(0.2)
    return False


def _static_server(root, port):
    handler = lambda *a, **kw: SimpleHTTPRequestHandler(*a, directory=str(root), **kw)
    httpd = ThreadingHTTPServer(("127.0.0.1", port), handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd


def main(argv=None):
    p = argparse.ArgumentParser(description="Лекторий: локальное ядро jupyter_server + статический бандл")
    p.add_argument("--root", default=jupyter_config.default_root(),
                   help="каталог бандла (по умолчанию site_build/env)")
    p.add_argument("--port", type=int, default=jupyter_config.DEFAULT_PORT, help="порт ядра (0 — свободный)")
    p.add_argument("--token", default=None, help="токен (по умолчанию secrets.token_urlsafe(32))")
    p.add_argument("--ip", default="127.0.0.1", help="адрес ядра (только loopback)")
    p.add_argument("--slug", default=None, help="занятие для открытия в режиме чтения (например l06)")
    p.add_argument("--no-browser", action="store_true", help="не открывать браузер")
    p.add_argument("--no-static", action="store_true", help="не раздавать бандл статическим сервером")
    args = p.parse_args(argv)

    if args.ip not in jupyter_config.LOOPBACK_IPS:
        print(f"serve.py: ip={args.ip!r} вне loopback {jupyter_config.LOOPBACK_IPS} (ENV-46)", file=sys.stderr)
        return 2

    root = Path(args.root).resolve()
    if not (root / "manifest.json").is_file():
        print(f"serve.py: бандл не найден в {root} — сначала соберите сайт (python site/build_site.py)",
              file=sys.stderr)
        return 1

    port = args.port if args.port else _free_port()
    token = args.token or secrets.token_urlsafe(32)

    cfg = root / "jupyter_server_config.py"
    settings = jupyter_config.write_config(cfg, root_dir=str(root), port=port, token=token)

    # server.json: конфиг для браузерного клиента (ip/port/token; ядро создаётся клиентом).
    (root / "server.json").write_text(
        json.dumps({"ip": "127.0.0.1", "port": port, "token": token}, ensure_ascii=False, indent=1),
        encoding="utf-8")

    proc = subprocess.Popen(
        [sys.executable, "-m", "jupyter_server", "--config", str(cfg)],
        cwd=str(Path(__file__).resolve().parent.parent),
        env=kernel_env(),  # ENV-20: ядра получают inline-бэкенд matplotlib
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding="utf-8",
    )

    if not _wait_ready(port, token):
        print("serve.py: jupyter_server не поднялся за отведённое время", file=sys.stderr)
        proc.terminate()
        return 1

    print(f"{READY} {json.dumps({'ip': '127.0.0.1', 'port': port, 'token': token, 'root': str(root)})}",
          flush=True)

    static_port = None
    httpd = None
    if not args.no_static:
        static_port = _free_port()
        httpd = _static_server(root, static_port)
        url = f"http://127.0.0.1:{static_port}/"
        print(f"{STATIC} {url}", flush=True)
        if not args.no_browser:
            # ENV-20: режим один — чтение. С --slug открывается занятие, без него — главная.
            webbrowser.open(f"{url}read.html#{args.slug}" if args.slug else url)

    try:
        # Показываем хвост лога jupyter_server на stderr, чтобы Ctrl+C и ошибки были видны.
        for line in proc.stdout:
            print(line, end="", file=sys.stderr)
    except KeyboardInterrupt:
        pass
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
        if httpd is not None:
            httpd.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
