"""Линкчек репозитория читки и собранного сайта (ENV-173, specs/ENV-56.md).

Два режима — по одному на инвариант:

    python tests/linkcheck.py export <корень экспорта>      # (а) все *.md экспорта
    python tests/linkcheck.py site <site_build/docs>        # (б) страницы сайта --source repo

(а) Экспорт: каждая относительная ссылка `[..](..)` / `[..](<.. с пробелами>)` / `![..](..)` /
    `<img src="..">` / `<a href="..">` во всех `*.md` разрешается в файл или каталог **внутри корня**
    экспорта. Фрагмент `#…` и запрос `?…` отбрасываются, `%xx` декодируется, `..` внутри корня допустим,
    путь от корня (`/bank/index.md`) — от корня экспорта (так его читает GitHub).
(б) Сайт (`--source repo`): в `docs/**/*.md` и markdown-ячейках `docs/**/*.ipynb` каждая относительная
    ссылка разрешается в файл/каталог `docs` или в **страницу** сайта (`page_url` из `site/build_site.py`:
    `course-1/l04.ipynb` → `course-1/l04/` при `use_directory_urls`). Ссылка за пределы `docs/` — дефект:
    сайт публикуется без соседних каталогов (`.github/workflows/pages.yml`).
    Дополнительно: упоминаний репозитория источника и `lectures/bank/` на страницах нет, ссылка на банк
    со страницы курса и с главной — `course-1/bank/index.md`.

Абсолютные URL (`https:`, `mailto:`, `//host`), чистые якоря (`#sec`) и содержимое fenced-блоков кода
(включая Mermaid) не проверяются. Цели-ноутбуки `*.ipynb` (P1-07-4d: ссылки teacher на лекцию
`../../../lectures/…/lecture.ipynb#<заголовок>`) — не страницы сайта/экспорта и пропускаются
(`is_notebook_target`); давние две ссылки банка на `docs/decisions` — известные исключения
(`LEGACY_TARGETS`, предсуществующий долг). Остальные цели — как раньше. Функции возвращают
отчёт-словарь и ничего не печатают; CLI печатает сводку
`linkcheck <режим> <путь>: files N, links M, broken K` и завершается с rc 1 при K > 0.
"""
import argparse
import importlib.util
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
SOURCE_REPO = 'Alberelloo/Hypothesis-Testing-Course'
BANK_PAGE = 'course-1/bank/index.md'
# P1-07-4d: давние (до P1-07) битые ссылки банка `bank/index.md` на `docs/decisions` — в экспорт и сайт
# docs не входят (предсуществующий долг; lead: не блокер, сами ссылки не трогаем). В линкчеке — известные
# исключения (не считаются целями): только эти две цели, остальные за пределами корня — по-прежнему дефект.
LEGACY_TARGETS = frozenset({
    '../../docs/decisions/0050-practice-format.md',
    '../../docs/decisions/0051-practice-stage0.md',
})

SCHEME_RX = re.compile(r'^[A-Za-z][A-Za-z0-9+.-]*:')
# [text](target) · ![alt](target) · [text](<target with spaces>) · необязательный title: [t](u "title")
MD_LINK_RX = re.compile(r'!?\[(?:[^\]\\]|\\.)*\]\(\s*(<[^>]*>|[^)\s]+)(?:\s+"[^"]*")?\s*\)')
HTML_ATTR_RX = re.compile(r'<(?:img|a)\b[^>]*?\b(?:src|href)\s*=\s*(?:"([^"]*)"|\'([^\']*)\')', re.I)
INLINE_CODE_RX = re.compile(r'(`+)[^\n]*?(?<!\`)\1')
FENCE_OPEN_RX = re.compile(r'^ {0,3}(`{3,}|~{3,})')
PASSPORT_RX = re.compile(r'^\s*>?\s*\*\*Курс:\*\*')


def _plain(text):
    """Текст без fenced-блоков и inline-code: ссылки внутри кода — не ссылки."""
    out, fence = [], None
    for line in text.split('\n'):
        m = FENCE_OPEN_RX.match(line)
        if fence is None:
            if m:
                fence = m.group(1)[0] * len(m.group(1))
                continue
            out.append(line)
        elif m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
            fence = None
    return INLINE_CODE_RX.sub(lambda m: ' ' * len(m.group(0)), '\n'.join(out))


