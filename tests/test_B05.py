"""Тесты B05: лекция 10 (futility). INV-1…INV-7 из specs/B05.md.

Объект проверки — `1. Дизайн и анализ экспериментов/10. Futility-анализ/lecture.ipynb` на HEAD
и (для детектора INV-1) на родителе коммита c84aa6c.

Правила тестов:
- ноутбук парсится через json.loads(path.read_text(encoding='utf-8')); nbformat только для
  исполнения в INV-6 (nbclient требует nbformat);
- core-ячейки (тег `core`) исполняются в подпроцессе, где импорт plotly, ipywidgets, tqdm,
  widgetsnbextension, comm блокирован, а сокетные соединения вне loopback запрещены;
- тяжёлые проверки (inflation_factor ~60 с, oc на 50 000 путей, исполнение всего ноутбука)
  помечены `@pytest.mark.slow` и выполняются, а не пропускаются.
"""
import json
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from exec_helpers import execute_notebook
from exec_helpers import NOTEBOOK_BACKEND

ROOT = Path(__file__).resolve().parents[1]
C1_NAME = "1. Дизайн и анализ экспериментов"
LESSON_DIR = f"{C1_NAME}/10. Futility-анализ"
NB = f"{LESSON_DIR}/lecture.ipynb"
LESSON_README = f"{LESSON_DIR}/README.md"
COURSE_README = f"{C1_NAME}/README.md"
PLAN = "PLAN.md"  # в репозитории PLAN Курса I лежит в корне, как и в test_B02.py
B05_COMMIT = "c84aa6c"
B05_PARENT = B05_COMMIT + "^"

# ---------------------------------------------------------------- общие хелперы
def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", check=True).stdout


def _blob(rev, rel):
    return (ROOT / rel).read_text(encoding="utf-8") if rev is None else _git("show", f"{rev}:{rel}")


def _nb(rev=None):
    return json.loads(_blob(rev, NB))


def _text(x):
    return "".join(x) if isinstance(x, list) else (x or "")


def _src(cell):
    return _text(cell.get("source"))


def _cid(cell):
    return cell.get("id") or (cell.get("metadata") or {}).get("id")


def _cells(nb, typ):
    return [c for c in nb["cells"] if c.get("cell_type") == typ]


def _md_cells(nb):
    return [(_cid(c), _src(c)) for c in _cells(nb, "markdown")]


def _tags(cell):
    return (cell.get("metadata") or {}).get("tags") or []


_SCRIPT = re.compile(r"<script\b.*?</script>", re.S | re.I)


def _outputs_text(nb):
    """Выводы code-ячеек: stream.text, execute_result/display_data text/plain и text/html.

    Plotly JSON (application/vnd.plotly.v1+json), bdata и содержимое <script> в text/html
    не включаются. text/plain у FigureWidget — тоже repr с данными графика, его пропускаем.
    """
    parts = []
    for c in _cells(nb, "code"):
        for o in c.get("outputs", []) or []:
            if o.get("output_type") == "stream":
                parts.append(_text(o.get("text")))
            elif o.get("output_type") in ("execute_result", "display_data"):
                d = o.get("data", {}) or {}
                if "text/plain" in d:
                    t = _text(d["text/plain"])
                    if not re.match(r"\s*(FigureWidget|Figure)\(", t):
                        parts.append(t)
                if "text/html" in d:
                    parts.append(_SCRIPT.sub(" ", _text(d["text/html"])))
    return "\n".join(parts)


def _cell_output_text(nb, cid):
    cell = [c for c in _cells(nb, "code") if _cid(c) == cid]
    assert len(cell) == 1, f"ячейка {cid}: найдено {len(cell)}"
    return _outputs_text({"cells": cell})


# ---------------------------------------------------------------- INV-1: детектор «текст ⊂ выводы»
# Числа из markdown, которые проверяются по выводам. Константа ALLOWED — исключения спеки:
# не больше 12 значений, у каждого комментарий; допустимы только входные параметры дизайна и
# нормативные пороги (см. PERMITTED_EXC). Вычисленный результат в ALLOWED — провал.
# Исключений не понадобилось: на HEAD все 78 контролируемых чисел находятся в выводах без них.
# Допустимые кандидаты (спека, INV-1): входные параметры дизайна и нормативные пороги. Если на
# будущем HEAD число не найдётся, добавлять сюда только с категорией «(а)» или «(б)» и комментарием.
ALLOWED = {}
PERMITTED_EXC = {0.05, 0.2, 0.15, 0.8, 0.1, 0.3, 5, 20, 30, 50}

MATH_BLOCK = re.compile(r"\$\$.*?\$\$|\$[^$\n]+?\$", re.S)
APPROX = re.compile(r"(?:\\approx|≈)\s*\$?\s*([-−]?\d+(?:\.\d+)?)")
HEADING = re.compile(r"(?m)^#+.*$")
LINK_PATH = re.compile(r"\.\./[^\s)\]]*")
SECTION_REF = re.compile(r"(?:раздел\w*|разд\.|§|п\.)[^\d\n]{0,7}?\d+(?:\.\d+)+")
TRIPLE = re.compile(r"\d+\.\d+\.\d+")
NUM_TOKEN = re.compile(r"(?<![\w.,])([-−]?\d+(?:[.,]\d+)?)(\s?(?:%|п\.п\.))?")
NUM_OUT = re.compile(r"-?\d+(?:\.\d+)?(?:e-?\d+)?")


def _controlled_tokens(md):
    """Контролируемые числа markdown: список (текст, значение, число знаков после запятой)."""
    md = md.replace("{,}", ".")
    md = HEADING.sub(" ", md)
    md = LINK_PATH.sub(" ", md)
    forced = []
    for m in MATH_BLOCK.finditer(md):
        for a in APPROX.finditer(m.group(0)):
            num = a.group(1).replace("−", "-")
            d = len(num.split(".")[1]) if "." in num else 0
            forced.append((a.group(1), float(num), d))
    md = MATH_BLOCK.sub(" ", md)
    md = SECTION_REF.sub(" ", md)
    md = TRIPLE.sub(" ", md)
    out = list(forced)
    for m in NUM_TOKEN.finditer(md):
        raw, pct = m.group(1), m.group(2)
        norm = raw.replace("−", "-").replace(",", ".")
        if "." in norm:
            d = len(norm.split(".")[1])
        elif pct:
            d = 0
        else:
            continue  # целое без % и п.п. не контролируется
        out.append((raw, float(norm), d))
    return out


