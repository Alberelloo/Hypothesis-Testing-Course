# Тест-отчёт V6

## Сводка

- Инвариантов в спеке: 5 (INV-1…INV-5) + детекторы на BASE и мутантах

- Покрыто тестами: 5 из 5 (все INV-1…INV-5 имеют тесты; `tests/test_V6.py`, 26 тестов)
- Прошло / упало: 26 / 0
- Вердикт тестера: ALL_PASS

Окружение: `.venv-tests/bin/pytest` (numpy 2.5.5, scipy 1.18.1, statsmodels 0.15.0, matplotlib 3.10.9 из tests/requirements-tests.txt). BASE = `0393404^`, REV = `0393404` (единственный коммит «V6:» с ноутбуками). Ноутбуки — через `git show` и `json.loads`.

Заметки тестера (не инварианты, на решение ревьюера):

1. `tests/test_B04.py` и `tests/test_Q11.py` меняются коммитом 0393404. Спека в «Файлы» их не перечисляет, а в «Затронутые старые тесты» их не называет. Тест `test_inv_5_test_b04_test_q11_changes_are_index_and_id_only` подтверждает, что правка — ровно сдвиг индекса 80→81 и исключение одного id `v6-p2-sample-size-key`; ослабления нет. Включение файлов в белый список — решение ревьюера.
2. `specs/V6.md` и `tests/test_V6.py` — в рабочем дереве (`??`); до коммита спека не зафиксирована в git. Коммита отчёта кодера `reports/coder-V6.md` нет: тесты опираются на коммит 0393404 и спеку.
3. Уточнения «Уточнить при реализации» проверены по коду и правок не потребовали: 04 — число под сценарием = `size` = размер группы (`simulate_design(sample_size)` описан как «размер выборки для каждой группы»); П2 — N = сумма групп (вывод `adba2f96`: A + B = N), `set_yscale("log")` один и в ветке `p_a_rel` (шестая панель).
4. Наблюдения по формулировкам (тексты дословно по спеке, инварианты выполнены, но точность стоит отметить): (а) в ключе 05 «Пунктирная линия — заявленный уровень α» — в панели A/B (ячейка `c4411ef6d009`, `reference=None`) линии нет; общая формулировка верна для панелей A/A; (б) в ключе П2 «каждое деление — умножение N в 10 раз» верно для основных делений (декады), промежуточные минорные деления не кратны 10; (в) у оси Y 04 нет подписи (`set_ylabel` отсутствует), вид величины — только в ключе.

## По инвариантам

### INV-1: В 5 ноутбуках после удаления `v6-*` список ячеек, metadata, nbformat и nbformat_minor равны BASE; индекс `v6-*` = индекс якоря + 1; формат по nbformat_minor; `q02-ml-mcse` сохраняет порядок 9aaf00dc248c → q02-ml-mcse → 1c0e85bfa1b6; детектор «вставка перед q02-ml-mcse» красный.
- Группа тестов: Структура: ячейки на месте, порядок, формат, метаданные, json-равенство с BASE, текст дословно

- Тест: `tests/test_V6.py::test_inv_1_detector_insert_before_anchor_is_red`
- Статус: PASS
- Код теста:
```python
def test_inv_1_detector_insert_before_anchor_is_red():
    """INV-1 детектор: ключ перед q02-ml-mcse (а не после) и ключ на BASE — проверка красная."""
    cells = copy.deepcopy(REV_NB["05"]["cells"])
    key = _by(cells, "v6-05-ml-key")
    cells.remove(key)
    cells.insert(_idx(cells, "q02-ml-mcse"), key)
    with pytest.raises(AssertionError):
        _assert_anchor(cells, "v6-05-ml-key", "q02-ml-mcse")
    with pytest.raises(AssertionError):
        _assert_anchor(BASE_NB["05"]["cells"], "v6-05-ml-key", "q02-ml-mcse")
```
- Лог:
```
tests/test_V6.py::test_inv_1_detector_insert_before_anchor_is_red PASSED [ 28%]
```

- Тест: `tests/test_V6.py::test_inv_1_detector_rest_mutation_is_red`
- Статус: PASS
- Код теста:
```python
def test_inv_1_detector_rest_mutation_is_red():
    """INV-1 детектор: правка code-ячейки П1 (не вставка) ломает сравнение с BASE."""
    cells = copy.deepcopy(REV_NB["P1"]["cells"])
    code = [c for c in cells if c.get("cell_type") == "code"][0]
    code["source"] = ["# мутант\n"] + (code["source"] if isinstance(code["source"], list) else [code["source"]])
    with pytest.raises(AssertionError):
        _assert_rest_equal(cells, BASE_NB["P1"]["cells"])
```
- Лог:
```
tests/test_V6.py::test_inv_1_detector_rest_mutation_is_red PASSED        [ 32%]
```

- Тест: `tests/test_V6.py::test_inv_1_format_by_nbformat_minor`
- Статус: PASS
- Код теста:
```python
def test_inv_1_format_by_nbformat_minor():
    """INV-1: формат новых ячеек — metadata.id при minor 0 (04, 05, 13), top-level id при minor 5 (П1, П2)."""
    for nid, nbk, _ in INSERTS:
        cell = _by(REV_NB[nbk]["cells"], nid)
        _assert_format(cell, MINOR[NB_OF[nid]])
```
- Лог:
```
tests/test_V6.py::test_inv_1_format_by_nbformat_minor PASSED             [ 12%]
```

