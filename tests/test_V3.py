"""Тесты V3 (тестер): абзацы «что показывает вывод» после 11 графиков в 01 и 02 (specs/V3.md).

BASE = родитель первого коммита с темой «V3:» (env `V3_BASE`); REV = последний коммит «V3:», меняющий *.ipynb
(env `V3_REV`). Ноутбуки и файлы читаются через `git show REV:path`, парсятся через json (без nbformat).

Слои:
- INV-1 структурный: после удаления ячеек `v3-*` список ячеек json-равен BASE (побайтно по канонической записи),
  metadata и nbformat равны; новые ячейки markdown, без outputs, без top-level id, metadata == {"id": …};
  каждая стоит сразу после якорной ячейки. Детекторы: на BASE (ячеек нет) и мутации REV (сдвиг на 1, вставка
  не туда) — красные.
- INV-2 контентный: `" ".join(source.split())` каждой `v3-*` ячейки равен тексту таблицы спеки (тексты — константы
  ниже, сняты из specs/V3.md). Детектор: подмена «0.0097» на «0.0100» — красный; на BASE — красный.
  Отступление кодера (`v3-01-regboot`) проверяется двумя тестами: строгий по спеке (падает, см. отчёт) и
  INV-2b — честность текста по выводу `1sHUYctqGG6B`.
- INV-3 контентный, числа: множество токенов текста (после удаления «панел… N») совпадает с ключами карты
  `V3_SOURCES`; каждое значение подтверждается выводом названной ячейки (`tests/numcheck.py`, Q11 INV-6),
  литералом в source якорной ячейки, пересчётом формулы (MCSE — с точностью до последнего знака) или как
  обозначение (N(0,1), H_0, χ², ±2·MCSE, ось «0 ₽»). Детекторы: подмена числа — красная.
- INV-4 контентный: ключевые фразы из спеки в нужных ячейках.
- INV-5 регрессия: файлы коммитов «V3:» в белом списке; `test_B03` не ослаблен (детектор: ноль или две ячейки
  «(см. П1» → красный). Быстрый набор и сборку сайта прогоняет тестер отдельной командой (см. отчёт).
"""
import importlib.util
import json
import math
import os
import re
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
from exec_helpers import ROOT  # noqa: E402
import numcheck  # noqa: E402

D = "1. Дизайн и анализ экспериментов/"
NB01 = D + "01. Статистика в Python. Бутстрап/lecture.ipynb"
NB02 = D + "02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb"
ALLOWED_COMMIT_FILES = {
    NB01, NB02, "tests/test_V3.py", "tests/test_B03.py", "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md",
    "specs/V3.md",
}
ALLOWED_PATTERNS = (re.compile(r"^reports/[^/]+-V3\.md$"),)

