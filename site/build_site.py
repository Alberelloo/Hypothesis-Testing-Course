"""Собирает исходники сайта курса из README и ноутбуков репозитория.

Результат кладётся в `site_build/` (docs + mkdocs.yml), его не нужно коммитить; другой каталог задаётся
переменной окружения `SITE_BUILD_DIR` (так тесты собирают сайт изолированно, ADR 0027). Дальше:

    python site/build_site.py
    mkdocs build -f site_build/mkdocs.yml -d site_out

Структура репозитория: два курса (`1. …`, `2. …`), внутри каждого — плоский список занятий.
Папка занятия содержит `lecture.ipynb` (лекция) или `practice.ipynb` (семинар) и `README.md`.
Файлы `playbook/*.md` занятия публикуются страницами `course-N/<slug>-playbook/` (ADR 0015 D1).
Схема внутренних ссылок (R1-R3, ADR 0016): со страниц-ноутбуков ссылки пишутся URL-ами каталогов
(`../l04/`), с md-страниц остаются файловыми (`l04.ipynb`), ссылки на неопубликованные файлы
репозитория ведут на GitHub blob.
Ничего в репозитории скрипт не меняет: ноутбуки копируются и обрабатываются в `site_build/docs`.
"""
import json
import os
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import quote, unquote

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ['SITE_BUILD_DIR']).resolve() if os.environ.get('SITE_BUILD_DIR') else ROOT / 'site_build'
DOCS = OUT / 'docs'
REPO = 'Alberelloo/Hypothesis-Testing-Course'
SITE_URL = 'https://alberelloo.github.io/Hypothesis-Testing-Course/'
GITHUB_TREE = f'https://github.com/{REPO}/tree/main/'
GITHUB_BLOB = f'https://github.com/{REPO}/blob/main/'
COLAB = f'https://colab.research.google.com/github/{REPO}/blob/main/'
COURSE_NAMES = {}
COURSE_FOLDERS = {}


def read(path):
    return path.read_text(encoding='utf-8').replace('\r\n', '\n')


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8', newline='\n')


class Lesson:
    def __init__(self, course_no, course_dir, kind, number, folder):
        self.course_no, self.kind, self.folder = course_no, kind, folder
        self.number = number
        self.id = f'{course_no}.{number:02d}' if kind == 'theory' else f'{course_no}.П{number}'
        self.slug = f'l{number:02d}' if kind == 'theory' else f'p{number}'
        self.notebook = folder / ('lecture.ipynb' if kind == 'theory' else 'practice.ipynb')
        self.readme = folder / 'README.md'
        self.rel = folder.relative_to(ROOT).as_posix()
        self.page = f'course-{course_no}/{self.slug}.ipynb'
        self.playbook = sorted((folder / 'playbook').glob('*.md'))
        self.playbook_dir = f'course-{course_no}/{self.slug}-playbook'
        title_line = read(self.readme).split('\n')[0] if self.readme.exists() else ''
        self.title = re.sub(r'^#\s*(?:\d+\.|П\d+\.)\s*', '', title_line) or folder.name.split('. ', 1)[-1]


def collect():
    courses = []
    for course_dir in sorted(p for p in ROOT.iterdir() if p.is_dir() and re.match(r'^\d\. ', p.name)):
        course_no = int(course_dir.name[0])
        COURSE_FOLDERS[course_no] = course_dir.name
        course_title = read(course_dir / 'README.md').split('\n')[0]
        COURSE_NAMES[course_no] = re.sub(r'^#\s*\d+\.\s*', '', course_title) or course_dir.name.split('. ', 1)[1]
        lessons = []
        for folder in sorted(course_dir.iterdir()):
            if not folder.is_dir():
                continue
            m = re.match(r'^(\d+|П\d+)\. ', folder.name)
            if not m:
                continue
            raw = m.group(1)
            if raw.startswith('П'):
                kind, number = 'practice', int(raw[1:])
            else:
                kind, number = 'theory', int(raw)
            lesson = Lesson(course_no, course_dir, kind, number, folder)
            if lesson.notebook.exists():
                lessons.append(lesson)
        courses.append((course_no, course_dir, lessons))
    return courses


