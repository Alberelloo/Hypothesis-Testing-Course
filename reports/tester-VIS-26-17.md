# Тестер · VIS-26, пакет 17 — лекция 17 «A/B-тесты в компаниях»

**Спека:** [specs/VIS-26-17.md](../specs/VIS-26-17.md). **Тест:** [tests/test_VIS26_17.py](../tests/test_VIS26_17.py).
**Инварианты:** VIS-193.17…VIS-196.17.

## 1. Логи

- `tests/test_VIS26_17.py -q` — **6 passed** (VIS-193.17 покрытие/колода; VIS-194.17 тексты/композиция/манифест;
  Chrome-замер 39 слайдов 1280×900; VIS-195.17 производство/слой/ADR; VIS-196.17 границы; VIS-195.17 digest чтения).
- Все `tests/test_VIS26*.py -q -m "not slow and not aggregator"` — см. `reports/cycles/VIS-26-17-round-1.json`
  (`checks.master_and_packages`); мастер + 16 пакетных файлов.
- `tests/test_AI_core_untouched.py -q -k "vis26 or vis30 or vis25 or vis09"` (TEMP=`C:\v2617t`) — см. цикл.
- `tests/test_VIS09b/c/d/e/f.py`, `test_VIS11/13/16/17/18/19/20/21/22/23/24/25/27/28/08a.py`, `test_VIS136.py`,
  `test_ENV06/31/33/40/57c/67.py` — прогоны после финального состояния, см. цикл и раздел 3.
- `SITE_BUILD_DIR=site_out/vis26-17-build python site/build_site.py` — rc 0, `env: lessons 24, slides 512`.
- `python figures/build.py --lesson 17 --verify` (Docker, системный Python 3.13, TEMP=`C:\v2617t`) — `verify l17:
  key 9727e6064eee… OK`.

Известные пре-существующие красные не чинились: `test_VIS09f::test_inv_vis134…`, `test_VIS09e` self-guard
`var:VIS26_12_BASE`, docker-тесты из `.venv-tests` (VIS06/07/08a::vis95), `test_VIS22::test_vis181_browser_figures_and_screenshots`,
`test_VIS25::test_vis191_freshness_and_browser`, `test_VIS28::test_vis199_l02_cell36_dom` и детектор,
B05/B13_P5/ENV34e_b (среда), 2 env-падения полного AI_core.

## 2. Покрытие каждого инварианта

- **VIS-193.17:** TOC 17 — 28 пунктов (H1 1 + H2 15 + H3 12; 27 блоков H2/H3 = 24 требуемых + 3 служ.:
  «Библиотеки» i=1, «Конец первой пары» i=71, «Источники» i=107); `_blocks == 27`, `_required == 24`,
  `COVER_SLIDES == [1,2,4,7,9,12,15,17,19,20,21,23,24,25,27,28,31,32,33,34,35,36,37,38]`; колода marked/draft=false,
  39 слайдов (7 title + 32 text + 0 hero), 11 секций, титул 0 == H1; служебные `cell-001`/`b15-session-break`/`l17-sources`,
  длинные H2 `cell-059/060/061`, H3-ячейки, code и фигурные — вне колоды; `figures == 0` у всех слайдов;
  алиас «Проверять все пары?» → слайд 17 (якоря «Проверять все пары», «порог»); `_vis26_problems == []`,
  `_vis193_17_problems == []`. Детекторы-мутанты: пропажа слайда (мастер ловит 9 и 38; пакет — все 39),
  переименование title/section, ATX → TOC 28 блоков, метка служебной / длинной / фигурной code-ячейки → 40
  слайдов, снятие метки → 38, перестановка `vis26-17-gray` — красные.
