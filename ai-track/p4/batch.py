"""AI-18: батч модели-аналитика P4 — сводки-черновики по пакетам, учёт стоимости (PPA-15, PPA-23).

Запуск: python ai-track/p4/batch.py --packages DIR --repos DIR --reports DIR --rubric FILE --bank FILE \
  --template FILE --providers FILE --ledger FILE --out DIR [--pre-pilot FILE] [--replay-dir DIR] [--exchange-dir DIR] \
  [--calibration FILE]
Раскладка: `<packages>/<id>.package.json`, `<repos>/<id>/` (каталог сдачи), `<reports>/<id>.report.student.json`.
Выход — `<out>/<id>.summary.draft.json` и журнал `--ledger` (JSONL); оба вне репозитория (INV-9).
Коды: 0 — батч прошёл; 2 — отказ до вызовов; 3 — остановка по PPA-15 (до вызова модели).
Модель не пишет служебные поля: status, model_id, prompt_sha256, rubric_version, mode добавляет батч (INV-11).
summative (AI-19): нужна --calibration с summative_allowed = true; prompt_sha256 и rubric_version записи сверяются
до вызовов (код 2), model_id — с первым ответом модели (код 2, сводка не пишется); в сводку — calibration.
Итога и балла нет (INV-7); итог ставит человек в finalize.py.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import jsonschema

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from p4 import analyst, bank as bank_mod, config as config_mod, package, providers  # type: ignore
    from p4.interfaces import ExternalDependencyError  # type: ignore
else:
    from . import analyst, bank as bank_mod, config as config_mod, package, providers
    from .interfaces import ExternalDependencyError

ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = ROOT / "ai-track" / "contracts"
PRE_PILOT = ROOT / "ai-track" / "config" / "pre_pilot.py"
TOKENS_PER_UNIT = 10**6


class BatchRefusal(Exception):
    """Отказ до вызовов модели: сообщение в stderr, код 2."""


def _load_pre_pilot(path):
    spec = importlib.util.spec_from_file_location("_pre_pilot_ai18", PRE_PILOT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.load(path)


def _inside_repo(path) -> bool:
    return Path(path).resolve().is_relative_to(ROOT)


def output_schema() -> dict:
    """Схема ответа модели — подмножество p4-summary: только три содержательных ключа."""
    full = json.loads((CONTRACTS / "p4-summary.schema.json").read_text(encoding="utf-8"))
    return {"type": "object", "properties": {k: full["properties"][k] for k in analyst.MODEL_KEYS},
            "required": list(analyst.MODEL_KEYS), "additionalProperties": False}


def estimate_usd(tokens_in: int, max_out: int, price_in: float, price_out: float) -> float:
    """Верхняя граница стоимости работы: выход не больше max_out (условия — README, «Математическая корректность»)."""
    return tokens_in * price_in / TOKENS_PER_UNIT + max_out * price_out / TOKENS_PER_UNIT


def actual_usd(tokens_in: int, tokens_out: int, price_in: float, price_out: float) -> float:
    return tokens_in * price_in / TOKENS_PER_UNIT + tokens_out * price_out / TOKENS_PER_UNIT


def spent_usd(ledger: Path) -> float:
    if not ledger.exists():
        return 0.0
    return sum(json.loads(ln)["cost_usd"] for ln in ledger.read_text(encoding="utf-8").splitlines() if ln.strip())


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def make_request(pkg: dict, base: Path, report: dict, rubric: dict, bank: dict, template_path: Path,
                 max_out: int) -> dict:
    code = "\n\n".join(f"### {rel}\n{_read(base / rel)}" for rel in pkg["files"]["code"])
    values = {
        "rubric": analyst.canonical(rubric),
        "question_bank": analyst.canonical(bank),
        "grader_report": analyst.canonical(report),  # студенческий отчёт, без эталонов (DL-32)
        "code": code,
        "decisions": _read(base / pkg["files"]["decisions"]),
        "agent_transcript": _read(base / pkg["files"]["agent_transcript"]),
        "defense_transcript": _read(base / pkg["defense"]["transcript_path"]),
        "output_schema": analyst.canonical(output_schema()),
    }
    prompt = analyst.render_prompt(_read(template_path), values)
    return analyst.build_request(submission_id=pkg["submission_id"], prompt=prompt,
                                 template_sha=analyst.prompt_sha256(template_path), max_output_tokens=max_out)


def build_summary(text: str, *, model_id: str, template_sha: str, rubric: dict, mode: str, report: dict,
                  calibration: dict | None = None) -> dict:
    """Разбор ответа модели и проверки сводки; нарушение — analyst.InvalidOutput."""
    obj = analyst.parse_model_text(text)
    summary = {"status": "draft", "model_id": model_id, "prompt_sha256": template_sha,
               "rubric_version": rubric["version"], "mode": mode, **{k: obj[k] for k in analyst.MODEL_KEYS}}
    if calibration is not None:
        summary["calibration"] = calibration
    schema = json.loads((CONTRACTS / "p4-summary.schema.json").read_text(encoding="utf-8"))
    errs = sorted(e.message for e in jsonschema.Draft202012Validator(schema).iter_errors(summary))
    if errs:
        raise analyst.InvalidOutput("сводка не проходит p4-summary: " + "; ".join(errs))
    errs = analyst.content_errors(obj, rubric, report)
    if errs:
        raise analyst.InvalidOutput("; ".join(errs))
    return summary


FULL_VIEW_KEYS = {"reference", "dgp_truth"}


def _has_keys(obj, keys) -> bool:
    if isinstance(obj, dict):
        return bool(keys & set(obj)) or any(_has_keys(v, keys) for v in obj.values())
    if isinstance(obj, list):
        return any(_has_keys(v, keys) for v in obj)
    return False


def _load_packages(args, packages_dir: Path, reports_dir: Path, calibration_record=None) -> list[dict]:
    out = []
    for path in sorted(packages_dir.glob("*.package.json")):
        pkg = json.loads(_read(path))
        errs = package.package_errors(pkg)
        if errs:
            raise BatchRefusal(f"{path.name}: пакет не проходит p4-package: " + "; ".join(errs))
        if not pkg["consent"]["given"]:
            raise BatchRefusal(f"{path.name}: нет согласия студента — ручной путь (AI-17)")
        cfg = config_mod.validate_config(pkg["config"], calibration_record)  # summative без записи → ConfigError
        if cfg["p4"] != "on":
            raise BatchRefusal(f"{path.name}: p4 = off в конфигурации пакета")
        rpath = reports_dir / f"{pkg['submission_id']}.report.student.json"
        if hashlib.sha256(rpath.read_bytes()).hexdigest() != pkg["grader_report_sha256"]:
            raise BatchRefusal(f"{path.name}: sha256 отчёта {rpath.name} != grader_report_sha256 пакета")
        if _has_keys(json.loads(_read(rpath)), FULL_VIEW_KEYS):
            raise BatchRefusal(f"{rpath.name}: полный вид отчёта (есть эталоны); в промпт идёт только "
                               "студенческий report.student.json (DL-32)")
        out.append(pkg)
    if not out:
        raise BatchRefusal(f"в {packages_dir} нет *.package.json")
    return out


def main(argv=None, provider=None) -> int:
    ap = argparse.ArgumentParser(description="Батч модели-аналитика P4: сводки-черновики, учёт стоимости (PPA-15).")
    for name in ("packages", "repos", "reports", "rubric", "bank", "template", "providers", "ledger", "out"):
        ap.add_argument(f"--{name}", required=True)
    ap.add_argument("--pre-pilot", help="pre_pilot.toml (по умолчанию ai-track/config/pre_pilot.toml)")
    ap.add_argument("--replay-dir", help="каталог ответов replay")
    ap.add_argument("--exchange-dir", help="каталог обмена файлами для manual")
    ap.add_argument("--calibration", help="запись калибровки AI-19 (обязательна для summative)")
    args = ap.parse_args(argv)
    out_dir, ledger = Path(args.out), Path(args.ledger)
    try:
        if _inside_repo(out_dir) or _inside_repo(ledger):
            raise BatchRefusal("--out и --ledger внутри репозитория: сводки и журнал — только в local/ (INV-9)")
        pre = _load_pre_pilot(args.pre_pilot)
        prov_cfg = providers.load(args.providers).get("analyst", {})
        rubric = bank_mod.load_rubric(args.rubric)
        bank = bank_mod.load_bank(args.bank)
        record, calibration = None, None
        if args.calibration:
            raw = Path(args.calibration).read_bytes()
            record = json.loads(raw)
            calibration = {"record_sha256": hashlib.sha256(raw).hexdigest(), "passed": True}
        packages = _load_packages(args, Path(args.packages), Path(args.reports), record)
        if any(p["config"]["mode"] == "summative" for p in packages):
            current = {"prompt_sha256": analyst.prompt_sha256(Path(args.template)), "rubric_version": rubric["version"]}
            stale = [k for k, v in current.items() if record[k] != v]
            if stale:
                raise BatchRefusal(f"запись калибровки не совпадает с текущими {stale}: нужна повторная калибровка "
                                   "(D5.5, AI-19)")
        if provider is None:
            name = prov_cfg.get("provider", pre["ppa_18"]["provider"])
            kw = {"replay": {"dir": args.replay_dir}, "manual": {"exchange_dir": args.exchange_dir}}.get(name, {})
            if name in ("replay", "manual") and not next(iter(kw.values())):
                raise BatchRefusal(f"провайдер {name}: не задан каталог (--replay-dir / --exchange-dir)")
            provider = analyst.get_analyst(name, **kw)
        billable = getattr(provider, "billable", True)
        if billable and not {"price_in_usd_per_mtok", "price_out_usd_per_mtok"} <= set(prov_cfg):
            raise BatchRefusal("в providers.toml [analyst] нет цен тарифа (price_in/out_usd_per_mtok)")
    except (BatchRefusal, config_mod.ConfigError, ExternalDependencyError, ValueError, OSError) as exc:
        print(f"отказ: {exc}", file=sys.stderr)
        return 2

    max_out = pre["ppa_23"]["value"]
    work_cap, stream_cap = pre["ppa_15"]["work_usd"], pre["ppa_15"]["stream_usd"]
    out_dir.mkdir(parents=True, exist_ok=True)
    ledger.parent.mkdir(parents=True, exist_ok=True)
    template = Path(args.template)
    template_sha = analyst.prompt_sha256(template)
    stopped = False
    for pkg in packages:
        sid = pkg["submission_id"]
        if stopped:
            print(f"{sid}: budget_stop")
            continue
        report = json.loads(_read(Path(args.reports) / f"{sid}.report.student.json"))
        request = make_request(pkg, Path(args.repos) / sid, report, rubric, bank, template, max_out)
        try:
            if billable:
                p_in, p_out = prov_cfg["price_in_usd_per_mtok"], prov_cfg["price_out_usd_per_mtok"]
                est = estimate_usd(provider.count_tokens(request), max_out, p_in, p_out)
                spent = spent_usd(ledger)
                if est > work_cap or spent + est > stream_cap:
                    print(f"остановка по PPA-15: оценка {est:.4f} USD, потрачено {spent:.4f} USD, "
                          f"потолки в pre_pilot.toml (ppa_15); модель не вызвана", file=sys.stderr)
                    print(f"{sid}: budget_stop")
                    stopped = True
                    continue
            resp = provider.complete(request)
            summative = pkg["config"]["mode"] == "summative"
            if summative and resp["model_id"] != record["model_id"]:
                cost = actual_usd(resp["input_tokens"], resp["output_tokens"], prov_cfg["price_in_usd_per_mtok"],
                                  prov_cfg["price_out_usd_per_mtok"]) if billable else 0.0
                with ledger.open("a", encoding="utf-8") as f:
                    f.write(json.dumps({"submission_id": sid, "model_id": resp["model_id"],
                                        "prompt_sha256": template_sha, "input_tokens": resp["input_tokens"],
                                        "output_tokens": resp["output_tokens"], "cost_usd": cost,
                                        "status": "calibration_mismatch"}, ensure_ascii=False) + "\n")
                print(f"отказ: model_id ответа {resp['model_id']!r} != model_id записи калибровки "
                      f"{record['model_id']!r}: нужна повторная калибровка (D5.5, AI-19); сводка не записана",
                      file=sys.stderr)
                print(f"{sid}: calibration_mismatch")
                return 2
        except analyst.ReplayStale as exc:
            print(f"{sid}: stale_replay ({exc})", file=sys.stderr)
            print(f"{sid}: stale_replay")
            continue
        except analyst.AwaitingManualResponse as exc:
            print(f"{sid}: awaiting_manual ({exc})", file=sys.stderr)
            print(f"{sid}: awaiting_manual")
            continue
        status = "ok"
        try:
            summary = build_summary(resp["text"], model_id=resp["model_id"], template_sha=template_sha,
                                    rubric=rubric, mode=pkg["config"]["mode"], report=report,
                                    calibration=calibration if summative else None)
        except analyst.InvalidOutput as exc:
            status = "invalid_output"
            print(f"{sid}: {exc}", file=sys.stderr)
        cost = actual_usd(resp["input_tokens"], resp["output_tokens"], prov_cfg["price_in_usd_per_mtok"],
                          prov_cfg["price_out_usd_per_mtok"]) if billable else 0.0
        with ledger.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"submission_id": sid, "model_id": resp["model_id"], "prompt_sha256": template_sha,
                                "input_tokens": resp["input_tokens"], "output_tokens": resp["output_tokens"],
                                "cost_usd": cost, "status": status}, ensure_ascii=False) + "\n")
        if status == "ok":
            (out_dir / f"{sid}.summary.draft.json").write_text(
                json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{sid}: {status}")
    return 3 if stopped else 0


if __name__ == "__main__":
    sys.exit(main())
