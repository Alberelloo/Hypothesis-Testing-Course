# Кодер B — P1-06, волна 1b: лекции 07–12

Дата: 2026-12-30. База: `main`, HEAD `e5446387` (тег `pre-p1-06`). Коммит не делался (по брифу — коммитит lead).
Спека: `specs/P1-06.md`; бриф: `reports-local/p1-06-briefs.md`, раздел «Кодер B».

Рабочая папка: `.course-tools/work/p106/coder-b/` — `before/` (снимок ноутбуков до правки), `registry.json`
(I4: по каждой сохранённой ячейке sha256 source до/после), `edit_stats.json`, `removed_ids.json`,
логи исполнения и прогонов (`exec/<L>/executed.ipynb`), `pytest_*.txt`.

## Итог

| Лекция | Ячеек до | `only` удалено | `slideshow` снято | Ячеек после | Правки source (сверх снятия метаданных) |
|---|---:|---:|---:|---:|---|
| 07 | 72 | 19 | 14 | 53 | `l07-s-cloud` — перенос `cv.archetypes.funnel` → matplotlib |
| 08 | 164 | 30 | 9 | 134 | — |
| 09 | 63 | 9 | 9 | 54 | `l09-boundary` — перенос `cv.archetypes.trajectory_boundary` → matplotlib |
| 10 | 86 | 14 | 11 | 72 | `6_EN73xFVmBi` (md), `l10-recursion-steps` (code) — убраны упоминания `make_figures.py` |
| 11 | 52 | 15 | 5 | 37 | — |
| 12 | 81 | 9 | 8 | 72 | — |
| **Σ** | **518** | **96** | **56** | **422** | **4 ячейки** |

- `only` — ровно числа §2.1: 19, 30, 9, 14, 15, 9. Все удалённые — markdown с id `vis26-<лекция>-*`
  (полный список id — `registry.json`, поле `removed_ids`).
- У всех остальных ячеек снят только ключ `metadata.slideshow` (`metadata.id`, `cell.id`, outputs, прочее —
  без изменений); у лекций 08 и 11 снято 9 и 5 меток, у 10 (после удаления only) — 11, у 12 — 8.
- После правки в л07–л12 нет ни `metadata.slideshow`, ни id с префиксом `vis` (`vis_ids_remaining: []`).
- Ядро 07/12: тексты (markdown) не менялись; в л07 изменён только code-код перенесённой фигуры
  (`l07-s-cloud`, разрешено Q2/брифом), в л12 — только удаление `only`-ячеек и снятие slideshow.
- `cv.color`/`cv.archetypes` в л07–л12, кроме двух перечисленных ячеек, не было; `course_viz` в
  сохранённых ячейках л07–л12 больше не встречается.

## I4 — sha256 source сохранённых ячеек (до → после)

Реестр: `.course-tools/work/p106/coder-b/registry.json` (копия — `reports-local/p1-06/coder-B-registry.json`).
Агрегат — sha256 строк `<id>\t<sha256(source)>`, склеенных `\n` (как у кодера C);

| Лекция | До | После | Равно |
|---|---|---|---|
| 07 | `e321b82c3171d6ab7a36582ba039a17bd4af8c3822c4dc3bdf380c9656c55b00` | `243556b53a0462892ed038d404a51b035fa177a468ba6373cfec4b25e8556174` | нет (порт `l07-s-cloud`) |
| 08 | `8c74d260157187d4c54da9827707ea0a26c1c14b4104a963fd45cc4f86903968` | = | да |
| 09 | `1b7035d192cfb5232c6e879422d63b93305a1211863c13a1db3a873726bb1ff5` | `4835e46dc944e5edfd55c7862ca47cfdce136814b47c3ef7bd0a80ef47e185d7` | нет (порт `l09-boundary`) |
| 10 | `7a8bb9d45eb1651b3aa5dc1a32edad25be27bc72ba5c9b68b30ef82096de62cc` | `e518b5adea27e214cfac46e5cbe5cf6da6db30d64ddc11b1cf52e579ff9a7560` | нет (2 текстовые правки) |
| 11 | `d53baddf066700dbe7352e0aacca9e4d27c6c47a196c9af7ca60c01e6fcb7d1b` | = | да |
| 12 | `151766369fec2b90a784a3c8028e7f4ed2e3f7f39a4a327ceac17a8d4d0e311d` | = | да |

Изменённые source (before → after):

