"""P1-02, фаза 1A: канонический baseline v3 сборки П1 после P1-03 (практика на `practice-skeleton/4`).

Заполнено одной канонической сборкой без `--seed` после P1-03 (`build p1-clt-delta-ecom --reviewer "P1-03: /4"
--out practice-kit/out/p1-03-canonical`); тестер независимо пересобирает каноническую сборку и сверяет
эти константы (TC1-6, F1-I2).
Поздние фазы импортируют их как источник правды (F2-I6 и др.).
"""
CANONICAL_TEACHER_NB_SHA256 = "cc2774c8ee6426198eb34b080744b30e8feaf0adbf5fec91f9f31f012f58b20b"
CANONICAL_STUDENT_NB_SHA256 = "8aed88559458c76481bce8456d82693119c1d83672ee0705a7d5fe25f00aab08"
CANONICAL_NUMBERS_SHA256 = "92ba0de90a8cd274062e5389d6a9e7f77380a870b8503fecbf999f347fd4605d"
CANONICAL_SEED = 5100
SEED_FREE_START = 5103
