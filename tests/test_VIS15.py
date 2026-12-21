"""VIS-15 — ре-бейзлайн латентных красных полного набора после VIS-08a/09f/135/136.

Спека `specs/VIS-15.md`. Инварианты:
  VIS-139 (B04/Q11/Q16)  T2_ABS_CELL04 == 78 == фактическому индексу markdown-ячейки раздела 04 с опорными
        фразами «\\Delta_1/\\delta = -0.25/0.50/0.75»; карта Q11_T2_DERIVATIONS — ровно 3 ключа на этот индекс
        со значением ("id", "abs"); _t2_actual() == set(), Q11_UNCONFIRMED == {}, num_explained.errors("04") == []
        (EXPLAINED — 3 записи); числа шести markdown-абзацев VIS-08a в 04 подтверждены выводами названных
        code-ячеек; в исходниках test_B04/test_Q11 нет старого «== 81»; детекторы (сдвиг индекса, снятие abs,
        подмена числа в markdown 78/абзаце, подмена anchor Q16) — красные.
  VIS-140 (B14a, вариант (б))  <details> перед hide-input — копия source code-ячейки, из которой удалена только
        ведущая строка `# @title`; в 02/05 `# @title` на 16-й строке сохраняется в копии, в 10/12 ведущая
        директива удаляется; plot_effects и <details> на месте; ноутбуки и site/build_site.py не изменены;
        детекторы подмены копии/срезания встроенного заголовка/возврата ведущего — красные.
  VIS-141 (ENV-06/ENV-16)  по бандлу built_site и независимо по сырым ноутбукам — ровно 55 групп / 122 ячейки;
        группы л02 [83, 84, 85], л04 [64, 65]; синтетика: три code подряд → [0, 1, 2], metadata.slideshow
        игнорируется (VIS-83), граница слайда — ATX-заголовок; удаление code-ячейки из группы меняет счётчики;
        test_ENV06.py содержит точные литералы 55/122; test_ENV16_groups_synthetic зелёный.
  VIS-142 (границы/стражи)  test_ENV01.py: ALLOWED_RX +5 строк от aa858c0 (13/0 от 7edd436, 19/0 от 8ebcf37),
        шаблоны VIS-15 ровно по одному разу; test_VIS09e/09f/135/136 изменены только в разрешённых
        allowlist-узлах (и вне них файлы байт-равны aa858c0 — включая импорты, докстринги и декораторы);
        прочие тесты (включая агрегаторы B-трека и test_Q16) не изменены; ноутбуки/figures/
        site/env/design/course_viz байт-равны aa858c0; границы коммитов `VIS-15:` и детекторы списков и
        синтетической истории.

Тяжёлые агрегаторы сюда не импортируются (они запускают вложенные прогоны сами); вложенных pytest-подпроцессов
нет. Сборка сайта — через фикстуру built_site (conftest). Тест не содержит литерала числа слайдов (ENV-181).
"""
import ast
import copy
import difflib
import json
import re
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
TESTS = ROOT / "tests"
COURSE = ROOT / "1. Дизайн и анализ экспериментов"
C1 = "1. Дизайн и анализ экспериментов"
PRE = "aa858c0"  # HEAD перед VIS-15 (база сравнения границ; спека VIS-15 добавлена в a7a71cd)
PRE_F2 = "1ab6539"  # снимок перед VIS-09f f2 (исторические сравнения VIS-142 ведутся к нему, не к живому дереву)
NB04 = COURSE / "04. Множественное тестирование гипотез" / "lecture.ipynb"
PAGES = {"02": "docs/course-1/l02.ipynb", "05": "docs/course-1/l05.ipynb",
         "10": "docs/course-1/l10.ipynb", "12": "docs/course-1/l12.ipynb"}

sys.path.insert(0, str(TESTS))
import numcheck  # noqa: E402
import num_explained  # noqa: E402
import test_B04 as b04  # noqa: E402
import test_ENV06 as env06  # noqa: E402

TASK_TOPIC_RX = re.compile(r"^VIS-15:")
ACCOUNTING_PATHS = {"IMPROVEMENT-BACKLOG.md", "docs/PROGRESS.md"}

