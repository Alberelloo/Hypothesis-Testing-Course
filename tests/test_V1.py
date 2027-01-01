"""Тесты V1 (тестер): осмысленный alt у растровых выводов ноутбуков на сайте (specs/V1.md, с «Ревизией 1»).

BASE = родитель первого коммита с темой «V1:» (79f756b). Переопределение: env `V1_BASE`.
Сборка сайта — только через `exec_helpers.build_site` (фикстура `built_site` и worktree BASE); ROOT/site_build не трогаем.
Рабочие деревья BASE — `git worktree add --detach` во временной папке, удаляются в finally.

Слои:
- INV-1 структурный: модуль импортируется без mkdocs, 4 функции; в mkdocs.yml `hooks:` между `plugins:` и `nav:`;
  `hooks/img_alt.py` побайтно равен `site/img_alt.py`. Детектор: на BASE `hooks:` нет.
- INV-2 контентный: на корпусе Курса I число alt равно независимому счёту растровых выводов; формат alt.
  Детектор: мутированный абзац `**Видно**, что $\\alpha$ [растёт](x.md).` -> `Видно, что α растёт.`;
  мутант таблицы символов («alpha» -> пусто) краснит проверку.
- INV-3 контентный: источник alt (абзац или заголовок) по правилу 1 спеки; суффиксы «рисунок k из n».
  Детектор: абзац после графика начинается с `## ` -> alt «Рисунок: …»; мутант без «Рисунок: » краснит проверку.
- INV-4 контентный: `add_alts` на синтетическом HTML по образцу Ревизии 1 (а, а′, б, в, г, д, е).
  Мутанты: регэксп без `\\s*`, заглушка не заменяется, `quote=False` — краснеют.
- INV-5 исполняемость, slow: реальный `mkdocs build` сборки во временной папке; у каждого `<img>` внутри
  `jp-RenderedImage` alt равен `figure_alts(...)[k]`, заглушек и пустых alt нет. Детектор: BASE (79f756b) — все
  выводы с заглушкой «No description has been provided for this image».
- INV-6 структурный: файлы коммитов «V1:» входят в белый список задачи; `*.ipynb` в нём нет.
"""
import copy
import html
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path
from types import SimpleNamespace

import pytest

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
from exec_helpers import ROOT, build_site  # noqa: E402

IMG_PATH = ROOT / "site" / "img_alt.py"
STUB = "No description has been provided for this image"  # независимая копия литерала заглушки nbconvert
PRIORITY = ["application/vnd.jupyter.widget-view+json", "application/javascript", "text/html",
            "text/markdown", "image/svg+xml", "text/vnd.mermaid", "text/latex", "image/png", "image/jpeg",
            "text/plain"]
RASTER = ("image/png", "image/jpeg")
SKIP_PREFIX = ("#", "|", "<", "$$", "```", "![")
HEAD_RX = re.compile(r"^#{1,6}\s+(.*)$", re.M)
SUF_RX = re.compile(r"\s\(рисунок \d+ из \d+\)$")
SUF_CAP = re.compile(r" \(рисунок (\d+) из (\d+)\)$")
CYR_NOT = re.compile(r"[^а-яё]")
FORBID = ("$", "\\", "**", "`", "](", "<", ">", "\n")
DELIM = re.compile(r"\s*([-_*])\1{2,}\s*")  # Ревизия 2, п. 1: абзац из одного разделителя непригоден
LETTERS = re.compile(r"[A-Za-zА-Яа-яЁё]")  # Ревизия 2, п. 4 и INV-3: буквы для проверки «не менее 3»
MIN_LETTERS = 3


# ---------------------------------------------------------------- загрузка модуля и git

def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _img():
    return _load(IMG_PATH, "img_alt_under_test")


def _git(*args, cwd=ROOT):
    r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=str(cwd), stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr}")
    return r.stdout.strip()


def _v1_commits():
    out = []
    for line in _git("log", "--reverse", "--format=%H%x1f%s").splitlines():
        h, subj = line.split("\x1f", 1)
        if subj.startswith("V1:"):
            out.append(h)
    return out


def _rev_base():
    env = os.environ.get("V1_BASE")
    if env:
        return _git("rev-parse", "--verify", env + "^{commit}")
    commits = _v1_commits()
    if not commits:
        pytest.skip("нет коммитов с темой «V1:», BASE не определён")
    return _git("rev-parse", commits[0] + "^")


# ---------------------------------------------------------------- фикстуры

@pytest.fixture(scope="session")
def built_site_ok(built_site):
    assert built_site.proc.returncode == 0, built_site.proc.stderr
    return built_site


@pytest.fixture(scope="module")
def corpus(built_site_ok):
    """Все docs-ноутбуки собранного сайта Курса I: [(путь, cells)]."""
    paths = sorted(Path(built_site_ok.out).glob("docs/course-*/*.ipynb"))
    assert paths, "в сборке нет docs-ноутбуков"
    return [(p, json.loads(p.read_text(encoding="utf-8"))["cells"]) for p in paths]


@pytest.fixture(scope="module")
def base_wt(tmp_path_factory):
    holder = tmp_path_factory.mktemp("v1base")
    wt = holder / "wt"
    _git("worktree", "add", "--detach", str(wt), _rev_base())
    try:
        yield wt
    finally:
        subprocess.run(["git", "worktree", "remove", "--force", str(wt)], cwd=str(ROOT), capture_output=True,
                       text=True, stdin=subprocess.DEVNULL)
        subprocess.run(["git", "worktree", "prune"], cwd=str(ROOT), capture_output=True, text=True,
                       stdin=subprocess.DEVNULL)


@pytest.fixture(scope="module")
def base_build(base_wt):
    """Сборка BASE в worktree (dest=None: результат в worktree/site_build)."""
    b = build_site(base_wt)
    assert b.proc.returncode == 0, b.proc.stderr
    return b


def _mkdocs_exe():
    env = os.environ.get("V1_MKDOCS")
    if env:
        if Path(env).is_file():
            return env
        pytest.skip(f"V1_MKDOCS не указывает на файл: {env}")
    exe = ROOT / ".venv-site" / "bin" / "mkdocs"
    if exe.is_file():
        return str(exe)
    pytest.skip("mkdocs не найден: нет .venv-site/bin/mkdocs (задайте V1_MKDOCS или создайте .venv-site)")


def _mk_build(cfg_dir, dest, exe):
    return subprocess.run([exe, "build", "-f", str(Path(cfg_dir) / "mkdocs.yml"), "-d", str(dest)],
                          cwd=str(cfg_dir), stdin=subprocess.DEVNULL, capture_output=True, text=True,
                          encoding="utf-8", timeout=900)


@pytest.fixture(scope="module")
def head_mk(built_site_ok, tmp_path_factory):
    """`mkdocs build` сборки HEAD — один прогон на модуль (slow)."""
    exe = _mkdocs_exe()
    dest = tmp_path_factory.mktemp("v1head") / "site_out"
    return SimpleNamespace(proc=_mk_build(built_site_ok.out, dest, exe), dest=dest)


