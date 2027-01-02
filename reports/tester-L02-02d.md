# L02-02d — отчёт тестера

**Спека:** `specs/L02-02d.md` v1.2 · **Родитель:** `specs/L02-02.md` v2.0 · **База слоя:** `a2a05c66`
(принятый c) · **ветка/worktree:** `l02-02`, `.course-tools/work/l02-02` · **проверяемый HEAD:**
`fe347eda` (`L02-02d: TOC-флаги 9 ячеек, [32] без «Где ошибаются», build/read.js/ENV40`).
**Роль:** тестер-исполнитель; окончательный вердикт — за оркестратором GLM 5.4.

## 0. Сводка

**Все INV-L02-02D-01…05 подтверждены; дефектов реализации не найдено.** Целевой контур
`test_L02_02d + test_L02_02c + test_L02_02b + test_L02_02a + test_L02_01a…h.py` — **61 passed**
(после дополнения тестера — повторно **61 passed**); `P1_04/05/07_lecture` — **11 passed**;
P1-стражи (6 файлов) — 35 passed, 1 failed (baseline `P1_07_teacher::test_i2_refs_table…`);
AI-core с `core.longpaths=true` — **16 passed, 1 failed** (baseline `test_inv_1_core_bytes_equal_base`);
P1_06 fast — **12 passed, 4 failed** (baseline); Q17 target — **1 passed**; ENV40 — все зелёные,
ENV06 — 1 baseline failed (`test_ENV22_solution_head`), итого 23 passed/1 failed; ENV01E — только
давний F7 workflow; `site/build_site.py` — rc 0 (**24 занятия, 502 слайда**); `env/build.py --check`
— **24 из 24 ok**.

Независимо установлено:
- `metadata.toc=false` ровно у 9 id (индексы c): `[32] l02-delta-method`, `[34] pfZpt4kjjeJj`,
  `[36] rfatG62ejbxw`, `[53] OzbHpIzQUOvs`, `[60] A-r6XjYfUTiB`, `[70] JzbqcXGjUnYb`,
  `[77] ctYfLI8rUO9H`, `[88] qyv9t7hDUztC`, `[93] b14-func-md`; metadata у всех девяти ровно
  `{"id": ..., "toc": false}`; у остальных 118 metadata совпадает с base c; id/type/order/outputs/
  execution_count всех 127 равны base c; 127 cells, 29 slides, 23 code, 2 `interact` [42]/[48] — как c;
- `[32]` target получен из base c удалением ровно `[#### Где ошибаются … **Когда дельта-метод
  работает плохо:**)`; len **9757**, sha256 **`ea2d66d39af9bd3e2c1189b9459975ed4cdc973e33f7c27955b3ca960c9fbdf7`**;
  source изменён относительно base c только у `[32]`; в [32] нет «Где ошибаются»/«Считать события
  (сессии, заказы, показы)»; сохранены «Когда дельта-метод работает плохо:» + 3 bullet (нелинейность/
  знаменатель/малая выборка), `#### Условия применимости и проверка`, «**Рецепт.**», «**Главные
  выводы**»; ровно 4 `####` в порядке «Сквозной пример…», «Эффект между группами», «Таблица «Когда
  какой метод»», «Условия применимости и проверка»; 8 display-формул; `<details open>`=1 и внутренний
  `<details>`=1; 7 refs-заголовков `refs.toml` уникальны, `delta-example` — первый ATX [32];
- `env/build.py::build_lesson_data`: добавлены `toc = (cell.get('metadata') or {}).get('toc', True)` и
  `if toc is False: d['toc'] = False`; иных изменений логики нет; `schema_version=2` не менялся.
  `env/js/read.js::buildToc`: после `if (cell.type !== 'markdown') continue;` добавлена ровно строка
  `if (cell.toc === false) continue;` (+ комментарий); `anchorHeadings`/`renderCellList`/CSS не
  менялись; `tests/test_ENV40.py`: `toc_entries` пропускает `toc is False`, JS-тест требует строку
  `if (cell.toc === false) continue;`, `test_b_depth…` исключает toc-false из visible; ENV40 зелёный;
- `l02.json` (build 24/502): 127 cells, 29 slides, frames=0, `schema_version=2`; `toc` присутствует
  ровно у 9 id и везде `false`, у остальных 118 поля `toc` нет;