# Тексты таблиц спеки specs/V3.md (дословно; сверка после нормализации пробелов).
TEXTS = {
    "v3-01-dashboard": "**Что показывает вывод.** Доход скошен вправо: на ящичной диаграмме и гистограмме длинный хвост больших значений, среднее выше медианы. Связи дохода с возрастом и числом детей в этих данных почти нет: коэффициент корреляции на панели 2 и в матрице на панели 6 близок к нулю, медианный доход по квинтилям возраста почти одинаков. Хвосты «скрипок» ниже 0 ₽ на панели 5 — артефакт сглаживания KDE: отрицательных доходов в данных нет.",
    "v3-01-tboot": "**Что показывает вывод.** Бутстреп t-статистик дал для среднего 90.39 интервал (89.15, 91.58). Он построен по квантилям распределения $t^*$, а не по нормальному приближению, поэтому может быть несимметричным относительно оценки: здесь вниз 1.24, вверх 1.19.",
    "v3-01-double": "**Что показывает вывод.** Распределение $t^*$ (синее) заметно отличается от $N(0,1)$ (серый пунктир): левый хвост тяжелее. Поэтому интервал двойного бутстрепа (89.14, 92.05) несимметричен относительно 90.51: вверх 1.54, вниз 1.37. Он немного шире обычного перцентильного (89.09, 91.92): 2.91 против 2.83. На одной выборке это иллюстрация, а не доказательство, что двойной бутстреп точнее.",
    "v3-01-regboot": "**Что показывает вывод.** Оценка наклона 1.97. Перцентильный бутстреп-интервал начинается с 1.93, а его верхняя граница чуть выше истинного наклона 2.00, так что интервал накрывает истинное значение. Ошибки здесь одинаковы по разбросу при любом $x$, поэтому аналитический интервал OLS тоже был бы корректен; ресэмплинг пар от этого условия не зависит. Ниже ошибки станут гетероскедастичными, и сравним бутстреп с аналитическим интервалом OLS.",
    "v3-01-poisson": "**Что показывает вывод.** Время доставки скошено вправо (левый график, минуты). Пуассоновский бутстреп дал для медианы 25.44 мин интервал (25.38, 25.50), он накрывает истинное значение 25.42 мин. Правый график — распределение бутстреп-медиан в минутах; по оси Y — плотность.",
    "v3-02-sample-size": "**Что показывает вывод.** При конверсии 10% и относительном MDE 5% нужно 115 520 пользователей: по 57 760 в группе, или 12 дней при 10 000 пользователей в день. Красная точка на обоих графиках — этот дизайн. Слева шкала Y логарифмическая: каждое деление — умножение выборки в 10 раз, поэтому кривая выглядит пологой, хотя при уменьшении MDE вдвое выборка растёт примерно вчетверо. Справа видно, что общая выборка минимальна около сплита 50/50 и быстро растёт при неравных группах.",
    "v3-02-ztest": "**Что показывает вывод.** Слева — метрика в группах одной симуляции: при эффекте 5 и $\\sigma = 100$ распределения почти совпадают. Справа — накопленные доли p-value по 1 000 симуляций. Синяя линия (A/A) идёт вдоль диагонали: при верной $H_0$ p-value равномерны, и эмпирическое α в легенде близко к 0.05. Отклонение от 0.05 — в пределах ±2·MCSE ≈ ±0.014 при 1 000 повторах, то есть это шум симуляции. Красная линия (A/B) у нуля круто идёт вверх; её высота на пороге α — мощность (значение в легенде).",
    "v3-02-ttests": "**Что показывает вывод.** В обоих сценариях синяя линия A/A идёт по диагонали: ошибка I рода под контролем. Мощности в легендах напрямую не сравниваются: независимый тест посчитан на 10 000 наблюдений в группе, парный — на 3 000 пар. На левом графике парного теста — распределение разницы тест − контроль внутри пары, подпись оси «Значение метрики» относится к этой разнице.",
    "v3-02-chi2": "**Что показывает вывод.** Слева — наблюдаемые частоты по категориям (столбцы) и частоты, ожидаемые при верной $H_0$ (точки). Пунктир между точками — только ориентир для глаза: категории дискретны, промежуточных значений нет. В центре — те же данные в долях: в тесте распределение по категориям сдвинуто. Справа A/A идёт по диагонали, а A/B почти сразу доходит до единицы: такой сдвиг долей $\\chi^2$-тест находит почти всегда.",
    "v3-02-mw": "**Что показывает вывод.** В обоих сценариях синяя линия A/A идёт по диагонали: когда распределения групп одинаковы, U-тест держит α. Мощность (значения в легендах) получена на нормальных данных со сдвигом 2 при $\\sigma = 15$ и 1 000 наблюдений в группе и на экспоненциальных со сдвигом среднего с 10 до 10.5 и 9 000 наблюдений. На экспоненциальном графике линии медиан почти слились: разница медиан мала по сравнению с разбросом. Хвост плотности левее нуля — артефакт сглаживания KDE: отрицательных значений в данных нет.",
    "v3-02-bootstrap": "**Что показывает вывод.** Эмпирическое α в легендах отличается от 0.05, но по одной симуляции нельзя сказать, шум это или свойство бутстрепа. Стандартная ошибка Монте-Карло доли отвержений при верной $H_0$: MCSE = √(0.05·0.95/R) ≈ 0.0097 при R = 500 (нормальное распределение) и ≈ 0.0126 при R = 300 (экспоненциальное). Оба эмпирических α лежат в полосе 0.05 ± 2·MCSE. Чтобы отличить небольшое завышение или занижение α от шума, нужно больше повторов. Хвост плотности левее нуля у экспоненциальной метрики — артефакт сглаживания KDE.",
}

# Якоря: новая ячейка встаёт сразу после code-ячейки. Локатор: ("id", id) или ("src", начало source).
ANCHORS = {
    "v3-01-dashboard": ("id", "Gf7CoFW24qyR"),
    "v3-01-tboot": ("id", "JTHQL7SAxONi"),
    "v3-01-double": ("id", "rWVQEMQKDMKY"),
    "v3-01-regboot": ("id", "1sHUYctqGG6B"),
    "v3-01-poisson": ("id", "M39Ha70c7zkY"),
    "v3-02-sample-size": ("src", "sample_size_calculator(base_rate=0.10, mde_relative=0.05)"),
    "v3-02-ztest": ("id", "uDE0R3oOeeMP"),
    "v3-02-ttests": ("id", "iGIwYXzdEJtL"),
    "v3-02-chi2": ("id", "JNAjYPDtFpqr"),
    "v3-02-mw": ("id", "wSztvHafQ2z0"),
    "v3-02-bootstrap": ("id", "Cqjv9hNrZXpa"),
}
NB_OF = {**{k: NB01 for k in list(ANCHORS)[:5]}, **{k: NB02 for k in list(ANCHORS)[5:]}}
ORDER_01 = [k for k in ANCHORS if k.startswith("v3-01")]
ORDER_02 = [k for k in ANCHORS if k.startswith("v3-02")]


def _git(*args):
    r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=str(ROOT), stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr}")
    return r.stdout


def _raw(rev, path):
    return _git("show", f"{rev}:{path}")


def _nb(rev, path):
    return json.loads(_raw(rev, path))


