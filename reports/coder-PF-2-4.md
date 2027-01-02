# PF-2-4 — отчёт кодера C (соседи и документация)

Ветка **`PF-2-4`**, worktree `.course-tools/work/pf24` от `main` `b1edab53` (PF-2-3). Задача — `specs/P2-01.md`
§10.4: переключить соседние тесты со старого p2 `/2`, docs. Коммит `PF-2-4: соседи П2 на /4/p3 и документация`.
Не push.

## Что сделано

- `tests/test_ENV08.py` — `PILOT_SKELETON` → `p3-offline/skeleton.toml`; ENV133: 3 self-фазы p3, (in_class,
  self_minutes) = (60, 90), детектор старого правила 180 != 90. Остальные тесты файла проходят; ENV29
  generator_reproducible — предсуществующее (см. ниже).
- `tests/test_ENV34a.py` — `PILOT` → `p3-offline`: шаги `L1,D1,A1,K1,K2,K3` (data-prep/design/validate/
  estimate×2/decide), self {L1,D1,A1}; все негативы переведены на контент p3 (машиночитаемые списки,
  минуты K2/S, ids D1/A1/M-unit, банк `05-p3-trust-clusters.md`, `effect_primary`, `extra_rubrics/tools`
  в TOP_KEYS_V4, registry `case.units`, пустая ячейка рубрики p3, one-line NUMBERS и т.д.); `/4`-список
  {П1, П2}; сборки one-line NUMBERS → `p3-offline-ecom`; 91 passed.
- `tests/test_ENV34b.py` — CASE остаётся `p2-checkout-ecom` (/4): allowed_constants читаются из skeleton;
  `seed_search.from == 2038`, rejected пуст (новый поиск стартует с принятого сида, проверка rejected
  заменена); плейсхолдеры — `S.PLACEHOLDER_RX` (LaTeX `{{` в формулах p2 не плейсхолдер); литерал
  в templates — по новой фразе «Решение — одно слово…»; student — 8 ячеек /4 (brief/data/task/criteria +
  решение + 3 заглушки), а не work-/answer-K1..K3; required keys — `n_a` вместо `fpr`; 15 passed.
- `tests/test_ENV55.py` — `/4` теперь П1 и П2 (фигуры разрешены, `allow_media=True`); подсадка стража
  ENV-166 — на `/2`-пилот `p3-offline-ecom` (П3, `practices/20. …`); 13 passed.
- `tests/test_P1_07_kit.py` — `STEPS = [L1,A1,K1,K2]` (K3 удалён P1-10), `проверки: 4/4 ok`;
  `test_i5_checks_mode_default_is_old_behaviour`: `/4` — p1 и p2, остальные /2 без `checks_mode`;
  10 passed (было 5 предсуществующих падений).
- `tests/test_ENV08b.py` — `PRACTICE = "p6"` (PLAN-REG: П6 — кластерная, у неё /2-practice в env; p5 —
  Байесовские /3), маркер берётся из текста после жирного `<strong>` (innerText вставляет переводы строк),
  `_clean_md` понимает маркеры списков. Итог 5 passed, 1 failed — в конце headless-тест l01:
  «пропали свёрнутые решения» (наследство L01, не PF-2; см. ниже).
- `tests/test_ENV65.py` — без правок (6 passed): CASE p2 уже работает на /4.
- `docs/PROGRESS.md` — запись PF-2-1…PF-2-4 (факты и коммиты).
- `specs/PF-PLAN.md` — строка PF-2 помечена **done (2027-01-02)**. `PLAN.md` не менялся; ADR не требуется.
- `reports/coder-PF-2-4.md` — этот отчёт.

## Прогоны (PYTHONUTF8=1, из worktree)

- `test_ENV34a.py` → **91 passed**; `test_ENV34b.py` → **15 passed**; `test_ENV55.py` → **13 passed**;
  `test_P1_07_kit.py` → **10 passed**; `test_ENV65.py` → **6 passed**.
- `test_ENV08.py` → 24 passed, **1 failed** — `test_ENV29_part1_generator_reproducible` (KeyError `'seed'`
  в генераторе кластерной практики; было на main до PF-2 по отчёту REG-2, не трогали).
- `test_ENV08b.py` → 5 passed, **1 failed** — `…headless_practice_hides_solutions_and_marks_self_work` в
  заключительной проверке лекции `l01` («пропали свёрнутые решения `<details class=solution>`») —
  лекция 01 переписана ранее (L01-04), не PF-2; практика p6 в этом тесте проходит.
- `test_ENV34e.py`, `test_ENV34e_b.py` → 5 failed (снимок/bundle: l01 generate_wb_new_year_express.py и
  bank/index.md) — не связаны с PF-2, в §10.4 не входят, не трогали.
- `test_PF_00_kit.py` — 58 passed в прогоне PF-2-3 (до наших правок; файл не меняли). `test_P1_10_kit.py`,
  `test_P1_10_teacher.py`, `test_P1_05_kit.py` — зелёные по отчёту PF-2-3 и без изменений в PF-2-4.
- Полных прогонов не запускал (тайм-бокс lead).

## Остаточные красные вне объёма PF-2-4 (отмечено)

- ENV08: ENV29 generator_reproducible (предсуществующее).
- ENV08b: l01 «пропали свёрнутые решения» (наследство L01; наш фикс PRACTICE=p6 довёл тест до этой точки).
- ENV34e/ENV34e_b: 5 failed (L01/bank snapshot; не PF-2).

## Файлы коммита

`tests/test_ENV08.py`, `tests/test_ENV08b.py`, `tests/test_ENV34a.py`, `tests/test_ENV34b.py`,
`tests/test_ENV55.py`, `tests/test_P1_07_kit.py`, `docs/PROGRESS.md`, `specs/PF-PLAN.md`,
`reports/coder-PF-2-4.md`.
