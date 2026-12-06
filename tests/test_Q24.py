"""Тесты Q24 (тестер): живой прогон П3 на numpy 2.5.5 и согласование MCSE. INV-1…INV-6 из specs/Q24.md (Ревизия 1).

Объект: `1. Дизайн и анализ экспериментов/П3. Тестирование в оффлайн/practice.ipynb`.
- BASE = родитель самого раннего коммита «Q24:» (состояние до задачи); REV = последний коммит «Q24:», меняющий
  *.ipynb (поиск через git log, без хешей в коде). Ноутбук читается через `git show` и json.loads (без nbformat).
- Что изменила задача — только по коммитам «Q24:» (`git show --name-only`), а не `git diff BASE REV`: между BASE и
  REV есть коммиты других задач (например, Q27 меняет П4), и для них литеральный `git diff` по ноутбукам не годится.
- Детекторы: функции проверки вызываются и на BASE; тест требует, чтобы они нашли нарушение (INV-2…INV-6).

INV-1 (исполняемость, slow): HEAD-копия П3 исполняется через nbclient в `.venv-tests` с заблокированной сетью
(`sitecustomize` копии). `kagglehub.dataset_download` подменяется ТОЛЬКО во временной копии, и только для
Rossmann на кеше `versions/3` (ревизия 1, Р1.1). Без локального кеша — skip, а не сеть.
"""
import json
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import numcheck  # noqa: E402  (Q11: сверка чисел по значению)
from exec_helpers import execute_notebook  # noqa: E402
from test_B06c import NET_BLOCK_SRC, _cell_outputs, _compare_runs, _cid  # noqa: E402  (сравнение выводов)

ROOT = Path(__file__).resolve().parents[1]
C1_NAME = "1. Дизайн и анализ экспериментов"
P3_DIR = f"{C1_NAME}/П3. Тестирование в оффлайн"
NB = f"{P3_DIR}/practice.ipynb"
ADR = "docs/decisions/0024-q06-p3-p4-mcse.md"
PROGRESS = "docs/PROGRESS.md"
KAGGLE_HANDLE = "pratyushakar/rossmann-store-sales"
KAGGLE_CACHE = Path.home() / ".cache/kagglehub/datasets/pratyushakar/rossmann-store-sales/versions/3"

# Белый список Q24 (Границы спеки): файлы коммитов «Q24:» должны входить сюда.
Q24_ALLOWED = {NB, ADR, PROGRESS, "IMPROVEMENT-BACKLOG.md", "specs/Q24.md", "tests/test_Q24.py", "tests/README.md"}
Q24_ALLOWED_PATTERNS = (re.compile(r"^reports/.+-Q24\.md$"),)

# Ожидаемые различия BASE→REV в П3 по (id ячейки, поле) — ровно эти (INV-4, Р1.4).
EXPECTED_P3_DIFF = {("q06-p3-mcse", "source"), ("q06-p3-mcse", "outputs"),
                    ("cell-086", "source"), ("cell-085", "outputs")}
CELL_LEN_RANGE = "cell-085"          # источник null_auc: range(R)
CELL_TABLE = "cell-085"              # таблица p (text/plain и text/html)
CELL_MCSE = "q06-p3-mcse"            # stream печати MCSE
CELL_MD = "cell-086"                 # markdown с числами MCSE и зазора
CELL_NULL = "cell-087"               # источник числа 0.25/0.72 и т. п.
CELL_088 = "cell-088"                # markdown без разошедшихся чисел
CELL_006 = "cell-006"                # загрузка Rossmann через kagglehub

STREAM_RE = re.compile(r"p = (0\.\d{3}), MCSE (0\.\d+), зазор до 0\.05: (-?\d+\.\d) MCSE")
R_RE = re.compile(r"Случайных разбиений: (\d+)")
TOKEN_RE = re.compile(r"\d+(?:[.,]\d+)?%?")  # токены текста (как в test_Q27)


# ---------------------------------------------------------------- git и ноутбук

def _git_bytes(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT,
                          capture_output=True, check=True).stdout


def _git(*args):
    return _git_bytes(*args).decode("utf-8")


def _show(rev, rel):
    return _git("show", f"{rev}:{rel}")


def _q24_commits():
    """Коммиты с темой «Q24:», от старого к новому."""
    return _git("log", "--format=%H", "--grep=^Q24:", "--reverse").split()


