"""Тесты Q17: дрейф сохранённых выводов после смены окружения (ADR 0028, ревизия Q17). INV-1…INV-7 из specs/Q17.md.

- Коммиты задачи — тема начинается с «Q17:» (фильтр по %s, не --grep). Q17_BASE — родитель первого такого коммита,
  меняющего лекцию 02; REV = последний коммит «Q17:», меняющий лекцию (V2; env Q17_REV переопределяет).
  Границы INV-7/R2-INV-6 проверяются на `Q17_INV7_REV` = последний коммит «Q17:» (Q31).
- Ноутбуки парсятся через json.loads(git show REV:path), без nbformat. Модули тестов друг друга не импортируют.
- INV-4 (исполняемая часть) запускает pytest tests/test_B12a.py в подпроцессе; INV-5 (весь не-slow набор) — slow.
- Ревизия 2 (лекция 06, gen032, tests/test_Q08.py): R2-INV-1…R2-INV-7 (`test_r2_inv_N_…`). R2_BASE — родитель первого
  коммита «Q17:», меняющего лекцию 06; вычисляется внутри тестов R2 (`_r2_base()`), а не на уровне модуля, чтобы
  отсутствие коммита роняло тесты R2, а не импорт модуля. R2-INV-6 дополняет INV-7 (ALLOWED и frozen расширены).
- Слой ENV-09 (ADR 0036 D7; перевыполнение ноутбуков): `LATER_EDITS` — ячейки, чьи выводы законно изменились после
  ревизии Q17 коммитом блока ENV-09a…e. Ячейки Q17 на HEAD сверяются с эффективной ячейкой (строгое ==): версия из
  самого позднего коммита задач цепочки Q17 + ENV-09a…e, достижимого из Q17_LATER_FROM (по умолчанию HEAD), если он
  новее ревизии; ячейка без записи — с ревизией. Защита записи: меняются только outputs и строка SEED, запись живая.
"""
import ast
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
LEC02 = f"{C1}/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb"
DIR06 = f"{C1}/06. Подбор уровня значимости и размера выборки теста"
NB06 = f"{DIR06}/lecture.ipynb"
README06 = f"{DIR06}/README.md"
GEN032 = "gen032"
TASK, REVIEW = "b12a-02-task", "b12a-02-task-review"
# L02-02a: узкий зарегистрированный alias только для переименования seed-переменной в задании лекции 02;
# для всех остальных ячеек сравнение Q17 остаётся строгим (==).
HEAD_ALIASES = {(LEC02, TASK): (("SEED_B12A_02", "SEED_TASK"),)}


def _alias_source(cell, path, cid):
    """Копия cell с заменой зарегистрированных подстрок source только для (LEC02, TASK); иначе cell как есть."""
    aliases = HEAD_ALIASES.get((path, cid))
    if not aliases:
        return cell
    m = json.loads(json.dumps(cell))
    s = m.get("source", "")
    if isinstance(s, list):
        s = "".join(s)
    for old, new in aliases:
        s = s.replace(old, new)
    m["source"] = s
    return m
NUM = re.compile(r"\d+(?:[.,]\d+)?")
W = {"0", "1", "2", "95"}
ADR = "docs/decisions/0028-q05-test-environment.md"
README_T = "tests/README.md"

ALLOWED = [
    LEC02, "tests/test_B12a.py", "tests/test_Q17.py", "tests/README.md", ADR, "docs/PROGRESS.md",
    "IMPROVEMENT-BACKLOG.md", "specs/Q17.md",
    NB06, "tests/test_Q08.py",  # ревизия 2 (R2-INV-6)
]
ALLOWED_RE = [re.compile(r"^reports/.*Q17.*$")]


def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", check=True).stdout


def _commits(prefix):
    rows = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H\t%s").splitlines()]
    return [h for h, s in rows if s.startswith(prefix)]


def _files_of(sha):
    return set(_git("show", "--name-only", "--format=", sha).splitlines())


