"""P1-02, фаза 1A: канонический baseline сборки П1 после P1-08-5 (малый ревью-круг; аналитик в ноутбуке,
65 ячеек; kit: html-таблицы, критерии-действия, без .task; контент: новые фигуры, записка markdown-ячейкой).

Заполнено одной канонической сборкой без `--seed` после P1-08-5 (`build p1-clt-delta-ecom --out
.course-tools/work/p108/r5 --reviewer …`); тестер независимо пересобирает каноническую сборку и
сверяет эти константы (TC1-6, F1-I2). Поздние фазы импортируют их как источник правды (F2-I6 и др.).
Канонический сид — первый, прошедший отбор (старт 5100 → 5101); `SEED_FREE_START` — альтернативный
старт для CLI-теста. Student не изменился (8 ячеек, sha a8a39744…).
"""
CANONICAL_TEACHER_NB_SHA256 = "560bdd3b4f9f986f0f2c0453685681d3592b4dbc4ae0303286305c09f94f0864"
CANONICAL_STUDENT_NB_SHA256 = "a8a39744ba0770b597333c51f936d5fe9a7b3c47f93ff2fe8108a2eb2f2c667c"
CANONICAL_NUMBERS_SHA256 = "f9ad6fb34dceb989357186ce8416d4eaabd3325b3d51de9b2dab7a91a46c6ffa"
CANONICAL_START = 5100       # старт поиска из case.toml
CANONICAL_SEED = 5101        # первый принятый сид поиска от 5100
SEED_FREE_START = 5103
