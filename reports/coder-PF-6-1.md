# PF-6-1 — отчёт кодера (v1.2, ветка пересобрана от main c3bf13ef)

Ветка **PF-6-1**, worktree `.course-tools/work/pf61` (reset --hard на `c3bf13ef`), один коммит.
Не push. Решение lead (v1.2, §11 п.21): общий `format_number` не трогаем; минус-ноль локализован в П6.

## Сделано

- `practice-kit/kit/tools.py` — **только** добавлен блок PF-6-1 в конец (дословно из §10.1 v1.2,
  14653 байта): 13 функций — `format_number_p6`, `publish_p6`, затем 11 прежних (cluster_summary,
  icc_anova, design_effect, _ib_cf, _ib_ix, t_sf, t_quantile, cr1_diff, mde_at_counts, perm_pvalue,
  perm_ci_inversion). `format_number`, `publish`, байты до блока не тронуты.
- `tests/test_PF_00_kit.py` — `TOOL_NAMES` +13 → **53** (`format_number_p6`, `publish_p6`, затем 11).
- `tests/test_PF_6_tools.py` — новый (16 тестов): блок 13 def, аннотации/signatures (в т.ч.
  format_number_p6, publish_p6 defaults f4/output), tool_names=53, `test_pf61_local_formatter`
  (все якоря минус-нуля §10.1(д) + равенство общему format_number вне минус-нуля + общий
  format_number(-1e-5,"pp2")=="-0.00 п.п."), publish_p6 через заглушки publish/REGISTRY, далее
  cluster_summary, icc_anova, design_effect, t_sf/t_quantile, cr1_diff, mde_at_counts,
  perm_pvalue, perm_ci_inversion.
- Существующие тесты — только по v1.2: `test_PF_3_tools.py` и `test_PF_4_tools.py` —
  `len(K00.TOOL_NAMES) == 40` → `== 53` (+ PF_4: `names[-26:-21]` → срез по
  `names.index(P4_NAMES[0])`, иначе хвост сдвинут); `tests/test_PF_5_tools.py` —
  `src.endswith(block)` → `src[i+len(block):].startswith("\n# ---- PF-6-1")`, `names[-21:]` → срез
  от `names.index(P5_NAMES[0])`, len 40→53; `tests/test_P5_teacher.py::test_i7_preamble_typed_tools`
  — срез от `names.index(TOOLS[7])`.

## Прогоны (PYTHONUTF8=1)

- `test_PF_6_tools + test_PF_5_tools + test_PF_4_tools + test_PF_3_tools + test_PF_2_tools +
  test_PF_00_kit` → **58 passed**.
- `test_P1_10_teacher + P2_teacher + P3_teacher + P4_teacher + P5_teacher` → **74 passed** →
  sha П1–П5 не изменились (как и требует v1.2).
- `p6_kit_patch_test.py` → OK: правки PF-6-1/PF-6-2 применяются; общий format_number и преамбулы
  П1–П5 не изменились, format_number_p6/publish_p6 без минус-нуля.
- TOOL_NAMES = 53 = 40 + 13; `S.tool_names()[-13:] == P6_NAMES`.

## Отклонения

1. Кроме перечисленного в v1.2 («Существующие тесты»), поправлена одна строка
   `tests/test_PF_4_tools.py::test_pf41_tool_names`: `names[-26:-21] == P4_NAMES` (пришло из PF-5-1)
   на срез по `names.index(P4_NAMES[0])` — после +13 имён П6 старый отрицательный срез неверен.
2. В v1.2-блоке 13 def; `len(TOOL_NAMES) == 53` — совпало.
