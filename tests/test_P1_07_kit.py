"""P1-07-1: кит — проверки шага на сборке (`checks_mode = "build"`, спека §6, инвариант I5).

Проверяет: `manifest.checks` — 4 шага ok, имена = `step.machine_checks`, sha256 = файлам `check/*.py`;
в teacher нет ячеек-проверок (`role: check`, `tags: [check]`); `report.md` — «проверки: 4/4 ok»; подмена ключа
`data/truth.json` → `BuildError("<шаг>: проверка <name>: …")`; `exec_cell` отдаёт `display_data` (PNG ≥ 1200 px,
Markdown/HTML) в порядке печати; `metadata.practice.part` — номер части эталона, `role: check` в /4 допустим.
"""
import base64
import json
import struct
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from practice_kit import build as B     # noqa: E402
from practice_kit import schema as S    # noqa: E402

CASE = "p1-clt-delta-ecom"
KIT = ROOT / "practice-kit"
SKEL = KIT / "skeletons" / "p1-clt-delta"
STEPS = ["L1", "A1", "K1", "K2"]
P27 = ["p2-checkout-ecom", "p3-offline-ecom", "p4-sequential-ecom",
       "p6-cluster-ecom", "p5-bayes-ecom", "p7-final-ecom"]


def _src(cell):
    return cell["source"] if isinstance(cell["source"], str) else "".join(cell["source"])


def _role(cell):
    return ((cell.get("metadata") or {}).get("practice") or {}).get("role")


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("p1_07_kit") / "kit"
    summary = B.build(CASE, out=out, reviewer="tests/test_P1_07_kit.py")
    load = lambda name: json.loads((out / name).read_text(encoding="utf-8"))   # noqa: E731
    return {"out": out, "summary": summary, "manifest": load("manifest.json"), "nb": load("practice.ipynb"),
            "student": load("student/practice.ipynb"),
            "report": (out / "report.md").read_text(encoding="utf-8")}


# ---------------------------------------------------------------- I5: проверки на сборке
def test_i5_manifest_checks_five_ok_and_sha(built):
    skel = tomllib.loads((SKEL / "skeleton.toml").read_text(encoding="utf-8"))
    assert skel["checks_mode"] == "build"
    steps = {b["id"]: b["step"] for b in skel["block"] if "step" in b}
    checks = built["manifest"]["checks"]
    assert set(checks) == set(STEPS) == set(steps)
    for step in STEPS:
        record = checks[step]
        assert record["ok"] is True, step
        assert record["names"] == steps[step]["machine_checks"], step
        assert record["sha256"] == __import__("hashlib").sha256(
            (SKEL / "check" / f"{step}.py").read_bytes()).hexdigest(), step
    assert "проверки: 4/4 ok" in built["report"]


def test_i5_teacher_has_no_check_cells_or_tags(built):
    cells = built["nb"]["cells"]
    assert all(_role(c) != "check" for c in cells)
    assert not any("check" in ((c.get("metadata") or {}).get("tags") or []) for c in cells)
    # ни одна ячейка не содержит текста check-файла (сервисные проверки в тетрадь не попали)
    for step in STEPS:
        check_src = B._strip_docstring((SKEL / "check" / f"{step}.py").read_text(encoding="utf-8"))
        assert all(_src(c) != check_src for c in cells if c["cell_type"] == "code"), step
    # solutions сохраняют тег solution, шапки # @title нет
    sols = [c for c in cells if _role(c) == "solution"]
    assert sols and all("solution" in ((c.get("metadata") or {}).get("tags") or []) for c in sols)
    assert all("# @title" not in _src(c) for c in cells)


