"""Тесты Q14: `welch_diff` в П7 возвращает `EffectResult` (specs/Q14.md, INV-1…INV-5, ADR 0014 «Q14»).

Конвенции (как в tests/test_Q08.py):
- объект задачи — коммиты с темой «Q14:»; BASE = родитель первого из них; REV = последний коммит «Q14:»,
  меняющий *.ipynb; env Q14_REV переопределяет REV (Q14_REV=<BASE> — детекторы INV-1…INV-3 обязаны падать);
- границы (Q-INV-A/B/D) — union файлов всех коммитов «Q14:»;
- файлы читаются через git show REV:…, ноутбуки — через json.loads; исполнение — из git archive во временной
  папке: рабочее дерево не читается и не меняется;
- интерпретатор для дочерних процессов — тот, которым запущен pytest (sys.executable). Репозиторный
  .venv-tests здесь не используется: его пересоздаёт задача Q05;
- slow: исполнение П7 через nbclient (INV-4). Быстрые INV-1…INV-3, INV-5 — не slow;
- Ожидаемый текст задания 5 (абзац `cell-039`) и блок решения `cell-041` читаются из `git show SPEC_REV:specs/Q14.md`,
  а не копируются сюда.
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
TESTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS_DIR))
from numcheck import NUM_RE, confirm, unconfirmed  # noqa: E402

C1 = "1. Дизайн и анализ экспериментов"
P7_DIR = f"{C1}/П7. Финальный кейс"
NB7 = f"{P7_DIR}/practice.ipynb"
P7_README = f"{P7_DIR}/README.md"
L05 = f"{C1}/05. Методы ускорения AB тестов/lecture.ipynb"
SPEC = "specs/Q14.md"
ADR14 = "docs/decisions/0014-b14-portable-functions.md"
PY = sys.executable
TASK = "Q14:"
Q08_CELL = "q08-effectresult"
# Ячейки П7, которые спека разрешает менять (INV-5). В резервном случае добавляются RESERVE_EXTRA.
CHANGED_CELLS = {"cell-039", "cell-040", "cell-041", "cell-042", "cell-044", "cell-055"}
RESERVE_CELLS = {"cell-042", "cell-044", "cell-055"}
RESERVE_EXTRA = {"cell-043", "cell-045", "cell-056"}
# Белый список файлов для коммитов «Q14:» (Q-INV-B): ноутбук П7, ADR 0014, учётные файлы.
WHITE_EXACT = {NB7, ADR14, SPEC, "tests/test_Q14.py", "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md"}
WHITE_REPORT = re.compile(r"^reports/[^/]*Q14[^/]*$")
FORBIDDEN_FILES = {"tests/hours_canon.py", "PLAN.md", P7_README}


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
assert TASK_COMMITS and NB_COMMITS, "нет коммитов «Q14:» с *.ipynb"
BASE = _git("rev-parse", TASK_COMMITS[0] + "^").strip()
REV = _git("rev-parse", os.environ.get("Q14_REV") or NB_COMMITS[-1]).strip()
# Спека — последняя версия из коммитов «Q14:» (на BASE файла спеки ещё нет).
SPEC_REV = [c for c in TASK_COMMITS if SPEC in _files_of(c)][-1]
CHANGED_FILES = sorted({f for c in TASK_COMMITS for f in _files_of(c)})


def _nb(rev, path):
    return json.loads(_git_bytes("show", f"{rev}:{path}").decode("utf-8"))


def _cells(rev, path):
    return _nb(rev, path)["cells"]


def _cid(c):
    return c.get("metadata", {}).get("id") or c.get("id")


def _j(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _src(c):
    return _j(c.get("source", ""))


def _py(c):
    """Исходник code-ячейки для ast/exec: строки магии IPython (%, !) снимаются."""
    return "\n".join(ln for ln in _src(c).splitlines() if not ln.startswith(("%", "!")))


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


def _spec_paragraph():
    """Абзац задания 5 из спеки: единственная строка цитаты (`> …`), начинающаяся с «Реализуйте и `welch_diff`»."""
    marker = "Реализуйте и `welch_diff(df, col, alpha)`"
    hits = [ln.strip() for ln in _spec().splitlines() if ln.strip().startswith("> ") and marker in ln]
    assert len(hits) == 1, f"цитата нового абзаца в спеке: найдено {len(hits)}"
    return hits[0][2:]


def _extract_tree(rev, subdir, dest):
    """Распаковывает состояние папки из коммита rev (git archive) в dest; рабочее дерево не трогает."""
    data = _git_bytes("archive", "--format=tar", rev, subdir)
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(data)) as tf:
        tf.extractall(dest, filter="data")
    return dest / subdir


def _func(src, name):
    nodes = [n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == name]
    assert len(nodes) == 1, f"функция {name}: найдено {len(nodes)}"
    return nodes[0]


def _signature(fn):
    """Каноническое представление: (имена, виды, аннотации и значения по умолчанию через ast.unparse), возврат."""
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


def _segment(src, fn):
    return ast.get_source_segment(src, fn)


def _norm_outputs(outputs):
    """Выводы как последовательность (как в test_Q08): соседние stream склеиваются; text/plain из
    execute_result/display_data; картинки не сравниваются; repr виджета без менеджера («interactive(») отбрасывается."""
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


def _reserve_case():
    """Резервный случай (спека, «Математическая корректность»): outputs хотя бы одной из cell-042/044/055 на REV
    отличаются от BASE И числа в тексте (source cell-043/045/056) тоже пересчитаны. Одна лишь правка outputs
    резервным случаем не считается: тогда INV-5 (outputs равны BASE) и INV-4(в) (прогон = сохранённому) падают."""
    b, r = _by_id(_cells(BASE, NB7)), _by_id(_cells(REV, NB7))
    outputs_changed = any(b[c].get("outputs") != r[c].get("outputs") for c in RESERVE_CELLS)
    text_changed = any(_src(b[c]) != _src(r[c]) for c in RESERVE_EXTRA)
    return outputs_changed and text_changed


# ---------------------------------------------------------------- INV-1: контракт welch_diff
def test_inv_1_a_welch_diff_returns_effectresult_args_equal_base():
    """INV-1(а): в cell-040 и cell-041 у `def welch_diff` ast.unparse(returns) == "EffectResult"; аргументы
    (имена, виды, аннотации, значения по умолчанию) равны BASE. Дополнительно (спека, «Требуемый результат» 1–2):
    тело cell-040 равно BASE с заменой аннотации; блок welch_diff в cell-041 дословно равен блоку спеки."""
    base, rev = _by_id(_cells(BASE, NB7)), _by_id(_cells(REV, NB7))
    for cid in ("cell-040", "cell-041"):
        src_r, src_b = _src(rev[cid]), _src(base[cid])
        fn_r, fn_b = _func(src_r, "welch_diff"), _func(src_b, "welch_diff")
        assert _signature(fn_r)[1] == "EffectResult", f"{cid}: возврат {_signature(fn_r)[1]!r}"
        assert _signature(fn_r)[0] == _signature(fn_b)[0], f"{cid}: аргументы отличаются от BASE"
    src40_r, src40_b = _src(rev["cell-040"]), _src(base["cell-040"])
    seg40_b = _segment(src40_b, _func(src40_b, "welch_diff"))
    seg40_r = _segment(src40_r, _func(src40_r, "welch_diff"))
    assert seg40_r == seg40_b.replace("-> dict:", "-> EffectResult:", 1), "cell-040: тело или аннотация не как в спеке"
    src41 = _src(rev["cell-041"])
    seg41 = _segment(src41, _func(src41, "welch_diff"))
    spec41 = _spec_code_after("**`cell-041` (решение).**")
    assert seg41.strip() == spec41.strip(), "cell-041: welch_diff не совпадает дословно с блоком спеки"


DRIVER_WELCH = r'''
import json, sys
import numpy as np
import pandas as pd

spec = json.load(open(sys.argv[1], encoding="utf-8"))
ns7 = {"ALPHA": 0.05}                  # ALPHA = 0.05 (значение П7; в cell-002 его нет)
exec(spec["cell002"], ns7)              # импорты и оформление П7
exec(spec["q08"], ns7)                  # class EffectResult (q08-effectresult)
exec(spec["cell041"], ns7)              # решение: cuped и welch_diff
ns5 = {}
exec(spec["b14"], ns5)                  # 05 b14-func: EffectResult, _welch, compare_groups, cuped
welch_diff, compare_groups = ns7["welch_diff"], ns5["compare_groups"]


def make():
    rng = np.random.default_rng(0)
    n_a, n_b = 500, 600
    g = np.array(["A"] * n_a + ["B"] * n_b)
    revenue = np.exp(3.0 + 0.8 * rng.standard_normal(n_a + n_b)) + 25.0 * (g == "B")   # лог-нормальная
    converted = (rng.random(n_a + n_b) < 0.3).astype(int)                             # бинарная, p = 0.3
    return pd.DataFrame({"group": g, "revenue": revenue, "converted": converted})


FIELDS = ["estimate", "ci_low", "ci_high", "p_value", "se", "conf_level"]
df = make()
out = []
for alpha in (0.05, 0.1):
    for col in ("revenue", "converted"):
        a = welch_diff(df, col, alpha)
        b = compare_groups(df, "group", col, "A", "B", method="welch", conf_level=1 - alpha)
        rec = {"alpha": alpha, "col": col,
               "mean_A": float(df.loc[df["group"] == "A", col].mean()),
               "welch": {f: float(getattr(a, f)) for f in FIELDS},
               "c05": {f: float(getattr(b, f)) for f in FIELDS}}
        rec["welch"].update(method=a.method, n_control=a.n_control, n_treatment=a.n_treatment,
                            df=float(a.details["df"]), mean_control=float(a.details["mean_control"]))
        rec["c05"].update(method=b.method, n_control=b.n_control, n_treatment=b.n_treatment,
                          df=float(b.details["df"]))
        out.append(rec)
json.dump(out, sys.stdout)
'''


def test_inv_1_b_welch_diff_equals_05_compare_groups_welch(tmp_path):
    """INV-1(б): отдельный процесс (`-I`) исполняет ALPHA = 0.05, cell-002, q08-effectresult, cell-041 П7 и
    b14-func из 05. Синтетика: seed 0, A/B = 500/600, лог-нормальная метрика и бинарная (p = 0.3); alpha ∈ {0.05, 0.1}.
    welch_diff(df, col, alpha) и compare_groups(…, method='welch', conf_level=1 − alpha): estimate, ci_low, ci_high,
    p_value, se, details['df'] — rel 1e-9; method, n_control, n_treatment — точно; conf_level — abs 1e-12;
    details['mean_control'] — среднее A, rel 1e-12."""
    rev = _by_id(_cells(REV, NB7))
    rev05 = _by_id(_cells(REV, L05))
    spec = {"cell002": _src(rev["cell-002"]), "q08": _src(rev[Q08_CELL]), "cell041": _src(rev["cell-041"]),
            "b14": _src(rev05["b14-func"])}
    spec_file = tmp_path / "spec.json"
    spec_file.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    script = tmp_path / "driver_welch.py"
    script.write_text(DRIVER_WELCH, encoding="utf-8")
    env = dict(os.environ, MPLBACKEND="Agg")
    r = subprocess.run([PY, "-I", str(script), str(spec_file)], cwd=str(tmp_path), env=env,
                       capture_output=True, encoding="utf-8", timeout=600, stdin=subprocess.DEVNULL)
    assert r.returncode == 0, f"код {r.returncode}\nstderr: {r.stderr[-3000:]}"
    cases = json.loads(r.stdout)
    assert len(cases) == 4
    for case in cases:
        tag = f"alpha={case['alpha']}, col={case['col']}"
        w, c = case["welch"], case["c05"]
        assert w["method"] == "welch" and c["method"] == "welch", f"{tag}: method {w['method']!r} / {c['method']!r}"
        assert w["n_control"] == c["n_control"] and w["n_treatment"] == c["n_treatment"], f"{tag}: n различаются"
        assert abs(w["conf_level"] - c["conf_level"]) <= 1e-12, f"{tag}: conf_level {w['conf_level']} != {c['conf_level']}"
        for f in ("estimate", "ci_low", "ci_high", "p_value", "se", "df"):
            assert math.isclose(w[f], c[f], rel_tol=1e-9), f"{tag}: {f} welch={w[f]!r} compare_groups={c[f]!r}"
        assert math.isclose(w["mean_control"], case["mean_A"], rel_tol=1e-12), (
            f"{tag}: mean_control {w['mean_control']!r} != среднее A {case['mean_A']!r}")


# ---------------------------------------------------------------- INV-2: потребители согласованы
def test_inv_2_a_no_subscript_of_plain_conv_and_no_mean_a_in_code_cells():
    """INV-2(а): ни в одной code-ячейке П7 (REV) нет ast.Subscript, у которого value — Name из {plain, conv};
    подстроки «mean_a» в code-ячейках нет."""
    cells = _cells(REV, NB7)
    bad_sub, bad_key = [], []
    for c in cells:
        if c["cell_type"] != "code":
            continue
        if "mean_a" in _src(c):
            bad_key.append(_cid(c))
        for node in ast.walk(ast.parse(_py(c))):
            if (isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
                    and node.value.id in {"plain", "conv"}):
                bad_sub.append((_cid(c), node.lineno))
    assert not bad_sub, f"обращение по ключу к результату welch_diff: {bad_sub}"
    assert not bad_key, f"подстрока mean_a в code-ячейках: {bad_key}"


def test_inv_2_b_assert_isinstance_in_cell042_before_first_print():
    """INV-2(б): в cell-042 (REV) есть assert с isinstance(plain, EffectResult), он стоит до первого print.
    Спека, «Требуемый результат» 4: строка assert — сразу после `plain = welch_diff(users, "revenue")`."""
    c = _by_id(_cells(REV, NB7))["cell-042"]
    tree = ast.parse(_py(c))
    asserts = [n for n in ast.walk(tree) if isinstance(n, ast.Assert)
               and "isinstance(plain, EffectResult)" in ast.unparse(n.test)]
    prints = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "id", None) == "print"]
    assert asserts, "в cell-042 нет assert с isinstance(plain, EffectResult)"
    assert prints, "в cell-042 нет print"
    assert min(a.lineno for a in asserts) < min(p.lineno for p in prints), "assert стоит не до первого print"
    lines = _py(c).splitlines()
    i = lines.index('plain = welch_diff(users, "revenue")')
    assert lines[i + 1] == ('assert isinstance(plain, EffectResult) and plain.method == "welch", '
                            '"welch_diff должна вернуть EffectResult"'), f"строка после вызова: {lines[i + 1]!r}"


def _p7_concat_until_042(solution041):
    """Склейка code-ячеек П7 от начала до cell-042 включительно; cell-041 заменяется строкой `solution041`."""
    cells = _cells(REV, NB7)
    ids = [_cid(c) for c in cells]
    parts = []
    for c in cells[: ids.index("cell-042") + 1]:
        if c["cell_type"] != "code":
            continue
        parts.append(solution041 if _cid(c) == "cell-041" else _py(c))
    return "\n\n".join(parts) + "\n"


def _run_concat(tmp_path, name, code):
    p7 = _extract_tree(REV, P7_DIR, tmp_path / f"p7_{name}")
    script = tmp_path / f"concat_{name}.py"
    script.write_text(code, encoding="utf-8")
    env = dict(os.environ, MPLBACKEND="Agg")
    return subprocess.run([PY, str(script)], cwd=str(p7), env=env, capture_output=True, encoding="utf-8",
                          timeout=600, stdin=subprocess.DEVNULL)


def test_inv_2_c_concat_with_base_welch_rejected_with_message_and_rev_accepted(tmp_path):
    """INV-2(в): склейка code-ячеек П7 до cell-042 включительно (как test_B07a::_run_task1_check, MPLBACKEND=Agg,
    в копии папки П7), где welch_diff в cell-041 заменён версией BASE (словарь), даёт код ≠ 0 и
    «welch_diff должна вернуть EffectResult» в stderr. Та же склейка с эталоном REV даёт код 0."""
    rev41 = _src(_by_id(_cells(REV, NB7))["cell-041"])
    base41 = _src(_by_id(_cells(BASE, NB7))["cell-041"])
    seg_rev = _segment(rev41, _func(rev41, "welch_diff"))
    seg_base = _segment(base41, _func(base41, "welch_diff"))
    assert seg_rev in rev41
    mutant = _p7_concat_until_042(rev41.replace(seg_rev, seg_base, 1))
    r_mut = _run_concat(tmp_path, "base_welch", mutant)
    assert r_mut.returncode != 0, "версия welch_diff BASE (словарь) прошла проверку cell-042"
    assert "welch_diff должна вернуть EffectResult" in r_mut.stderr, f"нет сообщения:\n{r_mut.stderr[-1500:]}"
    r_ref = _run_concat(tmp_path, "ref", _p7_concat_until_042(rev41))
    assert r_ref.returncode == 0, f"эталон REV не прошёл склейку до cell-042:\n{r_ref.stderr[-2000:]}"


# ---------------------------------------------------------------- INV-3: текст задания 5
def test_inv_3_task5_paragraph_verbatim_and_no_decimal_numbers():
    """INV-3: в cell-039 (REV) есть абзац из спеки дословно; в cell-039 нет «словарь с Δ» и «нормальное приближение»;
    в абзаце нет слов «словарь» и «нормальн…» (критерий приёмки 3), NUM_RE не находит десятичных чисел и процентов."""
    text = _src(_by_id(_cells(REV, NB7))["cell-039"])
    para = _spec_paragraph()
    assert para in text, "абзац задания 5 в cell-039 не совпадает дословно с абзацем спеки"
    low = text.lower()  # регистр не важен: «Нормальное приближение» — та же формулировка
    assert "словарь с δ" not in low, "cell-039: осталась формулировка «словарь с Δ»"
    assert "нормальное приближение" not in low, "cell-039: осталась формулировка «нормальное приближение»"
    assert "словарь" not in para and "нормальн" not in para, "абзац: слова «словарь» или «нормальн…»"
    assert "%" not in para, "абзац содержит процент"
    decimals = [m.group(0) for m in NUM_RE.finditer(para) if "." in m.group(0) or "," in m.group(0)]
    assert not decimals, f"десятичные числа в абзаце: {decimals}"


# ---------------------------------------------------------------- INV-4: выводы и числа (slow)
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


def _execute_p7(rev, root):
    """Исполняет П7 из коммита rev в том же интерпретаторе (nbclient, MPLBACKEND=Agg), без записи в ROOT."""
    d = _extract_tree(rev, P7_DIR, root / "nb")
    nb_file = root / "nb" / NB7
    out_json = root / "outputs.json"
    env = dict(os.environ, MPLBACKEND="Agg")
    env["PATH"] = os.path.dirname(PY) + os.pathsep + env.get("PATH", "")
    r = subprocess.run([PY, "-c", CHILD_EXEC, str(nb_file), str(d), str(out_json), str(TESTS_DIR)],
                       cwd=str(d), env=env, capture_output=True, encoding="utf-8", timeout=1800,
                       stdin=subprocess.DEVNULL)
    res = {"rc": r.returncode, "stderr": r.stderr[-3000:], "stdout": r.stdout[-500:], "run": None}
    if r.returncode == 0 and out_json.exists():
        res["run"] = {row["id"]: row["outputs"] for row in json.loads(out_json.read_text(encoding="utf-8"))}
    return res


@pytest.fixture(scope="module")
def p7_base(tmp_path_factory):
    return _execute_p7(BASE, tmp_path_factory.mktemp("p7base"))


@pytest.fixture(scope="module")
def p7_rev(tmp_path_factory):
    return _execute_p7(REV, tmp_path_factory.mktemp("p7rev"))


def _errors(run):
    return [cid for cid, outs in run.items() for o in outs if o.get("output_type") == "error"]


@pytest.mark.slow
def test_inv_4_a_p7_base_and_rev_execute_without_errors(p7_base, p7_rev):
    """INV-4(а): П7 на BASE и на REV исполняется nbclient целиком в одном интерпретаторе без ошибок ячеек."""
    for name, res in (("BASE", p7_base), ("REV", p7_rev)):
        assert res["rc"] == 0 and res["run"] is not None, \
            f"{name}: код {res['rc']}\nstdout: {res['stdout']}\nstderr: {res['stderr']}"
        assert not _errors(res["run"]), f"{name}: ячейки с ошибкой: {_errors(res['run'])}"


@pytest.mark.slow
def test_inv_4_b_rev_run_equals_base_run_per_code_cell(p7_base, p7_rev):
    """INV-4(б): для каждой code-ячейки нормализованный вывод прогона REV равен прогону BASE. Исключение —
    cell-042, cell-044, cell-055 и только в резервном случае (сохранённые outputs этих ячеек отличаются)."""
    assert p7_base["run"] is not None and p7_rev["run"] is not None, "нет прогона"
    skip = RESERVE_CELLS if _reserve_case() else set()
    bad = [cid for cid in p7_rev["run"]
           if cid not in skip and _norm_outputs(p7_rev["run"][cid]) != _norm_outputs(p7_base["run"][cid])]
    assert not bad, f"прогон REV расходится с прогоном BASE в ячейках: {bad}"


@pytest.mark.slow
def test_inv_4_c_rev_run_cells_042_044_055_equal_saved_rev(p7_rev):
    """INV-4(в): для cell-042, cell-044, cell-055 прогон REV равен сохранённому выводу на REV (эти ячейки считаются
    по CSV без ГСЧ, поэтому от версии numpy не зависят)."""
    assert p7_rev["run"] is not None, p7_rev["stderr"]
    saved = _by_id(_cells(REV, NB7))
    bad = [cid for cid in sorted(RESERVE_CELLS)
           if _norm_outputs(p7_rev["run"][cid]) != _norm_outputs(saved[cid].get("outputs", []))]
    assert not bad, f"прогон REV расходится с сохранённым REV в ячейках: {bad}"


def test_inv_4_d_numbers_in_text_confirmed_by_outputs():
    """INV-4(г), статическая часть Q-INV-C (без исполнения): токены cell-043 подтверждены выводом cell-042 на REV,
    токены cell-045 — выводом cell-044 на REV; множество непроверенных токенов cell-056 относительно cell-055
    на REV — подмножество того же множества на BASE."""
    rev = _by_id(_cells(REV, NB7))
    base = _by_id(_cells(BASE, NB7))
    # Токен должен стоять в тексте ячейки (NUM_RE) и подтверждаться выводом; иначе правка числа в тексте
    # «уходила» бы мимо проверки.
    text43 = {m.group(0) for m in NUM_RE.finditer(_src(rev["cell-043"]))}
    text45 = {m.group(0) for m in NUM_RE.finditer(_src(rev["cell-045"]))}
    for tok in ("24.4", "-20.6", "69.5", "0.288", "2.8"):
        assert tok in text43, f"cell-043: нет токена {tok} в тексте"
        assert confirm(tok, [rev["cell-042"]]), f"cell-043: токен {tok} не подтверждён выводом cell-042 (REV)"
    for tok in ("0.04", "-0.83", "0.91"):
        assert tok in text45, f"cell-045: нет токена {tok} в тексте"
        assert confirm(tok, [rev["cell-044"]]), f"cell-045: токен {tok} не подтверждён выводом cell-044 (REV)"

    def unconf(by):
        tokens = [m.group(0) for m in NUM_RE.finditer(_src(by["cell-056"]))]
        return set(unconfirmed(tokens, [by["cell-055"]]))

    u_rev, u_base = unconf(rev), unconf(base)
    assert u_rev <= u_base, f"новые непроверенные токены в cell-056 на REV: {sorted(u_rev - u_base)}"


# ---------------------------------------------------------------- INV-5: границы
def test_inv_5_changed_files_within_whitelist():
    """INV-5 (Q-INV-B): файлы, изменённые коммитами «Q14:», — подмножество белого списка."""
    bad = [f for f in CHANGED_FILES if f not in WHITE_EXACT and not WHITE_REPORT.match(f)]
    assert not bad, f"файлы вне белого списка: {bad}"


def test_inv_5_p7_cell_ids_equal_base():
    """INV-5: список id ячеек П7 на REV равен BASE."""
    ids_b = [_cid(c) for c in _cells(BASE, NB7)]
    ids_r = [_cid(c) for c in _cells(REV, NB7)]
    assert ids_r == ids_b, f"список id отличается: лишние {set(ids_r) - set(ids_b)}, пропавшие {set(ids_b) - set(ids_r)}"


def test_inv_5_cells_outside_changed_list_equal_base_as_dict():
    """INV-5 (Q-INV-A): ячейки вне {cell-039, 040, 041, 042, 044, 055} (в резервном случае плюс 043, 045, 056)
    равны BASE как dict."""
    allowed = CHANGED_CELLS | (RESERVE_EXTRA if _reserve_case() else set())
    b, r = _by_id(_cells(BASE, NB7)), _by_id(_cells(REV, NB7))
    bad = [cid for cid in b if cid not in allowed and b[cid] != r[cid]]
    assert not bad, f"ячейки вне белого списка отличаются от BASE: {bad}"


def test_inv_5_changed_cells_keep_metadata_execution_count_and_outputs():
    """INV-5: у изменённых ячеек все поля, кроме source, равны BASE; у code-ячеек это metadata, execution_count и
    outputs (outputs — вне резервного случая для cell-042/044/055)."""
    reserve = _reserve_case()
    b, r = _by_id(_cells(BASE, NB7)), _by_id(_cells(REV, NB7))
    for cid in sorted(CHANGED_CELLS):
        for key in (set(b[cid]) | set(r[cid])) - {"source"}:
            if key == "outputs" and reserve and cid in RESERVE_CELLS:
                continue
            assert b[cid].get(key) == r[cid].get(key), f"{cid}: поле {key!r} отличается от BASE"


def test_inv_5_q08_effectresult_and_cuped_segment_equal_base():
    """INV-5: ячейка q08-effectresult равна BASE; сегмент `cuped` (ast.get_source_segment) в cell-040 и cell-041
    равен BASE. Строже (спека, «Требуемый результат» 1–2: «cuped … остаются прежними»): весь исходник cell-040 и
    cell-041 вне сегмента welch_diff (включая комментарии и хвосты строк, которых ast-сегмент не видит) равен BASE."""
    b, r = _by_id(_cells(BASE, NB7)), _by_id(_cells(REV, NB7))
    assert b[Q08_CELL] == r[Q08_CELL], "q08-effectresult отличается от BASE"
    for cid in ("cell-040", "cell-041"):
        sb, sr = _src(b[cid]), _src(r[cid])
        assert _segment(sr, _func(sr, "cuped")) == _segment(sb, _func(sb, "cuped")), f"{cid}: cuped изменён"
        seg_b = _segment(sb, _func(sb, "welch_diff"))
        seg_r = _segment(sr, _func(sr, "welch_diff"))
        assert sr.replace(seg_r, "<WELCH>", 1) == sb.replace(seg_b, "<WELCH>", 1), (
            f"{cid}: вне welch_diff исходник отличается от BASE (cuped, комментарии, хвосты строк)")


def test_inv_5_forbidden_files_and_notebooks_untouched():
    """INV-5: tests/hours_canon.py, README П7, PLAN.md не тронуты; ноутбуки, кроме П7, не тронуты (ядро 02, 03, 05,
    07, 12, 15, П1–П4 — в том числе)."""
    touched = set(CHANGED_FILES)
    assert not (touched & FORBIDDEN_FILES), f"тронуты запрещённые файлы: {sorted(touched & FORBIDDEN_FILES)}"
    other_nb = [f for f in touched if f.endswith(".ipynb") and f != NB7]
    assert not other_nb, f"тронуты другие ноутбуки: {other_nb}"
