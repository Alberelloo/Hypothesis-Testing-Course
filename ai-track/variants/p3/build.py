"""Реестр, ключи и легенды вариантов П3 (specs/AI-27.md, AI-27b; DL-16, DL-18, DL-20).

Запуск у преподавателя (выход — вне репозитория курса; панель Rossmann закреплённой версии — тоже вне его):

    python ai-track/variants/p3/build.py --out DIR --n-accepted N --panel-dir PANEL
                                         [--max-candidates M] [--entropy INT] [--allow-dirty]

Для тестов и CI без сети вместо `--panel-dir` — `--synthetic-panel SEED`: ТЕСТОВАЯ синтетическая панель
(`synthetic_rossmann.py`), не данные курса; в ключе `generator.name` получает суффикс `+synthetic`.

Вариант — легенда `pilot_stores.csv` = `generate(seed, params)` генератора П3 на панели; параметры — из коридора
`corridor.toml` (третий поток `SeedSequence(entropy)`), зёрна и `variant_id` — потоки 0 и 1, как в AI-24b.
`entropy` не печатается и не пишется. Код в сеть не ходит: `kagglehub` подменён возвратом каталога панели.
"""
import argparse
import hashlib
import secrets
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
AI_TRACK = HERE.parents[1]
if str(AI_TRACK) not in sys.path:
    sys.path.insert(0, str(AI_TRACK))

from engine.io import canonical_json  # noqa: E402
from grader.compare import check_key  # noqa: E402
from variants.p3 import make_key as K  # noqa: E402
from variants.p3 import synthetic_rossmann  # noqa: E402
from variants.common.nbexec import CellError  # noqa: E402
from variants.p5.build import (CANDIDATES_PER_ACCEPTED, EXIT_REFUSED, ID_BITS, BuildRefused,  # noqa: E402
                               _id_rng, candidate_seeds, git_head, registry_csv, repo_root)

CORRIDOR_PATH = HERE / "corridor.toml"
PANEL_PATH = HERE / "panel.toml"
PANEL_FILES = {"train_sha256": "train.csv", "store_sha256": "store.csv"}
DRAWN = ("check_uplift_a", "check_uplift_other", "traffic_uplift")
MAX_REDRAWS = 1000
DATA_FILE = "pilot_stores.csv"


def load_toml(path) -> dict:
    with open(path, "rb") as f:
        return tomllib.load(f)


def params_rng(entropy):
    """Поток 2 `SeedSequence(entropy).spawn(3)` — параметры коридора (потоки 0, 1 — зёрна и id, как AI-24b)."""
    return np.random.default_rng(np.random.SeedSequence(entropy).spawn(3)[2])


def draw_params(rng, corridor) -> dict:
    """Параметры кандидата: равномерно в [lo; hi], округление до step; при other ≥ a — перевыбор всех трёх."""
    step = corridor["step"]
    for _ in range(MAX_REDRAWS):
        p = {}
        for name in DRAWN:
            lo, hi = corridor[name]["lo"], corridor[name]["hi"]
            p[name] = round(float(np.round(rng.uniform(lo, hi) / step) * step), 6)
        if p["check_uplift_other"] < p["check_uplift_a"]:
            p["store_noise"] = float(corridor["store_noise"]["value"])
            return p
    raise BuildRefused(f"коридор: {MAX_REDRAWS} перевыборов подряд с check_uplift_other ≥ check_uplift_a")


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def panel_meta(panel_dir, panel_toml) -> dict:
    """Сверка sha256 файлов панели с `panel.toml` (DL-16). → {version, train_sha256, store_sha256}."""
    panel_dir = Path(panel_dir)
    missing = [f for f in PANEL_FILES.values() if not (panel_dir / f).is_file()]
    if missing:
        raise BuildRefused(f"в --panel-dir нет {missing}")
    actual = {k: sha256_file(panel_dir / f) for k, f in PANEL_FILES.items()}
    if not panel_toml.get("version") or not all(panel_toml.get(k) for k in PANEL_FILES):
        found = ", ".join(f"{k} = \"{v}\"" for k, v in actual.items())
        raise BuildRefused("panel.toml не заполнен — заполните panel.toml по первому запуску: version = номер "
                           f"версии датасета на Kaggle; sha256 файлов в --panel-dir: {found}")
    bad = [f for k, f in PANEL_FILES.items() if actual[k] != panel_toml[k]]
    if bad:
        raise BuildRefused(f"sha256 {bad} не совпадает с panel.toml (версия {panel_toml['version']}): другая "
                           "версия панели — другой эталон")
    return {"version": panel_toml["version"], **actual}


