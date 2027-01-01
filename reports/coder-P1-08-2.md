# P1-08-2 — отчёт кодера B2 (DeepSeek Flash): кейс — критерии-действия, таблицы, фигуры, записка текстом

Роль: кодер B2. Задача `P1-08-2` (волна 2, `specs/P1-08.md` §3 В-4…В-8, §4.2–4.6, §6 I3–I12;
`reports-local/p1-08-briefs.md` «Волна 2 — P1-08-2»). База — `852ec192` (волна 1 `P1-08-1`), не push.
Скиллы: `lecture-authoring`, `stats-review`, `visual-design`.

## Что сделано

1. **Дубли и старый формат (I3).** В `templates.toml` убраны слова о лесе эффектов и панелях (K1.n5,
   K1.discussion, K2.n2, K2.n3, K2.discussion, K3.discussion), убраны `{{n.panels}}`,
   `{{n.decision_sections}}`, `{{n.next_step}}`; блок `K3.n3` (PNG-таблица денег) удалён из
   `templates.toml`, `context_blocks` и `blocks.json`. `text/K2.md`, `text/K3.md` переписаны (без
   «пяти разделов», без леса; записка двумя абзацами + график динамики); `text/K1-notes.md` — «метрики
   в группах и динамика по дням». Рубики (5) переписаны: вступление без «Формат ответа»/«Машина»/
   `check/`, колонка «Что нужно было сделать» — 2–4 пункта-действия через `<br>` со строчной буквы;
   колонки 3–4 приведены к новым артефактам (без «В ноутбуке», леса и таблицы денег). Источник —
   по-прежнему таблица 4×3 (валидатор/`assessment.md` не тронуты). Стоп-фраз из I3 в markdown teacher — 0.

2. **Таблицы по правилу T (§4.3).**
   - `L1.quality`: 4 столбца, короткие «что найдено» (числа) и «что сделано»; пояснения вынесены в
     `L1.n5`; `bucket_table` оставлена (4 столбца).
   - `A1.mde_table`: вместо 8 столбцов с «единица»-предложением — 7: `метрика (единица) | базовый
     уровень | SE | MDE абс. | MDE отн. | плановый MDE | объём`, короткие значения; теперь
     `display(mde_table)` (html+plain). `srm_table` — как было (display).
   - `K1.estimates`: 7 столбцов `метрика | A | B | эффект | отн. | интервал | p-value`, роль — в имени
     метрики (`конверсия (основная)`, `регистрации (guardrail)`, `средний чек (справочно)`; список
     `metric_labels`). `ratio_components` разбита на две таблицы ≤7 столбцов: компоненты дисперсии
     (7 столбцов) и оценка/Var/SE (4).
   - `K2.summary_table`: те же 7 столбцов и те же `metric_labels`, без «роль/единица».
   - Итог: 8 html-таблиц в teacher (= 8 `display(<df>)`), у каждой `text/html` (`<table`, `border="1"`,
     без `style=`) + `text/plain`; max строка plain — 94 знака, max ячейка — 27, столбцов — ≤7.

3. **Фигуры (I6, I11; §4.4).**
   - K1: часть 5 — только гистограмма выручки первого заказа (сетка добавлена); лес удалён вместе с
     `forest`, `forest_table`, `draw_effect_forest`.
   - K2: ① сводная таблица; ② `# %% Метрики в группах` — 1×3: конверсия и регистрации — столбцы A/B
     с усами 95 % ДИ по формуле доли группы, средний чек — ECDF выручки первых заказов по группам с
     вертикальными отметками средних; данные — `dists["panels"]`; ③ `# %% Накопленный эффект по дням`
     — 3×1 по `t = 1…14`: выборка «назначены в дни ≤ t» (накопленная по дню назначения), эффект B − A
     и 95 % ДИ (доли — `z_test_props`, AOV — `var_ratio_delta`/дельта-метод); полоса ДИ, линия нуля, на
     строке регистраций — граница плана; данные — `effect_band["days"/"rows"]`; последняя точка = K1.
   - K3: `# %% Записка для бизнес-заказчика` — статическая сетка 3×2: строки — три метрики, столбцы —
     `accumulated` (назначены ≤ t, исход за окно) и `daily` (назначены ровно в день t), данные —
     `dynamics = {"rows", "cols": ["accumulated", "daily"], "days"}`. Сетка, тики, подписи осей с
     единицами, маркеры, легенда над фигурой, подписи последних точек; y от нуля. Ось x — «День
     назначения в окне (1–14)», тики — даты `ДД.ММ` от `plan.start_date` через день.
   - `publish("max_conversion_delay_days", int, "int")` — максимум `(order_date − assign_date).days`
     по первым заказам (canonical: 13), K3 часть 1.
   - L1: добавлена сетка на существующую столбчатую фигуру (I11 — сетка у каждой оси).

