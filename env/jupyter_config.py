"""Конфиг ядра «Лектория» — `jupyter_server` (specs/ENV-02.md §A, ADR 0037).

Поверхность закрыта конфигом (ADR 0034 D1/D8):
- `ip = 127.0.0.1` — только loopback; иной адрес отклоняет `serve.py` (ENV-46);
- `token = secrets.token_urlsafe(32)` на запуск, `password` выключен, `allow_remote_access = False`;
- терминалы выключены (`jupyter_server_terminals`), `open_browser = False`;
- `ContentsManager.pre_save_hook` — отказ: содержимое только читается (ENV-6, ENV-45);
- `root_dir` — бандл (`<OUT>/env`), ядро работает в копии занятия, не в репозитории.
"""
import os
from pathlib import Path

DEFAULT_PORT = 8765

# Закрытая поверхность: только loopback (ENV-46).
LOOPBACK_IPS = ("127.0.0.1", "localhost", "::1")


def default_root():
    """Бандл среды: `SITE_BUILD_DIR/env`, иначе `site_build/env` (ENV-01 §A)."""
    base = os.environ.get("SITE_BUILD_DIR") or str(Path(__file__).resolve().parent.parent / "site_build")
    return str(Path(base) / "env")


def refuse_save(model, path, **kwargs):
    """`ContentsManager.pre_save_hook`: среда только читает, запись в бандл запрещена (ADR 0034 ENV-6).

    Должен бросать `tornado.web.HTTPError`: jupyter_server перехватывает и логирует прочие
    исключения в pre-save-хуке («unhandled errors don't prevent saving»), а HTTPError — пробрасывает
    и отклоняет сохранение.
    """
    from tornado.web import HTTPError

    raise HTTPError(403, "«Лекторий» открыт только для чтения: сохранение в бандл запрещено")


def server_settings(root_dir=None, port=DEFAULT_PORT, token=None):
    """Трейтлет-настройки `ServerApp` (dict); токен и порт задаёт `serve.py` на запуск."""
    import secrets

    root_dir = root_dir or default_root()
    token = token or secrets.token_urlsafe(32)
    return {
        "ip": "127.0.0.1",
        "port": int(port),
        "token": token,
        "password": "",
        "allow_remote_access": False,
        "open_browser": False,
        "root_dir": root_dir,
        "allow_root": True,
        "disable_check_xsrf": True,
        "port_retries": 0,
        "jpserver_extensions": {"jupyter_server_terminals": False},
        "contents_manager_pre_save_hook": "env.jupyter_config.refuse_save",
    }


def write_config(path, root_dir=None, port=DEFAULT_PORT, token=None):
    """Пишет Python-конфиг для `jupyter_server --config` и возвращает применённые настройки."""
    s = server_settings(root_dir, port, token)
    repo_root = str(Path(__file__).resolve().parent.parent)
    lines = [
        "# Конфиг ядра «Лекторий» — сгенерирован env/serve.py (specs/ENV-02.md §A, ADR 0037).",
        "import sys, os",
        f"sys.path.insert(0, {repo_root!r})",
        f"c.ServerApp.ip = {s['ip']!r}",
        f"c.ServerApp.port = {s['port']!r}",
        "c.ServerApp.allow_remote_access = False",
        "c.ServerApp.open_browser = False",
        f"c.ServerApp.root_dir = {s['root_dir']!r}",
        "c.ServerApp.allow_root = True",
        "c.ServerApp.disable_check_xsrf = True",
        "c.ServerApp.port_retries = 0",
        "c.ServerApp.jpserver_extensions = {'jupyter_server_terminals': False}",
        f"c.IdentityProvider.token = {s['token']!r}",
        f"c.ContentsManager.pre_save_hook = {s['contents_manager_pre_save_hook']!r}",
    ]
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return s
