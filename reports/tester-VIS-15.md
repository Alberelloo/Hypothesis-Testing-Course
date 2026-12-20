# Тест-отчёт VIS-15

**Задача:** VIS-15 (ре-бейзлайн латентных красных полного набора после VIS-08a/09f/135/136; инварианты
VIS-139, VIS-140, VIS-141, VIS-142) · **Спека:** `specs/VIS-15.md` · **Роль:** тестер (`tester-vis15`) ·
**Ветка:** `autonomous-merged` · **HEAD кодера:** `c08b7a2` · **База границ:** `aa858c0` (коммит регистрации
VIS-15; спека — `a7a71cd`) · **Дата:** 2026-12-20.
**Окружение:** Docker `course-tests:latest` — все pytest-прогоны; нативно `.venv-tests\Scripts\python.exe`
(Python 3.13) — вспомогательные проверки без pytest (разбор ноутбуков/сборки, вызов функций
`test_B04`/`test_ENV06`/`test_VIS15`, `site/build_site.py`, `design/build_tokens.py --check`). Ничего не
устанавливалось, `--basetemp` не задавался, корпус и фигуры не перевыгонялись.

## Сводка

- **Инварианты VIS-139, VIS-140, VIS-141, VIS-142 — все PASS. Итог: ALL_PASS.**
- `tests/test_VIS15.py`: **11 функций-тестов, 14 тестовых случаев** (VIS-140 параметризован на 02/05/10/12);
  тестер добавил 1 функцию `test_inv_vis142_restricted_outside_bytes_equal` (усиление VIS-142 (б)) и
  обновил докстринг модуля. В Docker `--collect-only`: `14 tests collected in 1.09s`.
- Прогон (a), Docker, дерево кодера `c08b7a2`: **242 passed, 20 skipped, 7 deselected in 630.68s (0:10:30)**
  (`rc=0`; скипы — headless-браузер, ожидаемо).
- Прогон (b), Docker, после коммита тестера (`6740c23`, чистое дерево — только untracked `research/`):
  **39 passed in 179.56s (0:02:59)** (`rc=0`).
- Прогон (c), нативно: `site/build_site.py` — `rc=0`, `env: lessons 24, slides 513`;
  `design/build_tokens.py --check` — `rc=0`, `design/tokens.json: OK`.
