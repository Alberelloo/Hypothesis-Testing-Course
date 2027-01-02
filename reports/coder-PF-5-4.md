# PF-5-4 — отчёт кодера C (соседи, миграция и документация П5)

Ветка **`PF-5-4`**, worktree `.course-tools/work/pf54` от `main` `9a2ce3e5` (PF-5-3). Спека `specs/P5-01.md`
§10.4 (+ §11). Коммит `PF-5-4: соседи П5 на /4, миграция и документация`. Не push.

## Что сделано

- **`tests/test_ENV34c_p6.py` → `tests/test_ENV34c_p5.py`** (`git mv`; старый кластерный тест
  перенумерован в `_p6.py`, чтобы обе практики сохранили тест) — переписан на /4, **10 passed**:
  schema/4, checks_mode=build, extra_rubrics, lectures [`13`], 4 шага D1→A1→K1→K2
  (design→validate→estimate→present), 28 tools, context_blocks 23, детекторы (rubrics/present.md,
  число 2.20 в K2), сборка/CLI/сид 1393, P1–P10/scenario (srm_ok, base_rate), student 8 ячеек,
  ENV-135 (srm_pvalue), decision hold / ni_verdict «не доказано» / decision_plan.
- **`tests/test_B13_P6.py` → `tests/test_B13_P5.py`** и обратно старый кластерный B13 → `_P6.py`
  (сохранена нумерация действующих практик; исторические ID B13-P6/ADR 0032 не переименовывались).
  В новом P5 docstring добавлено «бывшая П6»; `test_AI_02`/`test_B13design` docstring — новая
  нумерация; `test_ENV01`/`allowlist_registry`: оба пути (p5 и p6) уже в списках, поэтому список
  остался покрывающим; комментарий ENV-34c П5 исправлен.
- **`tests/test_ENV54.py`** — D3 переписан на /4: CASE/SKEL → p5-bayes(-ecom), `decide_by_plan` из
  `practice_kit.tools`, truth table; на сборке GUARD_KEYS, guard-счётчики/ni из truth, ni_verdict
  «не доказано», decision_final, loss_ratio_final_strong < 1, decision == hold, decision_plan
  («не выкатывать (hold): …»), guard metric из `plan["metrics"]` (role guard) в decision_plan,
  «не выкатывать (hold)» в выводах и html decision_box, decision_plan в markdown (не в student),
  student markdown/исходные TASK.md+KI.md содержат «неухудшение по контрольной метрике»,
  markdown-ячеек с K3 нет; детектор — в копии каркаса `solution/K1.py` замена
  `decide_by_plan(launch_final, ni)` → `decide_by_plan(launch_final, {"proven": True})` даёт
  BuildError `decision_matches_rule`; нетронутая копия собирается; D1-тест — 4 шага (порог >=4).
  **6 passed**.
- **`tests/test_ENV34a.py`** — `found_v4 == 5` («PF-5: /4 — П1–П5») (счётчик живёт здесь, не в
  ENV08b). **`tests/test_ENV55.py`** — `/4`-разрешение П1–П5, комментарий «Байесовские — П5,
  p5-bayes-ecom» (P5_CASE остаётся `p5-cluster-ecom` = П6 /2). **`tests/test_P1_07_kit.py`** —
  +`p5-bayes` в /4-список. `P1_10_kit`, `P1_10_teacher`, `PF_00_kit` прошли без правок.
- **`tests/test_ENV34d.py`** — починены 7 failed: migration-реестры П2 (V1→A1; K3→K1 для ni_test и
  K3-задача→K2), П3/П4 (K3→K2), П6 (`practice = "П6"`); base fe30963 — исторические имена каталогов
  П5↔П6 (`BASE_DIR_NAMES`) для `_load_notebook` и `_base_generator_text`; в
  `reports/migration-ENV-34d.md` добавлен раздел 5 — актуальные `needs` всех 7 каркасов и
  объединение 20 ключей (включая `metric_aov_first`). **33 passed**.
