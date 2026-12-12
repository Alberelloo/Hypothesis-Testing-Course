"""Точка входа `python -m practice_kit <команда>`. Весь код — в `practice-kit/kit/`, прокладка импорта — `practice_kit/__init__.py`."""
import sys

from practice_kit import validate


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "validate":
        return validate.cli(argv[1:])
    print("использование: python -m practice_kit validate <каркас>… [--all] [--strict] [--json]", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
