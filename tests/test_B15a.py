"""Тесты B15a: точки разреза на две пары в 05, 12, П3, П4 и раздел «Две пары» в README (specs/B15.md, INV-1, INV-2).
Состояние — ревизия 1 спеки (по ревью B15a круг 1): правило списка H — все строки markdown-ячеек.

Конвенции tests/README.md (регрессионные тесты задачи Bxx):
- объекты задачи — коммиты с темой, начинающейся с «B15a:»; BASE = родитель первого из них (bf60624);
- REV_NB = последний коммит «B15a:», меняющий *.ipynb (сейчас 3eea38a);
  REV_README[занятие] = последний коммит «B15a:», меняющий README этого занятия
  (круг 2 меняет README 12 и П4 → 070835b; README 05 и П3 → 3eea38a); REV_ALL = последний коммит «B15a:» (для
  hours_canon и ADR). Env B15A_REV переопределяет все REV разом: B15A_REV=bf60624 — состояние до задачи;
  B15A_REV=3eea38a — редакция круга 1 (на ней INV-2 обязан падать для README 12 и П4);
- тексты ноутбуков и README читаются с REV через git show, а не из рабочего дерева; сети нет;
- файлы задачи = объединение файлов коммитов «B15a:» против родителей; белый список — они плюс
  reports/tester-B15a.md и reports/reviewer-B15a.md (закрывающий коммит, CLAUDE.md §5).

Тесты B15b/B15c (FAST, b15-fast, подстановки `A if FAST else B`) здесь не пишутся.

Тесты `test_bnd_*` проверяют «Границы» спеки для коммита B15a; это не INV спеки.
Тест `test_inv_1_existing_cells_unchanged_vs_base` — регрессия прежних ячеек 05, 12, П3, П4 относительно BASE
(побайтно через json-сериализацию с отступом 1 или 2, которую воспроизводит сам BASE).
"""
import difflib
import json
import os
import re
import subprocess
from pathlib import Path, PurePosixPath

import pytest

ROOT = Path(__file__).resolve().parents[1]
C1 = "1. Дизайн и анализ экспериментов"
TASK = "B15a:"
BREAK_ID = "b15-session-break"
ADR = "docs/decisions/0019-b15-sessions-fast.md"
ADR07 = "docs/decisions/0007"
CANON = "tests/hours_canon.py"
SEC_TITLE = "## Две пары"
TEMPLATE = ("## Конец первой пары\n\n"
            "Вторая пара начинается с раздела «{x}». Состав пар — в README занятия, раздел «Две пары».\n\n"
            "Чтобы продолжить в новой сессии (Colab сбрасывает среду между сессиями), сначала выполните все ячейки выше:\n"
            "«Среда выполнения → Выполнить предшествующие» в Colab или «Run All Above» в Jupyter и VS Code.")
LINK_RE = re.compile(r"\[([^\]]*)\]\([^)]*\)")

# Занятие -> папка, X (заголовок пары 2 без «#» и без ссылки), регэксп первой строки ячейки разреза,
# уровни заголовков H (префиксы строк markdown-ячеек), исключения из H.
LESSONS = {
    "05": dict(dir=f"{C1}/05. Методы ускорения AB тестов", x="CUPED",
               head_re=r"### \[CUPED\]\(.+\)", levels=("## ", "### "), drop={"Библиотеки и общие функции"}),
    "12": dict(dir=f"{C1}/12. Кластерные AB тесты", x="Сценарий: готовые группы",
               head_re=r"## Сценарий: готовые группы", levels=("## ",), drop=set()),
    "П3": dict(dir=f"{C1}/П3. Тестирование в оффлайн", x="6. Вторая волна: магазины выбрал бизнес",
               head_re=r"## 6\. Вторая волна: магазины выбрал бизнес", levels=("## ",), drop=set()),
    "П4": dict(dir=f"{C1}/П4. Последовательное тестирование", x="5. Прогон логов по дням",
               head_re=r"## 5\. Прогон логов по дням", levels=("## ",), drop=set()),
}
for _key, _cfg in LESSONS.items():
    _fname = "lecture.ipynb" if _key in ("05", "12") else "practice.ipynb"
    _cfg["nb"] = f"{_cfg['dir']}/{_fname}"
    _cfg["readme"] = f"{_cfg['dir']}/README.md"
    _cfg["drop"] = set(_cfg["drop"]) | {"Конец первой пары"}
