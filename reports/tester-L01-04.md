# L01-04 — отчёт тестера

**Спека:** `specs/L01-04.md` v1.3 (включая §14). **Проверенный коммит кодера:** `6516b51f`
(`L01-04: лекция 01, кадры демо и стражи по спеке v1.3`). **Ветка/worktree:**
`l01-04`, `.course-tools/work/l01-04`. **Роль:** тестер-исполнитель; окончательное решение — за
оркестратором GLM 5.4.

**Дополнения тестера (только `tests/test_L01_04.py`, отдельный коммит):** усилены уже существующие
проверки без ослабления assert'ов и добавлен один быстрый тест:
- INV-04: явная проверка истинной разности `-4.00` и маркера stdout A/A;
- INV-05: `test_l0104_05_broken_manifest_is_build_error` — no-op без манифеста, `BuildError` при
  несовпадении sha256 и при отсутствии ровно одной ячейки `cell_id`;
- INV-06: структурная проверка, что `read.js` не содержит `kernel.js`/`widgets.js`/`server.json`/`/api/`;
- INV-07: проверка отсутствия error-выводов во **всех** 71 ячейках свежего прогона и совпадения stdout
  **всех** code-ячеек с сохранённым (ранее проверялись только A/B-ячейки).

Итог: **все INV-L0104-01…07 подтверждены на проверенном дереве; провалов инвариантов не найдено.**
Это не окончательный PASS: см. открытые вопросы в конце, в частности ветку, не содержащую текущий `main`.

## 1. Фактические команды, rc и время

Окружение: `C:\Users\Ivano\Desktop\Hypothesis-Testing-Course\.venv-tests\Scripts\python.exe`
(`sys.executable` тестов), все команды — из worktree `l01-04`. Для нативных прогонов
`TEMP=TMP=TMPDIR=<worktree>/site_out/L01-04-tester-20270101/tmp`. Время — как его отчитал pytest
(для команд без pytest — фактическое время ожидания команды).

| Что запускалось | rc | Фактический результат / время |
|---|---:|---|
| `python -m pytest tests/test_L01_04.py -q -m "not slow"` (до дополнений тестера) | 0 | 7 passed, 1 deselected; 32.90 с |
| то же после дополнений тестера | 0 | 8 passed, 1 deselected; 13.86 с |
| `python -m pytest tests/test_L01_04.py -q -k "l0104_07"` (после дополнений; `backend=None`) | 0 | 1 passed, 8 deselected; 66.10 с; 1 warning zmq Proactor |
| `python site/build_site.py` | 0 | `env: lessons 24, slides 503`; 4.27 с |
| `python env/build.py --check` | 0 | «Итог: 24 из 24 ok»; 0.88 с |
| `python -m pytest tests/test_P1_06.py -q -m "not slow and not aggregator"` | 0 | 16 passed, 18 deselected; 24.67 с |
| `python -m pytest tests/test_ENV40.py -q -m "not slow and not aggregator"` | 0 | 11 passed; 44.72 с |
| `python -m pytest tests/test_ENV26.py -q` | 0 | 3 passed; 4.68 с |
| `python -m pytest tests/test_AI_core_untouched.py -q --basetemp=\\?\...\tmp\bai` | 0 | 17 passed; 4.16 с; extended-length basetemp из-за Windows >260 |
| `python -m pytest tests/test_L01_01.py -q -k "block_section or cluster_section"` | 0 | 2 passed; 0.90 с |
| `python -m pytest tests/test_L01_01.py -q` (весь файл) | 1 | 6 failed, 14 passed; 0.93 с — те же 6 давних красных, что на baseline (см. §5) |
| `python -m pytest tests/test_V1.py -q -m "not slow and not aggregator"` (basetemp на коротком `S:`) | 1 | 2 failed, 27 passed, 2 deselected; 11.89 с; оба красных — давний счётчик корпуса (см. §5) |
| `python -m pytest tests/test_ENV01.py -q -k "diff_within_whitelist"` | 1 | 1 failed, 22 deselected; 0.70 с; только чужой `.github/workflows/publish_versions.yml` (F7) |
| изолированный запуск `env/frames_l01.py` в копии дерева под `site_out` | 0 | «кадры l01: 20 шт.»; 20/20 PNG побайтно совпали с закоммиченными (sha256), 10.85 с |
| `fresh_exec_audit.py`: `execute_notebook(..., backend=None, lesson='01')` | 0 | 71 ячейка, 0 error-выводов, 12 image/png всего; 63.06 с |
| `registry_audit.py`: независимая сверка реестров и `site_build/env/data/l01.json` | 0 | 71/71 записей реестра совпали; `p106` изменены только `01` и 8 ported l01; `l01.json`: 71 ячейка, 21 слайд, `frames` только у `l01-04-demo` (20); sha256 `l01.json` = `f88f34af3579c07aa09a4c52bcf9769fbb67329c5b3a3325448c50e2777d1ba7` |
| baseline-прогоны V1 (2 теста `corpus_total`) на чистом export `9f314725` | 1 | 2 failed, 29 deselected; 15.60 с; `189 != 192`, `199 != 202` |
| baseline-прогон `test_L01_01.py -q` на export `9f314725` | 1 | 6 failed, 14 passed; 1.06 с — тот же набор имён, что сейчас |
| baseline-прогон `test_ENV01.py -q -k diff_within_whitelist` в чистом `baseline-wt` | 1 | 1 failed, 26 deselected; 0.97 с; тот же `.github/workflows/publish_versions.yml` |

