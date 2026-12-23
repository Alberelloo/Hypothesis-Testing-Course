# Кодер · VIS-26, пакет 9 — лекция 09 «Последовательное тестирование»

**База:** `main`, HEAD `402dcfd7`. **Спека:** [specs/VIS-26-09.md](../specs/VIS-26-09.md).
**Роль:** кодер (в этой сессии роли архитектора/кодера/тестера/ревьюера исполнены одним агентом без под-агентов).

## 1. Что сделано

### 1.1 Ноутбук 09

`1. Дизайн и анализ экспериментов/09. Последовательное тестирование/lecture.ipynb` — только аддитивные изменения
(JSON-модель, `indent=2`, `ensure_ascii=False`, перевод строки в конце — формат файла сохранён):

- существующие **54** ячейки байт-в-байт (source/outputs/execution_count/id/прочие metadata), кроме аддитивного
  `metadata.slideshow = {"slide_type": "slide"}` у **9** ячеек: `OlgXEQP1rjhC` (титул), `p1`, `jTiXZj9S-GOe`,
  `xnWs3F8PDugw`, `VWN78B9nD0Gx`, `ox8OoxVXD34A`, `8MWTeIhdD7yw`, `l09-boundary-intro`, `b16-conclusion`;
- вставлено **9 новых markdown-ячеек** `vis26-09-*` (только slides-only: `metadata.slideshow = {"slide_type": ..., "only": true}`,
  без top-level `id`, без ATX): 2 `slide` (`vis26-09-reserve`, `vis26-09-after-stop`) + 7 `fragment`
  (`peeking`, `sprt`, `msprt`, `avi`, `gst`, `compare`, `boundary`) — дословно по §4.2 спеки;
- якоря: `peeking` после `p1`; `sprt` после `jTiXZj9S-GOe`; `msprt` после `xnWs3F8PDugw`; `avi` после `VWN78B9nD0Gx`;
  `gst` после `ox8OoxVXD34A`; `compare` после `8MWTeIhdD7yw`; `reserve` после `b16-reserve-md`; `after-stop` после
  `b16-after-stop-md`; `boundary` после `l09-boundary-intro`; `l09-sources` остаётся последней, `b16-conclusion` —
  предпоследней.

Итог: 54 → **63** ячейки; меток 0 → **18** (11 slide + 7 fragment); slides-only **9**; deck 17 auto/draft →
**11** marked/draft=false (**2 title + 9 text + 0 columns + 0 hero**); 8 уникальных `section`; фрагментов 7;
`figures == 0` на всех слайдах; `layout_error` нет. Чтение 09 не меняется: **17** слайдов, TOC **17** пунктов
(H1 1 + H2 9 + H3 3 + H4 4; блоков H2/H3 **12** = 10 требуемых + 2 служ.: «Библиотеки», «Источники»), digest чтения
`3e51dd3e64b5b091f9097b41266be4dcaf5c85c22dd6ad8c17f2b25b1bf02b7c` (54 видимых ячейки) совпадает с базой.
Групп ENV-06 у 09 нет (было и осталось `[]`).

Покрытие 10/10: 8 требуемых блоков покрыты существующими ATX-ячейками (`p1`, `jTiXZj9S-GOe`, `xnWs3F8PDugw`,
`VWN78B9nD0Gx`, `ox8OoxVXD34A`, `8MWTeIhdD7yw`, `l09-boundary-intro`, `b16-conclusion`), 2 — новыми md-слайдами
с bold-лидом = текстом блока (`vis26-09-reserve` — «Запас выборки и отчёт после остановки»; `vis26-09-after-stop` —
«Что отчитывать после остановки»). Тяжёлые `b16-reserve-md` (1620) и `b16-after-stop-md` (1630), служебные
`2KrY1cUtOPUB`/`l09-sources`, все 15 code-ячеек и фигурные/interact в колоду не входят. Алиасы не нужны.