NB_PATHS = [c["nb"] for c in LESSONS.values()]
README_PATHS = [c["readme"] for c in LESSONS.values()]

# Жёсткая фиксация (спека INV-2, «Ожидаемый H на момент ревизии 1»): пара 1 и пара 2 по занятиям.
SPEC_PAIRS = {
    "05": (["Зачем ускорять A/B-тесты", "Что можно изменить в дизайне теста", "Методы уменьшения дисперсии",
            "Очистка данных от выбросов", "Стратификация", "Бакетизация", "Линеаризация", "Variance-Weighted Estimator"],
           ["CUPED", "Функция: CUPED на своём логе", "Predictive CUPED", "CUPAC", "MLRATE",
            "Сравнение методов с ML", "Какой метод выбрать", "Заключение"]),
    "12": (["Зачем назначать воздействие группам", "Цена кластеризации: ICC и эффект дизайна",
            "Единица рандомизации и единица анализа", "Как рандомизировать", "Как анализировать"],
           ["Сценарий: готовые группы", "Сценарий: интерференция и кластеры на графе",
            "Проверка остаточной интерференции", "Сценарий: геоэксперименты", "Кейсы компаний",
            "Чек-лист запуска", "Типичные ошибки", "Заключение"]),
    "П3": (["0. Подготовка", "1. Данные и отбор магазинов", "2. Цена неверной единицы анализа",
            "3. Дизайн: что на самом деле снижает разброс", "4. Мощность: инъекция эффекта вместо формулы",
            "5. Первая волна: случайно внутри пар"],
           ["6. Вторая волна: магазины выбрал бизнес", "7. Проверка сопоставимости групп", "8. Ловушки оффлайна",
            "9. Решение"]),
    "П4": (["0. Подготовка", "1. Цена подглядывания", "2. План GST", "3. mSPRT и выбор $\\tau$",
            "4. Выручка и тяжёлый хвост"],
           ["5. Прогон логов по дням", "6. Завышение эффекта при ранней остановке", "7. Новизна и недельный цикл",
            "8. Срыв плана", "9. Решение и регламент", "Итоги"]),
}

# Белый список файлов задачи B15a (спека «Границы», коммит 3eea38a + круг 2 + отчёты ролей).
WHITELIST = set(NB_PATHS) | set(README_PATHS) | {
    ADR, "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md", "specs/B15.md",
    "reports/coder-B15a.md", "reports/tester-B15a.md", "reports/reviewer-B15a.md",
    "tests/test_B15a.py", "tests/README.md",
}
FORBIDDEN_PREFIXES = [f"{C1}/{p}" for p in ("03.", "07.", "13.", "15.", "П1.", "П2.")] + [
    "site/", "tests/hours_canon.py", ADR07,
]


# ---------------------------------------------------------------- git
def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", check=True).stdout


def _exists(rev, rel):
    return subprocess.run(["git", "cat-file", "-e", f"{rev}:{rel}"], cwd=ROOT,
                          capture_output=True).returncode == 0


def _blob(rev, rel):
    assert _exists(rev, rel), f"файла {rel} нет на ревизии {rev}"
    return _git("show", f"{rev}:{rel}")


def _bytes(rev, rel):
    assert _exists(rev, rel), f"файла {rel} нет на ревизии {rev}"
    return subprocess.run(["git", "show", f"{rev}:{rel}"], cwd=ROOT, capture_output=True, check=True).stdout


def _files_of(commit):
    return set(f for f in _git("show", "--name-only", "--format=", commit).splitlines() if f)


def _task_commits():
    rows = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H\t%s").splitlines()]
    return [h for h, s in rows if s.startswith(TASK)]


