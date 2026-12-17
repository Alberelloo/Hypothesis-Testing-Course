"""Тесты Q08: контракты функций — П7 `cuped` ≡ 05 `cuped` (EffectResult), самодостаточная `b11-func` в 06,
проверка задания 3 П7 отвергает заглушку `return 0.05` (specs/Q08.md, INV-1…INV-5).

Конвенции tests/README.md (регрессионные тесты задачи Qxx):
- объекты задачи — коммиты с темой «Q08:»; BASE = родитель первого из них (50fbe27^ = c38ca6b);
- REV = последний коммит «Q08:», меняющий *.ipynb (50fbe27); env Q08_REV переопределяет REV
  (Q08_REV=50fbe27^ — состояние до задачи; INV-1…INV-3 на нём обязаны падать, INV-4/INV-5 — нет);
- файлы читаются через git show REV:…, ноутбуки — через json; исполнение — из `git archive REV` во временной
  папке: рабочее дерево не читается и не меняется (параллельные правки других задач не влияют);
- тесты сверх спеки — `test_info_…`, в вердикт INV не входят (печатаются в отчёт как INFO);
- slow: исполнение ноутбуков через nbclient (INV-4) и медленные существующие тесты B07a/B11, которые спека
  относит к INV-4. Быстрые INV-1…INV-3, INV-5 и тесты сверх спеки — не slow.

Ожидаемый текст спеки (абзац ячейки 039, код ячейки 042, строки ячейки 027, предложение в 06) читается из
`git show REV:specs/Q08.md`, а не копируется сюда, чтобы не было расхождения между спекой и тестом.

Поздние правки (Q17 ревизия 2, ADR 0028): после смены окружения (numpy 2.5.5) сохранённый вывод `gen032` в 06
обновлён коммитом «Q17:». Сравнение прогона с сохранённым (`_compare_run_to_saved`) берёт ячейки из `LATER_EDITS`
в версии последнего коммита задачи, достижимого из `Q08_LATER_FROM` (по умолчанию HEAD), если REV — его предок;
иначе — версия на REV. Исполняется по-прежнему дерево REV; прочие тесты читают REV напрямую.
`Q08_LATER_FROM=<родитель коммита Q17>` отключает позднюю правку (детектор). Защита — `test_inv_4_06_later_edits_keep_source`
(поздняя версия отличается от REV только `outputs`).

Закреплённое окружение (ADR 0028; ENV-63b): исполняющие тесты берут интерпретатор `pinned_python()` —
`.venv-tests/bin/python`, если venv есть (CLAUDE.md §8), иначе интерпретатор самого процесса тестов (канонический
прогон в Docker course-tests, ENV-30). Признак закреплённости — не путь, а содержимое: версии всех дистрибутивов
tests/requirements-tests.txt совпадают (иначе AssertionError с расхождениями). Защита — test_env_pinned_python_*:
пустой venv на месте окружения и чужой пин в копии файла отвергаются.
"""
import ast
import io
import json
import math
import os
import re
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
C1 = "1. Дизайн и анализ экспериментов"
P7_DIR = f"{C1}/П7. Финальный кейс"
NB7 = f"{P7_DIR}/practice.ipynb"
L05 = f"{C1}/05. Методы ускорения AB тестов/lecture.ipynb"
DIR06 = f"{C1}/06. Подбор уровня значимости и размера выборки теста"
NB06 = f"{DIR06}/lecture.ipynb"
SPEC = "specs/Q08.md"
TASK = "Q08:"

# ---------------------------------------------------------------- закреплённое окружение (ADR 0028; ENV-63b)
# Два допустимых размещения одного и того же окружения: локальный venv `<корень>/.venv-tests` (CLAUDE.md §8) и
# канонический прогон в Docker `course-tests:latest` (ENV-30, docs/PIPELINE.md), где venv нет, а пины файла
# установлены в сам интерпретатор процесса тестов. Признак закреплённости — не путь к python, а содержимое: версии
# всех дистрибутивов файла tests/requirements-tests.txt в проверяемом интерпретаторе (PIN_CHECK, python -I).
# Путь к venv сам по себе ничего не говорит о версиях в нём (ENV-30: 41 пакет из 143), поэтому проверка по содержимому.
VENV_DIR = ROOT / ".venv-tests"
REQ = ROOT / "tests" / "requirements-tests.txt"
PIN_CHECK = r'''
import importlib.metadata as md, json, re, sys
norm = lambda n: re.sub(r"[-_.]+", "-", n).lower()  # noqa: E731
pins = {}
for ln in open(sys.argv[1], encoding="utf-8"):
    ln = ln.strip()
    if ln and not ln.startswith("#") and "==" in ln:
        name, ver = ln.split("==", 1)
        pins[norm(name)] = ver
bad = {}
for name, ver in pins.items():
    try:
        have = md.version(name)
    except md.PackageNotFoundError:
        have = None
    if have != ver:
        bad[name] = [ver, have]
print(json.dumps({"python": sys.version.split()[0], "pins": len(pins), "bad": bad}))
'''


def pin_errors(py, req=None):
    """{(дистрибутив, пин, установленная версия или None)} — расхождения версий интерпретатора py с файлом req
    (по умолчанию tests/requirements-tests.txt); пусто — окружение закреплено. Ошибка запуска — AssertionError."""
    r = subprocess.run([str(py), "-I", "-c", PIN_CHECK, str(req or REQ)], stdin=subprocess.DEVNULL,
                       capture_output=True, encoding="utf-8", timeout=300)
    assert r.returncode == 0, f"проверка пинов в {py}: код {r.returncode}\n{r.stderr[-1500:]}"
    rep = json.loads(r.stdout.strip().splitlines()[-1])
    assert rep["pins"] >= 100, f"файл пинов прочитан частично: {rep['pins']}"
    return {(n, v[0], v[1]) for n, v in rep["bad"].items()}


def pinned_python(venv=None):
    """Интерпретатор закреплённого окружения: `.venv-tests/bin/python`, если venv есть (CLAUDE.md §8), иначе —
    интерпретатор самого процесса тестов (Docker course-tests: тот же python). В обоих случаях версии всех
    дистрибутивов равны tests/requirements-tests.txt, иначе AssertionError перечисляет расхождение."""
    venv_py = Path(VENV_DIR if venv is None else venv) / "bin" / "python"
    py = venv_py if venv_py.exists() else Path(sys.executable)
    bad = pin_errors(py)
    assert not bad, (f"{py} — не закреплённое окружение ADR 0028 ({'venv' if py == venv_py else 'интерпретатор процесса'}): "
                     f"{len(bad)} версий отличаются от {REQ.name}: "
                     + "; ".join(f"{n}: пин {p}, установлено {h}" for n, p, h in sorted(bad)[:12]))
    return py