Тексты — §4.2 спеки (sha/tc совпадают); числовые токены — 70, `NUM_SOURCES` §4.3, все подтверждены `source+outputs`
базовых ячеек (нормализация: пробелы/`_`/`,`/`%`/`+` убраны; `37`/`54%`, `8`/`17%` — части диапазонов «37–54%» и
«8–17%»).

### 1.2 Перевыгонка l09 (Docker, системный Python 3.13)

`TEMP=C:\v2609t`, `PYTHONUTF8=1`, `python figures/build.py --lesson 09` → `l09: 7 figures -> ...`,
`interact: ok 3 (29 кадров)`, затем `python figures/build.py --lesson 09 --verify` → `verify l09: key 08d670332f8e… OK`.

Дифф `figures/l09/manifest.json` — только `notebook_sha256`, `cache_key`, `interact` (тайминги):
- `notebook_sha256`: `0cd7233b17196ae17c74a0dc9586e513650daa4307ecca222c135f2720d02726` →
  `e57473eb4972b97b2a441574f0a3105d4aa7b6bc9873503c423cc01d1644611d`;
- `cache_key`: `076f3496800b9698427e9ec3f3de50abc6de7eed68825710172d274a6c53f0f8` →
  `08d670332f8ee1b8329cc28b800c4fbe6bae472b589919972b1db9e35add347f`;
- `figures` (7 записей: 6 SVG-пар `gen005`, `SY-4Cth72bUE`, `-wL1R8qQluQs`, `4xAzz9_sozIG`, `T2ArvFTq1WZA`, `gen039` +
  PNG-пара `TwqqpRb125sI`), имена/sha — равны базе; `_strip_t(interact)` равен базе; `tool_sha256`
  `732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458`, `requirements_sha256`, `docker_image_id` —
  прежние. Изменён только `figures/l09/manifest.json`; 13 static-файлов, 29 кадров interact, `numbers.md`,
  `reports/viz-figures.json` (sha `2e74d42657238f8b9ccac02fd93370f7ef4564370ca83b363f948d66cbd6e9f7`),
  `tests/fixtures/viz-figures-baseline.json` (sha `b4bd6b8c638b79b4baf894ef0d85021537e1bd4997c899a3f71461a76460f07f`),
  `figures/viz/preview.html` (sha `c1191e8bb83960e192fd40ff61d58c1391b1f973494b89bfeec9b8fc560d4a51`) — байт-в-байт
  `402dcfd7`; fingerprint `e65132cd7c1277b73207080f0adebe4aaa624534897d397e02cb6851e3b7dc6e`,
  `preview_problems == []` (VIS-30-тест), `tool_sha256` прежний.
- sha `figures/l09/manifest.json` = `005b9882a676a57e9887506005d57a1d0cc961248153e0d5681f24e725c7b507`.

### 1.3 Тесты

- Новый `tests/test_VIS26_09.py` — VIS-193.09…196.09 (5 тестов): покрытие/состав колоды, тексты/числа/фигуры,
  Chrome-замер (1280×900), производство/слой/манифест, границы. Детекторы-мутанты сохранены и расширены на 09.
- Мастер `tests/test_VIS26.py`: `VIS26_DONE['09']='VIS-26'` (9 лекций), `VIS26_DEBT` 8/116, факты 09 в
  `test_vis193/194/195/196`, `VIS26_KEYS += '09'`, слой 118/151, ADR 26/19, `changed_lec` += nb09.
- `tests/test_AI_core_untouched.py`: слой VIS-26: `VIS26_KEYS=['01','16','03','04','05','06','07','09']`,
  marks **118** (+9 у 09), new **151** (+9 md), `INSERTED_CELL_IDS += 9`; guard-допуск `CORE_KEYS | {'16','09'}`
  (09 не ядро — `core_files_errors(09)` не применяется), детекторы 09 (снятие метки `p1`, подмена sha
  `vis26-09-compare`, сдвиг `vis26-09-reserve`, лишняя метка `2KrY1cUtOPUB`, лишний md, удаление id).
