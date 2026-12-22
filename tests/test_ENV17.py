"""ENV-17 (IMPROVEMENT-BACKLOG.md, отчёт reports/coder-ENV-17.md): источник подтверждения numcheck — только
результат ячейки, а не stream-лог и не repr виджета.

Инварианты:
- ENV-80 (структурный): подтверждает только результат — `stream`/stdout (печать кода), `execute_result`,
  `display_data` без widget-view. `stream`/stderr — лог («took N seconds», прогресс-бар tqdm), вывод с
  widget-view — repr виджета (параметры слайдеров); оба не подтверждают. Токен, который законно подтверждается
  только логом или repr, — явная запись в `numcheck.NONRESULT_EXCEPTIONS` с пояснением.
- ENV-81 (контентный): для л13 числа 4, 23, 34 и для л12 0.02 не подтверждаются числами из логов/виджетов.

Классификация выводов и извлечение чисел — независимая оракула этого файла (`_kind`, `_numbers`): проверяется
только поведение `confirm`, поэтому корпусные тесты осмысленны и на ревизии до ENV-17.

Детекторы:
- правило — три мутанта numcheck в памяти (stderr-лог читается как результат; repr виджета читается; фильтр
  видов проигнорирован): список нарушений обязан стать непустым с названной парой (ячейка, токен);
- данные — число в тексте л13 заменено на число из лога («39» из «took 39 seconds»; ENV-42d: до перевыполнения
  л13 было «58»), число в тексте л12 — на параметр слайдера («0.2» из `max=0.2`): сверка обязана отвергнуть подмену;
- ревизия — numcheck с родителя первого коммита «ENV-17:» (`git show`): нарушения обязаны быть.
  `ENV17_REV=<ревизия>` применяет ту же загрузку ко всем тестам файла.
"""
import copy
import inspect
import json
import os
import re
import subprocess
import sys
import types
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
C1 = ROOT / "1. Дизайн и анализ экспериментов"
NUMCHECK = "tests/numcheck.py"
TASK = "ENV-17:"
sys.path.insert(0, str(Path(__file__).parent))
import numcheck  # noqa: E402

WIDGET_VIEW = "application/vnd.jupyter.widget-view+json"
RESULT, LOG, WIDGET = "result", "log", "widget"
NONRESULT = (LOG, WIDGET)
ALL_KINDS = (RESULT,) + NONRESULT
NOTEBOOKS = {p.parent.name[:2]: p for p in sorted(C1.glob("*/*.ipynb"))}
# токены, которые до ENV-17 «подтверждались» чужим числом (reports/coder-ENV-09d3.md): (занятие, токен) -> ячейки-ловушки
# ENV-42d: л13 перевыполнен, тайминги в stderr изменились («took 23 seconds» → 49 в gen100 и 59 в gen102,
# «took 34 seconds» → 24 в gen073, «took 58 seconds» → 39 в b10c-wf-fit); записи с таймингами переклеены на числа
# нового прогона. («13», "12") — число из предупреждения pytensor в логе gen002: не тайминг. («13», "4") убрано:
# «4» теперь подтверждается результатами (3.8% в строках CALIB ячейки b10c-wf-ppc и числа строк uplift_panel
# в gen092 попадают в допуск целого токена), то есть это больше не «чужое число».
ENV81 = {("13", "12"): ("gen002",), ("13", "39"): ("b10c-wf-fit",), ("13", "49"): ("gen100",),
         ("13", "59"): ("gen102",), ("13", "24"): ("gen073",), ("12", "0.02"): ("cell-009", "cell-015")}
_REV_CACHE = {}


# ---------------------------------------------------------------- загрузка numcheck
def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8", stdin=subprocess.DEVNULL, check=True).stdout


def _load_rev(rev):
    """Модуль tests/numcheck.py с ревизии git (`git show rev:tests/numcheck.py`), не импорт из рабочего дерева."""
    if rev not in _REV_CACHE:
        src = _git("show", f"{rev}:{NUMCHECK}")
        mod = types.ModuleType("numcheck_at_" + re.sub(r"\W", "_", rev))
        mod.__file__ = f"{NUMCHECK}@{rev}"
        exec(compile(src, mod.__file__, "exec"), mod.__dict__)
        _REV_CACHE[rev] = mod
    return _REV_CACHE[rev]


def _nc():
    """numcheck: из рабочего дерева; при env ENV17_REV — с ревизии git."""
    rev = os.environ.get("ENV17_REV")
    return numcheck if not rev else _load_rev(rev)