def test_env_pinned_python_satisfies_file_pins():
    """Закреплённое окружение (ADR 0028, ENV-63b): `pinned_python()` — существующий файл Python 3.12, и версии всех
    дистрибутивов tests/requirements-tests.txt в нём равны файлу (проверка в самом интерпретаторе, `python -I`)."""
    py = pinned_python()
    layout = "venv .venv-tests" if py.parent.parent == VENV_DIR else "интерпретатор процесса тестов (Docker course-tests)"
    r = subprocess.run([str(py), "-I", "-c", "import sys; print(sys.version_info[:2])"], stdin=subprocess.DEVNULL,
                       capture_output=True, encoding="utf-8", timeout=120)
    assert r.stdout.strip() == "(3, 12)", (r.stdout, r.stderr)
    assert pin_errors(py) == set()
    print(f"\n[info] закреплённое окружение: {py} ({layout}), Python {r.stdout.strip()}, все пины файла совпали")


def test_env_pinned_python_detector_empty_venv_is_rejected(tmp_path):
    """Детектор (ENV-63b): путь `.venv-tests/bin/python` сам по себе не доказывает закреплённость — пустой venv
    (`python -m venv --without-pip`) на месте окружения отвергается: все пины файла без установленных версий,
    `pinned_python()` падает AssertionError «не закреплённое окружение»."""
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(tmp_path / "venv")], check=True,
                   stdin=subprocess.DEVNULL, capture_output=True, timeout=300)
    empty_py = tmp_path / "venv" / "bin" / "python"
    assert empty_py.exists()
    bad = pin_errors(empty_py)
    assert bad and all(installed is None for _, _, installed in bad), sorted(bad)[:5]
    with pytest.raises(AssertionError, match="не закреплённое окружение ADR 0028"):
        pinned_python(venv=tmp_path / "venv")


def test_env_pinned_python_detector_foreign_pin_is_named(tmp_path):
    """Детектор (ENV-63b): проверка читает файл пинов, а не память теста, — в копии файла у numpy другая версия:
    расхождение ровно {numpy: (пин копии, версия интерпретатора)}."""
    lines = REQ.read_text(encoding="utf-8").splitlines(keepends=True)
    i = [k for k, ln in enumerate(lines) if ln.startswith("numpy==")]
    assert len(i) == 1, i
    pin = lines[i[0]].strip().split("==", 1)[1]
    foreign = tmp_path / "requirements-tests.txt"
    lines[i[0]] = f"numpy=={pin}0\n"  # «2.5.50» ≠ «2.5.5»: другая версия того же дистрибутива
    foreign.write_text("".join(lines), encoding="utf-8")
    py = pinned_python()
    assert pin_errors(py, req=foreign) == {("numpy", f"{pin}0", pin)}


Q08_CELL = "q08-effectresult"
# Ячейки П7, которые спека разрешает менять (INV-5).
CHANGED_P7 = {"cell-027", "cell-039", "cell-040", "cell-041", "cell-042", "cell-055"}
CHANGED_06 = {"b11-func-md", "b11-func"}
# Белый список файлов для коммитов «Q08:» (Q-INV-B): ноутбуки задачи + учётные файлы DoD.
WHITE_NB = {NB7, NB06}
WHITE_PREFIX = ("specs/", "reports/", "docs/", "tests/")
WHITE_EXACT = {"IMPROVEMENT-BACKLOG.md"}
# Q17 ревизия 2: дрейф вывода `rng.binomial` после смены окружения, ADR 0028 (ячейка -> задача поздней правки).
LATER_EDITS = {(NB06, "gen032"): "Q17"}  # Q17 ревизия 2
LATER_FROM = os.environ.get("Q08_LATER_FROM", "HEAD")  # Q17 ревизия 2


# ---------------------------------------------------------------- git и объекты задачи
def _git_bytes(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=str(ROOT), capture_output=True,
                          stdin=subprocess.DEVNULL, check=True).stdout


def _git(*args):
    return _git_bytes(*args).decode("utf-8")


def _files_of(commit):
    return [f for f in _git("show", "--name-only", "--format=", commit).splitlines() if f]


_LOG = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H%x09%s").splitlines()]
TASK_COMMITS = [h for h, subj in _LOG if subj.startswith(TASK)]
NB_COMMITS = [c for c in TASK_COMMITS if any(f.endswith(".ipynb") for f in _files_of(c))]
assert TASK_COMMITS and NB_COMMITS, "нет коммитов «Q08:» с *.ipynb"
BASE = _git("rev-parse", TASK_COMMITS[0] + "^").strip()
REV = _git("rev-parse", os.environ.get("Q08_REV") or NB_COMMITS[-1]).strip()
# Спека — последняя версия из коммитов «Q08:», а не состояние REV: на BASE файла спеки ещё нет.
SPEC_REV = [c for c in TASK_COMMITS if SPEC in _files_of(c)][-1]


def _nb(rev, path):
    return json.loads(_git_bytes("show", f"{rev}:{path}").decode("utf-8"))


def _cid(c):
    return c.get("metadata", {}).get("id") or c.get("id")


def _src(c):
    s = c.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def _j(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _cells(rev, path):
    return _nb(rev, path)["cells"]


def _by_id(cells):
    return {_cid(c): c for c in cells}


def _spec(rev=SPEC_REV):
    return _git_bytes("show", f"{rev}:{SPEC}").decode("utf-8")


def _spec_code_after(marker):
    """Первый блок ```python после строки со marker в спеке; отступ в 3 пробела (пункт списка) снимается."""
    lines = _spec().splitlines()
    i = next(k for k, ln in enumerate(lines) if marker in ln)
    j = next(k for k in range(i, len(lines)) if lines[k].strip().startswith("```python"))
    out = []
    for ln in lines[j + 1:]:
        if ln.strip() == "```":
            break
        out.append(ln[3:] if ln.startswith("   ") else ln)
    return "\n".join(out)


def _extract_tree(rev, subdir, dest):
    """Распаковывает состояние папки из коммита rev (git archive) в dest; рабочее дерево не трогает."""
    data = _git_bytes("archive", "--format=tar", rev, subdir)
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(data)) as tf:
        tf.extractall(dest, filter="data")
    return dest / subdir


def _class_segment(src, name):
    tree = ast.parse(src)
    nodes = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == name]
    assert len(nodes) == 1, f"класс {name}: найдено {len(nodes)}"
    return ast.get_source_segment(src, nodes[0])


