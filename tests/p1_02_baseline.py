"""P1-02, фаза 1A: канонический baseline v2 сборки П1 после A1–A3 (только константы, без логики).

Заполнено кодерам A одной сборкой без `--seed` на коммите фазы 1A
(`build p1-clt-delta-ecom --reviewer … --out practice-kit/out/p1-02-v2-canonical-a`);
тестер T1 независимо пересобирает каноническую сборку и сверяет эти константы (TC1-6, F1-I2).
Поздние фазы импортируют их как источник правды (F2-I6 и др.).
"""
CANONICAL_TEACHER_NB_SHA256 = "ec31a257d3ea3de425b182d5423f29b361006b99d0aa75f0c43afd779d193945"
CANONICAL_STUDENT_NB_SHA256 = "52ab51943a7ba2a111045e162874193ee0edbe3308b8153452da51e3c1c3a01f"
CANONICAL_NUMBERS_SHA256 = "d0e08dc4f0e6f13d9cbe003a578776b2473e4e955f73dfbda5a2fea026108dfb"
CANONICAL_SEED = 5100
SEED_FREE_START = 5103
