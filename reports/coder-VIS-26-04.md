# Кодер VIS-26, пакет 4 — лекция 04 «Множественное тестирование гипотез» (не ядро)

**Задача:** VIS-26, пакет 4 (`specs/VIS-26-04.md`, уточнение формана `65ee7be` — вариант A).
**Коммиты:** `b38187a` (реализация: ноутбук 04, figures/l04 + manifest, тесты, ADR, README),
`8e5ae13` (ре-бейзлайн-хвосты по факту: ENV-42a 04 78/79, ENV31 l04 c42, VIS-07/VIS-08a guard-allowlist,
VIS-17/18 границы и история ADR 20/14), отчёт — отдельным коммитом `<hash>` (см. `git log --grep "^VIS-26: пакет 4"`).
**База:** `92979cb` (HEAD на момент спеки) → уточнение `65ee7be`.
**Контур:** лёгкий. Docker — только штатная перевыгонка l04 (`figures/build.py --lesson 04` + `--verify`);
Docker-тесты (pytest в контейнере) не гонялись. Сборка — только `site_out/vis26-04-build`; `site_build/` не
пересобирался, порт 8765 не трогался. `test_VIZ_figures -m slow` не запускался.

## 1. Ноутбук 04

`1. Дизайн и анализ экспериментов/04. Множественное тестирование гипотез/lecture.ipynb`:

| Метрика | Было (92979cb) | Стало |
|---|---:|---:|
| Ячеек | 85 | **107** (+22 md) |
| Явных id (`metadata.id`) | 60 | **82** (+22; у 25 существующих id нет — не назначались) |
| Меток `metadata.slideshow` | 0 | **35** (23 slide + 12 fragment) |
| Колода | 29 (auto, draft=true) | **23** (marked, draft=false) |
| Layouts l04 | 10 title / 18 text / 1 columns / 0 hero | **1 title / 22 text / 0 columns / 0 hero** |
| Уникальных `section` | 13 | **8** (H1 + 7 H2) |
| Фрагментов (сумма) | 0 | **12** |
| Чтение / TOC | 29 / 22 | **29 / 22** (не изменились) |
| ENV-06 группы | 1 / 2 (`g1` = [64, 65]) | **1 / 2** (`g1` = [80, 81]: `dpvfjc5Q5r4u`, `fkMuB3p9uGz-`) |

- 22 новых markdown-ячейки `vis26-04-*` вставлены по §4.1: цепочки `check → adjusted` после c38
  (`IkxoemTltwgi`), `setup → setup-errors → sample-size → allocation` после c53, `metrics → guardrail →
  guardrail-power → iut → spotify-full → conclusion` после c73; одиночные — после c3, c9, c12, c16, c18,
  c19, c29, c43, c45, c51. Вставок внутрь `g1` [c64, c65] нет (группа стала [80, 81]).
- Все 22 `sha256(source)` == §4.1 (проверено до вставки и в тестах `test_VIS26_04.py`, `test_AI_core_untouched.py`).
- 13 меток существующих ячеек (все `slide`): `#0` (c0) + `zBbI-EN60bQ-`, `LDNN4C1Hz-RS`, `O03f0OHK8YEL`,
  `BuNlSBnTetoD`, `GMV63YfHe5m7`, `H1a9UtpDiI9w`, `4lg1gJCxiMNW`, `iQLkPXCoa9bS`, `tCBhB1nPX9_u`,
  `AInscqj1cv5r`, `1TPgCEcma3jn`, `oQd4CR9i3TiX`. c39/c41/c76/c78/c79 и все code-ячейки (в т.ч. фигурные)
  без меток; `source`/`outputs`/`execution_count`/`id`/`type`/прочие `metadata` 85 ячеек — байт-в-байт
  (`metadata` изменён только добавлением `slideshow` у 13).
- Покрытие 17/17 по `section`/`title`: 12 блоков — `section`/`title` ячеек в колоде, 5 — `title` новых md
  (bold-лид = текст блока): «Проверка ручных реализаций», «Скорректированные p-value», «Позиция курса по
  guardrail-метрикам», «6. Множественность и гейткипинг», «Заключение». У слайдов 18, 20, 22 `section`
  наследует «На какую метрику смотреть?» (как «Чек-лист» в 03). Фигурных ячеек в колоде 0; героев 0.

## 2. Перевыгонка l04 и факт переименования (вариант A, `65ee7be`)

Штатная перевыгонка (`python figures/build.py --lesson 04`, Docker `course-tests`, системный Python 3.13,
TEMP `site_out/v26t`): rc 0. `--verify`: OK.

- `notebook_sha256`: `b2f5498968b9ac00a14df9f35233f62ba8f5259d38e4b9a7e7039ebab28f8ab1` →
  **`7ac02f7d8bdc4568c3111b69f71878ab44627e9d0d667b3a4c881e2e6e178327`**
- `cache_key`: `ec12cbffc1041de329fb910b610046741c616226512ba78c8dad8649d7424100` →
  **`e66127f5f35bdfee0525009a532f2752f452522a84c9c3989fb367074bee3c9b`**
- `tool_sha256` `732dc7b66bb122fc4b1f5a2e278c6cd950148d7de8e1833ba1e22684c7791458`,
  `requirements_sha256` `cc94c7c285d2541e9f73cae760871c5adfba781fbbcdd82854a23f26b188c008`, `docker_image_id`
  `sha256:b42878a2ac6556eb5e4995576c89e364487d7529d0b577089d215c3ac49de905` — без изм.
- **Факт (не предусмотрен §5 спеки; уточнение формана — вариант A):** у фигурных ячеек 04 нет
  `metadata.id`/top-level `id` (c7, c15, c35, c49, c72, c75) → runner именует их позиционно `c{индекс}`;
  вставка 22 md сдвинула индексы. Имена файлов и `cell` в манифесте изменились, содержимое — нет:

