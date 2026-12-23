# Кодер · VIS-26, пакет 14 — лекция 14 «Многорукие бандиты (MAB)»

**База:** `main`, HEAD `0f78e224`. **Спека:** [specs/VIS-26-14.md](../specs/VIS-26-14.md).
**Роль:** кодер (архитектор/кодер/тестер/ревьюер этой сессии — один агент, без под-агентов).

## 1. Что сделано

### 1.1 Ноутбук 14

`1. Дизайн и анализ экспериментов/14. Многорукие бандиты (MAB)/lecture.ipynb` — только аддитивные изменения (JSON-модель,
`indent=2`, `ensure_ascii=False`, `\n` — round-trip байтный):

- существующие **39** ячеек байт-в-байт (source/outputs/execution_count/id/прочие metadata), кроме аддитивного
  `metadata.slideshow = {"slide_type": "slide"}` у **11** ячеек: `gen000`, `5NashuOx0qZZ`, `FyLlaSNjhCtw`,
  `CdUUENayqGNp`, `9w9H6L0whC4X`, `WyTuXKPPhC8D`, `0gAEv2zfhTI9`, `GkBgRkVmhWX4`, `i0Xctz31hbz_`, `yuhlaBv0D8j7`,
  `gen032`; source не менялся;
- вставлено **18 новых markdown-ячеек** `vis26-14-*` (только slides-only: `metadata.slideshow = {"slide_type": ...,
  "only": true}`, без top-level `id`, без ATX): 8 `slide` (`vis26-14-regret`, `-ucb1`, `-far-arms`, `-close-arms`,
  `-interactive`, `-ab-results`, `-adaptive`, `-conclusion`) + 10 `fragment` (`-ab`, `-explore`, `-formal`, `-strategies`,
  `-eps`, `-softmax`, `-ucb`, `-thompson`, `-sim`, `-ab-vs-bandit`) — дословно по §4.2 спеки;
- якоря: каждая сразу после своего `after` (§4.1); `l14-sources` остаётся последней, `vis26-14-conclusion` — предпоследней.

Итог: 39 → **57** ячеек; меток 0 → **29** (19 slide + 10 fragment); slides-only **18**; deck 15 auto/draft →
**19** marked/draft=false (**1 title + 18 text + 0 columns + 0 hero**); 7 уникальных `section`; фрагментов 10;
`figures == 0` на всех слайдах; `layout_error` нет. Чтение 14 не меняется: **15** слайдов, TOC **16** пунктов
(H1 1 + H2 8 + H3 5 + H4 2; блоков H2/H3 **13** = 11 требуемых + 2 служ.: «Библиотеки» i=1, «Источники» i=56), digest
чтения `e8db9efaa08932fae2ea6d0ec788e3e64de8c4c0acc2f87cbb714e6d3c97c849` (39 видимых ячеек) совпадает с базой.
Групп ENV-06 — 0.

### 1.2 Покрытие TOC (11/11)

10 блоков — существующими заголовочными ячейками (`5NashuOx0qZZ`, `FyLlaSNjhCtw`, `CdUUENayqGNp`, `9w9H6L0whC4X`,
`WyTuXKPPhC8D`, `0gAEv2zfhTI9`, `GkBgRkVmhWX4`, `i0Xctz31hbz_`, `yuhlaBv0D8j7`, `gen032`; 10 из них с fragment-тезисами);
«Заключение» (`gen037`, ATX не в первой строке) — bold-лидом нового md-слайда `vis26-14-conclusion` (`title`).
Алиасы не нужны. Служебные `gen001`, `l14-sources`, H4 (`gen024`, `gen027`) и все code/фигурные/interact-ячейки
в колоду не входят.

### 1.3 Перевыгонка l14 (Docker, системный Python 3.13)

`TEMP=C:\v2614t`, `PYTHONUTF8=1`, `py -3.13 figures/build.py --lesson 14` → `figures: 2 light + 2 dark`,
`interact: ok 1 (20 кадров)`; `--verify` → `verify l14: key 50e0e7f91d8a… OK`.

Дифф манифеста `figures/l14/manifest.json`: только `notebook_sha256`, `cache_key`, тайминги единственного `interact`
(`gen031`, `t_first`/`t_frames`).
- `notebook_sha256` 14: `d4e9c7198f3c24fabfe1eb4c39dea046ae4f4f2b16e0eb491ed673a66a53cd42` →
  **`e6eca51f10d04e3b2851982dbd08b890d26d3ea19fa704e3a2afccb104e912f6`**;
- `cache_key` 14: `afb64f13a99a0549d380b423f407ffce19d024beda3331848e9946fd0df322be` →
  **`50e0e7f91d8a445d0b5cf315e720ff1e185e72b93db2c73b33c434ff1c169147`**;
- `figures` (2 записи) и `_strip_t(interact)` равны базе; `tool_sha256` `732dc7b6…1458`, `requirements_sha256`
  `cc94c7c2…c008`, `docker_image_id` `sha256:b42878a2…e905` — прежние; 4 static-файла (2 пары), 40 SVG-кадров + ref,
  `numbers.md`, `reports/viz-figures.json` (`2e74d426…e9f7`), baseline (`b4bd6b8c…07f`), preview (`c1191e8b…4a51`) —
  байт-в-байт `0f78e224`; fingerprint `e65132cd…dc6e`, `preview_problems == []`.

