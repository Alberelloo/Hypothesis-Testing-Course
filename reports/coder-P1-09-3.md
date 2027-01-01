# P1-09-3 — отчёт кодера C (DeepSeek Flash): docs волны 3 (ADR 0067, PROGRESS, HANDOFF, BACKLOG)

Роль: кодер C (docs). Задача — волна 3 `specs/P1-09.md` §7 / `reports-local/p1-09-briefs.md`
(«Волна 3 — P1-09-3 кодер C (docs)»). База — `main` `b4fc3d5d` (merge `P1-09-1` kit + `P1-09-2` контент);
работа — в отдельном worktree `.course-tools/work/p109-docs`, ветка **`P1-09-docs`** (по новым
CLAUDE.md/PIPELINE §7: не в общем main). Коммит `P1-09-docs`. Не push — слияние в main за lead.

## Что сделано

- **`docs/decisions/0067-teacher-theory-on-place-cumulative-dynamics-typed-tools.md`** (новый ADR, В-9;
  **номер 0067** — 0066 занят `0066-l01-06-no-reading-demo.md` L01-06, согласовано lead): контекст
  третьего отзыва (7 пунктов), решения D1–D8:
  - D1 — теория на месте: 6 нарративов с формулами LaTeX (`A1.n1–n3`, `K1.n1–n3`) — формула + «почему
    здесь» + `{{ref.*}}`, без вывода; в остальных md `$` нет; `M-delta`/`T-props` удалены; `refs.toml` —
    6 id (`delta-example`, `ni-test`, `mde`, `srm-chi2`, `z-share`, `alt-direction`); числа в LaTeX —
    только однозначные/`allowed_constants` (`\alpha`);
  - D2 — критерии: markdown-таблица `| Критерий | Что нужно было сделать |` в
    `<details><summary>Что нужно было сделать</summary>` (4 строки `RUBRIC_ASPECTS`, `• …<br>• …` 2–4,
    «Что не нужно»/«Средне» не рендерятся); `rubrics/*.md` 4×3 не меняется;
  - D3 — DataFrame только через `display(...)`: `exec_cell(df_result="error")` для `/4` (голый DataFrame
    последним выражением → `BuildError`), v3 — `allow`; 0 `execute_result`, 12 html-таблиц;
  - D4 — итоги: связный текст (90–140 слов, 4–7 предложений, ≤ 30 слов, ≤ 4 чисел, без жаргона/
    идентификаторов/backtick), записка `K3.n2` — markdown-ячейка из двух абзацев; номера — в нарративах
    `n<k>`, все 97 ключей используются;
  - D5 — «Разбор: где ошибаются и почему» удалён: `text/{L1,A1,K1,K2,K3}-notes.md` и ветка сборки,
    последняя ячейка шага — «Что получилось»; стоп-фразы дополнены;
  - D6 — визуализации: K2 — одна фигура 2×3 (строка 1 — A/B с интервалом по трём метрикам, строка 2 —
    накопленный эффект B − A с полосой, нулём, границей плана; ECDF снят), K3 — сетка 3×2 кумулятивных
    **счётчиков по календарной дате события** (не бегущих средних; `cols=["cumulative","diff"]`,
    неубывание, последние точки = независимому пересчёту), оговорка `max_conversion_delay_days`
    сохранена;
  - D7 — функции: `effect_estimate` (share/ratio, superiority/non-inferiority; z по объединённой SE при
    H0, интервал/NI — по необъединённой — как лекция 02 [72]; числа K1 не меняются), блок P1-09 **ниже**
    `TOOLS_P1_05_MARKER` (выше — байты П2–П7, I11), `P1_TOOLS_MODE="block"`, `P1_TOOLS_DOC=True`, F-1:
    `tools-doc` `T-code` c fenced-копией `tools` перед преамбулой (на GitHub дубль виден — принято);
    легаси-дубли — временно, тест эквивалентности; `format_number` v1 + `rub0` и др.;
  - D8 — реестр/baseline: +9 `cum_*` → 97 чисел (88 прежних значений не изменились), teacher 59 ячеек
    (было 65), 4 PNG, 12 html-таблиц, 0 `text/markdown`; sha teacher `e31d0081…`, numbers `c0a6aa62…`,
    student `a8a39744…` не изменился; плюс «Почему так, а не иначе» и «Следствия и долг».
