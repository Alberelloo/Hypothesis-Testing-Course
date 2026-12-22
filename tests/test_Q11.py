"""Тесты Q11 (тестер): сверка чисел по значению (tests/numcheck.py) и перевод T1–T5 на помощник.

Спека specs/Q11.md с ревизией 1 (ревизия действует при расхождении с телом). Инварианты:
INV-1…INV-5, Q-INV-B, INV-6…INV-8 (ревизия 1).

Объекты проверки:
- BASE = родитель первого коммита с темой «Q11:» (по умолчанию 0f9cb1d = c0a8e5e^).
- REV = HEAD (переопределение: env `Q11_REV`, конвенция tests/README.md).
- Код тестов T1–T5 и numcheck читается из git-ревизии (`git show REV:…`), а не из рабочего дерева:
  файлы исполняются через `_load` в отдельном пространстве имён, без записи в sys.modules.
  Поэтому `Q11_REV=<BASE>` даёт честный детектор: на BASE эти тесты обязаны падать.
- INV-5 помечен `slow`: он запускает весь не-slow набор `tests/` (это прогон формана).

Детекторы на BASE (`Q11_REV=0f9cb1d pytest tests/test_Q11.py`): см. отчёт тестера.
"""
import ast
import copy
import json
import os
import re
import subprocess
import sys
import types
from decimal import Decimal
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
C1 = "1. Дизайн и анализ экспериментов"
NB09 = f"{C1}/09. Последовательное тестирование/lecture.ipynb"
PROGRESS = "docs/PROGRESS.md"
TASK = "Q11:"
PLAN_ID = "OlgXEQP1rjhC"
CMP_ID = "qgGVBSLFD-vb"
GEN039 = "gen039"
FILES5 = {
    "B16": "tests/test_B16.py",
    "B04": "tests/test_B04.py",
    "B06c": "tests/test_B06c.py",
    "B10d2": "tests/test_B10d2.py",
    "B11": "tests/test_B11.py",
}
NUMCHECK = "tests/numcheck.py"

# T1–T5 (INV-2): функция, старое выражение (должно исчезнуть), требуемый помощник в закрытии вызовов
T_ROWS = [
    ("T1", "tests/test_B16.py", "test_inv_5_numbers_confirmed_by_09_outputs", "tok in out_text"),
    ("T2", "tests/test_B04.py", "test_inv_5_numbers_in_new_markdown_appear_in_outputs", "n not in out"),
    ("T3", "tests/test_B06c.py", "test_inv_4_signed_numbers_of_cell_087_are_in_cell_086_output", "s not in out86"),
    ("T4", "tests/test_B10d2.py", "unsupported_numbers", "m.group(0) not in support"),
    ("T5", "tests/test_B11.py", "unsupported_numbers", "m.group(0) not in support"),
]


# ---------------------------------------------------------------- git и ревизии
def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", check=True).stdout


def _blob(rev, rel):
    """Текст файла на ревизии или None, если файла там нет."""
    r = subprocess.run(["git", "show", f"{rev}:{rel}"], cwd=ROOT, capture_output=True)
    return r.stdout.decode("utf-8") if r.returncode == 0 else None


def _files_of(commit):
    return set(f for f in _git("show", "--name-only", "--format=", commit).splitlines() if f)


def _q11_commits():
    rows = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H\t%s").splitlines()]
    return [h for h, s in rows if s.startswith(TASK)]


Q11_COMMITS = _q11_commits()
assert Q11_COMMITS, "нет коммитов с темой «Q11:»"
BASE = f"{Q11_COMMITS[0]}^"
REV = os.environ.get("Q11_REV", "HEAD")


# ---------------------------------------------------------------- загрузка кода по ревизии
_MODS = {}


def _load(rev, rel):
    """Исполняет файл `rel` с ревизии `rev` в новом модуле. Нет файла — ImportError (как у импорта).
    Если на ревизии есть tests/numcheck.py, `import numcheck` внутри модуля получает его же."""
    key = (rev, rel)
    if key in _MODS:
        return _MODS[key]
    src = _blob(rev, rel)
    if src is None:
        raise ImportError(f"{rel} нет на ревизии {rev}")
    mod = types.ModuleType(Path(rel).stem + "@" + rev[:7])
    mod.__file__ = str(ROOT / rel)
    if rel != NUMCHECK:
        nc = _blob(rev, NUMCHECK)
        saved = sys.modules.get("numcheck")
        if nc is not None:
            ncm = types.ModuleType("numcheck")
            exec(compile(nc, f"{NUMCHECK}@{rev}", "exec"), ncm.__dict__)
            sys.modules["numcheck"] = ncm
        try:
            exec(compile(src, f"{rel}@{rev}", "exec"), mod.__dict__)
        finally:
            if saved is None:
                sys.modules.pop("numcheck", None)
            else:
                sys.modules["numcheck"] = saved
    else:
        exec(compile(src, f"{rel}@{rev}", "exec"), mod.__dict__)
    _MODS[key] = mod
    return mod