- `l0201_registry.json` — 127 cells; source sha изменён относительно c только у `l02-delta-method`;
  metadata sha изменён ровно у 9 flagged id; `notebook_meta_sha256` без изменений; `ported_outputs={}`;
  `l0201_problems(nb)==[]`; мутации source/metadata/удаления ловятся; `P107_CELLS[("02","l02-delta-method")]`
  = `ea2d…fbdf7`, `PsZii5EdGQID` hash b не менялся; AI-core 16/1 (baseline);
- `p106_registry.json`: changed остался **54** (тот же список c); `cells[32]['sha256']` = target;
  after 127 / only_removed 46 / before 173, slideshow 64/0/19, vis_ids/ids_after 127; totals **1752/502**,
  l02 **127/29**; `visible_sha256 = 7c34b5a86721fecd60d28469d85477b3a98c672764929a6f73223e3e5d6fc172`
  пересчитан и совпал с фактическим `l02.json`; `slides_sha256 = ce4115b4…6821` не изменился и совпал;
  `numcheck_before["02"]` — **13 ключей**, значения те же, что в c; `PsZii5EdGQID` отсутствует,
  `OUs12ravYdAN`/`PPGmHecq2ujp` присутствуют; фактический пересчёт == registry;
- build/env зелёные; независимый headless: `.cell` 124, **14 боксов** в порядке c (`cell-19,23,40,44,49,
  59,67,76,84,87,92,98,102,113`), 21 code-block, 34 `.katex-display`, **overflow ровно `{cell-32:
  955/874, cell-46: 994/906}`**, 5 таблиц, 2 `.cell-interactive` [42]/[48], frames/ranges=0,
  kernel-URL=[], ошибок загрузки нет (favicon 404 допустим); **DOM TOC `#toc a` — ровно 25 пунктов**
  в порядке §5; после «Типы метрик» сразу «Матрица ошибок (Confusion matrix), ошибки 1 и 2 рода»;
  9 скрытых пунктов в TOC отсутствуют; контент скрытых ячеек в DOM присутствует; [32] без удалённой
  секции, с оставшимися блоками; [17] target b; [68] отсутствует; дубли/Futility/«Конец первой пары»
  в body отсутствуют.

**Дополнение тестера (пробел покрытия):** `test_l02_02d_05` проверял TOC 25 через Python-зеркало
`env40.toc_entries(data)`, но не проверял фактический DOM TOC; строка 119 содержала бессмысленное
`assert ... or True` и ничего не проверяла. В `tests/test_L02_02d.py` тестер: (1) добавил сбор
`tocLinks = Array.from(document.querySelectorAll('#toc a')).map(a => a.innerText.trim())` и
`toc = (document.querySelector('#toc') || document.body).innerText`; (2) заменил no-op на реальные
проверки: `got['tocLinks'] == TOC25`, отсутствие всех 9 скрытых заголовков в `#toc`, соседство
«Типы метрик» → «Матрица ошибок…»; (3) сохранил проверки контента [32]/[34]/[53]/[93]. Ослабления
production-проверок нет; полный L02-контур после правки — **61 passed** (см. §2).

## 1. Команды, rc, время

Окружение: `C:\Users\Ivano\Desktop\Hypothesis-Testing-Course\.venv-tests\Scripts\python.exe`;
`TEMP=TMP=TMPDIR=<worktree>/site_out/L02-02d-tester/tmp`; AI-core — короткий basetemp + `core.longpaths`.
Логи: `site_out/L02-02d-tester/logs/`.

| Команда | rc | Факт |
|---|---:|---|
| `pytest tests/test_L02_02d.py tests/test_L02_02c.py tests/test_L02_02b.py tests/test_L02_02a.py tests/test_L02_01a.py … tests/test_L02_01h.py -q` | 0 | **61 passed**; 41.64 с (42.23 с wall); после дополнения теста повторно **61 passed** (37.83 с; 38.38 с wall) |
| `pytest tests/test_P1_04_lecture.py tests/test_P1_05_lecture.py tests/test_P1_07_lecture.py -q` | 0 | **11 passed**; 0.41 с |
| `pytest P1_04_lecture P1_05_lecture P1_05_teacher P1_07_lecture P1_07_teacher P1_09_tools -q` | 1 | **35 passed, 1 failed** `P1_07_teacher::test_i2_refs_table_and_headings_exist_and_unique_in_lecture`; 18.90 с |
| `pytest tests/test_ENV40.py tests/test_ENV06.py -q` | 1 | **23 passed, 1 failed**; ENV40 все зелёные; ENV06 только `test_ENV22_solution_head`; 43.38 с |
| `pytest tests/test_AI_core_untouched.py -q --basetemp=\\?\...\bai` (`core.longpaths=true`) | 1 | **16 passed, 1 failed** `test_inv_1_core_bytes_equal_base`; 4.16 с |
| `pytest tests/test_P1_06.py -q -m "not slow and not aggregator"` | 1 | **12 passed, 4 failed**, 18 deselected: `test_p106_cells_registry`, `test_p106_reading_model_identical`, `test_p106_p105_refs`, `test_p106_practices_untouched`; 7.47 с |
| `pytest tests/test_Q17.py -q -k cells_on_head_equal_q17_rev` | 0 | **1 passed, 16 deselected**; 5.16 с |
| `pytest tests/test_ENV01.py -q -k diff_within_whitelist` | 1 | 1 failed, 22 deselected: только `.github/workflows/publish_versions.yml` (F7); 0.66 с |
| `python site/build_site.py` | 0 | 24 занятия, **502 слайда**; l02 127/29; 4.04 с |
| `python env/build.py --check` | 0 | «Итог: 24 из 24 ok»; 0.85 с |
| `headless_audit.py` | 0 | TOC 25 exact, overflow exact, см. §3; 2.21 с |
| `structure_audit.py` | 0 | 9 flags, [32] target, реестры/13 numcheck OK |

