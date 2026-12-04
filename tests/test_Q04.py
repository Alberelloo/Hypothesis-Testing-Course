"""Тесты Q04: банк разминок и плейбук 17 — точность формулировок (specs/Q04.md, INV-1…INV-7; R1–R7).

Конвенции tests/README.md (регрессионные тесты задачи Qxx):
- объекты задачи — коммиты с темой, начинающейся с «Q04:»; BASE = родитель первого из них (afb3ea5^ = 5f5f119);
- REV = последний коммит «Q04:», меняющий *.ipynb (afb3ea5); env Q04_REV переопределяет REV
  (Q04_REV=5f5f119 — состояние до задачи; INV-1…INV-6 на нём обязаны падать, INV-7 — нет);
- тексты читаются с BASE и REV через git show, ноутбуки разбираются через json; сети нет;
- детекторы (`*_detector_*`) прогоняют те же предикаты на BASE независимо от Q04_REV и обязаны находить нарушение;
- маркера slow нет: Q04 не добавляет код-ячеек и не требует исполнения;
- сверх спеки помечено «(доп.)»: точные строки R1, R3, R5, побайтовая проверка диффа L17 (две строки source).
"""
import difflib
import json
import os
import re
import subprocess
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
C1 = "1. Дизайн и анализ экспериментов"
BANK = f"{C1}/bank"
GRAY = f"{C1}/17. AB тесты в компаниях/playbook/gray-result-protocol.md"
L17 = f"{C1}/17. AB тесты в компаниях/lecture.ipynb"
P4_SET = f"{BANK}/04-p4-sequential.md"
P2_POWER = f"{BANK}/03-p2-power.md"
P7_SET = f"{BANK}/06-p7-decision.md"
INDEX = f"{BANK}/index.md"
MINUS = "−"  # U+2212, как в остальном курсе
TASK = "Q04:"
D3_PREFIX = "https://github.com/Alberelloo/Hypothesis-Testing-Course/tree/main/"
REF_RE = re.compile(r'(занятие|семинар) (\d\d|П\d), «([^»]+)»(?: и «([^»]+)»)?')
ALLOWED_FILES = {P4_SET, P2_POWER, P7_SET, INDEX, GRAY, L17,
                 "specs/Q04.md", "tests/test_Q04.py", "tests/README.md", "docs/PROGRESS.md",
                 "IMPROVEMENT-BACKLOG.md"}
NB_CELL_RANGE_ALLOWED = {"b17b-srm", "b17b-gray"}


# ---------------------------------------------------------------- git
def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", check=True, stdin=subprocess.DEVNULL).stdout


def _text(rev, rel):
    r = subprocess.run(["git", "-c", "core.quotepath=off", "show", f"{rev}:{rel}"], cwd=ROOT,
                       capture_output=True, stdin=subprocess.DEVNULL)
    assert r.returncode == 0, f"файла {rel} нет на ревизии {rev}: {r.stderr.decode('utf-8', 'replace').strip()}"
    return r.stdout.decode("utf-8")


def _files_of(commit):
    return {f for f in _git("show", "--name-only", "--format=", commit).splitlines() if f}


def _task_commits():
    rows = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H\t%s").splitlines()]
    return [h for h, s in rows if s.startswith(TASK)]


COMMITS = _task_commits()
assert COMMITS, "нет коммитов с темой «Q04:»"
NB_COMMITS = [h for h in COMMITS if any(f.endswith(".ipynb") for f in _files_of(h))]
assert NB_COMMITS, "нет коммитов «Q04:», меняющих *.ipynb"
BASE = _git("rev-parse", f"{COMMITS[0]}^").strip()
REV = os.environ.get("Q04_REV") or NB_COMMITS[-1]
TASK_FILES = set().union(*(_files_of(h) for h in COMMITS))


# ---------------------------------------------------------------- тексты и ноутбуки
def _join(t):
    return "".join(t) if isinstance(t, list) else (t or "")


def _nb(rev, rel):
    return json.loads(_text(rev, rel))


def _cell_src(cell):
    return _join(cell.get("source", ""))


