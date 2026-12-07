"""Тесты задачи B13h (финальная уборка учёта после П5 и П6).

Спека: specs/B13h.md, раздел «Инварианты для тестов» (INV-1…INV-6) и «Критерии приёмки».
Отчёт тестера: reports/tester-B13h.md. Все тесты не-slow: ноутбуки не исполняются, генератор не запускается.

Базы сравнения:
- B13h-база = родитель первого коммита «B13h:» (env `B13H_BASE` переопределяет);
- самопроверка детектора — ревизии `1b5f629` (по спеке) и `2786c28^` (родитель коммита B13h).
"""
import ast
import fnmatch
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import hours_canon  # noqa: E402

COURSE_DIR = "1. Дизайн и анализ экспериментов"
ADR4_REL = "docs/decisions/0004-learning-order.md"
INDEX_REL = "docs/seminar-designs/index.md"
BACKLOG_REL = "IMPROVEMENT-BACKLOG.md"

# ---------------------------------------------------------------- INV-1: детектор «планируемых» П5/П6
# Белый список (спека, INV-1): не сканируется, причина — в значении.
WHITELIST = {
    "reviews/**": "аудит — исторический документ (спека B13h, «Запрещено»)",
    "specs/**": "спеки задач — записи своего времени",
    "reports/**": "отчёты кодеров и тестеров — журнал задачи",
    "docs/PROGRESS.md": "журнал задач (живой журнал, не текст курса)",
    "tests/**": "тесты и журналы; ожидания кода, не текст курса",
    "docs/decisions/* (кроме 0004)": "ADR — записи решений своего времени (0008, 0009, 0018, 0031, 0032)",
    "docs/decisions/0004 от «### Ревизия …»": "ревизии ADR 0004 — записи своего времени",
    "IMPROVEMENT-BACKLOG.md": "проверяется точечно в INV-4, не детектором INV-1",
}
P_RE = re.compile(r"\bП[56]\b")
W_RE = re.compile(r"планиру|будущ|запланирован|🚧|в разработке|deferred|in progress|B13h", re.IGNORECASE)


def _git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def _git_show(rev, path):
    return _git("show", f"{rev}:{path}")


def _cut_before_revision(lines):
    """ADR 0004 до первой строки «### Ревизия …» (INV-1): ревизии — записи своего времени."""
    for i, ln in enumerate(lines):
        if ln.startswith("### Ревизия"):
            return lines[:i]
    return lines


def _nb_markdown_lines(path):
    nb = json.loads(path.read_text(encoding="utf-8"))
    out = []
    for cell in nb.get("cells", []):
        if cell.get("cell_type") != "markdown":
            continue
        src = cell.get("source", "")
        src = "".join(src) if isinstance(src, list) else src
        out.extend(src.splitlines())
    return out


def _live_corpus():
    """Список (метка, строки) — «живые» документы INV-1 из рабочего дерева."""
    corpus = []
    for rel in ["README.md", "PLAN.md", "docs/NUMBERING.md", INDEX_REL]:
        corpus.append((rel, (ROOT / rel).read_text(encoding="utf-8").splitlines()))
    corpus.append((ADR4_REL, _cut_before_revision((ROOT / ADR4_REL).read_text(encoding="utf-8").splitlines())))
    course = ROOT / COURSE_DIR
    for p in sorted(course.rglob("README.md")):
        rel = p.relative_to(ROOT).as_posix()
        corpus.append((rel, p.read_text(encoding="utf-8").splitlines()))
    for p in sorted(course.rglob("*.ipynb")):
        if ".ipynb_checkpoints" in p.parts:
            continue
        rel = p.relative_to(ROOT).as_posix()
        corpus.append((rel + " [markdown-ячейки]", _nb_markdown_lines(p)))
    return corpus


def _planned_hits(lines):
    return [ln for ln in lines if P_RE.search(ln) and W_RE.search(ln)]


def test_inv_1_corpus_covers_course_readmes_and_notebooks():
    """INV-1: корпус покрывает все README и ноутбуки Курса I и не пересекается с белым списком."""
    corpus = _live_corpus()
    labels = [lab for lab, _ in corpus]
    nb = [lab for lab in labels if lab.endswith("[markdown-ячейки]")]
    readmes = [lab for lab in labels if lab.endswith("README.md") and lab.startswith(COURSE_DIR)]
    nb_on_disk = [p for p in (ROOT / COURSE_DIR).rglob("*.ipynb") if ".ipynb_checkpoints" not in p.parts]
    rd_on_disk = list((ROOT / COURSE_DIR).rglob("README.md"))
    assert len(nb) == len(nb_on_disk) > 0
    assert len(readmes) == len(rd_on_disk) > 0
    for lab in labels:
        assert not lab.startswith(("reviews/", "specs/", "reports/", "tests/", "docs/PROGRESS.md")), lab
        assert not (lab.startswith("docs/decisions/") and lab != ADR4_REL), lab


