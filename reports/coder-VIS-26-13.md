# Кодер · VIS-26, пакет 13 — лекция 13 «Байесовские A/B тесты»

**База:** `main`, HEAD `548e5108`. **Спека:** [specs/VIS-26-13.md](../specs/VIS-26-13.md).
**Роль:** кодер (архитектор/кодер/тестер/ревьюер этой сессии — один агент, без под-агентов).

## 1. Что сделано

### 1.1 Ноутбук 13

`1. Дизайн и анализ экспериментов/13. Байесовские AB тесты/lecture.ipynb` — только аддитивные изменения (JSON-модель,
`indent=2`, `ensure_ascii=False`, `\n` — round-trip байтный):

- существующие **80** ячеек байт-в-байт (source/outputs/execution_count/id/прочие metadata), кроме аддитивного
  `metadata.slideshow = {"slide_type": "slide"}` у **10** ячеек: `gen000`, `b10c-intro`, `Hr6eDSs3qLdI`, `C95Wjq5hq-v5`,
  `m5Z0QuMaq6Tv`, `UdoGVeIiqTCy`, `3b1HGJo8sUrg`, `OyRWZ8KUskGw`, `r9WE-DCHsZyO`, `KWbIeyEDKbE0`; source не менялся;
- вставлено **17 новых markdown-ячеек** `vis26-13-*` (только slides-only: `metadata.slideshow = {"slide_type": ...,
  "only": true}`, без top-level `id`, без ATX): 9 `slide` (`vis26-13-case`, `-pymc-results`, `-priors`, `-aa-real`,
  `-exact-pvalue`, `-peeking`, `-loss`, `-revenue`, `-conclusion`) + 8 `fragment` (`-two-questions`, `-bayes`, `-pymc`,
  `-decision`, `-conv`, `-revenue-model`, `-abc`, `-compare`) — дословно по §4.2 спеки;
- якоря: each сразу после своего `after` (§4.1); `l13-sources` остаётся последней, `vis26-13-conclusion` — предпоследней.

Итог: 80 → **97** ячеек; меток 0 → **27** (19 slide + 8 fragment); slides-only **17**; deck 22 auto/draft →
**19** marked/draft=false (**2 title + 17 text + 0 columns + 0 hero**); 5 уникальных `section`; фрагментов 8;
`figures == 0` на всех слайдах; `layout_error` нет. Чтение 13 не меняется: **22** слайда, TOC **23** пункта
(H1 1 + H2 6 + H3 6 + H4 10; блоков H2/H3 **12** = 10 требуемых + 2 служ.: «Библиотеки» i=1, «Источники» i=96), digest
чтения `1e592f7348fc96a1483f82ed88c49f6bcd5ebff9ddcf07c6adcc4dd62fb8e10b` (80 видимых ячеек) совпадает с базой.
Групп ENV-06 — 0.

### 1.2 Покрытие TOC (10/10)

9 блоков — существующими заголовочными ячейками (`b10c-intro`, `Hr6eDSs3qLdI`, `C95Wjq5hq-v5`, `m5Z0QuMaq6Tv`,
`UdoGVeIiqTCy`, `3b1HGJo8sUrg`, `OyRWZ8KUskGw`, `r9WE-DCHsZyO`, `KWbIeyEDKbE0`; 8 из них с fragment-тезисами,
один solo title «Байесовская статистика»); «Заключение» (`ee2jHH8MKbfc`, ATX не в первой строке) — bold-лидом нового
md-слайда `vis26-13-conclusion` (`title`). Алиасы не нужны. Служебные `gen001`, `l13-sources`, все H4 и все
code/фигурные/interact-ячейки в колоду не входят.

### 1.3 Перевыгонка l13 (Docker, системный Python 3.13)

`TEMP=C:\v2613t`, `PYTHONUTF8=1`, `python figures/build.py --lesson 13` → `figures: 17 light + 17 dark`,
`interact: ok 1 (19 кадров)`; `--verify` → `verify l13: key 4fa6cd63… OK`.

Дифф манифеста `figures/l13/manifest.json`: только `notebook_sha256`, `cache_key`, тайминги единственного `interact`
(`gen015`, `t_first`/`t_frames`).
- `notebook_sha256` 13: `d3811c13dd0673dadd25a6eba6a5d973b0b01c5f65d35ed7c9bd90ee29a21802` →
  **`eb8c08e79355da9972fb93181afd7090d8f2b1569a9d8f663d3f5f92bb69b30c`**;
- `cache_key` 13: `842d9c7eb3bca1123a86dd81c33c6bd8f01633c7da5a4c5858e3709091ca2077` →
  **`4fa6cd639864dacc2de4eb7e94f3a7ec6f034dbf6dfa69f45820a17a2ba5e29f`**;
- `figures` (17 записей) и `_strip_t(interact)` равны базе; `tool_sha256` `732dc7b6…1458`, `requirements_sha256`
  `cc94c7c2…c008`, `docker_image_id` `sha256:b42878a2…e905` — прежние; 34 static-файла (17 пар), 19 plotly-кадров + ref,
  `numbers.md`, `reports/viz-figures.json` (`2e74d426…e9f7`), baseline (`b4bd6b8c…07f`), preview (`c1191e8b…4a51`) —
  байт-в-байт `548e5108`; fingerprint `e65132cd…dc6e`, `preview_problems == []`. VIS-21/VIS-23 (тёмная тема/интерактив
  13) не задеты.

