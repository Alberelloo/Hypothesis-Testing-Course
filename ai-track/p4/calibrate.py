"""AI-19: калибровка P4 — согласие модели-аналитика со слепой разметкой автора (DL-02, DL-34, PPA-01…PPA-04).

Запуск:
  python ai-track/p4/calibrate.py freeze --labels CSV
  python ai-track/p4/calibrate.py run --labels CSV --labels-sha256 HEX --summaries DIR --rubric FILE --out FILE \
      [--pre-pilot FILE] [--accept-degenerate-ci ОБОСНОВАНИЕ]
Вход: labels.csv = `work_id,criterion_id,level` (уровни 0/1/2); сводки `<work_id>.summary.draft.json` (p4-summary).
Выход: запись калибровки (schemas/calibration-record.schema.json) в --out вне репозитория.
Коды: 0 — расчёт выполнен (решение — в записи); 2 — отказ (вход неполон или противоречив, хеш не совпал и т. п.).
Пороги, B и зерно — только из pre_pilot.toml (ppa_01…ppa_04); в коде их нет.
Процедура и ограничения — CALIBRATION.md.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import sys
import tomllib
from pathlib import Path

import jsonschema
import numpy

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
PRE_PILOT = ROOT / "ai-track" / "config" / "pre_pilot.py"
SUMMARY_SCHEMA = ROOT / "ai-track" / "contracts" / "p4-summary.schema.json"
RECORD_SCHEMA = HERE / "schemas" / "calibration-record.schema.json"
SUMMARY_SUFFIX = ".summary.draft.json"
LABEL_COLUMNS = ["work_id", "criterion_id", "level"]
LEVELS = (0, 1, 2)
RECORD_VERSION = 1
CI_LEVEL = 0.95  # PPA-01: уровень 95% — часть определения порога (DL-02)
DEGENERATE_WARNING = ("ВНИМАНИЕ: перцентильный CI вырожден — неопределённость не отражена. "
                      "CI [1, 1] означает «в выборке расхождений не было», а не «ошибка равна 0» (DL-34); "
                      "итоговый режим автоматически не открывается — нужно решение человека "
                      "(--accept-degenerate-ci с обоснованием, пишется в запись).")


class CalibrationError(ValueError):
    """Отказ калибровки: сообщение в stderr, код 2."""


# --- вход ----------------------------------------------------------------------------------------------------
def file_sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_pre_pilot(path=None) -> dict:
    spec = importlib.util.spec_from_file_location("_pre_pilot_ai19", PRE_PILOT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.load(path)


def key_criterion(rubric: dict) -> tuple[list[str], str]:
    """Критерии рубрики по порядку и единственный ключевой (`key = true`), иначе ошибка."""
    criteria = [c["id"] for c in rubric.get("criteria", [])]
    if not criteria or len(set(criteria)) != len(criteria):
        raise CalibrationError("рубрика: нет критериев или id повторяются")
    keys = [c["id"] for c in rubric["criteria"] if c.get("key") is True]
    if len(keys) != 1:
        raise CalibrationError(f"рубрика: ключевой критерий должен быть ровно один, найдено {keys}")
    return criteria, keys[0]


def read_labels(path) -> dict[tuple[str, str], int]:
    """Разметка автора: {(work_id, criterion_id): level}. Дубликаты и уровни вне 0/1/2 — ошибка."""
    with Path(path).open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != LABEL_COLUMNS:
            raise CalibrationError(f"labels.csv: заголовок {reader.fieldnames} != {LABEL_COLUMNS}")
        out: dict[tuple[str, str], int] = {}
        errors = []
        for row in reader:
            pair = (row["work_id"], row["criterion_id"])
            text = row["level"]
            if text not in {str(v) for v in LEVELS}:
                errors.append(f"{pair}: уровень {text!r} не из {LEVELS}")
                continue
            if pair in out:
                errors.append(f"{pair}: повтор")
                continue
            out[pair] = int(text)
    if errors:
        raise CalibrationError("labels.csv: " + "; ".join(errors))
    if not out:
        raise CalibrationError("labels.csv: нет строк разметки")
    return out


def read_summaries(directory) -> tuple[dict[tuple[str, str], int], dict, str]:
    """Сводки модели: уровни {(work_id, criterion_id): proposed_level}, общие model_id/prompt/rubric, хеш набора."""
    paths = sorted(Path(directory).glob(f"*{SUMMARY_SUFFIX}"))
    if not paths:
        raise CalibrationError(f"в {directory} нет *{SUMMARY_SUFFIX}")
    validator = jsonschema.Draft202012Validator(json.loads(SUMMARY_SCHEMA.read_text(encoding="utf-8")))
    levels: dict[tuple[str, str], int] = {}
    metas: dict[tuple[str, str, str], list[str]] = {}
    errors = []
    for p in paths:
        s = json.loads(p.read_text(encoding="utf-8"))
        errs = sorted(e.message for e in validator.iter_errors(s))
        if errs:
            errors.append(f"{p.name}: не проходит p4-summary: " + "; ".join(errs))
            continue
        work = p.name[:-len(SUMMARY_SUFFIX)]
        metas.setdefault((s["model_id"], s["prompt_sha256"], s["rubric_version"]), []).append(p.name)
        for c in s["criteria"]:
            pair = (work, c["criterion_id"])
            if pair in levels:
                errors.append(f"{p.name}: критерий {c['criterion_id']} повторяется")
            levels[pair] = c["proposed_level"]
    if errors:
        raise CalibrationError("; ".join(errors))
    if len(metas) != 1:
        raise CalibrationError("сводки разных model_id/prompt_sha256/rubric_version — калибровка на смеси "
                               f"недопустима (D5.5): {sorted(metas)}")
    (model_id, prompt, rubric_version), = metas
    listing = "\n".join(sorted(f"{p.name} {file_sha256(p)}" for p in paths))
    meta = {"model_id": model_id, "prompt_sha256": prompt, "rubric_version": rubric_version}
    return levels, meta, hashlib.sha256(listing.encode("utf-8")).hexdigest()


def align(labels: dict, model: dict, criteria: list[str]) -> tuple[list[str], numpy.ndarray, numpy.ndarray]:
    """Матрицы уровней n × m (работы × критерии рубрики). Пропуски не отбрасываются: любое расхождение — ошибка."""
    errors = []
    lw, sw = {w for w, _ in labels}, {w for w, _ in model}
    if lw - sw:
        errors.append(f"работы без сводки: {sorted(lw - sw)}")
    if sw - lw:
        errors.append(f"сводки без разметки: {sorted(sw - lw)}")
    for name, src in (("разметка", labels), ("сводки", model)):
        unknown = sorted({c for _, c in src} - set(criteria))
        if unknown:
            errors.append(f"{name}: критерии вне рубрики {unknown}")
        missing = sorted((w, c) for w in {w for w, _ in src} for c in criteria if (w, c) not in src)
        if missing:
            errors.append(f"{name}: нет уровня для {missing}")
    if errors:
        raise CalibrationError("; ".join(errors))
    works = sorted(lw)
    author = numpy.array([[labels[(w, c)] for c in criteria] for w in works])
    machine = numpy.array([[model[(w, c)] for c in criteria] for w in works])
    return works, author, machine


# --- метрики (specs/AI-19.md, «Определения») ----------------------------------------------------------------
def per_work_agreement(author: numpy.ndarray, machine: numpy.ndarray) -> numpy.ndarray:
    """a_w — доля совпавших критериев в работе w."""
    return (author == machine).mean(axis=1)


def bootstrap_ci(a: numpy.ndarray, pre: dict) -> tuple[float, float]:
    """Перцентильный бутстреп по работам: B и зерно — ppa_04 из pre_pilot.toml."""
    n = len(a)
    rng = numpy.random.default_rng(pre["ppa_04"]["seed"])
    idx = rng.integers(0, n, size=(pre["ppa_04"]["value"], n))
    boot = a[idx].mean(axis=1)
    lo, hi = numpy.quantile(boot, [(1 - CI_LEVEL) / 2, (1 + CI_LEVEL) / 2], method="linear")
    return float(lo), float(hi)


def kappa_linear(author: numpy.ndarray, machine: numpy.ndarray) -> float | None:
    """Взвешенная каппа с линейными весами v_ij = 1 − |i − j|/2 по всем парам; p_e = 1 → None."""
    k = len(LEVELS)
    table = numpy.zeros((k, k))
    numpy.add.at(table, (author.ravel(), machine.ravel()), 1)
    p = table / table.sum()
    lv = numpy.array(LEVELS)
    v = 1 - numpy.abs(lv[:, None] - lv[None, :]) / (LEVELS[-1] - LEVELS[0])
    p_o = float((v * p).sum())
    p_e = float((v * numpy.outer(p.sum(axis=1), p.sum(axis=0))).sum())
    if p_e == 1:
        return None
    return (p_o - p_e) / (1 - p_e)


def metrics(author: numpy.ndarray, machine: numpy.ndarray, key_idx: int, pre: dict) -> dict:
    a = per_work_agreement(author, machine)
    lo, hi = bootstrap_ci(a, pre)
    degenerate = lo == hi or bool((a == a[0]).all())
    return {"n_works": int(author.shape[0]), "n_pairs": int(author.size), "agreement": float(a.mean()),
            "ci_low": lo, "ci_high": hi, "ci_level": CI_LEVEL,
            "bootstrap_b": int(pre["ppa_04"]["value"]), "bootstrap_seed": int(pre["ppa_04"]["seed"]),
            "key_agreement": float((author[:, key_idx] == machine[:, key_idx]).mean()),
            "kappa_linear": kappa_linear(author, machine), "degenerate": degenerate}


def decide(m: dict, pre: dict, accept_degenerate: str | None = None) -> dict:
    """Решение DL-02 + DL-34. Причины — в фиксированном порядке; вырожденный CI без решения человека → «нет»."""
    th = {"ppa_01": pre["ppa_01"]["value"], "ppa_02": pre["ppa_02"]["value"], "ppa_03": pre["ppa_03"]["value"]}
    reasons = []
    if m["n_works"] < th["ppa_02"]:
        reasons.append("n_below_min")
    if m["ci_low"] < th["ppa_01"]:
        reasons.append("ci_low_below_threshold")
    if m["key_agreement"] < th["ppa_03"]:
        reasons.append("key_below_threshold")
    warnings_ = ["degenerate_ci"] if m["degenerate"] else []
    human = None
    if accept_degenerate is not None:
        if not m["degenerate"]:
            raise CalibrationError("--accept-degenerate-ci применим только при вырожденном CI (degenerate_ci)")
        if not accept_degenerate.strip():
            raise CalibrationError("--accept-degenerate-ci: нужно непустое обоснование")
        human = {"accepted_degenerate_ci": True, "rationale": accept_degenerate.strip()}
    elif m["degenerate"]:
        reasons.append("degenerate_ci")
    return {"thresholds": th, "summative_allowed": not reasons, "reasons": reasons, "warnings": warnings_,
            "human_decision": human}


def record_errors(record: dict) -> list[str]:
    schema = json.loads(RECORD_SCHEMA.read_text(encoding="utf-8"))
    return sorted(f"{'/'.join(map(str, e.path)) or '<корень>'}: {e.message}"
                  for e in jsonschema.Draft202012Validator(schema).iter_errors(record))


def calibrate(labels_path, labels_sha256: str, summaries_dir, rubric_path, pre_path=None,
              accept_degenerate: str | None = None) -> dict:
    """Полный расчёт: проверка хеша разметки, выравнивание, метрики, решение. Возвращает запись калибровки."""
    actual = file_sha256(labels_path)
    if actual != labels_sha256.strip().lower():
        raise CalibrationError(f"sha256 разметки {actual} != --labels-sha256: разметка изменена после freeze")
    pre = load_pre_pilot(pre_path)
    rubric = tomllib.loads(Path(rubric_path).read_text(encoding="utf-8"))
    criteria, key = key_criterion(rubric)
    labels = read_labels(labels_path)
    model, meta, summaries_sha = read_summaries(summaries_dir)
    if meta["rubric_version"] != rubric.get("version"):
        raise CalibrationError(f"rubric_version сводок {meta['rubric_version']!r} != version рубрики "
                               f"{rubric.get('version')!r}")
    _, author, machine = align(labels, model, criteria)
    m = metrics(author, machine, criteria.index(key), pre)
    d = decide(m, pre, accept_degenerate)
    record = {"record_version": RECORD_VERSION, **meta,
              **{k: v for k, v in m.items() if k != "degenerate"}, "key_criterion_id": key,
              **d, "labels_sha256": actual, "summaries_sha256": summaries_sha}
    errs = record_errors(record)
    if errs:
        raise CalibrationError("запись не проходит calibration-record: " + "; ".join(errs))
    return record


def report(record: dict) -> str:
    k = record["kappa_linear"]
    th = record["thresholds"]
    lines = [
        f"работ n = {record['n_works']}, пар n·m = {record['n_pairs']}",
        f"доля точного совпадения A = {record['agreement']:.4f}",
        f"{record['ci_level']:.0%} CI (перцентильный бутстреп по работам, B = {record['bootstrap_b']}, "
        f"зерно {record['bootstrap_seed']}): [{record['ci_low']:.4f}, {record['ci_high']:.4f}]",
        f"доля по ключевому критерию {record['key_criterion_id']}: K = {record['key_agreement']:.4f}",
        "взвешенная каппа (линейные веса, только печать): "
        + ("не определена (p_e = 1)" if k is None else f"{k:.4f}"),
        f"пороги: PPA-01 = {th['ppa_01']} (нижняя граница CI), PPA-02 = {th['ppa_02']} (работ), "
        f"PPA-03 = {th['ppa_03']} (ключевой критерий)",
    ]
    if "degenerate_ci" in record["warnings"]:
        lines.append(DEGENERATE_WARNING)
    if record["human_decision"] is not None:
        lines.append(f"решение человека по вырожденному CI: принято — {record['human_decision']['rationale']}")
    lines.append("итоговый режим: " + ("да" if record["summative_allowed"] else "нет"))
    lines.append("причины: " + (", ".join(record["reasons"]) or "—"))
    return "\n".join(lines)


def _inside_repo(path) -> bool:
    return Path(path).resolve().is_relative_to(ROOT)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Калибровка P4: согласие модели со слепой разметкой автора (DL-02).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    fr = sub.add_parser("freeze", help="sha256 файла разметки — записать в журнал до открытия сводок")
    fr.add_argument("--labels", required=True)
    rn = sub.add_parser("run", help="метрики, решение, запись калибровки")
    for name in ("labels", "labels-sha256", "summaries", "rubric", "out"):
        rn.add_argument(f"--{name}", required=True)
    rn.add_argument("--pre-pilot", help="pre_pilot.toml (по умолчанию ai-track/config/pre_pilot.toml)")
    rn.add_argument("--accept-degenerate-ci", metavar="ОБОСНОВАНИЕ",
                    help="решение человека принять вырожденный CI (DL-34); без имён")
    args = ap.parse_args(argv)
    try:
        if args.cmd == "freeze":
            print(file_sha256(args.labels))
            return 0
        if _inside_repo(args.out):
            raise CalibrationError("--out внутри репозитория: запись калибровки — только в local/ преподавателя")
        record = calibrate(args.labels, args.labels_sha256, args.summaries, args.rubric, args.pre_pilot,
                           args.accept_degenerate_ci)
    except (CalibrationError, OSError, ValueError, KeyError) as exc:
        print(f"отказ: {exc}", file=sys.stderr)
        return 2
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(report(record))
    return 0


if __name__ == "__main__":
    sys.exit(main())
