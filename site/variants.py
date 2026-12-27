"""Вариант студента: HMAC-старты seed, билет, сборка и раскладка ``solutions/``.

Формулы — P1-02 §2.5.1 дословно:

* ``s0 = 1_000_000 + uint64_be(HMAC_SHA256(secret, "seed|p1|<ref>|<attempt>")[0:8])
  mod (2^31 − 1_000_000)``;
* ``билет = "p1-%02d" % (uint64_be(HMAC_SHA256(secret, "ticket|p1|<ref>|<attempt>")[0:8]) mod 30 + 1)``.

Практика в HMAC-строках — латиницей (``PRACTICE_KEYS``). Принятый seed
фиксируется реестром и не переприсваивается (P-Inv 1, 14).
"""
from __future__ import annotations

import hashlib
import hmac
import json
import shutil
import subprocess
import sys
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

PRACTICE_KEYS = {"П1": "p1"}
PRACTICE_KEY = "p1"
RESERVED_SEED = 5100
SEED_BASE = 1_000_000
SEED_MOD = 2**31 - SEED_BASE

STUDENT_DATA_FILES = ("assignments.csv", "sessions.csv", "orders.csv", "plan.json")
# Что НЕ попадает в solutions/<variant>/ (practice-level файлы кита).
SOLUTION_EXCLUDE = frozenset({"student", "tickets.toml", "tickets.md", "assessment.md"})
SOLUTION_RENAME = {
    "practice.ipynb": "teacher-solution.ipynb",
    "manifest.json": "build-info.json",
}

SOURCE_ROOT = Path(__file__).resolve().parents[1]


class VariantError(Exception):
    """Человеческая ошибка вариантной части (неверный variant_id, битый manifest)."""


class SolutionExistsError(VariantError):
    """``solutions/<variant>/`` уже существует — перезапись запрещена (P-Inv 1)."""


@dataclass(frozen=True)
class BuildResult:
    ok: bool
    manifest: dict | None = None
    reason: str | None = None


@dataclass
class VariantResult:
    seed: int | None = None
    reason: str | None = None
    starts_tried: int = 0
    builds_run: int = 0
    manifest: dict | None = None
    out_dir: Path | None = None
    log: list[str] = field(default_factory=list)


def _one_line(value: object) -> str:
    text = " ".join(str(value or "").split())
    return text[:500]


def _uint64_be(secret: str, message: str) -> int:
    digest = hmac.new(
        secret.encode("utf-8"), message.encode("utf-8"), hashlib.sha256
    ).digest()
    return int.from_bytes(digest[:8], "big")


def seed_start(secret: str, student_ref: str, attempt: int = 1) -> int:
    """Старт поиска seed для ``(student_ref, попытка)`` (не принятый seed)."""
    value = _uint64_be(secret, f"seed|{PRACTICE_KEY}|{student_ref}|{attempt}")
    return SEED_BASE + value % SEED_MOD


def ticket_for(
    secret: str,
    student_ref: str,
    attempt: int = 1,
    n_tickets: int = 30,
    *,
    retry: int = 0,
) -> str:
    """Билет ``p1-NN``: независимая от seed HMAC-строка (P-Inv 11).

    ``retry > 0`` — детерминированный перебор для новой попытки:
    ``"ticket|p1|<ref>|<attempt>|<retry>"`` (T4.6, D8). При ``retry == 0``
    строка HMAC прежняя побайтно.
    """
    if not isinstance(n_tickets, int) or n_tickets < 1:
        raise ValueError("n_tickets должен быть ≥ 1")
    message = f"ticket|{PRACTICE_KEY}|{student_ref}|{attempt}"
    if retry:
        message += f"|{retry}"
    index = _uint64_be(secret, message) % n_tickets
    return f"p1-{index + 1:02d}"


def variant_seed(variant: str) -> int:
    """``p1-<seed>`` → seed (для реестра); иное → VariantError."""
    text = (variant or "").strip()
    prefix = f"{PRACTICE_KEY}-"
    if not text.startswith(prefix) or not text[len(prefix):].isdigit():
        raise VariantError(
            f"вариант в реестре «{variant}» не в формате {prefix}<seed>"
        )
    return int(text[len(prefix):])


