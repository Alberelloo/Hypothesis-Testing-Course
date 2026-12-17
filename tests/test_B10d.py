"""Тесты B10d-1: лекция 16 — мета-анализ корпуса A/B-тестов компании (τ², PI, приор внутри 16).
INV-1…INV-6 из specs/B10d.md.

Объекты проверки:
- REV (по умолчанию — последний коммит «B10d:», COMMITS[-1]) — структура ноутбука: INV-1, INV-3, INV-4.
- Стоп-лист INV-2, README, ADR, сборка и регрессия INV-6 — всегда на HEAD (явно).
- Исполнение INV-5 — на HEAD, помечено @pytest.mark.slow.
- BASE = родитель первого коммита с темой «B10d:». Всё, что «изменила задача», — относительно BASE.
- Идентификатор ячейки — metadata.id (верхнеуровневого id у ячеек ноутбука 16 нет).

Отклонение кодера 1 (reports/coder-B10d.md): регулярка `peto` (re.I) находит совпадение внутри base64-картинки
(`data:image/png;base64,...`) в сохраняемой markdown-ячейке Q_KhgE4I1D-Q. Перед стоп-листом вырезается только
полезная нагрузка `data:image/...;base64,...` (картинка — не текст). Самопроверки: (а) все сырые совпадения стоп-листа
лежат внутри таких вставок, то есть вырезание не прячет текст; (б) на BASE стоп-лист находит Haloperidol, галоперид,
Пето, PythonMeta, плацебо в тексте после вырезания.

Правила тестов:
- ноутбуки парсятся через json.loads(... encoding='utf-8'), без nbformat;
- git вызывается через subprocess; сети и внешних данных нет;
- INV-5 исполняет ноутбук через nbclient; отсутствие пакета — ПАДЕНИЕ, а не skip.
"""
import fnmatch
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from exec_helpers import execute_notebook
from exec_helpers import NOTEBOOK_BACKEND

ROOT = Path(__file__).resolve().parents[1]
C1 = "1. Дизайн и анализ экспериментов"
FOLDER = f"{C1}/16. Мета-анализ AB тестов"
NB = f"{FOLDER}/lecture.ipynb"
README = f"{FOLDER}/README.md"
HALO_TXT = f"{FOLDER}/Haloperidol.txt"
DECISIONS = "docs/decisions"


# ---------------------------------------------------------------- хелперы git / ноутбук
def _git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", check=True).stdout


def _b10d_commits():
    rows = [ln.split("\t", 1) for ln in _git("log", "--reverse", "--format=%H\t%s").splitlines()]
    return [h for h, s in rows if s.startswith("B10d:")]


COMMITS = _b10d_commits()
assert COMMITS, "нет коммитов с темой «B10d:»"
BASE = f"{COMMITS[0]}^"
# Структурные инварианты (INV-1, INV-3, INV-4): по умолчанию — последний коммит задачи.
REV = os.environ.get("B10D_REV", COMMITS[-1])
# Стоп-лист INV-2, README, ADR, сборка, регрессия INV-6 — всегда HEAD (явно).
HEAD = "HEAD"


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
    """Выводы code-ячеек: stream и text/plain. Картинки (image/*) в текст не берутся."""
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


# ---------------------------------------------------------------- стоп-лист (INV-2) и вырезание картинок
STOP_RE = re.compile(r"haloperidol|галоперид|Пето|peto|PythonMeta|плацебо|Кокрейн|Брэдберн|Bradburn", re.I)
IMG_RE = re.compile(r"data:image/[^;\s)\"']+;base64,[A-Za-z0-9+/=]+")


def _strip_images(text):
    return IMG_RE.sub(" ", text)


def _stop_hits(text):
    return [m.group(0) for m in STOP_RE.finditer(text)]


# ---------------------------------------------------------------- BASE и инвентарь
BASE_NB = _nb(BASE)
BASE_CELLS = BASE_NB["cells"]
BASE_IDS = _ids(BASE_NB)
BASE_BY_ID = _by_id(BASE_NB)

REMOVED = ["gen020", "gen021", "AzAzhtN-ngGX", "gen052", "gen053", "gen054", "gen055", "gen056",
           "oGqlkAx4ovkw", "gen059"]
