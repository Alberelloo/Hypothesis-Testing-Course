"""Экспорт репозитория читки по `export.json` и его проверка (ENV-34e, разделы A–B, E; формат — ENV-34 §E, E1–E6).

    python -m practice_kit export --out <dir>     # собрать репозиторий читки (course-export/2) в пустой каталог
    python -m practice_kit verify <dir>           # проверить копию репозитория читки по export.json, без исходников

Что делает `export`. Вход — `practice-kit/export.toml` (course-export-config/1), каталог курса, `figures/` и кит
того же репозитория; отслеживаемые исходники, которые читает экспорт, должны быть без изменений (`git status`),
версия экспорта — `source.commit` (`git rev-parse HEAD`). Практики пересобираются детерминированно (`build`,
без сети и модели) во временный каталог; `review.reviewer` — из закоммиченной записи
`practice-kit/reviews/<case>@<version>.json` (practice-review/1), её `notebook_sha256` обязан совпасть с ноутбуком
сборки — иначе rc 1, комплект не экспортируется (предохранитель г). Снимки (занятия, банк, README курса, фигуры) —
только отслеживаемые файлы (`git ls-files`), поэтому экспорт из чистого клона того же коммита даёт те же байты
(E6). Всё собирается в памяти, проходит самопроверку (`verify` по дереву в памяти) и только потом пишется в `--out`.

Состав репозитория читки (ENV-56, каталожные пути): `README.md` (шаблон кита), `export.json`,
`lectures/README.md` (снимок README курса со ссылками практик по каталожным номерам — `_reader_links`),
`practices/README.md` (генерируется из PLAN.md и README исходника — `_practices_readme`),
`lectures/<NN. имя папки исходника>/` (снимок занятия без `*.py`, `truth*`, `data/manifest.json`, кэшей +
`figures/<slug>/**` внутри item), `practices/<17+N. имя>/` (`practice.ipynb` и `data/*` сборки без истины, README
занятия — **без фигур**: сборки кита не порождают графических выводов, результаты читаются по таблицам в выводах
ноутбука; `figures/p*` экспорт не читает; если в сборке появится графика — вывод `image/*` или импорт библиотеки
графиков — экспорт останавливается с rc 1, не теряя её молча (`_practice_media_guard`, ENV-55, ADR 0045); в stderr —
одна строка `ИНФО`), `bank/*.md`. Каталожный номер — идентификатор (П1 → 18, …, П7 → 24), а не порядок прохождения:
порядок — в карте `lectures/README.md`; `id` занятий не меняются (`01`…`17`, `П1`…`П7`). Снимок `README.md` занятия =
исходник минус строки, начинающиеся с `> **Курс:**` (`_strip_passport` — предохранитель: после ENV-60 паспорта в README
исходника нет и снимок = исходник байт в байт). Не входят: `practice-kit/**`, `site/**`,
`env/**`, `tests/**`, `reports/**`, `docs/**`, `PLAN.md`, `ai-track/**`, `figures/` корня, README курса в корне,
`figures/<slug>/numbers.md` (протокол сверки, ENV-162 запрещает `numbers.*`) и `run-outputs.json` (не в git).

`export.json` (course-export/2): `schema`, `source{repo, commit, kit_sha256}`, `docs[{path, sha256}]` (README.md,
lectures/README.md, practices/README.md), `items[{kind, id, version, hours, path, files[{path, sha256}], practice?}]`;
`hours` — время занятия из канона PLAN.md (колонка «Время» строки `| I.<id> |`, `_plan_lessons`; ENV-60-fix — паспорт
README убран, ENV-60), число, кратное 1.5 (у разминок ключа нет — это файл без строки в PLAN.md); `practice` только у
практик: `{skeleton{id, version, sha256}, case{id, version, sha256}, dgp{id, sha256}, seed,
llm{model, prompt_sha256}|null, review{reviewer}}` из манифеста сборки. Пути — POSIX от корня репозитория читки;
`source.repo` — репозиторий читки (`reader_repo` конфига: стенд переписывает ссылки на него), `source.commit` —
HEAD источника, `kit_sha256` — sha256 конкатенации `<путь>\\n<sha256>\\n` всех отслеживаемых файлов
`practice-kit/**` (без `out/`, `__pycache__`, `*.pyc`) в порядке путей. Порядок items: лекции по номеру, практики
по номеру, банк (`index` первым, далее по имени). Ключи и массивы — в фиксированном порядке, `ensure_ascii=False`,
`indent=1`, LF, финальный перевод строки; времени и абсолютных путей нет.

Что делает `verify`. Читает только `<dir>` (и `.git`, если есть), кит не импортирует и `build` не загружает:
схема (закрытые множества ключей и порядок, типы), уникальность `id`, `path` по виду, `sha256` каждого файла из
`docs`/`items`, обратная сверка (лишний и пропавший файл — ошибка), `source.commit` в сообщении последнего
коммита `Publish <commit>` при наличии `.git`, `review.reviewer` непуст, `seed` — целое, хеши 64 hex, запрещённые
пути (истина, закрытые варианты, `*.py`, `student/`, `numbers.*`, `report.md`, `manifest.json` вне `figures/`,
`practice-kit/`, `docs/decisions/`, `reports/`) и ключи (`seed_search`, `seed_stability`, `variants`, `closed`,
`truth*`), абсолютные пути, `..`, обратная косая черта, даты и время.

Коды: 0 — успех; 1 — ошибка экспорта/проверки (каждая запись — путь и причина); 2 — неверное использование.
Только стандартная библиотека.
"""
import argparse
import ast
import contextlib
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # корень репозитория источника
KIT = ROOT / "practice-kit"
CONFIG = KIT / "export.toml"
REVIEWS = KIT / "reviews"
CONFIG_SCHEMA = "course-export-config/1"
EXPORT_SCHEMA = "course-export/2"
REVIEW_SCHEMA = "practice-review/1"
CONFIG_KEYS = ("schema", "course", "reader_repo", "practice")
PRACTICE_KEYS = ("lesson", "case", "version")
REVIEW_KEYS = ("schema", "case", "version", "reviewer", "notebook_sha256")
TOP_KEYS = ("schema", "source", "docs", "items")
SOURCE_KEYS = ("repo", "commit", "kit_sha256")
ENTRY_KEYS = ("path", "sha256")
# Ключи item: лекции и практики — с `hours` (из PLAN.md, ENV-60-fix); разминки — файл без строки в PLAN.md, без часов.
ITEM_KEYS = ("kind", "id", "version", "hours", "path", "files")
BANK_ITEM_KEYS = ("kind", "id", "version", "path", "files")
PRACTICE_ITEM_KEYS = ITEM_KEYS + ("practice",)
PRACTICE_E_KEYS = ("skeleton", "case", "dgp", "seed", "llm", "review")
ID_KEYS = ("id", "version", "sha256")
DGP_KEYS = ("id", "sha256")
LLM_KEYS = ("model", "prompt_sha256")
REVIEW_E_KEYS = ("reviewer",)
KINDS = ("lecture", "practice", "bank")
ID_RX = {"lecture": r"\d{2}", "practice": r"П\d", "bank": r"[^/\\]+"}
# Каталожные пути item (ENV-56): lectures/<NN. имя>, practices/<17+N. имя>, bank/<id>.md. Имя папки в читке — имя
# папки исходника с каталожным номером вместо префикса `01.`/`П1.` (П1. X → 18. X); NN — идентификатор, не порядок.
ITEM_PATH_RX = {
    "lecture": re.compile(r"^lectures/(0[1-9]|1[0-7])\. \S.+$"),
    "practice": re.compile(r"^practices/(1[89]|2[0-4])\. \S.+$"),
    "bank": re.compile(r"^bank/[^/\\]+\.md$"),
}
ITEM_PATH_EXAMPLE = {"lecture": "lectures/<NN>. <имя>", "practice": "practices/<18-24>. <имя>",
                     "bank": "bank/<id>.md"}
