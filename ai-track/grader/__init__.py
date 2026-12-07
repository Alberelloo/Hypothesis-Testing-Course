"""Грейдер AI-трека: стадии validate -> execute -> compare -> report (implementation.md §3.2). Спека AI-07."""

GRADER_VERSION = "0.1.0"
REPORT_VERSION = 1
SUPPORTED_CONTRACT_VERSIONS = frozenset({1})


class GraderInputError(Exception):
    """Сломан вход преподавателя (задача, ключ, конфиг, метаданные); отчёт при ней не пишется."""


from . import config, contracts, validate, report, pipeline  # noqa: E402,F401
