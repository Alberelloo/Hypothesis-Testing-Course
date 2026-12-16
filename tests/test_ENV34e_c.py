"""ENV-34e-c: публикация экспорта в публичный репозиторий читки (ENV-165, specs/ENV-34e.md §D).

Инвариант ENV-165 (структурный): в корне опубликованного AITH-2027 только `README.md`, `export.json`,
`lectures/`, `practices/`, `bank/`; нет каталога курса, `practice-kit/`, `docs/decisions/`, `tests/`,
`reports/`, `PLAN.md`; клон проходит `verify`; последний коммит — `Publish <source.commit>`; локальный
SHA-256 remote в тесте.

Проверки:
- публикация реального экспорта (из неглубокого клона HEAD, как в test_ENV34e.py) в локальный
  bare-репозиторий с `--object-format=sha256`, в который заранее положен старый снимок ветки с
  внутренностями: после публикации старый снимок исчез, корень — только материалы §B, история — один
  коммит `Publish <source.commit>`, клон проходит `verify` и побайтно равен экспорту;
- подмена байта, лишний файл (включая `truth.json`) и пропавший файл в клоне — `verify` красный;
- хост с `core.autocrlf=true` (Git for Windows): публикация и пост-пушный `verify` клона зелёные,
  байты клона = байты экспорта; CRLF-порча файла в клоне — `verify` красный (ENV-34e-c-fix);
- паблишер отказывает на подменённом/загрязнённом экспорте ДО push (в remote пусто);
- `--no-push` (тест-режим) не меняет remote и печатает команду push;
- локальный remote с SHA-1 отвергается (публичный репозиторий — SHA-256);
- порог 100 МБ на файл: функция `scan_sizes`; на реальном экспорте превышения нет;
- границы CLI: без аргументов — код 2.

Сеть не используется: remote — временный локальный bare-репозиторий (git-пути только локальные).
"""
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from practice_kit import export as X  # noqa: E402

READER_ROOT_ENTRIES = {'README.md', 'export.json', 'lectures', 'practices', 'bank'}
FORBIDDEN_ROOTS = ('1. Дизайн и анализ экспериментов', 'practice-kit', 'docs', 'tests', 'reports',
                   'PLAN.md', 'figures', 'ai-track', 'site', 'env')
OLD_MARKERS = ('old_snapshot.txt', 'PLAN.md', 'practice-kit/old.txt', 'tests/old.txt',
               'reports/old.txt', 'docs/decisions/old.md')


def _git(cwd, *args):
    # Тестовые clone/checkout — тоже побайтно, без EOL-преобразований хоста.
    proc = subprocess.run(['git', '-c', 'core.autocrlf=false', '-C', str(cwd),
                           '-c', 'user.name=t', '-c', 'user.email=t@t', *args],
                          capture_output=True, text=True, encoding='utf-8')
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


def _run(args, cwd=ROOT, env=None):
    return subprocess.run([sys.executable, '-X', 'utf8', *args], cwd=str(cwd), capture_output=True,
                          text=True, encoding='utf-8', env=env)


def _publish(export_dir, remote, *extra, env=None):
    return _run([str(ROOT / 'site' / 'publish_reader.py'), '--export', str(export_dir),
                 '--remote', str(remote), *extra], env=env)


def _autocrlf_env(tmp_path):
    """Окружение как у Git for Windows: core.autocrlf=true в global config."""
    cfg = tmp_path / 'gitconfig_autocrlf'
    cfg.write_text('[core]\n\tautocrlf = true\n\teol = crlf\n', encoding='utf-8')
    env = os.environ.copy()
    env['GIT_CONFIG_GLOBAL'] = str(cfg)
    return env


def _make_bare(path, fmt='sha256'):
    proc = subprocess.run(['git', 'init', '--bare', '--quiet', '--object-format=' + fmt, '-b', 'main',
                           str(path)], capture_output=True, text=True, encoding='utf-8')
    assert proc.returncode == 0, proc.stderr
    return path


def _hashes(root):
    root = Path(root)
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob('*'))
            if p.is_file() and '.git' not in p.relative_to(root).parts}