def test_i5_tampered_truth_breaks_build(monkeypatch, tmp_path):
    """Подмена ключа data/truth.json → ассерт проверки шага → BuildError с именем проверки."""
    orig = B.DGP_PREPAY.generate

    def fake_generate(seed, case, domain, requires=(), state=None):
        gen = orig(seed, case, domain, requires, state=state)
        gen["truth"]["observed"]["p_a"] = float(gen["truth"]["observed"]["p_a"]) + 0.05
        return gen

    monkeypatch.setattr(B.DGP_PREPAY, "generate", fake_generate)
    with pytest.raises(B.BuildError) as exc:
        B.build(CASE, out=tmp_path / "tampered", reviewer="tests/test_P1_07_kit.py")
    message = str(exc.value)
    assert message.startswith("K1: проверка primary_matches_key:"), message
    assert not (tmp_path / "tampered" / "manifest.json").exists()


def test_i5_checks_mode_default_is_old_behaviour():
    """Поле только у /4; у старых /2 его нет — проверки остаются ячейками (поведение побайтно прежнее)."""
    assert S.DEFAULT_CHECKS_MODE == "cells"
    assert "checks_mode" in S.TOP_KEYS_V4 and "checks_mode" not in S.TOP_KEYS
    # PF-2: /4 — П1 и П2 (p2 переведён на /4); П3–П7 — схемы /2 без нового поля
    for path in sorted((KIT / "skeletons").glob("*/skeleton.toml")):
        doc = tomllib.loads(path.read_text(encoding="utf-8"))
        if path.parent.name in ("p1-clt-delta", "p2-checkout", "p3-offline", "p4-sequential", "p5-bayes", "p6-cluster"):
            assert doc["schema"] == S.SCHEMA_V4 and doc["checks_mode"] == "build", path
        else:
            assert doc["schema"] != S.SCHEMA_V4 and "checks_mode" not in doc, path


# ---------------------------------------------------------------- exec_cell: display_data (P1-07 §6)
def _png_size(b64):
    raw = base64.b64decode(b64)
    assert raw[:8] == b"\x89PNG\r\n\x1a\n"
    width, height = struct.unpack(">II", raw[16:24])
    return width, height, len(raw)


def test_exec_cell_matplotlib_plot_gives_png_over_1200px():
    ns = {"__name__": "__main__"}
    outs = B.exec_cell(ns, "import matplotlib.pyplot as plt\nplt.plot([0, 1, 2], [0, 1, 4])\n", "cell-fig")
    display = [o for o in outs if o["output_type"] == "display_data"]
    assert display, outs
    data = display[0]["data"]
    assert set(data) >= {"image/png", "text/plain"}
    width, height, size = _png_size(data["image/png"])
    assert width >= 1200 and height > 0 and size > 1000
    # фигура закрыта: следующая ячейка её не переотдаёт
    outs2 = B.exec_cell(ns, "x = 1\n", "cell-next")
    assert not [o for o in outs2 if o["output_type"] == "display_data"]


def test_exec_cell_display_order_and_mime_types():
    ns = {"__name__": "__main__"}
    source = ("from IPython.display import Markdown, HTML\n"
              "import pandas as pd\n"
              "df = pd.DataFrame({'метрика': ['доля'], 'A': ['22.18 %']})\n"
              'print("a")\n'
              'display(Markdown("**жирно**"))\n'
              'print("b")\n'
              'display(HTML("<b>x</b>"))\n'
              'display(df)\n')
    outs = B.exec_cell(ns, source, "cell-display")
    kinds = [(o["output_type"], o.get("name"), sorted((o.get("data") or {}).keys())) for o in outs]
    assert kinds == [
        ("stream", "stdout", []),
        ("display_data", None, ["text/markdown"]),
        ("stream", "stdout", []),
        ("display_data", None, ["text/html"]),
        ("display_data", None, ["text/html", "text/plain"]),
    ], kinds
    assert outs[0]["text"] == "a\n"
    assert outs[1]["data"]["text/markdown"] == "**жирно**"
    assert outs[2]["text"] == "b\n"
    assert outs[3]["data"]["text/html"] == "<b>x</b>"
    # P1-08 §4.3: DataFrame → text/html (сетка, без style=) + text/plain (без индекса)
    table = outs[4]["data"]
    assert "<table" in table["text/html"] and "style=" not in table["text/html"], table["text/html"][:200]
    assert 'border="1"' in table["text/html"]
    assert "метрика" in table["text/plain"] and "22.18 %" in table["text/plain"]