def _func(src, name):
    nodes = [n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == name]
    assert len(nodes) == 1, f"функция {name}: найдено {len(nodes)}"
    return nodes[0]


def _signature(fn):
    """Каноническое представление сигнатуры: имена, виды, аннотации и значения по умолчанию через ast.unparse."""
    a = fn.args

    def ann(x):
        return ast.unparse(x.annotation) if x.annotation is not None else None

    out = []
    pos = a.posonlyargs + a.args
    defaults = [None] * (len(pos) - len(a.defaults)) + list(a.defaults)
    for i, (arg, d) in enumerate(zip(pos, defaults)):
        kind = "posonly" if i < len(a.posonlyargs) else "pos"
        out.append((kind, arg.arg, ann(arg), ast.unparse(d) if d is not None else None))
    if a.vararg is not None:
        out.append(("vararg", a.vararg.arg, ann(a.vararg), None))
    for arg, d in zip(a.kwonlyargs, a.kw_defaults):
        out.append(("kwonly", arg.arg, ann(arg), ast.unparse(d) if d is not None else None))
    if a.kwarg is not None:
        out.append(("kwarg", a.kwarg.arg, ann(a.kwarg), None))
    return out, (ast.unparse(fn.returns) if fn.returns is not None else None)


def _norm_outputs(outputs):
    """Выводы ячейки как последовательность: соседние stream склеиваются (разбиение на куски не важно);
    text/plain из execute_result/display_data; картинки (image/*) не сравниваются — их text/plain это repr фигуры.
    Решение формана по INV-4(б): repr виджета ipywidgets без менеджера (text/plain, начинается с «interactive(»)
    — артефакт окружения исполнения, как картинки, отбрасывается. Больше ничего не отбрасывается."""
    seq = []
    for o in outputs:
        t = o.get("output_type")
        if t == "stream":
            txt = _j(o.get("text", ""))
            if seq and seq[-1][0] == "stream":
                seq[-1] = ("stream", seq[-1][1] + txt)
            else:
                seq.append(("stream", txt))
        elif t in ("execute_result", "display_data"):
            data = o.get("data", {})
            if any(k.startswith("image/") for k in data):
                continue
            if "text/plain" in data:
                txt = _j(data["text/plain"])
                if not txt.startswith("interactive("):
                    seq.append(("text", txt))
        elif t == "error":
            seq.append(("error", o.get("ename", "")))
    return seq


def _code_ids(cells):
    return [_cid(c) for c in cells if c["cell_type"] == "code"]


# ---------------------------------------------------------------- INV-1: П7 cuped ≡ 05 cuped
def test_inv_1_a_single_effectresult_cell_between_039_and_040():
    """INV-1(а): в П7 ровно одна ячейка с `class EffectResult` — `q08-effectresult`; она стоит сразу после
    cell-039 и перед cell-040; сегмент класса (ast.get_source_segment) равен сегменту класса из 05 b14-func."""
    cells = _cells(REV, NB7)
    ids = [_cid(c) for c in cells]
    hits = [c for c in cells if c["cell_type"] == "code" and "class EffectResult" in _src(c)]
    assert [_cid(c) for c in hits] == [Q08_CELL], f"ячейки с class EffectResult: {[_cid(c) for c in hits]}"
    assert ids.index(Q08_CELL) == ids.index("cell-039") + 1, "q08-effectresult должна идти сразу после cell-039"
    assert ids.index("cell-040") == ids.index(Q08_CELL) + 1, "cell-040 должна идти сразу после q08-effectresult"
    p7_seg = _class_segment(_src(hits[0]), "EffectResult")
    cell05 = _by_id(_cells(REV, L05))["b14-func"]
    seg05 = _class_segment(_src(cell05), "EffectResult")
    assert p7_seg == seg05, "класс EffectResult в П7 текстуально не равен классу в 05 b14-func"


def test_inv_1_b_cuped_signature_equals_05():
    """INV-1(б): сигнатура `cuped` в cell-040 и cell-041 (имена, виды аргументов, значения по умолчанию,
    ast.unparse аннотаций) равна сигнатуре `cuped` из 05 b14-func; возврат — `EffectResult`."""
    p7 = _by_id(_cells(REV, NB7))
    sig05 = _signature(_func(_src(_by_id(_cells(REV, L05))["b14-func"]), "cuped"))
    assert sig05[1] == "EffectResult", f"05: возврат {sig05[1]!r}"
    for cid in ("cell-040", "cell-041"):
        sig = _signature(_func(_src(p7[cid]), "cuped"))
        assert sig == sig05, f"{cid}: сигнатура {sig} != 05 {sig05}"


DRIVER_EQUIV = r'''
import json, sys
import numpy as np
import pandas as pd

spec = json.load(open(sys.argv[1], encoding="utf-8"))
ns7, ns5 = {}, {}
exec(spec["p7"], ns7)    # cell-002 П7 + ALPHA + q08-effectresult + cell-041 (решение)
exec(spec["c05"], ns5)   # b14-func из 05
cuped7, cuped5 = ns7["cuped"], ns5["cuped"]
FIELDS = ["method", "estimate", "ci_low", "ci_high", "conf_level", "p_value", "se", "n_control", "n_treatment"]


def make(n_c, n_t, extra_c=0, shuffle=False, seed=0):
    rng = np.random.default_rng(seed)
    n = n_c + n_t + extra_c
    g = np.array(["A"] * n_c + ["B"] * n_t + ["C"] * extra_c)
    z1, z2 = rng.standard_normal(n), rng.standard_normal(n)
    x = np.exp(0.5 + 0.6 * z1)                                    # ковариата: лог-нормальная, коррелирует с Y
    y = np.exp(3.0 + 0.5 * (0.7 * z1 + np.sqrt(1 - 0.49) * z2)) + 25.0 * (g == "B")
    df = pd.DataFrame({"group": g, "revenue": y, "revenue_pre": x})
    if shuffle:
        df = df.sample(frac=1.0, random_state=seed).reset_index(drop=True)
    return df


out = []
for df in (make(500, 600), make(500, 600, extra_c=200, shuffle=True)):
    for cl in (0.95, 0.9):
        a = cuped7(df, "group", "revenue", "revenue_pre", control="A", treatment="B", conf_level=cl)
        b = cuped5(df, "group", "revenue", "revenue_pre", control="A", treatment="B", conf_level=cl)
        rec = {"cls7": type(a).__name__, "cls5": type(b).__name__}
        for side, r in (("p7", a), ("c05", b)):
            d = {f: getattr(r, f) for f in FIELDS}
            d["details"] = {k: float(v) for k, v in r.details.items()}
            rec[side] = d
        out.append(rec)
json.dump(out, sys.stdout)
'''


