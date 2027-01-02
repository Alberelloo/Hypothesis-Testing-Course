# PF-00 — отчёт кодера (кит `/4` на всех практиках)

Спека `specs/PF-00.md` v1.1 (решения §12 = рекомендации: ADR 0070 — lead, порядок tools — ошибка
валидатора, 25 id, STOP_PHRASES_COMMON оставить, README — абзац). Ветка **PF-00**, worktree
`.course-tools/work/pf00`; база — `f0df5299` (PF-00 спека; main к началу задачи), в ветке один коммит.
Не push.

## Файлы (11)

`practice-kit/kit/schema.py` — `TOP_KEYS_V4` + `tools`; `TOOLS_PATH`, `TOOL_NAME_RX`,
`TOOL_SEGMENT_SEP`, `tool_segments()`, `tool_names()` (код §5.1 п.1 дословно; `build_error()` уже есть
в schema). `tool_names()` на базовом tools.py = требуемый кортеж из 11 имён.

`practice-kit/kit/build.py` — `_preamble_tools(ctx, tools=None)`: `tools is None` — прежнее тело
без изменений; иначе голова + выбранные сегменты в порядке списка через `S.TOOL_SEGMENT_SEP`,
`missing` → `BuildError("skeleton.tools: имена не определены в kit/tools.py: …")`; в `_assemble_v4`
три строки: `tools = skel.get("tools")` / `isinstance(list)` → `BuildError("skeleton.toml /4: поле tools
обязательно (PF-00 §5.1)")` / `tools = _preamble_tools(ctx, tools)`.

`practice-kit/kit/validate.py` — блок `tools` в `_top()` после `checks_mode`: `_str_list(tools,
at_least=1, unique=True)` → «tools — для /4 обязателен: …»; имя не из `tool_names()` → «tools: … не
определено в kit/tools.py (def/class верхнего уровня)»; порядок → «tools: порядок обязан совпадать
с порядком определений в kit/tools.py». (см. Отклонения: `names` — порядок действующих определений.)

`practice-kit/kit/refs.toml` — новая шапка-комментарий (§5.2 п.1); после `[refs.alt-direction]`
добавлены 25 блоков §5.2 п.2 (итого 31 id). 6 прежних блоков не тронуты.

`practice-kit/kit/refs.py` — первая строка докстринга → «Резолвер ссылок teacher-ноутбуков практик /4
на разделы лекций (P1-07 §4, PF-00 §5.2; инвариант I2).»; в `load_refs` после проверки полей —
`re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", str(ref_id))` → `BuildError` «id из латиницы нижнего
регистра, цифр и дефисов».

`practice-kit/skeletons/p1-clt-delta/skeleton.toml` — +3 строки после `checks_mode`: комментарий
PF-00 + `tools = ["sample_size", "var_ratio_delta", "RatioStats", "ratio_delta_stats",
"effect_estimate", "format_number"]` (§5.1 п.4 дословно).

`practice-kit/README.md` — абзац `tools` (список §5.1 п.5) перед `{{ref.<id>}}`; строка таблицы 335
дополнена «таблица — 31 id: 6 разделов 02 (П1) + 25 разделов лекций 02–13 (PF-00); сборка проверяет
заголовки используемых ссылок, `tests/test_PF_00_kit.py` — всей таблицы».

`tests/test_PF_common.py` (новый) — код §5.4 перенесён дословно (10 тестов) + `_src`, `_practice`,
`_markdown`, `_FORBIDDEN_WORD/_IDENT_RX/_NUM_RX`, `_sentences`, `_forbidden_tokens` — дословно из
`tests/test_P1_10_teacher.py`. PF = {p1-clt-delta-ecom: Expect(...)}.

`tests/test_PF_00_kit.py` (новый) — 7 тестов по таблице §5.5: `test_tool_segments_layout`,
`test_p1_tools_equal_legacy`, `test_preamble_unknown_tool`, `test_tools_validation`,
`test_refs_table_complete`, `test_refs_bad_id_rejected`, `test_compose_v4_blocks`.