| Лекция | id | before | after |
|---|---|---|---|
| 07 | `l07-s-cloud` | `076279c523395ca84a69bf15ebb6af47732ff7b800ba943e3e01129f2c36bd18` | `16a9c91137652cbe126989e53b4b8e65ab65a6d6d13fc59c7b95eea11d783ef1` |
| 09 | `l09-boundary` | `02c98087c34179cee91e3782c2c5a15287020394a6b7ccefbacb906b0cedd884` | `c50dabce6747a853c2a438983a1cd90914eb032d563a54b5a2d182bc1667858b` |
| 10 | `6_EN73xFVmBi` | `c7f1124a60c9994de2541f7bd81517904cc36764c93c8943c1d461ac95a562a2` | `a94a5024743bbdc22b483c129e53f2e5a0792d8a6b2480e954a80af99d7b27be` |
| 10 | `l10-recursion-steps` | `86402ed97c6e77cdd28e3705ef40e02e8cb3d679a8adc8aed1b5a5f14a8bb23d` | `406d6468bdf3716da651f2b4043d5888f1191ada5d74f853b5b9304c6883dbf2` |

Все остальные 418 сохранённых ячеек — sha256 source равны базе (и `outputs_sha256` тоже: outputs
ноутбуков при правке не переписывались).

## Перенесённые ячейки (Q2, visual-design)

Интерфейс функций и имена модульных переменных сохранены; данные и порядок обращений к RNG — те же;
`interact`/виджеты не тронуты.

### Л07 `l07-s-cloud` (idx 66 → 49)

- Убраны: `from matplotlib.text import Text`, `sys`/`Path`-хак поиска `course_viz`, `import course_viz as cv`,
  вызов `cv.archetypes.funnel(...)` и цикл масштабирования кегля `Text`.
- Вместо архетипа — `plt.subplots(figsize=(9.0, 5.0))`: `scatter(effect, se, s=28, color=BLUE, zorder=3)` ×
  `axvline(true_effect, color=RED)` × две линии контура `±Z_ALPHA·se_axis` (GRAY, `--`), `invert_yaxis()`,
  оси «эффект»/«SE», тот же заголовок-вывод (с долей значимых), легенда снаружи
  (`bbox_to_anchor=(1.01, 1.0)`, `frameon=False`), подпись-допущение внизу.
- RNG: `np.random.default_rng(SEED + 70)` и два `rng.binomial(...)` в том же порядке, что до правки.
- Числа в выводе до/после совпадают (stream побайтно: `Доля значимых: 6.5%`, `Доля S-ошибок…: 20.8%`,
  `Минимальный |эффект|…: 1.18 п.п.`); сохранённый вывод ячейки — widget-view + этот stream (без png,
  как и в базе); `IntSlider(value=5_000, min=1_000, max=30_000, step=1_000, description="n на группу")` сохранён.

### Л09 `l09-boundary` (idx 59 → 50)

- Убраны sys/Path-хак, `import course_viz as cv`, вызов `cv.archetypes.trajectory_boundary(...)`.
- Вместо архетипа — `plt.subplots(figsize=(9.0, 4.5))`: `plot(looks_share, stat, color=BLUE)` ×
  `plot(looks_share, boundary, color=RED, '--')`, маркеры `stat >= boundary` (как в архетипе),
  оси «доля данных»/«статистика», тот же заголовок `Граница «{method}»: …`, легенда снаружи,
  подпись-допущение внизу. `_boundary_curve`, `boundary_demo`, цикл `summary_rows`, `Dropdown`
  (`горизонталь/SPRT/OBF/anytime-valid`) — без изменений.
- RNG-вызовы не добавлялись и не переставлялись; stream совпадает с базой (FPR/размер/пересечения).

Замечание к I11: сохранённый вывод обеих интерактивных ячеек — только `widget-view` display_data +
stream; `image/png` в outputs ноутбука не было и в базе (кадр рисуется в Output-виджете при interaction).
Статический PNG принудительно не добавлялся (решение lead 2026-12-30; формулировка I11 будет поправлена
в спеке). Обычный (не интерактивный) рендер обеих фигур проверен вручную вызовом `s_cloud(5_000)` /
`boundary_demo('горизонталь')` — PNG получен и просмотрен, заголовки/оси/легенды/подписи на месте.

## Л10 — мёртвые assets и упоминания

Удалены (git-tracked, `git rm`-не делал — файлы удалены с диска):
`assets/make_figures.py` (20 951 Б), `assets/l10_recursion-light.gif` (287 813 Б),
`assets/l10_recursion-dark.gif` (289 406 Б), `assets/l10_conv.png` (117 570 Б), `assets/l10_init.png`
(75 300 Б), `assets/l10_trunc.png` (76 885 Б); `assets/__pycache__/` (не в git, `.gitignore:22`) — с диска.
Остался `assets/l10_recursion.gif` (287 813 Б) — встроен в markdown `6_EN73xFVmBi` (`<details>`) и
упомянут в комментарии code `l10-recursion-steps`.

