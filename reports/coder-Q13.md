# coder-Q13

Спека `specs/Q13.md` (с ревизией 1). Лекция 17 — две пары, 3 ч; часы Курса I 42 → 43.5 (с П5, П6 45 → 46.5).

## Что изменено
- `tests/hours_canon.py` — `PAIRS["17"] = 2`, комментарий (в), литералы `OBJEM_LINE`, `NORM_LINE`, `PLAN_RULE_LINE`, `ITOG`, докстринг.
- `1. Дизайн и анализ экспериментов/17. AB тесты в компаниях/README.md` — `**Время:** 3 ч`, раздел «## Две пары» (пара 1: 6 заголовков, пара 2: с «Надёжность платформы», 7 заголовков).
- `1. Дизайн и анализ экспериментов/README.md` — строка 17 (3), «Объём», норма.
- `PLAN.md` — строка 6, I.17 = 3, «Итог» Курса I (31.5 ч, 46.5 ч); Курс II не тронут.
- `docs/decisions/0007-prerequisites-and-hours.md` — статус и раздел «Ревизия Q13» (прежние разделы не менялись).
- `docs/decisions/0019-b15-sessions-fast.md` — «Решение (Q13)»: доли A/B/C, выбор C, порог [0.40; 0.70], оговорка.
- `.../17. AB тесты в компаниях/lecture.ipynb` — ячейка `b15-session-break` между `cell-054` и `cell-055` (X = «Надёжность платформы»; формат Q09: top-level `id` при minor = 5, `metadata.id`); в `b17-task` «вне 1.5 ч занятия» → «вне аудиторного времени занятия». Round-trip `json.dumps(indent=1, ensure_ascii=False) + "\n"` до правки совпадал с файлом побайтно.
- Тесты (смена ожидаемого состояния, комментарий `# Q13: …`): `test_B29.py` (`TWO_PAIR`, `canon_b29()` для трёх исторических тестов, `adr7_revision_section` режется на «Ревизия Q13», итоги 43.5/46.5; `import types`), `test_B08.py` (31.5/46.5, пары), `test_B07c.py` (`EXP17`), `test_B07a.py` (докстринги).
- `docs/PROGRESS.md` (строка Q13, статус code), `IMPROVEMENT-BACKLOG.md` (статус в п. 4).

## Выбор разреза
Доли source (метрика Q09, без base64, всего 84 090): A 0.269, B 0.342, C 0.663. Ни одна не в [0.40; 0.60]; эскалация к форману; решение форманa и ревизия 1 спеки — C, порог [0.40; 0.70].

## Проверки
- `python3 site/build_site.py` — rc 0.
- `pytest -m "not slow"` по затронутым файлам (B29, B08, B07a/c, B02, B17a/b/c, B15a, Q09, B05, B10d2, B11, Q07) на HEAD: 5 failed, 824 passed. Все 5 — следствие одного места: `test_B07c.py::test_inv_1_head_prefix_matches_parent_and_block_order` сравнивает первые N ячеек HEAD с родителем B07c по индексу; вставка `b15-session-break` в позицию 55 сдвигает ячейки (`источник ячейки 55 изменён`). Остальные четыре (`test_B17a::test_inv_3_b07c_green_on_head`, `test_B17b::test_inv_3_b07c_green_on_head`, `test_B17b::test_inv_5_regression_suites_green[B17a]`, `test_Q07::test_inv_4_regression_files_not_slow_pass`) запускают тот же тест подпроцессом.
- Спека (риск «CELLS_BEFORE = 62») этот тест не называла и в список правок не включила, поэтому я его не правил. Нужна ревизия спеки: ожидание «префикс = родитель» должно учитывать ячейку разреза (например, пропускать `b15-session-break` в `cur` и `block_start` считать от `n`). Логи: scratchpad `q13/t1.log`, `t2.log`.
- До правки B07c остальное зелёное (test_B29, B08, B07a, B02, B15a, Q09: 281 passed до первого падения).

## Не покрыто / замечания
- `tests/test_Q13.py` и строка в `tests/README.md` — зона тестера, не создавались.
- Эксперимент-ревью ≈ 30 мин не измерено; доля source — прокси.

## Ревизия 2 спеки: test_B07c, сверка префикса
- `tests/test_B07c.py`: добавлены `BREAK_ID`, `is_session_break(c)` и `check_head_prefix(old, cur, rev)`. Тело `test_inv_1_head_prefix_matches_parent_and_block_order` вынесено в неё. Перед сравнением проверяется, что ячеек разреза не больше одной и она markdown, затем она исключается из `cur`. Остальные проверки (`len`, `cell_type`, `csrc`, `block_start == n`, ячейки `s+1…s+3`) прежние, считаются по отфильтрованному списку. Тест вызывает `check_head_prefix(nb_cells(PARENT), nb_cells(REV), REV)`. `CELLS_BEFORE` и `test_inv_1_commit_keeps_existing_cells_byte_identical` не тронуты.
- Проверка риска `b17-task`: на `5a1bf4b^` в ноутбуке 17 62 ячейки (индексы 0–61) и ячейки `b17-task` нет, то есть она лежит за префиксом; стоп не требовался.
- Проверки: `test_B07c.py` + пять тестов INV-7 поимённо (`test_B17a::test_inv_3_b07c_green_on_head`, `test_B17b::test_inv_3_b07c_green_on_head`, `test_B17b::test_inv_5_regression_suites_green`, `test_Q07::test_inv_4_regression_files_not_slow_pass`) — 20 passed (лог `q13/t3.log`, 13 мин из-за вложенных прогонов). `test_B29/B08/B07a/B02/B15a/Q09/B05/B10d2/B11` `-m "not slow"` — 672 passed (`t4.log`). `python3 site/build_site.py` — rc 0.