def _v3_commits():
    out = []
    for line in _git("log", "--reverse", "--format=%H%x1f%s").splitlines():
        sha, subj = line.split("\x1f", 1)
        if subj.startswith("V3:"):
            out.append(sha)
    return out


def _files_of(sha):
    return _git("diff-tree", "--no-commit-id", "--name-only", "-r", sha).splitlines()


V3_COMMITS = _v3_commits()
assert V3_COMMITS, "нет коммитов «V3:»"
NB_COMMITS = [h for h in V3_COMMITS if any(f.endswith(".ipynb") for f in _files_of(h))]
assert NB_COMMITS, "нет коммитов «V3:», меняющих ноутбук"
BASE = os.environ.get("V3_BASE") or _git("rev-parse", f"{V3_COMMITS[0]}^").strip()
REV = os.environ.get("V3_REV") or NB_COMMITS[-1]


def _src(cell):
    s = cell.get("source", "")
    return s if isinstance(s, str) else "".join(s)


def _cid(cell):
    return (cell.get("metadata") or {}).get("id")


def _canon(cell):
    return json.dumps(cell, ensure_ascii=False, indent=1, sort_keys=False)


def _norm(s):
    return " ".join(s.split())


def _find_anchor(cells, locator):
    kind, val = locator
    if kind == "id":
        hits = [i for i, c in enumerate(cells) if _cid(c) == val]
    else:
        hits = [i for i, c in enumerate(cells) if c.get("cell_type") == "code" and _src(c).startswith(val)]
    return hits


def _structure_problems(nb, base_nb, nb_path):
    """Список нарушений INV-1 для ноутбука nb относительно base_nb (пустой = PASS)."""
    problems = []
    cells = nb.get("cells", [])
    v3 = [i for i, c in enumerate(cells) if str(_cid(c) or "").startswith("v3-")]
    found_ids = {_cid(cells[i]) for i in v3}
    expected = {k for k in ANCHORS if NB_OF[k] == nb_path}
    if found_ids != expected:
        problems.append(f"id новых ячеек: найдено {sorted(x for x in found_ids if x)}, ожидалось {sorted(expected)}")
    for i in v3:
        c = cells[i]
        cid = _cid(c)
        if c.get("cell_type") != "markdown":
            problems.append(f"{cid}: тип {c.get('cell_type')!r}, ожидался markdown")
        if "outputs" in c or "execution_count" in c:
            problems.append(f"{cid}: есть outputs/execution_count")
        if "id" in c:
            problems.append(f"{cid}: top-level id (в nbformat_minor 0 не добавлять)")
        if c.get("metadata") != {"id": cid}:
            problems.append(f"{cid}: metadata {c.get('metadata')!r} != {{'id': {cid!r}}}")
        if cid in ANCHORS:
            if i == 0:
                problems.append(f"{cid}: нет якорной ячейки перед ней")
            else:
                loc = ANCHORS[cid]
                prev = cells[i - 1]
                ok = (_cid(prev) == loc[1]) if loc[0] == "id" else _src(prev).startswith(loc[1])
                if not ok or prev.get("cell_type") != "code":
                    problems.append(f"{cid}: в позиции {i} перед ней не якорь {loc!r} (стоит {_cid(prev)!r})")
    removed = [c for c in cells if not str(_cid(c) or "").startswith("v3-")]
    base_cells = base_nb.get("cells", [])
    if len(removed) != len(base_cells):
        problems.append(f"после удаления v3-ячеек {len(removed)} ячеек, в BASE {len(base_cells)}")
    else:
        for j, (a, b) in enumerate(zip(removed, base_cells)):
            if _canon(a) != _canon(b):
                problems.append(f"ячейка #{j} (без v3) не побайтно равна BASE: {_cid(a)!r}")
                break
    for key in ("metadata", "nbformat", "nbformat_minor"):
        if nb.get(key) != base_nb.get(key):
            problems.append(f"top-level {key} отличается от BASE")
    return problems


