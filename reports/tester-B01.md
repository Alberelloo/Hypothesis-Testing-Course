# Тест-отчёт B01

## Сводка

- Инвариантов в спеке: 11 (INV-1…INV-11) + META-1…META-5 (общий файл)
- Покрыто тестами: 11 из 11 (INV-4 через META-4), META-1…META-5 покрыты
- Прошло / упало: 472 / 0 (пропущено 2, см. ниже)
- Вердикт тестера: ALL_PASS

Пропуски (не ошибки, предусмотрены кодом теста): `test_inv_2b_no_relative_cross_lesson[README.md]` (C1/README.md не лежит в папке занятия, INV-2b к нему не применим) и `test_inv_3a_seminar_data_paths[П1]` (в П1 нет LOCAL_PATH/REPO_PATH, INV-3a не применим).

Отступления от буквы спеки (всё прозрачно, по согласованию с тестером):
1. INV-1a параметризован по правилу (R2…R8), а не по паре (правило, файл); внутри теста каждое совпадение печатается с именем файла.
2. INV-10 дополнительно проверяет поле `id` ячеек (запрещено по разделу «Трогать запрещено»).
3. INV-2: добавлен `test_inv_2_d3_format_info`, требующий tree-формат для всех ссылок на Курс I (требуемый результат п.3). В INV-2 по алгоритму blob-ссылки проходят; по факту их 0.
4. INV-3a: проверка «quote(REPO_PATH)» — это подстрока выражения в тексте ячейки (как записано в спеке), а не значение quote().
5. git-вызовы идут с `-c core.quotepath=off` (иначе кириллические пути в выводе git экранируются и не сравниваются).
6. INV-9 (ссылки) зависит от сборки из `test_inv_9_site_builds` в той же сессии: читает `site_build/`, который собран этим прогоном.

## По инвариантам

### INV-1a: нет номеров старой структуры (R1…R8)
- Тест(ы): `tests/test_B01.py::test_inv_1a_R1_markdown_and_code`, `tests/test_B01.py::test_inv_1a_rules_markdown`
- Статус: PASS
- Код теста:
```python
@pytest.mark.parametrize("rule", ["R1"], ids=["R1"])
def test_inv_1a_R1_markdown_and_code(rule):
    """INV-1a R1 = [123]\\.П\\d+ ни в корпусе markdown, ни в корпусе code."""
    pat = re.compile(r"[123]\.П\d+")
    problems = []
    for p, kind in CORPUS:
        text = md_corpus_text(p, kind)
        problems += [f"{p.relative_to(C1)} [markdown]\n{_fmt([m], text)}" for m in pat.finditer(text)]
    for p in NB_FILES:
        text = nb_code_text(p)
        problems += [f"{p.relative_to(C1)} [code]\n{_fmt([m], text)}" for m in pat.finditer(text)]
    assert not problems, "R1 нашёл старые номера семинаров:\n" + "\n".join(problems)
```
```python
@pytest.mark.parametrize("rule", list(R_RULES), ids=list(R_RULES))
def test_inv_1a_rules_markdown(rule):
    """INV-1a R2…R8: ни одно правило не находит совпадений в корпусе markdown.
    Отступление от спеки: тест параметризован по правилу, а не по (правило, файл);
    имя файла печатается в сообщении каждого совпадения."""
    pat = re.compile(R_RULES[rule])
    problems = []
    for p, kind in CORPUS:
        text = md_corpus_text(p, kind)
        for m in pat.finditer(text):
            problems.append(f"{p.relative_to(C1)}\n{_fmt([m], text)}")
    assert not problems, f"{rule} нашёл совпадения:\n" + "\n".join(problems)
```
- Лог (группа прогона `pytest -v -s -k` по этому инварианту):
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
collecting ... collected 388 items / 380 deselected / 8 selected

tests/test_B01.py::test_inv_1a_R1_markdown_and_code[R1] PASSED
tests/test_B01.py::test_inv_1a_rules_markdown[R2] PASSED
tests/test_B01.py::test_inv_1a_rules_markdown[R3] PASSED
tests/test_B01.py::test_inv_1a_rules_markdown[R4] PASSED
tests/test_B01.py::test_inv_1a_rules_markdown[R5] PASSED
tests/test_B01.py::test_inv_1a_rules_markdown[R6] PASSED
tests/test_B01.py::test_inv_1a_rules_markdown[R7] PASSED
tests/test_B01.py::test_inv_1a_rules_markdown[R8] PASSED

====================== 8 passed, 380 deselected in 2.27s =======================
```

### INV-1b: общий поиск OLD с allowlist
- Тест(ы): `tests/test_B01.py::test_inv_1b_allowlist`
- Статус: PASS
- Код теста:
```python
@pytest.mark.parametrize("path,kind", CORPUS_NO_PY, ids=CORPUS_NO_PY_IDS)
def test_inv_1b_allowlist(path, kind):
    """INV-1b: каждое совпадение `(?<![\\d.,])OLD(?![\\d%])` в markdown (без .py)
    лежит внутри разрешённого фрагмента allowlist для этого файла."""
    text = md_corpus_text(path, kind)
    pat = re.compile(r"(?<![\d.,])" + OLD + r"(?![\d%])")
    matches = list(pat.finditer(text))
    lesson = lesson_of(path)
    intervals = []
    if lesson is not None:
        for pref, fname, frag, _n in ALLOW:
            if not _prefix(lesson) == pref or path.name != fname:
                continue
            for fm in re.finditer(re.escape(frag), text):
                intervals.append((fm.start(), fm.end(), frag))
    unexpected = [
        m for m in matches
        if not any(s <= m.start() and m.end() <= e for s, e, _ in intervals)
    ]
    print(f"[info] {path.relative_to(C1)}: совпадений OLD = {len(matches)}, "
          f"разрешённых фрагментов = {len(intervals)}")
    assert not unexpected, (
        "непразрешённые совпадения OLD (не из allowlist):\n" + _fmt(unexpected, text)
    )
```
- Лог (группа прогона `pytest -v -s -k` по этому инварианту):
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
collecting ... collected 388 items / 345 deselected / 43 selected

tests/test_B01.py::test_inv_1b_allowlist[01. \u0421\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430 \u0432 Python. \u0411\u0443\u0442\u0441\u0442\u0440\u0430\u043f/README.md] [info] 01. Статистика в Python. Бутстрап/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[01. \u0421\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430 \u0432 Python. \u0411\u0443\u0442\u0441\u0442\u0440\u0430\u043f/lecture.ipynb] [info] 01. Статистика в Python. Бутстрап/lecture.ipynb: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[02. \u0412\u0432\u0435\u0434\u0435\u043d\u0438\u0435 \u0432 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437 \u0438 \u0434\u0438\u0437\u0430\u0439\u043d AB/README.md] [info] 02. Введение в тестирование гипотез и дизайн AB/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[02. \u0412\u0432\u0435\u0434\u0435\u043d\u0438\u0435 \u0432 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437 \u0438 \u0434\u0438\u0437\u0430\u0439\u043d AB/lecture.ipynb] [info] 02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[03. \u041c\u0435\u0442\u0440\u0438\u043a\u0438 \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0435 \u043a \u0442\u0435\u0441\u0442\u0443/README.md] [info] 03. Метрики и доверие к тесту/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[03. \u041c\u0435\u0442\u0440\u0438\u043a\u0438 \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0435 \u043a \u0442\u0435\u0441\u0442\u0443/lecture.ipynb] [info] 03. Метрики и доверие к тесту/lecture.ipynb: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[04. \u041c\u043d\u043e\u0436\u0435\u0441\u0442\u0432\u0435\u043d\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437/README.md] [info] 04. Множественное тестирование гипотез/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[04. \u041c\u043d\u043e\u0436\u0435\u0441\u0442\u0432\u0435\u043d\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437/lecture.ipynb] [info] 04. Множественное тестирование гипотез/lecture.ipynb: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[05. \u041c\u0435\u0442\u043e\u0434\u044b \u0443\u0441\u043a\u043e\u0440\u0435\u043d\u0438\u044f AB \u0442\u0435\u0441\u0442\u043e\u0432/README.md] [info] 05. Методы ускорения AB тестов/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[05. \u041c\u0435\u0442\u043e\u0434\u044b \u0443\u0441\u043a\u043e\u0440\u0435\u043d\u0438\u044f AB \u0442\u0435\u0441\u0442\u043e\u0432/lecture.ipynb] [info] 05. Методы ускорения AB тестов/lecture.ipynb: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[06. \u041f\u043e\u0434\u0431\u043e\u0440 \u0443\u0440\u043e\u0432\u043d\u044f \u0437\u043d\u0430\u0447\u0438\u043c\u043e\u0441\u0442\u0438 \u0438 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u0432\u044b\u0431\u043e\u0440\u043a\u0438 \u0442\u0435\u0441\u0442\u0430/README.md] [info] 06. Подбор уровня значимости и размера выборки теста/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[06. \u041f\u043e\u0434\u0431\u043e\u0440 \u0443\u0440\u043e\u0432\u043d\u044f \u0437\u043d\u0430\u0447\u0438\u043c\u043e\u0441\u0442\u0438 \u0438 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u0432\u044b\u0431\u043e\u0440\u043a\u0438 \u0442\u0435\u0441\u0442\u0430/lecture.ipynb] [info] 06. Подбор уровня значимости и размера выборки теста/lecture.ipynb: совпадений OLD = 1, разрешённых фрагментов = 1
PASSED
tests/test_B01.py::test_inv_1b_allowlist[07. \u041e\u043f\u0430\u0441\u043d\u043e\u0441\u0442\u044c \u043c\u0430\u043b\u043e\u0439 \u043c\u043e\u0449\u043d\u043e\u0441\u0442\u0438. \u041e\u0448\u0438\u0431\u043a\u0438 S \u0438 M \u0442\u0438\u043f\u043e\u0432/README.md] [info] 07. Опасность малой мощности. Ошибки S и M типов/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[07. \u041e\u043f\u0430\u0441\u043d\u043e\u0441\u0442\u044c \u043c\u0430\u043b\u043e\u0439 \u043c\u043e\u0449\u043d\u043e\u0441\u0442\u0438. \u041e\u0448\u0438\u0431\u043a\u0438 S \u0438 M \u0442\u0438\u043f\u043e\u0432/lecture.ipynb] [info] 07. Опасность малой мощности. Ошибки S и M типов/lecture.ipynb: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[08. \u0413\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] [info] 08. Графическое Тестирование/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[08. \u0413\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] [info] 08. Графическое Тестирование/lecture.ipynb: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[09. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] [info] 09. Последовательное тестирование/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[09. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] [info] 09. Последовательное тестирование/lecture.ipynb: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/README.md] [info] 10. Futility-анализ/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/lecture.ipynb] [info] 10. Futility-анализ/lecture.ipynb: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[11. Switchback \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] [info] 11. Switchback тестирование/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[11. Switchback \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] [info] 11. Switchback тестирование/lecture.ipynb: совпадений OLD = 1, разрешённых фрагментов = 1
PASSED
tests/test_B01.py::test_inv_1b_allowlist[12. \u041a\u043b\u0430\u0441\u0442\u0435\u0440\u043d\u044b\u0435 AB \u0442\u0435\u0441\u0442\u044b/README.md] [info] 12. Кластерные AB тесты/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[12. \u041a\u043b\u0430\u0441\u0442\u0435\u0440\u043d\u044b\u0435 AB \u0442\u0435\u0441\u0442\u044b/lecture.ipynb] [info] 12. Кластерные AB тесты/lecture.ipynb: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[13. \u0411\u0430\u0439\u0435\u0441\u043e\u0432\u0441\u043a\u0438\u0435 AB \u0442\u0435\u0441\u0442\u044b/README.md] [info] 13. Байесовские AB тесты/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[13. \u0411\u0430\u0439\u0435\u0441\u043e\u0432\u0441\u043a\u0438\u0435 AB \u0442\u0435\u0441\u0442\u044b/lecture.ipynb] [info] 13. Байесовские AB тесты/lecture.ipynb: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[14. \u041c\u043d\u043e\u0433\u043e\u0440\u0443\u043a\u0438\u0435 \u0431\u0430\u043d\u0434\u0438\u0442\u044b (MAB)/README.md] [info] 14. Многорукие бандиты (MAB)/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[14. \u041c\u043d\u043e\u0433\u043e\u0440\u0443\u043a\u0438\u0435 \u0431\u0430\u043d\u0434\u0438\u0442\u044b (MAB)/lecture.ipynb] [info] 14. Многорукие бандиты (MAB)/lecture.ipynb: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[15. Interleaving \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] [info] 15. Interleaving тестирование/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[15. Interleaving \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] [info] 15. Interleaving тестирование/lecture.ipynb: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[16. \u041c\u0435\u0442\u0430-\u0430\u043d\u0430\u043b\u0438\u0437 AB \u0442\u0435\u0441\u0442\u043e\u0432/README.md] [info] 16. Мета-анализ AB тестов/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[16. \u041c\u0435\u0442\u0430-\u0430\u043d\u0430\u043b\u0438\u0437 AB \u0442\u0435\u0441\u0442\u043e\u0432/lecture.ipynb] [info] 16. Мета-анализ AB тестов/lecture.ipynb: совпадений OLD = 5, разрешённых фрагментов = 5
PASSED
tests/test_B01.py::test_inv_1b_allowlist[17. AB \u0442\u0435\u0441\u0442\u044b \u0432 \u043a\u043e\u043c\u043f\u0430\u043d\u0438\u044f\u0445/README.md] [info] 17. AB тесты в компаниях/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[17. AB \u0442\u0435\u0441\u0442\u044b \u0432 \u043a\u043e\u043c\u043f\u0430\u043d\u0438\u044f\u0445/lecture.ipynb] [info] 17. AB тесты в компаниях/lecture.ipynb: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[README.md] [info] README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/README.md] [info] П1. ЦПТ. Дельта метод. Построение оценок и доверительных интервалов/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/practice.ipynb] [info] П1. ЦПТ. Дельта метод. Построение оценок и доверительных интервалов/practice.ipynb: совпадений OLD = 2, разрешённых фрагментов = 2
PASSED
tests/test_B01.py::test_inv_1b_allowlist[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/README.md] [info] П2. Тестирование новой страницы чекаута. AB тест на z тесте/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/practice.ipynb] [info] П2. Тестирование новой страницы чекаута. AB тест на z тесте/practice.ipynb: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/README.md] [info] П3. Тестирование в оффлайн/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/practice.ipynb] [info] П3. Тестирование в оффлайн/practice.ipynb: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] [info] П4. Последовательное тестирование/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/practice.ipynb] [info] П4. Последовательное тестирование/practice.ipynb: совпадений OLD = 2, разрешённых фрагментов = 2
PASSED

====================== 43 passed, 345 deselected in 0.68s ======================
```

### INV-2: ссылки разрешаются, формат D3, INV-2b
- Тест(ы): `tests/test_B01.py::test_inv_2_links_resolve`, `tests/test_B01.py::test_inv_2b_no_relative_cross_lesson`, `tests/test_B01.py::test_inv_2_d3_format_info`
- Статус: PASS
- Код теста:
```python
@pytest.mark.parametrize("path,kind", CORPUS_NO_PY, ids=CORPUS_NO_PY_IDS)
def test_inv_2_links_resolve(path, kind):
    """INV-2: GitHub-ссылки на Курс I ведут на существующие пути (tree — на папку);
    относительные ссылки разрешаются от папки файла."""
    problems = []
    gh_c1 = 0
    for t in _links_of(path, kind):
        cls, payload = _classify(t, path)
        if cls == "gh":
            typ, p = payload
            if (ROOT / p).exists() is False:
                problems.append(f"GitHub-ссылка на несуществующий путь: {p!r} (тип {typ})")
            if p.startswith("1. Дизайн и анализ экспериментов/"):
                gh_c1 += 1
                if typ == "tree" and not (ROOT / p).is_dir():
                    problems.append(f"tree-ссылка не на папку: {p!r}")
        elif cls == "rel":
            target = (path.parent / payload).resolve()
            if not target.exists():
                problems.append(f"относительная ссылка не существует: {payload!r}")
    print(f"[info] {path.relative_to(C1)}: GitHub-ссылок на пути Курса I = {gh_c1}")
    assert not problems, "\n".join(problems)
```
```python
@pytest.mark.parametrize("path,kind", CORPUS_NO_PY, ids=CORPUS_NO_PY_IDS)
def test_inv_2b_no_relative_cross_lesson(path, kind):
    """INV-2b: относительные ссылки из занятия не выходят за его папку."""
    lesson = lesson_of(path)
    if lesson is None:
        pytest.skip("файл вне папки занятия")
    problems = []
    for t in _links_of(path, kind):
        cls, payload = _classify(t, path)
        if cls != "rel":
            continue
        target = (path.parent / payload).resolve()
        if not target.is_relative_to(lesson.resolve()):
            problems.append(f"относительная ссылка уходит из занятия: {payload!r} -> {target}")
    assert not problems, "\n".join(problems)
```
```python
def test_inv_2_d3_format_info():
    """INV-2 (D3, требуемый результат п.3): каждая ссылка на путь Курса I в markdown
    имеет вид GH tree-ссылки. Счётчик blob- и относительных ссылок на другие занятия
    печатается как информация."""
    bad = []
    counts = {"tree": 0, "blob": 0}
    for p, kind in CORPUS_NO_PY:
        for t in _links_of(p, kind):
            cls, payload = _classify(t, p)
            if cls != "gh":
                continue
            typ, path_ = payload
            if path_.startswith("1. Дизайн и анализ экспериментов/"):
                counts[typ] += 1
                if typ != "tree":
                    bad.append(f"{p.relative_to(C1)}: {t}")
    print(f"[info] GitHub-ссылки на Курс I по типу: {counts}")
    assert not bad, "ссылки на Курс I не в формате tree (D3):\n" + "\n".join(bad)
```
- Лог (группа прогона `pytest -v -s -k` по этому инварианту):
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
collecting ... collected 388 items / 301 deselected / 87 selected