def _output_pool(nb):
    return [float(x) for x in NUM_OUT.findall(_outputs_text(nb))]


def _matches(x, d, pool):
    tol = 0.5 * 10 ** (-d) + 1e-12
    return any(abs(x - y) <= tol or abs(x - 100 * y) <= tol for y in pool)


# ---------------------------------------------------------------- Q29: названные ячейки-источники
# Ключ — (id markdown-ячейки, число в том виде, в каком его выдаёт _controlled_tokens: raw); значение — id
# code-ячеек, чей вывод печатает величину, о которой говорит фраза (правило — specs/Q29.md, tests/README.md).
# Подтверждающий текст для ключа — выводы ТОЛЬКО названных ячеек; компаратор — прежний _matches.
Q29_SOURCES = {
    # b14-demo-md: демонстрация сценария Б14 (вывод b14-demo) и сверка с функциями лекции (вывод b14-check)
    ("b14-demo-md", "0.3"): ("b14-demo",),
    ("b14-demo-md", "1236.5"): ("b14-demo",),
    ("b14-demo-md", "0.15"): ("b14-demo",),
    ("b14-demo-md", "−1.500"): ("b14-demo",),
    ("b14-demo-md", "0.2022"): ("b14-demo",),
    ("b14-demo-md", "2.744"): ("b14-demo",),
    ("b14-demo-md", "0.9776"): ("b14-demo",),
    ("b14-demo-md", "5.48"): ("b14-demo",),
    ("b14-demo-md", "33.02"): ("b14-demo",),
    ("b14-demo-md", "2.527"): ("b14-demo",),
    ("b14-demo-md", "2.602"): ("b14-demo",),
    ("b14-demo-md", "2.486"): ("b14-demo",),
    ("b14-demo-md", "0.197087"): ("b14-check",),
    ("b14-demo-md", "2.486475"): ("b14-check",),
    ("b14-demo-md", "−1.475949"): ("b14-check",),
    ("b14-demo-md", "2.621528"): ("b14-check",),
    ("b14-demo-md", "0.300038"): ("b14-check",),
    ("b14-demo-md", "0.966420"): ("b14-check",),
    # мощность без инфляции «в ячейке проверки ниже»
    ("6_EN73xFVmBi", "76,9"): ("code-inflation-check",),
    # md-inflation: R — code-inflation; мощность, futility-стопы, зазор, MC-ошибка, ошибка I рода — code-inflation-check
    ("md-inflation", "1.118"): ("code-inflation",),
    ("md-inflation", "19,8"): ("code-inflation-check",),
    ("md-inflation", "76,9"): ("code-inflation-check",),
    ("md-inflation", "3,3"): ("code-inflation-check",),
    ("md-inflation", "80,1"): ("code-inflation-check",),
    ("md-inflation", "0,2"): ("code-inflation-check",),
    ("md-inflation", "5,0"): ("code-inflation-check",),
    # ec4881ec: результаты PPoS со скептическим prior — таблица сравнения методов code-033;
    # «против 5.0%» — номинальный α, его печатает Design(alpha=0.05) в code-003
    ("ec4881ec", "40.8"): ("code-033",),
    ("ec4881ec", "19.1"): ("code-033",),
    ("ec4881ec", "58.5"): ("code-033",),
    ("ec4881ec", "2.7"): ("code-033",),
    ("ec4881ec", "5.0"): ("code-003",),
    # «вывод ячейки ниже»: экономия на диагонали — code-heatmap, потеря мощности — code-powerloss-heatmap
    ("394a75e0", "2,3"): ("code-heatmap",),
    ("394a75e0", "5,0"): ("code-heatmap",),
    ("1875c353", "1,1"): ("code-powerloss-heatmap",),
    ("1875c353", "24,5"): ("code-powerloss-heatmap",),
    # ba982c5b (binding против non-binding, ENV-42c): α со стопом и без него — обе строки code-025
    ("ba982c5b", "0,0501"): ("code-025",),
    ("ba982c5b", "0,0450"): ("code-025",),
    ("ba982c5b", "0,0507"): ("code-025",),
    ("ba982c5b", "0,0566"): ("code-025",),
    # md-031 (итоги раздела 4)
    ("md-031", "1.118"): ("code-inflation",),
    ("md-031", "0.005"): ("code-019",),
    ("md-031", "1.74"): ("code-025",),
    ("md-031", "1.84"): ("code-025",),
    ("md-031", "0.057"): ("code-025",),
    ("md-031", "100"): ("code-033",),  # «по 100% информации» и «100% у фиксированного теста» — оба про code-033
    ("md-031", "15"): ("code-035",),  # γ = 0.15 сквозного примера
    ("md-031", "78,5"): ("code-033",),
    ("md-031", "78,1"): ("code-033",),
    ("md-031", "75,0"): ("code-033",),
    ("md-031", "74,3"): ("code-033",),
    ("md-031", "5"): ("code-003",),  # «FPR не выше 5%» — номинальный α (Design); второе вхождение — в Q29_PARAMS
    ("md-031", "40,8"): ("code-033",),
    ("md-031", "19,4"): ("code-033",),
    ("md-031", "58,5"): ("code-033",),
    ("md-031", "21,5"): ("code-033-derived",),
    ("md-031", "80,0"): ("code-033",),
    ("md-031", "0,045"): ("code-025",),
    ("md-031", "0,05"): ("code-003",),
    ("md-031", "0,01"): ("code-025",),
    ("md-031", "4,8"): ("code-033",),
    ("md-031", "5,0"): ("code-033",),
    ("md-031", "2,7"): ("code-033",),
    ("md-031", "78,6"): ("code-033",),
    ("md-031", "0,5"): ("code-033-derived",),
    ("md-031", "1,9"): ("code-033-derived",),
    ("md-031", "25,7"): ("code-033-derived",),
    ("md-031", "77,6"): ("code-033",),
    ("md-031", "94,1"): ("code-028",),
    ("md-031", "58,9"): ("code-028",),
    ("md-031", "19,7"): ("code-028",),
    ("md-031", "68,9"): ("code-028",),
    # md-037 (резюме лекции)
    ("md-037", "1.118"): ("code-inflation",),
    ("md-037", "1.74"): ("code-025",),
    ("md-037", "1.84"): ("code-025",),
    ("md-037", "0,057"): ("code-025",),
    ("md-037", "94,1"): ("code-028",),
    ("md-037", "58,9"): ("code-028",),
    ("md-037", "4,8"): ("code-033",),
    ("md-037", "1,9"): ("code-033-derived",),
    ("md-037", "78,1"): ("code-033",),
    ("md-037", "80,0"): ("code-033",),
    ("md-037", "74,3"): ("code-033",),
    ("md-037", "78,5"): ("code-033",),
    ("md-037", "75,0"): ("code-033",),
    ("md-037", "58,5"): ("code-033",),
    ("md-037", "40,8"): ("code-033",),
    ("md-037", "55,5"): ("code-033",),
    ("md-037", "0,5"): ("code-033-derived",),
}