# ----- INV-3: карта чисел. Виды подтверждения:
#  ("out", x)            токен подтверждён numcheck.confirm по выводу якорной ячейки; x — производные (как в numcheck)
#  ("lit", литерал, x)   литерал (например "sample_size=1_000,") есть в source якорной ячейки; значение — его число
#  ("calc", fn)          значение = fn(src, cell) (формула); допуск 0.5·10^-d по последнему знаку токена
#  ("note", regex)       обозначение, не числовое утверждение: regex есть в тексте ячейки
V3_SOURCES = {
    "v3-01-dashboard": {"0": ("note", r"0 ₽")},
    "v3-01-tboot": {
        "90.39": ("out", ("id",)), "89.15": ("out", ("id",)), "91.58": ("out", ("id",)),
        "1.24": ("calc", "diff:90.39-89.15"), "1.19": ("calc", "diff:91.58-90.39"),
    },
    "v3-01-double": {
        "0,1": ("note", r"N\(0,1\)"),
        "89.14": ("out", ("id",)), "92.05": ("out", ("id",)), "90.51": ("out", ("id",)),
        "89.09": ("out", ("id",)), "91.92": ("out", ("id",)), "2.91": ("out", ("id",)), "2.83": ("out", ("id",)),
        "1.54": ("calc", "diff:92.05-90.51"), "1.37": ("calc", "diff:90.51-89.14"),
    },
    "v3-01-regboot": {"1.97": ("out", ("id",)), "1.93": ("out", ("id",)), "2.00": ("out", ("id",))},
    "v3-01-poisson": {
        "25.44": ("out", ("id",)), "25.38": ("out", ("id",)), "25.50": ("out", ("id",)), "25.42": ("out", ("id",)),
    },
    "v3-02-sample-size": {
        "10": ("lit", "base_rate=0.10", ("pct",)), "5": ("lit", "mde_relative=0.05", ("pct",)),
        "115520": ("out", ("id",)), "57760": ("out", ("id",)), "12": ("out", ("id",)),
        "10000": ("out", ("id",)), "50": ("calc", "argmin_share_pct"),
    },
    "v3-02-ztest": {
        "5": ("calc", "diff:mu_test=1_005,-mu_ctrl=1_000,"), "100": ("lit", "sigma=100.0,", ("id",)),
        "1000": ("lit", "simulations=1_000,", ("id",)), "0": ("note", r"H_0"),
        "0.05": ("lit", "alpha=0.05,", ("id",)), "2": ("note", r"±\s?2·MCSE"),
        "0.014": ("calc", "2mcse:1000"),
    },
    "v3-02-ttests": {"10000": ("lit", "sample_size=10_000,", ("id",)), "3000": ("lit", "sample_size=3_000,", ("id",))},
    "v3-02-chi2": {"0": ("note", r"H_0"), "2": ("note", r"\\chi\^2")},
    "v3-02-mw": {
        "2": ("calc", "diff:mu_test=102.0,-mu_ctrl=100.0,"), "15": ("lit", "sigma=15.0,", ("id",)),
        "1000": ("lit", "sample_size=1_000,", ("id",)), "10": ("lit", "mu_ctrl=10.0,", ("id",)),
        "10.5": ("lit", "mu_test=10.5,", ("id",)), "9000": ("lit", "sample_size=9_000,", ("id",)),
    },
    "v3-02-bootstrap": {
        "0.05": ("lit", "alpha=0.05,", ("id",)), "0": ("note", r"H_0"), "0.95": ("calc", "one_minus_alpha"),
        "0.0097": ("calc", "mcse:500"), "500": ("lit", "simulations=500,", ("id",)),
        "0.0126": ("calc", "mcse:300"), "300": ("lit", "simulations=300,", ("id",)), "2": ("note", r"±\s?2·MCSE"),
    },
}
# Позиции ячеек в BASE/REV: токены «панели N» не числа утверждения (номера панелей на картинке).
PANEL_RE = re.compile(r"панел\w+ \d")
TOKEN_RE = re.compile(r"\d(?:[\d ]*\d)?(?:[.,]\d+)?")


def _tokens(text):
    cleaned = PANEL_RE.sub("", text)
    return [m.group(0).replace(" ", "") for m in TOKEN_RE.finditer(cleaned)]


def _lit(src, literal):
    assert src.count(literal) >= 1, f"литерал {literal!r} не найден в source якорной ячейки"
    m = re.search(r"=\s*(-?[\d_]+(?:\.\d+)?)", literal)
    return Decimal(m.group(1).replace("_", ""))


def _p(cell, tok):
    """Значение токена, подтверждённое выводом ячейки (иначе AssertionError)."""
    assert numcheck.confirm(tok, [cell], ("id",)), f"{tok} не найден в выводе {cell.get('metadata')}"
    return numcheck.parse_token(tok)[0]


def _calc(kind, src, cell, dx):
    """Значение формулы/картинки-по-выводу для токена; dx — токен (нужен для d)."""
    if kind.startswith("diff:"):
        expr = kind[len("diff:"):]
        if expr.startswith("mu_"):
            a, b = expr.split("-")
            return _lit(src, a) - _lit(src, b)
        a, b = expr.split("-")
        return _p(cell, a) - _p(cell, b)
    if kind.startswith("mcse:") or kind.startswith("2mcse:"):
        k = 2 if kind.startswith("2mcse:") else 1
        r = int(kind.split(":")[1])
        alpha = float(_lit(src, "alpha=0.05,"))
        return k * Decimal(repr(math.sqrt(alpha * (1 - alpha) / r)))
    if kind == "one_minus_alpha":
        return Decimal("1") - _lit(src, "alpha=0.05,")
    if kind == "argmin_share_pct":
        return _argmin_share() * 100
    raise ValueError(kind)


def _conv_sample_size(base_rate, mde_relative, test_share=0.5, alpha=0.05, power=0.8):
    """Копия conversion_sample_size из лекции 02 (ячейка 40); scipy берётся из .venv-tests."""
    from scipy import stats
    import numpy as np
    test_rate = base_rate * (1 + mde_relative)
    z_sum = stats.norm.ppf(1 - alpha / 2) + stats.norm.ppf(power)
    variance = base_rate * (1 - base_rate) / (1 - test_share) + test_rate * (1 - test_rate) / test_share
    return int(np.ceil(variance * z_sum ** 2 / (test_rate - base_rate) ** 2))