### 1.4 Тесты, слой, ADR, README

- новый `tests/test_VIS26_14.py` — VIS-193.14…196.14 (покрытие 11/11, тексты/композиция/числа/манифест, Chrome-замер,
  производство/слой, границы/неослабление, детекторы-мутанты);
- `tests/test_VIS26.py` — `VIS26_DONE['14']='VIS-26'`, `'14'` убран из `VIS26_DEBT` (**4 лекции / 67 блоков**), факты 14
  (13 блоков / 11 треб. / TOC 16 / 19 слайдов / 57 ячеек), `heroes['14']==[]`, ADR 30/23, keys 13, 158/209, changed_lec +14;
- `tests/test_AI_core_untouched.py` — слой VIS-26: +11 marks и +18 new у 14, keys 13, 158/209, guard-литералы (slide 141,
  md 206, code 3, пересечение ADR_CORE {'03','07','12'}, допуск +'14'); записи 14 адресуются `metadata.id`;
- `tests/test_VIS30.py` — `ONLY['14']=18`, `MARKS['14']=29`, корпус 512/**496**/**2025**/**467**/**254**, layouts
  **132/329/16/19**, героев 19, DONE 13, DEBT 67/4, слой 158/209, ADR 30/23, `want_lec`/skip-list +l14;
- `tests/test_VIS26_01/16/03/04/05/06/07/09/10/12/13.py` — точечные ре-бейзлайны (keys, 158/209, ADR 30/23, DEBT 67,
  DONE 13, marks_by/new_by/types, whitelist/REBASE + пакет 14, changed_lec/manifest exceptions + l14);
- `tests/test_VIS09b/c/f.py` — 14 переведён в marked в списках пилотов/слоёв; VIS-80 keys/158/209 + 14 (11 меток/18 new);
  VIS-130 пересчитан по факту: stream 95→**94**, execute_result text/plain 50→**47**, только text/plain 1, HTML 79→**75** /
  49→**46**, `stream_l14 == []`; layouts 132/329/16/19;
- `tests/test_VIS11.py` — vis84_problems: текущие факты D3.1 = пакет 14 (57 ячеек, 29 меток, 18 новых md, 7 секций,
  132/329/16/19, 496, 158 меток, 209 новых ячеек); детекторы-мутанты — новые литералы;
- `tests/test_VIS16/17/18/19/20/21/22/23/24/25/27/28/08a.py` — факты корпуса 496/2025/467/254, layouts 132/329/16/19,
  ADR 30/23, история 30, исключения манифеста l13/l14, VIS-27 total_cells 2025, VIS-28 deck 496; VIS19/20/22/25
  (исторически не обновлённые пакетами 12/13) приведены к факту без ослабления; VIS08a — `'13'`/`'14'` в slideshow-ветке и
  блоки 13/14;
- ADR: 0047 рев. **30** (D8-абзац пакета 14, история 30, шапка/инварианты), 0034 рев. **23** (пункт 26, текущий блок
  D3.1 пакета 14, прежний — исторический), 0048 — подраздел «VIS-26, пакет 14», 0049 — дополнение;
- `tests/README.md` — раздел «VIS-26, пакет 14 (лекция 14)»;
- отчёты `reports/{coder,tester,reviewer}-VIS-26-14.md`, `reports/cycles/VIS-26-14-round-1.json`;
- Allowlist `tests/allowlist_registry.py` / `test_ENV01.py` — 506 строк без изменений (ноутбук 14 покрыт `1[0-7]`,
  манифест — `^figures/`, ADR/tests README — своими блоками).

## 2. Прогоны

См. `reports/tester-VIS-26-14.md`: пакетный тест — 5 passed; все `test_VIS26*.py` — зелёные (после ре-бейзлайна);
`test_AI_core_untouched.py` VIS-26 guard/negative — 6 passed; `test_VIS30.py` — зелёный; `test_VIS09b/c/f`,
`test_VIS11/13/16/17/18/19/20/21/23/24/27/28/29`, `test_ENV40/67/31/33/57c`, `ENV06 -k ENV16`, `ENV01 -k ENV01E` — зелёные
(кроме перечисленных пре-существующих красных). Известные пре-существующие красные не чинились: `test_VIS09f::test_inv_vis134…`
(site/build_site.py + nb12/13/14 — красный и до пакета), docker-тесты из `.venv-tests`; `test_VIS22::vis181_browser…`
(нет ignored скриншотов), `test_VIS25::vis191_freshness_and_browser` (нет ignored скриншотов), `test_VIS28::vis199_l02_cell36_dom`
и детектор — не чинились; `test_VIS09e` самостраж `VIS26_12_BASE` — пре-существующий красный, не трогался.

## 3. Границы

Не тронуты: другие ноутбуки/практики; существующий source/outputs/id/metadata 39 ячеек 14 (кроме 11 меток);
`course_viz`, `env`, `design`, `site`, `data`, тулчейн фигур, чужие манифесты/SVG; specs других задач; бэклог/PROGRESS;
allowlist_registry/test_ENV01. `tests/_facts.py` не менялся. Полный набор/Docker-тесты/`test_VIZ_figures -m slow` не
запускались.