@pytest.fixture(scope="module")
def base_mk(base_build, tmp_path_factory):
    """`mkdocs build` сборки BASE — один прогон на модуль (slow, детектор)."""
    exe = _mkdocs_exe()
    dest = tmp_path_factory.mktemp("v1base_mk") / "site_out"
    return SimpleNamespace(proc=_mk_build(base_build.out, dest, exe), dest=dest)


# ---------------------------------------------------------------- независимый счёт по спеке

def _src(cell):
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def raster_count(cell):
    """Растровые выводы code-ячейки: первый ключ data по приоритету nbconvert из спеки — image/png|jpeg."""
    n = 0
    for o in cell.get("outputs", []):
        if o.get("output_type") not in ("display_data", "execute_result"):
            continue
        data = o.get("data", {})
        first = next((k for k in PRIORITY if k in data), None)
        if first in RASTER:
            n += 1
    return n


def raster_slots(cells):
    """[(индекс code-ячейки, число растровых выводов)] в порядке ячеек, только n >= 1."""
    return [(i, raster_count(c)) for i, c in enumerate(cells) if c.get("cell_type") == "code" and raster_count(c)]


def para_rule(cells, i):
    """Правило 1 спеки для code-ячейки i: (пригоден, абзац, индекс markdown-ячейки) или (False, None, None)."""
    for j in range(i + 1, len(cells)):
        c = cells[j]
        if c.get("cell_type") != "markdown":
            return False, None, None
        s = _src(c).strip()
        if s == "" or s.startswith("<details"):
            continue
        para = re.split(r"\n\s*\n", s, maxsplit=1)[0]
        return (not para.startswith(SKIP_PREFIX) and not DELIM.fullmatch(para)), para, j
    return False, None, None


def nearest_heading(cells, i):
    """Последний заголовок в markdown-ячейках выше i, без {…} attr_list; None, если нет."""
    h = None
    for c in cells[:i]:
        if c.get("cell_type") == "markdown":
            found = HEAD_RX.findall(_src(c))
            if found:
                h = found[-1]
    return None if h is None else re.sub(r"\{[^{}]*\}", "", h)


def cyr(s):
    return CYR_NOT.sub("", s.lower())


def para_for_match(para):
    """Абзац в той форме, в которой его видит clean_text (Ревизия 2, п. 3): теги снимаются, > и < словами."""
    return re.sub(r"<[^>]*>", "", para).replace(">", "больше").replace("<", "меньше")


def alt_format_problems(a):
    """INV-2: ограничения формата одного alt."""
    out = []
    core = SUF_RX.sub("", a)
    if not a.strip():
        out.append("пустой alt")
    if len(core) > 150:
        out.append(f"core длиной {len(core)} > 150")
    for t in FORBID:
        if t in a:
            out.append(f"содержит {t!r}")
    if a.startswith("#"):
        out.append("начинается с #")
    return out


def inv2_problems(figure_alts, cells):
    probs = []
    alts = figure_alts(cells)
    own = sum(n for _, n in raster_slots(cells))
    if len(alts) != own:
        probs.append(f"alt {len(alts)} != растровых выводов (свой счёт) {own}")
    for a in alts:
        probs += [f"{a!r}: {x}" for x in alt_format_problems(a)]
    return probs


def inv3_problems(figure_alts, cells):
    """INV-3: абзац (если пригоден по правилу 1 и даёт непустой текст) или «Рисунок: » + заголовок выше."""
    probs = []
    alts = figure_alts(cells)
    pos = 0
    for i, n in raster_slots(cells):
        ok, para, _ = para_rule(cells, i)
        head = nearest_heading(cells, i)
        for k in range(1, n + 1):
            if pos >= len(alts):
                return probs + [f"не хватает alt на ячейке {i}"]
            a = alts[pos]
            pos += 1
            m = SUF_CAP.search(a)
            if n > 1:
                if not m or int(m.group(1)) != k or int(m.group(2)) != n:
                    probs.append(f"ячейка {i}: суффикс {a!r}, ожидался (рисунок {k} из {n})")
            elif m:
                probs.append(f"ячейка {i}: лишний суффикс в {a!r}")
            core = SUF_CAP.sub("", a)
            prefixed = core.startswith("Рисунок: ")
            body = core[len("Рисунок: "):] if prefixed else core
            if len(LETTERS.findall(body)) < MIN_LETTERS:
                probs.append(f"ячейка {i}: в alt меньше {MIN_LETTERS} букв: {a!r}")
            if ok and not prefixed:
                cc, cp = cyr(core), cyr(para_for_match(para))
                # Литера INV-3: кириллица сверяется, если она в core (без кириллицы сверка пуста;
                # жёсткий минимум букв выше)
                if cc and cc not in cp:
                    probs.append(f"ячейка {i}: кириллица alt {cc!r} не подстрока абзаца")
            else:
                if not prefixed:
                    probs.append(f"ячейка {i}: ожидался заголовок («Рисунок: »), alt={a!r}")
                elif head is None:
                    probs.append(f"ячейка {i}: нет заголовка выше")
                elif cyr(body) != cyr(head):
                    probs.append(f"ячейка {i}: кириллица хвоста {core!r} != заголовок {head!r}")
    return probs


# ---------------------------------------------------------------- INV-4: add_alts на синтетическом HTML

BLK = ('<div class="jp-RenderedImage jp-OutputArea-output" tabindex="0">\n'
       '<img alt="{alt}" class="" src="data:image/png;base64,{b}">\n</div>\n')
BLK_NOALT = ('<div class="jp-RenderedImage jp-OutputArea-output" tabindex="0">\n'
             '<img src="data:image/png;base64,{b}" class="" width="300">\n</div>\n')