def page_url(page):
    """URL страницы сайта относительно корня при use_directory_urls: course-1/l17.ipynb -> course-1/l17/."""
    if page == 'index.md':
        return ''
    if page.endswith('/index.md'):
        return page[:-len('index.md')]
    return re.sub(r'\.(ipynb|md)$', '', page) + '/'


def page_link(from_page, to_page):
    """Ссылка между страницами сайта (пути вида course-1/l01.ipynb).

    R1: со страницы-ноутбука - URL каталога относительно URL страницы (mkdocs-jupyter ссылки не переписывает).
    R2: с md-страницы - файловая форма, её переписывает и проверяет mkdocs.
    """
    import os
    if from_page.endswith('.ipynb'):
        rel = os.path.relpath(page_url(to_page) or '.', page_url(from_page) or '.').replace('\\', '/')
        return './' if rel == '.' else rel + '/'
    from_dir = Path(from_page).parent
    return os.path.relpath(to_page, from_dir).replace('\\', '/')


def repo_file_links(base_dir, published):
    """R3: ссылки `[текст](X)` на существующие неопубликованные файлы репозитория -> GitHub blob.

    Картинки (`![](...)`), абсолютные URL, якоря и каталоги не трогаются.
    """
    def one(m):
        raw = m.group(2)
        if re.match(r'^[A-Za-z][A-Za-z0-9+.-]*:', raw) or raw.startswith(('#', '<')):
            return m.group(0)
        target = (base_dir / unquote(raw)).resolve()
        try:
            rel = target.relative_to(ROOT)
        except ValueError:
            return m.group(0)
        if not target.is_file() or target in published:
            return m.group(0)
        return f'{m.group(1)}{GITHUB_BLOB}{quote(rel.as_posix())}{m.group(3) or ""})'

    return lambda text: re.sub(r'(?<!!)(\[[^\]]*\]\()([^)\s#]+)(#[^)\s]*)?\)', one, text)


def bank_files(course_dir):
    """Банк разминок `bank/*.md` курса (ADR 0017): `index.md` первым, остальные по имени; нет папки — []."""
    bank = course_dir / 'bank'
    if not bank.is_dir():
        return []
    files = sorted(p for p in bank.glob('*.md') if p.is_file())
    return sorted(files, key=lambda p: (p.name != 'index.md', p.name))


def published_files(modules):
    files = set()
    for _, course_dir, lessons in modules:
        for lesson in lessons:
            files.add(lesson.notebook.resolve())
            files.update(p.resolve() for p in lesson.playbook)
        files.update(p.resolve() for p in bank_files(course_dir))
    return files


def make_link_rewriter(lessons_by_path, modules, from_page):
    """Заменяет ссылки на папки занятий и курсов (GitHub-ссылки и относительные) на ссылки внутри сайта."""
    by_path = dict(lessons_by_path)
    course_pages = {COURSE_FOLDERS[no]: f'course-{no}/index.md' for no, _, _ in modules}

    def to_site(path_text):
        path = unquote(path_text).strip('/').replace('\\', '/')
        if path in by_path:
            return page_link(from_page, by_path[path].page)
        if path in course_pages:
            return page_link(from_page, course_pages[path])
        return None

    def rewrite(text):
        def github(m):
            site = to_site(m.group(1))
            return f'({site})' if site else m.group(0)

        text = re.sub(r'\(' + re.escape(GITHUB_TREE) + r'([^)\s#]+)\)', github, text)

        def angle(m):
            site = to_site(m.group(1))
            return f'({site})' if site else m.group(0)

        return re.sub(r'\(<([^>]+)>\)', angle, text)
    return rewrite


def split_sections(text):
    parts = re.split(r'\n(?=## )', text)
    head, sections = parts[0], {}
    for part in parts[1:]:
        title, _, body = part.partition('\n')
        sections[title[3:].strip()] = body.strip('\n')
    return head, sections


def md_cell(text, index):
    lines = text.strip('\n').split('\n')
    return {'cell_type': 'markdown', 'id': f'site{index:03d}', 'metadata': {}, 'source': [l + '\n' for l in lines[:-1]] + [lines[-1]]}


def solution_to_details(source):
    lines = source.split('\n')
    if lines and lines[0].lstrip().startswith('# @title'):
        lines = lines[1:]
    code = '\n'.join(lines).strip('\n')
    return f'<details>\n<summary>Решение (нажмите, чтобы раскрыть)</summary>\n\n```python\n{code}\n```\n\n</details>'


