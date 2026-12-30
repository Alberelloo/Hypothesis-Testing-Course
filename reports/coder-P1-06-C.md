# P1-06, волна 1c — кодер C: лекции 13–17

**База:** `main` @ `e5446387` (тег `pre-p1-06`), бриф `reports-local/p1-06-briefs.md` (кодер C),
спека `specs/P1-06.md` (ревизия от 2026-12-30).
**Статус:** правки в рабочем дереве, **без коммита** (по указанию lead); сторож
`tests/test_AI_core_untouched.py` **не изменялся** — его правит кодер F (ребаза, волна 4; подтверждено lead).
Рабочие артефакты и скрипты — `.course-tools/work/p106/coder-c/`.

## 1. Стоп-проверка §2.1 — сошлась

Замер по JSON-модели (`metadata.slideshow.only is True`) до правки:

| лек | ячеек до | `slideshow` до | `only` (удалено) | vis без `only` | ячеек после | снято `slideshow` | `slideshow` осталось |
|---|---|---|---|---|---|---|---|
| 13 | 97 | 27 | **17** | 0 | 80 | 10 | 0 |
| 14 | 57 | 29 | **18** | 0 | 39 | 11 | 0 |
| 15 | 73 | 25 | **17** | 0 | 56 | 8 | 0 |
| 16 | 87 | 38 | **2** | 13 | 85 | 36 | 0 |
| 17 | 108 | 43 | **32** | 0 | 76 | 11 | 0 |
| **Σ** | **422** | **162** | **86** | **13** | **336** | **76** | **0** |

Числа `only` (17, 18, 17, 2, 32) и `slideshow` (27, 29, 25, 38, 43) = §2.1 спеки — расхождений нет.
Все 86 `only`-ячеек — `markdown`, без `outputs`. После правки: 336 ячеек, ни одной с `metadata.slideshow`;
`course_viz` в source л13–л17 не встречается ни до, ни после (0 ячеек — переносить `cv.color`/`cv.archetypes` нечего).

## 2. Что сделано

### 2.1 Ноутбуки `13…17/lecture.ipynb` — JSON-модель

- Удалены все `only`-ячейки (86). У всех остальных ячеек убран ключ `metadata.slideshow`
  (76: 10/11/8/36/11); `metadata.id` и прочие ключи `metadata` не трогались.
- Формат каждого файла сохранён: `indent` как в исходнике (13/14/16 → 2, 15/17 → 1),
  `ensure_ascii=False`, LF, финальный `\n`. Перед правкой проверен byte-exact round-trip
  `json.loads → json.dumps` — true для всех 5, затем запись `write_bytes` (без newline-трансляции).
- diff numstat (только ноутбуки): 13 `+10/−336`, 14 `+11/−349`, 15 `+8/−336`, 16 `+36/−182`,
  17 `+11/−621`. Все 76 добавленных строк — следствие снятия `slideshow`: 65 — `"id": "…",` → `"id": "…"`
  (комма перед удалённым блоком) и 11 — `"metadata": {},` (ячейки, у которых metadata была только
  из `slideshow`: 11 в л17). Других добавленных строк нет.
- **Сохранённые ячейки неприкосновенны:** для всех 336 проверено `source` (список) == до,
  `outputs` == до, `execution_count` == до, `cell_type` == до, `metadata` == до без `slideshow`,
  порядок тот же; множества id после = до минус 86 `only`-id (id — `metadata.id`, а для л17
  основной id — top-level `cell["id"]`, `metadata.id` там у vis-ячеек и 2 служебных; в проверке
  идентификатор = `metadata.id` или top-level `id`). Л17: 76 top-level id (`cell-000…`) сохранены.
- Л16: все **13 `vis20-16-*`** сохранены дословно (source sha256 до == после), снят только `slideshow`:
  `vis20-16-essence`, `types-plan`, `model-defs`, `method-analysis`, `regression`, `significance-plan`,
  `fisher-thesis`, `weighted-z`, `hmp`, `viz-thesis`, `viz-plan`, `forest-thesis`, `funnel-thesis`.
  Других `vis`-id в л13–л17 после правки нет (все 86 удалённых — `vis26-*`; список — приложение A).
