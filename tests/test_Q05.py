"""Тесты Q05 (тестер, ревизия A): окружение тестов — файл версий C2 и воспроизводимость П4.

Спека specs/Q05.md, ADR 0028. Действуют:
- тело спеки: INV-1 (точные пины), INV-3 (README «## Окружение»), INV-4 (покрытие импортов), INV-5 (ядро nbclient из venv);
- «Ревизия 1» (исход A): A-INV-1…A-INV-7. A-INV-2 заменяет INV-2 тела, A-INV-7 заменяет INV-6 тела;
  A-INV-6 — контентная проверка документов исхода A;
- «Ревизия 2»: A-INV-4 проверяет зазоры по точной доле k/n (прообраз напечатанной доли), детекторы Д1/Д2.

Исход B здесь не проверяется: `EXPECTED_B06C_RED`, ожидание «1 failed» и логика исхода B удалены.

Обозначения: REV = HEAD репозитория (env `Q05_REV` переопределяет); A_BASE = родитель первого коммита «Q05:»,
меняющего П4 (env `Q05A_BASE`). Ноутбуки и тексты читаются через `git show` и `json.loads`.
Тесты функций `tests/test_Q06.py` импортируются, сам `test_Q06.py` не меняется.

Маркер `slow`: `test_a_inv_2_*` и `test_inv_5_*` ставят чистый venv из файла (python3.12, ~1–2 мин) и исполняют
пару B06c (~100 с). Запуск: `pytest tests/test_Q05.py -m "not slow"` — без них.
"""
import ast
import copy
import importlib.metadata
import json
import os
import re
import shutil
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import numpy as np
import pytest
from packaging.version import Version

import numcheck
import test_Q06 as q06

ROOT = Path(__file__).resolve().parents[1]
REQ_REL = "tests/requirements-tests.txt"
README_REL = "tests/README.md"
CLAUDE_REL = "CLAUDE.md"
ADR_REL = "docs/decisions/0028-q05-test-environment.md"
PROGRESS_REL = "docs/PROGRESS.md"
REQ = ROOT / REQ_REL
README = ROOT / README_REL
COURSE1 = ROOT / "1. Дизайн и анализ экспериментов"
NB = q06.P4  # «1. Дизайн и анализ экспериментов/П4. Последовательное тестирование/practice.ipynb»
P3 = q06.P3

