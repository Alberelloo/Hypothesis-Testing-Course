> Отчёт перенесён форманом из текстового ответа тестера (тестеру запрещено писать файлы отчётов). Последний круг сверху, предыдущие ниже `---`.

# Тест-отчёт Q17 ревизия 2

Файл отчёта не записан, как и просили: текст для `reports/tester-Q17-r2.md` вернут ниже. Полный набор `tests/` не запускался.

## Сводка
- R2-INV в спеке: 7. Покрыты тестами: 7 (`test_r2_inv_1…7` в `tests/test_Q17.py`), плюс механизм в `tests/test_Q08.py`.
- Быстрые R2-тесты: 6 passed / 0 failed. Медленный `test_r2_inv_4`: 1 passed.
- Тесты, которые попросил форман, в slow: 3 из 3 passed.
- Мутаций: 27 (25 быстрых, 2 slow). После исправлений ни одна не осталась непойманной. Четыре выживших на первом проходе устранены правкой тестов (коммиты ниже).
- Вердикт тестера: **ALL_PASS** с двумя оговорками из раздела «Остаточные пробелы».

Коммит кодера `8dfe53f`. Мои правки, префикс `Q17:`, только `tests/test_Q17.py`:
- `78036da` — R2-INV-1 (формат NB06) и R2-INV-6 (лекция 02 и `test_B12a.py` байт-в-байт).
- `fe2c559` — R2-INV-3 (точные имена функций и непустые тела защиты).

HEAD на момент проверки: `fe2c559`. Между `8dfe53f` и HEAD коммиты Q18 трогают `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`, `specs/Q18.md`, `tests/README.md`, `tests/test_B17c.py`, `tests/test_Q18.py`. NB06, лекцию 02, `test_Q08.py`, README 06 и ADR не трогают, поэтому на REV = HEAD они не влияют.

## Итоговые числа прогонов
| Прогон | Результат | Время |
|---|---|---|
| `pytest tests/test_Q17.py tests/test_Q08.py tests/test_B12a.py -m "not slow"` (на `fe2c559`) | 137 passed, 9 deselected | 68.92 с |
| `tests/test_Q08.py::test_inv_4_06_outputs_equal_saved_rev` | 1 passed | 12.32 с |
| `tests/test_Q08.py::test_info_06_widget_filter_scope` | 1 passed | 11.95 с |
| `tests/test_Q17.py::test_r2_inv_4_q08_slow_06_green_and_detector_red` (две полные прогонки 06) | 1 passed | 25.82 с |
| Быстрые R2-тесты `-k r2_inv -m "not slow"` | 6 passed, 9 deselected | 1.4 с |

Логи slow-прогонов: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/slow/s1_q08_outputs_equal.log`, `.../slow/s2_q08_widget.log`, `.../slow/s3_r2_inv_4.log`.

## По инвариантам

### R2-INV-1: только выходы `gen032` изменены; формат NB06 сохранён; исходник = Q08 REV
- Статус: **PASS**
- Тест: `tests/test_Q17.py::test_r2_inv_1_only_gen032_outputs_changed`
- Код теста:
```python
def test_r2_inv_1_only_gen032_outputs_changed():
    base_rev = _r2_base()
    base, rev = _nb(base_rev, NB06), _nb(REV, NB06)
    assert [_cid(c) for c in base["cells"]] == [_cid(c) for c in rev["cells"]]
    for b, r in zip(base["cells"], rev["cells"]):
        if _cid(b) == GEN032:
            continue
        assert b == r, f"ячейка {_cid(b)} изменена"
    for key in ("metadata", "nbformat", "nbformat_minor"):
        assert base.get(key) == rev.get(key), key
    # формат файла: git diff NB06 — ровно две строки, обе из массива text gen032 (ключи, порядок, EOF не меняются)
    dl = _git("diff", "-U0", base_rev, REV, "--", NB06).splitlines()
    minus = [ln for ln in dl if ln.startswith("-") and not ln.startswith("---")]
    plus = [ln for ln in dl if ln.startswith("+") and not ln.startswith("+++")]
    assert len(minus) == 2 and len(plus) == 2, (minus, plus)
    assert all(ln[1:].lstrip().startswith('"n = ') for ln in minus + plus), (minus, plus)
    bc, rc = _cell06(base_rev), _cell06(REV)
    diff = sorted(k for k in set(bc) | set(rc) if bc.get(k) != rc.get(k))
    assert diff == ["outputs"], diff
    outs = rc["outputs"]
    assert len(outs) == 1 and outs[0]["output_type"] == "stream" and outs[0]["name"] == "stdout", outs
    text = outs[0]["text"]
    assert isinstance(text, list) and len(text) == 2 and all(ln.endswith("\n") for ln in text), text
    for new, old in zip(text, bc["outputs"][0]["text"]):
        assert new.split(", симуляция")[0] == old.split(", симуляция")[0], (new, old)
    q08_nb = [h for h in _commits("Q08:") if any(p.endswith(".ipynb") for p in _files_of(h))]
    assert q08_nb, "нет коммитов «Q08:» с *.ipynb"
    assert _src(rc) == _src(_cell06(q08_nb[-1])), "source gen032 отличается от Q08 REV"
