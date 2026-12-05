"""Тесты B12a: формат «Проверьте себя» + «Задание» в лекциях 01–04 (ADR 0013). INV-1…INV-7 из specs/B12a.md.

Объекты проверки:
- Коммиты задачи — тема начинается с «B12a:». NB_COMMITS — коммиты «B12a:», меняющие *.ipynb.
  BASE = родитель первого из них, REV = последний (env B12A_REV переопределяет). Конвенция tests/README.md.
- Файлы задачи — объединение файлов коммитов «B12a:» против их родителей (не диапазон BASE..REV).
- INV-1…INV-6 — состояние REV. INV-7 — файлы BASE == REV (регрессия) и сборка сайта (рабочее дерево).
- Ноутбуки парсятся через json.loads(git show REV:path), без nbformat. Сети нет.
- INV-4: code-ячейки b12a-*-task исполняются как отдельные скрипты: sys.executable -I во временной папке,
  MPLBACKEND=Agg, таймаут 10 с. Тесты НЕ помечены slow (указание формана: ~1.3 с на ячейку);
  в спеке INV-4 помечен slow — расхождение записано в отчёте тестера.
- Поздние правки (Q17, ADR 0028): `LATER_EDITS` — ячейки, чей сохранённый вывод/разбор обновлён коммитом
  «<задача>:» после B12a (дрейф вывода при смене окружения). Для INV-4 (сохранённый stdout) и INV-5 (разбор)
  берётся версия ячейки из последнего такого коммита, достижимого из B12A_LATER_FROM (по умолчанию HEAD), если REV —
  его предок; исходник для запуска и остальные инварианты — по-прежнему на REV. Сравнение строгое, без допуска.
- Детекторы переиспользованы копией констант из test_B01 (OLD), test_B03 (LINK_A), test_B04 (RA, RB).
  Тестовые модули не импортируют друг друга.
"""
import ast
import functools
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
C1 = "1. Дизайн и анализ экспериментов"
LECTURES = ["01", "02", "03", "04"]
LEC_DIR = {
    "01": f"{C1}/01. Статистика в Python. Бутстрап",
    "02": f"{C1}/02. Введение в тестирование гипотез и дизайн AB",
    "03": f"{C1}/03. Метрики и доверие к тесту",
    "04": f"{C1}/04. Множественное тестирование гипотез",
}
LEC = {k: f"{v}/lecture.ipynb" for k, v in LEC_DIR.items()}
README = {k: f"{v}/README.md" for k, v in LEC_DIR.items()}
ADR = "docs/decisions/0013-b12-self-check-format.md"
HOURS_CANON = "tests/hours_canon.py"
PLAN = "PLAN.md"
COURSE_README = f"{C1}/README.md"

ALLOWED_FILE_RES = [re.compile("^" + re.escape(LEC[k]) + "$") for k in LECTURES] + [
    re.compile(r"^docs/decisions/0013-b12-self-check-format\.md$"),
    re.compile(r"^(docs/PROGRESS\.md|IMPROVEMENT-BACKLOG\.md|specs/B12a\.md|tests/test_B12a\.py|tests/README\.md)$"),
    re.compile(r"^reports/.*B12a.*$"),
]

# Порядок новых ячеек (спека, раздел «Требуемый результат»)
NEW_IDS = {
    "01": ["b12a-01-check", "b12a-01-task-md", "b12a-01-task", "b12a-01-task-review"],
    "02": ["b12a-02-check", "b12a-02-task-md", "b12a-02-task", "b12a-02-task-review"],
    "03": ["b12a-03-task-md", "b12a-03-task", "b12a-03-task-review"],
    "04": ["b12a-04-check", "b12a-04-task-md", "b12a-04-task", "b12a-04-task-review"],
}
CHECK_NB = ["01", "02", "04"]
CHECK_ID = {k: f"b12a-{k}-check" for k in CHECK_NB}
TASK_ID = {k: f"b12a-{k}-task" for k in LECTURES}

