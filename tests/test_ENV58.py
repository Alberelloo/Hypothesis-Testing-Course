"""ENV-58a — графики л02 «подглядывание» из кода, а не картинки.

Постановка — specs/ENV-58.md (декомпозиция 58a) и reports/audit-visualizations.md (л02 `BkqrvZre9LbJ`,
`W_q-Fxdq-JWW`: два PNG 2121×1060 прямо в markdown, кода нет). Теперь одна seed-ированная A/A-траектория
(z-пути — та же модель, что в ячейке про FWER при подглядывании: кумулятивная сумма дневных нормальных порций,
делённая на √шага) строится code-ячейкой `l02-peeking-pvalue` сразу после ячейки с вопросом о досрочной
остановке: две фигуры — момент подглядывания (данные правее ещё не собраны, серым) и та же траектория к концу
теста. SVG-пары light/dark — `figures/l02/l02-peeking-pvalue-{1,2}-{light,dark}.svg` (пайплайн ENV-09, ADR 0036);
base64 из markdown удалён. Правки ноутбука зарегистрированы слоем ENV-58a в `tests/test_AI_core_untouched.py`.

Инварианты:

  ENV-178 (детектор л02)  в markdown-ячейках л02 нет растровых вставок `data:image/*;base64` (T.5 VIS-08a:
                          base64 → assets); две иллюстрации — файлы `assets/l02_evidence_pyramid.png` (ячейка `#6`)
                          и `assets/l02_pregnancy_test.jpeg` (`EKCHvEqVdW_c`) — существуют и упомянуты в своих
                          markdown-ячейках; возвращение base64 в любую markdown-ячейку л02 — красный.
  ENV-58-1  структурный   новая code-ячейка стоит сразу после `BkqrvZre9LbJ`, перед `W_q-Fxdq-JWW`; её источник —
                          seed-ированная симуляция A/A z-путей (`default_rng`, `cumsum`, `sqrt`, нормальная ФР);
                          в выводах две фигуры `image/png` и печать чисел.
  ENV-58-2  структурный   манифест `figures/l02` согласован: `notebook_sha256` равен sha256 ноутбука; обе фигуры
                          новой ячейки зарегистрированы парами light/dark, sha256 файлов совпадают с записью;
                          прежние 13 ячеек фигур на месте (T.3 VIS-08a сняла дубль c41, позиции сдвинулись
                          c77→c76, c101→c100).
  ENV-58-3  themes        у каждой новой пары: текст — `<text>` (matplotlibrc), light — белый холст и без тёмного
                          текста темы, dark — цвет текста тёмной темы и без белого холста.
  ENV-58-4  модель        траектория ведёт себя как в alt-текстах прежних картинок: p-value в середине теста
                          ≥ 3 дня подряд ниже α, к концу — выше α; исполнение источника ячейки в Agg печатает ровно
                          тот текст, что сохранён в ноутбуке, и строит две фигуры.

ENV-58c — то же для л10 (`specs/ENV-58.md`, декомпозиция 58c): в markdown-ячейке `6_EN73xFVmBi` три PNG-графика
(`assets/l10_{init,trunc,conv}.png`, кадры скрипта `assets/make_figures.py`) заменены подписями-указателями
на три фигуры новой code-ячейки `l10-recursion-steps` (тег hide-input; та же рекурсия, что в скрипте —
числа на рисунках вычисляются кодом). SVG-пары — `figures/l10/l10-recursion-steps-{1,2,3}-{light,dark}.svg`.
Сами PNG и скрипт в `assets/` не тронуты (test_V13 хранит их как эталон анимации). GIF-вставка
`assets/l10_recursion.gif` и абзац с её числами остаются: теперь эти числа подтверждает вывод новой ячейки.
Слой целостности не нужен: ядро (`CORE_KEYS`) л10 не включает.

  ENV-178 (детектор л10)  в markdown-ячейках л10 ровно одна растровая вставка — GIF анимации в `6_EN73xFVmBi`
                          (документированное исключение: кадры строит `assets/make_figures.py`, test_V13); любой
                          PNG/JPEG-файл или base64 в markdown, перенос GIF в другую ячейку, пропажа GIF — красные.
  ENV-58c-1 структурный   ячейка `l10-recursion-steps` стоит сразу после `6_EN73xFVmBi` (перед `code-019`), тег
                          hide-input, `execution_count` null; источник — рекурсия (та же сетка 0.01 на [−6, 6],
                          α(t) OBF-подобная, β(t) = β·t³, свёртка), три `plt.show()`; в выводах три `image/png`
                          и печать чисел по взглядам.
  ENV-58c-2 структурный   манифест `figures/l10`: `notebook_sha256` равен sha256 ноутбука, три пары новой ячейки
                          с совпадающими sha256, только SVG (без PNG), прежние 3 interact-вызова на месте.
  ENV-58c-3 themes        у каждой пары текст — `<text>`, light — белый холст без тёмного текста, dark — текст
                          тёмной темы без белого; наборы текстов в паре равны; цвета данных (`#1b9e77`, `#d95f02`)
                          сохранены в обеих темах (как в кадрах GIF).
  ENV-58c-4 модель        исполнение источника ячейки (Agg) печатает ровно сохранённый текст и строит три фигуры;
                          точки отсечения, приращения бюджетов и плотности совпадают с `run_recursion()` скрипта
                          `assets/make_figures.py`; числа, напечатанные на SVG, равны этим значениям; числа абзаца
                          анимации (доли информации, масса по взглядам, ΣΔβ = β) равны выводу ячейки.
"""
import contextlib
import hashlib
import importlib.util
import io
import json
import math
import re
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from scipy import stats  # noqa: E402

