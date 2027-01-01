"""Тесты спеки B01 (INV-1…INV-11). INV-4 покрыт META-4 в tests/test_meta_structure.py.

Корпус и константы — по разделу «Инварианты для тестов» specs/B01.md.
"""
import ast
import json
import re
import subprocess
import sys
from copy import deepcopy
from pathlib import Path
from urllib.parse import quote, unquote

import pytest

ROOT = Path(__file__).resolve().parents[1]
C1 = ROOT / "1. Дизайн и анализ экспериментов"
LESSON_RE = re.compile(r"^(\d{2}|П\d+)\. ")
OLD = r"(?:1\.0[1-8]|2\.0[1-9]|2\.1[01]|3\.0[12])"
GH_TREE = "https://github.com/Alberelloo/Hypothesis-Testing-Course/tree/main/"
GH_RE = re.compile(
    r"^https://github\.com/Alberelloo/Hypothesis-Testing-Course/(tree|blob)/main/(.+)$"
)
LINK = re.compile(r"\]\(\s*(<[^>\n]+>|[^)\s]+)")


def _subdirs(path):
    return sorted(d for d in path.iterdir() if d.is_dir())


def _prefix(d):
    return LESSON_RE.match(d.name).group(1)


lessons = [d for d in _subdirs(C1) if LESSON_RE.match(d.name)]
C1_PREFIXES = {_prefix(d) for d in lessons}


def lesson_of(path):
    """Папка занятия (прямой потомок C1), в которой лежит файл, или None."""
    rel = path.relative_to(C1)
    if len(rel.parts) > 1 and LESSON_RE.match(rel.parts[0]):
        return C1 / rel.parts[0]
    return None


def nb_load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _src(cell):
    s = cell["source"]
    return "".join(s) if isinstance(s, list) else s


def nb_markdown_text(path):
    nb = nb_load(path)
    return "\n".join(_src(c) for c in nb["cells"] if c["cell_type"] == "markdown")


def nb_code_text(path):
    nb = nb_load(path)
    return "\n".join(_src(c) for c in nb["cells"] if c["cell_type"] == "code")


# Корпус markdown: ipynb (markdown-ячейки), README.md и *.py под C1 (весь текст).
def _corpus_md_files():
    out = []
    for p in sorted(C1.rglob("*")):
        if p.suffix == ".ipynb":
            out.append((p, "md_nb"))
        elif p.name == "README.md" or p.suffix == ".py":
            out.append((p, "text"))
    return out


def md_corpus_text(path, kind):
    if kind == "md_nb":
        return nb_markdown_text(path)
    return path.read_text(encoding="utf-8")


CORPUS = _corpus_md_files()
CORPUS_IDS = [str(p.relative_to(C1)) for p, _ in CORPUS]
# Без .py (INV-1b, INV-2, INV-7)
CORPUS_NO_PY = [(p, k) for p, k in CORPUS if p.suffix != ".py"]
CORPUS_NO_PY_IDS = [str(p.relative_to(C1)) for p, _ in CORPUS_NO_PY]
NB_FILES = sorted(C1.rglob("*.ipynb"))
NB_IDS = [str(p.relative_to(C1)) for p in NB_FILES]
CODE_NB = [p for p in NB_FILES]


def ctx(text, m, w=40):
    s = max(0, m.start() - w)
    e = min(len(text), m.end() + w)
    return repr(text[s:e])


def _fmt(matches, text):
    return "\n".join(
        f"    совпадение {m.group(0)!r} в позиции {m.start()}: {ctx(text, m)}" for m in matches
    )


# ---------------------------------------------------------------- INV-1a
R_RULES = {
    "R2": r"(?i)(лекци|заняти|практик|семинар)\w*\s+\[?" + OLD + r"(?!\d)",
    "R3": r"\[" + OLD + r"\]\(",
    "R4": r"\((?:см\.\s*)?" + OLD + r"\)",
    "R5": r"(?m)^#\s+" + OLD + r"\.",
    "R6": r"\*\*Опирается на:\*\*[^\n]*?(?:" + OLD + r"|[123]\.П)",
    "R7": r"(?i)см\.\s+" + OLD + r"(?!\d)",
    "R8": r"(?i)модул\w*\s+[23](?!\d)",
}


@pytest.mark.parametrize("rule", ["R1"], ids=["R1"])
def test_inv_1a_R1_markdown_and_code(rule):
    """INV-1a R1 = [123]\\.П\\d+ ни в корпусе markdown, ни в корпусе code."""
    pat = re.compile(r"[123]\.П\d+")
    problems = []
    for p, kind in CORPUS:
        text = md_corpus_text(p, kind)
        problems += [f"{p.relative_to(C1)} [markdown]\n{_fmt([m], text)}" for m in pat.finditer(text)]
    for p in NB_FILES:
        text = nb_code_text(p)
        problems += [f"{p.relative_to(C1)} [code]\n{_fmt([m], text)}" for m in pat.finditer(text)]
    assert not problems, "R1 нашёл старые номера семинаров:\n" + "\n".join(problems)


@pytest.mark.parametrize("rule", list(R_RULES), ids=list(R_RULES))
def test_inv_1a_rules_markdown(rule):
    """INV-1a R2…R8: ни одно правило не находит совпадений в корпусе markdown.
    Отступление от спеки: тест параметризован по правилу, а не по (правило, файл);
    имя файла печатается в сообщении каждого совпадения."""
    pat = re.compile(R_RULES[rule])
    problems = []
    for p, kind in CORPUS:
        text = md_corpus_text(p, kind)
        for m in pat.finditer(text):
            problems.append(f"{p.relative_to(C1)}\n{_fmt([m], text)}")
    assert not problems, f"{rule} нашёл совпадения:\n" + "\n".join(problems)


