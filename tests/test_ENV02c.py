"""Тесты ENV-02c (M1d): офлайн-пакет и запуск одной командой (specs/ENV-02.md §F/§G).

Инварианты ENV-48 (структурный) и ENV-10 (офлайн-запуск). Без браузера; ноутбуки не меняются.
`env/scripts/build_offline.py` загружается importlib. Колёса для манифеста — синтетические:
настоящая загрузка колёс требует сети и выполняется `python env/scripts/build_offline.py`,
а не тестом (офлайн-свойства проверяются по структуре и sha256).
"""
import hashlib
import importlib.util
import json
import os
import re
import signal
import subprocess
import sys
import time
import zipfile
from html.parser import HTMLParser
from pathlib import Path

import pytest

from exec_helpers import ROOT


def _load_build_offline():
    spec = importlib.util.spec_from_file_location("build_offline", str(ROOT / "env" / "scripts" / "build_offline.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


bo = _load_build_offline()


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def _make_wheel(path, name, version):
    """Синтетическое колесо с корректным `*.dist-info/METADATA` (zip, stdlib)."""
    dist = name.replace("-", "_")
    meta = f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(f"{dist}-{version}.dist-info/METADATA", meta)
        z.writestr(f"{dist}/__init__.py", "")


# --------------------------------------------------------------------- ENV-48 (структурный)

def test_ENV48_requirements_kernel_matches_tests():
    """env/requirements-kernel.txt = tests/requirements-tests.txt (одинаковый набор и версии)."""
    kernel = bo.parse_requirements(ROOT / "env" / "requirements-kernel.txt")
    tests = bo.parse_requirements(ROOT / "tests" / "requirements-tests.txt")
    assert set(kernel) == set(tests), sorted(set(kernel) ^ set(tests))
    for name, ver in kernel.items():
        assert tests.get(name) == ver, name
    # Ключевые пины ядра (spec §G ENV-48).
    assert kernel["jupyter_server"] == "2.21.2"
    assert kernel["ipykernel"] == "7.4.0"
    assert kernel["ipywidgets"] == "8.1.9"


def test_ENV48_requirements_kernel_no_index_directives():
    """Офлайн-пины: никаких --index-url/--extra-index-url и внешних URL (только `name==version`)."""
    text = (ROOT / "env" / "requirements-kernel.txt").read_text(encoding="utf-8")
    assert "--index-url" not in text and "--extra-index-url" not in text
    assert "http://" not in text and "https://" not in text
    for line in text.splitlines():
        s = line.split("#", 1)[0].strip()
        if s:
            assert "==" in s, f"строка без пина: {line!r}"


def test_ENV48_manifest_wheelhouse_sha256_and_version(tmp_path):
    """manifest.json офлайн-пакета: версия, все колёса с name/version/file/sha256."""
    wh = tmp_path / "wheelhouse"
    wh.mkdir()
    _make_wheel(wh / "jupyter_server-2.21.2-py3-none-any.whl", "jupyter-server", "2.21.2")
    _make_wheel(wh / "ipykernel-7.4.0-py3-none-any.whl", "ipykernel", "7.4.0")
    _make_wheel(wh / "ipywidgets-8.1.9-py3-none-any.whl", "ipywidgets", "8.1.9")

    m = bo.build_manifest(wh, version="20261210", python="3.12", platform="win_amd64",
                          created="2026-12-10T00:00:00+03:00")
    assert m["version"] == "20261210"
    assert m["python"] == "3.12"
    assert m["platform"] == "win_amd64"
    assert m["wheel_count"] == 3
    by_name = {w["name"]: w for w in m["wheels"]}
    assert by_name["jupyter-server"]["version"] == "2.21.2"
    assert by_name["ipykernel"]["version"] == "7.4.0"
    assert by_name["ipywidgets"]["version"] == "8.1.9"
    for w in m["wheels"]:
        f = wh / w["file"]
        assert f.is_file(), w["file"]
        assert w["sha256"] == _sha256(f)
    assert sorted(w["file"] for w in m["wheels"]) == sorted(p.name for p in wh.glob("*.whl"))


def test_ENV48_wheelhouse_no_external_index(tmp_path):
    """wheelhouse содержит только колёса; в manifest.json нет внешних URL/index."""
    wh = tmp_path / "wheelhouse"
    wh.mkdir()
    _make_wheel(wh / "demo-1.0.0-py3-none-any.whl", "demo", "1.0.0")
    m = bo.build_manifest(wh, version="t", python="3.12", platform="win_amd64")
    assert sorted(p.suffix for p in wh.iterdir()) == [".whl"]
    blob = json.dumps(m, ensure_ascii=False)
    assert "http://" not in blob and "https://" not in blob


# --------------------------------------------------------------------- ENV-10 (офлайн-запуск)

class _AttrCollector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.values = []

    def handle_starttag(self, tag, attrs):
        for name, val in attrs:
            if name in ("src", "href", "poster", "srcset", "action") and val:
                self.values.append(val)


def test_ENV10_bundle_no_external_domains(built_site):
    """ENV-10 (повтор ENV-01-A): в бандле нет ссылок на внешние домены (0 http(s):// в ассетах)."""
    env_dir = built_site.out / "env"
    for html in env_dir.glob("**/*.html"):
        c = _AttrCollector()
        c.feed(html.read_text(encoding="utf-8"))
        for v in c.values:
            assert not v.startswith(("http://", "https://", "//")), f"{html}: {v}"
    for p in list((env_dir / "css").glob("**/*")) + list((env_dir / "js").glob("**/*")):
        if not p.is_file():
            continue
        text = p.read_text(encoding="utf-8")
        assert "http://" not in text and "https://" not in text, p.name
        assert "@import" not in text, p.name
        for m in re.finditer(r"url\(([^)]*)\)", text):
            assert "http" not in m.group(1), p.name


def test_ENV10_offline_readme_no_index_install(tmp_path):
    """README офлайн-пакета: установка --no-index --find-links, запуск --root bundle/env, без внешних URL."""
    bo.write_readme(tmp_path / "README.md", version="t", python_version="3.12", platform="win_amd64")
    text = (tmp_path / "README.md").read_text(encoding="utf-8")
    assert "--no-index --find-links wheelhouse -r requirements-kernel.txt" in text
    assert "python env/serve.py --root bundle/env" in text
    assert "http://" not in text and "https://" not in text


@pytest.mark.slow
def test_ENV10_serve_starts_without_static(built_site):
    """ENV-10: `serve.py --no-browser --no-static` поднимает ядро (loopback) без раздачи статики.

    Сетевая изоляция (отключение адаптера) в pytest не выполняется — её нельзя честно
    изолировать в контейнере. Офлайн-свойство обеспечивается: ядро слушает только 127.0.0.1
    (ENV-46), бандл без внешних доменов (ENV-10/ENV-01-A), установка `--no-index`. Ручная
    процедура «пара без сети» — `env/README.md` и README офлайн-пакета.
    """
    bundle = built_site.out / "env"
    proc = subprocess.Popen(
        [sys.executable, str(ROOT / "env" / "serve.py"), "--root", str(bundle),
         "--port", "0", "--no-browser", "--no-static"],
        cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, encoding="utf-8", start_new_session=True,
    )
    info = None
    static_line = None
    buf = []
    deadline = time.monotonic() + 180
    try:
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
            if line.startswith("LECTORIUM_STATIC "):
                static_line = line.strip()
        if info is None:
            raise RuntimeError("serve.py не поднял ядро:\n" + "".join(buf) + "\n" + (proc.stderr.read() or ""))
        assert static_line is None, f"при --no-static не должно быть статического сервера: {static_line}"
        assert info["ip"] == "127.0.0.1", info

        import urllib.request
        with urllib.request.urlopen(f"http://127.0.0.1:{info['port']}/api/status?token={info['token']}",
                                    timeout=60) as r:
            assert r.status == 200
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
