# Тест-отчёт B15a

> Отчёт перенесён форманом из финального сообщения тестера (тестер не пишет .md-отчёты). Отступление 3 закрыто форманом: в белый список `test_bnd_1` добавлены `tests/test_B15a.py` и `tests/README.md`.

Файлы: `/root/Hypothesis-Testing-Course/tests/test_B15a.py` (новый, 51 тест), строка в `/root/Hypothesis-Testing-Course/tests/README.md` (раздел «Что уже есть»). Коммитов не делал. Отчёт в `reports/tester-B15a.md` не записан: в инструкции его велели вернуть текстом, а правила запрещают писать такие отчёты в файлы.

## Сводка
- Инвариантов в спеке B15 для B15a: 2 (INV-1, INV-2). Плюс границы коммита и регрессия прежних ячеек (вне INV, по вашей просьбе).
- Покрыто тестами: INV-1 и INV-2 полностью; границы коммита — 5 тестов; ADR 0019 — только существование.
- Прошло / упало на REV `3eea38a` (по умолчанию): 51 / 0.
- Полный набор `-m "not slow"`: 1976 passed, 2 skipped, 34 deselected, код 0 (1234 с).
- Детектирующая сила на `B15A_REV=bf60624` (родитель): 41 упал / 10 прошли. Все 41 падения — ожидаемые (INV-1, INV-2, ADR). Из 10 прошедших 9 не зависят от состояния REV (см. ниже), и один из них, `test_inv_1_no_break_cell_in_other_notebooks`, проходит на BASE тривиально.
- Вердикт тестера: **ALL_PASS** для REV `3eea38a`, с оговорками из раздела «Отступления».
- Команды: `.venv-tests/bin/pytest tests/test_B15a.py -v`, затем `.venv-tests/bin/pytest tests/ -q -m "not slow"`, затем `B15A_REV=bf60624 .venv-tests/bin/pytest tests/test_B15a.py -v`. Прогоны последовательные.

BASE = `bf60624`, REV = `3eea38a` (единственный коммит «B15a:», он меняет *.ipynb). Файлы задачи: 4 ноутбука, 4 README, `docs/decisions/0019-b15-sessions-fast.md`, `docs/PROGRESS.md`, `IMPROVEMENT-BACKLOG.md`, `specs/B15.md`, `reports/coder-B15a.md`.

## По инвариантам

### INV-1: в 05, 12, П3, П4 ровно одна ячейка `b15-session-break` перед заголовком пары 2; source по шаблону; в остальных ноутбуках такой ячейки нет
Тесты (`tests/test_B15a.py`):
- `test_inv_1_exactly_one_break_cell[05|12|П3|П4]` — ровно одна ячейка с id, markdown.
- `test_inv_1_next_cell_is_markdown_header[...]` — следующая ячейка markdown; первая строка по регэкспу (для 05 `### [CUPED](…)`, остальные точно); заголовок без «#» и ссылки равен X таблицы (CUPED, «Сценарий: готовые группы», «6. Вторая волна: магазины выбрал бизнес», «5. Прогон логов по дням»).
- `test_inv_1_source_matches_template[...]` — source равен шаблону из спеки с подстановкой X.
- `test_inv_1_cell_ids_follow_nbformat_minor[...]` — `metadata.id` равен id; верхнее поле `id` есть при minor ≥ 5 (12, П3, П4) и отсутствует при minor 0 (05); лишних полей нет.
- `test_inv_1_no_break_cell_in_other_notebooks` — в остальных ноутбуках REV ячейки с id нет.
- `test_inv_1_existing_cells_unchanged_vs_base[...]` (регрессия) — без ячейки разреза список ячеек равен BASE (source, outputs, execution_count, metadata), метаданные ноутбука равны, и сериализация `json.dumps(indent=1|2, ensure_ascii=False)+"\n"` побайтно равна BASE. Вариант отступа сам воспроизводит BASE.

Статус: PASS (4+4+4+4+1+4 = 21 тест, все прошли).