def test_inv_1_no_planned_wording_next_to_p5_p6_in_live_docs():
    """INV-1 (крит. 1): ни в одной «живой» строке П5/П6 не названы планируемыми/будущими/в разработке/deferred/B13h."""
    hits = []
    for label, lines in _live_corpus():
        for ln in _planned_hits(lines):
            hits.append(f"{label}: {ln}")
    assert not hits, "строки-нарушители:\n" + "\n".join(hits)


def test_inv_1_detector_self_check_pre_b13h_state():
    """INV-1: детектор не слепой — на состоянии до B13h (1b5f629 по спеке и 2786c28^) находит строки."""
    for rev in ["1b5f629", "2786c28^"]:
        readme = _git_show(rev, "README.md").splitlines()
        adr = _cut_before_revision(_git_show(rev, ADR4_REL).splitlines())
        assert len(_planned_hits(readme)) >= 1, (rev, "README.md")
        assert len(_planned_hits(adr)) >= 1, (rev, ADR4_REL)


def test_inv_1_detector_synthetic_positive_and_negative():
    """INV-1: детектор срабатывает на «планируемый П6» и молчит на «П6 создан в B13-P6»."""
    assert _planned_hits(["Семинар П6 пока планируемый."])
    assert _planned_hits(["П5 в разработке"])
    assert not _planned_hits(["П6 создан в B13-P6 и стоит в M6 сразу после 13."])
    assert not _planned_hits(["«Найди поломку» — дизайн, реализация (задача B13) в статусе deferred."])


# ---------------------------------------------------------------- INV-2: числа корневого README
OBJEM_RE = re.compile(r"(\d+) (?:занят\w*|лекц\w*|семинар\w*) · ([\d.]+) ч")
PAIRS = hours_canon.PAIRS
HOURS = hours_canon.HOURS
EXPECTED_OBJEM = [
    (len(PAIRS), sum(HOURS.values())),
    (len(hours_canon.LECTURES), sum(HOURS[k] for k in hours_canon.LECTURES)),
    (len(hours_canon.SEMINARS), sum(HOURS[k] for k in hours_canon.SEMINARS)),
]


def _objem_pairs(line):
    return [(int(n), float(h)) for n, h in OBJEM_RE.findall(line)]


def test_inv_2_root_readme_objem_equals_canon():
    """INV-2 (крит. 2): «Объём» корневого README численно равен hours_canon; строка одна; «С планируемыми» нет."""
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    lines = text.splitlines()
    objem = [ln for ln in lines if ln.startswith("**Объём:**")]
    assert len(objem) == 1, objem
    assert _objem_pairs(objem[0]) == EXPECTED_OBJEM, (_objem_pairs(objem[0]), EXPECTED_OBJEM)
    assert "С планируемыми" not in text
    assert "**Объём:** 24 занятия · 46.5 ч (17 лекций · 31.5 ч, 7 семинаров · 15 ч)." in lines
    assert "Аудиторная норма: пара = 1.5 ч, занятие длится 1 или 2 пары (всего 31 пара)." in lines


def test_inv_2_norm_line_pairs_equal_canon():
    """INV-2: строка «Аудиторная норма» — «всего N пар», N == сумма PAIRS == 31."""
    lines = (ROOT / "README.md").read_text(encoding="utf-8").splitlines()
    norm = [ln for ln in lines if ln.startswith("Аудиторная норма")]
    assert len(norm) == 1, norm
    m = re.search(r"всего (\d+) пар", norm[0])
    assert m, norm[0]
    assert int(m.group(1)) == sum(PAIRS.values()) == 31