def _inv4_assert(m):
    """Бросает AssertionError/ValueError, если add_alts нарушает INV-4 (а)–(е)."""
    stub = BLK.format(alt=STUB, b="AAA")
    # (а) два вывода с заглушкой, два alt: заменяется только значение alt
    h = stub + BLK.format(alt=STUB, b="BBB")
    exp = h.replace(f'alt="{STUB}"', 'alt="Первый"', 1).replace(f'alt="{STUB}"', 'alt="Второй"', 1)
    got = m.add_alts(h, ["Первый", "Второй"])
    assert got == exp, f"(а) заглушки не заменены побайтно:\n{got}"
    # (а′) вывод без атрибута alt (порядок src … class): alt вставлен сразу после <img
    h = BLK_NOALT.format(b="CCC")
    got = m.add_alts(h, ["Три"])
    assert got == h.replace("<img src=", '<img alt="Три" src=', 1), f"(а′) alt не вставлен после <img:\n{got}"
    # (б) markdown-<img src="data:image/png…"> вне jp-RenderedImage не меняется
    md = '<img src="data:image/png;base64,ZZZ" alt="">\n'
    got = m.add_alts(md + stub, ["Четыре"])
    assert got == md + BLK.format(alt="Четыре", b="AAA"), f"(б) markdown-img тронут или вывод не заменён:\n{got}"
    # (в) экранирование: a"b&c<d -> a&quot;b&amp;c&lt;d
    got = m.add_alts(stub, ['a"b&c<d'])
    assert got == stub.replace(f'alt="{STUB}"', 'alt="a&quot;b&amp;c&lt;d"', 1), f"(в) экранирование:\n{got}"
    # (г) 2 вывода и 1 alt -> ValueError с числами
    try:
        m.add_alts(stub + BLK.format(alt=STUB, b="BBB"), ["один"])
    except ValueError as e:
        msg = str(e)
    else:
        raise AssertionError("(г) нет ValueError при 2 выводах и 1 alt")
    assert "2" in msg and "1" in msg, f"(г) в сообщении нет чисел: {msg!r}"
    # (д) тег с alt="Схема A" не меняется, позиция расходуется; тег с alt="" получает второй alt
    schema = BLK.format(alt="Схема A", b="AAA")
    empty = BLK.format(alt="", b="BBB")
    got = m.add_alts(schema + empty, ["Первый", "Второй"])
    assert got == schema + BLK.format(alt="Второй", b="BBB"), f"(д) непрозрачный alt перетёрт или позиция не расходуется:\n{got}"
    # (е) div с tabindex="0" находится: счёт 1 при одном выводе (регрессия на регэксп)
    tab_first = ('<div tabindex="0" class="jp-RenderedImage jp-OutputArea-output">\n'
                 f'<img alt="{STUB}" src="data:image/png;base64,DDD">\n</div>\n')
    got = m.add_alts(tab_first, ["Пять"])
    assert got == tab_first.replace(f'alt="{STUB}"', 'alt="Пять"', 1), f"(е) вывод с tabindex не найден:\n{got}"


# ---------------------------------------------------------------- HTML-разбор (stdlib)

