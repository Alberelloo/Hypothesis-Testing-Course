# Отчёт кодера · B14a

Спека: `specs/B14a.md`. Скиллы: `lecture-authoring`, `stats-review`. ADR: `docs/decisions/0014-b14-portable-functions.md`.

## Что изменено

| Файл | Суть |
|---|---|
| `docs/decisions/0014-b14-portable-functions.md` | Новый ADR: D1 контракт `EffectResult` и правило «одинаковый текст класса во всех лекциях», D2 самодостаточность `b14-func`, D3 добавление вместо переписывания, D4 свёртка (`source_hidden` + `cellView: form` + `# @title` + `hide-input` → `<details>` и `remove_tag_config` на сайте), D5 декомпозиция B14a/B14b |
| `02 …/lecture.ipynb` | Вставлено 6 ячеек `b14-func-md`, `b14-func`, `b14-demo`, `b14-check`, `b14-plot`, `b14-demo-md` перед `### Проверка корректности критерия` (индексы 76–81). У ячеек и `metadata.id`, и поле верхнего уровня `id` (в 02 оно уже есть у ячеек B12a). Других изменений нет: дифф только `+`, список ячеек без `b14-*` совпадает с исходным по `json`-равенству (проверено при вставке) |
| `05 …/lecture.ipynb` | Те же 6 ячеек перед `### [Predictive CUPED]` (индексы 55–60); только `metadata.id` (полей верхнего уровня `id` в 05 нет). Остальное без изменений |
| `site/build_site.py` | `hidden_code_to_details`: перед code-ячейкой с тегом `hide-input` вставляется md-ячейка `<details>\n<summary>Код графика (нажмите, чтобы раскрыть)</summary>…` с кодом без `# @title`; в `mkdocs.yml` плагину `mkdocs-jupyter` добавлен `remove_tag_config: {remove_input_tags: [hide-input]}`. Обработка `solution` не тронута |
| `IMPROVEMENT-BACKLOG.md` | У B14 строка статуса с декомпозицией B14a (code) / B14b (todo) |
| `docs/PROGRESS.md` | Запись B14a в «Сейчас в работе» (сверка, снятый риск), B14b — todo; кандидаты из B14a |
| `specs/B14a.md`, `reports/coder-B14a.md` | Спека архитектора и этот отчёт (как в B11/B12a — в коммите реализации) |

Ноутбуки правились через `json`: до вставки проверено, что `json.dumps(nb, ensure_ascii=False, indent=k) + "\n"`
воспроизводит файл байт в байт (02: `indent=1`, 05: `indent=2`); тем же способом записаны.

## Функции

- `compare_groups(df, group_col, value_col, control, treatment, *, method='welch', conf_level=0.95, n_resamples=2_000, seed=0) -> EffectResult` (02 — welch / z / bootstrap; 05 — урезанная, только welch, остальные методы → `ValueError` со ссылкой на 02, сигнатура та же).
- `cuped(df, group_col, value_col, covariate_col, control, treatment, *, conf_level=0.95) -> EffectResult` (05): k̂ = Σ(x−x̄)(y−ȳ)/Σ(x−x̄)² и x̄ по обеим группам (как `calculate_theta`/`apply_cuped`), Y′ = Y − k̂(X − X̄), Уэлч на Y′; `details = {'cuped_coef', 'variance_reduction'}`, `variance_reduction = 1 − Var(Y′)/Var(Y)` по обеим группам.
- `details` у welch — `{'df': ν}`, у z — `{}`, у bootstrap — `{'n_resamples', 'seed'}`.
- Бутстреп повторяет `bootstrap_compare_means` построчно, порядок вызовов генератора: CI — test, control; null — test, control.
- Класс `EffectResult` и приватные `_check_conf_level`, `_two_groups`, `_welch` текстуально одинаковы в 02 и 05 (`ast.get_source_segment` класса совпадает).
- В `b14-func` нет `plt`, `sns`, `matplotlib`, `ipywidgets`, `display`, `print`; ключа `theta` нет. Каждая ячейка `b14-func` отдельно исполняется `python -I` (код 0) и работает на DataFrame с метками `0/1`, третьей группой и другими именами колонок.

## Числа сверки (выводы ячеек, ноутбуки исполнены nbclient, `.venv-tests`: numpy 2.4.6, scipy 1.18.1, pandas 3.1.1)

**02** (лог `default_rng(14)`, логнормальная выручка, 2000 на группу; истинная разница средних генератора 92.70):

| method | estimate | ci_low | ci_high | p_value |
|---|---|---|---|---|
| welch | 217.08 | 72.17 | 362.00 | 0.0033 |
| z | 217.08 | 72.21 | 361.96 | 0.0033 |
| bootstrap | 217.08 | 68.74 | 357.11 | 0.0045 |

`b14-check`: welch оценка/p = `two_sample_t_test` (217.083783 / 0.003334, rtol 1e-10); z = `two_sample_z_test(pop_std=None)` (0.003315; rtol 1e-10, atol 1e-12 — у лекции `2·(1 − cdf)`, у функции `2·sf`); bootstrap = `bootstrap_compare_means(seed=14)` (CI 68.742815…357.112077, p 0.004498) — проверено и точное равенство `==` вне ноутбука. Последняя строка — `B14 сверка с лекцией: OK`.

