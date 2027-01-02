"""P1-10: teacher П1 после четвёртого фидбека — преамбула без внутренних комментариев, без T-code,
без шага K3 (4 шага в тетради, 51 ячейка), extra_rubrics, столбцы с усами и честный масштаб строки 1 K2.

I1–I13 — инварианты `specs/P1-10.md` §5. Сверх них сохранены ещё применимые регрессионные проверки
P1-09 (теория на месте, критерии таблицей, display-таблицы, ссылки, контракт фигур и оформление осей).
"""
import ast
import hashlib
import html as html_lib
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from practice_kit import build as B      # noqa: E402
from practice_kit import schema as S     # noqa: E402

CASE = "p1-clt-delta-ecom"
KIT = ROOT / "practice-kit"
SKEL = KIT / "skeletons" / "p1-clt-delta"
CASE_DIR = KIT / "cases" / CASE
STEPS = ["L1", "A1", "K1", "K2"]
FIG_STEPS = ["L1", "K1", "K2"]
SUMMARY = "Что нужно было сделать"
BASE_COMMIT = "55ff5c79"          # база P1-10 (P1-09 закрыт) — для git diff
STUDENT_SHA = "a8a39744ba0770b597333c51f936d5fe9a7b3c47f93ff2fe8108a2eb2f2c667c"
TRUTH_SHA = "cec099525dfc5778f6cc649bca550cd60eb06476d71711e9578c0bc79c26563f"

FORMULA_BLOCKS = {
    "A1.n1": {"srm-chi2"}, "A1.n2": {"mde"}, "A1.n3": {"delta-example"},
    "K1.n1": {"z-share"}, "K1.n2": {"ni-test", "alt-direction"}, "K1.n3": {"delta-example"},
}
REF_IDS = {"delta-example", "ni-test", "mde", "srm-chi2", "z-share", "alt-direction"}

# 18 удалённых ключей K3: 9 «старых» (были в снимке 88) и 9 cum_* (появились в P1-09).
K3_OLD_KEYS = {"horizon_days", "rev_per_visitor_a", "rev_per_visitor_b", "delta_rev_per_visitor",
               "delta_first_orders_per_day", "delta_rev_per_day_full", "forecast_delta_30d",
               "forecast_first_orders_30d", "max_conversion_delay_days"}
K3_CUM_KEYS = {"cum_first_orders_a", "cum_first_orders_b", "cum_registered_a", "cum_registered_b",
               "cum_revenue_a", "cum_revenue_b", "cum_diff_first_orders", "cum_diff_registered",
               "cum_diff_revenue"}

# P1-10 §6: закрытый список стоп-фраз teacher-markdown и текстов каркаса/кейса.
STOP_PHRASES = ("P1-0", "P1-05", "P1-09", "I11", "build.py", "tests/", "инвариант", "маркер",
                "tools-doc", "T-code", "K3", "Отчёт для бизнес-заказчика", "Записка для бизнес-заказчика",
                "записке следующего шага", "уходит в записку", "эффект на день словами")

# P1-10 §4.5.2: K2.n2 дословно (шаблон с плейсхолдерами до подстановки).
K2_N2 = (
    "Теперь показываю метрики в группах — верхняя строка фигуры из двух рядов и трёх колонок. "
    "По каждой метрике два столбца: A (синий) и B (оранжевый со штриховкой), над каждым — усы интервала "
    "и подпись значения. Конверсия в первый заказ: A — {{n.conv_a}}, B — {{n.conv_b}}. "
    "Доля регистраций: A — {{n.reg_a}}, B — {{n.reg_b}}. Средний чек первого заказа: A — {{n.aov_a}} ₽, "
    "B — {{n.aov_b}} ₽. Интервал среднего чека — из дисперсии дельта-метода по посетителям. "
    "Ось значений начинается не от нуля — разрыв отмечен на оси и назван в заголовке панели: иначе усы "
    "в долях процента не видны, а масштаб разницы задаёт сам интервал."
)

# P1-10 §4.3.5: rubrics/decide.md дословно (рубрика записки, extra_rubrics).
DECIDE_MD = """# Рубрика записки для бизнес-заказчика

Ответ — записка для бизнес-заказчика, которую студент пишет в конце ноутбука по заданию (эталона в teacher-тетради нет — шаг удалён по решению заказчика, P1-10). Числа для сверки — в truth.json (`observed`: выручка на посетителя по группам, эффект в день и за горизонт плана) и в плане (`visitors_per_day`, `horizon_days`).

| Критерий | Что нужно было сделать | Что не нужно | Средне |
|---|---|---|---|
| **Выбор подхода и основание** | эффект назван по трём метрикам плана<br>решение принято по правилу плана: основная метрика значима и интервал выше нуля, по guardrail неухудшение доказано, средний чек приведён справочно<br>решение названо словом: выкатывать поэтапно или не выкатывать | Записка пересказывает p-value без эффекта и денег | Эффект назван по одной метрике |
| **Условия применимости** | названы проверка сплита до оценок, плановый объём и фиксация метрик заранее<br>интервал истолкован как частотная процедура<br>допущения перевода в деньги названы: прежний поток, сохранение эффекта, только первые заказы | Условия не названы; поправки на множественность введены задним числом | Условия названы частично |
| **Объяснение и подача (артефакты: таблицы, график, записка)** | записка двумя абзацами: что получилось и что это значит для бизнеса<br>названы конверсия обеих групп с интервалом, регистрации против границы плана, средний чек и деньги: на посетителя, в день и за месяц<br>без лишних цифр и жаргона | Записки нет или она не двумя абзацами | Записка есть, но без денег в день или за месяц |
| **Решение и следующий шаг** | решение сверено с правилом плана<br>названы риски, допущения и что наблюдать после выкатки<br>намечен следующий шаг: поэтапная выкатка с контролем трёх метрик либо новый тест с названной причиной | Решение не сформулировано | Решение есть, но не следует правилу плана |"""