# Ключи, которые своя названная ячейка-источник не подтверждает, но которые заклассифицированы явно (specs/Q32.md,
# tests/README.md): design_param — входной параметр дизайна (литерал в source названной ячейки, выводом не печатается),
# norm — норматив/рекомендация курса, illustration — гипотетический пример / качественная точка «≈».
# q29_check не отвергает ключ из Q29_PARAMS, которого нет в Q29_SOURCES; структуру, категории и якоря
# проверяет q29_params_errors в test_Q29.py.
Q29_PARAMS = {
    ("md-031", "30"): {
        "category": "design_param",
        "why": ("первый взгляд расписания раздела 3 — доля информации t₁ = 0.3; вход задан литералом в code-033 "
                "(np.linspace(0.3, 1.0, K)), выводом не печатается"),
        "anchors": ("с 30% по 100% информации",),
        "source": ("code-033",),
        "literal": "0.3",
    },
    ("md-031", "50"): {
        "category": "norm",
        "why": ("рекомендация «первый futility-взгляд не раньше 30–50% информации» — норматив курса "
                "(качественное обоснование в разделе 1.2.2), не вычисляется; повторена в чек-листе"),
        "anchors": ("futility-взгляд — не раньше 30–50% информации", "futility-взгляд не раньше 30–50% информации,"),
    },
    ("md-031", "20"): {
        "category": "norm",
        "why": ("верхняя граница типичного диапазона γ ∈ [0.10; 0.20] — норматив, не вычисляется; "
                "слайдер code-035 показывает влияние γ, число 20 не печатает"),
        "anchors": ("Выше 20% правило становится агрессивным",),
    },
    ("065a0ed6", "1"): {
        "category": "illustration",
        "why": ("качественные значения разбора карт — ASN_eff/N_max ≈ 1 под H₀ и точка θ ≈ 1: иллюстрация "
                "формы карты; asn_eff под H₀ не печатается"),
        "anchors": (r"\mathrm{ASN}_{\text{eff}}\approx1", r"\theta\approx1"),
    },
    ("065a0ed6", "5"): {
        "category": "illustration",
        "why": ("θ ≈ 5 — иллюстративная точка рассуждения о цене futility-стопа (вне сетки карты, θ ≤ 4.5), "
                "не вычисляется"),
        "anchors": (r"\theta\approx5",),
    },
    ("md-031", "5"): {
        "category": "norm",
        "why": ("нижняя граница типичного диапазона γ («ниже 5% экономии почти нет») — норматив, не вычисляется; "
                "первое вхождение «FPR не выше 5%» подтверждено code-003"),
        "anchors": ("Ниже 5% экономии почти нет",),
    },
}

# ENV-68: идентификаторы источников (DOI/arXiv/zbMATH/ACM) — десятичные фрагменты URL в markdown-ссылках. Это не величины:
# не вычисляются и выводом не печатаются. Ключ — как в Q29_SOURCES; anchors — URL-ссылки ячейки (по одной на вхождение токена).
Q29_IDENTIFIERS = {
    ("l10-sources", "10.1201"):   {"kind": "doi",    "anchors": ("https://doi.org/10.1201/9780367805326",)},
    ("l10-sources", "0543.62059"): {"kind": "zbmath", "anchors": ("https://zbmath.org/pdf/0543.62059.pdf",)},
    ("l10-sources", "10.1007"):   {"kind": "doi",    "anchors": ("https://doi.org/10.1007/978-0-387-44970-8",
                                                                  "https://doi.org/10.1007/978-3-319-32562-0")},
}
IDENT_KINDS = ("doi", "arxiv", "zbmath", "acm")
IDENT_KIND_RX = {  # kind → хост/путь URL, которому якорь обязан соответствовать
    "doi": r"doi\.org/10\.\d{4,9}/",
    "arxiv": r"arxiv\.org/(?:abs|pdf)/\d{4}\.\d{4,5}",
    "zbmath": r"zbmath\.org/",
    "acm": r"dl\.acm\.org/doi/",
}
MD_URL = re.compile(r"\]\((https?://[^\s)]+)\)")


def _md_urls(md):
    """URL markdown-ссылок ячейки: `[текст](https?://…)`, в порядке появления."""
    return MD_URL.findall(md)


