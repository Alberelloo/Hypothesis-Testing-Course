"""Тесты V2 (тестер): осмысленный alt markdown-картинок, MIME WebP в 05, строка источника в 16 (specs/V2.md).

BASE = родитель первого коммита с темой «V2:» (env `V2_BASE`); REV = последний коммит «V2:», меняющий *.ipynb
(env `V2_REV`). Ноутбуки и файлы читаются через `git show REV:path` и парсятся через json (без nbformat).

Слои:
- INV-1 контентный: каждая ссылка `![alt](…)` markdown-ячеек пяти ноутбуков на REV проходит проверку alt
  (длина 30–200, без `$`, `\\`, имён файлов и расширений, без `image`, без дробей и процентов). Всего 23 ссылки
  (21 картинка спеки + два неизменных `l10_trunc`/`l10_recursion`). Таблица 21 строки: alt равен спеке либо
  отличие перечислено в `reports/coder-V2.md` с номером строки. Детектор: на BASE проверка красная.
- INV-2 структурный: по каждой markdown-ячейке с `data:image/` мультимножество base64-полезных нагрузок на REV
  равно BASE; MIME совпадает с сигнатурой (`UklGR`→webp, `iVBOR`→png, `/9j/`→jpeg, `R0lGOD`→gif).
  Детектор: на BASE три ячейки 05 (`UklGR` с `image/png`) красные.
- INV-3 структурный: ячейки вне таблицы json-равны BASE; ячейки таблицы равны после нормализации alt и MIME и
  удаления строки атрибуции в 16; metadata/nbformat равны; формат файла (отступ, EOF) совпадает с json-дампом.
  Детекторы мутациями в памяти: правка кода-ячейки, правка текста вне alt, отсутствие/дубль атрибуции, metadata.
- INV-4 контентный: в 16 сразу после 6-й картинки (`Q_KhgE4I1D-Q`) строка с «Википеди» и «не установлены»;
  в `docs/PROGRESS.md` (REV) запись «ожидает решения» с `Q_KhgE4I1D-Q` и запись V2 про «три WebP».
- INV-5 структурный: файлы коммитов «V2:» входят в белый список задачи; `test_Q17.py` не ослаблен (удалённых
  `assert` нет, удалённые строки — только перечисленные строки ревизии); сборка сайта (фикстура `built_site`).
  Полный не-slow набор проверяется отдельной командой (см. отчёт тестера), внутри pytest не запускается.
"""
import copy
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
from exec_helpers import ROOT  # noqa: E402

D = "1. Дизайн и анализ экспериментов/"
NBS = {
    "02": D + "02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb",
    "05": D + "05. Методы ускорения AB тестов/lecture.ipynb",
    "10": D + "10. Futility-анализ/lecture.ipynb",
    "11": D + "11. Switchback тестирование/lecture.ipynb",
    "16": D + "16. Мета-анализ AB тестов/lecture.ipynb",
}
QKH = "Q_KhgE4I1D-Q"
ATTR = "*Источник: Википедия; точный файл и лицензия не установлены.*\n\n"
REF_RX = re.compile(r"!\[([^\]]*)\]\(([^)]*)\)")
DATA_RX = re.compile(r"data:image/([a-z]+);base64,([A-Za-z0-9+/=]+)")
SIG = [("iVBOR", "png"), ("/9j/", "jpeg"), ("UklGR", "webp"), ("R0lGOD", "gif")]
COMMIT_OK = [
    *NBS.values(),
    "tests/test_Q17.py", "tests/test_V2.py", "tests/README.md", "docs/PROGRESS.md", "IMPROVEMENT-BACKLOG.md",
    "specs/V2.md",
]
REPORT_RX = re.compile(r"reports/[^/]+-V2\.md")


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


def _v2_commits():
    """Коммиты с темой «V2:» от старых к новым."""
    out = []
    for line in _git("log", "--reverse", "--format=%H%x1f%s").splitlines():
        sha, subj = line.split("\x1f", 1)
        if subj.startswith("V2:"):
            out.append(sha)
    return out