def test_inv_1_c_executes_and_matches_05_numerically(tmp_path):
    """INV-1(в): в отдельном процессе (python -I) исполняются cell-002 П7, q08-effectresult и cell-041 (ALPHA = 0.05
    до cell-041) и `cuped` из 05 b14-func. Два синтетических DataFrame (seed 0; n = 500/600; вторая — с группой C
    и перемешанными строками), conf_level ∈ {0.95, 0.9}. estimate, ci_low, ci_high, p_value, se и details — rel 1e-9
    (abs 1e-12 для значений около нуля); n_control, n_treatment, method, conf_level — точно."""
    py = pinned_python()  # закреплённое окружение ADR 0028: venv .venv-tests либо интерпретатор процесса с теми же пинами
    p7 = _by_id(_cells(REV, NB7))
    assert Q08_CELL in _code_ids(_cells(REV, NB7)), "нет ячейки q08-effectresult"
    q08 = _by_id(_cells(REV, NB7))[Q08_CELL]
    spec = {
        "p7": "\n".join(["ALPHA = 0.05", _src(p7["cell-002"]), _src(q08), _src(p7["cell-041"])]),
        "c05": _src(_by_id(_cells(REV, L05))["b14-func"]),
    }
    (tmp_path / "spec.json").write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "driver.py").write_text(DRIVER_EQUIV, encoding="utf-8")
    r = subprocess.run([str(py), "-I", str(tmp_path / "driver.py"), str(tmp_path / "spec.json")],
                       cwd=str(tmp_path), capture_output=True, encoding="utf-8", timeout=600)
    assert r.returncode == 0, f"код {r.returncode}\nstderr: {r.stderr[-3000:]}"
    rows = json.loads(r.stdout)
    assert len(rows) == 4
    for i, rec in enumerate(rows):
        assert rec["cls7"] == "EffectResult" and rec["cls5"] == "EffectResult", rec
        a, b = rec["p7"], rec["c05"]
        for f in ("method", "n_control", "n_treatment", "conf_level"):
            assert a[f] == b[f], f"сценарий {i}: {f}: П7 {a[f]!r} != 05 {b[f]!r}"
        for f in ("estimate", "ci_low", "ci_high", "p_value", "se"):
            assert math.isclose(a[f], b[f], rel_tol=1e-9, abs_tol=1e-12), f"сценарий {i}: {f}: {a[f]} != {b[f]}"
        assert set(a["details"]) == set(b["details"]), f"сценарий {i}: ключи details"
        for k in a["details"]:
            assert math.isclose(a["details"][k], b["details"][k], rel_tol=1e-9, abs_tol=1e-12), \
                f"сценарий {i}: details[{k}]: {a['details'][k]} != {b['details'][k]}"


def test_inv_1_d_no_theta_identifier_in_solution():
    """INV-1(г): в cell-041 нет идентификатора `theta` (ни как имени, ни как атрибута, ни в тексте кода)."""
    src = _src(_by_id(_cells(REV, NB7))["cell-041"])
    names = set()
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.Name):
            names.add(node.id)
        elif isinstance(node, ast.arg):
            names.add(node.arg)
        elif isinstance(node, ast.Attribute):
            names.add(node.attr)
        elif isinstance(node, ast.FunctionDef):
            names.add(node.name)
    assert "theta" not in names, "идентификатор theta в cell-041"
    assert not re.search(r"\btheta\b", src), "слово theta в тексте cell-041"


# ---------------------------------------------------------------- INV-2: самодостаточность b11-func
ALLOWED_PREFIX_NODES = (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.Assign)

B11_TEST = r'''
rng = np.random.default_rng(0)
n_users, n_days = 3000, 70
start = pd.Timestamp("2026-01-05")
lam = rng.gamma(0.5, 0.2, n_users)                       # визитов в день
p = rng.beta(1, 9, n_users)                              # вероятность заказа за визит
V = rng.poisson(np.repeat(lam[:, None], n_days, axis=1))
O = rng.binomial(V, p[:, None])
R = O * rng.lognormal(np.log(1500), 0.5, size=V.shape)
u, d = np.nonzero(V)
log = pd.DataFrame({"user_id": u, "date": start + pd.to_timedelta(d, unit="D"), "visits": V[u, d],
                    "orders": O[u, d], "revenue": np.round(R[u, d], 2)})
for m in ("conversion", "arpu", "check"):
    plan = plan_by_weeks(log, m, 0.05)
    assert list(plan.index) == [1, 2, 3, 4, 5, 6], (m, list(plan.index))
plan_c = plan_by_weeks(log, "arpu", 0.05, cuped=True)
assert list(plan_c.index) == [1, 2, 3, 4, 5, 6], list(plan_c.index)
res = required_weeks(log, "arpu", 0.10)
assert res is None or (isinstance(res, int) and not isinstance(res, bool)), repr(res)
print("INV2_OK", res)
'''


def _b11_prefix_source():
    src = _src(_by_id(_cells(REV, NB06))["b11-func"])
    nodes = []
    for node in ast.parse(src).body:
        if not isinstance(node, ALLOWED_PREFIX_NODES):
            break
        nodes.append(node)
    return src, nodes, "\n\n".join(ast.get_source_segment(src, n) for n in nodes)


def test_inv_2_b11_func_prefix_runs_in_clean_process(tmp_path):
    """INV-2(а): узлы верхнего уровня `b11-func` до первого не-Import/ImportFrom/FunctionDef/Assign исполняются в
    `python -I` на синтетическом логе (70 дней, 3000 пользователей, seed 0). plan_by_weeks для conversion/arpu/check,
    plan_by_weeks(…, cuped=True) и required_weeks(…, 0.10): код 0, индекс плана [1…6], результат int или None."""
    py = pinned_python()
    _, nodes, prefix = _b11_prefix_source()
    assert len(nodes) >= 3, f"prefix слишком короткий: {len(nodes)} узлов"
    script = tmp_path / "b11_clean.py"
    script.write_text(prefix + "\n\n" + B11_TEST, encoding="utf-8")
    r = subprocess.run([str(py), "-I", str(script)], cwd=str(tmp_path), capture_output=True,
                       encoding="utf-8", timeout=600)
    assert r.returncode == 0 and "INV2_OK" in r.stdout, \
        f"код {r.returncode}\nstdout: {r.stdout[-1000:]}\nstderr: {r.stderr[-3000:]}"


