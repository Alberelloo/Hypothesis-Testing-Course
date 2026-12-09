"""Тесты Q32 (specs/Q32.md): реестр `Q29_PARAMS` с категориями вместо `Q29_UNCONFIRMED`. INV-1…INV-5.

- Модули `test_B05`, `test_B06b`, `test_B07a`, `test_B10c`, `test_B10d` и `test_Q29` загружаются importlib
  из `tests/` (как `test_Q29._mod`); модули тестов друг друга не импортируют.
- Реальные данные каждого файла берутся так же, как их берёт сам модуль (через `test_Q29._real`),
  сверки `q29_check` и валидатор реестра — из `test_Q29`.
- Детекторы INV-1 работают на `copy.deepcopy` `Q29_PARAMS`/`Q29_SOURCES` в памяти; файлы не меняются.
- INV-4: `Q32_BASE` — родитель первого коммита «Q32:»; collect-only на BASE — во временном git worktree,
  который удаляется; AST компараторов/экстракторов и счёт skip/xfail сверяются с BASE.
- INV-5 помечен `slow` (полный прогон набора критерия 3) и в быстрый набор не входит.
"""
import ast
import copy
import importlib.util
import re
import shutil
import subprocess
import sys
import tempfile
from functools import lru_cache
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parent
ROOT = TESTS.parent
if str(TESTS) not in sys.path:
    sys.path.insert(0, str(TESTS))

FILES = ("B05", "B06b", "B07a", "B10c", "B10d")
PROGRESS = ROOT / "docs" / "PROGRESS.md"
README = TESTS / "README.md"
REVIEW = ROOT / "docs" / "design" / "REVIEW.md"

C1 = "1. Дизайн и анализ экспериментов"
FROZEN = (
    "tests/hours_canon.py",
    "PLAN.md",
    f"{C1}/README.md",
    f"{C1}/10. Futility-анализ/README.md",
    f"{C1}/16. Мета-анализ AB тестов/README.md",
)


def _git(*args, text=True, check=True):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT, capture_output=True,
                          text=text, encoding="utf-8" if text else None, check=check,
                          stdin=subprocess.DEVNULL).stdout


def _q32_commits():
    rows = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H\t%s").splitlines()]
    return [h for h, s in rows if s.startswith("Q32:")]


Q32_COMMITS = _q32_commits()
assert Q32_COMMITS, "нет коммитов с темой «Q32:»"
Q32_BASE = f"{Q32_COMMITS[0]}^"


