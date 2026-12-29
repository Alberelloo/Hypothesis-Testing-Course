"""P1-02, фаза 1A: канонический baseline сборки П1 после P1-05-3 (кейс «снижение порога предоплаты»).

Заполнено одной канонической сборкой без `--seed` после P1-05-3 (`build p1-clt-delta-ecom --reviewer
"P1-05-3: кейс «снижение порога предоплаты»" --out .course-tools/work/p105/p105-new`);
тестер независимо пересобирает каноническую сборку и сверяет эти константы (TC1-6, F1-I2).
Поздние фазы импортируют их как источник правды (F2-I6 и др.). Канонический сид — первый,
прошедший отбор (старт 5100 → 5101); `SEED_FREE_START` — альтернативный старт для CLI-теста.
"""
CANONICAL_TEACHER_NB_SHA256 = "a3f96e52c6403251159c403cd3b43e82ffb3d859f85ae90d5d7dbefe294e5ace"
CANONICAL_STUDENT_NB_SHA256 = "3b6fc016ab662c84bdbe5aaa30e56bfc32a9e08726980ffbd237cfc31658f9d2"
CANONICAL_NUMBERS_SHA256 = "b7fed9e88f35037ee375ac94b026ca440351062bb83817ca1957b12be8a8f4f3"
CANONICAL_START = 5100       # старт поиска из case.toml
CANONICAL_SEED = 5101        # первый принятый сид поиска от 5100
SEED_FREE_START = 5103