- `tests/test_VIS30.py`: `CORPUS` 512/502/1967/369/196, layouts 149/306/28/19, героев 19; ONLY/MARKS += 09;
  `want_lec` += 09; `VIS26_DONE` 9, DEBT 116/8, слой 118/151; ADR 26/19.
- Каскад: `test_VIS09b/c/e/f`, `test_VIS11`, `test_VIS13`, `test_VIS16`, `test_VIS17`, `test_VIS18`, `test_VIS19`,
  `test_VIS20`, `test_VIS22`, `test_VIS25`, `test_VIS27`, `test_VIS28`, `test_VIS08a`, `test_VIS21`, `test_VIS23`,
  `test_VIS24`, `test_VIS29`, `test_VIS07`, `test_VIS26_01/16/03/04/05/06/07` — точечные ре-бейзлайны по факту
  (счётчики, ревизии, списки marked-пилотов, permitted paths/guard-списки). Детекторы и инварианты не ослаблены:
  число `assert` в каждом ре-бейзлайн-узле не уменьшено (проверяет `test_VIS26.py::test_vis196` и пакетный
  `test_vis196_09_boundaries`).
- Факты VIS-130 после 09 marked: stream-слайдов **117** (было 125), execute_result text/plain **61** (было 67),
  только text/plain 2 (без изм.), HTML-выводов на слайдах **95** (было 101), слайдов с HTML **59** (было 65);
  `stream_l09 == []`.
- VIS-133: layouts корпуса `{'title': 149, 'columns': 28, 'text': 306, 'hero': 19}`.

### 1.4 Документы

- `docs/decisions/0047-visual-language.md` — ревизия **26**: D8-абзац «VIS-26, пакет 9», дополнение строки VIS-26
  в «Инвариантах», строка 26 истории ревизий.
- `docs/decisions/0034-lecture-environment.md` — ревизия **19**: новый блок «Факты корпуса (VIS-26, пакет 9…)»,
  прежний блок пакета 7 помечен «Исторический факт», пункт 22 «Что меняется относительно ревизии 18».
- `docs/decisions/0048-slide-rules.md` — подраздел «VIS-26, пакет 9 — лекция 09».
- `docs/decisions/0049-slides-only-layer.md` — «Дополнение: VIS-26, пакет 9».
- `tests/README.md` — раздел «VIS-26, пакет 9 (лекция 09)».

## 2. Команды и логи (ключевые)

```
.venv-tests\Scripts\python.exe -m pytest tests\test_VIS26_09.py -q -p no:cacheprovider
.....                                                                    [100%]
5 passed in 41.47s
```

```
SITE_BUILD_DIR=site_out/vis26-09-build python site/build_site.py
lessons: 24 / env: lessons 24, slides 512
```

Chrome-замер (1280×900, 11 слайдов, `site_out/vis26-09-shots/tester-browser-facts.json`):
`_page_contract_problems == []`; layouts title 2 / text 9; bodyVar 32px и titleVar 48px у всех (авто-ужатия нет,
`SHRUNK_OK_09 == {}`); `FILL_DEBT_09 = {1,2,3,4,5}`, min fill 0.405 (слайд 1); `minNonScript = 20`,
`bodyClientWidth = 1824`, dots 11, «N / 11», `blockText == section`.

## 3. Границы

Ноутбуки других занятий и практики не тронуты; `course_viz/env/design/site/data` не тронуты; фигуры других лекций,
`reports/viz-figures.json`, baseline, preview — байт-в-байт; `IMPROVEMENT-BACKLOG.md`/`docs/PROGRESS.md` не тронуты
(закрытие — форман); `tests/_facts.py`, `tests/allowlist_registry.py`, `tests/test_ENV01.py` не тронуты.
Новых фигур нет; `test_VIZ_figures -m slow` не запускался.
