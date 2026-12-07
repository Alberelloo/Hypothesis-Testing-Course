"""Свидетели AI-04b (DL-22): ревизия детекторов test_B13h (граница диапазона) и test_Q05 (локальные модули ai-track/)."""
import subprocess
from pathlib import Path

import pytest

import test_B13h as b13h
import test_Q05 as q05

ROOT = Path(__file__).resolve().parents[1]
B13H_LAST = "7d222b8"


def _run(cwd, *args):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=cwd,
                          capture_output=True, text=True, check=True).stdout


def _repo(tmp_path, n_files, with_b13h=True):
    _run(tmp_path, "init", "-q")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "keep.py").write_text("x = 0\n")
    _run(tmp_path, "add", "-A")
    _run(tmp_path, "commit", "-qm", "base")
    base = _run(tmp_path, "rev-parse", "HEAD").strip()
    for i in range(n_files):
        (tmp_path / "tests" / f"t{i}.py").write_text(f"x = {i}\n")
    _run(tmp_path, "add", "-A")
    _run(tmp_path, "commit", "-qm", "B13h: файлы" if with_b13h else "other: файлы")
    (tmp_path / "tests" / "later.py").write_text("y = 1\n")  # позже B13h — в диапазон не входит
    _run(tmp_path, "add", "-A")
    _run(tmp_path, "commit", "-qm", "AI-99: позже")
    return base


def test_witness_inv5_verdict_on_b13h_range_unchanged():
    base = b13h._b13h_base()
    assert b13h._last_b13h_commit().startswith(B13H_LAST)
    names = b13h._diff_names(base, "tests/")
    assert len(names) <= 6, names
    expected = _run(ROOT, "diff", "--name-only", f"{base}..{B13H_LAST}", "--", "tests/").split()
    assert names == expected


def test_witness_seven_files_exceed_limit(tmp_path):
    base = _repo(tmp_path, 7)
    names = b13h._diff_names(base, "tests/", root=tmp_path)
    assert len(names) == 7 and "tests/later.py" not in names
    assert len(names) > 6


def test_witness_six_files_ok_later_commit_ignored(tmp_path):
    base = _repo(tmp_path, 6)
    assert len(b13h._diff_names(base, "tests/", root=tmp_path)) == 6


def test_witness_no_b13h_commits_explicit_failure(tmp_path):
    base = _repo(tmp_path, 3, with_b13h=False)
    with pytest.raises(pytest.fail.Exception, match="нет коммитов «B13h:»"):
        b13h._diff_names(base, "tests/", root=tmp_path)


def test_witness_q05_real_third_party_import_is_missing(monkeypatch):
    monkeypatch.setattr(q05, "corpus_imports", lambda: {"nonexistent_pkg_xyz": {"x.py"}})
    missing = q05.missing_distributions("numpy==1.0\n")
    assert "nonexistent_pkg_xyz" in missing


def test_witness_q05_ai_track_names(monkeypatch, tmp_path):
    (tmp_path / "ai-track" / "pkg_with_init").mkdir(parents=True)
    (tmp_path / "ai-track" / "pkg_with_init" / "__init__.py").write_text("")
    (tmp_path / "ai-track" / "no_init_dir").mkdir()
    (tmp_path / "ai-track" / "no_init_dir" / "m.py").write_text("")
    (tmp_path / "ai-track" / "top_mod.py").write_text("")
    (tmp_path / "ai-track" / "pkg_with_init" / "nested_only.py").write_text("")
    monkeypatch.setattr(q05, "ROOT", tmp_path)
    mods = q05.ai_track_local_modules()
    assert {"pkg_with_init", "top_mod"} <= mods
    assert "no_init_dir" not in mods and "nested_only" not in mods
    monkeypatch.setattr(q05, "corpus_imports", lambda: {"no_init_dir": {"a"}, "pkg_with_init": {"b"}})
    missing = q05.missing_distributions("numpy==1.0\n")
    assert "no_init_dir" in missing and "pkg_with_init" not in missing
