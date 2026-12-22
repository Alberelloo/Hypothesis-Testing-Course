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
import argparse
import importlib.util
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
    def __init__(self, course_no, course_dir, kind, number, folder, figures_dir=None, bank_dir=None, hours=None):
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
        self.figures_dir = figures_dir  # ENV-34e-b: у режима repo фигуры лежат внутри item-каталога
        self.bank_dir = bank_dir        # ENV-34e-b: банк разминок репозитория читки (bank/ в корне)
        self.hours = hours              # ENV-56b: из export.json (режим repo); None — канон PLAN.md (env/build.py)
        title_line = read(self.readme).split('\n')[0] if self.readme.exists() else ''
        self.title = re.sub(r'^#\s*(?:\d+\.|П\d+\.)\s*', '', title_line) or folder.name.split('. ', 1)[-1]


class ReaderCourse:
    """Каталог курса для режима `--source repo`: README курса — `lectures/README.md`, банк — `bank/`."""

    def __init__(self, reader):
        self.reader = Path(reader)
        self.name = 'lectures'
        self.blocks_path = self.reader / 'lectures' / 'README.md'  # вместо PLAN.md: блоки M1–M7

    def __truediv__(self, part):
        if part == 'README.md':
            return self.reader / 'lectures' / 'README.md'
        if part == 'bank':
            return self.reader / 'bank'
        return self.reader / part