EDITED_MD = ["gen000", "gen001", "OTSdPZV_DGRQ", "67fB18xlc3k8", "rZQRF3IdSodB", "gen060"]
EDITED_CODE = ["gen002"]

# Новые ячейки до NC2Gv9JnmvCn (после rZQRF3IdSodB), порядок фиксирован спекой.
NEW_BEFORE_NC2 = [
    ("b10d-corpus", "code"),
    ("b10d-estimate-md", "markdown"),
    ("b10d-estimate", "code"),
    ("b10d-estimate-res-md", "markdown"),
    ("b10d-check", "code"),
    ("b10d-prior-md", "markdown"),
    ("b10d-prior", "code"),
    ("b10d-prior-use-md", "markdown"),
]
NEW_FUNNEL = ("b10d-funnel", "code")  # после NC2Gv9JnmvCn, перед gen060
NEW_ALL = NEW_BEFORE_NC2 + [NEW_FUNNEL]
NEW_CODE_IDS = [i for i, t in NEW_ALL if t == "code"]
NEW_MD_IDS = [i for i, t in NEW_ALL if t == "markdown"]


def _expected_head_ids(base_ids):
    """HEAD по спеке: BASE без удалённых; после rZQRF3IdSodB — 8 новых; перед gen060 — b10d-funnel."""
    out = []
    for x in base_ids:
        if x in REMOVED:
            continue
        if x == "gen060":
            out.append(NEW_FUNNEL[0])
        out.append(x)
        if x == "rZQRF3IdSodB":
            out.extend(i for i, _ in NEW_BEFORE_NC2)
    return out


# ---------------------------------------------------------------- INV-1 (структурный)
def test_inv_1_base_inventory_matches_spec():
    """Предусловие спеки: BASE = 61 ячейка; удаляемые ячейки стоят на индексах из таблицы спеки."""
    assert len(BASE_IDS) == 61, f"BASE: {len(BASE_IDS)} ячеек, спека: 61"
    assert BASE_IDS[0:3] == ["gen000", "gen001", "gen002"], BASE_IDS[0:3]
    assert BASE_IDS[19] == "OTSdPZV_DGRQ" and BASE_IDS[20:22] == ["gen020", "gen021"], BASE_IDS[19:22]
    assert BASE_IDS[23] == "67fB18xlc3k8" and BASE_IDS[50] == "rZQRF3IdSodB", (BASE_IDS[23], BASE_IDS[50])
    assert BASE_IDS[51:58] == ["AzAzhtN-ngGX", "gen052", "gen053", "gen054", "gen055", "gen056", "oGqlkAx4ovkw"]
    assert BASE_IDS[58] == "NC2Gv9JnmvCn" and BASE_IDS[59] == "gen059" and BASE_IDS[60] == "gen060"


def test_inv_1_head_cell_count_and_order():
    """INV-1: TIP — 60 ячеек; список metadata.id равен списку, построенному из BASE по таблице спеки."""
    ids = _ids(_nb(REV))
    want = _expected_head_ids(BASE_IDS)
    assert len(want) == 60, f"ожидаемый список из BASE: {len(want)}, спека: 60"
    assert len(ids) == 60, f"[{REV}] ячеек {len(ids)}, спека: 60"
    assert ids == want, (
        f"[{REV}] порядок id не совпадает со спекой.\n"
        f"лишние: {[x for x in ids if x not in want]}\n"
        f"отсутствуют: {[x for x in want if x not in ids]}\n"
        f"первое расхождение: {next(((i, h, w) for i, (h, w) in enumerate(zip(ids, want)) if h != w), None)}"
    )


def test_inv_1_new_cells_types():
    """INV-1: новые ячейки есть в TIP, их тип (code/markdown) соответствует таблице спеки."""
    by = _by_id(_nb(REV))
    for cid, typ in NEW_ALL:
        assert cid in by, f"нет новой ячейки {cid}"
        assert by[cid]["cell_type"] == typ, (cid, by[cid]["cell_type"], typ)
    print(f"[info] новые ячейки: {[c for c, _ in NEW_ALL]}")