- Тест: `tests/test_V6.py::test_inv_1_new_cells_present_once_and_anchored`
- Статус: PASS
- Код теста:
```python
def test_inv_1_new_cells_present_once_and_anchored():
    """INV-1: в 5 ноутбуках ровно 7 новых v6-ячеек (по одной на INSERTS, по числу на ноутбук);
    каждая стоит сразу после своего якоря (индекс якоря + 1)."""
    for nid, nbk, anchor in INSERTS:
        cells = REV_NB[nbk]["cells"]
        _assert_anchor(cells, nid, anchor)
    for k in NB:
        found = [i for i, c in enumerate(REV_NB[k]["cells"]) if _is_v6(c)]
        assert len(found) == EXPECTED_PER_NB[k], f"{k}: v6-ячеек {len(found)}, ожидалось {EXPECTED_PER_NB[k]}"
    all_v6 = [_cid(c) for k in NB for c in REV_NB[k]["cells"] if _is_v6(c)]
    assert sorted(all_v6) == sorted(NEW_IDS), f"v6-ячейки: {sorted(all_v6)}"
```
- Лог:
```
tests/test_V6.py::test_inv_1_new_cells_present_once_and_anchored PASSED  [  4%]
```

- Тест: `tests/test_V6.py::test_inv_1_q02_order_in_05_kept`
- Статус: PASS
- Код теста:
```python
def test_inv_1_q02_order_in_05_kept():
    """INV-1: в 05 порядок 9aaf00dc248c → q02-ml-mcse → 1c0e85bfa1b6 сохранён (ключ встаёт между q02 и 1c0e)."""
    cells = REV_NB["05"]["cells"]
    i9, iq, i1c = _idx(cells, "9aaf00dc248c"), _idx(cells, "q02-ml-mcse"), _idx(cells, "1c0e85bfa1b6")
    assert iq == i9 + 1, "q02-ml-mcse не сразу после 9aaf00dc248c"
    assert _idx(cells, "v6-05-ml-key") == iq + 1 and i1c == iq + 2, "ключ не между q02-ml-mcse и 1c0e85bfa1b6"
```
- Лог:
```
tests/test_V6.py::test_inv_1_q02_order_in_05_kept PASSED                 [ 24%]
```

- Тест: `tests/test_V6.py::test_inv_1_rest_of_notebooks_equal_base`
- Статус: PASS
- Код теста:
```python
def test_inv_1_rest_of_notebooks_equal_base():
    """INV-1: без v6-ячеек список ячеек, metadata, nbformat и nbformat_minor равны BASE; П1/П2 — code-ячейки побайтно."""
    for k in NB:
        rev, base = REV_NB[k], BASE_NB[k]
        assert rev.get("metadata") == base.get("metadata"), f"{k}: metadata"
        assert rev.get("nbformat") == base.get("nbformat"), f"{k}: nbformat"
        assert rev.get("nbformat_minor") == base.get("nbformat_minor") == MINOR[k], \
            f"{k}: nbformat_minor {rev.get('nbformat_minor')} / BASE {base.get('nbformat_minor')}, ожидалось {MINOR[k]}"
        _assert_rest_equal(rev["cells"], base["cells"])
    for k in ("P1", "P2"):
        code_rev = [json.dumps(c, ensure_ascii=False, sort_keys=True) for c in REV_NB[k]["cells"] if c.get("cell_type") == "code"]
        code_base = [json.dumps(c, ensure_ascii=False, sort_keys=True) for c in BASE_NB[k]["cells"] if c.get("cell_type") == "code"]
        assert code_rev == code_base, f"{k}: code-ячейки отличаются от BASE"
```
- Лог:
```
tests/test_V6.py::test_inv_1_rest_of_notebooks_equal_base PASSED         [  8%]
```

- Тест: `tests/test_V6.py::test_inv_1_spec_anchor_column_matches`
- Статус: PASS
- Код теста:
```python
def test_inv_1_spec_anchor_column_matches():
    """INV-1: колонка «после ячейки» в спеке называет тот же якорь, что и тест."""
    for nid, _, anchor in INSERTS:
        col = SPEC[nid][0]
        assert f"`{anchor}`" in col or (anchor == "fkMuB3p9uGz-" and "cells[67]" in col), \
            f"{nid}: в спеке якорь «{col}», тест ждёт {anchor}"
```
- Лог:
```
tests/test_V6.py::test_inv_1_spec_anchor_column_matches PASSED           [ 20%]
```

- Тест: `tests/test_V6.py::test_inv_1_spec_text_verbatim`
- Статус: PASS
- Код теста:
```python
def test_inv_1_spec_text_verbatim():
    """INV-1 / критерий 2: текст каждой новой ячейки дословно совпадает с таблицей specs/V6.md."""
    for nid, nbk, _ in INSERTS:
        assert nid in SPEC, f"{nid} нет в таблице specs/V6.md"
        assert _src(_by(REV_NB[nbk]["cells"], nid)) == SPEC[nid][1], f"{nid}: текст отличается от спеки"
```
- Лог:
```
tests/test_V6.py::test_inv_1_spec_text_verbatim PASSED                   [ 16%]
```

