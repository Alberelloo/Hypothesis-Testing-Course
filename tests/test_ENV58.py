"""ENV-58a — графики л02 «подглядывание» из кода, а не картинки.

Постановка — specs/ENV-58.md (декомпозиция 58a) и reports/audit-visualizations.md (л02 `BkqrvZre9LbJ`,
`W_q-Fxdq-JWW`: два PNG 2121×1060 прямо в markdown, кода нет). Теперь одна seed-ированная A/A-траектория
(z-пути — та же модель, что в ячейке про FWER при подглядывании: кумулятивная сумма дневных нормальных порций,
делённая на √шага) строится code-ячейкой `l02-peeking-pvalue` сразу после ячейки с вопросом о досрочной
остановке: две фигуры — момент подглядывания (данные правее ещё не собраны, серым) и та же траектория к концу
теста. SVG-пары light/dark — `figures/l02/l02-peeking-pvalue-{1,2}-{light,dark}.svg` (пайплайн ENV-09, ADR 0036);
base64 из markdown удалён. Правки ноутбука зарегистрированы слоем ENV-58a в `tests/test_AI_core_untouched.py`.

Инварианты:

  ENV-178 (детектор л02)  в markdown-ячейках л02 нет растровых вставок `data:image/*;base64`; возвращение
                          картинки в любую markdown-ячейку л02 — красный.
  ENV-58-1  структурный   новая code-ячейка стоит сразу после `BkqrvZre9LbJ`, перед `W_q-Fxdq-JWW`; её источник —
                          seed-ированная симуляция A/A z-путей (`default_rng`, `cumsum`, `sqrt`, нормальная ФР);
                          в выводах две фигуры `image/png` и печать чисел.
  ENV-58-2  структурный   манифест `figures/l02` согласован: `notebook_sha256` равен sha256 ноутбука; обе фигуры
                          новой ячейки зарегистрированы парами light/dark, sha256 файлов совпадают с записью;
                          прежние 14 ячеек фигур на месте.
  ENV-58-3  themes        у каждой новой пары: текст — `<text>` (matplotlibrc), light — белый холст и без тёмного
                          текста темы, dark — цвет текста тёмной темы и без белого холста.
  ENV-58-4  модель        траектория ведёт себя как в alt-текстах прежних картинок: p-value в середине теста
                          ≥ 3 дня подряд ниже α, к концу — выше α; исполнение источника ячейки в Agg печатает ровно
                          тот текст, что сохранён в ноутбуке, и строит две фигуры.
"""
import contextlib
import hashlib
import io
import json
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
NEW_ID = "l02-peeking-pvalue"
ANCHOR, AFTER = "BkqrvZre9LbJ", "W_q-Fxdq-JWW"   # из этих markdown-ячеек убраны base64-картинки
# 14 ячеек / 17 SVG-пар до задачи. Ячейка таблицы FWER без id, её фигура именуется по позиции (`c<индекс>`): новая ячейка
# ENV-58a сдвинула её со 100-й на 101-ю — те же байты, что были в `c100-{light,dark}.svg` (C101_SHA256).
OLD_CELLS = {"2GdBVwDU2DAP", "Cqjv9hNrZXpa", "E2tV7JY0ibGs", "JNAjYPDtFpqr", "b14-plot", "c101", "c15", "c18",
             "c41", "c77", "ccHNAKI-eeR2", "iGIwYXzdEJtL", "uDE0R3oOeeMP", "wSztvHafQ2z0"}
C101_SHA256 = {"light": "60a1925f0779a796ad4ec0d9141953205c14eee3a8b1e55542c20c68034ac3d2",   # sha256 прежних c100-*.svg
               "dark": "03d656acc8d20f79a05a3fe2bdd216e5f07b47f9ebfe1c5f3609f4b54fb54270"}     # (манифест л02 до ENV-58a)
