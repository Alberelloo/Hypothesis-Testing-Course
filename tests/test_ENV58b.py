"""ENV-58b — графики л16 «метод Фишера» из кода, а не картинки.

Инварианты (specs/ENV-58.md, декомпозиция 58b; reports/audit-visualizations.md §5.1, строка B):

  ENV-58-5  детектор л16   в markdown-ячейках л16 растровые вставки — ровно четыре иллюстрации перечня (схема методов,
                           картинка из Википедии с подписью об источнике, примеры funnel/forest plot); возвращение
                           картинки в любую markdown-ячейку л16, подмена/удаление иллюстрации — красные.
  ENV-58-6  структурный    пять code-ячеек `l16-fisher-*` — каждая сразу после своей markdown-части, перед `gen032`;
                           источник — сидированное облако `default_rng(16)` из 100 500 пар (тот же генератор во всех
                           картинках), рисует код, а не вставляет файл; в выводах по одной фигуре и печать чисел.
  ENV-58-7  структурный    манифест `figures/l16` согласован: `notebook_sha256` равен sha256 ноутбука; пять новых пар
                           light/dark `<id>-{light,dark}.svg` с совпадающими sha256, без PNG; прежние 6 ячеек на месте.
  ENV-58-8  themes         у каждой новой пары текст — `<text>`, light — белый холст без тёмного текста, dark — текст
                           тёмной темы без белого, наборы текстов в паре равны; вес ≤ 250 КБ: облако из 100 500 точек
                           лежит в SVG одним растровым слоем `<image>` (векторные маркеры весили бы мегабайты).
  ENV-58-9  модель         исполнение источников пяти ячеек (Agg, после `gen002`) печатает ровно сохранённый текст и
                           строит по одной фигуре; числа в тексте — из вывода: «100 500 комбинаций» = размер облака,
                           «≃ 0.18» и «P[0.051, 0.051] = 0.018» — доли красных (округление до 2 и 3 знаков); формула
                           p(1 − ln p) совпадает со scipy (`gen032`).
"""
import contextlib
import hashlib
import io
import json
import re
import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from scipy import stats  # noqa: E402

from exec_helpers import ROOT  # noqa: E402

BASE64_ITEM = re.compile(r"!\[[^\]]*\]\(data:image/([a-z]+);base64,([^)]+)\)|<img\b[^>]*\bsrc=\"data:image/([a-z]+);base64,([^\"]+)\"")
DARK_TEXT = "#e8eaed"     # figures/restyle.py: DARK_TEXT (--text тёмной темы)


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _cid(cell):
    return (cell.get("metadata") or {}).get("id") or cell.get("id")


def _src(cell):
    s = cell["source"]
    return "".join(s) if isinstance(s, list) else s


L16_FIG = ROOT / "figures" / "l16"
L16_SRC = "Q_KhgE4I1D-Q"
# порядок ячеек после разбивки: markdown-часть → её code-ячейка
L16_ORDER = [L16_SRC, "l16-fisher-pairs", "fisher-md-cloud", "l16-fisher-cloud", "fisher-md-swap", "l16-fisher-swap",
             "fisher-md-region", "l16-fisher-region", "fisher-md-0051", "l16-fisher-region-0051", "fisher-md-interpretation"]
L16_NEW_MD = [L16_SRC, "fisher-md-cloud", "fisher-md-swap", "fisher-md-region", "fisher-md-0051", "fisher-md-interpretation"]
L16_NEW_CODE = [cid for cid in L16_ORDER if cid.startswith("l16-fisher-")]
L16_OLD_CELLS = {"gen014", "gen026", "gen042", "gen048", "b10d-estimate", "b10d-funnel"}   # 6 пар до задачи
L16_CLOUD = L16_NEW_CODE[1:]          # в этих фигурах облако — один растровый слой внутри SVG
# ENV-58b: растровые вставки в markdown л16 — ровно четыре иллюстрации (схема методов, картинка из Википедии с подписью
# об источнике, примеры funnel/forest plot); графики строит код. Ключ — id ячейки, значение — [(mime, sha256 payload)] по порядку.
L16_ILLUSTRATIONS = {
    "gZk8szowOJjx": [("image/png", "cdb8f43b7723326da33785b260db75b600fc74bf8905453f74ce411fa10d6320")],   # схема методов мета-анализа
    "fisher-md-interpretation": [("image/png", "9be411a952cc0bdb923e0cf182bc3d557752deb47d7fe77b25d7313c5679784d")],  # линии уровня (Википедия)
    "Ru9T-SuGEa-I": [("image/png", "a3dd0d8c73ecc6fb9bf3e17cf659a94b1982588cb34e076a27566386292c7fcf"),   # пример funnel plot
                    ("image/png", "e33dd2d2299abf581b7e504a9008cfdc44538457f6be442c49ade17080b4c8af")],   # пример forest plot
}
L16_WIKI_ATTRIBUTION = "*Источник: Википедия; точный файл и лицензия не установлены.*"
DATA_URI = re.compile(r"data:image/[a-z]+;base64,[A-Za-z0-9+/=]+")