# VIS-142: разрешённые пути задачи (specs/VIS-15.md, «Границы»).
ALLOWED_RX = [
    r"^specs/VIS-15\.md$",
    r"^tests/test_B04\.py$",
    r"^tests/test_Q11\.py$",
    r"^tests/test_Q16\.py$",
    r"^tests/test_B14a\.py$",
    r"^tests/test_ENV06\.py$",
    r"^tests/test_VIS15\.py$",
    r"^tests/test_ENV01\.py$",
    r"^tests/test_VIS09e\.py$",
    r"^tests/test_VIS09f\.py$",
    r"^tests/test_VIS135\.py$",
    r"^tests/test_VIS136\.py$",
    r"^tests/README\.md$",
    r"^reports/(coder|tester|reviewer)-VIS-15\.md$",
    r"^reports/cycles/VIS-15-.*\.json$",
]
FORBIDDEN_RX = [
    r"^1\. Дизайн и анализ экспериментов/.+\.ipynb$",
    r"^figures/", r"^env/", r"^design/", r"^course_viz/", r"^site/", r"^site_build/", r"^research/",
    r"^docs/decisions/",
    r"^IMPROVEMENT-BACKLOG\.md$", r"^docs/PROGRESS\.md$",
    r"^specs/(?!VIS-15\.md$)",
    r"^tests/(?!test_B04\.py$|test_Q11\.py$|test_Q16\.py$|test_B14a\.py$|test_ENV06\.py$|"
    r"test_VIS15\.py$|test_ENV01\.py$|test_VIS09e\.py$|test_VIS09f\.py$|test_VIS135\.py$|"
    r"test_VIS136\.py$|README\.md$)",
    r"^reports/(?!(coder|tester|reviewer)-VIS-15\.md$|cycles/VIS-15-.*\.json$)",
]
REQUIRED_PATHS = (
    "tests/test_B04.py", "tests/test_Q11.py", "tests/test_B14a.py", "tests/test_ENV06.py",
    "tests/test_VIS15.py", "tests/test_ENV01.py", "tests/test_VIS09e.py", "tests/test_VIS09f.py",
    "tests/test_VIS135.py", "tests/test_VIS136.py", "tests/README.md", "reports/coder-VIS-15.md",
)
VIS15_ENV01_RX = [
    r"^specs/VIS-15\.md$",
    r"^tests/test_VIS15\.py$",
    r"^tests/test_Q11\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-15\.md$",
    r"^reports/cycles/VIS-15-.*\.json$",
]
VIS15_ENV01_EXTRAS = [
    r'    r"^specs/VIS-15\.md$",',
    r'    r"^tests/test_VIS15\.py$",',
    r'    r"^tests/test_Q11\.py$",',
    r'    r"^reports/(coder|tester|reviewer)-VIS-15\.md$",',
    r'    r"^reports/cycles/VIS-15-.*\.json$",',
]
VIS16_ENV01_RX = [
    r"^specs/VIS-16\.md$",
    r"^tests/test_VIS16\.py$",
    r"^reports/(coder|tester|reviewer)-VIS-16\.md$",
    r"^reports/cycles/VIS-16-.*\.json$",
]
VIS16_ENV01_EXTRAS = [
    r'    r"^specs/VIS-16\.md$",',
    r'    r"^tests/test_VIS16\.py$",',
    r'    r"^reports/(coder|tester|reviewer)-VIS-16\.md$",',
    r'    r"^reports/cycles/VIS-16-.*\.json$",',
]
# VIS-19: строки блока VIS-19 в test_ENV01 (спека, тест, отчёты, циклы); от aa858c0 — +4 строки (13 всего)
VIS19_ENV01_RX = [
    r'^specs/VIS-19\.md$',
    r'^tests/test_VIS19\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-19\.md$',
    r'^reports/cycles/VIS-19-.*\.json$',
    r'^docs/decisions/0048-.*\.md$',
]
VIS19_ENV01_EXTRAS = [
    r'    r"^specs/VIS-19\.md$",',
    r'    r"^tests/test_VIS19\.py$",',
    r'    r"^reports/(coder|tester|reviewer)-VIS-19\.md$",',
    r'    r"^reports/cycles/VIS-19-.*\.json$",',
    r'    r"^docs/decisions/0048-.*\.md$",',
]
# VIS-20: строки блока VIS-20 в test_ENV01 (спека, тест, отчёты, циклы); от aa858c0 — +4 строки (18 всего)
VIS20_ENV01_RX = [
    r'^specs/VIS-20\.md$',
    r'^tests/test_VIS20\.py$',
    r'^reports/(coder|tester|reviewer)-VIS-20\.md$',
    r'^reports/cycles/VIS-20-.*\.json$',
]
VIS20_ENV01_EXTRAS = [
    r'    r"^specs/VIS-20\.md$",',
    r'    r"^tests/test_VIS20\.py$",',
    r'    r"^reports/(coder|tester|reviewer)-VIS-20\.md$",',
    r'    r"^reports/cycles/VIS-20-.*\.json$",',
]
ENV01_KEEP_RX = [
    r"^tests/test_ENV06\.py$", r"^tests/test_B04\.py$", r"^tests/test_Q16\.py$",
    r"^tests/test_B14a\.py$", r"^tests/test_ENV01\.py$", r"^tests/README\.md$",
    r"^site/build_site\.py$",
]
# VIS-142 (б): изменения относительно aa858c0 ограничены этими узлами.
RESTRICTED_NODES = {
    "tests/test_VIS09e.py": {"fn:_env01_guard_problems"},
    "tests/test_VIS09f.py": {"fn:test_inv_vis134_boundary_task_diff_and_frozen_corpus"},
    "tests/test_VIS135.py": {"fn:_env01_problems", "fn:_vis09e_rebaseline_problems",
                             "fn:_vis09f_rebaseline_problems",
                             "fn:test_inv_vis136_detector_allowlist_and_checks_removed"},
    "tests/test_VIS136.py": {"fn:_env01_problems", "fn:test_inv_vis138_boundaries_and_guards"},
    "tests/test_B14a.py": {"fn:test_inv_5_site_details_before_hide_input"},
    "tests/test_Q11.py": {"fn:test_inv_7_t2_abs_only_for_three_named_tokens"},
    "tests/test_B04.py": {"var:T2_ABS_CELL04"},
    "tests/test_ENV06.py": {"fn:test_ENV16_groups_consistent", "fn:test_ENV16_groups_synthetic"},
}


# ---------------------------------------------------------------- общие помощники

def _git(*args, cwd=ROOT):
    try:
        r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=cwd,
                           capture_output=True, stdin=subprocess.DEVNULL)
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


def _git_text(spec, cwd=ROOT):
    out = _git("show", spec, cwd=cwd)
    return out.decode("utf-8").replace("\r\n", "\n") if out is not None else None


def _j(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _src(cell):
    return _j(cell.get("source"))


def _cid(cell):
    return cell.get("id") or (cell.get("metadata") or {}).get("id")


def _md(src, **meta):
    return {"cell_type": "markdown", "source": src.splitlines(True) or [src], "metadata": meta, "id": "x"}


def _code(src, **meta):
    cell = {"cell_type": "code", "source": src.splitlines(True) or [src], "metadata": meta, "id": "c"}
    cell.setdefault("outputs", [])
    return cell


def _lesson_nb_path(k):
    hits = sorted(COURSE.glob(f"{k}.*/lecture.ipynb")) + sorted(COURSE.glob(f"{k}.*/practice.ipynb"))
    assert len(hits) == 1, (k, hits)
    return hits[0]


def _nb(k):
    return json.loads(_lesson_nb_path(k).read_text(encoding="utf-8"))


def _b14_plot_cell(k):
    hits = [c for c in _nb(k)["cells"] if _cid(c) == "b14-plot"]
    assert len(hits) == 1, (k, len(hits))
    return hits[0]


def _cell_by_marker(cells, marker):
    hits = [c for c in cells if marker in _src(c)]
    assert len(hits) == 1, (marker, len(hits))
    return hits[0]


def _outputs(cell):
    return {"cell_type": "code", "outputs": cell.get("outputs") or []}


def _line_diff_counts(base_src, cur_src):
    diff = list(difflib.unified_diff(base_src.splitlines(), cur_src.splitlines(), lineterm=""))
    added = [ln[1:] for ln in diff if ln.startswith("+") and not ln.startswith("+++")]
    removed = [ln[1:] for ln in diff if ln.startswith("-") and not ln.startswith("---")]
    return added, removed


def _allowed_rx_list(src):
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "ALLOWED_RX"
                                                for t in node.targets):
            return list(ast.literal_eval(node.value))
    return None


