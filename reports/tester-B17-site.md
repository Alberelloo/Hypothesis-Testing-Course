# Тест-отчёт B17-site

> Отчёт перенесён форманом из финального сообщения тестера.

Вердикт тестера: ALL_PASS на REV = a2f9436. Все 6 инвариантов покрыты тестами, все тесты проходят. Файл: `/root/Hypothesis-Testing-Course/tests/test_B17site.py` (24 теста: 22 быстрых, 2 slow). Строка о нём добавлена в `/root/Hypothesis-Testing-Course/tests/README.md`. Коммитов не делал, `site/`, спеку и курс не трогал.

## Сводка
- Инвариантов в спеке: 6
- Покрыто тестами: 6 (24 теста, из них 2 slow)
- Прошло / упало (на REV): 24 / 0 (быстрые 22/0, slow 2/0)
- Полный not-slow набор `tests/`: 1581 passed, 2 skipped, 19 deselected, код 0 (финальный прогон после последней правки файла)
- Детектирующая сила: на сборке BASE упали 15 из 22 быстрых тестов; при REV = a2f9436^ упал 1 (см. раздел «Детектирующая сила»)
- Вердикт тестера: ALL_PASS

## Конвенции, принятые в тесте
- Коммиты задачи: `B17-site:` = только a2f9436. BASE = a2f9436^, REV = a2f9436 (env `B17SITE_REV`).
- Файлы задачи: объединение файлов коммитов «B17-site:» против родителей (7 файлов).
- Корпус плейбуков: по рабочему дереву, `[12]. */<занятие>/playbook/*.md`. Непустота и наличие 1.17 проверяются. Сейчас корпус = 1 занятие, 2 файла.
- Сайт: фикстура `site` один раз запускает сборщик (через `sys.executable -I`, это python из .venv-tests) в ROOT, код 0.
- Ноутбуки и исходники берутся через `git show REV:path`; ноутбуки парсятся через json.

## По инвариантам

### INV-1: страницы плейбука и nav (структурный)
- Тесты:
  - `test_inv_1_corpus_nonempty_and_contains_1_17`
  - `test_inv_1_page_exists[...]` ×2
  - `test_inv_1_text_equals_source_except_links[...]` ×2
  - `test_inv_1_nav_block_directly_after_lesson[1.17]`
  - `test_inv_1_nav_playbook_line_count_equals_corpus`
- Статус: PASS (все 6)
- Код (ключевое):
```python
@pytest.mark.parametrize("e", CORPUS, ids=PAGE_IDS)
def test_inv_1_text_equals_source_except_links(site, e):
    src = ANY_LINK.sub("]()", _rev_text(e["src"]))
    page = ANY_LINK.sub("]()", _read(site / "docs" / e["page"]))
    assert src == page, "тексты различаются вне ссылок"

@pytest.mark.parametrize("lid", LESSON_IDS)
def test_inv_1_nav_block_directly_after_lesson(site, lid):
    lines = _read(site / "mkdocs.yml").split("\n")
    entries = LESSON_ENTRIES[lid]
    page = entries[0]["lesson_page"]
    idx = [i for i, ln in enumerate(lines) if ln.rstrip().endswith(": " + page)]
    assert len(idx) == 1
    i = idx[0]
    expected = [f'    - "{lid} · {_h1(_rev_text(e["src"]))}": {e["page"]}' for e in entries]
    assert lines[i + 1:i + 1 + len(expected)] == expected
    nxt = lines[i + 1 + len(expected)] if i + 1 + len(expected) < len(lines) else ""
    assert "-playbook/" not in nxt
    assert nxt == "" or nxt.startswith(('    - "', '  - ')), f"после блока не строка занятия/курса: {nxt!r}"
```
- Лог (быстрый прогон, `-v`):
```
tests/test_B17site.py::test_inv_1_corpus_nonempty_and_contains_1_17 PASSED [  4%]
tests/test_B17site.py::test_inv_1_page_exists[course-1/l17-playbook/design-doc-template.md] PASSED [  9%]
tests/test_B17site.py::test_inv_1_page_exists[course-1/l17-playbook/lifecycle-and-roles.md] PASSED [ 13%]
tests/test_B17site.py::test_inv_1_text_equals_source_except_links[course-1/l17-playbook/design-doc-template.md] PASSED [ 18%]
tests/test_B17site.py::test_inv_1_text_equals_source_except_links[course-1/l17-playbook/lifecycle-and-roles.md] PASSED [ 22%]
tests/test_B17site.py::test_inv_1_nav_block_directly_after_lesson[1.17] PASSED [ 27%]
tests/test_B17site.py::test_inv_1_nav_playbook_line_count_equals_corpus PASSED [ 31%]
```

