"""Зерно и именованные потоки случайных чисел (specs/AI-22.md, AI-22a; DL-08, DL-10).

Каждый поток — свой `SeedSequence(seed, spawn_key=(name_key(name),))`: добавление нового
потока не меняет данные существующих. Порядок вызовов не влияет на выход потока.
"""
import hashlib

import numpy as np

SEED_BITS = 63


def validate_seed(seed) -> int:
    """Зерно — только `int` (не `bool`) в `[0, 2**SEED_BITS)`, иначе `ValueError`."""
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise ValueError(f"зерно должно быть int, получено {type(seed).__name__}: {seed!r}")
    if not 0 <= seed < 2 ** SEED_BITS:
        raise ValueError(f"зерно вне [0, 2**{SEED_BITS}): {seed}")
    return seed


def name_key(name: str) -> int:
    """Ключ потока: первые 4 байта sha256 от имени в UTF-8 (big-endian)."""
    if not isinstance(name, str) or not name:
        raise ValueError(f"имя потока должно быть непустой строкой, получено {name!r}")
    return int.from_bytes(hashlib.sha256(name.encode("utf-8")).digest()[:4], "big")


def stream(seed, name: str) -> np.random.Generator:
    """Именованный поток: независим от других имён и от порядка их создания."""
    seed = validate_seed(seed)
    return np.random.default_rng(np.random.SeedSequence(seed, spawn_key=(name_key(name),)))


def offset_stream(seed, offset) -> np.random.Generator:
    """`default_rng(seed + offset)` — только для совместимости с генераторами семинаров.

    Смещение задаёт пак (например, П5: `seed + 10_000`), не ядро. Перекрытия с именованными
    потоками нет: у них другой `SeedSequence` (с `spawn_key`).
    """
    seed = validate_seed(seed)
    if not isinstance(offset, int) or isinstance(offset, bool):
        raise ValueError(f"смещение должно быть int, получено {type(offset).__name__}: {offset!r}")
    return np.random.default_rng(seed + offset)