def test_inv_1_kept_code_cells_equal_base_except_gen002():
    """INV-1: сохранённые code-ячейки (кроме gen002) равны BASE целиком: source, outputs, execution_count, metadata."""
    head = _by_id(_nb(REV))
    kept = [cid for cid, c in BASE_BY_ID.items()
            if c["cell_type"] == "code" and cid not in REMOVED and cid not in EDITED_CODE]
    diffs = [cid for cid in kept if head.get(cid) != BASE_BY_ID[cid]]
    print(f"[info] сохранённых code-ячеек (без gen002) сравнено: {len(kept)}; различий: {diffs}")
    assert len(kept) == 9, kept
    assert not diffs, f"изменились сохранённые code-ячейки: {diffs}"


def test_inv_1_gen002_only_import_line_removed():
    """INV-1: gen002 — source TIP == source BASE без строки `import PythonMeta as PMA\\n`; outputs/execution_count равны."""
    head = _by_id(_nb(REV))
    b, t = BASE_BY_ID["gen002"], head["gen002"]
    line = "import PythonMeta as PMA\n"
    assert _src(b).count(line) == 1, "в BASE строки import PythonMeta нет или она не одна"
    assert _src(t) == _src(b).replace(line, "", 1), "source gen002 отличается от BASE больше чем на одну строку"
    assert t.get("outputs") == b.get("outputs"), "outputs gen002 изменились"
    assert t.get("execution_count") == b.get("execution_count"), "execution_count gen002 изменился"
    assert t.get("metadata") == b.get("metadata"), "metadata gen002 изменилось"


def test_inv_1_kept_markdown_equal_base_except_edited():
    """INV-1: сохранённые markdown (кроме gen000, gen001, OTSdPZV_DGRQ, 67fB18xlc3k8, rZQRF3IdSodB, gen060) равны BASE."""
    head = _by_id(_nb(REV))
    kept = [cid for cid, c in BASE_BY_ID.items()
            if c["cell_type"] == "markdown" and cid not in REMOVED and cid not in EDITED_MD]
    diffs = [cid for cid in kept if head.get(cid) != BASE_BY_ID[cid]]
    print(f"[info] сохранённых markdown сравнено: {len(kept)}; различий: {diffs}")
    assert not diffs, f"изменились markdown вне списка правок: {diffs}"


def test_inv_1_smd_block_in_details():
    """INV-1: 67fB18xlc3k8 — префикс до **Стандартизированная как в BASE; абзац о корпусе; SMD-текст BASE байт в байт
    внутри <details>…</details> (после <summary>)."""
    head = _by_id(_nb(REV))
    b = _src(BASE_BY_ID["67fB18xlc3k8"])
    t = _src(head["67fB18xlc3k8"])
    k = b.index("**Стандартизированная")
    prefix, tail = b[:k], b[k:]
    assert t.startswith(prefix), "префикс до **Стандартизированная отличается от BASE"
    para = ("В корпусе A/B-тестов одной метрики общая шкала уже есть (абсолютная разность или логарифм отношения долей), "
            "поэтому SMD нужна редко: когда объединяют тесты на разных метриках одного конструкта.")
    d0 = t.index("<details>")
    d1 = t.index("</details>")
    assert t.count("<details>") == 1 and t.count("</details>") == 1
    assert para in t[len(prefix):d0], "абзац о корпусе не стоит между префиксом и <details>"
    assert t[len(prefix):d0].strip().endswith(para), "абзац о корпусе не непосредственно перед <details>"
    summary = "<summary>Стандартизированная разность средних (SMD): Cohen's d, Glass's Δ, Hedges' g</summary>"
    body = t[d0 + len("<details>"):d1]
    assert summary in body, "нет строки <summary> SMD"
    after_summary = body.split("</summary>", 1)[1]
    assert after_summary.strip() == tail.strip(), "SMD-текст внутри <details> не совпадает с BASE"
    assert t.rstrip().endswith("</details>"), "блок <details> не последний в ячейке"


