"""ENV-15: отступы вложенных списков в markdown-ячейках.

Задача: пункты списка, вложенные по замыслу автора, стояли с отступом меньше W родителя (W — отступ
содержимого пункта по CommonMark: отступ маркера + длина маркера + пробелы после него). Такой пункт
выходит из родителя, и список «ломается» на два соседних. Правка — детерминированное правило
(описание и лог: reports/coder-ENV-15.md):

  R1  пункт списка — строка `^( *)([-*+]|\\d{1,9}[.)])[ \\t]+\\S` (или пустой пункт); W — как в CommonMark;
  R2  родитель по замыслу — ближайший предыдущий пункт с МЕНЬШИМ отступом; поиск не пересекает блок
      верхнего уровня (непустая строка с отступом 0, не пункт: абзац, заголовок, `$$`, html, fence);
      строка без отступа сразу за текстом пункта — ленивое продолжение, остаётся в пункте;
  R3  дефект: отступ пункта < W родителя; исправление — отступ := W родителя (каскад сверху вниз).
      Fenced-код, `$$…$$`, html-блоки и содержимое строк не трогаются.

Инварианты:
  INV-1  ни в одной markdown-ячейке 24 ноутбуков нет сломанного вложенного пункта (R3).
  INV-2  детектор ловит дефект: в копии ячейки пункту возвращают отступ 2 (как до правки) — дефект найден.
  INV-3  правка ENV-15 затронула ровно 4 markdown-ячейки (44 строки) в лекциях 01, 13, 16 и ничего
         сверх: metadata, outputs, id, code-ячейки не менялись, в затронутых `source` изменились
         только ведущие пробелы этих строк. Проверяется на самой правке — база (родитель коммита
         «ENV-15:») ↔ коммит правки; пока правка не закоммичена — дерево. Сравнивать с текущим деревом
         по всем ячейкам нельзя: с 2026-12-11 ноутбуки правили другие задачи (ENV-08a-fix3, ENV-40,
         ENV-42a, ENV-46, ENV-58b, …) — их охраняют свои тесты и слои `tests/test_AI_core_untouched.py`.
         На текущем дереве проверяется то, что принадлежит ENV-15: в этих четырёх ячейках с тех пор
         изменились только ведущие пробелы (те же 44 строки).
"""
import json
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
COURSE = ROOT / "1. Дизайн и анализ экспериментов"

# Правка ENV-15 (фактически изменённые markdown-ячейки):
# {занятие: {индекс ячейки: (первая исправленная строка, её отступ до правки)}}.
TOUCHED = {"01": {51: (25, 2), 63: (14, 2)}, "13": {7: (4, 2)}, "16": {5: (7, 4)}}
TOUCHED_LINES = 44


def notebooks():
    """[(номер занятия, путь)] — лекция и/или семинар каждой папки занятия, как в манифесте сайта."""
    out = []
    for d in sorted(COURSE.iterdir()):
        if d.is_dir():
            for name in ("lecture.ipynb", "practice.ipynb"):
                if (d / name).is_file():
                    out.append((d.name.split(".")[0], d / name))
    return out


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- правило (та же логика, что в сценарии правки)

FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
THEMATIC = re.compile(r"^ {0,3}([-*_])(?: {0,3}\1){2,} {0,3}$")
LIST_ITEM = re.compile(r"^( *)([-*+]|\d{1,9}[.)])([ \t]+)\S")
EMPTY_ITEM = re.compile(r"^ *([-*+]|\d{1,9}[.)])[ \t]*$")
ATX = re.compile(r"^ {0,3}#{1,6}(?:\s|$)")
SETEXT = re.compile(r"^ {0,3}(?:=+|-+)\s*$")
HTML_1 = re.compile(r"^ {0,3}<(?:script|pre|style|textarea)(?:[ \t>]|$)", re.I)
HTML_2_5 = re.compile(r"^ {0,3}(?:<!--|\?|<![A-Za-z]|<!\[CDATA\[)", re.I)
BLOCK_TAG = ("address|article|aside|base|basefont|blockquote|body|caption|center|col|colgroup|dd|"
             "details|dialog|dir|div|dl|dt|fieldset|figcaption|figure|footer|form|frame|frameset|h1|h2|h3|"
             "h4|h5|h6|head|header|hr|html|iframe|legend|li|link|main|menu|menuitem|nav|noframes|ol|"
             "optgroup|option|p|param|search|section|summary|table|tbody|td|tfoot|th|thead|title|tr|"
             "track|ul")