def _question_block(src, n):
    """Блок вопроса n: от «## Вопрос n.» до следующего «## ». Без блока — ошибка."""
    m = re.search(rf"^## Вопрос {n}\.", src, re.M)
    assert m, f"нет заголовка «## Вопрос {n}.»"
    nxt = re.search(r"^## ", src[m.end():], re.M)
    end = m.end() + nxt.start() if nxt else len(src)
    return src[m.start():end]


def _lines_starting(block, prefix):
    return [ln for ln in block.splitlines() if ln.startswith(prefix)]


def _bank_files(rev):
    files = _git("ls-tree", "-r", "--name-only", rev, "--", BANK).splitlines()
    return sorted(f for f in files if re.fullmatch(rf"{re.escape(BANK)}/0\d-.*\.md", f))


# ---------------------------------------------------------------- INV-1: П4 (R1, R2)
R1_OLD = "моменты взглядов не зависят от наблюдаемого эффекта, эффект постоянен во времени, а наблюдения независимы."
R1_NEW = "моменты взглядов не зависят от наблюдаемого эффекта, а наблюдения независимы."
R2_C = "*Источник:* занятие 09, «Сравнение подходов»."
R2_D = "*Источник:* занятие 09, «Что отчитывать после остановки»;"


def inv1_errors(src):
    errs = []
    if "постоянен во времени" in src:
        errs.append("в П4 осталось «постоянен во времени»")
    if "CONSOLIDATED §7, 09" in src:
        errs.append("в П4 осталось «CONSOLIDATED §7, 09»")
    blk = _question_block(src, 2)
    cl = _lines_starting(blk, "- **C — неверно.**")
    dl = _lines_starting(blk, "- **D — неверно.**")
    if len(cl) != 1:
        errs.append(f"строк «- **C — неверно.**» в вопросе 2: {len(cl)}")
    elif not cl[0].endswith(R2_C):
        errs.append(f"строка C не заканчивается на «{R2_C}»: {cl[0][-80:]!r}")
    if len(dl) != 1:
        errs.append(f"строк «- **D — неверно.**» в вопросе 2: {len(dl)}")
    elif R2_D not in dl[0]:
        errs.append(f"строка D не содержит «{R2_D}»: {dl[0][-120:]!r}")
    return errs


def _q2_cd_errors(src):
    errs = []
    blk = _question_block(src, 2)
    cl = _lines_starting(blk, "- **C — неверно.**")
    dl = _lines_starting(blk, "- **D — неверно.**")
    if len(cl) != 1:
        errs.append(f"строк «- **C — неверно.**» в вопросе 2: {len(cl)}")
    elif not cl[0].endswith(R2_C):
        errs.append(f"строка C не заканчивается на «{R2_C}»: {cl[0][-80:]!r}")
    if len(dl) != 1:
        errs.append(f"строк «- **D — неверно.**» в вопросе 2: {len(dl)}")
    elif R2_D not in dl[0]:
        errs.append(f"строка D не содержит «{R2_D}»: {dl[0][-120:]!r}")
    return errs


def inv1_extra_errors(src):
    """(доп.) точная замена R1 в условиях вопроса 2 и отсутствие старой строки."""
    errs = []
    blk = _question_block(src, 2)
    if R1_NEW not in blk:
        errs.append("в условиях вопроса 2 нет точной формулировки R1")
    if R1_OLD in src:
        errs.append("старая формулировка R1 осталась")
    return errs


def test_inv_1_p4_no_constant_effect_or_consolidated_source():
    src = _text(REV, P4_SET)
    assert "постоянен во времени" not in src, "в П4 осталось «постоянен во времени»"
    assert "CONSOLIDATED §7, 09" not in src, "в П4 осталось «CONSOLIDATED §7, 09»"


def test_inv_1_p4_q2_sources_c_and_d_point_to_09():
    errs = _q2_cd_errors(_text(REV, P4_SET))
    assert not errs, errs


def test_inv_1_p4_q2_condition_r1_exact_extra():
    """(доп.) R1: точная замена условия вопроса 2; старая формулировка исчезла."""
    errs = inv1_extra_errors(_text(REV, P4_SET))
    assert not errs, errs