def test_inv_2_first_pair_equals_canon_objem_line_and_course_readme():
    """INV-2 (крит. 2): первая пара совпадает с первой парой hours_canon.OBJEM_LINE и с «Объём» README курса."""
    canon_first = _objem_pairs(hours_canon.OBJEM_LINE)[0]
    root_first = _objem_pairs(
        next(ln for ln in (ROOT / "README.md").read_text(encoding="utf-8").splitlines() if ln.startswith("**Объём:**"))
    )[0]
    course_line = next(
        ln for ln in (ROOT / COURSE_DIR / "README.md").read_text(encoding="utf-8").splitlines()
        if ln.startswith("**Объём:**")
    )
    assert root_first == canon_first == (24, 46.5)
    assert _objem_pairs(course_line)[0] == canon_first


# ---------------------------------------------------------------- INV-3: ADR 0004
PLANNED_HEAD = "### Планируемые места будущих семинаров"


def _adr_planned_section(lines):
    start = lines.index(PLANNED_HEAD)
    end = next(i for i in range(start + 1, len(lines)) if lines[i].startswith("#"))
    return lines[start:end]


def test_inv_3_adr_0004_planned_places_one_bullet():
    """INV-3 (крит. 3): в «Планируемых местах» ровно один буллет — семинар по 03; «B13h» в разделе нет."""
    text = (ROOT / ADR4_REL).read_text(encoding="utf-8")
    lines = text.splitlines()
    section = _adr_planned_section(lines)
    bullets = [ln for ln in section if ln.startswith("- ")]
    assert bullets == ["- новый семинар по 03 — в M3, после 03."], bullets
    assert not any("B13h" in ln for ln in section)
    assert "Записываются только здесь" in "\n".join(section)
    assert "П6 создан в B13-P6" in " ".join(" ".join(section).split())


def test_inv_3_adr_0004_paragraph_after_list_exact():
    """INV-3: абзац после списка — текст из спеки (П7, П5, П6 с ревизиями), без фразы про B13h."""
    lines = (ROOT / ADR4_REL).read_text(encoding="utf-8").splitlines()
    section = _adr_planned_section(lines)
    flat = " ".join(" ".join(section).split())
    expected = (
        "П7 создан в B07a и стоит в таблице порядка последним в M7 (ADR 0008). П5 создан в B13-P5 и стоит в M5 после П3 "
        "(ревизия «B13-P5» ниже). П6 создан в B13-P6 и стоит в M6 сразу после 13 (ревизия «B13-P6» ниже)."
    )
    assert expected in flat
    assert "убирает финальная уборка" not in flat


def test_inv_3_adr_0004_table_m6_order_present():
    """INV-3: таблица порядка M6 не изменена: «13 → П6 → 14 → 15»."""
    lines = (ROOT / ADR4_REL).read_text(encoding="utf-8").splitlines()
    assert "| M6 | Байес, бандиты, ранжирование | 13 → П6 → 14 → 15 |" in lines


# ---------------------------------------------------------------- INV-4: статусы B13
def _md_section(lines, heading):
    start = lines.index(heading)
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return lines[start:end]


def test_inv_4_index_status_section():
    """INV-4 (крит. 4): «Назначение и статус» — П5 и П6 реализованы; старой фразы про движок нет."""
    text = (ROOT / INDEX_REL).read_text(encoding="utf-8")
    section = " ".join(" ".join(_md_section(text.splitlines(), "## Назначение и статус")).split())
    assert "П5 и П6 реализованы" in section
    assert "ADR 0031" in section
    assert "«Найди поломку» — дизайн, реализация (задача B13) в статусе deferred." in section
    assert "specs/B13-design.md" in section
    assert "семинары собираются на новом движке" not in text


def test_inv_4_index_do_list_section():
    """INV-4: «Что делается при реализации» — без RESERVED_SEMINARS, с «Найди поломку», пункт про П5/П6 вставлен."""
    lines = (ROOT / INDEX_REL).read_text(encoding="utf-8").splitlines()
    section = _md_section(lines, "## Что делается при реализации")
    text = "\n".join(section)
    assert "RESERVED_SEMINARS" not in text
    assert "Найди поломку" in text
    assert "Снятие П5 и П6" not in text
    first = next(ln for ln in section[1:] if ln.strip())
    assert first.startswith("Для П5 и П6 список закрыт задачами B13-P5 и B13-P6")
    # остальные чекбоксы не тронуты: набор «- [ ]» совпадает с родителем коммита B13h без удалённого пункта
    parent_lines = _git_show("2786c28^", INDEX_REL).splitlines()
    parent_section = _md_section(parent_lines, "## Что делается при реализации")
    boxes_now = [ln for ln in section if ln.startswith("- [ ]")]
    boxes_parent = [ln for ln in parent_section if ln.startswith("- [ ]")]
    assert boxes_now == [b for b in boxes_parent if "Снятие П5 и П6" not in b]


