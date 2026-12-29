"""P1-05-5 (I13): «Лекторий» = ноутбуки — `env/build.py --check`.

Инвариант I13 (`specs/P1-05.md` §9): после пересборки 24/24 sha совпадают; `--check` ловит расхождение
(тест на подмене). Только stdlib: без сборки сайта, без браузера. `--root`/`--out` — для временного
мини-репозитория; по умолчанию `--check` читает `site_build/env/manifest.json` корня репозитория.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / 'env' / 'build.py'
ENV = ROOT / 'site_build' / 'env'
MANIFEST = ENV / 'manifest.json'


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _run(*args):
    return subprocess.run([sys.executable, str(BUILD), '--check', *args],
                          cwd=str(ROOT), capture_output=True, text=True, encoding='utf-8')


def _mini_repo(tmp_path):
    """Мини-репозиторий: источник, копия в бандле и манифест с честным sha256."""
    root = tmp_path
    folder = root / '1. Курс' / '01. Тест'
    folder.mkdir(parents=True)
    src = folder / 'lecture.ipynb'
    src.write_text('{"cells": [{"cell_type": "markdown", "source": ["привет"]}]}', encoding='utf-8')
    art = root / 'site_build' / 'env' / 'notebooks' / 'l01' / 'lecture.ipynb'
    art.parent.mkdir(parents=True)
    art.write_bytes(src.read_bytes())
    manifest = {'schema_version': 2, 'lessons': [{
        'id': '1.01', 'slug': 'l01', 'folder': '1. Курс/01. Тест',
        'notebook': {'path': 'notebooks/l01/lecture.ipynb', 'name': 'lecture.ipynb', 'sha256': _sha(src)},
    }]}
    (root / 'site_build' / 'env' / 'manifest.json').write_text(
        json.dumps(manifest, ensure_ascii=False), encoding='utf-8')
    return root, src, art


def test_P1_05_5_check_ok_on_current_bundle():
    """I13: на текущем артефакте `--check` — код 0 и 24/24 ok; sha источника = манифест = копия бандла."""
    if not MANIFEST.is_file():
        pytest.skip('site_build/env/manifest.json нет — сборка не выполнялась (python site/build_site.py)')
    res = _run()
    assert res.returncode == 0, res.stdout + res.stderr
    manifest = json.loads(MANIFEST.read_text(encoding='utf-8'))
    lessons = manifest['lessons']
    assert len(lessons) == 24, f'в «Лектории» {len(lessons)} предметов, ожидалось 24'
    ok_rows = [line for line in res.stdout.splitlines() if line.rstrip().endswith(' · ok')]
    assert len(ok_rows) == 24, res.stdout
    for lesson in lessons:
        assert f"{lesson['id']} · {lesson['slug']} · ok" in res.stdout
        nb = lesson['notebook']
        src = ROOT / lesson['folder'] / nb['name']
        art = ENV / 'notebooks' / lesson['slug'] / nb['name']
        assert src.is_file() and art.is_file(), lesson['id']
        assert _sha(src) == nb['sha256'] == _sha(art), lesson['id']
    assert 'РАСХОЖДЕНИЕ' not in res.stdout


def test_P1_05_5_check_does_not_write(tmp_path):
    """I13: `--check` — без сборки: манифест и обе копии не меняются."""
    root, src, art = _mini_repo(tmp_path)
    manifest = root / 'site_build' / 'env' / 'manifest.json'
    before = (manifest.read_bytes(), src.read_bytes(), art.read_bytes())
    res = _run('--root', str(root))
    assert res.returncode == 0, res.stdout + res.stderr
    assert (manifest.read_bytes(), src.read_bytes(), art.read_bytes()) == before


def test_P1_05_5_check_catches_substituted_source(tmp_path):
    """I13: источник подменён после сборки — код 1, в выводе id и слово РАСХОЖДЕНИЕ."""
    root, src, _art = _mini_repo(tmp_path)
    assert _run('--root', str(root)).returncode == 0
    src.write_text(src.read_text(encoding='utf-8') + ' ', encoding='utf-8')
    res = _run('--root', str(root))
    assert res.returncode == 1, res.stdout + res.stderr
    assert '1.01' in res.stdout
    assert '1.01 · l01 · РАСХОЖДЕНИЕ' in res.stdout
    assert 'Итог: 0 из 1 ok' in res.stdout


def test_P1_05_5_check_catches_substituted_bundle_copy(tmp_path):
    """I13: копия ноутбука в бандле подменена — код 1 и название предмета."""
    root, _src, art = _mini_repo(tmp_path)
    art.write_bytes(art.read_bytes() + b'\n')
    res = _run('--root', str(root))
    assert res.returncode == 1, res.stdout + res.stderr
    assert '1.01 · l01 · РАСХОЖДЕНИЕ' in res.stdout


def test_P1_05_5_check_missing_manifest_or_file(tmp_path):
    """I13: нет манифеста или нет ноутбука-источника — код 1 (не молчаливый ok)."""
    root, src, _art = _mini_repo(tmp_path)
    src.unlink()
    res = _run('--root', str(root))
    assert res.returncode == 1, res.stdout + res.stderr
    assert '1.01 · l01 · РАСХОЖДЕНИЕ' in res.stdout
    (root / 'site_build' / 'env' / 'manifest.json').unlink()
    res = _run('--root', str(root))
    assert res.returncode == 1, res.stdout + res.stderr
    assert 'манифест' in res.stdout.lower()
