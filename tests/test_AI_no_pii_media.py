"""AI-04: INV-9 — в репозитории нет аудио, записей и черновиков ПДн (specs/AI-04.md, AI04-INV-6).

Предикат `media_errors(paths)` — чистая функция от списка относительных путей (пустой список = норма).
"""
from __future__ import annotations

import subprocess
from pathlib import Path, PurePosixPath

REPO = Path(__file__).resolve().parents[1]
AUDIO_EXT = {".wav", ".mp3", ".m4a", ".ogg", ".webm"}   # INV-9, спека AI-04
FORBIDDEN_DIR = "recordings"
FORBIDDEN_PREFIX = "agent_transcript"
FORBIDDEN_NAMES = {"summary.draft.json", "final.json"}


def media_errors(paths) -> list[str]:
    """По одной ошибке на каждый нарушающий путь."""
    errors = []
    for p in paths:
        parts = PurePosixPath(p).parts
        name = parts[-1].lower() if parts else ""
        if PurePosixPath(name).suffix in AUDIO_EXT:
            errors.append(f"аудио-файл: {p}")
        elif any(c.lower() == FORBIDDEN_DIR for c in parts):
            errors.append(f"компонент пути recordings: {p}")
        elif name.startswith(FORBIDDEN_PREFIX):
            errors.append(f"расшифровка агента: {p}")
        elif name in FORBIDDEN_NAMES:
            errors.append(f"запрещённое имя файла: {p}")
    return errors


def _worktree_files() -> list[str]:
    def ls(*a):
        out = subprocess.run(["git", "-c", "core.quotepath=off", *a], cwd=REPO, capture_output=True, check=True).stdout
        return {n.decode("utf-8") for n in out.split(b"\0") if n}
    names = ls("ls-files", "-z") | ls("ls-files", "-z", "--others", "--exclude-standard")
    return sorted(n for n in names if (REPO / n).is_file())


def test_inv_9_no_media_in_worktree():
    """AI04-INV-6: рабочее дерево чистое от аудио, recordings/, agent_transcript*, summary.draft.json, final.json."""
    files = _worktree_files()
    assert files, "список файлов рабочего дерева пуст"
    errs = media_errors(files)
    assert not errs, "\n".join(errs)


def test_inv_9_negative_paths():
    bad = ["x/recordings/a.txt", "a/B.WAV", "agent_transcript.md", "p4/summary.draft.json"]
    errs = media_errors(bad)
    assert len(errs) == 4, errs
    for ext in AUDIO_EXT:
        assert media_errors([f"a/clip{ext.upper()}"]), ext
    assert media_errors(["final.json"]) and media_errors(["d/agent_transcript_2.txt"])


def test_inv_9_positive_control():
    ok = ["1. Дизайн и анализ экспериментов/П4. x/data/hotdeals_ab.csv", "ai-track/config/pre_pilot.toml",
          "docs/final_report.md", "assets/figure.png", "tests/test_AI_no_pii_media.py", "notes/record.txt"]
    assert media_errors(ok) == []