- Независимо подтверждено (нативно, без pytest):
  - 04: **85 ячеек**; `_section_cells` — заголовок **76**, markdown-индексы `[76, 78]`; опорная фраза
    `\Delta_1/\delta = -0.25` — ровно в **78**; `T2_ABS_CELL04 == 78`; `Q11_T2_DERIVATIONS` — 3 ключа
    `("04", 78, {0.25,0.50,0.75}) -> ("id","abs")`; `_t2_actual() == set()`; `Q11_UNCONFIRMED == {}`;
    `num_explained.errors("04") == []`; `EXPLAINED` — 3 записи (2 из них — л04); каждая из трёх опорных фраз
    в 04 встречается ровно 1 раз.
  - **`abs` — не подгонка:** вывод code-ячейки 77 (`ni_n_per_group`) содержит
    `Δ₁ = -0.025 (Δ₁/δ = -0.25): n на группу = 2,199`, `-0.50 → 4,947`, `-0.75 → 19,785`; в markdown 78
    знак стоит в математической фразе (`$\Delta_1/\delta = -0.25$`), а токен извлекается без знака
    (`0.25`). С картой `("id","abs")` для индекса 78 — `_t2_actual() == set()`; без карты —
    ровно `{('04','0.25'), ('04','0.50'), ('04','0.75')}` (absence of abs → 3 токена). Правило сужено
    ключом `("04", 78, токен)` и не действует на другие ячейки.
  - Шесть markdown-абзацев VIS-08a в 04 (`RESULT_MD` в `tests/test_VIS08a.py`, 6 строк с кодом `"04"`):
    у всех шести `numcheck.unconfirmed(..., ("id",)) == []` по выводам названных code-ячеек; один абзац
    («Столбики — доля ложных открытий среди отвергнутых») не содержит цифр (`tokens=[]`), у остальных 5
    подмена первой цифры даёт непустой unconfirmed.
  - `b14-plot`: 02 и 05 — 36 строк, первая `import sys`, `# @title Код графика` на 16-й строке (индекс 15),
    `plot_effects` есть; 10 и 12 — 26/31 строка, `# @title` первая, `plot_effects` отсутствует (10 —
    `plot_futility`, 12 — `plot_cluster_effects`), теги `hide-input`. В нативной сборке (`site_build/`):
    перед hide-input `b14-plot` стоит markdown, начинающаяся с `<details>`; python-блок `<details>` равен
    source минус ведущая `# @title` для всех четырёх страниц (02/05 — встроенный `# @title` сохранён,
    10/12 — ведущая директива удалена); код-ячейка страницы == source ноутбука.
  - ENV-16: бандл `site_build/env` — 24 занятия, **55 групп / 122 ячейки** (513 слайдов); независимый
    пересчёт `env.build_lesson_data` по сырым JSON всех 24 ноутбуков — **55/122**; л02 `[83,84,85]`,
    л04 `[64,65]`; распределение по занятиям совпадает со спекой (01 1/2, 02 1/3, 03 9/19, 04 1/2, 05 2/5,
    06 1/2, 07 1/2, 10 8/22, 12 2/5, 15 3/6, 17 7/15, П1 1/2, П2 1/2, П3 2/4, П4 8/17, П5 2/4, П6 1/2,
    П7 4/8). Синтетика (по `test_VIS15.test_inv_vis141_detectors` и `test_ENV06`): 3 code подряд →
    `[0,1,2]`; `metadata.slideshow` slide/fragment игнорируется (VIS-83) — группы и слайды как без меток,
    `[0,1,2]`; `code + _md("## Заголовок") + code` → 0 групп и разные слайды; md-не-заголовок/solution/
    hide-input → 0 групп; удаление ячейки 84 л02 в копии даёт 02 `[[83,84]]`, итог пары `(55, 121)` ≠
    `(55, 122)`.
  - Границы: `git diff --name-only aa858c0` — 14 путей (`IMPROVEMENT-BACKLOG.md`, `reports/coder-VIS-15.md`,
    `specs/VIS-15.md`, `tests/README.md`, `tests/test_B04.py`, `tests/test_B14a.py`, `tests/test_ENV01.py`,
    `tests/test_ENV06.py`, `tests/test_Q11.py`, `tests/test_VIS09e.py`, `tests/test_VIS09f.py`,
    `tests/test_VIS135.py`, `tests/test_VIS136.py`, `tests/test_VIS15.py`), все ⊆ разрешённых/учётных;
    ноутбуки, `figures`, `site`, `env`, `design`, `course_viz`, `reports/viz-figures.json` — 0 изменений;
    `tests/test_Q16.py` байт-равен `aa858c0`.
  - `tests/test_ENV01.py`: дифф от `aa858c0` — **+5/-0**, от `7edd436` — **+13/-0**, от `8ebcf37` —
    **+19/-0**; 5 шаблонов VIS-15 (и 7 «сохраняемых» из спеки) встречаются ровно по 1 разу.

## По инвариантам

### VIS-139: B04/Q11/Q16 зелёные по факту, не подгонка

Ключевой код `tests/test_VIS15.py:245-269`:
```python
cells = _nb("04")["cells"]
h, sec = b04._section_cells(cells)
md_idx = [i for i, c in enumerate(cells) if c.get("cell_type") == "markdown"
          and any(c is x for x in sec)]
factual = [i for i in md_idx if "\\Delta_1/\\delta = -0.25" in _src(cells[i])]
assert len(factual) == 1, (h, md_idx, factual)
assert b04.T2_ABS_CELL04 == 78 == factual[0], (b04.T2_ABS_CELL04, factual, h, md_idx)
m = b04.Q11_T2_DERIVATIONS
assert len(m) == 3, m
assert set(m) == {("04", 78, t) for t in ("0.25", "0.50", "0.75")}, m
assert set(m.values()) == {("id", "abs")}, m
assert b04._t2_actual() == set()
assert b04.Q11_UNCONFIRMED == {}
assert num_explained.errors("04") == []
assert len(num_explained.EXPLAINED) == 3
assert len([e for e in num_explained.EXPLAINED if e["lesson"] == "04"]) == 2
assert "== 81" not in b04_src and "== 81" not in q11_src
assert "T2_ABS_CELL04 = 78" in b04_src and "== 78" in q11_src
```
Вердикт: **PASS**. Факты — см. «Сводка»; `test_Q16.py` не менялся (байт-равен `aa858c0`),
`test_B04._section_cells` даёт `[76, 78]`; `test_Q11` (INV-7) проверяет `== 78` и карту; вложенный
`test_Q16::test_inv_5_consumer_tests_pass` зелёный в (a).

