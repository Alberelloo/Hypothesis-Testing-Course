# Тест-отчёт V12

## Сводка
- Инвариантов в спеке: 4 (INV-1…INV-4; INV-3 включает коммиты «V12:» и мутационный детектор)
- Покрыто тестами: 4 из 4 (8 тест-функций: 4 инварианта + 3 детектора + проверка белого списка коммитов)
- Прошло / упало: 8 / 0 (`tests/test_V12.py`, полный прогон с slow, 243 с)
- Вердикт тестера: ALL_PASS
- Оговорки: INV-4 сверяет расхождения с решением формана (`{gen031, gen033}`), а не с буквальным «все равны REV»; быстрый набор корпуса не завершён (см. «Непокрытые»).

## По инвариантам

### INV-1
- Тест: `tests/test_V12.py::test_inv_1_policy_styles_distinct_and_same_on_both_axes`
- Статус: PASS
- Примечание: крит. 1, 2; контентный; детектор на BASE — test_inv_1_detector_base_fails (PASS: падает)

- Код теста (функция):
```python
def test_inv_1_policy_styles_distinct_and_same_on_both_axes(rev_raw):
    """INV-1 (крит. 1, 2): шесть политик различимы парой (стиль, маркер); одинаковы на обеих панелях."""
    ns, fig = _build(rev_raw)
    try:
        _check_inv1(ns, fig)
    finally:
        import matplotlib.pyplot as plt
        plt.close("all")
```

- Лог:
```
tests/test_V12.py::test_inv_1_policy_styles_distinct_and_same_on_both_axes PASSED [ 12%]
```

### INV-2
- Тест: `tests/test_V12.py::test_inv_2_single_figure_legend_outside_axes`
- Статус: PASS
- Примечание: крит. 3; контентный; детектор — test_inv_2_detector_base_fails (PASS: падает)

- Код теста (функция):
```python
def test_inv_2_single_figure_legend_outside_axes(rev_raw):
    """INV-2 (крит. 3): одна легенда уровня фигуры, у осей нет, 6 записей по POLICIES, не пересекает оси."""
    ns, fig = _build(rev_raw)
    try:
        _check_inv2(ns, fig)
    finally:
        import matplotlib.pyplot as plt
        plt.close("all")
```

- Лог:
```
tests/test_V12.py::test_inv_2_single_figure_legend_outside_axes PASSED   [ 37%]
```

### INV-3
- Тест: `tests/test_V12.py::test_inv_3_structure_vs_base`
- Статус: PASS
- Примечание: крит. 4; структурный; детектор — test_inv_3_detector_mutated_table_fails (PASS: мутация gen025 ловится); коммиты — test_inv_3_commits_within_whitelist (PASS)

- Код теста (функция):
```python
def test_inv_3_structure_vs_base(base_raw, rev_raw):
    """INV-3 (крит. 4; Q-INV-D): вне gen023/gen025/gen028 ячейки равны BASE; gen023 = эталон; таблицы = BASE."""
    _check_inv3(json.loads(base_raw), json.loads(rev_raw), base_raw, rev_raw)
```

- Лог:
```
tests/test_V12.py::test_inv_3_structure_vs_base PASSED                   [ 62%]
```

### INV-4
- Тест: `tests/test_V12.py::test_inv_4_rerun_text_outputs_equal_rev`
- Статус: PASS (с исключениями решения формана)
- Примечание: slow; полное перевыполнение 14 в .venv-tests

