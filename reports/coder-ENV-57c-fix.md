# Отчёт кодера — ENV-57c-fix: старые тесты под правило пустых выводов

Задача: привести старые тесты в соответствие с правилом ENV-57c «пустые выводы не попадают в чтение»
(`specs/ENV-57.md` §2.4, инварианты ENV-177/177.1) — пункты 1–3 §4 отчёта `reports/coder-ENV-57c.md`.
Ветка `autonomous-merged`; на старте HEAD `8a6d0e1`, во время работы ветка двигалась коммитами параллельных
задач (ENV-54-fix2, белый список к ним). Бюджет 25 мин.

## 1. Что изменено

| Файл | Правка |
|---|---|
| `tests/test_ENV33.py` | `_removed_origins` (классификатор удалённых строк в проверках B): в начале цикла `if not s.strip(): continue` — пробельная строка не классифицируется ни как `meaningful`, ни как шум. Прежде поток `'\n'` л10 (перевод строки после tqdm), который ENV-57c отбрасывает целиком, давал `['']` → «meaningful» и ронял `test_ENV33_B_three_lessons_nonstream_outputs_untouched[l10]` и `…_corpus_…`. Docstring дополнен. Правило то же, что у `_stream_origin` в test_ENV06. |
| `tests/test_ENV06.py::test_ENV19_two_streams_removed` | Класс `empty` описан задачей ENV-57c: `assert removed["mixed"] == []` (раздельно) и `assert sorted(removed["empty"]) == [("l10", 60), ("l10", 63)]` вместо `removed["mixed"] == [] and removed["empty"] == []`. Docstring и комментарий: четвёртый класс — пустой (пробельный) поток — описан задачей ENV-57c. |
| `tests/test_ENV06.py::test_ENV16_groups_consistent` | Ожидание корпуса 55/122 → **56/124** с комментарием о причине (ENV-37d, П1, группа g=[46, 47]) — диагноз в §2. К ENV-57c отношения не имеет. |

`env/**`, `practice-kit/**`, README, `tests/test_ENV01.py`, ноутбуки, часы — не тронуты.

## 2. Диагноз `test_ENV16_groups_consistent` (56 ≠ 55): предсуществующее, к ENV-57c не относится

1. **До ENV-57c то же самое.** Worktree на `3a83f0b` (родитель коммита ENV-57c `5f3c56f`), `python site/build_site.py` → rc 0,
   счётчик по `site_build/env/data/*.json`: **56 групп / 124 ячейки**; состав групп по всем 24 занятиям совпадает
   с текущим (`reports-local/env57c-fix-count-groups.py`, DIFF пуст). `_compute_groups` не читает `outputs`.
   Отметим: тест упал бы и на второй строке — ячеек 124, а не 122 (+1 группа из двух ячеек).
2. **Кто внёс.** «55/122» записано в `b8afc9c` (ENV-09b-fix2, 10.12). Скан всех коммитов `b8afc9c..3a83f0b`,
   менявших `env/build.py` или ноутбуки (группы считаются `env/build.py` того же коммита на снимках ноутбуков
   через `git show`, без сборок; `reports-local/env57c-fix-scan-groups.py`): 55 коммитов — 55/122; первый с 56/124 —
   **`b382cd3` (16.12.2026) «ENV-37d: П1 — синтетика генератора и числа из выводов»**: p1 `[]` → `[(46, 47)]`.
3. **Смысл.** ENV-37d добавил в П1 (51 → 52 ячейки) ячейку «Сверка истины с ключом data/truth.csv» (id `b7c1e2d4`)
   сразу за ячейкой проверки p95 (`TRUE_P95 = …`, id `307534c2`). Обе — code, `show`, content, не solution, без
   `slideshow` (один слайд) → по правилу ENV-06 A (последовательность ≥ 2 группируемых code-ячеек в слайде) образуют
   группу. Это законное следствие санкционированной задачи, а не дефект алгоритма или данных.
4. **Решение.** Ожидание обновлено по фактическому смыслу (56/124), комментарий в тесте называет причину и факт
   «на 3a83f0b те же 56/124». xfail не применялся: тест зелёный по существу, помечать его «ожидаемо падающим» —
   ложь. Сила теста не снижена: счётчик остался точным, следующая необъяснённая группа даст красный; проверки
   структуры групп (kind, роли, code=show, смежность, один слайд, согласованность с манифестом) не менялись.
   Замечание форману: по соглашению `tests/README.md` («инварианты состояния корпуса на HEAD — без точных счётчиков,
   которые законно меняют последующие задачи») такой счётчик хрупок по построению — история в комментариях уже
   «54/120 → 55/122 → 56/124». Здесь сохранён существующий паттерн файла; замена точного числа на инвариант без
   счётчика — отдельное решение, вне границ этой задачи.

## 3. Что не ослаблено

