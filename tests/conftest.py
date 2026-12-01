"""Общая настройка pytest для tests/: регистрация маркеров."""


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "slow: медленный тест (например, исполнение ячеек ноутбука); не пропускается, а помечен",
    )
