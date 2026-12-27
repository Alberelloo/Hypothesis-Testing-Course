"""Интерфейс голосовых ссылок и заглушка фазы 4 (P1-02 T4.4).

В 5A место `NoVoiceClient()` в publish заменит реальный клиент; поток
публикации (ссылка → реестр → commit) встраивается в ту же точку.
"""
from __future__ import annotations

from datetime import datetime
from typing import Protocol

VOICE_NOT_CONFIGURED = "voice не настроен — ссылки не создаются"


class VoiceClient(Protocol):
    def create_ticket_link(
        self, *, student_label: str, expires_at: datetime
    ) -> tuple[str, str] | None:
        """(url, link_id) билетной ссылки или None, если сервис не настроен."""
        ...

    def create_case_link(
        self, *, student_label: str, expires_at: datetime
    ) -> tuple[str, str] | None:
        """(url, link_id) ссылки защиты или None, если сервис не настроен."""
        ...


class NoVoiceClient:
    """Ничего не создаёт; печатает строку-заглушку один раз за экземпляр (запуск)."""

    def __init__(self) -> None:
        self._printed = False

    def _notify(self) -> None:
        if not self._printed:
            print(VOICE_NOT_CONFIGURED)
            self._printed = True

    def create_ticket_link(
        self, *, student_label: str, expires_at: datetime
    ) -> tuple[str, str] | None:
        self._notify()
        return None

    def create_case_link(
        self, *, student_label: str, expires_at: datetime
    ) -> tuple[str, str] | None:
        self._notify()
        return None
