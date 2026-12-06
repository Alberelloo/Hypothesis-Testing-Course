# coder-V15

Изменено:
- tests/test_Q15.py: `Q15_REV`, `rev_text`, `resolve`, `PAIRS` с ключами (id для 05/16, anchor `def explore_power(` для 02/34); INV-4 по ключам; `test_inv_4_keys_match_q15_indices`; 4 детектора (interact удалён, дубль anchor, markdown, сдвиг индекса).
- tests/test_Q30.py: `_inv2_rev()` (env `Q30_INV2_REV`), INV-2 на INV2_REV, детектор `test_inv_2_detector_head_drift_is_red`.
- tests/test_V6.py: `RED_SPECS`, `_is_red_spec`, проверка спецификации цвета; тест под `seaborn.set_color_codes("deep")` с восстановлением; детектор blue/C0.
- tests/README.md: строка «История правок: V15», уточнена строка описания test_Q15.py; подраздел Q15 не тронут.

Прогон (не-slow, </dev/null): три файла 52 passed; вместе с tests/test_B0*.py 843 passed, 2 skipped. Полный корпус не гонялся.
Отступлений от спеки нет; непокрытого нет. Бэклог/PROGRESS не трогались.

## Круг 2
Решение формана 2: в `test_V6::test_inv_4_p1_fit_line_red_under_seaborn_color_codes` предусловие `colors["r"] != saved` заменено на «после `set_color_codes("deep")` `colors["r"]` равен `seaborn.color_palette("deep")[3]`» (не зависит от предшествующего состояния). Проверка цвета и восстановление прежние.
Прогон: `pytest tests/test_V8.py tests/test_V6.py -m "not slow"` — 37 passed (test_V8 до test_V6 вызывает `sns.set_theme`); отдельно test_V6 — 27 passed.
