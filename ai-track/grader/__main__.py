"""CLI грейдера (спека AI-09): запуск `python -m grader ...` с cwd = ai-track.

Код 0 — отчёт записан (любой вердикт); 2 — GraderInputError или ошибка аргументов (stderr, отчёт не пишется).
В stdout — одна строка `report: <summary.status>`, без чисел.
"""
import argparse
import sys
import tomllib

from jsonschema import Draft202012Validator

from . import GraderInputError, config, contracts, pipeline, report


def _parser():
    p = argparse.ArgumentParser(prog="python -m grader", description="Грейдер AI-трека: validate → execute → compare → report")
    p.add_argument("--submission", required=True, metavar="DIR")
    p.add_argument("--variant", required=True, metavar="DIR")
    p.add_argument("--key", required=True, metavar="FILE")
    p.add_argument("--repo-id", required=True, metavar="ID")
    p.add_argument("--sha", required=True, metavar="HEX40")
    p.add_argument("--transport", required=True, choices=("git", "manual"))
    p.add_argument("--out", required=True, metavar="DIR")
    p.add_argument("--config", metavar="FILE", default=None)
    return p


def _meta(args, parser):
    meta = {"repo_id": args.repo_id, "sha": args.sha, "transport": args.transport}
    schema = contracts.validator("grader-report").schema["properties"]["submission"]
    bad = sorted(e.json_path for e in Draft202012Validator(schema).iter_errors(meta))
    if bad:
        parser.error("неверные метаданные сдачи: " + ", ".join(bad))
    return meta


def main(argv=None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    meta = _meta(args, parser)
    try:
        try:
            cfg = config.load(args.config)
        except (OSError, tomllib.TOMLDecodeError) as exc:
            raise GraderInputError(f"конфиг не читается ({type(exc).__name__})") from None
        r = pipeline.grade(args.submission, args.variant, args.key, meta, cfg)
    except GraderInputError as exc:
        print(f"ошибка входа преподавателя: {exc}", file=sys.stderr)
        return 2
    report.write(r, args.out)
    print(f"report: {r['summary']['status']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