## 2. Инварианты

### INV-L02-02D-01 — metadata.toc=false ровно у 9: подтверждён
Тест: `test_l02_02d_01_toc_flags_9` (`tests/test_L02_02d.py:22–33`); независимо `structure_audit.log`.

```python
flagged=[c for c in nb['cells'] if (c.get('metadata') or {}).get('toc') is False]
assert [_cid(c) for c in flagged]==IDS and len(flagged)==9
for c in flagged: assert dict(c.get('metadata') or {})=={'id':_cid(c),'toc':False}
```

Фактические индексы/ids: 32 `l02-delta-method`, 34 `pfZpt4kjjeJj`, 36 `rfatG62ejbxw`, 53 `OzbHpIzQUOvs`,
60 `A-r6XjYfUTiB`, 70 `JzbqcXGjUnYb`, 77 `ctYfLI8rUO9H`, 88 `qyv9t7hDUztC`, 93 `b14-func-md`. У всех
metadata ровно `{'id': ..., 'toc': False}`; у 118 остальных `toc` отсутствует и metadata равна base c;
id/order/type/outputs/execution_count всех 127 равны base c; `notebook_meta_sha256` не изменился.

### INV-L02-02D-02 — [32] target: подтверждён
Тест: `test_l02_02d_02_cell32_target` (`tests/test_L02_02d.py:35–50`); независимо `structure_audit.log`.

```python
a=was.index('#### Где ошибаются'); b=was.index('**Когда дельта-метод работает плохо:**',a)
assert s==was[:a]+was[b:] and len(s)==9757 and _sha(s)==TARGET32
assert 'Где ошибаются' not in s and 'Считать события (сессии, заказы, показы)' not in s
assert len(re.findall(r'^#### ',s,re.M))==4 and len(re.findall(r'\$\$',s))//2==8
assert changed==[32]
```

Независимо: target точно равен `base[:a]+base[b:]`, len 9757, sha `ea2d66d3…fbdf7`; 4 ATX в точном
порядке; 8 display-формул; «Когда дельта-метод работает плохо:» + 3 bullet, `#### Условия применимости
и проверка`, «**Рецепт.**», «**Главные выводы**», вводная часть/таблица/сквозной пример сохранены;
`<details open>`=1, `<details>`=1; source изменён только [32]; [17] sha `e1b8f21f…a1de3`; [68] отсутствует;
все 7 refs-заголовков lecture 02 уникальны.

### INV-L02-02D-03 — build/read.js/ENV40: подтверждён
Тесты: `test_l02_02d_03_build_and_read_js` (`tests/test_L02_02d.py:52–60`) + `tests/test_ENV40.py`
(зелёный, включая node-JS/headless-проверки). Дифф `env/build.py`/`env/js/read.js` просмотрен тестером:
- `env/build.py`: только `toc = (cell.get('metadata') or {}).get('toc', True)` и `if toc is False: d['toc'] = False`;
- `env/js/read.js`: только комментарий и `if (cell.toc === false) continue;` после markdown-проверки в
  `buildToc`; `anchorHeadings`/`renderCellList`/CSS/`relativeDepths` не тронуты;
- `tests/test_ENV40.py`: `toc_entries` пропускает `toc is False`, JS-тест проверяет точную строку,
  `test_b_depth…` исключает toc-false из visible; прочие проверки сохранены; ENV40 зелёный.