def params_sha256(params, meta) -> str:
    return hashlib.sha256(canonical_json({"params": params, "panel": meta}).encode("utf-8")).hexdigest()


def _manifest(csv_bytes, rows):
    return [{"path": f"data/{DATA_FILE}", "sha256": hashlib.sha256(csv_bytes).hexdigest(), "rows": int(rows)}]


def _with_tolerated(reason, cells) -> str:
    """К `reason` принятого кандидата дописывается `tolerated:<cell-id>[,<cell-id>]` (через `; `, если непусто)."""
    if not cells:
        return reason
    mark = "tolerated:" + ",".join(dict.fromkeys(cells))
    return f"{reason}; {mark}" if reason else mark


def make_variants(panel, entropy, n_accepted, max_candidates, meta, synthetic, commit, corridor=None,
                  accept=None):
    """Кандидаты по порядку до `n_accepted` принятых или `max_candidates` кандидатов.

    → (rows — строка реестра на каждого кандидата, accepted — [(variant_id, key, csv_bytes, rows)]).
    """
    corridor = load_toml(CORRIDOR_PATH) if corridor is None else corridor
    accept = K.accept if accept is None else accept
    gen_name = K.GENERATOR_NAME + (K.SYNTHETIC_SUFFIX if synthetic else "")
    id_rng, prng = _id_rng(entropy), params_rng(entropy)
    used_ids, rows, accepted = set(), [], []
    for seed in candidate_seeds(entropy, max_candidates):
        if len(accepted) >= n_accepted:
            break
        while True:
            variant_id = f"v-{int(id_rng.integers(0, 2 ** ID_BITS)):012x}"
            if variant_id not in used_ids:
                used_ids.add(variant_id)
                break
        params = draw_params(prng, corridor)
        psha = params_sha256(params, meta)
        table = K.legend(panel, seed, params)
        ok, reason = K.check_legend(panel, table, params)
        key = csv_bytes = None
        if ok:
            csv_bytes = table.to_csv(index=False).encode("utf-8")
            with tempfile.TemporaryDirectory() as work:
                ns = K.run_candidate(panel, table, work)
                ok, reason = accept(ns)
                if ok:
                    try:
                        K.run_key_cells(panel, ns, work)
                    except CellError as e:
                        # assert ячейки разделов 7–9 не из tolerate_assert — отказ кандидата (specs/AI-24c.md, C2)
                        if not isinstance(e.__cause__, AssertionError):
                            raise
                        ok, reason = False, f"nb_assert:{e.cell_id}"
                if ok:
                    key = K.make_key(ns, variant_id=variant_id, seed=seed, params=params, params_sha256=psha,
                                     commit=commit, synthetic=synthetic, adv=panel.adv,
                                     truth=panel.gen["scenario_truth"](params))
                    errors = check_key(K.task_fixture(variant_id, _manifest(csv_bytes, len(table)), panel.adv),
                                       key)
                    if errors:
                        ok, reason = False, f"M4: {errors[0]}"
                if ok:
                    reason = _with_tolerated(reason, ns.get(K.TOLERATED, ()))
        rows.append({"variant_id": variant_id, "task_id": K.TASK_ID, "generator": gen_name,
                     "generator_commit": commit, "seed": str(seed), "params_sha256": psha,
                     "status": "accepted" if ok else "rejected", "reason": reason})
        if ok:
            accepted.append((variant_id, key, csv_bytes, len(table)))
    return rows, accepted


def write_outputs(out: Path, rows, accepted):
    out.mkdir(parents=True, exist_ok=True)
    (out / "registry.csv").write_text(registry_csv(rows), encoding="utf-8", newline="")
    keys_dir = out / "keys" / K.TASK_ID
    for variant_id, key, csv_bytes, n_rows in accepted:
        keys_dir.mkdir(parents=True, exist_ok=True)
        (keys_dir / f"{variant_id}.json").write_text(canonical_json(key), encoding="utf-8")
        data_dir = out / "data" / variant_id
        data_dir.mkdir(parents=True, exist_ok=True)
        (data_dir / DATA_FILE).write_bytes(csv_bytes)
        (data_dir / "manifest.json").write_text(canonical_json(_manifest(csv_bytes, n_rows)), encoding="utf-8")


