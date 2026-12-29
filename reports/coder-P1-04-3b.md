# P1-04-3b — отчёт кодера B (DeepSeek Flash): R1 + R3 по ревью §12

Роль: кодер B. Задача `P1-04-3b` (R1 + R3). Скиллы загружены: `lecture-authoring`, `course-design`.
Спека — `specs/P1-04.md` §12 (R1, R3); бриф — `reports-local/p1-04-briefs-fix.md`, раздел
«Кодер B — `P1-04-3b`». База — `531fd399`; перед коммитом в дереве `P1-04-1b` (`9f91cd96`, кодер A).

## Что сделано (R1 + R3)

### `solution/A1.py` — вычисляемые строковые выводы об объёме

- `NUMBERS`: + `volume_share`, `mde_ratio_vs_effect` (A1: 13 → 15 ключей).
- После `mde_ratio_rel`/`ratio_rel_preview` публикуются строки формата `str` (как `decision` — строка, без чисел):
  - `volume_share` = «хватает», если `mde_share_abs <= mde_abs_plan`, иначе «не хватает» — то же правило,
    что в колонке «объём» таблицы MDE; колонка теперь берёт значение из ключа;
  - `mde_ratio_vs_effect` = «больше», если `mde_ratio_rel > ratio_rel_preview`, иначе «не больше»;
    колонка «объём» второй строки таблицы (`MDE > эффекта` / `MDE ≤ эффекта`) — из того же ключа.
- Формулы и публикуемые числа MDE не менялись.

### `solution/K3.py` — `decision_text` по числам, а не под сид 5100

- `NUMBERS`: + `next_step` (K3: 10 → 11 ключей).
- `next_step` — строка, вычисляется по `decision_code` (не константа):
  - `rollout`: «Выкатить изменение поэтапно и следить за обеими метриками; при смене метрики или горизонта
    пересчитать прогноз.»;
  - `hold`: «Не выкатывать: эффект по основной метрике не проходит правило плана; собрать объём или изменить
    изменение, при пересчёте — то же правило.».
  Раздел «Следующий шаг» записки публикует `{next_step}`.
- Предложение про MDE отношения переписано: «Относительный MDE отношения {mde_ratio_rel} от базы —
  {mde_ratio_vs_effect} фактического относительного эффекта {ratio_rel}»; вторая половина — по ветке
  `mde_ratio_vs_effect == "больше"`: «мощность на таком эффекте ниже плановой», иначе
  «эффект не меньше MDE — мощность на таком эффекте не ниже плановой».
- В «Условия» добавлено допущение прогноза: «Прогноз исходит из прежнего дневного объёма пользователей и
  сохранения эффекта на горизонте; при смене объёма или выгорании эффекта — пересчитать.» (R3).

### `llm/templates.toml` (и `blocks.json` через `compose`)

- Разбор A1: «— объёма хватает» заменено на «— по MDE против планового объём {{n.volume_share}} (объём по
  инструменту {{n.n_min_share}} при фактическом {{n.n_users}}: на границе приближения могут расходиться)»;
  абсолютный MDE отношения остался (иначе ключ `mde_ratio_abs` перестал бы использоваться), относительный
  MDE сформулирован как «относительный MDE {{n.mde_ratio_rel}} от базы — {{n.mde_ratio_vs_effect}}
  фактического относительного эффекта {{n.ratio_rel}}»; «хотя на этом сиде он прокрасился (см. шаг оценки)»
  заменено нейтральным «MDE — не порог значимости: эффект меньше MDE может прокраситься или нет,
  p-value отношения — на шаге оценки».
- Разбор K3: «Следующий шаг — выкатить поэтапно и следить за обеими метриками.» → «Следующий шаг:
  {{n.next_step}}».
- `compose p1-clt-delta-ecom` → `llm/blocks.json` (sha `templates.toml` обновлён; блоков 11).

### Реестр чисел: 64 → 67

56 → 59 выходов эталонов (+2 A1, +1 K3) + 3 условия плана + 5 allowed-констант = **67**. Каждый не-константный
ключ по-прежнему назван в `templates.toml`/`text/*.md` через `{{n.<ключ>}}`.

### Тесты

