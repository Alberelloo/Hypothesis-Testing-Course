# L01-09 — отчёт тестера

**Спека:** `specs/L01-09.md` v1.0. **База:** `main 23534a82`; **ветка/worktree:** `l01-09`,
`.course-tools/work/l01-09`; **проверяемый коммит кодера:** `42633b51`
(`L01-09: убраны две фразы про истинную разность в A/B-блоке лекции 01`).
**Роль:** тестер-исполнитель; окончательный вердикт — за оркестратором GLM 5.4.

## 0. Сводка

**Все INV-L0109-01…04 подтверждены; провалов реализации и пробелов покрытия, требующих
дописывания тестов, не найдено.** Итоговый быстрый контур `test_L01_09 + test_L01_08 + test_L01_07 +
test_L01_06 + test_L01_04` — **41 passed, 5 deselected**; медленный контур (4 прежних slow + новый
`l0109_04_fresh_equals_saved`) через общую `l01_executed` — **5 passed, 41 deselected**, **378.58 с
(6:18)**, один прогон ноутбука. Сборка — rc 0 (24 занятия/503 слайда), `env --check` — **24 из 24 ok**.

Независимо установлено:
- 72 ячейки; относительно `23534a82` изменён **только `source` [53] и [55]**; `id`/`type`/`metadata`/
  outputs/PNG всех остальных ячеек побайтно равны базе;
- [53]: в «Генератор:» ровно **2** bullet (группы по 20 000; логнормальная генерация 40/36 мин,
  σ=0.8); третий удалён; первый абзац и фраза «…проверим, накрывает ли интервал истину.», «Как считаем:»,
  два top-level bullet и вложенные алгоритмы 3/4 сохранены;
- [55]: box-абзац заканчивается ровно `…равно 0.0002.`; «Проверка валидности критерия.», вводный
  абзац, 2 bullet FPR/power и финальный абзац не изменены;
- удалённых фраз нет во всём ноутбуке/в собранном body; `−4.00`/`40.00`/`36.00` и «Истинная разность»
  сохранены в stdout/коде [54], `40.00`/`36.00`/`−4.00` — в power-тексте [59], таблица 8 строк,
  R=1000, код-блоки и 10 боксов не изменились;
- headless: 10 боксов ([16] — label + 3 `<p>`), [53] генератор `ul` из 2 `li`, top-level `ul` 2 `li`,
  вложенные `ol` 3/4 и `ul`; [55] `ul` [2]; таблица 9 `<tr>`/24 `<td>`/16 `• `; code-блоки [54]/[56]/[58]
  раскрываются; 13 формул без overflow; frames/range=0, kernel-URL=0, у l06 панелей 0.

`tests/test_L01_09.py` и `tests/test_L01_08.py` кодера уже покрывают INV-01…04, включая негативы,
реестры, headless и slow; дополнительных тестов тестер не добавлял (файлы тестов не изменялись).

## 1. Команды, rc и время

Окружение: `C:\Users\Ivano\Desktop\Hypothesis-Testing-Course\.venv-tests\Scripts\python.exe`;
`TEMP=TMP=TMPDIR=<worktree>/site_out/L01-09-tester/tmp`. Время — фактическое (в скобках — pytest).

| Команда | rc | Фактический результат |
|---|---:|---|
| `pytest tests/test_L01_09.py tests/test_L01_08.py tests/test_L01_07.py tests/test_L01_06.py tests/test_L01_04.py -q -m "not slow"` | 0 | **41 passed, 5 deselected**; 26.45 с (27.23 с wall) |
| то же `-q -k "l0104_07 or l0106_07 or l0107_07 or l0108_07 or l0109_04_fresh_equals_saved"` | 0 | **5 passed, 41 deselected**; **378.58 с (6:18)**; один прогон через `l01_executed`; warning zmq Proactor |
| `pytest tests/test_P1_06.py -q -m "not slow and not aggregator"` | 1 | **15 passed, 1 failed, 18 deselected**; 13.77 с; только baseline `test_p106_practices_untouched` |
| `pytest tests/test_ENV40.py -q -m "not slow and not aggregator"` | 0 | 11 passed; 55.81 с |
| `pytest tests/test_ENV26.py -q` | 0 | 3 passed; 5.73 с |
| `pytest tests/test_AI_core_untouched.py -q --basetemp=\\?\...\bai` | 0 | 17 passed; 8.05 с |
| `pytest tests/test_L01_01.py -q -k "block_section or cluster_section"` | 0 | 2 passed, 18 deselected; 1.09 с |
| `pytest tests/test_L01_01.py -q` | 1 | 6 failed, 14 passed; 1.70 с — те же давние F7 |
| `pytest tests/test_V1.py -q -m "not slow and not aggregator" -k "not corpus_total"` | 0 | 27 passed, 4 deselected; 16.85 с |
| `pytest tests/test_ENV01.py -q -k diff_within_whitelist` | 1 | 1 failed, 22 deselected; 1.11 с — только чужой workflow (F7) |
| `python site/build_site.py` | 0 | `env: lessons 24, slides 503`; 5.90 с |
| `python env/build.py --check` | 0 | `Итог: 24 из 24 ok`; 0.94 с |
| `headless_audit.py` | 0 | см. §2/§3; 5.81 с |
| `registry_audit.py` | 0 | 72/72 l0104 без ошибок; p106 изменён только `01`; totals 1282/343; visible_sha совпал |