def test_inv_4_index_deviation_paragraph_added():
    """INV-4: в «Расхождения с PLAN.md» добавлена запись о разрешении B13-P5 (текст спеки)."""
    text = " ".join((ROOT / INDEX_REL).read_text(encoding="utf-8").split())
    assert ("Разрешено в B13-P5: строка I.П5 в PLAN.md переведена на новые данные; «Опирается на» — I.12 "
            "(решение формана 1, specs/B13-P5.md).") in text


def test_inv_4_backlog_b13_status_line_and_no_stale_wording():
    """INV-4 (крит. 4): статус B13 — deferred только для «найди поломку»; строки «B13 (реализация П5/П6» нет."""
    text = (ROOT / BACKLOG_REL).read_text(encoding="utf-8")
    lines = text.splitlines()
    head = next(i for i, ln in enumerate(lines) if ln.startswith("### B13 ·"))
    status = next(ln for ln in lines[head + 1:] if ln.startswith("**Статус:**"))
    assert "найди поломку" in status.lower(), status
    assert "B13 (реализация П5/П6" not in text
    for ln in lines:
        if "B13 (реализация)" in ln and "deferred" in ln:
            assert "найди поломку" in ln.lower(), ln
        if "B13 (реализация" in ln and "deferred" in ln:
            assert "найди поломку" in ln.lower(), ln


def test_inv_4_index_and_backlog_no_statement_that_p5_p6_deferred():
    """INV-4 (крит. 4, точечно): П5/П6 не названы отложенными ни в «Назначение и статус» index.md, ни в бэклоге.

    В статусе бэклога «deferred» стоит рядом с П5/П6 намеренно (для «найди поломку»); проверяется, что П5 и П6
    там «возобновлены», а в index.md «deferred» относится к предложению про «Найди поломку».
    """
    lines = (ROOT / BACKLOG_REL).read_text(encoding="utf-8").splitlines()
    head = next(i for i, ln in enumerate(lines) if ln.startswith("### B13 ·"))
    nxt = next(i for i in range(head + 1, len(lines)) if lines[i].startswith("### "))
    status = next(ln for ln in lines[head:nxt] if ln.startswith("**Статус:**"))
    assert "возобновлены" in status
    flat = " ".join(" ".join(_md_section(_read_lines(INDEX_REL), "## Назначение и статус")).split())
    assert re.search(r"П5 и П6[^.]*deferred", flat) is None, flat
    assert "«Найди поломку» — дизайн, реализация (задача B13) в статусе deferred." in flat


def _read_lines(rel):
    return (ROOT / rel).read_text(encoding="utf-8").splitlines()


# ---------------------------------------------------------------- INV-5: согласование тестов
def _b13h_base():
    env = os.environ.get("B13H_BASE")
    if env:
        return env
    first = _git("log", "--reverse", "--format=%H", "--grep=^B13h:").split()[0]
    return _git("rev-parse", f"{first}^").strip()


def _last_b13h_commit(root=ROOT):
    """Верхняя граница диапазона B13h — последний коммит «B13h:», а не HEAD (DL-22, ревизия INV-6).
    Нет таких коммитов (rebase/squash/shallow) — явный отказ, а не пустой диапазон."""
    out = subprocess.run(["git", "log", "--format=%H", "--grep=^B13h:"], cwd=root,
                         capture_output=True, text=True, check=True).stdout.split()
    if not out:
        pytest.fail("нет коммитов «B13h:» в истории (rebase/squash/shallow?): диапазон B13h не определён")
    return out[0]


def _diff_names(base, *paths, root=ROOT):
    args = ["git", "diff", "--name-only", f"{base}..{_last_b13h_commit(root)}"]
    if paths:
        args += ["--", *paths]
    out = subprocess.run(args, cwd=root, capture_output=True, text=True, check=True).stdout
    return [p for p in out.splitlines() if p.strip()]


def test_inv_5_changed_test_files_at_most_6():
    """INV-5 (крит. 5): число изменённых файлов в tests/ с базы B13h ≤ 6 (стоп-правило спеки)."""
    names = _diff_names(_b13h_base(), "tests/")
    assert len(names) <= 6, names


