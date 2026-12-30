> **Отменено ADR 0061** (P1-06: презентационный слой удалён).

# VIS-27 — Сервисные выводы: убрать tqdm/прогресс-бары итераторов (и пр. шум) из ноутбуков/сервиса

**Задача:** `IMPROVEMENT-BACKLOG.md` → VIS-27 (todo, M).
**База:** ветка `autonomous-merged`, HEAD `7cf69d9` (VIS-25/VIS-28 закрыты).
**Роль:** архитектор. **Дата:** 2026-12-22.

Заказчик (2026-12-22): «можешь ещё повычищать лишние части с сервиса (например в лекции 2 много output
из-под итераторов (Симуляции t-теста) - такого не должно быть вообще нигде».

Смысл задачи: в **сервисе** (чтение/слайды, а значит и в сохранённых outputs ноутбуков, из которых он
собирается) не должно оставаться служебного шума от прогресс-баров итераторов и авто-repr интерактивных
объектов. Содержательные выводы — итоговые сводки, таблицы, рисунки, виджеты — обязаны остаться
дословно. Код ячеек, смысл, тексты, фигуры и слайды не меняются.

---

## 1. Аудит (факты; проверено на `7cf69d9`)

### 1.1. Что именно за шум и где он есть

Полный скан 24 ноутбуков (`1. Дизайн и анализ экспериментов/*/lecture.ipynb` и `practice.ipynb`,
**1793 ячейки**) по всем `outputs` даёт **1195 лишних output-элементов ровно в 10 ячейках двух лекций**:

| Лекция | index | id (metadata.id) | outputs было → станет | что удаляется | сколько |
|---|---:|---|---:|---|---|
| l02 | 82 | `iGIwYXzdEJtL` | 91 → 6 | 85 `stream/stderr`: 77 чанков tqdm (`Симуляции t-теста: …%\|…\| …/2000 [..it/s]`), 4 строки затирания (`\r` + пробелы) и 4 `\r` | 77 прогресс-чанков + 8 пустых; 5789 символов |
| l02 | 93 | `JNAjYPDtFpqr` | 3 → 2 | 1 `stream/stderr`: `UserWarning: Tight layout not applied…` + строка `plt.tight_layout()` (188 символов) | 1 warning |
| l02 | 102 | `wSztvHafQ2z0` | 403 → 6 | 397 `stream/stderr`: 389 чанков tqdm (`Симуляции U-теста: …/5000`), 4 затирания + 4 `\r` | 389 + 8; 28232 символа |
| l02 | 111 | `Cqjv9hNrZXpa` | 623 → 6 | 617 `stream/stderr`: 609 чанков tqdm (`Симуляции бутстрепа: …/500` и `…/300`), 4 затирания + 4 `\r` | 609 + 8; 43314 символов |
| l02 | 121 | `ccHNAKI-eeR2` | 90 → 2 | 88 `stream/stderr`: 86 чанков tqdm (`A/A и A/B симуляции: …/5000`), 1 затирание + 1 `\r` | 86 + 2; 6408 символов |
| l10 | 61 | `code-heatmap` | 4 → 2 | 2 `stream/stderr`: `71it [06:57,  5.88s/it]\n` и `\n` | 24 + 1 символ |
| l10 | 64 | `code-powerloss-heatmap` | 4 → 2 | 2 `stream/stderr`: `71it [05:50,  4.93s/it]\n` и `\n` | 24 + 1 символ |
| l10 | 20 | `Av2rA3xrM_tL` | 2 → 1 | 1 `execute_result/text/plain`: `<function __main__.plot_cp_heatmap(theta=np.float64(2.4864748605243863), gamma=0.15)>` | 1 repr |
| l10 | 30 | `8b4ToC1BUr4u` | 2 → 1 | 1 `execute_result/text/plain`: `<function __main__.plot_ppos(z_t=0.4, t=0.5, theta0=0.0, tau=0.8)>` | 1 repr |
| l10 | 56 | `code-035` | 2 → 1 | 1 `execute_result/text/plain`: `<function __main__.plot_comparison(K=5, fam_alpha='obf', fam_beta='obf', gamma=0.15)>` | 1 repr |

Итого удаляется **1195 output-элементов**: 1161 чанк tqdm + 26 CR-затираний/`\r` (l02) + 2 пустых
`\n` (l10) + 2 финальные строки темпа tqdm (l10) + 1 warning (l02) + 3 авто-repr функции (l10).
Суммарно stream-текста удаляется 83 931 символ в l02 и 50 символов в l10.

**Проверено: содержательного текста в удаляемых stderr-потоках l02–[82,102,111,121] нет** — каждый
непустой сегмент там либо строка прогресса tqdm, либо пробельное затирание. В l10–[61,64] в stderr только
строка темпа и перевод строки.

### 1.2. Что сохраняется дословно (нельзя терять)

Удаляются только перечисленные выше элементы; все остальные outputs этих ячеек и всех прочих ячеек
остаются **побайтно/JSON-равны базе** (см. VIS-198). В частности, в целевых ячейках сохраняются:

- l02 [82] `iGIwYXzdEJtL`: 4 `stream/stdout` (заголовок «Сценарий для независимого t-теста\n»; сводка
  «Независимый t-тест | n=10,000 | δ=5.0 | σ=100.0 | α=0.05 … эмпирическое α = 0.052 … мощность = 0.941»;
  заголовок «\nСценарий для парного t-теста\n»; сводка «Парный t-тест | n=3,000 … эмпирическое α = 0.051 …
  мощность = 0.780») + 2 `display_data` PNG (`<Figure size 1600x600 with 2 Axes>`).
- l02 [102] `wSztvHafQ2z0`: 4 stdout (заголовки и сводки Манна–Уитни: normal α = 0.050, мощность = 0.830;
  exponential α = 0.050, мощность = 0.800) + 2 PNG (1600×600).
- l02 [111] `Cqjv9hNrZXpa`: 4 stdout (нормальное: α = 0.060, мощность = 0.854; экспоненциальное: α = 0.037,
  мощность = 0.670) + 2 PNG (2000×600).
- l02 [121] `ccHNAKI-eeR2`: 1 stdout — «\nСводка по ошибкам:\nОшибка I рода: 0.0454 (CI: 0.0396, 0.0512)…
  Мощность: 0.7918 (CI: 0.7805, 0.8031)… α = 0.045… мощность = 0.792…» + 1 PNG (1600×600).
- l02 [93] `JNAjYPDtFpqr`: stdout «Накопленные доли p-value (χ²): α = 0.05; эмпирическое α = 0.050 …
  мощность = 0.997 …» + PNG.
- l10 [61] `code-heatmap`: stdout «экономия на диагонали: от 2.3% до 5.0% от N_max\n» + `display_data`
  plotly (`application/vnd.plotly.v1+json`).
- l10 [64] `code-powerloss-heatmap`: stdout «падение мощности на диагонали у θ_MDE: 1.1 п.п.; максимум по
  карте: 24.5 п.п.\n» + plotly.
- l10 [20]/[30]/[56]: `display_data` с `application/vnd.jupyter.widget-view+json` (сами интерактивные
  виджеты) — остаётся; удаляется только `execute_result` с авто-repr функции.

Эти stdout-сводки — источник чисел для VIS-25/VIS-188 (`NEED_OUT`: `ccHNAKI-eeR2` — 0.045/0.05/0.792;
`wSztvHafQ2z0` — 0.050/0.830) и VIS-09c/VIS-31 (`115520` и др.). Удаление tqdm-потоков их не затрагивает.

### 1.3. `tqdm` в source: 27 ячеек, бары в outputs — только в 6

`tqdm` в `source` встречается в **27 ячейках** (не 12+5+4+3+3? да, ровно так):

- l01 (12): 3 `ipDNxaFQGN93` — `from tqdm import tqdm`; 26 `wHjXeyXSxMak`, 34 `LoAFEHjJsW_K`,
  52 `d2IvLSrQkmOM`, 54 (без id), 60 `JTHQL7SAxONi`, 64 `rWVQEMQKDMKY`, 68 `1sHUYctqGG6B`,
  72 `weAzxvhS7ymZ`, 74 (без id), 78 `M39Ha70c7zkY`, 83 (без id).
- l02 (5): 1 `from tqdm import tqdm`; 82, 102, 111, 121 (у всех `leave=False`).
- l04 (4): 2 `from tqdm import tqdm`; 11 `fY53dN_K1Mh5`, 47 `rZmmydg8YCo3`, 56 `QB2JO3zq57B1`.
- l05 (3): 2 `from tqdm import tqdm`; 37 `c4411ef6d009`, 74 `9aaf00dc248c`.
- l10 (3): 6 `code-002-plot` — `from tqdm import tqdm`; 61 `code-heatmap`, 64 `code-powerloss-heatmap`.

**Почему у части ячеек баров в outputs нет:** у l01 (все 9 цикловых), l04 (11, 47, 56), l05 (37, 74)
сохранены только stdout-сводки и фигуры (у l04[56] outputs пусты), стderr-потоков tqdm в снимке нет вовсе
(не `disable=True` — в коде обычный `tqdm(...)`, см. извлечённые строки source). Значит, снимок сохранён
после прогона без записи прогресса/после чистки прошлых задач; повторный `Run All` локально снова покажет
бары в stderr. Импорт-ячейки (l01[3], l02[1], l04[2], l05[2], l10[6]) outputs не имеют. В l10[61,64] в
сохранённом stderr осталась только финальная строка темпа `71it [...s/it]`; в l02[82,102,111,121] —
полные чанки tqdm с префиксом `desc`.

### 1.4. Путь в сервис: почему бары видны в чтении и не видны на слайдах

`env/build.py::clean_outputs` → `_clean_streams` режет `stream.text` по `[\r\n]` и удаляет сегменты,
совпадающие с `PROGRESS_LINE`:

```python
r"^\s*(?:\d+%\|[^|\r\n]*\|\s*\d+/\d+\s*\[[^\]\r\n]*\][^\r\n]*"
r"|\d+it\s+\[[^\]\r\n]*\]|\d+/\d+\s+\[[^\]\r\n]*\])\s*$"
```

- **l02:** строки tqdm начинаются с `desc` (`Симуляции t-теста: …%|`), поэтому якорь `^\s*\d+%\|` не
  срабатывает. В `site_build/env/data/l02.json` сейчас лежат **1161 tqdm-чанк** в 4 ячейках:
  [82] — 77 (ячейка 83 вывода), [102] — 389 (395), [111] — 609 (615), [121] — 86 (88). Пробельные
  затирания отбрасываются правилом ENV-57c (`if not cleaned.strip(): continue`), но сами бары остаются.
- **l10:** строки `71it [06:57,  5.88s/it]` совпадают с `PROGRESS_LINE` и удаляются при сборке, пустой
  `\n` отбрасывается ENV-57c. Поэтому в чтении l10 шума нет (`site_build/env/data/l10.json` — 0 tqdm-строк),
  но в **самом ноутбуке** они есть. После очистки outputs чтение l10 не изменится.
- **l02[93]:** `UserWarning: Tight layout not applied` (matplotlib, `/tmp/ipykernel_…`) не входит в
  `NOISE_LINE` (ENV-33: закрытый список только g++ PyTensor, Future/DeprecationWarning перечисленных
  библиотек и Agg) → виден в чтении (3 вывода ячейки).
- **l10[20,30,56]:** `interact(...)` возвращает функцию, и Jupyter сохраняет её авто-repr как
  `execute_result/text/plain` (`<function __main__.plot_…>`). Сборка `execute_result` не фильтрует, и в
  чтении он рисуется как `pre.output`; на слайдах `env/js/deck.js::staticOutputs` (VIS-09f) отбрасывает
  `execute_result` только с `text/plain` — поэтому на слайдах его нет, а в чтении l10 он виден.

**Слайды:** `env/js/deck.js::staticOutputs` (VIS-09f) не пускает на слайд **никакой** `stream` и
`execute_result` только с `text/plain`; следовательно, ни tqdm-бары, ни warning l02[93], ни
`<function …>` в колоду не попадали и не попадают. После правки outputs колода не меняется (508 слайдов,
l02 28, l10 25).

### 1.5. Что НЕ считаем шумом VIS-27 (остаётся как есть)

- **Содержательные stdout-сводки, таблицы, PNG/SVG/plotly, widget-view** — все сохраняются.
- **Служебные строки PyMC** l13 (`Initializing NUTS…`, `Sequential sampling…`, `NUTS: […]`, `Sampling: …`,
  `Sampling N chains… took … seconds`, `We recommend running…`) — заказчик просил сохранить ход
  байесовского расчёта (ENV-33); не трогаем.
- **Предупреждения среды в l13[2]** (`g++ not detected`, `FutureWarning preliz`) — уже отфильтрованы при
  сборке `NOISE_LINE` (ENV-33), в чтении их нет; в сыром ноутбуке остаются, в VIS-27 не входят (чистка
  сырого l13 потянула бы sha/манифест l13 без пользы для сервиса).
- **Pandas4Warning в П4[79]** (`/tmp/ipykernel_7/…: Pandas4Warning: DatetimeIndex.dayofweek is deprecated…`)
  виден в чтении, но outputs П4 жёстко заморожены INV-13 / критерием 4 `test_AI_core_untouched` (слой
  ENV-09e хранит outputs поимённо). **Не трогаем**; фиксируем как известный остаток и кандидата в
  отдельную задачу (с новым слоем). В VIS-197 он не входит в детектор.
- Длинные, но осмысленные `stream` (например, таблицы 06[14] на 11 потоков; сводки 05, 08, 12, 13, П1–П7)
  — содержательная сводка, не шум.
- Прочих `<tqdm…>`, `<generator object…>`, `IterableDataset`, `ProgressBar`, `object at 0x…`, `STAGE:` в
  outputs нет (скан 24 ноутбуков). `<function __main__.plot_…>` — ровно 3 в l10 (см. выше). Единственный
  warning такого класса в сервисе — l02[93] (см. выше).

### 1.6. Детектор на базе

Единый детектор VIS-197 на базе `7cf69d9` находит **1195 нарушений ровно в 10 перечисленных ячейках**:
- прогресс-бар/темп: 1161+2 = 1163 элементов;
- `\r` в stream: 26+... (входит в те же 1161? отдельно 26 затираний l02 + 2 l10 пустых = 28);
- пробельный stream: 28 (26 l02 + 2 l10);
- warning `Tight layout not applied`: 1;
- `<function __main__.`: 3.
(Сумма без двойного счёта: 1163 прогресс/темп + 26 l02 затираний + 2 l10 пустых + 1 warning + 3 repr = 1195.)
Именно эти 10 ячеек должны стать чистыми.

---

## 2. Решение (T.1)

### Выбран вариант A — вычистить outputs в самих ноутбуках (только удаление перечисленных output-элементов)

**Почему A, а не B и не C:**

- **A** удовлетворяет требованию заказчика «такого не должно быть вообще нигде»: бары исчезают и из
  ноутбука (Jupyter/Colab), и из чтения (сборка получает чистые данные), и остаются скрытыми на слайдах.
  Код, смысл, тексты, метки, фигуры не меняются — меняются только `outputs` двух ноутбуков.
- **B (править код: `tqdm(..., disable=True/leave=False)`)** не нужен и вреден: (1) существующие outputs
  всё равно пришлось бы чистить; (2) source l02 входит в слой VIS-25/ENV-43/VIS-22 с пинами sha256
  (`PINNED_EDITS_*`, `test_AI_core_untouched`), правка source потянула бы пересчёт десятков пинов и
  слоёв; l01/l04/l05/l10 — правку кода ради UX интерактивного ноутбука; (3) `tqdm` в ноутбуках — это
  осознанный индикатор длинных циклов для студента, а не часть публикуемого контента; (4) `source`-слой
  ядра 03/07/12/15/П1–П2 трогать нельзя. `disable=True` оставил бы бар у тех, кто захочет видеть прогресс
  при собственном запуске, и не убрал бы уже сохранённые outputs.
- **C (фильтр в `env/build.py`/`render.js`)** — не как единственное решение: заказчик хочет чистые
  ноутбуки/сервис, а не маскировку; к тому же правка замороженных `env/**` (VIS-16/VIS-19/VIS-22/
  VIS-09f) и `render.js` (VIS-28) тянет большой каскад тестов и рисков, не давая убрать бары из самого
  ноутбука. **C в VIS-27 не входит.** Отдельным наблюдением фиксируем: `PROGRESS_LINE` в
  `env/build.py` и зеркало в `env/js/render.js` не распознают tqdm-строки с префиксом `desc` — это
  причина протечки l02 в чтение; если заказчик захочет защиту от будущих `Run All`, это отдельная задача
  на `env/**` (расширить шаблон на `^.*?\d+%\|…`/`^.*?\d+(?:\.\d+)?it/s…` + тесты ENV-06/33). В VIS-27
  защиту даёт тест VIS-197 по сырым ноутбукам (поймает повторное попадание баров в outputs).

**Первопричина и её остаток:** бары попали в outputs потому, что l02/l10 были сохранены после прогона с
обычным `tqdm` (stderr пишется в outputs); у l10 сборка их уже скрывала, у l02 — нет из-за префикса `desc`.
После A сохранённые outputs чистые у всех 24; **при локальном `Run All` студент снова увидит бары tqdm в
своём Jupyter** (это не публикуемый сервис), и если такой ноутбук сохранить и закоммитить, VIS-197 станет
красным. Это осознанный выбор в пользу неприкосновенности source.

### Точный алгоритм правки (outputs-only)

Для двух ноутбуков — `02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb` и
`10. Futility-анализ/lecture.ipynb`:

1. Прочитать JSON (`json.loads(path.read_text(encoding='utf-8'))`), **не менять** `source`, `metadata`,
   `id`, `cell_type`, `execution_count`, порядок ячеек, `nbformat*`, число ячеек.
2. В перечисленных 10 ячейках удалить ровно перечисленные output-элементы (по точному совпадению типа и
   текста/`data`), сохранив порядок оставшихся:
   - l02[82,102,111,121] — удалить **все** `stream` с `name == "stderr"` (они все — tqdm-чанки,
     затирания/`\r`); сохранить все `stdout`-потоки и `display_data` как есть.
   - l02[93] — удалить `stream/stderr` с `UserWarning: Tight layout not applied`; сохранить `stdout` и PNG.
   - l10[61,64] — удалить оба `stream/stderr` (`71it [...s/it]\n` и `\n`); сохранить `stdout` и plotly.
   - l10[20,30,56] — удалить `execute_result` с `data == {"text/plain": "<function __main__.plot_…>"}`;
     сохранить `display_data` widget-view.
3. **Сериализация обязана сохранить исходный стиль файла**, иначе весь ноутбук переформатируется
   (JSON тот же, но дифф на мегабайты и шум в git):
   - l02: `json.dumps(nb, ensure_ascii=False, indent=1)` с LF→CRLF и завершающим `\r\n` (проверено:
     такой дамп байт-в-байт равен текущему файлу до правки; `indent=1`, `separators` по умолчанию);
   - l10: `json.dumps(nb, ensure_ascii=False, indent=1) + "\n"` (LF; байт-в-байт равен текущему).
   После записи проверить: JSON-объекты всех ячеек, кроме 10 целевых, равны базе; в 10 целевых
   `source/metadata/id/cell_type/execution_count` равны базе; `outputs` — подпоследовательность базовых
   (удаление без переписывания).
4. Ноутбуки не перевыполнять (никакого `nbclient`/Docker/Run All): картинки, PNG, plotly, виджеты уже
   сохранены в outputs и не меняются; `execution_count` не трогать.
5. Никакие другие ноутбуки/файлы данных/фигуры не менять.

---

## 3. Каскад

### 3.1. Манифесты фигур (пересчёт sha/cache_key, без перевыгонки)

Меняются только два файла, и в каждом — только два поля:

- `figures/l02/manifest.json`:
  - `notebook_sha256`: `6a819fe0e86ea10e3d32661f325a898a406c7fed63a293ab9186000ee254a307` → sha256 нового
    файла l02 после очистки outputs (вычисляет кодер и не хардкодит догадку: `hashlib.sha256(bytes).hexdigest()`);
  - `cache_key`: `10b6cf355f1a3d6d9f29fd14493c9420425848994d59421da3177007449f7134` → `_cache_key(new_nb_sha,
    requirements_sha256, tool_sha256, docker_image_id)` из `figures/build.py`; остальные поля
    (`requirements_sha256 = cc94c7c2…c008`, `tool_sha256 = 732dc7b6…1458`,
    `docker_image_id = sha256:b42878a2…e905`) не меняются. Ключ считается по уже записанному `docker_image_id`
    из манифеста — **Docker не нужен**.
- `figures/l10/manifest.json`:
  - `notebook_sha256`: `b58e843e8812587ddb3475c8f63464aaec4fed5b0e37876acb5fdad1b7f690cf` → sha256 нового l10;
  - `cache_key`: `3439c4696a0f2d54f8fb6fa225c8583051096a875c057148ad514022d144a598` → `_cache_key(...)`.
- Поля `figures`, `interact`, `requirements_sha256`, `tool_sha256`, `docker_image_id`, `lesson`, `slug`
  в обоих манифестах — **байт-в-байт как были**; `figures`/`interact` не пересобирать.
- **Не перевыгонять** фигуры/SVG/кадры (`figures/**` кроме двух `manifest.json` — байт-равны базе;
  `python figures/build.py --verify` не запускать без нужды; для контроля достаточно нативных проверок
  `_manifest_ok`/`_verify_lesson` без docker и `_cache_key`).
- `reports/viz-figures.json` — **не меняется**: `fingerprint_of` считается по sha рисунков/кадров из
  24 манифестов, а они не тронуты; `reports/viz-figures.json` и
  `tests/fixtures/viz-figures-baseline.json` остаются байт-равны базе. Проверить:
  `viz.fingerprint_of(load_manifests()) == report['fingerprint']`, totals 203/197/6/35/400/25/1256/23
  прежние.
- `figures/l10/run-outputs.json` — ignored-артефакт прогона (есть в рабочем дереве): **не трогать и не
  перегенерировать**; для `test_ENV50` см. 3.3.

### 3.2. Чтение и слайды

- Сборка сайта в изолированный каталог (`SITE_BUILD_DIR=site_out/vis27-build`, `site_build/` не трогать):
  страниц/слайдов чтения **512**, колода **508** (l02: 30 чтение / 28 колода; l10: 25/25), число ячеек
  l02 149, l10 72, меток l02 64 — без изменений. `deck`/слайды не зависят от outputs; проверяется фактом.
- В `l02.json` outputs целевых ячеек после пересборки: [82] 83→**6**, [93] 3→**2**, [102] 395→**6**,
  [111] 615→**6**, [121] 88→**2** (уходит 1162 вывода чтения: 1161 tqdm-чанк + warning).
- В `l10.json`: [20]/[30]/[56] 2→**1** (уходит 3 `<function …>`); [61]/[64] остаются 2 (tqdm там уже
  отфильтрован сборкой). Содержимое l10-чтения после сборки из очищенных ноутбуков = текущему (кроме
  исчезнувших `<function …>` в [20,30,56]).
- Слайды были и остаются без stream/`execute_result`-только-`text/plain`; DOM/вёрстка слайдов не
  меняются.

### 3.3. Тесты: что обязательно ре-бейзлайнить (факт, без ослабления)

1. **`tests/test_VIS09f.py`**
   - `VIS09F_NB_SHA['02']` → новый sha256 l02 (комментарий: VIS-27 — outputs-clearing, source не тронут).
   - `_vis130_data_problems`: `er_any_tp_slides` 77 → **75**, `er_only_tp` 5 → **2**,
     `expected_only = {('l02', 14, 57), ('l10', 2, 7)}` (уходят `('l10', 8, 20)`, `('l10', 11, 30)`,
     `('l10', 17, 56)` — их единственный `execute_result` был авто-repr функции). `stream_slides` остаётся
     **185**, `stream_l02 = [14,17,18,19,20,21,22,24]`, `stream_l16 = [7,13,15]`, HTML-счётчики 114/73,
     `cell37 2GdBVwDU2DAP` — без изменений. Докстринги/комментарии с 77/5/184 обновить по факту.
   - Остальные проверки (`VIS-130` JS, `VIS-146` manifest diff, browser, layer) используют `VIS09F_NB_SHA`
     и текущие данные — проходят; `test_inv_vis134_boundary_task_diff_and_frozen_corpus` уже красный на
     HEAD (VIS-28 изменил `env/js/render.js`) — вне лёгкого контура (см. 3.4).
2. **`tests/test_VIS17.py`**
   - `_notebook_diff_problems`: для key `'10'` сейчас разрешены только изменения `source` по
     `VIS17_CELL_SHA`. Добавить узкое исключение VIS-27: ячейки `Av2rA3xrM_tL`, `8b4ToC1BUr4u`,
     `code-035`, `code-heatmap`, `code-powerloss-heatmap` могут иметь `diff == {'outputs'}` при
     **неизменном `source`** (равен базовому/`VIS17_CELL_SHA` не входит); любые другие ключи/ячейки —
     красные. `VIS17_CELL_SHA` (`l10-recursion-steps` и др.) и `want_n`/`n_changed` не ломать.
   - `test_vis153_manifests_fresh_and_shas` уже допускает смену `notebook_sha256`/`cache_key` l10 (l10 в
     `VIS17_CHANGED`; `_manifest_fresh_problems` динамический) — пройдёт после обновления манифеста.
3. **`tests/test_ENV06.py`**
   - `test_ENV19_two_streams_removed`: после очистки в корпусе нет «сырых» tqdm-строк → ожидания
     `removed["tqdm"] == []` (было 2 в l10), `removed["empty"] == []` (было 2 там же). Оставить
     `removed["warnings"] == 2` (l13 `import pymc as pm`), `removed["meaningful"] == []`,
     `removed["mixed"] == []`, `hidden == 0`. Синтетический `test_ENV19_clean_outputs_synthetic` (фильтр
     tqdm) не трогать.
4. **`tests/test_ENV57c.py`**
   - `test_env177_no_empty_outputs_in_data`: `scan.legacy_empty` теперь `== []` (l02-затирания и l10-`\n`
     вычищены из ноутбуков); `scan.empty_in_data == []` и `scan.mismatches == []` сохранить. Старую
     «предпосылку предмета» на корпусе снять/заменить фактом (ноутбуки чистые), а детектор пустых выводов
     проверить на синтетике (`test_env177_build_drops_empty_outputs` уже есть) — не удалять проверки и не
     ослаблять `_legacy_clean`/`empty_outputs`. **На HEAD этот тест уже красный** из-за l02: пробельные
     потоки есть, а `PROGRESS_LINE` их бары с префиксом не ловит (см. 1.4); после VIS-27 он станет
     зелёным после обновления ожиданий.
   - `test_env177_detector_is_red`: переписать без опоры на `corpus_scan.legacy_empty` (сейчас требует
     непустой корпусный предмет) — сажать `stream '\n'`/пустые выводы в копию синтетических outputs и
     проверять, что `empty_outputs` находит ровно их; корпусная часть — `legacy_empty == []`.
5. **`tests/test_ENV17.py`**
   - `test_env_80_detector_rule_mutant_is_caught`: удалить два параметра
     `("log", "10", ("code-heatmap", "57"))` и `("log", "10", ("code-powerloss-heatmap", "50"))` — их
     логов больше нет. Остальные 9 кейсов (l13 `log`: 49, 24, 4; `widget`: l12 cell-009/cell-015,
     l13 gen015, l10 code-035 «50»; `filter`: l13 gen100 49, l12 cell-009) сохранить; исторический тест
     `parent_commit_is_red` читает git-родителя и остаётся. `ENV81`/`NONRESULT_EXCEPTIONS` не трогать.
6. **`tests/test_ENV50.py`**
   - `compare_run_to_notebook.rich()`: не сравнивать `execute_result` с единственным `text/plain`,
     совпадающим с `^<function __main__\.` (авто-repr `interact`, 3 ячейки l10) — ни в `stored`, ни в
     свежем артефакте; stdout, plotly-массивы, HTML/иные text/plain сравниваются как прежде. Иначе при
     наличии ignored `figures/l10/run-outputs.json` (он есть в рабочем дереве) тест
     `test_env151_l10_run_outputs_match_stored_notebook` упадёт: stored без repr, fresh с repr. Перевыгонка
     не нужна и запрещена.
7. **`tests/README.md`** — добавить раздел `tests/test_VIS27.py` (VIS-197/198/202, детекторы, логи) и
   историю правок VIS-27 (факты, ре-бейзлайны).
8. **Реестр/счётчики — форман (не кодер):**
   - `tests/allowlist_registry.py`: блок
     ```
     ('VIS-27', (
         '^specs/VIS-27\\.md$',
         '^tests/test_VIS27\\.py$',
         '^reports/(coder|tester|reviewer)-VIS-27\\.md$',
         '^reports/cycles/VIS-27-.*\\.json$',
     )),
     ```
     перед `('VIS-18', …)` (порядок: … VIS-25 → VIS-28 → VIS-27 → VIS-18; либо как решит форман, но
     VIS-18 остаётся последним); `FROZEN` — без VIS-27; те же 4 строки в `tests/test_ENV01.py::ALLOWED_RX`;
     итог **470 → 474**.
   - `tests/test_VIS18.py` (VIS-155.1 и докстринг): 470 → **474**, список блоков + VIS-27.
   - **Долг HEAD, не вина VIS-27:** `test_VIS22::test_vis182_cascade_boundaries_adr` и
     `test_VIS25::test_vis192_boundaries_registry_adr` уже красные на `7cf69d9` (`total == 466` при 470
     после VIS-28). Если форман хочет полный зелёный, обновить их счётчики до 474 и фактические списки
     (в test_VIS25 `_changed(['1. Дизайн…'])` после VIS-27 даст `{l02, l10}`; в test_VIS22 добавить
     допуск outputs-only для l02 по аналогии с VIS-27). В лёгкий контур VIS-27 не входят.
   - Исторические boundary-стражи, завязанные на `git diff` от своей базы (`tests/test_VIS28.py::test_vis200_scope_diff_and_frozen_bytes`,
     `tests/test_VIS09f.py::test_inv_vis134_boundary_task_diff_and_frozen_corpus` — уже красный из-за
     VIS-28), после коммита VIS-27 покраснеют/останутся красными по построению; в лёгкий контур не входят,
     ослаблять их без решения формана нельзя (отдельная долговая заметка).

---

## 4. Границы

### Разрешено менять (ровно эти пути)

- `1. Дизайн и анализ экспериментов/02. Введение в тестирование гипотез и дизайн AB/lecture.ipynb` —
  только `outputs` 5 ячеек: индексы 82, 93, 102, 111, 121 (`iGIwYXzdEJtL`, `JNAjYPDtFpqr`,
  `wSztvHafQ2z0`, `Cqjv9hNrZXpa`, `ccHNAKI-eeR2`).
- `1. Дизайн и анализ экспериментов/10. Futility-анализ/lecture.ipynb` — только `outputs` 5 ячеек:
  индексы 20, 30, 56, 61, 64 (`Av2rA3xrM_tL`, `8b4ToC1BUr4u`, `code-035`, `code-heatmap`,
  `code-powerloss-heatmap`).
- `figures/l02/manifest.json`, `figures/l10/manifest.json` — только `notebook_sha256` и `cache_key`.
- `tests/test_VIS27.py` — новый; `tests/test_VIS09f.py`, `tests/test_VIS17.py`, `tests/test_ENV06.py`,
  `tests/test_ENV17.py`, `tests/test_ENV57c.py`, `tests/test_ENV50.py` — только пункты 3.3 (факты/узкие
  исключения/удаление мёртвых l10-кейсов, без удаления других проверок/детекторов).
- `tests/README.md` — раздел VIS-27 и история.
- `reports/coder-VIS-27.md`, `reports/tester-VIS-27.md`, `reports/reviewer-VIS-27.md`,
  `reports/cycles/VIS-27-*.json`; `specs/VIS-27.md`.
- `site_out/vis27-build/`, `site_out/vis27-shots/` — ignored, в коммит не идут.
- Реестр/`test_ENV01`/`test_VIS18` — **форман** (п. 3.3.8), не кодер.

### Запрещено

- `source`, `metadata`, `id`, `cell_type`, `execution_count` любых ячеек; любые другие ноутбуки и
  практики (все 22 остальных ноутбука — байт-равны `7cf69d9`); ядро 03/07/12/15 и П1–П2 — не трогать.
- `figures/**` кроме двух `manifest.json` (SVG/PNG/кадры/`numbers.md`/`run-outputs.json`), перевыгонка,
  `figures/runner.py`, `figures/build.py`, `course_viz`, `TOOL_FILES`, `design/**`, `site/**`, `env/**`,
  `docs/decisions/**`, `docs/PROGRESS.md`, `IMPROVEMENT-BACKLOG.md`, ADR, `research/`,
  `docs/design/voice-defense*`.
- Docker, полный набор тестов, `Run All`/перевыполнение ноутбуков, установка пакетов, `git worktree/
  prune/gc/stash/checkout/reset`, перезапись `site_build/` (до закрытия; сборка — только в
  `SITE_BUILD_DIR=site_out/vis27-build`).
- Перед запусками проверять отсутствие висящего `python -m http.server 8010`
  (`Get-CimInstance Win32_Process`); порт 8765 не трогать.

---

## 5. Инварианты

### VIS-197 — сервисного шума нет ни в одном ноутбуке (и в чтении), смысл сохранён, детектор красный

Машинный детектор (закрытый список, один и тот же в тесте и в отчёте):
- в любом `stream.text` (строка или список) и в любом `data["text/plain"]`:
  - прогресс-бар/темп: `\d+(?:\.\d+)?%\|[^\r\n]*\|\s*\d+/\d+\s*\[`, `\b\d+(?:\.\d+)?(?:it/s|s/it)\b`,
    `\b\d+it\s*\[`;
  - любой символ `\r` в `stream.text`;
  - сервисные repr: `<tqdm`, `ProgressBar`, `<generator object`, `IterableDataset`, `object at 0x…`,
    `execute_result`/`display_data` с `text/plain`, начинающимся `<function __main__.`;
  - технический warning: `UserWarning: Tight layout not applied`;
- любой whitespace-only `stream`-вывод (`text.strip() == ""`).
**Проверки:**
1. По всем 24 ноутбукам (все типы output) детектор даёт **0** нарушений; отдельно 0 вхождений
   `Симуляции t-теста`, `Симуляции U-теста`, `Симуляции бутстрепа`, `A/A и A/B симуляции` в outputs.
2. В собранных данных чтения (`env.build.build_lesson_data` или built_site) для l02/l10 outputs целевых
   ячеек лишены того же шума; у l02 целевых ячеек [82,102,111,121] осталось ровно 6/6/6/2 outputs (4
   stdout + 2 display; 1 stdout + 1 display), [93] — 2; у l10 [20,30,56] — по 1 (widget display_data),
   [61,64] — по 2 (stdout + plotly). Summary-тексты и ключевые токены (`0.045`, `0.792`, `0.050`,
   `0.830`, «0.052», «0.941», «0.780», «0.854», «0.670», «0.037», 2.3%, 5.0%, 1.1 п.п., 24.5 п.п.) на
   месте дословно; PNG/plotly/widget data JSON равны базе для сохранённых outputs.
3. **Детектор на базе `7cf69d9`** (ноутбуки из `git show 7cf69d9:…`) находит ≥ 1193 нарушения (факт —
   1195 с учётом пустых l10) ровно в 10 названных ячейках; на синтетических мутантах (вставленная
   tqdm-строка `Симуляции: 38%|…| 188/500 [..it/s]`, `\r`-затирание, `<function __main__.plot_x()>`,
   warning `Tight layout`) детектор красный; на очищенных копиях — зелёный.

### VIS-198 — границы, каскад и факты (без ослабления)

1. **Проекция:** в l02 и l10 изменились только `outputs` ровно 10 перечисленных ячеек; удалённые
   элементы — ровно поименованные (85/397/617/88/2/2/1/1/1/1 элементов; сумма 1195), оставшиеся outputs
   поэлементно равны базовым; `source`/`metadata`/`id`/`cell_type`/`execution_count` всех ячеек равны
   базе; все 22 остальных ноутбука байт-равны `7cf69d9`; ядро 03/07/12/15/П1–П2 не тронуто
   (`test_AI_core_untouched` core-слой зелёный, l02 outputs code-ячеек — по общему правилу ENV-09).
2. **Фигуры/отчёт:** все файлы `figures/**`, кроме `figures/l02/manifest.json` и
   `figures/l10/manifest.json`, байт-равны `7cf69d9`; в этих двух манифестах изменены только
   `notebook_sha256` и `cache_key`, они равны `sha256` файлов и `_cache_key(...)`; `tool_sha256` всех 24 =
   `732dc7b6…1458`; `requirements`/`docker_image_id` прежние; `_manifest_ok`/`_verify_lesson` (без docker)
   пусты; `reports/viz-figures.json` и `tests/fixtures/viz-figures-baseline.json` байт-равны базе,
   `fingerprint_of(manifests) == report['fingerprint']`, totals 203/197/6/35/400/25/1256/23.
3. **Сервис:** сборка `site/build_site.py` (в temp/`SITE_BUILD_DIR`) rc 0; чтение **512**, колода **508**,
   по l02 30/28, l10 25/25; ячеек l02 149, l10 72; меток l02 64; группы/слои/`INSERTED_CELL_IDS`
   (`test_AI_core_untouched`, VIS-25/VIS-09f/VIS-22/VIS-20/VIS-17) зелёные; чтение l02/l10 без
   прогресс-шума; слайды не изменились.
4. **Ре-бейзлайн по факту:** `VIS09F_NB_SHA['02']` == sha файла; VIS-130 факты 185/75/2 и
   `expected_only` {('l02',14,57),('l10',2,7)}; `test_ENV06` `removed["tqdm"] == []`, `removed["empty"] ==
   []`, warnings 2 (l13); `test_ENV57c` `legacy_empty == []`, `empty_in_data == []`, `mismatches == []`;
   `test_ENV17` в параметризации нет мёртвых l10-log-кейсов, l13-кейсы и виджет-кейсы на месте; `test_ENV50`
   не сравнивает `<function __main__.>` авто-repr; `test_VIS17` принимает 5 outputs-only изменений l10 и
   по-прежнему держит все 8 `VIS17_CELL_SHA` и источники.
5. **Без ослабления:** в затронутых существующих тестах не удалено ни одного test-функционала и ни одного
   смыслового assert/детектора (кроме двух мёртвых параметров l10 в ENV17 и предметных предусловий
   ENV57c, заменённых синтетикой); VIS-197-детектор остаётся в новом тесте; `test_VIS27.py` проходится
   нативно, целевые тесты 3.3 — зелёные.

### VIS-202 — ре-бейзлайн не ослабил стражи (структурная проверка)

- AST/текст `tests/`: для изменённых существующих тестов число `def test_` не уменьшилось; в
  `test_ENV06.py` на месте `test_ENV19_clean_outputs_synthetic`; в `test_ENV57c.py` на месте
  `test_env177_build_drops_empty_outputs`; в `test_ENV17.py` сохранены l13 log-кейсы (`49`, `24`, `4`) и
  widget-кейсы (`0.02`, `0.05`, `50`), убраны ровно 2 l10-log-кейса; в `test_ENV50.py` сравнение stdout,
  plotly-массивов, HTML и non-service text/plain осталось; в `test_VIS09f.py` сохранены проверки
  `staticOutputs`, 185 stream-слайдов, `stream_l02/stream_l16`, 2GdBVwDU2DAP, html 114/73; в
  `test_VIS17.py` `VIS17_CELL_SHA` — 8 записей, `l10-recursion-steps` на месте.
- `tests/test_VIS27.py` содержит детектор VIS-197 и его мутантов; на базе `7cf69d9` детектор красный
  (≥ 1193), на HEAD — 0.
- Реестр (если форман уже добавил): блок VIS-27 из 4 строк, `registry_problems == []`, total 474.

---

## 6. План проверки (лёгкий контур; без полного набора/Docker/перевыгонки)

Роли: кодер (flash) → тестер (flash) → ревьюер (pro).

1. **Кодер** делает правки из §2–§3, обновляет оба манифеста и тесты 3.3, пишет `reports/coder-VIS-27.md`
   (команды, фактические sha/ключи, счётчики, дифф-сводка).
2. **Нативно (в `.venv-tests`, `PYTHONIOENCODING=utf-8`):**
   - `pytest tests/test_VIS27.py -q` — все тесты VIS-197/198/202 зелёные (включая детектор на базе).
   - Точечно задетые: `tests/test_VIS25.py` (VIS-188/189/190; VIS-191 без/с браузером по возможности),
     `tests/test_VIS17.py` (VIS-153/154 и др.), `tests/test_VIS09f.py` (VIS-130 статический/данные,
     `_vis130_data_problems`; boundary-тест вне контура — уже красный на HEAD из-за VIS-28),
     `tests/test_AI_core_untouched.py` (критерий 1/l02 и слои VIS-25/VIS-17/VIS-09f зелёные),
     плюс `tests/test_ENV06.py -k ENV19`, `tests/test_ENV57c.py`, `tests/test_ENV17.py -k "env_80 or env_81"`,
     `tests/test_ENV50.py -k env151` (если есть run-outputs.json — проходит с новым `rich()`).
   - `python site/build_site.py` с `SITE_BUILD_DIR=site_out/vis27-build` (окружение как в тестах) — rc 0;
     проверить факты: 24 занятия, чтение 512, колода 508, l02/l10 data без tqdm/warning/`<function>`,
     outputs целевых ячеек 6/6/6/2/2 и 1/1/1/2/2, `site_build/` не тронут.
3. **Скриншоты:** до/после чтения l02 (ячейки 82/102/111/121 и 93) и l10 (20/30/56 и 61/64) —
   `site_out/vis27-shots/` (headless, light; при желании dark); на «после» нет полос `%|…it/s`,
   `\r`-мусора, warning о tight_layout и `<function …>`; сводки/рисунки на месте; слайды 02/10/все — без
   изменений (512/508). Перед браузерными запусками проверить отсутствие висящего
   `python -m http.server 8010` (`Get-CimInstance Win32_Process`), 8765 не трогать.
4. **Не запускать:** полный набор тестов, Docker, перевыгонку фигур/SVG, `figures/build.py --force`,
   `Run All` ноутбуков. Исторические boundary-стражи (VIS-22/VIS-25 stale total, VIS-28/VIS-09f
   boundary) — вне контура, о них запись в отчёте.
5. **Ревьюер (pro):** сверяет каждый пункт §5 (VIS-197/198/202) с кодом теста и логом, проверяет, что
   удалены ровно перечисленные outputs, сохранены все сводки/рисунки/виджеты, фигуры байт-равны, sha/
   cache_key пересчитаны по формуле, тесты не ослаблены, чтение 512/колода 508, в отчётах честно назван
   остаток (P4 warning, локальный Run All). PASS/FAIL в `reports/reviewer-VIS-27.md`.

---

## 7. Риски и ограничения

- **Повторное появление баров:** после A `tqdm` в source остаётся (27 ячеек); любой `Run All` + коммит
  сохранённых outputs снова принесёт бары (в чтении — из-за префикса `desc`; в l10 — только в ноутбук).
  Защита — тест VIS-197 (красный на сырых ноутбуках); системная правка фильтра `env/**` вынесена в
  отдельную задачу, чтобы не трогать замороженные env и большой каскад.
- **Каскад sha/cache:** l02 и l10 `notebook_sha256`/`cache_key` меняются; все тесты, сверяющие манифест с
  файлом, должны пройти после пересчёта (проверено по коду: VIS09c/VIS17/VIS25/ENV58/ENV47/ENV55/VIS03/
  VIS01/VIS02b и др. динамические). Литеральный sha l02 есть только в `tests/test_VIS09f.py` — обновить.
  `figures/l02/numbers.md` и `figures/l10/numbers.md` не меняются (числа/фигуры те же).
- **`figures/l10/run-outputs.json`** (ignored, есть локально): без правки `test_ENV50.rich()` даст
  ложный красный — учтено в 3.3.6; перевыгонка не нужна.
- **Исторические стражи уже красные на HEAD:** `test_VIS22::test_vis182...` и
  `test_VIS25::test_vis192...` (total 466 vs 470 после VIS-28), `test_VIS09f::test_inv_vis134_boundary...`
  (VIS-28 `env/js/render.js`), `test_ENV57c::test_env177_no_empty_outputs_in_data` (l02-бары с префиксом).
  VIS-27 закрывает последний (после обновления ожиданий), остальные — долг формана/исторические границы;
  не считать их регрессией VIS-27 и не «чинить» ослаблением.
- **П4 Pandas4Warning** остаётся виден в чтении: outputs П4 заморожены INV-13; отдельная задача при
  желании заказчика (потребует новый слой/ADR). Плюс сырые warning l13[2] остаются в ноутбуке, но в
  сервисе их нет (ENV-33).
- **Перезапись JSON:** если не сохранить CRLF/l02 и LF+`\n`/l10, дифф раздуется на весь файл (JSON
  тот же, но грязь в git и риск для тестов байтовых сравнений). Обязательно проверить стиль (п. 2).
- **Слайды:** не меняются (deck.js скрывает stream/`execute_result`-только-`text/plain`), но это надо
  подтвердить фактом 512/508 и `_vis130_data_problems`; не «улучшать» слайды заодно.

## Уточнение формана (2026-12-22): хвосты пинов после VIS-28 — в этом же цикле (VIS-202)

На HEAD `7cf69d9` уже красные три теста (не из-за VIS-27, а хвосты VIS-28/роста реестра); чиним в VIS-27, раз всё равно трогаем те же файлы:
1. `tests/test_VIS22.py::test_vis182_cascade_boundaries_adr` — «total» реестра `466` (устарел: после VIS-28 реестр 470; после VIS-27 — **474**): обновить литерал(ы)
   до 474 (и порядок блоков, если пинится: VIS-17 → VIS-22 → VIS-25 → VIS-28 → VIS-27 → VIS-18, [-2]='VIS-27', FROZEN без VIS-27).
2. `tests/test_VIS25.py::test_vis192_boundaries_registry_adr` — аналогично: `total == 466` → **474** (порядок/FROZEN — по факту реестра); прочие проверки VIS-192 не ослаблять.
3. `tests/test_VIS09f.py::test_inv_vis134_boundary_task_diff_and_frozen_corpus` — «изменены замороженные f2 пути: ['env/js/render.js']»: `render.js` законно изменён VIS-28 (`14e31fa`, фикс боксов «Примеры»);
   поправить историческую проверку f2 по факту (напр., ограничить диапазон f2 концом VIS-09f / разрешить `env/js/render.js` как изменённый VIS-28 с комментарием — НЕ удалять проверку замороженных зон и не ослаблять её для остальных путей).
4. `tests/test_VIS28.py::test_vis200_scope_diff_and_frozen_bytes` — считает `git diff BASE` от `d58cd1e` до рабочего дерева → после VIS-27 (ноутбуки/тесты) покраснеет по построению;
   ограничить диапазон концом VIS-28: `BASE = 'd58cd1e'`, `END28 = '76423b4'` → `git diff BASE..END28` (как `END17` в `test_VIS17.py`), dirty/untracked-проверки — по возможности сохранить для зон VIS-28 либо заменить на диапазон; замороженные зоны VIS-28 (`figures`, core и пр.) — проверять в диапазоне до END28; лишние пути вне VIS-28-whitelist — красные.
**Разрешённые пути дополнительно:** `tests/test_VIS22.py`, `tests/test_VIS25.py`, `tests/test_VIS28.py` (только перечисленные выше пины/базы; детекторы и мутанты не ослаблять), `tests/test_VIS09f.py` (уже в списке). После коммита VIS-27 прогнать: `test_VIS27`, `test_VIS22 -k vis182`, `test_VIS25 -k vis192`, `test_VIS09f`, `test_VIS28` — всё зелёное; логи — в отчёт кодера/тестера.
