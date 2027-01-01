"""Тесты B07a: П7 «Финальный кейс» — данные-генератор, ноутбук полного цикла, паспорт и синхронизация.

Инварианты INV-1…INV-7 из specs/B07a.md (раздел «Инварианты для тестов»). Ноутбук парсится через
json.loads(path.read_text(encoding='utf-8')). Исполнение ноутбука (INV-3) помечено `slow`:
  - INV-3a: склейка code-ячеек с MPLBACKEND=Agg (как в спеке);
  - INV-3b: исполнение ноутбука целиком через nbclient БЕЗ MPLBACKEND (дефолтный бэкенд).
Детерминизм генератора (INV-2) — запуск с --out во временную папку и побайтное сравнение.
"""
import ast
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote, unquote

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import hours_canon  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
COURSE_DIR_NAME = "1. Дизайн и анализ экспериментов"
COURSE = ROOT / COURSE_DIR_NAME
P7 = COURSE / "П7. Финальный кейс"
NB_PATH = P7 / "practice.ipynb"
README_P7 = P7 / "README.md"
DATA = P7 / "data"
GEN = DATA / "generate_data.py"
CSV_NAMES = ["assignments.csv", "events.csv", "pre_period.csv"]
COURSE_README = COURSE / "README.md"
PLAN = ROOT / "PLAN.md"
ADR4 = ROOT / "docs" / "decisions" / "0004-learning-order.md"


def _pinned_python():
    """Интерпретатор закреплённого окружения (CLAUDE.md §8, ADR 0028). ENV-63a: venv репозитория ищется в раскладке
    текущей платформы — POSIX (.venv-tests/bin/python) или Windows (.venv-tests/Scripts/python.exe); если venv этой
    раскладки нет вовсе (в образе course-tests пины стоят в самом образе, а смонтированный venv хоста — чужой платформы)
    — интерпретатор, которым запущены сами тесты (sys.executable: тесты и дочерние процессы идут им же). Каталог раскладки
    есть, а интерпретатора в нём нет — ошибка, а не запасной путь."""
    venv = ROOT / ".venv-tests"
    layout = ("Scripts", "python.exe") if os.name == "nt" else ("bin", "python")
    if (venv / layout[0]).exists():
        exe = venv / layout[0] / layout[1]
        assert exe.exists(), f"{venv / layout[0]} есть, но в нём нет {layout[1]}"
        return exe
    return Path(sys.executable)


VENV_PY = _pinned_python()
# ENV-63a: с ENV-37c (a0d778a, specs/ENV-37 §E) генератор П7 зависит от модулей репозитория env/schema.py и
# env/schema_convert.py (единая схема данных practice-data/1). Для импорта в изолированной папке копируются ровно они;
# новая зависимость генератора от репозитория без правки здесь = ModuleNotFoundError в тесте INV-2 (красный).
GEN_REPO_DEPS = (ROOT / "env" / "schema.py", ROOT / "env" / "schema_convert.py")
RAW_PREFIX = "https://github.com/Alberelloo/Hypothesis-Testing-Course/tree/main/"

PASSPORT = ("> **Курс:** Дизайн и анализ экспериментов · **Тип:** семинар · **Время:** 3 ч · "
            "**Опирается на:** 02, 03, 04, 05, 06, П2 · **Статус:** ✅ готово")
HEADINGS = {
    1: "Грязные логи", 2: "Гипотеза и роли метрик", 3: "MDE и длительность", 4: "A/A",
    5: "SRM и поломка", 6: "Анализ с CUPED", 7: "Спорный guardrail", 8: "Письменное решение",
}
TRIPLE_SECTIONS = [1, 3, 4, 5, 6, 7]
TASK_MARK = "# ВАШ КОД"
TITLE_LINE = "# @title Решение (нажмите, чтобы раскрыть)"
# Список параметров плана из INV-5 (нормализованная запись: без пробелов, запятая → точка).
PLAN_PARAMS = {"5%", "80%", "0.3п.п.", "0.05", "14", "3"}
ALLOWED_IMPORTS = {"numpy", "pandas", "scipy", "statsmodels", "matplotlib", "seaborn"} | set(sys.stdlib_module_names)

URL_RE = re.compile(r"\]\([^)]*\)|https?://\S+")
PCT_RE = re.compile(r"(?<![\w.,])(\d+(?:[.,]\d+)?)\s*(%|п\.п\.)")
DEC_RE = re.compile(r"(?<![\w.,])(\d+[.,]\d+)(?!\d)(?!\s*(?:%|п\.п\.))")


# ---------- общий парсинг ----------

def load_nb(path=NB_PATH):
    return json.loads(path.read_text(encoding="utf-8"))


def src(cell):
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s


def code_cells(nb):
    return [c for c in nb["cells"] if c["cell_type"] == "code"]


def md_cells(nb):
    return [c for c in nb["cells"] if c["cell_type"] == "markdown"]


def _md_text_all(nb):
    return "\n".join(src(c) for c in md_cells(nb))


def _outputs_text(nb):
    """Текст stream- и execute_result-выводов всего ноутбука (запятая → точка)."""
    parts = []
    for c in code_cells(nb):
        for o in c.get("outputs", []) or []:
            if o.get("output_type") == "stream":
                t = o.get("text", "")
                parts.append("".join(t) if isinstance(t, list) else t)
            elif o.get("output_type") == "execute_result":
                t = o.get("data", {}).get("text/plain", "")
                parts.append("".join(t) if isinstance(t, list) else t)
    return "\n".join(parts).replace(",", ".")