from exec_helpers import ROOT  # noqa: E402

FIG = ROOT / "figures" / "l02"
FIG10 = ROOT / "figures" / "l10"
NEW_ID = "l02-peeking-pvalue"
ANCHOR, AFTER = "BkqrvZre9LbJ", "W_q-Fxdq-JWW"   # из этих markdown-ячеек убраны base64-картинки
L10_NEW_ID, L10_ANCHOR, L10_AFTER = "l10-recursion-steps", "6_EN73xFVmBi", "code-019"
# 13 ячеек / 16 SVG-пар до задачи. Ячейка таблицы FWER без id, её фигура именуется по позиции (`c<индекс>`):
# T.3 VIS-08a сняла статичный дубль c41 — позиции сдвинулись c77→c76, c101→c100 (FWER-ячейка перекрашена).
OLD_CELLS = {"2GdBVwDU2DAP", "Cqjv9hNrZXpa", "E2tV7JY0ibGs", "JNAjYPDtFpqr", "b14-plot", "c100", "c15", "c18",
             "c76", "ccHNAKI-eeR2", "iGIwYXzdEJtL", "uDE0R3oOeeMP", "wSztvHafQ2z0"}
# T.6 VIS-08a (2026-12-19): FWER-ячейка (бывш. c101) перекрашена `#e74c3c → cv.color('h1')` — sha файлов
# c100-{light,dark}.svg взяты из figures/l02/manifest.json (запись c100), а не набраны руками.
# VIS-16 (перевыгонка кеглей ≥ 13,0): sha обновлены из figures/l02/manifest.json.
C100_SHA256 = {"light": "8d1c9348f0dfe500b026ad026383b3f8f0cad652d7c21d44ec9950eaecb16322",
               "dark": "bac75f2b9abd1bc9f946a228709665d8515558d291401a6c4e6d4cb7cab51ef1"}
NEW_FIGURES = [f"{NEW_ID}-{k}{theme}.svg" for k in (1, 2) for theme in ("-light", "-dark")]
BASE64_IMG = re.compile(r"!\[[^\]]*\]\(data:image/[a-z]+;base64,|<img\b[^>]*\bsrc=\"data:image/[a-z]+;base64,")
BASE64_ITEM = re.compile(r"!\[[^\]]*\]\(data:image/([a-z]+);base64,([^)]+)\)|<img\b[^>]*\bsrc=\"data:image/([a-z]+);base64,([^\"]+)\"")
DARK_TEXT = "#e8eaed"     # figures/restyle.py: DARK_TEXT (--text тёмной темы)
# ENV-178: T.5 VIS-08a вынесла обе иллюстрации л02 из base64 в assets/ — в markdown `data:image/…;base64` нет
# (перечень пуст: любой возврат base64 — красный). Ключ ячейки — id, а без id — «#<индекс>». GIF-кадры
# `assets/l02_power_n.png`/`assets/l02_peeking.png` — вне ENV-178 (их держит VIS-92 в test_VIS08a.py).
ILLUSTRATIONS = {}
ILLUSTRATION_FILES = {
    "c6": "assets/l02_evidence_pyramid.png",           # пирамида иерархии доказательности (VIS-09f f2: metadata.id=c6)
    "EKCHvEqVdW_c": "assets/l02_pregnancy_test.jpeg",  # ошибки I и II рода
}


def _notebook_path():
    course = ROOT / "1. Дизайн и анализ экспериментов"
    hits = [d for d in course.iterdir() if d.is_dir() and d.name.split(". ", 1)[0] == "02"]
    assert len(hits) == 1, hits
    return hits[0] / "lecture.ipynb"


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _cid(cell):
    return (cell.get("metadata") or {}).get("id") or cell.get("id")


def _src(cell):
    s = cell["source"]
    return "".join(s) if isinstance(s, list) else s


def base64_image_errors(nb):
    """ENV-178 (детектор л02): после T.5 VIS-08a base64 в markdown л02 нет — перечень `ILLUSTRATIONS` пуст,
    поэтому любая растровая вставка `data:image/*;base64` в любой markdown-ячейке — ошибка."""
    seen, errs = set(), []
    for k, c in enumerate(nb["cells"]):
        if c["cell_type"] != "markdown":
            continue
        for m in BASE64_ITEM.finditer(_src(c)):
            mime, payload = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
            item = (_cid(c) or f"#{k}", f"image/{mime}")
            if item in ILLUSTRATIONS and hashlib.sha256(payload.encode("ascii")).hexdigest() == ILLUSTRATIONS[item]:
                seen.add(item)
            else:
                errs.append(f"02: markdown-ячейка {item[0]}: растровая вставка {item[1]} вне перечня иллюстраций ENV-178")
    return errs + [f"02: иллюстрация перечня ENV-178 отсутствует: {key} ({mime})"
                   for key, mime in sorted(ILLUSTRATIONS.keys() - seen)]