class ReaderSource:
    """Режим `--source repo` (ENV-34e-b): стенд читает только репозиторий читки по `export.json`.

    Сначала `verify` (импорт `practice-kit/kit/export.py` из кода стенда) — ошибка отменяет сборку.
    Затем материалы берутся из item-каталогов (`lectures/<NN. имя>`, `practices/<17+N. имя>`, `bank/`), фигуры —
    из `figures/` внутри item, часы занятий — из `items[].hours`, блоки M1–M7 — из `lectures/README.md`.
    Ссылки источника на папки занятий в снимках переписываются в страницы стенда, остальные — в URL репозитория
    читки; Mermaid-карта страницы курса (GitHub рендерит сам, MkDocs — нет) заменяется ссылкой на «Лекторий» (ENV-56).
    """

    SOURCE_REPO = 'Alberelloo/Hypothesis-Testing-Course'
    COURSE_NO = 1

    def __init__(self, reader, code_root):
        self.reader = Path(reader).resolve()
        self.code_root = Path(code_root)
        self.course_no = self.COURSE_NO
        self.doc = None
        self.source_repo = None
        self.files = set()

    def verify(self):
        """`verify` репозитория читки кодом кита; ошибки — в stderr, False (сборка не начинается)."""
        path = self.code_root / 'practice-kit' / 'kit' / 'export.py'
        if not path.is_file():
            print(f'build_site: в режиме --source repo нужен verify: нет файла {path}', file=sys.stderr)
            return False
        spec = importlib.util.spec_from_file_location('course_export_verify', str(path))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        errors, stats = module.verify(self.reader)
        if errors:
            for where, reason in errors:
                print(f'ОШИБКА {where}: {reason}', file=sys.stderr)
            print(f'verify {self.reader}: ошибок {len(errors)} — репозиторий читки не прошёл проверку, '
                  f'сборка отменена', file=sys.stderr)
            return False
        print(f'verify: OK {self.reader} — предметов {stats.get("items")}, файлов {stats.get("files")}')
        return True

    def load(self):
        if self.doc is None:
            self.doc = json.loads(read(self.reader / 'export.json'))
            self.source_repo = self.doc['source']['repo']
            self.files = {entry['path'] for entry in self.doc['docs']}
            for item in self.doc['items']:
                self.files.update(entry['path'] for entry in item['files'])
        return self.doc

    def course_folder(self):
        """Имя каталога курса в исходном репозитории (только для распознавания ссылок в снимках).
        ENV-56: заголовок README читки — без номера («Дизайн и анализ экспериментов»), каталог исходника —
        «1. Дизайн и анализ экспериментов»; распознаём обе формы заголовка (старый — с номером)."""
        line = read(self.reader / 'lectures' / 'README.md').split('\n')[0]
        title = line[2:].strip() if line.startswith('# ') else line.strip()
        return title if re.match(r'^\d\.\s', title) else f'{self.course_no}. {title}'

    def modules(self):
        """`modules` для build_pages/build_config/env.build: один курс, занятия из items `export.json`."""
        self.load()
        course = ReaderCourse(self.reader)
        title_line = read(self.reader / 'lectures' / 'README.md').split('\n')[0]
        # ENV-59: заголовок README читки без номера («# Дизайн и анализ экспериментов», ENV-56a) — в заголовок
        # nav «Курс 1. …» попадал «# »; снимаем маркер заголовка и с номером, и без (строка та же, что в source).
        COURSE_NAMES[self.course_no] = re.sub(r'^#\s*(?:\d+\.\s*)?', '', title_line) or course.name
        COURSE_FOLDERS[self.course_no] = self.course_folder()
        lectures, practices = [], []
        for item in self.doc['items']:
            if item['kind'] == 'lecture':
                kind, number, bucket = 'theory', int(item['id']), lectures
            elif item['kind'] == 'practice':
                kind, number, bucket = 'practice', int(item['id'][1:]), practices
            else:
                continue
            folder = self.reader / item['path']
            bucket.append(Lesson(self.course_no, course, kind, number, folder,
                                 figures_dir=folder / 'figures',
                                 bank_dir=self.reader / 'bank', hours=item['hours']))
        return [(self.course_no, course, sorted(lectures, key=lambda l: l.number)
                 + sorted(practices, key=lambda l: l.number))]

    MERMAID_RX = re.compile(r'(?ms)^```mermaid[ \t]*\n.*?^```[ \t]*\n?')
    # Легенда карты README исходника (GitHub рендерит Mermaid сам) описывает рамку/пунктир схемы, которой на
    # странице нет — ENV-56c. Переписали легенду в README — тест ENV-171 (на странице нет «Сплошная рамка
    # узла») станет красным: обновить регулярное выражение.
    MAP_LEGEND_RX = re.compile(r'(?m)^Сплошная рамка узла —[^\n]*\n\n?')
    MAP_NOTE = ('Карта прохождения по семи темам (уровни «база»/«продвинутый», рекомендуемый порядок) — в Mermaid-схеме '
                'README курса на GitHub; подробно по занятиям — в таблицах «Лекции» и «Практики» ниже.\n')

    def rewrite_course_page(self, docs_dir):
        """ENV-56: Mermaid-карта страницы курса (`lectures/README.md`) на сайте не рендерится (плагин не
        добавляем) — заменяется абзацем-подсказкой о таблицах ниже; легенда карты («Сплошная рамка узла — …»)
        удаляется. Ссылка на «Лекторий» не ставится (ADR 0046): бандл лежит вне `docs/`, страницами не
        публикуется и из `mkdocs serve`/Pages недостижим — ссылка была бы битой. Блока нет (старый экспорт) —
        страница не меняется. Возвращает `(заменено блоков, удалено легенд)`."""
        page = Path(docs_dir) / f'course-{self.course_no}' / 'index.md'
        text = read(page)
        new, blocks = self.MERMAID_RX.subn(self.MAP_NOTE, text)
        new, legends = self.MAP_LEGEND_RX.subn('', new)
        if blocks or legends:
            write(page, new)
        return blocks, legends

    # ENV-59: страница «Практики» — `practices/README.md` читки (генерирует экспорт, `_practices_readme`) как
    # страница сайта `course-<N>/practices.md`; в nav — сразу после «Обзор курса» того же курса.
    PRACTICES_PAGE = 'practices.md'
    OVERVIEW_NAV = '    - Обзор курса: course-{no}/index.md\n'

    def practices_page(self):
        return f'course-{self.course_no}/{self.PRACTICES_PAGE}'

    def build_practices_page(self, docs_dir, modules):
        """ENV-59: `practices/README.md` читки → страница сайта (в `docs_dir`). Файла в читке нет (старый
        экспорт) — None, страница не строится. Снимок: на каждую практику — заголовок-имя папки, ссылка на
        папку, опоры, время и «Отрабатывается». Ссылки на папки занятий и обзор курса (`lectures/README.md`)
        переписываются в страницы стенда (`make_link_rewriter`), прочие относительные — в репозиторий читки
        (R3); абсолютные ссылки на источник перепишет `rewrite_docs` — страница строится до него. Возвращает
        путь страницы (`course-<N>/practices.md`)."""
        src = self.reader / 'practices' / 'README.md'
        if not src.is_file():
            return None
        page = self.practices_page()
        by_path = {lesson.rel: lesson for _, _, lessons in modules for lesson in lessons}
        text = make_link_rewriter(by_path, modules, page)(read(src))
        text = repo_file_links(self.reader / 'practices', published_files(modules))(text)
        write(Path(docs_dir) / page, text)
        return page

    def add_practices_nav(self, config_path, page):
        """ENV-59: строка nav «Практики» сразу после «Обзор курса» того же курса (`build_config` заморожен
        ENV-01 — строка вставляется в готовый `mkdocs.yml`). Без строки nav страница недостижима.
        Возвращает число вставленных строк (0 — в конфиге нет строки «Обзор курса»)."""
        overview = self.OVERVIEW_NAV.format(no=self.course_no)
        text = read(config_path)
        if overview not in text:
            return 0
        write(config_path, text.replace(overview, overview + f'    - Практики: {page}\n', 1))
        return 1

    def rewrite_docs(self, docs_dir, modules):
        """Снимки ссылаются на папки курса исходного репозитория; в страницах стенда — страницы стенда
        для папок занятий и URL репозитория читки для остальных путей (ENV-34e-b)."""
        lessons = [lesson for _, _, items in modules for lesson in items]
        by_key = {(f'{l.number:02d}' if l.kind == 'theory' else f'П{l.number}'): l for l in lessons}
        by_slug = {l.slug: l for l in lessons}
        course_folder = self.course_folder()
        course_page = f'course-{self.course_no}/index.md'
        source_base = f'https://github.com/{self.SOURCE_REPO}'
        reader_base = f'https://github.com/{self.source_repo}'
        rx = re.compile(re.escape(source_base) + r'/(?:tree|blob)/main/([^)\s"\'<>\\#]+)(#[^)\s"\'<>\\]*)?')
        base_rx = re.compile(re.escape(source_base))

        def key_of(folder):
            m = re.match(r'^(\d{2}|П\d)\.(?:\s|$)', folder)
            return m.group(1) if m else None

        def site_target(path, from_page):
            if path == course_folder or path == f'{course_folder}/README.md':
                return page_link(from_page, course_page)
            if path.startswith(course_folder + '/'):
                rest = path[len(course_folder) + 1:]
                if '/' not in rest and key_of(rest) in by_key:
                    return page_link(from_page, by_key[key_of(rest)].page)
            return None

        def map_path(path):
            if path in ('', '.'):
                return ''
            if path == course_folder or path == f'{course_folder}/README.md':
                return 'lectures/README.md'
            if path.startswith(course_folder + '/'):
                rest = path[len(course_folder) + 1:]
                if rest.startswith('bank/'):
                    return rest
                folder, slash, suffix = rest.partition('/')
                lesson = by_key.get(key_of(folder))
                if lesson:
                    return lesson.rel + (('/' + suffix) if slash else '')
                return ''
            if path.startswith('figures/'):
                slug, slash, suffix = path[len('figures/'):].partition('/')
                lesson = by_slug.get(slug)
                if lesson:
                    return lesson.rel + '/figures' + (('/' + suffix) if slash else '')
                return ''
            return ''

        def reader_url(mapped):
            if not mapped:
                return reader_base
            mode = 'blob' if mapped in self.files else 'tree'
            return f'{reader_base}/{mode}/main/{quote(mapped, safe="/")}'

        for path in sorted(docs_dir.rglob('*')):
            if not path.is_file() or path.suffix not in ('.md', '.ipynb'):
                continue
            text = path.read_text(encoding='utf-8')
            if source_base not in text:
                continue
            from_page = path.relative_to(docs_dir).as_posix()

            def one(m):
                raw, fragment = m.group(1), m.group(2) or ''
                target = unquote(raw).strip('/')
                site = site_target(target, from_page)
                if site is not None:
                    return site + fragment
                return reader_url(map_path(target)) + fragment

            updated = rx.sub(one, text)
            updated = base_rx.sub(reader_base, updated)
            if updated != text:
                write(path, updated)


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
    """Заменяет ссылки на папки занятий и курсов (GitHub-ссылки и относительные) на ссылки внутри сайта.

    ENV-56: относительные формы README курса и README читки — по имени папки занятия: `(<NN. имя/>)`,
    `(<lectures/NN. имя/>)`, `(<../practices/NN. имя/…>)`; банк — `bank/<файл>` и `../bank/<файл>` (в том числе
    без угловых скобок). Остальные относительные ссылки не трогаются.
    ENV-59: `lectures/README.md` читки (обзор курса и карта, с `../` или без) — страница курса: страница
    «Практики» (`ReaderSource.build_practices_page`) ссылается на карту именно так.
    """
    by_path = dict(lessons_by_path)
    course_pages = {COURSE_FOLDERS[no]: f'course-{no}/index.md' for no, _, _ in modules}
    overview = f'course-{min(no for no, _, _ in modules)}/index.md'   # читка — один курс; его README → эта страница
    by_folder = {lesson.folder.name: lesson for lesson in by_path.values()}
    bank_pages = {f'bank/{p.name}': f'course-{no}/bank/{p.name}' for no, d, _ in modules for p in bank_files(d)}

    def to_site(path_text):
        path = unquote(path_text).strip('/').replace('\\', '/')
        if path in by_path:
            return page_link(from_page, by_path[path].page)
        if path in course_pages:
            return page_link(from_page, course_pages[path])
        rel = re.sub(r'^(?:\.\./)+', '', path)        # относительно README курса/читки
        if rel == 'lectures/README.md':
            return page_link(from_page, overview)
        if rel in bank_pages:
            return page_link(from_page, bank_pages[rel])
        head, slash, suffix = rel.partition('/')
        if head in ('lectures', 'practices'):
            head, slash, suffix = suffix.partition('/')
        lesson = by_folder.get(head)
        if lesson:
            return page_link(from_page, lesson.page)
        return None

    def rewrite(text):
        def github(m):
            site = to_site(m.group(1))
            return f'({site})' if site else m.group(0)

        text = re.sub(r'\(' + re.escape(GITHUB_TREE) + r'([^)\s#]+)\)', github, text)

        def angle(m):
            site = to_site(m.group(1))
            return f'({site})' if site else m.group(0)

        text = re.sub(r'\(<([^>]+)>\)', angle, text)

        def plain(m):
            site = to_site(m.group(1))
            return f']({site})' if site else m.group(0)

        if from_page.endswith('.md'):                 # R2: с md-страниц — файловая форма; ноутбуки — R1 (mkdocs-jupyter)
            text = re.sub(r'\]\(([^)\s<>#]+)\)', plain, text)
        return text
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
    global ROOT, REPO, GITHUB_TREE, GITHUB_BLOB, COLAB
    parser = argparse.ArgumentParser(description='Сборка сайта и бандла «Лекторий» (ENV-34e-b: --source repo — из репозитория читки)')
    parser.add_argument('--source', choices=('source', 'repo'), default='source',
                        help='source — исходники курса (по умолчанию); repo — репозиторий читки по export.json')
    parser.add_argument('--reader', default=os.environ.get('COURSE_READER_DIR'),
                        help='каталог репозитория читки для --source repo (или переменная COURSE_READER_DIR)')
    args = parser.parse_args()
    code_root = ROOT
    source = None
    if args.source == 'repo':
        if not args.reader:
            print('build_site: --source repo требует --reader <dir> или переменную COURSE_READER_DIR', file=sys.stderr)
            sys.exit(2)
        source = ReaderSource(args.reader, code_root)
        if not source.verify():
            sys.exit(1)
        source.load()
    check_out_dir()
    if source is not None:
        # ENV-34e-b: не дать очистить или засорить каталог репозитория читки.
        out_res, reader_res = OUT.resolve(), source.reader.resolve()
        if out_res == reader_res or out_res in reader_res.parents or reader_res in out_res.parents:
            print(f'build_site: отказ: SITE_BUILD_DIR {OUT} пересекается с репозиторием читки {source.reader}',
                  file=sys.stderr)
            sys.exit(2)
    # ENV-20: server.json (адрес и токен запущенного ядра — пишет env/serve.py) живёт в бандле и должен
    # переживать пересборку: сохраняем его до очистки каталога и возвращаем после сборки бандла —
    # в том числе когда сборка бандла упала (sys.exit) или бросила исключение.
    server_json = OUT / 'env' / 'server.json'
    saved_server_json = server_json.read_bytes() if server_json.is_file() else None
    if OUT.exists():
        shutil.rmtree(OUT)
    try:
        if source is not None:
            # ROOT — корень материалов для существующих функций (README, bank, rel-пути, ссылки);
            # код стенда и «Лекторий» остаются в code_root.
            ROOT = source.reader
            REPO = source.source_repo
            GITHUB_TREE = f'https://github.com/{REPO}/tree/main/'
            GITHUB_BLOB = f'https://github.com/{REPO}/blob/main/'
            COLAB = f'https://colab.research.google.com/github/{REPO}/blob/main/'
            modules = source.modules()
        else:
            modules = collect()
        build_pages(modules)
        practices_page = None
        if source is not None:
            practices_page = source.build_practices_page(DOCS, modules)   # ENV-59: «Практики» из читки → страница
            source.rewrite_docs(DOCS, modules)
            replaced, legends = source.rewrite_course_page(DOCS)   # ENV-56: Mermaid-карта → подсказка о таблицах
            print(f'course page: mermaid blocks replaced: {replaced}, map legends removed: {legends}')
        shutil.copy(code_root / 'site' / 'extra.css', DOCS / 'extra.css')
        build_config(modules)
        if practices_page:
            added = source.add_practices_nav(OUT / 'mkdocs.yml', practices_page)
            print(f'practices page: {practices_page}, nav lines added: {added}')
        (OUT / 'hooks').mkdir()
        shutil.copyfile(code_root / 'site' / 'img_alt.py', OUT / 'hooks' / 'img_alt.py')
        print('lessons:', sum(len(l) for _, _, l in modules))
        print('playbook pages:', sum(len(l.playbook) for _, _, ls in modules for l in ls))
        print('bank pages:', sum(len(bank_files(d)) for _, d, _ in modules))
        # --- шаг среды «Лекторий» (ENV-01): последним, бандл <OUT>/env/ ---
        spec = importlib.util.spec_from_file_location('env_build', str(code_root / 'env' / 'build.py'))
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