def test_inv_1_detector_base_finds_p4_violations():
    """Детектор: на BASE предикат INV-1 обязан находить нарушения (старые формулировки)."""
    errs = inv1_errors(_text(BASE, P4_SET))
    assert any("постоянен" in e for e in errs), errs
    assert any("CONSOLIDATED" in e for e in errs), errs
    assert any("строка C" in e for e in errs), errs
    assert any("строка D" in e for e in errs), errs


# ---------------------------------------------------------------- INV-2: ссылки «занятие NN, «Раздел»» (R2, R4)
def _nb_files_for_key(rev, key):
    """lecture/practice-ноутбуки папки, чьё имя начинается с «<key>. » внутри C1."""
    files = _git("ls-tree", "-r", "--name-only", rev, "--", C1).splitlines()
    out = []
    for f in files:
        parts = f.split("/")
        if len(parts) < 3 or parts[0] != C1 or not parts[1].startswith(f"{key}. "):
            continue
        if parts[-1] in ("lecture.ipynb", "practice.ipynb"):
            out.append(f)
    return sorted(out)


def _md_lines_with_heading_start(rev, rel):
    """Строки markdown-ячеек, начинающиеся с «#» или «**» (после отступа)."""
    nb = _nb(rev, rel)
    out = []
    for c in nb["cells"]:
        if c.get("cell_type") != "markdown":
            continue
        for ln in _cell_src(c).splitlines():
            s = ln.lstrip()
            if s.startswith("#") or s.startswith("**"):
                out.append(s)
    return out


def _refs(rev):
    """(file, kind, key, name) по всем ссылкам «занятие|семинар NN/ПN, «Раздел»» (и второй «и «...»»)."""
    rows = []
    for f in _bank_files(rev):
        for m in REF_RE.finditer(_text(rev, f)):
            kind, key = m.group(1), m.group(2)
            names = [m.group(3)] + ([m.group(4)] if m.group(4) else [])
            for name in names:
                rows.append((f, kind, key, name))
    return rows


def inv2_errors(rev, refs=None):
    refs = _refs(rev) if refs is None else refs
    cache = {}
    errs = []
    for f, kind, key, name in refs:
        if key not in cache:
            nbs = _nb_files_for_key(rev, key)
            heads = []
            for nb in nbs:
                heads.extend(_md_lines_with_heading_start(rev, nb))
            cache[key] = (nbs, heads)
        nbs, heads = cache[key]
        if not nbs:
            errs.append(f"{Path(f).name}: {kind} {key}: нет папки/ноутбука")
        elif not any(name in h for h in heads):
            errs.append(f"{Path(f).name}: {kind} {key}, «{name}»: нет строки-заголовка с этим именем")
    return errs


def test_inv_2_every_bank_section_reference_resolves_in_rev():
    errs = inv2_errors(REV)
    assert not errs, "\n".join(errs)


def test_inv_2_p4_r2_09_sections_present_in_rev_set():
    """R2: оба раздела 09 из источников C и D присутствуют в множестве совпадений П4 на REV."""
    pairs = {(k, n) for f, _, k, n in _refs(REV) if f == P4_SET}
    assert ("09", "Сравнение подходов") in pairs, sorted(pairs)
    assert ("09", "Что отчитывать после остановки") in pairs, sorted(pairs)


def test_inv_2_detector_base_p4_lacks_r2_09_sections():
    """Детектор: на BASE в П4 нет ссылок на разделы 09 из R2 (их нашли бы на REV)."""
    pairs = {(k, n) for f, _, k, n in _refs(BASE) if f == P4_SET}
    assert ("09", "Сравнение подходов") not in pairs, sorted(pairs)
    assert ("09", "Что отчитывать после остановки") not in pairs, sorted(pairs)


# ---------------------------------------------------------------- INV-3: П2 вопрос 1 (R3)
def _p2_answer_b(src):
    blk = _question_block(src, 1)
    paras = [p for p in blk.split("\n\n") if p.startswith("**Правильный ответ: B.**")]
    return paras[0] if len(paras) == 1 else None


