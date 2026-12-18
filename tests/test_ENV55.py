"""ENV-55: фигуры практик в экспорте — осознанно без фигур и страж (specs/ENV-55.md, ADR 0045).

Решение B: экспорт не читает `figures/p*` (это фигуры ноутбуков каталога курса, source-режим), сборки кита
графических выводов не порождают (`kit/build.py::exec_cell` пишет только stream и text/plain), поэтому в репозитории
читки практики идут без фигур, README читки их не обещает, а в stderr — одна строка `ИНФО`. Страж
`_practice_media_guard`: вывод `image/*` или импорт библиотеки графиков в собранной практике — rc 1 с путём и
ячейкой (графика не пропадает молча). Лекции — по-прежнему строго: расхождение манифеста фигур — rc 1.

Инварианты: ENV-166 у практик в экспорте нет `figures/**`, выводов `image/*` и импортов графиков; подсаженный
в сборку вывод или импорт останавливает export (rc 1, путь и ячейка). ENV-167 export на чистом дереве: rc 0,
в stderr нет «ПРЕДУПРЕЖДЕНИЕ», ровно одна строка «ИНФО» о фигурах практик с «ENV-55»; устаревший манифест
фигур лекции — по-прежнему rc 1. ENV-168 `figures/p1…p7` не тронуты: `notebook_sha256` = sha256 `practice.ipynb`
каталога курса, файлы фигур на месте с совпавшим sha256, `interact` — список; source-сборка rc 0, число слайдов — из манифеста (ENV-68).
ENV-169 решение записано: ADR 0045 с триггером A2, README кита, README читки без `figures/` в строке практик.

Экспорт отказывает на изменённом дереве (E6), поэтому fixture делает неглубокий клон HEAD и экспортирует в клоне
(как tests/test_ENV34e.py). Отрицательный контроль ENV-166 — тот же клон и подмена `build.build` в процессе
экспорта: после настоящей сборки в ноутбук П1 подсаживается вывод или импорт (скелетоны и записи ревью не трогаются).
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from practice_kit import export as X  # noqa: E402

COURSE = "1. Дизайн и анализ экспериментов"
P1_CASE = "p1-clt-delta-ecom"


def _git(cwd, *args):
    proc = subprocess.run(["git", "-C", str(cwd), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                          capture_output=True, text=True, encoding="utf-8")
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


def _run(args, cwd):
    """`python -X utf8 -m practice_kit <args>` в каталоге `cwd` (cwd — корень клона)."""
    return subprocess.run([sys.executable, "-X", "utf8", "-m", "practice_kit", *args], cwd=cwd, capture_output=True,
                          text=True, encoding="utf-8")


def _clone(source, dest):
    proc = subprocess.run(["git", "clone", "--quiet", "--depth", "1", source.as_uri(), str(dest)],
                          capture_output=True, text=True, encoding="utf-8")
    assert proc.returncode == 0, proc.stderr
    return dest


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _source(cell):
    return cell["source"] if isinstance(cell["source"], str) else "".join(cell["source"])


def _image_mimes(nb):
    return sorted({key for cell in nb["cells"] if cell["cell_type"] == "code" for out in cell.get("outputs") or []
                   for key in (out.get("data") or {}) if key.startswith("image/")})


def _cell(cid, source, outputs=None, kind="code"):
    return {"cell_type": kind, "id": cid, "source": source, "outputs": outputs or []}


@pytest.fixture(scope="module")
def exported(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("env55")
    src = _clone(ROOT, tmp / "src")
    out = tmp / "reader"
    proc = _run(["export", "--out", str(out)], cwd=src)
    manifest = out / "export.json"
    return {"src": src, "out": out, "rc": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr,
            "doc": json.loads(manifest.read_text(encoding="utf-8")) if manifest.is_file() else None}


# ---------------------------------------------------------------- ENV-166: практики без фигур + страж
def test_env166_practice_export_has_no_figures_and_guard(exported):
    assert exported["rc"] == 0, exported["stderr"]
    practices = [i for i in exported["doc"]["items"] if i["kind"] == "practice"]
    assert [i["id"] for i in practices] == [f"П{n}" for n in range(1, 8)]
    # ENV-56b: папки практик — каталожные номера 18…24 (П1 → 18), а не прежние practices/<ПN>/
    assert [re.match(r"practices/(\d+)\. ", i["path"]).group(1) for i in practices] == [str(n) for n in range(18, 25)]
    for item in practices:
        paths = [f["path"] for f in item["files"]]
        assert not any("/figures/" in p for p in paths), paths
        rel = f"{item['path']}/practice.ipynb"
        nb = json.loads((exported["out"] / rel).read_text(encoding="utf-8"))
        assert _image_mimes(nb) == []
        code_cells = [c for c in nb["cells"] if c["cell_type"] == "code"]
        assert code_cells and all(X._plot_imports(_source(c)) == [] for c in code_cells)
        X._practice_media_guard(nb, rel)                                   # чистая сборка — страж молчит
    reader = (exported["out"] / "README.md").read_text(encoding="utf-8")
    line = next(l for l in reader.splitlines() if l.startswith("practices/<NN. название>/"))
    assert "figures/" not in line and "без фигур" in line                   # README читки фигур не обещает
    assert "отдельных фигур у практик нет" in reader                        # и в «как читать» — то же
    assert not [l for l in reader.splitlines() if l.startswith("practices/<ПN>/")], "старые пути практик"


# Путь ноутбука П1 в репозитории читки (ENV-56b: каталожный номер 18, имя папки — имя занятия источника).
P1_WHERE = "practices/18. ЦПТ. Дельта метод. Построение оценок и доверительных интервалов/practice.ipynb"


GUARD_CASES = [
    (_cell("c-img", "x = 1", [{"output_type": "display_data", "data": {"image/png": "iVBORw0KGgo="}, "metadata": {}}]),
     f"{P1_WHERE}:c-img: вывод image/png"),
    (_cell("c-svg", "x = 1", [{"output_type": "execute_result", "data": {"text/plain": "1", "image/svg+xml": "<svg/>"}}]),
     f"{P1_WHERE}:c-svg: вывод image/svg+xml"),
    (_cell("c-mpl", "import matplotlib.pyplot as plt"), f"{P1_WHERE}:c-mpl: импорт matplotlib"),
    (_cell("c-sns", ["from seaborn import sns\n"]), f"{P1_WHERE}:c-sns: импорт seaborn"),
    (_cell("c-go", "import plotly.graph_objects as go"), f"{P1_WHERE}:c-go: импорт plotly"),
    (_cell("c-magic", "%matplotlib inline\nimport numpy as np"), f"{P1_WHERE}:c-magic: магия %matplotlib"),
    (_cell("c-broken", "def broken(:\n    import bokeh"), f"{P1_WHERE}:c-broken: импорт bokeh"),
]


@pytest.mark.parametrize("cell,expected", GUARD_CASES, ids=["image_png", "image_svg", "matplotlib", "seaborn_list",
                                                            "plotly", "magic", "syntax_error_fallback"])
def test_env166_guard_detects_media(cell, expected):
    clean = _cell("c-ok", 'import pandas as pd\ndf = pd.read_csv("data/orders.csv")\ndf.head()')
    with pytest.raises(X.ExportError, match=re.escape(expected)) as info:
        X._practice_media_guard({"cells": [clean, cell]}, P1_WHERE)
    assert "ENV-55" in str(info.value) and "ADR 0045" in str(info.value)


def test_env166_guard_clean_notebook_passes():
    """Таблицы (stream, text/plain), pandas/numpy и слово matplotlib в markdown — не находка."""
    nb = {"cells": [
        _cell("m", "график — import matplotlib в документации pandas", kind="markdown"),
        _cell("c1", "import numpy as np\nimport pandas as pd",
              [{"output_type": "stream", "name": "stdout", "text": "ok\n"}]),
        _cell("c2", 'df = pd.read_csv("data/orders.csv")\ndf.head()',
              [{"output_type": "execute_result", "data": {"text/plain": "   a\n0  1"}}]),
    ]}
    X._practice_media_guard(nb, P1_WHERE)
    assert X._plot_imports("import matplotlibly\nfrom plotting import draw\nimport pandas as pd") == []


INJECT = '''import json, sys
from practice_kit import build as B, export as X
kind, case_id = sys.argv[1], sys.argv[2]
real, done = B.build, {}


def build(case_ref, out=None, reviewer=""):
    summary = real(case_ref, out=out, reviewer=reviewer)
    if case_ref == case_id and not done:
        done["x"] = True
        path = summary["out"] / "practice.ipynb"
        nb = json.loads(path.read_text(encoding="utf-8"))
        cell = next(c for c in nb["cells"] if c["cell_type"] == "code")
        if kind == "image":
            cell["outputs"].append({"output_type": "display_data", "data": {"image/png": "iVBORw0KGgo="}, "metadata": {}})
        else:
            cell["source"] = cell["source"] + "\\nimport matplotlib\\n"
        path.write_text(json.dumps(nb, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
        sys.stderr.write("INJECTED " + kind + " " + case_ref + " " + cell["id"] + "\\n")
    return summary


B.build = build
sys.exit(X.cli_export(sys.argv[3:]))
'''


@pytest.mark.parametrize("kind,expected", [("image", "вывод image/png"), ("import", "импорт matplotlib")],
                         ids=["image_png_output", "matplotlib_import"])
def test_env166_guard_stops_export(kind, expected, exported, tmp_path):
    """Подсаженный в сборку вывод/импорт → export rc 1: путь практики (каталожный, ENV-56b), ячейка, ENV-55;
    репозиторий читки не записан."""
    p1 = next(i for i in exported["doc"]["items"] if i["id"] == "П1")
    assert p1["path"].startswith("practices/18. "), p1["path"]          # не прежний practices/П1/
    out = tmp_path / "reader"
    proc = subprocess.run([sys.executable, "-X", "utf8", "-c", INJECT, kind, P1_CASE, "--out", str(out)],
                          cwd=exported["src"], capture_output=True, text=True, encoding="utf-8")
    assert proc.returncode == 1, proc.stdout + proc.stderr
    injected = next(l for l in proc.stderr.splitlines() if l.startswith("INJECTED "))
    cell_id = injected.split()[-1]
    assert f"{p1['path']}/practice.ipynb:{cell_id}: {expected}" in proc.stderr, proc.stderr
    assert "practices/П1/" not in proc.stderr
    assert "ОШИБКА ЭКСПОРТА" in proc.stderr and "ENV-55" in proc.stderr and "ADR 0045" in proc.stderr
    assert "notebook_sha256 не совпал" not in proc.stderr       # остановил страж, а не запись ревью
    assert proc.stdout == "" and not out.exists()


# ---------------------------------------------------------------- ENV-167: одна строка ИНФО; лекции строгие
def test_env167_export_single_notice(exported):
    assert exported["rc"] == 0, exported["stderr"]
    assert exported["stdout"].startswith("OK ") and "практик 7" in exported["stdout"]
    lines = exported["stderr"].splitlines()
    assert not [line for line in lines if "ПРЕДУПРЕЖДЕНИЕ" in line], lines
    notice = [line for line in lines if "фигур" in line and "практик" in line]
    assert len(notice) == 1, lines
    assert notice[0].startswith("ИНФО ") and "ENV-55" in notice[0] and "ADR 0045" in notice[0]
    proc = _run(["verify", str(exported["out"])], cwd=exported["src"])
    assert proc.returncode == 0 and "практик 7" in proc.stdout, proc.stderr


def test_env167_stale_lecture_figures_still_fail(tmp_path):
    """Расхождение манифеста фигур лекции — по-прежнему ошибка экспорта (лекции трогали только убрав «strict»)."""
    src = _clone(ROOT, tmp_path / "src")
    manifest = src / "figures/l01/manifest.json"
    doc = json.loads(manifest.read_text(encoding="utf-8"))
    doc["notebook_sha256"] = "0" * 64
    manifest.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    _git(src, "commit", "-qam", "stale figures")                 # чистое дерево: экспорт дойдёт до фигур лекции
    out = tmp_path / "reader"
    proc = _run(["export", "--out", str(out)], cwd=src)
    assert proc.returncode == 1 and proc.stdout == "", proc.stdout
    assert "figures/l01/manifest.json: notebook_sha256 не совпадает" in proc.stderr and "фигуры устарели" in proc.stderr
    assert not out.exists()


# ---------------------------------------------------------------- ENV-168: фигуры практик источника не тронуты
def test_env168_source_practice_figures_intact(built_site):
    lessons = X._lessons(ROOT / COURSE)
    assert [f"П{n}" for n in range(1, 8)] == [lid for lid in lessons if not lid[0].isdigit()]
    for n in range(1, 8):
        slug = f"p{n}"
        base = ROOT / "figures" / slug
        manifest = json.loads((base / "manifest.json").read_text(encoding="utf-8"))
        assert manifest["slug"] == slug
        notebook = lessons[f"П{n}"] / "practice.ipynb"
        assert manifest["notebook_sha256"] == _sha(notebook.read_bytes()), f"{slug}: манифест не от ноутбука курса"
        assert isinstance(manifest["figures"], list) and isinstance(manifest["interact"], list)   # у П5 фигур 0
        for fig in manifest["figures"]:
            for side in ("light", "dark"):
                path = base / fig[side]
                assert path.is_file() and _sha(path.read_bytes()) == fig[f"{side}_sha256"], f"{slug}/{fig[side]}"
    assert built_site.proc.returncode == 0, built_site.proc.stderr[-2000:]
    # ENV-68 (ENV-181): число занятий и слайдов — из манифеста сборки (`env/manifest.json`, `lessons[*].slides`),
    # а не литералом: следующее добавление слайда тестов не трогает; расхождение печати с манифестом — красный.
    manifest = json.loads((built_site.out / "env" / "manifest.json").read_text(encoding="utf-8"))
    lessons = manifest["lessons"]
    slides = sum(l["slides"] for l in lessons)
    assert f"env: lessons {len(lessons)}, slides {slides}" in built_site.proc.stdout


# ---------------------------------------------------------------- ENV-169: решение записано
def test_env169_decision_documented():
    adr = list((ROOT / "docs/decisions").glob("0045-*.md"))
    assert [p.name for p in adr] == ["0045-practice-figures-in-export.md"]
    text = adr[0].read_text(encoding="utf-8")
    for needle in ("ENV-55", "ENV-166", "34c", "A2", "Триггер пересмотра", "без фигур"):
        assert needle in text, needle
    readme = (ROOT / "practice-kit/README.md").read_text(encoding="utf-8")
    assert "без фигур" in readme and "ENV-55" in readme and "0045-practice-figures-in-export.md" in readme
    # `_readme(cfg, commit, rows)` (ENV-56b): строки «Состав» — id, имя папки, каталожный путь, вид, часы
    rows = [{"id": "01", "kind": "лекция", "name": "01. t", "path": "lectures/01. t", "hours": 2},
            {"id": "П1", "kind": "практика", "name": "18. t", "path": "practices/18. t", "hours": 1.5}]
    reader = X._readme({"course": "c", "reader_repo": "a/b"}, "0" * 40, rows).decode("utf-8")
    line = next(l for l in reader.splitlines() if l.startswith("practices/<NN. название>/"))
    assert "figures/" not in line and "без фигур" in line
    assert "отдельных фигур у практик нет" in reader                        # «как читать»: фигур у практик нет
    assert "figures/" not in "\n".join(l for l in reader.splitlines() if l.startswith("practices"))
    assert "| П1 | [18. t](<practices/18. t/>) | практика | 1.5 ч |" in reader   # каталожный путь, не <ПN>