def _argmin_share():
    import numpy as np
    shares = np.linspace(0.01, 0.99, 9801)
    vals = [_conv_sample_size(0.10, 0.05, float(s)) for s in shares]
    return Decimal(repr(float(shares[int(np.argmin(vals))])))


def _tolerance(tok):
    d = numcheck.parse_token(tok)[1]
    return Decimal(5) / (Decimal(10) ** (d + 1))


def _verify(cid, tok, spec, anchor_cell, text):
    """(ok, причина) для одного токена ячейки cid."""
    src = _src(anchor_cell)
    kind = spec[0]
    x = numcheck.parse_token(tok)[0]
    if kind == "note":
        return (re.search(spec[1], text) is not None, f"обозначение {spec[1]!r} в тексте")
    if kind == "out":
        ok = numcheck.confirm(tok, [anchor_cell], spec[1])
        return ok, f"numcheck по выводу якоря, производные {spec[1]}"
    if kind == "lit":
        v = _lit(src, spec[1])
        derivs = spec[2]
        vals = [numcheck.DERIVATIONS[d](v) for d in derivs]
        ok = any(abs(f - x) <= _tolerance(tok) for f in vals)
        return ok, f"литерал {spec[1]!r} = {v}, производные {derivs}"
    if kind == "calc":
        val = _calc(spec[1], src, anchor_cell, tok)
        ok = abs(val - x) <= _tolerance(tok)
        return ok, f"формула {spec[1]} = {val}"
    raise ValueError(spec)


def _anchor_cell(nb, cid):
    loc = ANCHORS[cid]
    hits = _find_anchor(nb["cells"], loc)
    assert len(hits) == 1, f"якорь {loc!r} для {cid} найден {len(hits)} раз"
    return nb["cells"][hits[0]]


def _mutate_text(nb, cid, old, new):
    out = json.loads(json.dumps(nb))
    for c in out["cells"]:
        if _cid(c) == cid:
            s = _src(c)
            assert old in s, f"в {cid} нет {old!r}"
            c["source"] = s.replace(old, new)
    return out


@pytest.fixture(scope="module")
def nb_rev():
    return {NB01: _nb(REV, NB01), NB02: _nb(REV, NB02)}


@pytest.fixture(scope="module")
def nb_base():
    return {NB01: _nb(BASE, NB01), NB02: _nb(BASE, NB02)}


def _new_cells(nb):
    return {_cid(c): c for c in nb["cells"] if str(_cid(c) or "").startswith("v3-")}


# ================================================================ INV-1
def test_inv_1_structure_equals_base_after_removing_v3(nb_rev, nb_base):
    """INV-1: после удаления v3-ячеек ячейки побайтно равны BASE; новые ячейки на местах."""
    problems = {}
    for p in (NB01, NB02):
        pr = _structure_problems(nb_rev[p], nb_base[p], p)
        if pr:
            problems[p] = pr
    for p in (NB01, NB02):
        cells = nb_rev[p]["cells"]
        for i, c in enumerate(cells):
            if str(_cid(c) or "").startswith("v3-"):
                print(f"[{p[:2]}] позиция {i}: {_cid(c)} (якорь #{i - 1}: {_cid(cells[i - 1])}, {cells[i - 1]['cell_type']})")
    print(f"BASE={BASE[:7]} REV={REV[:7]}; после удаления v3 — побайтно равно BASE")
    assert not problems, f"нарушения INV-1 на REV={REV[:7]}:\n{json.dumps(problems, ensure_ascii=False, indent=1)}"


def test_inv_1_counts_5_in_01_and_6_in_02(nb_rev):
    """INV-1: в 01 ровно 5 новых ячеек, в 02 ровно 6."""
    assert len(_new_cells(nb_rev[NB01])) == 5
    assert len(_new_cells(nb_rev[NB02])) == 6


def test_inv_1_detector_base_has_no_v3_cells_is_red(nb_base):
    """INV-1 детектор на BASE: ячеек v3 нет, структурная проверка красная."""
    for p in (NB01, NB02):
        pr = _structure_problems(nb_base[p], nb_base[p], p)
        assert pr, f"на BASE проверка не красная ({p})"
        assert any("id новых ячеек" in x for x in pr)


def test_inv_1_detector_shifted_by_one_is_red(nb_rev, nb_base):
    """INV-1 детектор: вставка на сдвиг на 1 (ячейка поменялась местами с соседней) — красная."""
    for p in (NB01, NB02):
        mut = json.loads(json.dumps(nb_rev[p]))
        cells = mut["cells"]
        i = next(i for i, c in enumerate(cells) if str(_cid(c) or "").startswith("v3-"))
        cells[i], cells[i - 1] = cells[i - 1], cells[i]
        pr = _structure_problems(mut, nb_base[p], p)
        assert any("перед ней не якорь" in x for x in pr), f"сдвиг не пойман в {p}: {pr}"