def test_inv_1_otsd_peto_removed_as_spec():
    """INV-1: OTSdPZV_DGRQ — TIP равен префиксу BASE до **2. Метод Пето** (rstrip) с заменой **1. Метод → **Метод."""
    head = _by_id(_nb(REV))
    b = _src(BASE_BY_ID["OTSdPZV_DGRQ"])
    t = _src(head["OTSdPZV_DGRQ"])
    k = b.index("**2. Метод Пето**")
    want = b[:k].rstrip().replace("**1. Метод", "**Метод")
    assert t.rstrip() == want, "OTSdPZV_DGRQ не равен ожидаемому префиксу BASE"
    assert t.rstrip().endswith("$$"), "ячейка должна заканчиваться блоком формулы $$ … $$"


def test_inv_1_listed_edits_text():
    """INV-1 (критерий 1: «кроме перечисленных правок»): точечные правки gen000, gen001, rZQRF3IdSodB, gen060 по спеке."""
    head = _by_id(_nb(REV))

    # gen000: изменились только строки пп. 3 и 7 плана занятия
    lb = _src(BASE_BY_ID["gen000"]).split("\n")
    lt = _src(head["gen000"]).split("\n")
    assert len(lb) == len(lt), "число строк gen000 изменилось"
    changed = [(i, lb[i], lt[i]) for i in range(len(lb)) if lb[i] != lt[i]]
    assert [c[0] for c in changed] and all(c[1][:2] in ("3.", "7.") for c in changed), changed
    assert "3. Методы для бинарных и непрерывных исходов (Мантель — Хензель, разность средних)." in lt
    assert ("7. Пример: корпус A/B-тестов компании — τ², интервал предсказания и приор для нового теста." in lt)

    # gen001: одна строка про statsmodels
    assert _src(head["gen001"]).split("\n")[-1] == (
        "Для сверки результатов используется `statsmodels.stats.meta_analysis` (входит в `statsmodels`).")

    # rZQRF3IdSodB: заголовок и ключевые фразы сценария
    r = _src(head["rZQRF3IdSodB"])
    assert r.startswith("## Пример: корпус A/B-тестов компании")
    for phrase in ["не только раскатанных, но и проигравших и незначимых", "$\\tau^2$",
                   "$\\theta=\\ln(p_B/p_A)$", "аплифт равен $e^\\theta-1$"]:
        assert phrase in r, phrase

    # gen060: строки таблицы «Заключение» и пункт «Главное»; фразы, которые спека требует удалить
    g = _src(head["gen060"])
    assert "| Бинарная метрика, мало событий | Мантель — Хензель | Нулевая ячейка в отдельном тесте не ломает оценку |" in g
    assert "| Приор для нового теста | Случайные эффекты по полному корпусу | Корпус без отбора по результату, одна метрика и шкала |" in g
    assert ("* корпус всех тестов компании даёт τ² и приор для следующего теста; без τ² нельзя честно говорить, "
            "чего ждать от нового изменения.") in g
    assert "общая оценка 2.09" not in g and "малые старые испытания" not in g
    assert "Питерс" in g and "Харборд" in g, "абзац про Питерса и Харборда должен сохраниться по смыслу"


# ---------------------------------------------------------------- INV-2 (стоп-лист, HEAD)
def test_inv_2_stoplist_absent_in_head_notebook():
    """INV-2: в source всех ячеек HEAD и в text-выводах (без image/*) нет стоп-слов; base64 картинок вырезан."""
    head = _nb(HEAD)
    hits = []
    for c in head["cells"]:
        for h in _stop_hits(_strip_images(_src(c))):
            hits.append((_cid(c), "source", h))
    for c in head["cells"]:
        if c.get("cell_type") == "code":
            for h in _stop_hits(_outputs_text_of([c])):
                hits.append((_cid(c), "outputs", h))
    assert not hits, hits


def test_inv_2_image_carve_out_hides_only_base64():
    """INV-2 (отклонение 1): все сырые совпадения стоп-листа в HEAD лежат внутри data:image/...;base64 вставок."""
    head = _nb(HEAD)
    outside = []
    inside = []
    for c in head["cells"]:
        s = _src(c)
        spans = [m.span() for m in IMG_RE.finditer(s)]
        for m in STOP_RE.finditer(s):
            ok = any(a <= m.start() < b for a, b in spans)
            (inside if ok else outside).append((_cid(c), m.group(0)))
    print(f"[info] сырые совпадения стоп-листа внутри base64-картинок: {inside}")
    assert not outside, f"совпадения вне картинок (вырезание скрывает текст): {outside}"