def _sections(cells):
    """n -> range индексов ячеек от заголовка «## n.» до следующего «## m.» (или конца)."""
    heads = {}
    for i, c in enumerate(cells):
        if c["cell_type"] == "markdown":
            m = re.match(r"^## (\d+)\. ", src(c))
            if m:
                heads[int(m.group(1))] = i
    return {n: range(heads[n], heads.get(n + 1, len(cells))) for n in heads}


def _norm_token(s):
    return re.sub(r"\s+", "", s).replace(",", ".")


def extract_md_numbers(text):
    """Числа с десятичной точкой/запятой или с %/п.п. из markdown (URL и ссылки вырезаны)."""
    text = URL_RE.sub(" ", text)
    toks = [_norm_token(m.group(1) + m.group(2)) for m in PCT_RE.finditer(text)]
    toks += [_norm_token(m.group(1)) for m in DEC_RE.finditer(text)]
    return toks


def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=str(ROOT),
                          capture_output=True, encoding="utf-8", check=True).stdout


# ---------- INV-1 (структурный): файлы и размер ----------

def test_inv_1_files_exist_and_csv_total_le_15mb():
    """INV-1: README, practice.ipynb, generate_data.py и три csv существуют; csv суммарно ≤ 15 МБ."""
    required = [README_P7, NB_PATH, GEN] + [DATA / n for n in CSV_NAMES]
    missing = [str(p.relative_to(ROOT)) for p in required if not p.is_file()]
    assert not missing, f"нет файлов: {missing}"
    total = sum((DATA / n).stat().st_size for n in CSV_NAMES)
    assert total <= 15_000_000, f"суммарный размер csv {total} байт > 15 МБ"


def test_inv_1_csv_tracked_in_git():
    """Спека, «Требуемый результат» (прецедент П2–П4): csv лежат в git рядом с генератором."""
    tracked = set(_git("ls-files", "--", f"{COURSE_DIR_NAME}/П7. Финальный кейс/data/").splitlines())
    not_tracked = [n for n in CSV_NAMES
                   if f"{COURSE_DIR_NAME}/П7. Финальный кейс/data/{n}" not in tracked]
    assert not not_tracked, f"csv не в git: {not_tracked}"


# ---------- INV-2 (исполняемость генератора, не slow): детерминизм ----------

def _run_gen(out_dir):
    # cwd — родитель выходной папки: сам генератор не должен писать в репозиторий (--out задаёт путь)
    return subprocess.run([sys.executable, "-I", str(GEN), "--out", str(out_dir)],
                          cwd=str(out_dir.parent), capture_output=True, encoding="utf-8", timeout=600)


def test_inv_2_generator_exit0_and_output_bytes_equal_committed(tmp_path):
    """INV-2: python -I generate_data.py --out <tmp> → код 0; три файла побайтно равны закоммиченным."""
    out = tmp_path / "out"
    r = _run_gen(out)
    assert r.returncode == 0, f"код {r.returncode}\nstderr: {r.stderr[-2000:]}"
    diffs = {}
    for n in CSV_NAMES:
        new, old = (out / n).read_bytes(), (DATA / n).read_bytes()
        if new != old:
            first = next((i for i, (a, b) in enumerate(zip(new, old)) if a != b), min(len(new), len(old)))
            diffs[n] = f"len {len(new)} vs {len(old)}, первое различие на байте {first}"
    assert not diffs, f"побайтное различие с закоммиченными csv: {diffs}"


def test_inv_2_seed_int_and_randomness_only_via_default_rng():
    """INV-2 (спека, «Данные»): SEED — int-константа модуля; случайность — только через default_rng(SEED)
    (legacy np.random.* и модуль random не используются)."""
    tree = ast.parse(GEN.read_text(encoding="utf-8"))
    seed_vals = [n.value for n in tree.body if isinstance(n, ast.Assign)
                 and any(isinstance(t, ast.Name) and t.id == "SEED" for t in n.targets)]
    assert len(seed_vals) == 1 and isinstance(seed_vals[0], ast.Constant) \
        and isinstance(seed_vals[0].value, int), f"SEED: {seed_vals}"
    calls = [ast.unparse(n.func) for n in ast.walk(tree) if isinstance(n, ast.Call)]
    legacy = [c for c in calls if c.startswith(("np.random.", "numpy.random."))
              and not c.endswith("default_rng")]
    assert not legacy, f"legacy-вызовы случайности: {legacy}"
    imports = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    assert "random" not in imports, "модуль random импортирован"
    assert any(c.endswith("default_rng") for c in calls), "нет вызова default_rng"