Логи (игнорируемый `site_out`, не коммитятся):
`site_out/L01-04-tester-20270101/logs/{fast_L01_04_after,slow_l0104_07,P1_06,ENV40,ENV26,AI-core-ext,L01_01-target,L01_01-full,V1-short,ENV01-whitelist,build_site,env_check,generator,fresh_exec_audit,registry_audit,baseline9f_V1_corpus,baseline9f_L01_01,baseline_ENV01_whitelist}.log`.

Примечание к Windows: первый прогон `test_AI_core_untouched` с обычным длинным basetemp упал в fixture
копирования (`WinError 206`) до проверок — перезапущен с extended-length basetemp и прошёл 17/17.
Первый прогон V1 с длинным basetemp дал ошибку fixture `git worktree add` («Filename too long») —
перезапущен с коротким `S:\bv1` (subst на `site_out/.../tmp`, снят после прогона): 27 passed, остались
только два ожидаемых красных счётчика. Это ограничение длины пути Windows, не дефект кода.

## 2. Инварианты: тест → статус → код → лог

Все ссылки на строки — по `tests/test_L01_04.py` после дополнений тестера.

### INV-L0104-01 — структура и якоря: подтверждён

Тест: `test_l0104_01_structure_and_anchors` (L105–146). Лог: `fast_L01_04_after.log` (входит в 8 passed).

```python
assert len(cells) == 71
assert _cid(cells[13]) == 'l01-04-demo'
assert set(i for i in ids if i and not i.startswith('l01-04-')) == set(OLD_IDS)
assert _by_id(cells, 'l01-04-ab-calc')['metadata']['lecture']['code'] == 'hide'
```

Проверены 71 ячейка, индексы 13/24/28/44/45/46/53/54/60, все 11 новых id ровно по одному разу,
сохранение прежних id, hide у обеих A/B code-ячеек, отсутствие `bootstrap_maxima`/`max* = max`,
18 обязательных заголовков. Независимое сравнение с `9f314725` подтвердило: source изменён ровно у
13 старых id (`l01-01-imports`, `gbDI_C77vCrr`, `v5-01-se-loglog`, `ds0xVrHNmdZI`, `JTHQL7SAxONi`,
`v3-01-tboot`, `rWVQEMQKDMKY`, `v3-01-double`, `lExc3hfhfP7J`, `v3-01-regboot`, `vDePzPnL7zdS`,
`l01-01-cluster-text`, `l01-01-block-text`) и у 11 новых; `bootstrap_demo` источник побайтно равен базе.

### INV-L0104-02 — наивный / t / двойной: содержание и числа: подтверждён

Тест: `test_l0104_02_naive_t_double_content_and_numbers` (L149–263). Лог: `fast_L01_04_after.log` (passed).

```python
assert 'Ошибка Монте-Карло' in s and 'конечн' in s and '1/\\sqrt{B}' in s
assert all(numcheck.confirm(tok, [tb_code], ('id', 'neg')) for tok in ('90.39', '89.15', '91.58'))
for tok in _decimal_tokens(dv):
    assert numcheck.confirm(tok, [dbl], ('id', 'neg')), tok
if 'в пределах шума' in s:
    assert m and float(m.group(1)) < 2.0, out
```

Проверены: комментарий сида; ошибка Монте-Карло и границы `B`/`n`; ввод к графикам и «Как читать»;
удаление старого абзаца naive-limits; bootstrap-t формула и пояснение `se*(Ŝ*)`; `.2f` и mathtext;
нет старых асимметричных фраз; аннотации/легенды двойного; две панели `plt.figure` и 2 PNG; новые
строки stdout; точные числа и numcheck. Свежий прогон: stdout всех code-ячеек равен сохранённому
(INV-07), ошибок нет.