# P1-10 §4.5.3: present.md — новые ячейки (Стало) и исчезнувшие (Было).
PRESENT_NEW = (
    "показаны значения A и B столбцами с усами интервалов по трём метрикам",
    "в строке 1 ось значений начинается не от нуля: разрыв отмечен на оси и назван в заголовке панели, усы интервалов видны",
    "в строке 2 — полоса интервала, ноль и граница плана для регистраций, подпись последней точки",
    "ось обрезана без пометки разрыва — разница выглядит точной; на графике регистраций нет границы плана",
    "Оси подписаны, но подписи групп или единиц неполные; разрыв оси не отмечен; граница guardrail не отмечена",
    "значения групп столбцами с интервалами (строка 1)",
    "вывод для заказчика сформулирован словами: что менять и почему — таблица и фигура его подтверждают",
    "Эффект и интервал названы, но вывод для заказчика не сформулирован словами",
)
PRESENT_OLD = (
    "показаны значения A и B с интервалами по трём метрикам",
    "масштаб не обрезан, нанесены маркеры и подписи последних точек",
    "сказано, что эффект на день уходит в записку для бизнес-заказчика",
)


def _src(cell):
    s = cell.get("source", [])
    return s if isinstance(s, str) else "".join(s)


def _practice(cell):
    return (cell.get("metadata") or {}).get("practice") or {}


def _role(cell):
    return _practice(cell).get("role")


def _markdown(nb):
    return "\n".join(_src(c) for c in nb["cells"] if c["cell_type"] == "markdown")


def _blocks():
    doc = json.loads((CASE_DIR / "llm" / "blocks.json").read_text(encoding="utf-8"))
    return doc["blocks"]


def _step_cells(nb, step):
    return [c for c in nb["cells"] if _practice(c).get("id") == step and _role(c) in ("discussion", "solution")]


def _git_diff_stat(*paths):
    proc = subprocess.run(["git", "diff", "--stat", BASE_COMMIT, "--", *paths], cwd=str(ROOT),
                          capture_output=True, text=True, encoding="utf-8")
    assert proc.returncode == 0, proc.stderr
    return proc.stdout.strip()


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("p1_10_teacher") / "kit"
    B.build(CASE, out=out, reviewer="tests/test_P1_10_teacher.py")
    load = lambda name: json.loads((out / name).read_text(encoding="utf-8"))   # noqa: E731
    return {"out": out, "nb": load("practice.ipynb"), "numbers": load("numbers.json"),
            "manifest": load("manifest.json"),
            "rubrics": (out / "rubrics.md").read_text(encoding="utf-8")}


@pytest.fixture(scope="module")
def captured(tmp_path_factory):
    """Захват `Figure` и пространства имён сборки (levels — для правила масштаба I7)."""
    seen = []
    state = {"cell": None, "ns": None}
    orig_display, orig_exec = B._display_data, B.exec_cell

    def spy_display(obj):
        if type(obj).__name__ == "Figure":
            seen.append((state["cell"], obj))
        return orig_display(obj)

    def spy_exec(ns, source, cell_id, *args, **kwargs):
        state["cell"] = cell_id
        state["ns"] = ns
        try:
            return orig_exec(ns, source, cell_id, *args, **kwargs)
        finally:
            state["cell"] = None

    B._display_data, B.exec_cell = spy_display, spy_exec
    try:
        out = tmp_path_factory.mktemp("p1_10_capture") / "kit"
        B.build(CASE, out=out, reviewer="tests/test_P1_10_teacher.py")
    finally:
        B._display_data, B.exec_cell = orig_display, orig_exec
    nb = json.loads((out / "practice.ipynb").read_text(encoding="utf-8"))
    by_id = {c["id"]: c for c in nb["cells"]}
    by_step = {}
    for cell_id, fig in seen:
        step = _practice(by_id[cell_id]).get("id")
        by_step.setdefault(step, []).append(fig)
    return {"out": out, "nb": nb, "figs": seen, "by_step": by_step,
            "levels": state["ns"]["levels"],
            "numbers": json.loads((out / "numbers.json").read_text(encoding="utf-8"))}


@pytest.fixture(scope="module")
def rendered(built):
    proc = subprocess.run([sys.executable, "-m", "nbconvert", "--to", "html", "--stdout",
                           str(built["out"] / "practice.ipynb")],
                          cwd=str(ROOT), capture_output=True)
    assert proc.returncode == 0, proc.stderr.decode("utf-8", "replace")[-2000:]
    return proc.stdout.decode("utf-8")


def _grid(fig):
    for ax in fig.axes:
        ss = getattr(ax, "get_subplotspec", lambda: None)()
        if ss is not None:
            gs = ss.get_gridspec()
            return gs.nrows, gs.ncols
    return None, None


def _png_count(nb, step):
    return sum(1 for c in nb["cells"] if _practice(c).get("id") == step
               for o in (c.get("outputs") or [])
               if o.get("output_type") == "display_data" and "image/png" in (o.get("data") or {}))


# ================================================================ P1-10 I1–I13
def test_i1_preamble_clean(built):
    """I1: П1-преамбула (`cells[4]`, role == "tool") без внутренних комментариев: каждая строка,
    начинающаяся с `#`, входит в белый список PREAMBLE_HEAD/PREAMBLE_TAIL_V4; запрещённых подстрок нет;
    compile() проходит; effect_estimate … DECISION_TEXT есть."""
    nb = built["nb"]
    cell = nb["cells"][4]
    assert cell["cell_type"] == "code"
    assert _practice(cell).get("role") == "tool"
    assert cell["metadata"].get("jupyter", {}).get("source_hidden") is True
    src = _src(cell)
    allowed = {ln for ln in (B.PREAMBLE_HEAD + "\n" + B.PREAMBLE_TAIL_V4).split("\n")
               if ln.lstrip().startswith("#")}
    comments = [ln for ln in src.split("\n") if ln.lstrip().startswith("#")]
    assert comments, "в преамбуле должен остаться только белый список комментариев"
    assert set(comments) <= allowed, [ln for ln in comments if ln not in allowed][:5]
    for needle in ("P1-0", "I11", "build.py", "tests/", "инвариант", "маркер",
                   "apply_decision_rule", "Копии"):
        assert needle not in src, needle
    compile(src, "preamble", "exec")
    for name in ("def effect_estimate", "DECISION_TEXT", "def sample_size", "def format_number",
                 "def var_ratio_delta", "def ratio_delta_stats", "def publish"):
        assert name in src, name
    for legacy in ("def z_test_props", "def ni_test", "def z_test_means", "def apply_decision_rule",
                   "def ratio_effect", "def _diff_props", "def _format_number_v1", "_format_number_v1"):
        assert legacy not in src, legacy
    # tools-блок (то, что вернул _preamble_tools) — без строк-комментариев вообще
    ctx = B.load_inputs(B.resolve_case(CASE))
    tools = B._preamble_tools(ctx)
    assert [ln for ln in tools.split("\n") if ln.lstrip().startswith("#")] == []
    compile(tools, "preamble-tools", "exec")
    assert "P1-0" not in tools and "I11" not in tools and "tests/" not in tools