- Код теста (функция):
```python
def test_inv_4_rerun_text_outputs_equal_rev(tmp_path, rev_raw):
    """INV-4 (slow): полное исполнение REV в .venv-tests; тексты выводов code-ячеек равны REV.

    Протокол specs/V7.md: backend=None (inline PNG), шрифт Arial -> Liberation Sans через IPYTHONDIR,
    cell_timeout=1800. Тексты: stream, text/plain, text/html; `<Figure size …>` не сравнивается.
    Расхождения: ровно EXPECTED_RERUN_MISMATCH (решение формана); любое другое — FAIL.
    """
    from exec_helpers import execute_notebook

    ipy = tmp_path / "ipython"
    startup = ipy / "profile_default" / "startup"
    startup.mkdir(parents=True)
    (startup / "00-arial-alias.py").write_text(
        "import dataclasses\n"
        "from matplotlib import font_manager as fm\n"
        "fm.fontManager.ttflist += [dataclasses.replace(e, name='Arial') for e in fm.fontManager.ttflist\n"
        "                          if e.name == 'Liberation Sans']\n", encoding="utf-8")
    cwd = tmp_path / "lesson"
    cwd.mkdir()

    rev_nb = json.loads(rev_raw)
    import nbformat
    # nbformat.reads приводит source/текст выводов к строкам (nbclient требует строку в source)
    run = execute_notebook(nbformat.reads(rev_raw, as_version=4), cwd=cwd, backend=None, cell_timeout=1800,
                           total_timeout=3600, extra_env={"IPYTHONDIR": str(ipy)})
    run_nb = json.loads(json.dumps(run))

    def texts(cell):
        out = []
        for o in cell.get("outputs", []):
            if o["output_type"] == "stream":
                out.append(("stream", o["name"], "".join(o["text"]).replace(str(cwd), "<DIR>")))
            elif o["output_type"] in ("display_data", "execute_result"):
                for k in ("text/plain", "text/html"):
                    if k in o.get("data", {}):
                        t = "".join(o["data"][k]).replace(str(cwd), "<DIR>")
                        if k == "text/plain" and o["output_type"] == "display_data" and FIG_SIZE_RE.match(t.strip()):
                            continue
                        out.append((o["output_type"], k, t))
        return out

    rev_codes = [c for c in rev_nb["cells"] if c["cell_type"] == "code"]
    run_codes = [c for c in run_nb["cells"] if c["cell_type"] == "code"]
    assert [_cell_id(c) for c in rev_codes] == [_cell_id(c) for c in run_codes], "состав code-ячеек"
    mismatch = {}
    for cr, cn in zip(rev_codes, run_codes):
        if texts(cr) != texts(cn):
            mismatch[_cell_id(cr)] = (texts(cr), texts(cn))
    print(f"\nINV-4: расхождения текстов выводов: {sorted(mismatch)}")
    for cid, (a, b) in mismatch.items():
        print(f"--- {cid}\nREV: {a!r}\nRE : {b!r}"[:1500])
    assert set(mismatch) == EXPECTED_RERUN_MISMATCH, \
        f"расхождения {sorted(mismatch)} != ожидаемых {sorted(EXPECTED_RERUN_MISMATCH)}"
```

- Лог:
```
tests/test_V12.py::test_inv_4_rerun_text_outputs_equal_rev PASSED        [100%]
```