def _l16_notebook_path():
    course = ROOT / "1. Дизайн и анализ экспериментов"
    hits = [d for d in course.iterdir() if d.is_dir() and d.name.split(". ", 1)[0] == "16"]
    assert len(hits) == 1, hits
    return hits[0] / "lecture.ipynb"


def base64_image_errors_l16(nb):
    """ENV-178 (детектор л16): каждая растровая вставка `data:image/*;base64` в markdown обязана быть иллюстрацией
    перечня (та же ячейка, mime, payload, по порядку); любая иная — ошибка; пропавшая иллюстрация перечня — тоже."""
    seen, errs = {}, []
    for k, c in enumerate(nb["cells"]):
        if c["cell_type"] != "markdown":
            continue
        cid = _cid(c) or f"#{k}"
        for m in BASE64_ITEM.finditer(_src(c)):
            mime, payload = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
            want = L16_ILLUSTRATIONS.get(cid, [])
            pos = seen.get(cid, 0)
            if pos < len(want) and f"image/{mime}" == want[pos][0] and hashlib.sha256(payload.encode("ascii")).hexdigest() == want[pos][1]:
                seen[cid] = pos + 1
            else:
                errs.append(f"16: markdown-ячейка {cid}: растровая вставка image/{mime} вне перечня иллюстраций ENV-58b")
    missing = [f"16: иллюстрация перечня ENV-58b отсутствует: {cid} ({mime})"
               for cid, items in L16_ILLUSTRATIONS.items() for pos, (mime, _sha) in enumerate(items) if seen.get(cid, 0) <= pos]
    return errs + missing


def test_inv_58_5_l16_markdown_has_no_base64_charts():
    """ENV-58b / ENV-178: в markdown л16 — ровно четыре иллюстрации перечня, графиков-картинок нет; иллюстрация из
    Википедии осталась с подписью об источнике; пять бывших картинок — теперь выводы code-ячеек."""
    nb = _load(_l16_notebook_path())
    assert base64_image_errors_l16(nb) == []
    by = {_cid(c): c for c in nb["cells"]}
    assert all(by[cid]["cell_type"] == "markdown" for cid in L16_NEW_MD)
    for cid in L16_NEW_MD:
        assert _src(by[cid]).count("base64,") == len(L16_ILLUSTRATIONS.get(cid, [])), cid   # только иллюстрации перечня
    wiki = _src(by["fisher-md-interpretation"])
    assert wiki.count("base64,") == 1 and L16_WIKI_ATTRIBUTION in wiki
    for cid in L16_NEW_MD[:-1]:
        assert "base64" not in _src(by[cid]), cid
    assert "Метод предложил Рональд Фишер в 1934 году" in _src(by[L16_SRC])           # текст частей не тронут
    assert "P[0.051, 0.051] = 0.018" in wiki and "хотя бы в одном" in wiki           # интерпретация — в одной ячейке