def _parent_rev():
    """Ревизия родителя первого коммита «ENV-17:»: там numcheck ещё читал лог и repr виджетов."""
    commits = [l.split("\t", 1)[0] for l in _git("log", "--reverse", "--format=%H\t%s").splitlines()
               if l.split("\t", 1)[1].startswith(TASK)]
    assert commits, "нет коммитов с темой «ENV-17:»"
    return f"{commits[0]}^"


def _reload_working():
    """Свежая копия numcheck рабочего дерева (для мутантов в памяти, без правки файла)."""
    src = (ROOT / NUMCHECK).read_text(encoding="utf-8")
    mod = types.ModuleType("numcheck_working_copy")
    mod.__file__ = str(ROOT / NUMCHECK)
    exec(compile(src, mod.__file__, "exec"), mod.__dict__)
    return mod


# ---------------------------------------------------------------- оракула: вид вывода и числа
def _kind(o):
    """Вид вывода независимо от numcheck: stderr — лог, widget-view — repr виджета, остальной текст — результат."""
    t = o.get("output_type")
    if t == "stream":
        return LOG if o.get("name") == "stderr" else RESULT
    if t in ("execute_result", "display_data"):
        return WIDGET if WIDGET_VIEW in (o.get("data") or {}) else RESULT
    return None


def _text(o):
    t = o.get("text", "") if o.get("output_type") == "stream" else (o.get("data") or {}).get("text/plain", "")
    return "".join(t) if isinstance(t, list) else (t or "")


def _numbers(nc, cell, kinds):
    """Числа из текста выводов ячейки видов `kinds` — регуляркой numcheck, без его классификации."""
    return [Decimal(m.group(0).replace("−", "-").replace(",", ""))
            for o in cell.get("outputs") or [] if _kind(o) in kinds for m in nc.NUM_RE.finditer(_text(o))]


def _matches(nc, token, cell, kinds, derivations=("id",)):
    """True, если число видов `kinds` из вывода ячейки подтверждает токен по значению (допуск по последнему знаку)."""
    x, d = nc.parse_token(token)
    tol = Decimal(5) / (Decimal(10) ** (d + 1))
    return any(abs(nc.DERIVATIONS[k](v) - x) <= tol for v in _numbers(nc, cell, kinds) for k in derivations)


def _confirm(nc, token, cell, lesson, derivations=("id",)):
    """confirm с названием занятия; numcheck до ENV-17 параметра `lesson` не знает."""
    if "lesson" in inspect.signature(nc.confirm).parameters:
        return nc.confirm(token, [cell], derivations, lesson)
    return nc.confirm(token, [cell], derivations)


# ---------------------------------------------------------------- корпус
@lru_cache(maxsize=None)
def _cells(lesson):
    """Ячейки ноутбука занятия; менять только deepcopy."""
    return json.loads(NOTEBOOKS[lesson].read_text(encoding="utf-8"))["cells"]


def _cid(c):
    return c.get("id") or (c.get("metadata") or {}).get("id")


def _src(c):
    s = c.get("source") or ""
    return s if isinstance(s, str) else "".join(s)


def _by_id(cells, cid):
    hits = [c for c in cells if _cid(c) == cid]
    assert len(hits) == 1, f"ячеек с id {cid!r}: {len(hits)}, ожидалась одна"
    return hits[0]


def _violations(nc, lesson):
    """(id ячейки, токен): число из лога или repr виджета, которое confirm засчитывает, хотя результат этой же
    ячейки его не подтверждает. Пусто = правило источника (ENV-80) в ноутбуке соблюдено."""
    bad = set()
    for c in _cells(lesson):
        if c.get("cell_type") != "code":
            continue
        for v in _numbers(nc, c, NONRESULT):
            tok = str(v)
            if _confirm(nc, tok, c, lesson) and not _matches(nc, tok, c, (RESULT,)):
                bad.add((_cid(c), tok))
    return sorted(bad, key=lambda p: (str(p[0]), p[1]))


