"""AI-26: панели и блокировка сети для самопроверки генератора П3 (DL-05).

Офлайн самопроверка выполняется на синтетической панели; настоящую панель Rossmann проверяет преподаватель
(внешняя проверка, тест AI26-INV-5 при заданной AI_P3_PANEL_DIR).
"""
import runpy
import socket
import sys
import types
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent


def generator_path() -> Path:
    found = sorted(ROOT.glob("*/П3. */data/generate_pilots.py"))
    assert len(found) == 1, found
    return found[0]


# копия из test_AI_core_untouched.py (файл менять нельзя): synthetic_panel() в _P3_RUNNER
def iid_panel():
    weeks = pd.date_range("2013-01-07", "2015-07-20", freq="7D", name="week")
    stores = np.arange(1, 301)
    rng = np.random.default_rng(12345)
    revenue = pd.DataFrame(np.exp(rng.normal(10, 0.3, (len(weeks), len(stores)))),
                           index=weeks, columns=pd.Index(stores, name="Store"))
    kinds = ["a", "a", "b", "c", "d"]
    info = pd.DataFrame({"StoreType": [kinds[i % 5] for i in range(len(stores))]},
                        index=pd.Index(stores, name="Store"))
    return revenue, info


class _NoSocket:
    def __init__(self, *a, **k):
        raise RuntimeError("socket.socket: сетевой вызов запрещён")


def _no_network(*a, **k):
    raise RuntimeError("kagglehub.dataset_download вызван: сетевой вызов запрещён")


@contextmanager
def network_blocked(dataset_download=_no_network):
    """Как _P3_GUARD: socket.socket подменён, kagglehub — заглушка. Восстанавливает всё на выходе."""
    saved_socket, saved_kh = socket.socket, sys.modules.get("kagglehub")
    stub = types.ModuleType("kagglehub")
    stub.dataset_download = dataset_download
    socket.socket = _NoSocket
    sys.modules["kagglehub"] = stub
    try:
        try:
            socket.socket()
        except RuntimeError:
            pass
        else:
            raise AssertionError("подмена socket.socket не действует")
        yield stub
    finally:
        socket.socket = saved_socket
        if saved_kh is None:
            sys.modules.pop("kagglehub", None)
        else:
            sys.modules["kagglehub"] = saved_kh


def load_generator(panel=iid_panel) -> dict:
    """Загружает генератор П3 через runpy.run_path (вызывать внутри network_blocked).

    panel=None — оставить настоящий weekly_panel (для реальной панели). runpy возвращает копию пространства имён,
    поэтому weekly_panel подменяется в глобалах самих функций модуля."""
    ns = runpy.run_path(str(generator_path()))
    if panel is not None:
        ns["generate"].__globals__["weekly_panel"] = panel
        ns["weekly_panel"] = panel
    return ns