`l02.json`: 127 cells, 29 slides, frames=0, schema_version 2; `toc` ровно у 9 ids и все `false`;
у 118 остальных поля нет. `anchorHeadings` продолжает работать (заголовки скрытых ячеек остаются в DOM).

### INV-L02-02D-04 — реестры/numcheck: подтверждён
Тест: `test_l02_02d_04_registries` (`tests/test_L02_02d.py:62–87`); независимо `structure_audit.log`.

l0201: 127 cells; source sha изменён относительно c только у `l02-delta-method` (target); metadata sha
изменён ровно у 9 flagged id; notebook meta без изменений; source/metadata sha всех ячеек фактические;
`l0201_problems(nb)==[]`; мутации source [32,17,31] ловятся; `P107_CELLS` [32] = target, [17] hash b.
p106: changed == c == 54; cells[32] sha target; after 127/only 46/before 173; totals 1752/502; l02 127/29;
`visible_sha256` `7c34b5a8…c172` изменился и совпал с sha256(source+`\0`) по l02.json; slides sha
`ce4115b4…6821` не изменился и совпал с канонизированным l02.json. numcheck: фактический == registry
== base c == 13 ключей (список c), `PsZii5EdGQID` отсутствует; OUs `["90"]`, PPG `["2.2","707816"]`.
AI-core/P1-05/P1-07/P1-09: новых падений нет (см. §4).

### INV-L02-02D-05 — headless/TOC/границы: подтверждён
Тест: `test_l02_02d_05_headless_toc_and_boundaries` (`tests/test_L02_02d.py:89–127`, дополнен тестером
DOM-проверками TOC); независимо `headless_audit.log`/`structure_audit.log`.
Build 24/502, env-check 24/24. Headless (1258×802, свежий профиль, `site_build/env`):
- `.cell` = **124**; **14 боксов** c-ids (label «Что показывает вывод», у всех 1 `<p>`); 21 code-block;
  34 `.katex-display`; **overflow ровно `[('cell-32',955,874), ('cell-46',994,906)]`** (direct-customer
  exception c/d, [46] не менялся); 5 таблиц; 2 `.cell-interactive` [42]/[48]; frames/ranges=0;
  kernel-URL=[]; ошибок загрузки нет; widget-view [1,1]; [97] `details.code-block` раскрывается
  (`def plot_effects`), [107] 2 `<img>`, [110] GIF с точным alt/width, [111] 1 `<img>`, [122] 4
  `<details>`, [125] 1 `<details>` summary «Разбор»;
- **DOM TOC `#toc a`: 25 пунктов ровно в порядке §5:** «02. Введение…», «Идеальное тестирование»,
  «Ключевая идея РКИ», «Почему РКИ — золотой стандарт», «Пайплайн тестирования гипотез», «Виды тестов»,
  «Цель тестирования», «Superiority Tests (тест на превосходство)», «Направленность альтернативной
  гипотезы», «Стратегия проведения», «Формализация A/B тестирования», «Типы метрик», **«Матрица ошибок
  (Confusion matrix), ошибки 1 и 2 рода»**, «MDE & sample size calculation», «Статистические критерии»,
  «Параметрические тесты», «Непараметрические тесты», «Проверка корректности критерия», «Основные
  проблемы тестов», «Проблема подглядывания (peeking problem)», «Несоблюдение требований RCT», «Итоги»,
  «Проверьте себя», «Задание», «Источники». После «Типы метрик» сразу «Матрица ошибок…»; «Конец первой
  пары» отсутствует;
- 9 скрытых пунктов в TOC отсутствуют (проверено по `#toc` innerText): «Сквозной пример: отношение двух
  средних — шаги 1–4», «Код для демонстрации», «Объяснение», `$z$-тест`, `$t$-тест`, `$\chi^2$-тест`,
  «Mann–Whitney $U$ test», «Бутстреп», «Функция: сравнение двух групп по своему логу». При этом их
  контент остаётся в DOM: [32] len≈9942, [34] «Код для демонстрации»/код, [36] «Объяснение»,
  [53] `z-тест`, [60] `t-тест`, [70] χ²-текст, [77] Mann…, [88] «Бутстреп», [93] «Функция…»/код;
- [32] innerText: нет «Где ошибаются»/«Считать события…»; есть «Когда дельта-метод работает плохо»,
  «нелинейна», «знаменатель близок к нулю», «выборка мала», «Условия применимости и проверка»,
  «Рецепт», «Главные выводы»; [17] начинается «Три типа тестов по цели:» с тремя заголовками S/NI/E;
  в body отсутствуют Futility/бесперспективность/дубль NI/«Конец первой пары»/«Вторая пара начинается»/
  Run before/Run All Above/SEED_B12A_02; видны 21.4%/Итоги/SEED_TASK;
