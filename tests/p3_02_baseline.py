"""P3-02, PF-3-2: канонический baseline сборки П3 (практика 3 в формате /4, 5 шагов L1→D1→A1→K1→K2).

Канонический сид — 3412 (как в legacy-сборке); SEED_FREE_START = 3413 — первый свободный сид
(сборка со свободного сида проходит requires, см. P3-01 §10.2/§12 A11).
Каноническая сборка: 68 ячеек, 133 ключа numbers.json (output 118 / condition 9 / constant 6),
22 html-таблицы display_data, 1 фигура; truth.json sha 6d07356f… (байт-в-байт прежний).
"""
CANONICAL_TEACHER_NB_SHA256 = "ccf7c868db624a9f6eb7879e85e0ae943c0d4e471911d6dd8d26d63f5af8834f"
CANONICAL_STUDENT_NB_SHA256 = "fc09f47f007cb4ff26b4247ac7bedcd6670a635bb32c369ee7b2e6cc718960b2"
CANONICAL_NUMBERS_SHA256 = "bb15edbfa9ad2b536db72217abd7ddcb6dce50b5ef1a1008db36dc4062a0d613"
CANONICAL_TRUTH_SHA256 = "6d07356f5a6651d7ceb92de050ad91f300bebbd7f5e9f1691e0448faa6b661ef"
CANONICAL_SEED = 3412
SEED_FREE_START = 3413