def illustration_file_errors(nb, base_dir=None):
    """ENV-178 (T.5 VIS-08a: base64 → assets): две бывшие base64-иллюстрации — файлы `assets/`; каждая обязана
    существовать и быть упомянута в своей markdown-ячейке (ключ `#<индекс>` — для ячейки без id)."""
    base = Path(base_dir) if base_dir is not None else _notebook_path().parent
    by_index = {f"#{k}": c for k, c in enumerate(nb["cells"])}
    by_id = {_cid(c): c for c in nb["cells"] if _cid(c)}
    errs = []
    for key, rel in sorted(ILLUSTRATION_FILES.items()):
        cell = by_id.get(key) if not key.startswith("#") else by_index.get(key)
        if cell is None or cell.get("cell_type") != "markdown":
            errs.append(f"02: markdown-ячейка {key} иллюстрации ENV-178 не найдена")
            continue
        if rel not in _src(cell):
            errs.append(f"02: markdown-ячейка {key}: нет ссылки на иллюстрацию ENV-178 {rel}")
        if not (base / rel).is_file():
            errs.append(f"02: файл иллюстрации ENV-178 отсутствует: {rel}")
    return errs


def test_inv_178_l02_markdown_has_no_base64_images():
    """ENV-178 (T.5 VIS-08a: base64 → assets): в markdown л02 base64 нет; две иллюстрации — файлы `assets/` в своих
    ячейках (`c6` — пирамида доказательности, `EKCHvEqVdW_c` — ошибки I/II рода); обе бывшие ячейки
    (`BkqrvZre9LbJ`, `W_q-Fxdq-JWW`) — текст без вставок."""
    nb = _load(_notebook_path())
    assert base64_image_errors(nb) == []
    assert illustration_file_errors(nb) == []
    by = {_cid(c): c for c in nb["cells"]}
    for cid in (ANCHOR, AFTER):
        assert by[cid]["cell_type"] == "markdown" and "base64" not in _src(by[cid]), cid
    assert "Может быть, есть смысл досрочно остановить эксперимент" in _src(by[ANCHOR])   # текст ячеек не тронут
    assert "2. Гарантии критерия рассчитаны на заранее фиксированную выборку" in _src(by[AFTER])
    assert "assets/l02_evidence_pyramid.png" in _src(by["c6"])            # ячейка c6 (VIS-09f f2: metadata.id)
    assert "assets/l02_pregnancy_test.jpeg" in _src(by["EKCHvEqVdW_c"])


def test_inv_178_detector_returned_picture_is_red(tmp_path):
    """ENV-178, детектор: возвращение `![](data:image/png;base64,…)` в markdown л02 (и `<img src="data:…">`) в любую
    ячейку — красное; удаление/переименование файла иллюстрации — красное; нетронутая копия — зелёная."""
    path = _notebook_path()
    nb = _load(path)
    assert base64_image_errors(nb) == []
    assert illustration_file_errors(nb) == []
    target = next(c for c in nb["cells"] if _cid(c) == ANCHOR)
    orig = _src(target)
    outside = f"02: markdown-ячейка {ANCHOR}: растровая вставка image/png вне перечня иллюстраций ENV-178"
    for payload in ("![x](data:image/png;base64,iVBORw0KGgo=)", '<img alt="x" src="data:image/png;base64,R0lG">'):
        copy = tmp_path / f"lecture_{len(payload)}.ipynb"
        target["source"] = [orig, "\n", payload]
        copy.write_text(json.dumps(nb, ensure_ascii=False), encoding="utf-8")
        assert base64_image_errors(_load(copy)) == [outside]
    target["source"] = [orig]
    other = next(c for c in nb["cells"] if _cid(c) == AFTER)
    orig_other = _src(other)
    other["source"] = [orig_other, "\n", "![y](data:image/png;base64,iVBORw0KGgo=)"]
    (tmp_path / "other.ipynb").write_text(json.dumps(nb, ensure_ascii=False), encoding="utf-8")
    assert base64_image_errors(_load(tmp_path / "other.ipynb")) == [
        f"02: markdown-ячейка {AFTER}: растровая вставка image/png вне перечня иллюстраций ENV-178"]
    other["source"] = [orig_other]
    pic = next(c for c in nb["cells"] if _cid(c) == "EKCHvEqVdW_c")
    src = _src(pic)
    assert "base64" not in src and "assets/l02_pregnancy_test.jpeg" in src
    inside = "02: markdown-ячейка EKCHvEqVdW_c: растровая вставка image/jpeg вне перечня иллюстраций ENV-178"
    pic["source"] = [src, "\n", "![x](data:image/jpeg;base64,/9j/4AAQ)"]
    (tmp_path / "pic.ipynb").write_text(json.dumps(nb, ensure_ascii=False), encoding="utf-8")
    assert base64_image_errors(_load(tmp_path / "pic.ipynb")) == [inside]
    # удаление/переименование файла иллюстрации (T.5 VIS-08a: base64 → assets): копия assets без jpeg — красная
    assets = tmp_path / "assets"
    assets.mkdir()
    (assets / "l02_evidence_pyramid.png").write_bytes((path.parent / "assets" / "l02_evidence_pyramid.png").read_bytes())
    assert illustration_file_errors(nb, tmp_path) == [
        "02: файл иллюстрации ENV-178 отсутствует: assets/l02_pregnancy_test.jpeg"]
    (assets / "l02_pregnancy_test.jpeg").write_bytes((path.parent / "assets" / "l02_pregnancy_test.jpeg").read_bytes())
    assert illustration_file_errors(nb, tmp_path) == []
    bad_pic = _load(path)
    bad_cell = next(c for c in bad_pic["cells"] if _cid(c) == "EKCHvEqVdW_c")
    bad_cell["source"] = [_src(bad_cell).replace("assets/l02_pregnancy_test.jpeg", "assets/l02_pregnancy_test_old.jpeg")]
    (tmp_path / "renamed.ipynb").write_text(json.dumps(bad_pic, ensure_ascii=False), encoding="utf-8")
    assert illustration_file_errors(_load(tmp_path / "renamed.ipynb")) == [
        "02: markdown-ячейка EKCHvEqVdW_c: нет ссылки на иллюстрацию ENV-178 assets/l02_pregnancy_test.jpeg"]