Лог (фрагмент `own.log`, 05 и П4):
```
tests/test_B15a.py::test_inv_1_exactly_one_break_cell[05] PASSED
tests/test_B15a.py::test_inv_1_exactly_one_break_cell[\u041f4] PASSED
tests/test_B15a.py::test_inv_1_next_cell_is_markdown_header[05] PASSED
tests/test_B15a.py::test_inv_1_source_matches_template[12] PASSED
tests/test_B15a.py::test_inv_1_cell_ids_follow_nbformat_minor[05] PASSED
tests/test_B15a.py::test_inv_1_no_break_cell_in_other_notebooks PASSED
tests/test_B15a.py::test_inv_1_existing_cells_unchanged_vs_base[05] PASSED
tests/test_B15a.py::test_inv_1_existing_cells_unchanged_vs_base[\u041f4] PASSED
```
Детектирующая сила (BASE `bf60624`): упали все 4 `exactly_one`, 4 `next_cell`, 4 `source_matches`, 4 `cell_ids`, 4 `existing_cells_unchanged`. Пример: `AssertionError: 05: ячеек с id «b15-session-break» = 0, ожидалась 1 (REV=bf60624)`. `no_break_cell_in_other_notebooks` прошёл на BASE, это ожидаемо (ячеек разреза там и так нет).

Отступления:
- В спеке «в остальных 18 ноутбуках». В репозитории на REV 29 файлов `.ipynb`, из них 4 задачи и 25 прочих. Тест проверяет все 25 и не использует счётчик 18. Расхождение в спеке стоит поправить.
- Для minor 0 тест требует отсутствия верхнего поля `id`. Спека так прямо не пишет, это моё прочтение «если minor ≥ 5, то и верхнее поле».

### INV-2: в README тех же занятий раздел «## Две пары» сразу после «## Цели занятия», ровно две строки пар; объединение заголовков = H ноутбука по порядку; первый заголовок пары 2 = X; паспорт и hours_canon побайтно как в BASE
Тесты:
- `test_inv_2_section_right_after_goals[...]` — следующий H2 после «## Цели занятия» есть «## Две пары».
- `test_inv_2_exactly_two_pair_lines[...]` — в секции ровно две непустые строки, начинающиеся с `- **Пара 1:** ` и `- **Пара 2:** `.
- `test_inv_2_pairs_concatenate_to_notebook_headings[...]` — `пара1 + пара2 == H`. H строится из первых строк markdown-ячеек с `## ` (для 05 также `### `), без `#`, со ссылками `[t](url)` → `t`, без «Конец первой пары» и (для 05) «Библиотеки и общие функции».
- `test_inv_2_pair2_starts_with_x[...]` — первый заголовок пары 2 равен X.
- `test_inv_2_readme_only_adds_section[...]` — difflib BASE→REV: только вставки, и вставленные строки — это «## Две пары», пустые строки и две строки `- **Пара …`. Это моя добавка, она сильнее спеки.
- `test_inv_2_passport_line_unchanged[...]` — строка `> **Курс:**` равна BASE и содержит `**Время:** 3 ч`.
- `test_inv_2_hours_canon_unchanged` — `tests/hours_canon.py` побайтно равен BASE.

Статус: PASS (4·6 + 1 = 25 тестов).

Лог (фрагмент `own.log`):
```
tests/test_B15a.py::test_inv_2_section_right_after_goals[05] PASSED
tests/test_B15a.py::test_inv_2_exactly_two_pair_lines[12] PASSED
tests/test_B15a.py::test_inv_2_pairs_concatenate_to_notebook_headings[05] PASSED
tests/test_B15a.py::test_inv_2_pairs_concatenate_to_notebook_headings[\u041f3] PASSED
tests/test_B15a.py::test_inv_2_pair2_starts_with_x[\u041f4] PASSED
tests/test_B15a.py::test_inv_2_readme_only_adds_section[05] PASSED
tests/test_B15a.py::test_inv_2_passport_line_unchanged[12] PASSED
tests/test_B15a.py::test_inv_2_hours_canon_unchanged PASSED
```
Детектирующая сила (BASE): упали `section_right_after_goals`, `exactly_two_pair_lines`, `pairs_concatenate`, `pair2_starts_with_x`, `readme_only_adds_section` (4 × 5 = 20 тестов). Пример: `AssertionError: 12 ... ` при отсутствии секции. `passport_line_unchanged` и `hours_canon_unchanged` прошли на BASE: паспорт и канон не менялись задачей, это правильное поведение, а не слабость теста.

