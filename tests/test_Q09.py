"""Тесты Q09: точки разреза на две пары в 02 и П7, единый текст ячейки b15-session-break
(specs/Q09.md, INV-1…INV-7; INV-6 — в редакции «Ревизия 1»: доля без встроенных base64-картинок).

Конвенции tests/README.md (регрессионные тесты задачи Qxx):
- объекты задачи — коммиты с темой, начинающейся с «Q09:»; BASE = родитель первого из них (a1eb61e^);
- REV = последний коммит «Q09:», меняющий *.ipynb; env Q09_REV переопределяет REV (Q09_REV=a1eb61e^ — состояние
  до задачи; INV-1, INV-2, INV-3, INV-6 на нём обязаны падать);
- файлы читаются через git show REV:…, ноутбуки — через json; сети нет; медленных тестов нет;
- детекторы (`*_detector_*`) прогоняют те же предикаты на BASE независимо от Q09_REV и обязаны находить нарушения;
- INV-4 (регрессия) на BASE проходит по построению: BASE — состояние «до задачи», разреза и правок в нём нет;
- INV-7: сравнение множества падающих тестов suite с BASE этим файлом не делается (нужен отдельный полный прогон
  на BASE, см. отчёт тестера); здесь проверяется только сборка сайта;
- сверх спеки — только предупреждения (warnings), на результат не влияют.
"""
import ast
import difflib
import functools
import json
import os
import re
import subprocess
import sys
import warnings
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
C1 = "1. Дизайн и анализ экспериментов"
TASK = "Q09:"
BREAK = "b15-session-break"
SEC = "## Две пары"
ADR = "docs/decisions/0019-b15-sessions-fast.md"
ADR_HEAD = "## Решение (Q09)"
B64 = re.compile(r"""data:[^)\s"']*;base64,[A-Za-z0-9+/=]+""")
LINK_RE = re.compile(r"\[([^\]]*)\]\([^)]*\)")
ROW_RE = re.compile(r"^\|\s*(\d)\.\s[^|]*\|\s*(\d+)\s*мин\s*\|", re.M)

# X: заголовок, с которого начинается пара 2 (без «#» и без ссылки); шесть занятий
X = {
    "02": "Непараметрические тесты",
    "П7": "5. SRM и поломка",
    "05": "CUPED",
    "12": "Сценарий: готовые группы",
    "П3": "6. Вторая волна: магазины выбрал бизнес",
    "П4": "5. Прогон логов по дням",
}
# соседние ячейки (id) для 02 и П7 по таблице спеки: (предыдущая, следующая)
NEIGHBOURS = {"02": ("iGIwYXzdEJtL", "--ELfN5-UO55"), "П7": ("cell-028", "cell-029")}
TEMPLATE = (
    "## Конец первой пары\n"
    "\n"
    "Вторая пара начинается с раздела «{X}». Состав пар — в README занятия, раздел «Две пары».\n"
    "\n"
    "Чтобы продолжить в новой сессии (Colab сбрасывает среду между сессиями), сначала выполните все ячейки выше: выделите эту ячейку и выберите\n"
    "в Colab «Runtime → Run before» (в русском интерфейсе — меню «Среда выполнения»), в JupyterLab «Run → Run All Above Selected Cell», в VS Code «Execute Above Cells».\n"
    "Если выше есть ячейки «Решение», они тоже выполнятся и заменят ваши функции эталонными."
)
# пары README 02 и П7 из спеки (строки «- **Пара 1:** …» и «- **Пара 2:** …» без префикса)
SPEC_PAIRS = {
    "02": (
        "Идеальное тестирование; Пайплайн тестирования гипотез; Виды тестов; Цель тестирования; "
        "Направленность альтернативной гипотезы; Стратегия проведения; Формализация A/B тестирования; "
        "Типы метрик; Матрица ошибок (Confusion matrix), ошибки 1 и 2 рода; MDE & sample size calculation; "
        "Статистические критерии; Параметрические тесты",
        "Непараметрические тесты; Функция: сравнение двух групп по своему логу; Проверка корректности критерия; "
        "Основные проблемы тестов; Проблема подглядывания (peeking problem); Несоблюдение требований RCT; "
        "Итоги; Проверьте себя; Задание",
    ),
    "П7": (
        "Подготовка; 1. Грязные логи; 2. Гипотеза и роли метрик; 3. MDE и длительность; 4. A/A",
        "5. SRM и поломка; 6. Анализ с CUPED; 7. Спорный guardrail; 8. Письменное решение",
    ),
}
# H (INV-3, правило test_B15a): уровни заголовков и исключения
H_RULE = {
    "02": (("## ", "### ", "#### "), {"Код для демонстрации", "Объяснение", "Конец первой пары"}),
    "П7": (("## ",), {"Конец первой пары"}),
}
EXTRA_WHITELIST = {
    ADR, "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md", "specs/Q09.md", "tests/test_Q09.py", "tests/README.md",
    "reports/coder-Q09.md", "reports/tester-Q09.md", "reports/reviewer-Q09.md",
}