def test_inv_2_import_of_generator_writes_no_data_files(tmp_path):
    """INV-2 (спека, «Данные»): импорт модуля не пишет файлов (генерация под __main__).
    ENV-63a: генератор копируется вместе с двумя модулями env/, от которых зависит (ENV-37c), — иначе импорт падает
    по ModuleNotFoundError раньше, чем дойдёт до проверок; лишними считаются любые файлы, кроме них и __pycache__."""
    d = tmp_path / "gen"
    d.mkdir()
    for f in (GEN, *GEN_REPO_DEPS):
        shutil.copy(f, d / f.name)
    r = subprocess.run([sys.executable, "-I", "-c",
                        "import sys; sys.path.insert(0, sys.argv[1]); import generate_data",
                        str(d)], cwd=str(tmp_path), capture_output=True, encoding="utf-8", timeout=300)
    assert r.returncode == 0, r.stderr[-1500:]
    names = {p.name for p in d.iterdir()}
    assert not (names & set(CSV_NAMES)), f"при импорте записаны данные: {names}"
    allowed = {"generate_data.py", "__pycache__", *(f.name for f in GEN_REPO_DEPS)}
    assert names <= allowed, f"лишние файлы после импорта: {names - allowed}"


# ---------- INV-3 (исполняемость ноутбука) ----------

def _code_concat(nb):
    """Все code-ячейки по порядку; строки, начинающиеся с % или !, выкинуты (спека, INV-3)."""
    out = []
    for c in code_cells(nb):
        for line in src(c).splitlines():
            if line.startswith(("%", "!")):
                continue
            out.append(line)
        out.append("")
    return "\n".join(out)


def test_inv_3_code_imports_within_allowed_set():
    """INV-3: импорты code-ячеек ⊂ {numpy, pandas, scipy, statsmodels, matplotlib, seaborn, stdlib}."""
    tree = ast.parse(_code_concat(load_nb()))
    tops = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            tops |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            tops.add(node.module.split(".")[0])
    bad = sorted(tops - ALLOWED_IMPORTS)
    assert not bad, f"импорты вне разрешённого набора: {bad}"


@pytest.mark.slow
def test_inv_3a_concatenated_code_cells_run_with_agg_backend(tmp_path):
    """INV-3a (спека): склейка code-ячеек исполняется интерпретатором закреплённого окружения (VENV_PY: venv репозитория
    либо интерпретатор тестов — ENV-63a), cwd = папка П7, MPLBACKEND=Agg, код 0 (таймаут 600 с)."""
    assert VENV_PY.exists(), f"нет {VENV_PY}: создайте .venv-tests (CLAUDE.md §8)"
    script = tmp_path / "concat_p7.py"
    script.write_text(_code_concat(load_nb()), encoding="utf-8")
    env = dict(os.environ, MPLBACKEND="Agg")
    r = subprocess.run([str(VENV_PY), str(script)], cwd=str(P7), env=env,
                       capture_output=True, encoding="utf-8", timeout=600)
    assert r.returncode == 0, f"код {r.returncode}\nstderr: {r.stderr[-3000:]}"


CHILD_EXEC = r"""
import json, sys
from nbformat import from_dict
sys.path.insert(0, sys.argv[3])
from exec_helpers import execute_notebook
raw = json.load(open(sys.argv[1], encoding="utf-8"))
for c in raw["cells"]:  # в памяти: source-список → строка (nbclient ожидает строку); на диск не пишется
    if isinstance(c.get("source"), list):
        c["source"] = "".join(c["source"])
nb = from_dict(raw)
nb = execute_notebook(nb, cwd=sys.argv[2], backend=None, cell_timeout=600)
errs = sum(1 for c in nb.cells if c.cell_type == "code" for o in c.get("outputs", []) if o.get("output_type") == "error")
print("EXEC_OK cells=%d errors=%d" % (len(nb.cells), errs))
"""


@pytest.mark.slow
def test_inv_3b_full_notebook_executes_without_mplbackend():
    """INV-3b (исполнение целиком, без MPLBACKEND=Agg): ноутбук выполняется сверху вниз в nbclient
    (ядро python3 из .venv-tests), ошибок нет, assert-ячейки проходят. Вывод не записывается в репозиторий.
    Парсинг — json; nbformat используется только для передачи в nbclient внутри дочернего процесса."""
    assert VENV_PY.exists(), f"нет {VENV_PY}"
    env = {k: v for k, v in os.environ.items() if k != "MPLBACKEND"}
    r = subprocess.run([str(VENV_PY), "-c", CHILD_EXEC, str(NB_PATH), str(P7), str(Path(__file__).resolve().parent)], cwd=str(P7),
                       env=env, capture_output=True, encoding="utf-8", timeout=900)
    assert r.returncode == 0 and "EXEC_OK" in r.stdout, (
        f"код {r.returncode}\nstdout: {r.stdout[-1500:]}\nstderr: {r.stderr[-3000:]}")
    m = re.search(r"EXEC_OK cells=(\d+) errors=(\d+)", r.stdout)
    assert m and m.group(2) == "0", f"ошибки в ячейках: {r.stdout[-500:]}"


# ---------- INV-4 (структурный): разделы и тройки «задание → решение → проверка» ----------

def test_inv_4_headings_1_to_8_once_ascending_with_titles():
    """INV-4: «## n.» для n = 1…8 встречаются ровно по одному разу, по возрастанию, с названиями спеки."""
    nb = load_nb()
    nums = []
    titles = {}
    for c in md_cells(nb):
        for line in src(c).splitlines():
            m = re.match(r"^## (\d+)\. (.*)$", line)
            if m:
                nums.append(int(m.group(1)))
                titles[int(m.group(1))] = m.group(2).strip()
    assert nums == list(range(1, 9)), f"порядок заголовков «## n.»: {nums}"
    assert titles == HEADINGS, f"названия: {titles}"


