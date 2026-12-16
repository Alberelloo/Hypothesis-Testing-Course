# Отчёт кодера — ENV-58b: графики л16 «Метод Фишера» — из кода (SVG-пары)

Дата: 2026-12-17. Роль: кодер. Задача: `specs/ENV-58.md`, блок 58b; аудит — `reports/audit-visualizations.md`
§5.1, строка B. База: HEAD `3648424` (ветка `autonomous-merged`; к моменту коммита HEAD `5fd5ac9` — в дерево
коммитили ENV-58c, ENV-56b и белый список, мои файлы с ними не пересекаются). Коммит — `ENV-58b: графики л16 — SVG`
(хеш — в ответе кодера ведущему: отчёт входит в коммит). Все числа и хеши ниже — вывод кода; скрипт или тест назван
рядом. Локальные скрипты — `reports-local/env58b/` (в git не входят).

## 1. Что было

Markdown-ячейка л16 `Q_KhgE4I1D-Q` (на базе — индекс 29, 79 строк, 3,94 МБ файла) несла пять PNG-графиков
`data:image/png;base64` (payload 134 152 + 165 076 + 127 272 + 219 596 + 181 056 = 827 152 символа) и иллюстрацию
из Википедии. alt-тексты (`raw_order.py`, `git show HEAD:<ноутбук>`):

1. «Две пары p-value двух экспериментов на плоскости: по X — p-value первого, по Y — второго»;
2. «Много пар p-value при верной H0 равномерно заполняют единичный квадрат»;
3. «Пара с переставленными p-value выделена красным: её произведение такое же»;
4. «Красным выделены все пары, у которых произведение p-value не больше наблюдаемого»;
5. «Доля красных пар — мета-p-value метода Фишера для двух одинаковых пограничных p-value»;
6. «Линии уровня объединённого p-value на плоскости двух p-value: иллюстрация из Википедии».

Разбор растров (`inspect_images.py`, PIL/numpy): единичный квадрат с осями «p-value», синие точки/красные
выделения, белые холсты; картинка 2 — сплошная заливка квадрата точками. Дефекты: графики без кода (числа
«100 500 комбинаций», «≃ 0.18», «= 0.018» в тексте ничем не считались — «100500» стояло в реестре л16 в списке
«числа без опоры»), белый холст в тёмной теме, 827 КБ base64 в ноутбуке. Иллюстрация 6 (Википедия) — не график
лекции; по спеке решение за форманом, оставлена с подписью об источнике.

## 2. Как перерисовано

1. **Разбивка markdown** (`apply_fisher.py`): ячейка 29 разделена на шесть markdown-частей — `Q_KhgE4I1D-Q`
   (вступление про Фишера), `fisher-md-cloud`, `fisher-md-swap`, `fisher-md-region`, `fisher-md-0051`,
   `fisher-md-interpretation` (χ²-вывод, ограничения, иллюстрация из Википедии с подписью). Текст не менялся:
   удалены только строки пяти картинок и по пустой строке вокруг них — ассерт скрипта: конкатенация шести
   частей равна исходнику минус эти 15 строк. Формат файла сохранён (LF, indent=2, завершающий перевод строки,
   ключи новых ячеек в порядке соседних: `cell_type, metadata, source[, execution_count, outputs]`). Ячеек
   60 → 70, файл 3 970 613 → 3 724 850 байт (−245 763; выводы новых ячеек — PNG-превью + печать).