HTML_6 = re.compile(r"^ {0,3}</?(?:" + BLOCK_TAG + r")(?:[ \t/>]|$)", re.I)
HTML_7 = re.compile(r"^ {0,3}</?[A-Za-z][A-Za-z0-9-]*(?:[ \t/>]|$)")
TAG_NAME = re.compile(r"</?([A-Za-z][A-Za-z0-9-]*)")


def indent_of(line):
    """Отступ в колонках: пробел = 1, таб = до ближайшей кратности 4."""
    n = 0
    for ch in line:
        if ch == " ":
            n += 1
        elif ch == "\t":
            n += 4 - n % 4
        else:
            break
    return n


def item_width(line, indent):
    """W — отступ содержимого пункта; None, если строка не пункт списка (или в отступе есть таб)."""
    if THEMATIC.match(line) or FENCE.match(line) or "\t" in line[: len(line) - len(line.lstrip())]:
        return None
    m = LIST_ITEM.match(line)
    if m is None:
        m2 = EMPTY_ITEM.match(line)
        if m2 is None:
            return None
        return indent + len(m2.group(1)) + 1
    marker, spaces = m.group(2), m.group(3)
    n = len(spaces.expandtabs(4))
    return indent + len(marker) + (1 if n >= 5 else n)


def html_block_type(line, next_blank):
    """Тип html-блока по CommonMark (условие начала) или None."""
    if HTML_1.match(line):
        return 1
    if HTML_2_5.match(line):
        return 2
    if HTML_6.match(line):
        return 6
    if HTML_7.match(line) and not next_blank:
        return 7
    return None


def broken_items(lines):
    """[(номер строки, отступ, требуемый отступ)] — пункты, выходящие из родителя по замыслу (R3)."""
    stack, out = [], []
    fence = None
    html_skip = 0
    math_skip = 0
    cont_prev = False
    k, n = 0, len(lines)
    while k < n:
        line = lines[k].rstrip("\r")
        stripped = line.strip()
        ind = indent_of(line)
        fm = FENCE.match(line)
        if fence is None and fm and not (fm.group(1)[0] == "`" and "`" in fm.group(2)):
            if ind == 0:
                stack = []
            fence = fm.group(1)
            cont_prev = False
            k += 1
            continue
        if fence is not None:
            if fm and fm.group(1)[0] == fence[0] and len(fm.group(1)) >= len(fence) and not fm.group(2).strip():
                fence = None
            cont_prev = False
            k += 1
            continue
        if html_skip:
            html_skip -= 1
            k += 1
            continue
        if math_skip:
            math_skip -= 1
            k += 1
            continue
        if not stripped:
            cont_prev = False
            k += 1
            continue
        if stripped.startswith("$$"):
            cont_prev = False
            close = k if "$$" in stripped[2:] else next((j for j in range(k + 1, n) if "$$" in lines[j]), None)
            if close is not None:
                if ind == 0:
                    stack = []
                math_skip = close - k
                k += 1
                continue
            # незакрытый `$$` — обычный абзац
        else:
            ht = html_block_type(line, k + 1 >= n or not lines[k + 1].strip())
            if ht is not None:
                if ind == 0:
                    stack = []
                if ht == 1:
                    tag = TAG_NAME.match(stripped).group(1).lower()
                    end = next((j for j in range(k, n) if re.search(r"</\s*" + tag + r"\s*>", lines[j], re.I)), n - 1)
                else:
                    end = next((j for j in range(k + 1, n) if not lines[j].strip()), n) - 1
                html_skip = end - k
                cont_prev = False
                k += 1
                continue
        w = item_width(line, ind)
        if w is not None:
            while stack and stack[-1]["indent"] >= ind:      # соседи — по исходному отступу
                stack.pop()
            parent = stack[-1] if stack else None
            new_ind = ind
            if parent is not None and ind < parent["w"]:      # R3: пункт выходит из родителя
                out.append((k, ind, parent["w"]))
                new_ind = parent["w"]                          # каскад: W исправленного считается по новому отступу
            stack.append({"indent": ind, "new": new_ind, "w": w - ind + new_ind})
            cont_prev = True
            k += 1
            continue
        if ind == 0:
            block_start = bool(ATX.match(line) or SETEXT.match(line) or stripped.startswith((">", "|")))
            if block_start or not (stack and cont_prev):
                stack = []
        cont_prev = True
        k += 1
    return out


def cell_lines(cell):
    return "".join(cell.get("source", [])).split("\n")


def markdown_cells(nb):
    return [c for c in nb["cells"] if c.get("cell_type") == "markdown"]


# ---------------------------------------------------------------- INV-1

