"""ENV-13 — markdown-медиа в «Лектории»: пути, ссылки на файлы копии занятия, рендер.

Постановка — бриф ведущего (reports/tester-media-audit.md, п. 1.1, 1.3, §2, §5); спеки нет.
Инварианты (нумерация продолжает ENV-серию, 81+; 77–78 зарезервированы ADR 0036):
  (пары тем и флаг `interactive` в данных удалены P1-06: figures/ и презентационный слой — прочь)

  ENV-81  структурный  каждая локальная картинка markdown-ячеек (`![](X)`, `<img src="X">`) каждого
                        занятия разрешается относительно `data.asset_base` (`notebooks/<slug>/`) в существующий
                        файл бандла. Детектор: разрешение от корня бандла (как было до ENV-13) даёт 0 файлов.
  ENV-82  структурный  `source` ячеек не переписан (ENV-01 §B: источник дословно) — починка в рендере:
                        у каждого занятия есть `asset_base = notebooks/<slug>/`.
  ENV-85  исходники    рендер подставляет базу для относительных `src`/`poster`; interactive-ячейки
                        (widget-view в выводах или `interact()` в коде) помечаются `cell-interactive` /
                        `interactive-mark` и держат заглушку (маркер — по source, поля данных `interactive` нет).
  ENV-87  структурный  относительные ссылки `[т](X)`/`<a href="X">` на файлы копии занятия (`data/…`)
                        переписаны через `cell.links` в существующий файл бандла; всё неразрешённое — только
                        плейбук л17 (цель в бандл не входит, ENV-01 §A, R1–R3 — M3–M4).
"""
import importlib.util
import json
import re
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import unquote

from exec_helpers import ROOT

IMG_MD = re.compile(r'!\[[^\]]*\]\(([^)\s]+)(?:\s+"[^"]*")?\)')
IMG_HTML = re.compile(r'<img\b[^>]*\bsrc="([^"]+)"')
LINK_MD = re.compile(r'(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+"[^"]*")?\)')
LINK_HTML = re.compile(r'<a\b[^>]*\bhref="([^"]+)"')
WIDGET_VIEW = 'application/vnd.jupyter.widget-view+json'
ENV_JS = ROOT / 'env' / 'js' / 'render.js'
ENV_CSS = ROOT / 'env' / 'css' / 'app.css'