Содержательная сверка §5: t* определён как `(Ŝ*−Ŝ)/se*(Ŝ*)` с аналитической SE на X*, ДИ построен с
правильными знаками квантилей; двойной использует внешний B1 и внутренний B2, se_hat для исходной
выборки считается отдельно; в тексте прямо сказано «не точнее в этом примере», оба интервала накрывают
90.00, один прогон не доказывает превосходство. Сохранённый stdout: t-интервал `(89.15, 91.58)` при
среднем `90.39`; двойной `(89.14, 92.05)` шириной `2.91`, перцентильный `(89.09, 91.92)` шириной `2.83`.

### INV-L0104-03 — парный / дикий / пуассоновский / кластерный / блочный: подтверждён

Тест: `test_l0104_03_paired_wild_poisson_cluster_block` (L266–313). Лог: `fast_L01_04_after.log` (passed).

```python
didactic = '\n'.join(_src(c) for c in _didactic(nb))
assert not re.search(r'бутстреп[а-яё]*\s+остатк', didactic, re.I)
assert not re.search(r'перемешива[а-яё]*\s+остатк', didactic, re.I)
for j in range(11):
    old_c, new_c = base['cells'][61 + j], cells[60 + j]
    assert _src(old_c) == _src(new_c), j
```

Граница запрета программная — строго до `l01-01-demo`; демо-ячейки 60–70 source/тип/id побайтно
равны базе (включая законный `l01-01-demo-q3`). В кластерном разделе нет `A/B`, `G_C`, `G_T`,
«природой кластера»; в блочном нет `остатк`, `circular`, `stationary`, «краевые», «После подгонки
модели». Проверены алгоритмы `G/g*` и `K/T/l/s/Ŝ*`, потоковый абзац, вердикт пуассоновского на [45],
ровно один вердикт в [50–53], новый заголовок A/B на [54]. Содержательная сверка §5: парный
ресэмплирует строки целиком; дикий масштабирует остатки на `1/sqrt(1-h)` и меняет знаки Радермахера;
в покрытии только OLS/парный/дикий, разница `+0.001`, SE `0.004`, `0.24 SE` (<2) — «в пределах шума»;
пуассоновский хранит и сортирует данные для медианы и честно это пишет; кластерный и moving-block
ресэмплируют целые кластеры/блоки, K=32 при T=224, l=7. Сохранённый/свежий stdout покрытия:
OLS `0.857`, парный `0.944`, дикий `0.945`.

### INV-L0104-04 — служебные имена, A/B, таблица: подтверждён

Тест: `test_l0104_04_ab_case_and_table` (L316–403). Лог: `fast_L01_04_after.log` (passed); свежий stdout — `fresh_exec_audit.log`.

```python
assert abs(true_d + 4.0) < 1e-9
assert lo < hi and (lo > 0 or hi < 0) and lo <= true_d <= hi and p < 0.05 and cov == 'да'
assert 'A/A-тесты: R = 300, n = 2000 на группу, B = 400' in out_aa
for tok in _decimal_tokens(av):
    assert numcheck.confirm(tok, [ab_calc, ab_aa], ('id', 'neg', 'abs'))
```

Запрещённые строки отсутствуют во всём ноутбуке. `l01-04-ab-text` содержит алгоритм 1–4, Δ/Δ*,
перцентиль и H0-блок; десятичные токены подтверждены stdout. `l01-04-ab-calc`: параметры 20000/40.0/
36.0/0.8/B=5000, `np.median`, `lognormal`, `get_percentile_ci`, без tqdm/фильтров; ровно 1 PNG; p-value
по сдвигу групп. Фактический свежий stdout: медианы контроля/теста `39.95`/`36.05`, разность `-3.90`,
95% ДИ `(-4.58, -3.13)`, p=`0.0002`, истинная разность `-4.00` накрыта, «да». A/A: `R=300`, `n=2000`,
`B=400`, доли `0.057` (p<0.05) и `0.063` (ДИ не накрыл 0), обе в [0.02, 0.09]; `l01-04-when` содержит
эти доли, 300 и точную шапку таблицы. Таблица: 9 строк, 3 непустых столбца, все 9 методов, условия
i.i.d./аналитическая SE/независимость/стационарность/Bin-Pois/A/A, нет «Ситуация»/«Что учесть».

Смысловая сверка §5: A/B ресэмплирует пользователей внутри независимых групп; медиана — разность
медиан; H0-сдвиг к pooled-медиане с поправкой `(+1)/(B+1)`; рандомизация по пользователям и оговорка
про кластеры при событийной метрике; один прогон не доказывает покрытие. Мелкая орфографическая
шероховатость (не инвариант): в `l01-04-ab-verdict` после точки стоит «на рисунке справа» со строчной.

### INV-L0104-05 — кадры, манифест, генератор, сборка: подтверждён

Тесты: `test_l0104_05_manifest_generator_and_build` (L406–462) и `test_l0104_05_broken_manifest_is_build_error`
(L465–499). Лог: `fast_L01_04_after.log` (8 passed); `generator.log`; `build_site.log`; `env_check.log`.

