"""P4-02, PF-4-2: канонический baseline сборки П4 (практика 4 в формате /4, 5 шагов L1→D1→A1→K1→K2).

Канонический сид — 7300 (как в legacy-сборке). SEED_FREE_START = 7301 — старт свободного поиска;
поиск от 7301 принял 7303 (P4-01 §11.13). Каноническая сборка: 70 ячеек (44 markdown, 26 code),
188 ключей numbers.json (output 171 / condition 11 / constant 6), 19 display_data html-таблиц, 1 фигура.
truth.json sha 7064dacf…f634 — байт-в-байт прежний.
"""
CANONICAL_TEACHER_NB_SHA256 = "fb9b894ef03c12d2633d69bd3a557438199f1f7059ac3780f04283a9f0b4750d"
CANONICAL_STUDENT_NB_SHA256 = "f37315a296f273506158bb2b09f85dae7000eaec57361bb5adc8621da8a3b5de"
CANONICAL_NUMBERS_SHA256 = "e33eeb9af667284adb7f99cac162cd22116a2a6ebe5e7c7973a4492f03f0da52"
CANONICAL_TRUTH_SHA256 = "7064dacf2b132caff9bad740eab9c4bc6afae853662edfa7fd57f310fde1f634"
CANONICAL_SEED = 7300
SEED_FREE_START = 7301
SEED_FREE_ACCEPTED = 7303