@pytest.mark.parametrize("n", TRIPLE_SECTIONS)
def test_inv_4_section_has_task_solution_assert_triple(n):
    """INV-4: в разделе n есть тройка: ячейка с «# ВАШ КОД» → решение (первая строка — TITLE_LINE,
    тег solution, cellView form, source_hidden) → ячейка с assert. Все задания раздела — тройки."""
    nb = load_nb()
    cells = nb["cells"]
    idx = _sections(cells)[n]
    tasks = [i for i in idx if cells[i]["cell_type"] == "code" and TASK_MARK in src(cells[i])]
    assert tasks, f"раздел {n}: нет ячеек с «{TASK_MARK}»"
    problems = []
    for i in tasks:
        if i + 2 >= len(cells):
            problems.append(f"ячейка {i}: нет двух следующих ячеек")
            continue
        sol, chk = cells[i + 1], cells[i + 2]
        if not src(sol).startswith(TITLE_LINE):
            problems.append(f"ячейка {i+1}: первая строка не «{TITLE_LINE}»")
        if "solution" not in sol.get("metadata", {}).get("tags", []):
            problems.append(f"ячейка {i+1}: нет тега solution")
        md = sol.get("metadata", {})
        if md.get("cellView") != "form" or md.get("jupyter", {}).get("source_hidden") is not True:
            problems.append(f"ячейка {i+1}: нет cellView=form / jupyter.source_hidden=true")
        if not re.search(r"^assert\b", src(chk), re.M):
            problems.append(f"ячейка {i+2}: нет assert")
    assert not problems, f"раздел {n}: " + "; ".join(problems)


@pytest.mark.parametrize("n", TRIPLE_SECTIONS)
def test_inv_4_task_raises_only_inside_function(n):
    """INV-4 (спека, «Задания»): в заготовке raise NotImplementedError внутри функции; на уровне модуля
    заготовка не бросает."""
    cells = load_nb()["cells"]
    tasks = [src(cells[i]) for i in _sections(cells)[n]
             if cells[i]["cell_type"] == "code" and TASK_MARK in src(cells[i])]
    for t in tasks:
        tree = ast.parse(t)
        top_raise = [s for s in tree.body if isinstance(s, ast.Raise)]
        inside = any(isinstance(x, ast.Raise) and ast.unparse(x.exc) == "NotImplementedError"
                     for f in tree.body if isinstance(f, ast.FunctionDef) for x in ast.walk(f))
        assert not top_raise, "raise на уровне модуля в заготовке"
        assert inside, "в заготовке нет raise NotImplementedError внутри функции"


def test_inv_4_section8_heading_task_and_b07b_blocks_no_service_marks():
    """INV-4 / раздел 8 (смена ожидаемого состояния под B07b, см. reports/tester-B07b.md): раздел 8 — заголовок,
    задание «Напишите решение для продакта (не больше 1 страницы).» и блоки B07b (рубрика, правило зачёта,
    сводка, эталон, разбор), всего 7 ячеек в порядке спеки B07b. Служебных пометок нет."""
    cells = load_nb()["cells"]
    idx = list(_sections(cells)[8])
    texts = [src(cells[i]) for i in idx]
    assert len(idx) == 7 and texts[0].startswith("## 8. Письменное решение"), texts
    assert texts[1].startswith("Напишите решение для продакта (не больше 1 страницы)."), texts[1]
    assert "### Рубрика" in texts[2], texts[2]
    assert texts[3].startswith("**Правило зачёта.**"), texts[3]
    assert cells[idx[4]]["cell_type"] == "code" and "Сводка для решения" in texts[4], texts[4]
    assert "<details>" in texts[5] and "<summary>Эталон решения" in texts[5], texts[5]
    assert "Как эталон набирает 10 из 10" in texts[6], texts[6]
    whole = "\n".join(src(c) for c in cells).casefold()
    for mark in ["todo", "b07b", "наполняется"]:
        assert mark not in whole, f"служебная пометка «{mark}» в ноутбуке"


# ---------- INV-5 (контентный): числа в markdown ⊂ выводы; выводы у проверок ----------