def inv3_errors(src):
    p = _p2_answer_b(src)
    if p is None:
        return ["нет абзаца «**Правильный ответ: B.**» в вопросе 1"]
    errs = []
    i_range = p.find("(" + MINUS + "MDE, MDE)")
    if i_range < 0:
        errs.append("в абзаце B нет «(−MDE, MDE)»")
        return errs
    i_mei = p.find("MEI", i_range)
    i_cond = p.find("**Условия:**")
    if i_mei < 0:
        errs.append("после «(−MDE, MDE)» нет «MEI» в абзаце B")
    elif i_cond >= 0 and i_mei > i_cond:
        errs.append("первое «MEI» после «(−MDE, MDE)» стоит после «**Условия:**»")
    return errs


R3_NEW = ("если он целиком внутри (−MDE, MDE) и MDE выбран равным минимальному интересному эффекту (MEI), "
          "практически значимый эффект исключён на уровне интервала; если MDE и MEI различаются, "
          "границей практической значимости служит MEI.")


def test_inv_3_p2_answer_b_mei_after_range_and_before_conditions():
    src = _text(REV, P2_POWER)
    errs = inv3_errors(src)
    assert not errs, errs


def test_inv_3_p2_r3_exact_extra():
    """(доп.) R3: точная формулировка в абзаце «Правильный ответ: B.»."""
    p = _p2_answer_b(_text(REV, P2_POWER))
    assert p is not None and R3_NEW in p, p


def test_inv_3_detector_base_p2_has_no_mei_in_range_sentence():
    errs = inv3_errors(_text(BASE, P2_POWER))
    assert errs, "детектор на BASE не нашёл нарушения"


# ---------------------------------------------------------------- INV-4: шапка набора = столбец index = «Где разобрано»
SET_LINE_RE = re.compile(r"\*\*Занятия:\*\* ([^·\n]+?)\s*·")


def _set_lessons(src):
    m = SET_LINE_RE.search(src)
    assert m, "нет «**Занятия:** …» в шапке набора"
    return {x.strip() for x in m.group(1).split(",") if x.strip()}


def _seminar_key(src):
    line = next((ln for ln in src.splitlines() if ln.startswith("> **Семинар:**")), None)
    assert line, "нет строки «> **Семинар:**»"
    keys = _d3_keys(line)
    assert len(keys) == 1, f"в строке семинара {len(keys)} D3-ссылок"
    return keys[0]


def _d3_keys(text):
    keys = []
    for m in re.finditer(re.escape(D3_PREFIX) + r"([^)\s]+)", text):
        parts = unquote(m.group(1)).split("/")
        km = re.match(r"(\d\d|П\d)\. ", parts[1]) if len(parts) > 1 else None
        assert km, f"D3-ссылка не на папку занятия/семинара: {m.group(0)!r}"
        keys.append(km.group(1))
    return keys


def _where_keys(src):
    keys = []
    for ln in src.splitlines():
        if ln.startswith("**Где разобрано:**"):
            keys.extend(_d3_keys(ln))
    return keys


def _index_row_lessons(index_src, fname):
    rows = [ln for ln in index_src.splitlines() if ln.startswith("| [") and f"]({fname})" in ln]
    assert len(rows) == 1, f"строк индекса для {fname}: {len(rows)}"
    cols = rows[0].split("|")
    return {x.strip() for x in cols[3].split(",") if x.strip()}


def inv4_errors(rev, set_files=None):
    index_src = _text(rev, INDEX)
    errs = []
    for f in (set_files or _bank_files(rev)):
        src = _text(rev, f)
        s1 = _set_lessons(src)
        own = _seminar_key(src)
        s2 = set(_where_keys(src)) - {own}
        if s1 != s2:
            errs.append(f"{Path(f).name}: шапка {sorted(s1)} ≠ «Где разобрано» {sorted(s2)}")
        idx = _index_row_lessons(index_src, Path(f).name)
        if idx != s1:
            errs.append(f"{Path(f).name}: индекс {sorted(idx)} ≠ шапка {sorted(s1)}")
    return errs


def test_inv_4_every_set_header_equals_where_studied_and_index_rev():
    errs = inv4_errors(REV)
    assert not errs, "\n".join(errs)


def test_inv_4_p7_header_is_02_04_13_16_17_rev():
    src = _text(REV, P7_SET)
    assert _set_lessons(src) == {"02", "04", "13", "16", "17"}, _set_lessons(src)
    assert _index_row_lessons(_text(REV, INDEX), "06-p7-decision.md") == {"02", "04", "13", "16", "17"}


