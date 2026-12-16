# Отчёт кодера — ENV-56a-layer: слой правок README П1 и hours_canon в стороже ядра

Задача ENV-56a-layer (ведение лида): разобрать и починить пять предсуществующих красных
`tests/test_AI_core_untouched.py` после ENV-56a (`d9bf1d4`; отчёты ENV-58a/58c называют их «не о л02/л10»).
Ветка `autonomous-merged`, HEAD `d0d6473` (ENV-01: белый список — отчёт ENV-58c). Решение — ADR 0042,
дополнение «Слой ENV-56a» (строка решения в записи `ENV56A_ADR_LINE` — слово в слово).

## 1. Пять красных до (Docker `course-tests:latest` `b42878a2ac65`, `pytest tests/test_AI_core_untouched.py -q -m "not slow" -p no:cacheprovider` → **5 failed, 61 passed in 585.96s**; лог `reports-local/env56a-layer/pytest_before.log`)

Дерево на момент прогона — HEAD `d0d6473` плюс чужие незакоммиченные правки ENV-56b/58b (`practice-kit/kit/export.py`,
`site/build_site.py`, `env/build.py`, л16, `figures/l16/**`, `tests/test_ENV34e*.py`, `tests/test_ENV56b.py`, `tests/test_ENV58b.py`)
— ни одна не в `CORE_KEYS`/`CALC_KEYS` и не в `hours_canon.py`, для этого модуля дерево = чистый HEAD.

| № | Тест | Причина дословно | Что стоит за ней |
|---|---|---|---|
| 1 | `test_inv_1_core_bytes_equal_base` | `П1: файл изменён: 1. Дизайн и анализ экспериментов/П1. ЦПТ. Дельта метод. Построение оценок и доверительных интервалов/README.md — не совпадает с зарегистрированным ENV-37d (sha256)` | ENV-56a убрала из «Материалов» README П1 ссылку «(ADR 0043 D10)»; файл зарегистрирован слоем ENV-37d по sha256 коммита `b382cd3` |
| 2 | `test_inv_5_hours_canon_blob` | `tests/hours_canon.py изменён относительно базы` | критерий 6 знал только «равен базе»; ENV-56a убрала из `NORM_LINE` «Критерий — ADR 0007, ревизии B29 и Q13.» |
| 3 | `test_env37d_pinned_layer_guards` | `['П1: запись README.md (ENV-37d): sha256 на дереве не совпадает с зарегистрированным'] == []` (строка 5286, `_pinned37d_layer_errors(base)`) | защита ENV-37d (3): живость файла записи по sha256 на дереве |
| 4 | `test_neg_env37d_pinned_detectors` | `assert (['П1: файл изменён: …/README.md — не совпадает с зарегистрированным ENV-37d (sha256)'] == [])` (строка 5410, нетронутая копия HEAD П1) | тот же критерий 1 на копии HEAD |
| 5 | `test_env37d_p3_layer_guards` | `['П1: запись README.md (ENV-37d): sha256 на дереве не совпадает с зарегистрированным'] == []` (строка 5618, `_pinned37d_layer_errors(base)` без `only`) | тот же п. 3: защита ENV-37d без `only` смотрит оба занятия записи (П1 и П3) |

Диагноз по каждой: **(а) законная правка, нет слоя** — все пять. Дефектов (сломанных/мёртвых записей, неверных правил)
нет: запись ENV-37d верна своему коммиту, правило ENV-09 верно, просто у файла появилось новое законное состояние,
которое нечем принять. README курса (`1. Дизайн и анализ экспериментов/README.md`) и корневой `README.md` вне папок
занятий — критерий 1 их не смотрит, слоя не требуют.

Факты для записи: `git diff d9bf1d4 HEAD -- <README П1> tests/hours_canon.py` пуст (файлы после ENV-56a никто не менял);
sha256 на дереве = sha256 в коммите `d9bf1d4` (`git cat-file blob`): README П1 —
`72fcae64cdb96adc871f1f8d151724394545029f15a7944da3757d1ae803388a`, `tests/hours_canon.py` —
`8c64034d6f0ee3245d3be935aac3a689e85d93e2cd8237942402bf4d4e359ec2`.

## 2. Что сделано (`tests/test_AI_core_untouched.py`)

Выбран вариант «**новый слой по sha256**», а не обновление `PINNED_EDITS_37D["П1"]`: замена sha256 в записи ENV-37d означала
бы, что запись называет состоянием коммита `b382cd3` содержимое, которого в нём нет, — её защита (2) запрещает это по построению,
а её отключение ослабило бы инвариант. Запись ENV-37d **не менялась**.

- **Запись** `PINNED_EDITS_56A = {"lessons": {("П1", "README.md"): {task: "ENV-56a", commit: d9bf1d4…, sha256}},
  "repo": {"tests/hours_canon.py": {…}}}` — формат `files` записи ENV-37d; `ENV56A_TASK`, `ENV56A_COMMIT`, `ENV56A_ADR_LINE`.
- **Цепочка состояний** (первый слой поверх слоя): у README П1 два зарегистрированных состояния `[ENV-37d, ENV-56a]`.
  Критерий 1 (`core_files_errors`) принимает любое звено — `_pinned56a_lesson_file_ok` (норма «зарегистрированное состояние»,
  как нетронутая база проходит критерий 1); защита ENV-37d (3) не считает звено ENV-56a нарушением своей записи.
  Критерий 6 (`hours_errors`) принимает базу или ровно sha256 ENV-56a (`_pinned56a_repo_file_ok`).