def test_i2_no_tcode(built):
    """I2: T-code нет: в teacher нет ячейки kind == "tools-doc", <details в markdown = 4,
    cells[4] — преамбула с jupyter.source_hidden == True; в ките нет P1_TOOLS_DOC/_tools_doc_cell/
    P1_TOOLS_MODE; check_markdown без исключения для fenced-блока."""
    nb = built["nb"]
    cells = nb["cells"]
    assert not any(_practice(c).get("kind") == "tools-doc" for c in cells)
    assert sum(_src(c).count("<details") for c in cells if c["cell_type"] == "markdown") == 4
    assert not any("T-code" in _src(c) for c in cells)
    assert not any("tools-doc" in _src(c) for c in cells)
    assert cells[4]["cell_type"] == "code" and _practice(cells[4]).get("role") == "tool"
    assert cells[4]["metadata"].get("jupyter", {}).get("source_hidden") is True
    assert _practice(cells[5]).get("id") == "L1"
    assert not hasattr(B, "P1_TOOLS_DOC")
    assert not hasattr(B, "_tools_doc_cell")
    assert not hasattr(B, "P1_TOOLS_MODE")
    # fenced-блок с числом теперь не исключение ни для какой markdown-ячейки
    fenced = "```python\nx = 10.0\n```\n"

    def md_cell(source):
        return {"cell_type": "markdown", "id": "cell-000",
                "metadata": {"practice": {"role": "discussion"}}, "source": source}

    with pytest.raises(B.BuildError):
        B.check_markdown([md_cell(fenced)], {}, [])
    with pytest.raises(B.BuildError):
        B.check_markdown([md_cell(fenced + "уровень 95 %")], {}, [])
    # обычная формула по-прежнему проходит
    B.check_markdown([md_cell("См. $z_{1-\\alpha/2}$ и $\\chi^2$.")], {}, [])


def test_i3_i11_p1_05_untouched():
    """I3: I11 P1-05 не тронут: `git diff 55ff5c79 -- practice-kit/kit/tools.py` пуст; dgp_prepay.py
    тоже не тронут. Побайтная сборка П2–П7 (sha = ревью) проверяется test_P1_05_kit.py."""
    assert _git_diff_stat("practice-kit/kit/tools.py") == ""
    assert _git_diff_stat("practice-kit/kit/dgp_prepay.py") == ""
    for pid in ("p2-checkout-ecom", "p3-offline-ecom", "p4-sequential-ecom", "p5-cluster-ecom",
                "p6-bayes-ecom", "p7-final-ecom"):
        assert _git_diff_stat(f"practice-kit/reviews/{pid}@1.json") == "", pid


def test_i4_four_steps_no_k3(built):
    """I4: четыре шага: seq == ["brief","data","task","criteria","case"×4]; ids L1,A1,K1,K2 и типы
    data-prep/validate/estimate/present; файлов K3 нет; K3 нет в skeleton.toml/templates.toml/
    blocks.json; extra_rubrics == ["rubrics/decide.md"]; context_blocks — ожидаемое множество без K3."""
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    blocks = skel["block"]
    assert [b.get("kind") or b.get("role") for b in blocks] == [
        "brief", "data", "task", "criteria", "case", "case", "case", "case"]
    assert [b["id"] for b in blocks if b.get("kind") == "case"] == STEPS
    assert [b["id"] for b in blocks if b.get("kind") in ("brief", "data", "task", "criteria")] == [
        "I", "DATA", "TASK", "CRIT"]
    steps = [(b["id"], b["step"]) for b in blocks if "step" in b]
    assert [(bid, st["type"]) for bid, st in steps] == [
        ("L1", "data-prep"), ("A1", "validate"), ("K1", "estimate"), ("K2", "present")]
    assert not any(b.get("role") in ("method", "tool") for b in blocks)
    for rel in ("text/K3.md", "solution/K3.py", "check/K3.py"):
        assert not (SKEL / rel).exists(), rel
    for rel, text in (("skeleton.toml", (SKEL / "skeleton.toml").read_text(encoding="utf-8")),
                      ("templates.toml", (CASE_DIR / "llm" / "templates.toml").read_text(encoding="utf-8")),
                      ("blocks.json", (CASE_DIR / "llm" / "blocks.json").read_text(encoding="utf-8"))):
        assert "K3" not in text, rel
    assert skel.get("extra_rubrics") == ["rubrics/decide.md"]
    assert (SKEL / "rubrics" / "decide.md").is_file()
    expected = {"I"}
    for bid, st in steps:
        expected.add(f"{bid}.discussion")
        sol = (SKEL / st["solution"]).read_text(encoding="utf-8")
        parts = len(re.findall(r"(?m)^# %%", sol))
        expected |= {f"{bid}.n{k}" for k in range(1, parts + 1)}
    assert set(skel["context_blocks"]) == expected
    # в тетради 4 шага и 51 ячейка; 4 критериальных <details>
    nb = built["nb"]
    assert len(nb["cells"]) == 51
    step_ids = {_practice(c).get("id") for c in nb["cells"]
                if _practice(c).get("role") in ("discussion", "solution")}
    assert step_ids == set(STEPS), step_ids
    assert [c for c in nb["cells"] if _practice(c).get("id") == "K3"] == []
    assert sum(1 for c in nb["cells"] if c["cell_type"] == "markdown"
               and "<summary>Что нужно было сделать</summary>" in _src(c)) == 4