def test_exec_cell_plain_outputs_are_unchanged():
    """Без display выводы прежние: stderr → stdout → execute_result (байты П2–П7 не меняются)."""
    ns = {"__name__": "__main__"}
    outs = B.exec_cell(ns, 'print("out")\n1 + 1\n', "cell-plain")
    assert [o["output_type"] for o in outs] == ["stream", "execute_result"]
    assert outs[0]["name"] == "stdout" and outs[0]["text"] == "out\n"
    assert outs[1]["data"] == {"text/plain": "2"}


# ---------------------------------------------------------------- разметка эталона: части
def test_split_solution_by_percent_markers():
    src = "# %% Первая часть\nx = 1\n\n# %% Вторая часть\ny = 2\n"
    assert B._split_solution(src) == [("Первая часть", "x = 1"), ("Вторая часть", "y = 2")]
    # P1-07 I12: код до первого маркера — не отдельная часть, а часть 1 (иначе нарративы съезжают)
    assert B._split_solution("import math\n\n# %% Часть\nx = 1\n") == [("Часть", "import math\n\nx = 1")]
    # маркер без заголовка → BuildError
    with pytest.raises(B.BuildError):
        B._split_solution("# %%\n\n# %% Заголовок\nx = 1\n")
    with pytest.raises(B.BuildError):
        B._split_solution("# %% Первая\nx = 1\n# %%\ny = 2\n")
    # эталон без маркеров (весь код — «до первого # %%», которого нет) → BuildError
    with pytest.raises(B.BuildError):
        B._split_solution("x = 1\ny = 2\n")


def test_i12_no_code_before_first_marker_in_solution_files():
    """I12: в solution/<шаг>.py нет кода до первого `# %%`; у каждого маркера есть заголовок."""
    for step in STEPS:
        source = B._strip_docstring((SKEL / "solution" / f"{step}.py").read_text(encoding="utf-8"))
        lines = source.split("\n")
        first = next(i for i, line in enumerate(lines) if B.PART_MARK_RX.match(line))
        assert "\n".join(lines[:first]).strip() == "", (step, "код до первого # %%")
        parts = B._split_solution(source, where=f"solution/{step}.py")
        assert parts and all(heading and heading.strip() for heading, _src in parts), step


def test_v4_solution_cells_carry_part_and_check_role_is_allowed(built):
    env = B.S.env_practice()
    nb = built["nb"]
    sols = [c for c in nb["cells"] if _role(c) == "solution"]
    by_step = {}
    for cell in sols:
        p = cell["metadata"]["practice"]
        by_step.setdefault(p["id"], []).append(p["part"])
    for step in STEPS:
        assert by_step[step] == list(range(1, len(by_step[step]) + 1)), step
    # разбор бьётся в /4 и сегодня, и с дополнительной check-ячейкой (в /4 check допустим, но не обязателен)
    copy = json.loads(json.dumps(nb))
    copy["cells"].append({"cell_type": "code", "id": "cell-999", "execution_count": None, "outputs": [],
                          "metadata": {"practice": {"role": "check"}}, "source": "x = 1"})
    analysis = env.analyze_practice(copy)
    assert analysis["schema"] == "practice-skeleton/4"
    assert analysis["cell_prole"][-1] == "check" and analysis["removed"][-1] == len(copy["cells"]) - 1
    # part = 0 — ошибка разметки
    bad = json.loads(json.dumps(nb))
    sol_cell = next(c for c in bad["cells"] if _role(c) == "solution")
    sol_cell["metadata"]["practice"]["part"] = 0
    with pytest.raises(env.BuildError):
        env.analyze_practice(bad)