# ---------------------------------------------------------------- INV-1b
ALLOW = [
    ("06", "lecture.ipynb", "1.08 млн ₽", 1),
    ("11", "lecture.ipynb", "Средняя оценка 1.01 близка", 1),
    ("16", "lecture.ipynb", "2.14 у нас и 2.09 в пакете", 1),
    ("16", "lecture.ipynb", "(2.28 против 2.09)", 1),
    ("16", "lecture.ipynb", "случайные 2.09", 1),
    ("16", "lecture.ipynb", "RR от 1.05 до 1.42", 1),
    ("16", "lecture.ipynb", "общая оценка 2.09", 1),
    ("П1", "practice.ipynb", "выручку теста на 1.05", 2),
    ("П4", "practice.ipynb", "в **2.06 раза**", 1),
    ("П4", "practice.ipynb", r"1.04 \cdot 0.95", 1),
    # B10c: порог R-hat, не номер лекции (детектор старой нумерации; фрагменты точные, детектор не ослаблен)
    ("13", "lecture.ipynb", r"\hat R \le 1.01", 1),
    ("13", "lecture.ipynb", "Пороги 1.01 и 400", 1),
    # ENV-37d-fix2: PSI по уровню продаж 1.02 (число из вывода cell-085 ноутбука П3), не номер лекции —
    # фрагмент точный, детектор не ослаблен (тот же приём, что B10c)
    ("П3", "practice.ipynb", "по уровню продаж 1.02", 1),
    # PLAN-REG-2 (не порядок): переписанная лекция 01 (L01-04) — два числа вывода, похожие на старые
    # номера; фрагменты точные, детектор не ослаблен
    ("01", "lecture.ipynb", "перцентильного (0.94, 1.07) шириной 0.13", 1),
    ("01", "lecture.ipynb", "кластерный — 1.05: 95% ДИ", 1),
]


@pytest.mark.parametrize("path,kind", CORPUS_NO_PY, ids=CORPUS_NO_PY_IDS)
def test_inv_1b_allowlist(path, kind):
    """INV-1b: каждое совпадение `(?<![\\d.,])OLD(?![\\d%])` в markdown (без .py)
    лежит внутри разрешённого фрагмента allowlist для этого файла."""
    text = md_corpus_text(path, kind)
    pat = re.compile(r"(?<![\d.,])" + OLD + r"(?![\d%])")
    matches = list(pat.finditer(text))
    lesson = lesson_of(path)
    intervals = []
    if lesson is not None:
        for pref, fname, frag, _n in ALLOW:
            if not _prefix(lesson) == pref or path.name != fname:
                continue
            for fm in re.finditer(re.escape(frag), text):
                intervals.append((fm.start(), fm.end(), frag))
    unexpected = [
        m for m in matches
        if not any(s <= m.start() and m.end() <= e for s, e, _ in intervals)
    ]
    print(f"[info] {path.relative_to(C1)}: совпадений OLD = {len(matches)}, "
          f"разрешённых фрагментов = {len(intervals)}")
    assert not unexpected, (
        "непразрешённые совпадения OLD (не из allowlist):\n" + _fmt(unexpected, text)
    )


# ---------------------------------------------------------------- INV-2
def _links_of(path, kind):
    text = md_corpus_text(path, kind)
    return [m.group(1).strip("<>") for m in LINK.finditer(text)]


def _classify(t, path):
    """Возвращает ('skip'|'gh'|'rel', payload)."""
    if t.startswith(("#", "data:", "attachment:", "mailto:")):
        return "skip", None
    m = GH_RE.match(t)
    if m:
        return "gh", (m.group(1), unquote(m.group(2).split("#")[0]).rstrip("/"))
    if t.startswith(("http://", "https://")):
        return "skip", None
    return "rel", unquote(t.split("#")[0])


@pytest.mark.parametrize("path,kind", CORPUS_NO_PY, ids=CORPUS_NO_PY_IDS)
def test_inv_2_links_resolve(path, kind):
    """INV-2: GitHub-ссылки на Курс I ведут на существующие пути (tree — на папку);
    относительные ссылки разрешаются от папки файла."""
    problems = []
    gh_c1 = 0
    for t in _links_of(path, kind):
        cls, payload = _classify(t, path)
        if cls == "gh":
            typ, p = payload
            if (ROOT / p).exists() is False:
                problems.append(f"GitHub-ссылка на несуществующий путь: {p!r} (тип {typ})")
            if p.startswith("1. Дизайн и анализ экспериментов/"):
                gh_c1 += 1
                if typ == "tree" and not (ROOT / p).is_dir():
                    problems.append(f"tree-ссылка не на папку: {p!r}")
        elif cls == "rel":
            target = (path.parent / payload).resolve()
            if not target.exists():
                problems.append(f"относительная ссылка не существует: {payload!r}")
    print(f"[info] {path.relative_to(C1)}: GitHub-ссылок на пути Курса I = {gh_c1}")
    assert not problems, "\n".join(problems)


@pytest.mark.parametrize("path,kind", CORPUS_NO_PY, ids=CORPUS_NO_PY_IDS)
def test_inv_2b_no_relative_cross_lesson(path, kind):
    """INV-2b: относительные ссылки из занятия не выходят за его папку."""
    lesson = lesson_of(path)
    if lesson is None:
        pytest.skip("файл вне папки занятия")
    problems = []
    for t in _links_of(path, kind):
        cls, payload = _classify(t, path)
        if cls != "rel":
            continue
        target = (path.parent / payload).resolve()
        if not target.is_relative_to(lesson.resolve()):
            problems.append(f"относительная ссылка уходит из занятия: {payload!r} -> {target}")
    assert not problems, "\n".join(problems)


def test_inv_2_d3_format_info():
    """INV-2 (D3, требуемый результат п.3): каждая ссылка на путь Курса I в markdown
    имеет вид GH tree-ссылки. Счётчик blob- и относительных ссылок на другие занятия
    печатается как информация."""
    bad = []
    counts = {"tree": 0, "blob": 0}
    for p, kind in CORPUS_NO_PY:
        for t in _links_of(p, kind):
            cls, payload = _classify(t, p)
            if cls != "gh":
                continue
            typ, path_ = payload
            if path_.startswith("1. Дизайн и анализ экспериментов/"):
                counts[typ] += 1
                if typ != "tree":
                    bad.append(f"{p.relative_to(C1)}: {t}")
    print(f"[info] GitHub-ссылки на Курс I по типу: {counts}")
    assert not bad, "ссылки на Курс I не в формате tree (D3):\n" + "\n".join(bad)


