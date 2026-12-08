# Отчёт тестера AI-05 (прогон ревьюера)

Коммит 620fa17, ветка feat/ai-impl, Python 3.12.3, pytest 9.2.0, `.venv-tests`.

## Инвариант → тест → результат

| Инвариант | Тест (`tests/test_AI_05.py`) | Результат |
|---|---|---|
| AI05-INV-1 каталог схем, примеры | `test_inv1_ten_schemas_valid_and_closed`, `test_inv1_examples_behave_as_named`, `test_inv1_readme_has_table_and_synthetic_note` | PASSED |
| AI05-INV-2 (INV-2: нет seed/truth/reference/expected) | `test_inv2_task_has_no_secret_keys` | PASSED |
| AI05-INV-3 (INV-7/10/11/1) | `test_inv3_grader_report_has_no_grade_time_path`, `test_inv3_p4_summary_rules`, `test_inv3_p4_final_rules` | PASSED |
| AI05-INV-4 пины | `test_inv4_requirements_pinned_as_tests_env` (замыкание зависимостей строгое: пины = замыкание, в обе стороны) | PASSED |
| AI05-INV-5 PPA, DL-07, загрузчик | `test_inv5_pre_pilot_toml`, `test_inv5_selfcheck_missing_section_detected`, `test_inv5_loader` | PASSED |
| AI05-INV-6 нет калибровочных чисел в коде | `test_inv6_no_hardcoded_calibration`, `test_inv6_selfcheck` | PASSED |
| AI05-INV-7 P2-контракт | `test_inv7_bank_questions_valid_and_ids_unique` | PASSED |

## Логи

```
tests/test_AI_05.py ... 14 passed in 0.34s
pytest -q -m "not slow" tests/test_AI_core_untouched.py tests/test_B14a.py tests/test_meta_structure.py
  180 passed, 2 deselected in 17.50s
python site/build_site.py -> lessons: 24, playbook pages: 5, bank pages: 9 (без ошибок)
git diff --name-status d74dd70..HEAD -- tests/ | grep -v '^A' -> пусто (INV-6 процесса соблюдён)
```

В рабочем дереве есть чужие незакоммиченные изменения (bank/*.md, specs/AI-03, AI-39, tests/test_AI_39.py) — не относятся к коммиту 620fa17.

## Замечания к тестам

- `test_inv6_no_hardcoded_calibration` сейчас просматривает 0 `.py` файлов вне `config/` (спека это допускает); не тавтологичен: `test_inv6_selfcheck` ловит `x = 0.7` во временном файле и подтверждает исключение `config/`.
- `test_inv5_pre_pilot_toml` сверку с реестром пропускает (файла в этой ветке нет); проверено вручную по снимку реестра: значения всех 20 строк совпадают.
