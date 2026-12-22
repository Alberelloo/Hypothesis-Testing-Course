"""ENV-34e-a: экспорт репозитория читки и verify (спека specs/ENV-34e.md §A–B, §E; формат — specs/ENV-34.md §E, E1–E6).
Каталожные пути, `hours`, README читки без паспорта — ENV-56b (спека specs/ENV-56.md §B).

Экспорт отказывает на изменённом дереве (E6: экспорт воспроизводим по `source.commit`), поэтому fixture делает
неглубокий клон HEAD репозитория и запускает `python -m practice_kit export` в клоне: заодно проверяется E6
(чистый клон `source.commit` даёт экспорт). Один экспорт — семь детерминированных сборок, поэтому fixture
модульная; второй экспорт из второго клона (ENV-160) — медленный тест.

Инварианты: ENV-159 схема course-export/2 (закрытые ключи, порядок, типы, каталожные пути POSIX, `hours` из
PLAN.md = hours_canon, ENV-60-fix); ENV-160 воспроизводимость двух экспортов байт в байт, включая export.json (slow);
ENV-161 verify зелёный на экспорте и красный на подмене, лишнем и пропавшем файле, пустом reviewer, абсолютном
пути, дате, Publish-коммите, старом пути, номере не по id, неверных часах; ENV-162 в экспорте нет истины
и внутренностей (E5); ENV-164 состав полон и совпадает со снимками источника (README занятий — без паспорта,
README курса — со ссылками практик по каталожным номерам, practices/README.md и README читки — по шаблону).
"""
import hashlib
import json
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
HEX64 = re.compile(r"^[0-9a-f]{64}$")
LECTURE_IDS = [f"{n:02d}" for n in range(1, 18)]
PRACTICE_IDS = [f"П{n}" for n in range(1, 8)]
FOLDER_NAMES = {p.name[:2] if p.name[0].isdigit() else p.name[:2]: p.name            # «01»/«П1» → имя папки
                for p in (ROOT / COURSE).iterdir() if p.is_dir() and X.LESSON_RX.match(p.name)}


def _lp(lid):
    """Каталожный путь лекции в читке: имя папки исходника (номер лекции совпадает с каталожным)."""
    return f"lectures/{FOLDER_NAMES[lid]}"


def _pp(n):
    """Каталожный путь практики в читке: `practices/<17+N>. <имя папки исходника без «ПN. »>`."""
    return f"practices/{17 + n:02d}. {FOLDER_NAMES[f'П{n}'][4:]}"