- test_ENV33 B: не-stream выводы по-прежнему дословно (`dst == src`), `before == after and before > 0`; из stream удалены
  только tqdm / шум закрытого списка / пробельные строки — любая непустая строка вне шаблонов по-прежнему даёт «meaningful» → красный.
- test_ENV33 A (в бандле нет шума, пометка ровно у шумных ячеек, служебные строки PyMC сохранены все), C (`Traceback`/`Error`
  не скрыты, error-выводы дословно), D (мутация: шум в копии удаляется, остальное остаётся), E (неизвестное не отбрасывается) — без изменений.
- test_ENV06 ENV-19: tqdm ровно 2 (`l10`/60, `l10`/63), warnings ровно 2 в одной ячейке импортов л13, `meaningful == []`,
  `mixed == []`, `hidden == 0`; `empty` — точное `[("l10", 60), ("l10", 63)]`, а не «сколько угодно».

## 4. Прогоны

Набор ведущего: `docker run --rm -v <репозиторий>:/work -w /work course-tests:latest python -m pytest tests/test_ENV33.py tests/test_ENV06.py tests/test_ENV57c.py tests/test_ENV09.py tests/test_ENV01.py -q -m "not slow" -p no:cacheprovider` (образ `b42878a2ac65`).

| Дерево | Результат |
|---|---|
| общее рабочее дерево, 23:52–23:54 (HEAD `4eb1cb7` + незакоммиченные правки других задач) | **70 passed, 2 skipped, 1 deselected, 2 failed** (101 с; лог `reports-local/env57c-fix-pytest-docker.log`). `tests/test_ENV33.py`, `tests/test_ENV06.py` (в т. ч. ENV-16 и ENV-19), `tests/test_ENV57c.py`, `tests/test_ENV09.py` — зелёные. Оба падения — вне задачи: `test_ENV01D_reproducible` — вторая сборка: «sha256 ноутбука расходится с figures/l02/manifest.json» (в момент прогона в дереве шла чужая правка л02: ноутбук изменён, `figures/l02/interact/*` удалены; первая сборка фикстуры — rc 0); `test_ENV01E_diff_within_whitelist` — `reports/coder-ENV-54-fix2.md` (коммит соседней задачи; закрыт лидом в `151a4d3`). |
| чистый worktree HEAD `151a4d3` + только `tests/test_ENV33.py`, `tests/test_ENV06.py` этой задачи, Docker | **70 passed, 2 skipped, 1 deselected, 2 failed** (168 с; лог `reports-local/env57c-fix-pytest-docker-clean.log`). `test_ENV01D_reproducible` здесь **зелёный** — подтверждает, что его падение в общем дереве вызвано чужой правкой л02. Оба падения — `test_ENV01E_diff_within_whitelist` и `test_ENV01E_build_site_functions_unchanged`: `RuntimeError: fatal: not a git repository: /work/C:/…/.git/worktrees/env57c-fix-verify` — у worktree-чеката `.git` ссылается на хостовом путь, которого нет в контейнере; артефакт монтирования worktree, не код. В общем дереве (git доступен) `ENV01E` исполнился; его единственная претензия — чужой `reports/coder-ENV-54-fix2.md` (уже в списке с `151a4d3`). |
| тот же чистый worktree, локальный `.venv-tests` (git доступен, Chrome есть) | **74 passed, 1 deselected, 0 failed, 0 skipped, rc 0** (118 с; лог `reports-local/env57c-fix-pytest-local-clean.log`) — единый зелёный прогон всего набора: test_ENV33, test_ENV06 (ENV-16, ENV-19), test_ENV57c (6/6, DOM-тесты тоже), test_ENV09, test_ENV01 (D и E). |

`python site/build_site.py` → **rc 0** (`lessons: 24`, `env: lessons 24, slides 494`) — в основном дереве (23:49, HEAD `09a8107`)
и в чистом worktree (23:57, HEAD `151a4d3`; лог `reports-local/env57c-fix-pytest-docker-clean.log`). Скип в Docker — 2 браузерных теста ENV-57c
(`test_env177_no_empty_output_dom`): в образе нет Chrome; локально они прошли.

## 5. Белый список ENV-01 E (`tests/test_ENV01.py::ALLOWED_RX` — вне границ кодера)

Для отчёта нужна строка: `r"^reports/coder-ENV-57c-fix\.md$",` рядом с `r"^reports/coder-ENV-57c\.md$"`.
`tests/test_ENV33.py` и `tests/test_ENV06.py` в списке уже есть.

## 6. Коммит

`ENV-57c-fix: старые тесты под правило пустых выводов` — `tests/test_ENV33.py`, `tests/test_ENV06.py`,
`reports/coder-ENV-57c-fix.md`. Чужие пути (л02, `figures/l02/**`, `tests/test_B*.py`, `tests/test_ENV56.py`, README, `hours_canon.py`) не индексировались.
Хеш — в ответе форману (в сам отчёт попасть не может).
