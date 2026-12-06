"""Тесты Q22: П4 `cell-082` печатает долю внепланового взгляда, её MCSE и число путей; `cell-084` — «в этом прогоне 2.54%».

Спека: specs/Q22.md, раздел «Инварианты для тестов». Объект: `1. Дизайн и анализ экспериментов/П4. Последовательное
тестирование/practice.ipynb`.
- BASE = родитель первого коммита «Q22:»; REV = последний коммит «Q22:», меняющий *.ipynb (env `Q22_REV` переопределяет).
  HEAD не используется: тесты задачи проверяют коммит задачи.
- Ноутбук парсится через json.loads (без nbformat); ячейки ищутся по `id`.
- Числа сверяются по значению через tests/numcheck.py (NUM_RE, confirm/unconfirmed).

Детекторы: каждый инвариант проверен на BASE (должен падать) и на мутации в памяти (должен падать).
INV-6 (slow): префикс П4 до cell-082 исполняется nbclient ядром из .venv-tests; stream cell-082 равен сохранённому.
"""
import copy
import importlib.util
import json
import math
import os
import re
import shutil
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
import numcheck  # noqa: E402  (Q11: сверка чисел по значению)
from exec_helpers import ROOT, execute_notebook  # noqa: E402

C1 = "1. Дизайн и анализ экспериментов"
P4_DIR = f"{C1}/П4. Последовательное тестирование"
NB = f"{P4_DIR}/practice.ipynb"
CELL_DEV = "cell-082"   # deviations = deviation_table() + вывод таблицы (Q22: + stream)
CELL_PLOT = "cell-083"  # график, не меняется
CELL_TXT = "cell-084"   # markdown «Безвредные … почти безвреден»
ROW = "Внеплановый взгляд по тренду, границы пересчитаны"

# Правка source cell-082 из specs/Q22.md, п. 1 «Требуемого результата» (вставка после строки `deviations = deviation_table()`).
ANCHOR = "deviations = deviation_table()\n"
INSERT = r'''# Точность строки, на которую ссылается текст ниже: MCSE доли при n_paths нулевых путях
import inspect

dev_paths = inspect.signature(deviation_table).parameters["n_paths"].default
dev_rate = deviations.loc["Внеплановый взгляд по тренду, границы пересчитаны", "Ложных срабатываний"]
print(f"Внеплановый взгляд по тренду: доля {dev_rate:.4f}, MCSE {np.sqrt(dev_rate * (1 - dev_rate) / dev_paths):.3g}, путей {dev_paths:,}")
'''
OLD_TXT = "почти безвреден: 2.54% в нашем сценарии."
NEW_TXT = "почти безвреден: в этом прогоне 2.54% (доля и её MCSE напечатаны в выводе ячейки с таблицей)."

# INV-2: разбор stream cell-082
PRINT_RE = re.compile(
    r"^Внеплановый взгляд по тренду: доля (0\.\d{4}), MCSE (\d\.\d+(?:e-\d+)?), путей ([\d,]+)$")
N_PATHS_RE = re.compile(r"n_paths: int = (\d[\d_]*)")

# Q-INV-B: белый список коммитов «Q22:» (specs/Q22.md)
WHITELIST = {NB, "tests/test_Q22.py", "tests/test_Q05.py", "tests/README.md", "specs/Q22.md",
             "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md"}
WHITELIST_RE = re.compile(r"^reports/[^/]*Q22[^/]*$")

# INV-6: сетевой блок как в B06c (ядро не должно ходить в сеть)
NET_BLOCK_SRC = r'''
import socket as _s
_LOOP = ("127.0.0.1", "localhost", "::1")
_orig_connect = _s.socket.connect
def _connect(self, addr):
    host = addr[0] if isinstance(addr, tuple) else addr
    if isinstance(host, str) and host in _LOOP:
        return _orig_connect(self, addr)
    raise OSError("сеть заблокирована в тесте Q22")
def _connect_ex(self, addr):
    raise OSError("сеть заблокирована в тесте Q22")
_s.socket.connect = _connect
_s.socket.connect_ex = _connect_ex
'''
PID_RE = re.compile(r"/tmp/ipykernel_\d+/")


# ---------------------------------------------------------------- общие хелперы

def _git_bytes(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT, capture_output=True,
                          check=True, stdin=subprocess.DEVNULL).stdout


def _git(*args):
    return _git_bytes(*args).decode("utf-8")


def _find_base():
    rows = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H%x09%s").splitlines()]
    first = next(h for h, s in rows if s.startswith("Q22:"))
    return _git("rev-parse", first + "^").strip()


