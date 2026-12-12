"""Тесты ENV-29c: ловушка усечения τ² в л16 воспроизводится кодом (IMPROVEMENT-BACKLOG.md → ENV-29c).

Спеки `specs/ENV-29c.md` нет — задача задана записью бэклога и брифом ведущего (отчёт reports/coder-ENV-29c.md).
Ноутбук парсится через json.loads (без nbformat); ячейки ищутся по `metadata.id`, а не по индексу.

Инвариант ENV-119 (контентный): ловушка в л16 воспроизводится кодом, а не только текстом.

- 119.1 код и вывод: в code-ячейке `gen026` после прежнего примера есть демонстрация — тот же генератор
  с истинной τ² = 0, повторённый много раз, с оценкой DL и усечением в ноль; её сохранённый вывод печатает
  долю повторов с усечением, медианы отношения «SE по умолчанию / SE с фиксированным масштабом»
  с усечением и без, долю повторов, где SE по умолчанию ниже более чем на 10%, и обе SE одного повтора,
  посчитанные в statsmodels.
- 119.2 числа вывода показывают ловушку: с усечением медиана отношения < 1 (масштаб Q/(k−p) < 1 — по
  построению) и ниже, чем без усечения; в показанном повторе SE по умолчанию меньше фиксированной;
  доля повторов «ниже более чем на 10%» ненулевая и не превосходит долю повторов с усечением.
- 119.3 текст `gen027` ссылается на этот вывод, прежнего утверждения «числами руками» нет; каждое число
  текста (десятичные дроби и проценты) есть в выводе `gen026`; первые строки вывода — прежний пример,
  его числа не изменились (запечатаны до правки).
- 119.4 воспроизводимость: второй сид не вводится — демонстрация читает константу `SEED` первой code-ячейки
  и не трогает глобальный `rng` лекции; в закреплённом окружении (`tests/requirements-tests.txt`)
  повторный расчёт кода демонстрации печатает тот же текст, что сохранён в ноутбуке, и укладывается
  в бюджет времени брифа (3–5 с; здесь порог с запасом).
- 119.5 фигура `gen026` не изменилась: sha256 light/dark в манифесте равны прежним, манифест свежий.

Детекторы: число в тексте, которого нет в выводе, и вывод без ловушки (медиана с усечением ≥ 1) — красные.
"""
import contextlib
import hashlib
import io
import json
import re
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
NB = ROOT / "1. Дизайн и анализ экспериментов" / "16. Мета-анализ AB тестов" / "lecture.ipynb"
MANIFEST = ROOT / "figures" / "l16" / "manifest.json"
REQS = ROOT / "tests" / "requirements-tests.txt"
CODE_ID, TEXT_ID = "gen026", "gen027"
MARKER = "# --- Ловушка усечения"
HEADER = "Ловушка усечения τ²:"
SEED_COURSE = 2026
BUDGET_S = 10.0            # бюджет брифа — 3–5 с на ячейку; порог теста с запасом от шума тайминга
# sha256 фигуры gen026 до правки ENV-29c (манифест l16 на bfff079): рисунок примера не должен меняться
GEN026_SHA = {
    "light": "c8c638d06998ccea7a17058a37dceedc2e9bd89ead306fb1ff660da39ecef85c",
    "dark": "155c40c64792fb3b8804c755e4fc83edb576c5db2a98dd08a4d1d75e711b85a2",
}
# Первые четыре строки вывода gen026 до правки ENV-29c: числа 0.2957 / 0.2954 / 0.9977 не изменились
OLD_LINES = [
    "Оценка τ²: 0.013",
    "Наклон: 1.94, SE с фиксированным масштабом: 0.2957, SE по умолчанию: 0.2954",
    "Масштаб остатков в SE по умолчанию: 0.9977",
    "SE наклона у fit(scale=1), fit(scale=100), fit(scale=1e-6): 0.2954, 0.2954, 0.2954",
]
OLD_CLAIM = "тогда масштаб меньше единицы, и SE по умолчанию занижена"
REF_PHRASES = ("вывода предыдущей ячейки", "Смотрите последние строки вывода")
NUM = re.compile(r"\d+\.\d+|\d+%")

