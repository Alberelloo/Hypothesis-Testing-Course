# Тесты курса

Контракт: **каждый инвариант из спеки `specs/Bxx.md` имеет тест**, а каждый тест
проверяет инвариант, а не тавтологию.

## Окружение

```bash
python3 -m venv .venv-tests
.venv-tests/bin/pip install -q pytest
.venv-tests/bin/pytest tests/ -q
```

`.venv-tests/` в git не попадает.

## Уровни тестов

1. **Структурные** — состояние репозитория: нумерация, ссылки, паспорта, наборы файлов.
   Работают по всему корпусу из 21 занятия, а не по одному.
2. **Контентные** — конкретные утверждения из спеки: наличие/отсутствие формулировки,
   число, раздел. Проверяются по тексту ячеек ноутбука.
3. **Исполняемость** — только то, что спека объявила исполняемым. Полный прогон всех
   ноутбуков не требуется (тяжело и медленно).

## Как парсить ноутбуки

Без `nbformat`, только стандартная библиотека:

```python
import json
from pathlib import Path

def cell_text(cell):
    src = cell.get('source')
    return ''.join(src) if isinstance(src, list) else (src or '')

def notebook_markdown(path):
    nb = json.loads(Path(path).read_text(encoding='utf-8'))
    return '\n'.join(cell_text(c) for c in nb['cells'] if c.get('cell_type') == 'markdown')

def notebook_source(path):
    nb = json.loads(Path(path).read_text(encoding='utf-8'))
    return '\n'.join(cell_text(c) for c in nb['cells'] if c.get('cell_type') == 'code')
```

## Соглашения

- Имя файла: `tests/test_Bxx.py`. Имя теста содержит ID инварианта: `test_inv_2_...`.
- Один инвариант — минимум один тест.
- Тест на одном занятии вместо корпуса — не покрытие; параметризуй по всем занятиям.
- Тест не должен требовать сети и внешних данных.
- Если инвариант нельзя проверить машинно — тестер фиксирует это в отчёте как
  непокрытый, а не пишет тест-тавтологию.

## Что уже есть

- `tests/test_meta_structure.py` — базовые структурные проверки корпуса Курса I (META-1…META-5:
  наличие ноутбуков и README, номер занятия в шапке). Создан в B01.
- `tests/test_B01.py` — навигация: нет старой нумерации, ссылки разрешаются, пути данных
  существуют, сайт собирается (INV-1…INV-11). INV-9 запускает `site/build_site.py`.
