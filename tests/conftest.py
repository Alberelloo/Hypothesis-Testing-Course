"""Общая настройка pytest для tests/: регистрация маркеров и фикстура изолированной сборки сайта."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from exec_helpers import ROOT, build_site  # noqa: E402


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "slow: медленный тест (например, исполнение ячеек ноутбука); не пропускается, а помечен",
    )
    config.addinivalue_line(
        "markers",
        "aggregator: тяжёлый агрегатор — запускает вложенные pytest-прогоны; вне быстрого и целевого контура; запуск: pytest -m aggregator",
    )


@pytest.fixture(scope="session")
def built_site(tmp_path_factory):
    """Один раз за процесс pytest собирает сайт рабочего дерева в временный каталог (ADR 0027).

    Возвращает SiteBuild(proc, out). Код возврата и вывод проверяют сами тесты; в ROOT/site_build не пишет.
    """
    return build_site(ROOT, dest=tmp_path_factory.mktemp("site") / "site_build")