- `tests/test_P1_04_case.py`: `NUMBERS_COUNT = 67`, в набор ключей добавлены `volume_share`,
  `mde_ratio_vs_effect`, `next_step`; новый `test_p1_04_r1_r3_strings_and_assumptions` (формулы строк из чисел;
  шаблоны используют ключи; нет «— объёма хватает», «хотя на этом сиде он прокрасился», «выкатить поэтапно»;
  оговорка о границе приближения; допущение прогноза в «Условиях»; `next_step` ↔ `decision`);
  параметризованный `test_p1_04_r1_neighbor_seeds_texts_match_numbers` — полные сборки `--seed 5103` и
  `--seed 5104` с той же сверкой текстов с числами своей сборки.
- `tests/test_ENV34c_p1.py`: 64 → 67 (докстринг, `test_env136_build_reproducible_and_cli`,
  `test_i6_teacher_notebook_structure`), в набор ключей + `volume_share`, `mde_ratio_vs_effect`, `next_step`.
- `tests/test_P1_02_kit_seed.py`: `len(numbers.json) == 67`.
- `check/*.py` не менялись: имена machine_checks (`srm_ok`, `two_metrics_fixed`, `mde_share_consistent`,
  `mde_ratio_consistent`; `report_sections`, `decision_consistent`, `business_numbers_consistent`) и их
  контракт по спеке §2.1 те же.

### Координация (что НЕ трогал)

По указанию lead `practice-kit/reviews/p1-clt-delta-ecom@1.json`, `tests/p1_02_baseline.py`,
`tests/p1_02_fake_builder.py` в этот коммит не входят — их перегенерирует lead после обоих коммитов
(`P1-04-1b` + `P1-04-3b`). Пути кодера A (лекция 02, `M-delta.md`, `figures/l02`, сторож,
`test_P1_04_lecture.py`) не тронуты.

Для перегенерации lead (сборка на итоговом дереве после `9f91cd96` + этого коммита):

| что | было | стало |
|---|---|---|
| teacher `practice.ipynb` sha256 | `b7af18fd87e6ef7d5f98ae052d64749b56c132ac8488577a7a30341a74bddedb` | `b049c83297ee6e5ff246a4118e713ff2df854a152ed011264a32a4db7c13d93e` |
| student `practice.ipynb` sha256 | `3fa148c2687d6d080d8e5732d1bf2fa90b955019e226976eafeefbfd866f499c` | **без изменений** (тот же) |
| `numbers.json` sha256 | `13ddbfbacc6227e21176832703a801da4cb1182451fc2696ddd442d8633bb3ac` | `8b6d339493894b0eee75e777b3a22d34409bd0af71087a20ca5a74a1c3cc031b` |
| `data/truth.json` sha256 | `f25dcf68568d4ff9338a05013d376bd2373a1414893af63e15534e04d61998c4` | **без изменений** |

То есть в `reviews/p1-clt-delta-ecom@1.json` — `notebook_sha256 = b049c832…93e`; в `p1_02_baseline.py` — teacher
`b049c832…93e`, student `3fa148c2…99c` (без изменений), numbers `8b6d3394…31b`; `p1_02_fake_builder.py` —
student-ноутбук тот же, пересборка встроенного base64 не нужна.

## Доказательство R1: три сборки, сверка утверждений с числами

Сборки в `.course-tools/work/p104-3b/seed5100`, `seed5103`, `seed5104` (вне git):
`python -m practice_kit build p1-clt-delta-ecom --out … [--seed S] --reviewer "P1-04-3b: R1/R3"`.
Все три: `OK … — ячеек 32, чисел 67, сид S`, rc 0. Сид 5103/5104 — приняты без поиска (`seed == override`).

| ключ | 5100 | 5103 | 5104 |
|---|---|---|---|
| `mde_share_abs` | 0.0197369 (0.0197) | 0.0198216 (0.0198) | 0.0197356 (0.0197) |
| `mde_abs_plan` | 0.02 | 0.02 | 0.02 |
| `volume_share` | «хватает» | «хватает» | «хватает» |
| `n_min_share` / `n_users` | 16633 / 16760 | 16768 / 16760 | 16633 / 16760 |
| `mde_ratio_rel` | 12.86 % | 12.44 % | 13.15 % |
| `ratio_rel` | 9.96 % | 6.27 % | 16.35 % |
| `mde_ratio_vs_effect` | «больше» | «больше» | **«не больше»** |
| `ratio_p` | 0.0301 | **0.158** | <0.001 |
| `decision` | rollout | rollout | rollout |
| `next_step` | Выкатить… | Выкатить… | Выкатить… |