def test_i5_registry_79_truth_unchanged(built):
    """I5: реестр 79 ключей; ни одного из 18 K3-ключей; значения 79 оставшихся равны P1-09; truth.json
    байт-в-байт равен P1-09 (sha cec099525dfc5778f6cc649bca550cd60eb06476d71711e9578c0bc79c26563f)."""
    snap = json.loads((ROOT / "tests" / "p1_09_baseline_numbers.json").read_text(encoding="utf-8"))
    base = {r["key"]: r["value"] for r in snap}
    cur = {r["key"]: r["value"] for r in built["numbers"]}
    assert len(cur) == 79
    assert len(built["numbers"]) == 79
    assert len(base) == 88
    assert set(cur) <= set(base)
    assert set(base) - set(cur) == K3_OLD_KEYS
    assert not (set(cur) & K3_CUM_KEYS)
    changed = [k for k in cur if base[k] != cur[k]]
    assert not changed, changed[:10]
    truth = (built["out"] / "data" / "truth.json").read_bytes()
    assert hashlib.sha256(truth).hexdigest() == TRUTH_SHA
    # ни денег, ни K3-ключей в реестре
    assert not (K3_OLD_KEYS | K3_CUM_KEYS) & set(cur)


def test_i6_rubrics_md(built):
    """I6: rubrics.md П1 = 5 секций: 4 шага + «## Рубрика записки для бизнес-заказчика» (таблица
    4 строки, аспекты RUBRIC_ASPECTS); П2–П7 без extra_rubrics (байт-в-байт — test_P1_05_kit)."""
    text = built["rubrics"]
    heads = [ln for ln in text.split("\n") if ln.startswith("## ")]
    assert len(heads) == 5, heads
    assert heads[-1] == "## Рубрика записки для бизнес-заказчика"
    tail = text.split("## Рубрика записки для бизнес-заказчика", 1)[1]
    rows = [ln for ln in tail.split("\n") if ln.startswith("| **")]
    assert len(rows) == 4, rows
    for row, (needle, _label) in zip(rows, S.RUBRIC_ASPECTS):
        assert needle in row.lower(), (needle, row[:120])
    for sec in text.split("## ")[1:]:
        assert len([ln for ln in sec.split("\n") if ln.startswith("| **")]) == 4
    # P2–P7: ключа extra_rubrics нет — их rubrics.md выводится прежней формулой (test_P1_05_kit)
    for pid in ("p2-checkout", "p3-offline", "p4-sequential", "p5-cluster", "p6-bayes", "p7-final"):
        sk = tomllib.loads((KIT / "skeletons" / pid / "skeleton.toml").read_text(encoding="utf-8"))
        assert "extra_rubrics" not in sk, pid
    assert _git_diff_stat("practice-kit/skeletons/p2-checkout", "practice-kit/skeletons/p3-offline",
                          "practice-kit/skeletons/p4-sequential", "practice-kit/skeletons/p5-cluster",
                          "practice-kit/skeletons/p6-bayes", "practice-kit/skeletons/p7-final") == ""
    # сама рубрика записки — дословно §4.3.5
    assert (SKEL / "rubrics" / "decide.md").read_text(encoding="utf-8").strip() == DECIDE_MD.strip()