PIN_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*==[0-9][^\s=;#]*$")
REQUIRED_NAMES = ("pytest numpy scipy pandas matplotlib seaborn statsmodels scikit-learn networkx pymc arviz "
                  "preliz plotly ipywidgets nbclient nbformat ipykernel xxhash kagglehub").split()
DIST_MAP = {"sklearn": "scikit-learn", "PIL": "pillow", "yaml": "pyyaml", "dateutil": "python-dateutil",
            "IPython": "ipython",
            # ENV-25b: модуль `websocket` ставит дистрибутив websocket-client (пин в файле есть — замыкание ENV-02a)
            "websocket": "websocket-client"}
# ADR 0028, «Исключения проверки импортов (INV-4 в)»: список пуст.
EXCLUSIONS: dict = {}
# A-INV-1: пины, которые ревизия A переписала относительно A_BASE (ADR 0028, ревизия A).
C2_PINS = {"numpy": "2.5.5", "numba": "0.68.1", "llvmlite": "0.50.0", "pytensor": "2.38.2"}
# A-INV-5: исключения (id ячейки, токен) → причина. Ожидаемо пуст (ADR 0028, «Числа текста П4»).
EXCEPTIONS_A: dict = {}
# A-INV-4: сообщение ветки зазора `_print_consistent` в aa_cell_violations (допуск 0.0005 к округлению 1 знак).
GAP_MSG = re.compile(r": зазор \S+ не совпадает с \(r−0\.025\)/MCSE")
# INV-6 (ревизия A → A-INV-7): белый список из раздела «Границы» тела спеки + CLAUDE.md и П4 (отдельно).
WHITELIST = [
    r"tests/requirements-tests\.txt", r"tests/README\.md", r"tests/test_Q05\.py",
    r"docs/decisions/0028-q05-test-environment\.md", r"docs/PROGRESS\.md", r"IMPROVEMENT-BACKLOG\.md",
    r"specs/Q05\.md", r"reports/[^/]*Q05[^/]*",
]
WHITELIST_RX = [re.compile(p) for p in WHITELIST]


# ---------------------------------------------------------------- git и общие помощники

def _git(*args):
    r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=str(ROOT), stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, f"git {' '.join(args)}: {r.stderr}"
    return r.stdout


def norm(name):
    """Нормализация имени дистрибутива по PEP 503."""
    return re.sub(r"[-_.]+", "-", name).lower()


def significant_lines(text):
    return [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("#")]


def header_lines(text):
    return [ln.strip() for ln in text.splitlines() if ln.strip().startswith("#")]


def pin_map(text):
    """Нормализованное имя -> версия по строкам файла (формат проверяет validate_pins)."""
    out = {}
    for ln in significant_lines(text):
        if "==" in ln:
            name, ver = ln.split("==", 1)
            out[norm(name)] = ver
    return out


def file_pairs(text):
    return {(norm(ln.split("==", 1)[0]), ln.split("==", 1)[1]) for ln in significant_lines(text) if "==" in ln}


def validate_pins(text):
    """Ошибки формата файла версий (INV-1). Пустой список = файл корректен."""
    errors = []
    for ln in significant_lines(text):
        if not PIN_RE.match(ln):
            errors.append(f"не точный пин `==`: {ln!r}")
    names = [norm(ln.split("==", 1)[0]) for ln in significant_lines(text) if "==" in ln]
    dup = sorted({n for n in names if names.count(n) > 1})
    if dup:
        errors.append(f"повторяющиеся имена (PEP 503): {dup}")
    hdr = "\n".join(header_lines(text))
    if "Python 3.12" not in hdr:
        errors.append("в шапке нет «Python 3.12»")
    if "0028" not in hdr:
        errors.append("в шапке нет ссылки на ADR 0028")
    return errors


def corpus_imports():
    """Модуль верхнего уровня -> источники: tests/*.py (ast) и code-ячейки Курса I (ast; при сбое — регулярка)."""
    found = {}

    def add(mod, src):
        found.setdefault(mod, set()).add(src)

    for p in sorted((ROOT / "tests").glob("*.py")):
        for node in ast.walk(ast.parse(p.read_text(encoding="utf-8"), filename=str(p))):
            if isinstance(node, ast.Import):
                for a in node.names:
                    add(a.name.split(".")[0], p.name)
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                add(node.module.split(".")[0], p.name)

    rx = re.compile(r"^\s*(?:import|from)\s+([A-Za-z_]\w*)", re.M)
    for nb in sorted(COURSE1.rglob("*.ipynb")):
        data = json.loads(nb.read_text(encoding="utf-8"))
        for cell in data.get("cells", []):
            if cell.get("cell_type") != "code":
                continue
            src = cell.get("source", "")
            src = "".join(src) if isinstance(src, list) else src
            src_id = f"{nb.name}:{cell.get('id', '?')}"
            try:
                tree = ast.parse(src)
            except SyntaxError:
                for mod in rx.findall(src):
                    add(mod, src_id)
                continue
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for a in node.names:
                        add(a.name.split(".")[0], src_id)
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    add(node.module.split(".")[0], src_id)
    return found


def ai_track_local_modules():
    """Локальные модули ai-track/ (DL-22): каталоги верхнего уровня с __init__.py и *.py верхнего уровня; не ai-track/**."""
    base = ROOT / "ai-track"
    if not base.is_dir():
        return set()
    names = {d.name for d in base.iterdir() if d.is_dir() and (d / "__init__.py").is_file()}
    names |= {p.stem for p in base.glob("*.py")}
    return names


def repo_local_modules(root=None):  # ENV-25b
    """Имена отслеживаемых модулей репозитория вне tests/ — файлы `<каталог>/<модуль>.py` верхнего уровня
    (figures/runner.py -> runner) и пакеты верхнего уровня `<пакет>/__init__.py` (practice_kit/ -> practice_kit;
    ENV-63b): это код репозитория, а не сторонний дистрибутив."""
    root = Path(__file__).resolve().parents[1] if root is None else root
    r = subprocess.run(["git", "ls-files", "-z", "--", "*.py"], cwd=root, stdin=subprocess.DEVNULL,
                       capture_output=True)
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")
    names = set()
    for f in r.stdout.decode("utf-8").split("\0"):
        parts = f.split("/")
        if len(parts) == 2 and parts[0] != "tests":
            if parts[1] == "__init__.py" and parts[0].isidentifier():
                names.add(parts[0])  # пакет верхнего уровня: импортируется по имени каталога
            else:
                names.add(parts[1][:-3])
    return names


def local_modules():
    names = {p.stem for p in (ROOT / "tests").glob("*.py")}
    names |= {p.stem for p in COURSE1.rglob("*.py")}
    names |= ai_track_local_modules()
    names |= repo_local_modules()  # ENV-25b
    return names


def missing_distributions(req_text):
    """Модуль -> (дистрибутив, источники) для сторонних импортов, которых нет в файле версий (INV-4 в)."""
    have = set(pin_map(req_text))
    stdlib = set(sys.stdlib_module_names)
    local = local_modules()
    missing = {}
    for mod, srcs in corpus_imports().items():
        if mod in stdlib or mod in local or mod in EXCLUSIONS or mod.startswith("_"):
            continue
        dist = norm(DIST_MAP.get(mod, mod))
        if dist not in have:
            missing[mod] = (dist, sorted(srcs)[:3])
    return missing


def freeze_set(venv):
    """`pip freeze --all` без строки pip (которой нет в файле): нормализованные пары (имя, версия)."""
    r = subprocess.run([str(venv / "bin" / "pip"), "freeze", "--all", "--disable-pip-version-check"],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", timeout=600)
    assert r.returncode == 0, f"pip freeze: {r.stderr}"
    pairs = set()
    for ln in r.stdout.splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("#") or ln.lower().startswith("pip=="):
            continue
        assert "==" in ln, f"freeze-строка не вида имя==версия: {ln!r}"
        name, ver = ln.split("==", 1)
        pairs.add((norm(name), ver))
    return pairs


def readme_env_section(text):
    m = re.search(r"^## Окружение[ \t]*\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    return m.group(1) if m else None


def readme_env_errors(text):
    sec = readme_env_section(text)
    if sec is None:
        return ["нет раздела «## Окружение»"]
    errs = []
    for needle in ("-m venv .venv-tests", "pip install -r tests/requirements-tests.txt", "3.12"):
        if needle not in sec:
            errs.append(f"в разделе «Окружение» нет {needle!r}")
    if "pip install -q pytest" in sec:
        errs.append("раздел «Окружение» содержит `pip install -q pytest`")
    return errs


def q05_commits():
    """Коммиты с темой «Q05:», от старого к новому."""
    lines = _git("log", "--reverse", "--format=%H%x09%s").splitlines()
    return [ln.split("\t", 1)[0] for ln in lines if ln.split("\t", 1)[1].startswith("Q05:")]


def files_of(commit):
    return {p for p in _git("diff", "--name-only", "--no-renames", f"{commit}^", commit).splitlines() if p}


# ---------------------------------------------------------------- ревизии: REV и A_BASE

Q05_COMMITS = q05_commits()
assert Q05_COMMITS, "нет коммитов с темой «Q05:»"
_NB_Q05 = [c for c in Q05_COMMITS if NB in files_of(c)]
assert _NB_Q05, "нет коммита «Q05:», меняющего П4"
A_BASE = os.environ.get("Q05A_BASE") or f"{_NB_Q05[0]}^"
REV = os.environ.get("Q05_REV") or _git("rev-parse", "HEAD").strip()


def _nb(rev):
    return json.loads(_git("show", f"{rev}:{NB}"))


# ENV-25: слой ENV-09e-p4 (3ea4960, ADR 0036 D5/D8) — П4 перевыполнена в закреплённом окружении. Относительно A_BASE
# в базовых code-ячейках изменились только outputs/execution_count и добавлена строка SEED в первую code-ячейку
# (SEED_CELL); ячейки поздних правок Q21/Q22/Q23/Q27 перевыполнены вместе с ноутбуком, поэтому их эффективная версия —
# самый поздний коммит цепочки «задача записи + ENV-09a…e» (механизм LATER_EDITS в test_Q17).
# ENV-63b: поверх слоя ENV-09e-p4 лёг второй слой — ENV-37c (a0d778a, specs/ENV-37.md, ADR 0043 D10/D11): единая схема
# данных П4. Сверх перевыполнения коммит меняет source ровно шести ячеек записи (имена колонок booked → converted,
# revenue → revenue_rub — в тексте cell-046 и коде cell-047/051/070/071; константы истины cell-072 читаются из
# data/truth.csv), строк SEED не добавляет; числа не меняются — их держит test_ENV37c. Слои — цепочка: коммит каждого
# следующего слоя перевыполняет и ячейки поздних правок, поэтому эффективная версия любой записи — самый поздний коммит
# «задача записи + темы всех слоёв». Что вправе менять коммит каждого слоя относительно родителя и живость записи —
# test_a_inv_3_layer_commits_change_registered_cells_only_and_live.
ENV09_LAYER = "ENV-09e-p4"
ENV09_FAMILY = ("ENV-09a", "ENV-09b", "ENV-09c", "ENV-09d", "ENV-09e")
ENV37C_LAYER = "ENV-37c"
ENV37C_SOURCE_CELLS = frozenset({"cell-046", "cell-047", "cell-051", "cell-070", "cell-071", "cell-072"})
# (задача слоя, семейство тем его коммитов перевыполнения, ячейки, где слою разрешено менять source; слой добавил SEED)
LAYERS = ((ENV09_LAYER, ENV09_FAMILY, frozenset(), True),
          (ENV37C_LAYER, (), ENV37C_SOURCE_CELLS, False))
LAYER_TASKS = tuple(dict.fromkeys(t for layer in LAYERS for t in (layer[0], *layer[1])))  # темы всех слоёв

# Q21: поздние правки П4 после Q05 (прецедент Q17/B22, ADR 0028). Ячейка -> задача поздней правки.
# Спека: specs/Q21.md. Сравнение с A_BASE для таких ячеек заменяется сравнением с версией коммита задачи.
LATER_EDITS = {"cell-087": "Q21", "cell-082": "Q22", "cell-084": "Q22", "cell-032": "Q23", "cell-033": "Q23",
               "q06-p4-aa-mcse": "Q27",  # Q21, Q22, Q23, Q27
               **{cid: ENV37C_LAYER for cid in sorted(ENV37C_SOURCE_CELLS)}}  # ENV-63b: правки source слоя ENV-37c
LATER_FROM = os.environ.get("Q05_LATER_FROM", "HEAD")  # Q21


def _is_ancestor(a, b):  # Q21
    return subprocess.run(["git", "merge-base", "--is-ancestor", a, b], cwd=str(ROOT),
                          stdin=subprocess.DEVNULL, capture_output=True).returncode == 0


def _task_commit(task):  # ENV-63b
    """Самый поздний коммит самой задачи (без семейств слоёв), достижимый из LATER_FROM и меняющий NB; None — нет."""
    return next((ln.split("\t", 1)[0] for ln in
                 _git("log", LATER_FROM, "--format=%H%x09%s", "--", NB).splitlines()
                 if _is_task(ln.split("\t", 1)[1], task)), None)


def _later_cells(rev):  # Q21
    """{cid: (task, ячейка)}: для каждой записи LATER_EDITS — самый поздний коммит цепочки «задача + темы слоёв»
    (ENV-25: перевыполнение ENV-09e-p4 меняет и эти ячейки; ENV-63b: ENV-37c — следующий слой цепочки), достижимый из
    LATER_FROM и меняющий NB; применяется, только если коммит самой задачи найден (ENV-63b: иначе цепочка могла бы
    указывать на версию старше правки) и он — предок rev или равен ему."""
    out = {}
    for cid, task in LATER_EDITS.items():
        found = _chain_commit(task) if _task_commit(task) else None
        if found is not None and _is_ancestor(found, rev):
            out[cid] = (task, q06._by_id(_nb(found), cid))
    return out


SEED_CELL = "cell-002"                      # первая code-ячейка П4
SEED_LINE = re.compile(r"[ \t]*SEED[ \t]*=[ \t]*\d+[ \t]*(?:#.*)?")
REEXEC_KEYS = ("outputs", "execution_count")  # что меняет перевыполнение в базовой code-ячейке


def _is_task(subj, task):  # ENV-25
    """Тема коммита относится к задаче: «<task>: …» или «<task>-<блок>: …» (у ENV-09 темы вида «ENV-09e-p4: …»)."""
    return subj == task or subj.startswith((task + ":", task + "-"))


def _chain_commit(task, family=LAYER_TASKS):  # ENV-25
    """Самый поздний из коммитов цепочки (задача + family), достижимый из LATER_FROM и меняющий NB; None — нет таких.
    По умолчанию family — темы всех слоёв (ENV-09a…e, ENV-37c): перевыполнение слоя меняет и ячейки поздних правок;
    для самого слоя family — только его семейство (LAYERS)."""
    best = None
    for t in dict.fromkeys((task, *family)):
        found = next((ln.split("\t", 1)[0] for ln in
                      _git("log", LATER_FROM, "--format=%H%x09%s", "--", NB).splitlines()
                      if _is_task(ln.split("\t", 1)[1], t)), None)
        if found is not None and (best is None or _is_ancestor(best, found)):
            best = found
    return best


def _layer(rev):  # ENV-25, ENV-63b
    """Эффективный слой П4 — (задача, {cid: ячейка}): самый поздний слой LAYERS, чей коммит (задача + своё семейство)
    новее A_BASE и является предком rev; если такого нет — (None, {})."""
    best = None
    for task, family, _, _ in LAYERS:
        sha = _chain_commit(task, family)
        if not sha or not _is_ancestor(A_BASE, sha) or not _is_ancestor(sha, rev):
            continue
        if best is None or _is_ancestor(best[1], sha):
            best = (task, sha)
    if best is None:
        return None, {}
    return best[0], {c.get("id"): c for c in _nb(best[1])["cells"]}


def _seed_only_source(b, h):  # ENV-25
    """source code-ячейки h отличается от b ровно на одну добавленную строку `SEED = <целое>`; строки b не тронуты."""
    bl, hl = q06._src(b).splitlines(keepends=True), q06._src(h).splitlines(keepends=True)
    seeds = [ln for ln in hl if SEED_LINE.fullmatch(ln.rstrip("\r\n"))]
    return len(seeds) == 1 and len(hl) == len(bl) + 1 and [ln for ln in hl if ln not in seeds] == bl


def _aa_nb():  # Q27
    """Ноутбук для проверок A-INV-4. Формат строки A/A-таблицы (`q06.AA_ROW`: доли и MCSE с 3 знаками после точки)
    — свойство коммита Q05. Если к REV применима поздняя правка Q27 ячейки `q06-p4-aa-mcse` (доли 4 знака, MCSE
    три значащие цифры), A-INV-4 читают П4 на последнем коммите «Q05:», меняющем П4; новый формат проверяет
    `test_Q27` INV-1 (строже: пересчёт зазора из напечатанного). Иначе — REV, как раньше. A-INV-5 остаются на REV."""
    if "q06-p4-aa-mcse" in _later_cells(REV):
        return _nb(_NB_Q05[-1])
    return _nb(REV)


# ---------------------------------------------------------------- INV-1 (тело): точные пины

def test_inv_1_requirements_are_exact_pins():
    """INV-1: каждая значимая строка — точный пин `==`; имена уникальны; шапка с Python 3.12 и 0028."""
    text = REQ.read_text(encoding="utf-8")
    errors = validate_pins(text)
    assert not errors, "\n".join(errors)
    assert len(pin_map(text)) >= 100, "слишком мало пинов: файл неполный?"


def test_inv_1_detector_ge_and_editable_fail_in_memory():
    """INV-1, детектор: в памяти numpy==X -> numpy>=X и строка `-e .` должны ломать валидатор."""
    text = REQ.read_text(encoding="utf-8")
    m = re.search(r"^numpy==([^\s]+)$", text, re.M)
    assert m, "в файле нет строки numpy==X"
    ver = m.group(1)
    err_ge = validate_pins(text.replace(f"numpy=={ver}", f"numpy>={ver}"))
    err_ed = validate_pins(text + "\n-e .\n")
    assert any("numpy>=" in e for e in err_ge), f"детектор `>=` не сработал: {err_ge}"
    assert any("-e ." in e for e in err_ed), f"детектор `-e .` не сработал: {err_ed}"


# ---------------------------------------------------------------- A-INV-1: файл версий — C2

# ENV-25b: поимённая запись поздних правок файла версий после ревизии A (A-INV-1). Задача -> добавленные ею строки
# `имя==версия` относительно предыдущего санкционированного состояния (A_BASE + C2_PINS -> ENV-02a -> ENV-22):
# ENV-02a (7845979, ADR 0037) — замыкание jupyter_server для локального ядра; ENV-22 (ba55157, ADR 0040) — замыкание
# anywidget. Ожидание: текущие пины в точности равны последнему санкционированному набору — любое иное изменение файла
# (лишнее или пропавшее имя, чужой пин) без записи красное. Что вправе менять каждая запись и её живость —
# test_a_inv_1_req_later_edits_are_named_and_live.
REQ_LATER_EDITS = {
    "ENV-02a": {
        "anyio": "4.16.0", "argon2-cffi": "25.1.0", "argon2-cffi-bindings": "26.2.0", "arrow": "1.4.0",
        "beautifulsoup4": "4.15.0", "bleach": "6.4.0", "cffi": "2.1.1", "defusedxml": "0.7.1", "fqdn": "1.6.0",
        "isoduration": "20.11.0", "jinja2": "3.1.6", "jsonpointer": "3.12", "jupyter-events": "0.12.1",
        "jupyter-server": "2.21.2", "jupyter-server-terminals": "0.5.4", "jupyterlab-pygments": "0.3.0",
        "lark": "1.3.1", "markupsafe": "3.0.4", "mistune": "3.4.0", "nbconvert": "7.17.2", "pandocfilters": "1.5.1",
        "prometheus-client": "0.26.0", "pycparser": "3.12", "python-json-logger": "4.2.0",
        "rfc3339-validator": "0.1.4", "rfc3986-validator": "0.1.1", "rfc3987-syntax": "1.1.0",
        "send2trash": "2.2.0", "six": "1.17.0", "soupsieve": "4.1.4", "terminado": "0.19.0", "tinycss2": "1.5.1",
        "uri-template": "1.3.0", "webcolors": "25.10.0", "webencodings": "0.6.1", "websocket-client": "1.9.2",
    },
    "ENV-22": {"anywidget": "0.11.0", "psygnal": "0.17.0"},
}
REQ_LATER_FROM = os.environ.get("Q05_REQ_FROM", "HEAD")


def _req_commit(task, later_from=REQ_LATER_FROM):  # ENV-25b
    """Последний коммит задачи, достижимый из later_from и меняющий файл версий; None, если нет."""
    return next((ln.split("\t", 1)[0] for ln in
                 _git("log", later_from, "--format=%H%x09%s", "--", REQ_REL).splitlines()
                 if _is_task(ln.split("\t", 1)[1], task)), None)


def sanctioned_pins(base_text, later_from=REQ_LATER_FROM):  # ENV-25b
    """Ожидаемые пины файла: A_BASE + C2_PINS + добавки записей REQ_LATER_EDITS, чей коммит достижим из later_from."""
    exp = {**pin_map(base_text), **C2_PINS}
    for task, added in REQ_LATER_EDITS.items():
        if _req_commit(task, later_from) is not None:
            exp.update(added)
    return exp


def req_record_errors(base_text, edits=None):  # ENV-25b
    """Защита записи REQ_LATER_EDITS (пустой список = норма): (1) каждая запись называет задачу, чей коммит меняет файл;
    (2) до коммита записи файл равен предыдущему санкционированному состоянию (A_BASE + C2_PINS, затем итог предыдущей
    записи) — между записями файл не трогали; (3) коммит записи меняет файл относительно родителя ровно добавками записи:
    только новые строки `имя==версия`, существующие строки не тронуты; (4) итог равен sanctioned_pins и файлу в дереве."""
    edits = REQ_LATER_EDITS if edits is None else edits
    state = {**pin_map(base_text), **C2_PINS}
    errs = []
    for task, added in edits.items():
        sha = _req_commit(task)
        if sha is None:
            errs.append(f"{task}: нет коммита, меняющего {REQ_REL} (достижимого из {REQ_LATER_FROM})")
            continue
        before = pin_map(_git("show", f"{sha}^:{REQ_REL}"))
        after = pin_map(_git("show", f"{sha}:{REQ_REL}"))
        if before != state:
            errs.append(f"{task}: до коммита {sha[:7]} файл не равен предыдущему санкционированному состоянию: "
                        f"различия {sorted(set(before.items()) ^ set(state.items()))[:6]}")
        kept = {k: v for k, v in after.items() if k in before}
        if kept != before:
            errs.append(f"{task}: коммит {sha[:7]} изменил или удалил существующие строки: "
                        f"{sorted(set(kept.items()) ^ set(before.items()))[:6]}")
        got = {k: v for k, v in after.items() if k not in before}
        if got != added:
            errs.append(f"{task}: коммит {sha[:7]} добавил {got}, в записи {added}")
        state = after
    if not errs:
        final = pin_map(REQ.read_text(encoding="utf-8"))
        if state != sanctioned_pins(base_text):
            errs.append("итог записей не равен sanctioned_pins")
        if final != state:
            errs.append(f"файл в дереве отличается от последнего санкционированного состояния: "
                        f"{sorted(set(final.items()) ^ set(state.items()))[:6]}")
    return errs


def c2_errors(text, base_text, expected=None):
    """A-INV-1: относительно A_BASE различаются ровно C2_PINS, а сверх того — ровно поимённые добавки REQ_LATER_EDITS
    (ENV-25b; expected — санкционированный итог из sanctioned_pins; без него — только A_BASE + C2_PINS); шапка содержит
    2.5.5, Python 3.12, 0028 и не содержит «2.4.6» и «исход B»."""
    errs = []
    cur, base = pin_map(text), pin_map(base_text)
    exp = {**base, **C2_PINS} if expected is None else expected
    if set(cur) != set(exp):
        errs.append(f"множество имён отличается от санкционированного: лишние {sorted(set(cur) - set(exp))}, "
                    f"отсутствуют {sorted(set(exp) - set(cur))}")
    diff = sorted(k for k in cur if cur.get(k) != exp.get(k))
    if diff:
        errs.append(f"пины отличаются от санкционированных: {diff}")
    for k, v in C2_PINS.items():
        if cur.get(k) != v:
            errs.append(f"{k}: {cur.get(k)} ≠ {v}")
    hdr = "\n".join(header_lines(text))
    for needle in ("2.5.5", "Python 3.12", "0028"):
        if needle not in hdr:
            errs.append(f"в шапке нет {needle!r}")
    for bad in ("2.4.6", "исход b"):
        if bad in hdr.lower():
            errs.append(f"в шапке есть {bad!r}")
    return errs


def test_a_inv_1_requirements_are_c2_against_a_base():
    """A-INV-1: файл версий = C2 относительно A_BASE (4 пина), шапка ревизии A. ENV-25b: сверх того — ровно поимённые
    добавки REQ_LATER_EDITS (ENV-02a, ENV-22); файл равен последнему санкционированному набору."""
    text = REQ.read_text(encoding="utf-8")
    base = _git("show", f"{A_BASE}:{REQ_REL}")
    errs = c2_errors(text, base, sanctioned_pins(base))
    cur, b = pin_map(text), pin_map(base)
    print(f"\nA_BASE={A_BASE[:9]}; пины, отличающиеся от A_BASE:")
    for k in sorted(C2_PINS):
        print(f"  {k}: {b.get(k)} -> {cur.get(k)}")
    print(f"добавки записей: " + ", ".join(f"{t}: {len(a)}" for t, a in REQ_LATER_EDITS.items()))
    assert not errs, "\n".join(errs)


def test_a_inv_1_req_later_edits_are_named_and_live():
    """ENV-25b (защита записи REQ_LATER_EDITS, критерии — docstring req_record_errors). Детекторы: запись с чужим пином,
    запись задачи, не менявшей файл, и сдвиг таблицы на чужую задачу — красные; запись живая: на родителе ENV-02a файл
    обязан быть равен A_BASE + C2_PINS, текущий файл с таким ожиданием — красный по добавленным именам."""
    base = _git("show", f"{A_BASE}:{REQ_REL}")
    text = REQ.read_text(encoding="utf-8")
    assert req_record_errors(base) == []
    bad_pin = copy.deepcopy(REQ_LATER_EDITS)
    bad_pin["ENV-22"]["psygnal"] = "0.9.9"
    e1 = req_record_errors(base, bad_pin)
    assert len(e1) == 1 and e1[0].startswith("ENV-22: коммит") and "psygnal" in e1[0], e1
    ghost = copy.deepcopy(REQ_LATER_EDITS)
    ghost["ENV-02a"]["zope-event"] = "5.0"
    e2 = req_record_errors(base, ghost)
    assert len(e2) == 1 and e2[0].startswith("ENV-02a: коммит"), e2
    swapped = {"ENV-22": REQ_LATER_EDITS["ENV-02a"], "ENV-02a": REQ_LATER_EDITS["ENV-22"]}
    e3 = req_record_errors(base, swapped)
    assert len(e3) == 4 and [e.split(":")[0] for e in e3] == ["ENV-22", "ENV-22", "ENV-02a", "ENV-02a"], e3
    exp = sanctioned_pins(base)
    assert any("лишние ['zope-event']" in e for e in
               c2_errors(text + "\nzope-event==5.0\n", base, exp))
    dropped = "\n".join(ln for ln in text.splitlines() if not ln.startswith("anywidget=="))
    assert any("отсутствуют ['anywidget']" in e for e in c2_errors(dropped, base, exp))
    assert any("['anywidget']" in e for e in c2_errors(text.replace("anywidget==0.11.0", "anywidget==0.9.9"), base, exp))
    first = _req_commit(next(iter(REQ_LATER_EDITS)))
    parent = _git("rev-parse", f"{first}^").strip()
    only_a = sanctioned_pins(base, parent)
    assert only_a == {**pin_map(base), **C2_PINS}
    errs = c2_errors(text, base, only_a)
    assert any("отсутствуют" in e and "websocket-client" in e for e in errs), errs


def test_a_inv_1_detector_numpy_2_4_6_fails_in_memory():
    """A-INV-1, детектор: в памяти numpy==2.5.5 -> numpy==2.4.6 проверка обязана упасть и назвать numpy."""
    text = REQ.read_text(encoding="utf-8")
    base = _git("show", f"{A_BASE}:{REQ_REL}")
    expected = sanctioned_pins(base)
    assert c2_errors(text, base, expected) == [], "положительный контроль: файл не проходит A-INV-1"
    mutated = text.replace("numpy==2.5.5", "numpy==2.4.6")
    assert mutated != text, "в файле нет numpy==2.5.5"
    errs = c2_errors(mutated, base, expected)
    print(f"\nошибки детектора: {errs}")
    assert errs and any("numpy" in e for e in errs), f"детектор не сработал: numpy==2.4.6 прошёл проверку C2: {errs}"


# ---------------------------------------------------------------- slow: чистый venv из файла (A-INV-2, INV-5)

@pytest.fixture(scope="module")
def q05_venv(tmp_path_factory):
    """Чистый venv из tests/requirements-tests.txt в `<tmp>/.venv-tests` (путь нужен test_B06c). Ошибка установки — fail."""
    py = shutil.which("python3.12")
    if not py:
        pytest.fail("python3.12 не найден: блокер (окружение из файла не создаётся)")
    venv = tmp_path_factory.mktemp("q05venv") / ".venv-tests"
    r = subprocess.run([py, "-m", "venv", str(venv)], stdin=subprocess.DEVNULL, capture_output=True,
                       text=True, encoding="utf-8", timeout=600)
    assert r.returncode == 0, f"venv: {r.stderr[-2000:]}"
    t0 = time.monotonic()
    r = subprocess.run([str(venv / "bin" / "pip"), "install", "-r", str(REQ), "--disable-pip-version-check"],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", timeout=3600)
    secs = time.monotonic() - t0
    assert r.returncode == 0, f"pip install -r {REQ_REL} завершился с кодом {r.returncode}:\n" + \
        (r.stdout + r.stderr)[-4000:]
    print(f"\nvenv: {venv}\ninstall: {secs:.1f} с (python3.12 из {py})")
    return venv


@pytest.mark.slow
def test_a_inv_2_clean_venv_from_file_gives_two_b06c_passes(q05_venv):
    """A-INV-2 (slow): freeze == файл; pip check rc 0; пара B06c `test_inv_1_*` в этом venv: rc 0, итог `2 passed`."""
    text = REQ.read_text(encoding="utf-8")
    fz, fp = freeze_set(q05_venv), file_pairs(text)
    assert fz == fp, f"freeze != файл: только в файле {sorted(fp - fz)}, только в freeze {sorted(fz - fp)}"
    r = subprocess.run([str(q05_venv / "bin" / "pip"), "check"], stdin=subprocess.DEVNULL, capture_output=True,
                       text=True, encoding="utf-8", timeout=600)
    print(f"\npip freeze: {len(fz)} пинов == файл; pip check: rc={r.returncode} {r.stdout.strip()[:300]}")
    assert r.returncode == 0, f"pip check: {r.stdout}{r.stderr}"

    py = str(q05_venv / "bin" / "python")
    cmd = [py, "-m", "pytest", "-m", "slow", "-q", "-p", "no:cacheprovider",
           "tests/test_B06c.py::test_inv_1_head_executes_without_errors_and_outputs_match_head",
           "tests/test_B06c.py::test_inv_1_second_run_is_deterministic"]
    t0 = time.monotonic()
    r = subprocess.run(cmd, cwd=str(ROOT), stdin=subprocess.DEVNULL, capture_output=True, text=True,
                       encoding="utf-8", timeout=3600)
    wall = time.monotonic() - t0
    out = r.stdout + r.stderr
    print(f"\nкоманда: {' '.join(cmd)}\nrc={r.returncode}; время процесса: {wall:.1f} с")
    print(out[-6000:])
    summary = re.findall(r"^=*\s*((?:\d+ \w+,? ?)+ in [\d.]+s[^\n]*)$", out, re.M)
    assert summary, "нет итоговой строки pytest"
    last = summary[-1]
    assert r.returncode == 0, f"rc={r.returncode}: {last}"
    assert re.search(r"\b2 passed\b", last) and not re.search(r"\b(failed|error)", last), f"итог: {last}"


SYNTH_CODE = "import sys, numpy; print(sys.prefix); print(numpy.__version__)"
RUNNER = textwrap.dedent('''
    import json, sys
    from pathlib import Path
    sys.path.insert(0, sys.argv[1])
    import nbformat
    import exec_helpers
    nb = nbformat.read(sys.argv[2], as_version=4)
    nb = exec_helpers.execute_notebook(nb, cwd=Path(sys.argv[3]), backend="Agg", cell_timeout=300)
    texts = [o.get("text", "") for c in nb.cells for o in c.get("outputs", [])
             if o.get("output_type") == "stream" and o.get("name") == "stdout"]
    Path(sys.argv[4]).write_text(json.dumps("".join(texts)), encoding="utf-8")
''')


@pytest.mark.slow
def test_inv_5_nbclient_kernel_runs_in_checked_venv(q05_venv, tmp_path):
    """INV-5 (тело, часть A-INV-2): ядро nbclient из проверяемого venv; вывод: 1-я строка — путь venv,
    2-я — numpy из файла. Ловит подмену пользовательского kernelspec `python3`."""
    nb = {"nbformat": 4, "nbformat_minor": 5, "metadata": {}, "cells": [{
        "cell_type": "code", "id": "q05-synth", "metadata": {}, "execution_count": None, "outputs": [],
        "source": SYNTH_CODE}]}
    nb_path = tmp_path / "synthetic.ipynb"
    nb_path.write_text(json.dumps(nb), encoding="utf-8")
    runner = tmp_path / "runner.py"
    runner.write_text(RUNNER, encoding="utf-8")
    out_path = tmp_path / "out.json"
    py = str(q05_venv / "bin" / "python")
    r = subprocess.run([py, str(runner), str(ROOT / "tests"), str(nb_path), str(tmp_path), str(out_path)],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", timeout=900)
    assert r.returncode == 0, f"runner rc={r.returncode}:\n{(r.stdout + r.stderr)[-4000:]}"
    lines = json.loads(out_path.read_text(encoding="utf-8")).strip().splitlines()
    print(f"\nвывод ядра: {lines}")
    assert len(lines) >= 2, f"ожидались 2 строки вывода: {lines}"
    assert Path(lines[0]).resolve() == q05_venv.resolve(), f"ядро из {lines[0]}, ожидался {q05_venv}"
    assert lines[1] == pin_map(REQ.read_text(encoding="utf-8"))["numpy"], f"numpy ядра {lines[1]}"


# ---------------------------------------------------------------- INV-3 (тело): README

def test_inv_3_readme_describes_venv_from_file():
    """INV-3: раздел «## Окружение» описывает создание venv из файла, Python 3.12, без одиночного pip install -q pytest."""
    errs = readme_env_errors(README.read_text(encoding="utf-8"))
    assert not errs, "\n".join(errs)


def test_inv_3_detector_old_readme_fails():
    """INV-3, детектор: README до Q05 (родитель первого коммита «Q05:») обязан падать на той же проверке."""
    old = _git("show", f"{Q05_COMMITS[0]}^:{README_REL}")
    errs = readme_env_errors(old)
    print(f"\nошибки на README до Q05: {errs}")
    assert errs, "детектор не сработал: старый README прошёл проверку INV-3"


# ---------------------------------------------------------------- INV-4 (тело): покрытие импортов

def test_inv_4_required_names_and_constraints():
    """INV-4 (а, б): обязательные имена есть в файле; pymc<6, arviz<1, preliz==0.21.0, matplotlib<3.11."""
    pins = pin_map(REQ.read_text(encoding="utf-8"))
    missing = [n for n in REQUIRED_NAMES if norm(n) not in pins]
    assert not missing, f"нет в файле: {missing}"
    assert Version(pins["pymc"]).major < 6, f"pymc {pins['pymc']}"
    assert Version(pins["arviz"]).major < 1, f"arviz {pins['arviz']}"
    assert Version(pins["preliz"]) == Version("0.21.0"), f"preliz {pins['preliz']}"
    assert Version(pins["matplotlib"]) < Version("3.11"), f"matplotlib {pins['matplotlib']}"


def test_inv_4_corpus_imports_are_in_requirements():
    """INV-4 (в): каждый сторонний модуль из import в tests/*.py и code-ячейках Курса I есть в файле."""
    text = REQ.read_text(encoding="utf-8")
    third = sorted(m for m in corpus_imports() if m not in set(sys.stdlib_module_names)
                   and m not in local_modules() and not m.startswith("_"))
    print(f"\nсторонние модули корпуса ({len(third)}): " + ", ".join(
        f"{m}->{norm(DIST_MAP.get(m, m))}" for m in third))
    missing = missing_distributions(text)
    assert not missing, f"в корпусе есть импорты без распределения в файле: {missing}"


def test_inv_4_detector_removed_xxhash_fails():
    """INV-4, детектор: в памяти удалить строку `xxhash==…` — проверка (в) обязана упасть."""
    text = REQ.read_text(encoding="utf-8")
    mutated = "\n".join(ln for ln in text.splitlines() if not ln.startswith("xxhash=="))
    assert "xxhash==" not in mutated
    missing = missing_distributions(mutated)
    assert "xxhash" in missing, f"детектор не сработал, missing={missing}"


def test_inv_4_local_repo_modules_and_dist_map_are_proven():
    """ENV-25b (диагноз INV-4 (в): `websocket` и `runner` — не пробелы пинов, а ошибки самого теста): (1) локальные
    модули репозитория — отслеживаемые `<каталог>/<модуль>.py` верхнего уровня (figures/runner.py -> runner: импорт
    test_ENV09 — код репозитория); (2) каждая запись DIST_MAP подтверждена метаданными установленного окружения
    (importlib.metadata.packages_distributions): модуль -> дистрибутив; (3) детектор: без строки websocket-client==
    проверка (в) обязана упасть по websocket. ENV-63b: (1) дополнено пакетом верхнего уровня practice_kit
    (practice_kit/__init__.py; импорты test_ENV34a/b/c_p1 — код репозитория ENV-34, не дистрибутив practice-kit)."""
    local = repo_local_modules()
    assert "runner" in local and (ROOT / "figures" / "runner.py").is_file(), sorted(local)
    assert "practice_kit" in local and (ROOT / "practice_kit" / "__init__.py").is_file(), sorted(local)
    assert "__init__" not in local, sorted(local)
    assert local <= local_modules() and "runner" not in missing_distributions(REQ.read_text(encoding="utf-8"))
    assert "practice_kit" not in missing_distributions(REQ.read_text(encoding="utf-8"))
    assert {"runner", "practice_kit"} <= set(corpus_imports())
    dists = importlib.metadata.packages_distributions()
    for mod, dist in DIST_MAP.items():
        assert norm(dist) in {norm(d) for d in dists.get(mod, [])}, (mod, dist, dists.get(mod))
    assert "websocket" in {m for m in corpus_imports()} and "runner" in set(corpus_imports())
    text = REQ.read_text(encoding="utf-8")
    assert norm(DIST_MAP["websocket"]) in pin_map(text)
    mutated = "\n".join(ln for ln in text.splitlines() if not ln.startswith("websocket-client=="))
    assert "websocket-client==" not in mutated
    missing = missing_distributions(mutated)
    assert missing.get("websocket", (None,))[0] == "websocket-client", missing


def test_inv_4_detector_repo_local_modules_only_tracked_top_level(tmp_path, monkeypatch):  # ENV-63b
    """Детектор `repo_local_modules` (ENV-63b): во временном git-репозитории локальными опознаны отслеживаемые
    `<каталог>/<модуль>.py` и пакет верхнего уровня `<пакет>/__init__.py`; неотслеживаемый «пакет», пакет глубже
    верхнего уровня и имя `__init__` — нет, и импорт такого имени по-прежнему попадает в missing (проверка (в)
    не стала пропускать неизвестное)."""
    def git(*a):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *a],
                       cwd=tmp_path, check=True, stdin=subprocess.DEVNULL, capture_output=True)

    git("init", "-q")
    for rel in ("figures/runner.py", "foo_pkg/__init__.py", "foo_pkg/mod.py", "deep/kit/__init__.py", "bar_pkg/__init__.py"):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text("", encoding="utf-8")
    git("add", "figures/runner.py", "foo_pkg/__init__.py", "foo_pkg/mod.py", "deep/kit/__init__.py")  # bar_pkg не отслеживается
    git("commit", "-q", "-m", "fixture")
    local = repo_local_modules(tmp_path)
    assert {"runner", "foo_pkg", "mod"} <= local, sorted(local)  # foo_pkg/mod.py -> mod (правило ENV-25b)
    assert not {"__init__", "bar_pkg", "kit"} & local, sorted(local)
    here = sys.modules[__name__]
    monkeypatch.setattr(here, "corpus_imports", lambda: {"bar_pkg": {"x.py"}, "foo_pkg": {"y.py"}, "runner": {"z.py"}})
    monkeypatch.setattr(here, "local_modules", lambda: set(local))
    missing = missing_distributions("numpy==1.0\n")
    assert set(missing) == {"bar_pkg"}, missing


# ---------------------------------------------------------------- A-INV-3: границы правки П4

def nb_boundary_violations(base, rev, later=None, layer=None, layer_task=ENV09_LAYER):
    """A-INV-3: одинаковые id в том же порядке; metadata/nbformat равны; все ячейки равны как dict, кроме
    q06-p4-aa-mcse (различается только outputs) и cell-041 (различается только source); source code-ячеек равен.
    ENV-25: layer — {cid: ячейка} версии слоя перевыполнения (пусто — слой неприменим, правило исходное), layer_task —
    его задача (ENV-63b: эффективный слой — не обязательно ENV-09e-p4). С применимым слоем: (1) каждая ячейка rev строго
    равна версии слоя (ячейка записи LATER_EDITS — своей эффективной версии); (2) относительно base различие code-ячейки
    сверх разрешённого — только outputs/execution_count и одна добавленная строка SEED в SEED_CELL."""
    errs = []
    ids_b = [c.get("id") for c in base["cells"]]
    ids_r = [c.get("id") for c in rev["cells"]]
    if ids_b != ids_r:
        errs.append("списки id различаются или порядок другой")
    if len(set(ids_b)) != len(ids_b) or len(set(ids_r)) != len(ids_r):
        errs.append("повторяющиеся id ячеек")
    for k in ("metadata", "nbformat", "nbformat_minor"):
        if base.get(k) != rev.get(k):
            errs.append(f"верхнеуровневое {k} различается")
    rb = {c.get("id"): c for c in base["cells"]}
    rr = {c.get("id"): c for c in rev["cells"]}
    later = later or {}  # Q21
    layer = layer or {}  # ENV-25
    for cid in ids_b:
        if cid not in rr:
            continue
        cb, cr = rb[cid], rr[cid]
        if cid in later:  # Q21: ячейка поздней правки сравнивается с версией коммита задачи, не с A_BASE
            task, lc = later[cid]
            if cr != lc:
                errs.append(f"{cid}: ≠ версии поздней правки {task}")
            continue
        if cid in layer and cr != layer[cid]:  # ENV-25: HEAD обязан быть строго равен версии слоя
            errs.append(f"{cid}: ≠ версии слоя {layer_task}")
        diff = sorted(k for k in set(cb) | set(cr) if cb.get(k) != cr.get(k))
        if cid == q06.AA_NEW:
            if diff != ["outputs"]:
                errs.append(f"{cid}: различаются {diff}, ожидалось ['outputs']")
        elif cid == "cell-041":
            if diff != ["source"]:
                errs.append(f"{cid}: различаются {diff}, ожидалось ['source']")
        else:
            seed_ok = bool(layer) and cid == SEED_CELL and _seed_only_source(cb, cr)
            rest = [k for k in diff if not (layer and k in REEXEC_KEYS and cb.get("cell_type") == "code")]
            if rest and not (seed_ok and rest == ["source"]):
                errs.append(f"{cid}: различаются {diff}")
        if (cb.get("cell_type") == "code" and q06._src(cb) != q06._src(cr)
                and not (layer and cid == SEED_CELL and _seed_only_source(cb, cr))):
            errs.append(f"{cid}: source code-ячейки изменён")
    return errs


def layer_violations(before, after, source_cells=frozenset(), seed_cell=None):  # ENV-25, ENV-63b
    """Чем коммит слоя перевыполнения меняет П4 относительно своего родителя сверх разрешённого (пустой список = норма):
    тот же список id в том же порядке, те же metadata/nbformat; code-ячейка — только outputs/execution_count; source —
    только в ячейках записи source_cells (ENV-37c: единая схема данных; тип ячейки прежний) либо одна добавленная
    строка SEED в seed_cell (ENV-09e-p4; строки родителя не тронуты); metadata любой ячейки — никак."""
    errs = []
    if [c.get("id") for c in before["cells"]] != [c.get("id") for c in after["cells"]]:
        errs.append("списки id различаются или порядок другой")
    for k in ("metadata", "nbformat", "nbformat_minor"):
        if before.get(k) != after.get(k):
            errs.append(f"верхнеуровневое {k} различается")
    ab = {c.get("id"): c for c in before["cells"]}
    for c in after["cells"]:
        b = ab.get(c.get("id"))
        if b is None:
            continue
        diff = sorted(k for k in set(b) | set(c) if b.get(k) != c.get(k))
        code = b.get("cell_type") == c.get("cell_type") == "code"
        rest = [k for k in diff if not (code and k in REEXEC_KEYS)]
        seed_ok = seed_cell is not None and code and c.get("id") == seed_cell and _seed_only_source(b, c)
        src_ok = (c.get("id") in source_cells and b.get("cell_type") == c.get("cell_type")
                  and [k for k in rest if k != "source"] == [])
        if rest and not (rest == ["source"] and (seed_ok or src_ok)):
            errs.append(f"{c.get('id')}: слой меняет {diff}")
    return errs


def test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source():
    """A-INV-3: П4 на A_BASE и REV различается только выводом q06-p4-aa-mcse и source cell-041; сверх того —
    только перевыполнение ENV-09e-p4 (outputs/execution_count, строка SEED в cell-002), а REV строго равен версии
    слоя (ENV-25; ENV-63b: эффективный слой — ENV-37c, его правки source — записи LATER_EDITS)."""
    task, layer = _layer(REV)
    errs = nb_boundary_violations(_nb(A_BASE), _nb(REV), later=_later_cells(REV), layer=layer, layer_task=task)
    print(f"\nA_BASE={A_BASE[:9]} REV={REV[:9]} слой={task}; нарушения границ: {errs}")
    assert not errs, "\n".join(errs)


def test_a_inv_3_detector_mutated_cell_039_and_cell_008_fail_in_memory():
    """A-INV-3, детектор: в памяти source cell-039, outputs cell-008 или metadata cell-039 из REV -> проверка обязана
    упасть и назвать ровно эту ячейку (ENV-25: outputs свободны относительно A_BASE, поэтому подмена outputs ловится
    сверкой с версией слоя перевыполнения)."""
    nb_a, nb_r = _nb(A_BASE), _nb(REV)
    later = _later_cells(REV)
    layer_task, layer = _layer(REV)
    assert layer, "слой перевыполнения неприменим к REV: детектор outputs не имеет материала"
    assert nb_boundary_violations(nb_a, nb_r, later, layer, layer_task) == []  # положительный контроль
    m1 = copy.deepcopy(nb_r)
    q06._by_id(m1, "cell-039")["source"] = q06._src(q06._by_id(m1, "cell-039")) + "\n# мутация Q05"
    m2 = copy.deepcopy(nb_r)
    c8 = q06._by_id(m2, "cell-008")
    c8["outputs"] = list(c8.get("outputs", [])) + [{"output_type": "stream", "name": "stdout", "text": "мутация\n"}]
    m3 = copy.deepcopy(nb_r)
    q06._by_id(m3, "cell-039").setdefault("metadata", {}).__setitem__("env25", True)
    e1, e2, e3 = (nb_boundary_violations(nb_a, m, later, layer, layer_task) for m in (m1, m2, m3))
    print(f"\nмутация cell-039 source: {e1}\nмутация cell-008 outputs: {e2}\nмутация cell-039 metadata: {e3}")
    assert e1 and all("cell-039" in e for e in e1), f"детектор cell-039 не сработал: {e1}"
    assert e2 == [f"cell-008: ≠ версии слоя {layer_task}"], f"детектор cell-008 не сработал: {e2}"
    assert e3 and all("cell-039" in e for e in e3) and len(e3) >= 2, f"детектор metadata не сработал: {e3}"
    # слои, отключённые на родителе самого раннего их коммита, делают проверку красной по перенесённым outputs
    shas = [s for s in (_chain_commit(t, f) for t, f, _, _ in LAYERS) if s]
    assert shas and layer_task == LAYERS[-1][0], "запись слоёв мертва: не все звенья цепочки достижимы из Q05_LATER_FROM"
    first = next(s for s in shas if all(_is_ancestor(s, o) for o in shas))
    parent = _git("rev-parse", f"{first}^").strip()
    old = os.environ.get("Q05_LATER_FROM")
    try:
        os.environ["Q05_LATER_FROM"] = parent
        globals()["LATER_FROM"] = parent
        assert _layer(REV) == (None, {})
        errs = nb_boundary_violations(nb_a, nb_r, later=_later_cells(REV))
    finally:
        globals()["LATER_FROM"] = "HEAD" if old is None else old
    assert any("outputs" in e and "различаются" in e for e in errs), errs


@pytest.mark.parametrize("task, family, source_cells, seed", LAYERS, ids=[layer[0] for layer in LAYERS])
def test_a_inv_3_layer_commits_change_registered_cells_only_and_live(task, family, source_cells, seed):
    """ENV-25 / ENV-63b (защита записи слоёв): коммит слоя меняет П4 относительно своего родителя только так, как
    записано в LAYERS — outputs/execution_count code-ячеек, source ровно ячеек записи (ENV-37c: шесть ячеек) и одна
    строка SEED в cell-002 (ENV-09e-p4). Запись живая: outputs реально перенесены (≥ 10 code-ячеек), source изменён
    ровно в записанных ячейках. Слой, который добавляет строку кода в cell-002, строку SEED повторно или вне cell-002,
    слово в markdown вне записи, metadata любой ячейки, — красный (подмена версии слоя в памяти)."""
    sha = _chain_commit(task, family)
    assert sha, f"нет коммита {task}, меняющего П4 (достижимого из Q05_LATER_FROM)"
    assert _is_ancestor(A_BASE, sha)
    before, after = _nb(f"{sha}^"), _nb(sha)
    assert layer_violations(before, after, source_cells, SEED_CELL if seed else None) == []
    src_changed = sorted(c.get("id") for c in after["cells"]
                         if q06._src(c) != q06._src(q06._by_id(before, c.get("id"))))
    assert src_changed == sorted(source_cells | ({SEED_CELL} if seed else set())), src_changed
    if seed:
        assert _seed_only_source(q06._by_id(before, SEED_CELL), q06._by_id(after, SEED_CELL)), "строка SEED не добавлена"
    moved = [c.get("id") for c in after["cells"] if c.get("cell_type") == "code"
             and c.get("outputs") != q06._by_id(before, c.get("id")).get("outputs")]
    print(f"\n{task} {sha[:9]}: outputs перенесены в {len(moved)} code-ячейках из "
          f"{sum(c.get('cell_type') == 'code' for c in after['cells'])}; source изменён в {src_changed}")
    assert len(moved) >= 10, f"запись мертва: outputs перенесены лишь в {moved}"
    untouched = {SEED_CELL} | set(source_cells)
    other = next(c.get("id") for c in after["cells"] if c["cell_type"] == "code" and c.get("id") not in untouched)
    md = next(c.get("id") for c in after["cells"] if c["cell_type"] == "markdown" and c.get("id") not in untouched)
    registered = sorted(source_cells)[0] if source_cells else None

    def run(fn):
        bad = copy.deepcopy(after)
        fn(bad)
        return layer_violations(before, bad, source_cells, SEED_CELL if seed else None)

    def add(nb, cid, line):
        q06._by_id(nb, cid)["source"] = q06._src(q06._by_id(nb, cid)) + line

    def meta(nb, cid):
        q06._by_id(nb, cid).setdefault("metadata", {}).__setitem__("env63b", True)

    cases = [
        (lambda nb: add(nb, SEED_CELL, "\nx = 1\n"), SEED_CELL),
        (lambda nb: add(nb, SEED_CELL, "\nSEED = 2026\n"), SEED_CELL),      # вторая строка SEED / SEED вне записи слоя
        (lambda nb: add(nb, other, "\nSEED = 2026\n"), other),              # SEED вне cell-002
        (lambda nb: add(nb, other, "\nx = 1\n"), other),
        (lambda nb: add(nb, md, "\nновое слово\n"), md),
        (lambda nb: meta(nb, other), other),
    ]
    if registered is not None:  # ENV-63b: ячейке записи ENV-37c разрешён только source
        cases.append((lambda nb: meta(nb, registered), registered))
    for fn, cid in cases:
        errs = run(fn)
        assert len(errs) == 1 and errs[0].startswith(f"{cid}:"), (cid, errs)
    assert run(lambda nb: nb["cells"].pop()) and run(lambda nb: nb.__setitem__("metadata", {}))


def test_a_inv_3_detector_env37c_layer_off_is_red_and_names_registered_cells():  # ENV-63b
    """A-INV-3, детектор записи ENV-37c: Q05_LATER_FROM=<родитель коммита ENV-37c> выключает слой — эффективный снова
    ENV-09e-p4, записи ENV-37c не применяются, и проверка красная: названы все шесть ячеек записи, у code-ячеек —
    «source code-ячейки изменён», у markdown — «различаются ['source']»."""
    sha = _chain_commit(ENV37C_LAYER, ())
    assert sha, "нет коммита ENV-37c, меняющего П4 (достижимого из Q05_LATER_FROM)"
    parent = _git("rev-parse", f"{sha}^").strip()
    nb_r = _nb(REV)
    old = os.environ.get("Q05_LATER_FROM")
    try:
        os.environ["Q05_LATER_FROM"] = parent
        globals()["LATER_FROM"] = parent
        task, layer = _layer(REV)
        later = _later_cells(REV)
        errs = nb_boundary_violations(_nb(A_BASE), nb_r, later=later, layer=layer, layer_task=task)
    finally:
        globals()["LATER_FROM"] = "HEAD" if old is None else old
    print(f"\nENV-37c выключен ({parent[:9]}): слой {task}; нарушения: {errs}")
    assert task == ENV09_LAYER and layer, "при выключенном ENV-37c эффективный слой — не ENV-09e-p4"
    assert not [c for c, (t, _) in later.items() if t == ENV37C_LAYER], "записи ENV-37c применились вопреки Q05_LATER_FROM"
    named = {e.split(":", 1)[0] for e in errs}
    assert ENV37C_SOURCE_CELLS <= named, f"не названы: {sorted(ENV37C_SOURCE_CELLS - named)}"
    for cid in sorted(ENV37C_SOURCE_CELLS):
        kind = "source code-ячейки изменён" if q06._by_id(nb_r, cid)["cell_type"] == "code" else "различаются ['source']"
        assert f"{cid}: {kind}" in errs, (cid, kind, errs[:8])


# ---------------------------------------------------------------- A-INV-4: A/A-вывод, cell-041, точная доля k/n

def _float_digits(nb):
    """Число знаков display.float_format в cell-002 (ожидается 3)."""
    m = re.search(r"\{v:,?\.(\d+)f\}", q06._src(q06._by_id(nb, "cell-002")))
    if not m:
        raise ValueError("в cell-002 нет display.float_format вида {v:,.Nf}")
    return int(m.group(1))


def _R(nb):
    """R = значение по умолчанию в revenue_paths (cell-039), ожидается 2000."""
    m = re.search(r"def revenue_paths\(.*?R: int = (\d+)", q06._src(q06._by_id(nb, "cell-039")), re.S)
    if not m:
        raise ValueError("в cell-039 нет R: int = ...")
    return int(m.group(1))


def _gap_formula(k, n):
    """g(k) = round((k/n − ALPHA_PRIMARY) / sqrt(k/n·(1 − k/n)/n), 1) — выражение и округление как в source ячейки."""
    r = k / n
    return float(np.round((r - q06.ALPHA_PRIMARY) / np.sqrt(r * (1 - r) / n), 1))


def _pre_image_ks(share_txt, n, d):
    """Прообраз напечатанной доли: все k ∈ 1…n−1 с f'{k/n:.{d}f}' == share_txt (k = 0 исключён: MCSE = 0)."""
    return [k for k in range(1, n) if f"{k / n:.{d}f}" == share_txt]


def gap_flagged(share_txt, z_txt, n, d):
    """Предикат: True, если напечатанный зазор z_txt недостижим ни при каком k из прообраза доли share_txt."""
    ks = _pre_image_ks(share_txt, n, d)
    if not ks:
        return True
    z = float(z_txt)
    return not any(abs(_gap_formula(k, n) - z) <= 1e-9 for k in ks)


def exact_gap_violations(nb):
    """A-INV-4 (Ревизия 2): для 8 строк и GST/mSPRT напечатанный зазор достижим при некотором k/n из прообраза доли."""
    if q06.AA_NEW not in q06._ids(nb):
        return [f"нет {q06.AA_NEW}"]
    cell = q06._by_id(nb, q06.AA_NEW)
    text = q06._stream(cell)
    rows = list(q06.AA_ROW.finditer(text))
    errs = []
    if len(rows) != 8:
        errs.append(f"строк в таблице A/A: {len(rows)}, ожидалось 8")
    n, d = _R(nb), _float_digits(nb)
    for m in rows:
        key = (m.group(2), m.group(3), m.group(4))
        for name, share_g, z_g in (("GST", m.group(5), m.group(8)), ("mSPRT", m.group(6), m.group(10))):
            if gap_flagged(share_g, z_g, n, d):
                errs.append(f"{key} {name}: зазор {z_g} недостижим при доле {share_g} (n={n})")
    return errs


def _with_swapped_gaps(nb, traffic, share, cap):
    """Д1: копия nb, в stream q06-p4-aa-mcse в строке (traffic, share, cap) зазоры GST и mSPRT поменяны местами."""
    m2 = copy.deepcopy(nb)
    cell = q06._by_id(m2, q06.AA_NEW)
    for o in cell.get("outputs", []):
        if o.get("output_type") != "stream":
            continue
        txt = q06._join(o.get("text", ""))
        for m in q06.AA_ROW.finditer(txt):
            if (m.group(2), m.group(3), m.group(4)) == (traffic, share, cap):
                s = m.start()
                line = m.group(0)
                g8 = (m.start(8) - s, m.end(8) - s)
                g10 = (m.start(10) - s, m.end(10) - s)
                new_line = line[:g8[0]] + m.group(10) + line[g8[1]:g10[0]] + m.group(8) + line[g10[1]:]
                o["text"] = txt[:s] + new_line + txt[m.end():]
                return m2
    raise AssertionError(f"строка {traffic}/{share}/{cap} не найдена в stream")


def test_a_inv_4_aa_cell_structure_except_gap_branch():
    """A-INV-4 (1): aa_cell_violations на REV без ветки зазора `_print_consistent` (её ошибки — ложные, Ревизия 2)."""
    nb = _aa_nb()  # Q27
    errs = q06.aa_cell_violations(nb)
    gap_branch = [e for e in errs if GAP_MSG.search(e)]
    other = [e for e in errs if not GAP_MSG.search(e)]
    print(f"\naa_cell_violations на REV: всего {len(errs)}, ветка зазора (исключены) {len(gap_branch)}:")
    for e in gap_branch:
        print("  исключено:", e)
    print(f"прочие: {other}")
    assert not other, "\n".join(other)


def test_a_inv_4_exact_gap_on_rev_all_16_gaps_reachable():
    """A-INV-4 (2): точная проверка зазора по прообразу k/n — 0 нарушений на REV (8 строк x 2 метода)."""
    nb = _aa_nb()  # Q27
    errs = exact_gap_violations(nb)
    print(f"\nn={_R(nb)}, знаков доли={_float_digits(nb)}; нарушений exact-gap: {len(errs)} {errs}")
    assert not errs, "\n".join(errs)


def test_a_inv_4_detector_d1_swapped_gaps_flagged():
    """A-INV-4, Д1: в stream 6000/0.2/«Как есть» поменять местами зазоры GST (1.200) и mSPRT (−5.000) — нарушения
    обязаны появиться для GST и mSPRT этой строки."""
    nb = _aa_nb()  # Q27
    assert exact_gap_violations(nb) == []
    m2 = _with_swapped_gaps(nb, "6000", "0.200", "Как есть")
    errs = exact_gap_violations(m2)
    print(f"\nД1 нарушения: {errs}")
    assert any("'6000'" in e and "GST" in e for e in errs), f"Д1: GST не помечен: {errs}"
    assert any("'6000'" in e and "mSPRT" in e for e in errs), f"Д1: mSPRT не помечен: {errs}"


def test_a_inv_4_detector_d2_each_gap_pm_0_1_flagged_iff_unreachable():
    """A-INV-4, Д2: для каждого из 16 зазоров отдельно z ± 0.1. Предикат помечает мутацию тогда и только тогда,
    когда мутированное значение ∉ A = {g(k) : k ∈ прообраз}. Пойманные и непойманные перечисляются в логе."""
    nb = _aa_nb()  # Q27
    n, d = _R(nb), _float_digits(nb)
    caught, missed, gaps = [], [], 0
    for m in q06.AA_ROW.finditer(q06._stream(q06._by_id(nb, q06.AA_NEW))):
        key = f"({m.group(2)}, {m.group(3)}, {m.group(4)})"
        for name, share_g, z_g in (("GST", m.group(5), m.group(8)), ("mSPRT", m.group(6), m.group(10))):
            gaps += 1
            z = float(z_g)
            reachable = {round(_gap_formula(k, n), 1) for k in _pre_image_ks(share_g, n, d)}
            for sign in (+1, -1):
                zm = round(z + sign * 0.1, 1)
                flagged = gap_flagged(share_g, f"{zm:.3f}", n, d)
                in_a = any(abs(a - zm) <= 1e-9 for a in reachable)
                assert flagged == (not in_a), f"Д2 {key} {name} z={z_g} мутация {zm}: flagged={flagged}, в A={in_a}"
                (caught if flagged else missed).append(f"{key} {name} {z_g}{'+' if sign > 0 else '-'}0.1 -> {zm}")
    print(f"\nД2: зазоров {gaps}, мутаций {gaps * 2}, поймано {len(caught)}, не поймано {len(missed)}")
    print("поймано:\n  " + "\n  ".join(caught))
    print("не поймано (значение совпадает с достижимым соседнего k):\n  " + "\n  ".join(missed))
    assert len(caught) >= 1, "Д2: ни одна мутация не поймана"


def test_a_inv_4_cell_041_text_and_stream_values_on_rev():
    """A-INV-4 (3): p4_text41_violations(REV, BASE) == []; cell-041 содержит «на 1.2 MCSE» и «на 0.8 и 1.9 MCSE»,
    без «на 1.1 MCSE» и «2.0 MCSE»; stream даёт 1.900 (300/0.2/«С порогом», mSPRT) и 1.200 (6000/0.2/«Как есть», GST)."""
    nb = _aa_nb()  # Q27
    base = q06._nb(q06.BASE, NB)
    errs = q06.p4_text41_violations(nb, base)
    assert not errs, "\n".join(errs)
    t = q06._src(q06._by_id(nb, "cell-041"))
    for needle in ("на 1.2 MCSE", "на 0.8 и 1.9 MCSE"):
        assert needle in t, f"в cell-041 нет {needle!r}"
    for bad in ("на 1.1 MCSE", "2.0 MCSE"):
        assert bad not in t, f"в cell-041 осталось {bad!r}"
    rows = q06._aa_stream_rows(nb)
    z_ms = q06._aa_row(rows, 300, 0.2, "С порогом")["z_msprt"]
    z_gst = q06._aa_row(rows, 6000, 0.2, "Как есть")["z_gst"]
    assert z_ms == 1.9, f"300/0.2/С порогом mSPRT = {z_ms}, ожидалось 1.900"
    assert z_gst == 1.2, f"6000/0.2/Как есть GST = {z_gst}, ожидалось 1.200"


def test_a_inv_4_detector_cell_041_from_a_base_flagged():
    """A-INV-4, детектор: source cell-041 из A_BASE в REV -> p4_text41_violations обязан быть непуст."""
    nb = _aa_nb()  # Q27
    mutated = copy.deepcopy(nb)
    q06._by_id(mutated, "cell-041")["source"] = q06._src(q06._by_id(_nb(A_BASE), "cell-041"))
    errs = q06.p4_text41_violations(mutated, q06._nb(q06.BASE, NB))
    print(f"\nошибки детектора: {errs}")
    assert errs, "детектор не сработал: cell-041 из A_BASE прошёл проверку"


def test_a_inv_4_detector_old_stream_passes_exact_check_documented():
    """A-INV-4 (документированное ограничение): старый вывод A_BASE проходит точную проверку (он согласован с каким-то
    k/n: доли округлены из k/2000 с чётным k), поэтому точная проверка не является детектором «живого» расчёта.
    Ожидание: exact_gap_violations(A_BASE) == []. Живой расчёт подтверждают A-INV-2 и A-INV-3."""
    errs = exact_gap_violations(_nb(A_BASE))
    print(f"\nexact_gap_violations(A_BASE): {errs}")
    assert errs == [], "старый вывод не проходит точную проверку: ограничение из спеки нарушено, см. лог"


# ---------------------------------------------------------------- A-INV-5: числа текста П4

def _tokens(src):
    return [m.group(0) for m in numcheck.NUM_RE.finditer(src)]


def _md_src(nb):
    return {c.get("id"): q06._src(c) for c in nb["cells"] if c.get("cell_type") == "markdown"}


def _code(nb):
    return [c for c in nb["cells"] if c.get("cell_type") == "code"]


def stale_tokens(nb_rev, nb_a):
    """A-INV-5 (а): токены markdown REV, подтверждённые только старым выводом q06-p4-aa-mcse."""
    aa_old = [q06._by_id(nb_a, q06.AA_NEW)]
    aa_new = [q06._by_id(nb_rev, q06.AA_NEW)]
    others = [c for c in _code(nb_rev) if c.get("id") != q06.AA_NEW]
    stale = set()
    for cid, src in _md_src(nb_rev).items():
        for t in set(_tokens(src)):
            if (numcheck.confirm(t, aa_old, ("id", "pct")) and not numcheck.confirm(t, aa_new, ("id", "pct"))
                    and not any(numcheck.confirm(t, [c], ("id", "pct")) for c in others)):
                if (cid, t) not in EXCEPTIONS_A:
                    stale.add((cid, t))
    return stale


def unconfirmed_by_cell(nb):
    code = _code(nb)
    return {cid: set(numcheck.unconfirmed(_tokens(src), code, ("id", "pct"))) for cid, src in _md_src(nb).items()}


def test_a_inv_5_no_stale_numbers_in_p4_text():
    """A-INV-5 (а): ни одно число markdown REV не подтверждено только старым выводом A/A (за вычетом EXCEPTIONS_A)."""
    stale = stale_tokens(_nb(REV), _nb(A_BASE))
    print(f"\nустаревшие (а): {sorted(stale)}; EXCEPTIONS_A: {EXCEPTIONS_A}")
    assert not stale, f"устаревшие числа: {sorted(stale)}"


def test_a_inv_5_no_new_unconfirmed_numbers_per_cell():
    """A-INV-5 (б): для каждой markdown-ячейки unconfirmed(REV) ⊆ unconfirmed(A_BASE)."""
    rev_u, base_u = unconfirmed_by_cell(_nb(REV)), unconfirmed_by_cell(_nb(A_BASE))
    total_rev = sum(len(v) for v in rev_u.values())
    total_base = sum(len(v) for v in base_u.values())
    print(f"\nнеподтверждённых токенов: A_BASE {total_base} в {sum(1 for v in base_u.values() if v)} ячейках; "
          f"REV {total_rev} в {sum(1 for v in rev_u.values() if v)} ячейках")
    for cid in sorted(rev_u):
        if rev_u[cid]:
            print(f"  {cid}: REV {sorted(rev_u[cid])}")
    bad = {}
    for cid, u in rev_u.items():
        if cid not in base_u:
            bad[cid] = ("ячейки нет в A_BASE", sorted(u))
        elif not u <= base_u[cid]:
            bad[cid] = sorted(u - base_u[cid])
    assert not bad, f"новые неподтверждённые числа: {bad}"
    assert set(EXCEPTIONS_A) <= {(c, t) for c, ts in rev_u.items() for t in ts}, "EXCEPTIONS_A без соответствия"


def test_a_inv_5_detector_old_cell_041_in_rev_is_flagged_or_covered_by_a_inv_4():
    """A-INV-5, детектор: source cell-041 из A_BASE в REV. Токены 1.1 и 2.0 должны быть найдены (а), если их не
    подтверждают другие ячейки; иначе покрывает A-INV-4 (тестер пишет это в отчёте)."""
    nb = _nb(REV)
    mutated = copy.deepcopy(nb)
    q06._by_id(mutated, "cell-041")["source"] = q06._src(q06._by_id(_nb(A_BASE), "cell-041"))
    stale = {t for c, t in stale_tokens(mutated, _nb(A_BASE)) if c == "cell-041"}
    others = [c for c in _code(mutated) if c.get("id") != q06.AA_NEW]
    aa_new = [q06._by_id(mutated, q06.AA_NEW)]
    covered_elsewhere = []
    expected = set()
    for t in ("1.1", "2.0"):
        if any(numcheck.confirm(t, [c], ("id", "pct")) for c in others + aa_new):
            covered_elsewhere.append(t)
        else:
            expected.add(t)
    print(f"\n(а) на мутанте, cell-041: {sorted(stale)}; покрыто A-INV-4 (подтверждено другими выводами): "
          f"{covered_elsewhere}; ожидается найти: {sorted(expected)}")
    assert expected <= stale, f"детектор (а) не нашёл {sorted(expected - stale)}"


# ---------------------------------------------------------------- A-INV-6: документы описывают исход A

def test_a_inv_6_claude_section_8():
    """A-INV-6: CLAUDE.md §8 (от «## 8.» до «## 9.») содержит команду установки из файла и не содержит pip install -q pytest."""
    text = _git("show", f"{REV}:{CLAUDE_REL}")
    m = re.search(r"^## 8\..*?(?=^## 9\.)", text, re.S | re.M)
    assert m, "нет раздела §8 или §9"
    sec = m.group(0)
    assert "pip install -r tests/requirements-tests.txt" in sec, "§8: нет pip install -r tests/requirements-tests.txt"
    assert "-m venv .venv-tests" in sec, "§8: нет -m venv .venv-tests"
    assert "pip install -q pytest" not in sec, "§8 содержит pip install -q pytest"


def test_a_inv_6_detector_claude_section_8_on_a_base_fails():
    """A-INV-6, детектор: §8 на A_BASE (до Q05) обязан падать на той же проверке."""
    text = _git("show", f"{A_BASE}:{CLAUDE_REL}")
    m = re.search(r"^## 8\..*?(?=^## 9\.)", text, re.S | re.M)
    sec = m.group(0) if m else ""
    ok = ("pip install -r tests/requirements-tests.txt" in sec and "-m venv .venv-tests" in sec
          and "pip install -q pytest" not in sec)
    assert not ok, "детектор не сработал: §8 на A_BASE прошёл проверку"


def test_a_inv_6_readme_environment_section():
    """A-INV-6: tests/README.md «## Окружение» проходит INV-3, содержит 2.5.5, не содержит «Известные красные» и 2.4.6."""
    sec = readme_env_section(_git("show", f"{REV}:{README_REL}"))
    assert sec is not None, "нет раздела «## Окружение»"
    errs = readme_env_errors(_git("show", f"{REV}:{README_REL}"))
    assert not errs, "\n".join(errs)
    assert "2.5.5" in sec, "в разделе нет 2.5.5"
    assert "Известные красные" not in sec, "в разделе осталось «Известные красные»"
    assert "2.4.6" not in sec, "в разделе осталось 2.4.6"


def test_a_inv_6_adr_0028_describes_revision_a():
    """A-INV-6: ADR 0028 содержит «Ревизия: Исход A», 2.5.5, 1.2, 1.9."""
    adr = _git("show", f"{REV}:{ADR_REL}")
    for needle in ("Ревизия: Исход A", "2.5.5", "1.2", "1.9"):
        assert needle in adr, f"ADR 0028 не содержит {needle!r}"


def test_a_inv_6_progress_has_q05_revision_a_line():
    """A-INV-6: docs/PROGRESS.md (REV) содержит строку, совпадающую с ^(- )?Q05 \\(ревизия A\\).
    Строка должна быть внесена закрывающим коммитом (ADR, «Документы»); без неё документы не описывают исход A."""
    prog = _git("show", f"{REV}:{PROGRESS_REL}")
    hits = [ln for ln in prog.splitlines() if re.match(r"^(- )?Q05 \(ревизия A\)", ln)]
    stat = [ln[:160] for ln in prog.splitlines() if re.search(r"^\|?\s*Q05 \|", ln)]
    print(f"\nстрока статуса Q05 в PROGRESS (REV): {stat}")
    assert hits, "в docs/PROGRESS.md (REV) нет строки «Q05 (ревизия A)»"


# ---------------------------------------------------------------- A-INV-7: границы коммитов «Q05:»

def boundary_violations_a(paths):
    """A-INV-7: вне белого списка тела + CLAUDE.md + П4; *.ipynb — только П4; ни одного пути .venv*."""
    bad = []
    for p in sorted(paths):
        if p.startswith(".venv"):
            bad.append(f"{p}: путь .venv*")
        elif p == NB or p == CLAUDE_REL:
            continue
        elif p.endswith(".ipynb"):
            bad.append(f"{p}: *.ipynb (единственный допустимый — П4)")
        elif not any(rx.fullmatch(p) for rx in WHITELIST_RX):
            bad.append(f"{p}: вне белого списка")
    return bad


def test_a_inv_7_commit_boundaries_of_q05():
    """A-INV-7: объединение файлов коммитов «Q05:» ⊆ белого списка + CLAUDE.md + П4; *.ipynb только П4."""
    paths = set()
    for c in Q05_COMMITS:
        paths |= files_of(c)
    bad = boundary_violations_a(paths)
    print(f"\nкоммиты Q05: {[c[:9] for c in Q05_COMMITS]}\nфайлы: {sorted(paths)}\nнарушения: {bad}")
    assert not bad, f"нарушение границ: {bad}"


def test_a_inv_7_detector_flags_foreign_paths_and_passes_allowed():
    """A-INV-7, детектор: П3 *.ipynb, site/build_site.py и tests/test_Q06.py — ловятся; П4 и CLAUDE.md — нет."""
    flagged = boundary_violations_a([P3, "site/build_site.py", "tests/test_Q06.py"])
    passed = boundary_violations_a([NB, CLAUDE_REL])
    print(f"\nпойманы: {flagged}\nпропущены (ожидается пусто): {passed}")
    assert len(flagged) == 3, f"детектор границ: {flagged}"
    assert passed == [], f"разрешённые пути помечены: {passed}"