# ---------------------------------------------------------------- git и файлы на ревизиях
def _git_bytes(*args):
    r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT, capture_output=True,
                       stdin=subprocess.DEVNULL)
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")
    return r.stdout


def _git(*args):
    return _git_bytes(*args).decode("utf-8")


def _files_of(commit):
    return [f for f in _git("show", "--name-only", "--format=", commit).splitlines() if f]


TASK_COMMITS = [
    h for h, s in (ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H%x09%s", "HEAD").splitlines())
    if s.startswith(TASK)
]
NB_COMMITS = [c for c in TASK_COMMITS if any(f.endswith(".ipynb") for f in _files_of(c))]
assert TASK_COMMITS and NB_COMMITS, "нет коммитов «Q09:» с *.ipynb"
BASE = _git("rev-parse", TASK_COMMITS[0] + "^").strip()
REV = os.environ.get("Q09_REV") or NB_COMMITS[-1]


@functools.lru_cache(maxsize=None)
def _bytes(rev, rel):
    return _git_bytes("show", f"{rev}:{rel}")


@functools.lru_cache(maxsize=None)
def _text(rev, rel):
    return _bytes(rev, rel).decode("utf-8")


def _nb(rev, rel):
    """Ноутбук — свежий dict на каждый вызов (тесты его меняют)."""
    return json.loads(_text(rev, rel))


@functools.lru_cache(maxsize=None)
def _ipynb_paths(rev):
    out = _git_bytes("ls-tree", "-r", "-z", "--name-only", rev).decode("utf-8")
    paths = [p for p in out.split("\0") if p.endswith(".ipynb")]
    return tuple(p for p in paths
                 if not any(part.startswith(".venv") or part in ("site_build", "site_out") for part in Path(p).parts))


def _lesson_paths(rev, key):
    """Папка занятия — по префиксу «<key>. » в имени папки внутри «1. Дизайн…»."""
    return [p for p in _ipynb_paths(rev)
            if Path(p).parts[0] == C1 and len(Path(p).parts) > 2 and Path(p).parts[1].startswith(f"{key}. ")]


def _nb_path(rev, key):
    cands = _lesson_paths(rev, key)
    assert len(cands) == 1, f"ноутбук занятия {key} на {rev}: {cands}"
    return cands[0]


def _readme_path(rev, key):
    return Path(_nb_path(rev, key)).parent.joinpath("README.md").as_posix()


def _pairs_canon(rev):
    """PAIRS из tests/hours_canon.py на ревизии (ast, без импорта рабочего дерева)."""
    for node in ast.parse(_text(rev, "tests/hours_canon.py")).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "PAIRS" for t in node.targets):
            return ast.literal_eval(node.value)
    raise AssertionError("PAIRS не найден в tests/hours_canon.py")


