# P1-07-3b — отчёт кодера C (DeepSeek Flash): перебазирование границы P1-06 на состояние после P1-07

Роль: кодер C. Решение lead: историческая граница P1-06 перебазируется на состояние после P1-07
(как раньше с test_P1_04/test_P1_05). База: `7ba1cab2` (P1-07-3). Коммит `P1-07-3b`, не push.

## Что сделано

`tests/p106_registry.json` (формат файла сохранён: `json.dumps(indent=0)` + CRLF):
- `lectures.02.cells[17]` (`PsZii5EdGQID`) — `sha256` → `f10b8aa03556a3b7b191b750c7152bfe77e73af5c62801645deef44173a9b2ae`,
  `changed: true` (ATX-заголовок `#### Non-inferiority Tests (тест не меньшей эффективности)`);
- `lectures.02.cells[32]` (`l02-delta-method`) — `sha256` → `9553a1f731b135db85469ff9e729da68ca163b2d1b9454a51e0b95488dd284ae`,
  `changed: true` (ATX-заголовки + `<details open>` блока дельта-метода);
- `lectures.02.changed` → `[17, 18, 22, 32, 35, 42, 48, 58, 66, 76, 84, 87, 92, 98, 102, 108, 112]`;
- `reading.lectures.l02.visible_sha256` = `reading.all.l02.visible_sha256` →
  `a9b5cdd9456c31594de050c69e21f574ba2d52b05447e7c65354af0e8a4e8983` (из пересобранного build_site:
  `site_build/env/data/l02.json`; то же значение даёт фикстура built_site в прогоне теста).
  Всего в лекциях сверено: только cell 17 и 32 отличаются от реестра.

`tests/test_P1_06.py`:
- `test_p106_p105_refs` — переписан под состояние P1-07: старых id ячеек (`PsZii5EdGQID`,
  `vis30-02-t-R-nEelZILGkU`) в `M-delta.md`/`K1.md` нет; ссылки — `{{ref.*}}` из `kit/refs.toml`
  (все id в таблице, lecture = 02), каждый заголовок из refs есть в markdown лекции 02, якорь
  `ni-test` = заголовок non-inferiority.
- `test_p106_practices_untouched` — переписан: исторический allowlist P1-06 (export.py, M-delta.md,
  K1.md, review) заменён на P1-07-скоуп — изменения practice-kit с BASE (`e5446387…`) лежат только
  в `practice-kit/kit/**`, `README.md`, кейсе `p1-clt-delta-ecom/**`, каркасе `p1-clt-delta/**`,
  review P1; папки практик П1–П7 в курсе по-прежнему не тронуты.
- Docstring модуля дополнен пометкой о перебазировании.

## Проверки

- `pytest tests/test_P1_06.py -m "not slow"` (до): 4 failed, 12 passed, 18 deselected —
  `test_p106_cells_registry`, `test_p106_reading_model_identical`, `test_p106_p105_refs`,
  `test_p106_practices_untouched`.
- `pytest tests/test_P1_06.py -m "not slow"` (после): **16 passed, 18 deselected** in 16.63s.
- Slow-сравнение л02: `pytest "tests/test_P1_06.py::test_p106_execute_lectures[02]" -m slow -q` →
  **1 passed** in 380.11s (0:06:20); changed-сет [17, 32] согласован — исполнение л02 без ошибок,
  неизменённые code-ячейки совпали с базой pre-p1-06 (лог `.course-tools/work/p107/p106-slow-l02.log`).

## Файлы коммита

`tests/p106_registry.json`, `tests/test_P1_06.py`, `reports/coder-P1-07-3b.md`.
