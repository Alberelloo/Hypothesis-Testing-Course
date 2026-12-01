"""Тесты B06a: занятия 01, 02, 05 (содержательные ошибки). INV-1…INV-6 из specs/B06a.md.

Объект проверки — три ноутбука курса I на HEAD (ревизия по умолчанию). Для INV-1 и INV-2
ревизию можно подменить переменной окружения B06A_REV (например, родитель первого коммита
«B06a:»), чтобы показать, что тест падает на исходном состоянии.

Правила:
- ноутбуки парсятся через json.loads(path.read_text(encoding='utf-8')); nbclient — только в INV-5;
- тексты ячеек — ''.join(source); регулярки применяются к декодированному тексту, флаг re.I;
- коммиты задачи — коммиты с темой «B06a:»; сравнения «до/после» — git show <h>:path против
  git show <h>^:path;
- INV-5 исполняет временный ноутбук из трёх code-ячеек 01 с помощью nbclient в ядре .venv-tests;
  сеть в ядре запрещается sitecustomize-модулем через PYTHONPATH (сам ноутбук остаётся из трёх ячеек).
"""
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
C1 = "1. Дизайн и анализ экспериментов"
NB01 = f"{C1}/01. Статистика в Python. Бутстрап/lecture.ipynb"
NB02 = f"{C1}/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb"
NB05 = f"{C1}/05. Методы ускорения AB тестов/lecture.ipynb"
NOTEBOOKS = (NB01, NB02, NB05)
TASK = "B06a"
TASK_PREFIX = TASK + ":"


# ---------------------------------------------------------------- общие хелперы
def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", check=True).stdout


def _rev():
    """Ревизия для INV-1/INV-2: HEAD или B06A_REV (для проверки на родителе)."""
    return os.environ.get("B06A_REV", "HEAD")


def _blob(rev, rel):
    return (ROOT / rel).read_text(encoding="utf-8") if rev is None else _git("show", f"{rev}:{rel}")


def _nb(rev, rel):
    return json.loads(_blob(rev, rel))