def _exception_errors(nc, entries):
    """Ошибки списка исключений: форма ключа и пояснения, занятие и ячейка существуют, запись не устарела."""
    errs = []
    for key, reason in entries.items():
        if not (isinstance(key, tuple) and len(key) == 3 and all(isinstance(k, str) and k for k in key)):
            errs.append(f"{key!r}: ключ — (занятие, id ячейки, токен) из непустых строк")
            continue
        lesson, cid, token = key
        if not isinstance(reason, str) or len(reason.strip()) < 30:
            errs.append(f"{key}: пояснение пусто или короче 30 символов")
        if lesson not in NOTEBOOKS:
            errs.append(f"{key}: занятия {lesson!r} нет в курсе")
            continue
        try:
            nc.parse_token(token)
        except ValueError as e:
            errs.append(f"{key}: токен не число ({e})")
            continue
        found = [c for c in _cells(lesson) if c.get("cell_type") == "code" and _cid(c) == cid]
        if len(found) != 1:
            errs.append(f"{key}: ячеек с id {cid!r} в л{lesson}: {len(found)}, ожидалась одна")
            continue
        if _matches(nc, token, found[0], (RESULT,)):
            errs.append(f"{key}: устарела — токен подтверждается результатом ячейки")
        if not _matches(nc, token, found[0], NONRESULT):
            errs.append(f"{key}: устарела — в логе или repr виджета ячейки нет числа токена")
    return errs


# ---------------------------------------------------------------- синтетические ячейки
def _stream(name, text):
    return {"output_type": "stream", "name": name, "text": text}


def _display(text, widget=False, kind="display_data"):
    data = {"text/plain": text}
    if widget:
        data[WIDGET_VIEW] = {"model_id": "m-1", "version_major": 2, "version_minor": 0}
    return {"output_type": kind, "data": data, "metadata": {}}


def _code(cid, *outputs):
    return {"cell_type": "code", "id": cid, "metadata": {}, "execution_count": 1, "source": [], "outputs": list(outputs)}


def _log_cell():
    return _code("c-log", _stream("stdout", "p_A = 0.956\n"),
                 _stream("stderr", "Sampling 2 chains took 58 seconds.\nWe recommend at least 4 chains."))


def _widget_cell():
    return _code("c-w", _display("VBox(children=(FloatSlider(value=0.02, description='ICC', max=0.2),))", widget=True))


# ---------------------------------------------------------------- ENV-80: правило источника
def test_env_80_output_kind_result_log_widget():
    nc = _nc()
    assert nc.output_kind(_stream("stdout", "x")) == RESULT          # печать кода
    assert nc.output_kind(_stream("stderr", "x")) == LOG             # лог библиотеки, предупреждение, tqdm
    assert nc.output_kind({"output_type": "stream", "text": "x"}) == RESULT  # канал не назван (синтетика тестов)
    assert nc.output_kind(_display("0.5")) == RESULT
    assert nc.output_kind(_display("0.5", kind="execute_result")) == RESULT
    assert nc.output_kind(_display("FloatSlider(value=0.02)", widget=True)) == WIDGET
    assert nc.output_kind(_display("1", widget=True, kind="execute_result")) == WIDGET
    assert nc.output_kind({"output_type": "error", "ename": "E", "evalue": "1", "traceback": []}) is None


def test_env_80_output_text_and_numbers_read_results_only():
    nc = _nc()
    cell = _code("c", *_log_cell()["outputs"], *_widget_cell()["outputs"])
    assert nc._output_text(cell) == "p_A = 0.956\n"
    assert nc.output_numbers(cell) == [Decimal("0.956")]
    everything = nc.output_numbers(cell, ALL_KINDS)
    assert everything[:1] == [Decimal("0.956")] and {Decimal(2), Decimal(58), Decimal(4), Decimal("0.02"), Decimal("0.2")} <= set(everything)
    assert nc.output_numbers(cell, NONRESULT)[0] != Decimal("0.956")


def test_env_80_log_and_widget_repr_do_not_confirm():
    nc = _nc()
    log, wid = _log_cell(), _widget_cell()
    assert nc.confirm("0.956", [log]) is True        # печать кода — результат
    assert nc.confirm("58", [log]) is False          # «took 58 seconds»
    assert nc.confirm("4", [log]) is False           # «at least 4 chains»
    assert nc.confirm("0.02", [wid]) is False        # repr виджета
    assert nc.confirm("0.2", [wid]) is False
    assert nc.confirm("58", [log, wid], lesson="99") is False   # без записи-исключения занятие не открывает лог
    assert nc.unconfirmed(["0.956", "58", "0.02"], [log, wid]) == ["0.02", "58"]