Детекторы (`test_inv_vis139_detectors`, PASSED в (a)):
- сдвиг индекса в карте на 77 и 79 → `_t2_actual()` падает `AssertionError` с «не markdown раздела 04»
  (`pytest.raises(..., match="не markdown раздела 04")`);
- снятие `abs` (`Q11_T2_DERIVATIONS = {}`) → `_t2_actual() == {("04","0.25"),("04","0.50"),("04","0.75")}`
  (проверено и нативно: тот же набор);
- подмена числа в markdown 78 (`-0.25` → `-0.99`): `_t2_unconfirmed` ловит `("04","0.99")`;
- шесть абзацев VIS-08a в 04: все подтверждены, подмена первой цифры в каждом абзаце с цифрами даёт
  непустой unconfirmed; `number_checked >= 5` (факт — 5 из 6, абзац без цифр не подменяется);
- Q16: подмена anchor (`занятие 05`→`07`, ссылка `08`→`09`) даёт `num_explained.errors("04") != []`;
  контроль `errors("04") == []`.

### VIS-140: B14a — вариант (б), `<details>` = source минус ведущая `# @title`

Ключевой код `tests/test_VIS15.py:342-390` (сравнение по всей source; правило в `test_B14a` то же):
```python
m = re.search(r"```python\n(.*?)\n```", text, re.S)
lines = code_src.split("\n")
if lines and lines[0].lstrip().startswith("# @title"):
    lines = lines[1:]
expected = "\n".join(lines)
if m.group(1).strip("\n") != expected.strip("\n"):
    problems.append("копия details != source code-ячейки минус ведущая # @title")
```
Вердикт: **PASS**. Ноутбуки 02/05/10/12 и `site/build_site.py` не изменены (вариант (б), не (а)/(в));
`B14b` не менялся и зелёный в (a).

Детекторы (`test_inv_vis140_detector_copy_mutations`, PASSED в (a)): для 02/05 срезание встроенного
`# @title Код графика` из копии → `_details_copy_problems` непуст; подмена `def plot_effects` →
`def other_effects` → непуст; для 10/12 возврат ведущего `# @title` в копию → непуст; подмена
`def plot_` → `def other_` → непуст. Нативно подтверждено: 02/05 — `# @title` на 16-й строке source
сохранён в копии; 10/12 — ведущая директива в копии отсутствует; `<details>` в начале всех четырёх
страниц; `plot_effects` в 02/05.

**Оценка расхождения `plot_effects`:** спека (Т.4, VIS-140) говорит «`plot_effects` есть» и для 10/12,
но в `b14-plot` л10/л12 такой строки нет: там `plot_futility` / `plot_cluster_effects` (факт).
Отклонение кодера — не ослабление: полное сравнение копии `<details>` с source сохранено для всех
четырёх страниц (в `test_B14a` — для 02/05, в `test_VIS15` — для 02/05/10/12), подстрока `plot_effects`
проверяется там, где она фактически есть (02/05, в `test_B14a` — безусловно), страницы 10/12 опознаются
по `metadata.id == "b14-plot"` + тег `hide-input`, а `test_B14b` (не изменён) по-прежнему проверяет для
10/12 `PLOT_FN[k] in text` (`plot_futility`/`plot_cluster_effects`) и отсутствие `# @title` в копии.
Фактически `test_B14a` стал сильнее прежнего (`# @title not in text` заменён на равенство всей копии).

### VIS-141: ENV-06/ENV-16 — 55 групп / 122 ячейки и синтетика