class _RasterImgs(HTMLParser):
    """Собирает <img> внутри открытого <div class="… jp-RenderedImage …"> (пары: сырой тег, атрибуты)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.imgs = [], []

    def handle_starttag(self, tag, attrs):
        if tag == "div":
            self.stack.append("jp-RenderedImage" in ((dict(attrs).get("class") or "").split()))
        elif tag == "img" and any(self.stack):
            self.imgs.append((self.get_starttag_text(), dict(attrs)))

    def handle_endtag(self, tag):
        if tag == "div" and self.stack:
            self.stack.pop()


def raster_imgs(text):
    p = _RasterImgs()
    p.feed(text)
    p.close()
    return p.imgs


def _inv5_problems(site_out, corpus, figure_alts):
    """INV-5: у каждого <img> внутри jp-RenderedImage alt = figure_alts[k]; страницы с выводами совпадают."""
    expected = {f"{p.parent.name}/{p.stem}/index.html": figure_alts(cells) for p, cells in corpus}
    found = {}
    for f in Path(site_out).rglob("index.html"):
        imgs = raster_imgs(f.read_text(encoding="utf-8"))
        if imgs:
            found[f.relative_to(site_out).as_posix()] = imgs
    probs = []
    want = {k for k, v in expected.items() if v}
    if set(found) != want:
        probs.append(f"страницы с выводами: лишние {sorted(set(found) - want)}, не хватает {sorted(want - set(found))}")
    for rel, exp in expected.items():
        imgs = found.get(rel, [])
        if len(imgs) != len(exp):
            probs.append(f"{rel}: <img> в jp-RenderedImage {len(imgs)}, alt в ноутбуке {len(exp)}")
            continue
        for k, (raw, attrs) in enumerate(imgs):
            a = attrs.get("alt")
            if a is None:
                probs.append(f"{rel}#{k + 1}: нет alt")
            elif a.strip() == "" or a == STUB:
                probs.append(f"{rel}#{k + 1}: alt-заглушка или пусто: {a!r}")
            elif a != exp[k] or html.escape(exp[k], quote=True) not in raw:
                probs.append(f"{rel}#{k + 1}: alt {a!r} != ожидаемый {exp[k]!r}")
    return probs


def _stub_stats(site_out):
    imgs = []
    for f in Path(site_out).rglob("index.html"):
        imgs += raster_imgs(f.read_text(encoding="utf-8"))
    stubs = sum(1 for _, at in imgs if at.get("alt") == STUB)
    empties = sum(1 for _, at in imgs if (at.get("alt") or "").strip() == "")
    return len(imgs), stubs, empties


# ---------------------------------------------------------------- мутанты

def _mutant(tmp_path, old, new, name):
    src = IMG_PATH.read_text(encoding="utf-8")
    assert src.count(old) == 1, f"подстановка для мутанта не уникальна/не найдена: {old!r}"
    p = tmp_path / f"{name}.py"
    p.write_text(src.replace(old, new), encoding="utf-8")
    return _load(p, f"img_alt_mut_{name}")


def _mutant_many(tmp_path, pairs, name):
    src = IMG_PATH.read_text(encoding="utf-8")
    for old, new in pairs:
        assert src.count(old) == 1, f"подстановка для мутанта не уникальна/не найдена: {old!r}"
        src = src.replace(old, new)
    p = tmp_path / f"{name}.py"
    p.write_text(src, encoding="utf-8")
    return _load(p, f"img_alt_mut_{name}")


def _mutate_cell(corpus_item, j, new_src, tmp_path):
    """Копия docs-ноутбука в tmp с заменённым source ячейки j; возвращает cells после перечитывания."""
    p, _ = corpus_item
    nb = json.loads(p.read_text(encoding="utf-8"))
    nb["cells"][j]["source"] = new_src
    out = tmp_path / "mut.ipynb"
    out.write_text(json.dumps(nb, ensure_ascii=False), encoding="utf-8")
    return json.loads(out.read_text(encoding="utf-8"))["cells"]


def _pick_slot(corpus, want):
    """Первая (ноутбук, код-ячейка i, n, индекс абзаца j, позиция alt pos), где want(n, ok, para) истинно."""
    for item in corpus:
        cells = item[1]
        pos = 0
        for i, n in raster_slots(cells):
            ok, para, j = para_rule(cells, i)
            if want(n, ok, para):
                return item, i, n, j, pos
            pos += n
    return None


# ================================================================ INV-1

def test_inv_1_module_has_four_functions_and_no_mkdocs_import():
    """INV-1: site/img_alt.py содержит 4 функции и импортируется без mkdocs (stdlib на верхнем уровне)."""
    code = (
        "import importlib.util, sys\n"
        f"s = importlib.util.spec_from_file_location('m', r'{IMG_PATH}')\n"
        "m = importlib.util.module_from_spec(s); s.loader.exec_module(m)\n"
        "names = ['clean_text', 'figure_alts', 'add_alts', 'on_post_page']\n"
        "missing = [n for n in names if not callable(getattr(m, n, None))]\n"
        "print('missing', missing); print('mkdocs_loaded', 'mkdocs' in sys.modules)\n"
        "assert not missing and 'mkdocs' not in sys.modules\n"
    )
    r = subprocess.run([sys.executable, "-I", "-c", code], cwd=str(ROOT), capture_output=True, text=True,
                       encoding="utf-8", stdin=subprocess.DEVNULL, timeout=120)
    print(r.stdout, r.stderr)
    assert r.returncode == 0, r.stderr


def _cfg_hook_problems(cfg_text):
    lines = cfg_text.splitlines()
    probs = []
    if lines.count("hooks:") != 1:
        return [f"строк 'hooks:' должна быть ровно одна, найдено {lines.count('hooks:')}"]
    h = lines.index("hooks:")
    if lines[h + 1:h + 2] != ["  - hooks/img_alt.py"]:
        probs.append(f"после hooks: нет строки '  - hooks/img_alt.py', есть {lines[h + 1:h + 2]}")
    try:
        p, n = lines.index("plugins:"), lines.index("nav:")
    except ValueError as e:
        return probs + [f"нет plugins: или nav: ({e})"]
    if not p < h < n:
        probs.append(f"порядок: plugins={p}, hooks={h}, nav={n} (нужно plugins < hooks < nav)")
    return probs


def test_inv_1_mkdocs_yml_hook_section_position(built_site_ok):
    """INV-1: в built_site.out/mkdocs.yml строки `hooks:` и `  - hooks/img_alt.py`, порядок plugins < hooks < nav."""
    cfg = (built_site_ok.out / "mkdocs.yml").read_text(encoding="utf-8")
    print("hooks-секция:", [l for l in cfg.splitlines() if l.startswith("hooks") or l.startswith("  - hooks")])
    probs = _cfg_hook_problems(cfg)
    assert not probs, probs


def test_inv_1_hook_copy_is_byte_identical(built_site_ok):
    """INV-1: built_site.out/hooks/img_alt.py побайтно равен site/img_alt.py."""
    copy_p = Path(built_site_ok.out) / "hooks" / "img_alt.py"
    assert copy_p.is_file(), "нет hooks/img_alt.py в сборке"
    a, b = copy_p.read_bytes(), IMG_PATH.read_bytes()
    print(f"размер копии {len(a)} байт, исходника {len(b)} байт")
    assert a == b


def test_inv_1_detector_base_has_no_hook(base_build):
    """INV-1 детектор: на BASE (79f756b) строки `hooks:` нет -> проверка подключения краснеет (тест проходит, если это так)."""
    cfg = (base_build.out / "mkdocs.yml").read_text(encoding="utf-8")
    probs = _cfg_hook_problems(cfg)
    print("проблемы на BASE:", probs)
    assert "hooks:" not in cfg.splitlines()
    assert probs, "детектор не краснеет на BASE"


# ================================================================ INV-2

def test_inv_2_alt_count_and_format_on_corpus(corpus):
    """INV-2: на корпусе Курса I число alt = независимому счёту растровых выводов; у каждого формат корректен."""
    img = _img()
    total, problems = 0, []
    for p, cells in corpus:
        total += sum(n for _, n in raster_slots(cells))
        problems += [f"{p.name}: {x}" for x in inv2_problems(img.figure_alts, cells)]
    print(f"[info] V1 INV-2: растровых выводов по Курсу I (свой счёт) = {total}; ожидание: корпус аудита {AUDIT_TOTAL}"
          f" + ENV-58a/b/c {sum(ENV58_RASTERS.values())} + П5/П6 (test_inv_2_corpus_total_is_195)")
    assert not problems, "\n".join(problems[:40])


# B13-P6 (спека B13-P6, «Решение формана 3»): смена ожидаемого состояния по прецеденту Q13. Число 195 — счёт корпуса
# аудита V1; семинары, созданные после аудита, исключаются из него явным списком, а их растровые выводы проверяются
# отдельно: alt по правилу V1 (figure_alts/add_alts), с детекторами. Ожидание не ослаблено.
POST_AUDIT = {"p5.ipynb": "П5 (B13-P5)", "p6.ipynb": "П6 (B13-P6)"}
# VIS-07 добавила объясняющую code-ячейку л06 `l06-design-plane` с одним растровым выводом (image/png):
# 196 = 195 (счёт корпуса аудита V1) + 1 (VIS-07 `l06-design-plane`), она не в POST_AUDIT и не в ENV58_RASTERS.
# VIS-08a (specs/VIS-08.md, Т.3) сняла 4 статичные ячейки-дубли ENV-179 пакета 01/02/04/05; их растровые выводы
# ушли из корпуса (число замерено кодом test_AI_core_untouched/V1: по одному PNG-выводу у каждой):
#   02 #41 (sample_size_calculator — дубль c40), 04 wpgH-4J28ndK (дубль c16), 04 #35 (plot_thresholds — дубль c37),
#   04 TUvTnG90daBO (allocation_demo — дубль c75). Список явный (прецедент POST_AUDIT / ENV58_RASTERS).
VIS08A_REMOVED = {
    ("l02.ipynb", "c41"): 1,
    ("l04.ipynb", "wpgH-4J28ndK"): 1,
    ("l04.ipynb", "c35"): 1,
    ("l04.ipynb", "TUvTnG90daBO"): 1,
}
AUDIT_TOTAL = 196 - sum(VIS08A_REMOVED.values())

# ENV-V1-fix: ENV-58a/b/c (2a9dad8, 41a896d, d8bf967) перевели графики-картинки markdown л02/л10/л16 в SVG-пары из кода:
# 10 растровых вставок markdown (7 base64 в л02/л16 + 3 файла assets/*.png в л10) убраны — их отсутствие охраняет ENV-178
# (tests/test_ENV58.py, tests/test_ENV58b.py), — а в ноутбуках появились 7 code-ячеек с PNG-выводами (+10).
# Выводы-картинки — предмет V1 (alt через figure_alts/add_alts), поэтому по тому же прецеденту B13-P6 прирост
# зарегистрирован явным списком «(ноутбук сборки, id ячейки) -> растровых выводов»: корпус аудита без этих ячеек
# по-прежнему ровно 195, плюс VIS-07 `l06-design-plane` (+1) — AUDIT_TOTAL = 196; каждая новая ячейка — ровно своё
# число, весь корпус без П5/П6 — ровно 196 + 10 = 206 (195 + 10 + 1 VIS-07).
# Идентификатор ячейки — metadata.id: сборка переписывает id в cellNNN, исходный id сохраняет в metadata.
ENV58_RASTERS = {
    ("l02.ipynb", "l02-peeking-pvalue"): 2,  # ENV-58a: p-value по дням, середина и конец одной траектории
    ("l10.ipynb", "l10-recursion-steps"): 3,  # ENV-58c: инициализация, отсечение, свёртка
    ("l16.ipynb", "l16-fisher-pairs"): 1,  # ENV-58b: пять картинок метода Фишера
    ("l16.ipynb", "l16-fisher-cloud"): 1,
    ("l16.ipynb", "l16-fisher-swap"): 1,
    ("l16.ipynb", "l16-fisher-region"): 1,
    ("l16.ipynb", "l16-fisher-region-0051"): 1,
    ("l01.ipynb", "l01-04-ab-calc"): 1,  # L01-04: один PNG нового A/B-расчёта (два распределения и бутстреп-разность)
}


def _rasters_by_cell_id(cells):
    """[(id ячейки, растровых выводов)] для code-ячеек с растровыми выводами; id — metadata.id, иначе id."""
    out = []
    for i, n in raster_slots(cells):
        c = cells[i]
        out.append((c.get("metadata", {}).get("id") or c.get("id"), n))
    return out


EXPECTED_TOTAL = AUDIT_TOTAL + sum(ENV58_RASTERS.values())  # весь корпус без П5/П6: аудит (196 − 4 VIS-08a) + 10 ENV-58


def _inv2_total_problems(by_nb):
    """Ожидание INV-2 по {ноутбук: [(id ячейки, растровых выводов)]}: (проблемы, корпус аудита, ENV-58a/b/c).

    Проблемы пустые <=> каждая ячейка ENV-58 встречается один раз с ровно записанным числом выводов, корпус аудита
    без ENV-58 и П5/П6 равен ровно AUDIT_TOTAL, весь корпус без П5/П6 — ровно EXPECTED_TOTAL (равенства точные).
    """
    problems, env58 = [], 0
    for (nb, cid), k in sorted(ENV58_RASTERS.items()):
        hits = [n for key, n in by_nb.get(nb, []) if key == cid]
        if len(hits) != 1:
            problems.append(f"{nb}/{cid}: ячеек с таким id и растровыми выводами {len(hits)}, ожидалась одна")
            continue
        env58 += hits[0]
        if hits[0] != k:
            problems.append(f"{nb}/{cid}: растровых выводов {hits[0]}, ожидалось {k}")
    total = sum(n for nb in set(by_nb) - set(POST_AUDIT) for key, n in by_nb[nb] if (nb, key) not in ENV58_RASTERS)
    if total != AUDIT_TOTAL:
        problems.append(f"корпус аудита без ENV-58: свой счёт {total} != {AUDIT_TOTAL}")
    if total + env58 != EXPECTED_TOTAL:
        problems.append(f"весь корпус без П5/П6: {total + env58} != {EXPECTED_TOTAL}")
    return problems, total, env58


def test_inv_2_corpus_total_is_195(corpus):
    """INV-2 (ожидание): растровых выводов в корпусе аудита Курса I 195, плюс VIS-07 `l06-design-plane` (+1) — 196,
    минус снятые VIS-08a 4 статичные дубли (VIS08A_REMOVED = 4) — 192 (аудит и спека; без П5/П6, созданных после
    аудита, — явный список POST_AUDIT, и без code-ячеек ENV-58a/b/c — явный список ENV58_RASTERS); каждая ячейка
    ENV-58 даёт ровно записанное число выводов, весь корпус без П5/П6 — ровно 192 + 10 = 202; при расхождении см.
    test_inv_2_alt_count."""
    assert EXPECTED_TOTAL == AUDIT_TOTAL + sum(ENV58_RASTERS.values()), "записанные ожидания не согласованы между собой"
    by_nb = {p.name: _rasters_by_cell_id(cells) for p, cells in corpus}
    names = set(by_nb)
    assert set(POST_AUDIT) <= names, f"список исключений устарел: {sorted(set(POST_AUDIT) - names)}"
    env58_nbs = {nb for nb, _ in ENV58_RASTERS}
    assert env58_nbs <= names, f"список ENV-58 устарел: {sorted(env58_nbs - names)}"
    problems, total, env58 = _inv2_total_problems(by_nb)
    extra = {nb: sum(n for _, n in by_nb[nb]) for nb in POST_AUDIT}
    print(f"[info] растровых выводов в корпусе аудита = {total} (ожидание {AUDIT_TOTAL}); ENV-58a/b/c = {env58}; "
          f"итого без П5/П6 = {total + env58} (ожидание {EXPECTED_TOTAL}); после аудита: {extra}")
    assert not problems, "; ".join(problems)


FAKE_PNG = {"output_type": "display_data", "metadata": {}, "data": {"image/png": "iVBORw0KGgo="}}


def test_inv_2_corpus_total_detector_added_or_removed_raster_is_red(corpus):
    """ENV-V1-fix детекторы точного ожидания (не `>=`): нетронутый корпус — без проблем; (+1) лишний PNG-вывод
    в любой code-ячейке корпуса аудита — красный по корпусу; (−1) у ячейки ENV-58 на один вывод меньше и (0) ячейки
    ENV-58 нет вовсе — красные по ячейке и по итогу; П5/П6 на ожидание не влияют."""
    by_nb = {p.name: _rasters_by_cell_id(cells) for p, cells in corpus}
    assert _inv2_total_problems(by_nb) == ([], AUDIT_TOTAL, sum(ENV58_RASTERS.values()))
    # (+1): первая code-ячейка л01 без растровых выводов получает лишний PNG-вывод
    l01 = next(cells for p, cells in corpus if p.name == "l01.ipynb")
    i = next(k for k, c in enumerate(l01) if c.get("cell_type") == "code" and not raster_count(c))
    added = copy.deepcopy(l01)
    added[i]["outputs"].append(copy.deepcopy(FAKE_PNG))
    probs, total, env58 = _inv2_total_problems({**by_nb, "l01.ipynb": _rasters_by_cell_id(added)})
    print("(+1):", probs)
    assert (total, env58) == (AUDIT_TOTAL + 1, sum(ENV58_RASTERS.values()))
    assert probs == [f"корпус аудита без ENV-58: свой счёт {AUDIT_TOTAL + 1} != {AUDIT_TOTAL}",
                     f"весь корпус без П5/П6: {EXPECTED_TOTAL + 1} != {EXPECTED_TOTAL}"], probs
    # (−1): у l02-peeking-pvalue (2 вывода) один PNG-вывод удалён — ровно 1, итог 205
    l02 = next(cells for p, cells in corpus if p.name == "l02.ipynb")
    j = next(k for k, c in enumerate(l02) if c.get("metadata", {}).get("id") == "l02-peeking-pvalue")
    minus = copy.deepcopy(l02)
    png = next(o for o in minus[j]["outputs"] if o.get("output_type") == "display_data" and "image/png" in o.get("data", {}))
    minus[j]["outputs"].remove(png)
    probs, total, env58 = _inv2_total_problems({**by_nb, "l02.ipynb": _rasters_by_cell_id(minus)})
    print("(−1):", probs)
    assert (total, env58) == (AUDIT_TOTAL, sum(ENV58_RASTERS.values()) - 1)
    assert probs == ["l02.ipynb/l02-peeking-pvalue: растровых выводов 1, ожидалось 2",
                     f"весь корпус без П5/П6: {EXPECTED_TOTAL - 1} != {EXPECTED_TOTAL}"], probs
    # (0): ячейка удалена целиком
    gone = [c for k, c in enumerate(l02) if k != j]
    probs, total, env58 = _inv2_total_problems({**by_nb, "l02.ipynb": _rasters_by_cell_id(gone)})
    print("(0):", probs)
    assert probs[0] == "l02.ipynb/l02-peeking-pvalue: ячеек с таким id и растровыми выводами 0, ожидалась одна", probs
    assert (total, env58) == (AUDIT_TOTAL, sum(ENV58_RASTERS.values()) - 2)
    # П5/П6: лишний вывод в П6 не меняет ожидание корпуса (у П6 свой тест — test_inv_2_post_audit_rasters_get_v1_alt)
    p6 = next(cells for p, cells in corpus if p.name == "p6.ipynb")
    added = copy.deepcopy(p6)
    added[next(k for k, c in enumerate(added) if c.get("cell_type") == "code" and not raster_count(c))]["outputs"].append(
        copy.deepcopy(FAKE_PNG))
    assert _inv2_total_problems({**by_nb, "p6.ipynb": _rasters_by_cell_id(added)}) == _inv2_total_problems(by_nb)


def _post_audit(corpus):
    return [(p, cells) for p, cells in corpus if p.name in POST_AUDIT]


def test_inv_2_post_audit_rasters_get_v1_alt(corpus):
    """B13-P6: растровые выводы П5/П6 получают alt по правилу V1: число alt = своему счёту, формат (INV-2) и
    источник (INV-3) корректны, add_alts заменяет каждую заглушку nbconvert своим alt. У П6 есть хотя бы один вывод."""
    img = _img()
    counts = {}
    for p, cells in _post_audit(corpus):
        n = sum(k for _, k in raster_slots(cells))
        counts[p.name] = n
        alts = img.figure_alts(cells)
        assert len(alts) == n, f"{p.name}: alt {len(alts)} != выводов {n}"
        assert inv2_problems(img.figure_alts, cells) == [], p.name
        assert inv3_problems(img.figure_alts, cells) == [], p.name
        if n:
            page = "".join(BLK.format(alt=STUB, b=f"X{k}") for k in range(n))
            got = img.add_alts(page, alts)
            assert STUB not in got, f"{p.name}: осталась заглушка"
            assert got == "".join(BLK.format(alt=html.escape(a, quote=True), b=f"X{k}") for k, a in enumerate(alts)), p.name
    print(f"[info] растровых выводов после аудита: {counts}")
    assert counts.get("p6.ipynb", 0) >= 1, counts


def test_inv_2_post_audit_detectors(corpus, tmp_path):
    """B13-P6 детекторы: (1) абзац после графика П6 заменён на MUT_PARA -> alt ровно MUT_EXPECT (правило 1 действует
    на П6); (2) мутант заголовочного alt без «Рисунок: » краснит INV-3 на П5/П6 там, где alt берётся из заголовка."""
    p6 = [item for item in corpus if item[0].name == "p6.ipynb"]
    assert p6, "нет p6.ipynb в сборке"
    hit = _pick_slot(p6, lambda n, ok, para: n == 1)
    assert hit, "у П6 нет растрового вывода"
    item, i, n, j, pos = hit
    cells = item[1]
    j = next(k for k in range(i + 1, len(cells)) if cells[k].get("cell_type") == "markdown")
    mutated = _mutate_cell(item, j, MUT_PARA, tmp_path)
    _check_mutated_paragraph(_img(), mutated, i, pos, MUT_EXPECT)
    heading_slots = [(p, cells) for p, cells in _post_audit(corpus)
                     if any(not para_rule(cells, k)[0] for k, _ in raster_slots(cells))]
    if heading_slots:
        mut = _mutant(tmp_path, "return 'Рисунок: ' + clean_text(h)", "return clean_text(h)", "m_prefix_post")
        probs = [x for _, cells in heading_slots for x in inv3_problems(mut.figure_alts, cells)]
        assert probs, "мутант без «Рисунок: » не пойман на П5/П6"


def _check_mutated_paragraph(m, cells, i, pos, expected):
    got = m.figure_alts(cells)[pos]
    assert got == expected, f"ячейка {i}: alt={got!r}, ожидался {expected!r}"


MUT_PARA = r"**Видно**, что $\alpha$ [растёт](x.md)."
MUT_EXPECT = "Видно, что α растёт."


def test_inv_2_detector_mutated_paragraph_gives_exact_alt(corpus, tmp_path):
    """INV-2 детектор: абзац заменён на «**Видно**, что $\\alpha$ [растёт](x.md).» -> alt «Видно, что α растёт.»."""
    hit = _pick_slot(corpus, lambda n, ok, para: n == 1 and ok)
    assert hit, "нет ячейки с одним выводом и абзацем после неё"
    item, i, n, j, pos = hit
    cells = _mutate_cell(item, j, MUT_PARA, tmp_path)
    print(f"ноутбук {item[0].name}, ячейка {i}, markdown-абзац {j}")
    _check_mutated_paragraph(_img(), cells, i, pos, MUT_EXPECT)


def test_inv_2_detector_mutant_alpha_table_is_caught(corpus, tmp_path):
    """INV-2 мутант: таблица символов без alpha -> тот же детектор краснеет (проверка чувствительна)."""
    mut = _mutant(tmp_path, "'alpha': 'α'", "'alpha': ''", "m_alpha")
    hit = _pick_slot(corpus, lambda n, ok, para: n == 1 and ok)
    item, i, n, j, pos = hit
    cells = _mutate_cell(item, j, MUT_PARA, tmp_path)
    with pytest.raises(AssertionError) as e:
        _check_mutated_paragraph(mut, cells, i, pos, MUT_EXPECT)
    print("мутант поймал:", str(e.value)[:200])


# ================================================================ INV-3

def test_inv_3_alt_source_on_corpus(corpus):
    """INV-3: абзац пригоден -> кириллица alt есть подстрокой абзаца; иначе «Рисунок: » + заголовок выше; суффиксы по порядку."""
    img = _img()
    total, paragraph_n, heading_n, problems = 0, 0, 0, []
    for p, cells in corpus:
        for i, n in raster_slots(cells):
            ok, _, _ = para_rule(cells, i)
            total += n
            if ok:
                paragraph_n += n
            else:
                heading_n += n
        problems += [f"{p.name}: {x}" for x in inv3_problems(img.figure_alts, cells)]
    print(f"[info] V1 INV-3: выводов {total}; правило 1 пригодно (абзац-кандидат) {paragraph_n}, иначе {heading_n}")
    assert not problems, "\n".join(problems[:40])


MUT_HEAD = "## Заголовок\n\nТекст абзаца."


def test_inv_3_detector_paragraph_starts_with_heading_gives_figure_heading_alt(corpus, tmp_path):
    """INV-3 детектор: абзац после графика начинается с «## » -> alt начинается с «Рисунок: », хвост = заголовок."""
    hit = _pick_slot(corpus, lambda n, ok, para: n == 1 and ok)
    item, i, n, j, pos = hit
    cells = _mutate_cell(item, j, MUT_HEAD, tmp_path)
    alt = _img().figure_alts(cells)[pos]
    print(f"ячейка {i}: alt={alt!r}")
    assert alt.startswith("Рисунок: "), alt
    assert inv3_problems(_img().figure_alts, cells) == []
    assert cyr(alt[len("Рисунок: "):]) == cyr(nearest_heading(cells, i))