BASE = _q24_commits()[0] + "^"                                        # родитель первого коммита «Q24:»
REV = _git("log", "--format=%H", "--grep=^Q24:", "-1", "--", "*.ipynb").strip()  # последний «Q24:» с ipynb


def _nb(rev):
    return json.loads(_show(rev, NB))


def _txt(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _src(cell):
    return _txt(cell.get("source"))


def _by_id(nb):
    return {_cid(c): c for c in nb["cells"]}


def _stream(cell):
    return "".join(_txt(o.get("text")) for o in cell.get("outputs", []) or []
                   if o.get("output_type") == "stream" and o.get("name") != "stderr")


def _data(cell, mime):
    parts = []
    for o in cell.get("outputs", []) or []:
        d = o.get("data") or {}
        if o.get("output_type") in ("execute_result", "display_data") and mime in d:
            parts.append(_txt(d[mime]))
    return "".join(parts)


def _row(text, label):
    for ln in text.splitlines():
        if ln.startswith(label):
            return ln
    raise AssertionError(f"строка «{label}» не найдена")


# ---------------------------------------------------------------- проверки (общие для теста и детектора)

def _inv2_violations(nb):
    by = _by_id(nb)
    out = []
    s = _stream(by[CELL_MCSE])
    m = STREAM_RE.search(s)
    if not m:
        return [f"нет строки «p = …, MCSE …, зазор до 0.05: … MCSE» в stream: {s!r}"]
    p_s, mcse_s, z_s = m.groups()
    rm = R_RE.search(s)
    if not rm:
        return [f"нет «Случайных разбиений: N» в stream: {s!r}"]
    R = int(rm.group(1))
    rng = re.search(r"for _ in range\((\d+)\):", _src(by[CELL_LEN_RANGE]))
    if not rng or int(rng.group(1)) != R:
        out.append(f"R печатается {R}, а range в {CELL_LEN_RANGE} = {rng.group(1) if rng else None}")
    p_print = float(p_s)
    k = round(p_print * (R + 1)) - 1
    p = (k + 1) / (R + 1)
    if round(p, 3) != p_print:
        out.append(f"p_print {p_s} не совпадает с (k+1)/(R+1) = {p:.5f} при R={R}")
    sd = math.sqrt(p * (1 - p) / R)
    if mcse_s != f"{sd:#.3g}":
        out.append(f"MCSE печатается {mcse_s!r}, ожидается {format(sd, '#.3g')!r} (точное {sd:.6f})")
    if z_s != f"{(p - 0.05) / sd:.1f}":
        out.append(f"зазор печатается {z_s!r}, ожидается {format((p - 0.05) / sd, '.1f')!r}")
    if round((p_print - 0.05) / float(mcse_s), 1) != float(z_s):
        out.append(f"зазор по печатным числам {round((p_print - 0.05) / float(mcse_s), 1)} != {z_s}")
    row = _row(_data(by[CELL_TABLE], "text/plain"), "Список и мэтчинг, признаки предпериода")
    if row.split()[-1] != p_s:
        out.append(f"p в stream {p_s} != p в таблице {row.split()[-1]} ({CELL_TABLE})")
    if "mcse_p:#.3g" not in _src(by[CELL_MCSE]) or "mcse_p:.3f" in _src(by[CELL_MCSE]):
        out.append("в source q06-p3-mcse нет формата mcse_p:#.3g")
    return out


def _unconfirmed_086(nb):
    by = _by_id(nb)
    toks = TOKEN_RE.findall(_src(by[CELL_MD]))
    srcs = [by[k] for k in (CELL_TABLE, CELL_MCSE, CELL_NULL)]
    return set(numcheck.unconfirmed(toks, srcs, ("id", "pct")))


def _inv3_violations(nb, base_nb):
    by, bby = _by_id(nb), _by_id(base_nb)
    out = []
    s = _stream(by[CELL_MCSE])
    m = STREAM_RE.search(s)
    if not m:
        return ["нет строки MCSE в stream q06-p3-mcse"]
    M, Z = m.group(2), m.group(3)
    md = _src(by[CELL_MD])
    if f"равна {M} (ячейка выше)" not in md:
        out.append(f"в {CELL_MD} нет «равна {M} (ячейка выше)»")
    if f"на {Z} MCSE" not in md:
        out.append(f"в {CELL_MD} нет «на {Z} MCSE»")
    if "равна 0.027 (" in md:
        out.append(f"в {CELL_MD} остался «равна 0.027 (»")
    new = _unconfirmed_086(nb) - _unconfirmed_086(base_nb)
    if new:
        out.append(f"числа {CELL_MD}, не подтверждённые выводами П3: {sorted(new)}")
    if _src(by[CELL_088]) != _src(bby[CELL_088]):
        out.append(f"source {CELL_088} отличается от BASE")
    return out


def _inv4_violations(base_nb, rev_nb):
    out = []
    bids = [_cid(c) for c in base_nb["cells"]]
    rids = [_cid(c) for c in rev_nb["cells"]]
    if bids != rids:
        out.append("порядок или число ячеек изменились")
    bby, rby = _by_id(base_nb), _by_id(rev_nb)
    diffs = set()
    for cid in bids:
        if cid not in rby:
            out.append(f"ячейка {cid} пропала")
            continue
        for f in ("cell_type", "source", "outputs", "execution_count", "metadata"):
            a = json.dumps(bby[cid].get(f), sort_keys=True, ensure_ascii=False)
            b = json.dumps(rby[cid].get(f), sort_keys=True, ensure_ascii=False)
            if a != b:
                diffs.add((cid, f))
    if diffs != EXPECTED_P3_DIFF:
        out.append(f"различия по (id, поле) {sorted(diffs)} != ожидаемых {sorted(EXPECTED_P3_DIFF)}")
    return out


def _inv5_violations(adr_text, progress_text):
    out = []
    if "### Q24" not in adr_text:
        return ["в ADR нет заголовка ### Q24"]
    sec = adr_text[adr_text.index("### Q24"):]
    for need in ("numpy 2.5.5", "#.3g", "0.842"):
        if need not in sec:
            out.append(f"раздел ### Q24 ADR без «{need}»")
    if "исход б" not in sec.casefold():
        out.append("раздел ### Q24 ADR без «исход Б» (без учёта регистра)")
    if "versions/3" not in sec and "v3" not in sec:
        out.append("раздел ### Q24 ADR без упоминания кеша v3")
    if not any(ln.startswith("- Q24") for ln in progress_text.splitlines()):
        out.append("в docs/PROGRESS.md нет строки, начинающейся с «- Q24»")
    return out


def _inv6_violations(nb, raw_text, base_nb):
    out = []
    by, bby = _by_id(nb), _by_id(base_nb)
    plain = _data(by[CELL_TABLE], "text/plain")
    row = _row(plain, "Первая волна: пилот и контроль")
    if row.split()[-1] != "0.842":
        out.append(f"p «Первая волна» в text/plain = {row.split()[-1]}, ожидается 0.842")
    html = _data(by[CELL_TABLE], "text/html")
    rows = re.findall(r"<tr[^>]*>.*?</tr>", html, re.S)
    hit = [r for r in rows if "Первая волна" in r]
    if not hit or "<td>0.842</td>" not in hit[0]:
        out.append("в text/html строке «Первая волна» нет <td>0.842</td>")
    if "0.832" in raw_text:
        out.append("подстрока 0.832 есть в файле П3")
    b_plain = _data(bby[CELL_TABLE], "text/plain").splitlines()
    n_plain = plain.splitlines()
    if [l for l in n_plain if not l.startswith("Первая волна")] != \
       [l for l in b_plain if not l.startswith("Первая волна")]:
        out.append("text/plain: строки кроме «Первая волна» отличаются от BASE")
    b_rows = [r for r in re.findall(r"<tr[^>]*>.*?</tr>", _data(bby[CELL_TABLE], "text/html"), re.S)
              if "Первая волна" not in r]
    n_rows = [r for r in rows if "Первая волна" not in r]
    if b_rows != n_rows:
        out.append("text/html: строки кроме «Первая волна» отличаются от BASE")
    return out


# ---------------------------------------------------------------- INV-1 (исполняемость, slow)

KAGGLE_SRC = r'''
import os
from pathlib import Path as _P
_CACHE = _P(os.path.expanduser("~")) / ".cache/kagglehub/datasets/pratyushakar/rossmann-store-sales/versions/3"
try:
    import kagglehub as _kh
except ImportError:
    _kh = None
if _kh is not None:
    def _dataset_download(handle, *a, **k):
        if handle == "pratyushakar/rossmann-store-sales":
            return str(_CACHE)
        raise RuntimeError(f"тест Q24: подмена только для Rossmann, запрошено {handle!r}")
    _kh.dataset_download = _dataset_download
'''


@pytest.mark.slow
def test_inv_1_head_runs_offline_on_kaggle_cache_v3_outputs_match(tmp_path):
    """INV-1 (исполняемость, slow): HEAD-копия П3 исполняется через nbclient в .venv-tests без ошибок при
    заблокированной сети; kagglehub подменён во временной копии на кеш Rossmann v3 (Р1.1); source cell-006
    копии байтово равен HEAD; для каждой code-ячейки stdout, stderr и text/plain совпадают с сохранёнными,
    число картинок совпадает. Без кеша v3 — skip с причиной, без обращения к сети."""
    assert ".venv-tests" in sys.executable, f"тест должен идти из .venv-tests: {sys.executable}"
    train, store = KAGGLE_CACHE / "train.csv", KAGGLE_CACHE / "store.csv"
    if not (train.is_file() and store.is_file()):
        pytest.skip(f"нет локального кеша kagglehub Rossmann v3: {KAGGLE_CACHE}; "
                    "INV-1 требует офлайн-кеш, сеть не используется")
    import nbformat

    head_bytes = _git_bytes("show", f"HEAD:{NB}")
    work = tmp_path / "p3"
    shutil.copytree(ROOT / P3_DIR, work)
    (work / "practice.ipynb").write_bytes(head_bytes)
    netdir = tmp_path / "netblock"
    netdir.mkdir()
    (netdir / "sitecustomize.py").write_text(NET_BLOCK_SRC + KAGGLE_SRC, encoding="utf-8")
    sc = (netdir / "sitecustomize.py").read_text(encoding="utf-8")
    assert NET_BLOCK_SRC.strip() in sc, "в sitecustomize копии нет блокировки сети"
    assert "versions/3" in sc and "pratyushakar/rossmann-store-sales" in sc, "нет подмены на кеш v3"

    head_nb = json.loads(head_bytes.decode("utf-8"))
    copy_nb = json.loads((work / "practice.ipynb").read_bytes().decode("utf-8"))
    assert _src(_by_id(copy_nb)[CELL_006]) == _src(_by_id(head_nb)[CELL_006]), "cell-006 в копии != HEAD"

    nb = nbformat.read(work / "practice.ipynb", 4)
    path = os.path.dirname(sys.executable) + os.pathsep + os.environ.get("PATH", "")
    # backend=None: без Agg, иначе inline-картинки не пишутся
    run = execute_notebook(nb, cwd=work, backend=None, cell_timeout=900, total_timeout=2400,
                           extra_env={"PYTHONPATH": str(netdir), "PATH": path})
    n_code, mism, (ir, ib) = _compare_runs(head_nb["cells"], run.cells)
    errs = [_cid(c) for c in run.cells if c.get("cell_type") == "code"
            for o in c.get("outputs", []) if o.get("output_type") == "error"]
    print(f"\ncode-ячеек: {n_code}; расхождений: {len(mism)}; картинок HEAD/прогон: {ir}/{ib}")
    assert not errs, f"ячейки с ошибками: {errs}"
    assert n_code > 0
    assert ib == ir, f"картинки: HEAD {ir}, прогон {ib}"
    assert not mism, f"расхождения с HEAD ({len(mism)}): " + "; ".join(
        f"{cid} [{key}] HEAD={str(a)[:200]!r} RUN={str(b)[:200]!r}" for cid, key, a, b in mism[:5])


# ---------------------------------------------------------------- INV-2

def test_inv_2_rev_stream_mcse_matches_formula_and_gap():
    """INV-2 (контентный, REV): stream q06-p3-mcse печатает p, MCSE и зазор, согласованные по формуле
    (R = range в cell-085 = 100, p = (k+1)/(R+1), MCSE = sqrt(p(1−p)/R) в формате #.3g, зазор пересчитан);
    p совпадает с таблицей cell-085; source содержит mcse_p:#.3g."""
    assert _inv2_violations(_nb(REV)) == []


def test_inv_2_detector_fails_on_base():
    """Детектор INV-2: на BASE (`.3f`, печать «MCSE 0.027») проверка обязана находить нарушение."""
    v = _inv2_violations(_nb(BASE))
    print(f"\nдетектор BASE: {v}")
    assert v, "детектор INV-2 не сработал на BASE"


# ---------------------------------------------------------------- INV-3

def test_inv_3_rev_markdown_uses_printed_mcse_and_gap():
    """INV-3 (контентный, REV): cell-086 содержит «равна M (ячейка выше)» и «на Z MCSE» с M, Z из stream
    q06-p3-mcse (ожидаемо 0.0270 и 1.1); «равна 0.027 (» отсутствует; числа cell-086 подтверждаются выводами
    cell-085/q06-p3-mcse/cell-087 (tests/numcheck.py; ни одного нового неподтверждённого по сравнению с BASE);
    source cell-088 равен BASE."""
    rev, base = _nb(REV), _nb(BASE)
    assert _inv3_violations(rev, base) == []
    assert "равна 0.0270 (ячейка выше)" in _src(_by_id(rev)[CELL_MD])


def test_inv_3_detector_fails_on_base():
    """Детектор INV-3: на BASE в cell-086 «равна 0.027 (» — проверка обязана падать."""
    base = _nb(BASE)
    v = _inv3_violations(base, base)
    print(f"\nдетектор BASE: {v}")
    assert any("равна 0.027 (" in x or "нет «равна" in x for x in v), f"детектор INV-3 не сработал: {v}"


# ---------------------------------------------------------------- INV-4

def test_inv_4_q24_commits_touch_only_allowed_files():
    """INV-4 (структурный): файлы коммитов «Q24:» входят в белый список Границ спеки (ноутбук П3, ADR 0024,
    PROGRESS, BACKLOG, specs/Q24.md, reports/*-Q24.md, tests/test_Q24.py, tests/README.md)."""
    bad = {}
    for c in _q24_commits():
        files = _git("show", "--name-only", "--format=", c).split("\n")
        extra = [f for f in files if f and f not in Q24_ALLOWED and not any(p.match(f) for p in Q24_ALLOWED_PATTERNS)]
        if extra:
            bad[c[:7]] = extra
    assert not bad, f"файлы вне белого списка: {bad}"


def test_inv_4_p3_cell_diff_is_exactly_expected_and_format_kept():
    """INV-4 (структурный): в П3 по (id, поле) BASE→REV различия ровно {source/outputs q06-p3-mcse,
    source cell-086, outputs cell-085}; число и порядок ячеек прежние; execution_count и metadata прежние;
    файл REV канонически сериализован (json.dumps(indent=1, ensure_ascii=False) + "\\n" побайтно)."""
    base_raw = _show(BASE, NB)
    rev_raw = _show(REV, NB)
    assert _inv4_violations(json.loads(base_raw), json.loads(rev_raw)) == []
    assert json.dumps(json.loads(rev_raw), indent=1, ensure_ascii=False) + "\n" == rev_raw


def test_inv_4_detector_fails_on_base():
    """Детектор INV-4: BASE→BASE не содержит ожидаемых правок — проверка обязана падать."""
    base = _nb(BASE)
    v = _inv4_violations(base, base)
    print(f"\nдетектор BASE: {v}")
    assert v, "детектор INV-4 не сработал"


# ---------------------------------------------------------------- INV-5

def test_inv_5_adr_q24_section_and_progress_line():
    """INV-5 (структурный): ADR 0024 на REV содержит ### Q24 с «numpy 2.5.5», «#.3g», «исход Б», «0.842»,
    упоминание кеша v3; docs/PROGRESS.md содержит строку, начинающуюся с «- Q24»."""
    adr = _show(REV, ADR)
    prog = _show(REV, PROGRESS)
    assert _inv5_violations(adr, prog) == []


def test_inv_5_detector_fails_on_base():
    """Детектор INV-5: на BASE нет раздела ### Q24 и строки «- Q24» — проверка обязана падать."""
    v = _inv5_violations(_show(BASE, ADR), _show(BASE, PROGRESS))
    print(f"\nдетектор BASE: {v}")
    assert v, "детектор INV-5 не сработал на BASE"


# ---------------------------------------------------------------- INV-6

def test_inv_6_table_first_row_p_0842_other_rows_unchanged():
    """INV-6 (контентный, REV): в text/plain и text/html cell-085 строка «Первая волна» имеет p 0.842; подстроки
    0.832 нет во всём файле П3; остальные строки text/plain и text/html побайтно равны BASE."""
    rev, base = _nb(REV), _nb(BASE)
    assert _inv6_violations(rev, _show(REV, NB), base) == []


def test_inv_6_detector_fails_on_base():
    """Детектор INV-6: на BASE первая строка p = 0.832 и подстрока 0.832 есть — проверка обязана падать."""
    base = _nb(BASE)
    v = _inv6_violations(base, _show(BASE, NB), base)
    print(f"\nдетектор BASE: {v}")
    assert v, "детектор INV-6 не сработал на BASE"