### 1.4 Тесты, слой, ADR, README

- новый `tests/test_VIS26_13.py` — VIS-193.13…196.13 (покрытие 10/10, тексты/композиция/числа/манифест, Chrome-замер,
  производство/слой, границы/неослабление, детекторы-мутанты);
- `tests/test_VIS26.py` — `VIS26_DONE['13']='VIS-26'`, `'13'` убран из `VIS26_DEBT` (**5 лекций / 78 блоков**), факты 13
  (12 блоков / 10 треб. / TOC 23 / 19 слайдов / 97 ячеек), `heroes['13']==[]`, ADR 29/22, keys 12, 147/191, changed_lec +13;
- `tests/test_AI_core_untouched.py` — слой VIS-26: +10 marks и +17 new у 13, keys 12, 147/191, guard-литералы (slide 130,
  md 188, code 3, пересечение ADR_CORE {'03','07','12'}, допуск +'13'); записи 13 адресуются `metadata.id`;
- `tests/test_VIS30.py` — `ONLY['13']=17`, `MARKS['13']=27`, корпус 512/**492**/**2007**/**438**/**236**, layouts
  **135/321/17/19**, героев 19, DONE 12, DEBT 78/5, слой 147/191, ADR 29/22, `want_lec`/skip-list +l13;
- `tests/test_VIS26_01/16/03/04/05/06/07/09/10/12.py` — точечные ре-бейзлайны (keys, 147/191, ADR 29/22, DEBT 78,
  DONE 12, marks_by/new_by/types, whitelist/REBASE + пакет 13, changed_lec/manifest exceptions + l13);
- `tests/test_VIS09b/c/f.py` — 13 переведён в marked в списках пилотов/слоёв; VIS-80 keys/147/191 + 13 (10 меток/17 new);
  VIS-130 пересчитан по факту: stream 104→**95**, execute_result text/plain 52→**50**, только text/plain 1, HTML 83→**79** /
  51→**49**, `stream_l13 == []`; layouts 135/321/17/19;
- `tests/test_VIS11.py` — vis84_problems: текущие факты D3.1 = пакет 13 (97 ячеек, 27 меток, 17 новых md, 135/321/17/19,
  492, 5 секций, 147 меток, 191 новая ячейка); детекторы-мутанты — новые литералы;
- `tests/test_VIS16/17/18/21/23/24/27/28.py` — факты корпуса 492/2007/438/236, layouts 135/321/17/19, ADR 29/22,
  история 29, исключения манифеста l13, VIS-27 total_cells 2007, VIS-28 deck 492; VIS-09f f1/f2-факты — по IS-130;
- ADR: 0047 рев. **29** (D8-абзац пакета 13, история 29, шапка/инварианты), 0034 рев. **22** (пункт 25, текущий блок
  D3.1 пакета 13, прежний — исторический), 0048 — подраздел «VIS-26, пакет 13», 0049 — дополнение;
- `tests/README.md` — раздел «VIS-26, пакет 13 (лекция 13)»;
- отчёты `reports/{coder,tester,reviewer}-VIS-26-13.md`, `reports/cycles/VIS-26-13-round-1.json`;
- Allowlist `tests/allowlist_registry.py` / `test_ENV01.py` — 506 строк без изменений (ноутбук 13 покрыт `*`, манифест —
  `^figures/`, ADR/tests README — своими блоками).

## 2. Прогоны

См. `reports/tester-VIS-26-13.md`: пакетный тест — 5 passed; все `test_VIS26*.py` — зелёные (после ре-бейзлайна);
`test_AI_core_untouched.py` VIS-26 guard/negative — 2 passed; `test_VIS30.py` — зелёный; `test_VIS09b/c/f`,
`test_VIS11/16/17/18/21/23/24/27/28/29`, `test_ENV40/67/31/33/57c`, `ENV06 -k ENV16`, `ENV01 -k ENV01E` — зелёные.
Известные пре-существующие красные не чинились: `test_VIS09f::test_inv_vis134…` (site/build_site.py + nb12 — красный и
до пакета; в списке изменённых замороженных путей добавляется nb13), docker-тесты из `.venv-tests`; `test_VIS22::vis181`,
`test_VIS25::vis191`, `test_VIS28::vis199_l02_cell36_dom`/детектор — не запускались/не чинились; `test_VIS09e` самостраж
`VIS26_12_BASE` (добавлено пакетом 12, вне allowlist VIS-09e) — пре-существующий красный, не трогался.

## 3. Границы

Не тронуты: другие ноутбуки/практики; существующий source/outputs/id/metadata 80 ячеек 13 (кроме 10 меток);
`course_viz`, `env`, `design`, `site`, `data`, тулчейн фигур, чужие манифесты/SVG; specs других задач; бэклог/PROGRESS;
allowlist_registry/test_ENV01. `tests/_facts.py` не менялся. Полный набор/Docker-тесты/`test_VIZ_figures -m slow` не
запускались.