def test_inv_3_mutant_without_figure_prefix_is_caught(corpus, tmp_path):
    """INV-3 мутант: заголовочный alt без «Рисунок: » -> проверка на корпусе краснеет."""
    mut = _mutant(tmp_path, "return 'Рисунок: ' + clean_text(h)", "return clean_text(h)", "m_prefix")
    probs = []
    for _, cells in corpus:
        probs += inv3_problems(mut.figure_alts, cells)
    print(f"мутант: проблем {len(probs)}, первая: {probs[:1]}")
    assert probs, "мутант не пойман"


# ================================================================ INV-4

def test_inv_4_add_alts_behaviour():
    """INV-4: add_alts на синтетическом HTML по образцу Ревизии 1: (а)…(е)."""
    _inv4_assert(_img())


def test_inv_4_mutant_regex_without_whitespace_is_caught(tmp_path):
    """INV-4 мутант: регэксп без \\s* между <div> и <img> -> (а) краснеет."""
    mut = _mutant(tmp_path, r">\s*(<img", ">(<img", "m_ws")
    with pytest.raises((AssertionError, ValueError)):
        _inv4_assert(mut)


def test_inv_4_mutant_stub_not_replaced_is_caught(tmp_path):
    """INV-4 мутант: заглушка не заменяется -> (а) краснеет."""
    mut = _mutant(tmp_path, "if cur == '' or cur == STUB:", "if False:", "m_stub")
    with pytest.raises((AssertionError, ValueError)):
        _inv4_assert(mut)


