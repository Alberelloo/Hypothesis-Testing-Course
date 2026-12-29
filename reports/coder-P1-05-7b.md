# P1-05-7b — отчёт кодера B: R1, R2, N2 (кейс П1)

База — `a4aefee5` (ревью `specs/P1-05.md` §12.1). Правки — только по R1/R2/N2, без ресида и смены данных.

## R1 — `rubrics/estimate.md`

Строки «Выбор подхода и основание» и «Условия применимости» переписаны по ревью:
- «Не достигнут» — среднее индивидуальных $X_i/Y_i$ или дисперсия по всем заказам без единицы рандомизации;
- «Частично» — наивная SE по первым заказам без обоснования;
- «Достигнут» — `var_ratio_delta`/`ratio_effect` **или** наивная SE по первым заказам
  (SD выручки первых заказов / √n заказов) с обоснованием «один первый заказ на посетителя →
  формулы совпадают» и числом сравнения. Верный наивный расчёт больше не штрафуется.

## R2 — наивная SE по первым заказам

- `solution/K1.py`: `NUMBERS` + `naive_se_a`, `naive_se_b`, `naive_vs_delta` (было 25 → 28 ключей;
  всего реестр 85 → **88**). `naive_se_g = SD(first_revenue первых заказов группы g) / sqrt(x_g)`;
  `naive_vs_delta = "совпадают до округления"`, если округлённые до десятых `naive_se_a/b` совпадают
  с `se_ratio_a/b` дельта-метода, иначе `"расходятся"`.
- `solution/A1.py`: формат `se_ratio_a/b` — `f2` (27.32 ₽, 25.65 ₽) для числового сравнения.
- `check/K1.py`: проверка наивной SE = SD/√n по группе (из `visitor_level`, `ddof=1`), близость к
  дельта-методу (≤1 %), строка `naive_vs_delta` строится из тех же округлённых чисел.
- `templates.toml` K1.discussion: «Наивная SE по первым заказам (SD выручки первых заказов / √n
  заказов): A — {{n.naive_se_a}} ₽ против {{n.se_ratio_a}} ₽ у дельта-метода, B — {{n.naive_se_b}} ₽
  против {{n.se_ratio_b}} ₽ — {{n.naive_vs_delta}}. Причина: первый заказ один на посетителя, поэтому
  формулы совпадают; при нескольких событиях на посетителя и положительной корреляции значений внутри
  него наивная формула занижает — лекция 02, ячейка `l02-delta-method`, раздел «Где ошибаются»».
- Числа канона: `naive_se_a = 27.33` ₽ против `se_ratio_a = 27.32` ₽; `naive_se_b = 25.66` против
  `se_ratio_b = 25.65`; `naive_vs_delta = совпадают до округления`.

## N2 — K3: выручка на нового посетителя

Уточнено «по первым заказам, повторные не включены»: `solution/K3.py` (записка и print),
`templates.toml` K3.task / K3.discussion, `text/K3.md`, `skeleton.toml` (compute/arrive),
`check/K3.py` (assert фразы в записке).

## Регенерация

- `compose p1-clt-delta-ecom` → `llm/blocks.json`.
- Канонический сид 5101: teacher sha `df4e3a4d7f0b98c90513175277fb45d7ae1c5768d3fa09893d9e8ce76a861301`,
  student не изменился `3b6fc016ab662c84bdbe5aaa30e56bfc32a9e08726980ffbd237cfc31658f9d2`,
  numbers `d74e6e3114046a453db7ee2473e20642676397a9780b97713c64ab1523cf9734` (88).
- `practice-kit/reviews/p1-clt-delta-ecom@1.json`, `tests/p1_02_baseline.py` — teacher/numbers sha.
- `tests/test_P1_05_case.py` (NUMBERS_COUNT 88, required-ключи, наивные числа, I10, N2-фраза),
  `tests/test_ENV34c_p1.py`, `tests/test_P1_02_kit_seed.py` — счётчики 85 → 88.
- `tests/p1_02_fake_builder.py` не менялся: student-ноутбук побайтно прежний.

## Проверки

- `practice_kit validate practice-kit/skeletons/p1-clt-delta --strict` → OK (0/0).
- `tests/test_P1_05_case.py tests/test_P1_05_teacher.py tests/test_ENV34c_p1.py` → 25 passed.
- `tests/test_P1_02_kit_seed.py` → после коммита (требует чистого `practice-kit/cases`).