```python
assert manifest['values'] == GRID and len(manifest['frames']) == 20
assert fr['value'] == GRID[i] and fr['file'] == f'frame-{i:02d}.png'
assert hashlib.sha256(blob).hexdigest() == fr['sha256']
assert len(f['images']) == 20 and all(x.startswith('data:image/png;base64,') for x in f['images'])
assert '24 из 24 ok' in chk.stdout
```

Проверены схема/поля/точная сетка/20 уникальных значений/дефолт 30/frame-01/B=200/сигнатуры PNG/размер
>1000/sha256; отсутствие `def bootstrap_demo` и обращение к `lecture.ipynb`; в собранном `l01.json`
`frames` только у `l01-04-demo`, 20 data-URI декодируются в PNG с sha манифеста, во всех остальных
`data/*.json` `frames` нет; `env/build.py --check` — 24/24; две сборки дают один sha256 `l01.json`;
в `env/build.py` нет запрещённых стоков, README без запрещённых слов и с разделом L01-04.

Сверх теста: изолированно перегенерированы кадры (копия `env/frames_l01.py` + notebook под `site_out`):
20/20 PNG совпали с коммитнутыми побайтно, манифест содержит те же 20 значений. No-op без манифеста,
`BuildError` при sha-несовпадении (с `l01`/`frame-00.png` в сообщении) и при отсутствии ровно одной
ячейки проверены новым тестом; остальные ветки §10A (нет файла/неверное число/сигнатура) тестом не
перебирались — реализация их проверяет по коду `_attach_frames`, но отдельного assert'а на каждую нет.

### INV-L0104-06 — чтение без ядра: подтверждён

Тесты: `test_l0104_06_reading_static_structure` (на v2 L564–574) и `test_l0104_06_reading_slider_headless`
(на v2 L577–643). Лог: `fast_L01_04_after.log` (passed; headless Edge доступен, skip не было), `ENV26.log` (3 passed).

```python
assert 'frames-panel' in js and 'cell.frames' in js and '.frames-panel' in css
assert 'kernel.js' not in html and 'widgets.js' not in html
assert not re.search(r'kernel\.js|widgets\.js|server\.json|/api/', read_js)
assert got['panels'] == 1 and got['min'] == '0' and got['max'] == '19' and got['value'] == '1'
assert after['changed'] and after['valueText'] == '10'
assert all(u.startswith(base) or u.startswith('data:') for u in urls)
```

Headless: один `.frames-panel`, range 0…19/value=1, непустой aria-label, data-URI PNG с naturalWidth>0,
подпись 30, «B = 200 — зафиксировано при сборке», нет заглушки, маркер про ползунок; input→0 меняет
`img.src` и подпись на 10; за сценарий нет URL с `/api/`, `ws://`, `server.json`, только статика/`data:`;
у l06 панели нет. `read.js`/`read.html` не ссылаются на ядро/виджеты; ENV26 зелёный.

### INV-L0104-07 — исполняемость и перебазированные стражи: подтверждён

Тест: `@pytest.mark.slow test_l0104_07_execution_and_rebased_guards` (на v2 L646–708). Логи:
`slow_l0104_07.log` (passed, 66.10 с), `fresh_exec_audit.log`, `AI-core-ext.log`, `V1-short.log` и логи стражей.

```python
done = execute_notebook(..., backend=None, lesson='01')
assert len(done['cells']) == 71
errors = [(i, _cid(c)) for i, c in enumerate(done['cells']) for o in (c.get('outputs') or [])
          if o.get('output_type') == 'error']
assert not errors, errors
for i, c in enumerate(nb['cells']):
    if c['cell_type'] == 'code':
        assert _stdout_clean(done['cells'][i], env) == _stdout_clean(c, env), (i, _cid(c))
assert len(_pngs(fresh['l01-04-ab-calc'])) == len(_pngs(saved['l01-04-ab-calc'])) == 1
assert ai.l0104_problems(nb) == [] and ai.l0104_problems(mutated) != []
```

Фактический свежий прогон (`fresh_exec_audit.py`): 71 ячейка, 0 error-выводов, 12 image/png всего;
у `l01-04-ab-calc` kinds `['stream','display_data']`, 1 PNG; у `rWVQEMQKDMKY` два PNG; у
`l01-04-demo` сохранённый и свежий вывод — widget-view (`text/plain` + `application/vnd.jupyter.
widget-view+json`); stdout A/B/A-A/покрытия побайтно совпал с сохранённым. Тест `test_l0104_07`
прошёл и после усиления проверки всех stdout/ошибок.

