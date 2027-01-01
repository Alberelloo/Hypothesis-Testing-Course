# L01-04 — отчёт кодера

**Спека:** `specs/L01-04.md` v1.3 (v1.1 — граница запрета остатков до `l01-01-demo`; v1.2 — для l01
`backend=None`; v1.3 — `ported`/`base_i` и `ported_outputs`).
**Ветка:** `l01-04`, worktree `.course-tools/work/l01-04`. **Репозиторий:** только Hypothesis-Testing-Course
(синь с Teacher/student/Lectoria — отдельный этап, не выполнялась). Коммит(ы) — см. `git log` ветки.

## Что сделано

- **Ноутбук 01** (`1. Дизайн и анализ экспериментов/01. Статистика в Python. Бутстрап/lecture.ipynb`):
  71 ячейка (удалена [24], [54] перенесена после [45]); выданы устойчивые `metadata.id` (11 новых
  `l01-04-*`); правки §6.A внесены по всем 31 содержательному пункту; A/B-кейс переписан на разность
  медиан времени доставки (20000 на группу, 40/36, σ=0.8, B=5000, без фильтров); A/A-блок отдельный
  (R=300, n=2000, B=400); таблица методов — 3 столбца и 9 строк. Тексты вердиктов — по напечатанным
  числам финального прогона.
- **Кадры:** `env/frames/l01/manifest.json` + `frame-00.png` … `frame-19.png` (20 значений `n`, `B=200`,
  дефолт 30 — `frame-01.png`), генератор `env/frames_l01.py` (берёт код `l01-04-demo` из ноутбука,
  `Agg` + `plt.show` no-op + `fig.savefig`), встраивание `_attach_frames` в `env/build.py`
  (валидация схемы/PNG/sha256, `BuildError` при нарушении; без манифеста — no-op).
  `env/js/render.js` + `env/css/app.css`: `.frames-panel` в статическом чтении (слайдер, data-URI,
  подпись значения и «B = 200 — зафиксировано при сборке»); без ядра и сети.
- **Документы:** `env/README.md` — раздел «Предрасчитанные кадры демо (L01-04)»;
  `docs/decisions/0065-l01-predframes.md`.
- **Тесты/стражи:** новый `tests/test_L01_04.py` (INV-L0104-01…07, имена `test_l0104_NN_*`) и
  `tests/l0104_registry.json` (71 ячейка + метаданные ноутбука + `ported_outputs` для `rWVQEMQKDMKY`).
  Перебазированы: `tests/p106_registry.json` (запись 01; 8 `ported` l01 с `i`/`base_i`, у
  `rWVQEMQKDMKY` — `rebased: L01-04`), `tests/test_P1_06.py` (два числа 1281/344 + цикл
  `test_p106_ported_cells` по контракту v1.3), `tests/test_ENV40.py` (L01_CELL 29→28, `#cell-28`,
  `#head-54`, и индекс заголовка A/B 55→54 в тесте «заголовок не в первой строке» — это константа
  индекса l01 в разрешённом файле), `tests/test_V1.py` (`("l01.ipynb","l01-04-ab-calc"): 1`),
  `tests/test_AI_core_untouched.py` (слой `l0104_problems`, точное совпадение с реестром для `01`,
  иначе прежнее сравнение с BASE), `tests/test_L01_01.py` (два содержательных теста кластера/блока),
  `tests/test_ENV01.py` (узкое расширение `ALLOWED_RX += [...]` для L01-04).

## Команды и фактические результаты

Все нативные прогоны — с `TEMP/TMP/TMPDIR` внутри `site_out/`; для тестов AI-core, копирующих
длинные пути, использован `--basetemp=R:\b` (R: — subst на `site_out\t`, физически внутри worktree).

