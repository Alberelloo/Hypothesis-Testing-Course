"""Поимённые записи поздних правок (ENV-25b; механизм LATER_EDITS — прецедент test_Q17 / test_B12a / test_Q05).

Инварианты вида «файл не тронут с базы» после санкционированных правок других задач читаются так:
- файл без записи строго равен базе;
- файл с записью «путь -> задача» строго равен версии самого позднего коммита названной задачи (достижимого из
  `<X>_LATER_FROM`, по умолчанию HEAD) и новее базы; каждая названная задача реально меняла файл после базы
  (мёртвая запись — ошибка), а задачи вне записи файл после базы не трогали.
Переменная `<X>_LATER_FROM=<родитель коммита записи>` делает запись неприменимой и возвращает исходную красную
проверку. Слой перевыполнения ENV-09e (`layer_violations`) вправе менять в ноутбуке только outputs/execution_count
code-ячеек и — если строки SEED не было — добавить одну строку SEED в первую code-ячейку (specs/ENV-09, блок e).

Тестов внутри нет: помощники для test_AI_12, test_AI_24_parity, test_AI_28, test_AI_30, test_AI_31, test_Q15.
"""
import re
import subprocess
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REEXEC_KEYS = ("outputs", "execution_count")      # что меняет перевыполнение в code-ячейке
SEED_LINE = re.compile(r"[ \t]*SEED[ \t]*=[ \t]*\d+[ \t]*(?:#.*)?")


# ---------------------------------------------------------------- git и тексты

def git(*args):
    r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT, stdin=subprocess.DEVNULL,
                       capture_output=True)
    assert r.returncode == 0, f"git {' '.join(args)}: {r.stderr.decode('utf-8', 'replace')}"
    return r.stdout


@lru_cache(maxsize=None)
def rev_text(rev, rel):
    """Текст файла на ревизии; переводы строк — LF (автозамена CRLF при checkout не в счёт)."""
    return git("show", f"{rev}:{rel}").decode("utf-8").replace("\r\n", "\n")


def tree_text(rel):
    """Текст файла в рабочем дереве (read_text приводит переводы строк к LF)."""
    return (ROOT / rel).read_text(encoding="utf-8")


@lru_cache(maxsize=None)
def tracked(rel_dir, rev=None):
    """Отсортированные пути отслеживаемых файлов под rel_dir на ревизии rev (без rev — в индексе, т. е. на HEAD)."""
    args = ("ls-tree", "-r", "--name-only", "-z", rev, "--", rel_dir) if rev else ("ls-files", "-z", "--", rel_dir)
    return tuple(f for f in git(*args).decode("utf-8").split("\0") if f)


def is_task(subj, task):
    """Тема коммита относится к задаче: «<task>: …» или «<task>-<блок>: …» (у ENV-09 темы вида «ENV-09e-p3: …»)."""
    return subj == task or subj.startswith((task + ":", task + "-"))


@lru_cache(maxsize=None)
def is_ancestor(a, b):
    return subprocess.run(["git", "merge-base", "--is-ancestor", a, b], cwd=ROOT, stdin=subprocess.DEVNULL,
                          capture_output=True).returncode == 0


@lru_cache(maxsize=None)
def has_file(rev, rel):
    """Есть ли файл rel на ревизии rev (нет — например, у родителя коммита, создавшего файл)."""
    return subprocess.run(["git", "cat-file", "-e", f"{rev}:{rel}"], cwd=ROOT, stdin=subprocess.DEVNULL,
                          capture_output=True).returncode == 0


def _tasks(tasks):
    return (tasks,) if isinstance(tasks, str) else tuple(tasks)


@lru_cache(maxsize=None)
def _log(rel, later_from):
    """((sha, тема), …) коммитов, меняющих rel и достижимых из later_from, — от новых к старым."""
    return tuple(ln.split("\t", 1) for ln in
                 git("log", later_from, "--format=%H%x09%s", "--", rel).decode("utf-8").splitlines())


def named_commits(rel, base, tasks, later_from):
    """((sha, тема), …) коммитов названных задач записи, меняющих rel после базы."""
    tasks = _tasks(tasks)
    return [(h, s) for h, s in _log(rel, later_from) if is_ancestor(base, h) and any(is_task(s, t) for t in tasks)]


def foreign_commits(rel, base, tasks, later_from):
    """((sha, тема), …) коммитов после базы, меняющих rel, с темами задач вне записи."""
    named = {h for h, _ in named_commits(rel, base, tasks, later_from)}
    return [(h, s) for h, s in _log(rel, later_from) if h not in named and is_ancestor(base, h)]


# ---------------------------------------------------------------- записи «файл -> задача»