def _load_publisher():
    spec = importlib.util.spec_from_file_location('publish_reader_under_test',
                                                  str(ROOT / 'site' / 'publish_reader.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _ls_remote(remote):
    proc = subprocess.run(['git', 'ls-remote', str(remote)], capture_output=True, text=True,
                          encoding='utf-8')
    assert proc.returncode == 0, proc.stderr
    return proc.stdout.strip()


def _paths(doc):
    """`{id: path}` занятий из export.json — каталожные пути читки (ENV-56b)."""
    return {i['id']: i['path'] for i in doc['items'] if i['kind'] != 'bank'}


@pytest.fixture(scope='module')
def exported(tmp_path_factory):
    tmp = tmp_path_factory.mktemp('env34ec_export')
    src = tmp / 'src'
    proc = subprocess.run(['git', 'clone', '--quiet', '--depth', '1', ROOT.as_uri(), str(src)],
                          capture_output=True, text=True, encoding='utf-8')
    assert proc.returncode == 0, proc.stderr
    out = tmp / 'reader'
    proc = _run(['-m', 'practice_kit', 'export', '--out', str(out)], cwd=src)
    assert proc.returncode == 0, proc.stderr
    return {'out': out, 'doc': json.loads((out / 'export.json').read_text(encoding='utf-8'))}


@pytest.fixture(scope='module')
def published(exported, tmp_path_factory):
    tmp = tmp_path_factory.mktemp('env34ec_publish')
    remote = _make_bare(tmp / 'aith.git')
    old = tmp / 'old'
    old.mkdir()
    (old / 'old_snapshot.txt').write_text('старый снимок\n', encoding='utf-8')
    (old / 'PLAN.md').write_text('# старый план\n', encoding='utf-8')
    for rel, text in (('1. Дизайн и анализ экспериментов/old.txt', 'old\n'),
                      ('practice-kit/old.txt', 'old\n'), ('tests/old.txt', 'old\n'),
                      ('reports/old.txt', 'old\n'), ('docs/decisions/old.md', 'old\n')):
        path = old / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
    _git(old, 'init', '-q', '--object-format=sha256', '-b', 'main')
    _git(old, 'add', '-A')
    _git(old, 'commit', '-q', '-m', 'Initial import: old snapshot')
    _git(old, 'push', '-q', '--force', str(remote), 'main')
    assert 'refs/heads/main' in _ls_remote(remote)
    proc = _publish(exported['out'], remote)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    clone = tmp / 'clone'
    _git(tmp, 'clone', '-q', '--branch', 'main', str(remote), str(clone))
    return {'tmp': tmp, 'remote': remote, 'clone': clone, 'proc': proc}


# ---------------------------------------------------------------- ENV-165: публичный репозиторий = экспорт
def test_env165_public_reader_repo_is_export(exported, published):
    clone, out, doc = published['clone'], exported['out'], exported['doc']
    commit = doc['source']['commit']
    proc = published['proc']
    assert f"Publish {commit}" in proc.stdout
    assert 'verify OK' in proc.stdout and 'клон: verify OK' in proc.stdout

    # Локальный remote и клон — SHA-256.
    assert _git(clone, 'rev-parse', '--show-object-format').strip() == 'sha256'
    assert _git(published['remote'], 'rev-parse', '--show-object-format').strip() == 'sha256'

    # В корне только README.md, export.json, lectures/, practices/, bank/; старого снимка нет.
    assert {p.name for p in clone.iterdir() if p.name != '.git'} == READER_ROOT_ENTRIES
    for name in FORBIDDEN_ROOTS:
        assert not (clone / name).exists(), name
    for rel in OLD_MARKERS:
        assert not (clone / rel).exists(), f'старый снимок остался: {rel}'

    # Внутренностей и истины нет (детекторы кита), клон побайтно равен экспорту.
    hashes = _hashes(clone)
    for rel in hashes:
        assert X.forbidden_reason(rel) is None, rel
    assert hashes == _hashes(out)

    # Последний коммит — Publish <source.commit>; история — один коммит.
    assert _git(clone, 'log', '--format=%s').splitlines() == [f'Publish {commit}']
    assert _git(clone, 'rev-list', '--count', 'HEAD').strip() == '1'

    # Клон проходит verify (ENV-165).
    errors, stats = X.verify(clone)
    assert errors == [], errors
    assert stats.get('publish_subject') == f'Publish {commit}'
    verify_proc = _run(['-m', 'practice_kit', 'verify', str(clone)])
    assert verify_proc.returncode == 0 and verify_proc.stdout.startswith('OK '), verify_proc.stderr
    assert 'Publish совпал' in verify_proc.stdout


def test_env165_clone_verify_with_autocrlf_config(exported, tmp_path):
    """ENV-34e-c-fix: хост с core.autocrlf=true не портит снимок и клон (байты = sha256 манифеста)."""
    remote = _make_bare(tmp_path / 'aith_autocrlf.git')
    proc = _publish(exported['out'], remote, env=_autocrlf_env(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert 'клон: verify OK' in proc.stdout

    clone = tmp_path / 'clone'
    _git(tmp_path, 'clone', '-q', '--branch', 'main', str(remote), str(clone))
    errors, _stats = X.verify(clone)
    assert errors == [], errors
    # Байты клона совпадают с экспортом, включая CRLF там, где он был в экспорте.
    assert _hashes(clone) == _hashes(exported['out'])
    verify_proc = _run(['-m', 'practice_kit', 'verify', str(clone)])
    assert verify_proc.returncode == 0 and verify_proc.stdout.startswith('OK '), verify_proc.stderr

    # Детектор: CRLF-порча файла в клоне (что и делал autocrlf=true) -> verify красный.
    bank = clone / 'bank' / 'index.md'
    raw = bank.read_bytes()
    assert b'\r\n' not in raw
    bank.write_bytes(raw.replace(b'\n', b'\r\n'))
    errors, _ = X.verify(clone)
    assert any('sha256 не совпал' in reason for _, reason in errors), errors
    bad = _run(['-m', 'practice_kit', 'verify', str(clone)])
    assert bad.returncode == 1 and bad.stdout == ''


def test_env165_tampering_and_extra_file_red(published, exported, tmp_path):
    base = published['clone']
    copy = tmp_path / 'tampered'
    shutil.copytree(base, copy)
    paths = _paths(exported['doc'])

    # Подмена байта -> verify красный (sha256 не совпал), CLI rc 1.
    lecture = copy / paths['01'] / 'lecture.ipynb'
    original = lecture.read_bytes()
    lecture.write_bytes(original + b'\n')
    errors, _ = X.verify(copy)
    assert any('sha256 не совпал' in reason for _, reason in errors), errors
    proc = _run(['-m', 'practice_kit', 'verify', str(copy)])
    assert proc.returncode == 1 and proc.stdout == ''
    assert any(line.startswith('ОШИБКА ') for line in proc.stderr.splitlines()), proc.stderr
    lecture.write_bytes(original)
    assert X.verify(copy)[0] == []

    # Лишний файл истины -> красный.
    truth = copy / paths['П2'] / 'data' / 'truth.json'
    truth.write_text('{"a": 1}', encoding='utf-8')
    errors, _ = X.verify(copy)
    reasons = '\n'.join(f'{p}: {r}' for p, r in errors)
    assert 'истина' in reasons and 'лишний файл' in reasons, reasons
    truth.unlink()

    # Обычный лишний файл -> красный.
    junk = copy / paths['П2'] / 'notes.txt'
    junk.write_text('x\n', encoding='utf-8')
    errors, _ = X.verify(copy)
    assert any('лишний файл' in reason for _, reason in errors), errors
    junk.unlink()

    # Пропавший файл -> красный.
    (copy / 'bank' / 'index.md').unlink()
    errors, _ = X.verify(copy)
    assert any('отсутствует' in reason for _, reason in errors), errors


# ---------------------------------------------------------------- ENV-165: отказы паблишера
@pytest.mark.parametrize('case', ['tampered', 'extra_truth'])
def test_env165_publisher_refuses_bad_export_before_push(exported, tmp_path, case):
    bad = tmp_path / ('bad_' + case)
    shutil.copytree(exported['out'], bad)
    paths = _paths(exported['doc'])
    if case == 'tampered':
        target = bad / paths['01'] / 'lecture.ipynb'
        target.write_bytes(target.read_bytes() + b'\n')
        expected = 'sha256 не совпал'
    else:
        target = bad / paths['П2'] / 'data' / 'truth.json'
        target.write_text('{"a": 1}', encoding='utf-8')
        expected = 'истина'
    remote = _make_bare(tmp_path / ('aith_' + case + '.git'))
    proc = _publish(bad, remote)
    assert proc.returncode == 1, proc.stdout
    assert expected in proc.stderr, proc.stderr
    assert _ls_remote(remote) == '', 'при красном экспорте push не должен выполняться'


def test_env165_dry_run_does_not_push(exported, tmp_path):
    remote = _make_bare(tmp_path / 'aith_dry.git')
    proc = _publish(exported['out'], remote, '--no-push')
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert 'не выполнялся' in proc.stdout and 'git push --force' in proc.stdout
    assert _ls_remote(remote) == '', 'тест-режим не должен менять remote'


def test_env165_sha256_remote_required(exported, tmp_path):
    remote = _make_bare(tmp_path / 'aith_sha1.git', fmt='sha1')
    assert _git(remote, 'rev-parse', '--show-object-format').strip() == 'sha1'
    proc = _publish(exported['out'], remote)
    assert proc.returncode == 1, proc.stdout
    assert 'sha256' in proc.stderr.lower(), proc.stderr
    assert _ls_remote(remote) == ''


def test_env165_size_guard(exported, tmp_path):
    publisher = _load_publisher()
    report = publisher.scan_sizes(exported['out'])
    assert report['files'] > 0 and report['total_bytes'] > 0
    assert report['largest_bytes'] <= publisher.MAX_FILE_BYTES
    assert report['largest_path'] and (exported['out'] / report['largest_path']).is_file()

    small = tmp_path / 'size'
    small.mkdir()
    (small / 'small.bin').write_bytes(b'x' * 10)
    assert publisher.scan_sizes(small, limit=10)['total_bytes'] == 10
    (small / 'big.bin').write_bytes(b'x' * 11)
    with pytest.raises(publisher.PublishError, match='слишком большие файлы'):
        publisher.scan_sizes(small, limit=10)


def test_env165_cli_usage(tmp_path):
    assert _run([str(ROOT / 'site' / 'publish_reader.py')]).returncode == 2
    assert _run([str(ROOT / 'site' / 'publish_reader.py'), '--export', str(tmp_path)]).returncode == 2