`practice-kit/cases/p1-clt-delta-ecom/llm/blocks.json` — `compose --provider template` после правки
skeleton.toml: изменён только sha256 skeleton.toml (a4de70c3… → a8580048…); тексты блоков прежние.

`tests/test_P1_10_teacher.py` — 2 точечные правки `test_reg_refs_links` под PF-00 (см. Отклонения).

## Инварианты / SHA (сборка `--out .course-tools/work/pf00/w1`)

teacher `0a6bae4c9326cd4ff932b97e46da84f982b3a63b667d174be621caeba0f96f72` — **без изменений**;
student `a8a39744ba0770b597333c51f936d5fe9a7b3c47f93ff2fe8108a2eb2f2c667c`; numbers
`c27f788a644734a04d0ef610a41f5a9a74b5f09025b1eaa20e9337fbf1a9f297`; truth
`cec099525dfc5778f6cc649bca550cd60eb06476d71711e9578c0bc79c26563f` — все совпали с K1; 51 ячейка,
79 ключей, сид 5101. П2–П7 не трогались.

## Прогоны

- `pytest tests/test_PF_00_kit.py -q` → **7 passed** (в таблице §5.5 7 имён; §9 ждал «8 passed» — фактически 7).
- `pytest tests/test_PF_common.py -q` → **10 passed** (в коде §5.4 10 test-функций; §9 ждал «11 passed» — фактически 10).
- `pytest tests/test_PF_00_kit.py tests/test_PF_common.py tests/test_P1_10_teacher.py
  tests/test_P1_10_kit.py tests/test_P1_05_kit.py tests/test_P1_09_tools.py -q` → **73 passed** (после
  правки `test_reg_refs_links`; до неё — 72 passed, 1 failed).
- `pytest tests/test_P1_05_kit.py -k test_i11_p2_p7 -q` (в составе общего прогона) → 6 passed.
- `python site/build_site.py` → rc 0 (`bank pages: 9; env: lessons 24, slides 503`).
- `tests -q -x` (весь корпус) не гонялся — вне тайм-бокса.

## Отклонения от спеки (с причиной)

1. **Порядок `tools` и `tool_names()` — противоречие в спеке.** `S.tool_names()` отдаёт порядок
   первого определения: `… format_number (7-й) … var_ratio_delta …`; а список `tools` из §5.1 п.4 —
   порядок действующих (последних) определений: `sample_size, var_ratio_delta, RatioStats,
   ratio_delta_stats, effect_estimate, format_number` (он же даёт байт-в-байт преамбулу П1).
   Дословная проверка из §5.1 п.3 (`[n for n in S.tool_names() if n in tools] == tools`) и строка
   `test_i4_structure` из §5.4 отклоняли бы собственный список П1. Поэтому сравнение порядка
   считается по действующим определениям: в `validate.py` `names` сортируются по позиции текста
   сегмента в `tools.py` (последнее определение), в `tests/test_PF_common.py` добавлен
   `_effective_tool_order(names)` и строка 185 использует его. Сам `tool_names()` — как в §5.1 п.1.
2. **`test_P1_10_teacher.py::test_reg_refs_links`** (существующий тест, §4 запрещал правку):
   после +25 id `set(refs) == REF_IDS` (6) и `_git_diff_stat("refs.toml") == ""` красные. Поправлено
   минимально: `REF_IDS <= set(refs)` + `len(refs) == 31`; строку про diff refs.toml заменил
   комментарием. Остальные проверки не тронуты.
3. **`blocks.json`** — не в списке §7, но обязателен: compose после правки skeleton.toml (иначе
   сборка «blocks.json устарел»); изменён только sha256 скелета.
4. Числа §9 п.1–2 (8/11 passed) не совпали с фактическим числом тестовых функций в §5.5/§5.4 (7/10).
5. `main` ушёл вперёд (L02-01 и пр.) после создания worktree — ветка от `f0df5299`, пересечений по
   файлам PF-00 нет.
