# P1-09-2 — отчёт кодера B2 (волна 2, контент и переключатели)

Роль: кодер B2. Задача `P1-09-2` по `specs/P1-09.md` (§4.1, §4.3, §4.4, §4.6.1, §4.6.2, §4.7.2–4.7.5,
§4.8, §4.9; I1–I14) и `reports-local/p1-09-briefs.md` «Волна 2 — P1-09-2».
Ветка **`P1-09-2`**, worktree `.course-tools/work/p109-b2` от `main` `e13832f2` (merge `P1-09-1`).
Коммит — `P1-09-2: контент — формулы на месте, display, итоги, фигуры 2×3 и кумулятив, эталоны на effect_estimate`
(HEAD ветки; отчёт входит в этот же коммит). Не push — слияние в main за lead.

## Что сделано

1. **Переключатели кита:** `build.py` — `P1_TOOLS_MODE = "block"`, `P1_DF_RESULT = "error"` (передаётся в
   `exec_cell` для схемы /4), `P1_TOOLS_DOC = True`; `tools.py` — `ratio_effect` удалён (ниже маркера; всё
   выше маркера P1-05 байт-в-байт).
2. **F-1 (свёрнутый блок над функциями), §4.7.5:** `_tools_doc_cell(tools)` — markdown-ячейка
   `practice.kind="tools-doc"`, `role="tool"`, `id="T-code"`: `<details><summary>Инструменты каркаса: код
   функций (раскрыть)</summary>` + fenced ```python-копия того же `tools`, что уходит в преамбулу.
   `_assemble_v4` при `P1_TOOLS_DOC` ставит её перед исполняемой преамбулой; преамбула теперь
   эмитится перед первым шагом-кейсом (блоков `role=method/tool` в скелете больше нет). В тетради:
   cells[4] = tools-doc, cells[5] = преамбула (`tags=["tool"]`, `jupyter.source_hidden`).
3. **Формулы на месте, §4.1:** шесть нарративов (`A1.n1–n3`, `K1.n1–n3`) — дословные LaTeX-формулы из
   таблицы §4.1, «почему здесь», `{{ref.*}}` → ссылка с текстом заголовка: `srm-chi2`, `mde`,
   `delta-example`, `z-share`, `ni-test`, `alt-direction`. В остальных блоках `$` нет. `M-delta` и
   `T-props` удалены (блоки скелета и файлы). `kit/refs.toml` — 6 id §4.8 (4 старых delta-* удалены).
4. **DataFrame — только `display`, §4.3:** L1 — `display(visitors_ok.head(5))`, `display(orders_ok.head(5))`,
   `display(visitor_level.head(5))`, `display(pd.DataFrame([...]))` (доля постоплаты). В teacher нет ни
   одного `execute_result`; html-таблиц 12.
5. **Итоги, §4.4:** 5 `<шаг>.discussion` и записка `K3.n2` переписаны связными текстами: итоги 90–140
   слов, 4–7 предложений, предложение ≤ 30 слов, ≤ 4 чисел в предложении; записка — два абзаца
   89/101 слова, по 6–7 предложений, без ветвления; запретные токены/backtick/`$`/идентификаторы — нет.
   Разности — `cum_diff_*` в записке, уровни — в `K3.discussion`; оговорка `max_conversion_delay_days`
   в `K3.n2` сохранена. Номера перенесены в нарративы `n<k>` (нарративы — не итоги): все 97 ключей
   используются в текстах.
6. **notes удалены, §4.5:** `text/{L1,A1,K1,K2,K3}-notes.md` удалены; ветки в `build.py` нет;
   последняя ячейка шага — «Что получилось» без `<details>`.
7. **K2 — одна фигура 2×3, §4.6.1:** `levels` (строка 1: A/B ± z·SE по трём метрикам; доли в %, средний
   чек в ₽), `effect_band` (строка 2 без изменений по содержанию), `gmetrics = {"rows": ["levels","effect"],
   "cols": [m["name"] for m in metrics]}`; ECDF снят. `plt.subplots(2, 3, figsize=(17.0, 11.0))`,
   suptitle, легенда фигуры, подписи осей с единицами, заголовок панели строки 1 «<метрика>: итог за окно
   с интервалом». Оценки строки 2 считаются `effect_estimate` (share/two-sided и ratio).
8. **K3 — кумулятивные счётчики, §4.6.2:** `dynamics = {"days","cols":["cumulative","diff"],"rows"}`
   по календарной дате события: первые заказы `order_date ≤ date(t)`, регистрации `reg_date ≤ date(t)`,
   выручка первых заказов `order_date ≤ date(t)`; `diff = B − A`. Сетка `plt.subplots(3, 2, figsize=(17.0,
   15.5))`: колонка 1 — ступенчатые (`drawstyle="steps-post"`) неубывающие линии A/B с подписями, ylim от
   0; колонка 2 — одна линия `tab:purple`, ноль штрихом, подпись последней точки со знаком и единицей;
   suptitle по спеке; `_pct` удалён. 9 новых ключей: `cum_first_orders_a/b`, `cum_registered_a/b`,
   `cum_revenue_a/b`, `cum_diff_first_orders`, `cum_diff_registered`, `cum_diff_revenue`.
9. **Эталоны на `effect_estimate`:** A1 — `ratio_delta_stats` из преамбулы (своя копия-`def` удалена,
   распаковка `RatioStats`); K1 — `primary = effect_estimate(a, b, alpha=alpha)`,
   `ni = effect_estimate(..., test="non-inferiority", alternative="greater", margin=reg_margin_abs, alpha=alpha)`,
   `aov_eff = effect_estimate((x_a, y_a), (x_b, y_b), metric="ratio", alpha=alpha)`,
   `decision = "rollout" if primary["proven"] and ni["proven"] else "hold"`; ключи `estimate_a/estimate_b`,
   `bound`. `z_test_props`/`ni_test`/`ratio_effect`/`apply_decision_rule`/`z_test_means` в П1 не
   используются. check/K1.py и check/K3.py: `expected = "rollout" if primary["proven"] and ni["proven"] else "hold"`.
10. **Тексты постановок и рубрик:** `text/A1.md`, `K1.md`, `K2.md`, `K3.md` (новые ссылки, 2×3 словами,
   3×2 словами, кумулятив); `rubrics/estimate.md` (guardrail — тест неухудшения `effect_estimate`,
   `var_ratio_delta`/`effect_estimate(metric="ratio")`), `rubrics/present.md` (значения A и B с
   интервалами по трём метрикам, фигура из двух рядов и трёх колонок), `rubrics/decide.md` (накопленные
   счётчики и их разность B − A, оговорка про заниженные доли); `skeleton.toml` — K2/K3
   compute/visualize/arrive/artefact/allowed_approaches/student_decides, удалены T-props/M-delta.
11. **Проверки:** `check/K2.py::figure_metric_distributions` — строка 1 (значения = реестру в единицах
    панели, интервалы из `n_a`, `n_b`/`se_ratio_*` и `z_alpha`, `abs_tol=1e-9`), `effect_band_drawn` — как
    было; `check/K3.py::dynamics_grid_drawn` — `cols`, неубывание рядов A/B, `diff == B − A`, последние
    точки = независимому пересчёту (число строк `first_orders_df`, сумма `revenue`, `users_new_df`/
    `visitor_level["registered"]`), 9 ключей в `REGISTRY`.
12. **Тесты:** `test_P1_08_teacher.py` → слит в `tests/test_P1_09_teacher.py` (I1–I14 + I2–I13 P1-08),
    все `xfail` волны 1 сняты; `STOP_PHRASES` += §6; `test_i4_summaries_plain_language` теперь проверяет
    и записку (абзацы, предложения, числа); `test_i6`/`test_i11` под 2×3 и 3×2; `test_i13` — `<img` 4,
    `<details` 6 (5 критериев + T-code), `<table` ≥ 18, формул `$` > 0; `tools-doc` исключён из стоп-фраз
    (это код). `tests/test_P1_09_kit.py` — `test_tools_doc_cell`; `test_preamble_block_mode_composition`
    под block; `tests/test_P1_09_tools.py` и `test_P1_05_kit.py` — оракул легаси-формулы `ratio_effect`
    локальной копией. `test_P1_05_teacher.py` — `test_theory_on_place`, `test_other_markdown_has_no_dollar`,
    `test_theory_markers_only_in_six_formula_blocks`; `test_P1_07_teacher.py` — REF_IDS, href'ы, снятие
    xfail; `test_ENV34c_p1.py` — seq, layout (tools-doc/преамбула), 97; `test_P1_05_case.py` — 97, 9 ключей,
    new-тексты i10/записки; `test_P1_02_kit_seed.py` — 97. `tests/p1_09_baseline_numbers.json` — снимок 88
    ключей до правок.
13. **Baseline:** `tests/p1_02_baseline.py` — новые `CANONICAL_TEACHER_NB_SHA256`/`CANONICAL_NUMBERS_SHA256`,
    `CANONICAL_SEED = 5101`; `practice-kit/reviews/p1-clt-delta-ecom@1.json` — `notebook_sha256` и
    `reviewer` += «P1-09-2: …».

## Ворота (команды и результат)

| Шаг | Команда | Результат |
|---|---|---|
| canonical до правок | `python -m practice_kit build --case … --out .course-tools/work/p109/w2_before` | 60 ячеек, 88 чисел, сид 5101 |
| canonical после | `… --out .course-tools/work/p109/w2 --reviewer "P1-09-2: …"` | **59 ячеек, 97 чисел, сид 5101** |
| validate | `python -m practice_kit validate practice-kit/skeletons/p1-clt-delta --strict` | `ошибок — 0, предупреждений — 0` |
| nbconvert | `python -m nbconvert --to html --output-dir …/nbc --output w2 …/w2/practice.ipynb` | `<img` 4, `<details` 6 (5 критериев с `<table>`, 1 tools-doc с `<pre>`), `<table` 18, `$` 54, `\(` 1; `<pre>` вне tools-doc без `<span>` — 0 |
| site | `python site/build_site.py` | rc 0 (`lessons: 24`) |
| pytest | 12 файлов волны 2 (см. ниже) | см. «Логи» |

**SHA (teacher `practice.ipynb`):** до `43502dcf690d2029c38263da6d53d838d2ebf4bd553e3f9edbb5cb97ff1915d8` →
после **`e31d0081e54d6d1f18bac014e175f8dbabe10fae72dd8db684e78025bf416f8f`**.
**numbers.json:** до `7de47af3a012abc8e4821350beacc19e88bf2cd2bdb679c48f2b8ac23faf8c73` →
после **`c0a6aa6289813cf6902fa3ffa7860e452bf74d909b387058478a9d0dd7f5dc8a`**.
**student:** `a8a39744ba0770b597333c51f936d5fe9a7b3c47f93ff2fe8108a2eb2f2c667c` — без изменений (8 ячеек).

**Реестр:** 88 прежних ключей — значения не изменились (сверено с `tests/p1_09_baseline_numbers.json`);
+9 `cum_*` → 97. `data/truth.json` до/после побайтно равны
`cec099525dfc5778f6cc649bca550cd60eb06476d71711e9578c0bc79c26563f` (`ratio_effect` →
`effect_estimate(metric="ratio")` в `_truth` — те же операции, те же ключи-маппинг).

## Расхождения с брифом (согласованы / зафиксированы)

1. **F-1 механизм в волне 1 отсутствовал** (в main `e13832f2` не было `P1_TOOLS_DOC`, `_tools_doc_cell`,
   вставки ячейки; `test_P1_09_kit.py` не проверял её). Реализовано по §4.7.5 в волне 2 — послано lead,
   **lead подтвердил** (сообщение: «F-1 механизм реализуй в волне 2 по §4.7.5 … как отклонение»).
2. **`dgp_prepay.py::_truth`** звал `tools.ratio_effect` (и тесты-оракулы `test_P1_05_kit.py:430,585,599`,
   `test_P1_09_tools.py:107`). После удаления `ratio_effect` — в `_truth`
   `tools.effect_estimate((xa, ya), (xb, yb), metric="ratio", alpha=alpha)` и маппинг
   `estimate_a/estimate_b` → `r_a/r_b`; truth побайтно тот же. В тестах — локальная копия легаси-формулы.
   Послано lead, **lead подтвердил**.
3. **`check_markdown`: проверка «остался плейсхолдер»** была наивной подстрокой `"{{"`/`"}}"`; LaTeX
   `\widehat{\operatorname{Var}}` даёт `}}` → ложное срабатывание. Заменено на `S.PLACEHOLDER_RX.search(text)`.
4. **`enrich._numbers`: маскировка markdown-ссылок `[...]({{ref.*}})`** (как уже делает validate
   `_mask_ref_links`): заголовок ссылки `… — шаги 1–4` содержит цифру 4 вне `allowed_constants`, а
   `validate_blocks` проверяет блоки. `allowed_constants` не расширялся (иначе в реестр попадали бы
   константы 3 и 4 → 99 ключей). Следствие: `wrapper_sha256` = sha(`enrich.py`) — пересобраны
   `blocks.json` **P2–P7** (`compose`), у них изменилась только строка `wrapper_sha256`, `blocks`
   идентичны (проверено сравнением); ноутбуки П2–П7 не менялись (sha = review — тест I11 зелёный).
   Это дополнительный след в `practice-kit/kit/enrich.py` и `cases/p2..p7/llm/blocks.json` сверх
   «единственных правок kit» брифа.
5. **`env/practice.py::_analyze_practice_v4`**: `kind=="tools-doc"` (role tool) — teacher-only, уходит в
   `removed`; без этого `analyze_practice` падал «после открывателей допустим только case». Добавлено.
6. **`check/K1.py`, `check/K3.py`** использовали `apply_decision_rule` (в block-преамбуле его нет) →
   `expected = "rollout" if primary["proven"] and ni["proven"] else "hold"`; сообщение check/K1
   `не из z_test_props` → `не из effect_estimate`.
7. **Таблица L1 «доля постоплаты среди правомочных»** (33 знака) не проходит правило T «ячейка ≤ 28»
   после перевода из `execute_result` в html-display → колонка переименована в «доля постоплаты»
   (текст нарратива L1.n3 сохранён).
8. **Тексты постановок:** `M-delta.md` удалён → `text/A1.md` и `K1.md` используют новые 6 id;
   `text/K2.md` — одна фигура 2×3, ECDF убран; `text/K3.md` — сетка 3×2 про накопленные счётчики.
   `2×3`/`3×2` в текстах md — словами (цифра 3 вне allowed_constants — validate); в `skeleton.toml`
   (не проверяется по числам) — можно `2×3`.
9. `tests/test_P1_06.py::test_p106_p105_refs` — M-delta.md удалён, поэтому проверяет `text/A1.md` и
   `text/K1.md` (раньше M-delta.md + K1.md).
10. `tests/test_P1_02_kit_seed.py` — `len(numbers)==97` и docstring (бриф 12 прямо этот файл не называл).

## Логи

- pytest 12 файлов (пост-коммит, cwd `X:\` = subst на worktree, `--basetemp X:\ptfull109`):
  см. финальный прогон в отчёте lead; до коммита тот же набор давал 162 passed, 5 failed — все 5 от
  окружения: `test_seed_override_free_start_cli` требует чистого `git status -- practice-kit/cases`
  (после коммита — passed), 4 теста `test_AI_core_untouched.py` падали WinError 3/5 из-за длины пути
  в глубоком worktree (`--basetemp` на коротком `X:` → 17 passed).
- `pytest tests/test_AI_core_untouched.py --basetemp X:\pt109` (cwd X:\) → 17 passed.
- `pytest tests/test_P1_09_teacher.py tests/test_P1_09_kit.py tests/test_P1_09_tools.py
  tests/test_P1_05_teacher.py tests/test_P1_07_teacher.py tests/test_ENV34c_p1.py tests/test_P1_05_kit.py
  tests/test_P1_05_case.py tests/test_P1_02_kit_seed.py tests/test_P1_02_voice.py
  tests/test_P1_02_publish.py tests/test_AI_core_untouched.py -q --basetemp X:\ptfull109` → см. вывод
  финального прогона (сохранён в `reports/coder-P1-09-2.log`).

## nbconvert — выдержки (файл `.course-tools/work/p109/nbc/w2.html`)

```
<img 4; <details 6; <table 18
criteria details 5 with table 5
tools-doc details 1 with pre 1
$ 54; \( 1; pre outside tools-doc without span 0
формула: ... $\chi^2=\sum_{g}\frac{(O_g-E_g)^2}{E_g}$, где $E_g=n/2$ при сплите 1:1 ...
критерии: <details> <summary>Что нужно было сделать</summary> <table> <thead><tr><th>Критерий</th>...
suptitle K2 найден; suptitle K3 найден
```