### INV-2: 05: в ключах «Уилсон», «95%», «1.96 SD», «√R» и в source `ca58aa370a30` есть `method='wilson'`, в `9aaf00dc248c` — `xerr=1.96 *` и `plot_rates(axes[1`, в `cc9b9c245a5f` — `np.sqrt(OUTLIER_CONFIG`; замена `'wilson'`→`'normal'` даёт красный.
- Группа тестов: 05: ключи ↔ код (Уилсон, 1.96 SD, √R, пунктир α/истинного эффекта)

- Тест: `tests/test_V6.py::test_inv_2_04_scenarios_key_matches_code`
- Статус: PASS
- Код теста:
```python
def test_inv_2_04_scenarios_key_matches_code():
    """INV-2 (04): «размер группы» ↔ sample_size = размер выборки для каждой группы; вид ошибки ↔ заголовок панели."""
    cells = REV_NB["04"]["cells"]
    k = _src(_by(cells, "v6-04-scenarios-key"))
    assert "размер группы" in k and "в заголовке панели" in k and "доля ошибок" in k
    sim = _src(_by(cells, "QB2JO3zq57B1"))
    assert "размер выборки для каждой группы" in sim, "simulate_design: sample_size не описан как размер группы"
    fig = _src(_by(cells, "fkMuB3p9uGz-"))
    assert 'f"{name}\\n{size:,}"' in fig, "fkMuB3p9uGz-: число под сценарием не f\"{name}\\n{size:,}\""
    assert "ax.set_title(f'{metric}, пунктир: цель {target}'" in fig, "fkMuB3p9uGz-: вид ошибки не в заголовке панели"
```
- Лог:
```
tests/test_V6.py::test_inv_2_04_scenarios_key_matches_code PASSED        [ 44%]
```

- Тест: `tests/test_V6.py::test_inv_2_05_keys_match_code`
- Статус: PASS
- Код теста:
```python
def test_inv_2_05_keys_match_code():
    """INV-2: «Уилсон», «95%», «1.96 SD», «√R» в ключах ↔ method='wilson', xerr=1.96 *, np.sqrt(OUTLIER_CONFIG в коде."""
    _assert_inv2(REV_NB["05"]["cells"])
```
- Лог:
```
tests/test_V6.py::test_inv_2_05_keys_match_code PASSED                   [ 36%]
```

- Тест: `tests/test_V6.py::test_inv_2_detector_wilson_to_normal_is_red`
- Статус: PASS
- Код теста:
```python
def test_inv_2_detector_wilson_to_normal_is_red():
    """INV-2 детектор: подмена method='wilson' на 'normal' в копии ca58aa370a30 — проверка красная; на BASE — тоже."""
    cells = copy.deepcopy(REV_NB["05"]["cells"])
    cell = _by(cells, "ca58aa370a30")
    text = _src(cell).replace("method='wilson'", "method='normal'")
    cell["source"] = text
    with pytest.raises(AssertionError):
        _assert_inv2(cells)
    with pytest.raises(AssertionError):
        _assert_inv2(BASE_NB["05"]["cells"])
```
- Лог:
```
tests/test_V6.py::test_inv_2_detector_wilson_to_normal_is_red PASSED     [ 48%]
```

- Тест: `tests/test_V6.py::test_inv_2_wilson_is_95_percent_default`
- Статус: PASS
- Код теста:
```python
def test_inv_2_wilson_is_95_percent_default():
    """INV-2 (исполняемо): proportion_confint, которым считается rate_with_ci, по умолчанию даёт 95% (alpha=0.05)."""
    from statsmodels.stats.proportion import proportion_confint
    assert inspect.signature(proportion_confint).parameters["alpha"].default == 0.05
    src = _src(_by(REV_NB["05"]["cells"], "ca58aa370a30"))
    assert "proportion_confint(rejected.sum(), rejected.size, method='wilson')" in src, "rate_with_ci не вызывает proportion_confint без alpha"
```
- Лог:
```
tests/test_V6.py::test_inv_2_wilson_is_95_percent_default PASSED         [ 40%]
```

### INV-3: 13: в ключе «94% HDI», «Красная», «Зелёная», «в долях»; в gen068 — `hdi_prob: float = 0.94`, `axvline(0, color=RED`, `axvspan(`, `color=GREEN`; ключ стоит сразу после gen068 и раньше первого вызова `uplift_panel(` (gen071); перенос после gen071 — красный.
- Группа тестов: 13: ключ к uplift_panel ↔ код (94% HDI, красная/зелёная линии, позиция до gen071)

- Тест: `tests/test_V6.py::test_inv_3_13_extra_claims_about_plot`
- Статус: PASS
- Код теста:
```python
def test_inv_3_13_extra_claims_about_plot():
    """INV-3 (доп.): гистограмма (ax.hist), HDI через az.hdi, P(> 0) в заголовке — в коде uplift_panel."""
    g = _src(_by(REV_NB["13"]["cells"], "gen068"))
    assert "ax.hist(" in g and "az.hdi(values, hdi_prob=hdi_prob)" in g and "P(> 0) = " in g
```
- Лог:
```
tests/test_V6.py::test_inv_3_13_extra_claims_about_plot PASSED           [ 56%]
```