def test_i7_k2_row1_bars_axis(captured):
    """I7: K2 строка 1 = столбцы A/B с усами (2 Rectangle: низ = ylim[0], верх = значение A/B;
    вертикальные сегменты усов = [lo, hi]; 2 подписи %.2f % / %.1f ₽; ylim = опубликованному;
    при axis_from_zero == False — ≥ 2 линий gid == "axis-break" и суффикс «(ось не от нуля)»; правило
    масштаба и 10·hw; строка 2 и легенда без изменений (6 записей, A/B — Patch))."""
    fig = captured["by_step"]["K2"][0]
    levels = captured["levels"]
    numbers = {r["key"]: r["value"] for r in captured["numbers"]}
    assert len(levels) == 3
    assert [p["key"] for p in levels] == ["conv", "reg", "aov"]
    for j, panel in enumerate(levels):
        ax = fig.axes[j]
        hw = float(panel["hw_max"])
        ylo, yhi = (float(v) for v in panel["ylim"])
        assert hw == pytest.approx(max(panel["a_ci"][1] - panel["a"], panel["b_ci"][1] - panel["b"]),
                                   rel=0.0, abs=1e-9)
        lo_all = min(panel["a_ci"][0], panel["b_ci"][0])
        hi_all = max(panel["a_ci"][1], panel["b_ci"][1])
        assert ylo == pytest.approx(max(0.0, lo_all - 1.5 * hw), rel=0.0, abs=1e-7)
        assert yhi == pytest.approx(hi_all + 1.5 * hw, rel=0.0, abs=1e-7)
        assert not bool(panel["axis_from_zero"]), j
        assert yhi - ylo <= 10.0 * hw + 1e-9, (j, yhi - ylo, hw)
        assert "ось не от нуля" in panel["headline"]
        assert panel["headline"].startswith(panel["title"] + ": итог за окно с интервалом")
        assert "\n" in panel["headline"]            # заголовок в 2 строки (решение lead)
        assert ax.get_title() == panel["headline"]
        assert tuple(float(v) for v in ax.get_ylim()) == pytest.approx((ylo, yhi), rel=0.0, abs=1e-9)
        # столбцы: ровно 2 Rectangle, низ = ylim[0], верх = значению A/B
        rects = [p for p in ax.patches if isinstance(p, Rectangle)]
        assert len(rects) == 2, len(rects)
        rs = sorted(rects, key=lambda r: r.get_x())
        for r, v in zip(rs, (float(panel["a"]), float(panel["b"]))):
            assert r.get_y() == pytest.approx(ylo, rel=0.0, abs=1e-9)
            assert r.get_y() + r.get_height() == pytest.approx(v, rel=0.0, abs=1e-9)
        assert rs[1].get_hatch() == "//"
        # вертикальные сегменты усов — LineCollection: x одинаков, y = (lo, hi)
        vert = []
        for coll in ax.collections:
            if isinstance(coll, LineCollection):
                for seg in coll.get_segments():
                    if len(seg) == 2 and abs(float(seg[0][0]) - float(seg[1][0])) < 1e-12:
                        vert.append((float(seg[0][0]), float(seg[0][1]), float(seg[1][1])))
        assert len(vert) == 2, vert
        vert.sort()
        for (x, y0, y1), ci in zip(vert, (panel["a_ci"], panel["b_ci"])):
            assert x == pytest.approx(0.0 if ci is panel["a_ci"] else 1.0)
            assert y0 == pytest.approx(float(ci[0]), rel=0.0, abs=1e-9)
            assert y1 == pytest.approx(float(ci[1]), rel=0.0, abs=1e-9)
        # caps — Line2D с маркером "_"
        caps = [ln for ln in ax.lines if ln.get_marker() == "_"]
        assert len(caps) >= 2
        # 2 подписи значений
        assert len(ax.texts) == 2
        got = sorted(t.get_text() for t in ax.texts)
        vals = (float(panel["a"]), float(panel["b"]))
        if panel["unit"] == "%":
            want = sorted(f"{v:.2f} %" for v in vals)
        else:
            want = sorted(f"{v:.1f} ₽" for v in vals)
        assert got == want, (got, want)
        for t, hi in zip(sorted(ax.texts, key=lambda t: t.get_position()[0]), (panel["a_ci"][1], panel["b_ci"][1])):
            assert float(t.get_position()[1]) == pytest.approx(float(hi) + 0.3 * hw, rel=0.0, abs=1e-7)
        # разрыв оси: ≥ 2 линии gid == "axis-break"
        breaks = [ln for ln in ax.lines if ln.get_gid() == "axis-break"]
        assert len(breaks) >= 2
        assert ax.get_xlabel() == "Группа" and panel["unit"] in ax.get_ylabel()

    # Строка 2 — без изменений: полоса, ноль, граница плана, последняя точка = K1, заголовок в 2 строки
    effects = [numbers["conv_effect"] * 100.0, numbers["reg_effect"] * 100.0, numbers["aov_effect"]]
    for k in range(3):
        ax = fig.axes[3 + k]
        title = ax.get_title()
        assert "\n" in title, title
        eff_line = next(ln for ln in ax.lines if ln.get_label() == "эффект B − A")
        ys = [float(v) for v in eff_line.get_ydata()]
        assert len(ys) == 14
        assert ys[-1] == pytest.approx(effects[k], rel=0.0, abs=1e-9)
        assert eff_line.get_marker() not in (None, "None", "")
        zero = next(ln for ln in ax.lines if ln.get_label() == "ноль")
        assert all(abs(float(v)) < 1e-12 for v in zero.get_ydata())
        fills = [c for c in ax.collections if c.get_label() == "интервал 1−α"]
        assert fills, "нет полосы интервала"
        assert len([t for t in ax.texts]) >= 1
        assert "к концу окна" in title
    ref = [ln for ln in fig.axes[4].lines if ln.get_label() == "граница плана регистраций"]
    assert ref and all(float(v) == pytest.approx(numbers["reg_margin_abs"] * 100.0, abs=1e-12)
                       for v in ref[0].get_ydata())
    assert not [ln for ln in fig.axes[3].lines if ln.get_label() == "граница плана регистраций"]
    # тики строки 2 — даты через день (7 непустых из 14)
    for k in range(3):
        labels = [t.get_text() for t in fig.axes[3 + k].get_xticklabels()]
        assert len(labels) == 14 and sum(1 for x in labels if x) == 7, labels
        assert all("," in x or "." in x or x == "" for x in labels)
    # легенда: 6 записей; первые два handle — Patch (A/B), а не Line2D
    assert len(fig.legends) == 1
    leg = fig.legends[0]
    assert [t.get_text() for t in leg.get_texts()] == [
        "Группа A", "Группа B", "эффект B − A", "интервал 1−α", "ноль", "граница плана регистраций"]
    assert isinstance(leg.legend_handles[0], Patch) and not isinstance(leg.legend_handles[0], Line2D)
    assert isinstance(leg.legend_handles[1], Patch) and not isinstance(leg.legend_handles[1], Line2D)
    # check/K2.py: правило масштаба и 10·hw — в машинной проверке; manifest K2 ok
    check_src = (SKEL / "check" / "K2.py").read_text(encoding="utf-8")
    assert "10.0 * hw" in check_src and "1.5 * hw" in check_src
    manifest = json.loads((captured["out"] / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["checks"]["K2"]["ok"] is True


def test_i8_texts(built):
    """I8: тексты: K2.md содержит «столбцами с усами», «разрыв обязан быть отмечен», «таблица и фигура
    говорят одно и то же»; в text/*.md, templates.toml, rubrics нет записк-связок и K3; present.md — по
    §4.5.3; decide.md — по §4.3.5."""
    k2md = (SKEL / "text" / "K2.md").read_text(encoding="utf-8")
    for phrase in ("столбцами с усами", "разрыв обязан быть отмечен",
                   "таблица и фигура говорят одно и то же"):
        assert phrase in k2md, phrase
    blocks = _blocks()
    assert blocks["K2.n2"] == K2_N2
    assert "K3" not in blocks["K2.n2"]
    tpl = (CASE_DIR / "llm" / "templates.toml").read_text(encoding="utf-8")
    text_files = sorted((SKEL / "text").glob("*.md"))
    rubrics = sorted((SKEL / "rubrics").glob("*.md"))
    corpus = [("templates.toml", tpl)] + [(p.name, p.read_text(encoding="utf-8")) for p in text_files + rubrics]
    for name, text in corpus:
        for bad in ("записке следующего шага", "уходит в записку", "эффект на день словами", "K3"):
            assert bad not in text, (name, bad)
    present = (SKEL / "rubrics" / "present.md").read_text(encoding="utf-8")
    for phrase in PRESENT_NEW:
        assert phrase in present, phrase
    for phrase in PRESENT_OLD:
        assert phrase not in present, phrase
    for bad in ("записку для бизнес-заказчика", "эффект на день уходит в записку"):
        assert bad not in present, bad
    decide = (SKEL / "rubrics" / "decide.md").read_text(encoding="utf-8")
    assert decide.strip() == DECIDE_MD.strip()
    # рубрики: 4 аспекта, во 2-й колонке 2–4 пункта
    for rf in rubrics:
        rows = [ln for ln in rf.read_text(encoding="utf-8").split("\n") if ln.startswith("| **")]
        assert len(rows) == 4, rf.name
        for row in rows:
            cells = row.split("|")
            parts = [p for p in cells[2].split("<br>") if p.strip()]
            assert 2 <= len(parts) <= 4, (rf.name, len(parts))


def test_i9_summaries(built):
    """I9: итоги: ровно 4 «Что получилось» (L1, A1, K1, K2) по правилам P1-09 I4 (90–140 слов,
    4–7 предложений, ≤ 30 слов в предложении, ≤ 4 чисел, без идентификаторов); записки в тетради нет."""
    nb = built["nb"]
    summaries = []
    notes = []
    for c in nb["cells"]:
        if c["cell_type"] != "markdown":
            continue
        head, _, body = _src(c).partition("\n")
        if head.strip() == "### Что получилось":
            summaries.append((_practice(c).get("id"), body.strip()))
        if head.strip() == "### Записка для бизнес-заказчика":
            notes.append((_practice(c).get("id"), body.strip()))
    assert len(summaries) == 4, [s for s, _ in summaries]
    assert [s for s, _ in summaries] == STEPS
    assert notes == []
    assert "### Записка для бизнес-заказчика" not in _markdown(nb)
    bad = []
    for cid, body in summaries:
        wc = len(body.split())
        if not 90 <= wc <= 140:
            bad.append("%s: слов %d" % (cid, wc))
        sents = _sentences(body)
        if not 4 <= len(sents) <= 7:
            bad.append("%s: предложений %d" % (cid, len(sents)))
        for sent in sents:
            if len(sent.split()) > 30:
                bad.append("%s: предложение > 30 слов" % cid)
            if len(_NUM_RX.findall(sent)) > 4:
                bad.append("%s: чисел в предложении > 4" % cid)
        bad += ["%s: %s" % (cid, tok) for tok in _forbidden_tokens(body)]
    assert not bad, bad


def test_i10_student_unchanged(built):
    """I10: Student не изменился: sha a8a39744…, 8 ячеек; text/{I,TASK,CRIT,DATA}.md, assessment.md,
    tickets.toml байт-в-байт (git diff 55ff5c79 пуст)."""
    student = built["out"] / "student" / "practice.ipynb"
    assert hashlib.sha256(student.read_bytes()).hexdigest() == STUDENT_SHA
    snb = json.loads(student.read_text(encoding="utf-8"))
    assert len(snb["cells"]) == 8
    assert _git_diff_stat(
        "practice-kit/skeletons/p1-clt-delta/text/I.md",
        "practice-kit/skeletons/p1-clt-delta/text/TASK.md",
        "practice-kit/skeletons/p1-clt-delta/text/CRIT.md",
        "practice-kit/skeletons/p1-clt-delta/text/DATA.md",
        "practice-kit/skeletons/p1-clt-delta/assessment.md",
        "practice-kit/skeletons/p1-clt-delta/tickets.toml") == ""
    tpl = (CASE_DIR / "llm" / "templates.toml").read_text(encoding="utf-8")
    assert "text/I" not in tpl  # student-тексты не блоки templates


def test_i11_nbconvert(built, rendered):
    """I11: nbconvert rc 0: <img 3 (L1, K1, K2), <details 4 (внутри каждого <table с 4 строками тела),
    <pre> с кодом преамбулы 0 (дубля нет: ровно один <pre> с def effect_estimate — исполняемая
    ячейка), выходных <pre> 0."""
    html = rendered
    bad = []
    if html.count("<img") != 3:
        bad.append("<img: %d" % html.count("<img"))
    if html.count("<details") != 4:
        bad.append("<details: %d" % html.count("<details"))
    details = re.findall(r"<details[^>]*>.*?</details>", html, flags=re.S)
    crit = [d for d in details if "Что нужно было сделать" in d]
    if len(crit) != 4 or any("<table" not in d for d in crit):
        bad.append("критериальные details")
    for d in crit:
        body_rows = re.findall(r"<tr[^>]*>", d.split("<tbody")[-1]) if "<tbody" in d else []
        if len(body_rows) != 4:
            bad.append(("строк тела", len(body_rows)))
        if "<pre" in d:
            bad.append("pre внутри details")
    pres = re.findall(r"<pre[^>]*>.*?</pre>", html, flags=re.S)
    out_pre = [p for p in pres if "<span" not in p]
    if out_pre:
        bad.append("выходных <pre>: %d" % len(out_pre))
    plain = [html_lib.unescape(re.sub(r"<[^>]+>", "", p)) for p in pres]
    if sum(1 for p in plain if "def effect_estimate" in p) != 1:
        bad.append("копий кода преамбулы (def effect_estimate) в <pre>: %d"
                   % sum(1 for p in plain if "def effect_estimate" in p))
    if html.count("<table") != 17:
        bad.append("<table: %d != 17" % html.count("<table"))
    if "$" not in html and "\\(" not in html:
        bad.append("в HTML нет формул")
    assert not bad, bad
    assert "ось не от нуля" in html
    assert "22.18 %" in html and "23.55 %" in html


def test_i12_baseline_numbers_count(built):
    """I12: Baseline/ревью обновлены: teacher sha и numbers sha в p1_02_baseline.py = канонической
    сборке, reviews/…@1.json = teacher sha; NUMBERS_COUNT == 79."""
    out = built["out"]
    tsha = hashlib.sha256((out / "practice.ipynb").read_bytes()).hexdigest()
    nsha = hashlib.sha256((out / "numbers.json").read_bytes()).hexdigest()
    ssha = hashlib.sha256((out / "student" / "practice.ipynb").read_bytes()).hexdigest()
    mf = built["manifest"]
    assert mf["notebook_sha256"] == tsha
    assert mf["numbers_sha256"] == nsha
    assert mf["student_sha256"] == ssha == STUDENT_SHA
    base_src = (ROOT / "tests" / "p1_02_baseline.py").read_text(encoding="utf-8")
    assert f'CANONICAL_TEACHER_NB_SHA256 = "{tsha}"' in base_src
    assert f'CANONICAL_NUMBERS_SHA256 = "{nsha}"' in base_src
    assert f'CANONICAL_STUDENT_NB_SHA256 = "{STUDENT_SHA}"' in base_src
    assert 'CANONICAL_SEED = 5101' in base_src
    assert 'SEED_FREE_START = 5103' in base_src
    rev = json.loads((KIT / "reviews" / f"{CASE}@1.json").read_text(encoding="utf-8"))
    assert rev["notebook_sha256"] == tsha
    assert len(built["numbers"]) == 79
    case_src = (ROOT / "tests" / "test_P1_05_case.py").read_text(encoding="utf-8")
    m = re.search(r"(?m)^NUMBERS_COUNT\s*=\s*(\d+)", case_src)
    assert m and int(m.group(1)) == 79, m.group(0) if m else None


def test_i13_stop_phrases(built):
    """I13: Стоп-фразы §6 в markdown teacher — 0 (кроме white-list: P1-10 в decide.md/skeleton —
    преподавательские файлы, «записка» в text/I.md, text/TASK.md — student не меняется)."""
    md = _markdown(built["nb"])
    hits = [p for p in STOP_PHRASES if p in md]
    assert not hits, hits
    corpus = {"templates.toml": (CASE_DIR / "llm" / "templates.toml").read_text(encoding="utf-8")}
    for p in sorted((SKEL / "text").glob("*.md")) + sorted((SKEL / "rubrics").glob("*.md")):
        corpus[p.name] = p.read_text(encoding="utf-8")
    hits = [(name, p) for name, text in corpus.items() for p in STOP_PHRASES if p in text]
    assert not hits, hits
    assert "K3" not in md and "tools-doc" not in md and "T-code" not in md


# ================================================================ P1-09 / P1-08: сохранённые регрессии
def test_reg_theory_on_place(built):
    """P1-09 I1 (регрессия): 6 формульных нарративов A1.n1–n3, K1.n1–n3; $ больше нигде."""
    blocks = _blocks()
    bad = []
    for key, refs in FORMULA_BLOCKS.items():
        text = blocks.get(key, "")
        if "$" not in text:
            bad.append(key + ": нет формулы")
            continue
        got = set(re.findall(r"\{\{ref\.([a-z0-9-]+)\}\}", text))
        if got != refs:
            bad.append("%s: refs %r != %r" % (key, sorted(got), sorted(refs)))
        if text.count("$$") > 2:
            bad.append(key + ": больше одного $$…$$")
    others = [k for k, v in blocks.items() if "$" in str(v) and k not in FORMULA_BLOCKS]
    if others:
        bad.append("$ вне шести формул: %r" % others[:5])
    for f in ("text/M-delta.md", "text/T-props.md"):
        if (SKEL / f).exists():
            bad.append(f + " ещё есть")
    ids = [b.get("id") for b in tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))["block"]]
    for gone in ("M-delta", "T-props", "K3"):
        if gone in ids:
            bad.append(gone + " ещё есть")
    md = _markdown(built["nb"])
    for word in ("Шаг 1", "выведем", "доказательств", "align", "cases"):
        if word in md:
            bad.append("запрещённое слово %r" % word)
    assert not bad, bad
    # $ — ровно в 6 markdown-ячейках
    dollar_cells = [i for i, c in enumerate(built["nb"]["cells"])
                    if c["cell_type"] == "markdown" and "$" in _src(c)]
    assert len(dollar_cells) == 6, dollar_cells