def _git(cwd, *args):
    proc = subprocess.run(["git", "-C", str(cwd), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                          capture_output=True, text=True, encoding="utf-8")
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


def _run(args, cwd):
    """`python -X utf8 -m practice_kit <args>` в каталоге `cwd` (cwd — корень клона)."""
    return subprocess.run([sys.executable, "-X", "utf8", "-m", "practice_kit", *args], cwd=cwd, capture_output=True,
                          text=True, encoding="utf-8")


def _clone(source, dest):
    """Неглубокий клон HEAD = чистое дерево `source.commit` (E6)."""
    proc = subprocess.run(["git", "clone", "--quiet", "--depth", "1", source.as_uri(), str(dest)],
                          capture_output=True, text=True, encoding="utf-8")
    assert proc.returncode == 0, proc.stderr
    return dest


def _tree(out):
    return {p.relative_to(out).as_posix(): p.read_bytes() for p in sorted(out.rglob("*"))
            if p.is_file() and ".git" not in p.relative_to(out).parts}


def _dump(doc):
    return (json.dumps(doc, ensure_ascii=False, indent=1) + "\n").encode("utf-8")


@pytest.fixture(scope="module")
def exported(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("env34e")
    src = _clone(ROOT, tmp / "src")
    out = tmp / "reader"
    proc = _run(["export", "--out", str(out)], cwd=src)
    assert proc.returncode == 0, proc.stderr
    return {"src": src, "out": out, "stderr": proc.stderr, "tree": _tree(out),
            "doc": json.loads((out / "export.json").read_text(encoding="utf-8"))}


# ---------------------------------------------------------------- ENV-159: схема course-export/2
def test_env159_export_schema(exported):
    doc, raw = exported["doc"], (exported["out"] / "export.json").read_bytes()
    assert raw == _dump(doc) and raw.endswith(b"\n") and b"\r" not in raw     # indent=1, ensure_ascii=False, LF
    assert list(doc) == ["schema", "source", "docs", "items"] and doc["schema"] == "course-export/2"
    assert list(doc["source"]) == ["repo", "commit", "kit_sha256"]
    assert re.fullmatch(r"[0-9a-f]{40}", doc["source"]["commit"])
    assert doc["source"]["commit"] == _git(exported["src"], "rev-parse", "HEAD").strip()   # HEAD дерева экспорта
    assert HEX64.fullmatch(doc["source"]["kit_sha256"])
    assert [d["path"] for d in doc["docs"]] == ["README.md", "lectures/README.md", "practices/README.md"]
    assert all(list(d) == ["path", "sha256"] and HEX64.fullmatch(d["sha256"]) for d in doc["docs"])
    items = doc["items"]
    assert [i["kind"] for i in items] == ["lecture"] * 17 + ["practice"] * 7 + ["bank"] * 9
    assert [i["id"] for i in items[:17]] == LECTURE_IDS
    assert [i["id"] for i in items[17:24]] == PRACTICE_IDS
    for item in items:
        kind = item["kind"]
        keys = (["kind", "id", "version", "path", "files"] if kind == "bank"             # разминка — без часов
                else ["kind", "id", "version", "hours", "path", "files"] + (["practice"] if kind == "practice" else []))
        assert list(item) == keys
        expected = {"lecture": _lp, "practice": lambda lid: _pp(int(lid[1:])), "bank": lambda lid: f"bank/{lid}.md"}[kind]
        assert item["path"] == expected(item["id"]) and item["files"]
        if kind != "bank":                                                    # часы — из PLAN.md = канон, кратно 1.5
            assert item["hours"] == hc.HOURS[item["id"]] and item["hours"] % 1.5 == 0
        assert [f["path"] for f in item["files"]] == sorted(f["path"] for f in item["files"])
        for entry in item["files"]:
            assert list(entry) == ["path", "sha256"] and HEX64.fullmatch(entry["sha256"])
            assert entry["path"] == item["path"] or entry["path"].startswith(item["path"] + "/")
            assert "\\" not in entry["path"]
        if kind == "practice":
            practice = item["practice"]
            assert list(practice) == ["skeleton", "case", "dgp", "seed", "llm", "review"]
            assert practice["case"]["id"].startswith(f"p{item['id'][1]}-") and practice["case"]["version"] == 1
            assert isinstance(practice["seed"], int) and not isinstance(practice["seed"], bool)
            assert practice["review"]["reviewer"].strip()
            assert practice["llm"] is None or list(practice["llm"]) == ["model", "prompt_sha256"]
    assert len({i["id"] for i in items}) == len(items)
    X._walk_strings(doc, "export.json", lambda path, reason: pytest.fail(f"{path}: {reason}"))   # E5, пути, даты
    problems, _stats = X.verify_files(exported["tree"])
    assert problems == []


# ---------------------------------------------------------------- ENV-160: воспроизводимость (slow)
@pytest.mark.slow
def test_env160_export_is_reproducible(tmp_path):
    outs, source = [], ROOT
    for name in ("a", "b"):
        src = _clone(source, tmp_path / name / "src")        # второй клон — из первого: тот же коммит,
        source = src                                         # даже если в репозитории параллельно коммитят
        out = tmp_path / name / "reader"
        proc = _run(["export", "--out", str(out)], cwd=src)
        assert proc.returncode == 0, proc.stderr
        outs.append(out)
    a, b = (_tree(out) for out in outs)
    assert a == b
    assert json.loads(a["export.json"])["source"]["commit"] == json.loads(b["export.json"])["source"]["commit"]
    assert json.loads(a["export.json"])["source"]["commit"] == _git(outs[0].parent / "src", "rev-parse", "HEAD").strip()


# ---------------------------------------------------------------- ENV-161: verify
def test_env161_verify_ok_and_publish_commit(exported, tmp_path):
    copy = tmp_path / "copy"
    shutil.copytree(exported["out"], copy)
    errors, _stats = X.verify(copy)                                        # без ошибок
    assert errors == []
    proc = _run(["verify", str(copy)], cwd=exported["src"])
    assert proc.returncode == 0 and proc.stdout.startswith("OK "), proc.stderr
    assert "без .git" in proc.stdout
    commit = exported["doc"]["source"]["commit"]
    _git(copy, "init", "-q")
    _git(copy, "add", "-A")
    _git(copy, "commit", "-q", "-m", f"Publish {commit}")
    proc = _run(["verify", str(copy)], cwd=exported["src"])
    assert proc.returncode == 0 and "Publish совпал" in proc.stdout, proc.stderr
    _git(copy, "commit", "-q", "--amend", "-m", "Publish " + "0" * 40)   # чужой коммит источника
    proc = _run(["verify", str(copy)], cwd=exported["src"])
    assert proc.returncode == 1 and "Publish" in proc.stderr and proc.stdout == ""


def _edit_manifest(change):
    def apply(out):
        path, orig = out / "export.json", (out / "export.json").read_bytes()
        doc = json.loads(orig)
        change(doc)
        path.write_bytes(_dump(doc))
        return lambda: path.write_bytes(orig)
    return apply


def _edit_file(rel, data):
    def apply(out):
        path, orig = out / rel, (out / rel).read_bytes()
        path.write_bytes(orig + data)
        return lambda: path.write_bytes(orig)
    return apply


def _add_file(rel, text="x"):
    def apply(out):
        path = out / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return lambda: path.unlink()
    return apply


def _remove_file(rel):
    def apply(out):
        path, orig = out / rel, (out / rel).read_bytes()
        path.unlink()
        return lambda: path.write_bytes(orig)
    return apply


def _practice(doc):
    return doc["items"][17]["practice"]


CASES = [
    ("modified", _edit_file(f"{_lp('01')}/lecture.ipynb", b"\n"), "sha256 не совпал"),
    ("extra", _add_file(f"{_pp(2)}/notes.txt"), "лишний файл"),
    ("missing", _remove_file("bank/index.md"), "отсутствует"),
    ("truth", _add_file(f"{_pp(2)}/data/truth.json", '{"a": 1}'), "истина"),
    ("code", _add_file(f"{_lp('10')}/figures/make_figures.py"), "код"),
    ("numbers", _add_file(f"{_lp('01')}/figures/numbers.md"), "numbers"),
    ("extra_doc", _add_file("lectures/extra.md"), "лишний файл"),
    ("sha_in_manifest", _edit_manifest(lambda d: d["items"][0]["files"][0].__setitem__("sha256", "0" * 64)),
     "sha256 не совпал"),
    ("reviewer_empty", _edit_manifest(lambda d: _practice(d)["review"].__setitem__("reviewer", "  ")), "reviewer пуст"),
    ("reviewer_missing", _edit_manifest(lambda d: _practice(d)["review"].clear()), "ожидались ['reviewer']"),
    ("abs_path", _edit_manifest(lambda d: _practice(d)["review"].__setitem__("reviewer", "C:\\Users\\x\\repo")),
     "абсолютный путь"),
    ("date", _edit_manifest(lambda d: _practice(d)["review"].__setitem__("reviewer", "смотрено 2026-12-16 10:00")),
     "дата или время"),
    ("forbidden_key", _edit_manifest(lambda d: _practice(d).__setitem__("seed_search", {})), "запрещённый ключ"),
    ("schema", _edit_manifest(lambda d: d.__setitem__("schema", "course-export/1")), "schema = 'course-export/1'"),
    ("seed_list", _edit_manifest(lambda d: _practice(d).__setitem__("seed", [1, 2])), "seed — одно целое"),
    ("path_kind", _edit_manifest(lambda d: d["items"][0].__setitem__("path", "lectures/01x")), "по виду lecture"),
    ("path_old", _edit_manifest(lambda d: d["items"][17].__setitem__("path", "practices/П1")), "по виду practice"),
    ("path_number", _edit_manifest(lambda d: d["items"][17].__setitem__("path", _pp(2))),
     "каталожный номер '19' не соответствует id 'П1'"),
    ("path_bad_char", _edit_manifest(lambda d: d["items"][0].__setitem__("path", "lectures/01. a:b")),
     "запрещённый символ"),
    ("path_long", _edit_manifest(lambda d: d["items"][0].__setitem__("path", "lectures/01. " + "x" * 121)),
     "длиннее 120"),
    ("hours_zero", _edit_manifest(lambda d: d["items"][0].__setitem__("hours", 0)), "число ≥ 1"),
    ("hours_text", _edit_manifest(lambda d: d["items"][0].__setitem__("hours", "1.5")), "число ≥ 1"),
    ("hours_missing", _edit_manifest(lambda d: d["items"][0].pop("hours")),
     "ожидались ['kind', 'id', 'version', 'hours', 'path', 'files']"),
    ("dup_id", _edit_manifest(lambda d: d["items"][1].__setitem__("id", d["items"][0]["id"])), "повторяется"),
]


@pytest.mark.parametrize("name,apply,expected", CASES, ids=[c[0] for c in CASES])
def test_env161_verify_detects(name, apply, expected, exported):
    out = exported["out"]
    undo = apply(out)
    try:
        errors, _stats = X.verify(out)
        reasons = "\n".join(f"{p}: {r}" for p, r in errors)
        assert expected in reasons, reasons
        proc = _run(["verify", str(out)], cwd=exported["src"])
        assert proc.returncode == 1 and proc.stdout == "", proc.stdout
        assert any(line.startswith("ОШИБКА ") for line in proc.stderr.splitlines()), proc.stderr
    finally:
        undo()


def test_env161_verify_refuses_non_export(exported, tmp_path):
    errors, _stats = X.verify(tmp_path)
    assert errors and "export.json" in errors[0][1]
    assert _run(["verify", str(tmp_path / "nope")], cwd=exported["src"]).returncode == 1


# ---------------------------------------------------------------- ENV-162: нет истины и внутренностей (E5)
def test_env162_no_truth_or_internals(exported):
    tree, doc, text = exported["tree"], exported["doc"], (exported["out"] / "export.json").read_text("utf-8")
    for rel in tree:
        assert X.forbidden_reason(rel) is None, rel
        assert rel.split("/")[0] in X.TOP_ENTRIES
    assert not [rel for rel in tree if rel.endswith((".py", ".pyc", ".key", "numbers.md", "report.md", "rubrics.md"))]
    assert not [rel for rel in tree if "truth" in rel.lower() or "closed" in rel or "student" in rel.split("/")]
    manifests = [rel for rel in tree if rel.endswith("manifest.json")]
    assert manifests and all("/figures/" in rel for rel in manifests)       # манифесты — только фигур
    for key in ("seed_search", "seed_stability", "variants", "closed", "truth"):
        assert key not in text, key
    for item in doc["items"]:
        if item["kind"] == "practice":
            notebook = exported["tree"][f"{item['path']}/practice.ipynb"].decode("utf-8")
            assert "seed_search" not in notebook and "seed_stability" not in notebook
            assert hashlib.sha256(exported["tree"][f"{item['path']}/practice.ipynb"]).hexdigest() == \
                json.loads((ROOT / "practice-kit/reviews" / f"{item['practice']['case']['id']}@1.json")
                           .read_text("utf-8"))["notebook_sha256"]                # сборка = записанное ревью


# ---------------------------------------------------------------- ENV-164: состав
def test_env164_composition_matches_source(exported):
    src, out, doc, tree = exported["src"], exported["out"], exported["doc"], exported["tree"]
    tracked = {p for p in _git(src, "ls-files", "-z", "--", COURSE).split("\0") if p}
    by_path = {i["path"]: {f["path"]: f["sha256"] for f in i["files"]} for i in doc["items"]}
    course = src / COURSE
    passport = X.PASSPORT_PREFIX.encode("utf-8")

    def snapshot_equals_source(rel, source_bytes):                            # снимок = источник; паспорт в исходнике нет (ENV-60)
        if rel.endswith("/README.md"):
            assert passport not in source_bytes and tree[rel] == X._strip_passport(source_bytes), rel
            assert tree[rel] == source_bytes, rel                             # _strip_passport — тождество: снимать нечего
        else:
            assert tree[rel] == source_bytes, rel

    for n in range(1, 18):
        lid = f"{n:02d}"
        folder = next(p for p in course.iterdir() if p.is_dir() and p.name.startswith(f"{lid}. "))
        base = folder.relative_to(src).as_posix()
        lp = _lp(lid)
        assert lp == f"lectures/{folder.name}"                                   # имя папки исходника, номер = id
        expected = {f"{lp}/{rel[len(base) + 1:]}" for rel in tracked
                    if rel.startswith(base + "/") and not X._lecture_excluded(rel[len(base) + 1:])}
        got = by_path[lp]
        assert expected <= set(got) and f"{lp}/lecture.ipynb" in got and f"{lp}/README.md" in got
        assert any(p.startswith(f"{lp}/figures/") for p in got)      # фигуры лекции — внутри item
        assert not any(p.endswith(".py") or "truth" in p for p in got)
        for rel in expected:                                                   # снимок = источник, байт в байт
            snapshot_equals_source(rel, (src / rel.replace(lp, base, 1)).read_bytes())
        fig = src / f"figures/l{lid}"
        for p in sorted(fig.rglob("*")):
            if p.is_file() and p.name not in X.FIGURES_INTERNAL and p.relative_to(src).as_posix() in tracked:
                assert got[f"{lp}/figures/{p.relative_to(fig).as_posix()}"] == hashlib.sha256(p.read_bytes()).hexdigest()
    for n in range(1, 8):
        lid = f"П{n}"
        folder = next(p for p in course.iterdir() if p.is_dir() and p.name.startswith(f"{lid}. "))
        pp = _pp(n)
        assert pp == f"practices/{17 + n:02d}. {folder.name[4:]}"                 # П1. X → 18. X
        got = by_path[pp]
        assert {f"{pp}/practice.ipynb", f"{pp}/README.md"} <= set(got)
        assert any(p.startswith(f"{pp}/data/") for p in got) and not any("truth" in p for p in got)
        assert not any("/figures/" in p for p in got)                           # практики — без фигур (ENV-55, ADR 0045)
        # README практики: снимок (паспорта в исходнике нет — ENV-60), строка «Данные» раздела «Материалы» — под
        # фактический состав data/ сборки (ENV-56c: ссылок на невыданные файлы в читке нет); остальное — байт в байт.
        data_names = sorted(p.rsplit("/", 1)[-1] for p in got if p.startswith(f"{pp}/data/"))
        source_readme = (folder / "README.md").read_bytes()
        expected_readme = X._practice_materials(X._strip_passport(source_readme).decode("utf-8"), data_names)
        assert tree[f"{pp}/README.md"] == expected_readme.encode("utf-8"), pp
        assert passport not in tree[f"{pp}/README.md"] and passport not in source_readme, pp
        assert X._strip_passport(source_readme) == source_readme, pp             # снимать нечего: паспорта нет (ENV-60)
        assert all(f"](data/{name})" in expected_readme for name in data_names), pp
    bank = [i for i in doc["items"] if i["kind"] == "bank"]
    assert len(bank) == 9 and bank[0]["id"] == "index" and bank[0]["path"] == "bank/index.md"
    assert {f["path"] for i in bank for f in i["files"]} == {f"bank/{p.rsplit('/', 1)[-1]}" for p in tracked
                                                            if p.startswith(f"{COURSE}/bank/") and p.endswith(".md")}
    # README курса: снимок с перезаписью ссылок практик по каталожным номерам и банка — на уровень выше (Решение 4)
    source_readme = (course / "README.md").read_bytes().decode("utf-8")
    snap = tree["lectures/README.md"].decode("utf-8")
    assert snap != source_readme and snap.count("\n") == source_readme.count("\n")    # те же строки, другие ссылки
    assert "П1. " not in snap and "(<П" not in snap and "](bank/" not in snap
    import test_ENV56 as env56
    _lec_pres, prac_pres = env56.presentation_tables()
    for n in range(1, 8):
        name = f"{17 + n:02d}. " + FOLDER_NAMES[f"П{n}"][4:]
        assert f"[{prac_pres[n - 1][1]}](<../practices/{name}/>)" in snap           # таблица «Практики» (README-PR)
        assert f'"{name}"]' in snap and f'href "../practices/{name}/"' in snap     # Mermaid
    assert snap.count("click ") == 24 and snap.count('href "../practices/') == 7
    assert "](../bank/index.md)" in snap
    for n in range(1, 18):                                                        # ссылки лекций — как в исходнике
        assert f"(<{FOLDER_NAMES[f'{n:02d}']}/>)" in snap
    # practices/README.md: H1, на каждую практику раздел с каталожным номером, ссылкой, опорами и временем
    practices = tree["practices/README.md"].decode("utf-8")
    assert practices.startswith("# Практики\n") and passport not in practices.encode()
    for n in range(1, 8):
        name = f"{17 + n:02d}. " + FOLDER_NAMES[f"П{n}"][4:]
        assert f"\n## {name}\n" in practices and f"[Открыть практику](<{name}/>)" in practices
        assert f"**Время:** {('%g' % hc.HOURS[f'П{n}'])} ч" in practices
    assert "### Отрабатывается" in practices and "Основывается на" in practices
    assert "](<../lectures/" + FOLDER_NAMES["01"] + "/>)" in practices            # опора П1 → 01 — ссылка на папку
    # README читки: шаблон без «курса I» и слова «паспорт»; ЦА и требования — по презентации; подробно по
    # занятиям — таблицами «Лекции»/«Практики» со стр. 2 презентации (README-PR), без прежней таблицы «Состав»
    readme = tree["README.md"].decode("utf-8")
    assert readme != source_readme and "export.json" in readme
    assert "паспорт" not in readme and "курса I" not in readme and "Курс I" not in readme
    assert "## Целевая аудитория" in readme and "## Что нужно заранее" in readme
    for phrase in ("начинающие аналитики и data scientists", "практикующие специалисты",
                   "мер тенденции, распределений и статистических критериев", "высшей математики",
                   "местами встречаются математические выводы через интегралы и другой аппарат"):
        assert phrase in readme, phrase
    assert "| № | Материал | Вид | Время |" not in readme and "## Состав" not in readme
    assert "### Лекции" in readme and "| № | Лекция | Цель и умения | Термины |" in readme
    assert "### Практики" in readme and "| № | Практика | Цель и умения | Термины |" in readme
    for item in doc["items"]:
        if item["kind"] == "bank":
            continue
        if item["kind"] == "lecture":
            assert f"| {item['id']} | [{item['path'].split('/', 1)[1]}](<{item['path']}/>) |" in readme, item["id"]
        else:
            n = int(item["id"][1:])
            assert f"| {n} | [{prac_pres[n - 1][1]}](<{item['path']}/>) |" in readme, item["id"]
    assert "Разминки: [банк закрытых вопросов](bank/index.md)" in readme and "## Происхождение" in readme
    assert "practices/README.md" in readme and "lectures/<NN. название>/" in readme
    assert not (out / "practice.ipynb").exists() and not (out / "site").exists()


# ---------------------------------------------------------------- границы команды
def test_cli_codes_and_dirty_guard(exported, tmp_path):
    src = exported["src"]
    assert _run([], cwd=src).returncode == 2                                   # без команды
    assert _run(["export"], cwd=src).returncode == 2                           # без --out
    assert _run(["verify"], cwd=src).returncode == 2                           # без каталога
    proc = _run(["export", "--out", str(src)], cwd=src)                        # непустой каталог
    assert proc.returncode == 1 and "не пуст" in proc.stderr
    target = src / "practice-kit/kit/export.py"
    orig = target.read_bytes()
    target.write_bytes(orig + b"\n")                                           # изменённый кит — не экспортируем
    try:
        proc = _run(["export", "--out", str(tmp_path / "never")], cwd=src)
        assert proc.returncode == 1 and "изменены" in proc.stderr, proc.stderr
        assert not (tmp_path / "never").exists()
    finally:
        target.write_bytes(orig)


def test_review_record_guard(tmp_path, monkeypatch):
    records = tmp_path / "reviews"
    records.mkdir()
    good = json.loads((ROOT / "practice-kit/reviews/p2-checkout-ecom@1.json").read_text("utf-8"))
    monkeypatch.setattr(X, "REVIEWS", records)
    (records / "p2-checkout-ecom@1.json").write_bytes(_dump(good))
    assert X._load_review("p2-checkout-ecom", 1)["reviewer"] == good["reviewer"]
    bad = dict(good, reviewer=" ")
    (records / "p2-checkout-ecom@1.json").write_bytes(_dump(bad))
    with pytest.raises(X.ExportError, match="reviewer пуст"):
        X._load_review("p2-checkout-ecom", 1)
    (records / "p2-checkout-ecom@1.json").write_bytes(_dump(dict(good, notebook_sha256="abc")))   # не hex
    with pytest.raises(X.ExportError, match="64 hex"):
        X._load_review("p2-checkout-ecom", 1)
    (records / "p2-checkout-ecom@1.json").unlink()
    with pytest.raises(X.ExportError, match="нет записи ревью"):
        X._load_review("p2-checkout-ecom", 1)