def test_inv_2_stoplist_self_check_on_base():
    """INV-2: самопроверка — на BASE стоп-лист после вырезания картинок находит галоперидол, Пето, PythonMeta, плацебо."""
    text = "\n".join(_strip_images(_src(c)) for c in BASE_CELLS)
    for word in ["Haloperidol", "галоперид", "Пето", "PythonMeta", "плацебо"]:
        assert re.search(word, text, re.I), f"на BASE не найдено «{word}» — стоп-лист пуст, тест вакуумный"
    raw = "\n".join(_src(c) for c in BASE_CELLS)
    assert re.search("peto", raw, re.I), "на BASE «peto» не найден даже в сыром тексте"


def test_inv_2_haloperidol_txt_removed_in_head():
    """INV-2: файл Haloperidol.txt отсутствует в дереве HEAD."""
    tree = _git("ls-tree", "-r", "--name-only", HEAD).splitlines()
    assert HALO_TXT not in tree, f"{HALO_TXT} всё ещё в HEAD"


def test_inv_2_readme_no_halo_passport_and_overview():
    """INV-2: README 16 на HEAD — нет стоп-слов и Haloperidol; паспорт «1.5 ч»; «Обзор» содержит τ² и приор."""
    md = _show(HEAD, README)
    assert not _stop_hits(_strip_images(md)), _stop_hits(_strip_images(md))
    assert not re.search("Haloperidol", md, re.I)
    # ENV-60: паспорт README убран — часы занятия живут в PLAN.md (I.16 на HEAD = 1.5 ч); в README записей нет
    assert "**Время:**" not in md, "паспорт вернулся в README 16 (ENV-60)"
    row = next(ln for ln in _show(HEAD, "PLAN.md").splitlines() if ln.startswith("| I.16 |"))
    assert row.strip().strip("|").split("|")[4].strip() == "1.5", row
    m = re.search(r"^## Обзор\s*$(.*?)(?=^## |\Z)", md, re.M | re.S)
    assert m, "нет раздела «## Обзор»"
    overview = m.group(1)
    assert "τ²" in overview and "приор" in overview, overview


# ---------------------------------------------------------------- INV-3 (генератор и код)
NEW_CODE_LITERALS = [
    "CORPUS_SEED = 1616",
    "def make_corpus(seed, k=40, mu=0.01, tau=0.03",
    "default_rng(seed)",
    "combine_effects",
    "method_re='chi2'",
    "method_re='iterated'",
    "def paule_mandel",
    "R = 300",
    ".equals(",
]


def test_inv_3_code_literals_and_no_global_rng():
    """INV-3: в склейке source новых code-ячеек — литералы спеки; глобальный генератор `rng.` не используется."""
    head = _by_id(_nb(REV))
    src = "\n".join(_src(head[i]) for i in NEW_CODE_IDS)
    for lit in NEW_CODE_LITERALS:
        assert lit in src, f"нет литерала {lit!r}"
    assert not re.search(r"\brng\.", src), "новые ячейки используют глобальный rng"


def test_inv_3_corpus_deterministic_and_seed_sensitive(monkeypatch):
    """INV-3: gen002 и b10d-corpus исполняются в чистом namespace дважды; make_corpus(1616) равны (DataFrame.equals),
    len == 40, make_corpus(1617) отличается; столбцы — по спеке."""
    monkeypatch.setenv("MPLBACKEND", "Agg")
    head = _by_id(_nb(REV))
    gen002 = _src(head["gen002"])
    corpus_src = _src(head["b10d-corpus"])

    def run_ns(tag):
        ns = {"__name__": f"b10d_{tag}"}
        exec(compile(gen002, "gen002", "exec"), ns)
        exec(compile(corpus_src, "b10d-corpus", "exec"), ns)
        return ns

    ns1, ns2 = run_ns("a"), run_ns("b")
    c1 = ns1["make_corpus"](1616)
    c2 = ns2["make_corpus"](1616)
    c3 = ns1["make_corpus"](1617)
    print(f"[info] make_corpus(1616): len={len(c1)} columns={list(c1.columns)}")
    assert list(c1.columns) == ["test", "n", "p_a", "theta", "x_a", "x_b", "y", "v"], list(c1.columns)
    assert len(c1) == 40, len(c1)
    assert c1.equals(c2), "make_corpus(1616) отличается между двумя чистыми namespace"
    assert not c1.equals(c3), "make_corpus(1617) совпал с seed 1616"