def test_inv_2_user_table_segment_equals_b11_gen():
    """INV-2(б): сегмент `user_table` в b11-func (ast.get_source_segment) равен сегменту в b11-gen."""
    by = _by_id(_cells(REV, NB06))
    seg_func = ast.get_source_segment(_src(by["b11-func"]), _func(_src(by["b11-func"]), "user_table"))
    seg_gen = ast.get_source_segment(_src(by["b11-gen"]), _func(_src(by["b11-gen"]), "user_table"))
    assert seg_func == seg_gen, "user_table в b11-func не равен user_table в b11-gen"


# ---------------------------------------------------------------- INV-3: задание 3 П7 отвергает константу
STUB = "def aa_false_positive_rate(df, col, n_iter=2000, alpha=ALPHA, seed=0): return 0.05"
RATE_PRINT = ('print("RATE_HALF", aa_false_positive_rate(users.iloc[:2000], "revenue_pre", n_iter=400, '
              'alpha=0.5, seed=1))')


def _task3_script(rev, solution_src, extra=""):
    """Склейка code-ячеек П7 до cell-025 (не включая), решение (или заглушка), cell-027 — по образцу
    test_B07a::_run_task1_check (без строк с % и !)."""
    cells = _cells(rev, NB7)
    ids = [_cid(c) for c in cells]
    parts = []
    for c in cells[:ids.index("cell-025")]:
        if c["cell_type"] != "code":
            continue
        parts += [ln for ln in _src(c).splitlines() if not ln.startswith(("%", "!"))]
        parts.append("")
    parts.append(solution_src)
    parts.append(_src(_by_id(cells)["cell-027"]))
    if extra:
        parts.append(extra)
    return "\n".join(parts) + "\n"


def _run_task3(tmp_path, rev, solution_src, name, extra=""):
    p7 = _extract_tree(rev, P7_DIR, tmp_path / f"p7_{name}")
    script = tmp_path / f"task3_{name}.py"
    script.write_text(_task3_script(rev, solution_src, extra), encoding="utf-8")
    env = dict(os.environ, MPLBACKEND="Agg")
    return subprocess.run([str(pinned_python()), str(script)], cwd=str(p7), env=env, capture_output=True,
                          encoding="utf-8", timeout=600)


@pytest.fixture(scope="module")
def task3_reference(tmp_path_factory):
    py = pinned_python()
    ref_src = _src(_by_id(_cells(REV, NB7))["cell-026"])
    print(f"\nзакреплённый интерпретатор: {py}")
    return _run_task3(tmp_path_factory.mktemp("t3ref"), REV, ref_src, "ref", extra=RATE_PRINT)


def test_inv_3_reference_solution_passes(task3_reference):
    """INV-3(а): эталон из cell-026 (подставлен вместо решения) — склейка cell-025…cell-027 даёт код 0."""
    r = task3_reference
    assert r.returncode == 0, f"код {r.returncode}\nstderr: {r.stderr[-3000:]}"


def test_inv_3_constant_stub_rejected(tmp_path):
    """INV-3(б): `def aa_false_positive_rate(df, col, n_iter=2000, alpha=ALPHA, seed=0): return 0.05` даёт код ≠ 0
    и AssertionError в stderr (проверка при alpha = 0.5 из cell-027)."""
    assert Path(sys.executable).exists() and pinned_python().is_file()
    r = _run_task3(tmp_path, REV, STUB, "stub")
    assert r.returncode != 0, "заглушка return 0.05 прошла проверку задания 3"
    assert "AssertionError" in r.stderr, f"нет AssertionError в stderr: {r.stderr[-1500:]}"


# ---------------------------------------------------------------- INV-4: исполнение П7 и 06 (slow)
CHILD_EXEC = r"""
import json, sys
import nbformat
sys.path.insert(0, sys.argv[4])
from exec_helpers import execute_notebook
raw = json.load(open(sys.argv[1], encoding="utf-8"))
for c in raw["cells"]:  # nbclient ждёт source строкой; на диск не пишется
    if isinstance(c.get("source"), list):
        c["source"] = "".join(c["source"])
nb = nbformat.from_dict(raw)
nb = execute_notebook(nb, cwd=sys.argv[2], backend="Agg", cell_timeout=900, allow_errors=True)
out = [{"id": (c.get("metadata", {}).get("id") or c.get("id")), "outputs": c.get("outputs", [])}
       for c in nb.cells if c.cell_type == "code"]
json.dump(out, open(sys.argv[3], "w", encoding="utf-8"), ensure_ascii=False, default=str)
print("EXEC_DONE")
"""


def _execute_nb(rev, subdir, path, root):
    py = pinned_python()
    d = _extract_tree(rev, subdir, root / "nb")
    nb_file = root / "nb" / path
    out_json = root / "outputs.json"
    env = dict(os.environ, MPLBACKEND="Agg")
    env["PATH"] = os.path.dirname(str(py)) + os.pathsep + env.get("PATH", "")  # ядро python3 — из того же окружения
    r = subprocess.run([str(py), "-c", CHILD_EXEC, str(nb_file), str(d), str(out_json),
                        str(Path(__file__).resolve().parent)], cwd=str(d),
                       env=env, capture_output=True, encoding="utf-8", timeout=1800)
    res = {"rc": r.returncode, "stderr": r.stderr[-3000:], "stdout": r.stdout[-500:], "run": None}
    if r.returncode == 0 and out_json.exists():
        res["run"] = {row["id"]: row["outputs"] for row in json.loads(out_json.read_text(encoding="utf-8"))}
    return res


@pytest.fixture(scope="module")
def p7_run(tmp_path_factory):
    return _execute_nb(REV, P7_DIR, NB7, tmp_path_factory.mktemp("p7run"))


@pytest.fixture(scope="module")
def nb06_run(tmp_path_factory):
    return _execute_nb(REV, DIR06, NB06, tmp_path_factory.mktemp("nb06run"))


def _errors(run):
    return [cid for cid, outs in run.items() for o in outs if o.get("output_type") == "error"]


def _mismatch_cells(run, saved):
    """Ячейки, у которых нормализованный вывод прогона (run: id -> outputs) не равен сохранённому (saved: id -> cell)."""
    return [cid for cid, outs in run.items()
            if _norm_outputs(outs) != _norm_outputs(saved[cid].get("outputs", []))]


def _later_commit(task, path):  # Q17 ревизия 2
    """Последний коммит, достижимый из LATER_FROM, с темой «<task>:» (фильтр по %s), меняющий path; None, если нет."""
    for ln in _git("log", LATER_FROM, "--format=%H%x09%s", "--", path).splitlines():  # Q17 ревизия 2
        h, subj = ln.split("\t", 1)  # Q17 ревизия 2
        if subj.startswith(f"{task}:"):  # Q17 ревизия 2
            return h  # Q17 ревизия 2
    return None  # Q17 ревизия 2