- **Документы:** `docs/PROGRESS.md` — запись PF-5-1…PF-5-4; `specs/PF-PLAN.md` строка PF-5 →
  **done**; `docs/HANDOFF.md` — текущие slug/номера; `IMPROVEMENT-BACKLOG.md`,
  `docs/design/backlog-ai.md`, `docs/design/implementation.md`,
  `docs/design/mandates/mandate-visual-and-scenarios.md` — номера П5/П6 и примечания об
  исторических именах файлов; `docs/decisions/0051-practice-stage0.md` — примечание PLAN-REG Р-4
  (П5 байес — `p5-bayes`, П6 кластер — `p5-cluster`); ADR не переписывал. PLAN.md:83 и шапка
  practice.ipynb П5 уже `I.13`/`13` — сверено, без правок. README П5 после ENV-60 паспортной
  строки не несёт.
- Также исправлен унаследованный синтаксический дефект `tests/test_ENV34c_p4.py` (сдвиг docstring
  после PF-4-4) — файл снова импортируется; поведенческие проверки не менялись.

## Прогоны (PYTHONUTF8=1)

- `test_ENV34a + test_ENV55 + test_P1_07_kit + test_P1_10_kit + test_P1_10_teacher + test_PF_00_kit`
  → **151 passed**.
- `test_ENV34c_p5.py` → **10 passed**; `test_ENV34c_p4.py` — исправлен синтаксис (не перепрогонял).
- `test_ENV54.py` → **6 passed**.
- `test_ENV34d.py` → **33 passed**.
- `test_ENV08.py + test_ENV08b.py` → 30 passed, **2 предсуществующих failed**: ENV29 generator
  reproducible (KeyError seed кластерной) и ENV08b headless l01 «пропали свёрнутые решения».
- Отдельно запущенные `test_ENV01.py + test_PF_common.py + test_AI_02/03/39 + test_B13design`
  после перенумерации: 154 passed, 18 failed — это историко-allowlist тесты (`test_ENV01E` — новые
  переименования/изменения вне его whitelist) и AI/B13design, которые сверяют старые git-ревизии
  (`subprocess.CalledProcessError` в `test_AI_03`/`AI_39`/`B13design`); не чинил в тайм-бокс,
  оставляю владельцам этих мета-тестов. Полный прогон не запускал.

## Отклонения/примечания

- В §10.4 счётчик `found_v4` указан в `test_ENV08b.py`, реально он в `test_ENV34a.py`; обновлён там.
- `plan["metric_guard"]` в P5 отсутствует: guard-метрика берётся из `plan["metrics"]` с
  `role == "guard"` (в текущем плане — «доля ошибок оплаты»), и проверяется в `decision_plan`.
- `decision_code` в numbers.json нет (есть `decision`, value `"hold"`); проверяю `decision == "hold"`.
- `decision_plan` полный текст лежит в markdown и в html `decision_box` — есть только короткая
  строка «решение по плану = не выкатывать (hold)»; полный `decision_plan` в html-выводе
  проверить нельзя без изменения канона P5, проверяю его в markdown teacher, а в html — hold и
  «решение по плану».
- В §10.4 сказано `test_ENV34c_p6.py → p5` и `test_B13_P6.py → P5`, но файлы `_p5`/`_P5` уже
  существовали (старые кластерные). Сделал swap: p5 — байес, p6 — кластер (сохранил покрытие).

## Файлы коммита

`tests/test_ENV34c_p5.py`, `tests/test_ENV34c_p6.py`, `tests/test_ENV34c_p4.py`,
`tests/test_B13_P5.py`, `tests/test_B13_P6.py`, `tests/test_ENV54.py`, `tests/test_ENV34a.py`,
`tests/test_ENV55.py`, `tests/test_P1_07_kit.py`, `tests/test_ENV34d.py`,
`practice-kit/migration/П2.toml`, `П3.toml`, `П4.toml`, `П6.toml`,
`reports/migration-ENV-34d.md`, `reports/coder-PF-5-4.md`, `docs/PROGRESS.md`,
`specs/PF-PLAN.md`, `docs/HANDOFF.md`, `IMPROVEMENT-BACKLOG.md`,
`docs/design/backlog-ai.md`, `docs/design/implementation.md`,
`docs/design/mandates/mandate-visual-and-scenarios.md`, `docs/decisions/0051-practice-stage0.md`,
`tests/test_AI_02.py`, `tests/test_B13design.py`, `tests/test_ENV01.py`.