Логи: `site_out/L01-09-tester/logs/{fast_five,slow_five,P1_06,ENV40,ENV26,AI-core,V1-no-corpus-total,L01_01-target,L01_01-full,ENV01-whitelist,build_site,env_check,headless_audit,registry_audit}.log`.

## 2. Инварианты

### INV-L0109-01 — ровно два изменения, 72 ячейки, без сдвига: подтверждён
Тест: `test_l0109_01_exactly_two_changes_no_shift` (`tests/test_L01_09.py:61–108`).
Лог: `fast_five.log`; независимая сверка `git show 23534a82`.

```python
changed = [i for i, (b, c) in enumerate(zip(bcells, cells)) if _src(b) != _src(c)]
assert len(cells) == 72 and changed == [53, 55]
assert b.get('metadata') == c.get('metadata') and b['cell_type'] == c['cell_type']
```

Независимо: 72 ячейки; изменён `source` только [53]/[55]; outputs не изменились ни у одной;
metadata не изменилась ни у одной; id/type совпадают; id-карта [54] `l01-04-ab-calc`, [55] verdict,
[56] `l01-08-ab-aa`, [57] `l01-08-aa-result`, [58] `l01-08-ab-power`, [59] `l01-04-when`,
[60] `C6rd9g1HTV8a`, [61] demo сохранена; `l01-04-ab-aa` отсутствует; `show` у [54]/[56]/[58];
[54] source/1 PNG, [29] 2 PNG, [13] widget-view не менялись; l01-кадров нет; `env/*`, README,
ADR 0065/0066 побайтно равны `23534a82`.

[53]: блок «Генератор:» содержит ровно 2 bullet:
`- Группы по 20 000 пользователей в каждой;` и
`- Логнормальная генерация с истинными медианами 40 мин (контроль) и 36 мин (тест), $\sigma = 0.8$;`.
Третий bullet удалён; первый абзац заканчивается «…проверим, накрывает ли интервал истину.»,
`**Как считаем:**` и два top-level bullet сохранены.

[55]: `_paras(s55)[0]` начинается `**Что показывает вывод.** ` и заканчивается `равно 0.0002.`;
следующий абзац — ровно `**Проверка валидности критерия.**`; далее вводный абзац с двумя bullet
FPR/power и финальный абзац «Для каждого сценария…» — как в L01-08. Box/10 боксов/[16] 3 абзаца
структурно не изменились.

### INV-L0109-02 — отсутствие удалённых фраз и сохранность остальных: подтверждён
Тест: `test_l0109_02_removed_and_preserved_phrases` (L113–139). Логи: `fast_five.log`, `headless_audit.log`.

```python
for bad in ('Истинная разность, известная из генератора', 'интервал её накрывает'):
    assert bad not in all_text, bad
for bad in REMOVED_53: assert bad not in s53, bad
for bad in REMOVED_55: assert bad not in s55, bad
```

Во всём ноутбуке нет «Истинная разность, известная из генератора» и «интервал её накрывает».
В [53] нет «Истинные медианы», «−4.00», «знает только симуляция»; в [55] нет «Истинная разность»,
«известная из генератора», «интервал её накрывает», «−4.00». В [53] сохранены «…проверим, накрывает
ли интервал истину.», `40 мин`, `36 мин`, `\sigma = 0.8`, `Группы по 20 000...`. В [59] сохранены
`40.00`, `36.00`, `−4.00`; в [54] stdout содержит `Истинная разность -4.00 мин; 95% ДИ накрывает
истину: да`, `40.00`, `36.00`; `def bootstrap_effect` на месте; [57] `R=1000`, [58] `R_pow = 1000`,
`n_pow = 2000`. Headless body не содержит ни одной из пяти удалённых фраз (включая «Истинные медианы —
40.00 и 36.00» и «на реальных данных её не знают»).