### INV-2: ссылки из занятия 1.17 на плейбук (контентный)
- Тесты:
  - `test_inv_2_no_bare_playbook_links_on_lesson_page[1.17]`
  - `test_inv_2_relative_playbook_links_resolve[1.17]`
  - `test_inv_2_links_cover_referenced_playbook_pages[1.17]`
  - `test_inv_2_count_equals_source_notebook[1.17]`
- Статус: PASS (все 4)
- Код (ключевое):
```python
@pytest.mark.parametrize("lid", LESSON_IDS)
def test_inv_2_count_equals_source_notebook(site, lid):
    entries = LESSON_ENTRIES[lid]
    page = entries[0]["lesson_page"]
    nb_refs = len(re.findall(r"\]\(playbook/", "\n".join(_md_cells(_rev_text(entries[0]["nb"])))))
    readme_refs = len(re.findall(r"\]\(playbook/", _rev_text(entries[0]["readme"])))
    page_refs = sum("-playbook/" in t for t in LINK.findall(_page_md(site, page)))
    assert readme_refs == 0, "в README появились ссылки на playbook/: счёт INV-2 нужно пересмотреть"
    assert page_refs == nb_refs, f"на странице {page_refs}, в ноутбуке {nb_refs}"
```
- Лог (быстрый прогон):
```
tests/test_B17site.py::test_inv_2_no_bare_playbook_links_on_lesson_page[1.17] PASSED [ 36%]
tests/test_B17site.py::test_inv_2_relative_playbook_links_resolve[1.17] PASSED [ 40%]
tests/test_B17site.py::test_inv_2_links_cover_referenced_playbook_pages[1.17] PASSED [ 45%]
tests/test_B17site.py::test_inv_2_count_equals_source_notebook[1.17] PASSED [ 50%]
```

### INV-3: ссылки внутри страниц плейбука (контентный)
- Тесты:
  - `test_inv_3_no_github_tree_links_in_playbook_page[...]` ×2
  - `test_inv_3_relative_links_resolve[...]` ×2
  - `test_inv_3_ipynb_and_index_links_not_lost[...]` ×2
- Статус: PASS (все 6)
- Код (ключевое):
```python
@pytest.mark.parametrize("e", CORPUS, ids=PAGE_IDS)
def test_inv_3_ipynb_and_index_links_not_lost(site, e):
    src = _rev_text(e["src"])
    d3_src = len(re.findall(r"\]\(" + re.escape(D3) + r"[^)\s]*\)", src))
    page = _read(site / "docs" / e["page"])
    to_site = sum(1 for t in LINK.findall(page) if _is_rel(t) and re.search(r"(\.ipynb|index\.md)$", t.split("#")[0]))
    assert d3_src > 0, "в источнике нет D3-ссылок: тест бессодержателен"
    assert to_site == d3_src, f"на странице {to_site} ссылок на ipynb/index.md, в источнике D3: {d3_src}"
```
- Лог (быстрый прогон):
```
tests/test_B17site.py::test_inv_3_no_github_tree_links_in_playbook_page[course-1/l17-playbook/design-doc-template.md] PASSED [ 54%]
tests/test_B17site.py::test_inv_3_no_github_tree_links_in_playbook_page[course-1/l17-playbook/lifecycle-and-roles.md] PASSED [ 59%]
tests/test_B17site.py::test_inv_3_relative_links_resolve[course-1/l17-playbook/design-doc-template.md] PASSED [ 63%]
tests/test_B17site.py::test_inv_3_relative_links_resolve[course-1/l17-playbook/lifecycle-and-roles.md] PASSED [ 68%]
tests/test_B17site.py::test_inv_3_ipynb_and_index_links_not_lost[course-1/l17-playbook/design-doc-template.md] PASSED [ 72%]
tests/test_B17site.py::test_inv_3_ipynb_and_index_links_not_lost[course-1/l17-playbook/lifecycle-and-roles.md] PASSED [ 77%]
```