### Вспомогательные функции проверок
```python
def _check_inv1(ns, fig):
    """INV-1: шесть политик различимы парой (стиль, маркер); одинаковы на обеих панелях."""
    policies = ns["POLICIES"]
    styles = ns.get("POLICY_STYLES", {})
    names = list(policies)
    assert len(fig.axes) == 2, f"осей {len(fig.axes)}"
    per_axis = []
    for i, ax in enumerate(fig.axes):
        lines = _data_lines(ax)
        assert len(lines) == 6, f"ось {i}: линий с данными {len(lines)}, ожидалось 6"
        per_axis.append(lines)
    for k, name in enumerate(names):
        assert name in styles, f"нет стиля для политики {name!r} в POLICY_STYLES"
        st = styles[name]
        for i, lines in enumerate(per_axis):
            ln = lines[k]
            assert ln.get_color() == policies[name][1], f"ось {i}, {name!r}: цвет {ln.get_color()!r}"
            assert ln.get_linestyle() == st["linestyle"], f"ось {i}, {name!r}: стиль {ln.get_linestyle()!r}"
            assert ln.get_marker() == st["marker"] and ln.get_marker() != "None", \
                f"ось {i}, {name!r}: маркер {ln.get_marker()!r}"
    pairs = [(styles[n]["linestyle"], styles[n]["marker"]) for n in names]
    assert len(set(pairs)) == 6, f"пары (стиль, маркер) не попарно различны: {pairs}"
    u, b = styles["UCB1"], styles["Bayesian UCB, c = 3"]
    assert u["linestyle"] != b["linestyle"] and u["marker"] != b["marker"], f"UCB1 {u} и Bayesian UCB {b}"


def _check_inv2(ns, fig):
    """INV-2: одна легенда уровня фигуры, вне осей, 6 записей в порядке POLICIES, не пересекает оси."""
    assert len(fig.legends) == 1, f"легенд уровня фигуры: {len(fig.legends)}"
    for i, ax in enumerate(fig.axes):
        assert ax.get_legend() is None, f"ось {i}: есть легенда осей"
    leg = fig.legends[0]
    texts = [t.get_text() for t in leg.get_texts()]
    assert texts == list(ns["POLICIES"]), f"тексты легенды: {texts}"
    renderer = fig.canvas.get_renderer()
    bb = leg.get_window_extent(renderer)
    fb = fig.bbox
    assert bb.x0 >= fb.x0 and bb.y0 >= fb.y0 and bb.x1 <= fb.x1 and bb.y1 <= fb.y1, \
        f"легенда {bb.bounds} не внутри фигуры {fb.bounds}"
    for i, ax in enumerate(fig.axes):
        tb = ax.get_tightbbox(renderer)
        assert not bb.overlaps(tb), f"легенда {bb.bounds} пересекает tightbbox оси {i} {tb.bounds}"
        assert not bb.overlaps(ax.get_window_extent(renderer)), f"легенда пересекает оси {i}"


def _check_inv3(base_nb, rev_nb, base_raw, rev_raw):
    """INV-3: различия BASE->REV только в gen023 (source), gen025/gen028 (outputs), таблицы равны BASE."""
    ids_b = [_cell_id(c) for c in base_nb["cells"]]
    ids_r = [_cell_id(c) for c in rev_nb["cells"]]
    assert ids_b == ids_r, "состав и порядок ячеек различаются"
    for cb, cr in zip(base_nb["cells"], rev_nb["cells"]):
        cid = _cell_id(cb)
        if cid in CHANGED:
            continue
        assert cb == cr, f"ячейка {cid} вне изменённых различается с BASE"

    # gen023: только source; эталон строится из BASE
    cb, cr = _cell(base_nb, "gen023"), _cell(rev_nb, "gen023")
    assert {k: v for k, v in cb.items() if k != "source"} == {k: v for k, v in cr.items() if k != "source"}, \
        "gen023: различаются поля кроме source"
    m = RECT_RE.search("".join(cr["source"]))
    assert m, "в REV gen023 нет plt.tight_layout(rect=(0, x, 1, 1))"
    assert 0.08 <= float(m.group(1)) <= 0.22, f"нижняя граница rect {m.group(1)} вне [0.08, 0.22]"
    base_src = "".join(cb["source"])
    rev_src = "".join(cr["source"])
    assert _policies_block(base_src) in rev_src, "блок POLICIES изменён"
    expected = _expected_gen023(base_src, m.group(1))
    assert rev_src == expected, "gen023: source не равен эталону BASE + правки спеки"

    # ключи POLICY_STYLES совпадают с ключами POLICIES (строки скопированы из POLICIES)
    keys_pol = re.findall(r"^    '([^']+)': \(", _policies_block(base_src), re.M)
    keys_sty = re.findall(r"^    '([^']+)': dict\(", POLICY_STYLES_BLOCK, re.M)
    assert keys_sty == keys_pol, f"ключи POLICY_STYLES {keys_sty} != POLICIES {keys_pol}"

    # gen025, gen028: различается только outputs; таблицы (execute_result) и text/plain display равны BASE
    for cid in TABLE_CELLS:
        cb, cr = _cell(base_nb, cid), _cell(rev_nb, cid)
        assert {k: v for k, v in cb.items() if k != "outputs"} == {k: v for k, v in cr.items() if k != "outputs"}, \
            f"{cid}: различаются поля кроме outputs"
        ob, orr = cb["outputs"], cr["outputs"]
        assert [o["output_type"] for o in ob] == [o["output_type"] for o in orr], f"{cid}: типы выводов"
        exe_b = [o for o in ob if o["output_type"] == "execute_result"]
        exe_r = [o for o in orr if o["output_type"] == "execute_result"]
        assert len(exe_b) == len(exe_r) == 1, f"{cid}: execute_result"
        # сравнивается содержимое текста (nbformat допускает list строк и одну строку; см. отчёт, наблюдение о формате)
        for k in ("text/plain", "text/html"):
            assert "".join(exe_r[0]["data"][k]) == "".join(exe_b[0]["data"][k]), f"{cid}: {k} таблицы"
        disp_b = [o for o in ob if o["output_type"] == "display_data"]
        disp_r = [o for o in orr if o["output_type"] == "display_data"]
        assert ["".join(o["data"]["text/plain"]) for o in disp_r] == \
            ["".join(o["data"]["text/plain"]) for o in disp_b], f"{cid}: text/plain display_data"
        pngs_r = [o["data"]["image/png"] for o in disp_r if "image/png" in o["data"]]
        pngs_b = [o["data"]["image/png"] for o in disp_b if "image/png" in o["data"]]
        assert len(pngs_r) == 1, f"{cid}: PNG в REV {len(pngs_r)}, ожидался ровно 1"
        assert pngs_r[0] != pngs_b[0], f"{cid}: PNG не изменился относительно BASE (правка не перенесена)"

    # формат: round-trip indent 2 для BASE и REV
    for raw in (base_raw, rev_raw):
        assert json.dumps(json.loads(raw), indent=2, ensure_ascii=False) + "\n" == raw, "round-trip indent 2"
```