def _top_sources(src):
    out = {}
    for node in ast.parse(src).body:
        if isinstance(node, ast.FunctionDef):
            out["fn:" + node.name] = ast.get_source_segment(src, node)
        elif isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name):
                    out["var:" + t.id] = ast.get_source_segment(src, node)
    return out


def _restricted_problems(base_src, cur_src, allowed):
    b, c = _top_sources(base_src), _top_sources(cur_src)
    problems = []
    for key in sorted(set(b) | set(c)):
        if key in allowed:
            if key not in c:
                problems.append(f"удалён разрешённый узел: {key}")
            continue
        if key not in c:
            problems.append(f"удалено вне разрешённых мест: {key}")
        elif key not in b:
            problems.append(f"добавлено вне разрешённых мест: {key}")
        elif b[key] != c[key]:
            problems.append(f"изменено вне разрешённых мест: {key}")
    return problems


def _allowed_line_spans(src, allowed):
    """Диапазоны строк (1-based, включительно) разрешённых верхнеуровневых узлов (с декораторами)."""
    spans = []
    for node in ast.parse(src).body:
        key = None
        if isinstance(node, ast.FunctionDef):
            key = "fn:" + node.name
        elif isinstance(node, ast.Assign):
            names = [t.id for t in node.targets if isinstance(t, ast.Name)]
            key = "var:" + names[0] if len(names) == 1 else None
        if key in allowed:
            start = node.lineno
            for d in getattr(node, "decorator_list", []) or []:
                start = min(start, d.lineno)
            spans.append((start, node.end_lineno))
    return sorted(spans)


def _outside_lines(src, allowed):
    """Строки файла вне разрешённых узлов (импорты, докстринг, комментарии, прочие функции/константы)."""
    drop = set()
    for a, b in _allowed_line_spans(src, allowed):
        drop.update(range(a, b + 1))
    return [ln for i, ln in enumerate(src.splitlines(), 1) if i not in drop]


# ---------------------------------------------------------------- VIS-139 (B04/Q11/Q16)

def _vis08a_result_md_04():
    src = (TESTS / "test_VIS08a.py").read_text(encoding="utf-8")
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "RESULT_MD"
                                                for t in node.targets):
            rows = ast.literal_eval(node.value)
            return [r for r in rows if r[0] == "04"]
    raise AssertionError("RESULT_MD не найден в tests/test_VIS08a.py")


def test_inv_vis139_index_and_map_match_fact():
    """VIS-139: индекс раздела 04 = факту (78); карта — ровно 3 токена на этот индекс; T2 пуст; Q16 чист."""
    cells = _nb("04")["cells"]
    h, sec = b04._section_cells(cells)
    md_idx = [i for i, c in enumerate(cells) if c.get("cell_type") == "markdown"
              and any(c is x for x in sec)]
    factual = [i for i in md_idx if "\\Delta_1/\\delta = -0.25" in _src(cells[i])]
    assert len(factual) == 1, (h, md_idx, factual)
    assert b04.T2_ABS_CELL04 == 78 == factual[0], (b04.T2_ABS_CELL04, factual, h, md_idx)
    m = b04.Q11_T2_DERIVATIONS
    assert len(m) == 3, m
    assert set(m) == {("04", 78, t) for t in ("0.25", "0.50", "0.75")}, m
    assert set(m.values()) == {("id", "abs")}, m
    for t in ("0.25", "0.50", "0.75"):
        assert _src(cells[78]).count(f"\\Delta_1/\\delta = -{t}") == 1, t
    assert b04._t2_actual() == set()
    assert b04.Q11_UNCONFIRMED == {}
    assert num_explained.errors("04") == []
    assert len(num_explained.EXPLAINED) == 3
    assert len([e for e in num_explained.EXPLAINED if e["lesson"] == "04"]) == 2
    b04_src = (TESTS / "test_B04.py").read_text(encoding="utf-8")
    q11_src = (TESTS / "test_Q11.py").read_text(encoding="utf-8")
    assert "== 81" not in b04_src and "== 81" not in q11_src
    assert "T2_ABS_CELL04 = 78" in b04_src
    assert "== 78" in q11_src


def test_inv_vis139_detectors(monkeypatch):
    """VIS-139, детекторы: сдвиг индекса в карте, снятие abs, подмена числа в markdown 78 и в абзацах
    VIS-08a, подмена anchor Q16 — красные."""
    cells = _nb("04")["cells"]
    _, sec = b04._section_cells(cells)
    code04 = [c for c in sec if c.get("cell_type") == "code"]
    # (а) сдвиг индекса в карте: _t2_actual() падает на опорной фразе
    for shifted in (77, 79):
        mut = {("04", shifted, t): ("id", "abs") for t in ("0.25", "0.50", "0.75")}
        with monkeypatch.context() as mp:
            mp.setattr(b04, "Q11_T2_DERIVATIONS", mut)
            with pytest.raises(AssertionError, match="не markdown раздела 04"):
                b04._t2_actual()
    # (б) снятие abs: unconfirmed == три токена
    with monkeypatch.context() as mp:
        mp.setattr(b04, "Q11_T2_DERIVATIONS", {})
        got = b04._t2_actual()
        assert got == {("04", "0.25"), ("04", "0.50"), ("04", "0.75")}, got
    # (в) подмена числа в markdown 78 (0.25 -> 0.99): _t2_unconfirmed ловит токен
    bad = copy.deepcopy(cells)
    src78 = _src(bad[78])
    assert "\\Delta_1/\\delta = -0.25" in src78
    bad[78]["source"] = [src78.replace("\\Delta_1/\\delta = -0.25", "\\Delta_1/\\delta = -0.99", 1)]
    caught = b04._t2_unconfirmed([bad[78]], code04, "04", [78])
    assert ("04", "0.99") in caught, caught
    # (г) шесть markdown-абзацев VIS-08a в 04: все числа подтверждены; подмена цифры — красная
    result_md = _vis08a_result_md_04()
    assert len(result_md) == 6, result_md
    number_checked = 0
    for _key, md_marker, code_marker in result_md:
        md_cell = _cell_by_marker(cells, md_marker)
        code_cell = _cell_by_marker(cells, code_marker)
        assert md_cell.get("cell_type") == "markdown" and code_cell.get("cell_type") == "code"
        text = _src(md_cell)
        tokens = [m.group(0) for m in numcheck.NUM_RE.finditer(text)]
        assert numcheck.unconfirmed(tokens, [_outputs(code_cell)], ("id",)) == [], md_marker
        mutated = re.sub(r"\d", "9", text, count=1)
        if mutated == text:
            continue
        number_checked += 1
        mut_tokens = [m.group(0) for m in numcheck.NUM_RE.finditer(mutated)]
        assert numcheck.unconfirmed(mut_tokens, [_outputs(code_cell)], ("id",)), md_marker
    assert number_checked >= 5, number_checked
    # Q16: подмена anchor/числа — num_explained.errors("04") не пуст; контроль — пуст
    assert num_explained.errors("04") == []
    for old, new in (("занятие 05", "занятие 07"), ("Гейткипинг из ([занятие 08](", "Гейткипинг из ([занятие 09](")):
        cs = copy.deepcopy(cells)
        n = 0
        for c in cs:
            if c.get("cell_type") == "markdown":
                s = _src(c)
                if old in s:
                    c["source"] = [s.replace(old, new)]
                    n += 1
        assert n >= 1, old
        assert num_explained.errors("04", cs) != [], (old, new)


