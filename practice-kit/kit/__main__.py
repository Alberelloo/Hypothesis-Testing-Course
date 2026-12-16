"""Точка входа `python -m practice_kit <команда>`. Весь код — в `practice-kit/kit/`, прокладка импорта — `practice_kit/__init__.py`."""
import sys

from practice_kit import build, enrich, export, validate

USAGE = ("использование: python -m practice_kit validate <каркас>… [--all] [--strict] [--json] |\n"
         "                      python -m practice_kit build <кейс> [--out DIR] --reviewer ИМЯ |\n"
         "                      python -m practice_kit compose <кейс> [--provider template|llm …] |\n"
         "                      python -m practice_kit export --out DIR |\n"
         "                      python -m practice_kit verify DIR")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    commands = {"validate": validate.cli, "build": build.cli, "compose": enrich.cli,
                "export": export.cli_export, "verify": export.cli_verify}
    if argv and argv[0] in commands:
        return commands[argv[0]](argv[1:])
    print(USAGE, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
