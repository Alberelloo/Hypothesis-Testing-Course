"""P1-02, фаза 1A: канонический baseline сборки П1 после P1-09-2 (волна 2 контента; 59 ячеек).

P1-09-2: теория на месте (6 формул), критерии таблицей, display-таблицы, связные итоги, без notes,
фигуры K2 2×3 и K3 3×2, эталоны на effect_estimate, tools-doc (F-1) перед преамбулой, 97 ключей.

Заполнено одной канонической сборкой без `--seed` после P1-09-2 (`build p1-clt-delta-ecom --out
.course-tools/work/p109/w2 --reviewer …`); тестер независимо пересобирает каноническую сборку и
сверяет эти константы (TC1-6, F1-I2). Поздние фазы импортируют их как источник правды (F2-I6 и др.).
Канонический сид — первый, прошедший отбор (старт 5100 → 5101); `SEED_FREE_START` — альтернативный
старт для CLI-теста. Student не изменился (8 ячеек, sha a8a39744…). Numbers: 88 прежних ключей —
значения прежние (7de47af3… → c0a6aa62…; у записей сдвинулся cell), + 9 cum_*; NUMBERS_COUNT = 97.
"""
CANONICAL_TEACHER_NB_SHA256 = "e31d0081e54d6d1f18bac014e175f8dbabe10fae72dd8db684e78025bf416f8f"
CANONICAL_STUDENT_NB_SHA256 = "a8a39744ba0770b597333c51f936d5fe9a7b3c47f93ff2fe8108a2eb2f2c667c"
CANONICAL_NUMBERS_SHA256 = "c0a6aa6289813cf6902fa3ffa7860e452bf74d909b387058478a9d0dd7f5dc8a"
CANONICAL_START = 5100       # старт поиска из case.toml
CANONICAL_SEED = 5101        # первый принятый сид поиска от 5100
SEED_FREE_START = 5103
