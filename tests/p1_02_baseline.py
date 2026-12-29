"""P1-02, фаза 1A: канонический baseline v3 сборки П1 после P1-03 (практика на `practice-skeleton/4`).

Заполнено одной канонической сборкой без `--seed` после P1-03 (`build p1-clt-delta-ecom --reviewer "P1-03: /4"
--out practice-kit/out/p1-03-canonical`); тестер независимо пересобирает каноническую сборку и сверяет
эти константы (TC1-6, F1-I2).
Поздние фазы импортируют их как источник правды (F2-I6 и др.).
"""
CANONICAL_TEACHER_NB_SHA256 = "4f823503ac5d072d1890e902976adf3747576b57300831959a5257e75c34a9fd"
CANONICAL_STUDENT_NB_SHA256 = "d2966d07e8430cbf437c53be19b75a8666f3f532e69e0c61ef348eaacdbe4c9f"
CANONICAL_NUMBERS_SHA256 = "92ba0de90a8cd274062e5389d6a9e7f77380a870b8503fecbf999f347fd4605d"
CANONICAL_SEED = 5100
SEED_FREE_START = 5103