def test_ENV15_no_broken_nested_list_items():
    books = notebooks()
    assert len(books) == 24, "в курсе 24 ноутбука (17 лекций + 7 семинаров), как в манифесте сайта"
    bad = []
    cells = 0
    for lid, path in books:
        for i, cell in enumerate(markdown_cells(load(path))):
            cells += 1
            bad += [f"{lid}/{path.name} cell {i}: стр.{ln} отступ {ind} < W={req}" for ln, ind, req in broken_items(cell_lines(cell))]
    assert cells > 1000, cells
    assert not bad, "\n".join(bad)


# ---------------------------------------------------------------- INV-2: детектор ловит дефект

@pytest.mark.parametrize("src, expected", [
    (["1. Пункт", "  * Ребёнок"], [(1, 2, 3)]),                 # родитель «N. » (W=3), ребёнок на 2 — дефект
    (["1. Пункт", "", "  * Ребёнок"], [(2, 2, 3)]),             # пустая строка не отменяет вложенность
    (["1. Пункт", "текст пункта", "  * Ребёнок"], [(2, 2, 3)]),  # ленивое продолжение абзаца — внутри пункта
    (["1.  Пункт:", "  * Ребёнок", "    * Внук"], [(1, 2, 4), (2, 4, 6)]),  # W=4 и каскад на внуков
    (["* Пункт", "  * Ребёнок"], []),                           # родитель «* » (W=2): ребёнок на 2 уже вложен
    (["1.  Пункт:", "    * Ребёнок"], []),                      # ребёнок на 4 при W=4 — вложен
    (["Абзац:", "  1. Пункт", "  * Ребёнок"], []),              # список верхнего уровня после абзаца — не вложенность
    (["Абзац:", "", "  1. Пункт"], []),                         # то же после пустой строки
    (["```", "1. Пункт", "  * Ребёнок", "```"], []),            # fenced-код не разбирается
    (["1. Пункт", "$$", "  * Ребёнок", "$$"], []),              # блок $$…$$ не разбирается
    (["1. Пункт", "\t* Ребёнок"], []),                          # таб в отступе — вне правила
    (["<details>", "<summary>Ответ</summary>", "1. Пункт", "  * Ребёнок", "", "</details>"], []),  # html-блок
])
def test_ENV15_detector_rule(src, expected):
    assert broken_items(src) == expected


def test_ENV15_detector_red_when_old_indent_restored():
    """В копии затронутой ячейки пункту возвращают отступ до правки (2 или 4) — детектор краснеет (INV-2)."""
    books = dict((lid, p) for lid, p in notebooks())
    seen = 0
    for lid, cells in TOUCHED.items():
        nb = load(books[lid])
        for idx, (first, old) in cells.items():
            lines = cell_lines(nb["cells"][idx])
            assert broken_items(lines) == []
            lead = len(lines[first]) - len(lines[first].lstrip(" "))
            assert lead > old, (lid, idx, first, lead, old)
            mutated = list(lines)
            mutated[first] = " " * old + lines[first].lstrip(" ")
            found = broken_items(mutated)
            assert found[0] == (first, old, lead), (lid, idx, found)       # сама строка + каскад на потомков
            assert all(ln >= first for ln, _, _ in found) and len(found) >= 1, (lid, idx, found)
            seen += 1
    assert seen == 4


# ---------------------------------------------------------------- INV-3: объём правки — ровно как в отчёте

def _git(*args):
    r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=str(ROOT),
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise RuntimeError(r.stderr)
    return r.stdout


def _env15_revisions():
    """(база, правка): база — ревизия до правки ENV-15 (родитель коммита «ENV-15:»), правка — сам коммит;
    пока правка не закоммичена — (HEAD, None): правкой считается дерево."""
    rows = _git("log", "--format=%H%x1f%s").splitlines()
    for row in rows:
        h, _, subj = row.partition("\x1f")
        if subj.startswith("ENV-15:"):
            return _git("rev-parse", h + "^").strip(), h
    return _git("rev-parse", "HEAD").strip(), None


def _indent_only_changes(c0, c1, where):
    """Число строк markdown-ячейки, в которых изменились только ведущие пробелы, и только в сторону роста;
    изменено что-либо ещё (metadata, id, число строк, текст строки, отступ уменьшился) — assert."""
    d0, d1 = dict(c0), dict(c1)
    s0, s1 = d0.pop("source", None), d1.pop("source", None)
    assert c0.get("cell_type") == "markdown" and c1.get("cell_type") == "markdown", f"{where}: не markdown-ячейка"
    assert d0 == d1, f"{where}: изменено что-то кроме source"
    t0, t1 = "".join(s0 or []), "".join(s1 or [])
    if t0 == t1:
        return 0
    l0, l1 = t0.split("\n"), t1.split("\n")
    assert len(l0) == len(l1), (where, len(l0), len(l1))
    changed = 0
    for a, b in zip(l0, l1):
        assert a.lstrip(" ") == b.lstrip(" ") or (a.strip() == "" and b.strip() == ""), (where, a, b)
        if a != b:
            assert len(b) - len(b.lstrip(" ")) > len(a) - len(a.lstrip(" ")), (where, a, b)
            changed += 1
    return changed