- Тест: `tests/test_V6.py::test_inv_3_13_key_matches_code_and_position`
- Статус: PASS
- Код теста:
```python
def test_inv_3_13_key_matches_code_and_position():
    """INV-3: «94% HDI», «Красная», «Зелёная», «в долях» ↔ hdi_prob=0.94, axvline(0, color=RED, axvspan, GREEN;
    ключ сразу после gen068 и раньше первого вызова uplift_panel( (gen071)."""
    _assert_inv3(REV_NB["13"]["cells"])
```
- Лог:
```
tests/test_V6.py::test_inv_3_13_key_matches_code_and_position PASSED     [ 52%]
```

- Тест: `tests/test_V6.py::test_inv_3_detector_key_after_gen071_is_red`
- Статус: PASS
- Код теста:
```python
def test_inv_3_detector_key_after_gen071_is_red():
    """INV-3 детектор: ключ перенесён после gen071 — проверка красная; на BASE (ключа нет) — тоже."""
    cells = copy.deepcopy(REV_NB["13"]["cells"])
    key = _by(cells, "v6-13-uplift-key")
    cells.remove(key)
    cells.insert(_idx(cells, "gen071") + 1, key)
    with pytest.raises(AssertionError):
        _assert_inv3(cells)
    with pytest.raises(AssertionError):
        _assert_inv3(BASE_NB["13"]["cells"])
```
- Лог:
```
tests/test_V6.py::test_inv_3_detector_key_after_gen071_is_red PASSED     [ 60%]
```

### INV-4: П1: «квантили $N(0, 1)$», «стандартизованные» ↔ `(m - m.mean()) / m.std()` в 6138f219; П2: «логарифмическ», «шестой», «0.01 = 1 п.п.» ↔ ровно один `set_yscale("log")` на шестой панели в 491c830f; второй set_yscale — красный.
- Группа тестов: П1, П2: ключи ↔ код (квантили N(0,1), стандартизация, log-шкала на шестой панели, 0.01 = 1 п.п.)

- Тест: `tests/test_V6.py::test_inv_4_detector_p2_second_yscale_is_red`
- Статус: PASS
- Код теста:
```python
def test_inv_4_detector_p2_second_yscale_is_red():
    """INV-4 детектор: второй set_yscale("log") в 491c830f — проверка красная."""
    cells = copy.deepcopy(REV_NB["P2"]["cells"])
    cell = _by(cells, "491c830f")
    cell["source"] = _src(cell) + '\nax.set_yscale("log")\n'
    with pytest.raises(AssertionError):
        _assert_inv4(REV_NB["P1"]["cells"], cells)
    with pytest.raises(AssertionError):
        _assert_inv4(BASE_NB["P1"]["cells"], BASE_NB["P2"]["cells"])
```
- Лог:
```
tests/test_V6.py::test_inv_4_detector_p2_second_yscale_is_red PASSED     [ 76%]
```

- Тест: `tests/test_V6.py::test_inv_4_p1_fit_line_is_red_executed`
- Статус: PASS
- Код теста:
```python
def test_inv_4_p1_fit_line_is_red_executed():
    """INV-4 (исполняемо): у probplot прямая сравнения — красная (как написано в ключе П1)."""
    import matplotlib
    import matplotlib.pyplot as plt
    import numpy as np
    from scipy import stats
    fig, ax = plt.subplots()
    try:
        x = np.random.default_rng(0).standard_normal(200)
        stats.probplot((x - x.mean()) / x.std(), dist="norm", plot=ax)
        fit = ax.get_lines()[-1]
        assert matplotlib.colors.to_hex(fit.get_color()) == "#ff0000", fit.get_color()
        assert ax.get_xlabel() == "Theoretical quantiles" and ax.get_ylabel() == "Ordered Values"
    finally:
        plt.close(fig)
```
- Лог:
```
tests/test_V6.py::test_inv_4_p1_fit_line_is_red_executed PASSED          [ 68%]
```

- Тест: `tests/test_V6.py::test_inv_4_p1_p2_keys_match_code`
- Статус: PASS
- Код теста:
```python
def test_inv_4_p1_p2_keys_match_code():
    """INV-4: «квантили N(0, 1)», «стандартизованные» ↔ (m - m.mean()) / m.std(); «логарифмическ», «шестой»,
    «0.01 = 1 п.п.» ↔ ровно один set_yscale("log") на шестой панели."""
    _assert_inv4(REV_NB["P1"]["cells"], REV_NB["P2"]["cells"])
```
- Лог:
```
tests/test_V6.py::test_inv_4_p1_p2_keys_match_code PASSED                [ 64%]
```