def later_errors(base, rel, tasks, later_from, text=None):
    """Защита записи «rel -> tasks» (пустой список = норма):
    (1) каждая названная задача меняла файл после базы (мёртвая запись — ошибка);
    (2) после базы файл не трогала ни одна задача вне записи;
    (3) файл строго равен версии самого позднего коммита записи. Запись неприменима (её коммитов нет в later_from) —
        файл обязан быть строго равен базе. text — подмена текста файла в памяти (детекторы)."""
    tasks = _tasks(tasks)
    named = named_commits(rel, base, tasks, later_from)
    cur = tree_text(rel) if text is None else text
    if not named:
        return [] if cur == rev_text(base, rel) else [f"{rel}: изменён относительно базы {base}, санкционированной записи нет"]
    errs = []
    dead = [t for t in tasks if not any(is_task(s, t) for _, s in named)]
    if dead:
        errs.append(f"{rel}: мёртвая запись {dead}: нет коммита задачи, меняющего файл после базы")
    foreign = foreign_commits(rel, base, tasks, later_from)
    if foreign:
        errs.append(f"{rel}: файл после базы меняли задачи вне записи: {[f'{h[:7]} {s}' for h, s in foreign]}")
    sha, subj = named[0]
    if cur != rev_text(sha, rel):
        errs.append(f"{rel}: ≠ версии коммита {sha[:7]} ({subj.split(':')[0]})")
    return errs


def untouched_errors(base, rels, later_edits, later_from, texts=None):
    """INV «файлы не тронуты» с поимёнными записями (пустой список = норма): файл без записи строго равен базе,
    файл с записью — по later_errors. later_edits: {rel: задача или кортеж задач}; texts — {rel: текст} подмены
    в памяти (детекторы)."""
    texts = texts or {}
    errs = []
    for rel in rels:
        if rel in later_edits:
            errs += later_errors(base, rel, later_edits[rel], later_from, texts.get(rel))
        elif texts.get(rel, tree_text(rel)) != rev_text(base, rel):
            errs.append(f"{rel}: изменён относительно базы {base}")
    return errs


# ---------------------------------------------------------------- слой перевыполнения ENV-09e

def src(cell):
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def by_id(nb, cid):
    return next(c for c in nb["cells"] if c.get("id") == cid)


def seed_only_source(b, h):
    """source code-ячейки h отличается от b ровно на одну добавленную строку `SEED = <целое>`; строки b не тронуты."""
    bl, hl = src(b).splitlines(keepends=True), src(h).splitlines(keepends=True)
    seeds = [ln for ln in hl if SEED_LINE.fullmatch(ln.rstrip("\r\n"))]
    return len(seeds) == 1 and len(hl) == len(bl) + 1 and [ln for ln in hl if ln not in seeds] == bl


def layer_violations(before, after):
    """Чем коммит слоя меняет ноутбук относительно своего родителя сверх разрешённого (пустой список = норма):
    тот же список id в том же порядке, те же верхнеуровневые ключи; code-ячейка — только outputs/execution_count и —
    если строки SEED не было ни в одной code-ячейке родителя — одна строка SEED в первой code-ячейке; markdown — никак."""
    errs = []
    if [c.get("id") for c in before["cells"]] != [c.get("id") for c in after["cells"]]:
        errs.append("списки id различаются или порядок другой")
    for k in sorted(set(before) | set(after)):
        if k != "cells" and before.get(k) != after.get(k):
            errs.append(f"верхнеуровневое {k} различается")
    code_b = [c for c in before["cells"] if c.get("cell_type") == "code"]
    first = code_b[0].get("id") if code_b else None
    has_seed = any(SEED_LINE.fullmatch(ln) for c in code_b for ln in src(c).splitlines())
    ab = {c.get("id"): c for c in before["cells"]}
    for c in after["cells"]:
        b = ab.get(c.get("id"))
        if b is None:
            continue
        diff = sorted(k for k in set(b) | set(c) if b.get(k) != c.get(k))
        rest = [k for k in diff if k not in REEXEC_KEYS]
        if rest and not (b.get("cell_type") == c.get("cell_type") == "code" and rest == ["source"]
                         and c.get("id") == first and not has_seed and seed_only_source(b, c)):
            errs.append(f"{c.get('id')}: слой меняет {diff}")
    return errs


def moved_outputs(before, after):
    """id code-ячеек, в которых слой перенёс outputs относительно родителя."""
    ab = {c.get("id"): c for c in before["cells"]}
    return [c.get("id") for c in after["cells"] if c.get("cell_type") == "code"
            and c.get("outputs") != ab.get(c.get("id"), {}).get("outputs")]