4. **health: check/K2.py** — `table_matches_key` (новые заголовки/подписи), `figure_metric_distributions`
   (3 панели = метрики плана, единицы `%`/`%`/`₽`, усы из оценок K1, ECDF из выручки первых заказов,
   средние = `aov_a/b`), `effect_band_drawn` (дни окна; последняя точка = K1 с 1e-9; `lo < effect < hi`;
   `zero == 0`; `reference` только на строке регистраций = `reg_margin_abs*100`; независимый пересчёт
   дня t=7; полуширины `ci_half_*` из оценок). `panels`, `forest_three_panels`, `ci_drawn` удалены.

   **check/K3.py** — `report_consistent` (`decision == "rollout"`, `conv_p < alpha`, `conv_ci_lo > 0`,
   `ni["proven"]`, `aov_p > alpha`, `delta_rev_per_visitor > 0`, `forecast_delta_30d > 0`,
   `max_conversion_delay_days == int(delay.max())`), `decision_consistent` (правило плана + ключ),
   `business_numbers_consistent` (только формулы денег и сверка с ключом — без проверок текста),
   `dynamics_grid_drawn` (3×2, длины рядов = дням, конечные значения, последние накопленные A/B =
   K1 с 1e-9). `report_sections` удалён.

5. **Реестр (`skeleton.toml` NUMBERS).** K2: −`panels`; K3: −`decision_sections`, −`next_step`,
   +`max_conversion_delay_days`. Было 90 чисел → стало 88; teacher-ячеек 67 → 65 (K3: 3 части → 2),
   student 8 ячеек и sha не изменились. `skeleton.toml` K2/K3: `question/compute/visualize/arrive/
   artefact/student_decides/allowed_approaches/forbidden/machine_checks` переписаны под новые артефакты;
   `machine_checks` K2 = `["table_matches_key", "figure_metric_distributions", "effect_band_drawn"]`,
   K3 = `["report_consistent", "decision_consistent", "business_numbers_consistent",
   "dynamics_grid_drawn"]`. `context_blocks` без `K3.n3`. `blocks.json` пересобран
   `compose --provider template`.