def test_inv_4_mutant_quote_false_is_caught(tmp_path):
    """INV-4 мутант: html.escape(quote=False) -> (в) краснеет."""
    mut = _mutant(tmp_path, "esc = html.escape(alt, quote=True)", "esc = html.escape(alt, quote=False)", "m_quote")
    with pytest.raises((AssertionError, ValueError)):
        _inv4_assert(mut)


# ================================================================ INV-5 (slow)

@pytest.mark.slow
def test_inv_5_mkdocs_build_every_raster_has_figure_alt(head_mk, corpus):
    """INV-5: mkdocs build HEAD (хук подключён), код 0, без PluginError; alt каждого вывода = figure_alts[k]; заглушек 0."""
    r = head_mk.proc
    print(f"mkdocs rc={r.returncode}")
    assert r.returncode == 0, r.stderr[-3000:]
    assert "PluginError" not in r.stderr
    n_img, stubs, empties = _stub_stats(head_mk.dest)
    own = sum(n for _, cells in corpus for _, n in raster_slots(cells))
    print(f"[info] V1 INV-5: выводов в HTML = {n_img} (свой счёт по ноутбукам {own}), alt-заглушек = {stubs}, "
          f"пустых alt = {empties} (ожидание {own}, 0, 0)")
    probs = _inv5_problems(head_mk.dest, corpus, _img().figure_alts)
    assert not probs, "\n".join(probs[:40])
    assert stubs == 0 and empties == 0