### Детекторы (тест-функции)
```python
def test_inv_1_detector_base_fails(base_raw):
    """Детектор INV-1: на BASE все линии сплошные без маркера -> проверка обязана упасть."""
    ns, fig = _build(base_raw)
    try:
        with pytest.raises(AssertionError):
            _check_inv1(ns, fig)
    finally:
        import matplotlib.pyplot as plt
        plt.close("all")

def test_inv_2_detector_base_fails(base_raw):
    """Детектор INV-2: на BASE легенда у axes[0] -> проверка обязана упасть."""
    ns, fig = _build(base_raw)
    try:
        with pytest.raises(AssertionError):
            _check_inv2(ns, fig)
    finally:
        import matplotlib.pyplot as plt
        plt.close("all")

def test_inv_3_detector_mutated_table_fails(base_raw, rev_raw):
    """Детектор INV-3: мутация таблицы gen025 (617.146 -> 617.147) в памяти -> проверка обязана упасть."""
    mutated = copy.deepcopy(json.loads(rev_raw))
    for o in _cell(mutated, "gen025")["outputs"]:
        if o["output_type"] == "execute_result":
            o["data"]["text/plain"] = "".join(o["data"]["text/plain"]).replace("617.146", "617.147")
    assert mutated != json.loads(rev_raw), "мутация не применилась"
    with pytest.raises(AssertionError):
        _check_inv3(json.loads(base_raw), mutated, base_raw, rev_raw)

def test_inv_3_commits_within_whitelist():
    """INV-3: коммиты «V12:» касаются только файлов белого списка."""
    bad = []
    for commit, files in _rev_commit_files().items():
        for f in files:
            if not any(fnmatch.fnmatch(f, p) for p in WHITELIST):
                bad.append((commit, f))
    assert not bad, f"файлы вне белого списка: {bad}"
```

## Наблюдения (не FAIL инварианта)
- Формат записи выводов `gen025`/`gen028` в REV отличается от BASE: в BASE `text/plain`/`text/html` — список строк (как у nbformat), в REV — одна строка. Содержимое побайтно совпадает после склейки (`''.join`), round-trip indent 2 выполняется. Спека (INV-3) требует равенства текста, не списка; протокол V7 п. 4 говорит «в том же формате, что BASE». Решение за ревьюером. Если нужно строго BASE-формат — перезапись ячеек списками строк.
- INV-4: расхождения `gen031` (виджет `interact`, в BASE `outputs == []`) и `gen033` (дрейф чисел 131.115→130.707 и т.д.) совпадают с решением формана. Буквально по INV-4 («все равны REV») тест бы упал на этих двух ячейках; тест проверяет равенство ровно этому множеству, а не «все равны».
- `tests/README.md`: строки про `test_V12.py` нет (в коммит тестера не входит, белый список допускает правку — добавляется отдельно, если форман сочтёт нужным).