Стражи (все на текущем дереве): `P1_06` 16 passed; `ENV40` 11 passed; `ENV26` 3 passed;
`AI-core` 17 passed, включая отрицательные контроли на копиях базы; `CORE_KEYS` по-прежнему содержит
`01`; `l0104_problems` на мутированной копии непуст; `ENV01` whitelist расширен узкими путями L01-04
(красный только чужой `publish_versions.yml`); `test_L01_01` два перебазированных теста зелёные
(остальные 6 давних красных — те же, что на baseline). `tests/l0104_registry.json` независимо сверен:
71/71 source/metadata/type/id и notebook meta; `ported_outputs` содержит только `rWVQEMQKDMKY`, его
`kinds`/`stream_sha256` отличаются от старого `BASE_OUT` (намеренное перебазирование), а `P1_06`
сравнивает остальные 7 ported l01 с `BASE_OUT` по `base_i`; изменены только lecture `01` и 8 ported
записей l01, `len(ported)=33` сохранена.

## 3. Покрытие матрицы §7 (31 содержательный пункт)

Заголовки файла-источника и продолжение строки 42 не являются отдельными требованиями: они покрыты
через структуру (INV-01) и пункт 11.1 (INV-04). Все 31 содержательных пункта проверены тестами из
колонки §7; ниже — сводка «пункт → ячейки после правок → тест → результат».

| Пункт | Ячейки / id (новые индексы) | Тест | Результат |
|---|---|---|---|
| 1 | [3] `l01-01-imports`; [54] ab-text; [58] when | INV-02, INV-04 (`numcheck`/banned strings) | подтверждено |
| 2.1 | [10] `gbDI_C77vCrr` | INV-02 | подтверждено |
| 2.2 | [12], [13] `l01-04-demo`, [15–16]; env frames/build/js/css | INV-02, INV-05, INV-06 | подтверждено |
| 2.3 | [14] `l01-04-plots-intro`, [15], [16] `v5-01-se-loglog` | INV-02 | подтверждено |
| 2.4 | [23] `l01-04-naive-limits`, удалённая [24] | INV-01, INV-02 | подтверждено |
| 3.1 | [25] `ds0xVrHNmdZI` | INV-02 | подтверждено |
| 3.2 | [26] `JTHQL7SAxONi`, [27] `v3-01-tboot` | INV-02, INV-07 | подтверждено |
| 3.3 | [27] `v3-01-tboot` | INV-02 | подтверждено |
| 4.1 | [26], [30] `rWVQEMQKDMKY` | INV-02, INV-07 | подтверждено |
| 4.2 | [30] `rWVQEMQKDMKY` (2 PNG) | INV-02 | подтверждено |
| 4.3 | [31] `v3-01-double` | INV-02 | подтверждено |
| 5.1 | [33] `lExc3hfhfP7J` | INV-02, INV-03 | подтверждено |
| 5.2 | [33] `lExc3hfhfP7J` | INV-03 | подтверждено |
| 5.3 | [35] `v3-01-regboot` | INV-02, INV-03 | подтверждено |
| 6.1 | [39] `l01-04-wild-verdict`, [40] `l01-04-wild-coverage`, [41] verdict | INV-02, INV-03 | подтверждено |
| 6.2 | [39] `l01-04-wild-verdict` | INV-03 | подтверждено |
| 7.1 | [44] `M39Ha70c7zkY`, [45] `v3-01-poisson` | INV-01, INV-03 | подтверждено |
| 7.2 | [43] `vDePzPnL7zdS` | INV-03 | подтверждено |
| 8.1 | [47] `l01-01-cluster-text` | INV-03 | подтверждено |
| 8.2 | [47]; [46–49] кластерный раздел | INV-03 | подтверждено |
| 8.3 | [47] `l01-01-cluster-text` | INV-03 | подтверждено |
| 9.1 | [51] `l01-01-block-text` | INV-03 | подтверждено |
| 9.2 | [51] `l01-01-block-text` | INV-03 | подтверждено |
| 9.3 | [51]; [50–53] блочный раздел | INV-03 | подтверждено |
| 9.4 | [51] `l01-01-block-text` | INV-03 | подтверждено |
| 9.5 | [45] `v3-01-poisson`; [50–53] (один вердикт) | INV-01, INV-03 | подтверждено |
| 10.1 | [54] `l01-04-ab-text` | INV-04 | подтверждено |
| 10.2 | [54]; [58] `l01-04-when` (нет П1) | INV-04 | подтверждено |
| 10.3 | [54–58] (`hide` у calc/aa, график/текст) | INV-04 | подтверждено |
| 10.4 | [55] `l01-04-ab-calc` | INV-04, INV-07 | подтверждено |
| 11.1 | [58] `l01-04-when` (9 строк, 3 столбца) | INV-04 | подтверждено |

Ручная сверка смысла §5 и §6.D (не заменяется зелёными тестами): расхождений с формулировками спеки
не найдено; замечания по тону/орфографии вынесены в §6 ниже.

