"""Тесты ENV-33: фильтр технического шума в выводах ячеек «Лектория» — на этапе сборки.

Замечание заказчика: в выводах ячеек видны предупреждения среды исполнения
(`WARNING (pytensor.configdefaults): g++ not detected!…`, `FutureWarning … preliz/ppls/pymc_io.py …`)
и процессные принты. Правило (env/build.py): закрытый список шаблонов `NOISE_LINE`; строка `stream`,
ЦЕЛИКОМ совпавшая с шаблоном, удаляется при сборке, как tqdm (ENV-06 C.1); ячейка, где сработал шаблон,
получает `outputs_filtered: ["warnings"]`. Служебные строки PyMC («Initializing NUTS…», «Sampling …»)
остаются: заказчик просил сохранить ход байесовского расчёта. Ноутбуки не меняются.

Инварианты (буквы — пункты ТЗ):
  A — в бандле нет строк, целиком совпадающих с закрытым списком; пометка стоит ровно у ячеек с шумом;
  B — полезные выводы не тронуты (не-stream — дословно; из stream удалены только tqdm/шум), 3 занятия + корпус;
  C — фильтр не скрывает `Error`/`Traceback`;
  D — мутация: шум, подставленный в копию вывода, удаляется, остальное остаётся;
  E — неизвестный варнинг и строки вне списка не отбрасываются; список — закрытый и описанный.

Только stdlib + pytest + фикстура built_site; браузер и Node не запускаются. env/build.py — importlib,
ноутбук — json.loads (без nbformat).
"""
import copy
import importlib.util
import json
import re
from types import SimpleNamespace

import pytest

from exec_helpers import ROOT, build_site