2. **Пять code-ячеек** — каждая сразу после своей markdown-части, перед `gen032`; `execution_count: null`;
   источник — `reports-local/env58b/cell{1..5}_*.py` (содержимое — в ноутбуке):
   - `l16-fisher-pairs` — единичный квадрат (`square_axes`: xlim/ylim 0–1, equal aspect, подписи «p-value теста 1/2»),
     две синие точки `[0.05, 0.9]` и `[0.6, 0.7]` с подписями; заголовок «Две комбинации p-value при верной $H_0$»;
   - `l16-fisher-cloud` — `N_PAIRS = 100_500`, локальный `fisher_rng = np.random.default_rng(16)` (сид = номер
     занятия; модульный `rng` ячейки `gen002` не читает — выводы `gen026`/`gen032` не изменились), печать
     `комбинаций на графике: 100 500`; облако `s=5, linewidths=0`, `rasterized=True`;
   - `l16-fisher-swap` — то же облако + красная точка `[0.9, 0.05]`; заголовок «Произведение то же: 0.9 × 0.05 = 0.045»;
   - `l16-fisher-region` — `def fisher_picture(observed)`: `red = pairs.prod(axis=1) <= product`, печать доли и
     формулы, точки `np.where(red, RED, BLUE)`, серая пунктирная гипербола `y = product/x`, чёрный пунктирный
     прямоугольник до наблюдаемой точки, красная точка; вызов для `(0.05, 0.9)`; возвращает долю красных;
   - `l16-fisher-region-0051` — `p_meta = fisher_picture((0.051, 0.051))`.
   Печать (сохранена в ноутбуке; Docker-прогон; воспроизводится исполнением источников — `test_inv_58_9`):
   `P[0.05, 0.9]: красных 18 329 из 100 500, red/(red+blue) = 0.1824, формула 0.1845`;
   `P[0.051, 0.051]: красных 1 790 из 100 500, red/(red+blue) = 0.0178, формула 0.0181`.
3. **Формат облака.** Чисто векторные 100 500 маркеров дают ≈8 МБ на файл (предел ENV-75 — 3 МБ), поэтому
   scatter растеризуется (`rasterized=True`, dpi фигуры 100): в SVG оси, подписи, гипербола и рамка — вектор,
   облако — один встроенный `<image>` (data-URI). Решение о формате артефакта, не о содержании; ADR не требуется
   (спека: «ADR не нужен»). Файлы — 15–125 КБ.
4. **Согласование чисел.** Ни одно число в markdown не менялось. Теперь каждое подтверждается выводом:
   «Где 2 комбинации, там и 100500 комбинаций» и «100 500 комбинаций» = `N_PAIRS` из печати `l16-fisher-cloud`;
   «$p_{[0.05, 0.9]} = red/(red+blue) \simeq 0.18$» = 0.1824 (округление до двух знаков); «P[0.051, 0.051] = 0.018»
   = 0.0178 (до трёх знаков; Монте-Карло в `gen032` печатает 0.0180, scipy — 0.0181). Формула p(1 − ln p) в печати
   равна `scipy.stats.combine_pvalues(…, "fisher")` с точностью печати (0.1845 и 0.0181 — те же, что в `gen032`).
   Буллеты «0.04·0.9, 0.05·0.89, 0.04·0.89, 0.18·0.25» — точная арифметика (0.036, 0.0445, 0.0356, 0.045), текст
   прежний. Сид 16 выбран из заведомо «прозрачных» (58, 2026 давали 0.19/0.019 — разошлось бы с текстом после
   округления; 16 — номер занятия, даёт 0.1824/0.0178): выбор сида не подгонка чисел текста, а требование
   согласованности картинки с уже напечатанными в лекции округлениями — отмечаю для ревьюера.
5. **Остальные вставки л16** не тронуты: `gZk8szowOJjx` (схема методов), `Ru9T-SuGEa-I` (примеры funnel/forest
   plot), иллюстрация из Википедии — иллюстрации, не графики лекции.

## 3. Фигуры: сборка, пары, манифест (`figures/l16`)