def _nc(rev=None):
    """numcheck на ревизии (на BASE его нет → ImportError)."""
    return _load(rev or REV, NUMCHECK)


def _code(text):
    return {"cell_type": "code", "outputs": [{"output_type": "stream", "name": "stdout", "text": text}]}


def _md(text):
    return {"cell_type": "markdown", "source": [text], "metadata": {"id": "md-x"}}


def _cells_of(rev):
    return json.loads(_blob(rev, NB09))["cells"]


def _cid(c):
    return (c.get("metadata") or {}).get("id") or c.get("id")


def _find(cells, cid):
    hits = [c for c in cells if _cid(c) == cid]
    assert len(hits) == 1, f"ячеек с id «{cid}»: {len(hits)}"
    return hits[0]


def _replace_in_outputs(cell, old, new):
    """Заменяет подстроку во всех текстовых выводах ячейки; возвращает число замен."""
    n = 0
    for o in cell.get("outputs", []) or []:
        if o.get("output_type") == "stream":
            holder, key = o, "text"
        elif o.get("output_type") in ("execute_result", "display_data"):
            holder, key = (o.setdefault("data", {})), "text/plain"
        else:
            continue
        val = holder.get(key)
        if val is None:
            continue
        s = "".join(val) if isinstance(val, list) else val
        if old in s:
            n += s.count(old)
            holder[key] = s.replace(old, new)
    return n


def _all_output_text(cells):
    parts = []
    for c in cells:
        if c.get("cell_type") != "code":
            continue
        for o in c.get("outputs", []) or []:
            if o.get("output_type") == "stream":
                t = o.get("text", "")
            elif o.get("output_type") in ("execute_result", "display_data"):
                t = (o.get("data") or {}).get("text/plain", "")
            else:
                continue
            parts.append("".join(t) if isinstance(t, list) else (t or ""))
    return "\n".join(parts)


def _closure_src(src, fname):
    """Исходник функции fname и модульных функций, которые она вызывает по имени (транзитивно)."""
    tree = ast.parse(src)
    defs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    if fname not in defs:
        return None
    seen, stack, parts = set(), [fname], []
    while stack:
        f = stack.pop()
        if f in seen or f not in defs:
            continue
        seen.add(f)
        parts.append(ast.get_source_segment(src, defs[f]))
        for sub in ast.walk(defs[f]):
            if isinstance(sub, ast.Name) and sub.id in defs:
                stack.append(sub.id)
    return "\n".join(parts)


# ---------------------------------------------------------------- INV-1 (контентный, синтетика)
def test_inv_1_numcheck_contract_on_synthetic_cells():
    """INV-1 (а–ж): правила confirm на синтетических ячейках. Детектор на BASE: ImportError (нет numcheck)."""
    nc = _nc()
    A = _code("share 0.5\n")
    B = _code("0.251\n")
    # (а) «25%» не подтверждается ячейкой A; чужая ячейка B с 0.251 — ловушка подстроки
    assert nc.confirm("25%", [A], ("id", "pct", "complement100")) is False
    assert nc.confirm("25%", [B], ("id", "pct", "complement100")) is True, "ловушка: 0.251 даёт 25.1 ≈ 25% в пуле"
    # (б)
    C = _code("24.513\n")
    assert nc.confirm("24.5%", [C], ("id",)) is True
    # (в)
    D = _code("75.487\n")
    assert nc.confirm("24.5%", [D], ("complement100",)) is True
    assert nc.confirm("24.5%", [D], ("id", "pct")) is False
    # (г)
    E = _code("24.6\n")
    assert nc.confirm("24.5", [E]) is False
    # (д) подстрока «0.29» в «+0.297»
    F = _code("+0.297\n")
    assert nc.confirm("0.29", [F]) is False
    # (е) минус U+2212 и запятая как десятичный разделитель
    G = _code("-1.37\n")
    assert nc.confirm("−1.37", [G]) is True
    assert nc.confirm("24,5%", [C], ("id",)) is True
    # (ж) ошибки: пустой список, markdown-ячейка, неизвестная производная
    with pytest.raises(ValueError):
        nc.confirm("24.5", [])
    with pytest.raises(ValueError):
        nc.confirm("24.5", [_md("24.5")])
    with pytest.raises(ValueError):
        nc.confirm("24.5", [C], ("x10",))


