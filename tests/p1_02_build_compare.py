"""P1-02, фаза 1A: помощник регрессии канонической сборки П1 против baseline T0.

Не pytest-тест (имя без `test_`): его запускает тестер T1 с baseline T0 из
`reports-local/p1-02-baseline/` (или из `practice-kit/out/p1-02-baseline/`) — правила F1-I1
`specs/P1-02.md`:

* `numbers.json`, `truth.json`, `data/assignments.csv`, `data/sessions.csv`, `data/orders.csv`,
  `data/plan.json` побайтно равны T0;
* ноутбуки (teacher и student): число ячеек равно; каждая code-ячейка побайтно равна T0
  (`source` и `outputs`, плюс метаданные); отличаться могут только markdown-ячейки, и в каждой
  отличающейся ячейке каждая изменённая строка unified diff содержит хотя бы одно из
  «билет», «0–10», «0-10», «десяти», «критери» (без учёта регистра: строки часто начинаются
  со слова «Билет»);
* манифест: `seed`, все поля `seed_search`, `seed_stability` равны T0; добавлено
  `seed_override = null`; `source`/`sources` — равны T0 для всех файлов, кроме изменённых
  A2/A3 (`text/T.md`, `text/I.md`, `text/SUB.md`, `assessment.md`, `tickets.toml` скелета П1).

Что законно отличается в манифесте и не считается регрессией: `source.commit`/`source.dirty`
(другой коммит/дерево), `review.reviewer` (строка задаётся при сборке), `notebook_sha256`,
`student_sha256` (следствие A3), `seed_override` (новое поле), хеши `sources` изменённых
A2/A3 файлов.

CLI:

    python tests/p1_02_build_compare.py <baseline_dir> <candidate_dir>

rc 0 — проблем нет; rc 1 — список проблем напечатан; rc 2 — каталоги не читаются.
"""
import difflib
import hashlib
import json
import sys
from pathlib import Path

# Ключевые слова из F1-I1 («каждая изменённая строка unified diff»); сравнение без учёта регистра.
KEYWORDS = ("билет", "0–10", "0-10", "десяти", "критери")

# Файлы, которые A2/A3 вправе изменить (суффиксы ключей manifest.sources).
A23_FILES = (
    "practice-kit/skeletons/p1-clt-delta/text/T.md",
    "practice-kit/skeletons/p1-clt-delta/text/I.md",
    "practice-kit/skeletons/p1-clt-delta/text/SUB.md",
    "practice-kit/skeletons/p1-clt-delta/assessment.md",
    "practice-kit/skeletons/p1-clt-delta/tickets.toml",
)

# Файлы, обязанные совпасть с T0 побайтно.
EQUAL_FILES = (
    "numbers.json",
    "data/truth.json",
    "data/assignments.csv",
    "data/sessions.csv",
    "data/orders.csv",
    "data/plan.json",
    "student/data/assignments.csv",
    "student/data/sessions.csv",
    "student/data/orders.csv",
    "student/data/plan.json",
)

# Поля манифеста, обязанные совпасть с T0 (кроме перечисленных как законные отличия).
MANIFEST_EQUAL = (
    "schema", "case", "domain", "skeleton", "dgp", "seed", "seed_search", "seed_stability",
    "tables", "truth_sha256", "numbers_sha256", "scenario", "plausibility", "text", "llm", "env",
)


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _src(cell):
    source = cell.get("source", "")
    return source if isinstance(source, str) else "".join(source)


def changed_lines(old_text, new_text):
    """Строки unified diff (без `+++`/`---`/`@@`), которые изменились: `('-', строка)` / `('+', строка)`."""
    out = []
    for line in difflib.unified_diff(old_text.splitlines(), new_text.splitlines(), lineterm="", n=0):
        if line.startswith(("+++", "---", "@@")):
            continue
        if line.startswith(("-", "+")):
            out.append((line[0], line[1:]))
    return out


def line_allowed(line):
    """Разрешена ли изменённая строка F1-I1: содержит одно из ключевых слов (без учёта регистра)."""
    low = line.lower()
    return any(k.lower() in low for k in KEYWORDS)