@pytest.mark.slow
def test_inv_5_detector_base_all_outputs_stub(base_mk, base_build, corpus, tmp_path):
    """INV-5 детектор: на BASE (79f756b) все растровые выводы имеют заглушку; проверка «0 заглушек» на BASE краснеет."""
    r = base_mk.proc
    assert r.returncode == 0, r.stderr[-3000:]
    base_corpus = [(p, json.loads(p.read_text(encoding="utf-8"))["cells"])
                   for p in sorted(Path(base_build.out).glob("docs/course-*/*.ipynb"))]
    own = sum(n for _, cells in base_corpus for _, n in raster_slots(cells))
    n_img, stubs, empties = _stub_stats(base_mk.dest)
    print(f"[info] BASE: выводов в HTML = {n_img}, свой счёт = {own}, заглушек = {stubs}, пустых = {empties}")
    assert n_img == own, "число выводов на BASE не совпало со своим счётом"
    assert stubs == own, "на BASE ожидались заглушки у всех выводов"
    assert stubs != 0 and stubs + empties > 0, "проверка «0 заглушек» на BASE должна быть красной"


# ================================================================ INV-6

ALLOWED_EXACT = {
    "site/build_site.py",
    "site/img_alt.py",
    "docs/decisions/0030-site-output-alt.md",
    "tests/test_V1.py",
    "tests/README.md",
    "specs/V1.md",
    "docs/PROGRESS.md",
    "IMPROVEMENT-BACKLOG.md",
    "docs/VISUAL-AUDIT.md",  # R1-4 спеки: правка §4.1
}
ALLOWED_RX = [re.compile(r"reports/[^/]*V1[^/]*\.md")]


def _outside_whitelist(paths):
    return [p for p in paths
            if p.endswith(".ipynb") or (p not in ALLOWED_EXACT and not any(rx.fullmatch(p) for rx in ALLOWED_RX))]


def test_inv_6_v1_commits_touch_only_allowed_files():
    """INV-6: объединение файлов коммитов «V1:» входит в белый список; *.ipynb нет."""
    commits = _v1_commits()
    assert commits, "нет коммитов «V1:»"
    files = set()
    for h in commits:
        files |= set(_git("diff-tree", "--no-commit-id", "--name-only", "-r", "--root", h).splitlines())
    bad = _outside_whitelist(sorted(files))
    print(f"коммитов «V1:»: {len(commits)}; файлов: {sorted(files)}; вне белого списка: {bad}")
    assert not bad, bad


def test_inv_6_detector_whitelist_rejects_notebook_and_extra_file():
    """INV-6 детектор: белый список отвергает ноутбук курса и посторонний файл (проверка не пустая)."""
    bad = _outside_whitelist(["1. Дизайн и анализ экспериментов/10. Futility-анализ/lecture.ipynb", "site/requirements.txt"])
    print("отвергнуто:", bad)
    assert len(bad) == 2