# ---------------------------------------------------------------- INV-4 («текст ⊂ выводы»)
def _new_code_text(nb_by_id):
    cells = [nb_by_id[i] for i in NEW_CODE_IDS]
    return "\n".join(_src(c) for c in cells) + "\n" + _outputs_text_of(cells)


def test_inv_4_detector_self_check_synthetic():
    """INV-4: детектор чисел ловит синтетическое нарушение и пропускает поддержанное значение."""
    assert _unsupported_numbers("значение 0.4321, 9.87 и 12%", "0.4321 12%") == ["9.87"]
    assert _unsupported_numbers("0.43", "10.43") == ["0.43"], "нет защиты от частичного совпадения"
    assert _unsupported_numbers("0.43", "x = 0.43;") == [], "поддержка числа из source не находится"


# ---------------------------------------------------------------- Q29: названные ячейки-источники
# Ключ — (id markdown-ячейки, токен NUM.findall); значение — id ячеек из NEW_CODE_IDS, чей вывод (или source)
# печатает величину, о которой говорит фраза (правило — specs/Q29.md, tests/README.md). Подтверждающий текст
# ключа — выводы и source ТОЛЬКО названных ячеек; компаратор — прежний _unsupported_numbers; обходной путь
# «число есть в той же ячейке на BASE» применяется первым.
Q29_TARGETS = NEW_MD_IDS + ["gen060", "rZQRF3IdSodB"]
Q29_SOURCES = {
    ("b10d-estimate-md", "0.03"): ("b10d-corpus",),  # τ генератора — make_corpus(tau=0.03)
    ("b10d-estimate-md", "0.00090"): ("b10d-estimate",),  # tau2_true печатает строка META
    ("b10d-estimate-res-md", "0.01237"): ("b10d-estimate",),
    ("b10d-estimate-res-md", "1.24"): ("b10d-estimate",),
    ("b10d-estimate-res-md", "0.22"): ("b10d-estimate",),
    ("b10d-estimate-res-md", "2.28"): ("b10d-estimate",),
    ("b10d-estimate-res-md", "2.33"): ("b10d-estimate",),
    ("b10d-estimate-res-md", "2.21"): ("b10d-estimate",),
    ("b10d-estimate-res-md", "3.00"): ("b10d-estimate",),
    ("b10d-estimate-res-md", "57.4"): ("b10d-estimate",),
    ("b10d-estimate-res-md", "0.00043"): ("b10d-estimate",),
    ("b10d-estimate-res-md", "0.00054"): ("b10d-estimate",),
    ("b10d-estimate-res-md", "0.00049"): ("b10d-estimate",),
    ("b10d-estimate-res-md", "0.00090"): ("b10d-estimate",),
    ("b10d-estimate-res-md", "3.54"): ("b10d-estimate",),
    ("b10d-estimate-res-md", "6.26"): ("b10d-estimate",),
    ("b10d-estimate-res-md", "1.96"): ("b10d-estimate",),  # ячейка, строящая интервалы PI/ДИ (квантиль 1.96)
    ("b10d-prior-md", "1.3"): ("b10d-check",),
    ("b10d-prior-md", "2.5"): ("b10d-check",),
    ("b10d-prior-md", "2.1"): ("b10d-check",),
    ("b10d-prior-md", "0.927"): ("b10d-check",),
    ("b10d-prior-md", "0.015"): ("b10d-check",),
    ("b10d-prior-md", "1.96"): ("b10d-prior",),  # порог значимости |y|/√v > 1.96 — в ячейке приора
    ("b10d-prior-use-md", "0.01243"): ("b10d-prior",),
    ("b10d-prior-use-md", "0.02265"): ("b10d-prior",),
    ("b10d-prior-use-md", "2.49"): ("b10d-prior",),
    ("b10d-prior-use-md", "2.03"): ("b10d-prior",),
    ("b10d-prior-use-md", "1.72"): ("b10d-prior",),
    ("gen060", "0.55"): ("b10d-funnel",),
    ("gen060", "0.43"): ("b10d-funnel",),
}

