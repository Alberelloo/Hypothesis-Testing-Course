"""ENV-20 — один режим «Читать» + устойчивый запуск ядра «Лектория».

Постановка — бриф ведущего (specs/ENV-20.md нет); решение заказчика: «Убрать режим вести и оставить
только читать — просто по нажатию на название занятия открывается, а не по отдельной кнопке, и там всё
можно интерактивно запустить». Инварианты ENV-84/ENV-85 — из IMPROVEMENT-BACKLOG.md (ENV-20);
ENV-97/ENV-98 продолжают ENV-серию (86–92 заняты ENV-13/ENV-14, 93–96 зарезервированы ENV-21).

  ENV-84  структурный  на главной нет действия «Вести»; заголовок занятия — ссылка на read.html#<slug>;
                         все занятия главной (24) открываются по названию; отдельных кнопок нет.
  ENV-85  контентный  после `python site/build_site.py` ранее записанный `server.json` остаётся на месте
                         (sha256 до/после равен); в свежей сборке файла нет.
  ENV-97  структурный  env/serve.py передаёт дочернему jupyter_server окружение с inline-бэкендом
                         matplotlib (MPLBACKEND=module://matplotlib_inline.backend_inline), не меняя
                         окружение самого сервера/контейнера; открывает чтение, а не окна ведущего/аудитории.
          исполняемый  serve.py в окружении с MPLBACKEND=Agg (образ тестов): ядро возвращает inline-бэкенд,
                         plt.show() присылает image/png по iopub; контроль — jupyter_server с унаследованным
                         Agg картинку не присылает (проверка различает поведение, а не умолчание ipykernel).
  ENV-98  структурный  чтение — единый интерфейс: ▶ на всех code-ячейках (одиночные, группы, решения),
                         ядро поднимается при первом ▶ (при открытии страницы ядро не запускается), догон
                         auto-ячеек до нажатой ячейки, ?kernel=off и ?autorun=1; presenter/audience остаются
                         в бандле как служебные страницы и ниоткуда не открываются; CSP не тронут; новых
                         зависимостей нет.

Только stdlib + pytest (+ websocket-client для исполняемых); браузер и Node не запускаются.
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
import urllib.request
from pathlib import Path

import pytest

from exec_helpers import ROOT, build_site

INLINE_BACKEND = "module://matplotlib_inline.backend_inline"
LESSONS = 24


def _src(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def _sha256(data):
    return hashlib.sha256(data).hexdigest()


def _csp(html):
    m = re.search(r'Content-Security-Policy" content="([^"]+)"', html)
    assert m, "нет CSP"
    return m.group(1)


def _load_env_module(name, rel):
    """Модуль из env/ с импортами соседей по каталогу (serve.py импортирует jupyter_config) — stdlib-only."""
    sys.path.insert(0, str(ROOT / "env"))
    try:
        spec = importlib.util.spec_from_file_location(name, str(ROOT / rel))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.path.pop(0)
    return mod


# ---------------------------------------------------------------- ENV-84 (главная: один режим)

def test_env84_main_single_read_mode_title_is_link(built_site):
    """На главной нет «Вести»; название каждого занятия — ссылка read.html#<slug>; кнопок открытия нет."""
    env_dir = built_site.out / "env"
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    manifest = json.loads((env_dir / "manifest.json").read_text(encoding="utf-8"))
    lessons = manifest["lessons"]
    assert len(lessons) == LESSONS
    by_slug = {l["slug"]: l for l in lessons}

    js = _src("env", "js", "index.js")
    # Действия «Читать»/«Вести» убраны целиком (вместе с классами .lesson-action*).
    assert "Вести" not in js and "'Читать'" not in js and "lesson-action" not in js
    assert "presenter.html" not in js and "audience.html" not in js
    # Название занятия — элемент <a class="lesson-title"> с href read.html#<slug>; других ссылок на
    # открытие занятия нет — по названию открывается каждое занятие каждого блока.
    link_expr = "title.href = 'read.html#' + l.slug"
    assert link_expr in js
    assert "title.className = 'lesson-title'" in js
    assert "createElement('a')" in js
    # В коде это единственная ссылка на чтение: отдельной кнопки «Открыть»/«Читать» нет.
    assert re.findall(r"""['"]read\.html#['"]""", js) == ["'read.html#'"]
    assert "manifest.blocks" in js and "l.hours" in js

    css = _src("env", "css", "app.css")
    assert "a.lesson-title {" in css and "lesson-action" not in css

    # Та же логика на данных манифеста: ссылка строится для каждого занятия каждого блока — 24 из 24.
    linked = ["read.html#" + by_slug[s]["slug"] for b in manifest["blocks"] for s in b["slugs"] if s in by_slug]
    assert len(linked) == LESSONS and len(set(linked)) == LESSONS
    assert set(linked) == {"read.html#" + l["slug"] for l in lessons}

    # Бандл несёт те же исходники (копия дословно), страницы среды — без «Вести».
    assert (env_dir / "js" / "index.js").read_text(encoding="utf-8") == js
    assert (env_dir / "css" / "app.css").read_text(encoding="utf-8") == css
    for rel in ("index.html", "read.html", "js/index.js", "js/read.js"):
        text = (env_dir / rel).read_text(encoding="utf-8")
        assert "Вести" not in text, rel
        assert "presenter.html" not in text and "audience.html" not in text, rel


