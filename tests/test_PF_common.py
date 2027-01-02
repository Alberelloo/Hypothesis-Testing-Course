"""PF-00: общие инварианты практик /4 (PRACTICE-FORMAT v1.1, чеклист I1–I13) — параметризованы списком PF.

Первая строка списка — П1: ожидания = константам tests/test_P1_10_teacher.py (файл остаётся и хранит
П1-специфичные I3, I7, I8 и регрессии). Новая практика PF-k добавляет запись в PF и, при необходимости,
свой файл для специфичных проверок. Числа markdown здесь не проверяются — это делает сборка.
"""
import hashlib
import html as html_lib
import json
import re
import subprocess
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from practice_kit import build as B      # noqa: E402
from practice_kit import schema as S     # noqa: E402

KIT = ROOT / "practice-kit"


def _src(cell):
    s = cell.get("source", [])
    return s if isinstance(s, str) else "".join(s)


def _practice(cell):
    return (cell.get("metadata") or {}).get("practice") or {}


def _markdown(nb):
    return "\n".join(_src(c) for c in nb["cells"] if c["cell_type"] == "markdown")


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

# Стоп-фразы, запрещённые в любом /4: служебные маркеры процесса и внутренние имена (P1-10 §6).
STOP_PHRASES_COMMON = ("P1-0", "P1-05", "P1-09", "PF-0", "I11", "build.py", "tests/", "инвариант", "маркер",
                       "tools-doc", "T-code", "K3")
SUMMARY_TITLE = "Что получилось"


@dataclass(frozen=True)
class Expect:
    case: str                               # id кейса practice-kit/cases/<case>
    steps: tuple[str, ...]                  # id шагов case в порядке skeleton.toml
    step_types: tuple[str, ...]             # типы шагов (S.STEP_TYPES) в том же порядке
    tools: tuple[str, ...]                  # == skeleton.tools
    extra_rubrics: tuple[str, ...]          # == skeleton.extra_rubrics (может быть пусто)
    numbers_count: int                      # ключей numbers.json
    student_sha: str                        # sha256 student/practice.ipynb
    truth_sha: str                          # sha256 data/truth.json
    figure_count: int                       # <img в nbconvert-HTML
    html_tables: int                        # <table в nbconvert-HTML
    baseline: str | None = None             # модуль tests/ с CANONICAL_* константами (П1) или None
    extra_stop_phrases: tuple[str, ...] = ()
    stream_outputs: int = 0                 # stream-выводов (print эталонов) в тетради; П5 — 13