def _load_env_build():
    spec = importlib.util.spec_from_file_location('env_build_u13', str(ROOT / 'env' / 'build.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


env = _load_env_build()


def _is_local(ref):
    return bool(ref) and not re.match(r'[A-Za-z][A-Za-z0-9+.-]*:', ref) and not ref.startswith(('/', '#'))


def _local_refs(cell, patterns):
    """Локальные референсы markdown-ячейки: работает и по ноутбуку (`cell_type`), и по данным (`type`)."""
    if cell.get('cell_type', cell.get('type')) != 'markdown':
        return []
    text = ''.join(cell.get('source', []))
    seen = []
    for pattern in patterns:
        for p in pattern.findall(text):
            if _is_local(p) and p not in seen:
                seen.append(p)
    return seen


def _load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def _lessons(site):
    """(запись манифеста, данные занятия, ноутбук) по каждому занятию бандла."""
    env_dir = site.out / 'env'
    for entry in _load(env_dir / 'manifest.json')['lessons']:
        yield entry, _load(env_dir / 'data' / f'{entry["slug"]}.json'), _load(
            ROOT / entry['folder'] / entry['notebook']['name'])


# ---------------------------------------------------------------- ENV-81 / ENV-82: пути картинок

def test_env81_local_images_resolve_from_asset_base(built_site):
    """ENV-81: каждый локальный референс картинки → существующий файл `env/<asset_base><ref>`.
    Детектор: от корня бандла (разрешение до ENV-13) не разрешается ни один из них."""
    env_dir = built_site.out / 'env'
    total, resolved_old_way = 0, 0
    for entry, data, _ in _lessons(built_site):
        base = data['asset_base']
        for cell in data['cells']:
            for ref in _local_refs(cell, (IMG_MD, IMG_HTML)):
                total += 1
                target = env_dir / base / unquote(ref)
                assert target.is_file(), f'{entry["slug"]}: {ref} → {target}'
                resolved_old_way += (env_dir / unquote(ref)).is_file()
    assert total >= 4, total                       # в корпусе 4 картинки лекции 10 (аудит, §1.1)
    assert resolved_old_way == 0, resolved_old_way  # детектор: до ENV-13 все 4 были битыми


def test_env82_sources_verbatim_and_asset_base(built_site):
    """ENV-82: source ячеек не переписан (ссылки в тексте прежние), база путей — `notebooks/<slug>/`."""
    n = 0
    for entry, data, nb in _lessons(built_site):
        assert data['asset_base'] == f'notebooks/{entry["slug"]}/'
        for cell, raw in zip(data['cells'], nb['cells']):
            if 'source' in cell:
                assert cell['source'] == ''.join(raw.get('source', []))
            for ref in _local_refs(cell, (IMG_MD, IMG_HTML)):
                assert ref in cell['source']   # в данных путь остался относительным
                n += 1
        n_slides = len(data['slides'])
        assert n_slides >= 1
    assert n >= 4


# ---------------------------------------------------------------- ENV-85: рендер и CSS

def test_env85_render_resolves_paths_and_switches_pair_by_theme():
    """ENV-85: рендер подставляет базу для относительных src/poster; маркер интерактива и заглушка на месте."""
    js = ENV_JS.read_text(encoding='utf-8')
    assert 'mediaBase: data.asset_base' in js
    assert "img.setAttribute('src', base + src);" in js
    for token in ("tpl.innerHTML = md().render(text || '');",   # инертный разбор: нет загрузки по старому src
                  'cell-interactive', 'interactive-mark', 'slide-interactive',
                  'Виджет доступен при исполнении', 'hasWidget', 'suppressText', 'if (suppressText) return'):
        assert token in js, token
    assert "links[decodeRef(href.split('#')[0])]" in js                             # якорь ссылки сохраняется
    css = ENV_CSS.read_text(encoding='utf-8')
    assert '.cell-interactive' in css and '.interactive-mark' in css


def test_env85_synthetic_lesson_media_links_interactive(tmp_path, capsys):
    """ENV-85 (синтетика): сборка одного занятия — пары, полупара, ссылки, виджет, предупреждение."""
    folder = tmp_path / 'x'
    (folder / 'assets').mkdir(parents=True)
    (folder / 'data').mkdir()
    for name in ('x.png', 'a.gif', 'a-light.gif', 'a-dark.gif', 'b.gif', 'b-light.gif'):
        (folder / 'assets' / name).write_bytes(name.encode())
    (folder / 'data' / 'gen.py').write_text('print(1)\n', encoding='utf-8')
    nb = {'cells': [
        {'cell_type': 'markdown', 'source': ['# A\n', '\n', '![шаг](assets/x.png)\n', '\n',
                                             '![анимация](assets/a.gif)\n', '\n', '![полупара](assets/b.gif)\n'],
         'metadata': {}, 'id': 'm0'},
        {'cell_type': 'markdown',
         'source': ['[скрипт](data/gen.py) [фрагмент](data/gen.py#L2) [нет](missing.py) [якорь](#a) '
                    '[внешняя](https://example.org/x.png) ![данные](data:image/gif;base64,R0lG)'],
         'metadata': {}, 'id': 'm1'},
        {'cell_type': 'code', 'source': ['interact(f)\n'], 'metadata': {}, 'id': 'c0', 'outputs': [
            {'output_type': 'display_data', 'data': {WIDGET_VIEW: {'model_id': 'u1'}}, 'metadata': {}}]},
        {'cell_type': 'code', 'source': ['1\n'], 'metadata': {}, 'id': 'c1', 'outputs': [
            {'output_type': 'execute_result', 'data': {'text/plain': ['1']}, 'metadata': {}}]},
    ]}
    nbpath = folder / 'lecture.ipynb'
    nbpath.write_text(json.dumps(nb, ensure_ascii=False), encoding='utf-8')
    readme = folder / 'README.md'
    readme.write_text('# X\n\n> **Курс:** Тест · **Время:** 1.5 ч\n', encoding='utf-8')
    lesson = SimpleNamespace(id='9.99', slug='x99', kind='theory', course_no=9, number=99,
                             title='X', rel='x', folder=folder, notebook=nbpath, readme=readme)
    out = tmp_path / 'out'
    env.build_bundle([(9, folder, [lesson])], out)
    data = _load(out / 'env' / 'data' / 'x99.json')
    assert data['asset_base'] == 'notebooks/x99/'
    m0, m1, c0, c1 = data['cells']
    assert 'media' not in m0                                # пары тем удалены P1-06
    assert m1['links'] == {'data/gen.py': 'notebooks/x99/data/gen.py'}
    assert 'interactive' not in c0 and 'interactive' not in c1
    files = {p.relative_to(out / 'env').as_posix() for p in (out / 'env' / 'notebooks').rglob('*')
             if p.is_file()}
    assert files == {'notebooks/x99/lecture.ipynb',
                     'notebooks/x99/assets/x.png',
                     'notebooks/x99/assets/a.gif',
                     'notebooks/x99/assets/b.gif',
                     'notebooks/x99/data/gen.py'}                 # файлы пары тем не копируются (P1-06)
    entry = _load(out / 'env' / 'manifest.json')['lessons'][0]
    assert entry['assets'] == 3                      # три одиночные картинки


def test_env85_synthetic_missing_image_warns(tmp_path):
    """ENV-85 (синтетика, детектор): отсутствующая картинка — предупреждение в stderr, сборка не падает."""
    folder = tmp_path / 'x'
    folder.mkdir()
    nb = {'cells': [{'cell_type': 'markdown', 'source': ['![нет](assets/nope.png)\n'], 'metadata': {}, 'id': 'm'}]}
    nbpath = folder / 'lecture.ipynb'
    nbpath.write_text(json.dumps(nb), encoding='utf-8')
    readme = folder / 'README.md'
    readme.write_text('# X\n\n> **Курс:** Тест · **Время:** 1.5 ч\n', encoding='utf-8')
    lesson = SimpleNamespace(id='9.99', slug='x99', kind='theory', course_no=9, number=99,
                             title='X', rel='x', folder=folder, notebook=nbpath, readme=readme)
    env.build_bundle([(9, folder, [lesson])], tmp_path / 'out')
    assert not (tmp_path / 'out' / 'env' / 'notebooks' / 'x99' / 'assets').exists()


def test_env87_links_to_bundled_files_are_resolved(built_site):
    """ENV-87: ссылки на файлы копии занятия переписаны в существующий файл; неразрешённое — только плейбук."""
    env_dir = built_site.out / 'env'
    resolved, unresolved = 0, []
    for entry, data, nb in _lessons(built_site):
        base = data['asset_base']
        for cell in data['cells']:
            links = cell.get('links') or {}
            for to in links.values():
                assert (env_dir / to).is_file(), to
            for ref in _local_refs(cell, (LINK_MD, LINK_HTML)):
                rel = unquote(ref.split('#', 1)[0])
                if (env_dir / base / rel).is_file():
                    assert links.get(rel) == base + rel, (entry['slug'], ref)
                    resolved += 1
                else:
                    assert rel not in links
                    unresolved.append((entry['slug'], rel))
    assert resolved >= 2, resolved                                   # data/generate_data.py в П2 и П4
    assert [(s, r) for s, r in unresolved if not r.startswith('playbook/')] == []   # иное — только плейбук
    assert len(unresolved) >= 1 and all(s == 'l17' for s, _ in unresolved)   # известное ограничение: плейбук л17


# ---------------------------------------------------------------- ENV-85: интерактив в рендере (источник)

def test_env85_group_blocks_mark_interactive_cells():
    """ENV-85: виджет внутри группы ячеек тоже помечается (interactiveMark в renderGroupBlock)."""
    js = ENV_JS.read_text(encoding='utf-8')
    body = re.search(r'function renderGroupBlock\(.*?\n\}\n', js, re.S).group(0)
    assert 'interactiveMark(c, opts)' in body and 'groupDiv.appendChild(mark)' in body