- Тест: `tests/test_V6.py::test_inv_4_p2_sample_size_is_total_and_executed_output_matches`
- Статус: PASS
- Код теста:
```python
def test_inv_4_p2_sample_size_is_total_and_executed_output_matches():
    """INV-4 (П2): N — общее число (обе группы): вывод adba2f96 «N = X (A: a, B: b)» с a + b ≈ X (±1)."""
    cells = REV_NB["P2"]["cells"]
    out = _out_text(_by(cells, "adba2f96"))
    m = re.search(r"N = ([\d,]+)\s+\(A: ([\d,]+), B: ([\d,]+)\)", out)
    assert m, f"в выводе adba2f96 нет строки «N = … (A: …, B: …)»: {out[:200]!r}"
    n, a, b = (int(x.replace(",", "")) for x in m.groups())
    assert abs(a + b - n) <= 1, f"A + B = {a + b} != N = {n}"
    src = _src(_by(cells, "491c830f"))
    assert "Зависимость общего размера выборки от параметров теста" in src and 'ax.set_ylabel("N")' in src
    assert '"Абсолютный MDE, доли"' in src, "491c830f: нет подписи «Абсолютный MDE, доли»"
    assert "MDE, SHARE_B = 0.70, 0.01, 0.20" in _src(_by(cells, "adba2f96")), "adba2f96: MDE = 0.01 не найден"
```
- Лог:
```
tests/test_V6.py::test_inv_4_p2_sample_size_is_total_and_executed_output_matches PASSED [ 72%]
```

### INV-5: Токены чисел новых ячеек ⊂ {0.05, 5%, 94%, 95%, 1.96, 0.01, 1, 10, 0}; литералы-источники найдены в названных ячейках; коммиты «V6:» только в белом списке; в ноутбуках нет удалённых строк; сборка сайта — код 0.
- Группа тестов: Числа ключей, регрессия (коммиты, пустые удаления, согласование test_B04/test_Q11, сборка сайта)

- Тест: `tests/test_V6.py::test_inv_5_build_site_exit_zero`
- Статус: PASS
- Код теста:
```python
def test_inv_5_build_site_exit_zero(built_site):
    """INV-5: сборка сайта после V6 отрабатывает с кодом 0."""
    assert built_site.proc.returncode == 0, (built_site.proc.stderr or "")[-2000:]
```
- Лог:
```
tests/test_V6.py::test_inv_5_build_site_exit_zero PASSED                 [100%]
```

- Тест: `tests/test_V6.py::test_inv_5_commits_only_allowed_files_and_pure_insertions`
- Статус: PASS
- Код теста:
```python
def test_inv_5_commits_only_allowed_files_and_pure_insertions():
    """INV-5: коммиты «V6:» меняют только файлы из Границ (+ согласование test_B04/test_Q11); ноутбуки — только вставка."""
    commits = _git("log", "--format=%H", "--grep=^V6:").split()
    assert commits, "нет коммитов «V6:»"
    for c in commits:
        files = [f for f in _git("show", "--name-only", "--format=", c).splitlines() if f.strip()]
        for f in files:
            assert any(p.search(f) for p in WHITELIST), f"коммит {c[:9]}: файл вне белого списка: {f}"
    for k, path in NB.items():
        stat = _git("diff", "--numstat", BASE, REV, "--", path).split()
        assert stat and stat[1] == "0", f"{k}: есть удалённые строки ({stat})"
```
- Лог:
```
tests/test_V6.py::test_inv_5_commits_only_allowed_files_and_pure_insertions PASSED [ 92%]
```

- Тест: `tests/test_V6.py::test_inv_5_number_sources_exist`
- Статус: PASS
- Код теста:
```python
def test_inv_5_number_sources_exist():
    """INV-5: у литералов, на которые ссылаются ключи, есть источник в названных ячейках."""
    g68 = _src(_by(REV_NB["13"]["cells"], "gen068"))
    assert "hdi_prob: float = 0.94" in g68 and "94% HDI" in _src(_by(REV_NB["13"]["cells"], "v6-13-uplift-key"))  # 94%
    ca = _src(_by(REV_NB["05"]["cells"], "ca58aa370a30"))
    assert "95% ДИ Уилсона" in ca and "method='wilson'" in ca  # 95%
    assert "1.96 *" in _src(_by(REV_NB["05"]["cells"], "cc9b9c245a5f"))  # 1.96 (outliers)
    assert "xerr=1.96 *" in _src(_by(REV_NB["05"]["cells"], "9aaf00dc248c"))  # 1.96 (ML)
    p2 = REV_NB["P2"]["cells"]
    assert "MDE, SHARE_B = 0.70, 0.01, 0.20" in _src(_by(p2, "adba2f96"))  # 0.01
    k13 = _src(_by(REV_NB["13"]["cells"], "v6-13-uplift-key"))
    assert "0.05 = +5%" in k13  # пример перевода долей в процент (единица, не результат)
    earlier13 = "".join(_src(c) for c in REV_NB["13"]["cells"][:_idx(REV_NB["13"]["cells"], "v6-13-uplift-key")]
                        if c.get("cell_type") == "code")
    assert "0.05" in earlier13 or "0.05" in "".join(
        _out_text(c) for c in REV_NB["13"]["cells"][:_idx(REV_NB["13"]["cells"], "v6-13-uplift-key")]), \
        "в 13 выше ключа нет 0.05"
```
- Лог:
```
tests/test_V6.py::test_inv_5_number_sources_exist PASSED                 [ 84%]
```