- границы: `git diff --name-only` показывает только разрешённые файлы: ноутбук, env/build.py,
  env/js/read.js, tests/l0201/p106, tests/test_ENV40.py, tests/test_P1_04_lecture.py (адаптация
  protected-списка), tests/test_P1_05_lecture.py, tests/test_P1_07_lecture.py, tests/test_AI_core_untouched.py
  (только P107_CELLS[32]), tests/test_L02_01a…h.py, tests/test_L02_02b.py, tests/test_L02_02c.py, tests/test_L02_02d.py,
  reports/coder-L02-02d.md; `tests/test_L02_02a.py` в d не менялся (остался зелёным);
  `practice-kit`, `figures`, `assets`, README, docs, refs.toml не менялись; других лекций/кода/outputs нет.

## 3. Независимые наблюдения и ограничения

- **TOC:** DOM-селектор `#toc a` даёт ровно 25 ссылок; `env40.toc_entries(d, None)` также даёт 34→25
  (было 34 в c). Скрытые пункты остаются в DOM как контент/якоря; это соответствует замыслу §5.
- **Overflow:** ровно два элемента с точными tuple 955/874 и 994/906 при 1258×802; третий не появился.
- `tests/test_ENV40.py` headless/node-проверки зелёные; ENV06 только baseline `ENV22_solution_head`.
- **Slow/fresh** не запускались (спека d не требует); Lectoria/Teacher/student не синхронизировались —
  это L02-02z; push не выполнялся.

## 4. Baseline vs new

Baseline-падения на main `b9eccc08`/PF-00 воспроизведены в том же worktree перед слоем c/b (логи
`site_out/L02-02b-tester/logs/baseline-*.log`): P1_07_teacher refs — 15/1 (та же функция); AI-core с
`core.longpaths` — 16/1 (`test_inv_1_core_bytes_equal_base`; без longpaths 12/5 из-за RuntimeError
длинных путей); P1_06 — 12/4 (`cells_registry`, `reading_model`, `p106_p105_refs`,
`practices_untouched`); ENV06+ENV40 — 23/1 (`ENV06::test_ENV22_solution_head`); Q-group — 207/14 на
HEAD c и 204/17 в длинном baseline (те же 14 + 3 long-path subprocess). В d: P1-стражи 35/1, AI-core
16/1, P1_06 12/4, ENV40 зелёный, ENV06 1 baseline fail, Q17 target 1 passed — новых падений нет.
P1-05/P1-07/AI-core/Q17/B12a/Q09/B15a в d не ослаблялись; AI-core P107 обновлён только для [32];
P1-05/P1-07 адаптированы под удалённую секцию/4 ATX и `toc:false` у [32], остальные проверки сохранены.

## 5. Замечания оркестратору

1. **Дополнение тестера:** в `tests/test_L02_02d.py` реально проверяется DOM TOC (25 ссылок в `#toc`,
   отсутствие 9 скрытых пунктов, соседство «Типы метрик» → «Матрица ошибок»); прежняя no-op-строка
   `or True` удалена. Это единственная правка теста; production/спека/реестры не менялись.
2. **main ушёл:** на момент проверки main HTC = **`94f257d0`** (`PF-2-4` и ранее PF-2-1/2-2/2-3/P2-01:
   practice-kit, specs, PF-тесты), тогда как проверенный HEAD ветки — `fe347eda` от `a2a05c66`;
   `main` не предок ветки. В дельте `b9eccc08..main` нет файлов лекции 02, `tests/test_L02*`,
   `l0201/p106`, `test_ENV40`, `test_P1_0[57]_lecture`, `test_AI_core_untouched`, `env/build.py`,
   `env/js/read.js`. Перед вливанием нужен перенос и повтор затронутых проверок; возможны пересечения
   docs/backlog.
3. **Q-group baseline** и **AI-core без longpaths** — среда длинного пути в baseline-worktree, не
   смысловые регрессии; на HEAD Q17 target зелёный, остальные Q-проверки в d не менялись.
4. **Рекомендация:** по L02-02d — принять (все INV подтверждены; новых падений нет; TOC ровно 25,
   overflow ровно `{cell-32, cell-46}`); окончательное решение и вопрос переноса на актуальный main —
   за оркестратором GLM 5.4.