# ---------------------------------------------------------------- INV-2 (структурный)
@pytest.mark.parametrize("row", T_ROWS, ids=[r[0] for r in T_ROWS])
def test_inv_2_t1_t5_call_numcheck_and_drop_old_expression(row):
    """INV-2: в закрытии функции T1–T5 (сама функция и вызываемые ею модульные функции) есть `numcheck.`
    и нет старого выражения из таблицы спеки. Для T1 дополнительно: `_inv5_violations` вызывает numcheck.
    Детектор на BASE: те же функции через `git show BASE:…`, старое выражение есть, `numcheck.` нет."""
    tid, rel, fname, old = row
    src = _blob(REV, rel)
    assert src is not None, f"{rel} нет на ревизии {REV}"
    closure = _closure_src(src, fname)
    assert closure is not None, f"функции {fname} нет в {rel} на ревизии {REV}"
    assert "numcheck." in closure, f"{tid}: в закрытии {fname} нет вызова numcheck"
    assert old not in closure, f"{tid}: старое выражение «{old}» осталось в {fname}"
    if tid == "T1":
        viol = _closure_src(src, "_inv5_violations")
        assert viol is not None and "numcheck." in viol, "T1: _inv5_violations не вызывает numcheck"


# ---------------------------------------------------------------- INV-3 (контентный, 09 и gen039)
def test_inv_3_t1_catches_substituted_75487_in_gen039():
    """INV-3: на REV `_inv5_violations` пуст; после подмены 75.487 и 54.749 на 70.000 в выводе gen039
    возвращаются строки «25» и «45» из qgGVBSLFD-vb; 0.251 в другой ячейке 09 остаётся.
    Информационно (без assert): старая подстрочная проверка `tok in out_text` по всем выводам 09 пропускает «25».
    Детектор на BASE: у BASE-модуля нет _inv5_violations → AttributeError."""
    b16 = _load(REV, FILES5["B16"])
    cells = _cells_of(REV)
    assert b16._inv5_violations(cells) == [], "на REV _inv5_violations не пуст"
    mut = copy.deepcopy(cells)
    g = _find(mut, GEN039)
    orig = _find(cells, GEN039)
    text_orig = "".join(_all_output_text([orig]))
    assert "75.487" in text_orig and "54.749" in text_orig, "в gen039 нет 75.487 или 54.749 — подмена пуста"
    assert _replace_in_outputs(g, "75.487", "70.000") >= 1
    assert _replace_in_outputs(g, "54.749", "70.000") >= 1
    viol = b16._inv5_violations(mut)
    print("\nнарушения на копии с подменой:")
    for v in viol:
        print("  ", v)
    assert any(v.startswith(f"{CMP_ID}: «25»") for v in viol), f"«25» из {CMP_ID} не поймано: {viol}"
    assert any(v.startswith(f"{CMP_ID}: «45»") for v in viol), f"«45» из {CMP_ID} не поймано: {viol}"
    other = [c for c in mut if c.get("cell_type") == "code" and _cid(c) != GEN039
             and "0.251" in "".join(_all_output_text([c]))]
    assert other, "в другой ячейке 09 нет 0.251 — ловушка пропала"
    old_all = _all_output_text(mut)
    print(f"старая подстрочная проверка на копии: «25» in out09 -> {'25' in old_all}")


# ---------------------------------------------------------------- INV-4 (структурный)
def _rejected(name, mod):
    """Множество, которое тест этого файла реально отвергает (на его REV)."""
    if name == "B16":
        return {(cid, tok) for cid, tok, _ in mod._inv5_raw(mod._cells(mod.REV))}
    if name == "B04":
        fn = getattr(mod, "_t2_actual", None)
        assert fn is not None, "в B04 нет _t2_actual (T2 на реальных ячейках, Q11 круг 2)"
        return set(fn())
    if name == "B06c":
        cells = mod._by_id(mod._nb())
        signed = sorted(set(re.findall(r"[+-]\d+\.\d+", mod._src(cells[mod.CELL_NUM_MD]))))
        return {("B06c", t) for t in mod.numcheck.unconfirmed(signed, [cells[mod.CELL_BUG_MD]], ("id",))}
    if name == "B10d2":
        out = set()
        for k in mod.NEW:
            for t in mod.unsupported_numbers(mod._new_src(k), mod._support16()):
                out.add((k, t))
        return out
    if name == "B11":
        return {("B11", t) for t in mod.unsupported_numbers(mod._rev_b11_md(), mod._rev_b11_code_outputs())}
    raise AssertionError(name)