PF: dict[str, Expect] = {
    "p1-clt-delta-ecom": Expect(
        case="p1-clt-delta-ecom",
        steps=("L1", "A1", "K1", "K2"), step_types=("data-prep", "validate", "estimate", "present"),
        tools=("sample_size", "var_ratio_delta", "RatioStats", "ratio_delta_stats", "effect_estimate",
               "format_number"),
        extra_rubrics=("rubrics/decide.md",), numbers_count=79,
        student_sha="a8a39744ba0770b597333c51f936d5fe9a7b3c47f93ff2fe8108a2eb2f2c667c",
        truth_sha="cec099525dfc5778f6cc649bca550cd60eb06476d71711e9578c0bc79c26563f",
        figure_count=3, html_tables=17, baseline="tests/p1_02_baseline.py",
        extra_stop_phrases=("Отчёт для бизнес-заказчика", "Записка для бизнес-заказчика",
                            "записке следующего шага", "уходит в записку", "эффект на день словами")),
    "p2-checkout-ecom": Expect(
        case="p2-checkout-ecom",
        steps=("D1", "L1", "A1", "K1", "K2"),
        step_types=("design", "data-prep", "validate", "estimate", "present"),
        tools=("sample_size", "_diff_props", "z_test_props", "ni_test", "z_test_means",
               "apply_decision_rule", "format_number"),
        extra_rubrics=("rubrics/decide.md",), numbers_count=83,
        student_sha="0b44d58695bbf6d8ed44c91644f2221f73e663c2820d429b1815643ea0d074c8",
        truth_sha="2b16333f9c401d65e025f19cfeef54a0a4beca33cb1fe9d1c8133fa7c63138f5",
        figure_count=1, html_tables=15, baseline="tests/p2_02_baseline.py"),   # 15 <table в nbconvert-HTML; display_data html-таблиц 9
    "p3-offline-ecom": Expect(
        case="p3-offline-ecom",
        steps=("L1", "D1", "A1", "K1", "K2"),
        step_types=("data-prep", "design", "validate", "estimate", "present"),
        tools=("sample_size", "_diff_props", "z_test_props", "ni_test", "z_test_means",
               "apply_decision_rule", "format_number", "power_at_volume", "psi_balance",
               "apply_decision_rule_payback"),
        extra_rubrics=("rubrics/decide.md",), numbers_count=133,
        student_sha="fc09f47f007cb4ff26b4247ac7bedcd6670a635bb32c369ee7b2e6cc718960b2",
        truth_sha="6d07356f5a6651d7ceb92de050ad91f300bebbd7f5e9f1691e0448faa6b661ef",
        figure_count=1, html_tables=28, baseline="tests/p3_02_baseline.py"),   # 28 <table в HTML; display_data таблиц 22
    "p4-sequential-ecom": Expect(
        case="p4-sequential-ecom",
        steps=("L1", "D1", "A1", "K1", "K2"),
        step_types=("data-prep", "design", "validate", "estimate", "present"),
        tools=("sample_size", "_diff_props", "z_test_props", "ni_test", "z_test_means",
               "apply_decision_rule", "format_number", "gst_boundaries", "msprt_log_lambda",
               "msprt_radius", "always_valid_p", "apply_decision_rule_sequential"),
        extra_rubrics=("rubrics/decide.md",), numbers_count=188,
        student_sha="575f971ed477c39fe1cb90b4798f9cf9640e6650b70b423b401967d56362c473",
        truth_sha="7064dacf2b132caff9bad740eab9c4bc6afae853662edfa7fd57f310fde1f634",
        figure_count=1, html_tables=25, baseline="tests/p4_02_baseline.py"),   # 25 <table в HTML; display_data таблиц 19
    "p5-bayes-ecom": Expect(
        case="p5-bayes-ecom",
        steps=("D1", "A1", "K1", "K2"),
        step_types=("design", "validate", "estimate", "present"),
        tools=("sample_size", "_diff_props", "z_test_props", "ni_test", "z_test_means",
               "apply_decision_rule", "format_number", "beta_mean", "beta_sd", "beta_log_pdf",
               "beta_pdf", "_beta_cf", "beta_ix", "beta_cdf", "beta_sf", "beta_quantile",
               "beta_interval", "p_gt_sum", "expected_loss_sum", "simpson", "posterior_grid",
               "p_gt_quad", "expected_loss_quad", "mc_samples", "mcse_proportion", "mcse_mean",
               "loss_below_threshold", "decide_by_plan"),
        extra_rubrics=("rubrics/decide.md",), numbers_count=153,
        student_sha="f95fc36338f4969866f3dae1a4f28ba5bc82483bdc1479357f0b7a3d83039ae4",
        truth_sha="df1f4cc1436ffa5aeedfd15fce83715503d89c947aa1a70e5e6d0a5699c9bdcf",
        figure_count=1, html_tables=18, baseline="tests/p5_01_baseline.py",   # 18 <table в HTML; display_data таблиц 13
        stream_outputs=13),
    "p6-cluster-ecom": Expect(
        case="p6-cluster-ecom",
        steps=("L1", "A1", "K1", "K2"),
        step_types=("data-prep", "validate", "estimate", "present"),
        tools=("sample_size", "_diff_props", "z_test_props", "ni_test", "apply_decision_rule",
               "format_number", "mcse_proportion", "format_number_p6", "publish_p6", "cluster_summary",
               "icc_anova", "design_effect", "_ib_cf", "_ib_ix", "t_sf", "t_quantile", "cr1_diff",
               "mde_at_counts", "perm_pvalue", "perm_ci_inversion"),
        extra_rubrics=("rubrics/decide.md",), numbers_count=164,
        student_sha="6a46ec3dbb8094b9cf96e6761a982d418c044111d77cb14ed05d64e0903a89e0",
        truth_sha="74f76f272cd55eea8062bfc69d0e40f45bb5afbdbcc12f73054282d05dd5505d",
        figure_count=1, html_tables=17, baseline="tests/p6_01_baseline.py", stream_outputs=4),
}
CASES = sorted(PF)


def _effective_tool_order(names):
    """Порядок действующих (последних) определений kit/tools.py: у sample_size/format_number в преамбулу
    идёт типизированная версия; S.tool_names() — порядок первого определения (PF-00 §5.1 п.1)."""
    src = S.TOOLS_PATH.read_text(encoding="utf-8")
    seg = S.tool_segments(src)[1]
    order = sorted(seg, key=lambda n: src.find(seg[n]))
    return [n for n in order if n in names]


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _inp(exp):
    return B.load_inputs(B.resolve_case(exp.case))