COMMITS = _task_commits()
assert COMMITS, "нет коммитов с темой «B15a:»"
NB_COMMITS = [h for h in COMMITS if any(f.endswith(".ipynb") for f in _files_of(h))]
assert NB_COMMITS, "нет коммитов «B15a:», меняющих *.ipynb"
BASE = f"{COMMITS[0]}^"
ENV_REV = os.environ.get("B15A_REV")
REV_NB = ENV_REV or NB_COMMITS[-1]
REV_ALL = ENV_REV or COMMITS[-1]


def _last_touching(rel):
    hs = [h for h in COMMITS if rel in _files_of(h)]
    assert hs, f"нет коммита «B15a:», меняющего {rel}"
    return hs[-1]


REV_README = {key: ENV_REV or _last_touching(cfg["readme"]) for key, cfg in LESSONS.items()}
TASK_FILES = set().union(*(_files_of(h) for h in COMMITS))


# ---------------------------------------------------------------- разбор
def _j(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _src(cell):
    return _j(cell.get("source", ""))


def _nb(rev, rel):
    return json.loads(_blob(rev, rel))


def _has_break(cell):
    return cell.get("metadata", {}).get("id") == BREAK_ID or cell.get("id") == BREAK_ID


def _title(line, prefix):
    """Заголовок без префикса уровня, без markdown-ссылок [t](url) (→ t), концы строк обрезаны."""
    return LINK_RE.sub(r"\1", line[len(prefix):]).strip()


def _headings(nb, levels, drop):
    """H (INV-2, ревизия 1): ВСЕ строки source markdown-ячеек (source склеен, затем split по «\\n»),
    начинающиеся с префикса уровня из levels, в порядке ячеек и строк; code-ячейки не сканируются;
    исключения drop — по заголовку после очистки."""
    out = []
    for c in nb["cells"]:
        if c.get("cell_type") != "markdown":
            continue
        for ln in _src(c).split("\n"):
            for p in levels:
                if ln.startswith(p):
                    title = _title(ln, p)
                    if title not in drop:
                        out.append(title)
                    break
    return out


def _headings_first_line_only(nb, levels, drop):
    """Старое (дефектное) правило ревизии 0: только первая строка каждой markdown-ячейки.
    Нужно только для самопроверки: на 12 и П4 оно обязано расходиться с H."""
    out = []
    for c in nb["cells"]:
        if c.get("cell_type") != "markdown":
            continue
        first = _src(c).split("\n", 1)[0]
        for p in levels:
            if first.startswith(p):
                title = _title(first, p)
                if title not in drop:
                    out.append(title)
                break
    return out


def _readme_section(readme):
    lines = readme.split("\n")
    goals = [k for k, ln in enumerate(lines) if ln == "## Цели занятия"]
    assert len(goals) == 1, f"«## Цели занятия» встречается {len(goals)} раз"
    h2 = [k for k in range(goals[0] + 1, len(lines)) if lines[k].startswith("## ")]
    assert h2 and lines[h2[0]] == SEC_TITLE, f"следующий H2 после «## Цели занятия» — {lines[h2[0]] if h2 else None!r}, а не «{SEC_TITLE}»"
    nxt = [k for k in range(h2[0] + 1, len(lines)) if lines[k].startswith("## ")]
    end = nxt[0] if nxt else len(lines)
    return lines[h2[0] + 1:end]


def _pairs(readme):
    sec = [ln for ln in _readme_section(readme) if ln.strip()]
    assert len(sec) == 2, f"в разделе «{SEC_TITLE}» непустых строк {len(sec)}, ожидалось 2: {sec}"
    assert sec[0].startswith("- **Пара 1:** "), f"первая строка: {sec[0]!r}"
    assert sec[1].startswith("- **Пара 2:** "), f"вторая строка: {sec[1]!r}"
    p1 = sec[0][len("- **Пара 1:** "):].split("; ")
    p2 = sec[1][len("- **Пара 2:** "):].split("; ")
    return p1, p2


def _cfg_nb(key):
    cfg = LESSONS[key]
    return cfg, _nb(REV_NB, cfg["nb"])


def _readme_text(key, rev=None):
    return _blob(rev or REV_README[key], LESSONS[key]["readme"])


# ---------------------------------------------------------------- INV-1
@pytest.mark.parametrize("key", list(LESSONS))
def test_inv_1_exactly_one_break_cell(key):
    cfg, nb = _cfg_nb(key)
    marks = [i for i, c in enumerate(nb["cells"]) if _has_break(c)]
    assert len(marks) == 1, f"{key}: ячеек с id «{BREAK_ID}» = {len(marks)}, ожидалась 1 (REV={REV_NB})"
    assert nb["cells"][marks[0]]["cell_type"] == "markdown", f"{key}: ячейка разреза не markdown"


@pytest.mark.parametrize("key", list(LESSONS))
def test_inv_1_next_cell_is_markdown_header(key):
    cfg, nb = _cfg_nb(key)
    i = next(i for i, c in enumerate(nb["cells"]) if _has_break(c))
    assert i + 1 < len(nb["cells"]), f"{key}: ячейка разреза последняя"
    nxt = nb["cells"][i + 1]
    assert nxt["cell_type"] == "markdown", f"{key}: следующая ячейка — {nxt['cell_type']}"
    first = _src(nxt).split("\n", 1)[0]
    assert re.fullmatch(cfg["head_re"], first), f"{key}: первая строка следующей ячейки {first!r} не по шаблону {cfg['head_re']!r}"
    derived = LINK_RE.sub(r"\1", first.lstrip("#").strip())
    assert derived == cfg["x"], f"{key}: заголовок без «#» и ссылки — {derived!r}, ожидался {cfg['x']!r}"


@pytest.mark.parametrize("key", list(LESSONS))
def test_inv_1_source_matches_template(key):
    cfg, nb = _cfg_nb(key)
    cell = next(c for c in nb["cells"] if _has_break(c))
    expected = TEMPLATE.format(x=cfg["x"])
    assert _src(cell) == expected, f"{key}: source ячейки разреза:\n{_src(cell)!r}\nожидалось:\n{expected!r}"


@pytest.mark.parametrize("key", list(LESSONS))
def test_inv_1_cell_ids_follow_nbformat_minor(key):
    cfg, nb = _cfg_nb(key)
    cell = next(c for c in nb["cells"] if _has_break(c))
    assert cell["metadata"].get("id") == BREAK_ID, f"{key}: metadata.id = {cell['metadata'].get('id')!r}"
    if nb["nbformat_minor"] >= 5:
        assert cell.get("id") == BREAK_ID, f"{key}: nbformat_minor={nb['nbformat_minor']}, верхнее поле id = {cell.get('id')!r}"
    else:
        assert "id" not in cell, f"{key}: nbformat_minor={nb['nbformat_minor']}, верхнего поля id быть не должно"
    assert set(cell) <= {"cell_type", "id", "metadata", "source"}, f"{key}: лишние поля ячейки {sorted(cell)}"


def _other_notebooks():
    """Glob «**/*.ipynb» по дереву REV_NB, кроме .venv*, site_build/, site_out/ и четырёх занятий задачи."""
    out = []
    for p in _git("ls-tree", "-r", "--name-only", REV_NB).splitlines():
        parts = PurePosixPath(p).parts
        if not p.endswith(".ipynb") or p in NB_PATHS:
            continue
        if any(part.startswith(".venv") or part in ("site_build", "site_out") for part in parts):
            continue
        out.append(p)
    return out


def test_inv_1_no_break_cell_in_other_notebooks():
    paths = _other_notebooks()
    assert paths, "не найдено ни одного другого ноутбука (проверка была бы пустой)"
    bad = [p for p in paths if any(_has_break(c) for c in _nb(REV_NB, p)["cells"])]
    assert not bad, f"ячейка разреза в прочих ноутбуках: {bad}"


@pytest.mark.parametrize("key", list(LESSONS))
def test_inv_1_existing_cells_unchanged_vs_base(key):
    """Регрессия: без ячейки разреза ноутбук побайтно равен BASE (source, outputs, execution_count, metadata)."""
    cfg = LESSONS[key]
    base_raw = _bytes(BASE, cfg["nb"])
    base = json.loads(base_raw.decode("utf-8"))
    rev = _nb(REV_NB, cfg["nb"])
    rest = dict(rev)
    rest["cells"] = [c for c in rev["cells"] if not _has_break(c)]
    assert len(rev["cells"]) == len(base["cells"]) + 1, f"{key}: число ячеек {len(base['cells'])} → {len(rev['cells'])}"
    assert rest["cells"] == base["cells"], f"{key}: существующие ячейки отличаются от BASE"
    assert {k: v for k, v in rest.items() if k != "cells"} == {k: v for k, v in base.items() if k != "cells"}, \
        f"{key}: метаданные ноутбука отличаются от BASE"
    for ind in (1, 2):
        if (json.dumps(base, indent=ind, ensure_ascii=False) + "\n").encode("utf-8") == base_raw:
            break
    else:
        pytest.fail(f"{key}: сериализация BASE не воспроизводится (нет вывода побайтно)")
    assert (json.dumps(rest, indent=ind, ensure_ascii=False) + "\n").encode("utf-8") == base_raw, \
        f"{key}: файл без ячейки разреза не побайтно равен BASE"


# ---------------------------------------------------------------- INV-2
@pytest.mark.parametrize("key", list(LESSONS))
def test_inv_2_section_right_after_goals(key):
    lines = _readme_text(key).split("\n")
    goals = lines.index("## Цели занятия")
    h2_after = [k for k in range(goals + 1, len(lines)) if lines[k].startswith("## ")]
    assert h2_after and lines[h2_after[0]] == SEC_TITLE, f"{key}: после «## Цели занятия» следующий H2 — {lines[h2_after[0]] if h2_after else None!r}"
    assert _readme_section(_readme_text(key)) is not None


@pytest.mark.parametrize("key", list(LESSONS))
def test_inv_2_exactly_two_pair_lines(key):
    p1, p2 = _pairs(_readme_text(key))
    assert p1 and p2, f"{key}: пустая пара: пара1={len(p1)}, пара2={len(p2)}"


@pytest.mark.parametrize("key", list(LESSONS))
def test_inv_2_headings_match_spec_list(key):
    """Жёсткая фиксация: H, собранный по всем строкам markdown-ячеек REV_NB, равен списку из спеки."""
    cfg, nb = _cfg_nb(key)
    H = _headings(nb, cfg["levels"], cfg["drop"])
    spec = SPEC_PAIRS[key][0] + SPEC_PAIRS[key][1]
    assert H == spec, f"{key}: H ≠ список спеки\nH:    {H}\nспека: {spec}"


@pytest.mark.parametrize("key", list(LESSONS))
def test_inv_2_pairs_concatenate_to_notebook_headings(key):
    cfg, nb = _cfg_nb(key)
    p1, p2 = _pairs(_readme_text(key))
    H = _headings(nb, cfg["levels"], cfg["drop"])
    assert p1 + p2 == H, f"{key}: пары ≠ H (REV_NB={REV_NB}, REV_README={REV_README[key]})\nпары: {p1 + p2}\nH: {H}"


@pytest.mark.parametrize("key", list(LESSONS))
def test_inv_2_pairs_split_matches_spec(key):
    p1, p2 = _pairs(_readme_text(key))
    assert (p1, p2) == SPEC_PAIRS[key], f"{key}: разбиение на пары ≠ спеке\nпара 1: {p1}\nпара 2: {p2}"


@pytest.mark.parametrize("key", list(LESSONS))
def test_inv_2_pair2_starts_with_x(key):
    cfg = LESSONS[key]
    p1, p2 = _pairs(_readme_text(key))
    assert p2[0] == cfg["x"], f"{key}: первый заголовок пары 2 = {p2[0]!r}, ожидался {cfg['x']!r}"


@pytest.mark.parametrize("key", list(LESSONS))
def test_inv_2_selfcheck_first_line_rule_would_miss_sections(key):
    """Самопроверка детектирующей силы: старое правило (первая строка ячейки) расходится с H на 12 и П4
    (именно на этих занятиях круг 1 пропустил разделы); на 05 и П3 расхождения нет."""
    cfg, nb = _cfg_nb(key)
    H = _headings(nb, cfg["levels"], cfg["drop"])
    old = _headings_first_line_only(nb, cfg["levels"], cfg["drop"])
    if key in ("12", "П4"):
        assert old != H and len(H) > len(old), f"{key}: правило первой строки не пропускает разделы — тест не различает редакции"
    else:
        assert old == H, f"{key}: правило первой строки и H расходятся, хотя по спеке разделов вне первой строки нет"


@pytest.mark.parametrize("key", list(LESSONS))
def test_inv_2_readme_only_adds_section(key):
    """README отличается от BASE только добавленным разделом «## Две пары» (ни одна строка не удалена/изменена)."""
    base = _blob(BASE, LESSONS[key]["readme"]).split("\n")
    rev = _readme_text(key).split("\n")
    sm = difflib.SequenceMatcher(a=base, b=rev, autojunk=False)
    ops = [op for op in sm.get_opcodes() if op[0] != "equal"]
    assert all(op[0] == "insert" for op in ops), f"{key}: не только вставки: {ops}"
    added = [ln for op in ops for ln in rev[op[3]:op[4]]]
    nonempty = [ln for ln in added if ln.strip()]
    assert nonempty and nonempty[0] == SEC_TITLE, f"{key}: первая непустая добавленная строка {nonempty[:1]} ≠ «{SEC_TITLE}»"
    assert all(ln == "" or ln == SEC_TITLE or ln.startswith("- **Пара ") for ln in added), \
        f"{key}: в добавленном блоке лишние строки: {[ln for ln in added if not (ln == '' or ln == SEC_TITLE or ln.startswith('- **Пара '))]}"


@pytest.mark.parametrize("key", list(LESSONS))
def test_inv_2_passport_line_unchanged(key):
    def passport(text, label):
        lines = [ln for ln in text.split("\n") if ln.startswith("> **Курс:**")]
        assert len(lines) == 1, f"{key}: паспорт в {label}: строк {len(lines)}"
        return lines[0]
    p_base = passport(_blob(BASE, LESSONS[key]["readme"]), "BASE")
    p_rev = passport(_readme_text(key), f"REV_README={REV_README[key]}")
    assert p_base == p_rev, f"{key}: паспорт изменён\nBASE: {p_base}\nREV:  {p_rev}"
    assert "**Время:** 3 ч" in p_rev, f"{key}: в паспорте нет «**Время:** 3 ч»"


def test_inv_2_hours_canon_unchanged():
    assert _bytes(BASE, CANON) == _bytes(REV_ALL, CANON), "tests/hours_canon.py изменён относительно BASE"


# ---------------------------------------------------------------- границы коммита (спека «Границы»)
def test_bnd_1_task_files_within_whitelist():
    extra = TASK_FILES - WHITELIST
    assert not extra, f"файлы вне белого списка B15a: {sorted(extra)}"


def test_bnd_2_only_four_notebooks_and_readmes_changed():
    nbs = {f for f in TASK_FILES if f.endswith(".ipynb")}
    rds = {f for f in TASK_FILES if f.startswith(C1 + "/") and f.endswith("README.md")}
    assert nbs == set(NB_PATHS), f"ноутбуки задачи: {sorted(nbs)}"
    assert rds == set(README_PATHS), f"README задачи: {sorted(rds)}"


def test_bnd_3_forbidden_paths_untouched():
    bad = sorted(f for f in TASK_FILES if any(f.startswith(p) for p in FORBIDDEN_PREFIXES) or "/data/" in f)
    assert not bad, f"запрещённые файлы задачи: {bad}"


def test_bnd_4_no_fast_cells_in_b15a():
    """B15a не добавляет FAST (это B15b/B15c): в четырёх ноутбуках нет ячеек b15-fast*."""
    for p in NB_PATHS:
        cells = _nb(REV_NB, p)["cells"]
        ids = [c.get("metadata", {}).get("id") for c in cells] + [c.get("id") for c in cells]
        bad = [i for i in ids if isinstance(i, str) and i.startswith("b15-fast")]
        assert not bad, f"{p}: ячейки FAST в B15a: {bad}"


def test_bnd_5_adr_0019_exists():
    assert _exists(REV_ALL, ADR), f"{ADR} нет на REV_ALL={REV_ALL}"