# Q29: названные ячейки-источники. Ключ — (id markdown-ячейки, нормализованный токен extract_md_numbers);
# значение — id code-ячеек, чей вывод печатает величину, о которой говорит фраза (правило — specs/Q29.md,
# tests/README.md). Подтверждающий текст ключа — выводы ТОЛЬКО названных ячеек; регулярка сравнения прежняя.
Q29_SOURCES = {
    ("cell-011", "95%"): ("cell-042",),  # уровень ДИ основной метрики; первая ячейка, печатающая этот ДИ
    ("cell-018", "20.2"): ("cell-017",),
    ("cell-021", "45%"): ("cell-020",),
    ("cell-028", "0.317"): ("cell-023",),
    ("cell-028", "0.043"): ("cell-027",),
    ("cell-028", "0.010"): ("cell-027",),
    ("cell-029", "0.001"): ("cell-032",),  # порог SRM печатает проверка SRM
    ("cell-036", "5.2"): ("cell-034",),
    ("cell-036", "0.507"): ("cell-034",),
    ("cell-036", "0.0"): ("cell-034",),
    ("cell-036", "1.0"): ("cell-034",),
    ("cell-038", "0.458"): ("cell-037",),
    ("cell-038", "74.5"): ("cell-037",),
    ("cell-038", "24.4"): ("cell-037",),
    ("cell-043", "24.4"): ("cell-042",),
    ("cell-043", "95%"): ("cell-042",),
    ("cell-043", "20.6"): ("cell-042",),
    ("cell-043", "69.5"): ("cell-042",),
    ("cell-043", "0.288"): ("cell-042",),
    ("cell-043", "39.4"): ("cell-042",),
    ("cell-043", "5.1"): ("cell-042",),
    ("cell-043", "73.7"): ("cell-042",),
    ("cell-043", "63.1"): ("cell-042",),
    ("cell-043", "0.237"): ("cell-042",),
    ("cell-043", "42.0%"): ("cell-042",),
    ("cell-043", "55.4%"): ("cell-042",),
    ("cell-043", "4.6%"): ("cell-042",),
    ("cell-043", "2.8%"): ("cell-042",),
    ("cell-045", "0.04п.п."): ("cell-044",),
    ("cell-045", "95%"): ("cell-044",),
    ("cell-045", "0.83"): ("cell-044",),
    ("cell-045", "0.91"): ("cell-044",),
    ("cell-046", "90%"): ("cell-049",),  # уровень ДИ для NI; печатает только проверка guardrail ниже
    ("cell-050", "0.24п.п."): ("cell-049",),
    ("cell-050", "0.117"): ("cell-049",),
    ("cell-050", "90%"): ("cell-049",),
    ("cell-050", "0.57п.п."): ("cell-049",),
    ("cell-050", "44%"): ("cell-049",),
    ("cell-053", "95%"): ("cell-042",),  # рубрика: «Δ в ₽ с 95% ДИ» — ДИ основной метрики
    # cell-056 (эталон решения) опирается на сводку cell-055; сегмент android 5.2 — разбор cell-034
    ("cell-056", "95%"): ("cell-055",),
    ("cell-056", "5.6"): ("cell-055",),
    ("cell-056", "5.2"): ("cell-034",),
    ("cell-056", "0.458"): ("cell-055",),
    ("cell-056", "39.4"): ("cell-055",),
    ("cell-056", "5.1"): ("cell-055",),
    ("cell-056", "73.7"): ("cell-055",),
    ("cell-056", "0.24п.п."): ("cell-055",),
    ("cell-056", "0.117"): ("cell-055",),
    ("cell-056", "90%"): ("cell-055",),
    ("cell-056", "0.57п.п."): ("cell-055",),
    ("cell-056", "45%"): ("cell-055",),
    ("cell-056", "2.14"): ("cell-055",),
    ("cell-056", "7.5"): ("cell-055",),
    ("cell-056", "2.65"): ("cell-055",),
    ("cell-056", "69%"): ("cell-055",),
    ("cell-056", "4.05%"): ("cell-055",),
    ("cell-057", "5.2"): ("cell-034",),
    ("cell-057", "95%"): ("cell-055",),
}

# Ключи, которые своя названная ячейка-источник не подтверждает, но которые заклассифицированы явно
# (specs/Q32.md, tests/README.md). Здесь их нет: все числа подтверждаются выводом названной ячейки.
Q29_PARAMS = {}


def q29_keys(nb):
    """Контролируемые ключи (id md-ячейки, токен) без обходного пути PLAN_PARAMS, в порядке появления."""
    keys = []
    for c in md_cells(nb):
        for tok in extract_md_numbers(src(c)):
            if tok in PLAN_PARAMS:
                continue
            if (c.get("id"), tok) not in keys:
                keys.append((c.get("id"), tok))
    return keys


def q29_check(nb, sources, params=None):
    """Отвергнутые ключи: токен без ключа в sources (если нет записи в params) или без совпадения в выводах
    названных ячеек."""
    if params is None:
        params = Q29_PARAMS
    bad = []
    for key in q29_keys(nb):
        tok = key[1]
        if key in params and key not in sources:
            continue
        if key not in sources:
            bad.append(key)
            continue
        outs = _outputs_text({"cells": [c for c in code_cells(nb) if c.get("id") in sources[key]]})
        core = tok.replace("п.п.", "").rstrip("%")
        if not re.search(rf"(?<![\d.]){re.escape(core)}(?!\d)(?!\.\d)", outs):
            bad.append(key)
    return bad


def _q29_info(nb, sources):
    """Сколько ключей подтверждалось бы и чужой (не названной) ячейкой — то, что принимал общий пул."""
    foreign = 0
    for key, ids in sources.items():
        others = {c.get("id") for c in code_cells(nb)} - set(ids)
        if key not in q29_check(nb, {key: tuple(others)}):
            foreign += 1
    print(f"\n[info] Q29 test_B07a.py: ключей {len(sources)}, из них в пуле подтверждались и чужой ячейкой {foreign}")


def test_inv_5_markdown_numbers_are_plan_params_or_in_outputs():
    """INV-5: каждое число с десятичной точкой/запятой или с %/п.п. в markdown входит в список
    параметров плана {5%, 80%, 0.3 п.п., 0.05, 14, 3} или встречается в stream/execute_result-выводах
    своей названной ячейки-источника (Q29_SOURCES) или заклассифицировано в Q29_PARAMS; карта полна."""
    nb = load_nb()
    tokens = sorted(set(extract_md_numbers(_md_text_all(nb))))
    print(f"\nчисел в markdown: {len(tokens)}: {tokens}")
    _q29_info(nb, Q29_SOURCES)
    keys = q29_keys(nb)
    clean = {k for k in Q29_PARAMS if k not in Q29_SOURCES}
    have = set(Q29_SOURCES) | clean
    missing = [k for k in keys if k not in have]
    extra = [k for k in have if k not in keys]
    assert not missing and not extra, (f"карта Q29_SOURCES ∪ Q29_PARAMS неполна: нет ключей {missing}; "
                                       f"лишние {extra}")
    bad = q29_check(nb, Q29_SOURCES)
    assert bad == [], f"числа: нет источника и нет записи в Q29_PARAMS: {sorted(set(bad))}"