@lru_cache(maxsize=None)
def _mod(name):
    spec = importlib.util.spec_from_file_location(f"q32_under_{name}", TESTS / f"test_{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


Q29 = _mod("Q29")


def _real(name):
    """Реальные данные проверки — те же, что берёт сам файл (через хелперы test_Q29)."""
    return Q29._real(name)


def _check(name, data, sources, params=None, base=None):
    return Q29._check(name, data, sources, base=base, params=params)


def _params(name):
    return _mod(name).Q29_PARAMS


def _sources(name):
    return _mod(name).Q29_SOURCES


# ---------------------------------------------------------------- INV-1: реестр
# Таблица п. 2 спеки: ключ → (категория, якоря). Сравниваются категория и anchors.
EXPECTED = {
    "B05": {
        ("md-031", "30"): ("design_param", ("с 30% по 100% информации",)),
        ("md-031", "50"): ("norm", ("futility-взгляд — не раньше 30–50% информации",
                                    "futility-взгляд не раньше 30–50% информации,")),
        ("md-031", "20"): ("norm", ("Выше 20% правило становится агрессивным",)),
        ("065a0ed6", "1"): ("illustration", (r"\mathrm{ASN}_{\text{eff}}\approx1", r"\theta\approx1")),
        ("065a0ed6", "5"): ("illustration", (r"\theta\approx5",)),
        ("md-031", "5"): ("norm", ("Ниже 5% экономии почти нет",)),
    },
    "B06b": {},
    "B07a": {},
    "B10c": {},
    "B10d": {
        ("b10d-prior-md", "95%"): ("design_param", ("ниже номинальных 95%",)),
        ("b10d-prior-use-md", "5%"): ("illustration", ("хотим +5%",)),
    },
}


@pytest.mark.parametrize("name", FILES)
def test_inv_1_registry_valid_and_matches_spec_table(name):
    """INV-1(а) (контентный): `q29_params_errors(...) == []` на реальных данных; набор записей файла и
    категории/якоря каждой записи совпадают с таблицей п. 2 спеки."""
    m = _mod(name)
    data = _real(name)
    sources, params = m.Q29_SOURCES, m.Q29_PARAMS
    expected = EXPECTED[name]
    assert set(params) == set(expected), (f"{name}: ключи реестра {sorted(params, key=str)} "
                                          f"!= таблица {sorted(expected, key=str)}")
    perr = Q29.q29_params_errors(name, data, sources, params)
    assert perr == [], f"{name}: реестр Q29_PARAMS некорректен: {perr}"
    for key, (cat, anchors) in expected.items():
        rec = params[key]
        assert rec["category"] == cat, f"{name} {key}: category {rec['category']!r} != {cat!r}"
        assert rec["anchors"] == anchors, f"{name} {key}: anchors {rec['anchors']!r} != {anchors!r}"
    print(f"\n[info] Q32 INV-1 {name}: записей {len(params)}, q29_params_errors == []")


def test_inv_1_clean_and_mixed_key_sets_match_spec():
    """INV-1(а) (контентный): чистых ключей ровно 7 из таблицы п. 2, смешанный — ровно `("md-031", "5")`."""
    clean, mixed = set(), set()
    for name in FILES:
        params, sources = _params(name), _sources(name)
        for key in params:
            (mixed if key in sources else clean).add(key)
    expected_clean = {k for name, table in EXPECTED.items() for k in table if k not in _sources(name)}
    assert clean == expected_clean, f"чистые ключи {sorted(clean, key=str)} != {sorted(expected_clean, key=str)}"
    assert mixed == {("md-031", "5")}, f"смешанные ключи {sorted(mixed, key=str)} != {{('md-031', '5')}}"
    print(f"\n[info] Q32 INV-1: чистых записей {len(clean)}, смешанных {len(mixed)}, всего {len(clean) + len(mixed)}")


def _b05_copies():
    m = _mod("B05")
    return m, copy.deepcopy(m.Q29_SOURCES), copy.deepcopy(m.Q29_PARAMS)


LONG_WHY = "запись добавлена детектором INV-1 и описывает величину, которая не является параметром дизайна"


def test_inv_1_detector_missing_or_unknown_category():
    """INV-1(б1,б2) (контентный): запись без `category` и запись с `category` вне закрытого набора → ошибка."""
    m, sources, params = _b05_copies()
    key = ("md-031", "30")
    data = _real("B05")

    del params[key]["category"]
    errs = Q29.q29_params_errors("B05", data, sources, params)
    assert any("category" in e for e in errs), f"б1: нет ошибки про category: {errs}"

    _m, sources, params = _b05_copies()
    params[key]["category"] = "foo"
    errs = Q29.q29_params_errors("B05", data, sources, params)
    assert any("category" in e for e in errs), f"б2: нет ошибки про category вне набора: {errs}"
    print(f"\n[info] Q32 INV-1 б1/б2: детектор отсутствующей/неизвестной категории красный")


def test_inv_1_detector_computed_value_rejected():
    """INV-1(б3) (контентный): ключ `("md-031", "78,5")` — мощность из вывода code-033, а не параметр:
    при наличии в Q29_SOURCES якоря покрывают все вхождения → ошибка «вхожден»; после удаления из копии
    Q29_SOURCES в якоре нет маркера норматива → ошибка «маркер»."""
    _m, sources, params = _b05_copies()
    data = _real("B05")
    key = ("md-031", "78,5")
    assert key in sources, "предусловие б3: ключ должен быть в Q29_SOURCES"
    params[key] = {
        "category": "norm",
        "why": "мощность из вывода code-033 — вычисленный результат, а не норматив; запись должна быть отвергнута",
        "anchors": ("мощность 78,5% против 78,1%",),
    }
    errs = Q29.q29_params_errors("B05", data, sources, params)
    assert any("вхожден" in e for e in errs), f"б3 (смешанный ключ): нет ошибки про вхождения: {errs}"

    sources2 = copy.deepcopy(sources)
    del sources2[key]
    errs2 = Q29.q29_params_errors("B05", data, sources2, params)
    assert any("маркер" in e for e in errs2), f"б3 (чистый ключ): нет ошибки про маркер: {errs2}"
    print(f"\n[info] Q32 INV-1 б3: вычисленное значение отвергнуто и как смешанный, и как чистый ключ")


def test_inv_1_detector_value_printed_by_source_rejected():
    """INV-1(б4) (контентный): `design_param` со значением, которое печатает source-ячейка (80,0% печатает
    code-033, литерал 0.8), → ошибка со словом «печатает»."""
    _m, sources, params = _b05_copies()
    data = _real("B05")
    key = ("md-031", "80,0")
    assert key in sources, "предусловие б4: ключ должен быть в Q29_SOURCES"
    del sources[key]
    params[key] = {
        "category": "design_param",
        "why": LONG_WHY,
        "anchors": ("(80,0%)", "80,0% у фиксированного"),
        "source": ("code-033",),
        "literal": "0.8",
    }
    errs = Q29.q29_params_errors("B05", data, sources, params)
    assert any("печатает" in e for e in errs), f"б4: нет ошибки со словом «печатает»: {errs}"
    print(f"\n[info] Q32 INV-1 б4: значение, печатаемое source-ячейкой, отвергнуто")


def test_inv_1_detector_literal_absent_from_source_rejected():
    """INV-1(б5) (контентный): `design_param` с `literal`, которого нет в source ячейки (40.8 нет в code-033)
    → ошибка со словом «literal»."""
    _m, sources, params = _b05_copies()
    data = _real("B05")
    key = ("md-031", "40,8")
    assert key in sources, "предусловие б5: ключ должен быть в Q29_SOURCES"
    del sources[key]
    params[key] = {
        "category": "design_param",
        "why": LONG_WHY,
        "anchors": ("он зря остановил 40,8% тестов с эффектом MDE",),
        "source": ("code-033",),
        "literal": "40.8",
    }
    errs = Q29.q29_params_errors("B05", data, sources, params)
    assert any("literal" in e for e in errs), f"б5: нет ошибки про literal: {errs}"
    print(f"\n[info] Q32 INV-1 б5: литерал, отсутствующий в source, отвергнут")


def test_inv_1_detector_absent_anchor_and_foreign_field_rejected():
    """INV-1(б6,б7) (контентный): якорь, которого нет в md-ячейке, → ошибка; `norm`-запись с полем `source`
    → ошибка «поле … не свойственно категории»."""
    _m, sources, params = _b05_copies()
    data = _real("B05")

    params[("md-031", "30")]["anchors"] = ("фразы с числом 30 в этой ячейке нет",)
    errs = Q29.q29_params_errors("B05", data, sources, params)
    assert any("встречается" in e for e in errs), f"б6: нет ошибки про отсутствующий якорь: {errs}"

    _m, sources, params = _b05_copies()
    params[("md-031", "50")]["source"] = ("code-033",)
    errs = Q29.q29_params_errors("B05", data, sources, params)
    assert any("не свойственно" in e for e in errs), f"б7: нет ошибки про чужое поле: {errs}"
    print(f"\n[info] Q32 INV-1 б6/б7: отсутствующий якорь и чужое поле отвергнуты")


# ---------------------------------------------------------------- INV-2: полнота и отсутствие «неподтверждённых»
@pytest.mark.parametrize("name", FILES)
def test_inv_2_unconfirmed_removed_and_registry_complete(name):
    """INV-2 (контентный): `Q29_UNCONFIRMED` удалён из модуля и текста файла; на реальных данных
    `q29_check(sources)` == []; `Q29_SOURCES ∪ чистые == T − E`; `Q29_PARAMS ⊆ T − E`;
    с `params={}` все чистые ключи отвергнуты (проходят только благодаря реестру)."""
    m = _mod(name)
    data = _real(name)
    sources, params = m.Q29_SOURCES, m.Q29_PARAMS
    text = (TESTS / f"test_{name}.py").read_text(encoding="utf-8")
    assert "Q29_UNCONFIRMED" not in text, f"{name}: в тексте файла остался Q29_UNCONFIRMED"
    assert not hasattr(m, "Q29_UNCONFIRMED"), f"{name}: модуль всё ещё имеет атрибут Q29_UNCONFIRMED"

    bad = _check(name, data, sources)
    assert bad == [], f"{name}: нет источника и нет записи в Q29_PARAMS: {sorted(set(bad), key=str)}"
    T, E = Q29._T_E(name, data)
    clean = {k for k in params if k not in sources}
    need = T - E
    assert set(sources) | clean == need, (f"{name}: нет ключей {sorted(need - (set(sources) | clean), key=str)}; "
                                          f"лишние {sorted((set(sources) | clean) - need, key=str)}")
    assert set(params) <= need, f"{name}: ключи Q29_PARAMS вне T − E: {sorted(set(params) - need, key=str)}"
    rejected = _check(name, data, sources, params={})
    missing = clean - set(rejected)
    assert not missing, f"{name}: без реестра (params={{}}) приняты чистые ключи {sorted(missing, key=str)}"
    if not params:
        print(f"\n[info] Q32 {name}: Q29_PARAMS пуст")
    else:
        print(f"\n[info] Q32 INV-2 {name}: ключей Q29_SOURCES {len(sources)}, Q29_PARAMS {len(params)} "
              f"(чистых {len(clean)}), отвергнуто с params={{}} {len(rejected)}")


# ---------------------------------------------------------------- INV-3: документация
def _read(path):
    return path.read_text(encoding="utf-8")


def test_inv_3_progress_and_review_closed():
    """INV-3(а,б,г) (контентный): в PROGRESS нет незакрытой строки «ожидает решения» по четырём ячейкам;
    есть запись Q32 с Q29_PARAMS и числом записей (вычислено); в REVIEW В2 закрыт и Q29 без «ждут решения»."""
    lines = _read(PROGRESS).splitlines()
    ids = ("md-031", "065a0ed6", "b10d-prior-md", "b10d-prior-use-md")
    open_rows = []
    for ln in lines:
        if "ожидает решения" in ln.casefold() and any(i in ln for i in ids):
            if "~~" not in ln and "Закрыто Q32" not in ln:
                open_rows.append(ln.strip())
    assert not open_rows, f"PROGRESS: строки «ожидает решения» не закрыты: {open_rows}"

    total = sum(len(_params(name)) for name in FILES)
    summary = [ln for ln in lines if "Q32" in ln and "Q29_PARAMS" in ln and f"{total} запис" in ln]
    assert summary, f"PROGRESS: нет строки с Q32, Q29_PARAMS и «{total} запис» (число вычислено)"
    print(f"\n[info] Q32 INV-3 PROGRESS: записей всего {total}; строка-итог: {summary[0][:160]}")

    review = _read(REVIEW).splitlines()
    v2 = [ln for ln in review if ln.startswith("| В2 |")]
    assert v2, "REVIEW: нет строки «| В2 |»"
    assert "Q29_PARAMS" in v2[0], f"REVIEW В2: нет Q29_PARAMS: {v2[0][:200]}"
    assert any(w in v2[0] for w in ("закрыт", "Закрыто", "решено")), f"REVIEW В2 не закрыт: {v2[0][:200]}"
    q29 = [ln for ln in review if ln.startswith("| Q29 |")]
    assert q29, "REVIEW: нет строки «| Q29 |»"
    assert "ждут решения" not in q29[0], f"REVIEW Q29: осталось «ждут решения»: {q29[0][:200]}"
    print("[info] Q32 INV-3 REVIEW: В2 закрыт, строка Q29 без «ждут решения»")


def test_inv_3_tests_readme_section_describes_registry():
    """INV-3(в) (контентный): раздел README «Названные ячейки-источники (Q29)» описывает Q29_PARAMS, все три
    категории и Q32; нет утверждения, что Q29_UNCONFIRMED действует (упоминание «удалён в Q32» допустимо)."""
    text = _read(README)
    start = text.find("## Названные ячейки-источники (Q29)")
    assert start >= 0, "README: нет раздела «Названные ячейки-источники (Q29)»"
    end = text.find("\n## ", start + 1)
    section = text[start:] if end < 0 else text[start:end]
    assert "Q29_PARAMS" in section, "README: в разделе Q29 нет Q29_PARAMS"
    for cat in ("design_param", "norm", "illustration"):
        assert cat in section, f"README: в разделе Q29 нет категории {cat}"
    assert "Q32" in section, "README: в разделе Q29 нет Q32"
    if "Q29_UNCONFIRMED" in section:
        # Упоминание допустимо только как историческое/состоявшееся («удалён», «История правок: Q32»)
        # или зачёркнутое; утверждения, что реестр ещё действует, быть не должно.
        active = [ln.strip() for ln in section.splitlines()
                  if "Q29_UNCONFIRMED" in ln and "~~" not in ln
                  and not any(w in ln for w in ("удалён", "История правок", "Q32"))]
        assert not active, f"README: Q29_UNCONFIRMED упомянут как действующий: {active}"
    print("\n[info] Q32 INV-3 README: Q29_PARAMS, три категории и Q32 описаны")


# ---------------------------------------------------------------- INV-4: границы и «не ослаблено»
ALLOWED_FILES = {
    "tests/test_B05.py", "tests/test_B06b.py", "tests/test_B07a.py", "tests/test_B10c.py", "tests/test_B10d.py",
    "tests/test_Q29.py", "tests/test_Q32.py", "tests/README.md", "docs/PROGRESS.md",
    "docs/design/REVIEW.md", "IMPROVEMENT-BACKLOG.md", "specs/Q32.md",
}
ALLOWED_REPORT = re.compile(r"reports/[^/]*Q32[^/]*\.md")


def test_inv_4_q32_commits_within_whitelist_and_no_notebooks():
    """INV-4(а,б) (структурный): объединение файлов коммитов «Q32:» ⊂ белый список «Границы»; *.ipynb нет."""
    touched = set()
    for h in Q32_COMMITS:
        touched |= set(_git("diff-tree", "--no-commit-id", "--name-only", "-r", h).splitlines())
    outside = sorted(f for f in touched if f not in ALLOWED_FILES and not ALLOWED_REPORT.fullmatch(f))
    assert not outside, f"файлы вне белого списка Q32: {outside}"
    nb = sorted(f for f in touched if f.endswith(".ipynb"))
    assert not nb, f"коммиты Q32 трогают ноутбуки: {nb}"
    print(f"\n[info] Q32 INV-4: коммитов {len(Q32_COMMITS)}, файлов {len(touched)}: {sorted(touched)}")


def test_inv_4_frozen_sources_equal_base():
    """INV-4(в) (структурный, Q-INV-A): `tests/hours_canon.py`, `PLAN.md`, README курса и занятий 10 и 16
    на HEAD побайтно равны версии Q32_BASE."""
    changed = []
    for rel in FROZEN:
        base = _git("show", f"{Q32_BASE}:{rel}", text=False)
        head = (ROOT / rel).read_bytes()
        if base != head:
            changed.append(rel)
    assert not changed, f"изменены замороженные файлы: {changed}"
    print(f"\n[info] Q32 INV-4: замороженных файлов без изменений {len(FROZEN)}")


def _rel(name):
    return f"tests/test_{name}.py"


def _top_dump(text, names):
    tree = ast.parse(text)
    out = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in names:
            out[node.name] = ast.dump(node)
        elif isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id in names:
                    out[t.id] = ast.dump(node)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id in names:
            out[node.target.id] = ast.dump(node)
    return out


@pytest.mark.parametrize("name", FILES)
def test_inv_4_comparators_and_extractors_ast_equal_base(name):
    """INV-4(г) (структурный, «не ослаблено»): `ast.dump` компараторов и экстракторов из
    `test_Q29.COMPARATORS` на HEAD равен Q32_BASE."""
    names = Q29.COMPARATORS[name]
    base = _top_dump(_git("show", f"{Q32_BASE}:{_rel(name)}"), names)
    head = _top_dump((TESTS / f"test_{name}.py").read_text(encoding="utf-8"), names)
    assert set(base) == set(names), f"{name}: на BASE нет {sorted(set(names) - set(base))}"
    assert set(head) == set(names), f"{name}: на HEAD нет {sorted(set(names) - set(head))}"
    changed = [n for n in names if base[n] != head[n]]
    assert not changed, f"{name}: изменены компараторы/экстракторы: {changed}"
    print(f"\n[info] Q32 INV-4 {name}: AST {len(names)} сущностей равен BASE")


@pytest.fixture(scope="module")
def base_worktree():
    tmp = tempfile.mkdtemp(prefix="q32-base-")
    wt = Path(tmp) / "wt"
    _git("worktree", "add", "--detach", str(wt), Q32_BASE)
    try:
        yield wt
    finally:
        subprocess.run(["git", "worktree", "remove", "--force", str(wt)], cwd=ROOT, capture_output=True,
                       stdin=subprocess.DEVNULL)
        subprocess.run(["git", "worktree", "prune"], cwd=ROOT, capture_output=True, stdin=subprocess.DEVNULL)
        shutil.rmtree(tmp, ignore_errors=True)


def _collect_ids(cwd, name):
    r = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider",
                        _rel(name)], cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                       stdin=subprocess.DEVNULL, timeout=900)
    assert r.returncode == 0, f"collect-only {cwd}/{_rel(name)}: {r.stdout[-1500:]}{r.stderr[-1500:]}"
    return {ln.strip() for ln in r.stdout.splitlines() if "::" in ln}