Q17_COMMITS = _commits("Q17:")
assert Q17_COMMITS, "нет коммитов с темой «Q17:»"
NB_COMMITS = [h for h in Q17_COMMITS if LEC02 in _files_of(h)]
assert NB_COMMITS, "нет коммитов «Q17:», меняющих лекцию 02"
Q17_BASE = f"{NB_COMMITS[0]}^"
# V2: ревизия проверок целостности — последний коммит «Q17:», меняющий ноутбук (02: здесь; 06: _rev06()); env Q17_REV
# переопределяет. Состояние ячеек Q17 на HEAD проверяет test_q17_cells_on_head_equal_q17_rev.
REV = os.environ.get("Q17_REV") or NB_COMMITS[-1]
Q17_INV7_REV = os.environ.get("Q17_INV7_REV") or Q17_COMMITS[-1]
B12A_NB = [h for h in _commits("B12a:") if any(p.endswith(".ipynb") for p in _files_of(h))]
B12A_REV = B12A_NB[-1]


def _nb(rev, path=LEC02):
    return json.loads(_git("show", f"{rev}:{path}"))


def _cid(c):
    return c.get("metadata", {}).get("id") or c.get("id")


def _cell(rev, cid, path=LEC02):
    hits = [c for c in _nb(rev, path)["cells"] if _cid(c) == cid]
    assert len(hits) == 1, f"ячеек {cid!r} на {rev}: {len(hits)}"
    return hits[0]


def _src(c):
    s = c.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def _stdout(c):
    return "".join("".join(o["text"]) for o in c["outputs"])


def _nums(s):
    return set(NUM.findall(s))


def _run(src):
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "task.py"
        path.write_text(src, encoding="utf-8")
        return subprocess.run([sys.executable, "-I", str(path)], cwd=d, env={**os.environ, "MPLBACKEND": "Agg"},
                              capture_output=True, text=True, encoding="utf-8", timeout=10)


# ---------------------------------------------------------------- HEAD: ячейки Q17 = ревизия + слой ENV-09 (LATER_EDITS)
# Ноутбуки перевыполнены блоками ENV-09a…e (закреплённые сиды, новые outputs, текст под новые числа), поэтому ячейка Q17
# на HEAD законно отличается от ревизии Q17. Исключение — запись «(ноутбук, ячейка) -> задача блока» в LATER_EDITS
# (прецедент Q17 → B12a/Q08, B22, Q21; ADR 0028). HEAD обязан быть строго равен (==) эффективной ячейке: версии из самого
# позднего коммита задач цепочки (Q17 и семейство ENV-09a…e, ADR 0036 D7), достижимого из Q17_LATER_FROM (по умолчанию
# HEAD), если он новее ревизии. Ячейка без записи сравнивается с ревизией напрямую. Допусков, масок и пропусков нет.
# Защиты записи — test_q17_later_edits_keep_source_and_are_live.
LATER_EDITS = {(LEC02, TASK): "ENV-09b"}  # ENV-09b-02 (9fe7f02): outputs b12a-02-task перенесены из прогона 1
LATER_FROM = os.environ.get("Q17_LATER_FROM", "HEAD")
ENV09_FAMILY = ("ENV-09a", "ENV-09b", "ENV-09c", "ENV-09d", "ENV-09e")
SEED_LINE = re.compile(r"[ \t]*SEED[ \t]*=[ \t]*\d+[ \t]*(?:#.*)?")


def _q17_cells():
    """Ячейки Q17: ((ноутбук, (id…), ревизия Q17)) — 02: TASK, REVIEW; 06: gen032."""
    return ((LEC02, (TASK, REVIEW), NB_COMMITS[-1]), (NB06, (GEN032,), _r2_commits()[-1]))


def _is_ancestor(a, b):
    return subprocess.run(["git", "merge-base", "--is-ancestor", a, b], cwd=ROOT, stdin=subprocess.DEVNULL,
                          capture_output=True).returncode == 0


def _is_task(subj, task):
    """Тема коммита относится к задаче: «<task>: …» или «<task>-<блок>: …» (у ENV-09 темы вида «ENV-09b-02: …»)."""
    return subj == task or subj.startswith((task + ":", task + "-"))


def _later_commit(path, task, later_from=LATER_FROM):
    """Последний коммит, достижимый из later_from, с темой задачи task, меняющий path; None, если нет."""
    for ln in _git("log", later_from, "--format=%H%x09%s", "--", path).splitlines():
        h, subj = ln.split("\t", 1)
        if _is_task(subj, task):
            return h
    return None


