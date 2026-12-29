"""P1-02, фаза 1A: канонический baseline v3 сборки П1 после P1-04 (A/B-пайплайн на двух метриках).

Заполнено одной канонической сборкой без `--seed` после P1-04 (`build p1-clt-delta-ecom --reviewer
"P1-04: A/B-пайплайн на двух метриках" --out practice-kit/out/p1-04-canonical`); тестер независимо
пересобирает каноническую сборку и сверяет эти константы (TC1-6, F1-I2).
Поздние фазы импортируют их как источник правды (F2-I6 и др.).
"""
CANONICAL_TEACHER_NB_SHA256 = "b7af18fd87e6ef7d5f98ae052d64749b56c132ac8488577a7a30341a74bddedb"
CANONICAL_STUDENT_NB_SHA256 = "3fa148c2687d6d080d8e5732d1bf2fa90b955019e226976eafeefbfd866f499c"
CANONICAL_NUMBERS_SHA256 = "13ddbfbacc6227e21176832703a801da4cb1182451fc2696ddd442d8633bb3ac"
CANONICAL_SEED = 5100
SEED_FREE_START = 5103