| Старое | Новое | Что | sha256 содержимого (light) |
|---|---|---|---|
| `c7` | `c8` | static SVG (2 файла) | `e91de1a216b6c8be2be74930c2fb30101c7e022ceaf77dd46e7f0e1f68f1b934` |
| `c49` | `c60` | static SVG (2 файла) | `b87f246b4804d81ead45658d1e31868ee04407632f1d2f5ae20f6c03d9579aa9` |
| `c75` | `c97` | static SVG (2 файла) | `4462e092d634443bbec18efff1e101c4e30c28dbcfc4034190235f6601ca8493` |
| `c15__alpha__*` | `c18__alpha__*` | interact, 20 кадров + ref (42 файла) | `489c2034…` (кадр 0) |
| `c35__m__*` | `c42__m__*` | interact, 20 кадров + ref (42 файла) | sha — как у базовых кадров |
| `c72__N__*` | `c88__N__*` | interact, 20 кадров + ref (42 файла) | sha — как у базовых кадров |

  `fY53dN_K1Mh5`, `rZmmydg8YCo3`, `fkMuB3p9uGz-` — без изм.
  `figures` в манифесте: `cell`/`light`/`dark` переименованы, `light_sha256`/`dark_sha256` те же; `interact`:
  `cell`, имена файлов кадров/ref, `t_first`/`t_frames`; прочие поля (sha, grid, status, bytes, text, params)
  равны. Diff манифеста ⊆ `{notebook_sha256, cache_key, figures, interact}`; `numbers.md`,
  `reports/viz-figures.json`, `tests/fixtures/viz-figures-baseline.json`, `figures/viz/preview.html` —
  байт-в-байт `92979cb` (проверено). Отчёт: totals 212/206/6/35/400/25/1262, aspect 141/375 — без изм.
- Побочный факт: rebuild оставляет старые static-SVG под прежними именами (`c7-*.svg`, `c49-*.svg`,
  `c75-*.svg`) — они удалены вручную (после сверки побайтно с новыми; git видит R100-переименования 132
  файлов + manifest = 133 пути). Иначе `test_VIS13` ловил их как orphan-файлы.
- **Следствие для fingerprint/preview:** `reports/viz-figures.json` (и его `fingerprint`) и `preview.html`
  по решению формана остались байт-в-байт базе, но зависят от имён позиционных id l04. Поэтому:
  `tests/_facts.py` — `report_fingerprint()` пересчитывает отпечаток из 24 манифестов с именами l04,
  возвращёнными к базовым (контент/sha те же), добавлены `preview_render_normalized(mod)` и
  `preview_text_normalized(html_text)`; `test_VIS26._viz_fp(viz)` — то же для мастер-теста. Тесты,
  сверявшие `fingerprint_of(load_manifests()) == report['fingerprint']` или `preview == render()`, переведены
  на эти нормализованные вызовы (см. §4). `preview.html` сохраняет старые ссылки `../l04/c7-*.svg` и т.п. —
  в dev-превью это «мёртвые» ссылки l04 static; проверка `preview_problems` идёт по нормализованному
  тексту. Это честно зафиксировано как остаточный эффект решения «preview byte-equal» (см. расхождения).

## 3. Слой `PINNED_EDITS_VIS26` и мастер

- `VIS26_KEYS = ['01', '16', '03', '04']`; `cells == {}`.
- marks **45 → 58** (24 у 01 + 21 у 03 + **13 у 04**, все slide); new **55 → 77** (74 markdown + 3 code:
  28 + 2 + 25 + 22); `INSERTED_CELL_IDS` +22 (`vis26-04-*`). Записи 04: marks по 12 id + `#0`;
  new — 22 записи с `after` §4.1, `metadata {id, slideshow: fragment|slide}`, sha256 §4.1.
- 04 — не ядро (`CORE_KEYS`, но не `ADR_CORE`): `_vis26_state_errors`/`_vis26_source_ok` работают в
  не-ядерном режиме (числа/seed/level допустимы); `core_files_errors(base, ROOT, key='04') == []`,
  `core_files_errors(..., keys=['01','03','04']) == []`. Строгость 03 не ослаблена.
- `_pinned_vis26_layer_errors` обновлён (keys/58/77/marks-keys {'01','03','04'}/new-keys все четыре);
  добавлены 04-детекторы в `test_vis26_pinned_layer_guards` / `test_neg_vis26_pinned_detectors`: снятие
  метки `zBbI-EN60bQ-`, подмена sha `vis26-04-task`, удаление id из `INSERTED_CELL_IDS`, сдвиг новой
  ячейки (`late_nb={'04': mut}`), лишняя метка (c39/c76), лишний новый md, нечисловая правка source
  существующей c17 — красные. Счётчики старших слоёв (VIS07 8, VIS09C 39, VIS09F 19+2, VIS08A 46+4+18,
  VIS20 14+9, VIS22 12, VIS17 1, VIS25 24+21+22) — без изм.
- Мастер `tests/test_VIS26.py`: `VIS26_DONE += '04': 'VIS-26'`; `'04'` удалён из `VIS26_DEBT` (теперь
  **12 лекций / 186 блоков**); детектор «убрали блок из DEBT» переведён на `debt['05']`; факты 04: TOC 22,
  required 17, deck 23, cells 107, heroes['04'] == []; ADR 0047 рев. 20 / 0034 рев. 14; layer 58/77 keys
  +04; `changed_lec == [l01, l16, l03, l04]`; в `allowed_tests`/`REBASE_NODES` + `test_VIS26_04.py`,
  `test_B04.py`, `test_Q11.py`, `test_VIS15.py`.

## 4. Каскад (§7) — что изменено

