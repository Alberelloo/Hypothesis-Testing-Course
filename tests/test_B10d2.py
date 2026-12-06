"""Тесты B10d-2: приор из корпуса лекции 16 в занятиях 06, 07, 13. INV-1…INV-6 из specs/B10d-2.md.

Объекты проверки:
- Коммиты задачи — тема начинается с «B10d-2:» (не «B10d:», иначе сдвинется REV из test_B10d.py).
- BASE = родитель первого коммита «B10d-2:». Всё, что «изменила задача», — относительно BASE.
- REV = последний коммит «B10d-2:», меняющий хотя бы один из трёх ноутбуков (env B10D2_REV переопределяет).
- Числа и ссылки на 16 (INV-5) — на HEAD (явно): выводы ячеек b10d-estimate/check/prior лекции 16.
- Регрессия и сборка (INV-6) — на HEAD (явно).
- Ноутбуки парсятся через json.loads(... encoding='utf-8'), без nbformat; git через subprocess; сети нет.
- Детектор старой нумерации переиспользуется из tests/test_B01.py (OLD).
"""
import ast
import json
import os
import re
import subprocess
import sys
import urllib.parse
from decimal import Decimal
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
C1 = "1. Дизайн и анализ экспериментов"
NB = {
    "06": f"{C1}/06. Подбор уровня значимости и размера выборки теста/lecture.ipynb",
    "07": f"{C1}/07. Опасность малой мощности. Ошибки S и M типов/lecture.ipynb",
    "13": f"{C1}/13. Байесовские AB тесты/lecture.ipynb",
}
NB16 = f"{C1}/16. Мета-анализ AB тестов/lecture.ipynb"
FOLDER16 = f"{C1}/16. Мета-анализ AB тестов"
NEW = {"06": "b10d2-06-corpus", "07": "b10d2-07-tau", "13": "b10d2-13-prior"}
ANCHOR = {"06": "expectation_dist", "07": "6c1296ff7351", "13": "T_Z-2N9axnY-"}
SRC16 = ("b10d-estimate", "b10d-check", "b10d-prior")
ADR = "docs/decisions/0011-b10d-meta-corpus.md"
GH16 = "https://github.com/Alberelloo/Hypothesis-Testing-Course/tree/main/" + urllib.parse.quote(FOLDER16)
MARKER = ", позже в курсе"
# Список «Разрешённые значения» читается из спеки на REV (не захардкожен; см. _allowed_from_spec).
NUM_RE = re.compile(r"-?\+?\d+\.\d+%?|\d+%")
URL_RE = re.compile(r"\]\([^)]*\)")
REF_RE = re.compile(r"(?i)(лекци|заняти)\w*\s+\[?16(?!\d)")

# Детектор старой нумерации: переиспользуем OLD из test_B01 (импорт модуля соседнего теста).
sys.path.insert(0, str(ROOT / "tests"))
import test_B01 as B01  # noqa: E402
import numcheck  # noqa: E402  (Q11: сверка чисел по значению)

OLD_RE = re.compile(r"(?<![\d.,])" + B01.OLD + r"(?![\d%])")


# ---------------------------------------------------------------- хелперы git / ноутбук
def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", check=True).stdout


def _task_commits():
    rows = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H\t%s").splitlines()]
    return [h for h, s in rows if s.startswith("B10d-2:")]


def _all_subjects():
    rows = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H\t%s").splitlines()]
    return rows


def _files_of(commit):
    return set(_git("show", "--name-only", "--format=", commit).splitlines())


COMMITS = _task_commits()
assert COMMITS, "нет коммитов с темой «B10d-2:»"
BASE = f"{COMMITS[0]}^"


def _touches_nb(h):
    files = _files_of(h)
    return any(p in files for p in NB.values())


_NB_COMMITS = [h for h in COMMITS if _touches_nb(h)]
assert _NB_COMMITS, "ни один коммит «B10d-2:» не меняет ноутбуки 06/07/13"
REV = os.environ.get("B10D2_REV", _NB_COMMITS[-1])
HEAD = "HEAD"


def _nb(rev, path):
    return json.loads(_git("show", f"{rev}:{path}"))


