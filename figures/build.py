"""figures/build.py — оркестратор пересборки SVG-фигур (только stdlib, ADR 0036 D1).

Ключ кэша = sha256 ноутбука занятия + sha256 пинов (tests/requirements-tests.txt) +
sha256 инструмента (figures/*.py, rc, стиль, tests/exec_helpers.py) + id образа Docker.
Ключ не изменился и файлы на месте — прогон пропускается (`--force` — пересборка).

Исполнитель `figures/runner.py` запускается в Docker `course-tests` (Python 3.12, пины
tests/requirements-tests.txt); он исполняет копию занятия, захватывает `<cell>-light.svg`
и `<cell>-dark.svg` и пишет `figures/<slug>/manifest.json`.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COURSE = "1. Дизайн и анализ экспериментов"
DOCKER_IMAGE = "course-tests:latest"

TOOL_FILES = [
    'figures/runner.py',
    'figures/restyle.py',
    'figures/rc/matplotlibrc',
    'figures/style/dark.mplstyle',
    'figures/heavy.json',
    'tests/exec_helpers.py',
]

# ADR 0036 D4: один файл (SVG или PNG-карточка) ≤ 3 МБ.
LIMIT_FILE = 3 * 1024 * 1024


def _sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 16), b''):
            h.update(chunk)
    return h.hexdigest()


def _slug(slug):
    return ('l' + slug[1:]) if slug.lower().startswith('l') else ('l' + slug.zfill(2))


def _find_lesson(slug):
    num = slug[1:] if slug.lower().startswith('l') else slug
    hits = [d for d in (ROOT / COURSE).iterdir()
            if d.is_dir() and d.name.split('. ', 1)[0] == num]
    if len(hits) != 1:
        raise SystemExit(f'занятие {slug!r}: найдено папок {len(hits)}')
    return hits[0]


def _docker_id():
    r = subprocess.run(['docker', 'inspect', '--format', '{{.Id}}', DOCKER_IMAGE],
                       capture_output=True, text=True, encoding='utf-8')
    if r.returncode != 0:
        raise SystemExit(f'docker inspect {DOCKER_IMAGE} не удался: {r.stderr.strip()}')
    return r.stdout.strip()


def _env_hashes(lesson):
    nb_sha = _sha256(lesson / 'lecture.ipynb')
    req_sha = _sha256(ROOT / 'tests' / 'requirements-tests.txt')
    tool = hashlib.sha256()
    for rel in TOOL_FILES:
        p = ROOT / rel
        if not p.is_file():
            raise SystemExit(f'нет файла инструмента: {rel}')
        tool.update(rel.encode('utf-8') + b'\0' + _sha256(p).encode('utf-8') + b'\n')
    return nb_sha, req_sha, tool.hexdigest()


def _cache_key(nb_sha, req_sha, tool_sha, docker_id):
    return hashlib.sha256('\n'.join([nb_sha, req_sha, tool_sha, docker_id]).encode('utf-8')).hexdigest()


def _manifest_ok(manifest_path, key):
    if not manifest_path.is_file():
        return False
    try:
        m = json.loads(manifest_path.read_text(encoding='utf-8'))
    except (json.JSONDecodeError, OSError):
        return False
    if m.get('cache_key') != key:
        return False
    for f in m.get('figures', []):
        for name in (f.get('light'), f.get('dark')):
            if not name or not (manifest_path.parent / name).is_file():
                return False
    return True


def _cell_id(cell):
    return ((cell.get('metadata') or {}).get('id')) or cell.get('id') or None


def _load_heavy():
    """Записи `figures/heavy.json` (ADR 0036 D4): список `{"lesson", "cell", "cause", …}`."""
    p = ROOT / 'figures' / 'heavy.json'
    if not p.is_file():
        return []
    return (json.loads(p.read_text(encoding='utf-8')) or {}).get('heavy', [])


def _n_images(cell):
    n = 0
    for o in cell.get('outputs', []) or []:
        if o.get('output_type') in ('display_data', 'execute_result'):
            d = o.get('data') or {}
            if 'image/png' in d or 'image/svg+xml' in d:
                n += 1
    return n


def _png_b64_len(cell):
    """Сумма длин base64-строк `image/png` фигурных выводов ячейки (порог D4)."""
    n = 0
    for o in cell.get('outputs', []) or []:
        if o.get('output_type') in ('display_data', 'execute_result'):
            d = o.get('data') or {}
            if 'image/png' in d:
                n += len(d['image/png'])
    return n


def _heavy_in_notebook(slug, heavy_entries, cells):
    """Тяжёлые ячейки занятия, которых нет среди code-ячеек ноутбука (ENV-76: иначе ошибка)."""
    code_ids = {_cell_id(c) for c in cells if c.get('cell_type') == 'code'}
    return sorted({e.get('cell') for e in heavy_entries
                   if e.get('lesson') == slug and e.get('cell') not in code_ids})


def _verify_lesson(slug, lesson, out):
    """ENV-74/75/76: тяжёлые ячейки — только PNG ≤ 3 МБ, SVG нет; порог D4 для остальных.

    Возвращает список проблем (пустой = OK). Порог D4 считается по нетяжёлым фигурным ячейкам:
    Σ(light+dark SVG нетяжёлых) ≤ 3× PNG base64 нетяжёлых фигурных ячеек; каждый файл ≤ 3 МБ.
    """
    problems = []
    heavy = {e.get('cell') for e in _load_heavy() if e.get('lesson') == slug}
    nb_path = lesson / 'lecture.ipynb'
    cells = json.loads(nb_path.read_text(encoding='utf-8')).get('cells', [])

    missing = _heavy_in_notebook(slug, _load_heavy(), cells)
    if missing:
        problems.append(f'heavy.json: ячеек нет в ноутбуке {lesson.name}: {missing}')

    svg_bytes = 0
    for f in out.glob('*.svg'):
        svg_bytes += f.stat().st_size
        if f.stat().st_size > LIMIT_FILE:
            problems.append(f'{f.name}: {f.stat().st_size} байт > {LIMIT_FILE} (3 МБ)')

    png_b64 = 0
    for c in cells:
        if c.get('cell_type') != 'code' or _n_images(c) == 0:
            continue
        if _cell_id(c) in heavy:
            continue
        png_b64 += _png_b64_len(c)
    if svg_bytes > 3 * png_b64:
        problems.append(f'порог D4: light+dark SVG {svg_bytes} > 3×PNG base64 {3 * png_b64}')

    manifest = json.loads((out / 'manifest.json').read_text(encoding='utf-8'))
    for f in manifest.get('figures', []):
        if f.get('cell') not in heavy:
            continue
        if f.get('format') != 'png':
            problems.append(f'тяжёлая ячейка {f.get("cell")}: format != png')
        for side in ('light', 'dark'):
            name = f.get(side)
            if not name or not name.endswith('.png'):
                problems.append(f'тяжёлая ячейка {f.get("cell")}: нет PNG в {side!r} ({name})')
                continue
            p = out / name
            if not p.is_file():
                problems.append(f'тяжёлая ячейка {f.get("cell")}: нет файла {name}')
                continue
            if p.stat().st_size > LIMIT_FILE:
                problems.append(f'{name}: {p.stat().st_size} байт > {LIMIT_FILE} (3 МБ)')
    for cid in heavy:
        for p in out.glob(f'{cid}*.svg'):
            problems.append(f'тяжёлая ячейка {cid}: остался SVG {p.name}')
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--lesson', required=True)
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--verify', action='store_true')
    args = ap.parse_args()

    slug = _slug(args.lesson)
    lesson = _find_lesson(args.lesson)
    out = ROOT / 'figures' / slug
    nb_sha, req_sha, tool_sha = _env_hashes(lesson)
    docker_id = _docker_id()
    key = _cache_key(nb_sha, req_sha, tool_sha, docker_id)
    manifest_path = out / 'manifest.json'

    if args.verify:
        ok = _manifest_ok(manifest_path, key)
        problems = _verify_lesson(slug, lesson, out) if ok else []
        if ok and not problems:
            print(f'verify {slug}: key {key[:12]}… OK')
            return
        print(f'verify {slug}: key {key[:12]}… STALE')
        if not ok:
            print('  - кэш не совпадает с ноутбуком/окружением/инструментом')
        for p in problems:
            print(f'  - {p}')
        sys.exit(1)

    if not args.force and _manifest_ok(manifest_path, key):
        m = json.loads(manifest_path.read_text(encoding='utf-8'))
        print(f'{slug}: cache hit ({len(m["figures"])} figures, key {key[:12]}…) — прогон пропущен')
        return

    out.mkdir(parents=True, exist_ok=True)
    mount = str(ROOT).replace('\\', '/')
    cmd = [
        'docker', 'run', '--rm',
        '-v', f'{mount}:/work',
        DOCKER_IMAGE, 'python', '/work/figures/runner.py',
        '--lesson', str(args.lesson),
        '--nb-sha', nb_sha, '--req-sha', req_sha, '--tool-sha', tool_sha,
        '--docker-id', docker_id,
        '--out', f'/work/figures/{slug}',
    ]
    print(f'{slug}: запуск прогона в Docker (key {key[:12]}…)')
    r = subprocess.run(cmd, cwd=str(ROOT))
    if r.returncode != 0:
        sys.exit(r.returncode)

    if not manifest_path.is_file():
        raise SystemExit(f'прогон завершился, но манифеста нет: {manifest_path}')
    m = json.loads(manifest_path.read_text(encoding='utf-8'))
    m['cache_key'] = key
    manifest_path.write_text(json.dumps(m, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'{slug}: {len(m["figures"])} figures -> {out}')


if __name__ == '__main__':
    main()
