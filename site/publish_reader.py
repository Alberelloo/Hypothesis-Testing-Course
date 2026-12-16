#!/usr/bin/env python3
"""ENV-34e-c: публикация каталога экспорта в публичный репозиторий читки (SHA-256).

Публичный репозиторий читки AITH-2027 — снимок экспорта: один корневой коммит
`Publish <source.commit>`, история источника не переносится (SHA-1 источника != SHA-256
публичного репозитория, ADR 0044). Каждая публикация собирает коммит в чистом временном
репозитории `git init --object-format=sha256` и заменяет ветку целиком
(`git push --force`): старый снимок исчезает.

Порядок:
1. `verify` экспорта кодом кита (`practice-kit/kit/export.py`): схема, sha256 файлов,
   запрещённые пути и ключи (E5: истина, генераторы, внутренности).
2. Проверки до push: объектный формат SHA-256 (снимок и локальный remote), запрещённые
   пути, размер (ни один файл не больше 100 МБ), сводка по размеру печатается.
3. Копия экспорта (без `.git`) -> чистый SHA-256 репозиторий, коммит
   `Publish <source.commit>`, ещё один `verify` уже с `.git`.
4. `git push --force <remote> HEAD:refs/heads/<branch>` (по умолчанию `main`).
5. Клон remote -> `verify` клона, проверка сообщения коммита, числа коммитов (один),
   формата SHA-256 и побайтного совпадения дерева с экспортом. Публикация считается
   успешной только при зелёном `verify` на клоне (ENV-165). Все git-вызовы идут с
   `-c core.autocrlf=false`: байты экспорта (включая CRLF в части файлов) сохраняются
   в blob'ах снимка и в рабочей копии клона независимо от system/global git config.

Только stdlib + git. Remote (URL или локальный путь) — обязательный параметр.
`--no-push` — тест-режим: коммит собирается и проверяется, remote не меняется.
Если `verify` экспорта красен, push не выполняется.

Использование:
    python site/publish_reader.py --export <dir> --remote <url|path>
    python site/publish_reader.py --export <dir> --remote <url|path> --no-push
Коды: 0 — публикация подтверждена клоном (или тест-режим прошёл); 1 — ошибка проверки
или публикации; 2 — неверное использование.
"""
import argparse
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPORT_MODULE = ROOT / 'practice-kit' / 'kit' / 'export.py'
MAX_FILE_BYTES = 100 * 1024 * 1024
GIT_IDENTITY = ['-c', 'user.name=course-publisher',
                '-c', 'user.email=course-publisher@users.noreply.github.com']
# EOL-байты экспорта — часть sha256-манифеста: никаких CRLF-преобразований ни при add/commit
# снимка, ни при клоне после push. Без этого system/global `core.autocrlf=true` (Git for Windows)
# меняет байты текстовых файлов: CRLF в экспорте превращается в LF в blob'ах снимка, а LF — в CRLF
# при клоне на Windows; `verify` клона падает с «sha256 не совпал с манифестом».
GIT_NO_EOL = ['-c', 'core.autocrlf=false', '-c', 'core.safecrlf=false']


class PublishError(Exception):
    """Ошибка публикации: текст — путь и причина."""


def _load_export_module():
    """`verify` из кита — код стенда, а не материалы; грузим по пути, как build_site.py."""
    if not EXPORT_MODULE.is_file():
        raise PublishError(f'нет {EXPORT_MODULE}: нужен verify из кита (код стенда)')
    spec = importlib.util.spec_from_file_location('course_export_verify', str(EXPORT_MODULE))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _git(args, cwd, check=True):
    proc = subprocess.run(['git', *GIT_NO_EOL, *GIT_IDENTITY, *args], cwd=str(cwd), capture_output=True,
                          text=True, encoding='utf-8')
    if check and proc.returncode != 0:
        detail = (proc.stderr or proc.stdout).strip()
        raise PublishError(f"git {' '.join(args)}: {detail}")
    return proc


def _format_errors(errors):
    return '\n'.join(f'ОШИБКА {where}: {reason}' for where, reason in errors)


def _is_url(remote):
    """URL/ssh/scp-подобный remote? Windows-диск вида C:\\ или C:/ — не URL."""
    if '://' in remote or remote.startswith('git@'):
        return True
    head = remote.split('/', 1)[0].split('\\', 1)[0]
    if ':' in head:
        before = head.split(':', 1)[0]
        return not (len(before) == 1 and before.isalpha())
    return False


def _local_remote(remote):
    if _is_url(remote):
        return None
    path = Path(remote)
    return path if path.is_absolute() else Path.cwd() / path


def _check_local_remote_format(path):
    """Локальный remote должен быть SHA-256 (пустой/не-git каталог пропускаем — ошибку даст push)."""
    path = Path(path)
    if not path.exists():
        return
    proc = subprocess.run(['git', '-C', str(path), 'rev-parse', '--show-object-format'],
                          capture_output=True, text=True, encoding='utf-8')
    if proc.returncode == 0:
        fmt = proc.stdout.strip()
        if fmt != 'sha256':
            raise PublishError(f'remote {path}: объектный формат {fmt!r}, ожидается '
                               f"'sha256' (публичный репозиторий читки — SHA-256, ADR 0044)")