Отступления: нет по существу. Проверка `readme_only_adds_section` строже спеки.

### Границы коммита «B15a:» и регрессия (не INV спеки, по вашей просьбе)
- `test_bnd_1_task_files_within_whitelist` — файлы коммитов «B15a:» ⊆ белый список (9 файлов задачи + `reports/tester-B15a.md`, `reports/reviewer-B15a.md`). PASS.
- `test_bnd_2_only_four_notebooks_and_readmes_changed` — ноутбуки задачи ровно 4, README ровно 4. PASS.
- `test_bnd_3_forbidden_paths_untouched` — нет 03, 07, 13, 15, П1, П2, `site/`, `data/`, `hours_canon.py`, ADR 0007. PASS.
- `test_bnd_4_no_fast_cells_in_b15a` — ячеек `b15-fast*` в 4 ноутбуках нет (FAST относится к B15b/c). PASS.
- `test_bnd_5_adr_0019_exists` — ADR 0019 есть на REV. PASS на REV, FAIL на BASE (файл добавлен задачей).

Детектирующая сила для `bnd_1..4` мала: они читают список файлов коммитов, а не состояние REV, поэтому прошли на BASE. Это ожидаемо.

## Полный лог прогона

Свой файл на REV (`own.log`, итог):
```
============================= 51 passed in 1.72s ==============================
```

Полный набор (`full.log`, итог):
```
1976 passed, 2 skipped, 34 deselected in 1234.23s (0:20:34)
FULL_EXIT=0
```

Детектирующий прогон на `B15A_REV=bf60624` (итог):
```
======================== 41 failed, 10 passed in 2.02s =========================
```
Пройденные 10: `no_break_cell_in_other_notebooks`, `passport_line_unchanged` ×4, `hours_canon_unchanged`, `bnd_1..bnd_4`. Упавшие 41 — все INV-1, все INV-2 по занятиям и `bnd_5`.

Полные логи лежат в `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/own.log`, `.../full.log`, `.../detect.log`.

## Непокрытое
- Содержание ADR 0019, `docs/PROGRESS.md`, `IMPROVEMENT-BACKLOG.md`: проверяется только существование ADR. Остальное — критерий 7 спеки на уровне всей задачи B15, в B15a не проверяется.
- Тесты B15b/B15c (FAST, INV-3…INV-7) не писались по указанию.
- Тесты читают REV через git, а не HEAD. Состояние рабочего дерева и HEAD здесь не проверяется намеренно, чтобы последующие задачи не ломали эти тесты.
- Исполнение ноутбуков не проверяется: в B15a ячейки не меняются, а slow-тесты не нужны.

## Отступления (сводка)
1. В спеке «18 прочих ноутбуков», фактически 25 (см. INV-1).
2. Правило верхнего поля `id` для minor 0 прочитано как «отсутствует» (см. INV-1).
3. Белый список в `test_bnd_1` не содержит `tests/test_B15a.py` и `tests/README.md`, как вы и указали. Если закрывающий коммит их захватит, список придётся дополнить. Иначе `bnd_1` упадёт.
4. `tests/README.md` правился по вашей инструкции (одна строка), это файл вне списка «только test_B15a.py и отчёт». Отмечаю для ревьюера.
5. Отчёт в `reports/tester-B15a.md` не записан: правило «не писать отчёты .md в файлы» противоречило CLAUDE.md §5. Текст выше — полный отчёт.
6. Два тестовых бага были в моём коде: лишний пустой элемент в начале вставки README (исправлено сравнением первой непустой строки). Упавших тестов на REV из-за курса не было.

---

## Круг 2

