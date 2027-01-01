# L01-09 — отчёт кодера

**Спека:** `specs/L01-09.md` v1.0. **Ветка:** `l01-09`, worktree `.course-tools/work/l01-09`.
Только HTC; синхронизация Teacher/student/Lectoria на этом этапе не выполнялась.

## Что сделано

- **Ноутбук 01 — 72 ячейки, изменены только source [53] и [55] (markdown, без outputs):**
  - [53] `l01-04-ab-text`: из блока «Генератор:» удалён третий bullet
    `- Истинные медианы — 40.00 и 36.00 мин, истинная разность — −4.00 мин (её знает только симуляция — на реальных данных её не знают).`;
    осталось ровно 2 bullet (группы по 20 000; логнормальная генерация 40/36 мин, `\sigma = 0.8`).
    Первый абзац (включая «…проверим, накрывает ли интервал истину.»), «**Как считаем:**»,
    bullet «Эффект и доверительный интервал» / «p-value», шаги и формулы сохранены.
  - [55] `l01-04-ab-verdict`: из первого (box) абзаца удалено последнее предложение
    `Истинная разность, известная из генератора, −4.00 мин: интервал её накрывает.`; абзац
    заканчивается `…p-value по бутстрепу со сдвигом к $H_0$ равно 0.0002.`. Остальные абзацы
    (заголовок «**Проверка валидности критерия.**», вводный, 2 bullet, финальный) не менялись.
  - Все остальные ячейки (source/id/type/metadata/outputs/PNG) побайтно равны `23534a82`;
    перевыполнение не выполнялось, код/выводы/PNG не трогались. `−4.00`/`40.00`/`36.00` сохранены
    в [54] (stdout «Истинная разность -4.00 мин; 95% ДИ накрывает истину: да») и [59] (power-текст),
    таблица 8 строк, 10 боксов, id-карта и `lecture.code='show'` у [54]/[56]/[58] не менялись.
- **Тесты:** новый `tests/test_L01_09.py` (INV-L0109-01…04; fast 4 + slow через `l01_executed`);
  `tests/test_L01_08.py` актуализирован точечно: `len(gen_bullets) 3→2`, убрана проверка bullet[2],
  добавлены негативы (`Истинные медианы — 40.00 и 36.00`, `знает только симуляция`, `−4.00` в [53];
  `Истинная разность`, `известная из генератора`, `интервал её накрывает`, `−4.00` в [55]),
  проверка окончания box-абзаца `равно 0.0002.`, `genLi 3→2` в headless и негативы в innerText.
  `tests/test_L01_04.py`, `tests/test_L01_06.py`, `tests/test_L01_07.py` — прогон без изменений
  (удалённых фраз не требовали). `test_P1_06`, `test_ENV40`, `test_AI_core_untouched`, `test_V1`,
  `test_ENV26`, `test_L01_01` — не менялись.
- **Реестры:** `tests/p106_registry.json` — source sha [53]/[55], `visible_sha256`/`slides_sha256`
  (каноническая sha256 слайдов), `reading.all.l01.*`, `numcheck_before["01"]`; 72 cells,
  only_removed=23, totals 1282/343, visible 72, total_visible 1753, slides 21/503 — без изменений
  структуры; `tests/l0104_registry.json` — source sha [53]/[55] (72 cells; `ported_outputs` без
  изменений, i=29/base_i=31); `tests/test_ENV01.py` — whitelist-расширение L01-09.

## Команды и фактические результаты

Все прогоны — с `TEMP/TMP/TMPDIR` внутри `site_out/L01-09`; AI-core — с `--basetemp` на коротком
subst-пути внутри `site_out`.

| Команда | rc | Результат |
|---|---:|---|
| `python site/build_site.py` | 0 | 24 занятия, 503 слайда; l01 — 72 ячейки, 21 слайд, `frames`=0 |
| `python env/build.py --check` | 0 | «Итог: 24 из 24 ok» |
| `pytest tests/test_L01_09.py tests/test_L01_08.py tests/test_L01_07.py tests/test_L01_06.py tests/test_L01_04.py -q -m "not slow"` | 0 | **41 passed**, 5 deselected (24.49 с) |
| `pytest ... -q -k "l0104_07 or l0106_07 or l0107_07 or l0108_07 or l0109_04"` | 0 | **6 passed** (348.56 с; один прогон ноутбука через `l01_executed`; в выборку также попал fast headless `test_l0109_04_built_json_and_headless`) |
| `pytest tests/test_P1_06.py tests/test_ENV40.py tests/test_ENV26.py -q -m "not slow and not aggregator"` | 1 | 29 passed; единственный красный — preexisting `test_p106_practices_untouched` (6 `practice-kit/cases/.../llm/blocks.json` изменены в базе, не нами) |
| `pytest tests/test_L01_01.py -q -k "block_section or cluster_section"` | 0 | 2 passed |
| `pytest tests/test_AI_core_untouched.py -q --basetemp=R:\b` | 0 | 17 passed |
| `pytest tests/test_V1.py -q -m "not slow and not aggregator" -k "not corpus_total"` | 0 | 27 passed, 4 deselected |

Headless (в составе `test_l0109_04_built_json_and_headless`): 10 walkthrough-боксов, у [16] label+3 `<p>`,
генератор [53] — `ul` из **2** `li`, top-level `ul` 2 `li`, вложенные `ol` 3/4 и `ul`, [55] box/заголовок/
2 bullet с окончанием `0.0002.`, таблица 9 `<tr>`/24 `<td>`/16 содержательных `• `, code-блоки
[54]/[56]/[58] присутствуют и раскрываются, 13 `.katex-display` без overflow, 0 kernel-URL, у l06
панелей 0, удалённых фраз в body нет — всё зелёное.

## Давние красные / вне задачи

- Baseline `test_p106_practices_untouched` (долг P1-09/P1-10) — не чинился.
- F7 (6×`test_L01_01`, `test_ENV01E` чужой workflow, 2 счётчика `test_V1`) — не чинились.
- Синхронизация Teacher/student и проверка Lectoria (§7) не выполнялись — задача in progress.