def test_inv_4_detector_base_p7_mismatch():
    """Детектор: на BASE набор П7 (03 против 02) обязан давать расхождение."""
    errs = inv4_errors(BASE, set_files=[P7_SET])
    assert any("06-p7" in e for e in errs), errs


# ---------------------------------------------------------------- INV-5: GRAY, TOST и уровень интервала (R5)
TOST_NEW_TAIL = ("на уровне α, если интервал построен на уровне 1−2α. Обычный интервал уровня 1−α, лежащий внутри "
                 "(−MDE, MDE), даёт тот же вывод с запасом: такое правило строже TOST на уровне α.")


def _tost_paragraphs(src):
    return [p for p in src.split("\n\n") if "TOST" in p]


def inv5_errors(src):
    paras = _tost_paragraphs(src)
    if len(paras) != 1:
        return [f"абзацев с TOST: {len(paras)}, ожидался 1"]
    p = paras[0]
    errs = []
    if not re.search(r"1\s*[−\-]\s*2α", p):
        errs.append("в абзаце TOST нет уровня интервала 1−2α")
    if not re.search(r"1\s*[−\-]\s*α", p):
        errs.append("в абзаце TOST нет уровня интервала 1−α")
    if "тот же, что дают" in p:
        errs.append("в абзаце TOST осталось «тот же, что дают»")
    return errs


def test_inv_5_gray_tost_paragraph_states_interval_level_1_minus_2alpha():
    errs = inv5_errors(_text(REV, GRAY))
    assert not errs, errs


def test_inv_5_gray_r5_exact_tail_extra():
    """(доп.) R5: точный хвост абзаца (после ссылки на 02)."""
    p = _tost_paragraphs(_text(REV, GRAY))
    assert len(p) == 1 and p[0].endswith(TOST_NEW_TAIL), p


def test_inv_5_detector_base_gray_tost_without_level():
    errs = inv5_errors(_text(BASE, GRAY))
    assert any("тот же, что дают" in e for e in errs) or any("1−2α" in e for e in errs), errs


# ---------------------------------------------------------------- INV-6: L17, b17b-srm и b17b-gray (R6, R7)
def _by_id(nb, cid):
    hits = [c for c in nb["cells"] if c.get("id") == cid]
    assert len(hits) == 1, f"ячейка {cid}: найдено {len(hits)}"
    return hits[0]


SRM_OLD = "Идите по стадиям сверху вниз, как в таблице причин SRM выше"
SRM_NEW = "сама проверка (шаг 1)"
SRM_NEW2 = "(шаги 2–6)"
GRAY_NEW = "исключён на уровне интервала из дизайна"


def inv6_errors(rev_nb, base_nb):
    """Вторая часть — сравнение с BASE; первая часть (содержание R6/R7) — по rev_nb."""
    errs = []
    try:
        srm = _by_id(rev_nb, "b17b-srm")
        gray = _by_id(rev_nb, "b17b-gray")
    except AssertionError as e:
        return [str(e)]
    if SRM_OLD in _cell_src(srm):
        errs.append("b17b-srm: осталась старая фраза «Идите по стадиям…»")
    if SRM_NEW not in _cell_src(srm) or SRM_NEW2 not in _cell_src(srm):
        errs.append("b17b-srm: нет «сама проверка (шаг 1)» или «(шаги 2–6)»")
    if GRAY_NEW not in _cell_src(gray):
        errs.append("b17b-gray: нет «исключён на уровне интервала из дизайна»")
    if len(rev_nb["cells"]) != len(base_nb["cells"]):
        errs.append(f"число ячеек: REV {len(rev_nb['cells'])} ≠ BASE {len(base_nb['cells'])}")
        return errs
    for i, (cr, cb) in enumerate(zip(rev_nb["cells"], base_nb["cells"])):
        cid = cr.get("id")
        if cid in NB_CELL_RANGE_ALLOWED:
            a = {k: v for k, v in cr.items() if k != "source"}
            b = {k: v for k, v in cb.items() if k != "source"}
            if json.dumps(a, sort_keys=True) != json.dumps(b, sort_keys=True):
                errs.append(f"ячейка {i} ({cid}): поля, кроме source, отличаются от BASE")
        elif json.dumps(cr, sort_keys=True) != json.dumps(cb, sort_keys=True):
            errs.append(f"ячейка {i} ({cid}) отличается от BASE")
    for k in ("metadata", "nbformat", "nbformat_minor"):
        if rev_nb.get(k) != base_nb.get(k):
            errs.append(f"ноутбук: {k} отличается от BASE")
    return errs