# ---------------------------------------------------------------- VIS-140 (B14a: details = source минус ведущая # @title)

def _b14_code_index(page):
    """Индекс hide-input code-ячейки b14-plot на странице сайта (metadata.id сохранён сборкой)."""
    hits = [i for i, c in enumerate(page["cells"])
            if c.get("cell_type") == "code"
            and (c.get("metadata") or {}).get("id") == "b14-plot"
            and "hide-input" in ((c.get("metadata") or {}).get("tags") or [])]
    assert len(hits) == 1, len(hits)
    return hits[0]


def _details_copy_problems(page):
    """Правило (б): <details> перед hide-input b14-plot = source минус ведущая строка # @title."""
    problems = []
    cells = page["cells"]
    code_i = _b14_code_index(page)
    prev = cells[code_i - 1] if code_i > 0 else None
    if prev is None or prev.get("cell_type") != "markdown":
        return ["перед hide-input b14-plot не markdown-ячейка"]
    text = _src(prev)
    code_src = _src(cells[code_i])
    if not text.startswith("<details>"):
        problems.append("details не в начале")
    if "plot_effects" in code_src and "plot_effects" not in text:
        problems.append("в details нет plot_effects")
    m = re.search(r"```python\n(.*?)\n```", text, re.S)
    if not m:
        problems.append("в details нет блока python")
        return problems
    lines = code_src.split("\n")
    if lines and lines[0].lstrip().startswith("# @title"):
        lines = lines[1:]
    expected = "\n".join(lines)
    if m.group(1).strip("\n") != expected.strip("\n"):
        problems.append("копия details != source code-ячейки минус ведущая # @title")
    return problems


@pytest.mark.parametrize("k", ("02", "05", "10", "12"))
def test_inv_vis140_details_copy_rule(k, built_site):
    """VIS-140: в 02/05 # @title (16-я строка source) есть в копии; в 10/12 ведущая директива удалена."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-1500:]
    page = json.loads((built_site.out / PAGES[k]).read_text(encoding="utf-8"))
    assert _details_copy_problems(page) == [], (k, _details_copy_problems(page))
    code_i = _b14_code_index(page)
    prev = page["cells"][code_i - 1]
    copy_code = re.search(r"```python\n(.*?)\n```", _src(prev), re.S).group(1)
    nb_src = _src(_b14_plot_cell(k))
    nb_lines = nb_src.split("\n")
    # вариант (б), не (а): ноутбуки не изменены, код-ячейка страницы = source ноутбука
    assert _src(page["cells"][code_i]) == nb_src
    if nb_lines[0].lstrip().startswith("# @title"):
        assert k in ("10", "12"), k
        assert "# @title" not in copy_code
    else:
        assert k in ("02", "05"), k
        assert nb_lines[15].lstrip().startswith("# @title"), (k, nb_lines[14:17])
        assert copy_code.count("# @title Код графика") == 1
        assert "plot_effects" in _src(prev)


def test_inv_vis140_detector_copy_mutations(built_site):
    """VIS-140, детекторы: подмена копии (срезать встроенный заголовок в 02/05, вернуть ведущий в 10/12,
    заменить строку кода) — красная."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-1500:]
    for k in ("02", "05"):
        page = json.loads((built_site.out / PAGES[k]).read_text(encoding="utf-8"))
        i = _b14_code_index(page) - 1
        text = _src(page["cells"][i])
        mut_text = text.replace("# @title Код графика\n", "", 1)
        assert mut_text != text
        mut = copy.deepcopy(page)
        mut["cells"][i]["source"] = [mut_text]
        assert _details_copy_problems(mut), f"{k}: срезание встроенного # @title не поймано"
        mut = copy.deepcopy(page)
        mut_text = _src(page["cells"][i]).replace("def plot_effects", "def other_effects", 1)
        assert mut_text != _src(page["cells"][i])
        mut["cells"][i]["source"] = [mut_text]
        assert _details_copy_problems(mut), f"{k}: подмена строки кода не поймана"
    for k in ("10", "12"):
        page = json.loads((built_site.out / PAGES[k]).read_text(encoding="utf-8"))
        i = _b14_code_index(page) - 1
        text = _src(page["cells"][i])
        mut_text = text.replace("```python\n", "```python\n# @title Код графика\n", 1)
        assert mut_text != text
        mut = copy.deepcopy(page)
        mut["cells"][i]["source"] = [mut_text]
        assert _details_copy_problems(mut), f"{k}: возврат ведущего # @title не пойман"
        mut = copy.deepcopy(page)
        mut_text = text.replace("def plot_", "def other_", 1)
        assert mut_text != text
        mut["cells"][i]["source"] = [mut_text]
        assert _details_copy_problems(mut), f"{k}: подмена строки кода не поймана"