def test_inv_4_q11_unconfirmed_keys_equal_rejected_tokens():
    """INV-4: в каждом из пяти файлов Q11_UNCONFIRMED (если есть) равен множеству токенов, которые тест
    реально отвергает; если словаря нет — отвергаемых нет. Причина — «(н)…» или «(в)…»; записей (в) ≤ 5, и
    каждая встречается в PROGRESS вместе с токеном и «Q11». Ожидаемо: единственная запись — (PLAN_ID, "09")."""
    all_keys = set()
    v_entries = []
    for name, rel in FILES5.items():
        mod = _load(REV, rel)
        d = getattr(mod, "Q11_UNCONFIRMED", None)
        actual = _rejected(name, mod)
        if d is None:
            assert not actual, f"{name}: Q11_UNCONFIRMED нет, а тест отвергает {sorted(actual)}"
            continue
        assert set(d) == actual, f"{name}: Q11_UNCONFIRMED неточен: {sorted(set(d) ^ actual)}"
        for key, reason in d.items():
            assert reason.startswith("(н)") or reason.startswith("(в)"), f"{name} {key}: причина без (н)/(в)"
            all_keys |= {key}
            if reason.startswith("(в)"):
                v_entries.append((name, key))
    assert all_keys == {(PLAN_ID, "09")}, f"ключи Q11_UNCONFIRMED в сумме: {sorted(all_keys)}"
    assert len(v_entries) <= 5, f"записей (в) больше 5: {v_entries}"
    progress = _blob(REV, PROGRESS) or ""
    for name, key in v_entries:
        assert "Q11" in progress and key[1] in progress, f"(в) {name} {key} не записана в PROGRESS"