def _chain_commit(path, task, later_from=LATER_FROM):
    """Самый поздний из коммитов задач цепочки ячейки (её задача на ревизии и семейство ENV-09a…e, ADR 0036 D7),
    достижимый из later_from и меняющий path; None, если таких коммитов нет."""
    best = None
    for t in dict.fromkeys((task, *ENV09_FAMILY)):
        h = _later_commit(path, t, later_from)
        if h is not None and (best is None or _is_ancestor(best, h)):
            best = h
    return best


def _effective_cell(path, cid, rev, later_from=LATER_FROM):
    """Эффективная ячейка на HEAD: из самого позднего коммита цепочки Q17 + ENV-09a…e (ADR 0036 D7), если ячейка
    в LATER_EDITS и коммит новее ревизии; иначе — ревизия Q17."""
    if (path, cid) not in LATER_EDITS:
        return _cell(rev, cid, path)
    sha = _chain_commit(path, "Q17", later_from)
    return _cell(sha if sha is not None and _is_ancestor(rev, sha) else rev, cid, path)


def _q17_cells_differ_on_head(head_cells=None, later_from=LATER_FROM):
    """Список ячеек Q17 (02: TASK, REVIEW; 06: gen032), json-отличающихся на HEAD от эффективной ячейки
    (ревизия Q17 + слой ENV-09 по LATER_EDITS)."""
    bad = []
    for path, ids, rev in _q17_cells():
        head = {_cid(c): c for c in _nb("HEAD", path)["cells"]}
        for cid in ids:
            got = (head_cells or {}).get(cid, head.get(cid))
            if _alias_source(got, path, cid) != _alias_source(_effective_cell(path, cid, rev, later_from), path, cid):
                bad.append(cid)
    return bad


def _first_text(outputs):
    """Первый текстовый вывод: (список строк, индекс) либо (строка, None); если текста нет — None."""
    for o in outputs:
        for text in (o.get("text"), (o.get("data") or {}).get("text/plain")):
            if isinstance(text, list) and text and isinstance(text[0], str):
                return text, 0
            if isinstance(text, str) and text:
                return text, None
    return None


def _mutate_outputs(cell):
    """Копия ячейки с подменённым выводом: к первому тексту дописан «x»; текста нет — добавлен stream."""
    m = json.loads(json.dumps(cell))
    hit = _first_text(m.get("outputs", []))
    if hit is None:
        m["outputs"] = list(m.get("outputs", [])) + [{"output_type": "stream", "name": "stdout", "text": ["x"]}]
    elif hit[1] is None:
        hit[0] += "x"
    else:
        hit[0][0] += "x"
    return m


def test_q17_cells_on_head_equal_q17_rev():
    assert _q17_cells_differ_on_head() == []
    # детектор: подмена outputs в копии ячейки делает проверку красной — с записью ENV-09 (b12a-02-task) и без неё
    # (gen032); для markdown-разбора (без outputs) — подмена числа в source
    for path, ids, _ in _q17_cells():
        head = {_cid(c): c for c in _nb("HEAD", path)["cells"]}
        for cid in ids:
            cell = head[cid]
            mutated = _mutate_outputs(cell)
            if cell["cell_type"] != "code":  # у markdown-разбора outputs нет — подмена числа в source
                mutated["source"] = list(mutated["source"]) + ["\n9\n"]
            assert _q17_cells_differ_on_head({cid: mutated}) == [cid], cid


def _src_lines(cell):
    s = cell.get("source", "")
    return list(s) if isinstance(s, list) else s.splitlines(keepends=True)