def test_inv_58_1_new_cell_placement_source_and_outputs():
    """ENV-58-1: ячейка `l02-peeking-pvalue` — сразу после `BkqrvZre9LbJ` и перед `W_q-Fxdq-JWW`; источник — симуляция
    A/A z-путей; в выводах две фигуры image/png и печать."""
    nb = _load(_notebook_path())
    ids = [_cid(c) for c in nb["cells"]]
    assert ids.count(NEW_ID) == 1
    k = ids.index(NEW_ID)
    assert ids[k - 1] == ANCHOR and ids[k + 1] == AFTER
    cell = nb["cells"][k]
    assert cell["cell_type"] == "code" and cell.get("execution_count") is None
    src = _src(cell)
    for needle in ("np.random.default_rng(", ".cumsum(axis=1)", "np.sqrt(", "stats.norm.cdf(", "alpha / 2"):
        assert needle in src, needle
    assert "base64" not in src and "imread" not in src and ".png" not in src   # рисует код, а не вставляет файл
    pngs = [o for o in cell["outputs"] if "image/png" in (o.get("data") or {})]
    assert len(pngs) == 2 and all(o["output_type"] == "display_data" for o in pngs)
    streams = ["".join(o["text"]) for o in cell["outputs"] if o["output_type"] == "stream"]
    assert len(streams) == 1 and re.fullmatch(r"A/A-тест №\d+ из [\d,]+: .+ p = \d\.\d{3}\n", streams[0]), streams


def test_inv_58_2_manifest_matches_notebook_and_files():
    """ENV-58-2: манифест `figures/l02` — ключ ноутбука равен sha256 файла; фигуры новой ячейки — две пары light/dark
    с совпадающими sha256; прежние 13 ячеек (16 пар) на месте; фигура FWER-ячейки — c100 с новыми sha."""
    m = _load(FIG / "manifest.json")
    assert m["notebook_sha256"] == hashlib.sha256(_notebook_path().read_bytes()).hexdigest()
    by_cell = {}
    for f in m["figures"]:
        by_cell.setdefault(f["cell"], []).append(f)
        for side in ("light", "dark"):
            data = (FIG / f[side]).read_bytes()
            assert hashlib.sha256(data).hexdigest() == f[f"{side}_sha256"], f[side]
    assert OLD_CELLS <= set(by_cell), sorted(OLD_CELLS - set(by_cell))
    assert sum(len(v) for k, v in by_cell.items() if k in OLD_CELLS) == 16
    shifted = by_cell["c100"][0]   # фигура FWER-ячейки: после снятия дубля c41 позиция сдвинулась на c100
    assert (shifted["light"], shifted["dark"]) == ("c100-light.svg", "c100-dark.svg")
    assert (shifted["light_sha256"], shifted["dark_sha256"]) == (C100_SHA256["light"], C100_SHA256["dark"])
    assert not list(FIG.glob("c101-*.svg")), "устаревшие c101-*.svg (та же фигура, прежняя позиция) не удалены"
    new = by_cell[NEW_ID]
    assert sorted(f["light"] for f in new) == [f"{NEW_ID}-{k}-light.svg" for k in (1, 2)]
    assert sorted(f["dark"] for f in new) == [f"{NEW_ID}-{k}-dark.svg" for k in (1, 2)]
    assert sorted(NEW_FIGURES) == sorted(p.name for p in FIG.glob(f"{NEW_ID}-*.svg"))
    assert not (FIG / f"{NEW_ID}-1.png").exists() and not list(FIG.glob(f"{NEW_ID}-*.png"))   # только SVG-пары


