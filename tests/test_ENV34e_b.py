"""ENV-34e-b: стенд читает материалы читки из репозитория экспорта (ENV-163, specs/ENV-34e.md §C).

Инвариант ENV-163: стенд `--source repo` на копии кода стенда и репозитория читки без исходников собирает
сайт и бандл «Лекторий» (rc 0) с тем же набором занятий/слайдов, что в репозитории читки; аудит открытых
путей — только код стенда и репозиторий читки; подмена файла → verify rc 1 и сборка rc 1; `--source source`
по-прежнему rc 0.

Проверки:
- экспорт во временный каталог (полный, как в test_ENV34e.py, из неглубокого клона HEAD);
- сборка `--source repo --reader <экспорт>` копией кода стенда (site/, env/, practice-kit/kit/export.py)
  без каталога курса, figures/, PLAN.md и остальных исходников; аудит `open` через sys.addaudithook
  подтверждает, что ни один файл исходного репозитория не открывался;
- бандл из repo для тех же материалов (лекции) совпадает с бандлом из source побайтно; расхождения —
  только материалы практик (экспорт пересобирает практики китом) и провенанс `lesson.folder` в manifest;
  блоки M1–M7 из README читки равны блокам PLAN.md по id, слагам и порядку (заголовки — темы README, ENV-56b);
- ссылки в страницах стенда ведут на страницы стенда и репозиторий читки, не на исходный репозиторий;
- подмена файла экспорта и удалённый export.json останавливают verify и сборку (rc 1);
- `--source source` остаётся рабочим (rc 0, 24 занятия).
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

import pytest

ROOT = Path(__file__).resolve().parents[1]
SOURCE_REPO = 'Alberelloo/Hypothesis-Testing-Course'
READER_REPO = 'Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027'
COURSE_FOLDER = '1. Дизайн и анализ экспериментов'

AUDIT_RUNNER = '''import os, runpy, sys
log_path, target = sys.argv[1], sys.argv[2]
fd = os.open(log_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC)
paths = []
def hook(event, args):
    if event == "open":
        try:
            p = args[0]
            if isinstance(p, (str, bytes, os.PathLike)):
                paths.append(os.path.abspath(os.fsdecode(p)))
        except Exception:
            pass
sys.addaudithook(hook)
sys.argv = [target] + sys.argv[3:]
code = 0
try:
    runpy.run_path(target, run_name="__main__")
except SystemExit as e:
    code = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
except BaseException:
    import traceback
    traceback.print_exc()
    code = 1
finally:
    os.write(fd, "\\n".join(paths).encode("utf-8"))
    os.close(fd)
sys.exit(code)
'''


def _run(args, cwd, env=None, timeout=900):
    return subprocess.run([sys.executable, '-X', 'utf8', *args], cwd=str(cwd), env=env,
                          capture_output=True, text=True, encoding='utf-8', timeout=timeout)


def _clone(source, dest):
    proc = subprocess.run(['git', 'clone', '--quiet', '--depth', '1', source.as_uri(), str(dest)],
                          capture_output=True, text=True, encoding='utf-8')
    assert proc.returncode == 0, proc.stderr
    return dest


def _tree(root):
    root = Path(root)
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob('*'))
            if p.is_file() and '.git' not in p.relative_to(root).parts}


def _under(path, parent):
    try:
        Path(path).resolve().relative_to(Path(parent).resolve())
        return True
    except ValueError:
        return False


def _copy_stand_code(root, dest):
    """Копия кода стенда и verify: site/, env/, practice-kit/kit/export.py — без материалов курса."""
    dest = Path(dest)
    ignore = shutil.ignore_patterns('__pycache__', '*.pyc', 'server.json')
    shutil.copytree(root / 'site', dest / 'site', ignore=ignore)
    shutil.copytree(root / 'env', dest / 'env', ignore=ignore)
    (dest / 'practice-kit' / 'kit').mkdir(parents=True)
    shutil.copyfile(root / 'practice-kit' / 'kit' / 'export.py',
                    dest / 'practice-kit' / 'kit' / 'export.py')


def _build_env(out):
    env = os.environ.copy()
    env['SITE_BUILD_DIR'] = str(out)
    env.pop('COURSE_READER_DIR', None)
    return env


def _build_repo(code_root, reader, out):
    return _run(['-I', str(Path(code_root) / 'site' / 'build_site.py'), '--source', 'repo',
                 '--reader', str(reader)], cwd=code_root, env=_build_env(out))


def _verify_cli(reader):
    return _run(['-m', 'practice_kit', 'verify', str(reader)], cwd=ROOT)


def _paths(doc):
    """`{id: path}` занятий из export.json — каталожные пути читки (ENV-56b)."""
    return {i['id']: i['path'] for i in doc['items'] if i['kind'] != 'bank'}


@pytest.fixture(scope='module')
def exported(tmp_path_factory):
    tmp = tmp_path_factory.mktemp('env34eb_export')
    src = _clone(ROOT, tmp / 'src')
    out = tmp / 'reader'
    proc = _run(['-m', 'practice_kit', 'export', '--out', str(out)], cwd=src)
    assert proc.returncode == 0, proc.stderr
    return {'src': src, 'out': out, 'doc': json.loads((out / 'export.json').read_text(encoding='utf-8'))}


@pytest.fixture(scope='module')
def built(exported, tmp_path_factory):
    tmp = tmp_path_factory.mktemp('env34eb_site')
    code = tmp / 'code'
    _copy_stand_code(ROOT, code)
    script = tmp / 'audit_run.py'
    script.write_text(AUDIT_RUNNER, encoding='utf-8')
    log = tmp / 'opens.txt'
    repo_out = tmp / 'repo_build'
    env = _build_env(repo_out)
    proc = _run(['-I', str(script), str(log), str(code / 'site' / 'build_site.py'), '--source', 'repo',
                 '--reader', str(exported['out'])], cwd=code, env=env)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    source_out = tmp / 'source_build'
    src_proc = _run(['-I', str(ROOT / 'site' / 'build_site.py')], cwd=ROOT, env=_build_env(source_out))
    assert src_proc.returncode == 0, src_proc.stdout + src_proc.stderr
    opened = [Path(line) for line in log.read_text(encoding='utf-8').splitlines() if line]
    return {'tmp': tmp, 'code': code, 'reader': exported['out'], 'repo_out': repo_out,
            'source_out': source_out, 'repo_proc': proc, 'source_proc': src_proc, 'opened': opened}


# ---------------------------------------------------------------- ENV-163: сборка из репозитория читки
def test_env163_repo_build_reads_only_reader(built, exported):
    proc = built['repo_proc']
    assert proc.returncode == 0, proc.stderr
    assert 'verify: OK' in proc.stdout
    assert 'lessons: 24' in proc.stdout and 'env: lessons 24' in proc.stdout
    assert 'course page: mermaid blocks replaced: 1, map legends removed: 1' in proc.stdout   # ENV-56b/c: карта → подсказка

    manifest = json.loads((built['repo_out'] / 'env' / 'manifest.json').read_text(encoding='utf-8'))
    assert [l['id'] for l in manifest['lessons']] == (
        [f'1.{n:02d}' for n in range(1, 18)] + [f'1.П{n}' for n in range(1, 8)])
    assert [b['id'] for b in manifest['blocks']] == [f'M{n}' for n in range(1, 8)]
    slides = sum(l['slides'] for l in manifest['lessons'])
    assert f'env: lessons 24, slides {slides}' in proc.stdout
    assert (built['repo_out'] / 'docs' / 'course-1' / 'l01.ipynb').is_file()
    assert (built['repo_out'] / 'env' / 'data' / 'l01.json').is_file()

    # Аудит открытых путей: код стенда и репозиторий читки, ни одного файла исходного репозитория.
    reader = built['reader']
    opened = built['opened']
    assert opened, 'аудит не записал ни одного open'
    for path in opened:
        assert not _under(path, ROOT), f'сборка читала исходный репозиторий: {path}'
    paths = _paths(exported['doc'])
    for rel in ('README.md', 'lectures/README.md', 'practices/README.md', f"{paths['01']}/lecture.ipynb",
                f"{paths['01']}/figures/manifest.json", f"{paths['П1']}/practice.ipynb", 'bank/index.md'):
        assert any(_under(path, reader / rel) for path in opened), f'не читался материал читки: {rel}'
    for rel in ('site/build_site.py', 'env/build.py', 'practice-kit/kit/export.py'):
        assert any(_under(path, built['code'] / rel) for path in opened), f'не читался код стенда: {rel}'


def test_env163_bundle_matches_source_for_same_materials(built, exported):
    src_env = _tree(built['source_out'] / 'env')
    repo_env = _tree(built['repo_out'] / 'env')

    # Материалы лекций — один и тот же снимок: файлы бандла совпадают побайтно.
    lec_rx = re.compile(r'^(?:data|notes)/l\d{2}\.json$|^(?:notebooks|figures)/l\d{2}/')
    lec_src = {k: v for k, v in src_env.items() if lec_rx.match(k)}
    lec_repo = {k: v for k, v in repo_env.items() if lec_rx.match(k)}
    assert lec_src == lec_repo

    # Всё, что не является материалами занятий, совпадает (статика, шаблоны, css/js/vendor).
    def shared(tree):
        return {k: v for k, v in tree.items()
                if not k.startswith(('data/', 'notes/', 'notebooks/', 'figures/', 'handout/', 'bank/'))
                and k != 'manifest.json'}
    assert shared(src_env) == shared(repo_env)

    # Расходятся только материалы практик (экспорт собирает практики китом; фигуры старых практик
    # не экспортируются) и провенанс manifest.json.
    for rel in sorted(set(src_env) | set(repo_env)):
        if src_env.get(rel) == repo_env.get(rel):
            continue
        assert rel == 'manifest.json' or re.match(r'^(?:data|notes)/p\d+\.json$', rel) or rel.startswith(
            ('notebooks/p', 'figures/p', 'handout/p', 'bank/')), f'неожиданное расхождение: {rel}'

    ma = json.loads(src_env['manifest.json'])
    mb = json.loads(repo_env['manifest.json'])
    assert list(ma) == list(mb)
    assert ma['schema_version'] == mb['schema_version'] and ma['product'] == mb['product']
    assert ma['vendor'] == mb['vendor']
    # Блоки: PLAN.md (source) и «Список материалов» README читки (repo) — одни модули, слаги и порядок
    # (ENV-56b); заголовки в repo — темы README, id по порядку.
    assert [(b['id'], b['slugs']) for b in ma['blocks']] == [(b['id'], b['slugs']) for b in mb['blocks']]
    assert [b['id'] for b in mb['blocks']] == [f'M{n}' for n in range(1, 8)]
    assert all(b['title'] == b['short'] and b['title'] for b in mb['blocks'])
    assert len({s for b in mb['blocks'] for s in b['slugs']}) == 24
    assert [l['id'] for l in ma['lessons']] == [l['id'] for l in mb['lessons']]
    la = {l['id']: l for l in ma['lessons']}
    lb = {l['id']: l for l in mb['lessons']}
    paths = _paths(exported['doc'])
    for lid in la:
        left, right = dict(la[lid]), dict(lb[lid])
        left.pop('folder')
        folder = right.pop('folder')
        if lid.startswith('1.П'):
            assert folder == paths['П' + lid[3:]]
            assert left != right       # практики в экспорте пересобраны китом — материалы другие
            for key in ('kind', 'title', 'about', 'hours', 'block'):      # метаданные — из export.json и README читки
                assert left[key] == right[key], (lid, key)
        else:
            assert left == right, f'{lid}: бандл лекции разошёлся с source кроме folder'
            assert folder == paths[lid[2:]]
            assert la[lid]['folder'].startswith(COURSE_FOLDER + '/')
        assert lb[lid]['hours'] == la[lid]['hours']           # часы из export.json = часам из паспорта источника
    manifest_text = repo_env['manifest.json'].decode('utf-8')
    assert COURSE_FOLDER + '/' not in manifest_text      # rel-пути источника в бандл не попали


def test_env163_links_rewritten_to_stand_and_reader(built, exported):
    docs = built['repo_out'] / 'docs'
    pages = {rel: data.decode('utf-8', 'replace') for rel, data in _tree(docs).items()
             if rel.endswith(('.md', '.ipynb'))}
    for rel, text in pages.items():
        assert SOURCE_REPO not in text, f'{rel}: осталась ссылка на исходный репозиторий'
    assert any(READER_REPO in text for text in pages.values())

    paths = _paths(exported['doc'])
    p1 = pages['course-1/p1.ipynb']
    assert f'colab.research.google.com/github/{READER_REPO}/blob/main/{quote(paths["П1"] + "/practice.ipynb", safe="/")}' in p1
    assert f'github.com/{READER_REPO}/tree/main/{quote(paths["П1"], safe="/")}' in p1
    bank_index = pages['course-1/bank/index.md']
    assert '](../p1.ipynb)' in bank_index                       # ссылка на семинар — страница стенда

    # Ссылки между лекциями в ноутбуках — страницы стенда (URL-форма, как у mkdocs-jupyter).
    assert any(re.search(r'\]\(\.\./l\d{2}/\)', text) for rel, text in pages.items() if rel.endswith('.ipynb'))
    # Страницы банка совпадают с source-сборкой: один и тот же снимок и одно и то же переписывание.
    src_bank = _tree(built['source_out'] / 'docs' / 'course-1' / 'bank')
    repo_bank = _tree(docs / 'course-1' / 'bank')
    assert src_bank == repo_bank
    # ENV-56b/c: страница курса — ссылки таблиц переписаны в страницы стенда, Mermaid заменён абзацем-подсказкой о
    # таблицах (без ссылки на «Лекторий»: бандл страницами не публикуется, ADR 0046), легенда карты удалена;
    # ссылки «П1» в текстах занятий остались (id не менялись).
    course = pages['course-1/index.md']
    assert '```mermaid' not in course and '(<' not in course
    assert '](l01.ipynb)' in course and '](p1.ipynb)' in course and '](bank/index.md)' in course
    assert '\nКарта прохождения по семи темам' in course and 'в таблицах «Лекции» и «Практики» ниже' in course
    assert '«Лекторий»' not in course and 'env/index.html' not in course
    assert 'Сплошная рамка узла' not in course and 'пунктир' not in course
    assert '```mermaid' in (built['source_out'] / 'docs' / 'course-1' / 'index.md').read_text(encoding='utf-8')


def test_env163_source_mode_still_builds(built):
    proc = built['source_proc']
    assert proc.returncode == 0, proc.stderr
    assert 'lessons: 24' in proc.stdout and 'env: lessons 24' in proc.stdout
    manifest = json.loads((built['source_out'] / 'env' / 'manifest.json').read_text(encoding='utf-8'))
    assert len(manifest['lessons']) == 24


# ---------------------------------------------------------------- ENV-163: verify-ошибка останавливает сборку
def test_env163_tampered_export_stops_build(exported, tmp_path):
    target = exported['out'] / _paths(exported['doc'])['01'] / 'lecture.ipynb'
    original = target.read_bytes()
    target.write_bytes(original + b'\n')
    try:
        verify_proc = _verify_cli(exported['out'])
        assert verify_proc.returncode == 1 and verify_proc.stdout == ''
        assert 'sha256 не совпал' in verify_proc.stderr
        dest = tmp_path / 'build'
        proc = _build_repo(ROOT, exported['out'], dest)
        assert proc.returncode == 1, proc.stdout
        assert 'ОШИБКА' in proc.stderr and 'sha256 не совпал' in proc.stderr
        assert not dest.exists(), 'при ошибке verify бандл не должен собираться'
    finally:
        target.write_bytes(original)


def test_env163_missing_export_json_stops_build(exported, tmp_path):
    manifest = exported['out'] / 'export.json'
    original = manifest.read_bytes()
    manifest.unlink()
    try:
        verify_proc = _verify_cli(exported['out'])
        assert verify_proc.returncode == 1 and 'export.json' in verify_proc.stderr
        dest = tmp_path / 'build'
        proc = _build_repo(ROOT, exported['out'], dest)
        assert proc.returncode == 1, proc.stdout
        assert 'export.json' in proc.stderr
        assert not dest.exists()
    finally:
        manifest.write_bytes(original)


def test_env163_repo_requires_reader(tmp_path):
    env = _build_env(tmp_path / 'build')
    proc = _run(['-I', str(ROOT / 'site' / 'build_site.py'), '--source', 'repo'], cwd=ROOT, env=env)
    assert proc.returncode == 2
    assert '--reader' in proc.stderr