# Детекторы (копии констант из tests/test_B01.py, test_B03.py, test_B04.py)
OLD = r"(?:1\.0[1-8]|2\.0[1-9]|2\.1[01]|3\.0[12])"
OLD_RE = re.compile(r"(?<![\d.,])" + OLD + r"(?![\d%])")
LINK_A = re.compile(r"(?i)(лекци|заняти|практик|семинар)\w*\s+\[?(\d\d|П\d)(?!\d)")
RA = re.compile(r"(?i)(незначим\w*|не\s+значим\w*|значимо\s+не\s+измен\w*)")
RB = re.compile(r"(?i)(безопасн\w*|не\s+ухудшил\w*|вреда\s+нет|никакого\s+вреда|всё\s+выполнено)")

NUM = re.compile(r"\d+(?:[.,]\d+)?")
W = {"0", "1", "2", "95"}
DONE = "Все проверки пройдены"
ALLOWED_IMPORTS = {"numpy", "scipy", "math"}


# ---------------------------------------------------------------- git / ноутбуки
def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", check=True).stdout


def _task_commits():
    rows = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H\t%s").splitlines()]
    return [h for h, s in rows if s.startswith("B12a:")]


def _files_of(commit):
    return set(_git("show", "--name-only", "--format=", commit).splitlines())


COMMITS = _task_commits()
assert COMMITS, "нет коммитов с темой «B12a:»"
NB_COMMITS = [h for h in COMMITS if any(p.endswith(".ipynb") for p in _files_of(h))]
assert NB_COMMITS, "нет коммитов «B12a:», меняющих *.ipynb"
BASE = f"{NB_COMMITS[0]}^"
REV = os.environ.get("B12A_REV", NB_COMMITS[-1])


def _nb(rev, path):
    return json.loads(_git("show", f"{rev}:{path}"))


