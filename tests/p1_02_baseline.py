"""P1-02, фаза 1A: канонический baseline сборки П1 после P1-07-4a (аналитик в ноутбуке, 69 ячеек;
относительные ссылки на ноутбук лекции + опечатка «Что проверяли»).

Заполнено одной канонической сборкой без `--seed` после P1-07-4a (`build p1-clt-delta-ecom --out
.course-tools/work/p107/w4-canonical --reviewer …`); тестер независимо пересобирает каноническую
сборку и сверяет эти константы (TC1-6, F1-I2). Поздние фазы импортируют их как источник правды
(F2-I6 и др.). Канонический сид — первый, прошедший отбор (старт 5100 → 5101);
`SEED_FREE_START` — альтернативный старт для CLI-теста. Student и numbers не изменились (P1-07-3).
"""
CANONICAL_TEACHER_NB_SHA256 = "45332f5aa1cbee9faff10a7d8af1f2a4204748888c740f13abff6c825cc6be11"
CANONICAL_STUDENT_NB_SHA256 = "a8a39744ba0770b597333c51f936d5fe9a7b3c47f93ff2fe8108a2eb2f2c667c"
CANONICAL_NUMBERS_SHA256 = "5d4f4954fedd104ed1d27d11fcd0c4211e48f533716255fa3ea46a316004d8c6"
CANONICAL_START = 5100       # старт поиска из case.toml
CANONICAL_SEED = 5101        # первый принятый сид поиска от 5100
SEED_FREE_START = 5103
