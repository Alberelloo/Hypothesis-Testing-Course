# P1-10-3 — отчёт кодера C (DeepSeek Flash): docs волны 4 (ADR 0068, PROGRESS, HANDOFF, BACKLOG, README)

Роль: кодер C (docs). Задача — `specs/P1-10.md` §4.7 и `reports-local/p1-10-briefs.md` «Волна 4 —
`P1-10-3` docs». База — `main` `390dfbff` (merge `P1-10-1` kit + `P1-10-2` фигура/тексты); работа — в
отдельном worktree `.course-tools/work/p110-docs`, ветка **`P1-10-docs`** (перед правками
fast-forward на актуальный main `06d750a3` = STYLE-01; чужие файлы не затронуты). Коммит
`P1-10-docs`. Не push — слияние за lead.

## Что сделано

- **`docs/decisions/0068-teacher-p1-no-report-step-honest-axis.md`** (новый ADR; 0068 свободен —
  проверено `ls docs/decisions`, последний занятый 0067): контекст четвёртого отзыва (4 пункта) и
  решения В-1…В-8 (все «A», lead 2027-01-01), D1–D5:
  - D1 — преамбула без внутренних комментариев: `_drop_comment_lines` по `tokenize` (только целые
    строки `# …`; инлайн и `#` в докстрингах остаются; ≥ 3 пустых строк → 2), `tools.py` не тронут
    (I11), `P1_TOOLS_MODE`/`legacy` удалены;
  - D2 — T-code/tools-doc удалены — код один раз в исполняемой `source_hidden`-преамбуле (`cells[4]`),
    `<details>` — только критерии (4); GitHub показывает код `source_hidden`-ячейки — не дубль;
  - D3 — шаг K3 удалён (файлы, блоки, 4 проверки, 18 ключей → 97 → 79, значения 79 прежние),
    рубрика записки — `rubrics/decide.md` через новый `/4`-ключ `skeleton.toml: extra_rubrics`
    → пятая секция `rubrics.md` «## Рубрика записи для бизнес-заказчика» (в тетрадь не рендерится;
    у П2–П7 вывод прежний); `assessment.md`/`tickets.toml`/student не тронуты; 4 шага `L1,A1,K1,K2`;
  - D4 — K2 строка 1 — столбцы A/B с `errorbar`, подписи (`%.2f %`/`%.1f ₽`), ось не от нуля
    (`ylim = [max(0, lo_all − 1.5·hw_max), hi_all + 1.5·hw_max]`, `yhi − ylo ≤ 8·hw`), `axis-break`,
    суффикс «(ось не от нуля)»; строка 2 не менялась (6 записей легенды, A/B — `Patch`);
  - D5 — baseline: `0a6bae4c…` / `c27f788a…` / student `a8a39744…`, 51 ячейка, 79 чисел, 3 PNG,
    12 html-таблиц, checks L1/A1/K1/K2 ok; «почему так, а не иначе»; следствия (П1 — единственная
    практика с 4 шагами в teacher-тетради; записка — задание студента и `extra_rubrics`; GitHub
    показывает код скрытой ячейки).
- **`docs/PROGRESS.md`** — запись P1-10: kit/контент (волны 1–2), числа/sha, docs (ADR 0068 и пр.),
  ручная GitHub-часть I11 и публикация reader-репо — lead; тестер/приёмка — дальше.
- **`docs/HANDOFF.md`** — строки 158–164 (грабли P1-08/09) переписаны под актуальное состояние P1-10
  (6 строк: html+plain; теория на месте; критерии-таблица + display only; 4 шага без K3/`extra_rubrics`;
  преамбула без комментариев + GitHub; K2 столбцы/ось не от нуля), добавлена запись P1-10 в конце.
- **`IMPROVEMENT-BACKLOG.md`** — новый раздел «Практика П1: четвёртый фидбек — без отчёта-эталона, без
  дубля кода, честная ось K2 (P1-10, 2027-01-02)»; долг P1-09 (легаси-дубли `tools.py` выше маркера)
  остаётся; в записи P1-09 — «Дополнен P1-10 (2027-01-02)».
- **`specs/P1-10.md`** — статус: волны 1–2 слиты (`390dfbff`), docs — ветка `P1-10-docs`, тестер и
  приёмка lead дальше; teacher 51 ячейка, 79 чисел, sha `0a6bae4c…`, numbers `c27f788a…`, student
  `a8a39744…`; ADR 0068.
- **`specs/P1-09.md`** — «Дополнен P1-10 (2027-01-02)».
- **`practice-kit/README.md`** — «Ревизия P1-10 (kit + контент)» вместо устаревшего блока P1-09-2:
  `extra_rubrics`, преамбула без комментариев, без `P1_TOOLS_MODE`/tools-doc/T-code; поправлен
  открыватель (строка 177); одна строка **дословно** из §4.7: «Преамбула П1 скрыта в Jupyter/Colab
  (`jupyter.source_hidden`); на GitHub код скрытой ячейки виден — это не дубль, а единственная копия
  (P1-10, ADR 0068)»; блок P1-08-2 помечен как история.

## Проверки

- Изменения — только markdown; тесты не запускались.
- Факты сверены с канонической сборкой `.course-tools/work/p110-b2/.course-tools/work/p110/w2`
  (`manifest.json` + `practice.ipynb`): 51 ячейка, 79 чисел, `manifest.checks` L1/A1/K1/K2 ok, 3 PNG,
  12 html-таблиц, 0 `text/markdown`, 0 `execute_result`, `cells[4].jupyter.source_hidden == True`;
  `tests/p1_02_baseline.py`: sha `0a6bae4c9326cd4ff932b97e46da84f982b3a63b667d174be621caeba0f96f72`,
  numbers `c27f788a644734a04d0ef610a41f5a9a74b5f09025b1eaa20e9337fbf1a9f297`, student `a8a39744…`.
- Отклонение: main ушёл вперёд на `06d750a3` (STYLE-01) до моей правки; ветка `P1-10-docs`
  fast-forward на этот main, коммит от него. Конфликтов не было.
- Отчёта тестера `reports/P1-10.md` и подтверждения приёмки в HEAD нет — статусы написаны без даты
  приёмки («тестер и приёмка lead — дальше»), как и в P1-09.

## Файлы коммита P1-10-docs

`docs/decisions/0068-teacher-p1-no-report-step-honest-axis.md`, `docs/PROGRESS.md`,
`docs/HANDOFF.md`, `IMPROVEMENT-BACKLOG.md`, `specs/P1-09.md`, `specs/P1-10.md`,
`practice-kit/README.md`, `reports/coder-P1-10-3.md`.