def iter_targets(text):
    """`[(номер строки, цель)]` — цели Markdown-ссылок, картинок и href/src в тексте (без кода)."""
    plain = _plain(text)
    found = []
    for m in MD_LINK_RX.finditer(plain):
        found.append((plain.count('\n', 0, m.start()) + 1, m.group(1).strip('<>')))
    for m in HTML_ATTR_RX.finditer(plain):
        found.append((plain.count('\n', 0, m.start()) + 1, m.group(1) or m.group(2) or ''))
    return found


def target_path(target):
    """Путь цели без фрагмента/запроса и с декодированием `%xx`; None — цель не проверяется
    (абсолютный URL, `//host`, пустая цель или чистый якорь)."""
    target = target.strip()
    if not target or SCHEME_RX.match(target) or target.startswith('//'):
        return None
    path = unquote(target.split('#', 1)[0].split('?', 1)[0]).strip()
    return path or None


def is_notebook_target(path):
    """P1-07-4d: цель — ноутбук (`*.ipynb`), а не страница сайта/экспорта — линкчеком пропускается.

    Ссылки teacher на ноутбук лекции (`../../../lectures/…/lecture.ipynb#<заголовок>`) существуют в
    раскладке Teacher-репо (В-1 пересмотрен 31.12.2026: сайт отключён, gh-pages = указатель); в docs
    сайта и в экспорте читки `.ipynb` — не публикуемая страница. Поэтому такие цели не проблема
    линкчека (и не считаются в `links`); остальные цели проверяются как раньше.
    """
    return (path or '').lower().endswith('.ipynb')


def _resolve(base_dir, path, root):
    """Нормализованный posix-путь цели относительно каталога страницы (или корня для `/path`);
    (`rel`, `outside`): outside=True — цель выходит за пределы `root`."""
    if path.startswith('/'):
        joined = Path(root) / path.lstrip('/')
    else:
        joined = Path(base_dir) / path
    rel = os.path.normpath(joined.as_posix()).replace('\\', '/')
    root_n = os.path.normpath(Path(root).as_posix()).replace('\\', '/')
    if rel == '.' or rel == root_n:
        return '.', False
    if rel.startswith(root_n + '/'):
        return rel[len(root_n) + 1:], False
    return rel, True


def _site_bases(docs, rel_page, page_url):
    """Две базы разрешения ссылки со страницы сайта: каталог файла (файловая форма `.md`/`.ipynb` — её
    переписывает mkdocs, R2) и каталог URL страницы (URL-форма `../l04/` — её переписывает браузер, R1;
    `course-1/l01.ipynb` → `course-1/l01/`). Цель валидна, если разрешается хотя бы из одной."""
    url_dir = page_url(rel_page) or '.'
    return [Path(rel_page).parent.as_posix() or '.', url_dir.rstrip('/') or '.']


def _markdown_files(base, suffixes):
    return sorted(p for p in Path(base).rglob('*') if p.is_file() and p.suffix in suffixes)


def _texts(base, path, notebooks):
    """`[(метка фрагмента, текст)]` для файла: сам файл; для .ipynb — markdown-ячейки."""
    if path.suffix == '.ipynb' and notebooks:
        try:
            cells = json.loads(path.read_text(encoding='utf-8'))['cells']
        except (ValueError, KeyError):
            return [(path.name + ':json', '')]
        out = []
        for i, cell in enumerate(cells):
            if cell.get('cell_type') != 'markdown':
                continue
            src = cell.get('source', '')
            out.append((f'{path.name}#cell{i}', src if isinstance(src, str) else ''.join(src)))
        return out
    return [(path.name, path.read_text(encoding='utf-8'))]


def check_export(root, notebooks=False):
    """ENV-173(а): относительные ссылки всех `*.md` экспорта (и, с `notebooks=True`, markdown-ячеек
    ноутбуков) разрешаются в файл/каталог внутри корня."""
    root = Path(root)
    report = {'mode': 'export', 'root': str(root), 'files': 0, 'links': 0, 'problems': []}
    for path in _markdown_files(root, ('.md', '.ipynb') if notebooks else ('.md',)):
        rel_page = path.relative_to(root).as_posix()
        for label, text in _texts(root, path, notebooks):
            report['files'] += 1
            for lineno, target in iter_targets(text):
                tp = target_path(target)
                if tp is None or is_notebook_target(tp) or target.strip() in LEGACY_TARGETS:
                    continue
                report['links'] += 1
                rel, outside = _resolve(path.parent, tp, root)
                if outside:
                    report['problems'].append((f'{rel_page}:{lineno}', target, 'вне корня экспорта'))
                elif rel != '.' and not (root / rel).exists():
                    report['problems'].append((f'{rel_page}:{lineno}', target, 'нет файла или каталога'))
    return report