# ---------------------------------------------------------------- разбор ячеек
def _j(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _src(cell):
    return _j(cell.get("source", ""))


def _has_break(cell):
    return cell.get("metadata", {}).get("id") == BREAK or cell.get("id") == BREAK


def _cell_id(cell):
    return cell.get("id") or cell.get("metadata", {}).get("id")


def _dumps(obj, k):
    return json.dumps(obj, indent=k, ensure_ascii=False) + "\n"


def _h_titles(nb, levels, drop):
    """H (правило test_B15a): ВСЕ строки source markdown-ячеек с префиксом уровня, в порядке ячеек и строк;
    code-ячейки не сканируются; [t](url) → t; strip(); исключения drop — по заголовку после очистки."""
    out = []
    for c in nb["cells"]:
        if c.get("cell_type") != "markdown":
            continue
        for ln in _src(c).split("\n"):
            for p in levels:
                if ln.startswith(p):
                    title = LINK_RE.sub(r"\1", ln[len(p):]).strip()
                    if title not in drop:
                        out.append(title)
                    break
    return out


# ---------------------------------------------------------------- INV-1 (структурный)
def _inv1_errors(rev, key):
    nb = _nb(rev, _nb_path(rev, key))
    cells = nb["cells"]
    found = [i for i, c in enumerate(cells) if _has_break(c)]
    if len(found) != 1:
        return [f"ячеек с маркером {BREAK}: {len(found)}, ожидалась 1"]
    i = found[0]
    c = cells[i]
    minor = nb.get("nbformat_minor")
    errs = []
    if c.get("cell_type") != "markdown":
        errs.append(f"тип ячейки разреза: {c.get('cell_type')}")
    if set(c) - {"cell_type", "id", "metadata", "source"}:
        errs.append(f"лишние ключи: {sorted(set(c) - {'cell_type', 'id', 'metadata', 'source'})}")
    if c.get("metadata", {}).get("id") != BREAK:
        errs.append(f"metadata: {c.get('metadata')}")
    has_top = "id" in c
    if has_top != (minor >= 5):
        errs.append(f"верхний id есть={has_top}, nbformat_minor={minor} (ожидалось: есть ⇔ minor ≥ 5)")
    if has_top and c["id"] != BREAK:
        errs.append(f"верхний id = {c['id']!r}")
    if key in NEIGHBOURS:
        prev_id, next_id = NEIGHBOURS[key]
        if i == 0 or _cell_id(cells[i - 1]) != prev_id:
            errs.append(f"предыдущая ячейка id={_cell_id(cells[i - 1]) if i else None!r}, ожидалась {prev_id!r}")
        if i + 1 >= len(cells) or _cell_id(cells[i + 1]) != next_id:
            errs.append(f"следующая ячейка id={_cell_id(cells[i + 1]) if i + 1 < len(cells) else None!r}, "
                        f"ожидалась {next_id!r}")
    if i + 1 >= len(cells):
        return errs + ["после ячейки разреза нет ячеек"]
    nxt = cells[i + 1]
    if nxt.get("cell_type") != "markdown":
        errs.append(f"ячейка после разреза — {nxt.get('cell_type')}, ожидалась markdown")
    first = _src(nxt).split("\n", 1)[0]
    title = LINK_RE.sub(r"\1", re.sub(r"^#+\s*", "", first)).strip()
    if title != X[key]:
        errs.append(f"первая строка после разреза → {title!r}, ожидалось {X[key]!r}")
    return errs


def _other_break_notebooks(rev):
    six = {_nb_path(rev, k) for k in X}
    out = {}
    for p in _ipynb_paths(rev):
        if p in six:
            continue
        n = sum(_has_break(c) for c in _nb(rev, p)["cells"])
        if n:
            out[p] = n
    return out


@pytest.mark.parametrize("key", list(X))
def test_inv_1_break_cell_in_place(key):
    errs = _inv1_errors(REV, key)
    assert errs == [], f"{key} на {REV}: {errs}"


def test_inv_1_two_pair_set_from_hours_canon_at_rev():
    two = {k for k, v in _pairs_canon(REV).items() if v == 2}
    assert two == set(X), f"PAIRS==2 на {REV}: {sorted(two)}, ожидалось {sorted(X)}"


def test_inv_1_no_break_cell_elsewhere():
    extra = _other_break_notebooks(REV)
    assert extra == {}, f"ячейки разреза вне шести занятий на {REV}: {extra}"


def test_inv_1_detector_base_02_and_p7_have_no_break_cell():
    # детектор: на BASE разреза в 02 и П7 нет — предикат обязан это видеть
    assert _inv1_errors(BASE, "02"), "детектор не нашёл отсутствие разреза в 02 на BASE"
    assert _inv1_errors(BASE, "П7"), "детектор не нашёл отсутствие разреза в П7 на BASE"


# ---------------------------------------------------------------- INV-2 (контентный)
def _inv2_errors(rev, key):
    found = [c for c in _nb(rev, _nb_path(rev, key))["cells"] if _has_break(c)]
    if len(found) != 1:
        return [f"ячеек с маркером {BREAK}: {len(found)}"]
    s = _src(found[0])
    errs = []
    if s != TEMPLATE.format(X=X[key]):
        errs.append("source не равен шаблону с подстановкой X")
    if "выделите эту ячейку" not in s:
        errs.append("нет подстроки «выделите эту ячейку»")
    if "Выполнить предшествующие" in s:
        errs.append("есть устаревшая подстрока «Выполнить предшествующие»")
    return errs


@pytest.mark.parametrize("key", list(X))
def test_inv_2_source_matches_template(key):
    errs = _inv2_errors(REV, key)
    assert errs == [], f"{key} на {REV}: {errs}"


def test_inv_2_six_texts_equal_after_x_substitution():
    norm = {}
    for key in X:
        found = [c for c in _nb(REV, _nb_path(REV, key))["cells"] if _has_break(c)]
        assert len(found) == 1, f"{key}: ячеек разреза {len(found)}"
        norm[key] = _src(found[0]).replace(X[key], "{X}")
    assert len(set(norm.values())) == 1, {k: v[:80] for k, v in norm.items()}


def test_inv_2_detector_base_05_12_p3_p4_template_fails():
    # на BASE в 05/12/П3/П4 старый шаблон B15a: нет «выделите эту ячейку» и есть «Выполнить предшествующие»
    for key in ("05", "12", "П3", "П4"):
        assert _inv2_errors(BASE, key), f"детектор не сработал на BASE для {key}"


# ---------------------------------------------------------------- INV-3 (README, структурный)
def _readme_errs(rev, key):
    text = _text(rev, _readme_path(rev, key))
    lines = text.split("\n")
    goals = [k for k, ln in enumerate(lines) if ln == "## Цели занятия"]
    if len(goals) != 1:
        return [f"«## Цели занятия» встречается {len(goals)} раз"]
    h2 = [k for k in range(goals[0] + 1, len(lines)) if lines[k].startswith("## ")]
    if not h2 or lines[h2[0]] != SEC:
        return [f"следующий ## после «## Цели занятия»: {lines[h2[0]] if h2 else None!r}, ожидалось {SEC!r}"]
    nxt = [k for k in range(h2[0] + 1, len(lines)) if lines[k].startswith("## ")]
    body = lines[h2[0] + 1: nxt[0] if nxt else len(lines)]
    sec = [ln for ln in body if ln.strip()]
    errs = []
    if len(sec) != 2:
        return [f"непустых строк в «{SEC}»: {len(sec)}, ожидалось 2: {sec}"]
    if not sec[0].startswith("- **Пара 1:** "):
        errs.append(f"первая строка: {sec[0][:40]!r}")
    if not sec[1].startswith("- **Пара 2:** "):
        errs.append(f"вторая строка: {sec[1][:40]!r}")
    if errs:
        return errs
    p1 = sec[0][len("- **Пара 1:** "):].split("; ")
    p2 = sec[1][len("- **Пара 2:** "):].split("; ")
    want1, want2 = (s.split("; ") for s in SPEC_PAIRS[key])
    if p1 != want1:
        errs.append(f"пара 1 не совпадает со спекой: {p1}")
    if p2 != want2:
        errs.append(f"пара 2 не совпадает со спекой: {p2}")
    levels, drop = H_RULE[key]
    H = _h_titles(_nb(rev, _nb_path(rev, key)), levels, drop)
    if p1 + p2 != H:
        errs.append(f"пара 1 + пара 2 != H: лишние в README {[t for t in p1 + p2 if t not in H]}, "
                    f"не в README {[t for t in H if t not in p1 + p2]}")
    if p2 and p2[0] != X[key]:
        errs.append(f"первый элемент пары 2 = {p2[0]!r}, ожидалось {X[key]!r}")
    return errs


@pytest.mark.parametrize("key", ["02", "П7"])
def test_inv_3_readme_pairs_section(key):
    errs = _readme_errs(REV, key)
    assert errs == [], f"{key} на {REV}: {errs}"


@pytest.mark.parametrize("key", ["02", "П7"])
def test_inv_3_detector_base_readme_fails(key):
    assert _readme_errs(BASE, key), f"детектор не сработал на README {key} на BASE"


# ---------------------------------------------------------------- INV-4 (регрессия)
@pytest.mark.parametrize("key", ["02", "П7"])
def test_inv_4_notebook_without_break_equals_base(key):
    rel_base = _nb_path(BASE, key)
    rel = _nb_path(REV, key)
    assert rel == rel_base, f"путь ноутбука {key} менялся: {rel_base} → {rel}"
    base_raw = _text(BASE, rel)
    base = json.loads(base_raw)
    rev = _nb(REV, rel)
    rev_wo = {**rev, "cells": [c for c in rev["cells"] if not _has_break(c)]}
    assert rev_wo == base, "REV без ячейки разреза не равен BASE как dict"
    ks = [k for k in (1, 2) if _dumps(rev_wo, k) == base_raw]
    assert ks, "json.dumps(indent=1|2) REV без разреза не воспроизводит байты BASE"


@pytest.mark.parametrize("key", ["05", "12", "П3", "П4"])
def test_inv_4_notebook_with_source_swapped_equals_base(key):
    rel = _nb_path(REV, key)
    assert rel == _nb_path(BASE, key)
    base_raw = _text(BASE, rel)
    base = json.loads(base_raw)
    rev = _nb(REV, rel)
    bi = [i for i, c in enumerate(base["cells"]) if _has_break(c)]
    ri = [i for i, c in enumerate(rev["cells"]) if _has_break(c)]
    assert len(bi) == 1 and len(ri) == 1, f"разрезов: BASE {len(bi)}, REV {len(ri)}"
    rev["cells"][ri[0]]["source"] = base["cells"][bi[0]]["source"]
    ks = [k for k in (1, 2) if _dumps(rev, k) == base_raw]
    assert ks, "REV с source разреза из BASE не побайтно равен BASE"


@pytest.mark.parametrize("key", ["02", "П7"])
def test_inv_4_readme_only_inserts(key):
    rel = _readme_path(REV, key)
    base = _text(BASE, rel).split("\n")
    rev = _text(REV, rel).split("\n")
    bad = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, base, rev, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        if tag != "insert":
            bad.append((tag, base[i1:i2], rev[j1:j2]))
            continue
        bad += [("insert", ln) for ln in rev[j1:j2] if not (ln == "" or ln == SEC or ln.startswith("- **Пара "))]
    assert not bad, bad


@pytest.mark.parametrize("key", ["05", "12", "П3", "П4"])
def test_inv_4_readme_untouched_bytes(key):
    assert _bytes(REV, _readme_path(REV, key)) == _bytes(BASE, _readme_path(BASE, key))


def test_inv_4_hours_canon_untouched_bytes():
    assert _bytes(REV, "tests/hours_canon.py") == _bytes(BASE, "tests/hours_canon.py")


# ---------------------------------------------------------------- INV-5 (структурный, границы коммитов)
def test_inv_5_files_within_whitelist():
    union = set().union(*(_files_of(c) for c in TASK_COMMITS))
    allowed = EXTRA_WHITELIST | {_readme_path(REV, "02"), _readme_path(REV, "П7")} | {_nb_path(REV, k) for k in X}
    extra = sorted(union - allowed)
    assert not extra, f"файлы вне белого списка Q09: {extra}"


def test_inv_5_notebooks_exactly_six():
    union = set().union(*(_files_of(c) for c in TASK_COMMITS))
    nbs = {f for f in union if f.endswith(".ipynb")}
    assert nbs == {_nb_path(REV, k) for k in X}, sorted(nbs)


# ---------------------------------------------------------------- INV-6 (баланс, ревизия 1)
def _share02(rev):
    """Доля 02: символы source (markdown + code) до разреза / все, после удаления base64-картинок."""
    nb = _nb(rev, _nb_path(rev, "02"))
    cells = nb["cells"]
    found = [i for i, c in enumerate(cells) if _has_break(c)]
    assert len(found) == 1, f"в 02 на {rev} ячеек с маркером {BREAK}: {len(found)} — доля не считается"
    i = found[0]

    def n(c):
        return len(B64.sub("", _src(c))) if c.get("cell_type") in ("markdown", "code") else 0

    pre = sum(n(c) for c in cells[:i])
    tot = sum(n(c) for c in cells)
    return pre / tot, pre, tot


def _adr_section(rev):
    lines = _text(rev, ADR).split("\n")
    start = [k for k, ln in enumerate(lines) if ln.startswith(ADR_HEAD)]
    assert len(start) == 1, f"раздел «{ADR_HEAD}» в ADR встречается {len(start)} раз"
    end = next((k for k in range(start[0] + 1, len(lines)) if lines[k].startswith("## ")), len(lines))
    return "\n".join(lines[start[0]:end])


def test_inv_6_share_marker_unique_and_in_range():
    share, pre, tot = _share02(REV)
    assert 0.40 <= share <= 0.60, f"доля пары 1 в 02 = {share:.4f} ({pre}/{tot}), вне [0.40; 0.60]"


def test_inv_6_share_matches_adr():
    share, pre, tot = _share02(REV)
    sec = _adr_section(REV)
    assert "без встроенных base64-картинок" in sec, "в ADR нет пометки «без встроенных base64-картинок»"
    m = re.search(r"доля source пары 1[^\n]*?\*\*(0\.\d+)\*\*", sec)
    assert m, "в ADR «Решение (Q09)» не найдено число доли пары 1 (**0.xxx**)"
    assert abs(float(m.group(1)) - share) <= 0.01, f"ADR: {m.group(1)}, тест: {share:.4f} ({pre}/{tot})"


def test_inv_6_p7_block_minutes_85_95_in_adr():
    nb = _nb(REV, _nb_path(REV, "П7"))
    c0 = [c for c in nb["cells"] if _cell_id(c) == "cell-000"]
    assert len(c0) == 1, "в П7 нет cell-000"
    blocks = {int(a): int(b) for a, b in ROW_RE.findall(_src(c0[0]))}
    assert sorted(blocks) == list(range(1, 9)), f"блоки таблицы cell-000: {sorted(blocks)}"
    s1 = sum(blocks[k] for k in range(1, 5))
    s2 = sum(blocks[k] for k in range(5, 9))
    assert s1 == 85 and s2 == 95, f"блоки 1–4 = {s1}, 5–8 = {s2}"
    sec = _adr_section(REV)
    assert "85 мин" in sec and "95 мин" in sec, "в ADR нет 85 мин / 95 мин"


def test_inv_6_detector_base_02_marker_missing_fails():
    with pytest.raises(AssertionError, match="ячеек с маркером"):
        _share02(BASE)


def test_inv_6_info_adr_base64_figure_vs_spec_regex():
    # сверх спеки, только информационно: никогда не падает; сравнивает число base64-символов из ADR (кодер)
    # с регуляркой спеки. Если на ревизии нет ячейки разреза или раздела ADR — молча пропускает (там падают INV-6).
    try:
        nb = _nb(REV, _nb_path(REV, "02"))
        sec = _adr_section(REV)
    except AssertionError:
        return
    b64 = sum(len(_src(c)) - len(B64.sub("", _src(c))) for c in nb["cells"] if c.get("cell_type") in ("markdown", "code"))
    m = re.search(r"([\d ]+) из ([\d ]+) символов", sec)
    if m is None or int(m.group(1).replace(" ", "")) != b64:
        shown = m.group(1).strip() if m else "не указаны"
        warnings.warn(f"INFO: в ADR base64-символы {shown}, по регулярке спеки {b64}; доля 0.565 от этого не меняется")


# ---------------------------------------------------------------- INV-7 (исполняемость)
def test_inv_7_site_build_exit_zero():
    r = subprocess.run([sys.executable, "site/build_site.py"], cwd=ROOT, capture_output=True, text=True,
                       timeout=900, stdin=subprocess.DEVNULL)
    assert r.returncode == 0, r.stderr[-2000:]
