"""Тесты B10c: лекция 13 — удаление эссе и COVID, вводная ячейка о подходах, PyMC-workflow на A/B-конверсиях.
INV-1…INV-6 из specs/B10c.md.

Объекты проверки:
- REV (по умолчанию — последний коммит «B10c:», COMMITS[-1]) — структурные инварианты INV-1, INV-3, INV-4;
  стоп-лист INV-2, исполнение INV-5 и README/ADR INV-6 — всегда на HEAD.
- BASE = родитель первого коммита с темой «B10c:» (по git log). Всё, что «изменила задача», — относительно BASE.
- Идентификатор ячейки — metadata.id (в ноутбуке 13 у ячеек нет top-level `id`; см. отчёт кодера, отклонение 3).
  Если top-level `id` есть, он должен совпадать с metadata.id.

Правила тестов:
- ноутбуки парсятся через json.loads(... encoding='utf-8'), без nbformat;
- git вызывается через subprocess; сети и внешних данных нет;
- INV-5 исполняет ноутбук через nbclient; при отсутствии PyMC тест ПАДАЕТ, а не пропускается.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from exec_helpers import execute_notebook

ROOT = Path(__file__).resolve().parents[1]
C1 = "1. Дизайн и анализ экспериментов"
FOLDER = f"{C1}/13. Байесовские AB тесты"
NB = f"{FOLDER}/lecture.ipynb"
README = f"{FOLDER}/README.md"


# ---------------------------------------------------------------- хелперы
def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", check=True).stdout


def _b10c_commits():
    rows = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H\t%s").splitlines()]
    return [h for h, s in rows if s.startswith("B10c:")]


COMMITS = _b10c_commits()
assert COMMITS, "нет коммитов с темой «B10c:»"
BASE = f"{COMMITS[0]}^"
# Структурные инварианты (INV-1, INV-3, INV-4): по умолчанию — последний коммит задачи (COMMITS[-1]).
# Стоп-лист INV-2, исполнение INV-5 и README/ADR INV-6 — всегда на HEAD (явно).
REV = os.environ.get("B10C_REV", COMMITS[-1])


def _show(rev, rel):
    return _git("show", f"{rev}:{rel}")


def _nb(rev):
    return json.loads(_show(rev, NB))


def _text(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _cid(c):
    return c.get("metadata", {}).get("id") or c.get("id")


def _src(c):
    return _text(c.get("source"))


def _by_id(nb):
    return {_cid(c): c for c in nb["cells"]}


def _ids(nb):
    return [_cid(c) for c in nb["cells"]]


def _outputs_text_of(cells):
    """Выводы code-ячеек: stream, text/plain (картинки не берутся)."""
    parts = []
    for c in cells:
        for o in c.get("outputs", []):
            if o.get("output_type") == "stream":
                parts.append(_text(o.get("text")))
            elif "text/plain" in o.get("data", {}):
                parts.append(_text(o["data"]["text/plain"]))
    return "\n".join(parts)


NUM = re.compile(r"\d+\.\d+|\d+%")


def _present(token, text):
    return re.search(rf"(?<![\d.]){re.escape(token)}(?!\d)", text) is not None


def _unsupported_numbers(md_text, supporting_text):
    return sorted({n for n in NUM.findall(md_text) if not _present(n, supporting_text)})


def _call_args(src, open_pos):
    """Текст между скобками вызова, открывающаяся скобка в позиции open_pos (баланс скобок)."""
    depth = 0
    for j in range(open_pos, len(src)):
        if src[j] == "(":
            depth += 1
        elif src[j] == ")":
            depth -= 1
            if depth == 0:
                return src[open_pos + 1:j]
    return None


# ---------------------------------------------------------------- спека: ID ячеек
BASE_CELLS = _nb(BASE)["cells"]
BASE_IDS = _ids(_nb(BASE))

NEW_INTRO = "b10c-intro"
NEW_WF = [
    ("b10c-wf-data-md", "markdown"), ("b10c-wf-data", "code"),
    ("b10c-wf-prior-md", "markdown"), ("b10c-wf-prior", "code"),
    ("b10c-wf-fit-md", "markdown"), ("b10c-wf-fit", "code"),
    ("b10c-wf-exact-md", "markdown"), ("b10c-wf-exact", "code"),
    ("b10c-wf-ppc-md", "markdown"), ("b10c-wf-ppc", "code"),
    ("b10c-wf-overdisp-md", "markdown"), ("b10c-wf-overdisp", "code"),
    ("b10c-wf-summary-md", "markdown"),
]
NEW_TYPES = {NEW_INTRO: "markdown", **dict(NEW_WF)}
NEW_WF_IDS = [i for i, _ in NEW_WF]
NEW_CODE_IDS = [i for i, t in NEW_WF if t == "code"]
NEW_MD_IDS = [NEW_INTRO] + [i for i, t in NEW_WF if t == "markdown"]

GEN002_FAST_LINE = "FAST = True  # быстрый режим раздела PyMC-workflow: меньше цепей и draws\n"

GEN000_ITEM1_NEW = "1. Частотный и байесовский подходы: на какие вопросы они отвечают."
GEN000_ITEM3_OLD = "3. Байесовский рабочий процесс в PyMC на данных COVID-19."
GEN000_ITEM3_NEW = ("3. Байесовский рабочий процесс в PyMC на A/B-конверсиях: приор, сходимость, сверка с точной "
                    "формулой, апостериорная предиктивная проверка.")

PT2_KEEP_FIRST = ("PyMC — это библиотека вероятностного программирования для Python, которая позволяет создавать "
                  "байесовские модели и обучать их методами Монте-Карло с цепями Маркова (MCMC). Вместе с ней "
                  "устанавливается ArviZ, с помощью которой удобно визуализировать оценки и распределения.")
PT2_NEW_SECOND = ("Ниже мы проходим байесовский рабочий процесс на одном A/B-тесте конверсии: данные → модель и "
                  "априорная проверка → сэмплирование и диагностика → сверка с точным сопряжённым ответом → "
                  "апостериорная предиктивная проверка. Модель намеренно простая: у неё есть точный ответ, поэтому "
                  "видно, что MCMC считает правильно, а проверка модели показывает, когда простая модель перестаёт "
                  "подходить к данным.")

INTRO_TEXT = (
    "## Байесовский и частотный подходы\n\n"
    "Подходы отвечают на разные вопросы. Частотный тест оценивает, насколько неожиданны данные при верной $H_0$: "
    "p-value — это вероятность получить данные не менее экстремальные, чем наблюдённые, если верна $H_0$, а не "
    "вероятность гипотезы. Байесовский анализ строит апостериорное распределение параметра $P(\\theta \\mid D)$ и "
    "отвечает на вопросы вида «какова вероятность, что B лучше A», но только при условии выбранных модели и приора.\n\n"
    "В регулярной модели с фиксированным числом параметров и приором с положительной плотностью около истинного "
    "значения апостериорное распределение на больших выборках близко к нормальному с центром в оценке максимального "
    "правдоподобия (теорема Бернштейна — фон Мизеса). Поэтому при широком приоре и большой выборке выводы подходов "
    "численно близки, а различия важны на малых выборках и при информативном приоре. Подробное сравнение для "
    "A/B-тестов — в конце занятия."
)


def _expected_head_ids(base_ids):
    """Список id HEAD, построенный из BASE по спеке: удалить 3, 4 и gen019…uT09r3kjwkuQ; вставить новые."""
    a = base_ids.index("gen019")
    b = base_ids.index("uT09r3kjwkuQ")
    removed = {base_ids[3], base_ids[4]} | set(base_ids[a:b + 1])
    out = []
    for x in base_ids:
        if x in removed:
            continue
        out.append(x)
        if x == "gen002":
            out.append(NEW_INTRO)
        if x == "d4VsN72sVy_z":
            out.extend(NEW_WF_IDS)
    return out


# ---------------------------------------------------------------- INV-1 (структурный)
def test_inv_1_base_inventory_matches_spec():
    """Предусловие спеки: BASE = 106 ячеек; индексы 3, 4 и границы gen019 … uT09r3kjwkuQ такие, как в спеке."""
    assert len(BASE_IDS) == 106, f"BASE: {len(BASE_IDS)} ячеек, спека: 106"
    assert BASE_IDS[3] == "9XJIbmn0qGVx" and BASE_IDS[4] == "qzQTKAh6qK1h", BASE_IDS[3:5]
    assert BASE_IDS[19] == "gen019" and BASE_IDS[62] == "uT09r3kjwkuQ", (BASE_IDS[19], BASE_IDS[62])
    assert BASE_IDS[63] == "UdoGVeIiqTCy" and BASE_IDS[105] == "ee2jHH8MKbfc", (BASE_IDS[63], BASE_IDS[105])


def test_inv_1_head_cell_count_and_order():
    """INV-1: HEAD — 74 ячейки; список id равен списку, построенному из BASE по правилам спеки."""
    head_ids = _ids(_nb(REV))
    assert len(head_ids) == 74, f"[{REV}] ячеек {len(head_ids)}, спека: 74"
    want = _expected_head_ids(BASE_IDS)
    assert head_ids == want, (
        f"[{REV}] порядок id не совпадает со спекой.\n"
        f"лишние: {[x for x in head_ids if x not in want]}\n"
        f"отсутствуют: {[x for x in want if x not in head_ids]}\n"
        f"первое расхождение: {next((i, h, w) for i, (h, w) in enumerate(zip(head_ids, want)) if h != w) if head_ids != want and len(head_ids) == len(want) else None}"
    )


def test_inv_1_new_cells_types_and_ids():
    """INV-1: 14 новых ячеек (intro + 13 wf) имеют ожидаемый тип; metadata.id равен ключу; top-level id (если есть) тоже."""
    cells = _by_id(_nb(REV))
    problems = []
    for cid, want_type in NEW_TYPES.items():
        c = cells.get(cid)
        if c is None:
            problems.append(f"{cid}: нет ячейки")
            continue
        if c.get("cell_type") != want_type:
            problems.append(f"{cid}: тип {c.get('cell_type')}, ожидался {want_type}")
        if c.get("metadata", {}).get("id") != cid:
            problems.append(f"{cid}: metadata.id = {c.get('metadata', {}).get('id')!r}")
        if "id" in c and c["id"] != cid:
            problems.append(f"{cid}: top-level id = {c['id']!r}")
    assert not problems, f"[{REV}] " + "; ".join(problems)


def test_inv_1_kept_code_cells_equal_base_except_gen002():
    """INV-1: все сохранённые code-ячейки, кроме gen002, равны BASE целиком (source, outputs, execution_count, metadata)."""
    base = _by_id(_nb(BASE))
    head = _by_id(_nb(REV))
    kept = [cid for cid in head if cid in base and cid not in NEW_TYPES and cid != "gen002"
            and base[cid].get("cell_type") == "code"]
    assert kept, "нет сохранённых code-ячеек для сравнения"
    changed = [cid for cid in kept if head[cid] != base[cid]]
    print(f"[info] сохранённых code-ячеек сравнено: {len(kept)}, изменено: {changed}")
    assert not changed, f"[{REV}] изменены сохранённые code-ячейки: {changed}"


def test_inv_1_gen002_only_one_fast_line_after_seed():
    """INV-1: gen002 — source HEAD минус одна строка ^FAST = True\\b равен BASE; вставка ровно после RANDOM_SEED."""
    base = _src(_by_id(_nb(BASE))["gen002"])
    head = _src(_by_id(_nb(REV))["gen002"])
    lines = head.splitlines(keepends=True)
    fast = [ln for ln in lines if re.match(r"^FAST = True\b", ln)]
    assert len(fast) == 1, f"строк ^FAST = True: {len(fast)}"
    rest = "".join(ln for ln in lines if not re.match(r"^FAST = True\b", ln))
    assert rest == base, "gen002 без строки FAST отличается от BASE"
    assert base.count("RANDOM_SEED = 42\n") == 1, "в BASE RANDOM_SEED = 42 не единственный"
    want = base.replace("RANDOM_SEED = 42\n", "RANDOM_SEED = 42\n" + GEN002_FAST_LINE, 1)
    assert head == want, "строка FAST вставлена не так, как в спеке (после RANDOM_SEED = 42)"


def test_inv_1_kept_markdown_equal_base_except_gen000_and_pT2():
    """INV-1: сохранённые markdown, кроме gen000 и pT2ixEe8Ho39, равны BASE; DXB_Wskv8DK0 равна BASE."""
    base = _by_id(_nb(BASE))
    head = _by_id(_nb(REV))
    kept = [cid for cid in head if cid in base and cid not in NEW_TYPES
            and cid not in ("gen000", "pT2ixEe8Ho39") and base[cid].get("cell_type") == "markdown"]
    assert "DXB_Wskv8DK0" in kept, "DXB_Wskv8DK0 не сохранена"
    changed = [cid for cid in kept if head[cid] != base[cid]]
    print(f"[info] сохранённых markdown-ячеек сравнено: {len(kept)}, изменено: {changed}")
    assert not changed, f"[{REV}] изменены сохранённые markdown-ячейки: {changed}"
    assert head["DXB_Wskv8DK0"] == base["DXB_Wskv8DK0"], "DXB_Wskv8DK0 изменена"


# ---------------------------------------------------------------- INV-2 (контентный, стоп-лист)
STOP = re.compile(r"covid|коронавирус|гносеолог|CSSEGISandData|эпидеми|Германи|заболеван|философ", re.I)
SELF_TERMS = ["covid", "гносеолог", "CSSEGISandData", "Германи", "философ"]


def _all_source_hits(nb, pattern, rev_label, readme_text=None):
    hits = []
    for c in nb["cells"]:
        if c.get("cell_type") not in ("markdown", "code"):
            continue
        for m in pattern.finditer(_src(c)):
            hits.append((_cid(c), m.group(0)))
    if readme_text is not None:
        for m in pattern.finditer(readme_text):
            hits.append(("README", m.group(0)))
    return hits


def test_inv_2_stoplist_absent_in_head_notebook_and_readme():
    """INV-2: в source всех ячеек HEAD (md и code, без outputs) и в README 13 нет стоп-слов."""
    hits = _all_source_hits(_nb("HEAD"), STOP, "HEAD", _show("HEAD", README))
    assert not hits, f"[HEAD] стоп-слова: {hits}"


def test_inv_2_stoplist_self_check_on_base():
    """INV-2 (самопроверка): на BASE каждое из covid, гносеолог, CSSEGISandData, Германи, философ находится."""
    nb_text = "\n".join(_src(c) for c in json.loads(_show(BASE, NB))["cells"]
                        if c.get("cell_type") in ("markdown", "code"))
    corpus = nb_text + "\n" + _show(BASE, README)
    missing = [t for t in SELF_TERMS if not re.search(re.escape(t), corpus, re.I)]
    assert not missing, f"детектор на BASE не находит: {missing}"


def test_inv_2_intro_cell_between_gen002_and_first_old_cell():
    """INV-2: между gen002 и Hr6eDSs3qLdI ровно одна ячейка b10c-intro; её текст начинается с заголовка, ≤ 1300 символов,
    содержит «не вероятность гипотезы» и «Бернштейна»."""
    ids = _ids(_nb(REV))
    i2, i3 = ids.index("gen002"), ids.index("Hr6eDSs3qLdI")
    between = ids[i2 + 1:i3]
    assert between == [NEW_INTRO], f"между gen002 и Hr6eDSs3qLdI: {between}"
    cell = _by_id(_nb(REV))[NEW_INTRO]
    s = _src(cell)
    assert s.startswith("## Байесовский и частотный подходы"), s[:60]
    assert len(s) <= 1300, f"длина {len(s)} > 1300"
    assert "не вероятность гипотезы" in s, "нет «не вероятность гипотезы»"
    assert "Бернштейна" in s, "нет «Бернштейна»"


def test_inv_2_intro_text_verbatim_from_spec():
    """INV-2 (дословно по спеке «Тексты правок»): текст b10c-intro совпадает со спекой (без хвостовых пробелов)."""
    got = _src(_by_id(_nb(REV))[NEW_INTRO]).rstrip()
    assert got == INTRO_TEXT.rstrip(), "текст b10c-intro отличается от спеки"


def test_inv_2_gen000_plan_items_1_and_3():
    """INV-2: gen000 не содержит COVID; п. 1 и п. 3 — как в спеке; остальные строки байт в байт как в BASE."""
    base = _src(_by_id(_nb(BASE))["gen000"])
    head = _src(_by_id(_nb(REV))["gen000"])
    assert "COVID" not in head, "в gen000 есть COVID"
    assert "A/B-конверсиях" in head, "в п. 3 нет A/B-конверсиях"
    assert head.count(GEN000_ITEM3_OLD) == 0 and base.count(GEN000_ITEM3_OLD) == 1, "п. 3 BASE не найден"
    want = base.replace(GEN000_ITEM3_OLD, GEN000_ITEM3_NEW, 1)
    base_item1 = [ln for ln in base.splitlines() if ln.startswith("1. ")]
    assert len(base_item1) == 1, base_item1
    want = want.replace(base_item1[0], GEN000_ITEM1_NEW, 1)
    assert head == want, "gen000: отличия от BASE не только в пп. 1 и 3 (или текст не дословный)"


def test_inv_2_pT2_first_paragraph_kept_second_replaced():
    """INV-2: pT2ixEe8Ho39 — первый абзац байт в байт как в BASE; второй абзац — дословно по спеке; без COVID."""
    head = _src(_by_id(_nb(REV))["pT2ixEe8Ho39"]).rstrip()
    paras = head.split("\n\n")
    assert len(paras) == 2, f"абзацев: {len(paras)}"
    assert paras[0] == PT2_KEEP_FIRST, "первый абзац отличается от BASE"
    assert paras[1] == PT2_NEW_SECOND, "второй абзац отличается от спеки"
    assert "COVID" not in head


# ---------------------------------------------------------------- INV-3 (контентный, workflow)
WF_CODE_LITERALS = [
    "WF_SEED = 2013", "0.230", "0.238", "poisson(1000, size=(14, 2))", "alpha=23, beta=77",
    "normal(0, 0.2, size=14)", "sample_prior_predictive", "sample_posterior_predictive",
    "az.summary", "1.01", "400", "integrate.quad",
]
WF_MD_PATTERNS = [r"R-hat", r"ESS", r"Beta", r"апостериорн\w* предиктивн", r"не доказывает"]


def _new_cells(rev, ids):
    cells = _by_id(_nb(rev))
    return [cells[i] for i in ids]


def test_inv_3_workflow_code_literals():
    """INV-3: склейка source новых code-ячеек содержит ключевые литералы спеки; нет голого rng (только wf_rng)."""
    code = "\n".join(_src(c) for c in _new_cells(REV, NEW_CODE_IDS))
    missing = [lit for lit in WF_CODE_LITERALS if lit not in code]
    assert not missing, f"[{REV}] нет литералов: {missing}"
    bare = re.findall(r"\brng\b", code)
    assert not bare, f"[{REV}] найден глобальный rng: {len(bare)} раз"


def test_inv_3_sample_kwargs_depend_on_fast():
    """INV-3: определение WF_SAMPLE зависит от FAST; каждый вызов pm.sample( в новых ячейках получает **WF_SAMPLE."""
    cells = _new_cells(REV, NEW_CODE_IDS)
    code = "\n".join(_src(c) for c in cells)
    defs = [ln for ln in code.splitlines() if ln.startswith("WF_SAMPLE")]
    assert defs and any("FAST" in ln for ln in defs), f"определение WF_SAMPLE без FAST: {defs}"
    calls = []
    for c in cells:
        s = _src(c)
        for m in re.finditer(r"pm\.sample\(", s):
            args = _call_args(s, m.end() - 1)
            calls.append((_cid(c), args))
    print(f"[info] вызовов pm.sample( в новых ячейках: {len(calls)}")
    assert len(calls) >= 2, f"вызовов pm.sample( мало: {calls}"
    bad = [(cid, a) for cid, a in calls if a is None or "**WF_SAMPLE" not in a]
    assert not bad, f"вызовы pm.sample( без **WF_SAMPLE: {bad}"


def test_inv_3_workflow_markdown_terms():
    """INV-3: склейка markdown новых ячеек содержит R-hat, ESS, Beta, апостериорн* предиктивн*, «не доказывает»."""
    md = "\n".join(_src(c) for c in _new_cells(REV, NEW_MD_IDS[1:]))
    missing = [p for p in WF_MD_PATTERNS if not re.search(p, md, re.I)]
    assert not missing, f"[{REV}] в markdown новых ячеек нет: {missing}"


# ---------------------------------------------------------------- INV-4 («текст ⊂ выводы»)
def test_inv_4_detector_self_check_synthetic():
    """INV-4 (самопроверка детектора): выдуманное число без опоры в выводах/source обнаруживается; опёртое — нет."""
    bad = _unsupported_numbers("Итог: 0.9999 и 12%", "0.2 и 0.230")
    assert bad == ["0.9999", "12%"], bad
    ok = _unsupported_numbers("значение 0.230", "вывод: 0.230")
    assert ok == [], ok


# ---------------------------------------------------------------- Q29: названные ячейки-источники
# Ключ — (id markdown-ячейки, токен NUM.findall); значение — id ячеек из NEW_CODE_IDS, чей вывод (или source)
# печатает величину, о которой говорит фраза (правило — specs/Q29.md, tests/README.md). Подтверждающий текст
# ключа — выводы и source ТОЛЬКО названных ячеек; компаратор — прежний _unsupported_numbers; обходной путь
# «число есть в той же ячейке на BASE» применяется первым.
Q29_TARGETS = NEW_MD_IDS + ["gen000", "pT2ixEe8Ho39"]
Q29_SOURCES = {
    ("b10c-wf-prior-md", "23%"): ("b10c-wf-prior",),  # приор Beta(23, 77) задаётся в ячейке приора
    ("b10c-wf-fit-md", "1.01"): ("b10c-wf-fit",),  # порог R-hat проверяется в ячейке подгонки
    ("b10c-wf-exact-md", "0.005"): ("b10c-wf-exact",),
    ("b10c-wf-exact-md", "0.10"): ("b10c-wf-exact",),
    ("b10c-wf-exact-md", "0.01"): ("b10c-wf-exact",),
    ("b10c-wf-ppc-md", "0.01"): ("b10c-wf-ppc",),
    ("b10c-wf-ppc-md", "0.99"): ("b10c-wf-ppc",),
    ("b10c-wf-overdisp-md", "0.2"): ("b10c-wf-overdisp",),
    ("b10c-wf-summary-md", "0.2276"): ("b10c-wf-exact",),  # точные апостериорные средние — вывод EXACT
    ("b10c-wf-summary-md", "0.2395"): ("b10c-wf-exact",),
    ("b10c-wf-summary-md", "0.9908"): ("b10c-wf-exact",),
    ("b10c-wf-summary-md", "0.957"): ("b10c-wf-ppc",),
    ("b10c-wf-summary-md", "0.110"): ("b10c-wf-ppc",),
    ("b10c-wf-summary-md", "0.000"): ("b10c-wf-overdisp",),
}

# Ключи, которые своя названная ячейка-источник не подтверждает, но которые заклассифицированы явно
# (specs/Q32.md, tests/README.md). Здесь их нет: все числа новых ячеек подтверждаются выводом или source.
Q29_PARAMS = {}


def q29_keys(nb, base_nb=None):
    """Контролируемые ключи (id md-ячейки, токен NUM) после обходного пути «число есть в той же ячейке на BASE»."""
    head = _by_id(nb)
    base = _by_id(base_nb if base_nb is not None else _nb(BASE))
    keys = []
    for cid in Q29_TARGETS:
        old = _src(base[cid]) if cid in base else ""
        for n in NUM.findall(_src(head[cid])):
            if _present(n, old):
                continue
            if (cid, n) not in keys:
                keys.append((cid, n))
    return keys


def q29_check(nb, sources, base_nb=None, params=None):
    """Отвергнутые ключи: токен без ключа в sources (если нет записи в params) или не найденный
    (_unsupported_numbers) в выводах и source названных ячеек; учитываются только ячейки из NEW_CODE_IDS."""
    if params is None:
        params = Q29_PARAMS
    head = _by_id(nb)
    bad = []
    for key in q29_keys(nb, base_nb):
        if key in params and key not in sources:
            continue
        if key not in sources:
            bad.append(key)
            continue
        cells = [head[i] for i in sources[key] if i in NEW_CODE_IDS and i in head]
        supporting = _outputs_text_of(cells) + "\n" + "\n".join(_src(c) for c in cells)
        if _unsupported_numbers(key[1], supporting):
            bad.append(key)
    return bad


def _q29_info(nb, sources, fname):
    """Сколько ключей подтверждалось бы и чужой (не названной) новой ячейкой — то, что принимал общий пул."""
    foreign = 0
    for key, ids in sources.items():
        others = tuple(i for i in NEW_CODE_IDS if i not in ids)
        if key not in q29_check(nb, {key: others}):
            foreign += 1
    print(f"\n[info] Q29 {fname}: ключей {len(sources)}, из них в пуле подтверждались и чужой ячейкой {foreign}")


def _q29_assert(nb, fname):
    _q29_info(nb, Q29_SOURCES, fname)
    keys = q29_keys(nb)
    clean = {k for k in Q29_PARAMS if k not in Q29_SOURCES}
    have = set(Q29_SOURCES) | clean
    missing = [k for k in keys if k not in have]
    extra = [k for k in have if k not in keys]
    assert not missing and not extra, (f"[{REV}] карта Q29_SOURCES ∪ Q29_PARAMS неполна: нет ключей {missing}; "
                                       f"лишние {extra}")
    bad = q29_check(nb, Q29_SOURCES)
    assert bad == [], f"[{REV}] числа: нет источника и нет записи в Q29_PARAMS: {sorted(set(bad))}"


def test_inv_4_numbers_in_new_and_edited_markdown_are_supported():
    """INV-4: каждое число \\d+\\.\\d+|\\d+% в новых md-ячейках, gen000, pT2ixEe8Ho39, b10c-intro есть в выводах
    или source своей названной новой code-ячейки (Q29_SOURCES), либо в BASE-версии той же ячейки."""
    _q29_assert(_nb(REV), "test_B10c.py")


def test_inv_4_new_code_cells_have_outputs_and_int_execution_count():
    """INV-4: каждая новая code-ячейка имеет непустые outputs и целое execution_count."""
    problems = []
    for c in _new_cells(REV, NEW_CODE_IDS):
        if not c.get("outputs"):
            problems.append(f"{_cid(c)}: outputs пусты")
        if not isinstance(c.get("execution_count"), int):
            problems.append(f"{_cid(c)}: execution_count = {c.get('execution_count')!r}")
    assert not problems, f"[{REV}] " + "; ".join(problems)


EXACT_LINE = re.compile(r"^EXACT: mean_A=0\.\d{4} mean_B=0\.\d{4} P\(B>A\)=0\.\d{4}$", re.M)


def test_inv_4_exact_line_in_outputs():
    """INV-4: в outputs b10c-wf-exact ровно одна строка EXACT в формате спеки (4 знака)."""
    out = _outputs_text_of([_by_id(_nb(REV))["b10c-wf-exact"]])
    lines = EXACT_LINE.findall(out)
    assert len(lines) == 1, f"[{REV}] строк EXACT: {len(lines)}; вывод:\n{out}"


# ---------------------------------------------------------------- INV-5 (исполняемость, slow)
@pytest.mark.slow
def test_inv_5_notebook_executes_fast_and_exact_line_matches(monkeypatch):
    """INV-5: ноутбук 13 исполняется nbclient сверху вниз (cwd = папка 13, MPLBACKEND=Agg, таймаут ячейки 900 с)
    без CellExecutionError при FAST = True; строка EXACT прогона равна сохранённой."""
    from nbformat import from_dict  # только для исполнения: nbclient ждёт NotebookNode, парсинг — через json

    # PyMC обязан быть установлен: отсутствие — провал теста, а не skip (спека INV-5).
    import pymc  # noqa: F401
    import arviz  # noqa: F401

    head = _nb("HEAD")
    cells = _by_id(head)
    fast_cells = [c for c in head["cells"] if c.get("cell_type") == "code" and "FAST = True" in _src(c)]
    assert fast_cells, "в HEAD нет строки FAST = True в code-ячейках"

    # В памяти (файл не меняется): nbclient ждёт source строкой, в JSON он списком строк.
    run = json.loads(json.dumps(head))
    for c in run["cells"]:
        c["source"] = _src(c)

    monkeypatch.setenv("PATH", os.path.dirname(sys.executable) + os.pathsep + os.environ.get("PATH", ""))
    nb = execute_notebook(from_dict(run), cwd=ROOT / FOLDER, backend="Agg", cell_timeout=900)

    executed = {_cid(c): c for c in nb["cells"]}
    got = EXACT_LINE.findall(_outputs_text_of([executed["b10c-wf-exact"]]))
    want = EXACT_LINE.findall(_outputs_text_of([cells["b10c-wf-exact"]]))
    print(f"[info] EXACT прогона: {got}; сохранено: {want}")
    assert len(got) == 1 and got == want, f"EXACT прогона {got} != сохранённому {want}"


# ---------------------------------------------------------------- INV-6 (README, ADR, регрессия)
def _section(md, title):
    m = re.search(rf"^## {re.escape(title)}\s*$", md, re.M)
    assert m, f"нет раздела «{title}» в README"
    rest = md[m.end():]
    nxt = re.search(r"^## ", rest, re.M)
    return rest[:nxt.start()] if nxt else rest


def test_inv_6_readme_overview_and_goals():
    """INV-6: README 13 — «Обзор» содержит «A/B-конверсиях» и «апостериорная предиктивная проверка», не содержит
    «сопоставляет частотный»; цели не содержат «истори»; цель 3 — «Beta-Binomial»; паспорт — «**Время:** 1.5 ч»."""
    md = _show("HEAD", README)
    overview = _section(md, "Обзор")
    assert "A/B-конверсиях" in overview, "в «Обзоре» нет A/B-конверсиях"
    assert re.search(r"апостериорная предиктивная проверка", overview, re.I), "в «Обзоре» нет апостериорной предиктивной проверки"
    assert "сопоставляет частотный" not in overview, "в «Обзоре» осталось «сопоставляет частотный»"
    goals_txt = _section(md, "Цели занятия")
    assert "истори" not in goals_txt.lower(), "в целях есть «истори»"
    bullets = [ln for ln in goals_txt.splitlines() if ln.startswith("- ")]
    assert len(bullets) == 3, f"целей: {len(bullets)}"
    assert "Beta-Binomial" in bullets[2], f"цель 3: {bullets[2]}"
    # ENV-60: паспорт README убран — часы занятия живут в PLAN.md (I.13 на HEAD = 1.5 ч); в README записей нет
    assert "**Время:**" not in md, "паспорт вернулся в README 13 (ENV-60)"
    row = next(ln for ln in _show("HEAD", "PLAN.md").splitlines() if ln.startswith("| I.13 |"))
    assert row.strip().strip("|").split("|")[4].strip() == "1.5", row


def test_inv_6_adr_0010_exists_and_mentions_covid_fast_pymc():
    """INV-6: docs/decisions/0010-*.md существует в HEAD и содержит COVID, FAST, PyMC."""
    files = [p for p in _git("ls-tree", "-r", "--name-only", "HEAD", "docs/decisions").splitlines()
             if re.match(r"docs/decisions/0010-.*\.md$", p)]
    assert len(files) == 1, f"файлов ADR 0010: {files}"
    text = _show("HEAD", files[0])
    for term in ("COVID", "FAST", "PyMC"):
        assert term in text, f"в ADR нет «{term}»"


def test_inv_6_site_builds(built_site):
    """INV-6: python site/build_site.py — код возврата 0."""
    r = built_site.proc
    assert r.returncode == 0, f"код {r.returncode}: {(r.stdout + r.stderr)[-1500:]}"
