# P1-08-5 — отчёт кодера B2 (DeepSeek Flash): малый ревью-круг — заголовки K2 по интервалу, подписи K3, `dists.metrics`, рубрики-глаголы

Роль: кодер B2. Малый круг по FAIL ревьюера P1-08 (замечания З-1, З-2, З-3 и заголовок K2 по
интервалу). База — `a2173013` (отчёт тестера P1-08), не push. Скиллы: `lecture-authoring`,
`stats-review`, `visual-design`.

## Что сделано

1. **K2 «Метрики в группах»: заголовок-вывод — по интервалу эффекта, а не по знаку разницы точек
   (обязательное).** В `solution/K2.py` добавлена `_interval_verdict(lo, hi)` → «интервал выше нуля» /
   «интервал ниже нуля» / «интервал накрывает ноль». У панели `dists["metrics"]` — поля `effect_lo`,
   `effect_hi`, `verdict`, `headline = title + ": " + verdict`; `ax.set_title(panel["headline"])` для
   всех трёх панелей. Границы — из K1: конверсия `conv_ci_lo..conv_ci_hi`; регистрации
   `reg_effect ± ci_half_reg`; средний чек `aov_ci_lo..aov_ci_hi`. Новых ключей реестра нет.
   Canonical 5101: «Конверсия в первый заказ: интервал выше нуля», «Доля регистраций: интервал
   накрывает ноль», «Средний чек первого заказа: интервал накрывает ноль» (раньше у регистраций было
   «B выше A»). На 5105 — те же три формулировки.
   `check/K2.py::figure_metric_distributions`: ассёрты `effect_lo/effect_hi` = границам K1, `verdict`
   = выводу по интервалу, `headline == title + ": " + verdict`; отдельно — что старых «B выше A»/
   «A выше B» в заголовках нет.
   **K3-полоса не тронута** — там вердикт уже считался по интервалу.

2. **K3: подписи последних точек не накладываются (З-3).** В `solution/K3.py` фиксированные
   `off_y = +7/−14` заменены на выбор стороны по взаимному порядку последних значений: большая из
   двух точек подписывается над точкой (`va="bottom"`, `xytext=(6, 6)`), меньшая — под ней
   (`va="top"`, `xytext=(6, −6)`); при равенстве A — сверху, B — снизу. Подписи всегда расходятся в
   разные стороны, зазор ≥ 12 pt даже при совпадающих значениях.
   Проверка рендером (`verify_r5.py`, `verify_r5.log`): для всех 6 осей сетки 3×2 попарное пересечение
   `get_window_extent` двух подписей — **0** на 5101, на 5103→5105 и на 5104→5105. PNG canonical —
   `.course-tools/work/p108/r5-png/05-K3-p2.png`.

3. **`dists["panels"]` → `dists["metrics"]` (З-1).** `solution/K2.py` (ключ и цикл), `check/K2.py`
   (локальная переменная `panels` → `gmetrics`). Слова `panels` и `forest` в `solution/*.py` и
   `check/*.py` — 0. В `tests/test_P1_08_teacher.py::test_i6_figures_contract` добавлены ассёрты:
   в `solution/*.py` нет `forest` и нет `panels`.

4. **Рубрики: именные пункты → глагол прошедшего времени/страдательный (З-2), смысл не менялся.**
   Правлены только ячейки «Что нужно было сделать» (структура 4×3, аспекты, `<br>`, строчная буква —
   как были). Примеры: L1 «население — …» → «определены население — … и единица анализа — посетитель»,
   «нет отбора …» → «исключён отбор …», «очистка опирается …» → «очистка основана …»,
   «следующий шаг — SRM и MDE» → «намечен следующий шаг — SRM и MDE»; A1 «для отношения названо …» →
   «сопоставлен относительный MDE отношения …», «следующий шаг — оценка эффектов» → «намечен …»;
   K1 «основная доля — z-тест …» → «основная доля оценена z-тестом …», «guardrail — ni_test …» →
   «guardrail проверен ni_test …», «отношение — дельта-метод …» → «отношение оценено дельта-методом …»,
   «отношение считается …» → «отношение посчитано …», «интервал guardrail односторонний …» →
   «интервал guardrail взят односторонним …», «решение — по правилу плана, следующий шаг —
   визуализации» → «принято решение …, намечен следующий шаг …»; K2 «для среднего чека показана …» →
   «показана … среднего чека …», «маркеры и подписи … на месте» → «нанесены маркеры и подписи …»,
   «легенда не перекрывает данные» → «легенда вынесена наружу и не перекрывает данные»,
   «сводная таблица …»/«фигура …» → «собрана …»/«построена …»; K3 «записка называет …» → «эффект …
   назван в записке», «основная метрика и guardrail решают …» → «решение … принято …»,
   «решение следует правилу плана» → «решение сверено с правилом плана», «интервал — частотная
   процедура; допущения …» → «интервал истолкован …; допущениями … названы …», «в деньги входят …» →
   «в деньги включены …», «записка двумя абзацами …» → «составлена записка …», «под запиской — сетка …»
   → «под запиской построена сетка …», «следующий шаг — поэтапная выкатка …» → «намечен следующий
   шаг — …». Все пункты начинаются со строчной буквы; колонки 3–4 не менялись.