def _load_env_build():
    spec = importlib.util.spec_from_file_location("env_build", str(ROOT / "env" / "build.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


env = _load_env_build()

# Три занятия на разные классы выводов: l10 — прогресс tqdm (ENV-06), l13 — шум ENV-33 и ход сэмплирования,
# p4 — предупреждение из кода занятия (pandas, вне списка) и таблица-результат.
THREE_LESSONS = ("l10", "l13", "p4")

GPP = ("WARNING (pytensor.configdefaults): g++ not detected!  PyTensor will be unable to compile "
       "C-implementations and will default to Python. Performance may be severely degraded. To remove this "
       "warning, set PyTensor flags cxx to an empty string.")
PRELIZ = ("/usr/local/lib/python3.12/site-packages/preliz/ppls/pymc_io.py:12: FutureWarning: "
          "`pytensor.graph.basic.ancestors` was moved to `pytensor.graph.traversal.ancestors`. Calling it "
          "from the old location will fail in a future release.")
PRELIZ_SRC = "  from pytensor.graph.basic import ancestors"
AGG = ("/usr/local/lib/python3.12/site-packages/IPython/core/pylabtools.py:170: UserWarning: "
       "FigureCanvasAgg is non-interactive, and thus cannot be shown")
AGG_SRC = "  fig.show()"

# Положительный и отрицательный пример на каждый шаблон списка (по порядку NOISE_LINE): шаблон живой
# и не шире своего назначения. Добавили шаблон — добавьте пару примеров.
NOISE_EXAMPLES = [
    (GPP, "WARNING (pytensor.configdefaults): cxx not specified!"),
    (PRELIZ, "/tmp/ipykernel_7/3869973175.py:5: FutureWarning: `x` was moved to `y`."),
    (AGG, "/usr/local/lib/python3.12/site-packages/IPython/core/pylabtools.py:170: UserWarning: other"),
]

PYMC_SERVICE = [  # ход байесовского расчёта — заказчик просил оставить
    "Initializing NUTS using jitter+adapt_diag...",
    "Auto-assigning NUTS sampler...",
    "Multiprocess sampling (4 chains in 4 jobs)",
    "NUTS: [p, y]",
    "Sampling 2 chains for 1_000 tune and 1_000 draw iterations (2_000 + 2_000 draws total) took 58 seconds.",
    "Sampling: [p, y]",
]

UNKNOWN_WARNINGS = [  # вне закрытого списка: класс, библиотека или источник не те — остаётся видимым
    "/usr/local/lib/python3.12/site-packages/pymc/distributions/continuous.py:500: RuntimeWarning: "
    "invalid value encountered",
    "/usr/local/lib/python3.12/site-packages/sklearn/utils/deprecation.py:100: FutureWarning: pass columns",
    "/tmp/ipykernel_7/3869973175.py:5: FutureWarning: `x` was moved to `y`.\n  x = moved()",
    "/usr/local/lib/python3.12/site-packages/matplotlib/pyplot.py:170: UserWarning: other message",
    "/tmp/ipykernel_7/3869973175.py:5: Pandas4Warning: DatetimeIndex.dayofweek is deprecated.\n"
    "  weekend = dates.dayofweek >= 5",
    "Разбор предупреждения: FutureWarning: `ancestors` was moved to `traversal`",
]


# ---------------------------------------------------------------- helpers

def _env_dir(site):
    return site.out / "env"


def _all_lessons(site):
    return json.loads((_env_dir(site) / "manifest.json").read_text(encoding="utf-8"))["lessons"]


def _nb(lesson):
    return json.loads((ROOT / lesson["folder"] / lesson["notebook"]["name"]).read_text(encoding="utf-8"))


def _lesson(site, slug):
    return next(l for l in _all_lessons(site) if l["slug"] == slug)


def _data(site, lesson):
    return json.loads((_env_dir(site) / lesson["data"]["path"]).read_text(encoding="utf-8"))


def _text(o):
    text = o.get("text", "")
    return "".join(text) if isinstance(text, list) else text


def _lines(o):
    return re.split(r"[\r\n]", _text(o))


def _streams(outputs):
    return [o for o in outputs if o.get("output_type") == "stream"]


def _stream(text, name="stderr"):
    return {"output_type": "stream", "name": name, "text": text.splitlines(True)}


def _md(src, **meta):
    return {"cell_type": "markdown", "source": src.splitlines(True) or [src], "metadata": meta, "id": "x"}


def _code(src, outputs=()):
    return {"cell_type": "code", "source": src.splitlines(True) or [src], "metadata": {}, "id": "c",
            "outputs": list(outputs)}


def _is_projection(dst, src):
    """`dst` — тот же поток, что `src` (то же имя, непустой), возможно с вырезанными строками."""
    if dst.get("name") != src.get("name") or _text(dst) == "":
        return False
    lines = iter(_lines(src))
    return all(any(s == t for t in lines) for s in _lines(dst))


def _pairs(nb_cell, data_cell):
    """Пары (поток ноутбука, поток данных) в порядке; поток данных None — весь поток удалён."""
    src = _streams(nb_cell.get("outputs", []))
    dst = _streams((data_cell or {}).get("outputs", []))
    out, j = [], 0
    for o in src:
        if j < len(dst) and (dst[j] == o or _is_projection(dst[j], o)):
            out.append((o, dst[j]))
            j += 1
        else:
            out.append((o, None))
    assert j == len(dst), "в данных есть поток, не являющийся проекцией потока ноутбука"
    return out


def _removed_lines(src, dst):
    """Строки потока `src`, которых нет в его проекции `dst` (порядок сохранён)."""
    a, b = _lines(src), _lines(dst or {"text": ""})
    i = j = 0
    removed = []
    while i < len(a):
        if j < len(b) and a[i] == b[j]:
            i += 1
            j += 1
        else:
            removed.append(a[i])
            i += 1
    assert j == len(b), "поток данных не является проекцией потока ноутбука"
    return removed


def _removed_origins(lines):
    """Классы удалённых строк — независимый проход: tqdm (ENV-06), warnings (ENV-33), meaningful.

    Пробельные строки не классифицируются (ENV-57c): пробельный поток — перевод строки после tqdm —
    отбрасывается при сборке целиком и содержательным выводом не является (то же правило, что `_stream_origin`
    в test_ENV06). Непустая строка вне tqdm/шума по-прежнему даёт `meaningful` — красный."""
    kinds = set()
    after_warning = False
    for s in lines:
        if not s.strip():
            continue  # ENV-57c: пробельная строка (перевод строки после tqdm) — не смысловой вывод
        if after_warning and env.WARNING_SOURCE_LINE.match(s):
            kinds.add("warnings")
            after_warning = False
            continue
        after_warning = False
        if env.PROGRESS_LINE.match(s):
            kinds.add("tqdm")
            continue
        pattern = env.noise_line(s)
        if pattern is None:
            kinds.add("meaningful")
        else:
            kinds.add("warnings")
            after_warning = pattern.source_line
    return kinds


def _noise_count(outputs):
    """Число строк stream, целиком совпадающих с шаблоном закрытого списка."""
    return sum(1 for o in _streams(outputs) for s in _lines(o) if env.noise_line(s) is not None)


def _service_count(outputs):
    """Число служебных строк PyMC в stream-выводах (по префиксам)."""
    return sum(1 for o in _streams(outputs) for s in _lines(o)
               if s.startswith(("Initializing NUTS", "Auto-assigning NUTS", "Multiprocess sampling",
                                "Sequential sampling", "NUTS: [", "Sampling")))


def _stream_text(cells):
    return "\n".join(_text(o) for c in cells for o in _streams(c.get("outputs", [])))


# ---------------------------------------------------------------- A: в бандле нет шума

def test_ENV33_A_bundle_has_no_noise_lines_and_marks_match_source(built_site):
    env_dir = _env_dir(built_site)
    noise_in_notebooks = 0
    for l in _all_lessons(built_site):
        nb = _nb(l)
        data = json.loads((env_dir / l["data"]["path"]).read_text(encoding="utf-8"))
        for c in data["cells"]:
            cell_outputs = nb["cells"][c["i"]].get("outputs", [])
            noise_in_notebooks += _noise_count(cell_outputs)
            # пометка стоит ровно у ячеек, где в исходных stream была строка шума; notes/skip её не имеют
            if c["role"] in ("notes", "skip") or not _noise_count(cell_outputs):
                assert "outputs_filtered" not in c, (l["slug"], c["i"])
            else:
                assert c["outputs_filtered"] == ["warnings"], (l["slug"], c["i"])
            for o in _streams(c.get("outputs", [])):
                for s in _lines(o):
                    assert env.noise_line(s) is None, (l["slug"], c["i"], s)
                    assert not env.PROGRESS_LINE.match(s), (l["slug"], c["i"], s)
    # Предусловие смысла теста: шум в ноутбуках есть (иначе инвариант A на корпусе пуст; силу держит мутация D).
    assert noise_in_notebooks > 0


def test_ENV33_A_lecture13_log_without_warnings_keeps_sampling(built_site):
    """Критерий заказчика по л13: `g++ not detected` и `FutureWarning` нет, ход сэмплирования остался."""
    l = _lesson(built_site, "l13")
    nb = _nb(l)
    data = _data(built_site, l)
    nb_text, data_text = _stream_text(nb["cells"]), _stream_text(data["cells"])
    assert "g++ not detected" in nb_text and "FutureWarning" in nb_text  # шум был в источнике
    for needle in ("g++ not detected", "FutureWarning", "pytensor.graph.basic import ancestors"):
        assert needle not in data_text, needle
    # Служебные строки PyMC сохранены все: ни одна не удалена.
    nb_service = sum(_service_count(c.get("outputs", [])) for c in nb["cells"])
    data_service = sum(_service_count(c.get("outputs", [])) for c in data["cells"])
    assert nb_service > 0 and data_service == nb_service, (nb_service, data_service)
    # Ячейка импортов: двух шумовых потоков нет, пометка на месте.
    imports = next(c for c in data["cells"] if c["type"] == "code" and "import pymc as pm" in c["source"])
    assert _noise_count(nb["cells"][imports["i"]].get("outputs", [])) == 2
    assert imports["outputs"] == [] and imports["outputs_filtered"] == ["warnings"]


# ---------------------------------------------------------------- B: полезное не тронуто

def _check_lesson_nonstream_untouched(l, nb, data):
    """Не-stream выводы — дословно те же (до = ноутбук, после = бандл); из stream удалены только tqdm/шум."""
    before = after = 0
    for c in data["cells"]:
        if c["role"] in ("notes", "skip"):
            continue
        cell = nb["cells"][c["i"]]
        src = [o for o in cell.get("outputs", []) if o.get("output_type") != "stream"]
        dst = [o for o in c.get("outputs", []) if o.get("output_type") != "stream"]
        assert dst == src, (l["slug"], c["i"])
        before += len(src)
        after += len(dst)
        for o, d in _pairs(cell, c):
            assert _removed_origins(_removed_lines(o, d)) <= {"tqdm", "warnings"}, (l["slug"], c["i"])
    return before, after


@pytest.mark.parametrize("slug", THREE_LESSONS)
def test_ENV33_B_three_lessons_nonstream_outputs_untouched(built_site, slug):
    l = _lesson(built_site, slug)
    before, after = _check_lesson_nonstream_untouched(l, _nb(l), _data(built_site, l))
    assert before == after
    assert before > 0, slug  # здесь есть табличные/графические выводы — есть что терять


def test_ENV33_B_corpus_nonstream_outputs_untouched(built_site):
    env_dir = _env_dir(built_site)
    before = after = 0
    for l in _all_lessons(built_site):
        b, a = _check_lesson_nonstream_untouched(l, _nb(l), json.loads((env_dir / l["data"]["path"]).read_text(encoding="utf-8")))
        before += b
        after += a
    assert before == after and before > 0


def test_ENV33_B_practice4_pandas_warning_kept(built_site):
    """Pandas4Warning в П4 («Проверка» после simulate_rules) — pandas вне списка: остаётся, пометки нет."""
    l = _lesson(built_site, "p4")
    nb = _nb(l)
    data = _data(built_site, l)
    hits = []
    for c in data["cells"]:
        src = _stream_text([nb["cells"][c["i"]]])
        if "Pandas4Warning" in src and "dayofweek" in src:
            hits.append(c)
    assert hits, "в П4 больше нет предупреждения pandas — тест потерял предмет, пересмотреть"
    for c in hits:
        dst = _stream_text([c])
        assert "Pandas4Warning" in dst and "weekend = dates.dayofweek >= 5" in dst, c["i"]
        assert "outputs_filtered" not in c, c["i"]
        assert len(c["outputs"]) == len(nb["cells"][c["i"]]["outputs"])  # и таблица-результат на месте


# ---------------------------------------------------------------- C: Error / Traceback не скрыты

TRACEBACK = ('Traceback (most recent call last):\n  File "/tmp/ipykernel_7/3869973175.py", line 1, in <module>\n'
             'ValueError: boom\n')


def test_ENV33_C_errors_and_tracebacks_not_hidden():
    error = {"output_type": "error", "ename": "ValueError", "evalue": "boom",
             "traceback": ["Traceback (most recent call last):", "ValueError: boom"]}
    outputs = [
        _stream(TRACEBACK + GPP + "\n" + PRELIZ + "\n" + PRELIZ_SRC + "\n"),
        error,
        _stream("Значение ошибки: Error 42\nFutureWarning: упомянута в тексте разбора\n", "stdout"),
    ]
    snapshot = copy.deepcopy(outputs)
    cleaned, kinds = env._clean_streams(outputs)
    assert cleaned[0]["text"] == TRACEBACK  # Traceback и `ValueError: boom` дословно, ушла только строка шума
    assert cleaned[1] is error  # error-вывод — тот же объект, не тронут
    assert cleaned[2]["text"] == _text(snapshot[2])
    assert kinds == ["warnings"]
    assert outputs == snapshot  # вход не мутирован
    assert env.clean_outputs(outputs) == cleaned


def test_ENV33_C_corpus_error_outputs_untouched(built_site):
    env_dir = _env_dir(built_site)
    total = 0
    for l in _all_lessons(built_site):
        nb = _nb(l)
        data = json.loads((env_dir / l["data"]["path"]).read_text(encoding="utf-8"))
        for c in data["cells"]:
            if c["role"] in ("notes", "skip"):
                continue
            cell = nb["cells"][c["i"]]
            src = [o for o in cell.get("outputs", []) if o.get("output_type") == "error"]
            dst = [o for o in c.get("outputs", []) if o.get("output_type") == "error"]
            assert dst == src, (l["slug"], c["i"])
            total += len(dst)
            for o, d in _pairs(cell, c):  # в stream удалена любая строка с ошибкой — красный
                for s in _removed_lines(o, d):
                    assert not re.search(r"Traceback|\w+Error\b", s), (l["slug"], c["i"], s)
    assert isinstance(total, int)


# ---------------------------------------------------------------- D: мутация

def _tqdm_only(outputs):
    """Чистка до ENV-33 (ENV-06 C.2 дословно): только прогресс-строки."""
    result = []
    for o in outputs:
        if not isinstance(o, dict) or o.get("output_type") != "stream":
            result.append(o)
            continue
        kept = [s for s in re.split(r"[\r\n]", _text(o)) if not env.PROGRESS_LINE.match(s)]
        cleaned = "\n".join(kept)
        if cleaned == "":
            continue
        result.append(dict(o, text=cleaned))
    return result


def _sampling_outputs():
    """Копии реальных выводов л13 (ход сэмплирования) — мутация на живом тексте, а не на выдуманном."""
    l13 = next(p for p in (ROOT / "1. Дизайн и анализ экспериментов").iterdir()
               if p.is_dir() and p.name.startswith("13"))
    nb = json.loads((l13 / "lecture.ipynb").read_text(encoding="utf-8"))
    streams = [o for c in nb["cells"] for o in _streams(c.get("outputs", []))]
    service = next(o for o in streams if any(s.startswith("Initializing NUTS") for s in _lines(o)))
    sampling = next(o for o in streams if any(s.startswith("Sampling ") for s in _lines(o)))
    return copy.deepcopy(service), copy.deepcopy(sampling)


def test_ENV33_D_mutation_noise_inserted_into_copy_is_filtered():
    service, sampling = _sampling_outputs()
    origin = _text(service) + _text(sampling)
    # шум вставлен в начало, середину и конец копии реального вывода
    lines = origin.split("\n")
    mutated = "\n".join([GPP] + lines[:1] + [PRELIZ, PRELIZ_SRC] + lines[1:] + [AGG, AGG_SRC])
    cleaned, kinds = env._clean_streams([_stream(mutated)])
    assert kinds == ["warnings"]
    assert cleaned[0]["text"] == origin  # служебные строки — дословно и в прежнем порядке
    for needle in ("g++ not detected", "FutureWarning", "FigureCanvasAgg", "import ancestors", "fig.show()"):
        assert needle not in cleaned[0]["text"], needle
    # Мутант: прежняя чистка (только tqdm) этот шум не убирает — удаляет именно фильтр ENV-33.
    legacy = _tqdm_only([_stream(mutated)])
    for needle in ("g++ not detected", "FutureWarning", "FigureCanvasAgg"):
        assert needle in legacy[0]["text"], needle
    assert len(env.clean_outputs([_stream(mutated)])) == 1


def test_ENV33_D_mutation_in_lesson_data_marks_cell_and_drops_noise_only_stream():
    lesson = SimpleNamespace(id="9.99", slug="x99")
    result = _stream("результат: 42\n", "stdout")
    nb = {"cells": [
        _md("# A"),
        _code("x = 42\nprint(x)", [copy.deepcopy(result), _stream(GPP + "\n"),
                                  _stream(PRELIZ + "\n" + PRELIZ_SRC + "\n")]),
        _code("import pymc", [_stream(GPP + "\n"), _stream("71it [00:01, 1.00s/it]\n")]),
        _code("print('чисто')", [_stream("чисто\n", "stdout")]),
    ]}
    snapshot = copy.deepcopy(nb)
    cells = env.build_lesson_data(nb, lesson)["cells"]
    kept_result = dict(result, text=_text(result))  # в данных текст потока — строка, не список
    assert cells[1]["outputs"] == [kept_result] and cells[1]["outputs_filtered"] == ["warnings"]
    assert cells[2]["outputs"] == [] and cells[2]["outputs_filtered"] == ["warnings"]
    assert cells[3]["outputs"] == [dict(_stream("чисто\n", "stdout"), text="чисто\n")] \
        and "outputs_filtered" not in cells[3]
    assert "outputs_filtered" not in cells[0] and cells[0]["outputs"] == []  # markdown — без пометки
    # чистый tqdm по-прежнему удаляется без пометки ENV-33 (механизм ENV-06 не изменился)
    only_tqdm = env.build_lesson_data({"cells": [_code("x", [_stream("71it [00:01, 1.00s/it]\n")])]}, lesson)
    assert only_tqdm["cells"][0]["outputs"] == [] and "outputs_filtered" not in only_tqdm["cells"][0]
    assert nb == snapshot  # ноутбук не мутирован


# ---------------------------------------------------------------- E: неизвестное не отбрасывается

@pytest.mark.parametrize("text", UNKNOWN_WARNINGS)
def test_ENV33_E_unknown_warning_is_kept(text):
    cleaned, kinds = env._clean_streams([_stream(text + "\n")])
    assert cleaned[0]["text"] == text + "\n"
    assert kinds == []


def test_ENV33_E_pymc_service_lines_are_kept():
    text = "\n".join(PYMC_SERVICE) + "\n"
    cleaned, kinds = env._clean_streams([_stream(text)])
    assert cleaned[0]["text"] == text and kinds == []
    for line in PYMC_SERVICE:
        assert env.noise_line(line) is None, line


def test_ENV33_E_noise_line_requires_whole_line():
    """Совпадение — только с целой строкой; часть полезного вывода не задевается."""
    for pattern, (positive, negative) in zip(env.NOISE_LINE, NOISE_EXAMPLES):
        assert pattern.rx.match(positive) is not None, positive
        assert pattern.rx.match(negative) is None, negative
        for text in ("x " + negative, negative + " x", "  " + negative.strip()):
            assert pattern.rx.match(text) is None, text
    # строка исходника с отступом удаляется только непосредственно за предупреждением из списка
    cleaned, kinds = env._clean_streams([_stream(GPP + "\n" + PRELIZ_SRC + "\n")])  # у g++ нет source line
    assert cleaned[0]["text"] == PRELIZ_SRC + "\n" and kinds == ["warnings"]
    cleaned, kinds = env._clean_streams([_stream(PRELIZ_SRC + "\n" + PRELIZ + "\n")])  # отступ был ДО предупреждения
    assert cleaned[0]["text"] == PRELIZ_SRC + "\n" and kinds == ["warnings"]


def test_ENV33_E_closed_list_is_explicit_and_justified():
    """Список закрытый: каждый шаблон — компилированный regex на целую строку с задачей и обоснованием,
    с положительным примером (шаблон живой) и отрицательным (не шире назначения)."""
    assert isinstance(env.NOISE_LINE, tuple) and len(env.NOISE_LINE) == len(NOISE_EXAMPLES)
    for pattern, (positive, negative) in zip(env.NOISE_LINE, NOISE_EXAMPLES):
        assert isinstance(pattern.rx, re.Pattern)
        assert pattern.rx.pattern.startswith("^") and pattern.rx.pattern.endswith("$"), pattern.rx.pattern
        assert pattern.task == "ENV-33" and len(pattern.why) > 20, pattern.why
        assert pattern.kind == "warnings"
        assert pattern.rx.match(positive), positive
        assert pattern.rx.match(negative) is None, negative
        for blank in ("", " ", "\t"):
            assert pattern.rx.match(blank) is None


# ---------------------------------------------------------------- VIS-204: desc-префикс tqdm — тоже tqdm (не warning)

def test_vis204_desc_prefixed_progress_is_tqdm_noise():
    """VIS-29/VIS-204: tqdm с `desc` («Симуляции t-теста:  38%|…| 188/500 [00:01<00:02, 61.2it/s]») — строка
    прогресса, а не технический шум NOISE_LINE и не смысловой вывод. Детектор `_removed_origins` (независимый
    проход по `env.PROGRESS_LINE`), `env.noise_line` и `env.clean_outputs` видят desc-префиксные строки;
    голые бары ловятся по-прежнему; содержательные строки рядом сохраняются."""
    desc = [
        "Симуляции t-теста:  38%|███▊      | 188/500 [00:01<00:02, 61.2it/s]",
        "Симуляции U-теста: 100%|██████████| 1000/1000 [00:10<00:00, 99.9it/s]",
        "Симуляции бутстрепа: 3%|▎         | 15/500 [00:00<00:11, 42.1it/s]",
        "A/A и A/B симуляции: 100%|██████████| 500/500 [00:05<00:00, 95.00it/s]",
        "Epoch 1: 5%|#         | 5/100 [00:00<00:02, 2.00s/it]",
        "Симуляции: 500it [00:01, 61.2it/s]",
        "Симуляции: 10/20 [00:01<00:02, 5.00it/s]",
    ]
    bare = [" 38%|███▊      | 188/500 [00:01<00:02, 61.2it/s]", "71it [00:01, 1.00s/it]",
            "10/20 [00:01<00:02, 5.00it/s]"]
    for s in desc + bare:
        assert env.PROGRESS_LINE.match(s), s
        assert env.noise_line(s) is None, s
        assert _removed_origins([s]) == {"tqdm"}, s
    for s in ("Симуляции t-теста завершены: 500/500 наблюдений", "Точность 92% — не бар",
              "скорость 61.2it/s", "500it прошло", "Симуляции t-теста: 3.5s/it"):
        assert not env.PROGRESS_LINE.match(s), s
        assert env.noise_line(s) is None, s
        assert _removed_origins([s]) == {"meaningful"}, s
    outputs = [_stream("\n".join(desc) + "\n"), _stream("\n".join(bare) + "\n"),
               _stream("итог: p = 0.05\n" + desc[0] + "\n", "stdout")]
    cleaned, kinds = env._clean_streams(outputs)
    assert [o["text"] for o in cleaned] == ["итог: p = 0.05\n"], cleaned
    assert kinds == []
    # фильтр NOISE_LINE (технический шум окружения) desc-строки не помечает: kinds пусты
    assert env.noise_line(desc[0]) is None and env.noise_line(desc[-1]) is None
