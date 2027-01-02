# PF-6-4 — ЧАСТИЧНЫЙ отчёт кодера (работа не завершена)

Ветка **PF-6-4**, worktree `.course-tools/work/pf64` (от main `e362fe31`).

## Сделано

- `tests/p6_01_baseline.py` — константы: teacher 6a238f13…96b7, numbers aaea3ddc…5b37,
  student 6a46ec3d…89e0, truth 74f76f27…505d, CANONICAL_SEED=8296, SEED_FREE_START=4257.
- `tests/test_PF_common.py` — добавлен `p6-cluster-ecom`: steps L1,A1,K1,K2; step_types
  data-prep/validate/estimate/present; tools 20; extra_rubrics decide.md; numbers_count 164;
  student_sha 6a46…; truth_sha 74f7…; figure_count 1; html_tables 17; baseline
  tests/p6_01_baseline.py; stream_outputs 4.
- Прогон: `pytest tests/test_PF_common.py -k p6` → **10 passed**.
- Сборка канонического сида проверена: 53 ячейки (34 md/19 code), 164 числа
  (output 145 / condition 16 / constant 3), 12 display_data html, 1 png, 4 stream; sha совпали.

## НЕ СДЕЛАНО (осталось)

- `tests/test_P6_case.py`, `tests/test_P6_teacher.py` (I1–I14), `tests/test_P6_stats.py`
  (S1–S12, figure invariants, test_i14_no_minus_zero, test_p6_local_formatter) — НЕ написаны.
- Правки соседних тестов, docs (PROGRESS, PF-PLAN PF-6 → done, IMPROVEMENT-BACKLOG пункт
  про минус-ноль П3–П5, HANDOFF/README/NUMBERING), site build — НЕ сделаны.

Причина: исчерпан контекст сессии. Коммит содержит только baseline + PF_common (P6).
