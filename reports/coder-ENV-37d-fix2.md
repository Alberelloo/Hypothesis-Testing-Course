# Отчёт кодера — ENV-37d-fix2: AI-трек и тесты П3 после перехода на синтетику

Задача: убрать последствия удаления старых файлов П3 (`data/generate_pilots.py`, `data/pilot_stores.csv`, коммит
`2429754` ENV-37d) в тестах и AI-треке. Границы: `ai-track/generators.toml`, `tests/test_AI_*.py`,
`tests/test_ENV36.py`, `tests/test_B01.py`, этот отчёт. Папка П3, `env/**`, `figures/**`, `practice-kit/**`,
`tests/test_ENV01.py`, `site/build_site.py` не тронуты.

Коммит: `ENV-37d-fix2: AI-трек и тесты П3 после перехода на синтетику` (хеш — в конце отчёта, после коммита
дописан в §8).

## 1. AI-track: `ai-track/generators.toml`, таблица `[p3]`

Было (генератор на панели Rossmann через kagglehub): `path_glob = "*/П3. */data/generate_pilots.py"`, `seed = 2027`,
`truth = "scenario_truth"`, `outputs = ["pilot_stores.csv"]`, `network = true`, `offline_check` про DL-05.

Стало (генератор practice-data/1, `data/manifest.json`):

```toml
[p3]
lesson = "П3"
path_glob = "*/П3. */data/generate_data.py"
seed = 2042                      # SEED генератора = data_seed манифеста (practice-data/1)
schema = "practice-data/1"
check = "check_scenario"         # (legend, weekly, good, store_type, params) — самопроверка C0–C3
truth = "truth_rows"             # (data) — строки truth_pilot.csv длинным форматом
truth_file = "truth_pilot.csv"
outputs = ["sales.csv", "stores.csv"]
network = false
offline_check = "самопроверка C0–C3 на собственной синтетической панели генератора (ENV-37d)"
```

В шапке файла оговорка DL-21 («истина не пишется файлом») пополнена: для П3 с ENV-36/ENV-37d (specs/ENV-37.md §D)
ключ истины пишется файлом `truth_pilot.csv`, который `env/practice.py` не кладёт в раздачу. `truth = "truth_rows"`
— по аналогии с `[p4] truth = "scenario_truth"`: имя функции, дающей строки ключа.

Больше в AI-треке ничего не менялось: реестр читают только тесты (`grep generators.toml ai-track/` — пусто);
подсистема вариантов П3 (`ai-track/variants/p3/make_key.py`, `build.py`, `cells.toml`, `synthetic_rossmann.py`,
фикстуры `variants-p3`, кейс `p3-group-offline`) целиком построена на старом генераторе (`weekly_panel`,
`generate(seed, params)`, `scenario_truth`, `pilot_stores.csv`, kagglehub-ячейка `cell-006`) и нуждается в
редизайне под `generate_data.py` — это отдельная задача (см. §5), здесь она не переписывалась.

## 2. `tests/test_AI_26.py` — переписан под новый генератор

Путь к генератору — из реестра (`ROOT.glob(registry()["path_glob"])`, ровно один файл), загрузка — локальный
`runpy.run_path` (хелпер `tests/_ai_p3_panels.py::load_generator` подменяет `weekly_panel` и для нового
генератора неработоспособен; сам файл не в границах, из него взят только `network_blocked`).

| Тест | Что держит теперь |
|---|---|
| `test_inv_1_offline_subprocess` | `python -I`, сокет заблокирован: `check_scenario(generate(2042))` проходит, печатает `'n_good': 855`, `'pool_a': 60`, `'n_stockout': 26`; сид генератора = реестру = `data["seed"]` |
| `test_inv_2_negative` (6 мутаций) | C0 ×2 (магазин 13 объявлен пригодным; пригодных 854), C1 ×2 (пул 59+21; магазин пула в списке директора), C2 (без товара 25, а не `int(80·1/3)=26`), C3 (`check_uplift_other=0.06 > a`) — каждая даёт `AssertionError` с префиксом своего условия; исходная легенда проходит |
| `test_inv_3_ast_structure` | `check_scenario`/`truth_rows` на верхнем уровне; префиксы C0–C3 в `assert msg`; в `__main__` вызов `check_scenario` стоит до первого `write_csv` (самопроверка до записи файлов), последний оператор — `print`; `generate` без ветвлений |
| `test_inv_4_truth_deterministic` | `truth_rows(data)` детерминирована; глобальные значения = `TRUE_PARAMS`/`SEED`/`WAVE1_START`/`WAVE2_START` генератора; по каждому пригодному магазину — ровно три ключа, `len == 3·good.sum()`; kind/unit — из закрытого `TRUTH_META` |
| `test_inv_5_real_panel` | **удалён**: внешней панели нет (slow + `skipif AI_P3_PANEL_DIR`); побайтная воспроизводимость закоммиченных файлов держит `tests/test_ENV37d.py::test_env37d_generator_reproduces_committed_data` (ENV-157) и `…_two_runs_same_bytes` (slow) |
| `test_inv_6_registry` | таблица `[p3]` — точное равенство; `path_glob` резолвится в один файл; `outputs` и `truth_file` лежат в `data/`; манифест: `schema == "practice-data/1"`, `data_seed == 2042`, таблицы = `outputs` |