def _j(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _src(c):
    return _j(c.get("source", ""))


def _cid(c):
    return c.get("metadata", {}).get("id") or c.get("id")


def _cells(rev, k):
    return _nb(rev, LEC[k])["cells"]


def _is_new(c):
    return str(_cid(c) or "").startswith("b12a-")


def _find(cells, cid):
    hits = [c for c in cells if _cid(c) == cid]
    assert len(hits) == 1, f"ячеек с id {cid!r}: {len(hits)}, ожидалась одна"
    return hits[0]


def _check_text(k):
    return _src(_find(_cells(REV, k), CHECK_ID[k]))


def _new_md(k):
    """Новые markdown-ячейки занятия k на REV (check, task-md, task-review)."""
    return [c for c in _cells(REV, k) if _is_new(c) and c["cell_type"] == "markdown"]


def _task_src(k):
    return _src(_find(_cells(REV, k), TASK_ID[k]))


LATER_FROM = os.environ.get("B12A_LATER_FROM", "HEAD")  # Q17: дрейф вывода после смены окружения, ADR 0028
# Q17: дрейф вывода после смены окружения, ADR 0028
LATER_EDITS = {("02", "b12a-02-task"): "Q17", ("02", "b12a-02-task-review"): "Q17"}


def _later_commit(k, task):  # Q17: дрейф вывода после смены окружения, ADR 0028
    """Последний коммит, достижимый из LATER_FROM, с темой, начинающейся с «<task>:», меняющий LEC[k]; если
    REV не его предок (или коммита нет) — None."""
    rows = [ln.split("\t", 1) for ln in _git("log", "--format=%H\t%s", LATER_FROM, "--", LEC[k]).splitlines()]
    shas = [h for h, s in rows if s.startswith(f"{task}:")]  # Q17: фильтр по теме (%s), не --grep
    if not shas:  # Q17
        return None
    ok = subprocess.run(["git", "merge-base", "--is-ancestor", REV, shas[0]], cwd=ROOT).returncode == 0  # Q17
    return shas[0] if ok else None  # Q17


def _effective_cell(k, cid):  # Q17: дрейф вывода после смены окружения, ADR 0028
    """Ячейка cid занятия k: поздняя версия из LATER_EDITS, если применима, иначе версия на REV."""
    task = LATER_EDITS.get((k, cid))  # Q17
    sha = _later_commit(k, task) if task else None  # Q17
    return _find(_cells(sha or REV, k), cid)  # Q17


def _task_saved_stdout(k):
    c = _effective_cell(k, TASK_ID[k])  # Q17: вывод из эффективной ячейки (LATER_EDITS)
    return "".join(_j(o.get("text", "")) for o in c.get("outputs", []) if o.get("output_type") == "stream")


def _num_tokens(s):
    return set(NUM.findall(s))


# ---------------------------------------------------------------- INV-1
@pytest.mark.parametrize("k", LECTURES)
def test_inv_1_non_b12a_cells_equal_base(k):
    """INV-1: после удаления ячеек b12a список id REV равен списку id BASE, и каждая ячейка совпадает
    с ячейкой BASE на той же позиции (dict)."""
    base = _cells(BASE, k)
    rev = [c for c in _cells(REV, k) if not _is_new(c)]
    assert [_cid(c) for c in rev] == [_cid(c) for c in base], "список id без b12a отличается от BASE"
    diff = [i for i, (a, b) in enumerate(zip(rev, base)) if a != b]
    assert not diff, f"ячейки, отличающиеся от BASE (позиции без b12a): {diff[:10]}"


@pytest.mark.parametrize("k", LECTURES)
def test_inv_1_positions_of_new_cells(k):
    """INV-1: новые ячейки стоят в местах из спеки. 01, 02, 04 — в конце (после последней ячейки BASE),
    03 — между gen066 («## Итоги») и gen067 («## Источники»)."""
    base, rev = _cells(BASE, k), _cells(REV, k)
    ids = [_cid(c) for c in rev]
    new = NEW_IDS[k]
    assert len(rev) == len(base) + len(new), f"число ячеек {len(rev)}, ожидалось {len(base) + len(new)}"
    if k == "03":
        b_ids = [_cid(c) for c in base]
        p = b_ids.index("gen066")
        assert "## Итоги" in _src(base[p]), "gen066 — не «## Итоги»"
        assert "## Источники" in _src(base[p + 1]), "следующая за gen066 — не «## Источники»"
        assert ids[p + 1:p + 1 + len(new)] == new, f"блок b12a не стоит между gen066 и gen067: {ids[p:p + 5]}"
        assert ids[p + 1 + len(new)] == "gen067", "gen067 не сразу после блока b12a"
    else:
        assert ids[-len(new):] == new, f"хвост ячеек {ids[-len(new):]}, ожидался {new}"
        last = base[-1]
        if k == "01":
            assert _cid(last) == "C6rd9g1HTV8a", "последняя ячейка BASE — не C6rd9g1HTV8a"
        elif k == "02":
            assert "### Итоги" in _src(last), "последняя ячейка BASE — не «### Итоги»"
        else:
            assert "В полной версии правила Spotify" in _src(last) and "## Заключение" in _src(last), \
                "последняя ячейка BASE — не блок Spotify + «## Заключение»"


@pytest.mark.parametrize("k", LECTURES)
def test_inv_1_new_cells_format(k):
    """INV-1: новые ячейки есть ровно по одной; metadata.id == top-level id; у code — execution_count null
    и один stream/stdout в outputs; тип: -task — code, остальные — markdown."""
    rev = _cells(REV, k)
    for cid in NEW_IDS[k]:
        c = _find(rev, cid)
        assert c.get("metadata", {}).get("id") == cid and c.get("id") == cid, f"{cid}: id не совпадает"
        if cid.endswith("-task"):
            assert c["cell_type"] == "code", f"{cid}: тип {c['cell_type']}, ожидался code"
            assert c.get("execution_count") is None, f"{cid}: execution_count не null"
            outs = c.get("outputs", [])
            assert len(outs) == 1 and outs[0].get("output_type") == "stream" and outs[0].get("name") == "stdout", \
                f"{cid}: outputs {[o.get('output_type') for o in outs]}"
        else:
            assert c["cell_type"] == "markdown", f"{cid}: тип {c['cell_type']}, ожидался markdown"


@pytest.mark.parametrize("k", LECTURES)
def test_inv_1_notebook_metadata_nbformat_equal(k):
    """INV-1: nb['metadata'], nbformat, nbformat_minor совпадают с BASE."""
    base, rev = _nb(BASE, LEC[k]), _nb(REV, LEC[k])
    for key in ("metadata", "nbformat", "nbformat_minor"):
        assert rev.get(key) == base.get(key), f"{key} изменён: BASE {base.get(key)!r}, REV {rev.get(key)!r}"


def test_inv_1_task_commit_files_within_allowed():
    """INV-1: файлы коммитов «B12a:» (против родителей) ⊂ «Можно менять» из спеки; все четыре ноутбука затронуты."""
    files = set()
    for h in COMMITS:
        files |= _files_of(h)
    bad = sorted(p for p in files if not any(r.match(p) for r in ALLOWED_FILE_RES))
    assert not bad, f"файлы вне разрешённого списка: {bad}"
    missing = [LEC[k] for k in LECTURES if LEC[k] not in files]
    assert not missing, f"ноутбуки, которых нет в коммитах B12a: {missing}"


# ---------------------------------------------------------------- INV-2
@pytest.mark.parametrize("k", CHECK_NB)
def test_inv_2_header_and_four_situations_in_order(k):
    """INV-2: первая строка ячейки check — «## Проверьте себя»; ровно 4 «**Ситуация k.**», k = 1..4 по порядку."""
    t = _check_text(k)
    assert t.split("\n")[0] == "## Проверьте себя", f"первая строка: {t.split(chr(10))[0]!r}"
    nums = re.findall(r"\*\*Ситуация ([1-4])\.\*\*", t)
    assert nums == ["1", "2", "3", "4"], f"найдены ситуации {nums}"


@pytest.mark.parametrize("k", CHECK_NB)
def test_inv_2_details_summary_counts(k):
    """INV-2: ровно 4 <details>, 4 </details>, 4 <summary>Ответ</summary>."""
    t = _check_text(k)
    got = {"<details>": t.count("<details>"), "</details>": t.count("</details>"),
           "<summary>Ответ</summary>": t.count("<summary>Ответ</summary>")}
    assert all(v == 4 for v in got.values()), f"счётчики: {got}"


@pytest.mark.parametrize("k", CHECK_NB)
def test_inv_2_one_pair_between_consecutive_situations(k):
    """INV-2: между k-й и (k+1)-й «Ситуацией» (и после 4-й до конца ячейки) ровно одна пара <details>…</details>
    с одним <summary>Ответ</summary>, открывающий тег раньше закрывающего."""
    t = _check_text(k)
    starts = [m.start() for m in re.finditer(r"\*\*Ситуация [1-4]\.\*\*", t)]
    assert len(starts) == 4, f"ситуаций {len(starts)}"
    bounds = starts[1:] + [len(t)]
    for i, (s, e) in enumerate(zip(starts, bounds), 1):
        seg = t[s:e]
        n_open, n_close = seg.count("<details>"), seg.count("</details>")
        assert n_open == 1 and n_close == 1, f"ситуация {i}: <details> {n_open}, </details> {n_close}"
        assert seg.index("<details>") < seg.index("</details>"), f"ситуация {i}: </details> раньше <details>"
        assert seg.count("<summary>Ответ</summary>") == 1, f"ситуация {i}: нет одного <summary>Ответ</summary>"


@pytest.mark.parametrize("k", CHECK_NB)
def test_inv_2_one_typical_error_line_per_pair(k):
    """INV-2: внутри каждой из 4 пар <details> ровно одна строка с «**Типичная ошибка:**»."""
    details = re.findall(r"<details>(.*?)</details>", _check_text(k), re.S)
    assert len(details) == 4, f"пар <details>: {len(details)}"
    for i, d in enumerate(details, 1):
        n_lines = sum(1 for ln in d.splitlines() if "**Типичная ошибка:**" in ln)
        n_sub = d.count("**Типичная ошибка:**")
        assert n_lines == 1 and n_sub == 1, f"пара {i}: строк {n_lines}, вхождений {n_sub}"


def test_inv_2_03_reference_cells_and_no_check_block():
    """INV-2 (03): эталон формата — не меньше 3 ячеек с «### Проверьте себя», в каждой <details> и
    <summary>Ответ</summary>; блока b12a-03-check нет (спека: в 03 только задание)."""
    cells = _cells(REV, "03")
    refs = [c for c in cells if re.search(r"(?m)^### Проверьте себя", _src(c))]
    assert len(refs) >= 3, f"ячеек «### Проверьте себя»: {len(refs)}"
    for c in refs:
        t = _src(c)
        assert "<details>" in t and "<summary>Ответ</summary>" in t, f"в ячейке {_cid(c)} нет <details>/<summary>"
    assert not any(_cid(c) == "b12a-03-check" for c in cells), "в 03 появился блок b12a-03-check"


# ---------------------------------------------------------------- INV-3
# (занятие, номер ситуации) -> список групп; группа выполнена, если найдено хотя бы одно её слово
KEYWORDS = {
    ("01", 1): [["Монте-Карло"], ["\\sqrt{n}"]],
    ("01", 2): [["пользовател"], ["занижа"]],
    ("01", 3): [["процедур"], ["априорн"]],
    ("01", 4): [["дисперси"], ["покрыти"]],
    ("02", 1): [["при условии"], ["априорн"]],
    ("02", 2): [["последовательн"], ["α", "\\alpha"]],
    ("02", 3): [["доверительн"], ["MDE"]],
    ("02", 4): [["χ²", "хи-квадрат"], ["причин"]],
    ("04", 1): [["семейств"], ["FWER"]],
    ("04", 2): [["FDR"], ["PRDS"]],
    ("04", 3): [["Буля"], ["любой зависимост"]],
    ("04", 4): [["мощност"], ["non-inferiority"]],
}


@pytest.mark.parametrize("k,i", list(KEYWORDS), ids=[f"{k}-{i}" for k, i in KEYWORDS])
def test_inv_3_keywords_in_detail_block(k, i):
    """INV-3: в i-м <details> check занятия k (без учёта регистра) есть каждая группа ключевых слов из таблицы."""
    details = re.findall(r"<details>(.*?)</details>", _check_text(k), re.S)
    assert len(details) == 4, f"пар <details>: {len(details)}"
    block = details[i - 1]
    missing = [group for group in KEYWORDS[(k, i)]
               if not any(re.search(re.escape(alt), block, re.I) for alt in group)]
    assert not missing, f"в ответе {k}·{i} не найдены группы: {missing}"


# ---------------------------------------------------------------- INV-4 (исполнение code-ячеек задания)
def _run_script(src, workdir, timeout=10):
    path = Path(workdir) / "task.py"
    path.write_text(src, encoding="utf-8")
    env = {**os.environ, "MPLBACKEND": "Agg"}
    try:
        p = subprocess.run([sys.executable, "-I", str(path)], cwd=workdir, env=env, capture_output=True,
                           text=True, encoding="utf-8", timeout=timeout)
        return {"rc": p.returncode, "out": p.stdout, "err": p.stderr, "timeout": False}
    except subprocess.TimeoutExpired as e:
        return {"rc": None, "out": e.stdout or "", "err": e.stderr or "", "timeout": True}


@functools.lru_cache(maxsize=None)
def _two_runs(k):
    src = _task_src(k)
    with tempfile.TemporaryDirectory() as d:
        return _run_script(src, d), _run_script(src, d)


@functools.lru_cache(maxsize=None)
def _mutated_run(k, fname):
    tree = ast.parse(_task_src(k))
    hit = False
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == fname:
            node.body = [ast.Return(value=ast.Constant(value=None))]
            hit = True
    assert hit, f"функции {fname} нет в ячейке {TASK_ID[k]}"
    code = ast.unparse(tree)
    with tempfile.TemporaryDirectory() as d:
        return _run_script(code, d)


def _task_functions(k):
    tree = ast.parse(_task_src(k))
    return [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]


@pytest.mark.parametrize("k", LECTURES)
def test_inv_4_exit_zero_within_timeout(k):
    """INV-4: отдельный запуск task-ячейки (python -I, MPLBACKEND=Agg, таймаут 10 с) завершается с кодом 0."""
    r1, _ = _two_runs(k)
    assert not r1["timeout"], "таймаут 10 с"
    assert r1["rc"] == 0, f"код {r1['rc']}; stderr:\n{r1['err'][-1500:]}"


@pytest.mark.parametrize("k", LECTURES)
def test_inv_4_asserts_imports_seed_and_done_line(k):
    """INV-4: ≥ 2 assert (ast); импорты ⊂ {numpy, scipy, math}; есть default_rng(SEED_B12A_; stdout
    оканчивается строкой «Все проверки пройдены»."""
    src = _task_src(k)
    tree = ast.parse(src)
    n_assert = sum(isinstance(n, ast.Assert) for n in ast.walk(tree))
    assert n_assert >= 2, f"assert: {n_assert}"
    roots = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            roots |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            assert n.level == 0, "относительный импорт"
            roots.add(n.module.split(".")[0])
    assert roots <= ALLOWED_IMPORTS, f"лишние импорты: {roots - ALLOWED_IMPORTS}"
    assert "default_rng(SEED_B12A_" in src, "нет default_rng(SEED_B12A_…)"
    r1, _ = _two_runs(k)
    lines = [ln for ln in r1["out"].splitlines() if ln.strip()]
    assert lines and lines[-1] == DONE, f"последняя строка stdout: {lines[-1:]!r}"


@pytest.mark.parametrize("k", LECTURES)
def test_inv_4_deterministic_two_runs(k):
    """INV-4: два прогона дают одинаковый stdout."""
    r1, r2 = _two_runs(k)
    assert r1["rc"] == 0 and r2["rc"] == 0, f"коды {r1['rc']}, {r2['rc']}"
    assert r1["out"] == r2["out"], "stdout двух прогонов различается"


@pytest.mark.parametrize("k", LECTURES)
def test_inv_4_saved_output_equals_fresh_stdout(k):
    """INV-4: сохранённый outputs[0].text ячейки в REV равен свежему stdout."""
    r1, _ = _two_runs(k)
    saved = _task_saved_stdout(k)
    assert saved == r1["out"], f"сохранённый вывод:\n{saved!r}\nсвежий:\n{r1['out']!r}"


@pytest.mark.parametrize("key", [key for key in LATER_EDITS if key[1].endswith("-task")],  # Q17
                         ids=lambda key: f"{key[0]}-{key[1]}")
def test_inv_4_later_edits_keep_task_source(key):  # Q17: дрейф вывода после смены окружения, ADR 0028
    """Q17: если поздняя версия ячейки задания применена, её source побайтно равен source на REV
    (поздняя правка меняет только вывод)."""
    k, cid = key  # Q17
    sha = _later_commit(k, LATER_EDITS[key])  # Q17
    if sha is None:  # Q17
        pytest.skip("поздняя версия не применяется (REV не предок коммита или коммита нет)")  # Q17
    late = _find(_cells(sha, k), cid)  # Q17
    base = _find(_cells(REV, k), cid)  # Q17
    assert late["source"] == base["source"], f"source {cid} в {sha[:7]} отличается от REV"  # Q17


TASK_FUNCS = {
    "01": ["percentile_ci", "bootstrap_t_ci"],
    "02": ["sample_size_per_group", "rejection_rate"],
    "03": ["denominator_check"],
    "04": ["n_per_group", "decision_power"],
}


@pytest.mark.parametrize("k,fname", [(k, f) for k in LECTURES for f in TASK_FUNCS[k]],
                         ids=[f"{k}-{f}" for k in LECTURES for f in TASK_FUNCS[k]])
def test_inv_4_mutation_breaks_cell(k, fname):
    """INV-4 (защита): если тело проверяемой функции заменить на return None, ячейка не завершается с кодом 0
    (и это не SyntaxError из-за подмены). Список функций TASK_FUNCS сверяется с ячейкой."""
    assert _task_functions(k) == TASK_FUNCS[k], f"функции в ячейке {TASK_ID[k]}: {_task_functions(k)}"
    r = _mutated_run(k, fname)
    assert "SyntaxError" not in r["err"], "подмена дала синтаксическую ошибку, проверка не имеет силы"
    assert r["timeout"] or r["rc"] != 0, f"ячейка с {fname} → return None завершилась с кодом 0"


# ---------------------------------------------------------------- INV-5 (числа и детекторы)
@pytest.mark.parametrize("k", LECTURES)
def test_inv_5_task_review_numbers_subset(k):
    """INV-5: NUM-токены task-review ⊂ NUM(сохранённый stdout) ∪ NUM(source task) ∪ W."""
    review = _src(_effective_cell(k, f"b12a-{k}-task-review"))  # Q17: разбор из эффективной ячейки (LATER_EDITS)
    allowed = _num_tokens(_task_saved_stdout(k)) | _num_tokens(_task_src(k)) | W
    extra = sorted(_num_tokens(review) - allowed)
    assert not extra, f"числа в разборе без источника в выводе или исходнике: {extra}"


@pytest.mark.parametrize("k", LECTURES)
def test_inv_5_task_md_numbers_subset(k):
    """INV-5: NUM-токены task-md ⊂ NUM(source task) ∪ W."""
    md = _src(_find(_cells(REV, k), f"b12a-{k}-task-md"))
    allowed = _num_tokens(_task_src(k)) | W
    extra = sorted(_num_tokens(md) - allowed)
    assert not extra, f"числа в задании без источника в исходнике: {extra}"


@pytest.mark.parametrize("k", CHECK_NB)
def test_inv_5_check_details_numbers_subset_of_prefix(k):
    """INV-5: NUM-токены внутри каждого <details> ⊂ NUM-токены текста check до этого <details>
    (ситуации 1…k и их заголовки) ∪ W."""
    t = _check_text(k)
    for m in re.finditer(r"<details>(.*?)</details>", t, re.S):
        prefix = t[:m.start()]
        extra = sorted(_num_tokens(m.group(1)) - _num_tokens(prefix) - W)
        assert not extra, f"в <details> числа, не найденные в ситуации до него: {extra}"


@pytest.mark.parametrize("k", LECTURES)
def test_inv_5_no_old_numbering_in_new_md(k):
    """INV-5: в новых markdown-ячейках нет OLD-номеров (детектор test_B01)."""
    hits = [(m.group(0), _cid(c)) for c in _new_md(k) for m in OLD_RE.finditer(_src(c))]
    assert not hits, f"совпадения OLD: {hits}"


@pytest.mark.parametrize("k", LECTURES)
def test_inv_5_no_link_to_lesson_by_number_in_new_md(k):
    """INV-5: в новых markdown-ячейках нет ссылок на занятия по номеру (детектор test_B03)."""
    hits = [(m.group(0), _cid(c)) for c in _new_md(k) for m in LINK_A.finditer(_src(c))]
    assert not hits, f"совпадения LINK_A: {hits}"


@pytest.mark.parametrize("k", LECTURES)
def test_inv_5_no_paragraph_with_RA_and_RB(k):
    """INV-5: ни в одном абзаце новых markdown-ячеек одновременно нет RA и RB (детектор test_B04)."""
    bad = []
    for c in _new_md(k):
        for para in re.split(r"\n\s*\n", _src(c)):
            if RA.search(para) and RB.search(para):
                bad.append((_cid(c), para.strip()[:120]))
    assert not bad, f"абзацы с RA и RB: {bad}"


def test_inv_5_detector_selfcheck():
    """INV-5 (самопроверка): синтетическая строка «Ситуация 1 … 3.02 …» детектором OLD ловится;
    абзац «незначимо … безопасно» детектором B04 ловится."""
    synthetic = "**Ситуация 1.** Тест на 3.02 пользователя: ответ."
    assert OLD_RE.search(synthetic), "детектор OLD не поймал 3.02 в синтетической строке"
    synthetic_b04 = "Эффект незначим, поэтому фича безопасна."
    assert RA.search(synthetic_b04) and RB.search(synthetic_b04), "детектор RA/RB не сработал на синтетике"


# ---------------------------------------------------------------- INV-6 (ADR)
def test_inv_6_adr_exists_with_required_tokens():
    """INV-6: ADR 0013 есть на REV; содержит D1…D8 и подстроки «Проверьте себя», «Задание», «<details>»,
    «Типичная ошибка», «после итогов», «03»."""
    try:
        text = _git("show", f"{REV}:{ADR}")
    except subprocess.CalledProcessError:
        pytest.fail(f"нет {ADR} на REV")
    need = [f"D{i}" for i in range(1, 9)] + ["Проверьте себя", "Задание", "<details>", "Типичная ошибка",
                                              "после итогов", "03"]
    missing = [s for s in need if s not in text]
    assert not missing, f"в ADR нет подстрок: {missing}"


# ---------------------------------------------------------------- INV-7 (регрессия)
@pytest.mark.parametrize("path", [HOURS_CANON, PLAN, COURSE_README] + [README[k] for k in LECTURES])
def test_inv_7_frozen_files_equal_base(path):
    """INV-7: tests/hours_canon.py, README занятий 01–04, PLAN.md и README курса на REV равны BASE."""
    base = _git("show", f"{BASE}:{path}")
    rev = _git("show", f"{REV}:{path}")
    assert base == rev, f"{path} изменён относительно BASE"


def test_inv_7_site_build_exit_zero(built_site):
    """INV-7: python site/build_site.py (рабочее дерево) завершается с кодом 0."""
    p = built_site.proc
    assert p.returncode == 0, f"код {p.returncode}; stderr:\n{p.stderr[-1500:]}"