def test_inv_58_3_new_pairs_are_themed_text():
    """ENV-58-3: текст — `<text>`; light — белый холст, без тёмного текста; dark — текст цвета тёмной темы, без белого."""
    for name in NEW_FIGURES:
        svg = (FIG / name).read_text(encoding="utf-8")
        assert svg.count("<text") >= 10, name                                   # подписи осей, метки, заголовок, легенда
        white = len(re.findall(r"white|#ffffff", svg, flags=re.I))
        if name.endswith("-light.svg"):
            assert white >= 1 and DARK_TEXT not in svg, name
        else:
            assert white == 0 and DARK_TEXT in svg, name
    for k in (1, 2):   # пары — одна и та же фигура: тот же набор текстов
        texts = [re.findall(r"<text[^>]*>([^<]*)</text>", (FIG / f"{NEW_ID}-{k}{t}.svg").read_text(encoding="utf-8"))
                 for t in ("-light", "-dark")]
        assert texts[0] == texts[1] and len(texts[0]) >= 10, k
    light, dark = ((FIG / f"{NEW_ID}-1{t}.svg").read_text(encoding="utf-8") for t in ("-light", "-dark"))
    zone = "fill: #808080; opacity: 0.25"   # серая зона «данные ещё не собраны» — полупрозрачная: одинакова в обеих темах
    assert light.count(zone) == 1 and dark.count(zone) == 1 and "#bfbfbf" not in light + dark


def _exec_cell(src, name, ns):
    """ENV-64: исполнение источника ячейки (Agg) → (stdout, номера фигур, созданных исполнением). Число фигур —
    разность `plt.get_fignums()` до/после, а не абсолютное: pyplot — глобальное состояние процесса pytest, и в полном
    прогоне к моменту теста может быть открыта фигура, оставленная earlier-тестом (3 вместо 2). Вызывающий после
    исполнения делает `plt.close("all")` — дальше состояние не утекает."""
    before = set(plt.get_fignums())
    out = io.StringIO()
    with warnings.catch_warnings(), contextlib.redirect_stdout(out):
        warnings.simplefilter("ignore")
        exec(compile(src, name, "exec"), ns)
    return out.getvalue(), set(plt.get_fignums()) - before


def test_inv_58_4_trajectory_behaves_like_alt_texts_and_reproduces_output():
    """ENV-58-4: исполнение источника ячейки (Agg) печатает ровно сохранённый в ноутбуке текст, строит две фигуры;
    траектория: p-value в середине ≥ 3 дня подряд ниже α, к концу — выше α (alt-тексты прежних картинок)."""
    nb = _load(_notebook_path())
    cell = next(c for c in nb["cells"] if _cid(c) == NEW_ID)
    ns = {"np": np, "stats": stats, "plt": plt}
    out, created = _exec_cell(_src(cell), NEW_ID, ns)
    plt.close("all")
    stored = "".join("".join(o["text"]) for o in cell["outputs"] if o["output_type"] == "stream")
    assert out == stored and len(created) == 2, (out, stored, created)
    p, alpha, days = ns["p_daily"], ns["alpha"], ns["days"]
    assert alpha == 0.05 and len(p) == 14 and days[0] == 1 and days[-1] == 14
    assert ns["peek_day"] == 6 and p[ns["peek_day"] - 1] < alpha            # момент подглядывания — внутри серии
    run = ns["run_below"][ns["i"]]
    below_mid = [d + 1 for d in range(3, 7) if run[d] >= 3]
    assert below_mid and (p[3:7] < alpha / 2).sum() >= 3, (below_mid, p)   # в середине — заметно ниже α ≥ 3 дня подряд
    assert p[0] > alpha and p[-1] > alpha and (p[:ns["peek_day"]] < alpha).sum() >= 3, p   # в начале и к концу — выше α
    assert f"в последний (14-й) день p = {p[-1]:.3f}" in stored                # число в печати — из массива


# ----------------------------------------------------------------------------- ENV-58c: л10, рисунки шагов рекурсии
L10_NEW_FIGURES = [f"{L10_NEW_ID}-{k}{theme}.svg" for k in (1, 2, 3) for theme in ("-light", "-dark")]
RASTER_FILE_ITEM = re.compile(   # markdown-вставка растрового файла из папки занятия (png/jpg/gif/webp)
    r"!\[[^\]]*\]\((assets/[^)\s]+\.(?:png|jpe?g|gif|webp))\)|<img\b[^>]*\bsrc=\"(assets/[^\"]+\.(?:png|jpe?g|gif|webp))\"")
# ENV-178: после ENV-58c растровые вставки в markdown л10 — ровно одна: GIF-анимация рекурсии (кадры строит
# assets/make_figures.py, test_V13 хранит скрипт и PNG-кадры как эталон). Ключ — (id ячейки, путь).
L10_ILLUSTRATIONS = {(L10_ANCHOR, "assets/l10_recursion.gif")}
L10_REMOVED_PNG = ("assets/l10_init.png", "assets/l10_trunc.png", "assets/l10_conv.png")   # бывшие вставки-графики
L10_CAPTIONS = ("две стартовые плотности положения процесса в момент первого взгляда, под H0 и под H1",
                "правый хвост для efficacy, левый — для futility",
                "каждая выжившая точка порождает гауссиану, их сумма даёт плотность на следующем взгляде")   # alt-тексты


def _l10_notebook_path():
    course = ROOT / "1. Дизайн и анализ экспериментов"
    hits = [d for d in course.iterdir() if d.is_dir() and d.name.split(". ", 1)[0] == "10"]
    assert len(hits) == 1, hits
    return hits[0] / "lecture.ipynb"


