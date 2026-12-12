"""Тонкая прокладка импорта: пакет `practice_kit` — это каталог `practice-kit/kit/`.

Каталог kit-а называется с дефисом (`practice-kit/`, спека ENV-34, «План изменений по файлам»), а Python
не импортирует имена с дефисом. Здесь только путь; весь код — в `practice-kit/kit/`. Благодаря прокладке
из корня репозитория работают обе команды: `python -m practice_kit validate …` и `python -m practice_kit.validate …`.
"""
from pathlib import Path

__path__.append(str(Path(__file__).resolve().parent.parent / "practice-kit" / "kit"))