Ключевой код `tests/test_VIS15.py:452-475` (бандл + независимый пересчёт) и `:477-523` (детекторы):
```python
assert (total_g, total_c) == (55, 122), (total_g, total_c)
(raw_g, raw_c), groups_by, n_lessons = _raw_env_totals(env06.env)
assert n_lessons == 24 and (raw_g, raw_c) == (55, 122)
assert groups_by["02"] == [[83, 84, 85]] and groups_by["04"] == [[64, 65]]
assert "assert total_groups == 55" in env06_src and "assert total_cells == 122" in env06_src
env06.test_ENV16_groups_synthetic()
```
Вердикт: **PASS** (факты — «Сводка»). Синтетика по VIS-83, не заглушка: проверяется правило чтения
(игнор `metadata.slideshow`, граница — ATX-заголовок), а не один пример; удаление ячейки 84 л02 меняет
пару (55,122) → (55,121) — проверка не вакуумна. `test_ENV06.test_ENV16_groups_consistent` содержит
точные литералы 55/122, остальные проверки цикла (len ≥ 2, kind, code/show, непрерывность, одна
слайд-принадлежность, без пересечений) не тронуты.

### VIS-142: границы и стражи

Ключевой код `tests/test_VIS15.py:546-786`: _env01_allowlist_problems (дифф == ровно 5 строк
VIS15_ENV01_EXTRAS, префикс ALLOWED_RX сохранён, keep-шаблоны по 1 разу), _restricted_problems
(09e/09f/135/136 и B04/Q11/B14a/ENV06 — только разрешённые узлы; остальные функции/константы равны
`aa858c0`), `test_Q16.py` байт-равен, `git diff` vs `aa858c0` ⊆ ALLOWED_RX (учётные исключены),
замороженные области пусты, окно коммитов `VIS-15:` (от коммита спеки до последнего `VIS-15:`-коммита,
меняющего `tests/test_VIS15.py`) ⊆ разрешённых путей, обязательные файлы в диффе.

Вердикт: **PASS**. Факты: ENV01 5/13/19 (см. «Сводка»), `^specs/VIS-15\.md$` добавлена коммитом спеки
`a7a71cd` (там +1), кодер добавил +4 (итого 5); 09e/09f/135/136 — только разрешённые узлы
(`_env01_guard_problems`; `test_inv_vis134_boundary_task_diff_and_frozen_corpus`; `_env01_problems`,
`_vis09e_rebaseline_problems`, `_vis09f_rebaseline_problems`,
`test_inv_vis136_detector_allowlist_and_checks_removed`; `_env01_problems`,
`test_inv_vis138_boundaries_and_guards`); B04 — `var:T2_ABS_CELL04`; Q11 — `test_inv_7_t2_abs_...`;
B14a — `test_inv_5_site_details_before_hide_input`; ENV06 — `test_ENV16_groups_consistent`,
`test_ENV16_groups_synthetic`. Изменённые строки — ровно allowlist-счётчики/литералы; проверки-детекторы
VIS-09e/09f/135/136 сохранены (вне разрешённых узлов файлы байт-равны `aa858c0` — проверено
`test_inv_vis142_restricted_outside_bytes_equal`, добавленным тестером).

Детекторы (PASSED в (a)): удаление каждой из 5 строк VIS-15, дубликат строки, лишняя строка
`env/css/app.css`, комментарий-мутант у `ALLOWED_RX` → `_env01_allowlist_problems` непуст; лишняя
функция в `test_VIS09e` и правка тела `test_inv_127_guards_not_weakened` → `_restricted_problems`
непуст; синтетическая история: учётный коммит исключён, учётный + запрещённый путь не игнорируется,
чужой коммит после закрытия не входит, запрещённые пути (figures/site/ноутбук/чужой тест/чужой отчёт)
ловятся.

**Агрегаторы B-трека:** тестер их не перезапускал (время ~57 мин); проверено по логу кодера
`%TEMP%\vis15-aggregators.log` — `278 passed, 12 deselected, 32 warnings in 3433.96s (0:57:13)` и по
целевому прогону (a), где B04/Q11/Q16/B14a/B14b/ENV06/ENV01/VIS-09e/f/135/136/VIS-15 зелёные; причины
падений агрегаторов в полном наборе были только вложенные B04/B14a/Q11, которые теперь зелёные.
Файлы агрегаторов (`test_B17a/b`, `test_B17site`, `test_B18`, `test_B30`, `test_B06a`, `test_Q07`) не
менялись (0 путей в диффе `aa858c0..HEAD`, проверено `test_VIS15`).