def l10_raster_image_errors(nb):
    """ENV-178 (детектор л10): каждая растровая вставка в markdown л10 (файл из assets/ или base64) обязана быть
    иллюстрацией перечня (та же ячейка и путь); иная вставка и пропавшая иллюстрация — ошибки."""
    seen, errs = set(), []
    for k, c in enumerate(nb["cells"]):
        if c["cell_type"] != "markdown":
            continue
        s = _src(c)
        cid = _cid(c) or f"#{k}"
        for m in RASTER_FILE_ITEM.finditer(s):
            path = m.group(1) or m.group(2)
            if (cid, path) in L10_ILLUSTRATIONS:
                seen.add((cid, path))
            else:
                errs.append(f"10: markdown-ячейка {cid}: растровая вставка {path} вне перечня иллюстраций ENV-178")
        for m in BASE64_ITEM.finditer(s):
            mime = m.group(1) or m.group(3)
            errs.append(f"10: markdown-ячейка {cid}: растровая вставка image/{mime} вне перечня иллюстраций ENV-178")
    return errs + [f"10: иллюстрация перечня ENV-178 отсутствует: {cid} ({path})" for cid, path in sorted(L10_ILLUSTRATIONS - seen)]


def test_inv_178_l10_markdown_has_no_raster_plots():
    """ENV-178: в markdown л10 — ровно одна растровая вставка (GIF анимации в `6_EN73xFVmBi`); три PNG-графика
    из этой ячейки убраны, их alt-тексты сохранены в подписях-указателях; абзац с числами анимации не тронут."""
    nb = _load(_l10_notebook_path())
    assert l10_raster_image_errors(nb) == []
    anchor = next(c for c in nb["cells"] if _cid(c) == L10_ANCHOR)
    s = _src(anchor)
    assert "base64" not in s
    for png in L10_REMOVED_PNG:
        assert png not in s, png
    assert s.count("assets/l10_recursion.gif") == 1 and "`assets/make_figures.py`" in s
    for k, alt in enumerate(L10_CAPTIONS, 1):
        assert s.count(f"*(рис. {k} — ") == 1 and f"{alt})*" in s, alt
    assert "Общая масса тает: $1{,}00\\to0{,}97\\to0{,}76\\to0{,}43\\to0{,}21$" in s        # числа — см. ENV-58c-4
    assert "даёт 76,9%" in s                                                       # ключ test_B05 (Q29_SOURCES) на месте


def test_inv_178_l10_detector_returned_picture_is_red(tmp_path):
    """ENV-178, детектор: возвращение `![](assets/l10_init.png)` (и `<img src>`), base64-вставка, перенос GIF в другую
    ячейку и удаление GIF — красные; нетронутая копия — зелёная."""
    nb = _load(_l10_notebook_path())
    assert l10_raster_image_errors(nb) == []
    anchor = next(c for c in nb["cells"] if _cid(c) == L10_ANCHOR)
    orig = _src(anchor)
    outside = f"10: markdown-ячейка {L10_ANCHOR}: растровая вставка {{}} вне перечня иллюстраций ENV-178"
    gone = f"10: иллюстрация перечня ENV-178 отсутствует: {L10_ANCHOR} (assets/l10_recursion.gif)"
    cases = [
        ([orig, "\n", "![x](assets/l10_init.png)"], [outside.format("assets/l10_init.png")]),
        ([orig, "\n", '<img alt="x" src="assets/l10_trunc.png">'], [outside.format("assets/l10_trunc.png")]),
        ([orig, "\n", "![x](data:image/png;base64,iVBORw0KGgo=)"], [outside.format("image/png")]),
        ([BASE64_ITEM.sub("", orig).replace("![Анимация рекурсии: отсечение и свёртка по взглядам](assets/l10_recursion.gif)", "")], [gone]),
        ([orig.replace("![Анимация рекурсии: отсечение и свёртка по взглядам](assets/l10_recursion.gif)",
                       "![Анимация](assets/l10_recursion-0.gif)")],
         [outside.format("assets/l10_recursion-0.gif"), gone]),
    ]
    for n, (source, want) in enumerate(cases):
        anchor["source"] = source
        copy = tmp_path / f"l10_{n}.ipynb"
        copy.write_text(json.dumps(nb, ensure_ascii=False), encoding="utf-8")
        assert l10_raster_image_errors(_load(copy)) == want, n
    anchor["source"] = [orig]
    other = next(c for c in nb["cells"] if _cid(c) == "md-022")
    assert other["cell_type"] == "markdown"
    gif = "![Анимация рекурсии: отсечение и свёртка по взглядам](assets/l10_recursion.gif)"
    anchor["source"] = [orig.replace(gif, "")]
    other["source"] = [_src(other), "\n", gif]
    (tmp_path / "moved.ipynb").write_text(json.dumps(nb, ensure_ascii=False), encoding="utf-8")
    assert l10_raster_image_errors(_load(tmp_path / "moved.ipynb")) == [
        "10: markdown-ячейка md-022: растровая вставка assets/l10_recursion.gif вне перечня иллюстраций ENV-178",
        gone]