def scan_sizes(root, limit=MAX_FILE_BYTES):
    """Сводка по файлам (без .git); отказ, если какой-то файл больше `limit` байт."""
    root = Path(root)
    files = total = 0
    largest_path, largest_bytes = '', 0
    oversized = []
    for path in sorted(root.rglob('*')):
        rel = path.relative_to(root)
        if '.git' in rel.parts or not path.is_file():
            continue
        size = path.stat().st_size
        files += 1
        total += size
        if size > largest_bytes:
            largest_path, largest_bytes = rel.as_posix(), size
        if size > limit:
            oversized.append((rel.as_posix(), size))
    if oversized:
        lines = '\n'.join(f'ОШИБКА {rel}: {size} байт > {limit} байт (порог на файл)'
                          for rel, size in oversized)
        raise PublishError(f'слишком большие файлы:\n{lines}')
    return {'files': files, 'total_bytes': total,
            'largest_path': largest_path, 'largest_bytes': largest_bytes}


def _human_size(n):
    if n >= 1024 * 1024:
        return f'{n / (1024 * 1024):.1f} МБ'
    if n >= 1024:
        return f'{n / 1024:.1f} КБ'
    return f'{n} Б'


def _tree_hashes(root):
    root = Path(root)
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob('*'))
            if p.is_file() and '.git' not in p.relative_to(root).parts}


def _object_format(repo):
    proc = _git(['rev-parse', '--show-object-format'], cwd=repo, check=False)
    return (proc.stdout or '').strip() if proc.returncode == 0 else ''


def _check_sha256(repo, what):
    fmt = _object_format(repo)
    if fmt != 'sha256':
        raise PublishError(f"{what}: объектный формат {fmt!r}, ожидается 'sha256' "
                           f'(публичный репозиторий читки — SHA-256)')