## 4. Покрытие критериев §8

| Критерий | Чем подтверждён | Статус тестера |
|---|---|---|
| 1. Все 31 пункт §7 | матрица выше; INV-01…07 | подтверждено |
| 2. 71 ячейка, id, исполнение, числа прозы | INV-01/02/04/07; независимый аудит реестра и stdout | подтверждено |
| 3. Манифест/20 PNG, `frames` только у demo, детерминизм, 24/24 | INV-05; генератор 20/20; `build_site`/`env --check` | подтверждено |
| 4. Чтение без ядра, слайдер, l06 без панели, ENV-26/ENV-104 | INV-06 (+ ENV26 3 passed) | подтверждено |
| 5. Новый тест зелёный; INV-01…07; стражи §6.E; сборка rc 0 | таблица §1; все перебазированные стражи; известные F7 отдельно | подтверждено |
| 6. Коммит без чужих/`site_build`/tmp/`figures/`; сообщение `L01-04:`; ADR/README; отчёт кодера | `git show --stat 6516b51f`; проверка списка файлов; ADR 0065 и README присутствуют | подтверждено для коммита кодера |
| 7. Смысл текстов проверяет оркестратор GLM 5.4 | тестер выполнил сверку §5; есть мелкие замечания §6 | окончательно — за оркестратором |
| 8. Синхронизация Teacher/student/Lectoria (R4–R6) | в отчёте кодера указано «не выполнялась»; в этом worktree чужие репозитории не проверялись | **не подтверждено, задача не может считаться закрытой до §11** |

## 5. Известные предсуществующие красные (F7 и baseline)

- `test_L01_01.py`: на чистом `9f314725` — 6 failed/14 passed, на текущем дереве — те же 6 имён
  (`demo_csv_structure_and_periods`, `demo_csv_d7_window_and_values`, `demo_csv_intentional_defects_in_pre`,
  `new_sections_placed_between_poisson_and_ab`, `readme_h1_and_materials`, `new_md_numbers_backed_by_outputs_or_csv`).
  Два перебазированных теста (`block_section…`, `cluster_section…`) зелёные. Новых красных нет.
- `test_ENV01.py::test_ENV01E_diff_within_whitelist`: единственный файл вне whitelist —
  `.github/workflows/publish_versions.yml`; воспроизведено на чистом baseline worktree. L01-04 добавил
  только узкие regex-пути после литерала `ALLOWED_RX`. L01-04 в этом падении не участвует.
- `test_V1.py`: на baseline `9f314725` два теста счётчика уже красные: `189 != 192` и `199 != 202`.
  На текущем дереве — `189 != 192` и `200 != 203`: разница −3 сохранена, +1 к общему счёту даёт
  зарегистрированный растр `("l01.ipynb","l01-04-ab-calc"): 1`; `ENV58_RASTERS` 10→11, `AUDIT_TOTAL`
  не менялся. Это давнее расхождение счётчика корпуса, не регрессия L01-04; не исправлялось.
- `test_P1_06.py`, `ENV40`, `ENV26`, `AI-core`, `L01_01` (два целевых) — зелёные; чисел/порогов ради
  зелени не ослабляли. `test_AI_core_untouched.py` сохраняет `BASE`, `CORE_KEYS` с `01`, отрицательные
  контроли на копиях базы; `l0104_problems` точно сверяет зарегистрированный слой и краснеет на мутации.

## 6. Открытые вопросы и непокрытое (без исправления кода)

> **Статус на ветке v2:** см. §7. Для финального состояния `l01-04-v2` пункты 1, 3, 4 и 5 этого
> раздела закрыты/сняты (ветка перенесена на `main`, тексты и ADR исправлены, §10A покрыт тестом).
> Пункты 2, 6, 7 остаются справочными/организационными.

1. **Ветка не содержит текущий `main`.** `merge-base(HEAD, main) = 9f314725`; коммит кодера стоит на
   `2d6b495a` (альтернативный P1-08-5), которого нет в текущем `main f2f8df88`. В `main` есть
   параллельный `74cfb921` (тот же P1-08-5) и два последующих P1-08-документа. Мои тесты запускались
   на фактическом HEAD ветки `l01-04` (6516 + этот отчёт), не на ребейзе поверх `f2f8df88`. Перед
   приёмкой/слиянием оркестратору нужно решить, как убрать дублирующий P1-коммит (rebase/cherry-pick)
   и повторить целевые проверки на ребейзе. Я main и историю не трогал.
2. **`test_ENV40.py` изменён на одну строку больше буквального списка §6.E.3:** кроме `L01_CELL 29→28`
   и headless `#head-55→#head-54`, обновлена константа индекса в `test_a_heading_beyond_first_line_is_in_toc`
   (`entry[0]["i"] 55→54`). Это индекс того же l01-заголовка и укладывается в §2.6 («только константы
   индексов l01»); тест зелёный. Оркестратору — подтвердить, что это допустимое перебазирование,
   а не выход за §6.E.3.