def _skel(exp):
    return tomllib.loads((_inp(exp)["skel_dir"] / "skeleton.toml").read_text(encoding="utf-8"))


def _templates(exp):
    return (_inp(exp)["case_path"].parent / "llm" / "templates.toml").read_text(encoding="utf-8")


@pytest.fixture(scope="module", params=CASES)
def pf(request, tmp_path_factory):
    exp = PF[request.param]
    out = tmp_path_factory.mktemp(f"pf_{exp.case}") / "kit"
    B.build(exp.case, out=out, reviewer="tests/test_PF_common.py")
    nb = json.loads((out / "practice.ipynb").read_text(encoding="utf-8"))
    return {"exp": exp, "out": out, "nb": nb,
            "numbers": json.loads((out / "numbers.json").read_text(encoding="utf-8")),
            "manifest": json.loads((out / "manifest.json").read_text(encoding="utf-8")),
            "rubrics": (out / "rubrics.md").read_text(encoding="utf-8")}


@pytest.fixture(scope="module")
def rendered(pf):
    proc = subprocess.run([sys.executable, "-m", "nbconvert", "--to", "html", "--stdout",
                           str(pf["out"] / "practice.ipynb")], cwd=str(ROOT), capture_output=True)
    assert proc.returncode == 0, proc.stderr.decode("utf-8", "replace")[-2000:]
    return proc.stdout.decode("utf-8")


def test_i1_preamble_clean(pf):
    """I1: преамбула (cells[4], role == "tool", source_hidden) — только выбранные каркасом инструменты
    и publish; комментарии — из белого списка PREAMBLE_HEAD/PREAMBLE_TAIL_V4; запрещённых подстрок нет;
    compile() проходит; текст == PREAMBLE_HEAD + _preamble_tools(ctx, tools) + PREAMBLE_TAIL_V4."""
    exp, nb = pf["exp"], pf["nb"]
    cell = nb["cells"][4]
    assert cell["cell_type"] == "code" and _practice(cell).get("role") == "tool"
    assert cell["metadata"].get("jupyter", {}).get("source_hidden") is True
    src = _src(cell)
    allowed = {ln for ln in (B.PREAMBLE_HEAD + "\n" + B.PREAMBLE_TAIL_V4).split("\n")
               if ln.lstrip().startswith("#")}
    comments = [ln for ln in src.split("\n") if ln.lstrip().startswith("#")]
    assert set(comments) <= allowed, [ln for ln in comments if ln not in allowed][:5]
    for needle in STOP_PHRASES_COMMON + exp.extra_stop_phrases:
        assert needle not in src, needle
    compile(src, "preamble", "exec")
    defined = set(re.findall(r"(?m)^(?:def|class)\s+([A-Za-z_][A-Za-z0-9_]*)", src))
    assert defined == set(exp.tools) | {"publish"}, defined
    tools = B._preamble_tools(_inp(exp), list(exp.tools))
    assert [ln for ln in tools.split("\n") if ln.lstrip().startswith("#")] == []
    compile(tools, "preamble-tools", "exec")
    assert src == B.PREAMBLE_HEAD + tools.strip("\n") + B.PREAMBLE_TAIL_V4


def test_i2_no_tcode(pf):
    """I2: T-code нет: нет ячейки kind == "tools-doc"; <details в markdown = числу шагов; cells[4] —
    скрытая преамбула; cells[5] — первый шаг; в ките нет P1_TOOLS_DOC/_tools_doc_cell/P1_TOOLS_MODE."""
    exp, nb = pf["exp"], pf["nb"]
    cells = nb["cells"]
    assert not any(_practice(c).get("kind") == "tools-doc" for c in cells)
    assert sum(_src(c).count("<details") for c in cells if c["cell_type"] == "markdown") == len(exp.steps)
    assert not any("T-code" in _src(c) or "tools-doc" in _src(c) for c in cells)
    assert cells[4]["cell_type"] == "code" and _practice(cells[4]).get("role") == "tool"
    assert cells[4]["metadata"].get("jupyter", {}).get("source_hidden") is True
    assert _practice(cells[5]).get("id") == exp.steps[0]
    assert not hasattr(B, "P1_TOOLS_DOC") and not hasattr(B, "_tools_doc_cell") and not hasattr(B, "P1_TOOLS_MODE")