def _later_edit_errors(late_cells=None, later_from=LATER_FROM):
    """Ошибки слоя ENV-09 по записям LATER_EDITS (пустой список = норма):
    (1) запись называет задачу, чей коммит — самый поздний в цепочке ячейки и новее ревизии Q17;
    (2) версия исключения отличается от ревизии только outputs и строкой SEED (markdown — только числами):
        source, metadata, id, execution_count и прочие ключи — равны;
    (3) запись живая: без неё ячейка на HEAD отличается от ревизии (мёртвую запись удаляют, «на всякий случай» не пишут).
    late_cells — подмена версий исключения в памяти (детекторы защиты)."""
    errors = []
    revs = {path: rev for path, _, rev in _q17_cells()}
    for (path, cid), task in LATER_EDITS.items():
        rev = revs[path]
        sha = _later_commit(path, task, later_from)
        if sha is None or sha == rev or not _is_ancestor(rev, sha):
            errors.append(f"{cid}: нет коммита задачи {task!r}, меняющего ноутбук позже ревизии Q17 "
                          f"(достижимого из {later_from})")
            continue
        chain = _chain_commit(path, "Q17", later_from)
        if chain != sha:
            errors.append(f"{cid}: запись называет {task!r}, а последнее изменение сделал {(chain or 'нет коммита')[:7]}")
        base = _cell(rev, cid, path)
        late = (late_cells or {}).get(cid) or _cell(sha, cid, path)
        for k in sorted(set(base) | set(late)):
            if k not in ("outputs", "source") and base.get(k) != late.get(k):
                errors.append(f"{cid}: {task} меняет не только outputs/SEED — ключ {k!r}")
        if base.get("source") != late.get("source"):
            is_seed = lambda ln: SEED_LINE.fullmatch(ln.rstrip("\r\n"))  # noqa: E731
            b_lines, h_lines = _src_lines(base), _src_lines(late)
            b_seed, h_seed = [ln for ln in b_lines if is_seed(ln)], [ln for ln in h_lines if is_seed(ln)]
            if base["cell_type"] == late["cell_type"] == "markdown":
                if NUM.sub("#", _src(base)) != NUM.sub("#", _src(late)):
                    errors.append(f"{cid}: {task} меняет текст разбора вне чисел")
            elif (isinstance(base.get("source"), list) != isinstance(late.get("source"), list)
                  # строк SEED не более одной сверх базы, строки базы не изменены и не удалены
                  or len(h_seed) > len(b_seed) + 1
                  or any(h_seed.count(ln) < b_seed.count(ln) for ln in b_seed)
                  or [ln for ln in b_lines if not is_seed(ln)] != [ln for ln in h_lines if not is_seed(ln)]):
                errors.append(f"{cid}: {task} меняет source ячейки (кроме строки SEED)")
        if _cell("HEAD", cid, path) == base:
            errors.append(f"{cid}: запись мертва — ячейка на HEAD равна ревизии Q17")
    return errors


def test_q17_later_edits_keep_source_and_are_live():
    """ENV-09 (защита слоя исключений): исходник ячейки не изменился — версия исключения отличается от ревизии Q17
    только outputs и строкой SEED; запись называет задачу блока и живая (без слоя ENV-09 HEAD красный)."""
    assert _later_edit_errors() == []
    for (path, cid), task in LATER_EDITS.items():
        sha = _later_commit(path, task)
        late = _cell(sha, cid, path)

        def with_line(line, cell=late):
            m = json.loads(json.dumps(cell))
            m["source"] = (list(m["source"]) + [line]) if isinstance(m["source"], list) else m["source"] + line
            return m

        errs = _later_edit_errors({cid: with_line("x = 1\n")})
        assert any(cid in e and "source" in e for e in errs), errs
        m = json.loads(json.dumps(late))
        m["metadata"] = {**m.get("metadata", {}), "env09": True}
        errs = _later_edit_errors({cid: m})
        assert any(cid in e and "metadata" in e for e in errs), errs
        # строка SEED — единственное допустимое изменение source; двух строк SEED сверх базы быть не может
        assert _later_edit_errors({cid: with_line("SEED = 2026  # сид занятия\n")}) == []
        two = with_line("SEED = 2026  # сид занятия\n")
        two["source"] = list(two["source"]) + ["SEED = 7\n"]
        assert any(cid in e and "source" in e for e in _later_edit_errors({cid: two}))
        # живость: слой, отключённый на родителе коммита блока, даёт красный ровно в этой ячейке
        parent = _git("rev-parse", f"{sha}^").strip()
        assert cid in _q17_cells_differ_on_head(later_from=parent), cid


# ---------------------------------------------------------------- INV-1
def test_inv_1_saved_stdout_equals_fresh_run_and_source_is_b12a():
    c = _cell(REV, TASK)
    assert c["cell_type"] == "code" and c.get("execution_count") is None
    assert len(c["outputs"]) == 1 and c["outputs"][0]["output_type"] == "stream" \
        and c["outputs"][0]["name"] == "stdout"
    p = _run(_src(c))
    assert p.returncode == 0, p.stderr
    assert _stdout(c) == p.stdout, f"сохранённый:\n{_stdout(c)!r}\nсвежий:\n{p.stdout!r}"
    assert [ln for ln in p.stdout.splitlines() if ln.strip()][-1] == "Все проверки пройдены"
    assert _src(c) == _src(_cell(B12A_REV, TASK)), "source ячейки отличается от B12a"