## Непокрытые инварианты
- Все четыре инварианта покрыты. Визуальный критерий (различимость маркеров X и D на близких сериях Thompson и Bayesian UCB в правой панели) машинно не проверяется — это работа ревьюера по PNG (спека, «Риски»).
- Быстрый набор `pytest tests/ -m "not slow"`: прогон, запущенный тестером, не завершился (таймаут 1500 с на 32%, затем перезапуск остановлен по указанию формана). Полный корпус будет прогнан формана в конце блока. Частичный прогон: `test_B01`, `test_meta_structure` — 510 passed, 2 skipped (27 с, до перезапуска).

## Полный лог прогона
```
============================= test session starts ==============================
platform linux -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0 -- /root/Hypothesis-Testing-Course/.venv-tests/bin/python3.12
cachedir: .pytest_cache
rootdir: /root/Hypothesis-Testing-Course
plugins: platformdirs-4.14.8
collecting ... collected 8 items

tests/test_V12.py::test_inv_1_policy_styles_distinct_and_same_on_both_axes PASSED [ 12%]
tests/test_V12.py::test_inv_1_detector_base_fails PASSED                 [ 25%]
tests/test_V12.py::test_inv_2_single_figure_legend_outside_axes PASSED   [ 37%]
tests/test_V12.py::test_inv_2_detector_base_fails PASSED                 [ 50%]
tests/test_V12.py::test_inv_3_structure_vs_base PASSED                   [ 62%]
tests/test_V12.py::test_inv_3_detector_mutated_table_fails PASSED        [ 75%]
tests/test_V12.py::test_inv_3_commits_within_whitelist PASSED            [ 87%]
tests/test_V12.py::test_inv_4_rerun_text_outputs_equal_rev PASSED        [100%]

==================================== PASSES ====================================
___________________ test_inv_4_rerun_text_outputs_equal_rev ____________________
----------------------------- Captured stdout call -----------------------------

INV-4: расхождения текстов выводов: ['gen031', 'gen033']
--- gen031
REV: []
RE : [('display_data', 'text/plain', "interactive(children=(FloatSlider(value=5.0, description='База, %', max=50.0, min=1.0, step=1.0), FloatSlider(…")]
--- gen033
REV: [('stream', 'stdout', 'Размер группы A/B-теста: 8159\n'), ('execute_result', 'text/plain', '                     A/B, затем запуск  Thompson Sampling  \\\nВсего пользователей                                         \n16318                           81.590             25.335   \n40795                          131.115             33.479   \n163180                         378.741             43.366   \n\n                     Лучшая ручка в конце у TS  A/B запустил лучший  \nВсего пользователей                                                  \n16318                                    0.939                0.798  \n40795                                    0.980                0.798  \n163180                                   0.996                0.798  '), ('execute_result', 'text/html', '<div>\n<style scoped>\n    .dataframe tbody tr th:only-of-type {\n        vertical-align: middle;\n    }\n\n    .dataframe tbody tr th {\n        vertical-align: top;\n    }\n\n    .dataframe thead th {\n        text-align: right;\n    }\n</style>\n<table border="1" class="dataframe">\n  <thead>\n    <tr style="text-align: right;">\n      <th></th>\n      <th>A/B, затем запуск</th>\n      <th>Thompson Sampling</th>\n      <th>Лучшая ручка в конце у TS</th>\n      <th>A/B запустил лучший</th>\n    </tr>\n    <tr>\n      <th>Всего пользователей</th>\n      <th></th>\n      <th></th>\n      <th></th>\n      <th></th>\n    </tr>\n  </thead>\n  <tbody>\n    <tr>\n      <th>16318</th>\n
----------------------------- Captured stderr call -----------------------------
[IPKernelApp] WARNING | Kernel is running over TCP without encryption. All communication (including code and outputs) is sent in plain text and is susceptible to eavesdropping. Use IPC transport or launch with kernel manager-provisioned CurveZMQ keys to enable transport encryption.
======================== 8 passed in 243.09s (0:04:03) =========================
EXIT 0
```