5. **Рекомендации (взяты в тот же круг).** «неухудшение доказано» → «тест на неухудшение пройден»
   в `K3.n2` и в рубрике `decide.md`; оговорка про средний чек по дням — «средний чек по дням шумит —
   первых заказов в одном дне мало» в `K2.discussion` и в `K3.n2` (там же поздние дни занижены
   «для конверсии и регистраций»); заголовок p-value не меняли (спека §4.3 — `p-value`).
   `templates.toml` пересобран в `blocks.json` (`compose --provider template`, 25 блоков).

## Каноническая пересборка

`compose p1-clt-delta-ecom --provider template` → 25 блоков; `validate practice-kit/skeletons/p1-clt-delta
--strict` → OK (0 ошибок, 0 предупреждений); `build --case p1-clt-delta-ecom --out
.course-tools/work/p108/r5 --reviewer "P1-08-5: ревью — заголовки по интервалу, подписи K3,
panels→metrics, рубрики-глаголы"` → `OK … ячеек 65, чисел 88, сид 5101`.

| | было (P1-08-2) | стало (P1-08-5) |
|---|---|---|
| teacher sha | `34c53fb494cdaf0705b3777ce213aa4625d042e5c47c1d54d7ddc980365b379b` | **`560bdd3b4f9f986f0f2c0453685681d3592b4dbc4ae0303286305c09f94f0864`** |
| numbers sha | `f9ad6fb34dceb989357186ce8416d4eaabd3325b3d51de9b2dab7a91a46c6ffa` | **не изменился** |
| student sha | `a8a39744ba0770b597333c51f936d5fe9a7b3c47f93ff2fe8108a2eb2f2c667c` | **не изменился** |
| ячеек / чисел | 65 / 88 | 65 / 88 |

Обновлены `tests/p1_02_baseline.py` (`CANONICAL_TEACHER_NB_SHA256` → `560bdd3b…`, docstring) и
`practice-kit/reviews/p1-clt-delta-ecom@1.json` (`notebook_sha256` → `560bdd3b…`, `reviewer` +=
«; P1-08-5: ревью-круг — заголовок K2 по интервалу эффекта, подписи K3 без наложения, dists.metrics,
рубрики глаголами»).

## Прогоны

- `pytest tests/test_P1_08_teacher.py tests/test_P1_07_teacher.py tests/test_P1_05_case.py -q` →
  35 passed (57.06 s).
- Целевой набор до коммита: `pytest tests/test_P1_08_teacher.py tests/test_P1_07_teacher.py
  tests/test_P1_07_kit.py tests/test_P1_07_case.py tests/test_P1_05_case.py tests/test_P1_05_teacher.py
  tests/test_P1_05_kit.py tests/test_ENV34c_p1.py tests/test_P1_02_kit_seed.py tests/test_P1_02_voice.py
  tests/test_P1_02_publish.py tests/test_AI_core_untouched.py -q` →
  **157 passed, 1 failed in 917.86s**; единственное падение —
  `test_P1_02_kit_seed.py::test_seed_override_free_start_cli` на `git status -- practice-kit/cases`
  (до коммита templates/blocks числятся изменёнными).
- После коммита: `pytest tests/test_P1_02_kit_seed.py -q` → **5 passed in 53.02s**.
- `validate --strict` → OK (0/0); проверка наложений подписей K3: 0 на 5101, 5105 (5103), 5105 (5104);
  логи — `.course-tools/work/p108/verify_r5.log`, `pytest_r5_full.log`, `pytest_r5_kit_seed.log`.
- `git status`: в дереве остались чужие `IMPROVEMENT-BACKLOG.md` и `specs/L01-04.md` (не мои, не
  стейджил и не коммитил); коммит `P1-08-5` — на `9f314725` (AGENT-PROCESS-01), поверх — только
  мои 14 файлов.

## Файлы коммита

`practice-kit/cases/p1-clt-delta-ecom/llm/templates.toml`, `…/llm/blocks.json`,
`practice-kit/skeletons/p1-clt-delta/solution/K2.py`, `…/solution/K3.py`,
`practice-kit/skeletons/p1-clt-delta/check/K2.py`,
`practice-kit/skeletons/p1-clt-delta/rubrics/{data-prep,validate,estimate,present,decide}.md`,
`practice-kit/reviews/p1-clt-delta-ecom@1.json`, `tests/p1_02_baseline.py`,
`tests/test_P1_08_teacher.py`, `reports/coder-P1-08-5.md`.