3. **Мелкие смысловые/текстовые замечания (не инварианты):** в `l01-04-ab-verdict` после точки
   начинается «на рисунке справа…» со строчной буквы; в `l01-04-when` фраза «A/A-проверка
   подтверждает…» несколько сильнее, чем «согласуется с номинальными 5%» (по stats-review на 300
   повторах это демонстрация, не доказательство). Математическая формулировка ограничений и
   оговорка про один генератор в целом корректны; окончательный тон — за оркестратором.
4. **ADR 0065** в шапке говорит «принято оркестратором … v1.1», тогда как спека уже v1.3; содержание
   ADR соответствует решению, но статус/версия — процедурный вопрос оркестратору.
5. **Непокрытые corner cases §10A:** отдельными assert'ами покрыты только отсутствие манифеста,
   несовпадение sha256 и отсутствие/дубликат ячейки `cell_id`; отсутствующий PNG, неверное число
   кадров, неверное имя файла, неверная сигнатура/малый PNG и неверное значение `values` проверяются
   кодом `_attach_frames`, но не каждым отдельным тестом. Это не выявленный дефект, а граница покрытия.
6. **Критерий 8 (три репозитория и Lectoria)** в этом worktree не проверялся; синхронизация внешних
   репозиториев — вне полномочий тестера. До подтверждения R4–R6 задача остаётся in progress.
7. Рабочее дерево на старте содержало чужие `IMPROVEMENT-BACKLOG.md` (M) и неотслеживаемый
   `specs/L01-04.md`; они не изменялись и в мой коммит не включаются. `site_build/`, `site_out/` и tmp —
   игнорируются, коммитятся только `tests/test_L01_04.py` и этот отчёт.

## 7. Доработка по приёмке: ветка `l01-04-v2`, HEAD `3330510f`

**Основание:** `reports/orchestrator-L01-04.md` §3.3 и сообщение оркестратора о переносе ветки.
**Worktree:** `.course-tools/work/l01-04-v2` (старый `l01-04` не использовался).
**Коммиты v2:** `9a3e0881` (кодер, перенос L01-04), `8bddd28c` (cherry-pick моего коммита
`2ae6dce7`), `3330510f` (доработка кодера). `git merge-base HEAD main == f2f8df88` и
`main` является предком HEAD — прежний дубль P1-08-5 в ветку не перенесён.

### 7.1. Что изменил кодер и почему медленный тест не перезапускался

`3330510f` изменил только `source` трёх markdown-ячеек: [16] `v5-01-se-loglog` («Главное» вместо
обращения «Подчеркнуть»), [56] `l01-04-ab-verdict` (заглавная «На рисунке справа»), [58] `l01-04-when`
(«согласуется… проверка на одном генераторе, а не доказательство калибровки»). Независимая сверка
`8bddd28c..3330510f` подтвердила: 71 ячейка, изменены только `source` этих трёх markdown-ячеек,
`outputs`, code-ячейки, metadata и RNG не менялись; code-ячейки вообще не входят в дифф. Кодер также
обновил хеши `tests/l0104_registry.json`/`tests/p106_registry.json`, ADR 0065 и свой отчёт.

По разрешению «медленный можно не перезапускать, если изменения только в тестах/текстах» **INV-07
на v2 не перезапускался**: исполняемая часть ноутбука, выводы и RNG не изменены; предыдущий
`backend=None`-прогон на `6516b51f` был 1 passed (66.10 с), а оркестратор независимо повторил slow на
доработочном дереве (1 passed, 169.64 с, см. его отчёт). Это явная граница: фактического slow-лога
именно с HEAD `3330510f` в этом отчёте нет. Быстрый набор, стражи и сборка на v2 перезапущены.

### 7.2. Новый параметризованный тест §10A

В `tests/test_L01_04.py` **добавлен** `test_l0104_05_broken_manifest_variants` (L500–559) с
`@pytest.mark.parametrize(("case", "expected"), [...])`; существующий
`test_l0104_05_broken_manifest_is_build_error` (L465–499) и все прежние assert'ы не изменены и не
ослаблены. Каждый кейс работает на `tmp_path`-копии `env/frames/l01` и подменяет `FRAMES_DIR`;
реальные файлы не трогаются. Для каждого случая проверяется `pytest.raises(env.BuildError)` и что
сообщение содержит `l01` **и** ожидаемую ветку-причину (чтобы мутация не срабатывала через другую
проверку):

```python
with pytest.raises(env.BuildError) as exc:
    env._attach_frames(data, 'l01')
message = str(exc.value)
assert 'l01' in message and expected in message, message
```