NAME_BAD_RX = re.compile(r'[/\\:*?"<>|]')
NAME_MAX = 120
PASSPORT_PREFIX = "> **Курс:**"              # паспорт занятия в читку не попадает (ENV-56); в исходнике с ENV-60 его нет
# Канон часов и опор занятий — PLAN.md, строки Курса I `| I.<NN> |` / `| I.ПN |` (ENV-60-fix: паспорт README убран, ENV-60).
# Лекция — 6 ячеек `[id, мини-блок, тема, что внутри, время, статус]` (время — 5-я); практика — 7 ячеек
# `[id, тема, что внутри, время, опоры (I.xx, …), данные, статус]` (время — 4-я, опоры — 5-я). Разминки строк не имеют.
PLAN_ROW_RX = re.compile(r"^\| I\.(П\d|\d{2}) \|")
PLAN_DEP_RX = re.compile(r"I\.(П\d|\d{2})")
PLAN_NUMBER_RX = re.compile(r"\d+(?:\.\d+)?")
TOP_ENTRIES = ("README.md", "export.json", "lectures", "practices", "bank")
LESSON_RX = re.compile(r"^(\d{2}|П\d)\. ")
REPO_RX = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
HEX40 = re.compile(r"^[0-9a-f]{40}$")
CACHE_DIRS = (".ipynb_checkpoints", "__pycache__")
FIGURES_INTERNAL = ("numbers.md", "run-outputs.json")   # протокол сверки и временные выводы прогона — не для читки
# Страж фигур практик (ENV-55, ENV-166): библиотеки графиков, импорт которых в коде сборки — ошибка экспорта.
# Список закрытый: новая строка — только с задачей (как FORBIDDEN в kit/enrich.py).
PLOT_LIBS = ("matplotlib", "mpl_toolkits", "seaborn", "plotly", "bokeh", "altair", "plotnine")
PLOT_MAGIC_RX = re.compile(r"^\s*%matplotlib\b", re.M)
IMPORT_RX = re.compile(r"^\s*(?:from\s+([\w.]+)\s+import\b|import\s+([\w.]+))", re.M)
FORBIDDEN_KEYS = re.compile(r"^(seed_search|seed_stability|variants|closed|truth.*)$")
ABS_PATH_RX = re.compile(r"[A-Za-z]:[\\/]|(?:^|/)(?:Users|home)/|^/")
DATE_RX = re.compile(r"\d{4}-\d{2}-\d{2}|T\d{2}:\d{2}|(?<!\d)\d{2}:\d{2}(?!\d)")


class ExportError(Exception):
    """Ошибка экспорта: текст — путь и причина (CLI печатает его и возвращает 1)."""


def _rel(path):
    try:
        return Path(path).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return Path(path).as_posix()


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def _is_number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _warn(message):
    print(f"ПРЕДУПРЕЖДЕНИЕ {message}", file=sys.stderr)


def _info(message):
    print(f"ИНФО {message}", file=sys.stderr)


# ---------------------------------------------------------------- git
def _tracked(paths, root=ROOT):
    """Отслеживаемые файлы под `paths` (POSIX от корня репозитория), по порядку путей."""
    proc = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--", *paths], capture_output=True)
    if proc.returncode != 0:
        raise ExportError(f"git ls-files {list(paths)}: {proc.stderr.decode('utf-8', 'replace').strip()}")
    return sorted(p for p in proc.stdout.decode("utf-8").split("\0") if p)


# ---------------------------------------------------------------- запрещённое в репозитории читки (E5, ENV-162)
def forbidden_reason(rel):
    """Причина, почему путь `rel` (POSIX от корня репозитория читки) запрещён, или None."""
    parts = rel.split("/")
    name = parts[-1]
    if "\\" in rel:
        return "обратная косая черта в пути"
    if ".." in parts or rel.startswith("/"):
        return "путь не относителен или содержит .."
    if parts[0] not in TOP_ENTRIES:
        return f"вне структуры репозитория читки (допустимы {', '.join(TOP_ENTRIES)})"
    if any(p in CACHE_DIRS for p in parts[:-1]):
        return "кэш (.ipynb_checkpoints, __pycache__)"
    if re.search(r"(^|/)truth([._-]|$)", rel) or name.startswith("truth"):
        return "истина (truth*)"
    if "closed" in name:
        return "закрытый вариант (*closed*)"
    if name.endswith((".py", ".pyc", ".key")):
        return "код, кэш или ключ (*.py, *.pyc, *.key)"
    if "student" in parts[:-1]:
        return "student/"
    if "practice-kit" in parts[:-1] or rel.startswith("docs/decisions/") or "reports" in parts[:-1]:
        return "внутренности (practice-kit/, docs/decisions/, reports/)"
    if name.startswith("numbers."):
        return "numbers.*"
    if name in ("report.md", "rubrics.md"):
        return f"{name} (отчёт или рубрики сборки)"
    if name == "manifest.json" and "figures" not in parts[:-1]:
        return "manifest.json вне figures/ (манифест сборки или данных)"
    return None


# ---------------------------------------------------------------- проверка текста манифеста
def _walk_strings(node, where, err):
    """Запрещённые ключи, абсолютные пути, `..`, `\\`, даты и время — во всех строках и ключах манифеста."""
    if isinstance(node, dict):
        for key, value in node.items():
            if FORBIDDEN_KEYS.match(key):
                err(f"{where}:{key}", "запрещённый ключ (ключи закрытых вариантов и истина, E5)")
            _walk_strings(value, f"{where}:{key}", err)
    elif isinstance(node, list):
        for i, value in enumerate(node):
            _walk_strings(value, f"{where}[{i}]", err)
    elif isinstance(node, str):
        if "\\" in node:
            err(where, "обратная косая черта в значении")
        if ABS_PATH_RX.search(node):
            err(where, f"абсолютный путь: {node!r}")
        if ".." in node.split("/"):
            err(where, f"'..' в пути: {node!r}")
        if DATE_RX.search(node):
            err(where, f"дата или время: {node!r}")


def _parse_manifest(text, where, err):
    """JSON → документ; ошибки текста и разбора — через `err`."""
    if not text.endswith("\n") or "\r" in text:
        err(where, "нет финального перевода строки или есть CR")
    try:
        doc = json.loads(text)
    except ValueError as exc:
        err(where, f"JSON не разбирается: {exc}")
        return None
    _walk_strings(doc, where, err)
    return doc


# ---------------------------------------------------------------- verify: схема course-export/2
def _keys(doc, keys, where, err):
    """Ключи ровно `keys` и в том же порядке (схема закрытая)."""
    if not isinstance(doc, dict):
        err(where, "ожидается объект")
        return False
    if list(doc.keys()) != list(keys):
        err(where, f"ключи {list(doc.keys())}: ожидались {list(keys)} в этом порядке")
        return False
    return True


def _entry_ok(entry, where, err):
    if not _keys(entry, ENTRY_KEYS, where, err):
        return False
    path, sha = entry["path"], entry["sha256"]
    ok = True
    if not isinstance(path, str) or not path or path.startswith("/") or "\\" in path:
        err(f"{where}:path", "путь — непустая относительная POSIX-строка")
        ok = False
    if not isinstance(sha, str) or not HEX64.fullmatch(sha):
        err(f"{where}:sha256", "sha256 — 64 hex")
        ok = False
    return ok