- Л15 (ядро) — только удаление `only`-ячеек и снятие `slideshow`; тексты/источники/выводы не менялись.

### 2.2 `assets/` лекций 13–17

- Л14: удалены варианты тем `assets/l14_thompson-light.gif` и `assets/l14_thompson-dark.gif`;
  `assets/l14_thompson.gif` оставлен (встроен в markdown `UBAROSULhbwY`).
- Л13: локальных файлов `assets/` нет (ссылка `assets/case_studies/probability_densities.html` — внешний URL).
- Л16 `meta_analysis_example.pdf`, л17 `playbook/*.md` — содержание, не трогались.
- Других `-light.*`/`-dark.*`, статических дублей, `make_figures.py`, `__pycache__` в л13–л17 нет.

### 2.3 Тесты

Удалены (по классификации «защищают только удаляемый презентационный слой»):

| файл | строк | предмет |
|---|---|---|
| `tests/test_VIS26_13.py` | 1344 | колода/слайды л13 (VIS-193.13…196.13) |
| `tests/test_VIS26_14.py` | 1081 | колода/слайды л14 |
| `tests/test_VIS26_15.py` | 1081 | колода/слайды л15 |
| `tests/test_VIS26_16.py` | 1037 | колода/слайды л16 (включая 2 удалённых `vis26-16-*`) |
| `tests/test_VIS26_17.py` | 1096 | колода/слайды л17 |
| `tests/test_VIS20.py` | 1454 | планы/колоды л02+л16 (VIS-168…173; слайды VIS-19) |

Адаптировать нечего: все проверки — `deck`/слайды/`slideshow`/слайды-only и «чтение не изменилось»
(digest до==после в рамках того же deck-эксперимента). После P1-06 ни слайдов, ни `slideshow` нет.
Остальные тесты, ссылающиеся на удалённые id (test_VIS08a, VIS22, VIS13/14/15/16/17, test_VIS18 и т.д.),
и сторож **не трогались** — по сообщению lead это волны 3 (E) / 4 (F).

### 2.4 Чего не делал (границы)

Не трогал: П1–П7, `practice-kit` (вкл. `export.py`), `env/`, `site/`, `figures/`, `course_viz/`,
`design/`, `docs/`, `specs/`, `README` занятий, `test_AI_core_untouched.py`, прочие тесты;
коммит не делал. `git status` по моим путям: 5 ноутбуков (M), 2 gif (D), 6 тестов (D) + отчёт.

## 3. Доказательства (I4 и др.)

Реестр по ячейкам (id, тип, sha256 `source`; и sha256-агрегат) —
`.course-tools/work/p106/coder-c/registry.json`; до-копии ноутбуков (byte-exact blob `HEAD`, сверено
с `reports-local/p1-06/base/summary.json` `file_sha256`) — `.course-tools/work/p106/coder-c/before/<лек>.ipynb`.

Агрегат = sha256 от строк `"<id>\t<sha256(source)>\n"` в порядке ячеек (id эффективный: `metadata.id` или top-level `id`).

| лек | source-агрегат сохранённых ДО (== ПОСЛЕ) | файл до (sha256) | файл после (sha256) |
|---|---|---|---|
| 13 | `b5a668e89e762ef349af911ae6d01b69d74e1c8dedeb6dec366dc7fbcce3af7d` | `eb8c08e79355da9972fb93181afd7090d8f2b1569a9d8f663d3f5f92bb69b30c` | `d3811c13dd0673dadd25a6eba6a5d973b0b01c5f65d35ed7c9bd90ee29a21802` |
| 14 | `508a2903f50136c041f639bb79a77005eff1999d9651d1e16c976daa4eacac7d` | `e6eca51f10d04e3b2851982dbd08b890d26d3ea19fa704e3a2afccb104e912f6` | `d4e9c7198f3c24fabfe1eb4c39dea046ae4f4f2b16e0eb491ed673a66a53cd42` |
| 15 | `7b91b7c1e204e42b97b698709e3676fa8c3d89df8d05a475ebc155ff983ed367` | `d7bd3b099fd4606d90db9e4cba01a01944bd9485bf2480d7876244eba6e1b804` | `e77020222fbaae19cf5019d043ad1543bf76ba81412ed14f4fb2e068b47e91f8` |
| 16 | `e063abec8aa0328e5a6a1ce7a669b88b5ecd47f74c89add99f11a814e459de11` | `1843fccfad623af44bdc0b09648bdf0aca7dfefb968e6dacdbdc8b51746dcd9f` | `27fedce8cdad306c6df8241aab093679967bb37e9028200e3dd29eda16d92cd2` |
| 17 | `aa47f61f125c5e9294f2a7d7fe4c9d6e485cbb4807ec91fa06a5060fed99ebd8` | `ef9125bb300951c2642ade431726916c8bad8d4ce6ff8ecf8496623514459490` | `8ae7976a10e9d4e53d8c0c3a51e6085f4c6f2cb3367df3b20f41e78270434ca3` |

