"""P5-01, PF-5-2: канонический baseline сборки П5 (практика 5 в формате /4, 4 шага D1→A1→K1→K2).

Канонический сид — 1393 (как в legacy-сборке). SEED_FREE_START = 1395 — свободный старт
(1394 занят, 1395 принят). Каноническая сборка: 53 ячейки (34 markdown, 19 code), 153 ключа
numbers.json (output 130 / condition 20 / constant 3), 13 display_data html-таблиц, 1 фигура,
13 stream-выводов. truth.json sha df1f4cc1…9bdcf (case = p5-bayes-ecom).
v1.1 (PF-5-5): зазор сумма/квадратура в A1.n3 — пороговое утверждение (платформо-устойчивый вывод).
"""
CANONICAL_TEACHER_NB_SHA256 = "6637074ba6eae2e6a3bdca470dd7887995f8d16f8c963e04d1aac25ba164ad7d"
CANONICAL_STUDENT_NB_SHA256 = "f95fc36338f4969866f3dae1a4f28ba5bc82483bdc1479357f0b7a3d83039ae4"
CANONICAL_NUMBERS_SHA256 = "12c91898cd64c5578acdde3d4d7ae304b7af79730646c5c0909a18dd6896bd70"
CANONICAL_TRUTH_SHA256 = "df1f4cc1436ffa5aeedfd15fce83715503d89c947aa1a70e5e6d0a5699c9bdcf"
CANONICAL_SEED = 1393
SEED_FREE_START = 1395