- **`docs/PROGRESS.md`** — запись `P1-09`: волны 1–2 в main `b4fc3d5d`, docs; что сделано (теория на
  месте, критерии-таблица, display-only, связные итоги, без notes, K2 2×3, K3-кумулятив, `effect_estimate`,
  блок/`tools-doc`), числа/sha, документы; тестер/приёмка — дальше.
- **`docs/HANDOFF.md`** — 4 строки в таблицу граблей (P1-09: теория-формула на месте; критерии-таблица и
  `display`-only; K2 2×3/K3-кумулятив/97 чисел; `effect_estimate`/блок ниже маркера/F-1) + запись P1-09
  в конце.
- **`IMPROVEMENT-BACKLOG.md`** — новый раздел «Практика П1: третий фидбек … (P1-09, 2027-01-01)»; запись
  долга: «легаси-дубли `tools.py` выше маркера (`z_test_props`, `ni_test`, `ratio_effect`,
  `apply_decision_rule`, `z_test_means`, `_diff_props` и др.) удалить при перестройке П2–П7 на
  типизированный блок; тогда же — дубли `sample_size`/`var_ratio_delta`/`format_number`»; в записи P1-08
  добавлено «Дополнен P1-09 (2027-01-01)».
- **`specs/P1-08.md`** — статус: «Дополнен P1-09 (2027-01-01)».
- **`specs/P1-09.md`** — статус: волны 1–2 слиты в main (`b4fc3d5d`), docs вышла (P1-09-docs), тестер и
  приёмка lead — дальше; teacher 59, 97, sha `e31d0081…`, numbers `c0a6aa62…`, student `a8a39744…`;
  упоминания ADR `0066` → `0067` (номер 0066 занят ADR L01-06, согласовано lead).
- **`practice-kit/README.md`** — «Ревизия P1-09-2 (контент и переключатели, волна 2)»: `P1_TOOLS_MODE =
  "block"`, `P1_DF_RESULT = "error"`, `P1_TOOLS_DOC = True`, F-1, 6 формул, критерии-таблица, K2 2×3,
  K3-кумулятив, `effect_estimate`, 59/97; поправлены устаревшие места: открыватели (tools-doc,
  M-delta/T-props удалены), refs — 6 id (вместо 7), `execute_result` при `df_result="error"`.

## Проверки

- Изменения — только в markdown-документах; тесты не запускались.
- Факты сверены с `tests/p1_02_baseline.py` ветки `b4fc3d5d`: teacher sha
  `e31d0081e54d6d1f18bac014e175f8dbabe10fae72dd8db684e78025bf416f8f`, numbers
  `c0a6aa6289813cf6902fa3ffa7860e452bf74d909b387058478a9d0dd7f5dc8a`, student `a8a39744…`;
  `reports/coder-P1-09-2.md`: 59 ячеек, 97 чисел, 4 PNG, 12 html-таблиц, `manifest.checks` 5/5 ok.
- Отклонение (согласовано lead): ADR — **0067**, не 0066 (занят L01-06); `specs/P1-09.md` ссылки
  обновлены. Отчёта тестера `reports/P1-09.md` и подтверждения приёмки в HEAD нет — статус в
  `specs/P1-09.md` написан без даты приёмки («тестер и приёмка lead — дальше»), как согласовано lead.

## Файлы коммита P1-09-docs

`docs/decisions/0067-teacher-theory-on-place-cumulative-dynamics-typed-tools.md`,
`docs/PROGRESS.md`, `docs/HANDOFF.md`, `IMPROVEMENT-BACKLOG.md`, `specs/P1-08.md`, `specs/P1-09.md`,
`practice-kit/README.md`, `reports/coder-P1-09-3.md`.