def _find_rev():
    env = os.environ.get("Q22_REV")
    if env:
        return _git("rev-parse", env).strip()
    for ln in _git("log", "--format=%H%x09%s", "--", "*.ipynb").splitlines():
        h, s = ln.split("\t", 1)
        if s.startswith("Q22:"):
            return h
    raise AssertionError("нет коммита «Q22:», меняющего *.ipynb")


BASE = _find_base()
REV = _find_rev()


def _nb(rev):
    return json.loads(_git_bytes("show", f"{rev}:{NB}").decode("utf-8"))


def _by_id(nb, cid):
    m = [c for c in nb["cells"] if c.get("id") == cid]
    assert len(m) == 1, f"ячейка {cid}: найдено {len(m)}"
    return m[0]


def _text(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _src(cell):
    return _text(cell.get("source"))


def _canon(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False)


def _stdout(cell):
    return "".join(_text(o.get("text")) for o in cell.get("outputs", [])
                   if o.get("output_type") == "stream" and o.get("name", "stdout") == "stdout")


def _plain(cell):
    return "\n".join(_text((o.get("data") or {}).get("text/plain")) for o in cell.get("outputs", [])
                     if o.get("output_type") == "execute_result")


def _norm(s):
    return PID_RE.sub("/tmp/ipykernel_<PID>/", s)


def _tokens(src):
    return [m.group(0) for m in numcheck.NUM_RE.finditer(src)]


# ---------------------------------------------------------------- INV-1: числа cell-084 подтверждены cell-082

def _unconfirmed_084(nb):
    cell82 = _by_id(nb, CELL_DEV)
    return numcheck.unconfirmed(_tokens(_src(_by_id(nb, CELL_TXT))), [cell82], ("id", "pct"))


def test_inv_1_rev_cell_084_numbers_confirmed_by_cell_082_output():
    """INV-1 (Q-INV-C, крит. 3): каждое число cell-084 подтверждается выводом cell-082 по значению (id, pct)."""
    unc = _unconfirmed_084(_nb(REV))
    print(f"\nREV={REV[:9]}: токены cell-084 = {_tokens(_src(_by_id(_nb(REV), CELL_TXT)))}; "
          f"не подтверждены = {unc}")
    assert unc == [], f"не подтверждены выводом cell-082: {unc}"


def test_inv_1_detector_base_unconfirmed_is_exactly_2_54():
    """INV-1 (детектор на BASE): в родителе «2.54» не подтверждён выводом cell-082 — других нет."""
    unc = _unconfirmed_084(_nb(BASE))
    print(f"\nBASE={BASE[:9]}: не подтверждены = {unc}")
    assert unc == ["2.54"], unc


def test_inv_1_detector_mutated_2_55_in_memory_fails():
    """INV-1 (детектор в памяти): «2.54%» заменено на «2.55%» в REV — детектор обязан назвать «2.55»."""
    nb = _nb(REV)
    c = _by_id(nb, CELL_TXT)
    c["source"] = _src(c).replace("2.54%", "2.55%")
    unc = _unconfirmed_084(nb)
    print(f"\nмутация 2.54→2.55 в памяти: не подтверждены = {unc}")
    assert "2.55" in unc, unc


# ---------------------------------------------------------------- INV-2: разбор stream cell-082

def _inv2_errors(nb):
    errs = []
    c = _by_id(nb, CELL_DEV)
    m_n = N_PATHS_RE.search(_src(c))
    if not m_n:
        return ["в source cell-082 нет n_paths по умолчанию"]
    n_default = int(m_n.group(1).replace("_", ""))
    out = _stdout(c)
    lines = out.splitlines()
    if len(lines) != 1:
        return [f"stdout cell-082: ожидалась одна строка, найдено {len(lines)}: {out!r}"]
    m = PRINT_RE.match(lines[0])
    if not m:
        return [f"строка не по формату INV-2: {lines[0]!r}"]
    r_print = Decimal(m.group(1))
    mcse = float(m.group(2))
    n_printed = int(m.group(3).replace(",", ""))
    rows = [ln for ln in _plain(c).splitlines() if ln.startswith(ROW)]
    if len(rows) != 1:
        return [f"в text/plain нет строки «{ROW}»"]
    r_tab = Decimal(rows[0].split()[-1])
    if abs(r_print - r_tab) > Decimal("0.0005"):
        errs.append(f"доля печати {r_print} ≠ таблица {r_tab} (±0.0005)")
    if n_printed != n_default:
        errs.append(f"путей напечатано {n_printed} ≠ default n_paths {n_default}")
    expected = math.sqrt(float(r_print) * (1 - float(r_print)) / n_default)
    if abs(mcse - expected) > 0.005 * mcse + 5e-7:
        errs.append(f"MCSE {mcse} ≠ √(r(1−r)/N) = {expected:.6g}")
    mantissa = m.group(2).split("e")[0].replace(".", "").lstrip("0")
    if len(mantissa) != 3:
        errs.append(f"у MCSE {m.group(2)!r} не 3 значащие цифры")
    return errs


def test_inv_2_rev_stream_cell_082_format_share_mcse_paths():
    """INV-2 (крит. 2): stream cell-082 на REV — одна строка формата, доля = таблице ±0.0005, MCSE = √(r(1−r)/N),
    3 значащие цифры, путей = default n_paths."""
    c = _by_id(_nb(REV), CELL_DEV)
    print(f"\nREV stdout cell-082: {_stdout(c)!r}")
    errs = _inv2_errors(_nb(REV))
    assert errs == [], errs


def test_inv_2_detector_mcse_doubled_in_memory_fails():
    """INV-2 (детектор в памяти): MCSE ×2 (0.000157 → 0.000314) в stream — проверка обязана упасть."""
    nb = _nb(REV)
    c = _by_id(nb, CELL_DEV)
    idx = next(i for i, o in enumerate(c["outputs"]) if o.get("output_type") == "stream")
    c["outputs"][idx]["text"] = _stdout(c).replace("MCSE 0.000157", "MCSE 0.000314")
    errs = _inv2_errors(nb)
    print(f"\nMCSE ×2 в памяти: ошибки = {errs}")
    assert errs and any("MCSE" in e for e in errs), errs


def test_inv_2_detector_base_without_stream_fails():
    """INV-2 (детектор на BASE): в родителе stream cell-082 отсутствует — проверка обязана упасть."""
    errs = _inv2_errors(_nb(BASE))
    print(f"\nBASE (stream отсутствует): ошибки = {errs}")
    assert errs, "на BASE проверка прошла, хотя stream отсутствует"


# ---------------------------------------------------------------- INV-3: source cell-082 и cell-084 = BASE + правка

def test_inv_3_rev_source_cell_082_equals_base_plus_insert():
    """INV-3 (структурный, крит. 1): source cell-082 на REV = BASE с вставкой из спеки после `deviations = deviation_table()`."""
    base_src = _src(_by_id(_nb(BASE), CELL_DEV))
    assert base_src.count(ANCHOR) == 1, "якорь вставки не единственный в BASE"
    expected = base_src.replace(ANCHOR, ANCHOR + INSERT, 1)
    got = _src(_by_id(_nb(REV), CELL_DEV))
    assert got == expected, "source cell-082 на REV отличается от BASE+вставка (см. diff в логе ниже)\n" + \
        "\n".join(__import__("difflib").unified_diff(expected.splitlines(), got.splitlines(), "expected", "rev", lineterm=""))


def test_inv_3_rev_source_cell_084_equals_base_plus_one_replacement():
    """INV-3 (структурный, крит. 4): source cell-084 на REV = BASE с одной заменой OLD_TXT → NEW_TXT."""
    base_src = _src(_by_id(_nb(BASE), CELL_TXT))
    assert base_src.count(OLD_TXT) == 1, "фраза для замены не единственная в BASE"
    expected = base_src.replace(OLD_TXT, NEW_TXT, 1)
    got = _src(_by_id(_nb(REV), CELL_TXT))
    assert got == expected, "source cell-084 на REV ≠ BASE + замена"


def test_inv_3_rev_cell_084_says_this_run_and_mcse_and_2_54_is_printed_value():
    """INV-3 (крит. 4 + крит. 3): в cell-084 есть «в этом прогоне» и «MCSE»; число 2.54 = 100·доля из напечатанного вывода."""
    nb = _nb(REV)
    txt = _src(_by_id(nb, CELL_TXT))
    assert "в этом прогоне" in txt and "MCSE" in txt
    r = Decimal(PRINT_RE.match(_stdout(_by_id(nb, CELL_DEV)).splitlines()[0]).group(1))
    assert f"{100 * r:.2f}%" in txt or f"{100 * r:.2f} " in txt, f"100·доля={100 * r:.2f} не в тексте"
    print(f"\n100·доля из вывода = {100 * r:.2f}; фраза: {NEW_TXT!r}")


def test_inv_3_detector_base_source_fails():
    """INV-3 (детектор на BASE): на родителе source cell-082 и cell-084 не равны BASE+правка."""
    base = _nb(BASE)
    assert _src(_by_id(base, CELL_DEV)) != _src(_by_id(base, CELL_DEV)).replace(ANCHOR, ANCHOR + INSERT, 1)
    assert _src(_by_id(base, CELL_TXT)) != _src(_by_id(base, CELL_TXT)).replace(OLD_TXT, NEW_TXT, 1)


# ---------------------------------------------------------------- INV-4: остальное побайтно как BASE

def _inv4_errors(base, rev):
    errs = []
    for k in ("metadata", "nbformat", "nbformat_minor"):
        if base.get(k) != rev.get(k):
            errs.append(f"верхнеуровневое {k} различается")
    ids_b = [c.get("id") for c in base["cells"]]
    ids_r = [c.get("id") for c in rev["cells"]]
    if ids_b != ids_r:
        errs.append("списки id различаются или порядок другой")
    rb = {c.get("id"): c for c in base["cells"]}
    rr = {c.get("id"): c for c in rev["cells"]}
    for cid in ids_b:
        cb, cr = rb[cid], rr.get(cid)
        if cr is None:
            continue
        if cid == CELL_DEV:
            diff = sorted(k for k in set(cb) | set(cr) if k not in ("source", "outputs") and cb.get(k) != cr.get(k))
            if diff:
                errs.append(f"{cid}: различаются ключи {diff} (разрешены только source, outputs)")
            ob, orr = cb.get("outputs", []), cr.get("outputs", [])
            ex_b = [o for o in ob if o.get("output_type") == "execute_result"]
            ex_r = [o for o in orr if o.get("output_type") == "execute_result"]
            if _canon(ex_b) != _canon(ex_r):
                errs.append(f"{cid}: execute_result ≠ BASE")
            streams = [o for o in orr if o.get("output_type") == "stream"]
            others = [o for o in orr if o.get("output_type") not in ("stream", "execute_result")]
            if len(streams) != 1 or others:
                errs.append(f"{cid}: ожидался один stream и прежний execute_result, получено "
                            f"{[o.get('output_type') for o in orr]}")
            elif not orr or orr[0].get("output_type") != "stream" or orr[-1].get("output_type") != "execute_result":
                errs.append(f"{cid}: stream должен стоять перед execute_result")
        elif cid == CELL_TXT:
            diff = sorted(k for k in set(cb) | set(cr) if k != "source" and cb.get(k) != cr.get(k))
            if diff:
                errs.append(f"{cid}: различаются ключи {diff} (разрешён только source)")
        elif _canon(cb) != _canon(cr):
            errs.append(f"{cid}: ≠ BASE (как json)")
    return errs


def test_inv_4_rev_other_cells_and_metadata_equal_base():
    """INV-4 (структурный, крит. 5; Q-INV-D): на REV все ячейки кроме cell-082/084 и метаданные равны BASE;
    cell-082 различается только source/outputs (execute_result и execution_count прежние); cell-084 — только source."""
    errs = _inv4_errors(_nb(BASE), _nb(REV))
    print(f"\nINV-4 на REV, ошибки: {errs}")
    assert errs == [], errs


def test_inv_4_detector_mutated_cell_083_outputs_fails():
    """INV-4 (детектор в памяти): мутация outputs cell-083 в копии REV — проверка обязана упасть."""
    rev = copy.deepcopy(_nb(REV))
    c = _by_id(rev, CELL_PLOT)
    c["outputs"][0]["data"]["text/plain"] = ["<mutated>"]
    errs = _inv4_errors(_nb(BASE), rev)
    print(f"\nмутация outputs cell-083 в памяти: ошибки = {errs}")
    assert any(CELL_PLOT in e for e in errs), errs


# ---------------------------------------------------------------- INV-5: LATER_EDITS в test_Q05 и его A-INV-3

def _load_q05():
    spec = importlib.util.spec_from_file_location("test_Q05_for_q22", TESTS / "test_Q05.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _run_q05_a_inv_3(extra_env=None):
    env = dict(os.environ)
    env.pop("Q05_LATER_FROM", None)
    env.update(extra_env or {})
    return subprocess.run(
        [sys.executable, "-m", "pytest", "tests/test_Q05.py::test_a_inv_3_notebook_changes_only_aa_outputs_and_cell_041_source",
         "-q", "-p", "no:cacheprovider"],
        cwd=str(ROOT), env=env, capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=600)


def test_inv_5_later_edits_maps_cell_082_and_084_to_q22():
    """INV-5 (структурный, крит. 7): test_Q05.LATER_EDITS содержит cell-082 и cell-084 → 'Q22'."""
    mod = _load_q05()
    print(f"\nLATER_EDITS = {mod.LATER_EDITS}")
    assert mod.LATER_EDITS.get("cell-082") == "Q22"
    assert mod.LATER_EDITS.get("cell-084") == "Q22"


def test_inv_5_a_inv_3_green_on_head():
    """INV-5 (крит. 7): A-INV-3 test_Q05 на HEAD (Q05_LATER_FROM по умолчанию) зелёный."""
    r = _run_q05_a_inv_3()
    print("\n" + r.stdout[-1500:] + r.stderr[-500:])
    assert r.returncode == 0, "A-INV-3 на HEAD красный"


def test_inv_5_a_inv_3_red_naming_cell_082_when_later_from_base():
    """INV-5 (детектор): при Q05_LATER_FROM=BASE записи Q22 не применяются — A-INV-3 красный и называет cell-082."""
    r = _run_q05_a_inv_3({"Q05_LATER_FROM": BASE})
    out = r.stdout + r.stderr
    print("\n" + out[-1500:])
    assert r.returncode != 0, "при Q05_LATER_FROM=BASE A-INV-3 зелёный — детектор не работает"
    assert "cell-082" in out, "красный A-INV-3 не назвал cell-082"


# ---------------------------------------------------------------- Q-INV-B: белый список коммитов «Q22:»

def test_q_inv_b_q22_commits_touch_only_whitelisted_files():
    """Q-INV-B (крит. белого списка спеки): каждый коммит «Q22:» меняет только файлы белого списка."""
    errs = []
    n = 0
    for ln in _git("log", "--format=%H%x09%s").splitlines():
        h, s = ln.split("\t", 1)
        if not s.startswith("Q22:"):
            continue
        n += 1
        for f in [x for x in _git("show", "--name-only", "--format=", h).splitlines() if x]:
            if f not in WHITELIST and not WHITELIST_RE.match(f):
                errs.append(f"{h[:9]}: {f}")
    print(f"\ncommits Q22: {n}; вне белого списка: {errs}")
    assert n >= 1
    assert errs == [], errs


# ---------------------------------------------------------------- INV-6 (slow): префикс П4 до cell-082 исполняется

@pytest.mark.slow
def test_inv_6_slow_prefix_to_cell_082_executes_and_stream_equals_saved(tmp_path):
    """INV-6 (slow, исполняемость): префикс П4 до cell-082 включительно исполняется nbclient ядром из .venv-tests
    без ошибок; stdout cell-082 прогона равен сохранённому на REV (пути ipykernel нормализованы)."""
    assert ".venv-tests" in sys.executable, f"тест должен идти из .venv-tests: {sys.executable}"
    saved_nb = _nb(REV)
    idx = next(i for i, c in enumerate(saved_nb["cells"]) if c.get("id") == CELL_DEV)
    prefix = copy.deepcopy(saved_nb)
    prefix["cells"] = prefix["cells"][: idx + 1]

    work = tmp_path / "p4"
    shutil.copytree(ROOT / P4_DIR, work, ignore=shutil.ignore_patterns("*.ipynb"))
    netdir = tmp_path / "netblock"
    netdir.mkdir()
    (netdir / "sitecustomize.py").write_text(NET_BLOCK_SRC, encoding="utf-8")
    path = os.path.dirname(sys.executable) + os.pathsep + os.environ.get("PATH", "")

    # backend=None: MPLBACKEND не задан (как B06c), иначе картинки не пишутся
    import nbformat  # нормализация: source/text как строки, как в B06c (nbformat.read)
    prefix = nbformat.reads(json.dumps(prefix, ensure_ascii=False), as_version=4)
    run = execute_notebook(prefix, cwd=work, backend=None, cell_timeout=900, total_timeout=2400,
                           extra_env={"PYTHONPATH": str(netdir), "PATH": path})
    errs = [c.get("id") for c in run.cells if c.get("cell_type") == "code"
            for o in c.get("outputs", []) if o.get("output_type") == "error"]
    got = _norm(_stdout(_by_id(run, CELL_DEV)))
    saved = _norm(_stdout(_by_id(saved_nb, CELL_DEV)))
    print(f"\nпрефикс: {len(prefix['cells'])} ячеек; ячейки с ошибками: {errs}\n"
          f"stdout прогона: {got!r}\nstdout сохранённый: {saved!r}")
    assert not errs, f"ячейки с ошибками: {errs}"
    assert got == saved, "stream cell-082 прогона ≠ сохранённому"