# ---------------------------------------------------------------- INV-5 (исполняемость; slow — это весь набор)
@pytest.mark.slow
def test_inv_5_full_non_slow_suite_exit_zero():
    """INV-5: `pytest -m "not slow" -q tests/` с stdin=DEVNULL → код 0, в выводе «N passed».
    Помечен slow: запускает весь не-slow набор (прогон формана; тестер его не делает)."""
    r = subprocess.run([sys.executable, "-m", "pytest", "-m", "not slow", "-q", "tests/"], cwd=ROOT,
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", timeout=5400)
    print("\n" + "\n".join(r.stdout.splitlines()[-5:]))
    assert r.returncode == 0, f"код {r.returncode}: {r.stdout[-2000:]}"
    assert re.search(r"\d+ passed", r.stdout), "в выводе нет «passed»"


# ---------------------------------------------------------------- Q-INV-B (структурный)
def test_qinv_b_q11_commit_files_within_scope():
    """Q-INV-B: объединение файлов коммитов «Q11:» ⊂ разрешённого набора; ноутбуки и hours_canon не менялись
    (это же покрывает Q-INV-A и Q-INV-D)."""
    allowed = {"tests/numcheck.py", "tests/test_B16.py", "tests/test_B04.py", "tests/test_B06c.py",
               "tests/test_B10d2.py", "tests/test_B11.py", "tests/test_Q11.py", "tests/README.md",
               "specs/Q11.md", "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md"}
    files = set()
    for h in Q11_COMMITS:
        files |= _files_of(h)
    assert files, "коммиты Q11 не меняют файлов"
    extra = sorted(f for f in files if f not in allowed and not re.fullmatch(r"reports/[^/]*Q11[^/]*", f))
    assert not extra, f"лишние файлы в коммитах Q11: {extra}"
    assert not [f for f in files if f.endswith(".ipynb")], "ноутбуки менялись (Q-INV-D)"
    assert "tests/hours_canon.py" not in files, "hours_canon.py менялся (Q-INV-A)"


# ---------------------------------------------------------------- INV-6 (ревизия 1, R1: разделители тысяч; синтетика)
def test_inv_6_thousands_separator_rule():
    """INV-6 (R1): «1,237» читается как 1237. Пары: H «1,238» и K «1\\n237» не подтверждают «1,237»;
    L «1,237» подтверждает. parse_token: «1,237»→(1237,0), «19,785.5»→(19785.5,1), «24,5»→(24.5,1).
    Детектор: без R1 output_numbers(L) = [1, 237], тест падает."""
    nc = _nc()
    H, K, L = _code("1,238\n"), _code("1\n237\n"), _code("1,237\n")
    assert nc.confirm("1,237", [H]) is False
    assert nc.confirm("1,237", [K]) is False
    assert nc.confirm("1,237", [L]) is True
    assert nc.parse_token("1,237") == (Decimal(1237), 0)
    assert nc.parse_token("19,785.5") == (Decimal("19785.5"), 1)
    assert nc.parse_token("24,5") == (Decimal("24.5"), 1)
    assert nc.output_numbers(L) == [Decimal(1237)], f"output_numbers(L) = {nc.output_numbers(L)}"


# ---------------------------------------------------------------- INV-7 (ревизия 1, R3: «abs» для трёх токенов T2)
def test_inv_7_t2_abs_only_for_three_named_tokens():
    """INV-7 (R3, круг 2): Q11_T2_DERIVATIONS в test_B04 — ровно три ключа с токенами {0.25, 0.50, 0.75}, одна и та же
    ячейка 04 (индекс 100 после VIS-26 пакета 4; было 78 после VIS-08a, 81 до VIS-08a, до V6 — 80) и значение
    ("id","abs"). Полный путь T2 на синтетике через `_t2_unconfirmed(md_cells,
    src_cells, name, indices)` (коммит bc59e1a): markdown «Δ₁/δ = -0.25» с выводом «-0.25» отвергается при индексе,
    не входящем в карту, и принимается при индексе 100 (abs). Правило `_derivations` проверяется отдельно.
    Детектор на BASE: у BASE-модуля нет `_t2_unconfirmed` → AttributeError."""
    b04 = _load(REV, FILES5["B04"])
    nc = _nc()
    m = b04.Q11_T2_DERIVATIONS
    assert len(m) == 3, f"ключей Q11_T2_DERIVATIONS: {len(m)}"
    assert {k[2] for k in m} == {"0.25", "0.50", "0.75"}
    assert {k[1] for k in m} == {b04.T2_ABS_CELL04}
    assert {k[0] for k in m} == {"04"}
    assert set(m.values()) == {("id", "abs")}
    assert b04.T2_ABS_CELL04 == 100, f"индекс ячейки с abs: {b04.T2_ABS_CELL04}"
    md = [_md("Δ₁/δ = -0.25: доля эффекта.")]
    src = [_code("-0.25\n")]
    # правило производных (без пути T2)
    assert b04._derivations("0.25", "04", b04.T2_ABS_CELL04) == ("id", "abs")
    assert b04._derivations("0.25", "04", 5) == ("id",)
    assert nc.unconfirmed(["0.25"], src, b04._derivations("0.25", "04", 5)) == ["0.25"]
    # полный путь T2: индекс вне карты — токен отвергается
    off = b04._t2_unconfirmed(md, src, "04", [5])
    assert off == {("04", "0.25")}, f"индекс вне карты: {off}"
    # полный путь T2: индекс из карты (b04.T2_ABS_CELL04 = 100) — abs, токен принимается
    on = b04._t2_unconfirmed(md, src, "04", [b04.T2_ABS_CELL04])
    assert on == set(), f"индекс из карты (b04.T2_ABS_CELL04 = 100): {on}"
    # без indices — позиции в md_cells (0), вне карты — отвергается
    assert b04._t2_unconfirmed(md, src) == {("04", "0.25")}


# ---------------------------------------------------------------- INV-8 (ревизия 1, R2: карта Q11_SOURCES)
def test_inv_8_q11_sources_map_exact():
    """INV-8 (R2): Q11_SOURCES в test_B16 — точная карта: qgGVBSLFD-vb → (gen039,); b16-reserve-result-md →
    (b16-reserve-code, gen039); b16-reserve-md → (b16-reserve-code,); прочие ключи как в теле спеки."""
    b16 = _load(REV, FILES5["B16"])
    exp = {
        CMP_ID: ("gen039",),
        "b16-reserve-md": ("b16-reserve-code",),
        "b16-reserve-result-md": ("b16-reserve-code", "gen039"),
        "b16-after-stop-md": ("b16-after-stop-code",),
        "b16-after-stop-result-md": ("b16-after-stop-code",),
        PLAN_ID: ("gen039", "b16-reserve-code", "b16-after-stop-code"),
        "b16-conclusion": ("gen039", "b16-reserve-code", "b16-after-stop-code"),
    }
    assert b16.Q11_SOURCES == exp, f"Q11_SOURCES расходится: {b16.Q11_SOURCES}"
