"""Единственный читатель конфига в пакете: делегирует ai-track/config/pre_pilot.py."""
import importlib.util
from pathlib import Path

_PRE_PILOT = Path(__file__).resolve().parents[1] / "config" / "pre_pilot.py"


def load(path=None) -> dict:
    spec = importlib.util.spec_from_file_location("_ai_pre_pilot", _PRE_PILOT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.load(path)