- Тест: `tests/test_V6.py::test_inv_5_numbers_in_new_cells_are_allowed`
- Статус: PASS
- Код теста:
```python
def test_inv_5_numbers_in_new_cells_are_allowed():
    """INV-5: токены чисел в 7 ключах ⊂ ALLOWED_TOKENS = {0.05, 5%, 94%, 95%, 1.96, 0.01, 1, 10, 0}."""
    _assert_numbers(_new_texts())
```
- Лог:
```
tests/test_V6.py::test_inv_5_numbers_in_new_cells_are_allowed PASSED     [ 80%]
```

- Тест: `tests/test_V6.py::test_inv_5_p2_log_decade_wording_matches_code`
- Статус: PASS
- Код теста:
```python
def test_inv_5_p2_log_decade_wording_matches_code():
    """INV-5 (числа): «каждое деление — умножение N в 10 раз» — основание log-шкалы 10 (set_yscale('log') по умолчанию base 10)."""
    k2 = _src(_by(REV_NB["P2"]["cells"], "v6-p2-sample-size-key"))
    assert "каждое деление — умножение N в 10 раз" in k2
    import matplotlib
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots()
    try:
        ax.set_yscale("log")
        assert ax.yaxis.get_transform().base == 10
    finally:
        plt.close(fig)
```
- Лог:
```
tests/test_V6.py::test_inv_5_p2_log_decade_wording_matches_code PASSED   [ 88%]
```

- Тест: `tests/test_V6.py::test_inv_5_test_b04_test_q11_changes_are_index_and_id_only`
- Статус: PASS
- Код теста:
```python
def test_inv_5_test_b04_test_q11_changes_are_index_and_id_only():
    """INV-5 (согласование): правки test_B04/test_Q11 — только сдвиг индекса 80→81 и разрешённый id
    v6-p2-sample-size-key; после нормализации AST совпадает с BASE. Ослабления нет."""
    import ast as _ast

    def _strip_docs(tree):
        for node in _ast.walk(tree):
            if isinstance(node, (_ast.Module, _ast.FunctionDef, _ast.AsyncFunctionDef, _ast.ClassDef)) and node.body:
                first = node.body[0]
                if isinstance(first, _ast.Expr) and isinstance(getattr(first, "value", None), _ast.Constant) \
                        and isinstance(first.value.value, str):
                    node.body = node.body[1:] or [_ast.Pass()]
        return tree

    class Norm(_ast.NodeTransformer):
        def visit_Assign(self, node):
            if any(getattr(t, "id", None) == "later" for t in node.targets):
                return None
            return self.generic_visit(node)

        def visit_BinOp(self, node):
            self.generic_visit(node)
            if isinstance(node.op, _ast.Sub) and isinstance(node.right, _ast.Name) and node.right.id == "later":
                return node.left
            return node

        def visit_Constant(self, node):
            if node.value == 81 and isinstance(node.value, int):
                return _ast.copy_location(_ast.Constant(value=80), node)
            return node

    for path in ("tests/test_B04.py", "tests/test_Q11.py"):
        rev_src = _git("show", f"{REV}:{path}")
        base_src = _git("show", f"{BASE}:{path}")
        rev_tree = _strip_docs(_ast.parse(rev_src))
        base_tree = _strip_docs(_ast.parse(base_src))
        norm = _ast.fix_missing_locations(Norm().visit(rev_tree))
        assert _ast.dump(norm) == _ast.dump(base_tree), f"{path}: правка сверх сдвига индекса и разрешённого id"
    # разрешённый id: в test_B04 исключается ровно один id, без других послаблений
    b04 = _git("show", f"{REV}:tests/test_B04.py")
    assert b04.count('later = {"v6-p2-sample-size-key"}') == 1
```
- Лог:
```
tests/test_V6.py::test_inv_5_test_b04_test_q11_changes_are_index_and_id_only PASSED [ 96%]
```

### Детекторы (BASE и мутанты)

- Тест: `tests/test_V6.py::test_detector_base_is_red`
- Статус: PASS
- Код теста:
```python
def test_detector_base_is_red():
    """Детектор: на BASE (до V6) все проверки INV-1…INV-4 красные — ключей нет, значит проверки не пустые."""
    with pytest.raises(AssertionError):
        _assert_inv2(BASE_NB["05"]["cells"])
    with pytest.raises(AssertionError):
        _assert_inv3(BASE_NB["13"]["cells"])
    with pytest.raises(AssertionError):
        _assert_inv4(BASE_NB["P1"]["cells"], BASE_NB["P2"]["cells"])
    for nid, nbk, anchor in INSERTS:
        with pytest.raises(AssertionError):
            _assert_anchor(BASE_NB[nbk]["cells"], nid, anchor)
```
- Лог:
```
tests/test_V6.py::test_detector_base_is_red PASSED                       [100%]
```

## Непокрытые инварианты

Все INV-1…INV-5 покрыты машинно. Не машинно проверяется: понятность и полнота объяснений для читателя (например, «Как читать» — дидактическое качество), соответствие подписей смыслу. Эти вопросы — для ревьюера и курса; тестер проверяет только факты, названные в тексте (тип интервала, шкала, цвет линий, порядок ячеек, числа).

## Вспомогательные предикаты (общий код теста)