def test_inv_6_l17_only_two_b17b_sources_changed_and_content_r6_r7():
    errs = inv6_errors(_nb(REV, L17), _nb(BASE, L17))
    assert not errs, "\n".join(errs)


def test_inv_6_detector_base_l17_fails_content():
    """Детектор: BASE обязан падать на содержании R6/R7 (первая часть INV-6)."""
    base = _nb(BASE, L17)
    errs = inv6_errors(base, base)
    assert any("b17b-srm" in e for e in errs), errs
    assert any("b17b-gray" in e for e in errs), errs


def test_inv_6_extra_raw_diff_is_exactly_two_source_lines_doc():
    """(доп.) построчный диф L17 REV против BASE: ровно две изменённые строки, обе — «source» R6 и R7."""
    base_raw = _text(BASE, L17).splitlines()
    rev_raw = _text(REV, L17).splitlines()
    changed = [ln for ln in difflib.ndiff(base_raw, rev_raw) if ln[:1] in "+-"]
    minus = [ln for ln in changed if ln.startswith("- ")]
    plus = [ln for ln in changed if ln.startswith("+ ")]
    assert len(minus) == 2 and len(plus) == 2, f"изменено строк: -{len(minus)} +{len(plus)}"
    assert any("сама проверка (шаг 1)" in ln for ln in plus), plus
    assert any(GRAY_NEW in ln for ln in plus), plus


def test_inv_6_extra_roundtrip_format_preserved_on_rev():
    """(доп.) формат: json с отступом 1, ensure_ascii=False и переводом строки в конце — как в BASE."""
    for rev in (BASE, REV):
        raw = _text(rev, L17)
        nb = json.loads(raw)
        assert json.dumps(nb, ensure_ascii=False, indent=1) + "\n" == raw, f"формат на {rev} не сохранён"


# ---------------------------------------------------------------- INV-7: границы коммита (Q-INV-A, Q-INV-B, Q-INV-D)
def _whitelist_violations(files):
    out = []
    for f in sorted(files):
        if f in ALLOWED_FILES:
            continue
        if f.startswith("reports/") and "Q04" in Path(f).name:
            continue
        out.append(f)
    return out


def test_inv_7_commit_files_within_whitelist():
    union = set().union(*(_files_of(h) for h in COMMITS))
    bad = _whitelist_violations(union)
    assert not bad, f"файлы вне белого списка: {bad}"


def test_inv_7_no_hours_canon_or_readme_or_plan_in_task_commits():
    bad = [f for f in TASK_FILES
           if f in ("tests/hours_canon.py", "PLAN.md")
           or (f.endswith("README.md") and not f.startswith("tests/"))]
    assert not bad, f"недопустимые файлы в коммитах Q04: {bad}"


def test_inv_7_only_l17_notebook_changed_qind():
    """(Q-INV-D, доп.) в коммитах Q04 меняется только один ноутбук — лекция 17."""
    union = set().union(*(_files_of(h) for h in COMMITS))
    nbs = sorted(f for f in union if f.endswith(".ipynb"))
    assert nbs == [L17], nbs


# ---------------------------------------------------------------- доп.: границы REV/BASE
def test_inv_7_boundary_rev_is_afb3ea5_and_base_is_parent():
    """Границы: REV — последний коммит «Q04:» с *.ipynb (afb3ea5); BASE — его родитель (5f5f119)."""
    if os.environ.get("Q04_REV"):
        return  # демонстрационный прогон с переопределённым REV
    full = _git("rev-parse", "afb3ea5").strip()
    assert REV == full, f"REV = {REV}, ожидался afb3ea5 ({full})"
    assert BASE == _git("rev-parse", "5f5f119").strip(), f"BASE = {BASE}"