### INV-L0109-03 — тесты и реестры актуализированы без ослабления: подтверждён
Тест: `test_l0109_03_registries_and_env01` (L144–175); актуализированный `test_L01_08.py` (diff
`gen_bullets 3→2`, `genLi 3→2`, негативы [53]/[55], окончание `0.0002.`). Логи:
`fast_five.log`, `registry_audit.log`, `AI-core.log`.

```python
assert l01['after_cells'] == 72 and l01['only_removed'] == 23
assert sum(r['after_cells'] for r in REG['lectures'].values()) == 1282
assert sum(r['only_removed'] for r in REG['lectures'].values()) == 343
assert l01['cells'][i]['sha256'] == hashlib.sha256(_src(cells[i]).encode()).hexdigest()
```

Независимый аудит: l0104 — 72/72 source/metadata/type/id без ошибок; p106 изменён только `01`
(changed `[25,38,40,44,46,48,50,52,53,55,56,57,58,59]`; 53/55 в changed); source sha [53]/[55] совпадают;
`reading.lectures.l01.visible=72`, `reading.all.l01=72`, `total_visible=1753`, slides 21/503;
`visible_sha256` совпал с пересчитанным по `site_build/env/data/l01.json`
(`8964262c…607`); `ported_outputs` rWVQEMQKDMKY — i=29/base_i=31, без изменений; `numcheck_before`
пересчитан (P1_06 numcheck-тест прошёл); `test_P1_06.py` суммы 1282/343; whitelist ENV01 содержит
узкие пути L01-09; `l0104_problems(nb)==[]`, мутация → непусто. `test_L01_08.py` обновлён точечно:
[53] 2 bullet/негативы, [55] негативы и окончание box, headless `genLi=2`; остальные assert'ы
(включая legacy L01-04) сохранены — удалённых `def test_` в diff нет.

### INV-L0109-04 — сборка/env/headless и свежесть: подтверждён
Тесты: `test_l0109_04_built_json_and_headless` (L180–259) и slow
`test_l0109_04_fresh_equals_saved` (L272–289). Логи: `slow_five.log`, `headless_audit.log`,
`build_site.log`, `env_check.log`, `registry_audit.log`.

```python
assert len(d['cells']) == 72 and len(d['slides']) == 21 and not any('frames' in c for c in d['cells'])
assert len(done['cells']) == 72 and errors == []
assert all(_stdout_clean(fresh, env) == _stdout_clean(saved, env) for code cells)
```

Сборка: rc 0, 24 занятия / 503 слайда; `env --check` — 24/24; `l01.json` — 72 ячейки, 21 слайд,
`frames` ни у одной (и ни в одном другом data), [53]/[55] source без удалённых фраз, demo widget-view;
sha256 `l01.json` = `11fa94ee75485e266e5366c46e18cd25613e5eb0a4226edd89799bc70869e6ca`.

Headless (viewport 1258×802): **10** walkthrough-боксов; [16] — label + 3 `<p>`; [53] generator `ul`
из **2** `li`, top-level `ul` из 2 `li`, strong-метки «Эффект и доверительный интервал»/«p-value»,
вложенные `<ol>` 3 и 4 шага, `li ul > li` 6 и 8; [55] `ul` ровно один с 2 `li`, box-абзац заканчивается
`0.0002.`, заголовок отдельным `<p>`; таблица 9 `<tr>`/24 `<td>`/16 содержательных `• `, все 8 строк
точно равны эталону, `<br>` отрендерен, сырого нет; [54]/[56]/[58] имеют
`<details class="code-block">`, summary `Код · 78 строк/33 строки/19 строк`, после `open=true` виден
исходник (`def bootstrap_effect`; `default_rng(42)`/`R = 1000`/`fp_p`; `default_rng(43)`/`R_pow = 1000`/
`reject_p`), в [56] нет power-кода, в [58] нет A/A-кода; 13 `.katex-display`, overflow=[]; frames=0,
ranges=0; kernel-URL=[]; единственный http failure — favicon 404; у l06 панелей 0.

Медленный прогон (общая `l01_executed`, `backend=None`, `lesson='01'`, timeout 1800/7200):
**5 passed, 41 deselected, 378.58 с**; 72 ячейки, 0 error; stdout всех code-ячеек совпал с сохранённым;
[29] 2 PNG; [54] 1 PNG; [56]/[58] fresh=saved; demo widget-view; мини-демо/остальные source не менялись.

## 3. Матрица INV / трассировка

