# Кодер · VIS-26, пакет 12 — лекция 12 «Кластерные A/B-тесты» (ядро ADR_CORE)

**База:** `main`, HEAD `d6ad7512`. **Спека:** [specs/VIS-26-12.md](../specs/VIS-26-12.md).
**Роль:** кодер (в этой сессии роли архитектора/кодера/тестера/ревьюера исполнены одним агентом без под-агентов).

## 1. Что сделано

### 1.1 Ноутбук 12

`1. Дизайн и анализ экспериментов/12. Кластерные AB тесты/lecture.ipynb` — только аддитивные изменения (JSON-модель,
`indent=2`, `ensure_ascii=False`, `\n` — формат файла сохранён, round-trip побайтный):

- существующие **72** ячейки байт-в-байт (source/outputs/execution_count/id/прочие metadata), кроме аддитивного
  `metadata.slideshow = {"slide_type": "slide"}` у **8** ячеек: `gen000` (титул), `gen003`, `gen006`, `gen012`,
  `gen021`, `gen032`, `gen037`, `gen049`; ядро ADR_CORE — source не менялся ни на байт;
- вставлено **9 новых markdown-ячеек** `vis26-12-*` (только slides-only: `metadata.slideshow = {"slide_type": ...,
  "only": true}`, без top-level `id`, без ATX): 6 `slide` (`vis26-12-power`, `vis26-12-estimand`, `vis26-12-analyze`,
  `vis26-12-residual`, `vis26-12-placebo`, `vis26-12-avito`) + 3 `fragment` (`vis26-12-why`, `vis26-12-naive`,
  `vis26-12-schools`) — дословно по §4.2 спеки;
- якоря: `why` после `gen003`; `naive` после `gen012`; `power` после `gen014`; `estimand` после `gen018`;
  `analyze` после `gen025`; `schools` после `gen032`; `residual` после `gen045`; `placebo` после `gen055`;
  `avito` после `gen057`; `l12-sources` остаётся последней, `vis26-12-avito` — предпоследней.

Итог: 72 → **81** ячейка; меток 0 → **17** (14 slide + 3 fragment); slides-only **9**; deck 12 auto/draft →
**14** marked/draft=false (**5 title + 9 text + 0 columns + 0 hero**); 7 уникальных `section`; фрагментов 3;
`figures == 0` на всех слайдах; `layout_error` нет. Чтение 12 не меняется: **12** слайдов, TOC **18** пунктов
(H1 1 + H2 11 + H3 6; блоков H2/H3 **17** = 13 требуемых + 4 служ.: «Библиотеки» i=1, «Функция: …» i=34,
«Конец первой пары» i=40, «Источники» i=71), digest чтения
`52ef5db463cda6374381f636b4c71f0c0a7140117aa4bde96a8f5d53c8669a05` (72 видимых ячейки) совпадает с базой.
Групп ENV-06 — 2 (g1 [40,41,42], g2 [64,65]).

### 1.2 Покрытие TOC (13/13)

7 блоков — существующими заголовочными ячейками (solo title-слайды 2, 6, 9, 11; `gen003`/`gen032` с fragment,
H3 `gen012` с fragment); 6 блоков, у которых ATX стоит не в первой строке (`gen014`, `gen018`, `gen025`, `gen045`,
`gen055`, `gen057`), — новыми md-слайдами с bold-лидом = текстом блока (`title`). Их `section` наследует предыдущий
H2-якорь: слайды 5 и 7 — «Цена кластеризации: ICC и эффект дизайна» / «Как рандомизировать»; секции 3–5 —
«Цена кластеризации…», 7 — «Как рандомизировать», 10 — «Сценарий: интерференция…», 12–13 —
«Сценарий: геоэксперименты». Служебные `gen001`/`b14-func-md`/`b15-session-break`/`l12-sources` и все
code/фигурные/interact в колоду не входят. Алиасы не нужны.

### 1.3 Перевыгонка l12 (Docker, системный Python 3.13)

`TEMP=C:\v2612t`, `PYTHONUTF8=1`, `python figures/build.py --lesson 12` → `figures: 14 light + 14 dark`,
`interact: ok 5 (100 кадров)`; `--verify` → `verify l12: key eb1f9735f724… OK`.

Дифф манифеста `figures/l12/manifest.json`: только `notebook_sha256`, `cache_key`, тайминги 5 `interact`.
- `notebook_sha256` 12: `e49049b1dcf8af623d9482367197ce54cc2191d3cfe316813031d44080490988` →
  **`baf0cb9377d837f84aa2c4515385ceb6b2137c48a6e87578a4ac4e11d9e42494`**;
- `cache_key` 12: `704770ac57f2a17dce1abe3c350e90cfed99e45f4b121f7ca6e1010bf566340a` →
  **`eb1f9735f7241a97e28693a238511613f62cb5eeb3980a9e8303a3d5cb3ed378`**;
- `figures` (14 записей) и `_strip_t(interact)` (5 наборов, 100 plotly-кадров + 5 ref) равны базе; `tool_sha256`
  `732dc7b6…1458`, `requirements_sha256` `cc94c7c2…c008`, `docker_image_id` `sha256:b42878a2…e905` — прежние;
  все 28 static-файлов (14 пар), 100 plotly-кадров + 5 ref, `numbers.md`, `reports/viz-figures.json`
  (`2e74d426…e9f7`), baseline (`b4bd6b8c…07f`), preview (`c1191e8b…4a51`) — байт-в-байт `d6ad7512`;
  fingerprint `e65132cd…dc6e`, `preview_problems == []`. VIS-21/VIS-23 (тёмная тема/интерактив 12) не задеты.