def publish(export_dir, remote, branch='main', push=True, keep_temp=False,
            limit=MAX_FILE_BYTES, log=print):
    """Публикует экспорт `export_dir` в `remote`; возвращает сводку. Ошибки — PublishError."""
    export_dir = Path(export_dir)
    if not export_dir.is_dir():
        raise PublishError(f'{export_dir}: каталог экспорта не существует')
    if not remote:
        raise PublishError('не задан remote (URL или локальный путь публичного репозитория)')
    if not branch or branch.startswith('-') or any(c in branch for c in '/\\ '):
        raise PublishError(f'недопустимая ветка {branch!r}')
    local_remote = _local_remote(remote)
    remote_arg = str(local_remote.resolve()) if local_remote is not None else remote
    if local_remote is not None:
        _check_local_remote_format(local_remote.resolve())

    module = _load_export_module()
    errors, stats = module.verify(export_dir)
    if errors:
        raise PublishError(f'экспорт {export_dir} не прошёл verify ({len(errors)} ошибок):\n'
                           + _format_errors(errors))
    doc = json.loads((export_dir / 'export.json').read_text(encoding='utf-8'))
    source_commit = doc['source']['commit']
    subject = f'Publish {source_commit}'

    sizes = scan_sizes(export_dir, limit)
    export_hashes = _tree_hashes(export_dir)
    bad = [(rel, module.forbidden_reason(rel)) for rel in export_hashes if module.forbidden_reason(rel)]
    if bad:
        raise PublishError('запрещённые пути в экспорте (E5):\n'
                           + '\n'.join(f'ОШИБКА {rel}: {reason}' for rel, reason in bad))
    top = sorted({rel.split('/', 1)[0] for rel in export_hashes})
    unknown = [name for name in top if name not in module.TOP_ENTRIES]
    if unknown:
        raise PublishError(f"в корне экспорта лишние каталоги/файлы: {unknown} (допустимы {list(module.TOP_ENTRIES)})")

    work = Path(tempfile.mkdtemp(prefix='publish_reader_'))
    result = {
        'export': str(export_dir), 'remote': remote_arg, 'branch': branch, 'pushed': False,
        'clone_verified': False, 'source_commit': source_commit, 'subject': subject,
        'files': sizes['files'], 'total_bytes': sizes['total_bytes'],
        'largest_path': sizes['largest_path'], 'largest_bytes': sizes['largest_bytes'],
        'verify': stats,
    }
    try:
        repo = work / 'repo'
        shutil.copytree(export_dir, repo, ignore=shutil.ignore_patterns('.git'))
        copied = _tree_hashes(repo)
        if copied != export_hashes:
            missing = sorted(set(export_hashes) - set(copied))[:5]
            extra = sorted(set(copied) - set(export_hashes))[:5]
            changed = sorted(k for k in set(copied) & set(export_hashes)
                             if copied[k] != export_hashes[k])[:5]
            raise PublishError(f'копирование экспорта разошлось: пропали {missing}, '
                               f'лишние {extra}, изменились {changed}')
        _git(['init', '-q', '--object-format=sha256', '-b', branch], cwd=repo)
        _check_sha256(repo, 'снимок')
        _git(['add', '-A'], cwd=repo)
        _git(['commit', '-q', '-m', subject], cwd=repo)
        _check_sha256(repo, 'снимок')
        pre_errors, _pre_stats = module.verify(repo)
        if pre_errors:
            raise PublishError('снимок после коммита не прошёл verify:\n' + _format_errors(pre_errors))
        count = _git(['rev-list', '--count', 'HEAD'], cwd=repo).stdout.strip()
        if count != '1':
            raise PublishError(f'история снимка — {count} коммитов, ожидается один (снимок без истории)')

        log(f"экспорт: verify OK {export_dir} — предметов {stats.get('items')}, файлов {stats.get('files')}")
        log(f"размер: {_human_size(sizes['total_bytes'])} ({sizes['files']} файлов), самый большой "
            f"{sizes['largest_path']} — {_human_size(sizes['largest_bytes'])}; "
            f"порог на файл {_human_size(limit)} не превышен")
        log(f'коммит: {subject!r}, ветка {branch}, объектный формат sha256, история — один коммит')

        if not push:
            log(f'push: не выполнялся (--no-push); команда: git push --force {remote_arg} '
                f'HEAD:refs/heads/{branch}')
            return result

        proc = _git(['push', '--force', '--porcelain', remote_arg, f'HEAD:refs/heads/{branch}'],
                    cwd=repo, check=False)
        if proc.returncode != 0:
            raise PublishError(f'push в {remote} не удался: {(proc.stderr or proc.stdout).strip()}')
        result['pushed'] = True
        log(f'push: OK {remote} → {branch} (--force: снимок заменён целиком)')

        clone = work / 'clone'
        clone_proc = _git(['clone', '-q', '--branch', branch, '--single-branch',
                           remote_arg, str(clone)], cwd=work, check=False)
        if clone_proc.returncode != 0:
            raise PublishError(f'push выполнен, но клон {remote} не получился: '
                               f'{(clone_proc.stderr or clone_proc.stdout).strip()}')
        _check_sha256(clone, 'клон')
        clone_errors, clone_stats = module.verify(clone)
        if clone_errors:
            raise PublishError('push выполнен, но публикация НЕ подтверждена: клон не прошёл verify:\n'
                               + _format_errors(clone_errors))
        got_subject = _git(['log', '-1', '--format=%s'], cwd=clone).stdout.strip()
        if got_subject != subject:
            raise PublishError(f'push выполнен, но последний коммит клона {got_subject!r} != {subject!r}')
        clone_count = _git(['rev-list', '--count', 'HEAD'], cwd=clone).stdout.strip()
        if clone_count != '1':
            raise PublishError(f'push выполнен, но в истории клона {clone_count} коммитов — ожидается один (снимок)')
        clone_hashes = _tree_hashes(clone)
        if clone_hashes != export_hashes:
            missing = sorted(set(export_hashes) - set(clone_hashes))[:5]
            extra = sorted(set(clone_hashes) - set(export_hashes))[:5]
            changed = sorted(k for k in set(clone_hashes) & set(export_hashes)
                             if clone_hashes[k] != export_hashes[k])[:5]
            raise PublishError(f'push выполнен, но клон не совпал с экспортом: пропали {missing}, '
                               f'лишние {extra}, изменились {changed}')
        result.update(clone_verified=True, clone_verify=clone_stats)
        log(f"клон: verify OK — предметов {clone_stats.get('items')}, файлов {clone_stats.get('files')}; "
            f"последний коммит {got_subject!r}; объектный формат sha256; история — 1 коммит")
        return result
    finally:
        if keep_temp:
            log(f'временный каталог сохранён: {work}')
        else:
            shutil.rmtree(work, ignore_errors=True)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='Публикация каталога экспорта в публичный репозиторий читки '
                    '(ENV-34e-c: SHA-256, один коммит Publish <source.commit>)')
    parser.add_argument('--export', required=True,
                        help='каталог экспорта (python -m practice_kit export --out DIR)')
    parser.add_argument('--remote', required=True,
                        help='URL или локальный путь публичного репозитория читки (SHA-256)')
    parser.add_argument('--branch', default='main', help='ветка публичного репозитория (по умолчанию main)')
    parser.add_argument('--no-push', action='store_true',
                        help='тест-режим: собрать и проверить коммит, но remote не менять')
    parser.add_argument('--keep-temp', action='store_true', help='не удалять временный каталог (отладка)')
    args = parser.parse_args(argv)
    try:
        publish(args.export, args.remote, branch=args.branch, push=not args.no_push,
                keep_temp=args.keep_temp)
    except PublishError as exc:
        print(f'publish_reader: ОШИБКА: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    sys.exit(main())