def _nb_changed(sha):
    files = _git("diff-tree", "--no-commit-id", "--name-only", "-r", sha).splitlines()
    return any(f.endswith(".ipynb") for f in files)


V2_COMMITS = _v2_commits()
assert V2_COMMITS, "нет коммитов «V2:»"
NB_COMMITS = [h for h in V2_COMMITS if _nb_changed(h)]
assert NB_COMMITS, "нет коммитов «V2:», меняющих ноутбук"
BASE = os.environ.get("V2_BASE") or _git("rev-parse", f"{V2_COMMITS[0]}^").strip()
REV = os.environ.get("V2_REV") or NB_COMMITS[-1]


def _src(cell):
    s = cell.get("source", "")
    return s if isinstance(s, str) else "".join(s)


def _cid(cell):
    return (cell.get("metadata") or {}).get("id") or cell.get("id")


def _refs(cell):
    """(alt, url) всех ссылок markdown-ячейки по спецификации: `!\\[([^\\]]*)\\]\\(`."""
    return [(m.group(1), m.group(2)) for m in REF_RX.finditer(_src(cell))]


# Таблица спеки: (№, ноутбук, локатор ячейки, ссылка (порядковый номер или подстрока url), alt по спеке).
# Локатор: ("id", id ячейки) или ("anchor", уникальная подстрока source).
TABLE = [
    (1, "02", ("anchor", "Справка: иерархия доказательности"), 0,
     "Пирамида иерархии доказательности: от мнений экспертов внизу к систематическим обзорам РКИ наверху"),
    (2, "02", ("anchor", "Популярная картинка на эту тему"), 0,
     "Популярная иллюстрация ошибок I и II рода на примере теста на беременность"),
    (3, "02", ("id", "BkqrvZre9LbJ"), 0,
     "Траектория p-value по дням теста: в середине теста p-value несколько дней ниже α"),
    (4, "02", ("id", "W_q-Fxdq-JWW"), 0,
     "Та же траектория p-value: к концу теста p-value поднимается выше порога α"),
    (5, "05", ("id", "395534058e95"), 0,
     "Схема стратифицированного сэмплирования: доли страт в контроле и тесте равны долям в популяции"),
    (6, "05", ("id", "ed472069ee99"), 0,
     "Схема постстратификации: группы случайные, среднее считается как взвешенная сумма средних по стратам"),
    (7, "05", ("id", "efdccde945d7"), 0,
     "Схема CUPAC: прогноз модели по признакам до теста используется как ковариата CUPED"),
    (8, "05", ("id", "0d753c3908f9"), 0,
     "Схема MLRATE: прогноз модели входит в регрессию вместе с индикатором группы"),
    (9, "10", ("id", "6_EN73xFVmBi"), "assets/l10_init.png",
     "Инициализация: две стартовые плотности положения процесса в момент первого взгляда, под H0 и под H1"),
    (10, "10", ("id", "6_EN73xFVmBi"), "assets/l10_conv.png",
     "Свёртка: каждая выжившая точка порождает гауссиану, их сумма даёт плотность на следующем взгляде"),
    (11, "11", ("id", "1noomfmlV61j"), 0,
     "Схема геохроносплитования Ситимобила: регионы по строкам, часовые слоты по столбцам, каждый слот случайно "
     "отнесён к тесту или контролю"),
    (12, "11", ("id", "B_YHilqHAxoX"), 0,
     "Схема сетевого эффекта: тестовые и контрольные пользователи делят общий ресурс, поэтому воздействие "
     "перетекает в контроль"),
    (13, "16", ("id", "gZk8szowOJjx"), 0,
     "Схема методов мета-анализа: количественный синтез размеров эффекта и синтез значимостей"),
    (14, "16", ("id", QKH), 0,
     "Две пары p-value двух тестов при верной H0 на плоскости: по X — p-value первого теста, по Y — второго"),
    (15, "16", ("id", QKH), 1,
     "Много пар p-value при верной H0 равномерно заполняют единичный квадрат"),
    (16, "16", ("id", QKH), 2,
     "Пара с переставленными p-value выделена красным: её произведение такое же"),
    (17, "16", ("id", QKH), 3,
     "Красным выделены все пары, у которых произведение p-value не больше наблюдаемого"),
    (18, "16", ("id", QKH), 4,
     "Доля красных пар — мета-p-value метода Фишера для двух одинаковых пограничных p-value"),
    (19, "16", ("id", QKH), 5,
     "Иллюстрация метода Фишера для двух p-value из Википедии"),
    (20, "16", ("id", "Ru9T-SuGEa-I"), 0,
     "Пример воронкообразного графика (funnel plot): каждая точка — отдельное исследование"),
    (21, "16", ("id", "Ru9T-SuGEa-I"), 1,
     "Пример лесного графика (forest plot): оценки и интервалы исследований построчно и общий итог"),
]