# ---------------------------------------------------------------- VIS-141 (ENV-06/ENV-16: 55 групп / 122 ячейки)

def _raw_env_totals(env, mutate=None):
    total_g = total_c = 0
    groups_by = {}
    count_lessons = 0
    for folder in sorted(COURSE.iterdir()):
        if not folder.is_dir():
            continue
        nbs = sorted(folder.glob("*.ipynb"))
        if not nbs:
            continue
        assert len(nbs) == 1, (folder, nbs)
        num = folder.name.split(". ", 1)[0]
        nb = json.loads(nbs[0].read_text(encoding="utf-8"))
        if mutate is not None:
            nb = mutate(num, nb)
        kind = "l" if nbs[0].name == "lecture.ipynb" else "p"
        data = env.build_lesson_data(nb, SimpleNamespace(id=num, slug=f"{kind}{num}"))
        total_g += len(data["groups"])
        total_c += sum(len(g["cells"]) for g in data["groups"])
        groups_by[num] = [g["cells"] for g in data["groups"]]
        count_lessons += 1
    return (total_g, total_c), groups_by, count_lessons


def test_inv_vis141_env16_counts(built_site):
    """VIS-141: бандл и независимый пересчёт дают 55/122; группы л02/л04; литералы и синтетика ENV-06."""
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-1500:]
    env_dir = built_site.out / "env"
    manifest = json.loads((env_dir / "manifest.json").read_text(encoding="utf-8"))
    lessons = manifest["lessons"]
    assert len(lessons) == 24, len(lessons)
    total_g = total_c = 0
    for l in lessons:
        data = json.loads((env_dir / l["data"]["path"]).read_text(encoding="utf-8"))
        assert data["groups"] == l["groups"], l["id"]
        total_g += len(data["groups"])
        total_c += sum(len(g["cells"]) for g in data["groups"])
    assert (total_g, total_c) == (55, 122), (total_g, total_c)
    (raw_g, raw_c), groups_by, n_lessons = _raw_env_totals(env06.env)
    assert n_lessons == 24, n_lessons
    assert (raw_g, raw_c) == (55, 122), (raw_g, raw_c)
    assert groups_by["02"] == [[94, 95, 96]], groups_by["02"]
    assert groups_by["04"] == [[64, 65]], groups_by["04"]
    env06_src = (TESTS / "test_ENV06.py").read_text(encoding="utf-8")
    assert "assert total_groups == 55" in env06_src
    assert "assert total_cells == 122" in env06_src
    env06.test_ENV16_groups_synthetic()


def test_inv_vis141_detectors():
    """VIS-141, детекторы: синтетика (3 code; ATX-заголовок режет слайд; md-не-заголовок; solution/hide-input),
    metadata.slideshow игнорируется (VIS-83), удаление code-ячейки из группы л02 меняет пару 55/122."""
    env = env06.env
    lesson = SimpleNamespace(id="9.99", slug="x99")

    data = env.build_lesson_data({"cells": [_code("a = 1"), _code("b = 2"), _code("c = 3")]}, lesson)
    assert len(data["groups"]) == 1 and data["groups"][0]["cells"] == [0, 1, 2]

    data = env.build_lesson_data({"cells": [_code("a = 1"), _md("## Заголовок"), _code("c = 3")]}, lesson)
    assert data["groups"] == []
    assert data["cells"][0]["slide"] != data["cells"][2]["slide"]

    data = env.build_lesson_data({"cells": [_code("a = 1"), _md("текст"), _code("c = 3")]}, lesson)
    assert data["groups"] == []
    for meta in ({"tags": ["solution"]}, {"tags": ["hide-input"]}):
        data = env.build_lesson_data({"cells": [_code("a = 1"), _code("b = 2", **meta), _code("c = 3")]}, lesson)
        assert data["groups"] == []

    # VIS-83: metadata.slideshow в чтении игнорируется — groups и slides те же, что без меток
    with_marks = {"cells": [
        _code("a = 1", slideshow={"slide_type": "slide"}),
        _code("b = 2", slideshow={"slide_type": "fragment"}),
        _code("c = 3"),
    ]}
    without = copy.deepcopy(with_marks)
    for c in without["cells"]:
        c["metadata"].pop("slideshow", None)
    d_with = env.build_lesson_data(with_marks, lesson)
    d_without = env.build_lesson_data(without, lesson)
    assert d_with["groups"] == d_without["groups"]
    assert d_with["slides"] == d_without["slides"]
    assert d_with["groups"][0]["cells"] == [0, 1, 2]

    base_pair, base_groups, _ = _raw_env_totals(env)
    assert base_pair == (55, 122)
    assert base_groups["02"] == [[94, 95, 96]]

    def drop_middle(num, nb):
        if num == "02":
            nb = copy.deepcopy(nb)
            del nb["cells"][95]
        return nb

    mut_pair, _, _ = _raw_env_totals(env, drop_middle)
    assert mut_pair != base_pair and mut_pair != (55, 122), mut_pair


# ---------------------------------------------------------------- VIS-142 (границы и стражи)

def _env01_allowlist_problems(cur_src, pre_src):
    problems = []
    cur_rx = _allowed_rx_list(cur_src)
    pre_rx = _allowed_rx_list(pre_src)
    if cur_rx is None or pre_rx is None:
        return ["test_ENV01: нет ALLOWED_RX"]
    if cur_rx[:len(pre_rx)] != pre_rx:
        problems.append("ALLOWED_RX изменён не только добавлением строк в конец")
    if cur_rx[len(pre_rx):] != VIS15_ENV01_RX + VIS16_ENV01_RX + VIS19_ENV01_RX + VIS20_ENV01_RX:
        problems.append(f"добавлены не те строки: {cur_rx[len(pre_rx):]}")
    for rx in VIS15_ENV01_RX + VIS16_ENV01_RX + VIS19_ENV01_RX + VIS20_ENV01_RX + ENV01_KEEP_RX:
        if cur_rx.count(rx) != 1:
            problems.append(f"{rx}: встречается {cur_rx.count(rx)} раз, ожидался 1")
    added, removed = _line_diff_counts(pre_src, cur_src)
    if added != VIS15_ENV01_EXTRAS + VIS16_ENV01_EXTRAS + VIS19_ENV01_EXTRAS + VIS20_ENV01_EXTRAS or removed:
        problems.append(f"строки диффа: +{added} / -{removed}")
    return problems