```python
def _assert_anchor(cells, nid, anchor):
    """INV-1: новая ячейка сразу после якоря."""
    assert _idx(cells, nid) == _idx(cells, anchor) + 1, f"{nid} не сразу после {anchor}"

def _assert_rest_equal(cells, base_cells):
    """INV-1: после удаления v6-ячеек список равен BASE (json-равенство и побайтное сравнение JSON-текста)."""
    rest = [c for c in cells if not _is_v6(c)]
    assert len(rest) == len(base_cells), f"число ячеек вне v6: {len(rest)} != {len(base_cells)}"
    for i, (a, b) in enumerate(zip(rest, base_cells)):
        assert a == b, f"ячейка {i} ({_cid(b)}) отличается от BASE"
        assert json.dumps(a, ensure_ascii=False, indent=1, sort_keys=True) == \
            json.dumps(b, ensure_ascii=False, indent=1, sort_keys=True), f"ячейка {i}: текст JSON отличается"

def _assert_format(cell, minor):
    """INV-1: формат новой ячейки по nbformat_minor."""
    if minor == 0:
        assert set(cell) == {"cell_type", "metadata", "source"}, f"ключи: {sorted(cell)}"
        assert cell["metadata"] == {"id": _cid(cell)}, f"metadata: {cell['metadata']}"
    else:
        assert set(cell) == {"cell_type", "id", "metadata", "source"}, f"ключи: {sorted(cell)}"
        assert cell["id"] == _cid(cell) and cell["metadata"] == {}, f"id/metadata: {cell.get('id')}, {cell['metadata']}"
    assert cell["cell_type"] == "markdown"
    assert isinstance(cell["source"], list), "source должен быть списком строк"

def _assert_inv2(cells):
    """INV-2 (05): тип интервала в ключах совпадает с кодом (Уилсон, ±1.96 SD, √R, пунктир)."""
    ca = _src(_by(cells, "ca58aa370a30"))
    assert "method='wilson'" in ca, "ca58aa370a30: нет method='wilson'"
    k_rates = _src(_by(cells, "v6-05-plot-rates-key"))
    assert "Уилсон" in k_rates and "95%" in k_rates, "v6-05-plot-rates-key: нет «Уилсон» или «95%»"
    k_ml = _src(_by(cells, "v6-05-ml-key"))
    assert "1.96 SD" in k_ml and "Уилсон" in k_ml, "v6-05-ml-key: нет «1.96 SD» или «Уилсон»"
    ml = _src(_by(cells, "9aaf00dc248c"))
    assert "xerr=1.96 *" in ml and "plot_rates(axes[1" in ml, "9aaf00dc248c: нет xerr=1.96 * или plot_rates(axes[1"
    k_out = _src(_by(cells, "v6-05-outliers-key"))
    assert "√R" in k_out, "v6-05-outliers-key: нет «√R»"
    cc = _src(_by(cells, "cc9b9c245a5f"))
    assert "np.sqrt(OUTLIER_CONFIG" in cc, "cc9b9c245a5f: нет np.sqrt(OUTLIER_CONFIG"
    assert "plot_rates(axes[0]" in cc and "axes[1].errorbar(" in cc, "cc9b9c245a5f: нет левой plot_rates / правого errorbar"
    assert "linestyle='--'" in cc and "OUTLIER_TRUE_EFFECT" in cc, "cc9b9c245a5f: пунктир истинного эффекта не найден"
    assert "reference=ALPHA" in _src(_by(cells, "ca58aa370a30")) or "axvline(reference" in _src(_by(cells, "ca58aa370a30")), \
        "ca58aa370a30: нет axvline(reference (пунктир α)"

def _assert_inv3(cells):
    """INV-3 (13): ключ к uplift_panel — после gen068 и раньше первого вызова uplift_panel(."""
    key = _src(_by(cells, "v6-13-uplift-key"))
    for s in ("94% HDI", "Красная", "Зелёная", "в долях"):
        assert s in key, f"v6-13-uplift-key: нет «{s}»"
    g = _src(_by(cells, "gen068"))
    for s in ("hdi_prob: float = 0.94", "axvline(0, color=RED", "axvspan(", "color=GREEN"):
        assert s in g, f"gen068: нет «{s}»"
    assert _idx(cells, "v6-13-uplift-key") == _idx(cells, "gen068") + 1, "ключ не сразу после gen068"
    calls = [i for i, c in enumerate(cells)
             if c.get("cell_type") == "code" and re.search(r"(?<!def )\buplift_panel\(", _src(c))]
    assert calls, "нет ни одной code-ячейки с вызовом uplift_panel("
    assert _idx(cells, "v6-13-uplift-key") < calls[0], \
        f"ключ (индекс {_idx(cells, 'v6-13-uplift-key')}) стоит не раньше первого вызова (индекс {calls[0]})"
    assert _cid(cells[calls[0]]) == "gen071", f"первый вызов — {_cid(cells[calls[0]])}, ожидался gen071"

def _assert_inv4(p1_cells, p2_cells):
    """INV-4 (П1, П2): ключи совпадают с кодом."""
    k1 = _src(_by(p1_cells, "v6-p1-qq-axes"))
    assert "квантили $N(0, 1)$" in k1 and "стандартизованные" in k1, "v6-p1-qq-axes: нет «квантили $N(0, 1)$» / «стандартизованные»"
    qq = _src(_by(p1_cells, "6138f219"))
    assert "(m - m.mean()) / m.std()" in qq, "6138f219: нет (m - m.mean()) / m.std()"
    k2 = _src(_by(p2_cells, "v6-p2-sample-size-key"))
    for s in ("логарифмическ", "шестой", "0.01 = 1 п.п."):
        assert s in k2, f"v6-p2-sample-size-key: нет «{s}»"
    src = _src(_by(p2_cells, "491c830f"))
    assert src.count('set_yscale("log")') == 1, "491c830f: set_yscale(\"log\") должен быть ровно один"
    tree = ast.parse(src)
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "attr", None) == "set_yscale"]
    assert len(calls) == 1, "491c830f: вызовов set_yscale не один"
    enclosing = [n for n in ast.walk(tree) if isinstance(n, ast.If) and any(x is calls[0] for x in ast.walk(n))]
    assert enclosing and any("p_a_rel" in ast.unparse(n.test) for n in enclosing), \
        "491c830f: set_yscale не внутри ветки p_a_rel (шестая панель)"
    panels = [n for n in ast.walk(tree) if isinstance(n, ast.Assign) and any(
        getattr(t, "id", None) == "panels" for t in n.targets)][0].value
    assert len(panels.elts) == 6 and panels.elts[5].elts[0].value == "p_a_rel", "491c830f: шестая панель — не p_a_rel"

def _assert_numbers(new_cells_with_text):
    """INV-5: токены чисел в новых ячейках ⊂ ALLOWED_TOKENS."""
    for nid, text in new_cells_with_text:
        tokens = set(re.findall(r"\d+(?:[.,]\d+)?%?", text))
        unknown = tokens - ALLOWED_TOKENS
        assert not unknown, f"{nid}: числа вне разрешённого набора {sorted(unknown)}"
```

