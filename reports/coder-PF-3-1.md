# PF-3-1 — отчёт кодера (типизированные инструменты П3 в kit/tools.py)

Спека `specs/P3-01.md` v1.0 §10.1 (+ приложение А — блок дословно). Ветка **PF-3-1**, worktree
`.course-tools/work/pf31` (от main `b45ab1af`), один коммит. Не push.

## Файлы

- `practice-kit/kit/tools.py` — в конец после блока PF-2-1 добавлен блок PF-3-1 (дословно =
  `.course-tools/work/p109/p3_proto/tools_p3.py` и приложение А, сверено равенство строк):
  `power_at_volume`, `psi_balance`, `apply_decision_rule_payback`; `from typing import Literal` —
  внутри сегмента `apply_decision_rule_payback`; между блоками ровно две пустые строки. Легаси и
  блоки PF-2-1 не тронуты; `build.py`/`schema.py`/`validate.py` не менялись.
- `tests/test_PF_00_kit.py` — `TOOL_NAMES` расширен тремя именами в конец кортежа (14 имён).
- `tests/test_PF_3_tools.py` — новый, 7 тестов: (а) блок PF-3-1 — ровно 3 def; неизменность байтов
  до маркера (= `git show 94f257d0:practice-kit/kit/tools.py`; см. отклонение 2); (б) аннотации
  `-> float` у power_at_volume/psi_balance и `-> Literal["rollout", "hold"]` у
  apply_decision_rule_payback, Literal-импорт в его сегменте; (в) `S.tool_names()[-3:]` = три
  имени = `test_PF_00_kit.TOOL_NAMES`, длина 14; (г) `power_at_volume` = `Φ(δ/SE − z) + Φ(−δ/SE − z)`
  на 200 наборах `random.Random(0)` (n∈[50;200000], p∈[0.02;0.5], δ∈[0;0.05]), точность 1e-12;
  δ=0 → alpha; (д) `psi_balance`: симметрия, равные доли → 0, нулевые доли пропускаются; канон
  сида 3412 (mobile_a 0.5957720325667761, mobile_b 0.5960223741454319) → 2.602572165748248e-07
  (допуск 1e-9); (е) `apply_decision_rule_payback`: таблица истинности — каждое из четырёх
  условий необходимо, порядок `ci_lo ≥ breakeven` — граница rollout; канонические значения П3
  (p=2.050834403861822e-07, ci_lo=0.0088662963, breakeven 0.01, proven false) → hold.
- `tests/test_PF_2_tools.py` — необходимая правка (вне списка §10.1, см. отклонение 1):
  блок PF-2-1 резался «до конца файла» — теперь до маркера PF-3-1.
- `reports/coder-PF-3-1.md` — этот отчёт.

## Прогоны (PYTHONUTF8=1)

- `pytest tests/test_PF_3_tools.py tests/test_PF_00_kit.py tests/test_PF_2_tools.py -q` → **18 passed**
  (7 новых + 7 PF_00_kit + 4 PF_2_tools).
- `pytest tests/test_P2_teacher.py tests/test_P1_10_teacher.py -q` → **33 passed** → sha П1
  (`0a6bae4c…`) и П2 (`41cd6a78…`) не изменились; сборки П1/П2 не тронуты.
- Блок PF-3-1 = прототипу и приложению А (сравнение строк: True, 2418 байт).

## Отклонения

1. **`tests/test_PF_2_tools.py` пришлось поправить.** Его тесты `test_pf21_block_has_five_defs` и
   `test_p2_tools_typed_segments` брали `src[i:]` / `split("# ---- PF-2-1")[1]` до конца файла —
   после добавления PF-3-1 в блок попадали ещё 3 def и тесты падали. Срез — до
   `"\n# ---- PF-3-1"`. В списке файлов §10.1 этой правки не было.
2. **`test_pf3_block_appended_only`: строгое байт-в-байт до маркера невозможно** из-за требуемых
   «двух пустых строк» (TOOL_SEGMENT_SEP) между PF-2-1 и PF-3-1: `tools.py[:маркер]` = старый файл
   + `"\n\n"`. Сравнение: `before.rstrip(b"\n") == old.rstrip(b"\n")` + отдельно
   `before.endswith('else "hold"\n\n\n')`.
3. **Канон psi/mobile и decision inputs взят из `.course-tools/work/p109/p3_proto/registry.json`
   (сид 3412), а не из truth.json**: в `truth.json` P3 нет `psi`/`mobile_a` (в `observed` §2 P3-01
   их нет; psi считается в ноутбуке из данных). Значения: mobile_a 0.5957720325667761,
   mobile_b 0.5960223741454319, psi 2.602572165748248e-07; p_primary 2.050834403861822e-07,
   ci_primary [0.0088662963, 0.0196078754], breakeven 0.01, ni proven false.