def _is_ancestor(a, b):  # Q17 ревизия 2
    return subprocess.run(["git", "merge-base", "--is-ancestor", a, b], cwd=str(ROOT),  # Q17 ревизия 2
                          stdin=subprocess.DEVNULL, capture_output=True).returncode == 0  # Q17 ревизия 2


def _saved_effective(rev, path):  # Q17 ревизия 2
    """Ячейки rev по id; для записей LATER_EDITS с этим path — версия поздней правки, если rev — её предок."""
    saved = _by_id(_cells(rev, path))  # Q17 ревизия 2
    for (p, cid), task in LATER_EDITS.items():  # Q17 ревизия 2
        later = _later_commit(task, path) if p == path else None  # Q17 ревизия 2
        if later is not None and _is_ancestor(rev, later):  # Q17 ревизия 2
            saved[cid] = _by_id(_cells(later, path))[cid]  # Q17 ревизия 2
    return saved  # Q17 ревизия 2


def _compare_run_to_saved(run, rev, path):
    return _mismatch_cells(run, _saved_effective(rev, path))  # Q17 ревизия 2: была _by_id(_cells(rev, path))


def test_inv_4_06_later_edits_keep_source():  # Q17 ревизия 2
    """Q17 ревизия 2 (защита): для каждой записи LATER_EDITS, если поздняя версия применена, ячейка поздней версии
    без ключа outputs равна ячейке REV без outputs (source, metadata, id, execution_count, cell_type)."""
    for (path, cid), task in LATER_EDITS.items():
        later = _later_commit(task, path)
        if later is None or not _is_ancestor(REV, later):
            continue
        strip = lambda c: {k: v for k, v in c.items() if k != "outputs"}  # noqa: E731
        late_cell = _by_id(_cells(later, path))[cid]
        rev_cell = _by_id(_cells(REV, path))[cid]
        assert strip(late_cell) == strip(rev_cell), f"{cid}: поздняя правка {task} меняет не только outputs"


def test_inv_4_06_later_edit_applied():  # Q17 ревизия 2
    """Q17 ревизия 2 (запись не мёртвая): коммит поздней правки найден, REV — его предок; прогон с выводом поздней
    версии совпадает с _saved_effective и не совпадает с REV ровно в этой ячейке. При Q08_LATER_FROM=<родитель Q17>
    обязан падать (детектор)."""
    for (path, cid), task in LATER_EDITS.items():
        later = _later_commit(task, path)
        assert later is not None, f"нет коммита «{task}:», меняющего {path}, достижимого из {LATER_FROM}"
        assert _is_ancestor(REV, later), f"REV {REV} — не предок {later}"
        run = {cid: _by_id(_cells(later, path))[cid].get("outputs", [])}
        assert _mismatch_cells(run, _saved_effective(REV, path)) == []
        assert _mismatch_cells(run, _by_id(_cells(REV, path))) == [cid]


@pytest.mark.slow
def test_inv_4_p7_executes_without_errors(p7_run):
    """INV-4(а): П7 (REV) исполняется nbclient целиком (MPLBACKEND=Agg) без ошибок ячеек."""
    assert p7_run["rc"] == 0 and p7_run["run"] is not None, \
        f"код {p7_run['rc']}\nstdout: {p7_run['stdout']}\nstderr: {p7_run['stderr']}"
    assert not _errors(p7_run["run"]), f"ячейки с ошибкой: {_errors(p7_run['run'])}"


@pytest.mark.slow
def test_inv_4_p7_outputs_equal_saved_rev(p7_run):
    """INV-4(б): для каждой code-ячейки П7 текст stream и text/plain прогона равен сохранённому на REV
    (соседние stream склеиваются; картинки не сравниваются)."""
    assert p7_run["run"] is not None, p7_run["stderr"]
    bad = _compare_run_to_saved(p7_run["run"], REV, NB7)
    assert not bad, f"расхождение вывода с сохранённым REV в ячейках: {bad}"


@pytest.mark.slow
def test_inv_4_p7_cell042_last_lines(p7_run):
    """INV-4(в): последняя строка вывода cell-042 — «разница групп по выручке до теста (B − A): -63.1 ₽, κ = 0.237»,
    вторая — «с CUPED: Δ = 39.4 ₽, 95% ДИ [5.1; 73.7], p = 0.025» (из прогона)."""
    assert p7_run["run"] is not None, p7_run["stderr"]
    text = _norm_outputs(p7_run["run"]["cell-042"])
    lines = "".join(t for kind, t in text if kind == "stream").splitlines()
    assert lines[-1] == "разница групп по выручке до теста (B − A): -63.1 ₽, κ = 0.237", lines[-1]
    assert lines[1] == "с CUPED: Δ = 39.4 ₽, 95% ДИ [5.1; 73.7], p = 0.025", lines[1]


@pytest.mark.slow
def test_inv_4_06_executes_without_errors(nb06_run):
    """INV-4(а): 06 (REV) исполняется nbclient целиком (MPLBACKEND=Agg) без ошибок ячеек."""
    assert nb06_run["rc"] == 0 and nb06_run["run"] is not None, \
        f"код {nb06_run['rc']}\nstdout: {nb06_run['stdout']}\nstderr: {nb06_run['stderr']}"
    assert not _errors(nb06_run["run"]), f"ячейки с ошибкой: {_errors(nb06_run['run'])}"


@pytest.mark.slow
def test_inv_4_06_outputs_equal_saved_rev(nb06_run):
    """INV-4(б) для 06: text/plain и stream каждой code-ячейки прогона равны сохранённым на REV; в том числе
    вывод b11-func (ячейки с картинками не сравниваются)."""
    assert nb06_run["run"] is not None, nb06_run["stderr"]
    bad = _compare_run_to_saved(nb06_run["run"], REV, NB06)
    assert not bad, f"расхождение вывода с сохранённым REV в ячейках: {bad}"


def test_inv_4_saved_outputs_rev_equal_base():
    """INV-4(г): сохранённые выводы code-ячеек П7 и 06 на REV равны BASE (тот же текст stream/text/plain)."""
    for path in (NB7, NB06):
        base = _by_id(_cells(BASE, path))
        rev = _by_id(_cells(REV, path))
        bad = [cid for cid in _code_ids(_cells(REV, path))
               if cid in base and _norm_outputs(rev[cid].get("outputs", [])) !=
               _norm_outputs(base[cid].get("outputs", []))]
        assert not bad, f"{path}: выводы REV ≠ BASE в ячейках {bad}"