def _find_cell(nb, loc):
    kind, val = loc
    if kind == "id":
        hits = [i for i, c in enumerate(nb["cells"]) if _cid(c) == val]
    else:
        hits = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "markdown" and val in _src(c)]
    assert len(hits) == 1, (loc, hits)
    return hits[0]


def _row_ref(nb, row):
    _, _, loc, ref, _ = row
    i = _find_cell(nb, loc)
    refs = _refs(nb["cells"][i])
    if isinstance(ref, int):
        return i, refs[ref]
    hits = [r for r in refs if ref in r[1]]
    assert len(hits) == 1, (row[0], ref)
    return i, hits[0]


def _table_idx(nbs):
    out = {k: set() for k in NBS}
    for row in TABLE:
        out[row[1]].add(_find_cell(nbs[row[1]], row[2]))
    return out


# ---------------------------------------------------------------- проверка alt
def alt_problems(alt, url=""):
    """Список нарушений ограничений alt из specs/V2.md. Пустой список = alt годится."""
    p = []
    if not (30 <= len(alt) <= 200):
        p.append(f"длина {len(alt)}")
    if url and not url.startswith("data:"):
        fname = url.split("?")[0].rsplit("/", 1)[-1]
        if alt in (fname, os.path.splitext(fname)[0]):
            p.append("alt равен имени файла")
    if re.search(r"\.(png|jpe?g|gif|webp|svg)\b", alt, re.IGNORECASE):
        p.append("расширение файла")
    if "image" in alt.lower():
        p.append("слово image")
    for ch in ("$", "\\"):
        if ch in alt:
            p.append(f"символ {ch}")
    if re.search(r"\d+[.,]\d+", alt):
        p.append("десятичная дробь")
    if re.search(r"\d+\s?%", alt):
        p.append("процент")
    return p


def _all_refs(rev):
    out = []
    for k, path in NBS.items():
        nb = _nb(rev, path)
        for i, c in enumerate(nb["cells"]):
            if c["cell_type"] != "markdown":
                continue
            for alt, url in _refs(c):
                out.append((k, i, _cid(c), alt, url))
    return out


# ---------------------------------------------------------------- INV-2
def _mime_violations(nbs):
    out = []
    for k in NBS:
        for i, c in enumerate(nbs[k]["cells"]):
            if c["cell_type"] != "markdown":
                continue
            for mime, payload in DATA_RX.findall(_src(c)):
                sig = next((m for p, m in SIG if payload.startswith(p)), None)
                if sig != mime:
                    out.append((k, i, _cid(c), mime, sig, payload[:8]))
    return out


def _payload_mismatch(base, rev):
    out = []
    for k in NBS:
        bc, rc = base[k]["cells"], rev[k]["cells"]
        assert len(bc) == len(rc), k
        for i, (x, y) in enumerate(zip(bc, rc)):
            if x["cell_type"] != "markdown":
                continue
            px = sorted(p for _, p in DATA_RX.findall(_src(x)))
            py = sorted(p for _, p in DATA_RX.findall(_src(y)))
            if px != py:
                out.append((k, i, _cid(x), len(px), len(py)))
    return out


# ---------------------------------------------------------------- INV-3
def _norm(s):
    s = re.sub(r"!\[[^\]]*\]", "![]", s)
    return re.sub(r"data:image/(png|webp);", "data:image/X;", s)