def test_ENV15_change_scope_only_indent_in_four_cells():
    if not (ROOT / ".git").exists():
        pytest.skip("нет истории git: объём правки ENV-15 не проверить")
    base, fix = _env15_revisions()
    books = notebooks()

    # (1) Объём самой правки ENV-15: база ↔ коммит правки, все 24 ноутбука, все ячейки.
    touched, changed_lines = {}, 0
    for lid, path in books:
        rel = path.relative_to(ROOT).as_posix()
        was = json.loads(_git("show", f"{base}:{rel}"))
        now = load(path) if fix is None else json.loads(_git("show", f"{fix}:{rel}"))
        assert {k: v for k, v in was.items() if k != "cells"} == {k: v for k, v in now.items() if k != "cells"}, rel
        assert len(was["cells"]) == len(now["cells"]), rel
        for i, (c0, c1) in enumerate(zip(was["cells"], now["cells"])):
            if c0.get("cell_type") != "markdown":
                assert c0 == c1, f"{rel} cell {i}: изменена не-markdown-ячейка"
                continue
            n = _indent_only_changes(c0, c1, f"{rel} cell {i}")
            if n:
                touched.setdefault(lid, []).append(i)
                changed_lines += n
    assert touched == {lid: sorted(v) for lid, v in TOUCHED.items()}, touched
    assert changed_lines == TOUCHED_LINES, changed_lines

    # (2) Текущее дерево: в этих четырёх ячейках с тех пор ничего, кроме отступов ENV-15, не менялось —
    #     то же правило построчно против базы; правка не отменена ни в одной строке.
    by_lid = dict(books)
    kept_lines = 0
    for lid, cells in TOUCHED.items():
        path = by_lid[lid]
        rel = path.relative_to(ROOT).as_posix()
        was = json.loads(_git("show", f"{base}:{rel}"))
        now = load(path)
        for i, _ in cells.items():                      # индекс в начале ноутбука: вставки позже (л16, ENV-58b) его не сдвигают
            assert i < len(now["cells"]), (rel, i, len(now["cells"]))
            n = _indent_only_changes(was["cells"][i], now["cells"][i], f"{rel} cell {i} (дерево)")
            assert n > 0, (rel, i, "правка отступов ENV-15 отменена")
            kept_lines += n
    assert kept_lines == TOUCHED_LINES, kept_lines


def test_ENV15_scope_rule_detects_changes_beyond_growing_indents():
    """Детектор правила INV-3 на реальной паре (база ↔ правка, л01 #51): нетронутая проходит и даёт > 0,
    одинаковая — 0; изменённый текст строки, уменьшенный отступ, metadata, id, другой тип ячейки, иное число
    строк — красные (правило не ослаблено переносом сравнения на коммит правки)."""
    base, fix = _env15_revisions()
    rel = next(p for lid, p in notebooks() if lid == "01").relative_to(ROOT).as_posix()
    c0 = json.loads(_git("show", f"{base}:{rel}"))["cells"][51]
    c1 = (load(ROOT / rel) if fix is None else json.loads(_git("show", f"{fix}:{rel}")))["cells"][51]
    where = "л01 cell 51"
    assert _indent_only_changes(c0, c1, where) > 0
    assert _indent_only_changes(c1, c1, where) == 0
    first, old = TOUCHED["01"][51]
    lines = cell_lines(c1)
    assert len(lines[first]) - len(lines[first].lstrip(" ")) > old, (lines[first], old)

    def mutated(**changes):
        m = json.loads(json.dumps(c1))
        m.update(changes)
        return m

    text = list(c1["source"])
    assert text[first].endswith("\n") and text[first].strip(), text[first]
    text[first] = text[first][:-1] + "!\n"
    for bad in (mutated(source=text),                       # текст исправленной строки изменён
                mutated(source=c1["source"] + ["\n"]),       # иное число строк
                mutated(metadata={"id": "x"}),               # metadata
                mutated(id="x"),                             # id
                mutated(cell_type="code")):                  # не markdown
        with pytest.raises(AssertionError):
            _indent_only_changes(c0, bad, where)
    with pytest.raises(AssertionError):
        _indent_only_changes(c1, c0, where)                  # отступы уменьшены (правка «наоборот»)
