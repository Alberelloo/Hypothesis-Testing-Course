"""P1-02, фаза 1A: канонический baseline v3 сборки П1 после P1-04 (A/B-пайплайн на двух метриках).

Заполнено одной канонической сборкой без `--seed` после P1-04 (`build p1-clt-delta-ecom --reviewer
"P1-04: A/B-пайплайн на двух метриках" --out practice-kit/out/p1-04-canonical`); тестер независимо
пересобирает каноническую сборку и сверяет эти константы (TC1-6, F1-I2).
Поздние фазы импортируют их как источник правды (F2-I6 и др.).
"""
CANONICAL_TEACHER_NB_SHA256 = "b049c83297ee6e5ff246a4118e713ff2df854a152ed011264a32a4db7c13d93e"
CANONICAL_STUDENT_NB_SHA256 = "3fa148c2687d6d080d8e5732d1bf2fa90b955019e226976eafeefbfd866f499c"
CANONICAL_NUMBERS_SHA256 = "8b6d339493894b0eee75e777b3a22d34409bd0af71087a20ca5a74a1c3cc031b"
CANONICAL_SEED = 5100
SEED_FREE_START = 5103