def q29_identifiers_errors(nb, identifiers):
    """Все ошибки реестра Q29_IDENTIFIERS (пустой список — корректен; ENV-184). Запись (cid, raw) → {kind, anchors}:
    cid — md-ячейка, raw — её контролируемый токен (иначе «токен не контролируемый»); якорей ровно столько, сколько
    вхождений токена в ячейке; каждый якорь — URL markdown-ссылки этой ячейки, встречается ровно один раз и содержит
    raw по границам числа `(?<![\\d.,])raw(?!\\d)`; kind ∈ IDENT_KINDS и хост/путь якоря соответствует ему
    (IDENT_KIND_RX); ключ не в Q29_SOURCES и не в Q29_PARAMS (у ключа один статус). Ошибки собираются списком, не первая."""
    errors = []
    md_by_id = dict(_md_cells(nb))
    for key, rec in identifiers.items():
        where = f"{key!r}"
        if not (isinstance(key, tuple) and len(key) == 2 and all(isinstance(p, str) for p in key)):
            errors.append(f"{where}: ключ — не пара (id md-ячейки, raw)")
            continue
        cid, raw = key
        if not isinstance(rec, dict):
            errors.append(f"{where}: запись не dict")
            continue
        md = md_by_id.get(cid)
        if md is None:
            errors.append(f"{where}: нет markdown-ячейки {cid!r}")
        tokens = [t[0] for t in _controlled_tokens(md)] if md is not None else []
        if md is not None and raw not in tokens:
            errors.append(f"{where}: токен {raw!r} не контролируемый (_controlled_tokens ячейки {cid!r} его не извлекает)")
        anchors = rec.get("anchors")
        if not (isinstance(anchors, tuple) and anchors and all(isinstance(a, str) and a for a in anchors)):
            errors.append(f"{where}: anchors — не непустой кортеж непустых строк")
            anchors = ()
        if len(set(anchors)) != len(anchors):
            errors.append(f"{where}: повтор якоря в anchors (по одной ссылке на вхождение токена)")
        n_occ = tokens.count(raw)
        if anchors and len(anchors) != n_occ:
            errors.append(f"{where}: якорей {len(anchors)} != вхождений {n_occ}")
        urls = _md_urls(md) if md is not None else []
        for a in anchors:
            n = urls.count(a)
            if n != 1:
                errors.append(f"{where}: якорь {a!r} — не URL-ссылка ячейки {cid!r} (в markdown-ссылках встречается {n} раз, нужно 1)")
                continue
            if not re.search(r"(?<![\d.,])" + re.escape(raw) + r"(?!\d)", a):
                errors.append(f"{where}: в якоре {a!r} нет токена {raw!r} по границам числа")
        kind = rec.get("kind")
        if kind not in IDENT_KINDS:
            errors.append(f"{where}: kind {kind!r} вне набора {IDENT_KINDS}")
        else:
            errors += [f"{where}: kind {kind!r} не соответствует якорю {a!r} (нет {IDENT_KIND_RX[kind]})"
                       for a in anchors if not re.search(IDENT_KIND_RX[kind], a)]
        if key in Q29_SOURCES or key in Q29_PARAMS:
            errors.append(f"{where}: ключ уже в Q29_SOURCES/Q29_PARAMS — пересечение реестров (у ключа один статус)")
    return errors


def _q29_code_output_text(nb, ids):
    """Выводы code-ячеек с id из ids (тот же отбор, что в _outputs_text)."""
    return _outputs_text({"cells": [c for c in _cells(nb, "code") if _cid(c) in ids]})


def q29_keys(nb):
    """Контролируемые ключи (id md-ячейки, raw) после обходного пути ALLOWED, в порядке появления. Ключи Q29_PARAMS и
    Q29_IDENTIFIERS (ENV-68) входят в список наравне с ключами Q29_SOURCES — классификация в test_inv_1 и q29_check."""
    keys = []
    for cid, md in _md_cells(nb):
        for raw, x, d in _controlled_tokens(md):
            if any(abs(x - v) < 1e-12 for v in ALLOWED):
                continue
            if (cid, raw) not in keys:
                keys.append((cid, raw))
    return keys


def _identifiers_accepted(nb):
    """Ключи Q29_IDENTIFIERS, чья запись проходит q29_identifiers_errors на этом ноутбуке (ENV-68)."""
    return {key for key, rec in Q29_IDENTIFIERS.items() if not q29_identifiers_errors(nb, {key: rec})}


def q29_check(nb, sources, params=None):
    """Отвергнутые ключи: токен без ключа в sources (если нет записи в params или проходящей записи в Q29_IDENTIFIERS)
    или не подтверждённый выводами названных ячеек (_matches). Порядок: обходной путь ALLOWED (в q29_keys) →
    Q29_IDENTIFIERS (ENV-68: по ключу; пропущен только когда запись проходит q29_identifiers_errors на этом ноутбуке,
    от params не зависит) → Q29_PARAMS (по ключу) → Q29_SOURCES."""
    if params is None:
        params = Q29_PARAMS
    bad = []
    ident_ok = _identifiers_accepted(nb)
    for cid, md in _md_cells(nb):
        for raw, x, d in _controlled_tokens(md):
            if any(abs(x - v) < 1e-12 for v in ALLOWED):
                continue
            key = (cid, raw)
            if key in bad:
                continue
            if key in Q29_IDENTIFIERS:
                if key not in ident_ok:
                    bad.append(key)
                continue
            if key in params and key not in sources:
                continue
            if key not in sources:
                bad.append(key)
                continue
            pool = [float(v) for v in NUM_OUT.findall(_q29_code_output_text(nb, set(sources[key])))]
            if not _matches(x, d, pool):
                bad.append(key)
    return bad


def _q29_info(nb, sources):
    """Сколько ключей подтверждалось бы и чужой (не названной) ячейкой — то, что принимал общий пул."""
    by_key = {}
    for cid, md in _md_cells(nb):
        for raw, x, d in _controlled_tokens(md):
            by_key.setdefault((cid, raw), (x, d))
    code_ids = [_cid(c) for c in _cells(nb, "code")]
    foreign = 0
    for key, ids in sources.items():
        if key not in by_key:
            continue
        x, d = by_key[key]
        others = [i for i in code_ids if i not in ids]
        if _matches(x, d, [float(v) for v in NUM_OUT.findall(_q29_code_output_text(nb, set(others)))]):
            foreign += 1
    print(f"\n[info] Q29 test_B05.py: ключей {len(sources)}, из них в пуле подтверждались и чужой ячейкой {foreign}")