def test_inv_58_5_l16_detector_returned_picture_is_red(tmp_path):
    """ENV-58b, детектор: возвращение `![](data:image/png;base64,…)` в любую markdown-ячейку л16 (и `<img src="data:…">`),
    подмена payload иллюстрации, вставка второй картинки в ячейку с иллюстрацией и удаление иллюстрации — красные;
    нетронутая копия — зелёная."""
    path = _l16_notebook_path()
    nb = _load(path)
    assert base64_image_errors_l16(nb) == []
    outside = "16: markdown-ячейка {cid}: растровая вставка image/png вне перечня иллюстраций ENV-58b"
    for cid in (L16_SRC, "fisher-md-cloud", "fisher-md-interpretation"):
        target = next(c for c in nb["cells"] if _cid(c) == cid)
        orig = _src(target)
        for payload in ("![x](data:image/png;base64,iVBORw0KGgo=)", '<img alt="x" src="data:image/png;base64,R0lG">'):
            target["source"] = [orig, "\n", payload]
            copy = tmp_path / f"l16_{cid}_{len(payload)}.ipynb"
            copy.write_text(json.dumps(nb, ensure_ascii=False), encoding="utf-8")
            assert base64_image_errors_l16(_load(copy)) == [outside.format(cid=cid)]
        target["source"] = [orig]
    for cid in L16_ILLUSTRATIONS:
        pic = next(c for c in nb["cells"] if _cid(c) == cid)
        src = _src(pic)
        n = len(L16_ILLUSTRATIONS[cid])
        assert src.count("base64,") == n, cid
        outside_here = outside.format(cid=cid)
        gone = [f"16: иллюстрация перечня ENV-58b отсутствует: {cid} ({mime})" for mime, _sha in L16_ILLUSTRATIONS[cid]]
        # подмена первого payload: испорченная вставка и все следующие за ней (указатель перечня не сдвинулся) — «вне перечня»,
        # все иллюстрации ячейки — пропавшие; удаление — только пропавшие; лишняя картинка в конце — одна «вне перечня»
        for bad, want in ((src.replace("base64,", "base64,R0lG", 1), [outside_here] * n + gone),
                          (BASE64_ITEM.sub("", src), gone),
                          (src + "\n![y](data:image/png;base64,R0lG)", [outside_here])):
            pic["source"] = [bad]
            copy = tmp_path / f"l16_pic_{cid}_{len(bad)}.ipynb"
            copy.write_text(json.dumps(nb, ensure_ascii=False), encoding="utf-8")
            assert base64_image_errors_l16(_load(copy)) == want, (cid, want)
        pic["source"] = [src]
    assert base64_image_errors_l16(_load(path)) == []


def test_inv_58_6_l16_cells_placement_source_and_outputs():
    """ENV-58b-6: пять code-ячеек — каждая сразу после своей markdown-части и перед `gen032`; источник — сидированное
    облако `default_rng(16)` из 100 500 пар (рисует код, а не вставляет файл); в выводах по одной фигуре image/png,
    у ячеек с числами — печать; `execution_count` пуст, как у новой ячейки ENV-58a."""
    nb = _load(_l16_notebook_path())
    ids = [_cid(c) for c in nb["cells"]]
    k = ids.index(L16_SRC)
    assert ids[k:k + len(L16_ORDER)] == L16_ORDER and ids[k + len(L16_ORDER)] == "gen032"
    by = {_cid(c): c for c in nb["cells"]}
    for cid in L16_NEW_CODE:
        cell = by[cid]
        assert cell["cell_type"] == "code" and cell.get("execution_count") is None, cid
        src = _src(cell)
        assert "base64" not in src and "imread" not in src and ".png" not in src and ".svg" not in src, cid
        pngs = [o for o in cell["outputs"] if "image/png" in (o.get("data") or {})]
        assert len(pngs) == 1 and pngs[0]["output_type"] == "display_data", cid
        assert all(o["output_type"] in ("stream", "display_data") for o in cell["outputs"]), cid
    cloud = _src(by["l16-fisher-cloud"])
    for needle in ("N_PAIRS = 100_500", "np.random.default_rng(16)", "fisher_rng.random((N_PAIRS, 2))", "rasterized=True"):
        assert needle in cloud, needle
    for cid in L16_NEW_CODE[2:4]:
        src = _src(by[cid])
        assert "pairs" in src and "default_rng(" not in src, cid    # то же облако `pairs`, нового генератора нет
    assert "fisher_picture((0.051, 0.051))" in _src(by["l16-fisher-region-0051"])
    assert "def fisher_picture" in _src(by["l16-fisher-region"])
    streams = {cid: ["".join(o["text"]) for o in by[cid]["outputs"] if o["output_type"] == "stream"] for cid in L16_NEW_CODE}
    assert [streams[cid] for cid in (L16_NEW_CODE[0], L16_NEW_CODE[2])] == [[], []]            # только фигура
    assert streams["l16-fisher-cloud"] == ["комбинаций на графике: 100 500\n"]
    assert re.fullmatch(r"P\[0\.05, 0\.9\]: красных [\d ]+ из 100 500, red/\(red\+blue\) = 0\.18\d\d, формула 0\.1845\n",
                        streams["l16-fisher-region"][0]), streams
    m = re.fullmatch(r"P\[0\.051, 0\.051\]: красных ([\d ]+) из 100 500, red/\(red\+blue\) = (0\.0\d{3}), формула 0\.0181\n",
                     streams["l16-fisher-region-0051"][0])
    assert m and f"{float(m.group(2)):.3f}" == "0.018", streams      # доля красных округляется до числа в тексте лекции