- **VIS-194.17:** 108 ячеек, 108 уникальных id, 43 метки (39 slide + 4 fragment; 11 существующих + 32 новых md);
  `SPEC_SHA`/`NEW_MD_TC`/`AFTER`/`LEADS`/`NEW_KINDS` совпадают с §4; пунктов 3–5, без ATX, только
  `{cell_type, metadata, source}` без top-level id, `only == True` у всех 32; `NUM_SOURCES` — 105 токенов,
  все подтверждены source+outputs базовых ячеек, лишних нет; манифест l17: 19 figures / 0 interact, diff ровно
  `cache_key`, `notebook_sha256`, фигуры/numbers/report/baseline/preview байт-в-байт `4349ab1d`; report totals
  212/206/6/35/400/25/1262, aspect 140/375.
  Chrome: 39 слайдов, `over == []`, `FILL_DEBT_17` — 29 слайдов (min 0.245, слайд 31), `SHRUNK_OK_17 ==
  {1:'28px',21:'28px',32:'24px'}`, `SHRUNK_TITLE_17 == {1:'44px',21:'44px',32:'40px'}`, minNonScript 20,
  bodyClientWidth 1824, dots 39, «N / 39», `blockText == section`. Детекторы: подмена числа/пункта/ATX/лишняя
  или снятая метка/сдвиг якоря/чужая sha — красные.
- **VIS-195.17:** 108 ячеек/43 метки; слой VIS-26: keys 16, `cells == {}`, marks 191 (+11 у 17, slide), new 303
  (+32 md у 17; 300 md + 3 code), `_pinned_vis26_layer_errors == []`; манифест l17: `notebook_sha256 == sha(nb)`
  `ef9125bb…`, `cache_key == 9727e606…`, tool/requirements/docker прежние, `--verify` пуст; ADR 0047 рев. 34,
  0034 рев. 27, 0048 + «VIS-26, пакет 17»; allowlist 506; `tests/README.md` обновлён. Детекторы: подмена sha
  тезиса/записи слоя/манифеста/ревизии — красные; digest чтения 17 == `bb8a46fb…` (76 видимых ячеек, 23 слайда).
- **VIS-196.17:** дифф от `4349ab1d` ⊆ ALLOWED_DIFF_RX; тронут только ноутбук 17; 76 существующих ячеек
  (cell_type/source/outputs/execution_count/id) байт-в-байт, metadata байт-в-байт кроме slideshow у 11 (все slide);
  32 новых md — ровно `{cell_type, metadata{id, slideshow}, source}`; `l17-sources` последняя, `b17c-infra`
  предпоследняя; TOC 28/чтение 23, групп 7 (как в базе); figures/l17 — только manifest.json; замороженные области
  пусты; assert’ы ре-бейзлайн-узлов не уменьшены; слой и мастер не ослаблены; `_vis26_problems` не ослаблен.
- **Неослабление:** в мутантах сохранены все детекторы мастера и пакетов; `assert`-счётчики ре-бейзлайн-узлов не
  уменьшались (VIS-196.17); мастер по-прежнему требует 0 непокрытых у DONE; после пакета 17 `VIS26_DEBT == {}`
  (17/17 лекций; DEBT-мутант с 23 блоками ловится). Детектор долга переписан под пустой долг, не ослаблен.

## 3. Точечные прогоны зависимых узлов

- `test_VIS09b/c/d/e/f`, `test_VIS11`, `test_VIS13`, `test_VIS16/17/18/19/20/21/22/23/24/25/27`, `test_ENV06/31/33/40/57c/67`:
  проверены после финального состояния; изменения — только факты (корпус 512/515/2119/594/348, layouts
  112/382/2/19, слой 191/303, ADR 34/27, VIS-130: 84/28/36/27, stream_l17 == []).
- `test_VIS17::test_vis158` и `test_VIS18::test_vis158` (дифф от старой базы) зеленеют после коммита пакета —
  они считают незакоммиченное рабочее дерево; финальная проверка после коммита.
- `test_VIS136`: холодный/тёплый пути и два поведенческих детектора переведены на синтетического свидетеля
  (слайд 12 = прежний auto-слайд чтения l17[7], 24 ячейки, 10741 знак `cell-031`; DOM-id `cell-39`); 9 passed.
- `test_VIS28` — известные пре-существующие `test_vis199_l02_cell36_dom` и детектор не чинились.
- `test_VIS22`, `test_VIS25`, `test_VIS08a`, `test_VIS07` — известные пре-существующие/средовые красные
  (браузерные узлы, docker) не чинились; структурные узлы зелёные.
