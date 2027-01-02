# PF-5-1 — отчёт кодера (типизированные инструменты П5 в kit/tools.py)

Спека `specs/P5-01.md` v1.0 §10.1 + приложение А. Ветка **PF-5-1**, worktree
`.course-tools/work/pf51` (от main `f600b529`), один коммит. Не push.

## Файлы

- `practice-kit/kit/tools.py` — в конец после PF-4-1 добавлен блок PF-5-1 (дословно = Приложение А =
  `.course-tools/work/p109/p5_proto/tools_p5.py`, 10253 байта, 220 строк): 21 функция в порядке
  §10.1 (`beta_mean` … `decide_by_plan`), `import random` внутри сегмента `mc_samples`; между
  PF-4-1 и PF-5-1 ровно две пустые строки. `build.py`/`schema.py`/`validate.py`/легаси/блоки
  P1-05, P1-09, PF-2-1, PF-3-1, PF-4-1 не тронуты.
- `tests/test_PF_00_kit.py` — `TOOL_NAMES` дополнен 21 именем (40 имён).
- `tests/test_PF_5_tools.py` — новый, 15 тестов: (а) блок PF-5-1 после PF-4-1 заканчивает файл,
  ровно 21 def в порядке §10.1, сегмент `mc_samples` с `import random`; неизменность tools.py до
  маркера = `git show f600b529:practice-kit/kit/tools.py` (+2 пустые строки); (б) подписи/аннотации
  через `inspect.signature` (параметры, defaults 0.95/8.0/1201, аннотированы все аргументы и
  возвраты, bool у loss_below_threshold); (в) `S.tool_names()[-21:] == P5_NAMES`,
  `TOOL_NAMES == S.tool_names()`, длина 40; (г) якоря beta_ix (Beta(1,1), (2,1), (1,2), (2,2)=1/2,
  симметрия), beta_quantile↔beta_ix 1e-9, beta_interval(1,1,.95), beta_mean/beta_sd, симметрия
  beta_pdf и интеграл Симпсона 2001 точка =1 (1e-6 на гладких a,b≥2), точность simpson на
  1,x,x²,x³ (21 точка, 1e-12), ValueError (чётное число точек, неравномерная сетка, разные длины),
  posterior_grid (нечётно, накрывает m±8sd, внутри (0,1), ValueError на чётном points), p_gt_sum
  (1/2, 2,1 vs 1,2 = 1/6, сумма = 1), expected_loss_sum (L(B)−L(A)=E θA−E θB, L≥0),
  p_gt_quad/expected_loss_quad = сумме (1e-6) на плоском/слабом/сильном апостериоре,
  mc_samples (воспроизводимость, длины, порядок «вся первая, затем вторая», равно
  random.Random(seed).betavariate, int(seed), (0,1)), mcse_proportion(0.5,10000)=0.005,
  mcse_mean=sd/√n, ValueError на 1 значении, loss_below_threshold (граница → False),
  decide_by_plan (таблица истинности 4 строки).
- `tests/test_PF_4_tools.py` — точечно: `src.endswith(block)` заменено (блок П4 больше не конец
  файла), `names[-5:]` → `names[-26:-21]`, длина TOOL_NAMES 19→40.
- `tests/test_PF_3_tools.py` — точечно: `names[-8:-5]` → срез по `names.index("power_at_volume")`,
  длина TOOL_NAMES 19→40.
- `reports/coder-PF-5-1.md` — этот отчёт.

## Прогоны (PYTHONUTF8=1)

- `pytest tests/test_PF_5_tools.py -q` → **15 passed**.
- `pytest tests/test_PF_5_tools.py tests/test_PF_4_tools.py tests/test_PF_3_tools.py
  tests/test_PF_2_tools.py tests/test_PF_00_kit.py -q` → 44 passed, 1 failed (мой тест beta_pdf —
  см. отклонение 1), после правки теста → PF_5_tools 15 passed.
- `pytest tests/test_P1_10_teacher.py tests/test_P2_teacher.py tests/test_P3_teacher.py
  tests/test_P4_teacher.py -q` → **59 passed** — sha П1–П4 не изменились.
- Блок PF-5-1 = прототипу и приложению А: True (10253 байта).

## Отклонения

1. **`beta_pdf(0, a, b) = 0` в коде (краевая точка)** — интеграл Симпсона по 2001 точке на [0;1]
   для Beta(1,1) даёт 0.9996667 (не 1 в 1e-6), для Beta(0.5,0.5) — 0.9821 (сингулярность на
   краю). Для гладких a,b≥2 (проверено (2,3),(2,2),(3,5)) — 1.0 в 1e-12. Тест интеграла — на
   этих парах; утверждение §10.1 «=1 (1e-6)» для (1,1) не выполняется из-за края.
2. **Правки существующих тестов (вне §10.1)**: `test_PF_4_tools.py` и `test_PF_3_tools.py` —
   новые 21 имя сдвинули хвост `S.tool_names()` и блок PF-4-1 перестал быть концом файла.
3. **Счётчики для квадратурного теста**: n_a=27971, n_b=27949 — из §2 P5-01; x_a=2294,
   x_b=2498 — восстановлены из effect_primary/z_primary (в спеке точных x нет; в этой волне
   P5-каркас ещё не собран). Проверяется тождество сумма↔квадратура, не сами канонические числа.
