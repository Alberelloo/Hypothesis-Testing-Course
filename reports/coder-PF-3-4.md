# PF-3-4 — отчёт кодера C (соседи и документация, П3)

Ветка **`PF-3-4`**, worktree `.course-tools/work/pf34` от `main` `b3874b4f` (PF-3-3). Спека `specs/P3-01.md`
v1.1 §10.4 (+ §11 п. 5, 12). Коммит `PF-3-4: соседи П3 на /4/p4, PLAN I.06 и документация`. Не push.

## Что сделано

- `tests/test_ENV08.py` — `PILOT_SKELETON` → `p4-sequential/skeleton.toml`; ожидания ENV133 для p4
  совпали с прежними (3 self ×30, in_class 60/self 90, детектор 180 != 90). p3 теперь /4 без minutes.
- `tests/test_ENV34a.py` — `PILOT` → `p4-sequential`: `/4`-счётчик `found_v4 == 3` («PF-3: /4 — П1, П2 и
  П3»); шаги/типы p4 (K2 → present); все подстановки — по skeleton p4: `machine_checks` K2
  (`trajectory_matches_key`…), `M-srm`, `M-msprt`, банк `04-p4-sequential.md`, `effect_stop` (вместо
  `effect_primary`), `T-ztest`→exercise на M-stop-блоке (вне self/warmup), рубрика design
  «Функция траты…», сборки → `p4-sequential-ecom`; `ids` параметров → p4-sequential.
- `tests/test_ENV34c_p3.py` — **переписан на /4** (не удалён), 10 passed: валидатор --strict; schema/4,
  checks_mode=build, extra_rubrics, lectures 02/05/06, 5 шагов L1→D1→A1→K1→K2 и типы, 10 tools,
  rubric/solution/check и machine_checks, context_blocks = I + n/discussion (30), детекторы
  «удалённая рубрика present.md» / «число 2.20 в K2», сборка+CLI повторяема (seed 3412), P1–P10 и
  scenario, student 8 ячеек /4, ENV-135 (PLACEHOLDER_RX, маскировка ссылок), подмена числа → BuildError,
  вердикт hold.
- `tests/test_ENV55.py` — `/4`-графика теперь («П1», «П2», «П3»); подсадка ENV-166 на `/2`-пилот
  `P4_CASE = "p4-sequential-ecom"` (П4, `practices/21. …`).
- `tests/test_P1_07_kit.py` — в /4-список добавлен `p3-offline`.
- `tests/test_P1_10_kit.py`, `test_P1_10_teacher.py`, `test_PF_00_kit.py` — проходят без правок
  (PF-3-3 уже учёл p3 /4; TOOL_NAMES в PF_00_kit расширены ещё в PF-3-1).
- **Опора П3 (решение lead, P3-01 §11 п. 5):** `PLAN.md:81` — I.02, I.05 → **I.02, I.05, I.06**;
  шапка `1. Дизайн и анализ экспериментов/П3. Тестирование в оффлайн/practice.ipynb` —
  `**Опирается на:** 02, 05, 06`. **README П3** после ENV-60 паспортной строки «Опирается на» не несёт
  (README занятия — без паспорта; test_B02 явно требует её отсутствия), поэтому «та же строка» в README
  невозможна — синхронизирована шапка ноутбука (ENV-60: источник опор — PLAN + шапка ноутбука).
  `tests/test_B02.py` TARGET П3 +06 и исключение INV-4 `("П3","06")` (06 — опора по билету,
  в теле старого /2-ноутбука не упоминается); `test_B03.py` DEPS_EXPECTED, `test_ENV56.py` DEPS,
  `test_ENV60.py` DEPS → +06. (`skeleton.toml` уже был lectures 02/05/06; его комментарий не менял,
  чтобы не менять хэш blocks.json.)
- `docs/PROGRESS.md` — запись PF-3-1…PF-3-4. `specs/PF-PLAN.md` — строка PF-3 → **done (2027-01-02)**.
  ADR не требуется. `reports/coder-PF-3-4.md` — этот отчёт.

## Прогоны (PYTHONUTF8=1, из worktree)

- `pytest tests/test_ENV34a.py tests/test_ENV34c_p3.py tests/test_P1_07_kit.py -q` → **111 passed**
  (91 + 10 + 10).
- `pytest tests/test_B02.py tests/test_B03.py tests/test_ENV56.py tests/test_ENV60.py -q` → **300 passed**
  (после +06 и исключения B02).
- `pytest tests/test_ENV55.py tests/test_P1_10_kit.py tests/test_P1_10_teacher.py tests/test_PF_00_kit.py -q`
  → **50 passed**.
- `pytest tests/test_ENV08.py tests/test_ENV08b.py -q` → 30 passed, **2 failed**:
  - ENV08 `test_ENV29_part1_generator_reproducible` — KeyError `seed` в генераторе кластерной практики
    (предсуществующее, отчёт REG-2);
  - ENV08b headless `…l01: пропали свёрнутые решения` — наследство переписанной лекции 01, не PF-3
    (часть практики p6 проходит).
- Полных прогонов не запускал; по PF-3-3: `test_P3_*` 31 passed, `test_PF_common` 30 passed.

## Файлы коммита

`PLAN.md`, `1. Дизайн и анализ экспериментов/П3. Тестирование в оффлайн/practice.ipynb`,
`tests/test_ENV08.py`, `tests/test_ENV34a.py`, `tests/test_ENV34c_p3.py`, `tests/test_ENV55.py`,
`tests/test_P1_07_kit.py`, `tests/test_B02.py`, `tests/test_B03.py`, `tests/test_ENV56.py`,
`tests/test_ENV60.py`, `docs/PROGRESS.md`, `specs/PF-PLAN.md`, `reports/coder-PF-3-4.md`.

## Примечание к таблице §10.4

Счётчик `found_v4` в этом репозитории живёт в `tests/test_ENV34a.py`, не в `test_ENV08b.py` (в ENV08b
его нет); обновлён там `2 → 3`. README П3 после ENV-60 не содержит паспортной строки «Опирается на»;
синхронизирована шапка `practice.ipynb` П3 (`**Опирается на:** 02, 05, 06`) и ожидания тестов.