def test_reg_no_case_duplicate(built):
    """P1-08 I2 (регрессия): нет дубля кейса, `.task` нет."""
    nb = built["nb"]
    md = _markdown(nb)
    assert "**Кейс.**" not in md
    holders = [c for c in nb["cells"] if c["cell_type"] == "markdown" and "Вы — аналитик маркетплейса" in _src(c)]
    assert len(holders) == 1 and _practice(holders[0]).get("kind") == "brief"
    assert holders[0] is nb["cells"][0]
    tpl = (CASE_DIR / "llm" / "templates.toml").read_text(encoding="utf-8")
    blocks = _blocks()
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    assert ".task" not in tpl
    assert not any(str(k).endswith(".task") for k in blocks)
    assert not any(str(x).endswith(".task") for x in skel["context_blocks"])
    assert "task" not in S.CONTEXT_PARTS and "discussion" in S.CONTEXT_PARTS


_TABLE_ROW_RX = re.compile(r"^\|\s*\*\*(.+?)\*\*\s*\|\s*(.*?)\s*\|\s*$")


def test_reg_criteria_tables_with_bullets(built):
    """P1-09 I2 (регрессия): критерии — таблица с bullet-пунктами в <details>."""
    nb = built["nb"]
    for step in STEPS:
        cells = [c for c in _step_cells(nb, step)
                 if f"<summary>{SUMMARY}</summary>" in _src(c)]
        assert len(cells) == 1, (step, "ровно одна discussion-ячейка критериев")
        cell = cells[0]
        assert cell["cell_type"] == "markdown" and _role(cell) == "discussion"
        text = _src(cell)
        assert "<details>" in text and "<summary>" + SUMMARY + "</summary>" in text
        assert "| Критерий | Что нужно было сделать |" in text and "|---|---|" in text
        rows = [m.groups() for line in text.split("\n") if (m := _TABLE_ROW_RX.match(line.strip()))]
        assert len(rows) == 4, (step, [h for h, _ in rows])
        for (head, body), (needle, _label) in zip(rows, S.RUBRIC_ASPECTS):
            assert needle in head.lower(), (step, head, needle)
            parts = body.split("<br>")
            assert 2 <= len(parts) <= 4, (step, head, len(parts))
            for part in parts:
                assert part.startswith("• "), (step, head, part[:40])
                rest = part[2:].strip()
                assert rest and rest[0].islower(), (step, head, rest[:40])
        assert "Что не нужно" not in text and "Средне" not in text, step


