# PF-6-3 — отчёт кодера C (соседи P6: удаление /2-артефактов, тесты, PLAN-REG)

Ветка **`PF-6-3`**, worktree `.course-tools/work/pf63` от `main` `168ae11e` (PF-6-2). Спека `specs/P6-01.md`
§10.3. Коммит `PF-6-3: соседи П6 — /4-тесты, p7-final legacy, миграция`. Не push.

## Что было и что сделано

- PF-6-2 уже удалил `/2`-артефакты: `practice-kit/skeletons/p5-cluster/**`,
  `practice-kit/cases/p5-cluster-ecom/**`, `practice-kit/reviews/p5-cluster-ecom@1.json`;
  `export.toml`, `practice-kit/README.md` уже указывают `p6-cluster` / `p6-cluster-ecom`.
  В этой волне эти пути не восстанавливались и не удалялись повторно.
- **`tests/test_ENV34c_p6.py`** — переписан на `/4` (не удалён), **10 passed**: CASE `p6-cluster-ecom`,
  SKEL `p6-cluster`; schema/4, checks_mode=build, extra_rubrics=`rubrics/decide.md`, lectures
  [`12`], часы 1.5, 4 шага `L1→A1→K1→K2` (data-prep/validate/estimate/present), 20 tools,
  context_blocks 23 (n: 5/3/5/5), детекторы rubric/present.md и числа 2.20 в K2, сборка/CLI
  seed 8296, P1–P10/scenario (srm_ok, base_rate, guard_rate, primary_missed), student 8 ячеек,
  ENV-135, numbers 164, verdict hold / ni_verdict «не доказано» / decision_plan.
- **`tests/test_ENV34a.py`**: `PILOT` теперь `p6-cluster` (используется в двух параметризациях
  `[PILOT, P7]`), `/4`-счётчик `found_v4 == 6`; старые `/2`-проверки переведены на `LEGACY = p7-final`
  с его content-литералами: шаги L1/D1/A1/K1/K2/K3, types, self_ids {L1,D1,A1}, machine_checks
  `counts_consistent…`, M-srm, title K2 «Графики и таблица к решению», банк `06-p7-decision.md`,
  `effect_primary`, rubric design «Подход к расчёту размера выборки не выбран», hours 3.0,
  warn-only 30→35 и 30→25 (сумма self 90), exercise на M-variance; `_publish_mismatch` понимает
  `publish_p6`; сборки `p5-cluster-ecom` → `p7-final-ecom`.
- **`tests/test_ENV08.py`**: `PILOT_SKELETON` → `p7-final` (единственный оставшийся `/2`-пилот:
  p6-cluster уже `/4`, поэтому legacy `analyze_practice`-тесты на нём невалидны); ожидания
  возвращены к `[self×3, warmup, intro, checkpoint×3, wrapup]`, (in_class, self)=(60,90),
  old-rule детектор `180 != 90`. `test_ENV08b.py` не менялся: счётчика `found_v4` в нём нет
  (он живёт в `test_ENV34a.py`, там 6).
- **`tests/test_ENV55.py`**: удалён `/2`-кейс `p5-cluster-ecom`; guard-тест переведён на
  единственный legacy `/2` `p7-final-ecom` (`P7_CASE`, item П7, `practices/24. `); `/4`-разрешение
  графиков дополнено `"П6"`.
- **`tests/test_P1_05_kit.py`**: P27 case-список `p5-cluster-ecom` → `p6-cluster-ecom` (та же
  позиция); попутно `B.CASE_OPTIONAL` ожидает `seed_select` (новая опция P6 из PF-6-2 — иначе
  падал `test_dgp_id_and_closed_key_sets`). **`tests/test_P1_07_kit.py`**: тот же case-список,
  `/4`-каталоги + `p6-cluster`. **`tests/test_P1_10_teacher.py`**: p5-cluster убран из
  «не тронутых» (остался p7-final-ecom), из «без extra_rubrics» (остался p7-final), git-diff
  проверка — только p7-final. **`tests/test_P1_10_kit.py`**, **`tests/test_PF_00_kit.py`** — без
  правок (прошли).
- **`practice-kit/migration/П6.toml`** — актуализирован под /4: notebook/generator — новая папка
  `П6. Кластерные AB тесты на практике`, `skeleton = "p6-cluster"`, `case = "p6-cluster-ecom"`,
  note с 4 шагами; старые `step = "K3"` (3 элемента) сведены к `K2` (present). ENV-134 тест — 33 passed.
- **`specs/PLAN-REG.md`** — в Р-4 добавлена запись «Исполнено в PF-6-3»: П6 `/4`, slug
  `p5-cluster*` → `p6-cluster*`, старые удалены/переписаны, `test_B13_P6.py` не переименовывается.
  `test_B13_*` в этой волне не переименовывались.

## Прогоны (PYTHONUTF8=1, из worktree)

- `tests/test_ENV34c_p6.py` → **10 passed**.
- `tests/test_ENV34a.py` → **91 passed** (после последней правки warn-only проверен отдельный
  cli_exit_codes; до неё 90 passed + только он).
- `tests/test_ENV34d.py` → **33 passed**.
- `tests/test_ENV08.py` → только предсуществующий `test_ENV29_part1_generator_reproducible`
  (KeyError seed у генератора кластерной практики); остальные проходят.
- `tests/test_ENV55.py + test_P1_05_kit.py + test_P1_07_kit.py + test_P1_10_kit.py +
  test_P1_10_teacher.py + test_PF_00_kit.py` → 80 passed + 1 failed (`test_dgp_id_and_closed_key_sets`
  из-за нового `seed_select`), после правки `B.CASE_OPTIONAL` этот тест отдельно **passed**
  (итого 81).
- `tests/test_ENV08b.py` не перезапускался (не менялся; известный предсуществующий l01 headless).
  Полный прогон не запускался.

## Отклонения/примечания

- В §10.3 `test_ENV08.py` указано `PILOT_SKELETON p5-cluster → p6-cluster`, но `p6-cluster` — `/4`,
  и ENV133-тесты `_skeleton_nb()` ожидают `/2`-поля `kind/minutes`; поэтому PILOT_SKELETON
  направлен на единственный оставшийся `/2`-пилот **p7-final** (как и предложено для legacy
  в ENV34a). Иначе обе ENV133-проверки падали бы по схеме.
- В §10.3 для ENV55 предложен «legacy-кейс /4» (`p5-bayes-ecom`); guard-тест проверяет
  срабатывание стража именно на `/2`-сборке, а `p5-bayes-ecom` — `/4`. Использован
  оставшийся `/2`-кейс `p7-final-ecom` (item П7, practices/24. ).
- `found_v4`-счётчик — в `test_ENV34a.py`, не в `test_ENV08b.py`.
- Для `test_ENV34a` арифметика ENV-133: P7 имеет 3 self-фазы по 30 (90), а не 1.5-часовой
  p6-cluster /4; old-rule детектор ожидает 180 != 90.

## Файлы коммита

`tests/test_ENV08.py`, `tests/test_ENV34a.py`, `tests/test_ENV34c_p6.py`, `tests/test_ENV55.py`,
`tests/test_P1_05_kit.py`, `tests/test_P1_07_kit.py`, `tests/test_P1_10_teacher.py`,
`practice-kit/migration/П6.toml`, `specs/PLAN-REG.md`, `reports/coder-PF-6-3.md`.