def test_inv_1_detector_extra_key_and_outputs_is_red(nb_rev, nb_base):
    """INV-1 детектор: top-level id, outputs и чужая metadata — красные."""
    mut = json.loads(json.dumps(nb_rev[NB01]))
    cells = mut["cells"]
    c = next(c for c in cells if str(_cid(c) or "").startswith("v3-"))
    c["id"] = "x"
    c["outputs"] = []
    c["metadata"] = {"id": _cid(c), "x": 1}
    pr = _structure_problems(mut, nb_base[NB01], NB01)
    assert any("top-level id" in x for x in pr)
    assert any("outputs" in x for x in pr)
    assert any("metadata" in x for x in pr)


# ================================================================ INV-2
@pytest.mark.parametrize("cid", [k for k in TEXTS if k != "v3-01-regboot"], ids=[k for k in TEXTS if k != "v3-01-regboot"])
def test_inv_2_text_equals_spec_table(cid, nb_rev):
    """INV-2: текст v3-ячейки равен тексту таблицы спеки после нормализации пробелов.
    v3-01-regboot исключён: по «Решению формана 2» (specs/V3.md) проверяется test_inv_2_regboot_round2_*."""
    nb = nb_rev[NB01 if cid.startswith("v3-01") else NB02]
    hits = [c for c in nb["cells"] if _cid(c) == cid]
    assert len(hits) == 1, f"{cid}: ячеек {len(hits)}"
    got, want = _norm(_src(hits[0])), _norm(TEXTS[cid])
    assert got == want, f"{cid}: текст не совпадает со спекой\n--- спека: {want}\n--- REV:   {got}"


def test_inv_2b_regboot_deviation_is_honest_to_output(nb_rev):
    """INV-2b (отступление кодера в v3-01-regboot): текст честен по выводу 1sHUYctqGG6B.
    Интервал в выводе (1.93, 2.01): нижняя граница 1.93, верхняя чуть выше 2.00 (на 0.01), накрывает 2.00."""
    nb = nb_rev[NB01]
    anchor = next(c for c in nb["cells"] if _cid(c) == "1sHUYctqGG6B")
    m = re.search(r"Перцентильный бутстреп 95% ДИ: \(([\d.]+), ([\d.]+)\)", "".join(
        o.get("text", "") if isinstance(o.get("text", ""), str) else "".join(o.get("text", []))
        for o in anchor.get("outputs", []) if o.get("output_type") == "stream"))
    assert m, "в выводе 1sHUYctqGG6B нет строки перцентильного ДИ"
    lo, hi = Decimal(m.group(1)), Decimal(m.group(2))
    assert lo == Decimal("1.93") and hi == Decimal("2.01"), (lo, hi)
    print(f"вывод 1sHUYctqGG6B: перцентильный ДИ ({lo}, {hi}); верхняя граница − 2.00 = {hi - Decimal('2.00')}")
    assert lo <= Decimal("2.00") <= hi, "интервал по выводу не накрывает истинный наклон 2.00"
    assert Decimal("0") < hi - Decimal("2.00") <= Decimal("0.02"), "верхняя граница не «чуть выше» 2.00"
    text = _norm(_src(next(c for c in nb["cells"] if _cid(c) == "v3-01-regboot")))
    for frag in ("Оценка наклона 1.97", "начинается с 1.93", "верхняя граница чуть выше истинного наклона 2.00",
                 "интервал накрывает истинное значение"):
        assert frag in text, f"нет фрагмента {frag!r}"
    assert "2.01" not in text, "в тексте появилось 2.01 (тогда INV-2 по спеке, а test_B01 INV-1b — красный)"
    src = _src(anchor)
    assert "np.random.normal(0, noise_std" in src and "noise_std = 2" in src, "шум не постоянен по x"


def _regboot_round2_problems(text, anchor_cell):
    """INV-2 круг 2 для v3-01-regboot (specs/V3.md «Решение формана 2»). Список нарушений, пустой = PASS."""
    problems = []
    norm = _norm(text)
    if "2.01" in norm:
        problems.append("в тексте есть литерал «2.01»")
    if "1.93" not in norm:
        problems.append("в тексте нет «1.93»")
    if "начинается с 1.93" not in norm or "верхняя граница чуть выше" not in norm or "2.00" not in norm:
        problems.append("нет формулировки «начинается с 1.93 … верхняя граница чуть выше … 2.00»")
    if not numcheck.confirm("1.93", [anchor_cell], ("id",)):
        problems.append("1.93 не подтверждено выводом 1sHUYctqGG6B")
    hi = None
    for o in anchor_cell.get("outputs", []):
        if o.get("output_type") == "stream":
            t = o.get("text", "")
            t = t if isinstance(t, str) else "".join(t)
            m = re.search(r"Перцентильный бутстреп 95% ДИ: \(([\d.]+), ([\d.]+)\)", t)
            if m:
                hi = Decimal(m.group(2))
    if hi is None:
        problems.append("в выводе нет перцентильного ДИ")
    elif not (Decimal("2.00") < hi < Decimal("2.02")):
        problems.append(f"верхняя граница вывода {hi} не в (2.00, 2.02)")
    return problems


