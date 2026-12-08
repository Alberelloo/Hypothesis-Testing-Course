"""Канонический вывод движка (specs/AI-22.md, AI-22a): JSON истины и CSV таблиц."""
import json
from pathlib import Path

_SCALARS = (str, int, float, bool, type(None))


def _check_plain(obj, path="$"):
    """Только встроенные типы Python; numpy-скаляры и прочее → `TypeError` (приводить заранее)."""
    if type(obj) in _SCALARS:
        return
    if type(obj) is dict:
        for k, v in obj.items():
            if type(k) is not str:
                raise TypeError(f"{path}: ключ должен быть str, получено {type(k).__name__}: {k!r}")
            _check_plain(v, f"{path}.{k}")
        return
    if type(obj) in (list, tuple):
        for i, v in enumerate(obj):
            _check_plain(v, f"{path}[{i}]")
        return
    raise TypeError(f"{path}: тип {type(obj).__module__}.{type(obj).__name__} не допускается; "
                    "приведите к int/float/str/bool Python заранее")


def canonical_json(obj) -> str:
    """`json.dumps(sort_keys, ensure_ascii=False, indent=2, allow_nan=False)` + перевод строки."""
    _check_plain(obj)
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def write_tables(tables, out_dir) -> dict:
    """Пишет `<имя>.csv` для каждой таблицы; возвращает {имя: путь}.

    Порядок столбцов — как в DataFrame (соответствие `TableSpec` проверяет `build_variant`).
    """
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    paths = {}
    for name in sorted(tables):
        path = out / f"{name}.csv"
        tables[name].to_csv(path, index=False, lineterminator="\n", encoding="utf-8")
        paths[name] = path
    return paths