- **Защита записи** `_pinned56a_layer_errors`: (1) одна задача, коммит новее базы, достижим из `AI04_LATER_FROM`, тема —
  задача, новее ENV-37d; (2) в замороженной области (папки `CORE_KEYS ∪ CALC_KEYS` + файлы `repo`) коммит меняет **ровно**
  записанные файлы, sha256 содержимого в коммите = записи; (3) живость: на дереве файл есть, отличается от базы и совпадает
  с sha256 ENV-56a (возврат к ENV-37d / к базе / пропажа / иная правка — красные).
- **Тесты**: новые `test_env56a_pinned_layer_guards` (дерево + детекторы в памяти: подменённый sha256 каждого файла,
  коммит недостижим) и `test_neg_env56a_pinned_detectors` (копии HEAD/базы: строка в README П1 → критерий 1 + обе защиты;
  возврат к ENV-37d → критерий 1 и защита ENV-37d зелёные, защита ENV-56a красная; возврат к базе → критерий 1 зелёный,
  обе защиты красные; `hours_canon.py` — строка / возврат к базе / удаление; копия на базе проходит критерии 1 и 6 и красна
  защите ENV-56a). Обновлён один assert в `test_env37d_pinned_layer_guards`: sha256 файла на дереве == записи ENV-37d
  **или** звену ENV-56a (`_pinned56a_lesson_file_ok`); сообщения детекторов ENV-37d не менялись — `test_neg_env37d_pinned_detectors`
  зеленеет без правки ожиданий.
- Docstring модуля, `core_files_errors`, `hours_errors` дополнены описанием слоя.

**Инварианты не ослаблены:** иная правка любого из двух файлов краснеет критерием 1/6 и обеими защитами (детекторы выше);
запись ENV-37d и её защита — без изменений правил.

## 3. Документы

- `docs/decisions/0042-core-text-edit-layer.md` — дополнение «Слой ENV-56a» (строка решения, правило цепочки, защита,
  почему не обновлена запись ENV-37d).
- `tests/README.md` — запись «История правок: ENV-56a-layer» (assert'ы до/после).
- Этот отчёт.

## 4. Прогоны после правки

- Локально (`.venv-tests`, Windows): `_pinned56a_layer_errors(base) == []`, `_pinned37d_layer_errors(base) == []`,
  `hours_errors == []`, `core_files_errors(keys=["П1"]) == []`.
- Docker `course-tests:latest` (`b42878a2ac65`), `pytest tests/test_AI_core_untouched.py tests/test_ENV01.py tests/test_ENV56.py tests/test_ENV57c.py -q -m "not slow" -p no:cacheprovider` → **3 failed, 154 passed, 2 skipped in 1007.35s** (лог `reports-local/env56a-layer/pytest_after.log`). `tests/test_AI_core_untouched.py` — **0 красных** (все пять целиком зелёные + 2 новых теста, 68 тестов модуля), `tests/test_ENV56.py` — зелёный. Три красных — не по этой линии:
  - `test_ENV01.py::test_ENV01E_diff_within_whitelist` — «файл вне белого списка: tests/linkcheck.py» (файл пришёл коммитом `4865bcf` ENV-56c — раньше этой задачи; строка списка нужна, это ENV-01, не трогал). После моего коммита список попросит и `reports/coder-ENV-56a-layer.md` — строка в §5.
  - `test_ENV57c.py::test_env177_no_empty_outputs_in_data`, `test_env177_detector_is_red` — ждут пустые выводы в л10/60 и л10/63, а после ENV-58c (`d8bf967`, графики л10 — SVG, вставлена ячейка) они в л10/61 и л10/64 (`[('l10', 61), ('l10', 64)] == [('l10', 60), ('l10', 63)]`, `KeyError: 'outputs'`). Красные на чистом HEAD до моей правки; предмет — ENV-58c, не этот слой.
- `python site/build_site.py` (рабочее дерево с чужими правками ENV-56b/58b в `site/build_site.py`, `env/build.py`) → **rc 0**, `lessons: 24`, `env: lessons 24, slides 494` (11 с; лог `reports-local/env56a-layer/build_site.log`).

## 5. Строка для белого списка `tests/test_ENV01.py` (не редактировал)

Нет строки (нужна, файл новый — отчёт слоя, как у ENV-37d-*-layer):

```
    # ENV-56a-layer (слой правок README П1 и hours_canon в стороже ядра поверх ENV-37d): отчёт кодера слоя;
    # tests/test_AI_core_untouched.py, tests/README.md и docs/decisions/0042-*.md покрыты строками выше.
    r"^reports/coder-ENV-56a-layer\.md$",
```

Остальные изменённые пути (`tests/test_AI_core_untouched.py`, `docs/decisions/0042-*.md`, `tests/README.md`) уже в списке.

## 6. Коммит

`ENV-56a: слой правок README курса и hours_canon` — четыре файла: `tests/test_AI_core_untouched.py`,
`docs/decisions/0042-core-text-edit-layer.md`, `tests/README.md`, этот отчёт (`tests/test_ENV56.py` править не понадобился).
Родитель — `4865bcf` (ENV-56c; HEAD сместился с `d0d6473` во время работы — защиты перепроверены на новом HEAD: все `[]`).
Хеш — в ответе кодера (файл отчёта входит в коммит). Чужие пути (`practice-kit/**`, `site/**`, `env/**`, `figures/l16/**`,
`tests/test_ENV34e*`, `tests/test_ENV56b.py`, `tests/test_ENV58b.py`, л16) не индексировались.
