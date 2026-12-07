# Тестер AI-09 (прогон ревьюера)

Коммит: 72f920c. Python: `/root/Hypothesis-Testing-Course/.venv-tests/bin/python`. Рабочее дерево на момент прогона
содержало чужие незакоммиченные правки `ai-track/grader/_runner.py` (круг AI-08) — тесты шли на них.

## Прогоны

- `pytest -v tests/test_AI_09.py`: **30 passed** (21.7 с; лимит файла 45 с соблюдён, `slow` не нужен).
- `pytest -q -m "not slow" tests/test_AI_05.py … test_AI_08.py tests/test_AI_core_untouched.py`: **102 passed** (23.9 с).
- INV-6: `git diff --name-status d74dd70..72f920c -- tests/` — только `A` (`test_AI_07.py`, `test_AI_08.py` добавлены в
  этой ветке, правка их допустима).
- Объём коммита: только `ai-track/grader/*`, `tests/test_AI_0{7,8,9}.py`, `docs/PROGRESS.md` — в границах спеки.

## CLI на 5 сдачах фикстуры (`cwd = ai-track`, `</dev/null`)

| Сдача | Код | stdout | summary | manifest |
|---|---|---|---|---|
| correct | 0 | `report: all_passed` | 7/7 all_passed | 7/7 all_passed |
| wrong-number | 0 | `report: some_failed` | 5/7 | 5/7 |
| wrong-method | 0 | `report: some_failed` | 6/7, `t_stat` → `MC-fixture-2b` | 6/7 |
| nondeterministic | 0 | `report: some_failed` | 0/1 | 0/1 |
| bad-format | 0 | `report: invalid` | 0/0 | 0/0 |

Допуск `perm_p` в отчёте `correct`: `0.04522826549846899` = `4·√2·0.007995303308818247` (пересчитано независимо).
`mcse` фикстуры = `√(0.1505·0.8495/2000)` — согласован с `mc.reps`. В студенческом отчёте `reference` нет,
у MC-допуска `value` скрыт (DL-14).

## Покрытие критериев и инвариантов

| Критерий / INV | Тест |
|---|---|
| 1, AI09-INV-1 | `test_inv1_manifest[×5]` (схема full и student, validate/execute/summary/checks/поля, порядок полей) |
| 2, AI09-INV-2 | `test_inv2_reference_is_estimate` |
| 3 (а)(б)(в), AI09-INV-3 | `test_inv3a_k_changes_verdict`, `test_inv3b_rel_changes_verdict`, `test_inv3c_kind_abs_rejected` (копия toml в `tmp_path`, кеш `execute` `scope="module"`) |
| 4, AI09-INV-4 | `test_inv4_bad_key[×9]` (все 8 случаев спеки + чужое поле `known_errors`), `test_inv4_good_key[×3]`, `test_inv4_grade_and_cli_refuse_bad_key` (grade → `GraderInputError`; CLI код 2, файлов нет) |
| 5, AI09-INV-5 | `test_inv5_consistency_vs_correctness` |
| 6, AI09-INV-1 | `test_inv1_bytes_repeat_without_network` (5 сдач, `socket.socket` подменён), `test_inv1_cli_twice` |
| 7, AI09-INV-1 | `test_inv1_no_leaks_no_grade` (копии предикатов AI07-INV-3/4), `re.search(r"\d", stdout)` в `test_inv1_cli_twice` |
| 8, AI09-INV-3 | `test_inv3_no_numeric_literals_in_compare` (ast: `{0, 1, 2}`), `test_inv3_ppa_names_only_in_config` (по `*.py`; README по спеке обязан содержать `ppa_09.value`) |
| 9, AI09-INV-6 | `test_inv6_readme_tolerances` (заголовок, 5 строк, столбец источника, три обязательные строки) |
| — | `test_inv1_cli_bad_args` (sha не HEX40, нет аргументов → код 2, файлов нет) |

## Дополнительные проверки ревьюера (скрипт `/tmp/claude-0/s/784499173140/scratchpad/ai09_probe.py`, в репозиторий не добавлялся)

| Ключ (копия фикстуры) | `check_key` | `pipeline.grade` / CLI |
|---|---|---|
| `diff_mean.mean_diff.value = NaN` | `[]` | `ValueError: Out of range float values are not JSON compliant: nan`; CLI — трейсбек, **код 1**, файлов нет |
| `diff_mean.mean_diff.value = Infinity` | `[]` | то же, `ValueError` (inf) |
| `perm_p` (доля) `value = NaN` | ошибка «вне (0, 1)» | `GraderInputError` — верно |
| `perm_p` (доля) `mcse = NaN` | ошибка «конечный mcse» | `GraderInputError` — верно |
| `perm_p`, `unit = "у.е."`, `value = Infinity` | `[]` (`mcse ≤ \|inf\|` истинно) | дошло бы до `ValueError` при сериализации |
| `known_errors[0].value = NaN` | `[]` | `all_passed` — запись молча никогда не срабатывает |
| `known_errors[0].value = Infinity` (поле `t_stat`, не-MC) | `[]` | на `wrong-number`: `t_stat` → `fail`, **`misconception_id = MC-fixture-2b`** (манифест: `null`) — ложный диагноз молча попадает в отчёт: `\|x − inf\| = inf ≤ ρ·inf = inf` |

`json.loads` принимает литералы `NaN`/`Infinity` и переполнение (`1e999` → `inf`); схема `variant-key` (jsonschema
`type: number`) их не отсекает.
