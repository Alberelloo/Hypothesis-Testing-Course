# ADR 0068 · Teacher-ноутбук П1: без шага «Отчёт для бизнес-заказчика», преамбула без внутренних комментариев и дубля, честная ось K2

**Статус:** принято · **Дата:** 2027-01-01 · **Связи:** ADR 0062 («аналитик в ноутбуке»), 0063 (html-таблицы,
критерии, записка), 0067 (теория на месте, кумулятив, типизированные инструменты), 0058 (`/4`), 0043 D3 (рубрики
4×3); спека `specs/P1-10.md` (§3–§6, I1–I13), решения lead В-1…В-8 (все «A»). **Код:**
`practice-kit/kit/{build,schema,validate}.py`, `practice-kit/skeletons/p1-clt-delta/{skeleton.toml,text/K2.md,
rubrics/{present,decide}.md,solution/K2.py,check/K2.py}`,
`practice-kit/cases/p1-clt-delta-ecom/llm/{templates.toml,blocks.json}`. **Тесты:** `tests/test_P1_10_teacher.py`
(I1–I13), `tests/test_P1_10_kit.py` (вместо `test_P1_09_kit.py`), `tests/test_P1_05_kit.py` (I11 + `rubrics.md`),
`tests/test_P1_05_case.py` (79 ключей), `tests/test_ENV34c_p1.py` (4 шага), `tests/test_P1_07_teacher.py` (STEPS 4).

## Контекст

Четвёртый отзыв заказчика (`specs/P1-10.md` §2, четыре пункта):

1. **«Убери все лишние комментарии»** — П1-преамбула несла внутренние заметки сборки (номера задач P1-05/P1-09,
   инвариант I11, `build.py`, `tests/`, «Копии sample_size/format_number…»), а шапка упоминала
   `apply_decision_rule`, которого в П1-преамбуле нет.
2. **«Зачем-то продублировал код функций в обычной ячейке»** — F-1 `tools-doc`/`T-code` (P1-09): свёрнутая
   `<details>`-копия `tools` перед преамбулой.
3. **«Давай полностью уберём блок „Отчёт для бизнес-заказчика“»** — шаг K3 (`decide`): рубрика, 3 нарратива,
   2 эталона, «Что получилось», 4 машинные проверки, 18 ключей реестра, сетка 3×2, записка `K3.n2`.
4. **«В первой линии … слишком много оси y, границы схлопываются … верни bar chart с подписями и усами»** —
   строка 1 фигуры K2: доли на оси от нуля, полуширина усов ~2 % высоты оси у конверсии, ~1 % у регистраций.

Студент не меняется: `text/I.md`/`text/TASK.md` требуют отчёт для бизнес-заказчика, `assessment.md` —
«пять пунктов задания × четыре аспекта»; в teacher-тетради эталона записки больше нет.

## Решение

### D1. Преамбула без внутренних комментариев (В-1)

`tools.py` не тронут ни на байт (I11: выше `TOOLS_P1_05_MARKER` — байты П2–П7). `build.py::_drop_comment_lines`
(по токенам `tokenize`): из текста П1-преамбулы удалены только строки, целиком занятые комментарием (слева от
`#` — пробелы); инлайн-комментарии (`x = 1  # единица`) и `#` в докстрингах/литералах остаются; ≥ 3 подряд
пустых строк схлопываются в 2. `_preamble_tools` для ecom-prepay/1 = шапка (`src[:i_func]`, до `def sample_size`)
через `_drop_comment_lines` + блок от маркера через `_drop_comment_lines`; остальным кейсам — байт-в-байт
прежнее. `P1_TOOLS_MODE` и ветка `"legacy"` удалены (В-8) — преамбула всегда шапка + блок P1-09. В преамбуле —
`effect_estimate`, `sample_size`, `format_number`, `var_ratio_delta`, `ratio_delta_stats`, `DECISION_TEXT`; нет
`apply_decision_rule`/`_format_number_v1`, нет `P1-0`, `I11`, `build.py`, `tests/`, «инвариант», «маркер»,
«Копии»; `compile()` проходит.

### D2. T-code удалён — единственная копия кода (В-2)