def test_inv_5_checking_cells_have_outputs():
    """INV-5: у всех ячеек-проверок (с assert или с «# Проверка») есть выводы."""
    nb = load_nb()
    checks = [c for c in code_cells(nb) if re.search(r"^assert\b", src(c), re.M) or src(c).startswith("# Проверка")]
    assert len(checks) >= 7, f"ячеек-проверок {len(checks)}, ожидалось ≥ 7"
    empty = [src(c).splitlines()[0] for c in checks if not c.get("outputs")]
    assert not empty, f"ячейки-проверки без выводов: {empty}"


# ---------- INV-6 (структурный): паспорт и синхронизация ----------

def test_inv_6_readme_p7_passport_exact_and_h1():
    """INV-6: H1 README П7 «# П7. Финальный кейс». ENV-60: паспорт README убран (канон — PLAN.md I.П7:
    test_inv_6_plan_row_m7_and_itog); строка PASSPORT осталась копией в шапке ноутбука и сверяется с PLAN.md
    здесь. Детектор: возвращённый в README паспорт — красный."""
    lines = README_P7.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "# П7. Финальный кейс", lines[0]
    passports = [l for l in lines if l.startswith("> **Курс:**")]
    assert passports == [], f"паспорт вернулся в README П7 (ENV-60): {passports}"
    for mark in ("**Курс:**", "**Время:**", "**Статус:**", "**Опирается на:**"):
        assert mark not in "\n".join(lines), f"в README П7 осталось «{mark}»"
    rows = [l for l in PLAN.read_text(encoding="utf-8").splitlines() if l.startswith("| I.П7 |")]
    assert len(rows) == 1, rows
    cells = [c.strip() for c in rows[0].strip().strip("|").split("|")]
    deps = ", ".join(x.strip()[2:] for x in cells[4].split(","))
    assert f"**Время:** {cells[3]} ч · **Опирается на:** {deps} · " in PASSPORT, (cells, PASSPORT)
    assert cells[-1] == "✅" and "**Статус:** ✅" in PASSPORT, (cells[-1], PASSPORT)


def test_inv_6_course_readme_row_and_m7_order():
    """README-PR: строка практики 7 в README курса — «| 7 | [Финальный кейс](<П7. …/>) | … |» (таблицы
    «Лекции»/«Практики» со стр. 2 презентации; уровень/опоры/часы — в Mermaid-карте и PLAN.md); «Культура
    экспериментов» в порядке — «16 → 17 → П7» (конец «Рекомендуемого порядка»)."""
    lines = [l.strip() for l in COURSE_README.read_text(encoding="utf-8").splitlines()]
    rows = [l for l in lines if l.startswith("| 7 |")]
    assert len(rows) == 1, rows
    cells = [c.strip() for c in rows[0].strip("|").split("|")]
    assert len(cells) == 4, cells
    assert cells[1] == "[Финальный кейс](<П7. Финальный кейс/>)", cells[1]
    assert any(l.startswith("Рекомендуемый порядок:") and l.endswith("→ 16 → 17 → П7") for l in lines), (
        "«16 → 17 → П7» не в конце рекомендуемого порядка")


def test_inv_6_plan_row_m7_and_itog():
    """INV-6: PLAN.md — строка I.П7 (время 3, опоры, данные, ✅), M7 = «16 → 17 → П7», «Итог»: практика
    7 занятий · 15 ч, итого 24 занятия · 46.5 ч."""
    text = PLAN.read_text(encoding="utf-8")
    rows = [l for l in text.splitlines() if l.startswith("| I.П7 |")]
    assert len(rows) == 1, rows
    cells = [c.strip() for c in rows[0].strip().strip("|").split("|")]
    assert cells[3] == "3", f"время: {cells[3]}"
    assert [x.strip() for x in cells[4].split(",")] == ["I.02", "I.03", "I.04", "I.05", "I.06", "I.П2"], cells[4]
    for name in CSV_NAMES:
        assert f"`{name}`" in cells[5], f"нет данных {name}: {cells[5]}"
    assert "✅" in cells[6], cells[6]
    assert "16 → 17 → П7" in text.splitlines()
    # B29: смена ожидаемого состояния (ADR 0007, ревизия B29)
    assert f"| Практический блок | {hours_canon.ITOG['Практический блок']} |" in text
    assert hours_canon.ITOG["Итого"] in text


def test_inv_6_notebook_header_has_3h_and_deps():
    """INV-6: первая markdown-ячейка ноутбука содержит паспорт (3 ч и опоры)."""
    nb = load_nb()
    first = [c for c in md_cells(nb)][0]
    assert PASSPORT in src(first), "в шапке ноутбука нет паспорта с 3 ч и опорами"


