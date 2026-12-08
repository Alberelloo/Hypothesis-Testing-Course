# -*- coding: utf-8 -*-
"""Тесты локального тест-стенда AI-трека.

Стенд не должен: открывать сеть наружу, писать в репозиторий курса,
падать на неизвестном сценарии. Тесты поднимают сервер на свободном порту.
"""
import importlib.util
import json
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SERVER_PATH = ROOT / "ai-track" / "testbench" / "server.py"


def load_server():
    spec = importlib.util.spec_from_file_location("ai_testbench_server", SERVER_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules["ai_testbench_server"] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def srv():
    mod = load_server()
    server = mod.ThreadingHTTPServer(("127.0.0.1", 0), mod.Handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    time.sleep(0.2)
    yield mod, f"http://127.0.0.1:{port}"
    server.shutdown()
    server.server_close()


def get(url):
    with urllib.request.urlopen(url, timeout=10) as resp:
        return resp.status, resp.read().decode("utf-8")


def post(url, payload):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))


def test_inv1_static_files_exist():
    """Стенд, документация входных точек и настройки лежат на месте."""
    for rel in (
        "ai-track/testbench/server.py",
        "ai-track/testbench/README.md",
        "ai-track/testbench/SETUP.md",
        "ai-track/testbench/.env.example",
        "ai-track/approbation/entry-points.md",
    ):
        assert (ROOT / rel).is_file(), rel


def test_inv2_index_serves_dashboard(srv):
    _mod, base = srv
    status, body = get(base + "/")
    assert status == 200
    assert "Тест-стенд AI-трека" in body
    assert "/api/scenarios" in body


def test_inv3_scenarios_and_entry_points(srv):
    _mod, base = srv
    status, body = get(base + "/api/scenarios")
    assert status == 200
    scenarios = json.loads(body)
    ids = {s["id"] for s in scenarios}
    assert {"p5-correct", "p5-naive", "p3-panel", "p4-group", "bank-p5", "probe"} <= ids
    status, body = get(base + "/api/entry-points")
    entry = json.loads(body)
    assert len(entry) >= 10
    assert {e["id"] for e in entry} >= {f"E{i}" for i in range(1, 11)}


def test_inv4_unknown_scenario_rejected(srv):
    _mod, base = srv
    with pytest.raises(urllib.error.HTTPError) as exc:
        post(base + "/api/run", {"id": "does-not-exist"})
    assert exc.value.code == 400


def test_inv5_unknown_route_404(srv):
    _mod, base = srv
    with pytest.raises(urllib.error.HTTPError) as exc:
        get(base + "/api/nope")
    assert exc.value.code == 404


def test_inv6_probe_runs_and_finishes(srv):
    mod, base = srv
    status, body = post(base + "/api/run", {"id": "probe"})
    assert status == 200
    run_id = body["run_id"]
    deadline = time.time() + 30
    while time.time() < deadline:
        _s, raw = get(base + "/api/runs/" + run_id)
        run = json.loads(raw)
        if run["status"] == "done":
            break
        time.sleep(0.2)
    assert run["status"] == "done", run
    assert run["ok"] is True, run
    assert any("ok" in line for line in run["lines"])


def test_inv7_bind_loopback_only(srv):
    """Стенд слушает только 127.0.0.1, наружу не торчит."""
    mod, _base = srv
    import inspect

    src = inspect.getsource(mod.main)
    assert "127.0.0.1" in src


def test_inv8_no_repo_writes_in_code():
    """В коде стенда нет удаления по маскам и записи в репозиторий."""
    src = SERVER_PATH.read_text(encoding="utf-8")
    assert "rm -rf" not in src
    assert "shell=True" not in src
    assert "mkdtemp" in src


def test_inv9_files_scenario_reports_existence(srv):
    _mod, base = srv
    status, body = post(base + "/api/run", {"id": "bank-p5"})
    assert status == 200
    run_id = body["run_id"]
    deadline = time.time() + 30
    while time.time() < deadline:
        _s, raw = get(base + "/api/runs/" + run_id)
        run = json.loads(raw)
        if run["status"] == "done":
            break
        time.sleep(0.2)
    assert run["status"] == "done", run
    assert run["result"].get("files"), run
    assert all(f["exists"] for f in run["result"]["files"]), run


def test_inv10_history_is_recorded(srv):
    _mod, base = srv
    _s, raw = get(base + "/api/history")
    hist = json.loads(raw)
    assert hist, "история пуста после прогонов"
    assert all("ok" in h and "scenario" in h for h in hist)