Что ушло вместе со старым генератором: `scenario_truth(params)` и величины `revenue_uplift_*` (чек + трафик)
— в practice-data/1 ключ истины другой структуры (глобальные параметры + `traffic_uplift`/`check_uplift`/
`stockout_if_treated` по магазинам), их держат INV-4 и `test_ENV37d.py`. INV-2 старой версии (обмен «большой ↔
маленький» магазин без товара) неприменим: C2 нового генератора проверяет число, а не «наибольших». Итог:
10 тестов (было 11 с параметризацией), все зелёные.

## 3. `tests/test_ENV36.py` — переписан: остался только инвариант (е)

Инварианты (а)–(д) проверяли состав старых файлов (`pilot_stores.csv`, `generate_pilots.py`); их содержание
уже держит `tests/test_ENV37d.py`. Куда переехала каждая проверка (буквы — по постановке ENV-36):

| ENV-36 | Теперь держит (`tests/test_ENV37d.py`) |
|---|---|
| (а) в данных ученика нет столбцов истины; закрытый список столбцов | `test_env37d_p3_passport_and_legend` (столбцы `stores.csv` — закрытый список паспорта), `test_env37d_manifest_follows_practice_data_1` (в манифесте нет имён ключа), `test_env37d_p3_validates_clean` (валидатор: 0 ошибок, `truth.leak`/`column.forbidden`) |
| (б) `truth_pilot.csv` содержит истину, согласованную с параметрами генератора | `test_env37d_truth_long_key_from_generator` (глобальные значения = `TRUE_PARAMS`/SEED, средние эффектов по форматам ≈ 0.05/0.025), `test_env37d_p3_passport_and_legend` (области ключа: global + 855 магазинов; 26 без товара ⊆ пул), `test_env37d_generator_reproduces_committed_data` (один прогон = закоммиченные файлы байт-в-байт) |
| (в) раздача без `truth*`, данные байт-в-байт | `test_env37d_handout_without_truth_and_key_names` |
| (г) детектор: столбец истины в копии данных — красный | `test_env37d_detector_truth_column_in_copy_red`, `test_env37d_detector_edited_value_breaks_manifest_sha` |
| (д) ноутбук читает истину только из `truth_pilot.csv` | `test_env37d_truth_reaches_notebook_only_via_key_file` (единственная ячейка `cell-041`, `TRUE_PARAMS` в коде нет, `truth[` ×3), `test_env37d_notebook_reads_schema_names_only` (нет `pilot_stores` и старых имён) |
| (е) `figures/p3/manifest.json` собран по текущему ноутбуку и файлам фигур | **осталось в `test_ENV36.py`**: `test_ENV36_figures_rebuilt_for_current_notebook` — `notebook_sha256` = sha256 ноутбука, у каждой фигуры light/dark файл существует и его sha256 совпадает |

Почему (е) оставлено здесь, а не выброшено: `tests/test_ENV47.py::test_env47_rollout_complete` проверяет то же
по всем занятиям, но через `xfail`, а не отказ; жёсткой проверки для П3 больше нигде нет. Нюанс: буквальная
проверка (б) «файл отслеживается git» (`git ls-files`) не перенесена — файл зарегистрирован слоем
`PINNED_EDITS_37D` в `test_AI_core_untouched.py` (существует и ровно sha256) и воспроизводится генератором.
Шапка файла переписана: история ENV-36 → ENV-37d и таблица соответствия (выше) — в docstring.