@pytest.mark.slow
def test_inv_4_existing_slow_b07a_b11_green():
    """INV-4 (спека): медленные существующие тесты B07a INV-3a/3b и B11 INV-4(a) — зелёные.
    Запускаются отдельным процессом pytest только этих трёх node-id (без рекурсии в корпус)."""
    nodes = [
        "tests/test_B07a.py::test_inv_3a_concatenated_code_cells_run_with_agg_backend",
        "tests/test_B07a.py::test_inv_3b_full_notebook_executes_without_mplbackend",
        "tests/test_B11.py::test_inv_4_a_notebook_executes_and_b11_lines_match_saved",
    ]
    r = subprocess.run([str(pinned_python()), "-m", "pytest", "-p", "no:cacheprovider", "-q", *nodes], cwd=str(ROOT),
                       capture_output=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=3000)
    assert r.returncode == 0, f"код {r.returncode}\n{r.stdout[-3000:]}\n{r.stderr[-1000:]}"


# ---------------------------------------------------------------- INV-5: структура и белый список (охранный)
def test_inv_5_changed_files_within_whitelist():
    """INV-5(а): файлы, изменённые коммитами «Q08:», — ноутбуки П7/06 и учётные файлы (specs/, reports/, docs/,
    tests/, бэклог). hours_canon.py, PLAN.md и любой README.md вне tests/ не меняются (Q-INV-A)."""
    changed = {f for c in TASK_COMMITS for f in _files_of(c)}
    bad = []
    for f in sorted(changed):
        if f in WHITE_NB or f in WHITE_EXACT or f.startswith(WHITE_PREFIX):
            continue
        bad.append(f)
    assert not bad, f"файлы вне белого списка: {bad}"
    forbidden = [f for f in changed if f.endswith("hours_canon.py") or f.endswith("PLAN.md")
                 or (f.endswith("README.md") and not f.startswith("tests/"))]
    assert not forbidden, f"тронуты часы/паспорта: {forbidden}"


def test_inv_5_p7_cell_list_is_base_plus_effectresult():
    """INV-5(б): список id П7 на REV равен списку на BASE; если q08-effectresult есть в REV, она вставлена
    сразу после cell-039 (на BASE, где её нет, список совпадает с BASE)."""
    base_ids = [_cid(c) for c in _cells(BASE, NB7)]
    rev_ids = [_cid(c) for c in _cells(REV, NB7)]
    expected = list(base_ids)
    if Q08_CELL in rev_ids:
        expected.insert(expected.index("cell-039") + 1, Q08_CELL)
    assert rev_ids == expected, "список id П7 отличается от BASE + q08-effectresult после cell-039"


def test_inv_5_p7_other_cells_equal_base_and_changed_keep_outputs():
    """INV-5(б): ячейки П7 вне {cell-027, cell-039, cell-040, cell-041, cell-042, cell-055} равны BASE как dict;
    у изменённых ячеек outputs и metadata равны BASE."""
    base = _by_id(_cells(BASE, NB7))
    rev = _by_id(_cells(REV, NB7))
    other = [cid for cid in base if cid not in CHANGED_P7]
    diff = [cid for cid in other if rev.get(cid) != base[cid]]
    assert not diff, f"ячейки вне списка изменены: {diff}"
    bad = [cid for cid in CHANGED_P7 if cid in base and
           (rev[cid].get("outputs") != base[cid].get("outputs") or rev[cid].get("metadata") != base[cid].get("metadata"))]
    assert not bad, f"у изменённых ячеек изменены outputs/metadata: {bad}"


def test_inv_5_06_only_b11_func_cells_changed():
    """INV-5(в): в 06 список id совпадает с BASE; все ячейки, кроме b11-func-md и b11-func, равны BASE как dict;
    у b11-func равны outputs и metadata."""
    base = _by_id(_cells(BASE, NB06))
    rev_cells = _cells(REV, NB06)
    assert [_cid(c) for c in rev_cells] == list(base), "список id 06 отличается от BASE"
    rev = _by_id(rev_cells)
    diff = [cid for cid in base if cid not in CHANGED_06 and rev[cid] != base[cid]]
    assert not diff, f"ячейки 06 вне списка изменены: {diff}"
    assert rev["b11-func"].get("outputs") == base["b11-func"].get("outputs"), "outputs b11-func изменены"
    assert rev["b11-func"].get("metadata") == base["b11-func"].get("metadata"), "metadata b11-func изменены"


# ---------------------------------------------------------------- тесты сверх спеки (информационные)
def test_info_q08_cell_format():
    """INFO (сверх спеки): ячейка q08-effectresult — code, top-level id, metadata {}, outputs [], execution_count null,
    ключи в порядке соседей."""
    assert Q08_CELL in [_cid(c) for c in _cells(REV, NB7)], "нет ячейки q08-effectresult"
    c = _by_id(_cells(REV, NB7))[Q08_CELL]
    assert c["cell_type"] == "code" and c["id"] == Q08_CELL
    assert c.get("metadata") == {} and c.get("outputs") == [] and c.get("execution_count") is None
    assert list(c) == ["cell_type", "execution_count", "id", "metadata", "outputs", "source"], list(c)


def test_info_cell039_paragraph_replaced_verbatim():
    """INFO (сверх спеки): в cell-039 меняется только последний абзац; текст абзаца — дословно из спеки (п. 4)."""
    line = next(ln for ln in _spec().splitlines() if "> Реализуйте `cuped(df, group_col" in ln)
    want = line.split("> ", 1)[1]
    base_src = _src(_by_id(_cells(BASE, NB7))["cell-039"])
    rev_src = _src(_by_id(_cells(REV, NB7))["cell-039"])
    assert rev_src.rsplit("\n\n", 1)[0] == base_src.rsplit("\n\n", 1)[0], "начало cell-039 изменилось"
    assert rev_src.rsplit("\n\n", 1)[1] == want, "последний абзац не дословно из спеки"


def test_info_cell042_equals_spec_block():
    """INFO (сверх спеки): cell-042 побайтно равна блоку «Проверка» из спеки п. 5."""
    want = _spec_code_after("5. Проверка `cell-042`")
    got = _src(_by_id(_cells(REV, NB7))["cell-042"])
    assert got.rstrip("\n") == want.rstrip("\n"), "cell-042 не равна блоку спеки"


def test_info_cell027_two_lines_added_verbatim():
    """INFO (сверх спеки): к cell-027 добавлены две строки из спеки п. 7; остальное — как в BASE."""
    want = _spec_code_after("7. `cell-027`")
    base_src = _src(_by_id(_cells(BASE, NB7))["cell-027"]).rstrip("\n")
    rev_src = _src(_by_id(_cells(REV, NB7))["cell-027"]).rstrip("\n")
    assert rev_src.replace(want.rstrip("\n"), "").rstrip("\n") == base_src, "cell-027: лишние изменения"
    assert want.rstrip("\n") in rev_src, "две строки из спеки не найдены в cell-027"


