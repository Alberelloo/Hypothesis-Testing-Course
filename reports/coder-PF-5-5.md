# PF-5-5 — отчёт кодера: P5-01 v1.1, платформо-устойчивый вывод A1.n3

Спека `specs/P5-01.md` v1.1 (`49919ad8`, §10.5). Ветка **PF-5-5**, worktree `.course-tools/work/pf55`,
от main `49919ad8`. Не push.

## Изменено

- `practice-kit/skeletons/p5-bayes/solution/A1.py` — извлечён дословно из §4.2.3 v1.1:
  после `import pandas as pd` — комментарий и `QUAD_GAP_TOL = 1e-9`; после `max_quad_gap = float(...)` —
  `quad_gap_ok = bool(max_quad_gap <= QUAD_GAP_TOL)`; вывод части 3 больше не печатает `.2e`, а печатает
  `… максимум расхождения сумма/квадратура не выше 1e-9 — точность сетки` (ветка `иначе` — «сетка слишком груба»).
- `practice-kit/skeletons/p5-bayes/check/A1.py` — извлечён из §4.2.4 v1.1: docstring `exact_vs_quadrature`
  про порог вывода части 3; assert на `QUAD_GAP_TOL == 1e-9 and quad_gap_ok is True` и
  `max потерь < 1e-6` (вместо `max_quad_gap < 1e-4`); число assert'ов/имена `machine_checks` не изменились.
- `tests/test_P5_teacher.py` — в конец добавлены дословно два I14-теста из §10.5:
  `test_i14_platform_stable_outputs`, `test_i14_canonical_outputs`.
- `tests/p5_01_baseline.py` — `CANONICAL_TEACHER_NB_SHA256` → `6637074b…ad7d`; в docstring добавлена
  строка про v1.1 (PF-5-5); student/numbers/truth/seed не менялись.
- `practice-kit/reviews/p5-bayes-ecom@1.json` — `notebook_sha256` → `6637074b…ad7d`, в `reviewer` дописано
  «; v1.1 (PF-5-5): платформо-устойчивый вывод A1.n3».
- `docs/PROGRESS.md` — добавлена строка PF-5-5 (CRLF-совместимо, одна запись).
- `reports/coder-PF-5-5.md` — этот отчёт.

## Пересобранный канон 1393

`practice_kit build --case p5-bayes-ecom --out .course-tools/work/pf-5-2/w1 --reviewer "PF-5-5: …"` → OK;
53 ячейки (34 markdown + 19 code), 153 числа, сид 1393, checks D1/A1/K1/K2 все true, stream-выводов 13.

| артефакт | sha256 | сравнение |
|---|---|---|
| teacher `practice.ipynb` | `6637074ba6eae2e6a3bdca470dd7887995f8d16f8c963e04d1aac25ba164ad7d` | **совпал с ориентиром GLM** |
| `numbers.json` | `12c91898cd64c5578acdde3d4d7ae304b7af79730646c5c0909a18dd6896bd70` | не изменился |
| student `student/practice.ipynb` | `f95fc36338f4969866f3dae1a4f28ba5bc82483bdc1479357f0b7a3d83039ae4` | не изменился |
| `data/truth.json` | `df1f4cc1436ffa5aeedfd15fce83715503d89c947aa1a70e5e6d0a5699c9bdcf` | не изменился |

Новый stream A1.n3: `A1: P(B > A) — ранний срез: плоский 0.9313, слабый 0.9264, сильный 0.8743; момент решения:
0.9991, 0.9991, 0.9989; максимум расхождения сумма/квадратура не выше 1e-9 — точность сетки`.
Free-seed 1395 пересобран: OK с первого раза (53 ячейки, 153 числа, сид 1395).

## Проверки

- `pytest tests/test_P5_teacher.py tests/test_P5_case.py tests/test_P5_stats.py tests/test_P1_05_kit.py tests/test_ENV34c_p5.py -q`
  → **65 passed** (115.73s); в составе — оба I14-теста.
- `pytest tests/test_PF_common.py -q -k p5-bayes` → **10 passed, 40 deselected** (15.05s).
- `python site/build_site.py` → rc 0.
- teacher sha после сборки = baseline = review (`6637074b…ad7d`), совпал с ориентиром GLM (`6637074ba6eae2e6a3bdca470dd7887995f8d16f8c963e04d1aac25ba164ad7d`).

## Отклонения

Нет. Правки — точно по §10.5 (`solution/A1.py`, `check/A1.py` извлечены из §4.2 v1.1; I14-тесты — дословно).
Linux-сборку здесь не запускал; совпадение Windows-sha с baseline/ориентиром GLM подтверждено.