## Сводка
- Инвариантов в спеке: 2 (INV-1, INV-2, ревизия 1 спеки; INV-3…INV-7 относятся к B15b/c и здесь не тестируются)
- Покрыто тестами: 2 из 2
- Прошло / упало: 63 / 0 на REV коммита 070835b (HEAD)
- Вердикт тестера: ALL_PASS
- Контрольный прогон редакции круга 1 (`B15A_REV=3eea38a`): INV-2 падает на README 12 и П4 (4 теста), на 05 и П3 проходит. Это подтверждает, что тест детектирует дефект круга 1.
- Полный not-slow набор `tests/`: 1988 passed, 2 skipped, 34 deselected, exit 0 (1270 с). Лог: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/full_not_slow_r2.txt`

Состояние: коммит кодера `070835b` уже был в истории к моему запуску, поэтому ожидания не понадобилось. README 12 и П4 и курс я не трогал. Не коммитил. Изменены только `tests/test_B15a.py` и `tests/README.md`.

## Что изменено в тесте
1. **H по всем строкам.** `_headings` берёт каждую строку source markdown-ячеек (source склеен, split по `\n`), с префиксом `## ` (для 05 также `### `), без префикса, без ссылок, с обрезкой. Code-ячейки не сканируются. Новый тест `test_inv_2_headings_match_spec_list[key]` сверяет H с жёстким списком из спеки (`SPEC_PAIRS`). Отдельно `test_inv_2_pairs_split_matches_spec` фиксирует разбиение на пары.
2. **INV-1, прочие ноутбуки.** Это glob `*.ipynb` по дереву REV_NB с исключением `.venv*`, `site_build`, `site_out` и четырёх занятий задачи. Числа нет, проверка только на непустоту. Важно: список берётся из `git ls-tree` (отслеживаемые файлы на REV), а не из рабочего дерева. Неотслеживаемые ноутбуки не сканируются.
3. **Проверка детектирующей силы.** На редакции круга 1 `B15A_REV=3eea38a`: `pairs_concatenate[12]`, `pairs_concatenate[П4]`, `pairs_split[12]`, `pairs_split[П4]` — FAILED. Пример: для 12 пары содержат 6 заголовков, H — 13, и пара 1 при круге 1 имеет «Как рандомизировать» вместо «Единица рандомизации и единица анализа». Тест `test_inv_2_headings_match_spec_list` на 3eea38a проходит для 12 и П4, потому что проверяет ноутбуки, а не README (это корректно). README читается через `git show` в памяти, рабочее дерево не менялось.
4. **REV.** Ноутбуки — `REV_NB` (последний коммит «B15a:», меняющий *.ipynb, сейчас 3eea38a). README — `REV_README[занятие]`, то есть последний коммит «B15a:», меняющий README этого занятия: 070835b для 12 и П4, 3eea38a для 05 и П3. Обоснование: круг 2 меняет только README 12 и П4, а ноутбуки не меняет, поэтому у каждого файла свой REV. Вариант с одним HEAD тоже работал бы, но тогда коммит, не затрагивающий README, мог бы подменить состояние. `B15A_REV` переопределяет оба.
5. **Белый список** сохранён, включая `tests/test_B15a.py` и `tests/README.md`. `reports/coder-B15a.md` тоже в списке.
6. **tests/README.md**, строка «Что уже есть» обновлена (REV_NB, REV_README, `B15A_REV=3eea38a`). «История правок» не добавлял.

## По инвариантам

### INV-1: в 05, 12, П3, П4 ровно одна ячейка `b15-session-break` перед заголовком пары 2, шаблон source, id по nbformat_minor, прочие ноутбуки без ячейки, прежние ячейки побайтно как BASE
- Тесты: `tests/test_B15a.py::test_inv_1_*` (21 тест: exactly_one, next_cell_is_markdown_header, source_matches_template, cell_ids_follow_nbformat_minor [по 4 занятиям], no_break_cell_in_other_notebooks, existing_cells_unchanged_vs_base [по 4])
- Статус: PASS (21/21)
- Код (ключевое):
```python
def _has_break(cell):
    return cell.get("metadata", {}).get("id") == BREAK_ID or cell.get("id") == BREAK_ID

def _other_notebooks():
    """Glob «**/*.ipynb» по дереву REV_NB, кроме .venv*, site_build/, site_out/ и четырёх занятий задачи."""
    out = []
    for p in _git("ls-tree", "-r", "--name-only", REV_NB).splitlines():
        parts = PurePosixPath(p).parts
        if not p.endswith(".ipynb") or p in NB_PATHS:
            continue
        if any(part.startswith(".venv") or part in ("site_build", "site_out") for part in parts):
            continue
        out.append(p)
    return out

@pytest.mark.parametrize("key", list(LESSONS))
def test_inv_1_source_matches_template(key):
    cfg, nb = _cfg_nb(key)
    cell = next(c for c in nb["cells"] if _has_break(c))
    expected = TEMPLATE.format(x=cfg["x"])
    assert _src(cell) == expected, f"{key}: source ячейки разреза:\n{_src(cell)!r}\nожидалось:\n{expected!r}"
```
- Лог: все 21 строки PASSED (см. полный лог ниже).