def test_info_cell055_only_four_replacements():
    """INFO (сверх спеки): cell-055 — ровно четыре замены атрибутов EffectResult (спека п. 6)."""
    base_src = _src(_by_id(_cells(BASE, NB7))["cell-055"])
    rev_src = _src(_by_id(_cells(REV, NB7))["cell-055"])
    expect = (base_src.replace("adj['diff']", "adj.estimate").replace("adj['lo']", "adj.ci_low")
              .replace("adj['hi']", "adj.ci_high").replace('adj["se"]', "adj.se"))
    assert rev_src == expect, "cell-055 отличается от BASE больше чем четырьмя заменами"


def test_info_welch_diff_unchanged():
    """INFO (сверх спеки): welch_diff в заготовке и решении П7 побайтно как в BASE (спека: не меняется)."""
    def seg(rev):
        out = {}
        for c in _cells(rev, NB7):
            s = _src(c)
            if c["cell_type"] == "code" and re.search(r"^def welch_diff\(", s, re.M):
                out[_cid(c)] = ast.get_source_segment(s, _func(s, "welch_diff"))
        return out
    assert seg(REV) == seg(BASE) and seg(REV), "welch_diff отличается от BASE"


def test_info_no_revenue_cuped_column_read():
    """INFO (сверх спеки): колонка revenue_cuped больше не создаётся и не читается в П7 (спека, раздел Требуемый результат п. 5)."""
    for c in _cells(REV, NB7):
        if c["cell_type"] == "code":
            assert "revenue_cuped" not in _src(c), f"revenue_cuped в {_cid(c)}"


def test_info_06_b11_func_header_and_md_sentence():
    """INFO (сверх спеки): в начале b11-func — импорты, комментарий и копия user_table; остальной текст прежний;
    в b11-func-md — предложение из спеки п. 9 (с нормализацией пробелов: в md оно может переноситься)."""
    by = _by_id(_cells(REV, NB06))
    base_by = _by_id(_cells(BASE, NB06))
    head = _src(by["b11-func"]).splitlines()[:3]
    assert head == ["import numpy as np", "import pandas as pd", "from scipy.stats import norm"], head
    assert _src(by["b11-func"]).endswith(_src(base_by["b11-func"])), "тело b11-func изменилось"
    m = re.search(r"«(Ячейка ниже самодостаточна[^»]*)»", _spec(), re.S)
    assert m, "предложение не найдено в спеке"
    want = re.sub(r"\s+", " ", m.group(1)).strip()
    got = re.sub(r"\s+", " ", _src(by["b11-func-md"]))
    assert want in got, "предложение из спеки не найдено в b11-func-md"
    assert want not in re.sub(r"\s+", " ", _src(base_by["b11-func-md"]))


def test_info_rate_half_reference_close_to_half(task3_reference):
    """INFO (сверх спеки): значение rate_half эталона при alpha = 0.5 (спека: эскалация, если |rate − 0.5| ≥ 0.05)."""
    r = task3_reference
    assert r.returncode == 0, r.stderr[-1000:]
    m = re.search(r"RATE_HALF ([0-9.]+)", r.stdout)
    assert m, r.stdout[-500:]
    rate = float(m.group(1))
    assert abs(rate - 0.5) < 0.05, f"rate_half = {rate}: по спеке — эскалация"


@pytest.mark.slow
def test_info_06_widget_filter_scope(nb06_run):
    """INFO (сверх спеки, диагностика решения формана по INV-4(б)): фильтр виджетов задействован ровно в тех
    ячейках 06, где прогон даёт text/plain «interactive(...)» (gen043, gen056), и не дал расхождений в остальных."""
    assert nb06_run["run"] is not None, nb06_run["stderr"]
    raw_widget = sorted(cid for cid, outs in nb06_run["run"].items()
                        if any(o.get("output_type") in ("execute_result", "display_data")
                               and _j(o.get("data", {}).get("text/plain", "")).startswith("interactive(")
                               for o in outs))
    assert raw_widget == ["gen043", "gen056"], raw_widget
    assert _compare_run_to_saved(nb06_run["run"], REV, NB06) == []


DETECTOR_06_CELLS_SKIP = {"b11-func", "b11-func-md"}


def _mutate_first_alnum(text):
    for i, ch in enumerate(text):
        if ch.isalnum():
            repl = "0" if ch != "0" else "1"
            return text[:i] + repl + text[i + 1:]
    return None


def test_inv_4_06_detector_mutant_saved_output_caught():
    """INV-4(б) детектор (быстрый): прогон = сохранённые выводы 06 на REV, без изменений → расхождений нет;
    мутант — один изменённый символ в stream или text/plain ДРУГОЙ ячейки 06 (не b11-func) → _mismatch_cells
    его ловит и назначает ровно эту ячейку. Фильтр виджетов мутанта не скрывает."""
    saved = _by_id(_cells(REV, NB06))
    run = {_cid(c): c.get("outputs", []) for c in _cells(REV, NB06)
           if c["cell_type"] == "code"}
    assert _mismatch_cells(run, saved) == [], "контроль: без мутации расхождений быть не должно"
    target = None
    for cid, outs in run.items():
        if cid in DETECTOR_06_CELLS_SKIP:
            continue
        for k, o in enumerate(outs):
            if o.get("output_type") == "stream" and _mutate_first_alnum(_j(o.get("text", ""))):
                target = (cid, k, "stream")
                break
            if o.get("output_type") in ("execute_result", "display_data") and "text/plain" in o.get("data", {}) \
                    and not any(x.startswith("image/") for x in o["data"]) \
                    and _mutate_first_alnum(_j(o["data"]["text/plain"])):
                target = (cid, k, "text/plain")
                break
        if target:
            break
    assert target is not None, "нет подходящего вывода для мутанта"
    cid, k, kind = target
    mutated = {c: list(v) for c, v in run.items()}
    o = dict(mutated[cid][k])
    if kind == "stream":
        o["text"] = _mutate_first_alnum(_j(o["text"]))
    else:
        o["data"] = dict(o["data"], **{"text/plain": _mutate_first_alnum(_j(o["data"]["text/plain"]))})
    mutated[cid] = list(mutated[cid])
    mutated[cid][k] = o
    assert _mismatch_cells(mutated, saved) == [cid], f"мутант в {cid} ({kind}) не пойман"