Полные хеши файлов до — в `reports-local/p1-06/base/summary.json` (`per_lecture[].file_sha256`), после —
`python -c "hashlib.sha256(...)"`; сохранены в `registry.json`/`verify_notebooks.json`.

Проверки (скрипты в `.course-tools/work/p106/coder-c/`):
- `stopcheck_counts.py` — счётчики §2.1 до правки;
- `verify_notebooks.py` → `verify_notebooks.json` — `PROBLEMS: none`: 336/336 source+outputs+metadata
  (без slideshow)+execution_count равны до, 0 slideshow, 0 `course_viz`, состав/порядок id;
- `build_evidence.py` → `registry.json` — per-cell sha256 source (до==после, агрегаты равны);
- `scan_refs.py` — 302 файла в `1. Дизайн и анализ экспериментов/`, `env/`, `site/`, `design/`,
  `figures/`, `course_viz/` (без tests/docs/specs): 0 вхождений 86 удалённых id; `practice-kit` вне `out/`: 0.
  Совпадения — только в сгенерированных `practice-kit/out/**` (ignored выгрузки, не трогал).

## 4. Исполнение (проверочно)

Прогон всех 5 отредактированных ноутбуков через `tests/exec_helpers.execute_notebook`
(`nbformat.reads`, backend не задан → inline ipykernel; cwd = папка занятия; `cell_timeout=900`,
`total_timeout=2400`), `.venv-tests`:

| лек | c | code-ячеек | text/stream-сигнатур не совпало |
|---|---|---|---|
| 13 | 523.1 | 24 | 18 |
| 14 | 132.3 | 7 | 1 |
| 15 | 286.1 | 20 | 5 |
| 16 | 48.2 | 20 | 5 |
| 17 | 70.0 | 31 | 6 |
| **Σ** | **1059.7** | **102** | **35** |

- Исключений/таймаутов нет: все 5 исполняются сверху вниз до конца.
- Сравнение сигнатуры text/stream/display-подписей с записанными в ноутбуке `outputs`:
  совпало 67 из 102 code-ячеек; 35 расходятся. Расхождения — волатильные части вывода:
  PyMC/Monte-Carlo («took 39 seconds», случайные оценки) и предупреждения с путями окружения
  (в записанных выводах — `/usr/local/lib/python3.12/...`, в .venv-tests — Windows-путь).
  Примеры: l13 `gen002` (stderr-пути), `b10c-wf-fit` («took … seconds»), l14 `gen033`
  (таблица `execute_result`), l15 `gen007`, l16 `gen032`/`b10d-corpus`, l17 `cell-013`/`cell-040`.
  Ни одна из этих ячеек не правилась: `source`/`outputs`/`execution_count` побайтно те же,
  что на базе (§2.1), поэтому расхождение — свойство среды/переисполнения, не следствие волны 1c.
  `outputs` в ноутбуках не перезаписывал.
- Для тестера (I5): «побайтно равны» к записанным в ноутбуке выводам на этих 35 ячейках не
  выполняется уже на базе; baseline надо снимать исполнением в том же окружении и/или
  нормализовать волатильные строки (время сэмплинга, пути, Монте-Карло).