Сверка с текстом (разбор A1 — markdown teacher-ноутбука; `decision_text` — вывод K3 solution-ячейки; все три
сборки — проверка скриптом, все пункты True):

- «по MDE против планового объём {volume_share}» ↔ `mde_share_abs <= mde_abs_plan`: 5100 0.0197 ≤ 0.02 →
  хватает; 5103 0.0198 ≤ 0.02 → хватает; 5104 0.0197 ≤ 0.02 → хватает. Оговорка про границу приближения
  названа (объём по инструменту / фактический): **на 5103** `n_min_share 16768 > n_users 16760`, и текст это
  показывает явно, а вывод делает по MDE против планового (как требует §12 R1).
- «относительный MDE {mde_ratio_rel} от базы — {mde_ratio_vs_effect} фактического относительного эффекта
  {ratio_rel}» ↔ сравнение: 5100 12.86 % > 9.96 % → больше; 5103 12.44 % > 6.27 % → больше; **5104 13.15 % ≤
  16.35 % → не больше** (и в записке: «эффект не меньше MDE — мощность на таком эффекте не ниже плановой»).
- «MDE — не порог значимости: эффект меньше MDE может прокраситься или нет, p-value отношения — на шаге
  оценки» — нейтрально, одинаково на всех сидах; **на 5103 `ratio_p = 0.158`**, никакого «прокрасился»
  (слова «на этом сиде», «хотя на этом сиде он прокрасился» в разборе A1 нет).
- «Следующий шаг» записки = `{{n.next_step}}` = ключ `next_step` (на всех трёх rollout → «Выкатить изменение
  поэтапно…»); ветка hold в коде есть и привязана к `decision_code` (по правилу плана, не константа).
- В «Условиях» записки — «Прогноз исходит из прежнего дневного объёма пользователей и сохранения эффекта на
  горизонте; при смене объёма или выгорании эффекта — пересчитать.» — на всех трёх.

## Прогоны

```
python -m practice_kit validate practice-kit/skeletons/p1-clt-delta --strict
OK   practice-kit/skeletons/p1-clt-delta
итог: каркасов — 1, ошибок — 0, предупреждений — 0; --strict: предупреждения считаются ошибками
(rc 0)

python -m pytest tests/test_ENV34c_p1.py tests/test_P1_04_case.py tests/test_P1_04_plan.py tests/test_P1_03.py -q
58 passed in 36.77s   (rc 0)

python -m pytest tests/test_P1_04_case.py -q
11 passed in 14.50s   (8 прежних + test_p1_04_r1_r3_strings_and_assumptions + 2 параметра 5103/5104)
```

Все прогоны — `.venv-tests\Scripts\python.exe` на дереве после `9f91cd96` (до коммита `P1-04-3b`; коммит не
меняет содержимое исходников сборки).

`tests/test_P1_02_kit_seed.py` до перегенерации baseline (которую делает lead) ожидаемо красный:
`2 failed, 3 passed` — `test_canonical_matches_phase_1a_baseline` (`b049c832… != b7af18fd…`) и
`test_seed_override_free_start_cli` (`git status -- practice-kit/cases` показывает мои ещё не закоммиченные
`blocks.json`/`templates.toml`). После коммита и обновления baseline/review обе причины уходят.

## Файлы коммита `P1-04-3b`

```
practice-kit/skeletons/p1-clt-delta/solution/A1.py
practice-kit/skeletons/p1-clt-delta/solution/K3.py
practice-kit/cases/p1-clt-delta-ecom/llm/templates.toml
practice-kit/cases/p1-clt-delta-ecom/llm/blocks.json
tests/test_P1_04_case.py
tests/test_ENV34c_p1.py
tests/test_P1_02_kit_seed.py
reports/coder-P1-04-3b.md
```

Не push. Коммит одним явным списком путей.