# ---------------------------------------------------------------- INV-2
def test_inv_2_only_task_output_and_review_numbers_changed():
    base, rev = _nb(Q17_BASE), _nb(REV)
    assert [_cid(c) for c in base["cells"]] == [_cid(c) for c in rev["cells"]]
    for b, r in zip(base["cells"], rev["cells"]):
        if _cid(b) in (TASK, REVIEW):
            continue
        assert b == r, f"ячейка {_cid(b)} изменена"
    for key in ("metadata", "nbformat", "nbformat_minor"):
        assert base.get(key) == rev.get(key), key
    bt, rt = _cell(Q17_BASE, TASK), _cell(REV, TASK)
    diff = sorted(k for k in set(bt) | set(rt) if bt.get(k) != rt.get(k))
    assert diff == ["outputs"], diff
    mask = lambda s: NUM.sub("#", s)  # noqa: E731
    assert mask(_src(_cell(REV, REVIEW))) == mask(_src(_cell(Q17_BASE, REVIEW)))


# ---------------------------------------------------------------- INV-3
def test_inv_3_review_numbers_confirmed_by_saved_output_and_bands():
    out, src = _stdout(_cell(REV, TASK)), _src(_cell(REV, TASK))
    review = _src(_cell(REV, REVIEW))
    extra = sorted(_nums(review) - (_nums(out) | _nums(src) | W))
    assert not extra, f"числа разбора без источника: {extra}"
    if "0.795" not in out:
        assert "0.795" not in _nums(review)
    m = re.search(r"Мощность в симуляции: (\d\.\d+) \(полоса ±3 SE: ±(\d\.\d+)\)", out)
    f = re.search(r"Доля ложных срабатываний A/A: (\d\.\d+) \(.*?±(\d\.\d+)\)", out)
    assert m and f, out
    assert abs(float(m.group(1)) - 0.8) <= float(m.group(2))
    assert abs(float(f.group(1)) - 0.05) <= float(f.group(2))


# ---------------------------------------------------------------- INV-4
def test_inv_4_mechanism_present_in_b12a():
    t = (ROOT / "tests/test_B12a.py").read_text(encoding="utf-8")
    assert re.search(r'LATER_EDITS\s*=\s*\{\s*\("02", "b12a-02-task"\): "Q17",\s*\("02", "b12a-02-task-review"\): "Q17"\s*\}',
                     t)
    assert "B12A_LATER_FROM" in t
    assert "def test_inv_4_later_edits_keep_task_source" in t
    assert "assert saved == r1[\"out\"]" in t


def _b12a_inv45(later_from=None):
    env = {k: v for k, v in os.environ.items() if k not in ("B12A_REV", "B12A_LATER_FROM")}
    if later_from:
        env["B12A_LATER_FROM"] = later_from
    return subprocess.run([sys.executable, "-m", "pytest", "tests/test_B12a.py", "-q", "-k", "inv_4 or inv_5",
                           "-p", "no:cacheprovider"], cwd=ROOT, env=env, capture_output=True, text=True,
                          encoding="utf-8", timeout=300)


def test_inv_4_b12a_green_and_detector_red_on_base():
    ok = _b12a_inv45()
    assert ok.returncode == 0, ok.stdout[-2000:]
    bad = _b12a_inv45(later_from=Q17_BASE)
    assert bad.returncode != 0
    assert "FAILED tests/test_B12a.py::test_inv_4_saved_output_equals_fresh_stdout[02]" in bad.stdout, bad.stdout[-2000:]


# ---------------------------------------------------------------- INV-5
@pytest.mark.slow
def test_inv_5_not_slow_suite_has_no_named_reds():
    env = {k: v for k, v in os.environ.items() if k not in ("B12A_REV", "B12A_LATER_FROM")}
    p = subprocess.run([sys.executable, "-m", "pytest", "tests", "-q", "-m", "not slow", "--ignore=tests/test_Q17.py",
                        "-p", "no:cacheprovider"], cwd=ROOT, env=env, capture_output=True, text=True,
                       encoding="utf-8", timeout=5400)
    reds = [ln for ln in p.stdout.splitlines() if ln.startswith("FAILED")]
    named = [ln for ln in reds if "test_B12a" in ln or "test_B12bank.py::test_inv_6" in ln
             or "test_Q07.py::test_inv_4" in ln]
    assert not named, named