def test_env_80_stream_without_name_is_result():
    """Синтетические ячейки тестов (test_V4 `_source_cell`) — stream без `name`: это печать, а не лог."""
    nc = _nc()
    cell = {"cell_type": "code", "outputs": [{"output_type": "stream", "text": "1.96 * std()"}]}
    assert nc.output_numbers(cell) == [Decimal("1.96")]
    assert nc.confirm("1.96", [cell]) is True


@pytest.mark.parametrize("lesson", sorted(NOTEBOOKS))
def test_env_80_corpus_no_log_or_widget_number_confirms(lesson):
    """ENV-80 по корпусу (все ноутбуки): ни одно число из stderr-лога или repr виджета не подтверждается,
    если его нет среди результатов той же ячейки."""
    assert {"10", "12", "13", "П4"} <= set(NOTEBOOKS)
    assert _violations(_nc(), lesson) == []


def _mutant(name):
    """Копия numcheck рабочего дерева с одним нарушением правила источника (файл на диске не меняется)."""
    mod = _reload_working()
    if name == "log":        # stderr-лог читается как результат
        orig = mod.output_kind
        mod.output_kind = lambda o: RESULT if orig(o) == LOG else orig(o)
    elif name == "widget":   # repr виджета читается как результат
        orig = mod.output_kind
        mod.output_kind = lambda o: RESULT if orig(o) == WIDGET else orig(o)
    elif name == "filter":   # фильтр видов проигнорирован: читается весь текст вывода
        orig = mod._output_text
        mod._output_text = lambda cell, kinds=(RESULT,): orig(cell, ALL_KINDS)
    else:
        raise ValueError(name)
    return mod


@pytest.mark.parametrize("mutant,lesson,expected", [
    ("log", "13", ("gen100", "49")),             # «took 49 seconds» → число 49 из лога (ENV-42d: было 23)
    ("log", "13", ("gen073", "24")),             # «took 24 seconds» → число 24 из лога (ENV-42d: было 34)
    ("log", "13", ("b10c-wf-fit", "4")),         # «at least 4 chains» → пункт перечисления «4.»
    # VIS-27: l10 code-heatmap/code-powerloss-heatmap больше не имеют stderr-строк tqdm (`71it [...]`) —
    # мёртвые log-кейсы («57», «50») сняты; детектор лога проверяют l13-кейсы (49, 24, 4) выше и widget ниже.
    ("widget", "12", ("cell-009", "0.02")),      # FloatSlider(value=0.02) → «ICC 0.02»
    ("widget", "12", ("cell-015", "0.02")),
    ("widget", "13", ("gen015", "0.05")),        # параметры слайдера в repr
    ("widget", "10", ("code-035", "50")),
    ("filter", "13", ("gen100", "49")),          # ENV-42d: было («gen100», «23»)
    ("filter", "12", ("cell-009", "0.02")),
])
def test_env_80_detector_rule_mutant_is_caught(mutant, lesson, expected):
    """Детектор правила: мутант numcheck, который читает лог / repr виджета / игнорирует фильтр видов,
    обязан дать непустой список нарушений с названной парой (ячейка, токен)."""
    bad = _violations(_mutant(mutant), lesson)
    assert bad and expected in bad, f"мутант {mutant!r} в л{lesson} не пойман: {bad[:12]}"


def test_env_80_detector_parent_commit_is_red():
    """Детектор ревизии: numcheck с родителя первого коммита «ENV-17:» читал stderr-лог и repr виджетов —
    на нём ENV-80/81 красные (нарушения с названными парами, не меньше 10 ноутбуков); на текущей ревизии их нет."""
    parent = _parent_rev()
    old = _load_rev(parent)
    v13 = _violations(old, "13")
    for pair in (("b10c-wf-fit", "4"), ("gen100", "4"), ("gen100", "49"), ("gen102", "59"), ("gen073", "24")):  # ENV-42d: тайминги л13 (было 23, 23, 34)
        assert pair in v13, (pair, v13[:12])
    v12 = _violations(old, "12")
    for pair in (("cell-009", "0.02"), ("cell-015", "0.02")):
        assert pair in v12, (pair, v12[:12])
    v10 = _violations(old, "10")
    # VIS-27: tqdm-строки code-heatmap вычищены из outputs, поэтому старых пар («code-heatmap», «57»/«6») больше
    # нет; старый numcheck по-прежнему красный на авто-repr виджетов l10 (8b4ToC1BUr4u, Av2rA3xrM_tL, code-035).
    for pair in (("8b4ToC1BUr4u", "0.05"), ("Av2rA3xrM_tL", "2.4864748605243863"), ("code-035", "50")):
        assert pair in v10, (pair, v10[:12])
    by_lesson = {les: _violations(old, les) for les in NOTEBOOKS}
    nbooks = sum(1 for v in by_lesson.values() if v)
    short = _git("rev-parse", "--short", parent).strip()
    print(f"\nродитель {short}: ложных пар «ячейка, токен» {sum(map(len, by_lesson.values()))} "
          f"в {nbooks} ноутбуках из {len(NOTEBOOKS)}; по занятиям: { {k: len(v) for k, v in by_lesson.items() if v} }")
    assert nbooks >= 10
    nc = _nc()
    assert all(_violations(nc, les) == [] for les in NOTEBOOKS)