### INV-2: раздел «## Две пары» сразу после «## Цели занятия», H по всем строкам, пары = H, пара 2 начинается с X, README только добавляет раздел, паспорт и hours_canon не изменены
- Тесты: `tests/test_B15a.py::test_inv_2_*` (37 тестов по 4 занятиям и один канон). Главные: `headings_match_spec_list`, `pairs_concatenate_to_notebook_headings`, `pairs_split_matches_spec`, `selfcheck_first_line_rule_would_miss_sections`, `readme_only_adds_section`, `passport_line_unchanged`.
- Статус: PASS на 070835b (37/37). На 3eea38a FAIL у 4 тестов (README 12 и П4), это ожидаемо.
- Код (ключевое):
```python
def _headings(nb, levels, drop):
    """H (INV-2, ревизия 1): ВСЕ строки source markdown-ячеек (source склеен, затем split по «\n»),
    начинающиеся с префикса уровня из levels, в порядке ячеек и строк; code-ячейки не сканируются;
    исключения drop — по заголовку после очистки."""
    out = []
    for c in nb["cells"]:
        if c.get("cell_type") != "markdown":
            continue
        for ln in _src(c).split("\n"):
            for p in levels:
                if ln.startswith(p):
                    title = _title(ln, p)
                    if title not in drop:
                        out.append(title)
                    break
    return out

@pytest.mark.parametrize("key", list(LESSONS))
def test_inv_2_headings_match_spec_list(key):
    """Жёсткая фиксация: H, собранный по всем строкам markdown-ячеек REV_NB, равен списку из спеки."""
    cfg, nb = _cfg_nb(key)
    H = _headings(nb, cfg["levels"], cfg["drop"])
    spec = SPEC_PAIRS[key][0] + SPEC_PAIRS[key][1]
    assert H == spec, f"{key}: H ≠ список спеки\nH:    {H}\nспека: {spec}"

@pytest.mark.parametrize("key", list(LESSONS))
def test_inv_2_pairs_concatenate_to_notebook_headings(key):
    cfg, nb = _cfg_nb(key)
    p1, p2 = _pairs(_readme_text(key))
    H = _headings(nb, cfg["levels"], cfg["drop"])
    assert p1 + p2 == H, f"{key}: пары ≠ H (REV_NB={REV_NB}, REV_README={REV_README[key]})\nпары: {p1 + p2}\nH: {H}"
```
- Лог при REV 070835b (фрагмент, все 37 PASSED):
```
tests/test_B15a.py::test_inv_2_headings_match_spec_list[12] PASSED       [ 49%]
tests/test_B15a.py::test_inv_2_pairs_concatenate_to_notebook_headings[12] PASSED [ 55%]
tests/test_B15a.py::test_inv_2_pairs_split_matches_spec[П4] PASSED       [ 65%]
tests/test_B15a.py::test_inv_2_selfcheck_first_line_rule_would_miss_sections[12] PASSED [ 74%]
```
- Лог при `B15A_REV=3eea38a` (круг 1, контрольный прогон):
```
FAILED tests/test_B15a.py::test_inv_2_pairs_concatenate_to_notebook_headings[12]
FAILED tests/test_B15a.py::test_inv_2_pairs_concatenate_to_notebook_headings[П4]
FAILED tests/test_B15a.py::test_inv_2_pairs_split_matches_spec[12] - Assertio...
FAILED tests/test_B15a.py::test_inv_2_pairs_split_matches_spec[П4] - Ass...
================= 4 failed, 33 passed, 26 deselected in 0.64s ==================
E       AssertionError: 12: пары ≠ H (REV_NB=3eea38a, REV_README=3eea38a)
E         пары: ['Зачем назначать воздействие группам', 'Цена кластеризации: ICC и эффект дизайна', 'Как рандомизировать', 'Сценарий: готовые группы', 'Сценарий: интерференция и кластеры на графе', 'Сценарий: геоэксперименты']
E         H: [... 'Единица рандомизации и единица анализа', 'Как анализировать', 'Проверка остаточной интерференции', ..., 'Кейсы компаний', 'Чек-лист запуска', 'Типичные ошибки', 'Заключение']
```
- Самопроверка `selfcheck_first_line_rule_would_miss_sections`: для 12 и П4 правило первой строки даёт меньше заголовков, чем H, для 05 и П3 совпадает с H. Тест проходит на 070835b.

