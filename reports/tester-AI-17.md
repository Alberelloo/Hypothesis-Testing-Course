# Тестер AI-17

Коммит 1253380 (feat/ai-impl). Окружение `.venv-tests`.

- `pytest -v tests/test_AI_17.py`: 30 passed (INV-1…INV-6 спеки). Рубрика AI-12 присутствует в рабочем дереве
  (неотслеженный `ai-track/cases/`), поэтому тесты, которые при её отсутствии пропускаются, исполнялись.
- `pytest -m "not slow" -k "core_untouched or no_pii_media"`: 31 passed.
- `git diff --name-status d74dd70..HEAD -- tests/`: не-A только `test_B13h.py`, `test_Q05.py` (ревизия INV-6 по DL-22,
  не из коммита AI-17; коммит добавляет только `tests/test_AI_17.py`).
- Сеть: `grep` по `ai-track/p4` — нет импортов socket/http/urllib/requests, ключей; ручной прогон с подменённым
  `socket.socket` отработал.
- End-to-end вручную: replay-транскрипт (source=replay, 6 реплик) -> `ReplayDialog` выдаёт `p5g-q-01`;
  `finalize.py` без `--summary` -> rc 0, `path=manual`, `summary_ref=null`, уровни по 5 критериям, без балла/вердикта;
  со сводкой и отличием уровня без `--reason` -> rc 2; без `--date` -> rc 2; `get_dialog("cloud")` ->
  `ExternalDependencyError` с «AI-36».
- Аудио в `ai-track`: нет.