# Ключи, которые своя названная ячейка-источник не подтверждает, но которые заклассифицированы явно (specs/Q32.md,
# tests/README.md): design_param — входной параметр дизайна (литерал в source названной ячейки, выводом не печатается),
# illustration — гипотетический пример. q29_check не отвергает ключ из Q29_PARAMS, которого нет в Q29_SOURCES;
# структуру, категории и якоря проверяет q29_params_errors в test_Q29.py.
Q29_PARAMS = {
    ("b10d-prior-md", "95%"): {
        "category": "design_param",
        "why": ("номинальный уровень интервала предсказания — параметр дизайна: в b10d-check задан двусторонним "
                "квантилем st.t.ppf(0.975, k − 2); выводом не печатается (печатается покрытие 0.927)"),
        "anchors": ("ниже номинальных 95%",),
        "source": ("b10d-check",),
        "literal": "0.975",
        "link": "двусторонний квантиль уровня: (1 + 0.95)/2 = 0.975",
    },
    ("b10d-prior-use-md", "5%"): {
        "category": "illustration",
        "why": ("«хотим +5%» — гипотетический пример желаемого MDE для сравнения с τ̂, иллюстрация, "
                "не вычисляется"),
        "anchors": ("хотим +5%",),
    },
}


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


def test_inv_4_numbers_in_new_and_edited_markdown_supported():
    """INV-4: каждое число \\d+\\.\\d+|\\d+% в новых markdown, gen060 и rZQRF3IdSodB поддержано выводом/source своей
    названной новой code-ячейки (Q29_SOURCES) или BASE-версией той же ячейки."""
    head = _by_id(_nb(REV))
    checked = {cid: sorted(set(NUM.findall(_src(head[cid])))) for cid in Q29_TARGETS}
    print(f"[info] числа в проверенных ячейках: {checked}")
    _q29_assert(_nb(REV), "test_B10d.py")


def test_inv_4_new_code_cells_have_outputs_and_int_execution_count():
    """INV-4: каждая новая code-ячейка имеет непустые outputs и целый execution_count (из прогона)."""
    head = _by_id(_nb(REV))
    for cid in NEW_CODE_IDS:
        c = head[cid]
        assert c.get("outputs"), f"{cid}: пустые outputs"
        assert _outputs_text_of([c]).strip(), f"{cid}: нет текстового вывода"
        assert isinstance(c.get("execution_count"), int), f"{cid}: execution_count = {c.get('execution_count')!r}"


EXACT_LINES = {
    "CORPUS": r"^CORPUS: k=40 ",
    "META": (r"^META: mu=-?0\.\d{5} lift=-?\d+\.\d{2}% tau2_naive=0\.\d{5} tau2_DL=0\.\d{5} "
             r"tau2_PM=0\.\d{5} tau2_true=0\.00090 I2=\d+\.\d%$"),
    "CHECK": r"^CHECK: R=300 ",
    "PRIOR": r"^PRIOR: mean=",
}


def test_inv_4_exact_lines_in_outputs_one_each():
    """INV-4: в выводах новых code-ячеек ровно одна строка на каждый формат CORPUS / META / CHECK / PRIOR."""
    head = _by_id(_nb(REV))
    out = _outputs_text_of([head[i] for i in NEW_CODE_IDS])
    for name, pat in EXACT_LINES.items():
        found = re.findall(pat, out, re.M)
        assert len(found) == 1, (name, found)
    print("[info] " + " | ".join(
        next(ln for ln in out.split("\n") if re.match(pat, ln)) for pat in EXACT_LINES.values()))


# ---------------------------------------------------------------- INV-5 (исполняемость, slow)
KEY_LINE = re.compile(r"^(CORPUS|META|CHECK|PRIOR): .*$", re.M)