| Команда | rc | Результат |
|---|---|---|
| `.venv-tests/Scripts/python.exe env/frames_l01.py` | 0 | «кадры l01: 20 шт.»; PNG 37–44 КБ, манифест с sha256 |
| `.venv-tests/Scripts/python.exe site_out/L01-04-1/exec_nb.py` (перевыполнение через `execute_notebook(..., backend=None, lesson='01')`) | 0 | 71 ячейка, 74.0 с; error-выводов нет; 12 `image/png` (в т.ч. 2 у `rWVQEMQKDMKY`, 1 у `l01-04-ab-calc`); stdout A/B: медианы 39.95/36.05, разность −3.90, 95% ДИ (−4.58, −3.13), p=0.0002, истина −4.00 накрыта; A/A: 0.057 и 0.063; покрытие: OLS 0.857, парный 0.944, дикий 0.945, разница +0.001 (SE 0.004, 0.24 SE) |
| `.venv-tests/Scripts/python.exe site/build_site.py` | 0 | `env: lessons 24, slides 503`; `l01.json`: 71 ячейка, 21 слайд, `frames` только у `l01-04-demo` (20 data-URI) |
| `.venv-tests/Scripts/python.exe env/build.py --check` | 0 | «Итог: 24 из 24 ok» |
| `.venv-tests/Scripts/python.exe -m pytest tests/test_L01_04.py -q -m "not slow"` | 0 | 7 passed, 1 deselected (13.38 с) |
| `... -m pytest tests/test_L01_04.py -q -k "l0104_07"` | 0 | 1 passed (170.84 с; свежий прогон `backend=None`, stdout A/B и A/A совпал с сохранённым) |
| `... -m pytest tests/test_P1_06.py -q -m "not slow and not aggregator"` | 0 | 16 passed |
| `... -m pytest tests/test_ENV40.py -q -m "not slow and not aggregator"` | 0 | 11 passed |
| `... -m pytest tests/test_ENV26.py -q` | 0 | 3 passed (ENV-103/104, чтение без ядра) |
| `... -m pytest tests/test_AI_core_untouched.py -q --basetemp=R:\b` | 0 | 17 passed (включая отрицательные контроли на копиях базы) |
| `... -m pytest tests/test_L01_01.py -q -k "block_section or cluster_section"` | 0 | 2 passed |
| `... -m pytest tests/test_V1.py -q -m "not slow and not aggregator" -k "not corpus_total"` | 0 | 27 passed, 4 deselected |
| `... -m pytest tests/test_ENV01.py -q -k "diff_within_whitelist"` | 1 | единственный красный — давний чужой `.github/workflows/publish_versions.yml` (F7); проверено после коммита |

## Красные тесты и отклонения

1. **`test_V1.py::test_inv_2_corpus_total_is_195` и `..._detector_added_or_removed_raster_is_red`** — красные
   из-за давнего несоответствия счётчика корпуса: фактический счёт 189 против `AUDIT_TOTAL=192`,
   итого 200 против 203. L01-04 это не вызвало: у l01 было 11 растров «аудита» и осталось 11; новая
   ячейка `l01-04-ab-calc` (+1 растр) зарегистрирована в `ENV58_RASTERS`, `EXPECTED_TOTAL`
   пересчитан. После перебазирования списка `ENV58_RASTERS` дифф даёт то же расхождение −3;
   не чинил (не входит в задачу, F7 список неполон).
2. **`tests/test_ENV01.py::test_ENV01E_diff_within_whitelist`** — красный только по чужому
   `.github/workflows/publish_versions.yml` (F7), перечисленные в §6.E пути L01-04 добавлены.
3. **`tests/test_L01_01.py`** — два теста по §6.E.6 зелёные; остальные давние красные (F7) не трогались.
4. **Мини-демо** (исходные 61–71 / новые 60–70) не менялось — проверяется побайтным сравнением с
   `9f314725` в `test_l0104_03_*`.
5. **Среда:** сохранённые `stderr`-потоки tqdm/предупреждений matplotlib после прогона удалены из
   outputs ноутбука (как и в исходном HEAD, где `stderr`-выводов нет); stdout и PNG получены
   исполнением, руками числа не правились. `NOTEBOOK_BACKEND` не менялся.

## Критерий → доказательство

