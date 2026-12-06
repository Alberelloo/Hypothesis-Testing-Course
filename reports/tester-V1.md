# Тест-отчёт V1

Задача: alt у растровых выводов ноутбуков на сайте (`specs/V1.md`, с «Ревизией 1»). Коммит реализации: `4ab8e34`.
BASE для детекторов: `79f756b` (родитель первого коммита «V1:»). Тесты: `tests/test_V1.py`.

## Сводка
- Инвариантов в спеке: 6 (INV-1…INV-6)
- Покрыто тестами: 6 из 6 (всего тестов в файле: 19, из них slow: 2)
- Прошло / упало: 18 / 1
- Вердикт тестера: SOME_FAIL
- Итог по инвариантам: INV-1 PASS, INV-2 FAIL, INV-3 PASS, INV-4 PASS, INV-5 PASS, INV-6 PASS

Упал `test_inv_2_alt_count_and_format_on_corpus`: счёт растровых выводов совпадает (195 из 195), но в трёх alt есть символы, которые INV-2 запрещает (`\` в l08, `>` в l13 и l17). Подробности в разделе INV-2.

## По инвариантам

### INV-1: модуль `site/img_alt.py` и подключение хука
- Проверка по спеке: Модуль импортируется без mkdocs и содержит 4 функции; в `mkdocs.yml` есть `hooks:` и `  - hooks/img_alt.py` между `plugins:` и `nav:`; копия `hooks/img_alt.py` побайтно равна `site/img_alt.py`. Детектор: на BASE строки `hooks:` нет.
- Тест: `tests/test_V1.py::test_inv_1_module_has_four_functions_and_no_mkdocs_import` — PASSED
- Тест: `tests/test_V1.py::test_inv_1_mkdocs_yml_hook_section_position` — PASSED
- Тест: `tests/test_V1.py::test_inv_1_hook_copy_is_byte_identical` — PASSED
- Тест: `tests/test_V1.py::test_inv_1_detector_base_has_no_hook` — PASSED
- Статус INV-1: **PASS**

#### `test_inv_1_module_has_four_functions_and_no_mkdocs_import` — PASSED
Код теста (функция целиком; общие помощники и константы — в разделе «Общие помощники» ниже):
```python
def test_inv_1_module_has_four_functions_and_no_mkdocs_import():
    """INV-1: site/img_alt.py содержит 4 функции и импортируется без mkdocs (stdlib на верхнем уровне)."""
    code = (
        "import importlib.util, sys\n"
        f"s = importlib.util.spec_from_file_location('m', r'{IMG_PATH}')\n"
        "m = importlib.util.module_from_spec(s); s.loader.exec_module(m)\n"
        "names = ['clean_text', 'figure_alts', 'add_alts', 'on_post_page']\n"
        "missing = [n for n in names if not callable(getattr(m, n, None))]\n"
        "print('missing', missing); print('mkdocs_loaded', 'mkdocs' in sys.modules)\n"
        "assert not missing and 'mkdocs' not in sys.modules\n"
    )
    r = subprocess.run([sys.executable, "-I", "-c", code], cwd=str(ROOT), capture_output=True, text=True,
                       encoding="utf-8", stdin=subprocess.DEVNULL, timeout=120)
    print(r.stdout, r.stderr)
    assert r.returncode == 0, r.stderr
```
Лог:
```
PASSED tests/test_V1.py::test_inv_1_module_has_four_functions_and_no_mkdocs_import
__________ test_inv_1_module_has_four_functions_and_no_mkdocs_import ___________
----------------------------- Captured stdout call -----------------------------
missing []
mkdocs_loaded False
```

#### `test_inv_1_mkdocs_yml_hook_section_position` — PASSED
Код теста (функция целиком; общие помощники и константы — в разделе «Общие помощники» ниже):
```python
def test_inv_1_mkdocs_yml_hook_section_position(built_site_ok):
    """INV-1: в built_site.out/mkdocs.yml строки `hooks:` и `  - hooks/img_alt.py`, порядок plugins < hooks < nav."""
    cfg = (built_site_ok.out / "mkdocs.yml").read_text(encoding="utf-8")
    print("hooks-секция:", [l for l in cfg.splitlines() if l.startswith("hooks") or l.startswith("  - hooks")])
    probs = _cfg_hook_problems(cfg)
    assert not probs, probs
```
Лог:
```
PASSED tests/test_V1.py::test_inv_1_mkdocs_yml_hook_section_position
_________________ test_inv_1_mkdocs_yml_hook_section_position __________________
----------------------------- Captured stdout call -----------------------------
hooks-секция: ['hooks:', '  - hooks/img_alt.py']
```

#### `test_inv_1_hook_copy_is_byte_identical` — PASSED
Код теста (функция целиком; общие помощники и константы — в разделе «Общие помощники» ниже):
```python
def test_inv_1_hook_copy_is_byte_identical(built_site_ok):
    """INV-1: built_site.out/hooks/img_alt.py побайтно равен site/img_alt.py."""
    copy_p = Path(built_site_ok.out) / "hooks" / "img_alt.py"
    assert copy_p.is_file(), "нет hooks/img_alt.py в сборке"
    a, b = copy_p.read_bytes(), IMG_PATH.read_bytes()
    print(f"размер копии {len(a)} байт, исходника {len(b)} байт")
    assert a == b
```
Лог:
```
PASSED tests/test_V1.py::test_inv_1_hook_copy_is_byte_identical
____________________ test_inv_1_hook_copy_is_byte_identical ____________________
----------------------------- Captured stdout call -----------------------------
размер копии 5975 байт, исходника 5975 байт
```

#### `test_inv_1_detector_base_has_no_hook` — PASSED
Код теста (функция целиком; общие помощники и константы — в разделе «Общие помощники» ниже):
```python
def test_inv_1_detector_base_has_no_hook(base_build):
    """INV-1 детектор: на BASE (79f756b) строки `hooks:` нет -> проверка подключения краснеет (тест проходит, если это так)."""
    cfg = (base_build.out / "mkdocs.yml").read_text(encoding="utf-8")
    probs = _cfg_hook_problems(cfg)
    print("проблемы на BASE:", probs)
    assert "hooks:" not in cfg.splitlines()
    assert probs, "детектор не краснеет на BASE"
```
Лог:
```
PASSED tests/test_V1.py::test_inv_1_detector_base_has_no_hook
_____________________ test_inv_1_detector_base_has_no_hook _____________________
----------------------------- Captured stdout call -----------------------------
проблемы на BASE: ["строк 'hooks:' должна быть ровно одна, найдено 0"]
```

### INV-2: alt есть у каждого растрового вывода, формат корректен
- Проверка по спеке: На корпусе Курса I число alt равно независимому счёту растровых выводов (приоритет nbconvert по спеке); каждый alt непуст, core ≤ 150, без символов `$`, `\`, `**`, обратного апострофа, `](`, `<`, `>`, перевода строки; не начинается с `#`. Детектор: мутированный абзац `**Видно**, что $\alpha$ [растёт](x.md).` даёт точно `Видно, что α растёт.`; мутант таблицы символов краснит проверку.
- Тест: `tests/test_V1.py::test_inv_2_alt_count_and_format_on_corpus` — FAILED
- Тест: `tests/test_V1.py::test_inv_2_corpus_total_is_195` — PASSED
- Тест: `tests/test_V1.py::test_inv_2_detector_mutated_paragraph_gives_exact_alt` — PASSED
- Тест: `tests/test_V1.py::test_inv_2_detector_mutant_alpha_table_is_caught` — PASSED
- Статус INV-2: **FAIL**

#### `test_inv_2_alt_count_and_format_on_corpus` — FAILED
Код теста (функция целиком; общие помощники и константы — в разделе «Общие помощники» ниже):
```python
def test_inv_2_alt_count_and_format_on_corpus(corpus):
    """INV-2: на корпусе Курса I число alt = независимому счёту растровых выводов; у каждого формат корректен."""
    img = _img()
    total, problems = 0, []
    for p, cells in corpus:
        total += sum(n for _, n in raster_slots(cells))
        problems += [f"{p.name}: {x}" for x in inv2_problems(img.figure_alts, cells)]
    print(f"[info] V1 INV-2: растровых выводов по Курсу I (свой счёт) = {total}; ожидание спеки 195")
    assert not problems, "\n".join(problems[:40])
```
Лог:
```
FAILED tests/test_V1.py::test_inv_2_alt_count_and_format_on_corpus
__________________ test_inv_2_alt_count_and_format_on_corpus ___________________

corpus = [(PosixPath('/tmp/pytest-of-root/pytest-6358/site0/site_build/docs/course-1/l01.ipynb'), [{'cell_type': 'markdown', 'i...S = 400_000, 70\n', "LOG_START = pd.Timestamp('2026-01-05')  # понедельник\n", ...], 'id': 'cell005', ...}, ...]), ...]

    def test_inv_2_alt_count_and_format_on_corpus(corpus):
        """INV-2: на корпусе Курса I число alt = независимому счёту растровых выводов; у каждого формат корректен."""
        img = _img()
        total, problems = 0, []
        for p, cells in corpus:
            total += sum(n for _, n in raster_slots(cells))
            problems += [f"{p.name}: {x}" for x in inv2_problems(img.figure_alts, cells)]
        print(f"[info] V1 INV-2: растровых выводов по Курсу I (свой счёт) = {total}; ожидание спеки 195")
>       assert not problems, "\n".join(problems[:40])
E       AssertionError: l08.ipynb: 'Шаг 0. Исходное пересечение H\\1,2,3,4\\': содержит '\\'
E         l13.ipynb: 'Истинный RPV здесь одинаков, но в этом запуске 94% HDI для B лежит чуть выше 0: аплифт 4.4%, P(> 0) = 0.98.': содержит '>'
E         l17.ipynb: 'id > медианы сравнивает новых со старыми: разница −0.31 при нулевом эффекте. id % 2 делит ровно пополам, но на самом деле сравнивает iOS с Android…': содержит '>'
E       assert not ["l08.ipynb: 'Шаг 0. Исходное пересечение H\\\\1,2,3,4\\\\': содержит '\\\\'", "l13.ipynb: 'Истинный RPV здесь одинаков, но в этом запуске 94% HDI для B лежит чуть выше 0: аплифт 4.4%, P(> 0) = 0.98.': содержит '>'", "l17.ipynb: 'id > медианы сравнивает новых со старыми: разница −0.31 при нулевом эффекте. id % 2 делит ровно пополам, но на самом деле сравнивает iOS с Android…': содержит '>'"]

tests/test_V1.py:500: AssertionError
----------------------------- Captured stdout call -----------------------------
[info] V1 INV-2: растровых выводов по Курсу I (свой счёт) = 195; ожидание спеки 195
```

#### `test_inv_2_corpus_total_is_195` — PASSED
Код теста (функция целиком; общие помощники и константы — в разделе «Общие помощники» ниже):
```python
def test_inv_2_corpus_total_is_195(corpus):
    """INV-2 (ожидание): растровых выводов в Курсе I 195 (аудит и спека); при расхождении см. test_inv_2_alt_count."""
    total = sum(n for _, cells in corpus for _, n in raster_slots(cells))
    print(f"[info] растровых выводов = {total}")
    assert total == 195, f"свой счёт {total} != 195"
```
Лог:
```
PASSED tests/test_V1.py::test_inv_2_corpus_total_is_195
________________________ test_inv_2_corpus_total_is_195 ________________________
----------------------------- Captured stdout call -----------------------------
[info] растровых выводов = 195
```

#### `test_inv_2_detector_mutated_paragraph_gives_exact_alt` — PASSED
Код теста (функция целиком; общие помощники и константы — в разделе «Общие помощники» ниже):
```python
def test_inv_2_detector_mutated_paragraph_gives_exact_alt(corpus, tmp_path):
    """INV-2 детектор: абзац заменён на «**Видно**, что $\\alpha$ [растёт](x.md).» -> alt «Видно, что α растёт.»."""
    hit = _pick_slot(corpus, lambda n, ok, para: n == 1 and ok)
    assert hit, "нет ячейки с одним выводом и абзацем после неё"
    item, i, n, j, pos = hit
    cells = _mutate_cell(item, j, MUT_PARA, tmp_path)
    print(f"ноутбук {item[0].name}, ячейка {i}, markdown-абзац {j}")
    _check_mutated_paragraph(_img(), cells, i, pos, MUT_EXPECT)
```
Лог:
```
PASSED tests/test_V1.py::test_inv_2_detector_mutated_paragraph_gives_exact_alt
____________ test_inv_2_detector_mutated_paragraph_gives_exact_alt _____________
----------------------------- Captured stdout call -----------------------------
ноутбук l01.ipynb, ячейка 40, markdown-абзац 41
```

#### `test_inv_2_detector_mutant_alpha_table_is_caught` — PASSED
Код теста (функция целиком; общие помощники и константы — в разделе «Общие помощники» ниже):
```python
def test_inv_2_detector_mutant_alpha_table_is_caught(corpus, tmp_path):
    """INV-2 мутант: таблица символов без alpha -> тот же детектор краснеет (проверка чувствительна)."""
    mut = _mutant(tmp_path, "'alpha': 'α'", "'alpha': ''", "m_alpha")
    hit = _pick_slot(corpus, lambda n, ok, para: n == 1 and ok)
    item, i, n, j, pos = hit
    cells = _mutate_cell(item, j, MUT_PARA, tmp_path)
    with pytest.raises(AssertionError) as e:
        _check_mutated_paragraph(mut, cells, i, pos, MUT_EXPECT)
    print("мутант поймал:", str(e.value)[:200])
```
Лог:
```
PASSED tests/test_V1.py::test_inv_2_detector_mutant_alpha_table_is_caught
_______________ test_inv_2_detector_mutant_alpha_table_is_caught _______________
----------------------------- Captured stdout call -----------------------------
мутант поймал: ячейка 40: alt='Видно, что растёт.', ожидался 'Видно, что α растёт.'
assert 'Видно, что растёт.' == 'Видно, что α растёт.'
  
  - Видно, что α растёт.
  ?           --
  + Видно, что растёт.
```

### INV-3: alt берётся из правильного источника (абзац или заголовок)
- Проверка по спеке: Если абзац пригоден по правилу 1 (и даёт непустой текст), кириллица alt — подстрока кириллицы абзаца; иначе alt = «Рисунок: » + кириллица ближайшего заголовка выше; суффиксы «(рисунок k из n)» по порядку. Детектор: абзац начинается с `## ` -> alt «Рисунок: …»; мутант без префикса краснит проверку.
- Тест: `tests/test_V1.py::test_inv_3_alt_source_on_corpus` — PASSED
- Тест: `tests/test_V1.py::test_inv_3_detector_paragraph_starts_with_heading_gives_figure_heading_alt` — PASSED
- Тест: `tests/test_V1.py::test_inv_3_mutant_without_figure_prefix_is_caught` — PASSED
- Статус INV-3: **PASS**

#### `test_inv_3_alt_source_on_corpus` — PASSED
Код теста (функция целиком; общие помощники и константы — в разделе «Общие помощники» ниже):
```python
def test_inv_3_alt_source_on_corpus(corpus):
    """INV-3: абзац пригоден -> кириллица alt есть подстрокой абзаца; иначе «Рисунок: » + заголовок выше; суффиксы по порядку."""
    img = _img()
    total, paragraph_n, heading_n, problems = 0, 0, 0, []
    for p, cells in corpus:
        for i, n in raster_slots(cells):
            ok, _, _ = para_rule(cells, i)
            total += n
            if ok:
                paragraph_n += n
            else:
                heading_n += n
        problems += [f"{p.name}: {x}" for x in inv3_problems(img.figure_alts, cells)]
    print(f"[info] V1 INV-3: выводов {total}; правило 1 пригодно (абзац-кандидат) {paragraph_n}, иначе {heading_n}")
    no_letters = [(p.name, a) for p, cells in corpus for a in img.figure_alts(cells) if not cyr(SUF_CAP.sub("", a))]
    print(f"[observation] alt без кириллицы (литера INV-3 их не проверяет): {no_letters}")
    assert not problems, "\n".join(problems[:40])
```
Лог:
```
PASSED tests/test_V1.py::test_inv_3_alt_source_on_corpus
_______________________ test_inv_3_alt_source_on_corpus ________________________
----------------------------- Captured stdout call -----------------------------
[info] V1 INV-3: выводов 195; правило 1 пригодно (абзац-кандидат) 142, иначе 53
[observation] alt без кириллицы (литера INV-3 их не проверяет): [('l13.ipynb', '_'), ('l13.ipynb', '_')]
__ test_inv_3_detector_paragraph_starts_with_heading_gives_figure_heading_alt __
----------------------------- Captured stdout call -----------------------------
ячейка 40: alt='Рисунок: Эмпирическая Функция Распределения (ЭФР)'
```

#### `test_inv_3_detector_paragraph_starts_with_heading_gives_figure_heading_alt` — PASSED
Код теста (функция целиком; общие помощники и константы — в разделе «Общие помощники» ниже):
```python
def test_inv_3_detector_paragraph_starts_with_heading_gives_figure_heading_alt(corpus, tmp_path):
    """INV-3 детектор: абзац после графика начинается с «## » -> alt начинается с «Рисунок: », хвост = заголовок."""
    hit = _pick_slot(corpus, lambda n, ok, para: n == 1 and ok)
    item, i, n, j, pos = hit
    cells = _mutate_cell(item, j, MUT_HEAD, tmp_path)
    alt = _img().figure_alts(cells)[pos]
    print(f"ячейка {i}: alt={alt!r}")
    assert alt.startswith("Рисунок: "), alt
    assert inv3_problems(_img().figure_alts, cells) == []
    assert cyr(alt[len("Рисунок: "):]) == cyr(nearest_heading(cells, i))
```
Лог:
```
PASSED tests/test_V1.py::test_inv_3_detector_paragraph_starts_with_heading_gives_figure_heading_alt
```

#### `test_inv_3_mutant_without_figure_prefix_is_caught` — PASSED
Код теста (функция целиком; общие помощники и константы — в разделе «Общие помощники» ниже):
```python
def test_inv_3_mutant_without_figure_prefix_is_caught(corpus, tmp_path):
    """INV-3 мутант: заголовочный alt без «Рисунок: » -> проверка на корпусе краснеет."""
    mut = _mutant(tmp_path, "return 'Рисунок: ' + clean_text(h)", "return clean_text(h)", "m_prefix")
    probs = []
    for _, cells in corpus:
        probs += inv3_problems(mut.figure_alts, cells)
    print(f"мутант: проблем {len(probs)}, первая: {probs[:1]}")
    assert probs, "мутант не пойман"
```
Лог:
```
PASSED tests/test_V1.py::test_inv_3_mutant_without_figure_prefix_is_caught
______________ test_inv_3_mutant_without_figure_prefix_is_caught _______________
----------------------------- Captured stdout call -----------------------------
мутант: проблем 53, первая: ["ячейка 9: ожидался заголовок («Рисунок: »), alt='Дискретные и Непрерывные переменные'"]
```

### INV-4: поведение `add_alts` (синтетический HTML, Ревизия 1 R1-3)
- Проверка по спеке: Синтетический HTML по образцу Ревизии 1: (а) замена заглушки побайтно; (а′) вставка alt после `<img` без атрибута; (б) markdown-`<img>` вне вывода не меняется; (в) экранирование `a"b&c<d`; (г) 2 вывода и 1 alt -> ValueError с числами; (д) непрозрачный `alt="Схема A"` не меняется и расходует позицию, пустой `alt=""` получает alt; (е) div с `tabindex` находится. Мутанты (регэксп без `\s*`, заглушка не заменяется, `quote=False`) краснеют.
- Тест: `tests/test_V1.py::test_inv_4_add_alts_behaviour` — PASSED
- Тест: `tests/test_V1.py::test_inv_4_mutant_regex_without_whitespace_is_caught` — PASSED
- Тест: `tests/test_V1.py::test_inv_4_mutant_stub_not_replaced_is_caught` — PASSED
- Тест: `tests/test_V1.py::test_inv_4_mutant_quote_false_is_caught` — PASSED
- Статус INV-4: **PASS**

#### `test_inv_4_add_alts_behaviour` — PASSED
Код теста (функция целиком; общие помощники и константы — в разделе «Общие помощники» ниже):
```python
def test_inv_4_add_alts_behaviour():
    """INV-4: add_alts на синтетическом HTML по образцу Ревизии 1: (а)…(е)."""
    _inv4_assert(_img())
```
Лог:
```
PASSED tests/test_V1.py::test_inv_4_add_alts_behaviour
```

#### `test_inv_4_mutant_regex_without_whitespace_is_caught` — PASSED
Код теста (функция целиком; общие помощники и константы — в разделе «Общие помощники» ниже):
```python
def test_inv_4_mutant_regex_without_whitespace_is_caught(tmp_path):
    """INV-4 мутант: регэксп без \\s* между <div> и <img> -> (а) краснеет."""
    mut = _mutant(tmp_path, r">\s*(<img", ">(<img", "m_ws")
    with pytest.raises((AssertionError, ValueError)):
        _inv4_assert(mut)
```
Лог:
```
PASSED tests/test_V1.py::test_inv_4_mutant_regex_without_whitespace_is_caught
```

#### `test_inv_4_mutant_stub_not_replaced_is_caught` — PASSED
Код теста (функция целиком; общие помощники и константы — в разделе «Общие помощники» ниже):
```python
def test_inv_4_mutant_stub_not_replaced_is_caught(tmp_path):
    """INV-4 мутант: заглушка не заменяется -> (а) краснеет."""
    mut = _mutant(tmp_path, "if cur == '' or cur == STUB:", "if False:", "m_stub")
    with pytest.raises((AssertionError, ValueError)):
        _inv4_assert(mut)
```
Лог:
```
PASSED tests/test_V1.py::test_inv_4_mutant_stub_not_replaced_is_caught
```

#### `test_inv_4_mutant_quote_false_is_caught` — PASSED
Код теста (функция целиком; общие помощники и константы — в разделе «Общие помощники» ниже):
```python
def test_inv_4_mutant_quote_false_is_caught(tmp_path):
    """INV-4 мутант: html.escape(quote=False) -> (в) краснеет."""
    mut = _mutant(tmp_path, "esc = html.escape(alt, quote=True)", "esc = html.escape(alt, quote=False)", "m_quote")
    with pytest.raises((AssertionError, ValueError)):
        _inv4_assert(mut)
```
Лог:
```
PASSED tests/test_V1.py::test_inv_4_mutant_quote_false_is_caught
```

### INV-5: на реальном HTML у выводов есть alt (slow)
- Проверка по спеке: Реальный `mkdocs build` сборки HEAD во временной папке (код 0, без PluginError). Для каждой страницы с выводами `<img>` внутри `jp-RenderedImage` совпадают по числу и по порядку с `figure_alts`; заглушек и пустых alt нет. Детектор (slow): BASE `79f756b` в worktree — все 195 выводов с заглушкой.
- Тест: `tests/test_V1.py::test_inv_5_mkdocs_build_every_raster_has_figure_alt` — PASSED
- Тест: `tests/test_V1.py::test_inv_5_detector_base_all_outputs_stub` — PASSED
- Статус INV-5: **PASS**

#### `test_inv_5_mkdocs_build_every_raster_has_figure_alt` — PASSED
Код теста (функция целиком; общие помощники и константы — в разделе «Общие помощники» ниже):
```python
@pytest.mark.slow
def test_inv_5_mkdocs_build_every_raster_has_figure_alt(head_mk, corpus):
    """INV-5: mkdocs build HEAD (хук подключён), код 0, без PluginError; alt каждого вывода = figure_alts[k]; заглушек 0."""
    r = head_mk.proc
    print(f"mkdocs rc={r.returncode}")
    assert r.returncode == 0, r.stderr[-3000:]
    assert "PluginError" not in r.stderr
    n_img, stubs, empties = _stub_stats(head_mk.dest)
    print(f"[info] V1 INV-5: выводов в HTML = {n_img}, alt-заглушек = {stubs}, пустых alt = {empties} (ожидание 195, 0, 0)")
    probs = _inv5_problems(head_mk.dest, corpus, _img().figure_alts)
    assert not probs, "\n".join(probs[:40])
    assert stubs == 0 and empties == 0
```
Лог:
```
PASSED tests/test_V1.py::test_inv_5_mkdocs_build_every_raster_has_figure_alt
_____________ test_inv_5_mkdocs_build_every_raster_has_figure_alt ______________
----------------------------- Captured stdout call -----------------------------
mkdocs rc=0
[info] V1 INV-5: выводов в HTML = 195, alt-заглушек = 0, пустых alt = 0 (ожидание 195, 0, 0)
```

#### `test_inv_5_detector_base_all_outputs_stub` — PASSED
Код теста (функция целиком; общие помощники и константы — в разделе «Общие помощники» ниже):
```python
@pytest.mark.slow
def test_inv_5_detector_base_all_outputs_stub(base_mk, base_build, corpus, tmp_path):
    """INV-5 детектор: на BASE (79f756b) все растровые выводы имеют заглушку; проверка «0 заглушек» на BASE краснеет."""
    r = base_mk.proc
    assert r.returncode == 0, r.stderr[-3000:]
    base_corpus = [(p, json.loads(p.read_text(encoding="utf-8"))["cells"])
                   for p in sorted(Path(base_build.out).glob("docs/course-*/*.ipynb"))]
    own = sum(n for _, cells in base_corpus for _, n in raster_slots(cells))
    n_img, stubs, empties = _stub_stats(base_mk.dest)
    print(f"[info] BASE: выводов в HTML = {n_img}, свой счёт = {own}, заглушек = {stubs}, пустых = {empties}")
    assert n_img == own, "число выводов на BASE не совпало со своим счётом"
    assert stubs == own, "на BASE ожидались заглушки у всех выводов"
    assert stubs != 0 and stubs + empties > 0, "проверка «0 заглушек» на BASE должна быть красной"
```
Лог:
```
PASSED tests/test_V1.py::test_inv_5_detector_base_all_outputs_stub
__________________ test_inv_5_detector_base_all_outputs_stub ___________________
----------------------------- Captured stdout call -----------------------------
[info] BASE: выводов в HTML = 195, свой счёт = 195, заглушек = 195, пустых = 0
```

### INV-6: границы задачи (белый список коммитов «V1:»)
- Проверка по спеке: Объединение файлов коммитов с темой «V1:» входит в белый список задачи (включая `docs/VISUAL-AUDIT.md` по R1-4); `*.ipynb` нет. Детектор: белый список отвергает ноутбук и посторонний файл.
- Тест: `tests/test_V1.py::test_inv_6_v1_commits_touch_only_allowed_files` — PASSED
- Тест: `tests/test_V1.py::test_inv_6_detector_whitelist_rejects_notebook_and_extra_file` — PASSED
- Статус INV-6: **PASS**

#### `test_inv_6_v1_commits_touch_only_allowed_files` — PASSED
Код теста (функция целиком; общие помощники и константы — в разделе «Общие помощники» ниже):
```python
def test_inv_6_v1_commits_touch_only_allowed_files():
    """INV-6: объединение файлов коммитов «V1:» входит в белый список; *.ipynb нет."""
    commits = _v1_commits()
    assert commits, "нет коммитов «V1:»"
    files = set()
    for h in commits:
        files |= set(_git("diff-tree", "--no-commit-id", "--name-only", "-r", "--root", h).splitlines())
    bad = _outside_whitelist(sorted(files))
    print(f"коммитов «V1:»: {len(commits)}; файлов: {sorted(files)}; вне белого списка: {bad}")
    assert not bad, bad
```
Лог:
```
PASSED tests/test_V1.py::test_inv_6_v1_commits_touch_only_allowed_files
________________ test_inv_6_v1_commits_touch_only_allowed_files ________________
----------------------------- Captured stdout call -----------------------------
коммитов «V1:»: 1; файлов: ['IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md', 'docs/VISUAL-AUDIT.md', 'docs/decisions/0030-site-output-alt.md', 'reports/coder-V1.md', 'site/build_site.py', 'site/img_alt.py']; вне белого списка: []
```

#### `test_inv_6_detector_whitelist_rejects_notebook_and_extra_file` — PASSED
Код теста (функция целиком; общие помощники и константы — в разделе «Общие помощники» ниже):
```python
def test_inv_6_detector_whitelist_rejects_notebook_and_extra_file():
    """INV-6 детектор: белый список отвергает ноутбук курса и посторонний файл (проверка не пустая)."""
    bad = _outside_whitelist(["1. Дизайн и анализ экспериментов/10. Futility-анализ/lecture.ipynb", "site/requirements.txt"])
    print("отвергнуто:", bad)
    assert len(bad) == 2
```
Лог:
```
PASSED tests/test_V1.py::test_inv_6_detector_whitelist_rejects_notebook_and_extra_file
________ test_inv_6_detector_whitelist_rejects_notebook_and_extra_file _________
----------------------------- Captured stdout call -----------------------------
отвергнуто: ['1. Дизайн и анализ экспериментов/10. Futility-анализ/lecture.ipynb', 'site/requirements.txt']
```

## Общие помощники и константы (`tests/test_V1.py`, полностью)
Каждый тест выше использует эти определения. Порядок — как в файле.
```python
TESTS = Path(__file__).resolve().parent

IMG_PATH = ROOT / "site" / "img_alt.py"

STUB = "No description has been provided for this image"  # независимая копия литерала заглушки nbconvert

PRIORITY = ["application/vnd.jupyter.widget-view+json", "application/javascript", "text/html",
            "text/markdown", "image/svg+xml", "text/vnd.mermaid", "text/latex", "image/png", "image/jpeg",
            "text/plain"]

RASTER = ("image/png", "image/jpeg")

SKIP_PREFIX = ("#", "|", "<", "$$", "```", "![")

HEAD_RX = re.compile(r"^#{1,6}\s+(.*)$", re.M)

SUF_RX = re.compile(r"\s\(рисунок \d+ из \d+\)$")

SUF_CAP = re.compile(r" \(рисунок (\d+) из (\d+)\)$")

CYR_NOT = re.compile(r"[^а-яё]")

FORBID = ("$", "\\", "**", "`", "](", "<", ">", "\n")

def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def _img():
    return _load(IMG_PATH, "img_alt_under_test")

def _git(*args, cwd=ROOT):
    r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=str(cwd), stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr}")
    return r.stdout.strip()

def _v1_commits():
    out = []
    for line in _git("log", "--reverse", "--format=%H%x1f%s").splitlines():
        h, subj = line.split("\x1f", 1)
        if subj.startswith("V1:"):
            out.append(h)
    return out

def _rev_base():
    env = os.environ.get("V1_BASE")
    if env:
        return _git("rev-parse", "--verify", env + "^{commit}")
    commits = _v1_commits()
    if not commits:
        pytest.skip("нет коммитов с темой «V1:», BASE не определён")
    return _git("rev-parse", commits[0] + "^")

@pytest.fixture(scope="session")
def built_site_ok(built_site):
    assert built_site.proc.returncode == 0, built_site.proc.stderr
    return built_site

@pytest.fixture(scope="module")
def corpus(built_site_ok):
    """Все docs-ноутбуки собранного сайта Курса I: [(путь, cells)]."""
    paths = sorted(Path(built_site_ok.out).glob("docs/course-*/*.ipynb"))
    assert paths, "в сборке нет docs-ноутбуков"
    return [(p, json.loads(p.read_text(encoding="utf-8"))["cells"]) for p in paths]

@pytest.fixture(scope="module")
def base_wt(tmp_path_factory):
    holder = tmp_path_factory.mktemp("v1base")
    wt = holder / "wt"
    _git("worktree", "add", "--detach", str(wt), _rev_base())
    try:
        yield wt
    finally:
        subprocess.run(["git", "worktree", "remove", "--force", str(wt)], cwd=str(ROOT), capture_output=True,
                       text=True, stdin=subprocess.DEVNULL)
        subprocess.run(["git", "worktree", "prune"], cwd=str(ROOT), capture_output=True, text=True,
                       stdin=subprocess.DEVNULL)

@pytest.fixture(scope="module")
def base_build(base_wt):
    """Сборка BASE в worktree (dest=None: результат в worktree/site_build)."""
    b = build_site(base_wt)
    assert b.proc.returncode == 0, b.proc.stderr
    return b

def _mkdocs_exe():
    env = os.environ.get("V1_MKDOCS")
    if env:
        if Path(env).is_file():
            return env
        pytest.skip(f"V1_MKDOCS не указывает на файл: {env}")
    exe = ROOT / ".venv-site" / "bin" / "mkdocs"
    if exe.is_file():
        return str(exe)
    pytest.skip("mkdocs не найден: нет .venv-site/bin/mkdocs (задайте V1_MKDOCS или создайте .venv-site)")

def _mk_build(cfg_dir, dest, exe):
    return subprocess.run([exe, "build", "-f", str(Path(cfg_dir) / "mkdocs.yml"), "-d", str(dest)],
                          cwd=str(cfg_dir), stdin=subprocess.DEVNULL, capture_output=True, text=True,
                          encoding="utf-8", timeout=900)

@pytest.fixture(scope="module")
def head_mk(built_site_ok, tmp_path_factory):
    """`mkdocs build` сборки HEAD — один прогон на модуль (slow)."""
    exe = _mkdocs_exe()
    dest = tmp_path_factory.mktemp("v1head") / "site_out"
    return SimpleNamespace(proc=_mk_build(built_site_ok.out, dest, exe), dest=dest)

@pytest.fixture(scope="module")
def base_mk(base_build, tmp_path_factory):
    """`mkdocs build` сборки BASE — один прогон на модуль (slow, детектор)."""
    exe = _mkdocs_exe()
    dest = tmp_path_factory.mktemp("v1base_mk") / "site_out"
    return SimpleNamespace(proc=_mk_build(base_build.out, dest, exe), dest=dest)

def _src(cell):
    s = cell.get("source", "")
    return "".join(s) if isinstance(s, list) else s

def raster_count(cell):
    """Растровые выводы code-ячейки: первый ключ data по приоритету nbconvert из спеки — image/png|jpeg."""
    n = 0
    for o in cell.get("outputs", []):
        if o.get("output_type") not in ("display_data", "execute_result"):
            continue
        data = o.get("data", {})
        first = next((k for k in PRIORITY if k in data), None)
        if first in RASTER:
            n += 1
    return n

def raster_slots(cells):
    """[(индекс code-ячейки, число растровых выводов)] в порядке ячеек, только n >= 1."""
    return [(i, raster_count(c)) for i, c in enumerate(cells) if c.get("cell_type") == "code" and raster_count(c)]

def para_rule(cells, i):
    """Правило 1 спеки для code-ячейки i: (пригоден, абзац, индекс markdown-ячейки) или (False, None, None)."""
    for j in range(i + 1, len(cells)):
        c = cells[j]
        if c.get("cell_type") != "markdown":
            return False, None, None
        s = _src(c).strip()
        if s == "" or s.startswith("<details"):
            continue
        para = re.split(r"\n\s*\n", s, maxsplit=1)[0]
        return (not para.startswith(SKIP_PREFIX)), para, j
    return False, None, None

def nearest_heading(cells, i):
    """Последний заголовок в markdown-ячейках выше i, без {…} attr_list; None, если нет."""
    h = None
    for c in cells[:i]:
        if c.get("cell_type") == "markdown":
            found = HEAD_RX.findall(_src(c))
            if found:
                h = found[-1]
    return None if h is None else re.sub(r"\{[^{}]*\}", "", h)

def cyr(s):
    return CYR_NOT.sub("", s.lower())

def alt_format_problems(a):
    """INV-2: ограничения формата одного alt."""
    out = []
    core = SUF_RX.sub("", a)
    if not a.strip():
        out.append("пустой alt")
    if len(core) > 150:
        out.append(f"core длиной {len(core)} > 150")
    for t in FORBID:
        if t in a:
            out.append(f"содержит {t!r}")
    if a.startswith("#"):
        out.append("начинается с #")
    return out

def inv2_problems(figure_alts, cells):
    probs = []
    alts = figure_alts(cells)
    own = sum(n for _, n in raster_slots(cells))
    if len(alts) != own:
        probs.append(f"alt {len(alts)} != растровых выводов (свой счёт) {own}")
    for a in alts:
        probs += [f"{a!r}: {x}" for x in alt_format_problems(a)]
    return probs

def inv3_problems(figure_alts, cells):
    """INV-3: абзац (если пригоден по правилу 1 и даёт непустой текст) или «Рисунок: » + заголовок выше."""
    probs = []
    alts = figure_alts(cells)
    pos = 0
    for i, n in raster_slots(cells):
        ok, para, _ = para_rule(cells, i)
        head = nearest_heading(cells, i)
        for k in range(1, n + 1):
            if pos >= len(alts):
                return probs + [f"не хватает alt на ячейке {i}"]
            a = alts[pos]
            pos += 1
            m = SUF_CAP.search(a)
            if n > 1:
                if not m or int(m.group(1)) != k or int(m.group(2)) != n:
                    probs.append(f"ячейка {i}: суффикс {a!r}, ожидался (рисунок {k} из {n})")
            elif m:
                probs.append(f"ячейка {i}: лишний суффикс в {a!r}")
            core = SUF_CAP.sub("", a)
            if ok and not core.startswith("Рисунок: "):
                cc, cp = cyr(core), cyr(para)
                # литера INV-3: кириллица проверяется, только если она в core; без кириллицы проверка пуста
                # (такие alt выводятся как наблюдение в test_inv_3_alt_source_on_corpus, см. отчёт)
                if cc and cc not in cp:
                    probs.append(f"ячейка {i}: кириллица alt {cc!r} не подстрока абзаца")
            else:
                if not core.startswith("Рисунок: "):
                    probs.append(f"ячейка {i}: ожидался заголовок («Рисунок: »), alt={a!r}")
                elif head is None:
                    probs.append(f"ячейка {i}: нет заголовка выше")
                elif cyr(core[len("Рисунок: "):]) != cyr(head):
                    probs.append(f"ячейка {i}: кириллица хвоста {core!r} != заголовок {head!r}")
    return probs

BLK = ('<div class="jp-RenderedImage jp-OutputArea-output" tabindex="0">\n'
       '<img alt="{alt}" class="" src="data:image/png;base64,{b}">\n</div>\n')

BLK_NOALT = ('<div class="jp-RenderedImage jp-OutputArea-output" tabindex="0">\n'
             '<img src="data:image/png;base64,{b}" class="" width="300">\n</div>\n')

def _inv4_assert(m):
    """Бросает AssertionError/ValueError, если add_alts нарушает INV-4 (а)–(е)."""
    stub = BLK.format(alt=STUB, b="AAA")
    # (а) два вывода с заглушкой, два alt: заменяется только значение alt
    h = stub + BLK.format(alt=STUB, b="BBB")
    exp = h.replace(f'alt="{STUB}"', 'alt="Первый"', 1).replace(f'alt="{STUB}"', 'alt="Второй"', 1)
    got = m.add_alts(h, ["Первый", "Второй"])
    assert got == exp, f"(а) заглушки не заменены побайтно:\n{got}"
    # (а′) вывод без атрибута alt (порядок src … class): alt вставлен сразу после <img
    h = BLK_NOALT.format(b="CCC")
    got = m.add_alts(h, ["Три"])
    assert got == h.replace("<img src=", '<img alt="Три" src=', 1), f"(а′) alt не вставлен после <img:\n{got}"
    # (б) markdown-<img src="data:image/png…"> вне jp-RenderedImage не меняется
    md = '<img src="data:image/png;base64,ZZZ" alt="">\n'
    got = m.add_alts(md + stub, ["Четыре"])
    assert got == md + BLK.format(alt="Четыре", b="AAA"), f"(б) markdown-img тронут или вывод не заменён:\n{got}"
    # (в) экранирование: a"b&c<d -> a&quot;b&amp;c&lt;d
    got = m.add_alts(stub, ['a"b&c<d'])
    assert got == stub.replace(f'alt="{STUB}"', 'alt="a&quot;b&amp;c&lt;d"', 1), f"(в) экранирование:\n{got}"
    # (г) 2 вывода и 1 alt -> ValueError с числами
    try:
        m.add_alts(stub + BLK.format(alt=STUB, b="BBB"), ["один"])
    except ValueError as e:
        msg = str(e)
    else:
        raise AssertionError("(г) нет ValueError при 2 выводах и 1 alt")
    assert "2" in msg and "1" in msg, f"(г) в сообщении нет чисел: {msg!r}"
    # (д) тег с alt="Схема A" не меняется, позиция расходуется; тег с alt="" получает второй alt
    schema = BLK.format(alt="Схема A", b="AAA")
    empty = BLK.format(alt="", b="BBB")
    got = m.add_alts(schema + empty, ["Первый", "Второй"])
    assert got == schema + BLK.format(alt="Второй", b="BBB"), f"(д) непрозрачный alt перетёрт или позиция не расходуется:\n{got}"
    # (е) div с tabindex="0" находится: счёт 1 при одном выводе (регрессия на регэксп)
    tab_first = ('<div tabindex="0" class="jp-RenderedImage jp-OutputArea-output">\n'
                 f'<img alt="{STUB}" src="data:image/png;base64,DDD">\n</div>\n')
    got = m.add_alts(tab_first, ["Пять"])
    assert got == tab_first.replace(f'alt="{STUB}"', 'alt="Пять"', 1), f"(е) вывод с tabindex не найден:\n{got}"

class _RasterImgs(HTMLParser):
    """Собирает <img> внутри открытого <div class="… jp-RenderedImage …"> (пары: сырой тег, атрибуты)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.imgs = [], []

    def handle_starttag(self, tag, attrs):
        if tag == "div":
            self.stack.append("jp-RenderedImage" in ((dict(attrs).get("class") or "").split()))
        elif tag == "img" and any(self.stack):
            self.imgs.append((self.get_starttag_text(), dict(attrs)))

    def handle_endtag(self, tag):
        if tag == "div" and self.stack:
            self.stack.pop()

def raster_imgs(text):
    p = _RasterImgs()
    p.feed(text)
    p.close()
    return p.imgs

def _inv5_problems(site_out, corpus, figure_alts):
    """INV-5: у каждого <img> внутри jp-RenderedImage alt = figure_alts[k]; страницы с выводами совпадают."""
    expected = {f"{p.parent.name}/{p.stem}/index.html": figure_alts(cells) for p, cells in corpus}
    found = {}
    for f in Path(site_out).rglob("index.html"):
        imgs = raster_imgs(f.read_text(encoding="utf-8"))
        if imgs:
            found[f.relative_to(site_out).as_posix()] = imgs
    probs = []
    want = {k for k, v in expected.items() if v}
    if set(found) != want:
        probs.append(f"страницы с выводами: лишние {sorted(set(found) - want)}, не хватает {sorted(want - set(found))}")
    for rel, exp in expected.items():
        imgs = found.get(rel, [])
        if len(imgs) != len(exp):
            probs.append(f"{rel}: <img> в jp-RenderedImage {len(imgs)}, alt в ноутбуке {len(exp)}")
            continue
        for k, (raw, attrs) in enumerate(imgs):
            a = attrs.get("alt")
            if a is None:
                probs.append(f"{rel}#{k + 1}: нет alt")
            elif a.strip() == "" or a == STUB:
                probs.append(f"{rel}#{k + 1}: alt-заглушка или пусто: {a!r}")
            elif a != exp[k] or html.escape(exp[k], quote=True) not in raw:
                probs.append(f"{rel}#{k + 1}: alt {a!r} != ожидаемый {exp[k]!r}")
    return probs

def _stub_stats(site_out):
    imgs = []
    for f in Path(site_out).rglob("index.html"):
        imgs += raster_imgs(f.read_text(encoding="utf-8"))
    stubs = sum(1 for _, at in imgs if at.get("alt") == STUB)
    empties = sum(1 for _, at in imgs if (at.get("alt") or "").strip() == "")
    return len(imgs), stubs, empties

def _mutant(tmp_path, old, new, name):
    src = IMG_PATH.read_text(encoding="utf-8")
    assert src.count(old) == 1, f"подстановка для мутанта не уникальна/не найдена: {old!r}"
    p = tmp_path / f"{name}.py"
    p.write_text(src.replace(old, new), encoding="utf-8")
    return _load(p, f"img_alt_mut_{name}")

def _mutate_cell(corpus_item, j, new_src, tmp_path):
    """Копия docs-ноутбука в tmp с заменённым source ячейки j; возвращает cells после перечитывания."""
    p, _ = corpus_item
    nb = json.loads(p.read_text(encoding="utf-8"))
    nb["cells"][j]["source"] = new_src
    out = tmp_path / "mut.ipynb"
    out.write_text(json.dumps(nb, ensure_ascii=False), encoding="utf-8")
    return json.loads(out.read_text(encoding="utf-8"))["cells"]

def _pick_slot(corpus, want):
    """Первая (ноутбук, код-ячейка i, n, индекс абзаца j, позиция alt pos), где want(n, ok, para) истинно."""
    for item in corpus:
        cells = item[1]
        pos = 0
        for i, n in raster_slots(cells):
            ok, para, j = para_rule(cells, i)
            if want(n, ok, para):
                return item, i, n, j, pos
            pos += n
    return None

def _cfg_hook_problems(cfg_text):
    lines = cfg_text.splitlines()
    probs = []
    if lines.count("hooks:") != 1:
        return [f"строк 'hooks:' должна быть ровно одна, найдено {lines.count('hooks:')}"]
    h = lines.index("hooks:")
    if lines[h + 1:h + 2] != ["  - hooks/img_alt.py"]:
        probs.append(f"после hooks: нет строки '  - hooks/img_alt.py', есть {lines[h + 1:h + 2]}")
    try:
        p, n = lines.index("plugins:"), lines.index("nav:")
    except ValueError as e:
        return probs + [f"нет plugins: или nav: ({e})"]
    if not p < h < n:
        probs.append(f"порядок: plugins={p}, hooks={h}, nav={n} (нужно plugins < hooks < nav)")
    return probs

def _check_mutated_paragraph(m, cells, i, pos, expected):
    got = m.figure_alts(cells)[pos]
    assert got == expected, f"ячейка {i}: alt={got!r}, ожидался {expected!r}"

MUT_PARA = r"**Видно**, что $\alpha$ [растёт](x.md)."

MUT_EXPECT = "Видно, что α растёт."

MUT_HEAD = "## Заголовок\n\nТекст абзаца."

ALLOWED_EXACT = {
    "site/build_site.py",
    "site/img_alt.py",
    "docs/decisions/0030-site-output-alt.md",
    "tests/test_V1.py",
    "tests/README.md",
    "specs/V1.md",
    "docs/PROGRESS.md",
    "IMPROVEMENT-BACKLOG.md",
    "docs/VISUAL-AUDIT.md",  # R1-4 спеки: правка §4.1
}

ALLOWED_RX = [re.compile(r"reports/[^/]*V1[^/]*\.md")]

def _outside_whitelist(paths):
    return [p for p in paths
            if p.endswith(".ipynb") or (p not in ALLOWED_EXACT and not any(rx.fullmatch(p) for rx in ALLOWED_RX))]
```

## Находки для кодера и ревьюера (наблюдения на реальном корпусе)

Это не правки тестов, а факты по `site/img_alt.py` (выводы из логов выше):

1. **Служебные символы в alt (нарушение INV-2, тест падает).** Три alt содержат запрещённые символы:
   - `l08`, ячейка 35: `Шаг 0. Исходное пересечение H\1,2,3,4\`. Источник: `$H_{\{1,2,3,4\}}$`. `clean_text` удаляет `{ } _ ^ $`, но не `\{` и `\}`, и остаётся обратная косая черта.
   - `l13`: `…P(> 0) = 0.98.` Символ `>` в тексте абзаца сохраняется (правило очистки удаляет `>` только в начале строки).
   - `l17`, ячейка 11: `id > медианы сравнивает…`. Источник: `` `id > медианы` `` в маркированном списке. Обратные апострофы удаляются, `>` остаётся.
2. **Alt из горизонтальной линейки (наблюдение вне литеры INV-3).** `l13`, ячейки 60 и 64: абзац — `___`. Правило 1 его не отбрасывает (`___` не входит в `SKIP_PREFIX`), `clean_text` превращает его в `_`, и alt получается `_`. Литера INV-3 про кириллицу здесь пуста (кириллица проверяется, только если она есть в core), поэтому тест проходит. По смыслу это пустой alt. Нужно решение: либо в правиле 1 исключить тематические разделители (`___`, `***`, `---`), либо в INV-3 требовать хотя бы одну букву. Спека этого не решает, тесты не менялись.

## Непокрытые инварианты и ограничения
- Правило 2 (пустой результат очистки абзаца -> заголовок) проверяется только косвенно: при абзацном alt тест требует подстроку абзаца, при заголовочном — префикс «Рисунок: » и совпадение с заголовком. Случай «абзац пригоден, но очищается в пустую строку» тест не строит отдельно.
- Превращение `ValueError` в `mkdocs.exceptions.PluginError` в `on_post_page` напрямую не тестируется; проверяется только `add_alts` (INV-4 г) и то, что сборка проходит (INV-5). Падение сборки при несовпадении числа выводов на реальном корпусе не воспроизводилось (поэтому такой сценарий не проверен).
- Курс II в сборке отсутствует (его файлов нет в этом репозитории), поэтому INV-2/INV-5 покрывают только Курс I (22 docs-ноутбука, 195 растровых выводов).
- SVG/plotly/HTML-выводы и override alt из метаданных вне границ спеки и тестами не проверяются.
- Тесты не запускали полный not-slow набор `tests/`: по брифу — только `test_V1.py`. Регрессия старых тестов (`test_B30`, `test_B17site`, `test_Q12`, `test_B14a/b`, `test_B17b`, `test_Q10`) этим прогоном не проверялась; по спеке это задача кодера/ревьюера.

## Окружение и прогоны
- `.venv-tests` (Python 3.12.3, pytest 9.2.0). `.venv-site/bin/mkdocs` для INV-5 (HEAD и BASE, по одному прогону на сборку).
- Во время slow-прогона на машине работали другие процессы (чужие pytest-прогоны и mkdocs-сборки). Результаты от этого не зависят: сборки идут в собственные временные папки, `ROOT/site_build` тесты не трогают.
- Команды: `.venv-tests/bin/pytest tests/test_V1.py -v -rA -m "not slow"` (лог ниже) и `.venv-tests/bin/pytest tests/test_V1.py -v -m slow -rA` (один прогон, лог ниже).
- Коммит тестов: staged только файлы тестера (`tests/test_V1.py`, `reports/tester-V1.md`, `specs/V1.md`, строка в `tests/README.md`). В рабочем дереве `tests/README.md` есть чужая несохранённая строка про V2; в коммит она не входит.

## Полный лог прогона

### Не-slow (`-m "not slow"`)
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 19 items / 2 deselected / 17 selected

tests/test_V1.py::test_inv_1_module_has_four_functions_and_no_mkdocs_import PASSED [  5%]
tests/test_V1.py::test_inv_1_mkdocs_yml_hook_section_position PASSED     [ 11%]
tests/test_V1.py::test_inv_1_hook_copy_is_byte_identical PASSED          [ 17%]
tests/test_V1.py::test_inv_1_detector_base_has_no_hook PASSED            [ 23%]
tests/test_V1.py::test_inv_2_alt_count_and_format_on_corpus FAILED       [ 29%]
tests/test_V1.py::test_inv_2_corpus_total_is_195 PASSED                  [ 35%]
tests/test_V1.py::test_inv_2_detector_mutated_paragraph_gives_exact_alt PASSED [ 41%]
tests/test_V1.py::test_inv_2_detector_mutant_alpha_table_is_caught PASSED [ 47%]
tests/test_V1.py::test_inv_3_alt_source_on_corpus PASSED                 [ 52%]
tests/test_V1.py::test_inv_3_detector_paragraph_starts_with_heading_gives_figure_heading_alt PASSED [ 58%]
tests/test_V1.py::test_inv_3_mutant_without_figure_prefix_is_caught PASSED [ 64%]
tests/test_V1.py::test_inv_4_add_alts_behaviour PASSED                   [ 70%]
tests/test_V1.py::test_inv_4_mutant_regex_without_whitespace_is_caught PASSED [ 76%]
tests/test_V1.py::test_inv_4_mutant_stub_not_replaced_is_caught PASSED   [ 82%]
tests/test_V1.py::test_inv_4_mutant_quote_false_is_caught PASSED         [ 88%]
tests/test_V1.py::test_inv_6_v1_commits_touch_only_allowed_files PASSED  [ 94%]
tests/test_V1.py::test_inv_6_detector_whitelist_rejects_notebook_and_extra_file PASSED [100%]

=================================== FAILURES ===================================
__________________ test_inv_2_alt_count_and_format_on_corpus ___________________

corpus = [(PosixPath('/tmp/pytest-of-root/pytest-6358/site0/site_build/docs/course-1/l01.ipynb'), [{'cell_type': 'markdown', 'i...S = 400_000, 70\n', "LOG_START = pd.Timestamp('2026-01-05')  # понедельник\n", ...], 'id': 'cell005', ...}, ...]), ...]

    def test_inv_2_alt_count_and_format_on_corpus(corpus):
        """INV-2: на корпусе Курса I число alt = независимому счёту растровых выводов; у каждого формат корректен."""
        img = _img()
        total, problems = 0, []
        for p, cells in corpus:
            total += sum(n for _, n in raster_slots(cells))
            problems += [f"{p.name}: {x}" for x in inv2_problems(img.figure_alts, cells)]
        print(f"[info] V1 INV-2: растровых выводов по Курсу I (свой счёт) = {total}; ожидание спеки 195")
>       assert not problems, "\n".join(problems[:40])
E       AssertionError: l08.ipynb: 'Шаг 0. Исходное пересечение H\\1,2,3,4\\': содержит '\\'
E         l13.ipynb: 'Истинный RPV здесь одинаков, но в этом запуске 94% HDI для B лежит чуть выше 0: аплифт 4.4%, P(> 0) = 0.98.': содержит '>'
E         l17.ipynb: 'id > медианы сравнивает новых со старыми: разница −0.31 при нулевом эффекте. id % 2 делит ровно пополам, но на самом деле сравнивает iOS с Android…': содержит '>'
E       assert not ["l08.ipynb: 'Шаг 0. Исходное пересечение H\\\\1,2,3,4\\\\': содержит '\\\\'", "l13.ipynb: 'Истинный RPV здесь одинаков, но в этом запуске 94% HDI для B лежит чуть выше 0: аплифт 4.4%, P(> 0) = 0.98.': содержит '>'", "l17.ipynb: 'id > медианы сравнивает новых со старыми: разница −0.31 при нулевом эффекте. id % 2 делит ровно пополам, но на самом деле сравнивает iOS с Android…': содержит '>'"]

tests/test_V1.py:500: AssertionError
----------------------------- Captured stdout call -----------------------------
[info] V1 INV-2: растровых выводов по Курсу I (свой счёт) = 195; ожидание спеки 195
==================================== PASSES ====================================
__________ test_inv_1_module_has_four_functions_and_no_mkdocs_import ___________
----------------------------- Captured stdout call -----------------------------
missing []
mkdocs_loaded False
 
_________________ test_inv_1_mkdocs_yml_hook_section_position __________________
----------------------------- Captured stdout call -----------------------------
hooks-секция: ['hooks:', '  - hooks/img_alt.py']
____________________ test_inv_1_hook_copy_is_byte_identical ____________________
----------------------------- Captured stdout call -----------------------------
размер копии 5975 байт, исходника 5975 байт
_____________________ test_inv_1_detector_base_has_no_hook _____________________
----------------------------- Captured stdout call -----------------------------
проблемы на BASE: ["строк 'hooks:' должна быть ровно одна, найдено 0"]
________________________ test_inv_2_corpus_total_is_195 ________________________
----------------------------- Captured stdout call -----------------------------
[info] растровых выводов = 195
____________ test_inv_2_detector_mutated_paragraph_gives_exact_alt _____________
----------------------------- Captured stdout call -----------------------------
ноутбук l01.ipynb, ячейка 40, markdown-абзац 41
_______________ test_inv_2_detector_mutant_alpha_table_is_caught _______________
----------------------------- Captured stdout call -----------------------------
мутант поймал: ячейка 40: alt='Видно, что растёт.', ожидался 'Видно, что α растёт.'
assert 'Видно, что растёт.' == 'Видно, что α растёт.'
  
  - Видно, что α растёт.
  ?           --
  + Видно, что растёт.
_______________________ test_inv_3_alt_source_on_corpus ________________________
----------------------------- Captured stdout call -----------------------------
[info] V1 INV-3: выводов 195; правило 1 пригодно (абзац-кандидат) 142, иначе 53
[observation] alt без кириллицы (литера INV-3 их не проверяет): [('l13.ipynb', '_'), ('l13.ipynb', '_')]
__ test_inv_3_detector_paragraph_starts_with_heading_gives_figure_heading_alt __
----------------------------- Captured stdout call -----------------------------
ячейка 40: alt='Рисунок: Эмпирическая Функция Распределения (ЭФР)'
______________ test_inv_3_mutant_without_figure_prefix_is_caught _______________
----------------------------- Captured stdout call -----------------------------
мутант: проблем 53, первая: ["ячейка 9: ожидался заголовок («Рисунок: »), alt='Дискретные и Непрерывные переменные'"]
________________ test_inv_6_v1_commits_touch_only_allowed_files ________________
----------------------------- Captured stdout call -----------------------------
коммитов «V1:»: 1; файлов: ['IMPROVEMENT-BACKLOG.md', 'docs/PROGRESS.md', 'docs/VISUAL-AUDIT.md', 'docs/decisions/0030-site-output-alt.md', 'reports/coder-V1.md', 'site/build_site.py', 'site/img_alt.py']; вне белого списка: []
________ test_inv_6_detector_whitelist_rejects_notebook_and_extra_file _________
----------------------------- Captured stdout call -----------------------------
отвергнуто: ['1. Дизайн и анализ экспериментов/10. Futility-анализ/lecture.ipynb', 'site/requirements.txt']
=========================== short test summary info ============================
PASSED tests/test_V1.py::test_inv_1_module_has_four_functions_and_no_mkdocs_import
PASSED tests/test_V1.py::test_inv_1_mkdocs_yml_hook_section_position
PASSED tests/test_V1.py::test_inv_1_hook_copy_is_byte_identical
PASSED tests/test_V1.py::test_inv_1_detector_base_has_no_hook
PASSED tests/test_V1.py::test_inv_2_corpus_total_is_195
PASSED tests/test_V1.py::test_inv_2_detector_mutated_paragraph_gives_exact_alt
PASSED tests/test_V1.py::test_inv_2_detector_mutant_alpha_table_is_caught
PASSED tests/test_V1.py::test_inv_3_alt_source_on_corpus
PASSED tests/test_V1.py::test_inv_3_detector_paragraph_starts_with_heading_gives_figure_heading_alt
PASSED tests/test_V1.py::test_inv_3_mutant_without_figure_prefix_is_caught
PASSED tests/test_V1.py::test_inv_4_add_alts_behaviour
PASSED tests/test_V1.py::test_inv_4_mutant_regex_without_whitespace_is_caught
PASSED tests/test_V1.py::test_inv_4_mutant_stub_not_replaced_is_caught
PASSED tests/test_V1.py::test_inv_4_mutant_quote_false_is_caught
PASSED tests/test_V1.py::test_inv_6_v1_commits_touch_only_allowed_files
PASSED tests/test_V1.py::test_inv_6_detector_whitelist_rejects_notebook_and_extra_file
FAILED tests/test_V1.py::test_inv_2_alt_count_and_format_on_corpus - Assertio...
================= 1 failed, 16 passed, 2 deselected in 12.92s ==================
```

### Slow (`-m slow`, INV-5, один прогон)
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
cachedir: .pytest_cache
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 19 items / 17 deselected / 2 selected

tests/test_V1.py::test_inv_5_mkdocs_build_every_raster_has_figure_alt PASSED [ 50%]
tests/test_V1.py::test_inv_5_detector_base_all_outputs_stub PASSED       [100%]

==================================== PASSES ====================================
_____________ test_inv_5_mkdocs_build_every_raster_has_figure_alt ______________
----------------------------- Captured stdout call -----------------------------
mkdocs rc=0
[info] V1 INV-5: выводов в HTML = 195, alt-заглушек = 0, пустых alt = 0 (ожидание 195, 0, 0)
__________________ test_inv_5_detector_base_all_outputs_stub ___________________
----------------------------- Captured stdout call -----------------------------
[info] BASE: выводов в HTML = 195, свой счёт = 195, заглушек = 195, пустых = 0
=========================== short test summary info ============================
PASSED tests/test_V1.py::test_inv_5_mkdocs_build_every_raster_has_figure_alt
PASSED tests/test_V1.py::test_inv_5_detector_base_all_outputs_stub
================= 2 passed, 17 deselected in 251.46s (0:04:11) =================
```

