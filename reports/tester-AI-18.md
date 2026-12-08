# Тестер AI-18 (прогон ревьюера)

Коммит 9bd270d. Python: `/root/Hypothesis-Testing-Course/.venv-tests/bin/python`.

## Прогоны
- `pytest tests/test_AI_18.py` — 11 passed.
- `pytest -m "not slow" tests/test_AI_05.py test_AI_17.py test_AI_35.py test_AI_38.py test_AI_10.py` — 93 passed, 1 failed:
  `test_AI_10::test_inv1_composition_and_names` (`ai-track/variants/p4/key.py`) — не относится к AI-18 (отложено AI-24c в брифе).
- `test_AI_no_pii_media.py` — 3 passed. INV-6: изменённые тесты в `d74dd70..HEAD` — только `test_B13h`, `test_Q05` (DL-22), не AI-18.

## Независимые пробы (скрипт в scratchpad `rv/probe.py`)
- Промпт фикстуры 01 vs `fixtures/key/variant-key.json`: значения `reference`/`dgp_truth` в промпте не найдены
  (совпадает лишь общее `1.0`); подстроки `dgp_truth` нет. Слово `reference` в промпте есть — только в regex `grader_ref`
  внутри `output_schema` (см. замечание 1 ревью).
- `build_summary`: цифра в `rationale` → отказ; цифра в `inconsistencies[].what` → отказ (в тестах этого случая нет);
  `fields[99].claimed` → отказ; уровень 7 → отказ; юникод-цифры → отказ; слово «два» проходит (ограничение проверки).
- CLI replay с копией `pre_pilot` (1000/5000): оба `ok`, rc=0. С настоящим `pre_pilot`: 01 `ok`, 02 `budget_stop`,
  в stderr «PPA-15», rc=3.
- CLI manual: запросы записаны, `awaiting_manual`, rc=0; после кладки `response.json` — `ok`, сводка записана.
- `cloud-x` → отказ rc=2 с чек-листом; `--out`/`--ledger` в репозитории → rc=2.
- `finalize.py --summary <черновик батча>` → итог `ai_assisted`, `finalized_by = teacher` (человек); модуль AI-18 строки
  `finalized_by` не содержит.
- grep сетевых импортов/ключей в `analyst.py`, `batch.py`, `package.py`, `providers.py` — пусто.
- `max_output_tokens` в запросе = 1200 = `ppa_23.value`.