def _site_page_url():
    spec = importlib.util.spec_from_file_location('site_build_for_linkcheck', str(ROOT / 'site' / 'build_site.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.page_url


def site_targets(docs, page_url):
    """Допустимые цели ссылок сайта: любой файл docs + URL-формы страниц (`course-1/l04/`)."""
    docs = Path(docs)
    targets = set()
    for path in _markdown_files(docs, ('.md', '.ipynb')) + [p for p in docs.rglob('*') if p.is_file()]:
        rel = path.relative_to(docs).as_posix()
        targets.add(rel)
        if path.suffix in ('.md', '.ipynb'):
            url = page_url(rel)
            if url:
                targets.update((url, url.rstrip('/')))
    return targets


def check_site(docs, page_url=None, notebooks=True):
    """ENV-173(б): относительные ссылки страниц разрешаются в файл/каталог docs или страницу сайта;
    ссылка на банк со страницы курса и с главной — `course-1/bank/index.md`; упоминаний репозитория
    источника и `lectures/bank/` нет."""
    docs = Path(docs)
    page_url = page_url or _site_page_url()
    targets = site_targets(docs, page_url)
    report = {'mode': 'site', 'docs': str(docs), 'files': 0, 'links': 0, 'problems': []}
    texts = {}
    for path in _markdown_files(docs, ('.md', '.ipynb') if notebooks else ('.md',)):
        rel_page = path.relative_to(docs).as_posix()
        for label, text in _texts(docs, path, notebooks):
            report['files'] += 1
            texts[(rel_page, label)] = text
            for lineno, target in iter_targets(text):
                tp = target_path(target)
                if tp is None or is_notebook_target(tp) or target.strip() in LEGACY_TARGETS:
                    continue
                report['links'] += 1
                rels, outside = [], True
                for base in _site_bases(docs, rel_page, page_url):
                    rel, out = _resolve(docs / base, tp, docs)
                    outside = outside and out
                    if not out and rel != '.' and (rel in targets or rel.rstrip('/') in targets):
                        break
                else:
                    where = 'вне docs (не публикуется)' if outside else 'нет файла, каталога или страницы'
                    report['problems'].append((f'{rel_page}:{lineno}', target, where))
    for (rel_page, label), text in texts.items():
        if SOURCE_REPO in text:
            report['problems'].append((rel_page, SOURCE_REPO, 'упоминание репозитория источника'))
        if 'lectures/bank/' in text:
            report['problems'].append((rel_page, 'lectures/bank/', 'внутренний путь банка'))
    for page in ('index.md', 'course-1/index.md'):
        text = texts.get((page, Path(page).name), '')
        bank_links = [t for _, t in iter_targets(text)
                      if target_path(t) and _resolve(docs / Path(page).parent, target_path(t), docs)[0] == BANK_PAGE]
        if not bank_links:
            report['problems'].append((page, BANK_PAGE, 'нет ссылки на банк со страницы'))
    return report


def format_report(report):
    head = (f"linkcheck {report['mode']} {report.get('root') or report.get('docs')}: "
            f"files {report['files']}, links {report['links']}, broken {len(report['problems'])}")
    lines = [head] + [f"  {where}: {target!r} — {reason}" for where, target, reason in report['problems']]
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(prog='linkcheck', description='Линкчек репозитория читки и сайта (ENV-173).')
    parser.add_argument('mode', choices=('export', 'site'))
    parser.add_argument('path')
    parser.add_argument('--notebooks', action='store_true', help='экспорт: проверить и markdown-ячейки ноутбуков')
    args = parser.parse_args(argv)
    report = check_export(args.path, notebooks=args.notebooks) if args.mode == 'export' else check_site(args.path)
    print(format_report(report))
    return 1 if report['problems'] else 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main())