def test_inv_58c_1_new_cell_placement_source_and_outputs():
    """ENV-58c-1: ячейка `l10-recursion-steps` — сразу после `6_EN73xFVmBi`, перед `code-019`; hide-input; источник —
    та же рекурсия, что в `assets/make_figures.py` (сетка, траты α/β, свёртка); в выводах три фигуры и печать."""
    nb = _load(_l10_notebook_path())
    ids = [_cid(c) for c in nb["cells"]]
    assert ids.count(L10_NEW_ID) == 1
    k = ids.index(L10_NEW_ID)
    assert ids[k - 1] == L10_ANCHOR and ids[k + 1] == L10_AFTER
    cell = nb["cells"][k]
    assert cell["cell_type"] == "code" and cell.get("execution_count") is None
    assert "hide-input" in (cell.get("metadata") or {}).get("tags", [])
    src = _src(cell)
    for needle in ("np.arange(-6.0, 6.0 + 0.01, 0.01)", "2 - 2 * norm.cdf(norm.ppf(1 - alpha / 2) / np.sqrt(t))",
                   "beta * t ** 3", "def _convolve(", "def _cutoff(", "assert np.allclose(total, p_next, atol=1e-6)",
                   "plt.show()"):
        assert needle in src, needle
    assert src.count("plt.show()") == 3
    assert "base64" not in src and "imread" not in src and ".png" not in src            # рисует код, не вставляет файл
    pngs = [o for o in cell["outputs"] if "image/png" in (o.get("data") or {})]
    assert len(pngs) == 3 and all(o["output_type"] == "display_data" for o in pngs)
    streams = ["".join(o["text"]) for o in cell["outputs"] if o["output_type"] == "stream"]
    assert len(streams) == 1 and streams[0].count("\nвзгляд ") == 5 and streams[0].startswith("учебный дизайн: θ = ")


def test_inv_58c_2_manifest_matches_notebook_and_files():
    """ENV-58c-2: манифест `figures/l10` — ключ ноутбука равен sha256 файла, cache_key записан; фигуры новой ячейки —
    три пары light/dark с совпадающими sha256; иных статических фигур нет (как до задачи); 3 interact-вызова на месте."""
    m = _load(FIG10 / "manifest.json")
    assert m["notebook_sha256"] == hashlib.sha256(_l10_notebook_path().read_bytes()).hexdigest()
    assert re.fullmatch(r"[0-9a-f]{64}", m.get("cache_key") or ""), "cache_key не записан (--force прогон не завершён)"
    by_cell = {}
    for f in m["figures"]:
        by_cell.setdefault(f["cell"], []).append(f)
        for side in ("light", "dark"):
            assert hashlib.sha256((FIG10 / f[side]).read_bytes()).hexdigest() == f[f"{side}_sha256"], f[side]
    assert set(by_cell) == {L10_NEW_ID}, sorted(by_cell)
    new = by_cell[L10_NEW_ID]
    assert sorted(f["light"] for f in new) == [f"{L10_NEW_ID}-{k}-light.svg" for k in (1, 2, 3)]
    assert sorted(f["dark"] for f in new) == [f"{L10_NEW_ID}-{k}-dark.svg" for k in (1, 2, 3)]
    assert sorted(L10_NEW_FIGURES) == sorted(p.name for p in FIG10.glob(f"{L10_NEW_ID}-*.svg"))
    assert not list(FIG10.glob("*.png")), "статические фигуры л10 — только SVG-пары"
    assert [e["cell"] for e in m["interact"]] == ["Av2rA3xrM_tL", "8b4ToC1BUr4u", "code-035"]
    assert all(e["status"] == "ok" and len(e["frames"]) == 20 for e in m["interact"])