def test_inv_58_7_l16_manifest_matches_notebook_and_files():
    """ENV-58b-7: манифест `figures/l16` — ключ ноутбука равен sha256 файла; пять новых ячеек — по одной паре
    light/dark `<id>-{light,dark}.svg` с совпадающими sha256, без PNG; прежние 6 ячеек на месте (всего 11 записей)."""
    m = _load(L16_FIG / "manifest.json")
    assert m["notebook_sha256"] == hashlib.sha256(_l16_notebook_path().read_bytes()).hexdigest()
    by_cell = {}
    for f in m["figures"]:
        by_cell.setdefault(f["cell"], []).append(f)
        for side in ("light", "dark"):
            data = (L16_FIG / f[side]).read_bytes()
            assert hashlib.sha256(data).hexdigest() == f[f"{side}_sha256"], f[side]
    assert L16_OLD_CELLS <= set(by_cell) and sum(len(v) for k, v in by_cell.items() if k in L16_OLD_CELLS) == 6
    assert set(by_cell) == L16_OLD_CELLS | set(L16_NEW_CODE), sorted(set(by_cell) - L16_OLD_CELLS - set(L16_NEW_CODE))
    for cid in L16_NEW_CODE:
        assert [(f["light"], f["dark"]) for f in by_cell[cid]] == [(f"{cid}-light.svg", f"{cid}-dark.svg")], cid
        assert not list(L16_FIG.glob(f"{cid}-[0-9]-*.svg")) and not list(L16_FIG.glob(f"{cid}*.png")), cid


def test_inv_58_8_l16_pairs_are_themed_text_and_light():
    """ENV-58b-8: у каждой новой пары текст — `<text>`; light — белый холст, без тёмного текста темы; dark — текст
    цвета тёмной темы, без белого (data-URI растрового слоя перед подсчётом вырезается: base64 может содержать «white»);
    светлая и тёмная — одна и та же фигура (тот же набор текстов). Вес: каждый файл ≤ 250 КБ; облако из 100 500 точек —
    один встроенный растровый слой `<image>` (векторные маркеры весили бы мегабайты), у фигуры с двумя парами его нет."""
    def plain(svg):
        return DATA_URI.sub("DATAURI", svg)
    for cid in L16_NEW_CODE:
        light = (L16_FIG / f"{cid}-light.svg").read_text(encoding="utf-8")
        dark = (L16_FIG / f"{cid}-dark.svg").read_text(encoding="utf-8")
        for name, svg in ((f"{cid}-light.svg", light), (f"{cid}-dark.svg", dark)):
            assert (L16_FIG / name).stat().st_size <= 250_000, name
            assert svg.count("<text") >= 10, name                              # заголовок, подписи осей, 12 меток делений
        assert plain(light).count("white") + plain(light).lower().count("#ffffff") >= 1 and DARK_TEXT not in plain(light), cid
        assert plain(dark).count("white") == 0 and plain(dark).lower().count("#ffffff") == 0 and DARK_TEXT in plain(dark), cid
        texts = [re.findall(r"<text[^>]*>([^<]*)</text>", plain(s)) for s in (light, dark)]
        assert texts[0] == texts[1] and len(texts[0]) >= 10, cid
        n_images = 1 if cid in L16_CLOUD else 0                                     # облако — один растровый слой
        assert light.count("<image") == n_images and dark.count("<image") == n_images, cid
        assert ("data:image/png;base64," in light) == (cid in L16_CLOUD), cid
        assert light.startswith("<?xml") and dark.startswith("<?xml") and "viewBox" in light


def _exec_cell(src, name, ns):
    """ENV-64b: исполнение источника ячейки (Agg) → (stdout, номера фигур, созданных исполнением). Число фигур —
    разность `plt.get_fignums()` до/после, а не абсолютное (тот же приём, что `test_ENV58._exec_cell`, ENV-64): pyplot —
    глобальное состояние процесса pytest, и в полном прогоне к моменту теста может быть открыта фигура, оставленная
    earlier-тестом (2 вместо 1 в первой итерации). Вызывающий после исполнения делает `plt.close("all")` — дальше
    состояние не утекает."""
    before = set(plt.get_fignums())
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        exec(compile(src, name, "exec"), ns)
    return out.getvalue(), set(plt.get_fignums()) - before


def _stored_streams(by):
    return ["".join("".join(o["text"]) for o in by[cid]["outputs"] if o["output_type"] == "stream") for cid in L16_NEW_CODE]