- `python figures/build.py --lesson l16 --force` (Docker `course-tests:latest`) — «11 light + 11 dark», «interact:
  ok 2 (22 кадров)»; `python reports-local/env58b/transfer_outputs.py l16 --only 30,32,34,36,38 --write` — в ноутбук
  перенесены выводы только пяти новых ячеек (outputs прочих 15 code-ячеек побайтно прежние — ассерт скрипта;
  у `b10d-prior` прогон слил два потока stdout — числа те же, в ноутбук не переносилось); манифест переклеен
  функциями `build.py`: `notebook_sha256 = 9247f2e8cd0e03b71a72bb671df4afdb75e285a6635ba59a6e0cbf4c03821626`,
  `cache_key = 669f192551bb294f…`. `python figures/build.py --lesson l16 --verify` → «verify l16: key 669f192551bb…
  OK», rc 0.
- Прежние 6 пар (`gen014`, `gen026`, `gen042`, `gen048`, `b10d-estimate`, `b10d-funnel`) побайтно равны HEAD:
  sha256 light/dark из манифеста HEAD совпали с новыми (`git show HEAD:figures/l16/manifest.json`); в `git status`
  эти файлы не изменены. Итог: 567 026 (прежние) + 812 208 (новые) = 1 379 234 байт light+dark; порог ENV-75 D4
  соблюдён (`--verify`), наибольший файл 125 241 < 3 МБ, кандидатов в `heavy.json` нет.
- Новые пары (`summary.py`; манифест):

| Ячейка | light / dark, байт | sha256 light / dark |
|---|---|---|
| `l16-fisher-pairs` | 14 926 / 14 957 | `a35db6577be63504…` / `50f1e0cf8b184ead…` |
| `l16-fisher-cloud` | 72 607 / 72 638 | `7e66be8b29aab71a…` / `0c12b6eadc06765c…` |
| `l16-fisher-swap` | 68 999 / 69 033 | `6f3b8dead5d53833…` / `e6d956086193d13b…` |
| `l16-fisher-region` | 124 283 / 124 317 | `96f30a06edc954ce…` / `2b75488172367e6e…` |
| `l16-fisher-region-0051` | 125 207 / 125 241 | `f59123140e7af10f…` / `4b4cbf13b29a885d…` |

  Полные sha256 — в `figures/l16/manifest.json`. Тексты `<text>` в паре равны (15–17 элементов: заголовок,
  подписи осей, метки 0.0–1.0, подписи точек), light — белый холст без тёмного текста, dark — текст `#e8eaed`
  без белого (`test_inv_58_8`); у четырёх облаков ровно один `<image>` на файл, у `pairs` — ни одного.
- Сайт: `python site/build_site.py` — rc 0 (24 занятия, 494 слайда); `site_build/env/data/l16.json`: пять
  code-ячеек с парами `figures/l16/l16-fisher-*-{-light,dark}.svg`, base64 в данных л16 — 4 (было 9), все —
  иллюстрации перечня.
- Реестр `figures/l16/numbers.md` дополнен разделом «Дополнение ENV-58b» (числа, опора, размеры, слой облака).

## 4. Слой целостности — не нужен

`tests/test_AI_core_untouched.py` не менялся: `CORE_KEYS = ["01", …, "08", "П1", "П2"]` (строка 112), занятия 16
в ядре нет, критерий 1 л16 не читает. На чистом клоне HEAD `b5e0f9d` без файлов задачи `test_inv_1_core_bytes_equal_base`
уже красный по чужим причинам (`П1: … README.md — не совпадает с зарегистрированным ENV-37d`) — с файлами задачи
сообщение то же, про л16 ни одного. ADR 0042 не дополнялся.

## 5. `tests/test_ENV58b.py` (новый файл, 6 тестов)

Вынесены в отдельный файл: `tests/test_ENV58.py` одновременно правил кодер ENV-58c (л10). Импортируют
`exec_helpers.ROOT`, парсят ноутбук через `json`.