@pytest.mark.parametrize("name", FILES + ("Q29",))
def test_inv_4_collect_only_node_ids_superset_base(name, base_worktree):
    """INV-4(г) (структурный): node-id файла (пять файлов сверки и test_Q29.py) на HEAD ⊇ Q32_BASE —
    имена тестов сохранены, ничего не потеряно."""
    base_ids = _collect_ids(base_worktree, name)
    head_ids = _collect_ids(ROOT, name)
    assert base_ids, f"{name}: на BASE collect-only пуст"
    missing = sorted(base_ids - head_ids)
    assert not missing, f"{name}: на HEAD пропали node-id: {missing}"
    print(f"\n[info] Q32 INV-4 {name}: node-id BASE {len(base_ids)}, HEAD {len(head_ids)}")


@pytest.mark.parametrize("name", FILES + ("Q29",))
def test_inv_4_skip_xfail_count_not_grown(name):
    """INV-4(г) (структурный): число вхождений skip|xfail (re.I) в шести файлах не больше, чем на Q32_BASE."""
    pat = re.compile(r"skip|xfail", re.I)
    before = len(pat.findall(_git("show", f"{Q32_BASE}:{_rel(name)}")))
    after = len(pat.findall((TESTS / f"test_{name}.py").read_text(encoding="utf-8")))
    assert after <= before, f"{name}: вхождений skip|xfail выросло: BASE {before} → HEAD {after}"
    print(f"\n[info] Q32 INV-4 {name}: skip|xfail {before} → {after}")