# ---------------------------------------------------------------- INV-6
def test_inv_6_docs():
    readme = (ROOT / README_T).read_text(encoding="utf-8")
    assert any("История правок" in ln and "Q17" in ln and "LATER_EDITS" in ln for ln in readme.splitlines()), \
        "в tests/README.md нет записи «История правок» с Q17 и LATER_EDITS"
    adr = (ROOT / ADR).read_text(encoding="utf-8")
    # раздел ревизии: от заголовка «## …Q17…» до следующего «## » или конца файла (подстроки ищем только в нём,
    # иначе «seed» из текста ADR до Q17 даёт ложное прохождение)
    m = re.search(r"^## [^\n]*Q17[^\n]*\n.*?(?=^## |\Z)", adr, flags=re.M | re.S)
    assert m, "в ADR нет заголовка «## …Q17…»"
    section = m.group(0)
    for sub in ("LATER_EDITS", "seed", "исходник"):
        assert sub in section, f"в разделе Q17 ADR нет «{sub}»"


# ---------------------------------------------------------------- INV-7
# Границы INV-7/R2-INV-6 проверяются на Q17_INV7_REV = последний коммит «Q17:» (Q31), а не на HEAD.
def test_inv_7_boundaries():
    files = set()
    for sha in Q17_COMMITS:
        files |= _files_of(sha)
    bad = sorted(f for f in files if f not in ALLOWED and not any(r.match(f) for r in ALLOWED_RE))
    assert not bad, bad
    frozen = ["tests/hours_canon.py",
              f"{C1}/02. Введение в тестирование гипотез и дизайн AB/README.md", README06,
              "PLAN.md", "README.md"]
    changed = []
    for path in frozen:
        if _git("show", f"{Q17_INV7_REV}:{path}") != _git("show", f"{Q17_BASE}:{path}"):
            changed.append(path)
    names = _git("ls-tree", "-r", "--name-only", Q17_INV7_REV).splitlines()
    core = [n for n in names if n.endswith(".ipynb") and re.match(
        rf"^{re.escape(C1)}/(03\.|07\.|12\.|15\.|П[1-4]\.)", n)]
    assert len(core) >= 8, core
    for n in core:
        if _git("show", f"{Q17_INV7_REV}:{n}") != _git("show", f"{Q17_BASE}:{n}"):
            changed.append(n)
    assert not changed, changed


# ================================================================ Ревизия 2: лекция 06, gen032, tests/test_Q08.py
SIM_LINE = re.compile(r"^n = ([\d\s  ]+): формула (-?[\d\s  ]+) ₽, симуляция (-?[\d\s  ]+) ± ([\d\s  ]+) ₽$")
Q08_ASSERTS = (
    'assert not bad, f"расхождение вывода с сохранённым REV в ячейках: {bad}"',
    'assert _compare_run_to_saved(nb06_run["run"], REV, NB06) == []',
)


def _r2_commits():
    return [h for h in Q17_COMMITS if NB06 in _files_of(h)]


def _rev06():
    return os.environ.get("Q17_REV") or _r2_commits()[-1]


def _r2_base():
    nb = _r2_commits()
    assert nb, "нет коммитов «Q17:», меняющих лекцию 06"
    return _git("rev-parse", f"{nb[0]}^").strip()


def _cell06(rev, cid=GEN032):
    hits = [c for c in _nb(rev, NB06)["cells"] if _cid(c) == cid]
    assert len(hits) == 1, f"ячеек {cid!r} в 06 на {rev}: {len(hits)}"
    return hits[0]


def _int(s):
    return int(re.sub(r"\s", "", s))