# ---------------------------------------------------------------- ENV-85 (server.json переживает сборку)

def test_env85_server_json_survives_rebuild(tmp_path):
    """Свежая сборка без server.json; записанный serve.py файл остаётся на месте после пересборки (sha256)."""
    dest = tmp_path / "site_build"
    first = build_site(ROOT, dest=dest)
    assert first.proc.returncode == 0, first.proc.stderr[-2000:]
    target = dest / "env" / "server.json"
    assert not target.exists(), "в свежей сборке server.json быть не должно — его пишет env/serve.py"
    assert "lessons: 24" in first.proc.stdout

    payload = json.dumps({"ip": "127.0.0.1", "port": 8765, "token": "env85-token"}).encode("utf-8")
    target.write_bytes(payload)
    before = _sha256(target.read_bytes())

    again = build_site(ROOT, dest=dest)  # python site/build_site.py в тот же каталог
    assert again.proc.returncode == 0, again.proc.stderr[-2000:]
    assert target.is_file(), "пересборка удалила server.json"
    assert _sha256(target.read_bytes()) == before
    assert "lessons: 24" in again.proc.stdout
    # Сборка при этом полноценная: бандл на месте.
    manifest = json.loads((dest / "env" / "manifest.json").read_text(encoding="utf-8"))
    assert len(manifest["lessons"]) == LESSONS


# ---------------------------------------------------------------- ENV-97 (inline-бэкенд matplotlib)

def test_env97_serve_passes_inline_backend_to_kernel_process():
    """serve.py: Popen(jupyter_server) получает env=kernel_env(); kernel_env не меняет переданное окружение."""
    serve = _src("env", "serve.py")
    assert f'INLINE_BACKEND = "{INLINE_BACKEND}"' in serve
    assert "def kernel_env(base=None):" in serve
    assert "env = dict(os.environ if base is None else base)" in serve
    assert 'env["MPLBACKEND"] = INLINE_BACKEND' in serve
    # Окружение самого сервера/контейнера не меняется: присваиваний в os.environ нет.
    assert not re.search(r"os\.environ\[[^\]]+\]\s*=", serve)
    assert not re.search(r"os\.environ\.(pop|clear|update|setdefault)\(", serve)
    # Единственный дочерний процесс — jupyter_server, и запускается он с этим окружением.
    popen = re.search(r'subprocess\.Popen\(\s*\[sys\.executable, "-m", "jupyter_server".*?\)\n', serve, re.S)
    assert popen, "не найден запуск jupyter_server"
    assert "env=kernel_env()" in popen.group(0)
    assert serve.count("subprocess.Popen(") == 1
    # serve.py открывает чтение (главную или read.html#<slug>), а не окна ведущего и аудитории.
    assert 'webbrowser.open(f"{url}read.html#{args.slug}" if args.slug else url)' in serve
    assert "presenter.html" not in serve and "audience.html" not in serve

    # Поведение kernel_env — на выполненном модуле.
    serve_mod = _load_env_module("lectorium_serve", "env/serve.py")
    base = {"MPLBACKEND": "Agg", "PATH": "/usr/bin", "HOME": "/home/x"}
    env = serve_mod.kernel_env(base)
    assert env["MPLBACKEND"] == INLINE_BACKEND
    assert env["PATH"] == "/usr/bin" and env["HOME"] == "/home/x" and len(env) == 3
    assert base == {"MPLBACKEND": "Agg", "PATH": "/usr/bin", "HOME": "/home/x"}, "исходное окружение изменено"
    assert env is not base
    assert serve_mod.kernel_env({"MPLBACKEND": "Agg"}) == {"MPLBACKEND": INLINE_BACKEND}
    assert serve_mod.kernel_env({}) == {"MPLBACKEND": INLINE_BACKEND}