def rejection_counts(rows) -> dict:
    """{условие: число отклонённых} по первому нарушенному условию (префикс reason до «:»; `nb_assert`)."""
    out = {}
    for r in rows:
        if r["status"] == "rejected":
            name = r["reason"].split(":", 1)[0]
            out[name] = out.get(name, 0) + 1
    return dict(sorted(out.items()))


def _inside_repo(path) -> bool:
    return Path(path).resolve().is_relative_to(repo_root())


def _check_clean():
    paths = [str(AI_TRACK / "variants"), str(K.lesson_dir())]
    dirty = subprocess.run(["git", "-C", str(HERE), "status", "--porcelain", "--", *paths], check=True,
                           capture_output=True, text=True).stdout.strip()
    if dirty:
        raise BuildRefused("незакоммиченные изменения в ai-track/variants или в папке П3 — generator.commit "
                           "не опишет код варианта; закоммитьте или запустите с --allow-dirty")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Реестр, ключи и легенды вариантов П3 (AI-27)")
    ap.add_argument("--out", required=True, help="каталог выхода вне репозитория курса")
    ap.add_argument("--n-accepted", type=int, required=True, help="сколько принятых вариантов нужно")
    ap.add_argument("--max-candidates", type=int, default=None, help="предел кандидатов (по умолчанию 20·N)")
    ap.add_argument("--entropy", type=int, default=None, help="энтропия зёрен (по умолчанию secrets.randbits(128))")
    ap.add_argument("--allow-dirty", action="store_true", help="разрешить незакоммиченный код вариантов/П3")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--panel-dir", help="каталог панели Rossmann (train.csv, store.csv) закреплённой версии")
    src.add_argument("--synthetic-panel", type=int, metavar="SEED",
                     help="ТЕСТОВАЯ синтетическая панель вместо Rossmann (CI без сети)")
    args = ap.parse_args(argv)
    out = Path(args.out)
    max_candidates = args.max_candidates if args.max_candidates is not None \
        else CANDIDATES_PER_ACCEPTED * args.n_accepted
    entropy = args.entropy if args.entropy is not None else secrets.randbits(128)
    synthetic = args.synthetic_panel is not None
    with tempfile.TemporaryDirectory() as tmp:
        try:
            if _inside_repo(out):
                raise BuildRefused(f"--out внутри репозитория ({repo_root()}): ключи и легенды — не в репозиторий")
            if synthetic:
                panel_dir = Path(tmp) / "synthetic-panel"
                hashes = synthetic_rossmann.write(panel_dir, args.synthetic_panel)
                meta = {"version": f"synthetic:{args.synthetic_panel}",
                        **{k: hashes[f] for k, f in PANEL_FILES.items()}}
            else:
                panel_dir = Path(args.panel_dir)
                if _inside_repo(panel_dir):
                    raise BuildRefused("--panel-dir внутри репозитория: панель Rossmann и её копии — не в репозиторий")
                meta = panel_meta(panel_dir, load_toml(PANEL_PATH))
            if not args.allow_dirty:
                _check_clean()
        except BuildRefused as e:
            print(f"отказ: {e}", file=sys.stderr)
            return EXIT_REFUSED
        panel = K.open_panel(panel_dir)
        rows, accepted = make_variants(panel, entropy, args.n_accepted, max_candidates, meta, synthetic, git_head())
    write_outputs(out, rows, accepted)
    print(f"кандидатов: {len(rows)}, принято: {len(accepted)}; отклонено по условиям: {rejection_counts(rows)}; "
          f"поля adv_*: {'да' if panel.adv else 'нет (scikit-learn недоступен)'}; выход: {out}")
    if len(accepted) < args.n_accepted:
        print(f"отказ: принято {len(accepted)} < {args.n_accepted} после {len(rows)} кандидатов "
              "(реестр записан)", file=sys.stderr)
        return EXIT_REFUSED
    return 0


if __name__ == "__main__":
    sys.exit(main())
