# Отчёт кодера: Q07

**Спека:** `specs/Q07.md`. **BASE:** 313a465 (в П4 есть `q06-p4-ni-min`).

## Изменено
- `1. Дизайн и анализ экспериментов/П4. Последовательное тестирование/practice.ipynb`, только `cell-087`:
  R1 — строка «Взглядов мало…» теперь `**GST**` без Бонферрони; R2 — после строки «Малый трафик…» и пустой
  строки вставлены строка-сноска (0.578 против 0.777, 10 взглядов, MDE, лекция 09) и `"\n"`. Diff: 3 добавлено, 1 удалено.
- `docs/decisions/0025-q07-p4-bonferroni.md` — ADR (гибрид, цитата чисел вместо Q-INV-C, без гиперссылки, закрытие D2 ADR 0020).
- `docs/PROGRESS.md` — строка Q07 (code), кандидат П4 `cell-010` (P2), шапка.
- `IMPROVEMENT-BACKLOG.md` — статус Q07: code.

## Проверки перед правкой
- Файл BASE равен `json.dumps(nb, indent=1, ensure_ascii=False) + "\n"`; old-строки R1 и R2 встречаются по одному разу, обе в `cell-087`.
- Вывод `gen039` лекции 09: Бонферрони 0.578, GST O'Brien-Fleming 0.777 (столбец «Эффект = MDE»); `looks_share = np.arange(1, 11) / 10`.

## Не удалось / не покрыто
Нет. Тесты `tests/test_Q07.py` пишет тестер. `test_Q06` не правился.

## Прогоны
- `pytest -q -m "not slow"` по test_B04, B06c, B16, B15a, B18, B12bank, Q06 (на диске, не закоммичен), прочим тестам с «П4» (B01, B02, B03, B06b, B07a, B08, B10a, B15b, B15c, B17a–c, B29, meta_structure, Q01–Q03): 1539 passed, 2 skipped, 25 deselected. test_Q06 зелёный.
- `python3 site/build_site.py`: exit 0 (lessons 29, playbook 5, bank 7).