def hidden_code_to_details(source):
    """Код свёрнутой ячейки (тег hide-input) — в <details>; сама ячейка остаётся ради вывода (ADR 0014 D4)."""
    lines = source.split('\n')
    if lines and lines[0].lstrip().startswith('# @title'):
        lines = lines[1:]
    code = '\n'.join(lines).strip('\n')
    return f'<details>\n<summary>Код графика (нажмите, чтобы раскрыть)</summary>\n\n```python\n{code}\n```\n\n</details>'


def playbook_page(lesson, path):
    return f'{lesson.playbook_dir}/{path.name}'


def playbook_links(lesson):
    """Заменяет ссылки `playbook/<файл>.md` на ссылки на страницы плейбука, якорь сохраняется (ADR 0015 D1)."""
    names = {p.name for p in lesson.playbook}

    def one(m):
        if m.group(1) not in names:
            return m.group(0)
        target = page_link(lesson.page, f'{lesson.playbook_dir}/{m.group(1)}')
        return f']({target}{m.group(2) or ""})'

    return lambda text: re.sub(r'\]\(playbook/([^)\s#]+\.md)(#[^)\s]*)?\)', one, text) if lesson.playbook else text


def build_playbook(lesson, by_path, modules):
    r3 = repo_file_links(lesson.folder / 'playbook', published_files(modules))
    for path in lesson.playbook:
        page = playbook_page(lesson, path)
        write(DOCS / page, r3(make_link_rewriter(by_path, modules, page)(read(path))))


IMG_MD = re.compile(r'!\[[^\]]*\]\(([^)\s]+)(?:\s+"[^"]*")?\)')
IMG_HTML = re.compile(r'<img\b[^>]*\bsrc="([^"]+)"')
SOURCE_MARKER = '@@SOURCE_LINK@@'


def copy_images(lesson, cells):
    """Копирует локальные картинки markdown-ячеек в docs/<page_url>/<путь>: страница открывается по URL каталога,
    а mkdocs-jupyter относительные src не переписывает (ADR 0016, R1, R4)."""
    for cell in cells:
        if cell['cell_type'] != 'markdown':
            continue
        text = ''.join(cell['source'])
        for p in IMG_MD.findall(text) + IMG_HTML.findall(text):
            if re.match(r'[A-Za-z][A-Za-z0-9+.-]*:', p) or p.startswith(('/', '#')):
                continue
            rel = unquote(p)
            src = (lesson.folder / rel).resolve()
            if src.is_file() and src.is_relative_to(lesson.folder.resolve()):
                dst = DOCS / page_url(lesson.page) / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dst)
            else:
                print(f'WARNING: image not found: {lesson.page}: {p}', file=sys.stderr)


def build_lesson(lesson, rewrite, r3):
    nb = json.loads(read(lesson.notebook))
    nb['metadata'].pop('widgets', None)
    cells = nb['cells']
    copy_images(lesson, cells)
    first = ''.join(cells[0]['source']) if cells and cells[0]['cell_type'] == 'markdown' else ''
    if first.startswith('# '):
        first = first.split('\n', 1)[1] if '\n' in first else ''
        cells[0]['source'] = [first] if first else ['']
    readme = read(lesson.readme) if lesson.readme.exists() else ''
    _, sections = split_sections(readme)
    passport = next((l for l in readme.split('\n') if l.startswith('> **Курс:**')), '')
    has_overview = any(isinstance(c, dict) and c['cell_type'] == 'markdown' and '**Курс:**' in ''.join(c['source']) for c in cells[:2])
    header = [f'# {lesson.id}. {lesson.title}']
    if passport and not has_overview:
        header.append(passport)
    links = [SOURCE_MARKER]  # настоящая ссылка ставится после rewrite: он превратил бы её в ссылку на страницу
    if lesson.kind == 'practice':
        links.insert(0, f'[![Открыть в Colab](https://colab.research.google.com/assets/colab-badge.svg)]({COLAB}{quote(lesson.notebook.relative_to(ROOT).as_posix())})')
    header.append(' · '.join(links))
    if not has_overview:
        for name in ('Обзор', 'Цели занятия'):
            if name in sections:
                header.append(f'## {name}\n\n{sections[name]}')
    pb_links = playbook_links(lesson)
    new_cells = [md_cell('\n\n'.join(header), 0)]
    for cell in cells:
        if cell['cell_type'] == 'code' and 'solution' in cell['metadata'].get('tags', []):
            cell = md_cell(solution_to_details(''.join(cell['source'])), 0)
        elif cell['cell_type'] == 'code' and 'hide-input' in cell['metadata'].get('tags', []):
            new_cells.append(md_cell(hidden_code_to_details(''.join(cell['source'])), 0))
        new_cells.append(cell)
    own_sources = any(c['cell_type'] == 'markdown' and ''.join(c['source']).lstrip().startswith('## Источники') for c in cells)
    if 'Источники' in sections and not own_sources:
        new_cells.append(md_cell('## Источники\n\n' + sections['Источники'], 0))
    for index, cell in enumerate(new_cells):
        cell['id'] = f'cell{index:03d}'
        if cell['cell_type'] == 'markdown':
            text = re.sub(r'\s*·\s*\*\*Статус:\*\*[^\n]*', '', ''.join(cell['source']))  # статусы нужны в репозитории, на сайте их нет
            cell['source'] = r3(pb_links(rewrite(text))).splitlines(True) or ['']
    new_cells[0]['source'] = [''.join(new_cells[0]['source']).replace(SOURCE_MARKER, f'[Исходник на GitHub]({GITHUB_TREE}{quote(lesson.rel)})')]
    nb['cells'] = new_cells
    out = DOCS / lesson.page
    write(out, json.dumps(nb, ensure_ascii=False, indent=1))