def manifest_problems(old, new):
    """Список несоответствий манифестов по правилам F1-I1."""
    problems = []
    for key in MANIFEST_EQUAL:
        if key not in new:
            problems.append(f"manifest: нет поля {key!r}")
        elif old.get(key) != new.get(key):
            problems.append(f"manifest[{key!r}] отличается от T0")
    if new.get("seed_override") is not None or "seed_override" not in new:
        problems.append(f"manifest.seed_override = {new.get('seed_override')!r}: ожидается null")
    if old.get("seed_override") is not None:
        problems.append("manifest T0 неожиданно содержит seed_override")
    old_src, new_src = old.get("sources") or {}, new.get("sources") or {}
    for path in sorted(set(old_src) - set(new_src)):
        problems.append(f"manifest.sources: пропал файл {path}")
    for path in sorted(set(new_src) - set(old_src)):
        if path not in A23_FILES:
            problems.append(f"manifest.sources: новый файл вне A2/A3 — {path}")
    for path in sorted(set(old_src) & set(new_src)):
        if old_src[path] != new_src[path] and path not in A23_FILES:
            problems.append(f"manifest.sources[{path}]: хеш изменился, а файл не из A2/A3")
    return problems


def notebook_problems(label, old, new):
    """Список несоответствий ноутбука по правилам F1-I1(в)."""
    problems = []
    old_cells, new_cells = old.get("cells", []), new.get("cells", [])
    if len(old_cells) != len(new_cells):
        problems.append(f"{label}: ячеек {len(new_cells)}, в T0 {len(old_cells)}")
        return problems
    for i, (a, b) in enumerate(zip(old_cells, new_cells)):
        if a.get("cell_type") != b.get("cell_type"):
            problems.append(f"{label} cell[{i}]: тип {b.get('cell_type')!r} != {a.get('cell_type')!r}")
            continue
        if b.get("cell_type") != "markdown":
            if a != b:
                differing = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
                problems.append(f"{label} cell[{i}] ({b.get('cell_type')}): изменилась — поля {differing}")
            continue
        if a == b:
            continue
        if _src(a) == _src(b):
            differing = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
            problems.append(f"{label} cell[{i}]: markdown с тем же source, но другие поля {differing}")
            continue
        for sign, line in changed_lines(_src(a), _src(b)):
            if not line_allowed(line):
                problems.append(f"{label} cell[{i}]: изменённая строка вне темы шкалы билета: {sign} {line[:120]!r}")
    return problems


def file_problems(baseline_dir, candidate_dir):
    """Список несоответствий обязательных побайтно равных файлов."""
    problems = []
    for rel in EQUAL_FILES:
        a, b = Path(baseline_dir) / rel, Path(candidate_dir) / rel
        if not a.is_file():
            problems.append(f"T0: нет файла {rel}")
            continue
        if not b.is_file():
            problems.append(f"сборка: нет файла {rel}")
            continue
        if _sha(a) != _sha(b):
            problems.append(f"{rel}: sha256 отличается от T0 ({_sha(a)[:12]}… != {_sha(b)[:12]}…)")
    return problems


def compare_builds(baseline_dir, candidate_dir):
    """Все проблемы регрессии канонической сборки против T0; [] — всё по F1-I1."""
    baseline_dir, candidate_dir = Path(baseline_dir), Path(candidate_dir)
    problems = file_problems(baseline_dir, candidate_dir)
    old_mf = json.loads((baseline_dir / "manifest.json").read_text(encoding="utf-8"))
    new_mf = json.loads((candidate_dir / "manifest.json").read_text(encoding="utf-8"))
    problems += manifest_problems(old_mf, new_mf)
    for rel in ("practice.ipynb", "student/practice.ipynb"):
        old_nb = json.loads((baseline_dir / rel).read_text(encoding="utf-8"))
        new_nb = json.loads((candidate_dir / rel).read_text(encoding="utf-8"))
        problems += notebook_problems(rel, old_nb, new_nb)
    return problems


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) != 2:
        print(__doc__.split("CLI:")[-1].strip())
        return 2
    baseline_dir, candidate_dir = Path(argv[0]), Path(argv[1])
    if not (baseline_dir / "manifest.json").is_file() or not (candidate_dir / "manifest.json").is_file():
        print("нужны каталоги сборки с manifest.json: baseline и candidate")
        return 2
    problems = compare_builds(baseline_dir, candidate_dir)
    if problems:
        print(f"FAIL: {len(problems)} проблем(ы) F1-I1")
        for p in problems:
            print(" -", p)
        return 1
    print(f"OK: каноническая сборка {candidate_dir} согласуется с T0 {baseline_dir} по F1-I1")
    return 0


if __name__ == "__main__":
    sys.exit(main())
