# Тестер AI-28 (прогон ревьюера)

Коммит `5f17264` (ветка `feat/ai-impl`, `/root/hyp-ai-impl`), интерпретатор
`/root/Hypothesis-Testing-Course/.venv-tests/bin/python` (Python 3.12.3, pytest 9.2.0). Спека — `specs/AI-28.md`.
В рабочем дереве лежат чужие незакоммиченные правки AI-30 (`ai-track/variants/p4/*`, `specs/AI-30.md`,
`tests/test_AI_30.py`). На AI-28 они не влияют.

Все сквозные прогоны идут **на синтетической панели** (`synthetic_rossmann.write(dir, seed=7)`), а не на данных курса
(DL-05, DL-16).

## Прогоны

| Команда | Итог | Время |
|---|---|---|
| `pytest -v -s tests/test_AI_28.py tests/test_AI_12.py` (включая slow) | **39 passed** (AI-28: 18, AI-12: 21), 0 failed, 0 skipped | 33.5 с |
| `pytest -q -m "not slow" tests/test_AI_05.py … test_AI_09.py tests/test_AI_27a.py tests/test_AI_27b.py tests/test_AI_core_untouched.py tests/test_Q05.py tests/test_AI_10.py` | 207 passed, 5 deselected, **1 failed** — это известный внешний `test_AI_10::test_inv1_composition_and_names` (`variants/p4/key.py`), к AI-28 не относится | 96.9 с |
| `pytest -q -m "not slow" tests/test_AI_04b_detectors.py` (INV-13, критерий 5) | 6 passed | 0.5 с |

Вывод тестов (лог):

```
v-1f843dfaa0d9 check_key: []; поля: ['naive_did_effect', 'naive_did_se', 'placebo_effect', 'placebo_se', 'did_matched_effect', 'synth_effect', 'yoy_effect', 'yoy_se']
panel_entries: [('data/train.csv', 282600), ('data/store.csv', 300)]
AI28-INV-3: ссылок на ячейки: 29
константы первой пары: ({'1.83', '12', '40'}, {'04.05', '2015-05-04', '02.02', '04.05.2015', '02.02.2015', '2015-02-02'})
AI28-INV-4 v-1f843dfaa0d9 (синтетическая панель): ноутбук 2.6 с, correct 3.9 с, naive-yoy 3.7 с; misconception_id yoy_effect = None
AI28-INV-5: просмотрено файлов: 887
AI28-INV-5: проверено строк значений: 34, файлов кейса: 6
AI28-INV-6: синтетическая панель, наибольший файл 7.2 МиБ
мост: [('Отбор `good` и пул первой волны', '`cell-011`, `cell-012`, `cell-041`'), ('Δ магазина и одно наблюдение на магазин ', '`cell-004`, `cell-019`, `cell-044`'), ('Порог окупаемости `BREAKEVEN`', '`cell-057`')]
раздаваемых файлов: 14 фикстурных решений: 2
```

## Инвариант → тест → результат

| Инвариант | Тесты (`tests/test_AI_28.py`) | Результат |
|---|---|---|
| AI28-INV-1 (критерий 1) | `test_inv1_make_task_valid_and_key_fits[v-1f843dfaa0d9]`: схема `task`, `check_key == []`, поля = 8 полей кейса ⊆ `reference`, без `adv_*`, без `mc`, метод и единица совпадают с `K.REFERENCE`. `test_inv1_panel_entries`: на реальном `panel.toml` получаем `ValueError`, на заполненной копии записи совпадают с синтетикой, `rows = 0` или пустой sha256 дают `ValueError` | PASS |
| AI28-INV-2 (критерий 2) | `test_inv2_case_errors_empty`, `test_inv2_contents` (шаблон, 6 `required_checks` = чек-лист `task.md`, честное ограничение дословно, обязательные фразы и разделы `teacher.md`, рубрика из 5 критериев с ключевым `p3g-selection`, перечисления `decisions`), `test_inv2_detector` (усечённая фраза и неверный тип допуска ловятся) | PASS |
| AI28-INV-3 (критерий 3) | `test_inv3_cell_refs_exist_and_code` (29 ссылок, все ведут на code-ячейки), `test_inv3_no_first_pair_constants_in_task_md` (PRE_WEEKS, BUSINESS_SIZE, BREAKEVEN, даты WAVE* в трёх форматах, с проверкой детектора), `test_inv3_field_cell_unit_table` (строка `return` дословно взята из указанной ячейки, единица = `K.EFFECT_UNIT`) | PASS |
| AI28-INV-4 (критерий 4, slow) | `test_inv4_end_to_end[v-1f843dfaa0d9]`: сокет подменён и в pytest, и в подпроцессе грейдера. Значения correct-решения **точно** совпадают с исполнением ячеек ноутбука (`run_candidate`) и с `reference` ключа. correct даёт `all_passed`; naive-yoy даёт `fail` только у `yoy_effect`, `misconception_id = None` (`known_errors.toml` пуст), статус не `all_passed` | PASS |
| AI28-INV-5 (критерий 5) | `test_inv5_p3_untouched` (`git diff d74dd70` по ноутбуку и README П3 пуст), `test_inv5_no_panel_in_repo` (в `git ls-files` нет `train.csv`/`store.csv`; первая строка ни одного из 887 файлов не совпадает с заголовком Rossmann), `test_inv5_no_panel_header_detector`, `test_inv5_no_reference_values_in_case_files` | PASS |
| AI28-INV-6 (критерий 6) | `test_inv6_case_toml_and_texts` (`panel_mode`, `gitignore.local`, лимит со ссылкой на docs.github.com, заголовки «Режим commit»/«Режим local», строка о режиме, ссылка на правила соревнования и handle, пункт «репозиторий группы приватный» с AI-32/AI-36, `check_panel_size` при пределах ниже и выше размера), `test_inv6_mode_switch_without_code` (`commit` → `local` в копии: тот же `task`, другой фрагмент `.gitignore`, `.py` не изменены, `both` даёт `ValueError`) | PASS |
| AI28-INV-7 (критерий 7) | `test_inv7_bridge_table` (3 строки, ячейки ⊆ code-ячейкам до `b15-session-break`, поля ⊆ кейсу или «—»), `test_inv7_distributed_set_clean` (раздаваемые файлы и `task.json` без фикстур и `reference`, пометка README фикстуры), `test_inv7_detector` | PASS |

## Дополнительные ручные проверки

- `git show --stat 5f17264`: коммит трогает только пути из «Границ» спеки и одну строку `docs/PROGRESS.md`. В `tests/` добавлен
  только `tests/test_AI_28.py` (A). Пометка M у `test_B13h.py`/`test_Q05.py` в `d74dd70..HEAD` пришла из `a3b29f1` (DL-22), а не из этого коммита.
- `common.py`: дифф только добавляет код. В `case_errors` заменена одна проверка: фраза берётся из `HONEST_PHRASES.get(case_dir.name, HONEST_PHRASE)`,
  для `p5-group` по-прежнему используется `HONEST_PHRASE`. AI-12: 21/21 PASS.
- Фикстуры `correct` и `naive-yoy` отличаются ровно одной строкой (`yoy_effect` = `est["naive"]["effect"]`) и докстрингом.
  Пометка «ФИКСТУРА … не раздаётся студентам» есть в обоих `solution.py` и в первой строке README.