**05** (массивы `y_c_one, x_c_one, y_t_one, x_t_one` ячейки `0c1027c41436`; имена подтверждены, ниже по ноутбуку не переопределяются):

| method | estimate | ci_low | ci_high | ci_width | p_value |
|---|---|---|---|---|---|
| welch | 50.27 | 23.77 | 76.77 | 53.00 | 0.0002 |
| cuped | 36.88 | 18.17 | 55.58 | 37.41 | 0.0001 |

`cuped_coef` 0.713, `variance_reduction` 0.501 (ρ² генератора 0.490), ширина ×0.706 = √(1 − variance_reduction) 0.706; разрыв `revenue_pre` B − A 18.78, welch − cuped_coef × разрыв = 36.88. `b14-check`: `cuped` 36.876469 = `cuped_t_one.mean() − cuped_c_one.mean()` (rtol 1e-9; совпадает с уже напечатанным в лекции «Эффект по CUPED: 36.876»), p 0.000114088 = Уэлч на CUPED-метрике `apply_cuped` (rtol 1e-9), p без CUPED 0.000204573 = `ttest_ind` (rtol 1e-10). `B14 сверка с лекцией: OK`.

Все числа в `b14-func-md`/`b14-demo-md` взяты из этих выводов (проверено скриптом: без LaTeX, кода в бэктиках и номеров занятий чисел вне выводов нет).

## Свёртка и сайт

- `b14-plot`: `metadata = {cellView: "form", id, jupyter: {source_hidden: true}, tags: ["hide-input"]}`, первая строка `# @title Код графика`, вывод `image/png` сохранён.
- `remove_tag_config` поддержан: есть в `mkdocs-jupyter` 0.25.0 (минимум `site/requirements.txt`) и 0.27.0. Локально (отдельный venv в scratch, `pip install -r site/requirements.txt`) `mkdocs build -f site_build/mkdocs.yml` — код 0; на страницах `l02`, `l05` `def plot_effects` встречается 1 раз — внутри `<details>`; исходник ячейки `b14-plot` убран, график на месте. Риск из спеки снят; в ADR записано как проверенное, а не как открытый риск.

## Проверки

- `.venv-tests/bin/pytest tests/ -q -m "not slow"` — 1406 passed, 2 skipped, 13 deselected.
- `python3 site/build_site.py` — код 0 (`lessons: 29`).

## Отступления от спеки (с обоснованием)

1. **`metadata.cellView = "form"` у `b14-plot`** — в спеке не перечислен. Без него Colab не сворачивает ячейку (критерий приёмки 5 «свёрнута в Jupyter/Colab»); тот же набор уже у ячеек-решений семинаров (П7). Записано в ADR 0014 D4. Требования спеки (source_hidden, tag, `# @title`) выполнены.
2. **Пропуск в колонке группы → `ValueError`.** Спека: «NaN в используемых колонках (не выбрасывать молча)» и «строки других групп игнорируются». Колонка группы используется; строка с пропуском в ней не «другая группа», а неизвестная — молча отбросить её значило бы нарушить первое правило. Пропуски в `value_col`/`covariate_col` проверяются только в строках control/treatment (строки третьей группы игнорируются целиком). ADR 0014 D2.
3. **`b14-check` 05 проверяет больше одной величины** — кроме оценки (требование спеки) ещё p-value CUPED против Уэлча на `apply_cuped`-метрике и p-value без CUPED против `ttest_ind`: это подкрепляет фразу md «p-value совпадает».
4. **В `b14-demo` 02 добавлена строка «истинный эффект генератора» (92.70)**, в 05 — разрыв `revenue_pre` и тождество welch − k·разрыв = cuped: без них интерпретация в md («оценка далеко от истины, интервал её накрывает»; «почему оценки CUPED и без него разные») опиралась бы на числа не из вывода. Параметры генератора и seed выбраны до запуска и не подбирались. В 05 `0.7 ** 2` — литерал ρ из `generate_metric_covariate(..., 0.7)` ячейки `0c1027c41436` (комментарий в коде).
5. **Окружение:** в `.venv-tests` доустановлен `scikit-learn` 1.9.1 — лекция 05 импортирует его в первой ячейке, без него ноутбук не исполняется (нужно и тестеру для slow INV-4). Глобально ничего не ставилось; зависимость курса не новая.

## Непокрытое / для тестера

- `tests/test_B14a.py` и строку в `tests/README.md` пишет тестер (по распределению ролей).
- Slow-исполнение 02/05 через nbclient на этой машине (2 ядра, 4 ГБ) при параллельном запуске двух ноутбуков дважды замирало на ячейке 11 лекции 05 (ядро в `ep_poll`, без CPU); последовательный запуск проходит (05 — ≈1 мин, 02 — ≈3 мин). Не `MPLBACKEND=Agg` — для сохранения `image/png` исполнялось с inline-бэкендом.
- Статус B14 в бэклоге — «B14a — code»; на «done» переводит форман после PASS.