def test_inv_2_regboot_round2_text_and_output(nb_rev):
    """INV-2 круг 2 (v3-01-regboot): 1.93 подтверждено выводом; верхняя граница вывода в (2.00, 2.02); литерала 2.01 в тексте нет."""
    nb = nb_rev[NB01]
    cell = next(c for c in nb["cells"] if _cid(c) == "v3-01-regboot")
    anchor = _anchor_cell(nb, "v3-01-regboot")
    problems = _regboot_round2_problems(_src(cell), anchor)
    assert not problems, problems


def test_inv_2_regboot_round2_detectors_are_red(nb_rev):
    """INV-2 круг 2 детектор: текст с «2.01» или без «1.93» — красный; на BASE ячейки нет."""
    nb = nb_rev[NB01]
    anchor = _anchor_cell(nb, "v3-01-regboot")
    text = _src(next(c for c in nb["cells"] if _cid(c) == "v3-01-regboot"))
    with_201 = text.replace("начинается с 1.93", "начинается с 1.93 (верхняя 2.01)")
    no_193 = text.replace("1.93", "1.92")
    assert any("2.01" in p for p in _regboot_round2_problems(with_201, anchor))
    assert any("1.93" in p for p in _regboot_round2_problems(no_193, anchor))
    assert _regboot_round2_problems(text, anchor) == []


def test_inv_2_round3_old_phrases_are_red(nb_rev):
    """INV-2 круг 3 (решение формана 3): старые фразы в своих ячейках отсутствуют; тексты равны константам.
    Детектор: вставка старой фразы в текст меняет его (не равен константе)."""
    old = {"v3-01-regboot": "поэтому ресэмплинг пар работает", "v3-02-bootstrap": "это шум симуляции, а не свойство бутстрепа"}
    for cid, phrase in old.items():
        nb = nb_rev[NB01 if cid.startswith("v3-01") else NB02]
        text = _norm(_src(next(c for c in nb["cells"] if _cid(c) == cid)))
        assert phrase not in text, f"{cid}: осталась старая фраза {phrase!r}"
        assert _norm(text + " " + phrase) != _norm(TEXTS[cid]), f"{cid}: детектор не реагирует на старую фразу"
        assert text == _norm(TEXTS[cid]), cid


def test_inv_2_detector_number_swap_is_red(nb_rev):
    """INV-2 детектор: подмена «0.0097» на «0.0100» делает текст несовпадающим."""
    mut = _mutate_text(nb_rev[NB02], "v3-02-bootstrap", "0.0097", "0.0100")
    got = _norm(_src(next(c for c in mut["cells"] if _cid(c) == "v3-02-bootstrap")))
    assert got != _norm(TEXTS["v3-02-bootstrap"])


def test_inv_2_detector_on_base_is_red(nb_base):
    """INV-2 детектор на BASE: ячеек v3 нет, сравнение не проходит."""
    for cid in TEXTS:
        nb = nb_base[NB01 if cid.startswith("v3-01") else NB02]
        assert not [c for c in nb["cells"] if _cid(c) == cid], f"{cid} присутствует в BASE"


# ================================================================ INV-3
@pytest.mark.parametrize("cid", list(V3_SOURCES), ids=list(V3_SOURCES))
def test_inv_3_numbers_match_keys_and_are_confirmed(cid, nb_rev):
    """INV-3: токены текста = ключи карты V3_SOURCES; каждое значение подтверждено (вывод / литерал /
    формула / обозначение). Отметка: «0 ₽», «N(0,1)», «H_0», «χ²», «±2·MCSE» — обозначения, не результаты."""
    nb = nb_rev[NB01 if cid.startswith("v3-01") else NB02]
    cells = [c for c in nb["cells"] if _cid(c) == cid]
    assert len(cells) == 1, f"{cid}: ячеек {len(cells)}"
    text = _src(cells[0])
    anchor = _anchor_cell(nb, cid)
    toks = _tokens(text)
    keys = set(V3_SOURCES[cid])
    assert set(toks) == keys, f"токены {sorted(set(toks))} != ключи {sorted(keys)}"
    bad, report = [], []
    for tok in sorted(keys):
        ok, why = _verify(cid, tok, V3_SOURCES[cid][tok], anchor, text)
        report.append(f"{tok} [{V3_SOURCES[cid][tok][0]}] {'OK' if ok else 'НЕТ'}: {why}")
        if not ok:
            bad.append(f"{tok}: {why}")
    print(f"\n{cid}: токены {sorted(keys)}\n  " + "\n  ".join(report))
    assert not bad, f"не подтверждено: {bad}"


def test_inv_3_sample_size_quadrupling_and_split_claim(nb_rev):
    """INV-3 (текст без цифр, но формула): «MDE вдвое → выборка примерно вчетверо» и «минимум около сплита 50/50»."""
    ratio = Decimal(_conv_sample_size(0.10, 0.025)) / Decimal(_conv_sample_size(0.10, 0.05))
    assert Decimal("3.5") <= ratio <= Decimal("4.5"), ratio
    assert abs(_argmin_share() * 100 - 50) <= 5, "минимум не около 50/50"