def _inv3_violations(base, rev, table_idx):
    out = []
    for k in NBS:
        b, r = base[k], rev[k]
        for key in set(b) | set(r):
            if key != "cells" and b.get(key) != r.get(key):
                out.append(f"{k}: поле верхнего уровня {key}")
        bc, rc = b["cells"], r["cells"]
        if [_cid(c) for c in bc] != [_cid(c) for c in rc]:
            out.append(f"{k}: состав или порядок ячеек")
            continue
        for i, (x, y) in enumerate(zip(bc, rc)):
            if i not in table_idx[k]:
                if x != y:
                    out.append(f"{k}: ячейка {i} ({_cid(x)}) отличается от BASE")
                continue
            xx = copy.deepcopy(x)
            yy = copy.deepcopy(y)
            ysrc = _src(y)
            if k == "16" and _cid(y) == QKH:
                n = ysrc.count(ATTR)
                if n != 1:
                    out.append(f"16: строка атрибуции встречается {n} раз")
                ysrc = ysrc.replace(ATTR, "", 1)
            xx["source"] = _norm(_src(x))
            yy["source"] = _norm(ysrc)
            if xx != yy:
                out.append(f"{k}: ячейка таблицы {i} ({_cid(x)}) отличается сверх alt/MIME")
    return out


def _load_all(rev):
    return {k: _nb(rev, p) for k, p in NBS.items()}


def _indent(raw):
    line = raw.split("\n")[1]
    return len(line) - len(line.lstrip(" "))


# ---------------------------------------------------------------- INV-4
def _attr_after_sixth(nb):
    """Первая непустая строка после 6-й картинки Q_KhgE4I1D-Q содержит «Википеди» и «не установлены»."""
    cell = nb["cells"][_find_cell(nb, ("id", QKH))]
    src = _src(cell)
    ms = list(REF_RX.finditer(src))
    if len(ms) < 6:
        return False
    rest = src[ms[5].end():]
    nonblank = [ln for ln in rest.split("\n") if ln.strip()]
    return bool(nonblank) and "Википеди" in nonblank[0] and "не установлены" in nonblank[0]


def _progress_pending(text):
    return any("ожидает решения" in ln.casefold() and QKH in ln for ln in text.splitlines())


def _progress_v2_three_webp(text):
    """Запись V2 (первые три строки блока) говорит: WebP-картинок три, а не одна."""
    lines = text.splitlines()
    start = next((i for i, ln in enumerate(lines) if ln.startswith("- **V2")), None)
    if start is None:
        return False
    blk = " ".join(lines[start:start + 3]).lower()
    return "webp" in blk and re.search(r"трёх|три ", blk) is not None and re.search(r"не одна|вместо одн", blk) is not None


# ================================================================ тесты

# ---------------------------------------------------------------- INV-1
def test_inv_1_every_image_alt_in_five_notebooks_passes_checks():
    refs = _all_refs(REV)
    assert len(refs) == 23, f"ссылок {len(refs)}, ожидалось 23 (21 картинка спеки + l10_trunc, l10_recursion)"
    bad = [(k, i, cid, alt, alt_problems(alt, url)) for k, i, cid, alt, url in refs if alt_problems(alt, url)]
    assert bad == [], bad


def test_inv_1_table_alts_match_spec_or_deviation_listed_by_coder():
    nbs = _load_all(REV)
    report = _raw(REV, "reports/coder-V2.md")
    mismatched = []
    for row in TABLE:
        _, (alt, url) = _row_ref(nbs[row[1]], row)
        assert alt_problems(alt, url) == [], (row[0], alt)
        if alt != row[4]:
            mismatched.append(row[0])
            assert re.search(rf"№{row[0]}(?!\d)", report), f"строка {row[0]}: alt отличается, в отчёте кодера не указана"
    print("отличия от таблицы спеки (номера строк):", mismatched)


