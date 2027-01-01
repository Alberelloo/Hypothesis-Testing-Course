# P1-08-4 — отчёт кодера C (DeepSeek Flash): docs волны 4 (ADR 0063, PROGRESS, HANDOFF, BACKLOG)

Роль: кодер C (docs). Задача — волна 4 `specs/P1-08.md` §5 (строка `P1-08-4`), §4.6 docs, §11;
HEAD `011c4c68` (волны 1–2 в HEAD: `0e178821` P1-08-1 kit, `011c4c68` P1-08-2 кейс). Коммит `P1-08-4`,
не push. Замечу: в `reports-local/p1-08-briefs.md` раздела «Волна 4 — docs (ADR 0063)» нет (файл заканчивается
брифом тестера и «Чего не делать») — работал по `specs/P1-08.md` §5–§6, §11 и сообщению lead.

## Что сделано

- **`docs/decisions/0063-teacher-notebook-tables-criteria-report.md`** (новый ADR, В-9): контекст (второй
  фидбек: дубль кейса, таблицы `text/plain`→`<pre>` на GitHub, критерии-таблица с «Средне», лес эффектов,
  записка в коде/`display(Markdown)`); решения D1–D6:
  - D1 — критерии: источник `rubrics/*.md` 4×3 не меняется, в тетради
    `<details><summary>Что нужно было сделать</summary>`, `**критерий**` + 2–4 пункта `- …` (колонки 1–2,
    `<br>`→пункты), «Что не нужно»/«Средне» в тетрадь не рендерятся (В-1, В-2);
  - D2 — таблицы: `display(DataFrame)` → `display_data {text/html (to_html(index=False, border=1), без
    style), text/plain (to_string(index=False))}`, правило T (≤7 столбцов, ячейка ≤28 знаков, plain-строка
    ≤100), 8 html-таблиц (В-3); почему не markdown/`to_markdown` (`tabulate` нет в CI), почему `border="1"`;
  - D3 — визуализации без леса: L1 столбцы, K1 гистограмма AOV, K2 1×3 «Метрики в группах» + 3×1
    «Накопленный эффект по дням», K3 сетка 3×2; свитчер не делаем (В-4, В-5); оговорка про «по дням»
    (`max_conversion_delay_days`, в каноне 13); имена `check/K2.py` и `check/K3.py`;
  - D4 — записка: `K3.n2` — markdown-ячейка с двумя абзацами над сеткой, без ветвления `decision` в коде,
    без `display(Markdown)`, без PNG-таблицы денег; факты — `report_consistent` (В-6, В-8);
  - D5 — дубль кейса убран: `.task` удалены из `templates.toml`/`blocks.json`/`context_blocks`,
    `CONTEXT_PARTS` у `/4` = `("discussion",)` (у `/2`–`/3` legacy), заголовок шага = `text/<шаг>.md`;
  - D6 — реестр: −`panels`, −`decision_sections`, −`next_step`, +`max_conversion_delay_days`; teacher 65
    ячеек, 88 чисел, 5 PNG, 8 html-таблиц, 0 `text/markdown`; sha teacher `34c53fb4…`, numbers
    `f9ad6fb3…`, student `a8a39744…` не изменился; плюс «почему так, а не иначе», следствия, fallback §7.4
    (если GitHub не покажет сетку — `cellspacing`/`cellpadding`).
- **`docs/PROGRESS.md`** — запись `P1-08: teacher П1 по второму фидбеку (волны 1–2 в HEAD; 4 — docs)`:
  kit, контент, фигуры, записка, реестр/числа/checks, ссылки на ADR 0063; ручная I13 и публикация
  reader-репо — lead; дальше тестер/ревьюер.
- **`docs/HANDOFF.md`** — 3 строки в таблицу граблей (P1-08: html+plain и `text/markdown` не рендерится;
  критерии-действия списком, 4×3 — только в `rubrics/`; реестр/фигуры/checks) + запись в конце о P1-08.
- **`IMPROVEMENT-BACKLOG.md`** — новый раздел «Практика П1: второй фидбек … (P1-08, 2027-01-01)» (статус,
  волны, числа, документы); в записи P1-07 добавлено «**Дополнено P1-08 (2027-01-01)**».
- **`specs/P1-07.md`** — статус (строка 5) и «Изменено» (строка 10): В-3/В-7 пересмотрены P1-08 (критерии —
  список действий, таблица 4×3 остаётся в `rubrics/`/`assessment.md`), таблицы html+plain, фигуры без леса,
  записка markdown-ячейкой; ссылки на `specs/P1-08.md` и ADR 0063.
- **`practice-kit/README.md`** — после «Ревизия P1-08-1 (kit)» добавлена «**Ревизия P1-08-2 (кейс)**»
  (рубрики-действия, правило T/8 html-таблиц, фигуры без леса, записка `K3.n2`, реестр 88, teacher 65,
  student не менялся).

## Проверки (факты взяты из канонической сборки `.course-tools/work/p108/w2`)

- `manifest.json`: `seed 5101`, `schema practice-skeleton/4`, `checks` L1/A1/K1/K2/K3 — все `ok`; имена:
  K2 `table_matches_key`, `figure_metric_distributions`, `effect_band_drawn`; K3 `report_consistent`,
  `decision_consistent`, `business_numbers_consistent`, `dynamics_grid_drawn`.
- teacher: 65 ячеек, 88 чисел, 5 `image/png`-выводов, 8 html-таблиц, 0 `text/markdown`.
- `tests/p1_02_baseline.py`: teacher sha `34c53fb494…`, numbers sha `f9ad6fb3…`, student sha `a8a39744…`
  (не изменился); запись `practice-kit/reviews/p1-clt-delta-ecom@1.json` синхронизирована (P1-08-1/2).
- Изменения только в markdown-документах; тесты не запускались. Код/тесты/сборки волн 1–2 не трогал.

## Файлы коммита P1-08-4

`docs/decisions/0063-teacher-notebook-tables-criteria-report.md`,
`docs/PROGRESS.md`, `docs/HANDOFF.md`, `IMPROVEMENT-BACKLOG.md`, `practice-kit/README.md`,
`specs/P1-07.md`, `reports/coder-P1-08-4.md`.