def test_inv_4_q29_fast_suite_green():
    """INV-4(д) (исполняемость): `pytest tests/test_Q29.py -q -m "not slow" -p no:cacheprovider` → rc 0."""
    r = subprocess.run([sys.executable, "-m", "pytest", "tests/test_Q29.py", "-q", "-m", "not slow",
                        "-p", "no:cacheprovider"], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", stdin=subprocess.DEVNULL, timeout=900)
    assert r.returncode == 0, f"test_Q29 быстрый набор: rc {r.returncode}\n{r.stdout[-3000:]}\n{r.stderr[-2000:]}"
    print(f"\n[info] Q32 INV-4: test_Q29.py fast rc 0; {r.stdout.strip().splitlines()[-1]}")


# ---------------------------------------------------------------- INV-5: регрессия критерия 3 (slow)
CRITERION3 = ("tests/test_Q29.py", "tests/test_B05.py", "tests/test_B06b.py", "tests/test_B07a.py",
              "tests/test_B10c.py", "tests/test_B10d.py", "tests/test_B14b.py", "tests/test_B29.py")


@pytest.mark.slow
def test_inv_5_criterion3_suite_green():
    """INV-5 (исполняемость, slow): полный набор критерия 3 (`-m "not slow"`, `-p no:cacheprovider`,
    `stdin=DEVNULL`, таймаут 5400 с по tests/README.md) → rc 0 и нет FAILED в stdout."""
    cmd = [sys.executable, "-m", "pytest", *CRITERION3, "-m", "not slow", "-p", "no:cacheprovider", "-q"]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                       stdin=subprocess.DEVNULL, timeout=5400)
    print(f"\n[info] Q32 INV-5: rc {r.returncode}; tail: {r.stdout.strip().splitlines()[-3:]}")
    assert "FAILED" not in r.stdout, f"в наборе критерия 3 есть FAILED:\n{r.stdout[-5000:]}"
    assert r.returncode == 0, f"набор критерия 3 rc {r.returncode}\n{r.stdout[-5000:]}\n{r.stderr[-3000:]}"