def test_inv_1_detector_base_red_on_all_21_targets():
    refs = _all_refs(BASE)
    bad_cells = {(k, cid) for k, _, cid, alt, url in refs if alt_problems(alt, url)}
    bad_targets = 0
    nbs = _load_all(BASE)
    for row in TABLE:
        _, (alt, url) = _row_ref(nbs[row[1]], row)
        if alt_problems(alt, url):
            bad_targets += 1
    assert bad_targets == 21, bad_targets
    assert ("02", "BkqrvZre9LbJ") in bad_cells


def test_inv_1_checker_rejects_mutants_and_accepts_good_alt():
    good = "Схема стратифицированного сэмплирования: доли страт в контроле и тесте равны долям в популяции"
    assert alt_problems(good, "data:image/webp;base64,UklGR") == []
    assert alt_problems("иерархия.png", "x/иерархия.png")
    assert alt_problems("image.png", "")
    assert alt_problems("Инициализация: две стартовые плотности $B(t_1)$")
    assert alt_problems("Доля \\alpha в выборке составляет примерно треть всех групп тестирования")
    assert alt_problems("Схема с долей 2.5 при сравнении двух групп и трёх страт в тесте")
    assert alt_problems("Схема на 5 % выборки при сравнении двух групп и трёх страт в тесте")
    assert alt_problems("короткий alt")
    assert alt_problems("x" * 201)


# ---------------------------------------------------------------- INV-2
def test_inv_2_base64_payloads_equal_base_per_cell():
    base, rev = _load_all(BASE), _load_all(REV)
    assert _payload_mismatch(base, rev) == []


def test_inv_2_mime_matches_base64_signature_on_rev():
    rev = _load_all(REV)
    assert _mime_violations(rev) == []
    # три WebP в 05 и один настоящий PNG (mlrate) — явно
    nb05 = rev["05"]
    mimes = {_cid(c): DATA_RX.findall(_src(c))[0][0] for c in nb05["cells"]
             if c["cell_type"] == "markdown" and "data:image/" in _src(c)}
    assert mimes["395534058e95"] == "webp" and mimes["ed472069ee99"] == "webp" and mimes["efdccde945d7"] == "webp"
    assert mimes["0d753c3908f9"] == "png"


def test_inv_2_detector_base_red_on_three_webp_declared_png():
    viol = _mime_violations(_load_all(BASE))
    ids = {v[2] for v in viol if v[0] == "05"}
    assert {"395534058e95", "ed472069ee99", "efdccde945d7"} <= ids, viol
    assert "0d753c3908f9" not in ids


# ---------------------------------------------------------------- INV-3
def test_inv_3_cells_equal_base_outside_table_and_normalized_inside():
    base, rev = _load_all(BASE), _load_all(REV)
    viol = _inv3_violations(base, rev, _table_idx(rev))
    assert viol == [], viol


def test_inv_3_metadata_and_nbformat_equal_base():
    base, rev = _load_all(BASE), _load_all(REV)
    for k in NBS:
        for key in ("metadata", "nbformat", "nbformat_minor"):
            assert base[k].get(key) == rev[k].get(key), (k, key)


def test_inv_3_file_format_is_canonical_json_dump_on_rev():
    """Формат файла сохранён: json.dumps с тем же отступом и ensure_ascii=False даёт побайтно тот же файл."""
    for k, path in NBS.items():
        raw = _raw(REV, path)
        nb = json.loads(raw)
        assert json.dumps(nb, indent=_indent(raw), ensure_ascii=False) + "\n" == raw, k


