# Тестер · VIS-26, пакет 11 — лекция 11 «Switchback тестирование»

**Спека:** [specs/VIS-26-11.md](../specs/VIS-26-11.md). **Тест:** [tests/test_VIS26_11.py](../tests/test_VIS26_11.py).
**Инварианты:** VIS-193.11…VIS-196.11.

## 1. Логи

- `tests/test_VIS26_11.py -q` — **5 passed** (VIS-193.11 покрытие/колода; VIS-194.11 тексты/композиция/манифест;
  Chrome-замер 16 слайдов 1280×900; VIS-195.11 производство/слой/ADR; VIS-196.11 границы).
- Все `tests/test_VIS26*.py -q -m "not slow and not aggregator"` — **79 passed** (15 пакетных файлов + мастер;
  каскад 01/03/04/05/06/07/08/09/10/11/12/13/14/15/16).
- `tests/test_AI_core_untouched.py -q -k "vis26 or vis30 or vis25 or vis09"` (TEMP=`C:\v2611t`) — **6 passed**.
- `tests/test_VIS30.py`, `tests/test_VIS18.py` — см. полный прогон мастер-набора; `test_vis158` (грязный дифф)
  и `test_VIS25::test_vis192` проходят после коммита пакета.
- `tests/test_VIS09b/c/f`, `test_VIS11/13/16/17/19/20/21/22/23/24/25/27/28/08a/07`, `test_ENV06/31/33/40/57c/67`
  (не-browser и точечно) — зелёные; см. итоговый прогон ниже.
- `SITE_BUILD_DIR=site_out/vis26-11-build python site/build_site.py` — rc 0, `env: lessons 24, slides 512`.
- `python figures/build.py --lesson 11 --verify` (Docker, системный Python 3.13, TEMP=`C:\v2611t`) — `verify l11:
  key 568fe6bf852b… OK`.

Известные пре-существующие красные не чинились: `test_VIS09f::test_inv_vis134…`, `test_VIS09e` self-guard
`var:VIS26_12_BASE`, docker-тесты из `.venv-tests`, `test_VIS22::test_vis181_browser_figures_and_screenshots`,
`test_VIS25::test_vis191_freshness_and_browser`, `test_VIS28::test_vis199_l02_cell36_dom` и детектор,
B05/B13_P5/ENV34e_b (среда).

## 2. Покрытие каждого инварианта

- **VIS-193.11:** TOC 11 — 9 пунктов (H1 1 + H2 6 + H3 2; 8 блоков H2/H3 = 6 требуемых + 2 служ.: «Библиотеки»
  i=1, «Источники» i=51); `_blocks == 8`, `_required == 6`, `COVER_SLIDES == [1,3,5,6,11,15]`; колода marked/draft=false,
  16 слайдов (1 title + 15 text + 0 hero), 5 секций, титул 0 == H1; служебные `gen001`/`l11-sources`, особые
  `BD614HN3IOzV` (2873 tc) и `gen035` (ATX во второй строке), все code/фигурные/interact-ячейки вне колоды;
  `figures == 0` у всех слайдов; `_vis26_problems == []`, `_vis193_11_problems == []`. Детекторы-мутанты:
  пропажа слайда (мастер ловит 5 и 15; пакет — все 16), переименование title/section, ATX → TOC 9 блоков,
  метка служебной/особой → 17 слайдов, снятие метки → 15, перестановка `vis26-11-conclusion` — красные.
- **VIS-194.11:** 52 ячейки, 52 уникальных id, 20 меток (16 slide + 4 fragment; 5 существующих + 15 новых md);
  `SPEC_SHA`/`NEW_MD_TC`/`AFTER`/`LEADS`/`NEW_KINDS` совпадают с §4; пунктов 3–5, без ATX, только
  `{cell_type, metadata, source}` без top-level id, `only == True` у всех 15; `NUM_SOURCES` — 26 токенов,
  все подтверждены source+outputs базовых ячеек, лишних нет; манифест l11: 4 figures / 1 interact, diff только
  `cache_key`, `notebook_sha256`, `interact` (тайминги `gen011`), фигуры/кадры/numbers/report/baseline/preview
  байт-в-байт `79797bbb`; report totals 212/206/6/35/400/25/1262, aspect 140/375.
  Chrome: 16 слайдов, `over == []`, `FILL_DEBT_11 == {1..15}` (min 0.195, слайд 13), `SHRUNK_OK_11 == {}`,
  body 32px / title 48px, minNonScript 20, bodyClientWidth 1824, dots 16, «N / 16», `blockText == section`.
  Детекторы: подмена числа/пункта/ATX/лишняя или снятая метка/сдвиг якоря/чужая sha — красные.
- **VIS-195.11:** 52 ячейки/20 меток; слой VIS-26: keys 16, `cells == {}`, marks 180 (+5 у 11, slide), new 271
  (+15 md у 11; 268 md + 3 code), `_pinned_vis26_layer_errors == []`; манифест l11: `notebook_sha256 == sha(nb)`
  `94ed5c83…`, `cache_key == 568fe6bf…`, tool/requirements/docker прежние, `--verify` пуст; ADR 0047 рев. 33,
  0034 рев. 26, 0048 + «VIS-26, пакет 11»; allowlist 506; `tests/README.md` обновлён. Детекторы: подмена sha
  тезиса/записи слоя/манифеста/ревизии — красные.
- **VIS-196.11:** дифф от `79797bbb` ⊆ ALLOWED_DIFF_RX; тронут только ноутбук 11; 37 существующих ячеек
  (cell_type/source/outputs/execution_count/id) байт-в-байт, metadata байт-в-байт кроме slideshow у 5 (все slide);
  15 новых md — ровно `{cell_type, metadata{id, slideshow}, source}`; `l11-sources` последняя, `gen035`
  предпоследняя; TOC 9/чтение 8, `groups == []`; figures/l11 — только manifest.json; замороженные области пусты;
  assert’ы ре-бейзлайн-узлов не уменьшены; слой и мастер не ослаблены; `_vis26_problems` не ослаблен.
- **Неослабление:** в мутантах тестера сохранены все детекторы мастера и пакетов; `assert`-счётчики
  ре-бейзлайн-узлов не уменьшались (проверка VIS-196.11); мастер по-прежнему требует 0 непокрытых у DONE и
  точного долга у DEBT (после пакета 11: DONE 16, DEBT {17: 24}, 1/24).