def _check_practice(pr, where, err):
    if not _keys(pr, PRACTICE_E_KEYS, where, err):
        return
    for name, keys in (("skeleton", ID_KEYS), ("case", ID_KEYS), ("dgp", DGP_KEYS)):
        part = pr[name]
        if not _keys(part, keys, f"{where}:{name}", err):
            continue
        if not isinstance(part["id"], str) or not part["id"]:
            err(f"{where}:{name}.id", "id — непустая строка")
        if "version" in keys and (not _is_int(part["version"]) or part["version"] < 1):
            err(f"{where}:{name}.version", "version — целое ≥ 1")
        if not isinstance(part["sha256"], str) or not HEX64.fullmatch(part["sha256"]):
            err(f"{where}:{name}.sha256", "sha256 — 64 hex")
    if not _is_int(pr["seed"]):
        err(f"{where}:seed", "seed — одно целое")
    llm = pr["llm"]
    if llm is not None and _keys(llm, LLM_KEYS, f"{where}:llm", err):
        if not isinstance(llm["model"], str) or not llm["model"].strip():
            err(f"{where}:llm.model", "model — непустая строка")
        if not isinstance(llm["model"], str) or not isinstance(llm["prompt_sha256"], str) or not HEX64.fullmatch(
                llm["prompt_sha256"]):
            err(f"{where}:llm.prompt_sha256", "prompt_sha256 — 64 hex")
    review = pr["review"]
    if _keys(review, REVIEW_E_KEYS, f"{where}:review", err) and (
            not isinstance(review["reviewer"], str) or not review["reviewer"].strip()):
        err(f"{where}:review.reviewer", "reviewer пуст — комплект без ревью не экспортируется")


def _catalog_number(lid):
    """Каталожный номер занятия по id: лекция — свой номер, практика — 17 + N (П1 → 18; ENV-56)."""
    return lid if lid[0].isdigit() else f"{17 + int(lid[1:]):02d}"


def _path_problem(kind, ident, path):
    """Почему `path` item не по схеме (ENV-56), или None: вид пути, каталожный номер по id, имя без запрещённых
    символов (`/ \\ : * ? " < > |`) и не длиннее 120; у разминки путь — сам файл `bank/<id>.md`."""
    if not isinstance(path, str) or not ITEM_PATH_RX[kind].fullmatch(path):
        return f"path = {path!r}: по виду {kind} ожидается {ITEM_PATH_EXAMPLE[kind]!r}"
    if kind == "bank":
        if path != f"bank/{ident}.md":
            return f"path = {path!r}: у разминки путь — bank/<id>.md"
        return None
    number, _, name = path.split("/", 1)[1].partition(". ")
    expected = _catalog_number(ident)
    if number != expected:
        return f"path = {path!r}: каталожный номер {number!r} не соответствует id {ident!r} (ожидается {expected})"
    if NAME_BAD_RX.search(name):
        return f"path = {path!r}: имя содержит запрещённый символ (/ \\ : * ? \" < > |)"
    if len(name) > NAME_MAX:
        return f"path = {path!r}: имя длиннее {NAME_MAX} символов"
    return None


def _check_item(item, where, err):
    """Один item: вид, id, hours, path, version, files, practice. Возвращает kind или None, если item не разобран."""
    if not isinstance(item, dict):
        err(where, "ожидается объект")
        return None
    kind = item.get("kind")
    if kind not in KINDS:
        err(f"{where}:kind", f"kind = {kind!r}: допустимы {', '.join(KINDS)}")
        return None
    keys = {"lecture": ITEM_KEYS, "practice": PRACTICE_ITEM_KEYS, "bank": BANK_ITEM_KEYS}[kind]
    if not _keys(item, keys, where, err):
        return None
    ident, path = item["id"], item["path"]
    if not isinstance(ident, str) or not re.fullmatch(ID_RX[kind], ident):
        err(f"{where}:id", f"id = {ident!r} не по виду {kind}")
        return kind
    if kind != "bank" and (not _is_number(item["hours"]) or item["hours"] < 1):
        err(f"{where}:hours", f"hours = {item['hours']!r}: время занятия (PLAN.md, колонка «Время») — число ≥ 1, кратное 1.5")
    problem = _path_problem(kind, ident, path)
    if problem:
        err(f"{where}:path", problem)
    if not _is_int(item["version"]) or item["version"] < 1:
        err(f"{where}:version", "version — целое ≥ 1")
    files = item["files"]
    if not isinstance(files, list) or not files:
        err(f"{where}:files", "files — непустой список")
        return kind
    if kind == "bank" and (len(files) != 1 or not isinstance(files[0], dict) or files[0].get("path") != path):
        err(f"{where}:files", f"у разминки files — ровно один файл, сам {path!r} (спека: item на файл)")
    for i, entry in enumerate(files):
        if not _entry_ok(entry, f"{where}:files[{i}]", err):
            continue
        inside = entry["path"] == path if kind == "bank" else entry["path"].startswith(path + "/")
        if not inside:
            err(f"{where}:files[{i}].path", f"{entry['path']!r} вне {path!r}")
        reason = forbidden_reason(entry["path"])
        if reason:
            err(entry["path"], f"запрещённый путь: {reason}")
    if kind == "practice":
        _check_practice(item["practice"], f"{where}:practice", err)
    return kind


def _disk_files(root):
    """`{POSIX-путь: bytes}` всех файлов репозитория читки, кроме `.git/`."""
    out = {}
    for path in sorted(root.rglob("*")):
        if path.is_file() and ".git" not in path.relative_to(root).parts:
            out[path.relative_to(root).as_posix()] = path.read_bytes()
    return out


def verify_files(files):
    """Проверка по дереву `{путь: bytes}` от корня репозитория читки — то же, что `verify`, без диска."""
    errors, stats = [], {}

    def err(path, reason):
        errors.append((path, reason))

    raw = files.get("export.json")
    if raw is None:
        err("export.json", "нет export.json: это не репозиторий читки")
        return errors, stats
    doc = _parse_manifest(raw.decode("utf-8", "replace"), "export.json", err)
    if not isinstance(doc, dict):
        return errors, stats
    if _keys(doc, TOP_KEYS, "export.json", err) and doc["schema"] != EXPORT_SCHEMA:
        err("export.json:schema", f"schema = {doc['schema']!r}: ожидается {EXPORT_SCHEMA!r}")
    source = doc.get("source")
    if _keys(source, SOURCE_KEYS, "export.json:source", err):
        repo, commit, kit = source["repo"], source["commit"], source["kit_sha256"]
        if not isinstance(repo, str) or not REPO_RX.fullmatch(repo):
            err("export.json:source.repo", f"repo = {repo!r}: ожидается owner/name")
        if not isinstance(commit, str) or not HEX40.fullmatch(commit):
            err("export.json:source.commit", "commit — 40 hex (SHA-1 источника)")
        if not isinstance(kit, str) or not HEX64.fullmatch(kit):
            err("export.json:source.kit_sha256", "kit_sha256 — 64 hex")
    docs = doc.get("docs")
    if not isinstance(docs, list) or not docs:
        err("export.json:docs", "docs — непустой список")
        docs = []
    listed = {}                                   # путь файла → (sha256 из манифеста, где объявлен)
    for i, entry in enumerate(docs):
        if _entry_ok(entry, f"export.json:docs[{i}]", err):
            listed[entry["path"]] = (entry["sha256"], f"docs[{i}]")
    items = doc.get("items")
    if not isinstance(items, list) or not items:
        err("export.json:items", "items — непустой список")
        items = []
    ids, kinds = {}, []
    for i, item in enumerate(items):
        kind = _check_item(item, f"export.json:items[{i}]", err)
        if kind is None or not isinstance(item, dict):
            continue
        kinds.append(kind)
        ident = item.get("id")
        if isinstance(ident, str):
            if ident in ids:
                err(f"export.json:items[{i}].id", f"id {ident!r} повторяется (впервые — items[{ids[ident]}])")
            ids[ident] = i
        for j, entry in enumerate(item.get("files") or []):
            if isinstance(entry, dict) and isinstance(entry.get("path"), str):
                if entry["path"] in listed:
                    err(f"export.json:items[{i}].files[{j}].path",
                        f"файл {entry['path']!r} уже объявлен в {listed[entry['path']][1]}")
                listed.setdefault(entry["path"], (entry.get("sha256"), f"items[{i}]"))
    for rel, (sha, owner) in listed.items():
        if rel == "export.json":
            err("export.json", f"манифест перечисляет сам себя ({owner})")
        elif rel not in files:
            err(rel, f"файл из манифеста отсутствует ({owner})")
        elif isinstance(sha, str) and _sha(files[rel]) != sha:
            err(rel, f"sha256 не совпал с манифестом — файл изменён ({owner})")
    for rel in files:
        reason = forbidden_reason(rel)
        if reason:
            err(rel, f"запрещённый путь: {reason}")
        if rel != "export.json" and rel not in listed:
            err(rel, "лишний файл: нет в манифесте (items/docs)")
    stats.update(items=len(items), files=len(files), lectures=kinds.count("lecture"),
                 practices=kinds.count("practice"), bank=kinds.count("bank"))
    return errors, stats


