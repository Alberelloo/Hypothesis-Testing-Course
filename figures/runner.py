"""figures/runner.py — исполняет ноутбук занятия в закреплённом окружении и сохраняет SVG-фигуры.

Работает **внутри** Docker-образа `course-tests` (Python 3.12, пины tests/requirements-tests.txt).
Запускается оркестратором `figures/build.py`; сам по себе тоже годен для ручного прогона.

Контракт (ADR 0036):
- ноутбук исполняется в **копии** папки занятия во временном каталоге: в репозиторий при исполнении
  ничего не пишется, сеть не используется, `MPLCONFIGDIR` — закреплённый `figures/rc/matplotlibrc`;
- цикл исполнения — только `tests/exec_helpers.execute_notebook` (вторая реализация запрещена);
- фигуры захватываются перехватом inline-бэкенда: светлая SVG снимается до отрисовки PNG ячейки
  (выходной PNG не меняется), тёмная — из той же фигуры через `figures/restyle.restyle_dark`;
- результат: `<cell>-light.svg`, `<cell>-dark.svg` и `manifest.json` (sha256 ноутбука/пинов/инструмента,
  id образа, список фигур с sha256 обоих файлов).
"""
import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # /work внутри контейнера
COURSE = "1. Дизайн и анализ экспериментов"

# Захват фигур внутри ядра (исполняется как первая code-ячейка копии ноутбука).
SETUP_TEMPLATE = r'''
import sys as _sys
_sys.path.insert(0, r"__FIGURES_DIR__")
import matplotlib
import matplotlib.pyplot as plt
from matplotlib_inline.backend_inline import InlineBackend
import restyle

matplotlib.rcParams['svg.hashsalt'] = 'env09-pilot'

# Фигуры не закрываются при show(): PNG ячейки остаётся светлым, тёмную SVG снимаем
# из той же фигуры после show (ADR 0036 D2: один прогон, restyle той же фигуры).
InlineBackend.instance().close_figures = False

_capture_dir = r"__CAPTURE_DIR__"
_orig_show = plt.show
_counter = [0]


def _capture_show(*args, **kwargs):
    fignums = sorted(plt.get_fignums())
    shots = []
    for num in fignums:
        fig = plt.figure(num)
        idx = _counter[0]
        _counter[0] += 1
        lp = _capture_dir + "/fig_%03d_light.svg" % idx
        fig.savefig(lp, format='svg', bbox_inches='tight', metadata={"Date": None})
        shots.append((num, idx))
    _orig_show(*args, **kwargs)  # PNG ячейки — светлый (close_figures=False: фигура жива)
    for num, idx in shots:
        fig = plt.figure(num)
        restyle.restyle_dark(fig)          # та же фигура → тёмная
        dp = _capture_dir + "/fig_%03d_dark.svg" % idx
        fig.savefig(dp, format='svg', bbox_inches='tight', transparent=True,
                    metadata={"Date": None})
        plt.close(fig)


plt.show = _capture_show
'''


def _sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 16), b''):
            h.update(chunk)
    return h.hexdigest()


def _cell_id(cell):
    return (cell.get('metadata') or {}).get('id') or cell.get('id') or None


def _slug(lesson_name):
    token = lesson_name.split('. ', 1)[0]
    return ('p' + token[1:]) if token.startswith('П') else ('l' + token.zfill(2))


def _find_lesson(slug):
    num = slug[1:] if slug.lower().startswith('l') else slug
    hits = [d for d in (ROOT / COURSE).iterdir()
            if d.is_dir() and d.name.split('. ', 1)[0] == num]
    if len(hits) != 1:
        raise SystemExit(f'занятие {slug!r}: найдено папок {len(hits)}')
    return hits[0]