Удалены `_tools_doc_cell`, `P1_TOOLS_DOC`, markdown-ячейка `kind="tools-doc"`, исключение `check_markdown` для
fenced-блока. В teacher `cells[4]` — исполняемая преамбула (`role="tool"`, `jupyter.source_hidden: true`);
`<details>` остались только у критериев (4 — L1, A1, K1, K2). Fenced-блок с числом снова → `BuildError` в любой
markdown-ячейке. **GitHub-видимость:** в Jupyter/Colab преамбула скрыта, на GitHub код `source_hidden`-ячейки
виден — это не дубль, а единственная копия (README practice-kit: «Преамбула П1 скрыта в Jupyter/Colab
(`jupyter.source_hidden`); на GitHub код скрытой ячейки виден — это не дубль, а единственная копия (P1-10,
ADR 0068)»).

### D3. Шаг K3 удалён; записка — задание студента и `extra_rubrics` (В-3, В-7)

Удалены `[[block]] id="K3"` из `skeleton.toml`, `text/K3.md`, `solution/K3.py`, `check/K3.py`, `K3.*` из
`templates.toml`/`blocks.json`/`context_blocks`; 18 ключей реестра (9 `cum_*` + `horizon_days`,
`rev_per_visitor_a/b`, `delta_rev_per_visitor`, `delta_first_orders_per_day`, `delta_rev_per_day_full`,
`forecast_delta_30d`, `forecast_first_orders_30d`, `max_conversion_delay_days`) удалены: 97 → 79; значения 79
оставшихся — прежние (сравнение `key → value` с P1-09). `dgp_prepay.py`/`truth.json` не тронуты (деньги — ключ
преподавателя), `assessment.md`/`tickets.toml` — тоже. Рубрика `rubrics/decide.md` сохранена как рубрика записки:
новый необязательный ключ каркаса `/4` `skeleton.toml: extra_rubrics = ["rubrics/decide.md"]` (schema
`TOP_KEYS_V4`, validate — существует/валидна/только `/4`); `build.py` добавляет её в `rubrics.md` пятой
секцией «## Рубрика записи для бизнес-заказчика» (таблица 4 строки, `RUBRIC_ASPECTS`); у П2–П7 без
`extra_rubrics` вывод `rubrics.md` байт-в-байт прежний. В тетрадь рубрика не рендерится (у неё нет шага).
Teacher: 4 шага `L1, A1, K1, K2` (51 ячейка, 79 чисел, 3 PNG, 12 html-таблиц, 0 `text/markdown`, 0
`execute_result`; sha teacher `0a6bae4c…`, numbers `c27f788a…`, student `a8a39744…` не изменился). Тексты
`K2.md`, `K2.n2`, `present.md` — без «записки следующего шага»; `K2.discussion`/`K2.n1`/`K2.n3` не менялись.
П1 — единственная практика с четырьмя шагами в teacher-тетради (у П2–П7 свои v3-шаги).

### D4. K2, строка 1: столбцы с усами и ось не от нуля (В-4, В-5)

Строка 1 — bar chart 2×3: столбцы A (`tab:blue`) и B (`tab:orange`, `hatch="//"`, белая кромка),
`bottom=ylim_lo`, `errorbar(fmt="none", ecolor="0.2", elinewidth=1.5, capsize=7)`, подписи над верхом уса
(`%.2f %` / `%.1f ₽`), `set_xlim(-0.7, 1.7)`. Ось не от нуля: `ylim_lo = max(0, lo_all − 1.5·hw_max)`,
`ylim_hi = hi_all + 1.5·hw_max` (при 2.5/2.0 у конверсии высота оси была 8.79·hw — выше тогдашнего порога 8·hw; принято 1.5·hw,
v1.2 спеки), `axis_from_zero = (ylim_lo == 0.0)`; при не-нулевой оси — две линии разрыва `gid="axis-break"` и
суффикс «(ось не от нуля)» в заголовке панели (с переносом строки, чтобы длинные заголовки не наезжали),
`yhi − ylo ≤ 10·hw` (`check/K2.py`; P1-10-4: порог ослаблен с 8·hw — усы ≥ 10 % высоты оси: на перевыдаче вариант 2028684726 давал конверсию 8.5133·hw, при 8·hw сборка падала; 2028684728 — 7.63·hw). `levels[j]` публикует `ylim`, `hw_max`, `axis_from_zero`, `headline`;
`check/K2.py` проверяет `Rectangle` (низ = `ylim[0]`, верх = значению), усы `[lo, hi]`, две подписи, `ylim`,
`axis-break`, заголовок; `figure_metric_distributions` и `effect_band_drawn` в силе. Строка 2 (накопленный эффект
по дням назначения) не тронута (В-5): ось по дню 1, полоса читаема; легенда — 6 записей, A/B — `Patch`. Тики дат
строки 2 — каждый второй день; заголовки панелей строки 2 — «<метрика>: к концу окна\n<вердикт>».