# ================================================================ Круг 2 (Ревизия 2, п. 5): детекторы трёх классов

BRACE_PARA = r"$H_{\{1,2\}}$ задан."
BRACE_EXPECT = "H1,2 задан."
GT_PARA = r"$P(> 0) = 0.98$"
GT_EXPECT = "P(больше 0) = 0.98"
DELIM_PARA = "___"


def _round1_module(tmp_path):
    """Код круга 1 = родитель коммита круга 2 (8e10056^), читается из git, не из рабочего дерева."""
    rev = os.environ.get("V1_R1") or _git("rev-parse", "--verify", "8e10056^")
    r = subprocess.run(["git", "show", f"{rev}:site/img_alt.py"], cwd=str(ROOT), capture_output=True, text=True,
                       encoding="utf-8", stdin=subprocess.DEVNULL)
    assert r.returncode == 0, r.stderr
    p = tmp_path / "img_alt_round1.py"
    p.write_text(r.stdout, encoding="utf-8")
    return _load(p, "img_alt_round1")


def _check_brace(m, corpus, tmp_path):
    item, i, n, j, pos = _pick_slot(corpus, lambda n, ok, para: n == 1 and ok)
    cells = _mutate_cell(item, j, BRACE_PARA, tmp_path)
    alt = m.figure_alts(cells)[pos]
    assert "\\" not in alt, f"класс «\\{{»: в alt остался обратный слеш: {alt!r}"
    assert alt == BRACE_EXPECT, f"класс «\\{{»: alt={alt!r}, ожидался {BRACE_EXPECT!r}"


def _check_gt(m, corpus, tmp_path):
    item, i, n, j, pos = _pick_slot(corpus, lambda n, ok, para: n == 1 and ok)
    cells = _mutate_cell(item, j, GT_PARA, tmp_path)
    alt = m.figure_alts(cells)[pos]
    assert ">" not in alt, f"класс «>»: в alt остался знак >: {alt!r}"
    assert alt == GT_EXPECT, f"класс «>»: alt={alt!r}, ожидался {GT_EXPECT!r}"


def _check_delim(m, corpus, tmp_path):
    item, i, n, j, pos = _pick_slot(corpus, lambda n, ok, para: n == 1 and ok)
    cells = _mutate_cell(item, j, DELIM_PARA, tmp_path)
    alt = m.figure_alts(cells)[pos]
    assert alt.startswith("Рисунок: "), f"класс «разделитель»: alt={alt!r}, ожидался заголовок «Рисунок: »"
    assert cyr(alt[len("Рисунок: "):]) == cyr(nearest_heading(cells, i)), f"класс «разделитель»: хвост != заголовок"


def test_inv_2_detector_class_backslash_brace(corpus, tmp_path):
    """INV-2 детектор, класс «\\{»: абзац $H_{\\{1,2\\}}$ задан. даёт alt без «\\» (Ревизия 2, п. 2)."""
    _check_brace(_img(), corpus, tmp_path)


def test_inv_2_detector_class_backslash_brace_round1_red(corpus, tmp_path):
    """INV-2 детектор на коде круга 1 (8e10056^): класс «\\{» краснеет."""
    with pytest.raises(AssertionError) as e:
        _check_brace(_round1_module(tmp_path), corpus, tmp_path)
    print("круг 1 красный:", str(e.value)[:200])


def test_inv_2_detector_class_greater_than(corpus, tmp_path):
    """INV-2 детектор, класс «>»: $P(> 0) = 0.98$ даёт «P(больше 0) = 0.98» (Ревизия 2, п. 3)."""
    _check_gt(_img(), corpus, tmp_path)


def test_inv_2_detector_class_greater_than_round1_red(corpus, tmp_path):
    """INV-2 детектор на коде круга 1: класс «>» краснеет."""
    with pytest.raises(AssertionError) as e:
        _check_gt(_round1_module(tmp_path), corpus, tmp_path)
    print("круг 1 красный:", str(e.value)[:200])


def test_inv_3_detector_class_delimiter(corpus, tmp_path):
    """INV-3 детектор, класс «разделитель»: абзац «___» -> alt «Рисунок: » + заголовок (Ревизия 2, п. 1)."""
    _check_delim(_img(), corpus, tmp_path)


def test_inv_3_detector_class_delimiter_round1_red(corpus, tmp_path):
    """INV-3 детектор на коде круга 1: класс «разделитель» краснеет (alt «_»)."""
    with pytest.raises(AssertionError) as e:
        _check_delim(_round1_module(tmp_path), corpus, tmp_path)
    print("круг 1 красный:", str(e.value)[:200])


def test_inv_2_3_round1_corpus_red(corpus, tmp_path):
    """INV-2/INV-3 на корпусе: код круга 1 даёт проблемы по формату и по источнику (все три класса вместе)."""
    r1 = _round1_module(tmp_path)
    p2 = sum(len(inv2_problems(r1.figure_alts, cells)) for _, cells in corpus)
    p3 = sum(len(inv3_problems(r1.figure_alts, cells)) for _, cells in corpus)
    print(f"круг 1: проблем INV-2 = {p2}, INV-3 = {p3}")
    assert p2 > 0 and p3 > 0


def test_inv_3_mutant_delimiter_class_removed_in_head(corpus, tmp_path):
    """INV-3 мутант на HEAD: снято и правило разделителя, и правило «≥ 3 букв» (п. 4) -> класс краснеет.

    Одно снятие правила разделителя эквивалентно коду: «≥ 3 букв» (п. 4) сам откатывает абзац из разделителя
    на заголовок. Это проверено здесь же: выход мутанта с одним снятым разделителем совпадает с HEAD на корпусе.
    """
    src_only_delim = _mutant(tmp_path, r"or re.fullmatch(r'\s*([-_*])\1{2,}\s*', para)", "or False", "m_delim1")
    same = all(src_only_delim.figure_alts(cells) == _img().figure_alts(cells) for _, cells in corpus)
    print(f"снято только разделитель: выход на корпусе совпадает с HEAD = {same} (правило 4 перекрывает)")
    mut = _mutant_many(tmp_path, [(r"or re.fullmatch(r'\s*([-_*])\1{2,}\s*', para)", "or False"),
                                  ("if len(re.findall(r'[A-Za-zА-Яа-яЁё]', first)) < 3:", "if False:")], "m_delim2")
    with pytest.raises(AssertionError) as e:
        _check_delim(mut, corpus, tmp_path)
    print("мутант поймал:", str(e.value)[:200])


def test_inv_2_mutant_gt_replacement_removed_in_head(corpus, tmp_path):
    """INV-2 мутант на HEAD: замена «>» на «больше» снята -> проверка краснеет."""
    mut = _mutant(tmp_path, ".replace('>', 'больше')", "", "m_gt")
    with pytest.raises(AssertionError) as e:
        _check_gt(mut, corpus, tmp_path)
    print("мутант поймал:", str(e.value)[:200])