def test_inv_1_markdown_numbers_found_in_outputs_on_head():
    """INV-1 (контентный; Q29): каждое контролируемое число markdown подтверждается выводом своей названной
    ячейки-источника (Q29_SOURCES), заклассифицировано в Q29_PARAMS или записано в Q29_IDENTIFIERS как идентификатор
    источника (ENV-68); карта полна; неподтверждённых нет."""
    nb = _nb()
    _q29_info(nb, Q29_SOURCES)
    keys = q29_keys(nb)
    clean = {k for k in Q29_PARAMS if k not in Q29_SOURCES}
    have = set(Q29_SOURCES) | clean | set(Q29_IDENTIFIERS)
    missing = [k for k in keys if k not in have]
    extra = [k for k in have if k not in keys]
    assert not missing and not extra, (f"карта Q29_SOURCES ∪ Q29_PARAMS ∪ Q29_IDENTIFIERS неполна: нет ключей {missing}; "
                                       f"лишние {extra}")
    bad = q29_check(nb, Q29_SOURCES)
    assert bad == [], (f"числа текста: нет источника, нет записи в Q29_PARAMS и нет проходящей валидатор записи "
                       f"в Q29_IDENTIFIERS: {sorted(set(bad))}")


def test_inv_1_allowed_exceptions_are_minimal_and_documented():
    """INV-1: исключений не больше 12, каждое с комментарием и категорией (а) или (б);
    значение — только входной параметр или нормативный порог (вычисленное в ALLOWED — провал)."""
    assert len(ALLOWED) <= 12, f"исключений {len(ALLOWED)} > 12"
    for v, why in ALLOWED.items():
        assert why.strip(), f"у исключения {v} нет комментария"
        assert why.startswith("(а)") or why.startswith("(б)"), f"у исключения {v} нет категории: {why}"
        assert v in PERMITTED_EXC, f"исключение {v} не входной параметр и не порог; вычисленное значение в ALLOWED — провал"


def test_inv_1_detector_finds_mismatches_on_parent_of_b05():
    """INV-1: на родителе c84aa6c детектор находит хотя бы одно ненайденное число."""
    parent = _nb(B05_PARENT)
    bad = q29_check(parent, Q29_SOURCES)
    assert bad, "на родителе B05 детектор не нашёл расхождений: детектор не работает"
    print(f"\nродитель {B05_PARENT}: ненайденных чисел = {len(bad)}; примеры: {bad[:8]}")


# ---------------------------------------------------------------- INV-2: CP возрастает по θ
THETA0 = re.compile(r"(?:\\theta|θ)\s*=\s*0(?![\d.,])")
FORBID_THETA0_CP = re.compile(r"редко останавлива|почти никогда не останавлива|консерватив|осторожн")
SENT_SPLIT = re.compile(r"(?<=[.!?])\s+|\n+")
# блок выбора θ для CP: <summary>Какое $\theta$ подставить</summary> … </details>
CHOICE_BLOCK = re.compile(r"<summary>\s*Какое\s+(?:\$\\theta\$|θ)\s+подставить\s*</summary>(.*?)</details>", re.S)


def _sentences(text):
    return [s for s in SENT_SPLIT.split(text) if s and s.strip()]


def test_inv_2_markdown_theta0_cp_is_aggressive_not_conservative():
    """INV-2 (контентный): про CP при θ=0 текст не говорит «консервативно/редко останавливает».

    Область: предложения с θ=0 и «CP» в любом месте, и все предложения блока «Какое θ подставить»
    (он обязан существовать — иначе тест проходил бы пусто)."""
    nb = _nb()
    bad = []
    has_aggressive = False
    choice_blocks = 0
    for cid, text in _md_cells(nb):
        scope_choice = [m.group(1) for m in CHOICE_BLOCK.finditer(text)]
        choice_blocks += len(scope_choice)
        choice_sents = {s for blk in scope_choice for s in _sentences(blk)}
        for s in _sentences(text):
            if THETA0.search(s) and "агрессивн" in s:
                has_aggressive = True
            in_choice = s in choice_sents
            if THETA0.search(s) and ("CP" in s or in_choice) and FORBID_THETA0_CP.search(s):
                bad.append((cid, s.strip()[:160]))
    assert choice_blocks >= 1, "нет блока «Какое θ подставить» в markdown"
    assert not bad, f"предложения про CP при θ=0 с недопустимой характеристикой: {bad}"
    assert has_aggressive, "нет предложения с θ=0 и «агрессивн»"
    # сверх буквы спеки (усиление): ни одно предложение с θ=0 во всём markdown не называет правило
    # «консервативным/редко останавливающим»; §4.5 («θ=0 даёт слишком осторожное правило…») без слова CP
    strict = [(cid, s.strip()[:160]) for cid, text in _md_cells(nb) for s in _sentences(text)
              if THETA0.search(s) and FORBID_THETA0_CP.search(s)]
    assert not strict, f"θ=0 рядом с «осторожн/консерватив/редко останавлива»: {strict}"
    all_md = "\n".join(t for _, t in _md_cells(nb))
    for phrase in ("консервативно, редко останавливает", "слишком осторожное правило"):
        assert phrase not in all_md, f"исходная формулировка осталась: «{phrase}»"


# ---------------------------------------------------------------- INV-3: нет безусловной «гарантии β»
FORBID_II = [
    r"контролир\w* ошибк\w* II рода",
    r"гаранти\w*[^.]{0,40}(мощност|II рода|\\beta)",
    r"ошибк\w* II рода\s*\$?\\le\s*\\beta",
    r"II рода по построению",
    r"немного увеличьте",
]
II_EXCEPTION = re.compile(r"в R раз|R раз|инфляц")
SE_INV3 = 0.80 - 3 * math.sqrt(0.16 / 50000)  # 0.7946…, граница из спеки


def test_inv_3_markdown_no_unconditional_beta_guarantee():
    """INV-3 (контентный): «контролирует ошибку II рода», «гарантия по β» и аналоги — только с условием R раз."""
    bad = []
    for cid, text in _md_cells(_nb()):
        for pat in FORBID_II:
            for m in re.finditer(pat, text, re.IGNORECASE):
                s = next((x for x in _sentences(text) if m.group(0) in x), m.group(0))
                if not II_EXCEPTION.search(s):
                    bad.append((cid, pat, s.strip()[:160]))
    assert not bad, f"безусловные формулировки про β: {bad}"


def test_inv_3_markdown_has_inflation_cell_with_R_and_gap():
    """INV-3: есть markdown-ячейка, где одновременно «инфляц», «R» и «зазор»."""
    ok = [cid for cid, t in _md_cells(_nb())
          if "инфляц" in t and re.search(r"\bR\b", t) and "зазор" in t]
    assert ok, "нет markdown-ячейки с «инфляц», «R» и «зазор»"


