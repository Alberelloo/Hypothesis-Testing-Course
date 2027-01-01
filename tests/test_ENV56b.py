"""ENV-56b: экспорт и стенд под каталожные пути, README читки без паспорта (спека specs/ENV-56.md §B–C, ENV-170/171).

Инварианты:
- ENV-170: 17 путей `lectures/<NN. <имя папки исходника>>` (NN = id) и 7 `practices/<17+N>. <имя без «ПN. »>`;
  на диске папки с теми же именами; `hours` у лекций и практик — из канона PLAN.md (ENV-60-fix), кратно 1.5 и равно
  `hours_canon.HOURS`; у разминок ключа `hours` нет; `verify` красный на старом пути (`lectures/01`,
  `practices/П1`), номере не по id (`practices/19. …` при `id = П1`), пустом имени, запрещённом символе,
  имени длиннее 120, неверных часах;
- ENV-171: ни один README.md экспорта (корень, `lectures/README.md`, `practices/README.md`, 24 README занятий)
  не содержит строк `> **Курс:**` и подстрок `**Мини-блок:**`, `**Статус:**`; снимок = источник минус ровно
  строка паспорта; паспорт, дописанный в снимок, — verify красный; в манифесте «Лектория» часы каждого занятия
  = `hours_canon.HOURS`; страницы стенда `--source repo` — без паспорта, Mermaid заменён абзацем-подсказкой о таблицах;
- `_parse_blocks` в режиме repo читает «Список материалов» снимка README курса и даёт блоки PLAN.md
  (id, слаги, порядок); `_strip_passport`, `_reader_links`, `_path_problem` — чистые функции, проверены отдельно.

Экспорт — из неглубокого клона HEAD в Docker-окружении (как в test_ENV34e.py: на хосте с другой версией Python
экспорт останавливается на сверке хешей ревью). Сборка `--source repo` — кодом рабочего дерева (как в test_ENV34e_b).
"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from practice_kit import export as X  # noqa: E402
import hours_canon as hc  # noqa: E402

COURSE = "1. Дизайн и анализ экспериментов"
LECTURE_IDS = [f"{n:02d}" for n in range(1, 18)]
PRACTICE_IDS = [f"П{n}" for n in range(1, 8)]
PASSPORT = "> **Курс:**"


def _git(cwd, *args):
    proc = subprocess.run(["git", "-C", str(cwd), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                          capture_output=True, text=True, encoding="utf-8")
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


def _run(args, cwd, env=None):
    return subprocess.run([sys.executable, "-X", "utf8", *args], cwd=cwd, capture_output=True, text=True,
                          encoding="utf-8", env=env, timeout=900)


def _tree(out):
    return {p.relative_to(out).as_posix(): p.read_bytes() for p in sorted(out.rglob("*"))
            if p.is_file() and ".git" not in p.relative_to(out).parts}


def _dump(doc):
    return (json.dumps(doc, ensure_ascii=False, indent=1) + "\n").encode("utf-8")


def _env_build():
    spec = importlib.util.spec_from_file_location("env_build_under_test", str(ROOT / "env" / "build.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _source_folder(lid):
    """Имя папки исходника по id занятия («01», «П1»)."""
    return next(p.name for p in (ROOT / COURSE).iterdir() if p.is_dir() and p.name.startswith(lid + ". "))


def _catalog_path(lid):
    """Ожидаемый каталожный путь: лекция — имя папки исходника; практика — `17+N. <имя без «ПN. ">`."""
    name = _source_folder(lid)
    return f"lectures/{name}" if lid[0].isdigit() else f"practices/{17 + int(lid[1:]):02d}. {name[4:]}"


def _with_manifest(tree, change):
    """Копия дерева экспорта с изменённым export.json (без диска)."""
    doc = json.loads(tree["export.json"])
    change(doc)
    return dict(tree, **{"export.json": _dump(doc)})


@pytest.fixture(scope="module")
def exported(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("env56b")
    src = tmp / "src"
    proc = subprocess.run(["git", "clone", "--quiet", "--depth", "1", ROOT.as_uri(), str(src)],
                          capture_output=True, text=True, encoding="utf-8")
    assert proc.returncode == 0, proc.stderr
    out = tmp / "reader"
    proc = _run(["-m", "practice_kit", "export", "--out", str(out)], cwd=src)
    assert proc.returncode == 0, proc.stderr
    return {"src": src, "out": out, "tree": _tree(out),
            "doc": json.loads((out / "export.json").read_text(encoding="utf-8"))}


@pytest.fixture(scope="module")
def built(exported, tmp_path_factory):
    out = tmp_path_factory.mktemp("env56b_site") / "site_build"
    env = dict(os.environ, SITE_BUILD_DIR=str(out))
    env.pop("COURSE_READER_DIR", None)
    proc = _run([str(ROOT / "site" / "build_site.py"), "--source", "repo", "--reader", str(exported["out"])],
                cwd=ROOT, env=env)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return {"out": out, "proc": proc}


# ---------------------------------------------------------------- ENV-170: каталожные пути и часы
def test_env170_paths_numbered_and_titled(exported):
    doc, tree, out = exported["doc"], exported["tree"], exported["out"]
    items = {i["id"]: i for i in doc["items"]}
    assert list(items) == LECTURE_IDS + PRACTICE_IDS + [i["id"] for i in doc["items"] if i["kind"] == "bank"]
    for lid in LECTURE_IDS + PRACTICE_IDS:
        item = items[lid]
        assert item["path"] == _catalog_path(lid)                                     # имя = папка исходника после префикса
        name = item["path"].split("/", 1)[1]
        assert re.fullmatch(r"[^/\\]+", name) and not X.NAME_BAD_RX.search(name)       # имя папки — без запрещённых
        assert len(name) <= X.NAME_MAX
        assert (out / item["path"]).is_dir() and (out / item["path"] / "README.md").is_file()
        assert f"{item['path']}/README.md" in tree and f"{item['path']}/{'lecture' if lid[0].isdigit() else 'practice'}.ipynb" in tree
        assert item["hours"] == hc.HOURS[lid] and item["hours"] % 1.5 == 0            # из PLAN.md = канон
        assert X._catalog_number(lid) == item["path"].split("/", 1)[1][:2]
    assert all("hours" not in i for i in doc["items"] if i["kind"] == "bank")           # разминка — не занятие
    assert sorted(p.name for p in (out / "lectures").iterdir() if p.is_dir()) == sorted(_catalog_path(l)[9:] for l in LECTURE_IDS)
    assert sorted(p.name for p in (out / "practices").iterdir() if p.is_dir()) == sorted(_catalog_path(l)[10:] for l in PRACTICE_IDS)


@pytest.mark.parametrize("lid, path, reason", [
    ("01", "lectures/01", "по виду lecture"),
    ("П1", "practices/П1", "по виду practice"),
    ("П1", "practices/19. " + "x" * 40, "не соответствует id"),
    ("П1", "practices/18. ", "по виду practice"),               # пустое имя
    ("01", "lectures/01. a:b", "запрещённый символ"),
    ("01", "lectures/01. " + "x" * 121, "длиннее 120"),
    ("index", "bank/index", "по виду bank"),
])
def test_env170_path_rules(lid, path, reason):
    kind = "lecture" if lid[0].isdigit() else "practice" if lid.startswith("П") else "bank"
    assert reason in (X._path_problem(kind, lid, path) or ""), X._path_problem(kind, lid, path)
    assert X._path_problem("lecture", "01", _catalog_path("01")) is None
    assert X._path_problem("practice", "П1", _catalog_path("П1")) is None


@pytest.mark.parametrize("case, change, reason", [
    ("old_lecture_path", lambda d: d["items"][0].__setitem__("path", "lectures/01"), "по виду lecture"),
    ("old_practice_path", lambda d: d["items"][17].__setitem__("path", "practices/П1"), "по виду practice"),
    ("number_not_id", lambda d: d["items"][17].__setitem__("path", _catalog_path("П2")),
     "не соответствует id 'П1'"),
    ("empty_name", lambda d: d["items"][17].__setitem__("path", "practices/18. "), "по виду practice"),
    ("bad_char", lambda d: d["items"][0].__setitem__("path", "lectures/01. a:b"), "запрещённый символ"),
    ("too_long", lambda d: d["items"][0].__setitem__("path", "lectures/01. " + "x" * 121), "длиннее 120"),
    ("hours_zero", lambda d: d["items"][0].__setitem__("hours", 0), "число ≥ 1"),
    ("hours_text", lambda d: d["items"][0].__setitem__("hours", "1.5"), "число ≥ 1"),
    ("hours_missing", lambda d: d["items"][0].pop("hours"), "ожидались ['kind', 'id', 'version', 'hours'"),
    ("bank_with_hours", lambda d: d["items"][24].__setitem__("hours", 1.5), "ожидались ['kind', 'id', 'version', 'path', 'files']"),
    ("file_outside", lambda d: d["items"][0]["files"].append({"path": "README.md", "sha256": "0" * 64}),
     "вне 'lectures/"),
])
def test_env170_verify_detects(exported, case, change, reason):
    problems, _stats = X.verify_files(_with_manifest(exported["tree"], change))
    assert any(reason in r for _, r in problems), (case, problems)


# ---------------------------------------------------------------- ENV-171: паспорт исчезает из читки
def test_env171_no_passport_in_reader_readmes(exported, built):
    tree, doc = exported["tree"], exported["doc"]
    readmes = [rel for rel in tree if rel.endswith("/README.md") or rel == "README.md"]
    assert len(readmes) == 27                                                # корень + курс + практики + 24 занятия
    for rel in readmes:
        text = tree[rel].decode("utf-8")
        assert not any(line.startswith(PASSPORT) for line in text.split("\n")), rel
        assert "**Мини-блок:**" not in text and "**Статус:**" not in text, rel
    for rel in ("README.md", "lectures/README.md", "practices/README.md"):           # сгенерированные — без «Курса I»
        text = tree[rel].decode("utf-8")
        assert "Курс I" not in text and "курса I" not in text, rel
    assert "паспорт" not in tree["README.md"].decode("utf-8")
    for item in doc["items"]:
        if item["kind"] == "bank":
            continue
        source = (ROOT / COURSE / _source_folder(item["id"]) / "README.md").read_bytes()
        snap = tree[f"{item['path']}/README.md"]
        expected = X._strip_passport(source).decode("utf-8")
        if item["id"].startswith("П"):                                         # ENV-56c: «Данные» — под состав data/ сборки
            expected = X._practice_materials(expected, sorted(
                f["path"].rsplit("/", 1)[-1] for f in item["files"] if "/data/" in f["path"]))
        assert snap == expected.encode("utf-8"), item["id"]                   # снимок = источник минус паспорт
        # ENV-60: паспорта в README исходника нет — снимок лекции = источник байт в байт (у практики меняется
        # только строка «Данные», сверено выше); вернувшийся паспорт ловит детектор test_ENV60 и sha256-сверка ниже
        assert b"> **\xd0\x9a\xd1\x83\xd1\x80\xd1\x81:**" not in source and b"> **\xd0\x9a\xd1\x83\xd1\x80\xd1\x81:**" not in snap
        if item["id"][0] != "П":
            assert snap == source and source.count(b"\n") == snap.count(b"\n"), item["id"]
    # Паспорт, дописанный в снимок, — verify красный (sha256), CLI rc 1.
    problems, _stats = X.verify_files(dict(exported["tree"], **{
        f"{_catalog_path('01')}/README.md": tree[f"{_catalog_path('01')}/README.md"] + (PASSPORT + " x\n").encode()}))
    assert any("sha256 не совпал" in r for _, r in problems), problems
    # Часы «Лектория» = канон (из export.json, не из паспорта — его в снимке нет)
    manifest = json.loads((built["out"] / "env" / "manifest.json").read_text(encoding="utf-8"))
    for lesson in manifest["lessons"]:
        lid = lesson["id"].split(".", 1)[1]
        assert lesson["hours"] == hc.HOURS[lid], lesson["id"]
    # Страницы стенда без паспорта; карта — абзац-подсказка о таблицах (без ссылки на «Лекторий», ADR 0046)
    docs = built["out"] / "docs"
    for rel in ["index.md", "course-1/index.md"] + [f"course-1/{s}.ipynb" for s in
                                                     [f"l{n:02d}" for n in range(1, 18)] + [f"p{n}" for n in range(1, 8)]]:
        text = (docs / rel).read_text(encoding="utf-8")
        for mark in ("**Курс:**", "**Мини-блок:**", "**Время:**", "**Статус:**"):
            assert mark not in text, f"{rel}: {mark}"
    course = (docs / "course-1" / "index.md").read_text(encoding="utf-8")
    assert "```mermaid" not in course and "\nКарта прохождения по шести темам" in course \
        and "в таблицах «Лекции» и «Практики» ниже" in course
    assert "«Лекторий»" not in course and "env/index.html" not in course     # ENV-56c: бандл страницами не публикуется
    assert "(<" not in course and "](l01.ipynb)" in course and "](p1.ipynb)" in course
    assert "github.com/Alberelloo/Hypothesis-Testing-Course" not in course


def test_env171_stand_builds_from_reader(built):
    proc = built["proc"]
    assert "verify: OK" in proc.stdout and "lessons: 24" in proc.stdout
    assert "course page: mermaid blocks replaced: 1" in proc.stdout
    assert "env: lessons 24" in proc.stdout
    manifest = json.loads((built["out"] / "env" / "manifest.json").read_text(encoding="utf-8"))
    assert f"env: lessons 24, slides {sum(l['slides'] for l in manifest['lessons'])}" in proc.stdout
    assert len(manifest["lessons"]) == 24 and all(l.get("block") for l in manifest["lessons"])


# ---------------------------------------------------------------- блоки «Лектория» из README читки (§C)
def test_env56b_parse_blocks_reader_equals_plan(exported):
    B = _env_build()
    from_plan = B._parse_blocks(ROOT / "PLAN.md")
    from_reader = B._parse_blocks(exported["out"] / "lectures" / "README.md", reader=True)
    assert [(b["id"], b["slugs"]) for b in from_reader] == [(b["id"], b["slugs"]) for b in from_plan]
    assert [b["id"] for b in from_reader] == [f"M{k}" for k in range(1, 7)]
    assert all(b["title"] == b["short"] and b["title"] for b in from_reader)
    assert len({s for b in from_reader for s in b["slugs"]}) == 24
    # Режим source не изменился: PLAN.md — по-прежнему токены «01 → 02» и MODULE_SHORT
    assert [b["short"] for b in from_plan] == list(B.MODULE_SHORT.values())


def test_env56b_reader_links_and_strip_passport():
    names = {"П1. ЦПТ": "18. ЦПТ", "П2. Чек": "19. Чек"}
    src = ("| П1 | [П1. ЦПТ](<П1. ЦПТ/>) | база | 01 | 1.5 |\n"
           "| 10 | [10. Futility](<10. Futility/>) | база | 01 | 1.5 |\n"
           '        click nP2 "П2. Чек" href "П2. Чек/"\n'
           "Разминки: [банк](bank/index.md) и [файл](<bank/02-p2-power.md>).\n")
    out = X._reader_links(src, names)
    assert out.split("\n") == [
        "| П1 | [18. ЦПТ](<../practices/18. ЦПТ/>) | база | 01 | 1.5 |",
        "| 10 | [10. Futility](<10. Futility/>) | база | 01 | 1.5 |",                  # лекции не трогаются
        '        click nP2 "19. Чек" href "../practices/19. Чек/"',
        "Разминки: [банк](../bank/index.md) и [файл](<../bank/02-p2-power.md>).", ""]
    assert X._reader_links(src, {}) == src.replace("](bank/index.md)", "](../bank/index.md)").replace("(<bank/", "(<../bank/")
    text = ("# 01. X\n\n> **Курс:** a\n> **Курс:** b\n\n## Обзор\n").encode("utf-8")
    assert X._strip_passport(text) == "# 01. X\n\n\n## Обзор\n".encode("utf-8")           # ровно строки паспорта
    assert X._strip_passport(b"# 01. X\r\n> **\xd0\x9a\xd1\x83\xd1\x80\xd1\x81:** a\r\n\r\n## \xd0\x9e\r\n") == \
        b"# 01. X\r\n\r\n## \xd0\x9e\r\n"
    plain = "# 01. X\n\n## Обзор\n".encode("utf-8")
    assert X._strip_passport(plain) == plain
    plan = ("| I.01 | Блок | Тема | внутри | 3 | ✅ |\n"
            "| I.П1 | Тема | внутри | 1.5 | I.01, I.П2 | — | ✅ |\n"
            "| II.01 | другой курс | x | y | 9 | ✅ |\n")
    got = X._plan_lessons(plan)                                           # ENV-60-fix: канон — PLAN.md, паспорт README не читается
    assert got == {"01": (3, []), "П1": (1.5, ["01", "П2"])}               # только строки Курса I `| I.<id> |`
    assert X._plan_item(got, "01") == (3, []) and X._plan_item(got, "П1") == (1.5, ["01", "П2"])
    with pytest.raises(X.ExportError, match=r"I\.02 \|"):
        X._plan_item(got, "02")                                           # строки нет — часы неизвестны
    with pytest.raises(X.ExportError, match="Время"):
        X._plan_lessons("| I.01 | Блок | Тема | внутри | — | ✅ |\n")
    with pytest.raises(X.ExportError, match="1.5"):
        X._plan_lessons("| I.01 | Блок | Тема | внутри | 2 | ✅ |\n")
    assert X._folder_name("П1", "П1. ЦПТ. Дельта") == "18. ЦПТ. Дельта"
    assert X._folder_name("01", "01. Статистика") == "01. Статистика"
    for bad in ("П1.ЦПТ", "П1. ", "01", "П2. a/b"):
        with pytest.raises(X.ExportError):
            X._folder_name("П2", bad)