def id_links(text, from_page, by_id):
    """В таблицах «Путь» превращает номера занятий (1.01, 2.П1) в ссылки на страницы."""
    def line(l):
        if '→' not in l:
            return l
        def one(m):
            lesson = by_id.get(m.group(1))
            return f'[{m.group(1)}]({page_link(from_page, lesson.page)})' if lesson else m.group(0)
        return re.sub(r'(?<![\w.\[])(\d\.(?:П)?\d+)(?![\w.\]])', one, l)
    return '\n'.join(line(l) for l in text.split('\n'))


def fix_anchors(text):
    return re.sub(r'\(#\W*программа-курса\)', '(#-программа-курса)', text)


def build_pages(modules):
    by_path = {lesson.rel: lesson for _, _, lessons in modules for lesson in lessons}
    by_id = {lesson.id: lesson for lesson in by_path.values()}
    published = published_files(modules)
    # главная
    rewrite = make_link_rewriter(by_path, modules, 'index.md')
    index = read(ROOT / 'README.md')
    index = rewrite(index)
    index = fix_anchors(id_links(index, 'index.md', by_id))
    index += f'\n\n---\n\nИсходники курса и обсуждение: [GitHub]({GITHUB_TREE.rsplit("/tree/", 1)[0]}).\n'
    write(DOCS / 'index.md', '---\nhide:\n  - navigation\n  - toc\n---\n\n' + index)
    # курсы
    for course_no, course_dir, lessons in modules:
        page = f'course-{course_no}/index.md'
        text = read(course_dir / 'README.md')
        text = make_link_rewriter(by_path, modules, page)(text)
        write(DOCS / page, text)
        r3_bank = repo_file_links(course_dir / 'bank', published)
        for path in bank_files(course_dir):
            bank_page = f'course-{course_no}/bank/{path.name}'
            write(DOCS / bank_page, r3_bank(make_link_rewriter(by_path, modules, bank_page)(read(path))))
        for lesson in lessons:
            build_lesson(lesson, make_link_rewriter(by_path, modules, lesson.page), repo_file_links(lesson.folder, published))
            build_playbook(lesson, by_path, modules)


