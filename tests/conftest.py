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
def l01_executed():
    """L01-08: один прогон ноутбука 01 на pytest-сессию для всех slow-тестов L01-04/06/07/08.

    Ленивая: быстрые тесты её не запрашивают. backend=None (inline ipykernel, image/png);
    R=1000 делает прогон долгим, поэтому четыре slow-теста используют общий результат.
    """
    import json
    from exec_helpers import execute_notebook
    nb_path = next((ROOT / "1. Дизайн и анализ экспериментов").glob("01. */lecture.ipynb"))
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    run = json.loads(json.dumps(nb))
    for c in run["cells"]:
        c["source"] = "".join(c["source"])
    return execute_notebook(run, cwd=nb_path.parent, backend=None,
                            cell_timeout=1800, total_timeout=7200, lesson="01")


@pytest.fixture(scope="session")
def built_site(tmp_path_factory):
    """Один раз за процесс pytest собирает сайт рабочего дерева в временный каталог (ADR 0027).

    Возвращает SiteBuild(proc, out). Код возврата и вывод проверяют сами тесты; в ROOT/site_build не пишет.
    """
    return build_site(ROOT, dest=tmp_path_factory.mktemp("site") / "site_build")
