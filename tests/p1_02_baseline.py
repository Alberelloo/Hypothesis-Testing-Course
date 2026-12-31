"""P1-02, фаза 1A: канонический baseline сборки П1 после P1-07-5c (аналитик в ноутбуке, 67 ячеек;
PNG: Pillow-перекодировка + zlib-перепаковка IDAT — одинаковый sha на Windows и Linux CI).

Заполнено одной канонической сборкой без `--seed` после P1-07-5c (`build p1-clt-delta-ecom --out
.course-tools/work/p107/w5c-canonical --reviewer …`); тестер независимо пересобирает каноническую
сборку и сверяет эти константы (TC1-6, F1-I2). Поздние фазы импортируют их как источник правды
(F2-I6 и др.). Канонический сид — первый, прошедший отбор (старт 5100 → 5101);
`SEED_FREE_START` — альтернативный старт для CLI-теста. Student и numbers не изменились (P1-07-5a).
"""
CANONICAL_TEACHER_NB_SHA256 = "45050f5c85ac4e018e319ffa28378cb0dc3a0e36e31f07faf7d2c872c087c659"
CANONICAL_STUDENT_NB_SHA256 = "a8a39744ba0770b597333c51f936d5fe9a7b3c47f93ff2fe8108a2eb2f2c667c"
CANONICAL_NUMBERS_SHA256 = "60655204568f32723ede747e1122f8c5327bfeeda29913016d67833960cd56e9"
CANONICAL_START = 5100       # старт поиска из case.toml
CANONICAL_SEED = 5101        # первый принятый сид поиска от 5100
SEED_FREE_START = 5103