## 4. `tests/test_AI_28.py`

- `_constant_values`: путь к генератору — из `ai-track/generators.toml` (`K.generator_path()` из `make_key.py`
  жёстко ссылался на удалённый `generate_pilots.py` → `FileNotFoundError`). `BUSINESS_SIZE` — по-прежнему
  единственный top-level Assign (40); `PRE_WEEKS`/даты — из `cell-004`, порог — из вывода `cell-057` (2.00).
- `test_inv3_no_first_pair_constants_in_task_md`: положительный контроль детектора взял текущий порог из
  `_constant_values()` (было набрано руками «порог 1.83%» — число старой панели). Инвариант тот же: в `task.md`
  нет ни одной константы первой пары.
- INV-5 (запись правок П3 после базы `d74dd70`): `P3_LATER_EDITS = {practice.ipynb: ("ENV-09e", "ENV-36",
  "ENV-37d"), README.md: "ENV-37d"}` — иначе `untouched_errors` краснел: ноутбук и README меняли
  `cda1293` (ENV-36) и `2429754` (ENV-37d, README переписан) — задачи вне записи. Что им разрешено менять
  относительно родителя, держит слой `PINNED_EDITS_37D` (`test_AI_core_untouched.py::test_env37d_p3_layer_guards`).
  В `test_inv5_p3_env09_layer_is_outputs_only_and_live`: `foreign_commits` — по всей записи; на родителе
  коммита ENV-09e запись неприменима → красный ровно по обоим файлам записи с «санкционированной записи нет»
  (был красный только по ноутбуку — README тогда равнялся базе). В `test_inv5_p3_detector_mutations_are_red`:
  правка README сверх версии коммита записи даёт «README.md: ≠ версии коммита …» вместо «изменён относительно
  базы» — детектор срабатывает и называет файл, как и прежде. Проверки слоя ENV-09e (только outputs/execution_count,
  мутации) не менялись.
- `test_inv4_end_to_end` (slow): `skip(reason=VARIANT_REDESIGN)` — исполняет вариант на панели через `K.open_panel`.

## 5. Тесты подсистемы вариантов П3 — помечены `skip` с явной причиной

Причина одна (константа `VARIANT_REDESIGN` в каждом файле): «ENV-37d-fix2: вариант П3 AI-трека построен на
удалённых в 2429754 generate_pilots.py/pilot_stores.csv и kagglehub-панели; нужен редизайн под
data/generate_data.py — отдельная задача». Помечены только тесты, которым нужны панель/сборка вариантов:

- `tests/test_AI_27a.py` (5): `test_inv_2_cells_execute_on_synthetic`, `test_inv_4_accept_iid_rejects_m2`,
  `test_inv_4_accept_seasonal_passes`, `test_inv_4_legend_c1_rejected`, `test_inv_3_key_valid_check_key`.
  Остались: `cells.toml` ↔ ноутбук (`test_inv_2_cells_exist_code_no_stub`, `test_inv_2_kagglehub_cell_refuses_without_stub`),
  `accept` как чистая функция, known_errors.
- `tests/test_AI_27b.py`: `test_inv_1_offline_build_deterministic`, `test_inv_1_deterministic_with_adv_matches_fixture`
  (slow), `test_inv_5_max_candidates_exhausted`, `test_inv_5_acceptance_rate` (slow), `test_inv_6_parity_real_panel`
  (slow), параметр `fresh` теста `test_inv_3_key_fields_not_columns`. `test_inv_3_keys_valid_and_check_key`
  разделён: половина про ключ фикстуры — `test_inv_3_keys_valid_and_check_key` (без фикстуры `fresh`, работает),
  половина про свежую сборку — `test_inv_3_fresh_keys_valid_and_check_key` (skip). Отказы до панели
  (`test_inv_7_refusals`), фикстура/коридор/`artifacts_not_in_git` — работают.
- `tests/test_AI_24c.py` (2): `test_inv3a_key_cell_assert_rejects_candidate`, `test_inv3b_tolerated_assert_in_reason`
  (`B3.main` на синтетической панели). Остальные инварианты AI-24c (в т.ч. П4) не тронуты.
- `tests/test_AI_28.py`: `test_inv4_end_to_end` (все ключи).

Снимать `skip` — вместе с редизайном `ai-track/variants/p3/` под `generate_data.py` (нет `weekly_panel`, нет
`scenario_truth`, легенда и панель порождаются вместе, `cell-006` читает локальные CSV, детектор утечки —
валидатор practice-data/1).

