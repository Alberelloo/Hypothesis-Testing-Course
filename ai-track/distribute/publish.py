"""Публикация шаблона репозитория студента в bare-репозиторий (specs/AI-14.md).

`python ai-track/distribute/publish.py --out BARE`: содержимое `ai-track/template/**` + `EXTRA_TEMPLATE_FILES` →
новый коммит поверх прежних (история сохраняется); без изменений коммит не создаётся.
Коды: 0 — ок; 2 — ошибка входа (в т. ч. `--out` внутри репозитория курса).
"""
import argparse
import shutil
import sys
import tempfile
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from distribute import transport as tr  # noqa: E402

TEMPLATE_DIR = tr.AI / "template"
# Файлы вне `template/`: пути относительно `ai-track/` (кладутся в корень репозитория по тому же пути).
EXTRA_TEMPLATE_FILES: tuple = ()
# AI-32: файлы из `ai-track/` под другим путём в шаблоне (путь в шаблоне -> путь относительно `ai-track/`);
# кладутся всегда, когда `extras` не задан явно. Отдельно от EXTRA_TEMPLATE_FILES: тест AI-14 фиксирует его пустым.
ROOT_TEMPLATE_FILES = {"WORKFLOW.md": "student/WORKFLOW.md"}
EXTRA_ROOT = tr.AI
COMMITTER = ("course-template", "template@invalid")


def _template_files(template_dir, extras, extra_root):
    files = {p.relative_to(template_dir).as_posix(): p
             for p in sorted(Path(template_dir).rglob("*")) if p.is_file() and "__pycache__" not in p.parts}
    for rel in extras:
        files[Path(rel).as_posix()] = Path(extra_root) / rel
    return files


def _with_root_files(files, use):
    if use:
        for dst, src in ROOT_TEMPLATE_FILES.items():
            files[dst] = EXTRA_ROOT / src
    return files


def publish(out_bare, template_dir=None, extras=None, extra_root=None) -> tuple:
    """Обновляет bare `out_bare`; возвращает `(sha, changed)`."""
    template_dir = Path(template_dir or TEMPLATE_DIR)
    files = _template_files(template_dir, EXTRA_TEMPLATE_FILES if extras is None else extras,
                            extra_root or EXTRA_ROOT)
    _with_root_files(files, extras is None)
    out_bare = Path(out_bare)
    if not out_bare.exists():
        out_bare.parent.mkdir(parents=True, exist_ok=True)
        tr.git("init", "-q", "--bare", out_bare)
    with tempfile.TemporaryDirectory(prefix="publish-") as tmp:
        work = Path(tmp) / "work"
        tr.git("clone", "-q", out_bare, work)
        for child in work.iterdir():
            if child.name != ".git":
                shutil.rmtree(child) if child.is_dir() else child.unlink()
        for rel, src in files.items():
            dst = work / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
        tr.git("add", "-A", cwd=work)
        has_head = tr.git("rev-parse", "--verify", "-q", "HEAD", cwd=work, check=False) == "0"
        if has_head and not tr.git("status", "--porcelain", cwd=work):
            return tr.main_sha(out_bare), False
        tr.git("commit", "-q", "-m", "template", cwd=work, env=tr.identity_env(*COMMITTER))
        tr.git("push", "-q", "origin", f"HEAD:refs/heads/{tr.MAIN}", cwd=work)
    return tr.main_sha(out_bare), True


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Публикация шаблона репозитория студента (AI-14)")
    ap.add_argument("--out", required=True, metavar="BARE", help="bare-репозиторий шаблона вне репозитория курса")
    args = ap.parse_args(argv)
    try:
        tr.check_outside(args.out)
        sha, changed = publish(args.out)
    except (tr.InsideRepoError, tr.GitError, OSError) as exc:
        print(f"ошибка: {exc}", file=sys.stderr)
        return 2
    print(f"template: {'new commit' if changed else 'unchanged'} {sha}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