def _run_l16_cells(by):
    """ENV-64b: `gen002` (тема, палитра, rng — как в ноутбуке) и следом пять `l16-fisher-*` ячеек, внутри
    `matplotlib.rc_context()` → (ns, streams, created, open_at_count): печать ячеек, число фигур, созданных каждой
    (разность до/после), и абсолютное число открытых фигур pyplot в момент подсчёта — по нему детектор отличает чужую
    фигуру от фигуры исполнения. После каждой ячейки `plt.close("all")` — как было до правки: состояние не утекает
    следующим тестам."""
    ns, streams, created, open_at_count = {}, [], [], []
    with matplotlib.rc_context(), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        exec(compile(_src(by["gen002"]), "gen002", "exec"), ns)
        for cid in L16_NEW_CODE:
            out, figs = _exec_cell(_src(by[cid]), cid, ns)
            streams.append(out)
            created.append(len(figs))
            open_at_count.append(len(plt.get_fignums()))
            plt.close("all")
    return ns, streams, created, open_at_count


def test_inv_58_9_l16_cloud_reproduces_outputs_and_numbers_in_text():
    """ENV-58b-9: исполнение источников пяти ячеек (Agg, после ячейки настройки `gen002`) печатает ровно сохранённый
    текст и строит по одной фигуре; облако — 100 500 пар; числа в тексте — из вывода: «100 500 комбинаций» = размер
    облака, «≃ 0.18» и «P[0.051, 0.051] = 0.018» — доли красных, округлённые до 2 и 3 знаков; формула p(1 − ln p)
    совпадает со `scipy.stats.combine_pvalues(..., "fisher")` — тем методом, что в `gen032`."""
    nb = _load(_l16_notebook_path())
    by = {_cid(c): c for c in nb["cells"]}
    ns, streams, figs, _ = _run_l16_cells(by)
    stored = _stored_streams(by)
    assert streams == stored and figs == [1] * 5, (streams, stored, figs)
    pairs = ns["pairs"]
    assert ns["N_PAIRS"] == 100_500 and pairs.shape == (100_500, 2)
    assert np.array_equal(pairs, np.random.default_rng(16).random((100_500, 2)))     # облако воспроизводится по сиду
    assert f'комбинаций на графике: {ns["thousands"](len(pairs))}\n' == stored[1]
    red_045 = int((pairs.prod(axis=1) <= 0.045).sum())
    red_0051 = int((pairs.prod(axis=1) <= 0.051 ** 2).sum())
    assert re.search(rf"P\[0\.05, 0\.9\]: красных {ns['thousands'](red_045)} из 100 500", stored[3])
    assert re.search(rf"P\[0\.051, 0\.051\]: красных {ns['thousands'](red_0051)} из 100 500", stored[4])
    share_045, share_0051 = red_045 / 100_500, red_0051 / 100_500
    assert f"{share_045:.4f}" in stored[3] and f"{share_0051:.4f}" in stored[4]
    for pair in ((0.05, 0.9), (0.051, 0.051)):
        p = pair[0] * pair[1]
        assert f"{p * (1 - np.log(p)):.4f}" == f"{stats.combine_pvalues(pair, 'fisher').pvalue:.4f}"
    md = {cid: _src(by[cid]) for cid in L16_NEW_MD}
    assert "100500 комбинаций" in md["fisher-md-cloud"] and "100 500 комбинаций" in md["fisher-md-region"]   # = размер облака
    assert r"\simeq 0.18$" in md["fisher-md-0051"] and f"{share_045:.2f}" == "0.18"
    assert "P[0.051, 0.051] = 0.018" in md["fisher-md-interpretation"] and f"{share_0051:.3f}" == "0.018"
    assert ns["p_meta"] == share_0051


def test_inv_58_9_detector_foreign_figure_open_before_exec_is_not_counted():
    """ENV-64b, детектор сценария полного прогона: до исполнения открыта чужая фигура (утечка earlier-теста).
    Прежнее абсолютное условие `len(plt.get_fignums())` давало в первой итерации 2 — красное ([2, 1, 1, 1, 1] != [1]*5);
    `_exec_cell` считает только фигуры исполнения — по одной на ячейку, печать та же; после `plt.close("all")` открытых
    фигур нет (тест не утекает дальше)."""
    by = {_cid(c): c for c in _load(_l16_notebook_path())["cells"]}
    try:
        plt.close("all")                                       # сценарий задаём сами: ровно одна чужая фигура
        foreign = plt.figure()
        assert foreign.number in plt.get_fignums()
        _ns, streams, figs, open_at_count = _run_l16_cells(by)
        assert streams == _stored_streams(by) and figs == [1] * 5, (streams, figs)   # чужая фигура в счёт не попадает
        assert open_at_count == [2, 1, 1, 1, 1], open_at_count    # при подсчёте первой ячейки чужая ещё открыта — старое условие красное
        assert plt.get_fignums() == []                           # после close("all") открытых фигур нет
    finally:
        plt.close("all")