def test_inv_vis142_env01_allowlist():
    """VIS-142 (а) + VIS-19: ALLOWED_RX — +5 строк VIS-15, +4 строки VIS-16 и +5 строк VIS-19 (спека, тест,
    отчёты, циклы, ADR 0048; 14 всего от aa858c0), счётчики 22/0 (7edd436) и 28/0 (8ebcf37), списки без потерь."""
    cur_src = (TESTS / "test_ENV01.py").read_text(encoding="utf-8")
    pre_src = _git_text(f"{PRE}:tests/test_ENV01.py")
    base7 = _git_text("7edd436:tests/test_ENV01.py")
    base8e = _git_text("8ebcf37:tests/test_ENV01.py")
    assert pre_src and base7 and base8e
    assert _env01_allowlist_problems(cur_src, pre_src) == [], _env01_allowlist_problems(cur_src, pre_src)
    assert _line_diff_counts(pre_src, cur_src) == (
        VIS15_ENV01_EXTRAS + VIS16_ENV01_EXTRAS + VIS19_ENV01_EXTRAS + VIS20_ENV01_EXTRAS, []), \
        _line_diff_counts(pre_src, cur_src)
    assert len(_line_diff_counts(base7, cur_src)[0]) == 26 and _line_diff_counts(base7, cur_src)[1] == []
    assert len(_line_diff_counts(base8e, cur_src)[0]) == 32 and _line_diff_counts(base8e, cur_src)[1] == []
    # детекторы: удаление/дубликат/лишняя строка/снятие проверки — красные (VIS-15, VIS-16 и VIS-19)
    for line in VIS15_ENV01_EXTRAS + VIS16_ENV01_EXTRAS + VIS19_ENV01_EXTRAS + VIS20_ENV01_EXTRAS:
        mut = cur_src.replace(line + "\n", "", 1)
        assert mut != cur_src and _env01_allowlist_problems(mut, pre_src), f"удаление {line!r} не поймано"
    mut = cur_src.replace(VIS15_ENV01_EXTRAS[1] + "\n", VIS15_ENV01_EXTRAS[1] + "\n" + VIS15_ENV01_EXTRAS[1] + "\n", 1)
    assert mut != cur_src and _env01_allowlist_problems(mut, pre_src), "дубликат строки VIS-15 не пойман"
    mut = cur_src.replace(VIS16_ENV01_EXTRAS[1] + "\n", VIS16_ENV01_EXTRAS[1] + "\n" + VIS16_ENV01_EXTRAS[1] + "\n", 1)
    assert mut != cur_src and _env01_allowlist_problems(mut, pre_src), "дубликат строки VIS-16 не пойман"
    mut = cur_src.replace(VIS19_ENV01_EXTRAS[1] + "\n", VIS19_ENV01_EXTRAS[1] + "\n" + VIS19_ENV01_EXTRAS[1] + "\n", 1)
    assert mut != cur_src and _env01_allowlist_problems(mut, pre_src), "дубликат строки VIS-19 не пойман"
    mut = cur_src.replace(VIS15_ENV01_EXTRAS[1] + "\n", VIS15_ENV01_EXTRAS[1] + "\n    r\"^env/css/app\\.css$\",\n", 1)
    assert mut != cur_src and _env01_allowlist_problems(mut, pre_src), "лишняя строка allowlist не поймана"
    mut = cur_src.replace(VIS16_ENV01_EXTRAS[1] + "\n", VIS16_ENV01_EXTRAS[1] + "\n    r\"^env/css/app\\.css$\",\n", 1)
    assert mut != cur_src and _env01_allowlist_problems(mut, pre_src), "лишняя строка VIS-16 не поймана"
    mut = cur_src.replace(VIS19_ENV01_EXTRAS[1] + "\n", VIS19_ENV01_EXTRAS[1] + "\n    r\"^env/css/app\\.css$\",\n", 1)
    assert mut != cur_src and _env01_allowlist_problems(mut, pre_src), "лишняя строка VIS-19 не поймана"
    mut = cur_src.replace(VIS20_ENV01_EXTRAS[1] + "\n", VIS20_ENV01_EXTRAS[1] + "\n" + VIS20_ENV01_EXTRAS[1] + "\n", 1)
    assert mut != cur_src and _env01_allowlist_problems(mut, pre_src), "дубликат строки VIS-20 не пойман"
    mut = cur_src.replace(VIS20_ENV01_EXTRAS[1] + "\n", VIS20_ENV01_EXTRAS[1] + "\n    r\"^env/css/app\\.css$\",\n", 1)
    assert mut != cur_src and _env01_allowlist_problems(mut, pre_src), "лишняя строка VIS-20 не поймана"
    mut = cur_src.replace("ALLOWED_RX = [", "ALLOWED_RX = [  # mutant\n", 1)
    assert mut != cur_src and _env01_allowlist_problems(mut, pre_src), "снятие проверки ALLOWED_RX не поймано"