- `tests/test_VIS26_04.py` (новый, 1128 строк) — VIS-193.04…VIS-196.04: TOC 22 (индексы 1,3,6,10,14,19,22,24,
  35,48,50,52,55,62,65,89,98,100,101,102,103,106), колода 23 (23 слайда/1 title/22 text/0 hero/8 секций),
  107 ячеек (82 id, 25 без id), 35 меток (23 slide + 12 fragment); 22 md == §4 дословно (sha/tc/лид/ATX/
  2–5 пунктов/якорь); `NUM_SOURCES` — 98 токенов подтверждены source+outputs базовых ячеек, лишних нет;
  манифест l04: 6 figures / 3 interact, содержимое == базе (сверка по полям: sha/имена/тайминги), все
  12 SVG + 126 файлов interact + ref + numbers.md + report + baseline + preview byte-equal; слой VIS-26:
  keys 4, marks 58, new 77, `_pinned_vis26_layer_errors == []`, `core_files_errors(04) == []`; ADR 20/14,
  allowlist 478, tests/README; Chrome-замер 04 (23 слайда, over=∅, `SHRUNK_OK_04 = {}`, `FILL_DEBT_04` =
  19 не-title слайдов {1,2,3,5,6,7,8,9,10,11,12,13,14,15,16,18,19,20,21}, минимум 0.186 на слайде 14,
  `minNonScript=20`, `bodyClientWidth=1824`, dots 23, «N / 23», blockText==section); границы VIS-196.04
  (дифф от 92979cb ⊆ разрешённых + figures/l04 renames+manifest; 85 старых ячеек byte-equal кроме
  slideshow у 13; assert'ы ре-бейзлайн-узлов не уменьшены). Детекторы по каждому инварианту — красные.
- `tests/test_VIS26_01/16/03.py`: ADR 20/14, литералы слоя 58/77/keys, `changed_lec` +04, границы +04,
  манифест l04 по факту (sha/cache/renames/timings, содержимое == базе), fingerprint/preview через
  нормализацию l04; `test_VIS26_03.py` — токены D3.1 под новую текущую формулировку + исторический «пакет 3»;
  в `test_VIS26_01.py` — притив-рендер превью с базовыми именами l04.
- `tests/test_AI_core_untouched.py`: 04 в слое VIS-26 (13 меток: 12 id + `#0`; 22 new; sha/after); 04-детекторы;
  ENV-42a индексы записанных ячеек 04: 62/63 → **78/79** (позиционный сдвиг; id/содержимое те же);
  `_base_pos_cells`/`_vis26_state_errors` работают для 04 как для не-ядра; docstring.
- `tests/test_VIS09c.py`: VIS-77 размечает `l04` как marked; детектор «чужой marked» переведён с l04 на
  `l05`; VIS-78 — добавлено `len(marked l04) == 35`.
- `tests/test_VIS09b.py`: `pilot_slugs` + l04; `test_VIS09f.py`: VIS-130 163/74/2/113/72 →
  **152/71/2/108/69**, `stream_l04 == []` (факт добавлен в `facts['stream_l04']` и в проверку),
  layouts 176/286/35/18, docstring; `test_VIS09e.py` — allowlists уже покрывали изменённые узлы (прогон зелёный).
- `tests/test_VIS08a.py`: VIS-99 ветка `('01','03','04')` (проекции PRE+VIS26, 35 меток = 13 slide + 12
  fragment + 10 slide; id-less c39/c76 лишние метки), детекторы 04; VIS-95 `interact['l04'] == ['c18','c42','c88']`;
  VIS-96 — fingerprint/preview через `_facts` (нормализация).
- `tests/test_VIS11.py`: vis84/vis85 — ADR 20/14, история 20, текущие факты 04, токены D3.1/D8, мутанты re-anchor.
- `tests/test_VIS16.py`: VIS-147 колода 515, layouts 176/286/35/18, by_slug l04 23; `VIS16_ALLOWED_RX` +04
  (ноутбук/тесты/спеки/отчёты, test_VIS27/VIS28/B04/Q11); `GUARD_ALLOWED` + `test_inv_vis139_*`,
  `fn:vis67_report_problems`, `fn:test_inv_vis96_detector...`; VIS-143 l04 sha (текущий), fingerprint/preview
  нормализованы; VIS-148 — 04 пропущен, детектор на ноутбуке 05 (04 больше не byte-equal), тест VIS-149
  names/inames l04 — по сдвигу; VIS-150 ADR-пины 18 героев без изм.
- `tests/test_VIS17.py`: layouts 176/286/35/18, сумма 515; `ALLOWED_RX` +04/tests; l04-ветка манифеста;
  fingerprint/preview нормализованы; `_vis17_notebooks_problems` пропускает 04; история ADR 20/14.
- `tests/test_VIS18.py`: deck 515, layouts 176/286/35/18; fingerprint через нормализацию; ADR 20/14,
  строки истории сдвинуты (16/15/14 → -5/-6/-7); diff-границы 04 — после коммита.
- `tests/test_VIS19.py`: layouts 515/176/286/35/18; ADR-токены 04/история 20/мутанты; `'text': 286, 'hero': 18`;
  `_pin_problems`/`_CASCADE_MARKERS` обновлены.
- `tests/test_VIS20.py`: DECK_TOTAL 515, LAYOUTS_TOTAL 176/286/35/18; fingerprint/preview нормализованы;
  VIS-173: l04 old→new байт-равенство, ноутбук 04 пропущен, B04/Q11 убраны из frozen-списка (законно
  изменены пакетом 4), тесты VIS-06/07 не ослаблены.
- `tests/test_VIS22.py`: LAYOUTS_TOTAL 176/286/35/18; ADR-токены/мутанты 20/14; fingerprint/preview нормализованы.
- `tests/test_VIS25.py`: layouts 515/176/286/35/18; fingerprint/preview нормализованы; l04-ветка манифеста;
  `changed_lec` +04; ADR 20/14.
- `tests/test_VIS27.py`: total_cells **1870**; exceptions +l04; `changed_fig` +l04 renames; проверка
  манифеста l04; fingerprint нормализован; VIS-130 152/71/2/108/69, stream_l04 []; deck 515.
- `tests/test_VIS28.py`: `deck_slides` 515; BOXES l04 == 20 (ENV-66) — без изм.
- `tests/test_B04.py`: `T2_ABS_CELL04 = 78 → 100` (раздел 04 — 98, code — 99, markdown — 100;
  было 76/77/78 до VIS-26-04). `tests/test_Q11.py`: `== 100`, докстринги; `tests/test_VIS15.py`: индексы
  100, соседи 99/101, `"T2_ABS_CELL04 = 100"`, `"== 100"`, msg; VIS-141 l04 g1 [64,65] → [80,81].
- `tests/test_ENV31.py`: l04 interact-ячейка c35 → c42 (позиционный id).
- `tests/test_VIS06.py` / `tests/test_VIS07.py`: preview_problems — по нормализованному тексту,
  render == preview — через `_facts.preview_render_normalized`; `vis67_report_problems` — fingerprint
  через `_facts.report_fingerprint()`, baseline `after ∈ {…, 'VIS-25', 'VIS-26'}` (факт).
- `tests/_facts.py`: `report_fingerprint()` нормализует имена l04; добавлены `preview_render_normalized`,
  `preview_text_normalized` (см. §2).
- `docs/decisions/0047-visual-language.md` рев. 20 (шапка, история 20, D8 пакет 4, VIS-22/VIS-25/VIS-26
  «принято (ревизия 20)»); `0034-lecture-environment.md` рев. 14 (контекст 17, новые «Факты корпуса»,
  прежний пакет 3 → исторический); `0048-slide-rules.md` — подраздел «VIS-26, пакет 4 — лекция 04»
  (таблица 23 слайдов, матрица 17/17, источники, слой, перевыгонка, Р1/Р2, Chrome-факты).
- `tests/README.md` — раздел «VIS-26, пакет 4»; строка мастера (DONE 04, DEBT 12/186, ADR 20/14, слой 58/77).

## 5. Chrome-замер 04 (1280×900, `site_out/vis26-04-shots`)

- 23 слайда: layouts **title 1 / text 22 / columns 0 / hero 0**; секций 8.
- `_page_contract_problems == []` → overflow нет (`over = ∅`), горизонтального скролла нет.
- `SHRUNK_OK_04 = {}` (авто-ужатия нет: все body 32px, title 48px).
- `FILL_DEBT_04` = **{1,2,3,5,6,7,8,9,10,11,12,13,14,15,16,18,19,20,21}** (19 не-title слайдов с fill < 0.5);
  минимум **0.186** на слайде 14; не в долге: 4 (0.683), 17 (0.583), 22 (0.515).
- `minNonScript = 20`, `bodyClientWidth = 1824`, dots 23, `numText = "{n+1} / 23"`, `blockText == section`
  для всех 23 слайдов; `indicator` False везде.
- Пилотные реестры 02/16 (`FILL_BASELINE`, `SHRUNK_OK`, `FIGURE_TEXT_DEBT`) не расширялись.
- Скриншоты light+dark: слайды 0, 1, 3, 6, 7, 11, 15, 16, 18, 22 → `site_out/vis26-04-shots/l04-NN-{light,dark}.png`
  (20 файлов); факты страницы — `site_out/vis26-04-shots/tester-browser-facts.json`.

## 6. Логи прогонов (последние строки)

### Перевыгонка l04

```
l04: 6 figures -> C:\Users\Ivano\Desktop\Hypothesis-Testing-Course\figures\l04
DEBUG captured=69 (кадры interact: 60) light_svg=69 light_png=3
verify l04: key e66127f5f35b… OK
```

### Сборка сайта (`SITE_BUILD_DIR=site_out/vis26-04-build python site/build_site.py`)

```
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 512
```

(manifest: deck 515; l04: cells 107, slides 29, deck_slides 23, layouts 1/22/0/0, TOC 22, sections 8, marks 35,
groups g1 [80, 81].)

### Chrome-замер 04

```
layouts Counter({'text': 22, 'title': 1})
debt [1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 18, 19, 20, 21]
min 0.18583042973286876 0.186 [14]
non-title not debt [4, 17, 22]
shrunk {} {'48px'} {'32px'}
minNS 20 bcw {1824}
dots {23} ind {False}
```

### Pytest (нативно, `.venv-tests`, TEMP=site_out/v26t)

- Большой прогон (5 пакетных тестов VIS-26 + каскад §7 + `test_VIS06/07`, `-m "not slow and not aggregator"`,
  без Docker-verify узлов и без двух VIS-07 vis67, которые гонялись отдельно):
  `8 failed, 379 passed, 15 deselected, 2 warnings in 746.09s (0:12:26)`.
  Из 8 падений 7 были allowlist-хвостами (исправлены коммитом `46649aa`; после фикса повторный прогон
  граничных: `6 passed, 1 failed in 43.99s` — единственный оставшийся `test_VIS18::test_vis158` ждал
  коммита отчёта, после коммита отчёта зелёный), 1 — env Q16 (cp1251, см. ниже).
- Остальные узлы §7 (`test_VIS09d/e`, ENV-06/40/66/67/31/29c/58/46, B04/Q11/Q16, VIS-135/136), venv,
  `PYTHONUTF8=1`, TEMP=site_out/v26t:
  `201 passed, 3 deselected in 325.98s (0:05:25)`.
- Docker-verify узлы (в этом окружении только системный Python 3.13 + `PYTHONPATH=.venv-tests/Lib/site-packages`
  видит docker-пайп; `.venv-tests` Python получает `docker inspect course-tests:latest … permission denied`):
  `test_VIS06.py` целиком + VIS-07 verify ×6 + VIS-08a build_verify + VIS-07 vis67 ×2 → `31 passed in 12.80s`.
- `tests/test_AI_core_untouched.py` целиком (venv, TEMP=`C:\v26t` — короткий путь против MAX_PATH):
  `2 failed, 85 passed in 254.55s (0:04:14)`; оба падения — env (kagglehub/офлайн): `test_inv_4_generator_run_p4`,
  `test_neg_8_p3_stub_and_socket_block_network`. С TEMP=site_out/v26t тесты env37c/37d/56a/60 падают
  `shutil.Error` WinError 3 (длина пути) — на код не влияет, с `C:\v26t` зелёные.
- `tests/test_B12a.py` (venv, TEMP=site_out/v26t): `11 failed, 88 passed, 10 warnings in 32.99s` — тот же
  известный Windows-env (cp1251 stdout дочернего `python -I` против utf-8 в `_run_script`), что и в отчёте
  пакета 3 (`11 failed, 88 passed`); не код и не наш пакет.
- `tests/test_Q16.py::test_inv_6_commit_files_whitelist`: без UTF-8-режима падает на декодировании git-вывода
  (cp1251, `UnicodeDecodeError` → stdout None); с `PYTHONUTF8=1` — `1 passed in 0.28s` (в общем rem-прогоне
  Q16 зелёный).
- `tests/test_VIZ_figures.py -m slow` — **не запускался**; пересборки отчёта/базлайна/preview нет
  (они байт-в-байт `92979cb`). `test_vis194_04_browser_fill_overflow` / `facts26_04` — Chrome 1280×900, 23 слайда:
  зелёный (в составе пакетного прогона; факты — `site_out/vis26-04-shots/tester-browser-facts.json`).

## 7. Не ослаблено

- `assert`-ы ре-бейзлайн-узлов не удалялись и не уменьшались: `test_VIS26_04.py::test_vis196_04_boundaries`
  проверяет `len(assert) >= база` по `REBASE_NODES_04` (26 узлов + новые `test_B04/test_Q11/test_VIS15`;
  прогон зелёный), мастер `test_VIS26.py::test_vis196_master_boundaries` — по `REBASE_NODES` (расширен).
- Детекторы всех затронутых тестов сохранены и переякорены на факт: VIS-77 (чужой marked → l05), VIS-78
  (+35 l04), VIS-95/96, VIS-99 (04: роли существующей/новой метки, лишние c39/c76), VIS-130 (152/71/2/108/69
  + stream_l04), VIS-11/E-84/85 (ADR 20/14, история 20, мутанты), VIS-16/17/19/20/22/25/27/28 (515, layouts,
  ADR 20/14, `'text': 286`), VIS-39 (B04/Q11/VIS15: индекс 100, соседи 99/101), AI-core (снятие метки, sha,
  INSERTED, сдвиг, лишние метки/ячейки, нечисловая правка c17), мастер VIS-26 (04-слайды/лиды/ATX/DEBT 05).
- `report_fingerprint()` по-прежнему пересчитывает отпечаток из 24 манифестов (не из отчёта); меняется
  только перевод имён l04 к базовым (те же sha/файлы). `preview_problems` по-прежнему проверяет все пары
  light/dark, локальные src и существование файлов — нормализуются только имена l04 static в тексте.
- Строгость ядра 03 (`ADR_CORE`) не изменилась; счётчики старших слоёв (VIS07/VIS09C/VIS09F/VIS08A/VIS20/
  VIS22/VIS17/VIS25) — прежние.
- Пилотные Chrome-реестры 02/16 (`FILL_BASELINE`, `SHRUNK_OK`, `FIGURE_TEXT_DEBT`) не расширялись; долг
  04 — отдельные `FILL_DEBT_04`/`SHRUNK_OK_04` в `test_VIS26_04.py` (по факту замера).

## 8. Расхождения / что осталось честно сказать

1. **Позиционные id фигур 04 сдвинулись** (c7→c8, c49→c60, c75→c97; c15→c18, c35→c42, c72→c88) —
   уточнение формана `65ee7be` (вариант A), контент всех 12 static SVG + 126 файлов interact + ref —
   байт-в-байт `92979cb` (sha/содержимое сверены). Манифест l04: diff ⊆ `{notebook_sha256, cache_key,
   figures, interact}` (имена/`cell`/тайминги; sha те же). `numbers.md`, `reports/viz-figures.json`,
   baseline, preview — byte-equal `92979cb`.
2. **Старые static SVG** (`c7-*.svg`, `c49-*.svg`, `c75-*.svg`) rebuild не удаляет — удалены вручную
   (после побайтовой сверки с новыми c8/c60/c97); без этого VIS-13 видел orphan-файлы. Git показывает
   R100-переименования (132 файла) + manifest.
3. **Отчёт/fingerprint и preview зависят от имён позиционных id.** По решению формана они остались
   byte-equal базе; поэтому `tests/_facts.py` изменён (вопреки «ожидаемо без изм.» §7.33): `report_fingerprint`
   и новые `preview_render_normalized`/`preview_text_normalized` нормализуют имена l04 к базовым. Следствие:
   `figures/viz/preview.html` (dev-артефакт) сохраняет старые ссылки `../l04/c7-*.svg` и т.п. — после
   переименования это «мёртвые» ссылки для l04 static; `preview_problems` проходит только по
   нормализованному тексту. Отчёт/базлайн не пересобирались (slow запрещён). Если нужен живой превью —
   отдельная задача с пересборкой preview/report/baseline.
4. **Тесты сверх буквы §7, изменённые по факту:** `test_ENV31.py` (l04 interact c35→c42),
   `test_VIS06.py`/`test_VIS07.py` (превью/фингерпринт l04 через `_facts`, baseline `after` допускает
   `VIS-26`, allowlist-узлы в `GUARD_ALLOWED`), ENV-42a индексы 04 в `test_AI_core_untouched.py`
   (62/63→78/79 — в §7 не названо, но без этого страж красный), report-регэкспы VIS-16/17 `VIS-26-XX`
   (дефис, не подчёркивание — прежний латентный баг), `tests/_facts.py`.
5. **Среда Windows:** `.venv-tests` Python в этой сессии не имеет доступа к docker-пайпу
   (`docker inspect … permission denied`), поэтому Docker-verify узлы гонялись системным Python 3.13 с
   `PYTHONPATH` venv-site-packages — 31 passed; AI-core env-тесты требуют короткий TEMP (`C:\v26t`) из-за
   MAX_PATH (иначе `shutil.Error` WinError 3); `test_B12a.py` — известные 11 env-падений (cp1251 stdout при
   `python -I`, как в отчёте пакета 3); Q16 whitelist-тест требует `PYTHONUTF8=1`. Всё это — окружение, не
   код пакета 4.
6. Порт 8010 не занят (проверено `Get-CimInstance Win32_Process` — только два чужих http.server 8765 на
   `site_build`, их не трогал); `site_out/vis26-04*`, `site_out/v26t`, `C:\v26t` — ignored/временные.


## 9. Круг 2 — FIX по отчёту тестера `cd77bd2` (уточнение формана №2 `4eac348`)

> Разделы 1–8 выше — история круга 1. В части «`reports/viz-figures.json` и `preview.html` байт-в-байт базе»,
> «нормализация имён l04 в `_facts.py`» и «тесты `test_VIS06.py`/`test_VIS07.py` изменены» они устарели:
> по уточнению №2 отчёт и preview пересобраны, нормализация и правки VIS06/07 откачены (см. ниже).

**Коммит реализации:** `04aa565` «VIS-26: пакет 4, круг 2 — preview/report пересобраны по новому манифесту; нормализация _facts откачена; ENV31 ратифицирован»; финальная правка `tests/test_VIS08a.py` (возврат строки fingerprint-детектора к базовой) и этот раздел — следующим коммитом темы `VIS-26: пакет 4, круг 2`.

### Что сделано

1. **`reports/viz-figures.json` пересобран штатно** разрешённым точечным slow-прогоном:
   `python -m pytest tests/test_VIZ_figures.py -m slow -k report_rebuild -q` → `1 passed, 44 deselected in 1.14s` (системный Python 3.13; тест `test_inv_vis15_vis46_slow_report_rebuild_is_byte_identical` пишет `build_report()` в `reports/viz-figures.json`).
   - `fingerprint`: `c771bf7db41ab8e299c51e9a706c248ac18539949ff616e5f1bb44d619d33b51` → **`8b878a4b34bb915c6fcba4195a62123940be30bb9ae958aab417dd226e66caa8`** (строго `fingerprint_of(load_manifests())` по новым именам l04).
   - Diff отчёта от `92979cb` — ровно одна строка (`2 +-`, только `fingerprint`); `lessons`/`totals`/`violations`/`diagnostics`/`command`/`schema` не изменились: totals **212/206/6/35/400/25/1262**, aspect **141/375** (как и было), 23 занятия с фигурами.
   - sha256 отчёта: **`cbbe2ed3de0a388f8e7a4c10b9810e915d3e1b9445799ba3c4b091e072e4e36b`**.
   - `tests/fixtures/viz-figures-baseline.json` **не изменён** (байт-в-байт `92979cb`; `after=VIS-26`, violations те же) — пересборка отчёта его не трогает.
2. **`figures/viz/preview.html` пересобран штатным генератором** `python figures/viz/build_preview.py` → `figures/viz/preview.html: 25232 байт, 77 пар light/dark`.
   - l04 static: ссылки `../l04/c8-light.svg`/`c8-dark.svg`, `c60-*`, `c97-*`; старых `c7-*`/`c49-*`/`c75-*` нет; `alt`/`figcaption` — c8/c60/c97; diff 18 строк (9 пар light/dark + подписи).
   - sha256 preview: **`d19993bcdfb74d4e0a1f10a78f35600e6da8dbea44c5bbd1500ae7d07adb829d`**.
   - **сырой** (без нормализации) `test_VIS06.preview_problems(preview_text, figures/viz, preview_manifests())` = **0** (было 14); закреплено в `test_VIS26_04.py` (VIS-194.04: raw-вызов + sha + наличие c8/c60/c97 и отсутствие c7).
3. **Нормализация имён l04 откачена**: `tests/_facts.py`, `tests/test_VIS06.py`, `tests/test_VIS07.py` восстановлены из `92979cb` (diff по ним к базе пуст); helper'ы `preview_text_normalized`/`preview_render_normalized`/`_l04_base_manifest` удалены, `_facts.report_fingerprint()` снова строгий `viz.fingerprint_of(viz.load_manifests())`. Проверки превью в VIS06/07/08a/16/17/20/22/25/09f снова строгие: `preview == mod.render()`, `preview_problems(raw_html)`; fingerprint — `viz.fingerprint_of(manifests)`.
4. **Тесты, использовавшие нормализацию, переведены на строгие проверки** (в рамках уже разрешённых §7/§8 узлов):
   - `test_VIS26.py`: `_viz_fp(viz)` = `viz.fingerprint_of(viz.load_manifests())`; `_norm_l04_for_fp` остался только для сверки содержимого манифеста l04 с базовым (не для fingerprint/preview).
   - `test_VIS26_04.py`: константы `REPORT_SHA`, `PREVIEW_SHA`, `REPORT_FP`; VIS-194.04/195.04 — sha отчёта/preview, ссылки c8/c60/c97, отсутствие c7, сырой `preview_problems == []`, `fingerprint == REPORT_FP`; `numbers.md` и baseline — по-прежнему байт-в-байт `PKG_BASE`; VIS-196.04 — `figures/viz/preview.html` разрешён (sha-пин), `ALLOWED_DIFF_RX` = §8 + ратифицированный `tests/test_ENV31.py` + `reports/viz-figures.json` + `figures/viz/preview.html`; `_facts`, `test_VIS06`, `test_VIS07` из whitelist убраны; `_norm_l04_for_fp`/`_UNSHIFT_CELL` из VIS26_04 удалены.
   - `test_VIS26_01.py`: превью-монкипатч удалён → `preview == prev_mod.render()`.
   - `test_VIS26_16.py`: report/preview — sha-пины (`cbbe2ed3…`/`d19993bc…`), fingerprint `8b878a4b…`; из ALLOWED убраны `_facts`, `test_VIS07` (`test_VIS06` оставлен — он законно изменён между `ebfae16` и `92979cb` пакетом 3); frozen: preview исключён по sha.
   - `test_VIS26_03.py`: то же; из ALLOWED убраны `_facts`, `test_VIS06`, `test_VIS07`; frozen: preview исключён по sha.
   - `test_VIS16.py`: `GUARD_ALLOWED` — убраны добавленные в круг 1 `fn:vis67_report_problems` и `fn:test_inv_vis96_detector_stale_report_or_preview_caught`; `ALLOWED_RX` — убраны `test_VIS27`/`test_VIS28`; превью-монкипатч удалён → `preview == mod.render()`.
   - `test_VIS17.py`: `ALLOWED_RX` без `test_VIS27`/`test_VIS28`; превью-монкипатч удалён; fingerprint — `m26._viz_fp` (строгий) == `_facts.report_fingerprint()` == report.
   - `test_VIS08a.py`: превью — raw; fingerprint-строки возвращены к базовым (`viz.fingerprint_of(manifests)`), функция-детектор VIS-96 снова совпадает с базой.
   - `test_VIS09f.py`, `test_VIS20.py`, `test_VIS22.py`, `test_VIS25.py`, `test_VIS27.py`: превью — `mod.render()` строго; VIS-27: baseline == `VIS26_POST`, report — sha-пин `cbbe2ed3…`, fingerprint `8b878a4b…`.
   - `docs/decisions/0048-slide-rules.md`, `tests/README.md` — факты круга 2 (report/preview пересобраны; нормализация откачена; ENV31 — единственное расширение §8).
5. **`tests/test_ENV31.py`** — оставлен как ратифицированное единственное расширение §8 (пин l04 interact c35→c42).

### Логи (последние строки)

- Пересборка отчёта: `1 passed, 44 deselected in 1.14s` (rc 0).
- Пересборка превью: `figures/viz/preview.html: 25232 байт, 77 пар light/dark` (rc 0).
- Сырой preview: `raw preview_problems: 0 []`.
- Дифф артефактов от `92979cb`: `figures/viz/preview.html | 18 +++++++++---------`, `reports/viz-figures.json | 2 +-`; `git diff --stat 92979cb -- tests/_facts.py tests/test_VIS06.py tests/test_VIS07.py` — пусто.
- Нативный набор круга 2 (venv, `TEMP=TMP=TMPDIR=site_out/v26t` (записываемый), `PYTHONUTF8=1`,
  `-m "not slow and not aggregator"`, без Docker-verify узлов): `test_VIS26/04/01/16/03`, `test_VIS06`,
  `test_VIS07`, `test_VIS27`, `test_VIS28`, `test_VIS18`, `test_VIS08a`, `test_VIS25`, `test_VIS20`,
  `test_VIS16`, `test_VIS17`, `test_VIS09f` →
  `2 failed, 190 passed, 10 deselected in 447.91s (0:07:27)`; падения: (1) `test_VIS18::test_vis158` —
  в момент прогона `reports/coder-VIS-26-04.md` был ещё untracked (этот раздел дописывался); после коммита
  отчёта `tests/test_VIS18.py::test_vis158_diff_within_spec_and_required_paths` → `1 passed` (совместный
  прогон с VIS-07: `1 failed, 1 passed in 0.80s`); (2) `test_VIS07::test_inv_vis67_report_baselines_preview_consistent`
  — см. «Расхождения». Граничные VIS-16/17/18/26_03/26_16/26_04 после отката VIS08a: `2 passed in 35.35s`
  (VIS16 148 + VIS17 153) и `5 passed` в наборе семи граничных.
- `tests/test_VIS06.py` превью-узлы (VIS-51): в общем наборе — passed (сырой preview, строгий `render()`).
- Docker-verify узлы (системный Python 3.13 + `PYTHONPATH=.venv-tests/Lib/site-packages`, TEMP=site_out/v26t):
  `test_VIS06.py` целиком + VIS-07 verify ×6 + VIS-08a `test_inv_vis95_build_verify` → `29 passed in 8.63s`.
- `tests/test_ENV01.py -m "not slow and not aggregator"`: `25 passed in 74.34s (0:01:14)`.
- `tests/test_AI_core_untouched.py -k vis26`: `2 passed, 85 deselected in 9.40s`.
- `tests/test_VIS08a.py -k "(vis95 or vis96 or vis99) and not build_verify"`: `6 passed, 20 deselected in 3.57s`.
- `tests/test_VIS25.py`, `tests/test_VIS20.py` — passed в общем наборе (fingerprint/preview строгие).
- `tests/test_VIS26_04.py` (включая Chrome-факты 04 и VIS-196.04) — passed в общем наборе (190 passed).
- `tests/test_VIZ_figures.py -m slow` запускался только `-k report_rebuild`; полный slow не гонялся.
- `git diff --stat 92979cb -- tests/_facts.py tests/test_VIS06.py tests/test_VIS07.py` — пусто (откат полный).

### Расхождения / что осталось

- **`test_VIS07.py::test_inv_vis67_report_baselines_preview_consistent` остаётся красным на базовой строке** `assert baseline.get('after') in {'VIS-02b', 'VIS-16', 'VIS-17', 'VIS-22'}`: в `tests/fixtures/viz-figures-baseline.json` `after == 'VIS-26'` (так уже в `92979cb`). Это латентный предсуществующий гвард (отмечен тестером в §6 отчёта `cd77bd2`), не связанный с нормализацией/превью: строгие проверки превью и fingerprint в VIS-07 теперь проходят. Круг 1 расширял множество допустимых `after` на `VIS-25`/`VIS-26`; по уточнению №2 `tests/test_VIS07.py` откачен полностью, строку не трогал. Нужно решение формана: отдельная фактическая правка (добавить `'VIS-26'` в допустимые `after`) или отдельная задача на `after` baseline. Это единственный красный узел в целевом наборе.
- **Среда:** `C:\v26t` в этой сессии оказался не на запись (`Permission denied` из Python) → `tempfile.gettempdir()` падает в cwd репозитория, и pytest-capture создаёт `tmpXXXXXXXX` в корне; boundary-тесты VIS-16/17/18, читающие `git ls-files --others`, видят их как untracked и краснеют (артефакт среды, не кода). С `TEMP=TMP=TMPDIR=site_out/v26t` (записываемый, ignored) всё зелёное. «Короткий TEMP» годен, только если он writable.
- Docker-verify узлы (VIS-06/07 verify, VIS-08a build_verify) — как и в круге 1: `.venv-tests` Python получает `docker inspect … permission denied`; системный Python 3.13 + `PYTHONPATH` venv site-packages → зелёные (см. лог).
- `test_VIZ_figures.py -m slow` запускался **только** точечный `-k report_rebuild` (разрешён уточнением №2); полный slow-набор не гонялся.

## 10. Круг 2 — после уточнения №3 (`52329f4`): узкая фактическая правка `test_VIS07`

**Коммит:** `VIS-26: пакет 4, круг 2 — test_VIS07 after-набор по факту (VIS-25/VIS-26)` (см. `git log --grep "after-набор по факту"`).

### Что сделано

1. `tests/test_VIS07.py` (единственная правка — строка-гвард `after` в `test_inv_vis67_report_baselines_preview_consistent`):
   `assert baseline.get('after') in {'VIS-02b', 'VIS-16', 'VIS-17', 'VIS-22', 'VIS-25', 'VIS-26'}, baseline.get('after')`
   + комментарий в теле функции. Набор расширен только фактическими значениями: в истории
   `tests/fixtures/viz-figures-baseline.json` `after` принимал `VIS-02b → VIS-16 → VIS-17 → VIS-22 → VIS-25 → VIS-26`
   (проверено `git log -p -- tests/fixtures/viz-figures-baseline.json | grep '"after"'`); `'VIS-27'`/`'VIS-28'` в
   истории/baseline не встречаются и не добавлялись; `'*'`/любого значения нет — проверка строгая (равенство одному из
   шести фактических значений). Это латентный предсуществующий красный гвард: на `92979cb` уже `after='VIS-26'`,
   а набор был из 4 значений.
2. `tests/test_VIS26_04.py` — `ALLOWED_DIFF_RX` VIS-196.04: `tests/test_VIS07.py` возвращён в §8-whitelist с
   комментарием (ратифицировано уточнением №3; второе и последнее расширение §8 — вместе с `tests/test_ENV31.py`).
3. `tests/test_VIS26_03.py`, `tests/test_VIS26_16.py` — `tests/test_VIS07.py` добавлен в их собственные
   allowlist (дифф от их PKG_BASE теперь включает VIS07; не §8, а внутренние списки границ).
4. `tests/_facts.py`, `tests/test_VIS06.py` остаются откаченными к `92979cb`; нормализации нет.

### Логи

- Нативный набор (venv, `TEMP=TMP=TMPDIR=site_out/v26t`, `PYTHONUTF8=1`, `-m "not slow and not aggregator"`,
  без Docker-verify узлов): `tests/test_VIS07.py`, `tests/test_VIS26_04.py`, `tests/test_VIS18.py`,
  `tests/test_VIS16.py`, `tests/test_VIS17.py`, `tests/test_VIS27.py`, `tests/test_VIS28.py`, `tests/test_VIS06.py` →
  `115 passed, 9 deselected in 165.90s (0:02:45)` (rc 0). В том числе `test_VIS07::test_inv_vis67_report_baselines_preview_consistent`
  — passed; VIS-196.04 (whitelist с `tests/test_VIS07.py`), VIS-16/17/18 границы — passed.
- Docker-verify узлы (системный Python 3.13 + `PYTHONPATH=.venv-tests/Lib/site-packages`, TEMP=site_out/v26t):
  `tests/test_VIS06.py::test_inv_vis17_verify_ok_without_rerun` (3 параметра),
  `tests/test_VIS07.py::test_inv_vis21_verify_interact_budgets` (3), `tests/test_VIS07.py::test_inv_vis65_verify_manifest_ok` (3) →
  `9 passed in 2.13s` (rc 0). Итого `tests/test_VIS07.py` целиком (non-slow + verify) — зелёный.
- `git diff --stat 92979cb -- tests/_facts.py tests/test_VIS06.py` — пусто; `tests/test_VIS07.py` от базовой версии
  отличается только гвардом `after` (набор из 6 фактических значений) и комментарием в той же функции.