@pytest.mark.slow
def test_inv_3_code_inflation_factor_and_simulation(core_full):
    """INV-3 (код, slow): R > 1; при θ=θ_MDE·√R |f_K − e_K| < 0.02; мощность ≥ 0.80 − 3·SE.

    inflation_factor(design.t, 0.05, 0.2) вызывается ячейкой code-inflation (core), которая
    исполняется в подпроцессе; здесь берётся её результат из пространства имён.
    """
    r = core_full
    assert r["R"] > 1, f"R = {r['R']}"
    assert r["gap"] < 0.02, f"|f_K − e_K| = {r['gap']}"
    assert r["power_R"] >= SE_INV3, f"мощность при θ_MDE√R = {r['power_R']}, порог {SE_INV3:.4f}"


# ---------------------------------------------------------------- исполнение core-ячеек без plotly/ipywidgets/сети
NET_BLOCK_SRC = r'''
import socket as _s
_LOOP = ("127.0.0.1", "localhost", "::1")
_orig_connect = _s.socket.connect
def _connect(self, addr):
    host = addr[0] if isinstance(addr, tuple) else addr
    if isinstance(host, str) and host in _LOOP:
        return _orig_connect(self, addr)
    raise OSError("сеть заблокирована в тесте B05")
def _connect_ex(self, addr):
    raise OSError("сеть заблокирована в тесте B05")
_s.socket.connect = _connect
_s.socket.connect_ex = _connect_ex
'''

# stdin: один JSON {"net", "sources", "probe"}. Импорт plotly/ipywidgets/tqdm/comm — ImportError.
RUNNER = r'''
import sys, json
BLOCKED = ("plotly", "ipywidgets", "widgetsnbextension", "tqdm", "comm")
class _Blocker:
    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] in BLOCKED:
            raise ImportError("импорт заблокирован в core-проверке B05: " + name)
        return None
sys.meta_path.insert(0, _Blocker())
payload = json.loads(sys.stdin.read())
exec(compile(payload["net"], "<net>", "exec"), {})
ns = {"__name__": "__core__"}
for i, src in enumerate(payload["sources"]):
    exec(compile(src, f"<core-cell-{i}>", "exec"), ns)
exec(compile(payload["probe"], "<probe>", "exec"), ns)
print("@@RESULT@@" + json.dumps(ns["RESULT"], default=lambda o: o.item() if hasattr(o, "item") else str(o)))
'''

LIGHT_PROBE = r'''
import inspect, math, sys
RESULT = {}
d = design
RESULT["theta_mde"] = float(d.theta_mde)
RESULT["n_max"] = float(d.n_max)
RESULT["n_max_sigma50"] = float(Design(sigma=50.0).n_max)
RESULT["n_max_mde20"] = float(Design(mde=20.0).n_max)
RESULT["sigma"] = float(d.sigma)
RESULT["mde"] = float(d.mde)
RESULT["alpha"] = float(d.alpha)
RESULT["beta"] = float(d.beta)
RESULT["has_K"] = hasattr(d, "K")
RESULT["K_val"] = getattr(d, "K", len(d.t))
RESULT["len_t"] = len(d.t)
thetas = [0.0, 1.0, float(d.theta_mde), 4.0]
RESULT["cp_thetas"] = thetas
cp = {}
for z in [-1.0, 0.0, 1.0, 2.0]:
    for t in [0.3, 0.5, 0.8]:
        cp[f"{z}|{t}"] = [float(conditional_power(z, t, th)) for th in thetas]
RESULT["cp"] = cp
RESULT["sig_compare"] = list(inspect.signature(compare_methods).parameters)
cmp = {}
for K in (3, 8):
    df, _ = compare_methods(K=K, n_sim=2000)
    cmp[str(K)] = {row[0]: float(row[1]) for row in df[["Метод", "E[N]/N_max (H1)"]].values.tolist()}
RESULT["cmp"] = cmp
RESULT["heavy_modules"] = sorted(m for m in sys.modules if m.split(".")[0] in ("plotly", "ipywidgets"))
'''

FULL_PROBE = r'''
import math, sys
RESULT = {}
RESULT["R"] = float(R)                      # R = inflation_factor(design.t, 0.05, 0.2) из code-inflation
RESULT["gap"] = float(abs(fut_R[-1] - eff_R[-1]))
RESULT["power_R"] = float(oc(design.theta_mde * math.sqrt(R), design.t, eff_R, fut_R, n_sim=50000)["FPR / power"])
RESULT["fpr_R"] = float(oc(0.0, design.t, eff_R, fut_R, n_sim=50000)["FPR / power"])
RESULT["heavy_modules"] = sorted(m for m in sys.modules if m.split(".")[0] in ("plotly", "ipywidgets"))
'''


def _run_core(exclude, probe):
    nb = _nb()
    sources = [_src(c) for c in _cells(nb, "code")
               if "core" in _tags(c) and _cid(c) not in exclude]
    payload = json.dumps({"net": NET_BLOCK_SRC, "sources": sources, "probe": probe}, ensure_ascii=False)
    p = subprocess.run([sys.executable, "-I", "-c", RUNNER], input=payload, capture_output=True,
                       text=True, encoding="utf-8", cwd=str(ROOT), timeout=900)
    assert p.returncode == 0, f"core-ячейки упали без plotly/ipywidgets/сети:\n{p.stderr[-3000:]}"
    line = [ln for ln in p.stdout.splitlines() if ln.startswith("@@RESULT@@")]
    assert line, p.stdout[-2000:]
    return json.loads(line[-1][len("@@RESULT@@"):])


@pytest.fixture(scope="module")
def core_light():
    """Все core-ячейки, кроме code-inflation (единственная ~60 с). Без plotly/ipywidgets/сети."""
    return _run_core({"code-inflation"}, LIGHT_PROBE)


@pytest.fixture(scope="module")
def core_full():
    """Все core-ячейки, включая inflation_factor. Без plotly/ipywidgets/сети (~60–90 с)."""
    return _run_core(set(), FULL_PROBE)