def test_inv_vis142_restricted_nodes_and_frozen_areas():
    """VIS-142 (б): 09e/f/135/136, B04/Q11/B14a/ENV06 изменены только в разрешённых узлах; остальные тесты
    и замороженные области (ноутбуки/figures/site/env/design/course_viz, viz-figures.json) равны aa858c0."""
    for rel, allowed in RESTRICTED_NODES.items():
        base_src = _git_text(f"{PRE}:{rel}")
        assert base_src is not None, rel
        cur_src = _git_text(f"{PRE_F2}:{rel}")
        assert cur_src is not None, (PRE_F2, rel)
        probs = _restricted_problems(base_src, cur_src, allowed)
        assert probs == [], (rel, probs[:10])
        assert all(k in _top_sources(cur_src) for k in allowed), (rel, sorted(allowed))
    # test_Q16 не менялся (снимок PRE_F2; VIS-09f f2 его не трогает)
    base_q16 = _git_text(f"{PRE}:tests/test_Q16.py")
    assert base_q16 and _git_text(f"{PRE_F2}:tests/test_Q16.py") == base_q16
    # все прочие пути (включая агрегаторы B-трека) не изменены относительно PRE на снимке PRE_F2
    changed = _git("diff", "--name-only", PRE, PRE_F2) or b""
    changed = [ln for ln in changed.decode("utf-8").splitlines() if ln]
    outside = [p for p in changed if p not in ACCOUNTING_PATHS
               and not any(re.match(rx, p) for rx in ALLOWED_RX)]
    assert outside == [], f"изменены файлы вне разрешённых путей: {outside}"
    frozen = _git("diff", "--name-only", PRE, PRE_F2, "--", "1. Дизайн и анализ экспериментов", "figures", "site",
                  "env", "design", "course_viz", "reports/viz-figures.json")
    assert frozen is not None
    assert [ln for ln in frozen.decode("utf-8").splitlines() if ln] == [], "замороженные области изменены"
    # детектор: лишняя функция в test_VIS09e.py — красный (снимок PRE_F2)
    base_09e = _git_text(f"{PRE}:tests/test_VIS09e.py")
    cur_09e = _git_text(f"{PRE_F2}:tests/test_VIS09e.py")
    assert base_09e and cur_09e
    assert _restricted_problems(base_09e, cur_09e + "\n\ndef _unexpected_helper():\n    return 1\n",
                                RESTRICTED_NODES["tests/test_VIS09e.py"]), "лишний узел в test_VIS09e не пойман"
    # детектор: правка body-функции вне разрешённых — красный
    mut = cur_09e.replace("def test_inv_127_guards_not_weakened(built_site):",
                          "def test_inv_127_guards_not_weakened(built_site):  # mutant", 1)
    assert mut != cur_09e and _restricted_problems(base_09e, mut, RESTRICTED_NODES["tests/test_VIS09e.py"])


def test_inv_vis142_restricted_outside_bytes_equal():
    """VIS-142 (б), усиление тестера: вне разрешённых узлов 09e/09f/135/136 и B04/Q11/B14a/ENV06 файлы
    байт-равны aa858c0 — включая импорты, докстринг, комментарии и декораторы (AST-срез только функций/
    присваиваний их не видел). Детекторы: изменение импорта/докстринга и правка тела вне разрешённых — красные;
    правка внутри разрешённого узла срез не меняет."""
    for rel, allowed in RESTRICTED_NODES.items():
        base_src = _git_text(f"{PRE}:{rel}")
        assert base_src is not None, rel
        cur_src = _git_text(f"{PRE_F2}:{rel}")
        assert cur_src is not None, (PRE_F2, rel)
        base_out = _outside_lines(base_src, allowed)
        cur_out = _outside_lines(cur_src, allowed)
        assert base_out == cur_out, (rel, [
            (i, a, b) for i, (a, b) in enumerate(zip(base_out, cur_out)) if a != b][:5]
            or (len(base_out), len(cur_out)))
        # разрешённые узлы реально вырезаются (срез не пустой и не равен файлу целиком)
        assert _allowed_line_spans(cur_src, allowed), rel
        assert len(_outside_lines(cur_src, allowed)) < len(cur_src.splitlines()), rel
        # детектор: новый импорт вне разрешённых узлов — красный
        mut = "import os\n" + cur_src
        assert _outside_lines(mut, allowed) != base_out, f"{rel}: новый импорт не пойман"
        # детектор: лишняя строка комментария вне узлов — красная
        mut = "# mutant outside allowed\n" + cur_src
        assert _outside_lines(mut, allowed) != base_out, f"{rel}: правка вне узлов не поймана"
        # детектор: правка внутри разрешённого узла срез не ломает (она вне сравнения этого теста)
        spans = [s for s in _allowed_line_spans(cur_src, allowed) if s[1] > s[0]]
        if spans:
            a, _b = spans[0]
            lines = cur_src.splitlines()
            lines.insert(a, "# mutant inside allowed")
            mut = "\n".join(lines) + ("\n" if cur_src.endswith("\n") else "")
            assert mut != cur_src
            assert _outside_lines(mut, allowed) == base_out, f"{rel}: правка разрешённого узла попала в срез"


def _start_commit(cwd=ROOT):
    out = _git("log", "--format=%H", "--reverse", "--", "specs/VIS-15.md", cwd=cwd)
    if out is None:
        return None
    lines = [ln.strip() for ln in out.decode("utf-8").splitlines() if ln.strip()]
    return lines[0] if lines else None


def _is_ancestor(a, b, cwd=ROOT):
    return _git("merge-base", "--is-ancestor", a, b, cwd=cwd) is not None


def _commit_subject(sha, cwd=ROOT):
    out = _git("show", "-s", "--format=%s", sha, cwd=cwd)
    return out.decode("utf-8").strip() if out is not None else ""


def _commit_paths(sha, cwd=ROOT):
    out = _git("show", "--name-only", "--format=", sha, cwd=cwd)
    return [ln for ln in (out or b"").decode("utf-8").splitlines() if ln]


def _vis15_window(cwd=ROOT):
    """Коммиты `VIS-15:` от коммита спеки до последнего коммита `VIS-15:`, меняющего tests/test_VIS15.py
    (без чисто учётных коммитов; коммит с учётным и ещё каким-то путём не игнорируется)."""
    start = _start_commit(cwd)
    if start is None:
        return [], start, None
    out = _git("log", "--format=%H", f"{start}..HEAD", cwd=cwd) or b""
    newer = [ln.strip() for ln in out.decode("utf-8").splitlines() if ln.strip()]
    ordered = [start] + list(reversed(newer))
    end = None
    for h in ordered:
        if not TASK_TOPIC_RX.match(_commit_subject(h, cwd)):
            continue
        if "tests/test_VIS15.py" in _commit_paths(h, cwd):
            end = h
    if end is None:
        return [], start, None
    commits = []
    for h in ordered:
        if not _is_ancestor(h, end, cwd):
            continue
        if not TASK_TOPIC_RX.match(_commit_subject(h, cwd)):
            continue
        paths = _commit_paths(h, cwd)
        if not paths or set(paths) <= ACCOUNTING_PATHS:
            continue
        commits.append(h)
    return commits, start, end


