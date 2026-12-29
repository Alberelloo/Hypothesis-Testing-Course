"""P1-02, фаза 1A: канонический baseline v2 сборки П1 после A1–A3 (только константы, без логики).

Заполнено кодерам A одной сборкой без `--seed` на коммите фазы 1A
(`build p1-clt-delta-ecom --reviewer … --out practice-kit/out/p1-02-v2-canonical-a`);
тестер T1 независимо пересобирает каноническую сборку и сверяет эти константы (TC1-6, F1-I2).
Поздние фазы импортируют их как источник правды (F2-I6 и др.).
"""
CANONICAL_TEACHER_NB_SHA256 = "b19fbf3fbdca7a954c3be5d254868b0a344e7491eb770303236fc91391af21c4"
CANONICAL_STUDENT_NB_SHA256 = "a93181b906945b14cf23b7076162c28fa3682b59770a23d7c3cb371ec208fce4"
CANONICAL_NUMBERS_SHA256 = "d0e08dc4f0e6f13d9cbe003a578776b2473e4e955f73dfbda5a2fea026108dfb"
CANONICAL_SEED = 5100
SEED_FREE_START = 5103