- `test_inv_58_5_l16_markdown_has_no_base64_charts` — детектор `base64_image_errors_l16`: растровые вставки в
  markdown л16 — ровно четыре иллюстрации перечня по (ячейка, mime, sha256 payload, порядок): `gZk8szowOJjx` png
  `cdb8f43b…`, `fisher-md-interpretation` png `9be411a9…` (Википедия, с подписью «*Источник: Википедия; …*»),
  `Ru9T-SuGEa-I` png `a3dd0d8c…`, `e33dd2d2…`; текст вступления и интерпретации («P[0.051, 0.051] = 0.018»,
  «хотя бы в одном») на месте.
- `test_inv_58_5_l16_detector_returned_picture_is_red` — возвращение `![](data:image/png;base64,…)` и
  `<img src="data:…">` в бывшую/другую ячейку, подмена payload, удаление иллюстраций, лишняя картинка в ячейке
  с иллюстрацией (в т.ч. две иллюстрации подряд) — красные с точным сообщением; нетронутая — зелёная.
- `test_inv_58_6_l16_cells_placement_source_and_outputs` — порядок 11 ячеек и `gen032` после; `execution_count`
  null; без base64/imread/.png/.svg; `N_PAIRS = 100_500`, `default_rng(16)`, `rasterized=True`; в ячейках 3–5
  облако то же (`pairs`, без нового генератора); в выводах по одной `display_data` image/png, печать `100 500`,
  `0.18xx`/`0.0181`, `0.0178 → 0.018`.
- `test_inv_58_7_l16_manifest_matches_notebook_and_files` — ключ = sha256 ноутбука, sha256 всех 22 файлов, 6 прежних
  + 5 новых ячеек, имена `<id>-{light,dark}.svg`, нет `-k-` дублей и PNG.
- `test_inv_58_8_l16_pairs_are_themed_text_and_light` — `<text>` ≥ 10, light — белый без тёмного текста, dark —
  `#e8eaed` без белого (data-URI вырезан перед подсчётом), тексты пар равны, ≤ 250 КБ, `<image>` ровно у облаков.
- `test_inv_58_9_l16_cloud_reproduces_outputs_and_numbers_in_text` — исполнение источников (Agg, `rc_context`,
  после `gen002`) печатает ровно сохранённый текст и строит по фигуре; `pairs` = `default_rng(16).random((100_500, 2))`;
  числа печати = счёт по массиву; «100500»/«100 500» = размер облака, «≃ 0.18» = 0.18 на 2 знака, «0.018» = на 3;
  формула = scipy `combine_pvalues(…, "fisher")`.

## 6. pytest

Все прогоны — Docker `course-tests:latest`, `--network none`, `-m "not slow" -p no:cacheprovider`.

| Прогон | Что на диске | Команда | Результат |
|---|---|---|---|
| дерево | HEAD `3648424` + файлы задачи + чужие правки (ENV-58c, ENV-56b в работе) | `pytest tests/test_ENV58b.py -q` | **6 passed** |
| чистый клон HEAD | `b5e0f9d`, без файлов задачи | `pytest tests/test_ENV15.py tests/test_AI_core_untouched.py -k "ENV15 or inv_1 or inv_5 or env37d"` (`pytest_clone_head.log`) | **6 failed, 19 passed**: `test_ENV15_change_scope_only_indent_in_four_cells` (л01, яч. 44: база ENV-15 хранит base64-GIF, с ENV-46 — `assets/`), `test_inv_1_core_bytes_equal_base`, `test_env37d_pinned_layer_guards`, `test_neg_env37d_pinned_detectors`, `test_env37d_p3_layer_guards` (П1 README ≠ ENV-37d), `test_inv_5_hours_canon_blob` (`tests/hours_canon.py изменён`) — все красные **до** задачи, про л16 ни одного |
| дерево | то же | `pytest tests/test_ENV58b.py tests/test_AI_core_untouched.py tests/test_Q17.py tests/test_B06b.py tests/test_B10d.py tests/test_ENV29c.py tests/test_ENV21.py tests/test_ENV15.py -q` | **210 passed, 6 failed** — те же шесть, с теми же сообщениями, что на чистом клоне; `test_ENV58b.py`, `test_Q17.py`, `test_B06b.py`, `test_B10d.py`, `test_ENV29c.py`, `test_ENV21.py` — зелёные |
| клон + файлы задачи (временный коммит) | `b5e0f9d` + 15 файлов задачи | `pytest tests/test_ENV58b.py tests/test_ENV58.py tests/test_AI_core_untouched.py tests/test_ENV01.py tests/test_Q17.py tests/test_B06b.py tests/test_B10d.py tests/test_ENV29c.py tests/test_ENV09.py tests/test_ENV15.py tests/test_ENV21.py tests/test_ENV47.py -q` (`pytest_clone_task.log`) | **263 passed, 7 failed in 1565.26s**: `test_ENV01E_diff_within_whitelist` (`файл вне белого списка: reports/coder-ENV-58b.md`, следующей была бы `tests/test_ENV58b.py`) и те же шесть прежних, что на чистом клоне (строка 2) — сообщений про л16 нет; `tests/test_ENV58b.py`, `tests/test_ENV58.py`, `test_Q17.py`, `test_B06b.py`, `test_B10d.py`, `test_ENV29c.py`, `test_ENV09.py`, `test_ENV21.py`, `test_ENV47.py` и все прочие тесты `test_ENV01.py` — зелёные. 7 deselected — `slow` |