Правки текста (только эти обороты):
- md `6_EN73xFVmBi`: `$…\ 1{,}00$ (кадры строит скрипт \`assets/make_figures.py\`), а не для сетки…` →
  `$…\ 1{,}00$, а не для сетки…`;
- code `l10-recursion-steps` (комментарий): `… β(t) = β·t³). Рекурсия та же, что в скрипте\n# анимации
  assets/make_figures.py; все числа на рисунках вычисляются этим кодом.` → `… β(t) = β·t³). Все числа на
  рисунках вычисляются этим кодом.` (строк стало на одну меньше; код и выводы не тронуты).

## Тесты

Удалены (по классификации: защищают только удаляемый слой, чтение не проверяют):

| Файл | Размер | Что защищал |
|---|---:|---|
| `tests/test_VIS26_07.py` | 89 922 | VIS-26 пакет 07: slides-only тезисы, метки колоды, 72 ячейки |
| `tests/test_VIS26_08.py` | 79 599 | VIS-26 пакет 08: 30 slides-only тезисов, метки, колода |
| `tests/test_VIS26_09.py` | 78 919 | VIS-26 пакет 09: 9 тезисов, 9 меток, колода |
| `tests/test_VIS26_10.py` | 78 917 | VIS-26 пакет 10: 14 тезисов, 11 меток, колода |
| `tests/test_VIS26_11.py` | 74 171 | VIS-26 пакет 11: 15 тезисов, колода |
| `tests/test_VIS26_12.py` | 78 465 | VIS-26 пакет 12: 9 тезисов, метки, колода |
| `tests/test_ENV18.py` | 25 421 | поячеечный профиль лимитов `figures/timeouts.json` + `figures/build.py`/`runner.py` (л10 `code-heatmap` = 900 с) — весь слой `figures/` удаляется P1-06 |

Не трогал (решение lead 2026-12-30): кросс-лекционные VIS-тесты, которые упоминают л07–12
(`test_VIS07.py`, `test_VIS08a.py`, `test_VIS09c.py`, `test_VIS17.py`, `test_VIS23.py`, `test_VIS27.py`) —
волна 3 (кодер E); `test_AI_core_untouched.py` — кодер F (ребаза базы). Они покраснеют от удаления
`only`/переноса ячеек — это ожидаемо до волн 3–4.

## Исполнение (I5)

`tests/exec_helpers.execute_notebook`, `backend=None` (inline; для 07–12 `NOTEBOOK_BACKEND` не задан,
как и в тестах), `cell_timeout=900`, `total_timeout=3600`, в копии папки лекции; л10 — с
`extra_env={"COURSE_FAST": "1"}` (так же исполняет `test_B15b`). Все code-ячейки проходят без ошибок;
text/stream-выводы после исполнения побайтно совпадают с сохранёнными в ноутбуке у всех ячеек
(включая перенесённые: stream тот же). Сохранённые в ноутбуках outputs не переписывались: перенесённые
интерактивные ячейки png в outputs не имели и в базе, а остальные outputs совпадают с базой.

| Лекция | Время исполнения, с | Ячеек | Отличий text/stream свежего прогона от сохранённых outputs | png-выводов после исполнения | Примечание |
|---|---:|---:|---:|---:|---|
| 07 | 18.2 | 53 | 0 | 5 | — |
| 08 | 67.8 | 134 | 0 | 16 | — |
| 09 | 148.9 | 54 | 0 | 7 | — |
| 10 | 541.2 | 72 | 6 | 1 | см. ниже: FAST=1 vs сохранённые FAST=False, окружение |
| 11 | 87.7 | 37 | 0 | 4 | — |
| 12 | 231.8 | 72 | 0 | 14 | — |

По л10 отличия свежего прогона (COURSE_FAST=1) от сохранённых outputs — не от моей правки:
`code-heatmap` / `code-powerloss-heatmap` печатают FAST-числа (2.1→5.8% вместо 2.3→5.0%; 0.5/25.9 вместо
1.1/24.5), в stderr появились tqdm-бары, а interact-ячейки (20 `Av2rA3xrM_tL`, 30 `8b4ToC1BUr4u`, 56
`code-035`) теперь дают ещё `execute_result <function …>`; у правленой только в комментарии ячейки 33
`l10-recursion-steps` `Figure size` 1200x450 → 1390x450 (окружение matplotlib), stream тот же.
Сохранённые outputs во всех 6 ноутбуках не
переписывались, поэтому сравнение сохранённых text/stream до/после — побайтно равно у всех 422 ячеек.
Для I5 тестеру нужен before-прогон в том же режиме (`COURSE_FAST=1` для л10), а не сохранённые outputs
(они сняты в FAST=False); код л10 я не менял, кроме комментария, сиды те же.