```
- Лог:
```
tests/test_Q17.py::test_r2_inv_1_only_gen032_outputs_changed PASSED
```
- Мутации:
  - M1: `seed 42 → 43` в исходнике `gen032` — **поймана** (`test_r2_inv_1`, `test_r2_inv_3`; `test_Q08::test_inv_4_06_later_edits_keep_source` при прогоне Q08 отдельно).
  - M2: лишняя правка markdown-ячейки — **поймана**.
  - M3: формульная часть строки (`-37 405 → -37 406`) — **поймана**.
  - M4: `execution_count 8 → 9` — **поймана**.
  - M5: `stdout → stderr` — **поймана**.
  - M6: последняя строка `text` без `\n` — **поймана**.
  - M7: префикс `n = 5 000 → 5 001` — **поймана**.
  - M10: убран перевод строки в конце файла — **не была поймана** до правки, после правки **поймана**.
  - M11: переставлены ключи `id`/`execution_count` — **не была поймана** до правки, после правки **поймана**.

### R2-INV-2: симуляция в пределах напечатанного ±
- Статус: **PASS**
- Тест: `tests/test_Q17.py::test_r2_inv_2_simulation_within_printed_band`
- Код теста:
```python
def test_r2_inv_2_simulation_within_printed_band():
    lines = _cell06(REV)["outputs"][0]["text"]
    assert len(lines) == 2, lines
    for ln in lines:
        m = SIM_LINE.match(ln.rstrip("\n"))
        assert m, ln
        _, formula, sim, half = (_int(g) for g in m.groups())
        assert abs(sim - formula) <= half, f"|{sim} − {formula}| = {abs(sim - formula)} > {half}: {ln!r}"
