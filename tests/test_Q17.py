"""Тесты Q17: дрейф сохранённых выводов после смены окружения (ADR 0028, ревизия Q17). INV-1…INV-7 из specs/Q17.md.

- Коммиты задачи — тема начинается с «Q17:» (фильтр по %s, не --grep). Q17_BASE — родитель первого такого коммита,
  меняющего лекцию 02; REV = HEAD (env Q17_REV переопределяет).
- Ноутбуки парсятся через json.loads(git show REV:path), без nbformat. Модули тестов друг друга не импортируют.
- INV-4 (исполняемая часть) запускает pytest tests/test_B12a.py в подпроцессе; INV-5 (весь не-slow набор) — slow.
"""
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
TASK, REVIEW = "b12a-02-task", "b12a-02-task-review"
NUM = re.compile(r"\d+(?:[.,]\d+)?")
W = {"0", "1", "2", "95"}
ADR = "docs/decisions/0028-q05-test-environment.md"
README_T = "tests/README.md"

ALLOWED = [
    LEC02, "tests/test_B12a.py", "tests/test_Q17.py", "tests/README.md", ADR, "docs/PROGRESS.md",
    "IMPROVEMENT-BACKLOG.md", "specs/Q17.md",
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
REV = os.environ.get("Q17_REV", "HEAD")
B12A_NB = [h for h in _commits("B12a:") if any(p.endswith(".ipynb") for p in _files_of(h))]
B12A_REV = B12A_NB[-1]


def _nb(rev, path=LEC02):
    return json.loads(_git("show", f"{rev}:{path}"))


def _cid(c):
    return c.get("metadata", {}).get("id") or c.get("id")


def _cell(rev, cid):
    hits = [c for c in _nb(rev)["cells"] if _cid(c) == cid]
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
                       encoding="utf-8", timeout=3000)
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
def test_inv_7_boundaries():
    files = set()
    for sha in Q17_COMMITS:
        files |= _files_of(sha)
    bad = sorted(f for f in files if f not in ALLOWED and not any(r.match(f) for r in ALLOWED_RE))
    assert not bad, bad
    frozen = ["tests/hours_canon.py", "PLAN.md", "README.md",
              f"{C1}/02. Введение в тестирование гипотез и дизайн AB/README.md"]
    for path in frozen:
        assert _git("show", f"{REV}:{path}") == _git("show", f"{Q17_BASE}:{path}"), path
    names = _git("ls-tree", "-r", "--name-only", REV).splitlines()
    core = [n for n in names if n.endswith(".ipynb") and re.match(
        rf"^{re.escape(C1)}/(03\.|07\.|12\.|15\.|П[1-4]\.)", n)]
    assert len(core) >= 8, core
    for n in core:
        assert _git("show", f"{REV}:{n}") == _git("show", f"{Q17_BASE}:{n}"), n