RE_K = re.compile(r"(?m)^k\s*=\s*(\d+)\s*$")
RE_SEED = re.compile(r"(?m)^SEED\s*=\s*(\d+)\s*(?:#.*)?$")
RE_HEADER = re.compile(rf"^{re.escape(HEADER)} k = (\d+) исследований, .*τ² = 0, повторов: (\d+)$", re.M)
RE_TRUNC = re.compile(r"^Оценка τ² усечена в ноль: в ([\d.]+)% повторов$", re.M)
RE_MEDIAN = re.compile(r"^Медиана SE по умолчанию / SE с фиксированным масштабом: ([\d.]+) с усечением, ([\d.]+) без усечения$", re.M)
RE_UNDER = re.compile(r"^SE по умолчанию ниже более чем на 10%: в ([\d.]+)% повторов$", re.M)
RE_ONE = re.compile(r"^Повтор (\d+) с усечением: масштаб ([\d.]+); SE наклона в statsmodels: ([\d.]+) с фиксированным масштабом, ([\d.]+) по умолчанию$", re.M)


# ---------------------------------------------------------------- помощники
def _j(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _nb():
    return json.loads(NB.read_text(encoding="utf-8"))


def _cell(nb, cid):
    hits = [c for c in nb["cells"] if (c.get("metadata") or {}).get("id") == cid]
    assert len(hits) == 1, f"ячеек с id {cid}: {len(hits)}, ожидалась одна"
    return hits[0]


def _stdout(cell):
    """Текст stream/stdout ячейки (результат печати кода, ENV-80)."""
    return "".join(_j(o.get("text")) for o in cell.get("outputs", [])
                   if o.get("output_type") == "stream" and o.get("name", "stdout") == "stdout")


def _parts(code_cell):
    """(источник до маркера, источник демонстрации)."""
    src = _j(code_cell["source"])
    assert src.count(MARKER) == 1, f"маркер демонстрации {MARKER!r} встречается {src.count(MARKER)} раз"
    i = src.index(MARKER)
    return src[:i], src[i:]


def _parse(stream):
    """Числа демонстрации из вывода; отсутствие любой строки — AssertionError с именем строки."""
    def one(rx, name):
        m = rx.search(stream)
        assert m, f"в выводе нет строки «{name}»"
        return m.groups() if len(m.groups()) > 1 else m.group(1)
    k, reps = one(RE_HEADER, HEADER)
    return {
        "k": int(k), "reps": int(reps),
        "truncated_pct": float(one(RE_TRUNC, "доля повторов с усечением")),
        "median_trunc": float(one(RE_MEDIAN, "медианы отношения SE")[0]),
        "median_notrunc": float(one(RE_MEDIAN, "медианы отношения SE")[1]),
        "under10_pct": float(one(RE_UNDER, "доля повторов с занижением > 10%")),
        "one": tuple(float(x) for x in one(RE_ONE, "SE одного повтора")),
    }


def _present(token, text):
    return re.search(rf"(?<![\d.]){re.escape(token)}(?!\d)", text) is not None


def _unsupported_numbers(text, outputs):
    """Числа текста (дроби и проценты), которых нет в выводе."""
    return sorted({n for n in NUM.findall(text) if not _present(n, outputs)})


def _pinned(package):
    m = re.search(rf"(?m)^{package}==(\S+)$", REQS.read_text(encoding="utf-8"))
    return m.group(1) if m else None


# ---------------------------------------------------------------- 119.1 код и вывод
def test_env119_cell_has_demo_and_output_prints_trap_numbers():
    code = _cell(_nb(), CODE_ID)
    before, demo = _parts(code)
    assert before.rstrip().endswith("ax.legend();"), "прежний пример с графиком не на месте"
    assert "max(0.0, (q - (len(y) - 2)) / c)" in demo, "в демонстрации нет оценки DL с усечением в ноль"
    assert "sim.normal(0.2 + 2 * xs, np.sqrt(vs))" in demo, "генератор без межисследовательского разброса не найден"
    stream = _stdout(code)
    assert HEADER in stream, "сохранённый вывод не содержит демонстрации"
    got = _parse(stream)                     # каждая обязательная строка разбирается (иначе AssertionError)
    print(f"\n[info] ENV-119 вывод: {got}")
    assert got["reps"] >= 1000, got


# ---------------------------------------------------------------- 119.2 числа показывают ловушку
def test_env119_output_numbers_show_underestimated_se():
    got = _parse(_stdout(_cell(_nb(), CODE_ID)))
    assert 0 < got["truncated_pct"] < 100
    assert 0 < got["median_trunc"] < 1, f"с усечением масштаб Q/(k-p) < 1 — медиана отношения должна быть < 1: {got}"
    assert got["median_trunc"] < got["median_notrunc"], got
    _, _, se_fixed, se_default = got["one"]
    assert se_default < se_fixed, f"в показанном повторе SE по умолчанию должна быть ниже: {got}"
    assert 0 < got["under10_pct"] <= got["truncated_pct"], got


def test_env119_detector_output_without_trap_is_rejected():
    """Детектор: вывод, где с усечением медиана отношения ≥ 1, — красный (то же сообщение, что у 119.2)."""
    stream = (_stdout(_cell(_nb(), CODE_ID)))
    good = _parse(stream)
    assert good["median_trunc"] < 1
    bad = stream.replace(RE_MEDIAN.search(stream).group(0),
                         f"Медиана SE по умолчанию / SE с фиксированным масштабом: 1.040 с усечением, 1.004 без усечения")
    assert bad != stream
    got = _parse(bad)
    with pytest.raises(AssertionError):
        assert got["median_trunc"] < 1


def test_env119_detector_missing_line_is_rejected():
    stream = _stdout(_cell(_nb(), CODE_ID))
    for drop in (RE_TRUNC, RE_MEDIAN, RE_UNDER, RE_ONE):
        assert drop.search(stream), drop.pattern
    with pytest.raises(AssertionError):
        _parse("\n".join(l for l in stream.splitlines() if not RE_UNDER.search(l)))


# ---------------------------------------------------------------- 119.3 текст
def test_env119_text_refers_to_output_and_has_no_manual_numbers():
    nb = _nb()
    text = _j(_cell(nb, TEXT_ID)["source"])
    stream = _stdout(_cell(nb, CODE_ID))
    for phrase in REF_PHRASES:
        assert phrase in text, f"в gen027 нет ссылки на вывод: «{phrase}»"
    assert OLD_CLAIM not in text, "в gen027 осталось утверждение о ловушке без опоры на код"
    assert "усечени" in text and "фиксирован" in text
    unsupported = _unsupported_numbers(text, stream)
    assert unsupported == [], f"числа текста без опоры в выводе {CODE_ID}: {unsupported}"
    for token in ("0.2957", "0.2954", "0.9977"):      # числа прежнего примера — по-прежнему из вывода
        assert token in text and _present(token, stream), token


def test_env119_old_example_output_unchanged():
    """Первая часть вывода gen026 (прежний пример) побайтно равна выводу до ENV-29c."""
    stream = _stdout(_cell(_nb(), CODE_ID))
    lines = stream.split("\n")
    assert lines[:len(OLD_LINES)] == OLD_LINES, lines[:len(OLD_LINES)]
    assert lines[len(OLD_LINES)] == "", "между примером и демонстрацией нужна пустая строка"


def test_env119_detector_manual_number_is_rejected():
    text = _j(_cell(_nb(), TEXT_ID)["source"])
    stream = _stdout(_cell(_nb(), CODE_ID))
    assert _unsupported_numbers(text, stream) == []
    assert _unsupported_numbers(text + " Занижение в 30.2% повторов.", stream) == ["30.2"]   # NUM читает «30.2» раньше «%»
    assert _unsupported_numbers("доля 0.29 и 10%", "SE 0.2954; ниже более чем на 10%") == ["0.29"]


# ---------------------------------------------------------------- 119.4 сид и воспроизводимость
def test_env119_demo_uses_course_seed_and_not_global_rng():
    nb = _nb()
    cells = nb["cells"]
    first_code = next(i for i, c in enumerate(cells) if c.get("cell_type") == "code")
    seeds = [(i, m.group(1)) for i, c in enumerate(cells) if c.get("cell_type") == "code"
             for m in [RE_SEED.search(_j(c["source"]))] if m]
    assert seeds == [(first_code, str(SEED_COURSE))], f"SEED должен определяться ровно один раз: {seeds}"
    _, demo = _parts(_cell(nb, CODE_ID))
    assert "np.random.default_rng(SEED)" in demo, "демонстрация должна читать SEED лекции"
    assert not re.search(r"default_rng\(\s*\d", demo), "второй сид (литерал) в демонстрации"
    assert not re.search(r"(?<![\w.])rng\.", demo), "демонстрация читает глобальный rng лекции"


def test_env119_demo_reproduces_saved_output():
    """Закреплённое окружение: повторный расчёт кода демонстрации печатает тот же текст (и время в бюджете)."""
    import numpy
    import pandas
    import statsmodels
    import statsmodels.api as sm
    for name, version in (("numpy", numpy.__version__), ("pandas", pandas.__version__),
                          ("statsmodels", statsmodels.__version__)):
        want = _pinned(name)
        if version != want:
            pytest.skip(f"окружение не закреплено: {name} {version} != {want} — числа симуляции могут дрейфовать")
    nb = _nb()
    _, demo = _parts(_cell(nb, CODE_ID))
    stream = _stdout(_cell(nb, CODE_ID))
    k = RE_K.search(_j(_cell(nb, CODE_ID)["source"]))
    assert k, "в gen026 нет строки k = <целое>"
    ns = {"np": numpy, "pd": pandas, "sm": sm, "SEED": SEED_COURSE, "k": int(k.group(1))}
    buf = io.StringIO()
    t0 = time.perf_counter()
    with contextlib.redirect_stdout(buf):
        exec(compile(demo, f"{CODE_ID}#demo", "exec"), ns)
    elapsed = time.perf_counter() - t0
    print(f"\n[info] ENV-119 повторный расчёт демонстрации: {elapsed:.2f} с")
    assert elapsed < BUDGET_S, f"демонстрация дольше бюджета: {elapsed:.1f} с"
    rerun = buf.getvalue()
    assert HEADER in rerun, "повторный расчёт не напечатал заголовок демонстрации"
    assert rerun[rerun.index(HEADER):].rstrip("\n") == stream[stream.index(HEADER):].rstrip("\n")


# ---------------------------------------------------------------- 119.5 фигура и манифест
def test_env119_figure_unchanged_and_manifest_fresh():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    entry = [f for f in manifest["figures"] if f["cell"] == CODE_ID]
    assert len(entry) == 1, entry
    assert entry[0]["light_sha256"] == GEN026_SHA["light"], "светлая фигура gen026 изменилась"
    assert entry[0]["dark_sha256"] == GEN026_SHA["dark"], "тёмная фигура gen026 изменилась"
    digest = hashlib.sha256(NB.read_bytes()).hexdigest()
    assert manifest["notebook_sha256"] == digest, "манифест l16 устарел: пересоберите python figures/build.py --lesson 16 --force"