# ---------------------------------------------------------------- R2-INV-1
def test_r2_inv_1_only_gen032_outputs_changed():
    base_rev = _r2_base()
    base, rev = _nb(base_rev, NB06), _nb(_rev06(), NB06)
    assert [_cid(c) for c in base["cells"]] == [_cid(c) for c in rev["cells"]]
    for b, r in zip(base["cells"], rev["cells"]):
        if _cid(b) == GEN032:
            continue
        assert b == r, f"ячейка {_cid(b)} изменена"
    for key in ("metadata", "nbformat", "nbformat_minor"):
        assert base.get(key) == rev.get(key), key
    # формат файла: git diff NB06 — ровно две строки, обе из массива text gen032 (ключи, порядок, EOF не меняются)
    dl = _git("diff", "-U0", base_rev, _rev06(), "--", NB06).splitlines()
    minus = [ln for ln in dl if ln.startswith("-") and not ln.startswith("---")]
    plus = [ln for ln in dl if ln.startswith("+") and not ln.startswith("+++")]
    assert len(minus) == 2 and len(plus) == 2, (minus, plus)
    assert all(ln[1:].lstrip().startswith('"n = ') for ln in minus + plus), (minus, plus)
    bc, rc = _cell06(base_rev), _cell06(_rev06())
    diff = sorted(k for k in set(bc) | set(rc) if bc.get(k) != rc.get(k))
    assert diff == ["outputs"], diff
    outs = rc["outputs"]
    assert len(outs) == 1 and outs[0]["output_type"] == "stream" and outs[0]["name"] == "stdout", outs
    text = outs[0]["text"]
    assert isinstance(text, list) and len(text) == 2 and all(ln.endswith("\n") for ln in text), text
    for new, old in zip(text, bc["outputs"][0]["text"]):
        assert new.split(", симуляция")[0] == old.split(", симуляция")[0], (new, old)
    q08_nb = [h for h in _commits("Q08:") if any(p.endswith(".ipynb") for p in _files_of(h))]
    assert q08_nb, "нет коммитов «Q08:» с *.ipynb"
    assert _src(rc) == _src(_cell06(q08_nb[-1])), "source gen032 отличается от Q08 REV"


# ---------------------------------------------------------------- R2-INV-2
def test_r2_inv_2_simulation_within_printed_band():
    lines = _cell06(_rev06())["outputs"][0]["text"]
    assert len(lines) == 2, lines
    for ln in lines:
        m = SIM_LINE.match(ln.rstrip("\n"))
        assert m, ln
        _, formula, sim, half = (_int(g) for g in m.groups())
        assert abs(sim - formula) <= half, f"|{sim} − {formula}| = {abs(sim - formula)} > {half}: {ln!r}"


# ---------------------------------------------------------------- R2-INV-3
def _q08_run(args, later_from=None):
    env = {k: v for k, v in os.environ.items() if k not in ("Q08_REV", "Q08_LATER_FROM")}
    if later_from:
        env["Q08_LATER_FROM"] = later_from
    return subprocess.run([sys.executable, "-m", "pytest", "tests/test_Q08.py", "-q", *args, "-p", "no:cacheprovider"],
                          cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", timeout=3600,
                          stdin=subprocess.DEVNULL)