## 6. `tests/test_B01.py`

- Строки 753 (`ALLOWED_COURSE`) и 891 (`EXPECTED_N`) со ссылкой `П3. Тестирование в оффлайн/data/generate_pilots.py`
  **не менялись**: это исторические записи о коммитах `B01:` (`_b01_commits()` = `git log --grep`), а не ссылки на
  дерево. `test_inv_8_only_allowed_files` и `test_inv_11_diff_volume` читают `git show --numstat` тех коммитов:
  замена имени сделала бы их красными («нет в диффе»). Диагноз отчёта `coder-ENV-37d-p3-layer.md` («ссылки на
  старый генератор») к этим строкам неприменим — в Docker они зелёные.
- Единственная правка — `ALLOW` для INV-1b: `("П3", "practice.ipynb", "по уровню продаж 1.02", 1)`. Детектор старой
  нумерации (`OLD = 1\.0[1-8]|…`) ловил в новом markdown П3 (cell-086) число `1.02` — это PSI по уровню продаж из
  вывода `cell-085` («PSI … 1.02, … 0.51»), не номер лекции. Точный фрагмент, тот же приём, что B10c (`\hat R \le 1.01`).
  Красным этот тест был уже на HEAD до моей правки (в Docker).

## 7. Проверки

Docker (`course-tests:latest`, `--network none`, рабочее дерево смонтировано в `/work`):

```
python -m pytest tests/test_AI_26.py tests/test_AI_27a.py tests/test_AI_27b.py tests/test_AI_24c.py \
                 tests/test_AI_28.py tests/test_ENV36.py tests/test_B01.py -q -m "not slow" \
                 -p no:cacheprovider --no-header -rfEs
529 passed, 14 skipped, 4 deselected in 139.09s (0:02:19)      exit 0
```

14 skipped = 11 с причиной `VARIANT_REDESIGN` (§5) + 3 прежних skip в `test_B01.py` (файл вне папки занятия;
семинар без путей к данным ×2). 4 deselected — slow. До правок на HEAD тот же набор в Docker: 15 failed, 39 passed,
16 errors, 5 deselected (отчёт `coder-ENV-37d-p3-layer.md`, §7) — все они закрыты либо правкой, либо явным skip.

Хост (`.venv-tests`, только для отладки): `test_AI_26.py` 10 passed; `test_AI_27b.py::test_inv_7_refusals` и
`test_AI_24c.py::test_p4_stop_nonzero_exit` на хосте красные по причинам окружения (cp866-stderr; `tmp_path`
pytest внутри репозитория → «--out внутри репозитория»), в Docker зелёные.

Сборка сайта на хосте: `python site/build_site.py` → `lessons: 24 … env: lessons 24, slides 494`, rc = 0.

## 8. Коммит и что не закрыто

Коммит: `git log -1 --grep ENV-37d-fix2` (хеш — в финальном сообщении кодера форману). Файлы: `ai-track/generators.toml`,
`tests/test_AI_26.py`, `tests/test_AI_27a.py`, `tests/test_AI_27b.py`, `tests/test_AI_24c.py`, `tests/test_AI_28.py`,
`tests/test_ENV36.py`, `tests/test_B01.py`, этот отчёт; чужие незакоммиченные файлы (`build_presentation/*`) не индексировались.

Не в границах кодера — передано форману:
1. `tests/test_ENV01.py::test_ENV01E_diff_within_whitelist` будет красным на этом коммите: в `ALLOWED_RX` нет
   строк для шести файлов задачи (файл кодеру запрещён). Нужные строки (рядом с блоком ENV-37d-fix, ~стр. 797):
   `r"^ai-track/generators\.toml$"`, `r"^tests/test_AI_26\.py$"`, `r"^tests/test_AI_27a\.py$"`,
   `r"^tests/test_AI_27b\.py$"`, `r"^tests/test_AI_24c\.py$"`, `r"^reports/coder-ENV-37d-fix2\.md$"`.
2. `tests/README.md` («История правок»): нет записи ENV-37d-fix2 (skip вариантов П3, запись INV-5, allowlist B01).
3. Отдельная задача бэклога: редизайн `ai-track/variants/p3/` (make_key, build, cells.toml, фикстуры, кейс
   `p3-group-offline`) под `data/generate_data.py` — после него снять 11 skip из §5.
