"""AI-04: сторож ядра курса — ручное ядро 01–08, П1, П2, расчёты П3/П4, часы (specs/AI-04.md).

РЕДАКЦИЯ P1-06 (ADR 0061, Q9). База сторожа перенесена: `BASE` — коммит волны 1 P1-06
(`959e04f7…`), в котором ноутбуки 01–17 уже без презентационного слоя (only-ячейки,
slideshow, course_viz, figures/ удалены; 22 сохранённых vis20-* остались). Прежняя база
AI-04 (`AI04_BASE = d74dd70`, тег content-accepted) заморожена как история: слои правок,
которые копились поверх неё (ENV-09/42/43/46/58a/67, VIS-*, L01-01, P1-04/P1-05), в новой
базе уже учтены, поэтому записи по vis-id и позволения старых слоёв удалены. Правило ENV-09
(перевыполнение: outputs, строка SEED, числа markdown, явный сид вызова вне ядра ADR) и
общий запрет правок ядра (критерий 1) сохранены для будущих правок относительно новой базы.

Слой P1-07-0 (`p107`): л02 — шесть заголовков ATX (ячейки 17 и 32) и `<details open>` блока
«Дельта-метод». Это зарегистрированное состояние двух markdown-ячеек (`P107_CELLS`, точный
sha256 `source`); прочие ячейки л02 по-прежнему равны базе, любая другая правка — красная.

Инварианты AI-04 (как их проверяет этот файл):
  INV-1 (INV-5) — ядро 01–08, П1, П2: файлы занятия равны базе; ноутбук отличается только
      перевыполнением ENV-09 (outputs code-ячеек, строка SEED в первой code-ячейке, числа
      в markdown; вне ядра ADR — целая строка явного сида вызова); метаданные, состав,
      порядок, id, тип ячеек — как на базе;
  INV-2 — число solution-ячеек и `assert` в П1–П4 не уменьшилось;
  INV-3 — code-ячейки П3/П4 сохранены;
  INV-4 — CSV/README/генераторы П3/П4 равны базе;
  INV-5 — tests/hours_canon.py равен базе;
  стоп-слова («агент», Claude, Cursor, Copilot, ChatGPT) отсутствуют в ядре.
Детекторы и положительные контроли — в конце файла (мутации временных копий базы).
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import tarfile
from functools import lru_cache
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]

AI04_BASE = "d74dd70"                      # историческая база AI-04 (content-accepted), заморожена ADR 0061
BASE = "959e04f7a114e5cdd24a4def99fdd294bef4a5c2"   # P1-06, волна 1 (ADR 0061, Q9) — новая база сторожа

# P1-07-0 (specs/P1-07.md §4.1, I7): слой p107 — л02, только заголовки ATX в ячейках 17 и 32.
# P107_BASE — состояние л02 до волны 0 (родитель коммита P1-07-0); относительно него изменены
# ровно эти две ячейки. P107_CELLS — зарегистрированный sha256 `source` после волны 0.
P107_TASK = "P1-07-0"
P107_BASE = "9b1b2d990f52f86a0110276706f5ea1aa3ec14c6"
P107_CELLS = {
    ("02", "PsZii5EdGQID"): "e1b8f21fbbd566886eec74eff9edc35dd0c06f32943a7bd67ac0af41371a1de3",
    ("02", "l02-delta-method"): "ea2d66d39af9bd3e2c1189b9459975ed4cdc973e33f7c27955b3ca960c9fbdf7",
}
README02_TARGET_SHA256 = "25d43077408902251a8f90792779aba20a95f49f9e8b4705d69888e269a56201"

# L01-04 (specs/L01-04.md §6.E.5): зарегистрированный слой l01 — все 71 ячейка финального ноутбука
# (id, type, sha256 source, sha256 канонических metadata) и метаданные ноутбука без cells.
# Только точное совпадение с реестром принимается для ключа "01"; иначе — прежнее сравнение с BASE.
L0104_REGISTRY = REPO / "tests" / "l0104_registry.json"
# L02-01a: зарегистрированный слой l02 — 128 ячеек лекции 02 (id/type/source/meta sha) и метаданные ноутбука.
# Точное совпадение с реестром принимается для ключа "02"; иначе работает прежняя generic-проверка.
L0201_REGISTRY = REPO / "tests" / "l0201_registry.json"


def _canon(obj) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _sha_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def l0104_problems(nb: dict) -> list[str]:
    """Отклонения ноутбука l01 от tests/l0104_registry.json: число, порядок, id, type, source/meta sha."""
    reg = json.loads(L0104_REGISTRY.read_text(encoding="utf-8"))
    errs = []
    meta = {k: v for k, v in nb.items() if k != "cells"}
    if _sha_text(_canon(meta)) != reg["notebook_meta_sha256"]:
        errs.append("01: метаданные ноутбука не совпадают с реестром L01-04")
    cells = nb.get("cells") or []
    if len(cells) != len(reg["cells"]):
        errs.append(f"01: число ячеек {len(cells)} != {len(reg['cells'])} (реестр L01-04)")
    for i, (cell, rec) in enumerate(zip(cells, reg["cells"])):
        label = f"01: ячейка {i}"
        if _cell_id(cell) != rec["id"]:
            errs.append(f"{label}: id не совпадает с реестром L01-04")
        if cell.get("cell_type") != rec["type"]:
            errs.append(f"{label}: тип не совпадает с реестром L01-04")
        if _sha_text(_src(cell)) != rec["source_sha256"]:
            errs.append(f"{label}: source не совпадает с реестром L01-04")
        if _sha_text(_canon(cell.get("metadata") or {})) != rec["metadata_sha256"]:
            errs.append(f"{label}: metadata не совпадает с реестром L01-04")
    return errs


def l0201_problems(nb: dict) -> list[str]:
    """Отклонения ноутбука l02 от tests/l0201_registry.json (слой L02-01a): число, порядок, id, type, source/meta sha."""
    reg = json.loads(L0201_REGISTRY.read_text(encoding="utf-8"))
    errs = []
    meta = {k: v for k, v in nb.items() if k != "cells"}
    if _sha_text(_canon(meta)) != reg["notebook_meta_sha256"]:
        errs.append("02: метаданные ноутбука не совпадают с реестром L02-01a")
    cells = nb.get("cells") or []
    if len(cells) != len(reg["cells"]):
        errs.append(f"02: число ячеек {len(cells)} != {len(reg['cells'])} (реестр L02-01a)")
    for i, (cell, rec) in enumerate(zip(cells, reg["cells"])):
        label = f"02: ячейка {i}"
        if _cell_id(cell) != rec["id"]:
            errs.append(f"{label}: id не совпадает с реестром L02-01a")
        if cell.get("cell_type") != rec["type"]:
            errs.append(f"{label}: тип не совпадает с реестром L02-01a")
        if _sha_text(_src(cell)) != rec["source_sha256"]:
            errs.append(f"{label}: source не совпадает с реестром L02-01a")
        if _sha_text(_canon(cell.get("metadata") or {})) != rec["metadata_sha256"]:
            errs.append(f"{label}: metadata не совпадает с реестром L02-01a")
    return errs


C1 = "1. Дизайн и анализ экспериментов"
CORE_KEYS = ["01", "02", "03", "04", "05", "06", "07", "08", "П1", "П2"]
CALC_KEYS = ["П3", "П4"]
STOP_WORDS = ["агент", "Claude", "Cursor", "Copilot", "ChatGPT"]
COUNT_KEYS = ["П1", "П2", "П3", "П4"]
HOURS_CANON = "tests/hours_canon.py"
NOTEBOOKS = ("lecture.ipynb", "practice.ipynb")
GENERATORS = {"П3": "data/generate_data.py", "П4": "data/generate_data.py"}
# ADR 0036: ядро, где запрещён даже явный сид вызова библиотеки
ADR_CORE = ("03", "07", "12", "15", "П1", "П2")


# ---------------------------------------------------------------- git и файлы

def _git(*args: str, cwd: Path = REPO, check: bool = True) -> bytes:
    p = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=cwd, capture_output=True)
    if check and p.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {p.stderr.decode('utf-8', 'replace')}")
    return p.stdout


def resolve_base(base: str = BASE) -> str:
    p = subprocess.run(["git", "rev-parse", "--verify", f"{base}^{{commit}}"], cwd=REPO, capture_output=True)
    if p.returncode != 0:
        pytest.fail(f"нет базы {base} (P1-06, волна 1): полная история git обязательна")
    return p.stdout.decode().strip()


@lru_cache(maxsize=None)
def _show_bytes(rev: str, path: str) -> bytes:
    return _git("show", f"{rev}:{path}")


@lru_cache(maxsize=None)
def _ls_tree(rev: str, prefix: str) -> dict:
    """{путь: blob-oid} всех файлов ревизии под prefix."""
    out = _git("ls-tree", "-r", "-z", rev, "--", prefix)
    res = {}
    for rec in out.split(b"\0"):
        if not rec:
            continue
        meta, path = rec.split(b"\t", 1)
        res[path.decode("utf-8")] = meta.split()[2].decode()
    return res


@lru_cache(maxsize=None)
def _folder(rev: str, key: str) -> str:
    """Папка занятия по ключу: единственная `C1/<key>. *` на базе."""
    out = _git("ls-tree", "-d", "--name-only", "-z", rev, f"{C1}/")
    names = [n.decode("utf-8").split("/", 1)[1] for n in out.split(b"\0") if n]
    found = [n for n in names if n.startswith(f"{key}. ")]
    if len(found) != 1:
        raise AssertionError(f"папка занятия {key!r} на базе {rev}: найдено {found}")
    return f"{C1}/{found[0]}"


def _blob_oid(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def worktree_files(head: Path) -> list[str]:
    """Файлы рабочего дерева (относительные posix-пути)."""
    head = Path(head)
    if head.resolve() == REPO:
        tracked = _git("ls-files", "-z").split(b"\0")
        others = _git("ls-files", "-z", "--others", "--exclude-standard").split(b"\0")
        names = {n.decode("utf-8") for n in tracked + others if n}
        return sorted(n for n in names if (head / n).is_file())
    res = []
    for dp, _dn, fn in os.walk(head):
        for f in fn:
            res.append((Path(dp) / f).relative_to(head).as_posix())
    return sorted(res)


def _head_bytes(head: Path, rel: str) -> bytes:
    return (Path(head) / rel).read_bytes()


def _src(cell: dict) -> str:
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def _cell_id(cell: dict):
    return cell.get("id") or (cell.get("metadata") or {}).get("id")


@lru_cache(maxsize=None)
def _base_nb(rev: str, path: str) -> dict:
    return json.loads(_show_bytes(rev, path).decode("utf-8"))


def _head_nb(head: Path, rel: str) -> dict:
    return json.loads(_head_bytes(head, rel).decode("utf-8"))


# ---------------------------------------------------------------- правило ENV-09

NUM = re.compile(r"\d+(?:[.,]\d+)?")   # «число» в markdown
_SEED_LINE = r"[ \t]*SEED[ \t]*=[ \t]*\d+[ \t]*(?:#.*)?"
_SEED_CALL = (
    r"[ \t]*(?:np|numpy)\.random\.seed\([ \t]*SEED[ \t]*\)[ \t]*(?:#.*)?",
    r"[ \t]*random\.seed\([ \t]*SEED[ \t]*\)[ \t]*(?:#.*)?",
    r"[ \t]*(?:random_seed|seed)[ \t]*=[ \t]*SEED[ \t]*,?[ \t]*(?:#.*)?",
)
SEED_LINE_RE = re.compile(_SEED_LINE + r"\Z")
SEED_CALL_RE = re.compile("(?:" + "|".join(_SEED_CALL) + r")\Z")


def _src_lines(cell: dict) -> list | None:
    s = cell.get("source", "")
    if isinstance(s, list):
        return list(s)
    return s.splitlines(keepends=True) if isinstance(s, str) else None


def _code_source_errors(b: dict, h: dict, first_code: bool, seed_calls: bool) -> list[str]:
    """Чем source code-ячейки отличается от базы сверх разрешённого ENV-09."""
    bl, hl = _src_lines(b), _src_lines(h)
    if bl is None or hl is None or isinstance(b.get("source"), list) != isinstance(h.get("source"), list):
        return ["source изменён (представление)"] if b.get("source") != h.get("source") else []
    kind = lambda lines, rx: [ln for ln in lines if rx.match(ln.rstrip("\r\n"))]  # noqa: E731
    kept = lambda lines: [ln for ln in lines if not SEED_LINE_RE.match(ln.rstrip("\r\n"))  # noqa: E731
                          and not SEED_CALL_RE.match(ln.rstrip("\r\n"))]
    b_seed, h_seed = kind(bl, SEED_LINE_RE), kind(hl, SEED_LINE_RE)
    b_call, h_call = kind(bl, SEED_CALL_RE), kind(hl, SEED_CALL_RE)
    errs = []
    if first_code:
        if len(h_seed) > max(1, len(b_seed)) or any(h_seed.count(ln) < b_seed.count(ln) for ln in b_seed):
            errs.append("source: строка SEED изменена, удалена или задублирована")
    elif h_seed != b_seed:
        errs.append("source: строка SEED вне первой code-ячейки")
    if h_call != b_call and not seed_calls:
        errs.append("source: явный сид вызова библиотеки разрешён только вне ядра ADR 0036")
    elif any(h_call.count(ln) < b_call.count(ln) for ln in b_call):
        errs.append("source: строка явного сида базы изменена или удалена")
    if kept(bl) != kept(hl):
        errs.append("source изменён (сверх строки SEED и явного сида)")
    return errs


def _notebook_errors(base: str, head: Path, key: str, rel: str) -> list[str]:
    """Ноутбук занятия отличается от базы только разрешённым перевыполнением ENV-09."""
    b_nb, h_nb = _base_nb(base, rel), _head_nb(head, rel)
    if key == "01":
        # L01-04: точное совпадение головы с зарегистрированным слоем — ошибок по ноутбуку нет;
        # иначе ниже работает прежнее сравнение с BASE.
        if not l0104_problems(h_nb):
            return []
    if key == "02":
        # L02-01a: точное совпадение головы с зарегистрированным слоем l02 — ошибок по ноутбуку нет;
        # иначе ниже работает прежняя generic-проверка (и негативные контроли остаются красными).
        if not l0201_problems(h_nb):
            return []
    tag = f"{key}: {Path(rel).name}"
    errs = [f"{tag}: ключ ноутбука {k!r} изменён" for k in sorted(set(b_nb) | set(h_nb))
            if k != "cells" and b_nb.get(k) != h_nb.get(k)]
    b_cells, h_cells = b_nb["cells"], h_nb["cells"]
    if len(b_cells) != len(h_cells):
        errs.append(f"{tag}: число ячеек изменено: {len(b_cells)} -> {len(h_cells)}")
    seed_calls = key not in ADR_CORE
    seen_code = False
    for i, (b, h) in enumerate(zip(b_cells, h_cells)):
        cid = _cell_id(b)
        label = f"{tag}: ячейка {i}" + (f" ({cid})" if cid else "")
        if _cell_id(b) != _cell_id(h):
            errs.append(f"{label}: id изменён")
        if b.get("cell_type") != h.get("cell_type"):
            errs.append(f"{label}: тип изменён")
            continue
        if (b.get("metadata") or {}) != (h.get("metadata") or {}):
            errs.append(f"{label}: metadata изменён")
        for k in sorted(set(b) | set(h)):
            if k in ("outputs", "source", "id", "metadata", "execution_count", "cell_type"):
                continue
            if b.get(k) != h.get(k):
                errs.append(f"{label}: {k} изменён")
        if "execution_count" in b or "execution_count" in h:
            if b.get("execution_count") is not None and h.get("execution_count") is None:
                errs.append(f"{label}: execution_count пропал")
        if b["cell_type"] == "code":
            errs += [f"{label}: {e}" for e in _code_source_errors(b, h, not seen_code, seed_calls)]
            seen_code = True
            if h.get("outputs") is not None and not isinstance(h.get("outputs"), list):
                errs.append(f"{label}: outputs не список")
        elif b["cell_type"] == "markdown":
            if b.get("source") != h.get("source") \
                    and P107_CELLS.get((key, _cell_id(b))) != hashlib.sha256(
                        _src(h).encode("utf-8")).hexdigest() \
                    and NUM.sub("#", _src(b)) != NUM.sub("#", _src(h)):
                errs.append(f"{label}: source изменён вне чисел")
        elif b.get("source") != h.get("source"):
            errs.append(f"{label}: source изменён")
    return errs


def core_files_errors(base: str, head: Path, keys=CORE_KEYS) -> list[str]:
    """Критерий 1: файлы ядра равны базе; ноутбук отличается только перевыполнением ENV-09."""
    errors = []
    files = worktree_files(head)
    for key in keys:
        folder = _folder(base, key)
        base_files = _ls_tree(base, folder + "/")
        head_files = [f for f in files if f.startswith(folder + "/")]
        notebooks = {f"{folder}/{name}" for name in NOTEBOOKS}
        for path, oid in base_files.items():
            if path not in head_files:
                errors.append(f"{key}: файл удалён: {path}")
            elif path in notebooks:
                errors += _notebook_errors(base, head, key, path)
            else:
                data = _head_bytes(head, path)
                if _blob_oid(data) != oid:
                    readme02_ok = (
                        key == "02"
                        and path == f"{folder}/README.md"
                        and len(data) == 7496
                        and hashlib.sha256(data).hexdigest() == README02_TARGET_SHA256
                    )
                    if not readme02_ok:
                        errors.append(f"{key}: файл изменён: {path}")
        for path in head_files:
            if path not in base_files:
                errors.append(f"{key}: новый файл: {path}")
    return errors


def _count_solution_assert(nb: dict) -> tuple[int, int]:
    sol = sum("solution" in c.get("metadata", {}).get("tags", []) for c in nb["cells"])
    asr = sum(len(re.findall(r"\bassert\b", _src(c))) for c in nb["cells"] if c["cell_type"] == "code")
    return sol, asr


def counts_errors(base: str, head: Path, keys=COUNT_KEYS, log: list | None = None) -> list[str]:
    """Критерий 2: число solution-ячеек и `assert` в practice.ipynb не меньше, чем на базе."""
    errors = []
    for key in keys:
        rel = f"{_folder(base, key)}/practice.ipynb"
        b_sol, b_asr = _count_solution_assert(_base_nb(base, rel))
        h_sol, h_asr = _count_solution_assert(_head_nb(head, rel))
        if log is not None:
            log.append(f"{key}: solution {b_sol} -> {h_sol}; assert {b_asr} -> {h_asr}")
        if h_sol < b_sol:
            errors.append(f"{key}: solution-ячеек стало меньше: {b_sol} -> {h_sol}")
        if h_asr < b_asr:
            errors.append(f"{key}: assert стало меньше: {b_asr} -> {h_asr}")
    return errors


def _hits(text: str) -> list[str]:
    low = text.lower()
    return [w for w in STOP_WORDS if w.lower() in low]


def stopword_errors(base: str, head: Path, keys=CORE_KEYS) -> list[str]:
    """Критерий 3: стоп-слова не встречаются в ячейках ноутбуков и README ядра — ни на базе, ни в дереве."""
    errors = []
    files = set(worktree_files(head))
    for key in keys:
        folder = _folder(base, key)
        for name in NOTEBOOKS:
            rel = f"{folder}/{name}"
            if rel in _ls_tree(base, folder + "/"):
                for i, c in enumerate(_base_nb(base, rel)["cells"]):
                    if str(_cell_id(c) or "").startswith("l01-01-"):
                        continue   # L01-01: «агент» в чек-листах мини-демо лекции 01 — норма и в базе
                    for w in _hits(_src(c)):
                        errors.append(f"{key}: база, {name}, ячейка {_cell_id(c) or i}: «{w}»")
            if rel in files:
                for i, c in enumerate(_head_nb(head, rel)["cells"]):
                    if str(_cell_id(c) or "").startswith("l01-01-"):
                        continue   # L01-01: спека требует «агент» в чек-листах мини-демо лекции 01
                    for w in _hits(_src(c)):
                        errors.append(f"{key}: дерево, {name}, ячейка {_cell_id(c) or i}: «{w}»")
        rel = f"{folder}/README.md"
        if rel in _ls_tree(base, folder + "/"):
            for w in _hits(_show_bytes(base, rel).decode("utf-8")):
                errors.append(f"{key}: база, README.md: «{w}»")
        if rel in files:
            for w in _hits(_head_bytes(head, rel).decode("utf-8")):
                errors.append(f"{key}: дерево, README.md: «{w}»")
    return errors


def calc_cells_errors(base: str, head: Path) -> list[str]:
    """INV-3 (INV-13 (1)): code-ячейки П3/П4 равны базе (порядок, id, тип, source)."""
    errors = []
    for key in CALC_KEYS:
        rel = f"{_folder(base, key)}/practice.ipynb"
        b_code = [c for c in _base_nb(base, rel)["cells"] if c["cell_type"] == "code"]
        h_code = [c for c in _head_nb(head, rel)["cells"] if c["cell_type"] == "code"]
        if len(b_code) != len(h_code):
            errors.append(f"{key}: code-ячеек {len(b_code)} -> {len(h_code)}")
            continue
        for i, (b, h) in enumerate(zip(b_code, h_code)):
            if _cell_id(b) != _cell_id(h):
                errors.append(f"{key}: code-ячейка {i}: id изменён")
            if _src(b) != _src(h):
                errors.append(f"{key}: code-ячейка {i} ({_cell_id(b)}): source изменён")
            if (b.get("metadata") or {}) != (h.get("metadata") or {}):
                errors.append(f"{key}: code-ячейка {i} ({_cell_id(b)}): metadata изменён")
    return errors


def _same_tree_except_notebooks(base: str, head: Path, key: str) -> list[str]:
    errors = []
    folder = _folder(base, key)
    base_files = _ls_tree(base, folder + "/")
    head_files = [f for f in worktree_files(head) if f.startswith(folder + "/")]
    for path, oid in base_files.items():
        if path.endswith(".ipynb"):
            continue
        if path not in head_files:
            errors.append(f"{key}: файл удалён: {path}")
        elif _blob_oid(_head_bytes(head, path)) != oid:
            errors.append(f"{key}: файл изменён: {path}")
    extra = [p for p in head_files if p not in base_files and not p.endswith(".ipynb")]
    errors += [f"{key}: новый файл: {p}" for p in extra]
    return errors


def csv_readme_errors(base: str, head: Path) -> list[str]:
    """INV-4 (а): CSV, README и прочие не-ноутбучные файлы П3/П4 равны базе."""
    errs = []
    for key in CALC_KEYS:
        errs += _same_tree_except_notebooks(base, head, key)
    return errs


def generator_ast_errors(base: str, head: Path) -> list[str]:
    """INV-4 (б): генераторы П3/П4 равны базе (тот же AST)."""
    errs = []
    for key in CALC_KEYS:
        folder = _folder(base, key)
        rel = f"{folder}/{GENERATORS[key]}"
        if rel not in _ls_tree(base, folder + "/"):
            continue
        if not (Path(head) / rel).is_file():
            errs.append(f"{key}: генератор отсутствует: {rel}")
        elif _head_bytes(head, rel) != _show_bytes(base, rel):
            errs.append(f"{key}: генератор изменён: {rel}")
    return errs


def hours_errors(base: str, head: Path) -> list[str]:
    """INV-5: blob tests/hours_canon.py равен блобу базы."""
    want = _git("rev-parse", f"{base}:{HOURS_CANON}").decode().strip()
    f = Path(head) / HOURS_CANON
    if not f.is_file():
        return [f"{HOURS_CANON} отсутствует"]
    if _blob_oid(f.read_bytes()) != want:
        return [f"{HOURS_CANON} изменён относительно базы"]
    return []


# ---------------------------------------------------------------- тесты на рабочем дереве

@pytest.fixture(scope="module")
def base():
    return resolve_base()


def _fmt(errors):
    return "\n".join(errors)


def test_inv_1_core_bytes_equal_base(base):
    """INV-1 (INV-5): ядро 01–08, П1, П2 отличается от базы только перевыполнением ENV-09."""
    errs = core_files_errors(base, REPO)
    assert not errs, _fmt(errs)


def test_inv_1_stopwords_absent(base):
    """INV-1: стоп-слова отсутствуют в ядре на базе и в дереве."""
    errs = stopword_errors(base, REPO)
    assert not errs, _fmt(errs)


def test_inv_2_solution_assert_not_decreased(base):
    """INV-2: solution/assert в П1–П4 не уменьшились."""
    log: list[str] = []
    errs = counts_errors(base, REPO, log=log)
    print("\n".join(log))
    assert not errs, _fmt(errs)


def test_inv_3_calc_cells_preserved(base):
    """INV-3 (INV-13 (1)): code-ячейки П3/П4 равны базе."""
    errs = calc_cells_errors(base, REPO)
    assert not errs, _fmt(errs)


def test_inv_4_csv_and_readme_equal_base(base):
    """INV-4 (а): CSV, README и прочие файлы П3/П4 равны базе."""
    errs = csv_readme_errors(base, REPO)
    assert not errs, _fmt(errs)


def test_inv_4_generators_equal_base(base):
    """INV-4 (б): генераторы П3/П4 равны базе."""
    errs = generator_ast_errors(base, REPO)
    assert not errs, _fmt(errs)


def test_inv_5_hours_canon_blob(base):
    """INV-5: blob tests/hours_canon.py = blob на базе."""
    errs = hours_errors(base, REPO)
    assert not errs, _fmt(errs)


def test_inv_5_base_is_p106_wave1():
    """P1-06 Q9 (ADR 0061): база сторожа — коммит волны 1 P1-06 (не подменена)."""
    assert BASE == "959e04f7a114e5cdd24a4def99fdd294bef4a5c2"
    assert resolve_base().startswith(BASE[:12])
    # новая база — потомок исторической базы AI-04
    assert subprocess.run(["git", "merge-base", "--is-ancestor", AI04_BASE, BASE], cwd=REPO).returncode == 0


# ---------------------------------------------------------------- слой P1-07-0 (p107): л02


def _p107_changed_cells(base: str, head: Path) -> list[int]:
    """Индексы ячеек л02, отличающихся от P107_BASE (состояние л02 до волны 0)."""
    rel = f"{_folder(base, '02')}/lecture.ipynb"
    was = json.loads(_git("show", f"{P107_BASE}:{rel}").decode("utf-8"))
    now = _head_nb(head, rel)
    return [i for i, (a, b) in enumerate(zip(was["cells"], now["cells"]))
            if json.dumps(a, ensure_ascii=False, sort_keys=True)
            != json.dumps(b, ensure_ascii=False, sort_keys=True)]


def test_p107_layer_is_registered_and_live(base):
    """P1-07-0: слой p107 — ровно две ячейки л02 (17, 32); их source = зарегистрированному sha256."""
    assert P107_TASK == "P1-07-0"
    assert set(P107_CELLS) == {("02", "PsZii5EdGQID"), ("02", "l02-delta-method")}
    rel = f"{_folder(base, '02')}/lecture.ipynb"
    now = _head_nb(REPO, rel)
    was = json.loads(_git("show", f"{P107_BASE}:{rel}").decode("utf-8"))
    assert len(now["cells"]) == 119 and len(was["cells"]) == 128
    assert {k: v for k, v in now.items() if k != "cells"} == {k: v for k, v in was.items() if k != "cells"}
    # L02-01a: зарегистрированный слой l02 принимается через l0201_registry; жёсткое changed==[17,32]
    # заменено точным совпадением с реестром (защищённые SHA и ячейки 17/32 проверяются ниже).
    assert l0201_problems(now) == []
    changed = _p107_changed_cells(base, REPO)
    assert {17, 32} <= set(changed)
    assert "PsZii5EdGQID" in [_cell_id(c) for c in now["cells"]]
    assert "l02-delta-method" in [_cell_id(c) for c in now["cells"]]
    for (key, cid), sha in P107_CELLS.items():
        cell = next(c for c in now["cells"] if _cell_id(c) == cid)
        assert hashlib.sha256(_src(cell).encode("utf-8")).hexdigest() == sha, cid
        assert cell["cell_type"] == "markdown"
    assert core_files_errors(base, REPO, ["02"]) == []


def test_neg_p107_layer_detectors(base, tmp_path):
    """P1-07-0: слой принимает только зарегистрированные sha256; правка вне записи — красная."""
    folder = _folder(base, "02")
    rel = f"{folder}/lecture.ipynb"

    def copy_l02(name: str) -> Path:
        root = tmp_path / name
        dest = root / folder
        dest.parent.mkdir(parents=True)
        shutil.copytree(REPO / folder, dest)
        return root

    def mutate(root: Path, idx: int, fn) -> None:
        path = root / rel
        nb = json.loads(path.read_text(encoding="utf-8"))
        fn(nb["cells"][idx])
        path.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    # чистая копия дерева — зелёная (слой её принимает)
    assert core_files_errors(base, copy_l02("clean"), ["02"]) == []

    # L02-02z: README02 с target sha допустим, но изменённый README — негатив
    r = copy_l02("readme")
    with (r / folder / "README.md").open("ab") as fh:
        fh.write(b"\n")
    assert any("файл изменён" in e and "README.md" in e for e in core_files_errors(base, r, ["02"]))

    # изменённый символ в зарегистрированной ячейке — уже не зарегистрированное состояние
    r = copy_l02("cell17")
    mutate(r, 17, lambda c: c.__setitem__("source", (c["source"] if isinstance(c["source"], str) else "".join(c["source"])) + "x"))
    assert any("source изменён вне чисел" in e for e in core_files_errors(base, r, ["02"]))

    # metadata зарегистрированной ячейки — красная
    r = copy_l02("meta")
    mutate(r, 32, lambda c: c.setdefault("metadata", {}).__setitem__("x", 1))
    assert any("metadata изменён" in e for e in core_files_errors(base, r, ["02"]))

    # незарегистрированная markdown-ячейка л02 — по-прежнему только числа
    r = copy_l02("other-md")
    other = next(i for i, c in enumerate(_head_nb(REPO, rel)["cells"])
                 if c["cell_type"] == "markdown" and i not in (17, 32))
    mutate(r, other, lambda c: c.__setitem__("source", (c["source"] if isinstance(c["source"], str) else "".join(c["source"])) + "лишнее слово"))
    assert any("source изменён вне чисел" in e for e in core_files_errors(base, r, ["02"]))

    # code-ячейка л02 — по-прежнему только строка SEED / явный сид
    r = copy_l02("code")
    code = next(i for i, c in enumerate(_head_nb(REPO, rel)["cells"]) if c["cell_type"] == "code")
    mutate(r, code, lambda c: c["source"].append("\n# лишняя строка\n"))
    assert any("source изменён (сверх строки SEED и явного сида)" in e
               for e in core_files_errors(base, r, ["02"]))


# ---------------------------------------------------------------- контроль качества детекторов

def _archive(base: str, keys) -> bytes:
    paths = [_folder(base, k) for k in keys]
    return _git("archive", "--format=tar", base, "--", *paths)


@pytest.fixture(scope="module")
def core_copy(base, tmp_path_factory):
    """Копия папок 01 и П1 из новой базы — чистая, с неё делаются мутации."""
    root = tmp_path_factory.mktemp("core_copy")
    with tarfile.open(fileobj=io.BytesIO(_archive(base, ["01", "П1"])), mode="r:") as t:
        t.extractall(root, filter="data")
    return root


def _copy(core_copy, tmp_path, keys) -> Path:
    root = tmp_path / "copy"
    shutil.copytree(core_copy, root)
    return root


def _mut(root: Path, key: str, fn) -> Path:
    path = next(Path(root).glob(f"{C1}/{key}. */*.ipynb"))
    nb = json.loads(path.read_text(encoding="utf-8"))
    fn(nb)
    path.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return root


def _cid_cell(nb, cid):
    return next(c for c in nb["cells"] if _cell_id(c) == cid)


def _map_src(cell, fn) -> None:
    """Применить fn к source, сохранив представление базы (список кусков или строка)."""
    s = cell.get("source")
    cell["source"] = [fn(x) for x in s] if isinstance(s, list) else fn(s)


def _append_src(cell, text: str) -> None:
    """Дописать text в конец source, не меняя число элементов списка."""
    s = cell.get("source")
    if isinstance(s, list):
        cell["source"] = s[:-1] + [s[-1] + text]
    else:
        cell["source"] = s + text


def test_neg_core_clean_copy_passes(base, core_copy):
    assert core_files_errors(base, core_copy, ["01", "П1"]) == []


def test_neg_core_source_metadata_and_files_are_caught(base, core_copy, tmp_path):
    root = _copy(core_copy, tmp_path, ["01"])

    def code(nb):
        c = next(c for c in nb["cells"] if c["cell_type"] == "code")
        _append_src(c, "\n# лишняя строка\n")
    r = _copy(core_copy, tmp_path / "a", ["01"])
    _mut(r, "01", code)
    assert any("source изменён" in e for e in core_files_errors(base, r, ["01"]))

    r = _copy(core_copy, tmp_path / "b", ["01"])
    def meta(nb):
        nb["cells"][0].setdefault("metadata", {})["x"] = 1
    _mut(r, "01", meta)
    assert any("metadata изменён" in e for e in core_files_errors(base, r, ["01"]))

    r = _copy(core_copy, tmp_path / "c", ["01"])
    (next(r.glob(f"{C1}/01. *")) / "лишний.txt").write_text("x", encoding="utf-8")
    assert any("новый файл" in e for e in core_files_errors(base, r, ["01"]))

    r = _copy(core_copy, tmp_path / "d", ["01"])
    def drop(nb):
        nb["cells"].pop()
    _mut(r, "01", drop)
    assert any("число ячеек изменено" in e for e in core_files_errors(base, r, ["01"]))


def test_pos_env09_reexecution_is_allowed(base, core_copy, tmp_path):
    r = _copy(core_copy, tmp_path / "ok", ["01"])

    def reexec(nb):
        for c in nb["cells"]:
            if c["cell_type"] == "code":
                c["outputs"] = [{"output_type": "stream", "name": "stdout", "text": "новый вывод\n"}]
        md = next(c for c in nb["cells"]
                  if c["cell_type"] == "markdown" and NUM.search(_src(c)))
        _map_src(md, lambda s: NUM.sub("999", s))
    _mut(r, "01", reexec)
    assert core_files_errors(base, r, ["01"]) == []


def test_pos_env09_explicit_seed_call_rule_unit():
    """ENV-09: целая строка явного сида вызова разрешена вне ядра ADR и запрещена в ядре."""
    b = {"source": ["x = 1\n"], "cell_type": "code"}
    h = {"source": ["x = 1\n", "np.random.seed(SEED)\n"], "cell_type": "code"}
    assert _code_source_errors(b, h, True, True) == []
    assert _code_source_errors(b, h, True, False) != []


def test_neg_env09_markdown_words_and_seed_place_are_caught(base, core_copy, tmp_path):
    r = _copy(core_copy, tmp_path / "a", ["01"])
    def word(nb):
        md = next(c for c in nb["cells"]
                  if c["cell_type"] == "markdown" and NUM.search(_src(c)))
        _append_src(md, " лишнее слово")
    _mut(r, "01", word)
    assert any("source изменён вне чисел" in e for e in core_files_errors(base, r, ["01"]))

    r = _copy(core_copy, tmp_path / "b", ["01"])
    def seed_late(nb):
        codes = [c for c in nb["cells"] if c["cell_type"] == "code"]
        _append_src(codes[2], "\nSEED = 1\n")
    _mut(r, "01", seed_late)
    assert any("SEED" in e for e in core_files_errors(base, r, ["01"]))


def test_neg_stopword_and_counts_are_caught(base, core_copy, tmp_path):
    assert "07" in CORE_KEYS  # контроль области
    low = [w for w in STOP_WORDS if w == "Claude"][0]
    assert _hits("Это написал " + low) == [low]
    r = _copy(core_copy, tmp_path / "a", ["П1"])
    def sol(nb):
        c = next(c for c in nb["cells"] if "solution" in (c.get("metadata") or {}).get("tags", []))
        c["metadata"]["tags"] = []
    _mut(r, "П1", sol)
    assert any("solution" in e for e in counts_errors(base, r, ["П1"]))


def test_neg_calc_files_generators_hours_are_caught(base, tmp_path):
    for key in ("П3", "П4"):
        # README — часть INV-4 (а)
        r = tmp_path / f"calc-{key}"
        folder = _folder(base, key)
        f = REPO / folder / "README.md"
        d = r / folder
        d.mkdir(parents=True)
        (d / "README.md").write_text(f.read_text(encoding="utf-8") + "\nлишнее\n", encoding="utf-8")
        # копируем всё остальное из дерева как есть (только non-notebook достаточно для csv_readme_errors)
        for p in (REPO / folder).rglob("*"):
            if p.is_file() and p.name != "README.md":
                dest = r / p.relative_to(REPO)
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(p.read_bytes())
        errs = csv_readme_errors(base, r)
        assert any(key in e and "README" in e for e in errs), (key, errs[:3])
        # генератор
        g = r / folder / GENERATORS[key]
        g.write_bytes(g.read_bytes() + b"\n# x\n")
        assert any("генератор изменён" in e for e in generator_ast_errors(base, r)), key
    # часы
    h = tmp_path / "hours"
    (h / "tests").mkdir(parents=True)
    (h / HOURS_CANON).write_bytes((REPO / HOURS_CANON).read_bytes() + b"\n# x\n")
    assert hours_errors(base, h) == ["tests/hours_canon.py изменён относительно базы"]