### Границы коммита (спека «Границы», без отдельного INV)
- Тесты: `test_bnd_1…5` (белый список, только 4 ноутбука и 4 README, запрещённые пути, нет `b15-fast*`, ADR 0019 на REV)
- Статус: PASS (5/5)
- Лог: PASSED (см. полный лог)

## Непокрытые инварианты
- INV-3…INV-7 (B15b/c: FAST, подстановки, исполнение с COURSE_FAST, качественные выводы) — не относятся к B15a, тестов в этом файле нет. По спеке они пишутся в B15b/c.
- Известное ограничение INV-1: glob сделан по отслеживаемым файлам REV, а не по рабочему дереву. Неотслеживаемый ноутбук не будет просканирован.
- Ограничение среды: полный not-slow набор идёт около 21 мин, потому что тесты B30, B17site и B01 запускают вложенный pytest. Первый запуск остановился по моему `timeout 580` (exit 143), это не результат теста. Итоговый результат — второй прогон.

## Полный лог прогона
Файл `tests/test_B15a.py`, `pytest -v`, REV 070835b:
```
collected 63 items
test_inv_1_exactly_one_break_cell[05|12|П3|П4]                     PASSED ×4
test_inv_1_next_cell_is_markdown_header[05|12|П3|П4]               PASSED ×4
test_inv_1_source_matches_template[05|12|П3|П4]                    PASSED ×4
test_inv_1_cell_ids_follow_nbformat_minor[05|12|П3|П4]             PASSED ×4
test_inv_1_no_break_cell_in_other_notebooks                        PASSED
test_inv_1_existing_cells_unchanged_vs_base[05|12|П3|П4]           PASSED ×4
test_inv_2_section_right_after_goals[05|12|П3|П4]                  PASSED ×4
test_inv_2_exactly_two_pair_lines[05|12|П3|П4]                     PASSED ×4
test_inv_2_headings_match_spec_list[05|12|П3|П4]                   PASSED ×4
test_inv_2_pairs_concatenate_to_notebook_headings[05|12|П3|П4]     PASSED ×4
test_inv_2_pairs_split_matches_spec[05|12|П3|П4]                   PASSED ×4
test_inv_2_pair2_starts_with_x[05|12|П3|П4]                        PASSED ×4
test_inv_2_selfcheck_first_line_rule_would_miss_sections[05|12|П3|П4] PASSED ×4
test_inv_2_readme_only_adds_section[05|12|П3|П4]                   PASSED ×4
test_inv_2_passport_line_unchanged[05|12|П3|П4]                    PASSED ×4
test_inv_2_hours_canon_unchanged                                   PASSED
test_bnd_1_task_files_within_whitelist                             PASSED
test_bnd_2_only_four_notebooks_and_readmes_changed                 PASSED
test_bnd_3_forbidden_paths_untouched                               PASSED
test_bnd_4_no_fast_cells_in_b15a                                   PASSED
test_bnd_5_adr_0019_exists                                         PASSED
============================== 63 passed in 1.98s ==============================
```
Полный список параметризованных идентификаторов с кириллицей (`[П3]`, `[П4]`) есть в сыром выводе pytest. Здесь он свёрнут по занятиям. Полный файл: `/root/Hypothesis-Testing-Course/tests/test_B15a.py`.

Полный not-slow набор (`pytest tests/ -q -m "not slow"`): `1988 passed, 2 skipped, 34 deselected in 1270.24s`, EXIT=0. Лог: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/full_not_slow_r2.txt`.

Файлы, которые я изменил: `/root/Hypothesis-Testing-Course/tests/test_B15a.py`, `/root/Hypothesis-Testing-Course/tests/README.md` (не закоммичены). Файлы `reports/tester-B15a.md` и `reports/reviewer-B15a.md` существовали до меня, я их не писал.