def run_build(
    case_id: str, start: int, out_dir: str | Path, reviewer: str
) -> BuildResult:
    """``python -m practice_kit build <case> --seed <start> --out <out_dir>`` (subprocess).

    cwd — корень Source (там импортируемый ``practice_kit``). Ошибки — строка
    причины, без исключений наружу.
    """
    out_dir = Path(out_dir)
    command = [
        sys.executable,
        "-X",
        "utf8",
        "-m",
        "practice_kit",
        "build",
        str(case_id),
        "--seed",
        str(int(start)),
        "--out",
        str(out_dir),
        "--reviewer",
        str(reviewer),
    ]
    try:
        proc = subprocess.run(
            command,
            cwd=str(SOURCE_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except OSError as exc:
        return BuildResult(False, None, _one_line(f"не удалось запустить сборку: {exc}"))

    if proc.returncode != 0:
        lines = [line.strip() for line in (proc.stderr or "").splitlines() if line.strip()]
        if not lines:
            stdout_lines = [line.strip() for line in (proc.stdout or "").splitlines() if line.strip()]
            lines = stdout_lines[-1:]
        reason = lines[-1] if lines else ""
        reason = _one_line(reason)
        if reason.startswith("ОШИБКА СБОРКИ:"):
            reason = reason[len("ОШИБКА СБОРКИ:"):].strip()
        if not reason:
            reason = f"сборка завершилась с кодом {proc.returncode}"
        return BuildResult(False, None, reason)

    manifest_path = out_dir / "manifest.json"
    if not manifest_path.is_file():
        return BuildResult(False, None, "сборка не создала manifest.json")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return BuildResult(False, None, _one_line(f"не удалось прочитать manifest.json: {exc}"))
    if not isinstance(manifest, dict):
        return BuildResult(False, None, "manifest.json не является объектом")
    return BuildResult(True, manifest, None)


def ensure_variant(
    *,
    secret: str,
    student_ref: str,
    attempt: int,
    max_start_tries: int,
    used_seeds: set[int],
    case_id: str,
    work_dir: str | Path,
    reviewer: str,
    builder=run_build,
) -> VariantResult:
    """Цикл §2.5.1: перебрать старты ``s0 … s0+max_start_tries−1``.

    ``builder(case_id, start, out_dir, reviewer) -> BuildResult`` инъектируется
    (для быстрых тестов — фейковый). ``starts_tried`` — сколько стартов
    просмотрено (включая пропущенные занятые), ``builds_run`` — сколько
    раз вызван сборщик. Принятый (не занятый) ``manifest["seed"]`` сразу
    добавляется в ``used_seeds``.
    """
    work_dir = Path(work_dir)
    result = VariantResult()
    start0 = seed_start(secret, student_ref, attempt)
    last_reason = ""

    for i in range(max(0, int(max_start_tries))):
        result.starts_tried = i + 1
        start = start0 + i
        if start in used_seeds:
            msg = f"start {start}: seed уже занят"
            result.log.append(msg)
            last_reason = "старт уже занят"
            continue

        out_dir = work_dir / f"start-{start}"
        result.builds_run += 1
        try:
            built = builder(case_id, start, out_dir, reviewer)
        except Exception as exc:  # noqa: BLE001 — сборщик не должен ронять generate
            built = BuildResult(False, None, _one_line(str(exc)) or exc.__class__.__name__)

        if not built or not built.ok:
            reason = _one_line(getattr(built, "reason", "") or "") or "сборка не удалась"
            last_reason = reason
            result.log.append(f"start {start}: {reason}")
            continue

        manifest = built.manifest if isinstance(built.manifest, dict) else {}
        accepted = manifest.get("seed")
        if isinstance(accepted, bool) or not isinstance(accepted, int):
            last_reason = "в manifest.json нет целого seed"
            result.log.append(f"start {start}: {last_reason}")
            continue
        if accepted in used_seeds:
            last_reason = f"seed {accepted} уже занят"
            result.log.append(f"start {start}: {last_reason}")
            continue

        used_seeds.add(accepted)
        result.seed = accepted
        result.manifest = manifest
        result.out_dir = out_dir
        return result

    if result.starts_tried == 0:
        result.reason = "поиск seed не выполнен (max_start_tries = 0)"
    elif last_reason:
        result.reason = f"ни один из {result.starts_tried} стартов не принят: {last_reason}"
    else:
        result.reason = f"ни один из {result.starts_tried} стартов не принят"
    return result


def seeds_from_registry(rows: Iterable[dict]) -> set[int]:
    """Seed из колонки «вариант» всех строк реестра (реестр — источник правды, R2)."""
    seeds: set[int] = set()
    for row in rows:
        value = (row.get("вариант") or "").strip()
        if value:
            seeds.add(variant_seed(value))
    return seeds


def collect_used_seeds(
    solutions_root: str | Path, rows: Iterable[dict] | None = None
) -> set[int]:
    """``{RESERVED_SEED} ∪ seed из solutions/*/build-info.json ∪ seed из «вариант» реестра``.

    Реестр — источник правды (уточнение R2 2026-12-27): без него пересборка
    без ``build-info.json`` оставляла бы seed «свободным» и нарушала P-Inv 1.
    """
    used: set[int] = {RESERVED_SEED}
    if rows is not None:
        used |= seeds_from_registry(rows)
    root = Path(solutions_root)
    if not root.is_dir():
        return used
    for item in sorted(root.iterdir()):
        if not item.is_dir():
            continue
        info = item / "build-info.json"
        if not info.is_file():
            continue
        try:
            manifest = json.loads(info.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise VariantError(
                f"не удалось прочитать solutions/{item.name}/build-info.json: {exc}"
            ) from None
        seed = manifest.get("seed") if isinstance(manifest, dict) else None
        if isinstance(seed, bool) or not isinstance(seed, int):
            raise VariantError(
                f"в solutions/{item.name}/build-info.json нет целого seed"
            )
        used.add(seed)
    return used


def install_solution(
    build_dir: str | Path,
    solutions_root: str | Path,
    variant: str,
    *,
    overwrite: bool = False,
) -> Path:
    """Разложить комплект сборки в ``solutions/<variant>/`` (§2.4).

    Копируется всё, кроме ``student/``, ``tickets.toml``, ``tickets.md``,
    ``assessment.md``; ``practice.ipynb`` → ``teacher-solution.ipynb``,
    ``manifest.json`` → ``build-info.json``.

    Существующий ``solutions/<variant>/`` НЕ перезаписывается (P-Inv 1,
    уточнение R2 §2.5.1): ``SolutionExistsError``. ``overwrite=True`` —
    только в ветке пересборки той же строки реестра (вариант уже записан
    за этой строкой, ``seed`` совпадает).
    """
    build = Path(build_dir)
    dest = Path(solutions_root) / variant
    if dest.exists() and not overwrite:
        raise SolutionExistsError(f"solutions/{variant} уже существует")
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True, exist_ok=True)
    for entry in sorted(build.iterdir()):
        if entry.name in SOLUTION_EXCLUDE:
            continue
        target = dest / SOLUTION_RENAME.get(entry.name, entry.name)
        if entry.is_dir():
            shutil.copytree(entry, target)
        elif entry.is_file():
            shutil.copyfile(entry, target)
    return dest


def install_student(build_dir: str | Path, student_dir: str | Path) -> None:
    """Положить ``students/<ФИО>/`` из ``student/`` сборки: ноутбук + 4 файла data."""
    src = Path(build_dir) / "student"
    dst = Path(student_dir)
    (dst / "data").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src / "practice.ipynb", dst / "practice.ipynb")
    for name in STUDENT_DATA_FILES:
        shutil.copyfile(src / "data" / name, dst / "data" / name)


def install_student_from_solution(
    solution_dir: str | Path, student_dir: str | Path, notebook_source: str | Path | None
) -> bool:
    """Восстановить ``students/<ФИО>/`` по ``solutions/<variant>/`` без сборки.

    data/{4} берутся из ``solution_dir/data``; ноутбук — из ``notebook_source``
    (канонический student-ноутбук побайтно один для всех seed, F2-I6).
    Возвращает ``False``, если ноутбука нет ни в папке студента, ни в источнике.
    """
    src = Path(solution_dir) / "data"
    dst = Path(student_dir)
    (dst / "data").mkdir(parents=True, exist_ok=True)
    for name in STUDENT_DATA_FILES:
        shutil.copyfile(src / name, dst / "data" / name)
    notebook = dst / "practice.ipynb"
    if notebook.is_file():
        return True
    if notebook_source is not None and Path(notebook_source).is_file():
        shutil.copyfile(Path(notebook_source), notebook)
        return True
    return False