# ---------------------------------------------------------------- INV-3
RAW_BASE = "https://raw.githubusercontent.com/Alberelloo/Hypothesis-Testing-Course/main/"


def _raw_base_in_cell(tree, consts_here, consts_before):
    """Базовый raw-URL есть в ячейке: строковой константой (подстрока, как в спеке INV-3a) либо
    именем, которому он присвоен в точности — строкой выше в этой же ячейке или в одной из
    предыдущих code-ячеек (consts_before). Другое значение имени (чужой URL, суффикс) не считается."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and RAW_BASE in node.value:
            return True
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            values = [consts_before[node.id]] if node.id in consts_before else []
            if node.id in consts_here and consts_here[node.id][0] < node.lineno:
                values.append(consts_here[node.id][1])
            if any(v == RAW_BASE for v in values):
                return True
    return False


def _ast_view(text):
    """Код ячейки без magic-строк (спека INV-3a) и номера оставшихся строк в text (0-based)."""
    rows = text.split("\n")
    orig = [n for n, row in enumerate(rows) if not row.lstrip().startswith(("%", "!"))]
    return "\n".join(rows[n] for n in orig), orig


def _span(node, orig):
    """Срез узла в исходном тексте ячейки: (строка, байт-колонка, строка, байт-колонка)."""
    return orig[node.lineno - 1], node.col_offset, orig[node.end_lineno - 1], node.end_col_offset


def _single_target(node):
    """Имя единственной цели присваивания либо None."""
    if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
        return node.targets[0].id
    return None


def _parse_seminar_paths(nb):
    """Все ссылки на данные семинара — в порядке ячеек и строк исходника, а не последняя (ENV-08-fix2).

    nb — разобранный json practice.ipynb (не путь: мутации гоняются в памяти). Возвращает список
    словарей, по одному на каждое присваивание REPO_PATH = <строка> (ast.literal_eval; скобки дают
    одну константу) и по одному на каждое присваивание LOCAL_PATH, которому не досталось REPO_PATH.
    Явное правило пары: REPO_PATH сочетается с ближайшим предшествующим присваиванием
    LOCAL_PATH = Path(<строка>) — в той же ячейке строкой выше или в предыдущей code-ячейке.
    LOCAL_PATH, за которым до следующего LOCAL_PATH нет REPO_PATH, попадает в список с repo=None;
    REPO_PATH без предшествующего LOCAL_PATH — с local=None: тест обязан это видеть, а не пропускать.
    Порядок списка — по ноутбуку; первая ссылка — ячейка загрузки данных.
    Поля: index (номер ячейки ссылки), cell (её текст), local, repo, raw_ok (базовый raw-URL
    разрешается в ячейке ссылки, см. _raw_base_in_cell), raw_literal (он стоит в ней литералом),
    а также срезы узлов для мутаций: repo_span (значение REPO_PATH), repo_stmt (присваивание
    целиком), local_index, local_span (аргумент Path), local_stmt.
    """
    refs, consts, local, local_used = [], {}, None, True
    local_cell = local_index = local_span = local_stmt = None  # нет пары — срезы не нужны
    for i, cell in enumerate(nb["cells"]):
        if cell["cell_type"] != "code":
            continue
        src, orig = _ast_view(_src(cell))
        try:
            tree = ast.parse(src)
        except SyntaxError:
            continue
        nodes = sorted((n for n in ast.walk(tree) if isinstance(n, ast.Assign)),
                       key=lambda n: (n.lineno, n.col_offset))
        consts_here = {}
        for node in nodes:
            name = _single_target(node)
            try:
                val = ast.literal_eval(node.value)
            except ValueError:
                continue
            if name and isinstance(val, str):
                consts_here[name] = (node.lineno, val)
        raw_ok = _raw_base_in_cell(tree, consts_here, consts)
        raw_literal = any(isinstance(n, ast.Constant) and isinstance(n.value, str) and RAW_BASE in n.value
                          for n in ast.walk(tree))
        for node in nodes:
            name = _single_target(node)
            if name == "LOCAL_PATH":
                if local is not None and not local_used:
                    refs.append({"index": local_index, "cell": local_cell, "local": local, "repo": None,
                                 "raw_ok": True, "raw_literal": True})
                v = node.value
                local = None
                if (isinstance(v, ast.Call) and isinstance(v.func, ast.Name)
                        and v.func.id == "Path" and len(v.args) == 1
                        and isinstance(v.args[0], ast.Constant) and isinstance(v.args[0].value, str)):
                    local = v.args[0].value
                    local_span = _span(v.args[0], orig)
                local_cell, local_index, local_used = _src(cell), i, False
                local_stmt = _span(node, orig)
            elif name == "REPO_PATH":
                try:
                    val = ast.literal_eval(node.value)
                except ValueError:
                    continue
                if isinstance(val, str):
                    refs.append({"index": i, "cell": _src(cell), "local": local, "repo": val,
                                 "raw_ok": raw_ok, "raw_literal": raw_literal,
                                 "repo_span": _span(node.value, orig), "repo_stmt": _span(node, orig),
                                 "local_index": local_index, "local_span": local_span,
                                 "local_stmt": local_stmt})
                    local_used = True
        consts.update({k: v[1] for k, v in consts_here.items()})
    if local is not None and not local_used:
        refs.append({"index": local_index, "cell": local_cell, "local": local, "repo": None,
                     "raw_ok": True, "raw_literal": True})
    return refs


def _seminar_path_problems(nb, lesson, root=ROOT):
    """INV-3a по каждой ссылке: пустой список — все ссылки семинара разрешаются."""
    problems = []
    for ref in _parse_seminar_paths(nb):
        local, repo, where = ref["local"], ref["repo"], f"ячейка #{ref['index']}"
        if repo is None:
            problems.append(f"{where}: LOCAL_PATH={local!r} без парного REPO_PATH")
            continue
        if local is None:
            problems.append(f"{where}: REPO_PATH={repo!r} без парного LOCAL_PATH")
            continue
        if not (lesson / local).is_file():
            problems.append(f"{where}: нет файла {local!r} относительно папки семинара")
        else:
            first = (lesson / local).read_text(encoding="utf-8").splitlines()
            if not (first and first[0].strip()):
                problems.append(f"{where}: первая строка файла {local!r} пуста")
        if not (root / repo).is_file():
            problems.append(f"{where}: REPO_PATH не существует: {repo!r}")
        elif (lesson / local).is_file() and (root / repo).resolve() != (lesson / local).resolve():
            problems.append(f"{where}: REPO_PATH {repo!r} и LOCAL_PATH {local!r} указывают на разные файлы")
        if not ref["raw_ok"]:
            problems.append(f"{where}: в ячейке REPO_PATH нет базового raw-URL (литералом или именем с тем же значением)")
        if "quote(REPO_PATH)" not in ref["cell"]:
            problems.append(f"{where}: в ячейке REPO_PATH нет выражения quote(REPO_PATH)")
    return problems


SEMINARS = [d for d in lessons if _prefix(d).startswith("П")]
SEMINAR_IDS = [_prefix(d) for d in SEMINARS]


def test_inv_3a_repo_path_set():
    """INV-3a: REPO_PATH есть в семинарах П2, П3, П4 (и только в тех, что перечислены)."""
    with_repo = set()
    for d in SEMINARS:
        if _parse_seminar_paths(nb_load(d / "practice.ipynb")):
            with_repo.add(_prefix(d))
    print(f"[info] семинары с REPO_PATH: {sorted(with_repo)}")
    assert {"П2", "П3", "П4"} <= with_repo, f"REPO_PATH найден в {sorted(with_repo)}"


@pytest.mark.parametrize("lesson", SEMINARS, ids=SEMINAR_IDS)
def test_inv_3a_seminar_data_paths(lesson):
    """INV-3a: каждая ссылка на данные (все ячейки с LOCAL_PATH/REPO_PATH, а не последняя):
    LOCAL_PATH и REPO_PATH существуют, указывают на один файл; quote(REPO_PATH) стоит в той же
    ячейке, а базовый raw-URL в ней же — литералом или именем с тем же значением."""
    nb = nb_load(lesson / "practice.ipynb")
    if not _parse_seminar_paths(nb):
        pytest.skip("семинар без путей к данным (не входит в INV-3a)")
    assert not _seminar_path_problems(nb, lesson), "\n".join(_seminar_path_problems(nb, lesson))


def _mutated(nb, index, cuts):
    """Копия ноутбука, где в code-ячейке index заменены срезы cuts = [(start, end, new)] —
    байтовые смещения текста ячейки. В памяти: файл ноутбука не трогается."""
    nb2 = deepcopy(nb)
    data = _src(nb2["cells"][index]).encode("utf-8")
    for start, end, new in sorted(cuts, reverse=True):
        data = data[:start] + new.encode("utf-8") + data[end:]
    nb2["cells"][index]["source"] = data.decode("utf-8")
    return nb2


def _cuts(nb, index, spans):
    """Срезы AST (строка, байт-колонка, строка, байт-колонка, new) → байтовые смещения текста ячейки."""
    rows = _src(nb["cells"][index]).split("\n")
    offs, acc = [], 0
    for row in rows:
        offs.append(acc)
        acc += len(row.encode("utf-8")) + 1
    return [(offs[l1] + c1, offs[l2] + c2, new) for l1, c1, l2, c2, new in spans]


def _text_cuts(nb, index, pairs):
    """Срезы по подстроке: [(old, new)] → байтовые смещения всех вхождений old в ячейке
    (в одной ячейке бывает несколько ссылок — заменяются все, иначе мутация неполная)."""
    data = _src(nb["cells"][index]).encode("utf-8")
    out = []
    for old, new in pairs:
        needle, start, found = old.encode("utf-8"), 0, 0
        while (s := data.find(needle, start)) >= 0:
            out.append((s, s + len(needle), new))
            found, start = found + 1, s + len(needle)
        assert found, f"ячейка #{index}: нет подстроки {old!r}"
    return out


def _raw_base_literal_cuts(nb):
    """Срезы всех строковых констант ноутбука, равных базовому raw-URL: [(index, cuts)]."""
    out = []
    for i, cell in enumerate(nb["cells"]):
        if cell["cell_type"] != "code":
            continue
        code, orig = _ast_view(_src(cell))
        try:
            tree = ast.parse(code)
        except SyntaxError:
            continue
        spans = [_span(n, orig) + ('"https://example.invalid/"',) for n in ast.walk(tree)
                 if isinstance(n, ast.Constant) and n.value == RAW_BASE]
        if spans:
            out.append((i, _cuts(nb, i, spans)))
    return out


@pytest.mark.parametrize("lesson", SEMINARS, ids=SEMINAR_IDS)
def test_inv_3a_seminar_data_paths_detect_mutations(lesson):
    """INV-3a, детекторы (мутации в памяти): неверный путь в ЛЮБОЙ ячейке с путями — красный,
    включая непоследние ячейки (старый парсер брал последнюю и такие мутации пропускал)."""
    nb = nb_load(lesson / "practice.ipynb")
    refs = _parse_seminar_paths(nb)
    if not refs:
        pytest.skip("семинар без путей к данным (не входит в INV-3a)")
    assert not _seminar_path_problems(nb, lesson), "немутант красный — детектор проверять нельзя"
    missed, checked = [], 0

    def expect(label, where, mutant, *fragments):
        nonlocal checked
        checked += 1
        got = _seminar_path_problems(mutant, lesson)
        if not any(where in p and any(f in p for f in fragments) for p in got):
            missed.append(f"{label}, {where}: {got}")

    for ref in refs:
        where, i, li = f"ячейка #{ref['index']}", ref["index"], ref["local_index"]
        name = ref["repo"].rsplit("/", 1)[-1]
        expect("REPO_PATH → несуществующий", where,
               _mutated(nb, i, _cuts(nb, i, [ref["repo_span"] + (f'"data/__missing__/{name}"',)])),
               f"REPO_PATH не существует: 'data/__missing__/{name}'")
        expect("LOCAL_PATH → несуществующий", where,
               _mutated(nb, li, _cuts(nb, li, [ref["local_span"] + ('"data/__missing__.csv"',)])),
               "нет файла 'data/__missing__.csv'")
        expect("строка REPO_PATH удалена", where,
               _mutated(nb, i, _cuts(nb, i, [ref["repo_stmt"] + ("",)])),
               f"LOCAL_PATH={ref['local']!r} без парного REPO_PATH")
        expect("строка LOCAL_PATH удалена", where,
               _mutated(nb, li, _cuts(nb, li, [ref["local_stmt"] + ("",)])),
               "без парного LOCAL_PATH", "указывают на разные файлы")
        expect("quote(REPO_PATH) заменён", where,
               _mutated(nb, i, _text_cuts(nb, i, [("quote(REPO_PATH)", "quote(LOCAL_PATH)")])),
               "нет выражения quote(REPO_PATH)")
        if len(refs) > 1:
            other = next(r for r in refs if r["repo"] != ref["repo"])
            expect("REPO_PATH → другой существующий файл", where,
                   _mutated(nb, i, _cuts(nb, i, [ref["repo_span"] + (f'"{other["repo"]}"',)])),
                   f"REPO_PATH {other['repo']!r} и LOCAL_PATH {ref['local']!r} указывают на разные файлы")
    via_name = [r for r in refs if not r["raw_literal"]]
    if via_name:
        cuts = _raw_base_literal_cuts(nb)
        assert cuts, "raw-URL через имя, но присваиваний с литералом нет"
        mutant = deepcopy(nb)
        for i, cell_cuts in cuts:
            mutant = _mutated(mutant, i, cell_cuts)
        for ref in via_name:
            expect("базовый raw-URL заменён на чужой", f"ячейка #{ref['index']}", mutant,
                   "нет базового raw-URL")
    assert not missed, "мутации не обнаружены:\n" + "\n".join(missed)
    assert checked >= 5 * len(refs), f"проверено {checked} мутаций, ожидалось не меньше {5 * len(refs)}"


@pytest.mark.parametrize("path", NB_FILES, ids=NB_IDS)
def test_inv_3b_relative_reads(path):
    """INV-3b: read_csv/readfile с относительным путём указывают на существующий файл."""
    code = nb_code_text(path)
    dm = re.search(r"^\s*DATA\s*=\s*['\"]([^'\"]+)['\"]", code, re.M)
    pat = re.compile(r"(?:read_csv|readfile)\(\s*(?:(DATA)\s*\+\s*)?['\"]([^'\"{}]+)['\"]")
    matches = list(pat.finditer(code))
    lesson = lesson_of(path)
    problems = []
    for m in matches:
        g2 = m.group(2)
        if g2.startswith("http"):
            continue
        if m.group(1):
            if not dm:
                problems.append(f"DATA не задан, а {m.group(0)!r}")
                continue
            rel = dm.group(1) + g2
        else:
            rel = g2
        target = lesson / rel
        if not target.is_file():
            problems.append(f"нет файла {rel!r} относительно {lesson.name}")
    print(f"[info] {path.relative_to(C1)}: относительных read_csv/readfile = "
          f"{sum(1 for m in matches if not m.group(2).startswith('http'))}")
    assert not problems, "\n".join(problems)


# ---------------------------------------------------------------- INV-5
REF = re.compile(r"(?i)(лекци|заняти|практик|семинар)\w*\s+(\d{2}|П\d+)\b(?:\s+и\s+(\d{2}|П\d+)\b)?")
COURSE2_PRE = re.compile(r"Курс\w*\s+II[\s,(]*$")
COURSE2_REF = re.compile(r"Курс\w*\s+II\b")
COURSE2_NUM = re.compile(r"заняти\w*\s+(\d{2})(?:\s+и\s+(\d{2}))?")


@pytest.mark.parametrize("path,kind", CORPUS, ids=CORPUS_IDS)
def test_inv_5_course1_refs(path, kind):
    """INV-5 (Курс I): «лекция/занятие/практика/семинар NN|ПN» указывает на существующее
    занятие Курса I; ссылки внутри окна «Курс II (» — на Курс II."""
    text = md_corpus_text(path, kind)
    problems = []
    n = 0
    for m in REF.finditer(text):
        window = text[max(0, m.start() - 20):m.start()]
        if COURSE2_PRE.search(window):
            continue
        n += 1
        for g in (m.group(2), m.group(3)):
            if g and g not in C1_PREFIXES:
                problems.append(f"ссылка на несуществующее занятие {g!r}:\n{_fmt([m], text)}")
    print(f"[info] {path.relative_to(C1)}: ссылок «занятие NN» на Курс I = {n}")
    assert not problems, "\n".join(problems)


@pytest.mark.parametrize("path,kind", CORPUS, ids=CORPUS_IDS)
def test_inv_5_seminar_refs(path, kind):
    """INV-5 (семинары): каждое «ПN» (не после «Курс II») — существующий семинар Курса I."""
    text = md_corpus_text(path, kind)
    pat = re.compile(r"(?<![\w.])П(\d+)(?!\w)")
    problems = []
    for m in pat.finditer(text):
        window = text[max(0, m.start() - 20):m.start()]
        if COURSE2_PRE.search(window):
            continue
        if "П" + m.group(1) not in C1_PREFIXES:
            problems.append(f"несуществующий семинар {m.group(0)!r}:\n{_fmt([m], text)}")
    assert not problems, "\n".join(problems)


@pytest.mark.parametrize("path,kind", CORPUS, ids=CORPUS_IDS)
def test_inv_5_course2_no_path_links(path, kind):
    """INV-5 (после выделения Курса II): материалы курса не ссылаются на удалённую папку
    «2. Causal Inference» путём — только текстом «Курс II, занятие NN»."""
    text = md_corpus_text(path, kind)
    assert "2. Causal Inference" not in text, (
        f"{path.relative_to(C1)}: ссылка на удалённую папку Курса II; "
        "нужна текстовая ссылка «Курс II, занятие NN»"
    )

def test_inv_5_course2_refs_count_info():
    """INV-5 (информация): число мест «Курс II … занятие NN» по всему корпусу (ожидание 5)."""
    total = 0
    where = []
    for p, kind in CORPUS:
        text = md_corpus_text(p, kind)
        for m in COURSE2_REF.finditer(text):
            if COURSE2_NUM.search(text[m.end():m.end() + 40]):
                total += 1
                where.append(str(p.relative_to(C1)))
    print(f"[info] мест Курс II с номером занятия: {total} (ожидание 5): {where}")


# ---------------------------------------------------------------- INV-6
OLD_PATHS = [
    "AB Тесты",
    "1.%20AB%20%D0%A2%D0%B5%D1%81%D1%82%D1%8B",
    "Квази-эксперименты",
    "2.%20%D0%9A%D0%B2%D0%B0%D0%B7%D0%B8",
    "Теоретический блок/",
    "Практический блок/",
    "%D0%A2%D0%B5%D0%BE%D1%80%D0%B5%D1%82%D0%B8%D1%87%D0%B5%D1%81%D0%BA%D0%B8%D0%B9%20%D0%B1%D0%BB%D0%BE%D0%BA",
    "%D0%9F%D1%80%D0%B0%D0%BA%D1%82%D0%B8%D1%87%D0%B5%D1%81%D0%BA%D0%B8%D0%B9%20%D0%B1%D0%BB%D0%BE%D0%BA",
]
RAW_FILES = sorted(p for p in C1.rglob("*") if p.suffix in (".ipynb", ".md", ".py"))
RAW_IDS = [str(p.relative_to(C1)) for p in RAW_FILES]


@pytest.mark.parametrize("path", RAW_FILES, ids=RAW_IDS)
def test_inv_6_no_old_paths(path):
    """INV-6: в сыром тексте ipynb/md/py Курса I нет старых путей и имени модуля."""
    raw = path.read_text(encoding="utf-8")
    found = [s for s in OLD_PATHS if s in raw]
    assert not found, f"найдены старые подстроки {found} в {path.relative_to(C1)}"


# ---------------------------------------------------------------- INV-7
DEP = "**Опирается на:**"
TOKEN = re.compile(r"^(\d{2}|П\d+)$")
DEP_FILES = [(p, k) for p, k in CORPUS_NO_PY if DEP in md_corpus_text(p, k)]
DEP_IDS = [str(p.relative_to(C1)) for p, _ in DEP_FILES]


PLAN_DEP_TOKEN = re.compile(r"^I\.(\d\d|П\d)$")


def test_inv_7_marker_count():
    """INV-7 (информация/контроль): «Опирается на:» — в 7 ноутбуках семинаров (П1–П7/practice.ipynb).
    ENV-60: паспорт убран из README занятий (один источник правды, CLAUDE.md §3.3) — вторая копия опор
    семинара не README, а строка PLAN.md «| I.ПN |» (здесь: строка есть, опоры — занятия Курса I)."""
    cnt = [str(p.relative_to(C1)) for p, k in CORPUS_NO_PY if DEP in md_corpus_text(p, k)]
    print(f"[info] файлов с «Опирается на:» = {len(cnt)}: {cnt}")
    # B07a (ADR 0008): + README и practice.ipynb П7 → 10 (смена ожидаемого состояния, не ослабление)
    # B13-P5 (ADR 0031): + README и practice.ipynb П5 → 12 (смена ожидаемого состояния, не ослабление)
    # B13-P6 (ADR 0032): + README и practice.ipynb П6 → 14 (смена ожидаемого состояния, не ослабление)
    # ENV-60: − 7 README семинаров (паспорт убран из исходника, опоры — PLAN.md) → 7 (смена ожидаемого состояния)
    assert len(cnt) == 7, f"ожидалось 7 файлов, найдено {len(cnt)}"
    assert all(Path(c).name == "practice.ipynb" for c in cnt), cnt
    assert {_prefix((C1 / c).parent) for c in cnt} == {f"П{n}" for n in range(1, 8)}, cnt
    # ни в одном README/лекции корпуса поля нет (детектор возврата паспорта)
    readme_md = [str(p.relative_to(C1)) for p, k in CORPUS_NO_PY if p.suffix == ".md"]
    assert not [c for c in cnt if c in readme_md], f"«Опирается на:» вернулось в README: {[c for c in cnt if c in readme_md]}"
    # вторая копия опор каждого семинара — строка PLAN.md «| I.ПN |»: ячейка опор — занятия Курса I
    plan_rows = {m.group(1): line for line in (ROOT / "PLAN.md").read_text(encoding="utf-8").splitlines()
                 if (m := re.match(r"^\| I\.(П\d) \|", line))}
    assert sorted(plan_rows) == [f"П{n}" for n in range(1, 8)], sorted(plan_rows)
    for sem, line in plan_rows.items():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        deps = [t.strip() for t in cells[4].split(",")]
        assert deps and all(PLAN_DEP_TOKEN.match(t) and t[2:] in C1_PREFIXES for t in deps), (sem, cells[4])
    # опоры только назад и равны эталону спеки — INV-4 (tests/test_B03.py) по тому же PLAN.md


@pytest.mark.parametrize("path,kind", DEP_FILES, ids=DEP_IDS)
def test_inv_7_depends_on_format(path, kind):
    """INV-7: токены «Опирается на:» — NN или ПN, существующие занятия Курса I."""
    text = md_corpus_text(path, kind)
    problems = []
    for line in text.splitlines():
        if DEP not in line:
            continue
        body = line.split(DEP, 1)[1].split(" · ")[0]
        for tok in body.split(","):
            tok = tok.strip()
            if not TOKEN.match(tok):
                problems.append(f"токен не в формате D1: {tok!r} в {line!r}")
            elif tok not in C1_PREFIXES:
                problems.append(f"несуществующее занятие {tok!r} в {line!r}")
    assert not problems, "\n".join(problems)


def test_inv_7_p4_module():
    """INV-7: в первой ячейке П4/practice.ipynb есть «**Модуль:** A/B тестирование»."""
    p4 = [d for d in lessons if _prefix(d) == "П4"][0] / "practice.ipynb"
    first = _src(nb_load(p4)["cells"][0])
    assert "**Модуль:** A/B тестирование" in first, "в первой ячейке П4 нет «**Модуль:** A/B тестирование»"


# ---------------------------------------------------------------- git helpers
def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def _b01_commits():
    """Коммиты B01 по теме (`B01:`), от старого к новому. Процессные коммиты
    без префикса (например 554f5bb) сюда не попадают."""
    log = _git("log", "--reverse", "--format=%H%x09%s").splitlines()
    commits = []
    for line in log:
        h, _, subj = line.partition("\t")
        if subj.startswith("B01:"):
            commits.append(h)
    if not commits:
        pytest.fail("нет коммита B01 (тема начинается с 'B01:')")
    return commits


def _b01_base():
    """База A: родитель самого раннего коммита B01 (d57a36f)."""
    return _git("rev-parse", f"{_b01_commits()[0]}^").strip()


def _b01_files(commit_list=None):
    """Объединение файлов, затронутых каждым коммитом B01 (`git show` по отдельности)."""
    files = set()
    for h in commit_list or _b01_commits():
        files.update(_git("show", "--name-only", "--no-renames", "--format=", h).splitlines())
    return sorted(files)


ALLOWED_COURSE = [
    "01. Статистика в Python. Бутстрап/lecture.ipynb",
    "02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb",
    "02. Введение в тестирование гипотез и дизайн AB/README.md",
    "03. Метрики и доверие к тесту/lecture.ipynb",
    "04. Множественное тестирование гипотез/lecture.ipynb",
    "05. Методы ускорения AB тестов/lecture.ipynb",
    "06. Подбор уровня значимости и размера выборки теста/lecture.ipynb",
    "07. Опасность малой мощности. Ошибки S и M типов/lecture.ipynb",
    "08. Графическое Тестирование/lecture.ipynb",
    "09. Последовательное тестирование/lecture.ipynb",
    "11. Switchback тестирование/lecture.ipynb",
    "12. Кластерные AB тесты/lecture.ipynb",
    "13. Байесовские AB тесты/lecture.ipynb",
    "14. Многорукие бандиты (MAB)/lecture.ipynb",
    "15. Interleaving тестирование/lecture.ipynb",
    "16. Мета-анализ AB тестов/lecture.ipynb",
    "17. AB тесты в компаниях/lecture.ipynb",
    "П1. ЦПТ. Дельта метод. Построение оценок и доверительных интервалов/practice.ipynb",
    "П2. Тестирование новой страницы чекаута. AB тест на z тесте/practice.ipynb",
    "П2. Тестирование новой страницы чекаута. AB тест на z тесте/data/generate_data.py",
    "П3. Тестирование в оффлайн/practice.ipynb",
    "П3. Тестирование в оффлайн/data/generate_pilots.py",
    "П4. Последовательное тестирование/practice.ipynb",
    "П4. Последовательное тестирование/data/generate_data.py",
]
C1_NAME = "1. Дизайн и анализ экспериментов"
ALLOWED_FILES = (
    {f"{C1_NAME}/{p}" for p in ALLOWED_COURSE}
    | {
        "docs/decisions/0002-navigation-format.md",
        ".claude/skills/lecture-authoring/SKILL.md",
        "docs/PROGRESS.md",
        "IMPROVEMENT-BACKLOG.md",
        "specs/B01.md",
        "tests/test_B01.py",
        "tests/test_meta_structure.py",
        "tests/README.md",
        "docs/PROGRESS.md",
        "IMPROVEMENT-BACKLOG.md",
    }
)
ALLOWED_PATTERNS = (re.compile(r"^reports/.+-B01\.md$"), re.compile(r"^tests/.+"))


def _allowed_path(p):
    return p in ALLOWED_FILES or any(r.match(p) for r in ALLOWED_PATTERNS)


def test_inv_8_only_allowed_files():
    """INV-8: git diff A..B (только коммиты B01) содержит только разрешённые файлы."""
    commits = _b01_commits()
    changed = _b01_files(commits)
    bad = [f for f in changed if not _allowed_path(f)]
    print(f"[info] коммиты B01: {[c[:7] for c in commits]}; объединение файлов: {len(changed)}")
    assert not bad, f"файлы вне разрешённого набора: {bad}"


# ---------------------------------------------------------------- INV-9
def test_inv_9_site_builds(built_site):
    """INV-9: site/build_site.py возвращает 0 и печатает «lessons:»."""
    r = built_site.proc
    out = r.stdout + r.stderr
    print(out[-2000:])
    assert r.returncode == 0, f"код возврата {r.returncode}"
    assert "lessons:" in out, "в выводе нет 'lessons:'"


def test_inv_9_site_pages_count(built_site):
    """INV-9: в site_build/docs/course-1/ ровно len(lessons) файлов *.ipynb."""
    d = built_site.out / "docs" / "course-1"
    nbs = sorted(d.glob("*.ipynb"))
    print(f"[info] ipynb в site_build/docs/course-1: {len(nbs)}; занятий: {len(lessons)}")
    assert len(nbs) == len(lessons), f"{len(nbs)} != {len(lessons)}"


def test_inv_9_site_links_rewritten(built_site):
    """INV-9: в markdown-ячейках с индексом ≥ 1 собранных ноутбуков нет ссылок
    на tree/main/1.%20 (ячейка 0 исключена: её ставит сборщик). Выполняется после
    test_inv_9_site_builds, читает site_build/ этого прогона."""
    d = built_site.out / "docs" / "course-1"
    bad = []
    for nb in sorted(d.glob("*.ipynb")):
        for i, c in enumerate(nb_load(nb)["cells"]):
            if i == 0 or c["cell_type"] != "markdown":
                continue
            if "https://github.com/Alberelloo/Hypothesis-Testing-Course/tree/main/1.%20" in _src(c):
                bad.append(f"{nb.name}[{i}]")
    assert not bad, f"ячейки с непереписанными ссылками на занятия: {bad}"


# ---------------------------------------------------------------- INV-10 / INV-11
def _nb_changed_list():
    names = [f for f in _b01_files() if f.startswith(C1_NAME + "/")]
    return [n for n in names if n.endswith(".ipynb")]


def _nb_list_safe():
    try:
        return _nb_changed_list()
    except BaseException:  # нет коммита B01: тест INV-8 уже даёт FAIL с сообщением
        return []


def _nb_nonsource_diffs(old, new):
    """Различия ноутбуков, не относящиеся к source (INV-10): число ячеек, cell_type, outputs,
    metadata, execution_count, id ячеек; верхний уровень metadata/nbformat."""
    diffs = []
    if len(old["cells"]) != len(new["cells"]):
        diffs.append(f"число ячеек {len(old['cells'])} -> {len(new['cells'])}")
        return diffs
    for i, (a, b) in enumerate(zip(old["cells"], new["cells"])):
        for key in ("cell_type", "outputs", "metadata", "execution_count", "id"):
            if (key in a or key in b) and a.get(key) != b.get(key):
                diffs.append(f"ячейка {i}: поле {key} изменилось")
    for key in ("metadata", "nbformat", "nbformat_minor"):
        if old.get(key) != new.get(key):
            diffs.append(f"верхний уровень {key} изменился")
    return diffs


@pytest.mark.parametrize("rel", _nb_list_safe(), ids=lambda x: Path(x).name)
def test_inv_10_only_source_changed(rel):
    """INV-10: каждый коммит B01, менявший ноутбук, меняет в нём только source.
    Сравнение по коммитам: `git show <h>:path` против `git show <h>^:path` (не рабочее дерево)."""
    touched, diffs = 0, []
    for h in _b01_commits():
        files = _git("show", "--name-only", "--no-renames", "--format=", h).splitlines()
        if rel not in files:
            continue
        touched += 1
        old = json.loads(_git("show", f"{h}^:{rel}"))
        new = json.loads(_git("show", f"{h}:{rel}"))
        diffs += [f"коммит {h[:7]}: {d}" for d in _nb_nonsource_diffs(old, new)]
    assert touched > 0, f"ни один коммит B01 не менял {rel}"
    assert not diffs, "\n".join(diffs)


EXPECTED_N = {
    ("01", "lecture.ipynb"): 3,
    ("02", "lecture.ipynb"): 10,
    ("02", "README.md"): 3,
    ("03", "lecture.ipynb"): 14,
    ("04", "lecture.ipynb"): 1,
    ("05", "lecture.ipynb"): 5,
    ("06", "lecture.ipynb"): 2,
    ("07", "lecture.ipynb"): 5,
    ("08", "lecture.ipynb"): 1,
    ("09", "lecture.ipynb"): 1,
    ("11", "lecture.ipynb"): 1,
    ("12", "lecture.ipynb"): 9,
    ("13", "lecture.ipynb"): 1,
    ("14", "lecture.ipynb"): 1,
    ("15", "lecture.ipynb"): 7,
    ("16", "lecture.ipynb"): 2,
    ("17", "lecture.ipynb"): 2,
    ("П1", "practice.ipynb"): 5,
    ("П2", "practice.ipynb"): 8,
    ("П2", "data/generate_data.py"): 1,
    ("П3", "practice.ipynb"): 11,
    ("П3", "data/generate_pilots.py"): 1,
    ("П4", "practice.ipynb"): 11,
    ("П4", "data/generate_data.py"): 1,
}


def test_inv_11_diff_volume():
    """INV-11: numstat по занятиям Курса I совпадает с таблицей: added == deleted == N,
    набор файлов тот же (24 файла, 106 строк)."""
    # Сумма numstat по каждому коммиту B01, только файлы курса (C1).
    per_file = {}
    for h in _b01_commits():
        out = _git("show", "--numstat", "--no-renames", "--format=", h, "--", C1_NAME)
        for line in out.splitlines():
            add, dele, path = line.split("\t")
            a, d = per_file.get(path, (0, 0))
            per_file[path] = (a + int(add), d + int(dele))
    got = {}
    for path, (a, d) in per_file.items():
        rel = path[len(C1_NAME) + 1:]
        parts = rel.split("/", 1)
        key = (_prefix_of_folder(parts[0]), parts[1] if len(parts) > 1 else parts[0])
        got[key] = (str(a), str(d))
    problems = []
    for key, n in EXPECTED_N.items():
        if key not in got:
            problems.append(f"нет в диффе: {key}")
            continue
        a, d = got[key]
        if not (a == d == str(n)):
            problems.append(f"{key}: added={a} deleted={d}, ожидалось {n}")
    for key in got:
        if key not in EXPECTED_N:
            problems.append(f"лишний файл в диффе: {key}")
    total = sum(int(v[0]) + int(v[1]) for v in got.values())
    print(f"[info] файлов в диффе Курса I: {len(got)}, сумма added+deleted: {total}")
    assert not problems, "\n".join(problems)


def _prefix_of_folder(name):
    m = LESSON_RE.match(name)
    return m.group(1) if m else name