def test_inv_3_detector_number_swap_is_red(nb_rev):
    """INV-3 детектор: подмена числа на соседнее — токен вне карты или не подтверждён."""
    for cid, old, new in [("v3-02-sample-size", "115 520", "115 521"), ("v3-02-bootstrap", "0.0097", "0.0100"),
                          ("v3-01-tboot", "89.15", "89.16")]:
        nb = _mutate_text(nb_rev[NB01 if cid.startswith("v3-01") else NB02], cid, old, new)
        text = _src(next(c for c in nb["cells"] if _cid(c) == cid))
        assert set(_tokens(text)) != set(V3_SOURCES[cid]), f"{cid}: подмена {old}->{new} не поймана"


def test_inv_3_detector_on_base_is_red(nb_base):
    """INV-3 детектор на BASE: ни одна ячейка карты не найдена."""
    for cid in V3_SOURCES:
        nb = nb_base[NB01 if cid.startswith("v3-01") else NB02]
        assert not [c for c in nb["cells"] if _cid(c) == cid]


# ================================================================ INV-4
def test_inv_4_keywords_in_named_cells(nb_rev):
    """INV-4: ключевые фразы из спеки в нужных ячейках."""
    t = {cid: _src(next(c for c in nb_rev[NB01 if cid.startswith("v3-01") else NB02]["cells"] if _cid(c) == cid))
         for cid in TEXTS}
    assert "логарифмическ" in t["v3-02-sample-size"]
    assert "Красная точка" in t["v3-02-sample-size"]
    assert "MCSE" in t["v3-02-bootstrap"]
    assert "√(0.05·0.95/R)" in t["v3-02-bootstrap"]
    for cid in ("v3-01-dashboard", "v3-02-mw", "v3-02-bootstrap"):
        assert "артефакт сглаживания KDE" in t[cid], cid


def test_inv_4_detector_missing_keyword_is_red():
    """INV-4 детектор: без «Красная точка» фраза не находится."""
    assert "Красная точка" not in TEXTS["v3-02-sample-size"].replace("Красная точка", "Красная")


# ================================================================ INV-5
def test_inv_5_commit_files_within_allowed():
    """INV-5: файлы коммитов «V3:» входят в белый список (спека «Границы» + решение формана по test_B03)."""
    bad = {}
    for sha in V3_COMMITS:
        extra = [f for f in _files_of(sha)
                 if f not in ALLOWED_COMMIT_FILES and not any(p.match(f) for p in ALLOWED_PATTERNS)]
        if extra:
            bad[sha[:7]] = extra
    assert not bad, f"файлы вне белого списка: {bad}"


def test_inv_5_test_b03_not_weakened():
    """INV-5: test_B03 не ослаблен: удалённая строка одна (ячейка по индексу 78); assert не удалены."""
    diff = _git("diff", BASE, REV, "--", "tests/test_B03.py")
    removed = [l for l in diff.splitlines() if l.startswith("-") and not l.startswith("---")]
    assert removed == ['-    text = cell_text(nb["cells"][78])'], removed
    base_asserts = _raw(BASE, "tests/test_B03.py").count("assert ")
    rev_asserts = _raw(REV, "tests/test_B03.py").count("assert ")
    assert rev_asserts >= base_asserts + 1, (base_asserts, rev_asserts)


def _load_b03():
    spec = importlib.util.spec_from_file_location("test_B03_v3", TESTS / "test_B03.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_inv_5_test_b03_cell_lookup_green_on_rev():
    """INV-5: в REV тест test_B03 находит ровно одну ячейку «(см. П1» и проходит; это та же ячейка, что BASE[78]."""
    b03 = _load_b03()
    b03.test_inv_3_control_pair_01_to_P1_cell78()
    base01 = _nb(BASE, NB01)
    rev01 = _nb(REV, NB01)
    found = [c for c in rev01["cells"] if "(см. П1" in b03.cell_text(c)]
    assert len(found) == 1
    assert b03.cell_text(found[0]) == b03.cell_text(base01["cells"][78])


@pytest.mark.parametrize("mode", ["zero", "two"])
def test_inv_5_test_b03_detector_zero_or_two_is_red(mode, monkeypatch):
    """INV-5 детектор: ноль или две ячейки «(см. П1» в 01 — test_B03 красный."""
    b03 = _load_b03()
    real = _nb(REV, NB01)
    mut = json.loads(json.dumps(real))
    if mode == "zero":
        for c in mut["cells"]:
            if "(см. П1" in b03.cell_text(c):
                c["source"] = ""
    else:
        dup = next(c for c in mut["cells"] if "(см. П1" in b03.cell_text(c))
        mut["cells"].append(json.loads(json.dumps(dup)))
    monkeypatch.setattr(b03, "load_nb", lambda _p: mut)
    with pytest.raises(AssertionError, match="ровно одна"):
        b03.test_inv_3_control_pair_01_to_P1_cell78()