def _task_paths(commits, cwd=ROOT):
    paths = set()
    for h in commits:
        paths |= set(_commit_paths(h, cwd)) - ACCOUNTING_PATHS
    return sorted(paths)


def _outside_allowed(paths):
    return [p for p in paths if not any(re.match(rx, p) for rx in ALLOWED_RX)]


def _forbidden_hits(paths):
    return [p for p in paths if any(re.search(rx, p) for rx in FORBIDDEN_RX)]


def _synthetic_repo(root, commits):
    repo = root
    repo.mkdir(parents=True)
    if _git("init", "-q", cwd=repo) is None:
        pytest.skip("в окружении нет git: синтетическая история для детектора невозможна")
    shas = []
    for msg, rels in commits:
        for rel in rels:
            path = repo / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(msg + "\n", encoding="utf-8")
        ok = _git("add", "-A", cwd=repo) is not None
        ok = ok and _git("-c", "user.name=vis15", "-c", "user.email=vis15@example.com",
                         "commit", "-q", "-m", msg, cwd=repo) is not None
        head = _git("rev-parse", "HEAD", cwd=repo) if ok else None
        sha = head.decode("ascii").strip() if head else None
        assert sha and sha not in shas, f"синтетический коммит «{msg}» не создан"
        shas.append(sha)
    return repo, shas


def test_inv_vis142_task_boundaries():
    """VIS-142 (в): коммиты `VIS-15:` ⊆ разрешённых путей; обязательные файлы в диффе; учётные исключены."""
    start = _start_commit()
    if start is None:
        pytest.skip("нет коммита specs/VIS-15.md")
    commits, _, end = _vis15_window()
    assert end is not None, "нет коммита VIS-15:, меняющего tests/test_VIS15.py"
    assert commits, "окно VIS-15: пусто"
    paths = _task_paths(commits)
    assert _outside_allowed(paths) == [], f"вне разрешённых путей: {_outside_allowed(paths)}"
    assert _forbidden_hits(paths) == [], f"запрещённые пути в диффе: {_forbidden_hits(paths)}"
    for rel in REQUIRED_PATHS:
        assert rel in paths, f"{rel} не вошёл в дифф VIS-15"
    for rel in ACCOUNTING_PATHS:
        assert rel not in paths, f"учётный путь {rel} попал в дифф VIS-15"
    print("VIS-142 boundaries: OK, commits:", len(commits), "paths:", paths)


def test_inv_vis142_detector_synthetic_history(tmp_path):
    """VIS-142 (г), детекторы: окно `VIS-15:` без учётных коммитов; запрещённые пути (figures/site/ноутбук/
    чужой тест/чужой отчёт) ловятся; «учётный» коммит с запрещённым путём не игнорируется; чужой коммит после
    спеки и `VIS-15:`-коммит после закрытия в дифф не входят."""
    repo, (_base, spec, accounting, impl, _later) = _synthetic_repo(tmp_path / "task", [
        ("base", ["README.md"]),
        ("VIS-15: спека", ["specs/VIS-15.md"]),
        ("VIS-15: учёт", ["IMPROVEMENT-BACKLOG.md", "docs/PROGRESS.md"]),
        ("VIS-15: реализация", ["tests/test_VIS15.py", "tests/test_B04.py"]),
        ("после", ["figures/runner.py"]),
    ])
    assert _start_commit(cwd=repo) == spec
    commits, _, end = _vis15_window(cwd=repo)
    assert end == impl
    assert set(commits) == {spec, impl}, commits
    assert accounting not in commits
    paths = _task_paths(commits, cwd=repo)
    assert "IMPROVEMENT-BACKLOG.md" not in paths and "docs/PROGRESS.md" not in paths
    assert _outside_allowed(paths) == [] and _forbidden_hits(paths) == []

    forbidden = ["figures/l02/manifest.json", "site/build_site.py",
                 "1. Дизайн и анализ экспериментов/04. Множественное тестирование гипотез/lecture.ipynb",
                 "tests/test_OTHER.py", "reports/coder-OTHER.md"]
    repo2, (_b2, _spec2, _impl2, _l2) = _synthetic_repo(tmp_path / "mutant", [
        ("base", ["README.md"]),
        ("VIS-15: спека", ["specs/VIS-15.md"]),
        ("VIS-15: реализация", ["tests/test_VIS15.py"] + forbidden),
        ("после", ["tests/test_B05.py"]),
    ])
    commits2, _, _ = _vis15_window(cwd=repo2)
    paths2 = _task_paths(commits2, cwd=repo2)
    for rel in forbidden:
        assert rel in paths2 and rel in _outside_allowed(paths2) and rel in _forbidden_hits(paths2), rel

    repo3, (_b3, _spec3, acc3, _i3, _l3) = _synthetic_repo(tmp_path / "accounting_mutant", [
        ("base", ["README.md"]),
        ("VIS-15: спека", ["specs/VIS-15.md"]),
        ("VIS-15: учёт", ["IMPROVEMENT-BACKLOG.md", "figures/runner.py"]),
        ("VIS-15: реализация", ["tests/test_VIS15.py"]),
        ("после", ["tests/test_B05.py"]),
    ])
    commits3, _, _ = _vis15_window(cwd=repo3)
    assert acc3 in commits3, "коммит с неучётным путём не должен игнорироваться"
    paths3 = _task_paths(commits3, cwd=repo3)
    assert "figures/runner.py" in _forbidden_hits(paths3)
    assert "IMPROVEMENT-BACKLOG.md" not in paths3

    repo4, (_b4, spec4, impl4, _l4, _l5) = _synthetic_repo(tmp_path / "after", [
        ("base", ["README.md"]),
        ("VIS-15: спека", ["specs/VIS-15.md"]),
        ("VIS-15: реализация", ["tests/test_VIS15.py"]),
        ("VIS-15: после закрытия", ["figures/runner.py"]),
        ("чужой: правка", ["tests/test_B05.py"]),
    ])
    commits4, _, end4 = _vis15_window(cwd=repo4)
    assert set(commits4) == {spec4, impl4}, commits4
    assert end4 == impl4
    assert "figures/runner.py" not in _task_paths(commits4, cwd=repo4)