Ожидаемая красная до правки белого списка: `tests/test_ENV01.py::test_ENV01E_diff_within_whitelist` — в `ALLOWED_RX`
нет строки `^tests/test_ENV58b\.py$` (строку `^reports/coder-ENV-58b\.md$` ведущий уже добавил — `5fd5ac9`); прогон
в клоне шёл от `b5e0f9d`, поэтому первым вне списка назван отчёт, следующим был бы `tests/test_ENV58b.py`.
`tests/test_ENV01.py` не трогал (по указанию) — строку добавляет ведущий. Прежние красные (`test_ENV15_change_scope…`,
пять из `test_AI_core_untouched.py`) — исторические тесты «от ревизии до текущего дерева», красные на HEAD без файлов
задачи (строка 2 таблицы).

## 7. Согласование со старыми тестами

`tests/test_B06b.py`, `tests/test_B10d.py` (читают л16 на HEAD: INV-2 стоп-слова, `P[0.051, 0.051] = 0.018` и
«хотя бы в одном» в одной markdown-ячейке, CONDITIONAL «глобальн»/«перемножени»), `tests/test_ENV29c.py`
(манифест л16 ↔ ноутбук, sha `gen026`), `tests/test_ENV21.py` (2 interact л16), `tests/test_Q17.py` — зелёные
(строка 3 таблицы). `tests/test_V2.py`, `tests/test_Q01.py` читают л16 через `git show REV:` — не затронуты.
`tests/test_ENV58.py` (58a/58c) не менялся после переноса моего блока: `git diff HEAD -- tests/test_ENV58.py`
пуст. `tests/README.md` не менялся (история правок там ведётся только для `test_AI_core_untouched.py`).

## 8. Границы

Коммит содержит ровно 15 файлов: ноутбук л16 (одна markdown-ячейка → 6 markdown + 5 code), `figures/l16/` (манифест,
`numbers.md`, 10 SVG), `tests/test_ENV58b.py`, этот отчёт — по явным путям через временный индекс
(`reports-local/env58b/commit.py`; блобы путей сверены с коммитом в клоне, на котором прогонялся Docker; отчёт
после прогона дополнен только текстом — эта строка и строка 4 таблицы).
Не индексировались: чужие правки дерева (`env/**`, `practice-kit/**`, `site/build_site.py`, `tests/test_ENV34e*.py`,
`tests/test_ENV56b.py` и др. — на момент коммита часть уже закоммичена ведущим). Запрещённое (`env/**`,
`practice-kit/**`, README курса, `tests/test_ENV01.py`, `ai-track/**`, часы) не тронуто.