| Критерий §8/инвариант | Доказательство |
|---|---|
| 1. §7 все пункты | `tests/test_L01_04.py` → `test_l0104_01..04_*` (7 passed) + отчёт; смысл и математика — на приёмку оркестратора |
| 2. 71 ячейка, id, исполнение, числа прозы | `test_l0104_01_structure_and_anchors`, `test_l0104_02_*`, `test_l0104_04_*`, slow `test_l0104_07_execution_and_rebased_guards` (passed) |
| 3. манифест/20 PNG, `frames` в l01.json, 24/24, детерминизм | `test_l0104_05_manifest_generator_and_build` (7 passed; две сборки совпали по sha256 `l01.json`; `24 из 24 ok`) |
| 4. чтение: слайдер без ядра, у других занятий нет | `test_l0104_06_reading_static_structure`, `test_l0104_06_reading_slider_headless` (headless Edge через `test_ENV26._headless`, 0 запросов к ядру, l06 без панели); `test_ENV26.py` 3 passed |
| 5. INV-01…07, стражи | новый тест: 7 nonslow + 1 slow passed; `test_P1_06.py` 16 passed; ENV40 11 passed; AI-core 17 passed; V1 27 passed (кроме давнего счётчика); ENV01 — только чужой путь |
| 6. коммит только путей §2, сообщение L01-04 | см. `git log` / `git show --stat`; `IMPROVEMENT-BACKLOG.md` и `specs/L01-04.md` не staged |
| 7. смысловая приёмка | за оркестратором GLM 5.4 |
| 8. синхронизация трёх репозиториев/Lectoria | **не выполнялась** на этом этапе (по заданию); задача не закрыта до её проведения |

## Открытые вопросы

Нет нерешённых вопросов по коду: три расхождения спеки с реальностью (граница запрета остатков —
v1.1; `backend=None` для image/png — v1.2; перебазирование `ported`/`ported_outputs` — v1.3)
зафиксированы и реализованы по решениям оркестратора. Вне L01-04 остаются давние красные из F7 и
расхождение счётчика `test_V1` (п. 1 выше).

## Доработка по приёмке оркестратора (ветка `l01-04-v2`, от main `f2f8df88`)

В новом worktree `.course-tools/work/l01-04-v2` по `reports/orchestrator-L01-04.md` §3.1–3.2:

- `l01-04-ab-verdict` (ячейка 56): «…мин). на рисунке справа» → «…мин). На рисунке справа»; числа и смысл
  не менялись.
- `l01-04-when` (ячейка 58): «A/A-проверка подтверждает, что…» заменено на честную формулировку:
  «Это согласуется с номинальными 5%: в этой симуляции доли близки к 5%, но это проверка на одном
  генераторе, а не доказательство калибровки критерия и интервала.» Числа 0.057/0.063 и 300 сохранены.
- `v5-01-se-loglog` (ячейка 16): «Подчеркнуть:» → «Главное:»; остальной текст не менялся.
- `docs/decisions/0065-l01-predframes.md`: статус — «в рамках L01-04 (спека v1.3)» вместо v1.1.
- Перегенерированы зависимые хеши: `tests/p106_registry.json` — `cells[16/56/58].sha256`, `changed`
  (16, 56, 58 уже были changed), `reading.lectures.l01.visible_sha256` =
  `reading.all.l01.visible_sha256` = `c94972baff5b930597a99da0186c2300bca54838addc9755965f4ec5005bc823`;
  `numcheck_before["01"]` пересчитан — без изменений; `tests/l0104_registry.json` — `source_sha256`
  ячеек 16/56/58; `notebook_meta_sha256` и `ported_outputs` не менялись. Форматирование реестров
  (CRLF/compact) сохранено, дифф минимальный.

| Команда (worktree `l01-04-v2`) | rc | Результат |
|---|---:|---|
| `.venv-tests/Scripts/python.exe site/build_site.py` | 0 | `env: lessons 24, slides 503` (после правок и восстановления CRLF ноутбука) |
| `.venv-tests/Scripts/python.exe env/build.py --check` | 0 | «Итог: 24 из 24 ok» |
| `pytest tests/test_L01_04.py tests/test_P1_06.py tests/test_ENV40.py -q -m "not slow and not aggregator"` | 0 | 35 passed, 19 deselected (63.26 с) |
| `pytest tests/test_AI_core_untouched.py -q --basetemp=R:\b` (TEMP на subst → `site_out\t`) | 0 | 17 passed (5.36 с) |

Старые артефакты `specs/L01-04.md` и `reports/orchestrator-L01-04.md` в коммит доработки не включены.
Пункт §3.3 (новый параметризованный тест битых манифестов §10A) — зона тестера, в этот коммит не входит.
Синхронизация §11 не выполнялась; задача остаётся in progress.