- nbformat.reads(as_version=4) читает все 5; `nbformat.validate` падает на pre-existing
  top-level `cell["id"]` рядом с `metadata.id` (дефект базы, не этой волны) — не использовал.
- Побочный эффект прогона l13 (PyTensor): 204 untracked `tmp*`-файла в папке л13 — удалены.
  В корне репозитория остаются untracked `tmp*.json`/`tmp*` от ядер параллельных прогонов
  (не мои артефакты; в коммит не включать). `git status` по моим путям — только 5 ноутбуков,
  2 gif, 6 тестов и `reports/coder-P1-06-C.md`.

## Приложение A. Удалённые `only`-ячейки (86 id)

- **13 (17):** vis26-13-two-questions, vis26-13-bayes, vis26-13-case, vis26-13-pymc,
  vis26-13-pymc-results, vis26-13-decision, vis26-13-conv, vis26-13-priors, vis26-13-aa-real,
  vis26-13-exact-pvalue, vis26-13-peeking, vis26-13-loss, vis26-13-revenue-model, vis26-13-revenue,
  vis26-13-abc, vis26-13-compare, vis26-13-conclusion.
- **14 (18):** vis26-14-ab, vis26-14-explore, vis26-14-formal, vis26-14-regret,
  vis26-14-strategies, vis26-14-eps, vis26-14-softmax, vis26-14-ucb, vis26-14-ucb1,
  vis26-14-thompson, vis26-14-sim, vis26-14-far-arms, vis26-14-close-arms, vis26-14-interactive,
  vis26-14-ab-vs-bandit, vis26-14-ab-results, vis26-14-adaptive, vis26-14-conclusion.
- **15 (17):** vis26-15-why, vis26-15-model, vis26-15-noise, vis26-15-mixing,
  vis26-15-unbiased, vis26-15-decision, vis26-15-unit, vis26-15-power, vis26-15-gain,
  vis26-15-checks, vis26-15-broken-coin, vis26-15-limits, vis26-15-list-effects,
  vis26-15-blindspot, vis26-15-methods, vis26-15-counterfactual, vis26-15-checklist.
- **16 (2):** vis26-16-quantitative, vis26-16-conclusion.
- **17 (32):** vis26-17-platform, vis26-17-platform-parts, vis26-17-hash, vis26-17-salt,
  vis26-17-hash-quality, vis26-17-hash-aa, vis26-17-power-cost, vis26-17-residual,
  vis26-17-matrix, vis26-17-orthogonality, vis26-17-additivity, vis26-17-additivity-power,
  vis26-17-pairs, vis26-17-pairs-reality, vis26-17-decision, vis26-17-isolate,
  vis26-17-srm-signal, vis26-17-culture, vis26-17-cases, vis26-17-conclusion,
  vis26-17-checklist, vis26-17-review, vis26-17-review-doc, vis26-17-review-errors-1,
  vis26-17-review-errors-2, vis26-17-review-summary, vis26-17-roles, vis26-17-small,
  vis26-17-task, vis26-17-after, vis26-17-srm-runbook, vis26-17-gray.

## Приложение B. Удалённые файлы

- `1. Дизайн и анализ экспериментов/14. Многорукие бандиты (MAB)/assets/l14_thompson-light.gif`
- `1. Дизайн и анализ экспериментов/14. Многорукие бандиты (MAB)/assets/l14_thompson-dark.gif`
- `tests/test_VIS26_13.py`, `tests/test_VIS26_14.py`, `tests/test_VIS26_15.py`,
  `tests/test_VIS26_16.py`, `tests/test_VIS26_17.py`, `tests/test_VIS20.py`.

## Приложение C. Артефакты для тестера/кодера F

`.course-tools/work/p106/coder-c/`:
`before/<лек>.ipynb` (blob HEAD), `before/<лек>.registry.json`, `after/<лек>.registry.json`,
`after/<лек>.removed_ids.json`, `registry.json` (per-cell sha256 source после; агрегаты до==после),
`verify_notebooks.json`, `notebook_stats.json`, `notebooks.diff`, `exec_check.json`, скрипты.