### INV-4: честное сравнение сборок BASE и REV (структурный, slow)
- Тест: `test_inv_4_site_unchanged_except_playbook` (`@pytest.mark.slow`)
- Статус: PASS
- Код (ключевое):
```python
@pytest.mark.slow
def test_inv_4_site_unchanged_except_playbook():
    tmp = Path(tempfile.mkdtemp(prefix="b17site-"))
    wts = {"base": tmp / "base", "rev": tmp / "rev"}
    try:
        _git("worktree", "add", "--detach", str(wts["base"]), BASE)
        _git("worktree", "add", "--detach", str(wts["rev"]), REV)
        ...  # две сборки: python -I <wt>/site/build_site.py
        assert R - B == expected_new   # ровно страницы плейбука
        assert B - R == set()
        # ipynb занятий: замена ](<slug>-playbook/ -> ](playbook/ даёт побайтно BASE
        # mkdocs.yml: строки без -playbook/ равны BASE
        # прочие файлы: побайтно
    finally:
        for wt in wts.values():
            subprocess.run(["git", "worktree", "remove", "--force", str(wt)], cwd=ROOT, ...)
        shutil.rmtree(tmp, ignore_errors=True)
    assert str(tmp) not in _git("worktree", "list"), "worktree не удалены"
```
- Лог (slow прогон, `-v`):
```
tests/test_B17site.py::test_inv_4_site_unchanged_except_playbook PASSED  [ 50%]
tests/test_B17site.py::test_inv_5_not_slow_suite_green PASSED            [100%]
================= 2 passed, 22 deselected in 397.18s (0:06:37) =================
EXIT=0
```
(Время общее для обоих slow-тестов; отдельное время INV-4 в лог не выводилось.)

### INV-5: регрессия и сборка (исполняемость)
- Тесты:
  - `test_inv_5_b14a_inv5_and_b01_green` (быстрый: `pytest tests/test_B14a.py -k inv_5` и `tests/test_B01.py` в подпроцессе)
  - `test_inv_5_not_slow_suite_green` (`@pytest.mark.slow`: `pytest tests/ -m "not slow" --ignore=tests/test_B17site.py` в подпроцессе)
- Статус: PASS (оба)
- Код (ключевое):
```python
def test_inv_5_b14a_inv5_and_b01_green():
    for args in (["tests/test_B14a.py", "-k", "inv_5"], ["tests/test_B01.py"]):
        r = _pytest(*args)
        assert r.returncode == 0, f"{args}: код {r.returncode}\n{r.stdout[-3000:]}"

@pytest.mark.slow
def test_inv_5_not_slow_suite_green():
    r = _pytest("tests/", "-m", "not slow", "--ignore=tests/test_B17site.py")
    assert r.returncode == 0, f"код {r.returncode}\n{r.stdout[-3000:]}"
```
- Лог: быстрый прогон — `test_inv_5_b14a_inv5_and_b01_green PASSED [ 81%]`; slow — см. INV-4 (`test_inv_5_not_slow_suite_green PASSED`, 397 с).
- Примечание: `--ignore` нужен, иначе вложенный прогон снова запустит этот же тест (рекурсия). Это отступление от буквального «pytest -m not slow tests/», этот файл в нём исключён.

### INV-6: границы коммита и документация (структурный)
- Тесты:
  - `test_inv_6_task_files_within_allowed_list`
  - `test_inv_6_no_notebooks_or_course_paths_in_task_files`
  - `test_inv_6_adr_at_rev_has_addendum_markers` (также проверяет, что фраза «Плейбук не попадает на сайт» удалена, по R5)
  - `test_inv_6_progress_at_rev_mentions_b17_site` (подстрока + diff коммитов задачи, см. ниже)
- Статус: PASS (все 4)
- Код (ключевое, PROGRESS):
```python
def test_inv_6_progress_at_rev_mentions_b17_site():
    assert "B17-site" in _rev_text(PROGRESS)
    added = []
    for c in COMMITS:
        diff = _git("show", "--format=", "-p", c, "--", PROGRESS)
        added += [ln for ln in diff.split("\n") if ln.startswith("+") and not ln.startswith("+++") and "B17-site" in ln]
    assert added, "коммиты задачи не добавили в PROGRESS строку с B17-site"
```
- Лог (быстрый прогон):
```
tests/test_B17site.py::test_inv_6_task_files_within_allowed_list PASSED  [ 86%]
tests/test_B17site.py::test_inv_6_no_notebooks_or_course_paths_in_task_files PASSED [ 90%]
tests/test_B17site.py::test_inv_6_adr_at_rev_has_addendum_markers PASSED [ 95%]
tests/test_B17site.py::test_inv_6_progress_at_rev_mentions_b17_site PASSED [100%]
====================== 22 passed, 2 deselected in 12.56s =======================
```

