"""Генератор предрасчитанных кадров демо лекции 01 (L01-04).

Автономный скрипт: читает исходник ноутбука 01, выполняет ячейку импорта и код
ячейки ``l01-04-demo`` (без последнего вызова ``interact``), затем для каждого
значения ``n`` из ``GRID`` вызывает ту же ``bootstrap_demo(n=v, B=FIXED_B)`` и
сохраняет PNG в ``env/frames/l01/frame-NN.png`` плюс манифест с sha256.

Запуск из корня репозитория::

    python env/frames_l01.py

Сборка сайта и чтение этот скрипт не запускают. Ноутбук скрипт не меняет.
"""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path

import matplotlib

matplotlib.use('Agg')  # до импорта pyplot

import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
NOTEBOOK = ROOT / '1. Дизайн и анализ экспериментов' / '01. Статистика в Python. Бутстрап' / 'lecture.ipynb'
OUT = Path(__file__).resolve().parent / 'frames' / 'l01'

GRID = [10, 30, 110, 170, 220, 270, 320, 370, 430, 480,
        530, 580, 640, 690, 740, 790, 840, 900, 950, 1000]
FIXED_B = 200
PARAM = 'n'
LABEL = 'Размер выборки n'
DEFAULT = 30
CELL_ID = 'l01-04-demo'


def _cell_source(nb: dict, *, cell_id: str | None = None, anchor: str | None = None) -> str:
    for cell in nb['cells']:
        meta = cell.get('metadata') or {}
        if cell_id is not None and meta.get('id') == cell_id:
            return ''.join(cell.get('source', []))
        if anchor is not None and anchor in ''.join(cell.get('source', [])):
            return ''.join(cell.get('source', []))
    raise SystemExit(f'не найдена ячейка: cell_id={cell_id!r}, anchor={anchor!r}')


def main() -> None:
    nb = json.loads(NOTEBOOK.read_text(encoding='utf-8'))

    # Определения функций импорта и цветов — из самой ячейки импорта ноутбука.
    imports_src = _cell_source(nb, cell_id='l01-01-imports')
    exec(compile(imports_src, '<l01-01-imports>', 'exec'), globals())

    # Код демо берём из ноутбука; последний Expr-вызов interact отбрасываем.
    demo_src = _cell_source(nb, cell_id=CELL_ID)
    tree = ast.parse(demo_src)
    last = tree.body[-1] if tree.body else None
    is_interact = (isinstance(last, ast.Expr) and isinstance(last.value, ast.Call)
                   and isinstance(last.value.func, ast.Name) and last.value.func.id == 'interact')
    if not is_interact:
        raise SystemExit('последний оператор l01-04-demo не interact(...) — исходник изменился')
    tree.body = tree.body[:-1]
    ast.fix_missing_locations(tree)
    exec(compile(tree, '<l01-04-demo>', 'exec'), globals())

    plt.show = lambda *args, **kwargs: None  # без окна; ноутбук не меняется

    OUT.mkdir(parents=True, exist_ok=True)
    frames = []
    for i, value in enumerate(GRID):
        bootstrap_demo(n=value, B=FIXED_B)
        fig = plt.gcf()
        name = f'frame-{i:02d}.png'
        fig.savefig(OUT / name, dpi=100)
        plt.close(fig)
        data = (OUT / name).read_bytes()
        if not data.startswith(b'\x89PNG\r\n\x1a\n'):
            raise SystemExit(f'{name}: не PNG')
        frames.append({'value': value, 'file': name, 'sha256': hashlib.sha256(data).hexdigest()})

    manifest = {
        'schema': 'frames/1',
        'lesson': 'l01',
        'cell_id': CELL_ID,
        'param': PARAM,
        'label': LABEL,
        'default': DEFAULT,
        'fixed': [{'name': 'B', 'value': FIXED_B}],
        'values': list(GRID),
        'frames': frames,
    }
    (OUT / 'manifest.json').write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'кадры l01: {len(frames)} шт. → {OUT}')


if __name__ == '__main__':
    main()