def test_reg_html_tables_and_no_execute_result(built):
    """P1-09 I3 (регрессия): нет execute_result; html-таблицы display_data с text/plain, правило T."""
    nb = built["nb"]
    assert not [o for c in nb["cells"] for o in (c.get("outputs") or [])
                if o.get("output_type") == "execute_result"]
    tables = [o["data"] for c in nb["cells"] for o in (c.get("outputs") or [])
              if o.get("output_type") == "display_data" and "text/html" in (o.get("data") or {})]
    assert len(tables) == 12, len(tables)
    for data in tables:
        assert "<table" in data["text/html"] and "text/plain" in data
        assert "style=" not in data["text/html"]
    assert not [o for c in nb["cells"] for o in (c.get("outputs") or [])
                if o.get("output_type") == "display_data" and "text/plain" in (o.get("data") or {})
                and not (set(o["data"]) & {"text/html", "image/png", "text/markdown"})]
    bad = []
    for data in tables:
        lines = data["text/plain"].split("\n")
        if any(len(line) > 100 for line in lines):
            bad.append("строка > 100")
        cells = [html_lib.unescape(re.sub(r"<[^>]+>", "", c)).strip()
                 for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", data["text/html"], flags=re.S)]
        if any(len(c) > 28 for c in cells):
            bad.append("ячейка > 28")
        heads = re.findall(r"<th[^>]*>.*?</th>", data["text/html"], flags=re.S)
        if len(heads) > 7:
            bad.append("столбцов > 7")
    assert not bad, bad


def test_reg_figures_contract(captured):
    """P1-09 I6 (регрессия): фигуры: L1 1, K1 1, K2 одна 2×3 (6 осей); PNG 3; forest/panels/ECDF нет."""
    by_step = captured["by_step"]
    assert len(by_step.get("L1", [])) == 1
    assert len(by_step.get("K1", [])) == 1
    k2 = by_step.get("K2", [])
    assert len(k2) == 1 and len(k2[0].axes) == 6 and _grid(k2[0]) == (2, 3)
    assert sum(_png_count(captured["nb"], s) for s in FIG_STEPS) == 3
    assert [_png_count(captured["nb"], s) for s in FIG_STEPS] == [1, 1, 1]
    src = "\n".join(p.read_text(encoding="utf-8") for p in sorted((SKEL / "solution").glob("*.py")))
    assert "forest" not in src and "panels" not in src
    assert "ECDF" not in src and "ecdf" not in src


def test_reg_figure_axes_labelled(captured):
    """P1-09 I11 (регрессия): оси/единицы/заголовки/сетка/легенда; маркеры у линий-графиков."""
    bad = []
    for step in STEPS:
        for fig in captured["by_step"].get(step, []):
            if not (fig.legends or any(ax.get_legend() is not None for ax in fig.axes)):
                bad.append((step, "нет легенды"))
            for ax in fig.axes:
                xl, yl = ax.get_xlabel(), ax.get_ylabel()
                if not xl.strip() or not yl.strip():
                    bad.append((step, "пустая подпись оси"))
                if not any(u in (xl + " " + yl).lower() for u in ("%", "₽", "п.п.", "день", "шт.")):
                    bad.append((step, "единица оси"))
                if not ax.get_title().strip():
                    bad.append((step, "нет заголовка"))
                lines = ax.get_lines()
                if lines and not any(ln.get_marker() not in (None, "None", "") for ln in lines):
                    bad.append((step, "у линий нет маркеров"))
                if not lines and not ax.patches:
                    bad.append((step, "нет ни линий, ни столбцов"))
                grids = ax.get_xgridlines() + ax.get_ygridlines()
                if not grids or not grids[0].get_visible():
                    bad.append((step, "сетка выключена"))
    assert not bad, bad


def test_reg_refs_links(built):
    """P1-09 I10 (регрессия): id П1 — 6 штук; PF-00: таблица общая (31 id), id П1 входят в неё."""
    refs = tomllib.loads((KIT / "kit" / "refs.toml").read_text(encoding="utf-8"))["refs"]
    blocks = _blocks()
    all_blocks = "\n".join(str(v) for v in blocks.values())
    assert REF_IDS <= set(refs), sorted(REF_IDS - set(refs))
    assert len(refs) == 31      # PF-00: 6 id П1 + 25 id для П2–П7
    for rid in sorted(REF_IDS):
        assert f"{{{{ref.{rid}}}}}" in all_blocks, rid
    md = _markdown(built["nb"])
    links = re.findall(r"\[([^\]]+)\]\(([^)]*lectures/[^)]*)\)", md)
    assert links
    for _text, href in links:
        assert not href.startswith("http") and "lectures/" in href
    # PF-00 §5.2: refs.toml расширен 25 id для П2–П7 (таблица общая) — прежняя проверка «refs.toml не
    # менялся с базы» снята; 6 id П1 и ссылки П1 выше сверены.



# ================================================================ helpers I9
_FORBIDDEN_WORD = re.compile(r"(?<![A-Za-zА-Яа-яЁё])(?:SD|SE|ITT|SRM|ddof|alpha|df|p_ni)(?![A-Za-zА-Яа-яЁё])")
_IDENT_RX = re.compile(r"[A-Za-zА-Яа-яЁё0-9]+_[A-Za-zА-Яа-яЁё0-9]+")
_NUM_RX = re.compile(r"\d+(?:[.,]\d+)?")


def _sentences(text):
    t = text.replace("п.п.", "пп").replace("т. е.", "то есть")
    return [p for p in re.split(r"(?<=[.!?])\s+", t) if p.strip()]


def _forbidden_tokens(text):
    out = []
    if "`" in text:
        out.append("backtick")
    if "√" in text:
        out.append("√")
    if "$" in text:
        out.append("$")
    out += sorted(set(_FORBIDDEN_WORD.findall(text)))
    if _IDENT_RX.search(text):
        out.append("идентификатор")
    if "наивная SE" in text:
        out.append("наивная SE")
    return out