def test_inv_6_objem_literal_and_sums_equal_course_table():
    """INV-6 (README-PR): строка «Объём» README курса равна канону; часов по занятиям в таблицах README курса
    больше нет (там «Лекции»/«Практики» со стр. 2 презентации) — суммы считаются по таблицам PLAN.md (канон часов)."""
    lines = [l for l in COURSE_README.read_text(encoding="utf-8").splitlines() if l.startswith("**Объём:**")]
    # B29: смена ожидаемого состояния (ADR 0007, ревизия B29)
    assert lines == [hours_canon.OBJEM_LINE], lines
    plan = PLAN.read_text(encoding="utf-8")
    part = plan[plan.index("# Курс I ·"):plan.index("# Курс II ·")]
    hours = {}
    header = None
    for l in part.splitlines():
        if not l.startswith("|"):
            continue
        cells = [c.strip() for c in l.strip().strip("|").split("|")]
        if cells and cells[0] == "№":
            header = cells
        elif header and cells and re.fullmatch(r"I\.(\d\d|П\d)", cells[0]) and "Время (ч)" in header:
            hours[cells[0][2:]] = float(cells[header.index("Время (ч)")])
    # B13-P5: смена ожидаемого состояния — литерал 22 заменён на число занятий канона
    assert len(hours) == len(hours_canon.HOURS), sorted(hours)
    # B29: смена ожидаемого состояния (ADR 0007, ревизия B29)
    assert abs(sum(hours.values()) - sum(hours_canon.HOURS.values())) < 1e-9, sum(hours.values())
    lec = [v for k, v in hours.items() if k.isdigit()]
    assert len(lec) == 17 and abs(sum(lec) - sum(hours_canon.HOURS[n] for n in hours_canon.LECTURES)) < 1e-9
    assert abs(sum(v for k, v in hours.items() if k.startswith("П")) - sum(hours_canon.HOURS[n] for n in hours_canon.SEMINARS)) < 1e-9


def test_inv_6_adr_0004_p7_moved_into_order_table():
    """INV-6: ADR 0004 — в таблице порядка M7 = «16 → 17 → П7»; в «Планируемых местах» (буллеты) П7 нет."""
    text = ADR4.read_text(encoding="utf-8")
    assert "| M7 | Культура экспериментов | 16 → 17 → П7 |" in text
    sec = text.split("### Планируемые места", 1)[1].split("\n### ", 1)[0]
    bullets = [l for l in sec.splitlines() if l.startswith("- ")]
    assert not any("П7" in b for b in bullets), bullets


# ---------- INV-7 (контентный): ссылка на лекцию 04, позиция по guardrail ----------

def _p7_md():
    return _md_text_all(load_nb())


def test_inv_7_link_to_lecture_04_folder_adr0002_d3():
    """INV-7: ссылка на папку лекции 04 — ровно по ADR 0002 D3: RAW_PREFIX + quote(путь папки от корня)."""
    folders = [d for d in COURSE.iterdir() if d.is_dir() and d.name.startswith("04. ")]
    assert len(folders) == 1, folders
    expected = RAW_PREFIX + quote(f"{COURSE_DIR_NAME}/{folders[0].name}")
    urls = re.findall(r"\]\((https://github\.com/[^)\s]+)\)", _p7_md())
    assert expected in urls, f"ожидалась ссылка {expected}; найдено: {urls}"
    for u in urls:
        if "Hypothesis-Testing-Course/tree/main/" in u:
            path = unquote(u.split("tree/main/", 1)[1])
            assert u == RAW_PREFIX + quote(path), f"ссылка не по D3 (quote): {u}"
            assert not path.endswith(".ipynb"), f"ссылка на файл, а не папку: {path}"


def test_inv_7_guardrail_phrase_present_and_no_safe_claim():
    """INV-7: есть фраза «незначимый тест на вред не доказывает отсутствие вреда»;
    нет «незначимо, значит безопасно» (в любой форме детектора B04)."""
    norm = " ".join(_p7_md().split()).casefold()
    assert "незначимый тест на вред не доказывает отсутствие вреда" in norm
    bad = re.findall(r"незначим\w*[^.!?\n]{0,30}значит\s+безопасн\w*", norm)
    assert not bad, bad


def test_inv_7_b04_detector_finds_no_violations_in_p7():
    """INV-7: детектор B04 INV-1 (R1/R2) не находит нарушений в единицах П7."""
    import test_B04 as b4  # детектор B04 (tests/test_B04.py)
    assert NB_PATH.is_file(), "П7 не существует: детектор должен был бы просмотреть её единицы"
    viol = [v for v in b4._violations(None) if v[0] == "П7"]
    assert not viol, viol


# ---------- круг 2 (по ревью B07a, reviewer-B07a.md): карта номеров и проверка очистки «в обеих группах» ----------

NUMBERING = ROOT / "docs" / "NUMBERING.md"
NUM_HEADER = "| Старый номер | Номер сейчас | Модуль | Позиция | Папка |"