def _figure_cells(nb):
    """code-ячейки, чей вывод содержит image/png (источник фигур — прогон)."""
    out = []
    for i, c in enumerate(nb.cells):
        if c.cell_type != 'code':
            continue
        if any(o.get('output_type') in ('display_data', 'execute_result')
               and 'image/png' in (o.get('data') or {})
               for o in c.get('outputs', [])):
            out.append((i, c))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--lesson', required=True)
    ap.add_argument('--nb-sha', required=True)
    ap.add_argument('--req-sha', required=True)
    ap.add_argument('--tool-sha', required=True)
    ap.add_argument('--docker-id', required=True)
    ap.add_argument('--out', required=True)
    args = ap.parse_args()

    lesson = _find_lesson(args.lesson)
    nb_path = lesson / 'lecture.ipynb'
    if not nb_path.is_file():
        raise SystemExit(f'нет ноутбука: {nb_path}')
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix='figures-') as tmp:
        work = Path(tmp)
        lesson_copy = work / 'lesson'
        shutil.copytree(lesson, lesson_copy)
        capture_dir = work / 'capture'
        capture_dir.mkdir()

        raw = json.loads((lesson_copy / 'lecture.ipynb').read_text(encoding='utf-8'))
        setup = {
            'cell_type': 'code', 'id': '_figures_setup', 'metadata': {},
            'execution_count': None, 'outputs': [],
            'source': (SETUP_TEMPLATE
                       .replace('__FIGURES_DIR__', str(Path(__file__).resolve().parent))
                       .replace('__CAPTURE_DIR__', str(capture_dir))),
        }
        cells = [setup] + raw['cells']
        for c in cells:
            if isinstance(c.get('source'), list):
                c['source'] = ''.join(c['source'])

        sys.path.insert(0, str(ROOT / 'tests'))
        import nbformat
        from exec_helpers import execute_notebook
        nb = nbformat.from_dict({'cells': cells, 'metadata': raw.get('metadata', {}),
                                 'nbformat': raw.get('nbformat', 4),
                                 'nbformat_minor': raw.get('nbformat_minor', 5)})
        nb = execute_notebook(
            nb, cwd=str(lesson_copy), backend=None, cell_timeout=30,
            allow_errors=True,
            extra_env={'MPLBACKEND': 'module://matplotlib_inline.backend_inline',
                       'MPLCONFIGDIR': str(Path(__file__).resolve().parent / 'rc')},
        )

        figure_cells = _figure_cells(nb)
        for c in nb.cells:
            for o in c.get('outputs', []):
                if o.get('output_type') == 'error':
                    sys.stderr.write('CELL ERROR %s: %s: %s\n' % (
                        _cell_id(c) or '?', o.get('ename'), (o.get('evalue') or '')[:200]))
        light = sorted(capture_dir.glob('fig_*_light.svg'))
        sys.stderr.write(f'DEBUG figure_cells={len(figure_cells)} light_files={len(light)} '
                         f'[{", ".join(p.name for p in light[:3])}…] capture_dir={capture_dir}\n')
        if len(light) < len(figure_cells):
            raise SystemExit(f'захвачено фигур {len(light)}, figure-ячеек {len(figure_cells)}')

        figures = []
        for k, (idx, cell) in enumerate(figure_cells):
            cid = _cell_id(cell) or f'c{idx}'
            lp = capture_dir / ('fig_%03d_light.svg' % k)
            dp = capture_dir / ('fig_%03d_dark.svg' % k)
            if not lp.is_file() or not dp.is_file():
                raise SystemExit(f'нет SVG для ячейки {cid!r}')
            light_name = f'{cid}-light.svg'
            dark_name = f'{cid}-dark.svg'
            shutil.copyfile(lp, out / light_name)
            shutil.copyfile(dp, out / dark_name)
            figures.append({
                'cell': cid,
                'light': light_name,
                'light_sha256': _sha256(out / light_name),
                'dark': dark_name,
                'dark_sha256': _sha256(out / dark_name),
            })

        manifest = {
            'slug': _slug(lesson.name),
            'lesson': lesson.name,
            'notebook_sha256': args.nb_sha,
            'requirements_sha256': args.req_sha,
            'tool_sha256': args.tool_sha,
            'docker_image_id': args.docker_id,
            'figures': figures,
        }
        (out / 'manifest.json').write_text(
            json.dumps(manifest, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')

        # Прогон 1 целиком — источник для переноса outputs в ноутбук (ADR 0036 D6.4).
        def _plain(obj):
            if hasattr(obj, 'items'):
                return {k: _plain(v) for k, v in obj.items()}
            if isinstance(obj, list):
                return [_plain(v) for v in obj]
            return obj

        run_outputs = {_cell_id(c): _plain(c.get('outputs', []))
                       for c in nb.cells
                       if c.cell_type == 'code' and _cell_id(c) != '_figures_setup'}
        (out / 'run-outputs.json').write_text(
            json.dumps(run_outputs, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')

    print(f'figures: {len(figures)} light + {len(figures)} dark -> {out}')


if __name__ == '__main__':
    main()