def test_i4_structure(pf):
    """I4: каркас /4: seq == brief, data, task, criteria, case×N; шаги и типы — как в ожиданиях; tools —
    в порядке tools.py; roles method/tool нет; context_blocks == {I} ∪ <шаг>.discussion ∪ <шаг>.n<k>;
    в тетради ровно N шагов и N критериальных <details>."""
    exp, nb = pf["exp"], pf["nb"]
    skel, skel_dir = _skel(exp), _inp(exp)["skel_dir"]
    assert skel["schema"] == S.SCHEMA_V4
    assert tuple(skel["tools"]) == exp.tools
    assert (list(exp.tools) == _effective_tool_order(exp.tools)
            or list(exp.tools) == [n for n in S.tool_names() if n in exp.tools])   # PF-2-1: оба порядка файла
    assert tuple(skel.get("extra_rubrics", ())) == exp.extra_rubrics
    blocks = skel["block"]
    assert [b.get("kind") or b.get("role") for b in blocks] == [
        "brief", "data", "task", "criteria"] + ["case"] * len(exp.steps)
    assert [b["id"] for b in blocks if b.get("kind") == "case"] == list(exp.steps)
    assert [b["id"] for b in blocks if b.get("kind") in ("brief", "data", "task", "criteria")] == [
        "I", "DATA", "TASK", "CRIT"]
    steps = [(b["id"], b["step"]) for b in blocks if "step" in b]
    assert [(bid, st["type"]) for bid, st in steps] == list(zip(exp.steps, exp.step_types))
    assert not any(b.get("role") in ("method", "tool") for b in blocks)
    expected = {"I"}
    for bid, st in steps:
        expected.add(f"{bid}.discussion")
        parts = len(re.findall(r"(?m)^# %%", (skel_dir / st["solution"]).read_text(encoding="utf-8")))
        expected |= {f"{bid}.n{k}" for k in range(1, parts + 1)}
    assert set(skel["context_blocks"]) == expected
    step_ids = {_practice(c).get("id") for c in nb["cells"]
                if _practice(c).get("role") in ("discussion", "solution")}
    assert step_ids == set(exp.steps), step_ids
    assert sum(1 for c in nb["cells"] if c["cell_type"] == "markdown"
               and f"<summary>Что нужно было сделать</summary>" in _src(c)) == len(exp.steps)


def test_i5_registry_and_truth(pf):
    """I5: реестр чисел — ровно numbers_count ключей; data/truth.json байт-в-байт (truth_sha)."""
    exp = pf["exp"]
    assert len(pf["numbers"]) == exp.numbers_count
    assert _sha(pf["out"] / "data" / "truth.json") == exp.truth_sha


def test_i6_rubrics_md(pf):
    """I6: rubrics.md == «## <заголовок шага>» + рубрика шага для каждого шага, затем extra_rubrics
    (заголовок = H1 файла без «# »); в каждом разделе ровно 4 аспекта (строки «| **»)."""
    exp, skel = pf["exp"], _skel(pf["exp"])
    skel_dir = _inp(exp)["skel_dir"]
    parts = [f"## {b['title']}\n\n{(skel_dir / b['step']['rubric']).read_text(encoding='utf-8').strip()}"
             for b in skel["block"] if "kind" in b and "step" in b]
    for ref in skel.get("extra_rubrics", []):
        text = (skel_dir / ref).read_text(encoding="utf-8").strip()
        title = next(ln for ln in text.split("\n") if ln.startswith("# "))[2:].strip()
        parts.append(f"## {title}\n\n{text}")
    assert pf["rubrics"] == "\n\n".join(parts) + "\n"
    for sec in pf["rubrics"].split("\n## ")[1:]:
        assert len([ln for ln in sec.split("\n") if ln.startswith("| **")]) == 4


def test_i9_summaries(pf):
    """I9: итоги — ровно по одному «### Что получилось» на шаг, в порядке шагов; 90–140 слов,
    4–7 предложений, ≤ 30 слов в предложении, ≤ 4 чисел, без идентификаторов/формул (P1-09 I4)."""
    exp, nb = pf["exp"], pf["nb"]
    summaries = []
    for c in nb["cells"]:
        if c["cell_type"] != "markdown":
            continue
        head, _, body = _src(c).partition("\n")
        if head.strip() == f"### {SUMMARY_TITLE}":
            summaries.append((_practice(c).get("id"), body.strip()))
    assert [s for s, _ in summaries] == list(exp.steps)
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