## Детектирующая сила
- (a) Состояние без правки: сборка BASE (a2f9436^) во временной git worktree, запуск быстрых тестов с `B17SITE_BUILT=<worktree>/site_build` (фикстура не собирает, читает готовую папку). Worktree удалён после прогона.
  - Результат: 15 failed, 7 passed.
  - Упали: все INV-1 (`page_exists` ×2, `text_equals_source` ×2, `nav_block` ×1, `nav_count` ×1), все INV-2 (×3), все INV-3 (×6).
  - Прошли: `corpus_nonempty`, `test_inv_5_b14a_inv5_and_b01_green`, четыре теста INV-6. Проверки по ROOT и git здесь не ловят состояние сайта, это ожидаемо.
  - Хвост лога (`/tmp/claude-0/.../scratchpad/det-a-built-base.log`): `FAILED tests/test_B17site.py::test_inv_3_ipynb_and_index_links_not_lost[course-1/l17-playbook/lifecycle-and-roles.md] … FileNotFoundError: .../site_build/docs/course-1/l17-playbook/lifecycle-and-roles.md`, итог `15 failed, 7 passed, 2 deselected in 11.75s`.
- (b) Git-проверки на состоянии до задачи: `B17SITE_REV='a2f9436^' pytest tests/test_B17site.py -m "not slow"`.
  - Результат: 1 failed, 21 passed.
  - Упал `test_inv_6_adr_at_rev_has_addendum_markers`: в ADR до задачи нет B17-site, Colab и -playbook/. Это ожидаемо.
  - Лог: `FAILED tests/test_B17site.py::test_inv_6_adr_at_rev_has_addendum_markers`, итог `1 failed, 21 passed, 2 deselected in 13.30s`.
- Слабое место, найденное и исправлено: исходная проверка PROGRESS (подстрока B17-site) не различала состояния. До задачи в PROGRESS уже 2 упоминания B17-site, и тест проходил на BASE. Добавлена diff-проверка коммитов задачи: в ac96451 и 920b25d по 0 строк с B17-site в PROGRESS, в a2f9436 их 3. Diff-часть не зависит от `B17SITE_REV` (читает коммиты задачи), поэтому под REV = a2f9436^ этот тест по-прежнему проходит. Это ограничение, а не скрытый провал.

## Непокрытые инварианты и ограничения
- Корпус плейбуков сейчас = одно занятие (1.17). Все параметризованные тесты INV-1…INV-3 проходят по корпусу, но поведение при нескольких занятиях с плейбуком не проверяется, пока такого занятия нет.
- INV-2 считает ссылки только в ноутбуке (как сказано в спеке); README должен оставаться без ссылок на `playbook/`, это проверяется отдельным assert.
- Ограничение Colab (R5) машинно не проверяется, это свойство внешнего сервиса. Проверяется только присутствие текста в ADR.
- Отклонения от буквы задания, сделанные осознанно:
  - python берётся как `sys.executable` (это .venv-tests), а не строка `python3`.
  - Введён env-хук `B17SITE_BUILT` (только для проверки детектирующей силы; в обычном прогоне не задан).
  - INV-5 разбит на быстрый и slow, вложенный полный набор исключает этот файл.

## Факт, относящийся к параллельным прогонам
- Первый полный прогон `pytest tests/ -m "not slow"` дал 1 падение: `tests/test_B01.py::test_inv_9_site_pages_count` — `AssertionError: 17 != 22` (в `site_build/docs/course-1` было 17 ipynb вместо 22).
- Причина по времени: в то же время я запускал детекцию (a). Её быстрый тест INV-5 вложенно запускает `tests/test_B01.py`, а тот (`test_inv_9_site_builds`) пересобирает `ROOT/site_build`. Одновременные прогоны двух pytest, которые оба пишут в `site_build`, конфликтуют.
- Повтор полного прогона последовательно: 1581 passed, 2 skipped, 19 deselected, код 0. Финальный повтор на окончательной версии файла: тот же результат (`final-full.log`, 405 с).
- Вывод для использования: прогоны, которые пересобирают `site_build` (B01, B17site, B14a), нельзя запускать параллельно.

## Полный лог прогона
- Полный not-slow набор (финальный, последовательно): `1581 passed, 2 skipped, 19 deselected in 405.20s (0:06:45)`, EXIT=0. Лог: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/final-full.log`
- test_B17site.py, быстрые: `22 passed, 2 deselected in 12.56s`. Лог: `…/scratchpad/fast-main.log`
- test_B17site.py, slow: `2 passed, 22 deselected in 397.18s`, EXIT=0. Лог: `…/scratchpad/slow-main.log`
- Git: `git worktree list` показывает только `/root/Hypothesis-Testing-Course  a2f9436 [feat/autonomous-improvement]`. `git status`: ` M tests/README.md`, `?? tests/test_B17site.py`. Коммита нет.