## Структурный прогон корпуса (не-slow)

```
Полный не-slow прогон корпуса НЕ ЗАВЕРШЁН: фоновый процесс оборвался на ~35% без итоговой строки (лог full_fast3.log). Блокер среды, не результат. Целевые регрессии: test_B04, test_Q11, test_Q02, test_B10c, test_B06b, test_Q01 (-m 'not slow') — 152 passed, 7 deselected (base_run.log).
```

## Полный лог прогона `tests/test_V6.py`

```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
cachedir: .pytest_cache
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 26 items / 1 deselected / 25 selected

tests/test_V6.py::test_inv_1_new_cells_present_once_and_anchored PASSED  [  4%]
tests/test_V6.py::test_inv_1_rest_of_notebooks_equal_base PASSED         [  8%]
tests/test_V6.py::test_inv_1_format_by_nbformat_minor PASSED             [ 12%]
tests/test_V6.py::test_inv_1_spec_text_verbatim PASSED                   [ 16%]
tests/test_V6.py::test_inv_1_spec_anchor_column_matches PASSED           [ 20%]
tests/test_V6.py::test_inv_1_q02_order_in_05_kept PASSED                 [ 24%]
tests/test_V6.py::test_inv_1_detector_insert_before_anchor_is_red PASSED [ 28%]
tests/test_V6.py::test_inv_1_detector_rest_mutation_is_red PASSED        [ 32%]
tests/test_V6.py::test_inv_2_05_keys_match_code PASSED                   [ 36%]
tests/test_V6.py::test_inv_2_wilson_is_95_percent_default PASSED         [ 40%]
tests/test_V6.py::test_inv_2_04_scenarios_key_matches_code PASSED        [ 44%]
tests/test_V6.py::test_inv_2_detector_wilson_to_normal_is_red PASSED     [ 48%]
tests/test_V6.py::test_inv_3_13_key_matches_code_and_position PASSED     [ 52%]
tests/test_V6.py::test_inv_3_13_extra_claims_about_plot PASSED           [ 56%]
tests/test_V6.py::test_inv_3_detector_key_after_gen071_is_red PASSED     [ 60%]
tests/test_V6.py::test_inv_4_p1_p2_keys_match_code PASSED                [ 64%]
tests/test_V6.py::test_inv_4_p1_fit_line_is_red_executed PASSED          [ 68%]
tests/test_V6.py::test_inv_4_p2_sample_size_is_total_and_executed_output_matches PASSED [ 72%]
tests/test_V6.py::test_inv_4_detector_p2_second_yscale_is_red PASSED     [ 76%]
tests/test_V6.py::test_inv_5_numbers_in_new_cells_are_allowed PASSED     [ 80%]
tests/test_V6.py::test_inv_5_number_sources_exist PASSED                 [ 84%]
tests/test_V6.py::test_inv_5_p2_log_decade_wording_matches_code PASSED   [ 88%]
tests/test_V6.py::test_inv_5_commits_only_allowed_files_and_pure_insertions PASSED [ 92%]
tests/test_V6.py::test_inv_5_test_b04_test_q11_changes_are_index_and_id_only PASSED [ 96%]
tests/test_V6.py::test_detector_base_is_red PASSED                       [100%]

======================= 25 passed, 1 deselected in 4.42s =======================
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
cachedir: .pytest_cache
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 26 items / 25 deselected / 1 selected

tests/test_V6.py::test_inv_5_build_site_exit_zero PASSED                 [100%]

======================= 1 passed, 25 deselected in 3.44s =======================
```