tests/test_B01.py::test_inv_2_links_resolve[01. \u0421\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430 \u0432 Python. \u0411\u0443\u0442\u0441\u0442\u0440\u0430\u043f/README.md] [info] 01. Статистика в Python. Бутстрап/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[01. \u0421\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430 \u0432 Python. \u0411\u0443\u0442\u0441\u0442\u0440\u0430\u043f/lecture.ipynb] [info] 01. Статистика в Python. Бутстрап/lecture.ipynb: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[02. \u0412\u0432\u0435\u0434\u0435\u043d\u0438\u0435 \u0432 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437 \u0438 \u0434\u0438\u0437\u0430\u0439\u043d AB/README.md] [info] 02. Введение в тестирование гипотез и дизайн AB/README.md: GitHub-ссылок на пути Курса I = 2
PASSED
tests/test_B01.py::test_inv_2_links_resolve[02. \u0412\u0432\u0435\u0434\u0435\u043d\u0438\u0435 \u0432 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437 \u0438 \u0434\u0438\u0437\u0430\u0439\u043d AB/lecture.ipynb] [info] 02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb: GitHub-ссылок на пути Курса I = 3
PASSED
tests/test_B01.py::test_inv_2_links_resolve[03. \u041c\u0435\u0442\u0440\u0438\u043a\u0438 \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0435 \u043a \u0442\u0435\u0441\u0442\u0443/README.md] [info] 03. Метрики и доверие к тесту/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[03. \u041c\u0435\u0442\u0440\u0438\u043a\u0438 \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0435 \u043a \u0442\u0435\u0441\u0442\u0443/lecture.ipynb] [info] 03. Метрики и доверие к тесту/lecture.ipynb: GitHub-ссылок на пути Курса I = 16
PASSED
tests/test_B01.py::test_inv_2_links_resolve[04. \u041c\u043d\u043e\u0436\u0435\u0441\u0442\u0432\u0435\u043d\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437/README.md] [info] 04. Множественное тестирование гипотез/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[04. \u041c\u043d\u043e\u0436\u0435\u0441\u0442\u0432\u0435\u043d\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437/lecture.ipynb] [info] 04. Множественное тестирование гипотез/lecture.ipynb: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[05. \u041c\u0435\u0442\u043e\u0434\u044b \u0443\u0441\u043a\u043e\u0440\u0435\u043d\u0438\u044f AB \u0442\u0435\u0441\u0442\u043e\u0432/README.md] [info] 05. Методы ускорения AB тестов/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[05. \u041c\u0435\u0442\u043e\u0434\u044b \u0443\u0441\u043a\u043e\u0440\u0435\u043d\u0438\u044f AB \u0442\u0435\u0441\u0442\u043e\u0432/lecture.ipynb] [info] 05. Методы ускорения AB тестов/lecture.ipynb: GitHub-ссылок на пути Курса I = 6
PASSED
tests/test_B01.py::test_inv_2_links_resolve[06. \u041f\u043e\u0434\u0431\u043e\u0440 \u0443\u0440\u043e\u0432\u043d\u044f \u0437\u043d\u0430\u0447\u0438\u043c\u043e\u0441\u0442\u0438 \u0438 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u0432\u044b\u0431\u043e\u0440\u043a\u0438 \u0442\u0435\u0441\u0442\u0430/README.md] [info] 06. Подбор уровня значимости и размера выборки теста/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[06. \u041f\u043e\u0434\u0431\u043e\u0440 \u0443\u0440\u043e\u0432\u043d\u044f \u0437\u043d\u0430\u0447\u0438\u043c\u043e\u0441\u0442\u0438 \u0438 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u0432\u044b\u0431\u043e\u0440\u043a\u0438 \u0442\u0435\u0441\u0442\u0430/lecture.ipynb] [info] 06. Подбор уровня значимости и размера выборки теста/lecture.ipynb: GitHub-ссылок на пути Курса I = 1
PASSED
tests/test_B01.py::test_inv_2_links_resolve[07. \u041e\u043f\u0430\u0441\u043d\u043e\u0441\u0442\u044c \u043c\u0430\u043b\u043e\u0439 \u043c\u043e\u0449\u043d\u043e\u0441\u0442\u0438. \u041e\u0448\u0438\u0431\u043a\u0438 S \u0438 M \u0442\u0438\u043f\u043e\u0432/README.md] [info] 07. Опасность малой мощности. Ошибки S и M типов/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[07. \u041e\u043f\u0430\u0441\u043d\u043e\u0441\u0442\u044c \u043c\u0430\u043b\u043e\u0439 \u043c\u043e\u0449\u043d\u043e\u0441\u0442\u0438. \u041e\u0448\u0438\u0431\u043a\u0438 S \u0438 M \u0442\u0438\u043f\u043e\u0432/lecture.ipynb] [info] 07. Опасность малой мощности. Ошибки S и M типов/lecture.ipynb: GitHub-ссылок на пути Курса I = 4
PASSED
tests/test_B01.py::test_inv_2_links_resolve[08. \u0413\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] [info] 08. Графическое Тестирование/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[08. \u0413\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] [info] 08. Графическое Тестирование/lecture.ipynb: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[09. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] [info] 09. Последовательное тестирование/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[09. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] [info] 09. Последовательное тестирование/lecture.ipynb: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/README.md] [info] 10. Futility-анализ/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/lecture.ipynb] [info] 10. Futility-анализ/lecture.ipynb: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[11. Switchback \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] [info] 11. Switchback тестирование/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[11. Switchback \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] [info] 11. Switchback тестирование/lecture.ipynb: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[12. \u041a\u043b\u0430\u0441\u0442\u0435\u0440\u043d\u044b\u0435 AB \u0442\u0435\u0441\u0442\u044b/README.md] [info] 12. Кластерные AB тесты/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[12. \u041a\u043b\u0430\u0441\u0442\u0435\u0440\u043d\u044b\u0435 AB \u0442\u0435\u0441\u0442\u044b/lecture.ipynb] [info] 12. Кластерные AB тесты/lecture.ipynb: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[13. \u0411\u0430\u0439\u0435\u0441\u043e\u0432\u0441\u043a\u0438\u0435 AB \u0442\u0435\u0441\u0442\u044b/README.md] [info] 13. Байесовские AB тесты/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[13. \u0411\u0430\u0439\u0435\u0441\u043e\u0432\u0441\u043a\u0438\u0435 AB \u0442\u0435\u0441\u0442\u044b/lecture.ipynb] [info] 13. Байесовские AB тесты/lecture.ipynb: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[14. \u041c\u043d\u043e\u0433\u043e\u0440\u0443\u043a\u0438\u0435 \u0431\u0430\u043d\u0434\u0438\u0442\u044b (MAB)/README.md] [info] 14. Многорукие бандиты (MAB)/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[14. \u041c\u043d\u043e\u0433\u043e\u0440\u0443\u043a\u0438\u0435 \u0431\u0430\u043d\u0434\u0438\u0442\u044b (MAB)/lecture.ipynb] [info] 14. Многорукие бандиты (MAB)/lecture.ipynb: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[15. Interleaving \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] [info] 15. Interleaving тестирование/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[15. Interleaving \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] [info] 15. Interleaving тестирование/lecture.ipynb: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[16. \u041c\u0435\u0442\u0430-\u0430\u043d\u0430\u043b\u0438\u0437 AB \u0442\u0435\u0441\u0442\u043e\u0432/README.md] [info] 16. Мета-анализ AB тестов/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[16. \u041c\u0435\u0442\u0430-\u0430\u043d\u0430\u043b\u0438\u0437 AB \u0442\u0435\u0441\u0442\u043e\u0432/lecture.ipynb] [info] 16. Мета-анализ AB тестов/lecture.ipynb: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[17. AB \u0442\u0435\u0441\u0442\u044b \u0432 \u043a\u043e\u043c\u043f\u0430\u043d\u0438\u044f\u0445/README.md] [info] 17. AB тесты в компаниях/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[17. AB \u0442\u0435\u0441\u0442\u044b \u0432 \u043a\u043e\u043c\u043f\u0430\u043d\u0438\u044f\u0445/lecture.ipynb] [info] 17. AB тесты в компаниях/lecture.ipynb: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[README.md] [info] README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/README.md] [info] П1. ЦПТ. Дельта метод. Построение оценок и доверительных интервалов/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/practice.ipynb] [info] П1. ЦПТ. Дельта метод. Построение оценок и доверительных интервалов/practice.ipynb: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/README.md] [info] П2. Тестирование новой страницы чекаута. AB тест на z тесте/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/practice.ipynb] [info] П2. Тестирование новой страницы чекаута. AB тест на z тесте/practice.ipynb: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/README.md] [info] П3. Тестирование в оффлайн/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/practice.ipynb] [info] П3. Тестирование в оффлайн/practice.ipynb: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] [info] П4. Последовательное тестирование/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/practice.ipynb] [info] П4. Последовательное тестирование/practice.ipynb: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[01. \u0421\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430 \u0432 Python. \u0411\u0443\u0442\u0441\u0442\u0440\u0430\u043f/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[01. \u0421\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430 \u0432 Python. \u0411\u0443\u0442\u0441\u0442\u0440\u0430\u043f/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[02. \u0412\u0432\u0435\u0434\u0435\u043d\u0438\u0435 \u0432 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437 \u0438 \u0434\u0438\u0437\u0430\u0439\u043d AB/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[02. \u0412\u0432\u0435\u0434\u0435\u043d\u0438\u0435 \u0432 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437 \u0438 \u0434\u0438\u0437\u0430\u0439\u043d AB/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[03. \u041c\u0435\u0442\u0440\u0438\u043a\u0438 \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0435 \u043a \u0442\u0435\u0441\u0442\u0443/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[03. \u041c\u0435\u0442\u0440\u0438\u043a\u0438 \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0435 \u043a \u0442\u0435\u0441\u0442\u0443/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[04. \u041c\u043d\u043e\u0436\u0435\u0441\u0442\u0432\u0435\u043d\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[04. \u041c\u043d\u043e\u0436\u0435\u0441\u0442\u0432\u0435\u043d\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[05. \u041c\u0435\u0442\u043e\u0434\u044b \u0443\u0441\u043a\u043e\u0440\u0435\u043d\u0438\u044f AB \u0442\u0435\u0441\u0442\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[05. \u041c\u0435\u0442\u043e\u0434\u044b \u0443\u0441\u043a\u043e\u0440\u0435\u043d\u0438\u044f AB \u0442\u0435\u0441\u0442\u043e\u0432/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[06. \u041f\u043e\u0434\u0431\u043e\u0440 \u0443\u0440\u043e\u0432\u043d\u044f \u0437\u043d\u0430\u0447\u0438\u043c\u043e\u0441\u0442\u0438 \u0438 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u0432\u044b\u0431\u043e\u0440\u043a\u0438 \u0442\u0435\u0441\u0442\u0430/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[06. \u041f\u043e\u0434\u0431\u043e\u0440 \u0443\u0440\u043e\u0432\u043d\u044f \u0437\u043d\u0430\u0447\u0438\u043c\u043e\u0441\u0442\u0438 \u0438 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u0432\u044b\u0431\u043e\u0440\u043a\u0438 \u0442\u0435\u0441\u0442\u0430/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[07. \u041e\u043f\u0430\u0441\u043d\u043e\u0441\u0442\u044c \u043c\u0430\u043b\u043e\u0439 \u043c\u043e\u0449\u043d\u043e\u0441\u0442\u0438. \u041e\u0448\u0438\u0431\u043a\u0438 S \u0438 M \u0442\u0438\u043f\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[07. \u041e\u043f\u0430\u0441\u043d\u043e\u0441\u0442\u044c \u043c\u0430\u043b\u043e\u0439 \u043c\u043e\u0449\u043d\u043e\u0441\u0442\u0438. \u041e\u0448\u0438\u0431\u043a\u0438 S \u0438 M \u0442\u0438\u043f\u043e\u0432/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[08. \u0413\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[08. \u0413\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[09. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[09. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[11. Switchback \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[11. Switchback \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[12. \u041a\u043b\u0430\u0441\u0442\u0435\u0440\u043d\u044b\u0435 AB \u0442\u0435\u0441\u0442\u044b/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[12. \u041a\u043b\u0430\u0441\u0442\u0435\u0440\u043d\u044b\u0435 AB \u0442\u0435\u0441\u0442\u044b/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[13. \u0411\u0430\u0439\u0435\u0441\u043e\u0432\u0441\u043a\u0438\u0435 AB \u0442\u0435\u0441\u0442\u044b/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[13. \u0411\u0430\u0439\u0435\u0441\u043e\u0432\u0441\u043a\u0438\u0435 AB \u0442\u0435\u0441\u0442\u044b/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[14. \u041c\u043d\u043e\u0433\u043e\u0440\u0443\u043a\u0438\u0435 \u0431\u0430\u043d\u0434\u0438\u0442\u044b (MAB)/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[14. \u041c\u043d\u043e\u0433\u043e\u0440\u0443\u043a\u0438\u0435 \u0431\u0430\u043d\u0434\u0438\u0442\u044b (MAB)/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[15. Interleaving \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[15. Interleaving \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[16. \u041c\u0435\u0442\u0430-\u0430\u043d\u0430\u043b\u0438\u0437 AB \u0442\u0435\u0441\u0442\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[16. \u041c\u0435\u0442\u0430-\u0430\u043d\u0430\u043b\u0438\u0437 AB \u0442\u0435\u0441\u0442\u043e\u0432/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[17. AB \u0442\u0435\u0441\u0442\u044b \u0432 \u043a\u043e\u043c\u043f\u0430\u043d\u0438\u044f\u0445/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[17. AB \u0442\u0435\u0441\u0442\u044b \u0432 \u043a\u043e\u043c\u043f\u0430\u043d\u0438\u044f\u0445/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[README.md] SKIPPED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/practice.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/practice.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/practice.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/practice.ipynb] PASSED
tests/test_B01.py::test_inv_2_d3_format_info [info] GitHub-ссылки на Курс I по типу: {'tree': 32, 'blob': 0}
PASSED

================ 86 passed, 1 skipped, 301 deselected in 0.95s =================
```

### INV-3: пути к данным (семинары и read_csv)
- Тест(ы): `tests/test_B01.py::test_inv_3a_repo_path_set`, `tests/test_B01.py::test_inv_3a_seminar_data_paths`, `tests/test_B01.py::test_inv_3b_relative_reads`
- Статус: PASS
- Код теста:
```python
def test_inv_3a_repo_path_set():
    """INV-3a: REPO_PATH есть в семинарах П2, П3, П4 (и только в тех, что перечислены)."""
    with_repo = set()
    for d in SEMINARS:
        _, repo, _ = _parse_seminar_paths(d / "practice.ipynb")
        if repo is not None:
            with_repo.add(_prefix(d))
    print(f"[info] семинары с REPO_PATH: {sorted(with_repo)}")
    assert {"П2", "П3", "П4"} <= with_repo, f"REPO_PATH найден в {sorted(with_repo)}"
```
```python
@pytest.mark.parametrize("lesson", SEMINARS, ids=SEMINAR_IDS)
def test_inv_3a_seminar_data_paths(lesson):
    """INV-3a: LOCAL_PATH и REPO_PATH существуют и указывают на один файл;
    raw-URL и quote(REPO_PATH) стоят в той же ячейке."""
    nb = lesson / "practice.ipynb"
    local, repo, cells = _parse_seminar_paths(nb)
    if repo is None and local is None:
        pytest.skip("семинар без путей к данным (не входит в INV-3a)")
    assert (repo is None) == (local is None), f"LOCAL_PATH={local!r}, REPO_PATH={repo!r}"
    assert (lesson / local).is_file(), f"нет файла {local!r} относительно папки семинара"
    first = (lesson / local).read_text(encoding="utf-8").splitlines()
    assert first and first[0].strip(), "первая строка файла пуста"
    assert (ROOT / repo).is_file(), f"REPO_PATH не существует: {repo!r}"
    assert (ROOT / repo).resolve() == (lesson / local).resolve(), (
        f"REPO_PATH {repo!r} и LOCAL_PATH {local!r} указывают на разные файлы"
    )
    cell = cells["REPO_PATH"]
    raw = "https://raw.githubusercontent.com/Alberelloo/Hypothesis-Testing-Course/main/"
    assert raw in cell, "в ячейке REPO_PATH нет базового raw-URL"
    assert "quote(REPO_PATH)" in cell, "в ячейке REPO_PATH нет выражения quote(REPO_PATH)"
```
```python
@pytest.mark.parametrize("path", NB_FILES, ids=NB_IDS)
def test_inv_3b_relative_reads(path):
    """INV-3b: read_csv/readfile с относительным путём указывают на существующий файл."""
    code = nb_code_text(path)
    dm = re.search(r"^\s*DATA\s*=\s*['\"]([^'\"]+)['\"]", code, re.M)
    pat = re.compile(r"(?:read_csv|readfile)\(\s*(?:(DATA)\s*\+\s*)?['\"]([^'\"{}]+)['\"]")
    matches = list(pat.finditer(code))
    lesson = lesson_of(path)
    problems = []
    for m in matches:
        g2 = m.group(2)
        if g2.startswith("http"):
            continue
        if m.group(1):
            if not dm:
                problems.append(f"DATA не задан, а {m.group(0)!r}")
                continue
            rel = dm.group(1) + g2
        else:
            rel = g2
        target = lesson / rel
        if not target.is_file():
            problems.append(f"нет файла {rel!r} относительно {lesson.name}")
    print(f"[info] {path.relative_to(C1)}: относительных read_csv/readfile = "
          f"{sum(1 for m in matches if not m.group(2).startswith('http'))}")
    assert not problems, "\n".join(problems)
```
- Лог (группа прогона `pytest -v -s -k` по этому инварианту):
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
collecting ... collected 388 items / 362 deselected / 26 selected

tests/test_B01.py::test_inv_3a_repo_path_set [info] семинары с REPO_PATH: ['П2', 'П3', 'П4']
PASSED
tests/test_B01.py::test_inv_3a_seminar_data_paths[\u041f1] SKIPPED (...)
tests/test_B01.py::test_inv_3a_seminar_data_paths[\u041f2] PASSED
tests/test_B01.py::test_inv_3a_seminar_data_paths[\u041f3] PASSED
tests/test_B01.py::test_inv_3a_seminar_data_paths[\u041f4] PASSED
tests/test_B01.py::test_inv_3b_relative_reads[01. \u0421\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430 \u0432 Python. \u0411\u0443\u0442\u0441\u0442\u0440\u0430\u043f/lecture.ipynb] [info] 01. Статистика в Python. Бутстрап/lecture.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[02. \u0412\u0432\u0435\u0434\u0435\u043d\u0438\u0435 \u0432 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437 \u0438 \u0434\u0438\u0437\u0430\u0439\u043d AB/lecture.ipynb] [info] 02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[03. \u041c\u0435\u0442\u0440\u0438\u043a\u0438 \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0435 \u043a \u0442\u0435\u0441\u0442\u0443/lecture.ipynb] [info] 03. Метрики и доверие к тесту/lecture.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[04. \u041c\u043d\u043e\u0436\u0435\u0441\u0442\u0432\u0435\u043d\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437/lecture.ipynb] [info] 04. Множественное тестирование гипотез/lecture.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[05. \u041c\u0435\u0442\u043e\u0434\u044b \u0443\u0441\u043a\u043e\u0440\u0435\u043d\u0438\u044f AB \u0442\u0435\u0441\u0442\u043e\u0432/lecture.ipynb] [info] 05. Методы ускорения AB тестов/lecture.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[06. \u041f\u043e\u0434\u0431\u043e\u0440 \u0443\u0440\u043e\u0432\u043d\u044f \u0437\u043d\u0430\u0447\u0438\u043c\u043e\u0441\u0442\u0438 \u0438 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u0432\u044b\u0431\u043e\u0440\u043a\u0438 \u0442\u0435\u0441\u0442\u0430/lecture.ipynb] [info] 06. Подбор уровня значимости и размера выборки теста/lecture.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[07. \u041e\u043f\u0430\u0441\u043d\u043e\u0441\u0442\u044c \u043c\u0430\u043b\u043e\u0439 \u043c\u043e\u0449\u043d\u043e\u0441\u0442\u0438. \u041e\u0448\u0438\u0431\u043a\u0438 S \u0438 M \u0442\u0438\u043f\u043e\u0432/lecture.ipynb] [info] 07. Опасность малой мощности. Ошибки S и M типов/lecture.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[08. \u0413\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] [info] 08. Графическое Тестирование/lecture.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[09. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] [info] 09. Последовательное тестирование/lecture.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/lecture.ipynb] [info] 10. Futility-анализ/lecture.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[11. Switchback \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] [info] 11. Switchback тестирование/lecture.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[12. \u041a\u043b\u0430\u0441\u0442\u0435\u0440\u043d\u044b\u0435 AB \u0442\u0435\u0441\u0442\u044b/lecture.ipynb] [info] 12. Кластерные AB тесты/lecture.ipynb: относительных read_csv/readfile = 1
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[13. \u0411\u0430\u0439\u0435\u0441\u043e\u0432\u0441\u043a\u0438\u0435 AB \u0442\u0435\u0441\u0442\u044b/lecture.ipynb] [info] 13. Байесовские AB тесты/lecture.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[14. \u041c\u043d\u043e\u0433\u043e\u0440\u0443\u043a\u0438\u0435 \u0431\u0430\u043d\u0434\u0438\u0442\u044b (MAB)/lecture.ipynb] [info] 14. Многорукие бандиты (MAB)/lecture.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[15. Interleaving \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] [info] 15. Interleaving тестирование/lecture.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[16. \u041c\u0435\u0442\u0430-\u0430\u043d\u0430\u043b\u0438\u0437 AB \u0442\u0435\u0441\u0442\u043e\u0432/lecture.ipynb] [info] 16. Мета-анализ AB тестов/lecture.ipynb: относительных read_csv/readfile = 2
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[17. AB \u0442\u0435\u0441\u0442\u044b \u0432 \u043a\u043e\u043c\u043f\u0430\u043d\u0438\u044f\u0445/lecture.ipynb] [info] 17. AB тесты в компаниях/lecture.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/practice.ipynb] [info] П1. ЦПТ. Дельта метод. Построение оценок и доверительных интервалов/practice.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/practice.ipynb] [info] П2. Тестирование новой страницы чекаута. AB тест на z тесте/practice.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/practice.ipynb] [info] П3. Тестирование в оффлайн/practice.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/practice.ipynb] [info] П4. Последовательное тестирование/practice.ipynb: относительных read_csv/readfile = 0
PASSED

================ 25 passed, 1 skipped, 362 deselected in 0.69s =================
```

### INV-4: шапка ноутбука = номер папки (покрыт META-4)
- Тест(ы): `tests/test_meta_structure.py::test_meta_4_notebook_header`
- Статус: PASS
- Код теста:
```python
@pytest.mark.parametrize("lesson", LESSONS, ids=LESSON_IDS)
def test_meta_4_notebook_header(lesson):
    """META-4: ноутбук парсится json, nbformat == 4, cells не пуст, cells[0] — markdown,
    первая строка cells[0] — `# {prefix}. <название>`."""
    p = _prefix(lesson)
    nb_path = lesson / ("practice.ipynb" if p.startswith("П") else "lecture.ipynb")
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    assert nb.get("nbformat") == 4, f"nbformat={nb.get('nbformat')}"
    assert nb["cells"], "cells пуст"
    first = nb["cells"][0]
    assert first["cell_type"] == "markdown", f"cells[0]={first['cell_type']}"
    first_line = _cell_text(first).splitlines()[0] if _cell_text(first) else ""
    assert re.match(rf"^# {re.escape(p)}\. \S", first_line), (
        f"первая строка cells[0]: {first_line!r}"
    )
```
- Лог (группа прогона `pytest -v -s -k` по этому инварианту):
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
collecting ... collected 86 items / 65 deselected / 21 selected

tests/test_meta_structure.py::test_meta_4_notebook_header[01] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[02] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[03] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[04] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[05] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[06] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[07] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[08] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[09] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[10] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[11] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[12] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[13] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[14] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[15] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[16] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[17] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[\u041f1] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[\u041f2] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[\u041f3] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[\u041f4] PASSED

====================== 21 passed, 65 deselected in 0.22s =======================
```

### INV-5: текстовые ссылки на занятия (Курс I, семинары, Курс II)
- Тест(ы): `tests/test_B01.py::test_inv_5_course1_refs`, `tests/test_B01.py::test_inv_5_seminar_refs`, `tests/test_B01.py::test_inv_5_course2_refs`, `tests/test_B01.py::test_inv_5_course2_refs_count_info`
- Статус: PASS
- Код теста:
```python
@pytest.mark.parametrize("path,kind", CORPUS, ids=CORPUS_IDS)
def test_inv_5_course1_refs(path, kind):
    """INV-5 (Курс I): «лекция/занятие/практика/семинар NN|ПN» указывает на существующее
    занятие Курса I; ссылки внутри окна «Курс II (» — на Курс II."""
    text = md_corpus_text(path, kind)
    problems = []
    n = 0
    for m in REF.finditer(text):
        window = text[max(0, m.start() - 20):m.start()]
        if COURSE2_PRE.search(window):
            nums = [g for g in (m.group(2), m.group(3)) if g]
            for g in nums:
                if g not in C2_PREFIXES:
                    problems.append(f"ссылка на Курс II {g!r} нет в C2: {m.group(0)!r}")
            continue
        n += 1
        for g in (m.group(2), m.group(3)):
            if g and g not in C1_PREFIXES:
                problems.append(f"ссылка на несуществующее занятие {g!r}:\n{_fmt([m], text)}")
    print(f"[info] {path.relative_to(C1)}: ссылок «занятие NN» на Курс I = {n}")
    assert not problems, "\n".join(problems)
```
```python
@pytest.mark.parametrize("path,kind", CORPUS, ids=CORPUS_IDS)
def test_inv_5_seminar_refs(path, kind):
    """INV-5 (семинары): каждое «ПN» (не после «Курс II») — существующий семинар Курса I."""
    text = md_corpus_text(path, kind)
    pat = re.compile(r"(?<![\w.])П(\d+)(?!\w)")
    problems = []
    for m in pat.finditer(text):
        window = text[max(0, m.start() - 20):m.start()]
        if COURSE2_PRE.search(window):
            continue
        if "П" + m.group(1) not in C1_PREFIXES:
            problems.append(f"несуществующий семинар {m.group(0)!r}:\n{_fmt([m], text)}")
    assert not problems, "\n".join(problems)
```
```python
@pytest.mark.parametrize("path,kind", CORPUS, ids=CORPUS_IDS)
def test_inv_5_course2_refs(path, kind):
    """INV-5 (Курс II, D4): «Курс II … занятие NN» — NN существует в C2."""
    text = md_corpus_text(path, kind)
    problems = []
    hits = 0
    for m in COURSE2_REF.finditer(text):
        tail = text[m.end():m.end() + 40]
        nm = COURSE2_NUM.search(tail)
        if not nm:
            continue
        hits += 1
        for g in (nm.group(1), nm.group(2)):
            if g and g not in C2_PREFIXES:
                problems.append(f"Курс II, занятие {g} нет в C2: {m.group(0)!r}{tail[:nm.end()]!r}")
    if hits:
        print(f"[info] {path.relative_to(C1)}: мест «Курс II … занятие NN» = {hits}")
    assert not problems, "\n".join(problems)
```
```python
def test_inv_5_course2_refs_count_info():
    """INV-5 (информация): число мест «Курс II … занятие NN» по всему корпусу (ожидание 5)."""
    total = 0
    where = []
    for p, kind in CORPUS:
        text = md_corpus_text(p, kind)
        for m in COURSE2_REF.finditer(text):
            if COURSE2_NUM.search(text[m.end():m.end() + 40]):
                total += 1
                where.append(str(p.relative_to(C1)))
    print(f"[info] мест Курс II с номером занятия: {total} (ожидание 5): {where}")
```
- Лог (группа прогона `pytest -v -s -k` по этому инварианту):
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
collecting ... collected 388 items / 246 deselected / 142 selected

tests/test_B01.py::test_inv_5_course1_refs[01. \u0421\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430 \u0432 Python. \u0411\u0443\u0442\u0441\u0442\u0440\u0430\u043f/README.md] [info] 01. Статистика в Python. Бутстрап/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[01. \u0421\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430 \u0432 Python. \u0411\u0443\u0442\u0441\u0442\u0440\u0430\u043f/lecture.ipynb] [info] 01. Статистика в Python. Бутстрап/lecture.ipynb: ссылок «занятие NN» на Курс I = 1
PASSED
tests/test_B01.py::test_inv_5_course1_refs[02. \u0412\u0432\u0435\u0434\u0435\u043d\u0438\u0435 \u0432 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437 \u0438 \u0434\u0438\u0437\u0430\u0439\u043d AB/README.md] [info] 02. Введение в тестирование гипотез и дизайн AB/README.md: ссылок «занятие NN» на Курс I = 3
PASSED
tests/test_B01.py::test_inv_5_course1_refs[02. \u0412\u0432\u0435\u0434\u0435\u043d\u0438\u0435 \u0432 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437 \u0438 \u0434\u0438\u0437\u0430\u0439\u043d AB/lecture.ipynb] [info] 02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb: ссылок «занятие NN» на Курс I = 9
PASSED
tests/test_B01.py::test_inv_5_course1_refs[03. \u041c\u0435\u0442\u0440\u0438\u043a\u0438 \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0435 \u043a \u0442\u0435\u0441\u0442\u0443/README.md] [info] 03. Метрики и доверие к тесту/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[03. \u041c\u0435\u0442\u0440\u0438\u043a\u0438 \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0435 \u043a \u0442\u0435\u0441\u0442\u0443/lecture.ipynb] [info] 03. Метрики и доверие к тесту/lecture.ipynb: ссылок «занятие NN» на Курс I = 4
PASSED
tests/test_B01.py::test_inv_5_course1_refs[04. \u041c\u043d\u043e\u0436\u0435\u0441\u0442\u0432\u0435\u043d\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437/README.md] [info] 04. Множественное тестирование гипотез/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[04. \u041c\u043d\u043e\u0436\u0435\u0441\u0442\u0432\u0435\u043d\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437/lecture.ipynb] [info] 04. Множественное тестирование гипотез/lecture.ipynb: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[05. \u041c\u0435\u0442\u043e\u0434\u044b \u0443\u0441\u043a\u043e\u0440\u0435\u043d\u0438\u044f AB \u0442\u0435\u0441\u0442\u043e\u0432/README.md] [info] 05. Методы ускорения AB тестов/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[05. \u041c\u0435\u0442\u043e\u0434\u044b \u0443\u0441\u043a\u043e\u0440\u0435\u043d\u0438\u044f AB \u0442\u0435\u0441\u0442\u043e\u0432/lecture.ipynb] [info] 05. Методы ускорения AB тестов/lecture.ipynb: ссылок «занятие NN» на Курс I = 5
PASSED
tests/test_B01.py::test_inv_5_course1_refs[06. \u041f\u043e\u0434\u0431\u043e\u0440 \u0443\u0440\u043e\u0432\u043d\u044f \u0437\u043d\u0430\u0447\u0438\u043c\u043e\u0441\u0442\u0438 \u0438 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u0432\u044b\u0431\u043e\u0440\u043a\u0438 \u0442\u0435\u0441\u0442\u0430/README.md] [info] 06. Подбор уровня значимости и размера выборки теста/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[06. \u041f\u043e\u0434\u0431\u043e\u0440 \u0443\u0440\u043e\u0432\u043d\u044f \u0437\u043d\u0430\u0447\u0438\u043c\u043e\u0441\u0442\u0438 \u0438 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u0432\u044b\u0431\u043e\u0440\u043a\u0438 \u0442\u0435\u0441\u0442\u0430/lecture.ipynb] [info] 06. Подбор уровня значимости и размера выборки теста/lecture.ipynb: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[07. \u041e\u043f\u0430\u0441\u043d\u043e\u0441\u0442\u044c \u043c\u0430\u043b\u043e\u0439 \u043c\u043e\u0449\u043d\u043e\u0441\u0442\u0438. \u041e\u0448\u0438\u0431\u043a\u0438 S \u0438 M \u0442\u0438\u043f\u043e\u0432/README.md] [info] 07. Опасность малой мощности. Ошибки S и M типов/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[07. \u041e\u043f\u0430\u0441\u043d\u043e\u0441\u0442\u044c \u043c\u0430\u043b\u043e\u0439 \u043c\u043e\u0449\u043d\u043e\u0441\u0442\u0438. \u041e\u0448\u0438\u0431\u043a\u0438 S \u0438 M \u0442\u0438\u043f\u043e\u0432/lecture.ipynb] [info] 07. Опасность малой мощности. Ошибки S и M типов/lecture.ipynb: ссылок «занятие NN» на Курс I = 4
PASSED
tests/test_B01.py::test_inv_5_course1_refs[08. \u0413\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] [info] 08. Графическое Тестирование/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[08. \u0413\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] [info] 08. Графическое Тестирование/lecture.ipynb: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[09. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] [info] 09. Последовательное тестирование/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[09. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] [info] 09. Последовательное тестирование/lecture.ipynb: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/README.md] [info] 10. Futility-анализ/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/assets/make_figures.py] [info] 10. Futility-анализ/assets/make_figures.py: ссылок «занятие NN» на Курс I = 1
PASSED
tests/test_B01.py::test_inv_5_course1_refs[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/lecture.ipynb] [info] 10. Futility-анализ/lecture.ipynb: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[11. Switchback \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] [info] 11. Switchback тестирование/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[11. Switchback \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] [info] 11. Switchback тестирование/lecture.ipynb: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[12. \u041a\u043b\u0430\u0441\u0442\u0435\u0440\u043d\u044b\u0435 AB \u0442\u0435\u0441\u0442\u044b/README.md] [info] 12. Кластерные AB тесты/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[12. \u041a\u043b\u0430\u0441\u0442\u0435\u0440\u043d\u044b\u0435 AB \u0442\u0435\u0441\u0442\u044b/lecture.ipynb] [info] 12. Кластерные AB тесты/lecture.ipynb: ссылок «занятие NN» на Курс I = 6
PASSED
tests/test_B01.py::test_inv_5_course1_refs[13. \u0411\u0430\u0439\u0435\u0441\u043e\u0432\u0441\u043a\u0438\u0435 AB \u0442\u0435\u0441\u0442\u044b/README.md] [info] 13. Байесовские AB тесты/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[13. \u0411\u0430\u0439\u0435\u0441\u043e\u0432\u0441\u043a\u0438\u0435 AB \u0442\u0435\u0441\u0442\u044b/lecture.ipynb] [info] 13. Байесовские AB тесты/lecture.ipynb: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[14. \u041c\u043d\u043e\u0433\u043e\u0440\u0443\u043a\u0438\u0435 \u0431\u0430\u043d\u0434\u0438\u0442\u044b (MAB)/README.md] [info] 14. Многорукие бандиты (MAB)/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[14. \u041c\u043d\u043e\u0433\u043e\u0440\u0443\u043a\u0438\u0435 \u0431\u0430\u043d\u0434\u0438\u0442\u044b (MAB)/lecture.ipynb] [info] 14. Многорукие бандиты (MAB)/lecture.ipynb: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[15. Interleaving \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] [info] 15. Interleaving тестирование/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[15. Interleaving \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] [info] 15. Interleaving тестирование/lecture.ipynb: ссылок «занятие NN» на Курс I = 6
PASSED
tests/test_B01.py::test_inv_5_course1_refs[16. \u041c\u0435\u0442\u0430-\u0430\u043d\u0430\u043b\u0438\u0437 AB \u0442\u0435\u0441\u0442\u043e\u0432/README.md] [info] 16. Мета-анализ AB тестов/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[16. \u041c\u0435\u0442\u0430-\u0430\u043d\u0430\u043b\u0438\u0437 AB \u0442\u0435\u0441\u0442\u043e\u0432/lecture.ipynb] [info] 16. Мета-анализ AB тестов/lecture.ipynb: ссылок «занятие NN» на Курс I = 1
PASSED
tests/test_B01.py::test_inv_5_course1_refs[17. AB \u0442\u0435\u0441\u0442\u044b \u0432 \u043a\u043e\u043c\u043f\u0430\u043d\u0438\u044f\u0445/README.md] [info] 17. AB тесты в компаниях/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[17. AB \u0442\u0435\u0441\u0442\u044b \u0432 \u043a\u043e\u043c\u043f\u0430\u043d\u0438\u044f\u0445/lecture.ipynb] [info] 17. AB тесты в компаниях/lecture.ipynb: ссылок «занятие NN» на Курс I = 1
PASSED
tests/test_B01.py::test_inv_5_course1_refs[README.md] [info] README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/README.md] [info] П1. ЦПТ. Дельта метод. Построение оценок и доверительных интервалов/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/practice.ipynb] [info] П1. ЦПТ. Дельта метод. Построение оценок и доверительных интервалов/practice.ipynb: ссылок «занятие NN» на Курс I = 4
PASSED
tests/test_B01.py::test_inv_5_course1_refs[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/README.md] [info] П2. Тестирование новой страницы чекаута. AB тест на z тесте/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/data/generate_data.py] [info] П2. Тестирование новой страницы чекаута. AB тест на z тесте/data/generate_data.py: ссылок «занятие NN» на Курс I = 1
PASSED
tests/test_B01.py::test_inv_5_course1_refs[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/practice.ipynb] [info] П2. Тестирование новой страницы чекаута. AB тест на z тесте/practice.ipynb: ссылок «занятие NN» на Курс I = 3
PASSED
tests/test_B01.py::test_inv_5_course1_refs[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/README.md] [info] П3. Тестирование в оффлайн/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/data/generate_pilots.py] [info] П3. Тестирование в оффлайн/data/generate_pilots.py: ссылок «занятие NN» на Курс I = 1
PASSED
tests/test_B01.py::test_inv_5_course1_refs[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/practice.ipynb] [info] П3. Тестирование в оффлайн/practice.ipynb: ссылок «занятие NN» на Курс I = 7
PASSED
tests/test_B01.py::test_inv_5_course1_refs[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] [info] П4. Последовательное тестирование/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/data/generate_data.py] [info] П4. Последовательное тестирование/data/generate_data.py: ссылок «занятие NN» на Курс I = 1
PASSED
tests/test_B01.py::test_inv_5_course1_refs[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/practice.ipynb] [info] П4. Последовательное тестирование/practice.ipynb: ссылок «занятие NN» на Курс I = 4
PASSED
tests/test_B01.py::test_inv_5_seminar_refs[01. \u0421\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430 \u0432 Python. \u0411\u0443\u0442\u0441\u0442\u0440\u0430\u043f/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[01. \u0421\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430 \u0432 Python. \u0411\u0443\u0442\u0441\u0442\u0440\u0430\u043f/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[02. \u0412\u0432\u0435\u0434\u0435\u043d\u0438\u0435 \u0432 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437 \u0438 \u0434\u0438\u0437\u0430\u0439\u043d AB/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[02. \u0412\u0432\u0435\u0434\u0435\u043d\u0438\u0435 \u0432 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437 \u0438 \u0434\u0438\u0437\u0430\u0439\u043d AB/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[03. \u041c\u0435\u0442\u0440\u0438\u043a\u0438 \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0435 \u043a \u0442\u0435\u0441\u0442\u0443/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[03. \u041c\u0435\u0442\u0440\u0438\u043a\u0438 \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0435 \u043a \u0442\u0435\u0441\u0442\u0443/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[04. \u041c\u043d\u043e\u0436\u0435\u0441\u0442\u0432\u0435\u043d\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[04. \u041c\u043d\u043e\u0436\u0435\u0441\u0442\u0432\u0435\u043d\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[05. \u041c\u0435\u0442\u043e\u0434\u044b \u0443\u0441\u043a\u043e\u0440\u0435\u043d\u0438\u044f AB \u0442\u0435\u0441\u0442\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[05. \u041c\u0435\u0442\u043e\u0434\u044b \u0443\u0441\u043a\u043e\u0440\u0435\u043d\u0438\u044f AB \u0442\u0435\u0441\u0442\u043e\u0432/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[06. \u041f\u043e\u0434\u0431\u043e\u0440 \u0443\u0440\u043e\u0432\u043d\u044f \u0437\u043d\u0430\u0447\u0438\u043c\u043e\u0441\u0442\u0438 \u0438 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u0432\u044b\u0431\u043e\u0440\u043a\u0438 \u0442\u0435\u0441\u0442\u0430/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[06. \u041f\u043e\u0434\u0431\u043e\u0440 \u0443\u0440\u043e\u0432\u043d\u044f \u0437\u043d\u0430\u0447\u0438\u043c\u043e\u0441\u0442\u0438 \u0438 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u0432\u044b\u0431\u043e\u0440\u043a\u0438 \u0442\u0435\u0441\u0442\u0430/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[07. \u041e\u043f\u0430\u0441\u043d\u043e\u0441\u0442\u044c \u043c\u0430\u043b\u043e\u0439 \u043c\u043e\u0449\u043d\u043e\u0441\u0442\u0438. \u041e\u0448\u0438\u0431\u043a\u0438 S \u0438 M \u0442\u0438\u043f\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[07. \u041e\u043f\u0430\u0441\u043d\u043e\u0441\u0442\u044c \u043c\u0430\u043b\u043e\u0439 \u043c\u043e\u0449\u043d\u043e\u0441\u0442\u0438. \u041e\u0448\u0438\u0431\u043a\u0438 S \u0438 M \u0442\u0438\u043f\u043e\u0432/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[08. \u0413\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[08. \u0413\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[09. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[09. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/assets/make_figures.py] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[11. Switchback \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[11. Switchback \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[12. \u041a\u043b\u0430\u0441\u0442\u0435\u0440\u043d\u044b\u0435 AB \u0442\u0435\u0441\u0442\u044b/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[12. \u041a\u043b\u0430\u0441\u0442\u0435\u0440\u043d\u044b\u0435 AB \u0442\u0435\u0441\u0442\u044b/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[13. \u0411\u0430\u0439\u0435\u0441\u043e\u0432\u0441\u043a\u0438\u0435 AB \u0442\u0435\u0441\u0442\u044b/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[13. \u0411\u0430\u0439\u0435\u0441\u043e\u0432\u0441\u043a\u0438\u0435 AB \u0442\u0435\u0441\u0442\u044b/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[14. \u041c\u043d\u043e\u0433\u043e\u0440\u0443\u043a\u0438\u0435 \u0431\u0430\u043d\u0434\u0438\u0442\u044b (MAB)/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[14. \u041c\u043d\u043e\u0433\u043e\u0440\u0443\u043a\u0438\u0435 \u0431\u0430\u043d\u0434\u0438\u0442\u044b (MAB)/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[15. Interleaving \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[15. Interleaving \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[16. \u041c\u0435\u0442\u0430-\u0430\u043d\u0430\u043b\u0438\u0437 AB \u0442\u0435\u0441\u0442\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[16. \u041c\u0435\u0442\u0430-\u0430\u043d\u0430\u043b\u0438\u0437 AB \u0442\u0435\u0441\u0442\u043e\u0432/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[17. AB \u0442\u0435\u0441\u0442\u044b \u0432 \u043a\u043e\u043c\u043f\u0430\u043d\u0438\u044f\u0445/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[17. AB \u0442\u0435\u0441\u0442\u044b \u0432 \u043a\u043e\u043c\u043f\u0430\u043d\u0438\u044f\u0445/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/practice.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/data/generate_data.py] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/practice.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/data/generate_pilots.py] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/practice.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/data/generate_data.py] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/practice.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[01. \u0421\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430 \u0432 Python. \u0411\u0443\u0442\u0441\u0442\u0440\u0430\u043f/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[01. \u0421\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430 \u0432 Python. \u0411\u0443\u0442\u0441\u0442\u0440\u0430\u043f/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[02. \u0412\u0432\u0435\u0434\u0435\u043d\u0438\u0435 \u0432 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437 \u0438 \u0434\u0438\u0437\u0430\u0439\u043d AB/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[02. \u0412\u0432\u0435\u0434\u0435\u043d\u0438\u0435 \u0432 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437 \u0438 \u0434\u0438\u0437\u0430\u0439\u043d AB/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[03. \u041c\u0435\u0442\u0440\u0438\u043a\u0438 \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0435 \u043a \u0442\u0435\u0441\u0442\u0443/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[03. \u041c\u0435\u0442\u0440\u0438\u043a\u0438 \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0435 \u043a \u0442\u0435\u0441\u0442\u0443/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[04. \u041c\u043d\u043e\u0436\u0435\u0441\u0442\u0432\u0435\u043d\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[04. \u041c\u043d\u043e\u0436\u0435\u0441\u0442\u0432\u0435\u043d\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[05. \u041c\u0435\u0442\u043e\u0434\u044b \u0443\u0441\u043a\u043e\u0440\u0435\u043d\u0438\u044f AB \u0442\u0435\u0441\u0442\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[05. \u041c\u0435\u0442\u043e\u0434\u044b \u0443\u0441\u043a\u043e\u0440\u0435\u043d\u0438\u044f AB \u0442\u0435\u0441\u0442\u043e\u0432/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[06. \u041f\u043e\u0434\u0431\u043e\u0440 \u0443\u0440\u043e\u0432\u043d\u044f \u0437\u043d\u0430\u0447\u0438\u043c\u043e\u0441\u0442\u0438 \u0438 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u0432\u044b\u0431\u043e\u0440\u043a\u0438 \u0442\u0435\u0441\u0442\u0430/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[06. \u041f\u043e\u0434\u0431\u043e\u0440 \u0443\u0440\u043e\u0432\u043d\u044f \u0437\u043d\u0430\u0447\u0438\u043c\u043e\u0441\u0442\u0438 \u0438 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u0432\u044b\u0431\u043e\u0440\u043a\u0438 \u0442\u0435\u0441\u0442\u0430/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[07. \u041e\u043f\u0430\u0441\u043d\u043e\u0441\u0442\u044c \u043c\u0430\u043b\u043e\u0439 \u043c\u043e\u0449\u043d\u043e\u0441\u0442\u0438. \u041e\u0448\u0438\u0431\u043a\u0438 S \u0438 M \u0442\u0438\u043f\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[07. \u041e\u043f\u0430\u0441\u043d\u043e\u0441\u0442\u044c \u043c\u0430\u043b\u043e\u0439 \u043c\u043e\u0449\u043d\u043e\u0441\u0442\u0438. \u041e\u0448\u0438\u0431\u043a\u0438 S \u0438 M \u0442\u0438\u043f\u043e\u0432/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[08. \u0413\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[08. \u0413\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[09. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[09. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/assets/make_figures.py] PASSED
tests/test_B01.py::test_inv_5_course2_refs[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[11. Switchback \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[11. Switchback \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[12. \u041a\u043b\u0430\u0441\u0442\u0435\u0440\u043d\u044b\u0435 AB \u0442\u0435\u0441\u0442\u044b/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[12. \u041a\u043b\u0430\u0441\u0442\u0435\u0440\u043d\u044b\u0435 AB \u0442\u0435\u0441\u0442\u044b/lecture.ipynb] [info] 12. Кластерные AB тесты/lecture.ipynb: мест «Курс II … занятие NN» = 3
PASSED
tests/test_B01.py::test_inv_5_course2_refs[13. \u0411\u0430\u0439\u0435\u0441\u043e\u0432\u0441\u043a\u0438\u0435 AB \u0442\u0435\u0441\u0442\u044b/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[13. \u0411\u0430\u0439\u0435\u0441\u043e\u0432\u0441\u043a\u0438\u0435 AB \u0442\u0435\u0441\u0442\u044b/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[14. \u041c\u043d\u043e\u0433\u043e\u0440\u0443\u043a\u0438\u0435 \u0431\u0430\u043d\u0434\u0438\u0442\u044b (MAB)/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[14. \u041c\u043d\u043e\u0433\u043e\u0440\u0443\u043a\u0438\u0435 \u0431\u0430\u043d\u0434\u0438\u0442\u044b (MAB)/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[15. Interleaving \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[15. Interleaving \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[16. \u041c\u0435\u0442\u0430-\u0430\u043d\u0430\u043b\u0438\u0437 AB \u0442\u0435\u0441\u0442\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[16. \u041c\u0435\u0442\u0430-\u0430\u043d\u0430\u043b\u0438\u0437 AB \u0442\u0435\u0441\u0442\u043e\u0432/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[17. AB \u0442\u0435\u0441\u0442\u044b \u0432 \u043a\u043e\u043c\u043f\u0430\u043d\u0438\u044f\u0445/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[17. AB \u0442\u0435\u0441\u0442\u044b \u0432 \u043a\u043e\u043c\u043f\u0430\u043d\u0438\u044f\u0445/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/practice.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/data/generate_data.py] PASSED
tests/test_B01.py::test_inv_5_course2_refs[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/practice.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/data/generate_pilots.py] PASSED
tests/test_B01.py::test_inv_5_course2_refs[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/practice.ipynb] [info] П3. Тестирование в оффлайн/practice.ipynb: мест «Курс II … занятие NN» = 2
PASSED
tests/test_B01.py::test_inv_5_course2_refs[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/data/generate_data.py] PASSED
tests/test_B01.py::test_inv_5_course2_refs[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/practice.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs_count_info [info] мест Курс II с номером занятия: 5 (ожидание 5): ['12. Кластерные AB тесты/lecture.ipynb', '12. Кластерные AB тесты/lecture.ipynb', '12. Кластерные AB тесты/lecture.ipynb', 'П3. Тестирование в оффлайн/practice.ipynb', 'П3. Тестирование в оффлайн/practice.ipynb']
PASSED

===================== 142 passed, 246 deselected in 1.58s ======================
```

### INV-6: нет старых путей и имени модуля
- Тест(ы): `tests/test_B01.py::test_inv_6_no_old_paths`
- Статус: PASS
- Код теста:
```python
@pytest.mark.parametrize("path", RAW_FILES, ids=RAW_IDS)
def test_inv_6_no_old_paths(path):
    """INV-6: в сыром тексте ipynb/md/py Курса I нет старых путей и имени модуля."""
    raw = path.read_text(encoding="utf-8")
    found = [s for s in OLD_PATHS if s in raw]
    assert not found, f"найдены старые подстроки {found} в {path.relative_to(C1)}"
```
- Лог (группа прогона `pytest -v -s -k` по этому инварианту):
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
collecting ... collected 388 items / 341 deselected / 47 selected

tests/test_B01.py::test_inv_6_no_old_paths[01. \u0421\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430 \u0432 Python. \u0411\u0443\u0442\u0441\u0442\u0440\u0430\u043f/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[01. \u0421\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430 \u0432 Python. \u0411\u0443\u0442\u0441\u0442\u0440\u0430\u043f/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[02. \u0412\u0432\u0435\u0434\u0435\u043d\u0438\u0435 \u0432 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437 \u0438 \u0434\u0438\u0437\u0430\u0439\u043d AB/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[02. \u0412\u0432\u0435\u0434\u0435\u043d\u0438\u0435 \u0432 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437 \u0438 \u0434\u0438\u0437\u0430\u0439\u043d AB/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[03. \u041c\u0435\u0442\u0440\u0438\u043a\u0438 \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0435 \u043a \u0442\u0435\u0441\u0442\u0443/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[03. \u041c\u0435\u0442\u0440\u0438\u043a\u0438 \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0435 \u043a \u0442\u0435\u0441\u0442\u0443/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[04. \u041c\u043d\u043e\u0436\u0435\u0441\u0442\u0432\u0435\u043d\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[04. \u041c\u043d\u043e\u0436\u0435\u0441\u0442\u0432\u0435\u043d\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[05. \u041c\u0435\u0442\u043e\u0434\u044b \u0443\u0441\u043a\u043e\u0440\u0435\u043d\u0438\u044f AB \u0442\u0435\u0441\u0442\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[05. \u041c\u0435\u0442\u043e\u0434\u044b \u0443\u0441\u043a\u043e\u0440\u0435\u043d\u0438\u044f AB \u0442\u0435\u0441\u0442\u043e\u0432/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[06. \u041f\u043e\u0434\u0431\u043e\u0440 \u0443\u0440\u043e\u0432\u043d\u044f \u0437\u043d\u0430\u0447\u0438\u043c\u043e\u0441\u0442\u0438 \u0438 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u0432\u044b\u0431\u043e\u0440\u043a\u0438 \u0442\u0435\u0441\u0442\u0430/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[06. \u041f\u043e\u0434\u0431\u043e\u0440 \u0443\u0440\u043e\u0432\u043d\u044f \u0437\u043d\u0430\u0447\u0438\u043c\u043e\u0441\u0442\u0438 \u0438 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u0432\u044b\u0431\u043e\u0440\u043a\u0438 \u0442\u0435\u0441\u0442\u0430/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[07. \u041e\u043f\u0430\u0441\u043d\u043e\u0441\u0442\u044c \u043c\u0430\u043b\u043e\u0439 \u043c\u043e\u0449\u043d\u043e\u0441\u0442\u0438. \u041e\u0448\u0438\u0431\u043a\u0438 S \u0438 M \u0442\u0438\u043f\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[07. \u041e\u043f\u0430\u0441\u043d\u043e\u0441\u0442\u044c \u043c\u0430\u043b\u043e\u0439 \u043c\u043e\u0449\u043d\u043e\u0441\u0442\u0438. \u041e\u0448\u0438\u0431\u043a\u0438 S \u0438 M \u0442\u0438\u043f\u043e\u0432/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[08. \u0413\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[08. \u0413\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[09. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[09. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/assets/make_figures.py] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[11. Switchback \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[11. Switchback \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[12. \u041a\u043b\u0430\u0441\u0442\u0435\u0440\u043d\u044b\u0435 AB \u0442\u0435\u0441\u0442\u044b/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[12. \u041a\u043b\u0430\u0441\u0442\u0435\u0440\u043d\u044b\u0435 AB \u0442\u0435\u0441\u0442\u044b/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[13. \u0411\u0430\u0439\u0435\u0441\u043e\u0432\u0441\u043a\u0438\u0435 AB \u0442\u0435\u0441\u0442\u044b/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[13. \u0411\u0430\u0439\u0435\u0441\u043e\u0432\u0441\u043a\u0438\u0435 AB \u0442\u0435\u0441\u0442\u044b/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[14. \u041c\u043d\u043e\u0433\u043e\u0440\u0443\u043a\u0438\u0435 \u0431\u0430\u043d\u0434\u0438\u0442\u044b (MAB)/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[14. \u041c\u043d\u043e\u0433\u043e\u0440\u0443\u043a\u0438\u0435 \u0431\u0430\u043d\u0434\u0438\u0442\u044b (MAB)/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[15. Interleaving \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[15. Interleaving \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[16. \u041c\u0435\u0442\u0430-\u0430\u043d\u0430\u043b\u0438\u0437 AB \u0442\u0435\u0441\u0442\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[16. \u041c\u0435\u0442\u0430-\u0430\u043d\u0430\u043b\u0438\u0437 AB \u0442\u0435\u0441\u0442\u043e\u0432/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[17. AB \u0442\u0435\u0441\u0442\u044b \u0432 \u043a\u043e\u043c\u043f\u0430\u043d\u0438\u044f\u0445/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[17. AB \u0442\u0435\u0441\u0442\u044b \u0432 \u043a\u043e\u043c\u043f\u0430\u043d\u0438\u044f\u0445/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/practice.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/data/generate_data.py] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/practice.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/data/generate_pilots.py] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/practice.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/data/generate_data.py] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/practice.ipynb] PASSED

====================== 47 passed, 341 deselected in 0.34s ======================
```

### INV-7: «Опирается на» в формате D1, модуль П4
- Тест(ы): `tests/test_B01.py::test_inv_7_marker_count`, `tests/test_B01.py::test_inv_7_depends_on_format`, `tests/test_B01.py::test_inv_7_p4_module`
- Статус: PASS
- Код теста:
```python
def test_inv_7_marker_count():
    """INV-7 (информация/контроль): «Опирается на:» в 4 ноутбуках семинаров и 4 README семинаров."""
    cnt = [str(p.relative_to(C1)) for p, k in CORPUS_NO_PY if DEP in md_corpus_text(p, k)]
    print(f"[info] файлов с «Опирается на:» = {len(cnt)}: {cnt}")
    assert len(cnt) == 8, f"ожидалось 8 файлов, найдено {len(cnt)}"
```
```python
@pytest.mark.parametrize("path,kind", DEP_FILES, ids=DEP_IDS)
def test_inv_7_depends_on_format(path, kind):
    """INV-7: токены «Опирается на:» — NN или ПN, существующие занятия Курса I."""
    text = md_corpus_text(path, kind)
    problems = []
    for line in text.splitlines():
        if DEP not in line:
            continue
        body = line.split(DEP, 1)[1].split(" · ")[0]
        for tok in body.split(","):
            tok = tok.strip()
            if not TOKEN.match(tok):
                problems.append(f"токен не в формате D1: {tok!r} в {line!r}")
            elif tok not in C1_PREFIXES:
                problems.append(f"несуществующее занятие {tok!r} в {line!r}")
    assert not problems, "\n".join(problems)
```
```python
def test_inv_7_p4_module():
    """INV-7: в первой ячейке П4/practice.ipynb есть «**Модуль:** A/B тестирование»."""
    p4 = [d for d in lessons if _prefix(d) == "П4"][0] / "practice.ipynb"
    first = _src(nb_load(p4)["cells"][0])
    assert "**Модуль:** A/B тестирование" in first, "в первой ячейке П4 нет «**Модуль:** A/B тестирование»"
```
- Лог (группа прогона `pytest -v -s -k` по этому инварианту):
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
collecting ... collected 388 items / 378 deselected / 10 selected

tests/test_B01.py::test_inv_7_marker_count [info] файлов с «Опирается на:» = 8: ['П1. ЦПТ. Дельта метод. Построение оценок и доверительных интервалов/README.md', 'П1. ЦПТ. Дельта метод. Построение оценок и доверительных интервалов/practice.ipynb', 'П2. Тестирование новой страницы чекаута. AB тест на z тесте/README.md', 'П2. Тестирование новой страницы чекаута. AB тест на z тесте/practice.ipynb', 'П3. Тестирование в оффлайн/README.md', 'П3. Тестирование в оффлайн/practice.ipynb', 'П4. Последовательное тестирование/README.md', 'П4. Последовательное тестирование/practice.ipynb']
PASSED
tests/test_B01.py::test_inv_7_depends_on_format[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_7_depends_on_format[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/practice.ipynb] PASSED
tests/test_B01.py::test_inv_7_depends_on_format[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/README.md] PASSED
tests/test_B01.py::test_inv_7_depends_on_format[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/practice.ipynb] PASSED
tests/test_B01.py::test_inv_7_depends_on_format[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/README.md] PASSED
tests/test_B01.py::test_inv_7_depends_on_format[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/practice.ipynb] PASSED
tests/test_B01.py::test_inv_7_depends_on_format[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_7_depends_on_format[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/practice.ipynb] PASSED
tests/test_B01.py::test_inv_7_p4_module PASSED

====================== 10 passed, 378 deselected in 0.40s ======================
```

### INV-8: изменены только разрешённые файлы (git)
- Тест(ы): `tests/test_B01.py::test_inv_8_only_allowed_files`
- Статус: PASS
- Код теста:
```python
def test_inv_8_only_allowed_files():
    """INV-8: git diff A..B (только коммиты B01) содержит только разрешённые файлы."""
    base, late = _b01_range()
    changed = _git("diff", "--no-renames", "--name-only", base, late).splitlines()
    bad = [f for f in changed if not _allowed_path(f)]
    print(f"[info] диапазон {base[:7]}..{late[:7]}: файлов {len(changed)}")
    assert not bad, f"файлы вне разрешённого набора: {bad}"
```
- Лог (группа прогона `pytest -v -s -k` по этому инварианту):
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
collecting ... collected 388 items / 387 deselected / 1 selected

tests/test_B01.py::test_inv_8_only_allowed_files [info] диапазон d57a36f..f4e96fb: файлов 28
PASSED

====================== 1 passed, 387 deselected in 0.26s =======================
```

### INV-9: сайт собирается, ссылки переписаны
- Тест(ы): `tests/test_B01.py::test_inv_9_site_builds`, `tests/test_B01.py::test_inv_9_site_pages_count`, `tests/test_B01.py::test_inv_9_site_links_rewritten`
- Статус: PASS
- Код теста:
```python
def test_inv_9_site_builds():
    """INV-9: site/build_site.py возвращает 0 и печатает «lessons:»."""
    r = subprocess.run(
        [sys.executable, "site/build_site.py"], cwd=ROOT, capture_output=True, text=True
    )
    out = r.stdout + r.stderr
    print(out[-2000:])
    assert r.returncode == 0, f"код возврата {r.returncode}"
    assert "lessons:" in out, "в выводе нет 'lessons:'"
```
```python
def test_inv_9_site_pages_count():
    """INV-9: в site_build/docs/course-1/ ровно len(lessons) файлов *.ipynb."""
    d = ROOT / "site_build" / "docs" / "course-1"
    nbs = sorted(d.glob("*.ipynb"))
    print(f"[info] ipynb в site_build/docs/course-1: {len(nbs)}; занятий: {len(lessons)}")
    assert len(nbs) == len(lessons), f"{len(nbs)} != {len(lessons)}"
```
```python
def test_inv_9_site_links_rewritten():
    """INV-9: в markdown-ячейках с индексом ≥ 1 собранных ноутбуков нет ссылок
    на tree/main/1.%20 (ячейка 0 исключена: её ставит сборщик). Выполняется после
    test_inv_9_site_builds, читает site_build/ этого прогона."""
    d = ROOT / "site_build" / "docs" / "course-1"
    bad = []
    for nb in sorted(d.glob("*.ipynb")):
        for i, c in enumerate(nb_load(nb)["cells"]):
            if i == 0 or c["cell_type"] != "markdown":
                continue
            if "https://github.com/Alberelloo/Hypothesis-Testing-Course/tree/main/1.%20" in _src(c):
                bad.append(f"{nb.name}[{i}]")
    assert not bad, f"ячейки с непереписанными ссылками на занятия: {bad}"
```
- Лог (группа прогона `pytest -v -s -k` по этому инварианту):
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
collecting ... collected 388 items / 385 deselected / 3 selected

tests/test_B01.py::test_inv_9_site_builds lessons: 28

PASSED
tests/test_B01.py::test_inv_9_site_pages_count [info] ipynb в site_build/docs/course-1: 21; занятий: 21
PASSED
tests/test_B01.py::test_inv_9_site_links_rewritten PASSED

====================== 3 passed, 385 deselected in 1.69s =======================
```

### INV-10: ноутбуки изменились только в source (git)
- Тест(ы): `tests/test_B01.py::test_inv_10_only_source_changed`
- Статус: PASS
- Код теста:
```python
@pytest.mark.parametrize("rel", _nb_list_safe(), ids=lambda x: Path(x).name)
def test_inv_10_only_source_changed(rel):
    """INV-10: ноутбук отличается от базы только в source (cell_type, outputs, metadata,
    execution_count, id, верхнеуровневые metadata/nbformat неизменны; число ячеек то же)."""
    base, _late = _b01_range()  # база A; новая версия — из рабочего дерева
    old = json.loads(_git("show", f"{base}:{rel}"))
    new = nb_load(ROOT / rel)
    assert len(old["cells"]) == len(new["cells"]), "число ячеек изменилось"
    diffs = []
    for i, (a, b) in enumerate(zip(old["cells"], new["cells"])):
        for key in ("cell_type", "outputs", "metadata", "execution_count", "id"):
            if (key in a or key in b) and a.get(key) != b.get(key):
                diffs.append(f"ячейка {i}: поле {key} изменилось")
    for key in ("metadata", "nbformat", "nbformat_minor"):
        if old.get(key) != new.get(key):
            diffs.append(f"верхний уровень {key} изменился")
    assert not diffs, "\n".join(diffs)
```
- Лог (группа прогона `pytest -v -s -k` по этому инварианту):
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
collecting ... collected 388 items / 368 deselected / 20 selected

tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb0] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb1] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb2] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb3] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb4] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb5] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb6] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb7] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb8] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb9] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb10] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb11] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb12] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb13] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb14] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb15] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[practice.ipynb0] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[practice.ipynb1] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[practice.ipynb2] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[practice.ipynb3] PASSED

====================== 20 passed, 368 deselected in 1.02s ======================
```

### INV-11: объём изменений равен ожидаемому (git numstat)
- Тест(ы): `tests/test_B01.py::test_inv_11_diff_volume`
- Статус: PASS
- Код теста:
```python
def test_inv_11_diff_volume():
    """INV-11: numstat по занятиям Курса I совпадает с таблицей: added == deleted == N,
    набор файлов тот же (24 файла, 106 строк)."""
    base, late = _b01_range()
    out = _git("diff", "--no-renames", "--numstat", base, late, "--", C1_NAME)
    got = {}
    for line in out.splitlines():
        add, dele, path = line.split("\t")
        rel = path[len(C1_NAME) + 1:]
        parts = rel.split("/", 1)
        key = (_prefix_of_folder(parts[0]), parts[1] if len(parts) > 1 else parts[0])
        got[key] = (add, dele)
    problems = []
    for key, n in EXPECTED_N.items():
        if key not in got:
            problems.append(f"нет в диффе: {key}")
            continue
        a, d = got[key]
        if not (a == d == str(n)):
            problems.append(f"{key}: added={a} deleted={d}, ожидалось {n}")
    for key in got:
        if key not in EXPECTED_N:
            problems.append(f"лишний файл в диффе: {key}")
    total = sum(int(v[0]) + int(v[1]) for v in got.values())
    print(f"[info] файлов в диффе Курса I: {len(got)}, сумма added+deleted: {total}")
    assert not problems, "\n".join(problems)
```
- Лог (группа прогона `pytest -v -s -k` по этому инварианту):
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
collecting ... collected 388 items / 387 deselected / 1 selected

tests/test_B01.py::test_inv_11_diff_volume [info] файлов в диффе Курса I: 24, сумма added+deleted: 212
PASSED

====================== 1 passed, 387 deselected in 0.65s =======================
```

### META-1: структура папок и нумерация
- Тест(ы): `tests/test_meta_structure.py::test_meta_1_structure_numbering`
- Статус: PASS
- Код теста:
```python
def test_meta_1_structure_numbering():
    """META-1: подпапки C1 соответствуют LESSON_RE; номера лекций 01..T без пробелов и
    повторов; номера семинаров П1..ПP без повторов."""
    all_dirs = _subdirs(C1)
    bad = [d.name for d in all_dirs if not LESSON_RE.match(d.name)]
    assert not bad, f"подпапки не по формату NN./ПN.: {bad}"

    prefixes = [_prefix(d) for d in LESSONS]
    lectures = sorted(p for p in prefixes if p.isdigit())
    seminars = sorted(p for p in prefixes if p.startswith("П"))
    assert len(set(prefixes)) == len(prefixes), f"повторы номеров: {prefixes}"

    expected_lectures = [f"{i:02d}" for i in range(1, len(lectures) + 1)]
    assert lectures == expected_lectures, f"лекции не непрерывны: {lectures}"
    expected_sem = [f"П{i}" for i in range(1, len(seminars) + 1)]
    assert sorted(seminars, key=lambda s: int(s[1:])) == expected_sem, (
        f"семинары не непрерывны: {seminars}"
    )
```
- Лог (группа прогона `pytest -v -s -k` по этому инварианту):
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
collecting ... collected 86 items / 85 deselected / 1 selected

tests/test_meta_structure.py::test_meta_1_structure_numbering PASSED

======================= 1 passed, 85 deselected in 0.03s =======================
```

### META-2: файлы в папках занятий
- Тест(ы): `tests/test_meta_structure.py::test_meta_2_files_per_lesson`
- Статус: PASS
- Код теста:
```python
@pytest.mark.parametrize("lesson", LESSONS, ids=LESSON_IDS)
def test_meta_2_files_per_lesson(lesson):
    """META-2: лекция — lecture.ipynb без practice.ipynb; семинар — наоборот; README.md есть."""
    is_seminar = _prefix(lesson).startswith("П")
    has_lec = (lesson / "lecture.ipynb").is_file()
    has_pr = (lesson / "practice.ipynb").is_file()
    assert (lesson / "README.md").is_file(), "нет README.md"
    if is_seminar:
        assert has_pr and not has_lec, f"семинар: practice={has_pr}, lecture={has_lec}"
    else:
        assert has_lec and not has_pr, f"лекция: lecture={has_lec}, practice={has_pr}"
```
- Лог (группа прогона `pytest -v -s -k` по этому инварианту):
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
collecting ... collected 86 items / 65 deselected / 21 selected

tests/test_meta_structure.py::test_meta_2_files_per_lesson[01] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[02] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[03] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[04] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[05] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[06] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[07] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[08] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[09] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[10] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[11] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[12] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[13] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[14] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[15] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[16] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[17] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[\u041f1] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[\u041f2] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[\u041f3] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[\u041f4] PASSED

====================== 21 passed, 65 deselected in 0.03s =======================
```

### META-3: шапка README занятия
- Тест(ы): `tests/test_meta_structure.py::test_meta_3_readme_header`
- Статус: PASS
- Код теста:
```python
@pytest.mark.parametrize("lesson", LESSONS, ids=LESSON_IDS)
def test_meta_3_readme_header(lesson):
    """META-3: первая строка README — `# {prefix}. <название>`; есть строка
    `> **Курс:** Дизайн и анализ экспериментов` с **Время:** и **Статус:**."""
    p = _prefix(lesson)
    lines = (lesson / "README.md").read_text(encoding="utf-8").splitlines()
    assert re.match(rf"^# {re.escape(p)}\. \S", lines[0]), f"первая строка: {lines[0]!r}"
    banner = [
        l for l in lines
        if l.startswith("> **Курс:** Дизайн и анализ экспериментов")
    ]
    assert banner, "нет строки '> **Курс:** Дизайн и анализ экспериментов'"
    assert any("**Время:**" in l and "**Статус:**" in l for l in banner), (
        f"в строке курса нет **Время:** и **Статус:**: {banner}"
    )
```
- Лог (группа прогона `pytest -v -s -k` по этому инварианту):
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
collecting ... collected 86 items / 65 deselected / 21 selected

tests/test_meta_structure.py::test_meta_3_readme_header[01] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[02] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[03] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[04] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[05] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[06] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[07] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[08] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[09] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[10] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[11] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[12] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[13] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[14] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[15] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[16] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[17] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[\u041f1] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[\u041f2] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[\u041f3] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[\u041f4] PASSED

====================== 21 passed, 65 deselected in 0.03s =======================
```

### META-5: таблица занятий в C1/README.md
- Тест(ы): `tests/test_meta_structure.py::test_meta_5_course_readme_table`, `tests/test_meta_structure.py::test_meta_5_table_rows_exist`
- Статус: PASS
- Код теста:
```python
@pytest.mark.parametrize("lesson", LESSONS, ids=LESSON_IDS)
def test_meta_5_course_readme_table(lesson):
    """META-5: в C1/README.md есть строка таблицы `| {prefix} |`."""
    text = (C1 / "README.md").read_text(encoding="utf-8")
    assert re.search(rf"^\| {re.escape(_prefix(lesson))} \|", text, re.M), (
        f"нет строки таблицы для {_prefix(lesson)} в C1/README.md"
    )
```
```python
def test_meta_5_table_rows_exist():
    """META-5 (обратная часть): каждая строка таблицы `| NN |` / `| ПN |` ссылается
    на существующую папку."""
    text = (C1 / "README.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| (\d{2}|П\d+) \|", text, re.M)
    existing = set(LESSON_IDS)
    missing = [r for r in rows if r not in existing]
    assert rows, "в C1/README.md нет строк таблицы занятий"
    assert not missing, f"строки таблицы без папки: {missing}"
```
- Лог (группа прогона `pytest -v -s -k` по этому инварианту):
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
collecting ... collected 86 items / 64 deselected / 22 selected

tests/test_meta_structure.py::test_meta_5_course_readme_table[01] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[02] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[03] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[04] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[05] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[06] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[07] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[08] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[09] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[10] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[11] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[12] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[13] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[14] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[15] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[16] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[17] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[\u041f1] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[\u041f2] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[\u041f3] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[\u041f4] PASSED
tests/test_meta_structure.py::test_meta_5_table_rows_exist PASSED

====================== 22 passed, 64 deselected in 0.05s =======================
```

## Непокрытые инварианты

Машинно не проверяется (вне тестов, для ревьюера):
- Критерий 11 приёмки: наличие ADR `docs/decisions/0002-navigation-format.md` с D1–D6 и правка строки 81 скилла `lecture-authoring` (D3). Проверяет ревьюер чтением. Тест на содержание ADR/скилла не писался, спека этого не требует как INV.
- Смысл ссылок (раздел «Математическая корректность», п.1): соответствие номера занятия-цели по теме. Машинно не проверяется, нужен ревьюер/скилл `stats-review`.
- Числа в тексте: в спеке не требуются, остаются для B02/ревьюера.
- `tests/README.md`, раздел «Что уже есть» (шаг 5.3 плана): в задаче тестера не указан, не выполнено.
- Проверка META-4 «до/после» (шаг 5.4): см. блок ниже.

### Прогон META-4 до B01 (база d57a36f, тот же `tests/test_meta_structure.py`)
```
            f"первая строка cells[0]: {first_line!r}"
        )
E       AssertionError: первая строка cells[0]: '# 2.П1. Последовательное тестирование (Sequential Testing)'
E       assert None
E        +  where None = <function match at 0x77e71e921080>('^# П4\\. \\S', '# 2.П1. Последовательное тестирование (Sequential Testing)')
E        +    where <function match at 0x77e71e921080> = re.match

tests/test_meta_structure.py:101: AssertionError
=========================== short test summary info ============================
FAILED tests/test_meta_structure.py::test_meta_4_notebook_header[01] - Assert...
FAILED tests/test_meta_structure.py::test_meta_4_notebook_header[02] - Assert...
FAILED tests/test_meta_structure.py::test_meta_4_notebook_header[03] - Assert...
FAILED tests/test_meta_structure.py::test_meta_4_notebook_header[04] - Assert...
FAILED tests/test_meta_structure.py::test_meta_4_notebook_header[05] - Assert...
FAILED tests/test_meta_structure.py::test_meta_4_notebook_header[06] - Assert...
FAILED tests/test_meta_structure.py::test_meta_4_notebook_header[07] - Assert...
FAILED tests/test_meta_structure.py::test_meta_4_notebook_header[08] - Assert...
FAILED tests/test_meta_structure.py::test_meta_4_notebook_header[09] - Assert...
FAILED tests/test_meta_structure.py::test_meta_4_notebook_header[11] - Assert...
FAILED tests/test_meta_structure.py::test_meta_4_notebook_header[12] - Assert...
FAILED tests/test_meta_structure.py::test_meta_4_notebook_header[13] - Assert...
FAILED tests/test_meta_structure.py::test_meta_4_notebook_header[14] - Assert...
FAILED tests/test_meta_structure.py::test_meta_4_notebook_header[15] - Assert...
FAILED tests/test_meta_structure.py::test_meta_4_notebook_header[16] - Assert...
FAILED tests/test_meta_structure.py::test_meta_4_notebook_header[17] - Assert...
FAILED tests/test_meta_structure.py::test_meta_4_notebook_header[\u041f1] - A...
FAILED tests/test_meta_structure.py::test_meta_4_notebook_header[\u041f2] - A...
FAILED tests/test_meta_structure.py::test_meta_4_notebook_header[\u041f3] - A...
FAILED tests/test_meta_structure.py::test_meta_4_notebook_header[\u041f4] - A...
20 failed, 66 passed in 0.36s
```

Итог: до B01 META-4 падает на 20 ноутбуках (все, кроме 10 Futility-анализ), после B01 проходит все 21 (см. лог ниже).

## Полный лог прогона

Команда: `.venv-tests/bin/pytest tests/ -v -s -p no:cacheprovider` (после B01, HEAD рабочего дерева = f4e96fb + процессный 554f5bb в истории).

```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
collecting ... collected 474 items

tests/test_B01.py::test_inv_1a_R1_markdown_and_code[R1] PASSED
tests/test_B01.py::test_inv_1a_rules_markdown[R2] PASSED
tests/test_B01.py::test_inv_1a_rules_markdown[R3] PASSED
tests/test_B01.py::test_inv_1a_rules_markdown[R4] PASSED
tests/test_B01.py::test_inv_1a_rules_markdown[R5] PASSED
tests/test_B01.py::test_inv_1a_rules_markdown[R6] PASSED
tests/test_B01.py::test_inv_1a_rules_markdown[R7] PASSED
tests/test_B01.py::test_inv_1a_rules_markdown[R8] PASSED
tests/test_B01.py::test_inv_1b_allowlist[01. \u0421\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430 \u0432 Python. \u0411\u0443\u0442\u0441\u0442\u0440\u0430\u043f/README.md] [info] 01. Статистика в Python. Бутстрап/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[01. \u0421\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430 \u0432 Python. \u0411\u0443\u0442\u0441\u0442\u0440\u0430\u043f/lecture.ipynb] [info] 01. Статистика в Python. Бутстрап/lecture.ipynb: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[02. \u0412\u0432\u0435\u0434\u0435\u043d\u0438\u0435 \u0432 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437 \u0438 \u0434\u0438\u0437\u0430\u0439\u043d AB/README.md] [info] 02. Введение в тестирование гипотез и дизайн AB/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[02. \u0412\u0432\u0435\u0434\u0435\u043d\u0438\u0435 \u0432 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437 \u0438 \u0434\u0438\u0437\u0430\u0439\u043d AB/lecture.ipynb] [info] 02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[03. \u041c\u0435\u0442\u0440\u0438\u043a\u0438 \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0435 \u043a \u0442\u0435\u0441\u0442\u0443/README.md] [info] 03. Метрики и доверие к тесту/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[03. \u041c\u0435\u0442\u0440\u0438\u043a\u0438 \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0435 \u043a \u0442\u0435\u0441\u0442\u0443/lecture.ipynb] [info] 03. Метрики и доверие к тесту/lecture.ipynb: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[04. \u041c\u043d\u043e\u0436\u0435\u0441\u0442\u0432\u0435\u043d\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437/README.md] [info] 04. Множественное тестирование гипотез/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[04. \u041c\u043d\u043e\u0436\u0435\u0441\u0442\u0432\u0435\u043d\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437/lecture.ipynb] [info] 04. Множественное тестирование гипотез/lecture.ipynb: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[05. \u041c\u0435\u0442\u043e\u0434\u044b \u0443\u0441\u043a\u043e\u0440\u0435\u043d\u0438\u044f AB \u0442\u0435\u0441\u0442\u043e\u0432/README.md] [info] 05. Методы ускорения AB тестов/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[05. \u041c\u0435\u0442\u043e\u0434\u044b \u0443\u0441\u043a\u043e\u0440\u0435\u043d\u0438\u044f AB \u0442\u0435\u0441\u0442\u043e\u0432/lecture.ipynb] [info] 05. Методы ускорения AB тестов/lecture.ipynb: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[06. \u041f\u043e\u0434\u0431\u043e\u0440 \u0443\u0440\u043e\u0432\u043d\u044f \u0437\u043d\u0430\u0447\u0438\u043c\u043e\u0441\u0442\u0438 \u0438 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u0432\u044b\u0431\u043e\u0440\u043a\u0438 \u0442\u0435\u0441\u0442\u0430/README.md] [info] 06. Подбор уровня значимости и размера выборки теста/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[06. \u041f\u043e\u0434\u0431\u043e\u0440 \u0443\u0440\u043e\u0432\u043d\u044f \u0437\u043d\u0430\u0447\u0438\u043c\u043e\u0441\u0442\u0438 \u0438 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u0432\u044b\u0431\u043e\u0440\u043a\u0438 \u0442\u0435\u0441\u0442\u0430/lecture.ipynb] [info] 06. Подбор уровня значимости и размера выборки теста/lecture.ipynb: совпадений OLD = 1, разрешённых фрагментов = 1
PASSED
tests/test_B01.py::test_inv_1b_allowlist[07. \u041e\u043f\u0430\u0441\u043d\u043e\u0441\u0442\u044c \u043c\u0430\u043b\u043e\u0439 \u043c\u043e\u0449\u043d\u043e\u0441\u0442\u0438. \u041e\u0448\u0438\u0431\u043a\u0438 S \u0438 M \u0442\u0438\u043f\u043e\u0432/README.md] [info] 07. Опасность малой мощности. Ошибки S и M типов/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[07. \u041e\u043f\u0430\u0441\u043d\u043e\u0441\u0442\u044c \u043c\u0430\u043b\u043e\u0439 \u043c\u043e\u0449\u043d\u043e\u0441\u0442\u0438. \u041e\u0448\u0438\u0431\u043a\u0438 S \u0438 M \u0442\u0438\u043f\u043e\u0432/lecture.ipynb] [info] 07. Опасность малой мощности. Ошибки S и M типов/lecture.ipynb: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[08. \u0413\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] [info] 08. Графическое Тестирование/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[08. \u0413\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] [info] 08. Графическое Тестирование/lecture.ipynb: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[09. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] [info] 09. Последовательное тестирование/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[09. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] [info] 09. Последовательное тестирование/lecture.ipynb: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/README.md] [info] 10. Futility-анализ/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/lecture.ipynb] [info] 10. Futility-анализ/lecture.ipynb: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[11. Switchback \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] [info] 11. Switchback тестирование/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[11. Switchback \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] [info] 11. Switchback тестирование/lecture.ipynb: совпадений OLD = 1, разрешённых фрагментов = 1
PASSED
tests/test_B01.py::test_inv_1b_allowlist[12. \u041a\u043b\u0430\u0441\u0442\u0435\u0440\u043d\u044b\u0435 AB \u0442\u0435\u0441\u0442\u044b/README.md] [info] 12. Кластерные AB тесты/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[12. \u041a\u043b\u0430\u0441\u0442\u0435\u0440\u043d\u044b\u0435 AB \u0442\u0435\u0441\u0442\u044b/lecture.ipynb] [info] 12. Кластерные AB тесты/lecture.ipynb: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[13. \u0411\u0430\u0439\u0435\u0441\u043e\u0432\u0441\u043a\u0438\u0435 AB \u0442\u0435\u0441\u0442\u044b/README.md] [info] 13. Байесовские AB тесты/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[13. \u0411\u0430\u0439\u0435\u0441\u043e\u0432\u0441\u043a\u0438\u0435 AB \u0442\u0435\u0441\u0442\u044b/lecture.ipynb] [info] 13. Байесовские AB тесты/lecture.ipynb: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[14. \u041c\u043d\u043e\u0433\u043e\u0440\u0443\u043a\u0438\u0435 \u0431\u0430\u043d\u0434\u0438\u0442\u044b (MAB)/README.md] [info] 14. Многорукие бандиты (MAB)/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[14. \u041c\u043d\u043e\u0433\u043e\u0440\u0443\u043a\u0438\u0435 \u0431\u0430\u043d\u0434\u0438\u0442\u044b (MAB)/lecture.ipynb] [info] 14. Многорукие бандиты (MAB)/lecture.ipynb: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[15. Interleaving \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] [info] 15. Interleaving тестирование/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[15. Interleaving \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] [info] 15. Interleaving тестирование/lecture.ipynb: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[16. \u041c\u0435\u0442\u0430-\u0430\u043d\u0430\u043b\u0438\u0437 AB \u0442\u0435\u0441\u0442\u043e\u0432/README.md] [info] 16. Мета-анализ AB тестов/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[16. \u041c\u0435\u0442\u0430-\u0430\u043d\u0430\u043b\u0438\u0437 AB \u0442\u0435\u0441\u0442\u043e\u0432/lecture.ipynb] [info] 16. Мета-анализ AB тестов/lecture.ipynb: совпадений OLD = 5, разрешённых фрагментов = 5
PASSED
tests/test_B01.py::test_inv_1b_allowlist[17. AB \u0442\u0435\u0441\u0442\u044b \u0432 \u043a\u043e\u043c\u043f\u0430\u043d\u0438\u044f\u0445/README.md] [info] 17. AB тесты в компаниях/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[17. AB \u0442\u0435\u0441\u0442\u044b \u0432 \u043a\u043e\u043c\u043f\u0430\u043d\u0438\u044f\u0445/lecture.ipynb] [info] 17. AB тесты в компаниях/lecture.ipynb: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[README.md] [info] README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/README.md] [info] П1. ЦПТ. Дельта метод. Построение оценок и доверительных интервалов/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/practice.ipynb] [info] П1. ЦПТ. Дельта метод. Построение оценок и доверительных интервалов/practice.ipynb: совпадений OLD = 2, разрешённых фрагментов = 2
PASSED
tests/test_B01.py::test_inv_1b_allowlist[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/README.md] [info] П2. Тестирование новой страницы чекаута. AB тест на z тесте/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/practice.ipynb] [info] П2. Тестирование новой страницы чекаута. AB тест на z тесте/practice.ipynb: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/README.md] [info] П3. Тестирование в оффлайн/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/practice.ipynb] [info] П3. Тестирование в оффлайн/practice.ipynb: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] [info] П4. Последовательное тестирование/README.md: совпадений OLD = 0, разрешённых фрагментов = 0
PASSED
tests/test_B01.py::test_inv_1b_allowlist[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/practice.ipynb] [info] П4. Последовательное тестирование/practice.ipynb: совпадений OLD = 2, разрешённых фрагментов = 2
PASSED
tests/test_B01.py::test_inv_2_links_resolve[01. \u0421\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430 \u0432 Python. \u0411\u0443\u0442\u0441\u0442\u0440\u0430\u043f/README.md] [info] 01. Статистика в Python. Бутстрап/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[01. \u0421\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430 \u0432 Python. \u0411\u0443\u0442\u0441\u0442\u0440\u0430\u043f/lecture.ipynb] [info] 01. Статистика в Python. Бутстрап/lecture.ipynb: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[02. \u0412\u0432\u0435\u0434\u0435\u043d\u0438\u0435 \u0432 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437 \u0438 \u0434\u0438\u0437\u0430\u0439\u043d AB/README.md] [info] 02. Введение в тестирование гипотез и дизайн AB/README.md: GitHub-ссылок на пути Курса I = 2
PASSED
tests/test_B01.py::test_inv_2_links_resolve[02. \u0412\u0432\u0435\u0434\u0435\u043d\u0438\u0435 \u0432 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437 \u0438 \u0434\u0438\u0437\u0430\u0439\u043d AB/lecture.ipynb] [info] 02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb: GitHub-ссылок на пути Курса I = 3
PASSED
tests/test_B01.py::test_inv_2_links_resolve[03. \u041c\u0435\u0442\u0440\u0438\u043a\u0438 \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0435 \u043a \u0442\u0435\u0441\u0442\u0443/README.md] [info] 03. Метрики и доверие к тесту/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[03. \u041c\u0435\u0442\u0440\u0438\u043a\u0438 \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0435 \u043a \u0442\u0435\u0441\u0442\u0443/lecture.ipynb] [info] 03. Метрики и доверие к тесту/lecture.ipynb: GitHub-ссылок на пути Курса I = 16
PASSED
tests/test_B01.py::test_inv_2_links_resolve[04. \u041c\u043d\u043e\u0436\u0435\u0441\u0442\u0432\u0435\u043d\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437/README.md] [info] 04. Множественное тестирование гипотез/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[04. \u041c\u043d\u043e\u0436\u0435\u0441\u0442\u0432\u0435\u043d\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437/lecture.ipynb] [info] 04. Множественное тестирование гипотез/lecture.ipynb: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[05. \u041c\u0435\u0442\u043e\u0434\u044b \u0443\u0441\u043a\u043e\u0440\u0435\u043d\u0438\u044f AB \u0442\u0435\u0441\u0442\u043e\u0432/README.md] [info] 05. Методы ускорения AB тестов/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[05. \u041c\u0435\u0442\u043e\u0434\u044b \u0443\u0441\u043a\u043e\u0440\u0435\u043d\u0438\u044f AB \u0442\u0435\u0441\u0442\u043e\u0432/lecture.ipynb] [info] 05. Методы ускорения AB тестов/lecture.ipynb: GitHub-ссылок на пути Курса I = 6
PASSED
tests/test_B01.py::test_inv_2_links_resolve[06. \u041f\u043e\u0434\u0431\u043e\u0440 \u0443\u0440\u043e\u0432\u043d\u044f \u0437\u043d\u0430\u0447\u0438\u043c\u043e\u0441\u0442\u0438 \u0438 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u0432\u044b\u0431\u043e\u0440\u043a\u0438 \u0442\u0435\u0441\u0442\u0430/README.md] [info] 06. Подбор уровня значимости и размера выборки теста/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[06. \u041f\u043e\u0434\u0431\u043e\u0440 \u0443\u0440\u043e\u0432\u043d\u044f \u0437\u043d\u0430\u0447\u0438\u043c\u043e\u0441\u0442\u0438 \u0438 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u0432\u044b\u0431\u043e\u0440\u043a\u0438 \u0442\u0435\u0441\u0442\u0430/lecture.ipynb] [info] 06. Подбор уровня значимости и размера выборки теста/lecture.ipynb: GitHub-ссылок на пути Курса I = 1
PASSED
tests/test_B01.py::test_inv_2_links_resolve[07. \u041e\u043f\u0430\u0441\u043d\u043e\u0441\u0442\u044c \u043c\u0430\u043b\u043e\u0439 \u043c\u043e\u0449\u043d\u043e\u0441\u0442\u0438. \u041e\u0448\u0438\u0431\u043a\u0438 S \u0438 M \u0442\u0438\u043f\u043e\u0432/README.md] [info] 07. Опасность малой мощности. Ошибки S и M типов/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[07. \u041e\u043f\u0430\u0441\u043d\u043e\u0441\u0442\u044c \u043c\u0430\u043b\u043e\u0439 \u043c\u043e\u0449\u043d\u043e\u0441\u0442\u0438. \u041e\u0448\u0438\u0431\u043a\u0438 S \u0438 M \u0442\u0438\u043f\u043e\u0432/lecture.ipynb] [info] 07. Опасность малой мощности. Ошибки S и M типов/lecture.ipynb: GitHub-ссылок на пути Курса I = 4
PASSED
tests/test_B01.py::test_inv_2_links_resolve[08. \u0413\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] [info] 08. Графическое Тестирование/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[08. \u0413\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] [info] 08. Графическое Тестирование/lecture.ipynb: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[09. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] [info] 09. Последовательное тестирование/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[09. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] [info] 09. Последовательное тестирование/lecture.ipynb: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/README.md] [info] 10. Futility-анализ/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/lecture.ipynb] [info] 10. Futility-анализ/lecture.ipynb: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[11. Switchback \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] [info] 11. Switchback тестирование/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[11. Switchback \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] [info] 11. Switchback тестирование/lecture.ipynb: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[12. \u041a\u043b\u0430\u0441\u0442\u0435\u0440\u043d\u044b\u0435 AB \u0442\u0435\u0441\u0442\u044b/README.md] [info] 12. Кластерные AB тесты/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[12. \u041a\u043b\u0430\u0441\u0442\u0435\u0440\u043d\u044b\u0435 AB \u0442\u0435\u0441\u0442\u044b/lecture.ipynb] [info] 12. Кластерные AB тесты/lecture.ipynb: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[13. \u0411\u0430\u0439\u0435\u0441\u043e\u0432\u0441\u043a\u0438\u0435 AB \u0442\u0435\u0441\u0442\u044b/README.md] [info] 13. Байесовские AB тесты/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[13. \u0411\u0430\u0439\u0435\u0441\u043e\u0432\u0441\u043a\u0438\u0435 AB \u0442\u0435\u0441\u0442\u044b/lecture.ipynb] [info] 13. Байесовские AB тесты/lecture.ipynb: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[14. \u041c\u043d\u043e\u0433\u043e\u0440\u0443\u043a\u0438\u0435 \u0431\u0430\u043d\u0434\u0438\u0442\u044b (MAB)/README.md] [info] 14. Многорукие бандиты (MAB)/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[14. \u041c\u043d\u043e\u0433\u043e\u0440\u0443\u043a\u0438\u0435 \u0431\u0430\u043d\u0434\u0438\u0442\u044b (MAB)/lecture.ipynb] [info] 14. Многорукие бандиты (MAB)/lecture.ipynb: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[15. Interleaving \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] [info] 15. Interleaving тестирование/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[15. Interleaving \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] [info] 15. Interleaving тестирование/lecture.ipynb: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[16. \u041c\u0435\u0442\u0430-\u0430\u043d\u0430\u043b\u0438\u0437 AB \u0442\u0435\u0441\u0442\u043e\u0432/README.md] [info] 16. Мета-анализ AB тестов/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[16. \u041c\u0435\u0442\u0430-\u0430\u043d\u0430\u043b\u0438\u0437 AB \u0442\u0435\u0441\u0442\u043e\u0432/lecture.ipynb] [info] 16. Мета-анализ AB тестов/lecture.ipynb: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[17. AB \u0442\u0435\u0441\u0442\u044b \u0432 \u043a\u043e\u043c\u043f\u0430\u043d\u0438\u044f\u0445/README.md] [info] 17. AB тесты в компаниях/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[17. AB \u0442\u0435\u0441\u0442\u044b \u0432 \u043a\u043e\u043c\u043f\u0430\u043d\u0438\u044f\u0445/lecture.ipynb] [info] 17. AB тесты в компаниях/lecture.ipynb: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[README.md] [info] README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/README.md] [info] П1. ЦПТ. Дельта метод. Построение оценок и доверительных интервалов/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/practice.ipynb] [info] П1. ЦПТ. Дельта метод. Построение оценок и доверительных интервалов/practice.ipynb: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/README.md] [info] П2. Тестирование новой страницы чекаута. AB тест на z тесте/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/practice.ipynb] [info] П2. Тестирование новой страницы чекаута. AB тест на z тесте/practice.ipynb: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/README.md] [info] П3. Тестирование в оффлайн/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/practice.ipynb] [info] П3. Тестирование в оффлайн/practice.ipynb: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] [info] П4. Последовательное тестирование/README.md: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2_links_resolve[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/practice.ipynb] [info] П4. Последовательное тестирование/practice.ipynb: GitHub-ссылок на пути Курса I = 0
PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[01. \u0421\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430 \u0432 Python. \u0411\u0443\u0442\u0441\u0442\u0440\u0430\u043f/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[01. \u0421\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430 \u0432 Python. \u0411\u0443\u0442\u0441\u0442\u0440\u0430\u043f/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[02. \u0412\u0432\u0435\u0434\u0435\u043d\u0438\u0435 \u0432 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437 \u0438 \u0434\u0438\u0437\u0430\u0439\u043d AB/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[02. \u0412\u0432\u0435\u0434\u0435\u043d\u0438\u0435 \u0432 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437 \u0438 \u0434\u0438\u0437\u0430\u0439\u043d AB/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[03. \u041c\u0435\u0442\u0440\u0438\u043a\u0438 \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0435 \u043a \u0442\u0435\u0441\u0442\u0443/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[03. \u041c\u0435\u0442\u0440\u0438\u043a\u0438 \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0435 \u043a \u0442\u0435\u0441\u0442\u0443/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[04. \u041c\u043d\u043e\u0436\u0435\u0441\u0442\u0432\u0435\u043d\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[04. \u041c\u043d\u043e\u0436\u0435\u0441\u0442\u0432\u0435\u043d\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[05. \u041c\u0435\u0442\u043e\u0434\u044b \u0443\u0441\u043a\u043e\u0440\u0435\u043d\u0438\u044f AB \u0442\u0435\u0441\u0442\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[05. \u041c\u0435\u0442\u043e\u0434\u044b \u0443\u0441\u043a\u043e\u0440\u0435\u043d\u0438\u044f AB \u0442\u0435\u0441\u0442\u043e\u0432/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[06. \u041f\u043e\u0434\u0431\u043e\u0440 \u0443\u0440\u043e\u0432\u043d\u044f \u0437\u043d\u0430\u0447\u0438\u043c\u043e\u0441\u0442\u0438 \u0438 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u0432\u044b\u0431\u043e\u0440\u043a\u0438 \u0442\u0435\u0441\u0442\u0430/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[06. \u041f\u043e\u0434\u0431\u043e\u0440 \u0443\u0440\u043e\u0432\u043d\u044f \u0437\u043d\u0430\u0447\u0438\u043c\u043e\u0441\u0442\u0438 \u0438 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u0432\u044b\u0431\u043e\u0440\u043a\u0438 \u0442\u0435\u0441\u0442\u0430/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[07. \u041e\u043f\u0430\u0441\u043d\u043e\u0441\u0442\u044c \u043c\u0430\u043b\u043e\u0439 \u043c\u043e\u0449\u043d\u043e\u0441\u0442\u0438. \u041e\u0448\u0438\u0431\u043a\u0438 S \u0438 M \u0442\u0438\u043f\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[07. \u041e\u043f\u0430\u0441\u043d\u043e\u0441\u0442\u044c \u043c\u0430\u043b\u043e\u0439 \u043c\u043e\u0449\u043d\u043e\u0441\u0442\u0438. \u041e\u0448\u0438\u0431\u043a\u0438 S \u0438 M \u0442\u0438\u043f\u043e\u0432/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[08. \u0413\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[08. \u0413\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[09. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[09. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[11. Switchback \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[11. Switchback \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[12. \u041a\u043b\u0430\u0441\u0442\u0435\u0440\u043d\u044b\u0435 AB \u0442\u0435\u0441\u0442\u044b/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[12. \u041a\u043b\u0430\u0441\u0442\u0435\u0440\u043d\u044b\u0435 AB \u0442\u0435\u0441\u0442\u044b/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[13. \u0411\u0430\u0439\u0435\u0441\u043e\u0432\u0441\u043a\u0438\u0435 AB \u0442\u0435\u0441\u0442\u044b/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[13. \u0411\u0430\u0439\u0435\u0441\u043e\u0432\u0441\u043a\u0438\u0435 AB \u0442\u0435\u0441\u0442\u044b/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[14. \u041c\u043d\u043e\u0433\u043e\u0440\u0443\u043a\u0438\u0435 \u0431\u0430\u043d\u0434\u0438\u0442\u044b (MAB)/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[14. \u041c\u043d\u043e\u0433\u043e\u0440\u0443\u043a\u0438\u0435 \u0431\u0430\u043d\u0434\u0438\u0442\u044b (MAB)/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[15. Interleaving \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[15. Interleaving \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[16. \u041c\u0435\u0442\u0430-\u0430\u043d\u0430\u043b\u0438\u0437 AB \u0442\u0435\u0441\u0442\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[16. \u041c\u0435\u0442\u0430-\u0430\u043d\u0430\u043b\u0438\u0437 AB \u0442\u0435\u0441\u0442\u043e\u0432/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[17. AB \u0442\u0435\u0441\u0442\u044b \u0432 \u043a\u043e\u043c\u043f\u0430\u043d\u0438\u044f\u0445/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[17. AB \u0442\u0435\u0441\u0442\u044b \u0432 \u043a\u043e\u043c\u043f\u0430\u043d\u0438\u044f\u0445/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[README.md] SKIPPED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/practice.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/practice.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/practice.ipynb] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_2b_no_relative_cross_lesson[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/practice.ipynb] PASSED
tests/test_B01.py::test_inv_2_d3_format_info [info] GitHub-ссылки на Курс I по типу: {'tree': 32, 'blob': 0}
PASSED
tests/test_B01.py::test_inv_3a_repo_path_set [info] семинары с REPO_PATH: ['П2', 'П3', 'П4']
PASSED
tests/test_B01.py::test_inv_3a_seminar_data_paths[\u041f1] SKIPPED (...)
tests/test_B01.py::test_inv_3a_seminar_data_paths[\u041f2] PASSED
tests/test_B01.py::test_inv_3a_seminar_data_paths[\u041f3] PASSED
tests/test_B01.py::test_inv_3a_seminar_data_paths[\u041f4] PASSED
tests/test_B01.py::test_inv_3b_relative_reads[01. \u0421\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430 \u0432 Python. \u0411\u0443\u0442\u0441\u0442\u0440\u0430\u043f/lecture.ipynb] [info] 01. Статистика в Python. Бутстрап/lecture.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[02. \u0412\u0432\u0435\u0434\u0435\u043d\u0438\u0435 \u0432 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437 \u0438 \u0434\u0438\u0437\u0430\u0439\u043d AB/lecture.ipynb] [info] 02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[03. \u041c\u0435\u0442\u0440\u0438\u043a\u0438 \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0435 \u043a \u0442\u0435\u0441\u0442\u0443/lecture.ipynb] [info] 03. Метрики и доверие к тесту/lecture.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[04. \u041c\u043d\u043e\u0436\u0435\u0441\u0442\u0432\u0435\u043d\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437/lecture.ipynb] [info] 04. Множественное тестирование гипотез/lecture.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[05. \u041c\u0435\u0442\u043e\u0434\u044b \u0443\u0441\u043a\u043e\u0440\u0435\u043d\u0438\u044f AB \u0442\u0435\u0441\u0442\u043e\u0432/lecture.ipynb] [info] 05. Методы ускорения AB тестов/lecture.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[06. \u041f\u043e\u0434\u0431\u043e\u0440 \u0443\u0440\u043e\u0432\u043d\u044f \u0437\u043d\u0430\u0447\u0438\u043c\u043e\u0441\u0442\u0438 \u0438 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u0432\u044b\u0431\u043e\u0440\u043a\u0438 \u0442\u0435\u0441\u0442\u0430/lecture.ipynb] [info] 06. Подбор уровня значимости и размера выборки теста/lecture.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[07. \u041e\u043f\u0430\u0441\u043d\u043e\u0441\u0442\u044c \u043c\u0430\u043b\u043e\u0439 \u043c\u043e\u0449\u043d\u043e\u0441\u0442\u0438. \u041e\u0448\u0438\u0431\u043a\u0438 S \u0438 M \u0442\u0438\u043f\u043e\u0432/lecture.ipynb] [info] 07. Опасность малой мощности. Ошибки S и M типов/lecture.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[08. \u0413\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] [info] 08. Графическое Тестирование/lecture.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[09. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] [info] 09. Последовательное тестирование/lecture.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/lecture.ipynb] [info] 10. Futility-анализ/lecture.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[11. Switchback \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] [info] 11. Switchback тестирование/lecture.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[12. \u041a\u043b\u0430\u0441\u0442\u0435\u0440\u043d\u044b\u0435 AB \u0442\u0435\u0441\u0442\u044b/lecture.ipynb] [info] 12. Кластерные AB тесты/lecture.ipynb: относительных read_csv/readfile = 1
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[13. \u0411\u0430\u0439\u0435\u0441\u043e\u0432\u0441\u043a\u0438\u0435 AB \u0442\u0435\u0441\u0442\u044b/lecture.ipynb] [info] 13. Байесовские AB тесты/lecture.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[14. \u041c\u043d\u043e\u0433\u043e\u0440\u0443\u043a\u0438\u0435 \u0431\u0430\u043d\u0434\u0438\u0442\u044b (MAB)/lecture.ipynb] [info] 14. Многорукие бандиты (MAB)/lecture.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[15. Interleaving \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] [info] 15. Interleaving тестирование/lecture.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[16. \u041c\u0435\u0442\u0430-\u0430\u043d\u0430\u043b\u0438\u0437 AB \u0442\u0435\u0441\u0442\u043e\u0432/lecture.ipynb] [info] 16. Мета-анализ AB тестов/lecture.ipynb: относительных read_csv/readfile = 2
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[17. AB \u0442\u0435\u0441\u0442\u044b \u0432 \u043a\u043e\u043c\u043f\u0430\u043d\u0438\u044f\u0445/lecture.ipynb] [info] 17. AB тесты в компаниях/lecture.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/practice.ipynb] [info] П1. ЦПТ. Дельта метод. Построение оценок и доверительных интервалов/practice.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/practice.ipynb] [info] П2. Тестирование новой страницы чекаута. AB тест на z тесте/practice.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/practice.ipynb] [info] П3. Тестирование в оффлайн/practice.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_3b_relative_reads[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/practice.ipynb] [info] П4. Последовательное тестирование/practice.ipynb: относительных read_csv/readfile = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[01. \u0421\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430 \u0432 Python. \u0411\u0443\u0442\u0441\u0442\u0440\u0430\u043f/README.md] [info] 01. Статистика в Python. Бутстрап/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[01. \u0421\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430 \u0432 Python. \u0411\u0443\u0442\u0441\u0442\u0440\u0430\u043f/lecture.ipynb] [info] 01. Статистика в Python. Бутстрап/lecture.ipynb: ссылок «занятие NN» на Курс I = 1
PASSED
tests/test_B01.py::test_inv_5_course1_refs[02. \u0412\u0432\u0435\u0434\u0435\u043d\u0438\u0435 \u0432 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437 \u0438 \u0434\u0438\u0437\u0430\u0439\u043d AB/README.md] [info] 02. Введение в тестирование гипотез и дизайн AB/README.md: ссылок «занятие NN» на Курс I = 3
PASSED
tests/test_B01.py::test_inv_5_course1_refs[02. \u0412\u0432\u0435\u0434\u0435\u043d\u0438\u0435 \u0432 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437 \u0438 \u0434\u0438\u0437\u0430\u0439\u043d AB/lecture.ipynb] [info] 02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb: ссылок «занятие NN» на Курс I = 9
PASSED
tests/test_B01.py::test_inv_5_course1_refs[03. \u041c\u0435\u0442\u0440\u0438\u043a\u0438 \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0435 \u043a \u0442\u0435\u0441\u0442\u0443/README.md] [info] 03. Метрики и доверие к тесту/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[03. \u041c\u0435\u0442\u0440\u0438\u043a\u0438 \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0435 \u043a \u0442\u0435\u0441\u0442\u0443/lecture.ipynb] [info] 03. Метрики и доверие к тесту/lecture.ipynb: ссылок «занятие NN» на Курс I = 4
PASSED
tests/test_B01.py::test_inv_5_course1_refs[04. \u041c\u043d\u043e\u0436\u0435\u0441\u0442\u0432\u0435\u043d\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437/README.md] [info] 04. Множественное тестирование гипотез/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[04. \u041c\u043d\u043e\u0436\u0435\u0441\u0442\u0432\u0435\u043d\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437/lecture.ipynb] [info] 04. Множественное тестирование гипотез/lecture.ipynb: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[05. \u041c\u0435\u0442\u043e\u0434\u044b \u0443\u0441\u043a\u043e\u0440\u0435\u043d\u0438\u044f AB \u0442\u0435\u0441\u0442\u043e\u0432/README.md] [info] 05. Методы ускорения AB тестов/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[05. \u041c\u0435\u0442\u043e\u0434\u044b \u0443\u0441\u043a\u043e\u0440\u0435\u043d\u0438\u044f AB \u0442\u0435\u0441\u0442\u043e\u0432/lecture.ipynb] [info] 05. Методы ускорения AB тестов/lecture.ipynb: ссылок «занятие NN» на Курс I = 5
PASSED
tests/test_B01.py::test_inv_5_course1_refs[06. \u041f\u043e\u0434\u0431\u043e\u0440 \u0443\u0440\u043e\u0432\u043d\u044f \u0437\u043d\u0430\u0447\u0438\u043c\u043e\u0441\u0442\u0438 \u0438 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u0432\u044b\u0431\u043e\u0440\u043a\u0438 \u0442\u0435\u0441\u0442\u0430/README.md] [info] 06. Подбор уровня значимости и размера выборки теста/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[06. \u041f\u043e\u0434\u0431\u043e\u0440 \u0443\u0440\u043e\u0432\u043d\u044f \u0437\u043d\u0430\u0447\u0438\u043c\u043e\u0441\u0442\u0438 \u0438 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u0432\u044b\u0431\u043e\u0440\u043a\u0438 \u0442\u0435\u0441\u0442\u0430/lecture.ipynb] [info] 06. Подбор уровня значимости и размера выборки теста/lecture.ipynb: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[07. \u041e\u043f\u0430\u0441\u043d\u043e\u0441\u0442\u044c \u043c\u0430\u043b\u043e\u0439 \u043c\u043e\u0449\u043d\u043e\u0441\u0442\u0438. \u041e\u0448\u0438\u0431\u043a\u0438 S \u0438 M \u0442\u0438\u043f\u043e\u0432/README.md] [info] 07. Опасность малой мощности. Ошибки S и M типов/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[07. \u041e\u043f\u0430\u0441\u043d\u043e\u0441\u0442\u044c \u043c\u0430\u043b\u043e\u0439 \u043c\u043e\u0449\u043d\u043e\u0441\u0442\u0438. \u041e\u0448\u0438\u0431\u043a\u0438 S \u0438 M \u0442\u0438\u043f\u043e\u0432/lecture.ipynb] [info] 07. Опасность малой мощности. Ошибки S и M типов/lecture.ipynb: ссылок «занятие NN» на Курс I = 4
PASSED
tests/test_B01.py::test_inv_5_course1_refs[08. \u0413\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] [info] 08. Графическое Тестирование/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[08. \u0413\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] [info] 08. Графическое Тестирование/lecture.ipynb: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[09. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] [info] 09. Последовательное тестирование/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[09. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] [info] 09. Последовательное тестирование/lecture.ipynb: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/README.md] [info] 10. Futility-анализ/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/assets/make_figures.py] [info] 10. Futility-анализ/assets/make_figures.py: ссылок «занятие NN» на Курс I = 1
PASSED
tests/test_B01.py::test_inv_5_course1_refs[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/lecture.ipynb] [info] 10. Futility-анализ/lecture.ipynb: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[11. Switchback \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] [info] 11. Switchback тестирование/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[11. Switchback \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] [info] 11. Switchback тестирование/lecture.ipynb: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[12. \u041a\u043b\u0430\u0441\u0442\u0435\u0440\u043d\u044b\u0435 AB \u0442\u0435\u0441\u0442\u044b/README.md] [info] 12. Кластерные AB тесты/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[12. \u041a\u043b\u0430\u0441\u0442\u0435\u0440\u043d\u044b\u0435 AB \u0442\u0435\u0441\u0442\u044b/lecture.ipynb] [info] 12. Кластерные AB тесты/lecture.ipynb: ссылок «занятие NN» на Курс I = 6
PASSED
tests/test_B01.py::test_inv_5_course1_refs[13. \u0411\u0430\u0439\u0435\u0441\u043e\u0432\u0441\u043a\u0438\u0435 AB \u0442\u0435\u0441\u0442\u044b/README.md] [info] 13. Байесовские AB тесты/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[13. \u0411\u0430\u0439\u0435\u0441\u043e\u0432\u0441\u043a\u0438\u0435 AB \u0442\u0435\u0441\u0442\u044b/lecture.ipynb] [info] 13. Байесовские AB тесты/lecture.ipynb: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[14. \u041c\u043d\u043e\u0433\u043e\u0440\u0443\u043a\u0438\u0435 \u0431\u0430\u043d\u0434\u0438\u0442\u044b (MAB)/README.md] [info] 14. Многорукие бандиты (MAB)/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[14. \u041c\u043d\u043e\u0433\u043e\u0440\u0443\u043a\u0438\u0435 \u0431\u0430\u043d\u0434\u0438\u0442\u044b (MAB)/lecture.ipynb] [info] 14. Многорукие бандиты (MAB)/lecture.ipynb: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[15. Interleaving \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] [info] 15. Interleaving тестирование/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[15. Interleaving \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] [info] 15. Interleaving тестирование/lecture.ipynb: ссылок «занятие NN» на Курс I = 6
PASSED
tests/test_B01.py::test_inv_5_course1_refs[16. \u041c\u0435\u0442\u0430-\u0430\u043d\u0430\u043b\u0438\u0437 AB \u0442\u0435\u0441\u0442\u043e\u0432/README.md] [info] 16. Мета-анализ AB тестов/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[16. \u041c\u0435\u0442\u0430-\u0430\u043d\u0430\u043b\u0438\u0437 AB \u0442\u0435\u0441\u0442\u043e\u0432/lecture.ipynb] [info] 16. Мета-анализ AB тестов/lecture.ipynb: ссылок «занятие NN» на Курс I = 1
PASSED
tests/test_B01.py::test_inv_5_course1_refs[17. AB \u0442\u0435\u0441\u0442\u044b \u0432 \u043a\u043e\u043c\u043f\u0430\u043d\u0438\u044f\u0445/README.md] [info] 17. AB тесты в компаниях/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[17. AB \u0442\u0435\u0441\u0442\u044b \u0432 \u043a\u043e\u043c\u043f\u0430\u043d\u0438\u044f\u0445/lecture.ipynb] [info] 17. AB тесты в компаниях/lecture.ipynb: ссылок «занятие NN» на Курс I = 1
PASSED
tests/test_B01.py::test_inv_5_course1_refs[README.md] [info] README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/README.md] [info] П1. ЦПТ. Дельта метод. Построение оценок и доверительных интервалов/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/practice.ipynb] [info] П1. ЦПТ. Дельта метод. Построение оценок и доверительных интервалов/practice.ipynb: ссылок «занятие NN» на Курс I = 4
PASSED
tests/test_B01.py::test_inv_5_course1_refs[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/README.md] [info] П2. Тестирование новой страницы чекаута. AB тест на z тесте/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/data/generate_data.py] [info] П2. Тестирование новой страницы чекаута. AB тест на z тесте/data/generate_data.py: ссылок «занятие NN» на Курс I = 1
PASSED
tests/test_B01.py::test_inv_5_course1_refs[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/practice.ipynb] [info] П2. Тестирование новой страницы чекаута. AB тест на z тесте/practice.ipynb: ссылок «занятие NN» на Курс I = 3
PASSED
tests/test_B01.py::test_inv_5_course1_refs[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/README.md] [info] П3. Тестирование в оффлайн/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/data/generate_pilots.py] [info] П3. Тестирование в оффлайн/data/generate_pilots.py: ссылок «занятие NN» на Курс I = 1
PASSED
tests/test_B01.py::test_inv_5_course1_refs[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/practice.ipynb] [info] П3. Тестирование в оффлайн/practice.ipynb: ссылок «занятие NN» на Курс I = 7
PASSED
tests/test_B01.py::test_inv_5_course1_refs[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] [info] П4. Последовательное тестирование/README.md: ссылок «занятие NN» на Курс I = 0
PASSED
tests/test_B01.py::test_inv_5_course1_refs[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/data/generate_data.py] [info] П4. Последовательное тестирование/data/generate_data.py: ссылок «занятие NN» на Курс I = 1
PASSED
tests/test_B01.py::test_inv_5_course1_refs[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/practice.ipynb] [info] П4. Последовательное тестирование/practice.ipynb: ссылок «занятие NN» на Курс I = 4
PASSED
tests/test_B01.py::test_inv_5_seminar_refs[01. \u0421\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430 \u0432 Python. \u0411\u0443\u0442\u0441\u0442\u0440\u0430\u043f/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[01. \u0421\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430 \u0432 Python. \u0411\u0443\u0442\u0441\u0442\u0440\u0430\u043f/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[02. \u0412\u0432\u0435\u0434\u0435\u043d\u0438\u0435 \u0432 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437 \u0438 \u0434\u0438\u0437\u0430\u0439\u043d AB/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[02. \u0412\u0432\u0435\u0434\u0435\u043d\u0438\u0435 \u0432 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437 \u0438 \u0434\u0438\u0437\u0430\u0439\u043d AB/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[03. \u041c\u0435\u0442\u0440\u0438\u043a\u0438 \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0435 \u043a \u0442\u0435\u0441\u0442\u0443/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[03. \u041c\u0435\u0442\u0440\u0438\u043a\u0438 \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0435 \u043a \u0442\u0435\u0441\u0442\u0443/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[04. \u041c\u043d\u043e\u0436\u0435\u0441\u0442\u0432\u0435\u043d\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[04. \u041c\u043d\u043e\u0436\u0435\u0441\u0442\u0432\u0435\u043d\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[05. \u041c\u0435\u0442\u043e\u0434\u044b \u0443\u0441\u043a\u043e\u0440\u0435\u043d\u0438\u044f AB \u0442\u0435\u0441\u0442\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[05. \u041c\u0435\u0442\u043e\u0434\u044b \u0443\u0441\u043a\u043e\u0440\u0435\u043d\u0438\u044f AB \u0442\u0435\u0441\u0442\u043e\u0432/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[06. \u041f\u043e\u0434\u0431\u043e\u0440 \u0443\u0440\u043e\u0432\u043d\u044f \u0437\u043d\u0430\u0447\u0438\u043c\u043e\u0441\u0442\u0438 \u0438 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u0432\u044b\u0431\u043e\u0440\u043a\u0438 \u0442\u0435\u0441\u0442\u0430/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[06. \u041f\u043e\u0434\u0431\u043e\u0440 \u0443\u0440\u043e\u0432\u043d\u044f \u0437\u043d\u0430\u0447\u0438\u043c\u043e\u0441\u0442\u0438 \u0438 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u0432\u044b\u0431\u043e\u0440\u043a\u0438 \u0442\u0435\u0441\u0442\u0430/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[07. \u041e\u043f\u0430\u0441\u043d\u043e\u0441\u0442\u044c \u043c\u0430\u043b\u043e\u0439 \u043c\u043e\u0449\u043d\u043e\u0441\u0442\u0438. \u041e\u0448\u0438\u0431\u043a\u0438 S \u0438 M \u0442\u0438\u043f\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[07. \u041e\u043f\u0430\u0441\u043d\u043e\u0441\u0442\u044c \u043c\u0430\u043b\u043e\u0439 \u043c\u043e\u0449\u043d\u043e\u0441\u0442\u0438. \u041e\u0448\u0438\u0431\u043a\u0438 S \u0438 M \u0442\u0438\u043f\u043e\u0432/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[08. \u0413\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[08. \u0413\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[09. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[09. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/assets/make_figures.py] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[11. Switchback \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[11. Switchback \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[12. \u041a\u043b\u0430\u0441\u0442\u0435\u0440\u043d\u044b\u0435 AB \u0442\u0435\u0441\u0442\u044b/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[12. \u041a\u043b\u0430\u0441\u0442\u0435\u0440\u043d\u044b\u0435 AB \u0442\u0435\u0441\u0442\u044b/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[13. \u0411\u0430\u0439\u0435\u0441\u043e\u0432\u0441\u043a\u0438\u0435 AB \u0442\u0435\u0441\u0442\u044b/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[13. \u0411\u0430\u0439\u0435\u0441\u043e\u0432\u0441\u043a\u0438\u0435 AB \u0442\u0435\u0441\u0442\u044b/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[14. \u041c\u043d\u043e\u0433\u043e\u0440\u0443\u043a\u0438\u0435 \u0431\u0430\u043d\u0434\u0438\u0442\u044b (MAB)/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[14. \u041c\u043d\u043e\u0433\u043e\u0440\u0443\u043a\u0438\u0435 \u0431\u0430\u043d\u0434\u0438\u0442\u044b (MAB)/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[15. Interleaving \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[15. Interleaving \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[16. \u041c\u0435\u0442\u0430-\u0430\u043d\u0430\u043b\u0438\u0437 AB \u0442\u0435\u0441\u0442\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[16. \u041c\u0435\u0442\u0430-\u0430\u043d\u0430\u043b\u0438\u0437 AB \u0442\u0435\u0441\u0442\u043e\u0432/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[17. AB \u0442\u0435\u0441\u0442\u044b \u0432 \u043a\u043e\u043c\u043f\u0430\u043d\u0438\u044f\u0445/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[17. AB \u0442\u0435\u0441\u0442\u044b \u0432 \u043a\u043e\u043c\u043f\u0430\u043d\u0438\u044f\u0445/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/practice.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/data/generate_data.py] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/practice.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/data/generate_pilots.py] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/practice.ipynb] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/data/generate_data.py] PASSED
tests/test_B01.py::test_inv_5_seminar_refs[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/practice.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[01. \u0421\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430 \u0432 Python. \u0411\u0443\u0442\u0441\u0442\u0440\u0430\u043f/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[01. \u0421\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430 \u0432 Python. \u0411\u0443\u0442\u0441\u0442\u0440\u0430\u043f/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[02. \u0412\u0432\u0435\u0434\u0435\u043d\u0438\u0435 \u0432 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437 \u0438 \u0434\u0438\u0437\u0430\u0439\u043d AB/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[02. \u0412\u0432\u0435\u0434\u0435\u043d\u0438\u0435 \u0432 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437 \u0438 \u0434\u0438\u0437\u0430\u0439\u043d AB/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[03. \u041c\u0435\u0442\u0440\u0438\u043a\u0438 \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0435 \u043a \u0442\u0435\u0441\u0442\u0443/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[03. \u041c\u0435\u0442\u0440\u0438\u043a\u0438 \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0435 \u043a \u0442\u0435\u0441\u0442\u0443/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[04. \u041c\u043d\u043e\u0436\u0435\u0441\u0442\u0432\u0435\u043d\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[04. \u041c\u043d\u043e\u0436\u0435\u0441\u0442\u0432\u0435\u043d\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[05. \u041c\u0435\u0442\u043e\u0434\u044b \u0443\u0441\u043a\u043e\u0440\u0435\u043d\u0438\u044f AB \u0442\u0435\u0441\u0442\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[05. \u041c\u0435\u0442\u043e\u0434\u044b \u0443\u0441\u043a\u043e\u0440\u0435\u043d\u0438\u044f AB \u0442\u0435\u0441\u0442\u043e\u0432/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[06. \u041f\u043e\u0434\u0431\u043e\u0440 \u0443\u0440\u043e\u0432\u043d\u044f \u0437\u043d\u0430\u0447\u0438\u043c\u043e\u0441\u0442\u0438 \u0438 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u0432\u044b\u0431\u043e\u0440\u043a\u0438 \u0442\u0435\u0441\u0442\u0430/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[06. \u041f\u043e\u0434\u0431\u043e\u0440 \u0443\u0440\u043e\u0432\u043d\u044f \u0437\u043d\u0430\u0447\u0438\u043c\u043e\u0441\u0442\u0438 \u0438 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u0432\u044b\u0431\u043e\u0440\u043a\u0438 \u0442\u0435\u0441\u0442\u0430/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[07. \u041e\u043f\u0430\u0441\u043d\u043e\u0441\u0442\u044c \u043c\u0430\u043b\u043e\u0439 \u043c\u043e\u0449\u043d\u043e\u0441\u0442\u0438. \u041e\u0448\u0438\u0431\u043a\u0438 S \u0438 M \u0442\u0438\u043f\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[07. \u041e\u043f\u0430\u0441\u043d\u043e\u0441\u0442\u044c \u043c\u0430\u043b\u043e\u0439 \u043c\u043e\u0449\u043d\u043e\u0441\u0442\u0438. \u041e\u0448\u0438\u0431\u043a\u0438 S \u0438 M \u0442\u0438\u043f\u043e\u0432/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[08. \u0413\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[08. \u0413\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[09. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[09. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/assets/make_figures.py] PASSED
tests/test_B01.py::test_inv_5_course2_refs[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[11. Switchback \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[11. Switchback \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[12. \u041a\u043b\u0430\u0441\u0442\u0435\u0440\u043d\u044b\u0435 AB \u0442\u0435\u0441\u0442\u044b/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[12. \u041a\u043b\u0430\u0441\u0442\u0435\u0440\u043d\u044b\u0435 AB \u0442\u0435\u0441\u0442\u044b/lecture.ipynb] [info] 12. Кластерные AB тесты/lecture.ipynb: мест «Курс II … занятие NN» = 3
PASSED
tests/test_B01.py::test_inv_5_course2_refs[13. \u0411\u0430\u0439\u0435\u0441\u043e\u0432\u0441\u043a\u0438\u0435 AB \u0442\u0435\u0441\u0442\u044b/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[13. \u0411\u0430\u0439\u0435\u0441\u043e\u0432\u0441\u043a\u0438\u0435 AB \u0442\u0435\u0441\u0442\u044b/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[14. \u041c\u043d\u043e\u0433\u043e\u0440\u0443\u043a\u0438\u0435 \u0431\u0430\u043d\u0434\u0438\u0442\u044b (MAB)/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[14. \u041c\u043d\u043e\u0433\u043e\u0440\u0443\u043a\u0438\u0435 \u0431\u0430\u043d\u0434\u0438\u0442\u044b (MAB)/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[15. Interleaving \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[15. Interleaving \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[16. \u041c\u0435\u0442\u0430-\u0430\u043d\u0430\u043b\u0438\u0437 AB \u0442\u0435\u0441\u0442\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[16. \u041c\u0435\u0442\u0430-\u0430\u043d\u0430\u043b\u0438\u0437 AB \u0442\u0435\u0441\u0442\u043e\u0432/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[17. AB \u0442\u0435\u0441\u0442\u044b \u0432 \u043a\u043e\u043c\u043f\u0430\u043d\u0438\u044f\u0445/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[17. AB \u0442\u0435\u0441\u0442\u044b \u0432 \u043a\u043e\u043c\u043f\u0430\u043d\u0438\u044f\u0445/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/practice.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/data/generate_data.py] PASSED
tests/test_B01.py::test_inv_5_course2_refs[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/practice.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/data/generate_pilots.py] PASSED
tests/test_B01.py::test_inv_5_course2_refs[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/practice.ipynb] [info] П3. Тестирование в оффлайн/practice.ipynb: мест «Курс II … занятие NN» = 2
PASSED
tests/test_B01.py::test_inv_5_course2_refs[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_5_course2_refs[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/data/generate_data.py] PASSED
tests/test_B01.py::test_inv_5_course2_refs[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/practice.ipynb] PASSED
tests/test_B01.py::test_inv_5_course2_refs_count_info [info] мест Курс II с номером занятия: 5 (ожидание 5): ['12. Кластерные AB тесты/lecture.ipynb', '12. Кластерные AB тесты/lecture.ipynb', '12. Кластерные AB тесты/lecture.ipynb', 'П3. Тестирование в оффлайн/practice.ipynb', 'П3. Тестирование в оффлайн/practice.ipynb']
PASSED
tests/test_B01.py::test_inv_6_no_old_paths[01. \u0421\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430 \u0432 Python. \u0411\u0443\u0442\u0441\u0442\u0440\u0430\u043f/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[01. \u0421\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430 \u0432 Python. \u0411\u0443\u0442\u0441\u0442\u0440\u0430\u043f/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[02. \u0412\u0432\u0435\u0434\u0435\u043d\u0438\u0435 \u0432 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437 \u0438 \u0434\u0438\u0437\u0430\u0439\u043d AB/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[02. \u0412\u0432\u0435\u0434\u0435\u043d\u0438\u0435 \u0432 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437 \u0438 \u0434\u0438\u0437\u0430\u0439\u043d AB/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[03. \u041c\u0435\u0442\u0440\u0438\u043a\u0438 \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0435 \u043a \u0442\u0435\u0441\u0442\u0443/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[03. \u041c\u0435\u0442\u0440\u0438\u043a\u0438 \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0435 \u043a \u0442\u0435\u0441\u0442\u0443/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[04. \u041c\u043d\u043e\u0436\u0435\u0441\u0442\u0432\u0435\u043d\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[04. \u041c\u043d\u043e\u0436\u0435\u0441\u0442\u0432\u0435\u043d\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0433\u0438\u043f\u043e\u0442\u0435\u0437/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[05. \u041c\u0435\u0442\u043e\u0434\u044b \u0443\u0441\u043a\u043e\u0440\u0435\u043d\u0438\u044f AB \u0442\u0435\u0441\u0442\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[05. \u041c\u0435\u0442\u043e\u0434\u044b \u0443\u0441\u043a\u043e\u0440\u0435\u043d\u0438\u044f AB \u0442\u0435\u0441\u0442\u043e\u0432/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[06. \u041f\u043e\u0434\u0431\u043e\u0440 \u0443\u0440\u043e\u0432\u043d\u044f \u0437\u043d\u0430\u0447\u0438\u043c\u043e\u0441\u0442\u0438 \u0438 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u0432\u044b\u0431\u043e\u0440\u043a\u0438 \u0442\u0435\u0441\u0442\u0430/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[06. \u041f\u043e\u0434\u0431\u043e\u0440 \u0443\u0440\u043e\u0432\u043d\u044f \u0437\u043d\u0430\u0447\u0438\u043c\u043e\u0441\u0442\u0438 \u0438 \u0440\u0430\u0437\u043c\u0435\u0440\u0430 \u0432\u044b\u0431\u043e\u0440\u043a\u0438 \u0442\u0435\u0441\u0442\u0430/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[07. \u041e\u043f\u0430\u0441\u043d\u043e\u0441\u0442\u044c \u043c\u0430\u043b\u043e\u0439 \u043c\u043e\u0449\u043d\u043e\u0441\u0442\u0438. \u041e\u0448\u0438\u0431\u043a\u0438 S \u0438 M \u0442\u0438\u043f\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[07. \u041e\u043f\u0430\u0441\u043d\u043e\u0441\u0442\u044c \u043c\u0430\u043b\u043e\u0439 \u043c\u043e\u0449\u043d\u043e\u0441\u0442\u0438. \u041e\u0448\u0438\u0431\u043a\u0438 S \u0438 M \u0442\u0438\u043f\u043e\u0432/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[08. \u0413\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[08. \u0413\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[09. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[09. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/assets/make_figures.py] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[10. Futility-\u0430\u043d\u0430\u043b\u0438\u0437/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[11. Switchback \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[11. Switchback \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[12. \u041a\u043b\u0430\u0441\u0442\u0435\u0440\u043d\u044b\u0435 AB \u0442\u0435\u0441\u0442\u044b/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[12. \u041a\u043b\u0430\u0441\u0442\u0435\u0440\u043d\u044b\u0435 AB \u0442\u0435\u0441\u0442\u044b/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[13. \u0411\u0430\u0439\u0435\u0441\u043e\u0432\u0441\u043a\u0438\u0435 AB \u0442\u0435\u0441\u0442\u044b/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[13. \u0411\u0430\u0439\u0435\u0441\u043e\u0432\u0441\u043a\u0438\u0435 AB \u0442\u0435\u0441\u0442\u044b/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[14. \u041c\u043d\u043e\u0433\u043e\u0440\u0443\u043a\u0438\u0435 \u0431\u0430\u043d\u0434\u0438\u0442\u044b (MAB)/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[14. \u041c\u043d\u043e\u0433\u043e\u0440\u0443\u043a\u0438\u0435 \u0431\u0430\u043d\u0434\u0438\u0442\u044b (MAB)/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[15. Interleaving \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[15. Interleaving \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[16. \u041c\u0435\u0442\u0430-\u0430\u043d\u0430\u043b\u0438\u0437 AB \u0442\u0435\u0441\u0442\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[16. \u041c\u0435\u0442\u0430-\u0430\u043d\u0430\u043b\u0438\u0437 AB \u0442\u0435\u0441\u0442\u043e\u0432/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[17. AB \u0442\u0435\u0441\u0442\u044b \u0432 \u043a\u043e\u043c\u043f\u0430\u043d\u0438\u044f\u0445/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[17. AB \u0442\u0435\u0441\u0442\u044b \u0432 \u043a\u043e\u043c\u043f\u0430\u043d\u0438\u044f\u0445/lecture.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/practice.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/data/generate_data.py] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/practice.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/data/generate_pilots.py] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/practice.ipynb] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/data/generate_data.py] PASSED
tests/test_B01.py::test_inv_6_no_old_paths[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/practice.ipynb] PASSED
tests/test_B01.py::test_inv_7_marker_count [info] файлов с «Опирается на:» = 8: ['П1. ЦПТ. Дельта метод. Построение оценок и доверительных интервалов/README.md', 'П1. ЦПТ. Дельта метод. Построение оценок и доверительных интервалов/practice.ipynb', 'П2. Тестирование новой страницы чекаута. AB тест на z тесте/README.md', 'П2. Тестирование новой страницы чекаута. AB тест на z тесте/practice.ipynb', 'П3. Тестирование в оффлайн/README.md', 'П3. Тестирование в оффлайн/practice.ipynb', 'П4. Последовательное тестирование/README.md', 'П4. Последовательное тестирование/practice.ipynb']
PASSED
tests/test_B01.py::test_inv_7_depends_on_format[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/README.md] PASSED
tests/test_B01.py::test_inv_7_depends_on_format[\u041f1. \u0426\u041f\u0422. \u0414\u0435\u043b\u044c\u0442\u0430 \u043c\u0435\u0442\u043e\u0434. \u041f\u043e\u0441\u0442\u0440\u043e\u0435\u043d\u0438\u0435 \u043e\u0446\u0435\u043d\u043e\u043a \u0438 \u0434\u043e\u0432\u0435\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0438\u043d\u0442\u0435\u0440\u0432\u0430\u043b\u043e\u0432/practice.ipynb] PASSED
tests/test_B01.py::test_inv_7_depends_on_format[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/README.md] PASSED
tests/test_B01.py::test_inv_7_depends_on_format[\u041f2. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u0430\u043d\u0438\u0446\u044b \u0447\u0435\u043a\u0430\u0443\u0442\u0430. AB \u0442\u0435\u0441\u0442 \u043d\u0430 z \u0442\u0435\u0441\u0442\u0435/practice.ipynb] PASSED
tests/test_B01.py::test_inv_7_depends_on_format[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/README.md] PASSED
tests/test_B01.py::test_inv_7_depends_on_format[\u041f3. \u0422\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0432 \u043e\u0444\u0444\u043b\u0430\u0439\u043d/practice.ipynb] PASSED
tests/test_B01.py::test_inv_7_depends_on_format[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/README.md] PASSED
tests/test_B01.py::test_inv_7_depends_on_format[\u041f4. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0435 \u0442\u0435\u0441\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435/practice.ipynb] PASSED
tests/test_B01.py::test_inv_7_p4_module PASSED
tests/test_B01.py::test_inv_8_only_allowed_files [info] диапазон d57a36f..f4e96fb: файлов 28
PASSED
tests/test_B01.py::test_inv_9_site_builds lessons: 28

PASSED
tests/test_B01.py::test_inv_9_site_pages_count [info] ipynb в site_build/docs/course-1: 21; занятий: 21
PASSED
tests/test_B01.py::test_inv_9_site_links_rewritten PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb0] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb1] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb2] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb3] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb4] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb5] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb6] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb7] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb8] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb9] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb10] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb11] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb12] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb13] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb14] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb15] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[practice.ipynb0] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[practice.ipynb1] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[practice.ipynb2] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[practice.ipynb3] PASSED
tests/test_B01.py::test_inv_11_diff_volume [info] файлов в диффе Курса I: 24, сумма added+deleted: 212
PASSED
tests/test_meta_structure.py::test_meta_1_structure_numbering PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[01] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[02] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[03] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[04] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[05] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[06] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[07] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[08] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[09] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[10] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[11] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[12] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[13] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[14] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[15] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[16] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[17] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[\u041f1] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[\u041f2] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[\u041f3] PASSED
tests/test_meta_structure.py::test_meta_2_files_per_lesson[\u041f4] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[01] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[02] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[03] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[04] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[05] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[06] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[07] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[08] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[09] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[10] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[11] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[12] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[13] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[14] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[15] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[16] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[17] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[\u041f1] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[\u041f2] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[\u041f3] PASSED
tests/test_meta_structure.py::test_meta_3_readme_header[\u041f4] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[01] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[02] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[03] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[04] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[05] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[06] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[07] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[08] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[09] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[10] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[11] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[12] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[13] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[14] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[15] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[16] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[17] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[\u041f1] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[\u041f2] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[\u041f3] PASSED
tests/test_meta_structure.py::test_meta_4_notebook_header[\u041f4] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[01] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[02] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[03] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[04] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[05] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[06] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[07] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[08] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[09] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[10] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[11] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[12] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[13] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[14] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[15] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[16] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[17] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[\u041f1] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[\u041f2] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[\u041f3] PASSED
tests/test_meta_structure.py::test_meta_5_course_readme_table[\u041f4] PASSED
tests/test_meta_structure.py::test_meta_5_table_rows_exist PASSED

======================== 472 passed, 2 skipped in 8.88s ========================
```

## Исправление теста INV-8 (после закрытия)

Причина: `_b01_range()` брал диапазон от родителя самого раннего до самого позднего коммита с темой `B01:`.
В диапазон попал процессный коммит 554f5bb (`.claude/agents/architect.md`, `docs/FOREMAN-BRIEF.md`) без префикса `B01:`,
а учётные файлы из коммита eedab3c (`tests/`, `reports/tester-B01.md`, `reports/reviewer-B01.md`, `docs/PROGRESS.md`,
`IMPROVEMENT-BACKLOG.md`, `tests/README.md`) не были в разрешённом наборе.

Что изменено (только `tests/test_B01.py`):
- INV-8: файлы берутся как объединение `git show --name-only` по каждому коммиту с темой `B01:` (f4e96fb и eedab3c), а не диффом диапазона.
- В разрешённый набор добавлены: `tests/test_B01.py`, `tests/test_meta_structure.py`, `tests/README.md`, `reports/*-B01.md`
  (шаблон `^reports/.+-B01\.md$`), `docs/PROGRESS.md`, `IMPROVEMENT-BACKLOG.md`. Каталог `tests/` разрешён целиком, как и раньше.
- INV-10 и INV-11 тоже не используют диапазон: база A = родитель самого раннего коммита B01 (d57a36f),
  список ноутбуков — объединение файлов коммитов B01 внутри `1. Дизайн и анализ экспериментов/`,
  INV-11 суммирует `git show --numstat` каждого коммита B01 только по файлам курса (C1).
  Процессный коммит 554f5bb и учётный eedab3c на INV-11 не влияют: в курсе они ничего не меняют.
  Значения ожидаемого объёма не менялись: 24 файла, 106 строк (added = deleted = N по таблице спеки).

Код изменённых помощников и тестов:

```python
def _b01_commits():
    """Коммиты B01 по теме (`B01:`), от старого к новому. Процессные коммиты
    без префикса (например 554f5bb) сюда не попадают."""
    log = _git("log", "--reverse", "--format=%H%x09%s").splitlines()
    commits = []
    for line in log:
        h, _, subj = line.partition("\t")
        if subj.startswith("B01:"):
            commits.append(h)
    if not commits:
        pytest.fail("нет коммита B01 (тема начинается с 'B01:')")
    return commits
```

```python
def _b01_base():
    """База A: родитель самого раннего коммита B01 (d57a36f)."""
    return _git("rev-parse", f"{_b01_commits()[0]}^").strip()
```

```python
def _b01_files(commit_list=None):
    """Объединение файлов, затронутых каждым коммитом B01 (`git show` по отдельности)."""
    files = set()
    for h in commit_list or _b01_commits():
        files.update(_git("show", "--name-only", "--no-renames", "--format=", h).splitlines())
    return sorted(files)
```

```python
ALLOWED_PATTERNS = (re.compile(r"^reports/.+-B01\.md$"), re.compile(r"^tests/.+"))
```

```python
def _allowed_path(p):
    return p in ALLOWED_FILES or any(r.match(p) for r in ALLOWED_PATTERNS)
```

```python
def test_inv_8_only_allowed_files():
    """INV-8: git diff A..B (только коммиты B01) содержит только разрешённые файлы."""
    commits = _b01_commits()
    changed = _b01_files(commits)
    bad = [f for f in changed if not _allowed_path(f)]
    print(f"[info] коммиты B01: {[c[:7] for c in commits]}; объединение файлов: {len(changed)}")
    assert not bad, f"файлы вне разрешённого набора: {bad}"
```

```python
def _nb_changed_list():
    names = [f for f in _b01_files() if f.startswith(C1_NAME + "/")]
    return [n for n in names if n.endswith(".ipynb")]
```

```python
@pytest.mark.parametrize("rel", _nb_list_safe(), ids=lambda x: Path(x).name)
def test_inv_10_only_source_changed(rel):
    """INV-10: ноутбук отличается от базы только в source (cell_type, outputs, metadata,
    execution_count, id, верхнеуровневые metadata/nbformat неизменны; число ячеек то же)."""
    base = _b01_base()  # база A; новая версия — из рабочего дерева
    old = json.loads(_git("show", f"{base}:{rel}"))
    new = nb_load(ROOT / rel)
    assert len(old["cells"]) == len(new["cells"]), "число ячеек изменилось"
    diffs = []
    for i, (a, b) in enumerate(zip(old["cells"], new["cells"])):
        for key in ("cell_type", "outputs", "metadata", "execution_count", "id"):
            if (key in a or key in b) and a.get(key) != b.get(key):
                diffs.append(f"ячейка {i}: поле {key} изменилось")
    for key in ("metadata", "nbformat", "nbformat_minor"):
        if old.get(key) != new.get(key):
            diffs.append(f"верхний уровень {key} изменился")
    assert not diffs, "\n".join(diffs)
```

```python
def test_inv_11_diff_volume():
    """INV-11: numstat по занятиям Курса I совпадает с таблицей: added == deleted == N,
    набор файлов тот же (24 файла, 106 строк)."""
    # Сумма numstat по каждому коммиту B01, только файлы курса (C1).
    per_file = {}
    for h in _b01_commits():
        out = _git("show", "--numstat", "--no-renames", "--format=", h, "--", C1_NAME)
        for line in out.splitlines():
            add, dele, path = line.split("\t")
            a, d = per_file.get(path, (0, 0))
            per_file[path] = (a + int(add), d + int(dele))
    got = {}
    for path, (a, d) in per_file.items():
        rel = path[len(C1_NAME) + 1:]
        parts = rel.split("/", 1)
        key = (_prefix_of_folder(parts[0]), parts[1] if len(parts) > 1 else parts[0])
        got[key] = (str(a), str(d))
    problems = []
    for key, n in EXPECTED_N.items():
        if key not in got:
            problems.append(f"нет в диффе: {key}")
            continue
        a, d = got[key]
        if not (a == d == str(n)):
            problems.append(f"{key}: added={a} deleted={d}, ожидалось {n}")
    for key in got:
        if key not in EXPECTED_N:
            problems.append(f"лишний файл в диффе: {key}")
    total = sum(int(v[0]) + int(v[1]) for v in got.values())
    print(f"[info] файлов в диффе Курса I: {len(got)}, сумма added+deleted: {total}")
    assert not problems, "\n".join(problems)
```

Лог (`pytest tests/test_B01.py -v -s -k "inv_8 or inv_10 or inv_11"`):
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3
rootdir: /root/Hypothesis-Testing-Course
collecting ... collected 388 items / 366 deselected / 22 selected

tests/test_B01.py::test_inv_8_only_allowed_files [info] коммиты B01: ['f4e96fb', 'eedab3c']; объединение файлов: 35
PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb0] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb1] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb2] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb3] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb4] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb5] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb6] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb7] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb8] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb9] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb10] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb11] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb12] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb13] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb14] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[lecture.ipynb15] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[practice.ipynb0] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[practice.ipynb1] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[practice.ipynb2] PASSED
tests/test_B01.py::test_inv_10_only_source_changed[practice.ipynb3] PASSED
tests/test_B01.py::test_inv_11_diff_volume [info] файлов в диффе Курса I: 24, сумма added+deleted: 212
PASSED

====================== 22 passed, 366 deselected in 2.09s ======================
```

Полный прогон `pytest tests/test_B01.py -q` после исправления: 386 passed, 2 skipped (пропуски — те же два, что описаны выше).