```
  Регэксп `SIM_LINE` берётся дословно из спеки (`^n = ([\d\s  ]+): формула …`).
- Лог:
```
tests/test_Q17.py::test_r2_inv_2_simulation_within_printed_band PASSED
```
  Значения для отчёта, посчитанные по сохранённому выводу (тот же текст, что в ячейке): строка 1 — |−37 930 − (−37 405)| = 525 ≤ 3 737; строка 2 — |407 050 − 408 039| = 989 ≤ 6 305.
- Мутации:
  - M8: строка 1, симуляция вне ± (`-33 000`) — **поймана**.
  - M9: строка 2, симуляция вне ± (`395 000`) — **поймана**.

### R2-INV-3: механизм LATER_EDITS в `test_Q08.py`, детектор `Q08_LATER_FROM`
- Статус: **PASS**
- Тест: `tests/test_Q17.py::test_r2_inv_3_q08_mechanism_and_detector` (плюс функции защиты в `tests/test_Q08.py`, которые тест проверяет)
- Код теста:
```python
def test_r2_inv_3_q08_mechanism_and_detector():
    t = (ROOT / "tests/test_Q08.py").read_text(encoding="utf-8")
    assert re.search(r'LATER_EDITS\s*=\s*\{\s*\(NB06, "gen032"\): "Q17",?\s*\}', t), "нет LATER_EDITS для gen032"
    assert "Q08_LATER_FROM" in t
    for name in ("test_inv_4_06_later_edits_keep_source", "test_inv_4_06_later_edit_applied"):
        assert re.search(rf"^def {name}\(", t, flags=re.M), f"нет функции {name} (с точным именем)"
    # тело защиты не вырождено: keep_source сравнивает strip(поздняя) == strip(REV), applied вызывает сверку
    fns = {n.name: n for n in ast.parse(t).body if isinstance(n, ast.FunctionDef)}
    keep = fns["test_inv_4_06_later_edits_keep_source"]
    strip_cmp = [n for n in ast.walk(keep) if isinstance(n, ast.Compare) and len(n.ops) == 1
                 and isinstance(n.ops[0], ast.Eq)
                 and all(isinstance(s, ast.Call) and getattr(s.func, "id", "") == "strip"
                         for s in [n.left, *n.comparators])]
    assert strip_cmp, "keep_source: нет сравнения strip(поздняя версия) == strip(REV)"
    applied = fns["test_inv_4_06_later_edit_applied"]
    called = {n.func.id for n in ast.walk(applied) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    assert {"_later_commit", "_is_ancestor", "_saved_effective", "_mismatch_cells"} <= called, sorted(called)
    for line in Q08_ASSERTS:
        assert line in t, line
    base = _r2_base()
    ok = _q08_run(["-m", "not slow", "-k", "later_edit"])
    assert ok.returncode == 0, ok.stdout[-2000:]
    bad = _q08_run(["-m", "not slow", "-k", "later_edit"], later_from=base)
    assert bad.returncode != 0, bad.stdout[-2000:]
    assert "FAILED tests/test_Q08.py::test_inv_4_06_later_edit_applied" in bad.stdout, bad.stdout[-2000:]
```
  Функции защиты в `tests/test_Q08.py` (дословно из коммита `8dfe53f`):
```python
def test_inv_4_06_later_edits_keep_source():  # Q17 ревизия 2
    for (path, cid), task in LATER_EDITS.items():
        later = _later_commit(task, path)
        if later is None or not _is_ancestor(REV, later):
            continue
        strip = lambda c: {k: v for k, v in c.items() if k != "outputs"}  # noqa: E731
        late_cell = _by_id(_cells(later, path))[cid]
        rev_cell = _by_id(_cells(REV, path))[cid]
        assert strip(late_cell) == strip(rev_cell), f"{cid}: поздняя правка {task} меняет не только outputs"


def test_inv_4_06_later_edit_applied():  # Q17 ревизия 2
    for (path, cid), task in LATER_EDITS.items():
        later = _later_commit(task, path)
        assert later is not None, f"нет коммита «{task}:», меняющего {path}, достижимого из {LATER_FROM}"
        assert _is_ancestor(REV, later), f"REV {REV} — не предок {later}"
        run = {cid: _by_id(_cells(later, path))[cid].get("outputs", [])}
        assert _mismatch_cells(run, _saved_effective(REV, path)) == []
        assert _mismatch_cells(run, _by_id(_cells(REV, path))) == [cid]
```
- Лог:
```
tests/test_Q17.py::test_r2_inv_3_q08_mechanism_and_detector PASSED
tests/test_Q08.py::test_inv_4_06_later_edits_keep_source PASSED
tests/test_Q08.py::test_inv_4_06_later_edit_applied PASSED
```
  Детектор (`Q08_LATER_FROM=<R2_BASE>` → красный `test_inv_4_06_later_edit_applied`) проверяется внутри теста: `bad.returncode != 0` и `FAILED`-строка в выводе выполнены.
- Мутации:
  - M19: `LATER_EDITS = {}` — **поймана** `test_r2_inv_3`. Сам `test_Q08 -k later_edit` при этом зелёный (см. «Остаточные пробелы»).
  - M20: `_saved_effective` — no-op — **поймана** (`test_r2_inv_3`, `test_inv_4_06_later_edit_applied`).
  - M21: строка `assert _compare_run_to_saved(...) == []` изменена — **поймана**.
  - M22: `def test_inv_4_06_later_edit_applied` переименована в `…_applied_x` — **не поймана** до правки (подстрока совпадала), **поймана** после правки (`^def name\(`).
  - M23: тело `keep_source` заменено на `assert True` — **не поймана** до правки, **поймана** после правки (AST-проверка сравнения `strip`).

### R2-INV-4 (slow): зелёный на HEAD, красный с `Q08_LATER_FROM=<R2_BASE>`
- Статус: **PASS**
- Тест: `tests/test_Q17.py::test_r2_inv_4_q08_slow_06_green_and_detector_red` (`@pytest.mark.slow`)
- Код теста:
```python
@pytest.mark.slow
def test_r2_inv_4_q08_slow_06_green_and_detector_red():
    base = _r2_base()
    k = ["-m", "slow", "-k", "06_outputs_equal_saved_rev or 06_widget_filter_scope"]
    ok = _q08_run(k)
    assert ok.returncode == 0, ok.stdout[-3000:]
    bad = _q08_run(k, later_from=base)
    assert bad.returncode != 0, bad.stdout[-3000:]
    assert "FAILED tests/test_Q08.py::test_inv_4_06_outputs_equal_saved_rev" in bad.stdout, bad.stdout[-3000:]
```
- Лог (`s3_r2_inv_4.log`):
```
tests/test_Q17.py::test_r2_inv_4_q08_slow_06_green_and_detector_red PASSED [100%]
============================== 1 passed in 25.82s ==============================
rc=0
```
  Логи `test_inv_4_06_outputs_equal_saved_rev` (`rc=0`, 12.32 с) и `test_info_06_widget_filter_scope` (`rc=0`, 11.95 с) — см. выше.
- Мутации (во временном клоне):
  - S1: в HEAD число симуляции в строке 1 подменено на `407 051` (внутри ±) — **поймана**: ok-прогон упал, `test_inv_4_06_outputs_equal_saved_rev` дал «расхождение вывода с сохранённым REV в ячейках: ['gen032']», `test_info_06_widget_filter_scope` — `assert ['gen032'] == []`.
  - S2: `_compare_run_to_saved` сведён к REV без LATER_EDITS — **поймана**, с тем же сообщением `['gen032']`. Причина: REV в `test_Q08` задан коммитом `50fbe27` (последний `Q08:` с ноутбуком, старые числа), а не HEAD.

### R2-INV-5: документация
- Статус: **PASS**
- Тест: `tests/test_Q17.py::test_r2_inv_5_docs`
- Код теста:
```python
def test_r2_inv_5_docs():
    readme = (ROOT / README_T).read_text(encoding="utf-8")
    assert any(all(s in ln for s in ("История правок", "Q17", "gen032", "Q08_LATER_FROM"))
               for ln in readme.splitlines()), "в tests/README.md нет записи «История правок» Q17 ревизии 2"
    adr = (ROOT / ADR).read_text(encoding="utf-8")
    m = re.search(r"^## [^\n]*Q17[^\n]*\n.*?(?=^## |\Z)", adr, flags=re.M | re.S)
    assert m, "в ADR нет заголовка «## …Q17…»"
    sub = re.search(r"^### [^\n]*gen032[^\n]*\n.*?(?=^### |\Z)", m.group(0), flags=re.M | re.S)
    assert sub, "в разделе Q17 ADR нет подраздела «### …gen032…»"
    for s in ("test_Q08", "Q08_LATER_FROM", "seed"):
        assert s in sub.group(0), f"в подразделе ревизии 2 ADR нет «{s}»"
```
- Лог:
```
tests/test_Q17.py::test_r2_inv_5_docs PASSED
```
- Мутации:
  - M15: `seed` в подразделе ревизии 2 ADR заменён (все вхождения) — **поймана** после исправления харнесса (первая версия мутации была неверной, см. ниже).
  - M16: `Q08_LATER_FROM` убран из строки «История правок» README — **поймана**.

### R2-INV-6: границы ревизии 2
- Статус: **PASS**
- Тест: `tests/test_Q17.py::test_r2_inv_6_boundaries`
- Код теста (в версии `78036da`):
```python
def test_r2_inv_6_boundaries():
    base_rev = _r2_base()
    files = set()
    for sha in Q17_COMMITS:
        files |= _files_of(sha)
    bad = sorted(f for f in files if f not in ALLOWED and not any(r.match(f) for r in ALLOWED_RE))
    assert not bad, bad
    for sha in _r2_commits():
        touched = _files_of(sha) & {LEC02, "tests/test_B12a.py"}
        assert not touched, f"{sha}: коммит ревизии 2 меняет файлы ревизии 1: {sorted(touched)}"
    # шапка ревизии 2: лекцию 02 и tests/test_B12a.py ревизия 2 не трогает ни на байт (проверка на уровне файла,
    # в том числе для коммита «Q17:», меняющего только лекцию 02)
    for path in (LEC02, "tests/test_B12a.py"):
        assert _git("show", f"{REV}:{path}") == _git("show", f"{base_rev}:{path}"), path
    assert _git("show", f"{REV}:{README06}") == _git("show", f"{Q17_BASE}:{README06}"), README06
```
- Лог:
```
tests/test_Q17.py::test_r2_inv_6_boundaries PASSED
```
- Мутации:
  - M12: коммит «Q17:» меняет NB06 и лекцию 02 — **поймана** (`6_boundaries`).
  - M12b: коммит «Q17:» меняет только лекцию 02 — **не поймана** до правки, **поймана** после правки.
  - M13: лишний файл `tests/test_mut_extra.py` — **поймана**.
  - M14: изменён README 06 — **поймана**.

### R2-INV-7: таймаут INV-5 = 5400
- Статус: **PASS**
- Тест: `tests/test_Q17.py::test_r2_inv_7_inv5_timeout_5400`
- Код теста:
```python
def test_r2_inv_7_inv5_timeout_5400():
    tree = ast.parse((ROOT / "tests/test_Q17.py").read_text(encoding="utf-8"))
    fns = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "test_inv_5_not_slow_suite_has_no_named_reds"]
    assert len(fns) == 1, len(fns)
    fn = fns[0]
    calls = [n for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
             and n.func.attr == "run" and isinstance(n.func.value, ast.Name) and n.func.value.id == "subprocess"]
    assert len(calls) == 1, len(calls)
    kw = [k for k in calls[0].keywords if k.arg == "timeout"]
    assert len(kw) == 1 and isinstance(kw[0].value, ast.Constant) and kw[0].value.value == 5400, ast.dump(kw[0].value)
    consts = [n.value for n in ast.walk(fn) if isinstance(n, ast.Constant)]
    assert 3000 not in consts, "литерал 3000 в теле INV-5"
    for a in ("not slow", "--ignore=tests/test_Q17.py", "-p", "no:cacheprovider"):
        assert a in consts, a
    assert any(isinstance(n, ast.Attribute) and n.attr == "slow" for d in fn.decorator_list for n in ast.walk(d))
```
- Лог:
```
tests/test_Q17.py::test_r2_inv_7_inv5_timeout_5400 PASSED
```
- Мутации:
  - M17: `timeout=5400 → 3000` — **поймана**.
  - M18: из вызова `subprocess.run` убран `--ignore=tests/test_Q17.py` — **поймана** после исправления харнесса.

## Остаточные пробелы (не блокируют, но записать)
1. **M19, M22, M23 видит только `test_r2_inv_3`.** Если `LATER_EDITS` пуст или защита вырождена, `test_Q08 -k later_edit` сам по себе остаётся зелёным (цикл по пустому словарю). Детектор живёт в тесте Q17. Тот, кто гоняет только `tests/test_Q08.py`, этого не увидит.
2. **AST-проверка R2-INV-3 структурная.** Она ловит явные вырождения, но не доказывает, что сравнение действительно работает. Поведенческую защиту дают M1/M1b (правка исходника уже красит `keep_source`) и S1/S2 (slow).
3. **R2-INV-2 — критерий Монте-Карло.** Он проверяет уже сохранённый вывод, а не перезапуск. Спека признаёт, что полоса промахивается примерно в 5% случаев. Прохождение текущих чисел — не гарантия.
4. **INV-5 (полный не-slow набор, 2772 с против 5400 с) не измерялся.** Полный `tests/` не запускался по указанию формана.

## Ошибки самого харнесса (исправлены, на вывод тестов не влияют)
- M15 и M18 сначала были заданы неверно: первый `seed` был вне подраздела ADR, а `--ignore` встречался дважды. Исправлено, мутации перепрогнаны.
- M19, M22, M23 сначала запускались одной командой pytest, где второй `-k` перекрыл первый. Исправлено: отдельные прогоны.
- В клоне не было `.venv-tests` (каталог не в git), S1 и S2 падали на `_execute_nb` до сравнения. Исправлено симлинком, клон исключён через `.git/info/exclude`.

## Файлы
- Скрипт мутаций (временный): `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/mut.py`
- Временный клон: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/clone`
- Полные логи мутаций: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/logs/`
- Логи slow: `/tmp/claude-0/-root-Hypothesis-Testing-Course/54a40c38-ca73-4fa0-9adc-02c61d57bb90/scratchpad/slow/`
- Коммиты с правками тестов: `78036da`, `fe2c559` (ветка `feat/autonomous-improvement`)

## Полный лог быстрого прогона (на `fe2c559`)
```
collected 146 items / 9 deselected / 137 selected
...(все 137 тестов PASSED; R2-тесты: test_r2_inv_1, _2, _3, _5, _6, _7 PASSED; test_inv_4_06_later_edits_keep_source, test_inv_4_06_later_edit_applied PASSED)
================= 137 passed, 9 deselected in 68.92s (0:01:08) =================
```
Полный поэлементный вывод `-v` хранится в сессии; при необходимости пересоберу его в файл.