@pytest.mark.slow
def test_inv_5_notebook_executes_and_key_lines_match(monkeypatch):
    """INV-5: ноутбук 16 исполняется nbclient сверху вниз (cwd = папка 16, MPLBACKEND=Agg по NOTEBOOK_BACKEND, таймаут ячейки 600 с)
    без CellExecutionError (включая asserts); строки CORPUS/META/CHECK/PRIOR прогона равны сохранённым в REV."""
    from nbformat import from_dict  # только для исполнения: nbclient ждёт NotebookNode, парсинг — через json

    # Пакеты обязаны быть: отсутствие — падение, а не skip (спека INV-5).
    import statsmodels  # noqa: F401
    import seaborn  # noqa: F401
    import ipywidgets  # noqa: F401
    import ipykernel  # noqa: F401
    import scipy  # noqa: F401
    import pandas  # noqa: F401
    import matplotlib  # noqa: F401

    head = _nb(REV)
    saved = _by_id(head)
    run = json.loads(json.dumps(head))
    for c in run["cells"]:
        c["source"] = _src(c)  # в памяти: nbclient ждёт source строкой; файл не меняется

    monkeypatch.setenv("PATH", os.path.dirname(sys.executable) + os.pathsep + os.environ.get("PATH", ""))
    nb = execute_notebook(from_dict(run), cwd=ROOT / FOLDER, backend=NOTEBOOK_BACKEND["16"], cell_timeout=600,
                          lesson="16")

    def key_lines(cells):
        return [m.group(0) for c in cells for m in KEY_LINE.finditer(_outputs_text_of([c]))]

    got = key_lines(nb["cells"])
    want = key_lines([saved[i] for i in NEW_CODE_IDS])
    print(f"[info] строки прогона: {got}")
    assert len(want) == 4, want
    assert got == want, f"строки прогона {got} != сохранённым {want}"


# ---------------------------------------------------------------- INV-6 (регрессия)
def test_inv_6_b06b_conditions_kept_in_markdown_head():
    """INV-6: в markdown 16 на HEAD сохранены условия B06b дословно (Фишер, Пауле + положительн, HK + max(1, q))."""
    head = _nb(HEAD)
    md = [_text(c.get("source")) for c in head["cells"] if c.get("cell_type") == "markdown"]

    def any_cell(*parts):
        return [i for i, t in enumerate(md) if all(p in t for p in parts)]

    assert any_cell("P[0.051, 0.051] = 0.018", "хотя бы в одном"), "нет ячейки с P[0.051, 0.051] = 0.018 и «хотя бы в одном»"
    assert any_cell("Пауле", "положительн"), "нет ячейки с Пауле и положительн"
    assert any_cell("не всегда", "max(1, q)"), "нет ячейки с «не всегда» и max(1, q)"


def test_inv_6_regression_tests_pass_on_head():
    """INV-6: pytest test_B06b, test_B01, test_B02 (-m 'not slow') — код возврата 0 (0 падений)."""
    r = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/test_B06b.py", "tests/test_B01.py", "tests/test_B02.py",
         "-m", "not slow", "-q", "-p", "no:cacheprovider"],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=900,
    )
    tail = "\n".join(r.stdout.strip().splitlines()[-5:])
    print(f"[info] регрессия: rc={r.returncode}\n{tail}")
    assert r.returncode == 0, f"регрессионные тесты упали (rc={r.returncode}):\n{r.stdout[-3000:]}"


def test_inv_6_site_builds(built_site):
    """INV-6: python site/build_site.py — код возврата 0."""
    r = built_site.proc
    assert r.returncode == 0, f"build_site rc={r.returncode}\n{r.stderr[-3000:]}"


def test_inv_6_adr_0011_exists_and_mentions_key_terms():
    """INV-6: docs/decisions/0011-*.md на HEAD существует и содержит Haloperidol, τ², B10d-2."""
    names = [n for n in _git("ls-tree", "--name-only", HEAD, f"{DECISIONS}/").splitlines()]
    adr = [n for n in names if fnmatch.fnmatch(Path(n).name, "0011-*.md")]
    assert adr, f"нет ADR 0011 в HEAD: {names}"
    text = _show(HEAD, adr[0])
    for term in ["Haloperidol", "τ²", "B10d-2"]:
        assert term in text, f"в {adr[0]} нет «{term}»"
