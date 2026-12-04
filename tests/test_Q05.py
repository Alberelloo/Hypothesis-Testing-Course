"""Тесты Q05 (тестер): окружение тестов — файл версий и воспроизводимость slow-тестов.

Спека specs/Q05.md, ADR 0028. Выбран исход B (эскалация): `tests/requirements-tests.txt` = freeze текущего
`.venv-tests` (numpy 2.4.6); `.venv-tests` не меняется; slow `test_B06c::test_inv_1_head…` остаётся красным.

INV-1 — точные пины `==` (структурный) + детектор (`>=`, `-e .` в памяти).
INV-2 (slow) — чистый venv, созданный только из файла, в `tmp_path / ".venv-tests"` (basetemp задаёт запускающий
    pytest; путь содержит `.venv-tests`). Установка — жёсткий шаг (ошибка = fail). Для исхода B проверяется
    задокументированная краснота B06c: 1 failed / 1 passed, расхождения — ровно набор из ADR 0028, без ослабления
    `test_B06c`. Критерий исхода A «2 passed» здесь НЕ выполняется — это фиксируется в отчёте как «не выполнен, эскалация».
INV-3 — `tests/README.md`, раздел «## Окружение» (контентный) + детектор на `df2b2aa^`.
INV-4 — покрытие импортов тестов и code-ячеек Курса I, ограничения B10c (структурный) + детектор (удаление xxhash).
INV-5 (slow, в составе INV-2) — ядро nbclient работает в проверяемом venv (sys.prefix и версия numpy).
INV-6 — границы коммитов `Q05:` (структурный) + детектор белого списка; ADR и строка «эскалация Q05» на месте.

Переопределение: env `Q05_REV` (по умолчанию последний коммит «Q05:»), `Q05_BASE` (по умолчанию REV-серии ^).
"""
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import pytest
from packaging.version import Version

ROOT = Path(__file__).resolve().parents[1]
REQ = ROOT / "tests" / "requirements-tests.txt"
README = ROOT / "tests" / "README.md"
COURSE1 = ROOT / "1. Дизайн и анализ экспериментов"
ADR = ROOT / "docs" / "decisions" / "0028-q05-test-environment.md"
PROGRESS_PATH = "docs/PROGRESS.md"