## Изменения тестера

| Файл | Изменение |
|---|---|
| `tests/test_VIS15.py` | +1 тест `test_inv_vis142_restricted_outside_bytes_equal` (+ хелперы `_allowed_line_spans`, `_outside_lines`): вне разрешённых узлов 09e/09f/135/136 и B04/Q11/B14a/ENV06 файлы байт-равны `aa858c0` — включая импорты, докстринг, комментарии и декораторы (AST-срез только функций/присваиваний их не покрывал); детекторы: новый импорт/лишняя строка вне узлов — красные, правка внутри разрешённого узла срез не ломает. Докстринг модуля уточнён. Итог: 11 функций / 14 тестовых случаев (828 строк). |
| `tests/README.md` | в строку истории VIS-15 добавлена фраза о тестерском детекторе и числе тестов; прогоны — этот отчёт. |
| `reports/tester-VIS-15.md` | этот отчёт. |

`test_B04.py`, `test_Q11.py`, `test_B14a.py`, `test_ENV06.py`, `test_ENV01.py`, `test_VIS09e/09f/135/136.py`,
`test_Q16.py`, реализация, ноутбуки, `figures/**`, `site/**`, `env/**`, `design/**`, `course_viz/**`,
`specs/**`, ADR, бэклог, `docs/PROGRESS.md` — не правились (правки только в трёх файлах выше).
Нечего исправлять в тестах кодера: ослаблений и дыр, кроме закрытого AST-пробела по импортам/докстрингу/
декораторам, не найдено.

## Расхождения с кодером / спекой

1. **`plot_effects` на 10/12.** Спека говорит «`plot_effects` есть», факт — `plot_futility` (10) и
   `plot_cluster_effects` (12), строки `plot_effects` в копии/источнике нет. Кодер выполнил проверку
   `plot_effects` только там, где она есть (02/05), страницы 10/12 опознаёт по
   `metadata.id == "b14-plot"` + `hide-input`; полное сравнение копии по всей source сохраняется.
   Не ослабление (см. VIS-140).
2. **5 из 6 абзацев VIS-08a.** Абзац «Столбики — доля ложных открытий среди отвергнутых» не содержит
   цифр (факт, `tokens=[]`); детектор подменяет цифру в 5 абзацах с цифрами и требует
   `number_checked >= 5`, подтверждение чисел проверяется по всем шести. Спека этот факт и описывала;
   не ослабление.
3. **Имя функции в спеке.** Спека (Т.4/Т.5) называет узел `fn:test_inv_134_boundary_task_diff_and_frozen_corpus`;
   фактическое имя в `tests/test_VIS09f.py` — `test_inv_vis134_boundary_task_diff_and_frozen_corpus`.
   Кодер в `RESTRICTED_NODES` и в правке использует фактическое имя; сама функция изменена ровно на
   комментарий и `(14,0)→(19,0)`. Опечатка спеки, не дефект.
4. **`test_ENV01.py` +5 vs +4 в коммите кодера.** Строка `^specs/VIS-15\.md$` добавлена коммитом спеки
   `a7a71cd` (в нём +1 строка), кодер добавил ещё 4 (`test_VIS15.py`, `test_Q11.py`, отчёты ролей, циклы)
   — итог от `aa858c0` ровно +5/-0; от `7edd436` 13/0, от `8ebcf37` 19/0. Соответствует Т.5 и VIS-142.
5. **Тестер добавил 1 тест** (`test_inv_vis142_restricted_outside_bytes_equal`, 11 функций / 14 случаев)
   и строку в `tests/README.md`; инварианты не ослаблены, факты не менялись.
6. **Нарушений инвариантов не найдено.**

## Границы

