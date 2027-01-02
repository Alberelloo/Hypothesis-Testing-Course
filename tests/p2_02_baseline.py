"""P2-02, PF-2-2: канонический baseline сборки П2 (практика 2 в формате /4, 5 шагов D1→L1→A1→K1→K2).

Канонический сид — 2038 (первый, прошедший отбор requires каркаса p2-checkout; старт 2038);
SEED_FREE_START — альтернативный старт для CLI-теста сид-независимости (2039 занят, 2040 свободен).
Каноническая сборка (без --seed): 60 ячеек, 83 ключа numbers.json, 1 фигура, 9 html-таблиц,
15 ячеек шагов × (narrative/solution), 4 шага-рубрики + рубрика записки (extra_rubrics).
Student — 8 ячеек, sha 0b44d586…; truth.json — sha 2b16333f… (сид 2038; ср. P2-01 §8 I11).
"""
CANONICAL_TEACHER_NB_SHA256 = "41cd6a780e8b59a2f84821c4c9a46a9b07393db1e68825013d08d511150fb102"
CANONICAL_STUDENT_NB_SHA256 = "0b44d58695bbf6d8ed44c91644f2221f73e663c2820d429b1815643ea0d074c8"
CANONICAL_NUMBERS_SHA256 = "587f8c36d6bab7e431f636fb407e3e90aab0fa80ee5d39c37a7c9493bcbe527e"
CANONICAL_TRUTH_SHA256 = "2b16333f9c401d65e025f19cfeef54a0a4beca33cb1fe9d1c8133fa7c63138f5"
CANONICAL_SEED = 2038
SEED_FREE_START = 2040
