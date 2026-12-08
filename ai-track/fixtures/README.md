# СИНТЕТИЧЕСКАЯ ФИКСТУРА ГРЕЙДЕРА — не ключ варианта, не данные студентов

Один синтетический вариант с известной истиной и пять сдач с заранее задуманными вердиктами — для тестов грейдера
(AI-07…AI-09) и smoke (AI-10) без сети, без настоящих ключей и без данных студентов (ADR 0033 INV-1, INV-2).
Спека: `specs/AI-06.md`. Форматы — схемы `ai-track/contracts/` (AI-05). Метка синтетичности живёт только здесь
и в именах (`fixture-…`, `r-fixture…`, `MC-fixture-…`): полей вне схем AI-05 в файлах нет.

## Правило зерна

- Данные: зерно `s` — **первое `s ≥ 990001`**, на котором все самопроверки ключа (`key.self_checks`) истинны;
  перебор не более 1000 зёрен, иначе сборщик падает. Найдено **`s = 990001`** (то же число — в
  `key/variant-key.json` → `generator.seed`, `registry.csv`, `manifest.json`).
- Эталон перестановочного p-value: зерно `s + 1`.
- «Студент» в верных решениях: зерно `11` (значение по умолчанию параметра `seed` функции `run`).
- Эталон `perm_p` считается ровно с `R = mc.reps` задачи (`reps = 2000`, DL-13); `mcse = sqrt(p·(1 − p) / R)`.
- `generator.commit` нулевой: синтетическая фикстура, коммита генератора нет.

Эталоны — **оценки на выданных данных** (ADR 0033 D3.4), посчитанные по перечитанному `groups.csv`; параметр
DGP `theta` хранится только в `dgp_truth` и с эталоном `diff_mean` не совпадает (самопроверка
`estimate_differs_from_theta`).

## Состав

| Путь | Кто пишет | Что это |
|---|---|---|
| `build_fixtures.py` | руками | детерминированный сборщик |
| `variant/task.json`, `variant/data/groups.csv` | сборщик | контракт задачи и данные (260 строк: A — 200, B — 60) |
| `key/variant-key.json` | сборщик | ключ: эталоны, `known_errors`, самопроверки |
| `registry.csv` | сборщик | реестр: заголовок + 1 строка |
| `manifest.json` | сборщик | сдачи, метаданные, ожидаемые вердикты |
| `submissions/<имя>/src/solution.py` | руками | решения |
| `submissions/<имя>/results.json` | сборщик | заявленные результаты |

## Сдачи и ожидаемые вердикты

| Сдача | Ошибка | validate | execute | summary | checks [всего, пройдено] | поля |
|---|---|---|---|---|---|---|
| `correct` | нет | ok | ok | all_passed | [7, 7] | все ok |
| `wrong-number` | среднее B = `sum(x_B) / (n_B + 1)` в `diff_mean` и `t_stat` | ok | ok | some_failed | [7, 5] | `diff_mean`, `t_stat` — fail (без ID заблуждения); `perm_p` — ok |
| `wrong-method` | `t_stat` — t с объединённой дисперсией (`student_pooled`) | ok | ok | some_failed | [7, 6] | `t_stat` — fail, `MC-fixture-2b` |
| `nondeterministic` | `perm_p` без зерна; `decisions.sample_id` из генератора без зерна | ok | nondeterministic | some_failed | [1, 0] | — |
| `bad-format` | код = `correct`; в `results.json` `values.diff_mean.value` — строка | invalid | skipped | invalid | [0, 0] | — |

Правило счёта: `checks_total = 1` (execute) `+ Σ_полей (1 за consistency + 1 за correctness, если она не
not_checked)`; при `invalid` — 0; при execute ≠ ok — 1.

`results.json` сдач `nondeterministic` и `bad-format` их код не запускает: они собраны из вывода `correct`.

## Условия применимости ожиданий

Ожидания манифеста верны при `ppa_09.kind = "rel"`, `ppa_09.value < 1e-3` и `ppa_10.k ≥ 2` в
`ai-track/config/pre_pilot.toml`: неверные числа `wrong-number` отстоят от эталона не меньше чем на 0.1 %
(`wrong_number_far`), а p-value верного решения отстоит от эталона не больше чем на `2·√2·MCSE`
(`correct_mc_close`). При других значениях допусков ожидания не гарантированы. Эти запасы — свойство фикстуры,
а не правило грейдера.

## Пересборка

```bash
.venv-tests/bin/python ai-track/fixtures/build_fixtures.py           # пересобрать на месте
.venv-tests/bin/python ai-track/fixtures/build_fixtures.py --check   # сравнить пересборку с закоммиченным (код 1 при расхождении)
```

Побайтность зависит от версий numpy/pandas — сравнивать только в окружении `.venv-tests` (ADR 0028).
