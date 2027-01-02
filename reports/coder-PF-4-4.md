# PF-4-4 — отчёт кодера C (соседи и документация, П4)

Ветка **`PF-4-4`**, worktree `.course-tools/work/pf44` от `main` `82894eaa` (PF-4-3). Спека `specs/P4-01.md`
v1.1 §10.4. Коммит `PF-4-4: соседи П4 на /4/p5-cluster и документация`. Не push.

## Что сделано

- `tests/test_ENV08.py` — `PILOT_SKELETON` → `p5-cluster/skeleton.toml` (единственный /2-пилот 1.5 ч);
  ENV133: 2 self-фазы (L1 25 + A1 30 = 55), в классе 60, детектор 145 != 90; p4 теперь /4 без minutes.
- `tests/test_ENV34a.py` — `PILOT` → `p5-cluster`: `found_v4 == 4` («PF-4: /4 — П1, П2, П3 и П4»);
  шаги p5 `L1,A1,K1,K2,K3`; типы `data-prep/validate/estimate/design/decide`; self `{L1,A1}`;
  все негативы под контент p5: machine_checks K2 (`n_plan_matches_tool`…), `M-unit`, `M-unit` в
  context-блоке, `bank = 05a-p5-clusters.md`, `effect_user`, `T-ni`→exercise (блок после intro),
  рубрика design «Объём взят на глаз…», `B.build` → `p5-cluster-ecom`, `ids` p5-cluster.
  Хелперы теста: `publish(\s*"имя"` допускает перенос строки и цифры в имени (`mcse_cr1`);
  проверка «нет цифр в arrive/question» — `\d\d` (CR1 и 1 + CV² — не номера занятий);
  stub в self — `text/L1.md`; warn-only — `minutes = 25` → 35 (hours=1.5, правило суммы self не
  срабатывает); 91 passed.
- `tests/test_ENV34c_p4.py` — **переписан на /4** (не удалён), 10 passed: schema/4, checks_mode=build,
  extra_rubrics, lectures 04/07/09/П2, 5 шагов L1→D1→A1→K1→K2 и типы, 12 tools, context_blocks 31,
  детекторы (удалённая `rubrics/present.md`, число в K2), сборка/CLI/сид 7300, P1–P10 и scenario
  (effect_large), student 8 ячеек /4, ENV-135, вердикт rollout / stop_day 10 / cohorts_verdict.
- `tests/test_ENV55.py` — `/4`-графика («П1», «П2», «П3», «П4»); подсадка стража ENV-166 на
  `/2`-пилот кластерной практики. После PLAN-REG это **П6**: item `П6`, путь `practices/23. `,
  `P5_CASE = "p5-cluster-ecom"` (slug остался p5-cluster). В таблице §10.4 указано «П5, practices/22»
  (состояние до PLAN-REG) — сверил с `export.toml` (П5 → p6-bayes-ecom, П6 → p5-cluster-ecom).
- `tests/test_P1_07_kit.py` — в /4-список добавлен `p4-sequential`; `test_P1_10_kit.py`,
  `test_P1_10_teacher.py`, `test_PF_00_kit.py` — без правок (PF-4-3/PF-4-1 уже учли).
- `PLAN.md:82` и шапка `practice.ipynb` П4 уже согласованы: `I.04, I.07, I.09, I.П2` /
  `**Опирается на:** 04, 07, 09, П2` — сверено, не менял. README П4 после ENV-60 паспортной строки
  не содержит.
- `docs/PROGRESS.md` — запись PF-4-1…PF-4-4. `specs/PF-PLAN.md` — строка PF-4 → **done (2027-01-02)**.
  ADR не требуется. `reports/coder-PF-4-4.md` — этот отчёт.

## Прогоны (PYTHONUTF8=1, из worktree)

- `test_ENV34a.py` → **91 passed**; `test_ENV34c_p4.py` → **10 passed**.
- `test_ENV55.py test_P1_07_kit.py test_P1_10_kit.py test_P1_10_teacher.py test_PF_00_kit.py -q`
  → **60 passed**.
- `test_ENV08.py test_ENV08b.py -q` → 30 passed, **2 failed**:
  - ENV08 `test_ENV29_part1_generator_reproducible` — KeyError `seed` в генераторе кластерной
    практики (предсуществующее; отчёт REG-2);
  - ENV08b headless `l01: пропали свёрнутые решения` — наследство переписанной лекции 01, не PF-4
    (практика p6 проходит).
- `test_P1_05_kit.py` не менялся в PF-4-4 (sha П4 обновлён в PF-4-3; по отчёту PF-4-3 зелёный);
  `test_PF_common.py` — 40 passed по PF-4-3. Полных прогонов не запускал.

## Отклонения / примечания

- `found_v4`-счётчик живёт в `test_ENV34a.py`, не в `test_ENV08b.py` (в ENV08b его нет).
- Пункт подсадки ENV-55 — П6, не П5 (свап PLAN-REG: п. 2.3 NUMBERING/README); путь practices/23.
- В `test_ENV34c_p4.py` намеренно не дублируются все P4 I/S-проверки — они в `test_P4_teacher.py` и
  `test_P4_stats.py` (PF-4-3).

## Файлы коммита

`tests/test_ENV08.py`, `tests/test_ENV34a.py`, `tests/test_ENV34c_p4.py`, `tests/test_ENV55.py`,
`tests/test_P1_07_kit.py`, `docs/PROGRESS.md`, `specs/PF-PLAN.md`, `reports/coder-PF-4-4.md`.