| INV | Что проверено | Тест / лог | Статус |
|---|---|---|---|
| 01 | 72 cells; только [53]/[55] source; id/type/metadata/outputs без сдвига; [53] 2 bullet; [55] окончание `0.0002.` | `test_l0109_01_*`; `fast_five.log`; diff `23534a82` | подтверждён |
| 02 | нет удалённых фраз; сохранены `40/36/σ=0.8`, «проверим… истину», `−4.00/40.00/36.00` в [54]/[59] | `test_l0109_02_*`; `headless_audit.log` | подтверждён |
| 03 | p106/l0104 source sha/visible/slides/numcheck, totals 1282/343, ported; ENV01; AI-core; актуализация L01-08 без ослабления | `test_l0109_03_*`; `registry_audit.log`; P1_06/AI-core | подтверждён |
| 04 | build/env; 72/21, frames=0; headless 10 боксов/code-блоки/таблица/формулы/0 kernel; slow fresh=saved | `test_l0109_04_built_json_and_headless`, `test_l0109_04_fresh_equals_saved`; логи сборки/slow/headless | подтверждён |

Трассировка двух изменений:
- [53] `l01-04-ab-text` — удалён только третий bullet «Истинные медианы — 40.00 и 36.00 мин, истинная
  разность — −4.00 мин (её знает только симуляция — на реальных данных её не знают).»; подтверждено
  структурно и в DOM (`genLi=2`), первый абзац и все остальные элементы целы.
- [55] `l01-04-ab-verdict` — удалено только последнее предложение box-абзаца «Истинная разность,
  известная из генератора, −4.00 мин: интервал её накрывает.»; box заканчивается `0.0002.`,
  остальные блоки без изменений; подтверждено структурно, в DOM и в собранном `l01.json`.

## 4. Математическая / смысловая сверка

Изменения редакционные и не меняют статистический смысл: оценка/ДИ/p-value в [54], код
`bootstrap_effect`, A/A 0.045/0.046, мощность 0.891/0.912 при R=1000, n=2000, B=400, seed 42/43,
double n=500/σ=0.5 и 2 PNG, таблица 8 строк — без изменений. В [53] остаётся обещание проверить,
накрывает ли интервал истину (сам вопрос), при этом удалены утверждения об истинной разности и
«знает только симуляция»; в [55] вывод ограничен наблюдаемыми числами и p-value, без утверждения
об истинной разнице. В [54] и [59] фактические `−4.00/40.00/36.00` сохранены, так что числовое
содержимое курса не потеряно. Расхождений с §3 спеки нет.

## 5. Известные давние красные / baseline

- **`test_P1_06::test_p106_practices_untouched`** — preexisting: на `HEAD l01-09` 15 passed/1 failed;
  extra — 6 файлов `practice-kit/cases/p2..p7/.../llm/blocks.json`. Они уже отличаются от P1-06 BASE
  `e54463877ede44fa56ef81b9719da73ded6b6663` на базе `23534a82` (git diff по p2..p7 непуст), а
  `git diff 23534a82 42633b51 -- practice-kit` пуст — L01-09 practice-kit не менял. Не чинил.
- `test_L01_01.py`: 6 failed, 14 passed — те же давние F7 (`demo_csv_*`, `new_sections_placed...`,
  `readme_h1...`, `new_md_numbers...`); два целевых теста зелёные.
- `test_ENV01E`: только чужой `.github/workflows/publish_versions.yml`.
- `test_V1`: два счётчика `corpus_total` остаются известными красными; с `-k "not corpus_total"` 27 passed.

## 6. Замечания / открытые вопросы оркестратору

1. **P1_06 baseline-красный** — следствие practice-kit p2..p7 blocks, уже изменённых в базе
   `23534a82` относительно P1-06 BASE; L01-09 их не трогает. Оркестратору учесть как baseline-долг.
2. **`main` ушёл вперёд:** `HEAD=42633b51` основан на заявленной базе `23534a82`, но на момент
   коммита тестера `main` = `04ef2c0d` (P1-10); `main` не является предком ветки. P1-10/чужие
   ветки не трогал; перед вливанием L01-09 нужен перенос на актуальный `main` и при необходимости
   повтор целевых проверок.
3. **Headless-ширина:** viewport помощника 1258×802 (окно 1280×900), не ровно 1280×800; все 13
   формул помещаются, overflow=[].
4. **Синхронизация §7** (Teacher/студент/Lectoria) в этом worktree не выполнялась и тестером не
   проверялась; задача остаётся in progress до R4–R6.
5. **Пробелов покрытия не найдено:** `tests/test_L01_09.py` и `tests/test_L01_08.py` покрывают
   INV-01…04, позитивные/негативные фразы, реестры, ENV01, headless и slow; тестовые файлы тестером
   не изменялись. Чужие `IMPROVEMENT-BACKLOG.md` и `specs/L01-09.md` не коммитятся.