6. **Записка (В-8, I7).** `K3.n2` — нарратив части `# %% Записка для бизнес-заказчика`: markdown-ячейка
   `### Записка для бизнес-заказчика` + ровно два абзаца; под ней code-ячейка с сеткой 3×2.
   В `solution/K3.py` нет ветвления по `decision`, `decision_text`/`decision_sentence`/`next_step`,
   `display(Markdown(...))`, `business_table` и PNG-таблицы; `text/markdown`-выводов в тетради — 0.
   `K3.discussion` — обновлённые «Итоги». Текст записки (как в тетради, canonical 5101):

   > ### Записка для бизнес-заказчика
   >
   > По итогу теста собрано 39165 новых посетителей (A — 19578, B — 19587). Конверсия в первый заказ: A —
   > 22.18 %, B — 23.55 %, эффект 1.37 п.п. (6.2 %), интервал 0.54 п.п. — 2.21 п.п. — значим: нижняя
   > граница выше нуля. Доля регистраций: A — 55.14 %, B — 55.35 %; верхняя граница 1.04 п.п. не выше
   > границы плана 2.75 п.п. — неухудшение доказано. Средний чек первого заказа: A — 1752.6 ₽, B —
   > 1773.7 ₽ — интервал накрывает ноль, незначим. По правилу плана — выкатывать.
   >
   > Выручка на нового посетителя по первым заказам, повторные не включены: A — 389 ₽, B — 418 ₽,
   > разность +29 ₽; при текущем потоке это +38.5 первых заказов в день, +81 267 ₽ в день и
   > ≈ 2 438 010 ₽ за месяц (30 дней). Допущения: поток новых посетителей и эффект сохраняются на
   > горизонте, повторные заказы не включены. Следующий шаг — поэтапная выкатка с контролем конверсии в
   > первый заказ, доли регистраций и среднего чека первого заказа. По дням назначения поздние дни
   > занижены: максимальная задержка первого заказа от назначения — 13 дней, поэтому решение
   > принимается по накопленным значениям за всё окно, а не по последним дням.

   `check_markdown` (ENV-135) прошёл: все числа записки — из реестра; `{{n.max_conversion_delay_days}}`
   есть в тексте (I12).

7. **Примеры таблиц (оба MIME).**

   L1 `quality`, `text/html` (начало) и `text/plain`:

   ```html
   <table border="1" class="dataframe">
     <thead><tr><th>проверка</th><th>что найдено</th><th>что сделано</th><th>строк затронуто</th></tr></thead>
     <tbody>
       <tr><td>точные дубли строк заказов</td><td>180</td><td>оставлена одна копия</td><td>180</td></tr>
       <tr><td>посетитель в обеих группах</td><td>35</td><td>посетитель исключён целиком</td><td>70</td></tr>
       <tr><td>постоплата выше порога</td><td>0</td><td>нарушение логирования</td><td>0</td></tr>
       <tr><td>заказы новых и существующих</td><td>10165</td><td>сверено по числу и сумме</td><td>0</td></tr>
     </tbody>
   </table>
   ```

   ```text
                      проверка что найдено                 что сделано  строк затронуто
    точные дубли строк заказов         180        оставлена одна копия              180
    посетитель в обеих группах          35 посетитель исключён целиком               70
        постоплата выше порога           0       нарушение логирования                0
   заказы новых и существующих       10165    сверено по числу и сумме                0
   ```

   A1 `mde_table` (`text/plain`):

   ```text
    метрика (единица) базовый уровень     SE  MDE абс. MDE отн. плановый MDE         объём
     конверсия (п.п.)         22.18 % 0.0042 1.19 п.п.   5.36 %    1.20 п.п.       хватает
   регистрации (п.п.)         55.14 % 0.0050         —        —            —             —
      средний чек (₽)        1752.6 ₽ 37.5 ₽   105.0 ₽   5.99 %            — MDE > эффекта
   ```

   K2 `summary_table` (`text/plain`, 7 столбцов; html — та же таблица с `<table border="1">`):

   ```text
                   метрика        A        B    эффект   отн.                  интервал   p-value
      конверсия (основная)  22.18 %  23.55 % 1.37 п.п.  6.2 %         [0.54; 2.21] п.п. 0.0012124
   регистрации (guardrail)  55.14 %  55.35 % 0.21 п.п. 0.38 % верхняя граница 1.04 п.п.    <0.001
   средний чек (справочно) 1752.6 ₽ 1773.7 ₽    21.0 ₽ 1.20 %           [-52.4; 94.5] ₽     0.575
   ```