## Прогоны тестов

- `pytest tests/test_B01.py` (PYTHONUTF8=1): **467 passed, 3 skipped, 2 failed** — оба падения не от 1b:
  `test_inv_1b_allowlist[01 …]` (лекция 01, зона кодера A) и `test_inv_9_site_builds` (`stdout is None`
  после `UnicodeDecodeError` в subprocess-читателе при Windows-redirect — окружение). Без `PYTHONUTF8=1`
  падений больше (cp1251-декодирование вывода подпроцессов — окружение).
- Не-VIS сабсет по лекциям 07–12 (47 файлов, 1119 тестов без B01) запущен с `PYTHONUTF8=1`; к моменту
  возврата отчёта не завершён: в нём slow-тесты (`test_B15b` исполняет л10 ~540 с, `test_B16`/`test_B10d2`
  запускают вложенный pytest). По указанию lead не дожидались; прогон остановлен. Срез `-m "not slow"`
  тоже не дошёл (остановлен на вложенном pytest из `test_B10d2`, после ~6% — `pytest_fast.txt`, 164 Б:
  `..FF..FF..EE..EE..F`), деталей падений из буферизованного вывода нет — разбирать в волне 3/тестеру.
- Удалённые тесты (`test_VIS26_07…12`, `test_ENV18`) — см. таблицу выше; правленых тестов нет.
- Ожидаемо красные до волн 3–4 (не трогал, вне брифа): кросс-лекционные VIS-тесты
  (`test_VIS07`, `test_VIS08a`, `test_VIS09c`, `test_VIS17`, `test_VIS23`, `test_VIS27`),
  `test_AI_core_untouched.py`; а также тесты, читающие удалённые l10-assets (`test_ENV13.py`,
  `test_ENV58.py`, `test_Q12.py`, `test_V13.py`, `test_V2.py`) — их адаптация/удаление в волнах 2–4
  (ENV13/34e — кодер E; см. §2.5 спеки).

## sha256 файлов ноутбуков после правки (сырые байты файла)

| Лекция | Байт | sha256 |
|---|---:|---|
| 07 | 552 970 | `e27d6efbe3db3e40566ea0ba82ec7bf1cfc8bea97b8f4e566953446ac7e0c0b8` |
| 08 | 1 123 262 | `3cc918452dbc355d767d22d5bbdbf2a553de9c18967819a26640d00052a1d52e` |
| 09 | 1 169 577 | `f9ebf6c7663b23b4e7bcd4d44841140daa666e980b3fc7dca9fe917b6ca7cf65` |
| 10 | 1 548 693 | `f8cd31668040e17c3f231b636ddf5e2076b468d9f47f0c6b4a26ab8b323bf5a7` |
| 11 | 1 995 560 | `e21b222b2119d84b533350f7d56108a3d28eb90c2a9f21eb152cc02c3f38080f` |
| 12 | 2 265 907 | `e49049b1dcf8af623d9482367197ce54cc2191d3cfe316813031d44080490988` |

## Отклонения / замечания для lead, F, тестера

1. I11: обе перенесённые ячейки — интерактивные (`interact`), сохранённый вывод в базе — widget-view +
   stream без `image/png`; png не добавлял (обновлённая формулировка I11/бриф это допускает: stdout
   побайтно тот же). Визуальная проверка — отдельными вызовами callback'а.
2. I5/л10: сохранённые outputs л10 — FAST=False-числа; свежий прогон идёт с `COURSE_FAST=1` (иначе heatmap
   не уложить в 900 с) и даёт другие числа (см. выше) — baseline тестера должен быть свежим before-прогоном
   в том же режиме, а не сохранёнными outputs.
3. Выводы и `execution_count` ноутбуков не переписывал: правки source только в 2 перенесённых ячейках
   (интерактивные, новых png нет) и в 2 ячейках л10 (текст/комментарий; stream тот же). Saved outputs
   побайтно = базе у всех 422 ячеек.
4. `reports-local/p1-06/coder-B-registry.json` — копия `registry.json` (полный поячеечный реестр
   sha256 source до/после, `removed_ids`, `changed_source_cells`) для I3/I4.