def _text(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _src(cell):
    return _text(cell.get("source"))


def _cells(nb, typ=None):
    return [c for c in nb["cells"] if typ is None or c.get("cell_type") == typ]


def _md_texts(nb):
    return [_src(c) for c in _cells(nb, "markdown")]


def _md_joined(nb):
    return "\n".join(_md_texts(nb))


def _stdout(cell):
    return "".join(_text(o.get("text")) for o in cell.get("outputs", []) or []
                   if o.get("output_type") == "stream" and o.get("name", "stdout") == "stdout")


def _outputs_text(nb):
    """Все выводы code-ячеек: stream, text/plain, text/html (без <script>)."""
    parts = []
    for c in _cells(nb, "code"):
        for o in c.get("outputs", []) or []:
            if o.get("output_type") == "stream":
                parts.append(_text(o.get("text")))
            elif o.get("output_type") in ("execute_result", "display_data"):
                d = o.get("data", {}) or {}
                if "text/plain" in d:
                    parts.append(_text(d["text/plain"]))
                if "text/html" in d:
                    parts.append(re.sub(r"<script\b.*?</script>", " ", _text(d["text/html"]),
                                        flags=re.S | re.I))
    return "\n".join(parts)


def _b06a_commits_oldest_first():
    log = _git("log", "--reverse", "--format=%H%x09%s", "HEAD").splitlines()
    return [ln.split("\t", 1)[0] for ln in log if ln.split("\t", 1)[1].startswith(TASK_PREFIX)]


# ---------------------------------------------------------------- INV-1: контентный, таблица
# FORBIDDEN: во всём markdown ноутбука нет совпадения. (нотбук, регулярка, пояснение)
FORBIDDEN = [
    (NB01, r"хорошо виден\w* на медиане", "01: ложное «хорошо виден на медиане»"),
    (NB02, r"ошибка 1 рода[^\n]*это квантиль", "02: α названа квантилем"),
    (NB02, r"правило «n ?> ?30» подходит", "02: «правило n > 30 подходит»"),
    (NB02, r"\(n\s*>\s*30\)", "02: «(n>30)» в предпосылках t-теста (02-c′)"),
    (NB05, r"VWE хорошо подходит для решения", "05: VWE как решение о раскатке без условий"),
    (NB05, r"станет нулём", "05: CUPED-метрика «станет нулём» (05-b)"),
    (NB05, r"\*\*обучать модель и применять её на одних и тех же данных нельзя\*\*",
     "05: запрет без кросс-фитинга для любых моделей (05-c)"),
]

# CONDITIONAL: (нотбук, [триггеры — все в одной ячейке], [требования — все в той же ячейке],
# пояснение). Триггер обязан найтись хотя бы в одной ячейке; в каждой ячейке, где он есть,
# обязаны быть все требования.
CONDITIONAL = [
    (NB01, [r"платящ", r"\bДИ\b"], [r"рандомизац|после воздействия|пост-?тритмент"],
     "01: ДИ по платящим — условность (отбор после рандомизации)"),
    (NB01, [r"115\.5"], [r"не накрывает"], "01: 115.5 — ДИ не накрывает 40.3"),
    (NB02, [r"\\chi\^2\s*=\s*z\^2"], [r"Йейтс", r"correction\s*=\s*False", r"объединённ"],
     "02-b: χ² = z² при условиях"),
    (NB02, [r"n\s*>\s*30"], [r"универсальн", r"асимметри", r"n\s*\(1\s*-\s*p\)|n\(1-p\)"],
     "02-c: «n > 30» только ориентир"),
    (NB02, [r"На маленьких выборках \$t\$-распределение"],
     [r"универсальн\w* порог", r"асимметри", r"хвост"], "02-c′: t-тест, без порога"),
    (NB02, [r"\*\*Ошибка 1 рода"], [r"критическ\w* значени\w*[^\n]{0,80}квантил"],
     "02-a: α vs критическое значение"),
    (NB05, [r"VWE", r"раскат"], [r"взвешенн", r"однородн", r"знак"],
     "05-a: VWE — взвешенное среднее, не ATE"),
    (NB05, [r"Независимость от воздействия"], [r"констант", r"1\s*-\s*\\rho\^2"],
     "05-b: CUPED при X=Y даёт константу"),
    (NB05, [r"(обуча|применя)\w*[^\n]{0,60}на одних и тех же данных"],
     [r"кросс-фитинг", r"CUPED|ANCOVA"], "05-c: запрет без кросс-фитинга только для гибких моделей"),
]


def _forbidden_hits(nb_text, pattern):
    return [m.group(0) for m in re.finditer(pattern, nb_text, re.I)]


def _conditional_violations(cells, triggers, requirements):
    hit = [i for i, t in enumerate(cells) if all(re.search(p, t, re.I) for p in triggers)]
    if not hit:
        return None, {"триггер не найден ни в одной ячейке": triggers}
    bad = {}
    for i in hit:
        miss = [r for r in requirements if not re.search(r, cells[i], re.I)]
        if miss:
            bad[i] = miss
    return hit, bad


def test_inv_1_detector_selftest():
    """INV-1 (самопроверка детектора): синтетические тексты ловятся/не ловятся правильно."""
    assert _forbidden_hits("… ошибка 1 рода — это квантиль …", r"ошибка 1 рода[^\n]*это квантиль")
    assert not _forbidden_hits("Ошибка 1 рода — вероятность", r"ошибка 1 рода[^\n]*это квантиль")
    cells = ["Платящие и ДИ, после воздействия", "Платящие и ДИ без условия"]
    hit, bad = _conditional_violations(cells, [r"платящ", r"\bДИ\b"],
                                       [r"рандомизац|после воздействия|пост-?тритмент"])
    assert hit == [0, 1] and bad == {1: [r"рандомизац|после воздействия|пост-?тритмент"]}


@pytest.mark.parametrize("nb_path,pattern,why", FORBIDDEN,
                         ids=[f"forbidden-{i}" for i in range(len(FORBIDDEN))])
def test_inv_1_forbidden_phrases_absent(nb_path, pattern, why):
    """INV-1 FORBIDDEN: исходная неверная формулировка отсутствует во всём markdown ноутбука.

    Пункт: {why}. Регулярка: {pattern!r}.
    """
    text = _md_joined(_nb(_rev(), nb_path))
    hits = _forbidden_hits(text, pattern)
    assert not hits, f"{why}: найдено {hits}"


@pytest.mark.parametrize("nb_path,triggers,requirements,why", CONDITIONAL,
                         ids=[f"conditional-{i}" for i in range(len(CONDITIONAL))])
def test_inv_1_conditional_phrases_qualified(nb_path, triggers, requirements, why):
    """INV-1 CONDITIONAL: триггер найден хотя бы в одной ячейке, и в каждой его ячейке есть
    требуемое уточнение. Пункт: {why}. Триггеры: {triggers}; требования: {requirements}.
    """
    cells = _md_texts(_nb(_rev(), nb_path))
    hit, bad = _conditional_violations(cells, triggers, requirements)
    assert hit is not None, f"{why}: {bad}"
    assert not bad, f"{why}: ячейки {hit} с триггером без уточнения: {bad}"


# ---------------------------------------------------------------- INV-2: 01-a печатает истину
def _gen_cell(nb):
    hits = [c for c in _cells(nb, "code") if "def generate_revenue" in _src(c)]
    assert len(hits) == 1, f"ячеек с def generate_revenue: {len(hits)}"
    return hits[0]


def test_inv_2_01a_prints_true_effects_in_order():
    """INV-2: в 01-a после каждой оценки печатается истина с флагом накрытия, порядок строк верный."""
    nb = _nb(_rev(), NB01)
    cell = _gen_cell(nb)
    src = _src(cell)
    assert "np.exp(6)" in src and "Истинная разность" in src, "исходник 01-a не содержит истину"
    out = _stdout(cell)
    pos = {}
    for key, pat in [
        ("mean_est", r"^Разность средних: "),
        ("mean_true", r"^Истинная разность средних: "),
        ("median_est", r"^Разность медиан чека платящих: "),
        ("median_true", r"^Истинная разность медиан чека платящих: "),
    ]:
        m = re.search(pat, out, re.M)
        assert m, f"нет строки {key!r} в выводе 01-a:\n{out}"
        pos[key] = m.start()
    assert pos["mean_est"] < pos["mean_true"] < pos["median_est"] < pos["median_true"], pos

    # аналитическая истина из параметров генератора (без новых случайных чисел)
    true_median = math.exp(6) * (1.1 - 1.0)
    true_mean = 0.2 * math.exp(6 + 1.2 ** 2 / 2) * (1.1 - 1.0)

    m_true = re.search(r"^Истинная разность средних: (\S+); ДИ накрывает истину: (да|нет)$", out, re.M)
    m_med = re.search(r"^Истинная разность медиан чека платящих: (\S+); ДИ накрывает истину: (да|нет)$",
                      out, re.M)
    assert m_true and m_med, f"формат строк «Истинная…» не совпал:\n{out}"
    assert m_true.group(1) == f"{true_mean:.1f}", f"истина средних: {m_true.group(1)} != {true_mean:.1f}"
    assert m_med.group(1) == f"{true_median:.1f}", f"истина медиан: {m_med.group(1)} != {true_median:.1f}"

    # флаг согласован с напечатанным ДИ: накрывает ли интервал истину
    m_mean_ci = re.search(r"^Разность средних: (-?\d+\.\d+), 95% ДИ: \((-?\d+\.\d+), (-?\d+\.\d+)\)",
                          out, re.M)
    m_med_ci = re.search(r"^Разность медиан чека платящих: (-?\d+\.\d+), 95% ДИ: "
                         r"\((-?\d+\.\d+), (-?\d+\.\d+)\), p-value: ", out, re.M)
    assert m_mean_ci and m_med_ci, f"не найдены строки оценок с ДИ:\n{out}"
    lo, hi = float(m_mean_ci.group(2)), float(m_mean_ci.group(3))
    assert m_true.group(2) == ("да" if lo <= true_mean <= hi else "нет"), (lo, hi, m_true.group(2))
    lo, hi = float(m_med_ci.group(2)), float(m_med_ci.group(3))
    assert m_med.group(2) == ("да" if lo <= true_median <= hi else "нет"), (lo, hi, m_med.group(2))


# ---------------------------------------------------------------- INV-3: текст ⊂ выводы
DEC = re.compile(r"(?<![\d.])\d+\.\d+(?!\d)")


def undeclared_decimals(new_md, old_md, outputs):
    """Десятичные числа markdown-ячейки, которых нет ни в выводах, ни в той же ячейке на родителе."""
    old_nums = set(DEC.findall(old_md or ""))
    bad = []
    for num in DEC.findall(new_md):
        if num in old_nums:
            continue
        if not re.search(rf"(?<![\d.]){re.escape(num)}(?!\d)", outputs):
            bad.append(num)
    return bad


def test_inv_3_detector_selftest():
    """INV-3 (самопроверка детектора): число 123.4, которого нет в выводах, ловится."""
    assert undeclared_decimals("Итог 123.4 при n", "", "Разность 12.5") == ["123.4"]
    assert undeclared_decimals("Итог 123.4 при n", "", "x 123.4 y") == []
    assert undeclared_decimals("Итог 123.4", "Итог 123.4", "") == []


def _changed_md_indices(commit, rel):
    old = _nb(f"{commit}^", rel)
    new = _nb(commit, rel)
    changed = []
    for i, c in enumerate(new["cells"]):
        if c.get("cell_type") != "markdown":
            continue
        o = old["cells"][i] if i < len(old["cells"]) else None
        if o is None or o.get("cell_type") != "markdown" or _src(o) != _src(c):
            changed.append((i, _src(c), _src(o) if o is not None else ""))
    return changed


def test_inv_3_changed_markdown_numbers_declared_in_outputs():
    """INV-3: каждое десятичное число в markdown-ячейках 01/02/05, изменённых коммитами «B06a:»,
    есть в выводах code-ячеек того же ноутбука на HEAD или было в той же ячейке на родителе."""
    commits = _b06a_commits_oldest_first()
    assert commits, "нет коммитов с темой B06a:"
    bad = {}
    checked = 0
    for h in commits:
        for nb_path in NOTEBOOKS:
            changed = _changed_md_indices(h, nb_path)
            if not changed:
                continue
            outputs = _outputs_text(_nb("HEAD", nb_path))
            for i, new_md, old_md in changed:
                checked += 1
                miss = undeclared_decimals(new_md, old_md, outputs)
                if miss:
                    bad[f"{h[:7]} {nb_path.split('/')[1][:2]} ячейка {i}"] = miss
    assert checked > 0, "B06a не менял markdown-ячейки 01/02/05"
    assert not bad, f"числа без вывода: {bad}"


# ---------------------------------------------------------------- INV-4: структура коммитов
ALLOWED_FILES_B06A = {
    NB01, NB02, NB05,
    "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md",
    # учётные файлы DoD задачи (как в B05): спека и отчёты кодера/тестера/ревьюера
    "specs/B06a.md",
}
ALLOWED_PATTERNS_B06A = (re.compile(r"^tests/.+"), re.compile(r"^reports/.+-B06a\.md$"))


def _file_allowed(f):
    return f in ALLOWED_FILES_B06A or any(r.match(f) for r in ALLOWED_PATTERNS_B06A)


def test_inv_4_commits_touch_only_allowed_files():
    """INV-4 (по коммитам): каждый коммит «B06a:» меняет только разрешённые файлы."""
    commits = _b06a_commits_oldest_first()
    assert commits
    bad = {}
    for h in commits:
        files = [f for f in _git("show", "--name-only", "--format=", h).splitlines() if f.strip()]
        extra = [f for f in files if not _file_allowed(f)]
        if extra:
            bad[h[:7]] = extra
    assert not bad, f"коммиты B06a трогают запрещённые файлы: {bad}"


def _code_key(cell):
    return json.dumps({"s": _src(cell), "o": cell.get("outputs", [])}, sort_keys=True, ensure_ascii=False)


def test_inv_4_code_cells_untouched_except_01a():
    """INV-4: 02 и 05 — исходники и выводы code-ячеек равны родителю первого коммита «B06a:»;
    в 01 изменена ровно одна code-ячейка (с def generate_revenue), прежние строки её вывода
    сохранены дословно; число ячеек каждого ноутбука равно родителю.
    Состояние «после» — последний коммит «B06a:» (commits[-1]), а не HEAD: позже B10a добавила
    ячейку в 02 (96 → 97), и сравнение с HEAD давало бы ложное падение (tests/README.md, история)."""
    commits = _b06a_commits_oldest_first()
    base = f"{commits[0]}^"
    problems = []
    for nb_path in NOTEBOOKS:
        old = _nb(base, nb_path)
        new = _nb(commits[-1], nb_path)
        if len(old["cells"]) != len(new["cells"]):
            problems.append(f"{nb_path}: число ячеек {len(old['cells'])} → {len(new['cells'])}")
            continue
        old_code = [(i, c) for i, c in enumerate(old["cells"]) if c.get("cell_type") == "code"]
        new_code = {i: c for i, c in enumerate(new["cells"]) if c.get("cell_type") == "code"}
        differing = [i for i, c in old_code if _code_key(c) != _code_key(new_code[i])]
        if nb_path == NB01:
            if len(differing) != 1:
                problems.append(f"01: изменено code-ячеек {differing}, ожидалась одна")
            else:
                i = differing[0]
                assert "def generate_revenue" in _src(new_code[i]), "изменённая ячейка 01 — не 01-a"
                old_lines = [ln.strip() for ln in _stdout(old["cells"][i]).splitlines() if ln.strip()]
                new_lines = {ln.strip() for ln in _stdout(new_code[i]).splitlines()}
                lost = [ln for ln in old_lines if ln not in new_lines]
                if lost:
                    problems.append(f"01-a: строки прежнего вывода утрачены: {lost}")
        else:
            if differing:
                problems.append(f"{nb_path.split('/')[1][:2]}: code-ячейки {differing} изменены")
    assert not problems, problems


# ---------------------------------------------------------------- INV-5: исполняемость 01-a
NET_BLOCK = (
    "import socket as _s\n"
    "_LOOP = ('127.0.0.1', 'localhost', '::1', '0.0.0.0', '')\n"
    "_orig_connect = _s.socket.connect\n"
    "_orig_gai = _s.getaddrinfo\n"
    "def _connect(self, address):\n"
    "    host = address[0] if isinstance(address, tuple) else address\n"
    "    if self.family == _s.AF_UNIX or host in _LOOP:\n"
    "        return _orig_connect(self, address)\n"
    "    raise OSError('сеть запрещена в тесте B06a: ' + str(host))\n"
    "def _gai(host, *a, **k):\n"
    "    if host in _LOOP:\n"
    "        return _orig_gai(host, *a, **k)\n"
    "    raise OSError('сеть запрещена в тесте B06a: ' + str(host))\n"
    "_s.socket.connect = _connect\n"
    "_s.getaddrinfo = _gai\n"
)


def _select_cells_01():
    """Три code-ячейки 01 по селекторам (индексы на HEAD справочно: 3, 50, 75)."""
    cells = _cells(_nb("HEAD", NB01), "code")
    imp = [c for c in cells if "import numpy as np" in _src(c)]
    pct = [c for c in cells if "def get_percentile_ci" in _src(c)]
    gen = [c for c in cells if "def generate_revenue" in _src(c)]
    assert len(imp) >= 1 and len(pct) == 1 and len(gen) == 1, (len(imp), len(pct), len(gen))
    return imp[0], pct[0], gen[0]


@pytest.mark.slow
def test_inv_5_01a_executes_and_reproduces_saved_output(tmp_path, monkeypatch):
    """INV-5: временный ноутбук из трёх code-ячеек 01 (импорты, get_percentile_ci, 01-a)
    исполняется через nbclient без сети; stdout ячейки 01-a совпадает с сохранённым построчно."""
    import nbformat
    from nbclient import NotebookClient

    imp, pct, gen = _select_cells_01()
    nb = nbformat.v4.new_notebook()
    nb.cells = [nbformat.v4.new_code_cell(_src(imp)), nbformat.v4.new_code_cell(_src(pct)),
                nbformat.v4.new_code_cell(_src(gen))]

    # сеть в ядре: sitecustomize через PYTHONPATH блокирует сокеты до старта ядра
    netdir = tmp_path / "nonet"
    netdir.mkdir()
    (netdir / "sitecustomize.py").write_text(NET_BLOCK, encoding="utf-8")
    monkeypatch.setenv("PYTHONPATH", str(netdir))
    monkeypatch.setenv("MPLBACKEND", "Agg")
    monkeypatch.setenv("PATH", os.path.dirname(sys.executable) + os.pathsep + os.environ.get("PATH", ""))
    # проверка, что блокировка работает в том же интерпретаторе
    probe = subprocess.run([sys.executable, "-c", "import socket; socket.create_connection(('example.com', 80), 3)"],
                           capture_output=True, text=True, timeout=60)
    assert probe.returncode != 0 and "сеть запрещена" in probe.stderr, probe.stderr

    client = NotebookClient(nb, timeout=600, kernel_name="python3", allow_errors=False,
                            resources={"metadata": {"path": str(tmp_path)}})
    client.execute()

    executed = "".join(o.get("text", "") for o in nb.cells[2].outputs
                       if o.get("output_type") == "stream" and o.get("name", "stdout") == "stdout")
    saved = _stdout(_select_cells_01()[2])
    got_lines = [ln.rstrip() for ln in executed.splitlines()]
    want_lines = [ln.rstrip() for ln in saved.splitlines()]
    assert got_lines == want_lines, f"исполнено:\n{executed}\nсохранено:\n{saved}"


# ---------------------------------------------------------------- INV-6: регрессия
def test_inv_6_site_builds_and_b01_b05_suites_green():
    """INV-6: python site/build_site.py завершается с кодом 0; тесты B01…B05 зелёные (не slow)."""
    r = subprocess.run([sys.executable, "site/build_site.py"], cwd=ROOT, capture_output=True,
                       text=True, encoding="utf-8", timeout=600)
    assert r.returncode == 0, r.stderr[-2000:]
    files = [f"tests/test_{b}.py" for b in ("B01", "B02", "B03", "B04", "B05")]
    r = subprocess.run([sys.executable, "-m", "pytest", *files, "-q", "-m", "not slow"], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8", timeout=1200)
    assert r.returncode == 0, r.stdout[-3000:]
