# Тест-отчёт AI-10

## Прогон
- `pytest -v tests/test_AI_10.py`: 13 passed (AI10-INV-1…5).
- not slow: test_AI_05/06/07/09, test_AI_core_untouched, test_AI_no_pii_media: 118 passed.
- INV-6: `git diff --name-status d74dd70..HEAD -- tests/` — только `A`; `.github/` курса не менялся (пусто).
- `*.ipynb` в `ai-track/`: нет.

## Дополнительные проверки (вне тестов спеки; скрипт — scratchpad rv10/adv.py)
Сборки «репозитория студента» на фикстурах + 8 видов неверной сдачи, лог сверен с repr/.6g всех эталонов и dgp_truth:
| случай | код | утечка эталона |
|---|---|---|
| заявленное значение подменено (x1.5) | 1, `consistency: fail: diff_mean заявлено … получено …` | `получено` = значение, посчитанное кодом самого студента (верный код -> совпадает с эталоном; спека прямо требует эту строку); из ключа не читается |
| wrong-method | 1, `field t_stat: method not allowed` | нет |
| nondeterministic | 0 | нет |
| results.json битый JSON | 1, `unreadable` | нет |
| решение печатает и падает | 1, `error FileNotFoundError`; вывод решения не пробрасывается | нет |
| нет solution.py / task.json / data | 1 | нет |
Workflow: только в `ai-track/template/.github/workflows/`, `secrets.*` нет, `permissions: contents: read`, actions = checkout@v4, setup-python@v5 (допустимо по спеке; сеть только их).
`.gitignore` проверен поведением git (тест 3). Копии (схема побайтно, rel_tol/timeout_s/contract_versions, пины) сверяются тестом 5; рассинхрон ловится (сравнение по значениям из pre_pilot.toml и grader).
