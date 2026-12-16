"""Экспорт репозитория читки по `export.json` и его проверка (ENV-34e, разделы A–B, E; формат — ENV-34 §E, E1–E6).

    python -m practice_kit export --out <dir>     # собрать репозиторий читки (course-export/1) в пустой каталог
    python -m practice_kit verify <dir>           # проверить копию репозитория читки по export.json, без исходников

Что делает `export`. Вход — `practice-kit/export.toml` (course-export-config/1), каталог курса, `figures/` и кит
того же репозитория; отслеживаемые исходники, которые читает экспорт, должны быть без изменений (`git status`),
версия экспорта — `source.commit` (`git rev-parse HEAD`). Практики пересобираются детерминированно (`build`,
без сети и модели) во временный каталог; `review.reviewer` — из закоммиченной записи
`practice-kit/reviews/<case>@<version>.json` (practice-review/1), её `notebook_sha256` обязан совпасть с ноутбуком
сборки — иначе rc 1, комплект не экспортируется (предохранитель г). Снимки (занятия, банк, README курса, фигуры) —
только отслеживаемые файлы (`git ls-files`), поэтому экспорт из чистого клона того же коммита даёт те же байты
(E6). Всё собирается в памяти, проходит самопроверку (`verify` по дереву в памяти) и только потом пишется в `--out`.

Состав репозитория читки: `README.md` (шаблон кита), `export.json`, `lectures/README.md` (снимок README курса),
`lectures/<NN>/` (снимок занятия без `*.py`, `truth*`, `data/manifest.json`, кэшей + `figures/<slug>/**` внутри
item), `practices/<ПN>/` (`practice.ipynb` и `data/*` сборки без истины, README занятия — **без фигур**: сборки
кита не порождают графических выводов, результаты читаются по таблицам в выводах ноутбука; `figures/p*` экспорт
не читает; если в сборке появится графика — вывод `image/*` или импорт библиотеки графиков — экспорт
останавливается с rc 1, не теряя её молча (`_practice_media_guard`, ENV-55, ADR 0045); в stderr — одна строка
`ИНФО`), `bank/*.md`. Не входят: `practice-kit/**`, `site/**`,
`env/**`, `tests/**`, `reports/**`, `docs/**`, `PLAN.md`, `ai-track/**`, `figures/` корня, README курса в корне,
`figures/<slug>/numbers.md` (протокол сверки, ENV-162 запрещает `numbers.*`) и `run-outputs.json` (не в git).

`export.json` (course-export/1): `schema`, `source{repo, commit, kit_sha256}`, `docs[{path, sha256}]` (README.md и
lectures/README.md), `items[{kind, id, version, path, files[{path, sha256}], practice?}]`; `practice` только у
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
EXPORT_SCHEMA = "course-export/1"
REVIEW_SCHEMA = "practice-review/1"
CONFIG_KEYS = ("schema", "course", "reader_repo", "practice")
PRACTICE_KEYS = ("lesson", "case", "version")
REVIEW_KEYS = ("schema", "case", "version", "reviewer", "notebook_sha256")
TOP_KEYS = ("schema", "source", "docs", "items")
SOURCE_KEYS = ("repo", "commit", "kit_sha256")
ENTRY_KEYS = ("path", "sha256")
ITEM_KEYS = ("kind", "id", "version", "path", "files")
PRACTICE_ITEM_KEYS = ITEM_KEYS + ("practice",)
PRACTICE_E_KEYS = ("skeleton", "case", "dgp", "seed", "llm", "review")
ID_KEYS = ("id", "version", "sha256")
DGP_KEYS = ("id", "sha256")
LLM_KEYS = ("model", "prompt_sha256")
REVIEW_E_KEYS = ("reviewer",)
KINDS = ("lecture", "practice", "bank")
ID_RX = {"lecture": r"\d{2}", "practice": r"П\d", "bank": r"[^/\\]+"}
ITEM_PATH = {"lecture": "lectures/{id}", "practice": "practices/{id}", "bank": "bank/{id}.md"}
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


# ---------------------------------------------------------------- verify: схема course-export/1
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


def _check_item(item, where, err):
    """Один item: вид, id, path, version, files, practice. Возвращает kind или None, если item не разобран."""
    if not isinstance(item, dict):
        err(where, "ожидается объект")
        return None
    kind = item.get("kind")
    if kind not in KINDS:
        err(f"{where}:kind", f"kind = {kind!r}: допустимы {', '.join(KINDS)}")
        return None
    if not _keys(item, PRACTICE_ITEM_KEYS if kind == "practice" else ITEM_KEYS, where, err):
        return None
    ident, path = item["id"], item["path"]
    if not isinstance(ident, str) or not re.fullmatch(ID_RX[kind], ident):
        err(f"{where}:id", f"id = {ident!r} не по виду {kind}")
        return kind
    if path != ITEM_PATH[kind].format(id=ident):
        err(f"{where}:path", f"path = {path!r}: по виду {kind} ожидается {ITEM_PATH[kind].format(id=ident)!r}")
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


def _title(readme_bytes):
    first = readme_bytes.decode("utf-8").split("\n", 1)[0]
    return re.sub(r"^#\s*(?:\d+\.|П\d+\.)\s*", "", first.strip())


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


def _readme(cfg, commit, lectures, practices, bank, titles):
    """README.md репозитория читки — шаблон кита (не снимок исходного README); без времени и абсолютных путей."""
    rows = [f"| лекция | {lid} | lectures/{lid} | {titles[lid]} |" for lid in lectures]
    rows += [f"| практика | {lid} | practices/{lid} | {titles[lid]} |" for lid in practices]
    rows += [f"| разминка | {name[:-3]} | bank/{name} | — |" for name in bank]
    return "\n".join([
        f"# {cfg['course']} — материалы для чтения",
        "",
        "Здесь лежат готовые материалы курса I: лекции, практики и разминки — в том виде, в котором их читает сайт",
        "курса («Лекторий»), и GitHub. Исходников здесь нет: генераторы данных, эталоны, студенческие версии и",
        "внутренние документы в этот репозиторий не попадают.",
        "",
        "## Структура",
        "",
        "```",
        "README.md            что здесь и как читать (этот файл)",
        "export.json          манифест состава: репозиторий, коммит источника, sha256 каждого файла",
        "lectures/README.md   обзор курса и порядок прохождения",
        "lectures/<NN>/       лекция: lecture.ipynb, README.md, assets/, data/, playbook/, figures/",
        "practices/<ПN>/      практика: practice.ipynb, README.md, data/ — без фигур: таблицы в выводах ноутбука",
        "bank/*.md            разминки (index.md первой)",
        "```",
        "",
        "## Как читать",
        "",
        "- Лекции — по порядку прохождения из `lectures/README.md` (модули M1–M7): ноутбук `lecture.ipynb`,",
        "  паспорт занятия — в `README.md` рядом; фигуры — в `figures/` той же папки.",
        "- Практики — ноутбук `practice.ipynb` с данными `data/`: результаты — таблицы в выводах ноутбука,",
        "  отдельных фигур у практик нет; паспорт (цели, время, пререквизиты) — в `README.md`.",
        "- Разминки — `bank/index.md` и файлы рядом.",
        "- Целостность копии: `export.json` хранит sha256 каждого файла и коммит источника (`source.commit`).",
        "",
        "## Состав",
        "",
        "| Раздел | Id | Путь | Название |",
        "|---|---|---|---|",
        *rows,
        "",
        "## Происхождение",
        "",
        f"Материалы собраны экспортом из исходного репозитория, коммит `{commit}`; этот репозиторий — `{cfg['reader_repo']}`.",
        "Состав определяется экспортом, а не правками вручную: любое изменение вне `export.json` ломает проверку копии.",
        "",
    ]).encode("utf-8")


def _export_item(item, files):
    """Item манифеста: ключи в порядке схемы (`practice` — только у практик), files отсортированы по пути."""
    out = {"kind": item["kind"], "id": item["id"], "version": item["version"], "path": item["path"],
           "files": [{"path": p, "sha256": _sha(files[p])} for p in sorted(item["files"])]}
    if "practice" in item:
        out["practice"] = item["practice"]
    return out


def export(out, config_path=CONFIG, warn=_warn):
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
    read_paths = [course_rel, "env/practice.py", "practice_kit/__init__.py", "practice-kit/kit", "practice-kit/domains",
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
    files, items, lecture_ids, practice_ids, built = {}, [], [], [], []

    def put(dst, data):
        if dst in files:
            raise ExportError(f"{dst}: путь повторяется")
        files[dst] = data
        return dst

    # --- лекции: снимок занятия без генераторов, истины, манифеста данных и кэшей + фигуры
    for lid in sorted(k for k in lessons if k[0].isdigit()):
        base = lessons[lid].relative_to(ROOT).as_posix()
        prefix = f"lectures/{lid}"
        item_files = []
        for rel in course_tracked:
            if rel.startswith(base + "/") and not _lecture_excluded(rel[len(base) + 1:]):
                item_files.append(put(f"{prefix}/{rel[len(base) + 1:]}", (ROOT / rel).read_bytes()))
        if f"{prefix}/lecture.ipynb" not in files:
            raise ExportError(f"{base}: lecture.ipynb не отслеживается git")
        item_files += _figures(f"l{lid}", prefix, _sha(files[f"{prefix}/lecture.ipynb"]), files)
        lecture_ids.append(lid)
        items.append({"kind": "lecture", "id": lid, "version": 1, "path": prefix, "files": item_files})

    # --- практики: детерминированная сборка во временный каталог; истина и внутренности комплекта не выходят.
    # Фигур у практик нет (ENV-55, ADR 0045): `figures/p*` относится к ноутбукам каталога курса, а сборки кита
    # графических выводов не порождают; страж ниже останавливает экспорт, если это изменится.
    from . import build as B                     # импорт здесь: verify не зависит от сборщика и env/practice.py

    for lid, case, version in rows:
        review = _load_review(case, version)
        with tempfile.TemporaryDirectory(prefix="practice-kit-export-") as tmp:
            try:
                summary = B.build(case, out=Path(tmp) / f"{case}@{version}", reviewer=review["reviewer"])
            except ExportError:
                raise
            except Exception as exc:
                raise ExportError(f"{case}@{version}: сборка не удалась: {exc}") from exc
            manifest = summary["manifest"]
            prefix = f"practices/{lid}"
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
            item_files += tables + [put(f"{prefix}/README.md", (ROOT / readme_rel).read_bytes())]
            llm = manifest.get("llm")
            items.append({"kind": "practice", "id": lid, "version": version, "path": prefix, "files": item_files,
                          "practice": {
                              "skeleton": {k: manifest["skeleton"][k] for k in ID_KEYS},
                              "case": {k: manifest["case"][k] for k in ID_KEYS},
                              "dgp": {k: manifest["dgp"][k] for k in DGP_KEYS},
                              "seed": manifest["seed"],
                              "llm": None if llm is None else {k: llm[k] for k in LLM_KEYS},
                              "review": {"reviewer": review["reviewer"]}}})
            practice_ids.append(lid)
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

    # --- docs: README репозитория читки (шаблон кита) и снимок README курса
    readme_course = f"{course_rel}/README.md"
    if readme_course not in course_tracked:
        raise ExportError(f"{readme_course}: README курса не отслеживается git")
    docs = [put("lectures/README.md", (ROOT / readme_course).read_bytes())]
    titles = {lid: _title(files[f"{'lectures' if lid[0].isdigit() else 'practices'}/{lid}/README.md"])
              for lid in lecture_ids + practice_ids}
    docs.insert(0, put("README.md", _readme(cfg, commit, lecture_ids, practice_ids, bank, titles)))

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
                                     description="Собрать репозиторий читки по practice-kit/export.toml (course-export/1).")
    parser.add_argument("--out", required=True, help="несуществующий или пустой каталог репозитория читки")
    args = parser.parse_args(argv)
    try:
        summary = export(args.out, warn=_warn)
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