# ---------------------------------------------------------------- ENV-80: явные исключения
def test_env_80_exceptions_list_well_formed_and_not_stale():
    """Список исключений верен: ключ, пояснение >= 30 символов, занятие и ячейка существуют, запись не устарела.
    Сейчас список пуст: в корпусе нет токена, который законно подтверждается только логом или repr виджета."""
    assert _exception_errors(numcheck, numcheck.NONRESULT_EXCEPTIONS) == []
    assert isinstance(numcheck.NONRESULT_EXCEPTIONS, dict)


def test_env_80_exception_mechanism_opens_only_named_lesson_cell_token(monkeypatch):
    nc = numcheck
    log, wid = _log_cell(), _widget_cell()
    why = "число печатает только логгер библиотеки, код курса его не считает"
    monkeypatch.setattr(nc, "NONRESULT_EXCEPTIONS", {("99", "c-log", "58"): why, ("99", "c-w", "0.02"): why})
    assert nc.confirm("58", [log], lesson="99") is True       # запись открыла лог этой ячейки для этого токена
    assert nc.confirm("0.02", [wid], lesson="99") is True     # …и repr виджета
    assert nc.unconfirmed(["58", "0.02", "0.956"], [log, wid], lesson="99") == []
    assert nc.confirm("58", [log]) is False                   # занятие не названо
    assert nc.confirm("58", [log], lesson="98") is False      # другое занятие
    assert nc.confirm("58", [wid], lesson="99") is False      # другая ячейка
    assert nc.confirm("4", [log], lesson="99") is False       # другой токен
    assert nc.confirm("0.956", [log]) is True                 # результат подтверждает и без исключения
    assert nc.is_exception("99", log, "58") is True and nc.is_exception("99", log, "4") is False


def test_env_80_exception_validator_rejects_malformed_and_stale_entries():
    """Валидатор списка ловит каждый вид ошибки записи (на записях по ячейкам корпуса)."""
    nc = numcheck
    why = "число печатает только логгер библиотеки, код курса его не считает"
    assert _exception_errors(nc, {("13", "gen100", "49"): why}) == []  # ENV-42d: было «23» — тайминг до перевыполнения л13
    cases = [
        ({"bad": why}, "ключ"),
        ({("13", "gen100", "23"): "коротко"}, "пояснение"),
        ({("99", "gen100", "23"): why}, "занятия"),
        ({("13", "no-such-cell", "23"): why}, "ячеек с id"),
        ({("13", "gen100", "abc"): why}, "токен не число"),
        ({("13", "b10c-wf-ppc", "0.956"): why}, "подтверждается результатом"),
        ({("13", "gen081", "34"): why}, "нет числа токена"),
    ]
    for entries, needle in cases:
        errs = _exception_errors(nc, entries)
        assert errs and needle in errs[0], (entries, errs)


# ---------------------------------------------------------------- ENV-81: контент
@pytest.mark.parametrize("named", sorted(ENV81), ids=lambda k: f"л{k[0]}-{k[1]}")
def test_env_81_named_token_not_confirmed_by_log_or_widget(named):
    """ENV-81: токен, который раньше подтверждался чужим числом, не подтверждается ни одной ячейкой ноутбука,
    где это число есть только в логе или repr виджета."""
    lesson, token = named
    nc = _nc()
    seen = 0
    for cid in ENV81[(lesson, token)]:
        cell = _by_id(_cells(lesson), cid)
        assert _matches(nc, token, cell, NONRESULT), f"в л{lesson} {cid} нет числа «{token}» в логе/виджете — детектор пуст"
        assert _confirm(nc, token, cell, lesson) is False, f"л{lesson} «{token}» подтверждается логом/виджетом ячейки {cid}"
        seen += 1
    for c in _cells(lesson):
        if c.get("cell_type") == "code" and _matches(nc, token, c, NONRESULT):
            assert _confirm(nc, token, c, lesson) is False, f"л{lesson} «{token}» подтверждается ячейкой {_cid(c)}"
            seen += 1
    assert seen >= len(ENV81[(lesson, token)])


