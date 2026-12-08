"""AI-36: пакет апробации (чек-лист заказчику, инструкции, формы замеров). Инварианты AI36-INV-1…5."""
import csv
import io
import re
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "ai-track" / "approbation"
CFG = ROOT / "ai-track" / "config" / "pre_pilot.toml"
SECRET_RES = [r"(?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{8,}", r"sk-ant-", r"AIza", r"ghp_", r"github_pat_",
              r"(?<![A-Za-z0-9])xox[abprs]-"]
INSTRUCTIONS = ["p2.md", "p1-p3.md", "p1-p4.md", "p1-p5.md", "p4.md"]
TERMS = ("до апробации", "внешняя проверка после финализации")
COLS = ["ID", "Что сделать заказчику", "Источник", "Что открывает", "Ручной путь, пока не сделано", "Срок", "Статус"]


def _markers(cfg_text=None):
    text = cfg_text if cfg_text is not None else CFG.read_text(encoding="utf-8")
    return dict(re.findall(r"# PPA-(\d\d): предпилотное допущение — (.+)", text))


def _piloted(markers):
    return {n: m.strip() for n, m in markers.items() if "не проверяется пилотом" not in m}


def _check_forms(forms_dir, markers):
    exp = _piloted(markers)
    have = {p.stem[4:]: p for p in Path(forms_dir).glob("ppa-*.csv")}
    assert set(have) == set(exp), (sorted(set(have) ^ set(exp)))
    for n, p in have.items():
        lines = p.read_text(encoding="utf-8").splitlines()
        assert lines[0] == f"# PPA-{n}: {exp[n]}", p.name
        assert "что проверит пилот" not in lines[0]
        rows = list(csv.reader(io.StringIO("\n".join(lines[1:]))))
        assert rows and len(rows[0]) >= 2, p.name
        assert len(rows) == 1, f"{p.name}: в шаблоне не должно быть данных"


def _table(path, header_first, need=None):
    rows, on = [], False
    for ln in path.read_text(encoding="utf-8").splitlines():
        if ln.startswith("|"):
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if not on and cells[0] == header_first and (need is None or need in cells):
                on, hdr = True, cells
                continue
            if on and not set(ln) <= set("|- "):
                rows.append(dict(zip(hdr, cells)))
        elif on:
            break
    return rows


# ---------------------------------------------------------------- AI36-INV-1
def test_inv1_forms_match_markers():
    _check_forms(PKG / "forms", _markers())
    assert len(_piloted(_markers())) >= 17


def test_inv1_selfcheck_missing_form(tmp_path):
    d = tmp_path / "forms"
    shutil.copytree(PKG / "forms", d)
    (d / "ppa-13.csv").unlink()
    with pytest.raises(AssertionError):
        _check_forms(d, _markers())


# ---------------------------------------------------------------- AI36-INV-2
def test_inv2_checklist_table():
    rows = _table(PKG / "customer-checklist.md", "ID")
    ids = [r["ID"] for r in rows]
    assert len(ids) == len(set(ids))
    assert all(re.fullmatch(r"EXT-\d\d", i) for i in ids)
    assert {f"EXT-{k:02d}" for k in range(1, 16)} <= set(ids)
    for r in rows:
        for c in COLS:
            assert r.get(c), (r["ID"], c)
        assert r["Срок"] in TERMS, r["ID"]


# ---------------------------------------------------------------- AI36-INV-3
def test_inv3_links_resolve():
    for md in sorted(PKG.glob("*.md")):
        for target in re.findall(r"\]\(([^)]+)\)", md.read_text(encoding="utf-8")):
            if re.match(r"^[a-z]+:", target) or target.startswith("#"):
                continue
            path = target.split("#")[0]
            assert (md.parent / path).exists(), (md.name, target)
            assert "docs/design" not in target and "docs/decisions" not in target, (md.name, target)


# ---------------------------------------------------------------- AI36-INV-4
def _mentions(root):
    pats = ["ai-track/**/*.md", "ai-track/**/*.py", "specs/AI-*.md"]
    out = set()
    for pat in pats:
        for p in root.glob(pat):
            rel = p.relative_to(root).as_posix()
            if rel == "specs/AI-36.md" or rel.startswith("ai-track/approbation/") or "__pycache__" in rel:
                continue
            if "AI-36" in p.read_text(encoding="utf-8"):
                out.add(rel)
    return out


def _listed():
    rows = _table(PKG / "README.md", "Файл", "EXT-ID")
    return {r["Файл"].strip("`") for r in rows}, rows


def test_inv4_sources_table():
    listed, rows = _listed()
    assert _mentions(ROOT) <= listed, sorted(_mentions(ROOT) - listed)
    checklist = (PKG / "customer-checklist.md").read_text(encoding="utf-8")
    for r in rows:
        for e in re.findall(r"EXT-\d\d", r["EXT-ID"]):
            assert f"| {e} |" in checklist, e
        assert re.findall(r"EXT-\d\d", r["EXT-ID"]), r


def test_inv4_selfcheck_stray_mention(tmp_path):
    (tmp_path / "specs").mkdir()
    (tmp_path / "specs" / "AI-99.md").write_text("см. чек-лист AI-36", encoding="utf-8")
    listed, _ = _listed()
    assert _mentions(tmp_path) - listed


# ---------------------------------------------------------------- AI36-INV-5
def test_inv5_content():
    for p in sorted(PKG.rglob("*")):
        if not p.is_file():
            continue
        t = p.read_text(encoding="utf-8")
        for rx in SECRET_RES:
            assert not re.search(rx, t), (p.name, rx)
        assert not re.search(r"\$\s?\d", t), p.name
        assert "блокер" not in t.lower(), p.name
        assert "нужен пилот" not in t.lower(), p.name
    for name in INSTRUCTIONS:
        assert "## Что фиксировать" in (PKG / name).read_text(encoding="utf-8"), name