def build_config(modules):
    nav = ['  - Главная: index.md']
    for course_no, course_dir, lessons in modules:
        nav.append(f'  - "Курс {course_no}. {COURSE_NAMES[course_no]}":')
        nav.append(f'    - Обзор курса: course-{course_no}/index.md')
        for path in bank_files(course_dir):
            h1 = read(path).split('\n')[0].removeprefix('# ').replace('"', "'")
            nav.append(f'    - "Разминки · {h1}": course-{course_no}/bank/{path.name}')
        for l in lessons:
            nav.append(f'    - "{l.id}. {l.title.replace(chr(34), chr(39))}": {l.page}')
            for path in l.playbook:
                h1 = read(path).split('\n')[0].removeprefix('# ').replace('"', "'")
                nav.append(f'    - "{l.id} · {h1}": {playbook_page(l, path)}')
    config = f'''site_name: Hypothesis Testing Course
site_description: Два курса — дизайн и анализ экспериментов, причинно-следственный анализ
site_url: {SITE_URL}
repo_url: https://github.com/{REPO}
repo_name: {REPO}
docs_dir: docs
use_directory_urls: true
theme:
  name: material
  language: ru
  palette:
    - media: "(prefers-color-scheme: light)"
      scheme: default
      primary: indigo
      accent: indigo
      toggle:
        icon: material/weather-night
        name: Тёмная тема
    - media: "(prefers-color-scheme: dark)"
      scheme: slate
      primary: indigo
      accent: indigo
      toggle:
        icon: material/weather-sunny
        name: Светлая тема
  features:
    - navigation.sections
    - navigation.top
    - navigation.footer
    - search.suggest
    - search.highlight
    - content.code.copy
    - toc.follow
extra_css:
  - extra.css
markdown_extensions:
  - tables
  - attr_list
  - md_in_html
  - admonition
  - pymdownx.details
  - toc:
      permalink: true
      slugify: !!python/object/apply:pymdownx.slugs.slugify {{kwds: {{case: lower}}}}
plugins:
  - search:
      lang: ru
  - mkdocs-jupyter:
      include_source: false
      ignore_h1_titles: true
      execute: false
      remove_tag_config:
        remove_input_tags:
          - hide-input
hooks:
  - hooks/img_alt.py
nav:
''' + '\n'.join(nav) + '\n'
    write(OUT / 'mkdocs.yml', config)


def check_out_dir():
    """Предохранитель: путь из окружения не должен приводить к rmtree чужого каталога."""
    unsafe = OUT == ROOT or OUT in ROOT.parents
    foreign = OUT.exists() and (not OUT.is_dir() or (any(OUT.iterdir())
                                                    and not ((OUT / 'mkdocs.yml').exists() or (OUT / 'docs').exists())))
    if unsafe or foreign:
        print(f'build_site: отказ очищать {OUT}: это не каталог сборки (нет mkdocs.yml и docs/) '
              f'или он совпадает с корнем репозитория / его предком', file=sys.stderr)
        sys.exit(2)


def main():
    check_out_dir()
    # ENV-20: server.json (адрес и токен запущенного ядра — пишет env/serve.py) живёт в бандле и должен
    # переживать пересборку: сохраняем его до очистки каталога и возвращаем после сборки бандла —
    # в том числе когда сборка бандла упала (sys.exit) или бросила исключение.
    server_json = OUT / 'env' / 'server.json'
    saved_server_json = server_json.read_bytes() if server_json.is_file() else None
    if OUT.exists():
        shutil.rmtree(OUT)
    try:
        modules = collect()
        build_pages(modules)
        shutil.copy(ROOT / 'site' / 'extra.css', DOCS / 'extra.css')
        build_config(modules)
        (OUT / 'hooks').mkdir()
        shutil.copyfile(ROOT / 'site' / 'img_alt.py', OUT / 'hooks' / 'img_alt.py')
        print('lessons:', sum(len(l) for _, _, l in modules))
        print('playbook pages:', sum(len(l.playbook) for _, _, ls in modules for l in ls))
        print('bank pages:', sum(len(bank_files(d)) for _, d, _ in modules))
        # --- шаг среды «Лекторий» (ENV-01): последним, бандл <OUT>/env/ ---
        import importlib.util
        spec = importlib.util.spec_from_file_location('env_build', str(ROOT / 'env' / 'build.py'))
        env_build = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(env_build)
        try:
            manifest = env_build.build_bundle(modules, OUT)
        except env_build.BuildError as e:
            cell = e.cell if e.cell is not None else '?'
            print(f'env: {e.lesson}: ячейка {cell}: {e}', file=sys.stderr)
            sys.exit(1)
        total_slides = sum(l['slides'] for l in manifest['lessons'])
        print(f'env: lessons {len(manifest["lessons"])}, slides {total_slides}')
    finally:
        if saved_server_json is not None:
            server_json.parent.mkdir(parents=True, exist_ok=True)
            server_json.write_bytes(saved_server_json)  # ENV-20: пересборка не рвёт работающее ядро


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
