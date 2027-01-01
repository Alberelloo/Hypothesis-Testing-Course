"""P1-02, фаза 1A: канонический baseline сборки П1 после P1-09-1 (волна 1 кита; аналитик в ноутбуке,
60 ячеек; kit: блок P1-09 в tools.py, критерии-таблица, без notes, publish v4; контент прежний P1-08-5).

Заполнено одной канонической сборкой без `--seed` после P1-09-1 (`build p1-clt-delta-ecom --out
.course-tools/work/p109/w1 --reviewer …`); тестер независимо пересобирает каноническую сборку и
сверяет эти константы (TC1-6, F1-I2). Поздние фазы импортируют их как источник правды (F2-I6 и др.).
Канонический сид — первый, прошедший отбор (старт 5100 → 5101); `SEED_FREE_START` — альтернативный
старт для CLI-теста. Student не изменился (8 ячеек, sha a8a39744…). Numbers sha изменился только
потому, что у 59 записей сдвинулся `cell` (id ячеек после удаления notes-ячеек); value/text/fmt/kind
всех 88 ключей прежние (f9ad6fb3… → 7de47af3…).
"""
CANONICAL_TEACHER_NB_SHA256 = "43502dcf690d2029c38263da6d53d838d2ebf4bd553e3f9edbb5cb97ff1915d8"
CANONICAL_STUDENT_NB_SHA256 = "a8a39744ba0770b597333c51f936d5fe9a7b3c47f93ff2fe8108a2eb2f2c667c"
CANONICAL_NUMBERS_SHA256 = "7de47af3a012abc8e4821350beacc19e88bf2cd2bdb679c48f2b8ac23faf8c73"
CANONICAL_START = 5100       # старт поиска из case.toml
CANONICAL_SEED = 5101        # первый принятый сид поиска от 5100
SEED_FREE_START = 5103