CORE_REQUIRED = ["Design", "design =", "def alpha_spending", "def beta_spending", "def _quantile",
                 "def _convolve", "def group_sequential_boundaries", "def conditional_power",
                 "def simulate_trial", "def oc", "def compare_methods", "def inflation_factor"]


def test_inv_6_core_tags_cover_required_functions_and_no_drawing():
    """INV-6 (структурный): определения расчёта помечены core; в core нет plotly/ipywidgets/interact."""
    nb = _nb()
    core = [_src(c) for c in _cells(nb, "code") if "core" in _tags(c)]
    joined = "\n".join(core)
    for need in CORE_REQUIRED:
        assert any(need in s for s in core), f"нет core-ячейки с «{need}»"
    for bad in ("import plotly", "from plotly", "ipywidgets", "interact(", "go.Figure", "go.FigureWidget"):
        assert bad not in joined, f"в core-ячейке найдено «{bad}»"


def test_inv_6_core_cells_run_without_plotly_widgets_network(core_light):
    """INV-6 (исполняемость): core-ячейки (без code-inflation) исполнены в подпроцессе с блокировкой
    импорта plotly/ipywidgets/tqdm/comm и сети вне loopback; plotly/ipywidgets не загружены."""
    assert core_light["heavy_modules"] == [], core_light["heavy_modules"]


# ---------------------------------------------------------------- INV-2 (код): CP строго возрастает по θ
def test_inv_2_conditional_power_strictly_increasing_in_theta(core_light):
    """INV-2 (код): CP(z,t,θ) строго возрастает по θ на сетке z∈{−1,0,1,2}, t∈{0.3,0.5,0.8}."""
    thetas = core_light["cp_thetas"]
    assert thetas == sorted(thetas) and len(set(thetas)) == 4
    bad = {}
    for key, vals in core_light["cp"].items():
        if not all(b > a for a, b in zip(vals, vals[1:])):
            bad[key] = vals
    assert not bad, f"CP не возрастает по θ при: {bad}; θ = {thetas}"


# ---------------------------------------------------------------- INV-4: ползунки живые
def _interact_calls(nb):
    import ast
    calls = []
    funcs = {}
    for c in _cells(nb, "code"):
        src = _src(c)
        try:
            tree = ast.parse(src)
        except SyntaxError:
            continue
        lines = src.splitlines()
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                body = "\n".join(lines[node.body[0].lineno - 1:node.end_lineno])
                funcs[node.name] = body
            if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "interact":
                calls.append((cid_or_none(c), node))
    return calls, funcs


def cid_or_none(c):
    return _cid(c)


def test_inv_4_every_interact_slider_is_used_in_function_body():
    """INV-4 (структурный): каждый interact ссылается на функцию; имя каждого kwarg-виджета
    встречается в её теле вне строки def."""
    import ast
    calls, funcs = _interact_calls(_nb())
    assert calls, "в ноутбуке нет вызовов interact"
    for cid, node in calls:
        assert node.args and isinstance(node.args[0], ast.Name), f"{cid}: interact без ссылки на функцию"
        fname = node.args[0].id
        assert fname in funcs, f"{cid}: функция {fname} не найдена в ноутбуке"
        for kw in node.keywords:
            assert re.search(rf"\b{re.escape(kw.arg)}\b", funcs[fname]), \
                f"{cid}: виджет «{kw.arg}» не используется в теле {fname}"


def test_inv_4_no_sigma_mde_sliders_and_signature_clean_by_ast():
    """INV-4: нет ползунков sigma/mde; у plot_comparison и compare_methods (по AST) нет sigma, mde."""
    import ast
    nb = _nb()
    code = "\n".join(_src(c) for c in _cells(nb, "code"))
    assert not re.search(r"\b(sigma|mde)\s*=\s*(FloatSlider|IntSlider)", code), "есть ползунок sigma/mde"
    names = {}
    for c in _cells(nb, "code"):
        try:
            tree = ast.parse(_src(c))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name in ("plot_comparison", "compare_methods"):
                a = node.args
                names[node.name] = [x.arg for x in a.args + a.kwonlyargs]
    assert set(names) == {"plot_comparison", "compare_methods"}, names
    for fn, args in names.items():
        assert "sigma" not in args and "mde" not in args, f"{fn}: параметры {args}"


def test_inv_4_compare_methods_signature_clean_and_K_changes_result(core_light):
    """INV-4 (исполняемость): inspect.signature(compare_methods) без sigma/mde; без виджетов
    compare_methods(K=3) и K=8 дают различающийся E[N]/N_max (H1) хотя бы для одного метода."""
    assert "sigma" not in core_light["sig_compare"] and "mde" not in core_light["sig_compare"], core_light["sig_compare"]
    k3, k8 = core_light["cmp"]["3"], core_light["cmp"]["8"]
    diffs = {m: (k3[m], k8[m]) for m in k3 if abs(k3[m] - k8[m]) > 1e-9}
    assert diffs, f"E[N]/N_max не меняется с K ни у одного метода: {k3} vs {k8}"


# ---------------------------------------------------------------- INV-5: Design корректен
def test_inv_5_design_n_max_formula_and_scaling(core_light):
    """INV-5 (исполняемость): n_max = 2σ²(z_{1−α}+z_{1−β})²/MDE²; масштаб σ² и MDE⁻²; K не противоречит t."""
    from scipy.stats import norm
    z = norm.ppf(0.95) + norm.ppf(0.8)
    base = 2 * 100.0 ** 2 * z ** 2 / 10.0 ** 2
    assert math.isclose(core_light["n_max"], base, rel_tol=1e-9), (core_light["n_max"], base)
    assert math.isclose(core_light["n_max_sigma50"] / core_light["n_max"], 0.25, rel_tol=1e-9)
    assert math.isclose(core_light["n_max_mde20"] / core_light["n_max"], 0.25, rel_tol=1e-9)
    assert core_light["K_val"] == core_light["len_t"], (core_light["K_val"], core_light["len_t"])
    assert not core_light["has_K"] or core_light["K_val"] == core_light["len_t"]


