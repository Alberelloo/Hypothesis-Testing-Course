# PF-4-1 — отчёт кодера (типизированные инструменты П4 в kit/tools.py)

Спека `specs/P4-01.md` v1.0 §10.1 + приложение А. Ветка **PF-4-1**, worktree
`.course-tools/work/pf41` (от main `45f5c2da`), один коммит. Не push.

## Файлы

- `practice-kit/kit/tools.py` — в конец после блока PF-3-1 добавлен блок PF-4-1 (дословно =
  Приложение А = `.course-tools/work/p109/p4_proto/tools_p4.py`, сверено: 6844 байта, 121 строка):
  `gst_boundaries`, `msprt_log_lambda`, `msprt_radius`, `always_valid_p`,
  `apply_decision_rule_sequential`; `from typing import Literal, Sequence` — в сегменте
  `gst_boundaries`; между PF-3-1 и PF-4-1 ровно две пустые строки. `build.py`/`schema.py`/
  `validate.py`/легаси/блоки P1-05, P1-09, PF-2-1, PF-3-1 не тронуты.
- `tests/test_PF_00_kit.py` — `TOOL_NAMES` дополнен пятью именами (19 имён).
- `tests/test_PF_4_tools.py` — новый, 12 тестов: (а) блок PF-4-1 после PF-3-1 заканчивает файл,
  ровно 5 def, `gst_boundaries`-сегмент с `from typing import Literal, Sequence`; неизменность
  `tools.py` до маркера = `git show 45f5c2da:practice-kit/kit/tools.py` (+2 пустые строки);
  (б) аннотации `-> list[float]`, `-> float` ×3, `-> Literal["rollout", "hold"]`; (в) `S.tool_names()`
  кончается пятью именами, `TOOL_NAMES` равен и длина 19; (г) якоря gst_boundaries: OBF 5 равных
  взглядов 4.383 → 2.067 (строго убывают, > z0.975, последняя в [z;2.2]); Pocock 2.438…2.39
  (таблица Лана–ДеМетса ±0.01, max−min<0.06); OBF (0.5;1) 2.772, 1.982 ≈ 2.797, 1.977 ±0.03;
  один взгляд [1.0] → [z0.975]; ValueError на неубывающих t, t_K≠1, alpha вне (0,1), unknown
  spending; уровень держится: 20000 броуновских путей (numpy, seed 0) — 5 равных взглядов и
  расписание 7/14…14/14, обе функции траты: частоты 0.0493/0.0503 и 0.0504/0.0508 в α±3·MCSE;
  (д) msprt_log_lambda формула на 200 наборах 1e-12; Z=0 → <0; мартингальность (20000 путей,
  14 взглядов, τ=0.05, v=t_k): mean(exp(lnΛ_t)) на каждом взгляде в [0.9;1.1]; msprt_radius:
  Λ(r√V,V,τ)=1/α (3 набора, 1e-9); always_valid_p: невозрастающая, (0;1], lnΛ=ln(1/α) → α;
  (е) apply_decision_rule_sequential: четыре необходимых условия (таблица истинности), каждое
  нарушение → hold, канон сида 7300 (crossed, effect>0, proven, no harm) → rollout, с harm → hold.
- `tests/test_PF_3_tools.py` — точечно адаптированы 2 места (новый блок изменил хвост файла и
  `tool_names`): блок PF-3-1 больше не конец файла (вместо `src.endswith(block)` — block входит в
  src и не содержит `gst_boundaries`); `names[-3:]` → `names[-8:-5]`, длина TOOL_NAMES 14→19.
- `tests/test_P3_teacher.py` — `test_i7_preamble_typed_tools`: `S.tool_names()[-3:] == …` → имена П3
  входят в `S.tool_names()` (они больше не хвост списка).
- `reports/coder-PF-4-1.md` — этот отчёт.

## Прогоны (PYTHONUTF8=1)

- `pytest tests/test_PF_4_tools.py tests/test_PF_3_tools.py tests/test_PF_2_tools.py
  tests/test_PF_00_kit.py -q` → **30 passed** (12 новых + 7 PF_3 + 4 PF_2 + 7 PF_00_kit).
- `pytest tests/test_P1_10_teacher.py tests/test_P2_teacher.py tests/test_P3_teacher.py -q` → 45
  passed, 1 failed (test_P3_teacher tool_names tail); после правки `test_P3_teacher.py` →
  **13 passed**. Итого все 46 зелёные; sha П1 (`0a6bae4c…`), П2 (`41cd6a78…`), П3 (`ccf7c868…`) не
  изменились.
- Блок PF-4-1 = прототипу и приложению А: True (6844 байт).

## Отклонения

1. **Правки существующих тестов (вне списка §10.1)** — новые имена в хвосте `tool_names` и конец
   файла сломали предположения PF-3/P3: `tests/test_PF_3_tools.py` (2 места) и
   `tests/test_P3_teacher.py::test_i7_preamble_typed_tools` (1 место) поправлены минимально (см.
   выше). По образцу PF-2-1→PF-3-1 это ожидаемо.
2. **Текст «первая граница равна Φ⁻¹(1 − α·t_1/2)» в §10.1 неточен.** Φ⁻¹(1−0.05·0.2/2)=2.576 — не
   равно ни 4.383, ни 2.438. Реальные якоря: OBF b_1 = z_{1−α/2}/√t_1 = 4.3826 (совпало с 4.383);
   Pocock b_1 = Φ⁻¹(1 − α·ln(1+(e−1)t_1)/2) = 2.438 (совпало). В тесте проверяю эти аналитические
   формулы (значения совпадают с цитированными якорями).
3. Симуляции: seed `np.random.default_rng(0)`; для Мартингала v=t_k (14 равных взглядов), τ=0.05,
   Z_k = B(t_k)/√t_k. Полученные частоты/средние в допусках (см. выше).