def test_inv_5_p5_adr_0004_expectation_moved_not_weakened():
    """INV-5: «- П6 — в M6» проверяется в функции, читающей текст через _git_show(_b13p5_rev(...)); M5-строка сохранена."""
    src = (ROOT / "tests" / "test_B13_P5.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    holders = []
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            consts = {n.value for n in ast.walk(node) if isinstance(n, ast.Constant) and isinstance(n.value, str)}
            if any(c.startswith("- П6 — в M6") for c in consts):
                holders.append(node)
    assert [f.name for f in holders] == ["test_adr_0004_revision_and_m5_order"], [f.name for f in holders]
    func = holders[0]

    def is_call(n, name):
        return isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == name

    reads_rev = any(
        is_call(n, "_git_show") and n.args and is_call(n.args[0], "_b13p5_rev") for n in ast.walk(func)
    )
    assert reads_rev, "«- П6 — в M6» должна проверяться на ревизии B13-P5 через _git_show(_b13p5_rev(...))"
    consts = {n.value for n in ast.walk(func) if isinstance(n, ast.Constant) and isinstance(n.value, str)}
    assert "| M5 | Сложные единицы рандомизации | 11 → 12 → П3 → П5 |" in consts
    assert "- П6" in consts  # на HEAD: «нет П6 в списке»
    assert "- П5" in consts  # «нет П5 в списке» сохранено


def test_inv_5_p5_adr_0004_test_green_subprocess():
    """INV-5: `pytest tests/test_B13_P5.py -k adr_0004` зелёный (запуск в дочернем процессе, тот же интерпретатор)."""
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/test_B13_P5.py", "-k", "adr_0004", "-q", "-p", "no:cacheprovider"],
        cwd=ROOT, capture_output=True, text=True, timeout=900,
    )
    out = proc.stdout + proc.stderr
    assert proc.returncode == 0, out[-3000:]
    assert re.search(r"\d+ passed", out), out[-1000:]


# ---------------------------------------------------------------- INV-6: границы
ALLOWED = [
    "README.md",
    ADR4_REL,
    INDEX_REL,
    BACKLOG_REL,
    "docs/PROGRESS.md",
    "tests/test_B13_P5.py",
    "tests/test_B13h.py",
    "tests/README.md",
    "specs/B13h.md",
    "reports/*B13h*",
]
FORBIDDEN_PREFIXES = (COURSE_DIR + "/", "reviews/", "PLAN.md", "tests/hours_canon.py")


def _b13h_commits(base):
    return _git("log", "--format=%H", f"{base}..HEAD", "--grep=^B13h:").split()


def test_inv_6_changed_paths_within_allowed_set():
    """INV-6 (крит. 6): пути, изменённые коммитами «B13h:» (база..HEAD), ⊆ «Можно менять» + specs/B13h.md
    + reports/*B13h*. Файлы коммитов других задач в диапазон не входят (см. test_inv_6_literal_range_note)."""
    base = _b13h_base()
    commits = _b13h_commits(base)
    assert commits, "нет коммитов «B13h:» в диапазоне база..HEAD"
    changed = set()
    for c in commits:
        changed.update(p for p in _git("diff-tree", "--no-commit-id", "--name-only", "-r", c).splitlines() if p)
    changed.update(p for p in _git("status", "--porcelain").splitlines() if p.startswith("?? "))
    changed = {p[3:] if p.startswith("?? ") else p for p in changed}
    bad = sorted(p for p in changed if not any(fnmatch.fnmatchcase(p, pat) for pat in ALLOWED))
    assert not bad, bad
    assert not [p for p in changed if p.startswith(FORBIDDEN_PREFIXES) or p == "PLAN.md"], sorted(changed)


def test_inv_6_literal_range_note():
    """INV-6 (справка): литеральный диапазон база..HEAD. Коммиты, не начинающиеся с «B13h:», в нём есть —
    выводим их пути и проверяем, что все такие пути принадлежат коммитам не-B13h (состав диапазона, не B13h)."""
    base = _b13h_base()
    literal = set(_diff_names(base))
    own = set()
    for c in _b13h_commits(base):
        own.update(p for p in _git("diff-tree", "--no-commit-id", "--name-only", "-r", c).splitlines() if p)
    extra = sorted(literal - own)
    print("\n[info] литеральный диапазон: вне коммитов B13h:", extra)
    other_commits = _git("log", "--format=%h %s", f"{base}..HEAD", "--invert-grep", "--grep=^B13h:").splitlines()
    print("[info] коммиты диапазона не B13h:", other_commits)
    assert other_commits or not extra, extra