def test_inv_3_detector_mutants_are_red():
    """Мутанты в памяти поверх REV: каждая правка должна быть замечена _inv3_violations."""
    rev = _load_all(REV)
    base = _load_all(BASE)
    tidx = _table_idx(rev)
    assert _inv3_violations(base, rev, tidx) == []

    m = copy.deepcopy(rev)  # 1. правка кода-ячейки вне таблицы
    code = [i for i, c in enumerate(m["02"]["cells"]) if c["cell_type"] == "code"][0]
    m["02"]["cells"][code]["source"] = _src(m["02"]["cells"][code]) + "\n# мутация"
    assert any("02" in v for v in _inv3_violations(base, m, tidx))

    m = copy.deepcopy(rev)  # 2. правка текста вне alt в ячейке таблицы
    i = _find_cell(m["02"], ("id", "BkqrvZre9LbJ"))
    m["02"]["cells"][i]["source"] = _src(m["02"]["cells"][i]) + "\nМутация вне alt.\n"
    assert _inv3_violations(base, m, tidx), "правка текста вне alt не замечена"

    m = copy.deepcopy(rev)  # 3. атрибуции нет
    i = _find_cell(m["16"], ("id", QKH))
    m["16"]["cells"][i]["source"] = _src(m["16"]["cells"][i]).replace(ATTR, "", 1)
    assert any("атрибуции" in v for v in _inv3_violations(base, m, tidx))

    m = copy.deepcopy(rev)  # 4. атрибуция дважды
    i = _find_cell(m["16"], ("id", QKH))
    m["16"]["cells"][i]["source"] = _src(m["16"]["cells"][i]).replace(ATTR, ATTR + ATTR, 1)
    assert any("атрибуции" in v for v in _inv3_violations(base, m, tidx))

    m = copy.deepcopy(rev)  # 5. metadata верхнего уровня
    m["05"]["metadata"]["mutant"] = 1
    assert any("05" in v and "metadata" in v for v in _inv3_violations(base, m, tidx))


# ---------------------------------------------------------------- INV-4
def test_inv_4_attribution_line_after_sixth_picture_in_16():
    assert _attr_after_sixth(_nb(REV, NBS["16"])), "нет строки «Википедия … не установлены» после 6-й картинки"


def test_inv_4_detector_base_has_no_attribution():
    assert not _attr_after_sixth(_nb(BASE, NBS["16"]))


def test_inv_4_progress_pending_decision_for_wikipedia_picture():
    assert _progress_pending(_raw(REV, "docs/PROGRESS.md")), "в PROGRESS нет «ожидает решения» с Q_KhgE4I1D-Q"


def test_inv_4_progress_detector_base_has_no_pending_entry():
    assert not _progress_pending(_raw(BASE, "docs/PROGRESS.md"))


def test_inv_4_progress_records_three_webp_not_one():
    assert _progress_v2_three_webp(_raw(REV, "docs/PROGRESS.md")), "в PROGRESS нет записи «три WebP вместо одной»"


# ---------------------------------------------------------------- INV-5
def test_inv_5_v2_commits_touch_only_scope_files():
    bad = []
    for sha in V2_COMMITS:
        files = _git("diff-tree", "--no-commit-id", "--name-only", "-r", sha).splitlines()
        for f in files:
            if f not in COMMIT_OK and not REPORT_RX.fullmatch(f):
                bad.append((sha[:7], f))
    assert bad == [], bad


def test_inv_5_test_q17_not_weakened_by_v2():
    """test_Q17.py: из BASE удалены только строки ревизии (REV/ссылки на HEAD), ни один assert не удалён."""
    allowed = {
        'REV = os.environ.get("Q17_REV", "HEAD")',
        "меняющего лекцию 02; REV = HEAD (env Q17_REV переопределяет).",
        "base, rev = _nb(base_rev, NB06), _nb(REV, NB06)",
        'dl = _git("diff", "-U0", base_rev, REV, "--", NB06).splitlines()',
        "bc, rc = _cell06(base_rev), _cell06(REV)",
        'lines = _cell06(REV)["outputs"][0]["text"]',
    }
    diff = _git("diff", "-U0", BASE, REV, "--", "tests/test_Q17.py").splitlines()
    removed = [ln[1:].strip() for ln in diff if ln.startswith("-") and not ln.startswith("---")]
    assert not [ln for ln in removed if "assert" in ln], [ln for ln in removed if "assert" in ln]
    assert [ln for ln in removed if ln not in allowed] == [], [ln for ln in removed if ln not in allowed]


def test_inv_5_site_builds(built_site):
    r = built_site.proc
    assert r.returncode == 0, (r.stdout + r.stderr)[-2000:]