def _free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _spawn_serve(bundle, extra_env):
    """serve.py на свободном порту с окружением os.environ + extra_env (как фикстура server в ENV-43…52)."""
    proc = subprocess.Popen(
        [sys.executable, str(ROOT / "env" / "serve.py"), "--root", str(bundle),
         "--port", "0", "--no-browser", "--no-static"],
        cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, encoding="utf-8", start_new_session=True,
        env={**os.environ, **extra_env},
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
    return proc, {"url": f"http://127.0.0.1:{info['port']}", "port": info["port"], "token": info["token"]}


def _stop_proc(proc):
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
    except (ProcessLookupError, OSError):
        proc.terminate()
    try:
        proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        proc.kill()


def _kernel_outputs(server, code):
    """Код в новом ядре → (поток stdout, есть ли image/png в display_data, статус ответа, ошибки)."""
    from test_ENV02 import KernelClient, _create_kernel

    client = KernelClient(server, _create_kernel(server))
    try:
        outputs, reply = client.execute(code, timeout=180)
    finally:
        client.close()
    assert reply is not None and reply["content"]["status"] == "ok", reply
    stream = "".join(m["content"]["text"] for m in outputs
                     if m["msg_type"] == "stream" and m["content"].get("name") == "stdout")
    pngs = [m for m in outputs if m["msg_type"] == "display_data" and "image/png" in m["content"]["data"]]
    errors = [m for m in outputs if m["msg_type"] == "error"]
    return stream, pngs, errors


SHOW_PLOT = (
    "import matplotlib\n"
    "import matplotlib.pyplot as plt\n"
    "print('BACKEND', matplotlib.get_backend())\n"
    "plt.plot([0, 1], [0, 1])\n"
    "plt.show()\n"
)


@pytest.mark.slow
def test_env97_kernel_in_agg_environment_shows_plots(built_site):
    """В окружении с MPLBACKEND=Agg ядро serve.py даёт inline-бэкенд, и plt.show() присылает image/png.

    Дефект стенда: с унаследованным Agg plt.show() в ядре — no-op, график после ▶ не появлялся.
    serve.py запускается отдельным процессом с Agg в окружении — независимо от окружения хоста.
    """
    pytest.importorskip("websocket")
    proc, server = _spawn_serve(built_site.out / "env", {"MPLBACKEND": "Agg"})
    try:
        stream, pngs, errors = _kernel_outputs(server, SHOW_PLOT)
    finally:
        _stop_proc(proc)
    assert f"BACKEND {INLINE_BACKEND}" in stream, stream
    assert pngs, "plt.show() не прислал image/png — ядро работает с неинтерактивным бэкендом"
    assert all(len(m["content"]["data"]["image/png"]) > 1000 for m in pngs)
    assert not errors, errors


@pytest.mark.slow
def test_env97_control_inherited_agg_backend_makes_show_a_noop(built_site):
    """Контроль к предыдущей проверке: jupyter_server, запущенный прежним способом — с унаследованным
    MPLBACKEND=Agg (конфиг A, без kernel_env), — даёт ядро с бэкендом agg, и plt.show() картинку не
    присылает. Значит, тест выше проверяет inline-бэкенд от serve.py, а не умолчание ipykernel."""
    pytest.importorskip("websocket")
    cfg_mod = _load_env_module("lectorium_jupyter_config", "env/jupyter_config.py")
    bundle = built_site.out / "env"
    cfg = bundle / "jupyter_server_config_env97_control.py"
    port, token = _free_port(), "env97-control-token"
    cfg_mod.write_config(cfg, root_dir=str(bundle), port=port, token=token)
    proc = subprocess.Popen(
        [sys.executable, "-m", "jupyter_server", "--config", str(cfg)],
        cwd=str(ROOT), env={**os.environ, "MPLBACKEND": "Agg"},
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True,
    )
    try:
        deadline = time.monotonic() + 120
        while True:
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/status?token={token}", timeout=2) as r:
                    if r.status == 200:
                        break
            except OSError:
                pass
            assert proc.poll() is None and time.monotonic() < deadline, "jupyter_server (контроль) не поднялся"
            time.sleep(0.2)
        stream, pngs, errors = _kernel_outputs(
            {"url": f"http://127.0.0.1:{port}", "port": port, "token": token}, SHOW_PLOT)
    finally:
        _stop_proc(proc)
        cfg.unlink(missing_ok=True)
    assert stream.strip().splitlines()[-1:] == ["BACKEND Agg"], stream  # matplotlib вернул унаследованный Agg
    assert not pngs, "с Agg plt.show() не должен давать картинку — контроль не различает бэкенды"
    assert not errors, errors


# ---------------------------------------------------------------- ENV-98 (чтение — единый интерфейс)

def test_env98_read_mode_is_the_single_interface(built_site):
    """▶ на всех code-ячейках, ядро при первом ▶, догон, ?kernel=off, ?autorun=1; CSP и зависимости не тронуты."""
    env_dir = built_site.out / "env"
    rjs = _src("env", "js", "read.js")
    html = _src("env", "read.html")

    # ▶: панель запуска рендера (runControls) + панели для групп кода и решений, где рендер их не ставит.
    assert "runControls: true" in rjs and "onRun: runCell" in rjs and "onRestart: restartKernel" in rjs
    assert "function addRunBars(container) {" in rjs and "renderCellList(container, data, indices, renderOpts());\n  addRunBars(container);" in rjs
    assert "btn.addEventListener('click', () => runCell(i));" in rjs

    # Одно ядро, общий исполнитель и очередь kernel.js, живые виджеты widgets.js — без новых зависимостей.
    assert sorted(re.findall(r"from '([^']+)'", rjs)) == ["./kernel.js", "./render.js", "./theme.js", "./widgets.js"]
    for token in ("new Kernel(srv)", "new RunQueue(execRead)", "executeWithLimit(kernel, cell.source, CELL_LIMIT_MS)",
                  "new WidgetRuntime(k, widgetHost)", "const CELL_LIMIT_MS = 300 * 1000"):
        assert token in rjs, token

    # Ядро поднимается при первом ▶ (⟳): из main() и из загрузки страницы ядро не трогается.
    main_body = rjs[rjs.index("async function main() {"):]
    for token in ("ensureKernel(", "startKernel(", "new Kernel(", "serverFor("):
        assert token not in main_body, token
    assert len(re.findall(r"await ensureKernel\(\)", rjs)) == 2  # исполнитель (▶, ?autorun=1) и ⟳
    assert rjs.count("k.start(slug())") == 1 and "await k.start(slug())" in rjs
    assert "function kernelOff() { return PARAMS.get('kernel') === 'off'; }" in rjs
    assert "if (PARAMS.get('autorun') === '1' && !kernelOff()) requestRun(autoIndices(), true);" in rjs
    assert "requestRun(autoIndices(), true)" not in rjs.replace(
        "if (PARAMS.get('autorun') === '1' && !kernelOff()) requestRun(autoIndices(), true);", "")

    # Догон: auto-ячейки от начала занятия до слайда нажатой ячейки без живого результата + сама ячейка.
    # Ошибка — не результат (упавшая, в т.ч. прерванная ■, auto-ячейка перед нажатой исполняется заново).
    assert "const hasResult = (k) => liveOutputs[k] !== undefined && !(runStates[k] && runStates[k].status === 'error');" in rjs
    assert "pendingAutoCells(data, hasResult, 0, to)" in rjs
    assert "pending.sort((a, b) => a - b);" in rjs
    assert "requestRun(pending, false);" in rjs

    # Уход со страницы останавливает ядро читателя — и то, что ещё поднималось (иначе сирота на сервере).
    assert "pagehide" in rjs and "if (kernel) kernel.shutdown()" in rjs
    assert "if (pageHidden) await k.shutdown()" in rjs

    # Полоса ядра над текстом: читатель видит, что идёт догон (сколько ячеек в очереди), и может
    # остановить расчёт (■) или поднять новое ядро (⟳). До первого ▶ полосы нет — чтение статично.
    for token in ("function updateStrip() {", "function interruptKernel() {", "strip.hidden = !msg;",
                  "document.getElementById('btn-interrupt').addEventListener('click', interruptKernel);",
                  "document.getElementById('btn-restart').addEventListener('click', restartKernel);"):
        assert token in rjs, token
    for token in ("id=\"kernel-strip\"", "id=\"kernel-notice\"", "id=\"btn-interrupt\"", "id=\"btn-restart\""):
        assert token in html, token

    # read.html: AMD-загрузчик виджетов (как presenter.html); CSP тот же, что у служебных страниц.
    assert '<script src="vendor/jupyter/require.js"></script>' in html
    assert _csp(html) == _csp(_src("env", "presenter.html")) == _csp(_src("env", "audience.html"))
    assert not re.search(r"<script(?![^>]*\bsrc=)[^>]*>", html)

    # Служебные страницы остаются в бандле; бандл несёт те же исходники чтения.
    for name in ("presenter.html", "audience.html", "js/presenter.js", "js/audience.js", "js/read.js", "read.html"):
        assert (env_dir / name).is_file(), name
    assert (env_dir / "js" / "read.js").read_text(encoding="utf-8") == rjs
    assert (env_dir / "read.html").read_text(encoding="utf-8") == html
    assert (env_dir / "vendor" / "jupyter" / "require.js").is_file()