`git diff --name-only aa858c0` — 14 путей (перечислены в «Сводке») + `reports/tester-VIS-15.md` после
коммита тестера: все ⊆ разрешённых спекой путей или учётные (`IMPROVEMENT-BACKLOG.md` из коммита спеки
`a7a71cd`). Замороженные области (`1. Дизайн и анализ экспериментов/`, `figures/`, `site/`, `env/`,
`design/`, `course_viz/`, `reports/viz-figures.json`) — 0 изменений. `tests/test_Q16.py` байт-равен
`aa858c0`. Untracked `research/` — чужой, не трогался. Кодер не пушил; тестер не пушит.

## Прогоны

Утечки `python -m http.server 8010` перед прогонами проверены (`Get-CimInstance Win32_Process`, фильтр по
`CommandLine`, исключая свой PID и оболочки): процессов на 8010 нет; работающий `http.server 8765` не
трогался.

### (a) Целевой блок, Docker, дерево кодера `c08b7a2`

Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS15.py tests/test_B04.py tests/test_Q11.py tests/test_Q16.py tests/test_B14a.py tests/test_B14b.py tests/test_ENV06.py tests/test_VIS09e.py tests/test_VIS09f.py tests/test_VIS135.py tests/test_VIS136.py tests/test_ENV01.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis15-t-a.log`; дословные последние строки:
```
SKIPPED [1] tests/test_VIS09e.py:573: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [4] tests/test_VIS09e.py:431: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS09e.py:888: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS09e.py:1150: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [3] tests/test_VIS09f.py:535: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [4] tests/test_VIS135.py:335: нет headless-браузера (Chrome/Edge/Chromium): браузерная проверка пропущена
SKIPPED [6] tests/test_VIS136.py:311: нет headless-браузера (Chrome/Edge/Chromium): браузерная проверка пропущена
242 passed, 20 skipped, 7 deselected in 630.68s (0:10:30)
```
(`rc=0`; 242 passed соответствует версии `tests/test_VIS15.py` кодера — 13 случаев; тестерский
`test_inv_vis142_restricted_outside_bytes_equal` добавлен после старта (a) и прогнан в (b).)

### (b) После коммита тестера, Docker, чистое дерево

Коммит тестера: `6740c23` — «VIS-15: тесты инвариантов VIS-139…VIS-142 и отчёт тестера» (финальный
хеш — после аменда отчёта; дерево чистое, кроме untracked `research/`).

Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS15.py tests/test_ENV01.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `C:\Users\Ivano\AppData\Local\Temp\vis15-t-b.log`; дословные последние строки:
```
.......................................                                  [100%]
39 passed in 179.56s (0:02:59)
```
(`rc=0`; 39 passed = `test_VIS15.py` 14 случаев (11 функций) + `test_ENV01.py`.)

### (c) Нативно, сборка сайта и токенов

Команды и вывод:
```
$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe site\build_site.py
...
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 513
build rc=0

$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe design\build_tokens.py --check
design/tokens.json: OK
tokens rc=0
```
После сборки дерево git чистое (кроме untracked `research/`); `site_build/` — ignored; нативная сборка
подтвердила 55/122 групп/ячеек в `site_build/env`, 24 занятия, 513 слайдов и правило (б) на всех четырёх
страницах 02/05/10/12.

## Итог

**ALL_PASS.** VIS-139 — PASS (индекс 78 = факту, `abs` только на 3 опорных токенах ячейки 78,
подтверждено выводом `ni_n_per_group`; `_t2_actual()==set()`, `Q11_UNCONFIRMED=={}`,
`errors("04")==[]`, 6 абзацев подтверждены, детекторы красные); VIS-140 — PASS (вариант (б), полное
сравнение копии сохранено, детекторы красные, B14b зелёный; `plot_effects` на 10/12 — факт, не
ослабление); VIS-141 — PASS (55/122 по бандлу и независимому пересчёту, 02 `[83,84,85]`,
04 `[64,65]`, синтетика по VIS-83, детекторы красные); VIS-142 — PASS (`ALLOWED_RX` +5 = 13/0 и 19/0,
изменения 09e/09f/135/136 и B04/Q11/B14a/ENV06 — только разрешённые узлы, замороженные области
байт-равны `aa858c0`, границы окна и детекторы списков/истории красные; агрегаторы — по логу кодера
278 passed / 12 deselected). Провалов нет.
