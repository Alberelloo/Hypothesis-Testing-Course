# Варианты кейса P1 на П5 из движка

Спека: `specs/AI-24.md` (AI-24b). Решения: DL-08…DL-11 (журнал решений AI-трека).

Варианты строит движок DGP (`ai-track/engine/`, пак `ecom`, сценарий `p5_clusters`) на параметрах генератора П5.
Генератор семинара П5 — эталон сверки миграции и fallback; этот каталог его не импортирует и не читает.

варианты различаются реализацией случайности, не параметрами — защита от копирования чисел, не метода (ADR 0033 D1.2).
Коридор каждого параметра `p5_clusters` в `pack.toml` — точка (DL-09).

## Состав

| Файл | Что |
|---|---|
| `build.py` | CLI и `make_variants(entropy, n_accepted, max_candidates, overrides=None, strict=True)` |
| `make_key.py` | `make_key(variant, variant_id, commit)` — ключ по `ai-track/contracts/variant-key.schema.json` |
| `known_errors.toml` | единственное место соответствия «типичная ошибка → ID заблуждения банка» |

## Как запускать (преподаватель)

```bash
python ai-track/variants/p5/build.py --out ../private-repo/p5-build --n-accepted 30
```

- `--out DIR` — обязателен и **вне** репозитория курса (внутри — отказ, код 2, файлы не создаются).
- `--n-accepted N` — сколько принятых вариантов нужно; `--max-candidates M` — предел кандидатов (по умолчанию 20·N).
  Если принятых меньше N после M кандидатов — код 2, реестр всё равно записан.
- `--entropy INT` — по умолчанию `secrets.randbits(128)`; не печатается и не пишется. Без неё по `variant_id`
  зерно не восстановить. Чтобы пересобрать те же варианты, энтропию храните сами в приватном месте.
- `--allow-dirty` — разрешить незакоммиченные изменения в `ai-track/engine` и `ai-track/variants`; без флага —
  отказ (код 2): `generator.commit` в ключе должен описывать код, которым вариант построен.

Зёрна: `SeedSequence(entropy).spawn(2)`; поток 0 → `generate_state(M, uint64) >> 1` — зёрна кандидатов
в `[0; 2**63)`, дубликаты пропускаются; поток 1 → `variant_id = v-<12 hex>` (48 бит, повтор — перевыбор).
Кандидаты строятся по порядку со `strict=True`; принят тот, у кого выполнены все самопроверки C0–C5 и
`closed_form`.

## Выход и куда класть

| Путь в `DIR` | Что | Куда в приватном репозитории |
|---|---|---|
| `registry.csv` | строка на каждого кандидата: `status = accepted/rejected`, `reason` = `""` или `"<проверка>: observed=<число>"` | `variants/registry.csv` |
| `keys/p5-group-clusters/<variant_id>.json` | ключ принятого варианта (`canonical_json`) | `keys/p5-group-clusters/` |
| `data/<variant_id>/assignments.csv`, `orders.csv` | таблицы студента | раздача варианта (AI-14) |
| `data/<variant_id>/manifest.json` | `[{path, sha256, rows}]` | поле `data` в `task.json` (AI-12) |

Ключи, реестр, данные вариантов и энтропия — **не в репозиторий курса** (INV-2). В репозитории — только фикстура
`ai-track/fixtures/engine-p5/` с публичной энтропией.

## Ключ

- `generator = {name: "engine:ecom/p5_clusters@<ENGINE_VERSION>", commit, seed, params_sha256}`. Смена ядра
  меняет варианты: перевыпуск — с `key_version + 1`.
- `dgp_truth` — параметры и реализованные свойства DGP; для самопроверок и разбора, не эталон балла.
- `reference` — оценки **на данных варианта** (ADR 0033 D3.4): `icc_hat/anova`, `naive_p` и `se_naive/welch_orders`,
  `cluster_p` и `se_cluster/cr1_t_kminus1`, `agg_p/student_store_means`, `de_emp/cr1_over_welch_sq`,
  `placebo_*_rate/permutation` с `mcse = sqrt(p̂(1 − p̂)/R)`, R = 1000. Доля плацебо — число перестановок с p < α,
  делённое на R, как в П5 (это доля, а не перестановочное p-значение; поправка +1 не применяется).
- `known_errors` — из `known_errors.toml`: значение наивного p (Welch по заказам), подставленное как `cluster_p`.
- `self_checks` — результаты C0, C1, C2, C3, C4, `closed_form`, C5 (у принятого — все `true`).

Отбор меняет распределение: принятые варианты — данные при условии C0–C5 (например, наивный p < 0.01 при θ = 0).
Набор вариантов нельзя трактовать как случайную выборку A/A-тестов.
