# Отчёт кодера Q23

Спека: `specs/Q23.md` (процедура перевыполнения — `specs/Q22.md`, «План», п. 2). Скиллы: lecture-authoring, stats-review.

## Что изменено
- П4 `practice.ipynb`, `cell-032` (`source`): после строки `print(f"GST при MDE: …")` и перед `operating` вставлены
  ровно три строки п. 1 «Требуемого результата» (`width_plan = …`, две `print`). Остальной `source` прежний.
- П4 `cell-032` (`outputs`): в существующем `stream` (stdout) после строки `GST при MDE: …` — две новые строки из
  перевыполнения. `display_data` (PNG), `execute_result`, `execution_count` (20) — прежние.
- П4 `cell-033`: не менялась (п. 3: напечатано 1.46 и 39.5% → 40%).
- `tests/test_Q05.py`: `LATER_EDITS = {"cell-087": "Q21", "cell-082": "Q22", "cell-084": "Q22", "cell-032": "Q23"}`.
- `docs/PROGRESS.md`: запись Q23 (с явной пометкой, что «40%» добавлено по тому же правилу), пункт «1.46» снят из
  «Ожидают решения», кандидат про MCSE `gst_power` (ниже).
- `IMPROVEMENT-BACKLOG.md`: Q23 — статус code.
- Ноутбук записан через `json.dumps(nb, ensure_ascii=False, indent=1) + "\n"`.

## Перевыполнение П4
Копия папки П4 (с правленым `source`) в scratch; исполнение целиком `tests/exec_helpers.execute_notebook` ядром
`.venv-tests` (backend=None, без MPLBACKEND, cell_timeout=900, сетевой блок как в B06c, `< /dev/null`, timeout 1500).
Сравнение `test_B06c._compare_runs`:

```
elapsed 40.5
code cells 58 imgs (8, 8) errors []
MISMATCH cell-032 stdout 'GST при MDE: мощность 0.824, средняя выборка 74.1% от Nmax\n' | 'GST при MDE: мощность 0.824, средняя выборка 74.1% от Nmax\nmSPRT, τ = план: минимум ширины 1.46 обычного интервала при выборке 103% от Nmax\nGST при 2 MDE: средняя выборка 39.5% от Nmax\n'
other mismatches: 0
run types ['display_data', 'stream', 'execute_result'] saved types ['display_data', 'stream', 'execute_result']
run streams 1
exec_result text/plain equal: True
exec_result html equal: True
```
Расхождение одно — ожидаемый новый stdout `cell-032`; прочие 57 code-ячеек совпали, ошибок нет, картинок 8/8.
nbclient выдал один `stream` — перенесён целиком (старый текст — его префикс).

## Проверки
- numcheck (`cell-033` токены `NUM_RE`, источник `cell-032`, `("id","pct")`): HEAD → `['1.46', '2.5', '40']`;
  рабочая копия → `['2.5']`. `confirm("1.46")` = True, `confirm("40%", ("id","pct"))` = True.
- Прочие ячейки П4 равны HEAD как json; у `cell-032` различаются только `source`, `outputs`; в `outputs` — только `stream`.
- Выборка минимума 103% ∈ [85%, 120%].
- Аналитика (stats-review): `msprt_radius` в П4 = √(V(V+τ²)/τ²·(ln((V+τ²)/V) + 2 ln(1/α))) — совпадает с формулой спеки;
  решение u − ln(1+u) = 2 ln 40: u = 9.753, ratio = 1.4630 — напечатанное 1.46 согласовано.
- `pytest tests/test_Q05.py tests/test_B06c.py tests/test_B04.py tests/test_Q16.py tests/test_Q21.py -q -m "not slow"`
  (до коммита): 84 passed, 6 deselected. После коммита — см. ниже.

## Что не покрыто / найдено
- `gst_share_2` — симуляция (`gst_power`, 400 000 путей, seed 5), не аналитика. По спеке («Математическая
  корректность») — не расширять Q23: записано в `docs/PROGRESS.md` кандидатом (число путей/MCSE не печатаются).
- «40%» в тексте против напечатанных 39.5%: округление к целым даёт 40 (граница допуска numcheck ±0.5). Текст
  не менялся, как предписывает п. 3.
- `tests/test_Q23.py`, `tests/README.md` — работа тестера, не трогал.
- Slow `test_B06c` INV-1 отдельно не гонял: прогон копии выше — та же процедура, расхождение только ожидаемое.

## Круг 2
Причина (FAIL ревьюера, круг 1): «40%» в `cell-033` — двойное округление (`gst_share_2` = 0.394545 → печать `.1%` 39.5 → 40).
Решение формана, сделано ровно это:
- П4 `cell-032` (`source`): печать доли GST при 2 MDE — `{gst_share_2:.2%}` вместо `{gst_share_2:.1%}` (остальной `source` прежний).
- П4 `cell-032` (`outputs`): `stream` из перевыполнения — «GST при 2 MDE: средняя выборка 39.45% от Nmax»; первые две строки
  stream прежние; `display_data`, `execute_result`, `execution_count` не менялись.
- П4 `cell-033`: «34% выборки против 40% при эффекте 2 MDE» → «… против 39% …» (единственная правка ячейки, п. 3 спеки).
- `tests/test_Q05.py`: `LATER_EDITS` дополнен `"cell-033": "Q23"`.
- `docs/PROGRESS.md`: запись Q23 исправлена (39.45% → 39%, 40% было двойным округлением; кандидат MCSE — «34% против 39%»).

Перевыполнение П4 (процедура `specs/Q22.md`, п. 2; копия в scratch, `.venv-tests`, сеть заблокирована, `< /dev/null`):
```
elapsed 77.9
code cells 58 imgs (8, 8) errors []
MISMATCH cell-032 stdout '…39.5% от Nmax\n' | '…39.45% от Nmax\n'
other mismatches: 0
run streams 1
exec_result text/plain equal: True
exec_result html equal: True
```
Прочие 57 code-ячеек совпали; перенесён только `stream` `cell-032`.

Проверки:
- `pytest tests/test_Q05.py tests/test_Q23.py tests/test_B06c.py -q -m "not slow"` (до коммита): 1 failed, 57 passed, 5 deselected;
  красный — `test_Q23::test_inv_4_later_edits_maps_cell_032_to_q23_and_cell_033_absent` (ожидаемо: тест требует отсутствия
  `cell-033` в `LATER_EDITS`; обновляет тестер по разбору ревьюера). Результат после коммита — ниже.
- `python site/build_site.py`: rc 0.
- После коммита (тот же набор): 4 failed, 54 passed, 5 deselected. `test_Q05`, `test_B06c` — зелёные. Красные — только `tests/test_Q23.py`,
  все — прямое следствие решения формана, тест-эталон круга 1 (обновляет тестер):
  `test_inv_2_…` (регулярка `(\d+\.\d)%` — один знак, теперь печатается 39.45%), `test_inv_3_rev_source_…` (эталон вставки с `.1%`),
  `test_inv_3_rev_other_cells_…` (`cell-033` отличается от BASE токеном 40 → 39), `test_inv_4_…_cell_033_absent`.
- Расхождение со спекой (по решению формана): п. 1 «Требуемого результата» задаёт `{gst_share_2:.1%}` и регулярку INV-2 с одним знаком;
  теперь `{gst_share_2:.2%}`. Спеку не правил (не моя роль) — нужна ревизия спеки/INV-2 архитектором или фиксация решения формана.