8. **Тесты.**
   - `tests/test_P1_08_teacher.py`: сняты все динамические xfail; I4 требует 2–4 пункта со строчной
     буквы; I5 — правило T; I6 — 2 фигуры K2 (оси [3,3]) и 1 фигура K3 (6 осей, ncols=2); I11 — единица
     оси включает `п.п.`, маркер требуется у осей с линиями (у гистограммы/столбцов — патчи), легенда
     ищется у `fig.legends` или у осей; I7 — запрет заголовков `\n## ` в теле записки (сам заголовок
     «### …» содержит «##»); I8/I9/I12 — без xfail.
   - `tests/test_P1_05_teacher.py`: инвертировано — «В ноутбуке»/«в ноутбуке» в рубриках нет.
   - `tests/test_P1_05_case.py`: `NUMBERS_COUNT = 88`; required-ключи без `panels/decision_sections/
     next_step`, с `max_conversion_delay_days`; убраны проверки `decision_sections`/`next_step`;
     `test_k3_note_has_five_sections_and_numbers` → `test_k3_report_facts_asserted` (md-ячейка, два
     абзаца, «выкатывать», числа `conv_effect/rev_per_visitor_a/forecast_delta_30d/
     delta_first_orders_per_day/max_conversion_delay_days` в тексте, нет `p-value`/`text/markdown`,
     ячейка выше PNG); `test_i10` — без `next_step`, `«решение по правилу плана — …»` сравнивается
     без регистра.
   - `tests/test_ENV34c_p1.py`: имена `machine_checks` K2/K3; число реестра 88.
   - `tests/test_P1_02_kit_seed.py`: число реестра 88, docstring (65 ячеек).
   - `tests/test_P1_07_teacher.py::test_i12…`: нарратив сверяется с текстом после подстановки `{{n.*}}`
     (K3.n2 — записка с числами реестра; у прочих нарративов плейсхолдеров нет).

## Каноническая пересборка

`python -m practice_kit compose p1-clt-delta-ecom --provider template` → 25 блоков;
`python -m practice_kit build --case p1-clt-delta-ecom --out .course-tools/work/p108/w2
--reviewer "P1-08-2: кейс — критерии-действия, таблицы, фигуры, записка текстом"` →
`OK … ячеек 65, чисел 88, сид 5101`.

| | было (P1-08-1) | стало (P1-08-2) |
|---|---|---|
| teacher sha | `dedf96adcc9bbf688c9927d476e68188b5e5f238471f715d54ce9d242bcf84a4` | **`34c53fb494cdaf0705b3777ce213aa4625d042e5c47c1d54d7ddc980365b379b`** |
| numbers sha | `60655204568f32723ede747e1122f8c5327bfeeda29913016d67833960cd56e9` | **`f9ad6fb34dceb989357186ce8416d4eaabd3325b3d51de9b2dab7a91a46c6ffa`** |
| student sha | `a8a39744ba0770b597333c51f936d5fe9a7b3c47f93ff2fe8108a2eb2f2c667c` | **не изменился** (`a8a39744…`) |
| ячеек / чисел | 67 / 90 | 65 / 88 |

- `practice-kit/reviews/p1-clt-delta-ecom@1.json`: `notebook_sha256` → `34c53f…`, `reviewer` +=
  «; P1-08-2: кейс — критерии-действия, таблицы, фигуры, записка текстом» (CRLF сохранён).
- `tests/p1_02_baseline.py`: `CANONICAL_TEACHER_NB_SHA256` → `34c53f…`,
  `CANONICAL_NUMBERS_SHA256` → `f9ad6f…`, `CANONICAL_STUDENT_NB_SHA256` — прежний; docstring → P1-08-2.
- Сырые значения чисел не менялись (изменился только набор ключей реестра).
- `python -m practice_kit validate practice-kit/skeletons/p1-clt-delta --strict` → OK (0 ошибок,
  0 предупреждений); `python site/build_site.py` → rc 0.

## Прогоны

- До коммита: `pytest tests/test_P1_08_teacher.py tests/test_P1_07_teacher.py tests/test_P1_07_kit.py
  tests/test_P1_07_case.py tests/test_P1_05_case.py tests/test_P1_05_teacher.py tests/test_P1_05_kit.py
  tests/test_ENV34c_p1.py tests/test_P1_02_kit_seed.py tests/test_P1_02_voice.py
  tests/test_P1_02_publish.py tests/test_AI_core_untouched.py -q` →
  **157 passed, 1 failed in 808.13s**; единственное падение —
  `test_P1_02_kit_seed.py::test_seed_override_free_start_cli` на проверке `git status -- practice-kit/cases`
  (до коммита `templates.toml`/`blocks.json` числятся изменёнными). После коммита тот же тест зелёный.
- После коммита: `pytest tests/test_P1_02_kit_seed.py -q` → 5 passed.

## Отклонения / трактовки

- **«Накопленный эффект по дням»** (K2) и **`accumulated`** (K3) — выборка «посетители, назначенные в
  дни ≤ t», со своим исходом за окно (дословно §4.4: «по посетителям, назначенным в дни ≤ t»), а не
  «исходы, наступившие к дню t». Иначе ранние дни ломали масштаб AOV (хвост выручки при десятках
  заказов). Правый столбец K3 `daily` — посетители, назначенные ровно в день t, исход за окно
  (поздние дни занижены — оговорка в записке: `max_conversion_delay_days` = 13).
- **Легенда** K2/K3 — `fig.legend` над фигурой (визуальный стандарт: снаружи); поэтому I11 проверяет
  `fig.legends` или `ax.get_legend()`, а не только `get_legend()`.
- **I11 «маркеры»** — у осей, где есть линии; у гистограммы K1 и столбцов K2 критерий —
  наличие патчей (столбцов). В список единиц оси добавлено `п.п.` (помимо `%`, `₽`, «день»): у строк
  эффекта единица — п.п./₽; «День назначения…» с заглавной не содержит «день» в нижнем регистре.
- **Единицы панелей K2** — `%`/`%`/`₽` (значения групп), а не п.п.: п.п. — единица эффекта (строки
  `effect_band`). Это то же, что подписи осей §4.4 («Конверсия в первый заказ, %»).
- **Колонка «отн.»** вместо «эффект, отн.»: требование §4.3 (`… | отн. | …`) и ширина plain-строки ≤100
  (с «эффект, отн.» строка была ровно 100 и на соседних сидах рисковала превысить).
- **`A1.mde_table`** теперь `display(mde_table)` (html+plain) вместо `execute_result`: иначе таблица
  оставалась бы `<pre>` и не проходила правило T/I13.
- **`ratio_components`** разбита на две таблицы ≤7 столбцов; суммарное число html-таблиц — 8.
- **I7**: проверка «нет `##`» уточнена до «нет `\n## `» — иначе сам обязательный заголовок
  «### Записка для бизнес-заказчика» содержит подстроку «##».
- **i12** теста P1-07: сравнивает нарратив после подстановки чисел реестра (записка K3.n2 содержит `{{n.*}}`).
- **L1** — добавлена `ax.grid(True)` на существующую столбчатую фигуру (I11: сетка у каждой оси).

## Файлы коммита

`practice-kit/cases/p1-clt-delta-ecom/llm/templates.toml`, `…/llm/blocks.json`,
`practice-kit/skeletons/p1-clt-delta/skeleton.toml`,
`practice-kit/skeletons/p1-clt-delta/text/{K2.md,K3.md,K1-notes.md}`,
`practice-kit/skeletons/p1-clt-delta/rubrics/{data-prep,validate,estimate,present,decide}.md`,
`practice-kit/skeletons/p1-clt-delta/solution/{L1,A1,K1,K2,K3}.py`,
`practice-kit/skeletons/p1-clt-delta/check/{K2,K3}.py`,
`practice-kit/reviews/p1-clt-delta-ecom@1.json`, `tests/p1_02_baseline.py`,
`tests/test_P1_08_teacher.py`, `tests/test_P1_07_teacher.py`, `tests/test_P1_05_teacher.py`,
`tests/test_P1_05_case.py`, `tests/test_ENV34c_p1.py`, `tests/test_P1_02_kit_seed.py`,
`reports/coder-P1-08-2.md`.

Не входят: student, `text/{I,DATA,TASK,CRIT}.md`, `assessment.md`, `tickets.toml`;
`kit/*.py` и `practice-kit/README.md` (волна 1); docs/ADR (волна 4).