def _svg_flat_texts(name):
    """Тексты `<text>` без тегов и пробелов: маттекст разбит по глифам, «1.85» складывается из «1», «.», «8», «5»."""
    svg = (FIG10 / name).read_text(encoding="utf-8")
    return [re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", t)) for t in re.findall(r"<text[^>]*>(.*?)</text>", svg, flags=re.S)]


def test_inv_58c_3_new_pairs_are_themed_text():
    """ENV-58c-3: текст — `<text>`; light — белый холст, без тёмного текста; dark — текст тёмной темы, без белого;
    наборы текстов в паре равны; цвета данных efficacy/futility сохранены в обеих темах."""
    for name in L10_NEW_FIGURES:
        svg = (FIG10 / name).read_text(encoding="utf-8")
        assert svg.count("<text") >= 10, name
        white = len(re.findall(r"white|#ffffff", svg, flags=re.I))
        if name.endswith("-light.svg"):
            assert white >= 1 and DARK_TEXT not in svg, name
        else:
            assert white == 0 and DARK_TEXT in svg, name
        for color in ("#1b9e77", "#d95f02"):
            assert color in svg, (name, color)
    for k in (1, 2, 3):
        texts = [_svg_flat_texts(f"{L10_NEW_ID}-{k}{t}.svg") for t in ("-light", "-dark")]
        assert texts[0] == texts[1] and len(texts[0]) >= 10, k
        assert any("Шаг" in t or "Инициализация" in t for t in texts[0]), k   # заголовок рисунка — текстом


def _l10_make_figures():
    spec = importlib.util.spec_from_file_location("l10_make_figures", _l10_notebook_path().parent / "assets" / "make_figures.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_inv_58c_4_numbers_match_make_figures_and_animation_paragraph():
    """ENV-58c-4: исполнение источника ячейки (Agg) печатает ровно сохранённый текст и строит три фигуры; точки
    отсечения, Δα, Δβ и плотности по взглядам совпадают с `run_recursion()` скрипта; числа на SVG — эти же
    значения; доли информации, массы по взглядам и ΣΔβ = β из абзаца анимации равны выводу ячейки."""
    nb = _load(_l10_notebook_path())
    cell = next(c for c in nb["cells"] if _cid(c) == L10_NEW_ID)
    ns = {"np": np, "stats": stats, "norm": stats.norm, "math": math, "plt": plt}
    out, created = _exec_cell(_src(cell), L10_NEW_ID, ns)
    plt.close("all")
    stored = "".join("".join(o["text"]) for o in cell["outputs"] if o["output_type"] == "stream")
    assert out == stored and len(created) == 3, (out, stored, created)
    grid, looks = ns["grid"], ns["looks"]
    ref_grid, ref = _l10_make_figures().run_recursion()
    assert np.array_equal(grid, ref_grid) and len(looks) == len(ref) == 5
    for mine, theirs in zip(looks, ref):
        for key in ("t", "eb", "fb", "d_alpha", "d_beta"):
            assert mine[key] == theirs[key], (key, mine[key], theirs[key])          # та же сетка и та же рекурсия
        assert np.allclose(mine["p_eff"], theirs["p_eff"], rtol=0, atol=1e-12)
        assert np.allclose(mine["p_fut"], theirs["p_fut"], rtol=0, atol=1e-12)
    mass = ns["mass"]
    L1, L2, d = looks[0], looks[1], looks[1]["t"] - looks[0]["t"]
    theta = ns["theta_ill"]
    minus = lambda v: f"{v:.2f}".replace("-", "\u2212")                           # в SVG минус — U+2212
    on_svg = {k: "".join(_svg_flat_texts(f"{L10_NEW_ID}-{k}-light.svg")) for k in (1, 2, 3)}
    for needle in (f"{L1['t']:.2f}", f"{theta * L1['t']:.2f}"):                     # (t_1=0.30, θt_1=0.75)
        assert needle in on_svg[1], needle
    for needle in (minus(L1["eb"]), minus(L1["fb"]), f"{L1['d_alpha']:.4f}", f"{L1['d_beta']:.4f}"):
        assert needle in on_svg[2], needle
    for needle in (f"{theta * L2['t']:.2f}", f"{mass(L1['p_fut'], grid):.2f}", f"{mass(L2['p_fut'], grid):.2f}",
                   f"{L2['t']:.2f}", f"{d:.2f}"):
        assert needle in on_svg[3], needle
    # абзац анимации: t = 0,30; 0,50; 0,70; 0,85; 1,00; масса 1,00→0,97→0,76→0,43→0,21; ΣΔβ = β = 0,20
    anchor = _src(next(c for c in nb["cells"] if _cid(c) == L10_ANCHOR))
    rus = lambda v: f"{v:.2f}".replace(".", "{,}")
    assert "$t = " + ";\\ ".join(rus(L["t"]) for L in looks) + "$" in anchor
    assert "$" + "\\to".join(rus(mass(L["p_fut"], grid)) for L in looks) + "$" in anchor
    assert f"{sum(L['d_beta'] for L in looks):.2f}" == f"{ns['beta_ill']:.2f}" == "0.20"
    assert "$\\beta=0{,}20$" in anchor and f"$1-\\beta={rus(1 - ns['beta_ill'])}$" in anchor


def test_inv_58_4_detector_foreign_figure_open_before_exec_is_not_counted():
    """ENV-64, детектор сценария полного прогона: до исполнения открыта чужая фигура (утечка earlier-теста).
    Прежнее абсолютное условие `len(plt.get_fignums()) == 2` при этом красное (3); `_exec_cell` считает только фигуры
    исполнения — л02 две, л10 три, печать та же; после `plt.close("all")` открытых фигур нет (тест не утекает дальше)."""
    cases = ((_notebook_path(), NEW_ID, {"np": np, "stats": stats, "plt": plt}, 2),
             (_l10_notebook_path(), L10_NEW_ID, {"np": np, "stats": stats, "norm": stats.norm, "math": math, "plt": plt}, 3))
    try:
        for path, cid, ns, want in cases:
            plt.close("all")                                       # сценарий задаём сами: ровно одна чужая фигура
            foreign = plt.figure()
            assert foreign.number in plt.get_fignums()
            cell = next(c for c in _load(path)["cells"] if _cid(c) == cid)
            out, created = _exec_cell(_src(cell), cid, ns)
            stored = "".join("".join(o["text"]) for o in cell["outputs"] if o["output_type"] == "stream")
            assert out == stored and len(created) == want, (cid, created)            # чужая фигура в счёт не попадает
            assert len(plt.get_fignums()) == want + 1, plt.get_fignums()            # она всё ещё открыта — 3, как в прогоне
            plt.close("all")
            assert plt.get_fignums() == []
    finally:
        plt.close("all")