def test_inv_5_printed_n_max_in_outputs():
    """INV-5: в выводах ячейки Design есть печать N_max: 1237 или 1236.5."""
    txt = _cell_output_text(_nb(), "code-003")
    assert re.search(r"1237|1236[.,]5", txt), f"в выводе Design нет 1237/1236.5: {txt!r}"


# ---------------------------------------------------------------- INV-6: исполнение всего ноутбука (slow)
NET_SITECUSTOM = NET_BLOCK_SRC


@pytest.mark.slow
def test_inv_6_notebook_executes_end_to_end(tmp_path, monkeypatch):
    """INV-6 (исполняемость, slow): nbclient на копии в tmp, timeout 1800 с на ячейку, ядро python3
    из .venv-tests, сеть заблокирована; ошибок нет; markdown совпадает с HEAD."""
    import nbformat

    assert ".venv-tests" in sys.executable, f"тест должен идти из .venv-tests: {sys.executable}"
    work = tmp_path / "lesson"
    shutil.copytree(ROOT / LESSON_DIR, work)
    nb_path = work / "lecture.ipynb"
    nb = nbformat.read(nb_path, 4)
    before_md = [s for _, s in _md_cells(_nb())]
    assert [c.source if isinstance(c.source, str) else "".join(c.source)
            for c in nb.cells if c.cell_type == "markdown"] == before_md

    blk = tmp_path / "netblock"
    blk.mkdir()
    (blk / "sitecustomize.py").write_text(NET_SITECUSTOM, encoding="utf-8")
    monkeypatch.setenv("PYTHONPATH", str(blk))
    monkeypatch.setenv("PATH", os.path.dirname(sys.executable) + os.pathsep + os.environ.get("PATH", ""))

    execute_notebook(nb, cwd=work, backend=NOTEBOOK_BACKEND["05"], cell_timeout=1800, lesson="05")

    errs = [i for i, c in enumerate(nb.cells) if c.cell_type == "code"
            for o in c.get("outputs", []) if o.get("output_type") == "error"]
    assert not errs, f"ячейки с ошибками: {errs}"
    after_md = [c.source if isinstance(c.source, str) else "".join(c.source)
                for c in nb.cells if c.cell_type == "markdown"]
    assert after_md == before_md, "выполнение изменило markdown"


# ---------------------------------------------------------------- INV-7: границы и статус
ALLOWED_FILES_B05 = {
    NB, LESSON_README, COURSE_README, PLAN, "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md",
    "docs/decisions/0006-futility-power.md",
    # учётные файлы DoD задачи (как в B01/B04): спека, отчёты кодера/тестера/ревьюера, статус
    "specs/B05.md",
}
# учётные файлы DoD: тесты (tests/**), отчёты задачи B05 и их паттерн
ALLOWED_PATTERNS_B05 = (re.compile(r"^tests/.+"), re.compile(r"^reports/.+-B05\.md$"))


def test_inv_7_b05_commits_touch_only_allowed_files():
    """INV-7 (регрессия по коммитам): коммиты с темой «B05:» меняют только разрешённые файлы."""
    log = _git("log", "HEAD", "--format=%H%x09%s").splitlines()
    commits = [ln.split("\t", 1)[0] for ln in log if ln.split("\t", 1)[1].startswith("B05:")]
    assert commits, "нет коммитов с темой B05:"
    bad = {}
    for h in commits:
        files = [f for f in _git("show", "--name-only", "--format=", h).splitlines() if f.strip()]
        extra = [f for f in files if f not in ALLOWED_FILES_B05
                 and not any(r.match(f) for r in ALLOWED_PATTERNS_B05)]
        if extra:
            bad[h] = extra
    assert not bad, f"коммиты B05 трогают запрещённые файлы: {bad}"


def _status_in_three_places():
    """(PLAN.md, README курса, README занятия). ENV-56a: в README курса колонка «Статус» убрана из
    таблиц материалов — статус читается из строки занятия 10 и должен отсутствовать (None).
    ENV-60: паспорт README занятия убран — статуса в README занятия нет (None); единственный источник
    статуса — PLAN.md."""
    plan = _blob(None, PLAN)  # строка Курса I: «| I.10 | … | ✅ |»
    m = re.search(r"^\|\s*I\.10\s*\|[^\n]*\|\s*(✅|🛠|⏳|❌)\s*\|\s*$", plan, re.M)
    plan_status = m.group(1) if m else None
    course = _blob(None, COURSE_README)
    rows = [ln for ln in course.splitlines() if re.match(r"^\|\s*10\s*\|", ln)]
    assert len(rows) == 1, f"в README курса строк занятия 10: {len(rows)}"
    m = re.search(r"\|\s*(✅|🛠|⏳|❌)\s*\|\s*$", rows[0])
    course_status = m.group(1) if m else None
    lesson = _blob(None, LESSON_README)
    m = re.search(r"\*\*Статус:\*\*\s*(✅|🛠|⏳|❌)", lesson)
    lesson_status = m.group(1) if m else None
    return plan_status, course_status, lesson_status


def test_inv_7_status_10_same_in_three_places_and_done():
    """INV-7 / Р6: статус 10 — ✅ в PLAN.md (единственный источник); в README курса статуса нет (ENV-56a:
    колонка убрана) и в README занятия — нет (ENV-60: паспорт убран). Детектор возврата паспорта — красный."""
    st = _status_in_three_places()
    assert st[0] == "✅", f"статус 10 в PLAN.md = {st[0]}, ожидалось ✅ (все инварианты B05 выполнены)"
    assert st[1] is None, f"в README курса у занятия 10 остался статус: {st[1]}"
    assert st[2] is None, f"в README занятия 10 вернулся паспорт со статусом (ENV-60): {st[2]}"
    assert "> **Курс:**" not in _blob(None, LESSON_README), "паспорт вернулся в README занятия 10 (ENV-60)"


def test_inv_7_test_b02_target_for_10_matches_done_state():
    """INV-7: TARGET["10"] в test_B02 согласован с состоянием на HEAD (законное изменение по B05)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("test_B02_mod", ROOT / "tests" / "test_B02.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    name, status, hours, deps = mod.TARGET["10"]
    # B29: смена ожидаемого состояния (ADR 0007, ревизия B29)
    assert status == "✅" and name == "Futility" and hours == 1.5 and deps == [], mod.TARGET["10"]