def test_env_81_l13_34_has_real_source_and_it_is_not_the_log():
    """«34%» в л13 подтверждается таблицей gen081 (0.344 через pct), а не логом генератора gen073.
    ENV-42d: л13 перевыполнен, в логе gen073 теперь «took 24 seconds» — число 24 есть только в логе, результат
    ячейки его не подтверждает, сверка его не засчитывает (до перевыполнения ловушкой было «34»)."""
    nc = _nc()
    cells = _cells("13")
    gen = _by_id(cells, "gen073")
    assert _matches(nc, "24", gen, (LOG,)) and not _matches(nc, "24", gen, (RESULT,))  # 24 есть только в логе
    assert nc.confirm("24", [gen]) is False, "число из лога подтверждено сверкой"
    assert nc.confirm("34%", [_by_id(cells, "gen081")], ("id", "pct")) is True
    assert nc.confirm("34%", [gen], ("id", "pct")) is False
    assert nc.confirm("34", [_by_id(cells, "gen081")]) is False  # в точной сверке 0.344 — не 34
    assert nc.confirm("23%", [_by_id(cells, "b10c-wf-fit")], ("id", "pct")) is True  # «конверсия 23%» — результат


def test_env_81_detector_text_number_equal_to_log_number_is_rejected():
    """Детектор данных: в тексте л13 «$p_{ppc}$ = 0.956» подменено на «= 39», где 39 — число из stderr-лога
    b10c-wf-fit («took 39 seconds»; ENV-42d: до перевыполнения л13 было «58»); результата с таким значением нет.
    Сверка обязана отвергнуть подмену."""
    nc = _nc()
    cells = copy.deepcopy(_cells("13"))
    md = [c for c in cells if c.get("cell_type") == "markdown" and "$p_{ppc}$ = 0.956" in _src(c)]
    assert len(md) == 1 and _cid(md[0]) == "b10c-wf-summary-md"
    md[0]["source"] = [_src(md[0]).replace("$p_{ppc}$ = 0.956", "$p_{ppc}$ = 39")]
    assert "$p_{ppc}$ = 39" in _src(md[0])
    fit = _by_id(cells, "b10c-wf-fit")
    assert _matches(nc, "39", fit, (LOG,)) and not _matches(nc, "39", fit, (RESULT,))  # 39 есть только в логе
    assert nc.confirm("39", [fit]) is False, "число из лога подтвердило подмену в тексте"
    assert _load_rev(_parent_rev()).confirm("39", [fit]) is True  # до ENV-17 подмена проходила — там этот тест красный
    assert nc.confirm("0.956", [_by_id(_cells("13"), "b10c-wf-ppc")]) is True  # исходное число подтверждено результатом


def test_env_81_detector_text_number_equal_to_widget_repr_is_rejected():
    """Детектор данных: в тексте л12 «ICC 0.02» подменено на «ICC 0.2», где 0.2 — параметр слайдера из repr
    виджета cell-009 (`max=0.2`); результата с таким значением нет. Сверка обязана отвергнуть подмену."""
    nc = _nc()
    cells = copy.deepcopy(_cells("12"))
    md = [c for c in cells if c.get("cell_type") == "markdown" and "ICC 0.02" in _src(c)]
    assert len(md) == 1 and _cid(md[0]) == "cell-016"
    md[0]["source"] = [_src(md[0]).replace("ICC 0.02", "ICC 0.2")]
    assert "ICC 0.2" in _src(md[0]) and "ICC 0.02" not in _src(md[0])
    old = _load_rev(_parent_rev())
    for cid in ("cell-009", "cell-015"):
        cell = _by_id(cells, cid)
        assert _matches(nc, "0.2", cell, (WIDGET,)) and not _matches(nc, "0.2", cell, (RESULT,))  # 0.2 — только repr
        assert nc.confirm("0.2", [cell]) is False, f"repr виджета {cid} подтвердил подмену в тексте"
        assert old.confirm("0.2", [cell]) is True  # до ENV-17 подмена проходила — там этот тест красный
    assert nc.confirm("0.02", [_by_id(cells, "cell-009"), _by_id(cells, "cell-015")]) is False  # исходное «не подтверждено»