def test_i10_student(pf):
    """I10: student — 8 ячеек, sha == ожиданию и manifest.student_sha256; student-тексты не блоки templates."""
    exp = pf["exp"]
    student = pf["out"] / "student" / "practice.ipynb"
    assert _sha(student) == exp.student_sha == pf["manifest"]["student_sha256"]
    assert len(json.loads(student.read_text(encoding="utf-8"))["cells"]) == 8
    assert "text/I" not in _templates(exp)


def test_i11_nbconvert(pf, rendered):
    """I11: nbconvert rc 0: <img == figure_count; <details == числу шагов, в каждом критериальном —
    <table с 4 строками тела и без <pre>; выходных <pre> 0; код преамбулы в <pre> ровно один раз
    (по строке «REGISTRY = {}»); <table == html_tables; формулы в HTML есть."""
    exp, html = pf["exp"], rendered
    bad = []
    if html.count("<img") != exp.figure_count:
        bad.append("<img: %d" % html.count("<img"))
    if html.count("<details") != len(exp.steps):
        bad.append("<details: %d" % html.count("<details"))
    crit = [d for d in re.findall(r"<details[^>]*>.*?</details>", html, flags=re.S)
            if "Что нужно было сделать" in d]
    if len(crit) != len(exp.steps) or any("<table" not in d for d in crit):
        bad.append("критериальные details")
    for d in crit:
        body_rows = re.findall(r"<tr[^>]*>", d.split("<tbody")[-1]) if "<tbody" in d else []
        if len(body_rows) != 4 or "<pre" in d:
            bad.append(("строк тела", len(body_rows)))
    pres = re.findall(r"<pre[^>]*>.*?</pre>", html, flags=re.S)
    out_pre = [p for p in pres if "<span" not in p]
    if len(out_pre) != exp.stream_outputs:
        bad.append("выходных <pre>: %d (ожидалось %d)" % (len(out_pre), exp.stream_outputs))
    plain = [html_lib.unescape(re.sub(r"<[^>]+>", "", p)) for p in pres]
    if sum(1 for p in plain if "REGISTRY = {}" in p) != 1:
        bad.append("копий кода преамбулы (REGISTRY = {}) в <pre>")
    if html.count("<table") != exp.html_tables:
        bad.append("<table: %d != %d" % (html.count("<table"), exp.html_tables))
    if "$" not in html and "\\(" not in html:
        bad.append("в HTML нет формул")
    assert not bad, bad


def test_i12_baseline(pf):
    """I12: manifest.{notebook,numbers,student}_sha256 == пересчитанным; reviews/<case>@1.json == teacher;
    numbers_count; для П1 — константы tests/p1_02_baseline.py (если Expect.baseline задан)."""
    exp, out, mf = pf["exp"], pf["out"], pf["manifest"]
    tsha, nsha = _sha(out / "practice.ipynb"), _sha(out / "numbers.json")
    assert mf["notebook_sha256"] == tsha and mf["numbers_sha256"] == nsha
    assert mf["student_sha256"] == exp.student_sha
    rev = json.loads((KIT / "reviews" / f"{exp.case}@1.json").read_text(encoding="utf-8"))
    assert rev["notebook_sha256"] == tsha
    if exp.baseline is not None:
        base_src = (ROOT / exp.baseline).read_text(encoding="utf-8")
        assert f'CANONICAL_TEACHER_NB_SHA256 = "{tsha}"' in base_src
        assert f'CANONICAL_NUMBERS_SHA256 = "{nsha}"' in base_src
        assert f'CANONICAL_STUDENT_NB_SHA256 = "{exp.student_sha}"' in base_src


def test_i13_stop_phrases(pf):
    """I13: стоп-фразы (общие + практики) в markdown teacher — 0; в templates.toml, text/*.md, rubrics/*.md — 0."""
    exp = pf["exp"]
    stop = STOP_PHRASES_COMMON + exp.extra_stop_phrases
    hits = [p for p in stop if p in _markdown(pf["nb"])]
    assert not hits, hits
    skel_dir = _inp(exp)["skel_dir"]
    corpus = {"templates.toml": _templates(exp)}
    for p in sorted((skel_dir / "text").glob("*.md")) + sorted((skel_dir / "rubrics").glob("*.md")):
        corpus[p.name] = p.read_text(encoding="utf-8")
    hits = [(name, p) for name, text in corpus.items() for p in stop if p in text]
    assert not hits, hits