def test_r2_inv_3_q08_mechanism_and_detector():
    t = (ROOT / "tests/test_Q08.py").read_text(encoding="utf-8")
    assert re.search(r'LATER_EDITS\s*=\s*\{\s*\(NB06, "gen032"\): "Q17",?\s*\}', t), "нет LATER_EDITS для gen032"
    assert "Q08_LATER_FROM" in t
    for name in ("test_inv_4_06_later_edits_keep_source", "test_inv_4_06_later_edit_applied"):
        assert re.search(rf"^def {name}\(", t, flags=re.M), f"нет функции {name} (с точным именем)"
    # тело защиты не вырождено: keep_source сравнивает strip(поздняя) == strip(REV), applied вызывает сверку
    fns = {n.name: n for n in ast.parse(t).body if isinstance(n, ast.FunctionDef)}
    keep = fns["test_inv_4_06_later_edits_keep_source"]
    strip_cmp = [n for n in ast.walk(keep) if isinstance(n, ast.Compare) and len(n.ops) == 1
                 and isinstance(n.ops[0], ast.Eq)
                 and all(isinstance(s, ast.Call) and getattr(s.func, "id", "") == "strip"
                         for s in [n.left, *n.comparators])]
    assert strip_cmp, "keep_source: нет сравнения strip(поздняя версия) == strip(REV)"
    applied = fns["test_inv_4_06_later_edit_applied"]
    called = {n.func.id for n in ast.walk(applied) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    assert {"_later_commit", "_is_ancestor", "_saved_effective", "_mismatch_cells"} <= called, sorted(called)
    for line in Q08_ASSERTS:
        assert line in t, line
    base = _r2_base()
    ok = _q08_run(["-m", "not slow", "-k", "later_edit"])
    assert ok.returncode == 0, ok.stdout[-2000:]
    bad = _q08_run(["-m", "not slow", "-k", "later_edit"], later_from=base)
    assert bad.returncode != 0, bad.stdout[-2000:]
    assert "FAILED tests/test_Q08.py::test_inv_4_06_later_edit_applied" in bad.stdout, bad.stdout[-2000:]


# ---------------------------------------------------------------- R2-INV-4
@pytest.mark.slow
def test_r2_inv_4_q08_slow_06_green_and_detector_red():
    base = _r2_base()
    k = ["-m", "slow", "-k", "06_outputs_equal_saved_rev or 06_widget_filter_scope"]
    ok = _q08_run(k)
    assert ok.returncode == 0, ok.stdout[-3000:]
    bad = _q08_run(k, later_from=base)
    assert bad.returncode != 0, bad.stdout[-3000:]
    assert "FAILED tests/test_Q08.py::test_inv_4_06_outputs_equal_saved_rev" in bad.stdout, bad.stdout[-3000:]


# ---------------------------------------------------------------- R2-INV-5
def test_r2_inv_5_docs():
    readme = (ROOT / README_T).read_text(encoding="utf-8")
    assert any(all(s in ln for s in ("История правок", "Q17", "gen032", "Q08_LATER_FROM"))
               for ln in readme.splitlines()), "в tests/README.md нет записи «История правок» Q17 ревизии 2"
    adr = (ROOT / ADR).read_text(encoding="utf-8")
    m = re.search(r"^## [^\n]*Q17[^\n]*\n.*?(?=^## |\Z)", adr, flags=re.M | re.S)
    assert m, "в ADR нет заголовка «## …Q17…»"
    sub = re.search(r"^### [^\n]*gen032[^\n]*\n.*?(?=^### |\Z)", m.group(0), flags=re.M | re.S)
    assert sub, "в разделе Q17 ADR нет подраздела «### …gen032…»"
    for s in ("test_Q08", "Q08_LATER_FROM", "seed"):
        assert s in sub.group(0), f"в подразделе ревизии 2 ADR нет «{s}»"


# ---------------------------------------------------------------- R2-INV-6
def test_r2_inv_6_boundaries():
    base_rev = _r2_base()
    files = set()
    for sha in Q17_COMMITS:
        files |= _files_of(sha)
    bad = sorted(f for f in files if f not in ALLOWED and not any(r.match(f) for r in ALLOWED_RE))
    assert not bad, bad
    for sha in _r2_commits():
        touched = _files_of(sha) & {LEC02, "tests/test_B12a.py"}
        assert not touched, f"{sha}: коммит ревизии 2 меняет файлы ревизии 1: {sorted(touched)}"
    # шапка ревизии 2: лекцию 02 и tests/test_B12a.py ревизия 2 не трогает ни на байт (проверка на уровне файла,
    # в том числе для коммита «Q17:», меняющего только лекцию 02)
    for path in (LEC02, "tests/test_B12a.py"):
        assert _git("show", f"{Q17_INV7_REV}:{path}") == _git("show", f"{base_rev}:{path}"), path
    assert _git("show", f"{Q17_INV7_REV}:{README06}") == _git("show", f"{Q17_BASE}:{README06}"), README06


# ---------------------------------------------------------------- R2-INV-7
def test_r2_inv_7_inv5_timeout_5400():
    tree = ast.parse((ROOT / "tests/test_Q17.py").read_text(encoding="utf-8"))
    fns = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "test_inv_5_not_slow_suite_has_no_named_reds"]
    assert len(fns) == 1, len(fns)
    fn = fns[0]
    calls = [n for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
             and n.func.attr == "run" and isinstance(n.func.value, ast.Name) and n.func.value.id == "subprocess"]
    assert len(calls) == 1, len(calls)
    kw = [k for k in calls[0].keywords if k.arg == "timeout"]
    assert len(kw) == 1 and isinstance(kw[0].value, ast.Constant) and kw[0].value.value == 5400, ast.dump(kw[0].value)
    consts = [n.value for n in ast.walk(fn) if isinstance(n, ast.Constant)]
    assert 3000 not in consts, "литерал 3000 в теле INV-5"
    for a in ("not slow", "--ignore=tests/test_Q17.py", "-p", "no:cacheprovider"):
        assert a in consts, a
    assert any(isinstance(n, ast.Attribute) and n.attr == "slow" for d in fn.decorator_list for n in ast.walk(d))