NEW_FIGURES = [f"{NEW_ID}-{k}{theme}.svg" for k in (1, 2) for theme in ("-light", "-dark")]
BASE64_IMG = re.compile(r"!\[[^\]]*\]\(data:image/[a-z]+;base64,|<img\b[^>]*\bsrc=\"data:image/[a-z]+;base64,")
BASE64_ITEM = re.compile(r"!\[[^\]]*\]\(data:image/([a-z]+);base64,([^)]+)\)|<img\b[^>]*\bsrc=\"data:image/([a-z]+);base64,([^\"]+)\"")
DARK_TEXT = "#e8eaed"     # figures/restyle.py: DARK_TEXT (--text тёмной темы)
# ENV-178: после ENV-58a растровые вставки в markdown л02 — ровно две иллюстрации (перечень отчёта об аудите §4.2;
# графики строит код). Ключ ячейки — id, а без id — «#<индекс>»; в скобках — mime и sha256 payload.
ILLUSTRATIONS = {
    ("#6", "image/png"): "d4b31fba2962300d7377295123ff9e284089eaa80c26bc6b78fe0b67d06a84ed",          # пирамида иерархии доказательности
    ("EKCHvEqVdW_c", "image/jpeg"): "745c03b58bd3efee96f927c3897709fee86effb36777c3ae985f3fe5d589ad5c",  # ошибки I и II рода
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
    """ENV-178 (детектор л02): каждая растровая вставка `data:image/*;base64` в markdown обязана быть иллюстрацией
    перечня (та же ячейка, mime и payload); любая иная — ошибка; пропавшая иллюстрация перечня — тоже."""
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


def test_inv_178_l02_markdown_has_no_base64_images():
    """ENV-178: в markdown л02 — ровно две иллюстрации перечня (пирамида доказательности, ошибки I/II рода), графиков-картинок
    нет; обе бывшие ячейки (`BkqrvZre9LbJ`, `W_q-Fxdq-JWW`) — текст без вставок."""
    nb = _load(_notebook_path())
    assert base64_image_errors(nb) == []
    by = {_cid(c): c for c in nb["cells"]}
    for cid in (ANCHOR, AFTER):
        assert by[cid]["cell_type"] == "markdown" and "base64" not in _src(by[cid]), cid
    assert "Может быть, есть смысл досрочно остановить эксперимент" in _src(by[ANCHOR])   # текст ячеек не тронут
    assert "2. Гарантии критерия рассчитаны на заранее фиксированную выборку" in _src(by[AFTER])


def test_inv_178_detector_returned_picture_is_red(tmp_path):
    """ENV-178, детектор: возвращение `![](data:image/png;base64,…)` в markdown л02 (и `<img src="data:…">`), вставка в
    другую ячейку, подмена payload иллюстрации и удаление иллюстрации — красные; нетронутая копия — зелёная."""
    path = _notebook_path()
    nb = _load(path)
    assert base64_image_errors(nb) == []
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
    assert src.count("base64,") == 1
    changed = "02: markdown-ячейка EKCHvEqVdW_c: растровая вставка image/jpeg вне перечня иллюстраций ENV-178"
    gone = "02: иллюстрация перечня ENV-178 отсутствует: EKCHvEqVdW_c (image/jpeg)"
    for bad, want in ((src.replace("base64,", "base64,R0lG"), [changed, gone]),   # подмена payload: иная вставка + пропавшая
                      (BASE64_ITEM.sub("", src), [gone])):                         # удаление иллюстрации
        pic["source"] = [bad]
        copy = tmp_path / f"pic_{len(bad)}.ipynb"
        copy.write_text(json.dumps(nb, ensure_ascii=False), encoding="utf-8")
        assert base64_image_errors(_load(copy)) == want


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
    с совпадающими sha256; прежние 14 ячеек (17 пар) на месте."""
    m = _load(FIG / "manifest.json")
    assert m["notebook_sha256"] == hashlib.sha256(_notebook_path().read_bytes()).hexdigest()
    by_cell = {}
    for f in m["figures"]:
        by_cell.setdefault(f["cell"], []).append(f)
        for side in ("light", "dark"):
            data = (FIG / f[side]).read_bytes()
            assert hashlib.sha256(data).hexdigest() == f[f"{side}_sha256"], f[side]
    assert OLD_CELLS <= set(by_cell), sorted(OLD_CELLS - set(by_cell))
    assert sum(len(v) for k, v in by_cell.items() if k in OLD_CELLS) == 17
    shifted = by_cell["c101"][0]   # фигура FWER-ячейки: сдвиг позиции не поменял ни байта картинки
    assert (shifted["light"], shifted["dark"]) == ("c101-light.svg", "c101-dark.svg")
    assert (shifted["light_sha256"], shifted["dark_sha256"]) == (C101_SHA256["light"], C101_SHA256["dark"])
    assert not list(FIG.glob("c100-*.svg")), "устаревшие c100-*.svg (та же фигура, прежняя позиция) не удалены"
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


def test_inv_58_4_trajectory_behaves_like_alt_texts_and_reproduces_output():
    """ENV-58-4: исполнение источника ячейки (Agg) печатает ровно сохранённый в ноутбуке текст, строит две фигуры;
    траектория: p-value в середине ≥ 3 дня подряд ниже α, к концу — выше α (alt-тексты прежних картинок)."""
    nb = _load(_notebook_path())
    cell = next(c for c in nb["cells"] if _cid(c) == NEW_ID)
    ns = {"np": np, "stats": stats, "plt": plt}
    out = io.StringIO()
    with warnings.catch_warnings(), contextlib.redirect_stdout(out):
        warnings.simplefilter("ignore")
        exec(compile(_src(cell), NEW_ID, "exec"), ns)
    n_figs = len(plt.get_fignums())
    plt.close("all")
    stored = "".join("".join(o["text"]) for o in cell["outputs"] if o["output_type"] == "stream")
    assert out.getvalue() == stored and n_figs == 2, (out.getvalue(), stored, n_figs)
    p, alpha, days = ns["p_daily"], ns["alpha"], ns["days"]
    assert alpha == 0.05 and len(p) == 14 and days[0] == 1 and days[-1] == 14
    assert ns["peek_day"] == 6 and p[ns["peek_day"] - 1] < alpha            # момент подглядывания — внутри серии
    run = ns["run_below"][ns["i"]]
    below_mid = [d + 1 for d in range(3, 7) if run[d] >= 3]
    assert below_mid and (p[3:7] < alpha / 2).sum() >= 3, (below_mid, p)   # в середине — заметно ниже α ≥ 3 дня подряд
    assert p[0] > alpha and p[-1] > alpha and (p[:ns["peek_day"]] < alpha).sum() >= 3, p   # в начале и к концу — выше α
    assert f"в последний (14-й) день p = {p[-1]:.3f}" in stored                # число в печати — из массива