def _j(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _src(c):
    return _j(c.get("source", ""))


def _cid(c):
    return c.get("metadata", {}).get("id")


def _ids(cells):
    return [_cid(c) for c in cells]


def _cell(rev, path, cid):
    found = [c for c in _nb(rev, path)["cells"] if _cid(c) == cid]
    assert len(found) == 1, f"{path} @ {rev}: ячеек с id {cid!r} — {len(found)}"
    return found[0]


def _new_src(k, rev=None):
    return _src(_cell(rev or REV, NB[k], NEW[k]))


def _outputs_text(cell):
    parts = []
    for o in cell.get("outputs", []):
        if o.get("output_type") == "stream":
            parts.append(_j(o.get("text", "")))
        elif "data" in o:
            parts.append(_j(o["data"].get("text/plain", "")))
    return "\n".join(parts)


def _allowed_from_spec(rev=None):
    """Разрешённые десятичные/процентные числа — из раздела «Числа» спеки на rev (INV-5)."""
    spec = _git("show", f"{rev or REV}:specs/B10d-2.md")
    m = re.search(r"Разрешённые значения:(.*?)Целые числа", spec, re.S)
    assert m, "в спеке нет раздела «Разрешённые значения: … Целые числа»"
    items = set(re.findall(r"`([^`]+)`", m.group(1)))
    assert len(items) >= 15, f"в спеке разобрано {len(items)} чисел"
    return items


ALLOWED = _allowed_from_spec()


def _support16():
    """Три code-ячейки лекции 16 на HEAD (источник чисел для INV-5; список ячеек для numcheck, Q11)."""
    cells = [c for c in _nb(HEAD, NB16)["cells"] if _cid(c) in SRC16]
    assert len(cells) == 3, f"в 16 ячеек {SRC16}: {len(cells)}, ожидалось 3"
    return cells


# ---------------------------------------------------------------- детекторы INV-5
def unsupported_numbers(text, support):
    """Числа вида \\d+\\.\\d+%? или \\d+%, не подтверждённые по значению выводами ячеек `support` (список
    code-ячеек, numcheck.confirm, Q11): у токена с «%» производные ("id", "pct"), иначе ("id",).
    Ссылки (URL с %D0) вырезаются."""
    prose = URL_RE.sub("]()", text)
    toks = {m.group(0) for m in NUM_RE.finditer(prose)}
    bad = set()
    for t in toks:
        deriv = ("id", "pct") if t.endswith("%") else ("id",)
        if numcheck.unconfirmed([t], support, deriv):
            bad.add(t)
    return sorted(bad)


def ref_problems(text):
    """Каждое упоминание «лекции/занятия 16» — ссылка D3 с маркером сразу за `)`. Возвращает список проблем."""
    link_tail = f"]({GH16})"
    probs = []
    for m in REF_RE.finditer(text):
        ok_open = text[m.start() - 1:m.start()] == "["
        ok_link = text[m.end():].startswith(link_tail)
        after = text[m.end() + len(link_tail):]
        ok_marker = after.startswith(MARKER)
        if not (ok_open and ok_link and ok_marker):
            probs.append(f"позиция {m.start()}: {text[max(0, m.start() - 20):m.end() + 60]!r}")
    return probs


def ref_links(text):
    return len([m for m in REF_RE.finditer(text) if not ref_problems_at(text, m)])


def ref_problems_at(text, m):
    link_tail = f"]({GH16})"
    return not (text[m.start() - 1:m.start()] == "[" and text[m.end():].startswith(link_tail)
                and text[m.end() + len(link_tail):].startswith(MARKER))


# ---------------------------------------------------------------- INV-1
@pytest.mark.parametrize("k", ["06", "07", "13"])
def test_inv_1_structure_single_insert(k):
    """INV-1: REV = BASE + одна markdown-ячейка NEW[k] сразу после якоря; остальные ячейки и metadata равны BASE."""
    base = _nb(BASE, NB[k])
    rev = _nb(REV, NB[k])
    bc, rc = base["cells"], rev["cells"]
    assert len(rc) == len(bc) + 1, f"ячеек BASE {len(bc)}, REV {len(rc)}"
    pos = _ids(bc).index(ANCHOR[k]) + 1
    new = rc[pos]
    assert _cid(new) == NEW[k], f"на позиции {pos} id {_cid(new)!r}, ожидалось {NEW[k]!r}"
    assert new["cell_type"] == "markdown"
    assert _ids(rc) == _ids(bc)[:pos] + [NEW[k]] + _ids(bc)[pos:], "список id не совпадает со вставкой"
    if k == "06":
        assert new.get("id") == NEW[k], "в 06 top-level id должен совпадать с metadata.id"
    else:
        assert "id" not in new, f"в {k} top-level id быть не должно: {new.get('id')!r}"
    assert rc[:pos] + rc[pos + 1:] == bc, "прочие ячейки не равны BASE как dict"
    for key in ("metadata", "nbformat", "nbformat_minor"):
        assert rev[key] == base[key], f"{key} изменён"


@pytest.mark.parametrize("k", ["06", "07", "13"])
def test_inv_1_diff_only_additions(k):
    """INV-1 (текстовая вставка, ADR 0002 D6): удалённые строки diff BASE..REV — только строки прежней
    версии самой новой ячейки NEW[k] (правка круга 2 в 07). Существующие ячейки не переписаны."""
    lines = _git("diff", "-U0", BASE, REV, "--", NB[k]).splitlines()
    removed = [ln[1:] for ln in lines if ln.startswith("-") and not ln.startswith("---")]
    if not removed:
        return
    prev = _git("rev-parse", f"{REV}^").strip()
    try:
        old = _src(_cell(prev, NB[k], NEW[k]))
    except AssertionError:
        pytest.fail(f"{NB[k]}: удалены строки, но прежней версии ячейки {NEW[k]} нет: {removed[:2]}")
    foreign = []
    for raw in removed:
        body = raw.strip()
        if body.startswith('"source": '):
            body = body[len('"source": '):]
        try:
            val = json.loads(body.rstrip(","))
        except ValueError:
            foreign.append(raw)
            continue
        if not isinstance(val, str) or val not in old:
            foreign.append(raw)
    assert not foreign, f"{NB[k]}: удалены строки вне прежней версии {NEW[k]}: {foreign[:3]}"


def test_inv_1_changed_files_within_allowed():
    """INV-1: объединение файлов коммитов «B10d-2:» ⊂ «Можно менять» + specs/B10d-2.md."""
    files = set()
    for h in COMMITS:
        files |= _files_of(h)
    allowed_fixed = set(NB.values()) | {ADR, "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md",
                                        "tests/test_B10d2.py", "tests/README.md", "specs/B10d-2.md"}
    bad = sorted(p for p in files if p not in allowed_fixed and not re.match(r"^reports/.*B10d-2.*$", p))
    assert not bad, f"файлы вне разрешённого списка: {bad}"


def test_inv_1_commit_prefix_isolated_from_B10d():
    """INV-1 (префикс): коммиты «B10d-2:» не попадают в выборку test_B10d.py (startswith «B10d:»)."""
    b10d = [h for h, s in _all_subjects() if s.startswith("B10d:")]
    assert not set(b10d) & set(COMMITS), "коммит B10d-2 попал под префикс «B10d:»"
    assert all(s.startswith("B10d-2:") for h, s in _all_subjects() if h in COMMITS)


def test_inv_1_selfcheck_detects_wrong_anchor():
    """INV-1 самопроверка: вставка не на том месте (другой якорь) ломает равенство списка id."""
    bc = _nb(BASE, NB["07"])["cells"]
    ids = _ids(bc)
    wrong = ids[:1] + [NEW["07"]] + ids[1:]  # вставка не после якоря, а после первой ячейки
    real = ids[:ids.index(ANCHOR["07"]) + 1] + [NEW["07"]] + ids[ids.index(ANCHOR["07"]) + 1:]
    assert wrong != real, "самопроверка: позиции должны различаться"
    assert real == _ids(_nb(REV, NB["07"])["cells"]), "на REV вставка стоит не после якоря 07"


# ---------------------------------------------------------------- INV-2 (07)
def test_inv_2_07_two_paragraphs():
    """INV-2: source b10d2-07-tau — ровно два абзаца с нужными заголовками."""
    s = _new_src("07")
    blocks = re.split(r"\n\s*\n", s.strip())
    assert len(blocks) == 2, f"абзацев {len(blocks)}, ожидалось 2"
    assert blocks[0].startswith("**Как оценить $\\tau^2$ по истории.**"), blocks[0][:60]
    assert blocks[1].startswith("**Связь с корпусом тестов.**"), blocks[1][:60]


@pytest.mark.parametrize("tok", [r"\max", r"\tau^2", "SE", r"\overline{SE^2}", "0.00090", "0.00043",
                                 "0.00054", "0.00049", "1.72", "типа M", "конверси", "MCSE", "2.1%"])
def test_inv_2_07_required_tokens(tok):
    """INV-2: моментная оценка, связь с корпусом (числа 16), ошибка типа M, условие конверсий."""
    assert tok in _new_src("07"), f"в 07 нет {tok!r}"


def test_inv_2_07_mcse_selfcheck_pre_circle2():
    """INV-2 самопроверка: до круга 2 (522a083) в 07 нет MCSE/2.1% — токен-тест на нём должен падать."""
    old = _src(_cell("522a083", NB["07"], NEW["07"]))
    assert "MCSE" not in old and "2.1%" not in old, "на 522a083 MCSE уже есть — самопроверка не работает"


def test_inv_2_07_mcse_in_rev_matches_output():
    """INV-2: «2.1%» в 07 — буквально из вывода b10d-check лекции 16 (MCSE bias)."""
    s = _new_src("07")
    chk = [c for c in _nb(HEAD, NB16)["cells"] if _cid(c) == "b10d-check"][0]
    assert "MCSE" in _outputs_text(chk) and "2.1%" in _outputs_text(chk)
    assert "MCSE 2.1%" in s and "в пределах шума" in s


@pytest.mark.parametrize("pat", [r"(?i)все", r"(?i)значим"])
def test_inv_2_07_conditions(pat):
    """INV-2: условия — «все завершённые тесты» и отбор по значимости."""
    assert re.search(pat, _new_src("07")), f"в 07 нет {pat}"


# ---------------------------------------------------------------- INV-3 (06)
@pytest.mark.parametrize("tok", [r"\pi(\theta)", r"N(0.01243,\ 0.02265^2)", "MDE", "Пауле"])
def test_inv_3_06_required_tokens(tok):
    """INV-3: π(θ) из корпуса, приор с числами 16, MDE, метод τ̂² (Пауле — Мандель)."""
    assert tok in _new_src("06"), f"в 06 нет {tok!r}"


def test_inv_3_06_decision_rule_present():
    """INV-3: правило P_π(θ ≥ MDE) — \\ge или \\geq."""
    s = _new_src("06")
    assert "\\ge \\mathrm{MDE}" in s or "\\geq \\mathrm{MDE}" in s, "нет правила P_π(θ ≥ MDE)"


@pytest.mark.parametrize("pat", [r"(?i)взаимозаменя", r"(?i)референтн", r"(?i)отбор"])
def test_inv_3_06_conditions(pat):
    """INV-3: условия — взаимозаменяемость, референтный класс, отсутствие отбора."""
    assert re.search(pat, _new_src("06")), f"в 06 нет {pat}"


@pytest.mark.parametrize("tok", [r"z_{1-", r"z_{\alpha", r"\sigma^2"])
def test_inv_3_06_no_sample_size_formulas(tok):
    """INV-3: формул размера выборки в 06 нет (это B11)."""
    assert tok not in _new_src("06"), f"в 06 найдено {tok!r} — формула размера выборки"


# ---------------------------------------------------------------- INV-4 (13)
def test_inv_4_13_details_block_structure():
    """INV-4: одна ячейка <details> со <summary>; начало и конец после strip()."""
    s = _new_src("13").strip()
    assert s.startswith("<details>"), s[:30]
    assert s.endswith("</details>"), s[-30:]
    assert "<summary>Информативный приор на аплифт" in s


@pytest.mark.parametrize("tok", [r"\ln p_B=\ln p_A+\theta", "0.01243", "0.02265", "сжат", "logit",
                                 "не исполняется"])
def test_inv_4_13_required_tokens(tok):
    """INV-4: параметризация по θ, числа приора, сжатие, logit-оговорка, пометка «не исполняется»."""
    assert tok in _new_src("13"), f"в 13 нет {tok!r}"


def test_inv_4_13_one_python_block_parses():
    """INV-4: ровно один блок ```python```; ast.parse проходит; структура модели на месте."""
    blocks = re.findall(r"```python\n(.*?)```", _new_src("13"), re.S)
    assert len(blocks) == 1, f"блоков python: {len(blocks)}"
    ast.parse(blocks[0])
    assert "pm.Normal('theta', mu=0.01243, sigma=0.02265)" in blocks[0]
    assert "pm.math.exp(theta)" in blocks[0]


@pytest.mark.parametrize("bad", ["между вариантами B и C", "крайне сильно пересекаются", "Подход 2",
                                 "covid"])
def test_inv_4_13_forbidden_phrases(bad):
    """INV-4: запрещённые формулировки (триггеры test_B06b / test_B10c)."""
    assert not re.search(re.escape(bad), _new_src("13"), re.I), f"в 13 найдено {bad!r}"


# ---------------------------------------------------------------- INV-5 (числа и ссылки)
@pytest.mark.parametrize("k", ["06", "07", "13"])
def test_inv_5a_numbers_confirmed_by_16_outputs(k):
    """INV-5(а): каждое число (\\d+\\.\\d+%? или \\d+%) в новой ячейке подтверждается по значению (numcheck, Q11) выводами трёх code-ячеек 16 на HEAD."""
    bad = unsupported_numbers(_new_src(k), _support16())
    assert not bad, f"числа без опоры в выводах 16: {bad}"


@pytest.mark.parametrize("k", ["06", "07", "13"])
def test_inv_5a_numbers_within_spec_allowlist(k):
    """INV-5(а, строго): десятичные/процентные числа новых ячеек — из разрешённого списка спеки."""
    prose = URL_RE.sub("]()", _new_src(k))
    used = {m.group(0) for m in NUM_RE.finditer(prose)}
    extra = sorted(used - ALLOWED)
    assert not extra, f"числа вне списка спеки: {extra}"


def test_rev_is_last_task_commit_touching_notebooks():
    """Основа прогона: REV — последний коммит с префиксом «B10d-2:», который меняет файлы *.ipynb.

    Закрывающий коммит задачи (be55d99) ноутбуки не трогает, поэтому REV — не COMMITS[-1], а
    последний коммит из COMMITS, у которого в списке изменённых файлов есть путь, оканчивающийся на .ipynb
    (на момент круга 2 это ee720c2, правка 07). Переопределение через env B10D2_REV проверяется отдельно.
    """
    ipynb_commits = [h for h in COMMITS if any(p.endswith(".ipynb") for p in _files_of(h))]
    assert ipynb_commits, "ни один коммит «B10d-2:» не меняет *.ipynb"
    assert REV == ipynb_commits[-1], (
        f"REV {REV[:7]} != последний коммит «B10d-2:», меняющий *.ipynb: {ipynb_commits[-1][:7]}")


INT_MARKERS = {"40": "CORPUS: k=40", "7": "significant=7", "300": "R=300"}


@pytest.mark.parametrize("n", list(INT_MARKERS))
def test_inv_5a_integers_match_16_outputs(n):
    """INV-5(а, целые): 40, 7, 300 из новых ячеек — есть в выводах лекции 16 (HEAD) по маркеру."""
    all_out = "\n".join(_outputs_text(c) for c in _nb(HEAD, NB16)["cells"])
    assert INT_MARKERS[n] in all_out, f"в выводах 16 нет {INT_MARKERS[n]!r}"
    used = [k for k in NB if re.search(rf"(?<![\d.+$-]){n}(?![\d.%])", URL_RE.sub("]()", _new_src(k)))]
    assert used, f"целое {n} не используется ни в одной новой ячейке (проверка бессмысленна)"


def test_inv_5a_detector_selfcheck():
    """INV-5(а) самопроверка детектора: 0.777 — нарушение, 0.01243 из выводов 16 — нет."""
    sup = _support16()
    assert unsupported_numbers("приор 0.777 здесь", sup) == ["0.777"]
    assert unsupported_numbers("приор 0.01243 здесь", sup) == []
    nums = {n for c in sup for n in numcheck.output_numbers(c)}
    assert Decimal("0.01243") in nums, "в выводах 16 нет 0.01243 — опора детектора пуста"


@pytest.mark.parametrize("k", ["06", "07", "13"])
def test_inv_5a_detector_catches_mutation(k):
    """INV-5(а) самопроверка на реальной ячейке: подмена 0.01243 на 0.01250 детектор ловит."""
    text = _new_src(k)
    tok, bad = {"06": ("0.01243", "0.01250"), "07": ("0.00090", "0.00091"), "13": ("0.01243", "0.01250")}[k]
    assert tok in text, f"в {k} нет опорного числа {tok}"
    assert unsupported_numbers(text.replace(tok, bad), _support16()) == [bad]


@pytest.mark.parametrize("k", ["06", "07", "13"])
def test_inv_5b_refs_to_16_are_d3_links_with_marker(k):
    """INV-5(б): каждое «лекции/занятия 16» — [лекции 16](GH_TREE+quote(16)), сразу за `)` — «, позже в курсе»."""
    text = _new_src(k)
    assert not ref_problems(text), "проблемы ссылок на 16: " + "; ".join(ref_problems(text))
    assert ref_links(text) >= 1, f"в {k} нет ни одной ссылки на 16"


def test_inv_5b_detector_selfcheck():
    """INV-5(б) самопроверка: голое «лекции 16» ловится; D3 с маркером — нет; без маркера — ловится."""
    assert ref_problems("см. лекции 16 про мету")
    assert not ref_problems(f"см. [лекции 16]({GH16}){MARKER}, дальше")
    assert ref_problems(f"см. [лекции 16]({GH16}) дальше")


@pytest.mark.parametrize("k", ["06", "07", "13"])
def test_inv_5b_detector_catches_marker_removal(k):
    """INV-5(б) самопроверка на реальной ячейке: удаление маркера «позже в курсе» детектор ловит."""
    text = _new_src(k)
    assert ref_problems(text.replace(MARKER, "")), f"в {k} детектор не видит удалённый маркер"


@pytest.mark.parametrize("k", ["06", "07", "13"])
def test_inv_5c_old_numbering_detector_silent(k):
    """INV-5(в): детектор test_B01.OLD (lookbehind/lookahead из test_inv_1b_allowlist) не находит совпадений."""
    hits = [m.group(0) for m in OLD_RE.finditer(_new_src(k))]
    assert not hits, f"в {k} совпадения OLD: {hits}"


def test_inv_5c_old_detector_selfcheck():
    """INV-5(в) самопроверка: OLD ловит «см. 1.05 раза», не ловит 1.72 и 2.28%."""
    assert OLD_RE.search("см. 1.05 раза")
    assert not OLD_RE.search("приор 1.72 здесь")
    assert not OLD_RE.search("ИП 2.28% здесь")


# ---------------------------------------------------------------- INV-6 (регрессия, HEAD)
REGRESSION_FILES = [
    "tests/test_B01.py", "tests/test_B02.py", "tests/test_B03.py", "tests/test_B06b.py",
    "tests/test_B08.py", "tests/test_B10c.py", "tests/test_B10d.py", "tests/test_B29.py",
]


def test_inv_6_regression_pytest_on_head():
    """INV-6: регрессионный набор на HEAD (-m «not slow») — 0 падений."""
    r = subprocess.run([sys.executable, "-m", "pytest", *REGRESSION_FILES, "-m", "not slow", "-q",
                        "-p", "no:cacheprovider"], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", timeout=1500)
    tail = "\n".join(r.stdout.splitlines()[-15:])
    assert r.returncode == 0, f"регрессия упала (код {r.returncode}):\n{tail}"


def test_inv_6_build_site_exit_zero(built_site):
    """INV-6: python site/build_site.py — код 0."""
    r = built_site.proc
    assert r.returncode == 0, f"build_site код {r.returncode}:\n{r.stderr[-1500:]}"


def test_inv_6_no_forbidden_paths_in_diff():
    """INV-6: git diff BASE REV не содержит README.md, PLAN.md, tests/hours_canon.py, «16. Мета-анализ»."""
    names = _git("diff", "--name-only", BASE, REV).splitlines()
    bad = [p for p in names if p.endswith("README.md") or p.endswith("PLAN.md")
           or p == "tests/hours_canon.py" or "16. Мета-анализ" in p]
    assert not bad, f"запрещённые пути в diff: {bad}"


def test_inv_6_adr_on_head_has_task_section():
    """INV-6: ADR 0011 на HEAD содержит «B10d-2» и «позже в курсе»."""
    txt = _git("show", f"{HEAD}:{ADR}")
    assert "B10d-2" in txt, "в ADR 0011 нет «B10d-2»"
    assert "позже в курсе" in txt, "в ADR 0011 нет «позже в курсе»"