| `case` | Мутация в копии | Ожидаемый фрагмент `BuildError` |
|---|---|---|
| `png_missing` | удалён `frame-00.png` | `нет файла frame-00.png` |
| `frames_short` | `frames` короче `values` на один | `frames: длина не совпадает с values` |
| `frame_file_wrong` | `frames[0].file = 'frame-99.png'` | `frames[0].file должен быть frame-00.png` |
| `frame_value_wrong` | `frames[0].value != values[0]` | `frames[0].value не совпадает с values[0]` |
| `png_bad_signature` | в `frame-00.png` записано `not a PNG file` | `frame-00.png: нет сигнатуры PNG` |
| `png_too_small` | PNG-сигнатура + 8 байт (≤1000) | `frame-00.png: слишком маленький PNG` |
| `manifest_cell_id_missing` | из манифеста удалён `cell_id` | `нет cell_id` |
| `cell_missing_in_data` | в данных нет ячейки с `cell_id` (0 совпадений) | `найдена 0 раз` |
| `values_not_list` | `values` — строка | `values: нужен непустой список уникальных значений` |
| `values_empty` | `values = []` | `values: нужен непустой список уникальных значений` |
| `values_duplicate` | `values[1] = values[0]` | `values: нужен непустой список уникальных значений` |
| `default_missing_in_values` | `default = max(values) + 1` | `default отсутствует в values` |
| `fixed_without_B` | `fixed = [{"name":"C","value":1}]` | `fixed: нужен непустой список с фиксированным B` |

Итого ветка §10A покрыта машинно: отсутствие манифеста (no-op), нечитаемый/битый манифест,
несовпадение sha256, дубликат ячейки (прежний тест) и все 13 перечисленных вариантов нового теста.
Отсутствие PNG и битая сигнатура проверяются после `frames[0]` и имени; ожидаемые фрагменты взяты
непосредственно из сообщений `_attach_frames` в `env/build.py:861–905`.

### 7.3. Фактические команды и результаты на v2

Все команды — из `l01-04-v2`, `TEMP=TMP=TMPDIR=<v2>/site_out/L01-04-tester-v2/tmp`;
логи — `site_out/L01-04-tester-v2/logs/`.

| Команда | rc | Результат / время pytest |
|---|---:|---|
| `pytest tests/test_L01_04.py -q -m "not slow" -k "broken_manifest"` | 0 | **14 passed, 8 deselected** (1.05 с; прежний тест + 13 параметров) |
| `pytest tests/test_L01_04.py -q -m "not slow"` | 0 | **21 passed, 1 deselected** (15.01 с) |
| `pytest tests/test_P1_06.py -q -m "not slow and not aggregator"` | 0 | **16 passed, 18 deselected** (9.91 с) |
| `pytest tests/test_ENV40.py -q -m "not slow and not aggregator"` | 0 | **11 passed** (45.90 с) |
| `pytest tests/test_ENV26.py -q` | 0 | **3 passed** (5.54 с) |
| `pytest tests/test_AI_core_untouched.py -q --basetemp=\\?\...\bai` | 0 | **17 passed** (5.40 с; extended-length путь для Windows) |
| `pytest tests/test_L01_01.py -q -k "block_section or cluster_section"` | 0 | **2 passed, 18 deselected** (0.82 с) |
| `python site/build_site.py` | 0 | `env: lessons 24, slides 503`; wall 5.16 с |
| `python env/build.py --check` | 0 | **«Итог: 24 из 24 ok»**; wall 0.89 с |
| `pytest tests/test_L01_04.py -q -k "l0104_07"` | — | **не перезапускался** (см. §7.1; прежний slow 1 passed, 66.10 с) |

Логи v2: `broken_manifest_variants.log`, `fast_L01_04_v2.log`, `P1_06_v2.log`, `ENV40_v2.log`,
`ENV26_v2.log`, `AI-core_v2.log`, `L01_01-target_v2.log`, `build_site_v2.log`, `env_check_v2.log`.

### 7.4. Актуальные открытые вопросы после v2

- **Slow на v2 не запускался** — см. явную границу в §7.1. Если оркестратор требует свежий slow-лог
  именно с `3330510f` до приёмки, его нужно запустить отдельно; по диффу исполняемый код и выводы не
  менялись.
- **Критерий §8.8** (три репозитория и Lectoria) остаётся не подтверждён — отдельный этап оркестратора.
- Пункт §6.2 (`test_ENV40` дополнительная константа `55→54`) оркестратор уже признал допустимым в
  `reports/orchestrator-L01-04.md` §3.4; функционально ничего не меняется.
- `reports/orchestrator-L01-04.md` и `specs/L01-04.md` — чужие untracked-файлы; мой коммит их не
  включает. Коммитятся только `tests/test_L01_04.py` и этот отчёт.