PIN_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*==[0-9][^\s=;#]*$")
REQUIRED_NAMES = ("pytest numpy scipy pandas matplotlib seaborn statsmodels scikit-learn networkx pymc arviz "
                  "preliz plotly ipywidgets nbclient nbformat ipykernel xxhash kagglehub").split()
DIST_MAP = {"sklearn": "scikit-learn", "PIL": "pillow", "yaml": "pyyaml",
            "dateutil": "python-dateutil", "IPython": "ipython"}
# ADR 0028, «Исключения проверки импортов (INV-4 в)»: список пуст. Модуль сюда можно добавить только с причиной в ADR.
EXCLUSIONS: dict = {}
# Ожидаемая краснота B06c в исходе B (ADR 0028, таблица «база»): 5 ячеек.
EXPECTED_B06C_RED = {"cell-008", "cell-009", "cell-039", "cell-077", "q06-p4-aa-mcse"}
# INV-6: белый список из раздела «Границы» спеки. Решение формана: спека и отчёты коммитятся с задачей.
WHITELIST = [
    r"tests/requirements-tests\.txt", r"tests/README\.md", r"tests/test_Q05\.py",
    r"docs/decisions/0028-q05-test-environment\.md", r"docs/PROGRESS\.md", r"IMPROVEMENT-BACKLOG\.md",
    r"specs/Q05\.md",
    r"reports/[^/]*Q05[^/]*",
]
WHITELIST_RX = [re.compile(p) for p in WHITELIST]


# ---------------------------------------------------------------- общие помощники

def _git(*args):
    r = subprocess.run(["git", *args], cwd=str(ROOT), stdin=subprocess.DEVNULL, capture_output=True,
                       text=True, encoding="utf-8")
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
    """Нормализованное имя -> версия, по строкам файла (без проверки формата; её делает validate_pins)."""
    out = {}
    for ln in significant_lines(text):
        if "==" in ln:
            name, ver = ln.split("==", 1)
            out[norm(name)] = ver
    return out


def validate_pins(text):
    """Список ошибок формата файла версий (INV-1). Пустой список = файл корректен."""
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
    """Модуль верхнего уровня -> набор источников: tests/*.py (ast) и code-ячейки Курса I (ast, при сбое — регулярка)."""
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


def local_modules():
    names = {p.stem for p in (ROOT / "tests").glob("*.py")}
    names |= {p.stem for p in COURSE1.rglob("*.py")}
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
    """`pip freeze --all` (без строки pip, которой нет в файле), нормализованные пары (имя, версия)."""
    r = subprocess.run([str(venv / "bin" / "pip"), "freeze", "--all", "--disable-pip-version-check"],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", timeout=600)
    assert r.returncode == 0, f"pip freeze: {r.stderr}"
    pairs = set()
    for ln in r.stdout.splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("#"):
            continue
        if ln.lower().startswith("pip=="):
            continue
        assert "==" in ln, f"freeze-строка не вида имя==версия: {ln!r}"
        name, ver = ln.split("==", 1)
        pairs.add((norm(name), ver))
    return pairs


def file_pairs(text):
    return {(norm(ln.split("==", 1)[0]), ln.split("==", 1)[1]) for ln in significant_lines(text) if "==" in ln}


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


def boundary_violations(paths):
    bad = []
    for p in paths:
        if p.endswith(".ipynb"):
            bad.append(f"{p}: *.ipynb")
        elif not any(rx.fullmatch(p) for rx in WHITELIST_RX):
            bad.append(f"{p}: вне белого списка")
    return bad


# ---------------------------------------------------------------- INV-1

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
    ge_text = text.replace(f"numpy=={ver}", f"numpy>={ver}")
    ed_text = text + "\n-e .\n"
    err_ge = validate_pins(ge_text)
    err_ed = validate_pins(ed_text)
    assert any("numpy>=" in e for e in err_ge), f"детектор `>=` не сработал: {err_ge}"
    assert any("-e ." in e for e in err_ed), f"детектор `-e .` не сработал: {err_ed}"


# ---------------------------------------------------------------- INV-2, INV-5 (slow, один venv на модуль)

@pytest.fixture(scope="module")
def q05_venv(tmp_path_factory):
    """Чистый venv, созданный только из tests/requirements-tests.txt. Ошибка установки — fail, не skip."""
    py = shutil.which("python3.12")
    if not py:
        pytest.fail("python3.12 не найден: блокер INV-2 (окружение не создаётся)")
    base = tmp_path_factory.mktemp("q05venv")
    venv = base / ".venv-tests"
    r = subprocess.run([py, "-m", "venv", str(venv)], stdin=subprocess.DEVNULL, capture_output=True,
                       text=True, encoding="utf-8", timeout=600)
    assert r.returncode == 0, f"venv: {r.stderr[-2000:]}"
    t0 = time.monotonic()
    r = subprocess.run([str(venv / "bin" / "pip"), "install", "-r", str(REQ), "--disable-pip-version-check"],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", timeout=3600)
    secs = time.monotonic() - t0
    assert r.returncode == 0, f"pip install -r {REQ.name} завершился с кодом {r.returncode}:\n" + \
        (r.stdout + r.stderr)[-4000:]
    print(f"\nvenv: {venv}\ninstall: {secs:.1f} с")
    return venv


@pytest.mark.slow
def test_inv_2_install_from_file_gives_freeze_equal_to_file(q05_venv):
    """INV-2 (часть 1, исход B): установка из файла прошла (проверено фикстурой), pip freeze == файл, pip check чист."""
    text = REQ.read_text(encoding="utf-8")
    fz = freeze_set(q05_venv)
    fp = file_pairs(text)
    only_file = sorted(fp - fz)
    only_freeze = sorted(fz - fp)
    print(f"\nfreeze: {len(fz)}, файл: {len(fp)}; только в файле: {only_file}; только в freeze: {only_freeze}")
    assert not only_file and not only_freeze, f"freeze != файл: в файле {only_file}, в freeze {only_freeze}"
    r = subprocess.run([str(q05_venv / "bin" / "pip"), "check"], stdin=subprocess.DEVNULL, capture_output=True,
                       text=True, encoding="utf-8", timeout=600)
    print(f"pip check: rc={r.returncode} {r.stdout.strip()[:500]}")
    assert r.returncode == 0, f"pip check: {r.stdout}{r.stderr}"


@pytest.mark.slow
def test_inv_2_b06c_pair_exit_b_documented_red(q05_venv):
    """INV-2 (часть 2, исход B): два slow-теста B06c из venv по файлу. Ожидание исхода B: `1 failed, 1 passed`,
    красный ровно head-тест, расхождения — набор ADR 0028 (EXPECTED_B06C_RED). Критерий исхода A «2 passed» не
    выполняется и не подменяется: этот тест фиксирует задокументированную краснота, test_B06c не ослабляется."""
    py = str(q05_venv / "bin" / "python")
    cmd = [py, "-m", "pytest", "-m", "slow", "-q", "-p", "no:cacheprovider", "--durations=0",
           "tests/test_B06c.py::test_inv_1_head_executes_without_errors_and_outputs_match_head",
           "tests/test_B06c.py::test_inv_1_second_run_is_deterministic"]
    t0 = time.monotonic()
    r = subprocess.run(cmd, cwd=str(ROOT), stdin=subprocess.DEVNULL, capture_output=True, text=True,
                       encoding="utf-8", timeout=3600)
    secs = time.monotonic() - t0
    out = r.stdout + r.stderr
    print(f"\nкоманда: {' '.join(cmd)}\nrc={r.returncode}, {secs:.1f} с")
    print(out[-12000:])
    summary = [ln for ln in out.splitlines() if re.search(r"\d+ (passed|failed)", ln) and " in " in ln]
    assert summary, "нет итоговой строки pytest"
    assert "1 failed, 1 passed" in summary[-1], f"ожидалась задокументированная краснота (исход B): {summary[-1]}"
    assert r.returncode == 1, f"rc={r.returncode}, ожидался 1 (одна красная проверка)"
    failed = re.findall(r"^FAILED (\S+)", out, re.M)
    assert failed == ["tests/test_B06c.py::test_inv_1_head_executes_without_errors_and_outputs_match_head"], \
        f"красным должен быть только head-тест: {failed}"
    ids = set(re.findall(r"\b(cell-\d+|q06-[\w-]+) \[(?:stdout|stderr|plain)\]", out))
    cnt = re.findall(r"расхождени\w* с HEAD \((\d+)\)", out)  # B06c: «расхождения с HEAD (N)»
    assert cnt and int(cnt[0]) == len(EXPECTED_B06C_RED), f"число расхождений: {cnt}"
    assert ids == EXPECTED_B06C_RED, (
        f"расхождения отличаются от ADR 0028: лишние {sorted(ids - EXPECTED_B06C_RED)}, "
        f"пропавшие {sorted(EXPECTED_B06C_RED - ids)}")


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
    """INV-5: исполнение через tests/exec_helpers.execute_notebook из venv по файлу; первая строка вывода —
    путь venv (sys.prefix ядра), вторая — numpy из файла. Ловит подмену kernelspec `python3`."""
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


# ---------------------------------------------------------------- INV-3

def test_inv_3_readme_describes_venv_from_file():
    """INV-3: раздел «## Окружение» описывает создание venv из файла, Python 3.12, без одиночного pip install -q pytest."""
    errs = readme_env_errors(README.read_text(encoding="utf-8"))
    assert not errs, "\n".join(errs)


def test_inv_3_detector_old_readme_fails():
    """INV-3, детектор: README до Q05 (df2b2aa^) должен падать на той же проверке."""
    first = q05_commits()[0]
    old = _git("show", f"{first}^:tests/README.md")
    errs = readme_env_errors(old)
    assert errs, "детектор не сработал: старый README прошёл проверку INV-3"


# ---------------------------------------------------------------- INV-4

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
    """INV-4 (в): каждый сторонний модуль из import во всех tests/*.py и code-ячейках Курса I есть в файле.
    Список исключений пуст (ADR 0028). Перечень найденного выводится в лог."""
    text = REQ.read_text(encoding="utf-8")
    imps = corpus_imports()
    third = sorted(m for m in imps if m not in set(sys.stdlib_module_names) and m not in local_modules()
                   and not m.startswith("_"))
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


# ---------------------------------------------------------------- INV-6

def test_inv_6_commit_boundaries():
    """INV-6: объединение файлов коммитов «Q05:» ⊆ белого списка, без *.ipynb; ADR 0028 и «эскалация Q05» на месте."""
    commits = q05_commits()
    assert commits, "нет коммитов с темой «Q05:»"
    rev = os.environ.get("Q05_REV") or commits[-1]
    paths = set()
    for c in commits:
        out = _git("diff", "--name-only", "--no-renames", f"{c}^", c)
        paths |= {p for p in out.splitlines() if p}
    print(f"\nкоммиты Q05: {commits}; REV={rev}; файлы: {sorted(paths)}")
    bad = boundary_violations(sorted(paths))
    assert not bad, f"нарушение границ: {bad}"
    adr = _git("show", f"{rev}:docs/decisions/0028-q05-test-environment.md")
    assert "requirements-tests.txt" in adr, "ADR 0028 не ссылается на requirements-tests.txt"
    assert ("Исход A" in adr) or ("Исход B" in adr), "ADR 0028 не содержит «Исход A/B»"
    if "Исход B" in adr:
        prog = _git("show", f"{rev}:{PROGRESS_PATH}")
        assert any(re.match(r"^(- )?эскалация Q05", ln) for ln in prog.splitlines()), \
            "в исходе B в docs/PROGRESS.md нет строки, начинающейся с «эскалация Q05»"


def test_inv_6_detector_boundary_check_flags_violations():
    """INV-6, детектор: ipynb и файл вне белого списка должны ловиться."""
    bad = boundary_violations(["1. Дизайн и анализ экспериментов/П4. Последовательное тестирование/practice.ipynb",
                               "site/build_site.py", "tests/requirements-tests.txt", "reports/coder-Q05.md"])
    assert len(bad) == 2, f"детектор границ: {bad}"
