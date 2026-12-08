"""Реестр, ключи и данные вариантов П5 из движка (specs/AI-24.md, AI-24b).

Запуск у преподавателя (выход — вне репозитория курса):

    python ai-track/variants/p5/build.py --out DIR --n-accepted N [--max-candidates M] [--entropy INT]
                                         [--allow-dirty]

Зёрна кандидатов и `variant_id` выводятся из `entropy` (`SeedSequence(entropy).spawn(2)`); `entropy` не печатается
и не пишется. `variant_id` — не функция зерна: без `entropy` по id зерно не восстановить.
Варианты различаются реализацией случайности, не параметрами (DL-09): коридор параметров — точка.
"""
import argparse
import csv
import hashlib
import io
import secrets
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
AI_TRACK = HERE.parents[1]
if str(AI_TRACK) not in sys.path:
    sys.path.insert(0, str(AI_TRACK))

from engine.core import build_variant  # noqa: E402
from engine.io import canonical_json, write_tables  # noqa: E402
from engine.packs.ecom import PACK  # noqa: E402
from variants.p5.make_key import TASK_ID, generator_name, make_key, mc_violation  # noqa: E402

SCENARIO = "p5_clusters"
REGISTRY_COLUMNS = ("variant_id", "task_id", "generator", "generator_commit", "seed", "params_sha256", "status",
                    "reason")
ID_BITS = 48
CANDIDATES_PER_ACCEPTED = 20
EXIT_REFUSED = 2


class BuildRefused(Exception):
    """Отказ CLI (код 2)."""


def _git(*args):
    return subprocess.run(["git", "-C", str(HERE), *args], check=True, capture_output=True,
                          text=True).stdout.strip()


def repo_root() -> Path:
    return Path(_git("rev-parse", "--show-toplevel")).resolve()


def git_head() -> str:
    return _git("rev-parse", "HEAD")


def candidate_seeds(entropy, max_candidates):
    """Поток 0: `generate_state(M, uint64) >> 1` → зёрна в [0; 2**63), дубликаты пропускаются (порядок сохранён)."""
    seq_seeds, _ = np.random.SeedSequence(entropy).spawn(2)
    raw = seq_seeds.generate_state(max_candidates, np.uint64) >> np.uint64(1)
    out, seen = [], set()
    for x in raw:
        s = int(x)
        if s not in seen:
            seen.add(s)
            out.append(s)
    return out


def _id_rng(entropy):
    _, seq_ids = np.random.SeedSequence(entropy).spawn(2)
    return np.random.default_rng(seq_ids)


def _reason(variant):
    for c in variant.checks:
        if not c.passed:
            observed = "None" if c.observed is None else repr(float(c.observed))
            return f"{c.name}: observed={observed}"
    return ""


def make_variants(entropy, n_accepted, max_candidates, overrides=None, strict=True):
    """Кандидаты по порядку до `n_accepted` принятых или `max_candidates` кандидатов.

    → (rows — строки реестра на каждого кандидата, accepted — [(variant_id, Variant)] принятых).
    """
    commit = git_head()
    gen = generator_name()
    id_rng = _id_rng(entropy)
    used_ids = set()
    rows, accepted = [], []
    for seed in candidate_seeds(entropy, max_candidates):
        if len(accepted) >= n_accepted:
            break
        while True:
            variant_id = f"v-{int(id_rng.integers(0, 2 ** ID_BITS)):012x}"
            if variant_id not in used_ids:
                used_ids.add(variant_id)
                break
        v = build_variant(PACK, SCENARIO, seed, overrides, strict=strict)
        ok, reason = v.accepted, _reason(v)
        if ok:
            bad = mc_violation(v.truth)   # MC-доли без нормального приближения — отбраковка (specs/AI-24c.md, B)
            if bad is not None:
                ok, reason = False, f"mc_normal_approx: {bad}"
        rows.append({"variant_id": variant_id, "task_id": TASK_ID, "generator": gen, "generator_commit": commit,
                     "seed": str(seed), "params_sha256": v.params_sha256,
                     "status": "accepted" if ok else "rejected", "reason": reason})
        if ok:
            accepted.append((variant_id, v))
    return rows, accepted


def registry_csv(rows) -> str:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=REGISTRY_COLUMNS, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()


def write_variant_data(variant, data_dir: Path):
    """CSV таблиц студента и `manifest.json` (`[{path, sha256, rows}]` для `task.json.data`)."""
    paths = write_tables(variant.tables, data_dir)
    manifest = []
    for name in sorted(paths):
        path = paths[name]
        manifest.append({"path": f"data/{path.name}", "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                         "rows": int(len(variant.tables[name]))})
    (data_dir / "manifest.json").write_text(canonical_json(manifest), encoding="utf-8")


def write_outputs(out: Path, rows, accepted, commit):
    out.mkdir(parents=True, exist_ok=True)
    (out / "registry.csv").write_text(registry_csv(rows), encoding="utf-8", newline="")
    keys_dir = out / "keys" / TASK_ID
    for variant_id, v in accepted:
        keys_dir.mkdir(parents=True, exist_ok=True)
        (keys_dir / f"{variant_id}.json").write_text(canonical_json(make_key(v, variant_id, commit)),
                                                    encoding="utf-8")
        write_variant_data(v, out / "data" / variant_id)


def _check_out(out: Path):
    root = repo_root()
    if out.resolve().is_relative_to(root):
        raise BuildRefused(f"--out внутри репозитория ({root}): ключи и данные вариантов — не в репозиторий курса")


def _check_clean():
    dirty = _git("status", "--porcelain", "--", str(AI_TRACK / "engine"), str(AI_TRACK / "variants"))
    if dirty:
        raise BuildRefused("незакоммиченные изменения в ai-track/engine или ai-track/variants — generator.commit "
                           "не опишет код варианта; закоммитьте или запустите с --allow-dirty")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Реестр, ключи и данные вариантов П5 из движка (AI-24)")
    ap.add_argument("--out", required=True, help="каталог выхода вне репозитория курса")
    ap.add_argument("--n-accepted", type=int, required=True, help="сколько принятых вариантов нужно")
    ap.add_argument("--max-candidates", type=int, default=None, help="предел кандидатов (по умолчанию 20·N)")
    ap.add_argument("--entropy", type=int, default=None, help="энтропия зёрен (по умолчанию secrets.randbits(128))")
    ap.add_argument("--allow-dirty", action="store_true", help="разрешить незакоммиченный код движка/вариантов")
    args = ap.parse_args(argv)
    out = Path(args.out)
    max_candidates = args.max_candidates if args.max_candidates is not None \
        else CANDIDATES_PER_ACCEPTED * args.n_accepted
    entropy = args.entropy if args.entropy is not None else secrets.randbits(128)
    try:
        _check_out(out)
        if not args.allow_dirty:
            _check_clean()
    except BuildRefused as e:
        print(f"отказ: {e}", file=sys.stderr)
        return EXIT_REFUSED
    rows, accepted = make_variants(entropy, args.n_accepted, max_candidates)
    write_outputs(out, rows, accepted, git_head())
    print(f"кандидатов: {len(rows)}, принято: {len(accepted)}; выход: {out}")
    if len(accepted) < args.n_accepted:
        print(f"отказ: принято {len(accepted)} < {args.n_accepted} после {len(rows)} кандидатов "
              "(реестр записан)", file=sys.stderr)
        return EXIT_REFUSED
    return 0


if __name__ == "__main__":
    sys.exit(main())