def verify(root):
    """Проверяет репозиторий читки в `root` по `export.json` (без исходников). Возвращает `([(путь, причина)], статистика)`."""
    root = Path(root)
    if not root.is_dir():
        return [(root.as_posix(), "каталог репозитория читки не существует")], {}
    errors, stats = verify_files(_disk_files(root))
    if (root / ".git").exists():                  # публикация: один коммит `Publish <source.commit>` (34e-c)
        proc = subprocess.run(["git", "-C", str(root), "log", "-1", "--format=%s"], capture_output=True,
                              text=True, encoding="utf-8")
        if proc.returncode != 0:
            errors.append((".git", f"не читается последний коммит: {proc.stderr.strip()}"))
        else:
            subject = proc.stdout.strip()
            stats["publish_subject"] = subject
            commit = json.loads((root / "export.json").read_text(encoding="utf-8")).get("source", {}).get("commit")
            if not (isinstance(commit, str) and subject.startswith(f"Publish {commit}")):
                errors.append((".git", f"сообщение последнего коммита {subject!r} не начинается с "
                                       f"'Publish {commit}' (source.commit)"))
    return errors, stats


# ---------------------------------------------------------------- export
def _load_config(path):
    if not path.is_file():
        raise ExportError(f"{_rel(path)}: нет конфигурации экспорта (course-export-config/1)")
    try:
        cfg = tomllib.loads(path.read_text(encoding="utf-8"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        raise ExportError(f"{_rel(path)}: не читается как TOML: {exc}")
    where = _rel(path)
    if list(cfg.keys()) != list(CONFIG_KEYS):
        raise ExportError(f"{where}: ключи {list(cfg.keys())}: ожидались {list(CONFIG_KEYS)} в этом порядке")
    if cfg["schema"] != CONFIG_SCHEMA:
        raise ExportError(f"{where}: schema = {cfg['schema']!r}: ожидается {CONFIG_SCHEMA!r}")
    if not isinstance(cfg["course"], str) or not cfg["course"]:
        raise ExportError(f"{where}: course — имя каталога курса")
    if not isinstance(cfg["reader_repo"], str) or not REPO_RX.fullmatch(cfg["reader_repo"]):
        raise ExportError(f"{where}: reader_repo = {cfg['reader_repo']!r}: ожидается owner/name")
    rows = cfg["practice"]
    if not isinstance(rows, list) or not rows:
        raise ExportError(f"{where}: [[practice]] — непустой список")
    seen = set()
    for i, row in enumerate(rows):
        at = f"{where}: practice[{i}]"
        if not isinstance(row, dict) or list(row.keys()) != list(PRACTICE_KEYS):
            raise ExportError(f"{at}: ключи {list(row) if isinstance(row, dict) else row}: ожидались "
                              f"{list(PRACTICE_KEYS)} в этом порядке")
        if not isinstance(row["lesson"], str) or not re.fullmatch(r"П\d", row["lesson"]):
            raise ExportError(f"{at}: lesson = {row['lesson']!r}: ожидается П<номер>")
        if row["lesson"] in seen:
            raise ExportError(f"{at}: занятие {row['lesson']} повторяется")
        seen.add(row["lesson"])
        if not isinstance(row["case"], str) or not row["case"]:
            raise ExportError(f"{at}: case — id кейса")
        if not _is_int(row["version"]) or row["version"] < 1:
            raise ExportError(f"{at}: version — целое ≥ 1")
    return cfg


def _load_review(case, version):
    """Закоммиченная запись ревью `practice-kit/reviews/<case>@<version>.json` (practice-review/1)."""
    path = REVIEWS / f"{case}@{version}.json"
    where = _rel(path)
    if not path.is_file():
        raise ExportError(f"{where}: нет записи ревью — комплект не экспортируется (предохранитель г)")
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        raise ExportError(f"{where}: не читается как JSON: {exc}")
    if not isinstance(doc, dict) or list(doc.keys()) != list(REVIEW_KEYS):
        raise ExportError(f"{where}: ключи {list(doc) if isinstance(doc, dict) else doc}: ожидались "
                          f"{list(REVIEW_KEYS)} в этом порядке")
    if doc["schema"] != REVIEW_SCHEMA:
        raise ExportError(f"{where}: schema = {doc['schema']!r}: ожидается {REVIEW_SCHEMA!r}")
    if doc["case"] != case or doc["version"] != version:
        raise ExportError(f"{where}: case/version = {doc['case']!r}/{doc['version']!r}: ожидались {case!r}/{version!r}")
    if not isinstance(doc["reviewer"], str) or not doc["reviewer"].strip():
        raise ExportError(f"{where}: reviewer пуст — комплект без ревью не экспортируется")
    if not isinstance(doc["notebook_sha256"], str) or not HEX64.fullmatch(doc["notebook_sha256"]):
        raise ExportError(f"{where}: notebook_sha256 — 64 hex")
    return doc


def _lessons(course_dir):
    """`{id: Path}` занятий с ноутбуком (01…17, П1…П7) — тот же отбор, что `collect()` в site/build_site.py."""
    out = {}
    for folder in sorted(course_dir.iterdir()):
        m = LESSON_RX.match(folder.name) if folder.is_dir() else None
        if not m:
            continue
        lid = m.group(1)
        if (folder / ("lecture.ipynb" if lid[0].isdigit() else "practice.ipynb")).is_file():
            out[lid] = folder
    return out


def _lecture_excluded(sub):
    """Что не входит в снимок занятия: генераторы, истина, манифест данных, кэши, протоколы (спека §B)."""
    parts = sub.split("/")
    name = parts[-1]
    return (name.endswith(".py") or name.startswith("truth") or sub == "data/manifest.json"
            or any(p in CACHE_DIRS for p in parts[:-1]) or name in FIGURES_INTERNAL)


def _folder_name(lid, source_name):
    """Имя папки занятия в читке: имя папки исходника с каталожным номером вместо префикса (`П1. X` → `18. X`)."""
    prefix, sep, name = source_name.partition(". ")
    if not sep or not name:
        raise ExportError(f"{source_name!r}: имя папки занятия не по виду '<NN>. <имя>'")
    if NAME_BAD_RX.search(name) or len(name) > NAME_MAX:
        raise ExportError(f"{source_name!r}: имя после префикса содержит запрещённый символ или длиннее {NAME_MAX}")
    return f"{_catalog_number(lid)}. {name}"


def _item_path(lid, source_name):
    return f"{'lectures' if lid[0].isdigit() else 'practices'}/{_folder_name(lid, source_name)}"


def _strip_passport(data):
    """Снимок README занятия = исходник минус строки, начинающиеся с `> **Курс:**`; остальное — байт в байт (ENV-56)."""
    return b"\n".join(line for line in data.split(b"\n") if not line.startswith(PASSPORT_PREFIX.encode("utf-8")))


def _plan_lessons(text):
    """`{id: (hours, [id опор])}` из строк PLAN.md `| I.<id> |` — канон часов и опор занятий (ENV-60-fix: паспорт
    README убран, ENV-60). Время — число, кратное 1.5; опоры практик — токены `I.<id>` (у лекций опор нет).
    Битая строка — `ExportError` с id занятия; отсутствие строки занятия проверяет `_plan_item`."""
    out = {}
    for line in text.split("\n"):
        m = PLAN_ROW_RX.match(line)
        if not m:
            continue
        lid = m.group(1)
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        practice = lid.startswith("П")
        at, ncells = (3, 7) if practice else (4, 6)        # колонка «Время»; у практики ещё опоры и данные
        where = f"PLAN.md: строка «| I.{lid} |»"
        if len(cells) != ncells:
            raise ExportError(f"{where}: {len(cells)} ячеек, ожидалось {ncells}")
        if not PLAN_NUMBER_RX.fullmatch(cells[at]):
            raise ExportError(f"{where}: в колонке «Время» нет числа (получено «{cells[at]}»)")
        hours = float(cells[at])
        if hours <= 0 or abs(hours / 1.5 - round(hours / 1.5)) > 1e-9:
            raise ExportError(f"{where}: время {hours!r} ч не кратно 1.5")
        deps = []
        for token in (cells[4].split(",") if practice else []):
            d = PLAN_DEP_RX.fullmatch(token.strip())
            if not d:
                raise ExportError(f"{where}: опора «{token.strip()}» не по виду I.<id>")
            deps.append(d.group(1))
        if lid in out:
            raise ExportError(f"{where}: строка повторяется")
        out[lid] = (int(hours) if hours.is_integer() else hours, deps)
    return out


def _plan_item(plan, lid):
    """`(hours, [id опор])` занятия `lid` из разбора PLAN.md; строки занятия нет — `ExportError` (часы неизвестны)."""
    if lid not in plan:
        raise ExportError(f"PLAN.md: нет строки «| I.{lid} |» — часы занятия неизвестны (канон часов — PLAN.md)")
    return plan[lid]


def _section(text, name):
    """Тело раздела `## <name>` до следующего заголовка `## ` — как есть, без крайних пустых строк."""
    m = re.search(rf"(?ms)^## {re.escape(name)}[ \t]*\n(.*?)(?=^## |\Z)", text)
    return m.group(1).strip("\n") if m else ""


def _first_sentence(text):
    """Первая фраза README после заголовка (строки паспорта пропускаются) — о чём занятие."""
    for line in text.split("\n"):
        line = line.strip()
        if not line or line.startswith("#") or line.startswith(PASSPORT_PREFIX):
            continue
        return re.split(r"(?<=[.!?])\s", line, 1)[0]
    return ""


def _fmt_hours(hours):
    return "%g" % hours


def _reader_links(text, practice_names):
    """Снимок `lectures/README.md` (спека ENV-56, Решение 4): текст и адреса ссылок практик — по каталожным
    номерам и папкам читки: `[П1. X]` → `[18. X]`, `(<П1. X/…>)` → `(<../practices/18. X/…>)`, Mermaid — те же
    имена и `href "../practices/18. X/"`; `(bank/…)` → `(../bank/…)`. Ссылки на лекции не меняются."""
    for old, new in practice_names.items():
        text = text.replace(f"(<{old}/", f"(<../practices/{new}/")
        text = text.replace(f"[{old}]", f"[{new}]")
        text = text.replace(f'"{old}"', f'"{new}"')
        text = text.replace(f'href "{old}/"', f'href "../practices/{new}/"')
    return text.replace("](bank/", "](../bank/").replace("(<bank/", "(<../bank/")


DATA_ROW_PREFIX = "- Данные:"


def _practice_materials(text, data_files):
    """Раздел «Материалы» снимка README практики — под фактический состав читки (ENV-56c, ENV-173).

    Строка(-и) раздела, начинающиеся с `- Данные:`, описывают файлы каталога курса исходника (старые имена,
    `generate_data.py`, `truth.csv`), которых в сборке кита нет: в читке они были бы битыми ссылками и неверным
    описанием. Заменяются одной строкой со ссылками на реальные таблицы `data/` сборки (`data_files` — имена
    файлов в `data/`) и пояснением, что генератор, истина и манифест в читку не входят. Остальной текст раздела
    и README — байт в байт. Раздела «Материалы» или строки «- Данные:» нет — текст не меняется (линкчек
    экспорта `tests/linkcheck.py` тогда покажет остаток)."""
    m = re.search(r"(?ms)^## Материалы[ \t]*\r?\n(.*?)(?=^## |\Z)", text)
    if not m or not any(ln.startswith(DATA_ROW_PREFIX) for ln in m.group(1).split("\n")):
        return text
    links = ", ".join(f"[data/{name}](data/{name})" for name in data_files)
    eol = "\r" if "\r\n" in m.group(1) else ""
    row = (f"{DATA_ROW_PREFIX} сборка практического комплекта по единой схеме данных — {links}. Генератор "
           "данных, ключ истины и манифест данных остаются в исходном репозитории и в материалы для чтения "
           f"не входят.{eol}")
    lines = m.group(1).split("\n")
    out, placed = [], False
    for ln in lines:
        if ln.startswith(DATA_ROW_PREFIX):
            if not placed:
                out.append(row)
                placed = True
            continue
        out.append(ln)
    return text[:m.start(1)] + "\n".join(out) + text[m.end(1):]


def _figures(slug, prefix, notebook_sha, files):
    """Отслеживаемые файлы `figures/<slug>/` → `<prefix>/figures/…`; возвращает список путей.

    Только для лекций: манифест фигур обязан соответствовать экспортируемому ноутбуку (`notebook_sha256`),
    расхождение — ошибка экспорта (стенд на нём всё равно остановится). Практики фигур не несут —
    см. `_practice_media_guard`.
    """
    base = f"figures/{slug}"
    tracked = _tracked([base])
    if not tracked:
        return []
    manifest = ROOT / base / "manifest.json"
    if not manifest.is_file():
        raise ExportError(f"{base}/manifest.json: нет манифеста фигур")
    try:
        noted = json.loads(manifest.read_text(encoding="utf-8")).get("notebook_sha256")
    except ValueError as exc:
        raise ExportError(f"{base}/manifest.json: JSON не разбирается: {exc}")
    if noted != notebook_sha:
        raise ExportError(f"{base}/manifest.json: notebook_sha256 не совпадает с экспортируемым ноутбуком — фигуры "
                          f"устарели; пересоберите фигуры (python figures/build.py --lesson <номер>)")
    out = []
    for rel in tracked:
        if rel.rsplit("/", 1)[-1] in FIGURES_INTERNAL:
            continue
        dst = f"{prefix}/figures/{rel[len(base) + 1:]}"
        files[dst] = (ROOT / rel).read_bytes()
        out.append(dst)
    return out


def _plot_imports(source):
    """Библиотеки графиков (`PLOT_LIBS`), импортированные в коде ячейки, и магия `%matplotlib` — список причин.

    Разбор — AST (`import x`, `from x import y`, корень имени); если ячейка не разбирается — те же импорты по
    строкам (`IMPORT_RX`).
    """
    try:
        tree = ast.parse(source)
    except SyntaxError:
        roots = {m.group(1) or m.group(2) for m in IMPORT_RX.finditer(source)}
    else:
        roots = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                roots.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                roots.add(node.module.split(".")[0])
    found = [f"импорт {name}" for name in sorted(roots & set(PLOT_LIBS))]
    if PLOT_MAGIC_RX.search(source):
        found.append("магия %matplotlib")
    return found


def _practice_media_guard(nb, where):
    """Страж ENV-166: в собранной практике нет ни выводов `image/*`, ни импортов библиотек графиков.

    Механизм фигур практик не реализован (ENV-55, ADR 0045): графика в сборке в репозитории читки пропала бы
    молча. Любая находка — `ExportError` с путём ноутбука и id ячейки; `nb` — разобранный JSON ноутбука.
    """
    found = []
    for cell in nb.get("cells", []):
        if cell.get("cell_type") != "code":
            continue
        at = f"{where}:{cell.get('id') or '?'}"
        mimes = sorted({key for out in cell.get("outputs") or [] for key in (out.get("data") or {})
                        if key.startswith("image/")})
        if mimes:
            found.append(f"{at}: вывод {', '.join(mimes)}")
        source = cell.get("source") or ""
        source = source if isinstance(source, str) else "".join(source)
        found.extend(f"{at}: {reason}" for reason in _plot_imports(source))
    if found:
        raise ExportError("в сборке практики есть графика, а механизм фигур практик не реализован — экспорт не "
                          "выполняется, чтобы не потерять графику молча (ENV-55, ADR 0045): " + "; ".join(found))


DETAIL_LINK_RX = re.compile(r"^\[(.+)\]\(<(.+?)>\)$")


def _course_detail(readme_text, practice_names):
    """Таблицы «Подробно по занятиям» README курса (Лекции / Практики) → строки для README читки.

    Тексты ячеек (цель и умения, термины) не меняются; меняются только адреса ссылок: лекция → `lectures/<папка>/`,
    практика → `practices/<каталожная папка>/` (по `practice_names`: имя папки исходника → имя в читке). Без таблиц
    или с неполным составом — ExportError: README читки не должен молча потерять подробности по занятиям."""
    out = {"lectures": [], "practices": []}
    cur = None
    for line in readme_text.splitlines():
        if line.strip() == "### Лекции":
            cur = "lectures"
            continue
        if line.strip() == "### Практики":
            cur = "practices"
            continue
        if line.startswith("#") and not line.startswith("####"):
            cur = None
            continue
        if cur is None or not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 4 or not cells[0].isdigit():
            continue
        m = DETAIL_LINK_RX.match(cells[1])
        if not m:
            raise ExportError(f"README курса: строка таблицы «{cur}» без ссылки на папку занятия: {line!r}")
        title, target = m.group(1), m.group(2).strip("/")
        if cur == "lectures":
            new = f"lectures/{target}"
        else:
            if target not in practice_names:
                raise ExportError(f"README курса: практика {target!r} не найдена среди папок практик")
            new = f"practices/{practice_names[target]}"
        cells[1] = f"[{title}](<{new}/>)"
        out[cur].append("| " + " | ".join(cells) + " |")
    if len(out["lectures"]) != 17 or len(out["practices"]) != 7:
        raise ExportError("README курса: таблицы «Лекции» (17) и «Практики» (7) для README читки не найдены")
    return out


def _course_audience_and_prereqs(readme_text):
    """Целевая аудитория и что нужно заранее из README курса: строка «**Целевая аудитория:**» раздела «Краткое
    описание» и первая колонка таблицы «Пререквизиты» (ровно три требования). Нет — ExportError."""
    audience, prereqs, section = None, [], None
    for line in readme_text.splitlines():
        if line.startswith("## "):
            section = line[3:].strip()
            continue
        if section == "Краткое описание" and line.startswith("**Целевая аудитория:**"):
            audience = line.split("**Целевая аудитория:**", 1)[1].strip()
        elif section == "Пререквизиты" and line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) != 3 or cells[0] == "Что нужно" or all(re.fullmatch(r"-+", c) for c in cells):
                continue
            prereqs.append(cells[0])
    if not audience or len(prereqs) != 3:
        raise ExportError("README курса: нет «Целевой аудитории» или трёх строк «Пререквизитов» для README читки")
    return audience, prereqs


def _readme(cfg, commit, rows, audience=None, prereqs=None, detail=None):
    """README.md репозитория читки — шаблон кита (не снимок исходного README): структура с каталожными путями, как
    читать по карте, подробно по занятиям — таблицами «Лекции» и «Практики» со стр. 2 презентации (цель и умения,
    термины; `detail`), целевая аудитория и требования — из README курса; без «курса I», слова «паспорт», времени
    экспорта, абсолютных путей и внутренних номеров (ENV-56). Без `detail` (синтетические вызовы) — прежняя
    таблица «Состав»."""
    out = [
        f"# {cfg['course']} — материалы для чтения",
        "",
        "Здесь лежат готовые материалы курса: лекции, практики и разминки — в том виде, в котором их читает сайт",
        "курса («Лекторий»), и GitHub. Исходников здесь нет: генераторы данных, эталоны, студенческие версии и",
        "внутренние документы в этот репозиторий не попадают.",
        "",
        "## Сайт курса",
        "",
        "- [Сайт-справочник](https://alberelloo.github.io/Design_and_Analysis_of_Experiments-AITH-2027/)",
        "- [«Лекторий»: список занятий](https://alberelloo.github.io/Design_and_Analysis_of_Experiments-AITH-2027/env/index.html) (оттуда — чтение и слайды каждого занятия)",
        "",
    ]
    if audience:
        out += ["## Целевая аудитория", "", f"- **Для кого:** {audience}", ""]
    if prereqs:
        out += ["## Что нужно заранее", "", *[f"- {p}" for p in prereqs], ""]
    out += [
        "## Структура",
        "",
        "```",
        "README.md                  что здесь и как читать (этот файл)",
        "export.json                манифест состава: репозиторий, коммит источника, sha256 каждого файла",
        "lectures/README.md         обзор курса: карта прохождения по семи темам и таблицы «Лекции»/«Практики»",
        "lectures/<NN. название>/   лекция: lecture.ipynb, README.md, assets/, data/, playbook/, figures/",
        "practices/README.md        практики: о чём каждая, что отрабатывает и на чём основывается",
        "practices/<NN. название>/  практика: practice.ipynb, README.md, data/ — без фигур: таблицы в выводах ноутбука",
        "bank/*.md                  разминки (index.md первой)",
        "```",
        "",
        "Номер в имени папки — каталожный, сквозной: `lectures/01. …` … `lectures/17. …` — лекции,",
        "`practices/18. …` … `practices/24. …` — практики (18 = П1, …, 24 = П7; в текстах занятий — «П1»…«П7»).",
        "Номер — идентификатор, а не порядок прохождения: порядок — в карте `lectures/README.md`.",
        "",
        "## Как читать",
        "",
        "- Начните с `lectures/README.md`: карта прохождения по семи темам (уровни «база»/«продвинутый»,",
        "  рекомендуемый порядок), а подробно по занятиям — цели, умения и термины в таблицах «Лекции» и «Практики».",
        "- Лекция — ноутбук `lecture.ipynb`; цели и материалы — в `README.md` рядом; фигуры — в `figures/` той же",
        "  папки.",
        "- Практика — ноутбук `practice.ipynb` с данными `data/`: результаты — таблицы в выводах ноутбука,",
        "  отдельных фигур у практик нет; что отрабатывается и на чём основывается — в `practices/README.md`.",
        "- Разминки — `bank/index.md` и файлы рядом.",
        "- Целостность копии: `export.json` хранит sha256 каждого файла и коммит источника (`source.commit`).",
    ]
    if rows:
        lec = [r for r in rows if r["kind"] == "лекция"]
        prac = [r for r in rows if r["kind"] == "практика"]
        if lec and prac:
            out += [f"- **Объём:** {len(rows)} занятия · {_fmt_hours(sum(r['hours'] for r in rows))} ч "
                    f"({len(lec)} лекций · {_fmt_hours(sum(r['hours'] for r in lec))} ч, "
                    f"{len(prac)} практик · {_fmt_hours(sum(r['hours'] for r in prac))} ч). "
                    "Время — аудиторная норма: одна пара — 1.5 ч."]
    out += [""]
    if detail is None:
        table = [f"| {r['id']} | [{r['name']}](<{r['path']}/>) | {r['kind']} | {_fmt_hours(r['hours'])} ч |" for r in rows]
        out += ["## Состав", "", "| № | Материал | Вид | Время |", "|---|---|---|---|", *table, ""]
    else:
        out += ["## Подробно по занятиям", "",
                "Для каждой лекции и практики: **цель** — зачем тема, **умения** — что студент будет уметь, "
                "**термины** — что освоит.", "",
                "### Лекции", "", "| № | Лекция | Цель и умения | Термины |", "|---|---|---|---|",
                *detail["lectures"], "",
                "### Практики", "", "| № | Практика | Цель и умения | Термины |", "|---|---|---|---|",
                *detail["practices"], ""]
    out += [
        "Разминки: [банк закрытых вопросов](bank/index.md).",
        "",
        "## Происхождение",
        "",
        f"Материалы собраны экспортом из исходного репозитория, коммит `{commit}`; этот репозиторий — `{cfg['reader_repo']}`.",
        "Состав определяется экспортом, а не правками вручную: любое изменение вне `export.json` ломает проверку копии.",
        "",
    ]
    return "\n".join(out).encode("utf-8")


def _practices_readme(rows):
    """`practices/README.md` читки (ENV-56) — из PLAN.md и README исходника: на каждую практику `## <NN. имя папки>`
    со ссылкой на папку, о чём она (первая фраза README), опоры из колонки «Опирается на» PLAN.md (ссылки на папки
    занятий — лекций и практик), «Отрабатывается» — раздел «Цели занятия» как есть — и время. Без внутренних номеров."""
    out = ["# Практики", "",
           "Практики курса: ноутбуки с заданиями и данными. Что отрабатывает каждая и на каких занятиях основывается —",
           "ниже; порядок прохождения и уровни — в [карте курса](../lectures/README.md).", ""]
    for r in rows:
        deps = ", ".join(f"[{d[0]}](<{d[1]}>)" for d in r["deps"]) or "—"
        out += [f"## {r['name']}", "",
                f"[Открыть практику](<{r['name']}/>)", "",
                r["about"], "",
                f"**Основывается на:** {deps} · **Время:** {_fmt_hours(r['hours'])} ч", "",
                "### Отрабатывается", "",
                r["goals"] or "—", ""]
    return ("\n".join(out).rstrip("\n") + "\n").encode("utf-8")


def _export_item(item, files):
    """Item манифеста: ключи в порядке схемы (`hours` — у занятий, `practice` — только у практик), files отсортированы по пути."""
    out = {k: item[k] for k in (BANK_ITEM_KEYS if item["kind"] == "bank" else ITEM_KEYS)}
    out["files"] = [{"path": p, "sha256": _sha(files[p])} for p in sorted(item["files"])]
    if "practice" in item:
        out["practice"] = item["practice"]
    return out


def _build_scratch(case, version, work_root):
    """Каталог под временную сборку практики.

    На Linux по умолчанию это обычный TemporaryDirectory. В Windows-песочнице Python не может
    создать вложенный каталог внутри TemporaryDirectory, поэтому сборка может передать свой
    work_root (например, site_out/.../.work/export-tmp) — обычный каталог, созданный Path.mkdir.
    """
    if work_root is None:
        return tempfile.TemporaryDirectory(prefix="practice-kit-export-")
    path = Path(work_root) / f"{case}@{version}"
    if path.exists():
        import shutil
        shutil.rmtree(path)
    path.mkdir(parents=True)
    return contextlib.nullcontext(path)


def export(out, config_path=CONFIG, warn=_warn, work_root=None):
    """Собирает репозиторий читки в `out` (несуществующий или пустой каталог). Возвращает сводку."""
    out = Path(out)
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise ExportError(f"{out}: каталог существует и не пуст; --out — только несуществующий или пустой каталог")
    config_path = Path(config_path)
    cfg = _load_config(config_path)
    proc = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True,
                          encoding="utf-8")
    commit = proc.stdout.strip()
    if proc.returncode != 0 or not HEX40.fullmatch(commit):
        raise ExportError(f"git rev-parse HEAD = {commit!r}: ожидается 40 hex (экспорт — из git-репозитория)")
    course = ROOT / cfg["course"]
    if not course.is_dir():
        raise ExportError(f"{cfg['course']}: каталог курса не найден")
    course_rel = cfg["course"]
    lessons = _lessons(course)
    rows = [(r["lesson"], r["case"], r["version"]) for r in cfg["practice"]]
    for lid, _case, _v in rows:
        if lid not in lessons:
            raise ExportError(f"practice-kit/export.toml: занятие {lid!r} не найдено в {course_rel}/ "
                              f"(нужна практика с practice.ipynb)")
    slugs = [f"l{lid}" for lid in lessons if lid[0].isdigit()]          # фигуры — только лекций (ENV-55)
    read_paths = [course_rel, "PLAN.md", "env/practice.py", "practice_kit/__init__.py", "practice-kit/kit", "practice-kit/domains",
                  "practice-kit/skeletons", "practice-kit/cases", "practice-kit/reviews", _rel(config_path),
                  *(f"figures/{s}" for s in slugs)]
    dirty = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--untracked-files=no", "--", *read_paths],
                           capture_output=True, text=True, encoding="utf-8")
    if dirty.returncode != 0:
        raise ExportError(f"git status: {dirty.stderr.strip()}")
    if dirty.stdout.strip():
        raise ExportError("отслеживаемые исходники изменены — экспорт не воспроизвести по source.commit; "
                          f"закоммитьте или отмените правки: {dirty.stdout.strip().splitlines()}")
    course_tracked = _tracked([course_rel])
    # Канон часов и опор — PLAN.md (ENV-60-fix): строка каждого занятия обязательна, иначе часы неизвестны.
    try:
        plan = _plan_lessons((ROOT / "PLAN.md").read_bytes().decode("utf-8"))
    except UnicodeDecodeError as exc:
        raise ExportError(f"PLAN.md: не читается как UTF-8: {exc}") from exc
    for lid in lessons:
        _plan_item(plan, lid)
    files, items, lecture_ids, practice_ids, built, practice_rows = {}, [], [], [], [], []

    def put(dst, data):
        if dst in files:
            raise ExportError(f"{dst}: путь повторяется")
        files[dst] = data
        return dst

    # --- лекции: снимок занятия без генераторов, истины, манифеста данных и кэшей + фигуры; README — без паспорта
    for lid in sorted(k for k in lessons if k[0].isdigit()):
        base = lessons[lid].relative_to(ROOT).as_posix()
        prefix = _item_path(lid, lessons[lid].name)
        if f"{base}/README.md" not in course_tracked:
            raise ExportError(f"{base}/README.md: README занятия не отслеживается git")
        hours, _deps = _plan_item(plan, lid)
        item_files = []
        for rel in course_tracked:
            if rel.startswith(base + "/") and not _lecture_excluded(rel[len(base) + 1:]):
                sub = rel[len(base) + 1:]
                data = (ROOT / rel).read_bytes()
                item_files.append(put(f"{prefix}/{sub}", _strip_passport(data) if sub == "README.md" else data))
        if f"{prefix}/lecture.ipynb" not in files:
            raise ExportError(f"{base}: lecture.ipynb не отслеживается git")
        item_files += _figures(f"l{lid}", prefix, _sha(files[f"{prefix}/lecture.ipynb"]), files)
        lecture_ids.append(lid)
        items.append({"kind": "lecture", "id": lid, "version": 1, "hours": hours, "path": prefix,
                      "files": item_files})

    # --- практики: детерминированная сборка во временный каталог; истина и внутренности комплекта не выходят.
    # Фигур у практик нет (ENV-55, ADR 0045): `figures/p*` относится к ноутбукам каталога курса, а сборки кита
    # графических выводов не порождают; страж ниже останавливает экспорт, если это изменится.
    from . import build as B                     # импорт здесь: verify не зависит от сборщика и env/practice.py

    for lid, case, version in rows:
        review = _load_review(case, version)
        with _build_scratch(case, version, work_root) as tmp:
            try:
                summary = B.build(case, out=Path(tmp) / f"{case}@{version}", reviewer=review["reviewer"])
            except ExportError:
                raise
            except Exception as exc:
                raise ExportError(f"{case}@{version}: сборка не удалась: {exc}") from exc
            manifest = summary["manifest"]
            prefix = _item_path(lid, lessons[lid].name)
            nb_bytes = (summary["out"] / "practice.ipynb").read_bytes()
            _practice_media_guard(json.loads(nb_bytes), f"{prefix}/practice.ipynb")
            if manifest["notebook_sha256"] != review["notebook_sha256"]:
                raise ExportError(f"practice-kit/reviews/{case}@{version}.json: notebook_sha256 не совпал с ноутбуком "
                                  f"сборки ({manifest['notebook_sha256']}) — запись ревью устарела, комплект не экспортируется")
            item_files = [put(f"{prefix}/practice.ipynb", nb_bytes)]
            tables = [put(f"{prefix}/data/{t.name}", t.read_bytes())
                      for t in sorted((summary["out"] / "data").iterdir())
                      if t.is_file() and not t.name.startswith("truth")]
            if not tables:
                raise ExportError(f"{case}@{version}/data: нет таблиц данных")
            readme_rel = f"{lessons[lid].relative_to(ROOT).as_posix()}/README.md"
            if readme_rel not in course_tracked:
                raise ExportError(f"{readme_rel}: README занятия не отслеживается git")
            readme_bytes = (ROOT / readme_rel).read_bytes()
            hours, deps = _plan_item(plan, lid)
            # Снимок README практики: без паспорта (в исходнике его нет — ENV-60); строка «Данные» раздела «Материалы» —
            # под фактический состав data/ сборки (ENV-56c: в читке не должно быть ссылок на файлы, которых экспорт не отдаёт).
            readme_text = _practice_materials(_strip_passport(readme_bytes).decode("utf-8"),
                                              [t.rsplit("/", 1)[-1] for t in tables])
            item_files += tables + [put(f"{prefix}/README.md", readme_text.encode("utf-8"))]
            llm = manifest.get("llm")
            items.append({"kind": "practice", "id": lid, "version": version, "hours": hours, "path": prefix,
                          "files": item_files,
                          "practice": {
                              "skeleton": {k: manifest["skeleton"][k] for k in ID_KEYS},
                              "case": {k: manifest["case"][k] for k in ID_KEYS},
                              "dgp": {k: manifest["dgp"][k] for k in DGP_KEYS},
                              "seed": manifest["seed"],
                              "llm": None if llm is None else {k: llm[k] for k in LLM_KEYS},
                              "review": {"reviewer": review["reviewer"]}}})
            practice_ids.append(lid)
            practice_rows.append({"id": lid, "name": _folder_name(lid, lessons[lid].name), "hours": hours, "deps": deps,
                                  "about": _first_sentence(readme_text), "goals": _section(readme_text, "Цели занятия")})
            built.append((lid, case, version, manifest["seed"]))
    _info("фигуры практик: не экспортируются — в сборках кита нет графических выводов (ENV-55, ADR 0045)")

    # --- банк: все bank/*.md курса, index.md первым, далее по имени; один item на файл
    bank_rel = f"{course_rel}/bank"
    bank = sorted((p.rsplit("/", 1)[-1] for p in course_tracked
                   if p.startswith(bank_rel + "/") and p.count("/") == bank_rel.count("/") + 1 and p.endswith(".md")),
                  key=lambda n: (n != "index.md", n))
    if not bank:
        raise ExportError(f"{bank_rel}: нет файлов разминок")
    for name in bank:
        dst = put(f"bank/{name}", (ROOT / bank_rel / name).read_bytes())
        items.append({"kind": "bank", "id": name[:-3], "version": 1, "path": dst, "files": [dst]})

    # --- docs: README репозитория читки (шапка кита), снимок README курса со ссылками по каталожным номерам,
    # practices/README.md из PLAN.md и README исходника (ENV-56, ENV-60-fix)
    readme_course = f"{course_rel}/README.md"
    if readme_course not in course_tracked:
        raise ExportError(f"{readme_course}: README курса не отслеживается git")
    practice_names = {lessons[lid].name: _folder_name(lid, lessons[lid].name) for lid in practice_ids}
    readme_source = (ROOT / readme_course).read_bytes().decode("utf-8")
    audience, prereqs = _course_audience_and_prereqs(readme_source)
    detail = _course_detail(readme_source, practice_names)
    docs = [put("lectures/README.md", _reader_links(readme_source, practice_names).encode("utf-8"))]
    by_id = {row["id"]: row for row in practice_rows}
    by_id.update({lid: {"id": lid, "name": _folder_name(lid, lessons[lid].name)} for lid in lecture_ids})
    for row in practice_rows:                    # опоры — ссылки на папки читки (лекция — ../lectures/, практика — сосед)
        links = []
        for d in row["deps"]:
            if d not in by_id:
                raise ExportError(f"{row['id']}: опора {d!r} из PLAN.md — не занятие курса")
            links.append((by_id[d]["name"], f"../lectures/{by_id[d]['name']}/" if d[0].isdigit()
                          else f"{by_id[d]['name']}/"))
        row["deps"] = links
    docs.append(put("practices/README.md", _practices_readme(practice_rows)))
    table_rows = [{"id": item["id"], "kind": "лекция" if item["kind"] == "lecture" else "практика",
                   "name": item["path"].split("/", 1)[1], "path": item["path"], "hours": item["hours"]}
                  for item in items if item["kind"] != "bank"]          # разминки — не занятия, в таблицу не входят
    docs.insert(0, put("README.md", _readme(cfg, commit, table_rows, audience, prereqs, detail)))

    # --- kit_sha256: все отслеживаемые файлы practice-kit/** кроме out/, __pycache__ и *.pyc
    kit_lines = "".join(f"{p}\n{_sha((ROOT / p).read_bytes())}\n" for p in _tracked(["practice-kit"])
                        if not p.startswith("practice-kit/out/") and "__pycache__" not in p.split("/")
                        and not p.endswith(".pyc"))
    doc = {
        "schema": EXPORT_SCHEMA,
        "source": {"repo": cfg["reader_repo"], "commit": commit, "kit_sha256": _sha(kit_lines.encode("utf-8"))},
        "docs": [{"path": p, "sha256": _sha(files[p])} for p in docs],
        "items": [_export_item(item, files) for item in items],
    }
    put("export.json", (json.dumps(doc, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
    bad = [(p, forbidden_reason(p)) for p in files if forbidden_reason(p)]
    if bad:
        raise ExportError(f"в экспорт попало запрещённое: {bad}")
    problems, _stats = verify_files(files)
    if problems:
        raise ExportError(f"самопроверка экспорта: {problems[:5]}")
    out.mkdir(parents=True, exist_ok=True)
    for rel, data in files.items():
        target = out / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return {"out": out, "commit": commit, "items": len(items), "files": len(files), "lectures": lecture_ids,
            "practices": built, "bank": bank}


# ---------------------------------------------------------------- CLI
def cli_export(argv=None):
    parser = argparse.ArgumentParser(prog="practice_kit export",
                                     description="Собрать репозиторий читки по practice-kit/export.toml (course-export/2).")
    parser.add_argument("--out", required=True, help="несуществующий или пустой каталог репозитория читки")
    parser.add_argument("--work-root", default=None,
                        help="каталог для временных сборок (опционально; например, для песочницы Windows)")
    args = parser.parse_args(argv)
    try:
        summary = export(args.out, warn=_warn, work_root=args.work_root)
    except ExportError as exc:
        print(f"ОШИБКА ЭКСПОРТА {exc}", file=sys.stderr)
        return 1
    print(f"OK {summary['out']} — предметов {summary['items']}, файлов {summary['files']}, "
          f"практик {len(summary['practices'])}, коммит {summary['commit'][:12]}")
    return 0


def cli_verify(argv=None):
    parser = argparse.ArgumentParser(prog="practice_kit verify",
                                     description="Проверить копию репозитория читки по export.json (без исходников).")
    parser.add_argument("dir", help="каталог репозитория читки")
    args = parser.parse_args(argv)
    errors, stats = verify(args.dir)
    for path, reason in errors:
        print(f"ОШИБКА {path}: {reason}", file=sys.stderr)
    if errors:
        print(f"итог: ошибок — {len(errors)}", file=sys.stderr)
        return 1
    git = ", коммит Publish совпал" if "publish_subject" in stats else ", без .git (коммит не сверялся)"
    print(f"OK {args.dir} — предметов {stats.get('items', 0)}, файлов {stats.get('files', 0)} "
          f"(лекций {stats.get('lectures', 0)}, практик {stats.get('practices', 0)}, разминок {stats.get('bank', 0)}){git}")
    return 0


if __name__ == "__main__":
    sys.exit(cli_export(sys.argv[1:]))