### 1.4 Тесты, слой, ADR, README

- новый `tests/test_VIS26_12.py` — VIS-193.12…196.12 (покрытие 13/13, тексты/композиция/числа/манифест, Chrome-замер,
  производство/слой, границы/неослабление, детекторы-мутанты);
- `tests/test_VIS26.py` — `VIS26_DONE['12']='VIS-26'`, `'12'` убран из `VIS26_DEBT` (**6 лекций / 88 блоков**),
  факты 12 (17 блоков / 13 треб. / TOC 18 / 14 слайдов / 81 ячейка), `heroes['12']==[]`, ADR 28/21, keys 11, 137/174,
  детекторы 12;
- `tests/test_AI_core_untouched.py` — слой VIS-26: +8 marks и +9 new у 12 (marks — по top-level id `cell-NNN` ячеек
  12, new — после якорей `cell-NNN`), keys 11, 137/174, пересечение `ADR_CORE` — {'03','07','12'}, допуск
  `CORE_KEYS | {'16','09','10','12'}`; guard/negative-детекторы 12;
- `tests/test_VIS30.py` — `ONLY['12']=9`, `MARKS['12']=17`, корпус 512/**495**/**1990**/**411**/**219**,
  layouts **143/312/21/19**, героев 19, DONE 11, DEBT 88/6, слой 137/174, ADR 28/21, `want_lec`/skip-list +l12;
- `tests/test_VIS26_01/16/03/04/05/06/07/09/10.py` — точечные ре-бейзлайны (keys, 137/174, ADR 28/21, DEBT 88,
  DONE 11, marks_by/new_by/types, whitelist/REBASE + пакет 12, changed_lec/manifest exceptions + l12);
- `tests/test_VIS09b/c/f.py` — 12 переведён в marked в списках пилотов/слоёв; VIS-130 пересчитан по факту:
  stream 104 (−6), execute_result text/plain 52 (−6), только text/plain 1, HTML 83/51 (−10/−6), `stream_l12 == []`;
- `tests/test_VIS09c.py` — VIS-33: ядро 12 допускается ровно в зарегистрированном состоянии слоя VIS-26
  (база — `d6ad7512`, 72 ячейки); VIS-77: l12 marked; VIS-80: keys/137/174 + 12 — ADR_CORE;
- `tests/test_VIS11.py` — vis84_problems: текущие факты D3.1 = пакет 12 (81 ячейка, 17 меток, 9 новых md,
  143/312/21/19, 495, 7 секций, 137/174, ядро); vis85 — rev 28; детекторы-мутанты — новые литералы;
- `tests/test_VIS13/16/17/18/19/20/21/22/23/24/25/27/28/08a` — факты корпуса (495, 1990, 411, 219,
  layouts 143/312/21/19), ADR-ревизии 28/21, история 28, исключения манифеста l12 в чужих слоях, VIS-27: l12 вне
  VIS-27 (ядро), VIS-130 факты (104/52/1, 83/51), changed_fig + l12 manifest; `test_VIS08a` — блок 12 (17 меток,
  9 only); `test_ENV31` — индексы ячеек 12 после вставок (gen015→18, gen017→20);
- ADR: 0047 рев. **28** (D8-абзац пакета 12, история 28, шапка/инварианты), 0034 рев. **21** (пункт 24, текущий
  блок D3.1 пакета 12, прежний — исторический), 0048 — подраздел «VIS-26, пакет 12», 0049 — дополнение;
- `tests/README.md` — раздел «VIS-26, пакет 12 (лекция 12)»;
- отчёты `reports/{coder,tester,reviewer}-VIS-26-12.md`, `reports/cycles/VIS-26-12-round-1.json`.
- Allowlist `tests/allowlist_registry.py` / `test_ENV01.py` — 506 строк без изменений (ноутбук 12 покрыт
  `1[0-7]`, манифест — `^figures/`, ADR/tests README — своими блоками).

## 2. Прогоны

См. `reports/tester-VIS-26-12.md`: пакетный тест — 5 passed; все `test_VIS26*.py` — зеленые; `test_AI_core_untouched.py
-k "vis26 or vis30 or vis25 or vis09"` — 6 passed; каскад — после точечных ре-бейзлайнов; известные пре-существующие
красные не чинились (VIS09f::vis134, VIS22::vis181_browser, VIS25::vis191, VIS28::vis199_l02_cell36_dom,
docker-тесты из .venv-tests).

## 3. Границы

Не тронуты: другие ноутбуки/практики; существующий source/outputs/id/metadata 72 ячеек 12 (кроме 8 меток);
`course_viz`, `env`, `design`, `site`, `data`, тулчейн фигур, чужие манифесты/SVG; specs других задач; бэклог/PROGRESS;
allowlist_registry/test_ENV01. `tests/_facts.py` не менялся. Полный набор/Docker-тесты/`test_VIZ_figures -m slow` не
запускались.