### D5. Числа и baseline

`CANONICAL_TEACHER_NB_SHA256 = 0a6bae4c…`, `CANONICAL_NUMBERS_SHA256 = c27f788a…`, student `a8a39744…`;
`NUMBERS_COUNT = 79`; teacher 51 ячейка; K3-ключей нет; `truth.json` sha прежний; запись ревью и baseline
обновлены (P1-10-1, P1-10-2). `validate --strict` — 0 ошибок/0 предупреждений. nbconvert: `<img` 3 (L1, K1, K2),
`<details` 4 (в каждом `<table` с 4 строками тела), html-таблиц 12, выходных `<pre>` 0.

## Почему так, а не иначе

- `tools.py` не переписываем «для читателя» (В-1 = B): выше маркера — байты П2–П7; заметки о сборке в тетрадь
  не идут — их убирает кит по токенам.
- F-1 `tools-doc` отвергнут заказчиком; `source_hidden` остаётся, а GitHub-видимость названа прямо в README
  (одна строка), а не замалчивается.
- Шаг K3 удаляется целиком; вариант «удалить и рубрику, перекалибровать assessment» (В-3 = B) отклонён:
  оценивание без калибровки не меняем; рубрика записки остаётся преподавателю через `extra_rubrics`,
  student-тексты (I, TASK) и `assessment.md` не трогаем.
- Ось от нуля скрывала неопределённость (усы 2 % и 1 % высоты); bar chart с усечённой, **объявленной** осью
  (`axis-break`, суффикс) и видимыми усами — компромисс, не противоречащий `text/K2.md` («не обрезайте так,
  чтобы разница выглядела больше/меньше»). Двухсегментная broken axis (D) отклонена как тяжёлая для тетради.
- Строку 2 не трогаем (В-5): жалоба только на первую.
- `extra_rubrics` — минимальный аддитивный ключ каркаса `/4`; общая схема `/3` и П2–П7 не меняются.

## Следствия

- Teacher П1: 4 шага (L1, A1, K1, K2), 51 ячейка, 79 чисел, 3 PNG, 12 html-таблиц; 4 `<details>`-критерия;
  `manifest.checks` L1/A1/K1/K2 — ok; sha `0a6bae4c…`, numbers `c27f788a…`, student `a8a39744…`.
- П1 — единственная практика с 4 шагами в teacher-тетради; записка для бизнес-заказчика — только задание
  студента (`text/{I,TASK}.md`) и рубрика `rubrics/decide.md` (`extra_rubrics`) в `rubrics.md`; в тетради её нет.
- GitHub показывает код `source_hidden`-преамбулы (единственная копия — не дубль); в Jupyter/Colab она скрыта.
- Тесты: `tests/test_P1_10_teacher.py` (I1–I13), `tests/test_P1_10_kit.py` (вместо `test_P1_09_kit.py`),
  `test_P1_05_kit.py` (I11 + `rubrics.md`), `test_P1_05_case.py` (79 ключей), `test_ENV34c_p1.py` (4 шага,
  преамбула `cells[4]`), `test_P1_07_teacher.py` (STEPS 4), `test_P1_09_tools.py` (без изменений);
  `test_P1_09_teacher.py` заменён `test_P1_10_teacher.py`.
- Удаления: `P1_TOOLS_MODE`, `P1_TOOLS_DOC`, `_tools_doc_cell`, `tools-doc`, T-code; K3-файлы, шаг, 4 проверки,
  18 ключей; у П2–П7 ничего не менялось (`tools.py` байт-в-байт, их `rubrics.md` прежний).
- Долг P1-09 (легаси-дубли `tools.py` выше маркера) остаётся в бэклоге.
- Ручная GitHub-часть I11 (столбцы, усы, разрыв, подписи) и публикация reader-репо — lead; тестер
  `reports/P1-10.md` и приёмка lead — по факту (на момент docs-волны отчёта тестера в HEAD нет).