def test_inv_6_numbering_map_covers_corpus_22_rows():
    """INV-6 (круг 2): docs/NUMBERING.md содержит 22 строки; «Номер сейчас» — весь корпус Курса I
    (включая П7); П7 стоит в M7 на позиции 22 со старым номером «—» и папкой «П7. Финальный кейс»."""
    lines = NUMBERING.read_text(encoding="utf-8").splitlines()
    h = lines.index(NUM_HEADER)
    rows = []
    for line in lines[h + 2:]:
        if not line.startswith("|"):
            break
        rows.append([c.strip() for c in line.strip().strip("|").split("|")])
    # B13-P5: смена ожидаемого состояния — 22 → число занятий канона (П5 добавлен в M5); П7 — последняя позиция
    n_all = len(hours_canon.PAIRS)
    assert len(rows) == n_all, f"строк данных {len(rows)}, ожидалось {n_all}"
    corpus_nums = {}
    for d in COURSE.iterdir():
        m = re.match(r"^(\d\d|П\d)\. ", d.name)
        if d.is_dir() and m:
            corpus_nums[m.group(1)] = d.name
    assert len(corpus_nums) == n_all, sorted(corpus_nums)
    got = {r[1]: r for r in rows}
    assert set(got) == set(corpus_nums), f"«Номер сейчас» {sorted(got)} != корпус {sorted(corpus_nums)}"
    bad_folder = [n for n, r in got.items() if r[4].strip("`") != corpus_nums[n]]
    assert not bad_folder, f"папка не совпадает с корпусом: {bad_folder}"
    assert [int(r[3]) for r in rows] == list(range(1, n_all + 1)), [r[3] for r in rows]
    p7 = got["П7"]
    assert p7[0] == "—" and p7[2] == "M6" and p7[3] == str(n_all) and p7[4] == "`П7. Финальный кейс`", p7   # PLAN-REG: M6


# ENV-63a: с ENV-37c (a0d778a, единая схема practice-data/1) столбец ts — момент с суффиксом Z (UTC), и эталон разбирает
# его как pd.to_datetime(..., utc=True).dt.tz_localize(None). Разбор времени в «ленивом» решении тот же, что в эталоне
# (сверяется в тесте), иначе оно падает по TypeError раньше проверки — и тест проверял бы устаревший разбор времени, а не
# дефект. Дефект прежний: пользователи в обеих группах не удаляются, counts пуст.
LAZY_CLEAN_LOGS = '''
def clean_logs(assignments, events, start, end):
    # «ленивое» решение: не удаляет пользователей в обеих группах, оставляет первую строку назначения
    counts = {}
    is_bot = assignments["user_agent"].str.contains("bot", case=False)
    a = assignments[~is_bot].drop_duplicates("user_id").reset_index(drop=True)
    e = events.drop_duplicates()
    ts = pd.to_datetime(e["ts"], utc=True).dt.tz_localize(None)
    e = e[(ts >= start) & (ts < end)]
    e = e[e["user_id"].isin(a["user_id"])].reset_index(drop=True)
    return a, e, counts
'''


def _task1_parts():
    """Setup (код до задания 1), ячейка-заготовка, ячейка-решение, ячейка-проверка задания 1 из ноутбука."""
    cells = load_nb()["cells"]
    i = next(i for i in _sections(cells)[1]
             if cells[i]["cell_type"] == "code" and TASK_MARK in src(cells[i]))
    setup = [src(c) for c in cells[:i] if c["cell_type"] == "code"]
    return setup, src(cells[i + 1]), src(cells[i + 2])


def _run_task1_check(solution_src, tmp_path, name):
    setup, _, check = _task1_parts()
    script = tmp_path / name
    script.write_text("\n".join(setup + [solution_src, check]), encoding="utf-8")
    env = dict(os.environ, MPLBACKEND="Agg")
    return subprocess.run([str(VENV_PY), str(script)], cwd=str(P7), env=env,
                          capture_output=True, encoding="utf-8", timeout=600)


def test_inv_4_task1_check_rejects_lazy_clean_logs(tmp_path):
    """INV-4 (круг 2): «ленивое» clean_logs (drop_duplicates без удаления пользователей в обеих группах)
    подставляется вместо решения; ячейка-проверка задания 1 обязана дать AssertionError именно по
    пользователям в обеих группах. Скрипт идёт интерпретатором закреплённого окружения (VENV_PY)."""
    assert VENV_PY.exists(), f"нет {VENV_PY}"
    _, solution, _ = _task1_parts()   # ENV-63a: разбор ts в «ленивом» решении — строка в строку как в эталоне
    ref_ts = [ln.strip() for ln in solution.splitlines() if ln.strip().startswith('ts = pd.to_datetime(e["ts"]')]
    assert len(ref_ts) == 1 and ref_ts[0] in LAZY_CLEAN_LOGS, f"разбор ts «ленивого» решения расходится с эталоном: {ref_ts}"
    r = _run_task1_check(LAZY_CLEAN_LOGS, tmp_path, "lazy_check.py")
    assert r.returncode != 0, "проверка задания 1 приняла ленивое решение"
    assert "AssertionError" in r.stderr and "пользователи в обеих группах не удалены" in r.stderr, (
        f"упала не та проверка:\n{r.stderr[-1500:]}")


def test_inv_4_task1_check_accepts_reference_solution(tmp_path):
    """INV-4 (контроль к предыдущему тесту): эталонное решение из ячейки-решения проходит ту же проверку."""
    assert VENV_PY.exists(), f"нет {VENV_PY}"
    _, solution, _ = _task1_parts()
    r = _run_task1_check(solution, tmp_path, "ref_check.py")
    assert r.returncode == 0, f"эталонное решение не прошло проверку:\n{r.stderr[-1500:]}"
